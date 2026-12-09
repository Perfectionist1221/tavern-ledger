import json
import pytest
from bgpanel.layout import DEFAULT_LAYOUT, load_layout


def test_missing_file_gives_defaults(tmp_path):
    assert load_layout(tmp_path / "nope.json") == DEFAULT_LAYOUT


def test_file_overrides_only_given_keys(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"slot_x": 0.2}), encoding="utf-8")
    out = load_layout(p)
    assert out == {**DEFAULT_LAYOUT, "slot_x": 0.2, "duo_slot_x": 0.2}   # the duo column follows the solo one


def test_returned_layout_is_a_copy(tmp_path):
    out = load_layout(tmp_path / "nope.json")
    out["slot_x"] = 0.9
    assert DEFAULT_LAYOUT["slot_x"] == 0.137


def test_file_is_reread_on_every_call(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"card_w": 0.25}), encoding="utf-8")
    assert load_layout(p)["card_w"] == 0.25
    p.write_text(json.dumps({"card_w": 0.4}), encoding="utf-8")
    assert load_layout(p)["card_w"] == 0.4


def test_broken_json_gives_defaults(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text("{not json", encoding="utf-8")
    assert load_layout(p) == DEFAULT_LAYOUT


def test_top_level_list_gives_defaults(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps([0.1, 0.2]), encoding="utf-8")
    assert load_layout(p) == DEFAULT_LAYOUT


def test_bad_values_fall_back_key_by_key(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({
        "slot_x": "0.2",          # string
        "first_slot_y": 1.5,      # above 1
        "slot_step_y": -0.01,     # below 0
        "slot_w": True,           # bool is not a number here
        "slot_h": None,
        "card_x": 0.5,            # valid: kept
        "unknown": 0.3,           # not a layout key: ignored
    }), encoding="utf-8")
    assert load_layout(p) == {**DEFAULT_LAYOUT, "card_x": 0.5}


def test_unreadable_path_gives_defaults(tmp_path):
    assert load_layout(tmp_path) == DEFAULT_LAYOUT   # a directory, not a file


def test_odds_bar_position_defaults_and_validation(tmp_path):
    assert DEFAULT_LAYOUT["odds_x"] == 0.5 and DEFAULT_LAYOUT["odds_y"] == 0.085
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"odds_x": 0.4, "odds_y": 1.5}), encoding="utf-8")
    out = load_layout(p)
    assert out["odds_x"] == 0.4 and out["odds_y"] == 0.085


def test_hero_picks_bar_position_has_a_default_and_can_be_set(tmp_path):
    assert DEFAULT_LAYOUT["picks_y"] == 0.02
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"picks_y": 0.1}), encoding="utf-8")
    assert load_layout(p)["picks_y"] == 0.1


def test_hero_pick_tag_positions_have_defaults_and_can_be_set(tmp_path):
    assert {k: DEFAULT_LAYOUT[k] for k in ("pick_first_x", "pick_step_x", "pick_y", "pick_w")} == \
        {"pick_first_x": 0.245, "pick_step_x": 0.17, "pick_y": 0.20, "pick_w": 0.15}
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"pick_first_x": 0.3, "pick_step_x": 2, "pick_y": 0.25}), encoding="utf-8")
    out = load_layout(p)
    assert out["pick_first_x"] == 0.3 and out["pick_step_x"] == 0.17 and out["pick_y"] == 0.25


def test_the_overlay_page_has_the_same_defaults():
    import re
    from pathlib import Path
    page = (Path(__file__).resolve().parent.parent / "web" / "overlay.html").read_text(encoding="utf-8")
    block = re.search(r"var DEFAULT_LAYOUT = \{(.*?)\};", page, re.S).group(1)
    js = {k: float(v) for k, v in re.findall(r"(\w+):\s*([\d.]+)", block)}
    assert js == {k: float(v) for k, v in DEFAULT_LAYOUT.items()}


# ---- duos leaderboard: four teams of two portraits, a gap between teams ----

def test_duo_keys_have_defaults_derived_from_the_solo_calibration_and_hdt_gaps():
    # Solo calibration on the user's screen: first centre 0.231, step 0.0819. HDT takes 13.7 % of the eight
    # portraits' height as the three gaps between teams and shares the rest among the eight portraits.
    step, first = 0.0819, 0.231
    total = 8 * step
    gap = 0.137 * total / 3
    portrait = (total - 3 * gap) / 8
    top = first - step / 2
    assert DEFAULT_LAYOUT["duo_first_slot_y"] == pytest.approx(top + portrait / 2, abs=5e-4)
    assert DEFAULT_LAYOUT["duo_pair_step_y"] == pytest.approx(portrait, abs=5e-4)
    assert DEFAULT_LAYOUT["duo_team_step_y"] == pytest.approx(2 * portrait + gap, abs=5e-4)
    assert DEFAULT_LAYOUT["duo_slot_h"] < DEFAULT_LAYOUT["duo_pair_step_y"]   # the two boxes of a team never overlap
    assert DEFAULT_LAYOUT["duo_slot_x"] == DEFAULT_LAYOUT["slot_x"]
    assert DEFAULT_LAYOUT["duo_slot_w"] == DEFAULT_LAYOUT["slot_w"]
    assert DEFAULT_LAYOUT["duo_swap_in_team"] == 0


def test_duo_x_and_width_follow_the_solo_values_unless_set(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"slot_x": 0.126, "slot_w": 0.065, "slot_h": 0.08}), encoding="utf-8")
    out = load_layout(p)
    assert out["duo_slot_x"] == 0.126 and out["duo_slot_w"] == 0.065
    assert out["duo_slot_h"] == DEFAULT_LAYOUT["duo_slot_h"]      # the duo portraits are smaller: its own value
    p.write_text(json.dumps({"slot_x": 0.126, "duo_slot_x": 0.13, "duo_slot_w": 2}), encoding="utf-8")
    out = load_layout(p)
    assert out["duo_slot_x"] == 0.13 and out["duo_slot_w"] == DEFAULT_LAYOUT["slot_w"]


def test_duo_keys_can_be_set(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"duo_first_slot_y": 0.25, "duo_pair_step_y": 0.07, "duo_team_step_y": 0.17,
                             "duo_slot_h": 0.06, "duo_swap_in_team": 1}), encoding="utf-8")
    out = load_layout(p)
    assert (out["duo_first_slot_y"], out["duo_pair_step_y"], out["duo_team_step_y"], out["duo_slot_h"],
            out["duo_swap_in_team"]) == (0.25, 0.07, 0.17, 0.06, 1)


def test_the_team_order_switch_also_takes_true_or_false(tmp_path):
    p = tmp_path / "layout.json"
    p.write_text(json.dumps({"duo_swap_in_team": True, "slot_w": True}), encoding="utf-8")
    out = load_layout(p)
    assert out["duo_swap_in_team"] == 1 and out["slot_w"] == DEFAULT_LAYOUT["slot_w"]   # only the switch
    p.write_text(json.dumps({"duo_swap_in_team": False}), encoding="utf-8")
    assert load_layout(p)["duo_swap_in_team"] == 0
