//! Round 4, second part: the moderately played cards of coverage/popularity.tsv (buddies, tokens
//! and less played tavern minions), checked against the zhCN card text like tests/cards_round4.rs.

mod common;
use bg_sim_core::{Deity, DeityKind, Keyword, ReplayStep, Scenario};
use common::*;

fn wall(attack: i32) -> Side {
    side(vec![v("NONE", attack, 100_000)])
}

fn first_death(ours: Vec<M>, attack: i32) -> ReplayStep {
    after_first_death(&fight(side(ours), wall(attack)))
}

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

#[test]
fn keyword_only_tokens() {
    use Keyword::*;
    for (id, keywords) in [
        ("BG25_010t", vec![Reborn]),
        ("BG25_010_Gt", vec![Reborn]),
        ("BG26_800t", vec![Taunt]),
        ("BG19_010t", vec![Taunt]),
        ("BGS_034", vec![DivineShield, Reborn]),
        ("TB_BaconUps_149", vec![DivineShield, Reborn]),
        ("BG27_513", vec![Poisonous]),
        ("BG33_318", vec![Venomous]),
        ("BG36_241", vec![DivineShield, Windfury]),
        ("BG31_HERO_811t4", vec![Windfury]),
    ] {
        let s = fight(side(vec![m(id)]), wall(0));
        for k in keywords {
            assert!(s.friendly.minions[0].keywords.contains(&k), "{id} lacks {k:?}");
        }
    }
}

// ---- Deathrattles ----

#[test]
fn summoning_deathrattles() {
    // Beetles are 2/2 without a logged bonus. Forest Rover, Buzzing Vermin: one (golden two).
    // Turquoise Skitterer: your Beetles +5/+5 first (golden +10/+10, two). Remains keeper: three
    // 1/1 Skeletons (golden six). Oathbound buddy: 2 random Undead (golden 4). Dark Paradox: a
    // Golem with its stats (golden: double).
    let dr = |id: &'static str| summoned(&first_death(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5).friendly);
    assert_eq!(dr("BG31_801"), [(2, 2)]);
    assert_eq!(dr("BG31_801_G"), [(2, 2), (2, 2)]);
    assert_eq!(dr("BG31_803"), [(2, 2)]);
    assert_eq!(dr("BG31_803_G"), [(2, 2), (2, 2)]);
    assert_eq!(dr("BG31_809"), [(7, 7)]);
    assert_eq!(dr("BG31_809_G"), [(12, 12), (12, 12)]);
    assert_eq!(dr("BG30_125"), vec![(1, 1); 3]);
    assert_eq!(dr("BG30_125_G"), vec![(1, 1); 6]);
    assert_eq!(dr("TB_BaconShop_HERO_702_Buddy").len(), 2);
    assert_eq!(dr("TB_BaconShop_HERO_702_Buddy_G").len(), 4);
    let golem = |id: &'static str| summoned(&first_death(vec![m(id).stats(10, 2).kw("TAUNT"), v("NONE", 0, 50)], 5).friendly);
    assert_eq!(golem("BG36_360t9"), [(10, 2)]);
    assert_eq!(golem("BG36_360_Gt9"), [(20, 4)]);
    // Ravaging Scorpid: after a friendly minion attacks, your Beetles +4/+4 (golden +8/+8). The
    // vanilla attacks once before the Scorpid dies; a Scorpid that dies in its own attack does
    // not see that attack.
    let scorpid = |id: &'static str| {
        let all = steps(&fight(side(vec![v("NONE", 1, 50), m(id).stats(0, 1).kw("TAUNT")]), wall(1)), 0);
        summoned(&after_our_death(&all, 1).unwrap().friendly)
    };
    assert_eq!(scorpid("BG36_209"), [(6, 6)]);
    assert_eq!(scorpid("BG36_209_G"), [(10, 10), (10, 10)]);
    assert_eq!(dr("BG36_209"), [(2, 2)]);
}

#[test]
fn buffing_deathrattles() {
    // Tasty Lobster: a random friendly Beast +2/+1 (golden +4/+2). Eudora: your minions +8/+8
    // (golden twice). Nadina: 3 friendly Dragons get Divine Shield (golden 6).
    for (id, a, h) in [("BG36_202", 2, 1), ("BG36_202_G", 4, 2)] {
        let step = first_death(vec![m(id).stats(1, 1).kw("TAUNT"), v("BEAST", 0, 50), v("NONE", 0, 50)], 5);
        assert_eq!(our_stats(&step, &[1, 2]), [(a, 50 + h), (0, 50)], "{id}");
    }
    for (id, gain) in [("BG33_828", 8), ("BG33_828_G", 16)] {
        let step = first_death(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
        assert_eq!(our_stats(&step, &[1]), [(gain, 50 + gain)], "{id}");
    }
    for (id, shields) in [("BGS_040", 3), ("TB_BaconUps_154", 4)] {
        let mut board = vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)];
        board.extend((0..4).map(|_| v("DRAGON", 0, 50)));
        let step = first_death(board, 5);
        let shielded: Vec<bool> = step.friendly.iter().map(|u| has(u, Keyword::DivineShield)).collect();
        assert!(!shielded[0], "{id}: a non-Dragon got a shield");
        assert_eq!(shielded.iter().filter(|x| **x).count(), shields, "{id}");
    }
    // Fallen... (BG35_342): +4/+2 for each Deathrattle you triggered (golden +8/+4).
    for (id, a, h) in [("BG35_342", 4, 2), ("BG35_342_G", 8, 4)] {
        let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(1 + a, 100 + h)], "{id}");
    }
    // Elementium Squirrel Bomb: 4 damage to a random enemy for each of your Mechs that died this
    // combat, itself included (golden 8). It also hit the enemy for 1 with its attack.
    for (id, damage) in [("TB_BaconShop_HERO_17_Buddy", 4), ("TB_BaconShop_HERO_17_Buddy_G", 8)] {
        let step = first_death(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
        assert_eq!(step.opponent[0].health, 100_000 - 1 - damage, "{id}");
    }
}

#[test]
fn deathrattles_and_avenges_that_put_cards_into_the_hand() {
    // Peggy gives the marker Pirate +2/+2 per card. BG34_171: a random Volumizer (golden 2);
    // N'raqi sapper BG36_103: a spell (golden 2).
    for (id, cards) in [("BG34_171", 1), ("BG34_171_G", 2), ("BG36_103", 1), ("BG36_103_G", 2)] {
        let step = first_death(vec![m(id).stats(0, 1).kw("TAUNT"), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)], 5);
        assert_eq!(our_stats(&step, &[2]), [(2 * cards, 500 + 2 * cards)], "{id}");
    }
    // Mothership and Drustfallen Butcher: Avenge (4): get one card (golden two).
    for (id, cards) in [("BG31_HERO_802pt7", 1), ("BG31_HERO_802pt7_G", 2), ("BG32_324", 1), ("BG32_324_G", 2)] {
        let mut board: Vec<M> = (0..4).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
        board.extend([m(id).stats(0, 500), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]);
        let all = steps(&fight(side(board), wall(1)), 0);
        assert_eq!(our_stats(&death_resolution(&all, 3).1, &[6]), [(0, 500)], "{id}: before the fourth death");
        let gained = our_stats(&death_resolution(&all, 4).1, &[6])[0].0;
        assert!(gained >= 2 && gained <= 2 * cards && (id.starts_with("BG31") || gained == 2 * cards), "{id}: {gained}");
    }
}

#[test]
fn sneeds_new_shredder_summons_from_the_hand() {
    let hand = || vec![v("NONE", 1, 5), v("NONE", 1, 9), v("NONE", 1, 7)];
    for (id, expect) in [("BG21_HERO_030t", vec![(1, 9)]), ("BG21_HERO_030t_G", vec![(1, 9), (1, 7)])] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)]).hand(hand()), wall(5));
        let step = after_first_death(&s);
        assert_eq!(summoned(&step.friendly), expect, "{id}");
        assert!(step.friendly.iter().filter(|u| u.origin_slot.is_none()).all(|u| has(u, Keyword::DivineShield)), "{id}");
    }
}

#[test]
fn faceless_converter_buffs_the_deity() {
    // BG36_318: Deathrattle: your Deity +2/+1 (golden +4/+2) when no Tavern spell was cast.
    for (id, a, h) in [("BG36_318", 2, 1), ("BG36_318_G", 4, 2)] {
        let mut s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 500)]), wall(10));
        s.friendly.deity = Some(Deity { kind: DeityKind::YShaarj, golden: false, remaining: 1, attack: 10, health: 10 });
        assert_eq!(summoned(&after_first_death(&s).friendly), [(10 + a, 10 + h)], "{id}");
    }
}

// ---- Avenge ----

#[test]
fn avenges_of_the_middle_tier() {
    let board = |last: M| {
        let mut b: Vec<M> = (0..5).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
        b.push(last);
        b
    };
    // BG34_405: Avenge (3): gain Divine Shield; it has Taunt while it has the shield.
    let all = steps(&fight(side(board(m("BG34_405").stats(0, 500))), wall(1)), 0);
    let (before, after) = (death_resolution(&all, 2).1, death_resolution(&all, 3).1);
    let (b, a) = (ours(&before, 5).unwrap(), ours(&after, 5).unwrap());
    assert!(!has(b, Keyword::DivineShield) && !has(b, Keyword::Taunt), "{:?}", b.keywords);
    assert!(has(a, Keyword::DivineShield) && has(a, Keyword::Taunt), "{:?}", a.keywords);
    // Eternal Tycoon: Avenge (5): summon an Eternal Knight (4/2, +4/+2 per dead Knight; golden
    // Tycoon: a golden 8/4 one) that attacks at once.
    for (id, stats) in [("BG34_403", (4, 2)), ("BG34_403_G", (8, 4))] {
        let all = steps(&fight(side(board(m(id).stats(0, 500))), wall(1)), 0);
        let i = all.iter().position(|st| !summoned(&st.friendly).is_empty()).unwrap_or_else(|| panic!("{id}: no Knight\n{}", story(&all)));
        assert_eq!(summoned(&all[i].friendly), [stats], "{id}");
        let next = &all[i + 1];
        assert!(matches!(next.active_attacker, Some((0, pos)) if all[i].friendly[pos].origin_slot.is_none()), "{id}: the Knight did not attack at once: {}", next.label);
    }
}

// ---- Rally and attack listeners ----

#[test]
fn rallies_of_the_middle_tier() {
    // Glim Guardian: +2 Attack (golden +4). Hydralisk: Attack equal to your tier (golden double).
    // Wolf Pup: your other minions +4/+1 (golden +8/+2).
    for (id, gain) in [("BG29_888", 2), ("BG29_888_G", 4), ("BG31_HERO_811t4", 6), ("BG31_HERO_811t4_G", 12)] {
        assert_eq!(gain_at_first_attack(&fight(side(vec![m(id)]), wall(0)), 0, 0), (gain, 0), "{id}");
    }
    for (id, a, h) in [("BG36_207", 4, 1), ("BG36_207_G", 8, 2)] {
        let s = fight(side(vec![m(id), v("NONE", 0, 50)]), wall(0));
        assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((0, 0), (a, h)), "{id}");
    }
    // Flittering Bat: summon a 1/1 Beast (golden two). Hoarding Hyena: a Tasty Lobster (golden: a
    // golden one).
    for (id, expect) in [("BG36_200", vec![(1, 1)]), ("BG36_200_G", vec![(1, 1), (1, 1)]), ("BG36_210", vec![(2, 1)]), ("BG36_210_G", vec![(4, 2)])] {
        let all = steps(&fight(side(vec![m(id)]), wall(0)), 0);
        let at = &our_attacks(&all, 0)[0].1;
        assert_eq!(summoned(&at.friendly), expect, "{id}");
    }
    // Bronze Timewalker BG36_242: get a random Chromadrake (golden 2): Peggy's marker Pirate.
    for (id, cards) in [("BG36_242", 1), ("BG36_242_G", 2)] {
        let s = fight(side(vec![m(id), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]), wall(0));
        assert_eq!(gain_at_first_attack(&s, 0, 2), (2 * cards, 2 * cards), "{id}");
    }
    // Ragegill Spitter BG33_318: another friendly Murloc gets Venomous (golden: two others).
    for (id, count) in [("BG33_318", 1), ("BG33_318_G", 2)] {
        let all = steps(&fight(side(vec![m(id), v("MURLOC", 0, 50), v("MURLOC", 0, 50), v("NONE", 0, 50)]), wall(0)), 0);
        let at = &our_attacks(&all, 0)[0].1;
        let venomous: Vec<bool> = at.friendly.iter().skip(1).map(|u| has(u, Keyword::Venomous)).collect();
        assert_eq!(venomous.iter().filter(|x| **x).count(), count, "{id}");
        assert!(!venomous[2], "{id}: a non-Murloc");
    }
    // Crimson dragon BG36_241: Rally: cast Mighty Dragonbreath (golden: twice). The spell gives
    // +3/+2, once more to a Dragon and once more to a minion with Divine Shield (cinder's reading).
    let s = fight(side(vec![m("BG36_241").without("WINDFURY"), v("NONE", 0, 50)]), wall(0));
    assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((9, 6), (3, 2)));
    let s = fight(side(vec![m("BG36_241_G").without("WINDFURY"), v("NONE", 0, 50)]), wall(0));
    assert_eq!(gain_at_first_attack(&s, 0, 1), (6, 4));
    // Valiant Broodmother BG36_849: Start of Combat: attacks at once (golden twice); Rally: gains
    // Divine Shield.
    for (id, attacks) in [("BG36_849", 1), ("BG36_849_G", 2)] {
        let all = steps(&fight(side(vec![v("NONE", 1, 50), m(id).stats(7, 500)]), side(vec![v("NONE", 0, 100_000), v("NONE", 0, 100_000), v("NONE", 0, 100_000)])), 0);
        let opening: Vec<&ReplayStep> = all.iter().filter(|st| st.active_attacker.is_some()).take(attacks + 1).collect();
        for st in &opening[..attacks] {
            assert_eq!(st.active_attacker, Some((0, 1)), "{id}: {}", st.label);
            assert!(has(&st.friendly[1], Keyword::DivineShield), "{id}");
        }
        assert_ne!(opening[attacks].active_attacker, Some((0, 1)), "{id}: one attack too many");
    }
}

#[test]
fn listeners_on_friendly_attacks() {
    // Cage Gnawer: whenever a friendly Beast attacks, your Beasts +2/+1 (golden +4/+2).
    for (id, a, h) in [("BG36_211", 2, 1), ("BG36_211_G", 4, 2)] {
        let s = fight(side(vec![v("BEAST", 1, 50), m(id).stats(0, 100), v("NONE", 0, 50)]), wall(0));
        assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1), gain_at_first_attack(&s, 0, 2)), ((a, h), (a, h), (0, 0)), "{id}");
    }
    // Roaring Recruiter: another friendly Dragon that attacks gets +3/+1 (golden +6/+2).
    for (id, a, h) in [("BG29_816", 3, 1), ("BG29_816_G", 6, 2)] {
        let s = fight(side(vec![v("DRAGON", 1, 50), m(id).stats(0, 100)]), wall(0));
        assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((a, h), (0, 0)), "{id}");
    }
    // Prodigious Tusker: plays a Blood Gem on another friendly minion that attacks (golden 2).
    for (id, gems) in [("BG33_430", 1), ("BG33_430_G", 2)] {
        let s = fight(side(vec![v("NONE", 1, 50), m(id).stats(0, 100)]).gems(1, 1), wall(0));
        assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((gems, gems), (0, 0)), "{id}");
    }
    // Devout satyr BG33_155: after another friendly Demon deals damage, +2/+2 (golden +4/+4).
    for (id, gain) in [("BG33_155", 2), ("BG33_155_G", 4)] {
        let s = fight(side(vec![v("DEMON", 1, 50), m(id).stats(0, 100)]), wall(0));
        assert_eq!(gain_at_first_attack(&s, 0, 1), (gain, gain), "{id}");
    }
    // Deathstrider: after a friendly Rally minion attacks, trigger your left-most Deathrattle
    // (golden twice): Lost Spirit's +1 Attack to all, on top of Glim Guardian's own +2.
    for (id, times) in [("BG36_208", 1), ("BG36_208_G", 2)] {
        let s = fight(side(vec![m("BG26_GIL_513").stats(0, 50), m("BG29_888"), m(id).stats(0, 100)]), wall(0));
        assert_eq!((gain_at_first_attack(&s, 1, 0), gain_at_first_attack(&s, 1, 1), gain_at_first_attack(&s, 1, 2)), ((times, 0), (2 + times, 0), (times, 0)), "{id}");
    }
    // BG36_102: after it attacks, its Attack as damage to the highest-Health enemy (golden: double).
    for (id, damage) in [("BG36_102", 4), ("BG36_102_G", 8)] {
        let all = steps(&fight(side(vec![m(id).stats(4, 500)]), side(vec![v("NONE", 0, 100).kw("TAUNT"), v("NONE", 0, 200)])), 0);
        let at = &our_attacks(&all, 0)[0].1;
        let after = &all[at.step_index + 1..].iter().find(|st| st.active_attacker.is_some()).map(|st| st.clone());
        let seen: Vec<Vec<(i32, i32)>> = [Some(at.clone()), after.clone()].into_iter().flatten().map(|st| stats(&st.opponent)).collect();
        assert!(seen.iter().any(|o| o[0] == (0, 96) && o[1].1 <= 200 - damage && o[1].1 > 200 - damage - 5), "{id}: {seen:?}");
    }
    // Wandering Treant: whenever a friendly Taunt minion is attacked, your minions +1/+1 (golden
    // +2/+2).
    for (id, gain) in [("TB_BaconShop_HERO_95_Buddy", 1), ("TB_BaconShop_HERO_95_Buddy_G", 2)] {
        let all = steps(&fight(side(vec![v("NONE", 0, 50).kw("TAUNT"), m(id).stats(0, 100)]), wall(1)), 0);
        let at = all.iter().find(|st| st.active_attacker.is_some()).unwrap();
        assert_eq!(stats(&at.friendly), [(gain, 50 + gain - 1), (gain, 100 + gain)], "{id}");
    }
    // Icehowl: after a friendly minion kills an enemy, +3 Health (golden +6).
    for (id, gain) in [("BG20_HERO_100_Buddy", 3), ("BG20_HERO_100_Buddy_G", 6)] {
        let all = steps(&fight(side(vec![v("NONE", 5, 50), m(id).stats(0, 100)]), side(vec![v("NONE", 0, 1), v("NONE", 0, 1), v("NONE", 0, 1)])), 0);
        assert_eq!(our_stats(&death_resolution(&all, 1).1, &[1]), [(0, 100 + gain)], "{id}");
    }
}

// ---- Listeners on deaths, stat gains, Reborn and spells ----

#[test]
fn buddies_that_react_to_deaths_and_stat_gains() {
    // Shadowy Construct: gains the max stats of a friendly minion that dies, once per combat
    // (golden twice). Two 7/3 Taunts die.
    for (id, times) in [("BG25_HERO_103_Buddy", 1), ("BG25_HERO_103_Buddy_G", 2)] {
        let all = steps(&fight(side(vec![v("NONE", 7, 3).kw("TAUNT"), v("NONE", 7, 3).kw("TAUNT"), m(id).stats(0, 100)]), wall(5)), 0);
        assert_eq!(our_stats(&death_resolution(&all, 2).1, &[2]), [(7 * times, 100 + 3 * times)], "{id}");
    }
    // Monstrosity: after a friendly minion dies, gain its Attack (golden twice).
    for (id, times) in [("BG20_HERO_282_Buddy", 1), ("BG20_HERO_282_Buddy_G", 2)] {
        let step = first_death(vec![v("NONE", 7, 1).kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(7 * times, 100)], "{id}");
    }
    // Lost Spirit gives every minion +1 Attack. Sinestra: a minion that gains Attack gets +1
    // Health (golden +2). Tentacle of C'Thun: +1/+1 after a different minion gains stats (golden
    // +2/+2).
    let after = |id: &'static str| our_stats(&first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m(id).stats(0, 100), v("NONE", 0, 50)], 5), &[1, 2]);
    assert_eq!(after("TB_BaconShop_HERO_52_Buddy"), [(1, 101), (1, 51)]);
    assert_eq!(after("TB_BaconShop_HERO_52_Buddy_G"), [(1, 102), (1, 52)]);
    assert_eq!(after("TB_BaconShop_HERO_29_Buddy"), [(2, 101), (1, 50)]);
    assert_eq!(after("TB_BaconShop_HERO_29_Buddy_G"), [(3, 102), (1, 50)]);
    // Titanic Guardian: gains the Health another friendly minion gains (golden double); Moroes
    // gives the one Undead +4/+6.
    for (id, gain) in [("TB_BaconShop_HERO_39_Buddy", 6), ("TB_BaconShop_HERO_39_Buddy_G", 12)] {
        let step = first_death(vec![m("BG28_304").stats(1, 1).kw("TAUNT").without("REBORN"), v("UNDEAD", 0, 50), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1, 2]), [(4, 56), (0, 100 + gain)], "{id}");
    }
    // Eternal Knight: +4/+2 for each friendly Eternal Knight that died (golden +8/+4).
    for (id, a, h) in [("BG25_008", 4, 2), ("BG25_008_G", 8, 4)] {
        let step = first_death(vec![m("BG25_008").stats(4, 1).kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(a, 100 + h)], "{id}");
    }
    // Tamuzo (the buddy): doubles the stats of a minion you summon in combat (golden: triples).
    for (id, stats) in [("BG23_HERO_201_Buddy", (6, 6)), ("BG23_HERO_201_Buddy_G", (9, 9))] {
        let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(summoned(&step.friendly), [stats], "{id}");
    }
    // Baby Y'Shaarj: after you summon a minion of your tier (1 here: the Chicken), your minions
    // +1/+1 (golden +2/+2); a summon of another tier does nothing.
    for (id, gain) in [("TB_BaconShop_HERO_92_Buddy", 1), ("TB_BaconShop_HERO_92_Buddy_G", 2)] {
        for (tier, gain) in [(1, gain), (6, 0)] {
            let mut ours = side(vec![m("BG26_RLK_833").kw("TAUNT"), m(id).stats(0, 100)]);
            ours.tier = Some(tier);
            let step = after_first_death(&fight(ours, wall(5)));
            assert_eq!(our_stats(&step, &[1]), [(gain, 100 + gain)], "{id} at tier {tier}");
        }
    }
}

#[test]
fn reborn_listeners_of_the_middle_tier() {
    // Risen Rider (2/1) dies and is Reborn as 2/1. Al'Akir's buddy gives the Reborn minion its
    // Attack (golden: double). Stylish phantom BG36_515: your right-most Undead gains the Reborn
    // minion's Attack as stats (golden: double). BG36_514: Divine Shield and +8/+8 (golden +16).
    for (id, gain) in [("TB_BaconShop_HERO_22_Buddy", 8), ("TB_BaconShop_HERO_22_Buddy_G", 16)] {
        let all = steps(&fight(side(vec![m("BG25_001").stats(2, 1), m(id).stats(8, 100_000)]), wall(1)), 0);
        assert_eq!(summoned(&after_our_death(&all, 0).unwrap().friendly), [(2 + gain, 1)], "{id}");
    }
    for (id, gain) in [("BG36_515", 2), ("BG36_515_G", 4)] {
        let step = first_death(vec![m("BG25_001").stats(2, 1), v("NONE", 0, 50), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1, 2]), [(0, 50), (gain, 100 + gain)], "{id}");
    }
    for (id, gain) in [("BG36_514", 8), ("BG36_514_G", 16)] {
        let step = first_death(vec![m("BG25_001").stats(2, 1), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(gain, 100 + gain)], "{id}");
        assert!(has(ours(&step, 1).unwrap(), Keyword::DivineShield), "{id}");
    }
}

#[test]
fn tavern_spell_modifiers_of_the_middle_tier() {
    // Timewarped Goldrinn (a 1/1 Taunt here) dies first and its Deathrattle casts Goldrinn's
    // Blessing twice: +2/+2 to our Beasts each (37.2.2), plus what the modifiers add. (Before
    // 37.2.2 this test cast one +1/+1 Blessing with Timewarped Cage Gnawer, which now has an Avenge.)
    let blessing = |first: M| {
        let step = first_death(vec![m("BG34_Giant_362").stats(1, 1).kw("TAUNT"), first.stats(0, 100), v("BEAST", 0, 50)], 5);
        let got = our_stats(&step, &[1, 2]);
        ((got[0].0, got[0].1 - 100), (got[1].0, got[1].1 - 50))
    };
    // Humongous: Tavern spells give +1/+2 more (golden +2/+4).
    assert_eq!(blessing(m("BG32_341")).1, (2 * 3, 2 * 4));
    assert_eq!(blessing(m("BG32_341_G")).1, (2 * 4, 2 * 6));
    // Cruel Mindflayer: itself +1/+2 per Tavern spell (golden +2/+4).
    assert_eq!(blessing(m("BG36_108")), ((2, 4), (4, 4)));
    assert_eq!(blessing(m("BG36_108_G")), ((4, 8), (4, 4)));
    // Charging Czarina: your minions with Divine Shield +4 Attack (golden +8).
    assert_eq!(blessing(m("BG28_741")), ((8, 0), (4, 4)));
    assert_eq!(blessing(m("BG28_741_G")), ((16, 0), (4, 4)));
    // Deathrattles that improve Tavern spells for the rest of the game: Dark Puppeteer +4 Health
    // (golden +8), Friendly ghoul BG32_880 +1 Attack (golden +2). They die first, Goldrinn second.
    let after_death = |dying: &'static str| {
        let s = fight(side(vec![m(dying).stats(1, 1).kw("TAUNT"), m("BG34_Giant_362").stats(1, 1).kw("TAUNT"), v("BEAST", 0, 5000)]), wall(1));
        let all = steps(&s, 0);
        let (before, after) = death_resolution(&all, 2);
        assert!(ours(&before, 1).is_some() && ours(&after, 1).is_none(), "{dying}: Goldrinn dies second:\n{}", story(&all));
        let (b, a) = (ours(&before, 2).unwrap(), ours(&after, 2).unwrap());
        (a.attack - b.attack, a.health - b.health)
    };
    assert_eq!(after_death("BG36_104"), (2 * 2, 2 * 6));
    assert_eq!(after_death("BG36_104_G"), (2 * 2, 2 * 10));
    assert_eq!(after_death("BG32_880"), (2 * 3, 2 * 2));
    assert_eq!(after_death("BG32_880_G"), (2 * 4, 2 * 2));
}

// ---- Start of Combat ----

#[test]
fn start_of_combat_of_the_middle_tier() {
    // Elder Taggawag: with 4 different types, gains the highest Attack and Health among your
    // minions (golden: double); with 3 types nothing.
    for (id, mult) in [("TB_BaconShop_HERO_14_Buddy", 1), ("TB_BaconShop_HERO_14_Buddy_G", 2)] {
        let four = vec![m(id), v("BEAST", 9, 1), v("MECHANICAL", 1, 8), v("UNDEAD", 1, 1), v("DRAGON", 1, 1)];
        assert_eq!(our_stats(&opening(&fight(side(four), wall(0)), 0), &[0]), [(m(id).attack + 9 * mult, m(id).health + 8 * mult)], "{id}");
        let three = vec![m(id), v("BEAST", 9, 1), v("MECHANICAL", 1, 8), v("UNDEAD", 1, 1)];
        assert_eq!(our_stats(&opening(&fight(side(three), wall(0)), 0), &[0]), [(m(id).attack, m(id).health)], "{id}");
    }
    // Master Gadrin: the minion to its left gains Health equal to its Attack (golden: both sides).
    let s = fight(side(vec![v("NONE", 7, 3), m("BG20_HERO_201_Buddy"), v("NONE", 5, 5)]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[0, 2]), [(7, 10), (5, 5)]);
    let s = fight(side(vec![v("NONE", 7, 3), m("BG20_HERO_201_Buddy_G"), v("NONE", 5, 5)]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[0, 2]), [(7, 10), (5, 10)]);
    // All-seeing Elder: gains the left-most minion's Attack and the right-most's Health (golden:
    // twice).
    for (id, times) in [("BG33_300", 1), ("BG33_300_G", 2)] {
        let s = fight(side(vec![v("NONE", 7, 1), m(id), v("NONE", 1, 9)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[1]), [(m(id).attack + 7 * times, m(id).health + 9 * times)], "{id}");
    }
    // Ultraviolet Ascendant: your other Elementals +4/+4 (golden +8/+8). Hope's herald BG36_364:
    // your minions +4/+3 (golden +8/+6). Both without a logged improvement.
    for (id, gain) in [("BG31_810", 4), ("BG31_810_G", 8)] {
        let s = fight(side(vec![m(id), v("ELEMENTAL", 1, 50), v("NONE", 1, 50)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[0, 1, 2]), [(m(id).attack, m(id).health), (1 + gain, 50 + gain), (1, 50)], "{id}");
    }
    for (id, a, h) in [("BG36_364", 4, 3), ("BG36_364_G", 8, 6)] {
        let s = fight(side(vec![m(id), v("NONE", 1, 50)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[0, 1]), [(m(id).attack + a, m(id).health + h), (1 + a, 50 + h)], "{id}");
    }
    // Ultralisk: its stats double (golden: triple).
    for (id, mult) in [("BG31_HERO_811t10", 2), ("BG31_HERO_811t10_G", 3)] {
        let s = fight(side(vec![m(id).stats(5, 7)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[0]), [(5 * mult, 7 * mult)], "{id}");
    }
}

#[test]
fn hand_buffs_from_kills_show_on_the_summoned_hand_minion() {
    // Murky BG27_023: whenever it kills a minion, a hand minion gets +3/+3 (golden +6/+6).
    // Tidemaster BG27_513 (Poisonous): when it attacks and kills, a hand minion gets the dead
    // minion's max stats (golden: double). The hand minion (1/1) is then summoned by Timewarped
    // Bassgill; in the trials where we attack first it carries the buff.
    for (id, expect) in [("BG27_023", (4, 4)), ("BG27_023_G", (7, 7)), ("BG27_513", (3, 31)), ("BG27_513_G", (5, 61))] {
        let ours = side(vec![m(id).stats(50, 1000), m("BG34_Giant_071").stats(0, 1).kw("TAUNT")]).hand(vec![v("NONE", 1, 1)]);
        let s = fight(ours, side(vec![v("NONE", 2, 30).kw("TAUNT"), v("NONE", 2, 100_000)]));
        let found = find_step(&s, 30, |st| summoned(&st.friendly) == [expect]);
        assert!(found.is_some(), "{id}: no hand minion with {expect:?}");
    }
}
