import subprocess

import pytest

from bgpanel import updatecheck


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                    *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repos(tmp_path):
    """An "origin" with one commit and a clone of it."""
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    (origin / "a.txt").write_text("1\n", encoding="utf-8")
    git(origin, "add", "a.txt")
    git(origin, "commit", "-q", "-m", "第一版")
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    return origin, clone


def commit(repo, text, subject):
    (repo / "a.txt").write_text(text, encoding="utf-8")
    git(repo, "commit", "-q", "-am", subject)


def test_up_to_date_reports_zero_and_no_message(repos):
    _, clone = repos
    result = updatecheck.check(clone)
    assert result == {"behind": 0, "branch": "origin/main", "subjects": [], "dirty": False}
    assert updatecheck.message(result) == ""


def test_new_commits_upstream_are_counted_and_named_and_nothing_is_changed(repos):
    origin, clone = repos
    commit(origin, "2\n", "修正鲜血勇士的数值")
    commit(origin, "3\n", "双打整轮胜率")
    result = updatecheck.check(clone)
    assert result["behind"] == 2 and result["branch"] == "origin/main"
    assert result["subjects"] == ["双打整轮胜率", "修正鲜血勇士的数值"]
    assert (clone / "a.txt").read_text(encoding="utf-8") == "1\n"          # only fetched
    text = updatecheck.message(result)
    assert "落后 origin/main 2 个提交" in text and "双打整轮胜率" in text and "tools/update.sh" in text
    assert "未提交的改动" not in text


def test_more_commits_than_listed_and_local_changes_are_said(repos):
    origin, clone = repos
    for n in range(7):
        commit(origin, f"{n + 2}\n", f"改动 {n}")
    (clone / "a.txt").write_text("mine\n", encoding="utf-8")
    result = updatecheck.check(clone)
    assert result["behind"] == 7 and len(result["subjects"]) == 5 and result["dirty"] is True
    text = updatecheck.message(result)
    assert "  · …" in text and "未提交的改动" in text


def test_local_commits_ahead_are_not_an_update(repos):
    _, clone = repos
    commit(clone, "local\n", "本地的提交")
    assert updatecheck.check(clone)["behind"] == 0


def test_without_fetch_the_remote_is_not_asked(repos):
    origin, clone = repos
    commit(origin, "2\n", "新的")
    assert updatecheck.check(clone, fetch=False)["behind"] == 0


def test_nothing_is_reported_when_it_cannot_be_told(tmp_path, repos, monkeypatch):
    origin, clone = repos
    assert updatecheck.check(tmp_path / "missing") is None
    plain = tmp_path / "plain"
    plain.mkdir()
    assert updatecheck.check(plain) is None                                 # not a checkout
    assert updatecheck.check(origin) is None                                # no upstream branch
    git(clone, "remote", "set-url", "origin", str(tmp_path / "gone"))
    assert updatecheck.check(clone) is None                                 # the remote cannot be reached
    monkeypatch.setenv("PATH", str(tmp_path))                               # no git at all
    assert updatecheck.check(clone) is None
    assert updatecheck.message(None) == ""


# ---- tools/update.sh: pull and rebuild what changed ----

SCRIPT = updatecheck.REPO_DIR / "tools" / "update.sh"


def run_update(clone):
    return subprocess.run(["bash", str(clone / "tools" / "update.sh")], capture_output=True, text=True)


@pytest.fixture
def with_script(repos):
    """The origin carries the update script and stand-ins for the two build scripts; the clone follows it."""
    origin, clone = repos
    (origin / "tools").mkdir()
    (origin / "tools" / "update.sh").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    for part in ("bgpanel/shell", "simsidecar"):
        (origin / part).mkdir(parents=True)
        (origin / part / "build.sh").write_text(f'echo "BUILT {part}" >> "$(dirname "$0")/../built.log"\n'
                                                if part == "simsidecar" else
                                                f'echo "BUILT {part}" >> "$(dirname "$0")/../../built.log"\n',
                                                encoding="utf-8")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "加上脚本")
    git(clone, "pull", "-q")
    return origin, clone


def test_update_script_pulls_and_rebuilds_only_what_changed(with_script):
    origin, clone = with_script
    done = run_update(clone)
    assert done.returncode == 0 and "已经是最新版本" in done.stdout
    commit(origin, "2\n", "只改了面板")
    done = run_update(clone)
    assert done.returncode == 0 and "只改了面板" in done.stdout and "更新完成" in done.stdout
    assert (clone / "a.txt").read_text(encoding="utf-8") == "2\n" and not (clone / "built.log").exists()
    (origin / "simsidecar" / "rule.rs").write_text("x\n", encoding="utf-8")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "改了模拟规则")
    done = run_update(clone)
    assert done.returncode == 0 and "重新构建胜率模拟程序" in done.stdout
    assert (clone / "built.log").read_text(encoding="utf-8").split("\n")[:-1] == ["BUILT simsidecar"]


def test_update_script_stops_on_local_changes_and_without_an_upstream(with_script):
    origin, clone = with_script
    commit(origin, "2\n", "新的")
    (clone / "a.txt").write_text("mine\n", encoding="utf-8")
    done = run_update(clone)
    assert done.returncode == 1 and "未提交的改动" in done.stderr
    assert (clone / "a.txt").read_text(encoding="utf-8") == "mine\n"
    done = run_update(origin)
    assert done.returncode == 1 and "没有对应的远端分支" in done.stderr


# ---- an installed package: its VERSION against the latest release ----

class _Response:
    def __init__(self, url):
        self._url = url
    def geturl(self):
        return self._url
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        return False


def test_installed_version_is_read_only_from_a_package_not_from_a_checkout(tmp_path, repos):
    _, clone = repos
    assert updatecheck.installed_version(tmp_path) is None                 # no VERSION
    (tmp_path / "VERSION").write_text("v20261209-abc1234\n", encoding="utf-8")
    assert updatecheck.installed_version(tmp_path) == "v20261209-abc1234"
    (clone / "VERSION").write_text("v1\n", encoding="utf-8")
    assert updatecheck.installed_version(clone) is None                    # a git checkout
    for bad in ("", "a b", "x" * 81, "v1\x00"):
        (tmp_path / "VERSION").write_text(bad, encoding="utf-8")
        assert updatecheck.installed_version(tmp_path) is None


def test_latest_release_is_the_tag_github_redirects_to():
    base = "https://github.com/o/r/releases"
    opened = []
    def opener(url):
        return lambda request: opened.append((request.full_url, request.get_method())) or _Response(url)
    assert updatecheck.latest_release(base + "/latest", opener(base + "/tag/v20261209-abc1234")) == "v20261209-abc1234"
    assert opened == [(base + "/latest", "HEAD")]
    assert updatecheck.latest_release(base + "/latest", opener(base)) is None            # no release yet
    assert updatecheck.latest_release(base + "/latest", opener(base + "/tag/a/b")) is None
    assert updatecheck.latest_release(base + "/latest", lambda request: 1 / 0) is None    # no network


def test_a_package_is_behind_when_a_newer_release_is_out(tmp_path):
    (tmp_path / "VERSION").write_text("v1\n", encoding="utf-8")
    same = updatecheck.check(tmp_path, latest=lambda: "v1")
    assert same["behind"] == 0 and same["dirty"] is False and updatecheck.message(same) == ""
    newer = updatecheck.check(tmp_path, latest=lambda: "v2")
    assert (newer["behind"], newer["release"], newer["installed"]) == (1, "v2", "v1")
    text = updatecheck.message(newer)
    assert "v2" in text and "v1" in text and "自动更新" in text and "update.sh" not in text
    assert updatecheck.check(tmp_path, latest=lambda: None) is None                       # cannot be told
    asked = []
    assert updatecheck.check(tmp_path, fetch=False, latest=lambda: asked.append(1))["behind"] == 0 and asked == []
