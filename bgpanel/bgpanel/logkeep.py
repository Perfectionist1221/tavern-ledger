"""Keep the raw log copies of only the most recent archived games; the small .json of every game stays.

A game's raw log is tens of megabytes; its .json (the final state: places, boards, tavern tiers) is
small and is what the records of past games are read from. Solo and duos games are counted
separately. Newest first is by file name: names start with the time the game was archived.
"""
from __future__ import annotations

import json
from pathlib import Path

KEEP_PER_MODE = 20
_HEAD_LINES = 2000          # the game type line is within the first few hundred lines of a game
_DUO_MARK = "GameType=GT_BATTLEGROUNDS_DUO"


def _mode(json_path: Path, log_path: Path) -> str:
    """"duo" or "solo". Archives of older versions do not say: then the log's game type line does."""
    try:
        mode = json.loads(json_path.read_text(encoding="utf-8")).get("mode")
        if mode in ("duo", "solo"):
            return mode
    except Exception:
        pass
    try:
        with open(log_path, encoding="utf-8", errors="replace") as f:
            for _, line in zip(range(_HEAD_LINES), f):
                if "GameType=" in line:
                    return "duo" if _DUO_MARK in line else "solo"
    except OSError:
        pass
    return "solo"


def prune(archive_dir: Path, keep: int = KEEP_PER_MODE) -> list[Path]:
    """Delete the raw logs of all but the `keep` newest solo and the `keep` newest duos games that
    still have one. Returns the deleted paths. Only <name>.log files that have a <name>.json beside
    them are ever touched. Never raises."""
    deleted: list[Path] = []
    try:
        pairs = sorted(((p, p.with_suffix(".log")) for p in Path(archive_dir).glob("*.json")),
                       key=lambda pair: pair[0].name, reverse=True)
    except Exception:
        return deleted
    kept = {"solo": 0, "duo": 0}
    for json_path, log_path in pairs:
        try:
            if not log_path.is_file() or log_path.is_symlink():
                continue
            mode = _mode(json_path, log_path)
            if kept[mode] < max(0, keep):
                kept[mode] += 1
                continue
            log_path.unlink()
            deleted.append(log_path)
        except OSError:
            continue
    return deleted
