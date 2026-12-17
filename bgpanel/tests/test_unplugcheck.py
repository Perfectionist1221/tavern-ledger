"""The status-line note about an unplug helper too old for the Asia servers."""
from pathlib import Path

from bgpanel import unplugcheck

REAL_HELPER = Path(__file__).resolve().parents[2] / "tools" / "bgpanel_unplug.py"


def session(root, region):
    d = root / f"Hearthstone_2026_12_18_{region}"
    d.mkdir()
    (d / "Hearthstone.log").write_text(f"I 07:25:38.27 Region: {region}\n")
    return root


def helper(tmp_path, text):
    p = tmp_path / "bgpanel-unplug"
    p.write_bytes(text)
    return p


def check(tmp_path, region, helper_text, **kw):
    logs = tmp_path / "Logs"
    logs.mkdir()
    if region:
        session(logs, region)
    installed = helper(tmp_path, helper_text) if helper_text is not None else tmp_path / "missing"
    return unplugcheck.UnplugCheck(logs, installed=installed, script=Path("/x/tools/install_unplug.sh"), **kw)


def test_the_helper_in_this_repo_counts_as_new():
    assert not unplugcheck.helper_lacks_asia_reset(REAL_HELPER)


def test_an_old_helper_in_an_asia_game_gets_the_note(tmp_path):
    for region in ("KR", "TW", "AP"):
        sub = tmp_path / region
        sub.mkdir()
        note = check(sub, region, b"#!/usr/bin/python3\nold helper\n").note()
        assert "亚服" in note and "sudo bash '/x/tools/install_unplug.sh'" in note, region


def test_no_note_on_the_us_servers_with_a_new_helper_or_without_one(tmp_path):
    cases = [("US", b"old helper"), ("EU", b"old helper"), ("KR", REAL_HELPER.read_bytes()), ("KR", None), (None, b"old")]
    for i, (region, text) in enumerate(cases):
        sub = tmp_path / str(i)
        sub.mkdir()
        assert check(sub, region, text).note() == "", (region, text and text[:10])


def test_looked_at_again_only_once_a_minute(tmp_path):
    now = [0.0]
    c = check(tmp_path, "KR", b"old helper", clock=lambda: now[0])
    assert c.note()
    c._installed.write_bytes(REAL_HELPER.read_bytes())       # the person reinstalls
    now[0] = 30
    assert c.note()                                          # not looked at yet
    now[0] = 61
    assert c.note() == ""
