//! Round 5, group A: implemented cards that were never checked (golden versions, tokens, buddies
//! and Deities), checked against the zhCN card text like tests/cards_round4.rs. Expected values
//! come from the card text unless a comment says otherwise. `wall` is an enemy that never dies.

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

fn with_deity(mut s: Scenario, kind: DeityKind, golden: bool, remaining: u8, attack: i32, health: i32) -> Scenario {
    s.friendly.deity = Some(Deity { kind, golden, remaining, attack, health });
    s
}

/// The first summoned unit with at least `min_attack` Attack in the fight (the awakened Deity).
fn awakened(s: &Scenario, min_attack: i32) -> (i32, i32) {
    let all = steps(s, 0);
    let step = all.iter().find(|st| st.friendly.iter().any(|u| u.origin_slot.is_none() && u.attack >= min_attack)).unwrap_or_else(|| panic!("no Deity:\n{}", story(&all)));
    let u = step.friendly.iter().find(|u| u.origin_slot.is_none() && u.attack >= min_attack).unwrap();
    (u.attack, u.health)
}

// ---- keyword-only cards ----

#[test]
fn keyword_only_cards_carry_their_keywords() {
    use Keyword::*;
    for (id, keywords) in [
        ("BG_EX1_170", vec![Poisonous]),
        // Ozumat's Tentacle, every version.
        ("BG23_HERO_201pt", vec![Taunt]),
        ("BG23_HERO_201pt2", vec![Taunt]),
        ("BG23_HERO_201pt3", vec![Taunt]),
        ("BG23_HERO_201pt4", vec![Taunt]),
        ("BG23_HERO_201pt6", vec![Taunt]),
        ("BG19_010_Gt", vec![Taunt]),
        ("TB_BaconUps_159", vec![DivineShield, Windfury]),
        ("TB_BaconShop_HP_033t_SKIN_D", vec![Venomous]),
        ("TB_BaconShop_HERO_41_Buddy_G", vec![Taunt]),
        ("BG20_104_G", vec![Windfury]),
        ("BG31_HERO_811t8", vec![Venomous, ImmuneWhileAttacking]),
        ("BG31_HERO_811t7", vec![Stealth]),
        ("BG36_360t4", vec![DivineShield]),
    ] {
        let s = fight(side(vec![m(id)]), wall(0));
        let unit = &s.friendly.minions[0];
        for k in keywords {
            assert!(unit.keywords.contains(&k), "{id} lacks {k:?}: {:?}", unit.keywords);
        }
    }
}

#[test]
fn viper_is_immune_while_attacking() {
    // Viper: Venomous, Immune while attacking: it takes no damage from its own attack.
    // (A second minion so that we attack first.)
    let all = steps(&fight(side(vec![m("BG31_HERO_811t8").stats(2, 10), v("NONE", 0, 50)]), wall(5)), 0);
    let (before, at) = our_attacks(&all, 0).into_iter().next().unwrap_or_else(|| panic!("no attack:\n{}", story(&all)));
    assert_eq!(ours(&at, 0).unwrap().health, ours(&before, 0).unwrap().health, "{}", story(&all));
}

#[test]
fn dark_paradox_shield_needs_three_hits() {
    // Dark Paradox: its Divine Shield takes 3 hits to break.
    let step = opening(&fight(side(vec![m("BG36_360t4")]), wall(0)), 0);
    assert_eq!((has(&step.friendly[0], Keyword::DivineShield), step.friendly[0].shield_hits), (true, 3));
    // Three 1-damage hits: the shield is gone after the third, no Health lost.
    let all = steps(&fight(side(vec![m("BG36_360t4").stats(0, 8)]), wall(1)), 0);
    let hit = |n: usize| all.iter().filter(|st| st.active_attacker.is_some_and(|(side, _)| side == 1)).nth(n - 1).cloned().unwrap_or_else(|| panic!("no hit {n}:\n{}", story(&all)));
    assert!(has(&hit(2).friendly[0], Keyword::DivineShield), "shield broke before the third hit:\n{}", story(&all));
    assert!(!has(&hit(3).friendly[0], Keyword::DivineShield) && hit(3).friendly[0].health == 8, "{}", story(&all));
}

// ---- Deathrattles ----

#[test]
fn golden_sewer_rat_summons_a_four_six_turtle() {
    // Golden Sewer Rat: a 4/6 Taunt Turtle.
    let step = first_death(vec![m("BG19_010_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), [(4, 6)]);
    assert!(step.friendly.iter().filter(|u| u.origin_slot.is_none()).all(|u| has(u, Keyword::Taunt)));
}

#[test]
fn golden_sewer_lord_summons_two_golden_rats() {
    // Golden Sewer Lord: two golden Sewer Rats (6/4) whose Deathrattle summons 4/6 Taunt Turtles.
    let s = fight(side(vec![m("BG35_604_G").stats(1, 1).kw("TAUNT"), v("NONE", 0, 500)]), wall(5));
    let step = after_first_death(&s);
    assert_eq!(summoned(&step.friendly), [(6, 4), (6, 4)]);
    let all = steps(&s, 0);
    assert!(all.iter().any(|st| st.friendly.iter().any(|u| u.origin_slot.is_none() && (u.attack, u.health) == (4, 6) && has(u, Keyword::Taunt))), "no 4/6 Turtle:\n{}", story(&all));
    assert!(step.friendly.iter().filter(|u| u.origin_slot.is_none()).all(|u| u.golden), "the rats are golden");
}

#[test]
fn underrot_infestor_golden_and_erupting_eyestalk_golden() {
    // Golden Underrot Infestor: four 1/1 Tentacles (Aberrations) given its Attack (5): 6/1 each.
    // Golden Erupting Eyestalk: +4/+2 for each Aberration summoned.
    let step = first_death(vec![m("BG37_051_G").stats(5, 1).kw("TAUNT"), m("BG37_050_G").stats(0, 100)], 5);
    assert_eq!(summoned(&step.friendly), vec![(6, 1); 4]);
    assert_eq!(our_stats(&step, &[1]), [(16, 108)]);
}

#[test]
fn erupting_eyestalk_golden_buffs_the_deity() {
    // The Deity (Y'Shaarj, one Aberration short) gets +4/+2 per Aberration summoned; the Infestor's
    // death then awakens it with 10/10 + 4 x (4/2).
    let s = fight(side(vec![m("BG37_051_G").stats(5, 1).kw("TAUNT"), m("BG37_050_G").stats(0, 100)]), wall(5));
    let s = with_deity(s, DeityKind::YShaarj, false, 1, 10, 10);
    assert_eq!(awakened(&s, 10), (26, 18));
}

#[test]
fn yshaarj_summons_the_first_two_dead_aberrations() {
    // Y'Shaarj on the board: Deathrattle: the first 2 Aberrations that died (golden would be 4),
    // with their max stats. Three Aberration Taunts die before it (they attack and die to the
    // wall); the damaged one comes back with its full Health.
    let s = fight(
        side(vec![v("ABERRATION", 2, 1).kw("TAUNT"), v("ABERRATION", 3, 2).kw("TAUNT"), v("ABERRATION", 4, 1).kw("TAUNT"), m("BGFYM_011").stats(0, 1)]),
        wall(1),
    );
    for trial in 0..10 {
        let all = steps(&s, trial);
        let mut order = Vec::new();
        for st in &all {
            for slot in 0..3 {
                if !order.contains(&slot) && all[0].friendly.iter().any(|u| u.origin_slot == Some(slot)) && ours(st, slot).is_none() {
                    order.push(slot);
                }
            }
        }
        let after = after_our_death(&all, 3).unwrap_or_else(|| panic!("Y'Shaarj never died:\n{}", story(&all)));
        let max = [(2, 1), (3, 2), (4, 1)];
        let mut got = summoned(&after.friendly);
        let mut want = vec![max[order[0]], max[order[1]]];
        got.sort_unstable();
        want.sort_unstable();
        assert_eq!(got, want, "trial {trial}: order {order:?}\n{}", story(&all));
    }
}

#[test]
fn baneling_deals_its_attack_on_death() {
    // Deathrattle: damage equal to its Attack to a random enemy minion.
    let all = steps(&fight(side(vec![m("BG31_HERO_811t5").stats(7, 1).kw("TAUNT"), v("NONE", 0, 50)]), wall(5)), 0);
    let (before, after) = death_resolution(&all, 1);
    assert_eq!(before.opponent[0].health - after.opponent[0].health, 7, "{}", story(&all));
}

#[test]
fn bassgill_summons_the_highest_health_murloc_from_hand() {
    let hand = vec![v("MURLOC", 1, 5), v("MURLOC", 1, 9), v("NONE", 1, 20), v("MURLOC", 1, 7)];
    let s = fight(side(vec![m("BG26_350").stats(1, 1).kw("TAUNT"), v("NONE", 0, 50)]).hand(hand), wall(5));
    assert_eq!(summoned(&after_first_death(&s).friendly), [(1, 9)]);
}

#[test]
fn whirl_o_tron_copies_the_two_left_most_deathrattles() {
    // Timewarped Whirl-O-Tron: copies the Deathrattles of Foul Egg (a 3/3 Chicken) and Lost Spirit
    // (your minions +1 Attack), the two left-most other Deathrattles; Tasty Lobster (third) is
    // not copied. It dies first (Taunt) and both copied Deathrattles trigger.
    let s = fight(
        side(vec![m("BG34_Giant_599").stats(1, 1).kw("TAUNT"), m("BG26_RLK_833").stats(0, 50), m("BG26_GIL_513").stats(0, 50), m("BG36_202").stats(0, 50), v("NONE", 0, 50)]),
        wall(5),
    );
    let step = after_first_death(&s);
    assert_eq!(summoned(&step.friendly).len(), 1, "{}", step.label);
    assert_eq!(summoned(&step.friendly)[0].1, 3);
    assert_eq!(our_stats(&step, &[3, 4]), [(1, 50), (1, 50)], "Lost Spirit's +1 Attack, no Lobster buff");
}

#[test]
fn sr_tomb_diver_golden_makes_the_two_right_most_minions_golden() {
    // Foul Egg (0/2) and Tasty Lobster (2/1) become golden: the golden stats plus the bonus they
    // had. The minion to their left stays normal.
    let step = first_death(vec![m("TB_BaconShop_HERO_41_Buddy_G").stats(1, 1), v("NONE", 0, 50), m("BG26_RLK_833").stats(0, 50), m("BG36_202").stats(2, 50)], 5);
    let golden: Vec<bool> = [1, 2, 3].iter().map(|&i| ours(&step, i).unwrap().golden).collect();
    assert_eq!(golden, [false, true, true], "{}", step.label);
    assert_eq!(our_stats(&step, &[2, 3]), [(0, 52), (4, 51)]);
}

#[test]
fn spirit_raptor_calls_upon_the_remembered_elements() {
    // Remembered Fire (double your left-most minion's Attack) and Water (your right-most minion
    // gets Divine Shield and Taunt). Nothing remembered: nothing happens.
    let raptor = || m("BG22_HERO_001_Buddy").stats(1, 1).kw("TAUNT");
    let step = first_death(vec![raptor().ench("BG22_HERO_001_Buddy_e2", &[]).ench("BG22_HERO_001_Buddy_e3", &[]), v("NONE", 3, 50), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(6, 50)]);
    let right = ours(&step, 2).unwrap();
    assert!(has(right, Keyword::DivineShield) && has(right, Keyword::Taunt), "{:?}", right.keywords);
    let step = first_death(vec![raptor(), v("NONE", 3, 50), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(3, 50)]);
    assert!(!has(ours(&step, 2).unwrap(), Keyword::DivineShield));
}

#[test]
fn teammate_only_deathrattles_and_avenges_give_us_nothing() {
    // Shifty Snake (Deathrattle) and Grave Narrator (Avenge (3)) give a card to the teammate:
    // nothing reaches our hand in a solo fight (Timewarped Peggy would buff the Pirate).
    let step = first_death(vec![m("BGDUO31_203").stats(1, 1).kw("TAUNT"), m("BG34_Giant_327").stats(0, 500), v("PIRATE", 0, 500)], 5);
    assert_eq!(our_stats(&step, &[2]), [(0, 500)]);
    let mut board: Vec<M> = (0..3).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    board.extend([m("BGDUO_112").stats(0, 500), m("BG34_Giant_327").stats(0, 500), v("PIRATE", 0, 500)]);
    let all = steps(&fight(side(board), wall(1)), 0);
    assert_eq!(our_stats(&death_resolution(&all, 3).1, &[5]), [(0, 500)]);
}

// ---- Avenge ----

#[test]
fn lichling_hoarder_gets_a_copy_after_three_deaths() {
    // Avenge (3): get a plain copy of a starting minion: one card (Timewarped Peggy: +2/+3 to
    // your Pirates since 37.2.2, +1/+1 before).
    let mut board: Vec<M> = (0..3).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
    board.extend([m("BG36_848").stats(0, 500), m("BG34_Giant_327").stats(0, 500), v("PIRATE", 0, 500)]);
    let all = steps(&fight(side(board), wall(1)), 0);
    assert_eq!(our_stats(&death_resolution(&all, 2).1, &[5]), [(0, 500)]);
    assert_eq!(our_stats(&death_resolution(&all, 3).1, &[5]), [(2, 503)]);
}

#[test]
fn lurker_mutalisk_and_duskmaw() {
    // Lurker: Avenge (1): +1/+1.
    let step = first_death(vec![v("NONE", 0, 1).kw("TAUNT"), m("BG31_HERO_811t7").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1]), [(1, 101)]);
    // Mutalisk: after a friendly minion kills an enemy, +3 Attack.
    let all = steps(&fight(side(vec![v("NONE", 5, 50), m("BG31_HERO_811t6").stats(0, 100)]), side(vec![v("NONE", 0, 1), v("NONE", 0, 1), v("NONE", 0, 1)])), 0);
    assert_eq!(our_stats(&death_resolution(&all, 1).1, &[1]), [(3, 100)]);
    // Timewarped Duskmaw: Avenge (1): your Dragons +6/+4, itself included.
    let step = first_death(vec![v("NONE", 0, 1).kw("TAUNT"), m("BG34_PreMadeChamp_020").stats(0, 100), v("DRAGON", 0, 50), v("NONE", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1, 2, 3]), [(6, 104), (6, 54), (0, 50)]);
}

#[test]
fn sanlayn_scribe_grows_when_another_scribe_dies() {
    // +4/+4 for each of your team's Scribes that died this game (golden +8/+8).
    for (id, gain) in [("BGDUO31_208", 4), ("BGDUO31_208_G", 8)] {
        let step = first_death(vec![m("BGDUO31_208").stats(1, 1).kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(our_stats(&step, &[1]), [(gain, 100 + gain)], "{id}");
    }
}

// ---- Deities ----

#[test]
fn cthun_splits_its_stats_when_it_awakens() {
    // C'Thun (BGFYM_000, DeityKind::CThun): after it awakens, its stats (6/4) are split among the
    // other minions. One Aberration short; the Aberration dies first.
    let s = fight(side(vec![v("ABERRATION", 0, 1).kw("TAUNT"), v("NONE", 0, 50), v("NONE", 0, 50)]), wall(1));
    let s = with_deity(s, DeityKind::CThun, false, 1, 6, 4);
    let step = after_first_death(&s);
    assert_eq!(summoned(&step.friendly), [(6, 4)]);
    let others = our_stats(&step, &[1, 2]);
    assert_eq!((others.iter().map(|x| x.0).sum::<i32>(), others.iter().map(|x| x.1 - 50).sum::<i32>()), (6, 4), "{others:?}");
}

#[test]
fn nzoth_goes_back_to_sleep_and_wakes_after_three_more_aberrations() {
    // N'Zoth (BGFYM_009, DeityKind::NZoth) awakens as a Taunt after the first Aberration dies, the
    // wall kills it at once, then it wakes again after three more Aberrations died.
    let ours: Vec<M> = (0..5).map(|_| v("ABERRATION", 1, 1)).chain([v("NONE", 0, 5000)]).collect();
    let s = with_deity(fight(side(ours), wall(1)), DeityKind::NZoth, false, 1, 1, 1);
    let all = steps(&s, 0);
    let mut wakes = 0;
    for w in all.windows(2) {
        if summoned(&w[0].friendly).is_empty() && !summoned(&w[1].friendly).is_empty() {
            assert!(w[1].friendly.iter().filter(|u| u.origin_slot.is_none()).all(|u| has(u, Keyword::Taunt)), "{}", w[1].label);
            wakes += 1;
        }
    }
    assert_eq!(wakes, 2, "{}", story(&all));
}

#[test]
fn cthrax_wrecker_buffs_the_deity_with_rally_and_deathrattle() {
    // Rally +4/+4, then it dies to the wall: Deathrattle +4/+4 (golden +8/+8 each); it is the last
    // Aberration the Deity waits for.
    for (id, gain) in [("BGDUO_701", 4), ("BGDUO_701_G", 8)] {
        let s = with_deity(fight(side(vec![m(id).stats(1, 1), v("NONE", 0, 500)]), wall(5)), DeityKind::YShaarj, false, 1, 10, 10);
        assert_eq!(awakened(&s, 10), (10 + 2 * gain, 10 + 2 * gain), "{id}");
    }
}

// ---- Rally ----

#[test]
fn golden_rally_minions() {
    // Golden Bonker: Rally: 2 Blood Gems on all your other minions; Windfury: a second Rally.
    let s = fight(side(vec![m("BG20_104_G").stats(1, 50), v("NONE", 0, 50)]).gems(1, 1), wall(0));
    assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((0, 0), (2, 2)));
    let all = steps(&s, 0);
    let attacks = our_attacks(&all, 0);
    assert!(attacks.len() >= 2, "{}", story(&all));
    assert_eq!(our_stats(&attacks[1].1, &[1]), [(4, 54)], "the Windfury attack's Rally");
    // Golden Sanguine Refiner: Rally: your Blood Gems give +2/+2 more; the Bonker's gem then
    // gives the Refiner 3/3.
    let s = fight(side(vec![m("BG33_885_G").stats(1, 50), m("BG20_104").stats(1, 50)]).gems(1, 1), wall(0));
    assert_eq!(gain_at_first_attack(&s, 1, 0), (3, 3));
    // Golden Bigwig Bandit: Rally: 2 Bounties (Timewarped Peggy: +2/+3 per card since 37.2.2).
    let s = fight(side(vec![m("BG33_822_G").stats(1, 50), m("BG34_Giant_327").stats(0, 500), v("PIRATE", 0, 500)]), wall(0));
    assert_eq!(gain_at_first_attack(&s, 0, 2), (4, 6));
}

#[test]
fn golden_last_one_standing_buffs_twice_and_improves_in_between() {
    // One Beast besides it: in some trials the Beast is picked both times, +8/+8 then +16/+16
    // (reading: "improve" adds +8/+8, the printed value; 37.2.2, it was +10/+10). It never gets
    // anything else.
    let s = fight(side(vec![m("BG34_320_G").stats(1, 500), v("BEAST", 0, 50)]), wall(0));
    let mut seen = Vec::new();
    for t in 0..40 {
        let all = steps(&s, t);
        let (before, at) = our_attacks(&all, 0).into_iter().next().unwrap();
        let (b, a) = (ours(&before, 1).unwrap(), ours(&at, 1).unwrap());
        let g = (a.attack - b.attack, a.health - b.health);
        assert!([(0, 0), (8, 8), (16, 16), (24, 24)].contains(&g), "trial {t}: {g:?}");
        seen.push(g);
    }
    assert!(seen.contains(&(24, 24)), "{seen:?}");
}

#[test]
fn seafloor_recruiter_and_golden_balinda() {
    // Seafloor Recruiter: Rally: cast Chef's Choice on the minion to its right (a card to the
    // hand, Timewarped Peggy +2/+3 since 37.2.2). Golden Balinda: it is cast three times.
    let board = |balinda: Option<&'static str>| {
        let mut b = vec![m("BG34_925").stats(1, 50), v("PIRATE", 0, 500), m("BG34_Giant_327").stats(0, 500)];
        b.extend(balinda.map(|id| m(id).stats(0, 500)));
        gain_at_first_attack(&fight(side(b), wall(0)), 0, 1)
    };
    assert_eq!(board(None), (2, 3));
    assert_eq!(board(Some("BG35_883_G")), (6, 9));
}

// ---- Start of Combat ----

#[test]
fn start_of_combat_buffs() {
    // Golden Electric Synthesizer: your other Dragons +2/+2.
    let step = opening(&fight(side(vec![m("BG26_963_G"), v("DRAGON", 1, 50), v("NONE", 1, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[0, 1, 2]), [(6, 8), (3, 52), (1, 50)]);
    // Timewarped Promo-Drake: your minions +5/+5 (no logged improvement).
    let step = opening(&fight(side(vec![m("BG34_Giant_088"), v("NONE", 1, 50)]), wall(0)), 0);
    assert_eq!(our_stats(&step, &[0, 1]), [(11, 11), (6, 55)]);
}

#[test]
fn start_of_combat_summons() {
    // Zergling: a copy of itself (its current stats).
    let step = opening(&fight(side(vec![m("BG31_HERO_811t2").stats(3, 5)]), wall(0)), 0);
    assert_eq!(summoned(&step.friendly), [(3, 5)]);
    // Golden Flighty Scout in the hand (6/6): a copy with double stats.
    let s = fight(side(vec![v("NONE", 0, 50)]).hand(vec![m("BG32_330_G")]), wall(0));
    assert_eq!(summoned(&opening(&s, 0).friendly), [(12, 12)]);
    // Golden Diremuck Forager: the 2 highest-Attack Murlocs of the hand (not the non-Murloc).
    let s = fight(side(vec![m("BG27_556_G"), v("NONE", 0, 50)]).hand(vec![v("MURLOC", 5, 1), v("MURLOC", 9, 1), v("NONE", 20, 1), v("MURLOC", 7, 1)]), wall(0));
    let mut got = summoned(&opening(&s, 0).friendly);
    got.sort_unstable();
    assert_eq!(got, [(7, 1), (9, 1)]);
}

// ---- Listeners ----

#[test]
fn golden_hammer_hero_buffs_on_a_lost_shield() {
    let s = fight(side(vec![v("NONE", 1, 50).kw("DIVINE_SHIELD"), m("BG37_019_G").stats(0, 100)]), wall(1));
    assert_eq!((gain_at_first_attack(&s, 0, 0), gain_at_first_attack(&s, 0, 1)), ((2, 2), (2, 2)));
}

#[test]
fn blade_collector_golden_hits_the_neighbours_of_its_target() {
    let row = side(vec![v("NONE", 0, 100), v("NONE", 0, 100).kw("TAUNT"), v("NONE", 0, 100)]);
    let all = steps(&fight(side(vec![m("BG26_817_G").stats(12, 50)]), row), 0);
    let step = all.iter().find(|st| st.active_attacker.is_some()).unwrap();
    assert_eq!(stats(&step.opponent), [(0, 88), (0, 88), (0, 88)]);
}

#[test]
fn undead_summon_and_excess_summon_listeners() {
    // Cadaver Caretaker dies on a full board: one Skeleton fits, two do not. Golden Thundering
    // Abomination: +6/+6 for the one that fits, +18/+18 for each that does not. Golden Catacomb
    // Crasher: your minions +6/+4 for each that does not. (37.2.2; they were +4/+4, +12/+12 and
    // +4/+4.)
    let board = |listener: &'static str| {
        let mut b = vec![m("BG30_125").stats(1, 1).kw("TAUNT"), m(listener).stats(0, 100)];
        b.extend((0..5).map(|_| v("NONE", 0, 50)));
        let step = first_death(b, 5);
        our_stats(&step, &[1, 2])
    };
    assert_eq!(board("BG30_124_G"), [(42, 142), (0, 50)]);
    assert_eq!(board("BG30_129_G"), [(12, 108), (12, 58)]);
    // A summon that fits: Foul Egg's Undead Chicken, +6/+6.
    let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), m("BG30_124_G").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1]), [(6, 106)]);
}

#[test]
fn golden_ancestral_automaton_counts_other_automatons() {
    // +8/+4 for each other Automaton summoned this game (37.2.2; +6/+4 before). Three were
    // summoned, this one among them (6/8 + 2 x 8/4 = 22/16); Auto Assembler summons a fourth: 30/20.
    let mut s = side(vec![m("BG32_172").stats(2, 1).kw("TAUNT"), m("BG_TTN_401_G").stats(22, 16)]);
    s.automatons_summoned = Some(3);
    let step = after_first_death(&fight(s, wall(5)));
    assert_eq!(our_stats(&step, &[1]), [(30, 20)]);
}

#[test]
fn golden_brann_triggers_battlecries_three_times() {
    // Timewarped Rylak's Deathrattle triggers Rescue Bot's Battlecry; with golden Brann three
    // times: Kalecgos gives your Dragons +3/+3 three times (37.2.2; +2/+2 before).
    let step = first_death(vec![m("BG37_Giant_300").stats(1, 1), m("BG36_854").stats(1, 50).without("TAUNT"), m("TB_BaconUps_045").stats(0, 50), m("BGS_041"), v("DRAGON", 1, 50)], 5);
    assert_eq!(our_stats(&step, &[4]), [(10, 59)]);
}

#[test]
fn many_whelps_grows_when_a_whelp_is_summoned() {
    // Timewarped Bassgill summons Blue Whelp from the hand: +2/+2.
    let s = fight(side(vec![m("BG34_Giant_071").stats(1, 1).kw("TAUNT"), m("BG22_HERO_305_Buddy").stats(0, 100)]).hand(vec![m("BG33_924")]), wall(5));
    let step = after_first_death(&s);
    assert_eq!(summoned(&step.friendly).len(), 1);
    assert_eq!(our_stats(&step, &[1]), [(2, 102)]);
}

#[test]
fn mishmash_copies_what_the_amalgam_gains() {
    // Lost Spirit: your minions +1 Attack. Mishmash gains its own +1 and the Amalgam's +1.
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("TB_BaconShop_HERO_33_Buddy").stats(0, 100), m("TB_BaconShop_HP_033t_SKIN_D").stats(0, 50)], 5);
    assert_eq!(our_stats(&step, &[1, 2]), [(2, 100), (1, 50)]);
    // A minion of a single type is not "your Amalgam". (Whether an all-type minion that is not the
    // Amalgam token counts is open: coverage/questions.md 15; the engine counts every all-type one.)
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("TB_BaconShop_HERO_33_Buddy").stats(0, 100), v("BEAST", 0, 50)], 5);
    assert_eq!(our_stats(&step, &[1]), [(1, 100)]);
}

#[test]
fn golden_tarecgosa_gains_double_stats_in_combat() {
    // "Permanently keeps ... double stats gained in combat": what it gains in combat is doubled
    // as it is gained (upstream cinder and Firestone's simulator both do; no saved fight, see
    // coverage/questions.md 16). Lost Spirit's +1 Attack is +2; the normal one gains +1.
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("BG21_015_G").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1]), [(2, 100)]);
    let step = first_death(vec![m("BG26_GIL_513").kw("TAUNT"), m("BG21_015").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1]), [(1, 100)]);
}

// ---- No combat effect ----
//
// Junk Jouster (BG34_175): "After you Magnetize a minion, give your minions +5/+5": nothing in the
// pool Magnetizes in combat (Apexis Guardian is not in the pool). C'Thun's card itself (BGFYM_000)
// does nothing once on the board; its awakening is the Deity tested above.
