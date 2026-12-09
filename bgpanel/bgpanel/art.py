"""Card art from HearthstoneJSON, downloaded once per card and cached on disk."""
import os
import re
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from bgpanel.carddb import CardDB, make_ssl_context

DEFAULT_DIR = Path.home() / "Library/Application Support/bgpanel/art"
DEFAULT_BASE_URL = "https://art.hearthstonejson.com/v1/256x"
CARD_ID = re.compile(r"[A-Za-z0-9_]{1,64}")
RETRY_SECONDS = 600
MAX_BYTES = 2 * 1024 * 1024
_TIMEOUT_SECONDS = 10
_JPEG_MAGIC = b"\xff\xd8"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is a failed download: the art must come from the configured host only."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # the 3xx then surfaces as an HTTPError


def _open(request: urllib.request.Request, timeout: float):
    """Open a URL without following redirects (file:// works too)."""
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=make_ssl_context()), _NoRedirect)
    return opener.open(request, timeout=timeout)


def _is_jpeg(body: bytes) -> bool:
    return len(body) <= MAX_BYTES and body.startswith(_JPEG_MAGIC)


class ArtCache:
    def __init__(self, cache_dir: Path, cards: CardDB, *, base_url: str = DEFAULT_BASE_URL,
                 clock=time.monotonic):
        self._dir = Path(cache_dir)
        self._cards = cards
        self._base_url = base_url.rstrip("/")
        self._clock = clock
        self._guard = threading.Lock()                # protects the two dicts below only
        self._locks: dict[str, threading.Lock] = {}   # one per card id: a download happens once
        self._failed_at: dict[str, float] = {}

    def get(self, card_id: str) -> bytes | None:
        """JPEG bytes of the card's art, or None (unknown id, download failed lately, ...). Never raises."""
        try:
            if not isinstance(card_id, str) or not CARD_ID.fullmatch(card_id) or not self._cards.has(card_id):
                return None
            with self._guard:
                lock = self._locks.setdefault(card_id, threading.Lock())
            with lock:
                return self._get(card_id)
        except Exception:
            return None

    def _get(self, card_id: str) -> bytes | None:
        path = self._dir / f"{card_id}.jpg"
        try:
            body = path.read_bytes()
            if _is_jpeg(body):
                return body
        except OSError:
            pass  # not cached yet
        with self._guard:
            failed_at = self._failed_at.get(card_id)
        if failed_at is not None and self._clock() - failed_at < RETRY_SECONDS:
            return None
        body = self._download(card_id, path)
        with self._guard:
            if body is None:
                self._failed_at[card_id] = self._clock()
            else:
                self._failed_at.pop(card_id, None)
        return body

    def _download(self, card_id: str, path: Path) -> bytes | None:
        tmp_name = None
        try:
            request = urllib.request.Request(f"{self._base_url}/{card_id}.jpg", headers={"User-Agent": "bgpanel"})
            with _open(request, _TIMEOUT_SECONDS) as resp:
                body = resp.read(MAX_BYTES + 1)
            if not _is_jpeg(body):
                return None
            self._dir.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=self._dir, suffix=".tmp")
            with os.fdopen(fd, "wb") as f:
                f.write(body)
            os.replace(tmp_name, path)
            tmp_name = None
            return body
        except Exception:
            return None
        finally:
            if tmp_name:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
