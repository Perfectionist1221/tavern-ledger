"""Notices when a card's text or stats changed after its simulation was checked.

The simulator's numbers are checked against the card text (simsidecar/coverage). Balance changes
do not always come with an announcement, so the text, Attack, Health and tier each card had when it
was checked are kept in a snapshot (simsidecar/coverage/card_snapshot.json); the daily card download
is compared with it. A card that differs is "changed": fights with it are marked as possibly wrong
until someone has looked at it and accepted the new text.

    cd bgpanel && python3 -m bgpanel.cardwatch              # list the changed cards
    cd bgpanel && python3 -m bgpanel.cardwatch --accept ID…  # after re-checking them
    cd bgpanel && python3 -m bgpanel.cardwatch --accept-all
    cd bgpanel && python3 -m bgpanel.cardwatch --init        # a new snapshot of the whole pool
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from bgpanel import carddb
from bgpanel.herostats import _atomic_write

_COVERAGE = Path(__file__).resolve().parents[2] / "simsidecar" / "coverage"
SNAPSHOT_PATH = _COVERAGE / "card_snapshot.json"
POOL_PATH = _COVERAGE / "pool.json"
MAX_BYTES = 16 * 1024 * 1024
_TAG = re.compile(r"<[^>]*>|\[x\]")
_SPACE = re.compile(r"\s+")
FIELDS = ("attack", "health", "tier", "text")  # what makes a card "changed"; text is the English one


def normalize(text) -> str:
    """A card text without markup and layout: tags, the [x] marker, line breaks and repeated spaces."""
    if not isinstance(text, str):
        return ""
    plain = _TAG.sub("", text).replace(" ", " ").replace("​", "")
    return _SPACE.sub(" ", plain).strip()


def entry(en: dict | None, zh: dict | None) -> dict:
    """What is kept of one card: the compared fields, and the Chinese name and text for reading."""
    en, zh = en or {}, zh or {}
    number = lambda v: v if type(v) is int else None
    return {"attack": number(en.get("attack")), "health": number(en.get("health")),
            "tier": number(en.get("techLevel")), "text": normalize(en.get("text")),
            "name_zh": zh.get("name") if isinstance(zh.get("name"), str) else "",
            "text_zh": normalize(zh.get("text"))}


def _by_id(path: Path) -> dict[str, dict]:
    try:
        if path.stat().st_size > 64 * 1024 * 1024:
            return {}
        cards = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {c["id"]: c for c in cards if isinstance(c, dict) and isinstance(c.get("id"), str)} \
        if isinstance(cards, list) else {}


def load_snapshot(path: Path = SNAPSHOT_PATH) -> dict[str, dict]:
    """card id -> entry; empty when there is no (readable) snapshot."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    cards = data.get("cards") if isinstance(data, dict) else None
    return {k: v for k, v in cards.items() if isinstance(k, str) and isinstance(v, dict)} \
        if isinstance(cards, dict) else {}


def changes(snapshot: dict[str, dict], en: dict[str, dict], zh: dict[str, dict]) -> list[dict]:
    """The cards of the snapshot that differ now, as {id, name, fields, old, new}, by card id. A card that is
    no longer in the card data is not a change (nothing to simulate), nor is one without English data."""
    out = []
    for card_id in sorted(snapshot):
        if card_id not in en:
            continue
        old, new = snapshot[card_id], entry(en[card_id], zh.get(card_id))
        fields = [f for f in FIELDS if old.get(f) != new[f]]
        if fields:
            out.append({"id": card_id, "name": new["name_zh"] or old.get("name_zh") or card_id,
                        "fields": fields, "old": old, "new": new})
    return out


def changed_cards(snapshot_path: Path = SNAPSHOT_PATH, en_path: Path = carddb.EN_PATH,
                  zh_path: Path = carddb.DEFAULT_PATH) -> list[dict]:
    """changes() from the files on disk. Never raises: no snapshot or no card data gives no changes."""
    try:
        snapshot = load_snapshot(Path(snapshot_path))
        return changes(snapshot, _by_id(Path(en_path)), _by_id(Path(zh_path))) if snapshot else []
    except Exception:
        return []


def write_snapshot(path: Path, cards: dict[str, dict]) -> bool:
    body = json.dumps({"taken": date.today().isoformat(), "cards": dict(sorted(cards.items()))},
                      ensure_ascii=False, indent=0).encode("utf-8")
    return _atomic_write(Path(path), body)


def _pool_ids(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [c["id"] for c in data["cards"]]


def describe(change: dict) -> str:
    """A change as text, old against new."""
    labels = {"attack": "攻击力", "health": "生命值", "tier": "等级"}
    lines = [f"{change['id']}  {change['name']}"]
    for field in change["fields"]:
        if field == "text":
            lines.append(f"  卡面（原）：{change['old'].get('text_zh') or change['old'].get('text')}")
            lines.append(f"  卡面（新）：{change['new']['text_zh'] or change['new']['text']}")
            lines.append(f"  英文（原）：{change['old'].get('text')}")
            lines.append(f"  英文（新）：{change['new']['text']}")
        else:
            lines.append(f"  {labels[field]}：{change['old'].get(field)} → {change['new'][field]}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="列出核对之后卡面有变化的牌")
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT_PATH)
    parser.add_argument("--en", type=Path, default=carddb.EN_PATH)
    parser.add_argument("--zh", type=Path, default=carddb.DEFAULT_PATH)
    parser.add_argument("--pool", type=Path, default=POOL_PATH)
    parser.add_argument("--init", action="store_true", help="按当前卡牌数据为整个卡池重新记一份快照")
    parser.add_argument("--accept", nargs="+", metavar="编号", help="复核过这些牌：把它们的快照更新为当前卡面")
    parser.add_argument("--accept-all", action="store_true", help="复核过所有有变化的牌")
    args = parser.parse_args(argv)
    en, zh = _by_id(args.en), _by_id(args.zh)
    if not en:
        print("读不到英文卡牌数据", file=sys.stderr)
        return 2
    if args.init:
        cards = {i: entry(en[i], zh.get(i)) for i in _pool_ids(args.pool) if i in en}
        if not write_snapshot(args.snapshot, cards):
            print("快照写入失败", file=sys.stderr)
            return 2
        print(f"已记下 {len(cards)} 张牌的卡面")
        return 0
    snapshot = load_snapshot(args.snapshot)
    if not snapshot:
        print("没有快照，先用 --init 记一份", file=sys.stderr)
        return 2
    found = changes(snapshot, en, zh)
    if args.accept or args.accept_all:
        wanted = {c["id"] for c in found} if args.accept_all else set(args.accept)
        unknown = wanted - {c["id"] for c in found}
        for card_id in sorted(unknown):
            print(f"{card_id}：卡面没有变化，跳过")
        for change in found:
            if change["id"] in wanted:
                snapshot[change["id"]] = change["new"]
        if not write_snapshot(args.snapshot, snapshot):
            print("快照写入失败", file=sys.stderr)
            return 2
        print(f"已更新 {len(wanted - unknown)} 张牌的快照")
        return 0
    if not found:
        print(f"快照里的 {len(snapshot)} 张牌卡面都没有变化")
        return 0
    print(f"{len(found)} 张牌的卡面在核对之后变了：\n")
    print("\n\n".join(describe(c) for c in found))
    return 1


if __name__ == "__main__":
    sys.exit(main())
