#!/usr/bin/env python3
"""Builds simsidecar/coverage/pool.json: the cards of the current Battlegrounds season that the
combat simulator must know.

Sources (all local, in ~/Library/Application Support/bgpanel/ unless given with --data):
  cards_enUS.json                      HearthstoneJSON card table
  card_stats_mmr-50_last-patch.json    Firestone card statistics of the current patch
  hero_stats_mmr-50_last-patch.json    Firestone hero statistics of the current patch
  games/*.log                          saved Power.logs, for ids seen in real games

A card is in the pool when it is
  - a tavern pool minion (isBattlegroundsPoolMinion), or a minion or Battlegrounds spell played in
    the current patch according to the card statistics (this brings in Timewarped cards, tokens,
    buddies and spells that the card table does not flag);
  - the golden version of a pool minion (battlegroundsPremiumDbfId);
  - the hero power or the buddy (and its golden version) of a hero offered in the current patch;
  - a minion, spell or enchantment of the Battlegrounds set that appears in a saved log
    (reason "seen in saved logs": tokens summoned in combat, enchantments on boards);
  - the enchantment a pooled spell attaches (`<spell id>e`, numbered ranks share one: ptc4 -> ptce),
    since enchantments never show up in the play statistics (e.g. the Battlecruiser upgrades).
Only card ids, names, types and card text go into the file; never anything from a log but ids.

Usage: python3 -I simsidecar/coverage/build_pool.py [--data DIR] [--out PATH]
"""
import argparse
import glob
import json
import os
import re

parser = argparse.ArgumentParser()
parser.add_argument("--data", default=os.path.expanduser("~/Library/Application Support/bgpanel"))
parser.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "pool.json"))
args = parser.parse_args()

cards = json.load(open(os.path.join(args.data, "cards_enUS.json")))
by_id = {c["id"]: c for c in cards}
by_dbf = {c.get("dbfId"): c for c in cards if c.get("dbfId") is not None}
card_stats = json.load(open(os.path.join(args.data, "card_stats_mmr-50_last-patch.json")))
hero_stats = json.load(open(os.path.join(args.data, "hero_stats_mmr-50_last-patch.json")))
played = {c["cardId"]: c.get("totalPlayed", 0) for c in card_stats["cardStats"]}

pool = {}


def add(card_id, reason, played_count=None):
    card = by_id.get(card_id)
    if card is None:
        return
    entry = pool.setdefault(card_id, {
        "id": card_id,
        "name": card.get("name"),
        "type": card.get("type"),
        "tier": card.get("techLevel"),
        "races": card.get("races") or ([card["race"]] if card.get("race") else []),
        "mechanics": card.get("mechanics") or [],
        "text": re.sub(r"<[^>]+>", "", card.get("text") or "").replace("\n", " ").strip(),
        "reasons": [],
        "played": played.get(card_id, 0),
    })
    if reason not in entry["reasons"]:
        entry["reasons"].append(reason)


def add_golden(card_id, reason):
    golden = by_dbf.get(by_id.get(card_id, {}).get("battlegroundsPremiumDbfId"))
    if golden:
        add(golden["id"], reason)


for card in cards:
    if card.get("isBattlegroundsPoolMinion"):
        add(card["id"], "tavern pool minion")
        add_golden(card["id"], "golden of a tavern pool minion")
for card_id in played:
    card = by_id.get(card_id)
    if card and card.get("type") in ("MINION", "BATTLEGROUND_SPELL"):
        add(card_id, "played this patch (Firestone card stats)")
        if card.get("type") == "MINION":
            add_golden(card_id, "golden of a card played this patch")
for hero in hero_stats["heroStats"]:
    card = by_id.get(hero["heroCardId"])
    if not card:
        continue
    power = by_dbf.get(card.get("heroPowerDbfId"))
    if power:
        add(power["id"], "hero power of %s (offered this patch)" % hero["heroCardId"])
    buddy = by_dbf.get(card.get("battlegroundsBuddyDbfId"))
    if buddy:
        add(buddy["id"], "buddy of %s (offered this patch)" % hero["heroCardId"])
        add_golden(buddy["id"], "golden buddy of %s" % hero["heroCardId"])

seen = set()
for path in glob.glob(os.path.join(args.data, "games", "*.log")):
    with open(path, errors="replace") as log:
        for line in log:
            if "CardID=" in line or "cardId=" in line:
                seen.update(re.findall(r"(?:CardID|cardId)=([A-Za-z0-9_]+)", line))
for card_id in sorted(seen):
    card = by_id.get(card_id)
    if card and card.get("set") == "BATTLEGROUNDS" and card.get("type") in ("MINION", "BATTLEGROUND_SPELL", "ENCHANTMENT", "HERO_POWER"):
        add(card_id, "seen in saved logs")

for card_id in [e["id"] for e in pool.values() if e["type"] == "BATTLEGROUND_SPELL"]:
    for enchantment_id in (card_id + "e", re.sub(r"\d+$", "", card_id) + "e"):
        enchantment = by_id.get(enchantment_id)
        if enchantment and enchantment.get("type") == "ENCHANTMENT":
            add(enchantment_id, "enchantment of the pooled spell %s" % card_id)

for entry in pool.values():
    entry["seen_in_logs"] = entry["id"] in seen
out = sorted(pool.values(), key=lambda e: (e["type"] or "", e["id"]))
json.dump({"generated_from": {"card_stats": card_stats.get("lastUpdateDate"), "time_period": card_stats.get("timePeriod"),
                              "hero_stats": hero_stats.get("lastUpdateDate"), "saved_logs": len(glob.glob(os.path.join(args.data, "games", "*.log")))},
           "cards": out}, open(args.out, "w"), ensure_ascii=False, indent=1)
counts = {}
for e in out:
    counts[e["type"]] = counts.get(e["type"], 0) + 1
print(args.out, len(out), counts)
