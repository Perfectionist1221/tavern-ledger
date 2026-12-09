"""install.sh: the one-command installer, run against a small stand-in package in a temporary home.
launchctl and uname are stand-ins on PATH, so nothing of the real machine is touched."""
import os
import subprocess
import tarfile
from pathlib import Path

import pytest

from bgpanel import updatecheck

REPO = updatecheck.REPO_DIR
SCRIPT = REPO / "install.sh"
LOG_DIR = "Library/Preferences/Blizzard/Hearthstone"


@pytest.fixture
def world(tmp_path):
    """A home, a Hearthstone folder, a package to download, and stand-ins for launchctl and uname."""
    home, hs, bins = tmp_path / "home", tmp_path / "Hearthstone", tmp_path / "bin"
    for d in (home, hs, bins):
        d.mkdir()
    (bins / "launchctl").write_text(f'#!/bin/sh\necho "launchctl $*" >> "{tmp_path}/launchctl.log"\n', encoding="utf-8")
    (bins / "uname").write_text('#!/bin/sh\n[ "$1" = "-s" ] && echo "${FAKE_OS:-Darwin}" || echo "${FAKE_ARCH:-arm64}"\n',
                                encoding="utf-8")
    for tool in bins.iterdir():
        tool.chmod(0o755)

    def package(version="v1", complete=True):
        root = tmp_path / "build" / "tavern-ledger"
        if root.exists():
            subprocess.run(["rm", "-rf", str(root)], check=True)
        (root / "python" / "bin").mkdir(parents=True)
        (root / "bgpanel" / "bgpanel").mkdir(parents=True)
        (root / "tools").mkdir()
        (root / "VERSION").write_text(version + "\n", encoding="utf-8")
        py = root / "python" / "bin" / "python3"
        py.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")       # "new enough": the autostart script asks it
        py.chmod(0o755)
        if complete:
            (root / "bgpanel" / "bgpanel" / "server.py").write_text("", encoding="utf-8")
        for name in ("install_autostart.sh", "bgpanel_launcher.py"):
            (root / "tools" / name).write_text((REPO / "tools" / name).read_text(encoding="utf-8"), encoding="utf-8")
        (root / "install.sh").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        tarball = tmp_path / "package.tar.gz"
        with tarfile.open(tarball, "w:gz") as tar:
            tar.add(root, arcname="tavern-ledger")
        return tarball

    def run(*args, script=SCRIPT, stdin_script=False, **env):
        full = {"HOME": str(home), "PATH": f"{bins}:/usr/bin:/bin:/usr/sbin:/sbin",
                "TAVERN_LEDGER_URL": f"file://{tmp_path / 'package.tar.gz'}", "TAVERN_LEDGER_HS_DIR": str(hs), **env}
        if stdin_script:   # the way people run it: curl ... | bash
            return subprocess.run(["/bin/bash", "-s", "--", *args], input=Path(script).read_text(encoding="utf-8"),
                                  capture_output=True, text=True, env=full)
        return subprocess.run(["/bin/bash", str(script), *args], capture_output=True, text=True, env=full)

    package()
    return {"tmp": tmp_path, "home": home, "hs": hs, "package": package, "run": run,
            "app": home / "Library/Application Support/TavernLedger/app",
            "plist": home / "Library/LaunchAgents/com.bgpanel.launcher.plist",
            "log_config": home / LOG_DIR / "log.config"}


def sections(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("[")]


def test_install_from_a_pipe_puts_everything_in_place(world):
    done = world["run"](stdin_script=True)
    assert done.returncode == 0, done.stderr
    assert "已安装 v1" in done.stdout and "装好了" in done.stdout
    app = world["app"]
    assert (app / "VERSION").read_text(encoding="utf-8").strip() == "v1" and (app / "python/bin/python3").exists()
    assert sorted(p.name for p in app.parent.iterdir()) == ["app"]                 # no leftovers
    assert sections(world["log_config"]) == ["[Power]", "[LoadingScreen]", "[Gameplay]"]
    assert "Verbose=True" in world["log_config"].read_text(encoding="utf-8").split("[LoadingScreen]")[0]
    assert (world["hs"] / "client.config").read_text(encoding="utf-8") == "[Log]\nFileSizeLimit.Int=-1\n"
    plist = world["plist"].read_text(encoding="utf-8")
    assert str(app / "python/bin/python3") in plist and str(app / "tools/bgpanel_launcher.py") in plist
    calls = (world["tmp"] / "launchctl.log").read_text(encoding="utf-8")
    assert "bootstrap" in calls and str(world["plist"]) in calls


def test_installing_again_changes_no_setting_twice(world):
    world["run"]()
    before = (world["log_config"].read_text(encoding="utf-8"), (world["hs"] / "client.config").read_text(encoding="utf-8"))
    done = world["run"]()
    assert done.returncode == 0 and "已打开炉石的游戏日志" not in done.stdout
    assert (world["log_config"].read_text(encoding="utf-8"), (world["hs"] / "client.config").read_text(encoding="utf-8")) == before


def test_settings_already_there_are_added_to_never_rewritten(world):
    world["log_config"].parent.mkdir(parents=True)
    world["log_config"].write_text("[Zone]\nLogLevel=1\nFilePrinting=True", encoding="utf-8")     # no newline at the end
    (world["hs"] / "client.config").write_text("[Aurora]\nEnv=us", encoding="utf-8")
    done = world["run"]()
    assert done.returncode == 0
    text = world["log_config"].read_text(encoding="utf-8")
    assert text.startswith("[Zone]\nLogLevel=1\nFilePrinting=True\n\n[Power]\n")
    assert sections(world["log_config"]) == ["[Zone]", "[Power]", "[LoadingScreen]", "[Gameplay]"]
    assert (world["hs"] / "client.config").read_text(encoding="utf-8") == "[Aurora]\nEnv=us\n[Log]\nFileSizeLimit.Int=-1\n"


def test_a_power_section_that_is_not_verbose_and_a_log_section_without_the_limit_are_only_pointed_out(world):
    world["log_config"].parent.mkdir(parents=True)
    world["log_config"].write_text("[Power]\nLogLevel=1\nVerbose=False\n", encoding="utf-8")
    (world["hs"] / "client.config").write_text("[Log]\nOther=1\n", encoding="utf-8")
    done = world["run"]()
    assert done.returncode == 0 and "Verbose 不是 True" in done.stdout and "FileSizeLimit.Int=-1" in done.stdout
    assert "Verbose=False" in world["log_config"].read_text(encoding="utf-8")
    assert (world["hs"] / "client.config").read_text(encoding="utf-8") == "[Log]\nOther=1\n"


def test_no_hearthstone_folder_is_said_and_the_rest_still_installs(world):
    done = world["run"](TAVERN_LEDGER_HS_DIR=str(world["tmp"] / "nowhere"))
    assert done.returncode == 0 and "没有在" in done.stdout and world["app"].exists()


def test_update_replaces_the_program_and_touches_nothing_else(world):
    world["run"]()
    world["log_config"].write_text("mine\n", encoding="utf-8")
    (world["tmp"] / "launchctl.log").unlink()
    world["package"]("v2")
    done = world["run"]("--update", script=world["app"] / "install.sh")       # the way the launcher runs it
    assert done.returncode == 0 and done.stdout.strip() == "已更新到 v2"
    assert (world["app"] / "VERSION").read_text(encoding="utf-8").strip() == "v2"
    assert sorted(p.name for p in world["app"].parent.iterdir()) == ["app"]
    assert world["log_config"].read_text(encoding="utf-8") == "mine\n" and not (world["tmp"] / "launchctl.log").exists()


def test_a_broken_download_or_package_leaves_what_is_installed(world):
    world["run"]()
    world["package"]("v2", complete=False)
    done = world["run"]("--update")
    assert done.returncode == 3 and "不完整" in done.stderr
    assert (world["app"] / "VERSION").read_text(encoding="utf-8").strip() == "v1"
    done = world["run"]("--update", TAVERN_LEDGER_URL=f"file://{world['tmp'] / 'nope.tar.gz'}")
    assert done.returncode == 3 and "下载失败" in done.stderr
    assert (world["app"] / "VERSION").read_text(encoding="utf-8").strip() == "v1"
    assert sorted(p.name for p in world["app"].parent.iterdir()) == ["app"]       # the download folder is gone


def test_other_machines_and_arguments_are_refused(world):
    intel = world["run"](FAKE_ARCH="x86_64")
    assert intel.returncode == 2 and "Apple 芯片" in intel.stderr and not world["app"].exists()
    linux = world["run"](FAKE_OS="Linux")
    assert linux.returncode == 2 and "只支持 macOS" in linux.stderr
    assert world["run"]("--what").returncode == 2


def test_uninstall_removes_the_program_and_the_login_item_and_keeps_the_game_settings(world):
    world["run"]()
    done = world["run"]("--uninstall", stdin_script=True)
    assert done.returncode == 0 and "已卸载" in done.stdout
    assert not world["app"].parent.exists() and not world["plist"].exists()
    assert "bootout" in (world["tmp"] / "launchctl.log").read_text(encoding="utf-8").splitlines()[-1]
    assert world["log_config"].exists() and (world["hs"] / "client.config").exists()
    assert world["run"]("--uninstall").returncode == 0                             # nothing installed: still fine
