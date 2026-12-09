"""Says at startup when the copy of bgpanel being run is behind its git remote.

bgpanel is run either from a git checkout or from an installed package (install.sh).

- A checkout: this asks the checkout's remote whether the branch has new commits (`git fetch`,
  nothing else: no file is changed) and reports how many; updating is left to the person, with
  tools/update.sh. No upstream branch, no network, no git: no report.
- A package: it has a VERSION file (the release it was built as) and no .git. Its version is compared
  with the tag of the latest release on GitHub. The launcher then updates it (install.sh --update).
"""
import os
import subprocess
import urllib.request
from pathlib import Path

from bgpanel.carddb import make_ssl_context

REPO_DIR = Path(__file__).resolve().parents[2]
LATEST_RELEASE_URL = "https://github.com/Perfectionist1221/tavern-ledger/releases/latest"
_TIMEOUT_SECONDS = 15
MAX_SUBJECTS = 5


def _git(repo: Path, *args: str, timeout: float = _TIMEOUT_SECONDS) -> str | None:
    """The command's output, or None when it failed. Never prompts (a private remote without stored
    credentials just fails) and never raises."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "true", "LC_ALL": "C"}
    try:
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, timeout=timeout, env=env,
                              stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode("utf-8", "replace").strip() if done.returncode == 0 else None


def installed_version(repo: Path = REPO_DIR) -> str | None:
    """The release an installed package was built as; None for a git checkout (or anything else)."""
    try:
        repo = Path(repo)
        if (repo / ".git").exists():
            return None
        version = (repo / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return version if 0 < len(version) <= 80 and version.isprintable() and " " not in version else None


def latest_release(url: str = LATEST_RELEASE_URL, opener=None) -> str | None:
    """The tag of the latest release: GitHub redirects .../releases/latest to .../releases/tag/<tag>.
    None when it cannot be told (no network, no release yet)."""
    try:
        request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "bgpanel"})
        open_url = opener or (lambda req: urllib.request.urlopen(req, timeout=_TIMEOUT_SECONDS,
                                                                 context=make_ssl_context()))
        with open_url(request) as response:
            final = response.geturl()
    except Exception:
        return None
    marker = "/releases/tag/"
    tag = final.rsplit(marker, 1)[1] if marker in final else ""
    return tag if 0 < len(tag) <= 80 and tag.isprintable() and "/" not in tag and " " not in tag else None


def check(repo: Path = REPO_DIR, fetch: bool = True, latest=latest_release) -> dict | None:
    """{"behind": commits the upstream branch is ahead by, "branch": its name, "subjects": the first
    lines of the newest of them, "dirty": whether tracked files have local changes}; None when it
    cannot be told. behind is 0 when up to date. For an installed package: behind is 1 when a newer
    release is out, and "release" (the latest tag) and "installed" are given too."""
    try:
        repo = Path(repo)
        installed = installed_version(repo)
        if installed is not None:
            tag = latest() if fetch else installed
            if tag is None:
                return None
            return {"behind": int(tag != installed), "branch": "最新发布", "subjects": [], "dirty": False,
                    "release": tag, "installed": installed}
        if _git(repo, "rev-parse", "--is-inside-work-tree") != "true":
            return None
        upstream = _git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
        if not upstream:
            return None
        if fetch and _git(repo, "fetch", "--quiet") is None:
            return None
        count = _git(repo, "rev-list", "--count", "HEAD..@{u}")
        if count is None or not count.isdigit():
            return None
        subjects = _git(repo, "log", f"--max-count={MAX_SUBJECTS}", "--format=%s", "HEAD..@{u}") or ""
        dirty = _git(repo, "status", "--porcelain", "--untracked-files=no")
        return {"behind": int(count), "branch": upstream,
                "subjects": [s for s in subjects.splitlines() if s][:MAX_SUBJECTS],
                "dirty": bool(dirty)}
    except Exception:
        return None


def message(result: dict | None) -> str:
    """What to tell the person; "" when there is nothing new (or it could not be told)."""
    if not result or result.get("behind", 0) <= 0:
        return ""
    if result.get("release"):
        return (f"插件有新版本 {result['release']}（现在是 {result.get('installed', '?')}）。"
                "装了随炉石自动启动的话，下次打开炉石时会自动更新；否则重新运行一次安装命令。")
    lines = [f"插件有新版本：落后 {result['branch']} {result['behind']} 个提交。"]
    lines += [f"  · {subject}" for subject in result.get("subjects", [])]
    if result["behind"] > len(result.get("subjects", [])):
        lines.append("  · …")
    lines.append("更新方法：退出插件后运行 bash tools/update.sh，再重新启动。")
    if result.get("dirty"):
        lines.append("（本地有未提交的改动，更新脚本会先停下来让你处理。）")
    return "\n".join(lines)
