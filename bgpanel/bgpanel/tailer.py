"""Find the newest Hearthstone Power.log and return newly appended lines."""
from pathlib import Path

MAX_READ_BYTES = 4 * 1024 * 1024


def find_latest_power_log(logs_root: Path) -> Path | None:
    """Power.log of the newest (by name) Hearthstone_* folder, or None."""
    try:
        folders = sorted(
            (p for p in Path(logs_root).glob("Hearthstone_*") if p.is_dir()),
            key=lambda p: p.name,
        )
    except OSError:
        return None
    if not folders:
        return None
    log = folders[-1] / "Power.log"
    return log if log.is_file() else None


class Tailer:
    """Incremental reader. `status` describes the most recent poll() only.

    Each poll reads at most `max_read` bytes, so a large existing log is taken in over
    several polls instead of all at once.
    """

    def __init__(self, logs_root: Path, max_read: int = MAX_READ_BYTES):
        self.logs_root = Path(logs_root)
        self.max_read = max_read
        self.current: Path | None = None
        self.status = "no_logs"
        self.unread = 0      # bytes the last poll left unread
        self.behind = False  # unread > 0: the last poll returned old content, not live lines
        self._offset = 0
        self._partial = b""

    def poll(self) -> list[str]:
        latest = find_latest_power_log(self.logs_root)
        status = "reading"
        if latest is not None and latest != self.current:
            if self.current is not None:
                status = "switched"
            self.current = latest
            self._offset = 0
            self._partial = b""
        if self.current is None:
            self.status = "no_logs"
            return []
        try:
            size = self.current.stat().st_size
            if size < self._offset:
                status = "truncated"
                self._offset = 0
                self._partial = b""
            with self.current.open("rb") as f:
                f.seek(self._offset)
                data = f.read(self.max_read)
        except OSError:
            if self.current.exists():
                # Transient error (e.g. permissions): keep position, retry next poll.
                self.status = "reading"
                return []
            # File vanished: report no_logs and re-detect on a later poll.
            self.current = None
            self._offset = 0
            self._partial = b""
            self.status = "no_logs"
            self.unread = 0
            self.behind = False
            return []
        self.status = status
        self._offset += len(data)
        self.unread = max(0, size - self._offset)
        self.behind = self.unread > 0
        buf = self._partial + data
        *complete, self._partial = buf.split(b"\n")
        return [
            line.decode("utf-8", errors="replace").rstrip("\r") for line in complete
        ]
