from bgpanel.tailer import Tailer, find_latest_power_log


def mk(root, name, text=""):
    d = root / name; d.mkdir(parents=True); (d / "Power.log").write_text(text, encoding="utf-8"); return d / "Power.log"


def test_no_logs(tmp_path):
    t = Tailer(tmp_path); assert t.poll() == [] and t.status == "no_logs"


def test_reads_from_start_then_only_new_lines(tmp_path):
    f = mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "a\nb\n")
    t = Tailer(tmp_path)
    assert t.poll() == ["a", "b"] and t.status == "reading"
    with f.open("a", encoding="utf-8") as h: h.write("c\nd")
    assert t.poll() == ["c"]
    with f.open("a", encoding="utf-8") as h: h.write("e\n")
    assert t.poll() == ["de"]


def test_switches_to_newer_folder(tmp_path):
    mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "old\n")
    t = Tailer(tmp_path); t.poll()
    mk(tmp_path, "Hearthstone_2026_12_03_11_00_00", "new\n")
    assert t.poll() == ["new"] and t.status == "switched"
    assert t.poll() == [] and t.status == "reading"


def test_truncation_rereads(tmp_path):
    f = mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "a\nb\nc\n")
    t = Tailer(tmp_path); t.poll()
    f.write_text("x\n", encoding="utf-8")
    assert t.poll() == ["x"] and t.status == "truncated"
    assert t.poll() == [] and t.status == "reading"


def test_invalid_bytes_do_not_raise(tmp_path):
    d = tmp_path / "Hearthstone_2026_12_03_10_00_00"; d.mkdir()
    (d / "Power.log").write_bytes(b"ok\n\xff\xfe bad\n")
    assert Tailer(tmp_path).poll()[0] == "ok"


def test_folder_without_power_log_yet(tmp_path):
    (tmp_path / "Hearthstone_2026_12_03_10_00_00").mkdir()
    assert find_latest_power_log(tmp_path) is None


def test_missing_root_gives_none(tmp_path):
    assert find_latest_power_log(tmp_path / "nope") is None


def test_keeps_reading_old_file_until_newer_folder_has_power_log(tmp_path):
    f = mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "a\n")
    t = Tailer(tmp_path); t.poll()
    (tmp_path / "Hearthstone_2026_12_03_11_00_00").mkdir()
    with f.open("a", encoding="utf-8") as h: h.write("b\n")
    assert t.poll() == ["b"] and t.status == "reading"
    mk_file = tmp_path / "Hearthstone_2026_12_03_11_00_00" / "Power.log"
    mk_file.write_text("n\n", encoding="utf-8")
    assert t.poll() == ["n"] and t.status == "switched"


def test_crlf_lines_stripped(tmp_path):
    mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "a\r\nb\r\n")
    assert Tailer(tmp_path).poll() == ["a", "b"]


def test_file_vanishing_does_not_raise_and_recovers(tmp_path):
    f = mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "a\n")
    t = Tailer(tmp_path); t.poll()
    f.unlink()
    assert t.poll() == [] and t.status == "no_logs"
    f.write_text("z\n", encoding="utf-8")
    assert t.poll() == ["z"]
    assert t.status in ("reading", "switched")


def test_reads_a_bounded_amount_per_poll(tmp_path):
    mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "aaa\nbbb\nccc\n")
    t = Tailer(tmp_path, max_read=4)
    assert [t.poll() for _ in range(4)] == [["aaa"], ["bbb"], ["ccc"], []]
    assert t.status == "reading"


def test_bounded_read_carries_partial_lines_and_long_lines(tmp_path):
    mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "abcdefgh\nij\n")
    t = Tailer(tmp_path, max_read=3)
    assert [t.poll() for _ in range(5)] == [[], [], ["abcdefgh"], ["ij"], []]


def test_bounded_read_keeps_status_semantics(tmp_path):
    mk(tmp_path, "Hearthstone_2026_12_03_10_00_00", "old\n")
    t = Tailer(tmp_path, max_read=5); t.poll()
    mk(tmp_path, "Hearthstone_2026_12_03_11_00_00", "new1\nnew2\n")
    assert t.poll() == ["new1"] and t.status == "switched"
    assert t.poll() == ["new2"] and t.status == "reading"
    t.current.write_text("x\n", encoding="utf-8")
    assert t.poll() == ["x"] and t.status == "truncated"
    assert t.poll() == [] and t.status == "reading"


def test_default_cap_is_about_four_megabytes(tmp_path):
    assert Tailer(tmp_path).max_read == 4 * 1024 * 1024



def test_behind_says_whether_unread_bytes_remain(tmp_path):
    d = tmp_path / "Hearthstone_2026_12_03_10_00_00"
    d.mkdir()
    log = d / "Power.log"
    log.write_text("".join(f"line {k}\n" for k in range(100)), encoding="utf-8")
    t = Tailer(tmp_path, max_read=200)
    assert t.behind is False                               # nothing known yet
    t.poll()
    assert t.behind is True and t.unread == log.stat().st_size - 200
    while t.behind:
        t.poll()
    assert t.poll() == [] and t.behind is False and t.unread == 0
