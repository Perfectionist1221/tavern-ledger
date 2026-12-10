"""logkeep: raw logs are kept for the newest games of each mode only; every .json stays."""
import json

from bgpanel import logkeep
from bgpanel.server import App
from bgpanel.carddb import CardDB

SOLO_LINE = "D 20:49:55.4349440 GameState.DebugPrintGame() - GameType=GT_BATTLEGROUNDS\n"
DUO_LINE = "D 17:00:50.0634250 GameState.DebugPrintGame() - GameType=GT_BATTLEGROUNDS_DUO\n"


def game(folder, n, mode=None, head=SOLO_LINE, log=True):
    name = f"202612{n:02d}-000000_game1"
    (folder / f"{name}.json").write_text(json.dumps({"mode": mode} if mode else {}), encoding="utf-8")
    if log:
        (folder / f"{name}.log").write_text("first line\n" + head, encoding="utf-8")
    return name


def logs(folder):
    return sorted(p.stem for p in folder.glob("*.log"))


def test_the_newest_of_each_mode_keep_their_logs_and_every_json_stays(tmp_path):
    solo = [game(tmp_path, n, "solo") for n in range(1, 6)]
    duo = [game(tmp_path, n, "duo") for n in range(6, 10)]
    deleted = logkeep.prune(tmp_path, keep=2)
    assert logs(tmp_path) == sorted(solo[-2:] + duo[-2:])
    assert sorted(p.stem for p in deleted) == sorted(solo[:-2] + duo[:-2])
    assert len(list(tmp_path.glob("*.json"))) == 9
    assert logkeep.prune(tmp_path, keep=2) == []                      # nothing more to do


def test_a_game_without_a_recorded_mode_is_told_by_its_log(tmp_path):
    old_duo = [game(tmp_path, n, None, DUO_LINE) for n in (1, 2)]
    old_solo = [game(tmp_path, n, None, SOLO_LINE) for n in (3, 4)]
    unknown = game(tmp_path, 5, None, "no game type here\n")           # counted as solo
    logkeep.prune(tmp_path, keep=1)
    assert logs(tmp_path) == sorted([old_duo[1], unknown])
    assert old_solo[1] not in logs(tmp_path)


def test_games_whose_log_is_already_gone_do_not_use_up_a_place(tmp_path):
    game(tmp_path, 9, "solo", log=False)
    game(tmp_path, 8, "solo", log=False)
    kept = [game(tmp_path, n, "solo") for n in (1, 2)]
    assert logkeep.prune(tmp_path, keep=2) == [] and logs(tmp_path) == sorted(kept)


def test_only_logs_with_a_json_beside_them_are_touched_and_nothing_is_raised(tmp_path):
    (tmp_path / "notes.log").write_text("mine\n", encoding="utf-8")
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "broken.log").write_text(SOLO_LINE, encoding="utf-8")
    for n in range(1, 4):
        game(tmp_path, n, "solo")
    logkeep.prune(tmp_path, keep=1)
    assert (tmp_path / "notes.log").exists()
    assert logkeep.prune(tmp_path / "missing") == []
    assert logkeep.KEEP_PER_MODE == 20


def test_the_app_prunes_at_startup_and_forgets_the_logs_it_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(logkeep, "KEEP_PER_MODE", 1)
    monkeypatch.setattr(logkeep.prune, "__defaults__", (1,))
    archive = tmp_path / "games"
    archive.mkdir()
    for n in (1, 2):
        name = game(archive, n, "solo")
        (archive / f"{name}.json").write_text(json.dumps({"mode": "solo", "source_digest": f"d{n}", "source_lines": 5}),
                                              encoding="utf-8")
    app = App(tmp_path / "Logs", archive, CardDB({}))
    assert logs(archive) == ["20261202-000000_game1"]
    by_digest = app._by_digest
    assert by_digest["d1"].log_path is None and by_digest["d1"].json_path is not None
    assert by_digest["d2"].log_path is not None
    app._append_log(by_digest["d1"], "late line")                      # a removed log is not brought back
    assert logs(archive) == ["20261202-000000_game1"]
