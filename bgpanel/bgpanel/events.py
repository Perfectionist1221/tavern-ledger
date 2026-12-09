"""Typed events produced by the Power.log line parser."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CreateGame:
    ts: str


@dataclass(frozen=True)
class GameEntityDef:
    ts: str
    entity_id: int
    tags: dict[str, str]


@dataclass(frozen=True)
class PlayerDef:
    ts: str
    entity_id: int
    player_id: int
    tags: dict[str, str]


@dataclass(frozen=True)
class PlayerName:
    ts: str
    player_id: int
    name: str


@dataclass(frozen=True)
class GameType:
    """The game type from DebugPrintGame(), e.g. GT_BATTLEGROUNDS or GT_BATTLEGROUNDS_DUO."""
    ts: str
    value: str


@dataclass(frozen=True)
class FullEntity:
    ts: str
    entity_id: int
    card_id: str
    tags: dict[str, str]


@dataclass(frozen=True)
class ShowEntity:
    ts: str
    entity_id: int
    card_id: str
    tags: dict[str, str]


@dataclass(frozen=True)
class ChangeEntity:
    ts: str
    entity_id: int
    card_id: str
    tags: dict[str, str]


@dataclass(frozen=True)
class TagChange:
    ts: str
    entity: str  # raw text: entity number, "GameEntity", player name, or "[entityName=... id=N ...]"
    tag: str
    value: str


@dataclass(frozen=True)
class BlockStart:
    ts: str
    block_type: str
    entity: str  # raw text, as for TagChange.entity


@dataclass(frozen=True)
class BlockEnd:
    ts: str


@dataclass(frozen=True)
class ChoiceStart:
    """Header of a DebugPrintEntityChoices ("offer") or DebugPrintEntitiesChosen ("chosen") block."""
    ts: str
    kind: str         # "offer" or "chosen"
    choice_id: int
    player: str       # raw player name as logged; "" when the line has none (older clients)
    choice_type: str  # e.g. "MULLIGAN", "GENERAL"; "" for a chosen block


@dataclass(frozen=True)
class ChoiceEntity:
    """One Entities[i] line of the most recent choice block."""
    ts: str
    kind: str
    index: int
    entity_id: int
    card_id: str


Event = (CreateGame | GameEntityDef | PlayerDef | PlayerName | GameType | FullEntity | ShowEntity
         | ChangeEntity | TagChange | BlockStart | BlockEnd | ChoiceStart | ChoiceEntity)
