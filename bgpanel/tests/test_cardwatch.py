import json

from bgpanel import cardwatch


def _card(card_id, text, attack=2, health=3, tier=1, name="牌"):
    return ({"id": card_id, "text": text, "attack": attack, "health": health, "techLevel": tier},
            {"id": card_id, "name": name, "text": text.replace("Gain", "获得")})


def _files(tmp_path, cards):
    en, zh, pool = tmp_path / "en.json", tmp_path / "zh.json", tmp_path / "pool.json"
    en.write_text(json.dumps([c[0] for c in cards]), encoding="utf-8")
    zh.write_text(json.dumps([c[1] for c in cards], ensure_ascii=False), encoding="utf-8")
    pool.write_text(json.dumps({"cards": [{"id": c[0]["id"]} for c in cards]}), encoding="utf-8")
    return ["--snapshot", str(tmp_path / "snap.json"), "--en", str(en), "--zh", str(zh), "--pool", str(pool)]


def test_normalize_drops_markup_and_layout_only():
    assert cardwatch.normalize("[x]<b>Deathrattle:</b> Gain\n+2/+1.  ") == "Deathrattle: Gain +2/+1."
    assert cardwatch.normalize("Gain +2/+1.") != cardwatch.normalize("Gain +1/+1.")
    assert cardwatch.normalize(None) == ""


def test_a_changed_number_in_the_text_is_found_and_a_new_layout_is_not(tmp_path):
    args = _files(tmp_path, [_card("A", "<b>Gain</b> +2/+1."), _card("B", "Gain +5.")])
    assert cardwatch.main(args + ["--init"]) == 0
    assert cardwatch.main(args) == 0                              # nothing changed
    args = _files(tmp_path, [_card("A", "[x]<b>Gain</b>\n+1/+1."), _card("B", "<i>Gain</i> +5.")])
    found = cardwatch.changed_cards(tmp_path / "snap.json", tmp_path / "en.json", tmp_path / "zh.json")
    assert [(c["id"], c["fields"]) for c in found] == [("A", ["text"])]
    assert found[0]["old"]["text"] == "Gain +2/+1." and found[0]["new"]["text"] == "Gain +1/+1."
    assert cardwatch.main(args) == 1


def test_changed_stats_and_tier_are_found(tmp_path):
    args = _files(tmp_path, [_card("A", "x"), _card("B", "y"), _card("C", "z")])
    cardwatch.main(args + ["--init"])
    _files(tmp_path, [_card("A", "x", attack=3), _card("B", "y", tier=2), _card("C", "z", health=3)])
    found = cardwatch.changed_cards(tmp_path / "snap.json", tmp_path / "en.json", tmp_path / "zh.json")
    assert [(c["id"], c["fields"]) for c in found] == [("A", ["attack"]), ("B", ["tier"])]


def test_accept_takes_the_new_text_for_the_named_cards_only(tmp_path, capsys):
    args = _files(tmp_path, [_card("A", "Gain +2."), _card("B", "Gain +5.")])
    cardwatch.main(args + ["--init"])
    args = _files(tmp_path, [_card("A", "Gain +1."), _card("B", "Gain +6.")])
    assert cardwatch.main(args + ["--accept", "A", "ZZ"]) == 0
    assert "ZZ：卡面没有变化" in capsys.readouterr().out
    found = cardwatch.changed_cards(tmp_path / "snap.json", tmp_path / "en.json", tmp_path / "zh.json")
    assert [c["id"] for c in found] == ["B"]
    assert cardwatch.main(args + ["--accept-all"]) == 0 and cardwatch.main(args) == 0


def test_cards_gone_from_the_data_or_new_in_it_are_not_changes(tmp_path):
    args = _files(tmp_path, [_card("A", "x"), _card("B", "y")])
    cardwatch.main(args + ["--init"])
    _files(tmp_path, [_card("A", "x"), _card("NEW", "n")])
    assert cardwatch.changed_cards(tmp_path / "snap.json", tmp_path / "en.json", tmp_path / "zh.json") == []


def test_missing_or_broken_files_give_no_changes_and_never_raise(tmp_path):
    missing = tmp_path / "nope.json"
    assert cardwatch.changed_cards(missing, missing, missing) == []
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert cardwatch.changed_cards(bad, bad, bad) == []
    bad.write_text(json.dumps({"cards": {"A": "x", "B": {"text": "t"}}}), encoding="utf-8")
    assert cardwatch.changed_cards(bad, missing, missing) == []
    assert cardwatch.main(["--snapshot", str(missing), "--en", str(missing)]) == 2


def test_the_description_shows_old_and_new(tmp_path):
    args = _files(tmp_path, [_card("A", "Gain +2.", name="鲜血勇士")])
    cardwatch.main(args + ["--init"])
    _files(tmp_path, [_card("A", "Gain +1.", attack=9, name="鲜血勇士")])
    change = cardwatch.changed_cards(tmp_path / "snap.json", tmp_path / "en.json", tmp_path / "zh.json")[0]
    text = cardwatch.describe(change)
    assert "鲜血勇士" in text and "攻击力：2 → 9" in text and "获得 +2." in text and "获得 +1." in text


def test_the_repo_snapshot_is_readable_and_covers_the_pool():
    snapshot = cardwatch.load_snapshot()
    pool = cardwatch._pool_ids(cardwatch.POOL_PATH)
    assert len(snapshot) > 1500 and set(snapshot) <= set(pool)
    assert all(set(cardwatch.FIELDS) <= set(entry) for entry in snapshot.values())
