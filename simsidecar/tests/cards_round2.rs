//! Regression tests for the cards implemented in round 2 of the coverage work (see
//! vendor/cinder-hs/PATCHES.md, #10 onwards, and coverage/COVERAGE.md). Every expected value comes
//! from a saved fight where one exists (named by log file and round, never by player).

use bg_sim_core::{StartMode, StartOfCombatRule, Tribe};
use serde_json::{Value, json};

/// One minion of a logged board: card id, stats, golden, keyword tags and extra entity tags.
struct M<'a> {
    card: &'a str,
    attack: i32,
    health: i32,
    keywords: &'a [&'a str],
    tags: Value,
}

fn m<'a>(card: &'a str, attack: i32, health: i32) -> M<'a> {
    M { card, attack, health, keywords: &[], tags: json!({}) }
}

/// Catalog entries for the cards the tests use, with their real types, races and mechanics.
fn cards() -> Vec<bg_card_db::Card> {
    let card = |id: &str, dbf: u32, name: &str, tier: u8, attack: i32, health: i32, races: &[&str], mechanics: &[&str]| {
        json!({"id": id, "dbfId": dbf, "name": name, "type": "MINION", "set": "BATTLEGROUNDS",
               "techLevel": tier, "attack": attack, "health": health, "races": races,
               "mechanics": mechanics, "isBattlegroundsPoolMinion": true})
    };
    let list = json!([
        card("BG_TEST_PLAIN", 900001, "Plain Test Minion", 1, 3, 3, &[], &[]),
        card("BG_TEST_DRAGON", 900002, "Plain Test Dragon", 1, 3, 3, &["DRAGON"], &[]),
        card("BG32_822", 900010, "Fire-forged Evoker", 6, 8, 6, &["DRAGON"], &["START_OF_COMBAT", "TRIGGER_VISUAL"]),
        card("BG32_822_G", 900011, "Fire-forged Evoker", 6, 16, 12, &["DRAGON"], &["START_OF_COMBAT", "TRIGGER_VISUAL"]),
        card("BG34_Giant_041", 900012, "Timewarped Greenskeeper", 3, 5, 9, &["DRAGON"], &["BACON_RALLY"]),
        card("BG33_890t", 900013, "Magicfin Apprentice", 1, 1, 1, &["MURLOC"], &["BATTLECRY"]),
        card("BG37_322", 900014, "Great Wolf Cub", 3, 4, 5, &["BEAST"], &["BATTLECRY"]),
        card("BG34_142", 900015, "Costume Enthusiast", 5, 4, 5, &["MURLOC"], &["DIVINE_SHIELD", "START_OF_COMBAT", "TRIGGER_VISUAL"]),
        card("BG31_HERO_802pt", 900017, "Colossus", 5, 6, 12, &["MECHANICAL"], &["BACON_RALLY", "TRIGGER_VISUAL"]),
        card("BG31_HERO_802pt1", 900018, "Carrier", 5, 4, 12, &["MECHANICAL"], &["AVENGE"]),
        card("BG31_HERO_802pt5", 900019, "Void Ray", 5, 7, 1, &["MECHANICAL"], &["DIVINE_SHIELD", "TRIGGER_VISUAL"]),
        card("BG36_730", 900020, "Trapped Clapper", 3, 3, 3, &["BEAST"], &["DEATHRATTLE"]),
        card("BG32_336", 900021, "Gormling Gourmet", 4, 3, 6, &[], &["BATTLECRY", "DEATHRATTLE", "TAUNT"]),
        card("BG37_330", 900022, "U'cha the Mighty", 4, 4, 4, &["BEAST"], &["DEATHRATTLE"]),
        card("BG37_Giant_528", 900023, "Timewarped Converter", 5, 5, 5, &["UNDEAD"], &["DEATHRATTLE"]),
        card("BG37_049", 900024, "Tainted Tormentor", 5, 5, 5, &["DEMON"], &["TRIGGER_VISUAL"]),
        card("BG26_354", 900016, "Choral Mrrrglr", 6, 6, 6, &["MURLOC"], &["START_OF_COMBAT", "TRIGGER_VISUAL"]),
    ]);
    bg_card_db::import(list.to_string().as_bytes()).unwrap()
}

fn board(side: &[M], first_id: u32) -> (Vec<Value>, Vec<Value>) {
    let mut minions = Vec::new();
    let mut entities = Vec::new();
    for (i, x) in side.iter().enumerate() {
        let id = first_id + i as u32;
        let golden = x.card.ends_with("_G");
        minions.push(json!({"entity_id": id, "card_id": x.card, "position": i + 1, "attack": x.attack,
                            "health": x.health, "keywords": x.keywords, "golden": golden}));
        let mut tags = json!({"ZONE": "PLAY"});
        for (k, v) in x.tags.as_object().unwrap() {
            tags[k] = v.clone();
        }
        entities.push(json!({"entity_id": id, "card_id": x.card, "zone": "PLAY", "tags": tags}));
    }
    (minions, entities)
}

/// A pre-combat fight as the log engine records it (a Season 15 build, tavern tier 6, no cap).
fn combat(ours: &[M], theirs: &[M]) -> bg_state_engine::Combat {
    let (our_minions, our_entities) = board(ours, 10);
    let (their_minions, their_entities) = board(theirs, 40);
    let snapshot = json!({"friendly": {"seat": 1, "minions": our_entities},
                          "opposing": {"seat": 2, "minions": their_entities}});
    let fighter = json!({"tavern_tier": 6, "effective_health": 30});
    let setup = json!({"hs_build": 258_741, "friendly": fighter, "opposing": fighter,
                       "damage_cap": "uncapped", "first_attacker": null});
    serde_json::from_value(json!({
        "round": 10, "clock": "20:00:00", "friendly": our_minions, "opposing": their_minions, "snapshot": snapshot,
        "start": {"clock": "20:00:00", "friendly": our_minions, "opposing": their_minions, "setup": setup, "snapshot": snapshot},
    }))
    .unwrap()
}

fn scenario(ours: &[M], theirs: &[M]) -> bg_sim_core::Scenario {
    bg_sim_core::observed::scenario_from_combat(&combat(ours, theirs), &cards(), StartMode::PreCombat).unwrap()
}

/// Card ids cinder reports as not (fully) simulated for this fight.
fn reported(ours: &[M], theirs: &[M]) -> Vec<String> {
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&combat(ours, theirs), &cards(), settings).unwrap();
    estimate.unsupported_effects.iter().filter_map(|e| e.card_id.clone()).collect()
}

fn support(id: &str, mechanics: &[&str]) -> bg_sim_core::support::Support {
    let mechanics: Vec<String> = mechanics.iter().map(|s| s.to_string()).collect();
    bg_sim_core::support::status(id, "MINION", &mechanics).0
}

/// The friendly board right before the first attack of one simulated trial.
fn before_first_attack(s: &bg_sim_core::Scenario, trial: u32) -> bg_sim_core::ReplayStep {
    let steps = bg_sim_core::replay_combat_steps(s, 1, trial, StartMode::PreCombat, &[], &[]).unwrap();
    let i = steps.iter().position(|step| step.active_attacker.is_some()).expect("an attack");
    steps[i.saturating_sub(1)].clone()
}

#[test]
fn fire_forged_evoker_buffs_dragons_by_its_logged_value() {
    // Saved log 20261206-132507_game2, round 9: the opponent's Evoker had TAG_SCRIPT_DATA_NUM_1/2 =
    // 16 (7 Tavern spells cast, NUM_3 = 7) and its Start of Combat put BG32_822e +16/+16 on every
    // Dragon, itself included. 20261206-211343_game3 round 7: 8/8, an Amalgam counted as a Dragon.
    let evoker = M { tags: json!({"TAG_SCRIPT_DATA_NUM_1": "16", "TAG_SCRIPT_DATA_NUM_2": "16"}), ..m("BG32_822", 8, 6) };
    let s = scenario(&[evoker, m("BG_TEST_DRAGON", 3, 3), m("BG_TEST_PLAIN", 3, 3)], &[m("BG_TEST_PLAIN", 1, 1)]);
    assert_eq!(
        s.friendly.minions[0].start_of_combat_rule,
        Some(StartOfCombatRule::BuffTribe { tribe: Tribe::Dragon, attack: 16, health: 16, other_only: false })
    );
    let step = before_first_attack(&s, 0);
    let stats: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
    assert_eq!(stats, [(24, 22), (19, 19), (3, 3)], "{}", step.label);
    assert!(reported(&[m("BG32_822", 8, 6)], &[m("BG_TEST_PLAIN", 1, 1)]).is_empty());
    for id in ["BG32_822", "BG32_822_G"] {
        assert_eq!(support(id, &["START_OF_COMBAT", "TRIGGER_VISUAL"]), bg_sim_core::support::Support::Implemented, "{id}");
    }
    // Without the tag: the printed +2/+2 (+4/+4 golden).
    let s = scenario(&[m("BG32_822_G", 16, 12)], &[m("BG_TEST_PLAIN", 1, 1)]);
    assert_eq!(
        s.friendly.minions[0].start_of_combat_rule,
        Some(StartOfCombatRule::BuffTribe { tribe: Tribe::Dragon, attack: 4, health: 4, other_only: false })
    );
}

fn plain(attack: i32, health: i32) -> bg_sim_core::Minion {
    bg_sim_core::Minion { attack, health, tier: 1, ..bg_sim_core::Minion::default() }
}

/// The friendly board right after the first friendly attack of one trial.
fn after_first_friendly_attack(s: &bg_sim_core::Scenario, trial: u32) -> bg_sim_core::ReplayStep {
    let steps = bg_sim_core::replay_combat_steps(s, 1, trial, StartMode::PreCombat, &[], &[]).unwrap();
    steps.iter().find(|step| step.active_attacker.map(|(side, _)| side) == Some(0)).expect("a friendly attack").clone()
}

#[test]
fn greenskeeper_triggers_the_right_most_battlecry_and_deathrattle() {
    // Saved log 20261206-201425_game13 round 7: Timewarped Greenskeeper's Rally triggered the
    // Deathrattle of the right-most Deathrattle minion (Sr. Tomb Diver) and nothing else.
    // 20261206-220026_game5 round 8: it triggered the right-most Battlecry (Iron Groundskeeper:
    // "Get 2 copies of Fortify", two cards added to hand); round 9: the right-most Deathrattle.
    use bg_sim_core::{BattlecryEffect, Deathrattle, FriendlyDeathrattle, Minion, RallyEffect, Scenario, Warband};
    let one = std::num::NonZeroU8::MIN;
    let greenskeeper = Minion { rally: Some(RallyEffect::TriggerRightmostBattlecryAndDeathrattle { repeats: one }), ..plain(5, 50) };
    let buff_dr = |attack: u16| Deathrattle {
        count: 0,
        friendly_effect: Some(FriendlyDeathrattle::BuffOtherMinions { attack, health: 0 }),
        ..Deathrattle::default()
    };
    let left_dr = Minion { deathrattle: Some(buff_dr(100)), ..plain(1, 50) };
    let battlecry = |attack: u16| Minion {
        has_battlecry: true,
        battlecry_effect: Some(BattlecryEffect::BuffOtherMinions { attack, health: 0 }),
        ..plain(1, 50)
    };
    let right_dr = Minion { deathrattle: Some(buff_dr(1)), ..plain(1, 50) };
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let friendly = Warband {
        tavern_tier: 6,
        hero_health: 30,
        minions: vec![greenskeeper, left_dr, battlecry(1000), battlecry(10), right_dr],
        effects,
        ..Warband::default()
    };
    // The side with more minions attacks first; a 0/100 wall survives the hit.
    let opponent = Warband { tavern_tier: 6, hero_health: 30, minions: vec![plain(0, 100)], effects, ..Warband::default() };
    let s = Scenario { friendly, opponent, damage_cap: None };
    let step = after_first_friendly_attack(&s, 0);
    let attack: Vec<_> = step.friendly.iter().map(|u| u.attack).collect();
    // Right-most Battlecry (+10 to the others), then right-most Deathrattle (+1 to the others).
    assert_eq!(attack, [16, 12, 12, 2, 11], "{}", step.label);
}

#[test]
fn battlecries_without_a_combat_rule_are_reported_next_to_greenskeeper() {
    // Saved log 20261206-222248_game6 round 7: a Rylak's Deathrattle triggered Magicfin
    // Apprentice's Battlecry ("This casts <spell>"), which cinder does not simulate.
    let ours = [m("BG34_Giant_041", 5, 9), m("BG37_322", 4, 5), m("BG33_890t", 1, 1)];
    assert_eq!(reported(&ours, &[m("BG_TEST_PLAIN", 1, 1)]), ["BG33_890t"]);
    // Without a Battlecry trigger on that side nothing is reported.
    assert!(reported(&[m("BG33_890t", 1, 1)], &[m("BG_TEST_PLAIN", 1, 1)]).is_empty());
    assert_eq!(support("BG34_Giant_041", &["BACON_RALLY"]), bg_sim_core::support::Support::Implemented);
}

#[test]
fn hand_start_of_combat_uses_the_gain_the_log_shows() {
    // Saved log 20261206-220026_game5, round 8: the opponent's hand was not in the log, and its
    // Costume Enthusiast's Start of Combat put BG34_142e (TAG_SCRIPT_DATA_NUM_1 = 4) on it before
    // the first attack (40 -> 44 Attack). cinder simulated an empty hand: +0.
    // 20261206-142413_game5: Choral Mrrrglr's BG26_354e carried +4/+5.
    let mut fight = combat(&[m("BG_TEST_PLAIN", 1, 1)], &[m("BG34_142", 40, 31), m("BG26_354", 10, 10)]);
    let ench = |id: u32, card: &str, a: &str, h: &str| {
        json!({"entity_id": id, "card_id": card, "zone": "PLAY", "tags": {"TAG_SCRIPT_DATA_NUM_1": a, "TAG_SCRIPT_DATA_NUM_2": h}})
    };
    fight.opposing[0].enchantments.push(serde_json::from_value(ench(90, "BG34_142e", "4", "0")).unwrap());
    fight.opposing[1].enchantments.push(serde_json::from_value(ench(91, "BG26_354e", "4", "5")).unwrap());
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards(), StartMode::PreCombat).unwrap();
    assert_eq!(s.opponent.minions[0].start_of_combat_rule, Some(StartOfCombatRule::BuffSelf { attack: 4, health: 0 }));
    assert_eq!(s.opponent.minions[1].start_of_combat_rule, Some(StartOfCombatRule::BuffSelf { attack: 4, health: 5 }));
    // Without the logged enchantment the hand rule stays.
    let s = scenario(&[m("BG_TEST_PLAIN", 1, 1)], &[m("BG34_142", 40, 31)]);
    assert!(matches!(s.opponent.minions[0].start_of_combat_rule, Some(StartOfCombatRule::GainHighestHandAttack { .. })));
}

fn all_steps(s: &bg_sim_core::Scenario, trial: u32) -> Vec<bg_sim_core::ReplayStep> {
    bg_sim_core::replay_combat_steps(s, 1, trial, StartMode::PreCombat, &[], &[]).unwrap()
}

#[test]
fn colossus_damages_the_targets_neighbors_by_its_logged_value() {
    // Saved log 20261206-145623_game6, round 10: Colossus had TAG_SCRIPT_DATA_NUM_2 = 18 (NUM_1 = 16
    // Gold spent that turn, +2 base) and its Rally dealt 18 to both neighbors of the target.
    let colossus = M { tags: json!({"TAG_SCRIPT_DATA_NUM_1": "16", "TAG_SCRIPT_DATA_NUM_2": "18"}), ..m("BG31_HERO_802pt", 6, 100) };
    let s = scenario(&[colossus, m("BG_TEST_PLAIN", 0, 1)], &[m("BG_TEST_PLAIN", 0, 30), m("BG_TEST_PLAIN", 0, 30), m("BG_TEST_PLAIN", 0, 30)]);
    assert!(matches!(s.friendly.minions[0].rally, Some(bg_sim_core::RallyEffect::DamageTargetNeighbors { damage: 18 })));
    for trial in 0..10 {
        let step = after_first_friendly_attack(&s, trial);
        let target = step.active_defender.unwrap().1;
        let hp: Vec<_> = step.opponent.iter().map(|u| u.health).collect();
        for (i, h) in hp.iter().enumerate() {
            let expected = if i == target { 24 } else if i + 1 == target || i == target + 1 { 12 } else { 30 };
            assert_eq!(*h, expected, "trial {trial}, target {target}: {hp:?}");
        }
    }
    assert!(reported(&[m("BG31_HERO_802pt", 6, 12)], &[m("BG_TEST_PLAIN", 1, 1)]).is_empty());
}

#[test]
fn void_ray_gives_the_attacker_and_itself_attack() {
    // Saved log 20261206-145623_game6, round 11: when Colossus attacked, Void Ray put
    // BG31_HERO_802pt5e (+5 Attack) on Colossus and on itself (7 -> 12) before the hit.
    let s = scenario(&[m("BG_TEST_PLAIN", 3, 30), m("BG31_HERO_802pt5", 7, 1)], &[m("BG_TEST_PLAIN", 0, 100)]);
    let step = after_first_friendly_attack(&s, 0);
    let attack: Vec<_> = step.friendly.iter().map(|u| u.attack).collect();
    assert_eq!(attack, [8, 12], "{}", step.label);
    assert!(reported(&[m("BG31_HERO_802pt5", 7, 1)], &[m("BG_TEST_PLAIN", 1, 1)]).is_empty());
}

#[test]
fn carrier_summons_an_interceptor_after_four_deaths() {
    // Card text only: no Interceptor was summoned in the saved logs (20261206-134215_game3 round 7
    // counted 3 of 4). The logged TAG_SCRIPT_DATA_NUM_2 (7) is the Interceptor's size.
    let carrier = M { tags: json!({"TAG_SCRIPT_DATA_NUM_2": "7"}), ..m("BG31_HERO_802pt1", 0, 50) };
    let ones = [m("BG_TEST_PLAIN", 1, 1), m("BG_TEST_PLAIN", 1, 1), m("BG_TEST_PLAIN", 1, 1), m("BG_TEST_PLAIN", 1, 1)];
    let [a, b, c, d] = ones;
    let s = scenario(&[a, b, c, d, carrier], &[m("BG_TEST_PLAIN", 1, 1000)]);
    assert!(matches!(
        s.friendly.minions[4].avenge.map(|a| a.effect),
        Some(bg_sim_core::AvengeEffect::SummonInterceptor { attack: 7, health: 7, step: 7 })
    ));
    let summoned = all_steps(&s, 0)
        .iter()
        .any(|step| step.friendly.iter().any(|u| u.is_summon && (u.attack, u.health) == (7, 7)));
    assert!(summoned, "no 7/7 Interceptor");
}

#[test]
fn sergeant_deathrattle_grows_after_it_gains_attack() {
    // Saved log 20261206-213315_game4, round 9: Timewarped Sergeant started at
    // TAG_SCRIPT_DATA_NUM_1 = 3, gained Attack three times in the fight (each time NUM_1 +3: 6, 9,
    // 12) and its Deathrattle then put BG37_Giant_820e (+12 Health) on the others.
    use bg_sim_core::{Deathrattle, FriendlyDeathrattle, Minion, OnAllyStatGainEffect, Scenario, Tribe, Warband};
    let undead = |attack, health| Minion { tribes: vec![Tribe::Undead], ..plain(attack, health) };
    let plaguerunner = Minion {
        deathrattle: Some(Deathrattle {
            count: 0,
            friendly_effect: Some(FriendlyDeathrattle::ImproveUndeadAttack { attack: 2 }),
            ..Deathrattle::default()
        }),
        ..undead(1, 1)
    };
    let sergeant = Minion {
        deathrattle: Some(Deathrattle {
            count: 0,
            friendly_effect: Some(FriendlyDeathrattle::BuffOtherMinions { attack: 0, health: 3 }),
            ..Deathrattle::default()
        }),
        on_ally_stat_gain: Some(OnAllyStatGainEffect::ImproveOwnDeathrattleOnAttackGain { health: 3 }),
        ..undead(8, 1)
    };
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let friendly = Warband { tavern_tier: 6, hero_health: 30, minions: vec![plaguerunner, sergeant, plain(0, 50)], effects, ..Warband::default() };
    let opponent = Warband { tavern_tier: 6, hero_health: 30, minions: vec![plain(1, 100)], effects, ..Warband::default() };
    let s = Scenario { friendly, opponent, damage_cap: None };
    for trial in 0..10 {
        let steps = all_steps(&s, trial);
        let after = steps.iter().find(|step| !step.friendly.iter().any(|u| u.origin_slot == Some(1))).expect("the Sergeant dies");
        let wall = after.friendly.iter().find(|u| u.origin_slot == Some(2)).map(|u| u.health);
        // +3 printed, +3 after the Undead Attack gain; the wall may have taken one hit of 1.
        assert!(matches!(wall, Some(55 | 56)), "trial {trial}: {wall:?}");
    }
    assert_eq!(support("BG37_Giant_820", &["DEATHRATTLE", "TRIGGER_VISUAL"]), bg_sim_core::support::Support::Implemented);
}

#[test]
fn hag_gives_the_undead_to_the_right_a_full_reborn() {
    // Saved log 20261206-204011_game14, round 13: Timewarped Hag (position 4) gave the Undead at
    // position 5 Reborn and BG29_120e at Start of Combat. Card text: it comes back with full Health
    // and enchantments.
    use bg_sim_core::{Keyword, Minion, Scenario, StartOfCombatRule, Tribe, Warband};
    let undead = |attack, health| Minion { tribes: vec![Tribe::Undead], base_attack: Some(5), base_health: Some(3), reborn_attack: Some(5), ..plain(attack, health) };
    let hag = Minion { start_of_combat_rule: Some(StartOfCombatRule::GrantFullReborn { both_neighbors: false }), ..undead(0, 50) };
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    // Left: an Undead that must not be touched (normal Hag: right only).
    let friendly = Warband { tavern_tier: 6, hero_health: 30, minions: vec![undead(1, 1), hag, undead(40, 30)], effects, ..Warband::default() };
    let opponent = Warband { tavern_tier: 6, hero_health: 30, minions: vec![plain(30, 1000)], effects, ..Warband::default() };
    let s = Scenario { friendly, opponent, damage_cap: None };
    let step = before_first_attack(&s, 0);
    assert!(step.friendly[2].keywords.contains(&Keyword::Reborn), "{}", step.label);
    assert!(!step.friendly[0].keywords.contains(&Keyword::Reborn), "{}", step.label);
    for trial in 0..10 {
        let steps = all_steps(&s, trial);
        // After its first death the right-hand Undead is back as a 40/30, not as a 5/1.
        let back = steps.iter().any(|st| st.friendly.iter().any(|u| u.origin_slot == Some(2) && !u.keywords.contains(&Keyword::Reborn) && (u.attack, u.health) == (40, 30)));
        assert!(back, "trial {trial}");
    }
    assert_eq!(support("BG34_Giant_342", &["START_OF_COMBAT", "TRIGGER_VISUAL"]), bg_sim_core::support::Support::Implemented);
}

#[test]
fn warghoul_triggers_an_adjacent_deathrattle() {
    // Saved log 20261206-204011_game14, round 13: Timewarped Warghoul died at position 1 and its
    // Deathrattle triggered the Deathrattle of its only neighbor, golden Handless Forsaken.
    use bg_sim_core::{Deathrattle, FriendlyDeathrattle, Minion, Scenario, Warband};
    let buff = |attack: u16| Deathrattle { count: 0, friendly_effect: Some(FriendlyDeathrattle::BuffOtherMinions { attack, health: 0 }), ..Deathrattle::default() };
    let warghoul = Minion {
        deathrattle: Some(Deathrattle { count: 0, friendly_effect: Some(FriendlyDeathrattle::TriggerAdjacentDeathrattle { both_neighbors: false }), ..Deathrattle::default() }),
        ..plain(1, 1)
    };
    let neighbor = Minion { deathrattle: Some(buff(10)), ..plain(0, 50) };
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let friendly = Warband { tavern_tier: 6, hero_health: 30, minions: vec![warghoul, neighbor, plain(0, 50)], effects, ..Warband::default() };
    let opponent = Warband { tavern_tier: 6, hero_health: 30, minions: vec![plain(1, 1000)], effects, ..Warband::default() };
    let s = Scenario { friendly, opponent, damage_cap: None };
    let steps = all_steps(&s, 0);
    let after = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(0))).expect("the Warghoul dies");
    let attack: Vec<_> = after.friendly.iter().map(|u| u.attack).collect();
    // The neighbor's Deathrattle ran once while it lived: +10 to the others (not to itself).
    assert_eq!(attack, [0, 10], "{}", after.label);
    assert_eq!(support("BG34_Giant_331", &["DEATHRATTLE", "TAUNT"]), bg_sim_core::support::Support::Implemented);
}

#[test]
fn recruit_only_triggers_are_classified_as_no_combat_effect() {
    // Timewarped Shivarra: minions are consumed only in the Tavern; in saved log
    // 20261205-222301_game2 round 10 it stayed 4/2 through the whole fight. Egg of the Endtimes
    // counts turns in hand.
    use bg_sim_core::support::Support;
    for id in ["BG34_Giant_311", "BG34_Giant_311_G"] {
        assert_eq!(support(id, &["TRIGGER_VISUAL"]), Support::NoCombatEffect, "{id}");
    }
    for id in ["BG34_639", "BG34_639_G"] {
        assert_eq!(support(id, &["TRIGGER_VISUAL"]), Support::NoCombatEffect, "{id}");
    }
    // Unholy Ritual, the spell: decided 2026-12-07, its combat effect is the enchantment.
    assert_eq!(bg_sim_core::support::status("BG37_900", "BATTLEGROUND_SPELL", &[]).0, Support::NoCombatEffect);
    assert_eq!(bg_sim_core::support::status("BG37_900e", "ENCHANTMENT", &[]).0, Support::Implemented);
}

/// A fight whose start snapshot puts these enchantments on the friendly minion at `index`.
fn combat_with_enchantments(ours: &[M], theirs: &[M], index: usize, enchantments: &[&str]) -> bg_state_engine::Combat {
    let mut fight = combat(ours, theirs);
    let start = std::sync::Arc::make_mut(fight.start.as_mut().unwrap());
    let snapshot = std::sync::Arc::make_mut(start.snapshot.as_mut().unwrap());
    for (i, card) in enchantments.iter().enumerate() {
        let e = json!({"entity_id": 900 + i, "card_id": card, "zone": "PLAY", "tags": {"ATTACHED": (10 + index).to_string()}});
        snapshot.friendly.minions[index].enchantments.push(serde_json::from_value(e).unwrap());
    }
    fight
}

#[test]
fn nightmare_inside_summons_a_timewarped_nightmare() {
    // Saved log 20261206-204011_game14, round 10: Timewarped Nightmare's Deathrattle put
    // BG26_055e ("Deathrattle: Summon a Recurring Nightmare") on another Undead, and that
    // Deathrattle summoned a Timewarped Nightmare (BG37_Giant_822, 8/5).
    let fight = combat_with_enchantments(&[m("BG_TEST_PLAIN", 1, 1), m("BG_TEST_PLAIN", 0, 50)], &[m("BG_TEST_PLAIN", 1, 100)], 0, &["BG26_055e"]);
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards(), StartMode::PreCombat).unwrap();
    let effects: Vec<_> = s.friendly.minions[0].extra_deathrattles.iter().map(|d| d.friendly_effect).collect();
    assert_eq!(effects, [Some(bg_sim_core::FriendlyDeathrattle::SummonNightmare { golden: false })]);
    let summoned = all_steps(&s, 0).iter().any(|st| st.friendly.iter().any(|u| u.is_summon && (u.attack, u.health) == (8, 5)));
    assert!(summoned, "no 8/5 Nightmare");
    let enchantment = bg_sim_core::support::status("BG26_055e", "ENCHANTMENT", &[]).0;
    assert_eq!(enchantment, bg_sim_core::support::Support::Implemented);
}

/// One-sided fight: our minions against a single enemy minion, Season 15 rules.
fn duel(ours: Vec<bg_sim_core::Minion>, theirs: Vec<bg_sim_core::Minion>) -> bg_sim_core::Scenario {
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let side = |minions| bg_sim_core::Warband { tavern_tier: 6, hero_health: 30, minions, effects, ..bg_sim_core::Warband::default() };
    bg_sim_core::Scenario { friendly: side(ours), opponent: side(theirs), damage_cap: None }
}

#[test]
fn undead_and_deathrattle_listeners_by_card_text() {
    // Card text only: none of these was on a board in the saved logs.
    use bg_sim_core::support::Support;
    use bg_sim_core::{Deathrattle, FriendlyDeathrattle, Keyword, Minion, OnFriendlyDeathEffect, OnRebornEffect, Tribe};
    for (id, mechanics) in [
        ("BG25_005", &["TRIGGER_VISUAL"][..]),
        ("BG25_005_G", &["TRIGGER_VISUAL"][..]),
        ("BG34_Giant_609", &["TRIGGER_VISUAL"][..]),
        ("BG34_Giant_609_G", &["TRIGGER_VISUAL"][..]),
        ("BG34_Giant_202", &["TRIGGER_VISUAL"][..]),
        ("BG34_Giant_202_G", &["TRIGGER_VISUAL"][..]),
        ("BG26_RLK_824", &["TRIGGER_VISUAL"][..]),
        ("BG26_tt_004", &["TRIGGER_VISUAL"][..]),
        ("BG26_GIL_513", &["DEATHRATTLE"][..]),
        ("BG_RLK_957", &["DEATHRATTLE"][..]),
        ("BG28_304", &["DEATHRATTLE", "REBORN"][..]),
        ("BG28_304_G", &["DEATHRATTLE", "REBORN"][..]),
    ] {
        assert_eq!(support(id, mechanics), Support::Implemented, "{id}");
    }
    let undead = |attack, health| Minion { tribes: vec![Tribe::Undead], ..plain(attack, health) };
    // Jelly Belly: +2/+3 after a friendly Reborn.
    let reborn = Minion { keywords: vec![Keyword::Reborn], reborn_attack: Some(1), ..undead(1, 1) };
    let jelly = Minion { on_reborn: Some(OnRebornEffect::BuffSelf { attack: 2, health: 3 }), ..plain(0, 50) };
    let s = duel(vec![reborn, jelly], vec![plain(1, 100)]);
    let steps = all_steps(&s, 0);
    let grew = steps.iter().any(|st| st.friendly.iter().any(|u| u.origin_slot == Some(1) && u.attack == 2 && u.health >= 52));
    assert!(grew, "Jelly Belly never gained +2/+3");
    // Ghoul-acabra: every triggered Deathrattle gives the warband +3/+2.
    let dr = Minion {
        deathrattle: Some(Deathrattle { count: 0, friendly_effect: Some(FriendlyDeathrattle::BuffWarband { attack: 0, health: 0 }), ..Deathrattle::default() }),
        ..plain(1, 1)
    };
    let acabra = Minion { on_friendly_death: Some(OnFriendlyDeathEffect::BuffWarbandOnDeathrattle { attack: 3, health: 2 }), ..plain(0, 50) };
    let s = duel(vec![dr, acabra], vec![plain(1, 100)]);
    let after = all_steps(&s, 0).into_iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(0))).unwrap();
    assert_eq!(after.friendly[0].attack, 3, "{}", after.label);
    // Flesheating Ghoul: an enemy death counts too.
    let ghoul = Minion { on_friendly_death: Some(OnFriendlyDeathEffect::AnyDeathGainAttack { attack: 1 }), ..plain(0, 50) };
    let s = duel(vec![plain(5, 50), ghoul], vec![plain(0, 1)]);
    let last = all_steps(&s, 0).pop().unwrap();
    assert_eq!(last.friendly[1].attack, 1, "{}", last.label);
}

#[test]
fn kangors_apprentice_summons_plain_copies_of_the_first_dead_mechs() {
    // Card text only: Kangor's Apprentice is in the saved logs, but its Deathrattle never triggered.
    use bg_sim_core::{Deathrattle, FriendlyDeathrattle, Minion, Tribe};
    let mech = |attack, health, base| Minion {
        tribes: vec![Tribe::Mech],
        base_attack: Some(base),
        base_health: Some(base),
        reborn_attack: Some(base),
        ..plain(attack, health)
    };
    let kangor = Minion {
        deathrattle: Some(Deathrattle {
            count: 0,
            friendly_effect: Some(FriendlyDeathrattle::SummonDeadMechs { count: std::num::NonZeroU8::new(2).unwrap() }),
            ..Deathrattle::default()
        }),
        ..plain(1, 1)
    };
    // Mechs (buffed to 9/1 and 8/1, printed 2/2 and 3/3) attack first and die; then Kangor dies.
    let s = duel(vec![mech(9, 1, 2), mech(8, 1, 3), kangor], vec![plain(1, 1000)]);
    // The enemy hits a random minion in between, so Kangor sometimes dies before the second Mech.
    let mut both = false;
    for trial in 0..20 {
        let steps = all_steps(&s, trial);
        let after = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(2))).expect("Kangor dies");
        let summoned: Vec<_> = after.friendly.iter().filter(|u| u.is_summon).map(|u| (u.attack, u.health)).collect();
        assert!([(2, 2), (3, 3)].starts_with(&summoned), "trial {trial}: {}", after.label);
        both |= summoned.len() == 2;
    }
    assert!(both, "never both Mechs");
    assert_eq!(support("BGS_012", &["DEATHRATTLE"]), bg_sim_core::support::Support::Implemented);
    assert_eq!(support("TB_BaconUps_087", &["DEATHRATTLE"]), bg_sim_core::support::Support::Implemented);
}

#[test]
fn hand_minions_scourfin_murgl_and_dramaloc_by_card_text() {
    // Card text only: none of the three triggered in the saved logs.
    use bg_sim_core::support::Support;
    use bg_sim_core::{Avenge, AvengeEffect, Deathrattle, FriendlyDeathrattle, Minion, RallyEffect, Tribe};
    let one = std::num::NonZeroU8::MIN;
    for (id, mechanics) in [
        ("BG34_Giant_017", &["DEATHRATTLE", "TAUNT"][..]),
        ("BG34_Giant_017_G", &["DEATHRATTLE", "TAUNT"][..]),
        ("BG29_991", &["AVENGE"][..]),
        ("BG29_991_G", &["AVENGE"][..]),
        ("BG34_143", &["BACON_RALLY"][..]),
        ("BG34_143_G", &["BACON_RALLY"][..]),
    ] {
        assert_eq!(support(id, mechanics), Support::Implemented, "{id}");
    }
    // Scourfin: the only hand minion (2/2) comes in as 9/9.
    let scourfin = Minion {
        deathrattle: Some(Deathrattle { count: 0, friendly_effect: Some(FriendlyDeathrattle::SummonRandomFromHandBuffed { attack: 7, health: 7 }), ..Deathrattle::default() }),
        ..plain(1, 1)
    };
    let mut s = duel(vec![scourfin], vec![plain(1, 1000)]);
    s.friendly.hand = vec![plain(2, 2)];
    let summoned = all_steps(&s, 0).iter().any(|st| st.friendly.iter().any(|u| u.is_summon && (u.attack, u.health) == (9, 9)));
    assert!(summoned, "no 9/9 from hand");
    // Murgl Mk II: after 4 friendly deaths, board +1/+1.
    let murgl = Minion { avenge: Some(Avenge { deaths: std::num::NonZeroU8::new(4).unwrap(), effect: AvengeEffect::BuffBoardAndHand { attack: 1, health: 1 } }), ..plain(0, 100) };
    let s = duel(vec![plain(1, 1), plain(1, 1), plain(1, 1), plain(1, 1), murgl], vec![plain(1, 1000)]);
    let grew = all_steps(&s, 0).iter().any(|st| st.friendly.iter().any(|u| u.origin_slot == Some(4) && u.attack == 1));
    assert!(grew, "Murgl never got +1/+1");
    // Dramaloc: up to two other Murlocs get the stats of the best hand minion (5/6); since
    // ruling 9 (2026-12-07) Dramaloc itself is never one of them.
    let murloc = |a, h| Minion { tribes: vec![Tribe::Murloc], ..plain(a, h) };
    let dramaloc = Minion { rally: Some(RallyEffect::GiveMurlocsHighestHandStats { repeats: one }), ..murloc(1, 50) };
    let mut s = duel(vec![dramaloc, murloc(0, 50)], vec![plain(0, 100)]);
    s.friendly.hand = vec![plain(5, 6), plain(1, 9)];
    let step = after_first_friendly_attack(&s, 0);
    let stats: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
    assert_eq!(stats, [(1, 50), (5, 56)], "{}", step.label);
}

#[test]
fn zerg_tokens_elder_mrrrglr_and_phalanx_by_card_text() {
    // Card text only: none of these was on a board in the saved logs.
    use bg_sim_core::support::Support;
    use bg_sim_core::{Minion, StartOfCombatRule, Tribe};
    for (id, mechanics) in [
        ("BG31_HERO_811t4", &["BACON_RALLY", "TRIGGER_VISUAL", "WINDFURY"][..]),
        ("BG31_HERO_811t7", &["AVENGE", "STEALTH", "TRIGGER_VISUAL"][..]),
        ("BG31_HERO_811t2", &["START_OF_COMBAT", "TRIGGER_VISUAL"][..]),
        ("BG31_HERO_811t5", &["DEATHRATTLE", "TRIGGER_VISUAL"][..]),
        ("BG31_HERO_811t6", &["TRIGGER_VISUAL"][..]),
        ("BG31_HERO_811t10", &["START_OF_COMBAT", "TRIGGER_VISUAL"][..]),
        ("BG33_300", &["START_OF_COMBAT", "TRIGGER_VISUAL"][..]),
        ("BG34_Giant_321", &["START_OF_COMBAT", "TRIGGER_VISUAL"][..]),
        ("BG37_Giant_894", &["DEATHRATTLE", "TRIGGER_VISUAL"][..]),
    ] {
        for id in [id.to_string(), format!("{id}_G")] {
            assert_eq!(support(&id, mechanics), Support::Implemented, "{id}");
        }
    }
    let one = std::num::NonZeroU8::MIN;
    // All-Seeing Elder between a 7/1 (left-most) and a 1/9 (right-most): 1/1 + 7/9.
    let elder = Minion { start_of_combat_rule: Some(StartOfCombatRule::GainLeftmostAttackRightmostHealth { multiplier: one }), ..plain(1, 1) };
    let step = before_first_attack(&duel(vec![plain(7, 1), elder, plain(1, 9)], vec![plain(0, 100)]), 0);
    assert_eq!((step.friendly[1].attack, step.friendly[1].health), (8, 10), "{}", step.label);
    // Timewarped Mrrrglr: adjacent Murlocs get the hand's total stats (2/3 + 4/5).
    let murloc = |a, h| Minion { tribes: vec![Tribe::Murloc], ..plain(a, h) };
    let mrrrglr = Minion { start_of_combat_rule: Some(StartOfCombatRule::GiveAdjacentMurlocsHandStats { multiplier: one }), ..murloc(8, 8) };
    let mut s = duel(vec![murloc(1, 1), mrrrglr, plain(1, 1)], vec![plain(0, 100)]);
    s.friendly.hand = vec![plain(2, 3), plain(4, 5)];
    let step = before_first_attack(&s, 0);
    let stats: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
    assert_eq!(stats, [(7, 9), (8, 8), (1, 1)], "{}", step.label);
    // Zergling: one copy at Start of Combat.
    let zergling = Minion { start_of_combat_rule: Some(StartOfCombatRule::SummonCopies { count: one }), ..plain(2, 2) };
    let step = before_first_attack(&duel(vec![zergling], vec![plain(0, 100)]), 0);
    assert_eq!(step.friendly.len(), 2, "{}", step.label);
}

#[test]
fn ride_or_die_aura_leaves_with_it_and_comes_back_with_its_reborn() {
    // Card text only: "Reborn. Your other Undead have +1 Attack." The logged start stats already
    // include the aura; the simulation must take it away when Ride-or-Die dies and give it again
    // when its Reborn copy arrives.
    use bg_sim_core::{Keyword, Minion, OnSummonEffect, Tribe};
    for id in ["BG33_115", "BG33_115_G"] {
        assert_eq!(support(id, &["AURA", "REBORN"]), bg_sim_core::support::Support::Implemented, "{id}");
    }
    let undead = |a, h| Minion { tribes: vec![Tribe::Undead], ..plain(a, h) };
    let ride = Minion {
        keywords: vec![Keyword::Reborn],
        reborn_attack: Some(3),
        on_summon: Some(OnSummonEffect::UndeadAttackAura { attack: 1 }),
        ..undead(3, 1)
    };
    // The other Undead shows 1 Attack at the start: 0 printed + 1 from the aura.
    let s = duel(vec![ride, undead(1, 50)], vec![plain(1, 1000)]);
    let steps = all_steps(&s, 0);
    let other = |st: &bg_sim_core::ReplayStep| st.friendly.iter().find(|u| u.origin_slot == Some(1)).map(|u| u.attack);
    // Right after the first Ride-or-Die death its Reborn copy is back: aura off, then on again.
    let back = |st: &bg_sim_core::ReplayStep| st.friendly.iter().any(|u| u.attack == 3 && !u.keywords.contains(&Keyword::Reborn));
    let first_death = steps.iter().position(back).unwrap_or_else(|| panic!("reborn: {:#?}", steps.iter().map(|s| &s.label).collect::<Vec<_>>()));
    assert_eq!(other(&steps[first_death]), Some(1), "{}", steps[first_death].label);
    // Once it is gone for good, the aura is gone too.
    let gone = steps[first_death..].iter().find(|st| !back(st)).expect("gone");
    assert_eq!(other(gone), Some(0), "{}", gone.label);
}

#[test]
fn recruit_only_deathrattles_still_trigger_and_cunning_copies_them() {
    // Saved logs 20261206-213315_game4 round 10 and 20261206-220026_game5 rounds 9 and 11: Cunning
    // Chameleon carried copied Deathrattles of Trapped Clapper ("Add a Fodder to your next 3
    // Refreshes") and Gormling Gourmet ("Get a Seafood Stew"). cinder had no rule for them and
    // reported the copies as unmodeled; a Deathrattle that only matters in the Recruit phase still
    // triggers in combat (Titus, "after you trigger a Deathrattle", cards added to hand).
    use bg_sim_core::FriendlyDeathrattle;
    let cunning = |id: u32, dbf: &str| {
        json!({"entity_id": id, "card_id": "BG37_321e", "zone": "PLAY", "tags": {"ATTACHED": "10", "TAG_SCRIPT_DATA_NUM_2": dbf}})
    };
    let mut fight = combat(&[m("BG_TEST_PLAIN", 9, 3)], &[m("BG_TEST_PLAIN", 1, 1)]);
    let start = std::sync::Arc::make_mut(fight.start.as_mut().unwrap());
    let snapshot = std::sync::Arc::make_mut(start.snapshot.as_mut().unwrap());
    for (i, dbf) in ["900020", "900021"].iter().enumerate() {
        snapshot.friendly.minions[0].enchantments.push(serde_json::from_value(cunning(900 + i as u32, dbf)).unwrap());
    }
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards(), StartMode::PreCombat).unwrap();
    let effects: Vec<_> = s.friendly.minions[0].extra_deathrattles.iter().map(|d| d.friendly_effect).collect();
    assert_eq!(
        effects,
        [Some(FriendlyDeathrattle::NoOp), Some(FriendlyDeathrattle::GainHandCards { count: std::num::NonZeroU8::MIN })]
    );
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&fight, &cards(), settings).unwrap();
    assert!(estimate.unsupported_effects.is_empty(), "{:?}", estimate.unsupported_effects);
    // The enchantment itself is modeled (in the observed layer), so the per-card table says so.
    assert_eq!(bg_sim_core::support::status("BG37_321e", "ENCHANTMENT", &[]).0, bg_sim_core::support::Support::Implemented);
}

#[test]
fn game_counter_effects_use_the_minions_own_logged_value() {
    // The "this game" counters these grow with are not always in the log, but the minion's own
    // TAG_SCRIPT_DATA_NUM_1 holds the current value:
    // - 20261206-132507_game2: U'cha 28/28, its Deathrattle summoned a 28/28 Monkey;
    // - 20261206-201425_game13: Timewarped Converter 68, each Deathrattle gave the Deity +68/+68;
    // - 20261206-124359_game1: Tainted Tormentor 45, BG37_049e gave the Aberration +45.
    use bg_sim_core::{FriendlyDeathrattle, OnSummonEffect};
    let tagged = |card: &'static str, v: &str| M { tags: json!({"TAG_SCRIPT_DATA_NUM_1": v, "TAG_SCRIPT_DATA_NUM_2": v}), keywords: &["DEATHRATTLE"], ..m(card, 5, 5) };
    let s = scenario(&[tagged("BG37_330", "28"), tagged("BG37_Giant_528", "68"), tagged("BG37_049", "45")], &[m("BG_TEST_PLAIN", 1, 1)]);
    let dr = |i: usize| s.friendly.minions[i].deathrattle.as_ref().and_then(|d| d.friendly_effect);
    assert!(matches!(dr(0), Some(FriendlyDeathrattle::SummonBeastByTavernSpells { base: 28, per_spell: 0, .. })), "{:?}", dr(0));
    assert_eq!(dr(1), Some(FriendlyDeathrattle::BuffDeityByDiscards { base: 68, per_discard: 0 }));
    assert_eq!(s.friendly.minions[2].on_summon, Some(OnSummonEffect::BuffSummonedAberrationByDiscards { base: 45, per_discard: 0 }));
    // With the value logged, a missing counter is no longer reported.
    let fight = combat(&[tagged("BG37_330", "28"), tagged("BG37_Giant_528", "68"), tagged("BG37_049", "45")], &[m("BG_TEST_PLAIN", 1, 1)]);
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&fight, &cards(), settings).unwrap();
    let ids: Vec<_> = estimate.unsupported_effects.iter().filter_map(|e| e.card_id.clone()).collect();
    assert!(!ids.iter().any(|id| id.starts_with("BG37_330") || id.starts_with("BG37_Giant_528") || id.starts_with("BG37_049")), "{ids:?}");
}

// ---- Rulings the user confirmed on 2026-12-07 (coverage/rulings.md) ----

#[test]
fn ruling_1_mummifier_only_gives_reborn_to_undead_without_it() {
    use bg_sim_core::{Deathrattle, FriendlyDeathrattle, Keyword, Minion, Tribe};
    let undead = |a, h| Minion { tribes: vec![Tribe::Undead], reborn_attack: Some(a), ..plain(a, h) };
    let mummifier = Minion {
        deathrattle: Some(Deathrattle {
            count: 0,
            friendly_effect: Some(FriendlyDeathrattle::GrantKeyword { tribe: Tribe::Undead, keyword: Keyword::Reborn, count: std::num::NonZeroU8::MIN }),
            ..Deathrattle::default()
        }),
        ..undead(1, 1)
    };
    let has_reborn = Minion { keywords: vec![Keyword::Reborn], ..undead(0, 50) };
    for trial in 0..30 {
        let s = duel(vec![mummifier.clone(), has_reborn.clone(), undead(0, 50)], vec![plain(1, 1000)]);
        let steps = all_steps(&s, trial);
        let after = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(0))).expect("dies");
        let without = after.friendly.iter().find(|u| u.origin_slot == Some(2)).unwrap();
        assert!(without.keywords.contains(&Keyword::Reborn), "trial {trial}: {}", after.label);
    }
}

#[test]
fn ruling_2_a_summon_that_does_not_fit_triggers_only_no_room_effects() {
    // A full board: the Deathrattle summons two 1/1s into the one free slot. Only the first one
    // is summoned, so "after you summon" fires once.
    use bg_sim_core::{Deathrattle, Minion, OnSummonEffect};
    let summoner = Minion { deathrattle: Some(Deathrattle { count: 2, ..Deathrattle::default() }), ..plain(1, 1) };
    let listener = Minion { on_summon: Some(OnSummonEffect::BuffWarband { attack: 1, health: 0 }), ..plain(0, 50) };
    let mut ours = vec![summoner, listener];
    ours.extend((0..5).map(|_| plain(0, 50)));
    let s = duel(ours, vec![plain(1, 1000)]);
    let steps = all_steps(&s, 0);
    let after = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(0))).expect("dies");
    assert_eq!(after.friendly.len(), 7, "{}", after.label);
    let listener = after.friendly.iter().find(|u| u.origin_slot == Some(1)).unwrap();
    assert_eq!(listener.attack, 1, "{}", after.label);
}

#[test]
fn ruling_3_a_hand_card_summoned_in_combat_is_locked_for_the_rest_of_it() {
    // Sneed's New Shredder with Titus: the second trigger summons the second-highest-Health hand
    // minion, not the same card again; with one card in hand the second trigger does nothing.
    use bg_sim_core::{Deathrattle, FriendlyDeathrattle, Minion};
    let shredder = Minion {
        deathrattle: Some(Deathrattle {
            count: 0,
            friendly_effect: Some(FriendlyDeathrattle::SummonHighestHealthFromHand { count: std::num::NonZeroU8::MIN, give_divine_shield: true, murloc_only: false }),
            ..Deathrattle::default()
        }),
        ..plain(1, 1)
    };
    let titus = Minion { deathrattle_extra_triggers: 1, ..plain(0, 50) };
    let summoned = |hand: Vec<Minion>| {
        let mut s = duel(vec![shredder.clone(), titus.clone()], vec![plain(1, 1000)]);
        s.friendly.hand = hand;
        let steps = all_steps(&s, 0);
        let after = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(0))).expect("dies").clone();
        let mut got: Vec<_> = after.friendly.iter().filter(|u| u.is_summon).map(|u| (u.attack, u.health)).collect();
        got.sort();
        got
    };
    assert_eq!(summoned(vec![plain(2, 5), plain(3, 3)]), [(2, 5), (3, 3)]);
    assert_eq!(summoned(vec![plain(2, 5)]), [(2, 5)]);
}
