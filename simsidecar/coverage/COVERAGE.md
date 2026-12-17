# 本赛季卡池的模拟覆盖度

由 `cargo run --release --bin bgcoverage` 生成，请勿手改；卡池见 `pool.json`（`build_pool.py` 生成），实战核对记录见 `verified.tsv`，按卡面核对（有单元测试、没有实战样本）的记录见 `checked.tsv`，实现方式的备注（如"仅按卡面"）见 `notes.tsv`；按本版打出次数排的核对顺序见 `popularity.tsv`。

卡池来源：Firestone 卡牌统计 2026-12-08T00:10:30.303Z（last-patch），英雄统计 2026-12-08T03:10:28.481Z，存档 22 份。共 2107 张。

状态的判定：先看 cinder 自带的逐卡支持表（`bg_sim_core::support::status`，开战前模式下开战效果必须有规则），再用 `verified.tsv`（有实战核对的）和本程序里的已知部分实现清单覆盖。"已实现并核对"只指有实战存档为证的；"已实现、按卡面核对"表示对照中文卡面和 `rulings.md` 读过实现、并有单元测试固定住关键行为，但没有实战样本（`checked.tsv`）；"已实现未核对"表示 cinder 有规则、支持表认为完整，两种核对都还没有做。

| 类型 | 已实现并核对 | 已实现、按卡面核对 | 已实现未核对 | 部分实现 | 未实现 | 无战斗效果 | 合计 |
|---|---|---|---|---|---|---|---|
| BATTLEGROUND_SPELL | 0 | 0 | 24 | 0 | 0 | 145 | 169 |
| ENCHANTMENT | 1 | 0 | 29 | 0 | 2 | 274 | 306 |
| HERO_POWER | 7 | 0 | 8 | 0 | 0 | 111 | 126 |
| MINION | 95 | 443 | 0 | 0 | 2 | 966 | 1506 |

## 已实现并核对（103 张）

| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |
|---|---|---|---|---|---|---|
| `BG37_400` | Patron Gatherer | MINION | 1 | 是 | 101277 | 逐值核对：20261216-010454_game1 第 5 回合，战斗中召唤填满 7 格，7 个友方随从各 +2/+1，预测打 6、实战打 6（PATCHES #64） |
| `BG35_883` | Balinda Stonehearth | MINION | 6 | 是 | 86257 | 结果级核对（未逐值）：20261205-222301_game2 第 12 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG28_300` | Harmless Bonehead | MINION | 1 | 是 | 69331 | 结果级核对（未逐值）：20261205-222301_game2 第 1 回合触发 1 次（实际结果预测概率 1.00）；20261206-142413_game5 第 3 回合触发 3 次（实际结果预测概率 0.99） 等 9 场；无标记、实际伤害在预测区间内 |
| `BG22_402` | Mantid Queen | MINION | 6 | 是 | 64995 | 结果级核对（未逐值）：20261205-222301_game2 第 12 回合触发 4 次（实际结果预测概率 1.00）；20261206-142413_game5 第 12 回合触发 5 次（实际结果预测概率 0.98） 等 6 场；无标记、实际伤害在预测区间内 |
| `BG_LOE_077` | Brann Bronzebeard | MINION | 5 | 是 | 53356 | 结果级核对（未逐值）：20261206-132507_game2 第 7 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BGS_078` | Monstrous Macaw | MINION | 4 | 是 | 53024 | 同上：进击触发最左侧随从的全部亡语，乘提图斯倍数 |
| `BGS_119` | Crackling Cyclone | MINION | 1 | 是 | 51141 | 结果级核对（未逐值）：20261206-151854_game7 第 6 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG32_330` | Flighty Scout | MINION | 1 | 是 | 47399 | 20261206-220026_game5 第 1、2 回合：手牌中开战召唤 3/3 复制，结果平、胜与实战一致（PATCHES #5，测试 a_flighty_scout_…） |
| `BG26_800` | Manasaber | MINION | 1 | 是 | 43076 | 结果级核对（未逐值）：20261205-222301_game2 第 1 回合触发 1 次（实际结果预测概率 1.00）；20261205-222301_game2 第 2 回合触发 1 次（实际结果预测概率 1.00） 等 8 场；无标记、实际伤害在预测区间内 |
| `BG30_129` | Catacomb Crasher | MINION | 6 | 是 | 40844 | 结果级核对（未逐值）：20261205-222301_game2 第 12 回合触发 255 次（实际结果预测概率 1.00）；20261206-142413_game5 第 12 回合触发 47 次（实际结果预测概率 0.98） 等 4 场；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：每个放不下的随从使全体 +3/+2（原 +2/+2）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG23_318` | Leeroy the Reckless | MINION | 5 | 是 | 39185 | 结果级核对（未逐值）：20261206-213315_game4 第 12 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG26_963` | Electric Synthesizer | MINION | 2 | 是 | 39135 | 结果级核对（未逐值）：20261205-215738_game1 第 3 回合触发 1 次（实际结果预测概率 0.50）；20261206-145623_game6 第 6 回合触发 1 次（实际结果预测概率 0.99）；无标记、实际伤害在预测区间内 |
| `BG36_116` | Underrot Spawn | MINION | 2 | 是 | 37080 | 结果级核对（未逐值）：20261205-215738_game1 第 4 回合触发 1 次（实际结果预测概率 1.00）；20261206-124359_game1 第 8 回合触发 1 次（实际结果预测概率 0.83） 等 6 场；无标记、实际伤害在预测区间内 |
| `BG29_300` | Very Hungry Winterfinner | MINION | 2 | 是 | 36650 | 结果级核对（未逐值）：20261206-135835_game4 第 6 回合触发 1 次（实际结果预测概率 1.00）；20261206-220026_game5 第 3 回合触发 2 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内 |
| `BG23_017` | Sanguine Champion | MINION | 6 | 是 | 36494 | 结果级核对（未逐值）：20261206-134215_game3 第 5 回合触发 1 次（实际结果预测概率 0.82）；20261206-134215_game3 第 7 回合触发 1 次（实际结果预测概率 1.00） 等 5 场；无标记、实际伤害在预测区间内；第 5 轮修正：鲜血宝石额外 +1/+1（上游是 +2/+1，PATCHES #51） |
| `BG25_010` | Handless Forsaken | MINION | 3 | 是 | 36066 | 结果级核对（未逐值）：20261205-222301_game2 第 12 回合触发 7 次（实际结果预测概率 1.00）；20261206-124359_game1 第 6 回合触发 1 次（实际结果预测概率 0.89） 等 9 场；无标记、实际伤害在预测区间内 |
| `BG28_309` | Mummifier | MINION | 3 | 是 | 35894 | 同上：三次木乃伊化给三个不同的亡灵复生，不选自己（PATCHES #2，测试 mummifier_never_gives_reborn_to_itself） |
| `BG19_010` | Sewer Rat | MINION | 2 | 是 | 35083 | 结果级核对（未逐值）：20261205-215738_game1 第 3 回合触发 1 次（实际结果预测概率 0.50）；20261205-215738_game1 第 4 回合触发 1 次（实际结果预测概率 1.00） 等 9 场；无标记、实际伤害在预测区间内 |
| `BG29_611` | Cord Puller | MINION | 1 | 是 | 31724 | 结果级核对（未逐值）：20261206-124359_game1 第 6 回合触发 1 次（实际结果预测概率 0.89）；20261206-124359_game1 第 8 回合触发 1 次（实际结果预测概率 0.83） 等 4 场；无标记、实际伤害在预测区间内 |
| `BG37_051` | Underrot Infestor | MINION | 4 | 是 | 31669 | 结果级核对（未逐值）：20261206-124359_game1 第 10 回合触发 1 次（实际结果预测概率 0.99）；20261206-211343_game3 第 8 回合触发 2 次（实际结果预测概率 0.93） 等 4 场；无标记、实际伤害在预测区间内 |
| `BG33_886` | Tusked Camper | MINION | 1 | 是 | 31194 | 结果级核对（未逐值）：20261206-132507_game2 第 5 回合触发 1 次（实际结果预测概率 1.00）；20261206-134215_game3 第 2 回合触发 1 次（实际结果预测概率 1.00） 等 8 场；无标记、实际伤害在预测区间内 |
| `BG25_022` | Scarlet Skull | MINION | 2 | 是 | 30928 | 结果级核对（未逐值）：20261206-142413_game5 第 6 回合触发 1 次（实际结果预测概率 1.00）；20261206-213315_game4 第 4 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG33_822` | Bigwig Bandit | MINION | 4 | 是 | 27647 | 结果级核对（未逐值）：20261205-222301_game2 第 4 回合触发 1 次（实际结果预测概率 0.62）；20261205-222301_game2 第 11 回合触发 2 次（实际结果预测概率 1.00） 等 5 场；无标记、实际伤害在预测区间内 |
| `BG26_817` | Blade Collector | MINION | 4 | 是 | 27244 | 结果级核对（未逐值）：20261206-220026_game5 第 11 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG36_113` | Drifting Sacrifice | MINION | 3 | 是 | 26634 | 结果级核对（未逐值）：20261206-124359_game1 第 6 回合触发 1 次（实际结果预测概率 0.89）；20261206-211343_game3 第 3 回合触发 1 次（实际结果预测概率 1.00） 等 8 场；无标记、实际伤害在预测区间内 |
| `BG30_124` | Thundering Abomination | MINION | 5 | 是 | 26400 | 20261206-151854_game7 第 10 回合：溢出召唤每只 +6/+6，鹦鹉进击后 338/330、二次进击后 658，与实战逐值一致（PATCHES #1，测试 every_titus_repeat_…）；37.2.2 补丁（PATCHES #58）：每召唤一个亡灵 +3/+3、放不下时 +9/+9（原 +2/+2、+6/+6）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对；重现补丁前那场战斗的测试 every_titus_repeat_… 因此不再通过，未改 |
| `BG32_820` | Firescale Hoarder | MINION | 5 | 是 | 26005 | 结果级核对（未逐值）：20261206-135835_game4 第 8 回合触发 1 次（实际结果预测概率 0.95）；20261206-211343_game3 第 10 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG32_822` | Fire-forged Evoker | MINION | 6 | 是 | 25995 | 20261206-132507_game2 第 9 回合：对手唤魔师 TAG_SCRIPT_DATA_NUM_1/2 为 16，实战每个 BG32_822e +16/+16，含自身；20261206-211343_game3 第 7 回合 +8/+8，融合怪也算龙（PATCHES #10，测试 fire_forged_evoker_buffs_dragons_by_its_logged_value）；金色按同一标签取值，未见实战样本 |
| `BG25_016` | Sin'dorei Straight Shot | MINION | 4 | 是 | 25150 | 结果级核对（未逐值）：20261206-135835_game4 第 8 回合触发 1 次（实际结果预测概率 0.95）；20261206-135835_game4 第 9 回合触发 1 次（实际结果预测概率 1.00） 等 7 场；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：进击只移除目标的嘲讽、复生和坚韧（原为移除全部额外关键词）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG34_690` | Plaguerunner | MINION | 4 | 是 | 25104 | 结果级核对（未逐值）：20261206-213315_game4 第 9 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：亡灵 +3 攻击力（原 +2）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG37_330` | U'cha the Mighty | MINION | 4 | 是 | 24647 | 20261206-132507_game2：自身 TAG_SCRIPT_DATA_NUM_1 为 28，亡语召唤 28/28 的猴子，与模拟（法术计数 2+2×13）一致（PATCHES #26，测试 game_counter_effects_use_the_minions_own_logged_value） |
| `BG33_924` | Blue Whelp | MINION | 3 | 是 | 24136 | 结果级核对（未逐值）：20261206-145623_game6 第 4 回合触发 1 次（实际结果预测概率 1.00）；20261206-145623_game6 第 6 回合触发 1 次（实际结果预测概率 0.99） 等 3 场；无标记、实际伤害在预测区间内 |
| `BG36_245` | Runic Arcanist | MINION | 4 | 是 | 23934 | 结果级核对（未逐值）：20261206-135835_game4 第 8 回合触发 1 次（实际结果预测概率 0.95）；无标记、实际伤害在预测区间内 |
| `BG27_556` | Diremuck Forager | MINION | 3 | 是 | 23208 | 20261206-204011_game14 第 12、14、15 回合：用对手手牌身份后模拟召唤手牌鱼人，伤害区间向实战收敛（PATCHES #4 与 2026-12-07 决定）；召唤位置在 Forager 右边紧邻，Forager 离场后待召唤作废（规则参考 Firestone，PATCHES #38）；手牌身份按 2026-12-07 用户决定使用日志 |
| `BG20_101` | Roadboar | MINION | 2 | 是 | 22999 | 结果级核对（未逐值）：20261206-134215_game3 第 4 回合触发 2 次（实际结果预测概率 0.92）；20261206-211343_game3 第 6 回合触发 2 次（实际结果预测概率 1.00） 等 5 场；无标记、实际伤害在预测区间内 |
| `BG37_014` | Land Upheaver | MINION | 6 | 是 | 22613 | 20261206-201425_game13 第 12 回合：开战快照里对手裂地元素的 TAG_SCRIPT_DATA_NUM_1 为 88，实战六次亡语各 +88/+88（PATCHES #9，测试 land_upheaver_uses_the_buff_the_log_shows）；标签缺失时仍按"本局打出元素数"计并列入 unsupported（PATCHES #3）；37.2.2 补丁（PATCHES #58）：卡面改为 +3/+2。日志里有 TAG_SCRIPT_DATA_NUM_1 时攻击力取它，生命值取 NUM_2（没有 NUM_2 时与 NUM_1 相同）；没有时按“3 加 3 乘元素数”和“2 加 2 乘元素数”算。每打出一个元素提升 +3/+2 和 NUM_2 的含义都没有补丁后的对局可核对（questions 第 20 条）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG37_039` | Saronite Colossus | MINION | 4 | 是 | 22198 | 结果级核对（未逐值）：20261206-213315_game4 第 9 回合触发 6 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：+12/+12（原 +10/+10）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG36_109` | The Shadow of Doubt | MINION | 6 | 是 | 22107 | 结果级核对（未逐值）：20261206-124359_game1 第 8 回合触发 1 次（实际结果预测概率 0.83）；20261206-124359_game1 第 10 回合触发 1 次（实际结果预测概率 0.99）；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：神祇 +5/+5（原 +4/+5）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG37_042` | Crypt Crawler | MINION | 3 | 是 | 20870 | 结果级核对（未逐值）：20261205-222301_game2 第 4 回合触发 1 次（实际结果预测概率 0.62）；20261205-222301_game2 第 5 回合触发 3 次（实际结果预测概率 1.00） 等 6 场；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：使命从 15 个友方随从死亡开始计（原 18）；每场战斗从头计，没有读跨回合的进度（questions 第 18 条）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BGS_018` | Goldrinn, the Great Wolf | MINION | 6 | 是 | 20864 | 结果级核对（未逐值）：20261206-204011_game14 第 9 回合触发 7 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：野兽 +6/+6（原 +5/+5），身材 6/6；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG37_050` | Erupting Eyestalk | MINION | 3 | 是 | 20626 | 结果级核对（未逐值）：20261206-213315_game4 第 6 回合触发 3 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG26_160` | Prickly Piper | MINION | 3 | 是 | 19585 | 结果级核对（未逐值）：20261206-132507_game2 第 6 回合触发 1 次（实际结果预测概率 0.68）；20261206-134215_game3 第 5 回合触发 1 次（实际结果预测概率 0.82） 等 4 场；无标记、实际伤害在预测区间内 |
| `BG29_813` | Persistent Poet | MINION | 4 | 是 | 19150 | 结果级核对（未逐值）：20261206-135835_game4 第 8 回合触发 4 次（实际结果预测概率 0.95）；无标记、实际伤害在预测区间内 |
| `BGS_131` | Deadly Spore | MINION | 3 | 是 | 18101 | 结果级核对（未逐值）：20261206-213315_game4 第 12 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG35_604` | Sewer Lord | MINION | 5 | 是 | 17841 | 结果级核对（未逐值）：20261208-024534_game2 第 11 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG26_354` | Choral Mrrrglr | MINION | 6 | 是 | 16904 | 结果级核对（未逐值）：20261206-142413_game5 第 9 回合触发 1 次（实际结果预测概率 1.00）；20261206-142413_game5 第 10 回合触发 1 次（实际结果预测概率 0.98）；无标记、实际伤害在预测区间内 |
| `BGS_071` | Deflect-o-Bot | MINION | 3 | 是 | 15689 | 结果级核对（未逐值）：20261206-134215_game3 第 7 回合触发 1 次（实际结果预测概率 1.00）；20261206-135835_game4 第 12 回合触发 1 次（实际结果预测概率 1.00） 等 4 场；无标记、实际伤害在预测区间内 |
| `BG33_885` | Sanguine Refiner | MINION | 5 | 是 | 15513 | 结果级核对（未逐值）：20261206-222248_game6 第 9 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG20_104` | Bonker | MINION | 4 | 是 | 15268 | 结果级核对（未逐值）：20261206-124359_game1 第 6 回合触发 2 次（实际结果预测概率 0.89）；20261206-124359_game1 第 8 回合触发 4 次（实际结果预测概率 0.83） 等 3 场；无标记、实际伤害在预测区间内 |
| `BG37_049` | Tainted Tormentor | MINION | 5 | 是 | 13716 | 20261206-124359_game1：自身 NUM_1 为 45，BG37_049e 为 +45（PATCHES #26） |
| `BG37_182` | Defense Mechanism | MINION | 5 | 是 | 12767 | 结果级核对（未逐值）：20261206-201425_game13 第 11 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG37_019` | Hammer Hero | MINION | 4 | 是 | 11942 | 20261206-142413_game5 第 13 回合：对手两张的 TAG_SCRIPT_DATA_NUM_1 为 14、26，实战每个 BG37_019e 为 +14/+14；20261206-201425_game13 第 7、8 回合本方为 3，实战 +3/+3（PATCHES #8，测试 hammer_hero_buffs_by_the_amount_the_log_shows）；金色按同一标签取值，未见实战样本 |
| `BG26_867` | Three Lil' Quilboar | MINION | 5 | 是 | 11364 | 结果级核对（未逐值）：20261206-222248_game6 第 9 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG34_320` | The Last One Standing | MINION | 7 | 是 | 7494 | 结果级核对（未逐值）：20261205-222301_game2 第 11 回合触发 2 次（实际结果预测概率 1.00）；20261205-222301_game2 第 12 回合触发 1 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：每次 +8/+8（原 +10/+10）；“提升”的幅度按卡面数值 +8/+8 计，未确认（questions 第 19 条）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG34_Giant_042` | Timewarped Chameleon | MINION | 5 | 是 | 4663 | 20261206-124359_game1 第 9 回合：开战时变成左边随从（BG37_041_G）的复制并带上它的附魔，与模拟一致；改后该场不再带标记，实际结果预测概率 1.00，实际伤害在预测区间内（PATCHES #48，测试 timewarped_chameleon_…）；第 4 轮新实现：变成左边随从的复制（PATCHES #48，用户确认，rulings 第 14 条）；此前覆盖度表误列为已实现 |
| `BG37_Giant_820` | Timewarped Sergeant | MINION | 5 | 是 | 4249 | 20261206-213315_game4 第 9 回合：开战 NUM_1 为 3，战斗中三次获得攻击力各 +3，亡语给其他随从 +12 生命值（PATCHES #14，测试 sergeant_deathrattle_grows_after_it_gains_attack） |
| `BG34_Giant_041` | Timewarped Greenskeeper | MINION | 3 | 是 | 3758 | 20261206-201425_game13 第 7 回合进击只触发最右边的亡语随从；20261206-220026_game5 第 8 回合触发最右边的战吼（钢铁场地管理员获取 2 张强固），第 9 回合触发最右边的亡语（PATCHES #11，测试 greenskeeper_triggers_the_right_most_battlecry_and_deathrattle）；金色两次仅按卡面 |
| `BG37_Giant_528` | Timewarped Converter | MINION | 5 | 是 | 3487 | 20261206-201425_game13：自身 NUM_1 为 68，亡语每次使神祇 +68/+68（PATCHES #26）；37.2.2 补丁（PATCHES #58）：神祇 +3/+3（原 +4/+4）；日志里有 NUM_1 时仍取它；每弃一张牌提升的幅度按 +3/+3 计，未确认（questions 第 21 条）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG34_Giant_331` | Timewarped Warghoul | MINION | 5 | 是 | 3091 | 20261206-204011_game14 第 13 回合：1 号位阵亡，亡语触发唯一相邻随从（金色断手被遗忘者）的亡语（PATCHES #15，测试 warghoul_triggers_an_adjacent_deathrattle）；两侧都有亡语时随机选一个是按卡面 |
| `BG37_Giant_521` | Timewarped Soldier | MINION | 3 | 是 | 3018 | 结果级核对（未逐值）：20261206-211343_game3 第 6 回合触发 4 次（实际结果预测概率 1.00）；20261206-211343_game3 第 7 回合触发 2 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：卡面改为“在战斗外获得属性值时”，战斗中不再有效果，规则已移除 |
| `BG31_999` | Stitched Salvager | MINION | 7 | 是 | 2922 | 结果级核对（未逐值）：20261206-142413_game5 第 10 回合触发 2 次（实际结果预测概率 0.98）；20261206-213315_game4 第 8 回合触发 3 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；第 5 轮修正：亡语召回的复制保留被消灭时的关键词和附加的亡语（PATCHES #53） |
| `BG34_Giant_618` | Timewarped Caretaker | MINION | 5 | 是 | 2753 | 结果级核对（未逐值）：20261206-213315_game4 第 9 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG34_322` | Stalwart Kodo | MINION | 7 | 是 | 2540 | 结果级核对（未逐值）：20261205-222301_game2 第 11 回合触发 1 次（实际结果预测概率 1.00）；20261205-222301_game2 第 12 回合触发 3 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG36_333` | Jailbird Juggernaut | MINION | 7 | 是 | 2468 | 结果级核对（未逐值）：20261208-024534_game2 第 11 回合触发 1 次（实际结果预测概率 1.00）；20261208-024534_game2 第 13 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG28_306` | Steadfast Spirit | MINION | 4 | 是 | 2216 | 仅按卡面：亡语全体 +1/+1；20261206-175749_game12（双人）里每次触发给每个友方随从挂 BG28_306e（PATCHES #6） |
| `BG37_176` | Timewarped Hardlight | MINION | 5 | 是 | 2092 | 结果级核对（未逐值）：20261206-124359_game1 第 8 回合触发 3 次（实际结果预测概率 0.83）；20261206-134215_game3 第 9 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG34_Giant_102` | Timewarped Bonker | MINION | 5 | 是 | 2064 | 结果级核对（未逐值）：20261206-134215_game3 第 9 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG34_Giant_110` | Timewarped Sea Glass | MINION | 5 | 是 | 1832 | 结果级核对（未逐值）：20261206-145623_game6 第 11 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG34_Giant_679` | Timewarped Chimera | MINION | 3 | 是 | 1646 | 结果级核对（未逐值）：20261206-213315_game4 第 8 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG37_Giant_534` | Timewarped Eye of Go'rath | MINION | 5 | 是 | 1623 | 结果级核对（未逐值）：20261206-124359_game1 第 10 回合触发 1 次（实际结果预测概率 0.99）；20261206-201425_game13 第 9 回合触发 1 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内 |
| `BG34_Giant_370` | Timewarped Hawkstrider | MINION | 5 | 是 | 1587 | 结果级核对（未逐值）：20261205-222301_game2 第 12 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG34_Giant_342` | Timewarped Hag | MINION | 5 | 是 | 1056 | 结果级核对（未逐值）：20261206-204011_game14 第 13 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；开战目标（右边紧邻的亡灵）有实战样本（20261206-204011_game14 第 13 回合）；"复生时具有所有生命值和附加效果"的数值部分仅按卡面（PATCHES #15） |
| `BG31_HERO_802pt` | Colossus | MINION | 5 | 是 | 795 | 20261206-145623_game6 第 10 回合：TAG_SCRIPT_DATA_NUM_2 为 18，进击对目标两侧各 18 点（PATCHES #13，测试 colossus_damages_the_targets_neighbors_by_its_logged_value） |
| `BG31_HERO_802pt4` | Immortal | MINION | 5 | 是 | 778 | 结果级核对（未逐值）：20261206-145623_game6 第 8 回合触发 1 次（实际结果预测概率 0.84）；20261206-145623_game6 第 9 回合触发 2 次（实际结果预测概率 1.00） 等 4 场；无标记、实际伤害在预测区间内 |
| `BG31_HERO_802pt5` | Void Ray | MINION | 5 | 是 | 764 | 20261206-145623_game6 第 11 回合：巨像攻击时给巨像和自己各 +5（PATCHES #13，测试 void_ray_gives_the_attacker_and_itself_attack） |
| `TB_BaconShop_HERO_41_Buddy` | Sr. Tomb Diver | MINION | 1 | 是 | 729 | 结果级核对（未逐值）：20261206-201425_game13 第 6 回合触发 1 次（实际结果预测概率 1.00）；20261206-201425_game13 第 7 回合触发 2 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内 |
| `TB_BaconShop_HERO_76_Buddy` | Spirit of Air | MINION | 1 | 是 | 394 | 结果级核对（未逐值）：20261206-132507_game2 第 6 回合触发 1 次（实际结果预测概率 0.68）；20261206-201425_game13 第 6 回合触发 1 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内 |
| `BG21_HERO_030_Buddy` | Piloted Whirl-O-Tron | MINION | 4 | 是 | 313 | 结果级核对（未逐值）：20261206-201425_game13 第 9 回合触发 3 次（实际结果预测概率 1.00）；20261206-201425_game13 第 10 回合触发 3 次（实际结果预测概率 0.88） 等 3 场；无标记、实际伤害在预测区间内 |
| `TB_BaconShop_HP_033t` | Amalgam | MINION | 1 | 是 | 311 | 结果级核对（未逐值）：20261206-211343_game3 第 7 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `TB_BaconShop_HP_105t` | Fish of N'Zoth | MINION | 1 | 是 | 161 | 结果级核对（未逐值）：20261206-142413_game5 第 6 回合触发 1 次（实际结果预测概率 1.00）；20261206-142413_game5 第 8 回合触发 3 次（实际结果预测概率 0.99）；无标记、实际伤害在预测区间内 |
| `TB_BaconShop_HP_033t_SKIN_B` | Book-eating Amalgam | MINION | 1 | 是 | 40 | 结果级核对（未逐值）：20261206-204011_game14 第 3 回合触发 1 次（实际结果预测概率 1.00）；20261206-204011_game14 第 6 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG20_HERO_282p` | Fragrant Phylactery | HERO_POWER | - | 是 | 0 | 结果级核对（未逐值）：20261206-142413_game5 第 3 回合触发 1 次（实际结果预测概率 0.99）；无标记、实际伤害在预测区间内 |
| `BG22_HERO_000p_Alt` | Lock and Load | HERO_POWER | - | 是 | 0 | 结果级核对（未逐值）：20261206-142413_game5 第 9 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG22_HERO_002p` | Frostwolf Fervor | HERO_POWER | - | 是 | 0 | 20261211-223904_game6 第 2 回合：技能未解锁，实战没有召唤复制、平局（修正前模拟召唤了复制，算成必负；修正后平 100%）；第 9 回合（已解锁）实战触发 1 次，预测负 100%、实际负（PATCHES #59，测试 frostwolf_fervor_and_stormpike_strength_do_nothing_before_turn_7）；第 7 回合才解锁，之前不触发（PATCHES #59）；按回合数判断，技能自身的标签解锁前后相同 |
| `BG22_HERO_003p` | Stormpike Strength | HERO_POWER | - | 是 | 0 | 结果级核对（未逐值）：20261206-142413_game5 第 13 回合触发 1 次（实际结果预测概率 1.00）；20261206-145623_game6 第 9 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；第 7 回合才解锁，之前不触发（PATCHES #59，20261206-162217_game9 每回合都有它：第 1–6 回合不触发、第 7 回合起触发）；实战核对记录都在第 7 回合之后 |
| `BG23_HERO_201p` | Tentacular | HERO_POWER | - | 是 | 0 | 20261206-135835_game4 第 3、11 回合：对手 Tentacular 技能 TAG_SCRIPT_DATA_NUM_1 为 2，实战开战时召唤 2/2 触手（第 18370 行），模拟召唤同样大小（PATCHES #41，测试 tentacular_is_ready_before_combat_without_the_readiness_tag）；两场无标记，实际结果预测概率 1.00，伤害在区间内 |
| `BG25_010_G` | Handless Forsaken | MINION | 3 | 是 | 0 | 结果级核对（未逐值）：20261206-142413_game5 第 10 回合触发 2 次（实际结果预测概率 0.98）；20261206-204011_game14 第 13 回合触发 2 次（实际结果预测概率 1.00） 等 3 场；无标记、实际伤害在预测区间内 |
| `BG25_022_G` | Scarlet Skull | MINION | 2 | 是 | 0 | 结果级核对（未逐值）：20261206-151854_game7 第 9 回合触发 6 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG25_354_G` | Titus Rivendare | MINION | 5 | 是 | 0 | 同上：亡语额外触发两次 |
| `BG25_HERO_103p` | Rapid Reanimation | HERO_POWER | - | 是 | 0 | 结果级核对（未逐值）：20261205-222301_game2 第 1 回合触发 2 次（实际结果预测概率 1.00）；20261205-222301_game2 第 8 回合触发 2 次（实际结果预测概率 0.98） 等 7 场；无标记、实际伤害在预测区间内 |
| `BG28_300_G` | Harmless Bonehead | MINION | 1 | 是 | 0 | 结果级核对（未逐值）：20261205-222301_game2 第 7 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG29_300_G` | Very Hungry Winterfinner | MINION | 2 | 是 | 0 | 结果级核对（未逐值）：20261206-220026_game5 第 5 回合触发 2 次（实际结果预测概率 0.58）；无标记、实际伤害在预测区间内 |
| `BG29_611_G` | Cord Puller | MINION | 1 | 是 | 0 | 结果级核对（未逐值）：20261206-134215_game3 第 9 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |
| `BG33_886_G` | Tusked Camper | MINION | 1 | 是 | 0 | 结果级核对（未逐值）：20261206-124359_game1 第 8 回合触发 2 次（实际结果预测概率 0.83）；无标记、实际伤害在预测区间内 |
| `BG37_014_G` | Land Upheaver | MINION | 6 | 是 | 0 | 结果级核对（未逐值）：20261206-135835_game4 第 12 回合触发 2 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内；同上，金色双倍 |
| `BG37_018_G` | Prototype Builder | MINION | 4 | 是 | 0 | 20261206-201425_game13 第 10 回合：金色构筑机实战创建的是金色星元自动机 BG_TTN_401_G（6/8），与模拟一致；实际结果预测概率 0.96，实际伤害在预测区间内（PATCHES #46，测试 prototype_builder_…）；第 4 轮修正：金色召唤金色自动机；20261206-201425_game13 第 10 回合实战创建的是 BG_TTN_401_G（PATCHES #46） |
| `BG37_039_G` | Saronite Colossus | MINION | 4 | 是 | 0 | 结果级核对（未逐值）：20261206-142413_game5 第 10 回合触发 8 次（实际结果预测概率 0.98）；无标记、实际伤害在预测区间内；37.2.2 补丁（PATCHES #58）：+24/+24（原 +20/+20）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对 |
| `BG37_182_G` | Defense Mechanism | MINION | 5 | 是 | 0 | 结果级核对（未逐值）：20261206-135835_game4 第 12 回合触发 1 次（实际结果预测概率 1.00）；20261206-145623_game6 第 8 回合触发 2 次（实际结果预测概率 0.84）；无标记、实际伤害在预测区间内 |
| `BG37_330_G` | U'cha the Mighty | MINION | 4 | 是 | 0 | 结果级核对（未逐值）：20261206-142413_game5 第 8 回合触发 2 次（实际结果预测概率 0.99）；无标记、实际伤害在预测区间内 |
| `BG37_900e` | Unholy Ritual | ENCHANTMENT | - | 是 | 0 | 同上：9 个邪恶仪式乘提图斯 3 倍，每次两只 1/1 骷髅，与实战块数一致；37.2.2 补丁（PATCHES #58）：亡语召唤一只 1/1 骷髅（原为两只）；实战核对记录是补丁前的对局，新数值只按卡面和单元测试核对；一个随从身上超过 11 个仪式时不再被截断（PATCHES #60，20261211-225957_game7 第 13 回合 28 个仪式，进击后全场身材与实战逐值一致） |
| `TB_BaconShop_HERO_76_Buddy_G` | Spirit of Air | MINION | 1 | 是 | 0 | 结果级核对（未逐值）：20261206-201425_game13 第 9 回合触发 3 次（实际结果预测概率 1.00）；20261206-201425_game13 第 10 回合触发 1 次（实际结果预测概率 0.88）；无标记、实际伤害在预测区间内 |
| `TB_BaconShop_HP_107` | Sprout It Out! | HERO_POWER | - | 是 | 0 | 结果级核对（未逐值）：20261205-222301_game2 第 1 回合触发 2 次（实际结果预测概率 1.00）；20261205-222301_game2 第 2 回合触发 2 次（实际结果预测概率 1.00） 等 5 场；无标记、实际伤害在预测区间内 |
| `TB_BaconUps_135` | Monstrous Macaw | MINION | 4 | 是 | 0 | 结果级核对（未逐值）：20261205-222301_game2 第 12 回合触发 2 次（实际结果预测概率 1.00）；20261206-204011_game14 第 9 回合触发 1 次（实际结果预测概率 1.00）；无标记、实际伤害在预测区间内 |

## 已实现、按卡面核对（443 张）

| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |
|---|---|---|---|---|---|---|
| `BG25_354` | Titus Rivendare | MINION | 5 | 是 | 65804 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 titus_repeats_deathrattles |
| `BG25_001` | Risen Rider | MINION | 1 | 是 | 52002 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG37_512` | Faceless Necromancer | MINION | 3 | 是 | 46828 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG35_814` | Scarlet Survivor | MINION | 1 | 是 | 44233 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 scarlet_survivor_gets_divine_shield_at_six_attack |
| `BG27_005` | Timecap'n Hooktail | MINION | 3 | 是 | 35891 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG32_172` | Auto Assembler | MINION | 3 | 是 | 35597 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 auto_assembler_summons_an_automaton_that_counts_the_earlier_ones |
| `BG35_341` | Enchanted Sentinel | MINION | 4 | 是 | 33200 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG37_863` | Greymist Infiltrator | MINION | 4 | 是 | 30283 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 greymist_infiltrator_counts_the_damage_it_deals；37.2.2 补丁（PATCHES #58）：使命改为“本随从造成 15 点伤害”（原为受到 20 点伤害）；每场战斗从头计 |
| `BG_TTN_401` | Ancestral Automaton | MINION | 2 | 是 | 28475 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 auto_assembler_summons_an_automaton_that_counts_the_earlier_ones；37.2.2 补丁（PATCHES #58）：每有一个其他机械体 +4/+2（原 +3/+2） |
| `BGS_126` | Wildfire Elemental | MINION | 3 | 是 | 28338 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 wildfire_elemental_excess_damage |
| `BG37_888` | Desert Duelist | MINION | 6 | 是 | 28026 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 bonus_keyword_listeners；任何友方随从获得额外关键词都触发；简体中文卡面写"友方元素"，其他语言写"友方随从"（用户确认，rulings 第 11 条） |
| `BG34_692` | Forsaken Weaver | MINION | 6 | 是 | 26803 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG25_032` | Peggy Sturdybone | MINION | 3 | 是 | 26702 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 cards_added_to_the_hand_buff_pirates；第 4 轮修正：随机目标每次模拟各自随机（PATCHES #49） |
| `BG31_835` | Deathly Striker | MINION | 6 | 是 | 25389 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathly_striker_summons_the_undead_it_got |
| `BG37_887` | Driftaway Djinni | MINION | 3 | 是 | 24638 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 bonus_keyword_listeners；同上（用户确认，rulings 第 11 条） |
| `BG37_510` | Merciless Warden | MINION | 6 | 是 | 24488 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 merciless_warden_hits_the_highest_health_enemy_with_its_attack |
| `BG36_854` | Rescue Bot | MINION | 4 | 是 | 19423 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 cards_added_to_the_hand_buff_pirates |
| `BG33_884` | Bloodsnout Warlord | MINION | 6 | 是 | 18760 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 rally_attackers_underdog_and_bloodsnout_warlord |
| `BG24_500` | Amber Guardian | MINION | 3 | 是 | 18741 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight |
| `BG34_604` | Heroic Underdog | MINION | 4 | 是 | 18125 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 rally_attackers_underdog_and_bloodsnout_warlord |
| `BG37_018` | Prototype Builder | MINION | 4 | 是 | 18048 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 prototype_builder_summons_an_automaton_with_its_bonus_keywords |
| `BG37_054` | Vindictive Preacher | MINION | 4 | 是 | 16818 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 sha_of_fear_and_preacher_buff_the_deity |
| `BG37_034` | Voidtouched Geopriestess | MINION | 5 | 是 | 15533 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 bonus_keyword_listeners；37.2.2 补丁（PATCHES #58）：鲜血宝石改为只给其他友方随从（原包括自己） |
| `BG26_805` | Humming Bird | MINION | 2 | 是 | 14322 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；37.2.2 补丁（PATCHES #58）：开战时的攻击力加成改为给全部友方随从（原只给野兽），之后召唤的随从也有 |
| `BGS_008` | Ghastcoiler | MINION | 5 | 是 | 14142 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 ghastcoiler_summons_random_deathrattle_minions |
| `BG37_324` | Loti, Devilsaur Form | MINION | 5 | 是 | 14005 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 mission_thresholds；37.2.2 补丁（PATCHES #58）：使命改为造成 40 点伤害（原 60）；每场战斗从头计 |
| `BG28_583` | Geomagus Roogug | MINION | 4 | 是 | 12980 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_deathrattles_and_roogug |
| `BG37_876` | Shackled Shade | MINION | 5 | 是 | 12587 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 shackled_shade_counts_deathrattle_minions_only |
| `BG26_802` | Banana Slamma | MINION | 4 | 是 | 12400 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners |
| `BG34_142` | Costume Enthusiast | MINION | 5 | 是 | 12005 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight |
| `BGS_041` | Kalecgos, Arcane Aspect | MINION | 5 | 是 | 11285 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 kalecgos_buffs_dragons_when_a_battlecry_triggers_in_combat |
| `BG36_620` | Boom-in-a-Box | MINION | 4 | 是 | 10114 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight |
| `BG34_175` | Junk Jouster | MINION | 5 | 是 | 9114 | 对照卡面核对（非实战）：效果只在磁力吸附时触发，本赛季卡池里没有会在战斗中磁力吸附的牌，战斗中无效果，没有单元测试（第 5 轮）；效果只在磁力吸附时触发；本赛季卡池里没有会在战斗中磁力吸附的牌（埃匹希斯卫士不在卡池），战斗中无效果，没有单元测试 |
| `BG34_319` | Highkeeper Ra | MINION | 7 | 是 | 8164 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BG33_883` | Razorfen Vineweaver | MINION | 5 | 是 | 8056 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG34_Giant_590` | Timewarped Festergut | MINION | 3 | 是 | 7210 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BGS_012` | Kangor's Apprentice | MINION | 5 | 是 | 6451 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 kangors_apprentice_summons_the_first_dead_mech；仅按卡面与用户裁定：原始版＝普通版基础身材，金色机械也召普通版（rulings 第 7 条，PATCHES #19、#31） |
| `BG35_602` | Lurking Leviathan | MINION | 5 | 是 | 5543 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；37.2.2 补丁（PATCHES #58）：每次提升 +3 攻击力（原 +2），生命值 9 |
| `BG37_Giant_303` | Timewarped Cage Gnawer | MINION | 5 | 是 | 4772 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion；37.2.2 补丁（PATCHES #58）：改为“复仇（3）：施放高德林的祝福”（原为其他友方野兽攻击时施放）；祝福本身改为 +2/+2 |
| `BG37_Giant_300` | Timewarped Rylak | MINION | 3 | 是 | 4727 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 kalecgos_buffs_dragons_when_a_battlecry_triggers_in_combat |
| `BG34_Giant_306` | Timewarped Jazzer | MINION | 3 | 是 | 3238 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG37_Giant_822` | Timewarped Nightmare | MINION | 5 | 是 | 3226 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 undead_deathrattles_nightmare_and_eternal_summoner |
| `BG34_Giant_064` | Timewarped Whelp Smuggler | MINION | 3 | 是 | 2757 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners |
| `BG37_Giant_900` | Timewarped Amalgadon | MINION | 5 | 是 | 2687 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_amalgadon_has_its_keywords_and_two_plants |
| `BG34_Giant_597` | Timewarped Immortal | MINION | 5 | 是 | 2586 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG37_Giant_172` | Timewarped Bubblebot | MINION | 5 | 是 | 2500 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG34_Giant_069` | Timewarped Piper | MINION | 3 | 是 | 2484 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG25_005` | Jelly Belly | MINION | 3 | 是 | 2336 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 reborn_listeners_jelly_belly_and_ride_or_die；仅按卡面（PATCHES #18） |
| `BG37_515` | Timewarped Replicator | MINION | 5 | 是 | 2204 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_replicator_discards_two_cards_to_summon_another |
| `BG34_Giant_074t` | Timewarped Nellie's Ship | MINION | 3 | 是 | 1866 | 对照卡面核对（非实战）；第 3 轮单元测试 tests/cards_round3.rs 的 nellies_ship_summons_and_gets_its_logged_crew（PATCHES #39）；船员按 CREATOR 回查（规则参考 Firestone），存档里没有上场样本；船员身份未知时报告（PATCHES #39） |
| `BG34_Giant_680` | Timewarped Collector | MINION | 5 | 是 | 1864 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion |
| `BG34_Giant_580` | Timewarped Ragnaros | MINION | 3 | 是 | 1706 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG34_Giant_081` | Timewarped Deathswarmer | MINION | 3 | 是 | 1607 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathswarmer_and_mecherel |
| `BG25_014` | Hungering Abomination | MINION | 5 | 是 | 1550 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 relentless_sentry_and_hungering_abomination_avenge |
| `BG34_Giant_608` | Timewarped Lil' Quilboar | MINION | 5 | 是 | 1506 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_deathrattles_and_roogug |
| `BG34_PreMadeChamp_004` | Timewarped Jungle King | MINION | 5 | 是 | 1002 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；加成取开战时的 TAG_SCRIPT_DATA_NUM_1/2；战斗中每施放一次法术提升 +3/+2（金色 +6/+4），只在这场战斗内（PATCHES #50；用户确认，rulings 第 12 条；幅度未确认，questions 第 13 条） |
| `BG31_HERO_802pt1` | Carrier | MINION | 5 | 是 | 759 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 carrier_summons_an_interceptor_by_card_id；拦截机大小取 TAG_SCRIPT_DATA_NUM_2（缺省 7/7，或 7 加 NUM_1）；同场每召唤一架此后 +7/+7，步幅按 Firestone 模拟器（规则参考，未复制代码），存档里从未召唤过拦截机（PATCHES #28，rulings 第 9 条） |
| `BG34_Giant_071` | Timewarped Bassgill | MINION | 3 | 是 | 705 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 summons_from_the_hand |
| `BG34_Giant_684` | Timewarped Mythrax | MINION | 5 | 是 | 680 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG34_Giant_017` | Timewarped Scourfin | MINION | 3 | 是 | 667 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 summons_from_the_hand；仅按卡面与用户裁定：手牌没有随从牌则无效果；满场时 +7/+7 仍加到手牌上，只是不召唤（rulings 第 8 条，PATCHES #30） |
| `BG34_Giant_581` | Timewarped Hyena | MINION | 3 | 是 | 573 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners |
| `TB_BaconShop_HERO_08_Buddy` | Eclipsion Illidari | MINION | 2 | 是 | 555 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion |
| `BG34_Giant_202` | Timewarped Saurolisk | MINION | 3 | 是 | 553 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners；仅按卡面（PATCHES #18） |
| `TB_BaconShop_HERO_43_Buddy` | Brann's Epic Egg | MINION | 3 | 是 | 522 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `TB_BaconShop_HERO_39_Buddy` | Titanic Guardian | MINION | 3 | 是 | 404 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG25_HERO_103_Buddy` | Shadowy Construct | MINION | 2 | 是 | 319 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `TB_BaconShop_HERO_92_Buddy` | Baby Y'Shaarj | MINION | 3 | 是 | 262 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG20_HERO_100_Buddy` | Icesnarl the Mighty | MINION | 3 | 是 | 245 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `TB_BaconShop_HERO_14_Buddy` | Elder Taggawag | MINION | 4 | 是 | 222 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `TB_BaconShop_HERO_29_Buddy` | Tentacle of C'Thun | MINION | 2 | 是 | 172 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG25_010t` | Helping Hand | MINION | 1 | 是 | 150 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG26_800t` | Cubling | MINION | 1 | 是 | 108 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG21_HERO_030t` | Sneed's New Shredder | MINION | 1 | 是 | 104 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 sneeds_new_shredder_summons_from_the_hand |
| `BG19_010t` | Half-Shell | MINION | 1 | 是 | 84 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG_EX1_170` | Emperor Cobra | MINION | 1 | 是 | 13 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG23_HERO_201pt2` | Ozumat's Tentacle | MINION | 1 | 是 | 8 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BGFYM_000` | C'Thun | MINION | 1 | 是 | 4 | 对照卡面核对（非实战）：神明按种类设置，不按卡牌编号；单元测试 tests/cards_round5_a.rs 的 cthun_splits_its_stats_when_it_awakens |
| `BGFYM_011` | Y'Shaarj | MINION | 1 | 是 | 3 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 yshaarj_summons_the_first_two_dead_aberrations |
| `BG23_HERO_201pt` | Ozumat's Tentacle | MINION | 1 | 是 | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BGDUO_112` | Grave Narrator | MINION | 4 | 是 | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 teammate_only_deathrattles_and_avenges_give_us_nothing |
| `BG19_010_G` | Sewer Rat | MINION | 2 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_sewer_rat_summons_a_four_six_turtle |
| `BG19_010_Gt` | Half-Shell | MINION | 1 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG20_104_G` | Bonker | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG20_HERO_100_Buddy_G` | Icesnarl the Mighty | MINION | 3 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG21_015_G` | Tarecgosa | MINION | 2 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_tarecgosa_gains_double_stats_in_combat；战斗中获得的属性值当场翻倍（上游与 Firestone 的做法；questions 第 16 条） |
| `BG25_001_G` | Risen Rider | MINION | 1 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG26_817_G` | Blade Collector | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 blade_collector_golden_hits_the_neighbours_of_its_target |
| `BG26_963_G` | Electric Synthesizer | MINION | 2 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 start_of_combat_buffs |
| `BG27_556_G` | Diremuck Forager | MINION | 3 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 start_of_combat_summons |
| `BG30_124_G` | Thundering Abomination | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 undead_summon_and_excess_summon_listeners；37.2.2 补丁（PATCHES #58）：+6/+6、放不下时 +18/+18（原 +4/+4、+12/+12） |
| `BG30_129_G` | Catacomb Crasher | MINION | 6 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 undead_summon_and_excess_summon_listeners；37.2.2 补丁（PATCHES #58）：+6/+4（原 +4/+4） |
| `BG32_330_G` | Flighty Scout | MINION | 1 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 start_of_combat_summons |
| `BG33_822_G` | Bigwig Bandit | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_rally_minions |
| `BG33_883_G` | Razorfen Vineweaver | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG33_885_G` | Sanguine Refiner | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_rally_minions |
| `BG34_320_G` | The Last One Standing | MINION | 7 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_last_one_standing_buffs_twice_and_improves_in_between；37.2.2 补丁（PATCHES #58）：同普通版，+8/+8、触发两次；提升幅度未确认（questions 第 19 条） |
| `BG34_692_G` | Forsaken Weaver | MINION | 6 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG35_604_G` | Sewer Lord | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_sewer_lord_summons_two_golden_rats；第 5 轮修正：召唤的两只下水道老鼠是金色（PATCHES #54） |
| `BG35_883_G` | Balinda Stonehearth | MINION | 6 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 seafloor_recruiter_and_golden_balinda |
| `BG36_854_G` | Rescue Bot | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 cards_added_to_the_hand_buff_pirates |
| `BG37_019_G` | Hammer Hero | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_hammer_hero_buffs_on_a_lost_shield |
| `BG37_050_G` | Erupting Eyestalk | MINION | 3 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 underrot_infestor_golden_and_erupting_eyestalk_golden |
| `BG37_051_G` | Underrot Infestor | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 underrot_infestor_golden_and_erupting_eyestalk_golden |
| `BG37_400_G` | Patron Gatherer | MINION | 1 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/solo_review_1216.rs 的 patron_gatherer_buffs_the_warband_when_a_summon_fills_it_in_combat |
| `BG37_510_G` | Merciless Warden | MINION | 6 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 merciless_warden_hits_the_highest_health_enemy_with_its_attack；第 4 轮修正：金色复仇触发两次，第二次重新选目标，都在亡语结算之前（PATCHES #45；用户确认，rulings 第 13 条） |
| `BG37_887_G` | Driftaway Djinni | MINION | 3 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 bonus_keyword_listeners；"触发两次"按一次 +6/+8 结算 |
| `BG37_888_G` | Desert Duelist | MINION | 6 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 bonus_keyword_listeners；"触发两次"按一次 +12/+12 结算（只在"每次获得属性值"类监听上与两次 +6/+6 有差别） |
| `BG37_Giant_303_G` | Timewarped Cage Gnawer | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion；同上，施放两次 |
| `BGDUO31_203` | Shifty Snake | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 teammate_only_deathrattles_and_avenges_give_us_nothing |
| `BGDUO31_208` | San'layn Scribe | MINION | 4 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 sanlayn_scribe_grows_when_another_scribe_dies |
| `BGDUO_701` | C'Thrax Wrecker | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 cthrax_wrecker_buffs_the_deity_with_rally_and_deathrattle |
| `BG_TTN_401_G` | Ancestral Automaton | MINION | 2 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_ancestral_automaton_counts_other_automatons；37.2.2 补丁（PATCHES #58）：+8/+4（原 +6/+4） |
| `TB_BaconShop_HERO_39_Buddy_G` | Titanic Guardian | MINION | 3 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `TB_BaconShop_HERO_41_Buddy_G` | Sr. Tomb Diver | MINION | 1 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconUps_045` | Brann Bronzebeard | MINION | 5 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 golden_brann_triggers_battlecries_three_times |
| `TB_BaconUps_159` | Crackling Cyclone | MINION | 1 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconUps_166` | Wildfire Elemental | MINION | 3 | 是 | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 wildfire_elemental_excess_damage |
| `BG37_Giant_531` | Timewarped Spawn of N'Zoth | MINION | 5 |  | 3884 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_spawn_of_nzoth_gives_its_attack_to_the_deity；37.2.2 补丁（PATCHES #58）：亡语只把最大攻击力给神祇（原为攻击力和生命值） |
| `BG27_017` | Obsidian Ravager | MINION | 7 |  | 3295 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion |
| `BG36_111` | Sha of Fear | MINION | 7 |  | 2518 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG34_Giant_609` | Timewarped Ghoul-acabra | MINION | 5 |  | 2485 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners；仅按卡面（PATCHES #18） |
| `BG25_003` | Relentless Sentry | MINION | 3 |  | 2445 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 relentless_sentry_and_hungering_abomination_avenge |
| `BG26_RLK_833` | Foul Egg | MINION | 1 |  | 2412 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 small_undead_deathrattles；第 4 轮修正：小鸡是亡灵兼野兽（PATCHES #47） |
| `BG26_RLK_824` | Arms Dealer | MINION | 1 |  | 2372 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；仅按卡面（PATCHES #18） |
| `BG33_115` | Ride-or-Die | MINION | 2 |  | 2327 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 reborn_listeners_jelly_belly_and_ride_or_die；仅按卡面（PATCHES #22） |
| `BG26_GIL_513` | Lost Spirit | MINION | 1 |  | 2321 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 titus_repeats_deathrattles；仅按卡面（PATCHES #18） |
| `BG_RLK_957` | Wailing Banshee | MINION | 1 |  | 2284 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 small_undead_deathrattles；仅按卡面（PATCHES #18） |
| `BG26_tt_004` | Flesheating Ghoul | MINION | 2 |  | 2275 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners；仅按卡面（PATCHES #18） |
| `BG26_361` | Plagued Tidewalker | MINION | 4 |  | 2156 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG34_Giant_314` | Timewarped Poet | MINION | 5 |  | 2043 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG25_009` | Eternal Summoner | MINION | 5 |  | 1765 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 undead_deathrattles_nightmare_and_eternal_summoner |
| `BG28_304` | Moroes, Steward of Death | MINION | 5 |  | 1710 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 small_undead_deathrattles；仅按卡面（PATCHES #18） |
| `BG34_Giant_327` | Timewarped Peggy | MINION | 5 |  | 1572 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 cards_added_to_the_hand_buff_pirates |
| `BG37_181` | Timewarped Mecherel | MINION | 5 |  | 1534 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathswarmer_and_mecherel |
| `BG34_Giant_362` | Timewarped Goldrinn | MINION | 5 |  | 1103 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG34_Giant_328` | Timewarped Tide Razor | MINION | 5 |  | 1058 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BG34_Giant_321` | Timewarped Mrrrglr | MINION | 5 |  | 942 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects；仅按卡面（PATCHES #21） |
| `BG34_Giant_595` | Timewarped Tamuzo | MINION | 5 |  | 913 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners |
| `BG34_Giant_644` | Timewarped Gemsplitter | MINION | 5 |  | 909 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG25_807t` | Rusted Reggie | MINION | 1 |  | 412 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG25_807t3` | Baltharak | MINION | 1 |  | 401 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG25_807t2` | Magtheridon Prime | MINION | 1 |  | 392 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG37_Giant_894` | Timewarped Phalanx | MINION | 5 |  | 243 | 对照卡面核对（非实战）；第 3 轮单元测试 tests/cards_round3.rs 的 phalanx_deathrattle_uses_its_logged_buff（PATCHES #21、#42）；仅按卡面：亡语数值的"提升"没有找到日志标签，按卡面 +2/+2（PATCHES #21） |
| `BG25_HERO_100_Buddy` | Festergut | MINION | 4 |  | 201 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `TB_BaconShop_HERO_52_Buddy` | Sinestra | MINION | 2 |  | 200 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG25_807t4` | Shield of the Legion | MINION | 1 |  | 197 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG20_HERO_282_Buddy` | Monstrosity | MINION | 4 |  | 145 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG31_HERO_802pt7` | Mothership | MINION | 5 |  | 137 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG27_513` | Tide Oracle Morgl | MINION | 7 |  | 105 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG31_801` | Forest Rover | MINION | 2 |  | 97 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG36_200` | Flittering Bat | MINION | 1 |  | 97 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `TB_BaconShop_HERO_702_Buddy` | Mawsworn Soulkeeper | MINION | 4 |  | 97 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG31_803` | Buzzing Vermin | MINION | 1 |  | 94 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `TB_BaconShop_HERO_17_Buddy` | Elementium Squirrel Bomb | MINION | 4 |  | 93 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG36_207` | Wolf Pup | MINION | 3 |  | 91 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `TB_BaconShop_HERO_95_Buddy` | Wandering Treant | MINION | 4 |  | 89 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_208` | Deathstrider | MINION | 6 |  | 88 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_202` | Tasty Lobster | MINION | 3 |  | 82 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG27_023` | Murcules | MINION | 2 |  | 80 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 hand_buffs_from_kills_show_on_the_summoned_hand_minion |
| `BG36_210` | Hoarding Hyena | MINION | 4 |  | 78 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG25_008` | Eternal Knight | MINION | 2 |  | 75 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG36_211` | Cage Gnawer | MINION | 4 |  | 69 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_209` | Ravaging Scorpid | MINION | 6 |  | 67 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BGS_034` | Bronze Warden | MINION | 2 |  | 58 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG35_342` | Falling Sky Golem | MINION | 6 |  | 56 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG36_241` | Crimson Vindicator | MINION | 6 |  | 52 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG36_104` | Dark Puppeteer | MINION | 6 |  | 51 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG35_881` | Leyline Surfacer | MINION | 4 |  | 50 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 leyline_surfacer_gets_an_arcane_absorption；37.2.2 补丁（PATCHES #58）：回归卡池。亡语和（被触发的）战吼各使手牌加一张；奥术吸收本身只在酒馆阶段施放 |
| `BG20_HERO_201_Buddy` | Master Gadrin | MINION | 4 |  | 48 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `BG36_849` | Heroic Broodmother | MINION | 6 |  | 48 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `TB_BaconShop_HERO_33_Buddy` | Mishmash | MINION | 3 |  | 48 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 mishmash_copies_what_the_amalgam_gains；"你的融合怪"按任何全类型随从算（上游做法；questions 第 15 条） |
| `BG30_125` | Cadaver Caretaker | MINION | 3 |  | 47 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG31_809` | Turquoise Skitterer | MINION | 5 |  | 47 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG34_171` | Conveyor Construct | MINION | 4 |  | 47 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG36_103` | N'raqi Sapper | MINION | 5 |  | 47 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG36_318` | Faceless Converter | MINION | 5 |  | 47 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 faceless_converter_buffs_the_deity |
| `BG33_430` | Prodigious Tusker | MINION | 2 |  | 43 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_242` | Bronze Timewalker | MINION | 4 |  | 43 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG29_888` | Glim Guardian | MINION | 1 |  | 42 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG33_155` | Devout Hellcaller | MINION | 3 |  | 42 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG31_HERO_801pt` | Battlecruiser | MINION | 1 |  | 38 | 对照卡面核对（非实战）；第 3 轮单元测试 tests/cards_round3.rs 的 battlecruiser_yamato_cannons_shoot_the_highest_max_health_enemy、battlecruiser_ballistics_reactor_and_ultra_capacitor（PATCHES #33）；仅按 Firestone 模拟器的规则（规则参考，未复制代码）：升级都在附魔上，存档里没有出现过战列巡航舰（PATCHES #33） |
| `BG32_880` | Friendly Geist | MINION | 4 |  | 36 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG33_300` | All-Seeing Elder | MINION | 4 |  | 36 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier；仅按卡面（PATCHES #21） |
| `BG29_816` | Roaring Recruiter | MINION | 3 |  | 34 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `TB_BaconShop_HERO_22_Buddy` | Arfus | MINION | 2 |  | 34 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 reborn_listeners_of_the_middle_tier |
| `BG33_318` | Bile Spitter | MINION | 5 |  | 33 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG31_810` | Ultraviolet Ascendant | MINION | 6 |  | 32 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `BG36_515` | Snazzy Phantom | MINION | 6 |  | 31 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 reborn_listeners_of_the_middle_tier |
| `BG22_HERO_001_Buddy` | Spirit Raptor | MINION | 1 |  | 29 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 spirit_raptor_calls_upon_the_remembered_elements |
| `BG36_364` | Hopebringer | MINION | 5 |  | 28 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `BG36_848` | Lichling Hoarder | MINION | 5 |  | 28 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 lichling_hoarder_gets_a_copy_after_three_deaths；原始版复制按用户裁定改为普通版基础身材（rulings 第 7 条，PATCHES #31）；存档里没有复仇过 |
| `BG32_324` | Drustfallen Butcher | MINION | 5 |  | 27 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG36_102` | De-volition-ist | MINION | 5 |  | 27 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_108` | Vicious Mindslasher | MINION | 3 |  | 27 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG34_405` | Relentless Deflector | MINION | 3 |  | 26 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 avenges_of_the_middle_tier |
| `BG36_360t9` | Dark Paradox | MINION | 6 |  | 25 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG23_HERO_201_Buddy` | Tamuzo | MINION | 5 |  | 24 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG32_341` | Humon'gozz | MINION | 4 |  | 21 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG33_828` | Ship Master Eudora | MINION | 5 |  | 21 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG36_514` | Barrier Banshee | MINION | 5 |  | 21 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 reborn_listeners_of_the_middle_tier |
| `BGS_040` | Nadina the Red | MINION | 6 |  | 21 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG28_741` | Charging Czarina | MINION | 5 |  | 19 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG31_HERO_811t4` | Hydralisk | MINION | 1 |  | 19 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens；仅按卡面（PATCHES #21） |
| `BG34_403` | Eternal Tycoon | MINION | 5 |  | 19 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 avenges_of_the_middle_tier |
| `BG31_HERO_811t10` | Ultralisk | MINION | 3 |  | 13 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t2` | Zergling | MINION | 1 |  | 12 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 start_of_combat_summons；仅按卡面（PATCHES #21） |
| `BG22_HERO_305_Buddy` | Many Whelps | MINION | 3 |  | 9 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 many_whelps_grows_when_a_whelp_is_summoned |
| `BGFYM_009` | N'Zoth | MINION | 1 |  | 9 | 对照卡面核对（非实战）：神明按种类设置，不按卡牌编号；单元测试 tests/cards_round5_a.rs 的 nzoth_goes_back_to_sleep_and_wakes_after_three_more_aberrations |
| `BG26_350` | Bassgill | MINION | 3 |  | 8 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 bassgill_summons_the_highest_health_murloc_from_hand |
| `BG31_HERO_811t8` | Viper | MINION | 3 |  | 6 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG36_360t4` | Dark Paradox | MINION | 5 |  | 6 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords；第 5 轮新实现：自带的圣盾承受 3 次伤害才破（PATCHES #52）；复生回来的圣盾仍按一次算 |
| `BG31_HERO_811t5` | Baneling | MINION | 2 |  | 5 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 baneling_deals_its_attack_on_death；仅按卡面（PATCHES #21） |
| `TB_BaconShop_HP_033t_SKIN_D` | Abominable Amalgam | MINION | 1 |  | 5 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG23_HERO_201pt4` | Ozumat's Tentacle | MINION | 1 |  | 3 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG31_HERO_811t6` | Mutalisk | MINION | 2 |  | 3 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 lurker_mutalisk_and_duskmaw；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t7` | Lurker | MINION | 2 |  | 3 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords；仅按卡面（PATCHES #21） |
| `BG23_HERO_201pt3` | Ozumat's Tentacle | MINION | 1 |  | 2 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG34_Giant_332` | Timewarped Embalmer | MINION | 3 |  | 2 | 对照卡面核对（非实战）；第 3 轮单元测试 tests/cards_round3.rs 的 embalmer_gives_reborn_to_its_remaining_summons（PATCHES #40，questions 第 8 条）；剩余次数取 TAG_SCRIPT_DATA_NUM_1（规则参考 Firestone），存档里没有上场样本（PATCHES #40） |
| `BG23_HERO_201pt6` | Ozumat's Tentacle | MINION | 1 |  | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 keyword_only_cards_carry_their_keywords |
| `BG34_925` | Seafloor Recruiter | MINION | 4 |  | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 seafloor_recruiter_and_golden_balinda |
| `BG34_Giant_088` | Timewarped Promo-Drake | MINION | 5 |  | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 start_of_combat_buffs |
| `BG34_Giant_599` | Timewarped Whirl-O-Tron | MINION | 5 |  | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 whirl_o_tron_copies_the_two_left_most_deathrattles |
| `BG34_PreMadeChamp_020` | Timewarped Duskmaw | MINION | 5 |  | 1 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 lurker_mutalisk_and_duskmaw |
| `BG20_101_G` | Roadboar | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_cards_that_put_cards_into_the_hand |
| `BG20_HERO_201_Buddy_G` | Master Gadrin | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `BG20_HERO_282_Buddy_G` | Monstrosity | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG21_HERO_030_Buddy_G` | Piloted Whirl-O-Tron | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 whirl_o_tron_copies_the_two_left_most_deathrattles |
| `BG21_HERO_030t_G` | Sneed's New Shredder | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 sneeds_new_shredder_summons_from_the_hand |
| `BG22_402_G` | Mantid Queen | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG22_HERO_001_Buddy_G` | Spirit Raptor | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 spirit_raptor_calls_upon_remembered_elements |
| `BG22_HERO_305_Buddy_G` | Many Whelps | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 listeners_rot_hide_gnoll_many_whelps_and_sentry |
| `BG23_017_G` | Sanguine Champion | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_sanguine_champion_improves_blood_gems_by_two_two；第 5 轮修正：鲜血宝石额外 +2/+2（上游是 +4/+2，PATCHES #51） |
| `BG23_318_G` | Leeroy the Reckless | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_leeroy_destroys_its_killer |
| `BG23_HERO_201_Buddy_G` | Tamuzo | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG23_HERO_201pt2_G` | Ozumat's Tentacle | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG23_HERO_201pt3_G` | Ozumat's Tentacle | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG23_HERO_201pt4_G` | Ozumat's Tentacle | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG23_HERO_201pt6_G` | Ozumat's Tentacle | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG23_HERO_201pt_G` | Ozumat's Tentacle | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG24_500_G` | Amber Guardian | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight |
| `BG25_003_G` | Relentless Sentry | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 listeners_rot_hide_gnoll_many_whelps_and_sentry |
| `BG25_005_G` | Jelly Belly | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 reborn_listeners_jelly_belly_and_ride_or_die；仅按卡面（PATCHES #18） |
| `BG25_008_G` | Eternal Knight | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG25_009_G` | Eternal Summoner | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 undead_deathrattles_nightmare_and_eternal_summoner |
| `BG25_010_Gt` | Helping Hand | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `BG25_013` | Rot Hide Gnoll | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 listeners_rot_hide_gnoll_many_whelps_and_sentry |
| `BG25_013_G` | Rot Hide Gnoll | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 listeners_rot_hide_gnoll_many_whelps_and_sentry |
| `BG25_014_G` | Hungering Abomination | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 relentless_sentry_and_hungering_abomination_avenge |
| `BG25_016_G` | Sin'dorei Straight Shot | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG25_032_G` | Peggy Sturdybone | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 cards_added_to_the_hand_buff_pirates；同上（PATCHES #49）；"触发两次"的两次各自独立选目标 |
| `BG25_807t2_G` | Magtheridon Prime | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG25_807t3_G` | Baltharak | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG25_807t4_G` | Shield of the Legion | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG25_807t_G` | Rusted Reggie | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG25_HERO_100_Buddy_G` | Festergut | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BG25_HERO_103_Buddy_G` | Shadowy Construct | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `BG26_160_G` | Prickly Piper | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_prickly_piper_improves_blood_gems_by_two_attack |
| `BG26_350_G` | Bassgill | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_bassgill_summons_two_murlocs_from_the_hand |
| `BG26_354_G` | Choral Mrrrglr | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_start_of_combat_stat_effects |
| `BG26_361_G` | Plagued Tidewalker | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG26_800_G` | Manasaber | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_manasaber_summons_four_cublings；第 5 轮修正：召唤四只 0/1 豹宝宝（上游是两只 0/2，PATCHES #51；questions 第 17 条） |
| `BG26_800_Gt` | Cubling | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG26_802_G` | Banana Slamma | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners |
| `BG26_805_G` | Humming Bird | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；同上 |
| `BG26_867_G` | Three Lil' Quilboar | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_deathrattles_that_buff |
| `BG27_005_G` | Timecap'n Hooktail | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG27_017_G` | Obsidian Ravager | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion |
| `BG27_023_G` | Murcules | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 hand_buffs_from_kills_show_on_the_summoned_hand_minion |
| `BG27_513_G` | Tide Oracle Morgl | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 hand_buffs_from_kills_show_on_the_summoned_hand_minion |
| `BG28_304_G` | Moroes, Steward of Death | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 small_undead_deathrattles；仅按卡面（PATCHES #18） |
| `BG28_306_G` | Steadfast Spirit | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG28_309_G` | Mummifier | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_deathrattles_that_buff |
| `BG28_583_G` | Geomagus Roogug | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_deathrattles_and_roogug |
| `BG28_741_G` | Charging Czarina | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG29_813_G` | Persistent Poet | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG29_816_G` | Roaring Recruiter | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG29_888_G` | Glim Guardian | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG30_125_G` | Cadaver Caretaker | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG31_801_G` | Forest Rover | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG31_803_G` | Buzzing Vermin | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG31_809_G` | Turquoise Skitterer | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG31_810_G` | Ultraviolet Ascendant | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `BG31_835_G` | Deathly Striker | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathly_striker_summons_the_undead_it_got |
| `BG31_999_G` | Stitched Salvager | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_stitched_salvager_destroys_both_neighbors_and_brings_them_back；同上，两侧各一个 |
| `BG31_HERO_801pt_G` | Battlecruiser | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_battlecruiser_reads_its_upgrades_like_the_normal_one；同上，金色与普通相同处理（PATCHES #33） |
| `BG31_HERO_802pt1_G` | Carrier | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 carrier_summons_an_interceptor_by_card_id；同上，缺省 14/14、每次 +14/+14（PATCHES #28） |
| `BG31_HERO_802pt4_G` | Immortal | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_start_of_combat_stat_effects |
| `BG31_HERO_802pt5_G` | Void Ray | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens；仅按卡面：金色 +10（PATCHES #13） |
| `BG31_HERO_802pt7_G` | Mothership | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG31_HERO_802pt_G` | Colossus | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_colossus_damages_the_targets_neighbors；仅按卡面：金色按自身 TAG_SCRIPT_DATA_NUM_2 取值，缺省 4（PATCHES #13） |
| `BG31_HERO_811t10_G` | Ultralisk | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t2_G` | Zergling | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_zergling_summons_two_copies；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t4_G` | Hydralisk | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t5_G` | Baneling | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_deathrattles_that_buff；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t6_G` | Mutalisk | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_zerg_tokens_mutalisk_lurker_and_viper；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t7_G` | Lurker | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens；仅按卡面（PATCHES #21） |
| `BG31_HERO_811t8_G` | Viper | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 keyword_only_cards_and_tokens |
| `BG32_172_G` | Auto Assembler | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 auto_assembler_summons_an_automaton_that_counts_the_earlier_ones |
| `BG32_324_G` | Drustfallen Butcher | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG32_341_G` | Humon'gozz | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG32_820_G` | Firescale Hoarder | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_cards_that_put_cards_into_the_hand |
| `BG32_822_G` | Fire-forged Evoker | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_start_of_combat_stat_effects；金色按自身 TAG_SCRIPT_DATA_NUM_1/2 取值（不乘 2），未见实战样本（PATCHES #10） |
| `BG32_880_G` | Friendly Geist | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG33_115_G` | Ride-or-Die | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 reborn_listeners_jelly_belly_and_ride_or_die；仅按卡面（PATCHES #22） |
| `BG33_155_G` | Devout Hellcaller | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG33_300_G` | All-Seeing Elder | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier；仅按卡面（PATCHES #21） |
| `BG33_318_G` | Bile Spitter | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG33_430_G` | Prodigious Tusker | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG33_828_G` | Ship Master Eudora | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG33_884_G` | Bloodsnout Warlord | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 rally_attackers_underdog_and_bloodsnout_warlord |
| `BG33_924_G` | Blue Whelp | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 golden_blue_whelp_improves_tavern_spells |
| `BG34_142_G` | Costume Enthusiast | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight |
| `BG34_171_G` | Conveyor Construct | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG34_175_G` | Junk Jouster | MINION | 5 |  | 0 | 同上（第 5 轮）；同上 |
| `BG34_319_G` | Highkeeper Ra | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BG34_322_G` | Stalwart Kodo | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_b.rs 的 stalwart_kodo_buffs_summoned_minions |
| `BG34_403_G` | Eternal Tycoon | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 avenges_of_the_middle_tier |
| `BG34_405_G` | Relentless Deflector | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 avenges_deflector_duskmaw_and_lichling |
| `BG34_604_G` | Heroic Underdog | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 rally_attackers_underdog_and_bloodsnout_warlord |
| `BG34_690_G` | Plaguerunner | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 undead_attack_for_the_game_plaguerunner_and_caretaker；37.2.2 补丁（PATCHES #58）：亡灵 +6 攻击力（原 +4） |
| `BG34_925_G` | Seafloor Recruiter | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 rallies_of_timewarped_and_golden_minions |
| `BG34_Giant_017_G` | Timewarped Scourfin | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 summons_from_the_hand；同上，+14/+14（PATCHES #30） |
| `BG34_Giant_041_G` | Timewarped Greenskeeper | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 rallies_of_timewarped_and_golden_minions；仅按卡面：金色触发两次（PATCHES #11） |
| `BG34_Giant_042_G` | Timewarped Chameleon | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_chameleon_becomes_a_copy_of_the_minion_to_its_left；第 4 轮新实现：变成左边随从的金色复制，金色版没有实战样本（PATCHES #48） |
| `BG34_Giant_064_G` | Timewarped Whelp Smuggler | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners |
| `BG34_Giant_069_G` | Timewarped Piper | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG34_Giant_071_G` | Timewarped Bassgill | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 summons_from_the_hand |
| `BG34_Giant_074t_G` | Timewarped Nellie's Ship | MINION | 3 |  | 0 | 同 BG34_Giant_074t（船员数不同，亡语相同；tests/cards_round3.rs 的 nellies_ship_summons_and_gets_its_logged_crew）；同上（PATCHES #39） |
| `BG34_Giant_081_G` | Timewarped Deathswarmer | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathswarmer_and_mecherel |
| `BG34_Giant_088_G` | Timewarped Promo-Drake | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 start_of_combat_of_golden_timewarped_minions |
| `BG34_Giant_102_G` | Timewarped Bonker | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `BG34_Giant_110_G` | Timewarped Sea Glass | MINION | 5 |  | 0 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 timewarped_sea_glass_has_no_divine_shield_any_more |
| `BG34_Giant_202_G` | Timewarped Saurolisk | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners；仅按卡面（PATCHES #18） |
| `BG34_Giant_306_G` | Timewarped Jazzer | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG34_Giant_314_G` | Timewarped Poet | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 keyword_only_cards_carry_their_keywords |
| `BG34_Giant_321_G` | Timewarped Mrrrglr | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects；仅按卡面（PATCHES #21） |
| `BG34_Giant_327_G` | Timewarped Peggy | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 cards_added_to_the_hand_buff_pirates |
| `BG34_Giant_328_G` | Timewarped Tide Razor | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BG34_Giant_331_G` | Timewarped Warghoul | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords；仅按卡面：两侧都触发（PATCHES #15） |
| `BG34_Giant_332_G` | Timewarped Embalmer | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 summon_listeners_embalmer_deflect_o_bot_and_tormentor；同上，缺省 2 次（PATCHES #40） |
| `BG34_Giant_342_G` | Timewarped Hag | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 start_of_combat_of_golden_timewarped_minions；仅按卡面：两侧的亡灵（PATCHES #15） |
| `BG34_Giant_362_G` | Timewarped Goldrinn | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG34_Giant_370_G` | Timewarped Hawkstrider | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 start_of_combat_of_golden_timewarped_minions |
| `BG34_Giant_580_G` | Timewarped Ragnaros | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG34_Giant_581_G` | Timewarped Hyena | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners |
| `BG34_Giant_590_G` | Timewarped Festergut | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `BG34_Giant_595_G` | Timewarped Tamuzo | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners |
| `BG34_Giant_597_G` | Timewarped Immortal | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG34_Giant_599_G` | Timewarped Whirl-O-Tron | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 whirl_o_tron_golden_copies_two_deathrattles_twice |
| `BG34_Giant_608_G` | Timewarped Lil' Quilboar | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_deathrattles_and_roogug |
| `BG34_Giant_609_G` | Timewarped Ghoul-acabra | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 death_and_deathrattle_listeners；仅按卡面（PATCHES #18） |
| `BG34_Giant_618_G` | Timewarped Caretaker | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 undead_attack_for_the_game_plaguerunner_and_caretaker |
| `BG34_Giant_644_G` | Timewarped Gemsplitter | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 blood_gem_size_changes_in_combat |
| `BG34_Giant_679_G` | Timewarped Chimera | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 chimera_golden_buffs_one_minion_of_each_type_twice |
| `BG34_Giant_680_G` | Timewarped Collector | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion |
| `BG34_Giant_684_G` | Timewarped Mythrax | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG34_PreMadeChamp_004_G` | Timewarped Jungle King | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；同上 |
| `BG34_PreMadeChamp_020_G` | Timewarped Duskmaw | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 avenges_deflector_duskmaw_and_lichling |
| `BG35_341_G` | Enchanted Sentinel | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG35_342_G` | Falling Sky Golem | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG35_602_G` | Lurking Leviathan | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 beast_summon_listeners；37.2.2 补丁（PATCHES #58）：每次提升 +6 攻击力（原 +4） |
| `BG35_814_G` | Scarlet Survivor | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 scarlet_survivor_golden_gets_divine_shield_at_six_attack |
| `BG35_881_G` | Leyline Surfacer | MINION | 4 |  | 0 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 leyline_surfacer_gets_an_arcane_absorption；同上，两张 |
| `BG36_102_G` | De-volition-ist | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_103_G` | N'raqi Sapper | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 deathrattles_and_avenges_that_put_cards_into_the_hand |
| `BG36_104_G` | Dark Puppeteer | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG36_108_G` | Vicious Mindslasher | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 tavern_spell_modifiers_of_the_middle_tier |
| `BG36_109_G` | The Shadow of Doubt | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 deity_buffs_from_golden_cards；37.2.2 补丁（PATCHES #58）：神祇 +10/+10（原 +8/+10） |
| `BG36_111_G` | Sha of Fear | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 tavern_spell_listeners_fire_for_each_blessing_cast_in_combat |
| `BG36_113_G` | Drifting Sacrifice | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `BG36_116_G` | Underrot Spawn | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 underrot_spawn_golden_summons_two_tentacles_then_buffs |
| `BG36_200_G` | Flittering Bat | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG36_202_G` | Tasty Lobster | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `BG36_207_G` | Wolf Pup | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG36_208_G` | Deathstrider | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_209_G` | Ravaging Scorpid | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG36_210_G` | Hoarding Hyena | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG36_211_G` | Cage Gnawer | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `BG36_241_G` | Crimson Vindicator | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG36_242_G` | Bronze Timewalker | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG36_245_G` | Runic Arcanist | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 start_of_combat_of_golden_timewarped_minions |
| `BG36_318_G` | Faceless Converter | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 faceless_converter_buffs_the_deity |
| `BG36_333_G` | Jailbird Juggernaut | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 rallies_of_timewarped_and_golden_minions |
| `BG36_360_Gt4` | Dark Paradox | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords；第 5 轮新实现：自带的圣盾承受 4 次伤害才破（PATCHES #52） |
| `BG36_360_Gt9` | Dark Paradox | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `BG36_364_G` | Hopebringer | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `BG36_514_G` | Barrier Banshee | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 reborn_listeners_of_the_middle_tier |
| `BG36_515_G` | Snazzy Phantom | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 reborn_listeners_of_the_middle_tier |
| `BG36_620_G` | Boom-in-a-Box | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 humming_bird_amber_guardian_boom_box_and_costume_enthusiast_open_the_fight |
| `BG36_848_G` | Lichling Hoarder | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 avenges_deflector_duskmaw_and_lichling；同上，2 张（PATCHES #31） |
| `BG36_849_G` | Heroic Broodmother | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 rallies_of_the_middle_tier |
| `BG37_034_G` | Voidtouched Geopriestess | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 bonus_keyword_listeners；同上 |
| `BG37_042_G` | Crypt Crawler | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 crypt_crawler_golden_mission；使命每场战斗从 15 开始计（37.2.2 由 18 改为 15），没有读跨回合的进度（questions 第 18 条） |
| `BG37_049_G` | Tainted Tormentor | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 summon_listeners_embalmer_deflect_o_bot_and_tormentor |
| `BG37_054_G` | Vindictive Preacher | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 sha_of_fear_and_preacher_buff_the_deity |
| `BG37_176_G` | Timewarped Hardlight | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `BG37_181_G` | Timewarped Mecherel | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathswarmer_and_mecherel |
| `BG37_324_G` | Loti, Devilsaur Form | MINION | 5 |  | 0 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 mission_thresholds；同上，获得两张 |
| `BG37_515_G` | Timewarped Replicator | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_replicator_discards_two_cards_to_summon_another |
| `BG37_863_G` | Greymist Infiltrator | MINION | 4 |  | 0 | 对照 37.2.2 补丁后的卡面核对（非实战）；单元测试 tests/cards_patch_37_2_2.rs 的 greymist_infiltrator_counts_the_damage_it_deals；同上，获得两张 |
| `BG37_876_G` | Shackled Shade | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 shackled_shade_counts_deathrattle_minions_only |
| `BG37_Giant_172_G` | Timewarped Bubblebot | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_start_of_combat_effects |
| `BG37_Giant_300_G` | Timewarped Rylak | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 kalecgos_buffs_dragons_when_a_battlecry_triggers_in_combat |
| `BG37_Giant_528_G` | Timewarped Converter | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 deity_buffs_from_golden_cards；同上，金色 +6/+6 |
| `BG37_Giant_531_G` | Timewarped Spawn of N'Zoth | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_spawn_of_nzoth_gives_its_attack_to_the_deity；同上，两次 |
| `BG37_Giant_534_G` | Timewarped Eye of Go'rath | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 start_of_combat_of_golden_timewarped_minions |
| `BG37_Giant_820_G` | Timewarped Sergeant | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 sergeant_golden_gives_six_health_and_improves；仅按卡面：金色每次 +6（PATCHES #14） |
| `BG37_Giant_822_G` | Timewarped Nightmare | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 undead_deathrattles_nightmare_and_eternal_summoner |
| `BG37_Giant_894_G` | Timewarped Phalanx | MINION | 5 |  | 0 | 同 BG37_Giant_894（tests/cards_round3.rs 的 phalanx_deathrattle_uses_its_logged_buff）；仅按卡面：同上，+4/+4（PATCHES #21） |
| `BG37_Giant_900_G` | Timewarped Amalgadon | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 timewarped_amalgadon_has_its_keywords_and_two_plants |
| `BGDUO31_203_G` | Shifty Snake | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 teammate_only_effects_put_nothing_into_our_hand |
| `BGDUO31_208_G` | San'layn Scribe | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 sanlayn_scribe_grows_when_another_scribe_dies |
| `BGDUO_112_G` | Grave Narrator | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 teammate_only_effects_put_nothing_into_our_hand |
| `BGDUO_125` | Sandy | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 sandy_has_no_teammate_in_a_solo_fight |
| `BGDUO_125_G` | Sandy | MINION | 7 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 sandy_has_no_teammate_in_a_solo_fight |
| `BGDUO_701_G` | C'Thrax Wrecker | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_a.rs 的 cthrax_wrecker_buffs_the_deity_with_rally_and_deathrattle |
| `BGFYM_000_G` | C'Thun | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 golden_deities |
| `BGFYM_009_G` | N'Zoth | MINION | 1 |  | 0 | 对照卡面核对（非实战）：神明按种类设置，不按卡牌编号；单元测试 tests/cards_round5_c.rs 的 golden_deities |
| `BGFYM_011_G` | Y'Shaarj | MINION | 1 |  | 0 | 对照卡面核对（非实战）：神明按种类设置，不按卡牌编号；单元测试 tests/cards_round5_c.rs 的 golden_deities |
| `BG_EX1_170_G` | Emperor Cobra | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconShop_HERO_08_Buddy_G` | Eclipsion Illidari | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 attack_effects_ravager_collector_cage_gnawer_and_eclipsion |
| `TB_BaconShop_HERO_14_Buddy_G` | Elder Taggawag | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 start_of_combat_of_the_middle_tier |
| `TB_BaconShop_HERO_17_Buddy_G` | Elementium Squirrel Bomb | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `TB_BaconShop_HERO_22_Buddy_G` | Arfus | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 reborn_listeners_of_the_middle_tier |
| `TB_BaconShop_HERO_29_Buddy_G` | Tentacle of C'Thun | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `TB_BaconShop_HERO_33_Buddy_G` | Mishmash | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 mishmash_golden_gains_twice_what_the_amalgam_gains；同上，获得双倍 |
| `TB_BaconShop_HERO_43_Buddy_G` | Brann's Epic Egg | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 deathrattles_that_summon_and_get_minions |
| `TB_BaconShop_HERO_52_Buddy_G` | Sinestra | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `TB_BaconShop_HERO_702_Buddy_G` | Mawsworn Soulkeeper | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 summoning_deathrattles |
| `TB_BaconShop_HERO_92_Buddy_G` | Baby Y'Shaarj | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buddies_that_react_to_deaths_and_stat_gains |
| `TB_BaconShop_HERO_95_Buddy_G` | Wandering Treant | MINION | 4 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 listeners_on_friendly_attacks |
| `TB_BaconShop_HP_033t_G` | Amalgam | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconShop_HP_033t_SKIN_B_G` | Book-eating Amalgam | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconShop_HP_033t_SKIN_D_G` | Abominable Amalgam | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconUps_057` | Ghastcoiler | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 ghastcoiler_summons_random_deathrattle_minions |
| `TB_BaconUps_085` | Goldrinn, the Great Wolf | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 goldrinn_golden_buffs_beasts_wherever_they_are；37.2.2 补丁（PATCHES #58）：野兽 +12/+12（原 +10/+10），身材 12/12 |
| `TB_BaconUps_087` | Kangor's Apprentice | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 kangors_apprentice_summons_the_first_dead_mech；同上，4 个（PATCHES #31） |
| `TB_BaconUps_109` | Kalecgos, Arcane Aspect | MINION | 5 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4.rs 的 kalecgos_buffs_dragons_when_a_battlecry_triggers_in_combat |
| `TB_BaconUps_123` | Deflect-o-Bot | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconUps_149` | Bronze Warden | MINION | 2 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 keyword_only_tokens |
| `TB_BaconUps_154` | Nadina the Red | MINION | 6 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round4_mid.rs 的 buffing_deathrattles |
| `TB_BaconUps_251` | Deadly Spore | MINION | 3 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 keyword_only_cards_carry_their_keywords |
| `TB_BaconUps_307` | Fish of N'Zoth | MINION | 1 |  | 0 | 对照卡面核对（非实战）；单元测试 tests/cards_round5_c.rs 的 fish_of_nzoth_golden_gains_a_deathrattle_twice |

## 已实现未核对（61 张）

| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |
|---|---|---|---|---|---|---|
| `BG28_573` | Upper Hand | BATTLEGROUND_SPELL | 5 | 是 | 25368 | start of combat: set a random enemy minion's health to 1. |
| `BG34_889` | Brood of Nozdormu | BATTLEGROUND_SPELL | 5 | 是 | 10265 | start of combat: double your left-most minion's attack. |
| `BG20_HERO_100p` | Glory of Combat | HERO_POWER | - | 是 | 0 | after a friendly minion kills an enemy, give it +1 attack permanently. |
| `BG20_HERO_282e2` | Impending Sacrifice | ENCHANTMENT | - | 是 | 0 | deathrattle: give your other minions this minion's stats. |
| `BG22_HERO_305p` | Broodmother | HERO_POWER | - | 是 | 0 | 开战前模式：雏龙大小取技能 TAG_SCRIPT_DATA_NUM_1，同场每只 +1/+1，立即攻击（与 Firestone 一致，PATCHES #41） |
| `BG25_011pe` | Undead Bonus Attack Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text |
| `BG25_HERO_103pe` | Impending Death | ENCHANTMENT | - | 是 | 0 | will be destroyed and reanimated. |
| `BG26_055e` | Nightmare Inside | ENCHANTMENT | - | 是 | 0 | deathrattle: summon a recurring nightmare.；召唤物身份有实战样本（20261206-204011_game14 第 10 回合召唤 BG37_Giant_822）；开战时就带着这条附魔的场次存档里没有（PATCHES #17） |
| `BG26_159pe` | Blood Gem Player Enchant (DNT) | ENCHANTMENT | - | 是 | 0 | recruit-only text |
| `BG26_805pe` | Humming Bird Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | your beasts have increased attack for the rest of this combat. |
| `BG32_172e` | Auto Assembler | ENCHANTMENT | - | 是 | 0 | deathrattle: summon an ancestral automaton. |
| `BG35_341e` | Enchanted Sentinel | ENCHANTMENT | - | 是 | 0 | recruit-only text |
| `BG36_MidGameEffect_000t15e` | Toreth's Blessing | ENCHANTMENT | - | 是 | 0 | this minion's divine shield takes 3 hits to break. |
| `BG36_MidGameEffect_000t16e` | Jaws of Death | ENCHANTMENT | - | 是 | 0 | Start of Combat: Trigger this minion's Deathrattles (finished before first attack) |
| `BG36_MidGameEffect_000t29e` | Death's Embrace | ENCHANTMENT | - | 是 | 0 | has +2/+2 for each deathrattle you've triggered this game. |
| `BG36_MidGameEffect_000t2e2` | Defensive Sacrifice | ENCHANTMENT | - | 是 | 0 | deathrattle: give this minion's max health to another friendly minion. |
| `BG36_MidGameEffect_000t30e` | Spell Siphon | ENCHANTMENT | - | 是 | 0 | Spell Siphon scales dynamically with Tavern spells cast |
| `BG36_MidGameEffect_000t3e2` | Charisma | ENCHANTMENT | - | 是 | 0 | Charisma Rally trigger |
| `BG36_MidGameEffect_000t50e` | Tarecgosa's Blessing | ENCHANTMENT | - | 是 | 0 | recruit-only text |
| `BG36_MidGameEffect_000t61e` | Golemancy | ENCHANTMENT | - | 是 | 0 | deathrattle: summon a golem with this minion's stats. |
| `BG36_MidGameEffect_000t71e` | Hostility | ENCHANTMENT | - | 是 | 0 | start of combat: double this minion's attack. |
| `BG36_MidGameEffect_000t7e2` | Resistance | ENCHANTMENT | - | 是 | 0 | start of combat: double this minion's health. |
| `BG36_MidGameEffect_000t81e` | Transcendence | ENCHANTMENT | - | 是 | 0 | start of combat: triple this minion's stats. |
| `BG36_MidGameEffect_000t9e2` | Admiration | ENCHANTMENT | - | 是 | 0 | start of combat: gain the attack of the minion to the left. |
| `BG36_MidGameEffect_000te2` | Offensive Sacrifice | ENCHANTMENT | - | 是 | 0 | deathrattle: give this minion's attack to another friendly minion. |
| `BG37_321e` | Cunning | ENCHANTMENT | - | 是 | 0 | copied deathrattle from n.；复制来的亡语按被复制的牌的规则；20261206-213315_game4 第 10 回合、20261206-220026_game5 第 9、11 回合复制的招募阶段亡语见 PATCHES #23 |
| `BG_TTN_401pe` | Ancestral Automaton Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | counts the number of ancestral automatons that you've summoned. |
| `TB_BaconShop_HP_061` | ALL Will Burn! | HERO_POWER | - | 是 | 0 | start of combat: give all minions +2 attack permanently. |
| `TB_BaconShop_HP_069` | Wingmen | HERO_POWER | - | 是 | 0 | 开战前模式：单独一个阶段，之后的先手按回放规则（PATCHES #35） |
| `TB_BaconShop_HP_086` | Swatting Insects | HERO_POWER | - | 是 | 0 | start of combat: give your left-most minion windfury, divine shield, and taunt. |
| `BG31_HERO_801ptc6` | Yamato Cannon | BATTLEGROUND_SPELL | 6 |  | 358 | give your battlecruiser "start of combat: deal |
| `BG31_HERO_801ptc4` | Yamato Cannon | BATTLEGROUND_SPELL | 4 |  | 294 | give your battlecruiser "start of combat: deal |
| `BG31_HERO_801ptc5` | Yamato Cannon | BATTLEGROUND_SPELL | 5 |  | 256 | give your battlecruiser "start of combat: deal |
| `BG31_HERO_801ptd4` | Advanced Ballistics | BATTLEGROUND_SPELL | 4 |  | 215 | give your battlecruiser "rally: give your other minions + |
| `BG31_HERO_801ptd6` | Advanced Ballistics | BATTLEGROUND_SPELL | 6 |  | 178 | give your battlecruiser "rally: give your other minions + |
| `BG31_HERO_801ptc2` | Yamato Cannon | BATTLEGROUND_SPELL | 2 |  | 161 | give your battlecruiser "start of combat: deal |
| `BG31_HERO_801pte6` | Caduceus Reactor | BATTLEGROUND_SPELL | 6 |  | 161 | give your battlecruiser "deathrattle: give your left-most minion + |
| `BG31_HERO_801ptc3` | Yamato Cannon | BATTLEGROUND_SPELL | 3 |  | 158 | give your battlecruiser "start of combat: deal |
| `BG31_HERO_801ptd5` | Advanced Ballistics | BATTLEGROUND_SPELL | 5 |  | 155 | give your battlecruiser "rally: give your other minions + |
| `BG31_HERO_801pte4` | Caduceus Reactor | BATTLEGROUND_SPELL | 4 |  | 155 | give your battlecruiser "deathrattle: give your left-most minion + |
| `BG31_HERO_801ptj` | Ultra-Capacitor | BATTLEGROUND_SPELL | 6 |  | 141 | upgrades the Battlecruiser (bgsim patch) |
| `BG31_HERO_801pte5` | Caduceus Reactor | BATTLEGROUND_SPELL | 5 |  | 135 | give your battlecruiser "deathrattle: give your left-most minion + |
| `BG31_HERO_801ptd3` | Advanced Ballistics | BATTLEGROUND_SPELL | 3 |  | 110 | give your battlecruiser "rally: give your other minions + |
| `BG31_HERO_801ptd2` | Advanced Ballistics | BATTLEGROUND_SPELL | 2 |  | 102 | give your battlecruiser "rally: give your other minions + |
| `BG31_HERO_801pte3` | Caduceus Reactor | BATTLEGROUND_SPELL | 3 |  | 91 | give your battlecruiser "deathrattle: give your left-most minion + |
| `BG31_HERO_801pte2` | Caduceus Reactor | BATTLEGROUND_SPELL | 2 |  | 78 | give your battlecruiser "deathrattle: give your left-most minion + |
| `BG31_HERO_801pti` | Missile Pod | BATTLEGROUND_SPELL | 6 |  | 57 | upgrades the Battlecruiser (bgsim patch) |
| `BG31_HERO_801ptc` | Yamato Cannon | BATTLEGROUND_SPELL | 1 |  | 52 | give your battlecruiser "start of combat: deal |
| `BG28_603` | Boon of Beetles | BATTLEGROUND_SPELL | 4 |  | 47 | once you have space in combat, summon two 2/2 beetles and give them taunt. |
| `BG31_HERO_801pte` | Caduceus Reactor | BATTLEGROUND_SPELL | 1 |  | 22 | give your battlecruiser "deathrattle: give your left-most minion + |
| `BG31_HERO_801ptd` | Advanced Ballistics | BATTLEGROUND_SPELL | 1 |  | 20 | give your battlecruiser "rally: give your other minions + |
| `BG31_889` | Sharing is Caring | BATTLEGROUND_SPELL | 7 |  | 3 | start of combat: your left-most minion gains stats equal to the nearest enemy minion's. |
| `BG22_HERO_001p` | Embrace the Elements | HERO_POWER | - |  | 0 | start of combat: call upon that element. |
| `BG28_603e` | Beetle Swarm | ENCHANTMENT | - |  | 0 | deathrattle: summon a 2/2 beetle.；仅按卡面：亡语召唤一只 2/2 甲虫（享受甲虫加成）；存档里没有出现过（PATCHES #34） |
| `BG31_HERO_801ptce` | Yamato Cannon | ENCHANTMENT | - |  | 0 | start of combat: deal n damage to the highest-health enemy minion.；每个加农炮附魔按自己的 NUM_1 打一发，目标是最大生命值最高的敌方随从（并列随机），它死了才换目标；带导弹仓（BACON_YAMATO_CANNON=1 或 ptie）时每个打两发。多门炮、多艘舰的合并方式 Firestone 作者也不确定（PATCHES #33） |
| `BG31_HERO_801ptde` | Advanced Ballistics | ENCHANTMENT | - |  | 0 | rally: give your other minions +；进击：所有弹道附魔 NUM_1 之和，只加攻击力（PATCHES #33） |
| `BG31_HERO_801ptee` | Caduceus Reactor | ENCHANTMENT | - |  | 0 | deathrattle: give your left-most minion +n/+n.；亡语：所有反应堆附魔 NUM_1 之和，给最左边的存活随从 +X/+X（PATCHES #33） |
| `BG31_HERO_801ptie` | Missile Pod Active | ENCHANTMENT | - |  | 0 | upgrades the Battlecruiser (bgsim patch)；导弹仓的标记附魔，等同战舰的 BACON_YAMATO_CANNON（PATCHES #33） |
| `BG31_HERO_801ptje` | Ultra-Capacitor | ENCHANTMENT | - |  | 0 | reborn with full health and enchantments.；复生时具有阵亡时的攻击力与全部生命值、保留附魔（与时空扭曲魔巫同一实现，PATCHES #15、#33） |
| `TB_BaconShop_HP_037a` | Wax Warband | HERO_POWER | - |  | 0 | start of combat: give a friendly minion of each type +1/+1. |
| `TB_BaconShop_HP_103` | Embrace Your Rage | HERO_POWER | - |  | 0 | start of combat: summon and get a minion of your tier. |

## 部分实现（0 张）

| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |
|---|---|---|---|---|---|---|

## 未实现（4 张）

| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |
|---|---|---|---|---|---|---|
| `BG37_Giant_825` | Timewarped Graverobber | MINION | 3 | 是 | 2841 | untagged combat text: n): destroy another friendly minion to gain "deathrattle: summon that minion" until next turn. |
| `BG31_835e` | Deathly Striker Summon Ench [DNT] | ENCHANTMENT | - | 是 | 0 | summon this minion when the minion that created it dies. |
| `BG37_Giant_825e` | Fading Reflection | ENCHANTMENT | - | 是 | 0 | deathrattle: summon a copy of n. |
| `BG37_Giant_825_G` | Timewarped Graverobber | MINION | 3 |  | 0 | untagged combat text: n): destroy another friendly minion to gain "deathrattle: summon 2 copies of that minion" until next |

## 无战斗效果（1496 张）

| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |
|---|---|---|---|---|---|---|
| `BG28_897` | Tavern Dish Banana | BATTLEGROUND_SPELL | 1 | 是 | 527933 | Tavern spell cast in the Recruit phase；卡面：Give a minion +2/+2. |
| `EBG_Spell_014` | Pointy Arrow | BATTLEGROUND_SPELL | 1 | 是 | 396816 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion +4 Attack. |
| `BG28_503` | Fortify | BATTLEGROUND_SPELL | 1 | 是 | 285075 | Tavern spell cast in the Recruit phase；卡面：Give a minion +3 Health and Taunt. |
| `BG28_814` | Echoing Roar | BATTLEGROUND_SPELL | 3 | 是 | 275386 | Tavern spell cast in the Recruit phase；卡面：Give a friendly minion "At the end of your turn, gain +3/+3." |
| `BG28_518` | Chef's Choice | BATTLEGROUND_SPELL | 2 | 是 | 206646 | Tavern spell cast in the Recruit phase；卡面：Choose a minion. Get a different minion of the same type. |
| `BG28_800` | Careful Investment | BATTLEGROUND_SPELL | 3 | 是 | 205307 | Tavern spell cast in the Recruit phase；卡面：Gain 2 Gold next turn. |
| `BG28_827` | Leaf Through the Pages | BATTLEGROUND_SPELL | 2 | 是 | 203076 | Tavern spell cast in the Recruit phase；卡面：Gain 2 free Refreshes. |
| `BG37_893` | Invocation of Air | BATTLEGROUND_SPELL | 4 | 是 | 190923 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion +5/+5. If it's an Elemental, also give it Windfury until next turn. |
| `BG37_320` | Goldrinn's Blessing | BATTLEGROUND_SPELL | 4 | 是 | 190607 | Tavern spell cast in the Recruit phase；卡面：Your Beasts have +2/+2 this game (wherever they are). |
| `BG37_892` | Invocation of Fire | BATTLEGROUND_SPELL | 3 | 是 | 187055 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion +4/+4. If it's an Elemental, also give it Reborn until next turn. |
| `BG37_890` | Invocation of Water | BATTLEGROUND_SPELL | 5 | 是 | 182397 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion +6/+6. If it's an Elemental, also give it Divine Shield until next turn. |
| `BG37_891` | Invocation of Earth | BATTLEGROUND_SPELL | 2 | 是 | 180855 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion +3/+3. If it's an Elemental, also give it Taunt until next turn. |
| `BG33_815` | Wealthy Bounty | BATTLEGROUND_SPELL | 3 | 是 | 180745 | Tavern spell cast in the Recruit phase；卡面：Gain 2 Gold. |
| `BG33_814` | Friendly Bounty | BATTLEGROUND_SPELL | 3 | 是 | 178681 | Tavern spell cast in the Recruit phase；卡面：Get a random minion of your most common type. |
| `BG37_900` | Unholy Ritual | BATTLEGROUND_SPELL | 3 | 是 | 162574 | bgsim: cast in the Recruit phase; the combat effect is the enchantment BG37_900e (simulated)；卡面：Give an Undead "Deathrattle: Summon one 1/1 Skeleton." |
| `BG28_521` | Planar Telescope | BATTLEGROUND_SPELL | 3 | 是 | 160408 | Tavern spell cast in the Recruit phase；卡面：[x]Discover a minion of your most common type. |
| `BG33_813` | Selfish Bounty | BATTLEGROUND_SPELL | 3 | 是 | 156119 | Tavern spell cast in the Recruit phase；卡面：Give your left-most minion +6/+6. |
| `BG36_624` | Repair Job | BATTLEGROUND_SPELL | 3 | 是 | 153304 | Tavern spell cast in the Recruit phase；卡面：Give a minion +4/+8. |
| `BG33_812` | Hostile Bounty | BATTLEGROUND_SPELL | 3 | 是 | 143072 | Tavern spell cast in the Recruit phase；卡面：Give four friendly minions +4 Attack. |
| `BG33_811` | Healthy Bounty | BATTLEGROUND_SPELL | 3 | 是 | 142937 | Tavern spell cast in the Recruit phase；卡面：Give four friendly minions +4 Health. |
| `BG28_884` | Overconfidence | BATTLEGROUND_SPELL | 3 | 是 | 142514 | recruit-only text；卡面：If you win your next combat, gain 3 Gold. If you tie, gain 1. |
| `BG28_512` | Enchanted Lasso | BATTLEGROUND_SPELL | 1 | 是 | 141378 | Tavern spell cast in the Recruit phase；卡面：Steal a random minion from the Tavern. |
| `BG24_018` | Tortollan Blue Shell | MINION | 4 | 是 | 138452 | recruit-only text；卡面：If you lost your last combat, this minion sells for 5 Gold. |
| `BG28_886` | Staff of Enrichment | BATTLEGROUND_SPELL | 3 | 是 | 132602 | Tavern spell cast in the Recruit phase；卡面：Give minions in the Tavern +2/+2 this game. |
| `BG35_149` | Deepwater Clan | BATTLEGROUND_SPELL | 4 | 是 | 131533 | Tavern spell cast in the Recruit phase；卡面：Give a minion +2/+2. Give your Murlocs +2/+2. |
| `BG34_888` | Tomb Turning | BATTLEGROUND_SPELL | 4 | 是 | 130702 | Tavern spell cast in the Recruit phase；卡面：[x]Discover an Undead. It dies if you play it this turn. |
| `BG28_520` | Tricky Trousers | BATTLEGROUND_SPELL | 3 | 是 | 126769 | Tavern spell cast in the Recruit phase；卡面：Give a minion +1/+2 and Taunt. If it already has Taunt, remove it. |
| `BG32_337` | Seafood Stew | BATTLEGROUND_SPELL | 3 | 是 | 125653 | Tavern spell cast in the Recruit phase；卡面：Give a minion +1/+1. Repeat for each different Bonus Keyword in your warband. |
| `BG28_168` | Shiny Ring | BATTLEGROUND_SPELL | 3 | 是 | 124911 | Tavern spell cast in the Recruit phase；卡面：Give your minions +1/+1. |
| `BG36_880` | Methodical Madness | BATTLEGROUND_SPELL | 4 | 是 | 116481 | Tavern spell cast in the Recruit phase；卡面：[x]Choose a friendly Demon. It consumes 2 random Tavern minions to gain their stats and Bonus Keywords. |
| `BG37_901` | Tumultuous Growth | BATTLEGROUND_SPELL | 4 | 是 | 112841 | Tavern spell cast in the Recruit phase；卡面：Choose a minion. Cast 2 random Tavern spells (targeting it if possible). |
| `BG28_550` | Rodeo Performer | MINION | 5 | 是 | 112086 | recruit-only text；卡面：Battlecry: Discover a Tavern spell. |
| `BG24_715` | Patient Scout | MINION | 2 | 是 | 105805 | recruit-only text；卡面：[x]When you sell this, Discover a Tier 1 minion. (Improves each turn!) |
| `BG36_884` | Weapons Forge | BATTLEGROUND_SPELL | 4 | 是 | 104129 | Tavern spell cast in the Recruit phase；卡面：Get 3 Pointy Arrows. |
| `BG37_894` | Command the Elements | BATTLEGROUND_SPELL | 5 | 是 | 102544 | Tavern spell cast in the Recruit phase；卡面：Get all 4 Elemental Invocations. |
| `BG37_238` | Cut-rate Crewman | MINION | 1 | 是 | 102009 | recruit-only text；卡面：Taunt This costs (2). |
| `BG36_098` | Zoatroid | MINION | 1 | 是 | 99219 | recruit-only text；卡面：When you sell this, get a 1/1 Tentacle. |
| `BG32_860` | Shoalfin Mystic | MINION | 2 | 是 | 97921 | recruit-only text；卡面：[x]When you sell this, your Tavern spells give an    extra +1/+1 this game. |
| `BG37_041` | Patrolling Gargoyle | MINION | 2 | 是 | 97709 | recruit-only text；卡面：Battlecry: Get an Unholy Ritual. |
| `BG22_202` | Tad | MINION | 2 | 是 | 94658 | recruit-only text；卡面：When you sell this, get a random Murloc. |
| `BG28_805` | Strike Oil | BATTLEGROUND_SPELL | 2 | 是 | 92049 | Tavern spell cast in the Recruit phase；卡面：Increase your maximum Gold by 1. |
| `BG28_825` | Defender's Rites | BATTLEGROUND_SPELL | 4 | 是 | 91507 | Tavern spell cast in the Recruit phase；卡面：Give a minion +7/+7 and Taunt. |
| `BG33_890t` | Magicfin Apprentice | MINION | 1 | 是 | 90108 | recruit-only text；卡面：Battlecry: This casts 0. (This minion can't be tripled.) |
| `BG23_016` | Reef Explorer | MINION | 4 | 是 | 88678 | recruit-only text；卡面：Battlecry: Discover a minion of a type you don't control. |
| `BGS_115` | Sellemental | MINION | 2 | 是 | 88175 | recruit-only text；卡面：[x]When you sell this, get a 3/3 Elemental. |
| `BG27_000` | Iron Groundskeeper | MINION | 3 | 是 | 87066 | recruit-only text；卡面：Battlecry: Get 2 copies of Fortify. |
| `BGFYM_002t` | Aberrant Tentacle | MINION | 1 | 是 | 86006 | no rules text |
| `BG37_001` | Obsessive Artisan | MINION | 2 | 是 | 85542 | recruit-only text；卡面：Mission: Buy 5 cards to Discover a Tier 4 minion. (5 left!) |
| `BG36_100` | Wandering Willbreaker | MINION | 2 | 是 | 85541 | recruit-only text；卡面：When you sell this, get 2 random Tavern spells. When you cast one, discard the other. |
| `BG36_640` | Gatekeeper Amalgam | MINION | 6 | 是 | 85540 | recruit-only text；卡面：Whenever you cast a spell on this, it casts Misplaced Tea Set. |
| `BG_DEEP_015` | Prosthetic Hand | MINION | 3 | 是 | 85150 | recruit-only text；卡面：Magnetic, Reborn Can Magnetize to Mechs or Undead. |
| `BG33_817` | Sanctify | BATTLEGROUND_SPELL | 4 | 是 | 84798 | Tavern spell cast in the Recruit phase；卡面：[x]Give your minions with Divine Shield +4/+2. |
| `BG34_330` | Search Through Time | BATTLEGROUND_SPELL | 2 | 是 | 82564 | Tavern spell cast in the Recruit phase；卡面：Discover a minion of your Tier. Lock it in your hand for 1 turn. |
| `BG28_571` | Hasty Excavation | BATTLEGROUND_SPELL | 2 | 是 | 82394 | Tavern spell cast in the Recruit phase；卡面：Gain 1 Gold. This costs Health to buy instead of Gold. |
| `BGS_115t` | Water Droplet | MINION | 1 | 是 | 81010 | no rules text |
| `BG37_311` | Dragonstorm | BATTLEGROUND_SPELL | 6 | 是 | 80622 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Dragons "At the end of your turn, gain +2/+2." |
| `BG36_520` | Bilgewater Breakout | MINION | 2 | 是 | 79449 | recruit-only text；卡面：[x]Battlecry: Get a Lockbox. If you already have one, it opens 1 turn sooner instead. |
| `BG_CFM_315` | Alleycat | MINION | 1 | 是 | 78821 | recruit-only text；卡面：Battlecry: Summon a 1/1 Cat. |
| `EBG_Spell_038` | Lost Staff of Hamuul | BATTLEGROUND_SPELL | 6 | 是 | 78586 | Tavern spell cast in the Recruit phase；卡面：[x]Choose a minion. Refresh the Tavern with minions of its type. |
| `BG37_232` | Ruthless Pursuer | MINION | 3 | 是 | 78202 | recruit-only text；卡面：[x]When you sell this, Refresh the Tavern with two extra Bounties that cost (1). |
| `BG31_330` | Ominous Seer | MINION | 1 | 是 | 77408 | recruit-only text；卡面：Battlecry: The next Tavern spell you buy costs (1) less. |
| `BG34_635t` | Black Chromadrake | MINION | 3 | 是 | 74870 | recruit-only text；卡面：Battlecry: Your Tavern spells give an extra +1 Health this game. |
| `BG34_638t` | Red Chromadrake | MINION | 3 | 是 | 74837 | recruit-only text；卡面：Battlecry: Your Tavern spells give an extra +1 Attack this game. |
| `BG34_634t` | Blue Chromadrake | MINION | 3 | 是 | 74814 | recruit-only text；卡面：[x]Battlecry: Get a random 2-Cost Tavern spell. |
| `BG34_636t` | Green Chromadrake | MINION | 3 | 是 | 74367 | recruit-only text；卡面：Battlecry: Give your other Dragons +1/+3. |
| `BG34_637t` | Bronze Chromadrake | MINION | 3 | 是 | 74201 | recruit-only text；卡面：Battlecry: Give your other Dragons +3/+1. |
| `BG28_845` | Natural Blessing | BATTLEGROUND_SPELL | 4 | 是 | 72214 | Tavern spell cast in the Recruit phase；卡面：Choose a minion. Give all minions that share a type with it +2/+2. |
| `BG28_GIL_836` | Hired Headhunter | BATTLEGROUND_SPELL | 5 | 是 | 67322 | Tavern spell cast in the Recruit phase；卡面：Discover a Battlecry minion. |
| `BGS_123` | Tavern Tempest | MINION | 4 | 是 | 66341 | recruit-only text；卡面：Battlecry: Get a random Elemental. |
| `BG32_821` | Felfire Conjurer | MINION | 6 | 是 | 66019 | recruit-only text；卡面：[x]At the end of your turn, your Tavern spells give an extra +1/+1 this game. |
| `BG20_100` | Razorfen Geomancer | MINION | 1 | 是 | 65987 | recruit-only text；卡面：Battlecry: Get 2 Blood Gems. |
| `BG36_883` | Winner's Bread | BATTLEGROUND_SPELL | 2 | 是 | 65362 | recruit-only text；卡面：[x]Give a minion +2/+3. If you win your next combat, give it another +4/+6 at the start of your next turn. |
| `BG36_305` | Growing Ooze | MINION | 1 | 是 | 65134 | recruit-only text；卡面：[x]If you discard this, give your minions and Deity +2/+1. Improve future Growing Oozes. (Can't be tripled.) |
| `BG28_504` | Recruit a Trainee | BATTLEGROUND_SPELL | 1 | 是 | 64053 | Tavern spell cast in the Recruit phase；卡面：[x]Get a random Tier 1 minion. |
| `BG_BOT_911` | Annoy-o-Module | MINION | 2 | 是 | 63095 | recruit-only text；卡面：Magnetic Divine Shield Taunt |
| `BG31_149` | Bubble Gunner | MINION | 1 | 是 | 61970 | recruit-only text；卡面：Battlecry: Gain a random Bonus Keyword. |
| `BG28_500` | Armor Stash | BATTLEGROUND_SPELL | 5 | 是 | 61378 | Tavern spell cast in the Recruit phase；卡面：Set your Armor to 5. |
| `EBG_Spell_037` | Unmasked Identity | BATTLEGROUND_SPELL | 5 | 是 | 59964 | Tavern spell cast in the Recruit phase；卡面：Discover a new Hero Power. |
| `BG31_815` | Dune Dweller | MINION | 1 | 是 | 59908 | recruit-only text；卡面：[x]Battlecry: Give Elementals in the Tavern +1/+1 this game. |
| `BG33_821` | Shipwrecked Rascal | MINION | 5 | 是 | 59841 | recruit-only text；卡面：Battlecry and Deathrattle: Get a random Bounty. |
| `BG31_816` | Fire Baller | MINION | 2 | 是 | 59405 | recruit-only text；卡面：[x]When you sell this, give your minions +1 Attack. Improve your future Ballers. |
| `BG31_818` | Snow Baller | MINION | 2 | 是 | 56715 | recruit-only text；卡面：[x]When you sell this, give your minions +1 Health. Improve your future Ballers. |
| `BG37_325` | Young Mukla | MINION | 2 | 是 | 56492 | recruit-only text；卡面：Battlecry: Get 2 Tavern Dish Bananas. |
| `BG37_312` | Temple Keeper | MINION | 5 | 是 | 55739 | recruit-only text (Activate)；卡面：[x]Activate (0): Give another minion 2 random Bonus Keywords until next turn. |
| `BG26_147` | Accord-o-Tron | MINION | 3 | 是 | 55680 | recruit-only text；卡面：[x]Magnetic At the start of your turn, gain 1 Gold. |
| `BG35_912` | Eonar's Favor | BATTLEGROUND_SPELL | 4 | 是 | 55581 | Tavern spell cast in the Recruit phase；卡面：Choose a minion. Give minions of its type in the Tavern +3/+3 this game. |
| `BG37_031` | Hostile Haggler | MINION | 2 | 是 | 54895 | recruit-only text；卡面：At the start of your turn, reduce the cost of two random cards in the Tavern by (1). |
| `BG36_308` | Faceless Operative | MINION | 4 | 是 | 53050 | recruit-only text；卡面：[x]When you sell this, get 2 random Aberrations. When you play one, discard the other. |
| `BG34_633` | Draconic Warden | MINION | 5 | 是 | 52718 | recruit-only text；卡面：Battlecry and Deathrattle: Get a random Chromadrake. |
| `BG28_849` | Saloon's Finest | BATTLEGROUND_SPELL | 5 | 是 | 52674 | Tavern spell cast in the Recruit phase；卡面：Refresh the Tavern with Tavern spells. |
| `BG36_354` | Decoy Conjurer | MINION | 2 | 是 | 51843 | recruit-only text (Activate)；卡面：Activate (2): Steal the highest-Attack minion in the Tavern. |
| `BG33_823` | Sky Admiral Rogers | MINION | 6 | 是 | 51602 | recruit-only text；卡面：[x]After you spend 10 Gold, get a random Bounty. (10 Gold left!) |
| `BG27_084` | Sprightly Scarab | MINION | 3 | 是 | 51283 | recruit-only text；卡面：[x]Choose One - Give a Beast +1/+1 and Reborn; or +4 Attack and Windfury. |
| `BG26_525` | Imposing Percussionist | MINION | 4 | 是 | 51227 | recruit-only card text；卡面：[x]Battlecry: Discover a Demon. Deal damage to    your hero equal to its Tier. |
| `BG35_951` | Might of Stormwind | BATTLEGROUND_SPELL | 2 | 是 | 51178 | Tavern spell cast in the Recruit phase；卡面：Give four random friendly minions +1/+2. |
| `BG37_871` | Scaretaker | MINION | 4 | 是 | 50994 | recruit-only text (Activate)；卡面：Activate (1): Cast Unholy Ritual on another Undead. |
| `BGS_004` | Wrath Weaver | MINION | 1 | 是 | 49927 | recruit-only text；卡面：After you play a Demon, deal 1 damage to your hero and gain +2/+2. |
| `BG28_590` | Emerald Proto-Whelp | MINION | 1 | 是 | 49606 | recruit-only text；卡面：At the end of your turn, gain +1/+1. |
| `BG35_150` | Laboratory Assistant | MINION | 2 | 是 | 49350 | recruit-only text；卡面：Battlecry: Add a Fodder to your next 3 Refreshes. |
| `BG31_881` | Time Management | BATTLEGROUND_SPELL | 3 | 是 | 49165 | Tavern spell cast in the Recruit phase；卡面：[x]Choose One - Give your minions +2/+2; or At the start of your next turn, give your minions +2/+2 twice. |
| `BG36_110` | Joyous | MINION | 1 | 是 | 49048 | recruit-only text；卡面：Battlecry: Give your Deity +2/+1. |
| `BG26_ICC_901` | Drakkari Enchanter | MINION | 5 | 是 | 48357 | recruit-only text；卡面：Your end of turn effects trigger twice. |
| `BG30_123` | Fearless Foodie | MINION | 3 | 是 | 48129 | recruit-only text；卡面：Choose One - Your Blood Gems give an extra +1/+1 this game; or Get 4 Blood Gems. |
| `BG37_314` | Ambitious Cannoneer | MINION | 2 | 是 | 47464 | recruit-only text；卡面：[x]Mission: End your turn with this at 6 Attack or higher to increase your maximum Gold by 1. |
| `BG37_016` | Effusive Dancer | MINION | 4 | 是 | 46421 | recruit-only text；卡面：Battlecry and Deathrattle: Get a random Elemental Invocation. |
| `BG26_524` | Malchezaar, Prince of Dance | MINION | 3 | 是 | 46229 | recruit-only text；卡面：Two Refreshes each turn cost Health instead of Gold. (2 left!) |
| `BG36_311` | Abyssal Envoy | MINION | 3 | 是 | 46077 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard a card to get a random Tavern spell. |
| `EBG_Spell_017` | Eyes of the Earth Mother | BATTLEGROUND_SPELL | 6 | 是 | 44503 | Tavern spell cast in the Recruit phase；卡面：Choose a friendly minion from Tier 4 or below. Make it Golden. |
| `BG26_174` | Soul Rewinder | MINION | 2 | 是 | 44322 | recruit-only text；卡面：After your hero takes damage, rewind it and give this +2 Health. |
| `BG26_159` | Moon-Bacon Jazzer | MINION | 2 | 是 | 44315 | recruit-only text；卡面：[x]Battlecry: Your Blood Gems give an extra +1 Health this game. |
| `BG31_886` | Forest's Bounty | BATTLEGROUND_SPELL | 5 | 是 | 44240 | Tavern spell cast in the Recruit phase；卡面：Choose One - Give a minion +6/+6 twice; or Give your minions +2/+2. |
| `BG35_143` | Deepwater Chieftain | MINION | 4 | 是 | 43821 | recruit-only text；卡面：Battlecry and Deathrattle: Get a Deepwater Clan. |
| `BG26_146` | Lullabot | MINION | 1 | 是 | 43723 | recruit-only text；卡面：[x]Magnetic At the end of your turn, gain +1 Health. |
| `BG36_312` | Mindbending Recruiter | MINION | 4 | 是 | 43124 | recruit-only text；卡面：Activate (0): Discard a card to get a random Aberration. |
| `BGS_020` | Primalfin Lookout | MINION | 5 | 是 | 42992 | recruit-only text；卡面：Battlecry: If you control another Murloc, Discover a Murloc. |
| `BG31_300` | Reverber Drake | MINION | 3 | 是 | 42788 | recruit-only text；卡面：[x]Battlecry: Cast Echoing Roar on a friendly minion. |
| `BG32_336` | Gormling Gourmet | MINION | 3 | 是 | 41887 | recruit-only text；卡面：Taunt Battlecry and Deathrattle: Get a Seafood Stew. |
| `BG37_514` | Ominous Ooze | MINION | 5 | 是 | 41779 | recruit-only text；卡面：Battlecry and Deathrattle: Get a Growing Ooze. |
| `BG28_830` | Golden Touch | BATTLEGROUND_SPELL | 5 | 是 | 41545 | Tavern spell cast in the Recruit phase；卡面：Make a random minion in the Tavern Golden. |
| `BG28_888` | Misplaced Tea Set | BATTLEGROUND_SPELL | 4 | 是 | 41144 | Tavern spell cast in the Recruit phase；卡面：Give a friendly minion of each type +3/+3. |
| `BG30_804` | Robust Evolution | BATTLEGROUND_SPELL | 3 | 是 | 40994 | Tavern spell cast in the Recruit phase；卡面：Choose a minion. Transform it into a random minion of a higher Tier. It keeps its stats. |
| `BG30_103` | Free Travel Winner | MINION | 2 | 是 | 40794 | recruit-only text；卡面：Mission: Once this minion survives combat, get a Triple Reward. |
| `BG25_011` | Nerubian Deathswarmer | MINION | 2 | 是 | 40745 | recruit-only text；卡面：[x]Battlecry: Your Undead have +1 Attack this game (wherever they are). |
| `BG37_008` | Imp-erial | MINION | 3 | 是 | 40350 | recruit-only text；卡面：[x]Taunt, Resilient Mission: Once this is attacked 5 times, get a random Golden Demon. (5 left!) |
| `BG36_303` | Corrupted Coin | BATTLEGROUND_SPELL | 5 | 是 | 39741 | Tavern spell cast in the Recruit phase；卡面：[x]Gain 2 Gold. If you discard this, increase your maximum Gold by 2. |
| `BG37_862` | Squirky | MINION | 3 | 是 | 39734 | recruit-only text (Activate)；卡面：Activate (0): Choose a Tavern spell in your hand that gives stats. It gives an extra +3/+3. |
| `BG32_237` | Intrepid Botanist | MINION | 3 | 是 | 39645 | recruit-only text；卡面：[x]Choose One - Your Tavern spells give an extra +2 Attack this game; or +2 Health. |
| `BG36_099` | Brain Rotter | MINION | 2 | 是 | 39372 | recruit-only text (Activate)；卡面：Activate (0): Discard a card to give your Deity +2/+2. |
| `BG28_966` | Them Apples | BATTLEGROUND_SPELL | 1 | 是 | 38929 | Tavern spell cast in the Recruit phase；卡面：Give minions in the Tavern +1/+2. |
| `BG36_763` | Treasure Parrot | MINION | 3 | 是 | 38913 | recruit-only text；卡面：[x]Mission: Once this deals 30 damage, get a Golden Touch. (30 left!) |
| `BG28_882` | Contracted Corpse | BATTLEGROUND_SPELL | 5 | 是 | 38823 | recruit-only text；卡面：Discover a Deathrattle minion. |
| `BG31_301` | Efficient Engineer | MINION | 5 | 是 | 37662 | recruit-only text (Activate)；卡面：Activate (1): Trigger another friendly minion's end of turn effects. |
| `BG37_864` | Ambitious Recruit | MINION | 4 | 是 | 37460 | recruit-only text；卡面：[x]Battlecry: Give a minion in your hand +6/+6. (Improved by Tavern spells   you've cast this turn!) |
| `BG37_Giant_885` | Timewarped Fuel | BATTLEGROUND_SPELL | 5 | 是 | 37044 | Tavern spell cast in the Recruit phase；卡面：[x]Discover two Tier 6 minions with Dark Gifts. |
| `BG37_521` | Sickly Ooze | MINION | 4 | 是 | 36957 | recruit-only text；卡面：Rally: Get a Growing Ooze. |
| `BG37_013` | Thunder Knight | MINION | 5 | 是 | 36690 | recruit-only text；卡面：When you sell this, get a Command the Elements. |
| `BG37_011` | Scaled Sovereign | MINION | 6 | 是 | 35966 | recruit-only text (Activate)；卡面：[x]Activate (2): Cast  Dragonstorm. After you play a Dragon, refresh this. |
| `BG32_340` | Maw Caster | MINION | 4 | 是 | 34921 | recruit-only text；卡面：Battlecry: Destroy a friendly Undead to Discover an Undead. |
| `BG36_521` | Locked-up Mutineer | MINION | 3 | 是 | 34719 | recruit-only text；卡面：[x]Deathrattle: Get a Lockbox. If you already have one, it opens 1 turn sooner instead. |
| `BG33_101` | A New Sprout | BATTLEGROUND_SPELL | 1 | 是 | 34001 | Tavern spell cast in the Recruit phase；卡面：Discover a Tier 1 minion. |
| `BG26_814` | Lovesick Balladist | MINION | 4 | 是 | 33768 | recruit-only text；卡面：[x]Battlecry: Give a Pirate +2 Health. (Improved by each Gold you spent this turn!) |
| `BG34_500` | Flaming Enforcer | MINION | 4 | 是 | 33688 | recruit-only text；卡面：[x]At the end of your turn, consume the highest-Health minion in the Tavern to gain its stats. |
| `BG33_826` | Wizened Captain | MINION | 6 | 是 | 33377 | recruit-only text；卡面：Whenever you cast a Tavern spell, give your Pirates +3/+2. |
| `BG37_012` | Twilight Traverser | MINION | 4 | 是 | 33313 | recruit-only text；卡面：At the end of your turn, get a random Chromadrake. |
| `BG36_731` | Imp-lusionist | MINION | 4 | 是 | 33131 | recruit-only text；卡面：Deathrattle: Get a Methodical Madness. |
| `BG37_007` | Pain Promoter | MINION | 4 | 是 | 32732 | stats depend on hero damage taken this game, fixed in combat (logged as tags)；卡面：Has +1/+2 for each damage your hero has taken this game (wherever this is). |
| `BG37_304` | Timeless Mount | MINION | 4 | 是 | 32715 | recruit-only text；卡面：Deathrattle and Rally: Get an Echoing Roar. |
| `BG37_231` | Crooked Banker | MINION | 4 | 是 | 32683 | recruit-only text (Activate)；卡面：Activate (1): Reduce the cost of cards in the Tavern by (1). |
| `BG22_403` | Young Murk-Eye | MINION | 6 | 是 | 31950 | recruit-only text；卡面：[x]At the end of your turn, trigger the Battlecries of adjacent minions. |
| `BG31_148` | Hackerfin | MINION | 5 | 是 | 31594 | recruit-only text；卡面：[x]Battlecry: Give your other minions +3/+2. Repeat for each different Bonus Keyword in your warband. |
| `BG34_Treasure_940` | Timewarped Chef's Choice | BATTLEGROUND_SPELL | 5 | 是 | 31306 | Tavern spell cast in the Recruit phase；卡面：Choose a minion. Get a random minion of the same type from Tiers 4, 5, and 6. |
| `BG37_015` | Tsunami Surfer | MINION | 3 | 是 | 31180 | recruit-only text；卡面：[x]At the end of your turn, get a random Elemental Invocation. |
| `BG37_009` | Future Fighter | MINION | 2 | 是 | 30882 | recruit-only text；卡面：At the end of your turn, reduce the cost of the next Battlecry minion you buy by (1). |
| `BG34_865` | En-Djinn Blazer | MINION | 4 | 是 | 30739 | recruit-only text；卡面：[x]Battlecry: After the Tavern is Refreshed this game, give a random minion in it +10/+10. |
| `BG37_052` | Shambling Shadowfiend | MINION | 5 | 是 | 30562 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard a card and its neighbors. Gain 1 Gold for each discarded. |
| `BG32_873` | Ashen Corruptor | MINION | 4 | 是 | 30358 | recruit-only text；卡面：[x]After your hero takes damage, rewind it and give minions in the Tavern +1/+1 this turn. |
| `BG37_870` | Graveyard Skulker | MINION | 3 | 是 | 30021 | recruit-only text (Activate)；卡面：Activate (0): Destroy another friendly Undead to gain 2 Gold. |
| `BG36_344` | Hooktusk, Master Marauder | MINION | 6 | 是 | 29722 | recruit-only text；卡面：[x]After you Discover a card, give your other Pirates +2/+2. (Improved by Golden minions    you played this game!) |
| `BG31_871` | Batty Terrorguard | MINION | 6 | 是 | 29309 | recruit-only text；卡面：[x]After you cast a Tavern spell, another friendly Demon consumes a minion in the   Tavern to gain its stats. |
| `BG21_015` | Tarecgosa | MINION | 2 | 是 | 29250 | recruit-only text；卡面：This permanently keeps Bonus Keywords and stats gained in combat. |
| `BG37_322` | Great Wolf Cub | MINION | 3 | 是 | 28313 | recruit-only text；卡面：Battlecry: Get a Goldrinn's Blessing. |
| `BG29_503` | Clunker Junker | MINION | 4 | 是 | 27759 | recruit-only text；卡面：Battlecry: Choose a friendly Mech. Discover a Mech to Magnetize to it. |
| `BG35_432` | Bristleback Bully | MINION | 2 | 是 | 27177 | recruit-only text；卡面：[x]Taunt Deathrattle: Get a Blood Gem that also gives a Quilboar Taunt. |
| `BG34_694` | Wintergrasp Ghoul | MINION | 5 | 是 | 27175 | recruit-only text；卡面：Deathrattle: Get a Tomb Turning. |
| `BG32_891` | Shadowdancer | MINION | 4 | 是 | 27149 | recruit-only text；卡面：[x]Taunt Deathrattle: Get a Staff of Enrichment. |
| `BG35_431` | Earthsong Shaman | MINION | 6 | 是 | 26970 | recruit-only text；卡面：[x]Windfury. At the end of your turn, this plays a Blood Gem on your  other minions. Repeat for each     Bonus Keyword this has. |
| `BG33_825` | Proud Privateer | MINION | 5 | 是 | 26903 | recruit-only text；卡面：Your Bounties cast twice. |
| `BG37_005` | Hardy Felhound | MINION | 2 | 是 | 26483 | recruit-only text；卡面：Resilient |
| `BG37_886` | Crafty Cookfire | MINION | 4 | 是 | 26179 | recruit-only text；卡面：[x]Mission: Once friendly minions gain Bonus Keywords 8 times, get an Elemental of Surprise. (8 left!) |
| `BG37_326` | Flying Monkey | MINION | 3 | 是 | 25347 | recruit-only text；卡面：Deathrattle: Get 2 Tavern Dish Bananas. |
| `BG26_523` | Tichondrius | MINION | 6 | 是 | 24905 | recruit-only card text；卡面：[x]After your hero takes damage, give your Demons +2/+2. At the end of     your turn, improve this. |
| `BG34_856` | Waveling | MINION | 3 | 是 | 24692 | recruit-only text；卡面：[x]Deathrattle: After the Tavern is Refreshed this game, give a random minion in it +6/+6. |
| `BG35_152` | Void Pup Trainer | MINION | 5 | 是 | 24583 | recruit-only text；卡面：[x]Battlecry: Give minions in the Tavern from Tier 3 and below +5/+5 this game. |
| `BG37_006` | Nonchalant Napper | MINION | 5 | 是 | 24094 | recruit-only text；卡面：Resilient Whenever this is attacked, get a random Tavern spell. |
| `BG28_698` | Gem Confiscation | BATTLEGROUND_SPELL | 4 | 是 | 23470 | Tavern spell cast in the Recruit phase；卡面：[x]This plays 3 Blood Gems on a minion. It steals all Blood Gems from its neighbors. |
| `BG28_303` | Disguised Graverobber | MINION | 3 | 是 | 23398 | recruit-only text；卡面：Battlecry: Destroy a friendly Undead to get a plain copy of it. |
| `BG32_892` | Dream Inquisitor | MINION | 5 | 是 | 22831 | recruit-only text；卡面：[x]Whenever you cast a Tavern spell, deal 1 damage to your hero and give your Demons +1/+1. |
| `BG35_155` | Twisted Wrathguard | MINION | 6 | 是 | 22599 | recruit-only text；卡面：After you sell a minion, add a Fodder to your next Refresh. |
| `BG28_582` | Mangled Bandit | MINION | 3 | 是 | 22502 | recruit-only text (Activate)；卡面：Activate (0): Discard a card to get 3 Blood Gems. |
| `BGS_121` | Gentle Djinni | MINION | 5 | 是 | 22138 | recruit-only text；卡面：[x]Taunt Deathrattle: Get a random Elemental. |
| `BG37_Giant_911` | Timewarped Amalgam of the Deep | MINION | 3 | 是 | 22052 | recruit-only text (Activate)；卡面：[x]Activate (1): Choose another friendly minion. Discover a minion of the same type. |
| `BG34_Treasure_934` | Timewarped Armor Stash | BATTLEGROUND_SPELL | 5 | 是 | 21984 | Tavern spell cast in the Recruit phase；卡面：Casts When Bought Gain 10 Armor. |
| `BG32_332` | Apprentice of Sefin | MINION | 4 | 是 | 21761 | recruit-only text；卡面：At the end of your turn, gain +2/+2 and a random Bonus Keyword. |
| `BG24_003` | Nether Drake | MINION | 5 | 是 | 21631 | recruit-only text；卡面：[x]At the end of your turn, give your Dragons +2/+1 and improve this. |
| `EBG_Spell_032` | Channel the Devourer | BATTLEGROUND_SPELL | 5 | 是 | 21114 | Tavern spell cast in the Recruit phase；卡面：Sell a friendly minion. Give its stats to a random friendly minion. |
| `BG37_023` | Bloodfin Scholar | MINION | 5 | 是 | 20724 | recruit-only text；卡面：[x]At the end of your turn, cast a copy of the left-most Tavern spell in your hand (targets this if possible). |
| `BG37_022` | Gorloc Gardener | MINION | 5 | 是 | 20570 | recruit-only text；卡面：[x]After you play 3 minions, get a random Tier 3 Tavern spell. (3 left!) |
| `BG28_595` | Ignition Specialist | MINION | 5 | 是 | 20462 | recruit-only text；卡面：[x]At the end of your turn, get 2 random Tavern spells. |
| `BG26_810` | Gunpowder Courier | MINION | 4 | 是 | 20445 | recruit-only text；卡面：[x]Whenever you spend 5 Gold, give your Pirates +3/+1. (5 Gold left!) |
| `BG32_235` | Surfing Sylvar | MINION | 3 | 是 | 20291 | recruit-only text；卡面：[x]At the end of your turn, give adjacent minions +2 Attack. Repeat for each friendly Golden minion. |
| `BG33_893` | Primitive Painter | MINION | 6 | 是 | 20042 | recruit-only text；卡面：After you play a card from Tier 3 or below, give your Murlocs +4/+4. |
| `BG37_321` | Cunning Chameleon | MINION | 4 | 是 | 19681 | recruit-only text (Activate)；卡面：Activate (2): Discover a Deathrattle minion. Copy its Deathrattle until next turn. |
| `BG37_033` | Freedom Fighter | MINION | 5 | 是 | 19304 | recruit-only text；卡面：[x]Whenever you buy a card that costs (2) or less, give   your Pirates +5/+5. |
| `BG37_327` | Great Direwolf | MINION | 4 | 是 | 19085 | recruit-only text；卡面：Rally: Get a Goldrinn's Blessing. |
| `BG36_762` | Devilish Distractor | MINION | 5 | 是 | 18576 | recruit-only text；卡面：Whenever you cast a spell on this, give minions in the Tavern +1/+2 this game. |
| `BG36_730` | Trapped Clapper | MINION | 3 | 是 | 18545 | recruit-only text；卡面：Deathrattle: Add a Fodder to your next 3 Refreshes. |
| `BG37_328` | Elder Moonbeast | MINION | 6 | 是 | 18541 | recruit-only text；卡面：Whenever you cast a spell on this, give your Beasts +3/+3 this game (wherever they are). |
| `BG36_352` | Unbound Tempest | MINION | 6 | 是 | 18530 | recruit-only text；卡面：[x]After you play 3 Elementals, gain the stats of the highest- Health minion in the Tavern. (3 left!) |
| `BG28_601` | Cloning Conch | BATTLEGROUND_SPELL | 4 | 是 | 18143 | Tavern spell cast in the Recruit phase；卡面：Get a random Murloc and a copy of it. |
| `BG37_180` | Bot Launcher | MINION | 3 | 是 | 18124 | recruit-only text；卡面：[x]Divine Shield. Mission: Once 5 friendly minions lose Divine Shield, get two random       Magnetic Mechs. (5 left!) |
| `BG35_433` | Redtusk Thornraiser | MINION | 4 | 是 | 17802 | recruit-only text；卡面：At the end of your turn, get a Blood Gem that also gives a Quilboar Reborn. |
| `BG31_177` | Mechagnome Interpreter | MINION | 2 | 是 | 17751 | recruit-only text；卡面：[x]Whenever you play or Magnetize a Mech, give it +3/+1. |
| `BG33_809` | Divine Sparkbot | MINION | 4 | 是 | 17704 | recruit-only text；卡面：Taunt, Divine Shield Deathrattle: Get a Sanctify. |
| `BG37_038` | Brutal Bristlethorn | MINION | 4 | 是 | 17461 | recruit-only text；卡面：[x]After you spend 5 Gold, gain a random Bonus Keyword until next turn. (5 left!) |
| `BG33_888` | Hog Watcher | MINION | 5 | 是 | 17435 | recruit-only text；卡面：[x]Battlecry: Get a Blood Gem that also gives a   Quilboar Divine Shield. |
| `BG34_Treasure_953` | Timewarped Revelation | BATTLEGROUND_SPELL | 5 | 是 | 17407 | Tavern spell cast in the Recruit phase；卡面：[x]Discover a 1-Cost and 2-Cost minion from the Minor Timewarp. |
| `BG37_Giant_895` | Timewarped Sr. Scout | MINION | 3 | 是 | 17208 | recruit-only text；卡面：[x]When you sell this, Discover a Tier 2 minion with a Dark Gift.    (Improves each turn!) |
| `BG34_Treasure_933` | Timewarped Evolution | BATTLEGROUND_SPELL | 5 | 是 | 17125 | Tavern spell cast in the Recruit phase；卡面：[x]Choose a minion. Discover a Tier 6 minion to transform it into. Set its stats to 40/40. |
| `BG36_204` | Headhunter Gryphon | MINION | 4 | 是 | 16878 | recruit-only text；卡面：Rally: Get a random Beast. |
| `BG37_178` | Light Generator | MINION | 6 | 是 | 16813 | recruit-only text；卡面：After a friendly minion loses Divine Shield, your Tavern spells give an extra +2 Attack this game. |
| `BG28_707` | Living Azerite | MINION | 5 | 是 | 16536 | recruit-only text；卡面：Whenever you cast a Tavern spell, give Elementals in the Tavern +3/+3 this game. |
| `BG37_883` | Wave Watcher | MINION | 5 | 是 | 16389 | recruit-only text；卡面：[x]At the end of your turn, give your Elementals +4/+3. Repeat for each different Bonus Keyword in your warband. |
| `BG37_037` | Tenacious Thorn-witch | MINION | 3 | 是 | 16273 | recruit-only text；卡面：[x]Mission: Once 8 spells are cast on this, your Blood Gems give an extra +2/+2 this game. (8 left!) |
| `BG37_173` | Surging Sanctifier | MINION | 6 | 是 | 15984 | recruit-only text；卡面：Divine Shield After you cast a spell on this, cast Sanctify. |
| `BG37_035` | Dauntless Adventurer | MINION | 4 | 是 | 15959 | recruit-only text；卡面：[x]Activate (1): This plays 2 Blood Gems on another minion. (Improved by each different Bonus Keyword in your warband!) |
| `BG37_110` | Ossifier | MINION | 4 | 是 | 15945 | recruit-only text；卡面：[x]Whenever you cast a spell on this, summon a 1/1 Skeleton. (3 times per turn.) |
| `BG34_Treasure_937` | Timewarped Corpse | BATTLEGROUND_SPELL | 5 | 是 | 15943 | recruit-only text；卡面：Discover a Deathrattle minion from Tier 5 or higher. Give it Reborn. |
| `BG36_106` | Cutthroat K'Thir | MINION | 4 | 是 | 15869 | recruit-only text；卡面：Whenever you discard a card, give this and your Deity +4/+4. |
| `BG31_819` | Temperature Shift | BATTLEGROUND_SPELL | 4 | 是 | 15795 | Tavern spell cast in the Recruit phase；卡面：Get a Fire Baller and a Snow Baller. |
| `BG34_444` | Easterly Winds | BATTLEGROUND_SPELL | 4 | 是 | 15434 | Tavern spell cast in the Recruit phase；卡面：[x]After the Tavern is Refreshed this game, give a random minion in it +10/+10. |
| `BGFYM_005` | Harbinger Aph'lass | MINION | 5 | 是 | 15425 | recruit-only text；卡面：Whenever you discard a card, give your Deity +1/+1 and improve this. |
| `BG34_Treasure_900` | Timewarped Evolving Tavern | BATTLEGROUND_SPELL | 3 | 是 | 15187 | Tavern spell cast in the Recruit phase；卡面：Get an Evolving Tavern. Repeat at the start of each turn. |
| `BG34_Treasure_300` | Timewarped Investment | BATTLEGROUND_SPELL | 3 | 是 | 15009 | Tavern spell cast in the Recruit phase；卡面：Casts When Bought. Gain 1 extra Chronum at your next Timewarp. |
| `BG36_704` | Shamanic Tidecaller | MINION | 5 | 是 | 14937 | recruit-only text；卡面：Whenever you cast a spell on a Murloc, give Murlocs in your hand and board +3/+4. |
| `BG36_097` | Mindbender Ghur'sha | MINION | 5 | 是 | 14411 | recruit-only text；卡面：Whenever you discard a card, give your other minions +4/+4. |
| `BG37_Giant_805` | Timewarped Mycologist | MINION | 3 | 是 | 14246 | recruit-only text (Activate)；卡面：[x]Activate (2): Discover a Tavern spell and get a 1/1 Murloc to teach that spell. |
| `BG34_858` | Air Revenant | MINION | 5 | 是 | 13757 | recruit-only text；卡面：After you spend 7 Gold, cast Easterly Winds. (7 left!) |
| `BG28_169` | Azerite Empowerment | BATTLEGROUND_SPELL | 6 | 是 | 13083 | Tavern spell cast in the Recruit phase；卡面：Give your minions +2/+2 twice. |
| `BG37_Giant_892` | Timewarped Wallow | MINION | 5 | 是 | 13052 | recruit-only text (Activate)；卡面：[x]Activate (3): Discover a minion of your most common type from Tier 4 or    above with a Dark Gift. |
| `BG26_148` | Scrap Scraper | MINION | 5 | 是 | 12661 | recruit-only text；卡面：Deathrattle: Get a random Magnetic Mech. |
| `BG34_990` | Wave of Gold | BATTLEGROUND_SPELL | 5 | 是 | 12132 | Tavern spell cast in the Recruit phase；卡面：Give your minions +3/+3. Give Golden ones another +3/+3. |
| `BG37_323` | Ribbiting Magician | MINION | 5 | 是 | 11994 | recruit-only text；卡面：Avenge (3): Your Tavern spells give an extra +2/+1 this game. |
| `BG37_Giant_891` | Timewarped Clan Trainer | MINION | 3 | 是 | 11945 | recruit-only text (Activate)；卡面：Activate (3): Double the stats of your two lowest-Attack minions. |
| `BG37_318` | Eclectic Musician | MINION | 5 | 是 | 11740 | recruit-only text；卡面：At the end of your turn, give a friendly minion of each type +4/+3 and improve this. |
| `BG37_Giant_880` | Timewarped Piggy Bank | BATTLEGROUND_SPELL | 3 | 是 | 11295 | Tavern spell cast in the Recruit phase；卡面：Gain 2 Gold. (Improves each turn!) |
| `BG28_838` | Perfect Vision | BATTLEGROUND_SPELL | 6 | 是 | 11049 | Tavern spell cast in the Recruit phase；卡面：Set a minion's stats to 20/20. |
| `BG37_Giant_307` | Timewarped Traverser | MINION | 3 | 是 | 10929 | recruit-only text；卡面：At the end of your turn, get a random Chromadrake and trigger its Battlecry. |
| `BG37_Giant_306` | Timewarped Reverber Drake | MINION | 3 | 是 | 10629 | recruit-only text (Activate)；卡面：Activate (0): Cast Echoing Roar on this and another friendly minion. |
| `BG26_137` | Bream Counter | MINION | 4 | 是 | 10496 | recruit-only text；卡面：While this is in your hand, after you play a Murloc, gain +6/+6. |
| `BG34_Treasure_609` | Timewarped Lasso | BATTLEGROUND_SPELL | 3 | 是 | 10200 | Tavern spell cast in the Recruit phase；卡面：Get an Enchanted Lasso. Repeat at the start of each turn. |
| `BG37_Giant_899` | Timewarped Morchie | MINION | 3 | 是 | 10046 | recruit-only text (Activate)；卡面：[x]Activate (2): Discover a 2-Cost minion from the Minor Timewarp. |
| `BG34_Treasure_917` | Timewarped New Recruit | BATTLEGROUND_SPELL | 3 | 是 | 9410 | Tavern spell cast in the Recruit phase；卡面：Give minions in the Tavern +2/+2 this game. The Tavern always has 7 cards this game. |
| `BG34_Treasure_905` | Timewarped Rat in a Cage | BATTLEGROUND_SPELL | 5 | 是 | 9387 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion +2/+2, then double its stats. |
| `BG37_HeroPowerSpell_004` | Power of Murozond | BATTLEGROUND_SPELL | 3 | 是 | 9115 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Alternate Timeline' your second Hero Power. |
| `BG37_Giant_400` | Timewarped Mount | MINION | 5 | 是 | 8961 | recruit-only text；卡面：Battlecry, Deathrattle, and Rally: Get a Dragonstorm. |
| `BG37_Giant_401` | Timewarped Engineer | MINION | 5 | 是 | 8698 | recruit-only text (Activate)；卡面：Activate (3): Trigger all your minions' end of turn effects. |
| `BG37_HeroPowerSpell_000` | Power of Snake Eyes | BATTLEGROUND_SPELL | 3 | 是 | 8677 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Lucky Roll' your second Hero Power. |
| `BG37_HeroPowerSpell_003` | Power of Buttons | BATTLEGROUND_SPELL | 3 | 是 | 8606 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Growing Collection' your second Hero Power. |
| `BG34_Treasure_607` | Timewarped Trainee | BATTLEGROUND_SPELL | 3 | 是 | 8364 | Tavern spell cast in the Recruit phase；卡面：[x]Get a random minion each from Tiers 1, 2, and 3. |
| `BG34_Giant_204` | Timewarped Pillager | MINION | 3 | 是 | 8315 | recruit-only text；卡面：[x]Taunt, Reborn Deathrattle: Get a Tavern Coin. |
| `BG34_HeroPowerSpell_009` | Power of Teron | BATTLEGROUND_SPELL | 3 | 是 | 8307 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Rapid Reanimation' your second Hero Power. |
| `BG37_Giant_826` | Timewarped Mirror Mage | MINION | 5 | 是 | 7711 | recruit-only text (Activate)；卡面：[x]Activate (0): Get a plain copy of a random friendly minion (except    Timewarped minions). |
| `BG34_HeroPowerSpell_012` | Power of Zephrys | BATTLEGROUND_SPELL | 3 | 是 | 7701 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Three Wishes' your second Hero Power. |
| `BG34_Giant_038` | Timewarped Elise | MINION | 3 | 是 | 7652 | recruit-only text；卡面：After you Refresh 5 times, make the highest-Tier minion in the Tavern Golden. (5 left!) |
| `BG37_Giant_806` | Timewarped Contortionist | MINION | 3 | 是 | 7550 | recruit-only text；卡面：Rally: Your Tavern spells give an extra +1/+1 this game. |
| `BG37_Giant_901` | Timewarped Ball of Minions | MINION | 5 | 是 | 7478 | recruit-only text (Activate)；卡面：[x]Activate (3): Give a different friendly minion this minion's stats. |
| `BG34_Treasure_955` | Timewarped Goldenizer | BATTLEGROUND_SPELL | 5 | 是 | 7464 | Tavern spell cast in the Recruit phase；卡面：[x]Choose a minion. Make it Golden. |
| `BG37_Giant_889` | Timewarped Story | BATTLEGROUND_SPELL | 5 | 是 | 7288 | Tavern spell cast in the Recruit phase；卡面：[x]Give a minion every Bonus Keyword. |
| `BG34_Treasure_919` | Timewarped Ritual | BATTLEGROUND_SPELL | 5 | 是 | 7195 | Tavern spell cast in the Recruit phase；卡面：Discover two Tier 7 minions. |
| `BG34_HeroPowerSpell_008` | Power of Shudderwock | BATTLEGROUND_SPELL | 3 | 是 | 7101 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Snicker-Snack' your second Hero Power. |
| `BG37_Giant_897` | Timewarped Tickatus | MINION | 5 | 是 | 7055 | recruit-only text (Activate)；卡面：[x]Activate (3): Discover a Tier 3 Darkmoon Prize. |
| `BG34_HeroPowerSpell_006` | Power of George | BATTLEGROUND_SPELL | 3 | 是 | 6954 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Boon of Light' your second Hero Power. |
| `BG37_Giant_887` | Timewarped Wisdomball | BATTLEGROUND_SPELL | 5 | 是 | 6950 | Tavern spell cast in the Recruit phase；卡面：Your Refreshes this turn will occasionally be helpful. |
| `BG28_607` | Corrupted Cupcakes | BATTLEGROUND_SPELL | 5 | 是 | 6859 | Tavern spell cast in the Recruit phase；卡面：Choose a friendly Demon. It consumes 3 random minions in the Tavern to gain their stats. |
| `BG34_Giant_208` | Timewarped Pagle | MINION | 3 | 是 | 6805 | recruit-only text；卡面：[x]Once per combat, when this attacks and kills a minion, get a Triple Reward. |
| `BG37_516` | Timewarped Cutlassier | MINION | 3 | 是 | 6634 | recruit-only text；卡面：[x]Mission: Add 15 cards to your hand for your Tavern spells to give an extra +5/+5 this game. (15 left!) |
| `BG37_Giant_232` | Timewarped Deliverer | MINION | 5 | 是 | 6621 | recruit-only text (Activate)；卡面：Activate (2): Discover a Golden Tier 4 minion. |
| `BG37_HeroPowerSpell_001` | Power of Clocksworth | BATTLEGROUND_SPELL | 3 | 是 | 6476 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Double Time' your second Hero Power. |
| `BG34_HeroPowerSpell_003` | Power of Al'Akir | BATTLEGROUND_SPELL | 3 | 是 | 6280 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Swatting Insects' your second Hero Power. |
| `BG37_Giant_230` | Timewarped Breakout | MINION | 3 | 是 | 6181 | recruit-only text；卡面：[x]Battlecry, Deathrattle, and Rally: Get a Lockbox. If you already have one, it opens    1 turn sooner instead. |
| `BG34_Treasure_932` | Timewarped Strike Oil | BATTLEGROUND_SPELL | 5 | 是 | 6097 | Tavern spell cast in the Recruit phase；卡面：Increase your maximum Gold by 4. Gain 4 Gold. |
| `BG34_Treasure_966` | Timewarped Thief | BATTLEGROUND_SPELL | 5 | 是 | 5795 | Tavern spell cast in the Recruit phase；卡面：[x]Discover a minion from your warband last game! Set its stats to 20/20. |
| `BG37_Giant_524` | Timewarped Rot | MINION | 3 | 是 | 5706 | recruit-only text；卡面：After you cast a spell on this, get a Growing Ooze. (2 times per turn.) |
| `BG34_Treasure_903` | Timewarped On the House | BATTLEGROUND_SPELL | 5 | 是 | 5635 | Tavern spell cast in the Recruit phase；卡面：Discover 3 minions from your Tier. |
| `BG37_Giant_302` | Timewarped Cub | MINION | 3 | 是 | 5626 | recruit-only text；卡面：Deathrattle: Get a Goldrinn's Blessing. |
| `BG25_034` | Captain Sanders | MINION | 7 | 是 | 5606 | recruit-only text；卡面：Battlecry: Make a friendly minion from Tier 6 or below Golden. |
| `BG37_Giant_526` | Timewarped K'Thir | MINION | 5 | 是 | 5568 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard all cards in your hand. Give your minions +3/+3 for each discarded. |
| `BG34_Giant_604` | Timewarped Tipper | MINION | 3 | 是 | 5559 | recruit-only text (Activate)；卡面：Activate (1): Increase your maximum Gold by 1. |
| `BG34_Giant_082` | Timewarped Recycler | MINION | 3 | 是 | 5522 | recruit-only text；卡面：Avenge (4): Increase your maximum Gold by 1. |
| `BG37_Giant_830` | Timewarped Thunder Knight | MINION | 5 | 是 | 5195 | recruit-only text；卡面：Battlecry and Deathrattle: Get a Command the Elements. |
| `BG37_Giant_522` | Timewarped Willbreaker | MINION | 3 | 是 | 5109 | recruit-only text (Activate)；卡面：[x]Activate (1): Get 3 random Tavern spells. After you cast one, discard the others. |
| `BG34_HeroPowerSpell_005` | Power of Elise | BATTLEGROUND_SPELL | 3 | 是 | 5076 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Lead Explorer' your second Hero Power. |
| `BG34_Giant_333` | Timewarped Scout | MINION | 5 | 是 | 5051 | recruit-only text；卡面：[x]When you sell this, get 1 random minion from Tier 7. (Improves each turn!) |
| `BG34_Giant_602` | Timewarped Lei | MINION | 3 | 是 | 4795 | recruit-only text；卡面：[x]At the start of your turn, get the Buddy of your Hero Power. |
| `BG34_Giant_585` | Timewarped Vaelastrasz | MINION | 3 | 是 | 4473 | recruit-only text；卡面：Rally: Get a random Dragon. |
| `BG37_Giant_816` | Timewarped Scrapsmith | MINION | 3 | 是 | 4438 | recruit-only text；卡面：[x]Battlecry and Deathrattle: Get a Blood Gem that gives a Quilboar Taunt, Divine Shield, or Reborn. |
| `BG37_Giant_500` | Timewarped Huhuran | MINION | 5 | 是 | 4384 | recruit-only text；卡面：[x]Whenever you play a Deathrattle or Rally minion, trigger its Deathrattles and Rallies. |
| `BG34_PreMadeChamp_022` | Timewarped Prismscale | MINION | 5 | 是 | 4299 | recruit-only text；卡面：At the end of your turn, cast Azerite Empowerment twice. |
| `BG34_Giant_072` | Timewarped Skipper | MINION | 3 | 是 | 4042 | recruit-only text；卡面：[x]After you sell a Tier 2 minion, get a random Tier 1 minion. |
| `BG37_Giant_910` | Timewarped Holmes | MINION | 3 | 是 | 4027 | recruit-only text (Activate)；卡面：Activate (0): Guess which minion is in your next opponent's warband to get a copy of it. |
| `BG37_Giant_812` | Timewarped Gem Smuggler | MINION | 5 | 是 | 3962 | recruit-only text；卡面：[x]Battlecry and Activate (0): This plays 2 Blood Gems on all your other minions. |
| `BG37_Giant_835` | Timewarped Outpourer | MINION | 3 | 是 | 3909 | recruit-only text；卡面：[x]Whenever you play an Elemental, cast a random Elemental Invocation on it. |
| `BG34_PreMadeChamp_200` | Timewarped Centurion | MINION | 5 | 是 | 3903 | recruit-only text；卡面：[x]After you cast a Tavern spell, get an extra copy of it. (3 times per turn.) |
| `BG34_Giant_594` | Timewarped Botani | MINION | 3 | 是 | 3788 | recruit-only text；卡面：At the end of your turn, get a random minion of your Tier. |
| `BG34_Giant_584` | Timewarped Kil'rek | MINION | 3 | 是 | 3744 | recruit-only text；卡面：Taunt Deathrattle: Get a random Demon. |
| `BG34_Giant_067` | Timewarped Sellemental | MINION | 3 | 是 | 3557 | recruit-only text；卡面：[x]At the end of your turn, get a Sellemental. |
| `BG37_Giant_301` | Timewarped Fruit Vendor | MINION | 3 | 是 | 3439 | recruit-only text (Activate)；卡面：Activate (0): Get 3 Tavern Dish Bananas. |
| `BG37_Giant_171` | Timewarped Sanctifier | MINION | 5 | 是 | 3318 | repeat for each friendly minion with divine shield.；卡面：At the end of your turn, cast Sanctify. Repeat for each friendly minion with Divine Shield. |
| `BG37_Giant_529` | Timewarped Voidpriest | MINION | 5 | 是 | 3263 | recruit-only text；卡面：After you discard a card, get a copy of it. (3 times per turn.) |
| `BG34_Giant_671` | Timewarped Zerus | MINION | 3 | 是 | 3251 | recruit-only text；卡面：[x]Once per turn, choose from 2 Minor Timewarped minions to transform into. Keep this minion's stats. |
| `BG27_016` | Champion of Sargeras | MINION | 7 | 是 | 3229 | recruit-only text；卡面：[x]Battlecry and Deathrattle: Give minions in the Tavern +12/+12 this game. |
| `BG37_Giant_836` | Timewarped Avalanche Caller | MINION | 3 | 是 | 3155 | recruit-only text；卡面：[x]Activate (0): Sell a friendly minion to gain its Bonus Keywords and stats. |
| `BG37_Giant_902` | Timewarped Tour Group | MINION | 5 | 是 | 3128 | recruit-only text；卡面：[x]Whenever you play a card, give friendly minions of its   Tier or higher +2/+2. |
| `BG37_Giant_502` | Timewarped Mosher | MINION | 5 | 是 | 3092 | recruit-only text；卡面：Resilient Activate (1): Give another Demon +30 Health and Resilient. |
| `BG34_Giant_360` | Timewarped Shadowdancer | MINION | 3 | 是 | 3031 | recruit-only text；卡面：[x]Taunt At the end of your turn, cast Staff of Enrichment. |
| `BG34_PreMadeChamp_067` | Timewarped Plunderer | MINION | 5 | 是 | 2980 | recruit-only text；卡面：Deathrattle: Increase your maximum Gold by 2. |
| `BG34_Giant_302` | Timewarped Copter | MINION | 3 | 是 | 2968 | recruit-only text；卡面：Divine Shield Avenge (3): Get a random Mech. |
| `BG34_Giant_001` | Timewarped Busker | MINION | 3 | 是 | 2930 | recruit-only text；卡面：Battlecry and Deathrattle: Gain 1 Gold next turn. |
| `BG34_Giant_039` | Timewarped Winner | MINION | 3 | 是 | 2916 | recruit-only text；卡面：[x]Stealth At the start of your turn, if this minion survived last combat, get a Triple Reward. |
| `BG37_Giant_810` | Timewarped Flat Tusk | MINION | 5 | 是 | 2914 | recruit-only text；卡面：[x]Whenever you spend 5 Gold, this plays a Blood Gem on all your Quilboar. (5 Gold left!) |
| `BG34_Giant_591` | Timewarped Acolyte | MINION | 3 | 是 | 2790 | recruit-only text；卡面：At the start of your turn, spin the Wheel of Yogg-Saron. |
| `BG37_Giant_896` | Timewarped Reflector | MINION | 3 | 是 | 2706 | recruit-only text；卡面：[x]After you cast a Tavern spell on a friendly minion, this casts it on the minion to the left of it. |
| `BG37_Giant_231` | Timewarped Concierge | MINION | 5 | 是 | 2657 | recruit-only text；卡面：Tavern spells that give stats cost (1) less. |
| `BG37_Giant_533` | Timewarped Clunker | MINION | 5 | 是 | 2564 | recruit-only text (Activate)；卡面：Activate (2): Discover 3 Magnetic Mechs. |
| `BG37_Giant_823` | Timewarped Sabercat | MINION | 5 | 是 | 2539 | recruit-only text；卡面：[x]Whenever a friendly Deathrattle minion dies, your Tavern spells give an extra +2 Attack this game. |
| `BG26_LOOT_534` | Gilded Gargoyle | MINION | 3 | 是 | 2516 | recruit-only text；卡面：Deathrattle: Add a Coin to your hand. |
| `BG34_145` | Futurefin | MINION | 7 | 是 | 2405 | recruit-only text；卡面：[x]At the end of your turn, give this minion's stats to the left-most minion in your hand. |
| `BG34_697` | Ghostly Ymirjar | MINION | 2 | 是 | 2384 | recruit-only text；卡面：Avenge (4): Gain a free Refresh. |
| `BG37_Giant_305` | Timewarped Picky Eater | MINION | 3 | 是 | 2346 | recruit-only text (Activate)；卡面：[x]Activate (0): Choose a minion in the Tavern. Consume it to gain its Bonus Keywords and stats. |
| `BG_LOE_012` | Tomb Pillager | MINION | 4 | 是 | 2296 | recruit-only text；卡面：Deathrattle: Add a Coin to your hand. |
| `BG34_Giant_593` | Timewarped Henchman | MINION | 3 | 是 | 2241 | recruit-only text；卡面：[x]After you kill a second minion each combat, get a plain copy of it. |
| `BG34_Giant_589` | Timewarped Sailor | MINION | 3 | 是 | 2223 | recruit-only text；卡面：Divine Shield The Tavern offers an extra Pirate whenever it is Refreshed. |
| `BG34_Giant_605` | Timewarped Traveler | MINION | 3 | 是 | 2185 | recruit-only text；卡面：Avenge (3): Get a random 1-Cost card from the Minor Timewarp. |
| `BG34_Giant_313` | Timewarped Kil'jaeden | MINION | 5 | 是 | 2155 | recruit-only text；卡面：[x]The Tavern offers two extra Demons with +11/+11 whenever it is Refreshed.   (Upgrades each turn!) |
| `BG34_Giant_311` | Timewarped Shivarra | MINION | 5 | 是 | 2152 | bgsim: minions are consumed only in the Tavern (no combat effect consumes)；卡面：[x]Whenever a minion is consumed, this gains its stats. |
| `BG37_Giant_525` | Timewarped Tumor | MINION | 3 | 是 | 2138 | recruit-only text；卡面：Whenever you discard a minion, gain its Bonus Keywords and stats. |
| `BG37_Giant_815` | Timewarped Prophet of the Boar | MINION | 3 | 是 | 2135 | recruit-only text；卡面：[x]Taunt After you play a Quilboar, get a Blood Gem and play another on this. |
| `BG34_Giant_305` | Timewarped Geomancer | MINION | 3 | 是 | 2051 | recruit-only text；卡面：Avenge (5): Get a Blood Gem. Your Blood Gems give an extra +1/+1 this game. |
| `BG37_Giant_831` | Timewarped Nether Construct | MINION | 5 | 是 | 2035 | recruit-only text (Activate)；卡面：Activate (1): Double the stats of minions in the Tavern. |
| `BG37_Giant_886` | Timewarped Rite of Atrocity | BATTLEGROUND_SPELL | 5 | 是 | 2011 | Tavern spell cast in the Recruit phase；卡面：[x]Choose a minion to get a plain copy of. Then choose a Dark Gift to give it. |
| `BG34_Giant_319` | Timewarped Painter | MINION | 5 | 是 | 2009 | recruit-only text；卡面：[x]At the end of your turn, give your minions +1/+1. After you play a card from Tier 3 or below, improve this. |
| `BG34_Giant_205` | Timewarped Nalaa | MINION | 5 | 是 | 1989 | recruit-only text；卡面：[x]At end of turn, give a friendly minion of each type +3/+3. (Improved by each Tavern spell you've cast this turn!) |
| `BG34_950` | Stone Age Slab | MINION | 7 | 是 | 1948 | recruit-only text (Activate)；卡面：[x]Activate (0): Give the next minion you buy this turn +30/+30 and double its stats. |
| `BG34_Giant_066` | Timewarped Lubber | MINION | 3 | 是 | 1892 | recruit-only text；卡面：[x]The Tavern always offers 1 extra Tavern spell. Your Tavern spells give an extra +2/+2. |
| `BG37_Giant_170` | Timewarped Recyclebot | MINION | 3 | 是 | 1807 | recruit-only text；卡面：[x]When you sell this, get 2 Magnetic Satellites with this minion's Bonus Keywords and stats. |
| `BG34_PreMadeChamp_078` | Timewarped Bandit | MINION | 5 | 是 | 1695 | recruit-only text；卡面：Activate (0): Discard a card for this to play 3 Blood Gems on all your minions. |
| `BG34_Giant_586` | Timewarped Snow Elemental | MINION | 3 | 是 | 1670 | recruit-only text；卡面：[x]The Tavern offers an extra Frozen Elemental  whenever it is Refreshed. |
| `BG37_Giant_402` | Timewarped Future Fighter | MINION | 5 | 是 | 1657 | recruit-only text；卡面：Battlecry minions in the Tavern cost (1) less. |
| `BG34_PreMadeChamp_065` | Timewarped Raider | MINION | 5 | 是 | 1646 | recruit-only text；卡面：After you play a card from Tier 4 or above, give your Pirates +5/+4. |
| `BG37_Giant_532` | Timewarped Bronze Gatekeeper | MINION | 5 | 是 | 1535 | recruit-only text；卡面：Magnetic Resilient |
| `BG34_Giant_300` | Timewarped Rewinder | MINION | 3 | 是 | 1510 | recruit-only text；卡面：[x]After your hero takes damage, rewind it and give your Demons +1 Health. |
| `BG34_Giant_318` | Timewarped Murk-Eye | MINION | 5 | 是 | 1500 | recruit-only text；卡面：At the end of your turn, trigger all friendly Battlecries. |
| `BG26_175` | Elemental of Surprise | MINION | 6 | 是 | 1497 | recruit-only text；卡面：Divine Shield This minion can triple with any Elemental. |
| `BG34_Giant_009` | Timewarped Alleycat | MINION | 3 | 是 | 1333 | recruit-only text；卡面：At the end of your turn, summon a Tabbycat with this minion's stats. |
| `BG_ICC_026t` | Skeleton | MINION | 1 | 是 | 1304 | no rules text |
| `BG34_PreMadeChamp_031` | Timewarped Stormcloud | MINION | 5 | 是 | 1286 | recruit-only text；卡面：[x]Deathrattle and Avenge (3): Get a Tavern Tempest. |
| `BG31_HERO_005_Buddy` | Mini-Zerek | MINION | 2 | 是 | 1281 | recruit-only text；卡面：Battlecry: Choose a minion in the Tavern. Transform into a copy of it. |
| `BG34_Giant_201` | Timewarped Boar | MINION | 3 | 是 | 1200 | recruit-only text；卡面：[x]Whenever every third friendly Timewarped Boar dies, get a random Golden Beast. (0 left!) |
| `BG34_Giant_777` | Timewarped Behemoth | MINION | 5 | 是 | 1193 | recruit-only text；卡面：[x]Taunt After you buy an Elemental, gain its stats. |
| `BG27_HERO_801_Buddy` | Veranus, Stormlord's Mount | MINION | 2 | 是 | 1150 | recruit-only text；卡面：[x]At the end of your turn,   transform the minion to the   left of this into one from a    Tier higher (up to Tier 7!) |
| `TB_BaconShop_HERO_45_Buddy` | Loyal Henchman | MINION | 2 | 是 | 1099 | recruit-only text；卡面：[x]After you kill a second minion each combat, get a plain copy of it. |
| `TB_BaconShop_HERO_57_Buddy` | Chromie | MINION | 4 | 是 | 1056 | recruit-only text；卡面：One Refresh each turn is helpful! (1 left!) |
| `BG25_HERO_105_Buddy` | Talent Scout | MINION | 5 | 是 | 1043 | recruit-only text；卡面：[x]Battlecry: Make a Buddy Golden. |
| `BG34_Giant_320` | Timewarped Mystic | MINION | 5 | 是 | 1002 | recruit-only text；卡面：[x]After you sell 3 Murlocs, your Tavern spells give an extra +2/+1 this game. (3 left!) |
| `BG37_Giant_523` | Timewarped Duke | MINION | 3 | 是 | 965 | recruit-only text；卡面：Has +3/+3 for each card you've discarded this game (wherever this is). |
| `BG34_Giant_598` | Timewarped Mothership | MINION | 3 | 是 | 919 | recruit-only text；卡面：Avenge (4): Get a random Protoss minion. |
| `BG31_HERO_003_Buddy` | Outland Sunbeam | MINION | 4 | 是 | 899 | recruit-only text；卡面：[x]Battlecry: Discover a Tavern spell that costs (3) or more from any Tier. |
| `BG20_HERO_242_Buddy` | Baby Kodo | MINION | 4 | 是 | 871 | recruit-only text；卡面：Battlecry: Refresh the Tavern with a minion of each Tier. |
| `BG28_HERO_800_Buddy` | Reliquary Attendant | MINION | 3 | 是 | 802 | recruit-only text；卡面：Once per turn, after you cast a Tavern spell, get a new copy of it. |
| `BG26_HERO_104_Buddy` | Akali, Rock Rhino | MINION | 3 | 是 | 700 | recruit-only text；卡面：[x]At the end of every 2  turns, get a plain copy of the left-most card in your hand. (2 turns left!) |
| `BG22_HERO_002_Buddy` | Frostwolf Lieutenant | MINION | 2 | 是 | 665 | recruit-only text；卡面：At the end of your turn, give your left-most minion +10 Attack. |
| `BG34_Giant_206` | Timewarped Murky | MINION | 5 | 是 | 626 | recruit-only text；卡面：[x]At the end of your turn, gain +2/+2. (Improved by each Battlecry you've triggered this game!) |
| `BG33_HERO_000_Buddy` | Stoneshell Guardian | MINION | 5 | 是 | 610 | recruit-only text；卡面：[x]The first Triple Reward you play each turn Discovers from Golden minions. (1 left!) |
| `TB_BaconShop_HERO_70_Buddy` | Lil' K.T. | MINION | 3 | 是 | 530 | recruit-only text；卡面：[x]At the start of your turn, get a plain minion from your lowest-Health opponent's warband. |
| `BG34_Giant_207` | Timewarped Murcules | MINION | 3 | 是 | 503 | recruit-only text；卡面：[x]Divine Shield Whenever this kills a minion, give the left-most minion in your hand +6/+6. |
| `TB_BaconShop_HERO_10_Buddy` | Bilgewater Mogul | MINION | 4 | 是 | 499 | recruit-only text；卡面：At the end of your turn, increase your maximum Gold by 1. |
| `BG34_Giant_801` | Timewarped Astrogill | MINION | 5 | 是 | 484 | recruit-only text；卡面：While this is in your hand, after a different friendly Murloc gains stats, gain +3/+2. |
| `TB_BaconShop_HERO_74_Buddy` | Evergreen Botani | MINION | 4 | 是 | 430 | recruit-only text；卡面：At the end of your turn, get a random minion of your Tier. |
| `BG28_HERO_400_Buddy` | Box Cars | MINION | 4 | 是 | 414 | recruit-only text；卡面：[x]At the start of your turn, roll a 6-sided die. Discover a  Tavern spell of that Tier. |
| `TB_BaconShop_HERO_49_Buddy` | Magnus Manastorm | MINION | 4 | 是 | 405 | recruit-only text；卡面：[x]Two Refreshes each turn are free. (0 left!) |
| `TB_BaconShop_HERO_11_Buddy` | Lucifron | MINION | 5 | 是 | 398 | recruit-only text；卡面：Your end of turn effects trigger an extra time. |
| `TB_BaconShop_HERO_36_Buddy` | Asher the Haberdasher | MINION | 2 | 是 | 375 | recruit-only text；卡面：[x]After you sell a minion, gain two +1/+1 hats that pass to a friendly minion when sold. |
| `BG31_HERO_802_Buddy` | Probius | MINION | 4 | 是 | 365 | recruit-only text；卡面：[x]Magnetic After you Magnetize this to   a Mech, make it Golden. |
| `BG_EX1_564` | Faceless Manipulator | MINION | 1 | 是 | 315 | recruit-only text；卡面：Battlecry: Choose a minion and become a copy of it. |
| `TB_BaconShop_HERO_64_Buddy` | Dagwik Stickytoe | MINION | 2 | 是 | 284 | recruit-only text；卡面：[x]At the end of your turn, give a random friendly Golden minion +5/+5. |
| `TB_BaconShop_HERO_01_Buddy` | SI:7 Scout | MINION | 1 | 是 | 265 | recruit-only text；卡面：After you buy a card, gain +2/+2. |
| `BG_CFM_315t` | Tabbycat | MINION | 1 | 是 | 252 | no rules text |
| `BG20_HERO_280_Buddy` | Living Nightmare | MINION | 2 | 是 | 247 | recruit-only text；卡面：[x]After you buy a card, minions in the Tavern have +2/+2 this turn. |
| `TB_BaconShop_HERO_55_Buddy` | Sparkfin Soothsayer | MINION | 2 | 是 | 238 | recruit-only text；卡面：[x]Battlecry: Transform minions in the Tavern into  Murlocs of the same Tier. |
| `BG22_HERO_003_Buddy` | Stormpike Lieutenant | MINION | 4 | 是 | 221 | recruit-only text；卡面：At the end of your turn, give your right-most minion +10 Health. |
| `BG24_HERO_204_Buddy` | Enhance-o Medico | MINION | 1 | 是 | 217 | recruit-only text；卡面：[x]After you buy a minion, gain +3/+3 for each Bonus Keyword it has. |
| `BG20_HERO_101_Buddy` | Baby Elekk | MINION | 3 | 是 | 207 | recruit-only text；卡面：Whenever you play a minion with less Attack than this, give it +1/+1 and improve this. |
| `TB_BaconShop_HERO_53_Buddy` | Valithria Dreamwalker | MINION | 1 | 是 | 203 | recruit-only text；卡面：Whenever a Dragon enters your warband or the Tavern, gain +1/+1. |
| `BG26_HERO_101_Buddy` | Shining Sailor | MINION | 3 | 是 | 190 | recruit-only text；卡面：Divine Shield The Tavern offers an extra Pirate whenever it is Refreshed. |
| `BG35_150t` | Demon Fodder | MINION | 1 | 是 | 178 | recruit-only text；卡面：While this is in the Tavern, it feeds itself to a random friendly Demon and refills the slot. |
| `TB_BaconShop_HERO_90_Buddy` | Burth | MINION | 4 | 是 | 168 | recruit-only text；卡面：After you Discover a minion, give it +2/+2 and improve this. |
| `BG20_HERO_102_Buddy` | Dranosh Saurfang | MINION | 4 | 是 | 142 | recruit-only text；卡面：After you buy a minion, gain half its stats. |
| `TB_BaconShop_HERO_38_Buddy` | Crazy Monkey | MINION | 1 | 是 | 140 | recruit-only text；卡面：[x]When you sell this, feed 1 Banana to your minions.   After you cast 2 spells,   improve this. (2 left!) |
| `BG20_HERO_103_Buddy` | Death's Head Sage | MINION | 3 | 是 | 118 | recruit-only text；卡面：After you get a Blood Gem, get an extra copy of it. |
| `BG_BOT_312t` | Microbot | MINION | 1 | 是 | 43 | no rules text |
| `BG37_330t` | Monkey | MINION | 1 | 是 | 30 | no rules text |
| `BG29_864t` | Deserted Golem | MINION | 1 | 是 | 7 | no rules text |
| `BGDUO_107` | Doting Dracthyr | MINION | 3 | 是 | 7 | recruit-only text；卡面：At the end of your turn, give your teammate's minions +1 Attack. |
| `BGDUO_104` | Friendly Saloonkeeper | MINION | 2 | 是 | 6 | recruit-only text；卡面：Battlecry: Your teammate gets a Tavern Coin. |
| `BG30_MagicItem_442t` | Blood Golem | MINION | 1 | 是 | 4 | no rules text |
| `BGDUO31_207` | Wheeled Crewmate | MINION | 3 | 是 | 4 | recruit-only text；卡面：[x]Deathrattle: Reduce the Cost of upgrading your team's Taverns by (1). |
| `BG22_HERO_305t` | Onyxian Whelp | MINION | 1 | 是 | 3 | no rules text |
| `BG31_243` | Portal in a Fountain | BATTLEGROUND_SPELL | 3 | 是 | 3 | Tavern spell cast in the Recruit phase；卡面：Pass a minion in the Tavern. |
| `BGDUO31_205` | Selfless Sightseer | MINION | 5 | 是 | 3 | recruit-only text；卡面：[x]Battlecry: Increase your team's maximum Gold by (1). |
| `BGDUO_108` | Mirror Monster | MINION | 4 | 是 | 3 | recruit-only text；卡面：When you buy or Discover this, get an extra copy and Pass it. |
| `BG31_242` | Bargain Bundle | BATTLEGROUND_SPELL | 5 | 是 | 2 | Tavern spell cast in the Recruit phase；卡面：Discover a minion. Your teammate gets the other options. |
| `BG31_244` | Portal in a Crystal | BATTLEGROUND_SPELL | 5 | 是 | 2 | Tavern spell cast in the Recruit phase；卡面：Pass a friendly non-Golden minion. |
| `BGDUO_110` | Feisty Freshwater | MINION | 4 | 是 | 2 | recruit-only text；卡面：[x]Deathrattle: You and your teammate each gain two free Refreshes. |
| `BGDUO_115` | Jumping Jack | MINION | 3 | 是 | 2 | recruit-only card text；卡面：[x]After the first time this is sold, Pass it. |
| `BGDUO31_201` | Gathering Stormer | MINION | 2 | 是 | 1 | recruit-only text；卡面：[x]When you sell this, your teammate gains 1 Gold. (Improves each turn!) |
| `BGDUO31_212` | Mantid King | MINION | 4 | 是 | 1 | recruit-only card text；卡面：[x]After your team Passes, randomly gain Venomous, Taunt, or Divine Shield until next turn. |
| `BGDUO33_140` | Bottom Feeder | MINION | 3 | 是 | 1 | recruit-only text；卡面：[x]At the end of your turn, you and your teammate each get a random Tier 1 card. |
| `BGDUO_109` | Support System | MINION | 5 | 是 | 1 | recruit-only text；卡面：[x]At the end of your turn, give a minion in your teammate's warband Divine Shield. |
| `BGDUO_111` | Generous Geomancer | MINION | 2 | 是 | 1 | recruit-only text；卡面：Deathrattle: You and your teammate each get a Blood Gem. |
| `BGDUO_117` | Puddle Prancer | MINION | 3 | 是 | 1 | recruit-only card text；卡面：After this is Passed, gain +4/+4. |
| `BGDUO_119` | Orc-estra Conductor | MINION | 3 | 是 | 1 | recruit-only text；卡面：[x]Battlecry: Give a minion +2/+2 (Improved by each Orc-estra your team   has played this game). |
| `BGDUO_121` | Man'ari Messenger | MINION | 5 | 是 | 1 | recruit-only text；卡面：Battlecry: Minions in your team's Taverns have +3/+2 this game. |
| `BG20_GEM_DivineShielde` | Shielded | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BG20_GEM_Reborne` | Re-boar-ned | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn |
| `BG20_GEM_Taunte` | Taunted | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Taunt |
| `BG20_GEMe` | Blood Gem | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Increased stats from Blood Gem (but invisible banner) |
| `BG20_GEMe2` | Blood Gems | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+1/+1. |
| `BG20_HERO_100_Buddy_e` | Snarling | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG20_HERO_101p` | See the Light | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Choose a minion in the Tavern. Set its stats to 2 and add it to your hand. |
| `BG20_HERO_102p` | For the Horde! | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Minions in the Tavern have +1/+1. Improves after you buy 3 minions. (3 left!) |
| `BG20_HERO_102pe` | Horde Hoard | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Stats increased by For the Horde! |
| `BG20_HERO_201p` | Spirit Swap | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Choose 2 minions. They gain each other's Attack until next turn. |
| `BG20_HERO_202p` | Power of the Storm | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：At the start of every turn, choose from 2 new Hero Powers. |
| `BG20_HERO_202pe` | Shifting Hero Power | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Each turn, transform into a random Hero Power. |
| `BG20_HERO_242p` | Natural Balance | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After you buy 20 Tiers' worth of cards, get a Triple Reward. (20 left!) |
| `BG20_HERO_280_Buddye2` | Nightshot | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG20_HERO_280p5` | Glaive Ricochet | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Once per turn, after you buy 3 minions, get a plain copy of one of them. (3 left!) |
| `BG20_HERO_282pe` | Fragrant | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG20_HERO_283p` | Dungar's Gryphon | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Choose a new flightpath. Complete it to get a bonus! |
| `BG20_HERO_283p_t1` | Westfall | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]In 1 turn, get a random 1-Cost Tavern spell. (1 turn left!) |
| `BG20_HERO_283p_t3` | Eastern Plaguelands | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]In 3 turns, Discover a minion of your Tier. (3 turns left!) |
| `BG20_HERO_301p` | Devour | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Sell a friendly minion. Spit its stats onto another. |
| `BG20_HERO_301pe` | Spat Upon | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG21_013e` | Job Whelp Done | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG21_HERO_000p` | Conviction | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Give 1 random friendly minion +1/+1. Passive: After each combat, choose an improvement. |
| `BG21_HERO_000pe` | Blessed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG21_HERO_010p` | I Spy | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Discover a plain copy of a minion from your next opponent's warband. |
| `BG21_HERO_020p` | Stir the Pot | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Throw a minion in your pot. When you've gathered 3, Discover from their types. (3 left!) |
| `BG21_HERO_030p` | Pilot the Shredder | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Start the game with a 2/1 Shredder that summons a minion from your hand and gives it Divine Shield. |
| `BG21_HERO_030te` | Shreddered | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BG22_402e` | Royalty | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+{0}/+{1}. |
| `BG22_HERO_004p` | Twice as Nice | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After the Tavern is Refreshed, copy its highest-Tier minion and Freeze them both. |
| `BG22_HERO_200p` | MechGyver | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After 9 friendly minions die, get a random Mech. |
| `BG22_HERO_201p` | Expedition Plans | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Skip your first turn. Discover minions from Tiers 6, 4, and 2 to get at those Tiers. |
| `BG22_HERO_201pe` | Unplayable | ENCHANTMENT | - | 是 | 0 | no rules text |
| `BG22_HERO_305e` | Growing Whelp | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG23_HERO_303p2` | Detective for Hire | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Look at 2 minions. Guess which one your next opponent had last combat for a Tavern Coin. |
| `BG23_HERO_306p` | Reclaimed Souls | HERO_POWER | - | 是 | 0 | Discover after combat (Recruit phase)；卡面：[x]Discover a plain copy of a minion that died last combat. (Unlocks on Turn 3.) |
| `BG23_Spellcraft_e` | Spellcraft In-Hand Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Attachment is discarded at end of turn. [DNT] |
| `BG24_003_G` | Nether Drake | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]At the end of your turn, give your Dragons +4/+2 and improve this. |
| `BG24_003e` | Nether Again | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG24_012e` | Bubbled Up | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG24_017e` | Balled Up Minions | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG24_500e` | Guarded by Amber | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG24_HERO_100p` | Whodunit? | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：At the start of the game, choose one of two Quests. |
| `BG24_HERO_204_Buddye2` | Tuned Up | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG24_HERO_204p` | Enhancification | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After the Tavern is Refreshed, give a random minion in it a random Bonus Keyword, twice. |
| `BG24_Reward_719te` | Golden Hammered | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Golden until next turn. |
| `BG25_005e` | Jellied | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG25_011_G` | Nerubian Deathswarmer | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]Battlecry: Your Undead have +2 Attack this game (wherever they are). |
| `BG25_011e2` | Undead Army | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG25_014e` | OM NOM NOM | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG25_022e` | Scarlet Fear | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG25_032e` | Loot Get | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG25_HERO_105p` | Sign a New Artist | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover a Buddy. (Unlocks at Tier 2.) |
| `BG26_137_G` | Bream Counter | MINION | 4 | 是 | 0 | recruit-only text；卡面：While this is in your hand, after you play a Murloc, gain +12/+12. |
| `BG26_137e` | Accounted For | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_146_Ge2` | Lullabot | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of your turn, gain +2 Health. |
| `BG26_146e2` | Lullabot | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of your turn, gain +1 Health. |
| `BG26_146e3` | Lulling | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_147e` | Accord-o-Tron | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the start of your turn, gain 0 Gold. |
| `BG26_174_G` | Soul Rewinder | MINION | 2 | 是 | 0 | recruit-only text；卡面：After your hero takes damage, rewind it and give this +4 Health. |
| `BG26_174e` | Be Kind, Rewind | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_175e` | Surprise! | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats and Divine Shield. |
| `BG26_350e2` | Unplayable | ENCHANTMENT | - | 是 | 0 | no rules text |
| `BG26_354e` | Chorus | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_523_G` | Tichondrius | MINION | 6 | 是 | 0 | recruit-only card text；卡面：[x]After your hero takes damage, give your Demons +4/+4. At the end of     your turn, improve this. |
| `BG26_523e` | Dreadlord's Embrace | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_525_G` | Imposing Percussionist | MINION | 4 | 是 | 0 | recruit-only card text；卡面：[x]Battlecry: Discover 2 Demons. Deal damage to your hero equal to their Tiers. |
| `BG26_802e` | Banana Slammed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0 Attack. |
| `BG26_805e` | Entranced | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0  for this combat only. |
| `BG26_810e` | Gun Power | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_814e` | Serenaded | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_963e` | Synthesized | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_HERO_102p` | Major Hymn | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Twice per turn, give a minion Attack equal to your Tier. (Swaps to Health next turn!) |
| `BG26_HERO_102p2` | Minor Hymn | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Twice per turn, give a minion Health equal to your Tier. (Swaps to Attack next turn!) |
| `BG26_HERO_102pe` | Inge's Hymn | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG26_HERO_104p` | Upbeat Harmony | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]At the end of every 3 turns, get a plain copy of the left- most card in your hand. (3 turns left!) |
| `BG26_ICC_901_G` | Drakkari Enchanter | MINION | 5 | 是 | 0 | recruit-only text；卡面：Your end of turn effects trigger three times. |
| `BG27_005e` | Hooktailed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG27_084e` | Spruced Up | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0 and Reborn. |
| `BG27_084t2e` | Supported | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0 Attack and Windfury. |
| `BG27_HERO_801p2` | Choose Your Champion | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Passive. At the start of the game, Discover a Tier 7 minion to get after you   spend 60 Gold. (60 left!) |
| `BG27_HERO_801p2e` | Unplayable | ENCHANTMENT | - | 是 | 0 | no rules text |
| `BG28_168e` | Ooh, Shiny! | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_169e` | Azerite Power | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_306e` | Steadfast | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_309e` | Mummified | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn |
| `BG28_503e` | Fortification | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0 and Taunt. |
| `BG28_520e` | Tricky | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_520e2` | Trousers On | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Taunt |
| `BG28_520e3` | Trousers Off | ENCHANTMENT | - | 是 | 0 | taunt removal already present in logged tags；卡面：Taunt removed. |
| `BG28_551e` | Redeemed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_573e` | Caught Off Guard | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Health set to 1. |
| `BG28_582_G` | Mangled Bandit | MINION | 3 | 是 | 0 | recruit-only text (Activate)；卡面：Activate (0): Discard a card to get 6 Blood Gems. |
| `BG28_590_G` | Emerald Proto-Whelp | MINION | 1 | 是 | 0 | recruit-only text；卡面：At the end of your turn, gain +2/+2. |
| `BG28_590e` | Proto Power | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0 |
| `BG28_595_G` | Ignition Specialist | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]At the end of your turn, get 4 random Tavern spells. |
| `BG28_707_G` | Living Azerite | MINION | 5 | 是 | 0 | recruit-only text；卡面：Whenever you cast a Tavern spell, give Elementals in the Tavern +3/+3 this game twice. |
| `BG28_810` | Tavern Coin | BATTLEGROUND_SPELL | 1 | 是 | 0 | Tavern spell cast in the Recruit phase；卡面：Gain 1 Gold. |
| `BG28_814e` | Echoing Roar | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of your turn, gain +0/+0. |
| `BG28_814e2` | Echoed Roar | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_825e` | Stop Rite There! | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0 and Taunt. |
| `BG28_845e` | It's Minion Nature | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_884e` | Overconfident [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Gain 3 Gold if you win your next combat or 1 Gold if you tie. |
| `BG28_888e` | Spot of Tea | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_897e` | Dished Out | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_966e` | How Do You Like 'Em? | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG28_HERO_400_Buddy_G` | Box Cars | MINION | 4 | 是 | 0 | recruit-only text；卡面：[x]At the start of your turn, roll two 6-sided dice. Discover a Tavern spell from each of those Tiers. |
| `BG28_HERO_400p` | Lucky Roll | HERO_POWER | - | 是 | 0 | gold roll (Recruit phase)；卡面：[x]Roll a 6-sided die. Gain that much Gold. (Cannot be used again for that many turns!) |
| `BG28_HERO_400p2` | Lucky Roll | HERO_POWER | - | 是 | 0 | Lucky Roll / Snake Eyes (Recruit phase)；卡面：[x]Roll a 6-sided die. Gain that much Gold. (Can be used again in 0 turns!) |
| `BG28_HERO_800_Buddy_G` | Reliquary Attendant | MINION | 3 | 是 | 0 | recruit-only text；卡面：Once per turn, after you cast a Tavern spell, get 2 new copies of it. |
| `BG28_HERO_800p` | Reliquary Research | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Every third Tavern spell you buy costs (0). (2 left!) |
| `BG28_HERO_801p` | Blessing of the Nine Frogs | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Get a random Tavern spell. |
| `BG29_120e` | Hags Gon' Hate | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn |
| `BG29_300e` | Still Hungry | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG29_813e` | Persistent Poet Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | post-combat bookkeeping (Persistent Poet)；卡面：Adjacent Minions to a Persistent Poet permanently keep your enchantments from combat. |
| `BG29_844e` | Chimera Rage | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG30_103_G` | Free Travel Winner | MINION | 2 | 是 | 0 | recruit-only text；卡面：Mission: Once this minion survives combat, get 2 Triple Rewards. |
| `BG30_123_G` | Fearless Foodie | MINION | 3 | 是 | 0 | recruit-only text；卡面：Choose One - Your Blood Gems give an extra +2/+2 this game; or Get 8 Blood Gems. |
| `BG30_124e` | Thunderous | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG30_129e` | Down in the Catacombs | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG30_804e` | Robust | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Stats set to 0/0. |
| `BG30_HERO_304p` | Fantastic Treasure | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]On Turn 5, choose a Lesser Trinket to buy. (4 turns left!) |
| `BG31_148e` | System Hacked | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_149_G` | Bubble Gunner | MINION | 1 | 是 | 0 | recruit-only text；卡面：Battlecry: Gain 2 random Bonus Keywords. |
| `BG31_177_G` | Mechagnome Interpreter | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]Whenever you play or Magnetize a Mech, give it +6/+2. |
| `BG31_177e` | Interpreted | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_330e` | Tavern spell discount | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Your next Tavern spell costs less. |
| `BG31_816_G` | Fire Baller | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]When you sell this, give your minions +2 Attack. Improve your future Ballers. |
| `BG31_816e` | Fire Balling | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_816pe` | Baller Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Tracks how many Ballers the player has sold. [DNT] |
| `BG31_818_G` | Snow Baller | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]When you sell this, give your minions +2 Health. Improve your future Ballers. |
| `BG31_818e` | Snow Balling | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_871_G` | Batty Terrorguard | MINION | 6 | 是 | 0 | recruit-only text；卡面：[x]After you cast a Tavern spell, another friendly Demon consumes a minion in the Tavern to gain double its stats. |
| `BG31_873pe2` | Ashen Corruptor Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Tracks shop buffs from Ashen Corruptor. [DNT] |
| `BG31_881te` | Hurrying | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_881te2` | Time Management Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the start of your next turn, give your minions stats twice. [DNT] |
| `BG31_881te3` | Dilly-Dallying | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_886t2e` | One Forest All | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_886te` | All Forest One | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_HERO_003p` | The Galaxy's Lens | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Get a copy of the last Tavern spell you cast. Each turn, your next Hero Power costs (1) less. |
| `BG31_HERO_005p` | Cloning Gallery | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Once per game, summon an exact copy of a friendly minion. |
| `BG31_HERO_802pt4e` | Immortalized | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG31_HERO_802pt5e` | Prismatic Alignment | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_235e` | Surfing | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_236` | Aureate Laureate | MINION | 1 | 是 | 0 | recruit-only text；卡面：Divine Shield This minion is always Golden, but doesn't give a Triple Reward. |
| `BG32_325e` | Multifaceted | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_330_Ge` | Flighty | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_332_G` | Apprentice of Sefin | MINION | 4 | 是 | 0 | recruit-only text；卡面：At the end of your turn, gain +4/+4 and two random Bonus Keywords. |
| `BG32_332e7` | SI Training | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：+0/+0 and a Bonus Keyword. |
| `BG32_336_G` | Gormling Gourmet | MINION | 3 | 是 | 0 | recruit-only text；卡面：[x]Taunt Battlecry and Deathrattle:   Get 2 Seafood Stews. |
| `BG32_337e` | Stewed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_822e` | Fire-forged | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_873_G` | Ashen Corruptor | MINION | 4 | 是 | 0 | recruit-only text；卡面：[x]After your hero takes damage, rewind it and give minions in the Tavern +2/+2 this turn. |
| `BG32_873e` | Ashen | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Stats increased by Ashen Corruptor. |
| `BG32_892_G` | Dream Inquisitor | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]Whenever you cast a Tavern spell, deal 1 damage to your hero and give your   Demons +1/+1, twice. |
| `BG32_892e` | Inquisited | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG32_HERO_001p` | Wisdom of Ancients | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Increase your maximum Gold by 1. |
| `BG32_HERO_002p` | Growing Collection | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]On Turn 8, choose a Greater Trinket to buy. (7 turns left!) |
| `BG33_325e` | Gear-guarded | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BG33_809_G` | Divine Sparkbot | MINION | 4 | 是 | 0 | recruit-only text；卡面：Taunt, Divine Shield Deathrattle: Get 2 Sanctifies. |
| `BG33_811e` | Healthy | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG33_812e` | Hostile | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG33_813e` | Selfish | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG33_817e` | Sanctified | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG33_823_G` | Sky Admiral Rogers | MINION | 6 | 是 | 0 | recruit-only text；卡面：[x]After you spend 10 Gold, get two random Bounties. (10 Gold left!) |
| `BG33_826e` | Wiz-dom | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG33_893_G` | Primitive Painter | MINION | 6 | 是 | 0 | recruit-only text；卡面：After you play a card from Tier 3 or below, give your Murlocs +8/+8. |
| `BG33_893e` | Primitive | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG33_HERO_001p_ALT` | Heroic Inspiration | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After 15 friendly minions attack, get a Triple Reward. (15 left!) |
| `BG34_142e` | Enthusiastic | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_145e` | Futuristic | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_175e` | Jousted | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_320e` | Time-Tested | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_322e` | Stalwart | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_500_G` | Flaming Enforcer | MINION | 4 | 是 | 0 | recruit-only text；卡面：[x]At the end of your turn, consume the highest-Health minion in the Tavern to gain double its stats. |
| `BG34_604e` | Underdog's Courage | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_637e` | Chromatic | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_854e` | Eastern Winds | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_854pe` | Random minion Tavern Minion Buff Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：A random minion in the Tavern gains stats. |
| `BG34_856_G` | Waveling | MINION | 3 | 是 | 0 | recruit-only text；卡面：[x]Deathrattle: After the Tavern is Refreshed this game, give a random minion in it +6/+6 twice. |
| `BG34_888e` | Tomb Turned | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Will die if played this turn. |
| `BG34_889e` | Bronze Flight | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0 Attack. |
| `BG34_950e` | Slab-grown | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Stats set to 0/0. |
| `BG34_950e2` | Stony | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_BlackMarket` | Timewarped Tavern System | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：[x]On Turns 6 and 9, visit the Timewarped Tavern. (6 turns left!) |
| `BG34_Giant_110e` | Polished and Sharpened | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_Giant_311e` | Active Consumption | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_Giant_362e2` | Spirit of the Beast | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_Giant_362pe` | Goldrinn's Blessing Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Your Beasts have increased stats for the rest of the game. |
| `BG34_Giant_671e` | Timewarped Zerus Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Transform each turn [DNT] |
| `BG34_Giant_671e2` | Shifting | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Stats set to 0/0. Transforms each turn. |
| `BG34_Giant_680e` | Divine Blade | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BG34_Giant_801e` | Astronomical | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_HERO_000p` | Alternate Timeline | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]On Turn 8, visit the Major Timewarp. (7 turns left!) |
| `BG34_HERO_001p` | Mana Per Minute | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Refresh the Tavern with Tavern spells. |
| `BG34_HERO_002p` | Double Time | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]You only need 2 copies to make minions Golden.  They give Tavern Coins instead of Triple Rewards. |
| `BG34_HERO_004p` | Warped Conflux | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]On Turn 5, visit the Minor Timewarp. (4 turns left!) |
| `BG34_PreMadeChamp_065e` | Longboat Raid | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_Treasure_609pe` | TW Lasso Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Return Enchanted Lasso to your hand at start of turn. |
| `BG34_Treasure_610` | Timewarped Scroll | BATTLEGROUND_SPELL | 3 | 是 | 0 | Tavern spell cast in the Recruit phase；卡面：Each turn this is in your hand, transform into a random 2-Cost card from the Minor Timewarp. |
| `BG34_Treasure_610e` | Timewarped Evolving | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Transforming into random cards from the first Timewarp. |
| `BG34_Treasure_900e` | Timewarped Evolving Tavern Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Return Evolving Tavern to your hand at start of turn. |
| `BG34_Treasure_902e` | Stolen from Time Itself | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：This card is from another timeline! |
| `BG34_Treasure_905e` | Rat in a Cage | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG35_143_G` | Deepwater Chieftain | MINION | 4 | 是 | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 Deepwater Clans. |
| `BG35_149e` | In Deep Water | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG35_150pe` | Fodder Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Tracks Fodders in your next 3 Refreshes. |
| `BG35_152_G` | Void Pup Trainer | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]Battlecry: Give minions in the Tavern from Tier 3 and below +10/+10 this game. |
| `BG35_152e` | Tier 3 and Below Buffed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG35_152pe` | Tier 3 and Below Shop Buff Player Enchant (DNT) | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Minions in the Tavern from Tier 3 and below have increased stats. (DNT) |
| `BG35_155_G` | Twisted Wrathguard | MINION | 6 | 是 | 0 | recruit-only text；卡面：After you sell a minion, add two Fodders to your next Refresh. |
| `BG35_431_G` | Earthsong Shaman | MINION | 6 | 是 | 0 | recruit-only text；卡面：[x]Windfury. At the end of your turn, this plays 2 Blood Gems on your  other minions. Repeat for each     Bonus Keyword this has. |
| `BG35_432_G` | Bristleback Bully | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]Taunt Deathrattle: Get 2 Blood Gems that also give a Quilboar Taunt. |
| `BG35_433_G` | Redtusk Thornraiser | MINION | 4 | 是 | 0 | recruit-only text；卡面：At the end of your turn, get 2 Blood Gems that also give a Quilboar Reborn. |
| `BG35_814e` | Survived | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BG35_951e` | Mighty | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG35_HERO_001p` | King of Duality | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：On Turn 4, Discover two Hero Powers to replace this. (3 turns left!) |
| `BG36_097e` | Ghur'sha's Control | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_106_G` | Cutthroat K'Thir | MINION | 4 | 是 | 0 | recruit-only text；卡面：Whenever you discard a card, give this and your Deity +8/+8. |
| `BG36_106e` | Cutthroat | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_116e` | Underrot Blight | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_204_G` | Headhunter Gryphon | MINION | 4 | 是 | 0 | recruit-only text；卡面：Rally: Get 2 random Beasts. |
| `BG36_305e` | Ooze Growth | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_305pe` | Growing Ooze Player Enchant [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Tracks how many Growing Oozes the player has discarded. [DNT] |
| `BG36_307e` | Discard Spell | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Discard after you play the other spell(s). |
| `BG36_307pe` | Discard Paired Cards Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | no rules text |
| `BG36_308e` | Discard Minion | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Discard after you play the other minion(s). |
| `BG36_344e` | Masterful | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_352e` | Broken Shackles | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_354_G` | Decoy Conjurer | MINION | 2 | 是 | 0 | recruit-only text (Activate)；卡面：Activate (2): Steal the 2 highest-Attack minions in the Tavern. |
| `BG36_520_G` | Bilgewater Breakout | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]Battlecry: Get a Lockbox. If you already have one, it opens 2 turns sooner instead. |
| `BG36_521_G` | Locked-up Mutineer | MINION | 3 | 是 | 0 | recruit-only text；卡面：[x]Deathrattle: Get a Lockbox. If you already have one, it opens 2 turns sooner instead. |
| `BG36_624e` | Well Repaired | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_640_G` | Gatekeeper Amalgam | MINION | 6 | 是 | 0 | recruit-only text；卡面：Whenever you cast a spell on this, it casts Misplaced Tea Set twice. |
| `BG36_704_G` | Shamanic Tidecaller | MINION | 5 | 是 | 0 | recruit-only text；卡面：Whenever you cast a spell on a Murloc, give Murlocs in your hand and board +6/+8. |
| `BG36_704e` | Shaman's Ritual | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_731_G` | Imp-lusionist | MINION | 4 | 是 | 0 | recruit-only text；卡面：Deathrattle: Get 2 copies of Methodical Madness. |
| `BG36_883e` | Bringing it Home | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Will gain +0/+0 if you win next combat. |
| `BG36_883e2` | Easy Win | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_HERO_000p` | Incubate | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discard a card to get a random Aberration. |
| `BG36_HERO_002p` | Dark Ritual | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Get 2 random minions. When you play one, discard the other. |
| `BG36_HERO_101p` | Void Power | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]At the start of the game, Discover a Tier 5 minion with a Dark Gift. It unlocks on Turn 7. (6 turns left!) |
| `BG36_HERO_101pe` | Unplayable | ENCHANTMENT | - | 是 | 0 | no rules text |
| `BG36_HERO_105p` | Feel Devastation | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Every 4 turns, Discover a minion with a Dark Gift. (4 turns left!) |
| `BG36_MagicItem_414e` | Pull Your Weight | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000t10e2` | Echoing Voice | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of your turn, trigger this minion's Battlecries. |
| `BG36_MidGameEffect_000t11e2` | Double Vision | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Get an extra copy of this. |
| `BG36_MidGameEffect_000t12e` | Persisting Horror | ENCHANTMENT | - | 是 | 0 | reborn already present in logged tags；卡面：Reborn. Is Reborn with full stats and Bonus Keywords. |
| `BG36_MidGameEffect_000t13e` | Harpy's Talons | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield, Windfury |
| `BG36_MidGameEffect_000t18e` | Replication | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of every 2 turns, get a plain copy of this. (2 turns left!) |
| `BG36_MidGameEffect_000t22e` | Amalgamation | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Has all minion types. |
| `BG36_MidGameEffect_000t2e3` | Defensive Sacrifice | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000t4e` | Incubation | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：In 2 turns, double this minion's stats. |
| `BG36_MidGameEffect_000t4e2` | Incubation | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：In 2 turns, double this minion's stats. (2 turns left!) |
| `BG36_MidGameEffect_000t4e3` | Incubation | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Stats set to 0/0. |
| `BG36_MidGameEffect_000t4e4` | Incubation | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000t61e2` | Golemancy | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Stats set to 0/0. |
| `BG36_MidGameEffect_000t64te` | Dexterity | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Whenever you play a card, gain +4/+4. |
| `BG36_MidGameEffect_000t64te2` | Dexterity | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000t65e` | Polarization | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of your turn, Magnetize a random Mech to this. |
| `BG36_MidGameEffect_000t69e` | Toxicity | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Venomous |
| `BG36_MidGameEffect_000t71e2` | Hostility | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0 Attack. |
| `BG36_MidGameEffect_000t79e` | Furtiveness | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Stealth |
| `BG36_MidGameEffect_000t7e` | Resistance | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0 Health. |
| `BG36_MidGameEffect_000t81e2` | Transcendence | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000t89e2` | Worship | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000t9e` | Admiration | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_MidGameEffect_000te3` | Offensive Sacrifice | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_001_G` | Obsessive Artisan | MINION | 2 | 是 | 0 | recruit-only text；卡面：Mission: Buy 5 cards to Discover two Tier 4 minions. (5 left!) |
| `BG37_006_G` | Nonchalant Napper | MINION | 5 | 是 | 0 | recruit-only text；卡面：Resilient Whenever this is attacked, get 2 random Tavern spells. |
| `BG37_007e` | Painful Promotion | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG37_009_G` | Future Fighter | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]At the end of your turn, reduce the cost of the next  two Battlecry minions you buy by (1). |
| `BG37_009e` | Battlecry discount | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Your next Battlecry minion(s) costs less. |
| `BG37_011_G` | Scaled Sovereign | MINION | 6 | 是 | 0 | recruit-only text (Activate)；卡面：[x]Activate (2): Cast  Dragonstorm twice. After you   play a Dragon, refresh this. |
| `BG37_012_G` | Twilight Traverser | MINION | 4 | 是 | 0 | recruit-only text；卡面：At the end of your turn, get 2 random Chromadrakes. |
| `BG37_014e` | Upheaval | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_016_G` | Effusive Dancer | MINION | 4 | 是 | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 random Elemental Invocations. |
| `BG37_019e` | Hammer It Home | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_022_G` | Gorloc Gardener | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]After you play 3 minions, get two random Tier 3 Tavern spells. (3 left!) |
| `BG37_031_G` | Hostile Haggler | MINION | 2 | 是 | 0 | recruit-only text；卡面：At the start of your turn, reduce the cost of two random cards in the Tavern by (2). |
| `BG37_031e` | Hostile Haggler enchant | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the start of your turn, reduce the cost of two random cards in the Tavern by (0). |
| `BG37_033_G` | Freedom Fighter | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]Whenever you buy a card that costs (2) or less, give your Pirates +5/+5 twice. |
| `BG37_033e` | Born to be Free | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_039e` | Saronite Power | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_041_G` | Patrolling Gargoyle | MINION | 2 | 是 | 0 | recruit-only text；卡面：Battlecry: Get 2 Unholy Rituals. |
| `BG37_049e` | Tainted | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_050e` | Erupted | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_051e` | Underrot Infestation | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_052_G` | Shambling Shadowfiend | MINION | 5 | 是 | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard a card and its neighbors. Gain 2 Gold for each discarded. |
| `BG37_176e` | Hardlight | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_178_G` | Light Generator | MINION | 6 | 是 | 0 | recruit-only text；卡面：After a friendly minion loses Divine Shield, your Tavern spells give an extra +4 Attack this game. |
| `BG37_231e` | Crooked Banker ench | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：reduced cost |
| `BG37_238_G` | Cut-rate Crewman | MINION | 1 | 是 | 0 | recruit-only text；卡面：Taunt This costs (2). |
| `BG37_304_G` | Timeless Mount | MINION | 4 | 是 | 0 | recruit-only text；卡面：Deathrattle and Rally: Get 2 Echoing Roars. |
| `BG37_311e` | Dragonstorm | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：At the end of your turn, gain +0/+0. |
| `BG37_311e2` | Dragonstormed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_312_G` | Temple Keeper | MINION | 5 | 是 | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Give another minion 4 random Bonus Keywords until next turn. |
| `BG37_312e` | Windfury Until Next Turn | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Windfury until next turn. |
| `BG37_312e2` | Reborn Until Next Turn | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn until next turn. |
| `BG37_312e3` | Taunt Until Next Turn | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Taunt until next turn. |
| `BG37_312e4` | Resilient Until Next Turn | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Resilient until next turn. |
| `BG37_312e5` | Venomous Until Next Turn | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Venomous until next turn. |
| `BG37_312e6` | Divine Shield Until Next Turn | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Divine Shiield until next turn. |
| `BG37_314_G` | Ambitious Cannoneer | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]Mission: End your turn with this at 6 Attack or higher to increase your maximum Gold by 2. |
| `BG37_318e` | Wide Variety | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_325_G` | Young Mukla | MINION | 2 | 是 | 0 | recruit-only text；卡面：Battlecry: Get 4 Tavern Dish Bananas. |
| `BG37_328_G` | Elder Moonbeast | MINION | 6 | 是 | 0 | recruit-only text；卡面：Whenever you cast a spell on this, give your Beasts +6/+6 this game (wherever they are). |
| `BG37_330_Gt` | Monkey | MINION | 1 | 是 | 0 | no rules text |
| `BG37_400e` | Got In Here | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_512e2` | N'raqi Ritual | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn until next turn. |
| `BG37_521_G` | Sickly Ooze | MINION | 4 | 是 | 0 | recruit-only text；卡面：Rally: Get 2 Growing Oozes. |
| `BG37_862_G` | Squirky | MINION | 3 | 是 | 0 | recruit-only text (Activate)；卡面：Activate (0): Choose a Tavern spell in your hand that gives stats. It gives an extra +6/+6. |
| `BG37_864e` | Ambitious | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_870_G` | Graveyard Skulker | MINION | 3 | 是 | 0 | recruit-only text (Activate)；卡面：Activate (0): Destroy another friendly Undead to gain 4 Gold. |
| `BG37_871_G` | Scaretaker | MINION | 4 | 是 | 0 | recruit-only text (Activate)；卡面：Activate (1): Cast Unholy Ritual on another Undead twice. |
| `BG37_883e` | Wave Watch | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_887e` | Driftaway | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_888e` | Dueling | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_890e` | Invoked Water | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield until next turn. |
| `BG37_891e` | Invoked Earth | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Taunt until next turn. |
| `BG37_891e2` | Invoked Elements | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_892e` | Invoked Fire | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn until next turn. |
| `BG37_893e` | Invoked Air | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Windfury until next turn. |
| `BG37_Giant_302_G` | Timewarped Cub | MINION | 3 | 是 | 0 | recruit-only text；卡面：Deathrattle: Get 2 Goldrinn's Blessings. |
| `BG37_Giant_307_G` | Timewarped Traverser | MINION | 3 | 是 | 0 | recruit-only text；卡面：[x]At the end of your turn, get 2 random Chromadrakes and trigger their Battlecries. |
| `BG37_Giant_523_G` | Timewarped Duke | MINION | 3 | 是 | 0 | recruit-only text；卡面：Has +6/+6 for each card you've discarded this game (wherever this is). |
| `BG37_Giant_523e` | The King of All | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG37_Giant_525e` | Bonus Growth | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_Giant_526e` | K'Thir'ed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_Giant_805_G` | Timewarped Mycologist | MINION | 3 | 是 | 0 | recruit-only text (Activate)；卡面：[x]Activate (2): Discover a Tavern spell and get a 1/1 Murloc to teach that spell, twice. |
| `BG37_Giant_806_G` | Timewarped Contortionist | MINION | 3 | 是 | 0 | recruit-only text；卡面：Rally: Your Tavern spells give an extra +2/+2 this game. |
| `BG37_Giant_820e` | Sepulchral | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_Giant_891_G` | Timewarped Clan Trainer | MINION | 3 | 是 | 0 | recruit-only text (Activate)；卡面：Activate (3): Triple the stats of your two lowest-Attack minions. |
| `BG37_Giant_891e` | Well-trained | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG37_Giant_901_G` | Timewarped Ball of Minions | MINION | 5 | 是 | 0 | recruit-only text (Activate)；卡面：[x]Activate (3): Give a different friendly minion double this minion's stats. |
| `BG37_Giant_911_G` | Timewarped Amalgam of the Deep | MINION | 3 | 是 | 0 | recruit-only text (Activate)；卡面：[x]Activate (1): Choose another friendly minion. Discover 2 minions of the same type. |
| `BG37_HERO_300p` | Strategic Edge | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Discover a Tier 1 minion. (Improved by each minion you've bought this turn!) |
| `BG37_HERO_301p` | Dawn of the Infinite | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Skip your first turn to visit the Major Timewarp instead. Lock cards you buy until you spend 45 Gold. (45 left!) |
| `BGDUO31_201_G` | Gathering Stormer | MINION | 2 | 是 | 0 | recruit-only text；卡面：[x]When you sell this, your teammate gains 2 Gold. (Improves each turn!) |
| `BGDUO33_150` | Dark Dazzler | MINION | 6 | 是 | 0 | recruit-only text；卡面：[x]After your teammate sells a minion, gain its stats. (Once per turn.) |
| `BGDUO33_150pe` | Dark Dazzler Player Enchantment [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：After you sell a minion, give your teammate's active Dark Dazzler its stats. |
| `BGDUO_100` | Wanderer Cho | MINION | 2 | 是 | 0 | recruit-only text；卡面：One Pass each turn is free. (1 left!) |
| `BGDUO_100_G` | Wanderer Cho | MINION | 2 | 是 | 0 | recruit-only text；卡面：Two Passes each turn are free. (2 left!) |
| `BGDUO_100e` | Passing Wanderer | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Free to pass. |
| `BGDUO_107e` | Doted On | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGDUO_108_G` | Mirror Monster | MINION | 4 | 是 | 0 | recruit-only text；卡面：When you buy or Discover this, get 2 extra copies and Pass them. |
| `BGDUO_109e` | Soldier to Cry On | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BGDUO_114` | Passenger | MINION | 1 | 是 | 0 | recruit-only text；卡面：The first time your team Passes each turn, gain +1/+2. |
| `BGDUO_114_G` | Passenger | MINION | 1 | 是 | 0 | recruit-only text；卡面：The first time your team Passes each turn, gain +2/+4. |
| `BGDUO_114e` | Bon Voyage | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGDUO_118` | Plunder Pal | MINION | 3 | 是 | 0 | recruit-only text；卡面：At the start of your turn, you and your teammate each gain 1 Gold. |
| `BGDUO_119e` | Orc-estrated | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGDUO_119pe` | Orc-estra Conductor Player Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Counts the number of Orc-estra Conductor your team played. [DNT] |
| `BGDUO_120` | Well Wisher | MINION | 5 | 是 | 0 | recruit-only text；卡面：Spellcraft: Pass a different non-Golden minion. |
| `BGDUO_121e` | Message Delivered | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BGDUO_700` | Voidpriest Cloner | MINION | 3 | 是 | 0 | recruit-only card text；卡面：[x]After you discard a non- Timewarped card, Pass a plain copy of it. (Once per turn.) |
| `BGDUO_HERO_100p` | [x] | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Start of Game: Copy your teammate's Hero Power. |
| `BGDUO_HERO_223_Buddy` | Halfus the Wise | MINION | 4 | 是 | 0 | recruit-only text；卡面：[x]At the start of your turn, Discover a Tavern spell of your Tier. (50% chance to Pass it!) |
| `BGFYM_000e` | Eye See You | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGFYM_011e` | Y'Charged | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Stats set to 0/0. |
| `BGS_004e` | Wrath Woven | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGS_071e` | Deflect-o-Shield | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGS_202e` | Void Echoes | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BGS_Treasures_030e` | Big Brann Play | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Your Battlecries trigger an extra time this turn. |
| `BG_BOT_911e` | Annoy-o-Module | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Taunt, Divine Shield |
| `BG_Consumed` | Consumed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG_DEEP_015e` | Prosthetic Hand | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn |
| `BG_EX1_059e` | Crazed Chemistry | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Attack and Health swapped. |
| `BG_OG_221e` | Saved | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield |
| `BG_RLK_824e` | Undead Fortitude | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG_ShopBuff` | Shop Buff Player Enchant (DNT) | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Minions in the Tavern have increased stats. (DNT) |
| `BG_ShopBuff_Elemental` | Elemental Shop Buff Player Enchantment (DNT) | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Elementals in the Tavern have increased stats. (DNT) |
| `BG_ShopBuff_Elemental_Ench` | Elemental Tavern Buffed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG_ShopBuff_Ench` | Tavern Buffed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG_ShopBuff_MultiRace` | MultiRace Shop Buff Player Enchantment (DNT) | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Tavern have increased stats. (DNT) |
| `BG_ShopBuff_MultiRace_Ench` | Tavern Buffed | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased stats. |
| `BG_TTN_401e` | Ancestral Technology | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `Bacon_Free_Refresh_Player_Ench` | Bacon_Free_Refresh_Player_Ench [DNT] | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Track free refreshes |
| `Bacon_TagTransferPlayerE` | TagTransferPlayerEnchant [DNT] | ENCHANTMENT | - | 是 | 0 | no rules text |
| `EBG_Spell_014e` | Pointy | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `EBG_Spell_032e` | Devourer Channeled | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `TB_BaconShopBadsongE` | Costs 0 | ENCHANTMENT | - | 是 | 0 | recruit-only text；卡面：Costs (0). |
| `TB_BaconShop_3ofKindChecke` | 3ofKindCheckPlayerEnchant | ENCHANTMENT | - | 是 | 0 | no rules text |
| `TB_BaconShop_8P_PlayerE` | BaconShop8PlayerEnchant | ENCHANTMENT | - | 是 | 0 | no rules text |
| `TB_BaconShop_FXWatcher` | Leaderboard FX Watcher [DNT] | ENCHANTMENT | - | 是 | 0 | no rules text |
| `TB_BaconShop_HERO_39_Buddy_e` | Fractured, Focused | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `TB_BaconShop_HERO_70_Buddy_G` | Lil' K.T. | MINION | 3 | 是 | 0 | recruit-only text；卡面：[x]At the start of your turn, get 2 plain minions from your lowest-Health opponent's warband. |
| `TB_BaconShop_HERO_76_Buddy_e` | Blessing of Air | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Windfury, Divine Shield, Taunt |
| `TB_BaconShop_HP_010` | Boon of Light | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Give a minion Divine Shield. |
| `TB_BaconShop_HP_011` | Galakrond's Greed | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Choose a minion in the Tavern. Then choose a higher Tier minion to replace it. |
| `TB_BaconShop_HP_014` | Stay Frosty | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x] Minions cost (2). The Tavern offers one fewer minion and Freezes at the end of each turn. |
| `TB_BaconShop_HP_015` | Tinker | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Discover a Magnetic Mech. (Unlocks at Tier 4.) |
| `TB_BaconShop_HP_020` | Prestidigitation | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Choose a Secret. Put it into the battlefield. |
| `TB_BaconShop_HP_022` | Snicker-snack | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Trigger a friendly minion's Battlecry. (Unlocks on Turn 3.) |
| `TB_BaconShop_HP_024` | Reborn Rites | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Give a minion Reborn until next turn. |
| `TB_BaconShop_HP_024e2` | Reborn Rite | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Reborn until next turn. |
| `TB_BaconShop_HP_033` | Menagerist | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Start the game with a 2/2 Amalgam with Venomous and all minion types. |
| `TB_BaconShop_HP_035` | All Patched Up | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Start the game with 30 extra Health. |
| `TB_BaconShop_HP_038` | Bananarama | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：At the start of each turn, get 2 Tavern Dish Bananas and give everyone else one. |
| `TB_BaconShop_HP_038e` | Banana Watcher | ENCHANTMENT | - | 是 | 0 | no rules text |
| `TB_BaconShop_HP_039t` | Puzzle Box | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]At the start of your turn, cast a random Tavern spell. (Unlocks on Turn 3.) |
| `TB_BaconShop_HP_040` | Brick by Brick | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Steal a random minion from the Tavern. Double its Health. |
| `TB_BaconShop_HP_040e` | Built Up | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0 Health. |
| `TB_BaconShop_HP_041` | A Tale of Kings | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Discover a minion of a specific minion type. Swaps type each turn. |
| `TB_BaconShop_HP_041b` | King of Mechs | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover a Mech. Swaps type each turn. |
| `TB_BaconShop_HP_041c` | King of Murlocs | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover a Murloc. Swaps type each turn. |
| `TB_BaconShop_HP_041h` | King of Elementals | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover an Elemental. Swaps type each turn. |
| `TB_BaconShop_HP_041i` | King of Quilboar | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover a Quilboar. Swaps type each turn. |
| `TB_BaconShop_HP_041l` | King of Aberrations | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover an Aberration. Swaps type each turn. |
| `TB_BaconShop_HP_044` | Procrastinate | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Skip your first two turns, then Discover a minion from Tier 3 and Tier 4. |
| `TB_BaconShop_HP_046` | Gonna Be Rich! | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Once per game, make a friendly minion Golden. |
| `TB_BaconShop_HP_047` | Lead Explorer | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Discover a minion from your Tier. Costs (1) more after each use. |
| `TB_BaconShop_HP_048` | Battle Brand | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After you buy 4 Battlecry minions, get a Brann Bronzebeard. (Once per game.) |
| `TB_BaconShop_HP_052` | Arcane Alteration | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Replace a card with a  random one of the same Tier. (Twice per turn.) |
| `TB_BaconShop_HP_057` | Adventure! | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]At the start of the game, Discover a Hero Power. |
| `TB_BaconShop_HP_061e` | ALL Will Burn! | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：Increased Attack. |
| `TB_BaconShop_HP_062` | Dream Portal | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]The Tavern offers an extra Dragon whenever it is Refreshed. |
| `TB_BaconShop_HP_063` | Clairvoyance | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：At the start of your turn, gain a free Refresh. |
| `TB_BaconShop_HP_064` | Queen of Dragons | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Discover a Dragon. (Unlocks at Tier 4.) |
| `TB_BaconShop_HP_065` | Demon Hunter Training | HERO_POWER | - | 是 | 0 | counts attacks; the reward is a Recruit-phase discount；卡面：[x]After 14 friendly minions attack, the first minion you buy each turn is free. (14 left!) |
| `TB_BaconShop_HP_065t2` | Spectral Sight | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：The first minion you buy each turn is free. |
| `TB_BaconShop_HP_066` | Verdant Spheres | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After you buy 3 minions, get a Tavern Coin. |
| `TB_BaconShop_HP_068` | Imprison | HERO_POWER | - | 是 | 0 | locks a Tavern card in hand (Recruit phase)；卡面：[x]Choose a card in the Tavern to lock in your hand. After 2 turns, unlock it. |
| `TB_BaconShop_HP_068e3` | Unplayable | ENCHANTMENT | - | 是 | 0 | no rules text |
| `TB_BaconShop_HP_069e` | Wingmen | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+2/+1. |
| `TB_BaconShop_HP_074` | Buried Treasure | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x] Dig for a Golden minion! (4 Digs left.) |
| `TB_BaconShop_HP_075` | Trash for Treasure | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Remove a friendly minion. Discover one from a Tier lower to get. |
| `TB_BaconShop_HP_076` | Piggy Bank | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Gain 2 Gold. Increases by 1 each turn. (Once per game.) |
| `TB_BaconShop_HP_077` | Bob's Burgles | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Refresh the Tavern with plain copies of your last  opponent's warband. |
| `TB_BaconShop_HP_081` | Friendly Wager | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Guess which player will win their next combat. If you're correct, get 3 Tavern Coins. |
| `TB_BaconShop_HP_082` | Everbloom | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After you upgrade the Tavern, gain 2 Gold. |
| `TB_BaconShop_HP_084` | Swap, Lock, & Shop It | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Swap a friendly non-Golden minion with a random one in the Tavern. |
| `TB_BaconShop_HP_085t` | Tavern Lighting | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Your Tavern spells give an extra +1/+1. At the start of every 3 turns, improve this. (3 turns left!) |
| `TB_BaconShop_HP_088` | Avalanche | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]After you play 3 Elementals, reduce the Cost of upgrading the Tavern by (3). |
| `TB_BaconShop_HP_101` | Come One, Come All! | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Darkmoon Tickets are in the Tavern! Get 3 to Discover a minion of your Tier. |
| `TB_BaconShop_HP_102` | Three Wishes | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]If you have two copies of a minion, find the third. (3 Wishes left!) |
| `TB_BaconShop_HP_104` | Saturday C'Thuns! | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]At end of turn, give a friendly minion +1/+1.   Repeat 0 times.   (Improves each turn!) |
| `TB_BaconShop_HP_104e` | Saturday C'Thuns! | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `TB_BaconShop_HP_105` | Avatar of N'Zoth | HERO_POWER | - | 是 | 0 | Start-of-Game summon only; Fish token carries the combat effect；卡面：[x]Start the game with a 2/2 Fish that gains all your Deathrattles in combat. |
| `TB_BaconShop_HP_106` | Prize Wall | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：[x]Every 4 turns, Discover a Darkmoon Prize. (4 turns left!) |
| `TB_BaconShop_HP_107e` | Sprout It Out! | ENCHANTMENT | - | 是 | 0 | stats and keywords only (logged as tags)；卡面：+1/+2 and Taunt. |
| `TB_BaconShop_HP_702t` | Rune of Damnation | HERO_POWER | - | 是 | 0 | recruit-only text；卡面：Destroy a friendly Undead to get a random Undead. (Unlocks at Tier 2.) |
| `TB_BaconUps_032t` | Microbot | MINION | 1 | 是 | 0 | no rules text |
| `TB_BaconUps_079` | Wrath Weaver | MINION | 1 | 是 | 0 | recruit-only text；卡面：[x]After you play a Demon, deal 1 damage to your hero and gain +2/+2, twice. |
| `TB_BaconUps_093t` | Tabbycat | MINION | 1 | 是 | 0 | no rules text |
| `TB_BaconUps_099` | Annoy-o-Module | MINION | 2 | 是 | 0 | recruit-only text；卡面：Magnetic Divine Shield Taunt |
| `TB_BaconUps_165` | Gentle Djinni | MINION | 5 | 是 | 0 | recruit-only text；卡面：[x]Taunt Deathrattle: Get 2 random Elementals. |
| `BG34_HeroPowerSpell_015` | Power of Guff | BATTLEGROUND_SPELL | 3 |  | 8258 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Natural Balance' your second Hero Power. |
| `BG34_HeroPowerSpell_010` | Power of the Lich King | BATTLEGROUND_SPELL | 3 |  | 7800 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Reborn Rites' your second Hero Power. |
| `BG37_Giant_503` | Timewarped Terrorguard | MINION | 5 |  | 5051 | recruit-only text；卡面：After you cast a Tavern spell, add 2 Fodders to your next Refresh. |
| `BG37_HeroPowerSpell_005` | Power of Zerek | BATTLEGROUND_SPELL | 3 |  | 4779 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Cloning Gallery' your second Hero Power. |
| `BG37_Giant_535` | Timewarped Sweet Tooth | MINION | 5 |  | 4284 | recruit-only text；卡面：Battlecry and Deathrattle: Get a Corrupted Coin. |
| `BG34_Giant_035` | Timewarped Glowscale | MINION | 5 |  | 3330 | recruit-only text；卡面：Taunt Spellcraft: Give a minion Divine Shield. |
| `BG37_Giant_520` | Timewarped Necromancer | MINION | 3 |  | 3247 | recruit-only text；卡面：[x]Reborn Activate (0): Discard a card to give your left-most Aberration Reborn. |
| `BG33_112` | Haunted Carapace | BATTLEGROUND_SPELL | 3 |  | 3235 | Tavern spell cast in the Recruit phase；卡面：Your minions have +3/+1 until next turn. |
| `BG34_Giant_596` | Timewarped Archimonde | MINION | 5 |  | 2846 | recruit-only text；卡面：[x]After your hero takes damage, rewind it and reduce the Cost of your next Tavern spell by (1). |
| `BG34_Giant_324` | Timewarped Summoner | MINION | 5 |  | 2822 | recruit-only text；卡面：Spellcraft: Choose a minion. Transform all minions in the Tavern into ones of its type, keeping Tiers. |
| `BG37_Giant_801` | Timewarped Slinger | MINION | 5 |  | 2743 | recruit-only text；卡面：Battlecry: Make another Murloc Golden. |
| `BG37_Giant_304` | Timewarped Assistant | MINION | 3 |  | 2738 | recruit-only text；卡面：Battlecry and Rally: Add a Fodder to your next 3 Refreshes. |
| `BG26_149` | Polarizing Beatboxer | MINION | 7 |  | 2703 | recruit-only card text；卡面：Whenever you Magnetize to a different minion, it also Magnetizes to this. |
| `BG_GIL_681` | Nightmare Amalgam | MINION | 2 |  | 2408 | recruit-only text；卡面：This has all minion types. |
| `BG33_113` | Campfire Shadow | MINION | 4 |  | 2328 | recruit-only text；卡面：Rally: Get a plain copy of a random enemy minion. |
| `BG34_Giant_583` | Timewarped Devourer | MINION | 3 |  | 2180 | recruit-only text；卡面：Activate (0): Consume another friendly minion to gain its stats and 3 Gold. |
| `BG34_Treasure_912` | Timewarped B.A.N.A.N.A.S. | BATTLEGROUND_SPELL | 5 |  | 2172 | Tavern spell cast in the Recruit phase；卡面：[x]Fill your hand with Tavern Dish Bananas. Your Tavern spells give an extra +3/+3 this game. |
| `BG22_404` | Friend of a Friend | MINION | 5 |  | 2144 | recruit-only text；卡面：When you sell this, Discover a Buddy. |
| `BG37_Giant_811` | Timewarped Endurer | MINION | 5 |  | 1989 | recruit-only text；卡面：[x]After you play a Blood Gem on a minion, give it Resilient until next turn. (3 times per turn.) |
| `BG31_171t` | Satellite | MINION | 1 |  | 1952 | recruit-only text；卡面：Magnetic |
| `BG34_Giant_209` | Timewarped Sensei | MINION | 3 |  | 1906 | recruit-only text；卡面：At the end of your turn, cast Repair Job on adjacent Mechs. |
| `BG34_PreMadeChamp_011` | Timewarped Overfiend | MINION | 5 |  | 1732 | recruit-only text；卡面：[x]After you buy a card, give your Demons +5/+5. |
| `BG33_111` | Carapace Raiser | MINION | 5 |  | 1680 | recruit-only text；卡面：[x]Deathrattle: Get a Haunted Carapace. |
| `BG24_HERO_100_Buddy` | Shady Aristocrat | MINION | 4 |  | 1678 | recruit-only text；卡面：[x]When you sell this, Discover a Quest. Complete it to get an 8-Gold Coin Pouch. |
| `BG34_PreMadeChamp_013` | Timewarped Imp-filtrator | MINION | 5 |  | 1570 | recruit-only text；卡面：[x]After you spend 7 Gold, give minions in the Tavern +4/+4 this game. (7 Gold left!) |
| `BG34_Giant_032` | Timewarped Nomi | MINION | 5 |  | 1553 | recruit-only text；卡面：After you play an Elemental, give minions in the Tavern +6/+6 this game. |
| `BG34_PreMadeChamp_076` | Timewarped Bloodbinder | MINION | 5 |  | 1364 | recruit-only text；卡面：Activate (0): Get 5 Blood Gems. They also count as Tavern spells. |
| `BG34_Giant_007` | Timewarped Annoy-o-Tron | MINION | 3 |  | 1302 | taunt divine shield reborn；卡面：Taunt Divine Shield Reborn |
| `BG34_Giant_676` | Timewarped Trumpeter | MINION | 5 |  | 1271 | recruit-only text；卡面：[x]After you sell 5 Elementals, get a random Elemental. (5 left!) |
| `BG22_HERO_201_Buddy` | Submersible Chef | MINION | 5 |  | 1112 | recruit-only text；卡面：Battlecry: Get a random minion each from Tiers 1, 3, and 5. |
| `BG26_ICC_065` | Bone Baron | MINION | 6 |  | 1043 | recruit-only text；卡面：Deathrattle: Add two 1/1 Skeletons to your hand. |
| `TB_BaconShop_HERO_02_Buddy` | Apostle of Galakrond | MINION | 2 |  | 1030 | recruit-only text；卡面：[x]Battlecry: Replace cards in the Tavern with ones from a Tier higher. |
| `BG32_HERO_002_Buddy` | Zippers | MINION | 4 |  | 936 | recruit-only text；卡面：Deathrattle: Get a helpful card. |
| `BG34_PreMadeChamp_083` | Timewarped Anub'arak | MINION | 5 |  | 916 | recruit-only text；卡面：After you play an Undead, your Undead have an extra +5 Attack this game. |
| `BG30_802` | Knockoff Wisdomball | BATTLEGROUND_SPELL | 6 |  | 842 | Tavern spell cast in the Recruit phase；卡面：Your next 2 Refreshes are helpful! (2 left!) |
| `BG37_170` | Timewarped Muscle-o-Tron | MINION | 3 |  | 842 | recruit-only text；卡面：[x]Mission: Magnetize 3 Mechs to this to double this minion's stats. (3 left!) |
| `TB_BaconShop_HERO_28_Buddy` | Clockwork Assistant | MINION | 5 |  | 808 | recruit-only text；卡面：Battlecry: Discover a minion from a Tier higher than yours. |
| `TB_BaconShop_HERO_94_Buddy` | Ticket Collector | MINION | 4 |  | 799 | recruit-only text；卡面：When you sell this, Discover a Darkmoon Prize from the next Tier. |
| `BG23_HERO_305_Buddy` | Waxadred, the Drippy | MINION | 4 |  | 793 | recruit-only text；卡面：[x]Battlecry: Refresh the Tavern with the highest- Tier minion from each opponent's warband. |
| `BG34_PreMadeChamp_049` | Timewarped Squallfin | MINION | 5 |  | 783 | recruit-only text；卡面：[x]After you play a Murloc, give minions in your hand and board +3/+2. |
| `BG34_Giant_006` | Timewarped Molten Rock | MINION | 5 |  | 768 | recruit-only text；卡面：After you play an Elemental, gain +1/+1 and improve this. |
| `BG30_HERO_304_Buddy` | Fantastic Bellhop | MINION | 5 |  | 753 | recruit-only text；卡面：[x]At the end of your turn, get a helpful card. |
| `BG21_HERO_010_Buddy` | Warden Thelwater | MINION | 3 |  | 687 | recruit-only text；卡面：At the start of your turn, get your next opponent's Buddy. |
| `BG34_Giant_120` | Timewarped Interpreter | MINION | 5 |  | 644 | recruit-only text；卡面：[x]Whenever you play or Magnetize a Mech, give your Mechs +6/+6. |
| `TB_BaconShop_HERO_59_Buddy` | Sklibb, Demon Hunter | MINION | 3 |  | 601 | recruit-only text；卡面：The Tavern offers an extra minion of a higher Tier whenever it is Refreshed. |
| `TB_BaconShop_HERO_23_Buddy` | Muckslinger | MINION | 4 |  | 576 | recruit-only text；卡面：Battlecry: Get a random Battlecry minion. |
| `TB_BaconShop_HERO_93_Buddy` | Baby N'Zoth | MINION | 4 |  | 575 | recruit-only text；卡面：[x]Battlecry: Make a friendly Deathrattle minion Golden. |
| `BG34_Giant_677` | Timewarped Wargear | MINION | 5 |  | 494 | recruit-only text；卡面：Magnetic After you Magnetize this, double the target's stats. |
| `BG34_PreMadeChamp_032` | Timewarped Substrate | MINION | 5 |  | 494 | recruit-only text；卡面：[x]Divine Shield At the end of your turn, get a Temperature Shift. |
| `BG32_HERO_001_Buddy` | Malorne | MINION | 3 |  | 436 | recruit-only text；卡面：[x]Has +1/+1 for every 3 Gold you've spent this game. |
| `BG26_ICC_027` | Bone Drake | MINION | 6 |  | 423 | recruit-only text；卡面：Deathrattle: Add a random Dragon to your hand. |
| `BG26_813t` | The Goldenizer | BATTLEGROUND_SPELL | - |  | 397 | Tavern spell cast in the Recruit phase；卡面：Make a friendly minion Golden. |
| `TB_BaconShop_HERO_50_Buddy` | Hunter of Old | MINION | 4 |  | 384 | recruit-only text；卡面：At the start of your turn, get your last opponent's Buddy. |
| `TB_BaconShop_HERO_91_Buddy` | Phyresz | MINION | 4 |  | 363 | recruit-only text；卡面：[x]When you sell this, Discover a plain copy of a different minion that you have exactly one of. |
| `BG34_Treasure_301` | Timewarped Beanstalk | BATTLEGROUND_SPELL | 3 |  | 348 | Tavern spell cast in the Recruit phase；卡面：Discover a 1-Cost card from the Major Timewarp. Lock it in your hand for 1 turn. |
| `TB_BaconShop_HERO_75_Buddy` | Lantern Tender | MINION | 4 |  | 327 | recruit-only text；卡面：[x]At the end of your turn, get 2 random Tavern spells that give stats. |
| `TB_BaconShop_HERO_37_Buddy` | Kil'rek | MINION | 3 |  | 322 | recruit-only text；卡面：Taunt Deathrattle: Get a random Demon. |
| `BG35_911` | Arcane Absorption | BATTLEGROUND_SPELL | 4 |  | 310 | Tavern spell cast in the Recruit phase；卡面：Give a friendly Elemental half the stats of the highest-Health minion in the Tavern. |
| `BG31_890` | Boundless Potential | BATTLEGROUND_SPELL | 4 |  | 305 | Tavern spell cast in the Recruit phase；卡面：[x]Choose One - Discover a minion of your Tier; or a Tavern spell of your Tier. |
| `BG34_Treasure_606` | Timewarped Big Winner! | BATTLEGROUND_SPELL | 3 |  | 301 | Tavern spell cast in the Recruit phase；卡面：Discover a Tier 3 Darkmoon Prize. Repeat at the start of every three turns. |
| `TB_BaconShop_HERO_18_Buddy` | Tuskarr Raider | MINION | 5 |  | 296 | recruit-only text；卡面：Battlecry, Deathrattle, and Rally: Get a random Bounty. |
| `BG31_HERO_801ptb4` | Smart Servos | BATTLEGROUND_SPELL | 4 |  | 287 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +15 Health. |
| `BG31_176` | Dr. Boom's Monster | MINION | 6 |  | 278 | recruit-only text；卡面：[x]Magnetic Has +2/+2 for each time you've Magnetized this    game (wherever this is). |
| `TB_BaconShop_HERO_35_Buddy` | Acolyte of Yogg-Saron | MINION | 5 |  | 274 | recruit-only text；卡面：At the start of your turn, spin the Wheel of Yogg-Saron. |
| `BG31_HERO_801pta4` | Hyperflight Rotors | BATTLEGROUND_SPELL | 4 |  | 263 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +15 Attack. |
| `BG34_689` | Blood Gem Barrage | BATTLEGROUND_SPELL | 4 |  | 256 | Tavern spell cast in the Recruit phase；卡面：After the Tavern is  Refreshed this game, give its minions +2/+2 worth of Blood Gems. |
| `BG28_HERO_801_Buddy` | The Nine Frogs | MINION | 6 |  | 255 | recruit-only text；卡面：[x]After you buy a minion, get a random Tavern spell from the same Tier. (9 left!) |
| `BG31_HERO_801ptb6` | Smart Servos | BATTLEGROUND_SPELL | 6 |  | 249 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +28 Health. |
| `BG31_HERO_801ptf` | Advanced Construction | BATTLEGROUND_SPELL | 4 |  | 228 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Battlecruiser "1 Battlecruiser Upgrade you buy each turn is free." |
| `BG31_HERO_801pta6` | Hyperflight Rotors | BATTLEGROUND_SPELL | 6 |  | 215 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +28 Attack. |
| `BG34_170t3` | Green Volumizer | MINION | 2 |  | 215 | recruit-only text；卡面：[x]Magnetic. The first time this is played or Magnetized, your Volumizers have +1/+1 this      game (wherever they are). |
| `BG31_HERO_801pta5` | Hyperflight Rotors | BATTLEGROUND_SPELL | 5 |  | 213 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +20 Attack. |
| `BG34_Treasure_625` | Timewarped Secrecy | BATTLEGROUND_SPELL | 5 |  | 213 | Tavern spell cast in the Recruit phase；卡面：[x]Discover a Golden Tier 7 minion. |
| `BG34_170t2` | Blue Volumizer | MINION | 2 |  | 209 | recruit-only text；卡面：[x]Magnetic. The first time this is played or Magnetized, your Volumizers have +3 Health this      game (wherever they are). |
| `TB_BaconShop_HERO_56_Buddy` | Vaelastrasz | MINION | 4 |  | 203 | recruit-only text；卡面：Rally: Get a random Dragon. |
| `BG31_HERO_801ptb5` | Smart Servos | BATTLEGROUND_SPELL | 5 |  | 202 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +20 Health. |
| `BG34_170t` | Red Volumizer | MINION | 2 |  | 200 | recruit-only text；卡面：[x]Magnetic. The first time this is played or Magnetized, your Volumizers have +3 Attack this      game (wherever they are). |
| `BG34_272` | Menagerie Tableware | BATTLEGROUND_SPELL | 7 |  | 181 | Tavern spell cast in the Recruit phase；卡面：Give your minions +3/+3. Repeat for each different friendly minion type. |
| `BG31_HERO_801pth` | Fortified Bunker | BATTLEGROUND_SPELL | 5 |  | 180 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Battlecruiser "At the end of your turn, get a random Magnetic Mech." |
| `TB_BaconShop_HERO_16_Buddy` | Snack Vendor | MINION | 6 |  | 180 | recruit-only text；卡面：[x]At the end of your turn, give this minion's stats to a Tier 3 minion. |
| `TB_BaconShop_HERO_34_Buddy` | Weebomination | MINION | 4 |  | 167 | recruit-only card text；卡面：[x]At the end of your turn, give the minion to the left +1 Health. (Improved by each Health your hero is missing!) |
| `BG31_HERO_801ptb2` | Smart Servos | BATTLEGROUND_SPELL | 2 |  | 164 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +8 Health. |
| `BG36_332` | Snare Trapper | MINION | 4 |  | 163 | recruit-only text；卡面：Choose One - Get a random Quilboar; or Increase your maximum Gold by 1. |
| `BG31_HERO_801ptb3` | Smart Servos | BATTLEGROUND_SPELL | 3 |  | 162 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +11 Health. |
| `BG31_HERO_801pta2` | Hyperflight Rotors | BATTLEGROUND_SPELL | 2 |  | 158 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +8 Attack. |
| `BG31_HERO_801pta3` | Hyperflight Rotors | BATTLEGROUND_SPELL | 3 |  | 158 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +11 Attack. |
| `BG36_301t` | Sludge Corrosion | BATTLEGROUND_SPELL | 4 |  | 157 | Tavern spell cast in the Recruit phase；卡面：Give your minions +1/+1. If you discard this, cast it twice. |
| `BG31_320` | Crater Miner | MINION | 2 |  | 154 | recruit-only text；卡面：Choose One - Get 2 Blood Gems; or Get a Gem Day. |
| `BG36_330` | Sly Infiltrator | MINION | 3 |  | 153 | recruit-only text；卡面：Choose One - Gain 2 free Refreshes; or Get 3 Blood Gems. |
| `BG28_604` | Butchering | BATTLEGROUND_SPELL | 5 |  | 150 | Tavern spell cast in the Recruit phase；卡面：Destroy a friendly Undead. Your Undead have +8 Attack this game (wherever they are). |
| `BG31_880` | Alliance Flag | BATTLEGROUND_SPELL | 1 |  | 144 | Tavern spell cast in the Recruit phase；卡面：Choose One - Give a minion +3/+1; or +1/+3. |
| `BG36_201` | Lurking Lionfish | MINION | 2 |  | 143 | recruit-only text (Activate)；卡面：Activate (2): Choose a card in the Tavern. Replace it with a Fishbait for your left-most Beast to attack. |
| `BG36_345` | Suspicious Prisonguard | MINION | 1 |  | 135 | recruit-only text (Activate)；卡面：Activate (1): Give another minion +3/+3. |
| `BG26_135` | Southsea Busker | MINION | 1 |  | 130 | recruit-only text；卡面：Battlecry: Gain 1 Gold next turn. |
| `BG36_343` | Silent Deliverer | MINION | 6 |  | 130 | recruit-only text；卡面：[x]Battlecry: Get a random Golden minion from Tier 4. It doesn’t give a Triple Reward. |
| `TB_BaconShop_HERO_27_Buddy` | Thawed Champion | MINION | 6 |  | 130 | recruit-only text；卡面：[x]At the end of your turn, make a random Frozen minion in the Tavern Golden. |
| `BG36_356` | Tyrael | MINION | 6 |  | 127 | recruit-only text (Activate)；卡面：Activate (1): Set another minion's stats to 50/50. |
| `BG32_111` | Nightmare Par-tea Guest | MINION | 5 |  | 125 | recruit-only text；卡面：Battlecry and Deathrattle: Get a Misplaced Tea Set. |
| `TB_BaconShop_HERO_71_Buddy` | Jandice's Apprentice | MINION | 5 |  | 121 | recruit-only text；卡面：[x]After you play a minion you've already played this turn, give your minions    stats equal to your Tier. |
| `TB_BaconShop_HERO_40_Buddy` | Maxwell, Mighty Steed | MINION | 4 |  | 119 | recruit-only text；卡面：When you sell this, get the Buddy of your Hero Power. |
| `BG36_341` | Veteran Brigand | MINION | 6 |  | 117 | recruit-only text；卡面：[x]Choose One - This plays 3 Blood Gems on all your minions; or cast Blood Gem Barrage 3 times. |
| `TB_BaconShop_HERO_78_Buddy` | Snow Elemental | MINION | 3 |  | 116 | recruit-only text；卡面：[x]The Tavern offers an extra Frozen Elemental  whenever it is Refreshed. |
| `BG35_910` | Conflagration | BATTLEGROUND_SPELL | 4 |  | 115 | Tavern spell cast in the Recruit phase；卡面：Give a minion +4/+4. (Improved by each Elemental you played this turn!) |
| `TB_BaconShop_HERO_68_Buddy` | Sharkbait | MINION | 5 |  | 115 | recruit-only text；卡面：When you sell this, refresh your Hero Power. |
| `TB_BaconShop_HERO_67_Buddy` | Raging Contender | MINION | 6 |  | 108 | recruit-only text；卡面：[x]After you use 'Trash for  Treasure', gain Gold equal to the removed minion's Tier. |
| `TB_BaconShop_HERO_72_Buddy` | Barov's Apprentice | MINION | 4 |  | 101 | recruit-only text；卡面：After you play a Coin, gain 1 Gold. |
| `BG36_206` | Snarky Shark | MINION | 5 |  | 97 | recruit-only card text；卡面：When you sell this, Refresh the Tavern with a Fishbait. Your left-most Beast attacks it. |
| `BG23_HERO_306_Buddy` | Nathanos Blightcaller | MINION | 4 |  | 94 | recruit-only text；卡面：Battlecry: Sell a friendly minion. Split its stats evenly amongst its neighbors. |
| `BG31_826` | Doubloon Grifter | MINION | 4 |  | 85 | recruit-only text；卡面：Whenever you get 4 Pirates, increase your maximum Gold by 1. (4 left!) |
| `BG36_371` | Energizing Chamber | BATTLEGROUND_SPELL | 5 |  | 85 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Deity +7/+7. If you discard this, cast it twice. |
| `BG36_369` | Greedy Conniver | MINION | 3 |  | 84 | recruit-only text；卡面：If this is Golden when you sell it, Discover a Tier 7 minion. |
| `BG31_HERO_801ptb` | Smart Servos | BATTLEGROUND_SPELL | 1 |  | 82 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +6 Health. |
| `BGS_116` | Refreshing Anomaly | MINION | 4 |  | 77 | recruit-only text；卡面：[x]Battlecry: Gain 2 free Refreshes. |
| `BG31_HERO_801pth2` | Fortified Bunker | BATTLEGROUND_SPELL | 6 |  | 73 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Battlecruiser "At the end of your turn, get a random Magnetic Mech." |
| `BG23_357` | Mind Muck | MINION | 2 |  | 71 | recruit-only text；卡面：[x]Battlecry: Choose a friendly Demon. It consumes a minion in the Tavern to gain its stats. |
| `BG31_HERO_801ptf2` | Advanced Construction | BATTLEGROUND_SPELL | 5 |  | 71 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Battlecruiser "1 Battlecruiser Upgrade you buy each turn is free." |
| `BG36_701` | Kelp Keeper | MINION | 4 |  | 71 | recruit-only text (Activate)；卡面：Activate (1): Trigger a friendly minion's Battlecry. |
| `BG31_892` | Fandral's Fortune | BATTLEGROUND_SPELL | 6 |  | 70 | Tavern spell cast in the Recruit phase；卡面：Discover a Choose One card. It has both effects combined. |
| `BG22_HERO_200_Buddy` | Sub Scrubber | MINION | 3 |  | 69 | recruit-only text；卡面：After you play a Mech, gain +3/+3. |
| `BG30_121` | Hot-Air Surveyor | MINION | 5 |  | 69 | recruit-only text；卡面：Blood Gems played from your hand cast an extra time. |
| `BG31_HERO_801pta` | Hyperflight Rotors | BATTLEGROUND_SPELL | 1 |  | 69 | Tavern spell cast in the Recruit phase；卡面：Give your Battlecruiser +6 Attack. |
| `BG31_360` | Arcane Behemoth | MINION | 7 |  | 67 | recruit-only text；卡面：[x]Taunt After you sell an Elemental, gain its stats. |
| `BG36_342` | Clever Castaway | MINION | 2 |  | 67 | recruit-only text (Activate)；卡面：Activate (2): Discover a Tavern spell. |
| `BG33_891` | Magicfin Mycologist | MINION | 6 |  | 65 | recruit-only text；卡面：[x]Once per turn, after you buy a Tavern spell, get a 1/1 Murloc and teach it that spell. (1 left!) |
| `BG36_331` | Bramble Tunneler | MINION | 4 |  | 64 | recruit-only text；卡面：Rally: Get a random Choose One card. |
| `BG36_370` | Victorious Geomant | MINION | 6 |  | 64 | recruit-only text (Activate)；卡面：Activate (2): Get 6 Blood Gems. Cast any that don't fit on your left-most minion. |
| `BG31_327` | Thorned Trailblazer | MINION | 3 |  | 63 | recruit-only text；卡面：One Choose One card each turn has both effects combined. (1 left!) |
| `BG20_HERO_301_Buddy` | Nightmare Ectoplasm | MINION | 1 |  | 62 | recruit-only card text；卡面：When you 'Devour' this, spit its stats onto 1 extra minion. |
| `BG31_HERO_811_Buddy` | Broken Horn | MINION | 6 |  | 62 | recruit-only text；卡面：[x]When you sell this, Discover a Zerg minion and set its stats to 6/6.  It doesn't morph. |
| `BG34_170` | Auto Accelerator | MINION | 3 |  | 58 | recruit-only text；卡面：Battlecry: Get a random Magnetic Volumizer. |
| `BG28_633` | Felboar | MINION | 5 |  | 57 | recruit-only text；卡面：[x]After you cast 4 spells, consume a minion in the Tavern to gain its stats. (4 left!) |
| `BG32_231` | Elite Navigator | MINION | 5 |  | 56 | recruit-only text；卡面：Battlecry: Make a friendly Pirate from Tier 4 or below Golden. |
| `BG35_882` | Firelands Fugitive | MINION | 5 |  | 55 | recruit-only text；卡面：Battlecry: Get a Conflagration. |
| `BG22_HERO_000_Buddy` | Crabby | MINION | 3 |  | 54 | recruit-only text；卡面：After you remove a minion with 'Lock and Load,' get a plain copy of it. |
| `BG36_367` | Auto Reveille | MINION | 6 |  | 54 | recruit-only text；卡面：[x]After you buy 3 cards, Magnetize a random Volumizer to this and get a copy of it. (3 left!) |
| `BG34_682` | Razorfen Flapper | MINION | 4 |  | 51 | recruit-only text；卡面：Battlecry and Deathrattle: Get a Blood Gem Barrage. |
| `TB_BaconShop_HERO_21_Buddy` | Street Magician | MINION | 2 |  | 51 | recruit-only text；卡面：'Prestidigitation' chooses from Better Secrets. |
| `BG36_115` | Nightmare Corroder | MINION | 4 |  | 50 | recruit-only text；卡面：At the end of your turn, get a Sludge Corrosion. |
| `BG37_Giant_893` | Timewarped Murozond | MINION | 5 |  | 49 | recruit-only text；卡面：[x]Activate (0): Discover a 2-Cost card from the Major Timewarp. |
| `BG33_830` | Azsharan Cutlassier | MINION | 3 |  | 48 | recruit-only text；卡面：[x]Battlecry: Your Tavern spells give an extra +1 Attack this game. |
| `TB_BaconShop_HERO_42_Buddy` | Jr. Navigator | MINION | 3 |  | 48 | recruit-only text；卡面：Battlecry: Reduce the Cost of 'Lead Explorer' by (2). |
| `BG36_300` | N'raqi Frostcaller | MINION | 5 |  | 47 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard a card for your Tavern spells to give  an extra +1/+1 this game. |
| `BG36_362` | Sacrificial Wrathguard | MINION | 4 |  | 46 | recruit-only text；卡面：[x]Deathrattle: Give minions in the Tavern +2/+1 this game. Activate (1): Improve this. |
| `BG31_326` | Gem Rat | MINION | 3 |  | 45 | recruit-only text；卡面：At the end of your turn, get a Gem Day. |
| `BG36_112` | Fetid Corroder | MINION | 3 |  | 45 | recruit-only text；卡面：Battlecry: Get a Sludge Corrosion. |
| `BG36_243` | Sky-hatch Runaway | MINION | 4 |  | 44 | recruit-only text (Activate)；卡面：Activate (1): Trigger a friendly minion's Rally. |
| `BG31_323` | Turbo Hogrider | MINION | 6 |  | 43 | recruit-only text；卡面：[x]After you play a Choose One card, this plays 2 Blood  Gems on all your Quilboar. |
| `BG36_101` | Unwilling Slacker | MINION | 3 |  | 43 | recruit-only text；卡面：Deathrattle: Get a random 1-Cost Tavern spell. |
| `BG36_246` | Mighty Dragonbreath | BATTLEGROUND_SPELL | 4 |  | 43 | Tavern spell cast in the Recruit phase；卡面：[x]Give your minions +3/+2. Repeat for your Dragons. Repeat for your minions with Divine Shield. |
| `BG26_HERO_102_Buddy` | Solemn Serenader | MINION | 2 |  | 41 | recruit-only card text；卡面：[x]After you use your Hero Power on a minion, it gains half this minion's Attack. (Swaps to Health next turn!) |
| `BG36_181` | Air Baller | MINION | 4 |  | 41 | recruit-only text；卡面：When you sell this, give your minions +2/+2. Improve your future Ballers. |
| `BG36_240` | Hired Mount | MINION | 3 |  | 41 | recruit-only text (Activate)；卡面：Activate (2): Get a random Chromadrake. |
| `BG36_366` | Resourceful Robot | MINION | 5 |  | 40 | recruit-only text；卡面：At the end of your turn, Magnetize a random Volumizer to this. Get a copy of it. |
| `BG36_523` | Enterprising Escapee | MINION | 5 |  | 39 | recruit-only text；卡面：[x]After you spend 5 Gold, get a Lockbox. If you already have one, it opens 1 turn sooner instead. (5 Gold left!) |
| `BG36_764` | Gearfin | MINION | 4 |  | 39 | recruit-only text；卡面：At the end of your turn, get two 1-Cost Tavern spells. |
| `BG20_HERO_202_Buddy` | Lei Flamepaw | MINION | 4 |  | 38 | recruit-only text；卡面：[x]At the start of your turn, get the Buddy of your Hero Power. |
| `BG23_HERO_303_Buddy` | Watfin | MINION | 2 |  | 38 | recruit-only text；卡面：After you guess correctly with 'Detective for Hire', get a plain copy of the minion. |
| `BG31_HERO_801ptf3` | Advanced Construction | BATTLEGROUND_SPELL | 6 |  | 38 | Tavern spell cast in the Recruit phase；卡面：[x]Give your Battlecruiser "1 Battlecruiser Upgrade you buy each turn is free." |
| `BG22_HERO_004_Buddy` | Varden's Aquarrior | MINION | 1 |  | 37 | recruit-only text；卡面：[x]'Twice as Nice' also gives both minions stats equal to your Tier. |
| `BG36_372` | Holy Vanguard | MINION | 4 |  | 37 | stats depend on hero health, which is fixed in combat (logged as tags)；卡面：Divine Shield Has +30/+30 if you have 15 or less Health. |
| `BG26_152` | Utility Drone | MINION | 6 |  | 36 | recruit-only text；卡面：[x]At the end of your turn, give your minions +4/+5 for each Magnetization they have. |
| `BG36_506` | Drone Duplicator | MINION | 4 |  | 36 | recruit-only text；卡面：[x]Divine Shield. Activate (1): The next Magnetization to this minion this turn    happens an extra time. |
| `BG36_524` | Maritime Extortionist | MINION | 4 |  | 35 | recruit-only text；卡面：[x]Has +7/+7 for each Golden minion you've played this game (wherever this is). |
| `BG36_703` | Twilight Tidehunter | MINION | 4 |  | 35 | recruit-only text；卡面：Whenever you cast a spell on this, give the left-most minion in your hand +9/+9. |
| `BG34_684` | Trench Fighter | MINION | 3 |  | 34 | recruit-only text；卡面：At the end of your turn, get a Gem Confiscation. |
| `BG36_851` | Spark Snapper | MINION | 5 |  | 34 | recruit-only text；卡面：[x]Whenever you play a Mech, Magnetize a 2/2 Satellite to it and improve this. |
| `BG36_320` | Mysterious K'Thir | MINION | 5 |  | 33 | recruit-only text；卡面：[x]At the end of your turn, discard your 3 left-most Tavern spells. Gain +7/+7 for each discarded. |
| `BG36_700` | Sewer Escapee | MINION | 5 |  | 33 | recruit-only text (Activate)；卡面：[x]Activate (1): Give another Murloc +7/+7 and a   random Bonus Keyword. |
| `BG36_853` | Glambot | MINION | 4 |  | 32 | recruit-only text；卡面：[x]Whenever you cast a spell on a Mech, Magnetize a 5/5 Satellite to it. |
| `TB_BaconShop_HERO_15_Buddy` | Karl the Lost | MINION | 2 |  | 31 | recruit-only card text；卡面：After you use your Hero Power, give your Divine Shield minions +2 Attack. |
| `BG36_503` | Soulkeeping Jailer | MINION | 4 |  | 30 | recruit-only text (Activate)；卡面：Activate (2): Your Demons each consume a random minion in the Tavern to gain its stats. |
| `BG36_511` | Dead Bellringer | MINION | 4 |  | 30 | recruit-only text (Activate)；卡面：Activate (1): Give a different friendly Undead Reborn. Then destroy it to gain +4/+4. |
| `BG36_346` | Fruit Vendor | MINION | 3 |  | 29 | recruit-only text (Activate)；卡面：Activate (1): Get 2 Tavern Dish Bananas. |
| `BG36_733` | Eredar Escapist | MINION | 6 |  | 29 | recruit-only text；卡面：[x]After your hero takes 5 damage, get a copy of Corrupted Cupcakes. (5 left!) |
| `BG31_HERO_006_Buddy` | The Celestial Archive | MINION | 1 |  | 28 | recruit-only text；卡面：Whenever you buy a Tavern spell that costs (0), get a copy of it. |
| `TB_BaconShop_HERO_62_Buddy` | Shadow Warden | MINION | 2 |  | 28 | recruit-only text；卡面：Battlecry: Your next Hero Power makes the target Golden. |
| `BG21_HERO_000_Buddy` | Captain Fairmount | MINION | 2 |  | 27 | recruit-only text；卡面：At the end of your turn, randomly improve 'Conviction'. |
| `BG21_HERO_020_Buddy` | Sous Chef | MINION | 1 |  | 27 | recruit-only text；卡面：You can use your Hero Power an extra time each turn. |
| `BG36_114` | Parasitic Fleshling | MINION | 4 |  | 27 | recruit-only text；卡面：[x]At the end of your turn, give your left-most minion +2/+2. (Improved by each card you've discarded this game!) |
| `TB_BaconShop_HERO_12_Buddy` | Pigeon Lord | MINION | 1 |  | 26 | recruit-only text；卡面：[x]Your Refreshes are free while the Tavern doesn't have the minion type of your Hero Power. |
| `BG35_123` | Cataclysmic Harbinger | MINION | 5 |  | 25 | recruit-only text；卡面：[x]At the end of your turn, get a copy of the last Tavern spell you cast. |
| `TB_BaconShop_HERO_58_Buddy` | Nexus Lord | MINION | 3 |  | 25 | recruit-only text；卡面：'Arcane Alteration' replaces with a card from one Tier higher. |
| `BG21_004` | Insatiable Ur'zul | MINION | 5 |  | 22 | recruit-only card text；卡面：[x]Taunt. After you play a Demon, consume a random minion in the Tavern to gain its stats. |
| `BG31_812` | Ichoron the Protector | MINION | 4 |  | 21 | recruit-only text；卡面：Divine Shield Whenever you play an Elemental, give it Divine Shield until next turn. |
| `BG31_HERO_801_Buddy` | Tychus Findlay | MINION | 3 |  | 19 | recruit-only text；卡面：[x]After you cast two Tavern spells, get a random Battlecruiser Upgrade. (2 left!) |
| `BG36_180` | Living Prison | MINION | 4 |  | 19 | recruit-only text (Activate)；卡面：Activate (1): Gain the stats of the next minion you buy this turn. |
| `BG20_HERO_283_Buddy` | Flight Trainer | MINION | 1 |  | 18 | recruit-only text；卡面：Your flightpaths trigger twice. |
| `BG31_HERO_811t9` | Infestor | MINION | 3 |  | 17 | recruit-only text；卡面：Whenever you play a card, give your minions +1/+1. (Morphs each turn!) |
| `BG36_621` | Deft Deserter | MINION | 5 |  | 16 | recruit-only text (Activate)；卡面：Activate (1): Give all minions in the Tavern +8/+8 and Taunt, Divine Shield, or Windfury. |
| `BG34_Treasure_902` | Timewarped Master Thief | BATTLEGROUND_SPELL | 5 |  | 15 | Tavern spell cast in the Recruit phase；卡面：[x]Discover a minion from your warband last game! It keeps its stats and Bonus Keywords. |
| `BG36_360t3` | Dark Paradox | MINION | 2 |  | 13 | recruit-only text；卡面：Whenever you play a card, gain +2 Health. |
| `TB_BaconShop_HERO_60_Buddy` | Crimson Hand Centurion | MINION | 2 |  | 12 | recruit-only card text；卡面：[x]Divine Shield. After 'Verdant Spheres' triggers, gain the stats of the last minion you bought. |
| `BG36_360t6` | Dark Paradox | MINION | 3 |  | 10 | recruit-only text；卡面：[x]Has +4/+4 for each Battlecry you've triggered this game (wherever this is). |
| `TB_BaconShop_HERO_25_Buddy` | Unearthed Underling | MINION | 1 |  | 9 | recruit-only text；卡面：Whenever your hero takes damage, rewind it and gain stats equal to that amount. |
| `BG36_360t5` | Dark Paradox | MINION | 4 |  | 8 | recruit-only text；卡面：Rally: Get a random minion of your most common type. |
| `BG31_HERO_811t3` | Roach | MINION | 1 |  | 6 | recruit-only text；卡面：[x]Taunt At the end of your turn, gain Health equal to your Tier. (Morphs each turn!) |
| `BG28_507` | Sacred Gift | BATTLEGROUND_SPELL | 7 |  | 5 | Tavern spell cast in the Recruit phase；卡面：Give a minion Divine Shield. |
| `BG34_Giant_582` | Timewarped Sporebat | MINION | 3 |  | 5 | recruit-only text；卡面：Taunt Deathrattle: Get a random Tavern spell that costs (2) or more. |
| `BG34_HeroPowerSpell_017` | Power of Sylvanas | BATTLEGROUND_SPELL | 3 |  | 5 | Tavern spell cast in the Recruit phase；卡面：[x]Casts When Bought Make 'Reclaimed Souls' your second Hero Power. |
| `BG_UNG_999t2t1` | Plant | MINION | 1 |  | 4 | no rules text |
| `BG22_HERO_001p_t1et` | Stone Elemental | MINION | 1 |  | 3 | no rules text |
| `BG37_Giant_233` | Timewarped Looter | MINION | 5 |  | 3 | recruit-only text；卡面：[x]Whenever the Tavern would offer a minion from Tier 2 or below, it offers a Bounty instead. |
| `BG31_896` | Hallowed Ritual | BATTLEGROUND_SPELL | 7 |  | 2 | Tavern spell cast in the Recruit phase；卡面：Discover a Tier 7 minion. |
| `BG_RLK_833t` | Foul Fowl | MINION | 1 |  | 2 | no rules text |
| `BG31_HERO_811t` | Larva | MINION | 1 |  | 1 | recruit-only text；卡面：[x]At the start of each turn, choose a Zerg minion to morph into. It keeps stats and enchantments. |
| `BG34_Giant_686` | Timewarped Swirler | MINION | 5 |  | 1 | recruit-only text；卡面：Your Elementals give an extra +3/+3 this game. |
| `BG36_200t` | Foraging Bat | MINION | 1 |  | 1 | no rules text |
| `BGDUO31_202` | Loyal Mobster | MINION | 6 |  | 1 | recruit-only text；卡面：[x]At the end of your turn, this plays a Blood Gem on all your teammate's minions. |
| `BGDUO31_211` | Transport Reactor | MINION | 6 |  | 1 | recruit-only text；卡面：[x]Magnetic Has +3/+3 for each time your team has Passed this    game (wherever this is). |
| `BG20_100_G` | Razorfen Geomancer | MINION | 1 |  | 0 | recruit-only text；卡面：Battlecry: Get 4 Blood Gems. |
| `BG20_HERO_101_Buddy_G` | Baby Elekk | MINION | 3 |  | 0 | recruit-only text；卡面：Whenever you play a minion with less Attack than this, give it +2/+2 and improve this. |
| `BG20_HERO_102_Buddy_G` | Dranosh Saurfang | MINION | 4 |  | 0 | recruit-only text；卡面：After you buy a minion, gain its stats. |
| `BG20_HERO_103_Buddy_G` | Death's Head Sage | MINION | 3 |  | 0 | recruit-only text；卡面：After you get a Blood Gem, get 2 extra copies of it. |
| `BG20_HERO_103p` | Bloodbound | HERO_POWER | - |  | 0 | recruit-only text；卡面：Get 2 Blood Gems. (Twice per turn.) |
| `BG20_HERO_202_Buddy_G` | Lei Flamepaw | MINION | 4 |  | 0 | recruit-only text；卡面：[x]At the start of your turn, get 2 copies of the Buddy of your Hero Power. |
| `BG20_HERO_242_Buddy_G` | Baby Kodo | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry: Refresh the Tavern with a minion of each Tier. |
| `BG20_HERO_280_Buddy_G` | Living Nightmare | MINION | 2 |  | 0 | recruit-only text；卡面：[x]After you buy a card, minions in the Tavern have +4/+4 this turn. |
| `BG20_HERO_283_Buddy_G` | Flight Trainer | MINION | 1 |  | 0 | recruit-only text；卡面：Your flightpaths trigger three times. |
| `BG20_HERO_301_Buddy_G` | Nightmare Ectoplasm | MINION | 1 |  | 0 | recruit-only card text；卡面：When you 'Devour' this, spit its stats onto 2 extra minions. |
| `BG21_004_G` | Insatiable Ur'zul | MINION | 5 |  | 0 | recruit-only card text；卡面：[x]Taunt. After you play a Demon, consume a random minion in the Tavern to gain double its stats. |
| `BG21_HERO_000_Buddy_G` | Captain Fairmount | MINION | 2 |  | 0 | recruit-only text；卡面：At the end of your turn, randomly improve 'Conviction' twice. |
| `BG21_HERO_010_Buddy_G` | Warden Thelwater | MINION | 3 |  | 0 | recruit-only text；卡面：At the start of your turn, get 2 of your next opponent's Buddy. |
| `BG21_HERO_020_Buddy_G` | Sous Chef | MINION | 1 |  | 0 | recruit-only text；卡面：You can use your Hero Power 2 extra times each turn. |
| `BG22_202_G` | Tad | MINION | 2 |  | 0 | recruit-only text；卡面：When you sell this, get 2 random Murlocs. |
| `BG22_403_G` | Young Murk-Eye | MINION | 6 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, trigger the Battlecries of  adjacent minions twice. |
| `BG22_404_G` | Friend of a Friend | MINION | 5 |  | 0 | recruit-only text；卡面：When you sell this, Discover 2 Buddies. |
| `BG22_HERO_000_Buddy_G` | Crabby | MINION | 3 |  | 0 | recruit-only text；卡面：After you remove a minion with 'Lock and Load,' get 2 plain copies of it. |
| `BG22_HERO_001p_t1et_G` | Stone Elemental | MINION | 1 |  | 0 | no rules text |
| `BG22_HERO_002_Buddy_G` | Frostwolf Lieutenant | MINION | 2 |  | 0 | recruit-only text；卡面：At the end of your turn, give your left-most minion +20 Attack. |
| `BG22_HERO_003_Buddy_G` | Stormpike Lieutenant | MINION | 4 |  | 0 | recruit-only text；卡面：At the end of your turn, give your right-most minion +20 Health. |
| `BG22_HERO_004_Buddy_G` | Varden's Aquarrior | MINION | 1 |  | 0 | recruit-only text；卡面：[x]'Twice as Nice' also gives both minions stats   equal to your Tier twice. |
| `BG22_HERO_200_Buddy_G` | Sub Scrubber | MINION | 3 |  | 0 | recruit-only text；卡面：After you play a Mech, gain +6/+6. |
| `BG22_HERO_201_Buddy_G` | Submersible Chef | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Get two random minions each from Tiers 1, 3, and 5. |
| `BG22_HERO_305t_G` | Onyxian Whelp | MINION | 1 |  | 0 | no rules text |
| `BG23_016_G` | Reef Explorer | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry: Discover 2 minions of a type you don't control. |
| `BG23_357_G` | Mind Muck | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Battlecry: Choose a friendly Demon. It consumes a  minion in the Tavern    to gain double its stats. |
| `BG23_HERO_303_Buddy_G` | Watfin | MINION | 2 |  | 0 | recruit-only text；卡面：After you guess correctly with 'Detective for Hire', get 2 plain copies of the minion. |
| `BG23_HERO_305_Buddy_G` | Waxadred, the Drippy | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Refresh the Tavern with the highest- Tier minion from each opponent's warband. |
| `BG23_HERO_305p` | The Perfect Crime | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Steal all cards from the Tavern. Each turn, your next Hero Power costs (1) less. |
| `BG23_HERO_306_Buddy_G` | Nathanos Blightcaller | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Sell a friendly minion. Split double its stats evenly amongst its neighbors. |
| `BG24_018_G` | Tortollan Blue Shell | MINION | 4 |  | 0 | recruit-only text；卡面：If you lost your last combat, this minion sells for 10 Gold. |
| `BG24_715_G` | Patient Scout | MINION | 2 |  | 0 | recruit-only text；卡面：[x]When you sell this, Discover two Tier 1 minions. (Improves each turn!) |
| `BG24_HERO_100_Buddy_G` | Shady Aristocrat | MINION | 4 |  | 0 | recruit-only text；卡面：[x]When you sell this, Discover a Quest. Complete it to get a 16-Gold Coin Pouch. |
| `BG24_HERO_204_Buddy_G` | Enhance-o Medico | MINION | 1 |  | 0 | recruit-only text；卡面：[x]After you buy a minion, gain +6/+6 for each Bonus Keyword it has. |
| `BG25_034_G` | Captain Sanders | MINION | 7 |  | 0 | recruit-only text；卡面：Battlecry: Make two friendly minions from Tier 6 or below Golden. |
| `BG25_HERO_100p` | Build-An-Undead | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Craft a custom Undead. (3 Creations left!) |
| `BG25_HERO_105_Buddy_G` | Talent Scout | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry: Make 2 Buddies Golden. |
| `BG26_135_G` | Southsea Busker | MINION | 1 |  | 0 | recruit-only text；卡面：Battlecry: Gain 2 Gold next turn. |
| `BG26_146_G` | Lullabot | MINION | 1 |  | 0 | recruit-only text；卡面：[x]Magnetic At the end of your turn, gain +2 Health. |
| `BG26_147_G` | Accord-o-Tron | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Magnetic At the start of your turn, gain 2 Gold. |
| `BG26_148_G` | Scrap Scraper | MINION | 5 |  | 0 | recruit-only text；卡面：Deathrattle: Get 2 random Magnetic Mechs. |
| `BG26_149_G` | Polarizing Beatboxer | MINION | 7 |  | 0 | recruit-only card text；卡面：Whenever you Magnetize to a different minion, it also Magnetizes to this twice. |
| `BG26_152_G` | Utility Drone | MINION | 6 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give your minions +8/+10 for each Magnetization they have. |
| `BG26_159_G` | Moon-Bacon Jazzer | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Battlecry: Your Blood Gems give an extra +2 Health this game. |
| `BG26_175_G` | Elemental of Surprise | MINION | 6 |  | 0 | recruit-only text；卡面：Divine Shield This minion can triple with any Elemental. |
| `BG26_524_G` | Malchezaar, Prince of Dance | MINION | 3 |  | 0 | recruit-only text；卡面：Four Refreshes each turn cost Health instead of Gold. (4 left!) |
| `BG26_810_G` | Gunpowder Courier | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Whenever you spend 5 Gold, give your Pirates +3/+1 twice. (5 Gold left!) |
| `BG26_814_G` | Lovesick Balladist | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Give a Pirate +2 Health twice. (Improved by each Gold you spent this turn!) |
| `BG26_HERO_101_Buddy_G` | Shining Sailor | MINION | 3 |  | 0 | recruit-only text；卡面：Divine Shield The Tavern offers 2 extra Pirates whenever it is Refreshed. |
| `BG26_HERO_101p` | I'm the Cap'n Now | HERO_POWER | - |  | 0 | recruit-only text；卡面：After you buy a Pirate, gain 1 Gold. |
| `BG26_HERO_102_Buddy_G` | Solemn Serenader | MINION | 2 |  | 0 | recruit-only card text；卡面：[x]After you use your Hero Power on a minion, it gains this minion's Attack. (Swaps to Health next turn!) |
| `BG26_HERO_104_Buddy_G` | Akali, Rock Rhino | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of every turn, get a plain copy of the left-most card in your hand. |
| `BG27_000_G` | Iron Groundskeeper | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Get 4 copies of Fortify. |
| `BG27_016_G` | Champion of Sargeras | MINION | 7 |  | 0 | recruit-only text；卡面：[x]Battlecry and Deathrattle: Give minions in the Tavern +24/+24 this game. |
| `BG27_084_G` | Sprightly Scarab | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Choose One - Give a Beast +2/+2 and Reborn; or +8 Attack and Windfury. |
| `BG27_HERO_801_Buddy_G` | Veranus, Stormlord's Mount | MINION | 2 |  | 0 | recruit-only text；卡面：[x]At the end of your turn,   transform the minion to the   left of this into one from two    Tiers higher (up to Tier 7!) |
| `BG28_303_G` | Disguised Graverobber | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Destroy a friendly Undead to get 2 plain copies of it. |
| `BG28_507e` | Sacred Gift | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：Divine Shield. |
| `BG28_550_G` | Rodeo Performer | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Discover 2 Tavern spells. |
| `BG28_633_G` | Felboar | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you cast 4 spells, consume a minion in the Tavern to gain double its stats. (4 left!) |
| `BG28_838e` | Hindsight | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：Stats set to 0/0. |
| `BG28_HERO_801_Buddy_G` | The Nine Frogs | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After you buy a minion, get 2 random Tavern spells from the same Tier. (9 left!) |
| `BG29_503_G` | Clunker Junker | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry: Choose a friendly Mech. Discover 2 Mechs to Magnetize to it. |
| `BG29_864_Gt` | Deserted Golem | MINION | 1 |  | 0 | no rules text |
| `BG30_121_G` | Hot-Air Surveyor | MINION | 5 |  | 0 | recruit-only text；卡面：Blood Gems played from your hand cast 2 extra times. |
| `BG30_HERO_304_Buddy_G` | Fantastic Bellhop | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, get 2 helpful cards. |
| `BG30_MagicItem_442t_G` | Blood Golem | MINION | 1 |  | 0 | no rules text |
| `BG31_148_G` | Hackerfin | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry: Give your other minions +6/+4. Repeat for each different Bonus Keyword in your warband. |
| `BG31_171_Gt` | Satellite | MINION | 1 |  | 0 | recruit-only text；卡面：Magnetic |
| `BG31_176_G` | Dr. Boom's Monster | MINION | 6 |  | 0 | recruit-only text；卡面：[x]Magnetic Has +4/+4 for each time you've Magnetized this    game (wherever this is). |
| `BG31_300_G` | Reverber Drake | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Battlecry: Cast Echoing Roar on a friendly minion twice. |
| `BG31_301_G` | Efficient Engineer | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Trigger another friendly minion's end of turn effects twice. |
| `BG31_320_G` | Crater Miner | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Choose One - Get 4 Blood Gems; or Get 2 Gem Days. |
| `BG31_323_G` | Turbo Hogrider | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After you play a Choose One card, this plays 4 Blood  Gems on all your Quilboar. |
| `BG31_326_G` | Gem Rat | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of your turn, get 2 Gem Days. |
| `BG31_327_G` | Thorned Trailblazer | MINION | 3 |  | 0 | recruit-only text；卡面：Two Choose One cards each turn have both effects combined. (2 left!) |
| `BG31_330_G` | Ominous Seer | MINION | 1 |  | 0 | recruit-only text；卡面：Battlecry: The next Tavern spell you buy costs (2) less. |
| `BG31_360_G` | Arcane Behemoth | MINION | 7 |  | 0 | recruit-only text；卡面：[x]Taunt After you sell an Elemental, gain double its stats. |
| `BG31_812_G` | Ichoron the Protector | MINION | 4 |  | 0 | recruit-only text；卡面：Divine Shield Whenever you play an Elemental, give it Divine Shield. |
| `BG31_815_G` | Dune Dweller | MINION | 1 |  | 0 | recruit-only text；卡面：[x]Battlecry: Give Elementals in the Tavern +1/+1 this game twice. |
| `BG31_826_G` | Doubloon Grifter | MINION | 4 |  | 0 | recruit-only text；卡面：Whenever you get 4 Pirates, increase your maximum Gold by 2. (4 left!) |
| `BG31_889e` | Caring | ENCHANTMENT | - |  | 0 | recruit-only text；卡面：Will gain stats equal to the opposite minion. |
| `BG31_HERO_003_Buddy_G` | Outland Sunbeam | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Discover two Tavern spells that cost (3) or more from any Tier. |
| `BG31_HERO_005_Buddy_G` | Mini-Zerek | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Battlecry: Choose a minion in the Tavern. Transform into a Golden copy of it. |
| `BG31_HERO_006_Buddy_G` | The Celestial Archive | MINION | 1 |  | 0 | recruit-only text；卡面：Whenever you buy a Tavern spell that costs (0), get two copies of it. |
| `BG31_HERO_006p` | Arcane Knowledge | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]The next Tavern spell you buy costs (1) less. (Unlocks on Turn 3.) |
| `BG31_HERO_801_Buddy_G` | Tychus Findlay | MINION | 3 |  | 0 | recruit-only text；卡面：[x]After you cast two Tavern spells, get 2 random Battlecruiser Upgrades. (2 left!) |
| `BG31_HERO_801ptae` | Hyperflight Rotors | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0 Attack. |
| `BG31_HERO_801ptbe` | Smart Servos | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0 Health. |
| `BG31_HERO_801ptfe` | Advanced Construction | ENCHANTMENT | - |  | 0 | recruit-only text；卡面：One Battlecruiser Upgrade you buy each turn is free. |
| `BG31_HERO_801pthe` | Fortified Bunker | ENCHANTMENT | - |  | 0 | recruit-only text；卡面：At the end of your turn, get a random Magnetic Mech. |
| `BG31_HERO_802_Buddy_G` | Probius | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Magnetic After you Magnetize this to   a Mech, make it Golden. |
| `BG31_HERO_802p` | Warp Gate | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]At the start of the game, choose from 2 Protoss minions to get after you buy 14 cards. (14 left!) |
| `BG31_HERO_811_Buddy_G` | Broken Horn | MINION | 6 |  | 0 | recruit-only text；卡面：When you sell this, Discover two Zerg minions and set their stats to 6/6. They don't morph. |
| `BG31_HERO_811t3_G` | Roach | MINION | 1 |  | 0 | recruit-only text；卡面：Taunt. At the end of your turn, gain Health equal to twice your Tier. (Morphs each turn!) |
| `BG31_HERO_811t9_G` | Infestor | MINION | 3 |  | 0 | recruit-only text；卡面：Whenever you play a card, give your minions +2/+2. (Morphs each turn!) |
| `BG31_HERO_811t_G` | Larva | MINION | 1 |  | 0 | recruit-only text；卡面：[x]At the start of each turn, choose a Golden Zerg minion to morph into. It keeps stats and enchantments. |
| `BG32_111_G` | Nightmare Par-tea Guest | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 Misplaced Tea Sets. |
| `BG32_231_G` | Elite Navigator | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Make 2 friendly Pirates from Tier 4 or below Golden. |
| `BG32_235_G` | Surfing Sylvar | MINION | 3 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give adjacent minions +4 Attack. Repeat for each friendly Golden minion. |
| `BG32_236_G` | Aureate Laureate | MINION | 1 |  | 0 | recruit-only text；卡面：Divine Shield This minion is always Golden, but doesn't give a Triple Reward. |
| `BG32_237_G` | Intrepid Botanist | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Choose One - Your Tavern spells give an extra +4 Attack this game; or +4 Health. |
| `BG32_340_G` | Maw Caster | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry: Destroy a friendly Undead to Discover 2 Undead. |
| `BG32_821_G` | Felfire Conjurer | MINION | 6 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, your Tavern spells give an extra +2/+2 this game. |
| `BG32_860_G` | Shoalfin Mystic | MINION | 2 |  | 0 | recruit-only text；卡面：[x]When you sell this, your Tavern spells give an    extra +2/+2 this game. |
| `BG32_891_G` | Shadowdancer | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Taunt Deathrattle: Get 2 Staffs of Enrichment. |
| `BG32_HERO_001_Buddy_G` | Malorne | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Has +2/+2 for every 3 Gold you've spent this game. |
| `BG32_HERO_002_Buddy_G` | Zippers | MINION | 4 |  | 0 | recruit-only text；卡面：Deathrattle: Get 2 helpful cards. |
| `BG33_111_G` | Carapace Raiser | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Deathrattle: Get 2 Haunted Carapaces. |
| `BG33_112e` | Haunted | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0 until next turn. |
| `BG33_113_G` | Campfire Shadow | MINION | 4 |  | 0 | recruit-only text；卡面：Rally: Get 2 plain copies of a random enemy minion. |
| `BG33_821_G` | Shipwrecked Rascal | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 random Bounties. |
| `BG33_825_G` | Proud Privateer | MINION | 5 |  | 0 | recruit-only text；卡面：Your Bounties cast three times. |
| `BG33_826_G` | Wizened Captain | MINION | 6 |  | 0 | recruit-only text；卡面：Whenever you cast a Tavern spell, give your Pirates +3/+2 twice. |
| `BG33_830_G` | Azsharan Cutlassier | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Battlecry: Your Tavern spells give an extra +2 Attack this game. |
| `BG33_888_G` | Hog Watcher | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry: Get 2 Blood Gems that also give a   Quilboar Divine Shield. |
| `BG33_891_G` | Magicfin Mycologist | MINION | 6 |  | 0 | recruit-only text；卡面：[x]Twice per turn, after you buy a Tavern spell, get a 1/1 Murloc and teach it that spell. (2 left!) |
| `BG33_HERO_000_Buddy_G` | Stoneshell Guardian | MINION | 5 |  | 0 | recruit-only text；卡面：[x]The first two Triple Rewards you play each turn Discover from Golden minions. (2 left!) |
| `BG34_145_G` | Futurefin | MINION | 7 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give double this minion's stats to the left-most minion in your hand. |
| `BG34_170_G` | Auto Accelerator | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Get 2 random Magnetic Volumizers. |
| `BG34_170t2_G` | Blue Volumizer | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Magnetic. The first time this is played or Magnetized, your Volumizers have +6 Health this      game (wherever they are). |
| `BG34_170t3_G` | Green Volumizer | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Magnetic. The first time this is played or Magnetized, your Volumizers have +2/+2 this      game (wherever they are). |
| `BG34_170t_G` | Red Volumizer | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Magnetic. The first time this is played or Magnetized, your Volumizers have +6 Attack this      game (wherever they are). |
| `BG34_272e` | At the Table | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_633_G` | Draconic Warden | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 random Chromadrakes. |
| `BG34_634_Gt` | Blue Chromadrake | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Battlecry: Get two random 2-Cost Tavern spells. |
| `BG34_635_Gt` | Black Chromadrake | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Your Tavern spells give an extra +2 Health this game. |
| `BG34_636_Gt` | Green Chromadrake | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Give your other Dragons +2/+6. |
| `BG34_637_Gt` | Bronze Chromadrake | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Give your other Dragons +6/+2. |
| `BG34_638_Gt` | Red Chromadrake | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Your Tavern spells give an extra +2 Attack this game. |
| `BG34_682_G` | Razorfen Flapper | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 Blood Gem Barrages. |
| `BG34_684_G` | Trench Fighter | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of your turn, get 2 Gem Confiscations. |
| `BG34_694_G` | Wintergrasp Ghoul | MINION | 5 |  | 0 | recruit-only text；卡面：Deathrattle: Get 2 Tomb Turnings. |
| `BG34_697_G` | Ghostly Ymirjar | MINION | 2 |  | 0 | recruit-only text；卡面：Avenge (4): Gain 2 free Refreshes. |
| `BG34_858_G` | Air Revenant | MINION | 5 |  | 0 | recruit-only text；卡面：After you spend 7 Gold, cast two Easterly Winds. (7 left!) |
| `BG34_865_G` | En-Djinn Blazer | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: After the Tavern is Refreshed this game, give a random minion in it +10/+10 twice. |
| `BG34_950_G` | Stone Age Slab | MINION | 7 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Give the next minion you buy this turn +30/+30 and triple its stats. |
| `BG34_990e` | Gold Wave | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG34_Giant_001_G` | Timewarped Busker | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Gain 2 Gold next turn. |
| `BG34_Giant_006_G` | Timewarped Molten Rock | MINION | 5 |  | 0 | recruit-only text；卡面：After you play an Elemental, gain +2/+2 and improve this. |
| `BG34_Giant_007_G` | Timewarped Annoy-o-Tron | MINION | 3 |  | 0 | taunt divine shield reborn；卡面：Taunt Divine Shield Reborn |
| `BG34_Giant_009_G` | Timewarped Alleycat | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of your turn, summon 2 Tabbycats with this minion's stats. |
| `BG34_Giant_032_G` | Timewarped Nomi | MINION | 5 |  | 0 | recruit-only text；卡面：After you play an Elemental, give minions in the Tavern +12/+12 this game. |
| `BG34_Giant_035_G` | Timewarped Glowscale | MINION | 5 |  | 0 | recruit-only text；卡面：Taunt Spellcraft: Give a minion Divine Shield. |
| `BG34_Giant_038_G` | Timewarped Elise | MINION | 3 |  | 0 | recruit-only text；卡面：After you Refresh 5 times, make the two highest-Tier minions in the Tavern Golden. (5 left!) |
| `BG34_Giant_039_G` | Timewarped Winner | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Stealth At the start of your turn, if this minion survived last combat, get 2 Triple Rewards. |
| `BG34_Giant_066_G` | Timewarped Lubber | MINION | 3 |  | 0 | recruit-only text；卡面：[x]The Tavern always offers 2 extra Tavern spells. Your Tavern spells give an extra +4/+4. |
| `BG34_Giant_067_G` | Timewarped Sellemental | MINION | 3 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, get 2 Sellementals. |
| `BG34_Giant_072_G` | Timewarped Skipper | MINION | 3 |  | 0 | recruit-only text；卡面：[x]After you sell a Tier 2 minion, get two random Tier 1 minions. |
| `BG34_Giant_082_G` | Timewarped Recycler | MINION | 3 |  | 0 | recruit-only text；卡面：Avenge (4): Increase your maximum Gold by 2. |
| `BG34_Giant_120_G` | Timewarped Interpreter | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever you play or Magnetize a Mech, give your Mechs +12/+12. |
| `BG34_Giant_201_G` | Timewarped Boar | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Whenever every third friendly Timewarped Boar dies, get 2 random Golden Beasts. (0 left!) |
| `BG34_Giant_204_G` | Timewarped Pillager | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Taunt, Reborn Deathrattle: Get 2 Tavern Coins. |
| `BG34_Giant_205_G` | Timewarped Nalaa | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At end of turn, give a friendly minion of each type +6/+6. (Improved by each Tavern spell you've cast this turn!) |
| `BG34_Giant_206_G` | Timewarped Murky | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, gain +4/+4. (Improved by each Battlecry you've triggered this game!) |
| `BG34_Giant_207_G` | Timewarped Murcules | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Divine Shield Whenever this kills a minion, give the left-most minion in your hand +12/+12. |
| `BG34_Giant_208_G` | Timewarped Pagle | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Once per combat, when this attacks and kills a minion, get 2 Triple Rewards. |
| `BG34_Giant_209_G` | Timewarped Sensei | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of your turn, cast Repair Job on adjacent Mechs twice. |
| `BG34_Giant_300_G` | Timewarped Rewinder | MINION | 3 |  | 0 | recruit-only text；卡面：[x]After your hero takes damage, rewind it and give your Demons +2 Health. |
| `BG34_Giant_302_G` | Timewarped Copter | MINION | 3 |  | 0 | recruit-only text；卡面：Divine Shield Avenge (3): Get 2 random Mechs. |
| `BG34_Giant_305_G` | Timewarped Geomancer | MINION | 3 |  | 0 | recruit-only text；卡面：Avenge (5): Get 2 Blood Gems. Your Blood Gems give an extra +2/+2 this game. |
| `BG34_Giant_311_G` | Timewarped Shivarra | MINION | 5 |  | 0 | bgsim: minions are consumed only in the Tavern (no combat effect consumes)；卡面：[x]Whenever a minion is consumed, this gains double its stats. |
| `BG34_Giant_313_G` | Timewarped Kil'jaeden | MINION | 5 |  | 0 | recruit-only text；卡面：[x]The Tavern offers two extra Demons with +22/+22 whenever it is Refreshed.   (Upgrades each turn!) |
| `BG34_Giant_318_G` | Timewarped Murk-Eye | MINION | 5 |  | 0 | recruit-only text；卡面：At the end of your turn, trigger all friendly Battlecries twice. |
| `BG34_Giant_319_G` | Timewarped Painter | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give your minions +2/+2. After you play a card from Tier 3 or below, improve this. |
| `BG34_Giant_320_G` | Timewarped Mystic | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you sell 3 Murlocs, your Tavern spells give an extra +4/+2 this game. (3 left!) |
| `BG34_Giant_324_G` | Timewarped Summoner | MINION | 5 |  | 0 | recruit-only text；卡面：Spellcraft: Choose a minion. Transform all minions in the Tavern into ones of its type, keeping Tiers. |
| `BG34_Giant_333_G` | Timewarped Scout | MINION | 5 |  | 0 | recruit-only text；卡面：[x]When you sell this, get 2 random minions from Tier 7. (Improves each turn!) |
| `BG34_Giant_360_G` | Timewarped Shadowdancer | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Taunt At the end of your turn, cast   Staff of Enrichment twice. |
| `BG34_Giant_582_G` | Timewarped Sporebat | MINION | 3 |  | 0 | recruit-only text；卡面：Taunt Deathrattle: Get 2 random Tavern spells that cost (2) or more. |
| `BG34_Giant_583_G` | Timewarped Devourer | MINION | 3 |  | 0 | recruit-only text；卡面：Activate (0): Consume another friendly minion to gain double its stats and 6 Gold. |
| `BG34_Giant_584_G` | Timewarped Kil'rek | MINION | 3 |  | 0 | recruit-only text；卡面：Taunt Deathrattle: Get 2 random Demons. |
| `BG34_Giant_585_G` | Timewarped Vaelastrasz | MINION | 3 |  | 0 | recruit-only text；卡面：Rally: Get 2 random Dragons. |
| `BG34_Giant_586_G` | Timewarped Snow Elemental | MINION | 3 |  | 0 | recruit-only text；卡面：[x]The Tavern offers 2 extra Frozen Elementals  whenever it is Refreshed. |
| `BG34_Giant_589_G` | Timewarped Sailor | MINION | 3 |  | 0 | recruit-only text；卡面：Divine Shield The Tavern offers 2 extra Pirates whenever it is Refreshed. |
| `BG34_Giant_591_G` | Timewarped Acolyte | MINION | 3 |  | 0 | recruit-only text；卡面：[x]At the start of your turn, spin the Wheel of Yogg-Saron and double its effect. |
| `BG34_Giant_593_G` | Timewarped Henchman | MINION | 3 |  | 0 | recruit-only text；卡面：[x]After you kill a second minion each combat,  get 2 plain copies of it. |
| `BG34_Giant_594_G` | Timewarped Botani | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of your turn, get two random minions of your Tier. |
| `BG34_Giant_596_G` | Timewarped Archimonde | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After your hero takes damage, rewind it and reduce the Cost of your next Tavern spell by (2). |
| `BG34_Giant_598_G` | Timewarped Mothership | MINION | 3 |  | 0 | recruit-only text；卡面：Avenge (4): Get 2 random Protoss minions. |
| `BG34_Giant_602_G` | Timewarped Lei | MINION | 3 |  | 0 | recruit-only text；卡面：[x]At the start of your turn, get 2 copies of the Buddy of your Hero Power. |
| `BG34_Giant_604_G` | Timewarped Tipper | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Increase your maximum Gold by 2. |
| `BG34_Giant_605_G` | Timewarped Traveler | MINION | 3 |  | 0 | recruit-only text；卡面：Avenge (3): Get two random 1-Cost cards from the Minor Timewarp. |
| `BG34_Giant_671_G` | Timewarped Zerus | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Once per turn, choose from 2 Golden Minor Timewarped minions to transform into.       Keep this minion's stats. |
| `BG34_Giant_676_G` | Timewarped Trumpeter | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you sell 5 Elementals, get two random Elementals. (5 left!) |
| `BG34_Giant_677_G` | Timewarped Wargear | MINION | 5 |  | 0 | recruit-only text；卡面：Magnetic After you Magnetize this, triple the target's stats. |
| `BG34_Giant_686_G` | Timewarped Swirler | MINION | 5 |  | 0 | recruit-only text；卡面：Your Elementals give an extra +6/+6 this game. |
| `BG34_Giant_777_G` | Timewarped Behemoth | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Taunt After you buy an Elemental, gain double its stats. |
| `BG34_Giant_801_G` | Timewarped Astrogill | MINION | 5 |  | 0 | recruit-only text；卡面：While this is in your hand, after a different friendly Murloc gains stats, gain +6/+4. |
| `BG34_PreMadeChamp_011_G` | Timewarped Overfiend | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you buy a card, give your Demons +10/+10. |
| `BG34_PreMadeChamp_013_G` | Timewarped Imp-filtrator | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you spend 7 Gold, give minions in the Tavern +8/+8 this game. (7 Gold left!) |
| `BG34_PreMadeChamp_022_G` | Timewarped Prismscale | MINION | 5 |  | 0 | recruit-only text；卡面：At the end of your turn, cast Azerite Empowerment four times. |
| `BG34_PreMadeChamp_031_G` | Timewarped Stormcloud | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Deathrattle and Avenge (3): Get 2 Tavern Tempests. |
| `BG34_PreMadeChamp_032_G` | Timewarped Substrate | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Divine Shield At the end of your turn, get 2 Temperature Shifts. |
| `BG34_PreMadeChamp_049_G` | Timewarped Squallfin | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you play a Murloc, give minions in your hand and board +6/+4. |
| `BG34_PreMadeChamp_065_G` | Timewarped Raider | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you play a card from Tier 4 or above, give your Pirates +5/+4 twice. |
| `BG34_PreMadeChamp_067_G` | Timewarped Plunderer | MINION | 5 |  | 0 | recruit-only text；卡面：Deathrattle: Increase your maximum Gold by 4. |
| `BG34_PreMadeChamp_076_G` | Timewarped Bloodbinder | MINION | 5 |  | 0 | recruit-only text；卡面：Activate (0): Get 10 Blood Gems. They also count as Tavern spells. |
| `BG34_PreMadeChamp_078_G` | Timewarped Bandit | MINION | 5 |  | 0 | recruit-only text；卡面：Activate (0): Discard a card for this to play 6 Blood Gems on all your minions. |
| `BG34_PreMadeChamp_083_G` | Timewarped Anub'arak | MINION | 5 |  | 0 | recruit-only text；卡面：After you play an Undead, your Undead have an extra +10 Attack this game. |
| `BG34_PreMadeChamp_200_G` | Timewarped Centurion | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you cast a Tavern spell, get 2 extra copies of it. (3 times per turn.) |
| `BG34_Treasure_917e` | Timewarped New Recruit Player Ench [DNT] | ENCHANTMENT | - |  | 0 | recruit-only text；卡面：The Tavern always has 7 cards this game. |
| `BG35_123_G` | Cataclysmic Harbinger | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, get 2 copies of the last Tavern spell you cast. |
| `BG35_150_G` | Laboratory Assistant | MINION | 2 |  | 0 | recruit-only text；卡面：Battlecry: Add two Fodders to your next 3 Refreshes. |
| `BG35_150t_G` | Demon Fodder | MINION | 1 |  | 0 | recruit-only text；卡面：While this is in the Tavern, it feeds itself to a random friendly Demon for double stats and refills the slot. |
| `BG35_882_G` | Firelands Fugitive | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Get 2 Conflagrations. |
| `BG35_910e` | Conflagrated | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG35_911e` | Arcane Greed | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_097_G` | Mindbender Ghur'sha | MINION | 5 |  | 0 | recruit-only text；卡面：Whenever you discard a card, give your other minions +8/+8. |
| `BG36_098_G` | Zoatroid | MINION | 1 |  | 0 | recruit-only text；卡面：When you sell this, get two 1/1 Tentacles. |
| `BG36_099_G` | Brain Rotter | MINION | 2 |  | 0 | recruit-only text (Activate)；卡面：Activate (0): Discard a card to give your Deity +4/+4. |
| `BG36_100_G` | Wandering Willbreaker | MINION | 2 |  | 0 | recruit-only text；卡面：When you sell this, get 4 random Tavern spells. When you cast two, discard the others. |
| `BG36_101_G` | Unwilling Slacker | MINION | 3 |  | 0 | recruit-only text；卡面：Deathrattle: Get two random 1-Cost Tavern spells. |
| `BG36_110_G` | Joyous | MINION | 1 |  | 0 | recruit-only text；卡面：Battlecry: Give your Deity +4/+2. |
| `BG36_112_G` | Fetid Corroder | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Get 2 Sludge Corrosions. |
| `BG36_114_G` | Parasitic Fleshling | MINION | 4 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give your left-most minion +4/+4. (Improved by each card you've discarded this game!) |
| `BG36_115_G` | Nightmare Corroder | MINION | 4 |  | 0 | recruit-only text；卡面：At the end of your turn, get 2 Sludge Corrosions. |
| `BG36_180_G` | Living Prison | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Gain double the stats of the next minion you buy this turn. |
| `BG36_181_G` | Air Baller | MINION | 4 |  | 0 | recruit-only text；卡面：When you sell this, give your minions +4/+4. Improve your future Ballers. |
| `BG36_200_Gt` | Foraging Bat | MINION | 1 |  | 0 | no rules text |
| `BG36_201_G` | Lurking Lionfish | MINION | 2 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (2): Choose a card in the Tavern. Replace it with a Golden Fishbait for your left- most Beast to attack. |
| `BG36_206_G` | Snarky Shark | MINION | 5 |  | 0 | recruit-only card text；卡面：[x]When you sell this, Refresh the Tavern with a Golden Fishbait. Your left-most Beast attacks it. |
| `BG36_240_G` | Hired Mount | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：Activate (2): Get 2 random Chromadrakes. |
| `BG36_243_G` | Sky-hatch Runaway | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Trigger a friendly minion's Rally twice. |
| `BG36_246e` | Strong Breath | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_300_G` | N'raqi Frostcaller | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard a card for your Tavern spells to give  an extra +2/+2 this game. |
| `BG36_301te` | Corroded | ENCHANTMENT | - |  | 0 | stats and keywords only (logged as tags)；卡面：+0/+0. |
| `BG36_308_G` | Faceless Operative | MINION | 4 |  | 0 | recruit-only text；卡面：[x]When you sell this, get 4 random Aberrations. When you play two, discard the others. |
| `BG36_311_G` | Abyssal Envoy | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard a card to get 2 random Tavern spells. |
| `BG36_312_G` | Mindbending Recruiter | MINION | 4 |  | 0 | recruit-only text；卡面：Activate (0): Discard a card to get 2 random Aberrations. |
| `BG36_320_G` | Mysterious K'Thir | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, discard your 6 left-most Tavern spells. Gain +7/+7 for each discarded. |
| `BG36_330_G` | Sly Infiltrator | MINION | 3 |  | 0 | recruit-only text；卡面：Choose One - Gain 4 free Refreshes; or Get 6 Blood Gems. |
| `BG36_331_G` | Bramble Tunneler | MINION | 4 |  | 0 | recruit-only text；卡面：Rally: Get 2 random Choose One cards. |
| `BG36_332_G` | Snare Trapper | MINION | 4 |  | 0 | recruit-only text；卡面：Choose One - Get 2 random Quilboar; or Increase your maximum Gold by 2. |
| `BG36_341_G` | Veteran Brigand | MINION | 6 |  | 0 | recruit-only text；卡面：[x]Choose One - This plays 6 Blood Gems on all your minions; or cast Blood Gem Barrage 6 times. |
| `BG36_342_G` | Clever Castaway | MINION | 2 |  | 0 | recruit-only text (Activate)；卡面：Activate (2): Discover 2 Tavern spells. |
| `BG36_343_G` | Silent Deliverer | MINION | 6 |  | 0 | recruit-only text；卡面：[x]Battlecry: Get two random Golden minions from Tier 4. They don’t give Triple Rewards. |
| `BG36_344_G` | Hooktusk, Master Marauder | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After you Discover a card, give your other Pirates +4/+4. (Improved by Golden minions    you played this game!) |
| `BG36_345_G` | Suspicious Prisonguard | MINION | 1 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Give another minion +6/+6. |
| `BG36_346_G` | Fruit Vendor | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Get 4 Tavern Dish Bananas. |
| `BG36_352_G` | Unbound Tempest | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After you play 3 Elementals, gain double the stats of the highest-Health minion in the Tavern. (3 left!) |
| `BG36_356_G` | Tyrael | MINION | 6 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Set another minion's stats to 100/100. |
| `BG36_360_Gt3` | Dark Paradox | MINION | 2 |  | 0 | recruit-only text；卡面：Whenever you play a card, gain +4 Health. |
| `BG36_360_Gt5` | Dark Paradox | MINION | 4 |  | 0 | recruit-only text；卡面：Rally: Get 2 random minions of your most common type. |
| `BG36_360_Gt6` | Dark Paradox | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Has +8/+8 for each Battlecry you've triggered this game (wherever this is). |
| `BG36_362_G` | Sacrificial Wrathguard | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Deathrattle: Give minions in the Tavern +4/+2 this game. Activate (1): Improve this. |
| `BG36_366_G` | Resourceful Robot | MINION | 5 |  | 0 | recruit-only text；卡面：At the end of your turn, Magnetize 2 random Volumizers to this. Get copies of them. |
| `BG36_367_G` | Auto Reveille | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After you buy 3 cards, Magnetize a random Volumizer to this and get two copies of it. (3 left!) |
| `BG36_369_G` | Greedy Conniver | MINION | 3 |  | 0 | recruit-only text；卡面：If this is Golden when you sell it, Discover a Tier 7 minion. |
| `BG36_370_G` | Victorious Geomant | MINION | 6 |  | 0 | recruit-only text (Activate)；卡面：Activate (2): Get 12 Blood Gems. Cast any that don't fit on your left-most minion. |
| `BG36_372_G` | Holy Vanguard | MINION | 4 |  | 0 | stats depend on hero health, which is fixed in combat (logged as tags)；卡面：Divine Shield Has +60/+60 if you have 15 or less Health. |
| `BG36_503_G` | Soulkeeping Jailer | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (2): Your Demons each consume a random minion in the Tavern to   gain double its stats. |
| `BG36_506_G` | Drone Duplicator | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Divine Shield. Activate (1): The next Magnetization to this minion this turn    happens 2 extra times. |
| `BG36_511_G` | Dead Bellringer | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Give a different friendly Undead Reborn. Then destroy it to gain +8/+8. |
| `BG36_523_G` | Enterprising Escapee | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you spend 5 Gold, get a Lockbox. If you already have one, it opens 2 turns sooner instead. (5 Gold left!) |
| `BG36_524_G` | Maritime Extortionist | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Has +14/+14 for each Golden minion you've played this game (wherever this is). |
| `BG36_621_G` | Deft Deserter | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Give all minions in the Tavern +16/+16 and Taunt, Divine Shield, or Windfury. |
| `BG36_700_G` | Sewer Escapee | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (1): Give another Murloc +14/+14 and a   random Bonus Keyword. |
| `BG36_701_G` | Kelp Keeper | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Trigger a friendly minion's Battlecry twice. |
| `BG36_703_G` | Twilight Tidehunter | MINION | 4 |  | 0 | recruit-only text；卡面：Whenever you cast a spell on this, give the left-most minion in your hand +18/+18. |
| `BG36_730_G` | Trapped Clapper | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Deathrattle: Add two Fodders to your next 3 Refreshes. |
| `BG36_733_G` | Eredar Escapist | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After your hero takes 5 damage, get two copies of Corrupted Cupcakes. (5 left!) |
| `BG36_762_G` | Devilish Distractor | MINION | 5 |  | 0 | recruit-only text；卡面：Whenever you cast a spell on this, give minions in the Tavern +2/+4 this game. |
| `BG36_763_G` | Treasure Parrot | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Mission: Once this deals 30 damage, get two Golden Touches. (30 left!) |
| `BG36_764_G` | Gearfin | MINION | 4 |  | 0 | recruit-only text；卡面：At the end of your turn, get four 1-Cost Tavern spells. |
| `BG36_851_G` | Spark Snapper | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever you play a Mech, Magnetize a 4/4 Satellite to it and improve this. |
| `BG36_853_G` | Glambot | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Whenever you cast a spell on a Mech, Magnetize a 5/5 Satellite to it twice. |
| `BG37_005_G` | Hardy Felhound | MINION | 2 |  | 0 | recruit-only text；卡面：Resilient |
| `BG37_007_G` | Pain Promoter | MINION | 4 |  | 0 | stats depend on hero damage taken this game, fixed in combat (logged as tags)；卡面：Has +2/+4 for each damage your hero has taken this game (wherever this is). |
| `BG37_008_G` | Imp-erial | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Taunt, Resilient Mission: Once this is attacked 5 times, get two random   Golden Demons. (5 left!) |
| `BG37_013_G` | Thunder Knight | MINION | 5 |  | 0 | recruit-only text；卡面：When you sell this, get 2 copies of Command the Elements. |
| `BG37_015_G` | Tsunami Surfer | MINION | 3 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, get 2 random Elemental Invocations. |
| `BG37_023_G` | Bloodfin Scholar | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, cast a copy of the left-most Tavern spell in your hand twice    (targets this if possible). |
| `BG37_035_G` | Dauntless Adventurer | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Activate (1): This plays 4 Blood Gems on another minion. (Improved by each different Bonus Keyword in your warband!) |
| `BG37_037_G` | Tenacious Thorn-witch | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Mission: Once 8 spells are cast on this, your Blood Gems give an extra +4/+4 this game. (8 left!) |
| `BG37_038_G` | Brutal Bristlethorn | MINION | 4 |  | 0 | recruit-only text；卡面：[x]After you spend 5 Gold, gain two random Bonus Keywords until next turn. (5 left!) |
| `BG37_110_G` | Ossifier | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Whenever you cast a spell on this, summon two 1/1 Skeletons. (3 times per turn.) |
| `BG37_170_G` | Timewarped Muscle-o-Tron | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Mission: Magnetize 3 Mechs to this to triple this minion's stats. (3 left!) |
| `BG37_173_G` | Surging Sanctifier | MINION | 6 |  | 0 | recruit-only text；卡面：[x]Divine Shield After you cast a spell on this, cast Sanctify twice. |
| `BG37_180_G` | Bot Launcher | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Divine Shield. Mission: Once 5 friendly minions lose Divine Shield, get four random       Magnetic Mechs. (5 left!) |
| `BG37_231_G` | Crooked Banker | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Reduce the cost of cards in the Tavern by (2). |
| `BG37_232_G` | Ruthless Pursuer | MINION | 3 |  | 0 | recruit-only text；卡面：[x]When you sell this, Refresh the Tavern with four extra Bounties that cost (1). |
| `BG37_318_G` | Eclectic Musician | MINION | 5 |  | 0 | recruit-only text；卡面：At the end of your turn, give a friendly minion of each type +8/+6 and improve this. |
| `BG37_321_G` | Cunning Chameleon | MINION | 4 |  | 0 | recruit-only text (Activate)；卡面：Activate (2): Discover 2 Deathrattle minions. Copy their Deathrattles until next turn. |
| `BG37_322_G` | Great Wolf Cub | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Get 2 Goldrinn's Blessings. |
| `BG37_323_G` | Ribbiting Magician | MINION | 5 |  | 0 | recruit-only text；卡面：Avenge (3): Your Tavern spells give an extra +4/+2 this game. |
| `BG37_326_G` | Flying Monkey | MINION | 3 |  | 0 | recruit-only text；卡面：Deathrattle: Get 4 Tavern Dish Bananas. |
| `BG37_327_G` | Great Direwolf | MINION | 4 |  | 0 | recruit-only text；卡面：Rally: Get 2 Goldrinn's Blessings. |
| `BG37_512_G` | Faceless Necromancer | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Reborn. Activate (0): Discard a card to give your 2 left-most Aberrations   Reborn until next turn. |
| `BG37_514_G` | Ominous Ooze | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 Growing Oozes. |
| `BG37_516_G` | Timewarped Cutlassier | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Mission: Add 15 cards to your hand for your Tavern spells to give an extra +10/+10 this game. (15 left!) |
| `BG37_864_G` | Ambitious Recruit | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Give a minion in your hand +12/+12. (Improved by Tavern spells   you've cast this turn!) |
| `BG37_883_G` | Wave Watcher | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give your Elementals +4/+3 twice. Repeat for each different Bonus Keyword in your warband. |
| `BG37_886_G` | Crafty Cookfire | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Mission: Once friendly minions gain Bonus Keywords 8 times, get two Elementals of Surprise. (8 left!) |
| `BG37_Giant_170_G` | Timewarped Recyclebot | MINION | 3 |  | 0 | recruit-only text；卡面：[x]When you sell this, get 2 Golden Magnetic Satellites with this minion's Bonus Keywords and stats. |
| `BG37_Giant_171_G` | Timewarped Sanctifier | MINION | 5 |  | 0 | repeat for each friendly minion with divine shield.；卡面：At the end of your turn, cast Sanctify twice. Repeat for each friendly minion with Divine Shield. |
| `BG37_Giant_230_G` | Timewarped Breakout | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Battlecry, Deathrattle, and Rally: Get a Lockbox. If you already have one, it opens    2 turns sooner instead. |
| `BG37_Giant_231_G` | Timewarped Concierge | MINION | 5 |  | 0 | recruit-only text；卡面：Tavern spells that give stats cost (2) less. |
| `BG37_Giant_232_G` | Timewarped Deliverer | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：Activate (2): Discover two Golden Tier 4 minions. |
| `BG37_Giant_233_G` | Timewarped Looter | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever the Tavern would offer a minion from Tier 3 or below, it offers a Bounty instead. |
| `BG37_Giant_301_G` | Timewarped Fruit Vendor | MINION | 3 |  | 0 | recruit-only text；卡面：Activate (0): Get 6 Tavern Dish Bananas. |
| `BG37_Giant_304_G` | Timewarped Assistant | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry and Rally: Add 2 Fodders to your next 3 Refreshes. |
| `BG37_Giant_305_G` | Timewarped Picky Eater | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Choose a minion in the Tavern. Consume it to gain its Bonus Keywords and double its stats. |
| `BG37_Giant_306_G` | Timewarped Reverber Drake | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Cast Echoing Roar on this and another friendly minion twice. |
| `BG37_Giant_400_G` | Timewarped Mount | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry, Deathrattle, and Rally: Get 2 Dragonstorms. |
| `BG37_Giant_401_G` | Timewarped Engineer | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：Activate (3): Trigger all your minions' end of turn effects twice. |
| `BG37_Giant_402_G` | Timewarped Future Fighter | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry minions in the Tavern cost (2) less. |
| `BG37_Giant_500_G` | Timewarped Huhuran | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever you play a Deathrattle or Rally minion, trigger its Deathrattles and Rallies twice. |
| `BG37_Giant_502_G` | Timewarped Mosher | MINION | 5 |  | 0 | recruit-only text；卡面：Resilient Activate (1): Give another Demon +60 Health and Resilient. |
| `BG37_Giant_503_G` | Timewarped Terrorguard | MINION | 5 |  | 0 | recruit-only text；卡面：After you cast a Tavern spell, add 4 Fodders to your next Refresh. |
| `BG37_Giant_520_G` | Timewarped Necromancer | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Reborn Activate (0): Discard a card to give your 2 left-most Aberrations Reborn. |
| `BG37_Giant_521_G` | Timewarped Soldier | MINION | 3 |  | 0 | bgsim: 37.2.2 text "whenever this gains stats outside combat", recruit-only；同上；卡面：[x]Whenever this gains stats outside combat, also give double the stats to your Deity. |
| `BG37_Giant_522_G` | Timewarped Willbreaker | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (1): Get 6 random Tavern spells. After you cast two, discard the others. |
| `BG37_Giant_524_G` | Timewarped Rot | MINION | 3 |  | 0 | recruit-only text；卡面：After you cast a spell on this, get 2 Growing Oozes. (2 times per turn.) |
| `BG37_Giant_525_G` | Timewarped Tumor | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Whenever you discard a minion, gain its Bonus Keywords and double its stats. |
| `BG37_Giant_526_G` | Timewarped K'Thir | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Discard all cards in your hand. Give your minions +6/+6 for each discarded. |
| `BG37_Giant_529_G` | Timewarped Voidpriest | MINION | 5 |  | 0 | recruit-only text；卡面：After you discard a card, get a copy of it. (6 times per turn.) |
| `BG37_Giant_532_G` | Timewarped Bronze Gatekeeper | MINION | 5 |  | 0 | recruit-only text；卡面：Magnetic Resilient |
| `BG37_Giant_533_G` | Timewarped Clunker | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：Activate (2): Discover 6 Magnetic Mechs. |
| `BG37_Giant_535_G` | Timewarped Sweet Tooth | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 Corrupted Coins. |
| `BG37_Giant_801_G` | Timewarped Slinger | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Make two other Murlocs Golden. |
| `BG37_Giant_810_G` | Timewarped Flat Tusk | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever you spend 5 Gold, this plays two Blood Gems on all your Quilboar. (5 Gold left!) |
| `BG37_Giant_811_G` | Timewarped Endurer | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you play a Blood Gem on a minion, give it Resilient until next turn. (6 times per turn.) |
| `BG37_Giant_812_G` | Timewarped Gem Smuggler | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry and Activate (0): This plays 4 Blood Gems on all your other minions. |
| `BG37_Giant_815_G` | Timewarped Prophet of the Boar | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Taunt After you play a Quilboar, get 2 Blood Gems and play 2 more on this. |
| `BG37_Giant_816_G` | Timewarped Scrapsmith | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Battlecry and Deathrattle: Get 2 Blood Gems that give a Quilboar Taunt, Divine Shield, or Reborn. |
| `BG37_Giant_823_G` | Timewarped Sabercat | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever a friendly Deathrattle minion dies, your Tavern spells give an extra +4 Attack this game. |
| `BG37_Giant_826_G` | Timewarped Mirror Mage | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Get 2 plain copies of a random friendly minion (except    Timewarped minions). |
| `BG37_Giant_830_G` | Timewarped Thunder Knight | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry and Deathrattle: Get 2 copies of Command the Elements. |
| `BG37_Giant_831_G` | Timewarped Nether Construct | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：Activate (1): Triple the stats of minions in the Tavern. |
| `BG37_Giant_835_G` | Timewarped Outpourer | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Whenever you play an Elemental, cast 2 random Elemental Invocations on it. |
| `BG37_Giant_836_G` | Timewarped Avalanche Caller | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Activate (0): Sell a friendly minion to gain its Bonus Keywords and double its stats. |
| `BG37_Giant_892_G` | Timewarped Wallow | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (3): Discover two minions of your most common type from Tier 4 or    above with Dark Gifts. |
| `BG37_Giant_893_G` | Timewarped Murozond | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Activate (0): Discover two 2-Cost cards from the Major Timewarp. |
| `BG37_Giant_895_G` | Timewarped Sr. Scout | MINION | 3 |  | 0 | recruit-only text；卡面：[x]When you sell this, Discover two Tier 2 minions with Dark Gifts.    (Improves each turn!) |
| `BG37_Giant_896_G` | Timewarped Reflector | MINION | 3 |  | 0 | recruit-only text；卡面：[x]After you cast a Tavern spell on a friendly minion, this casts it on the minion to the left of it twice. |
| `BG37_Giant_897_G` | Timewarped Tickatus | MINION | 5 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (3): Discover two Tier 3 Darkmoon Prizes. |
| `BG37_Giant_899_G` | Timewarped Morchie | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (2): Discover two 2-Cost minions from the Minor Timewarp. |
| `BG37_Giant_902_G` | Timewarped Tour Group | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Whenever you play a card, give friendly minions of its   Tier or higher +4/+4. |
| `BG37_Giant_910_G` | Timewarped Holmes | MINION | 3 |  | 0 | recruit-only text (Activate)；卡面：[x]Activate (0): Guess which minion is in your next opponent's warband to get 2 copies of it. |
| `BGDUO31_202_G` | Loyal Mobster | MINION | 6 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, this plays 2 Blood Gems on all your teammate's minions. |
| `BGDUO31_205_G` | Selfless Sightseer | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry: Increase your team's maximum Gold by (2). |
| `BGDUO31_207_G` | Wheeled Crewmate | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Deathrattle: Reduce the Cost of upgrading your team's Taverns by (2). |
| `BGDUO31_211_G` | Transport Reactor | MINION | 6 |  | 0 | recruit-only text；卡面：[x]Magnetic Has +6/+6 for each time your team has Passed this    game (wherever this is). |
| `BGDUO31_212_G` | Mantid King | MINION | 4 |  | 0 | recruit-only card text；卡面：[x]After your team Passes, randomly gain Venomous, Taunt, or Divine Shield. |
| `BGDUO33_140_G` | Bottom Feeder | MINION | 3 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, you and your teammate each get two random Tier 1 cards. |
| `BGDUO33_150_G` | Dark Dazzler | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After your teammate sells a minion, gain its stats. (Twice per turn.) |
| `BGDUO_104_G` | Friendly Saloonkeeper | MINION | 2 |  | 0 | recruit-only text；卡面：Battlecry: Your teammate gets 2 Tavern Coins. |
| `BGDUO_107_G` | Doting Dracthyr | MINION | 3 |  | 0 | recruit-only text；卡面：At the end of your turn, give your teammate's minions +2 Attack. |
| `BGDUO_109_G` | Support System | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give 2 minions in your teammate's warband Divine Shield. |
| `BGDUO_110_G` | Feisty Freshwater | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Deathrattle: You and your teammate each gain four free Refreshes. |
| `BGDUO_111_G` | Generous Geomancer | MINION | 2 |  | 0 | recruit-only text；卡面：Deathrattle: You and your teammate each get 2 Blood Gems. |
| `BGDUO_115_G` | Jumping Jack | MINION | 3 |  | 0 | recruit-only card text；卡面：[x]After the first time this is sold, Pass it. |
| `BGDUO_117_G` | Puddle Prancer | MINION | 3 |  | 0 | recruit-only card text；卡面：After this is Passed, gain +8/+8. |
| `BGDUO_118_G` | Plunder Pal | MINION | 3 |  | 0 | recruit-only text；卡面：At the start of your turn, you and your teammate each gain 2 Gold. |
| `BGDUO_119_G` | Orc-estra Conductor | MINION | 3 |  | 0 | recruit-only text；卡面：[x]Battlecry: Give a minion +4/+4 (Improved by each Orc-estra your team   has played this game). |
| `BGDUO_120_G` | Well Wisher | MINION | 5 |  | 0 | recruit-only text；卡面：Spellcraft: Pass a different non-Golden minion. |
| `BGDUO_121_G` | Man'ari Messenger | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Minions in your team's Taverns have +6/+4 this game. |
| `BGDUO_700_G` | Voidpriest Cloner | MINION | 3 |  | 0 | recruit-only card text；卡面：[x]After you discard a non- Timewarped card, Pass a plain copy of it. (Twice per turn.) |
| `BGFYM_002t_G` | Aberrant Tentacle | MINION | 1 |  | 0 | no rules text |
| `BGFYM_005_G` | Harbinger Aph'lass | MINION | 5 |  | 0 | recruit-only text；卡面：Whenever you discard a card, give your Deity +2/+2 and improve this. |
| `BGS_115t_G` | Water Droplet | MINION | 1 |  | 0 | no rules text |
| `BG_DEEP_015_G` | Prosthetic Hand | MINION | 3 |  | 0 | recruit-only text；卡面：Magnetic, Reborn Can Magnetize to Mechs or Undead. |
| `BG_EX1_564_G` | Faceless Manipulator | MINION | 1 |  | 0 | recruit-only text；卡面：Battlecry: Choose a minion and become a copy of it. |
| `BG_GIL_681_G` | Nightmare Amalgam | MINION | 2 |  | 0 | recruit-only text；卡面：This has all minion types. |
| `BG_ICC_026t_G` | Skeleton | MINION | 1 |  | 0 | no rules text |
| `BG_RLK_833t_G` | Foul Fowl | MINION | 1 |  | 0 | no rules text |
| `BG_UNG_999t2t1_G` | Plant | MINION | 1 |  | 0 | no rules text |
| `TB_BaconShop_HERO_01_Buddy_G` | SI:7 Scout | MINION | 1 |  | 0 | recruit-only text；卡面：After you buy a card, gain +4/+4. |
| `TB_BaconShop_HERO_02_Buddy_G` | Apostle of Galakrond | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Battlecry: Replace cards in the Tavern with  ones from 2 Tiers higher. |
| `TB_BaconShop_HERO_10_Buddy_G` | Bilgewater Mogul | MINION | 4 |  | 0 | recruit-only text；卡面：At the end of your turn, increase your maximum Gold by 2. |
| `TB_BaconShop_HERO_11_Buddy_G` | Lucifron | MINION | 5 |  | 0 | recruit-only text；卡面：Your end of turn effects trigger 2 extra times. |
| `TB_BaconShop_HERO_12_Buddy_G` | Pigeon Lord | MINION | 1 |  | 0 | recruit-only text；卡面：[x]Your Refreshes are free while the Tavern doesn't have the minion type of your Hero Power. |
| `TB_BaconShop_HERO_15_Buddy_G` | Karl the Lost | MINION | 2 |  | 0 | recruit-only card text；卡面：After you use your Hero Power, give your Divine Shield minions +4 Attack. |
| `TB_BaconShop_HERO_16_Buddy_G` | Snack Vendor | MINION | 6 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, give this minion's stats to a Tier 3 minion twice. |
| `TB_BaconShop_HERO_18_Buddy_G` | Tuskarr Raider | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry, Deathrattle, and Rally: Get 2 random Bounties. |
| `TB_BaconShop_HERO_21_Buddy_G` | Street Magician | MINION | 2 |  | 0 | recruit-only text；卡面：'Prestidigitation' chooses from Better Secrets twice. |
| `TB_BaconShop_HERO_23_Buddy_G` | Muckslinger | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry: Get 2 random Battlecry minions. |
| `TB_BaconShop_HERO_25_Buddy_G` | Unearthed Underling | MINION | 1 |  | 0 | recruit-only text；卡面：[x]Whenever your hero takes damage, rewind it and gain stats equal to double that amount. |
| `TB_BaconShop_HERO_27_Buddy_G` | Thawed Champion | MINION | 6 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, make 2 random Frozen minions in the Tavern Golden. |
| `TB_BaconShop_HERO_28_Buddy_G` | Clockwork Assistant | MINION | 5 |  | 0 | recruit-only text；卡面：Battlecry: Discover two minions from a Tier higher than yours. |
| `TB_BaconShop_HERO_34_Buddy_G` | Weebomination | MINION | 4 |  | 0 | recruit-only card text；卡面：[x]At the end of your turn, give adjacent minions +1 Health. (Improved by each Health your hero is missing!) |
| `TB_BaconShop_HERO_35_Buddy_G` | Acolyte of Yogg-Saron | MINION | 5 |  | 0 | recruit-only text；卡面：[x]At the start of your turn, spin the Wheel of Yogg-Saron and double its effect. |
| `TB_BaconShop_HERO_36_Buddy_G` | Asher the Haberdasher | MINION | 2 |  | 0 | recruit-only text；卡面：[x]After you sell a minion, gain four +1/+1 hats that pass to a friendly minion when sold. |
| `TB_BaconShop_HERO_37_Buddy_G` | Kil'rek | MINION | 3 |  | 0 | recruit-only text；卡面：Taunt Deathrattle: Get 2 random Demons. |
| `TB_BaconShop_HERO_38_Buddy_G` | Crazy Monkey | MINION | 1 |  | 0 | recruit-only text；卡面：[x]When you sell this, feed 2 Banana to your minions.   After you cast 2 spells,   improve this. (2 left!) |
| `TB_BaconShop_HERO_40_Buddy_G` | Maxwell, Mighty Steed | MINION | 4 |  | 0 | recruit-only text；卡面：[x]When you sell this, get 2 Buddies of your Hero Power. |
| `TB_BaconShop_HERO_42_Buddy_G` | Jr. Navigator | MINION | 3 |  | 0 | recruit-only text；卡面：Battlecry: Reduce the Cost of 'Lead Explorer' by (4). |
| `TB_BaconShop_HERO_45_Buddy_G` | Loyal Henchman | MINION | 2 |  | 0 | recruit-only text；卡面：[x]After you kill a second minion each combat,  get 2 plain copies of it. |
| `TB_BaconShop_HERO_49_Buddy_G` | Magnus Manastorm | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Four Refreshes each turn are free. (0 left!) |
| `TB_BaconShop_HERO_50_Buddy_G` | Hunter of Old | MINION | 4 |  | 0 | recruit-only text；卡面：At the start of your turn, get 2 of your last opponent's Buddy. |
| `TB_BaconShop_HERO_53_Buddy_G` | Valithria Dreamwalker | MINION | 1 |  | 0 | recruit-only text；卡面：Whenever a Dragon enters your warband or the Tavern, gain +2/+2. |
| `TB_BaconShop_HERO_55_Buddy_G` | Sparkfin Soothsayer | MINION | 2 |  | 0 | recruit-only text；卡面：[x]Battlecry: Transform minions in the Tavern into   Murlocs of a Tier higher. |
| `TB_BaconShop_HERO_56_Buddy_G` | Vaelastrasz | MINION | 4 |  | 0 | recruit-only text；卡面：Rally: Get 2 random Dragons. |
| `TB_BaconShop_HERO_57_Buddy_G` | Chromie | MINION | 4 |  | 0 | recruit-only text；卡面：Two Refreshes each turn are helpful! (2 left!) |
| `TB_BaconShop_HERO_58_Buddy_G` | Nexus Lord | MINION | 3 |  | 0 | recruit-only text；卡面：'Arcane Alteration' replaces with a card from two Tiers higher. |
| `TB_BaconShop_HERO_59_Buddy_G` | Sklibb, Demon Hunter | MINION | 3 |  | 0 | recruit-only text；卡面：The Tavern offers two extra minions of a higher Tier whenever it is Refreshed. |
| `TB_BaconShop_HERO_60_Buddy_G` | Crimson Hand Centurion | MINION | 2 |  | 0 | recruit-only card text；卡面：[x]Divine Shield. After 'Verdant Spheres' triggers, gain double the stats of the    last minion you bought. |
| `TB_BaconShop_HERO_62_Buddy_G` | Shadow Warden | MINION | 2 |  | 0 | recruit-only text；卡面：Battlecry: Your next 2 Hero Powers make the target Golden. |
| `TB_BaconShop_HERO_64_Buddy_G` | Dagwik Stickytoe | MINION | 2 |  | 0 | recruit-only text；卡面：At the end of your turn, give a random friendly Golden minion +10/+10. |
| `TB_BaconShop_HERO_67_Buddy_G` | Raging Contender | MINION | 6 |  | 0 | recruit-only text；卡面：[x]After you use 'Trash for  Treasure', gain Gold equal to the removed minion's Tier twice. |
| `TB_BaconShop_HERO_68_Buddy_G` | Sharkbait | MINION | 5 |  | 0 | recruit-only text；卡面：When you sell this, refresh your Hero Power. |
| `TB_BaconShop_HERO_71_Buddy_G` | Jandice's Apprentice | MINION | 5 |  | 0 | recruit-only text；卡面：[x]After you play a minion you've already played this turn, give your minions stats    equal to twice your Tier. |
| `TB_BaconShop_HERO_72_Buddy_G` | Barov's Apprentice | MINION | 4 |  | 0 | recruit-only text；卡面：After you play a Coin, gain 2 Gold. |
| `TB_BaconShop_HERO_74_Buddy_G` | Evergreen Botani | MINION | 4 |  | 0 | recruit-only text；卡面：At the end of your turn, get two random minions of your Tier. |
| `TB_BaconShop_HERO_75_Buddy_G` | Lantern Tender | MINION | 4 |  | 0 | recruit-only text；卡面：[x]At the end of your turn, get 4 random Tavern spells that give stats. |
| `TB_BaconShop_HERO_78_Buddy_G` | Snow Elemental | MINION | 3 |  | 0 | recruit-only text；卡面：[x]The Tavern offers 2 extra Frozen Elementals  whenever it is Refreshed. |
| `TB_BaconShop_HERO_90_Buddy_G` | Burth | MINION | 4 |  | 0 | recruit-only text；卡面：After you Discover a minion, give it +4/+4 and improve this. |
| `TB_BaconShop_HERO_91_Buddy_G` | Phyresz | MINION | 4 |  | 0 | recruit-only text；卡面：When you sell this, Discover a plain copy of a different minion that you have exactly one of twice. |
| `TB_BaconShop_HERO_93_Buddy_G` | Baby N'Zoth | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Make all friendly Deathrattle minions Golden. |
| `TB_BaconShop_HERO_94_Buddy_G` | Ticket Collector | MINION | 4 |  | 0 | recruit-only text；卡面：When you sell this, Discover 2 Darkmoon Prizes from the next Tier. |
| `TB_BaconShop_HP_001` | Sharpen Blades | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Give a minion +2/+2. Improves after you buy 4 cards. (4 left!) |
| `TB_BaconShop_HP_008` | Smart Savings | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]After you sell a minion, gain 1 Gold next turn. |
| `TB_BaconShop_HP_028` | Temporal Tavern | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Refresh the Tavern.  Include two minions from a Tier higher than yours. |
| `TB_BaconShop_HP_036` | Bloodfury | HERO_POWER | - |  | 0 | counts damage; the portal opens in the Recruit phase；卡面：[x]After friendly minions deal 150 damage, open a portal to the Twisting Nether! (150 left!) |
| `TB_BaconShop_HP_042` | Hat Trick | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]When you play a minion, give it a +1/+1 hat  that passes to a friendly minion when sold. |
| `TB_BaconShop_HP_049` | Graveyard Shift | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Steal a card from the Tavern. Take 2 damage. |
| `TB_BaconShop_HP_053` | I'll Take That! | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Next combat, get a plain copy of the first minion you kill. |
| `TB_BaconShop_HP_056` | Gone Fishing | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]After you sell 5 minions, get a random Murloc. (5 left!) |
| `TB_BaconShop_HP_072` | Pirate Parrrrty! | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]Get a Pirate. After you buy a Pirate, your next Hero Power costs (1) less. |
| `TB_BaconShop_HP_080` | Kel'Thuzad's Kitty | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]After another hero dies, Discover a minion from their warband. It keeps enchantments. |
| `TB_BaconShop_HP_087` | BUY, INSECT! | HERO_POWER | - |  | 0 | recruit-only text；卡面：[x]After you buy 12 cards, get Sulfuras. (12 left!) |
| `TB_BaconUps_089` | Primalfin Lookout | MINION | 5 |  | 0 | recruit-only text；卡面：[x]Battlecry: If you control another Murloc, Discover 2 Murlocs. |
| `TB_BaconUps_093` | Alleycat | MINION | 1 |  | 0 | recruit-only text；卡面：Battlecry: Summon a 2/2 Cat. |
| `TB_BaconUps_156` | Sellemental | MINION | 2 |  | 0 | recruit-only text；卡面：[x]When you sell this, get two 3/3 Elementals. |
| `TB_BaconUps_162` | Tavern Tempest | MINION | 4 |  | 0 | recruit-only text；卡面：Battlecry: Get 2 random Elementals. |
| `TB_BaconUps_167` | Refreshing Anomaly | MINION | 4 |  | 0 | recruit-only text；卡面：[x]Battlecry: Gain 4 free Refreshes. |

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
