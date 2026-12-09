"""Timewarped card statistics (average place after playing it, impact) from Firestone's card file.

Fetched, cached and kept like the hero statistics (herostats.FirestoneStats). The file has no pick
rate: only how the games in which a card was played ended. Only the whole-game numbers are used: the
file's per-turn numbers compare against too few other games to mean much.
"""
from pathlib import Path
from typing import Callable

from bgpanel.herostats import DUO, LAST_PATCH, SOLO, FirestoneStats, _Dataset, _is_number, _is_place

DEFAULT_BASE_URL = "https://static.zerotoheroes.com/api/bgs/card-stats"
DUO_BASE_URL = "https://static.zerotoheroes.com/api/bgs/duo/card-stats"
# Whether Firestone publishes the duos card file. Checked 2026-12-07: DUO_BASE_URL answers 403 (no such
# file) for mmr-25/50/100 and both periods, so duos games show no timewarp statistics.
DUO_FILES = False
KIND = "timewarp"
MMR_TIERS = (50, 25)       # top 50%; the top 25% when that file cannot be had
MIN_PLAYED = 50            # a card played fewer times counts as having no data


class TimewarpStats(FirestoneStats):
    _CACHE_STEM = "card_stats"

    def __init__(self, cache_dir: Path, *, base_url: str | None = None, mode: str = SOLO,
                 keep: Callable[[str], bool] | None = None, **kw):
        """keep(card_id) picks the cards worth holding (the timewarped ones); None keeps all.
        base_url defaults to the file of the mode (solo or duo)."""
        default = DUO_BASE_URL if mode == DUO else DEFAULT_BASE_URL
        super().__init__(cache_dir, base_url=base_url or default, mode=mode, **kw)
        self._keep = keep

    def lookup(self, card_id: str) -> dict | None:
        """The card's whole-game numbers; None when unknown, played under MIN_PLAYED times, or unreasonable.

        impact is the average place in games where it was played minus that of the other games.
        """
        row = self._row(card_id)
        if row is None:
            return None
        played, avg, other = row
        if played < MIN_PLAYED or not _is_place(avg) or not _is_place(other):
            return None
        return {"avg_position": float(avg), "impact": float(avg) - float(other), "played": played}

    def meta(self) -> dict | None:
        meta = super().meta()
        return None if meta is None else {**meta, "kind": KIND}

    def _choose(self, get) -> tuple[_Dataset | None, bool]:
        for mmr in MMR_TIERS:
            data, stale = get(mmr, LAST_PATCH)
            if data is not None:
                return data, stale
        return None, True

    def _parse_rows(self, data: dict) -> dict[str, tuple] | None:
        """(times played, average place when played, average place of the other games) by card id."""
        if not isinstance(data.get("cardStats"), list):
            return None
        cards: dict[str, tuple] = {}
        for raw in data["cardStats"]:
            if not isinstance(raw, dict):
                continue
            card_id = raw.get("cardId")
            if not isinstance(card_id, str) or not card_id or card_id in cards:
                continue
            if self._keep is not None and not self._keep(card_id):
                continue
            played, avg, other = raw.get("totalPlayed"), raw.get("averagePlacement"), raw.get("averagePlacementOther")
            if type(played) is int and _is_number(avg) and _is_number(other):
                cards[card_id] = (played, avg, other)
        return cards
