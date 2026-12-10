//! Round 4 of the coverage work: the most played cards that had a rule but no saved fight to check
//! it against (coverage/popularity.tsv), checked against the zhCN card text and coverage/rulings.md.
//! Every test builds its fight by card id (tests/common), so it also pins the id -> rule mapping
//! and the golden version. Expected values come from the card text unless a comment says otherwise.
//! `wall` is an enemy that never dies; our slot-0 minion is the one that dies first.

mod common;
use bg_sim_core::{Deity, DeityKind, Keyword, Scenario};
use common::*;

/// An enemy with `attack` that outlives the fight.
fn wall(attack: i32) -> Side {
    side(vec![v("NONE", attack, 100_000)])
}

/// Timewarped Goldrinn as a 1/1 Taunt: dies first and casts Goldrinn's Blessing twice.
fn two_blessings() -> M {
    m("BG34_Giant_362").stats(1, 1).kw("TAUNT")
}

/// A 1/1 Taunt that dies first and puts one card into our hand (Rescue Bot: "get a Repair Job").
fn one_card_to_hand() -> M {
    m("BG36_854").stats(1, 1)
}

fn first_death(ours: Vec<M>, attack: i32) -> bg_sim_core::ReplayStep {
    after_first_death(&fight(side(ours), wall(attack)))
}

// ---- keyword-only cards ----

#[test]
fn keyword_only_cards_carry_their_keywords() {
    // Risen Rider (Taunt, Reborn), Faceless Necromancer (Reborn), Plagued Tidewalker (Venomous),
    // the Magnetic Demon-Mechs (Windfury / Reborn / Taunt / Divine Shield), golden versions too.
    use Keyword::*;
    for (id, keywords) in [
        ("BG25_001", vec![Taunt, Reborn]),
        ("BG25_001_G", vec![Taunt, Reborn]),
        ("BG37_512", vec![Reborn]),
        ("BG37_512_G", vec![Reborn]),
        ("BG26_361", vec![Venomous]),
        ("BG26_361_G", vec![Venomous]),
        ("BG25_807t", vec![Windfury]),
        ("BG25_807t3", vec![Reborn]),
        ("BG25_807t2", vec![Taunt]),
        ("BG25_807t4", vec![DivineShield]),
        // Timewarped Poet: Divine Shield; "your Dragons keep ..." acts after combat.
        ("BG34_Giant_314", vec![DivineShield]),
        ("BG34_Giant_314_G", vec![DivineShield]),
    ] {
        let s = fight(side(vec![m(id)]), wall(0));
        let unit = &s.friendly.minions[0];
        for k in keywords {
            assert!(unit.keywords.contains(&k), "{id} lacks {k:?}: {:?}", unit.keywords);
        }
    }
}

#[test]
fn plain_reborn_cards_come_back_with_printed_attack_and_one_health() {
    for (id, attack) in [("BG25_001", 2), ("BG25_001_G", 4), ("BG37_512", 5), ("BG37_512_G", 10), ("BG25_807t3", 10)] {
        let step = first_death(vec![m(id).stats(30, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
        assert_eq!(summoned(&step.friendly), [(attack, 1)], "{id}: {}", step.label);
        assert!(!has(&step.friendly[0], Keyword::Reborn), "{id} kept Reborn");
    }
}

#[test]
fn venomous_kills_once() {
    // Plagued Tidewalker: its first hit kills whatever it damages, then Venomous is gone.
    let s = fight(side(vec![m("BG26_361")]), side(vec![v("NONE", 0, 1000), v("NONE", 0, 1000)]));
    let all = steps(&s, 0);
    assert!(all.iter().any(|st| stats(&st.opponent) == [(0, 998)]), "{}", story(&all[..6]));
}

// ---- Deathrattle multipliers and simple Deathrattles ----

#[test]
fn titus_repeats_deathrattles() {
    // Lost Spirit "give your minions +1 Attack": twice with Titus, three times with golden Titus,
    // once when Titus is dead before it.
    for (titus, gain) in [("BG25_354", 2), ("BG25_354_G", 3)] {
        let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m(titus), v("NONE", 1, 50)], 5);
        let base = m(titus).attack;
        assert_eq!(our_stats(&step, &[1, 2]), [(base + gain, m(titus).health), (1 + gain, 50)], "{titus}");
    }
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), v("NONE", 1, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(2, 50)]);
}

#[test]
fn small_undead_deathrattles() {
    // Foul Egg: a 3/3 Undead Chicken. Wailing Banshee: a random friendly Undead +2/+1 (never a
    // non-Undead). Moroes: your Undead +4/+6 (golden +8/+12), also on the Reborn copy's death.
    let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), [(3, 3)]);
    let step = first_death(vec![m("BG_RLK_957").kw("TAUNT"), v("NONE", 1, 50), v("UNDEAD", 1, 50)], 5);
    assert_eq!(our_stats(&step, &[1, 2]), [(1, 50), (3, 51)]);
    for (id, a, h) in [("BG28_304", 4, 6), ("BG28_304_G", 8, 12)] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("UNDEAD", 1, 50), v("NONE", 1, 50)]), wall(5));
        let all = steps(&s, 0);
        let step = after_our_death(&all, 0).unwrap();
        // The Reborn copy came back after the Deathrattle, so it has no buff.
        assert_eq!(our_stats(&step, &[1, 2]), [(1 + a, 50 + h), (1, 50)], "{id}");
        assert_eq!(summoned(&step.friendly), [(m(id).attack, 1)], "{id}");
        let end = all.iter().rev().find(|st| ours(st, 1).is_some()).unwrap();
        assert!(ours(end, 1).unwrap().attack >= 1 + 2 * a, "{id}: the Reborn copy's Deathrattle did not buff: {}", story(&all));
    }
}

#[test]
fn timewarped_amalgadon_has_its_keywords_and_two_plants() {
    use Keyword::*;
    for (id, plants) in [("BG37_Giant_900", 2), ("BG37_Giant_900_G", 4)] {
        let s = fight(side(vec![m(id)]), wall(0));
        for k in [DivineShield, Taunt, Windfury, Venomous] {
            assert!(s.friendly.minions[0].keywords.contains(&k), "{id} lacks {k:?}");
        }
        let step = first_death(vec![m(id).stats(1, 1).without("DIVINE_SHIELD").without("VENOMOUS"), v("NONE", 0, 50)], 5);
        assert_eq!(summoned(&step.friendly), vec![(1, 1); plants], "{id}");
    }
}

// ---- Tavern spells cast in combat (Goldrinn's Blessing: your Beasts +2/+2 wherever they are;
// +1/+1 before 37.2.2) ----

#[test]
fn tavern_spell_listeners_fire_for_each_blessing_cast_in_combat() {
    let after = |listener: &'static str, other: M| {
        let step = first_death(vec![two_blessings(), m(listener), other], 5);
        let l = m(listener);
        let got = our_stats(&step, &[1, 2]);
        ((got[0].0 - l.attack, got[0].1 - l.health), got[1])
    };
    // Timewarped Goldrinn itself (BG34_Giant_362, see `two_blessings`): two casts (golden: four),
    // +2/+2 each.
    assert_eq!(m("BG34_Giant_362").id, two_blessings().id);
    assert_eq!(after("T_NONE", v("BEAST", 1, 50)), ((0, 0), (5, 54)));
    let step = first_death(vec![m("BG34_Giant_362_G").stats(1, 1).kw("TAUNT"), v("BEAST", 1, 50), v("NONE", 1, 50)], 5);
    assert_eq!(our_stats(&step, &[1, 2]), [(9, 58), (1, 50)]);
    // Timecap'n Hooktail: your minions +1 Attack per cast (golden: twice).
    assert_eq!(after("BG27_005", v("NONE", 1, 50)), ((2, 0), (3, 50)));
    assert_eq!(after("BG27_005_G", v("NONE", 1, 50)), ((4, 0), (5, 50)));
    // Forsaken Weaver: your Undead +3 Attack per cast (golden +6), itself included.
    assert_eq!(after("BG34_692", v("UNDEAD", 1, 50)), ((6, 0), (7, 50)));
    assert_eq!(after("BG34_692_G", v("UNDEAD", 1, 50)), ((12, 0), (13, 50)));
    assert_eq!(after("BG34_692", v("NONE", 1, 50)), ((6, 0), (1, 50)));
    // Sha of Fear: your minions +3/+3 per cast (golden +6/+6).
    assert_eq!(after("BG36_111", v("NONE", 1, 50)), ((6, 6), (7, 56)));
    assert_eq!(after("BG36_111_G", v("NONE", 1, 50)), ((12, 12), (13, 62)));
    // Enchanted Sentinel: Tavern spells give an extra +1/+1 (golden +2/+2): two casts of +3/+3
    // (golden +4/+4).
    assert_eq!(after("BG35_341", v("BEAST", 1, 50)), ((0, 0), (7, 56)));
    assert_eq!(after("BG35_341_G", v("BEAST", 1, 50)), ((0, 0), (9, 58)));
}

#[test]
fn sha_of_fear_and_preacher_buff_the_deity() {
    // The Deity awakens when the last counted Aberration dies and carries the buffs given before.
    let with_deity = |ours: Vec<M>| -> Scenario {
        let mut s = fight(side(ours), wall(5));
        s.friendly.deity = Some(Deity { kind: DeityKind::YShaarj, golden: false, remaining: 1, attack: 10, health: 10 });
        s
    };
    let deity = |s: &Scenario| -> (i32, i32) {
        let all = steps(s, 0);
        let step = all.iter().find(|st| st.friendly.iter().any(|u| u.origin_slot.is_none() && u.attack >= 10)).unwrap_or_else(|| panic!("no Deity:\n{}", story(&all)));
        let u = step.friendly.iter().find(|u| u.origin_slot.is_none() && u.attack >= 10).unwrap();
        (u.attack, u.health)
    };
    // Sha of Fear: +3/+3 per Tavern spell to the Deity too; the Aberration dies after the casts.
    let s = with_deity(vec![two_blessings(), v("ABERRATION", 1, 1).kw("TAUNT"), m("BG36_111").stats(10, 500)]);
    assert_eq!(deity(&s), (16, 16));
    // Vindictive Preacher: Avenge (3): your Deity +7/+7 (golden +14/+14). Three Taunts die first,
    // then the Aberration.
    for (id, gain) in [("BG37_054", 7), ("BG37_054_G", 14)] {
        let mut ours: Vec<M> = (0..3).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
        ours.extend([v("ABERRATION", 0, 1), m(id).stats(0, 500).kw("STEALTH")]);
        assert_eq!(deity(&with_deity(ours)), (10 + gain, 10 + gain), "{id}");
    }
}

/// (before, after) of the n-th death resolution (1-based): the attack step and the step after
/// deaths, Deathrattles and Avenges were resolved.
fn death_resolution(all: &[bg_sim_core::ReplayStep], nth: usize) -> (bg_sim_core::ReplayStep, bg_sim_core::ReplayStep) {
    let i = all.iter().enumerate().filter(|(_, st)| st.label.starts_with("After deaths")).nth(nth - 1).map(|(i, _)| i).unwrap_or_else(|| panic!("no death #{nth}:\n{}", story(all)));
    (all[i - 1].clone(), all[i].clone())
}

/// Four 0/1 Taunts that die one by one to a 1-Attack enemy, then `last`.
fn four_deaths_then(last: M) -> Vec<M> {
    let mut ours: Vec<M> = (0..4).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    ours.push(last);
    ours
}

// ---- Avenge ----

#[test]
fn merciless_warden_hits_the_highest_health_enemy_with_its_attack() {
    // Avenge (4): damage equal to its Attack to the highest-Health enemy; golden: twice.
    for (id, hits) in [("BG37_510", 1), ("BG37_510_G", 2)] {
        let s = fight(side(four_deaths_then(m(id).stats(7, 500).kw("STEALTH"))), side(vec![v("NONE", 1, 1000), v("NONE", 0, 2000)]));
        let all = steps(&s, 0);
        let (before, after) = death_resolution(&all, 4);
        assert_eq!(theirs(&before, 1).unwrap().health - theirs(&after, 1).unwrap().health, 7 * hits, "{id}:\n{}", story(&all[..12]));
        assert_eq!(theirs(&before, 0).unwrap().health, theirs(&after, 0).unwrap().health, "{id}");
    }
}

#[test]
fn golden_merciless_warden_picks_its_second_target_anew_before_deathrattles() {
    // rulings.md 13: the second hit goes to the enemy with the highest Health at that moment.
    // We have more minions and attack first: by our fourth death the 10-Attack Warden has hit the
    // enemy Taunt four times (45 -> 5). First hit: the 8-Health enemy dies; second hit: the Taunt.
    let warden = || four_deaths_then(m("BG37_510_G").stats(10, 500).kw("STEALTH"));
    let s = fight(side(warden()), side(vec![v("NONE", 1, 45).kw("TAUNT"), v("NONE", 0, 8), v("NONE", 0, 3)]));
    let all = steps(&s, 0);
    let (before, after) = death_resolution(&all, 4);
    assert_eq!(stats(&before.opponent), [(1, 5), (0, 8), (0, 3)], "{}", story(&all));
    assert_eq!(stats(&after.opponent), [(0, 3)], "{}", story(&all));
    // No enemy left alive after the first hit: no second hit. A Deathrattle summon of the enemy
    // killed first comes after both hits: Foul Egg's Chicken arrives unharmed (3/3).
    let s = fight(side(warden()), side(vec![m("BG26_RLK_833").stats(1, 45)]));
    let all = steps(&s, 0);
    let (before, after) = death_resolution(&all, 4);
    assert_eq!(stats(&before.opponent), [(1, 5)], "{}", story(&all));
    assert_eq!(stats(&after.opponent), [(3, 3)], "{}", story(&all));
}

#[test]
fn relentless_sentry_and_hungering_abomination_avenge() {
    // Relentless Sentry: Avenge (4): gain Taunt and Reborn. Hungering Abomination: Avenge (1):
    // +1/+2 (golden +2/+4) per friendly death.
    let s = fight(side(four_deaths_then(m("BG25_003").stats(0, 500).kw("STEALTH"))), wall(1));
    let all = steps(&s, 0);
    let (before, after) = death_resolution(&all, 4);
    let (b, a) = (ours(&before, 4).unwrap(), ours(&after, 4).unwrap());
    assert!(!has(b, Keyword::Taunt) && !has(b, Keyword::Reborn) && has(a, Keyword::Taunt) && has(a, Keyword::Reborn), "{}", story(&all[..12]));
    for (id, a, h) in [("BG25_014", 1, 2), ("BG25_014_G", 2, 4)] {
        let s = fight(side(four_deaths_then(m(id).stats(0, 500).kw("STEALTH"))), wall(1));
        let all = steps(&s, 0);
        // (It attacks once it has Attack and takes 1 damage each time: compare one resolution.)
        let (before, after) = death_resolution(&all, 3);
        let (b, x) = (our_stats(&before, &[4])[0], our_stats(&after, &[4])[0]);
        assert_eq!((x.0 - b.0, x.1 - b.1), (a, h), "{id}");
        assert_eq!(x.0, 3 * a, "{id}");
    }
}

#[test]
fn deathly_striker_summons_the_undead_it_got() {
    // Avenge (4): get a random Undead (golden: 2). Deathrattle: summon it from the hand. Without
    // the Avenge there is nothing to summon.
    for (id, count) in [("BG31_835", 1), ("BG31_835_G", 2)] {
        let s = fight(side(four_deaths_then(m(id).stats(0, 1))), wall(1));
        let all = steps(&s, 0);
        let (_, after) = death_resolution(&all, 5);
        assert_eq!(summoned(&after.friendly).len(), count, "{id}:\n{}", story(&all));
    }
    let step = first_death(vec![m("BG31_835").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert!(summoned(&step.friendly).is_empty());
}

// ---- Summons ----

#[test]
fn auto_assembler_summons_an_automaton_that_counts_the_earlier_ones() {
    // Ancestral Automaton: 3/4, +4/+2 for each other one summoned this game (golden 6/8, +8/+4;
    // 37.2.2, the Attack step was 3). Three were summoned before, one of them is on the board
    // (its 9/8 is given); the new one is 3/4 + 3 x 4/2, and the old one gains +4/+2.
    let board = |assembler: &'static str| {
        let mut s = side(vec![m(assembler).stats(2, 1).kw("TAUNT"), m("BG_TTN_401").stats(9, 8)]);
        s.automatons_summoned = Some(3);
        after_first_death(&fight(s, wall(5)))
    };
    let step = board("BG32_172");
    assert_eq!(summoned(&step.friendly), [(15, 10)]);
    assert_eq!(our_stats(&step, &[1]), [(13, 10)]);
    let step = board("BG32_172_G");
    assert_eq!(summoned(&step.friendly), [(30, 20)]);
    assert!(step.friendly.iter().any(|u| u.origin_slot.is_none() && u.golden));
    assert_eq!(our_stats(&step, &[1]), [(13, 10)]);
}

#[test]
fn prototype_builder_summons_an_automaton_with_its_bonus_keywords() {
    // "Once you have space each combat": at the start when there is room, else after the first
    // death. The Automaton gets the Builder's bonus keywords (here Divine Shield and Taunt).
    for (id, stats) in [("BG37_018", (3, 4)), ("BG37_018_G", (6, 8))] {
        let s = fight(side(vec![m(id).kw("DIVINE_SHIELD").kw("TAUNT"), v("NONE", 0, 50)]), wall(0));
        let step = opening(&s, 0);
        let automaton = step.friendly.iter().find(|u| u.origin_slot.is_none()).unwrap_or_else(|| panic!("{id}: no Automaton: {}", step.label));
        assert_eq!((automaton.attack, automaton.health), stats, "{id}");
        assert!(has(automaton, Keyword::DivineShield) && has(automaton, Keyword::Taunt), "{id}: {:?}", automaton.keywords);
        assert_eq!(summoned(&ending(&s, 0).friendly).len(), 1, "{id}: summoned again");
    }
    // Full board: nothing at the start, one Automaton once a minion died.
    let mut board = vec![v("NONE", 0, 1).kw("TAUNT"), m("BG37_018").stats(0, 50)];
    board.extend((0..5).map(|_| v("NONE", 0, 50)));
    let s = fight(side(board), wall(1));
    assert!(summoned(&opening(&s, 0).friendly).is_empty());
    assert_eq!(summoned(&after_first_death(&s).friendly), [(3, 4)]);
}

#[test]
fn beast_summon_listeners() {
    // Foul Egg's 3/3 Chicken is an Undead Beast. Banana Slamma doubles its Attack (golden: x3);
    // Timewarped Tamuzo doubles both stats (golden: x3); Lurking Leviathan gives +3 Attack and
    // then +3 more to the next one (golden +6); Timewarped Jungle King +4/+4 (golden +8/+8); Arms
    // Dealer +1 Attack to a summoned Undead; Humming Bird's +1 Attack reaches minions summoned
    // later. (37.2.2: Leviathan was +2/+4, Jungle King +4/+3 and +8/+6, Humming Bird Beasts only.)
    let chicken = |listener: M| summoned(&first_death(vec![m("BG26_RLK_833").kw("TAUNT"), listener.stats(0, 100)], 5).friendly);
    assert_eq!(chicken(m("BG26_802")), [(6, 3)]);
    assert_eq!(chicken(m("BG26_802_G")), [(9, 3)]);
    assert_eq!(chicken(m("BG34_Giant_595")), [(6, 6)]);
    assert_eq!(chicken(m("BG34_Giant_595_G")), [(9, 9)]);
    assert_eq!(chicken(m("BG35_602")), [(6, 3)]);
    assert_eq!(chicken(m("BG35_602_G")), [(9, 3)]);
    assert_eq!(chicken(m("BG34_PreMadeChamp_004")), [(7, 7)]);
    assert_eq!(chicken(m("BG34_PreMadeChamp_004_G")), [(11, 11)]);
    assert_eq!(chicken(m("BG26_RLK_824")), [(4, 3)]);
    assert_eq!(chicken(m("BG26_805")), [(4, 3)]);
    assert_eq!(chicken(m("BG26_805_G")), [(5, 3)]);
    // Leviathan improves: with Titus the second Chicken gets +3 more (its logged value comes first).
    let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), m("BG25_354").stats(0, 100), m("BG35_602").stats(0, 100).tag("TAG_SCRIPT_DATA_NUM_2", 10)], 5);
    assert_eq!(summoned(&step.friendly), [(13, 3), (16, 3)]);
}

#[test]
fn ghastcoiler_summons_random_deathrattle_minions() {
    for (id, count) in [("BGS_008", 2), ("TB_BaconUps_057", 4)] {
        let step = first_death(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
        assert_eq!(summoned(&step.friendly).len(), count, "{id}");
    }
}

// ---- Start of Combat ----

#[test]
fn humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight() {
    // Humming Bird: your minions +1 Attack (golden +2). Before 37.2.2 only your Beasts.
    for (id, gain) in [("BG26_805", 1), ("BG26_805_G", 2)] {
        let step = opening(&fight(side(vec![m(id), v("BEAST", 1, 50), v("NONE", 1, 50)]), wall(0)), 0);
        assert_eq!(our_stats(&step, &[0, 1, 2]), [(m(id).attack + gain, m(id).health), (1 + gain, 50), (1 + gain, 50)], "{id}");
    }
    // Amber Guardian: another friendly Dragon +2/+2 and Divine Shield (golden: two others).
    let step = opening(&fight(side(vec![m("BG24_500"), v("DRAGON", 1, 50), v("NONE", 1, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[0, 1, 2]), [(3, 2), (3, 52), (1, 50)]);
    assert!(has(ours(&step, 1).unwrap(), Keyword::DivineShield) && !has(ours(&step, 0).unwrap(), Keyword::DivineShield));
    let step = opening(&fight(side(vec![m("BG24_500_G"), v("DRAGON", 1, 50), v("DRAGON", 1, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[1, 2]), [(3, 52), (3, 52)]);
    // Boom-in-a-Box: 3 damage to all other minions of both sides (golden: twice).
    for (id, damage) in [("BG36_620", 3), ("BG36_620_G", 6)] {
        let step = opening(&fight(side(vec![m(id), v("NONE", 1, 50)]), wall(0)), 0);
        assert_eq!(our_stats(&step, &[0, 1]), [(m(id).attack, m(id).health), (1, 50 - damage)], "{id}");
        assert_eq!(step.opponent[0].health, 100_000 - damage, "{id}");
    }
    // Costume Enthusiast: gains the Attack of the highest-Attack hand minion (golden: double).
    for (id, gain) in [("BG34_142", 7), ("BG34_142_G", 14)] {
        let step = opening(&fight(side(vec![m(id)]).hand(vec![v("NONE", 7, 1), v("NONE", 3, 9)]), wall(0)), 0);
        assert_eq!(our_stats(&step, &[0]), [(m(id).attack + gain, m(id).health)], "{id}");
    }
}

// ---- "Whenever ..." listeners ----

#[test]
fn scarlet_survivor_gets_divine_shield_at_six_attack() {
    // Lost Spirit's +1 Attack takes it from 5 to 6; from 4 to 5 nothing happens.
    for (attack, shield) in [(5, true), (4, false)] {
        let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("BG35_814").stats(attack, 3)], 5);
        assert_eq!(has(ours(&step, 1).unwrap(), Keyword::DivineShield), shield, "from {attack}");
    }
}

#[test]
fn bonus_keyword_listeners() {
    // Amber Guardian gives a Dragon Divine Shield at the start: one bonus keyword gained.
    // Driftaway Djinni: +3/+4 (golden twice). Desert Duelist: your minions +6/+6 (golden twice).
    // Voidtouched Geopriestess: 2 Blood Gems on your other minions (golden 4; 37.2.2, it was all
    // your minions, itself included).
    let open = |listener: &'static str| {
        let s = fight(side(vec![m("BG24_500"), v("DRAGON", 1, 50), m(listener)]).gems(1, 1), wall(0));
        let step = opening(&s, 0);
        let l = m(listener);
        let got = our_stats(&step, &[0, 1, 2]);
        (got[0], got[1], (got[2].0 - l.attack, got[2].1 - l.health))
    };
    assert_eq!(open("BG37_887"), ((3, 2), (3, 52), (3, 4)));
    assert_eq!(open("BG37_887_G"), ((3, 2), (3, 52), (6, 8)));
    assert_eq!(open("BG37_888"), ((9, 8), (9, 58), (6, 6)));
    assert_eq!(open("BG37_888_G"), ((15, 14), (15, 64), (12, 12)));
    assert_eq!(open("BG37_034"), ((5, 4), (5, 54), (0, 0)));
    assert_eq!(open("BG37_034_G"), ((7, 6), (7, 56), (0, 0)));
    // A Dragon that already has Divine Shield gains no keyword: no trigger.
    let s = fight(side(vec![m("BG24_500"), v("DRAGON", 1, 50).kw("DIVINE_SHIELD"), m("BG37_887")]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[2]), [(6, 5)]);
}

#[test]
fn cards_added_to_the_hand_buff_pirates() {
    // Rescue Bot's Deathrattle gets one Repair Job (golden: two). Peggy Sturdybone: another
    // friendly Pirate +2/+2 (golden twice). Timewarped Peggy: your Pirates +2/+3 (golden twice;
    // +1/+1 before 37.2.2).
    let after = |bot: &'static str, peggy: &'static str| {
        let step = first_death(vec![m(bot).stats(1, 1), m(peggy), v("PIRATE", 1, 50), v("NONE", 1, 50)], 5);
        let p = m(peggy);
        let got = our_stats(&step, &[1, 2, 3]);
        ((got[0].0 - p.attack, got[0].1 - p.health), got[1], got[2])
    };
    assert_eq!(after("BG36_854", "BG25_032"), ((0, 0), (3, 52), (1, 50)));
    assert_eq!(after("BG36_854", "BG25_032_G"), ((0, 0), (5, 54), (1, 50)));
    assert_eq!(after("BG36_854_G", "BG25_032"), ((0, 0), (5, 54), (1, 50)));
    assert_eq!(after("BG36_854", "BG34_Giant_327"), ((2, 3), (3, 53), (1, 50)));
    assert_eq!(after("BG36_854", "BG34_Giant_327_G"), ((4, 6), (5, 56), (1, 50)));
    assert_eq!(after("BG36_854_G", "BG34_Giant_327"), ((4, 6), (5, 56), (1, 50)));
    // Peggy's pick is random: with two other Pirates each of them gets the buff in some trial
    // (upstream picked the same one in every trial of a fight).
    let s = fight(side(vec![m("BG36_854").stats(1, 1), m("BG25_032"), v("PIRATE", 1, 50), v("PIRATE", 1, 50)]), wall(5));
    let (mut left, mut right) = (0, 0);
    for t in 0..60 {
        let step = after_our_death(&steps(&s, t), 0).unwrap();
        match our_stats(&step, &[2, 3])[..] {
            [(3, 52), (1, 50)] => left += 1,
            [(1, 50), (3, 52)] => right += 1,
            ref other => panic!("trial {t}: {other:?}"),
        }
    }
    assert!(left >= 10 && right >= 10, "{left} / {right}");
}

#[test]
fn rally_attackers_underdog_and_bloodsnout_warlord() {
    // Heroic Underdog: Rally: gain the target's Attack (golden: double). Bloodsnout Warlord: when
    // a friendly Rally minion attacks, 3 Blood Gems on all your minions (golden 6); its own attack
    // (no Rally) does nothing.
    for (id, gain) in [("BG34_604", 5), ("BG34_604_G", 10)] {
        let s = fight(side(vec![m(id).without("STEALTH")]), wall(5));
        let step = steps(&s, 0).into_iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert_eq!(step.friendly[0].attack, m(id).attack + gain, "{id}");
    }
    for (id, gems) in [("BG33_884", 3), ("BG33_884_G", 6)] {
        let s = fight(side(vec![m("BG34_604"), m(id).stats(1, 50)]).gems(1, 1), wall(5));
        let all = steps(&s, 0);
        let step = all.iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert_eq!(our_stats(step, &[0, 1]), [(1 + gems + 5, 10 + gems - 5), (1 + gems, 50 + gems)], "{id}");
        let step = all.iter().find(|st| st.active_attacker == Some((0, 1))).unwrap();
        assert_eq!(ours(step, 0).unwrap().attack, 1 + gems + 5, "{id}: the Warlord's own attack played gems");
    }
}

#[test]
fn blood_gem_deathrattles_and_roogug() {
    // Timewarped Lil' Quilboar: Deathrattle: 3 Blood Gems on all your Quilboar (golden 6).
    // Geomagus Roogug: for each gem played on it, one gem on a different friendly minion (golden 2).
    for (lil, roogug, on_quilboar, on_other) in [("BG34_Giant_608", "T_QUILBOAR", 3, 0), ("BG34_Giant_608_G", "T_QUILBOAR", 6, 0), ("BG34_Giant_608", "BG28_583", 3, 3), ("BG34_Giant_608", "BG28_583_G", 3, 6)] {
        let s = fight(side(vec![m(lil).stats(1, 1).kw("TAUNT").without("REBORN"), m(roogug), v("NONE", 1, 50)]).gems(1, 1), wall(5));
        let step = after_first_death(&s);
        let r = m(roogug);
        assert_eq!(our_stats(&step, &[1, 2]), [(r.attack + on_quilboar, r.health + on_quilboar), (1 + on_other, 50 + on_other)], "{lil} {roogug}");
    }
}

#[test]
fn shackled_shade_counts_deathrattle_minions_only() {
    // "Whenever a friendly Deathrattle minion dies, your Undead have +3 Attack" (golden +6;
    // +2 and +4 before 37.2.2).
    for (id, gain) in [("BG37_876", 3), ("BG37_876_G", 6)] {
        let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), m(id), v("NONE", 1, 50)], 5);
        assert_eq!((ours(&step, 1).unwrap().attack, ours(&step, 2).unwrap().attack), (m(id).attack + gain, 1), "{id}");
        assert_eq!(summoned(&step.friendly), [(3 + gain, 3)], "{id}: the Undead Chicken");
        let step = first_death(vec![v("NONE", 0, 1).kw("TAUNT"), m(id)], 5);
        assert_eq!(ours(&step, 1).unwrap().attack, m(id).attack, "{id}: no Deathrattle");
    }
}

#[test]
fn wildfire_elemental_excess_damage() {
    // Kills a 0/2 with 6 Attack: 4 excess to one adjacent enemy (either side over the trials);
    // golden (12 Attack): 10 to both.
    let enemy = || side(vec![v("NONE", 0, 100), v("NONE", 0, 2).kw("TAUNT"), v("NONE", 0, 100)]);
    let (mut left, mut right) = (false, false);
    for t in 0..40 {
        let all = steps(&fight(side(vec![m("BGS_126").stats(6, 50)]), enemy()), t);
        let (_, after) = death_resolution(&all, 1);
        match stats(&after.opponent)[..] {
            [(0, 96), (0, 100)] => left = true,
            [(0, 100), (0, 96)] => right = true,
            ref other => panic!("trial {t}: {other:?}"),
        }
    }
    assert!(left && right);
    let all = steps(&fight(side(vec![m("TB_BaconUps_166").stats(12, 50)]), enemy()), 0);
    assert_eq!(stats(&death_resolution(&all, 1).1.opponent), [(0, 90), (0, 90)]);
}

#[test]
fn kalecgos_buffs_dragons_when_a_battlecry_triggers_in_combat() {
    // Timewarped Rylak's Deathrattle triggers the Battlecries of adjacent minions (golden: twice);
    // Rescue Bot has one. Kalecgos: after a Battlecry triggers, your Dragons +3/+3 (golden +6/+6;
    // +2/+2 and +4/+4 before 37.2.2).
    for (rylak, kalecgos, gain) in [("BG37_Giant_300", "BGS_041", 3), ("BG37_Giant_300", "TB_BaconUps_109", 6), ("BG37_Giant_300_G", "BGS_041", 6)] {
        let step = first_death(vec![m(rylak).stats(1, 1), m("BG36_854").stats(1, 50).without("TAUNT"), m(kalecgos), v("DRAGON", 1, 50)], 5);
        let k = m(kalecgos);
        assert_eq!(our_stats(&step, &[2, 3]), [(k.attack + gain, k.health + gain), (1 + gain, 50 + gain)], "{rylak} {kalecgos}");
    }
}

// ---- Cards put into the hand in combat, and summons from the hand ----

#[test]
fn deathrattles_that_summon_and_get_minions() {
    // Each card that reaches the hand triggers Peggy (another Pirate +2/+2). Timewarped Festergut
    // and the buddy Festergut: summon and get a random Undead Creation (golden 2); Brann's Epic
    // Egg: a random Battlecry minion (golden 2); Timewarped Tide Razor: 4 random Pirates (golden 8,
    // as many as fit); Highkeeper Ra: Deathrattle and Rally: get a random Tier 6 minion (golden 2).
    for (id, summons, cards) in [
        ("BG34_Giant_590", 1, 1),
        ("BG34_Giant_590_G", 2, 2),
        ("BG25_HERO_100_Buddy", 1, 1),
        ("BG25_HERO_100_Buddy_G", 2, 2),
        ("TB_BaconShop_HERO_43_Buddy", 1, 1),
        ("TB_BaconShop_HERO_43_Buddy_G", 2, 2),
        ("BG34_Giant_328", 4, 4),
        ("BG34_Giant_328_G", 5, 8),
    ] {
        // The marker Pirate is the only other Pirate when the cards arrive (they arrive first).
        let s = fight(side(vec![m(id).stats(0, 1).kw("TAUNT"), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]), wall(5));
        let step = after_first_death(&s);
        assert_eq!(summoned(&step.friendly).len(), summons, "{id}: {}", step.label);
        // (A summoned Pirate can take a later Peggy buff, so only the Undead cases are exact.)
        let gained = our_stats(&step, &[2])[0].0;
        if id.starts_with("BG34_Giant_590") || id.starts_with("BG25_HERO_100") {
            assert_eq!(gained, 2 * cards, "{id}");
        } else {
            assert!(gained >= 2 && gained <= 2 * cards, "{id}: {gained}");
        }
    }
    for (id, cards) in [("BG34_319", 1), ("BG34_319_G", 2)] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), m("BG25_032").stats(0, 500), v("PIRATE", 0, 500)]), wall(5));
        let all = steps(&s, 0);
        let rally = all.iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert_eq!(our_stats(rally, &[2]), [(2 * cards, 500 + 2 * cards)], "{id}: Rally");
        assert_eq!(our_stats(&after_our_death(&all, 0).unwrap(), &[2]), [(4 * cards, 500 + 4 * cards)], "{id}: Deathrattle");
    }
}

#[test]
fn summons_from_the_hand() {
    // Timewarped Bassgill: the highest-Health hand minion with Divine Shield (golden: two).
    // Timewarped Scourfin: a random hand minion with +10/+10 (golden +20/+20; +7 and +14 before 37.2.2).
    let hand = || vec![v("NONE", 1, 5), v("NONE", 1, 9), v("NONE", 1, 7)];
    for (id, expect) in [("BG34_Giant_071", vec![(1, 9)]), ("BG34_Giant_071_G", vec![(1, 9), (1, 7)])] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)]).hand(hand()), wall(5));
        let step = after_first_death(&s);
        assert_eq!(summoned(&step.friendly), expect, "{id}");
        assert!(step.friendly.iter().filter(|u| u.origin_slot.is_none()).all(|u| has(u, Keyword::DivineShield)), "{id}");
    }
    for (id, expect) in [("BG34_Giant_017", (11, 11)), ("BG34_Giant_017_G", (21, 21))] {
        let s = fight(side(vec![m(id).stats(1, 1), v("NONE", 0, 50)]).hand(vec![v("NONE", 1, 1)]), wall(5));
        assert_eq!(summoned(&after_first_death(&s).friendly), [expect], "{id}");
    }
}

#[test]
fn timewarped_replicator_discards_two_cards_to_summon_another() {
    // Three hand cards: the first Replicator summons one (12/4, golden 24/8) and discards two; the
    // second finds only one card left and summons nothing.
    for (id, stats) in [("BG37_515", (12, 4)), ("BG37_515_G", (24, 8))] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT")]).hand(vec![v("NONE", 1, 1), v("NONE", 1, 1), v("NONE", 1, 1)]), wall(50));
        let all = steps(&s, 0);
        assert_eq!(summoned(&death_resolution(&all, 1).1.friendly), [stats], "{id}");
        assert!(death_resolution(&all, 2).1.friendly.is_empty(), "{id}:\n{}", story(&all));
    }
}

#[test]
fn kangors_apprentice_summons_the_first_dead_mech() {
    for id in ["BGS_012", "TB_BaconUps_087"] {
        let s = fight(side(vec![v("MECHANICAL", 5, 1).kw("TAUNT"), m(id).stats(0, 1)]), wall(1));
        let all = steps(&s, 0);
        assert_eq!(summoned(&death_resolution(&all, 2).1.friendly), [(1, 1)], "{id}:\n{}", story(&all));
    }
}

#[test]
fn undead_deathrattles_nightmare_and_eternal_summoner() {
    // Timewarped Nightmare: a different friendly Undead gets "Deathrattle: summon a Timewarped
    // Nightmare" (8/5; golden gives a golden 16/10 one).
    for (id, stats) in [("BG37_Giant_822", (8, 5)), ("BG37_Giant_822_G", (16, 10))] {
        let s = fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), v("UNDEAD", 0, 1)]), wall(1));
        let all = steps(&s, 0);
        assert!(summoned(&death_resolution(&all, 1).1.friendly).is_empty(), "{id}");
        assert_eq!(summoned(&death_resolution(&all, 2).1.friendly), [stats], "{id}:\n{}", story(&all));
    }
    // Eternal Summoner: Reborn, Deathrattle: summon an Eternal Knight: 4/2 and +4/+2 for each
    // friendly Eternal Knight that died this game (two here); golden: a golden one (8/4, +8/+4).
    for (id, stats) in [("BG25_009", (12, 6)), ("BG25_009_G", (24, 12))] {
        let mut ours = side(vec![m(id).stats(1, 1).kw("TAUNT")]);
        ours.knight_deaths = Some(2);
        let all = steps(&fight(ours, wall(1)), 0);
        let after = death_resolution(&all, 1).1;
        assert!(summoned(&after.friendly).contains(&stats) && summoned(&after.friendly).len() == 2, "{id}: {:?}", summoned(&after.friendly));
    }
}

#[test]
fn carrier_summons_an_interceptor_by_card_id() {
    for (id, size) in [("BG31_HERO_802pt1", 7), ("BG31_HERO_802pt1_G", 14)] {
        let s = fight(side(four_deaths_then(m(id).stats(0, 500).kw("STEALTH"))), wall(1));
        let all = steps(&s, 0);
        assert_eq!(summoned(&death_resolution(&all, 4).1.friendly), [(size, size)], "{id}");
    }
}

// ---- Listeners on deaths, Deathrattles, damage and Divine Shields ----

#[test]
fn death_and_deathrattle_listeners() {
    // Lost Spirit dies (+1 Attack to all). Timewarped Ghoul-acabra: after a Deathrattle triggers,
    // your minions +4/+3 (golden +8/+6). Timewarped Saurolisk: itself +5/+4 (golden +10/+8).
    // (37.2.2; they were +3/+2, +6/+4 and +4/+3, +8/+6.)
    // Timewarped Whelp Smuggler: a friendly minion that gains Attack gets +3 Health (golden +6).
    let gain = |listener: &'static str| {
        // (0 Attack: the listeners do not attack before the Lost Spirit died.)
        let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m(listener).stats(0, 100), v("NONE", 0, 50)], 5);
        let got = our_stats(&step, &[1, 2]);
        ((got[0].0, got[0].1 - 100), (got[1].0, got[1].1 - 50))
    };
    assert_eq!(gain("BG34_Giant_609"), ((5, 3), (5, 3)));
    assert_eq!(gain("BG34_Giant_609_G"), ((9, 6), (9, 6)));
    assert_eq!(gain("BG34_Giant_202"), ((6, 4), (1, 0)));
    assert_eq!(gain("BG34_Giant_202_G"), ((11, 8), (1, 0)));
    assert_eq!(gain("BG34_Giant_064"), ((1, 3), (1, 3)));
    assert_eq!(gain("BG34_Giant_064_G"), ((1, 6), (1, 6)));
    // With Titus the Deathrattle triggers twice: two Ghoul-acabra buffs.
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("BG25_354").stats(0, 100), m("BG34_Giant_609").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1, 2]), [(10, 106), (10, 106)]);
    // Timewarped Hyena: +3/+4 when a friendly Beast dies (golden +6/+8; +2/+3 and +4/+6 before
    // 37.2.2); other deaths do not count.
    // Flesheating Ghoul: +1 Attack for any death.
    let after = |dying: &'static str, listener: &'static str| {
        let step = first_death(vec![v(dying, 0, 1).kw("TAUNT"), m(listener).stats(0, 100)], 5);
        let got = our_stats(&step, &[1])[0];
        (got.0, got.1 - 100)
    };
    assert_eq!(after("BEAST", "BG34_Giant_581"), (3, 4));
    assert_eq!(after("BEAST", "BG34_Giant_581_G"), (6, 8));
    assert_eq!(after("NONE", "BG34_Giant_581"), (0, 0));
    assert_eq!(after("NONE", "BG26_tt_004"), (1, 0));
}

#[test]
fn reborn_listeners_jelly_belly_and_ride_or_die() {
    // Jelly Belly: after a friendly minion is Reborn, +2/+3 (golden +4/+6).
    for (id, a, h) in [("BG25_005", 2, 3), ("BG25_005_G", 4, 6)] {
        let step = first_death(vec![m("BG25_001").stats(2, 1), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(a, 100 + h)], "{id}");
    }
    // Ride-or-Die: your other Undead have +1 Attack (golden +2) while it is there. The logged 5
    // Attack includes the aura: 4 while it is dead, 5 again after its Reborn, 4 at the end.
    for (id, aura) in [("BG33_115", 1), ("BG33_115_G", 2)] {
        let s = fight(side(vec![m(id).stats(3, 1).kw("TAUNT"), v("UNDEAD", 5, 5000).kw("STEALTH")]), wall(5));
        let all = steps(&s, 0);
        assert_eq!(ours(&all[0], 1).unwrap().attack, 5, "{id}");
        assert_eq!(ours(&death_resolution(&all, 1).1, 1).unwrap().attack, 5, "{id}: after the Reborn");
        assert_eq!(ours(&death_resolution(&all, 2).1, 1).unwrap().attack, 5 - aura, "{id}: after it is gone");
    }
}

/// What our slot-1 Razorfen Vineweaver gained from the 4 Blood Gems of its n-th Rally (1-based):
/// (Attack, Health), the 1 damage of the attack itself added back.
fn vineweaver_attack(all: &[bg_sim_core::ReplayStep], nth: usize) -> (i32, i32) {
    let attacks = our_attacks(all, 1);
    let (before, at) = attacks.get(nth - 1).unwrap_or_else(|| panic!("no attack #{nth}:\n{}", story(all)));
    let (b, a) = (ours(before, 1).unwrap(), ours(at, 1).unwrap());
    (a.attack - b.attack, a.health - b.health + 1)
}

#[test]
fn blood_gem_size_changes_in_combat() {
    // Razorfen Vineweaver: Rally: 4 Blood Gems on itself (golden 8).
    for (id, gems) in [("BG33_883", 4), ("BG33_883_G", 8)] {
        let s = fight(side(vec![m(id)]).gems(1, 1), wall(0));
        let step = steps(&s, 0).into_iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert_eq!(our_stats(&step, &[0]), [(m(id).attack + gems, m(id).health + gems)], "{id}");
    }
    let weaver = || m("BG33_883").stats(4, 50);
    // Timewarped Jazzer: Deathrattle: your Blood Gems give +3 Health more (golden +6; +2 and +4
    // before 37.2.2).
    for (id, health) in [("BG34_Giant_306", 4), ("BG34_Giant_306_G", 7)] {
        let all = steps(&fight(side(vec![m(id).stats(1, 1).kw("TAUNT"), weaver()]).gems(1, 1), wall(1)), 0);
        assert_eq!(vineweaver_attack(&all, 1), (4, 4 * health), "{id}");
    }
    // Timewarped Piper: whenever it takes damage, gems give +1 Attack more (golden +2), three
    // times per combat. It was hit twice before the Vineweaver's first attack (its own attack and
    // the enemy's on the Taunt) and more than three times before the eighth.
    for (id, step) in [("BG34_Giant_069", 1), ("BG34_Giant_069_G", 2)] {
        let all = steps(&fight(side(vec![m(id).stats(2, 5000).kw("TAUNT"), weaver()]).gems(1, 1), wall(1)), 0);
        assert_eq!(vineweaver_attack(&all, 1).0, 4 * (1 + 2 * step), "{id}");
        assert_eq!(vineweaver_attack(&all, 8).0, 4 * (1 + 3 * step), "{id}: three times per combat");
    }
    // Timewarped Gemsplitter: after a friendly minion loses Divine Shield, gems give +1 Attack
    // more (golden +2). It loses its own shield when it attacks first.
    for (id, step) in [("BG34_Giant_644", 1), ("BG34_Giant_644_G", 2)] {
        let all = steps(&fight(side(vec![m(id).stats(5, 5000).kw("TAUNT"), weaver()]).gems(1, 1), wall(1)), 0);
        assert_eq!(vineweaver_attack(&all, 1).0, 4 * (1 + step), "{id}");
    }
}

#[test]
fn deathswarmer_and_mecherel() {
    // Timewarped Deathswarmer: whenever it takes damage, your Undead +1 Attack (golden +2).
    for (id, gain) in [("BG34_Giant_081", 1), ("BG34_Giant_081_G", 2)] {
        let s = fight(side(vec![m(id).stats(1, 50), v("UNDEAD", 1, 50), v("NONE", 1, 50)]), wall(1));
        let step = steps(&s, 0).into_iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert_eq!(stats(&step.friendly), [(1 + gain, 49), (1 + gain, 50), (1, 50)], "{id}");
    }
    // Timewarped Mecherel: after another friendly minion loses Divine Shield, it gains one. Its
    // own shield goes with its first attack; the vanilla's shield loss gives it back.
    for id in ["BG37_181", "BG37_181_G"] {
        let s = fight(side(vec![m(id).stats(1, 50), v("NONE", 1, 50).kw("DIVINE_SHIELD")]), wall(1));
        let all = steps(&s, 0);
        let first = all.iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert!(!has(&first.friendly[0], Keyword::DivineShield), "{id}: its own loss gave a shield back");
        let second = all.iter().find(|st| st.active_attacker == Some((0, 1))).unwrap();
        assert!(has(&second.friendly[0], Keyword::DivineShield) && !has(&second.friendly[1], Keyword::DivineShield), "{id}");
    }
}

// ---- More Start of Combat effects ----

#[test]
fn timewarped_start_of_combat_effects() {
    // Timewarped Ragnaros: its Attack as damage to the highest-Health enemy (golden: double).
    for (id, damage) in [("BG34_Giant_580", 8), ("BG34_Giant_580_G", 16)] {
        let s = fight(side(vec![m(id).stats(8, 8)]), side(vec![v("NONE", 0, 50), v("NONE", 0, 100)]));
        assert_eq!(stats(&opening(&s, 0).opponent), [(0, 50), (0, 100 - damage)], "{id}");
    }
    // Timewarped Immortal: gains the stats of adjacent minions (golden: double).
    for (id, mult) in [("BG34_Giant_597", 1), ("BG34_Giant_597_G", 2)] {
        let s = fight(side(vec![v("NONE", 2, 3), m(id), v("NONE", 5, 7)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[1]), [(m(id).attack + 7 * mult, m(id).health + 10 * mult)], "{id}");
    }
    // Timewarped Bubblebot: adjacent minions get Divine Shield; one that has it already takes 2
    // more hits to break (golden 3).
    for (id, extra) in [("BG37_Giant_172", 2), ("BG37_Giant_172_G", 3)] {
        let s = fight(side(vec![v("NONE", 1, 50), m(id), v("NONE", 1, 50).kw("DIVINE_SHIELD"), v("NONE", 1, 50)]), wall(0));
        let step = opening(&s, 0);
        let shields: Vec<(bool, u8)> = step.friendly.iter().map(|u| (has(u, Keyword::DivineShield), u.shield_hits)).collect();
        assert_eq!(shields[0], (true, 1), "{id}");
        assert_eq!(shields[2], (true, 1 + extra), "{id}");
        assert!(!shields[1].0 && !shields[3].0, "{id}");
    }
    // Timewarped Mrrrglr: adjacent Murlocs gain the stats of all hand minions (golden: twice).
    for (id, times) in [("BG34_Giant_321", 1), ("BG34_Giant_321_G", 2)] {
        let s = fight(side(vec![v("MURLOC", 1, 50), m(id), v("NONE", 1, 50)]).hand(vec![v("NONE", 2, 3), v("NONE", 4, 5)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[0, 1, 2]), [(1 + 6 * times, 50 + 8 * times), (m(id).attack, m(id).health), (1, 50)], "{id}");
    }
    // Timewarped Mythrax: gains the stats of 3 friendly minions of different types (golden: double).
    for (id, mult) in [("BG34_Giant_684", 1), ("BG34_Giant_684_G", 2)] {
        let s = fight(side(vec![m(id), v("BEAST", 1, 2), v("MECHANICAL", 3, 4), v("UNDEAD", 5, 6)]), wall(0));
        assert_eq!(our_stats(&opening(&s, 0), &[0]), [(m(id).attack + 9 * mult, m(id).health + 12 * mult)], "{id}");
    }
}

// ---- Attacks ----

#[test]
fn attack_effects_ravager_collector_cage_gnawer_and_eclipsion() {
    let row = || side(vec![v("NONE", 0, 100), v("NONE", 0, 100).kw("TAUNT"), v("NONE", 0, 100)]);
    let first_attack = |s: &Scenario, trial: u32| steps(s, trial).into_iter().find(|st| st.active_attacker.is_some()).unwrap();
    // Obsidian Ravager: Rally: its Attack as damage to the target and one adjacent minion (golden:
    // both), then the attack itself.
    let step = first_attack(&fight(side(vec![m("BG27_017").stats(11, 50)]), row()), 0);
    let mut healths: Vec<i32> = step.opponent.iter().map(|u| u.health).collect();
    assert_eq!(healths[1], 78);
    healths.sort_unstable();
    assert_eq!(healths, [78, 89, 100]);
    let step = first_attack(&fight(side(vec![m("BG27_017_G").stats(22, 50)]), row()), 0);
    assert_eq!(stats(&step.opponent), [(0, 78), (0, 56), (0, 78)]);
    // Timewarped Collector: also damages the minions next to its target. Rally: Divine Shield if
    // you control another golden minion.
    for id in ["BG34_Giant_680", "BG34_Giant_680_G"] {
        let step = first_attack(&fight(side(vec![m(id).stats(12, 50), m("BG25_001_G").stats(0, 5)]), row()), 0);
        assert_eq!(stats(&step.opponent), [(0, 88), (0, 88), (0, 88)], "{id}");
        assert!(has(&step.friendly[0], Keyword::DivineShield), "{id}");
        let step = first_attack(&fight(side(vec![m(id).stats(12, 50), m("BG25_001").stats(0, 5)]), row()), 0);
        assert!(!has(&step.friendly[0], Keyword::DivineShield), "{id}: no other golden minion");
    }
    // Timewarped Cage Gnawer, 37.2.2: "Avenge (3): Cast Goldrinn's Blessing" (golden: twice; the
    // Blessing is +2/+2 to your Beasts). Before it cast one whenever another friendly Beast
    // attacked: attacks no longer cast anything.
    for (id, casts) in [("BG37_Giant_303", 1), ("BG37_Giant_303_G", 2)] {
        let s = fight(side(vec![v("BEAST", 1, 50), m(id).stats(4, 50)]), wall(0));
        let all = steps(&s, 0);
        let first = all.iter().find(|st| st.active_attacker == Some((0, 0))).unwrap();
        assert_eq!(stats(&first.friendly), [(1, 50), (4, 50)], "{id}: an attack casts nothing");
        let s = fight(side(four_deaths_then(m(id).stats(0, 50))), wall(1));
        let all = steps(&s, 0);
        let (_, second) = death_resolution(&all, 2);
        assert_eq!(our_stats(&second, &[4]), [(0, 50)], "{id}: two deaths");
        let (_, third) = death_resolution(&all, 3);
        assert_eq!(our_stats(&third, &[4]), [(2 * casts, 50 + 2 * casts)], "{id}:\n{}", story(&all));
    }
    // Eclipsion Illidari: your first minion that attacks is Immune for that attack (golden: the
    // first two).
    for (id, immune) in [("TB_BaconShop_HERO_08_Buddy", 1), ("TB_BaconShop_HERO_08_Buddy_G", 2)] {
        let s = fight(side(vec![v("NONE", 1, 50), v("NONE", 1, 50), m(id).stats(0, 50).kw("STEALTH")]), wall(3));
        let all = steps(&s, 0);
        let lost: Vec<i32> = [0, 1].iter().map(|&i| our_attacks(&all, i)[0].clone()).map(|(b, a)| b.friendly.iter().zip(&a.friendly).map(|(x, y)| x.health - y.health).sum()).collect();
        assert_eq!(lost, [0, if immune == 2 { 0 } else { 3 }], "{id}");
    }
}

#[test]
fn timewarped_spawn_of_nzoth_gives_its_attack_to_the_deity() {
    // 37.2.2: "Deathrattle: Give your deity this minion's maximum Attack" (golden: twice); before,
    // both stats.
    for (id, mult) in [("BG37_Giant_531", 1), ("BG37_Giant_531_G", 2)] {
        let mut s = fight(side(vec![m(id).stats(7, 7).kw("TAUNT"), v("NONE", 0, 500)]), wall(10));
        s.friendly.deity = Some(Deity { kind: DeityKind::YShaarj, golden: false, remaining: 1, attack: 10, health: 10 });
        let step = after_first_death(&s);
        assert_eq!(summoned(&step.friendly), [(10 + 7 * mult, 10)], "{id}");
    }
}

#[test]
fn timewarped_chameleon_becomes_a_copy_of_the_minion_to_its_left() {
    // The copy has the left minion's current stats, keywords and Deathrattles (saved fight
    // 20261206-124359_game1, round 9: the enchantments are copied); golden: a golden copy (the
    // printed stats once more). Nothing to the left: no change.
    let left = || m("BG26_GIL_513").stats(4, 9).kw("DIVINE_SHIELD");
    let s = fight(side(vec![left(), m("BG34_Giant_042"), v("NONE", 0, 50)]), wall(0));
    let step = opening(&s, 0);
    assert_eq!(our_stats(&step, &[0, 1]), [(4, 9), (4, 9)]);
    assert!(has(ours(&step, 1).unwrap(), Keyword::DivineShield));
    let s = fight(side(vec![left(), m("BG34_Giant_042_G"), v("NONE", 0, 50)]), wall(0));
    let step = opening(&s, 0);
    assert_eq!(our_stats(&step, &[1]), [(5, 10)]);
    assert!(ours(&step, 1).unwrap().golden);
    let s = fight(side(vec![m("BG34_Giant_042"), left()]), wall(0));
    assert_eq!(our_stats(&opening(&s, 0), &[0]), [(6, 15)]);
    // The copy has the Lost Spirit's Deathrattle: both die, the third minion has +2 Attack.
    let s = fight(side(vec![m("BG26_GIL_513").stats(1, 1).kw("TAUNT"), m("BG34_Giant_042"), v("NONE", 0, 50)]), wall(5));
    let all = steps(&s, 0);
    let end = all.iter().rev().find(|st| ours(st, 2).is_some()).unwrap();
    assert_eq!(ours(end, 2).unwrap().attack, 2, "{}", story(&all));
    // rulings.md 14: Start of Combat effects go left to right, so the minion to the left has
    // already used its own; the copy does not use it again. Fire-forged Evoker ("Start of Combat:
    // give your Dragons stats") to the left: the Dragon gets it once, with or without the Chameleon.
    let dragon = |second: M| {
        let s = fight(side(vec![m("BG32_822"), second, v("DRAGON", 1, 50)]), wall(0));
        let step = opening(&s, 0);
        (our_stats(&step, &[2])[0], our_stats(&step, &[0])[0] == our_stats(&step, &[1])[0])
    };
    let (alone, _) = dragon(v("NONE", 0, 50));
    let (with_copy, copied) = dragon(m("BG34_Giant_042"));
    assert!(alone.0 > 1 && alone.1 > 50, "the Evoker buffs the Dragon: {alone:?}");
    assert_eq!(with_copy, alone);
    assert!(copied);
}

#[test]
fn jungle_king_improves_when_a_spell_is_cast_in_combat() {
    // rulings.md 12: Timewarped Jungle King "After you summon a Beast, give it +4/+4. Improves after
    // you cast a spell" (37.2.2; +4/+3 before) also improves for spells cast in combat (for that
    // combat). Timewarped Goldrinn dies first and casts Goldrinn's Blessing twice (Beasts +2/+2
    // each, summoned ones too); then Foul Egg dies and its 3/3 Chicken (a Beast) is 7/7 before the
    // King's buff. Each cast improves the buff by +3/+2 (golden +6/+4): the step is Firestone's,
    // not confirmed.
    let chicken = |king: &'static str, first: M| {
        let s = fight(side(vec![first, m("BG26_RLK_833").stats(0, 1).kw("TAUNT"), m(king).stats(0, 100)]), wall(5));
        summoned(&after_our_death(&steps(&s, 0), 1).expect("the egg dies").friendly)
    };
    assert_eq!(chicken("BG34_PreMadeChamp_004", two_blessings()), [(7 + 4 + 2 * 3, 7 + 4 + 2 * 2)]);
    assert_eq!(chicken("BG34_PreMadeChamp_004_G", two_blessings()), [(7 + 8 + 2 * 6, 7 + 8 + 2 * 4)]);
    // No spell cast: the buff as printed. Arms Dealer's buff (same kind of rule) never improves.
    assert_eq!(chicken("BG34_PreMadeChamp_004", v("NONE", 1, 1).kw("TAUNT")), [(7, 7)]);
    assert_eq!(chicken("BG26_RLK_824", two_blessings()), [(7 + 1, 7)]);
}
