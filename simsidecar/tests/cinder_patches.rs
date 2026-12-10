//! Regression tests for our patches to the vendored cinder-hs (see vendor/cinder-hs/PATCHES.md).
//!
//! The board is the one of a saved fight (game of 2026-12-06 15:18, round 10): Monstrous Macaw
//! attacks first and its Rally triggers the left-most Deathrattle minion, a Mummifier carrying nine
//! Unholy Ritual enchantments ("Deathrattle: summon two 1/1 Skeletons"), while golden Titus makes
//! every Deathrattle trigger three times and Thundering Abomination gains +6/+6 for every Undead
//! that does not fit on the full board. In that fight the Abomination went from 14/6 to 338/330.

use bg_sim_core::{
    Deathrattle, FriendlyDeathrattle, Keyword, Minion, OnSummonEffect, RallyEffect, ReplayStep,
    Scenario, StartMode, Tribe, Warband, replay_combat_steps,
};
use std::num::NonZeroU8;

const ONE: NonZeroU8 = NonZeroU8::MIN;
const MUMMIFIER: usize = 1;
const ABOMINATION: usize = 3;

fn minion(attack: i32, health: i32, tier: u8, tribes: &[Tribe]) -> Minion {
    Minion { attack, health, tier, tribes: tribes.to_vec(), ..Minion::default() }
}

fn fight() -> Scenario {
    let macaw = Minion {
        keywords: vec![Keyword::Reborn],
        rally: Some(RallyEffect::TriggerLeftmostDeathrattle { repeats: ONE }),
        ..minion(6, 4, 3, &[Tribe::Beast])
    };
    let mummifier = Minion {
        keywords: vec![Keyword::Taunt],
        deathrattle: Some(Deathrattle {
            count: 0,
            friendly_effect: Some(FriendlyDeathrattle::GrantKeyword {
                tribe: Tribe::Undead,
                keyword: Keyword::Reborn,
                count: ONE,
            }),
            ..Deathrattle::default()
        }),
        extra_deathrattles: vec![
            Deathrattle { tribes: vec![Tribe::Undead], attack: 1, health: 1, tier: 1, count: 2, ..Deathrattle::default() };
            9
        ],
        ..minion(28, 16, 3, &[Tribe::Undead])
    };
    let handless = Minion {
        deathrattle: Some(Deathrattle {
            tribes: vec![Tribe::Undead],
            attack: 2,
            health: 1,
            keywords: vec![Keyword::Reborn],
            ..Deathrattle::default()
        }),
        ..minion(14, 1, 3, &[Tribe::Undead])
    };
    let abomination = Minion {
        on_summon: Some(OnSummonEffect::BuffSelfOnUndeadSummon { scale: ONE }),
        ..minion(14, 6, 5, &[Tribe::Undead])
    };
    let titus = Minion { golden: true, deathrattle_extra_triggers: 2, ..minion(3, 14, 5, &[]) };
    let balinda = Minion { keywords: vec![Keyword::Taunt], ..minion(31, 36, 6, &[]) };
    let friendly = Warband {
        tavern_tier: 5,
        hero_health: 30,
        undead_attack_bonus: 12,
        minions: vec![macaw, mummifier, handless, abomination, minion(18, 4, 4, &[Tribe::Undead]), titus, balinda],
        ..Warband::default()
    };
    // A single enemy minion: the side with more minions attacks first, so the Macaw opens.
    let opponent = Warband {
        tavern_tier: 5,
        hero_health: 30,
        minions: vec![minion(312, 317, 3, &[])],
        ..Warband::default()
    };
    Scenario { friendly, opponent, damage_cap: None }
}

/// The friendly board right after the opening attack (the Macaw's) of one trial.
fn after_first_attack(trial: u32) -> ReplayStep {
    let steps = replay_combat_steps(&fight(), 1, trial, StartMode::PreCombat, &[], &[]).unwrap();
    let first = steps
        .iter()
        .find(|step| step.active_attacker.is_some())
        .expect("an attack step");
    assert_eq!(first.active_attacker.map(|(side, _)| side), Some(0), "the Macaw attacks first: {}", first.label);
    first.clone()
}

fn unit(step: &ReplayStep, slot: usize) -> &bg_sim_core::ReplayUnit {
    step.friendly.iter().find(|u| u.origin_slot == Some(slot) && !u.is_summon).expect("unit on board")
}

#[test]
fn every_titus_repeat_of_a_deathrattle_feeds_thundering_abomination_on_a_full_board() {
    // 9 rituals x 3 triggers x 2 skeletons, none fits: 54 x (+9/+9) on top of 14/6. The position is
    // a real fight from before patch 37.2.2 (two Skeletons a ritual, +6/+6 each: 338/330 in the game,
    // which this test matched then); since the patch the Abomination gains +9/+9 for each.
    let step = after_first_attack(0);
    let abomination = unit(&step, ABOMINATION);
    assert_eq!((abomination.attack, abomination.health), (500, 492), "{}", step.label);
}

#[test]
fn mummifier_never_gives_reborn_to_itself() {
    for trial in 0..40 {
        let step = after_first_attack(trial);
        let mummifier = unit(&step, MUMMIFIER);
        assert!(!mummifier.keywords.contains(&Keyword::Reborn), "trial {trial}: {:?}", mummifier.keywords);
    }
}

/// A pre-combat fight as the log engine records it: our 3/3 against one minion of the opponent,
/// who holds `hidden_hand` cards whose identities bgsim has erased (as `start_position` does).
/// The log carries no "Elementals played this game" counter, as in every log of the current patch.
fn fight_against(card: &str, golden: bool, hidden_hand: u32) -> bg_state_engine::Combat {
    fight_against_with_tags(card, golden, hidden_hand, serde_json::json!({}))
}

/// As `fight_against`, with extra logged tags on the opponent's minion.
fn fight_against_with_tags(card: &str, golden: bool, hidden_hand: u32, extra_tags: serde_json::Value) -> bg_state_engine::Combat {
    let minion = |id: u32, card: &str, attack: i32, health: i32, golden: bool, keywords: &[&str]| {
        serde_json::json!({"entity_id": id, "card_id": card, "position": 1, "attack": attack,
                           "health": health, "keywords": keywords, "golden": golden})
    };
    let ours = vec![minion(10, "BG_TEST_PLAIN", 3, 3, false, &[])];
    let keywords: &[&str] = if card.starts_with("BG37_014") { &["DEATHRATTLE"] } else { &[] };
    let theirs = vec![minion(20, card, 8, 3, golden, keywords)];
    let hand: Vec<_> = (0..hidden_hand)
        .map(|i| serde_json::json!({"entity_id": 30 + i, "zone": "HAND", "tags": {"ZONE": "HAND"}}))
        .collect();
    let mut tags = serde_json::json!({"ZONE": "PLAY"});
    for (k, v) in extra_tags.as_object().unwrap() {
        tags[k] = v.clone();
    }
    let board = serde_json::json!([{"entity_id": 20, "card_id": card, "zone": "PLAY", "tags": tags}]);
    let snapshot = serde_json::json!({"friendly": {"seat": 1},
                                      "opposing": {"seat": 2, "hand": hand, "minions": board}});
    let fighter = serde_json::json!({"tavern_tier": 6, "effective_health": 30});
    // A Patch 37.2 (Season 15) build, so cinder applies its Land Upheaver rule.
    let setup = serde_json::json!({"hs_build": 258_741, "friendly": fighter, "opposing": fighter, "damage_cap": "uncapped", "first_attacker": null});
    serde_json::from_value(serde_json::json!({
        "round": 12, "clock": "20:00:00", "friendly": ours, "opposing": theirs, "snapshot": snapshot,
        "start": {"clock": "20:00:00", "friendly": ours, "opposing": theirs, "setup": setup, "snapshot": snapshot},
    }))
    .unwrap()
}

fn test_cards() -> Vec<bg_card_db::Card> {
    let card = |id: &str, dbf: u32, name: &str, attack: i32, health: i32, races: &[&str], mechanics: &[&str]| {
        serde_json::json!({"id": id, "dbfId": dbf, "name": name, "type": "MINION", "set": "BATTLEGROUNDS",
                           "techLevel": 6, "attack": attack, "health": health, "races": races,
                           "mechanics": mechanics, "isBattlegroundsPoolMinion": true})
    };
    let json = serde_json::json!([
        card("BG_TEST_PLAIN", 900001, "Plain Test Minion", 3, 3, &[], &[]),
        card("BG37_014", 900002, "Land Upheaver", 8, 3, &["ELEMENTAL"], &["DEATHRATTLE"]),
        card("BG37_014_G", 900003, "Land Upheaver", 16, 6, &["ELEMENTAL"], &["DEATHRATTLE"]),
        card("BG27_556", 900004, "Diremuck Forager", 4, 5, &["MURLOC"], &["TRIGGER_VISUAL"]),
        card("BG37_019", 900005, "Hammer Hero", 4, 4, &["MECHANICAL"], &["TRIGGER_VISUAL"]),
    ]);
    bg_card_db::import(json.to_string().as_bytes()).unwrap()
}

#[test]
fn land_upheaver_is_reported_when_the_elementals_played_count_is_not_logged() {
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    for (card, golden) in [("BG37_014", false), ("BG37_014_G", true)] {
        let estimate =
            bg_sim_core::observed::estimate_from_start(&fight_against(card, golden, 0), &test_cards(), settings)
                .unwrap();
        let reported: Vec<_> = estimate.unsupported_effects.iter().filter_map(|e| e.card_id.as_deref()).collect();
        assert_eq!(reported, [card], "{:?}", estimate.unsupported_effects);
    }
}

#[test]
fn diremuck_forager_is_reported_when_the_opponents_hand_is_hidden() {
    // In the saved game of 2026-12-06 20:40 the opponent's Diremuck Forager summoned hand Murlocs in
    // rounds 12, 14 and 15; without their identities the simulator left them out and overrated the
    // damage we deal, silently.
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let reported = |hidden_hand| {
        let estimate =
            bg_sim_core::observed::estimate_from_start(&fight_against("BG27_556", false, hidden_hand), &test_cards(), settings)
                .unwrap();
        estimate.unsupported_effects.iter().filter_map(|e| e.card_id.clone()).collect::<Vec<_>>()
    };
    assert_eq!(reported(2), ["BG27_556"]);
    assert!(reported(0).is_empty(), "an empty hand has nothing to summon");
}

#[test]
fn a_flighty_scout_in_hand_still_fights_when_the_board_is_empty() {
    // Saved game of 2026-12-06 22:00, rounds 1 and 2: our board was empty and Flighty Scout (3/3)
    // in hand summoned its copy at Start of Combat; the fights ended in a tie and a win. cinder
    // decided the fight as lost before Start of Combat ran.
    let scout = Minion {
        is_flighty_scout: true,
        in_hand_soc: Some(bg_sim_core::InHandStartOfCombat::SummonCopy { double_stats: false }),
        ..minion(3, 3, 1, &[])
    };
    // Every saved log is a Season 15 (Patch 37.2) game.
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let friendly = Warband { tavern_tier: 1, hero_health: 30, hand: vec![scout], effects, ..Warband::default() };
    let opponent =
        Warband { tavern_tier: 1, hero_health: 30, minions: vec![minion(3, 3, 1, &[])], effects, ..Warband::default() };
    let scenario = Scenario { friendly, opponent, damage_cap: Some(5) };
    let settings = bg_sim_core::Settings { iterations: 50, seed: 1, time_budget: None, precision: None };
    let sim = bg_sim_core::simulate(&scenario, settings).unwrap();
    assert_eq!((sim.wins, sim.ties, sim.losses), (0, sim.completed, 0), "3/3 against 3/3 is a tie");
}

#[test]
fn steadfast_spirit_has_its_deathrattle() {
    // "Reborn. Deathrattle: Give your minions +1/+1" (+2/+2 golden). In the saved game of
    // 2026-12-06 17:57 it triggered 20 times (BG28_306e on every friendly minion); cinder had no rule.
    use bg_sim_core::coverage::{Status, mechanic_status_by_id};
    for id in ["BG28_306", "BG28_306_G"] {
        assert_eq!(mechanic_status_by_id(id, "DEATHRATTLE"), Status::Supported, "{id}");
        let mechanics = ["DEATHRATTLE".to_string(), "REBORN".to_string()];
        let (support, why) = bg_sim_core::support::status(id, "MINION", &mechanics);
        assert_eq!(support, bg_sim_core::support::Support::Implemented, "{id}: {why}");
    }
}

#[test]
fn start_of_combat_still_runs_when_one_board_is_empty() {
    // An empty board decides who wins, but not what the winners look like (an opening effect may
    // summon or buff them, and survivors set the damage). cinder skipped the whole opening phase.
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let opener = Minion {
        start_of_combat: Some(bg_sim_core::StartOfCombat::BuffWarband { attack: 1, health: 1 }),
        ..minion(1, 1, 1, &[])
    };
    let friendly = Warband { tavern_tier: 1, hero_health: 30, effects, ..Warband::default() };
    let opponent = Warband { tavern_tier: 1, hero_health: 30, minions: vec![opener], effects, ..Warband::default() };
    let scenario = Scenario { friendly, opponent, damage_cap: None };
    let log = bg_sim_core::replay_combat_log(&scenario, 1, 0, StartMode::PreCombat, &[], &[]).unwrap().join("\n");
    assert!(log.contains("After Start of Combat"), "{log}");
}

#[test]
fn hammer_hero_buffs_by_the_amount_the_log_shows() {
    // Saved game of 2026-12-06 14:24, round 13: the opponent's Hammer Hero had been improved 13
    // times (TAG_SCRIPT_DATA_NUM_1 = 14) and every BG37_019e it put on in combat was +14/+14.
    // cinder used the base +1/+1.
    let cards = test_cards();
    let minion = |id: u32, card: &str| serde_json::json!({"entity_id": id, "card_id": card, "position": 1,
        "attack": 70, "health": 70, "keywords": [], "golden": false});
    let ours = vec![minion(10, "BG_TEST_PLAIN")];
    let theirs = vec![minion(20, "BG37_019")];
    let entity = serde_json::json!({"entity_id": 20, "card_id": "BG37_019", "zone": "PLAY",
        "tags": {"ZONE": "PLAY", "TAG_SCRIPT_DATA_NUM_1": "14", "TAG_SCRIPT_DATA_NUM_3": "13"}});
    let snapshot = serde_json::json!({"friendly": {"seat": 1}, "opposing": {"seat": 2, "minions": [entity]}});
    let fighter = serde_json::json!({"tavern_tier": 6, "effective_health": 30});
    let setup = serde_json::json!({"hs_build": 258_741, "friendly": fighter, "opposing": fighter,
                                   "damage_cap": "uncapped", "first_attacker": null});
    let fight: bg_state_engine::Combat = serde_json::from_value(serde_json::json!({
        "round": 13, "clock": "14:00:00", "friendly": ours, "opposing": theirs, "snapshot": snapshot,
        "start": {"clock": "14:00:00", "friendly": ours, "opposing": theirs, "setup": setup, "snapshot": snapshot},
    }))
    .unwrap();
    let scenario = bg_sim_core::observed::scenario_from_combat(&fight, &cards, StartMode::PreCombat).unwrap();
    assert_eq!(
        scenario.opponent.minions[0].on_lose_shield,
        Some(bg_sim_core::OnLoseShieldEffect::BuffWarband { attack: 14, health: 14 })
    );
}

#[test]
fn land_upheaver_uses_the_buff_the_log_shows() {
    // Saved game of 2026-12-06 20:14, round 12: at the first attack the opponent's Land Upheaver
    // carried TAG_SCRIPT_DATA_NUM_1 = 88, and each of its six Deathrattle triggers gave +88/+88.
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    for (card, golden, base) in [("BG37_014", false, 88), ("BG37_014_G", true, 176)] {
        let fight = fight_against_with_tags(card, golden, 0, serde_json::json!({"TAG_SCRIPT_DATA_NUM_1": "88"}));
        let scenario = bg_sim_core::observed::scenario_from_combat(&fight, &test_cards(), StartMode::PreCombat).unwrap();
        let effect = scenario.opponent.minions[0].deathrattle.as_ref().and_then(|dr| dr.friendly_effect);
        assert_eq!(effect, Some(FriendlyDeathrattle::BuffElementalsByPlayed { base, per_elemental: 0, base_health: base, per_elemental_health: 0 }), "{card}");
        let estimate = bg_sim_core::observed::estimate_from_start(&fight, &test_cards(), settings).unwrap();
        assert!(estimate.unsupported_effects.is_empty(), "{card}: {:?}", estimate.unsupported_effects);
    }
    // Since 37.2.2 the buff is +3/+2, so the two stats differ: the Health comes from NUM_2 when the
    // log has it (no post-patch game has been saved yet; coverage/questions.md).
    for (card, golden, copies) in [("BG37_014", false, 1), ("BG37_014_G", true, 2)] {
        let fight = fight_against_with_tags(card, golden, 0, serde_json::json!({"TAG_SCRIPT_DATA_NUM_1": "33", "TAG_SCRIPT_DATA_NUM_2": "22"}));
        let scenario = bg_sim_core::observed::scenario_from_combat(&fight, &test_cards(), StartMode::PreCombat).unwrap();
        let effect = scenario.opponent.minions[0].deathrattle.as_ref().and_then(|dr| dr.friendly_effect);
        assert_eq!(effect, Some(FriendlyDeathrattle::BuffElementalsByPlayed { base: 33 * copies, per_elemental: 0, base_health: 22 * copies, per_elemental_health: 0 }), "{card}");
    }
}
