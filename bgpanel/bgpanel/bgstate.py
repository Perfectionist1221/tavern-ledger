"""Battlegrounds game state on top of the entity table; produces the panel snapshot."""
import re
from dataclasses import dataclass, field

from bgpanel.entities import Entity, EntityStore, parse_int
from bgpanel.events import (BlockStart, ChangeEntity, ChoiceEntity, ChoiceStart, CreateGame, FullEntity,
                            GameEntityDef, GameType, PlayerDef, ShowEntity, TagChange)
from bgpanel.logparse import LogParser
from bgpanel import pairing
from bgpanel.resultgate import ResultGate

# Keyword tags in the order the oracle lists them.
KEYWORDS = (("TAUNT", "taunt"), ("DIVINE_SHIELD", "divine_shield"), ("REBORN", "reborn"),
            ("VENOMOUS", "venomous"), ("WINDFURY", "windfury"), ("STEALTH", "stealth"),
            ("DEATHRATTLE", "deathrattle"), ("BACON_RALLY", "rally"), ("KEYWORD_RESILIENT", "resilient"))
_TERMINAL_PLAYSTATES = {"WON", "LOST", "CONCEDED", "TIED"}
_HERO_DISPLAY_TAGS = {"HEALTH", "DAMAGE", "ARMOR", "PLAYER_LEADERBOARD_PLACE"}
_PROGRESS_TAGS = ("PLAYER_TECH_LEVEL", "PLAYER_TRIPLES")
# GameEntity tag 3533 drops from 1 to 0 once both boards are set up, before start-of-combat
# effects. The client logs it as a number; some tag tables name it.
_COMBAT_SETUP_TAGS = {"3533", "IGNORE_MODIFIER_HERO_POWER_CHECK"}
_MAX_PROBLEMS = 20
# Tags of an offered hero that change how the hero choice looks (screen order, locked).
_HERO_CHOICE_TAGS = {"ZONE_POSITION", "BACON_LOCKED_MULLIGAN_HERO"}
# GameEntity tag set while the timewarped tavern is open, and the tags of an offered card that matter.
_ALT_TAVERN_TAG = "BACON_ALT_TAVERN_IN_PROGRESS"
_TIMEWARP_TAGS = {"BACON_TIMEWARPED", "TECH_LEVEL"}
_SKIN_SUFFIX = "_SKIN_"
_DUO_GAME_TYPE = "GT_BATTLEGROUNDS_DUO"   # ranked duos; friendly and vs-AI duos add a suffix
_TEAMMATE_TAG = "BACON_DUO_TEAMMATE_PLAYER_ID"  # on the local Player entity, in duos
_TEAM_TAG = "BACON_DUO_TEAM_ID"  # on the local Player entity and on the other players' leaderboard heroes, in duos
_FIRST_TAG = "BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT"  # same places as the team; flips every round
# On the local and the placeholder Player entity during a combat: the player now fighting on that side. In duos
# it is written inside the setup window in which that player comes on.
_COMBAT_PLAYER_TAG = "BACON_CURRENT_COMBAT_PLAYER_ID"
_GHOST_TAG = "BACON_ODD_PLAYER_OUT"  # on the local Player entity and hero: this turn's opponent is a ghost
_GONE_ZONES = {"REMOVEDFROMGAME", "GRAVEYARD"}
# What a game has gathered that a reconnect must not lose (see _resume).
_CARRIED = ("_mode", "_players", "_hero_owner", "_next_opponent", "_opponents", "_combat", "_team_records",
            "_staged", "_shop_cards", "_held_cards")
# Card types a composition is made of: what counts among the cards the player holds (not the tavern's buttons).
_HELD_TYPES = ("MINION", "SPELL", "BATTLEGROUND_SPELL", "BATTLEGROUND_TRINKET")
_TS = re.compile(r"^[A-Z] (\d{2}:\d{2}:\d{2})")


@dataclass
class _Player:
    player_id: int
    hero_entity: int
    tier: int = 1
    tier_history: list[dict] = field(default_factory=list)
    triples: int = 0
    triple_history: list[dict] = field(default_factory=list)
    last_board: dict | None = None
    death_turn: int | None = None   # turn of the combat that eliminated this player
    record: dict[str, int] = field(default_factory=lambda: {"won": 0, "lost": 0, "tied": 0})
    team: int | None = None         # duos: team id, kept once seen (a replaced hero may not carry it)
    name: str | None = None         # the name the placeholder took when this player first came on to fight


def _no_record() -> dict[str, int]:
    return {"won": 0, "lost": 0, "tied": 0}


@dataclass
class _Combat:
    turn: int
    opponent: int | None = None
    captured: bool = False
    fallback: tuple[list, int | None, list] | None = None  # board just before it left play
    won: bool = False
    hurt: bool = False
    # Duos. Entities from first_new_id up were created during this combat. A setup window is open while
    # GameEntity tag 3533 is 1: window holds the players that came on in it, as {"opp": id, "own": id}.
    # pending: boards to take at the first attack, being empty when their window ended, as (side, player id,
    # whether it is the first window). windows: windows opened so far. boarded: players whose board this combat
    # has taken (or will take), never taken twice.
    first_new_id: int = 0
    window: dict | None = None
    windows_seen: bool = False
    windows: int = 0
    first_opponent: int | None = None  # duos: the first known opponent who came on (gives the team's record)
    pending: list = field(default_factory=list)
    boarded: set = field(default_factory=set)


class BGTracker:
    def __init__(self) -> None:
        self._parser = LogParser()
        self._store = EntityStore()
        self._gate = ResultGate()
        self.game_index = 0
        self.problems: list[str] = []
        self._dirty = False
        self._carry: dict | None = None  # the game in progress when CREATE_GAME came, until it is told apart
        self._reset_game(in_game=False)

    @property
    def deciding(self) -> bool:
        """True from a CREATE_GAME that came during a game until its GameEntity tells whether it starts a new
        game or continues that one after a reconnect (game_index then goes back to what it was)."""
        return self._carry is not None

    @property
    def in_game(self) -> bool:
        """True from CREATE_GAME until GameState shows the game over (ahead of the animation).

        The snapshot's in_game stays true until the result gate has released the last
        combat; this is the real end-of-game state, for archiving.
        """
        return self._in_game

    def _reset_game(self, in_game: bool) -> None:
        self._in_game = in_game
        self._mode = "solo"  # "duo" once the game type line names a duos game
        self._players: dict[int, _Player] = {}
        self._hero_owner: dict[int, int] = {}  # lobby hero entity id -> PLAYER_ID
        self._next_opponent: int | None = None
        # The local player's opponent of each turn as announced: turn -> (player id, a ghost).
        self._opponents: dict[int, tuple[int, bool]] = {}
        self._combat: _Combat | None = None
        self._team_records: dict[int, dict[str, int]] = {}  # duos: team id -> the local team's record against it
        # Duos: what a combat's later setup windows showed (the second wave), held until the result gate has let
        # that combat through: who came on later tells how the first pair's fight went. As ("board", player id,
        # board) or ("problem", text).
        self._staged: list[tuple] = []
        self._names_taken = 0  # how many of the store's placeholder names have been looked at
        self._resumed = False  # the entities written again after a reconnect are being read
        # The places last shown, and each player's health plus armour when the last recruit phase got under
        # way (see _places). Not carried over a reconnect: what the server writes anew then is what the client shows.
        self._shown_place: dict[int, int] = {}
        self._phase_health: dict[int, int] = {}
        self._phase_dead: dict[int, bool] = {}
        self._phase_turn = 0   # raw TURN of the recruit phase under way (STEP=MAIN_ACTION), 0 for none
        # For the composition list: every minion card the tavern has offered this game (which tribes are in
        # the lobby is not in the log: the offers tell), and the cards the local player held (board and hand)
        # when last looked at in a recruit phase.
        self._shop_cards: set[str] = set()
        self._held_cards: list[str] = []
        self._clear_hero_choices()
        self._clear_timewarp()

    def _clear_hero_choices(self) -> None:
        # The local player's MULLIGAN choice: its choice id and the offered heroes as
        # (entity id, card id as logged), in the order logged. None while no choice is open.
        self._hero_choice_id: int | None = None
        self._hero_choices: list[tuple[int, str]] = []
        self._collecting: str | None = None  # kind of the choice block whose entities are being read

    def _clear_timewarp(self) -> None:
        # The timewarped cards this visit to the timewarped tavern put on show and that are not bought
        # yet, as (entity id, card id as logged) in the order logged (the order on screen); the id of the
        # local player's latest choice there; and the timewarped cards of that choice block so far, and
        # whether that block is replacing the list (it brought a card not in it).
        self._timewarp_choice_id: int | None = None
        self._timewarp: list[tuple[int, str]] = []
        self._timewarp_block: list[tuple[int, str]] = []
        self._timewarp_replacing = False

    # ---- input ----

    def feed_line(self, line: str) -> bool:
        """Feed one Power.log line; True when the snapshot changed. Never raises."""
        self._dirty = False
        try:
            released = self._gate.feed_tasklist(line)
            if released is not None:  # PowerTaskList line: only drives the result gate
                if released:
                    self._flush_staged()
                return released
            events = self._parser.feed(line)
        except Exception as exc:  # parser safety net
            self._report_error(line, exc)
            return True
        for event in events:
            try:
                self._handle(event)
                self._take_names()
            except Exception as exc:
                self._report_error(line, exc)
        return self._dirty

    def _report_error(self, line: str, exc: Exception) -> None:
        m = _TS.match(line) if isinstance(line, str) else None
        where = f"日志时间 {m.group(1)}" if m else "某一行"
        self._problem(f"{where}处理出错（{type(exc).__name__}），已跳过该行")

    def _problem(self, text: str) -> None:
        if text not in self.problems and len(self.problems) < _MAX_PROBLEMS:
            self.problems.append(text)
            self._dirty = True

    def _handle(self, event) -> None:
        carry, self._carry = self._carry, None
        if isinstance(event, CreateGame):
            if carry is None and self._in_game and self._store.game_entity_id is not None:
                carry = {"fields": {name: getattr(self, name) for name in _CARRIED},
                         "game_entity": self._store.game_entity_id, "index": self.game_index,
                         "raw_turn": self._ent(self._store.game_entity_id).tag("TURN"),
                         "problems": self.problems}
            self._carry = carry
            self._store.apply(event)
            self.game_index += 1
            self.problems = []
            self._gate.reset()
            self._reset_game(in_game=True)
            self._dirty = True
            return
        if carry is not None and isinstance(event, GameEntityDef) and self._continues(carry, event):
            self._store.apply(event)
            self._resume(carry)
            return
        if isinstance(event, (BlockStart, TagChange)):
            self._resumed = False
        if isinstance(event, (ChoiceStart, ChoiceEntity)):
            self._on_choice(event)
            return
        if isinstance(event, GameType):
            mode = "duo" if event.value.startswith(_DUO_GAME_TYPE) else "solo"
            if mode != self._mode:
                self._mode = mode
                self._dirty = True
            return
        if isinstance(event, TagChange) and event.tag == "ZONE":
            self._remember_board_before_leaving(event)
        if isinstance(event, GameEntityDef) and event.entity_id == self._store.game_entity_id:
            self._resync_game(event)  # re-emitted after a reconnect
            return
        change = self._store.apply(event)
        if isinstance(event, (FullEntity, ShowEntity, ChangeEntity)):
            self._note_shop(event.entity_id)
        elif change is not None and change[1] in ("ZONE", "CONTROLLER"):
            self._note_shop(change[0])
        if isinstance(event, (FullEntity, ShowEntity, ChangeEntity, PlayerDef)):
            if not isinstance(event, PlayerDef):
                self._consider_hero(event.entity_id)
            if (event.entity_id in self._hero_owner or isinstance(event, PlayerDef)
                    or self._is_hero_choice(event.entity_id)):
                self._dirty = True
            if (not isinstance(event, PlayerDef) and "PLAYER_LEADERBOARD_PLACE" in event.tags
                    and event.entity_id in self._hero_owner):
                self._settle_places()  # a place written with the entity (after a reconnect): shown as written
                if not self._in_combat_turn():  # ... in a recruit phase already under way: its health from here
                    if self._resumed:          # (a reconnect: the recruit phase is under way from here)
                        self._start_recruit_hold()
                    else:                      # (a replaced hero: the hold, if any, goes on)
                        self._phase_health = {pid: health for pid, (_, health, _) in self._tag_places().items()}
            for tag in _PROGRESS_TAGS:  # a re-emitted definition may carry missed progress
                if tag in event.tags:
                    self._on_tag(event.entity_id, tag, None, event.tags[tag])
            # ... and, after a reconnect into a recruit phase, an opponent announced meanwhile (a new game's
            # first definitions carry one too, for no turn: never taken)
            if (self._resumed and isinstance(event, PlayerDef) and "NEXT_OPPONENT_PLAYER_ID" in event.tags
                    and not self._in_combat_turn()):
                self._on_tag(event.entity_id, "NEXT_OPPONENT_PLAYER_ID", None, event.tags["NEXT_OPPONENT_PLAYER_ID"])
        elif isinstance(event, BlockStart) and event.block_type == "ATTACK":
            if self._combat is not None and self._combat.windows_seen:
                self._take_pending()
            elif self._combat is not None and not self._combat.captured:
                self._capture(*self._board())
        elif isinstance(event, TagChange) and change is not None:
            self._on_tag(*change)

    @staticmethod
    def _continues(carry: dict, event: GameEntityDef) -> bool:
        """After a reconnect the client writes the game anew: CREATE_GAME, then every entity as it is now. Unlike
        a new game's, that GameEntity already has a turn (in the archived reconnect: TURN and STATE=RUNNING; a
        new game's has neither). It continues the game in progress when it is the same entity and the turn has
        not gone back."""
        raw = _int(event.tags.get("TURN"))
        return event.entity_id == carry["game_entity"] and raw > 0 and raw >= carry["raw_turn"]

    def _resume(self, carry: dict) -> None:
        """Go on with the game that was in progress: its players and what was recorded of them (entity ids stay
        the same over a reconnect). An open combat is kept when the game is still in it, else given up."""
        for name, value in carry["fields"].items():
            setattr(self, name, value)
        self.game_index = carry["index"]
        self.problems = carry["problems"]
        self._resumed = True
        raw = self._ent(self._store.game_entity_id).tag("TURN")
        if self._combat is not None and not (raw % 2 == 0 and self._combat.turn == (raw + 1) // 2):
            self._abandon_combat()
        self._flush_staged()
        self._dirty = True

    def _take_names(self) -> None:
        """Give each name the placeholder player newly took to the player it stands for. The placeholder is
        renamed when a combat starts, to the opponent who comes on first: the player announced as the next
        opponent (in the archived games, every time). Not a player's name: the names it has while recruiting
        (the bartender) and while a ghost fights (the ghost's own name), and whatever cannot be placed."""
        aliases = self._store.aliases
        while self._names_taken < len(aliases):
            name = aliases[self._names_taken]
            self._names_taken += 1
            player = self._players.get(self._next_opponent) if self._next_opponent else None
            if (self._combat is None or player is None or player.name is not None
                    or player.player_id in (self._local_player_id(), self._teammate_id())
                    or self._fights_ghost(player) or any(p.name == name for p in self._players.values())):
                continue
            player.name = name
            self._dirty = True

    # ---- entity helpers ----

    def _ent(self, entity_id: int | None) -> Entity | None:
        return self._store.entities.get(entity_id) if entity_id is not None else None

    def _player_entities(self) -> tuple[Entity | None, Entity | None]:
        """(local Player entity, placeholder Player entity)."""
        local = dummy = None
        for entity_id in self._store.players.values():
            ent = self._ent(entity_id)
            if ent is None:
                continue
            if ent.tag("BACON_DUMMY_PLAYER") == 1:
                dummy = ent
            elif local is None:
                local = ent
        return local, dummy

    def _placeholder_controller(self) -> int | None:
        for player_id, entity_id in self._store.players.items():
            ent = self._ent(entity_id)
            if ent is not None and ent.tag("BACON_DUMMY_PLAYER") == 1:
                return player_id
        return None

    def _note_shop(self, entity_id: int) -> None:
        """Remember a minion standing in the tavern during a recruit phase (the placeholder's side then)."""
        ent = self._ent(entity_id)
        if (ent is None or not ent.card_id or ent.card_id in self._shop_cards or ent.raw("ZONE") != "PLAY"
                or ent.raw("CARDTYPE") != "MINION" or not self._in_game or self._in_combat_turn()):
            return
        game = self._ent(self._store.game_entity_id)
        if game is None or game.tag("TURN") <= 0 or ent.tag("CONTROLLER") != self._placeholder_controller():
            return
        self._shop_cards.add(ent.card_id)
        self._dirty = True

    def _held_now(self) -> list[str]:
        """Card ids of the minions, spells and trinkets on the local player's board and in hand right now."""
        placeholder = self._placeholder_controller()
        mine = [pid for pid in self._store.players if pid != placeholder]
        if len(mine) != 1:
            return []
        return sorted({ent.card_id for ent in self._store.entities.values()
                       if ent.card_id and ent.tag("CONTROLLER") == mine[0] and ent.raw("ZONE") in ("PLAY", "HAND")
                       and ent.raw("CARDTYPE") in _HELD_TYPES})

    def _local_player_id(self) -> int | None:
        local, _ = self._player_entities()
        if local is None:
            return None
        hero = self._ent(local.tag("HERO_ENTITY"))
        if hero is not None and hero.id in self._hero_owner:
            return self._hero_owner[hero.id]
        pid = local.tag("PLAYER_ID")
        return pid if 1 <= pid <= 8 else None

    def _in_combat_turn(self) -> bool:
        game = self._ent(self._store.game_entity_id)
        raw = game.tag("TURN") if game is not None else 0
        return raw > 0 and raw % 2 == 0

    def _teammate_id(self) -> int | None:
        local, _ = self._player_entities()
        pid = local.tag(_TEAMMATE_TAG) if local is not None else 0
        return pid if 1 <= pid <= 8 else None

    def _bg_turn(self) -> int:
        game = self._ent(self._store.game_entity_id)
        return (game.tag("TURN") + 1) // 2 if game is not None else 0

    def _consider_hero(self, entity_id: int) -> None:
        """Register the first HERO entity seen for each lobby PLAYER_ID (1-8), and follow a player's
        hero to a new entity when the hero is replaced (see _follow_replacement)."""
        ent = self._ent(entity_id)
        if ent is None or entity_id in self._hero_owner or ent.raw("CARDTYPE") != "HERO":
            return
        pid = ent.tag("PLAYER_ID")
        if not 1 <= pid <= 8:
            return
        if pid in self._players:
            self._follow_replacement(entity_id)
            return
        self._hero_owner[entity_id] = pid
        self._players[pid] = _Player(pid, entity_id, tier=max(1, ent.tag("PLAYER_TECH_LEVEL", 1)),
                                     triples=ent.tag("PLAYER_TRIPLES"))
        self._dirty = True

    def _follow_replacement(self, entity_id: int) -> None:
        """A hero that turns into another hero card gets a new entity (REPLACEMENT_ENTITY): from then
        on the leaderboard place, health, armour, tier and triples are written on the new one, and the
        old one is cleared. The sign is a HERO entity of the same player, under the same controller as
        the hero followed so far and not removed, that carries a leaderboard place, while the hero
        followed so far is alive: in the archived games only such a replacement does (the copies made
        for combats belong to the placeholder; older clients copy a player's hero, place included, when
        the player is knocked out, and that copy is not followed: the dead hero keeps the final place)."""
        ent = self._ent(entity_id)
        if ent is None or ent.raw("CARDTYPE") != "HERO" or ent.tag("PLAYER_LEADERBOARD_PLACE") <= 0:
            return
        player = self._players.get(ent.tag("PLAYER_ID"))
        if player is None or player.hero_entity == entity_id or ent.raw("ZONE") in _GONE_ZONES:
            return
        current = self._ent(player.hero_entity)
        if current is not None and (ent.tag("CONTROLLER") != current.tag("CONTROLLER") or _is_dead(current)):
            return
        player.hero_entity = entity_id
        self._hero_owner[entity_id] = player.player_id
        if player.death_turn is None and _is_dead(ent):
            player.death_turn = self._bg_turn()
        self._dirty = True

    # ---- tag changes ----

    def _on_tag(self, entity_id: int, tag: str, old: str | None, new: str) -> None:
        if tag in _HERO_CHOICE_TAGS and self._is_hero_choice(entity_id):
            self._dirty = True
        if tag in _TIMEWARP_TAGS and any(eid == entity_id for eid, _ in self._timewarp):
            self._dirty = True
        if entity_id == self._store.game_entity_id:
            self._on_game_tag(tag, old, new)
            return
        if tag in ("PLAYER_ID", "CARDTYPE"):
            self._consider_hero(entity_id)
        elif tag == "PLAYER_LEADERBOARD_PLACE" and entity_id not in self._hero_owner:
            self._follow_replacement(entity_id)
        local, dummy = self._player_entities()
        value = self._ent(entity_id).tag(tag)
        if dummy is not None and entity_id == dummy.id:
            if tag == _COMBAT_PLAYER_TAG and value and self._combat is not None:
                self._combat.opponent = value
                if self._combat.first_opponent is None and value in self._players:
                    self._combat.first_opponent = value
                if self._combat.window is not None:
                    self._combat.window["opp"] = value
            return
        local_pid = self._local_player_id()
        pid = self._hero_owner.get(entity_id)
        if local is not None and entity_id == local.id:
            pid = local_pid
            if tag in _PROGRESS_TAGS and self._mode == "duo" and self._in_combat_turn():
                # In duos, while the teammate fights from the local side, the local Player entity carries
                # the teammate's tier and triples, then gets the local player's own back. The local
                # player's own progress only changes while recruiting (in solo too), and the local hero
                # entity carries it as well.
                return
            if tag == _COMBAT_PLAYER_TAG and value and self._combat is not None and self._combat.window is not None:
                self._combat.window["own"] = value
            if tag == "HERO_ENTITY":
                self._dirty = True
            elif tag == "PLAYSTATE" and new.strip() in _TERMINAL_PLAYSTATES:
                self._end_game()
        if pid is None:
            return
        player = self._players.get(pid)
        is_local = pid == local_pid
        if tag == "PLAYER_LEADERBOARD_PLACE" and player is not None and entity_id == player.hero_entity:
            self._settle_places()
        if tag == "PLAYER_TECH_LEVEL" and player is not None and value > player.tier:
            player.tier = value
            player.tier_history.append({"tier": value, "turn": self._bg_turn()})
            self._dirty = True
        elif tag == "PLAYER_TRIPLES" and player is not None and value > player.triples:
            for count in range(player.triples + 1, value + 1):
                player.triple_history.append({"count": count, "turn": self._bg_turn()})
            player.triples = value
            self._dirty = True
        elif tag == "NEXT_OPPONENT_PLAYER_ID" and is_local and value:
            self._next_opponent = value
            self._record_opponent(value)
            self._dirty = True
        elif tag == _GHOST_TAG and is_local and value == 1:
            self._record_ghost()
        elif entity_id in self._hero_owner and tag in _HERO_DISPLAY_TAGS:
            self._dirty = True
        if (player is not None and player.death_turn is None and entity_id == player.hero_entity
                and _is_dead(self._ent(entity_id))):
            player.death_turn = self._bg_turn()
            self._dirty = True
        if is_local and self._combat is not None and player is not None and entity_id == player.hero_entity:
            old_value = _int(old)
            if tag == "BACON_WON_LAST_COMBAT" and value == 1:
                self._combat.won = True
            elif (tag == "DAMAGE" and value > old_value) or (tag == "ARMOR" and value < old_value):
                self._combat.hurt = True

    def _paired_turn(self) -> int:
        """Turn that a pairing logged now is for: pairings are logged in the combat before that turn (or
        at the start of its recruit phase), so TURN // 2 + 1."""
        game = self._ent(self._store.game_entity_id)
        return game.tag("TURN") // 2 + 1 if game is not None else 0

    def _record_opponent(self, pid: int) -> None:
        """The local player's next opponent was announced. A ghost is the board of a player already out."""
        turn = self._paired_turn()
        if turn < 1:
            return
        opponent = self._players.get(pid)
        ghost = opponent is not None and _is_dead(self._ent(opponent.hero_entity))
        self._opponents[turn] = (pid, ghost)

    def _record_ghost(self) -> None:
        """The game flags the local player as the one fighting the ghost (BACON_ODD_PLAYER_OUT), at the
        start of the recruit phase, after the opponent was announced; the flag of the turn before is
        still set when the next opponent is announced, so it is only taken when it is set."""
        turn = self._paired_turn()
        if turn in self._opponents:
            self._opponents[turn] = (self._opponents[turn][0], True)

    def _on_game_tag(self, tag: str, old: str | None, new: str) -> None:
        if tag == "STATE" and new.strip() == "COMPLETE":
            self._end_game()
        elif tag == "STEP":
            if new.strip() == "MAIN_ACTION" and not self._in_combat_turn():  # a recruit phase is under way
                # ... with the places its opening steps ended on, whether or not anybody's health changed
                # (seen in a saved game: two players level through a whole combat, swapped in those steps,
                # shown as the last tags said)
                placed = {pid: tag for pid, (tag, _, _) in self._tag_places().items() if tag > 0}
                if len(set(placed.values())) == len(placed):
                    self._shown_place = placed
                self._start_recruit_hold()
        elif tag == _ALT_TAVERN_TAG:
            if _int(new) != 1:
                self._clear_timewarp()
            self._dirty = True
        elif tag in _COMBAT_SETUP_TAGS:
            if _int(old) == 1 and _int(new) == 0:
                if self._mode == "duo":
                    self._close_window()
                else:
                    self._capture_at_setup()
            elif _int(new) == 1 and _int(old) != 1 and self._mode == "duo" and self._combat is not None:
                self._take_pending()  # a side whose board was still empty: as it was when the next window opens
                self._combat.window = {"opp": None, "own": None}
                self._combat.windows += 1
        elif tag == "TURN":
            raw = _int(new)
            self._dirty = True
            if self._hero_choice_id is not None:  # heroes are picked before turn 1: the choice is over
                self._clear_hero_choices()
            self._clear_timewarp()  # the timewarped tavern opens at the start of a turn, never across one
            if raw > 0 and raw % 2 == 0:
                if self._combat is not None:
                    self._abandon_combat()
                self._gate.release()
                self._flush_staged()
                places = self._places()
                self._gate.freeze(raw, {pid: self._live_values(p, places)
                                        for pid, p in self._players.items()},
                                  self._live_game_values())
                self._combat = _Combat(turn=(raw + 1) // 2,
                                       first_new_id=max(self._store.entities, default=0) + 1)
            else:
                if self._combat is not None:
                    self._finish_combat()
                self._gate.settle()
                self._flush_staged()

    def _resync_game(self, event: GameEntityDef) -> None:
        """GameEntity re-defined (reconnect): follow a changed TURN, never stay frozen."""
        game = self._ent(event.entity_id)
        old_turn = game.tag("TURN")
        self._store.apply(event)
        new_turn = game.tag("TURN")
        if new_turn != old_turn:
            if self._combat is not None:
                self._abandon_combat()
            self._on_game_tag("TURN", str(old_turn), str(new_turn))
        self._gate.release()
        self._flush_staged()
        self._dirty = True

    def _end_game(self) -> None:
        # The game ends during the last combat, so the phase never returns to recruit:
        # commit that combat's result now (the gate shows it once the animation is over).
        if self._combat is not None:
            self._finish_combat()
        self._gate.settle()
        self._flush_staged()
        if self._in_game:
            self._in_game = False
            self._dirty = True

    # ---- hero choice ----

    def _is_hero_choice(self, entity_id: int) -> bool:
        return any(eid == entity_id for eid, _ in self._hero_choices)

    def _is_local_name(self, name: str) -> bool:
        local, _ = self._player_entities()
        return local is not None and self._store.names.get(name) == local.id

    def _is_local_entity(self, entity_id: int) -> bool:
        """False only for an entity known to be controlled by another player (a check for
        choice blocks of older clients, which do not name the player)."""
        local, _ = self._player_entities()
        ent = self._ent(entity_id)
        if local is None or ent is None or "CONTROLLER" not in ent.tags:
            return True
        return ent.tag("CONTROLLER") == local.tag("PLAYER_ID")

    def _on_choice(self, event) -> None:
        """Follow the local player's MULLIGAN choice: the heroes offered, until one is chosen.
        And the local player's GENERAL choices while the timewarped tavern is open: the cards on show.

        Rerolls need nothing here: they replace the card of the same entity (CHANGE_ENTITY).
        The timewarped tavern offers its cards as a choice; each card bought is a chosen block (it leaves
        the list), after which the cards left that are still affordable are offered again as a new choice.
        """
        if isinstance(event, ChoiceStart):
            self._collecting = None
            if event.player and not self._is_local_name(event.player):
                return
            if event.kind == "offer" and event.choice_type == "MULLIGAN":
                self._hero_choice_id = event.choice_id
                self._hero_choices = []
                self._collecting = "offer"
                self._dirty = True
            elif event.kind == "offer" and event.choice_type == "GENERAL" and self._alt_tavern_open():
                self._timewarp_choice_id = event.choice_id
                self._timewarp_block = []
                self._timewarp_replacing = False
                self._collecting = "timewarp"
            elif event.kind == "chosen" and event.choice_id == self._hero_choice_id:
                self._clear_hero_choices()
                self._dirty = True
            elif event.kind == "chosen" and event.choice_id == self._timewarp_choice_id:
                self._timewarp_choice_id = None
                self._collecting = "bought"
        elif event.kind == "offer" and self._collecting == "offer":
            if not self._is_hero_choice(event.entity_id) and self._is_local_entity(event.entity_id):
                self._hero_choices.append((event.entity_id, event.card_id))
                self._dirty = True
        elif event.kind == "offer" and self._collecting == "timewarp":
            self._on_timewarp_entity(event.entity_id, event.card_id)
        elif event.kind == "chosen" and self._collecting == "bought":
            self._timewarp = [(eid, card) for eid, card in self._timewarp if eid != event.entity_id]
            self._dirty = True

    def _on_timewarp_entity(self, entity_id: int, card_id: str) -> None:
        """One card of a choice in the timewarped tavern. A block whose timewarped cards are all in the
        list (the cards left, offered again after a purchase: only the affordable ones) leaves it as it
        is; a block with a timewarped card not in it (the first block of the visit, or a refresh)
        replaces it; cards that are not timewarped (say a discover from a card in hand) are ignored."""
        ent = self._ent(entity_id)
        if (ent is None or ent.tag("BACON_TIMEWARPED") != 1 or not self._is_local_entity(entity_id)
                or any(eid == entity_id for eid, _ in self._timewarp_block)):
            return
        self._timewarp_block.append((entity_id, card_id))
        if self._timewarp_replacing:
            self._timewarp.append((entity_id, card_id))
        elif all(eid != entity_id for eid, _ in self._timewarp):
            self._timewarp_replacing = True
            self._timewarp = list(self._timewarp_block)
        else:
            return
        self._dirty = True

    def _alt_tavern_open(self) -> bool:
        game = self._ent(self._store.game_entity_id)
        return game is not None and game.tag(_ALT_TAVERN_TAG) == 1

    def _timewarp_view(self) -> list[dict]:
        """The timewarped cards on show in the local player's timewarped tavern, left to right.
        Held back while the previous combat is still being played out on screen: the offer arrives
        with the combat's data, ahead of the animation, and the tavern is not on screen yet."""
        if not self._alt_tavern_open() or self._gate.frozen:
            return []
        rows = []
        for entity_id, logged_card in self._timewarp:
            ent = self._ent(entity_id)
            if ent is None or ent.tag("BACON_TIMEWARPED") != 1:
                continue
            tier = ent.tag("TECH_LEVEL")
            rows.append({"card_id": ent.card_id or logged_card, "tier": tier if tier > 0 else None})
        return rows

    def _hero_choice_view(self) -> list[dict]:
        """The offered heroes in screen order (left to right by zone position)."""
        rows = []
        for index, (entity_id, logged_card) in enumerate(self._hero_choices):
            ent = self._ent(entity_id)
            card_id = (ent.card_id if ent is not None else "") or logged_card
            position = ent.tag("ZONE_POSITION") if ent is not None else 0
            rows.append(((position if position > 0 else 99, index), {
                "card_id": card_id,
                "base_card_id": card_id.split(_SKIN_SUFFIX, 1)[0],
                "locked": ent is not None and ent.tag("BACON_LOCKED_MULLIGAN_HERO") == 1}))
        rows.sort(key=lambda row: row[0])
        return [view for _, view in rows]

    # ---- combat ----

    def _board(self) -> tuple[list, int | None, list]:
        """(minions, hand_count, hand_known) of the placeholder side right now."""
        controller = self._placeholder_controller()
        minions, hand = [], []
        for ent in self._store.entities.values():
            if controller is None or ent.tag("CONTROLLER") != controller:
                continue
            zone = ent.raw("ZONE")
            if zone == "PLAY" and ent.raw("CARDTYPE") == "MINION":
                minions.append(ent)
            elif zone == "HAND":
                hand.append(ent)
        minions.sort(key=lambda e: e.tag("ZONE_POSITION"))
        board = [_minion_view(e) for e in minions]
        # hand_known stays empty until cards actually revealed on screen can be told apart from the rest.
        known: list = []
        return board, (len(hand) if controller is not None else None), known

    def _remember_board_before_leaving(self, event: TagChange) -> None:
        """Fallback for a combat without ATTACK: keep the board as it was before it is cleared."""
        combat = self._combat
        if combat is None or combat.captured or combat.fallback is not None or combat.windows_seen:
            return
        ent = self._ent(self._store.resolve(event.entity))
        if (ent is not None and ent.raw("ZONE") == "PLAY" and ent.raw("CARDTYPE") == "MINION"
                and ent.tag("CONTROLLER") == self._placeholder_controller()):
            combat.fallback = self._board()

    def _capture_at_setup(self) -> None:
        """Board as the opponent built it; else leave it to the first attack or the fallback."""
        combat = self._combat
        if combat is None or combat.captured or combat.opponent not in self._players:
            return
        board = self._board()
        if board[0]:
            self._capture(*board)

    def _capture(self, minions: list, hand_count: int | None, hand_known: list) -> None:
        combat = self._combat
        combat.captured = True
        player = self._players.get(combat.opponent) if combat.opponent else None
        if player is None:
            self._problem(f"第 {combat.turn} 回合战斗的对手无法识别，未记录其阵容")
            return
        player.last_board = self._board_record(player, minions, hand_count, hand_known, self._fights_ghost(player))
        self._dirty = True

    def _fights_ghost(self, player: _Player) -> bool:
        """The placeholder side is a ghost (the board of a player already out)."""
        _, dummy = self._player_entities()
        hero = self._ent(dummy.tag("HERO_ENTITY")) if dummy is not None else None
        lobby_hero = self._ent(player.hero_entity)
        return (any(h is not None and h.tag("BACON_IS_KEL_THUZAD") == 1 for h in (hero, lobby_hero))
                or _is_dead(lobby_hero))

    def _board_record(self, player: _Player, minions: list, hand_count: int | None, hand_known: list,
                      ghost: bool) -> dict:
        """A player's last board as the snapshot gives it, with his tier and triples at this moment."""
        return {"turn": self._combat.turn, "ghost": ghost, "minions": minions,
                "hand_count": hand_count, "hand_known": hand_known,
                "tier": player.tier, "triples": player.triples}

    def _abandon_combat(self) -> None:
        """An open combat whose end was never seen: keep its board, commit no result."""
        self._problem(f"第 {self._combat.turn} 回合的战斗因重连未能判定结果")
        self._combat = None

    def _finish_combat(self) -> None:
        combat = self._combat
        if combat.windows_seen:
            self._take_pending()
        elif not combat.captured:
            self._capture(*(combat.fallback or self._board()))
        self._combat = None
        result = "won" if combat.won else "lost" if combat.hurt else "tied"
        opponent = combat.first_opponent if self._mode == "duo" and combat.first_opponent else combat.opponent
        player = self._players.get(opponent) if opponent else None
        team = self._team_id(opponent) if player is not None and self._mode == "duo" else None
        if player is None or (self._mode == "duo" and team is None):
            # with later windows, whether this shows would hint at a second wave: it waits for the gate too
            self._report(f"第 {combat.turn} 回合战斗的对手无法识别，胜负未计入", combat.windows <= 1)
        elif team is not None:  # duos: once per combat, against the opposing team
            self._team_records.setdefault(team, _no_record())[result] += 1
        else:
            player.record[result] += 1
        self._dirty = True

    # ---- duos: one board per player who came on, taken when his setup window ends ----

    def _close_window(self) -> None:
        """A setup window ended. Each side whose player changed in it (the swap tag written in the window) has
        that player's board on it now: the opponent's on the placeholder side, the teammate's on the local side
        (the local player's own board is not needed). A window without a swap tag brings on a minion of a
        player who did not fight, for its damage: no board is taken from it."""
        combat = self._combat
        if combat is None or combat.window is None:
            return
        window, combat.window = combat.window, None
        combat.windows_seen = True
        first = combat.windows == 1
        opp = window["opp"]
        if opp is not None and opp not in self._players:
            self._report(f"第 {combat.turn} 回合战斗的对手无法识别，未记录其阵容", first)
        elif opp is not None and opp not in combat.boarded:
            combat.boarded.add(opp)
            self._take_board("opp", opp, at_attack=False, first=first)
        own = window["own"]
        if own is not None and own == self._teammate_id() and own in self._players and own not in combat.boarded:
            combat.boarded.add(own)
            self._take_board("own", own, at_attack=False, first=first)

    def _take_pending(self) -> None:
        combat = self._combat
        pending, combat.pending = combat.pending, []
        for side, pid, first in pending:
            self._take_board(side, pid, at_attack=True, first=first)

    def _take_board(self, side: str, pid: int, at_attack: bool, first: bool) -> dict | None:
        """Take the board of one side as pid's last board, and return it; None when an empty board at the end of
        the window waits for the first attack (a start-of-combat effect may still summon), as in solo.
        Only the first window's boards (each side's first player, who always comes on) go into the snapshot at
        once; later windows' boards wait for the result gate (see _staged)."""
        combat = self._combat
        minions, hand_count = self._side_board(side)
        if not minions and not at_attack:
            combat.pending = [e for e in combat.pending if e[0] != side] + [(side, pid, first)]
            return None
        player = self._players[pid]
        ghost = self._fights_ghost(player) if side == "opp" else False
        board = self._board_record(player, minions, hand_count, [], ghost)
        if first:
            player.last_board = board
            self._dirty = True
        else:
            self._staged.append(("board", pid, board))
        return board

    def _report(self, text: str, first: bool) -> None:
        if first:
            self._problem(text)
        else:
            self._staged.append(("problem", text))

    def _flush_staged(self) -> None:
        """The result gate has let the combat through (or nothing is held): show what its later windows showed."""
        if not self._staged or self._gate.frozen:
            return
        staged, self._staged = self._staged, []
        for item in staged:
            if item[0] == "board":
                player = self._players.get(item[1])
                if player is not None:
                    player.last_board = item[2]
            else:
                self._problem(item[1])
        self._dirty = True

    def _side_board(self, side: str) -> tuple[list, int | None]:
        """(minions, hand count) of one side now. The placeholder side as in solo. The local side only for the
        teammate: the minions created during this combat (the local player's own minions are never his), and
        no hand (the teammate's hand is not in the log)."""
        if side == "opp":
            minions, hand_count, _ = self._board()
            return minions, hand_count
        local, _ = self._player_entities()
        controller = local.tag("PLAYER_ID") if local is not None else None
        first_new = self._combat.first_new_id
        ents = sorted((e for e in self._store.entities.values()
                       if controller is not None and e.id >= first_new and e.tag("CONTROLLER") == controller
                       and e.raw("ZONE") == "PLAY" and e.raw("CARDTYPE") == "MINION"),
                      key=lambda e: e.tag("ZONE_POSITION"))
        return [_minion_view(e) for e in ents], None

    def _team_id(self, pid: int | None) -> int | None:
        """Duos: the team of a player (the local Player entity for the local player, the leaderboard hero for
        the others); None in solo or while unknown."""
        if self._mode != "duo" or pid is None:
            return None
        player = self._players.get(pid)
        if player is None:
            return None
        team = 0
        if pid == self._local_player_id():
            local, _ = self._player_entities()
            team = local.tag(_TEAM_TAG) if local is not None else 0
        else:
            hero = self._ent(player.hero_entity)
            team = hero.tag(_TEAM_TAG) if hero is not None else 0
        if team > 0:
            player.team = team
        return player.team

    def _fights_first(self, pid: int) -> bool | None:
        """Duos: whether the player is the one of his team who fights first in the next combat (the local Player
        entity for the local player, the leaderboard hero for the others); None in solo."""
        if self._mode != "duo":
            return None
        if pid == self._local_player_id():
            ent, _ = self._player_entities()
        else:
            player = self._players.get(pid)
            ent = self._ent(player.hero_entity) if player is not None else None
        return ent is not None and ent.tag(_FIRST_TAG) > 0

    # ---- output ----

    def snapshot(self) -> dict:
        game = self._ent(self._store.game_entity_id)
        raw_turn = game.tag("TURN") if game is not None else 0
        frozen = self._gate.frozen
        if frozen:  # the combat is still on screen, whatever GameState says
            raw_turn = self._gate.combat_turn
        shown_game = self._gate.view_game(self._live_game_values())
        local_pid = self._local_player_id()
        teammate = self._teammate_id()
        if self._in_game and not frozen and raw_turn % 2 == 1:  # combat copies and deaths never count
            self._held_cards = self._held_now()
        players = []
        places = self._places()
        for pid in sorted(self._players):
            p = self._players[pid]
            hero = self._ent(p.hero_entity)
            board = p.last_board
            shown = self._gate.view(pid, self._live_values(p, places))
            players.append({
                "player_id": pid,
                "hero": hero.card_id if hero is not None else "",
                "name": p.name,
                "is_local": pid == local_pid,
                "is_teammate": teammate is not None and pid == teammate and pid != local_pid,
                "team_id": self._team_id(pid),
                "fights_first": self._fights_first(pid),
                "health": shown["health"],
                "armor": shown["armor"],
                "place": shown["place"],
                "dead": shown["dead"],
                "dead_turn": shown.get("dead_turn"),
                "tier": p.tier,
                "tier_history": [dict(h) for h in p.tier_history],
                "triples": p.triples,
                "triple_history": [dict(h) for h in p.triple_history],
                "last_board": None if board is None else {
                    **board,
                    "minions": [{**m, "keywords": list(m["keywords"])} for m in board["minions"]],
                    "hand_known": [dict(h) for h in board["hand_known"]]},
                "record": dict(shown["record"]),
            })
        out = {
            "in_game": self._in_game or frozen,
            "game_index": self.game_index,
            "mode": self._mode,
            "turn": (raw_turn + 1) // 2,
            "phase": "combat" if frozen or (raw_turn > 0 and raw_turn % 2 == 0) else "recruit",
            "local_player_id": local_pid,
            "next_opponent_id": shown_game["next_opponent_id"],
            "players": players,
            "hero_choices": self._hero_choice_view(),
            "timewarp_offers": self._timewarp_view(),
            "shop_cards": sorted(self._shop_cards),
            "held_cards": list(self._held_cards),
            "problems": None,  # filled in last: the prediction may add a problem
            "result_gate": self._gate.mode,
            # duos: setup windows of the combat on screen that have been played out (see ResultGate)
            "duo_windows_shown": self._gate.shown_windows,
            "next_next": self._next_next(players, (raw_turn + 1) // 2, self._in_game or frozen, local_pid),
        }
        out["problems"] = list(self.problems)
        return out

    def _next_next(self, players: list[dict], turn: int, in_game: bool, local_pid: int | None) -> dict | None:
        """Prediction of the local player's opponent in the next turn's combat (solo only), from what the
        snapshot shows: places, health and deaths as the result gate lets them through, and only the
        opponents announced up to the turn on screen (the next one is logged during this turn's combat)."""
        if self._mode == "duo" or not in_game or local_pid is None:
            return None
        living = [p for p in players if not p["dead"]]
        places = {p["player_id"]: p["place"] for p in living}
        health = {p["player_id"]: p["health"] + p["armor"] for p in living}
        history = {t: v for t, v in self._opponents.items() if t <= turn}
        try:
            falls = pairing.could_fall(turn, health, local_pid)
            return pairing.predict(turn, local_pid, places, history, falls, health)
        except Exception as exc:  # a prediction is never worth a broken snapshot, but it is reported
            self._problem(f"下下回合对手预测出错（{type(exc).__name__}），本回合不显示预测")
            return None

    def _live_game_values(self) -> dict:
        """Game-level fields the result gate holds back during a combat."""
        return {"next_opponent_id": self._next_opponent}

    def _tag_places(self) -> dict[int, tuple[int, int, bool]]:
        """player id -> (place tag, health plus armour, dead)."""
        out = {}
        for pid, p in self._players.items():
            hero = self._ent(p.hero_entity)
            out[pid] = (hero.tag("PLAYER_LEADERBOARD_PLACE") if hero is not None else 0,
                        max(0, _health(hero)) + (hero.tag("ARMOR") if hero is not None else 0), _is_dead(hero))
        return out

    def _start_recruit_hold(self) -> None:
        """A recruit phase is under way: the health and deaths it started with, and its turn."""
        tags = self._tag_places()
        self._phase_health = {pid: health for pid, (_, health, _) in tags.items()}
        self._phase_dead = {pid: dead for pid, (_, _, dead) in tags.items()}
        game = self._ent(self._store.game_entity_id)
        self._phase_turn = game.tag("TURN") if game is not None else 0

    def _places(self) -> dict[int, int]:
        """Each player's place as the leaderboard on screen shows it. That is the place tag, with one
        exception: the server sometimes swaps the tags of living players level on health plus armour with
        nobody's health changing (seen in a saved game: two players on 10, swapped in the middle of a recruit
        phase), and the client leaves the portraits where they were. So when every player whose tag differs
        from the place last shown is alive, has the health he had when the last recruit phase got under way
        (STEP=MAIN_ACTION), and they are all level, the places last shown stay; the places the tags give at
        that step are always shown. Not the health the places last
        shown were reached with: a combat's outcome that brings a player level with another swaps the two
        back and forth, each step a clean order, up to the opening steps of the next turn, and the client ends
        on the last one (seen in a saved game: the local player down to 3 like another, four swaps after the
        TURN change, shown above him as the last tags said).
        Within a recruit phase under way the client moves no portrait at all, whoever's health or armour
        changes (seen by the user: armour picked in the recruit phase, 5 and +10 from a Timewarp offer), so
        the places shown stay until the combat starts, unless somebody died meanwhile (not seen: the tags).
        Solo only: in duos partners are always level."""
        tags = self._tag_places()
        out = {pid: tag for pid, (tag, _, _) in tags.items()}
        if self._mode == "duo":
            return out
        moved = [pid for pid, (tag, _, _) in tags.items() if tag > 0 and self._shown_place.get(pid, tag) != tag]
        game = self._ent(self._store.game_entity_id)
        in_recruit = (self._phase_turn > 0 and game is not None and game.tag("TURN") == self._phase_turn
                      and not self._in_combat_turn())
        if moved and in_recruit and all(self._phase_dead.get(pid) == dead for pid, (_, _, dead) in tags.items()):
            kept = {**out, **{pid: self._shown_place[pid] for pid in moved}}
            placed = [place for place in kept.values() if place > 0]
            if len(set(placed)) == len(placed):
                return kept
        if moved and all(not tags[pid][2] and self._phase_health.get(pid) == tags[pid][1] == tags[moved[0]][1]
                         for pid in moved):
            kept = {**out, **{pid: self._shown_place[pid] for pid in moved}}
            placed = [place for place in kept.values() if place > 0]
            # (a swap is logged one tag at a time: in between, two players share a place by tag, which keeping
            # the places shown undoes; keeping them must never make two players share one)
            if len(set(placed)) == len(placed) and self._bg_turn() >= 1:
                return kept
        return out

    def _settle_places(self) -> None:
        """A place tag changed. Once the tags are a clean order again (a swap is logged one tag at a time, two
        players sharing a place in between) and nothing is being held, they are the places shown."""
        tags = self._tag_places()
        placed = {pid: tag for pid, (tag, _, _) in tags.items() if tag > 0}
        if len(set(placed.values())) != len(placed) or self._places() != {pid: t[0] for pid, t in tags.items()}:
            return
        self._shown_place = placed

    def _live_values(self, p: _Player, places: dict[int, int] | None = None) -> dict:
        """The fields the result gate holds back during a combat."""
        hero = self._ent(p.hero_entity)
        places = self._places() if places is None else places
        # a hero the client did not write again after a reconnect: dead if it was seen to die
        dead = _is_dead(hero) or (hero is None and p.death_turn is not None)
        return {"health": max(0, _health(hero)),
                "armor": hero.tag("ARMOR") if hero is not None else 0,
                "place": places.get(p.player_id, 0),
                "dead": dead,
                "dead_turn": (p.death_turn or None) if dead else None,
                "record": self._record_of(p)}

    def _record_of(self, p: _Player) -> dict[str, int]:
        """The local player's record against this player; in duos, against this player's team (the same for both
        players of a team)."""
        if self._mode != "duo":
            return dict(p.record)
        team = self._team_id(p.player_id)
        return dict(self._team_records.get(team, _no_record())) if team is not None else _no_record()


def _minion_view(e: Entity) -> dict:
    return {"card_id": e.card_id, "atk": e.tag("ATK"),
            "health": e.tag("HEALTH") - e.tag("DAMAGE"),
            "golden": e.tag("PREMIUM") == 1,
            "keywords": [name for tag, name in KEYWORDS if e.tag(tag) == 1],
            "position": e.tag("ZONE_POSITION")}


def _int(text: str | None) -> int:
    parsed = parse_int(text.strip()) if text is not None else None
    return 0 if parsed is None else parsed


def _health(hero: Entity | None) -> int:
    return hero.tag("HEALTH") - hero.tag("DAMAGE") if hero is not None else 0


def _is_dead(hero: Entity | None) -> bool:
    return hero is not None and hero.tag("HEALTH") > 0 and _health(hero) <= 0
