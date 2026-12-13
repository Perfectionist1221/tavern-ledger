import gzip
import json

from bgpanel import comps
from bgpanel.carddb import CardDB
from bgpanel.comps import CompList
from tests.test_herostats import Clock, FakeOpener

URL = comps.DEFAULT_URL


def minion(card_id, name, race=None, tier=3, pool=True, dbf=None, normal=None):
    card = {"id": card_id, "name": name, "type": "MINION", "techLevel": tier, "dbfId": dbf or abs(hash(card_id)) % 10**6}
    if race:
        card["races"] = [race]
    if pool:
        card["isBattlegroundsPoolMinion"] = True
    if normal:
        card["battlegroundsNormalDbfId"] = normal
    return card


CARDS = CardDB([
    minion("UD_1", "古墓捣蛋鬼", "UNDEAD", 4, dbf=101), minion("UD_2", "亡灵乙", "UNDEAD", 2),
    minion("UD_1_G", "古墓捣蛋鬼", "UNDEAD", 4, pool=False, normal=101),
    minion("BE_1", "野兽甲", "BEAST", 5), minion("TITUS", "提图斯·瑞文戴尔", None, 5),
    minion("DM_1", "恶魔甲", "DEMON", 6), minion("DM_2", "恶魔乙", "DEMON", 1),
    minion("PI_1", "海盗甲", "PIRATE"), minion("MU_1", "鱼人甲", "MURLOC"), minion("ME_1", "机械甲", "MECHANICAL"),
    minion("BUDDY", "伙伴", "DRAGON", pool=False), minion("AMALGAM", "融合怪", "ALL"),
    {"id": "SPELL_1", "name": "法术甲", "type": "BATTLEGROUND_SPELL", "techLevel": 3, "dbfId": 900},
])


def card(card_id, role="CORE", name=""):
    return {"cardId": card_id, "name": name, "status": role, "tips": [], "finalBoardWeight": 1}


def comp(comp_id, cards, power="S", difficulty="Easy", sign="", name=None, patch="37.2.0"):
    return {"compId": comp_id, "name": name or comp_id.title(), "patchNumber": patch, "cards": cards,
            "difficulty": difficulty, "powerLevel": power, "forcedTribes": [],
            "tips": [{"author": "someone", "language": "enUS", "tip": "long advice", "whenToCommit": sign}]}


UNDEAD = comp("undead_overflow", [card("UD_1", name="Catacomb Crasher"), card("UD_2"), card("BE_1", "ADDON"),
                                  card("TITUS", name="Titus Rivendare"), card("SPELL_1", "CYCLE")],
              sign="Catacomb Crashr + Titus Rivendare")
DEMON = comp("demon_new_thing", [card("DM_1"), card("DM_2"), card("PI_1")], power="A", difficulty="Hard",
             name="Demon New Thing", sign="Shop buff + Somebody Else")
FILE = [{"compId": "", "name": "", "cards": [], "tips": []}, {"compId": " ", "cards": []}, UNDEAD, DEMON]


def make(tmp_path, answers, clock=None):
    opener = FakeOpener(answers)
    return CompList(tmp_path / "cache", opener=opener, clock=clock or Clock()), opener


def parsed(rows=FILE):
    data = CompList.__new__(CompList)._parse(json.dumps(rows).encode(), 0, "all")
    return [dict(c) for c in data.rows.values()]


def by_id(rows):
    return {c["id"]: c for c in rows}


def test_reads_the_gzipped_list_and_skips_the_empty_template_rows(tmp_path):
    cl, opener = make(tmp_path, {URL: gzip.compress(json.dumps(FILE).encode())})
    assert cl.refresh() is True
    assert [c["id"] for c in cl.comps()] == ["undead_overflow", "demon_new_thing"]
    assert cl.meta() == {"source": "Firestone", "patch": "37.2.0", "comps": 2, "stale": False}
    assert [url for url, _, _ in opener.requests] == [URL]


def test_keeps_the_cached_list_when_the_download_fails(tmp_path):
    clock = Clock()
    cl, _ = make(tmp_path, {URL: json.dumps(FILE).encode()}, clock)
    assert cl.refresh()
    clock.t += 2 * 24 * 3600
    later, _ = make(tmp_path, {}, clock)
    assert later.refresh() is True
    assert len(later.comps()) == 2 and later.meta()["stale"] is True


def test_a_file_that_is_not_a_list_of_compositions_is_no_data(tmp_path):
    for body in (b"{}", b"[]", b"not json", json.dumps([{"compId": "x", "cards": []}]).encode()):
        cl, _ = make(tmp_path / str(len(body)), {URL: body})
        assert cl.refresh() is False and cl.comps() == [] and cl.meta() is None


def test_unknown_roles_tiers_and_repeated_cards_are_dropped():
    rows = parsed([comp("x_y", [card("UD_1"), card("UD_1", "ADDON"), card("UD_2", "WHATEVER"), card("", "CORE")],
                        power="Z", difficulty="Brutal")])
    assert rows[0]["cards"] == [{"card_id": "UD_1", "role": "CORE", "name_en": ""}]
    assert rows[0]["power"] is None and rows[0]["difficulty"] is None


def test_lobby_tribes_come_from_single_tribe_pool_minions_only():
    assert comps.lobby_tribes(["UD_1", "BUDDY", "AMALGAM", "TITUS", "SPELL_1", "UD_1_G", "NOPE"], CARDS) == (["UNDEAD"], False)
    seen, complete = comps.lobby_tribes(["UD_1", "BE_1", "DM_1", "PI_1", "MU_1"], CARDS)
    assert seen == ["BEAST", "DEMON", "MURLOC", "PIRATE", "UNDEAD"] and complete is True


def test_view_names_marks_held_cards_and_translates_the_commit_sign():
    out = by_id(comps.view(parsed(), CARDS, shop_cards=["UD_1"], held_cards=["UD_1_G", "TITUS", "ME_1"], in_game=True))
    undead = out["undead_overflow"]
    assert undead["name"] == "亡灵溢出" and undead["power"] == "S" and undead["difficulty"] == "易"
    assert undead["tribes"] == ["亡灵"] and undead["lobby"] == "in" and undead["missing"] == []
    assert [(c["card_id"], c["held"]) for c in undead["cards"]] == [
        ("UD_1", True), ("UD_2", False), ("BE_1", False), ("TITUS", True), ("SPELL_1", False)]
    assert (undead["held"], undead["core_held"], undead["core"]) == (2, 2, 3)
    assert undead["cards"][0]["name"] == "古墓捣蛋鬼" and undead["cards"][0]["tier"] == 4
    assert undead["cards"][4]["spell"] is True and undead["cards"][0]["spell"] is False
    assert undead["sign"] == "古墓捣蛋鬼 + 提图斯·瑞文戴尔"       # a typo in the file still finds the card
    demon = out["demon_new_thing"]
    assert demon["name"] == "Demon New Thing"                     # no name of ours: the file's
    assert demon["sign"] == "酒馆增益 + Somebody Else"            # a part naming no card of the list stays
    assert demon["tribes"] == ["恶魔", "海盗"] and demon["lobby"] == "unseen" and demon["missing"] == ["恶魔", "海盗"]
    assert "long advice" not in json.dumps(out, ensure_ascii=False)


def test_view_sorts_out_what_the_lobby_cannot_play_once_all_its_tribes_are_seen():
    full = ["UD_1", "BE_1", "PI_1", "MU_1", "ME_1"]              # five tribes: no demons this game
    out = comps.view(parsed(), CARDS, shop_cards=full, in_game=True)
    assert [(c["id"], c["lobby"], c["missing"]) for c in out] == [
        ("undead_overflow", "in", []), ("demon_new_thing", "out", ["恶魔"])]
    with_demons = ["UD_1", "BE_1", "DM_1", "MU_1", "ME_1"]        # demons, but no pirates: a core card is missing
    out = by_id(comps.view(parsed(), CARDS, shop_cards=with_demons, in_game=True))
    assert out["demon_new_thing"]["lobby"] == "partial" and out["demon_new_thing"]["missing"] == ["海盗"]


def test_view_outside_a_game_marks_nothing():
    out = comps.view(parsed(), CARDS, shop_cards=["UD_1"], held_cards=["UD_1"], in_game=False)
    assert [(c["lobby"], c["held"], c["missing"]) for c in out] == [("in", 0, []), ("in", 0, [])]
    assert [c["id"] for c in out] == ["undead_overflow", "demon_new_thing"]   # by power tier: S before A
