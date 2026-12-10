//! Balance patch 37.2.2 (2026-12-10): the changed cards whose new value no other test file
//! exercises by card id (vendor/cinder-hs/PATCHES.md #58). The other changed cards are covered
//! where they were first checked: tests/cards_round3.rs (Land Upheaver), cards_round4.rs,
//! cards_round4_mid.rs, cards_round5_a.rs, cards_round5_b.rs and cards_round5_c.rs.
//! Every test builds its fight by card id (tests/common); values are the patched enUS card text.

mod common;
use bg_sim_core::support::Support;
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

/// What our slot gained in the n-th attack (0-based) of our `attacker` slot: (Attack, Health).
fn gain_at_attack(s: &Scenario, trial: u32, attacker: usize, nth: usize, slot: usize) -> (i32, i32) {
    let all = steps(s, trial);
    let attacks = our_attacks(&all, attacker);
    let (before, at) = attacks.get(nth).unwrap_or_else(|| panic!("no attack #{nth}:\n{}", story(&all)));
    let (b, a) = (ours(before, slot).unwrap(), ours(at, slot).unwrap());
    (a.attack - b.attack, a.health - b.health)
}

/// A fight against `wall(attack)` with a sleeping 10/10 Deity that awakens on the next
/// Aberration death.
fn with_deity(ours: Vec<M>, attack: i32) -> Scenario {
    let mut s = fight(side(ours), wall(attack));
    s.friendly.deity = Some(Deity { kind: DeityKind::YShaarj, golden: false, remaining: 1, attack: 10, health: 10 });
    s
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

// ---- Deathrattles ----

#[test]
fn goldrinn_gives_beasts_six_six() {
    // BGS_018: "Your Beasts have +6/+6 this game (wherever they are)" (+5/+5 before): the Beast on
    // the board, not the others, and the Chicken (Undead Beast, 3/3) summoned later.
    let s = fight(side(vec![m("BGS_018").stats(1, 1).kw("TAUNT"), m("BG26_RLK_833").stats(1, 1), v("BEAST", 0, 500), v("NONE", 0, 500)]), wall(5));
    let all = steps(&s, 0);
    assert_eq!(our_stats(&after_our_death(&all, 0).unwrap(), &[2, 3]), [(6, 506), (0, 500)]);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("the egg never died:\n{}", story(&all)));
    assert_eq!(summoned(&step.friendly), [(9, 9)], "BGS_018: the Chicken");
}

#[test]
fn plaguerunner_gives_undead_three_attack() {
    // BG34_690: "Your Undead have +3 Attack this game, wherever they are" (+2 before).
    let s = fight(side(vec![m("BG34_690").stats(1, 1).kw("TAUNT"), m("BG26_RLK_833").stats(1, 1), v("UNDEAD", 0, 500), v("NONE", 0, 500)]), wall(5));
    let all = steps(&s, 0);
    assert_eq!(our_stats(&after_our_death(&all, 0).unwrap(), &[2, 3]), [(3, 500), (0, 500)]);
    let step = after_our_death(&all, 1).unwrap_or_else(|| panic!("the egg never died:\n{}", story(&all)));
    assert_eq!(summoned(&step.friendly), [(6, 3)], "BG34_690: the Chicken");
}

#[test]
fn unholy_ritual_summons_one_skeleton() {
    // BG37_900e: "Deathrattle: Summon one 1/1 Skeleton" (two before); two Rituals: two Skeletons.
    let step = first_death(vec![v("UNDEAD", 1, 1).kw("TAUNT").kw("DEATHRATTLE").ench("BG37_900e", &[]), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), [(1, 1)]);
    let step = first_death(vec![v("UNDEAD", 1, 1).kw("TAUNT").kw("DEATHRATTLE").ench("BG37_900e", &[]).ench("BG37_900e", &[]), v("NONE", 0, 50)], 5);
    assert_eq!(summoned(&step.friendly), [(1, 1), (1, 1)]);
}

#[test]
fn leyline_surfacer_gets_an_arcane_absorption() {
    // BG35_881 is back in the pool: "Battlecry and Deathrattle: Get an Arcane Absorption" (golden:
    // two). A card to the hand: Peggy gives the marker +2/+2 per card.
    for (id, cards) in [("BG35_881", 1), ("BG35_881_G", 2)] {
        let [peggy, marker] = peggy_and_marker();
        let step = first_death(vec![m(id).stats(1, 1).kw("TAUNT"), peggy, marker], 5);
        assert_eq!(our_stats(&step, &[2]), [(2 * cards, 500 + 2 * cards)], "{id}: Deathrattle");
        // Timewarped Rylak's Deathrattle triggers the Battlecry of the minion next to it.
        let [peggy, marker] = peggy_and_marker();
        let step = first_death(vec![m("BG37_Giant_300").stats(1, 1), m(id).stats(0, 500).without("TAUNT"), peggy, marker], 5);
        assert_eq!(our_stats(&step, &[3]), [(2 * cards, 500 + 2 * cards)], "{id}: Battlecry");
    }
    for id in ["BG35_881", "BG35_881_G"] {
        assert_eq!(bg_sim_core::support::status(id, "MINION", &["BATTLECRY".into(), "DEATHRATTLE".into()]).0, Support::Implemented, "{id}");
    }
}

#[test]
fn timewarped_converter_gives_the_deity_three_three() {
    // BG37_Giant_528 (an Aberration): "Deathrattle: Give your Deity +3/+3" (+4/+4 before); nothing
    // was discarded this game.
    let s = with_deity(vec![m("BG37_Giant_528").stats(1, 1).kw("TAUNT"), v("NONE", 0, 500)], 10);
    assert_eq!(awakened_deity(&s), (13, 13));
}

// ---- Summon listeners ----

#[test]
fn thundering_abomination_and_catacomb_crasher_on_a_full_board() {
    // Cadaver Caretaker dies on a full board: one Skeleton fits, two do not. Thundering
    // Abomination BG30_124: +3/+3 for the one that fits, +9/+9 for each that does not (+2/+2 and
    // +6/+6 before). Catacomb Crasher BG30_129: your minions +3/+2 for each that does not (+2/+2
    // before). Saronite Colossus BG37_039: your highest-Health minion +12/+12 for each that does
    // not (golden +24/+24; +10/+10 and +20/+20 before).
    let board = |listener: &'static str| {
        let mut b = vec![m("BG30_125").stats(1, 1).kw("TAUNT"), m(listener).stats(0, 100)];
        b.extend((0..5).map(|_| v("NONE", 0, 50)));
        our_stats(&first_death(b, 5), &[1, 2])
    };
    assert_eq!(board("BG30_124"), [(3 + 2 * 9, 100 + 3 + 2 * 9), (0, 50)]);
    assert_eq!(board("BG30_129"), [(6, 104), (6, 54)]);
    assert_eq!(board("BG37_039"), [(24, 124), (0, 50)]);
    assert_eq!(board("BG37_039_G"), [(48, 148), (0, 50)]);
    // A summon that fits: Foul Egg's Undead Chicken, +3/+3.
    let step = first_death(vec![m("BG26_RLK_833").kw("TAUNT"), m("BG30_124").stats(0, 100)], 5);
    assert_eq!(our_stats(&step, &[1]), [(3, 103)]);
}

#[test]
fn humming_bird_also_reaches_other_minions_summoned_later() {
    // BG26_805: "Your minions have increased Attack for the rest of this combat" (your Beasts
    // before): Cadaver Caretaker's 1/1 Skeletons (Undead) get the +1 (golden +2) too.
    for (id, gain) in [("BG26_805", 1), ("BG26_805_G", 2)] {
        let step = first_death(vec![m("BG30_125").stats(1, 1).kw("TAUNT"), m(id).stats(0, 100)], 5);
        assert_eq!(summoned(&step.friendly), vec![(1 + gain, 1); 3], "{id}");
        assert_eq!(our_stats(&step, &[1]), [(gain, 100)], "{id}");
    }
}

// ---- Avenge and hand cards ----

#[test]
fn timewarped_traveler_is_avenge_three() {
    // BG34_Giant_605: "Avenge (3): Get a random 1-Cost card from the Minor Timewarp" (golden: two;
    // Avenge (4) before). Peggy gives the marker +2/+2 per card.
    for (id, cards) in [("BG34_Giant_605", 1), ("BG34_Giant_605_G", 2)] {
        let [peggy, marker] = peggy_and_marker();
        let mut board: Vec<M> = (0..3).map(|_| v("NONE", 0, 1).kw("TAUNT")).collect();
        board.extend([m(id).stats(0, 500), peggy, marker]);
        let all = steps(&fight(side(board), wall(1)), 0);
        assert_eq!(our_stats(&death_resolution(&all, 2).1, &[5]), [(0, 500)], "{id}: two deaths");
        assert_eq!(our_stats(&death_resolution(&all, 3).1, &[5]), [(2 * cards, 500 + 2 * cards)], "{id}: three deaths");
    }
}

#[test]
fn the_shadow_of_doubt_gives_the_deity_five_five() {
    // BG36_109: each card added to the hand gives the Deity +5/+5 (+4/+5 before). Rescue Bot dies
    // first and gets one card; then the Aberration dies and the Deity (10/10) awakens.
    let s = with_deity(vec![m("BG36_854").stats(1, 1), v("ABERRATION", 1, 1).kw("TAUNT"), m("BG36_109").stats(10, 500)], 5);
    assert_eq!(awakened_deity(&s), (15, 15));
}

#[test]
fn timewarped_soldier_does_nothing_in_combat() {
    // BG37_Giant_521: "Whenever this gains stats outside combat, also give the stats to your
    // Deity" (before 37.2.2 also in combat): Lost Spirit's +1 Attack gives the Deity nothing, and
    // the card is not reported as an unmodeled effect.
    for id in ["BG37_Giant_521", "BG37_Giant_521_G"] {
        let s = with_deity(vec![m("BG26_GIL_513").stats(1, 1), v("ABERRATION", 1, 1).kw("TAUNT"), m(id).stats(0, 500)], 5);
        assert_eq!(s.friendly.minions[2].on_ally_stat_gain, None, "{id}");
        assert_eq!(awakened_deity(&s), (10, 10), "{id}");
        assert_eq!(bg_sim_core::support::status(id, "MINION", &["TRIGGER_VISUAL".into()]).0, Support::NoCombatEffect, "{id}");
    }
}

// ---- Missions ----

#[test]
fn mission_thresholds() {
    let mission = |id: &'static str| fight(side(vec![m(id)]), wall(0)).friendly.minions[0].combat_mission;
    // Crypt Crawler: once 15 friendly minions die (18 before).
    assert_eq!(mission("BG37_042"), Some(CombatMission { event: CombatMissionEvent::FriendlyDeath, remaining: 15, reward: CombatMissionReward::ImproveUndeadAttack { attack: 10 } }));
    // Loti, Devilsaur Form: once this deals 40 damage (60 before), a card (golden: two).
    for (id, cards) in [("BG37_324", 1), ("BG37_324_G", 2)] {
        let got = mission(id).unwrap_or_else(|| panic!("{id}: no mission"));
        assert_eq!((got.event, got.remaining), (CombatMissionEvent::DamageDealt, 40), "{id}");
        assert!(matches!(got.reward, CombatMissionReward::GainHandCards { count } if count.get() == cards), "{id}: {:?}", got.reward);
    }
    // Greymist Infiltrator: once this deals 15 damage (before: once this takes 20 damage).
    for (id, cards) in [("BG37_863", 1), ("BG37_863_G", 2)] {
        let got = mission(id).unwrap_or_else(|| panic!("{id}: no mission"));
        assert_eq!((got.event, got.remaining), (CombatMissionEvent::DamageDealt, 15), "{id}");
        assert!(matches!(got.reward, CombatMissionReward::GainHandCards { count } if count.get() == cards), "{id}: {:?}", got.reward);
    }
}

#[test]
fn greymist_infiltrator_counts_the_damage_it_deals() {
    for (id, cards) in [("BG37_863", 1), ("BG37_863_G", 2)] {
        // 15 Attack: done with its first attack; Peggy gives the marker +2/+2 per card.
        let [peggy, marker] = peggy_and_marker();
        let s = fight(side(vec![m(id).stats(15, 500), peggy, marker]), wall(0));
        assert_eq!(gain_at_attack(&s, 0, 0, 0, 2), (2 * cards, 2 * cards), "{id}");
        assert_eq!(gain_at_attack(&s, 0, 0, 1, 2), (0, 0), "{id}: only once");
        // 14 Attack: not yet with the first attack, with the second.
        let [peggy, marker] = peggy_and_marker();
        let s = fight(side(vec![m(id).stats(14, 500), peggy, marker]), wall(0));
        assert_eq!(gain_at_attack(&s, 0, 0, 0, 2), (0, 0), "{id}: 14 damage");
        assert_eq!(gain_at_attack(&s, 0, 0, 1, 2), (2 * cards, 2 * cards), "{id}: 28 damage");
        // Damage it takes no longer counts: 0 Attack, hit for 20 each time, nothing comes.
        let [peggy, marker] = peggy_and_marker();
        let s = fight(side(vec![m(id).stats(0, 500).kw("TAUNT"), peggy, marker]), wall(20));
        let all = steps(&s, 0);
        let hit = all.iter().find(|st| ours(st, 0).is_some_and(|u| u.health <= 440)).unwrap_or_else(|| panic!("{id}: never hit three times:\n{}", story(&all)));
        assert_eq!(our_stats(hit, &[2]), [(0, 500)], "{id}: damage taken");
    }
}

// ---- Rally ----

#[test]
fn the_last_one_standing_gives_eight_eight_and_improves() {
    // BG34_320: "Rally: Give a friendly minion of each type +8/+8 permanently and improve this"
    // (+10/+10 before). One Beast besides it (it has every type itself): the Beast gets +8/+8 in
    // some trials, and +16/+16 from the second Rally (reading: "improve" adds the printed +8/+8).
    let s = fight(side(vec![m("BG34_320").stats(1, 500), v("BEAST", 0, 50)]), wall(0));
    let (mut first, mut second) = (Vec::new(), Vec::new());
    for t in 0..40 {
        let g = gain_at_attack(&s, t, 0, 0, 1);
        assert!([(0, 0), (8, 8)].contains(&g), "trial {t}: {g:?}");
        first.push(g);
        let g = gain_at_attack(&s, t, 0, 1, 1);
        assert!([(0, 0), (16, 16)].contains(&g), "trial {t}, second Rally: {g:?}");
        second.push(g);
    }
    assert!(first.contains(&(8, 8)) && second.contains(&(16, 16)), "{first:?} {second:?}");
}

// ---- Keywords and base values ----

#[test]
fn timewarped_sea_glass_has_no_divine_shield_any_more() {
    for id in ["BG34_Giant_110", "BG34_Giant_110_G"] {
        let s = fight(side(vec![m(id)]), wall(0));
        assert!(!s.friendly.minions[0].keywords.contains(&Keyword::DivineShield), "{id}: {:?}", s.friendly.minions[0].keywords);
    }
}

#[test]
fn base_values_changed_by_the_patch() {
    // (tier, Attack, Health) the Season 15 table gives the normal card; goldens are doubled.
    let base = |id: &str| {
        let c = bg_sim_core::season_15::card_changes(id, false);
        (c.tier, c.attack, c.health)
    };
    assert_eq!(base("BG32_235"), (Some(3), Some(3), Some(5)), "Surfing Sylvar");
    assert_eq!(base("BG35_602"), (None, None, Some(9)), "Lurking Leviathan");
    assert_eq!(base("BG36_762"), (None, Some(4), Some(8)), "Devilish Distractor");
    assert_eq!(base("BGS_018"), (Some(6), Some(6), Some(6)), "Goldrinn, the Great Wolf");
    assert_eq!(base("BGS_078").0, Some(4), "Monstrous Macaw");
    assert_eq!(bg_sim_core::season_15::card_changes("BG34_Giant_362", false).cost, Some(2), "Timewarped Goldrinn");
    // Leyline Surfacer and Air Baller are back in the pool.
    for id in ["BG35_881", "BG36_181"] {
        assert!(!bg_sim_core::season_15::rotates_out(id), "{id}");
        assert!(bg_sim_core::season_15::returns_to_pool(id), "{id}");
    }
}
