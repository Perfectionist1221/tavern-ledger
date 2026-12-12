//! Regression tests for what the review of the solo games of 2026-12-11 found (the first evening
//! after patch 37.2.2; vendor/cinder-hs/PATCHES.md #59-#61). Each test names the saved fight it
//! comes from; fights are built by card id (tests/common) or from a minimal log.

mod common;
use bg_state_engine::Tracker;
use common::*;
use serde_json::{Value, json};

// ---- #59: Frostwolf Fervor / Stormpike Strength unlock on turn 7 ----

/// A 2/1 of ours against their 1/3, on Battlegrounds turn `round` (None: no game entity in the
/// snapshot), the opponent holding `power` with the tags its combat copy has in the logs.
fn against_hero_power(power: &'static str, round: Option<u32>) -> bg_sim_core::Scenario {
    fight_with(side(vec![v("NONE", 2, 1)]), side(vec![v("NONE", 1, 3)]), |logged: &mut Value| {
        let tags = json!({"TAG_SCRIPT_DATA_NUM_1": "1", "BACON_HERO_POWER_ACTIVATED": "1", "CARDTYPE": "HERO_POWER"});
        let entity = json!({"entity_id": 794, "card_id": power, "card_type": "HERO_POWER", "zone": "PLAY", "tags": tags});
        let game = round.map(|r| json!({"entity_id": 1, "zone": "PLAY", "tags": {"TURN": (r * 2).to_string()}}));
        for at_start in [false, true] {
            let snapshot = if at_start { &mut logged["start"]["snapshot"] } else { &mut logged["snapshot"] };
            snapshot["opposing"]["hero_powers"] = json!([entity]);
            if let Some(game) = &game {
                snapshot["game"] = game.clone();
            }
        }
    })
}

#[test]
fn frostwolf_fervor_and_stormpike_strength_do_nothing_before_turn_7() {
    // 20261211-223904_game6, turn 2: Drek'Thar's 1/3 against our 2/1 Divine Shield Windfury. No copy
    // was summoned and the fight was a tie; the simulation summoned one and gave a certain loss. The
    // power's tags are the same on turn 2 and on turn 9, when it did trigger. Across the saved games
    // (20261206-162217_game9 holds one for every turn) it never triggered before turn 7 and did on 7.
    for power in ["BG22_HERO_002p", "BG22_HERO_003p"] {
        for round in [1, 2, 6] {
            let step = opening(&against_hero_power(power, Some(round)), 0);
            assert_eq!(stats(&step.opponent), [(1, 3)], "{power} on turn {round}: {}", step.label);
        }
        for round in [7, 9, 13] {
            let step = opening(&against_hero_power(power, Some(round)), 0);
            assert_eq!(stats(&step.opponent), [(1, 3), (1, 3)], "{power} on turn {round}: {}", step.label);
        }
        // no turn to read: the tags decide, as before
        let step = opening(&against_hero_power(power, None), 0);
        assert_eq!(stats(&step.opponent), [(1, 3), (1, 3)], "{power} without a turn: {}", step.label);
    }
}

// ---- #60: more than twelve Deathrattles on one minion ----

/// The board of 20261211-225957_game7, turn 13 (ours): Timewarped Greenskeeper, Scarlet Skull with
/// `rituals` Unholy Rituals, golden Scaretaker, Thundering Abomination, Balinda, Timewarped
/// Ghoul-acabra, golden Titus Rivendare; against a wall that does not hit back.
fn greenskeeper_board(rituals: usize) -> bg_sim_core::Scenario {
    let mut skull = m("BG25_022").stats(922, 693);
    for _ in 0..rituals {
        skull = skull.ench("BG37_900e", &[]);
    }
    let ours = vec![
        m("BG34_Giant_041").stats(929, 705),
        skull,
        m("BG37_871_G").stats(930, 700),
        m("BG30_124").stats(970, 905),
        m("BG35_883").stats(926, 698),
        m("BG34_Giant_609").stats(926, 706),
        m("BG25_354_G").stats(1078, 823),
    ];
    fight(side(ours), side(vec![v("NONE", 0, 1_000_000)]))
}

#[test]
fn every_one_of_dozens_of_deathrattles_on_one_minion_triggers() {
    // The Skull carried 28 Unholy Rituals: 29 Deathrattles, each triggered three times (golden
    // Titus) by the Greenskeeper's first attack. In the log every minion of ours came out of it at
    // +348/+261 (87 times Ghoul-acabra's +4/+3; e.g. Balinda 926/698 -> 1274/959) plus the Skull's
    // own +1/+2 where it landed, and the Abomination at 2074/1922 (84 Skeletons that did not fit:
    // +9/+9 each). The simulation kept 12 Deathrattles per minion: +144/+108.
    for trial in 0..5 {
        let s = greenskeeper_board(28);
        let all = steps(&s, trial);
        let (before, after) = our_attacks(&all, 0).into_iter().next().unwrap_or_else(|| panic!("no attack:\n{}", story(&all)));
        let gain = |slot: usize| {
            let (b, a) = (ours(&before, slot).unwrap(), ours(&after, slot).unwrap());
            (a.attack - b.attack, a.health - b.health)
        };
        let mut skull_buffs = (0, 0);
        for slot in [1, 2, 4, 5, 6] {
            let (attack, health) = gain(slot);
            assert!(attack >= 348 && health >= 261, "trial {trial} slot {slot}: +{attack}/+{health}");
            skull_buffs = (skull_buffs.0 + attack - 348, skull_buffs.1 + health - 261);
        }
        let (attack, health) = gain(3);
        assert!(attack >= 348 + 756 && health >= 261 + 756, "trial {trial} Abomination: +{attack}/+{health}");
        skull_buffs = (skull_buffs.0 + attack - 1104, skull_buffs.1 + health - 1017);
        // the Skull's own "+1/+2 to a friendly Undead", three times, somewhere on the board
        // (the Greenskeeper, slot 0, is no Undead and took no damage from the wall)
        assert_eq!(gain(0), (348, 261), "trial {trial}");
        assert_eq!(skull_buffs, (3, 6), "trial {trial}");
    }
}

#[test]
fn runs_of_deathrattles_keep_their_number_whatever_it_is() {
    // 12 was the old limit, 13 the first number past it, 37 the most in that game (turn 15), 90 more
    // than one run-length entry holds. Titus: three triggers each; Ghoul-acabra: +4/+3 per trigger.
    for rituals in [0_usize, 1, 2, 11, 12, 13, 37, 90] {
        let s = greenskeeper_board(rituals);
        let all = steps(&s, 0);
        let (before, after) = our_attacks(&all, 0).into_iter().next().unwrap();
        let triggers = 3 * (rituals as i32 + 1);
        let (b, a) = (ours(&before, 0).unwrap(), ours(&after, 0).unwrap());
        assert_eq!((a.attack - b.attack, a.health - b.health), (4 * triggers, 3 * triggers), "{rituals} rituals");
    }
}

// ---- #61: a cosmetic pet's blocks are no Start of Combat effect ----

fn start_boards(pet_card_type: &str, pet_zone: &str) -> (usize, usize) {
    let log = format!(
        "CREATE_GAME
GameEntity EntityID=1
Player EntityID=2 PlayerID=1
tag=HERO_ENTITY value=10
Player EntityID=3 PlayerID=9
game:GameType=GT_BATTLEGROUNDS
game:PlayerID=1, PlayerName=Local#1
FULL_ENTITY - Creating ID=10 CardID=BG_HERO_LOCAL
tag=CARDTYPE value=HERO
tag=CONTROLLER value=1
tag=ZONE value=PLAY
tag=HEALTH value=30
FULL_ENTITY - Creating ID=11 CardID=BG_HERO_OTHER
tag=CARDTYPE value=HERO
tag=CONTROLLER value=9
tag=ZONE value=PLAY
tag=HEALTH value=30
tag=BACON_COMBAT_PHASE_HERO value=1
FULL_ENTITY - Creating ID=20 CardID=BG_FRIEND_1
tag=CARDTYPE value=MINION
tag=CONTROLLER value=1
tag=ZONE value=PLAY
tag=ZONE_POSITION value=1
tag=ATK value=1
tag=HEALTH value=1
FULL_ENTITY - Creating ID=40 CardID=PET_4_3
tag=CARDTYPE value={pet_card_type}
tag=CONTROLLER value=9
tag=ZONE value={pet_zone}
TAG_CHANGE Entity=GameEntity tag=TURN value=1
TAG_CHANGE Entity=GameEntity tag=TURN value=2
TAG_CHANGE Entity=11 tag=BACON_COMBAT_PHASE_HERO value=1
TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START
BLOCK_START BlockType=TRIGGER Entity=40 EffectCardId= Target=0 SubOption=-1
BLOCK_END
FULL_ENTITY - Creating ID=31 CardID=BG_OPP_1
tag=CARDTYPE value=MINION
tag=CONTROLLER value=9
tag=ZONE value=PLAY
tag=ZONE_POSITION value=1
tag=ATK value=1
tag=HEALTH value=1
BLOCK_START BlockType=ATTACK Entity=31 EffectCardId= Target=20 SubOption=-1
BLOCK_END
TAG_CHANGE Entity=GameEntity tag=TURN value=3"
    );
    let mut tracker = Tracker::default();
    for line in log.lines() {
        let (method, line) = match line.split_once(':') {
            Some(("game", value)) => ("DebugPrintGame", value),
            _ => ("DebugPrintPower", line),
        };
        tracker.ingest(format!("D 10:01:01.000000 GameState.{method}() - {line}").as_bytes());
    }
    let fight = tracker.fights().first().expect("a fight");
    let start = fight.start.as_deref().expect("a start");
    (start.friendly.len(), start.opposing.len())
}

#[test]
fn a_pets_block_does_not_fix_the_start_before_the_opposing_board_is_laid_out() {
    // 20261211-223904_game6, turn 1: STEP=MAIN_START came before the opponent's board was copied
    // in, and the opponent's pet (PET_4_3: CARDTYPE=PET, ZONE=COSMETIC) ran a TRIGGER block right
    // after it. The start was taken at that block: one minion against none, no opposing hero, and
    // the fight could not be simulated ("hero Tavern Tiers are missing"), so no odds were shown.
    assert_eq!(start_boards("PET", "COSMETIC"), (1, 1));
    // the same block from a minion in play is a Start of Combat effect and does fix the start
    assert_eq!(start_boards("MINION", "PLAY"), (1, 0));
}
