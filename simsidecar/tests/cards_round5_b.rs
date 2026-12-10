//! Round 5, group B: implemented cards that were never checked (mostly golden versions and
//! tokens), checked against the zhCN card text like tests/cards_round4.rs. Golden values come from
//! the golden card text itself.

mod common;
use bg_sim_core::{Keyword, ReplayStep, Scenario};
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

fn four_deaths_then(last: M) -> Vec<M> {
    let mut ours: Vec<M> = (0..4).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    ours.push(last);
    ours
}

/// What our slot gained in the first attack of our `attacker` slot: (Attack, Health).
fn gain_at_first_attack(s: &Scenario, attacker: usize, slot: usize) -> (i32, i32) {
    let all = steps(s, 0);
    let attacks = our_attacks(&all, attacker);
    let (before, at) = attacks.first().unwrap_or_else(|| panic!("no attack:\n{}", story(&all)));
    let (b, a) = (ours(before, slot).unwrap(), ours(at, slot).unwrap());
    (a.attack - b.attack, a.health - b.health)
}

/// What our slot-1 Razorfen Vineweaver gained from the 4 Blood Gems of its first Rally, the 1
/// damage of the attack itself added back.
fn vineweaver_first_attack(all: &[ReplayStep]) -> (i32, i32) {
    let attacks = our_attacks(all, 1);
    let (before, at) = attacks.first().unwrap_or_else(|| panic!("no attack:\n{}", story(all)));
    let (b, a) = (ours(before, 1).unwrap(), ours(at, 1).unwrap());
    (a.attack - b.attack, a.health - b.health + 1)
}

fn sorted(mut v: Vec<(i32, i32)>) -> Vec<(i32, i32)> {
    v.sort_unstable();
    v
}

// ---- keyword-only cards ----

#[test]
fn keyword_only_cards_and_tokens() {
    // Ozumat's Tentacles (golden), the golden Magnetic Demon-Mechs, the golden Cubling; plus the
    // keyword part of cards whose other text is tested below or acts outside combat: Persistent
    // Poet (keeping stats/keywords is after combat), Straight Shot, Mantid Queen, Viper, Lurker,
    // Void Ray, Steadfast Spirit.
    use Keyword::*;
    for (id, keywords) in [
        ("BG23_HERO_201pt_G", vec![Taunt]),
        ("BG23_HERO_201pt2_G", vec![Taunt]),
        ("BG23_HERO_201pt3_G", vec![Taunt]),
        ("BG23_HERO_201pt4_G", vec![Taunt]),
        ("BG23_HERO_201pt6_G", vec![Taunt]),
        ("BG25_807t_G", vec![Windfury]),
        ("BG25_807t2_G", vec![Taunt]),
        ("BG25_807t3_G", vec![Reborn]),
        ("BG25_807t4_G", vec![DivineShield]),
        ("BG26_800_Gt", vec![Taunt]),
        ("BG29_813_G", vec![DivineShield]),
        ("BG25_016_G", vec![DivineShield, Windfury]),
        ("BG22_402_G", vec![Venomous]),
        ("BG31_HERO_811t8_G", vec![Venomous]),
        ("BG31_HERO_811t7_G", vec![Stealth]),
        ("BG31_HERO_802pt5_G", vec![DivineShield]),
        ("BG28_306_G", vec![Reborn]),
    ] {
        let s = fight(side(vec![m(id)]), wall(0));
        let unit = &s.friendly.minions[0];
        for k in keywords {
            assert!(unit.keywords.contains(&k), "{id} lacks {k:?}: {:?}", unit.keywords);
        }
    }
    // Golden Baltharak comes back with its printed Attack (20) and 1 Health.
    let step = first_death(vec![m("BG25_807t3_G").stats(30, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), [(20, 1)]);
    // Junk Jouster (BG34_175_G) "after you Magnetize a minion, give your minions +10/+10": no card
    // of the pool magnetizes in combat (coverage notes), so nothing to test in combat.
}

// ---- Deathrattles ----

#[test]
fn golden_manasaber_summons_four_cublings() {
    // Golden text: four 0/1 Cublings with Taunt (not two golden 0/2 ones).
    let step = first_death(vec![m("BG26_800_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), vec![(0, 1); 4], "BG26_800_G");
    assert!(step.friendly.iter().filter(|u| u.origin_slot.is_none()).all(|u| has(u, Keyword::Taunt)));
}

#[test]
fn golden_bassgill_summons_two_murlocs_from_the_hand() {
    // Bassgill: the 2 highest-Health Murlocs of the hand (normal: one); the non-Murloc is skipped.
    let hand = || vec![v("MURLOC", 1, 5), v("NONE", 1, 20), v("MURLOC", 1, 9), v("MURLOC", 1, 7)];
    for (id, expect) in [("BG26_350", vec![(1, 9)]), ("BG26_350_G", vec![(1, 7), (1, 9)])] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)]).hand(hand()), wall(5));
        assert_eq!(sorted(summoned(&after_first_death(&s).friendly)), expect, "{id}");
    }
}

#[test]
fn golden_deathrattles_that_buff() {
    // Steadfast Spirit: your minions +2/+2; its Reborn copy comes back after, unbuffed (6/1).
    let step = first_death(vec![m("BG28_306_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(2, 52)]);
    assert_eq!(summoned(&step.friendly), [(6, 1)]);
    // Mummifier: 2 different friendly Undead get Reborn, never a non-Undead.
    let step = first_death(vec![m("BG28_309_G").stats(1, 1).kw("TAUNT"), v("UNDEAD", 0, 50), v("UNDEAD", 0, 50), v("UNDEAD", 0, 50), v("NONE", 0, 50)], 5);
    let reborn: Vec<bool> = [1, 2, 3, 4].iter().map(|&i| has(ours(&step, i).unwrap(), Keyword::Reborn)).collect();
    assert_eq!(reborn.iter().filter(|x| **x).count(), 2, "{reborn:?}");
    assert!(!reborn[3], "a non-Undead got Reborn");
    // Three Lil' Quilboar: 6 Blood Gems on each of your Quilboar (gems are 1/1 here).
    let s = fight(side(vec![m("BG26_867_G").stats(1, 1).kw("TAUNT"), v("QUILBOAR", 1, 50), v("NONE", 1, 50)]).gems(1, 1), wall(5));
    assert_eq!(our_stats(&after_first_death(&s), &[1, 2]), [(7, 56), (1, 50)]);
    // Baneling: its Attack as damage to a random enemy, twice (normal: once); 7 more from the hit.
    for (id, hits) in [("BG31_HERO_811t5", 1), ("BG31_HERO_811t5_G", 2)] {
        let step = first_death(vec![m(id).stats(7, 1).kw("TAUNT")], 5);
        assert_eq!(step.opponent[0].health, 100_000 - 7 - 7 * hits, "{id}");
    }
}

#[test]
fn golden_leeroy_destroys_its_killer() {
    // Only the 5-Attack enemy can kill it; the 0-Attack one stays.
    for id in ["BG23_318", "BG23_318_G"] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)]), side(vec![v("NONE", 5, 100_000), v("NONE", 0, 100_000)]));
        let step = after_first_death(&s);
        assert!(theirs(&step, 0).is_none() && theirs(&step, 1).is_some(), "{id}: {:?}", stats(&step.opponent));
    }
}

#[test]
fn golden_cards_that_put_cards_into_the_hand() {
    // Peggy (BG25_032) gives the marker Pirate +2/+2 per card. Firescale Hoarder: Deathrattle: 2
    // Shiny Rings (the Battlecry is not combat). Roadboar: Rally: 2 Blood Gems (normal: one).
    let step = first_death(vec![m("BG32_820_G").stats(0, 1).kw("TAUNT"), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)], 5);
    assert_eq!(our_stats(&step, &[2]), [(4, 504)], "BG32_820_G");
    for (id, cards) in [("BG20_101", 1), ("BG20_101_G", 2)] {
        let s = fight(side(vec![m(id), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]), wall(0));
        assert_eq!(gain_at_first_attack(&s, 0, 2), (2 * cards, 2 * cards), "{id}");
    }
}

#[test]
fn spirit_raptor_calls_upon_remembered_elements() {
    // Remembered Fire (BG22_HERO_001_Buddy_e2): double the Attack of your left-most minion.
    // Golden: twice (3 -> 6 -> 12); normal once.
    for (id, attack) in [("BG22_HERO_001_Buddy", 6), ("BG22_HERO_001_Buddy_G", 12)] {
        let raptor = m(id).stats(1, 1).kw("TAUNT").ench("BG22_HERO_001_Buddy_e2", &[]);
        let step = first_death(vec![raptor, v("NONE", 3, 50)], 5);
        assert_eq!(our_stats(&step, &[1])[0].0, attack, "{id}");
    }
}

// ---- Blood Gems and Tavern spells ----

/// The improving card dies first; then Razorfen Vineweaver's Rally plays 4 gems (1/1 base) on
/// itself: what the Vineweaver gained.
fn gems_after_death_of(id: &'static str) -> (i32, i32) {
    let all = steps(&fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), m("BG33_883").stats(4, 50)]).gems(1, 1), wall(1)), 0);
    vineweaver_first_attack(&all)
}

#[test]
fn golden_sanguine_champion_improves_blood_gems_by_two_two() {
    // Deathrattle: Blood Gems give an extra +2/+2: 4 gems of 3/3.
    assert_eq!(gems_after_death_of("BG23_017_G"), (12, 12));
}

#[test]
fn golden_prickly_piper_improves_blood_gems_by_two_attack() {
    // Deathrattle: Blood Gems give an extra +2 Attack: 4 gems of 3/1.
    assert_eq!(gems_after_death_of("BG26_160_G"), (12, 4));
}

#[test]
fn golden_blue_whelp_improves_tavern_spells() {
    // Blue Whelp attacks first (Rally: Tavern spells +2 Health more; normal +1), then the enemy
    // kills Timewarped Goldrinn (a 1/1 Taunt here), whose Deathrattle casts Goldrinn's Blessing
    // twice (+2/+2 to Beasts each since 37.2.2). (Before 37.2.2 Timewarped Cage Gnawer cast one
    // +1/+1 Blessing here; it now has an Avenge.)
    for (id, extra) in [("BG33_924", 1), ("BG33_924_G", 2)] {
        let s = fight(side(vec![m(id).stats(1, 100), m("BG34_Giant_362").stats(1, 1).kw("TAUNT"), v("BEAST", 0, 50)]), wall(5));
        let all = steps(&s, 0);
        assert_eq!(all.iter().find_map(|st| st.active_attacker), Some((0, 0)), "{id}: the Whelp attacks first:\n{}", story(&all));
        let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("{id}: Goldrinn never died:\n{}", story(&all)));
        assert_eq!(our_stats(&step, &[2]), [(2 * 2, 50 + 2 * (2 + extra))], "{id}");
    }
}

// ---- Start of Combat ----

#[test]
fn golden_start_of_combat_stat_effects() {
    // Choral Mrrrglr: the stats of all hand minions (golden: twice).
    for (id, times) in [("BG26_354", 1), ("BG26_354_G", 2)] {
        let s = fight(side(vec![m(id)]).hand(vec![v("NONE", 2, 3), v("NONE", 4, 5)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[0]), [(m(id).attack + 6 * times, m(id).health + 8 * times)], "{id}");
    }
    // Immortal golden: double the stats of both neighbors.
    let s = fight(side(vec![v("NONE", 2, 3), m("BG31_HERO_802pt4_G"), v("NONE", 5, 7)]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[1]), [(16 + 14, 16 + 20)]);
    // Fire-forged Evoker golden: your Dragons (itself too) +4/+4; a logged value (NUM_1/NUM_2) is
    // the final value and is not doubled (rulings.md 10).
    let s = fight(side(vec![m("BG32_822_G"), v("DRAGON", 1, 50), v("NONE", 1, 50)]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[0, 1, 2]), [(20, 16), (5, 54), (1, 50)]);
    let evoker = m("BG32_822_G").tag("TAG_SCRIPT_DATA_NUM_1", 10).tag("TAG_SCRIPT_DATA_NUM_2", 10);
    let s = fight(side(vec![evoker, v("DRAGON", 1, 50)]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[0, 1]), [(26, 22), (11, 60)]);
}

#[test]
fn mantid_queen_gains_per_minion_type() {
    // +5/+5 and a random Bonus Keyword per type (golden: twice). Three types: Beast, Mech, Undead
    // (the Queen has none).
    use Keyword::*;
    for (id, times) in [("BG22_402", 1), ("BG22_402_G", 2)] {
        let s = fight(side(vec![m(id), v("BEAST", 1, 50), v("MECHANICAL", 1, 50), v("UNDEAD", 1, 50)]), wall(0));
        let step = opening(&s, 0);
        assert_eq!(our_stats(&step, &[0]), [(m(id).attack + 15 * times, m(id).health + 15 * times)], "{id}");
        let queen = ours(&step, 0).unwrap();
        assert!([Taunt, DivineShield, Reborn, Windfury].iter().any(|k| has(queen, *k)), "{id}: no keyword gained: {:?}", queen.keywords);
    }
}

#[test]
fn whirl_o_tron_copies_the_two_left_most_deathrattles() {
    // Three Lost Spirits (+1 Attack to all); only the two left-most are copied: normal twice
    // (+2), golden copies both twice (+4).
    for (id, gain) in [("BG21_HERO_030_Buddy", 2), ("BG21_HERO_030_Buddy_G", 4)] {
        let board = vec![m(id).stats(1, 1).kw("TAUNT"), m("BG26_GIL_513").stats(0, 50), m("BG26_GIL_513").stats(0, 50), m("BG26_GIL_513").stats(0, 50), v("NONE", 0, 50)];
        let step = first_death(board, 5);
        assert_eq!(our_stats(&step, &[4])[0].0, gain, "{id}");
    }
}

#[test]
fn golden_stitched_salvager_destroys_both_neighbors_and_brings_them_back() {
    let s = fight(side(vec![v("NONE", 3, 7).kw("DIVINE_SHIELD"), m("BG31_999_G").stats(1, 1), v("NONE", 5, 9)]), wall(5));
    let open = opening(&s, 0);
    assert!(ours(&open, 0).is_none() && ours(&open, 2).is_none(), "{:?}", stats(&open.friendly));
    let all = steps(&s, 0);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("{}", story(&all)));
    assert_eq!(summoned(&step.friendly), [(3, 7), (5, 9)], "{}", story(&all));
    assert!(has(&step.friendly[0], Keyword::DivineShield), "the copy lost its Divine Shield");
}

#[test]
fn golden_zergling_summons_two_copies() {
    let s = fight(side(vec![m("BG31_HERO_811t2_G").stats(4, 4)]), wall(0));
    assert_eq!(summoned(&opening(&s, 0).friendly), [(4, 4), (4, 4)]);
}

// ---- Rally, attacks and kills ----

#[test]
fn straight_shot_removes_taunt_reborn_and_resilient_from_its_target() {
    // 37.2.2: "Rally: Remove Taunt, Reborn, and Resilient from the target" (37.2 removed every
    // Bonus Keyword): Windfury and Venomous stay.
    use Keyword::*;
    for id in ["BG25_016", "BG25_016_G"] {
        let enemy = v("NONE", 0, 100).kw("TAUNT").kw("REBORN").kw("RESILIENT").kw("WINDFURY").kw("VENOMOUS");
        let all = steps(&fight(side(vec![m(id).stats(1, 100)]), side(vec![enemy])), 0);
        let (before, at) = our_attacks(&all, 0).into_iter().next().unwrap_or_else(|| panic!("{}", story(&all)));
        for k in [Taunt, Reborn, Resilient, Windfury, Venomous] {
            assert!(has(&before.opponent[0], k), "{id}: the target had no {k:?}: {:?}", before.opponent[0].keywords);
        }
        let target = &at.opponent[0];
        for k in [Taunt, Reborn, Resilient] {
            assert!(!has(target, k), "{id}: target kept {k:?}: {:?}", target.keywords);
        }
        for k in [Windfury, Venomous] {
            assert!(has(target, k), "{id}: target lost {k:?}: {:?}", target.keywords);
        }
    }
}

#[test]
fn golden_colossus_damages_the_targets_neighbors() {
    // 4 to each neighbor (no logged value); a logged NUM_2 is the final value, not doubled.
    let row = || side(vec![v("NONE", 0, 100), v("NONE", 0, 100).kw("TAUNT"), v("NONE", 0, 100)]);
    for (colossus, side_damage) in [(m("BG31_HERO_802pt_G").stats(12, 500), 4), (m("BG31_HERO_802pt_G").stats(12, 500).tag("TAG_SCRIPT_DATA_NUM_2", 10), 10)] {
        let all = steps(&fight(side(vec![colossus]), row()), 0);
        let at = &our_attacks(&all, 0)[0].1;
        assert_eq!(stats(&at.opponent), [(0, 100 - side_damage), (0, 88), (0, 100 - side_damage)]);
    }
}

#[test]
fn golden_void_ray_gives_ten_attack() {
    // A friendly minion attacks: it and the Void Ray +10 Attack.
    let s = fight(side(vec![v("NONE", 3, 30), m("BG31_HERO_802pt5_G").stats(0, 100).without("DIVINE_SHIELD")]), wall(0));
    assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((10, 0), (10, 0)));
}

#[test]
fn golden_zerg_tokens_mutalisk_lurker_and_viper() {
    // Mutalisk: after a friendly minion kills an enemy, +6 Attack (normal +3).
    for (id, gain) in [("BG31_HERO_811t6", 3), ("BG31_HERO_811t6_G", 6)] {
        let all = steps(&fight(side(vec![v("NONE", 5, 50), m(id).stats(0, 100)]), side(vec![v("NONE", 0, 1), v("NONE", 0, 1), v("NONE", 0, 1)])), 0);
        assert_eq!(our_stats(&death_resolution(&all, 1).1, &[1]), [(gain, 100)], "{id}");
    }
    // Lurker: Avenge (1): +2/+2 (normal +1/+1).
    for (id, gain) in [("BG31_HERO_811t7", 1), ("BG31_HERO_811t7_G", 2)] {
        let step = first_death(vec![v("NONE", 0, 1).kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(gain, 100 + gain)], "{id}");
    }
    // Viper: Venomous, Immune while attacking: kills the 1000-Health enemy, takes no damage.
    for id in ["BG31_HERO_811t8", "BG31_HERO_811t8_G"] {
        let all = steps(&fight(side(vec![m(id).stats(4, 4), v("NONE", 0, 50)]), side(vec![v("NONE", 50, 1000)])), 0);
        let (_, at) = our_attacks(&all, 0).into_iter().next().unwrap_or_else(|| panic!("{}", story(&all)));
        assert_eq!(ours(&at, 0).unwrap().health, 4, "{id}: not Immune");
        assert!(death_resolution(&all, 1).1.opponent.is_empty(), "{id}: Venomous did not kill");
    }
}

#[test]
fn golden_battlecruiser_reads_its_upgrades_like_the_normal_one() {
    // Advanced Ballistics (BG31_HERO_801ptde, NUM_1 5): when the ship attacks, the others +5 Attack.
    let ship = m("BG31_HERO_801pt_G").stats(1, 50).ench("BG31_HERO_801ptde", &[("ATTACHED", 100), ("TAG_SCRIPT_DATA_NUM_1", 5)]);
    let s = fight(side(vec![ship, v("NONE", 0, 50)]), wall(0));
    assert_eq!(gain_at_first_attack(&s, 0, 1), (5, 0));
}

// ---- Listeners ----

#[test]
fn listeners_rot_hide_gnoll_many_whelps_and_sentry() {
    // Rot Hide Gnoll: +1 Attack per friendly death this combat (golden +2). Two deaths.
    for (id, per) in [("BG25_013", 1), ("BG25_013_G", 2)] {
        let base = m(id).attack;
        let all = steps(&fight(side(vec![v("NONE", 0, 1).kw("TAUNT"), v("NONE", 0, 1).kw("TAUNT"), m(id).stats(base, 100)]), wall(5)), 0);
        assert_eq!(our_stats(&death_resolution(&all, 1).1, &[2])[0].0, base + per, "{id}");
        assert_eq!(our_stats(&death_resolution(&all, 2).1, &[2])[0].0, base + 2 * per, "{id}");
    }
    // Many Whelps: +4/+4 when a Whelp is summoned (normal +2/+2): an Onyxian Whelp's Reborn.
    for (id, gain) in [("BG22_HERO_305_Buddy", 2), ("BG22_HERO_305_Buddy_G", 4)] {
        let step = first_death(vec![m("BG22_HERO_305t").stats(1, 1).kw("TAUNT").kw("REBORN"), m(id).stats(0, 100)], 5);
        assert_eq!(summoned(&step.friendly).len(), 1, "{id}: no Reborn");
        assert_eq!(our_stats(&step, &[1]), [(gain, 100 + gain)], "{id}");
    }
    // Relentless Sentry golden: Avenge (4): Taunt and Reborn.
    let all = steps(&fight(side(four_deaths_then(m("BG25_003_G").stats(0, 500).kw("STEALTH"))), wall(1)), 0);
    let (before, after) = death_resolution(&all, 4);
    let (b, a) = (ours(&before, 4).unwrap(), ours(&after, 4).unwrap());
    assert!(!has(b, Keyword::Taunt) && !has(b, Keyword::Reborn) && has(a, Keyword::Taunt) && has(a, Keyword::Reborn), "{}", story(&all[..12]));
}

#[test]
fn stalwart_kodo_buffs_summoned_minions() {
    // Foul Egg's 3/3 Chicken gets double (golden: triple) the Kodo's max stats (2/500).
    for (id, mult) in [("BG34_322", 2), ("BG34_322_G", 3)] {
        let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), m(id).stats(2, 500)], 5);
        assert_eq!(summoned(&step.friendly), [(3 + 2 * mult, 3 + 500 * mult)], "{id}");
    }
    // 3 times per combat: two golden Zerglings summon four 1/1 copies; one stays 1/1.
    let s = fight(side(vec![m("BG31_HERO_811t2_G").stats(1, 1), m("BG31_HERO_811t2_G").stats(1, 1), m("BG34_322_G").stats(2, 500)]), wall(0));
    assert_eq!(sorted(summoned(&opening(&s, 0).friendly)), [(1, 1), (7, 1501), (7, 1501), (7, 1501)]);
}
