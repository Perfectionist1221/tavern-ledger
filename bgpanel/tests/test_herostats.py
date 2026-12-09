import gzip
import json
import urllib.error
import urllib.request

import pytest

from bgpanel import herostats
from bgpanel.herostats import HeroStats

BASE = "https://static.zerotoheroes.com/api/bgs/hero-stats"
LAST = BASE + "/mmr-50/last-patch/overview-from-hourly.gz.json"
SEVEN = BASE + "/mmr-50/past-seven/overview-from-hourly.gz.json"
DUO_BASE = "https://static.zerotoheroes.com/api/bgs/duo/hero-stats"
DUO_LAST = DUO_BASE + "/mmr-50/last-patch/overview-from-hourly.gz.json"


def hero(card="BG_HERO_A", offered=1000, picked=250, avg=3.81, cons=3.95, counts=(140, 160, 170, 150, 120, 100, 90, 70)):
    return {"heroCardId": card, "dataPoints": sum(counts), "totalOffered": offered, "totalPicked": picked,
            "averagePosition": avg, "standardDeviation": 2.2, "standardDeviationOfTheMean": 0.07,
            "conservativePositionEstimate": cons,
            "placementDistribution": [{"rank": r + 1, "percentage": 100 * n / sum(counts), "totalMatches": n}
                                      for r, n in enumerate(counts)],
            "warbandStats": [], "combatWinrate": [], "tribeStats": [], "mmrPercentile": 50, "timePeriod": "last-patch"}


def payload(heroes=None, data_points=229363, updated="2026-12-06T12:00:00.000Z"):
    return json.dumps({"heroStats": [hero()] if heroes is None else heroes, "lastUpdateDate": updated,
                       "dataPoints": data_points, "mmrPercentiles": []}).encode()


class Resp:
    def __init__(self, body, etag=None):
        self.body, self.headers = body, ({"ETag": etag} if etag else {})

    def read(self, n=-1):
        return self.body if n < 0 else self.body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    """Answers each URL from a table; records every request."""

    def __init__(self, answers):
        self.answers, self.requests = answers, []

    def open(self, request, timeout=None):
        self.requests.append((request.full_url, dict(request.header_items()), timeout))
        answer = self.answers.get(request.full_url)
        if callable(answer):
            answer = answer(request)
        if isinstance(answer, Exception):
            raise answer
        if answer == 304:
            raise urllib.error.HTTPError(request.full_url, 304, "Not Modified", {}, None)
        if answer is None:
            raise urllib.error.URLError("offline")
        body, etag = answer if isinstance(answer, tuple) else (answer, None)
        return Resp(body, etag)


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def make(tmp_path, answers, clock=None, **kw):
    opener = FakeOpener(answers)
    return HeroStats(tmp_path / "cache", opener=opener, clock=clock or Clock(), **kw), opener


def test_parses_heroes_and_meta(tmp_path):
    hs, opener = make(tmp_path, {LAST: payload([hero(), hero("BG_HERO_Z", offered=0, picked=0)])})
    assert hs.refresh() is True
    got = hs.lookup("BG_HERO_A")
    assert got == pytest.approx({"pick_rate": 0.25, "avg_position": 3.81, "conservative": 3.95,
                                 "top4_rate": 620 / 1000, "win_rate": 140 / 1000, "games": 1000})
    assert hs.lookup("BG_HERO_Z")["pick_rate"] is None
    assert hs.lookup("BG_HERO_UNKNOWN") is None
    assert hs.meta() == {"source": "Firestone", "mmr": 50, "period": "last-patch",
                         "updated": "2026-12-06T12:00:00.000Z", "data_points": 229363, "stale": False,
                         "mode": "solo"}


def test_request_is_anonymous_get_with_only_a_user_agent(tmp_path):
    hs, opener = make(tmp_path, {LAST: payload()})
    hs.refresh()
    (url, headers, timeout), = opener.requests
    assert url == LAST and "?" not in url
    assert headers == {"User-agent": "bgpanel"} and timeout == 15


def test_default_opener_uses_the_card_db_certificates_and_refuses_cross_host_redirects():
    assert herostats.DEFAULT_BASE_URL == BASE
    assert herostats.DUO_BASE_URL == DUO_BASE
    handler = herostats._SameHostRedirect()
    req = urllib.request.Request(LAST, headers={"User-Agent": "bgpanel"})
    assert handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example.com/x.json") is None
    assert handler.redirect_request(req, None, 302, "Found", {}, "http://static.zerotoheroes.com/x.json") is None
    same = handler.redirect_request(req, None, 302, "Found", {}, "https://static.zerotoheroes.com/other.json")
    assert same is not None and same.full_url.endswith("/other.json")


def test_etag_is_sent_and_304_keeps_the_cache(tmp_path):
    clock = Clock()
    hs, opener = make(tmp_path, {LAST: (payload(), 'W/"abc"')}, clock=clock)
    assert hs.refresh()
    clock.t += 6 * 3600 + 1                                 # cache now too old: ask again
    opener.answers[LAST] = 304
    assert hs.refresh() is True
    assert opener.requests[-1][1].get("If-none-match") == 'W/"abc"'
    assert hs.lookup("BG_HERO_A") is not None and hs.meta()["stale"] is False
    clock.t += 3600                                         # the 304 counts as fresh data
    assert hs.refresh() and len(opener.requests) == 2


def test_a_fresh_cache_is_used_without_the_network(tmp_path):
    clock = Clock()
    hs, _ = make(tmp_path, {LAST: (payload(), '"e1"')}, clock=clock)
    hs.refresh()
    clock.t += 3600
    again, opener = make(tmp_path, {}, clock=clock)         # a restart: no answers at all
    assert again.refresh() is True
    assert opener.requests == [] and again.lookup("BG_HERO_A") is not None
    assert again.meta()["stale"] is False


def test_too_few_data_points_falls_back_to_past_seven(tmp_path):
    seven = payload([hero("BG_HERO_S")], data_points=280029)
    hs, opener = make(tmp_path, {LAST: payload(data_points=29999), SEVEN: seven})
    assert hs.refresh()
    assert [r[0] for r in opener.requests] == [LAST, SEVEN]
    assert hs.meta()["period"] == "past-seven" and hs.meta()["data_points"] == 280029
    assert hs.lookup("BG_HERO_S") is not None and hs.lookup("BG_HERO_A") is None


def test_enough_data_points_never_asks_for_past_seven(tmp_path):
    hs, opener = make(tmp_path, {LAST: payload(data_points=30000)})
    assert hs.refresh() and [r[0] for r in opener.requests] == [LAST]


def test_too_few_data_points_and_no_past_seven_keeps_last_patch(tmp_path):
    hs, _ = make(tmp_path, {LAST: payload(data_points=100), SEVEN: None})
    assert hs.refresh() and hs.meta()["period"] == "last-patch"


def test_network_failure_keeps_the_old_cache_marked_stale(tmp_path):
    clock = Clock()
    hs, _ = make(tmp_path, {LAST: payload()}, clock=clock)
    hs.refresh()
    clock.t += 7 * 3600
    later, opener = make(tmp_path, {LAST: None, SEVEN: None}, clock=clock)
    assert later.refresh() is True
    assert later.meta()["stale"] is True and later.lookup("BG_HERO_A") is not None
    opener.answers[LAST] = payload([hero("BG_HERO_NEW")])  # back online
    assert later.refresh() and later.meta()["stale"] is False and later.lookup("BG_HERO_NEW") is not None


def test_no_cache_and_no_network_means_no_data(tmp_path):
    hs, _ = make(tmp_path, {LAST: urllib.error.HTTPError(LAST, 500, "x", {}, None), SEVEN: TimeoutError()})
    assert hs.refresh() is False
    assert hs.meta() is None and hs.lookup("BG_HERO_A") is None


@pytest.mark.parametrize("body", [b"", b"{not json", b"[]", b"null", json.dumps({"heroStats": "x"}).encode(),
                                  json.dumps({"heroStats": [], "dataPoints": 5}).encode(),
                                  json.dumps({"heroStats": [hero()], "dataPoints": "many"}).encode(),
                                  b"\x1f\x8b broken gzip", "\ud800".encode("utf-8", "surrogatepass")])
def test_broken_bodies_never_raise_and_give_no_data(tmp_path, body):
    hs, _ = make(tmp_path, {LAST: body, SEVEN: body})
    assert hs.refresh() is False and hs.meta() is None


def test_broken_body_keeps_an_older_cache(tmp_path):
    clock = Clock()
    hs, opener = make(tmp_path, {LAST: payload()}, clock=clock)
    hs.refresh()
    clock.t += 7 * 3600
    opener.answers[LAST] = b"{oops"
    assert hs.refresh() and hs.lookup("BG_HERO_A") is not None and hs.meta()["stale"] is True


def _bad(**change):
    h = hero("BG_BAD")
    h.update(change)
    return h


@pytest.mark.parametrize("bad", [
    "not a dict", _bad(heroCardId=None), _bad(heroCardId=""), _bad(totalOffered="10"), _bad(totalPicked=-1),
    _bad(totalPicked=2000), _bad(averagePosition=0.5), _bad(averagePosition=9), _bad(averagePosition=True),
    _bad(conservativePositionEstimate=float("nan")), _bad(conservativePositionEstimate=8.5), _bad(dataPoints=1.5),
    _bad(placementDistribution=None), _bad(placementDistribution=[]),
    _bad(placementDistribution=[{"rank": 9, "percentage": 1, "totalMatches": 3}]),
    _bad(placementDistribution=[{"rank": 1, "percentage": 1, "totalMatches": "3"}]),
    _bad(placementDistribution=[{"rank": 1, "totalMatches": 0}, {"rank": 2, "totalMatches": 0}]),
    _bad(placementDistribution=[{"rank": 1, "totalMatches": 3}, {"rank": 1, "totalMatches": 3}]),
    {k: v for k, v in hero("BG_BAD").items() if k != "totalOffered"},
])
def test_a_hero_with_a_bad_field_is_skipped_and_the_rest_kept(tmp_path, bad):
    hs, _ = make(tmp_path, {LAST: payload([bad, hero()])})
    assert hs.refresh() is True
    assert hs.lookup("BG_BAD") is None and hs.lookup("BG_HERO_A") is not None


def test_lookup_values_are_finite_numbers(tmp_path):
    hs, _ = make(tmp_path, {LAST: payload([hero(counts=(0, 0, 0, 0, 0, 0, 0, 5), avg=8, cons=8)])})
    hs.refresh()
    got = hs.lookup("BG_HERO_A")
    assert got["top4_rate"] == 0 and got["win_rate"] == 0 and got["avg_position"] == 8
    assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in got.values())
    assert hs.lookup(None) is None and hs.lookup(123) is None


def test_gzip_bodies_are_accepted(tmp_path):
    hs, _ = make(tmp_path, {LAST: gzip.compress(payload())})
    assert hs.refresh() and hs.lookup("BG_HERO_A") is not None


def test_cache_is_written_atomically_without_leftover_temp_files(tmp_path):
    hs, _ = make(tmp_path, {LAST: (payload(), '"e1"')})
    hs.refresh()
    files = sorted(p.name for p in (tmp_path / "cache").iterdir())
    assert not [f for f in files if f.endswith(".tmp")]
    assert any(f.endswith(".json") for f in files)
    assert payload() in [p.read_bytes() for p in (tmp_path / "cache").iterdir()]


def test_an_unwritable_cache_dir_does_not_raise(tmp_path):
    blocker = tmp_path / "cache"
    blocker.write_text("a file, not a directory")
    hs = HeroStats(blocker, opener=FakeOpener({LAST: payload()}), clock=Clock())
    assert hs.refresh() is True and hs.lookup("BG_HERO_A") is not None


def test_works_with_a_file_url(tmp_path):
    src = tmp_path / "src" / "mmr-50" / "last-patch"
    src.mkdir(parents=True)
    (src / "overview-from-hourly.gz.json").write_bytes(payload())
    hs = HeroStats(tmp_path / "cache", base_url=(tmp_path / "src").as_uri(), clock=Clock())
    assert hs.refresh() is True and hs.lookup("BG_HERO_A") is not None


def test_refresh_never_raises_even_if_the_opener_misbehaves(tmp_path):
    hs, _ = make(tmp_path, {LAST: lambda req: (_ for _ in ()).throw(RuntimeError("boom")), SEVEN: None})
    assert hs.refresh() is False


# ---- duos: Firestone's separate duos file (team places 1-4), cached apart from the solo one ----

DUO_COUNTS = (300, 250, 200, 150, 0, 0, 0, 1)


def test_default_urls_follow_the_mode(tmp_path):
    for mode, url in (("solo", LAST), ("duo", DUO_LAST)):
        opener = FakeOpener({})
        HeroStats(tmp_path / mode, opener=opener, clock=Clock(), mode=mode).refresh()
        assert opener.requests[0][0] == url


def test_duo_stats_are_cached_apart_and_say_their_mode(tmp_path):
    answers = {LAST: payload(), DUO_LAST: payload([hero(avg=2.26, cons=2.36, counts=DUO_COUNTS)], data_points=42764)}
    solo, _ = make(tmp_path, answers)
    duo, _ = make(tmp_path, answers, mode="duo")
    assert solo.refresh() and duo.refresh()
    assert sorted(p.name for p in (tmp_path / "cache").iterdir()) == [
        "hero_stats_duo_mmr-50_last-patch.json", "hero_stats_duo_mmr-50_last-patch.meta.json",
        "hero_stats_mmr-50_last-patch.json", "hero_stats_mmr-50_last-patch.meta.json"]
    assert solo.meta()["mode"] == "solo" and duo.meta()["mode"] == "duo"
    assert duo.meta()["data_points"] == 42764
    assert solo.lookup("BG_HERO_A")["avg_position"] == pytest.approx(3.81)
    assert duo.lookup("BG_HERO_A")["avg_position"] == pytest.approx(2.26)
    again, opener = make(tmp_path, {}, mode="duo")             # a restart reads its own cache only
    assert again.refresh() and opener.requests == []
    assert again.lookup("BG_HERO_A")["avg_position"] == pytest.approx(2.26)


def test_duo_places_are_team_places_so_there_is_no_top_four_rate(tmp_path):
    hs, _ = make(tmp_path, {DUO_LAST: payload([hero(counts=DUO_COUNTS)])}, mode="duo")
    hs.refresh()
    got = hs.lookup("BG_HERO_A")
    assert got["top4_rate"] is None and got["win_rate"] == pytest.approx(300 / 901)
