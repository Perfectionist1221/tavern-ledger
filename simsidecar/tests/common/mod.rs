//! Shared helpers for the card-by-card tests (tests/cards_round4*.rs): build a fight from card
//! ids through cinder's log layer (`observed::scenario_from_combat`, pre-combat mode), so that a
//! test covers the card id -> rule mapping, the golden version and the logged tags, not only the
//! rule itself. The card table is tests/fixtures/pool_cards.json (coverage/build_test_cards.py)
//! plus a vanilla 1/1 test card per minion type.
#![allow(dead_code)]

use bg_card_db::Card;
use bg_sim_core::{Keyword, ReplayStep, ReplayUnit, Scenario, StartMode};
use serde_json::{Value, json};
use std::sync::LazyLock;

/// Vanilla test cards: `T_<TYPE>` (e.g. `T_BEAST`), `T_NONE` without a type, `T_ALL`.
const TEST_TYPES: [&str; 13] = [
    "NONE", "BEAST", "MECHANICAL", "UNDEAD", "DRAGON", "ELEMENTAL", "MURLOC", "PIRATE", "QUILBOAR", "DEMON", "NAGA", "ABERRATION", "ALL",
];

pub static CARDS: LazyLock<Vec<Card>> = LazyLock::new(|| {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/pool_cards.json");
    let mut rows: Vec<Value> = serde_json::from_slice(&std::fs::read(path).expect("pool_cards.json")).expect("pool_cards.json");
    for (i, t) in TEST_TYPES.iter().enumerate() {
        let races: Vec<&str> = if *t == "NONE" { vec![] } else { vec![t] };
        rows.push(json!({"id": format!("T_{t}"), "dbfId": 9_900_000 + i, "name": format!("Test {t}"), "type": "MINION",
            "set": "BATTLEGROUNDS", "techLevel": 1, "attack": 1, "health": 1, "races": races, "mechanics": []}));
    }
    bg_card_db::import(serde_json::to_vec(&rows).unwrap().as_slice()).expect("card table")
});

fn card(id: &str) -> &'static Card {
    CARDS.iter().find(|c| c.id == id).unwrap_or_else(|| panic!("no card {id} in the test card table"))
}

/// One minion on a board or in a hand, as the log would show it.
#[derive(Clone)]
pub struct M {
    pub id: &'static str,
    pub attack: i32,
    pub health: i32,
    pub keywords: Vec<&'static str>,
    pub tags: Vec<(&'static str, i64)>,
    pub enchantments: Vec<(&'static str, Vec<(&'static str, i64)>)>,
}

/// The card with its printed stats and the keyword tags its card carries.
pub fn m(id: &'static str) -> M {
    let c = card(id);
    let logged = ["TAUNT", "DIVINE_SHIELD", "REBORN", "VENOMOUS", "POISONOUS", "WINDFURY", "STEALTH", "DEATHRATTLE", "AURA", "AVENGE", "BACON_RALLY"];
    let keywords = logged.into_iter().filter(|k| c.mechanics.iter().any(|x| x == k)).collect();
    M { id, attack: c.attack.unwrap_or(1), health: c.health.unwrap_or(1), keywords, tags: vec![], enchantments: vec![] }
}

/// A vanilla minion of one type ("BEAST", "NONE", ...) with the given stats.
pub fn v(kind: &'static str, attack: i32, health: i32) -> M {
    let id = CARDS.iter().map(|c| c.id.as_str()).find(|id| id.strip_prefix("T_") == Some(kind)).unwrap_or_else(|| panic!("no test type {kind}"));
    m(id).stats(attack, health)
}

impl M {
    pub fn stats(mut self, attack: i32, health: i32) -> M {
        (self.attack, self.health) = (attack, health);
        self
    }
    pub fn kw(mut self, keyword: &'static str) -> M {
        self.keywords.push(keyword);
        self
    }
    pub fn without(mut self, keyword: &'static str) -> M {
        self.keywords.retain(|k| *k != keyword);
        self
    }
    pub fn tag(mut self, name: &'static str, value: i64) -> M {
        self.tags.push((name, value));
        self
    }
    pub fn ench(mut self, id: &'static str, tags: &[(&'static str, i64)]) -> M {
        self.enchantments.push((id, tags.to_vec()));
        self
    }
}

/// One player's side: board, hand, and what the log says about the player.
#[derive(Clone, Default)]
pub struct Side {
    pub board: Vec<M>,
    pub hand: Vec<M>,
    /// `Some((attack, health))`: the size of this player's Blood Gems.
    pub blood_gem: Option<(u32, u32)>,
    pub undead_attack_bonus: Option<u32>,
    pub automatons_summoned: Option<u32>,
    pub tavern_spells_cast: Option<u32>,
    pub knight_deaths: Option<u32>,
    /// Tavern tier (6 when not given).
    pub tier: Option<u8>,
    /// Tags on the player entity.
    pub player_tags: Vec<(&'static str, i64)>,
}

pub fn side(board: Vec<M>) -> Side {
    Side { board, ..Side::default() }
}

impl Side {
    pub fn hand(mut self, hand: Vec<M>) -> Side {
        self.hand = hand;
        self
    }
    pub fn gems(mut self, attack: u32, health: u32) -> Side {
        self.blood_gem = Some((attack, health));
        self
    }
}

fn tags_of(unit: &M, zone: &str, position: usize, extra: &[(&str, i64)]) -> Value {
    let mut tags = serde_json::Map::new();
    tags.insert("ZONE".into(), json!(zone));
    tags.insert("ZONE_POSITION".into(), json!(position.to_string()));
    tags.insert("ATK".into(), json!(unit.attack.to_string()));
    tags.insert("HEALTH".into(), json!(unit.health.to_string()));
    for k in &unit.keywords {
        tags.insert((*k).into(), json!("1"));
    }
    for (name, value) in unit.tags.iter().chain(extra) {
        tags.insert((*name).into(), json!(value.to_string()));
    }
    Value::Object(tags)
}

fn entity(unit: &M, id: u32, zone: &str, position: usize) -> Value {
    let golden = card(unit.id).normal_dbf_id.is_some();
    let enchantments: Vec<Value> = unit
        .enchantments
        .iter()
        .enumerate()
        .map(|(i, (ench, tags))| {
            let tags: serde_json::Map<String, Value> = tags.iter().map(|(n, x)| ((*n).to_string(), json!(x.to_string()))).collect();
            json!({"entity_id": id * 100 + i as u32, "card_id": ench, "card_type": "ENCHANTMENT", "zone": "PLAY", "tags": tags})
        })
        .collect();
    json!({"entity_id": id, "card_id": unit.id, "card_type": "MINION", "zone": zone,
        "tags": tags_of(unit, zone, position, if golden { &[("PREMIUM", 1)] } else { &[] }), "enchantments": enchantments})
}

fn board_rows(s: &Side, first_id: u32) -> (Vec<Value>, Vec<Value>, Vec<Value>) {
    let mut minions = Vec::new();
    let mut entities = Vec::new();
    for (i, unit) in s.board.iter().enumerate() {
        let id = first_id + i as u32;
        let golden = card(unit.id).normal_dbf_id.is_some();
        let e = entity(unit, id, "PLAY", i + 1);
        minions.push(json!({"entity_id": id, "card_id": unit.id, "position": i + 1, "attack": unit.attack, "health": unit.health,
            "keywords": unit.keywords, "golden": golden, "enchantments": e["enchantments"]}));
        entities.push(e);
    }
    let hand = s.hand.iter().enumerate().map(|(i, unit)| entity(unit, first_id + 20 + i as u32, "HAND", i + 1)).collect();
    (minions, entities, hand)
}

/// The fight of two sides as cinder's log layer builds it before combat (Season 15 build, tavern
/// tier 6, 30 health, no damage cap). The first side is "friendly".
pub fn fight(ours: Side, theirs: Side) -> Scenario {
    fight_with(ours, theirs, |_| {})
}

/// Like `fight`, after `edit` changed the logged fight (the JSON of a `bg_state_engine::Combat`:
/// "snapshot" and "start"."snapshot" hold the entities; add a "game" entity or "hero_powers" there).
pub fn fight_with(ours: Side, theirs: Side, edit: impl FnOnce(&mut Value)) -> Scenario {
    let (our_minions, our_entities, our_hand) = board_rows(&ours, 100);
    let (their_minions, their_entities, their_hand) = board_rows(&theirs, 200);
    let player = |s: &Side, id: u32| {
        let tags: serde_json::Map<String, Value> = s.player_tags.iter().map(|(n, x)| ((*n).to_string(), json!(x.to_string()))).collect();
        json!({"entity_id": id, "zone": "PLAY", "tags": tags})
    };
    let snapshot = json!({
        "friendly": {"seat": 1, "player": player(&ours, 2), "minions": our_entities, "hand": our_hand},
        "opposing": {"seat": 2, "player": player(&theirs, 3), "minions": their_entities, "hand": their_hand},
    });
    let fighter = |s: &Side| {
        let mut f = json!({"tavern_tier": s.tier.unwrap_or(6), "effective_health": 30});
        if let Some((attack, health)) = s.blood_gem {
            f["blood_gem"] = json!({"attack": attack, "health": health});
        }
        if let Some(bonus) = s.undead_attack_bonus {
            f["undead_attack_bonus"] = json!(bonus);
        }
        if let Some(n) = s.automatons_summoned {
            f["automatons_summoned"] = json!(n);
        }
        if let Some(n) = s.knight_deaths {
            f["eternal_knight_deaths"] = json!(n);
        }
        if let Some(n) = s.tavern_spells_cast {
            f["tavern_spells_cast_this_game"] = json!(n);
        }
        f
    };
    let setup = json!({"hs_build": 999_999, "friendly": fighter(&ours), "opposing": fighter(&theirs), "damage_cap": "uncapped", "first_attacker": null});
    let mut logged = json!({
        "round": 10, "clock": "20:00:00", "friendly": our_minions, "opposing": their_minions, "setup": setup, "snapshot": snapshot,
        "start": {"clock": "20:00:00", "friendly": our_minions, "opposing": their_minions, "setup": setup, "snapshot": snapshot},
    });
    edit(&mut logged);
    let combat: bg_state_engine::Combat = serde_json::from_value(logged).expect("combat");
    bg_sim_core::observed::scenario_from_combat(&combat, &CARDS, StartMode::PreCombat).expect("scenario")
}

pub fn steps(s: &Scenario, trial: u32) -> Vec<ReplayStep> {
    bg_sim_core::replay_combat_steps(s, 1, trial, StartMode::PreCombat, &[], &[]).expect("replay")
}

/// The boards after Start of Combat, right before the first attack.
pub fn opening(s: &Scenario, trial: u32) -> ReplayStep {
    let all = steps(s, trial);
    let i = all.iter().position(|st| st.active_attacker.is_some()).unwrap_or(all.len());
    all[i.saturating_sub(1)].clone()
}

/// The last step of the fight.
pub fn ending(s: &Scenario, trial: u32) -> ReplayStep {
    steps(s, trial).last().expect("steps").clone()
}

/// (attack, health) of every unit of a board, left to right.
pub fn stats(units: &[ReplayUnit]) -> Vec<(i32, i32)> {
    units.iter().map(|u| (u.attack, u.health)).collect()
}

/// The friendly unit that started in `slot` (0-based), if it is still there.
pub fn ours(step: &ReplayStep, slot: usize) -> Option<&ReplayUnit> {
    step.friendly.iter().find(|u| u.origin_slot == Some(slot))
}

pub fn theirs(step: &ReplayStep, slot: usize) -> Option<&ReplayUnit> {
    step.opponent.iter().find(|u| u.origin_slot == Some(slot))
}

pub fn has(unit: &ReplayUnit, keyword: Keyword) -> bool {
    unit.keywords.contains(&keyword)
}

/// The first step in which the friendly minion that started in `slot` is gone.
pub fn after_our_death(all: &[ReplayStep], slot: usize) -> Option<ReplayStep> {
    let seen = all.iter().position(|st| ours(st, slot).is_some())?;
    all[seen..].iter().find(|st| ours(st, slot).is_none()).cloned()
}

/// The first 30 steps, one per line, for assertion messages.
pub fn story(all: &[ReplayStep]) -> String {
    all.iter().take(30).map(|st| format!("{}: {:?} | {:?}", st.label, stats(&st.friendly), stats(&st.opponent))).collect::<Vec<_>>().join("\n")
}

/// The first step of any of the first `trials` trials that satisfies `found`.
pub fn find_step(s: &Scenario, trials: u32, found: impl Fn(&ReplayStep) -> bool) -> Option<ReplayStep> {
    (0..trials).find_map(|t| steps(s, t).into_iter().find(|st| found(st)))
}

/// Our board right after our slot-0 minion died and its death was resolved (trial 0).
pub fn after_first_death(s: &Scenario) -> ReplayStep {
    let all = steps(s, 0);
    after_our_death(&all, 0).unwrap_or_else(|| panic!("slot 0 never died:\n{}", story(&all)))
}

/// The stats our units that started in the given slots have in a step (panics when one is gone).
pub fn our_stats(step: &ReplayStep, slots: &[usize]) -> Vec<(i32, i32)> {
    slots.iter().map(|&i| ours(step, i).map(|u| (u.attack, u.health)).unwrap_or_else(|| panic!("slot {i} is gone: {}", step.label))).collect()
}

/// Units that were not on the board at the start (summons, Reborn copies), as (attack, health).
pub fn summoned(units: &[ReplayUnit]) -> Vec<(i32, i32)> {
    units.iter().filter(|u| u.origin_slot.is_none()).map(|u| (u.attack, u.health)).collect()
}

/// Every attack of our minion that started in `slot`: (the step before it, the attack step).
pub fn our_attacks(all: &[ReplayStep], slot: usize) -> Vec<(ReplayStep, ReplayStep)> {
    (1..all.len())
        .filter(|&i| matches!(all[i].active_attacker, Some((0, pos)) if all[i - 1].friendly.get(pos).is_some_and(|u| u.origin_slot == Some(slot))))
        .map(|i| (all[i - 1].clone(), all[i].clone()))
        .collect()
}
