import json, shutil, threading, urllib.error, urllib.request

import pytest

from bgpanel.carddb import CardDB
from bgpanel.server import App, decorate, make_server


def _cards(tmp_path):
    return CardDB.from_file(tmp_path / "none.json")


def _logs(tmp_path, real_log, name="b253216_solo.log"):
    root = tmp_path / "Logs"
    d = root / "Hearthstone_2026_12_03_10_00_00"
    d.mkdir(parents=True)
    shutil.copy(real_log(name), d / "Power.log")
    return root, d / "Power.log"


def test_decorate_adds_names_and_turns_ago(tmp_path):
    p = tmp_path / "c.json"; p.write_text(json.dumps([{"id": "BGS_041", "name": "奥术守护者卡雷苟斯", "techLevel": 5}]), encoding="utf-8")
    snap = {"turn": 7, "players": [{"hero": "H", "last_board": {"turn": 5, "ghost": False, "hand_count": None,
            "hand_known": [], "minions": [{"card_id": "BGS_041", "atk": 8, "health": 14, "golden": True, "keywords": [], "position": 1}]}},
            {"hero": "H2", "last_board": None}]}
    out = decorate(snap, CardDB.from_file(p))
    m = out["players"][0]["last_board"]["minions"][0]
    assert m["name"] == "奥术守护者卡雷苟斯" and m["tier"] == 5 and m["timewarp"] is False
    assert out["players"][0]["last_board"]["turns_ago"] == 2
    assert out["players"][0]["hero_name"] == "H" and out["players"][1]["hero_name"] == "H2"
    assert "name" not in snap["players"][0]["last_board"]["minions"][0]   # 不改原对象


def test_decorate_adds_base_stats_to_board_minions(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"id": "BG37_041", "dbfId": 1, "attack": 3, "health": 3, "battlegroundsPremiumDbfId": 2},
                             {"id": "BG37_041_G", "dbfId": 2, "attack": 6, "health": 6, "battlegroundsNormalDbfId": 1}]),
                 encoding="utf-8")
    snap = {"turn": 3, "players": [{"hero": "H", "last_board": {"turn": 2, "hand_count": 1,
            "hand_known": [{"card_id": "BG37_041", "turn": 2}],
            "minions": [{"card_id": "BG37_041", "atk": 5, "health": 3, "golden": False, "keywords": [], "position": 1},
                        {"card_id": "BG37_041", "atk": 6, "health": 6, "golden": True, "keywords": [], "position": 2},
                        {"card_id": "BG99_999", "atk": 1, "health": 1, "golden": False, "keywords": [], "position": 3}]}}]}
    board = decorate(snap, CardDB.from_file(p))["players"][0]["last_board"]
    got = [(m["base_atk"], m["base_health"]) for m in board["minions"]]
    assert got == [(3, 3), (6, 6), (None, None)]
    assert "base_atk" not in board["hand_known"][0]
    json.dumps(board)  # still plain JSON


def test_app_replays_real_log_and_archives(tmp_path, real_log):
    root, _ = _logs(tmp_path, real_log)
    app = App(root, tmp_path / "games", _cards(tmp_path))
    assert app.tick() is True
    s = app.state()
    assert len(s["players"]) == 8 and s["log_status"] == "reading"
    saved = sorted(x.suffix for x in (tmp_path / "games").iterdir())
    assert saved == [".json", ".log"]
    # nothing changes on an idle tick, and no second archive appears
    assert app.tick() is False
    assert len(list((tmp_path / "games").iterdir())) == 2


def test_archive_log_is_exact_raw_lines_and_json_is_final_state(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    log = next((tmp_path / "games").glob("*.log"))
    assert log.name.endswith("_game1.log")
    raw = power.read_text(encoding="utf-8").splitlines()
    saved = log.read_text(encoding="utf-8").splitlines()
    assert saved == raw[raw.index(next(l for l in raw if "CREATE_GAME" in l)):][:len(saved)]
    final = json.loads(next((tmp_path / "games").glob("*.json")).read_text(encoding="utf-8"))
    assert final["in_game"] is False and len(final["players"]) == 8


def test_lines_after_game_end_are_appended_not_rearchived(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    log = next((tmp_path / "games").glob("*.log"))
    before = log.read_text(encoding="utf-8")
    with power.open("a", encoding="utf-8") as f:
        f.write("D 99:00:00.0000000 GameState.DebugPrintPower() - BLOCK_END\n")
    app.tick()
    assert log.read_text(encoding="utf-8") == before + "D 99:00:00.0000000 GameState.DebugPrintPower() - BLOCK_END\n"
    assert len(list((tmp_path / "games").iterdir())) == 2


def test_new_game_archives_unfinished_previous_game(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    lines = power.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if "CREATE_GAME" in l)
    # cut the first game short (never ends) and follow it with a second copy
    half = lines[: start + 3000]
    second = ["D 00:00:01" + l[10:] if i == 0 else l for i, l in enumerate(lines[start:])]  # a different game
    power.write_text("\n".join(half + second) + "\n", encoding="utf-8")
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    logs = sorted((tmp_path / "games").glob("*.log"))
    assert len(logs) == 2
    first = next(p for p in logs if "_game1" in p.name)
    assert first.read_text(encoding="utf-8").splitlines() == half[start:]
    first_state = json.loads(first.with_suffix(".json").read_text(encoding="utf-8"))
    assert first_state["game_index"] == 1


def test_archive_never_overwrites_existing_files(tmp_path, real_log, monkeypatch):
    import datetime as dt
    import bgpanel.server as server

    class FixedDatetime(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 3, 10, 0, 0)

    monkeypatch.setattr(server, "datetime", FixedDatetime)
    root, _ = _logs(tmp_path, real_log)
    games = tmp_path / "games"; games.mkdir()
    (games / "20261203-100000_game1.log").write_text("KEEP", encoding="utf-8")
    App(root, games, _cards(tmp_path)).tick()
    assert (games / "20261203-100000_game1.log").read_text(encoding="utf-8") == "KEEP"
    names = sorted(p.name for p in games.iterdir())
    assert names == ["20261203-100000_game1.log", "20261203-100000_game1_2.json",
                     "20261203-100000_game1_2.log"]


def test_archive_failure_is_reported_not_raised(tmp_path, real_log):
    root, _ = _logs(tmp_path, real_log)
    blocker = tmp_path / "games"
    blocker.write_text("i am a file", encoding="utf-8")   # mkdir will fail
    app = App(root, blocker, _cards(tmp_path))
    assert app.tick() is True
    s = app.state()
    assert len(s["players"]) == 8
    assert any("存档失败" in p for p in s["problems"])


def test_app_with_no_logs_reports_status(tmp_path):
    app = App(tmp_path / "missing", tmp_path / "games", CardDB.from_file(tmp_path / "none.json"))
    assert app.tick() is False and app.state()["log_status"] == "no_logs" and app.state()["in_game"] is False


@pytest.fixture
def served(tmp_path):
    app = App(tmp_path / "missing", tmp_path / "games", _cards(tmp_path))
    srv = make_server(app, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_http_state_endpoint_binds_localhost(tmp_path):
    app = App(tmp_path / "missing", tmp_path / "games", CardDB.from_file(tmp_path / "none.json"))
    srv = make_server(app, port=0)
    assert srv.server_address[0] == "127.0.0.1"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    body = urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}/state").read()
    assert json.loads(body)["in_game"] is False
    srv.shutdown()


def test_http_index_headers_and_404s(served):
    _, base = served
    r = urllib.request.urlopen(base + "/")
    assert r.headers["Cache-Control"] == "no-store" and "text/html" in r.headers["Content-Type"]
    assert b"<html" in r.read().lower()
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base + "/nope")
    assert e.value.code == 404
    req = urllib.request.Request(base + "/state", data=b"x", method="POST")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req)
    assert e.value.code == 404


def test_http_overlay_page(served):
    _, base = served
    r = urllib.request.urlopen(base + "/overlay")
    assert r.status == 200
    assert r.headers["Cache-Control"] == "no-store" and "text/html" in r.headers["Content-Type"]
    assert b"bgPointer" in r.read()


def test_http_layout_has_every_default_key(served, monkeypatch, tmp_path):
    import bgpanel.server as server
    from bgpanel.layout import DEFAULT_LAYOUT
    _, base = served
    monkeypatch.setattr(server, "LAYOUT_PATH", tmp_path / "no-layout.json")
    r = urllib.request.urlopen(base + "/layout")
    assert r.headers["Cache-Control"] == "no-store" and "application/json" in r.headers["Content-Type"]
    assert json.loads(r.read()) == DEFAULT_LAYOUT
    (tmp_path / "layout.json").write_text(json.dumps({"slot_x": 0.2}), encoding="utf-8")
    monkeypatch.setattr(server, "LAYOUT_PATH", tmp_path / "layout.json")
    got = json.loads(urllib.request.urlopen(base + "/layout").read())
    assert set(DEFAULT_LAYOUT) <= set(got) and got["slot_x"] == 0.2


@pytest.fixture
def served_art(tmp_path):
    from bgpanel.art import ArtCache
    cards_file = tmp_path / "cards.json"
    cards_file.write_text(json.dumps([{"id": "BGS_041", "name": "奥术守护者卡雷苟斯"}]), encoding="utf-8")
    cards = CardDB.from_file(cards_file)
    src = tmp_path / "src"
    src.mkdir()
    (src / "BGS_041.jpg").write_bytes(b"\xff\xd8\xff\xe0jpeg")
    (src / "BG99_999.jpg").write_bytes(b"\xff\xd8\xff\xe0jpeg")
    app = App(tmp_path / "missing", tmp_path / "games", cards)
    srv = make_server(app, port=0, art=ArtCache(tmp_path / "art", cards, base_url=src.as_uri()))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_http_art_serves_cached_jpeg(served_art):
    for url in ("/art/BGS_041.jpg", "/art/BGS_041.jpg?v=1"):
        r = urllib.request.urlopen(served_art + url)
        assert r.status == 200 and r.headers["Content-Type"] == "image/jpeg"
        assert r.headers["Cache-Control"] == "max-age=86400"
        assert r.read() == b"\xff\xd8\xff\xe0jpeg"


@pytest.mark.parametrize("url", ["/art/../x.jpg", "/art/%2E%2E/x.jpg", "/art/BG99_999.jpg", "/art/abc",
                                 "/art/BGS_041.png", "/art/BGS_041.jpg/x", "/art/", "/art"])
def test_http_art_rejects_bad_or_unknown_ids(served_art, url):
    import http.client
    host, port = served_art.removeprefix("http://").split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=5)  # sends the path as is, ".." included
    conn.request("GET", url)
    r = conn.getresponse()
    assert r.status == 404 and r.getheader("Cache-Control") == "no-store"
    conn.close()


def test_http_art_is_404_without_an_art_cache(served):
    _, base = served
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base + "/art/BGS_041.jpg")
    assert e.value.code == 404


def test_events_sends_initial_state_then_changes(served, tmp_path):
    app, base = served
    r = urllib.request.urlopen(base + "/events", timeout=5)
    assert r.headers["Content-Type"].startswith("text/event-stream")
    first = r.readline()
    assert first.startswith(b"data: ") and json.loads(first[6:])["log_status"] == "no_logs"
    r.readline()
    app._app_problems.append("测试")
    with app.changed:
        app.version += 1
        app.changed.notify_all()
    second = r.readline()
    assert json.loads(second[6:])["problems"] == ["测试"]
    r.close()


def test_reread_of_same_game_does_not_duplicate_archive(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick()
    log = next(games.glob("*.log"))
    original = log.read_text(encoding="utf-8")
    # simulate a re-read: file truncated and rewritten with the same content
    text = power.read_text(encoding="utf-8")
    power.write_text("", encoding="utf-8"); app.tick()
    power.write_text(text, encoding="utf-8"); app.tick()
    assert sorted(p.suffix for p in games.iterdir()) == [".json", ".log"]
    assert log.read_text(encoding="utf-8") == original


def test_archived_games_hold_no_raw_lines(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    with power.open("a", encoding="utf-8") as f:
        f.write("D 99:00:00.0000000 GameState.DebugPrintPower() - BLOCK_END\n" * 50)
    app.tick()
    assert app._by_digest and all(g.lines == [] for g in app._by_digest.values())
    assert app._game.lines == [] and app._game.count > 50   # counted, appended on disk only


def test_reread_with_more_lines_replaces_archive_in_place(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    games = tmp_path / "games"
    full = power.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(full) if "CREATE_GAME" in l)
    game = full[start:]
    other = ["D 00:00:01" + l[10:] if i == 0 else l for i, l in enumerate(game)]
    power.write_text("\n".join(game[:3000] + other) + "\n", encoding="utf-8")
    app = App(root, games, _cards(tmp_path))
    app.tick()
    first = next(p for p in games.glob("*_game1.log"))
    assert len(first.read_text(encoding="utf-8").splitlines()) == 3000
    power.write_text("", encoding="utf-8"); app.tick()
    power.write_text("\n".join(game) + "\n", encoding="utf-8"); app.tick()
    assert sorted(p.name for p in games.glob("*.log")).count(first.name) == 1
    assert len(list(games.glob("*.log"))) == 2 and len(list(games.glob("*.json"))) == 2
    assert len(first.read_text(encoding="utf-8").splitlines()) > 3000
    assert json.loads(first.with_suffix(".json").read_text(encoding="utf-8"))["in_game"] is False


def _synthetic_logs(tmp_path, lines):
    from tests.test_bgstate import TL
    root = tmp_path / "Logs"
    d = root / "Hearthstone_2026_12_03_10_00_00"
    d.mkdir(parents=True)
    power = d / "Power.log"
    power.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root, power


def _tasklist_game_until_gamestate_end():
    from tests.test_bgstate import (P, TL, _combat_start, _local_hit, _tl_turn, _turn,
                                    create_game_lines)
    return (create_game_lines() + [TL + "CREATE_GAME", _turn(1), _tl_turn(1)] + _combat_start()
            + _local_hit(30, place=8) + [P + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE "])


def test_archive_is_written_at_game_end_and_healed_when_final_combat_is_shown(tmp_path):
    from tests.test_bgstate import TL
    root, power = _synthetic_logs(tmp_path, _tasklist_game_until_gamestate_end())
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick()
    assert app.state()["in_game"] is True             # final combat still on screen
    js = next(games.glob("*.json"))
    local = lambda s: [p for p in s["players"] if p["player_id"] == 1][0]
    early = json.loads(js.read_text(encoding="utf-8"))
    assert early["in_game"] is True and local(early)["dead"] is False
    with power.open("a", encoding="utf-8") as f:
        f.write(TL + "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE \n")
    assert app.tick() is True
    assert app.state()["in_game"] is False
    final = json.loads(js.read_text(encoding="utf-8"))
    assert final["in_game"] is False and local(final)["dead"] is True and local(final)["place"] == 8
    assert len(list(games.glob("*.json"))) == 1 and len(list(games.glob("*.log"))) == 1


# ---- the de-duplication registry survives a restart ----

def test_restart_does_not_rearchive_games_already_saved(tmp_path, real_log):
    root, _ = _logs(tmp_path, real_log)
    games = tmp_path / "games"
    App(root, games, _cards(tmp_path)).tick()
    js = next(games.glob("*.json"))
    saved = json.loads(js.read_text(encoding="utf-8"))
    assert isinstance(saved["source_digest"], str) and saved["source_lines"] > 1000
    App(root, games, _cards(tmp_path)).tick()          # restarted over the same log
    assert len(list(games.glob("*.log"))) == 1 and len(list(games.glob("*.json"))) == 1


def test_restart_with_longer_reread_rewrites_saved_game_in_place(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    games = tmp_path / "games"
    full = power.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(full) if "CREATE_GAME" in l)
    game = full[start:]
    other = ["D 00:00:01" + l[10:] if i == 0 else l for i, l in enumerate(game)]
    power.write_text("\n".join(game[:3000] + other) + "\n", encoding="utf-8")
    App(root, games, _cards(tmp_path)).tick()
    first = next(games.glob("*_game1.log"))
    assert len(first.read_text(encoding="utf-8").splitlines()) == 3000
    power.write_text("\n".join(game + other) + "\n", encoding="utf-8")
    App(root, games, _cards(tmp_path)).tick()
    assert len(list(games.glob("*.log"))) == 2 and len(list(games.glob("*.json"))) == 2
    assert len(first.read_text(encoding="utf-8").splitlines()) == len(game)
    saved = json.loads(first.with_suffix(".json").read_text(encoding="utf-8"))
    assert saved["source_lines"] == len(game) and saved["in_game"] is False


def test_unreadable_archive_files_are_ignored_at_startup(tmp_path, real_log):
    root, _ = _logs(tmp_path, real_log)
    games = tmp_path / "games"; games.mkdir()
    (games / "broken.json").write_text("{not json", encoding="utf-8")
    (games / "old.json").write_text(json.dumps({"in_game": False}), encoding="utf-8")
    (games / "list.json").write_text("[1, 2]", encoding="utf-8")
    (games / "odd.json").write_bytes(b"\xff\xfe")
    (games / "dir.json").mkdir()
    app = App(root, games, _cards(tmp_path))
    assert app.tick() is True
    assert len(list(games.glob("*.log"))) == 1


def test_app_problems_are_cleared_when_a_new_game_starts(tmp_path):
    from tests.test_bgstate import _turn, create_game_lines
    root, power = _synthetic_logs(tmp_path, create_game_lines() + [_turn(1)])
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    app._problem("上一局的问题")
    assert "上一局的问题" in app.state()["problems"]
    with power.open("a", encoding="utf-8") as f:
        f.write("D 00:00:20" + create_game_lines()[0][10:] + "\n")
    app.tick()
    s = app.state()
    assert s["game_index"] == 2 and s["problems"] == []


def test_archive_failure_of_previous_game_stays_visible_in_next_game(tmp_path):
    from tests.test_bgstate import _turn, create_game_lines
    root, power = _synthetic_logs(tmp_path, create_game_lines() + [_turn(1)])
    blocker = tmp_path / "games"
    blocker.write_text("i am a file", encoding="utf-8")
    app = App(root, blocker, _cards(tmp_path))
    app.tick()
    with power.open("a", encoding="utf-8") as f:   # the game before is closed once the new GameEntity is read
        f.write("\n".join(["D 00:00:20" + create_game_lines()[0][10:]] + create_game_lines()[1:]) + "\n")
    app.tick()
    assert any("存档失败" in p for p in app.state()["problems"])


# ---- entry point: startup messages and cleanup on SIGTERM / SIGHUP ----

import os, re, signal, subprocess, sys


@pytest.fixture
def restore_signals():
    saved = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGHUP)}
    yield
    for sig, handler in saved.items():
        signal.signal(sig, handler)


def _quiet_main(monkeypatch, tmp_path, shell_binary, sim_binary=None):
    import bgpanel.server as server
    refreshed = []
    def refresh(path, **kwargs):  # no network
        refreshed.append((path, kwargs))
        print("REFRESH")
    monkeypatch.setattr(server.carddb, "refresh", refresh)
    monkeypatch.setattr(server.carddb, "DEFAULT_PATH", tmp_path / "cards.json")
    monkeypatch.setattr(server.carddb, "EN_PATH", tmp_path / "cards_enUS.json")
    monkeypatch.setattr(server, "SHELL_BINARY", shell_binary)
    monkeypatch.setattr(server, "SIM_BINARY", sim_binary or tmp_path / "no-such-bgsim")
    monkeypatch.setattr(server, "_refreshed", refreshed, raising=False)  # for the tests to inspect
    made = []
    monkeypatch.setattr(server, "HeroStats", lambda d, **k: made.append(d) or _StubHeroStats())  # no network
    monkeypatch.setattr(server, "_hero_stats_made", made, raising=False)
    made_tw = []
    monkeypatch.setattr(server, "TimewarpStats",
                        lambda d, **k: made_tw.append((d, k)) or _StubTimewarpStats())  # no network
    monkeypatch.setattr(server, "_timewarp_stats_made", made_tw, raising=False)
    made_boards = []
    monkeypatch.setattr(server, "RatingBoards", lambda d, region, **k: made_boards.append(d) or _StubRatings())
    monkeypatch.setattr(server, "_rating_boards_made", made_boards, raising=False)
    monkeypatch.setattr(server.encounters, "DEFAULT_PATH", tmp_path / "encounters.json")  # never the real file
    checks = []
    monkeypatch.setattr(server.updatecheck, "check", lambda *a, **k: checks.append(1) or None)  # no git, no network
    monkeypatch.setattr(server, "_update_checks", checks, raising=False)
    return server


def test_signal_handlers_turn_sigterm_and_sighup_into_keyboard_interrupt(restore_signals):
    from bgpanel.server import install_signal_handlers
    install_signal_handlers()
    for sig in (signal.SIGTERM, signal.SIGHUP):
        with pytest.raises(KeyboardInterrupt):
            signal.getsignal(sig)(sig, None)


def test_stop_child_terminates_a_running_process():
    from bgpanel.server import stop_child
    child = subprocess.Popen(["sleep", "30"])
    stop_child(child)
    assert child.poll() is not None
    stop_child(child)                                  # already gone: no error
    stop_child(None)


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGHUP])
def test_main_stops_the_shell_child_on_signal(monkeypatch, tmp_path, capsys, restore_signals, sig):
    dummy = tmp_path / "Panel"
    dummy.write_text("#!/bin/sh\nexec sleep 30\n", encoding="utf-8")
    dummy.chmod(0o755)
    server = _quiet_main(monkeypatch, tmp_path, dummy)
    children = []
    real_popen = subprocess.Popen
    monkeypatch.setattr(server.subprocess, "Popen", lambda *a, **k: children.append(real_popen(*a, **k)) or children[-1])
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), sig))
    rc = server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games")])
    assert rc == 0 and len(children) == 1
    assert children[0].poll() is not None              # the shell window is gone with us
    out = capsys.readouterr().out
    assert out.index("正在更新卡牌数据…") < out.index("REFRESH")
    assert "面板地址：http://127.0.0.1:" in out
    assert "未找到悬浮面板外壳" not in out


def test_main_says_when_the_shell_is_missing(monkeypatch, tmp_path, capsys, restore_signals):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel")
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"),
                        "--archive", str(tmp_path / "games")]) == 0
    out = capsys.readouterr().out
    assert "未找到悬浮面板外壳，请先运行 shell/build.sh（或用浏览器打开上面的地址）" in out
    assert out.index("面板地址") < out.index("未找到悬浮面板外壳")


@pytest.mark.parametrize("extra, tail", [([], ["--overlay", "/overlay"]), (["--side-panel"], ["/"]),
                                         (["--always-show"], ["--overlay", "--always-show", "/overlay"]),
                                         (["--side-panel", "--always-show"], ["/"])])
def test_main_starts_the_shell_in_overlay_mode_unless_side_panel(monkeypatch, tmp_path, capsys, restore_signals,
                                                                 extra, tail):
    dummy = tmp_path / "Panel"
    dummy.write_text("#!/bin/sh\nexec sleep 30\n", encoding="utf-8")
    dummy.chmod(0o755)
    server = _quiet_main(monkeypatch, tmp_path, dummy)
    calls = []
    real_popen = subprocess.Popen
    monkeypatch.setattr(server.subprocess, "Popen", lambda args, **k: calls.append(args) or real_popen(args, **k))
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"),
                        "--archive", str(tmp_path / "games")] + extra) == 0
    assert len(calls) == 1
    args = calls[0]
    assert args[0] == str(dummy)
    assert args[1:-1] == tail[:-1]
    assert re.fullmatch(r"http://127\.0\.0\.1:\d+" + re.escape(tail[-1]), args[-1])


# ---- stalled log detection ----

class _Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_log_idle_seconds_counts_from_the_last_tick_that_read_lines(tmp_path, real_log):
    root, power = _logs(tmp_path, real_log)
    clock = _Clock()
    app = App(root, tmp_path / "games", _cards(tmp_path), clock=clock)
    assert app.state()["log_idle_seconds"] == 0          # nothing read yet
    app.tick()
    assert app.state()["log_idle_seconds"] == 0
    clock.now += 59.7
    assert app.tick() is False                           # no new lines, same minute
    assert app.state()["log_idle_seconds"] == 59
    clock.now += 130
    assert app.tick() is True                            # minute changed: pages must redraw the warning
    assert app.state()["log_idle_seconds"] == 189
    assert app.tick() is False
    with power.open("a", encoding="utf-8") as f:
        f.write("D 99:00:00.0000000 GameState.DebugPrintPower() - BLOCK_END\n")
    app.tick()
    assert app.state()["log_idle_seconds"] == 0


def test_log_idle_seconds_stays_zero_when_nothing_was_ever_read(tmp_path):
    clock = _Clock()
    app = App(tmp_path / "missing", tmp_path / "games", _cards(tmp_path), clock=clock)
    clock.now += 600
    assert app.tick() is False and app.state()["log_idle_seconds"] == 0


# ---- archive the game in progress on shutdown ----

def _unfinished_game(tmp_path, real_log, keep=3000):
    root, power = _logs(tmp_path, real_log)
    full = power.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(full) if "CREATE_GAME" in l)
    power.write_text("\n".join(full[: start + keep]) + "\n", encoding="utf-8")
    return root, power, full


def test_close_archives_the_game_in_progress_exactly_once(tmp_path, real_log):
    root, _, _ = _unfinished_game(tmp_path, real_log)
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick()
    assert app.state()["in_game"] is True and not games.exists()
    app.close()
    logs, jsons = list(games.glob("*.log")), list(games.glob("*.json"))
    assert len(logs) == 1 and len(jsons) == 1
    assert len(logs[0].read_text(encoding="utf-8").splitlines()) == 3000
    assert json.loads(jsons[0].read_text(encoding="utf-8"))["in_game"] is True
    before = {p.name: p.read_bytes() for p in games.iterdir()}
    app.close()                                          # harmless the second time
    assert {p.name: p.read_bytes() for p in games.iterdir()} == before


def test_game_archived_on_close_is_updated_in_place_by_a_longer_reread(tmp_path, real_log):
    root, power, full = _unfinished_game(tmp_path, real_log)
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick(); app.close()
    log = next(games.glob("*.log"))
    power.write_text("\n".join(full) + "\n", encoding="utf-8")
    App(root, games, _cards(tmp_path)).tick()            # restarted, the whole game is there now
    assert [p.name for p in games.glob("*.log")] == [log.name] and len(list(games.glob("*.json"))) == 1
    assert len(log.read_text(encoding="utf-8").splitlines()) > 3000
    assert json.loads(log.with_suffix(".json").read_text(encoding="utf-8"))["in_game"] is False


def test_close_with_no_game_does_nothing(tmp_path):
    app = App(tmp_path / "missing", tmp_path / "games", _cards(tmp_path))
    app.tick(); app.close(); app.close()
    assert not (tmp_path / "games").exists()


def test_main_archives_the_game_in_progress_on_signal(monkeypatch, tmp_path, capsys, restore_signals, real_log):
    root, _, _ = _unfinished_game(tmp_path, real_log)
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel")
    ticks = []
    monkeypatch.setattr(server.time, "sleep", lambda s: ticks.append(s) or os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(root), "--archive", str(tmp_path / "games"), "--no-shell"]) == 0
    assert ticks and len(list((tmp_path / "games").glob("*.log"))) == 1


def test_main_uses_art_dir_and_the_shared_card_db(monkeypatch, tmp_path, capsys, restore_signals):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel")
    made = []
    real = server.ArtCache
    monkeypatch.setattr(server, "ArtCache", lambda d, cards, **k: made.append((d, cards)) or real(d, cards, **k))
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games"),
                        "--art-dir", str(tmp_path / "art")]) == 0
    assert len(made) == 1 and made[0][0] == tmp_path / "art"
    assert server.DEFAULT_ART_DIR == server.Path.home() / "Library/Application Support/bgpanel/art"


# ---- combat odds from the simulator sidecar ----

class _StubSim:
    """Stands in for SimProcess: records fed lines, returns whatever odds the test sets."""

    def __init__(self, odds=None, status="ready"):
        self.fed = []
        self.events = []   # fed lines and ("simulate", on) switches, in order
        self.odds = odds
        self.state = status
        self.resyncs = 0

    def feed(self, line):
        self.fed.append(line)
        self.events.append(line)

    def lines_fed(self):
        return len(self.fed)

    def set_simulating(self, on):
        self.events.append(("simulate", on))

    def latest(self, max_stage=None):
        self.max_stage = max_stage
        return None if self.odds is None else json.loads(json.dumps(self.odds))

    def status(self):
        return self.state


def _odds(turn, win=0.62, line=10**9):
    return {"type": "odds", "turn": turn, "win": win, "tie": 0.04, "loss": round(0.96 - win, 4), "sims": 20000,
            "unsupported": [], "line": line}


def _game_until(tmp_path, game_turn):
    """A synthetic game whose last GameState line sets the GameEntity TURN to game_turn."""
    from tests.test_bgstate import _turn, create_game_lines
    return _synthetic_logs(tmp_path, create_game_lines() + [_turn(n) for n in range(1, game_turn + 1)])


def test_every_log_line_is_fed_to_the_simulator(tmp_path):
    root, power = _game_until(tmp_path, 2)
    sim = _StubSim()
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    assert sim.fed == power.read_text(encoding="utf-8").splitlines()


def test_odds_are_shown_during_the_combat_of_their_turn(tmp_path):
    root, power = _game_until(tmp_path, 4)               # TURN 4: combat of turn 2
    sim = _StubSim(_odds(2))
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    s = app.state()
    assert (s["in_game"], s["phase"], s["turn"]) == (True, "combat", 2)
    assert s["odds"] == _odds(2) and s["sim_status"] == "ready"
    s["odds"]["win"] = 9                                 # a copy
    assert app.state()["odds"]["win"] == 0.62


@pytest.mark.parametrize("game_turn, odds_turn", [(4, 1), (4, 3), (3, 2), (3, 1), (1, 1)])
def test_odds_are_null_outside_their_combat(tmp_path, game_turn, odds_turn):
    root, _ = _game_until(tmp_path, game_turn)
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=_StubSim(_odds(odds_turn)))
    app.tick()
    assert app.state()["odds"] is None


def test_odds_are_null_when_not_in_a_game(tmp_path):
    app = App(tmp_path / "missing", tmp_path / "games", _cards(tmp_path), sim=_StubSim(_odds(0)))
    app.tick()
    s = app.state()
    assert s["in_game"] is False and s["odds"] is None and s["sim_status"] == "ready"


def test_without_a_simulator_odds_are_null_and_the_rest_is_unchanged(tmp_path):
    root, _ = _game_until(tmp_path, 4)
    plain = App(root, tmp_path / "games", _cards(tmp_path))
    plain.tick()
    with_sim = App(root, tmp_path / "games2", _cards(tmp_path), sim=_StubSim(None, status="starting"))
    with_sim.tick()
    a, b = plain.state(), with_sim.state()
    assert a["odds"] is None and a["sim_status"] == "off"
    assert b["odds"] is None and b["sim_status"] == "starting"
    for s in (a, b):
        del s["odds"], s["sim_status"]
    assert a == b


def test_new_odds_and_status_changes_push_an_update(tmp_path):
    root, _ = _game_until(tmp_path, 4)
    sim = _StubSim(None, status="starting")
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    assert app.tick() is False                           # nothing new
    version = app.version
    sim.odds = _odds(2)                                  # the sidecar answers
    assert app.tick() is True and app.version == version + 1
    assert app.tick() is False
    sim.odds = _odds(2, win=0.5)
    assert app.tick() is True
    sim.state = "failed"
    assert app.tick() is True
    assert app.tick() is False
    sim.odds = _odds(7)                                  # for another turn: the shown odds go away
    assert app.tick() is True and app.state()["odds"] is None
    sim.odds = _odds(8)                                  # still not shown: nothing to push
    assert app.tick() is False


class _FakeSimProcess:
    made = []

    def __init__(self, binary, cards_path, **kwargs):
        self.binary, self.cards_path, self.kwargs = binary, cards_path, kwargs
        self.started = self.closed = False
        _FakeSimProcess.made.append(self)

    start_result = True

    def start(self):
        self.started = True
        return self.start_result

    def feed(self, line):
        pass

    def set_simulating(self, on):
        pass

    def lines_fed(self):
        return 0

    resyncs = 0

    def latest(self, max_stage=None):
        return None

    def status(self):
        return "starting"

    def close(self):
        self.closed = True


@pytest.fixture
def fake_sim_process(monkeypatch):
    import bgpanel.server as server
    _FakeSimProcess.made = []
    monkeypatch.setattr(_FakeSimProcess, "start_result", True)
    monkeypatch.setattr(server, "SimProcess", _FakeSimProcess)
    return _FakeSimProcess.made


def test_main_says_when_the_simulator_is_missing(monkeypatch, tmp_path, capsys, restore_signals, fake_sim_process):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel")
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games")]) == 0
    assert "未找到胜率模拟程序，胜率不显示（构建方法见 simsidecar/README.md）" in capsys.readouterr().out
    assert fake_sim_process == []
    assert [path for path, _ in server._refreshed] == [tmp_path / "cards.json"]   # no enUS download for nothing


def test_main_starts_the_simulator_with_the_english_cards_and_closes_it(monkeypatch, tmp_path, capsys,
                                                                       restore_signals, fake_sim_process):
    binary = tmp_path / "bgsim"
    binary.write_text("", encoding="utf-8")
    (tmp_path / "cards_enUS.json").write_text("[]", encoding="utf-8")
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel", sim_binary=binary)
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games")]) == 0
    assert "胜率" not in capsys.readouterr().out
    assert (tmp_path / "cards_enUS.json", {"url": server.carddb.EN_URL}) in server._refreshed
    [sim] = fake_sim_process
    assert (sim.binary, sim.cards_path, sim.started, sim.closed) == (binary, tmp_path / "cards_enUS.json", True, True)


def test_main_no_sim_skips_the_simulator(monkeypatch, tmp_path, capsys, restore_signals, fake_sim_process):
    binary = tmp_path / "bgsim"
    binary.write_text("", encoding="utf-8")
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel", sim_binary=binary)
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games"),
                        "--no-sim"]) == 0
    assert fake_sim_process == [] and "未找到胜率模拟程序" not in capsys.readouterr().out


def test_sim_binary_lives_in_the_sidecar_directory_next_to_bgpanel():
    import bgpanel.server as server
    assert server.SIM_BINARY == server.PROJECT_DIR.parent / "simsidecar" / "target" / "release" / "bgsim"



@pytest.mark.parametrize("cards, start_result, message", [
    (False, True, "缺少英文卡牌数据（cards_enUS.json 下载失败？），胜率不显示"),
    (True, False, "胜率模拟程序无法启动，胜率不显示（可重新运行 simsidecar/build.sh）"),
])
def test_main_says_why_the_simulator_did_not_start(monkeypatch, tmp_path, capsys, restore_signals, fake_sim_process,
                                                   cards, start_result, message):
    binary = tmp_path / "bgsim"
    binary.write_text("", encoding="utf-8")
    if cards:
        (tmp_path / "cards_enUS.json").write_text("[]", encoding="utf-8")
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel", sim_binary=binary)
    monkeypatch.setattr(_FakeSimProcess, "start_result", start_result)
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games")]) == 0
    out = capsys.readouterr().out
    assert message in out and "未找到胜率模拟程序" not in out
    assert len(fake_sim_process) == (1 if cards else 0)


# ---- odds belong to one game: line marks and the catch-up switch ----

def _two_games(tmp_path, game_turn):
    """Two synthetic games in one log, each up to GameEntity TURN game_turn."""
    from tests.test_bgstate import _turn, create_game_lines
    one = create_game_lines() + [_turn(n) for n in range(1, game_turn + 1)]
    return _synthetic_logs(tmp_path, one + one)


def test_odds_of_an_earlier_game_are_never_shown_in_a_later_one(tmp_path):
    root, power = _two_games(tmp_path, 4)
    lines = power.read_text(encoding="utf-8").splitlines()
    second = [i for i, l in enumerate(lines, 1) if "CREATE_GAME" in l][1]     # 1-based, as the sidecar counts
    sim = _StubSim(_odds(2, line=second - 3))              # game 1's turn-2 combat
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    s = app.state()
    assert (s["phase"], s["turn"]) == ("combat", 2) and s["odds"] is None
    sim.odds = _odds(2, line=second + 5)
    assert app.state()["odds"] == _odds(2, line=second + 5)
    sim.odds = _odds(2, line=second)                       # the CREATE_GAME line itself
    assert app.state()["odds"] is not None


def test_late_odds_for_an_old_line_are_rejected_and_odds_without_a_line_too(tmp_path):
    root, power = _game_until(tmp_path, 4)
    first = next(i for i, l in enumerate(power.read_text(encoding="utf-8").splitlines(), 1) if "CREATE_GAME" in l)
    sim = _StubSim(_odds(2, line=first - 1))
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    assert app.state()["odds"] is None
    odds = _odds(2)
    del odds["line"]
    sim.odds = odds
    assert app.state()["odds"] is None


def test_simulation_is_off_while_catching_up_and_on_for_the_chunk_that_reaches_the_end(tmp_path):
    root, power = _game_until(tmp_path, 4)
    sim = _StubSim()
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    assert sim.events == [("simulate", False)]             # from the start
    app._tailer.max_read = 300                             # read the log in several chunks
    app.catchup_bytes = 0                                  # simulate only once nothing is left unread
    for _ in range(100):
        app.tick()
        if not app._tailer.behind:
            break
    switches = [k for k, e in enumerate(sim.events) if isinstance(e, tuple)]
    assert [sim.events[k] for k in switches] == [("simulate", False), ("simulate", True)]
    assert 1 < switches[1] < len(sim.events) - 1           # backlog lines before, the last chunk after
    assert sim.fed == power.read_text(encoding="utf-8").splitlines()
    with power.open("a", encoding="utf-8") as f:           # live lines: stays on
        f.write("D 99:00:00.0000000 GameState.DebugPrintPower() - BLOCK_END\n")
    app.tick()
    assert [e for e in sim.events if isinstance(e, tuple)] == [("simulate", False), ("simulate", True)]


def test_a_resynchronised_simulator_is_reported_as_a_problem(tmp_path):
    root, _ = _game_until(tmp_path, 4)
    sim = _StubSim()
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    assert app.tick() is False
    sim.resyncs = 1
    assert app.tick() is True
    s = app.state()
    assert s["sim_resyncs"] == 1
    assert "胜率计算跟不上日志，本局暂停，下一局恢复" in s["problems"]



def test_the_last_stretch_of_old_content_is_simulated_so_a_combat_in_progress_gets_odds(tmp_path):
    root, power = _game_until(tmp_path, 4)
    size = power.stat().st_size
    sim = _StubSim()
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app._tailer.max_read = 300
    app.catchup_bytes = 700
    switched_at = None
    for _ in range(100):
        app.tick()
        if switched_at is None and ("simulate", True) in sim.events:
            switched_at = app._tailer.unread
        if not app._tailer.behind:
            break
    assert switched_at is not None and 0 < switched_at <= 700
    assert app.catchup_bytes < size
    assert App.catchup_bytes == 1 << 20


# ---- hero choices and hero statistics ----

class _StubHeroStats:
    def __init__(self, table=None, meta=None):
        self.table = table or {}
        self.meta_value = meta
        self.lookups = []
        self.refreshed = threading.Event()

    def refresh(self):
        self.refreshed.set()
        return self.meta_value is not None

    def lookup(self, base_card_id):
        self.lookups.append(base_card_id)
        row = self.table.get(base_card_id)
        return dict(row) if row is not None else None

    def meta(self):
        return None if self.meta_value is None else dict(self.meta_value)


_META = {"source": "Firestone", "mmr": 50, "period": "last-patch", "updated": "2026-12-06T12:00:00.000Z",
         "data_points": 229363, "stale": False}
_STATS = {"pick_rate": 0.58, "avg_position": 3.81, "conservative": 3.9, "top4_rate": 0.62, "win_rate": 0.14,
          "games": 17000}


def _hero_choice_game(tmp_path):
    from tests.test_bgstate import _candidate_lines, _offer_lines, create_game_lines
    return _synthetic_logs(tmp_path, create_game_lines() + _candidate_lines() + _offer_lines())


def test_decorate_names_hero_choices_falling_back_to_the_base_hero(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"id": "BG_HERO_A", "name": "甲英雄"}, {"id": "BG_HERO_B", "name": "乙英雄"}]),
                 encoding="utf-8")
    snap = {"players": [], "hero_choices": [
        {"card_id": "BG_HERO_A", "base_card_id": "BG_HERO_A", "locked": False},
        {"card_id": "BG_HERO_B_SKIN_C", "base_card_id": "BG_HERO_B", "locked": True},
        {"card_id": "BG_NOPE", "base_card_id": "BG_NOPE", "locked": False}]}
    out = decorate(snap, CardDB.from_file(p))
    assert [c["name"] for c in out["hero_choices"]] == ["甲英雄", "乙英雄", "BG_NOPE"]
    assert "name" not in snap["hero_choices"][0]


def test_state_adds_stats_per_hero_choice_and_the_meta(tmp_path):
    root, _ = _hero_choice_game(tmp_path)
    stats = _StubHeroStats({"BG_HERO_B": _STATS}, _META)
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=stats)
    assert app.tick() is True
    s = app.state()
    assert [c["card_id"] for c in s["hero_choices"]] == ["BG_HERO_B_SKIN_C2", "BG_HERO_D", "BG_HERO_A", "BG_HERO_C"]
    assert s["hero_choices"][0]["stats"] == _STATS          # looked up by the base hero
    assert [c["stats"] for c in s["hero_choices"][1:]] == [None, None, None]
    assert all("name" in c for c in s["hero_choices"])
    assert s["hero_stats_meta"] == _META
    assert "BG_HERO_B" in stats.lookups and "BG_HERO_B_SKIN_C2" not in stats.lookups
    json.dumps(s)


def test_without_hero_stats_every_stats_and_the_meta_are_null(tmp_path):
    root, _ = _hero_choice_game(tmp_path)
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    s = app.state()
    assert len(s["hero_choices"]) == 4 and all(c["stats"] is None for c in s["hero_choices"])
    assert s["hero_stats_meta"] is None
    empty = App(root, tmp_path / "games2", _cards(tmp_path), hero_stats=_StubHeroStats())
    empty.tick()
    assert empty.state()["hero_stats_meta"] is None


def test_hero_choices_and_statistics_changes_push_an_update(tmp_path):
    root, power = _hero_choice_game(tmp_path)
    stats = _StubHeroStats()
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=stats)
    app.tick()
    assert app.tick() is False
    stats.meta_value = dict(_META)                       # the background refresh found data
    assert app.tick() is True and app.tick() is False
    stats.meta_value = {**_META, "stale": True}
    assert app.tick() is True
    from tests.test_bgstate import _chosen_lines
    with power.open("a", encoding="utf-8") as f:         # the hero is picked: the choices go
        f.write("\n".join(_chosen_lines()) + "\n")
    assert app.tick() is True and app.state()["hero_choices"] == []


def test_main_refreshes_hero_and_timewarp_stats_in_the_background(monkeypatch, tmp_path, capsys, restore_signals):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel")
    stub, duo_stub, tw_stub = _StubHeroStats(), _StubHeroStats(), _StubTimewarpStats()
    made, made_tw = [], []
    monkeypatch.setattr(server, "HeroStats",
                        lambda d, **k: made.append((d, k)) or (duo_stub if k.get("mode") == "duo" else stub))
    monkeypatch.setattr(server, "TimewarpStats", lambda d, **k: made_tw.append((d, k)) or tw_stub)
    ticks = []
    def sleep(s):
        ticks.append(s)
        done = stub.refreshed.wait(5) and duo_stub.refreshed.wait(5) and tw_stub.refreshed.wait(5)
        if done or len(ticks) >= 3:                        # never hang: the asserts below say what is missing
            os.kill(os.getpid(), signal.SIGTERM)
    monkeypatch.setattr(server.time, "sleep", sleep)
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games"),
                        "--no-shell"]) == 0
    assert sorted((d, k.get("mode", "solo")) for d, k in made) == [
        (server.herostats.DEFAULT_DIR, "duo"), (server.herostats.DEFAULT_DIR, "solo")]
    assert stub.refreshed.is_set() and duo_stub.refreshed.is_set()
    (tw_dir, tw_kw), = made_tw                             # solo only: Firestone has no duos card file
    assert tw_kw.get("mode", "solo") == "solo"
    assert tw_dir == server.herostats.DEFAULT_DIR and tw_stub.refreshed.is_set()
    keep = tw_kw["keep"]                                   # only timewarped cards are kept
    assert keep.__self__.__class__ is CardDB and keep.__name__ == "is_timewarp"
    assert server.HERO_STATS_CHECK_SECONDS == 3600


def test_main_no_hero_stats_does_not_fetch(monkeypatch, tmp_path, capsys, restore_signals):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-such-Panel")
    monkeypatch.setattr(server.time, "sleep", lambda s: os.kill(os.getpid(), signal.SIGTERM))
    assert server.main(["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games"),
                        "--no-shell", "--no-hero-stats"]) == 0
    assert server._hero_stats_made == [] and server._timewarp_stats_made == []


def test_stats_loop_checks_every_source_every_interval_until_stopped():
    from bgpanel.server import keep_stats_fresh
    stub, other, stop = _StubHeroStats(), _StubTimewarpStats(), threading.Event()
    calls = []
    stub.refresh = lambda: calls.append("hero") or (stop.set() if len(calls) == 5 else None)
    other.refresh = lambda: calls.append("timewarp")
    keep_stats_fresh([stub, other], stop, interval=0.001)
    assert calls == ["hero", "timewarp", "hero", "timewarp", "hero", "timewarp"]
    stub.refresh = lambda: (_ for _ in ()).throw(RuntimeError("boom"))   # never kills the thread
    other.refresh = lambda: calls.append("after boom")                    # nor skips the next source
    stop2 = threading.Event()
    t = threading.Thread(target=keep_stats_fresh, args=([stub, other], stop2, 0.001))
    t.start(); stop2.set(); t.join(2)
    assert not t.is_alive() and calls[-1] == "after boom"


# ---- the timewarped tavern and its statistics ----

class _StubTimewarpStats(_StubHeroStats):
    def lookup(self, card_id):
        self.lookups.append(card_id)
        row = self.table.get(card_id)
        return dict(row) if row is not None else None


_TW_META = {**_META, "data_points": 467027, "kind": "timewarp"}
_TW_STATS = {"avg_position": 3.4, "impact": -0.56, "played": 14336}


def _timewarp_game(tmp_path):
    from tests.test_bgstate import TL, _in_tavern, _turn, _tl_turn, _warp_offer, create_game_lines
    lines = create_game_lines() + [TL + "CREATE_GAME", _turn(10), _tl_turn(10)] + _in_tavern()[len(create_game_lines()):]
    # the animation has caught up with turn 6's recruit: only then is the timewarped tavern on screen
    return _synthetic_logs(tmp_path, lines + _warp_offer() + [_tl_turn(11)])


def test_decorate_names_timewarp_offers(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"id": "BG_TW_A", "name": "时空扭曲甲"}]), encoding="utf-8")
    snap = {"players": [], "timewarp_offers": [{"card_id": "BG_TW_A", "tier": 3}, {"card_id": "BG_NOPE", "tier": None}]}
    out = decorate(snap, CardDB.from_file(p))
    assert out["timewarp_offers"] == [{"card_id": "BG_TW_A", "tier": 3, "name": "时空扭曲甲"},
                                      {"card_id": "BG_NOPE", "tier": None, "name": "BG_NOPE"}]
    assert "name" not in snap["timewarp_offers"][0]


def test_state_adds_stats_per_timewarp_offer_and_the_meta(tmp_path):
    root, _ = _timewarp_game(tmp_path)
    stats = _StubTimewarpStats({"BG_TW_B": _TW_STATS}, _TW_META)
    app = App(root, tmp_path / "games", _cards(tmp_path), timewarp_stats=stats)
    assert app.tick() is True
    s = app.state()
    assert [o["card_id"] for o in s["timewarp_offers"]] == ["BG_TW_A", "BG_TW_B", "BG_TW_C", "BG_TW_D"]
    assert [o["stats"] for o in s["timewarp_offers"]] == [None, _TW_STATS, None, None]
    assert all("name" in o for o in s["timewarp_offers"])
    assert stats.lookups == ["BG_TW_A", "BG_TW_B", "BG_TW_C", "BG_TW_D"]
    assert s["timewarp_stats_meta"] == _TW_META
    json.dumps(s)


def test_without_timewarp_stats_every_stats_and_the_meta_are_null(tmp_path):
    root, _ = _timewarp_game(tmp_path)
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=_StubHeroStats({}, _META))
    app.tick()
    s = app.state()
    assert len(s["timewarp_offers"]) == 4 and all(o["stats"] is None for o in s["timewarp_offers"])
    assert s["timewarp_stats_meta"] is None


def test_timewarp_offers_and_statistics_changes_push_an_update(tmp_path):
    root, power = _timewarp_game(tmp_path)
    stats = _StubTimewarpStats()
    app = App(root, tmp_path / "games", _cards(tmp_path), timewarp_stats=stats)
    app.tick()
    assert app.tick() is False
    stats.meta_value = dict(_TW_META)                    # the background refresh found data
    assert app.tick() is True and app.tick() is False
    stats.meta_value = {**_TW_META, "stale": True}
    assert app.tick() is True and app.tick() is False
    from tests.test_bgstate import _warp_chosen
    with power.open("a", encoding="utf-8") as f:         # a card is bought: it leaves the list
        f.write("\n".join(_warp_chosen(41, "BG_TW_B")) + "\n")
    assert app.tick() is True
    assert [o["card_id"] for o in app.state()["timewarp_offers"]] == ["BG_TW_A", "BG_TW_C", "BG_TW_D"]


# ---- duos: the statistics follow the game's mode ----

_DUO_META = {**_META, "data_points": 42764, "mode": "duo"}
_DUO_STATS = {**_STATS, "avg_position": 2.26, "top4_rate": None}


def _duo_lines():
    from tests.test_bgstate import G
    return [G + "GameType=GT_BATTLEGROUNDS_DUO"]


def _duo_hero_choice_game(tmp_path):
    from tests.test_bgstate import _candidate_lines, _offer_lines, create_game_lines
    return _synthetic_logs(tmp_path, create_game_lines() + _duo_lines() + _candidate_lines() + _offer_lines())


def test_state_carries_the_mode(tmp_path):
    root, _ = _hero_choice_game(tmp_path)
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    assert app.state()["mode"] == "solo"
    root, _ = _duo_hero_choice_game(tmp_path / "duo")
    app = App(root, tmp_path / "games2", _cards(tmp_path))
    app.tick()
    assert app.state()["mode"] == "duo"


def test_a_duo_game_uses_the_duo_hero_stats(tmp_path):
    root, _ = _duo_hero_choice_game(tmp_path)
    solo = _StubHeroStats({"BG_HERO_B": _STATS}, _META)
    duo = _StubHeroStats({"BG_HERO_B": _DUO_STATS}, _DUO_META)
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=solo, duo_hero_stats=duo)
    app.tick()
    s = app.state()
    assert s["hero_choices"][0]["stats"] == _DUO_STATS and s["hero_stats_meta"] == _DUO_META
    assert solo.lookups == [] and "BG_HERO_B" in duo.lookups


def test_a_solo_game_keeps_the_solo_hero_stats(tmp_path):
    root, _ = _hero_choice_game(tmp_path)
    solo = _StubHeroStats({"BG_HERO_B": _STATS}, _META)
    duo = _StubHeroStats({"BG_HERO_B": _DUO_STATS}, _DUO_META)
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=solo, duo_hero_stats=duo)
    app.tick()
    s = app.state()
    assert s["hero_choices"][0]["stats"] == _STATS and s["hero_stats_meta"] == _META
    assert duo.lookups == []


def test_a_duo_game_without_duo_hero_stats_shows_none(tmp_path):
    root, _ = _duo_hero_choice_game(tmp_path)
    solo = _StubHeroStats({"BG_HERO_B": _STATS}, _META)
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=solo)
    app.tick()
    s = app.state()
    assert all(c["stats"] is None for c in s["hero_choices"]) and s["hero_stats_meta"] is None


def test_a_duo_game_shows_no_timewarp_stats(tmp_path):
    from tests.test_bgstate import TL, _in_tavern, _turn, _tl_turn, _warp_offer, create_game_lines
    head = create_game_lines() + _duo_lines()
    lines = head + [TL + "CREATE_GAME", _turn(10), _tl_turn(10)] + _in_tavern()[len(create_game_lines()):]
    root, _ = _synthetic_logs(tmp_path, lines + _warp_offer() + [_tl_turn(11)])
    stats = _StubTimewarpStats({"BG_TW_B": _TW_STATS}, _TW_META)
    app = App(root, tmp_path / "games", _cards(tmp_path), timewarp_stats=stats)
    app.tick()
    s = app.state()
    assert s["mode"] == "duo" and len(s["timewarp_offers"]) == 4
    assert all(o["stats"] is None for o in s["timewarp_offers"]) and s["timewarp_stats_meta"] is None
    assert stats.lookups == []


def test_duo_hero_statistics_changes_push_an_update(tmp_path):
    root, _ = _hero_choice_game(tmp_path)
    duo = _StubHeroStats()
    app = App(root, tmp_path / "games", _cards(tmp_path), hero_stats=_StubHeroStats(), duo_hero_stats=duo)
    app.tick()
    assert app.tick() is False
    duo.meta_value = dict(_DUO_META)
    assert app.tick() is True and app.tick() is False


# ---- the next-next opponent prediction ----

def test_decorate_names_the_heroes_of_the_next_next_candidates(tmp_path):
    p = tmp_path / "c.json"; p.write_text(json.dumps([{"id": "H2", "name": "二号英雄"}]), encoding="utf-8")
    snap = {"turn": 3, "players": [{"player_id": 1, "hero": "H1", "last_board": None},
                                   {"player_id": 2, "hero": "H2", "last_board": None}],
            "next_next": {"turn": 4, "certain": False, "candidates": [2, 7], "ghost_possible": True, "basis": "recent"}}
    out = decorate(snap, CardDB.from_file(p))
    assert out["next_next"]["heroes"] == [{"player_id": 2, "hero_name": "二号英雄"}, {"player_id": 7, "hero_name": ""}]
    assert "heroes" not in snap["next_next"]
    assert decorate({"turn": 3, "players": [], "next_next": None}, CardDB.from_file(p))["next_next"] is None


def test_a_new_next_next_prediction_pushes_an_update(tmp_path):
    from tests.test_bgstate import _announce, _turn, create_game_lines
    root, power = _synthetic_logs(tmp_path, create_game_lines() + [_turn(1)])
    app = App(root, tmp_path / "games", _cards(tmp_path))
    app.tick()
    assert app.state()["next_next"] is None and app.tick() is False
    with power.open("a", encoding="utf-8") as f:
        f.write(_announce(2) + "\n")
    assert app.tick() is True
    s = app.state()
    assert s["next_next"]["candidates"] == [2] and s["next_next"]["heroes"] == [{"player_id": 2, "hero_name": "HERO_OTHER"}]


# ---- leaderboard ratings of the opponents met ----

class _StubRatings:
    def __init__(self, table=None, meta=None):
        self.table = table or {}
        self.meta_value = meta
        self.lookups = []
        self.pending = False
        self.adopted = 0

    def refresh(self):
        return bool(self.table)

    def adopt(self):
        self.adopted += 1
        was, self.pending = self.pending, False
        return was

    def lookup(self, name, mode):
        self.lookups.append((name, mode))
        return dict(self.table.get(name, {"state": "unranked", "short": False, "season": 19, "floor": 8000}))

    def meta(self):
        return self.meta_value


_RATINGS_META = {"source": "Blizzard", "region": "US", "boards": [], "stale": False, "loading": False}


def _named_game(name="Rival"):
    from tests.test_bgstate import _next_opp, _renamed, _turn, create_game_lines
    return create_game_lines() + [_turn(1), _next_opp(2), _turn(2), _renamed(name)]


def test_state_gives_named_opponents_their_rating_and_sums_up_the_lobby(tmp_path):
    hit = {"state": "unique", "short": False, "basis": "last", "season": 19, "ratings": [9026], "count": 1}
    boards = _StubRatings({"Rival": hit}, dict(_RATINGS_META))
    root, _ = _synthetic_logs(tmp_path, _named_game())
    app = App(root, tmp_path / "games", _cards(tmp_path), ratings=boards)
    app.tick()
    s = app.state()
    by_id = {p["player_id"]: p for p in s["players"]}
    assert by_id[2]["rating"] == hit and by_id[1]["rating"] is None
    assert boards.lookups == [("Rival", "solo")]                 # only names of opponents met are looked up
    assert s["ratings_meta"] == _RATINGS_META
    assert s["lobby_ratings"] == {"seen": 1, "ranked": 1, "median": 9026, "basis": "last"}


def test_state_without_ratings_or_names_has_empty_rating_fields(tmp_path):
    from tests.test_bgstate import _turn, create_game_lines
    root, _ = _synthetic_logs(tmp_path, create_game_lines() + [_turn(1)])
    plain = App(root, tmp_path / "games", _cards(tmp_path))
    plain.tick()
    s = plain.state()
    assert all(p["rating"] is None for p in s["players"]) and s["ratings_meta"] is None and s["lobby_ratings"] is None
    boards = _StubRatings(meta=dict(_RATINGS_META))
    app = App(root, tmp_path / "games2", _cards(tmp_path), ratings=boards)
    app.tick()
    assert app.state()["lobby_ratings"] is None and boards.lookups == []


def test_unranked_and_same_name_opponents_count_in_the_lobby_summary(tmp_path):
    boards = _StubRatings({"Rival": {"state": "same_name", "short": False, "basis": "current", "season": 20,
                                     "ratings": [9400, 8100], "count": 2}})
    root, _ = _synthetic_logs(tmp_path, _named_game())
    app = App(root, tmp_path / "games", _cards(tmp_path), ratings=boards)
    app.tick()
    assert app.state()["lobby_ratings"] == {"seen": 1, "ranked": 1, "median": None, "basis": "current"}
    other = _StubRatings()
    app2 = App(root, tmp_path / "games2", _cards(tmp_path), ratings=other)
    app2.tick()
    assert app2.state()["lobby_ratings"] == {"seen": 1, "ranked": 0, "median": None, "basis": None}


def test_the_placeholders_own_card_names_are_never_looked_up(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"id": "TB_BaconShopBob", "name": "调酒师鲍勃"}]), encoding="utf-8")
    boards = _StubRatings()
    root, _ = _synthetic_logs(tmp_path, _named_game("调酒师鲍勃"))
    app = App(root, tmp_path / "games", CardDB.from_file(p), ratings=boards)
    app.tick()
    assert boards.lookups == [] and app.state()["lobby_ratings"] is None


def test_new_boards_are_adopted_between_games_only_and_a_new_meta_pushes_an_update(tmp_path):
    boards = _StubRatings()
    root, power = _synthetic_logs(tmp_path, _named_game())
    app = App(root, tmp_path / "games", _cards(tmp_path), ratings=boards)
    app.tick()
    boards.pending = True
    assert app.tick() is False and boards.adopted == 0          # in a game: the numbers stay put
    boards.meta_value = dict(_RATINGS_META)
    assert app.tick() is True and app.tick() is False
    with power.open("a", encoding="utf-8") as f:
        f.write("D 00:00:10.0000000 GameState.DebugPrintPower() - TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE \n")
    assert app.tick() is True and boards.pending is False


def test_the_players_met_are_recorded_when_the_game_is_archived(tmp_path):
    hit = {"state": "unique", "short": False, "basis": "last", "season": 19, "ratings": [9026], "count": 1}
    root, power = _synthetic_logs(tmp_path, _named_game() + [
        "D 00:00:10.0000000 GameState.DebugPrintPower() - TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE "])
    path = tmp_path / "enc" / "encounters.json"
    app = App(root, tmp_path / "games", _cards(tmp_path), ratings=_StubRatings({"Rival": hit}), encounters_path=path)
    app.tick()
    games = json.loads(path.read_text(encoding="utf-8"))["games"]
    assert len(games) == 1 and games[0]["mode"] == "solo"
    assert [(p["name"], p["rating"]["ratings"]) for p in games[0]["players"]] == [("Rival", [9026])]
    plain = App(root, tmp_path / "games2", _cards(tmp_path))   # no path given: nothing is recorded anywhere
    plain.tick()
    assert len(json.loads(path.read_text(encoding="utf-8"))["games"]) == 1


def test_main_makes_the_rating_boards_unless_told_not_to(monkeypatch, tmp_path, capsys, restore_signals):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-shell")
    monkeypatch.setattr(server.time, "sleep", lambda s: (_ for _ in ()).throw(KeyboardInterrupt))
    base = ["--port", "0", "--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games"), "--no-shell"]
    assert server.main(base) == 0
    assert len(server._rating_boards_made) == 1
    assert server.main(base + ["--no-ratings"]) == 0
    assert len(server._rating_boards_made) == 1


# ---- a reconnect writes the game anew: still one game, one archive ----

def test_reconnect_keeps_one_game_and_one_archive(tmp_path):
    from tests.test_bgstate import P, _turn, create_game_lines, reconnect_lines
    first = create_game_lines() + [_turn(1), _turn(2), _turn(3)]
    second = reconnect_lines(3) + [_turn(4)]
    root, power = _synthetic_logs(tmp_path, first)
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick()
    app._problem("本局的问题")
    with power.open("a", encoding="utf-8") as f:
        f.write("\n".join(second) + "\n")
    app.tick()
    s = app.state()
    assert s["game_index"] == 1 and s["turn"] == 2 and s["phase"] == "combat"
    assert "本局的问题" in s["problems"]
    assert not games.exists()                                 # 还在同一局里，没有存档
    app.close()
    logs = list(games.glob("*.log"))
    assert len(logs) == 1 and len(list(games.glob("*.json"))) == 1
    assert logs[0].read_text(encoding="utf-8").splitlines() == first + second


def test_reconnect_split_across_reads_is_still_one_game(tmp_path):
    from tests.test_bgstate import _turn, create_game_lines, reconnect_lines
    first = create_game_lines() + [_turn(1)]
    second = reconnect_lines(3)
    root, power = _synthetic_logs(tmp_path, first + second[:3])  # 读到这里还分不出是不是重连
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick()
    with power.open("a", encoding="utf-8") as f:
        f.write("\n".join(second[3:]) + "\n")
    app.tick()
    app.close()
    logs = list(games.glob("*.log"))
    assert len(logs) == 1 and logs[0].read_text(encoding="utf-8").splitlines() == first + second
    assert app.state()["game_index"] == 1


def test_close_right_after_create_game_still_archives_the_game_before(tmp_path):
    from tests.test_bgstate import _turn, create_game_lines
    first = create_game_lines() + [_turn(1)]
    root, power = _synthetic_logs(tmp_path, first + create_game_lines()[:1])
    games = tmp_path / "games"
    app = App(root, games, _cards(tmp_path))
    app.tick()
    app.close()
    logs = sorted(games.glob("*.log"))
    assert [l.read_text(encoding="utf-8").splitlines() for l in logs] == [first, create_game_lines()[:1]]


# ---- cards whose text changed after their simulation was checked ----

def test_a_fight_with_a_changed_card_is_marked_and_the_others_are_not(tmp_path):
    root, _ = _game_until(tmp_path, 4)
    changes = [{"id": "BG23_017", "name": "鲜血勇士"}, {"id": "BG_OTHER", "name": "别的牌"}]
    with_card = {**_odds(2), "minions": ["BG26_800", "BG23_017"]}
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=_StubSim(with_card), card_changes=changes)
    app.tick()
    s = app.state()
    assert s["odds"]["changed"] == [{"id": "BG23_017", "name": "鲜血勇士"}] and s["card_changes"] == 2
    without = {**_odds(2), "minions": ["BG26_800"]}
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=_StubSim(without), card_changes=changes)
    app.tick()
    assert app.state()["odds"] == without
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=_StubSim(with_card))
    app.tick()
    assert app.state()["odds"] == with_card and app.state()["card_changes"] == 0


# ---- duos: only the odds of the setup windows already played out on screen ----

def test_duos_asks_for_the_odds_up_to_the_windows_shown_and_solo_for_the_latest(tmp_path):
    from tests.test_bgstate import G, P, TL, _tl_turn, _turn, create_game_lines
    duo = [G + "GameType=GT_BATTLEGROUNDS_DUO"]
    window = lambda prefix: [prefix + "TAG_CHANGE Entity=GameEntity tag=3533 value=1 ",
                             prefix + "TAG_CHANGE Entity=GameEntity tag=3533 value=0 "]
    lines = (create_game_lines() + duo + [TL + "CREATE_GAME", _turn(1), _tl_turn(1), _turn(2)]
             + window(P) + window(P) + window(P))
    root, power = _synthetic_logs(tmp_path, lines)
    sim = _StubSim({**_odds(1), "duo": True, "scope": "round", "stage": 1})
    app = App(root, tmp_path / "games", _cards(tmp_path), sim=sim)
    app.tick()
    s = app.state()
    assert (s["mode"], s["phase"], s["duo_windows_shown"]) == ("duo", "combat", 0)
    assert sim.max_stage == 1 and s["odds"]["stage"] == 1     # the log is three windows in; the screen is not
    with power.open("a", encoding="utf-8") as f:
        f.write("\n".join([_tl_turn(2)] + window(TL) + window(TL)) + "\n")
    app.tick()
    assert app.state()["duo_windows_shown"] == 2 and sim.max_stage == 2
    solo_root, _ = _game_until(tmp_path / "solo", 4)
    solo = _StubSim(_odds(2))
    app = App(solo_root, tmp_path / "games2", _cards(tmp_path), sim=solo)
    app.tick(); app.state()
    assert solo.max_stage is None


# ---- the update check at startup ----

def test_main_reports_a_new_version_in_the_background_unless_told_not_to(monkeypatch, tmp_path, capsys,
                                                                          restore_signals):
    server = _quiet_main(monkeypatch, tmp_path, tmp_path / "no-shell")
    found = {"behind": 2, "branch": "origin/main", "subjects": ["双打整轮胜率"], "dirty": False}
    monkeypatch.setattr(server.updatecheck, "check", lambda *a, **k: server._update_checks.append(1) or found)
    monkeypatch.setattr(server.time, "sleep", lambda s: (_ for _ in ()).throw(KeyboardInterrupt))
    base = ["--logs", str(tmp_path / "Logs"), "--archive", str(tmp_path / "games"), "--port", "0", "--no-shell",
            "--no-sim", "--no-hero-stats", "--no-ratings"]
    assert server.main(base) == 0
    pause = threading.Event().wait            # (time.sleep is patched above)
    for _ in range(200):                      # the report comes from its own thread
        if server._update_checks:
            break
        pause(0.01)
    pause(0.05)
    out = capsys.readouterr().out
    assert len(server._update_checks) == 1
    assert "插件有新版本：落后 origin/main 2 个提交" in out and "tools/update.sh" in out
    assert server.main(base + ["--no-update-check"]) == 0
    pause(0.05)
    assert len(server._update_checks) == 1 and "新版本" not in capsys.readouterr().out
    monkeypatch.setattr(server.updatecheck, "check", lambda *a, **k: 1 / 0)
    server._report_update()                   # a failing check says nothing and does not raise
    assert capsys.readouterr().out == ""


# ---- 阵容表 ----

class _FakeComps:
    def comps(self):
        return [{"id": "undead_overflow", "name_en": "Undead Overflow", "patch": "37.2.0", "power": "S",
                 "difficulty": "Easy", "sign_en": "", "cards": [{"card_id": "X_1", "role": "CORE", "name_en": ""}]}]

    def meta(self):
        return {"source": "Firestone", "patch": "37.2.0", "comps": 1, "stale": False}


def test_state_carries_the_compositions_and_not_the_raw_card_lists(tmp_path, real_log):
    root, _ = _logs(tmp_path, real_log)
    app = App(root, tmp_path / "games", _cards(tmp_path), comp_list=_FakeComps())
    app.tick()
    s = app.state()
    assert [c["id"] for c in s["comps"]] == ["undead_overflow"] and s["comps"][0]["name"] == "亡灵溢出"
    assert s["comps_meta"]["patch"] == "37.2.0"
    assert set(s["lobby_tribes"]) == {"seen", "complete"}
    assert "shop_cards" not in s and "held_cards" not in s
    json.dumps(s)


def test_state_without_a_composition_list_has_none(tmp_path):
    app = App(tmp_path / "missing", tmp_path / "games", _cards(tmp_path))
    s = app.state()
    assert s["comps"] == [] and s["comps_meta"] is None and s["lobby_tribes"] == {"seen": [], "complete": False}
