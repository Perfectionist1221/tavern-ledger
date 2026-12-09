"""A local record of the players met: one entry per game, kept for a limited time.

Nothing here is shown yet; it is collected so that "met before" can be answered later. Everything stays on
this machine. To clear it, delete the file.
"""
import json
import time
from pathlib import Path

from bgpanel.herostats import _atomic_write

DEFAULT_PATH = Path.home() / "Library/Application Support/bgpanel/encounters.json"
KEEP_DAYS = 90
MAX_BYTES = 8 * 1024 * 1024


def entries(state: dict) -> list[dict]:
    """One entry per named opponent of a game's final state (the local player and the teammate have none)."""
    out = []
    for p in state.get("players") or []:
        name = p.get("name")
        if not isinstance(name, str) or not name or p.get("is_local") or p.get("is_teammate"):
            continue
        record = p.get("record") or {}
        rating = p.get("rating") if isinstance(p.get("rating"), dict) else {}
        out.append({"name": name, "hero": p.get("hero") or "", "place": p.get("place") or 0,
                    "won": record.get("won", 0), "lost": record.get("lost", 0), "tied": record.get("tied", 0),
                    "rating": {k: rating[k] for k in ("state", "basis", "season", "ratings") if k in rating}})
    return out


def record(path: Path, key: str, mode: str, players: list[dict], *, keep_days: int = KEEP_DAYS,
           clock=time.time) -> bool:
    """Write (or replace) the entry of the game identified by key, dropping entries older than keep_days.
    False when nothing was written. Never raises."""
    try:
        now = clock()
        games = _load(Path(path))
        earlier = next((g for g in games if g.get("key") == key), None)
        games = [g for g in games if g.get("key") != key and now - g["at"] < keep_days * 86400]
        if players:
            games.append({"key": key, "at": earlier["at"] if earlier else now, "mode": mode, "players": players})
        body = json.dumps({"games": games}, ensure_ascii=False, indent=1).encode("utf-8")
        return _atomic_write(Path(path), body)
    except Exception:
        return False


def _load(path: Path) -> list[dict]:
    try:
        if path.stat().st_size > MAX_BYTES:
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    games = data.get("games") if isinstance(data, dict) else None
    return [g for g in games if isinstance(g, dict) and type(g.get("at")) in (int, float)
            and isinstance(g.get("key"), str)] if isinstance(games, list) else []
