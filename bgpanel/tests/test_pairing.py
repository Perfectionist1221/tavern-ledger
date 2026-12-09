import pytest

from bgpanel import pairing
from bgpanel.pairing import could_fall, damage_cap, predict
from tests import pairing_backtest

ALL = {pid: pid for pid in range(1, 9)}        # eight alive, place = id; local player 1 sits on top


def seq(*opponents, ghosts=()):
    """History from turn 1: opponent ids in order; ghosts: turns fought against a ghost."""
    return {t: (pid, t in ghosts) for t, pid in enumerate(opponents, start=1)}


def hp(places, value=40, **over):
    out = {pid: value for pid in places}
    out.update({int(k[1:]): v for k, v in over.items()})
    return out


# ---- eight alive: the round robin ----

def test_first_round_leaves_the_players_not_met_yet():
    r = predict(3, 1, ALL, seq(5, 2, 7), falls=0)
    assert r == {"turn": 4, "certain": False, "candidates": [3, 4, 6, 8], "ghost_possible": False,
                 "basis": "round"}


def test_first_round_with_one_player_left_is_certain():
    r = predict(6, 1, ALL, seq(5, 2, 7, 3, 8, 6), falls=0)
    assert r["turn"] == 7 and r["certain"] is True and r["candidates"] == [4]


def test_from_turn_eight_the_round_repeats():
    history = seq(5, 2, 7, 3, 8, 6, 4)
    r = predict(7, 1, ALL, history, falls=0)
    assert r == {"turn": 8, "certain": True, "candidates": [5], "ghost_possible": False, "basis": "cycle"}
    history[8] = (5, False)
    assert predict(8, 1, ALL, history, falls=0)["candidates"] == [2]


def test_incomplete_history_never_claims_the_round_robin():
    history = seq(5, 2, 7, 3, 8, 6, 4)
    del history[2]                               # panel started late or missed a turn
    r = predict(7, 1, ALL, history, falls=0)
    assert r["certain"] is False and r["basis"] == "recent"
    assert r["candidates"] == [2, 3, 5, 7]       # all but the last three opponents (8, 6, 4)


def test_a_possible_knockout_widens_the_round_robin_answer():
    history = seq(5, 2, 7, 3, 8, 6, 4)
    r = predict(7, 1, ALL, history, falls=1, health=hp(ALL))
    assert r["certain"] is False and r["basis"] == "cycle+recent"
    assert r["candidates"] == [2, 3, 5, 7]       # the round's 5, and whoever the re-pairing allows


# ---- someone is out: recent opponents are not met again ----

def test_five_or_more_alive_exclude_the_last_three_opponents():
    places = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7}
    r = predict(9, 1, places, seq(5, 2, 7, 3, 8, 6, 4, 5, 2), falls=0)
    assert r["candidates"] == [3, 6, 7] and r["basis"] == "recent"  # not 4, 5, 2 (turns 7-9)


def test_four_alive_exclude_two_three_alive_one():
    four = {1: 1, 2: 2, 3: 3, 4: 4}
    r = predict(10, 1, four, seq(5, 2, 7, 3, 8, 6, 4, 5, 3, 2), falls=0)
    assert r["candidates"] == [4] and r["certain"] is False
    three = {1: 1, 2: 2, 3: 3}
    r = predict(10, 1, three, seq(5, 2, 7, 3, 8, 6, 4, 5, 3, 2), falls=0)
    assert r["candidates"] == [3] and r["certain"] is False


def test_excluding_recent_opponents_never_makes_a_prediction_certain():
    # Review case: 5 alive, local 40, P2 45, P3-P5 20; the last three opponents were P2, P3, P4; turn 12.
    places = {2: 1, 1: 2, 3: 3, 4: 4, 5: 5}
    health = {1: 40, 2: 45, 3: 20, 4: 20, 5: 20}
    history = seq(6, 7, 8, 2, 3, 4, 5, 6, 7, 2, 3, 4)
    falls = could_fall(12, health, 1)
    r = predict(12, 1, places, history, falls, health)
    assert falls == 0 and r["candidates"] == [5] and r["ghost_possible"] is False
    assert r["certain"] is False and r["basis"] == "recent"


def test_certain_only_from_the_round_robin_or_the_last_two():
    assert predict(6, 1, ALL, seq(5, 2, 7, 3, 8, 6), falls=0)["certain"] is True
    assert predict(7, 1, ALL, seq(5, 2, 7, 3, 8, 6, 4), falls=0)["certain"] is True
    assert predict(12, 1, {1: 1, 4: 2}, seq(*range(2, 9), 2, 3, 4, 5, 4), falls=0)["certain"] is True


def test_two_alive_the_other_one_is_certain():
    r = predict(12, 1, {1: 1, 4: 2}, seq(*range(2, 9), 2, 3, 4, 5, 4), falls=0)
    assert r == {"turn": 13, "certain": True, "candidates": [4], "ghost_possible": False, "basis": "last_two"}


def test_exclusion_is_relaxed_until_someone_is_left(monkeypatch):
    # The table never excludes everyone by itself; were it to, fewer recent turns are excluded.
    monkeypatch.setattr(pairing, "_exclusion", lambda alive: 3)
    r = predict(5, 1, {1: 1, 2: 2, 3: 3}, {3: (8, True), 4: (2, False), 5: (3, False)}, falls=0)
    assert r["candidates"] == [2]                # 3 and 2 are the last two: only the last one stays out
    assert r["certain"] is False                 # a relaxed exclusion is no certainty either


def test_ghost_opponents_are_dead_and_never_candidates():
    places = {1: 7, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6}
    r = predict(9, 1, places, seq(5, 2, 7, 3, 8, 6, 4, 2, 8, ghosts=(9,)), falls=0)
    assert 8 not in r["candidates"]
    assert r["ghost_possible"] is False          # this turn's opponent is the ghost: not again next turn


# ---- the ghost ----

def test_ghost_needs_an_odd_count_the_last_three_and_no_recent_ghost():
    seven = {1: 7, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6}   # local player last
    history = seq(5, 2, 7, 3, 8, 6, 4, 5, 2)
    assert predict(9, 1, seven, history, falls=0)["ghost_possible"] is True
    six = {1: 6, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}
    assert predict(9, 1, six, history, falls=0)["ghost_possible"] is False      # even
    top = {1: 1, 2: 7, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6}
    assert predict(9, 1, top, history, falls=0)["ghost_possible"] is False      # not in the last three
    history[8] = (8, True)                                                     # ghost last turn
    assert predict(9, 1, seven, history, falls=0)["ghost_possible"] is False
    history[8] = (5, False)
    history[7] = (8, True)                                                     # three turns ago: allowed again
    assert predict(9, 1, seven, history, falls=0)["ghost_possible"] is True


def test_pending_combat_counts_both_parities():
    six = {1: 6, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}
    history = seq(5, 2, 7, 3, 8, 6, 4, 5, 2)
    assert predict(9, 1, six, history, falls=1)["ghost_possible"] is True    # 6 now, maybe 5 after
    assert predict(9, 1, six, history, falls=0)["ghost_possible"] is False


def test_ghost_by_health_the_local_player_can_still_drop_into_the_last_three():
    seven = {1: 3, 2: 1, 3: 2, 4: 4, 5: 5, 6: 6, 7: 7}     # local player third from the top
    history = seq(5, 2, 7, 3, 8, 6, 4, 5, 2)
    health = {1: 20, 2: 40, 3: 30, 4: 19, 5: 18, 6: 17, 7: 16}
    assert predict(9, 1, seven, history, falls=0, health=health)["ghost_possible"] is True   # 20 - 15 < 16
    health = {1: 40, 2: 45, 3: 42, 4: 20, 5: 18, 6: 17, 7: 16}
    assert predict(9, 1, seven, history, falls=0, health=health)["ghost_possible"] is False  # 25 > all four
    # but if this turn's combat can knock out two of those below, the local player may be third from last
    assert predict(9, 1, seven, history, falls=2, health=health)["ghost_possible"] is True


def test_certain_is_never_claimed_when_a_ghost_is_possible():
    r = predict(11, 1, {1: 3, 2: 1, 3: 2}, seq(5, 2, 7, 3, 8, 6, 4, 5, 2, 8, 3), falls=0)
    assert r["candidates"] == [2] and r["ghost_possible"] is True and r["certain"] is False


# ---- damage cap ----

def test_damage_cap_and_who_could_fall():
    assert [damage_cap(t, 8) for t in (1, 3, 4, 7, 8, 14)] == [5, 5, 10, 10, 15, 15]
    assert damage_cap(9, 4) is None
    assert could_fall(8, {1: 30, 2: 15, 3: 16, 4: 2, 5: 40}) == 2
    assert could_fall(2, {1: 30, 2: 40, 3: 50, 4: 60, 5: 6}) == 0
    assert could_fall(2, {1: 30, 2: 6}) == 2      # no cap with 4 or fewer alive
    assert could_fall(12, {1: 30, 2: 40, 3: 50, 4: 60}) == 4


def test_could_fall_leaves_out_the_local_player_and_counts_health_equal_to_the_cap():
    # turn 8 with 6 alive: cap 15
    health = {1: 3, 2: 15, 3: 16, 4: 40, 5: 40, 6: 40}
    assert could_fall(8, health, 1) == 1          # P2 at exactly 15 can fall, P3 at 16 cannot; P1 is local
    assert could_fall(8, health) == 2
    assert could_fall(4, {1: 50, 2: 10, 3: 11, 4: 40, 5: 40}, 1) == 1   # cap 10 on turn 4
    assert could_fall(12, {1: 1, 2: 40, 3: 50, 4: 60}, 1) == 3          # no cap: all but the local player


# ---- no answer ----

@pytest.mark.parametrize("args", [
    (0, 1, ALL, {}),                       # before turn 1
    (3, 1, ALL, seq(5, 2)),                # this turn's opponent not announced yet
    (3, 9, ALL, seq(5, 2, 7)),             # local player not alive
    (3, 1, {1: 1}, seq(5, 2, 7)),          # alone
    ("3", 1, ALL, seq(5, 2, 7)),           # not a turn
])
def test_no_prediction(args):
    assert predict(*args) is None


def test_later_turns_in_the_history_are_ignored():
    history = seq(5, 2, 7)
    history[4] = (3, False)                # logged during this turn's combat: not on screen yet
    assert predict(3, 1, ALL, history, falls=0)["candidates"] == [3, 4, 6, 8]


# ---- back-test on the archived solo games (skipped without them) ----

@pytest.fixture(scope="module")
def archived():
    if not pairing_backtest.ARCHIVE.is_dir():
        pytest.skip("no archived games on this machine")
    games = pairing_backtest.archived_solo_games()
    if not games:
        pytest.skip("no archived solo games on this machine")
    return games


# 154 predictions on the 15 archived solo games when this was written: far fewer means the prediction
# went missing (None) where it should not.
MIN_PREDICTIONS = 145


def _misses(entries):
    """(not excused, excused) as readable lines: game stamp and turn."""
    plain = [f"{n} 第 {t} 回合 预测 {nn} 实际 {a}" for n, t, nn, a, ex in entries if not ex]
    excused = [f"{n} 第 {t} 回合（有人中途离开对局，豁免）" for n, t, nn, a, ex in entries if ex]
    return plain, excused


def test_backtest_predicts_nearly_every_turn(archived):
    for which in ("first", "last"):
        assert pairing_backtest.score(archived, which)["made"] >= MIN_PREDICTIONS


def test_backtest_certain_predictions_all_hit(archived):
    for which in ("first", "last"):
        r = pairing_backtest.score(archived, which)
        assert r["certain"] > 0
        # The only misses allowed: a player left the game (conceded) after the prediction was first
        # shown, and the leaver or the re-pairing for fewer players is what changed the answer.
        plain, excused = _misses(r["certain_miss"])
        assert plain == [], f"确定预测未命中：{plain}；豁免：{excused}"
        assert len(excused) <= 1, excused
    assert pairing_backtest.score(archived, "last")["certain_miss"] == []


def test_backtest_actual_opponent_is_always_a_candidate_or_a_flagged_ghost(archived):
    for which in ("first", "last"):
        r = pairing_backtest.score(archived, which)
        plain, excused = _misses(r["outside"])
        assert plain == [], f"实际对手不在候选里：{plain}；豁免：{excused}"
        assert r["ghost_missed"] == []
        assert r["ghosts"] > 0 and r["ghost_possible_hit"] == r["ghosts"]


def test_backtest_no_combat_went_above_the_damage_cap(archived):
    capped = sum(g["capped_combats"] for g in archived.values())
    over = [(name, *c) for name, g in archived.items() for c in g["over_cap"]]
    assert capped > 100
    assert over == [], f"掉血超过伤害上限（游戏可能改了规则）：{over}"


def test_four_alive_this_turns_opponent_is_not_the_one_after():
    # Four alive, nothing caps the damage, so the combat may leave four, three or two. Whatever it leaves,
    # this turn's opponent (2) is not next: with two left it is the one of the others who lived.
    places = {1: 2, 2: 1, 3: 3, 4: 4}
    history = {t: (2, False) for t in range(1, 11)}
    history.update({9: (3, False), 10: (4, False), 11: (2, False)})
    r = predict(11, 1, places, history, falls=3, health={1: 10, 2: 30, 3: 20, 4: 12})
    assert r["candidates"] == [3, 4] and r["certain"] is False


def test_three_alive_this_turns_opponent_may_be_the_last_one():
    # Three alive: the third fights the ghost and may fall, leaving this turn's opponent.
    places = {1: 2, 2: 1, 3: 3}
    history = {t: (3, False) for t in range(1, 12)}
    history[12] = (2, False)
    r = predict(12, 1, places, history, falls=2, health={1: 10, 2: 30, 3: 5})
    assert 2 in r["candidates"] and 3 in r["candidates"]
