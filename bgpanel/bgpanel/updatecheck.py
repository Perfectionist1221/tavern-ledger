"""Says at startup when the copy of bgpanel being run is behind its git remote.

bgpanel is run from a git checkout. This asks the checkout's remote whether the branch has new
commits (`git fetch`, nothing else: no file is changed) and reports how many; updating is left to
the person, with tools/update.sh. Not a checkout, no upstream branch, no network, no git: no report.
"""
import os
import subprocess
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]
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


def check(repo: Path = REPO_DIR, fetch: bool = True) -> dict | None:
    """{"behind": commits the upstream branch is ahead by, "branch": its name, "subjects": the first
    lines of the newest of them, "dirty": whether tracked files have local changes}; None when it
    cannot be told. behind is 0 when up to date."""
    try:
        repo = Path(repo)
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
    lines = [f"插件有新版本：落后 {result['branch']} {result['behind']} 个提交。"]
    lines += [f"  · {subject}" for subject in result.get("subjects", [])]
    if result["behind"] > len(result.get("subjects", [])):
        lines.append("  · …")
    lines.append("更新方法：退出插件后运行 bash tools/update.sh，再重新启动。")
    if result.get("dirty"):
        lines.append("（本地有未提交的改动，更新脚本会先停下来让你处理。）")
    return "\n".join(lines)
