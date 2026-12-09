"""Turn Hearthstone Power.log lines into typed events.

Only GameState.DebugPrintPower(), GameState.DebugPrintGame() and the GameState choice blocks
(DebugPrintEntityChoices, DebugPrintEntitiesChosen) are used; other sources (PowerTaskList etc.)
are delayed duplicates and are ignored.
"""
import re

from .entities import parse_int
from .events import (BlockEnd, BlockStart, ChangeEntity, ChoiceEntity, ChoiceStart, CreateGame, Event,
                     FullEntity, GameEntityDef, GameType, PlayerDef, PlayerName, ShowEntity, TagChange)

_LINE = re.compile(
    r"^[A-Z] (\d{2}:\d{2}:\d{2}\.\d+) GameState\.DebugPrint(Power|Game)\(\) - (.*)$")
_TAG_LINE = re.compile(r"^tag=(\S+) value=(.*)$")
_TAG_CHANGE = re.compile(r"^TAG_CHANGE Entity=(.+?) tag=(\S+) value=(.*)$")
_BLOCK_START = re.compile(r"^BLOCK_START BlockType=(\S+) Entity=(.*?)(?: EffectCardId=.*)?$")
_FULL_ENTITY = re.compile(r"^FULL_ENTITY - Creating ID=(\d+) CardID=(\S*)")
_UPDATE_ENTITY = re.compile(r"^(SHOW|CHANGE)_ENTITY - Updating Entity=(.+?) CardID=(\S*)$")
_GAME_ENTITY = re.compile(r"^GameEntity EntityID=(\d+)")
_PLAYER = re.compile(r"^Player EntityID=(\d+) PlayerID=(\d+)")
_PLAYER_NAME = re.compile(r"^PlayerID=(\d+), PlayerName=(.*)$")
_GAME_TYPE = re.compile(r"^GameType=(\S+)$")
_BRACKET_ID = re.compile(r"\bid=(\d+)")
_CHOICE_LINE = re.compile(
    r"^[A-Z] (\d{2}:\d{2}:\d{2}\.\d+) GameState\.DebugPrint(EntityChoices|EntitiesChosen)\(\) - (.*)$")
# Older clients log neither the player nor the task list, and bare entity ids.
_CHOICES_HEADER = re.compile(r"^id=(\d+)(?: Player=(.+?))?(?: TaskList=\S*)? ChoiceType=(\S+)")
_CHOSEN_HEADER = re.compile(r"^id=(\d+)(?: Player=(.+?))? EntitiesCount=\d+")
_CHOICE_ENTITY = re.compile(r"^Entities\[(\d+)\]=(\[.*\]|\d+)$")
_BRACKET_CARD = re.compile(r"\bcardId=(\S*)")


class _Pending:
    """An entity-defining line whose indented tag lines are still being collected."""

    def __init__(self, kind: str, ts: str, **fields):
        self.kind = kind
        self.ts = ts
        self.fields = fields
        self.tags: dict[str, str] = {}

    def build(self) -> Event:
        f = self.fields
        if self.kind == "game_entity":
            return GameEntityDef(self.ts, f["entity_id"], self.tags)
        if self.kind == "player":
            return PlayerDef(self.ts, f["entity_id"], f["player_id"], self.tags)
        cls = {"full": FullEntity, "show": ShowEntity, "change": ChangeEntity}[self.kind]
        return cls(self.ts, f["entity_id"], f["card_id"], self.tags)


def _entity_id(ref: str) -> int | None:
    if ref.startswith("["):
        m = _BRACKET_ID.search(ref)
        return parse_int(m.group(1)) if m else None
    return parse_int(ref) if ref.isascii() and ref.isdigit() else None


class LogParser:
    def __init__(self) -> None:
        self._pending: _Pending | None = None

    def feed(self, line: str) -> list[Event]:
        line = line.rstrip("\r\n")
        m = _LINE.match(line)
        if not m:
            choice = _CHOICE_LINE.match(line)
            return self._parse_choice(*choice.groups()) if choice else []
        ts, source, body = m.group(1), m.group(2), m.group(3).lstrip()

        tag = _TAG_LINE.match(body) if source == "Power" else None
        if tag:
            if self._pending is not None:
                self._pending.tags[tag.group(1)] = tag.group(2).rstrip()
            return []

        out: list[Event] = []
        if self._pending is not None:
            out.append(self._pending.build())
            self._pending = None
        ev = self._parse_power(ts, body) if source == "Power" else self._parse_game(ts, body)
        if ev is not None:
            out.append(ev)
        return out

    def flush(self) -> list[Event]:
        if self._pending is None:
            return []
        ev = self._pending.build()
        self._pending = None
        return [ev]

    def _parse_choice(self, ts: str, source: str, body: str) -> list[Event]:
        out = self.flush()  # a choice block ends any entity definition before it
        kind = "offer" if source == "EntityChoices" else "chosen"
        body = body.strip()
        if m := _CHOICE_ENTITY.match(body):
            index, ref = parse_int(m.group(1)), m.group(2)
            entity_id = _entity_id(ref)
            card = _BRACKET_CARD.search(ref)
            if index is not None and entity_id is not None:
                out.append(ChoiceEntity(ts, kind, index, entity_id, card.group(1).rstrip("]") if card else ""))
        elif m := (_CHOICES_HEADER if kind == "offer" else _CHOSEN_HEADER).match(body):
            choice_id = parse_int(m.group(1))
            if choice_id is not None:
                out.append(ChoiceStart(ts, kind, choice_id, m.group(2) or "",
                                       m.group(3) if kind == "offer" else ""))
        return out

    def _parse_game(self, ts: str, body: str) -> Event | None:
        if m := _GAME_TYPE.match(body.rstrip()):
            return GameType(ts, m.group(1))
        m = _PLAYER_NAME.match(body)
        player_id = parse_int(m.group(1)) if m else None
        return PlayerName(ts, player_id, m.group(2)) if player_id is not None else None

    def _parse_power(self, ts: str, body: str) -> Event | None:
        if body.startswith("TAG_CHANGE "):
            m = _TAG_CHANGE.match(body)
            return TagChange(ts, m.group(1), m.group(2), m.group(3).rstrip()) if m else None
        if body.startswith("BLOCK_START "):
            m = _BLOCK_START.match(body)
            return BlockStart(ts, m.group(1), m.group(2)) if m else None
        if body.startswith("BLOCK_END"):
            return BlockEnd(ts)
        if body == "CREATE_GAME":
            return CreateGame(ts)
        if m := _FULL_ENTITY.match(body):
            eid = parse_int(m.group(1))
            if eid is not None:
                self._pending = _Pending("full", ts, entity_id=eid, card_id=m.group(2))
        elif m := _UPDATE_ENTITY.match(body):
            eid = _entity_id(m.group(2))
            if eid is not None:
                kind = "show" if m.group(1) == "SHOW" else "change"
                self._pending = _Pending(kind, ts, entity_id=eid, card_id=m.group(3))
        elif m := _GAME_ENTITY.match(body):
            eid = parse_int(m.group(1))
            if eid is not None:
                self._pending = _Pending("game_entity", ts, entity_id=eid)
        elif m := _PLAYER.match(body):
            eid, player_id = parse_int(m.group(1)), parse_int(m.group(2))
            if eid is not None and player_id is not None:
                self._pending = _Pending("player", ts, entity_id=eid, player_id=player_id)
        return None
