# 对 cinder-hs 上游的改动

本目录是 [cinder-hs](https://github.com/megusto0/cinder-hs) 提交 `f43b1499d2f421c34e0d45a49f8be2d524e5d130` 的部分副本，以 GPL-3.0 授权（见 [LICENSE](LICENSE)）。只收了 bgsim 用到的三个 crate：`bg-card-db`、`bg-state-engine`、`bg-sim-core`。另外收了 `bg-sim-core` 自带测试要读的 `examples/` 下三个文件。`Cargo.toml.upstream` 是上游工作区根目录的 `Cargo.toml`，只用来对照，构建时不使用。

仓库里第一个收入本目录的提交（"收入 cinder-hs 上游原样"）与上游逐字相同。之后每处改动都单独提交一次，并记录在下面。

## 和上游对照

```sh
git clone https://github.com/megusto0/cinder-hs /tmp/cinder-upstream
git -C /tmp/cinder-upstream checkout f43b1499d2f421c34e0d45a49f8be2d524e5d130
for c in bg-card-db bg-state-engine bg-sim-core; do
  diff -ru /tmp/cinder-upstream/$c simsidecar/vendor/cinder-hs/$c
done
```

也可以只看本仓库的历史：`git log -p -- simsidecar/vendor/cinder-hs`。

升级上游时：先把新提交的三个 crate 原样覆盖进来，单独提交一次；再逐条检查下面的改动，看上游是否已经修好。没修好的重新应用，然后在 `~/Library/Application Support/bgpanel/games/` 下的存档上对比升级前后的结果。

## 构建上的调整（vendored 文件没有改动）

三个 crate 的 `Cargo.toml` 用 `workspace = true` 继承 version、edition、rust-version 和部分依赖。这些字段由 `simsidecar/Cargo.toml` 的 `[workspace]` 提供，取值和上游工作区根目录相同。所以 vendored 的 `Cargo.toml` 保持原样，不需要改。

`default-members` 只有 bgsim 本身，所以在 `simsidecar/` 下运行 `cargo test --release` 只跑 bgsim 的测试。要连同 cinder 自带的测试一起跑，用 `cargo test --release --workspace`。

## 代码改动

### 1. 满场时重复触发的亡语不再提前停下，召唤溢出照样喂雷鸣憎恶

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `trigger_unit_deathrattles`，重复亡语循环末尾的提前退出条件。
- 上游行为：一条亡语按提图斯等效果重复触发时，如果这一次什么都没召唤出来，且场面已满、没有 `DEATHRATTLE_SCALING` 或 `EXCESS_SUMMON` 钩子，就 `break`，剩下的重复不再结算。这是性能优化，前提是"满场召唤不出来就没有任何效果"。但雷鸣憎恶（`BG30_124`）"亡灵放不下时改为 +6/+6"的逻辑挂在 `insert()` 的 `SUMMON` 钩子下，不在豁免之列，于是满场时每条召唤亡灵的亡语只结算 1 次，憎恶少拿三分之二的成长。
- 改动：豁免条件里加上 `hooks::SUMMON`（粗修）。只要场上有"召唤时"类随从，满场时就不提前退出。这只影响速度，不影响正确性。在全部 94 场存档上测过，最大耗时和中位数的差别都在测量噪声以内。另外试过只对亡灵召唤放行的细修，结果相同，速度没有可见差别，所以按粗修提交。
- 证据：存档 `20261206-151854_game7.log` 第 10 回合。开战时本方有巨大的金刚鹦鹉、带 9 个邪恶仪式（`BG37_900e`）的木乃伊工匠、雷鸣憎恶、金色提图斯，场面满 7。
  - 鹦鹉进击触发木乃伊工匠的全部亡语：仪式 9 个乘 3 次，54 只骷髅一只都放不下。实战中憎恶从 14/6 涨到 338/330（日志第 241344–241345 行），上游模拟只到 122/114（18 次 +6）。
  - 修正后，模拟出的成长与实战一致，这场的预测从胜 0、负 100% 变为胜 10.8%、平 0.9%、负 88.4%（实战本方胜）。其余 93 场的预测不变。
  - 详细诊断见 `.superpowers/sdd/2026-12-03-bg-panel-m0-m1/sim-miss-diagnosis.md`。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `every_titus_repeat_of_a_deathrattle_feeds_thundering_abomination_on_a_full_board`，断言憎恶在鹦鹉的第一次攻击后是 338/330。

### 2. 木乃伊化不会选中木乃伊工匠自己

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `friendly_deathrattle`，`FriendlyDeathrattle::GrantKeyword` 分支。
- 上游行为：从所有活着的同种族友方随从里随机选目标，来源随从自己也在候选之中。平时亡语在来源阵亡后才结算，所以没有影响。但巨大的金刚鹦鹉等效果会在木乃伊工匠（`BG28_309`/`_G`）还活着时触发它的亡语，这时它可能把复生给自己。卡面写的是"另一个/不同的友方亡灵"。
- 改动：授予的关键词是复生时（上游只有木乃伊工匠这样用），把还在场上的来源随从排除在候选之外。其他用到 `GrantKeyword` 的卡（Nadina 给龙圣盾、Operatic Belcher 给鱼人剧毒）不受影响。
  - 实战中三次木乃伊化都给了还没有复生的随从，但样本只有这一场，所以**没有**加"优先选没有复生的随从"这一条。
- 证据：同一存档第 10 回合，鹦鹉触发的三次木乃伊化分别给了惊悚管理员、断手被遗忘者、雷鸣憎恶（日志第 240205–240321 行），都不是木乃伊工匠自己。上游模拟中，有些模拟把复生给了木乃伊工匠本身。两处修正都应用后，这场的预测是胜 11.4%、平 0.5%、负 88.2%；其余 93 场不变。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `mummifier_never_gives_reborn_to_itself`，在 40 次模拟中检查鹦鹉第一次攻击后木乃伊工匠没有复生。改动前，第 1 次模拟就失败。

### 3. 依赖"本局计数"的成长效果，在日志里没有这个计数时列入 unsupported

- 位置：`bg-sim-core/src/observed/mod.rs`，新函数 `flag_effects_with_unlogged_counters`，在 `apply_side_snapshot_common` 开头调用。
- 上游行为：有几张牌的数值随本局计数成长，cinder 从日志读计数，读不到时按 0 处理（`unwrap_or_default`），而且不报告：
  - 裂地元素 `BG37_014`：本局打出的元素数，来自计数附魔 `BG26_537pe`；
  - Flourishing Frostling `BG30_MagicItem_952e`：同一个计数；
  - Timewarped Converter `BG37_Giant_528`、Tainted Tormentor `BG37_049`：本局弃牌数；
  - U'cha the Mighty `BG37_330`：本局施放的酒馆法术数。
  其中 `BG26_537pe` 在现有 15 份存档里一次都没出现过。所以裂地元素的亡语永远被当成基础值 +2/+2，而且没有任何提示。
- 改动：只要某一方场上有这些效果、对应的计数又读不到，就为该方列一条 unsupported（卡牌编号是该随从的编号，说明是"某计数不在日志里，按 0 模拟"），界面因此会显示"结果可能不准"。模拟本身不变。
  - 对手的计数在开战前本来就看不到（对手裂地元素的战斗副本，开战时的显示数值也是基础值 2），所以只能报告，没法补全。
- 证据：存档 `20261206-201425_game13.log` 第 12 回合。对手的裂地元素带复生，场上有两个提图斯。
  - 第一次阵亡时亡语触发 3 次，每次 +88/+88。日志里该亡语附魔的 `TAG_SCRIPT_DATA_NUM_1` 是 88，金色温和的灯神从 181 涨到 445（第 343733 行附近）。
  - 复生后再次阵亡，又触发 3 次，观潮元素最终到 715（187 加 6 次 88），灯神到 709。
  - 上游模拟每次只给 +2，于是给出胜 100%、斩杀对手 100%；实战本方落败。
  - 改动后这场的 `unsupported` 是 `["BG37_014"]`。同样含对手裂地元素的 game1（20261206-124359）第 10 回合和 game4（20261206-135835）第 12 回合也被标出，它们的胜率数字不变。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `land_upheaver_is_reported_when_the_elementals_played_count_is_not_logged`，普通和金色两种都测。改动前这个测试失败，unsupported 为空。

### 4. 对手手牌隐藏时，场上的 Diremuck Forager 一律列入 unsupported

- 位置：`bg-sim-core/src/observed/mod.rs` 的 `apply_side_snapshot_common`，紧接在上游处理 Diremuck 的代码之后。
- 上游行为：Diremuck Forager（`BG27_556`/`_G`）"每场战斗中一有空位，就从手牌召唤攻击力最高的鱼人"。手牌身份未知时，召唤只能省略。
  - 开战前模式下，上游只在"已经有一条 Diremuck 玩家附魔（`BG27_556pe`）的 unsupported"时才改写它的说明；没有这条、或日志里没有玩家附魔时，什么也不报告。
  - bgsim 一律抹掉对手手牌的身份（项目底线），所以只要对手场上有 Diremuck、手里又有牌，模拟就会少算对手从手牌召唤的鱼人，而且不报告。结果是高估我方胜率和"赢时打"的伤害。
  - 2026-12-07 起，按用户决定 bgsim 不再抹掉对手手牌的身份，Diremuck 能按真实手牌召唤；本改动只在日志确实没给身份的手牌上继续生效。
- 改动：某一方场上有 Diremuck（或有它的玩家附魔），手牌又有身份未知的牌，而且已知身份的鱼人不够召唤时，若还没有相关条目，就补一条 unsupported `BG27_556`（说明 "Opponent hand cards are hidden"）。模拟本身不变；对手手牌是什么，按项目底线不去用。
- 证据：存档 `20261206-204011_game14.log` 第 12、14、15 回合，对手场上都有 Diremuck。
  - 第 12 回合，实战中它在第一次有空位时从手牌召唤了一个 469 攻的鱼人（之后涨到 938），打掉了我方大半个场面。我方赢了，但只剩两个随从，英雄攻击 13 点（日志第 384812 行前后的英雄攻击块，伤害数据为 13）。
  - bgsim 给的是胜 100%、赢时打 24–33。
  - 不抹手牌的对照模拟（只用于诊断，不进产品）给出 9–16，与实战一致。第 14、15 回合同理：实战 24、19，抹手牌时 30–40、34–34，不抹时 18–24、17–29。
  - 改动后这三场的 `unsupported` 都是 `["BG27_556"]`，原本已有的 `approx` 不变。全部 121 场存档中，只有这三场的输出有变化，胜平负和伤害数字都不变。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `diremuck_forager_is_reported_when_the_opponents_hand_is_hidden`。对手手牌 2 张未知牌时，必须报告 `BG27_556`；手牌为空时不报告。改动前这个测试失败。

### 5. 本方场上为空、但手牌里有 Flighty Scout 时，不再在开战效果之前就判负

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `fight_impl` 开头，"双方都没有待处理的开战效果就直接判定结果"的条件。
- 上游行为：这个条件检查了 Tentacular、Boon of Beetles、Diremuck、复活队列、开战效果数等，但没有检查手牌里的开战效果（`in_hand_soc`）。Flighty Scout（`BG32_330`/`_G`）"开战时若在手牌中，召唤一个它的复制"：本方场上为空、Scout 在手里时，上游在开战效果运行之前就判本方输。
- 改动：条件里加上"手牌中没有尚未触发的开战效果"（开战前模式下）。
- 证据：存档 `20261206-220026_game5.log` 第 1、2 回合，本方场上为空，Scout 在手里，开战时召唤出 3/3 复制，实战结果为平和胜（日志引擎记下的伤害分别是 0 和 3）。上游模拟两场都是负 100%；修正后是平 100% 和胜 100%（赢时打 3）。全部 154 场里只有这两场变化。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `a_flighty_scout_in_hand_still_fights_when_the_board_is_empty`（第 15 赛季设置，3/3 对 3/3 应为平）。改动前测试失败。

### 6. 补上 Steadfast Spirit 的亡语

- 位置：`bg-sim-core/src/rules/minions.rs` 的 `deathrattle`。
- 上游行为：Steadfast Spirit（`BG28_306`/`_G`，"复生。亡语：使你的随从获得 +1/+1"，金色为 +2/+2）没有亡语规则。cinder 的逐卡支持表把它标为 partial（DEATHRATTLE 缺失）。
- 改动：按卡面加上 `FriendlyDeathrattle::BuffWarband`，普通 +1/+1，金色 +2/+2。
- 证据：存档 `20261206-175749_game12.log`（双人模式）里它的亡语触发了 20 次，每次给每个友方随从挂一个 `BG28_306e`（例如日志第 207718 行起）。bgsim 不模拟双人模式，所以全部 154 场单人战斗的输出不变。这里补上它，只是为了让逐卡对照不留缺口。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `steadfast_spirit_has_its_deathrattle`，断言亡语机制为 Supported、逐卡支持状态为 implemented。改动前状态是 partial。

### 7. 一方空场时，随从自己的开战效果也照常执行

- 位置：与 #5 同一处早退条件（`fight_impl` 开头）。
- 上游行为：开战前模式下，只要有一方场上为空、又没有英雄技能/饰品类开战效果（`start_effects_len`）或其他待处理效果，就直接判定结果，跳过随从自带的开战效果（`HAS_SOC`）。胜负不受影响，但胜方开战效果召唤或强化的随从会改变伤害。
- 改动：早退条件里再要求"没有随从开战效果"。英雄技能、饰品、任务的开战效果原本已经由 `start_effects_len` 守住；手牌开战效果由 #5 守住。
- 证据：全部 168 场存档的输出逐位不变（这种局面在存档里没有出现过），属于按规则补漏。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `start_of_combat_still_runs_when_one_board_is_empty`。改动前，模拟过程里没有"After Start of Combat"这一步。

### 8. Hammer Hero 按日志里的当前数值增益

- 位置：`bg-sim-core/src/observed/effects.rs`（`ObservedMinion` 新增 `hammer_hero_logged_buff`，在 `apply_season_15_card_rules` 之后覆盖 `OnLoseShieldEffect::BuffWarband` 的数值）；`bg-sim-core/src/lib.rs` 的 `has_season_15_combat_rule` 列表补上 `BG37_019`/`_G`。
- 上游行为：Hammer Hero（"友方随从失去圣盾后，使你的随从获得 +1/+1；磁力融合后提升"）固定按 +1/+1（金色 +2/+2）计，忽略提升；而且不在 `has_season_15_combat_rule` 列表里，逐卡支持表误报为"缺失"。
- 改动：开战快照里该随从的 `TAG_SCRIPT_DATA_NUM_1` 就是当前每次的增益（`NUM_3` 是磁力融合次数，等于 `NUM_1` 减 1），有值时用它。金色版本也按同一标签取值；这一点没有实战样本，列为待核对。
- 证据：
  - 存档 `20261206-142413_game5.log` 第 13 回合：对手两张 Hammer Hero 的标签为 14 和 26；实战中由前者挂上的每个 `BG37_019e` 都是 +14/+14。
  - 存档 `20261206-201425_game13.log` 第 7、8 回合：本方的标签为 3，实战每次 +3/+3。
  - 修正后，game5 第 13 回合的赢时打区间收敛到包含实战的 19；game13 第 8 回合区间从 9–15 变为 7–15（实战 6）。这几场的 `unsupported` 不再列 `BG37_019`。全部 168 场里只有这 4 场变化。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `hammer_hero_buffs_by_the_amount_the_log_shows`。改动前得到 +1/+1。

### 9. 裂地元素按日志里的当前亡语数值增益

- 位置：`bg-sim-core/src/observed/effects.rs`（`ObservedMinion` 新增 `land_upheaver_logged_buff`）；`bg-sim-core/src/observed/mod.rs` 的 `flag_effects_with_unlogged_counters`（#3）对已取到数值的随从不再报告。
- 上游行为：Land Upheaver（`BG37_014`/`_G`）的亡语数值等于 2 加"本局打出的元素数"，这个计数从计数附魔 `BG26_537pe` 读，而该附魔从不出现，于是一律按 +2/+2 计。
- 改动：开战快照里该随从的 `TAG_SCRIPT_DATA_NUM_1` 就是每次亡语的当前数值（已经含打出元素数）。有值时，亡语固定按该值计（金色乘 2），不再依赖计数。#3 的报告只在这个标签也缺失时才生效。
- 证据：存档 `20261206-201425_game13.log` 第 12 回合，第一次攻击时对手裂地元素的标签为 88，实战六次亡语各 +88/+88。修正后这场的实际结果（负）的预测概率从 0 升到 0.426，`unsupported` 不再列 `BG37_014`。同类的 game1（20261206-124359）第 10 回合从 0.688 升到 0.987；game4 第 12 回合不变（胜，0.999）。全部 168 场里只有这 3 场变化。
- 测试：`simsidecar/tests/cinder_patches.rs` 的 `land_upheaver_uses_the_buff_the_log_shows`，普通和金色两种都测。
- 附带的结论：`flag_effects_with_unlogged_counters` 里其余几类计数（弃牌数、酒馆法术数）是否也能用同样的标签取到真值，见 `simsidecar/coverage/COVERAGE.md` 的"隐藏计数"一节。

### 10. Fire-forged Evoker 的开战效果（按日志里的当前数值）

- 位置：`bg-sim-core/src/rules/minions.rs` 的 `start_of_combat_rule`（基础值）；`bg-sim-core/src/rules/mod.rs` 的 `start_of_combat_rule_with_tags`（日志数值）。
- 上游行为：Fire-forged Evoker（`BG32_822`/`_G`，"战斗开始时：使你的龙获得 +2/+2；施放酒馆法术后永久提升"）没有开战规则，开战前模式下整个效果被省略，并列入 unsupported。
- 改动：开战时给所有友方龙（含自己；融合怪等全种族随从也算）`BuffTribe`。数值取该随从开战快照里的 `TAG_SCRIPT_DATA_NUM_1/2`（已含法术提升，`NUM_3` 是已计入的法术数，每个 +2/+2）；标签缺失时用卡面 +2/+2（金色 +4/+4）。金色的标签是否已含双倍，没有实战样本，按标签原值。
- 证据：
  - 存档 `20261206-132507_game2.log` 第 9 回合：对手唤魔师 `NUM_1/2` 为 16、`NUM_3` 为 7；实战开战时给 6 个龙各挂一个 `BG32_822e`，每个 +16/+16（第 160895 行起）。修正后这场实际结果（负）的预测概率从 0.985 到 1.000，伤害区间 10–15 变为 15–15（实际 15），不再带标记。
  - 存档 `20261206-211343_game3.log` 第 7 回合：本方唤魔师 8/8，目标含融合怪（第 91338 行起）。修正后结果不变（胜 1.0），不再带标记。
  - 全部 167 场里只有这 2 场变化。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `fire_forged_evoker_buffs_dragons_by_its_logged_value`。改动前没有开战规则，测试失败。

### 11. Timewarped Greenskeeper 的进击；进击/亡语触发战吼时，没有规则的战吼列入 unsupported

- 位置：`bg-sim-core/src/lib.rs`（`RallyEffect` 新增 `TriggerRightmostBattlecryAndDeathrattle`）；`bg-sim-core/src/rules/minions.rs` 的 `rally`、`battlecry_effect`；`bg-sim-core/src/fight/mod.rs` 的 `trigger_rally`；`bg-sim-core/src/observed/mod.rs` 新函数 `flag_unmodeled_triggered_battlecries`。
- 上游行为：Timewarped Greenskeeper（`BG34_Giant_041`/`_G`，"进击：触发你最右边的战吼和亡语"，金色两次）没有进击规则，被列入 unsupported。另外，cinder 只给少数几张随从写了战吼规则；双头飞龙（`BG26_801`、`BG37_Giant_300`）的亡语触发到没有规则的战吼时什么也不做，而且不报告。
- 改动：
  - 进击时先触发场上最右边带战吼的随从的战吼，再触发最右边带亡语的随从的全部亡语（亡语召唤物放在它右边，与鹦鹉相同），金色重复两次。
  - 补三张"获取 N 张卡"的战吼规则（只影响"卡牌加入手牌"类监听）：Iron Groundskeeper `BG27_000`（2 张，金色 4 张）、Great Wolf Cub `BG37_322`（1/2）、Young Mukla `BG37_325`（2/4）。
  - 一方场上有能在战斗中触发战吼的效果（Greenskeeper 的进击、双头飞龙的亡语）时，该方场上每个"带战吼、但战吼没有规则"的随从都列入 unsupported（说明 "Battlecry can be triggered in combat but has no combat rule"）。季节 15 规则另行处理的几张除外。
- 证据：
  - 存档 `20261206-201425_game13.log` 第 7 回合：Greenskeeper 进击只触发了最右边的亡语随从高级探墓员（第 77104 行起），场上没有战吼随从。修正后这场不再带标记，结果（胜 1.0、伤害 10–10，实际 10）不变。
  - 存档 `20261206-220026_game5.log` 第 8 回合：进击触发最右边的战吼随从钢铁场地管理员，获取 2 张强固（第 111955 行起）；第 9 回合触发最右边的亡语（狡诈的变色龙复制来的亡语）；第 6、7、10 回合场上没有可触发的。
  - 回归：Greenskeeper 所在的 6 场不再列 `BG34_Giant_041`（第 9 回合改列 `BG36_520_G`：Lockbox 的战吼"已有一个时改为提前开启"，加入手牌与否取决于手牌，没有写规则）。`20261206-222248_game6.log` 第 7、8 回合新增 `BG33_890t`（Magicfin Apprentice"战吼：施放所存法术"，实战中被时空扭曲双头飞龙触发两次，施放了 `BG28_805`），这是此前被悄悄省略的效果。
  - 本改动解除标记后暴露出 `20261206-220026_game5.log` 第 8 回合的另一处缺陷（见 #12）。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `greenskeeper_triggers_the_right_most_battlecry_and_deathrattle`（只触发最右边的战吼与亡语，先战吼后亡语）、`battlecries_without_a_combat_rule_are_reported_next_to_greenskeeper`。

### 12. 变装鱼人、合唱鱼人的"从手牌获得属性"按日志里的结果

- 位置：`bg-sim-core/src/observed/mod.rs` 新函数 `apply_logged_hand_start_of_combat`，在 `build_start_scenario_impl` 里调用。
- 上游行为：Costume Enthusiast（`BG34_142`/`_G`，"战斗开始时：获得手牌中攻击力最高的随从牌的攻击力"）和 Choral Mrrrglr（`BG26_354`/`_G`，"获得手牌中所有随从牌的属性值"）按模拟里的手牌计算。对手的手牌常常根本不在日志里，模拟就按空手牌给 +0，而且不报告。
- 改动：bgsim 在第一次攻击时才发出赔率，这时开战效果已经在日志里结算：随从身上挂着 `BG34_142e`/`BG26_354e`，`TAG_SCRIPT_DATA_NUM_1/2` 就是获得的攻击力/生命值。有这条附魔时，把该随从的开战规则换成按这个数值的 `BuffSelf`（变装鱼人只加攻击力）；开战前快照里已经带着这条附魔时（快照取晚了），不再重复施加。没有附魔时维持原规则。
- 证据：存档 `20261206-220026_game5.log` 第 8 回合：对手手牌不在日志里，对手变装鱼人开战时 40→44（第 110815–110850 行，附魔 `NUM_1` 为 4），模拟里是 +0。修正后这场实际结果（负）的预测概率从 0.059 升到 0.096，伤害区间 7–10 变为 7–12（实际 10）。其余场次不变。这场仍偏向胜，剩余原因没有查到，记在诊断文档里。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `hand_start_of_combat_uses_the_gain_the_log_shows`。

### 13. Artanis 的星灵随从：巨像、航母、虚空辉光舰

- 位置：`bg-sim-core/src/lib.rs`（`RallyEffect::DamageTargetNeighbors`、`AvengeEffect::SummonInterceptor`、`OnFriendlyAttackEffect::VoidRay`）；`bg-sim-core/src/rules/minions.rs`（`rally`、`rally_with_tags`、`avenge`、`on_friendly_attack`、`trigger_after_combat_only`）；`bg-sim-core/src/fight/mod.rs`（`trigger_rally`、`trigger_avenge`、攻击前的友方攻击触发）。
- 上游行为：三张都没有规则，被列入 unsupported。
- 改动：
  - Colossus（`BG31_HERO_802pt`/`_G`，"进击：对目标的相邻随从造成 2 点伤害；花费铸币时提升"）：进击时对目标两侧的随从各造成伤害，数值取该随从的 `TAG_SCRIPT_DATA_NUM_2`（= 2 加本回合花费的铸币数 `NUM_1`，战斗后重置），缺省 2（金色 4）。"花费铸币时提升"只在酒馆里生效，记入 `trigger_after_combat_only`。
  - Carrier（`BG31_HERO_802pt1`/`_G`，"复仇（4）：召唤一架 7/7 的拦截机，然后永久提升此效果"）：复仇时在它右边召唤机械拦截机，大小取 `TAG_SCRIPT_DATA_NUM_2`（缺省 7/7，金色 14/14）；同一场里再次复仇时每次 +2/+2（金色 +4/+4），这一步幅是推测，存档里从未召唤过拦截机。
  - Void Ray（`BG31_HERO_802pt5`/`_G`，"每当一个友方随从攻击时，使其和本随从永久获得 +5 攻击力"）：在攻击前给攻击者和它自己各 +5（金色 +10）；它自己攻击时按两次计。
- 证据：
  - 存档 `20261206-145623_game6.log` 第 10 回合：巨像 `NUM_1` 16、`NUM_2` 18，进击对目标两侧各造成 18 点伤害（第 181640 行起）。第 11 回合：巨像攻击时虚空辉光舰给巨像和自己各挂一个 `BG31_HERO_802pt5e`（+5，自身 7→12，第 224571 行起；同一块里另两个附魔挂在酒馆里的实体上，是"永久"部分）。
  - 存档 `20261206-134215_game3.log` 第 7 回合：航母的复仇计数到 3 战斗就结束了，开战快照里 `NUM_2` 为 7。
  - 回归：这 3 场不再带标记；game6 第 10 回合实际结果（胜）的预测概率 0.993 → 0.998，其余两场不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `colossus_damages_the_targets_neighbors_by_its_logged_value`、`void_ray_gives_the_attacker_and_itself_attack`、`carrier_summons_an_interceptor_after_four_deaths`。

### 14. Timewarped Sergeant："获得攻击力后提升"在战斗中生效

- 位置：`bg-sim-core/src/lib.rs`（`OnAllyStatGainEffect::ImproveOwnDeathrattleOnAttackGain`）；`bg-sim-core/src/rules/minions.rs` 的 `on_ally_stat_gain`；`bg-sim-core/src/fight/mod.rs` 的 `notify_stat_gain`、`improve_undead_attack`（新增 `templates` 参数）、`friendly_deathrattle` 的 `BuffOtherMinions`。
- 上游行为：Timewarped Sergeant（`BG37_Giant_820`/`_G`，"亡语：使你的其他随从获得 +3 生命值；在本随从获得攻击力后永久提升"）的亡语数值取开战快照的 `TAG_SCRIPT_DATA_NUM_1`（上游已有），但战斗中获得攻击力后的提升没有模拟，支持表为 partial。
- 改动：它每获得一次攻击力（任何来源，包括"亡灵获得攻击力"的整体提升），本场的亡语生命值 +3（金色 +6），记在该单位的 `mut_a` 上，亡语结算时加上。
- 证据：存档 `20261206-213315_game4.log` 第 9 回合：开战时 `NUM_1` 为 3，战斗中三次获得攻击力（22→24→26 等，每次 `NUM_3` +3、`NUM_1` 依次 6、9、12，第 125686 行起），亡语给其他随从各挂 +12 生命值的 `BG37_Giant_820e`（第 126736 行起）。修正后这场与 `20261206-142413_game5.log` 第 10 回合不再带标记，胜负与伤害数字不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `sergeant_deathrattle_grows_after_it_gains_attack`。

### 15. Timewarped Hag 的开战效果（完整复生）与 Timewarped Warghoul 的亡语

- 位置：`bg-sim-core/src/lib.rs`（`StartOfCombatRule::GrantFullReborn`、`FriendlyDeathrattle::TriggerAdjacentDeathrattle`）；`bg-sim-core/src/rules/minions.rs`；`bg-sim-core/src/fight/state.rs`（`Unit` 的 `full_reborn` 标志，借用 `shield_hits` 的最高位，`Unit` 仍是 64 字节）；`bg-sim-core/src/fight/mod.rs`（`execute_unit_soc_rule`、`resolve_reborn`、`friendly_deathrattle`）。
- 上游行为：两张都没有规则，被列入 unsupported。
- 改动：
  - Timewarped Hag（`BG34_Giant_342`/`_G`，"战斗开始时：使本随从右边的亡灵获得复生和'本随从复生时会具有所有生命值和附加效果'"，金色为两侧）：给右边紧邻的亡灵（金色两侧）复生并打上完整复生标志。带这个标志的随从复生时保留阵亡时的攻击力、最大生命值和赋予的亡语，而不是回到基础攻击力、1 点生命值。
  - Timewarped Warghoul（`BG34_Giant_331`/`_G`，"亡语：触发一个相邻随从的亡语（时空扭曲战争食尸鬼除外）"，金色为两侧）：从阵亡位置两侧带亡语、且不是 Warghoul 的随从里随机选一个（金色两个都选），触发它的全部亡语（按提图斯等重复次数），召唤物放在该随从右边。
- 证据：存档 `20261206-204011_game14.log` 第 13 回合：魔巫（4 号位）开战时给 5 号位的亡灵 Wintergrasp Ghoul 挂 `BG29_120e`（复生，第 438019 行）；战争食尸鬼在 1 号位阵亡，亡语触发唯一相邻的金色断手被遗忘者的亡语（第 438145 行）。这场的被完整复生的随从没有在战斗中阵亡，所以"完整复生"的数值部分没有实战样本。修正后这场不再带标记，结果不变（胜 1.0，伤害 40）。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `hag_gives_the_undead_to_the_right_a_full_reborn`、`warghoul_triggers_an_adjacent_deathrattle`。

### 16. 只在酒馆里生效的两张牌改判为"无战斗效果"

- 位置：`bg-sim-core/data/combat_relevance.tsv`（战斗相关性表，上游由脚本从卡面生成），改了 4 行，说明以 `bgsim:` 开头。
- 上游行为：表里把它们判为 combat，于是逐卡支持表报"缺失"，场上有它们时整场被标为"可能不准"。
  - Timewarped Shivarra（`BG34_Giant_311`/`_G`，"每当一个随从被吞食，本随从获得其属性值"）：卡池里所有"吞食"效果（`BG28_607`、`BG36_880`、`BG21_004`、`BG23_357`、`BG28_633`、`BG31_871`、`BG34_500`、`BG34_Giant_583`、`BG36_503`、`BG37_Giant_305`）吞的都是酒馆里的随从或主动发动的，战斗中不会发生。
  - Egg of the Endtimes（`BG34_639`/`_G`，"在手牌中 2 回合后孵化"）：按回合计数。
- 改动：这 4 行改为 `no_combat_effect`。
- 证据：存档 `20261205-222301_game2.log` 第 10 回合，对手的 Shivarra 整场保持 4/2，没有任何触发块（第 180099–185972 行）。修正后这场不再带标记，数字不变（实际结果的预测概率 0.36）。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `recruit_only_triggers_are_classified_as_no_combat_effect`。

### 17. Nightmare Inside（`BG26_055e`）带进战斗时的亡语

- 位置：`bg-sim-core/src/lib.rs`（`FriendlyDeathrattle::SummonNightmare`）；`bg-sim-core/src/rules/spells_enchantments.rs`（`enchantment_deathrattle`、`is_implemented`）；`bg-sim-core/src/fight/mod.rs` 的 `friendly_deathrattle`。
- 上游行为：战斗中由 Timewarped Nightmare 赋予的亡语，cinder 用内部的"赋予亡语"表模拟；但开战时随从身上已经带着这条附魔的情况没有规则，被列为缺失。
- 改动：开战快照里随从带 `BG26_055e`（金色 `BG26_055_Ge`）时，加一条亡语"召唤一个时空扭曲梦魇"（8/5 亡灵，等级 5，带"亡语：使另一个友方亡灵获得此亡语"），与战斗中赋予的同一实现。本赛季卡池里只有 Timewarped Nightmare 会赋予它。
- 证据：存档 `20261206-204011_game14.log` 第 10 回合：时空扭曲梦魇的亡语给另一个亡灵挂 `BG26_055e`（第 251109 行），该亡语触发后召唤的是 `BG37_Giant_822`（第 252358 行）。存档里没有开战时就带着这条附魔的场次，全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `nightmare_inside_summons_a_timewarped_nightmare`。

### 18. 亡灵与亡语相关的 8 张：Jelly Belly、Ghoul-acabra、Saurolisk、Arms Dealer、Flesheating Ghoul、Lost Spirit、Wailing Banshee、Moroes

- 位置：`bg-sim-core/src/lib.rs`（`OnRebornEffect::BuffSelf`、`OnFriendlyDeathEffect::AnyDeathGainAttack`、`OnFriendlyDeathEffect::BuffWarbandOnDeathrattle`）；`bg-sim-core/src/rules/minions.rs`；`bg-sim-core/src/fight/mod.rs`（`trigger_on_reborn`、`on_deathrattle_triggered`、`record_deaths`）；`bg-sim-core/src/fight/state.rs`（`finalize_hooks`）；`bg-sim-core/src/coverage.rs`、`bg-sim-core/src/observed/effects.rs`（TRIGGER_VISUAL 的判定）。
- 上游行为：除 Saurolisk 外都没有规则。Saurolisk（`BG34_Giant_202`/`_G`，"在你触发一个亡语后，永久获得 +4/+3"）其实已由 `deathrattle_scaling` 模拟，但支持表的 TRIGGER_VISUAL 判定没把它算进去，所以一直报"缺失"。
- 改动（都按卡面，存档里这几张都没有在战斗中出现过）：
  - Jelly Belly（`BG25_005`/`_G`）：另一个友方随从复生后，自己 +2/+3（金色 +4/+6）。
  - Timewarped Ghoul-acabra（`BG34_Giant_609`/`_G`）：每触发一次友方亡语，给所有友方随从 +3/+2（金色 +6/+4）。为免新增模板字段，效果放在 `on_friendly_death` 字段里，由亡语触发后的钩子处理，死亡监听里忽略它。
  - Saurolisk：支持表与 cinder 的覆盖检查把 `deathrattle_scaling` 算作已模拟的触发效果。
  - Arms Dealer（`BG26_RLK_824`，无金色）：召唤亡灵后使其 +1 攻击力（复用 `BuffSummonedTribe`）。
  - Flesheating Ghoul（`BG26_tt_004`，无金色）：任何一方有随从死亡，自己 +1 攻击力。
  - Lost Spirit（`BG26_GIL_513`）：亡语使你的随从 +1 攻击力。Wailing Banshee（`BG_RLK_957`）：亡语随机使一个友方亡灵 +2/+1。Moroes（`BG28_304`/`_G`）：亡语使你的亡灵 +4/+6（金色 +8/+12）。
- 证据：仅按卡面。全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `undead_and_deathrattle_listeners_by_card_text`。

### 19. Kangor's Apprentice 的亡语

- 位置：`bg-sim-core/src/lib.rs`（`FriendlyDeathrattle::SummonDeadMechs`）；`bg-sim-core/src/fight/state.rs`（`Board` 新增 `dead_mech_slots`、`dead_mech_count`）；`bg-sim-core/src/fight/mod.rs`（`record_deaths` 记下死亡机械的原始版复制，`friendly_deathrattle` 召唤）；`bg-sim-core/src/rules/minions.rs`。
- 上游行为：Kangor's Apprentice（`BGS_012`/`TB_BaconUps_087`，"亡语：召唤你本场战斗中最先死亡的 2 个（金色 4 个）机械的原始版复制"）没有规则。
- 改动：每方记下本场最先死亡的 4 个机械的原始版复制（卡牌基础属性，去掉附魔与赋予的亡语，金色仍为金色），亡语按死亡顺序召唤前 2 个（金色 4 个），放在它原来的位置。复制占用 `side_pool`（8 格），满了就不再记录。
- 证据：仅按卡面。存档里它出现过，但亡语没有在战斗中触发；全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `kangors_apprentice_summons_plain_copies_of_the_first_dead_mechs`。

### 20. 用到手牌的三张：Timewarped Scourfin、Murgl Mk II、Dramaloc

- 位置：`bg-sim-core/src/lib.rs`（`FriendlyDeathrattle::SummonRandomFromHandBuffed`、`AvengeEffect::BuffBoardAndHand`、`RallyEffect::GiveMurlocsHighestHandStats`）；`bg-sim-core/src/rules/minions.rs`；`bg-sim-core/src/fight/mod.rs`；`bg-sim-core/src/observed/mod.rs`（对手手牌身份未知时报告）。
- 上游行为：三张都没有规则（Scourfin 的亡语、Murgl 的复仇、Dramaloc 的进击被列为缺失）。
- 改动（都按卡面，存档里三张都没有在战斗中触发过）：
  - Timewarped Scourfin（`BG34_Giant_017`/`_G`）：亡语随机选手牌中的一张随从，+7/+7（金色 +14/+14）后召唤到它原来的位置。
  - Murgl Mk II（`BG29_991`/`_G`）：复仇（4）使场上和手牌中的随从 +1/+1（金色 +2/+2）。
  - Dramaloc（`BG34_143`/`_G`）：进击时取手牌中攻击力最高的随从（Dramaloc 除外），把它的攻击力和生命值加给随机 2 个友方鱼人（可以是它自己；卡面没说"其他"），金色重复两次。
  - 手牌里有身份未知的牌时，Scourfin 与 Dramaloc 和上游对 Sneed's New Shredder 的处理一样列入 unsupported。
- 证据：仅按卡面；全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `hand_minions_scourfin_murgl_and_dramaloc_by_card_text`。

### 21. 虫族衍生物（Hydralisk、Lurker、Zergling、Baneling、Mutalisk、Ultralisk）、All-Seeing Elder、Timewarped Mrrrglr、Timewarped Phalanx

- 位置：`bg-sim-core/src/lib.rs`（`RallyEffect::GainAttackByTier`、`StartOfCombatRule::GainLeftmostAttackRightmostHealth`/`GiveAdjacentMurlocsHandStats`/`SummonCopies`、`FriendlyDeathrattle::DamageRandomEnemyByOwnAttack`、`OnFriendlyKillEffect::BuffSelfAttack`，`has_season_15_combat_rule` 补上 `BG37_Giant_894`）；`bg-sim-core/src/rules/minions.rs`；`bg-sim-core/src/fight/mod.rs`；`bg-sim-core/src/observed/mod.rs`（Mrrrglr 遇到身份未知的手牌时报告）。
- 上游行为：这些牌都没有规则或支持表报缺失。Timewarped Phalanx 其实已在 `apply_season_15_card_rules` 里有亡语（每个种族各一个随从 +2/+2），但不在 `has_season_15_combat_rule` 列表里，支持表误报缺失（与 #8 的 Hammer Hero 同类）。
- 改动（都按卡面，存档里都没有在战斗中出现过）：
  - Hydralisk（`BG31_HERO_811t4`）：进击时获得等于酒馆等级的攻击力（金色两倍）。Lurker（`…t7`）：复仇（1）+1/+1（金色 +2/+2）。Zergling（`…t2`）：开战时召唤 1 个（金色 2 个）自身复制。Baneling（`…t5`）：亡语对随机敌方随从造成等于自身攻击力的伤害（金色两次）。Mutalisk（`…t6`）：友方随从击杀敌人后 +3 攻击力（金色 +6）。Ultralisk（`…t10`）：顺劈，开战时属性翻倍（金色三倍）。"每回合变形"只在酒馆里生效，记入 `trigger_after_combat_only`。
  - All-Seeing Elder（`BG33_300`/`_G`）：开战时获得最左边随从的攻击力和最右边随从的生命值（金色两次）。
  - Timewarped Mrrrglr（`BG34_Giant_321`/`_G`）：开战时使相邻的鱼人获得手牌中所有随从的属性值总和（金色两次）。
  - Timewarped Phalanx：列入 `has_season_15_combat_rule`。卡面"打出无种族随从后提升"的当前数值没有找到对应标签（无样本），仍按 +2/+2（金色 +4/+4）。
- 证据：仅按卡面；全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `zerg_tokens_elder_mrrrglr_and_phalanx_by_card_text`。

### 22. Ride-or-Die 的亡灵攻击力光环

- 位置：`bg-sim-core/src/lib.rs`（`OnSummonEffect::UndeadAttackAura`）；`bg-sim-core/src/rules/minions.rs`；`bg-sim-core/src/fight/mod.rs`（`insert`、`remove_dead`）；`bg-sim-core/src/coverage.rs`、`bg-sim-core/src/observed/effects.rs`（AURA 的判定）。
- 上游行为：Ride-or-Die（`BG33_115`/`_G`，"复生。你的其他亡灵拥有 +1 攻击力"，金色 +2）的光环没有模拟（支持表 partial）。开战快照里其他亡灵的攻击力已经含光环，但它阵亡后光环不会消失，它活着时召唤的亡灵也拿不到。
- 改动：它阵亡离场时，场上其他亡灵 −1（金色 −2）攻击力（不低于 0）；它（包括复生的复制）进场时，场上其他亡灵 +1；它在场时新召唤的亡灵 +1。这是光环的开关，不触发"获得属性"类监听。
- 证据：仅按卡面；全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `ride_or_die_aura_leaves_with_it_and_comes_back_with_its_reborn`。

### 23. 只在招募阶段起作用的亡语也照样在战斗中触发（含狡诈复制来的）

- 位置：`bg-sim-core/src/rules/mod.rs` 的 `deathrattle`，新函数 `recruit_only_deathrattle`。
- 上游行为：相关性表判为 `no_combat_effect` 的亡语随从（"亡语：获取一张海鲜杂烩""下回合获得 1 枚铸币"等）没有亡语规则。场上随从带着 DEATHRATTLE 标签时，observed 层会补一个空亡语；但被 Cunning Chameleon（`BG37_321e`）复制来的这类亡语会被报告为"未建模"，整场被标为可能不准；"获取一张牌"也不会触发"卡牌加入手牌"类监听。
- 改动：本赛季卡池里这类随从（91 张，按 enUS 卡面分类，列表写在代码里）都有了亡语规则："获取/加入手牌"类为 `GainHandCards`（1 张或 2 张），其余为 `NoOp`。上游已有规则的照旧优先。
- 证据：存档 `20261206-213315_game4.log` 第 10 回合、`20261206-220026_game5.log` 第 9、11 回合：狡诈的变色龙复制了 Trapped Clapper、Gormling Gourmet 的亡语。修正后这三场不再列 `BG37_321e`（第 9 回合仍列 `BG36_520_G`），胜负与伤害数字不变。另有 3 场数字变化：`20261206-135835_game4.log` 第 10 回合实际结果（胜）的预测概率 0.510 → 0.583；`20261205-222301_game2.log` 第 12 回合输时掉区间 23–31 → 21–31（实际 30）；`20261206-201425_game13.log` 第 11 回合 0.997 → 0.998。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `recruit_only_deathrattles_still_trigger_and_cunning_copies_them`。另：`simsidecar/src/main.rs` 的单测 `minions_cinder_does_not_fully_simulate_are_listed_once_each` 原来拿 Kangor's Apprentice 当"没有亡语规则"的例子，#19 实现它之后这个测试失败了（#19 提交时只跑了新测试，没发现），这里改用 Timewarped Nellie's Ship。

### 24. 支持表：Cunning 与 Impending Sacrifice 两个附魔算作已实现

- 位置：`bg-sim-core/src/rules/spells_enchantments.rs` 的 `is_implemented`。
- 上游行为：这两个附魔的战斗效果由 observed 层处理（Cunning 解析被复制的亡语，见 #23；Impending Sacrifice 是 Fragrant Phylactery 选定的携带者，取不到时由英雄技能报告），但逐卡支持表把它们算作"缺失"，覆盖度报告因此误列为未实现。
- 改动：列入 `is_implemented`。只影响支持表与覆盖度报告；模拟和 `unsupported` 的报告不变（仍按每场的日志是否齐全判断）。
- 证据：全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `recruit_only_deathrattles_still_trigger_and_cunning_copies_them` 末尾的断言。

### 25. Unholy Ritual（法术）改判为"无战斗效果"

- 位置：`bg-sim-core/data/combat_relevance.tsv`，`BG37_900` 一行。
- 上游行为：法术 `BG37_900`（"使一个亡灵获得'亡语：召唤两个 1/1 的骷髅'"）判为 combat，覆盖度报告列为未实现。
- 改动：按 2026-12-07 的裁定，效果体现在附魔 `BG37_900e` 上，而该附魔已实现（并有实战核对，见 `coverage/verified.tsv`），法术本身改为 `no_combat_effect`。Battlecruiser 的升级法术（`BG31_HERO_801ptc*`/`ptd*`/`pte*`）的附魔（`…ptce`/`ptde`/`ptee`）在 cinder 里没有实现，不满足裁定的前提，没有改判。
- 证据：全部 167 场输出不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `recruit_only_triggers_are_classified_as_no_combat_effect` 末尾。

### 26. U'cha、Timewarped Converter、Tainted Tormentor 优先用随从自身标签里的当前数值

- 位置：`bg-sim-core/src/observed/effects.rs`（`ObservedMinion` 新增 `counter_logged_value`，在季节 15 规则之后覆盖）；`bg-sim-core/src/observed/mod.rs` 的 `flag_effects_with_unlogged_counters`（#3）对已取到数值的随从不再报告。
- 上游行为：这三张的数值随"本局施放的酒馆法术数/弃牌数"成长，cinder 从玩家标签读计数，读不到时按 0（#3 加了报告）。
- 改动：与裂地元素（#9）同样处理：开战快照里该随从的 `TAG_SCRIPT_DATA_NUM_1` 就是当前数值（U'cha 为猴子大小，Converter 为给神祇的增益，Tormentor 为给畸变的攻击力），有值时直接用，不再依赖计数。
- 证据：存档 `20261206-132507_game2.log`：U'cha 的标签 28，亡语召唤 28/28 的猴子（第 133627 行）；`20261206-201425_game13.log`：Converter 的标签 68，亡语每次使神祇 +68/+68（533→601，第 147667 行起）；`20261206-124359_game1.log`：Tormentor 的标签 45，挂上的 `BG37_049e` 为 +45（第 244879 行起）。这几场的计数本来就取到了，算出的数值与标签相同，所以全部 167 场输出不变；本改动让计数缺失时也不再"按 0 计"。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `game_counter_effects_use_the_minions_own_logged_value`。

### 27. 用户确认的规则（2026-12-07）：木乃伊化只给没有复生的亡灵；满场召唤与手牌锁定的核对

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `friendly_deathrattle`，`GrantKeyword` 分支。规则全文见 `simsidecar/coverage/rulings.md`。
- 上游行为（含 #2）：木乃伊化在所有存活的友方亡灵里随机选（#2 只排除了自己），会选到已经有复生的亡灵，白白浪费。
- 改动：授予复生时只在"没有复生、不是自己"的友方亡灵里选，没有就不生效；金色选两个不同的。另两条裁定（满场时"放不下"的召唤只触发写明"放不下"的效果；从手牌召唤的牌在本场被锁住）核对后与 cinder 现有实现一致，没有改代码，只补了回归测试。
- 证据：用户确认。回归：`20261205-222301_game2.log` 第 8 回合实际结果的预测概率 0.985 → 0.994（区间 7–13 → 8–13，实际 8）；`20261206-151854_game7.log` 第 10 回合 0.114 → 0.117；其余场次不变。
- 测试：`simsidecar/tests/cards_round2.rs` 的 `ruling_1_…`、`ruling_2_…`、`ruling_3_…`。

### 28. 航母（Carrier）的拦截机：同场每次 +7/+7，开战大小取日志

- 位置：`bg-sim-core/src/rules/minions.rs` 的 `avenge`（`BG31_HERO_802pt1`/`_G`）；`bg-sim-core/src/observed/effects.rs` 的 `decode_card_rules`（拦截机大小取标签）。
- 之前的行为（#13）：同场第二架起每次 +2/+2（推测）；PATCHES #13 说"拦截机大小取 `TAG_SCRIPT_DATA_NUM_2`"，但代码里其实没有读这个标签，一直按卡面 7/7。
- 改动：按 `coverage/rulings.md` 第 9 条，步幅改为 +7/+7（金色 +14/+14），依据 Firestone 模拟器的做法（规则参考：Firestone 模拟器，未复制代码）。开战大小：航母的 `TAG_SCRIPT_DATA_NUM_2`（当前拦截机大小）有值就用它，否则用基础值加 `NUM_1`（已累计的提升）。
- 证据：存档里没有召唤过拦截机；唯一出现航母的 `20261206-134215_game3.log` 里 `NUM_2` 为 7、`NUM_1` 没有出现，与"基础 7 加提升 0"一致。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `ruling_9_carrier_interceptors_grow_by_seven`；`cards_round2.rs` 的 `carrier_summons_an_interceptor_after_four_deaths`（步幅断言改为 7）。

### 29. 戏剧鱼人（Dramaloc）不选自己

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `trigger_rally`，`RallyEffect::GiveMurlocsHighestHandStats` 分支。
- 之前的行为（#20）：在所有友方鱼人里随机选 2 个，可能选到戏剧鱼人自己。
- 改动：按 `coverage/rulings.md` 第 9 条（卡面"（戏剧鱼人除外）"），候选里去掉戏剧鱼人（场上所有戏剧鱼人，与卡面字面一致；Firestone 只去掉自己，差别只在场上有两只时出现，留在 questions.md）。手牌里的戏剧鱼人原来就不算。
- 证据：卡面；存档里没有触发过。全部存档输出不变。
- 测试：`ruling_9_dramaloc_never_picks_itself`；`cards_round2.rs` 的 `hand_minions_scourfin_murgl_and_dramaloc_by_card_text` 期望值相应修改。

### 30. 时空扭曲寻宝鱼人：满场时增益照样加到手牌上

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `friendly_deathrattle`，`FriendlyDeathrattle::SummonRandomFromHandBuffed` 分支。
- 之前的行为（#20）：场面满时整个效果都不发生。
- 改动：按 `coverage/rulings.md` 第 8 条：手牌有随从牌就随机选一张加 +7/+7（金色 +14/+14）；有空位才把它召唤出来（并按裁定 3 锁住，即从模拟的手牌里拿走）；满场时增益留在手牌上，那张牌不召唤。与 Firestone 模拟器一致（规则参考，未复制代码）。
- 证据：用户确认；存档里没有触发过。全部存档输出不变。
- 测试：`ruling_8_scourfin_buffs_the_hand_card_even_when_the_board_is_full`。

### 31. "原始版复制"一律是普通版基础身材（坎格尔的学徒、小巫妖囤积者）

- 位置：`bg-sim-core/src/lib.rs`（`Minion::plain_version`）；`bg-sim-core/src/fight/state.rs`（`UnitTemplate::plain_slot`，编译时把普通版放进 `golden_units` 池）；`bg-sim-core/src/observed/effects.rs`（`plain_version_of`：金色随从按卡表的 `battlegroundsNormalDbfId` 找普通版）；`bg-sim-core/src/fight/mod.rs`（新函数 `Board::original_copy`，`record_deaths` 里坎格尔的学徒的记录、`AvengeEffect::GainStartingCopy`）。
- 之前的行为：坎格尔的学徒（#19）召唤金色机械的"金色基础版"；小巫妖囤积者（上游）复制初始战队里那个随从本身（带增益，金色仍是金色）。
- 改动：按 `coverage/rulings.md` 第 7 条，"原始版"是普通、无增益的版本。金色随从由日志层附上普通版，模拟里取原始版时用普通版的基础属性；没有普通版信息时（直接构造的场景）退回该随从自己的基础属性。
- 证据：用户确认；存档里坎格尔的学徒没有触发过亡语，小巫妖囤积者没有复仇过。全部存档输出不变。
- 测试：`ruling_7_original_copies_are_plain_even_of_golden_mechs`、`ruling_7_the_log_layer_gives_golden_mechs_their_plain_version`；`kangors_apprentice_summons_plain_copies_of_the_first_dead_mechs` 照旧通过。

### 32. 本局打出的元素数改读玩家实体的 `BACON_ELEMENTALS_PLAYED_THIS_GAME`；裂地元素每个元素 +2/+2

- 位置：`bg-state-engine/src/lib.rs`（`scaling_tag_name` 收下 `BACON_ELEMENTALS_PLAYED_THIS_GAME`/`2878`；`SideSnapshot::elementals_played_this_game` 在计数附魔缺失时读玩家实体的这个标签）；`bg-sim-core/src/lib.rs`（裂地元素 `BuffElementalsByPlayed` 的 `per_elemental`）。
- 上游行为：计数只取计数附魔 `BG26_537pe`，它在全部 20 份存档里从未出现，所以裂地元素在自身标签缺失时、缤纷冰灵总是按 0 计（#3 已改为报告）。裂地元素的公式是 2 + 1×元素数（金色加倍）。
- 改动：附魔缺失时读玩家实体的 2878 标签（日志里以编号出现；也认名字）。裂地元素改为 2 + 2×元素数（金色两次）。线索来自 Firestone 日志解析器读这个标签（规则参考：Firestone 模拟器，未复制代码），数值以实战为准。
- 证据：`20261206-201425_game13.log` 第 12 回合开战前，对手玩家实体的 2878 为 43（第 339997 行），实战裂地元素的亡语每次 +88/+88 = 2 + 2×43，开战快照里裂地元素的 `NUM_1` 也是 88。普查：2878 出现在 18 份存档里，每份 2–9 个玩家实体都有值，对手一方也可见（见 `coverage/counters.md`）。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `land_upheaver_counts_the_elementals_on_the_player_entity`（只给计数、不给 `NUM_1`，亡语给 +88；两者都没有时仍报告）。

### 33. 战列巡航舰（Jim Raynor）的升级：大和炮、强化弹道、卡度休斯反应堆、飞弹舱、超级电容器

- 位置：`bg-sim-core/src/lib.rs`（`StartOfCombatRule::YamatoCannon`、`FriendlyDeathrattle::BuffLeftmost`、`Minion::full_reborn`）；`bg-sim-core/src/observed/effects.rs`（`battlecruiser_upgrades`、`has_full_reborn_enchantment`，以及"无标签战斗文字"检查对战舰的豁免）；`bg-sim-core/src/fight/mod.rs`（`execute_unit_soc_rule` 的大和炮、`friendly_deathrattle` 的 `BuffLeftmost`）；`bg-sim-core/src/fight/state.rs`（编译时设完整复生位）；`bg-state-engine/src/lib.rs`（记录随从的 `BACON_YAMATO_CANNON`/`4036`）；`bg-sim-core/src/support.rs`、`rules/spells_enchantments.rs`、`data/combat_relevance.tsv`（支持表与相关性）；`simsidecar/coverage/build_pool.py`（卡池收入已入池法术的附魔）。
- 上游行为：战舰本体判为"无卡面文字、无战斗效果"，18 张升级法术判为缺失，飞弹舱与超级电容器判为"酒馆阶段施放、无战斗效果"；附魔 `ptce`/`ptde`/`ptee`/`ptje` 都没有规则，战斗里这些升级全部被忽略，而且不报告。
- 改动（规则参考：Firestone 模拟器，未复制代码）：
  - 大和炮（`BG31_HERO_801ptce`）：战舰的开战效果。每个加农炮附魔按它自己的 `TAG_SCRIPT_DATA_NUM_1` 打一发（不取最大、不合并），先选定最大生命值最高的存活敌方随从（并列随机），所有炮弹都打它，它死了才换下一个最高者。战舰带 `BACON_YAMATO_CANNON` = 1（飞弹舱）或挂着 `ptie` 时，每个附魔打两发。超过 4 个附魔时多出的伤害并入最后一发。
  - 强化弹道（`ptde`）：战舰的进击，所有弹道附魔的 `NUM_1` 之和，给其他友方随从只加攻击力。
  - 卡度休斯反应堆（`ptee`）：战舰的亡语，所有反应堆附魔的 `NUM_1` 之和，给最左边的存活友方随从 +X/+X。
  - 超级电容器（`ptje`）：战舰复生时具有阵亡时的攻击力和全部生命值、保留附魔，与时空扭曲魔巫给的效果同一实现（#15）。
  - 支持表：战舰本体、6 级以内全部大和炮/弹道/反应堆/飞弹舱/超级电容器法术及其附魔算作已实现；卡池生成时把已入池法术挂的附魔（`<法术>e`）一并收进来。
- 证据：存档里没有出现过战列巡航舰（20 份存档都没有 `BG31_HERO_801pt`），所以全部按 Firestone 的处理与卡面；Firestone 作者在注释里写明多门炮、多艘舰的合并方式仍有疑问，这一点列入 `coverage/questions.md`。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `battlecruiser_yamato_cannons_shoot_the_highest_max_health_enemy`、`battlecruiser_ballistics_reactor_and_ultra_capacitor`。

### 34. 甲虫群（Beetle Swarm，`BG28_603e`）的亡语

- 位置：`bg-sim-core/src/rules/spells_enchantments.rs`（`enchantment_deathrattle` 与 `is_implemented`）。
- 上游行为：这个附魔（甲虫恩泽 `BG28_603` 挂上的"亡语：召唤一只 2/2 的甲虫"）没有规则。卡池在 #33 收入法术附魔后，覆盖度报告才发现它。
- 改动：按卡面实现为召唤一只甲虫（与其他甲虫一样吃本局甲虫加成）。
- 证据：仅按卡面，存档里没有出现过。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `beetle_swarm_summons_a_beetle`。

### 35. 开战阶段顺序：任务奖励先于饰品，Wingmen 单独一个阶段，Wingmen 之后的先手

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `fight_impl`（开战前模式的阶段循环、新的 Wingmen 阶段、`wingmen_forced`）。
- 上游行为：阶段顺序是 异常 → 饰品 → 任务奖励 → 酒馆法术 → 英雄技能；Wingmen 夹在每一方的英雄技能里（先手方、后手方固定顺序）；开战效果全部结束后，只要双方随从数与开始时不同就按新的随从数重判先手。
- 改动（依据：Blizzard 人员 2026-02-21 给出的顺序与 Firestone 作者据回放写的先手规则；规则参考：Firestone 模拟器，未复制代码）：
  - 顺序改为 任务奖励 → 异常 → 饰品 → 英雄技能（cinder 这一阶段里的都是"前置"类：烈焰、元素祈愿、Rapid Reanimation、Tentacular、香囊携带者等）→ Wingmen → 酒馆法术 → 随从。
  - Wingmen 单独一个阶段，双方都有时谁先结算抛硬币（只有一方有时不抽随机数，所以没有 Wingmen 的战斗随机序列不变）。
  - 先手：开战开始时按随从数（相等抛硬币）定先手。Wingmen 一方开战前随从比对方多、原本先攻，而它的攻击者阵亡或打死了敌方随从，则改由对方先攻；只要 Wingmen 结算过，之后不再按随从数重判先手（Firestone 记录的回放报告 403、649、3614）。
- 证据：20 份存档的单人战斗里没有 Wingmen（唯一大量出现 Wingmen 的 `20261206-154812_game8.log` 是双人模式，bgsim 不模拟），也没有同一方同时有开战任务奖励与开战饰品的场次；全部 167 场输出逐位不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `quest_rewards_go_before_trinkets`、`wingmen_hand_the_first_swing_over_when_something_dies`。

### 36. 手牌里的开战效果先于双方场上的开战随从；场上开战随从按开战时的名单轮流

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `start_of_combat`。
- 上游行为：双方轮流，每一方先把自己场上的开战随从做完，才做自己手牌里的开战效果（好斗的斥候）；场上的轮次每次现找"还没结算的开战随从"，所以开战中途阵亡的随从不占轮次，开战中途召唤出来、带开战效果的随从也会插进来。
- 改动（依据：Blizzard 2026-02-21 的顺序"手牌中的随从先于场上随从"，Firestone 作者附了两条回放；规则参考：Firestone 模拟器，未复制代码）：
  - 先做手牌一轮：双方轮流（先手方先），直到双方手牌里都没有未结算的开战效果。
  - 再做场上一轮：开始时记下双方带开战效果的随从名单，按名单轮流；名单里的随从已经阵亡的，跳过效果但照样占掉这一轮，不让对方连做两次；名单之外（开战中召唤的）不参加。
- 证据：全部 167 场输出逐位不变（存档里的好斗的斥候场次，对面场上都没有会受先后影响的开战随从）。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `start_of_combat_in_hand_goes_before_every_minion_in_play`（改动前失败：对面的开战伤害打在我方 1/5 上）。

### 37. 从手牌召唤的牌留在手里并锁住

- 位置：`bg-sim-core/src/fight/state.rs`（`Board::hand_locked`，按手牌位置的锁定位）；`bg-sim-core/src/fight/mod.rs`（`take_hand_for_summon` 改为锁住并返回副本，新函数 `hand_free`；Diremuck 的两处、伐木机/Bassgill 的 `SummonHighestHealthFromHand`、Deathly Striker 的 `SummonStrikerHand`、时空扭曲寻宝鱼人在选牌时跳过已锁的牌；弃牌时同步掩码）。
- 之前的行为（上游，及 rulings 第 3 条的核对）：召唤的牌从模拟的手牌里移走。
- 改动：按用户裁定 3 的原话"被锁住"与 Firestone 模拟器的处理（规则参考，未复制代码）：牌留在手里、标为锁定。所有"从手牌召唤"的效果只在未锁的牌里选（再次触发取第二高，与裁定一致）；读手牌的效果仍看得到它。寻宝鱼人在手牌全部被锁时仍给其中一张 +7/+7，但不召唤。
- 证据：全部 167 场输出逐位不变（存档里没有"先从手牌召唤、后有读手牌效果"的场次）。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `a_hand_card_summoned_in_combat_stays_in_hand_locked`（改动前戏剧鱼人看到的是空手牌）；`cards_round2.rs` 的 `ruling_3_…` 照旧通过。

### 38. Diremuck Forager：召唤物放在 Forager 右边紧邻；Forager 离场后待召唤作废

- 位置：`bg-sim-core/src/lib.rs`（`SpaceSummon::DiremuckMurloc` 带上 Forager 的序号与 `beside`）；`bg-sim-core/src/fight/mod.rs`（`execute_unit_soc_rule` 的 `DiremuckSummon`、`resolve_space_summon`）。
- 上游行为：开战时登记的"有空位就从手牌召唤鱼人"一律放在最右边，而且与 Forager 是否还在场无关。
- 改动（规则参考：Firestone 模拟器，作者附了回放报告 2948；未复制代码）：每个待召唤条目记着是哪只 Forager。召唤时 Forager 已不在场就作废（手里的鱼人不再出场）；第一只放在 Forager 右边紧挨着；某次召唤把场面填满后，同一只 Forager 的后续条目改放最右边。快照模式下来自玩家附魔的计数（`diremuck_summons`）不受影响。
- 证据：`20261206-204011_game14.log` 第 14 回合（对手鱼人阵带 Diremuck）：赢时打的预测区间 24–35 → 24–30，实际 24，胜负概率不变；其余 166 场逐位不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `diremuck_summons_beside_the_forager_and_not_after_it_left`。

### 39. 时空扭曲奈利的船：亡语召唤并获取船上的海盗（按 CREATOR 回查）

- 位置：`bg-sim-core/src/lib.rs`（`Minion::crew`、`FriendlyDeathrattle::SummonAndGetCrew`）；`bg-sim-core/src/fight/state.rs`（`UnitTemplate::crew`，船员编译进 `golden_units` 池）；`bg-sim-core/src/fight/mod.rs`（亡语）；`bg-sim-core/src/rules/minions.rs`（船的亡语规则；"每回合开始时发现船员"列入 `trigger_after_combat_only`）；`bg-sim-core/src/observed/mod.rs`（新函数 `apply_logged_nellies_crew`）；`bg-sim-core/src/observed/effects.rs`（船员实体不再被当成"未建模的己方效果"）；`simsidecar/src/main.rs` 单测改用时空扭曲盗墓贼当"未实现示例"。
- 上游行为：船没有亡语规则，支持表报缺失。
- 改动（规则参考：Firestone 模拟器的日志解析方式，未复制代码）：船员是 `CREATOR` 指向这艘船的海盗实体（战斗里的船是复制品，同时认它的 `COPIED_FROM_ENTITY_ID`），在 logged/other/手牌里找，按卡牌编号去重。亡语时在船原来的位置逐个召唤这些海盗，并把同样的牌加入手牌。找不到船员、或有船员实体身份隐藏时，列入 `unsupported`（对手一方常常如此）。
- 证据：存档里这艘船只在 `20261206-204011_game14.log` 作为发现选项出现过，从没上过场，没有实战样本。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `nellies_ship_summons_and_gets_its_logged_crew`。

### 40. 时空扭曲入殓师：本回合剩余次数内，召唤的随从获得复生

- 位置：`bg-sim-core/src/lib.rs`（`OnSummonEffect::GrantRebornCharges`）；`bg-sim-core/src/rules/minions.rs`（`on_summon_with_tags`）；`bg-sim-core/src/fight/state.rs`（剩余次数放在 `mut_b`）；`bg-sim-core/src/fight/mod.rs`（`insert` 的召唤监听）。
- 上游行为：没有规则，支持表报缺失（`TRIGGER_VISUAL`）。
- 改动（规则参考：Firestone 模拟器，未复制代码）："每回合中，你召唤的一个随从获得复生（还剩 N 个）"——开战时的剩余次数取入殓师的 `TAG_SCRIPT_DATA_NUM_1`（招募阶段可能已用掉），没有标签时普通 1、金色 2；战斗中友方每召唤一个还没有复生的随从就用掉一次、给它复生；放不下的召唤不算（裁定 2）。入殓师自己复生回来时，次数回到开战时的值（`init_mut_fields`；Firestone 作者推断为 2，没有证据）。
- 证据：存档里入殓师没有上过场（本版出场 2 次）。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `embalmer_gives_reborn_to_its_remaining_summons`。

### 41. 开战前模式下的英雄技能：Tentacular 不再要求"就绪"标签；覆盖度表把 5 个英雄技能改判为已实现

- 位置：`bg-sim-core/src/observed/mod.rs` 的 `apply_logged_tentacular`（新参数 `start_mode`）；`simsidecar/src/bin/bgcoverage.rs`（`PRECOMBAT_IMPLEMENTED`）。
- 上游行为：Tentacular 的日志解读是按"第一次攻击时的快照"写的：技能没有 `TAG_SCRIPT_DATA_NUM_2`（就绪标记）就报告"就绪状态不在日志里"，不召唤触手。cinder 的支持表把 Fragrant Phylactery、Lock and Load、Broodmother、Tentacular、Wingmen 判为"部分实现"，理由都是快照回放模式下缺信息。
- 改动：开战前模式下，Tentacular 技能只要不是 `NUM_2` = 0（已用过），就按 `NUM_1` 大小在有空位时召唤触手（规则参考：Firestone 模拟器，未复制代码）。覆盖度表按 bgsim 实际使用的开战前模式判定这 5 个英雄技能为"已实现未核对"，并写明日志缺值时运行时仍会报告（Lock and Load：对手存的随从在日志里是隐藏实体，`20261206-222248_game6.log` 第 11、14 回合技能的 `TAG_SCRIPT_DATA_ENT_1` 指向的实体从未显示过身份）。Broodmother 的实现（雏龙大小取技能 `NUM_1`、同场每只 +1/+1、立即攻击）核对后与 Firestone 一致，没有改代码。
- 证据：`20261206-135835_game4.log` 第 3、11 回合：对手 Tentacular 的战斗副本 `NUM_1` = 2、没有 `NUM_2`，实战开战时召唤了 2/2 触手（第 18370 行）。改动后这两场不再带标记，胜负与伤害不变；其余场次不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `tentacular_is_ready_before_combat_without_the_readiness_tag`。

（注：#41 的代码、测试与本文件里 #40 的措辞修正，因为同一仓库里另一个提交 `87133eb`（docs: 双打模式调研与方案）把当时已暂存的文件一并提交了，落在那个提交里，而不是单独的提交。）

### 42. 并入上游：时空扭曲方阵的亡语数值取日志（上游提交 a5e6c9e）

- 来源：上游 cinder-hs 提交 `a5e6c9e49dc01cd9cf42565808fe654f9a01743d`（2026-12-06，"decode logged TAG_SCRIPT_DATA_NUM scaling for Hammer Hero (BG37_019) and Timewarped Phalanx (BG37_Giant_894)"）。只取方阵部分，用我们现有的 `ObservedMinion` 结构写入（新字段 `phalanx_logged`）；Hammer Hero 部分我们已有 #8，结果相同，不重复并入。
- 位置：`bg-sim-core/src/observed/effects.rs`。
- 之前的行为（#21）：方阵的"打出无种族随从后提升"找不到标签，一律按卡面 +2/+2（金色 +4/+4）。
- 改动：开战快照里方阵的 `TAG_SCRIPT_DATA_NUM_1`/`_2` 为正时，分别作为亡语的攻击力/生命值增益。
- 证据：上游作者的结论；我们的 20 份存档里没有方阵。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `phalanx_deathrattle_uses_its_logged_buff`。

### 上游 f43b149 之后的提交：核对结论（2026-12-07）

`git ls-remote https://github.com/megusto0/cinder-hs` 显示 main 在 `e710298`（v0.1.0-beta.6，2026-12-07 00:08 +0100），f43b149 之后确有 3 个提交：

| 提交 | 内容 | 处理 |
|---|---|---|
| `a5e6c9e` | Hammer Hero、时空扭曲方阵按 `NUM_1/2` 取值 | 方阵并入（#42）；Hammer Hero 与 #8 等价，不并 |
| `e55cb3d` | Warghoul、Kangor's Apprentice、Hammer Hero、Rapid Reanimation、Automaton 复生 | Warghoul：与 #15 等价（随机一个、排除其他战争食尸鬼，符合裁定 4），不并。Kangor：上游的"原始版"保留金色，与用户裁定 7 冲突，不并（我们是 #19、#31）。Hammer Hero：同 #8。Rapid Reanimation：只改"第一次攻击快照"模式，bgsim 用开战前模式，不并。Automaton 复生加成：上游在复生时再加"本局自动机数×步幅"，但 cinder 在战斗中造出的自动机 `reborn_attack` 已含当时的加成，直接并入会重复计算，需要另做核对，暂不并（列入剩余清单）。`bg-state-engine` 的回填实体补 `SETASIDE` 区域：只影响"读后续日志回填"的近似模式，与开战前模拟无关，不并 |
| `e710298` | 发布版本，删文档、改打包脚本、Cargo.lock | 三个 crate 的代码没有变化，无需并入 |

### 43. 木乃伊工匠不选其他木乃伊工匠

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `friendly_deathrattle`，`GrantKeyword` 的复生分支。
- 之前的行为（#2、#27）：只排除自己和已有复生的亡灵；场上有两只木乃伊工匠时可能把复生给另一只。
- 改动：候选里去掉所有带"授予复生"亡语的随从（即所有木乃伊工匠）。依据：评估报告"不一致 9"，存档里找不到样本（所有存档里木乃伊工匠从未获得过复生，但也没有能区分两种读法的场面），按 Firestone 模拟器的做法（规则参考，未复制代码），问题留在 `coverage/questions.md`。
- 证据：全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `mummifier_skips_other_mummifiers`。

### 44. N'Zoth（神明）的"再次沉睡"亡语在支持表里算作已实现

- 位置：`bg-sim-core/src/coverage.rs` 的 `mechanic_status_by_id`；`bg-sim-core/src/observed/effects.rs`（`InvisibleDeathrattle` 不再记为未建模）。
- 上游行为：N'Zoth（`BGFYM_009`/`_G`）的 `InvisibleDeathrattle` 标签只对永恒骑士、San'layn Scribe 认作已实现，覆盖度表因此判 N'Zoth 为部分实现。实际上它的亡语（再次沉睡、3 个友方畸变怪死亡后再次唤醒）由 cinder 的神明逻辑处理（`trigger_unit_deathrattles` 的 `DeityKind::NZoth` 分支）。
- 改动：把 N'Zoth 的这个标签认作已实现。唤醒门槛仍按卡面 3；Firestone 读随从的 `NUM_2`，存档里 N'Zoth 没有上过场，没有样本，未改。
- 证据：全部存档输出不变。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `nzoth_back_to_sleep_counts_as_simulated`。

### 45. 金色无情的看守：复仇触发两次

- 位置：`bg-sim-core/src/lib.rs`（`AvengeEffect::DamageHighestHealthEnemyByAttack` 增加 `hits`；`apply_season_15_card_rules` 里金色取 2）；`bg-sim-core/src/fight/mod.rs` 的 `trigger_avenge`；`bg-sim-core/src/fight/tests.rs`（上游测试跟着改写法）。
- 之前的行为：`BG37_510` 与 `BG37_510_G` 用同一条规则，金色也只打一次。
- 改动：中文卡面"复仇（4）：对生命值最高的敌方随从造成等同于本随从攻击力的伤害，触发两次"——金色打两次；每一次都重新找当时生命值最高的敌方随从（第一次打死了目标，第二次换下一个；并列时随机）。依据：卡面。两次之间重新选目标、且都在亡语结算之前，后经用户确认（`coverage/rulings.md` 第 13 条）。
- 证据：存档里没有金色看守。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `merciless_warden_hits_the_highest_health_enemy_with_its_attack`（修正前金色那一例失败：只掉 7 点）。

### 46. 金色原型构筑机召唤金色星元自动机

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `resolve_space_summon`（`SpaceSummon::PrototypeAutomaton`）。
- 之前的行为：金色构筑机召唤的也是普通自动机（3/4 起）。
- 改动：中文卡面"每场战斗中，一旦你有空位，召唤一个金色星元自动机，并使其获得本随从的额外关键词"——构筑机是金色时召唤金色自动机（6/8，每个其他自动机 +6/+4）。
- 证据：实战。`20261206-201425_game13.log` 第 10 回合（第 220486 行起）：对手的金色构筑机 `BG37_018_G` 触发后创建的是 `BG_TTN_401_G`（6/8，`PREMIUM` = 1）。这一场实际结果（负）的预测概率 0.883 → 0.961，掉血区间 7–12 → 7–13（实际 7）。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `prototype_builder_summons_an_automaton_with_its_bonus_keywords`（修正前金色那一例失败：召出 3/4）。

### 47. 骨鸡蛋的小鸡是亡灵兼野兽

- 位置：`bg-sim-core/src/rules/minions.rs` 的 `deathrattle`（按牌召唤的那张表）；`bg-sim-core/src/observed/tests.rs`（上游测试 `foul_egg_deathrattle_summons_undead_chicken` 的预期跟着改）。
- 之前的行为：骨鸡蛋（`BG26_RLK_833`）亡语召唤的 3/3 小鸡只算亡灵。
- 改动：卡表里小鸡（Foul Fowl，`BG_RLK_833t`）的种族是亡灵和野兽，所以它也吃野兽类效果：香蕉猛猿把它的攻击力翻倍、哼鸣蜂鸟和深潜巨兽给它加攻、时空扭曲土狼把它的死亡算作野兽死亡等。依据：HearthstoneJSON 卡表的 `races`。
- 证据：存档里骨鸡蛋没有和野兽类效果同场。全部存档输出不变。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `beast_summon_listeners`（修正前第一例失败：香蕉猛猿在场时小鸡仍是 3/3）。

### 48. 时空扭曲变色龙：开战时变成左边随从的复制；覆盖度表不再把没有规则的开战效果算作已实现

- 位置：`bg-sim-core/src/lib.rs`（`StartOfCombatRule::TransformIntoLeftCopy`）；`bg-sim-core/src/rules/minions.rs`（`BG34_Giant_042`/`_G` 的规则）；`bg-sim-core/src/fight/mod.rs` 的 `execute_unit_soc_rule`；`simsidecar/src/bin/bgcoverage.rs`（`opening_missing` 的判定）。
- 之前的行为：变色龙（"战斗开始时：变形成为本随从左边的随从的复制"，金色"金色复制"）没有任何规则；运行时会报 `unsupported`，但覆盖度表因为它的卡牌数据不带 `START_OF_COMBAT` 标签，把它列成了"已实现未核对"。
- 改动：轮到它的开战效果时，紧邻左边有存活随从就整个变成它的复制——当时的攻击力、生命值、关键词、亡语（含附魔授予的）都带上；金色变色龙再把这个复制变成金色（已是金色则不变）。左边没有随从则不变（裁定 5：只看紧邻）。复制出来的随从不再执行它自己的开战效果（变色龙的这一轮已经用掉；没有样本，记入 `questions.md`）。覆盖度表改为：开战效果只要没有规则就判"未实现"，不管卡牌数据有没有那个标签（改后没有别的牌因此改判）。
- 证据：实战。`20261206-124359_game1.log` 第 9 回合（第 172047 行起）：变色龙变成 `BG37_041_G`，随后把左边那只身上的附魔（`BG37_900e` 等）逐个复制过来（`COPIED_FROM_ENTITY_ID`）。这一场原来带 `BG34_Giant_042` 标记、实际结果（负）预测概率 0.993、掉血区间 11–15；改后不带标记，1.000，12–15（实际 15）。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `timewarped_chameleon_becomes_a_copy_of_the_minion_to_its_left`。

### 49. 佩吉·斯特迪伯：每次模拟各自随机选"另一个友方海盗"

- 位置：`bg-sim-core/src/fight/state.rs`（`Board::hand_pick_state`）；`bg-sim-core/src/fight/mod.rs` 的 `trigger_hand_add_listeners`、`fight_impl`。
- 上游行为：卡牌进入手牌时，佩吉（`BG25_032`/`_G`）给哪个海盗 +2/+2 是用"场上已创建的单位数 + 佩吉的序号 + 第几次"取模决定的，不经过随机数，所以同一场战斗的 2 万次模拟里每次都选中同一个海盗。
- 改动：开战时如果场上有这种效果，就从这次模拟的随机数里取一个种子，之后每次选目标都用它（xorshift）；所以多个候选之间各次模拟分布均匀。战斗中途才上场的佩吉（开战时没有种子）仍用上游的算法。依据：卡面"使另一个友方海盗获得+2/+2"没有指定目标，按通则是随机。
- 证据：存档里佩吉在场的场次输出不变（场上候选只有一个，或结果不受影响）。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `cards_added_to_the_hand_buff_pirates`（60 次模拟里两个候选各被选中至少 10 次；修正前总是同一个）。

### 50. 时空扭曲丛林狮王：战斗中施法后加成提升

- 位置：`bg-sim-core/src/lib.rs`（`OnSummonEffect::BuffSummonedTribe` 增加 `improve_attack`、`improve_health`）；`bg-sim-core/src/rules/minions.rs`（狮王取 +3/+2，金色 +6/+4；军火商取 0）；`bg-sim-core/src/fight/mod.rs` 的 `cast_combat_spell`（每次施法把提升记在随从的 `mut_a`/`mut_b` 上）和召唤处（结算时加上）；上游测试 `fight/tests.rs`、`observed/tests.rs` 跟着补字段。
- 之前的行为：狮王给召唤出的野兽的加成整场战斗不变。
- 改动：战斗中每施放一次法术（包括重复施放的每一次），狮王的加成提升一次，只在这场战斗内有效。依据：用户确认（`coverage/rulings.md` 第 12 条）。每次提升的幅度卡面没写，取自 Firestone 模拟器，未确认（`coverage/questions.md` 第 13 条）。
- 证据：存档里狮王没有上过场。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `jungle_king_improves_when_a_spell_is_cast_in_combat`（修正前失败：小鸡 9/8，应为 15/12）。

### 51. 第 5 轮按卡面核对：鲜血勇士、金色魔刃豹的数值

- 位置：`bg-sim-core/src/rules/minions.rs` 的 `deathrattle`（`BG23_017`/`_G`）；`bg-sim-core/src/lib.rs` 的 `apply_season_15_card_rules`（`BG26_800`/`_G`）；上游测试 `fight/tests.rs` 的 `season_15_card_rules_cover_golden_manasaber_effusive_dancer_and_loti` 跟着改预期。
- 之前的行为：鲜血勇士的亡语让鲜血宝石额外 +2/+1（金色 +4/+2）；金色魔刃豹召唤两只 0/2 的豹宝宝。
- 改动：按当前卡面——鲜血勇士"额外获得 +1/+1"（金色 +2/+2）；金色魔刃豹"召唤四只 0/1 并具有嘲讽的豹宝宝"。
- 证据：存档里这三张牌的亡语没有触发过；全部存档输出不变。金色魔刃豹的读法记入 `coverage/questions.md` 第 17 条。
- 测试：`simsidecar/tests/cards_round5_b.rs` 的 `golden_sanguine_champion_improves_blood_gems_by_two_two`、`golden_manasaber_summons_four_cublings`（修正前都失败）。

### 52. 黑暗悖论体：自带的圣盾承受多次伤害才破

- 位置：`bg-sim-core/src/lib.rs`（`Minion::own_shield_hits`；`apply_season_15_card_rules` 里 `BG36_360t4` 取 3、`BG36_360_Gt4` 取 4）；`bg-sim-core/src/fight/state.rs`（建随从时取用）。
- 之前的行为：黑暗悖论体（"圣盾。本随从的圣盾承受 3 次伤害才会破灭"，金色 4 次）没有任何规则，圣盾挨一下就破。
- 改动：开战时带着的圣盾按卡面的次数算。局限：战斗中重新获得的圣盾（包括复生回来的）仍按一次算。
- 证据：存档里黑暗悖论体没有上过场。
- 测试：`simsidecar/tests/cards_round5_a.rs` 的 `dark_paradox_shield_needs_three_hits`、`cards_round5_c.rs` 的 `dark_paradox_golden_shield_takes_four_hits`（修正前都失败）。

### 53. 缝合回收者：召回的是"完全相同的复制"

- 位置：`bg-sim-core/src/fight/mod.rs` 的 `StartOfCombatRule::DestroyAndSaveForDeathrattle`。
- 之前的行为：被消灭的随从存下来的复制只带卡牌自身的关键词，开战前获得的圣盾、嘲讽等和附加的亡语都丢了。
- 改动：复制保留被消灭那一刻的关键词、圣盾次数和附加的亡语。普通版和金色版都受影响。
- 证据：存档里缝合回收者没有上过场。
- 测试：`simsidecar/tests/cards_round5_b.rs` 的 `golden_stitched_salvager_destroys_both_neighbors_and_brings_them_back`（修正前失败：带圣盾的随从回来时没有圣盾）。

### 54. 金色下水道老鼠头目召唤的老鼠是金色

- 位置：`bg-sim-core/src/lib.rs`（`Deathrattle::golden`）；`bg-sim-core/src/fight/mod.rs`（`Spawn::golden`，召唤时设置金色标记）；`bg-sim-core/src/rules/minions.rs` 的 `rats`；上游测试 `tests/duos.rs` 跟着补字段。
- 之前的行为：金色下水道老鼠头目召唤的两只老鼠属性值是金色的（6/4，亡语召唤 4/6 的龟），但不算金色随从。
- 改动：召唤出的老鼠带金色标记（只影响看随从是否金色的效果）。
- 证据：存档里没有金色老鼠头目。
- 测试：`simsidecar/tests/cards_round5_a.rs` 的 `golden_sewer_lord_summons_two_golden_rats`（修正前失败）。

### 55. 双打：取出场上当前的两个阵容

- 位置：`bg-state-engine/src/lib.rs`（`Tracker::capture_table`）；`bg-sim-core/src/observed/mod.rs`（`duo_warband_from_table`）。
- 上游行为：双打的各波战斗（`duos_fights`）在我们的日志上只记得到每回合第一波，认不出队友和换人（上游按四个玩家各有自己的阵容来建模，实际日志里只有本方和占位方两边）。
- 改动：不改上游的识别逻辑，只加两个公开函数：把此刻场上两边的阵容按一场战斗取出来；把其中一边转成双打模拟用的阵容。谁上场、谁和谁一队由 `simsidecar/src/duo.rs` 直接从日志行里读。
- 证据：5 份双打存档，见 `simsidecar/README.md` 里 `duo` 一项的准确度。
- 测试：`simsidecar/src/duo.rs` 与 `src/main.rs` 的单元测试。

### 56. 双打：留在场上的阵容接着原来的攻击顺序打

- 位置：`bg-sim-core/src/lib.rs`（`DuoWarband::next_attacker`）；`bg-sim-core/src/fight/mod.rs`（`DuoCombat::from_scenario`、`DuoCombat::run`）；`bg-sim-core/src/observed/mod.rs` 与上游测试 `tests/duos.rs` 跟着补字段。
- 上游行为：每换一次对阵（一方的队友上场），双方都从最左边的随从重新开始攻击。
- 改动：留在场上的阵容从"轮到的那个随从"接着打，新上场的阵容从最左边开始；局面里可以给一个已经在打的阵容指定轮到谁（`simsidecar/src/duo.rs` 从日志里上一个攻击者算出）。先手仍按随从数量多的一方、相同则随机。
- 证据：8 份双打存档的 173 个上场阶段。留场一方的上一个攻击者还在场的 27 次里，下一个攻击的都是它右边那个（26 次不是最左边）；先手一方随从数多于对方 135 次、相等 37 次、少于 1 次。独立复查（把留场一方在新一段的第一次攻击全算上，142 次）：83 次不在最左边，“接着上一个攻击者右边”对 132 次，“从最左重新开始”只对 52 次。保留意见：“本轮还没攻击过的最左边”这种延续规则与本补丁的规则在样本里分不开（只有 9 次分歧）；先手有 1 个已核实、未解释的反例（1 个随从对 7 个却先手）；数量相同时看不出规律，按随机处理；只有 8 局、同一版本。2026-12-10 恩佐斯一局第 1 回合：留场的两个随从里轮到第二个攻击，实际平局，修正前算成必胜。
- 测试：`tests/duos.rs` 的 `a_board_that_stays_on_continues_its_attack_order_against_the_partner`、`a_board_already_in_the_fight_starts_from_the_attacker_the_scenario_names`；`simsidecar/src/duo.rs` 的 `a_board_that_stays_on_goes_on_from_the_minion_after_its_last_attacker`、`the_attacker_is_read_from_both_forms_of_the_attack_line`。

### 57. 双打：整轮模拟带上手牌，并报告依赖看不到的手牌的卡

- 位置：`bg-sim-core/src/lib.rs`（`DuoWarband::hand`）；`bg-sim-core/src/fight/mod.rs`（`DuoCombat::from_scenario` 装入手牌）；`bg-sim-core/src/observed/mod.rs`（`to_duo_warband` 保留手牌，`has_non_duo_warband_features` 不再把手牌算作丢掉的内容，`duo_warband_from_table` 读手牌并多返回一个"可能不准"的清单）；上游测试 `tests/duos.rs` 跟着补字段。
- 上游行为：双打整轮的局面只带随从、鲜血宝石和亡灵攻击力加成，手牌被丢掉；我们加的 `duo_warband_from_table` 把"不支持"清单丢弃，所以整轮的行从不提示。
- 改动：日志里看得到卡牌的手牌随从带进整轮模拟（从手牌召唤、手牌里的开战时效果，和单场模拟同一套实现）；留在场上的阵容，手牌里的开战时效果算已经触发过。`duo_warband_from_table` 另外返回单场模拟会从快照里报告的不支持效果（需要对手手牌而手牌看不到的卡、日志里没有的计数），由 `simsidecar` 写进整轮那一行的 `unsupported`。神明仍然没有带进整轮模拟，也不报告：存档里一半的行都有神明，这些行并不比其余的更常出错。
- 证据：2026-12-06 一局第 14 回合最后一段，对面场上有泥沼觅食者（BG27_556），手牌里的随从开战后被召出两个一千多身材的复制，我方输了；修正前算成必胜且没有提示。那一刻对面 7 张手牌在日志里都看不到卡牌，所以带上手牌救不了这一例，修正后仍算成必胜，但标了"可能不准"。8 份双打存档里整轮的行有 16 行带上这类标记。
- 测试：`tests/duos.rs` 的 `a_card_in_hand_acts_at_start_of_combat_in_a_duos_round`；`simsidecar/src/main.rs` 的 `a_duos_line_with_odds_for_the_round_leads_with_them_and_keeps_the_first_pairs`。

### 58. 37.2.2 平衡补丁（2026-12-10）：数值、触发条件和目标范围

- 位置：`bg-sim-core/src/rules/minions.rs`、`bg-sim-core/src/rules/spells_enchantments.rs`、`bg-sim-core/src/lib.rs`（`apply_season_15_card_rules`、`has_season_15_combat_rule` 和几个枚举）、`bg-sim-core/src/fight/mod.rs`、`bg-sim-core/src/fight/state.rs`、`bg-sim-core/src/fight/pools.rs`、`bg-sim-core/src/season_15.rs`、`bg-sim-core/src/observed/mod.rs`、`bg-sim-core/src/observed/effects.rs`、`bg-sim-core/data/combat_relevance.tsv`；上游测试 `fight/tests.rs`、`observed/tests.rs` 跟着改成新数值。
- 之前的行为：按 37.2 的卡面。
- 改动（旧值 → 新值，金色都是双倍，另有说明的除外）：
  - 蜂鸟 `BG26_805`：开战时"你的野兽"获得攻击力 → "你的随从"。新增 `StartOfCombatRule::MinionCombatAttackAura`（原 `BeastCombatAttackAura`），场上多一个只在本场战斗有效的全体攻击力加成（`Warband::minion_aura_attack`），之后召唤的随从也有；从第一次攻击的快照起算时，已经加在随从身上的部分不重复加。
  - 直射手 `BG25_016`：进击移除目标的全部额外关键词 → 只移除嘲讽、复生和坚韧。
  - 最后的幸存者 `BG34_320`：+10/+10 → +8/+8；每次提升的幅度同样按 8 计（推断，questions 第 19 条）。
  - 瘟疫行者 `BG34_690`：亡灵 +2 攻击力 → +3。
  - 时空扭曲污鳍 `BG34_Giant_017`：从手牌召唤的随从 +7/+7 → +10/+10。
  - 时空扭曲爵士乐手 `BG34_Giant_306`：鲜血宝石生命值 +2 → +3。
  - 时空扭曲旅行者 `BG34_Giant_605`：复仇（4）→ 复仇（3）。
  - 时空扭曲丛林之王 `BG34_PreMadeChamp_004`：+4/+3 → +4/+4（战斗中每次法术的提升幅度没动）。
  - 时空扭曲食尸鬼 `BG34_Giant_609`：+3/+2 → +4/+3。时空扭曲土狼 `BG34_Giant_581`：+2/+3 → +3/+4。时空扭曲蜥蜴 `BG34_Giant_202`：+4/+3 → +5/+4。
  - 怀疑之影 `BG36_109`：神祇 +4/+5 → +5/+5。时空扭曲佩吉 `BG34_Giant_327`：海盗 +1/+1 → +2/+3。卡雷苟斯 `BGS_041`：龙 +2/+2 → +3/+3。
  - 高德林 `BGS_018`：野兽 +5/+5 → +6/+6，身材 5/5 → 6/6。高德林的祝福 `BG37_320`（时空扭曲高德林和啃笼者在战斗中施放的）：+1/+1 → +2/+2。
  - 潜伏的利维坦 `BG35_602`：每次提升 +2 攻击力 → +3，生命值 8 → 9。
  - 墓穴冲撞者 `BG30_129`：+2/+2 → +3/+2。雷鸣憎恶 `BG30_124`：+2/+2、放不下时 +6/+6 → +3/+3、+9/+9。萨隆邪铁巨像 `BG37_039`：+10/+10 → +12/+12。
  - 使命门槛：地穴爬行者 `BG37_042` 18 个友方随从死亡 → 15；灰雾渗透者 `BG37_863` "受到 20 点伤害" → "造成 15 点伤害"；洛缇 `BG37_324` 造成 60 点伤害 → 40。
  - 裂地元素 `BG37_014`：+2/+2、每个元素再 +2/+2 → +3/+2、每个元素再 +3/+2（每个元素的幅度是推断）。`FriendlyDeathrattle::BuffElementalsByPlayed` 的攻击力和生命值分开；日志里有自身 NUM_1 时攻击力取它、生命值取 NUM_2（没有 NUM_2 时同 NUM_1；questions 第 20 条）。金色的判断改为看卡牌编号，不再按数值大小猜。
  - 时空扭曲转化者 `BG37_Giant_528`：神祇 +4/+4、每弃一张再 +4/+4 → +3/+3（每张的幅度是推断，questions 第 21 条）。
  - 被缚的暗影 `BG37_876`：亡灵 +2 攻击力 → +3。
  - 时空扭曲恩佐斯的子嗣 `BG37_Giant_531`：亡语把最大攻击力和生命值给神祇 → 只给攻击力（`GiveMaxStatsToDeity` 改名 `GiveMaxAttackToDeity`）。
  - 时空扭曲士兵 `BG37_Giant_521`：卡面加了"在战斗外"，战斗中的规则移除，`combat_relevance.tsv` 改为无战斗效果。
  - 时空扭曲啃笼者 `BG37_Giant_303`：其他友方野兽攻击时施放高德林的祝福 → 复仇（3）施放（新增 `AvengeEffect::CastGoldrinnBlessing`）。
  - 虚空地卜师 `BG37_034`：鲜血宝石给全部友方随从 → 只给其他友方随从（新增 `OnBonusKeywordGainedEffect::PlayOtherMinionsBloodGems`）。
  - 先祖机械体 `BG_TTN_401`：每个其他机械体 +3/+2 → +4/+2（三处：召唤时、同场提升、饰品带来的那一份）。
  - 邪恶仪式 `BG37_900e`：亡语召唤两只 1/1 骷髅 → 一只。
  - 魔网浮灵 `BG35_881` 回归卡池：补上战吼（被战斗中的效果触发时得一张牌，亡语原来就有），`combat_relevance.tsv` 改为有战斗效果；`season_15.rs` 的移出名单去掉它和空气球手 `BG36_181`，加进回归名单。洛缇和灰雾渗透者在 `combat_relevance.tsv` 里原来标成"只在酒馆生效"，规则其实一直在，一并改为有战斗效果。
  - `season_15.rs` 的基础数值：冲浪希尔瓦 `BG32_235` 3 级 2/4 → 3/5，魔鬼干扰者 `BG36_762` 5/8 → 4/8，巨怪金刚鹦鹉 `BGS_078` 3 级 → 4 级，时空扭曲高德林的费用 1 → 2，高德林和利维坦见上。
  - `fight/pools.rs`（随机召唤用的池）：13 张改动牌的等级和身材同步（`BG20_101` 2/5、`BG26_805` 1/3、`BG32_235` 3 级 3/5、`BG32_336` 3 级 3/3、`BG32_873` 8/8、`BG33_823` 6/10、`BG34_320` 8/8、`BG34_690` 6/3、`BG34_856` 3/1、`BG36_109` 10/10、`BG36_116` 2/1、`BG36_762` 4/8、`BGS_018` 6 级 6/6）。池里的名单本身仍是上游 37.2 之前的，没有按轮换增删。
- 没有按版本号区分：`is_season_15_build` 比较的是"不小于 258741"，37.2.2 的版本号仍然成立；37.2.0 的旧存档现在也按新数值模拟。
- 证据：补丁后的 enUS 卡牌数据（卡面文字和身材）。没有补丁后的对局存档；上面标了"推断"的三处幅度没有来源可查。
- 测试：`simsidecar/tests/cards_patch_37_2_2.rs`（15 条，按卡牌编号）；`tests/cards_round3.rs`、`cards_round4.rs`、`cards_round4_mid.rs`、`cards_round5_a.rs`、`cards_round5_b.rs`、`cards_round5_c.rs` 里涉及这些牌的断言改成新数值，其中三条原来靠啃笼者"野兽攻击时施放祝福"来施放法术的测试，改用时空扭曲高德林的亡语施放；测试用的卡牌表 `tests/fixtures/pool_cards.json` 按补丁后的数据重新生成。`tests/cinder_patches.rs` 的 `every_titus_repeat_of_a_deathrattle_feeds_thundering_abomination_on_a_full_board` 重现的是补丁前一场实战的数值（338/330），雷鸣憎恶改值后不再通过，没有改它。

### 59. 霜狼狂热、雷矛之力在第 7 回合才解锁

- 位置：`bg-sim-core/src/rules/hero_powers.rs`（`unlock_ready` 多收一个回合数，新增 `combat_round`、`UNLOCK_TURN`；`apply_combat_effects` 多收快照里的游戏实体）；`bg-sim-core/src/observed/effects.rs`（`combat_effects` 把游戏实体传下去）；`bg-sim-core/src/observed/mod.rs`（`apply_side_snapshot_common` 多收回合数，三处调用跟着传，其中一处在双打的 `duo_warband_from_table` 里）。
- 上游行为：德雷克塔尔的霜狼狂热（`BG22_HERO_002p`）和范达尔的雷矛之力（`BG22_HERO_003p`）"每场战斗有空位时召唤攻击力/生命值最高的随从的复制（第 7 回合解锁）"。上游用技能实体的标签判断是否解锁（`BACON_HERO_POWER_ACTIVATED`、`TAG_SCRIPT_DATA_NUM_1`、`_NUM_2`）。实际日志里这些标签从第 1 回合起就是"已解锁"的样子（`NUM_1` 为 1、`ACTIVATED` 为 1），解锁前后完全相同，所以模拟从第 1 回合起每场都召唤复制。
- 改动：快照里有游戏实体的 `TURN` 时，换算成酒馆回合（两个 `TURN` 一回合），小于 7 就不挂这个开战效果，也不排进"有空位再召唤"的队列；读不到回合时仍按标签判断。
- 证据：`20261211-223904_game6.log` 第 2 回合，对手德雷克塔尔 1/3 对本方 2/1 圣盾风怒：实战没有召唤复制，平局；修正前模拟召唤一个 1/3 的复制，算成必负（实际结果的预测概率 0%），修正后平 100%。同一局第 9 回合（技能战斗副本的标签与第 2 回合逐项相同）实战触发了。全部存档里有 12 份出现过这两个技能，其中：`20261206-162217_game9.log` 每回合都有雷矛之力的战斗副本，第 1–6 回合没有触发块，第 7、8、10–16 回合各触发一次；`20261206-170050_game10.log` 第 3、6 回合不触发，第 9 回合触发。没有见到第 7 回合之前触发的例子。这是 37.2.2 之前就有的错，不是补丁带来的。
- 测试：`simsidecar/tests/solo_review_1211.rs` 的 `frostwolf_fervor_and_stormpike_strength_do_nothing_before_turn_7`（修正前失败）。

### 60. 一个随从身上的亡语不再只留 12 条

- 位置：`bg-sim-core/src/fight/state.rs`（`Unit::from_minion_compiled` 登记亡语的循环，`Board::push_unit_dr`、`unit_dr_at`，新增 `unit_dr_run` 和三个 `DR_RUN_*` 常量）；`bg-sim-core/src/fight/mod.rs`（`trigger_unit_deathrattles` 的亡语循环；两处把亡语抄给别的随从的地方跟着按条数抄）。
- 上游行为：每个随从最多存 12 条亡语（自身 2 条加溢出表 10 条，`MAX_UNIT_DEATHRATTLES`），多出来的在建局面时被 `.take(12)` 悄悄丢掉，也不报告。邪恶仪式（`BG37_900e`）一类附魔可以在一个随从身上叠几十条：全部存档里最多 43 条（`20261209-005203_game1.log` 第 13 回合），超过 12 条的有 19 场。
- 改动：同一个随从身上内容相同的亡语共用一个编号；溢出表里的一格改成"编号（低 10 位）加连续重复的条数（高 6 位，最多 64 条）"，连续相同的亡语只占一格，触发时按条数逐条结算（每条照样各自乘提图斯的倍数、各自消耗一次 Deathly Phylactery 的次数）。`Unit` 和 `FightState` 的大小不变。还装不下的情况（12 格都是互不相同的亡语，或编号超过 1023）仍然丢弃，和以前一样。
- 证据：`20261211-225957_game7.log` 第 13 回合。本方时空扭曲护植绿龙、带 28 个邪恶仪式的血色骷髅、金色提图斯、时空扭曲食尸鬼、雷鸣憎恶，满场。护植绿龙进击触发骷髅的 29 条亡语各 3 次：实战里食尸鬼触发 87 次，全场每个随从 +348/+261（例如巴琳达 926/698 → 1274/959），憎恶 970/905 → 2074/1922。修正前模拟只结算 12 条，每个随从 +144/+108，预测"赢时打 14–25"，实际 34（上限）；修正后模拟的全场身材与实战逐值一致，区间 23–34。同一局第 14、15 回合（33、37 条）的区间从 33–36、20–29 变为 35–36、20–30（实际 35、30）。
- 测试：`simsidecar/tests/solo_review_1211.rs` 的 `every_one_of_dozens_of_deathrattles_on_one_minion_triggers`、`runs_of_deathrattles_keep_their_number_whatever_it_is`（修正前失败）。

### 61. 宠物的触发块不算开战时效果

- 位置：`bg-state-engine/src/lib.rs`（`Tracker::is_system_source`）；`simsidecar/src/main.rs` 的 `start_of_combat_block` 同样不把宠物算进去。
- 上游行为：开战前局面在 `STEP=MAIN_START` 之后第一个"非系统来源"的块开始时取。系统来源只认游戏实体、玩家、鲍勃、占位玩家和没有卡牌的实体。酒馆宠物（`CARDTYPE=PET`、`ZONE=COSMETIC`，卡牌编号 `PET_*`）会对战斗做出反应，有自己的 TRIGGER 块，被当成了开战时效果。多数战斗里宠物的块排在双方阵容摆好之后，没有影响；但有的战斗 `MAIN_START` 先于对手阵容的复制出现，宠物的块紧随其后，局面就取在对手阵容还没摆上来的时候。
- 改动：`CARDTYPE=PET` 或 `ZONE=COSMETIC` 的实体算系统来源。
- 证据：`20261211-223904_game6.log` 第 1 回合：取到的开战前局面是本方 1 个随从对 0 个、对手英雄缺失，模拟报"hero Tavern Tiers are missing"，这一场没有胜率。修正后局面是 1 对 1，预测胜 100%、打 2，实战胜、打 2。11 份单排存档其余各场的结果不变。
- 测试：`simsidecar/tests/solo_review_1211.rs` 的 `a_pets_block_does_not_fix_the_start_before_the_opposing_board_is_laid_out`（修正前失败）；`simsidecar/src/main.rs` 的 `start_of_combat_blocks_are_those_of_card_entities_other_than_the_shop`。

### 62. 双打：留在场上的一方，第二条开战时规则也不再重跑

- 位置：`bg-sim-core/src/observed/mod.rs`（`to_duo_warband`，`clear_soc` 分支）。
- 之前的行为（第 57 条前后我们自己的代码）：留在场上的一方开战时效果已经结算过，取阵容时清掉 `start_of_combat` 和 `start_of_combat_rule`，却漏了 `extra_start_of_combat_rule`，带两条开战时规则的随从在队友上场后被再结算一次。
- 改动：同一处把 `extra_start_of_combat_rule` 也清掉。
- 证据：`20261212-004244_game10.log` 第 13 回合最后一段，对手留场的 `BG35_883_G` 4503/3014 被再乘 3 成 13509/9042；`20261211-233939_game8.log` 第 9 回合最后一段，本方留场的 `BG37_888` 90/30 被再翻倍成 180/30（这一行的胜率修正前后相同）。修正后前一行从负 100% 变成胜 9%、平 10%、负 81%（实战负）。
- 测试：没有单独的单元测试；上面两行是用存档重放核对的。


### 63. 重连后对局实体只带伤害上限的数值、不带开关时，按"不设上限"处理

- 位置：`bg-state-engine/src/lib.rs`（新增 `Entity::combat_damage_cap`，两处取伤害上限的地方改用它）。
- 上游行为：伤害上限要 `BACON_COMBAT_DAMAGE_CAP_ENABLED` 写过才算数，没写过就当作日志里缺这一项，这一场不模拟（"The damage cap is missing from the log."）。
- 问题：剩 4 人以下时服务器把开关改成 0。此后每次重连，日志重写的对局实体只列非零的标签，于是有上限的数值（15）、没有开关这一行，之后每一场战斗都没有胜率，直到这一局结束。拔线一次就会触发。
- 改动：对局实体带了上限数值而开关从没写过，按开关为 0（不设上限）处理。新开一局时数值和开关是紧挨着的两条 TAG_CHANGE，中间没有战斗，不受影响。
- 证据：`20261213-225917_game2.log` 第 13 到 15 回合、`20261213-233144_game3.log` 第 13 到 16 回合，修正前都不出结果；修正后都有结果，实际伤害 19、30 也超过 15，和不设上限一致。
- 测试：`bg-state-engine/tests/replay.rs` 的 `a_game_entity_written_with_a_cap_and_no_switch_is_uncapped`（修正前失败）。

### 64. 聚集的奴隶主的使命在战斗中也能完成

- 位置：`bg-sim-core/src/lib.rs`（`BG37_400`、`BG37_400_G` 的战斗使命，新增 `CombatMissionEvent::WarbandFilled`、`CombatMissionReward::BuffWarband`）；`bg-sim-core/src/fight/mod.rs`（`Board::insert` 末尾、`advance_mission`）；`bg-sim-core/src/observed/effects.rs`（`warband_mission_done`）；`bg-sim-core/data/combat_relevance.tsv` 两行改为有战斗效果。
- 上游行为：聚集的奴隶主"使命：填满你的战队，即可使你的随从永久获得 +2/+1"被当成只在招募阶段有用，战斗里什么也不做，也不报告。
- 改动：战斗中的召唤使战队达到 7 个随从时，使命未完成的奴隶主使所有存活的友方随从（包括自己和刚召唤的）获得 +2/+1，金色 +4/+2，每场一次。是否已完成看它自己的 `TAG_SCRIPT_DATA_NUM_1`：1 是未完成，0 或没有这一项是已完成。实战里加成在同一批亡语召唤完之后才结算，这里在第 7 个随从上场时立即结算；战队已满，同一批里不会再有新随从上场。
- 证据：`20261216-010454_game1.log` 第 5 回合，对手的魔刃豹死亡召唤两只豹宝宝填满 7 格，7 个随从各 +2/+1。修正前预测必胜、打 9 到 10，修正后胜 68%、打 6，实战胜、打 6。存档里奴隶主开战时在场 74 次：31 次战队已有 7 个，标签都是 0，都没有触发；42 次未满且战斗中没到过 7 个，标签都是 1，都没有触发；剩下 1 次就是这一场。
- 未核对：金色的数值和"没有这一项算已完成"只按卡面和日志写法，没有实战样本。
- 测试：`simsidecar/tests/solo_review_1216.rs` 的 `patron_gatherer_buffs_the_warband_when_a_summon_fills_it_in_combat`。

### 65. 瓦托格尔女王的蜡油战队按日志里的当前数值增益

- 位置：`bg-sim-core/src/rules/hero_powers.rs`（`WAX_WARBAND` 分支）。
- 上游行为：开战时"使每个类型的各一个友方随从获得 +1/+1"固定按 +1/+1 算，没有管卡面上"在你花掉 10 枚铸币后提升"。
- 改动：增益数值取英雄技能的 `TAG_SCRIPT_DATA_NUM_3`，没有这一项或不大于 0 时仍按 +1/+1。
- 证据：2026-12-18 05:32 的实战（当时的 Power.log），对手技能的战斗副本 `NUM_3` 为 3，开战时两个随从各挂上 `TB_BaconShop_HP_037te2`（`NUM_1` 为 3），实际各 +3/+3。修正前模拟只给 +1/+1。
- 未核对：只有这一个样本；`NUM_3` 在别的数值下是否也等于增益，没有实战核对。
- 测试：`simsidecar/tests/solo_review_1218.rs` 的 `wax_warband_gives_the_size_the_log_shows`（修正前失败）。
