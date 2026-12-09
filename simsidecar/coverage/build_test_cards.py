#!/usr/bin/env python3
"""Writes simsidecar/tests/fixtures/pool_cards.json: the card-table rows (no card text) of every
card in coverage/pool.json, so that tests/cards_round4.rs can build fights by card id through
cinder's log layer without the machine's own cards_enUS.json.

Usage: python3 -I simsidecar/coverage/build_test_cards.py [--data DIR]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
parser = argparse.ArgumentParser()
parser.add_argument("--data", default=os.path.expanduser("~/Library/Application Support/bgpanel"))
args = parser.parse_args()
KEEP = ("id", "dbfId", "name", "type", "set", "techLevel", "attack", "health", "races", "mechanics",
        "isBattlegroundsPoolMinion", "isBattlegroundsBuddy", "battlegroundsNormalDbfId", "battlegroundsPremiumDbfId")
pool = {c["id"] for c in json.load(open(os.path.join(HERE, "pool.json")))["cards"]}
rows = [{k: c[k] for k in KEEP if k in c}
        for c in json.load(open(os.path.join(args.data, "cards_enUS.json"))) if c["id"] in pool]
rows.sort(key=lambda c: c["id"])
out = os.path.join(HERE, "..", "tests", "fixtures", "pool_cards.json")
with open(out, "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n")
print(os.path.normpath(out), len(rows))
