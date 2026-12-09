from bgpanel.logparse import LogParser
from bgpanel.events import *

P = "D 00:00:44.3467286 GameState.DebugPrintPower() - "

def feed_all(lines):
    p = LogParser(); out = []
    for l in lines: out += p.feed(l)
    return out + p.flush()

def test_tag_change():
    ev = feed_all([P + "TAG_CHANGE Entity=242 tag=PLAYER_TECH_LEVEL value=1 "])
    assert ev == [TagChange("00:00:44.3467286", "242", "PLAYER_TECH_LEVEL", "1")]

def test_tag_change_entity_name_with_spaces():
    ev = feed_all([P + "TAG_CHANGE Entity=The Innkeeper tag=TURN value=2 "])
    assert ev[0].entity == "The Innkeeper"

def test_full_entity_collects_indented_tags():
    ev = feed_all([
        P + "FULL_ENTITY - Creating ID=135 CardID=BG20_HERO_242",
        P + "    tag=CONTROLLER value=15",
        P + "    tag=PLAYER_ID value=8",
        P + "TAG_CHANGE Entity=135 tag=COPIED_FROM_ENTITY_ID value=105 ",
    ])
    assert ev[0] == FullEntity("00:00:44.3467286", 135, "BG20_HERO_242",
                               {"CONTROLLER": "15", "PLAYER_ID": "8"})
    assert isinstance(ev[1], TagChange)

def test_create_game_block():
    ev = feed_all([
        P + "CREATE_GAME",
        P + "    GameEntity EntityID=19",
        P + "        tag=CARDTYPE value=GAME",
        P + "    Player EntityID=20 PlayerID=7 GameAccountId=[hi=1 lo=1]",
        P + "        tag=HERO_ENTITY value=37",
        "D 00:00:00.0000000 GameState.DebugPrintGame() - PlayerID=7, PlayerName=Player1",
    ])
    assert [type(e) for e in ev] == [CreateGame, GameEntityDef, PlayerDef, PlayerName]
    assert ev[2].player_id == 7 and ev[2].tags == {"HERO_ENTITY": "37"}
    assert ev[3].name == "Player1"

def test_garbage_and_other_sources_are_ignored():
    assert feed_all(["", "not a log line",
        "D 00:00:01.0 PowerTaskList.DebugPrintPower() - TAG_CHANGE Entity=1 tag=X value=1"]) == []

def test_real_log_parses_without_error(real_log):
    n = 0; p = LogParser()
    for line in real_log("b253216_solo.log").open(encoding="utf-8"):
        n += len(p.feed(line.rstrip("\n")))
    assert n > 5000

# --- additional coverage beyond the brief ---

def test_indented_tag_change_bracketed_entity_and_wallclock_ts():
    ev = feed_all([
        "D 21:07:45.1234567 GameState.DebugPrintPower() -         TAG_CHANGE "
        "Entity=[entityName=Tavern Bob id=123 zone=PLAY zonePos=1 cardId=BG_X player=7] "
        "tag=ZONE value=HAND "])
    assert ev == [TagChange("21:07:45.1234567",
                            "[entityName=Tavern Bob id=123 zone=PLAY zonePos=1 cardId=BG_X player=7]",
                            "ZONE", "HAND")]

def test_non_ascii_and_spaced_player_names():
    ev = feed_all([
        "D 00:00:00.0000000 GameState.DebugPrintGame() - PlayerID=7, PlayerName=炉石 玩家#1234",
        P + "TAG_CHANGE Entity=炉石 玩家#1234 tag=TURN value=1 "])
    assert ev[0] == PlayerName("00:00:00.0000000", 7, "炉石 玩家#1234")
    assert ev[1].entity == "炉石 玩家#1234"

def test_show_and_change_entity_with_id_forms():
    ev = feed_all([
        P + "    SHOW_ENTITY - Updating Entity=249 CardID=BG29_813e",
        P + "        tag=ZONE value=PLAY",
        P + "CHANGE_ENTITY - Updating Entity=[entityName=X Y id=103 zone=PLAY zonePos=0 cardId= player=7] CardID=HERO_28",
        P + "    tag=HEALTH value=40",
    ])
    assert ev == [
        ShowEntity("00:00:44.3467286", 249, "BG29_813e", {"ZONE": "PLAY"}),
        ChangeEntity("00:00:44.3467286", 103, "HERO_28", {"HEALTH": "40"}),
    ]

def test_full_entity_empty_card_id_and_flush_emits_pending():
    p = LogParser()
    assert p.feed(P + "FULL_ENTITY - Creating ID=264 CardID=") == []
    assert p.feed(P + "    tag=ZONE value=DECK") == []
    assert p.flush() == [FullEntity("00:00:44.3467286", 264, "", {"ZONE": "DECK"})]
    assert p.flush() == []

def test_block_start_and_end():
    ev = feed_all([
        P + "BLOCK_START BlockType=TRIGGER Entity=19 EffectCardId=System.Collections.Generic.List`1[System.String] EffectIndex=0 Target=0 SubOption=-1 TriggerKeyword=3169",
        P + "BLOCK_START BlockType=PLAY Entity=The Innkeeper",
        P + "BLOCK_END",
    ])
    assert ev == [BlockStart("00:00:44.3467286", "TRIGGER", "19"),
                  BlockStart("00:00:44.3467286", "PLAY", "The Innkeeper"),
                  BlockEnd("00:00:44.3467286")]

def test_other_source_line_does_not_split_pending_tags():
    ev = feed_all([
        P + "FULL_ENTITY - Creating ID=5 CardID=C",
        "D 00:00:44.5 PowerTaskList.DebugPrintPower() - TAG_CHANGE Entity=1 tag=X value=1",
        P + "    tag=A value=1",
    ])
    assert ev == [FullEntity("00:00:44.3467286", 5, "C", {"A": "1"})]

def test_non_ascii_digit_entity_reference_keeps_pending_entity():
    p = LogParser()
    p.feed(P + "FULL_ENTITY - Creating ID=5 CardID=C")
    p.feed(P + "    tag=A value=1")
    # "²" passes str.isdigit() but int() rejects it; the pending entity must survive
    assert p.feed(P + "SHOW_ENTITY - Updating Entity=² CardID=X") == [
        FullEntity("00:00:44.3467286", 5, "C", {"A": "1"})]
    for odd in ["FULL_ENTITY - Creating ID=" + "9" * 5000 + " CardID=C",
                "FULL_ENTITY - Creating ID=٣ CardID=C",
                "CHANGE_ENTITY - Updating Entity=[entityName=x id=² zone=1] CardID=X"]:
        assert p.feed(P + odd) == [] and p.flush() == []

# --- hero choice blocks (DebugPrintEntityChoices / DebugPrintEntitiesChosen) ---

C = "D 00:00:45.0000000 GameState.DebugPrintEntityChoices() - "
CH = "D 00:00:46.0000000 GameState.DebugPrintEntitiesChosen() - "

def test_entity_choices_header_and_entities():
    ev = feed_all([
        C + "id=1 Player=Me#1234 TaskList=7 ChoiceType=MULLIGAN CountMin=1 CountMax=1",
        C + "  Source=GameEntity",
        C + "  Entities[0]=[entityName=英雄 甲 id=75 zone=HAND zonePos=3 cardId=BG22_HERO_003 player=4]",
        C + "  Entities[1]=[entityName=乙 id=76 zone=HAND zonePos=4 cardId=TB_BaconShop_HERO_22_SKIN_F player=4]",
    ])
    assert ev == [
        ChoiceStart("00:00:45.0000000", "offer", 1, "Me#1234", "MULLIGAN"),
        ChoiceEntity("00:00:45.0000000", "offer", 0, 75, "BG22_HERO_003"),
        ChoiceEntity("00:00:45.0000000", "offer", 1, 76, "TB_BaconShop_HERO_22_SKIN_F"),
    ]

def test_entities_chosen_header_and_entity():
    ev = feed_all([
        CH + "id=1 Player=炉石 玩家#1 EntitiesCount=1",
        CH + "  Entities[0]=[entityName=乙 id=76 zone=HAND zonePos=3 cardId=BG31_HERO_006 player=4]",
    ])
    assert ev == [ChoiceStart("00:00:46.0000000", "chosen", 1, "炉石 玩家#1", ""),
                  ChoiceEntity("00:00:46.0000000", "chosen", 0, 76, "BG31_HERO_006")]

def test_choice_line_flushes_pending_entity_first():
    ev = feed_all([
        P + "FULL_ENTITY - Creating ID=75 CardID=BG22_HERO_003",
        P + "    tag=ZONE value=HAND",
        C + "id=1 Player=Me TaskList=7 ChoiceType=MULLIGAN CountMin=1 CountMax=1",
    ])
    assert [type(e) for e in ev] == [FullEntity, ChoiceStart]

def test_malformed_choice_lines_and_other_sources_are_ignored():
    assert feed_all([
        C + "id=x Player=Me TaskList=7 ChoiceType=MULLIGAN",
        C + "  Entities[0]=[entityName=a zone=HAND]",
        C + "  Entities[z]=[entityName=a id=5 cardId=X player=1]",
        "D 00:00:45.0 PowerTaskList.DebugPrintEntityChoices() - id=1 Player=Me TaskList=7 ChoiceType=MULLIGAN",
        "D 00:00:45.0 GameState.SendChoices() - id=1 ChoiceType=MULLIGAN",
        "D 00:00:45.0 GameState.SendChoices() -   m_chosenEntities[0]=[entityName=a id=5 zone=HAND zonePos=1 cardId=X player=1]",
    ]) == []

def test_choice_blocks_without_player_and_with_bare_entity_ids():
    ev = feed_all([
        C + "id=1 ChoiceType=MULLIGAN",
        C + "Entities[0]=103",
        CH + "id=1 EntitiesCount=1",
        CH + "Entities[0]=104",
    ])
    assert ev == [ChoiceStart("00:00:45.0000000", "offer", 1, "", "MULLIGAN"),
                  ChoiceEntity("00:00:45.0000000", "offer", 0, 103, ""),
                  ChoiceStart("00:00:46.0000000", "chosen", 1, "", ""),
                  ChoiceEntity("00:00:46.0000000", "chosen", 0, 104, "")]


def test_game_type_line():
    ev = feed_all(["D 00:00:00.0000000 GameState.DebugPrintGame() - BuildNumber=258741",
                   "D 00:00:00.0000000 GameState.DebugPrintGame() - GameType=GT_BATTLEGROUNDS_DUO",
                   "D 00:00:00.0000000 GameState.DebugPrintGame() - FormatType=FT_UNKNOWN"])
    assert ev == [GameType("00:00:00.0000000", "GT_BATTLEGROUNDS_DUO")]
