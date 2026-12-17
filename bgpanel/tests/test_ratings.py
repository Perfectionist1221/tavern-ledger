import gzip
import json
import urllib.parse

import pytest

from bgpanel import encounters, ratings
from bgpanel.ratings import CURRENT, LAST, RatingBoards
from tests.test_herostats import Clock, FakeOpener

BASE = ratings.BASE_URL


def url(page, mode="solo", season=None, region="US"):
    query = {"region": region, "leaderboardId": ratings.BOARD_IDS[mode], "page": page}
    if season is not None:
        query["seasonId"] = season
    return BASE + "?" + urllib.parse.urlencode(query)


def page(rows, season=20, pages=1):
    return json.dumps({"seasonId": season, "region": "US", "leaderboard": {
        "rows": [{"rank": k + 1, "accountid": name, "rating": rating} for k, (name, rating) in enumerate(rows)],
        "columns": ["rank", "accountid", "rating"], "pagination": {"totalPages": pages, "totalSize": 25 * pages}},
        "seasonMetaData": {"padding": "x" * 100}}).encode()


def answers(solo_now=(("Alpha", 9234),), solo_last=(("Bravo", 9026), ("Twin", 9400), ("Twin", 8100), ("Abc", 8000)),
            duo_now=(), duo_last=(("Delta", 8300),)):
    return {url(1): page(solo_now), url(1, season=19): page(solo_last, season=19),
            url(1, "duo"): page(duo_now), url(1, "duo", season=19): page(duo_last, season=19)}


def make(tmp_path, table, clock=None, region="US", **kw):
    opener = FakeOpener(table)
    sleeps = []
    boards = RatingBoards(tmp_path / "cache", lambda: region, opener=opener, clock=clock or Clock(),
                          sleep=sleeps.append, **kw)
    return boards, opener, sleeps


def test_downloads_both_seasons_of_both_modes_and_looks_names_up(tmp_path):
    boards, opener, _ = make(tmp_path, answers())
    assert boards.meta() is None
    assert boards.refresh() is True
    assert boards.lookup("Alpha", "solo") == {"state": "unique", "short": False, "basis": CURRENT, "season": 20,
                                               "ratings": [9234], "count": 1}
    last = boards.lookup("Bravo", "solo")
    assert (last["state"], last["basis"], last["season"], last["ratings"]) == ("unique", LAST, 19, [9026])
    twin = boards.lookup("Twin", "solo")
    assert (twin["state"], twin["ratings"], twin["count"]) == ("same_name", [9400, 8100], 2)
    assert boards.lookup("Abc", "solo")["short"] is True
    assert boards.lookup("Nobody", "solo") == {"state": "unranked", "short": False, "season": 19, "floor": 8000}
    assert boards.lookup("alpha", "solo")["state"] == "unranked"       # exact match only
    assert boards.lookup("", "solo") is None and boards.lookup(None, "solo") is None
    meta = boards.meta()
    assert meta["region"] == "US" and meta["stale"] is False and meta["loading"] is False
    assert {(b["mode"], b["basis"], b["season"], b["players"]) for b in meta["boards"]} == {
        ("solo", CURRENT, 20, 1), ("solo", LAST, 19, 4), ("duo", CURRENT, 20, 0), ("duo", LAST, 19, 1)}


def test_duos_use_the_duos_boards_and_hint_at_last_seasons_solo_board(tmp_path):
    boards, _, _ = make(tmp_path, answers())
    boards.refresh()
    assert boards.lookup("Delta", "duo")["ratings"] == [8300]
    bravo = boards.lookup("Bravo", "duo")
    assert bravo["state"] == "unranked" and bravo["solo_last"] == [9026]
    assert "solo_last" not in boards.lookup("Bravo", "solo")


def test_requests_say_only_region_board_season_and_page(tmp_path):
    boards, opener, _ = make(tmp_path, answers())
    boards.refresh()
    assert opener.requests
    for full_url, headers, timeout in opener.requests:
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(full_url).query)
        assert set(query) <= {"region", "leaderboardId", "page", "seasonId"}
        assert {k.lower() for k in headers} == {"user-agent", "accept-encoding"}
        assert timeout
        for name in ("Alpha", "Bravo", "Twin", "Delta"):
            assert name not in full_url


def test_every_page_is_downloaded_with_a_pause_between_pages(tmp_path):
    table = answers()
    table[url(1, season=19)] = page([("A1", 9000)], season=19, pages=3)
    table[url(2, season=19)] = gzip.compress(page([("A2", 8500)], season=19, pages=3))
    table[url(3, season=19)] = page([("A3", 8000)], season=19, pages=3)
    boards, _, sleeps = make(tmp_path, table, interval_s=0.5)
    boards.refresh()
    assert [boards.lookup(n, "solo")["ratings"] for n in ("A1", "A2", "A3")] == [[9000], [8500], [8000]]
    assert sleeps == [0.5, 0.5]


def test_a_fresh_cache_needs_no_network_and_an_old_one_only_the_current_board(tmp_path):
    clock = Clock()
    make(tmp_path, answers(), clock=clock)[0].refresh()
    again, opener, _ = make(tmp_path, answers(), clock=clock)
    clock.t += 3600
    assert again.refresh() is True and opener.requests == []
    assert again.lookup("Bravo", "solo")["ratings"] == [9026]
    clock.t += 20 * 3600
    late, opener, _ = make(tmp_path, answers(solo_now=(("Alpha", 9300),)), clock=clock)
    late.refresh()
    assert late.lookup("Alpha", "solo")["ratings"] == [9234]    # the cache, until adopt()
    assert late.adopt() is True and late.adopt() is False
    assert late.lookup("Alpha", "solo")["ratings"] == [9300]
    assert all("seasonId" not in u for u, _, _ in opener.requests)  # last season's final board: only once


def test_a_failed_page_keeps_the_old_board_after_three_tries(tmp_path):
    clock = Clock()
    make(tmp_path, answers(), clock=clock)[0].refresh()
    clock.t += 30 * 3600
    table = answers()
    table[url(1)] = page([("Alpha", 9300)], pages=2)
    table[url(2)] = None  # offline
    boards, opener, _ = make(tmp_path, table, clock=clock)
    assert boards.refresh() is True
    assert boards.adopt() is True  # the duos board did download
    assert boards.lookup("Alpha", "solo")["ratings"] == [9234] and boards.meta()["stale"] is True
    assert sum(1 for u, _, _ in opener.requests if u == url(2)) == 3


def test_no_network_and_no_cache_gives_unknown(tmp_path):
    boards, _, _ = make(tmp_path, {})
    assert boards.refresh() is False
    assert boards.lookup("Alpha", "solo") == {"state": "unknown", "short": False}
    assert boards.meta() is None


def test_without_last_seasons_board_a_miss_is_unknown_not_unranked(tmp_path):
    table = answers()
    table[url(1, season=19)] = None
    boards, _, _ = make(tmp_path, table)
    boards.refresh()
    assert boards.lookup("Alpha", "solo")["state"] == "unique"
    assert boards.lookup("Nobody", "solo")["state"] == "unknown"


def test_a_new_season_downloads_its_last_board_and_drops_older_files(tmp_path):
    clock = Clock()
    make(tmp_path, answers(), clock=clock)[0].refresh()
    clock.t += 30 * 3600
    table = {url(1): page([("New", 8200)], season=21), url(1, season=20): page([("Alpha", 12000)], season=20),
             url(1, "duo"): page([], season=21), url(1, "duo", season=20): page([], season=20)}
    boards, _, _ = make(tmp_path, table, clock=clock)
    boards.refresh()
    boards.adopt()
    assert boards.lookup("New", "solo")["basis"] == CURRENT
    alpha = boards.lookup("Alpha", "solo")
    assert (alpha["basis"], alpha["season"], alpha["ratings"]) == (LAST, 20, [12000])
    names = sorted(p.name for p in (tmp_path / "cache").glob("ratings_US_solo_*.json"))
    assert names == ["ratings_US_solo_s20.json", "ratings_US_solo_s21.json"]
    restarted, opener, _ = make(tmp_path, {}, clock=clock)
    restarted.refresh()
    assert opener.requests == [] and restarted.lookup("Alpha", "solo")["season"] == 20


def test_an_unknown_region_asks_nothing(tmp_path):
    for region in (None, "CN", "xx"):
        boards, opener, _ = make(tmp_path, answers(), region=region)
        assert boards.refresh() is False and opener.requests == []


@pytest.mark.parametrize("body", [b"", b"not json", b"[]", b'{"seasonId": 20}', gzip.compress(b"{")[:-4],
                                  json.dumps({"seasonId": "20", "leaderboard": {"rows": [], "pagination": {"totalPages": 1}}}).encode(),
                                  json.dumps({"seasonId": 20, "leaderboard": {"rows": {}, "pagination": {"totalPages": 1}}}).encode()])
def test_broken_bodies_never_raise(tmp_path, body):
    boards, _, _ = make(tmp_path, {url(1): body, url(1, "duo"): body})
    assert boards.refresh() is False and boards.lookup("Alpha", "solo")["state"] == "unknown"


def test_rows_with_bad_fields_are_skipped(tmp_path):
    body = json.loads(page([("Good", 9000)]))
    body["leaderboard"]["rows"] += [{"accountid": "", "rating": 9000}, {"accountid": "X", "rating": "9000"},
                                    {"accountid": 5, "rating": 1}, "junk", {"accountid": "Neg", "rating": -1}]
    table = answers()
    table[url(1)] = json.dumps(body).encode()
    boards, _, _ = make(tmp_path, table)
    boards.refresh()
    assert boards.lookup("Good", "solo")["ratings"] == [9000]
    assert boards.lookup("Neg", "solo")["state"] == "unranked" and boards.lookup("X", "solo")["state"] == "unranked"


def test_read_region_takes_the_newest_sessions_region_line(tmp_path):
    assert ratings.read_region(tmp_path / "missing") is None
    import os
    for k, (name, text) in enumerate([("Hearthstone_2026_12_06_00_00_00", "I 00:00:01 Region: EU\n"),
                                      ("Hearthstone_2026_12_07_00_00_00", "x\nI 00:00:01.123 Region: US\ny\n")]):
        d = tmp_path / "Logs" / name
        d.mkdir(parents=True)
        (d / "Hearthstone.log").write_text(text, encoding="utf-8")
        os.utime(d, (1000 + k, 1000 + k))
    assert ratings.read_region(tmp_path / "Logs") == "US"
    (tmp_path / "Logs" / "Hearthstone_2026_12_07_00_00_00" / "Hearthstone.log").write_text("Region: CN\n")
    assert ratings.read_region(tmp_path / "Logs") is None
    for asia in ("AP", "KR", "TW"):            # 亚服可能按战网的区域代码记
        (tmp_path / "Logs" / "Hearthstone_2026_12_07_00_00_00" / "Hearthstone.log").write_text(f"Region: {asia}\n")
        assert ratings.read_region(tmp_path / "Logs") == "AP"


# ---- the local record of the players met ----

def _state(name="Someone", place=3):
    return {"mode": "solo", "players": [
        {"player_id": 1, "name": None, "is_local": True, "is_teammate": False, "hero": "H1", "place": 1,
         "record": {"won": 0, "lost": 0, "tied": 0}, "rating": None},
        {"player_id": 2, "name": name, "is_local": False, "is_teammate": False, "hero": "H2", "place": place,
         "record": {"won": 2, "lost": 1, "tied": 0},
         "rating": {"state": "unique", "basis": LAST, "season": 19, "ratings": [9026], "short": False}},
        {"player_id": 3, "name": None, "is_local": False, "is_teammate": False, "hero": "H3", "place": 5,
         "record": {"won": 0, "lost": 0, "tied": 0}, "rating": None}]}


def test_encounters_keep_one_entry_per_game_and_drop_old_ones(tmp_path):
    path, clock = tmp_path / "enc" / "encounters.json", Clock()
    players = encounters.entries(_state())
    assert players == [{"name": "Someone", "hero": "H2", "place": 3, "won": 2, "lost": 1, "tied": 0,
                        "rating": {"state": "unique", "basis": LAST, "season": 19, "ratings": [9026]}}]
    assert encounters.record(path, "game-a", "solo", players, clock=clock) is True
    clock.t += 60 * 86400
    assert encounters.record(path, "game-b", "solo", encounters.entries(_state("Other")), clock=clock)
    assert encounters.record(path, "game-b", "solo", encounters.entries(_state("Other", place=2)), clock=clock)
    games = json.loads(path.read_text(encoding="utf-8"))["games"]
    assert [(g["key"], g["players"][0]["place"]) for g in games] == [("game-a", 3), ("game-b", 2)]
    clock.t += 40 * 86400
    encounters.record(path, "game-c", "duo", encounters.entries(_state("Third")), clock=clock)
    assert [g["key"] for g in json.loads(path.read_text(encoding="utf-8"))["games"]] == ["game-b", "game-c"]


def test_encounters_survive_a_broken_file(tmp_path):
    path = tmp_path / "encounters.json"
    path.write_text("{broken", encoding="utf-8")
    assert encounters.record(path, "k", "solo", encounters.entries(_state())) is True
    assert len(json.loads(path.read_text(encoding="utf-8"))["games"]) == 1
