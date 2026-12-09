from bgpanel.entities import EntityStore
from bgpanel.events import *


def store_with_game():
    s = EntityStore()
    for e in [CreateGame("t"), GameEntityDef("t", 19, {"CARDTYPE": "GAME"}),
              PlayerDef("t", 20, 7, {"HERO_ENTITY": "37"}),
              PlayerDef("t", 21, 15, {"BACON_DUMMY_PLAYER": "1"}),
              PlayerName("t", 7, "Player1")]:
        s.apply(e)
    return s


def store_without_dummy():
    """Players without BACON_DUMMY_PLAYER: the unnamed-player rule applies."""
    s = EntityStore()
    for e in [CreateGame("t"), GameEntityDef("t", 19, {"CARDTYPE": "GAME"}),
              PlayerDef("t", 20, 7, {"HERO_ENTITY": "37"}),
              PlayerDef("t", 21, 15, {}),
              PlayerName("t", 7, "Player1")]:
        s.apply(e)
    return s


def test_resolve_forms():
    s = store_with_game()
    assert s.resolve("19") == 19 and s.resolve("GameEntity") == 19
    assert s.resolve("Player1") == 20
    assert s.resolve("[entityName=x id=37 zone=PLAY]") == 37


def test_unknown_name_binds_to_unnamed_player():
    s = store_with_game()
    assert s.resolve("Opponent4") == 21
    assert s.resolve("Opponent6") == 21   # 换了名字仍是同一个占位玩家


def test_unknown_name_binds_to_unnamed_player_without_dummy_tag():
    s = store_without_dummy()
    assert s.resolve("Opponent4") == 21
    s2 = store_without_dummy()
    s2.apply(PlayerName("t", 15, "Other"))
    assert s2.resolve("Opponent4") is None   # 没有占位标签、也没有未命名玩家


def test_named_dummy_player_still_binds_renamed_opponents():
    # 真实日志：占位玩家也有自己的 PlayerName 行，之后每场战斗换名
    s = store_with_game()
    s.apply(PlayerName("t", 15, "Opponent1"))
    assert s.resolve("Opponent1") == 21
    assert s.resolve("Opponent4") == 21
    assert s.resolve("Opponent6") == 21


def test_local_player_name_unaffected_by_dummy_binding():
    s = store_with_game()
    s.apply(PlayerName("t", 15, "Opponent1"))
    s.resolve("Opponent4")
    assert s.resolve("Player1") == 20
    assert s.apply(TagChange("t", "Player1", "RESOURCES", "3")) == (20, "RESOURCES", None, "3")


def test_tag_change_returns_old_and_new():
    s = store_with_game()
    s.apply(FullEntity("t", 135, "BG20_HERO_242", {"PLAYER_TECH_LEVEL": "1"}))
    assert s.apply(TagChange("t", "135", "PLAYER_TECH_LEVEL", "2")) == (135, "PLAYER_TECH_LEVEL", "1", "2")
    assert s.entities[135].tag("PLAYER_TECH_LEVEL") == 2


def test_show_entity_updates_card_id_and_tags():
    s = store_with_game()
    s.apply(FullEntity("t", 50, "", {"ZONE": "HAND"}))
    s.apply(ShowEntity("t", 50, "BGS_041", {"ATK": "4"}))
    assert s.entities[50].card_id == "BGS_041" and s.entities[50].tag("ATK") == 4


def test_full_entity_for_existing_id_merges_not_duplicates():
    s = store_with_game()
    s.apply(FullEntity("t", 135, "BG20_HERO_242", {"PLAYER_ID": "8", "HEALTH": "30"}))
    s.apply(FullEntity("t", 135, "BG20_HERO_242", {"HEALTH": "30", "DAMAGE": "5"}))
    assert len([e for e in s.entities.values() if e.card_id == "BG20_HERO_242"]) == 1
    assert s.entities[135].tag("PLAYER_ID") == 8


def test_create_game_resets():
    s = store_with_game()
    s.apply(FullEntity("t", 135, "X", {}))
    s.apply(CreateGame("t2"))
    assert s.entities == {} and s.players == {}


def test_definitions_create_entities_with_tags():
    s = store_with_game()
    assert s.entities[19].card_id == "" and s.entities[19].raw("CARDTYPE") == "GAME"
    assert s.apply(TagChange("t", "GameEntity", "STEP", "5")) == (19, "STEP", None, "5")
    assert s.apply(TagChange("t", "Player1", "RESOURCES", "3")) == (20, "RESOURCES", None, "3")
    assert s.players == {7: 20, 15: 21} and s.names == {"Player1": 20}


def test_unresolvable_tag_change_returns_none():
    s = store_without_dummy()
    assert s.apply(TagChange("t", "Nobody", "X", "1")) is not None  # binds to unnamed player 21
    s.apply(PlayerName("t", 15, "Other"))
    before = {i: dict(e.tags) for i, e in s.entities.items()}
    assert s.apply(TagChange("t", "Stranger", "X", "1")) is None
    assert {i: dict(e.tags) for i, e in s.entities.items()} == before


def test_change_entity_acts_like_show_entity():
    s = store_with_game()
    s.apply(FullEntity("t", 60, "A", {"ATK": "1"}))
    assert s.apply(ChangeEntity("t", 60, "B", {"ATK": "2"})) is None
    assert s.entities[60].card_id == "B" and s.entities[60].tag("ATK") == 2
    s.apply(ShowEntity("t", 60, "", {"HEALTH": "3"}))
    assert s.entities[60].card_id == "B"


def test_resolve_never_raises_on_odd_input():
    s = store_without_dummy()
    s.apply(PlayerName("t", 15, "Other"))   # no unnamed player left: unknown text -> None
    for odd in ["", "   ", "²", "٣", "[", "[id=", "[id=]", "[entityName=x id=² zone=1]"]:
        assert s.resolve(odd) is None


def test_tag_non_numeric_returns_default():
    s = store_with_game()
    s.apply(FullEntity("t", 70, "", {"A": "x", "B": "²"}))
    e = s.entities[70]
    assert e.tag("A", 9) == 9 and e.tag("B", 9) == 9 and e.tag("MISSING", 4) == 4
    assert e.raw("A") == "x" and e.raw("MISSING") is None


def test_overlong_digit_strings_do_not_raise():
    s = store_with_game()
    s.apply(PlayerName("t", 15, "Other"))
    assert s.resolve("9" * 5000) is None
    assert s.resolve("[id=" + "9" * 5000 + "]") is None
    s.apply(FullEntity("t", 80, "", {"BIG": "9" * 5000}))
    assert s.entities[80].tag("BIG", 7) == 7


def test_parse_int_is_public_and_never_raises():
    from bgpanel.entities import parse_int
    assert parse_int("12") == 12 and parse_int("-3") == -3
    for odd in ["", "-", "²", "٣", " 1", "1_0", "+1", "9" * 5000]:
        assert parse_int(odd) is None
