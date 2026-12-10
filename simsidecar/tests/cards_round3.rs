//! Regression tests for round 3 of the coverage work (vendor/cinder-hs/PATCHES.md, #28 onwards;
//! coverage/rulings.md, rulings 4 onwards). Expected values come from a saved fight where one
//! exists (named by log file and round, never by player); otherwise from the card text, the
//! user's rulings or the rule reference noted next to the test.

use bg_sim_core::{
    Avenge, AvengeEffect, Deathrattle, FriendlyDeathrattle, Keyword, Minion, RallyEffect, ReplayStep, Scenario, StartMode,
    StartOfCombatRule, Tribe, Warband,
};
use std::num::NonZeroU8;

fn plain(attack: i32, health: i32) -> Minion {
    Minion { attack, health, tier: 1, ..Minion::default() }
}

fn tribe(t: Tribe, attack: i32, health: i32) -> Minion {
    Minion { tribes: vec![t], ..plain(attack, health) }
}

fn dr(effect: FriendlyDeathrattle) -> Option<Deathrattle> {
    Some(Deathrattle { count: 0, friendly_effect: Some(effect), ..Deathrattle::default() })
}

/// One-sided fight with Season 15 rules, tavern tier 6, no damage cap.
fn duel(ours: Vec<Minion>, theirs: Vec<Minion>) -> Scenario {
    let effects = bg_sim_core::CombatEffects { season_15: true, ..Default::default() };
    let side = |minions| Warband { tavern_tier: 6, hero_health: 30, minions, effects, ..Warband::default() };
    Scenario { friendly: side(ours), opponent: side(theirs), damage_cap: None }
}

fn all_steps(s: &Scenario, trial: u32) -> Vec<ReplayStep> {
    bg_sim_core::replay_combat_steps(s, 1, trial, StartMode::PreCombat, &[], &[]).unwrap()
}

fn before_first_attack(s: &Scenario, trial: u32) -> ReplayStep {
    let steps = all_steps(s, trial);
    let i = steps.iter().position(|step| step.active_attacker.is_some()).expect("an attack");
    steps[i.saturating_sub(1)].clone()
}

/// The first step after the friendly minion that started at `slot` is gone.
fn after_death(steps: &[ReplayStep], slot: usize) -> ReplayStep {
    steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(slot))).expect("it dies").clone()
}

// ---- Rulings the user confirmed on 2026-12-07 (coverage/rulings.md, 4 onwards) ----

#[test]
fn ruling_4_one_adjacent_minion_is_random_and_skips_other_warghouls() {
    // Timewarped Warghoul: "trigger an adjacent minion's Deathrattle (Timewarped Warghoul
    // excepted)". Between two Deathrattle minions it picks one at random; another Warghoul next to
    // it is never the pick.
    let buff = |attack: u16| dr(FriendlyDeathrattle::BuffOtherMinions { attack, health: 0 });
    let warghoul = || Minion { deathrattle: dr(FriendlyDeathrattle::TriggerAdjacentDeathrattle { both_neighbors: false }), ..plain(0, 1) };
    let left = Minion { deathrattle: buff(1), ..plain(0, 50) };
    let right = Minion { deathrattle: buff(100), ..plain(0, 50) };
    let (mut saw_left, mut saw_right) = (false, false);
    for trial in 0..40 {
        // The enemy (1 Attack) kills the 0/1 Warghoul with its first hit only when it picks it.
        let s = duel(vec![left.clone(), warghoul(), right.clone()], vec![plain(1, 1000)]);
        let steps = all_steps(&s, trial);
        let Some(after) = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(1))) else { continue };
        let attack = |slot| after.friendly.iter().find(|u| u.origin_slot == Some(slot)).map_or(0, |u| u.attack);
        match (attack(0), attack(2)) {
            (0, 1) => saw_left = true,
            (100, 0) => saw_right = true,
            other => panic!("trial {trial}: both or neither triggered {other:?}: {}", after.label),
        }
    }
    assert!(saw_left && saw_right, "never one of the two sides");
    // Another Warghoul as the only Deathrattle neighbor: nothing happens.
    let other = Minion { deathrattle: dr(FriendlyDeathrattle::TriggerAdjacentDeathrattle { both_neighbors: false }), ..plain(0, 50) };
    let s = duel(vec![warghoul(), other, plain(0, 50)], vec![plain(1, 1000)]);
    for trial in 0..10 {
        let steps = all_steps(&s, trial);
        if let Some(after) = steps.iter().find(|st| !st.friendly.iter().any(|u| u.origin_slot == Some(0))) {
            assert!(after.friendly.iter().all(|u| u.attack == 0), "trial {trial}: {}", after.label);
        }
    }
}

#[test]
fn ruling_5_the_minion_to_the_right_means_the_next_one_only() {
    // Timewarped Hag: "your Undead to the right of this": the next minion is not Undead, so nobody
    // gets Reborn (no search further right).
    let hag = Minion { start_of_combat_rule: Some(StartOfCombatRule::GrantFullReborn { both_neighbors: false }), ..tribe(Tribe::Undead, 0, 50) };
    let s = duel(vec![hag, plain(1, 1), tribe(Tribe::Undead, 1, 1)], vec![plain(0, 100)]);
    let step = before_first_attack(&s, 0);
    assert!(step.friendly.iter().all(|u| !u.keywords.contains(&Keyword::Reborn)), "{}", step.label);
}

#[test]
fn ruling_6_plain_reborn_is_the_cards_attack_and_one_health() {
    // A buffed 40/30 Reborn minion (printed 5/3) comes back as 5/1.
    let reborn = Minion { keywords: vec![Keyword::Reborn], base_attack: Some(5), base_health: Some(3), reborn_attack: Some(5), ..plain(40, 30) };
    let s = duel(vec![reborn, plain(0, 100)], vec![plain(30, 1000)]);
    let back = all_steps(&s, 0)
        .iter()
        .any(|st| st.friendly.iter().any(|u| u.origin_slot.is_none() && !u.keywords.contains(&Keyword::Reborn) && (u.attack, u.health) == (5, 1)));
    assert!(back, "no 5/1 Reborn copy");
}

#[test]
fn ruling_7_original_copies_are_plain_even_of_golden_mechs() {
    // Kangor's Apprentice: a golden Mech (printed 4/4 golden, buffed to 9/1) died first; the
    // "original copy" is the plain 2/2 version, not golden.
    let plain_mech = Minion { golden: false, base_attack: Some(2), base_health: Some(2), reborn_attack: Some(2), ..tribe(Tribe::Mech, 2, 2) };
    let golden_mech = Minion {
        golden: true,
        base_attack: Some(4),
        base_health: Some(4),
        reborn_attack: Some(4),
        plain_version: Some(Box::new(plain_mech)),
        ..tribe(Tribe::Mech, 9, 1)
    };
    let kangor = Minion { deathrattle: dr(FriendlyDeathrattle::SummonDeadMechs { count: NonZeroU8::new(2).unwrap() }), ..plain(1, 1) };
    let s = duel(vec![golden_mech, kangor], vec![plain(1, 1000)]);
    let mut seen = false;
    for trial in 0..20 {
        let steps = all_steps(&s, trial);
        let after = after_death(&steps, 1);
        let summoned: Vec<_> = after.friendly.iter().filter(|u| u.is_summon).map(|u| (u.attack, u.health, u.golden)).collect();
        assert!(summoned.is_empty() || summoned == [(2, 2, false)], "trial {trial}: {}", after.label);
        seen |= !summoned.is_empty();
    }
    assert!(seen, "the golden Mech never died first");
}

#[test]
fn ruling_7_the_log_layer_gives_golden_mechs_their_plain_version() {
    let list = serde_json::json!([
        {"id": "BG_TEST_MECH", "dbfId": 910001, "name": "Test Mech", "type": "MINION", "set": "BATTLEGROUNDS", "techLevel": 2,
         "attack": 2, "health": 2, "races": ["MECHANICAL"], "mechanics": [], "isBattlegroundsPoolMinion": true,
         "battlegroundsPremiumDbfId": 910002},
        {"id": "BG_TEST_MECH_G", "dbfId": 910002, "name": "Test Mech", "type": "MINION", "set": "BATTLEGROUNDS", "techLevel": 2,
         "attack": 4, "health": 4, "races": ["MECHANICAL"], "mechanics": [], "battlegroundsNormalDbfId": 910001},
    ]);
    let cards = bg_card_db::import(list.to_string().as_bytes()).unwrap();
    let minion = serde_json::json!({"entity_id": 10, "card_id": "BG_TEST_MECH_G", "position": 1, "attack": 9, "health": 1, "keywords": [], "golden": true});
    let enemy = serde_json::json!({"entity_id": 40, "card_id": "BG_TEST_MECH", "position": 1, "attack": 1, "health": 1, "keywords": [], "golden": false});
    let ent = |id: u32, card: &str| serde_json::json!({"entity_id": id, "card_id": card, "zone": "PLAY", "tags": {"ZONE": "PLAY"}});
    let snapshot = serde_json::json!({"friendly": {"seat": 1, "minions": [ent(10, "BG_TEST_MECH_G")]}, "opposing": {"seat": 2, "minions": [ent(40, "BG_TEST_MECH")]}});
    let fighter = serde_json::json!({"tavern_tier": 6, "effective_health": 30});
    let setup = serde_json::json!({"hs_build": 258_741, "friendly": fighter, "opposing": fighter, "damage_cap": "uncapped", "first_attacker": null});
    let fight: bg_state_engine::Combat = serde_json::from_value(serde_json::json!({
        "round": 10, "clock": "20:00:00", "friendly": [minion], "opposing": [enemy], "snapshot": snapshot,
        "start": {"clock": "20:00:00", "friendly": [minion], "opposing": [enemy], "setup": setup, "snapshot": snapshot},
    }))
    .unwrap();
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards, StartMode::PreCombat).unwrap();
    let plain_version = s.friendly.minions[0].plain_version.as_deref().expect("plain version");
    assert_eq!((plain_version.attack, plain_version.health, plain_version.golden), (2, 2, false));
    assert!(s.opponent.minions[0].plain_version.is_none());
}

#[test]
fn ruling_8_scourfin_buffs_the_hand_card_even_when_the_board_is_full() {
    // Timewarped Scourfin with Titus on a full board: the first trigger summons one hand card,
    // which fills the board again; the second still gives the other hand card +7/+7. Dramaloc
    // then hands that 8/8 to two other Murlocs.
    let scourfin = Minion { deathrattle: dr(FriendlyDeathrattle::SummonRandomFromHandBuffed { attack: 7, health: 7 }), ..plain(1, 1) };
    let titus = Minion { deathrattle_extra_triggers: 1, ..plain(0, 50) };
    let dramaloc = Minion { rally: Some(RallyEffect::GiveMurlocsHighestHandStats { repeats: NonZeroU8::MIN }), ..tribe(Tribe::Murloc, 1, 50) };
    let mut ours = vec![scourfin, titus, dramaloc];
    ours.extend((0..4).map(|_| tribe(Tribe::Murloc, 0, 50)));
    let mut s = duel(ours, vec![plain(1, 1000)]);
    s.friendly.hand = vec![plain(1, 1), plain(1, 1)];
    let steps = all_steps(&s, 0);
    let after_dramaloc = steps.iter().find(|st| st.active_attacker.is_some_and(|(side, _)| side == 0)
        && st.friendly.iter().any(|u| u.origin_slot != Some(2) && u.attack == 8 && u.origin_slot.is_some_and(|o| o >= 3)));
    assert!(after_dramaloc.is_some(), "the hand card was not +7/+7: {:?}", steps.last().map(|s| &s.label));
    // Without a hand minion: nothing.
    let s = duel(vec![Minion { deathrattle: dr(FriendlyDeathrattle::SummonRandomFromHandBuffed { attack: 7, health: 7 }), ..plain(1, 1) }], vec![plain(1, 1000)]);
    let after = after_death(&all_steps(&s, 0), 0);
    assert!(after.friendly.is_empty(), "{}", after.label);
}

#[test]
fn ruling_9_dramaloc_never_picks_itself() {
    // "(Dramaloc excepted)": with one other Murloc, only that one gets the 5/6.
    let dramaloc = Minion { rally: Some(RallyEffect::GiveMurlocsHighestHandStats { repeats: NonZeroU8::MIN }), ..tribe(Tribe::Murloc, 1, 50) };
    for trial in 0..10 {
        let mut s = duel(vec![dramaloc.clone(), tribe(Tribe::Murloc, 0, 50)], vec![plain(0, 100)]);
        s.friendly.hand = vec![plain(5, 6), plain(1, 9)];
        let steps = all_steps(&s, trial);
        let step = steps.iter().find(|st| st.active_attacker.map(|(side, _)| side) == Some(0)).unwrap();
        let stats: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
        assert_eq!(stats, [(1, 50), (5, 56)], "trial {trial}: {}", step.label);
    }
}

#[test]
fn ruling_9_carrier_interceptors_grow_by_seven() {
    // Carrier: "Avenge (4): Summon a 7/7 Interceptor. Then permanently improve this": base 7/7,
    // +7/+7 per summon (Firestone simulator's step; no saved fight summoned one). Avenge (2) here
    // so that two summons fit in one test fight.
    let carrier = Minion {
        avenge: Some(Avenge { deaths: NonZeroU8::new(2).unwrap(), effect: AvengeEffect::SummonInterceptor { attack: 7, health: 7, step: 7 } }),
        tribes: vec![Tribe::Mech],
        ..plain(0, 500)
    };
    let mut ours: Vec<Minion> = (0..6).map(|_| plain(1, 1)).collect();
    ours.push(carrier);
    let s = duel(ours, vec![plain(1, 100_000)]);
    let mut sizes = Vec::new();
    for st in all_steps(&s, 0) {
        for u in st.friendly.iter().filter(|u| u.is_summon) {
            if !sizes.contains(&(u.attack, u.health)) && u.attack == u.health {
                sizes.push((u.attack, u.health));
            }
        }
    }
    assert_eq!(sizes.first(), Some(&(7, 7)), "{sizes:?}");
    assert!(sizes.contains(&(14, 14)), "{sizes:?}");
}

// ---- Per-game counters read from the player entity (coverage/counters.md) ----

/// A pre-combat fight as the log engine records it, with extra tags on each side's player entity.
fn logged_fight(ours: &[(&str, i32, i32, serde_json::Value)], theirs: &[(&str, i32, i32, serde_json::Value)], our_player: serde_json::Value, their_player: serde_json::Value) -> bg_state_engine::Combat {
    use serde_json::json;
    let side = |list: &[(&str, i32, i32, serde_json::Value)], first: u32| {
        let mut minions = Vec::new();
        let mut entities = Vec::new();
        for (i, (card, attack, health, tags)) in list.iter().enumerate() {
            let id = first + i as u32;
            minions.push(json!({"entity_id": id, "card_id": card, "position": i + 1, "attack": attack, "health": health, "keywords": [], "golden": card.ends_with("_G")}));
            let mut t = json!({"ZONE": "PLAY"});
            for (k, v) in tags.as_object().unwrap() {
                t[k] = v.clone();
            }
            entities.push(json!({"entity_id": id, "card_id": card, "zone": "PLAY", "tags": t}));
        }
        (minions, entities)
    };
    let (om, oe) = side(ours, 10);
    let (tm, te) = side(theirs, 40);
    let snapshot = json!({"friendly": {"seat": 1, "minions": oe, "player": {"entity_id": 2, "tags": our_player}},
                          "opposing": {"seat": 2, "minions": te, "player": {"entity_id": 3, "tags": their_player}}});
    let fighter = json!({"tavern_tier": 6, "effective_health": 30});
    let setup = json!({"hs_build": 258_741, "friendly": fighter, "opposing": fighter, "damage_cap": "uncapped", "first_attacker": null});
    serde_json::from_value(json!({
        "round": 12, "clock": "20:00:00", "friendly": om, "opposing": tm, "snapshot": snapshot,
        "start": {"clock": "20:00:00", "friendly": om, "opposing": tm, "setup": setup, "snapshot": snapshot},
    }))
    .unwrap()
}

fn round3_cards() -> Vec<bg_card_db::Card> {
    let card = |id: &str, dbf: u32, name: &str, tier: u8, attack: i32, health: i32, races: &[&str], mechanics: &[&str]| {
        serde_json::json!({"id": id, "dbfId": dbf, "name": name, "type": "MINION", "set": "BATTLEGROUNDS", "techLevel": tier,
                           "attack": attack, "health": health, "races": races, "mechanics": mechanics, "isBattlegroundsPoolMinion": true})
    };
    let list = serde_json::json!([
        card("BG_TEST_PLAIN", 900001, "Plain Test Minion", 1, 3, 3, &[], &[]),
        card("BG_TEST_ELEMENTAL", 900003, "Plain Test Elemental", 1, 3, 3, &["ELEMENTAL"], &[]),
        card("BG37_014", 920001, "Land Upheaver", 6, 6, 6, &["ELEMENTAL"], &["DEATHRATTLE"]),
        card("BG31_HERO_801pt", 920002, "Battlecruiser", 3, 4, 4, &["MECHANICAL"], &[]),
        card("BG34_Giant_074t", 920003, "Timewarped Nellie's Ship", 3, 2, 6, &["BEAST", "PIRATE"], &["DEATHRATTLE", "TRIGGER_VISUAL"]),
        card("BG_TEST_PIRATE", 920004, "Test Pirate", 2, 2, 2, &["PIRATE"], &[]),
        card("BG34_Giant_332", 920005, "Timewarped Embalmer", 3, 10, 10, &["UNDEAD"], &["TRIGGER_VISUAL"]),
        card("BG37_Giant_894", 920006, "Timewarped Phalanx", 4, 4, 4, &[], &["DEATHRATTLE", "TRIGGER_VISUAL"]),
    ]);
    bg_card_db::import(list.to_string().as_bytes()).unwrap()
}

#[test]
fn land_upheaver_counts_the_elementals_on_the_player_entity() {
    // Saved log 20261206-201425_game13, round 12: the opponent's player entity had
    // BACON_ELEMENTALS_PLAYED_THIS_GAME (2878) = 43 before the fight and each Land Upheaver
    // Deathrattle gave the Elementals +88/+88 = 2 + 2 x 43. Here the minion's own NUM_1 is left out
    // so that only the counter can give the value.
    use serde_json::json;
    let fight = logged_fight(
        &[("BG37_014", 1, 1, json!({})), ("BG_TEST_ELEMENTAL", 0, 500, json!({}))],
        &[("BG_TEST_PLAIN", 1, 1000, json!({}))],
        json!({"2878": "43"}),
        json!({}),
    );
    let cards = round3_cards();
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards, StartMode::PreCombat).unwrap();
    assert_eq!(s.friendly.elementals_played, 43);
    let steps = all_steps(&s, 0);
    let after = after_death(&steps, 0);
    // 37.2.2: the buff is +3/+2 and improves by +3/+2 per Elemental played (it was +2/+2 and
    // +2/+2, which gave the +88/+88 of that saved game): Attack 3 + 3 x 43, Health 2 + 2 x 43.
    // The step per Elemental is read off the new card text, not confirmed (coverage/questions.md).
    assert_eq!((after.friendly[0].attack, after.friendly[0].health), (132, 500 + 88), "{}", after.label);
    // Without the counter (and without NUM_1) the fight is flagged.
    let fight = logged_fight(&[("BG37_014", 1, 1, json!({}))], &[("BG_TEST_PLAIN", 1, 1000, json!({}))], json!({}), json!({}));
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&fight, &cards, settings).unwrap();
    assert!(estimate.unsupported_effects.iter().any(|e| e.card_id.as_deref() == Some("BG37_014")));
}

// ---- Battlecruiser (Jim Raynor) and its upgrades: PATCHES #33 ----

/// `logged_fight` with enchantments (card id, NUM_1) and keyword tags on our first minion.
fn ship_fight(ship: (i32, i32), keywords: &[&str], ship_tags: serde_json::Value, enchantments: &[(&str, i64)], ours: &[(&str, i32, i32, serde_json::Value)], theirs: &[(&str, i32, i32, serde_json::Value)]) -> bg_state_engine::Combat {
    let mut list = vec![("BG31_HERO_801pt", ship.0, ship.1, ship_tags)];
    list.extend(ours.iter().cloned());
    let mut fight = logged_fight(&list, theirs, serde_json::json!({}), serde_json::json!({}));
    let kw: Vec<String> = keywords.iter().map(|k| k.to_string()).collect();
    for minions in [&mut fight.friendly] {
        minions[0].keywords = kw.clone();
    }
    let start = std::sync::Arc::make_mut(fight.start.as_mut().unwrap());
    start.friendly[0].keywords = kw.clone();
    let snapshot = std::sync::Arc::make_mut(start.snapshot.as_mut().unwrap());
    for k in keywords {
        snapshot.friendly.minions[0].tags.insert((*k).into(), "1".into());
    }
    for (i, (card, num)) in enchantments.iter().enumerate() {
        let e = serde_json::json!({"entity_id": 900 + i, "card_id": card, "zone": "PLAY",
                                   "tags": {"ATTACHED": "10", "TAG_SCRIPT_DATA_NUM_1": num.to_string()}});
        snapshot.friendly.minions[0].enchantments.push(serde_json::from_value(e).unwrap());
    }
    fight
}

fn ship_scenario(fight: &bg_state_engine::Combat) -> Scenario {
    bg_sim_core::observed::scenario_from_combat(fight, &round3_cards(), StartMode::PreCombat).unwrap()
}

#[test]
fn battlecruiser_yamato_cannons_shoot_the_highest_max_health_enemy() {
    // Rule reference: Firestone simulator (no code copied): every cannon enchantment fires its own
    // NUM_1 at the living enemy with the highest maximum Health, the same target until it dies;
    // with Missile Pod (BACON_YAMATO_CANNON = 1) each fires twice. No saved fight had a
    // Battlecruiser.
    use serde_json::json;
    let enemies = [("BG_TEST_PLAIN", 0, 30, json!({})), ("BG_TEST_PLAIN", 0, 40, json!({})), ("BG_TEST_PLAIN", 0, 10, json!({}))];
    let fight = ship_fight((1, 50), &[], json!({}), &[("BG31_HERO_801ptce", 9), ("BG31_HERO_801ptce", 21)], &[], &enemies);
    let s = ship_scenario(&fight);
    assert_eq!(
        s.friendly.minions[0].extra_start_of_combat_rule,
        Some(StartOfCombatRule::YamatoCannon { shots: [9, 21, 0, 0], twice: false })
    );
    let step = before_first_attack(&s, 0);
    let health: Vec<_> = step.opponent.iter().map(|u| u.health).collect();
    assert_eq!(health, [30, 10, 10], "{}", step.label);
    // Missile Pod: 9, 9 and 21 kill the 30, then the last 21 goes to the next highest (25).
    let enemies = [("BG_TEST_PLAIN", 0, 30, json!({})), ("BG_TEST_PLAIN", 0, 25, json!({})), ("BG_TEST_PLAIN", 0, 10, json!({}))];
    let fight = ship_fight((1, 50), &[], json!({"4036": "1"}), &[("BG31_HERO_801ptce", 9), ("BG31_HERO_801ptce", 21)], &[], &enemies);
    let step = before_first_attack(&ship_scenario(&fight), 0);
    let health: Vec<_> = step.opponent.iter().map(|u| u.health).collect();
    assert_eq!(health, [4, 10], "{}", step.label);
    assert!(bg_sim_core::observed::estimate_from_start(&fight, &round3_cards(), bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None })
        .unwrap()
        .unsupported_effects
        .is_empty());
}

#[test]
fn battlecruiser_ballistics_reactor_and_ultra_capacitor() {
    use serde_json::json;
    // Advanced Ballistics 5 + 3: when the ship attacks, the others get +8 Attack.
    let fight = ship_fight((1, 50), &[], json!({}), &[("BG31_HERO_801ptde", 5), ("BG31_HERO_801ptde", 3)], &[("BG_TEST_PLAIN", 0, 50, json!({}))], &[("BG_TEST_PLAIN", 0, 100, json!({}))]);
    let s = ship_scenario(&fight);
    let steps = all_steps(&s, 0);
    let step = steps.iter().find(|st| st.active_attacker.map(|(side, _)| side) == Some(0)).unwrap();
    assert_eq!(step.friendly[1].attack, 8, "{}", step.label);
    // Caduceus Reactor 4: when it dies, the left-most minion gets +4/+4.
    let fight = ship_fight((1, 1), &[], json!({}), &[("BG31_HERO_801ptee", 4)], &[("BG_TEST_PLAIN", 0, 50, json!({}))], &[("BG_TEST_PLAIN", 5, 100, json!({}))]);
    let s = ship_scenario(&fight);
    let after = after_death(&all_steps(&s, 0), 0);
    assert_eq!((after.friendly[0].attack, after.friendly[0].health), (4, 54), "{}", after.label);
    // Ultra-Capacitor: Reborn with full Health (a 6/20 comes back as 6/20, not 6/1).
    let fight = ship_fight((6, 20), &["REBORN"], json!({}), &[("BG31_HERO_801ptje", 0)], &[], &[("BG_TEST_PLAIN", 30, 1000, json!({}))]);
    let s = ship_scenario(&fight);
    assert!(s.friendly.minions[0].full_reborn);
    let back = all_steps(&s, 0).iter().any(|st| st.friendly.iter().any(|u| u.origin_slot.is_none() && (u.attack, u.health) == (6, 20)));
    assert!(back, "no full Reborn");
    // The support table: the ship and every upgrade spell and enchantment count as implemented.
    use bg_sim_core::support::{Support, status};
    assert_eq!(status("BG31_HERO_801pt", "MINION", &[]).0, Support::Implemented);
    for id in ["BG31_HERO_801ptc", "BG31_HERO_801ptc6", "BG31_HERO_801ptd4", "BG31_HERO_801pte2", "BG31_HERO_801pti", "BG31_HERO_801ptj"] {
        assert_eq!(status(id, "BATTLEGROUND_SPELL", &[]).0, Support::Implemented, "{id}");
    }
    for id in ["BG31_HERO_801ptce", "BG31_HERO_801ptde", "BG31_HERO_801ptee", "BG31_HERO_801ptje", "BG31_HERO_801ptie"] {
        assert_eq!(status(id, "ENCHANTMENT", &[]).0, Support::Implemented, "{id}");
    }
}

#[test]
fn beetle_swarm_summons_a_beetle() {
    // Beetle Swarm (BG28_603e, from Boon of Beetles): "Deathrattle: Summon a 2/2 Beetle". Card
    // text only: it never was on a board in the saved logs.
    use serde_json::json;
    let mut fight = logged_fight(&[("BG_TEST_PLAIN", 1, 1, json!({}))], &[("BG_TEST_PLAIN", 1, 1000, json!({}))], json!({}), json!({}));
    let start = std::sync::Arc::make_mut(fight.start.as_mut().unwrap());
    let snapshot = std::sync::Arc::make_mut(start.snapshot.as_mut().unwrap());
    let e = json!({"entity_id": 900, "card_id": "BG28_603e", "zone": "PLAY", "tags": {"ATTACHED": "10"}});
    snapshot.friendly.minions[0].enchantments.push(serde_json::from_value(e).unwrap());
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &round3_cards(), StartMode::PreCombat).unwrap();
    let after = after_death(&all_steps(&s, 0), 0);
    let summoned: Vec<_> = after.friendly.iter().filter(|u| u.is_summon).map(|u| (u.attack, u.health)).collect();
    assert_eq!(summoned, [(2, 2)], "{}", after.label);
    assert_eq!(bg_sim_core::support::status("BG28_603e", "ENCHANTMENT", &[]).0, bg_sim_core::support::Support::Implemented);
}

// ---- Start of Combat order and the first attacker: PATCHES #35, #36 ----

#[test]
fn quest_rewards_go_before_trinkets() {
    // Blizzard's order (2026-02-21, as quoted in the Firestone simulator): quest rewards before
    // trinkets. Righteous Charge (quest reward) makes the left-most minion attack at once; a
    // trinket's +5 Attack comes after, so the attack deals 1, not 6.
    use bg_sim_core::SideStartEffect;
    let mut s = duel(vec![plain(1, 50)], vec![plain(0, 100)]);
    s.friendly.effects.push_start_effect(SideStartEffect::BuffWarband { attack: 5, health: 0 });
    s.friendly.effects.push_start_effect(SideStartEffect::RighteousCharge);
    let steps = all_steps(&s, 0);
    let first = steps.iter().find(|st| st.active_attacker.is_some()).unwrap();
    assert_eq!(first.opponent[0].health, 99, "{}", first.label);
}

fn attack_sides(s: &Scenario, trial: u32) -> Vec<u8> {
    all_steps(s, trial).iter().filter_map(|st| st.active_attacker.map(|(side, _)| side)).collect()
}

#[test]
fn wingmen_hand_the_first_swing_over_when_something_dies() {
    // Rule reference: Firestone simulator (replay reports 403, 649, 3614; no code copied): the
    // Wingmen attacks do not spend the normal first swing; if the Wingmen side had more minions
    // (so it swings first) and a Wingmen attacker or an enemy died, the other side swings first.
    let taunt = |a, h| Minion { keywords: vec![Keyword::Taunt], ..plain(a, h) };
    let wingmen = |mut s: Scenario| {
        s.friendly.effects.wingmen = true;
        s
    };
    // The left-most (12/51 after +2/+1) kills the taunting 1/1.
    let s = wingmen(duel(vec![plain(10, 50), plain(0, 50), plain(1, 50)], vec![taunt(1, 1), plain(1, 100)]));
    for trial in 0..10 {
        let sides = attack_sides(&s, trial);
        assert_eq!(sides[..3], [0, 0, 1], "trial {trial}");
    }
    // Nobody dies: the Wingmen side still swings first.
    let s = wingmen(duel(vec![plain(10, 50), plain(0, 50), plain(1, 50)], vec![taunt(1, 100), plain(1, 100)]));
    for trial in 0..10 {
        let sides = attack_sides(&s, trial);
        assert_eq!(sides[..3], [0, 0, 0], "trial {trial}");
    }
}

#[test]
fn start_of_combat_in_hand_goes_before_every_minion_in_play() {
    // Blizzard's order: minions in hand (Flighty Scout) before minions in play, on both sides.
    // The opponent swings first (more minions); its Ragnaros-like opener hits our highest-Health
    // minion. The Scout's 3/30 copy is already there, so it takes the hit instead of our 1/5.
    use bg_sim_core::InHandStartOfCombat;
    let scout = Minion { in_hand_soc: Some(InHandStartOfCombat::SummonCopy { double_stats: false }), ..plain(3, 30) };
    let ragnaros = Minion { start_of_combat_rule: Some(StartOfCombatRule::DamageHighestHealthEnemyByAttack { multiplier: NonZeroU8::MIN }), ..plain(10, 50) };
    let mut s = duel(vec![plain(1, 5)], vec![ragnaros, plain(0, 50)]);
    s.friendly.hand = vec![scout];
    let step = before_first_attack(&s, 0);
    let ours: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
    assert_eq!(ours, [(1, 5), (3, 20)], "{}", step.label);
}

// ---- Summons from hand: PATCHES #37, #38 ----

#[test]
fn a_hand_card_summoned_in_combat_stays_in_hand_locked() {
    // User ruling 3 says the card is locked for the rest of the combat; the Firestone simulator
    // (rule reference, no code copied) keeps it in hand, so effects that read the hand still see
    // it. Sneed's New Shredder summons the 5/9; Dramaloc then still finds that 5/9 in hand.
    let shredder = Minion {
        deathrattle: dr(FriendlyDeathrattle::SummonHighestHealthFromHand { count: NonZeroU8::MIN, give_divine_shield: false, murloc_only: false }),
        ..plain(1, 1)
    };
    let dramaloc = Minion { rally: Some(RallyEffect::GiveMurlocsHighestHandStats { repeats: NonZeroU8::MIN }), ..tribe(Tribe::Murloc, 1, 50) };
    let mut s = duel(vec![shredder, dramaloc, tribe(Tribe::Murloc, 0, 50)], vec![plain(1, 1000)]);
    s.friendly.hand = vec![plain(5, 9)];
    let steps = all_steps(&s, 0);
    // The first time the plain Murloc gains Attack, it is the 5 of the locked card.
    let murloc = steps.iter().find_map(|st| st.friendly.iter().find(|u| u.origin_slot == Some(2) && u.attack > 0).map(|u| u.attack));
    assert_eq!(murloc, Some(5), "the locked 5/9 was not seen in hand");
}

#[test]
fn diremuck_summons_beside_the_forager_and_not_after_it_left() {
    // Rule reference: Firestone simulator (replay report 2948, no code copied). The hand Murloc
    // lands right of the Forager; a pending summon is void once the Forager has left the board.
    let forager = || Minion { start_of_combat_rule: Some(StartOfCombatRule::DiremuckSummon { count: NonZeroU8::MIN }), ..tribe(Tribe::Murloc, 0, 50) };
    let mut s = duel(vec![forager(), plain(1, 50), plain(2, 50)], vec![plain(0, 100)]);
    s.friendly.hand = vec![tribe(Tribe::Murloc, 9, 9)];
    let step = before_first_attack(&s, 0);
    let ours: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
    assert_eq!(ours, [(0, 50), (9, 9), (1, 50), (2, 50)], "{}", step.label);
    // A full board: the Forager (1/1) attacks first and dies; the slot it frees stays empty.
    let mut ours = vec![Minion { attack: 1, health: 1, ..forager() }];
    ours.extend((0..6).map(|_| plain(0, 50)));
    let mut s = duel(ours, vec![plain(1, 1000)]);
    s.friendly.hand = vec![tribe(Tribe::Murloc, 9, 9)];
    for trial in 0..5 {
        let steps = all_steps(&s, trial);
        assert!(steps.iter().all(|st| st.friendly.iter().all(|u| !u.is_summon)), "trial {trial}: summoned after the Forager left");
    }
}

#[test]
fn nellies_ship_summons_and_gets_its_logged_crew() {
    // Rule reference: Firestone simulator (no code copied): the Pirates aboard are the entities
    // whose CREATOR is the ship (here the tavern ship the combat copy was copied from). No saved
    // fight had the ship on a board (it was only offered once, 20261206-204011_game14).
    use serde_json::json;
    let mut fight = logged_fight(
        &[("BG34_Giant_074t", 1, 1, json!({"ZONE_POSITION": "1", "COPIED_FROM_ENTITY_ID": "600"}))],
        &[("BG_TEST_PLAIN", 1, 1000, json!({}))],
        json!({}),
        json!({}),
    );
    fight.friendly[0].keywords = vec!["DEATHRATTLE".into()];
    let start = std::sync::Arc::make_mut(fight.start.as_mut().unwrap());
    start.friendly[0].keywords = vec!["DEATHRATTLE".into()];
    let snapshot = std::sync::Arc::make_mut(start.snapshot.as_mut().unwrap());
    let pirate = json!({"entity_id": 700, "card_id": "BG_TEST_PIRATE", "card_type": "MINION", "zone": "SETASIDE",
                        "tags": {"CREATOR": "600", "ATK": "5", "HEALTH": "4"}});
    snapshot.friendly.other.push(serde_json::from_value(pirate).unwrap());
    let cards = round3_cards();
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards, StartMode::PreCombat).unwrap();
    assert_eq!(s.friendly.minions[0].crew.len(), 1);
    let after = after_death(&all_steps(&s, 0), 0);
    let summoned: Vec<_> = after.friendly.iter().filter(|u| u.is_summon).map(|u| (u.attack, u.health)).collect();
    assert_eq!(summoned, [(5, 4)], "{}", after.label);
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&fight, &cards, settings).unwrap();
    assert!(estimate.unsupported_effects.is_empty(), "{:?}", estimate.unsupported_effects.iter().map(|e| &e.detail).collect::<Vec<_>>());
    // Without a known crew the fight is flagged.
    let fight = logged_fight(&[("BG34_Giant_074t", 1, 1, json!({"ZONE_POSITION": "1"}))], &[("BG_TEST_PLAIN", 1, 1000, json!({}))], json!({}), json!({}));
    let estimate = bg_sim_core::observed::estimate_from_start(&fight, &cards, settings).unwrap();
    assert!(estimate.unsupported_effects.iter().any(|e| e.card_id.as_deref() == Some("BG34_Giant_074t")));
}

#[test]
fn embalmer_gives_reborn_to_its_remaining_summons() {
    // Rule reference: Firestone simulator (no code copied): TAG_SCRIPT_DATA_NUM_1 is what is left
    // of "one minion you summon each turn"; each summon without Reborn spends one. No saved fight
    // had the Embalmer on a board.
    use serde_json::json;
    let summoner = || ("BG_TEST_PLAIN", 1, 1, json!({}));
    let fight = |left: &str| {
        let mut f = logged_fight(
            &[summoner(), ("BG34_Giant_332", 0, 50, json!({"TAG_SCRIPT_DATA_NUM_1": left}))],
            &[("BG_TEST_PLAIN", 1, 1000, json!({}))],
            json!({}),
            json!({}),
        );
        f.friendly[1].keywords = vec!["TRIGGER_VISUAL".into()];
        f
    };
    let cards = round3_cards();
    let mut s = bg_sim_core::observed::scenario_from_combat(&fight("1"), &cards, StartMode::PreCombat).unwrap();
    assert_eq!(s.friendly.minions[1].on_summon, Some(bg_sim_core::OnSummonEffect::GrantRebornCharges { charges: 1 }));
    // The first minion summons two 1/1s when it dies: only the first gets Reborn.
    s.friendly.minions[0].deathrattle = Some(Deathrattle { count: 2, attack: 1, health: 1, tier: 1, ..Deathrattle::default() });
    let after = after_death(&all_steps(&s, 0), 0);
    let reborn: Vec<_> = after.friendly.iter().filter(|u| u.is_summon).map(|u| u.keywords.contains(&Keyword::Reborn)).collect();
    assert_eq!(reborn, [true, false], "{}", after.label);
    // Nothing left this turn: no Reborn.
    let mut s = bg_sim_core::observed::scenario_from_combat(&fight("0"), &cards, StartMode::PreCombat).unwrap();
    s.friendly.minions[0].deathrattle = Some(Deathrattle { count: 2, attack: 1, health: 1, tier: 1, ..Deathrattle::default() });
    let after = after_death(&all_steps(&s, 0), 0);
    assert!(after.friendly.iter().all(|u| !u.keywords.contains(&Keyword::Reborn)), "{}", after.label);
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&fight("1"), &cards, settings).unwrap();
    assert!(estimate.unsupported_effects.is_empty(), "{:?}", estimate.unsupported_effects.iter().map(|e| &e.detail).collect::<Vec<_>>());
}

// ---- Hero powers before combat: PATCHES #41 ----

#[test]
fn tentacular_is_ready_before_combat_without_the_readiness_tag() {
    // Saved log 20261206-135835_game4, round 3: the opponent's Tentacular copy had
    // TAG_SCRIPT_DATA_NUM_1 = 2 and no NUM_2; the logged fight summoned a 2/2 Tentacle at its
    // start. Before combat the power is ready: a Tentacle of NUM_1 once there is space.
    use serde_json::json;
    let mut fight = logged_fight(&[("BG_TEST_PLAIN", 1, 50, json!({}))], &[("BG_TEST_PLAIN", 0, 100, json!({}))], json!({}), json!({}));
    let start = std::sync::Arc::make_mut(fight.start.as_mut().unwrap());
    let snapshot = std::sync::Arc::make_mut(start.snapshot.as_mut().unwrap());
    let power = json!({"entity_id": 800, "card_id": "BG23_HERO_201p", "zone": "SETASIDE", "tags": {"TAG_SCRIPT_DATA_NUM_1": "2"}});
    snapshot.friendly.hero_powers.push(serde_json::from_value(power).unwrap());
    let cards = round3_cards();
    let s = bg_sim_core::observed::scenario_from_combat(&fight, &cards, StartMode::PreCombat).unwrap();
    let step = before_first_attack(&s, 0);
    let ours: Vec<_> = step.friendly.iter().map(|u| (u.attack, u.health)).collect();
    assert_eq!(ours, [(1, 50), (2, 2)], "{}", step.label);
    let settings = bg_sim_core::Settings { iterations: 10, seed: 1, time_budget: None, precision: None };
    let estimate = bg_sim_core::observed::estimate_from_start(&fight, &cards, settings).unwrap();
    assert!(estimate.unsupported_effects.is_empty(), "{:?}", estimate.unsupported_effects.iter().map(|e| &e.detail).collect::<Vec<_>>());
}

// ---- Merged from upstream cinder (PATCHES #42) ----

#[test]
fn phalanx_deathrattle_uses_its_logged_buff() {
    // Upstream cinder a5e6c9e: Timewarped Phalanx's improved Deathrattle buff is its
    // TAG_SCRIPT_DATA_NUM_1/_2. No saved log had a Phalanx; without the tags it stays +2/+2.
    use bg_sim_core::FriendlyDeathrattle;
    use serde_json::json;
    let effect = |tags: serde_json::Value| {
        let mut f = logged_fight(&[("BG37_Giant_894", 4, 4, tags)], &[("BG_TEST_PLAIN", 1, 1, json!({}))], json!({}), json!({}));
        f.friendly[0].keywords = vec!["DEATHRATTLE".into()];
        let s = bg_sim_core::observed::scenario_from_combat(&f, &round3_cards(), StartMode::PreCombat).unwrap();
        s.friendly.minions[0].deathrattle.as_ref().and_then(|d| d.friendly_effect)
    };
    assert_eq!(effect(json!({"TAG_SCRIPT_DATA_NUM_1": "5", "TAG_SCRIPT_DATA_NUM_2": "6"})), Some(FriendlyDeathrattle::BuffEachTribe { attack: 5, health: 6 }));
    assert_eq!(effect(json!({})), Some(FriendlyDeathrattle::BuffEachTribe { attack: 2, health: 2 }));
}

// ---- Open questions settled by the Firestone simulator's reading (coverage/questions.md) ----

#[test]
fn mummifier_skips_other_mummifiers() {
    // Firestone simulator (rule reference): every Mummifier is left out, not only the one dying.
    // No saved fight showed a Mummifier getting Reborn either way.
    let mummifier = |a, h| Minion {
        deathrattle: dr(FriendlyDeathrattle::GrantKeyword { tribe: Tribe::Undead, keyword: Keyword::Reborn, count: NonZeroU8::MIN }),
        reborn_attack: Some(a),
        ..tribe(Tribe::Undead, a, h)
    };
    for trial in 0..20 {
        let s = duel(vec![mummifier(1, 1), mummifier(0, 50), tribe(Tribe::Undead, 0, 50)], vec![plain(1, 1000)]);
        let after = after_death(&all_steps(&s, trial), 0);
        let other = after.friendly.iter().find(|u| u.origin_slot == Some(1)).unwrap();
        assert!(!other.keywords.contains(&Keyword::Reborn), "trial {trial}: {}", after.label);
        let undead = after.friendly.iter().find(|u| u.origin_slot == Some(2)).unwrap();
        assert!(undead.keywords.contains(&Keyword::Reborn), "trial {trial}: {}", after.label);
    }
}

#[test]
fn nzoth_back_to_sleep_counts_as_simulated() {
    // N'Zoth (BGFYM_009): "Deathrattle: Go back to sleep. Wakes again after 3 friendly Aberrations
    // die." cinder's deity logic already does this (remaining 3 after the Deathrattle); only the
    // support table did not know the InvisibleDeathrattle tag stands for it.
    let mechanics: Vec<String> = ["DEATHRATTLE", "TAUNT", "InvisibleDeathrattle"].iter().map(|s| s.to_string()).collect();
    for id in ["BGFYM_009", "BGFYM_009_G"] {
        assert_eq!(bg_sim_core::support::status(id, "MINION", &mechanics).0, bg_sim_core::support::Support::Implemented, "{id}");
    }
}
