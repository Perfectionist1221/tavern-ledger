"""Card database: Chinese names, tavern tiers and tribes from HearthstoneJSON."""
import http.client
import json
import os
import ssl
import tempfile
import time
import urllib.request
from pathlib import Path

DEFAULT_PATH = Path.home() / "Library/Application Support/bgpanel/cards_zhCN.json"
DEFAULT_URL = "https://api.hearthstonejson.com/v1/latest/zhCN/cards.json"
# English card table for the combat simulator sidecar (some of its rules key on English names)
EN_PATH = Path.home() / "Library/Application Support/bgpanel/cards_enUS.json"
EN_URL = "https://api.hearthstonejson.com/v1/latest/enUS/cards.json"
_TIMEOUT_SECONDS = 20
SYSTEM_CAFILE = "/etc/ssl/cert.pem"  # shipped by macOS


def make_ssl_context(cafile: str = SYSTEM_CAFILE) -> ssl.SSLContext:
    """Verifying context: the system CA file when present, else Python's defaults."""
    if os.path.exists(cafile):
        return ssl.create_default_context(cafile=cafile)
    return ssl.create_default_context()


class CardDB:
    def __init__(self, cards: list | None = None):
        self._cards: dict[str, dict] = {}
        self._by_dbf: dict[int, dict] = {}
        for c in cards or []:
            if isinstance(c, dict) and isinstance(c.get("id"), str):
                self._cards[c["id"]] = c
                if _is_int(c.get("dbfId")):
                    self._by_dbf[c["dbfId"]] = c

    @classmethod
    def from_file(cls, path: Path) -> "CardDB":
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        return cls(data) if isinstance(data, list) else cls()

    def has(self, card_id: str) -> bool:
        return card_id in self._cards

    def name(self, card_id: str) -> str:
        name = self._cards.get(card_id, {}).get("name")
        return name if isinstance(name, str) and name else card_id

    def tier(self, card_id: str) -> int | None:
        tier = self._cards.get(card_id, {}).get("techLevel")
        return tier if isinstance(tier, int) else None

    def races(self, card_id: str) -> list[str]:
        card = self._cards.get(card_id, {})
        if isinstance(card.get("races"), list):
            return list(card["races"])
        if isinstance(card.get("race"), str):
            return [card["race"]]
        return []

    def is_pool_minion(self, card_id: str) -> bool:
        """Whether the tavern offers it from the shared pool (not a buddy, a token or a timewarped card)."""
        return bool(self._cards.get(card_id, {}).get("isBattlegroundsPoolMinion"))

    def card_type(self, card_id: str) -> str | None:
        kind = self._cards.get(card_id, {}).get("type")
        return kind if isinstance(kind, str) else None

    def normal_id(self, card_id: str) -> str:
        """The plain card of a golden one; the id itself for any other."""
        normal = self._by_dbf.get(self._cards.get(card_id, {}).get("battlegroundsNormalDbfId"))
        return normal["id"] if normal is not None else card_id

    def is_timewarp(self, card_id: str) -> bool:
        return bool(self._cards.get(card_id, {}).get("battlegroundsTimewarpCard"))

    def base_stats(self, card_id: str, golden: bool) -> tuple[int, int] | None:
        """Printed attack and health of the card, of its golden version when golden; None when unknown.

        A golden minion may carry the normal card's id: then the stats of the golden card it links to
        (battlegroundsPremiumDbfId), or twice the normal stats when that card is not in the database.
        """
        card = self._cards.get(card_id)
        stats = _stats(card)
        if stats is None:
            return None
        is_golden_card = _is_int(card.get("battlegroundsNormalDbfId")) or card_id.endswith("_G")
        if not golden or is_golden_card:
            return stats
        link = card.get("battlegroundsPremiumDbfId")
        linked = _stats(self._by_dbf.get(link)) if _is_int(link) else None
        return linked if linked is not None else (stats[0] * 2, stats[1] * 2)


def _is_int(value) -> bool:
    return type(value) is int


def _stats(card: dict | None) -> tuple[int, int] | None:
    if not card or not _is_int(card.get("attack")) or not _is_int(card.get("health")):
        return None
    return card["attack"], card["health"]


def refresh(path: Path, max_age_hours: int = 24, url: str = DEFAULT_URL) -> bool:
    """Download the card list if the cache is missing or stale; True on success."""
    path = Path(path)
    try:
        if time.time() - path.stat().st_mtime < max_age_hours * 3600:
            return False
    except OSError:
        pass  # no cache yet
    tmp_name = None
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "bgpanel"})  # default Python UA gets 403
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS, context=make_ssl_context()) as resp:
            body = resp.read()
        if not isinstance(json.loads(body), list):
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(body)
        os.replace(tmp_name, path)
        tmp_name = None
        return True
    except (OSError, ValueError, http.client.HTTPException):  # URLError/timeouts are OSError; bad JSON is ValueError
        return False
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
