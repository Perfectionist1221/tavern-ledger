## 隐藏计数的可得性（人工维护：`coverage/counters.md`，生成时附在本文件末尾）

| 计数 | 依赖它的牌 | 日志里能否取到 | 现在的做法 |
|---|---|---|---|
| 本局打出的元素数 | Land Upheaver `BG37_014`/`_G`、Flourishing Frostling `BG30_MagicItem_952e` | 计数附魔 `BG26_537pe` 在 20 份存档里从未出现；玩家实体的 `BACON_ELEMENTALS_PLAYED_THIS_GAME`（2878）在 18 份存档里出现，每份 2–9 个玩家实体都有值，对手一方也可见（game13 第 12 回合对手为 43，实战亡语 +88 = 2 + 2×43）；裂地元素自己的 `TAG_SCRIPT_DATA_NUM_1` 在开战快照里就是当前亡语数值（88） | 裂地元素先用自身标签（PATCHES #9），没有时用 2878 计数，每个元素 +2/+2（#32）；Frostling 用 2878 计数（#32）；两者都没有才按 0 计并列入 `unsupported`（#3） |
| Hammer Hero 的提升 | `BG37_019`/`_G` | 开战快照里随从的 `TAG_SCRIPT_DATA_NUM_1` 为当前增益（`NUM_3` 为磁力融合次数），双方都有（game5 第 13 回合对手 14、26，与实战一致） | 用自身标签（#8） |
| 本局弃牌数 | `BG37_049`、`BG37_Giant_528` | 玩家标签 4768（cinder 的 `discards_this_game`，对手经转移标签）；另外两张随从自身的 `TAG_SCRIPT_DATA_NUM_1` 就是当前数值（20261206-124359_game1 Tormentor 45，实战附魔 +45；game13 Converter 68，实战每次给神祇 +68/+68） | 自身标签优先（PATCHES #26）；标签缺失时用玩家计数；两者都没有才按 0 计并列入 `unsupported`（#3） |
| 本局施放的酒馆法术数 | U'cha `BG37_330`/`_G` | 玩家标签 3088（对手经转移标签，存档里对手方也有值）；U'cha 自身的 `TAG_SCRIPT_DATA_NUM_1/2` 就是猴子的属性（game2 为 28，实战召唤 28/28） | 同上（#26） |
| Fire-forged Evoker 的提升 | `BG32_822`/`_G` | 自身 `TAG_SCRIPT_DATA_NUM_1/2` 为当前开战增益（`NUM_3` 为已计入的法术数） | 用自身标签（#10） |
| Colossus 的伤害 | `BG31_HERO_802pt`/`_G` | 自身 `TAG_SCRIPT_DATA_NUM_2`（= 2 + 本回合花费的铸币 `NUM_1`） | 用自身标签（#13） |
| Carrier 拦截机大小 | `BG31_HERO_802pt1`/`_G` | 自身 `TAG_SCRIPT_DATA_NUM_2` | 用自身标签；同场内再提升的步幅无样本（#13） |
| Timewarped Sergeant 亡语 | `BG37_Giant_820`/`_G` | 自身 `TAG_SCRIPT_DATA_NUM_1`（开战时），战斗中每次获得攻击力 +3 | 开战值用标签（上游），战斗中提升按实战规律模拟（#14） |
| 变装鱼人、合唱鱼人的手牌属性 | `BG34_142`、`BG26_354` | 对手手牌常常不在日志里；但第一次攻击前它们的开战附魔已在日志里，`NUM_1/2` 即获得量 | 用附魔数值（#12） |
| Timewarped Phalanx 的提升 | `BG37_Giant_894`/`_G` | 没有样本，不知道哪个标签 | 按卡面 +2/+2（#21） |
| 对手手牌的身份 | Diremuck Forager、Sneed's New Shredder、Bassgill 等从手牌召唤的效果 | 2026-12-07 起按用户决定使用日志里的身份；日志确实没给的（例如 12-05 game1 第 1 回合，对手唯一一张手牌的 FULL_ENTITY 没有 CardID）仍未知 | 未知时列入 `unsupported`（#4 及 cinder 原有报告） |

尚未利用的线索：本局此前与同一玩家交战时实战里观察到的数值（例如亡语附魔上的 `TAG_SCRIPT_DATA_NUM_1`）。目前已知的几类计数都能直接从开战快照取到，暂时不需要跨场推算。

### 玩家实体上的本局计数标签（2026-12-07 普查，20 份存档，`TAG_CHANGE` 写在玩家实体上）

名字与编号取自 HearthDb 的枚举；"实体数"是一份存档里出现该标签的玩家实体个数（含对手，所以大于 1 即对手可见）。

| 标签 | 编号 | 出现的存档 | 每份的玩家实体数 | 现在的用途 |
|---|---|---|---|---|
| `BACON_ELEMENTALS_PLAYED_THIS_GAME` | 2878 | 18 | 2–9 | 裂地元素、缤纷冰灵（#32） |
| `TAVERN_SPELLS_PLAYED_THIS_GAME` | 3088 | 20 | 4–9 | U'cha 等（cinder 原有，#26 优先自身标签） |
| `NUM_SPELLS_PLAYED_THIS_GAME` | 1780 | 20 | 1（只有本方） | cinder 原有；对手一方取不到 |
| 弃牌数 | 4768 | 11 | 1–8 | Tormentor、Converter（#26 优先自身标签） |
| `BACON_PIRATES_PLAYED_THIS_GAME` | 2358 | 20 | 2–9 | 未接入：本赛季卡池里没有在战斗中读它的牌 |
| `BACON_PIRATES_SUMMONED_THIS_GAME` | 3685 | 20 | 2–9 | 同上 |
| `BACON_BEASTS_SUMMONED_THIS_GAME` | 3962 | 20 | 1–8 | 同上 |
| `BACON_NUM_MAGNETIZE_THIS_GAME` | 3670 | 13 | 1–7 | 未接入：Hammer Hero 用自身 `NUM_1`（#8） |
| `TAVERN_SPELL_ATTACK_INCREASE` / `HEALTH_INCREASE` | 3989 / 3990 | 16 / 18 | 1–8 | 未接入：酒馆法术增益在开战快照的附魔数值里已体现 |
| `BACON_GOLD_SPENT_THIS_GAME` | 4212 | 20 | 5–9 | 未接入：巨像用自身 `NUM_2`（#13） |
| `BATTLECRIES_TRIGGERED_THIS_GAME` | 3873 | 20 | 2–9 | 未接入：没有战斗中读它的牌 |
| `NUM_FRIENDLY_MINIONS_THAT_DIED_LAST_TURN` | 2717 | 20 | 7–10 | 未接入：没有战斗中读它的牌 |
| `BACON_ELEMENTAL_BUFFATKVALUE` / `HEALTHVALUE` | 4002 / 4001 | 0 | — | 存档里没有 |
| `BACON_VOLUMIZER_ATTACK_BUFF` / `HEALTH_BUFF` | 4468 / 4469 | 0 | — | 存档里没有（cinder 原有的调音器加成另有来源） |
