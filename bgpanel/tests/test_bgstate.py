import json
from pathlib import Path

import pytest
from bgpanel.bgstate import BGTracker

P = "D 00:00:10.0000000 GameState.DebugPrintPower() - "
G = "D 00:00:10.0000000 GameState.DebugPrintGame() - "


def run(real_log, name, stop_after=None):
    t = BGTracker(); snaps = []
    for i, line in enumerate(real_log(name).open(encoding="utf-8")):
        if t.feed_line(line.rstrip("\n")): snaps.append(t.snapshot())
        if stop_after and i >= stop_after: break
    return t, snaps

def oracle(real_log, name):
    return json.loads(real_log(name).read_text(encoding="utf-8"))[0]

def test_lobby_has_eight_players_with_heroes(real_log):
    t, _ = run(real_log, "b253216_solo.log"); o = oracle(real_log, "b253216_solo.json")
    s = t.snapshot()
    assert sorted(p["player_id"] for p in s["players"]) == list(range(1, 9))
    assert {p["player_id"]: p["hero"] for p in s["players"]} == \
           {p["player_id"]: p["hero"] for p in o["lobby"]}
    assert s["local_player_id"] == o["local_player_id"] == 7
    assert [p for p in s["players"] if p["is_local"]][0]["player_id"] == 7

def test_final_places_match_oracle(real_log):
    t, _ = run(real_log, "b253216_solo.log"); o = oracle(real_log, "b253216_solo.json")
    assert {p["player_id"]: p["place"] for p in t.snapshot()["players"]} == \
           {p["player_id"]: p["final_place"] for p in o["lobby"]}

def test_triple_history_matches_oracle(real_log):
    t, _ = run(real_log, "b253216_solo.log"); o = oracle(real_log, "b253216_solo.json")
    got = {p["player_id"]: p["triple_history"] for p in t.snapshot()["players"]}
    assert got == {p["player_id"]: p["triples"] for p in o["lobby"]}

def test_opponent_boards_match_oracle_each_round(real_log):
    _, snaps = run(real_log, "b253216_solo.log"); o = oracle(real_log, "b253216_solo.json")
    for rnd in o["rounds"]:
        opp = [e for e in rnd["entries"] if e["side"] == "opponent"][0]
        seen = [p["last_board"] for s in snaps for p in s["players"]
                if p["player_id"] == opp["player_id"] and p["last_board"]
                and p["last_board"]["turn"] == rnd["number"]]
        assert seen, f"round {rnd['number']} board missing"
        assert seen[-1]["minions"] == opp["board"]

def test_tier_history_is_monotonic_and_real_time(real_log):
    t, snaps = run(real_log, "b254477_solo.log")
    for p in t.snapshot()["players"]:
        tiers = [h["tier"] for h in p["tier_history"]]
        assert tiers == sorted(set(tiers)) and all(2 <= x <= 7 for x in tiers)
        turns = [h["turn"] for h in p["tier_history"]]
        assert turns == sorted(turns)
    # 至少有一个对手的升本出现在招募阶段的快照里，而不是等到战斗
    assert any(s["phase"] == "recruit" and any(
        p["tier"] >= 2 and not p["is_local"] for p in s["players"]) for s in snaps)

def test_record_not_updated_until_back_in_recruit(real_log):
    _, snaps = run(real_log, "b253216_solo.log")
    total = lambda s: sum(sum(p["record"].values()) for p in s["players"])
    for a, b in zip(snaps, snaps[1:]):
        if total(b) > total(a):
            # 唯一例外：终局时（in_game 变为假）计入最后一场战斗
            assert b["phase"] == "recruit" or (a["in_game"] and not b["in_game"])

def test_every_round_result_is_recorded_including_the_last(real_log):
    t, snaps = run(real_log, "b253216_solo.log"); o = oracle(real_log, "b253216_solo.json")
    players = t.snapshot()["players"]
    assert sum(sum(p["record"].values()) for p in players) == len(o["rounds"])
    # 按记录增长的先后还原每一回合的对手与结果
    seen, got = {}, []
    for s in snaps:
        for p in s["players"]:
            for k, v in p["record"].items():
                if v > seen.get((p["player_id"], k), 0):
                    got.append((p["player_id"], k)); seen[(p["player_id"], k)] = v
    name = {"won": "won", "lost": "lost", "tie": "tied", "tied": "tied"}
    assert got == [(r["opponents"][0], name[r["result"]]) for r in o["rounds"]]

def test_record_totals_match_oracle_results(real_log):
    t, _ = run(real_log, "b253216_solo.log"); o = oracle(real_log, "b253216_solo.json")
    won = sum(p["record"]["won"] for p in t.snapshot()["players"])
    assert won == sum(1 for r in o["rounds"] if r["result"] == "won")


# ---- synthetic games built from raw log lines (same format as the real samples) ----

def _entity_lines(tier2=1):
    """GameEntity, local Player (PlayerID=1), placeholder Player (PlayerID=9), two lobby heroes."""
    return [
        P + "    GameEntity EntityID=1",
        P + "        tag=CARDTYPE value=GAME",
        P + "    Player EntityID=2 PlayerID=1 GameAccountId=[hi=1 lo=1]",
        P + "        tag=CARDTYPE value=PLAYER",
        P + "        tag=PLAYER_ID value=1",
        P + "        tag=HERO_ENTITY value=10",
        P + "    Player EntityID=3 PlayerID=9 GameAccountId=[hi=0 lo=0]",
        P + "        tag=CARDTYPE value=PLAYER",
        P + "        tag=PLAYER_ID value=9",
        P + "        tag=BACON_DUMMY_PLAYER value=1",
        P + "FULL_ENTITY - Creating ID=10 CardID=HERO_LOCAL",
        P + "    tag=CONTROLLER value=1",
        P + "    tag=CARDTYPE value=HERO",
        P + "    tag=PLAYER_ID value=1",
        P + "    tag=HEALTH value=30",
        P + "    tag=ZONE value=PLAY",
        P + "FULL_ENTITY - Creating ID=11 CardID=HERO_OTHER",
        P + "    tag=CONTROLLER value=9",
        P + "    tag=CARDTYPE value=HERO",
        P + "    tag=PLAYER_ID value=2",
        P + "    tag=HEALTH value=30",
        P + "    tag=ZONE value=SETASIDE",
        P + f"    tag=PLAYER_TECH_LEVEL value={tier2}",
    ]

def create_game_lines():
    return [P + "CREATE_GAME"] + _entity_lines() + [
        G + "PlayerID=1, PlayerName=Me",
        G + "PlayerID=9, PlayerName=Opponent1",
    ]

def reemit_all_entities_lines():
    return _entity_lines(tier2=2) + [P + "BLOCK_END"]

def _turn(n):
    return P + f"TAG_CHANGE Entity=GameEntity tag=TURN value={n} "

def mini_game(tier_up=None, opponent_is_ghost=False, play_one_combat=False, next_opponent=None):
    lines = create_game_lines() + [_turn(1)]
    if next_opponent is not None:
        lines.append(P + f"TAG_CHANGE Entity=10 tag=NEXT_OPPONENT_PLAYER_ID value={next_opponent} ")
    if play_one_combat:
        lines += [
            _turn(2),
            P + "TAG_CHANGE Entity=Opponent3 tag=BACON_CURRENT_COMBAT_PLAYER_ID value=2 ",
            P + "FULL_ENTITY - Creating ID=20 CardID=HERO_OTHER",
            P + "    tag=CONTROLLER value=9",
            P + "    tag=CARDTYPE value=HERO",
            P + "    tag=HEALTH value=30",
            P + "    tag=ZONE value=PLAY",
            P + f"    tag=BACON_IS_KEL_THUZAD value={1 if opponent_is_ghost else 0}",
            P + "TAG_CHANGE Entity=20 tag=PLAYER_ID value=2 ",
            P + "TAG_CHANGE Entity=20 tag=COPIED_FROM_ENTITY_ID value=11 ",
            P + "TAG_CHANGE Entity=Opponent3 tag=HERO_ENTITY value=20 ",
            P + "FULL_ENTITY - Creating ID=21 CardID=MINION_A",
            P + "    tag=CONTROLLER value=9",
            P + "    tag=CARDTYPE value=MINION",
            P + "    tag=ATK value=2",
            P + "    tag=HEALTH value=3",
            P + "    tag=ZONE value=PLAY",
            P + "    tag=ZONE_POSITION value=1",
            P + "    tag=TAUNT value=1",
            P + "BLOCK_START BlockType=ATTACK Entity=21 EffectCardId=System.Collections.Generic.List`1[System.String] EffectIndex=0 Target=0 SubOption=-1 ",
            P + "BLOCK_END",
            _turn(3),
        ]
    if tier_up:
        last = max(tier_up.values())
        for raw in range(2 if not play_one_combat else 4, 2 * last):
            lines.append(_turn(raw))
        for pid, turn in tier_up.items():
            lines.append(P + f"TAG_CHANGE Entity={10 if pid == 1 else 11} tag=PLAYER_TECH_LEVEL value=2 ")
    t = BGTracker()
    for line in lines:
        t.feed_line(line)
    return t

def test_mini_game_tier_up_lands_on_its_turn():
    t = mini_game(tier_up={2: 2})
    s = t.snapshot()
    assert s["turn"] == 2 and s["phase"] == "recruit" and s["in_game"] is True
    assert s["local_player_id"] == 1
    assert [p["tier_history"] for p in s["players"]] == [[], [{"tier": 2, "turn": 2}]]

def test_reconnect_reemitting_entities_keeps_history():
    t = mini_game(tier_up={2: 2})            # 玩家 2 在第 2 回合升到 2 本
    before = t.snapshot()
    for line in reemit_all_entities_lines(): # 同一批 FULL_ENTITY 再来一遍，不带 CREATE_GAME
        t.feed_line(line)
    after = t.snapshot()
    assert len(after["players"]) == len(before["players"])
    assert after["players"][1]["tier_history"] == [{"tier": 2, "turn": 2}]

def test_second_game_in_same_log_starts_clean():
    t = mini_game(tier_up={2: 2})
    for line in create_game_lines(): t.feed_line(line)
    s = t.snapshot()
    assert s["game_index"] == 2
    assert all(p["tier_history"] == [] and p["last_board"] is None for p in s["players"])

def test_ghost_opponent_is_flagged():
    t = mini_game(opponent_is_ghost=True, play_one_combat=True)
    assert [p for p in t.snapshot()["players"] if p["player_id"] == 2][0]["last_board"]["ghost"] is True

def test_one_combat_captures_board_and_record():
    t = mini_game(play_one_combat=True)
    opp = [p for p in t.snapshot()["players"] if p["player_id"] == 2][0]
    assert opp["last_board"]["ghost"] is False and opp["last_board"]["turn"] == 1
    assert opp["last_board"]["minions"] == [{"card_id": "MINION_A", "atk": 2, "health": 3,
                                             "golden": False, "keywords": ["taunt"], "position": 1}]
    assert opp["record"] == {"won": 0, "lost": 0, "tied": 1}

def test_resilient_is_a_keyword_of_a_board_minion(monkeypatch):
    # 实战（20261216 一局）：强化机器人给了对手随从"坚韧"，日志里的标签是 KEYWORD_RESILIENT
    feed = BGTracker.feed_line
    def with_resilient(self, line):
        feed(self, line)
        if line.rstrip().endswith("tag=TAUNT value=1"):
            feed(self, P + "    tag=KEYWORD_RESILIENT value=1")
    monkeypatch.setattr(BGTracker, "feed_line", with_resilient)
    t = mini_game(play_one_combat=True)
    opp = [p for p in t.snapshot()["players"] if p["player_id"] == 2][0]
    assert opp["last_board"]["minions"][0]["keywords"] == ["taunt", "resilient"]

def test_next_opponent_follows_tag():
    t = mini_game(next_opponent=2)           # 本地英雄上 NEXT_OPPONENT_PLAYER_ID 变为 2
    assert t.snapshot()["next_opponent_id"] == 2

def test_unparseable_lines_do_not_raise():
    t = BGTracker()
    for line in ["\x00\x00", "D 00:00:01.0 GameState.DebugPrintPower() - TAG_CHANGE Entity= tag= value="]:
        t.feed_line(line)
    assert t.snapshot()["in_game"] is False

def test_game_end_keeps_players(real_log):
    t, _ = run(real_log, "b253216_solo.log")
    s = t.snapshot()
    assert s["in_game"] is False and len(s["players"]) == 8

def test_handler_exception_becomes_problem_and_processing_continues():
    t = BGTracker()
    def boom(event): raise RuntimeError("boom")
    t._store.apply = boom
    for _ in range(30):
        assert t.feed_line(P + "TAG_CHANGE Entity=GameEntity tag=TURN value=1 ") in (True, False)
    s = t.snapshot()
    assert len(s["problems"]) == 1 and "00:00:10" in s["problems"][0]
    assert "TAG_CHANGE" not in s["problems"][0]


# ---- result gate: hold back combat outcomes until the animation has played ----

TL = "D 00:00:10.0000000 PowerTaskList.DebugPrintPower() -     "

def _tl_turn(n):
    return TL + f"TAG_CHANGE Entity=GameEntity tag=TURN value={n} "

def _feed(t, lines):
    for line in lines:
        t.feed_line(line)
    return t

def _combat_start():
    """GameState TURN=2, opponent 2 identified."""
    return [_turn(2), P + "TAG_CHANGE Entity=Opponent3 tag=BACON_CURRENT_COMBAT_PLAYER_ID value=2 "]

def _local_hit(damage, place=2):
    return [P + f"TAG_CHANGE Entity=10 tag=DAMAGE value={damage} ",
            P + f"TAG_CHANGE Entity=10 tag=PLAYER_LEADERBOARD_PLACE value={place} ",
            P + "TAG_CHANGE Entity=10 tag=ARMOR value=0 "]

def _sensitive(s, pid=1):
    p = [p for p in s["players"] if p["player_id"] == pid][0]
    return {k: p[k] for k in ("health", "armor", "dead", "place")}

def _records(s):
    return {p["player_id"]: p["record"] for p in s["players"]}

def _start(with_tasklist):
    lines = create_game_lines() + [P + "TAG_CHANGE Entity=10 tag=ARMOR value=5 ", _turn(1)]
    if with_tasklist:
        lines += [TL + "CREATE_GAME", _tl_turn(1)]
    return _feed(BGTracker(), lines)

def test_tasklist_gate_holds_results_until_tasklist_shows_recruit():
    t = _start(with_tasklist=True)
    before = t.snapshot()
    _feed(t, _combat_start() + _local_hit(5) + [_turn(3)])
    s = t.snapshot()
    # GameState 已回到第 2 回合招募，但动画仍在第 1 回合战斗：阶段与回合跟随闸门
    assert s["phase"] == "combat" and s["turn"] == 1 and s["result_gate"] == "tasklist"
    assert _sensitive(s) == _sensitive(before) == {"health": 30, "armor": 5, "dead": False, "place": 0}
    assert _records(s) == _records(before)
    t.feed_line(_tl_turn(2))                 # 动画仍在战斗回合
    assert _sensitive(t.snapshot()) == _sensitive(before)
    assert t.feed_line(_tl_turn(3)) is True
    s = t.snapshot()
    assert _sensitive(s) == {"health": 25, "armor": 0, "dead": False, "place": 2}
    assert _records(s)[2] == {"won": 0, "lost": 1, "tied": 0}

def test_tasklist_gate_releases_final_combat_on_tasklist_complete():
    t = _start(with_tasklist=True)
    _feed(t, _combat_start() + _local_hit(30, place=8)
          + [P + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE ", _tl_turn(2)])
    s = t.snapshot()
    assert s["in_game"] is True                    # 最后一场战斗动画未完，不显示"对局已结束"
    assert _sensitive(s) == {"health": 30, "armor": 5, "dead": False, "place": 0}
    assert _records(s)[2] == {"won": 0, "lost": 0, "tied": 0}
    t.feed_line(TL + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE ")
    s = t.snapshot()
    assert s["in_game"] is False
    assert _sensitive(s) == {"health": 0, "armor": 0, "dead": True, "place": 8}
    assert _records(s)[2] == {"won": 0, "lost": 1, "tied": 0}

def test_dead_turn_is_the_combat_turn_and_is_held_back_with_the_result():
    t = _start(with_tasklist=True)
    assert [p["dead_turn"] for p in t.snapshot()["players"]] == [None] * len(t.snapshot()["players"])
    _feed(t, _combat_start() + _local_hit(30, place=8) + [_turn(3)])
    me = [p for p in t.snapshot()["players"] if p["player_id"] == 1][0]
    assert me["dead"] is False and me["dead_turn"] is None      # 动画还没放完，不提前透露
    t.feed_line(_tl_turn(3))
    me = [p for p in t.snapshot()["players"] if p["player_id"] == 1][0]
    assert me["dead"] is True and me["dead_turn"] == 1          # 第 1 回合的战斗里被淘汰
    _feed(t, [_turn(4), _turn(5)])
    me = [p for p in t.snapshot()["players"] if p["player_id"] == 1][0]
    assert me["dead_turn"] == 1                                 # 之后回合推进也不变

def test_without_tasklist_results_release_when_gamestate_is_back_in_recruit():
    t = _start(with_tasklist=False)
    _feed(t, _combat_start() + _local_hit(5))
    s = t.snapshot()
    assert s["phase"] == "combat" and s["result_gate"] == "gamestate"
    assert _sensitive(s) == {"health": 30, "armor": 5, "dead": False, "place": 0}
    t.feed_line(_turn(3))
    s = t.snapshot()
    assert _sensitive(s) == {"health": 25, "armor": 0, "dead": False, "place": 2}
    assert _records(s)[2] == {"won": 0, "lost": 1, "tied": 0}

def test_real_sample_runs_with_gamestate_gate(real_log):
    t, _ = run(real_log, "b253216_solo.log")
    assert t.snapshot()["result_gate"] == "gamestate"


# ---- reconnect resync ----

def test_reconnect_into_recruit_closes_open_combat_and_releases_freeze():
    t = _start(with_tasklist=True)
    _feed(t, _combat_start() + _local_hit(5))
    _feed(t, [P + "    GameEntity EntityID=1",
              P + "        tag=CARDTYPE value=GAME",
              P + "        tag=TURN value=5",
              P + "BLOCK_END"])
    s = t.snapshot()
    assert s["phase"] == "recruit" and s["turn"] == 3
    assert "第 1 回合的战斗因重连未能判定结果" in s["problems"]
    assert _records(s)[2] == {"won": 0, "lost": 0, "tied": 0}
    assert _sensitive(s)["health"] == 25          # freeze released: current values

def test_new_combat_over_open_combat_is_reported():
    t = _start(with_tasklist=False)
    _feed(t, _combat_start() + [_turn(4)])
    s = t.snapshot()
    assert "第 1 回合的战斗因重连未能判定结果" in s["problems"]
    assert sum(sum(r.values()) for r in _records(s).values()) == 0

def test_reconnect_keeps_captured_board_of_closed_combat():
    t = mini_game(play_one_combat=False)
    _feed(t, _combat_start() + [
        P + "FULL_ENTITY - Creating ID=21 CardID=MINION_A",
        P + "    tag=CONTROLLER value=9",
        P + "    tag=CARDTYPE value=MINION",
        P + "    tag=ZONE value=PLAY",
        P + "    tag=ZONE_POSITION value=1",
        P + "BLOCK_START BlockType=ATTACK Entity=21 EffectCardId=x EffectIndex=0 Target=0 SubOption=-1 ",
        _turn(4)])
    opp = [p for p in t.snapshot()["players"] if p["player_id"] == 2][0]
    assert opp["last_board"]["turn"] == 1 and opp["last_board"]["minions"][0]["card_id"] == "MINION_A"

def test_reemitted_lobby_hero_with_higher_tier_updates_history():
    t = mini_game(tier_up={2: 2})
    _feed(t, _entity_lines(tier2=3) + [P + "BLOCK_END"])
    p2 = t.snapshot()["players"][1]
    assert p2["tier"] == 3 and p2["tier_history"] == [{"tier": 2, "turn": 2}, {"tier": 3, "turn": 2}]

def test_reemitted_local_player_with_higher_tier_and_triples_updates_history():
    t = mini_game(tier_up={2: 2})
    _feed(t, [P + "    Player EntityID=2 PlayerID=1 GameAccountId=[hi=1 lo=1]",
              P + "        tag=PLAYER_TECH_LEVEL value=2",
              P + "        tag=PLAYER_TRIPLES value=1",
              P + "BLOCK_END"])
    p1 = t.snapshot()["players"][0]
    assert p1["tier_history"] == [{"tier": 2, "turn": 2}]
    assert p1["triple_history"] == [{"count": 1, "turn": 2}]

def test_create_game_clears_problems():
    t = _start(with_tasklist=False)
    _feed(t, _combat_start() + [_turn(4)])
    assert t.snapshot()["problems"]
    _feed(t, create_game_lines())
    assert t.snapshot()["problems"] == []


def test_gate_ignores_non_ascii_tasklist_turn():
    t = _start(with_tasklist=True)
    _feed(t, _combat_start() + _local_hit(5) + [_turn(3)])
    assert t.feed_line(TL + "TAG_CHANGE Entity=GameEntity tag=TURN value=³ ") is False
    assert _sensitive(t.snapshot())["health"] == 30


# ---- what the header shows follows the gate too ----

_GS_COMPLETE = P + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE "
_TL_COMPLETE = TL + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE "

def _next_opp(pid):
    return P + f"TAG_CHANGE Entity=10 tag=NEXT_OPPONENT_PLAYER_ID value={pid} "

def test_in_game_stays_true_until_final_combat_is_shown():
    t = _start(with_tasklist=True)
    _feed(t, _combat_start() + _local_hit(30, place=8) + [_GS_COMPLETE])
    assert t.in_game is False                      # the tracker knows the game is over
    assert t.snapshot()["in_game"] is True         # the page does not, yet
    t.feed_line(_tl_turn(2))
    assert t.snapshot()["in_game"] is True
    assert t.feed_line(_TL_COMPLETE) is True
    s = t.snapshot()
    assert s["in_game"] is False and _sensitive(s)["dead"] is True

def test_in_game_without_tasklist_ends_with_gamestate():
    t = _start(with_tasklist=False)
    _feed(t, _combat_start() + _local_hit(30, place=8) + [_GS_COMPLETE])
    assert t.snapshot()["in_game"] is False

def test_phase_and_turn_stay_on_combat_until_tasklist_shows_it_over():
    t = _start(with_tasklist=True)
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("recruit", 1)
    _feed(t, _combat_start())
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("combat", 1)
    _feed(t, _local_hit(5) + [_turn(3)])              # GameState already in turn 2 recruit
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("combat", 1)
    t.feed_line(_tl_turn(2))
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("combat", 1)
    t.feed_line(_tl_turn(3))
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("recruit", 2)
    _feed(t, [_turn(4)])                               # next combat
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("combat", 2)

def test_phase_and_turn_follow_gamestate_without_tasklist():
    t = _start(with_tasklist=False)
    _feed(t, _combat_start())
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("combat", 1)
    _feed(t, [_turn(3)])
    s = t.snapshot(); assert (s["phase"], s["turn"]) == ("recruit", 2)

def test_next_opponent_changes_only_when_combat_is_shown_over():
    t = _start(with_tasklist=True)
    _feed(t, [_next_opp(2)] + _combat_start() + [_next_opp(3)])
    assert t.snapshot()["next_opponent_id"] == 2
    _feed(t, [_turn(3)])
    assert t.snapshot()["next_opponent_id"] == 2
    t.feed_line(_tl_turn(3))
    assert t.snapshot()["next_opponent_id"] == 3

def test_next_opponent_without_tasklist_changes_back_in_recruit():
    t = _start(with_tasklist=False)
    _feed(t, [_next_opp(2)] + _combat_start() + [_next_opp(3)])
    assert t.snapshot()["next_opponent_id"] == 2
    _feed(t, [_turn(3)])
    assert t.snapshot()["next_opponent_id"] == 3


# ---- PowerTaskList state belongs to one game ----

def test_late_tasklist_lines_of_previous_game_do_not_release_new_game():
    t = _start(with_tasklist=True)
    _feed(t, create_game_lines())                    # game 2 starts in GameState
    _feed(t, [_tl_turn(30), _TL_COMPLETE])           # game 1 still playing out
    assert t.snapshot()["result_gate"] == "gamestate"
    _feed(t, [TL + "CREATE_GAME", _turn(1), _tl_turn(1)]
          + _combat_start() + _local_hit(5) + [_turn(3)])
    s = t.snapshot()
    assert s["result_gate"] == "tasklist" and s["phase"] == "combat"
    assert _sensitive(s)["health"] == 30
    t.feed_line(_tl_turn(3))
    assert _sensitive(t.snapshot())["health"] == 25

def test_stale_tasklist_lines_alone_keep_gamestate_mode():
    t = _feed(BGTracker(), create_game_lines() + [_tl_turn(9), _turn(1)])
    _feed(t, _combat_start() + _local_hit(5) + [_turn(3)])
    s = t.snapshot()
    assert s["result_gate"] == "gamestate" and _sensitive(s)["health"] == 25

def test_tasklist_create_game_after_first_freeze_waits_for_tasklist():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1)] + _combat_start() + _local_hit(5))
    assert t.snapshot()["result_gate"] == "gamestate"
    t.feed_line(TL + "CREATE_GAME")                  # tasklist stream reaches the new game late
    t.feed_line(_turn(3))
    s = t.snapshot()
    assert s["result_gate"] == "tasklist" and _sensitive(s)["health"] == 30
    _feed(t, [_tl_turn(1), _tl_turn(2)])
    assert _sensitive(t.snapshot())["health"] == 30
    t.feed_line(_tl_turn(3))
    assert _sensitive(t.snapshot())["health"] == 25

def test_tasklist_create_game_after_gamestate_left_combat_changes_nothing_shown():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1)] + _combat_start() + _local_hit(5)
              + [_turn(3)])
    assert _sensitive(t.snapshot())["health"] == 25  # released by the GameState rule
    t.feed_line(TL + "CREATE_GAME")
    s = t.snapshot()
    assert s["phase"] == "recruit" and _sensitive(s)["health"] == 25


def test_hand_cards_are_counted_but_never_named(real_log):
    # Only what the player can see: the number of cards in hand, not which ones.
    _, snaps = run(real_log, "b253216_solo.log")
    boards = [p["last_board"] for s in snaps for p in s["players"] if p["last_board"]]
    assert boards and any(b["hand_count"] for b in boards)
    assert all(b["hand_known"] == [] for b in boards)


# ---- opponent board: captured when the combat has been set up (GameEntity tag 3533 1 -> 0) ----

def _setup(value, name="3533"):
    return P + f"    TAG_CHANGE Entity=GameEntity tag={name} value={value} "

def _minion(eid, card, atk, health, pos):
    return [P + f"FULL_ENTITY - Creating ID={eid} CardID={card}",
            P + "    tag=CONTROLLER value=9",
            P + "    tag=CARDTYPE value=MINION",
            P + f"    tag=ATK value={atk}",
            P + f"    tag=HEALTH value={health}",
            P + "    tag=ZONE value=PLAY",
            P + f"    tag=ZONE_POSITION value={pos}"]

_ATTACK = P + "BLOCK_START BlockType=ATTACK Entity=21 EffectCardId=x EffectIndex=0 Target=0 SubOption=-1 "

def _opp_board(t, pid=2):
    return [p for p in t.snapshot()["players"] if p["player_id"] == pid][0]["last_board"]

def _combat_game(lines):
    return _feed(BGTracker(), create_game_lines() + [_turn(1)] + _combat_start() + lines)

def test_board_is_captured_when_combat_setup_ends():
    t = _combat_game(_minion(21, "MINION_A", 2, 3, 1) + [_setup(1), _setup(0)])
    board = _opp_board(t)
    assert board is not None and board["turn"] == 1
    assert [(m["card_id"], m["atk"], m["health"]) for m in board["minions"]] == [("MINION_A", 2, 3)]
    # start-of-combat effects change stats and summon; then the first attack and the end
    _feed(t, [P + "    TAG_CHANGE Entity=21 tag=ATK value=10 "]
          + _minion(22, "SUMMONED", 1, 1, 2) + [_ATTACK, P + "BLOCK_END", _turn(3)])
    assert _opp_board(t) == board

def test_combat_setup_signal_by_name_is_recognised():
    t = _combat_game(_minion(21, "MINION_A", 2, 3, 1)
                     + [_setup(1, "IGNORE_MODIFIER_HERO_POWER_CHECK"),
                        _setup(0, "IGNORE_MODIFIER_HERO_POWER_CHECK"),
                        P + "    TAG_CHANGE Entity=21 tag=ATK value=10 ", _ATTACK])
    assert _opp_board(t)["minions"][0]["atk"] == 2

def test_without_setup_signal_first_attack_still_captures():
    t = _combat_game(_minion(21, "MINION_A", 2, 3, 1)
                     + [P + "    TAG_CHANGE Entity=21 tag=ATK value=4 ", _ATTACK,
                        P + "    TAG_CHANGE Entity=21 tag=ATK value=10 ", _turn(3)])
    assert _opp_board(t)["minions"][0]["atk"] == 4

def test_setup_signal_with_empty_board_leaves_capture_to_first_attack():
    t = _combat_game([_setup(1), _setup(0)])
    assert _opp_board(t) is None
    _feed(t, _minion(21, "MINION_A", 2, 3, 1) + [_ATTACK])
    assert [m["card_id"] for m in _opp_board(t)["minions"]] == ["MINION_A"]

def test_setup_signal_with_unknown_opponent_leaves_capture_to_first_attack():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _turn(2)]
              + _minion(21, "MINION_A", 2, 3, 1) + [_setup(1), _setup(0)])
    assert t.snapshot()["problems"] == []
    _feed(t, [P + "TAG_CHANGE Entity=Opponent3 tag=BACON_CURRENT_COMBAT_PLAYER_ID value=2 ", _ATTACK])
    assert _opp_board(t)["minions"][0]["card_id"] == "MINION_A"

def test_setup_signal_going_up_does_not_capture():
    t = _combat_game(_minion(21, "MINION_A", 2, 3, 1) + [_setup(0), _setup(1)])
    assert _opp_board(t) is None

def test_board_records_tier_and_triples_at_capture_time():
    t = _combat_game([P + "TAG_CHANGE Entity=11 tag=PLAYER_TECH_LEVEL value=3 ",
                      P + "TAG_CHANGE Entity=11 tag=PLAYER_TRIPLES value=1 "]
                     + _minion(21, "MINION_A", 2, 3, 1) + [_setup(1), _setup(0)])
    _feed(t, [_turn(3), P + "TAG_CHANGE Entity=11 tag=PLAYER_TECH_LEVEL value=4 ",
              P + "TAG_CHANGE Entity=11 tag=PLAYER_TRIPLES value=2 "])
    board = _opp_board(t)
    assert (board["tier"], board["triples"]) == (3, 1)
    p2 = [p for p in t.snapshot()["players"] if p["player_id"] == 2][0]
    assert (p2["tier"], p2["triples"]) == (4, 2)

def test_fallback_board_also_records_tier_and_triples():
    t = mini_game(play_one_combat=True)
    board = _opp_board(t)
    assert (board["tier"], board["triples"]) == (1, 0)


_ARCHIVE = Path.home() / "Library" / "Application Support" / "bgpanel" / "games"
_REPLAY_LOGS = sorted(Path(__file__).parent.joinpath("fixtures", "real").glob("*.log")) + \
               sorted(_ARCHIVE.glob("*.log"))

@pytest.mark.parametrize("path", _REPLAY_LOGS or [None], ids=lambda p: p.name if p else "none")
def test_real_logs_capture_one_board_per_combat_on_its_turn(path):
    if path is None or not path.exists():
        pytest.skip("no real log available")
    t = BGTracker()
    captured = []
    # a combat nobody attacked in (实战：双方或一方空场) is only captured when it is over, at the line that
    # opens the next turn: by then the live turn is one on
    finishing = [0]
    real_finish = t._finish_combat
    def finish():
        finishing[0] = 1
        try:
            real_finish()
        finally:
            finishing[0] = 0
    t._finish_combat = finish
    real_capture = t._capture
    def capture(minions, hand_count, hand_known):
        captured.append((t._combat.turn, t._bg_turn() - finishing[0], len(minions)))
        real_capture(minions, hand_count, hand_known)
    t._capture = capture
    real_take = t._take_board   # duos: one board per player who came on
    def take(side, pid, at_attack, first):
        board = real_take(side, pid, at_attack, first)
        if board is not None:
            captured.append(((t._combat.turn, pid), t._bg_turn() - finishing[0], len(board["minions"])))
        return board
    t._take_board = take
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            t.feed_line(line.rstrip("\n"))
    assert captured
    turns = [c[0] for c in captured]
    assert len(turns) == len(set(turns))                  # never captured twice in one combat (for one player)
    assert all((combat_turn if isinstance(combat_turn, int) else combat_turn[0]) == live_turn
               for combat_turn, live_turn, _ in captured)
    assert all(n <= 7 for _, _, n in captured)


# ---- hero choices (the MULLIGAN choice of the local player) ----

CHO = "D 00:00:10.0000000 GameState.DebugPrintEntityChoices() - "
CHN = "D 00:00:10.0000000 GameState.DebugPrintEntitiesChosen() - "
_PICKS = [(30, "BG_HERO_A", 3), (31, "BG_HERO_B_SKIN_C2", 1), (32, "BG_HERO_C", 4), (33, "BG_HERO_D", 2)]

def _candidate_lines(locked=(30, 32), controller=1, picks=_PICKS):
    lines = []
    for eid, card, pos in picks:
        lines += [P + f"    FULL_ENTITY - Creating ID={eid} CardID={card}",
                  P + f"        tag=CONTROLLER value={controller}",
                  P + "        tag=CARDTYPE value=HERO",
                  P + "        tag=ZONE value=HAND",
                  P + f"        tag=ZONE_POSITION value={pos}"]
    lines += [P + f"    TAG_CHANGE Entity={eid} tag=BACON_LOCKED_MULLIGAN_HERO value=1 " for eid in locked]
    return lines

def _offer_lines(player="Me", choice_type="MULLIGAN", choice_id=1, picks=_PICKS):
    return ([CHO + f"id={choice_id} Player={player} TaskList=7 ChoiceType={choice_type} CountMin=1 CountMax=1",
             CHO + "  Source=GameEntity"] +
            [CHO + f"  Entities[{k}]=[entityName=英雄 {k} id={eid} zone=HAND zonePos={k + 1} cardId={card} player=1]"
             for k, (eid, card, _) in enumerate(picks)])

def _chosen_lines(eid=31, card="BG_HERO_B_SKIN_C2", player="Me", choice_id=1):
    return [CHN + f"id={choice_id} Player={player} EntitiesCount=1",
            CHN + f"  Entities[0]=[entityName=乙 id={eid} zone=HAND zonePos=1 cardId={card} player=1]"]

def _choices(t):
    return t.snapshot()["hero_choices"]

def test_hero_choices_empty_outside_hero_selection():
    t = _feed(BGTracker(), create_game_lines())
    assert _choices(t) == []
    assert BGTracker().snapshot()["hero_choices"] == []

def test_hero_choices_in_screen_order_with_locks_and_skins():
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines())
    assert _choices(t) == []                       # heroes exist, but no choice offered yet
    changed = [t.feed_line(l) for l in _offer_lines()]
    assert any(changed)
    assert _choices(t) == [
        {"card_id": "BG_HERO_B_SKIN_C2", "base_card_id": "BG_HERO_B", "locked": False},
        {"card_id": "BG_HERO_D", "base_card_id": "BG_HERO_D", "locked": False},
        {"card_id": "BG_HERO_A", "base_card_id": "BG_HERO_A", "locked": True},
        {"card_id": "BG_HERO_C", "base_card_id": "BG_HERO_C", "locked": True},
    ]

def test_hero_choices_follow_zone_position_changes():
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines())
    assert t.feed_line(P + "TAG_CHANGE Entity=31 tag=ZONE_POSITION value=4 ") is True
    t.feed_line(P + "TAG_CHANGE Entity=32 tag=ZONE_POSITION value=1 ")
    assert [c["card_id"] for c in _choices(t)] == ["BG_HERO_C", "BG_HERO_D", "BG_HERO_A", "BG_HERO_B_SKIN_C2"]

def test_hero_choice_reroll_replaces_that_slot():
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines())
    changed = [t.feed_line(l) for l in [
        P + "TAG_CHANGE Entity=Me tag=BACON_NUM_PAID_REROLLS_USED value=1 ",
        P + "CHANGE_ENTITY - Updating Entity=[entityName=丁 id=33 zone=HAND zonePos=2 cardId=BG_HERO_D player=1] "
            "CardID=BG_HERO_E_SKIN_A",
        P + "    tag=CARDTYPE value=HERO",
        P + "TAG_CHANGE Entity=33 tag=HAS_ACTIVATE_POWER value=1 "]]
    assert any(changed)
    assert _choices(t)[1] == {"card_id": "BG_HERO_E_SKIN_A", "base_card_id": "BG_HERO_E", "locked": False}
    assert len(_choices(t)) == 4

def test_hero_choices_cleared_once_chosen():
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines())
    assert _feed(t, _chosen_lines()[:1]) and _choices(t) == []
    assert t.feed_line(P + "TAG_CHANGE Entity=31 tag=ZONE_POSITION value=2 ") is False  # no longer watched

def test_hero_choices_cleared_when_the_first_turn_starts_without_a_chosen_line():
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines())
    t.feed_line(_turn(1))
    assert _choices(t) == []

def test_other_players_and_other_choice_types_give_no_hero_choices():
    other = _candidate_lines(controller=9)
    for lines in (_offer_lines(player="Someone Else#42"), _offer_lines(choice_type="GENERAL")):
        t = _feed(BGTracker(), create_game_lines() + other + lines)
        assert _choices(t) == []
    # another player's chosen line does not clear the local player's choice
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines()
              + _chosen_lines(player="Someone Else#42"))
    assert len(_choices(t)) == 4
    # neither does the chosen line of a later, unrelated choice
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines() + _chosen_lines(choice_id=2))
    assert len(_choices(t)) == 4

def test_a_new_game_resets_hero_choices():
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + _offer_lines())
    assert len(_choices(t)) == 4
    t.feed_line(P + "CREATE_GAME")
    assert _choices(t) == []

def test_hero_choices_use_the_logged_card_id_when_the_entity_was_never_defined():
    t = _feed(BGTracker(), create_game_lines() + _offer_lines())   # e.g. log read from the middle
    assert [c["card_id"] for c in _choices(t)] == ["BG_HERO_A", "BG_HERO_B_SKIN_C2", "BG_HERO_C", "BG_HERO_D"]
    assert not any(c["locked"] for c in _choices(t))


_CHOICE_LOGS = sorted(Path(__file__).parent.joinpath("fixtures", "real").glob("*.log")) + \
               sorted(_ARCHIVE.glob("*.log"))

@pytest.mark.parametrize("path", _CHOICE_LOGS or [None], ids=lambda p: p.name if p else "none")
def test_real_logs_offer_hero_choices_that_include_the_final_hero(path):
    if path is None or not path.exists():
        pytest.skip("no real log available")
    if "ChoiceType=MULLIGAN" not in path.read_text(encoding="utf-8", errors="replace"):
        pytest.skip("the log starts after the hero choice (a game joined again after a reconnect)")
    t = BGTracker()
    last_offer: list = []
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if t.feed_line(line.rstrip("\n")):
                choices = t.snapshot()["hero_choices"]
                if choices:
                    last_offer = choices
    assert len(last_offer) == 4
    assert t.snapshot()["hero_choices"] == []
    local = [p for p in t.snapshot()["players"] if p["is_local"]]
    assert local and local[0]["hero"] in {c["card_id"] for c in last_offer}

def test_choice_blocks_without_a_player_name_keep_only_the_local_players_heroes():
    bare = [CHO + "id=1 ChoiceType=MULLIGAN"] + [CHO + f"Entities[{k}]={eid}" for k, (eid, _, _) in enumerate(_PICKS)]
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + bare)
    assert len(_choices(t)) == 4
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines(controller=9) + bare)
    assert _choices(t) == []
    t = _feed(BGTracker(), create_game_lines() + _candidate_lines() + bare + [CHN + "id=1 EntitiesCount=1"])
    assert _choices(t) == []


# ---- the timewarped tavern (a GENERAL choice of the local player while the tavern is open) ----

# (entity id, card id, tavern tier, timewarped?)
_WARPS = [(40, "BG_TW_A", 3, True), (41, "BG_TW_B", 3, True), (42, "BG_PLAIN", 3, False),
          (43, "BG_TW_C", None, True), (44, "BG_TW_D", 3, True)]

def _warp_cards(cards=_WARPS, controller=1):
    lines = []
    for eid, card, tier, warped in cards:
        lines += [P + f"    FULL_ENTITY - Creating ID={eid} CardID={card}",
                  P + f"        tag=CONTROLLER value={controller}",
                  P + "        tag=CARDTYPE value=MINION",
                  P + "        tag=ZONE value=SETASIDE"]
        if tier is not None:
            lines.append(P + f"        tag=TECH_LEVEL value={tier}")
        if warped:
            lines.append(P + "        tag=BACON_TIMEWARPED value=1")
    return lines

def _alt_tavern(value):
    return P + f"    TAG_CHANGE Entity=GameEntity tag=BACON_ALT_TAVERN_IN_PROGRESS value={value} "

def _warp_offer(choice_id=5, cards=_WARPS, player="Me", choice_type="GENERAL"):
    return ([CHO + f"id={choice_id} Player={player} TaskList=9 ChoiceType={choice_type} CountMin=1 CountMax=1",
             CHO + "  Source=[entityName=时空扭曲酒馆系统 id=50 zone=PLAY zonePos=0 cardId=BG34_BlackMarket player=1]"] +
            [CHO + f"  Entities[{k}]=[entityName=牌 {k} id={eid} zone=SETASIDE zonePos=0 cardId={card} player=1]"
             for k, (eid, card, _, _) in enumerate(cards)])

def _warp_chosen(eid, card, choice_id=5, player="Me"):
    return [CHN + f"id={choice_id} Player={player} EntitiesCount=1",
            CHN + f"  Entities[0]=[entityName=牌 id={eid} zone=SETASIDE zonePos=0 cardId={card} player=1]"]

def _in_tavern(cards=_WARPS):
    return create_game_lines() + [_turn(11), _alt_tavern(1)] + _warp_cards(cards)

def _offers(t):
    return t.snapshot()["timewarp_offers"]

def test_timewarp_offers_empty_outside_the_timewarped_tavern():
    assert BGTracker().snapshot()["timewarp_offers"] == []
    t = _feed(BGTracker(), create_game_lines() + [_turn(11)] + _warp_cards())
    assert _offers(t) == []
    t = _feed(t, _warp_offer())                         # a GENERAL choice while the tavern is closed
    assert _offers(t) == []

def test_timewarp_offers_list_the_timewarped_cards_in_screen_order():
    t = _feed(BGTracker(), _in_tavern())
    assert _offers(t) == []                             # cards made, nothing offered yet
    changed = [t.feed_line(l) for l in _warp_offer()]
    assert any(changed)
    assert _offers(t) == [{"card_id": "BG_TW_A", "tier": 3}, {"card_id": "BG_TW_B", "tier": 3},
                          {"card_id": "BG_TW_C", "tier": None}, {"card_id": "BG_TW_D", "tier": 3}]

def test_timewarp_offers_wait_until_the_last_combat_has_been_shown():
    lines = (create_game_lines() + [TL + "CREATE_GAME", _turn(10), _tl_turn(10), _turn(11), _alt_tavern(1)]
             + _warp_cards() + _warp_offer())
    t = _feed(BGTracker(), lines)
    snap = t.snapshot()
    assert snap["phase"] == "combat" and snap["turn"] == 5     # the result gate still shows turn 5's combat
    assert snap["timewarp_offers"] == []                       # 战斗动画还没放完，不提前亮出时空扭曲牌
    assert t.feed_line(_tl_turn(11)) is True                   # 动画放完，进入第 6 回合招募
    snap = t.snapshot()
    assert snap["phase"] == "recruit" and snap["turn"] == 6
    assert len(snap["timewarp_offers"]) == 4

def test_a_bought_card_leaves_the_list_and_a_later_offer_of_cards_left_does_not_shrink_it():
    t = _feed(BGTracker(), _in_tavern() + _warp_offer())
    assert _feed(t, _warp_chosen(41, "BG_TW_B"))
    assert [o["card_id"] for o in _offers(t)] == ["BG_TW_A", "BG_TW_C", "BG_TW_D"]
    rest = [w for w in _WARPS if w[0] != 41]
    t = _feed(t, _warp_offer(choice_id=6, cards=rest[2:]))     # only what is still affordable
    assert [o["card_id"] for o in _offers(t)] == ["BG_TW_A", "BG_TW_C", "BG_TW_D"]

# Two 1-coin cards (70, 71) and three 2-coin cards (72-74); 2 coins to spend.
_SHOP = [(70, "BG_ONE_A", 3, True), (71, "BG_ONE_B", 3, True), (72, "BG_TWO_A", 3, True),
         (73, "BG_TWO_B", 3, True), (74, "BG_TWO_C", 3, True)]

def _shop_entry(cards):
    return create_game_lines() + [_turn(11), _alt_tavern(1)] + _warp_cards(cards) + _warp_offer(5, cards)

def test_the_shown_cards_do_not_depend_on_the_order_they_are_bought_in():
    # one 1-coin card, then (one coin left) the other 1-coin card
    a = _feed(BGTracker(), _shop_entry(_SHOP) + _warp_chosen(70, "BG_ONE_A")
              + _warp_offer(6, [_SHOP[1]]))
    # the same, but the game offers the cards left in another order
    b = _feed(BGTracker(), _shop_entry(_SHOP) + _warp_chosen(70, "BG_ONE_A")
              + _warp_offer(6, [_SHOP[1], _SHOP[4]]))
    assert _offers(a) == _offers(b)
    assert [o["card_id"] for o in _offers(a)] == ["BG_ONE_B", "BG_TWO_A", "BG_TWO_B", "BG_TWO_C"]
    # a 2-coin card first: no coins left, no further offer
    c = _feed(BGTracker(), _shop_entry(_SHOP) + _warp_chosen(72, "BG_TWO_A"))
    assert [o["card_id"] for o in _offers(c)] == ["BG_ONE_A", "BG_ONE_B", "BG_TWO_B", "BG_TWO_C"]
    # both 1-coin cards bought, in either order: the same three cards left
    d = _feed(BGTracker(), _shop_entry(_SHOP) + _warp_chosen(70, "BG_ONE_A") + _warp_offer(6, [_SHOP[1]])
              + _warp_chosen(71, "BG_ONE_B", choice_id=6))
    e = _feed(BGTracker(), _shop_entry(_SHOP) + _warp_chosen(71, "BG_ONE_B") + _warp_offer(6, [_SHOP[0]])
              + _warp_chosen(70, "BG_ONE_A", choice_id=6))
    assert _offers(d) == _offers(e)
    assert [o["card_id"] for o in _offers(d)] == ["BG_TWO_A", "BG_TWO_B", "BG_TWO_C"]

def test_an_offer_with_a_card_not_in_the_list_replaces_it():
    fresh = [(60, "BG_TW_X", 5, True), (61, "BG_TW_Y", 5, True)]
    t = _feed(BGTracker(), _in_tavern() + _warp_offer() + _warp_cards(fresh) + _warp_offer(choice_id=7, cards=fresh))
    assert _offers(t) == [{"card_id": "BG_TW_X", "tier": 5}, {"card_id": "BG_TW_Y", "tier": 5}]
    mixed = [_WARPS[0], (62, "BG_TW_Z", 5, True)]               # one old card, one new: a refresh
    t = _feed(BGTracker(), _in_tavern() + _warp_offer() + _warp_cards(mixed[1:]) + _warp_offer(choice_id=8, cards=mixed))
    assert [o["card_id"] for o in _offers(t)] == ["BG_TW_A", "BG_TW_Z"]

def test_an_offer_without_timewarped_cards_is_ignored():
    discover = [(80, "BG_PLAIN_X", 2, False), (81, "BG_PLAIN_Y", 2, False)]
    t = _feed(BGTracker(), _in_tavern() + _warp_offer() + _warp_cards(discover) + _warp_offer(choice_id=9, cards=discover))
    assert len(_offers(t)) == 4
    t = _feed(t, _warp_chosen(80, "BG_PLAIN_X", choice_id=9))
    assert len(_offers(t)) == 4

def test_buying_every_card_leaves_the_list_empty():
    two = [_WARPS[0], _WARPS[1]]
    t = _feed(BGTracker(), _in_tavern() + _warp_offer(cards=two) + _warp_chosen(40, "BG_TW_A")
              + _warp_offer(6, [_WARPS[1]]) + _warp_chosen(41, "BG_TW_B", choice_id=6))
    assert _offers(t) == []

def test_leaving_the_timewarped_tavern_clears_the_list():
    t = _feed(BGTracker(), _in_tavern() + _warp_offer())
    assert t.feed_line(_alt_tavern(0)) is True
    assert _offers(t) == []
    t = _feed(t, [_alt_tavern(1)])                      # a later visit shows only what it offers
    assert _offers(t) == []

def test_the_next_turn_clears_the_list():
    t = _feed(BGTracker(), _in_tavern() + _warp_offer() + [_turn(12)])
    assert _offers(t) == []

def test_a_new_game_resets_the_timewarp_offers():
    t = _feed(BGTracker(), _in_tavern() + _warp_offer())
    t.feed_line(P + "CREATE_GAME")
    assert _offers(t) == []

def test_other_players_choices_and_other_choice_types_give_no_timewarp_offers():
    for lines in (_warp_offer(player="Someone Else#42"), _warp_offer(choice_type="MULLIGAN")):
        t = _feed(BGTracker(), _in_tavern() + lines)
        assert _offers(t) == []
    t = _feed(BGTracker(), _in_tavern() + _warp_offer() + _warp_chosen(41, "BG_TW_B", player="Someone Else#42"))
    assert len(_offers(t)) == 4
    bare = [CHO + "id=5 ChoiceType=GENERAL"] + [CHO + f"Entities[{k}]={w[0]}" for k, w in enumerate(_WARPS)]
    t = _feed(BGTracker(), create_game_lines() + [_turn(11), _alt_tavern(1)] + _warp_cards(controller=9) + bare)
    assert _offers(t) == []

def test_a_card_losing_its_timewarp_tag_leaves_the_list():
    t = _feed(BGTracker(), _in_tavern() + _warp_offer())
    assert t.feed_line(P + "TAG_CHANGE Entity=40 tag=BACON_TIMEWARPED value=0 ") is True
    assert [o["card_id"] for o in _offers(t)] == ["BG_TW_B", "BG_TW_C", "BG_TW_D"]


def _zh_cards():
    from bgpanel.carddb import DEFAULT_PATH, CardDB
    return CardDB.from_file(DEFAULT_PATH) if DEFAULT_PATH.is_file() else None

_TIMEWARP_LOGS = sorted(_ARCHIVE.glob("*.log"))

@pytest.mark.parametrize("path", _TIMEWARP_LOGS or [None], ids=lambda p: p.name if p else "none")
def test_real_logs_show_timewarp_offers_after_turn_six(path):
    if path is None or not path.exists():
        pytest.skip("no archived log available")
    cards = _zh_cards()
    t = BGTracker()
    seen, first_turn, last_turn = [], None, 0
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if t.feed_line(line.rstrip("\n")):
                snap = t.snapshot()
                if snap["phase"] == "recruit":   # the turn on screen: offers wait for the combat before it
                    first_turn = first_turn or snap["turn"]
                    last_turn = max(last_turn, snap["turn"])
                if snap["timewarp_offers"]:
                    seen.append(snap["timewarp_offers"])
    if last_turn < 6:
        pytest.skip("the log ends before turn 6's recruit was on screen")
    if first_turn > 9 or (first_turn > 6 and last_turn < 9):
        pytest.skip("a log that starts after a reconnect, with neither Timewarp turn (6 and 9) in it")
    if first_turn == 9 and not seen:
        pytest.skip("a log that starts after a reconnect in the middle of turn 9")
    assert seen
    assert all(1 <= len(offers) <= 7 for offers in seen)
    assert all(o["tier"] in (None, 1, 2, 3, 4, 5, 6, 7) for offers in seen for o in offers)
    if cards is not None:
        missing = {o["card_id"] for offers in seen for o in offers if not cards.has(o["card_id"])}
        assert not missing


# ---- duos: game mode, teammate, and the local tier while the teammate fights ----

def _game_type(value):
    return G + f"GameType={value}"

def _duo_start(teammate=2):
    return create_game_lines() + [_game_type("GT_BATTLEGROUNDS_DUO"),
                                  P + f"TAG_CHANGE Entity=Me tag=BACON_DUO_TEAMMATE_PLAYER_ID value={teammate} ",
                                  _turn(1)]

def _teammate_fights(tier, triples=None, copy_id=30):
    """One combat in which the teammate (player 2) fights from the local side: the local Player entity is
    pointed at a copy of the teammate's hero and carries the teammate's tier, then is put back."""
    lines = [_turn(2),
             P + "TAG_CHANGE Entity=Me tag=PLAYER_TECH_LEVEL value=0 ",
             P + f"FULL_ENTITY - Creating ID={copy_id} CardID=HERO_OTHER",
             P + "    tag=CONTROLLER value=1",
             P + "    tag=CARDTYPE value=HERO",
             P + "    tag=PLAYER_ID value=2",
             P + "    tag=ZONE value=SETASIDE",
             P + f"TAG_CHANGE Entity=Me tag=HERO_ENTITY value={copy_id} ",
             P + f"TAG_CHANGE Entity=Me tag=PLAYER_TECH_LEVEL value={tier} "]
    if triples is not None:
        lines.append(P + f"TAG_CHANGE Entity=Me tag=PLAYER_TRIPLES value={triples} ")
    lines += [P + "TAG_CHANGE Entity=Me tag=PLAYER_TECH_LEVEL value=0 ",
              P + "TAG_CHANGE Entity=Me tag=HERO_ENTITY value=10 ",
              P + "TAG_CHANGE Entity=Me tag=PLAYER_TECH_LEVEL value=1 "]
    if triples is not None:
        lines.append(P + "TAG_CHANGE Entity=Me tag=PLAYER_TRIPLES value=0 ")
    return lines + [_turn(3)]

def _local(s):
    return [p for p in s["players"] if p["is_local"]][0]

def test_mode_is_solo_before_any_game_and_without_a_game_type_line():
    assert BGTracker().snapshot()["mode"] == "solo"
    assert _feed(BGTracker(), create_game_lines()).snapshot()["mode"] == "solo"

def test_mode_follows_the_game_type_line():
    assert _feed(BGTracker(), create_game_lines() + [_game_type("GT_BATTLEGROUNDS")]).snapshot()["mode"] == "solo"
    t = BGTracker()
    _feed(t, create_game_lines())
    assert t.feed_line(_game_type("GT_BATTLEGROUNDS_DUO")) is True
    assert t.snapshot()["mode"] == "duo"

def test_friendly_and_vs_ai_duos_count_as_duos():
    for value in ("GT_BATTLEGROUNDS_DUO_FRIENDLY", "GT_BATTLEGROUNDS_DUO_VS_AI", "GT_BATTLEGROUNDS_DUO_1_PLAYER_VS_AI"):
        t = _feed(BGTracker(), create_game_lines() + [_game_type(value)])
        assert t.snapshot()["mode"] == "duo", value
    for value in ("GT_BATTLEGROUNDS_FRIENDLY", "GT_BATTLEGROUNDS_AI_VS_AI", "GT_RANKED"):
        t = _feed(BGTracker(), create_game_lines() + [_game_type(value)])
        assert t.snapshot()["mode"] == "solo", value

def test_in_solo_a_tier_change_on_the_player_entity_during_combat_still_counts():
    # the duos filter must not touch solo games, whatever a future effect writes during a combat turn
    t = _feed(BGTracker(), create_game_lines() + [_game_type("GT_BATTLEGROUNDS"), _turn(1), _turn(2)])
    _feed(t, [P + "TAG_CHANGE Entity=Me tag=PLAYER_TECH_LEVEL value=2 "])
    me = [p for p in t.snapshot()["players"] if p["is_local"]][0]
    assert me["tier"] == 2 and [h["tier"] for h in me["tier_history"]] == [2]

def test_a_new_game_resets_the_mode_and_the_teammate():
    t = _feed(BGTracker(), _duo_start())
    _feed(t, create_game_lines())
    s = t.snapshot()
    assert s["mode"] == "solo" and not any(p["is_teammate"] for p in s["players"])

def test_teammate_is_flagged_from_the_local_player_entity():
    s = _feed(BGTracker(), _duo_start(teammate=2)).snapshot()
    assert {p["player_id"]: p["is_teammate"] for p in s["players"]} == {1: False, 2: True}
    s = _feed(BGTracker(), create_game_lines() + [_turn(1)]).snapshot()
    assert not any(p["is_teammate"] for p in s["players"])

def test_teammate_tier_written_on_the_local_player_during_combat_is_not_a_tier_up():
    t = _feed(BGTracker(), _duo_start() + _teammate_fights(tier=3, triples=2))
    me = _local(t.snapshot())
    assert me["tier"] == 1 and me["tier_history"] == []
    assert me["triples"] == 0 and me["triple_history"] == []

def test_own_tier_up_in_recruit_is_still_recorded_in_duos():
    t = _feed(BGTracker(), _duo_start() + _teammate_fights(tier=3) + [
        P + "TAG_CHANGE Entity=Me tag=PLAYER_TECH_LEVEL value=2 ",
        P + "TAG_CHANGE Entity=10 tag=PLAYER_TECH_LEVEL value=2 "] + _teammate_fights(tier=4, copy_id=31))
    me = _local(t.snapshot())
    assert me["tier"] == 2 and me["tier_history"] == [{"tier": 2, "turn": 2}]


# Archived games (file names only; the logs hold real player names). Duos: the local player's own tier-ups
# and triples as the log shows them on the local hero entity. Solo: exactly what the tracker gave before
# the duo changes.
_LOCAL_PROGRESS = {
    "20261205-215738": ("solo", [(2, 2)], []),
    "20261205-222301": ("solo", [(2, 2), (3, 3), (4, 6), (5, 8), (6, 10)], []),
    "20261206-124359": ("solo", [(2, 3), (3, 6), (4, 7), (5, 9)], [(1, 6)]),
    "20261206-132507": ("solo", [(2, 2), (3, 5), (4, 6), (5, 9)], [(1, 7)]),
    "20261206-134215": ("solo", [(2, 4), (3, 6), (4, 7), (5, 9)], [(1, 7)]),
    "20261206-135835": ("solo", [(2, 1), (3, 4), (4, 5), (5, 7), (6, 9)], [(1, 11), (2, 12)]),
    "20261206-142413": ("solo", [(2, 3), (3, 5), (4, 7), (5, 9)], [(1, 8), (2, 11)]),
    "20261206-145623": ("solo", [(2, 2), (3, 3), (4, 7), (5, 8), (6, 9)], [(1, 11)]),
    "20261206-151854": ("solo", [(2, 2), (3, 6), (4, 7), (5, 9)], [(1, 7), (2, 9)]),
    "20261206-154812": ("duo", [(2, 5), (3, 7), (4, 10)], []),
    "20261206-162217": ("duo", [(2, 2), (3, 3), (4, 6), (5, 9), (6, 11)], [(1, 7), (2, 9), (3, 13), (4, 14)]),
    "20261206-170050": ("duo", [(2, 2), (3, 5), (4, 7), (5, 9)], []),
    "20261206-173147": ("duo", [(2, 3), (3, 6), (4, 8)], [(1, 6)]),
    "20261206-175749": ("duo", [(2, 2), (3, 3), (4, 6), (5, 9), (6, 10)], [(1, 6)]),
    "20261206-201425": ("solo", [(2, 2), (3, 3), (4, 6), (5, 7), (6, 8)], [(1, 11)]),
    "20261206-204011": ("solo", [(2, 2), (3, 4), (4, 5), (5, 7), (6, 9)], [(1, 4), (2, 7), (3, 12)]),
    "20261206-211343": ("solo", [(2, 2), (3, 3), (4, 5), (5, 7)], []),
    "20261206-213315": ("solo", [(2, 2), (3, 4), (4, 6), (5, 9), (6, 11)], []),
    "20261206-220026": ("solo", [(2, 2), (3, 6), (4, 6), (5, 8), (6, 9)], [(1, 7)]),
    "20261206-222248": ("solo", [(2, 2), (3, 5), (4, 7), (5, 8), (6, 8)],
                        [(1, 8), (2, 9), (3, 10), (4, 12), (5, 13), (6, 13)]),
}

def _archived(prefix):
    found = sorted(_ARCHIVE.glob(prefix + "*.log"))
    return found[0] if found else None

@pytest.mark.parametrize("prefix", sorted(_LOCAL_PROGRESS))
def test_archived_games_mode_and_local_tier_curve(prefix):
    path = _archived(prefix)
    if path is None:
        pytest.skip("archived game not on this machine")
    mode, tiers, triples = _LOCAL_PROGRESS[prefix]
    t = BGTracker()
    seen_modes = set()
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if t.feed_line(line.rstrip("\n")):
                seen_modes.add(t.snapshot()["mode"])
    s = t.snapshot()
    assert s["mode"] == mode
    me = _local(s)
    assert [(h["tier"], h["turn"]) for h in me["tier_history"]] == tiers
    assert [(h["count"], h["turn"]) for h in me["triple_history"]] == triples
    got = [h["tier"] for h in me["tier_history"]]
    assert got == sorted(set(got))
    if mode == "duo":
        assert [p["player_id"] for p in s["players"] if p["is_teammate"]] != []
        assert not any(p["is_teammate"] and p["is_local"] for p in s["players"])
    else:
        assert not any(p["is_teammate"] for p in s["players"])


# ---- a hero replaced by a new entity (a hero that turns into another hero card) ----

def _replacement(new_id=12, card="HERO_OTHER_t", controller=9, damage=13, place=8, tier=4, zone="SETASIDE",
                 player_id=2):
    """The client's lines for a hero replacement (as in the archived game 20261206-124359, turn 7): the new
    entity comes with the player's place, tier and damage; the old one is removed and cleared."""
    return [P + f"FULL_ENTITY - Creating ID={new_id} CardID={card}",
            P + f"    tag=CONTROLLER value={controller}",
            P + "    tag=CARDTYPE value=HERO",
            P + f"    tag=PLAYER_ID value={player_id}",
            P + "    tag=HEALTH value=30",
            P + f"    tag=DAMAGE value={damage}",
            P + f"    tag=ZONE value={zone}",
            P + f"    tag=PLAYER_LEADERBOARD_PLACE value={place}",
            P + f"    tag=PLAYER_TECH_LEVEL value={tier}",
            P + "    tag=REPLACEMENT_ENTITY value=1",
            P + f"TAG_CHANGE Entity={new_id} tag=COPIED_FROM_ENTITY_ID value=11 ",
            P + "TAG_CHANGE Entity=11 tag=ZONE value=REMOVEDFROMGAME ",
            P + "TAG_CHANGE Entity=11 tag=HEALTH value=0 ",
            P + "TAG_CHANGE Entity=11 tag=DAMAGE value=0 ",
            P + "TAG_CHANGE Entity=11 tag=PLAYER_LEADERBOARD_PLACE value=0 ",
            P + "TAG_CHANGE Entity=11 tag=PLAYER_TECH_LEVEL value=0 "]

def _other(s):
    return [p for p in s["players"] if p["player_id"] == 2][0]

def test_replaced_hero_is_followed_for_health_place_tier_triples_and_death():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), P + "TAG_CHANGE Entity=11 tag=PLAYER_LEADERBOARD_PLACE value=5 ",
                                                  _turn(2), _turn(3)] + _replacement())
    p = _other(t.snapshot())
    assert (p["hero"], p["health"], p["place"], p["dead"]) == ("HERO_OTHER_t", 17, 8, False)
    assert p["tier"] == 4 and p["tier_history"] == [{"tier": 4, "turn": 2}]
    _feed(t, [P + "TAG_CHANGE Entity=12 tag=ARMOR value=3 ", P + "TAG_CHANGE Entity=12 tag=PLAYER_TRIPLES value=1 ",
              P + "TAG_CHANGE Entity=12 tag=PLAYER_LEADERBOARD_PLACE value=7 "])
    p = _other(t.snapshot())
    assert (p["armor"], p["place"], p["triples"]) == (3, 7, 1)
    assert p["triple_history"] == [{"count": 1, "turn": 2}]
    _feed(t, [_turn(4), P + "TAG_CHANGE Entity=12 tag=ARMOR value=0 ", P + "TAG_CHANGE Entity=12 tag=DAMAGE value=30 ",
              _turn(5)])
    p = _other(t.snapshot())
    assert (p["health"], p["dead"], p["dead_turn"]) == (0, True, 2)

def test_replacement_during_a_combat_waits_for_the_result_gate():
    t = _start(with_tasklist=True)
    _feed(t, [P + "TAG_CHANGE Entity=11 tag=PLAYER_LEADERBOARD_PLACE value=5 ", TL + "TAG_CHANGE Entity=11 tag=X value=1 "])
    _feed(t, _combat_start() + _replacement(damage=20) + [_turn(3)])
    p = _other(t.snapshot())
    assert (p["hero"], p["health"], p["place"]) == ("HERO_OTHER_t", 30, 5)    # values frozen at the start of the combat
    t.feed_line(_tl_turn(3))
    p = _other(t.snapshot())
    assert (p["health"], p["place"], p["dead"]) == (10, 8, False)

def test_copies_with_another_controller_or_without_a_place_are_not_followed():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1)] + _replacement(controller=4)
              + _replacement(new_id=13, place=0)[:-6]
              + _replacement(new_id=14, zone="REMOVEDFROMGAME")[:-6])
    p = _other(t.snapshot())
    assert p["hero"] == "HERO_OTHER" and p["dead"] is False

def test_the_copy_made_when_a_player_is_knocked_out_is_not_followed():
    # Older clients copy a knocked-out player's hero, place and all; the dead hero keeps the final place.
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _turn(2), P + "TAG_CHANGE Entity=11 tag=DAMAGE value=33 "]
              + _replacement(damage=0, place=7)[:-6] + [P + "TAG_CHANGE Entity=11 tag=PLAYER_LEADERBOARD_PLACE value=8 ",
                                                         P + "TAG_CHANGE Entity=11 tag=ZONE value=GRAVEYARD ", _turn(3)])
    p = _other(t.snapshot())
    assert (p["hero"], p["dead"], p["place"]) == ("HERO_OTHER", True, 8)

def test_replaced_local_hero_stays_the_local_player():
    lines = create_game_lines() + [_turn(1)] + _replacement(new_id=12, card="HERO_LOCAL_t", controller=1, player_id=1)
    lines = [line.replace("Entity=11 ", "Entity=10 ").replace("value=11 ", "value=10 ") for line in lines]
    t = _feed(BGTracker(), lines + [P + "TAG_CHANGE Entity=Me tag=HERO_ENTITY value=12 "])
    s = t.snapshot()
    me = _local(s)
    assert s["local_player_id"] == 1 and me["hero"] == "HERO_LOCAL_t" and me["health"] == 17
    assert [p["player_id"] for p in s["players"]] == [1, 2]

def test_archived_game_with_a_replaced_hero():
    path = _archived("20261206-124359")
    if path is None:
        pytest.skip("archived game not on this machine")
    t = BGTracker()
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            t.feed_line(line.rstrip("\n"))
    p = _other(t.snapshot())
    # Before the fix: hero TB_BaconShop_HERO_59, health 30, place 0 and alive to the end of the log.
    assert (p["hero"], p["dead"], p["dead_turn"], p["place"]) == ("TB_BaconShop_HERO_59t", True, 10, 6)
    assert [h["tier"] for h in p["tier_history"]] == [2, 3, 4, 5, 6]


# ---- the local player's opponents and the next-next prediction ----

def _announce(pid, entity=10):
    return P + f"TAG_CHANGE Entity={entity} tag=NEXT_OPPONENT_PLAYER_ID value={pid} "

def test_next_next_is_none_until_this_turns_opponent_is_announced():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1)])
    assert t.snapshot()["next_next"] is None
    t.feed_line(_announce(2))
    assert t.snapshot()["next_next"] == {"turn": 2, "certain": True, "candidates": [2], "ghost_possible": False,
                                         "basis": "last_two"}
    assert t._opponents == {1: (2, False)}

def test_next_opponent_logged_during_the_combat_is_held_until_the_combat_is_shown():
    t = _start(with_tasklist=True)
    _feed(t, [_announce(2), TL + "TAG_CHANGE Entity=GameEntity tag=X value=1 "])
    assert t.snapshot()["next_next"]["turn"] == 2
    _feed(t, _combat_start() + [_announce(2), _turn(3)])
    assert t._opponents == {1: (2, False), 2: (2, False)}       # logged in the combat of turn 1: for turn 2
    s = t.snapshot()
    assert s["turn"] == 1 and s["next_next"]["turn"] == 2       # still turn 1 on screen
    t.feed_line(_tl_turn(3))
    assert t.snapshot()["next_next"]["turn"] == 3

def test_ghost_flag_on_the_local_player_marks_that_turns_opponent():
    odd = P + "TAG_CHANGE Entity=Me tag=BACON_ODD_PLAYER_OUT value={} "
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _announce(2), odd.format(1)])
    assert t._opponents == {1: (2, True)}
    # still set from turn 1 when turn 2's opponent is announced: not a ghost for turn 2
    _feed(t, [_turn(2), _announce(2), _turn(3), odd.format(0)])
    assert t._opponents == {1: (2, True), 2: (2, False)}

def test_an_opponent_already_out_is_a_ghost():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _turn(2), P + "TAG_CHANGE Entity=11 tag=DAMAGE value=30 ",
                                                  _announce(2), _turn(3)])
    assert t._opponents == {2: (2, True)}

def test_next_next_off_in_duos_after_the_game_and_reset_by_a_new_game():
    t = _feed(BGTracker(), _duo_start() + [_announce(2)])
    assert t.snapshot()["next_next"] is None
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _announce(2)])
    assert t.snapshot()["next_next"] is not None
    _feed(t, create_game_lines())
    assert t.snapshot()["next_next"] is None and t._opponents == {}
    _feed(t, [_turn(1), _announce(2), P + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE "])
    assert t.snapshot()["in_game"] is False and t.snapshot()["next_next"] is None

def test_next_next_is_none_once_the_local_player_is_out():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _announce(2), P + "TAG_CHANGE Entity=10 tag=DAMAGE value=30 "])
    assert t.snapshot()["next_next"] is None

def test_a_failing_prediction_is_reported_once_and_shown_as_none(monkeypatch):
    from bgpanel import pairing
    def boom(*args, **kwargs): raise ValueError("boom")
    monkeypatch.setattr(pairing, "predict", boom)
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _announce(2)])
    s = t.snapshot()
    assert s["next_next"] is None
    assert s["problems"] == ["下下回合对手预测出错（ValueError），本回合不显示预测"]
    assert t.snapshot()["problems"] == s["problems"]          # once per game


# ---- duos, medium tier (task 18): teams, one board per player per setup window, the teammate's board, ----
# ---- the record by team                                                                                ----

def _lobby_hero(eid, pid, team, controller=9):
    return [P + f"FULL_ENTITY - Creating ID={eid} CardID=HERO_{pid}",
            P + f"    tag=CONTROLLER value={controller}",
            P + "    tag=CARDTYPE value=HERO",
            P + f"    tag=PLAYER_ID value={pid}",
            P + "    tag=HEALTH value=30",
            P + "    tag=ZONE value=SETASIDE",
            P + "    tag=PLAYER_LEADERBOARD_PLACE value=1",
            P + f"    tag=BACON_DUO_TEAM_ID value={team}"]

def _duo_lobby():
    """Local player 1 (team 1) with teammate 2; players 3 and 4 in team 2, 5 and 6 in team 3. The local hero
    carries no team (as in the log): the local Player entity does. The local player has one minion on board
    from the recruit phase (entity 40)."""
    return (create_game_lines() + [_game_type("GT_BATTLEGROUNDS_DUO"),
            P + "TAG_CHANGE Entity=Me tag=BACON_DUO_TEAMMATE_PLAYER_ID value=2 ",
            P + "TAG_CHANGE Entity=Me tag=BACON_DUO_TEAM_ID value=1 ",
            P + "TAG_CHANGE Entity=11 tag=BACON_DUO_TEAM_ID value=1 "]
            + _lobby_hero(12, 3, 2) + _lobby_hero(13, 4, 2) + _lobby_hero(14, 5, 3) + _lobby_hero(15, 6, 3)
            + _unit(40, "MY_RECRUIT_MINION", 1, 1, 1, controller=1) + [_turn(1)])

def _unit(eid, card, atk, health, pos, controller=9):
    return [P + f"FULL_ENTITY - Creating ID={eid} CardID={card}",
            P + f"    tag=CONTROLLER value={controller}",
            P + "    tag=CARDTYPE value=MINION",
            P + f"    tag=ATK value={atk}",
            P + f"    tag=HEALTH value={health}",
            P + "    tag=ZONE value=PLAY",
            P + f"    tag=ZONE_POSITION value={pos}"]

def _hand_card(eid, controller=9):
    return [P + f"FULL_ENTITY - Creating ID={eid} CardID=HAND_CARD",
            P + f"    tag=CONTROLLER value={controller}",
            P + "    tag=CARDTYPE value=MINION",
            P + "    tag=ZONE value=HAND"]

def _window(opp=None, own=None, lines=()):
    """One setup window (GameEntity 3533 up, then down): the given lines (minions entering), then the swap
    tags of the sides that change player in it."""
    out = [_setup(1)] + list(lines)
    if opp is not None:
        out.append(P + f"TAG_CHANGE Entity=Opponent3 tag=BACON_CURRENT_COMBAT_PLAYER_ID value={opp} ")
    if own is not None:
        out.append(P + f"TAG_CHANGE Entity=Me tag=BACON_CURRENT_COMBAT_PLAYER_ID value={own} ")
    return out + [_setup(0)]

def _gone(*eids):
    return [P + f"TAG_CHANGE Entity={e} tag=ZONE value=GRAVEYARD " for e in eids]

def _won():
    return [P + "TAG_CHANGE Entity=10 tag=BACON_WON_LAST_COMBAT value=1 "]

def _end_combat(turn_raw):
    return [P + "TAG_CHANGE Entity=Opponent3 tag=BACON_CURRENT_COMBAT_PLAYER_ID value=0 ",
            P + "TAG_CHANGE Entity=Me tag=BACON_CURRENT_COMBAT_PLAYER_ID value=0 ", _turn(turn_raw)]

def _by_id(t):
    return {p["player_id"]: p for p in t.snapshot()["players"]}

def _cards(board):
    return None if board is None else [m["card_id"] for m in board["minions"]]

def test_duo_players_carry_their_team_and_solo_players_none():
    s = _by_id(_feed(BGTracker(), _duo_lobby()))
    assert {pid: p["team_id"] for pid, p in s.items()} == {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3}
    assert all(p["team_id"] is None for p in _feed(BGTracker(), create_game_lines() + [_turn(1)]).snapshot()["players"])

def test_duo_players_say_who_fights_first_next_combat():
    """The tag is on the local Player entity for the local player and on the leaderboard hero for the others,
    and flips every round."""
    t = _feed(BGTracker(), _duo_lobby() + [
        P + "TAG_CHANGE Entity=Me tag=BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT value=1 ",
        P + "TAG_CHANGE Entity=13 tag=BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT value=1 "])
    assert {pid: p["fights_first"] for pid, p in _by_id(t).items()} == {
        1: True, 2: False, 3: False, 4: True, 5: False, 6: False}
    _feed(t, [P + "TAG_CHANGE Entity=Me tag=BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT value=0 ",
              P + "TAG_CHANGE Entity=11 tag=BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT value=1 "])
    assert {pid: p["fights_first"] for pid, p in _by_id(t).items() if pid < 3} == {1: False, 2: True}
    solo = _feed(BGTracker(), create_game_lines() + [_turn(1)]).snapshot()["players"]
    assert all(p["fights_first"] is None for p in solo)

def _two_opponents_combat():
    """Turn 1: opponent 3 and the local player first; the local player wins that pair, opponent 4 comes on and
    beats the local player; the teammate comes on and wins."""
    return ([_turn(2)]
            + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1) + _hand_card(51) + _hand_card(52))
            + [_ATTACK, P + "BLOCK_END"] + _gone(50, 51, 52)
            + _window(opp=4, lines=_unit(53, "OPP4_A", 3, 3, 1) + _unit(54, "OPP4_B", 1, 1, 2) + _hand_card(55))
            + [_ATTACK, P + "BLOCK_END"] + _gone(40)
            + _window(own=2, lines=_unit(56, "MATE_A", 5, 5, 1, controller=1) + _unit(57, "MATE_B", 4, 4, 2, controller=1))
            + [_ATTACK, P + "BLOCK_END"] + _won())

def test_duo_each_opponent_who_fought_gets_the_board_of_their_own_window():
    t = _feed(BGTracker(), _duo_lobby() + _two_opponents_combat())
    s = _by_id(t)
    # while the combat is still being played out only the first pair's boards show: who came on later tells
    # how the first fight went
    assert _cards(s[3]["last_board"]) == ["OPP3_A"] and s[3]["last_board"]["hand_count"] == 2
    assert s[4]["last_board"] is None and s[2]["last_board"] is None
    _feed(t, _end_combat(3))                              # the gate lets the combat through
    s = _by_id(t)
    assert _cards(s[3]["last_board"]) == ["OPP3_A"] and s[3]["last_board"]["hand_count"] == 2
    assert _cards(s[4]["last_board"]) == ["OPP4_A", "OPP4_B"] and s[4]["last_board"]["hand_count"] == 1
    assert s[3]["last_board"]["turn"] == s[4]["last_board"]["turn"] == 1
    assert s[1]["last_board"] is None                     # the local player's own board is never recorded
    assert s[5]["last_board"] is None and s[6]["last_board"] is None
    assert t.snapshot()["problems"] == []

def test_duo_the_teammate_gets_the_board_of_the_window_he_came_on_in_without_the_local_minions():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)]
              + _window(opp=3, own=2, lines=_unit(56, "MATE_A", 5, 5, 1, controller=1) + _hand_card(58, controller=1))
              + [_ATTACK])
    mate = _by_id(t)[2]["last_board"]
    # entity 40 (the local player's recruit minion, still in play) is not the teammate's
    assert _cards(mate) == ["MATE_A"] and mate["turn"] == 1 and mate["ghost"] is False
    assert mate["hand_count"] is None                     # the teammate's hand is not known
    t = _feed(BGTracker(), _duo_lobby() + _two_opponents_combat() + _end_combat(3))
    assert _cards(_by_id(t)[2]["last_board"]) == ["MATE_A", "MATE_B"]

def test_duo_the_teammate_has_no_board_in_a_combat_he_did_not_fight():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1))
              + [_ATTACK] + _gone(50) + _window(opp=4, lines=_unit(53, "OPP4_A", 3, 3, 1)) + [_ATTACK] + _won()
              + _end_combat(3))
    assert _by_id(t)[2]["last_board"] is None

def test_duo_a_window_without_a_swap_tag_is_bonus_damage_and_no_board():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1))
              + [_ATTACK] + _gone(40) + _window(own=2, lines=_unit(56, "MATE_A", 5, 5, 1, controller=1)) + [_ATTACK]
              + _gone(56)
              # opponent 4 never came on: one of his minions is brought on to add its tier to the damage
              + _window(lines=_unit(60, "OPP4_BONUS", 1, 1, 2)) + [_ATTACK] + _end_combat(3))
    s = _by_id(t)
    assert s[4]["last_board"] is None
    assert _cards(s[3]["last_board"]) == ["OPP3_A"]
    assert _cards(s[2]["last_board"]) == ["MATE_A"]

def test_duo_only_one_side_brings_on_its_second_player():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1))
              + [_ATTACK] + _gone(50) + _window(opp=4, lines=_unit(53, "OPP4_A", 3, 3, 1)) + [_ATTACK] + _won()
              + _end_combat(3))
    s = _by_id(t)
    assert (_cards(s[3]["last_board"]), _cards(s[4]["last_board"]), s[2]["last_board"]) == (["OPP3_A"], ["OPP4_A"], None)

def test_duo_empty_board_at_window_end_is_taken_at_the_first_attack_or_left_empty():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1)
              + _unit(50, "SUMMONED_AT_START", 1, 1, 1) + [_ATTACK])
    assert _cards(_by_id(t)[3]["last_board"]) == ["SUMMONED_AT_START"]
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1)
              + _window(opp=4, lines=_unit(53, "OPP4_A", 3, 3, 1)) + [_ATTACK] + _end_combat(3))
    s = _by_id(t)
    assert _cards(s[3]["last_board"]) == [] and _cards(s[4]["last_board"]) == ["OPP4_A"]

def test_duo_a_later_combat_replaces_only_the_boards_of_those_who_fought():
    t = _feed(BGTracker(), _duo_lobby() + _two_opponents_combat() + _gone(53, 54, 56, 57) + _end_combat(3) + [_turn(4)]
              + _window(opp=4, own=1, lines=_unit(70, "OPP4_NEW", 1, 1, 1)) + [_ATTACK] + _won() + _end_combat(5))
    s = _by_id(t)
    assert _cards(s[3]["last_board"]) == ["OPP3_A"] and s[3]["last_board"]["turn"] == 1
    assert _cards(s[4]["last_board"]) == ["OPP4_NEW"] and s[4]["last_board"]["turn"] == 2
    assert _cards(s[2]["last_board"]) == ["MATE_A", "MATE_B"]

def test_duo_record_is_kept_by_team_once_per_combat():
    t = _feed(BGTracker(), _duo_lobby() + _two_opponents_combat() + _end_combat(3))
    s = _by_id(t)
    assert s[3]["record"] == s[4]["record"] == {"won": 1, "lost": 0, "tied": 0}
    assert s[5]["record"] == s[6]["record"] == {"won": 0, "lost": 0, "tied": 0}
    assert s[1]["record"] == s[2]["record"] == {"won": 0, "lost": 0, "tied": 0}
    _feed(t, [_turn(4)] + _window(opp=4, own=2, lines=_unit(70, "OPP4_NEW", 1, 1, 1)) + [_ATTACK]
          + _local_hit(5) + _end_combat(5))
    s = _by_id(t)
    assert s[3]["record"] == s[4]["record"] == {"won": 1, "lost": 1, "tied": 0}

def test_duo_record_waits_for_the_combat_to_be_shown_like_solo():
    t = _feed(BGTracker(), _duo_lobby() + _two_opponents_combat())
    assert _by_id(t)[3]["record"] == {"won": 0, "lost": 0, "tied": 0}
    _feed(t, _end_combat(3))
    assert _by_id(t)[3]["record"]["won"] == 1


# Archived duos games (file names only). Independently of the tracker, the log's own swap tags say who came on
# in each combat: the placeholder's and the local Player entity's BACON_CURRENT_COMBAT_PLAYER_ID written inside
# a setup window. The tracker must give each of them a board of that turn, taken from the board then on screen.
_DUO_ARCHIVES = ["20261206-154812", "20261206-162217", "20261206-170050", "20261206-173147", "20261206-175749"]

@pytest.mark.parametrize("prefix", _DUO_ARCHIVES)
def test_archived_duos_boards_by_window_and_record_by_team(prefix):
    path = _archived(prefix)
    if path is None:
        pytest.skip("archived game not on this machine")
    from bgpanel.entities import EntityStore
    from bgpanel.events import TagChange
    from bgpanel.logparse import LogParser
    parser, store = LogParser(), EntityStore()
    came_on = {}            # combat turn -> {"opp": set of player ids, "own": set of player ids}
    window = [False]
    turn = [0]

    def scan(line):
        for ev in parser.feed(line):
            change = store.apply(ev)
            if not isinstance(ev, TagChange) or change is None:
                continue
            eid, tag, old, new = change
            if eid == store.game_entity_id and tag == "TURN" and new.strip().isdigit():
                turn[0] = int(new)
            elif eid == store.game_entity_id and tag == "3533":
                window[0] = new.strip() == "1"
            elif tag == "BACON_CURRENT_COMBAT_PLAYER_ID" and window[0] and new.strip() not in ("", "0") \
                    and turn[0] % 2 == 0:
                side = "opp" if store.entities[eid].tag("BACON_DUMMY_PLAYER") == 1 else "own"
                came_on.setdefault(turn[0] // 2, {"opp": set(), "own": set()})[side].add(int(new))

    t = BGTracker()
    taken = []              # (turn, player id, side, board entity ids, minions in the board, first new id)
    first_wave = set()      # (turn, player id) taken in a combat's first window
    real_take = t._take_board
    def take(side, pid, at_attack, first):
        board = real_take(side, pid, at_attack, first)
        if board is None:
            return board
        if first:
            first_wave.add((t._combat.turn, pid))
        local, dummy = t._player_entities()
        controller = (dummy if side == "opp" else local).tag("PLAYER_ID")
        on_board = [e.id for e in t._store.entities.values() if e.tag("CONTROLLER") == controller
                    and e.raw("ZONE") == "PLAY" and e.raw("CARDTYPE") == "MINION"]
        taken.append((t._combat.turn, pid, side, on_board, len(board["minions"]), t._combat.first_new_id))
        return board
    t._take_board = take
    mate_boards = set()
    leaks = []
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if "PowerTaskList" not in line:
                scan(line)
            if t.feed_line(line):
                snap = t.snapshot()
                for p in snap["players"]:
                    if p["is_teammate"] and p["last_board"]:
                        mate_boards.add(p["last_board"]["turn"])
                    # while a combat is on screen, only its first pair's boards of that turn may show
                    b = p["last_board"]
                    # (after the last combat is let through the game is over: in_game turns false)
                    if snap["in_game"] and snap["phase"] == "combat" and b and b["turn"] == snap["turn"] \
                            and (b["turn"], p["player_id"]) not in first_wave:
                        leaks.append((snap["turn"], p["player_id"]))
    s = t.snapshot()
    assert s["mode"] == "duo" and came_on
    assert leaks == []
    local = s["local_player_id"]
    mate = [p["player_id"] for p in s["players"] if p["is_teammate"]][0]
    # every opponent who came on got a board of that turn, and nobody else did
    assert {(tn, pid) for tn, pid, side, *_ in taken if side == "opp"} == \
        {(tn, pid) for tn, c in came_on.items() for pid in c["opp"]}
    # the teammate got one exactly in the combats he fought; the local player never
    assert {tn for tn, pid, side, *_ in taken if side == "own"} == {tn for tn, c in came_on.items() if mate in c["own"]}
    assert all(pid == mate for _, pid, side, *_ in taken if side == "own")
    assert all(pid != local for _, pid, *_ in taken)
    assert mate_boards <= {tn for tn, c in came_on.items() if mate in c["own"]}
    for tn, pid, side, on_board, n, first_new in taken:
        assert n <= 7
        # the board on screen then held only minions made for this combat: no minion of the local player's own
        # recruit board, no leftover of an earlier combat
        assert all(eid >= first_new for eid in on_board), (tn, pid, side)
        assert n == len(on_board)
    # the record by team: once per combat, the same totals as the archived panel recorded (one per combat)
    archived = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    want = {k: sum(p["record"][k] for p in archived["players"]) for k in ("won", "lost", "tied")}
    by_team = {p["team_id"]: p["record"] for p in s["players"] if not p["is_local"] and not p["is_teammate"]}
    assert len(by_team) == 3 and None not in by_team
    assert {k: sum(r[k] for r in by_team.values()) for k in ("won", "lost", "tied")} == want
    assert sum(want.values()) == len(came_on)
    for p in s["players"]:
        same_team = [q for q in s["players"] if q["team_id"] == p["team_id"]]
        assert len(same_team) == 2 and all(q["record"] == p["record"] for q in same_team)

def test_duo_while_the_combat_is_on_screen_the_snapshot_does_not_tell_whether_a_second_wave_came_on():
    # A: the local player beats opponent 3, opponent 4 comes on and beats him, the teammate comes on and wins.
    # B: the local player beats both: opponent 4 comes on, the teammate never does.
    # C: opponent 3 beats the local player and the teammate: opponent 4 never comes on.
    first = [_turn(2)] + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1) + _hand_card(51)) + [_ATTACK]
    a = first + _gone(50, 51) + _window(opp=4, lines=_unit(53, "OPP4_A", 3, 3, 1) + _hand_card(55)) + [_ATTACK] \
        + _gone(40) + _window(own=2, lines=_unit(56, "MATE_A", 5, 5, 1, controller=1)) + [_ATTACK] + _won()
    b = first + _gone(50, 51) + _window(opp=4, lines=_unit(53, "OPP4_A", 3, 3, 1) + _hand_card(55)) + [_ATTACK] \
        + _gone(53, 55) + _won()
    c = first + _gone(40) + _window(own=2, lines=_unit(56, "MATE_A", 5, 5, 1, controller=1)) + [_ATTACK] \
        + _gone(56) + _local_hit(4)
    snaps = [_feed(BGTracker(), _duo_lobby() + lines).snapshot() for lines in (a, b, c)]
    assert snaps[0]["phase"] == "combat"
    assert snaps[0] == snaps[1] == snaps[2]
    after = [_by_id(_feed(BGTracker(), _duo_lobby() + lines + _end_combat(3))) for lines in (a, b, c)]
    assert [(p[4]["last_board"] is not None, p[2]["last_board"] is not None) for p in after] == \
        [(True, True), (True, False), (False, True)]

def test_duo_a_second_window_for_the_same_player_keeps_the_first_board():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1))
              + [_ATTACK] + _window(opp=3, lines=_unit(52, "OPP3_LATER", 1, 1, 2)) + [_ATTACK] + _end_combat(3))
    assert _cards(_by_id(t)[3]["last_board"]) == ["OPP3_A"]

def test_duo_an_unknown_opponent_in_a_window_is_reported_after_the_combat_is_shown():
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=3, own=1, lines=_unit(50, "OPP3_A", 2, 2, 1))
              + [_ATTACK] + _gone(50) + _window(opp=7, lines=_unit(53, "WHO", 1, 1, 1)) + [_ATTACK])
    assert t.snapshot()["problems"] == []
    _feed(t, _end_combat(3))
    assert t.snapshot()["problems"] == ["第 1 回合战斗的对手无法识别，未记录其阵容"]
    t = _feed(BGTracker(), _duo_lobby() + [_turn(2)] + _window(opp=7, own=1, lines=_unit(50, "WHO", 2, 2, 1)))
    assert t.snapshot()["problems"] == ["第 1 回合战斗的对手无法识别，未记录其阵容"]

# The second wave's boards with PowerTaskList lines: they wait for the gate in tasklist mode too.

def _duo_tl_start():
    return _feed(BGTracker(), _duo_lobby() + [TL + "CREATE_GAME", _tl_turn(1)])

def _second_wave_shown(t):
    s = _by_id(t)
    return s[4]["last_board"] is not None, s[2]["last_board"] is not None

def test_duo_tasklist_second_wave_waits_until_tasklist_has_left_the_combat():
    t = _feed(_duo_tl_start(), _two_opponents_combat() + _end_combat(3))
    # GameState is back in recruit, the animation is still in the combat: the gate is frozen, nothing is flushed
    assert t.snapshot()["phase"] == "combat" and t.snapshot()["result_gate"] == "tasklist"
    assert _second_wave_shown(t) == (False, False)
    assert _cards(_by_id(t)[3]["last_board"]) == ["OPP3_A"]      # the first pair's board shows from the start
    t.feed_line(_tl_turn(2))
    assert _second_wave_shown(t) == (False, False)
    assert t.feed_line(_tl_turn(3)) is True
    assert _second_wave_shown(t) == (True, True)
    assert _cards(_by_id(t)[4]["last_board"]) == ["OPP4_A", "OPP4_B"]

def test_duo_tasklist_second_wave_shows_when_the_next_combat_forces_the_release():
    t = _feed(_duo_tl_start(), _two_opponents_combat() + _gone(53, 54, 56, 57) + _end_combat(3) + [_tl_turn(2)])
    assert _second_wave_shown(t) == (False, False)
    _feed(t, [_turn(4)])                                  # GameState starts the next combat: the old one is let go
    assert _second_wave_shown(t) == (True, True)
    assert _by_id(t)[4]["last_board"]["turn"] == 1

def test_duo_tasklist_second_wave_of_the_last_combat_shows_when_tasklist_completes():
    t = _feed(_duo_tl_start(), _two_opponents_combat()
              + [P + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE ", _tl_turn(2)])
    assert t.snapshot()["in_game"] is True
    assert _second_wave_shown(t) == (False, False)
    assert t.feed_line(TL + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE ") is True
    assert t.snapshot()["in_game"] is False
    assert _second_wave_shown(t) == (True, True)

def test_duo_staged_boards_are_never_flushed_while_the_gate_is_frozen():
    t = _feed(_duo_tl_start(), _two_opponents_combat())
    t._flush_staged()                                     # any call while the combat is held changes nothing
    assert _second_wave_shown(t) == (False, False)
    _feed(t, _end_combat(3))                              # GameState settles, the gate stays frozen
    t._flush_staged()
    assert _second_wave_shown(t) == (False, False)

def test_duo_an_unidentified_result_with_a_second_wave_is_reported_once_the_combat_is_shown():
    t = _feed(_duo_tl_start(), [_turn(2)] + _window(opp=7, own=1, lines=_unit(50, "WHO", 2, 2, 1)) + [_ATTACK]
              + _gone(50) + _window(opp=8, lines=_unit(53, "WHO_ELSE", 1, 1, 1)) + [_ATTACK] + _won()
              + _end_combat(3))
    first = "第 1 回合战斗的对手无法识别，未记录其阵容"
    result = "第 1 回合战斗的对手无法识别，胜负未计入"
    assert t.snapshot()["problems"] == [first]
    assert t.feed_line(_tl_turn(3)) is True
    assert t.snapshot()["problems"] == [first, result]
    # a single window: nothing to hide, reported at once as before
    t = _feed(_duo_tl_start(), [_turn(2)] + _window(opp=7, own=1, lines=_unit(50, "WHO", 2, 2, 1)) + [_ATTACK]
              + _won() + _end_combat(3))
    assert t.snapshot()["problems"] == [first, result]


# ---- opponents' names: the name the placeholder player takes when a combat starts ----

def _renamed(name, turn=2):
    return P + f"TAG_CHANGE Entity={name} tag=NUM_TURNS_IN_PLAY value={turn} "

def _name(t, pid=2):
    return [p for p in t.snapshot()["players"] if p["player_id"] == pid][0]["name"]

def test_the_placeholders_name_in_a_combat_is_the_next_opponents_name():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _renamed("Bartender", 1), _next_opp(2)])
    assert _name(t) is None                        # the name while recruiting is nobody's
    _feed(t, [_turn(2), _renamed("Rival")])
    assert _name(t) == "Rival" and _name(t, 1) is None
    _feed(t, [_turn(3), _turn(4), _renamed("Somebody Else", 4)])
    assert _name(t) == "Rival"                     # a player keeps the first name

def test_a_name_is_not_taken_without_a_known_next_opponent_or_for_a_ghost():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _turn(2), _renamed("Rival")])
    assert _name(t) is None
    ghost = create_game_lines() + [_turn(1), _next_opp(2), P + "TAG_CHANGE Entity=11 tag=DAMAGE value=30 ",
                                   _turn(2), _renamed("Ghost Name")]
    assert _name(_feed(BGTracker(), ghost)) is None

def test_a_new_game_forgets_the_names():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _next_opp(2), _turn(2), _renamed("Rival")])
    _feed(t, create_game_lines() + [_turn(1), _next_opp(2), _turn(2), _renamed("Another")])
    assert _name(t) == "Another"


# ---- reconnect that writes the game anew (CREATE_GAME with the turn already running) ----

def reconnect_lines(raw_turn, tier2=1, game_entity=1, local_extra=()):
    """What the client logs after a reconnect: CREATE_GAME again, the GameEntity with the turn it is at, and
    every entity once more."""
    rest = _entity_lines(tier2)[2:]
    rest[4:4] = [P + f"        tag={tag} value={value}" for tag, value in local_extra]
    return [P + "CREATE_GAME",
            P + f"    GameEntity EntityID={game_entity}",
            P + "        tag=CARDTYPE value=GAME",
            P + "        tag=STATE value=RUNNING",
            P + f"        tag=TURN value={raw_turn}"] + rest + [
        G + "PlayerID=1, PlayerName=Me",
        G + "PlayerID=9, PlayerName=Opponent1",
    ]

def _player(s, pid):
    return [p for p in s["players"] if p["player_id"] == pid][0]

def test_reconnect_with_create_game_continues_the_same_game():
    t = mini_game(play_one_combat=True, next_opponent=2)     # 打完第 1 回合，回到第 2 回合招募
    before = _player(t.snapshot(), 2)
    assert before["name"] == "Opponent3" and before["last_board"] is not None
    _feed(t, reconnect_lines(3, tier2=2))
    s = t.snapshot()
    after = _player(s, 2)
    assert s["game_index"] == 1 and s["in_game"] is True and s["turn"] == 2 and s["phase"] == "recruit"
    assert len(s["players"]) == 2 and s["local_player_id"] == 1
    assert after["last_board"] == before["last_board"] and after["record"] == before["record"]
    assert after["name"] == "Opponent3" and s["next_opponent_id"] == 2
    assert after["tier_history"] == [{"tier": 2, "turn": 2}]    # 断线期间升的本，记在重连的回合
    assert s["problems"] == []

def test_game_after_a_reconnect_goes_on_recording():
    t = mini_game(play_one_combat=True, next_opponent=2)
    _feed(t, reconnect_lines(3))
    _feed(t, [_turn(4), P + "TAG_CHANGE Entity=Opponent3 tag=BACON_CURRENT_COMBAT_PLAYER_ID value=2 ",
              P + "TAG_CHANGE Entity=10 tag=BACON_WON_LAST_COMBAT value=1 ", _turn(5)])
    s = t.snapshot()
    assert _player(s, 2)["record"] == {"won": 1, "lost": 0, "tied": 1} and s["turn"] == 3

def test_reconnect_with_an_earlier_turn_or_another_game_entity_is_a_new_game():
    for lines in (reconnect_lines(1), reconnect_lines(3, game_entity=7)):
        t = mini_game(play_one_combat=True)
        _feed(t, lines)
        s = t.snapshot()
        assert s["game_index"] == 2 and all(p["last_board"] is None for p in s["players"])

def test_reconnect_lines_after_a_finished_game_are_a_new_game():
    t = mini_game(play_one_combat=True)
    _feed(t, [P + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE "])
    _feed(t, reconnect_lines(5))
    s = t.snapshot()
    assert s["game_index"] == 2 and s["turn"] == 3 and all(p["last_board"] is None for p in s["players"])

def test_reconnect_lines_with_no_game_before_start_a_game_at_that_turn():
    t = _feed(BGTracker(), reconnect_lines(5))
    s = t.snapshot()
    assert s["game_index"] == 1 and s["in_game"] is True and s["turn"] == 3 and len(s["players"]) == 2

def test_reconnect_past_an_open_combat_reports_it_and_counts_no_result():
    t = _start(with_tasklist=True)
    _feed(t, _combat_start())
    _feed(t, reconnect_lines(5))
    s = t.snapshot()
    assert s["game_index"] == 1 and s["phase"] == "recruit" and s["turn"] == 3
    assert "第 1 回合的战斗因重连未能判定结果" in s["problems"]
    assert _records(s)[2] == {"won": 0, "lost": 0, "tied": 0}

def test_reconnect_inside_the_same_combat_still_gets_its_result():
    t = _start(with_tasklist=False)
    _feed(t, _combat_start())
    _feed(t, reconnect_lines(2))
    _feed(t, [P + "TAG_CHANGE Entity=10 tag=BACON_WON_LAST_COMBAT value=1 ", _turn(3)])
    s = t.snapshot()
    assert s["problems"] == [] and _records(s)[2] == {"won": 1, "lost": 0, "tied": 0}

def test_reconnect_takes_the_next_opponent_announced_meanwhile():
    t = mini_game(play_one_combat=True, next_opponent=2)
    _feed(t, reconnect_lines(5, local_extra=[("NEXT_OPPONENT_PLAYER_ID", 1)]))
    assert t.snapshot()["next_opponent_id"] == 1
    fresh = _feed(BGTracker(), create_game_lines()[:1] + reconnect_lines(0, local_extra=[
        ("NEXT_OPPONENT_PLAYER_ID", 2)])[1:])                 # 新开局时写的不算
    assert fresh.snapshot()["next_opponent_id"] is None

def test_deciding_is_true_only_between_create_game_and_the_game_entity():
    t = mini_game(play_one_combat=True)
    assert t.deciding is False
    lines = reconnect_lines(3)
    _feed(t, lines[:4])
    assert t.deciding is True
    _feed(t, lines[4:])
    assert t.deciding is False and t.game_index == 1
    fresh = _feed(BGTracker(), create_game_lines()[:2])
    assert fresh.deciding is False

def test_a_player_whose_hero_is_not_written_again_stays_dead():
    t = mini_game(play_one_combat=True)
    _feed(t, [P + "TAG_CHANGE Entity=11 tag=DAMAGE value=30 "])
    assert _player(t.snapshot(), 2)["dead"] is True
    _feed(t, [l for l in reconnect_lines(3)][:15])            # 只到本地英雄，不含玩家 2 的英雄
    assert _player(t.snapshot(), 2)["dead"] is True


# ---- duos: how many setup windows of the combat on screen have been played out ----

def test_duo_windows_shown_counts_tasklist_windows_of_the_combat_held_back():
    win = lambda prefix: [prefix + "TAG_CHANGE Entity=GameEntity tag=3533 value=1 ",
                          prefix + "TAG_CHANGE Entity=GameEntity tag=3533 value=0 "]
    t = _start(with_tasklist=True)
    assert t.snapshot()["duo_windows_shown"] == 0                 # recruit: nothing held back
    _feed(t, [_turn(2)] + win(P) + win(P))
    assert t.snapshot()["duo_windows_shown"] == 0                 # the screen has not reached the combat
    _feed(t, [_tl_turn(2)])
    assert t.snapshot()["duo_windows_shown"] == 0
    _feed(t, win(TL))
    assert t.snapshot()["duo_windows_shown"] == 1
    _feed(t, win(TL))
    assert t.snapshot()["duo_windows_shown"] == 2
    _feed(t, [_turn(3), _tl_turn(3)])                             # shown over: released
    assert t.snapshot()["duo_windows_shown"] == 0
    g = _start(with_tasklist=False)                               # no PowerTaskList: cannot be told
    _feed(g, [_turn(2)] + win(P))
    assert g.snapshot()["duo_windows_shown"] == 0


# ---- players level on health: the order on screen stays when only the place tags swap ----

def _place(entity, place):
    return P + f"TAG_CHANGE Entity={entity} tag=PLAYER_LEADERBOARD_PLACE value={place} "

def _places(t):
    return {p["player_id"]: p["place"] for p in t.snapshot()["players"]}

_ACTION = P + "TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_ACTION "   # 招募阶段正式开始

def _level_game():
    """Player 2 (hero 11) fourth and the local player (hero 10) fifth, both on 10 health."""
    t = _feed(BGTracker(), create_game_lines() + [_turn(1)])
    return _feed(t, [P + "TAG_CHANGE Entity=10 tag=DAMAGE value=20 ", P + "TAG_CHANGE Entity=11 tag=DAMAGE value=20 ",
                     _place(11, 4), _place(10, 5), _ACTION])   # 招募阶段开始：两人带着 10 血进入

def test_a_place_swap_between_players_level_on_health_is_not_shown():
    # 实战：两人都是 10 血，服务器在招募阶段把两人的名次对调，画面上的顺序没有变
    t = _level_game()
    assert _places(t) == {1: 5, 2: 4}
    _feed(t, [_place(10, 4)])                      # 对调的第一步：两人暂时同为第 4
    assert _places(t) == {1: 5, 2: 4}
    _feed(t, [_place(11, 5)])
    assert _places(t) == {1: 5, 2: 4}
    _feed(t, [_place(10, 5), _place(11, 4), _place(10, 4), _place(11, 5)])   # 来回对调也一样
    assert _places(t) == {1: 5, 2: 4}

def test_a_change_of_health_in_the_recruit_phase_does_not_move_the_portraits():
    # 用户实战观察：招募阶段选了护甲（变成 5 点、大时空扭曲 +10）以后，服务器改了名次，画面上头像不动
    t = _level_game()
    _feed(t, [P + "TAG_CHANGE Entity=11 tag=DAMAGE value=21 ", _place(10, 4), _place(11, 5)])   # 掉血
    assert _places(t) == {1: 5, 2: 4}
    t = _level_game()
    _feed(t, [P + "TAG_CHANGE Entity=10 tag=ARMOR value=10 ", _place(10, 4), _place(11, 5)])    # 加护甲
    assert _places(t) == {1: 5, 2: 4}
    _feed(t, [_turn(2)])                           # 战斗开始以后按服务器的名次
    assert _places(t) == {1: 4, 2: 5}

def test_the_recruit_order_is_taken_again_when_the_next_recruit_phase_gets_under_way():
    t = _level_game()
    _feed(t, [P + "TAG_CHANGE Entity=10 tag=ARMOR value=10 ", _place(10, 4), _place(11, 5)])
    assert _places(t) == {1: 5, 2: 4}
    _feed(t, [_turn(2), _turn(3), _ACTION])
    assert _places(t) == {1: 4, 2: 5}

def test_a_death_in_the_recruit_phase_still_follows_the_place_tags():
    # 招募阶段有人离开对局：客户端怎么显示没有证据，仍按服务器的名次
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), _place(11, 4), _place(10, 5), _ACTION])
    _feed(t, [P + "TAG_CHANGE Entity=11 tag=DAMAGE value=40 ", _place(10, 4), _place(11, 5)])
    assert _places(t) == {1: 4, 2: 5}

def test_place_swaps_in_the_burst_that_levels_two_players_end_as_the_tags_say():
    # 实战（20261211 一局）：本地玩家在战斗里掉到和另一人同血，服务器在同一瞬间把两人的名次来回对调了
    # 几次，最后本地玩家排前面，游戏画面也是这样。中间的每一步都不能当成"已经显示过的顺序"留下来。
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), P + "TAG_CHANGE Entity=11 tag=DAMAGE value=27 ",
                                                  _place(10, 4), _place(11, 5), _ACTION, _turn(2)])
    _feed(t, [P + "TAG_CHANGE Entity=10 tag=DAMAGE value=27 ",          # 战斗里掉到同为 3 血
              _place(11, 4), _place(10, 5), _turn(3),                   # 新回合开头的几步里还在对调
              _place(10, 4), _place(11, 5), _place(11, 4), _place(10, 5), _place(10, 4), _place(11, 5)])
    assert _places(t) == {1: 4, 2: 5}
    _feed(t, [_ACTION, _place(11, 4), _place(10, 5)])                   # 招募阶段开始后血量没变的对调：不显示
    assert _places(t) == {1: 4, 2: 5}

def test_swaps_before_a_recruit_phase_gets_under_way_are_shown_even_with_health_unchanged():
    # 实战（20261213 一局）：两人整场战斗都没掉血、一直同血，服务器在新回合开头的几步里把两人对调，
    # 游戏画面按最后的名次显示。招募阶段正式开始时，以当时的名次为准。
    t = _level_game()
    _feed(t, [_turn(2), _turn(3), _place(10, 4), _place(11, 5), _place(11, 4), _place(10, 5),
              _place(10, 4), _place(11, 5), _ACTION])
    assert _places(t) == {1: 4, 2: 5}
    _feed(t, [_place(11, 4), _place(10, 5)])       # 之后招募阶段里的对调照旧不显示
    assert _places(t) == {1: 4, 2: 5}

def test_players_not_level_on_health_follow_the_place_tags():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), P + "TAG_CHANGE Entity=10 tag=DAMAGE value=5 ",
                                                  _place(11, 4), _place(10, 5)])
    _feed(t, [_place(10, 4), _place(11, 5)])
    assert _places(t) == {1: 4, 2: 5}

def test_the_order_kept_is_forgotten_over_a_reconnect_and_not_used_in_duos():
    t = _level_game()
    _feed(t, reconnect_lines(1))                   # 重连后以服务器重写的为准
    _feed(t, [P + "TAG_CHANGE Entity=10 tag=DAMAGE value=20 ", P + "TAG_CHANGE Entity=11 tag=DAMAGE value=20 ",
              _place(10, 4), _place(11, 5)])
    assert _places(t) == {1: 4, 2: 5}
    duo = _feed(BGTracker(), create_game_lines() + [G + "GameType=GT_BATTLEGROUNDS_DUO", _turn(1),
                                                    P + "TAG_CHANGE Entity=10 tag=DAMAGE value=20 ",
                                                    P + "TAG_CHANGE Entity=11 tag=DAMAGE value=20 ",
                                                    _place(11, 4), _place(10, 5), _ACTION, _place(10, 4), _place(11, 5)])
    assert _places(duo) == {1: 4, 2: 5}

def test_a_swap_in_the_recruit_phase_a_reconnect_came_back_into_is_not_shown():
    # 实战（20261209 一局）：招募阶段中途重连，之后两个同为 10 血的人名次对调，画面没有变
    def hero(entity, controller, pid, place):
        return [P + f"FULL_ENTITY - Creating ID={entity} CardID=HERO_X", P + f"    tag=CONTROLLER value={controller}",
                P + "    tag=CARDTYPE value=HERO", P + f"    tag=PLAYER_ID value={pid}", P + "    tag=HEALTH value=30",
                P + "    tag=DAMAGE value=20", P + "    tag=ZONE value=PLAY",
                P + f"    tag=PLAYER_LEADERBOARD_PLACE value={place}"]
    t = _level_game()
    _feed(t, reconnect_lines(1) + hero(10, 1, 1, 5) + hero(11, 9, 2, 4) + [P + "TAG_CHANGE Entity=11 tag=X value=1 "])
    assert _places(t) == {1: 5, 2: 4}
    _feed(t, [_place(10, 4), _place(11, 5)])
    assert _places(t) == {1: 5, 2: 4}

def test_dead_players_are_never_reordered():
    t = _feed(BGTracker(), create_game_lines() + [_turn(1), P + "TAG_CHANGE Entity=10 tag=DAMAGE value=30 ",
                                                  P + "TAG_CHANGE Entity=11 tag=DAMAGE value=30 ",
                                                  _place(11, 7), _place(10, 8), _place(10, 7), _place(11, 8)])
    assert _places(t) == {1: 7, 2: 8}


# ---- 阵容表用到的两样：酒馆里出现过的随从、自己场上和手里的牌 ----

def _entity(entity_id, card_id, controller, zone, cardtype="MINION"):
    return [P + f"FULL_ENTITY - Creating ID={entity_id} CardID={card_id}",
            P + f"    tag=CONTROLLER value={controller}",
            P + f"    tag=CARDTYPE value={cardtype}",
            P + f"    tag=ZONE value={zone}",
            P + "BLOCK_END"]                                          # 下一行到了，这个实体才算写完


def test_minions_the_tavern_offers_in_a_recruit_phase_are_remembered_not_the_opponents_in_combat():
    t = BGTracker()
    _feed(t, create_game_lines())
    _feed(t, _entity(40, "BEFORE_TURN_ONE", 9, "PLAY"))              # 还没开始：不算
    _feed(t, [_turn(1)] + _entity(41, "SHOP_A", 9, "PLAY") + _entity(42, "SHOP_SPELL", 9, "PLAY", "BATTLEGROUND_SPELL")
          + _entity(43, "SHOP_LATER", 9, "SETASIDE"))
    assert t.snapshot()["shop_cards"] == ["SHOP_A"]
    _feed(t, [P + "TAG_CHANGE Entity=43 tag=ZONE value=PLAY "])        # 刷新后才摆上来的
    assert t.snapshot()["shop_cards"] == ["SHOP_A", "SHOP_LATER"]
    _feed(t, [_turn(2)] + _entity(50, "ENEMY_MINION", 9, "PLAY"))    # 战斗里占位玩家那边是对手的阵容
    _feed(t, [_turn(3)] + _entity(51, "SHOP_B", 9, "PLAY"))
    assert t.snapshot()["shop_cards"] == ["SHOP_A", "SHOP_B", "SHOP_LATER"]


def test_held_cards_are_the_local_players_board_and_hand_as_of_the_last_recruit_phase():
    t = BGTracker()
    _feed(t, create_game_lines() + [_turn(1)])
    _feed(t, _entity(60, "MINE_BOARD", 1, "PLAY") + _entity(61, "MINE_HAND", 1, "HAND")
          + _entity(62, "MINE_SPELL", 1, "HAND", "BATTLEGROUND_SPELL") + _entity(63, "MINE_GONE", 1, "GRAVEYARD")
          + _entity(64, "REFRESH_BUTTON", 1, "PLAY", "GAME_MODE_BUTTON") + _entity(65, "SHOP_A", 9, "PLAY"))
    assert t.snapshot()["held_cards"] == ["MINE_BOARD", "MINE_HAND", "MINE_SPELL"]
    # 战斗里场上的随从会死、会换成复制：不看，沿用招募阶段最后看到的
    _feed(t, [_turn(2), P + "TAG_CHANGE Entity=60 tag=ZONE value=GRAVEYARD "])
    assert t.snapshot()["held_cards"] == ["MINE_BOARD", "MINE_HAND", "MINE_SPELL"]
    _feed(t, [_turn(3)])
    assert t.snapshot()["held_cards"] == ["MINE_HAND", "MINE_SPELL"]
