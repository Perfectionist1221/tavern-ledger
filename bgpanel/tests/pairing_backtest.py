"""Back-test of the next-next opponent prediction on the archived solo games.

Each archived game is replayed through BGTracker. In every turn the prediction is taken at the first
moment the snapshot shows one (the turn's own opponent has just been announced), and the latest one
before the turn leaves the screen; both are checked against the opponent the local player actually
got in the next turn. Run: .venv/bin/python -m tests.pairing_backtest
The logs hold real player names: nothing from them is printed but file stamps, ids and counts.
"""
import sys
from pathlib import Path

from bgpanel.bgstate import BGTracker
from bgpanel.pairing import damage_cap

ARCHIVE = Path.home() / "Library" / "Application Support" / "bgpanel" / "games"


def replay(path: Path) -> dict | None:
    """{"first": {turn: prediction}, "last": {...}, "actual": {turn: (id, ghost)}, "left": {turn: {ids}},
    "over_cap": [...]}, or None for duos.
    "left": players who left the game (conceded or dropped) while a turn was on screen, after its first
    prediction was shown: the panel shows that at once, but the first prediction could not know.
    "over_cap": combats in which a player lost more than the damage cap of that turn."""
    t = BGTracker()
    first: dict[int, dict] = {}
    last: dict[int, dict] = {}
    alive_at_first: dict[int, set] = {}
    left: dict[int, set] = {}
    # Health plus armour of the living when each combat starts and when the log leaves it (GameState,
    # ahead of the screen: the start of the next recruit phase is not mixed in).
    before: dict[int, dict] = {}
    after: dict[int, dict] = {}

    def health():
        out = {}
        for pid, p in t._players.items():
            v = t._live_values(p)
            if not v["dead"]:
                out[pid] = v["health"] + v["armor"]
        return out

    freeze, settle = t._gate.freeze, t._gate.settle
    def on_freeze(raw, *args):
        before[raw // 2] = health()
        return freeze(raw, *args)
    def on_settle():
        if t._gate.frozen and t._gate.combat_turn // 2 not in after:
            after[t._gate.combat_turn // 2] = health()
        return settle()
    t._gate.freeze, t._gate.settle = on_freeze, on_settle
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if not t.feed_line(line.rstrip("\n")):
                continue
            s = t.snapshot()
            if s["mode"] == "duo":
                return None
            nn = s["next_next"]
            if nn is not None:
                alive = {p["player_id"] for p in s["players"] if not p["dead"]}
                first.setdefault(s["turn"], nn)
                alive_at_first.setdefault(s["turn"], alive)
                last[s["turn"]] = nn
                gone = alive_at_first[s["turn"]] - alive
                if gone:
                    left.setdefault(s["turn"], set()).update(gone)
    over_cap = []
    capped = 0
    for turn, living in before.items():
        cap = damage_cap(turn, len(living))
        nxt = after.get(turn)
        if cap is None or nxt is None:
            continue
        capped += 1
        for pid, hp in living.items():
            if pid in left.get(turn + 1, ()) or pid in left.get(turn, ()):
                continue        # left the game: not combat damage
            if hp - nxt.get(pid, 0) > cap:
                over_cap.append((turn, pid, hp - nxt[pid], cap))
    return {"first": first, "last": last, "actual": dict(t._opponents), "left": left, "over_cap": over_cap,
            "capped_combats": capped}


def excused(game: dict, turn: int, nn: dict, actual: tuple[int, bool]) -> bool:
    """Whether a miss of the first prediction of a turn is due to a player leaving during that turn: the
    leaver is the opponent or a candidate, or the prediction came from the eight-player round robin,
    which a departure ends (the next turn is paired for seven)."""
    gone = game["left"].get(turn, set())
    if not gone:
        return False
    involved = gone & (set(nn["candidates"]) | {actual[0]})
    return bool(involved) or nn["basis"] in ("cycle", "round")


def score(games: dict[str, dict], which: str = "first") -> dict:
    out = {"made": 0, "certain": 0, "certain_hit": 0, "certain_miss": [], "open": 0, "open_hit": 0,
           "open_sizes": 0, "ghost_possible": 0, "ghost_possible_hit": 0, "ghost_missed": [],
           "outside": [], "ghosts": 0, "open_real": 0}
    for name, game in games.items():
        for turn, nn in sorted(game[which].items()):
            actual = game["actual"].get(turn + 1)
            if actual is None:   # no next combat for the local player (out, or the game ended)
                continue
            opponent, ghost = actual
            excuse = which == "first" and excused(game, turn, nn, actual)
            out["made"] += 1
            if nn["certain"]:
                out["certain"] += 1
                if not ghost and nn["candidates"] == [opponent]:
                    out["certain_hit"] += 1
                else:
                    out["certain_miss"].append((name, turn, nn, actual, excuse))
            else:
                out["open"] += 1
                out["open_sizes"] += len(nn["candidates"])
                out["open_real"] += not ghost
                if not ghost and opponent in nn["candidates"]:
                    out["open_hit"] += 1
            if nn["ghost_possible"]:
                out["ghost_possible"] += 1
                out["ghost_possible_hit"] += ghost
            elif ghost:
                out["ghost_missed"].append((name, turn, nn, actual, excuse))
            if ghost:
                out["ghosts"] += 1
            if (ghost and not nn["ghost_possible"]) or (not ghost and opponent not in nn["candidates"]):
                out["outside"].append((name, turn, nn, actual, excuse))
    return out


def archived_solo_games(archive: Path = ARCHIVE) -> dict[str, dict]:
    games = {}
    for path in sorted(archive.glob("*.log")):
        game = replay(path)
        if game is not None:
            games[path.name.split("_")[0]] = game
    return games


def main() -> int:
    games = archived_solo_games()
    print(f"单人对局 {len(games)} 局")
    over = [(name, *c) for name, g in games.items() for c in g["over_cap"]]
    capped = sum(g["capped_combats"] for g in games.values())
    print(f"有伤害上限的战斗 {capped} 场，掉血超过当回合上限的：" + ("无" if not over else str(over)))
    for which, label in (("first", "本回合对手公布时"), ("last", "本回合离开屏幕前")):
        r = score(games, which)
        open_rate = r["open_hit"] / r["open_real"] if r["open_real"] else 0
        open_size = r["open_sizes"] / r["open"] if r["open"] else 0
        print(f"[{label}] 预测 {r['made']} 次（下一回合真打残影 {r['ghosts']} 次）；"
              f"确定 {r['certain']} 次，命中 {r['certain_hit']}；"
              f"不确定 {r['open']} 次，其中实际不是残影的 {r['open_real']} 次，"
              f"实际对手在候选里 {r['open_hit']}（{open_rate:.0%}），候选平均 {open_size:.2f} 人；"
              f"可能打残影 {r['ghost_possible']} 次，其中真打残影 {r['ghost_possible_hit']}；"
              f"打残影却没提示 {len(r['ghost_missed'])} 次")
        misses = r["certain_miss"] + [m for m in r["outside"] if m not in r["certain_miss"]]
        for name, turn, nn, actual, excuse in misses:
            why = "（预测给出后有人中途离开对局，豁免）" if excuse else ""
            print(f"  未覆盖 {name} 第 {turn} 回合 预测 {nn} 实际 {actual}{why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
