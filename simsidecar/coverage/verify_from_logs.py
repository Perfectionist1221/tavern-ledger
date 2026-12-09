#!/usr/bin/env python3
"""Outcome-level check of cards against saved fights (round 2 of the coverage work).

Usage: python3 -I coverage/verify_from_logs.py <bgcheck output> <log>...

For every fight bgcheck printed, finds the combat in the log (from the MAIN_START before bgsim's
odds line to the next MAIN_END) and lists the cards whose combat triggers really fired there
(GameState TRIGGER blocks with a Deathrattle, Rally, Start of Combat, Reborn or triggered keyword). A card counts as checked when it fired in at least one fight that
  - carries no flag (no `unsupported`, no `approx`),
  - gave the real result a predicted chance of at least 50 %,
  - and, when damage was dealt, had the real damage inside the predicted 10-90 % range.
Prints "card id<TAB>evidence" lines for cards COVERAGE.md lists as "已实现未核对" or "已实现、按卡面核对"
(checked against the card text only). Card ids and
log file names only, never player names. This is outcome-level evidence: the fight came out as
simulated with the card's effect in it; it is not a value-by-value comparison.
"""
import json
import os
import re
import subprocess
import sys

# AVENGE is left out: its TRIGGER block also fires for every death the counter counts, so a block
# does not mean the effect ran.
KEYWORDS = {"DEATHRATTLE", "BACON_RALLY", "START_OF_COMBAT", "TRIGGER_VISUAL",
            "REBORN", "DIVINE_SHIELD", "VENOMOUS", "KEYWORD_RESILIENT", "1724"}
HERE = os.path.dirname(os.path.abspath(__file__))


def unverified():
    out, section = set(), None
    for line in open(os.path.join(HERE, "COVERAGE.md"), encoding="utf-8"):
        if line.startswith("## "):
            section = line
        elif section and section.startswith(("## 已实现未核对", "## 已实现、按卡面核对")) and line.startswith("| `"):
            out.add(line.split("`")[1])
    return out


def odds_lines(bgsim, cards, log):
    with open(log, "rb") as stdin:
        res = subprocess.run([bgsim, "--cards", cards], stdin=stdin, capture_output=True)
    rounds = {}
    for line in res.stdout.decode().splitlines():
        o = json.loads(line)
        if o.get("type") == "odds":
            rounds[o["turn"]] = o["line"]
    return rounds


def fired(log, at):
    lines = open(log, encoding="utf-8", errors="replace").read().split("\n")
    start = at - 1
    while start > 0 and "tag=STEP value=MAIN_START " not in lines[start]:
        start -= 1
    counts = {}
    for line in lines[start:]:
        if "GameState.DebugPrintPower()" not in line:
            continue
        if "tag=STEP value=MAIN_END" in line:
            break
        m = re.search(r"BLOCK_START BlockType=TRIGGER Entity=\[[^\]]*cardId=(\S+) player=\d+\].*TriggerKeyword=(\w+)", line)
        if m and m.group(2) in KEYWORDS:
            counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    return counts


def main():
    check, logs = sys.argv[1], sys.argv[2:]
    root = os.path.dirname(HERE)
    bgsim = os.path.join(root, "target", "release", "bgsim")
    cards = os.path.expanduser("~/Library/Application Support/bgpanel/cards_enUS.json")
    good = []
    for line in open(check, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) < 8 or not f[0].endswith(".log"):
            continue
        name, rnd, prob, rng, actual, flag = f[0], int(f[1]), float(f[4]), f[5], f[6], f[7]
        if flag != "无" or prob < 0.5:
            continue
        if actual != "0" and rng != "-":
            lo, hi = map(int, rng.split("-"))
            if not lo <= int(actual) <= hi:
                continue
        good.append((name, rnd, prob))
    by_log = {}
    for name, rnd, prob in good:
        by_log.setdefault(name, []).append((rnd, prob))
    evidence = {}
    for log in logs:
        name = os.path.basename(log)
        if name not in by_log:
            continue
        rounds = odds_lines(bgsim, cards, log)
        for rnd, prob in by_log[name]:
            if rnd not in rounds:
                continue
            for card, n in fired(log, rounds[rnd]).items():
                evidence.setdefault(card, []).append(f"{name[:-4]} 第 {rnd} 回合触发 {n} 次（实际结果预测概率 {prob:.2f}）")
    wanted = unverified()
    for card in sorted(evidence):
        if card in wanted:
            items = evidence[card]
            more = f" 等 {len(items)} 场" if len(items) > 2 else ""
            print(f"{card}\t结果级核对（未逐值）：{'；'.join(items[:2])}{more}；无标记、实际伤害在预测区间内")


if __name__ == "__main__":
    main()
