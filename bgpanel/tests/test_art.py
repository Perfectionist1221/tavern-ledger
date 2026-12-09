import json

from bgpanel.art import ArtCache
from bgpanel.carddb import CardDB

JPEG = b"\xff\xd8\xff\xe0" + b"x" * 100


class _Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def _cards(tmp_path, ids=("BGS_041", "BG21_HERO_000")):
    p = tmp_path / "cards.json"
    p.write_text(json.dumps([{"id": i, "name": i} for i in ids]), encoding="utf-8")
    return CardDB.from_file(p)


def _source(tmp_path, files=None):
    src = tmp_path / "src"
    src.mkdir()
    for name, body in (files or {}).items():
        (src / name).write_bytes(body)
    return src


def test_known_id_is_downloaded_once_and_cached(tmp_path):
    src = _source(tmp_path, {"BGS_041.jpg": JPEG})
    art = ArtCache(tmp_path / "art", _cards(tmp_path), base_url=src.as_uri())
    assert art.get("BGS_041") == JPEG
    assert [p.name for p in (tmp_path / "art").iterdir()] == ["BGS_041.jpg"]
    assert (tmp_path / "art" / "BGS_041.jpg").read_bytes() == JPEG
    (src / "BGS_041.jpg").unlink()
    assert art.get("BGS_041") == JPEG


def test_unknown_id_makes_no_request_and_no_file(tmp_path, monkeypatch):
    import bgpanel.art as art_mod
    src = _source(tmp_path, {"BG99_999.jpg": JPEG})
    monkeypatch.setattr(art_mod, "_open", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no request expected")))
    art = ArtCache(tmp_path / "art", _cards(tmp_path), base_url=src.as_uri())
    assert art.get("BG99_999") is None
    assert not (tmp_path / "art").exists() or list((tmp_path / "art").iterdir()) == []


def test_malformed_ids_are_rejected(tmp_path):
    cards = _cards(tmp_path, ids=("A/B", "..", "", "A" * 65, "../x", "BGS_041\n"))
    src = _source(tmp_path, {"x.jpg": JPEG})
    art = ArtCache(tmp_path / "art", cards, base_url=src.as_uri())
    for bad in ("A/B", "..", "", "A" * 65, "../x", "BGS_041\n", None, 5):
        assert art.get(bad) is None
    assert not (tmp_path / "art").exists() or list((tmp_path / "art").iterdir()) == []


def test_missing_source_is_not_retried_for_ten_minutes(tmp_path):
    src = _source(tmp_path)
    clock = _Clock()
    art = ArtCache(tmp_path / "art", _cards(tmp_path), base_url=src.as_uri(), clock=clock)
    assert art.get("BGS_041") is None
    assert not (tmp_path / "art").exists() or list((tmp_path / "art").iterdir()) == []
    (src / "BGS_041.jpg").write_bytes(JPEG)
    clock.now += 599
    assert art.get("BGS_041") is None          # still within the retry pause
    clock.now += 1
    assert art.get("BGS_041") == JPEG          # ten minutes on: tried again


def test_non_jpeg_or_oversized_body_is_a_failure(tmp_path):
    src = _source(tmp_path, {"BGS_041.jpg": b"<html>not found</html>",
                             "BG21_HERO_000.jpg": b"\xff\xd8" + b"x" * (2 * 1024 * 1024)})
    art = ArtCache(tmp_path / "art", _cards(tmp_path), base_url=src.as_uri())
    assert art.get("BGS_041") is None
    assert art.get("BG21_HERO_000") is None
    assert not (tmp_path / "art").exists() or list((tmp_path / "art").iterdir()) == []


def test_unwritable_cache_dir_returns_none(tmp_path):
    src = _source(tmp_path, {"BGS_041.jpg": JPEG})
    blocker = tmp_path / "file"
    blocker.write_text("not a directory")
    art = ArtCache(blocker / "art", _cards(tmp_path), base_url=src.as_uri())
    assert art.get("BGS_041") is None


def test_concurrent_requests_for_one_id_download_once(tmp_path, monkeypatch):
    import threading
    import time
    import bgpanel.art as art_mod
    src = _source(tmp_path, {"BGS_041.jpg": JPEG})
    real = art_mod._open
    calls = []
    gate = threading.Event()

    def slow_urlopen(*a, **k):
        calls.append(1)
        gate.wait(2)
        return real(*a, **k)

    monkeypatch.setattr(art_mod, "_open", slow_urlopen)
    art = ArtCache(tmp_path / "art", _cards(tmp_path), base_url=src.as_uri())
    results = []
    threads = [threading.Thread(target=lambda: results.append(art.get("BGS_041"))) for _ in range(5)]
    for t in threads:
        t.start()
    time.sleep(0.2)  # let every thread reach get() while the first download is held
    gate.set()
    for t in threads:
        t.join(5)
    assert results == [JPEG] * 5 and len(calls) == 1


def test_redirects_are_not_followed(tmp_path):
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            seen.append(self.path)
            if self.path.startswith("/v1/"):
                self.send_response(302)
                self.send_header("Location", "/elsewhere.jpg")
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(JPEG)))
                self.end_headers()
                self.wfile.write(JPEG)

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        clock = _Clock()
        base = f"http://127.0.0.1:{srv.server_address[1]}/v1"
        art = ArtCache(tmp_path / "art", _cards(tmp_path), base_url=base, clock=clock)
        assert art.get("BGS_041") is None
        assert seen == ["/v1/BGS_041.jpg"]                  # the redirect target was never fetched
        assert not (tmp_path / "art").exists() or list((tmp_path / "art").iterdir()) == []
        assert art.get("BGS_041") is None and len(seen) == 1  # and it is in the negative cache
    finally:
        srv.shutdown()
        srv.server_close()
