"""The combat odds sidecar (simsidecar/bgsim) as a child process: log lines in, validated odds out.

The sidecar is a separate GPL-3.0 program; bgpanel only talks to it through its stdin and stdout.
Nothing here ever blocks the caller: feed() only queues, a writer thread does the writing and a
reader thread parses the replies.

Every log line fed while a child runs gets the next number (lines_fed()); the child numbers the
lines it receives the same way and tags each odds reply with the number of the line that produced
it, so the caller can tell which game the odds belong to. Lines that are counted but never sent
(a restart, a full queue) are announced to the child with a control line, so both counts agree.
Control lines start with a NUL byte, which never starts a Power.log line (see simsidecar/README.md).
"""
import collections
import copy
import io
import json
import math
import re
import subprocess
import threading
from pathlib import Path

MAX_UNSUPPORTED = 20
MAX_MINIONS = 32
_CARD_ID = re.compile(r"[A-Za-z0-9_]{1,64}")
_MAX_REPLY_BYTES = 64 * 1024  # longer reply lines are skipped
_WRITE_BATCH = 2000           # lines per write to the child
_CLOSE_WAIT_SECONDS = 2.0


def _number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _probability(value) -> bool:
    return _number(value) and 0 <= value <= 1


def _positive_int(value) -> bool:
    return type(value) is int and value > 0


def validate_odds(reply) -> dict | None:
    """A clean copy of one `odds` reply, or None when it must be dropped.

    Required: win, tie and loss finite in [0, 1] summing to 0.98-1.02, positive integer turn and
    sims and line, unsupported a list of strings (ids that are not plain card ids are left out, at most 20
    kept). Optional fields of the wrong type are left out; unknown keys are never copied. A damage
    spread keeps p10 and p90 only when both are integers in 0-999 with p10 <= p90.
    """
    if not isinstance(reply, dict) or reply.get("type") != "odds":
        return None
    win, tie, loss = reply.get("win"), reply.get("tie"), reply.get("loss")
    if not all(_probability(v) for v in (win, tie, loss)) or not 0.98 <= win + tie + loss <= 1.02:
        return None
    turn, sims, unsupported = reply.get("turn"), reply.get("sims"), reply.get("unsupported")
    if not _positive_int(turn) or not _positive_int(sims) or not _positive_int(reply.get("line")):
        return None
    if not isinstance(unsupported, list) or not all(isinstance(x, str) for x in unsupported):
        return None
    out = {"type": "odds", "turn": turn, "win": win, "tie": tie, "loss": loss, "sims": sims, "line": reply["line"],
           "unsupported": [x for x in unsupported if _CARD_ID.fullmatch(x)][:MAX_UNSUPPORTED]}
    minions = reply.get("minions")
    if isinstance(minions, list):  # the cards on the two start boards (older sidecars do not send it)
        out["minions"] = [x for x in minions if isinstance(x, str) and _CARD_ID.fullmatch(x)][:MAX_MINIONS]
    if _positive_int(reply.get("opponent_player_id")):
        out["opponent_player_id"] = reply["opponent_player_id"]
    if _number(reply.get("elapsed_ms")) and reply["elapsed_ms"] >= 0:
        out["elapsed_ms"] = reply["elapsed_ms"]
    for key in ("damage_dealt", "damage_taken"):
        damage = reply.get(key)
        if (isinstance(damage, dict) and _number(damage.get("mean")) and damage["mean"] >= 0
                and type(damage.get("max")) is int and damage["max"] >= 0):
            out[key] = {"mean": damage["mean"], "max": damage["max"]}
            p10, p90 = damage.get("p10"), damage.get("p90")
            if _damage_int(p10) and _damage_int(p90) and p10 <= p90:
                out[key].update(p10=p10, p90=p90)
    for key in ("lethal_dealt", "lethal_taken"):
        if _probability(reply.get(key)):
            out[key] = reply[key]
    if type(reply.get("approx")) is bool:
        out["approx"] = reply["approx"]
    if reply.get("duo") is True:
        # Duos: "front" = the odds of the first pair of boards only; "round" = of the whole round, at the
        # given setup window of the fight, with how old the boards used for the partners in reserve are.
        out["duo"] = True
        out["scope"] = "round" if reply.get("scope") == "round" else "front"
        if out["scope"] == "round":
            out["stage"] = reply["stage"] if _positive_int(reply.get("stage")) else 1
            for key in ("reserve_age_own", "reserve_age_opp"):
                if type(reply.get(key)) is int and 0 <= reply[key] <= 99:
                    out[key] = reply[key]
            front = reply.get("front")
            if isinstance(front, dict) and all(_probability(front.get(k)) for k in ("win", "tie", "loss")):
                out["front"] = {k: front[k] for k in ("win", "tie", "loss")}
    return out


def _damage_int(value) -> bool:
    return type(value) is int and 0 <= value <= 999


class SimProcess:
    queue_lines = 200_000  # lines waiting for the child; when full, the backlog is dropped (see feed)

    def __init__(self, binary: Path, cards_path: Path, *, sims: int = 20000,
                 max_restarts: int = 3, popen=subprocess.Popen):
        self.binary = Path(binary)
        self.cards_path = Path(cards_path)
        self.sims = sims
        self.max_restarts = max_restarts
        self._popen = popen
        self.dropped = 0  # log lines counted but never sent (full queue, waiting for the next game)
        self.resyncs = 0  # times the queue was full and the game in progress was given up
        self._cv = threading.Condition()  # guards everything below
        self._lines: collections.deque[str] = collections.deque()
        self._proc: subprocess.Popen | None = None
        self._status = "off"
        self._latest: dict | None = None
        self._stages: dict[int, dict] = {}  # duos: the latest turn's lines by setup window
        self._restarts = 0
        self._closing = False
        self._writer: threading.Thread | None = None
        self._count = 0            # log lines fed while a child ran: the numbering shared with the child
        self._skip = 0             # counted lines not sent yet announced to the child
        self._desync = False       # after a full queue: wait for the next game's first line
        self._simulating = True    # the switch last asked for, resent after a restart or a full queue

    # ---- public ----

    def start(self) -> bool:
        """Start the child; False (never an exception) when the binary or card table is missing or it cannot run."""
        try:
            if not (self.binary.is_file() and self.cards_path.is_file()):
                return False
        except OSError:
            return False
        with self._cv:
            if self._closing:
                return False
            if self._proc is not None:
                return True
            if not self._spawn():
                return False
            if self._writer is None:
                self._writer = threading.Thread(target=self._write_loop, name="bgsim-writer", daemon=True)
                self._writer.start()
        return True

    def feed(self, line: str) -> None:
        """Queue one log line for the child. Never blocks, never raises.

        When the queue is full the child has fallen far behind: rather than splicing a hole into the
        game it is reading, the whole backlog is dropped and feeding resumes at the next game's
        CREATE_GAME line (the game in progress gets no more odds).
        """
        try:
            if "\n" in line:
                line = line.replace("\n", " ")  # one log line stays one line for the child
            if line.startswith("\0"):
                line = line.lstrip("\0")        # and never passes for a control line
            new_game = "CREATE_GAME" in line
            with self._cv:
                if self._proc is None or self._closing:
                    return
                self._count += 1
                if new_game:
                    self._latest = None
                    self._desync = False
                elif not self._desync and len(self._lines) >= self.queue_lines:
                    self._resync()
                if self._desync:
                    self._skip += 1
                    self.dropped += 1
                    return
                if self._skip:
                    self._push(f"\0skip {self._skip}")
                    self._skip = 0
                self._push(line)
        except Exception:
            pass

    def set_simulating(self, on: bool) -> None:
        """Ask the child to simulate fights from here on (on) or only to keep reading (off). Never raises."""
        try:
            with self._cv:
                self._simulating = bool(on)
                if self._proc is not None and not self._closing:
                    self._push(self._switch_line())
        except Exception:
            pass

    def lines_fed(self) -> int:
        """Number of the last log line fed; the odds' "line" uses the same numbering."""
        with self._cv:
            return self._count

    def latest(self, max_stage: int | None = None) -> dict | None:
        """The last odds line. Duos gives several a fight, one per setup window: with max_stage, the one of
        the highest window up to it (None when the fight has none that early)."""
        with self._cv:
            latest = self._latest
            if max_stage is not None and latest is not None and latest.get("duo"):
                stages = [s for s in self._stages if s <= max_stage]
                latest = self._stages[max(stages)] if stages else None
            return copy.deepcopy(latest)

    def status(self) -> str:
        """"off", "starting", "ready" or "failed"."""
        with self._cv:
            return self._status

    def close(self) -> None:
        """Close the child's input, give it 2 seconds to exit, then terminate it. Safe to call again."""
        with self._cv:
            self._closing = True
            proc, self._proc = self._proc, None
            self._status = "off"
            self._lines.clear()
            self._cv.notify_all()
        if proc is None:
            return
        try:
            proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(_CLOSE_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(_CLOSE_WAIT_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        except Exception:
            pass

    # ---- queue (lock held) ----

    def _push(self, item: str) -> None:
        self._lines.append(item)
        if len(self._lines) == 1:  # the writer only ever waits on an empty queue
            self._cv.notify()

    def _switch_line(self) -> str:
        return "\0sim on" if self._simulating else "\0sim off"

    def _resync(self) -> None:
        """Drop the backlog, counting the log lines in it as skipped, and wait for the next game."""
        for item in self._lines:
            if item.startswith("\0skip "):
                self._skip += int(item[6:])
            elif not item.startswith("\0"):
                self._skip += 1
                self.dropped += 1
        self._lines.clear()
        self._push(self._switch_line())
        self._desync = True
        self.resyncs += 1

    # ---- child ----

    def _spawn(self) -> bool:
        """Start a child (lock held). Lines queued for an earlier child are not replayed; the new child
        is told how many lines came before it and whether to simulate."""
        self._lines.clear()
        self._latest = None
        self._desync = False
        self._skip = 0
        try:
            proc = self._popen([str(self.binary), "--cards", str(self.cards_path), "--sims", str(self.sims)],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0,
                               start_new_session=True)  # Ctrl-C in the terminal is ours to handle
        except Exception:
            self._proc = None
            self._status = "failed"
            return False
        self._proc = proc
        self._status = "starting"
        if self._count:
            self._push(f"\0skip {self._count}")
        self._push(self._switch_line())
        threading.Thread(target=self._read_loop, args=(proc,), name="bgsim-reader", daemon=True).start()
        return True

    def _write_loop(self) -> None:
        while True:
            with self._cv:
                while not self._lines and not self._closing:
                    self._cv.wait()
                if self._closing:
                    return
                batch = [self._lines.popleft() for _ in range(min(_WRITE_BATCH, len(self._lines)))]
                proc = self._proc
            if proc is None:
                continue
            data = memoryview("".join(line + "\n" for line in batch).encode("utf-8", "replace"))
            try:
                while data:
                    data = data[proc.stdin.write(data):]
            except Exception:
                pass  # the child is gone or closing; its reader takes care of a restart

    def _read_loop(self, proc: subprocess.Popen) -> None:
        try:
            stream = io.BufferedReader(proc.stdout)  # stdout itself is unbuffered (bufsize=0)
            skipping = False  # inside an over-long line, or a line cut off at the end
            while raw := stream.readline(_MAX_REPLY_BYTES):
                complete = raw.endswith(b"\n")
                if complete and not skipping:
                    self._on_reply(proc, raw)
                skipping = not complete
        except Exception:
            pass
        self._on_exit(proc)

    def _on_reply(self, proc: subprocess.Popen, raw: bytes) -> None:
        try:
            reply = json.loads(raw)
        except Exception:  # not JSON (or absurdly nested)
            return
        if isinstance(reply, dict) and reply.get("type") == "ready":
            with self._cv:
                if self._proc is proc and self._status == "starting":
                    self._status = "ready"
            return
        odds = validate_odds(reply)
        if odds is not None:
            with self._cv:
                if odds.get("duo"):
                    if self._latest is None or self._latest.get("turn") != odds["turn"] or not self._latest.get("duo"):
                        self._stages = {}
                    self._stages[odds.get("stage", 1)] = odds
                self._latest = odds

    def _on_exit(self, proc: subprocess.Popen) -> None:
        """The child closed its output: reap it, then restart it unless closing or out of restarts."""
        try:
            proc.wait(_CLOSE_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        except Exception:
            pass
        for stream in (proc.stdin, proc.stdout):
            try:
                stream.close()
            except Exception:
                pass
        with self._cv:
            if self._closing or self._proc is not proc:
                return
            self._proc = None
            if self._restarts >= self.max_restarts:
                self._status = "failed"
                self._lines.clear()
                return
            self._restarts += 1
            self._spawn()
