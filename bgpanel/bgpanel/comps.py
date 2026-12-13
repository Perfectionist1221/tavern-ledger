"""The compositions of the current patch (name, power tier, difficulty, cards) from Firestone's strategy file.

Fetched, cached and kept like the hero statistics (herostats.FirestoneStats); the file is one list for every
rating and both modes. Only facts are taken from it: which cards make a composition, their role, the tier and
difficulty its maintainers give it, and the cards they name as the sign to commit. The written advice is theirs
and is not shown.

Which tribes are in a lobby is not in the log. The minions the tavern has offered tell: a pool minion of one
tribe is only offered when that tribe is in. Once as many tribes have been seen as a lobby has, the others are
known to be out.
"""
import difflib
import gzip
import json
import re
import zlib
from pathlib import Path

from bgpanel.carddb import CardDB
from bgpanel.herostats import SOURCE, FirestoneStats, _Dataset, _decode

DEFAULT_URL = "https://static.zerotoheroes.com/hearthstone/data/battlegrounds-strategies/bgs-comps-strategies.gz.json"
TRIBES_PER_LOBBY = 5
MAX_COMPS = 60
MAX_CARDS = 40
ROLES = ("CORE", "CYCLE", "ADDON", "RECOMMENDED", "TIMEWARP")  # in the order shown
POWER_LEVELS = ("S", "A", "B", "C", "D")
DIFFICULTIES = {"Easy": "易", "Medium": "中", "Hard": "难"}
TRIBE_NAMES = {"ABERRATION": "畸变", "BEAST": "野兽", "DEMON": "恶魔", "DRAGON": "龙", "ELEMENTAL": "元素",
               "MECHANICAL": "机械", "MURLOC": "鱼人", "NAGA": "娜迦", "PIRATE": "海盗", "QUILBOAR": "野猪人",
               "UNDEAD": "亡灵"}
# Our names for the compositions (the file's are English). One not listed keeps the file's name.
COMP_NAMES = {
    "demon_self_damage": "恶魔自残",
    "demon_shop_buff": "恶魔酒馆增益",
    "pirate_bounty": "海盗悬赏",
    "aberration_ooze": "畸变软泥",
    "beast_goldrinn's_blessing": "野兽戈德林祝福",
    "beast_goldrinn": "野兽戈德林",
    "dragon_end_of_turn": "龙回合结束",
    "dragon_evoker": "龙唤魔师",
    "elemental_bonus_keyword": "元素额外关键词",
    "elemental_deathrattle": "元素亡语",
    "mech_divine_shield": "机械圣盾",
    "mech_automaton": "机械自动机",
    "murloc_spell": "鱼人法术",
    "quilboar_bonus_keyword": "野猪人额外关键词",
    "undead_attack": "亡灵攻击",
    "undead_overflow": "亡灵溢出",
}
# Parts of a commit sign that name no card.
_SIGN_PHRASES = {
    "tavern spell boost": "酒馆法术增益",
    "shop buff": "酒馆增益",
    "bonus keyword generation": "额外关键词来源",
}
_SIGN_SPLIT = re.compile(r"\s*(\+|/|\bor/and\b|\band/or\b|\bor\b|\band\b)\s*", re.IGNORECASE)
_SIGN_JOINS = {"+": " + ", "/": " 或 ", "or/and": " 或 ", "and/or": " 或 ", "or": " 或 ", "and": " + "}
_SIGN_MATCH = 0.8  # how alike a part and a card's English name must be (the file has typos)


class CompList(FirestoneStats):
    _CACHE_STEM = "comp_strategies"

    def __init__(self, cache_dir: Path, *, url: str = DEFAULT_URL, max_age_s: float = 24 * 3600, **kw):
        super().__init__(cache_dir, base_url=url, max_age_s=max_age_s, **kw)

    def comps(self) -> list[dict]:
        """The compositions as parsed (see _comp), in the file's order; empty while there is no data."""
        current = self._get()
        return [dict(comp) for comp in current[0].rows.values()] if current is not None else []

    def meta(self) -> dict | None:
        current = self._get()
        if current is None:
            return None
        data, stale = current
        return {"source": SOURCE, "patch": data.updated, "comps": data.data_points, "stale": stale}

    def _choose(self, get) -> tuple[_Dataset | None, bool]:
        return get(0, "all")

    def _url(self, mmr: int, period: str) -> str:
        return self._base_url

    def _paths(self, mmr: int, period: str) -> tuple[Path, Path]:
        return self._dir / f"{self._CACHE_STEM}.json", self._dir / f"{self._CACHE_STEM}.meta.json"

    def _parse(self, body: bytes, mmr: int, period: str) -> _Dataset | None:
        try:
            data = json.loads(_decode(body))
        except (ValueError, zlib.error, gzip.BadGzipFile, EOFError):
            return None
        if not isinstance(data, list):
            return None
        rows: dict[str, object] = {}
        for raw in data:
            comp = _comp(raw)
            if comp is not None and comp["id"] not in rows and len(rows) < MAX_COMPS:
                rows[comp["id"]] = comp
        if not rows:
            return None
        patches = [comp["patch"] for comp in rows.values() if comp["patch"]]
        return _Dataset(mmr, period, max(patches, key=_patch_key) if patches else None, len(rows), rows)


def _text(value, limit: int = 120) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def _patch_key(patch: str) -> tuple:
    return tuple(int(part) if part.isdigit() else 0 for part in patch.split("."))


def _comp(raw) -> dict | None:
    """One composition, or None for a row that is not one (the file carries empty template rows)."""
    if not isinstance(raw, dict):
        return None
    comp_id = _text(raw.get("compId"), 64)
    cards, seen = [], set()
    for card in raw.get("cards") if isinstance(raw.get("cards"), list) else []:
        if not isinstance(card, dict):
            continue
        card_id, role = _text(card.get("cardId"), 64), card.get("status")
        if card_id and card_id not in seen and role in ROLES and len(cards) < MAX_CARDS:
            seen.add(card_id)
            cards.append({"card_id": card_id, "role": role, "name_en": _text(card.get("name"))})
    if not comp_id or not cards:
        return None
    signs = [_text(tip.get("whenToCommit"), 200) for tip in raw.get("tips") if isinstance(tip, dict)] \
        if isinstance(raw.get("tips"), list) else []
    power, difficulty = raw.get("powerLevel"), raw.get("difficulty")
    return {"id": comp_id, "name_en": _text(raw.get("name")) or comp_id, "patch": _text(raw.get("patchNumber"), 16),
            "power": power if power in POWER_LEVELS else None,
            "difficulty": difficulty if difficulty in DIFFICULTIES else None,
            "cards": cards, "sign_en": next((sign for sign in signs if sign), "")}


# ---- what the panel shows ----

def lobby_tribes(shop_cards, cards: CardDB) -> tuple[list[str], bool]:
    """(tribes seen among the tavern's offers, whether those are all the lobby has)."""
    seen = set()
    for card_id in shop_cards:
        races = cards.races(card_id)
        if cards.is_pool_minion(card_id) and len(races) == 1 and races[0] in TRIBE_NAMES:
            seen.add(races[0])
    return sorted(seen), len(seen) >= TRIBES_PER_LOBBY


def view(comps: list[dict], cards: CardDB, shop_cards=(), held_cards=(), in_game: bool = False) -> list[dict]:
    """The compositions for the panel: names, each card's name, tier and whether the player holds it, and how
    each stands in this lobby. Playable ones first, then by power tier; the file's order within a tier."""
    seen, complete = lobby_tribes(shop_cards, cards) if in_game else ([], False)
    held = {cards.normal_id(card_id) for card_id in held_cards} if in_game else set()
    out = []
    for comp in comps:
        core, every = _tribe_counts(comp, cards, ("CORE",)), _tribe_counts(comp, cards, ROLES)
        main = max(every, key=lambda tribe: (every[tribe], tribe)) if every else None
        tribes = [main] + sorted(t for t in core if t != main) if main else []
        missing = [t for t in tribes if t not in seen]
        if not in_game or not missing:
            lobby = "in"
        elif not complete:
            lobby = "unseen"
        else:
            lobby = "out" if main in missing else "partial"
        shown = [{"card_id": c["card_id"], "role": c["role"], "name": cards.name(c["card_id"]),
                  "tier": cards.tier(c["card_id"]), "spell": cards.card_type(c["card_id"]) != "MINION",
                  "held": c["card_id"] in held} for c in comp["cards"]]
        out.append({
            "id": comp["id"], "name": COMP_NAMES.get(comp["id"], comp["name_en"]),
            "power": comp["power"], "difficulty": DIFFICULTIES.get(comp["difficulty"]),
            "tribes": [TRIBE_NAMES[t] for t in tribes],
            "lobby": lobby, "missing": [TRIBE_NAMES[t] for t in missing] if in_game else [],
            "cards": shown, "held": sum(1 for c in shown if c["held"]),
            "core_held": sum(1 for c in shown if c["held"] and c["role"] == "CORE"),
            "core": sum(1 for c in shown if c["role"] == "CORE"),
            "sign": _sign(comp, cards),
        })
    order = {"in": 0, "unseen": 0, "partial": 1, "out": 2}
    out.sort(key=lambda c: (order[c["lobby"]],
                            POWER_LEVELS.index(c["power"]) if c["power"] in POWER_LEVELS else len(POWER_LEVELS)))
    return out


def _tribe_counts(comp: dict, cards: CardDB, roles) -> dict[str, int]:
    """How many of the composition's pool minions in these roles belong to each single tribe."""
    counts: dict[str, int] = {}
    for card in comp["cards"]:
        races = cards.races(card["card_id"])
        if card["role"] in roles and len(races) == 1 and races[0] in TRIBE_NAMES \
                and cards.is_pool_minion(card["card_id"]):
            counts[races[0]] = counts.get(races[0], 0) + 1
    return counts


def _sign(comp: dict, cards: CardDB) -> str:
    """The commit sign with the cards it names in our language: each part is matched to one of the
    composition's cards by its English name; a part that matches none stays as written."""
    text = comp.get("sign_en") or ""
    if not text:
        return ""
    names = {c["name_en"].lower(): c["card_id"] for c in comp["cards"] if c["name_en"]}
    out = []
    for i, part in enumerate(_SIGN_SPLIT.split(text)):
        if i % 2:  # a separator
            out.append(_SIGN_JOINS.get(part.lower(), f" {part} "))
            continue
        key = part.strip().lower()
        if key in _SIGN_PHRASES:
            out.append(_SIGN_PHRASES[key])
            continue
        match = difflib.get_close_matches(key, names, n=1, cutoff=_SIGN_MATCH)
        out.append(cards.name(names[match[0]]) if match else part.strip())
    return "".join(out).strip()
