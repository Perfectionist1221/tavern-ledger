"""Entity table: folds parser events into entities and their tags."""
import re
from dataclasses import dataclass, field

from bgpanel.events import (ChangeEntity, CreateGame, FullEntity, GameEntityDef,
                            PlayerDef, PlayerName, ShowEntity, TagChange)

_BRACKET_ID = re.compile(r"\bid=([0-9]+)")


def parse_int(text: str) -> int | None:
    """ASCII-decimal int or None; never raises (also for over-long digit strings)."""
    body = text[1:] if text[:1] == "-" else text
    if not (body.isascii() and body.isdigit()):
        return None
    try:
        return int(text)
    except ValueError:  # beyond Python's int-string digit limit
        return None


@dataclass
class Entity:
    id: int
    card_id: str = ""
    tags: dict[str, str] = field(default_factory=dict)

    def tag(self, name: str, default: int = 0) -> int:
        value = self.tags.get(name)
        parsed = parse_int(value) if value is not None else None
        return default if parsed is None else parsed

    def raw(self, name: str) -> str | None:
        return self.tags.get(name)


class EntityStore:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.entities: dict[int, Entity] = {}
        self.game_entity_id: int | None = None
        self.players: dict[int, int] = {}
        self.names: dict[str, int] = {}
        self._named: set[int] = set()  # player entities that received a PlayerName line
        self.aliases: list[str] = []   # names the placeholder player took, in the order first seen

    def _entity(self, entity_id: int) -> Entity:
        entity = self.entities.get(entity_id)
        if entity is None:
            entity = self.entities[entity_id] = Entity(entity_id)
        return entity

    def _merge(self, entity_id: int, card_id: str, tags: dict[str, str]) -> None:
        entity = self._entity(entity_id)
        if card_id:
            entity.card_id = card_id
        entity.tags.update(tags)

    def apply(self, event) -> tuple[int, str, str | None, str] | None:
        match event:
            case CreateGame():
                self.reset()
            case GameEntityDef():
                self.game_entity_id = event.entity_id
                self._merge(event.entity_id, "", event.tags)
            case PlayerDef():
                self.players[event.player_id] = event.entity_id
                self._merge(event.entity_id, "", event.tags)
            case PlayerName():
                entity_id = self.players.get(event.player_id)
                if entity_id is not None:
                    self.names[event.name] = entity_id
                    self._named.add(entity_id)
            case FullEntity() | ShowEntity() | ChangeEntity():
                self._merge(event.entity_id, event.card_id, event.tags)
            case TagChange():
                entity_id = self.resolve(event.entity)
                if entity_id is None:
                    return None
                entity = self._entity(entity_id)
                old = entity.tags.get(event.tag)
                entity.tags[event.tag] = event.value
                return (entity_id, event.tag, old, event.value)
        return None

    def resolve(self, entity: str) -> int | None:
        text = entity.strip()
        if not text:
            return None
        if text.isascii() and text.isdigit():
            return parse_int(text)
        if text == "GameEntity":
            return self.game_entity_id
        if text.startswith("["):
            m = _BRACKET_ID.search(text)
            return parse_int(m.group(1)) if m else None
        if text in self.names:
            return self.names[text]
        # Unknown name: the placeholder player is renamed every combat (Opponent4,
        # Opponent6, ...) without a new PlayerName line, so alias it. It is the player
        # tagged BACON_DUMMY_PLAYER=1 (which may have its own PlayerName line);
        # without that tag, fall back to the single player that never got a name.
        dummies = [eid for eid in self.players.values()
                   if eid in self.entities and self.entities[eid].tag("BACON_DUMMY_PLAYER") == 1]
        candidates = dummies or [eid for eid in self.players.values() if eid not in self._named]
        if len(candidates) == 1:
            (eid,) = candidates
            self.names[text] = eid
            self.aliases.append(text)
            return eid
        return None
