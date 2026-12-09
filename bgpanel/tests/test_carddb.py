import json
import os
import time

from bgpanel.carddb import CardDB, refresh


def db(tmp_path, cards):
    p = tmp_path / "c.json"; p.write_text(json.dumps(cards), encoding="utf-8"); return CardDB.from_file(p)


def test_lookup(tmp_path):
    d = db(tmp_path, [{"id": "BGS_041", "name": "奥术守护者卡雷苟斯", "techLevel": 5, "races": ["DRAGON"]},
                      {"id": "BG34_Giant_001", "name": "时空扭曲卖艺者", "techLevel": 3,
                       "race": "PIRATE", "battlegroundsTimewarpCard": 1}])
    assert d.name("BGS_041") == "奥术守护者卡雷苟斯" and d.tier("BGS_041") == 5
    assert d.races("BGS_041") == ["DRAGON"] and d.races("BG34_Giant_001") == ["PIRATE"]
    assert d.is_timewarp("BG34_Giant_001") and not d.is_timewarp("BGS_041")


STAT_CARDS = [
    {"id": "BG37_041", "dbfId": 134593, "attack": 3, "health": 3, "battlegroundsPremiumDbfId": 134594},
    {"id": "BG37_041_G", "dbfId": 134594, "attack": 6, "health": 6, "battlegroundsNormalDbfId": 134593},
    {"id": "BGS_041", "dbfId": 60630, "attack": 4, "health": 12, "battlegroundsPremiumDbfId": 60667},  # golden not in db
    {"id": "TB_BaconUps_077", "dbfId": 60667, "attack": 9, "health": 25, "battlegroundsNormalDbfId": 60630},
    {"id": "BG99_LONE", "dbfId": 1, "attack": 2, "health": 5, "battlegroundsPremiumDbfId": 999999},  # dangling link
    {"id": "BG99_NOLINK", "dbfId": 2, "attack": 1, "health": 1},
    {"id": "BG99_BAD", "dbfId": 3, "attack": "7", "health": 2},
    {"id": "SPELL", "dbfId": 4},
]


def test_base_stats_normal_and_golden(tmp_path):
    d = db(tmp_path, STAT_CARDS)
    assert d.base_stats("BG37_041", False) == (3, 3)
    assert d.base_stats("BG37_041_G", True) == (6, 6)          # golden by its own id
    assert d.base_stats("BG37_041_G", False) == (6, 6)
    assert d.base_stats("BG37_041", True) == (6, 6)            # golden flag on the normal id: linked golden card
    assert d.base_stats("BGS_041", True) == (9, 25)            # golden with its own odd stats
    assert d.base_stats("BG99_LONE", True) == (4, 10)          # link to nothing: double the normal stats
    assert d.base_stats("BG99_NOLINK", True) == (2, 2)         # no link at all: double as well
    assert d.base_stats("TB_BaconUps_077", True) == (9, 25)    # a golden card is never doubled again


def test_base_stats_unknown_or_statless(tmp_path):
    d = db(tmp_path, STAT_CARDS)
    for card_id in ["BG99_999", "", "SPELL", "BG99_BAD"]:
        assert d.base_stats(card_id, False) is None and d.base_stats(card_id, True) is None
    assert db(tmp_path, [{"id": "B", "attack": True, "health": 1}]).base_stats("B", False) is None


def test_unknown_card_falls_back_to_id(tmp_path):
    d = db(tmp_path, [])
    assert d.name("BG99_999") == "BG99_999" and d.tier("BG99_999") is None and d.races("BG99_999") == []


def test_missing_or_corrupt_file_gives_empty_db(tmp_path):
    assert CardDB.from_file(tmp_path / "nope.json").name("X") == "X"
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert CardDB.from_file(tmp_path / "bad.json").name("X") == "X"


def test_non_list_or_malformed_entries_ignored(tmp_path):
    (tmp_path / "obj.json").write_text('{"id": "X"}', encoding="utf-8")
    assert CardDB.from_file(tmp_path / "obj.json").name("X") == "X"
    d = db(tmp_path, ["junk", {"name": "no id"}, {"id": "A", "name": "甲"}])
    assert d.name("A") == "甲"


def _src(tmp_path, text):
    s = tmp_path / "src.json"; s.write_text(text, encoding="utf-8"); return s.as_uri()


def test_refresh_downloads_and_replaces(tmp_path):
    url = _src(tmp_path, '[{"id": "A", "name": "甲"}]')
    dest = tmp_path / "sub" / "cards.json"
    assert refresh(dest, url=url) is True
    assert CardDB.from_file(dest).name("A") == "甲"
    assert [p.name for p in dest.parent.iterdir()] == ["cards.json"]


def test_refresh_skips_fresh_cache(tmp_path):
    dest = tmp_path / "cards.json"; dest.write_text("[]", encoding="utf-8")
    url = _src(tmp_path, '[{"id": "A", "name": "甲"}]')
    assert refresh(dest, url=url) is False
    assert dest.read_text(encoding="utf-8") == "[]"


def test_refresh_stale_cache_is_replaced(tmp_path):
    dest = tmp_path / "cards.json"; dest.write_text("[]", encoding="utf-8")
    old = time.time() - 48 * 3600; os.utime(dest, (old, old))
    assert refresh(dest, url=_src(tmp_path, '[{"id": "A", "name": "甲"}]')) is True
    assert CardDB.from_file(dest).name("A") == "甲"


def test_refresh_failure_keeps_old_cache(tmp_path):
    dest = tmp_path / "cards.json"; dest.write_text('[{"id": "O", "name": "旧"}]', encoding="utf-8")
    old = time.time() - 48 * 3600; os.utime(dest, (old, old))
    assert refresh(dest, url=(tmp_path / "missing.json").as_uri()) is False
    assert refresh(dest, url=_src(tmp_path, "{not json")) is False
    assert refresh(dest, url=_src(tmp_path, '{"id": "A"}')) is False
    assert CardDB.from_file(dest).name("O") == "旧"
    assert [p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")] == []


def test_ssl_context_picks_cafile_only_when_it_exists(tmp_path, monkeypatch):
    import ssl
    from bgpanel import carddb
    calls = []
    monkeypatch.setattr(ssl, "create_default_context", lambda **kw: calls.append(kw) or "ctx")
    cafile = tmp_path / "cert.pem"; cafile.write_text("x")
    assert carddb.make_ssl_context(str(cafile)) == "ctx" and calls[-1] == {"cafile": str(cafile)}
    assert carddb.make_ssl_context(str(tmp_path / "none.pem")) == "ctx" and calls[-1] == {}


def test_has_known_and_unknown_ids(tmp_path):
    d = db(tmp_path, [{"id": "BGS_041", "name": "奥术守护者卡雷苟斯"}])
    assert d.has("BGS_041") is True
    assert d.has("BG99_999") is False and d.has("") is False


def test_english_card_table_location_and_url():
    from pathlib import Path
    from bgpanel import carddb
    assert carddb.EN_PATH == Path.home() / "Library/Application Support/bgpanel/cards_enUS.json"
    assert carddb.EN_URL == "https://api.hearthstonejson.com/v1/latest/enUS/cards.json"
