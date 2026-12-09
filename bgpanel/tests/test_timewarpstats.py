import gzip
import json
import urllib.error

import pytest

from bgpanel import timewarpstats
from bgpanel.timewarpstats import TimewarpStats
from tests.test_herostats import Clock, FakeOpener

BASE = "https://static.zerotoheroes.com/api/bgs/card-stats"
M50 = BASE + "/mmr-50/last-patch/overview-from-hourly.gz.json"
M25 = BASE + "/mmr-25/last-patch/overview-from-hourly.gz.json"
WARPED = {"TW_A", "TW_B", "TW_BAD", "TW_TURNS"}


def turn(n, played, avg=3.2, other=4.1, total_other=900):
    return {"turn": n, "totalPlayed": played, "averagePlacement": avg, "totalOther": total_other,
            "averagePlacementOther": other}


def card(card_id="TW_A", played=14336, avg=3.40, other=3.96):
    return {"cardId": card_id, "totalPlayed": played, "averagePlacement": avg, "averagePlacementOther": other,
            "turnStats": [turn(6, 900, 2.0, 5.4), turn(9, 900, 3.1, 3.6)]}


def payload(cards=None, data_points=467027, updated="2026-12-06T12:00:00.000Z"):
    return json.dumps({"cardStats": [card(), card("PLAIN")] if cards is None else cards,
                       "lastUpdateDate": updated, "dataPoints": data_points, "timePeriod": "last-patch"}).encode()


def make(tmp_path, answers, clock=None, keep=WARPED.__contains__, **kw):
    opener = FakeOpener(answers)
    return TimewarpStats(tmp_path / "cache", opener=opener, clock=clock or Clock(), keep=keep, **kw), opener


def test_uses_the_whole_game_numbers_never_the_turn_rows(tmp_path):
    ts, _ = make(tmp_path, {M50: payload()})
    assert ts.refresh() is True
    assert ts.lookup("TW_A") == pytest.approx({"avg_position": 3.40, "impact": 3.40 - 3.96, "played": 14336})


@pytest.mark.parametrize("played, has_data", [(49, False), (50, True), (0, False)])
def test_a_card_played_under_50_times_has_no_data(tmp_path, played, has_data):
    ts, _ = make(tmp_path, {M50: payload([card("TW_B", played=played), card()])})
    ts.refresh()
    assert (ts.lookup("TW_B") is not None) is has_data


def test_impact_sign(tmp_path):
    ts, _ = make(tmp_path, {M50: payload([card("TW_A", avg=3.40, other=3.96), card("TW_B", avg=4.47, other=3.89)])})
    ts.refresh()
    assert ts.lookup("TW_A")["impact"] < 0 and ts.lookup("TW_B")["impact"] > 0
    assert ts.lookup("TW_B")["impact"] == pytest.approx(0.58)


def test_only_timewarped_cards_are_kept(tmp_path):
    ts, _ = make(tmp_path, {M50: payload()})
    ts.refresh()
    assert ts.lookup("PLAIN") is None and ts.lookup("TW_A") is not None
    everything, _ = make(tmp_path / "b", {M50: payload()}, keep=None)
    everything.refresh()
    assert everything.lookup("PLAIN") is not None


def test_meta_has_the_timewarp_kind_and_the_tier_actually_used(tmp_path):
    ts, opener = make(tmp_path, {M50: payload()})
    ts.refresh()
    assert ts.meta() == {"source": "Firestone", "mmr": 50, "period": "last-patch", "kind": "timewarp",
                         "updated": "2026-12-06T12:00:00.000Z", "data_points": 467027, "stale": False,
                         "mode": "solo"}
    (url, headers, timeout), = opener.requests
    assert url == M50 and headers == {"User-agent": "bgpanel"} and timeout == 15


@pytest.mark.parametrize("missing", [urllib.error.HTTPError(M50, 404, "Not Found", {}, None), None, b"{oops"])
def test_falls_back_to_the_top_25_percent_when_the_top_50_file_is_unavailable(tmp_path, missing):
    ts, opener = make(tmp_path, {M50: missing, M25: payload([card("TW_B")])})
    assert ts.refresh() is True
    assert [r[0] for r in opener.requests] == [M50, M25]
    assert ts.meta()["mmr"] == 25 and ts.lookup("TW_B") is not None


def test_never_asks_for_25_while_50_is_there(tmp_path):
    ts, opener = make(tmp_path, {M50: payload()})
    ts.refresh()
    assert [r[0] for r in opener.requests] == [M50]


def test_cache_etag_and_304(tmp_path):
    clock = Clock()
    ts, opener = make(tmp_path, {M50: (payload(), 'W/"abc"')}, clock=clock)
    ts.refresh()
    clock.t += 6 * 3600 + 1
    opener.answers[M50] = 304
    assert ts.refresh() and opener.requests[-1][1].get("If-none-match") == 'W/"abc"'
    assert ts.meta()["stale"] is False
    files = sorted(p.name for p in (tmp_path / "cache").iterdir())
    assert files == ["card_stats_mmr-50_last-patch.json", "card_stats_mmr-50_last-patch.meta.json"]
    again, opener2 = make(tmp_path, {}, clock=clock)             # restart while the cache is fresh
    assert again.refresh() and opener2.requests == [] and again.lookup("TW_A") is not None


def test_network_failure_keeps_the_old_cache_marked_stale(tmp_path):
    clock = Clock()
    ts, _ = make(tmp_path, {M50: payload()}, clock=clock)
    ts.refresh()
    clock.t += 7 * 3600
    later, _ = make(tmp_path, {M50: None, M25: None}, clock=clock)
    assert later.refresh() is True
    assert later.meta()["stale"] is True and later.meta()["mmr"] == 50 and later.lookup("TW_A") is not None


def test_no_cache_and_no_network_means_no_data(tmp_path):
    ts, _ = make(tmp_path, {M50: None, M25: TimeoutError()})
    assert ts.refresh() is False and ts.meta() is None and ts.lookup("TW_A") is None


@pytest.mark.parametrize("body", [b"", b"[]", b"null", json.dumps({"cardStats": "x", "dataPoints": 1}).encode(),
                                  json.dumps({"cardStats": [], "dataPoints": 5}).encode(),
                                  json.dumps({"cardStats": [card()], "dataPoints": -1}).encode(),
                                  json.dumps({"heroStats": [], "dataPoints": 5}).encode(),
                                  payload([card("PLAIN")]), b"\x1f\x8b broken gzip"])
def test_broken_bodies_never_raise_and_give_no_data(tmp_path, body):
    ts, _ = make(tmp_path, {M50: body, M25: body})
    assert ts.refresh() is False and ts.meta() is None


def test_gzip_and_oversized_bodies(tmp_path):
    ts, _ = make(tmp_path, {M50: gzip.compress(payload())})
    assert ts.refresh() and ts.lookup("TW_A") is not None
    big = b" " * (16 * 1024 * 1024) + payload()
    ts, _ = make(tmp_path / "b", {M50: big, M25: big})
    assert ts.refresh() is False


def _bad(**change):
    c = card("TW_BAD")
    c.update(change)
    return c


@pytest.mark.parametrize("bad", [
    _bad(averagePlacement=0.5), _bad(averagePlacement=9), _bad(averagePlacementOther=0), _bad(totalPlayed=-3),
    _bad(averagePlacement=float("nan")), _bad(averagePlacement="3.4"), _bad(totalPlayed=True), _bad(totalPlayed=2.5),
    _bad(averagePlacementOther=None),
])
def test_unreasonable_whole_game_numbers_give_none(tmp_path, bad):
    ts, _ = make(tmp_path, {M50: payload([bad, card()])})
    assert ts.refresh() is True
    assert ts.lookup("TW_BAD") is None                         # whole-game row used, and it is bad
    assert ts.lookup("TW_A") is not None


def test_lookup_values_are_finite_numbers_and_bad_arguments_give_none(tmp_path):
    ts, _ = make(tmp_path, {M50: payload()})
    ts.refresh()
    got = ts.lookup("TW_A")
    assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in got.values())
    assert ts.lookup(None) is None and ts.lookup(123) is None


def test_works_with_a_file_url(tmp_path):
    src = tmp_path / "src" / "mmr-50" / "last-patch"
    src.mkdir(parents=True)
    (src / "overview-from-hourly.gz.json").write_bytes(payload())
    ts = TimewarpStats(tmp_path / "cache", base_url=(tmp_path / "src").as_uri(), clock=Clock(), keep=None)
    assert ts.refresh() is True and ts.lookup("TW_A") is not None


def test_defaults():
    kw = TimewarpStats.__init__.__kwdefaults__
    assert timewarpstats.DEFAULT_BASE_URL == BASE and kw["keep"] is None
    assert timewarpstats.DUO_BASE_URL == "https://static.zerotoheroes.com/api/bgs/duo/card-stats"
    assert timewarpstats.DUO_FILES is False   # checked 2026-12-07: Firestone has no duos card file


def test_a_duo_source_asks_for_the_duo_file_and_caches_it_apart(tmp_path):
    duo50 = timewarpstats.DUO_BASE_URL + "/mmr-50/last-patch/overview-from-hourly.gz.json"
    ts, opener = make(tmp_path, {duo50: payload()}, mode="duo")
    assert ts.refresh() is True
    assert [r[0] for r in opener.requests] == [duo50]
    assert ts.meta()["mode"] == "duo"
    assert sorted(p.name for p in (tmp_path / "cache").iterdir()) == [
        "card_stats_duo_mmr-50_last-patch.json", "card_stats_duo_mmr-50_last-patch.meta.json"]


def test_refresh_never_raises_even_if_the_opener_misbehaves(tmp_path):
    ts, _ = make(tmp_path, {M50: lambda req: (_ for _ in ()).throw(RuntimeError("boom")), M25: None})
    assert ts.refresh() is False
