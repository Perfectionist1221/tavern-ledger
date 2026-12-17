"""tools/bgpanel_unplug.py: the parts that run without root (packets, region, which way an unplug goes)."""
import importlib.util
import os
import socket
import struct

from bgpanel import updatecheck

PATH = updatecheck.REPO_DIR / "tools" / "bgpanel_unplug.py"
spec = importlib.util.spec_from_file_location("bgpanel_unplug", PATH)
unplug = importlib.util.module_from_spec(spec)
spec.loader.exec_module(unplug)

CONN = ("10.0.0.5", 51444, "158.115.204.44", 1119)


def fold(data):
    if len(data) % 2:
        data += b"\0"
    total = sum(struct.unpack("!%dH" % (len(data) // 2), data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return total


def test_injected_packets_are_whole_ipv4_tcp_packets_with_good_checksums():
    for flags, stamp in [(0x04, None), (0x10, 1), (0x10, 1 + 2 ** 31)]:
        pkt = unplug._packet("158.115.204.44", 1119, "10.0.0.5", 51444, 0xFFFFFFFF + 7, flags, stamp=stamp)
        ip, tcp = pkt[:20], pkt[20:]
        assert ip[0] == 0x45 and struct.unpack("!H", ip[2:4])[0] == len(pkt) and ip[9] == socket.IPPROTO_TCP
        assert ip[12:16] == socket.inet_aton("158.115.204.44") and ip[16:20] == socket.inet_aton("10.0.0.5")
        assert fold(ip) == 0xFFFF                                   # the IP checksum adds up
        pseudo = ip[12:20] + struct.pack("!BBH", 0, socket.IPPROTO_TCP, len(tcp))
        assert fold(pseudo + tcp) == 0xFFFF                         # the TCP checksum adds up
        sport, dport, seq, _, off, got_flags = struct.unpack("!HHIIBB", tcp[:14])
        assert (sport, dport, seq, got_flags) == (1119, 51444, 6, flags)   # the sequence number wraps
        assert (off >> 4) * 4 == len(tcp)
        assert (b"\x01\x01\x08\x0a" in tcp) is (stamp is not None)   # the stale timestamp only on the nudge
        if stamp is not None:
            assert struct.unpack("!I", tcp[24:28])[0] == stamp


def test_the_region_is_the_first_one_near_the_top_of_the_log(tmp_path):
    log = tmp_path / "Hearthstone.log"
    log.write_text("I 05:09:10 Region: US\nchat text that says Region: KR\n")
    assert unplug.session_region(tmp_path) == "US"
    log.write_text("x\n" * unplug.REGION_LINES + "Region: KR\n")    # too far down: not the login line
    assert unplug.session_region(tmp_path) is None
    log.write_text("nothing yet\n")
    assert unplug.session_region(tmp_path) is None
    assert unplug.session_region(tmp_path / "missing") is None


def test_the_region_is_not_read_through_a_symlink_or_a_named_pipe(tmp_path):
    real = tmp_path / "elsewhere.log"
    real.write_text("Region: KR\n")
    (tmp_path / "Hearthstone.log").symlink_to(real)
    assert unplug.session_region(tmp_path) is None
    pipe_dir = tmp_path / "p"
    pipe_dir.mkdir()
    os.mkfifo(pipe_dir / "Hearthstone.log")          # nobody writes it: opening it must not block
    assert unplug.session_region(pipe_dir) is None


class Calls:
    def __init__(self, monkeypatch, region, utun_ok):
        self.events = []
        monkeypatch.setattr(unplug.os, "geteuid", lambda: 0)
        monkeypatch.setattr(unplug, "locate", lambda: (CONN, 4242))
        monkeypatch.setattr(unplug, "newest_log_dir", lambda: None if region is None else "DIR")
        monkeypatch.setattr(unplug, "session_region", lambda d: region)
        monkeypatch.setattr(unplug, "reset_via_utun", lambda conn, pid: self.events.append("utun") or utun_ok)
        events = self.events

        class FakeFirewall:
            def engage(self, conn):
                events.append("pf")
                return True

            def kill_state(self, conn):
                pass

            def hits(self):
                return 1

            def cleanup(self):
                pass

        monkeypatch.setattr(unplug, "Firewall", FakeFirewall)
        monkeypatch.setattr(unplug, "nudge", lambda conn: True)
        monkeypatch.setattr(unplug, "connections", lambda pid: [])     # the connection is gone at once
        monkeypatch.setattr(unplug.atexit, "register", lambda f: None)
        monkeypatch.setattr(unplug.signal, "signal", lambda *a: None)


def test_us_servers_unplug_the_way_they_always_did(monkeypatch, capsys):
    c = Calls(monkeypatch, "US", utun_ok=True)
    assert unplug.main(["x"]) == 0
    assert c.events == ["pf"]                                  # the virtual interface is never touched
    assert "已拔线" in capsys.readouterr().out


def test_asia_servers_reset_through_the_virtual_interface_first(monkeypatch, capsys):
    for region in ("KR", "TW", "AP"):
        c = Calls(monkeypatch, region, utun_ok=True)
        assert unplug.main(["x"]) == 0
        assert c.events == ["utun"], region
        assert "已拔线" in capsys.readouterr().out


def test_asia_falls_back_to_the_firewall_when_the_reset_did_not_take(monkeypatch):
    c = Calls(monkeypatch, "KR", utun_ok=False)
    assert unplug.main(["x"]) == 0
    assert c.events == ["utun", "pf"]


def test_the_two_nudge_stamps_are_half_the_ring_apart_so_one_is_always_older():
    a, b = unplug.STALE_STAMPS
    for recent in [0, 2, 5, 2 ** 31, 2 ** 31 + 3, 2 ** 32 - 1, 123456789, 3000000000]:
        older = [s for s in (a, b) if 0 < ((recent - s) & 0xFFFFFFFF) < 2 ** 31]
        assert older, recent


def test_without_a_log_folder_it_unplugs_the_old_way(monkeypatch):
    c = Calls(monkeypatch, None, utun_ok=True)
    assert unplug.main(["x"]) == 0
    assert c.events == ["pf"]


def test_an_unexpected_error_in_the_reset_falls_back_to_the_firewall(monkeypatch):
    c = Calls(monkeypatch, "KR", utun_ok=True)

    def boom(conn, pid):
        c.events.append("utun")
        raise RuntimeError("x")

    monkeypatch.setattr(unplug, "reset_via_utun", boom)
    assert unplug.main(["x"]) == 0
    assert c.events == ["utun", "pf"]


# --- reading the sequence number from tcpdump -S output, the way reset_via_utun does ---

LOCAL = b"06:58:16.865880 IP 10.0.0.5.51444 > 158.115.204.44.1119: Flags [.], ack %d, win 2048, length 0\n"


def pipe_with(*chunks):
    r, w = os.pipe()
    for c in chunks:
        os.write(w, c)
    return r, w


def test_latest_ack_reads_the_newest_local_ack():
    r, w = pipe_with(LOCAL % 100, b"some line tcpdump printed without an ack\n", LOCAL % 250)
    try:
        assert unplug.latest_ack(unplug._Lines(r), unplug.time.monotonic() + 0.5) == 250
    finally:
        os.close(r)
        os.close(w)


def test_latest_ack_waits_for_a_whole_line_and_gives_up_on_time():
    r, w = pipe_with(b"06:58:16.865880 IP 10.0.0.5.51444 > 158.115.204.44.1119: Flags [.], ack 77")
    try:
        lines = unplug._Lines(r)
        t = unplug.time.monotonic()
        assert unplug.latest_ack(lines, t + 0.2) is None                 # half a line is not enough
        assert unplug.time.monotonic() - t < 0.5                          # and it does not wait past its time
        os.write(w, b", win 2048, length 0\n")
        assert unplug.latest_ack(lines, unplug.time.monotonic() + 0.2) == 77   # the rest arrives: the whole line counts
    finally:
        os.close(r)
        os.close(w)


def test_a_line_without_an_ack_does_not_end_the_wait():
    r, w = pipe_with(b"garbage\n", LOCAL % 9)
    try:
        assert unplug.latest_ack(unplug._Lines(r), unplug.time.monotonic() + 0.5) == 9
    finally:
        os.close(r)
        os.close(w)


class FakeTcpdump:
    """Stands in for tcpdump: says it is listening, then prints one local ACK line per nudge pair."""

    def __init__(self, acks):
        self.acks = list(acks)
        self.out_r, self.out_w = os.pipe()
        self.err_r, self.err_w = os.pipe()
        os.write(self.err_w, b"tcpdump: listening on en0\n")
        self.stdout = os.fdopen(self.out_r, "rb", buffering=0)
        self.stderr = os.fdopen(self.err_r, "rb", buffering=0)
        self.killed = False

    def answer(self):
        if self.acks:
            a = self.acks.pop(0)
            if a is not None:
                os.write(self.out_w, LOCAL % a)

    def kill(self):
        self.killed = True

    def wait(self):
        for fd in (self.out_w, self.err_w):
            os.close(fd)
        self.stdout.close()
        self.stderr.close()


def fake_reset(monkeypatch, acks, gone_after, listed=True):
    """Runs reset_via_utun against fakes. gone_after: the RST sequence numbers that make the connection go."""
    dump = FakeTcpdump(acks)
    sent, state = [], {"gone": False}

    class FakeUtun:
        def open(self):
            return True

        def send(self, pkt):
            seq, flags = struct.unpack("!I", pkt[24:28])[0], pkt[33]
            sent.append((flags, seq))
            if flags == 0x10 and sum(1 for f, _ in sent if f == 0x10) % 2 == 0:
                dump.answer()                       # the kernel answers a nudge pair with one ACK
            if flags == 0x04 and seq in gone_after:
                state["gone"] = True
            return True

        def close(self):
            pass

    monkeypatch.setattr(unplug, "Utun", FakeUtun)
    monkeypatch.setattr(unplug.subprocess, "Popen", lambda *a, **k: dump)
    monkeypatch.setattr(unplug, "run", lambda args, **k: (0, "   interface: en0\n", ""))
    monkeypatch.setattr(unplug, "_still_listed", lambda conn, pid: None if not listed else not state["gone"])
    return unplug.reset_via_utun(CONN, 4242), sent, dump


def test_the_reset_uses_the_ack_the_machine_sent(monkeypatch):
    ok, sent, dump = fake_reset(monkeypatch, [5000], gone_after={5000})
    assert ok and dump.killed
    assert [s for f, s in sent if f == 0x04] == [5000]


def test_a_reset_that_missed_is_retried_with_the_new_number(monkeypatch):
    ok, sent, _ = fake_reset(monkeypatch, [5000, 5600], gone_after={5600})   # the connection moved on once
    assert ok
    assert [s for f, s in sent if f == 0x04] == [5000, 5600]


def test_no_answer_to_the_nudges_gives_up_after_the_last_round(monkeypatch):
    ok, sent, dump = fake_reset(monkeypatch, [None, None, None], gone_after=set())
    assert not ok and dump.killed
    assert not [s for f, s in sent if f == 0x04]
    assert sum(1 for f, _ in sent if f == 0x10) == 2 * unplug.UTUN_ROUNDS


def test_a_failed_lsof_is_not_taken_as_disconnected(monkeypatch):
    ok, _, _ = fake_reset(monkeypatch, [5000, 5000, 5000], gone_after={5000}, listed=False)
    assert not ok
