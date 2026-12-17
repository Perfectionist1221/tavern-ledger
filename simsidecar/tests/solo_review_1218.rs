//! Rules found wrong in the games of 2026-12-18 (vendor/cinder-hs/PATCHES.md #65).
//! Every test builds its fight by card id (tests/common).

mod common;
use common::*;
use serde_json::{json, Value};

/// Our lone Beast against a wall, our side holding Wax Warband with `num3` in its NUM_3 tag (None: no tag).
fn with_wax_warband(num3: Option<i64>) -> bg_sim_core::Scenario {
    fight_with(side(vec![v("BEAST", 3, 3)]), side(vec![v("NONE", 0, 100)]), |logged: &mut Value| {
        let mut tags = json!({"TAG_SCRIPT_DATA_NUM_1": "4", "CARDTYPE": "HERO_POWER", "START_OF_COMBAT": "1"});
        if let Some(n) = num3 {
            tags["TAG_SCRIPT_DATA_NUM_3"] = json!(n.to_string());
        }
        let entity = json!({"entity_id": 794, "card_id": "TB_BaconShop_HP_037a", "card_type": "HERO_POWER", "zone": "PLAY", "tags": tags});
        for at_start in [false, true] {
            let snapshot = if at_start { &mut logged["start"]["snapshot"] } else { &mut logged["snapshot"] };
            snapshot["friendly"]["hero_powers"] = json!([entity]);
        }
    })
}

#[test]
fn wax_warband_gives_the_size_the_log_shows() {
    // Live game of 2026-12-18 05:32: the opponent's Wax Warband had NUM_3 3 and gave +3/+3.
    for (num3, buff) in [(Some(3), 3), (Some(1), 1), (None, 1)] {
        let s = with_wax_warband(num3);
        let all = steps(&s, 0);
        let buffed = all.iter().find_map(|step| ours(step, 0).map(|u| (u.attack, u.health)).filter(|&(a, _)| a != 3));
        assert_eq!(buffed, Some((3 + buff, 3 + buff)), "NUM_3 {num3:?}: {}", story(&all));
    }
}
