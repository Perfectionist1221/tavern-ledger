"""Ratings of the opponents met, from Blizzard's public Battlegrounds leaderboards.

Whole boards are downloaded and names are matched on this machine: a request says only the region, the
mode, the season and a page number, never a name. Two boards per mode are kept: the current season's
(downloaded again when older than max_age_s) and the last season's final one (downloaded once; early in a
season it is the only one with many players on it). The boards hold names without the #number, so a name
can belong to several players: a match is a hint, never a certainty.
"""
import json
import re
import threading
import time
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from bgpanel.carddb import make_ssl_context
from bgpanel.herostats import DUO, SOLO, _SameHostRedirect, _atomic_write, _decode

BASE_URL = "https://hearthstone.blizzard.com/en-us/api/community/leaderboardsData"
BOARD_IDS = {SOLO: "battlegrounds", DUO: "battlegroundsduo"}
REGIONS = ("US", "EU", "AP")
CURRENT, LAST = "current", "last"
SOURCE = "Blizzard"
SHORT_NAME = 4               # names this short collide more often: shown as less certain
MAX_PAGES = 2000
MAX_PAGE_BYTES = 4 * 1024 * 1024
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_SAME_NAME = 8            # ratings listed for one name
_TIMEOUT_SECONDS = 15
_TRIES = 3
_REGION_ALIASES = {"KR": "AP", "TW": "AP"}
_REGION_LINE = re.compile(r"\bRegion: ([A-Z]{2})\b")
_REGION_BYTES = 256 * 1024
_FILE = re.compile(r"ratings_([A-Z]{2})_(solo|duo)_s(\d{1,4})\.json")


def read_region(logs_root: Path) -> str | None:
    """The region the game last logged in to (Hearthstone.log says "Region: US" at start), or None."""
    try:
        dirs = sorted((d for d in Path(logs_root).iterdir() if (d / "Hearthstone.log").is_file()),
                      key=lambda d: d.stat().st_mtime, reverse=True)
    except OSError:
        return None
    for directory in dirs[:5]:
        try:
            with open(directory / "Hearthstone.log", "rb") as f:
                text = f.read(_REGION_BYTES).decode("utf-8", "replace")
        except OSError:
            continue
        found = _REGION_LINE.findall(text)
        if found:
            # the Asia servers may be logged under the Battle.net region codes (KR, TW); the leaderboards call them AP
            region = _REGION_ALIASES.get(found[-1], found[-1])
            return region if region in REGIONS else None
    return None


@dataclass(frozen=True)
class Board:
    region: str
    mode: str
    season: int
    fetched_at: float
    final: bool                         # a past season's board: it no longer changes
    rows: tuple[tuple[str, int], ...]   # (name, rating) in rank order
    names: dict[str, tuple[int, ...]]   # name -> ratings, highest first

    @property
    def floor(self) -> int | None:
        return self.rows[-1][1] if self.rows else None


def _board(region: str, mode: str, season: int, fetched_at: float, final: bool, rows) -> Board:
    names: dict[str, list[int]] = {}
    for name, rating in rows:
        names.setdefault(name, []).append(rating)
    return Board(region, mode, season, fetched_at, final, tuple(rows),
                 {name: tuple(sorted(ratings, reverse=True)) for name, ratings in names.items()})


@dataclass(frozen=True)
class _Page:
    season: int
    pages: int
    rows: list[tuple[str, int]]


class RatingBoards:
    def __init__(self, cache_dir: Path, region: Callable[[], str | None], *, base_url: str = BASE_URL,
                 max_age_s: float = 20 * 3600, interval_s: float = 0.5, clock=time.time, sleep=time.sleep,
                 opener=None):
        self._dir = Path(cache_dir)
        self._region = region
        self._base_url = base_url
        self._max_age = max_age_s
        self._interval = interval_s
        self._clock = clock
        self._sleep = sleep
        self._opener = opener or urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=make_ssl_context()), _SameHostRedirect)
        self._lock = threading.Lock()   # guards the fields below: refresh runs in a background thread
        self._loaded_region: str | None = None
        self._boards: dict[tuple[str, str], Board] = {}    # (mode, CURRENT or LAST) -> the board in use
        self._pending: dict[tuple[str, str], Board] = {}   # newer boards waiting for adopt()
        self._stale = False
        self._loading = False

    # ---- public ----

    def refresh(self) -> bool:
        """Load the cache, download what is missing or too old; True when any board is in use. Never raises."""
        try:
            region = self._region()
            if region in REGIONS:
                self._refresh(region)
        except Exception:
            pass
        finally:
            with self._lock:
                self._loading = False
        with self._lock:
            return bool(self._boards)

    def adopt(self) -> bool:
        """Start using the boards downloaded since (kept aside so that the numbers on screen do not change
        in the middle of a game); True when something changed."""
        with self._lock:
            if not self._pending:
                return False
            self._boards.update(self._pending)
            self._pending = {}
            return True

    def lookup(self, name: str, mode: str) -> dict | None:
        """What the boards say about a name; None when it is not a usable name.

        state: "unique" (one player of that name), "same_name" (several), "unranked" (on neither board),
        "unknown" (the boards are not here yet). With a match: basis (CURRENT or LAST), season, ratings
        (highest first), short (a short name: less certain). In duos, solo_last gives the ratings of the
        name on last season's solo board, as a hint only."""
        if not isinstance(name, str) or not name:
            return None
        mode = DUO if mode == DUO else SOLO
        with self._lock:
            current, last = self._boards.get((mode, CURRENT)), self._boards.get((mode, LAST))
            solo_last = self._boards.get((SOLO, LAST)) if mode == DUO else None
        out: dict = {"state": "unknown", "short": len(name) <= SHORT_NAME}
        for basis, board in ((CURRENT, current), (LAST, last)):
            ratings = board.names.get(name) if board is not None else None
            if ratings:
                out.update(state="unique" if len(ratings) == 1 else "same_name", basis=basis,
                           season=board.season, ratings=list(ratings[:MAX_SAME_NAME]), count=len(ratings))
                break
        else:
            if last is not None:  # without last season's board "not on the board" would say very little
                out.update(state="unranked", season=last.season, floor=last.floor)
        if solo_last is not None and solo_last.names.get(name):
            out["solo_last"] = list(solo_last.names[name][:MAX_SAME_NAME])
        return out

    def meta(self) -> dict | None:
        """Which boards are in use and how old; None while there is none and none is on its way."""
        with self._lock:
            boards = [{"mode": mode, "basis": basis, "season": b.season, "players": len(b.rows),
                       "fetched_at": b.fetched_at, "floor": b.floor}
                      for (mode, basis), b in sorted(self._boards.items())]
            if not boards and not self._loading:
                return None
            return {"source": SOURCE, "region": self._loaded_region, "boards": boards,
                    "stale": self._stale, "loading": self._loading}

    # ---- refresh ----

    def _refresh(self, region: str) -> None:
        with self._lock:
            self._loading = True
            if region != self._loaded_region:
                self._loaded_region, self._boards, self._pending = region, {}, {}
                first_load = True
            else:
                first_load = False
        if first_load:
            for key, board in self._cached(region).items():
                self._publish(key, board)
        failed = False
        for mode in (SOLO, DUO):
            if not self._refresh_mode(region, mode):
                failed = True
        with self._lock:
            self._stale = failed

    def _latest(self, key: tuple[str, str]) -> Board | None:
        with self._lock:
            return self._pending.get(key) or self._boards.get(key)

    def _publish(self, key: tuple[str, str], board: Board) -> None:
        with self._lock:
            if key in self._boards:
                self._pending[key] = board
            else:
                self._boards[key] = board

    def _refresh_mode(self, region: str, mode: str) -> bool:
        """Bring one mode's two boards up to date; False when something could not be downloaded."""
        current, last = self._latest((mode, CURRENT)), self._latest((mode, LAST))
        now = self._clock()
        if (current is not None and 0 <= now - current.fetched_at < self._max_age
                and (current.season <= 1 or (last is not None and last.season == current.season - 1))):
            return True
        first = self._page(region, mode, None, 1)
        if first is None:
            return False
        ok = True
        if current is None or current.season != first.season or not 0 <= now - current.fetched_at < self._max_age:
            board = self._download(region, mode, None, first)
            if board is None:
                ok = False
            else:
                self._save(board)
                self._publish((mode, CURRENT), board)
        if first.season > 1 and (last is None or last.season != first.season - 1):
            board = self._download(region, mode, first.season - 1, None)
            if board is None:
                ok = False
            else:
                self._save(board)
                self._publish((mode, LAST), board)
        self._prune(region, mode, first.season)
        return ok

    def _download(self, region: str, mode: str, season: int | None, first: _Page | None) -> Board | None:
        """A whole board, page by page, pausing between pages; None when any page fails."""
        if first is None:
            first = self._page(region, mode, season, 1)
            if first is None:
                return None
        rows = list(first.rows)
        for number in range(2, min(first.pages, MAX_PAGES) + 1):
            self._sleep(self._interval)
            page = self._page(region, mode, season, number)
            if page is None or page.season != first.season:  # the season turned over while downloading
                return None
            if not page.rows:  # the board shrank meanwhile
                break
            rows.extend(page.rows)
        return _board(region, mode, first.season, self._clock(), season is not None, rows)

    def _page(self, region: str, mode: str, season: int | None, number: int) -> _Page | None:
        query = {"region": region, "leaderboardId": BOARD_IDS[mode], "page": number}
        if season is not None:
            query["seasonId"] = season
        url = self._base_url + "?" + urllib.parse.urlencode(query)
        for attempt in range(_TRIES):
            if attempt:
                self._sleep(self._interval * 2 ** attempt)
            page = _parse_page(self._fetch(url))
            if page is not None and (season is None or page.season == season):
                return page
        return None

    def _fetch(self, url: str) -> bytes | None:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "bgpanel", "Accept-Encoding": "gzip"})
            with self._opener.open(request, timeout=_TIMEOUT_SECONDS) as resp:
                body = resp.read(MAX_PAGE_BYTES + 1)
        except Exception:
            return None
        return body if isinstance(body, bytes) and len(body) <= MAX_PAGE_BYTES else None

    # ---- cache files ----

    def _path(self, region: str, mode: str, season: int) -> Path:
        return self._dir / f"ratings_{region}_{mode}_s{season}.json"

    def _save(self, board: Board) -> None:
        body = json.dumps({"region": board.region, "mode": board.mode, "season": board.season,
                           "fetched_at": board.fetched_at, "final": board.final,
                           "rows": [list(row) for row in board.rows]}, ensure_ascii=False).encode("utf-8")
        _atomic_write(self._path(board.region, board.mode, board.season), body)

    def _cached(self, region: str) -> dict[tuple[str, str], Board]:
        """The boards on disk for a region: per mode, the newest final one, and the newest other one if it is
        of a later season."""
        found: dict[tuple[str, bool], Board] = {}
        try:
            paths = list(self._dir.glob(f"ratings_{region}_*.json"))
        except OSError:
            paths = []
        for path in paths:
            board = _read_board(path)
            if board is None or board.region != region:
                continue
            key = (board.mode, board.final)
            if key not in found or board.season > found[key].season:
                found[key] = board
        out: dict[tuple[str, str], Board] = {}
        for mode in (SOLO, DUO):
            last, current = found.get((mode, True)), found.get((mode, False))
            if last is not None:
                out[(mode, LAST)] = last
            if current is not None and (last is None or current.season > last.season):
                out[(mode, CURRENT)] = current
        return out

    def _prune(self, region: str, mode: str, season: int) -> None:
        """Drop the files of seasons before the last one."""
        try:
            for path in self._dir.glob(f"ratings_{region}_{mode}_s*.json"):
                m = _FILE.fullmatch(path.name)
                if m and int(m.group(3)) < season - 1:
                    path.unlink()
        except OSError:
            pass


# ---- parsing and validation ----

def _row(raw) -> tuple[str, int] | None:
    if not isinstance(raw, dict):
        return None
    name, rating = raw.get("accountid"), raw.get("rating")
    if not isinstance(name, str) or not 0 < len(name) <= 64 or type(rating) is not int or not 0 <= rating <= 200000:
        return None
    return name, rating


def _parse_page(body: bytes | None) -> _Page | None:
    if body is None:
        return None
    try:
        data = json.loads(_decode(body))
    except (ValueError, zlib.error, EOFError):
        return None
    board = data.get("leaderboard") if isinstance(data, dict) else None
    season = data.get("seasonId") if isinstance(data, dict) else None
    if not isinstance(board, dict) or type(season) is not int or not 1 <= season <= 9999:
        return None
    rows, paging = board.get("rows"), board.get("pagination")
    pages = paging.get("totalPages") if isinstance(paging, dict) else None
    if not isinstance(rows, list) or type(pages) is not int or pages < 0:
        return None
    parsed = [row for row in map(_row, rows) if row is not None]
    return _Page(season, pages, parsed)


def _read_board(path: Path) -> Board | None:
    m = _FILE.fullmatch(path.name)
    if m is None:
        return None
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        return None
    region, mode, season = m.group(1), m.group(2), int(m.group(3))
    fetched_at, final = data.get("fetched_at"), data.get("final")
    if (data.get("region"), data.get("mode"), data.get("season")) != (region, mode, season):
        return None
    if type(fetched_at) not in (int, float) or type(final) is not bool:
        return None
    rows = []
    for raw in data["rows"]:
        if (not isinstance(raw, list) or len(raw) != 2 or not isinstance(raw[0], str) or not raw[0]
                or type(raw[1]) is not int):
            return None
        rows.append((raw[0], raw[1]))
    return _board(region, mode, season, float(fetched_at), final, rows)
