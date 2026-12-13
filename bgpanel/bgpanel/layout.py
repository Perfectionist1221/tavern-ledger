"""Where the game draws the leaderboard portraits, as fractions of the screen; user-adjustable."""
import json
from pathlib import Path

DEFAULT_LAYOUT = {
    "slot_x": 0.137,        # 头像中心的横坐标，占屏幕宽度的比例
    "first_slot_y": 0.215,  # 第一个头像中心的纵坐标，占屏幕高度的比例
    "slot_step_y": 0.0865,  # 相邻头像中心的纵向间距，占屏幕高度的比例
    "slot_w": 0.045,        # 判定框宽，占屏幕宽度的比例
    "slot_h": 0.078,        # 判定框高，占屏幕高度的比例
    "card_x": 0.36,         # 信息卡左边缘，占屏幕宽度的比例
    "card_w": 0.30,         # 信息卡宽度，占屏幕宽度的比例
    "odds_x": 0.5,          # 战斗胜率横栏中心的横坐标，占屏幕宽度的比例
    "odds_y": 0.085,        # 战斗胜率横栏顶边的纵坐标，占屏幕高度的比例
    "card_y": 0.01,         # 信息卡顶边的纵坐标（固定在屏幕顶部），占屏幕高度的比例
    "picks_y": 0.02,        # 时空扭曲数据横栏顶边的纵坐标（水平居中），占屏幕高度的比例
    "pick_first_x": 0.245,  # 选英雄时第一个英雄中心的横坐标，占屏幕宽度的比例
    "pick_step_x": 0.17,    # 相邻候选英雄中心的横向间距，占屏幕宽度的比例
    "pick_y": 0.20,         # 英雄数据标签底边的纵坐标（英雄头顶），占屏幕高度的比例
    "pick_w": 0.15,         # 英雄数据标签的最大宽度，占屏幕宽度的比例
    "unplug_x": 0.945,      # 拔线圆形按钮中心的横坐标（只在战斗阶段出现，默认在右上角），占屏幕宽度的比例
    "unplug_y": 0.115,      # 拔线圆形按钮中心的纵坐标，占屏幕高度的比例
    "comps_y": 0.2,         # 阵容表（屏幕右边）顶边的纵坐标，占屏幕高度的比例
    # 双打排行栏：4 队、每队上下两个头像，队与队之间有空隙。第 t 队（从 0 数）第 m 个头像（0 上 1 下）的中心纵坐标是
    # duo_first_slot_y + t * duo_team_step_y + m * duo_pair_step_y。默认值是估算：按单人标定（第一个中心 0.231、
    # 间距 0.0819）得出排行栏总高 8 × 0.0819，仿 HDT 从中扣出 13.7% 作为 3 段队间空隙，其余平分给 8 个头像。
    "duo_first_slot_y": 0.2254,  # 双打第一个头像（第 1 队上）中心的纵坐标，占屏幕高度的比例
    "duo_pair_step_y": 0.0707,   # 同队上下两个头像中心的纵向间距，占屏幕高度的比例
    "duo_team_step_y": 0.1713,   # 相邻两队对应头像中心的纵向间距（含队间空隙），占屏幕高度的比例
    "duo_slot_x": 0.137,    # 双打头像中心的横坐标，占屏幕宽度的比例；layout.json 没写时沿用 slot_x
    "duo_slot_w": 0.045,    # 双打判定框宽，占屏幕宽度的比例；layout.json 没写时沿用 slot_w
    "duo_slot_h": 0.065,    # 双打判定框高，占屏幕高度的比例；要小于 duo_pair_step_y，免得同队两个框重叠
    "duo_swap_in_team": 0,  # 队内顺序：0 为下一场先上场的在上，1 为后上场的在上（也可写 false 或 true）
}
# Duo keys that, when layout.json does not set them, take the solo value as resolved (the portraits stand in the
# same column and are as wide in both modes).
_DUO_FALLBACK = {"duo_slot_x": "slot_x", "duo_slot_w": "slot_w"}
# Switches: layout.json may give true or false, taken as 1 or 0.
_SWITCHES = {"duo_swap_in_team"}
DEFAULT_PATH = Path.home() / "Library/Application Support/bgpanel/layout.json"


def _valid(value) -> bool:
    return type(value) in (int, float) and 0 <= value <= 1


def load_layout(path: Path = DEFAULT_PATH) -> dict:
    """The full layout: valid values from the file over the defaults. Re-read on every call; never raises."""
    layout = dict(DEFAULT_LAYOUT)
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:  # missing, unreadable or not JSON
        return layout
    if not isinstance(data, dict):
        return layout
    for key in DEFAULT_LAYOUT:
        if key in _SWITCHES and type(data.get(key)) is bool:
            layout[key] = int(data[key])
        elif key in data and _valid(data[key]):
            layout[key] = data[key]
    for key, solo in _DUO_FALLBACK.items():
        if not (key in data and _valid(data[key])):
            layout[key] = layout[solo]
    return layout
