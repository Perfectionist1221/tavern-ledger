#!/usr/bin/env python3
"""Starts bgpanel when Hearthstone starts, updated first; stops it when Hearthstone quits.

Runs in the background all the time (installed as a login item by tools/install_autostart.sh). Every
few seconds it looks whether Hearthstone is running:

- Hearthstone has just started: bring this copy up to date, then start the panel. A git checkout
  uses tools/update.sh (only when the remote has something new; skipped when there are local
  changes); an installed package downloads the newest release (install.sh --update). No network:
  the panel is started as it is.
- Hearthstone has quit: stop the panel.

It never touches the game. What it does is written to ~/Library/Logs/bgpanel/launcher.log; an update
(or a failed one) is also shown as a notification.
"""
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "bgpanel"))
from bgpanel import updatecheck  # noqa: E402  (the checkout's own copy)

LOG_PATH = Path.home() / "Library/Logs/bgpanel/launcher.log"
MAX_LOG_BYTES = 1_000_000
POLL_SECONDS = 3
UPDATE_TIMEOUT_SECONDS = 30 * 60   # a full rebuild of the odds program takes minutes
STOP_GRACE_SECONDS = 10
# A login item gets a bare PATH: add where git, cargo and python usually live.
EXTRA_PATH = [str(Path.home() / ".cargo/bin"), "/opt/homebrew/bin", "/usr/local/bin"]


def log(text: str) -> None:
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        if LOG_PATH.exists() and LOG_PATH.stat().st_size > MAX_LOG_BYTES:
            LOG_PATH.replace(LOG_PATH.with_suffix(".log.1"))
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {text}\n")
    except OSError:
        pass


def notify(text: str) -> None:
    """A macOS notification; failing to show one is not worth anything."""
    try:
        script = 'display notification "{}" with title "酒馆战棋插件"'.format(text.replace("\\", "").replace('"', "'"))
        subprocess.run(["/usr/bin/osascript", "-e", script], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def hearthstone_running() -> bool:
    try:
        return subprocess.run(["/usr/bin/pgrep", "-x", "Hearthstone"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def update(repo: Path = REPO, check=updatecheck.check, run=subprocess.run) -> str:
    """Brings the checkout up to date. Returns what happened: "current", "updated", "skipped: …" or
    "failed: …". Never raises."""
    try:
        found = check(repo)
        if found is None:
            return "skipped: 查不到远端（没有网络、不是 git 仓库或没有权限）"
        if found["behind"] <= 0:
            return "current"
        if found["dirty"]:
            return "skipped: 本地有未提交的改动"
        # a checkout pulls and rebuilds; an installed package downloads the newest one
        script = ([str(repo / "install.sh"), "--update"] if found.get("release")
                  else [str(repo / "tools" / "update.sh")])
        done = run(["/bin/bash", *script], capture_output=True, text=True,
                   timeout=UPDATE_TIMEOUT_SECONDS, stdin=subprocess.DEVNULL)
        for line in (done.stdout + done.stderr).splitlines():
            log("  update.sh: " + line)
        if done.returncode != 0:
            return f"failed: 更新脚本退出码 {done.returncode}"
        return "updated"
    except Exception as exc:  # a timeout, a missing bash...
        return f"failed: {type(exc).__name__}"


class Launcher:
    """One look at a time (step): what to do when Hearthstone appears or goes."""

    def __init__(self, running=hearthstone_running, update=update, start=None, stop=None, notify=notify, log=log):
        self._running, self._update, self._notify, self._log = running, update, notify, log
        self._start = start or self._start_panel
        self._stop = stop or self._stop_panel
        self.panel = None
        self._was_running = False

    def step(self) -> bool:
        """False when this program itself must be started anew: it has just been updated, and what is
        running is the old copy (the login item starts it again, and that copy starts the panel)."""
        now = self._running()
        if now and not self._was_running:
            self._log("炉石启动了")
            result = self._update()
            self._log("更新：" + result)
            if result == "updated":
                self._notify("已更新到最新版本")
                return False
            elif result.startswith("failed"):
                self._notify("自动更新失败，仍用现有版本启动（详情见 launcher.log）")
            self.panel = self._start()
        elif not now and self._was_running:
            self._log("炉石退出了")
            if self.panel is not None:
                self._stop(self.panel)
                self.panel = None
        self._was_running = now
        return True

    def close(self) -> None:
        if self.panel is not None:
            self._stop(self.panel)
            self.panel = None

    def _start_panel(self):
        try:
            out = LOG_PATH.with_name("panel.log").open("a", encoding="utf-8")
            proc = subprocess.Popen([sys.executable, "-m", "bgpanel.server", "--no-update-check"],
                                    cwd=REPO / "bgpanel", stdout=out, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL)
            self._log(f"插件已启动（进程 {proc.pid}）")
            return proc
        except OSError as exc:
            self._log(f"插件启动失败：{exc}")
            return None

    def _stop_panel(self, proc) -> None:
        try:
            if proc.poll() is None:
                proc.send_signal(signal.SIGTERM)   # the panel archives the game and stops its children
                try:
                    proc.wait(STOP_GRACE_SECONDS)
                except subprocess.TimeoutExpired:
                    proc.kill()
            self._log("插件已退出")
        except OSError:
            pass


def main() -> int:
    os.environ["PATH"] = os.pathsep.join(EXTRA_PATH + [os.environ.get("PATH", "/usr/bin:/bin")])
    launcher = Launcher()
    log(f"守候程序启动（{REPO}）")

    def bye(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, bye)
    try:
        while launcher.step():
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        pass
    finally:
        launcher.close()
        log("守候程序退出")
    return 0


if __name__ == "__main__":
    sys.exit(main())
