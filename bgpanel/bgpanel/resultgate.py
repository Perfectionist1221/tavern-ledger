"""Hold back combat outcomes until the client has played the combat out.

GameState.DebugPrintPower() lines arrive when the client receives data, ahead of the
animation; PowerTaskList.DebugPrintPower() lines follow the animation (controller's
assumption, to be verified on a real untrimmed log in Task 8). While a combat is pending,
the snapshot shows each player's sensitive fields (health, armor, dead, place, record)
and the game-level ones (next opponent) as they were when the combat started; the
tracker also keeps showing that combat's phase and turn, and the game as running.

PowerTaskList lags behind GameState, so after a new game starts (reset) it may still be
playing out the previous game. Its lines are ignored until it reaches the new game's
CREATE_GAME; until then the gate works in GameState mode. If that CREATE_GAME arrives
while a combat is held, the gate switches to tasklist mode and that combat is released
once PowerTaskList (which replays the new game from its start) shows it over.
"""
import re

from bgpanel.entities import parse_int

_TASKLIST = re.compile(r"^[A-Z] \S+ PowerTaskList\.DebugPrintPower\(\) - ")
_GAME_TAG = re.compile(r"^\s*TAG_CHANGE Entity=GameEntity tag=(TURN|STATE|3533) value=(\S+)")


class ResultGate:
    def __init__(self) -> None:
        self.reset()
        self._awaiting_game = False   # no game started yet: take PowerTaskList lines as they come

    def reset(self) -> None:
        """A new game started (in the GameState stream)."""
        self._awaiting_game = True    # until PowerTaskList shows its CREATE_GAME
        self._seen_tasklist = False
        self._shown_turn = 0          # last GameEntity TURN seen in the PowerTaskList stream
        self._shown_complete = False
        self._shown_windows = 0       # setup windows PowerTaskList has shown ended since its last TURN
        self._frozen: dict[int, dict] | None = None
        self._frozen_game: dict = {}
        self._combat_turn = 0         # raw (even) GameState TURN of the pending combat
        self._settled = False         # GameState stream has left that combat

    @property
    def mode(self) -> str:
        return "tasklist" if self._seen_tasklist else "gamestate"

    def feed_tasklist(self, line: str) -> bool | None:
        """None if not a PowerTaskList line; else whether a freeze was released."""
        m = _TASKLIST.match(line)
        if not m:
            return None
        body = line[m.end():]
        if body.strip() == "CREATE_GAME":
            self._awaiting_game = False
            self._shown_turn = 0
            self._shown_complete = False
        elif self._awaiting_game:     # the previous game still playing out
            return False
        self._seen_tasklist = True
        tag = _GAME_TAG.match(body)
        if tag:
            name, value = tag.groups()
            turn = parse_int(value) if name == "TURN" else None
            if turn is not None:
                if turn > self._shown_turn:
                    self._shown_windows = 0
                self._shown_turn = max(self._shown_turn, turn)
            elif name == "3533" and value == "0":
                self._shown_windows += 1
            elif name == "STATE" and value == "COMPLETE":
                self._shown_complete = True
        return self._try_release()

    def freeze(self, combat_turn: int, values: dict[int, dict],
               game_values: dict | None = None) -> None:
        """A combat started: hold the given per-player and game-level values until it is shown over."""
        self._frozen = values
        self._frozen_game = dict(game_values or {})
        self._combat_turn = combat_turn
        self._settled = False

    @property
    def frozen(self) -> bool:
        return self._frozen is not None

    @property
    def shown_windows(self) -> int:
        """Duos: how many setup windows of the combat held back the client has played out (a partner
        comes on in each after the first); 0 while it has not reached that combat, or cannot be told."""
        if self._frozen is None or not self._seen_tasklist or self._shown_turn != self._combat_turn:
            return 0
        return self._shown_windows

    @property
    def combat_turn(self) -> int:
        """Raw (even) GameState TURN of the combat held back (meaningful while frozen)."""
        return self._combat_turn

    def settle(self) -> bool:
        """GameState is back in recruit (or the game ended); True if released."""
        self._settled = True
        return self._try_release()

    def release(self) -> bool:
        was = self._frozen is not None
        self._frozen = None
        self._frozen_game = {}
        return was

    def view(self, player_id: int, live: dict) -> dict:
        if self._frozen is not None and player_id in self._frozen:
            return self._frozen[player_id]
        return live

    def view_game(self, live: dict) -> dict:
        if self._frozen is None:
            return live
        return {key: self._frozen_game.get(key, value) for key, value in live.items()}

    def _try_release(self) -> bool:
        if self._frozen is None:
            return False
        if self._seen_tasklist:
            if self._shown_turn > self._combat_turn or self._shown_complete:
                return self.release()
            return False
        return self.release() if self._settled else False
