"""Says when the installed unplug helper is too old for the region being played.

The helper (tools/bgpanel_unplug.py) is installed with administrator rights, apart from the rest, and the
automatic update does not replace it. A newer helper only matters to someone who plays where the old one
falls short: on the Asia servers the old one waits a dozen seconds for the connection to time out, the new
one resets it at once. So the note shows only in an Asia game, only when an old helper is installed.
"""
import time
from pathlib import Path

from bgpanel import ratings, updatecheck

INSTALLED = Path("/usr/local/libexec/bgpanel-unplug")
ASIA_MARK = b"reset_via_utun"          # present in every helper that unplugs the Asia servers at once
ASIA = ("AP",)                          # ratings.read_region already maps KR and TW to AP
RECHECK_SECONDS = 60
_MAX_BYTES = 1 << 20


def helper_lacks_asia_reset(installed: Path = INSTALLED) -> bool:
    """True when a helper is installed and it is one from before the Asia reset. No helper: False."""
    try:
        with open(installed, "rb") as fh:
            return ASIA_MARK not in fh.read(_MAX_BYTES)
    except OSError:
        return False


def note_text(script: Path) -> str:
    return f"亚服拔线要更新一次才会快：退出炉石后在终端运行 sudo bash '{script}'"


class UnplugCheck:
    """The note for the status line, or "": looked at again at most once a minute."""

    def __init__(self, logs_root: Path, installed: Path = INSTALLED,
                 script: Path = updatecheck.REPO_DIR / "tools" / "install_unplug.sh", clock=time.monotonic):
        self._logs, self._installed, self._script, self._clock = Path(logs_root), installed, script, clock
        self._checked_at: float | None = None
        self._note = ""

    def note(self) -> str:
        now = self._clock()
        if self._checked_at is None or now - self._checked_at >= RECHECK_SECONDS:
            self._checked_at = now
            asia = ratings.read_region(self._logs) in ASIA
            self._note = note_text(self._script) if asia and helper_lacks_asia_reset(self._installed) else ""
        return self._note
