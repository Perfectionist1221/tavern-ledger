//! Duos: odds for the whole round, as far as the log allows.
//!
//! A Duos fight is a relay: the two players who come on first fight; when a board is wiped, that
//! side's partner comes on with a fresh board against what is left of the other. The log shows a
//! board only once its player is on the table, so at the start of a fight the two partners in
//! reserve are known only from the last time each was seen (our own board excepted: it is in the
//! log while we recruit). The odds for the round are therefore an estimate until the partners
//! have come on; each time one does, they are worked out again from what is really on the table.
//!
//! What this module reads from the raw lines (the log engine does not model any of it):
//! - who the local player and the partner are (`PLAYER_ID` and `BACON_DUO_TEAMMATE_PLAYER_ID` in
//!   the local Player block);
//! - the opposing pairs (`NEXT_OPPONENT_PLAYER_ID` followed by `NEXT_OPPONENT_TEAMMATE_PLAYER_ID`);
//! - who comes on, on which side (`BACON_CURRENT_COMBAT_PLAYER_ID`, written inside a setup window).

use bg_sim_core::{DuoScenario, DuoTeam, DuoWarband, Settings, Simulation, observed};
use bg_state_engine::{Combat, CombatSide, DamageCap, Tracker};
use std::collections::HashMap;

/// Health to give a team whose hero health the log did not record: the result (who wins) does not
/// depend on it, and no lethal chance is reported in Duos.
const UNKNOWN_HEALTH: u16 = 40;

/// The number after ` tag=NAME value=` in a GameState line (a tag line of a block or a TAG_CHANGE).
pub fn tag_value(line: &[u8], name: &str) -> Option<u32> {
    if !contains(line, b"GameState.") {
        return None;
    }
    let needle = format!("tag={name} value=");
    let at = find(line, needle.as_bytes())?;
    if at > 0 && !matches!(line[at - 1], b' ') {
        return None;
    }
    let digits: Vec<u8> = line[at + needle.len()..].iter().copied().take_while(u8::is_ascii_digit).collect();
    let after = line.get(at + needle.len() + digits.len());
    if digits.is_empty() || !matches!(after, None | Some(b' ')) {
        return None;
    }
    std::str::from_utf8(&digits).ok()?.parse().ok()
}

fn find(haystack: &[u8], needle: &[u8]) -> Option<usize> {
    haystack.windows(needle.len()).position(|w| w == needle)
}

fn contains(haystack: &[u8], needle: &[u8]) -> bool {
    find(haystack, needle).is_some()
}

/// The odds of a round, and what they rest on.
#[derive(Debug, Clone, PartialEq)]
pub struct RoundOdds {
    pub wins: u32,
    pub ties: u32,
    pub losses: u32,
    /// Which setup window of the fight this is: 1 at the start, 2 and up once partners have come on.
    pub stage: u32,
    /// How many rounds old the board used for our partner in reserve is (0: this round's, our own);
    /// None when no partner of ours is still to come.
    pub own_reserve_age: Option<u32>,
    /// The same for the opposing partner in reserve.
    pub opp_reserve_age: Option<u32>,
    /// Card ids of the minions on the table (each once; never a board in reserve).
    pub minions: Vec<String>,
    /// What makes these odds a rough guide only, as card ids (a card that needs a hand the log hides,
    /// a counter the log does not give); empty when nothing.
    pub unsure: Vec<String>,
}

#[derive(Default)]
pub struct Duo {
    local: Option<u32>,
    mate: Option<u32>,
    block_player_id: Option<u32>, // PLAYER_ID of the Player block being read
    partners: HashMap<u32, u32>,  // opposing player -> partner
    next_opponent: Option<u32>,
    /// The last board seen of each player, and the round it was seen in.
    boards: HashMap<u32, (DuoWarband, u32)>,
    /// What made the odds of that board a rough guide (see `RoundOdds::unsure`).
    unsure: HashMap<u32, Vec<String>>,
    /// How fast each player's board grew between the last two times it was seen: the factor per
    /// round on the sum of its minions' Attack and Health.
    growth: HashMap<u32, f64>,
    /// This combat: who came on in the open window, who is on the table, who has been on.
    window: [Option<u32>; 2],
    on_table: [Option<u32>; 2],
    been_on: [Vec<u32>; 2],
    windows_closed: u32,
    /// This combat, per side: the minions (entity ids) that have attacked in the pass over the board
    /// now under way, and the last attacker.
    attacked: [Vec<u32>; 2],
    last_attacker: [Option<u32>; 2],
}

/// The sum of Attack and Health over a board.
fn total_stats(board: &DuoWarband) -> f64 {
    board.minions.iter().map(|m| f64::from(m.attack.max(0)) + f64::from(m.health.max(0))).sum()
}

/// A board seen `age` rounds ago, as it probably is now: every minion's stats grown by `rate` per
/// round (never shrunk, at most fourfold). A guess: the player may have changed the board entirely.
fn grown(board: &DuoWarband, rate: f64, age: u32) -> DuoWarband {
    let factor = rate.powi(age.min(8) as i32).clamp(1.0, 4.0);
    let mut out = board.clone();
    if factor > 1.0 {
        // the hand too: a minion that takes the stats of the hand at the start of combat is as big as it
        for minion in out.minions.iter_mut().chain(out.hand.iter_mut()) {
            minion.attack = (f64::from(minion.attack) * factor).round() as i32;
            minion.health = (f64::from(minion.health) * factor).round().max(1.0) as i32;
        }
    }
    out
}

fn empty_warband() -> DuoWarband {
    DuoWarband { tavern_tier: 1, minions: Vec::new(), blood_gem: Default::default(), undead_attack_bonus: 0, next_attacker: 0, hand: Vec::new() }
}

impl Duo {
    /// Forget everything: a new match.
    pub fn reset(&mut self) {
        *self = Self::default();
    }

    pub fn windows_closed(&self) -> u32 {
        self.windows_closed
    }

    /// Keeps a player's board as seen now, and how fast it grew since it was last seen.
    fn remember(&mut self, player: u32, board: DuoWarband, round: u32) {
        if let Some((old, seen)) = self.boards.get(&player) {
            let (before, after) = (total_stats(old), total_stats(&board));
            if round > *seen && before > 0.0 && after > 0.0 {
                let rate = (after / before).powf(1.0 / f64::from(round - *seen));
                self.growth.insert(player, rate.clamp(1.0, 2.0));
            }
        }
        self.boards.insert(player, (board, round));
    }

    fn side_of(&self, player: u32) -> Option<usize> {
        match (self.local, self.mate) {
            (Some(local), Some(mate)) => Some(usize::from(player != local && player != mate)),
            _ => None,
        }
    }

    fn partner_of(&self, side: usize, player: u32) -> Option<u32> {
        if side == 0 {
            match (self.local, self.mate) {
                (Some(local), Some(mate)) if player == local => Some(mate),
                (Some(local), Some(mate)) if player == mate => Some(local),
                _ => None,
            }
        } else {
            self.partners.get(&player).copied()
        }
    }

    /// Reads who is who from one raw line. Call for every line, before `combat_turn` / `window_closed`.
    pub fn observe(&mut self, line: &[u8]) {
        if !contains(line, b"GameState.") {
            return;
        }
        if contains(line, b" Player EntityID=") {
            self.block_player_id = None;
        } else if contains(line, b"FULL_ENTITY") || contains(line, b"TAG_CHANGE") || contains(line, b"BLOCK_START") {
            if !contains(line, b"TAG_CHANGE") {
                self.block_player_id = None;
            }
        }
        if !contains(line, b"TAG_CHANGE") {
            if let Some(id) = tag_value(line, "PLAYER_ID") {
                self.block_player_id = Some(id);
            }
            if let (Some(mate), Some(local)) = (tag_value(line, "BACON_DUO_TEAMMATE_PLAYER_ID"), self.block_player_id) {
                if mate > 0 {
                    (self.local, self.mate) = (Some(local), Some(mate));
                }
            }
        }
        if let Some(id) = tag_value(line, "NEXT_OPPONENT_PLAYER_ID") {
            self.next_opponent = (id > 0).then_some(id);
        }
        if let (Some(mate), Some(opponent)) = (tag_value(line, "NEXT_OPPONENT_TEAMMATE_PLAYER_ID"), self.next_opponent) {
            if mate > 0 && mate != opponent {
                self.partners.insert(opponent, mate);
                self.partners.insert(mate, opponent);
            }
        }
        if let Some(player) = tag_value(line, "BACON_CURRENT_COMBAT_PLAYER_ID") {
            if let (true, Some(side)) = (player > 0, self.side_of(player)) {
                self.window[side] = Some(player);
            }
        }
    }

    /// A combat turn begins. The local side still holds our own board from the recruit phase: it is
    /// taken as our board of this round (exact), for when the partner goes first.
    pub fn combat_turn(&mut self, tracker: &Tracker, cards: &[bg_card_db::Card]) {
        self.window = [None, None];
        self.on_table = [None, None];
        self.been_on = [Vec::new(), Vec::new()];
        self.windows_closed = 0;
        self.attacked = [Vec::new(), Vec::new()];
        self.last_attacker = [None, None];
        let (Some(local), Some(table)) = (self.local, tracker.capture_table()) else {
            return;
        };
        if table.friendly.is_empty() {
            return;
        }
        if let Ok((board, unsure)) = observed::duo_warband_from_table(&table, CombatSide::Friendly, cards, false) {
            self.remember(local, board, table.round);
            self.unsure.insert(local, unsure);
        }
    }

    /// An attack begins (a `BLOCK_START BlockType=ATTACK` line of GameState): notes who attacks, so that
    /// a board that stays on can go on from the minion after it.
    pub fn attack_begins(&mut self, tracker: &Tracker, line: &[u8]) {
        let Some(attacker) = attacker_entity(line) else {
            return;
        };
        let Some(table) = tracker.capture_table() else {
            return;
        };
        for (side, board) in [&table.friendly, &table.opposing].into_iter().enumerate() {
            if !board.iter().any(|m| m.entity_id == attacker) {
                continue;
            }
            // the same minion again is a second swing (Windfury), not a new turn
            if self.last_attacker[side] != Some(attacker) {
                let able: Vec<u32> = board.iter().filter(|m| m.attack.unwrap_or(0) > 0).map(|m| m.entity_id).collect();
                note_attack(&mut self.attacked[side], attacker, &able);
                self.last_attacker[side] = Some(attacker);
            }
        }
    }

    /// A setup window ended: both boards are laid out. Remembers the board of whoever came on, and
    /// gives the odds of the round from here when every board still to come is known.
    /// `settings`: None only remembers the boards (old log content being caught up on).
    pub fn window_closed(&mut self, tracker: &Tracker, cards: &[bg_card_db::Card], settings: Option<Settings>) -> Option<RoundOdds> {
        self.windows_closed += 1;
        let came_on = std::mem::take(&mut self.window);
        let table = tracker.capture_table()?;
        let round = table.round;
        let sides = [CombatSide::Friendly, CombatSide::Opposing];
        let mut now: [Option<DuoWarband>; 2] = [None, None];
        let mut unsure: Vec<String> = Vec::new();
        for side in 0..2 {
            if let Some(player) = came_on[side] {
                self.on_table[side] = Some(player);
                if !self.been_on[side].contains(&player) {
                    self.been_on[side].push(player);
                }
            }
            // A board that came on in this window is fresh (its Start of Combat is still to come);
            // one that stays on has had it.
            let fresh = came_on[side].is_some();
            let (mut board, side_unsure) = observed::duo_warband_from_table(&table, sides[side], cards, !fresh).ok()?;
            unsure.extend(side_unsure.iter().cloned());
            if fresh {
                self.attacked[side].clear();
                self.last_attacker[side] = None;
            } else if self.last_attacker[side].is_some() {
                let seen = if side == 0 { &table.friendly } else { &table.opposing };
                if seen.len() == board.minions.len() {
                    let row: Vec<(u32, bool)> = seen.iter().map(|m| (m.entity_id, m.attack.unwrap_or(0) > 0)).collect();
                    board.next_attacker = next_to_attack(&row, &self.attacked[side]);
                }
            }
            if let (true, Some(player)) = (fresh, came_on[side]) {
                self.remember(player, board.clone(), round);
                self.unsure.insert(player, side_unsure);
            }
            now[side] = Some(board);
        }
        let settings = settings?;
        // A window nobody came on in, with one side's table empty: the round is already decided (the
        // game only moves the winners' partner's minions across). Odds here would be hindsight.
        if came_on == [None, None] && now.iter().flatten().any(|board| board.minions.is_empty()) {
            return None;
        }
        let mut reserve = [empty_warband(), empty_warband()];
        let mut ages = [None, None];
        for side in 0..2 {
            let on = self.on_table[side]?;
            if self.been_on[side].len() >= 2 {
                continue; // both have been on: nobody left to come
            }
            let partner = self.partner_of(side, on)?;
            let (board, seen) = self.boards.get(&partner)?;
            let age = round.saturating_sub(*seen);
            // An old board is grown at the pace of the pair: the partner on the table (just seen), else
            // the player's own earlier pace.
            let rate = self.growth.get(&on).or_else(|| self.growth.get(&partner)).copied().unwrap_or(1.0);
            reserve[side] = grown(board, rate, age);
            unsure.extend(self.unsure.get(&partner).into_iter().flatten().cloned());
            ages[side] = Some(age);
        }
        let [own_now, opp_now] = now;
        let [own_reserve, opp_reserve] = reserve;
        let health = |side: CombatSide| {
            let fighter = if side == CombatSide::Friendly { table.setup.friendly } else { table.setup.opposing };
            fighter.effective_health.filter(|&hp| hp > 0).unwrap_or(UNKNOWN_HEALTH)
        };
        let scenario = DuoScenario {
            friendly: DuoTeam { effective_health: health(CombatSide::Friendly), warbands: [own_now?, own_reserve] },
            opponent: DuoTeam { effective_health: health(CombatSide::Opposing), warbands: [opp_now?, opp_reserve] },
            damage_cap: match table.setup.damage_cap {
                Some(DamageCap::Capped(cap)) if cap > 0 => Some(cap),
                _ => None,
            },
        };
        let simulation: Simulation = bg_sim_core::simulate_duos(&scenario, settings).ok()?;
        if simulation.wins + simulation.ties + simulation.losses == 0 {
            return None;
        }
        Some(RoundOdds {
            wins: simulation.wins,
            ties: simulation.ties,
            losses: simulation.losses,
            stage: self.windows_closed,
            own_reserve_age: ages[0],
            opp_reserve_age: ages[1],
            minions: table_minions(&table),
            unsure: {
                unsure.sort();
                unsure.dedup();
                unsure
            },
        })
    }
}

/// The entity id of the attacker in a GameState `BLOCK_START BlockType=ATTACK` line.
pub fn attacker_entity(line: &[u8]) -> Option<u32> {
    if !contains(line, b"GameState.") {
        return None;
    }
    let needle = b"BLOCK_START BlockType=ATTACK Entity=";
    let rest = &line[find(line, needle)? + needle.len()..];
    let digits = if rest.first() == Some(&b'[') {
        // [entityName=... id=N zone=...]: the last " id=" before the closing bracket
        let end = find(rest, b" zone=").unwrap_or(rest.len());
        let head = &rest[..end];
        let at = head.windows(4).rposition(|w| w == b" id=")? + 4;
        &head[at..]
    } else {
        rest
    };
    let digits: Vec<u8> = digits.iter().copied().take_while(u8::is_ascii_digit).collect();
    std::str::from_utf8(&digits).ok()?.parse().ok()
}

/// Notes that `attacker` begins a turn. A pass over the board is over once every minion that can attack
/// (`able`) has: the next attacker opens a new one.
fn note_attack(attacked: &mut Vec<u32>, attacker: u32, able: &[u32]) {
    if able.iter().all(|id| attacked.contains(id)) {
        attacked.clear();
    }
    if !attacked.contains(&attacker) {
        attacked.push(attacker);
    }
}

/// Whose turn it is on a board that goes on fighting: the leftmost minion that can attack and has not
/// yet in the pass under way (`row`: entity id and whether it has Attack, left to right); the leftmost
/// when all have. A minion summoned or reborn since counts as not having attacked, as in the archived
/// games (a reborn 4/1 went next and died on a Taunt, which decided the round): of 208 boards that
/// stayed on, this names the minion that attacked next 202 times, going on from the minion after the
/// last attacker in the old order 185 times.
fn next_to_attack(row: &[(u32, bool)], attacked: &[u32]) -> u8 {
    row.iter().position(|(id, able)| *able && !attacked.contains(id)).unwrap_or(0) as u8
}

fn table_minions(table: &Combat) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    for id in table.friendly.iter().chain(&table.opposing).filter_map(|m| m.card_id.as_deref()) {
        if !out.iter().any(|known| known == id) {
            out.push(id.to_string());
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    const P: &str = "D 16:25:07.4321260 GameState.DebugPrintPower() - ";

    fn line(text: &str) -> Vec<u8> {
        format!("{P}{text}").into_bytes()
    }

    #[test]
    fn tag_values_are_read_from_block_lines_and_tag_changes_of_game_state_only() {
        assert_eq!(tag_value(&line("        tag=PLAYER_ID value=5"), "PLAYER_ID"), Some(5));
        assert_eq!(tag_value(&line("TAG_CHANGE Entity=X tag=NEXT_OPPONENT_PLAYER_ID value=7 "), "NEXT_OPPONENT_PLAYER_ID"), Some(7));
        assert_eq!(tag_value(&line("TAG_CHANGE Entity=X tag=NEXT_OPPONENT_TEAMMATE_PLAYER_ID value=8 "), "NEXT_OPPONENT_PLAYER_ID"), None);
        assert_eq!(tag_value(&line("        tag=PLAYER_ID value=x"), "PLAYER_ID"), None);
        assert_eq!(tag_value(&line("        tag=PLAYER_ID value=5x"), "PLAYER_ID"), None);
        assert_eq!(tag_value(b"D 16:25:07.4 PowerTaskList.DebugPrintPower() -         tag=PLAYER_ID value=5", "PLAYER_ID"), None);
    }

    fn known() -> Duo {
        let mut duo = Duo::default();
        for text in [
            "    Player EntityID=14 PlayerID=5 GameAccountId=[hi=1 lo=1]",
            "        tag=PLAYER_ID value=5",
            "        tag=NEXT_OPPONENT_PLAYER_ID value=6",
            "        tag=BACON_DUO_TEAMMATE_PLAYER_ID value=4",
            "        tag=NEXT_OPPONENT_TEAMMATE_PLAYER_ID value=3",
            "    Player EntityID=15 PlayerID=13 GameAccountId=[hi=0 lo=0]",
            "        tag=PLAYER_ID value=13",
            "FULL_ENTITY - Creating ID=90 CardID=HERO",
            "    tag=PLAYER_ID value=2",
        ] {
            duo.observe(&line(text));
        }
        duo
    }

    #[test]
    fn the_local_pair_and_the_opposing_pairs_are_learned_from_the_log() {
        let mut duo = known();
        assert_eq!((duo.local, duo.mate), (Some(5), Some(4)));
        assert_eq!((duo.side_of(5), duo.side_of(4), duo.side_of(6), duo.side_of(1)), (Some(0), Some(0), Some(1), Some(1)));
        assert_eq!((duo.partner_of(0, 5), duo.partner_of(0, 4)), (Some(4), Some(5)));
        assert_eq!((duo.partner_of(1, 6), duo.partner_of(1, 3), duo.partner_of(1, 7)), (Some(3), Some(6), None));
        duo.observe(&line("TAG_CHANGE Entity=X tag=NEXT_OPPONENT_PLAYER_ID value=7 "));
        duo.observe(&line("TAG_CHANGE Entity=X tag=NEXT_OPPONENT_TEAMMATE_PLAYER_ID value=8 "));
        assert_eq!((duo.partner_of(1, 7), duo.partner_of(1, 8), duo.partner_of(1, 6)), (Some(8), Some(7), Some(3)));
    }

    fn board(stats: &[(i32, i32)]) -> DuoWarband {
        let minions = stats.iter().map(|&(attack, health)| bg_sim_core::Minion { attack, health, tier: 1, ..Default::default() }).collect();
        DuoWarband { minions, ..empty_warband() }
    }

    #[test]
    fn an_old_board_is_grown_at_the_pace_it_was_seen_to_grow_and_never_shrunk() {
        let mut duo = known();
        duo.remember(6, board(&[(2, 2), (3, 3)]), 2);
        assert!(duo.growth.get(&6).is_none());
        duo.remember(6, board(&[(8, 8), (12, 12)]), 4);              // x4 over two rounds: x2 a round
        assert!((duo.growth[&6] - 2.0).abs() < 1e-9);
        let old = board(&[(3, 5), (0, 1)]);
        let now = grown(&old, 2.0, 1);
        assert_eq!(now.minions.iter().map(|m| (m.attack, m.health)).collect::<Vec<_>>(), [(6, 10), (0, 2)]);
        let capped = grown(&old, 2.0, 5);                             // at most fourfold
        assert_eq!((capped.minions[0].attack, capped.minions[0].health), (12, 20));
        assert_eq!(grown(&old, 1.0, 3).minions[0].attack, 3);
        duo.remember(6, board(&[(1, 1)]), 5);                         // a smaller board: no shrinking
        assert!((duo.growth[&6] - 1.0).abs() < 1e-9);
    }

    #[test]
    fn the_attacker_is_read_from_both_forms_of_the_attack_line() {
        assert_eq!(attacker_entity(&line("BLOCK_START BlockType=ATTACK Entity=756 EffectCardId=x EffectIndex=0 Target=0 SubOption=-1 ")), Some(756));
        assert_eq!(attacker_entity(&line("BLOCK_START BlockType=ATTACK Entity=[entityName=A id=1 b id=269 zone=PLAY zonePos=2 cardId=X player=2] EffectIndex=0 ")), Some(269));
        assert_eq!(attacker_entity(&line("BLOCK_START BlockType=TRIGGER Entity=756 EffectIndex=0 ")), None);
        assert_eq!(attacker_entity(b"D 1 PowerTaskList.DebugPrintPower() - BLOCK_START BlockType=ATTACK Entity=756 EffectIndex=0 "), None);
    }

    #[test]
    fn a_board_that_stays_on_goes_on_with_the_leftmost_minion_yet_to_attack() {
        let row = |ids: &[u32]| ids.iter().map(|&id| (id, true)).collect::<Vec<_>>();
        assert_eq!(next_to_attack(&row(&[10, 11, 12]), &[10]), 1);
        assert_eq!(next_to_attack(&row(&[10, 11, 12]), &[10, 11, 12]), 0);   // all have: a new pass from the left
        assert_eq!(next_to_attack(&row(&[10, 12]), &[10]), 1);               // the next one died: the one after it
        assert_eq!(next_to_attack(&row(&[10, 20, 11]), &[10]), 1);           // a minion reborn or summoned since goes first
        assert_eq!(next_to_attack(&[(10, true), (11, false), (12, true)], &[10]), 2);   // no Attack: passed over
        assert_eq!(next_to_attack(&row(&[30]), &[10, 11]), 0);
        assert_eq!(next_to_attack(&[], &[10]), 0);
        // a pass is over once every minion that can attack has
        let mut attacked = Vec::new();
        note_attack(&mut attacked, 10, &[10, 11]);
        note_attack(&mut attacked, 11, &[10, 11]);
        assert_eq!(attacked, vec![10, 11]);
        note_attack(&mut attacked, 10, &[10, 11]);
        assert_eq!(attacked, vec![10]);
        note_attack(&mut attacked, 12, &[10, 12]);                           // 11 died, 12 was summoned
        assert_eq!(attacked, vec![10, 12]);
    }

    #[test]
    fn who_comes_on_is_put_on_the_right_side_and_zero_clears_nothing() {
        let mut duo = known();
        duo.observe(&line("TAG_CHANGE Entity=X tag=BACON_CURRENT_COMBAT_PLAYER_ID value=4 "));
        duo.observe(&line("TAG_CHANGE Entity=Y tag=BACON_CURRENT_COMBAT_PLAYER_ID value=6 "));
        assert_eq!(duo.window, [Some(4), Some(6)]);
        duo.observe(&line("TAG_CHANGE Entity=X tag=BACON_CURRENT_COMBAT_PLAYER_ID value=0 "));
        assert_eq!(duo.window, [Some(4), Some(6)]);
        let mut unknown = Duo::default();
        unknown.observe(&line("TAG_CHANGE Entity=X tag=BACON_CURRENT_COMBAT_PLAYER_ID value=4 "));
        assert_eq!(unknown.window, [None, None]);
    }
}
