"""Hero statistics (pick rate, average place, top 4, wins) from Firestone's public static files.

FirestoneStats holds what every such statistics file shares: anonymous GETs of one file at a time,
cached on disk with its ETag, stale data kept when the network fails; it never sends anything about
the user. HeroStats reads the hero file; timewarpstats.TimewarpStats reads the card file.
Duos games have their own files: the same path with duo/ after api/bgs/ (one source object per mode,
each with its own cache files).
"""
import gzip
import json
import math
import os
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass
from pathlib import Path

from bgpanel.carddb import make_ssl_context

DEFAULT_DIR = Path.home() / "Library/Application Support/bgpanel"
DEFAULT_BASE_URL = "https://static.zerotoheroes.com/api/bgs/hero-stats"
DUO_BASE_URL = "https://static.zerotoheroes.com/api/bgs/duo/hero-stats"
SOLO, DUO = "solo", "duo"
SOURCE = "Firestone"
LAST_PATCH, PAST_SEVEN = "last-patch", "past-seven"
MAX_BYTES = 16 * 1024 * 1024
_TIMEOUT_SECONDS = 15
_NOT_MODIFIED = object()


class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to the same scheme and host; anything else is a failed request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (new.scheme, new.netloc.lower()) != (old.scheme, old.netloc.lower()):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@dataclass(frozen=True)
class _Dataset:
    mmr: int
    period: str
    updated: str | None
    data_points: int
    rows: dict[str, object]  # by card id, as the subclass parsed them


class FirestoneStats:
    """One Firestone overview file, chosen among (mmr, period) variants by the subclass's _choose."""

    # cache files are {_CACHE_STEM}_mmr-{mmr}_{period}.json and .meta.json; for duos {_CACHE_STEM}_duo_...
    _CACHE_STEM = ""

    def __init__(self, cache_dir: Path, *, base_url: str, mode: str = SOLO, max_age_s: float = 6 * 3600,
                 clock=time.time, opener=None):
        self._dir = Path(cache_dir)
        self._base_url = base_url.rstrip("/")
        self._mode = DUO if mode == DUO else SOLO
        self._max_age = max_age_s
        self._clock = clock
        self._opener = opener or urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=make_ssl_context()), _SameHostRedirect)
        self._lock = threading.Lock()   # guards _current: refresh runs in a background thread
        self._current: tuple[_Dataset, bool] | None = None  # (data, stale)

    # ---- public ----

    def refresh(self) -> bool:
        """Load the cache, fetch when it is too old; True when data is available. Never raises."""
        try:
            if self._get() is None:  # first call: show the cached data while the network is asked
                self._publish(*self._choose(self._cached))
            self._publish(*self._choose(self._obtain))
        except Exception:
            pass
        return self._get() is not None

    def meta(self) -> dict | None:
        """What the data is and how old; None while there is none."""
        current = self._get()
        if current is None:
            return None
        data, stale = current
        return {"source": SOURCE, "mmr": data.mmr, "period": data.period, "updated": data.updated,
                "data_points": data.data_points, "stale": stale, "mode": self._mode}

    def _row(self, card_id) -> object | None:
        current = self._get()
        if current is None or not isinstance(card_id, str):
            return None
        return current[0].rows.get(card_id)

    # ---- for subclasses ----

    def _choose(self, get) -> tuple[_Dataset | None, bool]:
        """(data, stale) of the variant to show; get(mmr, period) gives one variant's (data, stale)."""
        raise NotImplementedError

    def _parse_rows(self, data: dict) -> dict[str, object] | None:
        """Rows by card id from the decoded file, or None when it is not that kind of file."""
        raise NotImplementedError

    # ---- the current data ----

    def _get(self) -> tuple[_Dataset, bool] | None:
        with self._lock:
            return self._current

    def _publish(self, data: _Dataset | None, stale: bool) -> None:
        with self._lock:
            if data is not None:
                self._current = (data, stale)
            elif self._current is not None and stale:  # nothing new: what is shown is now out of date
                self._current = (self._current[0], True)

    # ---- one variant: cache, then network ----

    def _url(self, mmr: int, period: str) -> str:
        return f"{self._base_url}/mmr-{mmr}/{period}/overview-from-hourly.gz.json"

    def _paths(self, mmr: int, period: str) -> tuple[Path, Path]:
        stem = f"{self._CACHE_STEM}{'_duo' if self._mode == DUO else ''}_mmr-{mmr}_{period}"
        return self._dir / f"{stem}.json", self._dir / f"{stem}.meta.json"

    def _parse(self, body: bytes, mmr: int, period: str) -> _Dataset | None:
        try:
            data = json.loads(_decode(body))
        except (ValueError, zlib.error, gzip.BadGzipFile, EOFError):  # bad JSON, UTF-8 or gzip
            return None
        if not isinstance(data, dict) or not _is_count(data.get("dataPoints")):
            return None
        rows = self._parse_rows(data)
        if not rows:
            return None
        updated = data.get("lastUpdateDate")
        return _Dataset(mmr, period, updated if isinstance(updated, str) else None, data["dataPoints"], rows)

    def _read_cache(self, mmr: int, period: str) -> tuple[_Dataset | None, str | None, float]:
        body_path, meta_path = self._paths(mmr, period)
        try:
            data = self._parse(body_path.read_bytes(), mmr, period)
        except OSError:
            return None, None, 0.0
        etag, fetched_at = None, 0.0
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            etag = meta.get("etag") if _valid_etag(meta.get("etag")) else None
            if _is_number(meta.get("fetched_at")):
                fetched_at = float(meta["fetched_at"])
        except (OSError, ValueError, AttributeError):
            pass
        return data, etag, fetched_at

    def _fresh(self, fetched_at: float) -> bool:
        return 0 <= self._clock() - fetched_at < self._max_age

    def _cached(self, mmr: int, period: str) -> tuple[_Dataset | None, bool]:
        data, _, fetched_at = self._read_cache(mmr, period)
        return data, not self._fresh(fetched_at)

    def _obtain(self, mmr: int, period: str) -> tuple[_Dataset | None, bool]:
        """(data, stale): the cache while fresh, else the network; the old cache when that fails."""
        cached, etag, fetched_at = self._read_cache(mmr, period)
        if cached is not None and self._fresh(fetched_at):
            return cached, False
        answer = self._fetch(self._url(mmr, period), etag if cached is not None else None)
        now = self._clock()
        if answer is _NOT_MODIFIED and cached is not None:
            self._write_meta(mmr, period, etag, now)
            return cached, False
        if isinstance(answer, tuple):
            body, new_etag = answer
            data = self._parse(body, mmr, period)
            if data is not None:
                body_path, _ = self._paths(mmr, period)
                if _atomic_write(body_path, body):
                    self._write_meta(mmr, period, new_etag, now)
                return data, False
        return cached, True

    def _write_meta(self, mmr: int, period: str, etag: str | None, fetched_at: float) -> None:
        _, meta_path = self._paths(mmr, period)
        _atomic_write(meta_path, json.dumps({"etag": etag, "fetched_at": fetched_at}).encode())

    def _fetch(self, url: str, etag: str | None):
        """(body, etag), _NOT_MODIFIED, or None on any failure."""
        headers = {"User-Agent": "bgpanel"}
        if etag:
            headers["If-None-Match"] = etag
        try:
            request = urllib.request.Request(url, headers=headers)
            with self._opener.open(request, timeout=_TIMEOUT_SECONDS) as resp:
                body = resp.read(MAX_BYTES + 1)
                new_etag = resp.headers.get("ETag")
        except urllib.error.HTTPError as exc:
            return _NOT_MODIFIED if exc.code == 304 else None
        except Exception:
            return None
        if not isinstance(body, bytes) or len(body) > MAX_BYTES:
            return None
        return body, new_etag if _valid_etag(new_etag) else None


class HeroStats(FirestoneStats):
    _CACHE_STEM = "hero_stats"

    def __init__(self, cache_dir: Path, *, base_url: str | None = None, mode: str = SOLO, mmr: int = 50,
                 min_data_points: int = 30000, **kw):
        """base_url defaults to the file of the mode (solo or duo)."""
        default = DUO_BASE_URL if mode == DUO else DEFAULT_BASE_URL
        super().__init__(cache_dir, base_url=base_url or default, mode=mode, **kw)
        self._mmr = mmr
        self._min_data_points = min_data_points

    def lookup(self, base_card_id: str) -> dict | None:
        row = self._row(base_card_id)
        return dict(row) if row is not None else None

    def _choose(self, get) -> tuple[_Dataset | None, bool]:
        """The last patch, or the past seven days when the last patch has too few games."""
        data, stale = get(self._mmr, LAST_PATCH)
        if data is not None and data.data_points >= self._min_data_points:
            return data, stale
        fallback, fallback_stale = get(self._mmr, PAST_SEVEN)
        return (fallback, fallback_stale) if fallback is not None else (data, stale)

    def _parse_rows(self, data: dict) -> dict[str, dict] | None:
        if not isinstance(data.get("heroStats"), list):
            return None
        heroes: dict[str, dict] = {}
        for raw in data["heroStats"]:
            parsed = _hero(raw)
            if parsed is not None:
                if self._mode == DUO:  # duos places are team places, 1-4: every game is a top four
                    parsed[1]["top4_rate"] = None
                heroes.setdefault(*parsed)
        return heroes


# ---- parsing and validation ----

def _is_number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _is_count(value) -> bool:
    return type(value) is int and value >= 0


def _is_place(value) -> bool:
    return _is_number(value) and 1 <= value <= 8


def _valid_etag(value) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 256 and value.isascii() and value.isprintable()


def _decode(body: bytes) -> bytes:
    if body[:2] != b"\x1f\x8b":
        return body
    out = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(body, MAX_BYTES + 1)
    if len(out) > MAX_BYTES:
        raise ValueError("too large")
    return out


def _placements(dist) -> list[int] | None:
    """Games at ranks 1-8 from placementDistribution, or None when any entry is malformed."""
    if not isinstance(dist, list) or not dist:
        return None
    counts = [0] * 8
    seen = set()
    for entry in dist:
        if not isinstance(entry, dict):
            return None
        rank, games = entry.get("rank"), entry.get("totalMatches")
        if type(rank) is not int or not 1 <= rank <= 8 or rank in seen or not _is_count(games):
            return None
        seen.add(rank)
        counts[rank - 1] = games
    return counts if sum(counts) > 0 else None


def _hero(raw) -> tuple[str, dict] | None:
    """(heroCardId, stats) of one hero, or None when any field is missing, mistyped or out of range."""
    if not isinstance(raw, dict):
        return None
    card = raw.get("heroCardId")
    offered, picked, games = raw.get("totalOffered"), raw.get("totalPicked"), raw.get("dataPoints")
    avg, conservative = raw.get("averagePosition"), raw.get("conservativePositionEstimate")
    if not isinstance(card, str) or not card or not all(_is_count(v) for v in (offered, picked, games)):
        return None
    if not _is_place(avg) or not _is_place(conservative) or picked > offered:
        return None
    counts = _placements(raw.get("placementDistribution"))
    if counts is None:
        return None
    total = sum(counts)
    return card, {"pick_rate": picked / offered if offered else None,
                  "avg_position": float(avg), "conservative": float(conservative),
                  "top4_rate": sum(counts[:4]) / total, "win_rate": counts[0] / total, "games": games}


def _atomic_write(path: Path, data: bytes) -> bool:
    """Write through a temporary file in the same directory, then rename; False on failure."""
    tmp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp_name, path)
        tmp_name = None
        return True
    except OSError:
        return False
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
