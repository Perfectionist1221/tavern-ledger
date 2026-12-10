//! Round 5, group C: cards that had a rule but had never been checked (mostly golden versions,
//! Deity cards and Timewarped minions), checked against the zhCN card text like
//! tests/cards_round4.rs. Every test builds its fight by card id (tests/common). Golden versions
//! are compared with the doubled card text; comments say where a reading is assumed.

mod common;
use bg_sim_core::{CombatMission, CombatMissionEvent, CombatMissionReward, Deity, DeityKind, Keyword, ReplayStep, Scenario};
use common::*;

/// An enemy with `attack` that outlives the fight.
fn wall(attack: i32) -> Side {
    side(vec![v("NONE", attack, 100_000)])
}

fn first_death(ours: Vec<M>, attack: i32) -> ReplayStep {
    after_first_death(&fight(side(ours), wall(attack)))
}

/// (before, after) of the n-th death resolution (1-based).
fn death_resolution(all: &[ReplayStep], nth: usize) -> (ReplayStep, ReplayStep) {
    let i = all.iter().enumerate().filter(|(_, st)| st.label.starts_with("After deaths")).nth(nth - 1).map(|(i, _)| i).unwrap_or_else(|| panic!("no death #{nth}:\n{}", story(all)));
    (all[i - 1].clone(), all[i].clone())
}

/// What our slot gained in the first attack of our `attacker` slot: (Attack, Health).
fn gain_at_first_attack(s: &Scenario, attacker: usize, slot: usize) -> (i32, i32) {
    let all = steps(s, 0);
    let attacks = our_attacks(&all, attacker);
    let (before, at) = attacks.first().unwrap_or_else(|| panic!("no attack:\n{}", story(&all)));
    let (b, a) = (ours(before, slot).unwrap(), ours(at, slot).unwrap());
    (a.attack - b.attack, a.health - b.health)
}

/// A fight against `wall(attack)` with a sleeping Deity of 10/10 (or the given kind and stats).
fn with_deity(ours: Vec<M>, attack: i32, deity: Deity) -> Scenario {
    let mut s = fight(side(ours), wall(attack));
    s.friendly.deity = Some(deity);
    s
}

fn yshaarj(remaining: u8) -> Deity {
    Deity { kind: DeityKind::YShaarj, golden: false, remaining, attack: 10, health: 10 }
}

/// The stats of the awakened Deity when it first shows up (the only summon with 10+ Attack).
fn awakened_deity(s: &Scenario) -> (i32, i32) {
    let all = steps(s, 0);
    let step = all.iter().find(|st| st.friendly.iter().any(|u| u.origin_slot.is_none() && u.attack >= 10)).unwrap_or_else(|| panic!("no Deity:\n{}", story(&all)));
    let u = step.friendly.iter().find(|u| u.origin_slot.is_none() && u.attack >= 10).unwrap();
    (u.attack, u.health)
}

/// Peggy Sturdybone and a marker Pirate: the marker gets +2/+2 per card added to our hand.
fn peggy_and_marker() -> [M; 2] {
    [m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]
}

// ---- keyword-only cards ----

#[test]
fn keyword_only_cards_carry_their_keywords() {
    use Keyword::*;
    for (id, keywords) in [
        ("BG_EX1_170_G", vec![Poisonous]),
        ("TB_BaconShop_HP_033t_G", vec![Venomous]),
        ("TB_BaconShop_HP_033t_SKIN_B_G", vec![Venomous]),
        ("TB_BaconShop_HP_033t_SKIN_D_G", vec![Venomous]),
        ("TB_BaconUps_251", vec![Venomous]),
        // Keywords of cards tested below.
        ("BG34_Giant_102_G", vec![Windfury]),
        ("BG34_Giant_331_G", vec![Taunt]),
        ("BG36_113_G", vec![Taunt, Reborn]),
        ("BG36_360_Gt4", vec![DivineShield]),
        ("BG37_176_G", vec![DivineShield]),
        ("TB_BaconUps_123", vec![DivineShield]),
    ] {
        let s = fight(side(vec![m(id)]), wall(0));
        let unit = &s.friendly.minions[0];
        for k in keywords {
            assert!(unit.keywords.contains(&k), "{id} lacks {k:?}: {:?}", unit.keywords);
        }
    }
}

#[test]
fn dark_paradox_golden_shield_takes_four_hits() {
    // BG36_360_Gt4: "This minion's Divine Shield takes 4 hits to break." Against a 1-Attack
    // enemy it keeps the shield for three hits and loses it on the fourth.
    let s = fight(side(vec![m("BG36_360_Gt4").stats(0, 50)]), wall(1));
    assert_eq!(opening(&s, 0).friendly[0].shield_hits, 4, "BG36_360_Gt4 at the start");
    let all = steps(&s, 0);
    let hits: Vec<(i32, bool)> = all.iter().filter(|st| st.active_attacker.is_some_and(|(side, _)| side == 1)).map(|st| (st.friendly[0].health, has(&st.friendly[0], Keyword::DivineShield))).take(5).collect();
    assert_eq!(hits, [(50, true), (50, true), (50, true), (50, false), (49, false)], "BG36_360_Gt4:\n{}", story(&all));
}

// ---- Deathrattles ----

#[test]
fn undead_attack_for_the_game_plaguerunner_and_caretaker() {
    // Plaguerunner golden (BG34_690_G): Undead +6 Attack this game (37.2.2; +4 before), wherever they are: the Undead
    // on the board and a Chicken summoned later (Foul Egg: a 3/3 Undead Beast).
    let s = fight(side(vec![m("BG34_690_G").stats(1, 1).kw("TAUNT"), m("BG26_RLK_833").stats(1, 1), v("UNDEAD", 0, 500), v("NONE", 0, 500)]), wall(5));
    let all = steps(&s, 0);
    let step = after_our_death(&all, 0).unwrap();
    assert_eq!(our_stats(&step, &[2, 3]), [(6, 500), (0, 500)], "BG34_690_G");
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("the egg never died:\n{}", story(&all)));
    assert_eq!(summoned(&step.friendly), [(9, 3)], "BG34_690_G: the Chicken");
    // Timewarped Caretaker golden (BG34_Giant_618_G): ten 1/1 Skeletons; 6 fit next to the marker,
    // the 4 that don't fit give the Undead +4 Attack (the Skeletons on the board too).
    let step = first_death(vec![m("BG34_Giant_618_G").stats(1, 1).kw("TAUNT"), v("UNDEAD", 0, 500)], 5);
    assert_eq!(our_stats(&step, &[1]), [(4, 500)], "BG34_Giant_618_G");
    assert_eq!(summoned(&step.friendly), vec![(5, 1); 6], "BG34_Giant_618_G");
}

#[test]
fn goldrinn_golden_buffs_beasts_wherever_they_are() {
    // TB_BaconUps_085: "Your Beasts have +12/+12 this game (wherever they are)" (37.2.2; +10/+10 before): the Beast on the
    // board, not the others, and the Chicken (Undead Beast, 3/3) summoned later.
    let s = fight(side(vec![m("TB_BaconUps_085").stats(1, 1).kw("TAUNT"), m("BG26_RLK_833").stats(1, 1), v("BEAST", 0, 500), v("NONE", 0, 500)]), wall(5));
    let all = steps(&s, 0);
    assert_eq!(our_stats(&after_our_death(&all, 0).unwrap(), &[2, 3]), [(12, 512), (0, 500)]);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("the egg never died:\n{}", story(&all)));
    assert_eq!(summoned(&step.friendly), [(15, 15)], "TB_BaconUps_085: the Chicken");
}

#[test]
fn underrot_spawn_golden_summons_two_tentacles_then_buffs() {
    // BG36_116_G: "Summon two 1/1 Tentacles. Give your minions +2 Attack." The Tentacles are
    // summoned first, so they get the +2 too (reading assumed, see the report).
    let step = first_death(vec![m("BG36_116_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(2, 50)], "BG36_116_G");
    assert_eq!(summoned(&step.friendly), [(3, 1), (3, 1)], "BG36_116_G");
}

#[test]
fn sergeant_golden_gives_six_health_and_improves() {
    // BG37_Giant_820_G: Deathrattle: your other minions +6 Health; improves (by 6 more) each time
    // it gains Attack. Lost Spirit dies first and gives everyone +1 Attack.
    let step = first_death(vec![m("BG37_Giant_820_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(0, 56)], "BG37_Giant_820_G");
    let s = fight(side(vec![m("BG26_GIL_513").stats(1, 1), m("BG37_Giant_820_G").stats(0, 1).kw("TAUNT"), v("NONE", 0, 50)]), wall(5));
    let all = steps(&s, 0);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(&step, &[2]), [(1, 62)], "BG37_Giant_820_G improved once:\n{}", story(&all));
}

#[test]
fn warghoul_golden_triggers_both_neighbours() {
    // BG34_Giant_331_G: Deathrattle: trigger adjacent minions' Deathrattles (both sides), except
    // other Timewarped Warghouls. Lost Spirits on both sides: +2 Attack to the marker.
    let s = fight(side(vec![m("BG26_GIL_513").stats(0, 50), m("BG34_Giant_331_G").stats(1, 1), m("BG26_GIL_513").stats(0, 50), v("NONE", 0, 50)]), wall(5));
    let all = steps(&s, 0);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(&step, &[3]), [(2, 50)], "BG34_Giant_331_G:\n{}", story(&all));
    // A normal Warghoul next to it is skipped: only the Lost Spirit on the other side (+1).
    let s = fight(side(vec![v("NONE", 0, 50), m("BG34_Giant_331").stats(0, 50).without("TAUNT"), m("BG34_Giant_331_G").stats(1, 1), m("BG26_GIL_513").stats(0, 50)]), wall(5));
    let all = steps(&s, 0);
    let step = after_our_death(&all, 2).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(&step, &[0]), [(1, 50)], "BG34_Giant_331_G next to a Warghoul:\n{}", story(&all));
}

#[test]
fn fish_of_nzoth_golden_gains_a_deathrattle_twice() {
    // TB_BaconUps_307: after a different friendly Deathrattle minion dies, gain its Deathrattle
    // twice. Lost Spirit dies (+1 Attack to all), then the Fish dies (+2 more).
    let s = fight(side(vec![m("BG26_GIL_513").stats(1, 1), m("TB_BaconUps_307").stats(0, 1).kw("TAUNT"), v("NONE", 0, 50)]), wall(5));
    let all = steps(&s, 0);
    assert_eq!(our_stats(&after_our_death(&all, 0).unwrap(), &[2]), [(1, 50)]);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(&step, &[2]), [(3, 50)], "TB_BaconUps_307:\n{}", story(&all));
}

#[test]
fn teammate_only_effects_put_nothing_into_our_hand() {
    // Shifty Snake golden (BGDUO31_203_G, Deathrattle) and Grave Narrator golden (BGDUO_112_G,
    // Avenge (3)) give cards to the teammate: nothing reaches our own hand (Peggy's marker).
    let step = first_death(vec![m("BGDUO31_203_G").stats(0, 1).kw("TAUNT"), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)], 5);
    assert_eq!(our_stats(&step, &[2]), [(0, 500)], "BGDUO31_203_G");
    let mut board: Vec<M> = (0..3).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    board.extend([m("BGDUO_112_G").stats(0, 500)]);
    board.extend(peggy_and_marker());
    let all = steps(&fight(side(board), wall(1)), 0);
    assert_eq!(our_stats(&death_resolution(&all, 3).1, &[5]), [(0, 500)], "BGDUO_112_G");
}

// ---- Avenge ----

#[test]
fn avenges_deflector_duskmaw_and_lichling() {
    // Relentless Deflector golden (BG34_405_G): Avenge (3): Divine Shield; Taunt while shielded.
    let mut board: Vec<M> = (0..5).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    board.push(m("BG34_405_G").stats(0, 500));
    let all = steps(&fight(side(board), wall(1)), 0);
    let (b, a) = (death_resolution(&all, 2).1, death_resolution(&all, 3).1);
    let (b, a) = (ours(&b, 5).unwrap(), ours(&a, 5).unwrap());
    assert!(!has(b, Keyword::DivineShield) && !has(b, Keyword::Taunt), "BG34_405_G: {:?}", b.keywords);
    assert!(has(a, Keyword::DivineShield) && has(a, Keyword::Taunt), "BG34_405_G: {:?}", a.keywords);
    // Timewarped Duskmaw golden: Avenge (1): your Dragons +12/+8 (itself a Dragon).
    let step = first_death(vec![v("NONE", 0, 1).kw("TAUNT"), m("BG34_PreMadeChamp_020_G").stats(0, 100), v("DRAGON", 0, 50), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1, 2, 3]), [(12, 108), (12, 58), (0, 50)], "BG34_PreMadeChamp_020_G");
    // Lichling Hoarder golden (BG36_848_G): Avenge (3): get 2 plain copies: Peggy's marker +4/+4.
    let mut board: Vec<M> = (0..3).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    board.push(m("BG36_848_G").stats(0, 500));
    board.extend(peggy_and_marker());
    let all = steps(&fight(side(board), wall(1)), 0);
    assert_eq!(our_stats(&death_resolution(&all, 2).1, &[5]), [(0, 500)], "BG36_848_G before the third death");
    assert_eq!(our_stats(&death_resolution(&all, 3).1, &[5]), [(4, 504)], "BG36_848_G");
}

// ---- Rally ----

#[test]
fn rallies_of_timewarped_and_golden_minions() {
    // Seafloor Recruiter golden (BG34_925_G): Chef's Choice on the minion to the right (Peggy)
    // twice: two Pirate cards, Peggy's marker +4/+4.
    let s = fight(side(vec![m("BG34_925_G"), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]), wall(0));
    assert_eq!(gain_at_first_attack(&s, 0, 2), (4, 4), "BG34_925_G");
    // Timewarped Greenskeeper golden (BG34_Giant_041_G): trigger the right-most Battlecry (Rescue
    // Bot: get a card, Peggy +2/+2) and Deathrattle (Lost Spirit: +1 Attack to all) twice.
    let board = |id: &'static str| vec![m(id).stats(1, 100), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500), m("BG36_854").stats(0, 500).without("TAUNT"), m("BG26_GIL_513").stats(0, 500)];
    assert_eq!(gain_at_first_attack(&fight(side(board("BG34_Giant_041")), wall(0)), 0, 2), (3, 2), "BG34_Giant_041");
    assert_eq!(gain_at_first_attack(&fight(side(board("BG34_Giant_041_G")), wall(0)), 0, 2), (6, 4), "BG34_Giant_041_G");
    // Timewarped Bonker golden (BG34_Giant_102_G): 4 Blood Gems on all other minions.
    let s = fight(side(vec![m("BG34_Giant_102_G"), v("NONE", 0, 50)]).gems(1, 1), wall(0));
    assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((0, 0), (4, 4)), "BG34_Giant_102_G");
    // Timewarped Sea Glass golden (BG34_Giant_110_G): triples its stats, twice per combat.
    let all = steps(&fight(side(vec![m("BG34_Giant_110_G").stats(2, 3)]), wall(0)), 0);
    let seen: Vec<(i32, i32)> = our_attacks(&all, 0).iter().take(3).map(|(_, at)| our_stats(at, &[0])[0]).collect();
    assert_eq!(seen, [(6, 9), (18, 27), (18, 27)], "BG34_Giant_110_G");
    // Jailbird Juggernaut golden (BG36_333_G): a Golem with double its stats attacks the target
    // first (10/20 -> a 20/40 Golem; the wall loses 20 + 10).
    let s = fight(side(vec![m("BG36_333_G").stats(10, 20)]), wall(0));
    let all = steps(&s, 0);
    assert!(all.iter().any(|st| summoned(&st.friendly) == [(20, 40)]), "BG36_333_G:\n{}", story(&all));
    let attacks = our_attacks(&all, 0);
    assert_eq!(attacks[0].1.opponent[0].health, 100_000 - 30, "BG36_333_G:\n{}", story(&all));
}

// ---- Start of Combat ----

#[test]
fn start_of_combat_of_golden_timewarped_minions() {
    // Timewarped Promo-Drake golden (BG34_Giant_088_G): your minions +10/+10 (itself too).
    let step = opening(&fight(side(vec![m("BG34_Giant_088_G"), v("NONE", 1, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[0, 1]), [(22, 22), (11, 60)], "BG34_Giant_088_G");
    // Runic Arcanist golden (BG36_245_G): Shiny Ring ("your minions +1/+1") 4 times.
    let step = opening(&fight(side(vec![m("BG36_245_G"), v("NONE", 1, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[0, 1]), [(8, 12), (5, 54)], "BG36_245_G");
    // Timewarped Hawkstrider golden (BG34_Giant_370_G): all friendly Deathrattles twice: Lost
    // Spirit gives +1 Attack to all, twice.
    let step = opening(&fight(side(vec![m("BG34_Giant_370_G").stats(1, 50), m("BG26_GIL_513").stats(0, 50), v("NONE", 0, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[0, 1, 2]), [(3, 50), (2, 50), (2, 50)], "BG34_Giant_370_G");
    // Timewarped Hag golden (BG34_Giant_342_G): both adjacent Undead get Reborn, a non-Undead
    // neighbour does not; the one that dies comes back with full Health.
    let s = fight(side(vec![v("UNDEAD", 1, 50), m("BG34_Giant_342_G"), v("UNDEAD", 1, 50), v("UNDEAD", 1, 50)]), wall(0));
    let reborn: Vec<bool> = opening(&s, 0).friendly.iter().map(|u| has(u, Keyword::Reborn)).collect();
    assert_eq!(reborn, [true, false, true, false], "BG34_Giant_342_G");
    let step = first_death(vec![v("UNDEAD", 5, 3).kw("TAUNT"), m("BG34_Giant_342_G").stats(0, 100), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), [(5, 3)], "BG34_Giant_342_G: full reborn");
    // Timewarped Eye of Go'rath golden (BG37_Giant_534_G): gains double the Deity's stats.
    let s = with_deity(vec![m("BG37_Giant_534_G"), v("NONE", 0, 50)], 0, yshaarj(4));
    assert_eq!(our_stats(&opening(&s, 0), &[0]), [(22, 22)], "BG37_Giant_534_G");
}

#[test]
fn whirl_o_tron_golden_copies_two_deathrattles_twice() {
    // BG34_Giant_599_G: copy the two left-most Deathrattles (Lost Spirit, Foul Egg) twice. When
    // it dies: two Chickens and +2 Attack to all.
    let s = fight(side(vec![m("BG26_GIL_513").stats(0, 50), m("BG26_RLK_833").stats(0, 50), m("BG34_Giant_599_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)]), wall(5));
    let all = steps(&s, 0);
    let step = after_our_death(&all, 2).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(&step, &[3]), [(2, 50)], "BG34_Giant_599_G:\n{}", story(&all));
    assert_eq!(summoned(&step.friendly).len(), 2, "BG34_Giant_599_G:\n{}", story(&all));
}

// ---- Listeners ----

#[test]
fn summon_listeners_embalmer_deflect_o_bot_and_tormentor() {
    // Timewarped Embalmer golden (BG34_Giant_332_G): two summoned minions get Reborn (2 left).
    // Cadaver Caretaker summons three Skeletons.
    for (id, expect) in [("BG34_Giant_332", vec![true, false, false]), ("BG34_Giant_332_G", vec![true, true, false])] {
        let step = first_death(vec![m("BG30_125").stats(1, 1).kw("TAUNT"), m(id).stats(0, 100)], 5);
        let reborn: Vec<bool> = step.friendly.iter().filter(|u| u.origin_slot.is_none()).map(|u| has(u, Keyword::Reborn)).collect();
        assert_eq!(reborn, expect, "{id}");
    }
    // Deflect-o-Bot golden (TB_BaconUps_123): a Mech summoned in combat (Cord Puller's Microbot):
    // +4 Attack and Divine Shield.
    let step = first_death(vec![m("BG29_611").stats(1, 1).kw("TAUNT").without("DIVINE_SHIELD"), m("TB_BaconUps_123").stats(0, 100).without("DIVINE_SHIELD")], 5);
    let bot = ours(&step, 1).unwrap();
    assert_eq!((bot.attack, bot.health), (4, 100), "TB_BaconUps_123");
    assert!(has(bot, Keyword::DivineShield), "TB_BaconUps_123");
    // Tainted Tormentor golden (BG37_049_G): a summoned Aberration (Underrot Spawn's Tentacle)
    // gets +6 Attack, compared with the same fight without it.
    let tentacle = |listener: M| summoned(&first_death(vec![m("BG36_116").stats(1, 1).kw("TAUNT"), listener.stats(0, 100)], 5).friendly);
    let (with, without) = (tentacle(m("BG37_049_G")), tentacle(v("NONE", 0, 100)));
    assert_eq!((with.len(), without.len()), (1, 1));
    assert_eq!((with[0].0 - without[0].0, with[0].1 - without[0].1), (6, 0), "BG37_049_G");
}

#[test]
fn chimera_golden_buffs_one_minion_of_each_type_twice() {
    // BG34_Giant_679_G: whenever it takes damage, a friendly minion of each type +2/+1, twice.
    // One Beast and one Mech next to it: each +4/+2 per hit; the typeless minion nothing. (The
    // Chimera is every type and also gets +4/+2 for one of the types left: cinder's reading.)
    let s = fight(side(vec![m("BG34_Giant_679_G").stats(0, 100).kw("TAUNT"), v("BEAST", 0, 50), v("MECHANICAL", 0, 50), v("NONE", 0, 50)]), wall(1));
    let all = steps(&s, 0);
    let step = all.iter().find(|st| st.active_attacker.is_some_and(|(side, _)| side == 1)).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(step, &[1, 2, 3]), [(4, 52), (4, 52), (0, 50)], "BG34_Giant_679_G:\n{}", story(&all));
}

#[test]
fn hardlight_golden_gains_twice_the_prevented_damage() {
    // BG37_176_G: after a friendly Divine Shield prevents damage, gain twice that much Attack.
    // The 7-Attack enemy breaks the Taunt's shield: +14.
    let s = fight(side(vec![v("NONE", 0, 50).kw("TAUNT").kw("DIVINE_SHIELD"), m("BG37_176_G").stats(0, 100)]), wall(7));
    let all = steps(&s, 0);
    let step = all.iter().find(|st| ours(st, 0).is_some_and(|u| !has(u, Keyword::DivineShield))).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(our_stats(step, &[1]), [(14, 100)], "BG37_176_G:\n{}", story(&all));
}

#[test]
fn scarlet_survivor_golden_gets_divine_shield_at_six_attack() {
    for (attack, shield) in [(5, true), (4, false)] {
        let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("BG35_814_G").stats(attack, 3)], 5);
        assert_eq!(has(ours(&step, 1).unwrap(), Keyword::DivineShield), shield, "BG35_814_G from {attack}");
    }
}

#[test]
fn mishmash_golden_gains_twice_what_the_amalgam_gains() {
    // TB_BaconShop_HERO_33_Buddy_G: whenever your Amalgam gains stats, this gains them twice.
    // Lost Spirit: +1 Attack to all; Mishmash gets its own +1 and twice the Amalgam's.
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("TB_BaconShop_HP_033t").stats(0, 50), m("TB_BaconShop_HERO_33_Buddy_G").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1, 2]), [(1, 50), (3, 100)], "TB_BaconShop_HERO_33_Buddy_G");
}

#[test]
fn sanlayn_scribe_golden_grows_when_a_scribe_dies() {
    // BGDUO31_208_G: +8/+8 for each of your team's San'layn Scribes that died this game: a normal
    // Scribe dies in this combat.
    let step = first_death(vec![m("BGDUO31_208").stats(1, 1).kw("TAUNT"), m("BGDUO31_208_G").stats(8, 100)], 5);
    assert_eq!(our_stats(&step, &[1]), [(16, 108)], "BGDUO31_208_G");
}

#[test]
fn crypt_crawler_golden_mission() {
    // BG37_042_G: once 15 friendly minions die (37.2.2; 18 before), your Undead have +20 Attack this game.
    let s = fight(side(vec![v("NONE", 0, 1).kw("TAUNT"), m("BG37_042_G").stats(0, 500), v("UNDEAD", 0, 50), v("NONE", 0, 50)]), wall(5));
    let mission = s.friendly.minions[1].combat_mission;
    assert_eq!(mission, Some(CombatMission { event: CombatMissionEvent::FriendlyDeath, remaining: 15, reward: CombatMissionReward::ImproveUndeadAttack { attack: 20 } }), "BG37_042_G");
    // With one death left the reward comes with the first death (15 deaths do not fit in a test
    // fight): the Undead +20, the other minion nothing.
    let mut s = s;
    s.friendly.minions[1].combat_mission.as_mut().unwrap().remaining = 1;
    assert_eq!(our_stats(&after_first_death(&s), &[1, 2, 3]), [(20, 500), (20, 50), (0, 50)], "BG37_042_G");
}

// ---- The Deity ----

#[test]
fn deity_buffs_from_golden_cards() {
    // The Deity (10/10, one Aberration death left) awakens when an Aberration dies.
    // The Shadow of Doubt golden (BG36_109_G): each card added to the hand gives it +10/+10 (37.2.2; +8/+10 before) (Rescue
    // Bot dies first and gets one card).
    let s = with_deity(vec![m("BG36_854").stats(1, 1), v("ABERRATION", 1, 1).kw("TAUNT"), m("BG36_109_G").stats(10, 500)], 5, yshaarj(1));
    assert_eq!(awakened_deity(&s), (20, 20), "BG36_109_G");
    // Drifting Sacrifice golden (BG36_113_G): an Aberration; Deathrattle: Deity +4/+2.
    let s = with_deity(vec![m("BG36_113_G").stats(1, 1), v("NONE", 0, 500)], 5, yshaarj(1));
    assert_eq!(awakened_deity(&s), (14, 12), "BG36_113_G");
    // Timewarped Soldier golden (BG37_Giant_521_G), 37.2.2: "Whenever this gains stats outside
    // combat, also give double the stats to your Deity": in combat the Deity gets nothing (before,
    // Lost Spirit's +1 Attack gave it +2).
    let s = with_deity(vec![m("BG26_GIL_513").stats(1, 1), v("ABERRATION", 1, 1).kw("TAUNT"), m("BG37_Giant_521_G").stats(0, 500)], 5, yshaarj(1));
    assert_eq!(awakened_deity(&s), (10, 10), "BG37_Giant_521_G");
    // Timewarped Converter golden (BG37_Giant_528_G, an Aberration): Deathrattle: Deity +6/+6
    // (37.2.2; +8/+8 before).
    let s = with_deity(vec![m("BG37_Giant_528_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 500)], 10, yshaarj(1));
    assert_eq!(awakened_deity(&s), (16, 16), "BG37_Giant_528_G");
    // C'Thrax Wrecker golden (BGDUO_701_G, an Aberration): Rally and Deathrattle: Deity +8/+8 each.
    let s = with_deity(vec![m("BGDUO_701_G").stats(1, 1), v("NONE", 0, 500)], 5, yshaarj(1));
    assert_eq!(awakened_deity(&s), (26, 26), "BGDUO_701_G");
}

#[test]
fn golden_deities() {
    // Golden C'Thun (BGFYM_000_G): after it awakens, double its stats split among the other
    // minions: 20/20 over two minions, +10/+10 each.
    let cthun = Deity { kind: DeityKind::CThun, golden: true, remaining: 1, attack: 10, health: 10 };
    let s = with_deity(vec![v("ABERRATION", 1, 1), v("NONE", 0, 50), v("NONE", 0, 50)], 5, cthun);
    assert_eq!(our_stats(&after_first_death(&s), &[1, 2]), [(10, 60), (10, 60)], "BGFYM_000_G");
    // Golden N'Zoth (BGFYM_009_G): Taunt; Deathrattle: back to sleep, awakens again after 3 more
    // friendly Aberrations die. The enemy must hit the Taunt Deity; the marker has Stealth.
    let nzoth = Deity { kind: DeityKind::NZoth, golden: true, remaining: 1, attack: 2, health: 2 };
    let mut board = vec![v("ABERRATION", 1, 1)];
    board.extend((0..3).map(|_| v("ABERRATION", 0, 1)));
    board.push(v("NONE", 0, 500).kw("STEALTH"));
    let all = steps(&with_deity(board, 5, nzoth), 0);
    let deity = |st: &ReplayStep| st.friendly.iter().find(|u| u.origin_slot.is_none()).cloned();
    let first = all.iter().find_map(deity).unwrap_or_else(|| panic!("BGFYM_009_G never awoke:\n{}", story(&all)));
    assert!(has(&first, Keyword::Taunt) && first.golden, "BGFYM_009_G: {first:?}");
    let awakenings = all.windows(2).filter(|w| deity(&w[0]).is_none() && deity(&w[1]).is_some()).count();
    assert_eq!(awakenings, 2, "BGFYM_009_G:\n{}", story(&all));
    // Golden Y'Shaarj (BGFYM_011_G): Deathrattle: summon the first 4 Aberrations that died this
    // combat (normal: 2). Four 0-Attack Aberrations die, the Deity awakens and dies.
    let ysh = |golden: bool| Deity { kind: DeityKind::YShaarj, golden, remaining: 4, attack: 1, health: 1 };
    for (golden, count) in [(false, 2), (true, 4)] {
        let mut board: Vec<M> = (1..=4).map(|h| v("ABERRATION", 0, h)).collect();
        board.push(v("NONE", 0, 500).kw("STEALTH"));
        let all = steps(&with_deity(board, 5, ysh(golden)), 0);
        let i = all.iter().position(|st| !summoned(&st.friendly).is_empty()).unwrap_or_else(|| panic!("no Deity:\n{}", story(&all)));
        // (The Deity is the only summon with Attack; the dead Aberrations come back with 0.)
        let back = all[i..].iter().find(|st| !summoned(&st.friendly).is_empty() && summoned(&st.friendly).iter().all(|u| u.0 == 0)).unwrap_or_else(|| panic!("BGFYM_011_G golden {golden}:\n{}", story(&all)));
        let mut got = summoned(&back.friendly);
        got.sort();
        assert_eq!(got.len(), count, "BGFYM_011_G golden {golden}:\n{}", story(&all));
        assert!(got.iter().all(|&(a, h)| a == 0 && (1..=4).contains(&h)), "BGFYM_011_G golden {golden}: {got:?}");
    }
}

#[test]
fn sandy_has_no_teammate_in_a_solo_fight() {
    // Sandy (BGDUO_125, golden BGDUO_125_G): Start of Combat: transform into a (golden) copy of the
    // teammate's highest-Health minion. Duos only: in a solo fight there is no teammate board and
    // it stays as it is.
    for id in ["BGDUO_125", "BGDUO_125_G"] {
        let step = opening(&fight(side(vec![m(id), v("NONE", 0, 50)]), wall(0)), 0);
        assert_eq!(our_stats(&step, &[0]), [(m(id).attack, m(id).health)], "{id}");
    }
}
