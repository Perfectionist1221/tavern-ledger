//! Rules found wrong in the saved games of 2026-12-13 to 2026-12-16 (vendor/cinder-hs/PATCHES.md #64).
//! Every test builds its fight by card id (tests/common).

mod common;
use common::*;

/// Our board: a Sewer Rat (BG19_010, "Deathrattle: Summon a 2/3 Turtle with Taunt") that dies at
/// once, the Patron and `others` plain minions that outlive the fight.
fn patron_board(patron: M, others: usize) -> Side {
    let mut board = vec![m("BG19_010").stats(1, 1).kw("TAUNT"), patron];
    board.extend((0..others).map(|_| v("NONE", 0, 500)));
    side(board)
}

fn wall() -> Side {
    side(vec![v("NONE", 5, 100_000)])
}

#[test]
fn patron_gatherer_buffs_the_warband_when_a_summon_fills_it_in_combat() {
    // 20261216-010454_game1.log turn 5: two Cubs from a Manasaber filled the board of six, and every
    // minion, the Patron and the Cubs included, got +2/+1.
    for (id, attack, health) in [("BG37_400", 2, 1), ("BG37_400_G", 4, 2)] {
        // Seven on board with the Rat: its Turtle fills the board again. (Six plus the dying Rat.)
        let open = || m(id).stats(0, 500).tag("TAG_SCRIPT_DATA_NUM_1", 1);
        let s = fight(patron_board(open(), 5), wall());
        let after = after_our_death(&steps(&s, 0), 0).expect("the Rat dies");
        assert_eq!(our_stats(&after, &[1, 2]), [(attack, 500 + health); 2], "{id}");
        assert_eq!(summoned(&after.friendly), [(2 + attack, 3 + health)], "{id}: the summoned one");
        // Five on board after the summon: not full.
        let s = fight(patron_board(open(), 3), wall());
        let after = after_our_death(&steps(&s, 0), 0).expect("the Rat dies");
        assert_eq!(our_stats(&after, &[1, 2]), [(0, 500); 2], "{id}: not full");
        // Done in an earlier turn (the tag went to 0): nothing.
        let s = fight(patron_board(m(id).stats(0, 500).tag("TAG_SCRIPT_DATA_NUM_1", 0), 5), wall());
        let after = after_our_death(&steps(&s, 0), 0).expect("the Rat dies");
        assert_eq!(our_stats(&after, &[1, 2]), [(0, 500); 2], "{id}: done before");
    }
}
