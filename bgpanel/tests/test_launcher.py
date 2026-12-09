"""tools/bgpanel_launcher.py: start the panel with Hearthstone, updated first; stop it with Hearthstone."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

from bgpanel import updatecheck

PATH = updatecheck.REPO_DIR / "tools" / "bgpanel_launcher.py"
spec = importlib.util.spec_from_file_location("bgpanel_launcher", PATH)
launcher_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher_mod)


class World:
    def __init__(self, update="current"):
        self.hs = False
        self.update_result = update
        self.events = []

    def launcher(self):
        return launcher_mod.Launcher(
            running=lambda: self.hs,
            update=lambda: self.events.append("update") or self.update_result,
            start=lambda: self.events.append("start") or "PANEL",
            stop=lambda panel: self.events.append(("stop", panel)),
            notify=lambda text: self.events.append(("notify", text)),
            log=lambda text: None)


def test_panel_starts_once_when_hearthstone_appears_and_stops_when_it_goes():
    w = World()
    l = w.launcher()
    assert l.step() is True and w.events == []                    # no Hearthstone: nothing
    w.hs = True
    assert l.step() is True and w.events == ["update", "start"]   # update first, then the panel
    l.step(); l.step()
    assert w.events == ["update", "start"]                        # still running: nothing more
    w.hs = False
    l.step()
    assert w.events[-1] == ("stop", "PANEL") and l.panel is None
    w.hs = True
    l.step()
    assert w.events[-2:] == ["update", "start"]                   # the next time Hearthstone starts


def test_after_an_update_the_launcher_asks_to_be_restarted_instead_of_starting_the_old_copy():
    w = World(update="updated")
    l = w.launcher()
    w.hs = True
    assert l.step() is False
    assert w.events == ["update", ("notify", "已更新到最新版本")] and l.panel is None
    w.update_result = "current"                                   # the fresh copy: nothing new, start
    fresh = w.launcher()
    assert fresh.step() is True and w.events[-2:] == ["update", "start"]


@pytest.mark.parametrize("result, notified", [("failed: 更新脚本退出码 1", True), ("skipped: 本地有未提交的改动", False)])
def test_a_failed_or_skipped_update_still_starts_the_panel(result, notified):
    w = World(update=result)
    l = w.launcher()
    w.hs = True
    assert l.step() is True and w.events[-1] == "start"
    assert any(isinstance(e, tuple) and e[0] == "notify" for e in w.events) is notified


def test_close_stops_a_running_panel():
    w = World()
    l = w.launcher()
    w.hs = True
    l.step()
    l.close(); l.close()
    assert w.events.count(("stop", "PANEL")) == 1


def test_update_runs_the_script_only_when_behind_and_clean(tmp_path):
    ran = []
    def run(cmd, **kwargs):
        ran.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="更新完成\n", stderr="")
    state = lambda behind, dirty: (lambda repo: {"behind": behind, "dirty": dirty, "branch": "origin/main", "subjects": []})
    launcher_mod.LOG_PATH = tmp_path / "launcher.log"
    assert launcher_mod.update(tmp_path, check=lambda repo: None, run=run).startswith("skipped")
    assert launcher_mod.update(tmp_path, check=state(0, False), run=run) == "current"
    assert launcher_mod.update(tmp_path, check=state(2, True), run=run).startswith("skipped: 本地有未提交")
    assert ran == []
    assert launcher_mod.update(tmp_path, check=state(2, False), run=run) == "updated"
    assert ran == [["/bin/bash", str(tmp_path / "tools" / "update.sh")]]
    assert "update.sh: 更新完成" in launcher_mod.LOG_PATH.read_text(encoding="utf-8")
    fail = lambda cmd, **k: subprocess.CompletedProcess(cmd, 1, stdout="", stderr="boom")
    assert launcher_mod.update(tmp_path, check=state(1, False), run=fail) == "failed: 更新脚本退出码 1"
    boom = lambda cmd, **k: (_ for _ in ()).throw(subprocess.TimeoutExpired(cmd, 1))
    assert launcher_mod.update(tmp_path, check=state(1, False), run=boom) == "failed: TimeoutExpired"
    assert launcher_mod.update(tmp_path, check=lambda repo: 1 / 0, run=run) == "failed: ZeroDivisionError"


def test_update_of_an_installed_package_runs_the_installer_in_update_mode(tmp_path):
    ran = []
    def run(cmd, **kwargs):
        ran.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="已更新到 v2\n", stderr="")
    launcher_mod.LOG_PATH = tmp_path / "launcher.log"
    package = lambda repo: {"behind": 1, "dirty": False, "branch": "最新发布", "subjects": [], "release": "v2",
                            "installed": "v1"}
    assert launcher_mod.update(tmp_path, check=package, run=run) == "updated"
    assert ran == [["/bin/bash", str(tmp_path / "install.sh"), "--update"]]
    current = lambda repo: {**package(repo), "behind": 0, "release": "v1"}
    assert launcher_mod.update(tmp_path, check=current, run=run) == "current" and len(ran) == 1
