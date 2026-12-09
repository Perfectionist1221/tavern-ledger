import json
import math
import subprocess
import sys
import time

import pytest

from bgpanel.simproc import SimProcess, validate_odds

# A stand-in for bgsim that speaks the same protocol: "ready" first; it numbers the log lines it
# receives like bgsim (control lines start with NUL: "sim on", "sim off", "skip N"); for every
# input line "EMIT <json>" echoes the JSON (adding "line" when missing) unless simulation is off,
# "RAW <text>" echoes the text, "CRASH" exits with an error. With a number as its first argument
# after the protocol's own, it sleeps that long before reading anything.
ECHO = r'''
import json, sys, time
print('{"type":"ready","sims":20000,"cinder":"fake"}', flush=True)
time.sleep(float(sys.argv[5]) if len(sys.argv) > 5 else 0)
n, on = 0, True
for line in sys.stdin:
    line = line.rstrip("\n")
    if line.startswith("\0"):
        words = line[1:].split()
        if words == ["sim", "off"]: on = False
        elif words == ["sim", "on"]: on = True
        elif words[0] == "skip": n += int(words[1])
        continue
    n += 1
    if line.startswith("EMIT ") and on:
        reply = json.loads(line[5:])
        reply.setdefault("line", n)
        print(json.dumps(reply), flush=True)
    elif line.startswith("RAW "):
        print(line[4:], flush=True)
    elif line == "CRASH":
        sys.exit(3)
'''
# Never reads its input.
DEAF = r'''
import sys, time
print('{"type":"ready","sims":20000,"cinder":"fake"}', flush=True)
time.sleep(30)
'''
# Dies before saying anything.
BROKEN = "import sys\nsys.exit(1)\n"


def odds(**over):
    base = {"type": "odds", "turn": 7, "opponent_player_id": 3, "win": 0.6213, "tie": 0.0417, "loss": 0.337,
            "sims": 20000, "elapsed_ms": 93, "unsupported": ["BG37_123"],
            "damage_dealt": {"mean": 8.4, "max": 19}, "damage_taken": {"mean": 5.1, "max": 14},
            "lethal_dealt": 0.0, "lethal_taken": 0.012, "line": 1}
    base.update(over)
    return base


def emit(**over):
    """An EMIT line whose odds get their "line" from the fake child's own count."""
    reply = odds(**over)
    del reply["line"]
    return "EMIT " + json.dumps(reply)


def fake_binary(tmp_path, body, name="bgsim"):
    script = tmp_path / f"{name}.py"
    script.write_text(body, encoding="utf-8")
    path = tmp_path / name  # a shebang line cannot hold the interpreter's path when it has spaces
    path.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
    path.chmod(0o755)
    return path


def cards_file(tmp_path):
    path = tmp_path / "cards_enUS.json"
    path.write_text("[]", encoding="utf-8")
    return path


class Spawned:
    """popen wrapper that remembers every child it started."""

    def __init__(self):
        self.procs = []

    def __call__(self, *args, **kwargs):
        proc = subprocess.Popen(*args, **kwargs)
        self.procs.append(proc)
        return proc


def wait_for(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


@pytest.fixture
def make(tmp_path):
    made = []

    def _make(body=ECHO, **kwargs):
        spawned = Spawned()
        sim = SimProcess(fake_binary(tmp_path, body), cards_file(tmp_path), popen=spawned, **kwargs)
        made.append(sim)
        return sim, spawned

    yield _make
    for sim in made:
        sim.close()


# ---- start ----

def test_start_is_false_without_binary_or_card_table(tmp_path):
    spawned = Spawned()
    assert SimProcess(tmp_path / "missing", cards_file(tmp_path), popen=spawned).start() is False
    sim = SimProcess(fake_binary(tmp_path, ECHO), tmp_path / "no-cards.json", popen=spawned)
    assert sim.start() is False
    assert sim.status() == "off" and spawned.procs == []
    sim.feed("anything")                                   # still harmless
    assert sim.latest() is None
    sim.close()


def test_start_passes_cards_and_sims_and_reports_ready(make, tmp_path):
    sim, spawned = make(sims=500)
    assert sim.status() == "off"
    assert sim.start() is True
    assert sim.status() in ("starting", "ready")
    assert wait_for(lambda: sim.status() == "ready")
    args = spawned.procs[0].args
    assert args[1:] == ["--cards", str(tmp_path / "cards_enUS.json"), "--sims", "500"]


# ---- reading odds ----

def test_fed_lines_reach_the_child_and_odds_come_back(make):
    sim, _ = make()
    sim.start()
    assert sim.latest() is None
    sim.feed("EMIT " + json.dumps(odds()))
    assert wait_for(lambda: sim.latest() is not None)
    assert sim.latest() == odds()
    sim.feed("EMIT " + json.dumps(odds(turn=8, win=0.1, tie=0.0, loss=0.9)))
    assert wait_for(lambda: sim.latest()["turn"] == 8)


def test_latest_is_a_copy(make):
    sim, _ = make()
    sim.start()
    sim.feed("EMIT " + json.dumps(odds()))
    assert wait_for(lambda: sim.latest() is not None)
    got = sim.latest()
    got["win"] = 5
    got["unsupported"].append("X")
    got["damage_dealt"]["max"] = -1
    assert sim.latest() == odds()


def test_bad_lines_from_the_child_leave_the_last_good_odds(make):
    sim, _ = make()
    sim.start()
    sim.feed("EMIT " + json.dumps(odds()))
    assert wait_for(lambda: sim.latest() is not None)
    for raw in ["RAW not json", "RAW [1,2]", 'RAW {"type":"odds","turn":9,"win":NaN,"tie":0,"loss":1,"sims":1,"unsupported":[]}',
                "EMIT " + json.dumps(odds(turn=9, win=1.5, tie=0.0, loss=-0.5)),
                "EMIT " + json.dumps(odds(turn=9, win=0.5, tie=0.0, loss=0.2)),
                "EMIT " + json.dumps(odds(turn=9, type="ready"))]:
        sim.feed(raw)
    time.sleep(0.3)
    assert sim.latest() == odds()
    assert sim.status() == "ready"


@pytest.mark.parametrize("bad", [
    {"type": "ready"},
    odds(type="odd"),
    odds(win=1.2, loss=-0.2337),
    odds(win=float("nan")),
    odds(tie=float("inf")),
    odds(win="0.6"),
    odds(win=True, tie=0, loss=0),
    odds(win=0.5, tie=0.0, loss=0.3),          # sums to 0.8
    odds(win=0.6, tie=0.1, loss=0.35),         # sums to 1.05
    odds(turn=0),
    odds(turn=7.5),
    odds(turn=True),
    odds(sims=0),
    odds(sims="20000"),
    odds(unsupported="BG37_123"),
    odds(unsupported=[1]),
    {k: v for k, v in odds().items() if k != "line"},
    odds(line=0),
    odds(line=True),
    odds(line="12"),
])
def test_invalid_odds_are_rejected(bad):
    assert validate_odds(bad) is None


def test_odds_sum_may_be_off_by_rounding():
    assert validate_odds(odds(win=0.3333, tie=0.3333, loss=0.3333)) is not None
    assert validate_odds(odds(win=0.5, tie=0.0, loss=0.519)) is not None


def test_unsupported_ids_are_cleaned_and_capped():
    many = [f"BG_{k:02d}" for k in range(30)]
    got = validate_odds(odds(unsupported=["BG37_123", "<script>", "a b", "", "x" * 65, "BG34_Giant_311"]))
    assert got["unsupported"] == ["BG37_123", "BG34_Giant_311"]
    assert validate_odds(odds(unsupported=many))["unsupported"] == many[:20]


def test_optional_fields_of_the_wrong_type_are_dropped():
    got = validate_odds(odds(opponent_player_id="3", elapsed_ms=-1, damage_dealt={"mean": "x", "max": 3},
                             damage_taken=[5, 14], lethal_dealt=2.0, lethal_taken=float("nan"), extra="ignored"))
    assert got == {"type": "odds", "turn": 7, "win": 0.6213, "tie": 0.0417, "loss": 0.337, "sims": 20000,
                   "unsupported": ["BG37_123"], "line": 1}
    assert validate_odds(odds()) == odds()
    minimal = {"type": "odds", "turn": 1, "win": 0, "tie": 0, "loss": 1, "sims": 1, "unsupported": [], "line": 9}
    assert validate_odds(minimal) == minimal
    assert validate_odds(odds(approx=True))["approx"] is True
    assert "approx" not in validate_odds(odds(approx="yes"))
    assert "approx" not in validate_odds(odds(approx=1))


def test_validated_numbers_are_finite():
    got = validate_odds(odds(damage_dealt={"mean": float("inf"), "max": 3}))
    assert "damage_dealt" not in got
    assert all(math.isfinite(got[k]) for k in ("win", "tie", "loss"))


def test_damage_percentiles_are_kept_when_valid():
    dealt = {"mean": 8.4, "max": 19, "p10": 3, "p90": 12}
    taken = {"mean": 5.1, "max": 14, "p10": 0, "p90": 999}
    got = validate_odds(odds(damage_dealt=dealt, damage_taken=taken))
    assert got["damage_dealt"] == dealt and got["damage_taken"] == taken
    single = {"mean": 6.0, "max": 6, "p10": 6, "p90": 6}
    assert validate_odds(odds(damage_dealt=single))["damage_dealt"] == single


@pytest.mark.parametrize("p10, p90", [
    (5, 3),                  # p10 above p90
    (-1, 3), (3, 1000),      # out of 0-999
    (2.5, 4), (3, 4.0),      # not integers
    (True, 4), ("3", 4), (None, 4), (3, float("nan")),
])
def test_bad_damage_percentiles_are_dropped_and_the_rest_kept(p10, p90):
    got = validate_odds(odds(damage_dealt={"mean": 8.4, "max": 19, "p10": p10, "p90": p90}))
    assert got["damage_dealt"] == {"mean": 8.4, "max": 19}


def test_damage_percentiles_need_both_ends():
    got = validate_odds(odds(damage_dealt={"mean": 8.4, "max": 19, "p10": 3},
                             damage_taken={"mean": 5.1, "max": 14, "p90": 9}))
    assert got["damage_dealt"] == {"mean": 8.4, "max": 19}
    assert got["damage_taken"] == {"mean": 5.1, "max": 14}


# ---- never blocking ----

def test_feed_never_blocks_when_the_child_does_not_read(make):
    sim, _ = make(DEAF)
    sim.start()
    line = "D 12:00:00.0000000 GameState.DebugPrintPower() - TAG_CHANGE Entity=GameEntity tag=TURN value=3 " * 2
    began = time.monotonic()
    for _ in range(100_000):
        sim.feed(line)
    assert time.monotonic() - began < 1.0


def test_full_queue_resynchronises_at_the_next_game_and_keeps_the_line_count_aligned(make, tmp_path):
    spawned = Spawned()
    slow = fake_binary(tmp_path, ECHO, name="slow")
    sim = SimProcess(slow, cards_file(tmp_path), popen=lambda args, **k: spawned(args + ["1.0"], **k))
    sim.queue_lines = 1000
    sim.start()
    began = time.monotonic()
    for k in range(50_000):                                # the child reads nothing for a second
        sim.feed(f"line {k} " + "x" * 100)
    assert time.monotonic() - began < 1.0                  # never blocks
    assert sim.resyncs == 1 and sim.dropped > 0
    sim.feed(emit(turn=3))                                 # same game: skipped, not spliced in
    sim.feed("D 10:00:00.0000000 GameState.DebugPrintPower() - CREATE_GAME")
    sim.feed(emit(turn=1))
    assert wait_for(lambda: sim.latest() is not None)
    assert sim.latest()["turn"] == 1
    assert sim.latest()["line"] == sim.lines_fed() == 50_003
    assert sim.status() == "ready"
    sim.close()


# ---- line numbers and the simulate switch ----

def test_lines_fed_counts_the_log_lines_the_child_numbers_the_same_way(make):
    sim, _ = make()
    assert sim.lines_fed() == 0
    sim.start()
    for k in range(10):
        sim.feed(f"junk {k}")
    sim.feed("\0sim off")                                  # a log line can never pass as a control line
    sim.feed("two\nlines")                                 # nor as two lines
    sim.feed(emit())
    assert wait_for(lambda: sim.latest() is not None)
    assert sim.latest()["line"] == sim.lines_fed() == 13


def test_simulation_switch_suppresses_and_resumes_odds_without_counting_as_lines(make):
    sim, _ = make()
    sim.start()
    sim.set_simulating(False)
    sim.feed(emit(turn=2))
    sim.feed("x")
    sim.set_simulating(True)
    sim.feed(emit(turn=3))
    assert wait_for(lambda: sim.latest() is not None)
    assert sim.latest()["turn"] == 3 and sim.latest()["line"] == sim.lines_fed() == 3


def test_a_new_game_or_a_restart_clears_the_latest_odds(make):
    sim, spawned = make()
    sim.start()
    sim.feed(emit())
    assert wait_for(lambda: sim.latest() is not None)
    sim.feed("D 10:00:00.0000000 GameState.DebugPrintPower() - CREATE_GAME")
    assert sim.latest() is None
    sim.feed(emit(turn=8))
    assert wait_for(lambda: sim.latest() is not None)
    sim.feed("CRASH")
    assert wait_for(lambda: len(spawned.procs) == 2)
    assert sim.latest() is None
    assert wait_for(lambda: sim.status() == "ready")
    sim.set_simulating(False)                              # the switch survives a restart
    sim.feed("CRASH")
    assert wait_for(lambda: len(spawned.procs) == 3 and sim.status() == "ready")
    sim.feed(emit(turn=9))
    sim.set_simulating(True)
    sim.feed(emit(turn=10))
    assert wait_for(lambda: sim.latest() is not None)
    # the restarted child was told how many lines came before it
    assert sim.latest()["turn"] == 10 and sim.latest()["line"] == sim.lines_fed()


# ---- crashes ----

def test_crashed_child_is_restarted_then_given_up(make):
    sim, spawned = make(max_restarts=2)
    sim.start()
    for n in range(1, 3):
        assert wait_for(lambda: sim.status() == "ready")
        sim.feed("CRASH")
        assert wait_for(lambda: len(spawned.procs) == n + 1), n
    assert wait_for(lambda: sim.status() == "ready")
    sim.feed("EMIT " + json.dumps(odds()))                 # the restarted child works
    assert wait_for(lambda: sim.latest() is not None)
    sim.feed("CRASH")
    assert wait_for(lambda: sim.status() == "failed")
    time.sleep(0.2)
    assert len(spawned.procs) == 3                         # first start plus two restarts
    sim.feed("EMIT " + json.dumps(odds(turn=9)))           # no child: accepted and ignored
    for _ in range(1000):
        sim.feed("x")
    assert all(p.poll() is not None for p in spawned.procs)


def test_child_that_dies_at_once_ends_failed(make):
    sim, spawned = make(BROKEN, max_restarts=3)
    assert sim.start() is True
    assert wait_for(lambda: sim.status() == "failed")
    assert len(spawned.procs) == 4
    sim.feed("x")


def test_spawn_error_is_not_raised(tmp_path):
    def refuse(*args, **kwargs):
        raise OSError("exec format error")
    sim = SimProcess(fake_binary(tmp_path, ECHO), cards_file(tmp_path), popen=refuse)
    assert sim.start() is False
    assert sim.status() == "failed"
    sim.feed("x")
    sim.close()


# ---- close ----

def test_close_twice_leaves_no_child(make):
    sim, spawned = make()
    sim.start()
    assert wait_for(lambda: sim.status() == "ready")
    sim.close()
    sim.close()
    assert spawned.procs[0].poll() is not None
    assert sim.status() == "off"
    sim.feed("x")                                          # after close: still harmless


def test_close_terminates_a_child_that_ignores_end_of_input(make):
    sim, spawned = make(DEAF)
    sim.start()
    began = time.monotonic()
    sim.close()
    assert time.monotonic() - began < 4.0
    assert spawned.procs[0].poll() is not None
    assert len(spawned.procs) == 1                         # closing is not a crash: no restart


def test_minions_on_the_boards_are_cleaned_and_capped_and_optional():
    got = validate_odds(odds(minions=["BG37_123", "<b>", 7, "BG26_800"]))
    assert got["minions"] == ["BG37_123", "BG26_800"]
    assert len(validate_odds(odds(minions=[f"BG_{k:02d}" for k in range(50)]))["minions"]) == 32
    assert "minions" not in validate_odds(odds()) and "minions" not in validate_odds(odds(minions="BG1"))


def test_the_duo_mark_is_kept_only_when_true():
    assert validate_odds(odds(duo=True))["duo"] is True
    assert "duo" not in validate_odds(odds(duo=False)) and "duo" not in validate_odds(odds(duo="yes"))


def test_duo_fields_are_cleaned():
    full = validate_odds(odds(duo=True, scope="round", stage=2, reserve_age_own=0, reserve_age_opp=3,
                              front={"win": 0.5, "tie": 0.25, "loss": 0.25, "x": 1}))
    assert (full["scope"], full["stage"], full["reserve_age_own"], full["reserve_age_opp"]) == ("round", 2, 0, 3)
    assert full["front"] == {"win": 0.5, "tie": 0.25, "loss": 0.25}
    bad = validate_odds(odds(duo=True, scope="round", stage="2", reserve_age_own=-1, reserve_age_opp=1.5,
                             front={"win": 2, "tie": 0, "loss": 0}))
    assert bad["stage"] == 1 and not {"reserve_age_own", "reserve_age_opp", "front"} & set(bad)
    front = validate_odds(odds(duo=True, scope="whatever", stage=3))
    assert front["scope"] == "front" and "stage" not in front
    assert "scope" not in validate_odds(odds(scope="round", stage=2))        # not a duos line


def test_duos_lines_are_kept_by_window_for_the_latest_turn(make):
    body = ECHO.replace("EMIT ", "EMIT ")
    sim, _ = make(body)
    sim.start()
    for stage in (1, 2, 3):
        sim.feed(emit(duo=True, scope="round", stage=stage, win=0.1 * stage, tie=0.0, loss=1 - 0.1 * stage))
    assert wait_for(lambda: (sim.latest() or {}).get("stage") == 3)
    assert [sim.latest(n)["stage"] for n in (1, 2, 3, 9)] == [1, 2, 3, 3]
    sim.feed(emit(turn=8, duo=True, scope="round", stage=2))               # the next fight: no first-window line
    assert wait_for(lambda: (sim.latest() or {}).get("turn") == 8)
    assert sim.latest(1) is None and sim.latest(2)["turn"] == 8
    sim.feed(emit(turn=9))                                                  # a solo line: max_stage does not matter
    assert wait_for(lambda: (sim.latest() or {}).get("turn") == 9)
    assert sim.latest(1)["turn"] == 9
