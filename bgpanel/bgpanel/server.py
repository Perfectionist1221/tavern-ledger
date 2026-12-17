"""Local server: tail the log, track the game, archive finished games, serve the panel."""
import argparse
import copy
import hashlib
import json
import os
import re
import signal
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

from bgpanel import carddb, cardwatch, comps, encounters, herostats, logkeep, ratings, unplugcheck, updatecheck
from bgpanel.art import DEFAULT_DIR as DEFAULT_ART_DIR, ArtCache
from bgpanel.bgstate import BGTracker
from bgpanel.carddb import CardDB
from bgpanel.comps import CompList
from bgpanel.herostats import HeroStats
from bgpanel.ratings import RatingBoards
from bgpanel import layout
from bgpanel.simproc import SimProcess
from bgpanel.tailer import Tailer
from bgpanel.timewarpstats import TimewarpStats

PROJECT_DIR = Path(__file__).resolve().parent.parent
INDEX_HTML = PROJECT_DIR / "web" / "index.html"
OVERLAY_HTML = PROJECT_DIR / "web" / "overlay.html"
LAYOUT_PATH = layout.DEFAULT_PATH
SHELL_BINARY = PROJECT_DIR / "shell" / "build" / "Panel"
SIM_BINARY = PROJECT_DIR.parent / "simsidecar" / "target" / "release" / "bgsim"  # separate GPL-3.0 program
DEFAULT_LOGS = Path("/Applications/Hearthstone/Logs")
DEFAULT_ARCHIVE = Path.home() / "Library/Application Support/bgpanel/games"
DEFAULT_PORT = 8765
KEEPALIVE_SECONDS = 15
_MAX_APP_PROBLEMS = 10
_DIGEST_LINES = 200
_ART_PATH = re.compile(r"/art/([A-Za-z0-9_]{1,64})\.jpg")
_ART_CACHE_CONTROL = "max-age=86400"
HERO_STATS_CHECK_SECONDS = 3600  # how often the background thread asks whether the statistics are out of date
# Cards whose (localized) name the placeholder player takes while it stands for no player: never looked up.
_PLACEHOLDER_CARDS = ("TB_BaconShopBob", "TB_BaconShop_HERO_KelThuzad")


def decorate(snapshot: dict, cards: CardDB) -> dict:
    """Copy of the snapshot with card names, tiers, hero names and board minions' printed stats added."""
    out = copy.deepcopy(snapshot)
    turn = out.get("turn") or 0

    def add_card(entry: dict) -> None:
        card_id = entry.get("card_id") or ""
        entry["name"] = cards.name(card_id)
        entry["tier"] = cards.tier(card_id)
        entry["timewarp"] = cards.is_timewarp(card_id)

    for choice in out.get("hero_choices", []):
        card_id, base = choice.get("card_id") or "", choice.get("base_card_id") or ""
        choice["name"] = cards.name(card_id if cards.has(card_id) or not base else base)
    for offer in out.get("timewarp_offers", []):
        offer["name"] = cards.name(offer.get("card_id") or "")
    for player in out.get("players", []):
        hero = player.get("hero") or ""
        player["hero_name"] = cards.name(hero) if hero else ""
        board = player.get("last_board")
        if board is None:
            continue
        for entry in board.get("minions", []) + board.get("hand_known", []):
            add_card(entry)
        for entry in board.get("minions", []):
            base = cards.base_stats(entry.get("card_id") or "", bool(entry.get("golden")))
            entry["base_atk"], entry["base_health"] = base if base is not None else (None, None)
        board["turns_ago"] = max(0, turn - (board.get("turn") or 0))
    next_next = out.get("next_next")
    if isinstance(next_next, dict):  # the candidates' hero names, for the status line
        names = {p.get("player_id"): p.get("hero_name") or "" for p in out.get("players", [])}
        next_next["heroes"] = [{"player_id": pid, "hero_name": names.get(pid, "")}
                               for pid in next_next.get("candidates") or []]
    return out


class _Game:
    """Raw lines of one game plus where (and whether) it has been archived."""

    def __init__(self, index: int):
        self.index = index
        self.stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.lines: list[str] = []  # held only until archived, then released
        self.count = 0              # lines belonging to this game, archived or not
        self.log_path: Path | None = None
        self.json_path: Path | None = None
        self.archived = False
        self.json_stale = False
        self.digest: str | None = None  # of its first lines: identifies a re-read of it


def _load_registry(archive_dir: Path) -> dict[str, _Game]:
    """Games archived by earlier runs, by digest, from the source_* fields of their .json files."""
    registry: dict[str, _Game] = {}
    try:
        paths = sorted(archive_dir.glob("*.json"))
    except Exception:
        return registry
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            digest, count = data["source_digest"], data["source_lines"]
            if not isinstance(digest, str) or type(count) is not int:
                continue
            log_path = path.with_suffix(".log")
            game = _Game(0)
            game.digest, game.count, game.archived = digest, count, True
            game.json_path = path
            game.log_path = log_path if log_path.is_file() else None
        except Exception:  # unreadable, not ours, or from an older version
            continue
        earlier = registry.get(digest)
        if earlier is None or count > earlier.count:
            registry[digest] = game
    return registry


class App:
    # Old log content is read without simulating, except its last stretch: a combat in progress when
    # bgpanel starts was logged within the last seconds, well inside this many bytes of the end.
    catchup_bytes = 1 << 20

    def __init__(self, logs_root: Path, archive_dir: Path, cards: CardDB,
                 clock: Callable[[], float] = time.monotonic, sim: SimProcess | None = None,
                 hero_stats: HeroStats | None = None, timewarp_stats: TimewarpStats | None = None,
                 duo_hero_stats: HeroStats | None = None, ratings: RatingBoards | None = None,
                 encounters_path: Path | None = None, card_changes: list[dict] | None = None,
                 comp_list: CompList | None = None):
        self.cards = cards
        # Cards whose text or stats changed since their simulation was checked (cardwatch): id -> name.
        self._changed_cards = {c["id"]: c.get("name") or c["id"] for c in card_changes or []}
        # Leaderboard ratings of the opponents met (refreshed by a background thread; names are matched here,
        # on this machine), and where the players met are recorded at the end of a game (None: nowhere).
        self._ratings = ratings
        self._encounters_path = encounters_path
        self._placeholder_names = {cards.name(card) for card in _PLACEHOLDER_CARDS if cards.has(card)}
        self._last_ratings_meta: dict | None = None
        # Refreshed by a background thread; only read here. Duos games use the duos hero file; there is
        # no duos timewarp file (timewarpstats.DUO_FILES), so duos games get no timewarp statistics.
        self._hero_stats = hero_stats
        self._duo_hero_stats = duo_hero_stats
        self._timewarp_stats = timewarp_stats
        self._comp_list = comp_list  # the compositions of the patch; refreshed like the statistics
        self._last_stats_metas: tuple = (None, None, None, None)
        self._sim = sim
        self._last_sim_view: tuple = (None, "off", 0)  # odds, sim status and resyncs last pushed
        self._game_mark: int | None = None  # sim line number of the current game's CREATE_GAME line
        self._simulating = False  # the sidecar's switch: off while reading old log content
        if sim is not None:
            sim.set_simulating(False)
        self._clock = clock
        self._last_lines_at: float | None = None  # clock() of the last tick that read new lines
        self._idle_minutes = 0
        self.archive_dir = Path(archive_dir)
        self._tailer = Tailer(Path(logs_root))
        self._unplug_check = unplugcheck.UnplugCheck(Path(logs_root))
        self._tracker = BGTracker()
        self._game: _Game | None = None
        # The game a CREATE_GAME seemed to end, its last state and its app problems, until the tracker tells
        # whether a new game started or that one goes on after a reconnect (see _settle_held).
        self._held: tuple[_Game | None, dict | None, list[str]] | None = None
        self._by_digest: dict[str, _Game] = _load_registry(self.archive_dir)
        self._prune_logs()
        self._app_problems: list[str] = []
        self._last_status = self._tailer.status
        self._last_next_next: dict | None = None  # last prediction pushed
        self._lock = threading.RLock()
        self.version = 0
        self.changed = threading.Condition()

    # ---- main loop step ----

    def tick(self) -> bool:
        """Read new log lines and feed the tracker; True when the state changed. Never raises."""
        with self._lock:
            try:
                changed = self._tick()
            except Exception as exc:
                self._problem(f"内部错误（{type(exc).__name__}），已跳过本次读取")
                changed = True
        if changed:
            with self.changed:
                self.version += 1
                self.changed.notify_all()
        return changed

    def _tick(self) -> bool:
        lines = self._tailer.poll()
        changed = self._tailer.status != self._last_status
        if lines:
            self._last_lines_at = self._clock()
        idle_minutes = self._idle_seconds() // 60
        if idle_minutes != self._idle_minutes:  # pages show the idle time in minutes
            self._idle_minutes = idle_minutes
            changed = True
        self._last_status = self._tailer.status
        ended_game_touched = False
        sim = self._sim
        catching_up = self._tailer.unread > self.catchup_bytes
        if sim is not None and self._simulating == catching_up:
            # Old content far from the end of the log is only read, not simulated (see catchup_bytes).
            self._simulating = not catching_up
            sim.set_simulating(self._simulating)
        for line in lines:
            if sim is not None:
                sim.feed(line)  # only queues: never blocks
            try:
                pre = self._decorated() if "CREATE_GAME" in line else None
                index_before = self._tracker.game_index
                was_in_game = self._tracker.in_game
                if self._tracker.feed_line(line):
                    changed = True
                if self._tracker.game_index > index_before:
                    if sim is not None:  # odds from lines before this one belong to earlier games
                        self._game_mark = sim.lines_fed()
                    if self._held is None:
                        self._held = (self._game, pre, self._app_problems)
                    # Like the tracker's, app problems belong to one game; cleared before
                    # closing the previous one so a failure to archive it stays visible.
                    self._app_problems = []
                    self._game = _Game(self._tracker.game_index)
                    self._game.lines.append(line)
                    self._game.count = 1
                    self._settle_held()
                    continue
                self._settle_held()
                game = self._game
                if game is None:
                    continue
                game.count += 1
                if game.archived:
                    self._append_log(game, line)
                    ended_game_touched = True
                else:
                    game.lines.append(line)
                if not game.archived and was_in_game and not self._tracker.in_game:
                    self._archive(game, self._decorated())
            except Exception as exc:
                self._problem(f"处理日志行时出错（{type(exc).__name__}），已跳过")
                changed = True
        if lines:  # a new prediction of the next-next opponent is pushed even if nothing else changed
            next_next = self._tracker.snapshot().get("next_next")
            if next_next != self._last_next_next:
                self._last_next_next = next_next
                changed = True
        game = self._game
        if ended_game_touched and game is not None and game.archived and changed:
            self._rewrite_json(game, self._decorated())
        if sim is not None:  # odds arrive between log lines: push them when they appear or go
            view = (self._odds(self._tracker.snapshot()), sim.status(), sim.resyncs)
            if view[2] != self._last_sim_view[2]:
                self._problem("胜率计算跟不上日志，本局暂停，下一局恢复")
            if view != self._last_sim_view:
                self._last_sim_view = view
                changed = True
        metas = tuple(stats.meta() if stats is not None else None
                      for stats in (self._hero_stats, self._duo_hero_stats, self._timewarp_stats, self._comp_list))
        if metas != self._last_stats_metas:  # new statistics, or they went out of date
            self._last_stats_metas = metas
            changed = True
        if self._ratings is not None:
            if not self._tracker.in_game and self._ratings.adopt():  # never mid-game: the numbers stay put
                changed = True
            ratings_meta = self._ratings.meta()
            if ratings_meta != self._last_ratings_meta:
                self._last_ratings_meta = ratings_meta
                changed = True
        return changed

    # ---- state ----

    def _decorated(self) -> dict:
        return decorate(self._tracker.snapshot(), self.cards)

    def state(self) -> dict:
        with self._lock:
            state = self._decorated()
            state["problems"] = state["problems"] + self._app_problems
            state["log_status"] = self._tailer.status
            state["log_idle_seconds"] = self._idle_seconds()
            state["unplug_note"] = self._unplug_check.note() if state.get("in_game") else ""
            state["odds"] = self._odds(state)
            state["sim_status"] = self._sim.status() if self._sim is not None else "off"
            state["sim_resyncs"] = self._sim.resyncs if self._sim is not None else 0
            duo = state.get("mode") == "duo"
            stats = self._duo_hero_stats if duo else self._hero_stats
            for choice in state.get("hero_choices", []):
                choice["stats"] = stats.lookup(choice.get("base_card_id") or "") if stats is not None else None
            state["hero_stats_meta"] = stats.meta() if stats is not None else None
            warps = None if duo else self._timewarp_stats
            for offer in state.get("timewarp_offers", []):
                offer["stats"] = warps.lookup(offer.get("card_id") or "") if warps is not None else None
            state["timewarp_stats_meta"] = warps.meta() if warps is not None else None
            self._add_ratings(state)
            self._add_comps(state)
            state["card_changes"] = len(self._changed_cards)
            return state

    def _add_comps(self, state: dict) -> None:
        """The patch's compositions as they stand in this lobby (comps.view); the tracker's raw card lists
        they are worked out from are not passed on."""
        shop, held = state.pop("shop_cards", []), state.pop("held_cards", [])
        source, in_game = self._comp_list, bool(state.get("in_game"))
        seen, complete = comps.lobby_tribes(shop, self.cards) if in_game else ([], False)
        state["comps"] = comps.view(source.comps(), self.cards, shop, held, in_game) if source is not None else []
        state["comps_meta"] = source.meta() if source is not None else None
        state["lobby_tribes"] = {"seen": [comps.TRIBE_NAMES[t] for t in seen], "complete": complete}

    def _add_ratings(self, state: dict) -> None:
        """Each named opponent's leaderboard rating (None for the others), what the boards are, and a summary
        of the lobby so far."""
        boards = self._ratings
        mode = herostats.DUO if state.get("mode") == "duo" else herostats.SOLO
        found = []
        for player in state.get("players", []):
            name = player.get("name")
            usable = (boards is not None and name and not player.get("is_local") and not player.get("is_teammate")
                      and name not in self._placeholder_names)
            player["rating"] = boards.lookup(name, mode) if usable else None
            if player["rating"] is not None and player["rating"]["state"] != "unknown":
                found.append(player["rating"])
        state["ratings_meta"] = boards.meta() if boards is not None else None
        ranked = [r for r in found if r["state"] in ("unique", "same_name")]
        certain = [r["ratings"][0] for r in ranked if r["state"] == "unique"]
        bases = {r["basis"] for r in ranked}
        state["lobby_ratings"] = None if not found else {
            "seen": len(found), "ranked": len(ranked),
            "median": int(statistics.median(certain)) if certain else None,
            "basis": bases.pop() if len(bases) == 1 else "mixed" if bases else None}

    def _odds(self, snapshot: dict) -> dict | None:
        """The sidecar's latest odds while the combat they belong to is on screen, else None."""
        if self._sim is None or not snapshot.get("in_game") or snapshot.get("phase") != "combat":
            return None
        # Duos: several lines a fight; only those of the setup windows already played out on screen (the
        # log is ahead of the animation: a later one would give away who comes on, and how it ends).
        duo = snapshot.get("mode") == "duo"
        shown = snapshot.get("duo_windows_shown")
        odds = self._sim.latest(max(1, shown if type(shown) is int else 0)) if duo else self._sim.latest()
        if odds is None or odds.get("turn") != snapshot.get("turn") or self._game_mark is None:
            return None
        line = odds.get("line")
        if type(line) is not int or line < self._game_mark:
            return None
        changed = [{"id": card, "name": self._changed_cards[card]}
                   for card in odds.get("minions") or [] if card in self._changed_cards]
        return {**odds, "changed": changed} if changed else odds

    def _idle_seconds(self) -> int:
        if self._last_lines_at is None:
            return 0
        return max(0, int(self._clock() - self._last_lines_at))

    def close(self) -> None:
        """On shutdown: archive the game in progress (once, de-duplicated like any other). Never raises."""
        with self._lock:
            try:
                if self._held is not None:  # stopped before a CREATE_GAME was told apart: the game before it
                    (held, pre, _), self._held = self._held, None
                    if held is not None:
                        self._close_game(pre, held)
                self._close_game(self._decorated())
            except Exception:
                pass

    def _problem(self, text: str) -> None:
        if text not in self._app_problems and len(self._app_problems) < _MAX_APP_PROBLEMS:
            self._app_problems.append(text)

    # ---- archive ----

    def _settle_held(self) -> None:
        """Once the tracker has told a new game from a reconnect: close the game before, or go on with it (the
        lines read since CREATE_GAME are its own, and so are its problems)."""
        if self._held is None or self._tracker.deciding:
            return
        (held, pre, problems), self._held = self._held, None
        started = self._game
        if held is None:
            return
        if started is None or self._tracker.game_index != held.index or held.archived:
            self._close_game(pre, held)
            return
        held.lines.extend(started.lines)
        held.count += started.count
        self._game = held
        self._app_problems = problems + [p for p in self._app_problems if p not in problems]

    def _close_game(self, final_state: dict | None, game: "_Game | None" = None) -> None:
        """A new game starts: archive the previous one if it was never seen to end."""
        game = game if game is not None else self._game
        if game is None or final_state is None:
            return
        if not game.archived:
            self._archive(game, final_state)
        elif game.json_stale:
            self._rewrite_json(game, final_state)

    def _archive(self, game: _Game, state: dict) -> None:
        game.archived = True  # one attempt only, whatever happens
        digest = hashlib.sha256("\n".join(game.lines[:_DIGEST_LINES]).encode("utf-8", "replace")).hexdigest()
        game.digest = digest
        earlier = self._by_digest.get(digest)
        if earlier is not None:  # the same game seen again (log re-read)
            if game.count > earlier.count:
                game.log_path, game.json_path = earlier.log_path, earlier.json_path
                self._rewrite_archive(game, state)
                self._by_digest[digest] = game
            game.lines = []
            return
        self._by_digest[digest] = game
        try:
            self.archive_dir.mkdir(parents=True, exist_ok=True)
            base = f"{game.stamp}_game{game.index}"
            n = 1
            while True:
                name = base if n == 1 else f"{base}_{n}"
                log_path = self.archive_dir / f"{name}.log"
                json_path = self.archive_dir / f"{name}.json"
                if not log_path.exists() and not json_path.exists():
                    break
                n += 1
            data = "".join(line + "\n" for line in game.lines)
            with open(log_path, "x", encoding="utf-8", newline="") as f:
                f.write(data)
            game.log_path = log_path
            with open(json_path, "x", encoding="utf-8") as f:
                json.dump(_archived_state(game, state), f, ensure_ascii=False, indent=1)
            game.json_path = json_path
            self._record_encounters(game, state)
            self._prune_logs()
        except OSError as exc:
            self._problem(f"对局存档失败（{exc.strerror or type(exc).__name__}），本局未保存")
        finally:
            game.lines = []  # the archive on disk is the only copy from here on

    def _prune_logs(self) -> None:
        """Raw logs are kept only for the newest games (logkeep); a game whose log is gone keeps its
        .json, and is no longer appended to or rewritten."""
        gone = set(logkeep.prune(self.archive_dir))
        if gone:
            for game in self._by_digest.values():
                if game.log_path in gone:
                    game.log_path = None

    def _rewrite_archive(self, game: _Game, state: dict) -> None:
        if game.log_path is None:
            return
        try:
            tmp = game.log_path.with_name(game.log_path.name + ".tmp")
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write("".join(line + "\n" for line in game.lines))
            os.replace(tmp, game.log_path)
        except OSError as exc:
            self._problem(f"对局存档更新失败（{exc.strerror or type(exc).__name__}）")
            return
        self._rewrite_json(game, state)

    def _append_log(self, game: _Game, line: str) -> None:
        if game.log_path is None:
            return
        game.json_stale = True
        try:
            with open(game.log_path, "a", encoding="utf-8", newline="") as f:
                f.write(line + "\n")
        except OSError as exc:
            self._problem(f"对局存档追加失败（{exc.strerror or type(exc).__name__}）")

    def _record_encounters(self, game: _Game, state: dict) -> None:
        """The named opponents of a game just archived (or archived again), into the local record."""
        if self._encounters_path is None or game.digest is None:
            return
        try:
            rated = copy.deepcopy(state)
            self._add_ratings(rated)
            players = [p for p in encounters.entries(rated) if p["name"] not in self._placeholder_names]
            if players:
                encounters.record(self._encounters_path, game.digest, rated.get("mode") or "solo", players)
        except Exception:
            pass  # the record is a by-product: never worth a problem line

    def _rewrite_json(self, game: _Game, state: dict) -> None:
        game.json_stale = False
        self._record_encounters(game, state)
        if game.json_path is None:
            return
        tmp = game.json_path.with_name(game.json_path.name + ".tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_archived_state(game, state), f, ensure_ascii=False, indent=1)
            os.replace(tmp, game.json_path)
        except OSError as exc:
            self._problem(f"对局存档更新失败（{exc.strerror or type(exc).__name__}）")


def _archived_state(game: _Game, state: dict) -> dict:
    """The state saved next to a game's log, plus what identifies its source after a restart."""
    return {**state, "source_digest": game.digest, "source_lines": game.count}


# ---- HTTP ----

class _Handler(BaseHTTPRequestHandler):
    app: App
    art: ArtCache | None = None

    def log_message(self, *args) -> None:  # keep the terminal quiet
        pass

    def _send(self, status: int, ctype: str, body: bytes, cache: str = "no-store") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        try:
            path = self.path.split("?", 1)[0]
            if path == "/":
                self._page(INDEX_HTML)
            elif path == "/overlay":
                self._page(OVERLAY_HTML)
            elif path == "/layout":
                self._send(200, "application/json; charset=utf-8", _dump(layout.load_layout(LAYOUT_PATH)))
            elif path == "/state":
                self._send(200, "application/json; charset=utf-8", _dump(self.app.state()))
            elif path == "/events":
                self._events()
            elif path.startswith("/art/"):
                self._art(path)
            else:
                self._send(404, "text/plain; charset=utf-8", b"not found")
        except (BrokenPipeError, ConnectionError):
            pass

    def _page(self, file: Path) -> None:
        try:
            body = file.read_bytes()
        except OSError:
            self._send(404, "text/plain; charset=utf-8", "找不到界面文件".encode())
            return
        self._send(200, "text/html; charset=utf-8", body)

    def _art(self, path: str) -> None:
        # Downloads (in ArtCache) never run under the App lock: art is served without touching App.
        match = _ART_PATH.fullmatch(path)
        body = self.art.get(match.group(1)) if match and self.art is not None else None
        if body is None:
            self._send(404, "text/plain; charset=utf-8", b"not found")
        else:
            self._send(200, "image/jpeg", body, cache=_ART_CACHE_CONTROL)

    def _method_not_allowed(self) -> None:
        try:
            self._send(404, "text/plain; charset=utf-8", b"not found")
        except (BrokenPipeError, ConnectionError):
            pass

    do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _method_not_allowed

    def _events(self) -> None:
        app = self.app
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        with app.changed:
            seen = app.version
        self.wfile.write(b"data: " + _dump(app.state()) + b"\n\n")
        self.wfile.flush()
        while True:
            with app.changed:
                got = app.changed.wait_for(lambda: app.version != seen, KEEPALIVE_SECONDS)
                seen = app.version
            if got:
                self.wfile.write(b"data: " + _dump(app.state()) + b"\n\n")
            else:
                self.wfile.write(b": keepalive\n\n")
            self.wfile.flush()


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _dump(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def make_server(app: App, port: int = DEFAULT_PORT, art: ArtCache | None = None) -> ThreadingHTTPServer:
    handler = type("Handler", (_Handler,), {"app": app, "art": art})
    return _Server(("127.0.0.1", port), handler)


# ---- entry point ----

_STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP)


def _raise_interrupt(signum, frame) -> None:
    raise KeyboardInterrupt


def install_signal_handlers() -> None:
    """SIGTERM and SIGHUP (terminal window closed) take the same cleanup path as Ctrl-C."""
    for sig in _STOP_SIGNALS:
        signal.signal(sig, _raise_interrupt)


def stop_child(proc: subprocess.Popen | None, timeout: float = 2.0) -> None:
    """Terminate a child process if it is still running; kill it if it does not exit."""
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def _start_sim() -> SimProcess | None:
    """The combat odds sidecar when it has been built (simsidecar/build.sh), else None."""
    if not SIM_BINARY.exists():
        print("未找到胜率模拟程序，胜率不显示（构建方法见 simsidecar/README.md）", flush=True)
        return None
    try:
        carddb.refresh(carddb.EN_PATH, url=carddb.EN_URL)
    except Exception:
        pass  # not fatal: an older copy still works
    if not carddb.EN_PATH.is_file():
        print("缺少英文卡牌数据（cards_enUS.json 下载失败？），胜率不显示", flush=True)
        return None
    sim = SimProcess(SIM_BINARY, carddb.EN_PATH)
    if not sim.start():
        print("胜率模拟程序无法启动，胜率不显示（可重新运行 simsidecar/build.sh）", flush=True)
        return None
    return sim


def keep_stats_fresh(sources: list, stop: threading.Event, interval: float = HERO_STATS_CHECK_SECONDS) -> None:
    """Background thread: refresh each source now, then again every interval until stopped. Never raises."""
    while not stop.is_set():
        for stats in sources:
            try:
                stats.refresh()
            except Exception:
                pass
        if stop.wait(interval):
            return


def _report_update() -> None:
    """Says when the checkout is behind its remote (see updatecheck). Never raises."""
    try:
        text = updatecheck.message(updatecheck.check())
        if text:
            print(text, flush=True)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bgpanel.server")
    parser.add_argument("--logs", type=Path, default=DEFAULT_LOGS, help="炉石 Logs 目录")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-shell", action="store_true", help="不启动悬浮面板外壳")
    parser.add_argument("--side-panel", action="store_true", help="用侧边面板代替头像悬停浮层")
    parser.add_argument("--always-show", action="store_true",
                        help="炉石不在前台时也显示头像悬停浮层（默认离开前台 1.5 秒后隐藏）")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE, help="对局存档目录")
    parser.add_argument("--art-dir", type=Path, default=DEFAULT_ART_DIR, help="卡图缓存目录")
    parser.add_argument("--no-sim", action="store_true", help="不启动战斗胜率模拟程序")
    parser.add_argument("--no-hero-stats", action="store_true", help="不下载英雄和时空扭曲牌的统计数据")
    parser.add_argument("--no-ratings", action="store_true", help="不下载排行榜，不显示对手分数")
    parser.add_argument("--no-update-check", action="store_true", help="启动时不检查插件有没有新版本")
    args = parser.parse_args(argv)

    if not args.no_update_check:  # in the background: a slow remote must not hold the start up
        threading.Thread(target=_report_update, daemon=True).start()
    print("正在更新卡牌数据…", flush=True)
    try:
        carddb.refresh(carddb.DEFAULT_PATH)
    except Exception:
        pass  # a failed download is not fatal; use whatever cache exists
    cards = CardDB.from_file(carddb.DEFAULT_PATH)
    sim = None if args.no_sim else _start_sim()
    hero_stats = None if args.no_hero_stats else HeroStats(herostats.DEFAULT_DIR)
    duo_hero_stats = None if args.no_hero_stats else HeroStats(herostats.DEFAULT_DIR, mode=herostats.DUO)
    timewarp_stats = None if args.no_hero_stats else TimewarpStats(herostats.DEFAULT_DIR, keep=cards.is_timewarp)
    comp_list = None if args.no_hero_stats else CompList(herostats.DEFAULT_DIR)
    boards = None if args.no_ratings else RatingBoards(herostats.DEFAULT_DIR, lambda: ratings.read_region(args.logs))
    card_changes = cardwatch.changed_cards() if sim is not None else []
    if card_changes:
        names = "、".join(c["name"] for c in card_changes[:5]) + ("等" if len(card_changes) > 5 else "")
        print(f"有 {len(card_changes)} 张牌的卡面在核对之后变了（{names}），遇到它们的战斗胜率会标为可能不准；"
              "详情：python3 -m bgpanel.cardwatch", flush=True)
    app = App(args.logs, args.archive, cards, sim=sim, hero_stats=hero_stats, timewarp_stats=timewarp_stats,
              duo_hero_stats=duo_hero_stats, ratings=boards,
              encounters_path=None if args.no_ratings else encounters.DEFAULT_PATH, card_changes=card_changes,
              comp_list=comp_list)
    try:
        server = make_server(app, args.port, ArtCache(args.art_dir, cards))
    except OSError as exc:
        print(f"无法在端口 {args.port} 启动服务：{exc.strerror or exc}", file=sys.stderr)
        if sim is not None:
            sim.close()
        return 1
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"面板地址：{url}", flush=True)
    stop_stats = threading.Event()
    sources = [stats for stats in (hero_stats, duo_hero_stats, timewarp_stats, comp_list) if stats is not None]
    if sources:  # downloads never block the log loop
        threading.Thread(target=keep_stats_fresh, args=(sources, stop_stats), daemon=True).start()
    if boards is not None:  # its own thread: a whole board takes minutes
        threading.Thread(target=keep_stats_fresh, args=([boards], stop_stats), daemon=True).start()

    install_signal_handlers()
    shell = None
    try:
        if not args.no_shell:
            if not SHELL_BINARY.exists():
                print("未找到悬浮面板外壳，请先运行 shell/build.sh（或用浏览器打开上面的地址）", flush=True)
            else:
                try:
                    always = ["--always-show"] if args.always_show else []
                    mode = [url] if args.side_panel else ["--overlay", *always, url + "overlay"]
                    shell = subprocess.Popen([str(SHELL_BINARY)] + mode)
                except OSError as exc:
                    print(f"外壳启动失败：{exc.strerror or exc}", file=sys.stderr)
        while True:
            app.tick()
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        for sig in _STOP_SIGNALS:  # a second signal must not cut the cleanup short
            signal.signal(sig, signal.SIG_IGN)
        stop_stats.set()
        stop_child(shell)
        if sim is not None:
            sim.close()
        app.close()
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
