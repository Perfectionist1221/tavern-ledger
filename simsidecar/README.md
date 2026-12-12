# bgsim：战斗胜率旁路程序

bgpanel 的浮层在酒馆战棋战斗期间显示胜、平、负的概率，数字由这个独立的小程序算出。它从标准输入读炉石的 Power.log 原始行，交给开源项目 [cinder-hs](https://github.com/megusto0/cinder-hs) 的日志引擎；每场战斗被记录下来时，用 cinder 的模拟器从开战前的局面把这场战斗模拟 20000 次，把结果写成一行 JSON 输出到标准输出。

## 许可证

本目录的代码链接了 cinder-hs 的 `bg-card-db`、`bg-state-engine`、`bg-sim-core` 三个库，cinder-hs 以 GPL-3.0 授权，所以本程序同样以 **GPL-3.0** 授权，全文见 [LICENSE](LICENSE)。

bgpanel 的 Python 代码不导入、不内嵌、不复制 cinder 的任何代码，只把它当作一个子进程，通过标准输入输出交换文本。cinder 的这三个库以带补丁的源码副本放在 `vendor/cinder-hs/` 下（附上游 LICENSE），它们只在 `simsidecar/` 内使用，bgpanel 的 Python 不得引用。如果将来分发编译好的 `bgsim`，必须同时提供本目录（含 `vendor/`）的完整源码，并附上 GPL-3.0 全文。

## 依赖的 cinder-hs 版本

`Cargo.toml` 以 path 依赖使用 `vendor/cinder-hs/` 下的副本：它取自上游提交 `f43b1499d2f421c34e0d45a49f8be2d524e5d130`（2026-12-06），再加上我们自己的修正。每处修正的内容、原因和存档证据，以及怎样和上游逐文件对照、怎样升级，都写在 [vendor/cinder-hs/PATCHES.md](vendor/cinder-hs/PATCHES.md)。仓库里收入副本的第一个提交与上游逐字相同，之后每处修正单独提交。程序用到了 cinder 的内部接口（`Tracker`、`Combat`、`observed::estimate_from_start`），升级提交后可能要小改代码；升级后应在存档的对局日志上重跑一遍，和旧结果对比。对手手牌：日志里对手手牌带卡牌编号（先以带 CardID 的 FULL_ENTITY 出现，再 HIDE_ENTITY 移入手牌）。按用户 2026-12-07 的决定，模拟器可以使用这些身份（`start_position` 原样交出战斗，测试 `the_identity_of_the_opponents_hand_reaches_the_simulator_unchanged` 守住这一点），这样"从手牌召唤"一类效果（Diremuck Forager、Sneed's New Shredder 等）才能算对。放开的只是模拟的输入：面板任何地方都不显示对手手牌的牌名，赔率行里也没有列出对手手牌的字段；`unsupported` 里的卡牌编号只标记场上效果，不是在展示手牌。日志确实没给身份的手牌（编号为空）照旧当作未知，相应效果照旧列入 `unsupported`。

历史：在此之前，项目底线是"只用屏幕上看得到的信息"，`start_position` 会抹掉对手手牌的身份、只留张数（卡牌、它们的附魔、扁平实体列表里的手牌条目都抹）。代价是上述从手牌召唤的效果被省略，晚期胜率和"赢时打"系统性偏高（见 `.superpowers/sdd/2026-12-03-bg-panel-m0-m1/sim-miss-diagnosis.md` 第 10 节）。

## 构建

需要 Rust 工具链（rustup 安装的 stable 即可，cinder 要求 Rust 1.88 以上）：

```sh
bash simsidecar/build.sh
```

脚本先在 PATH 里找 cargo，找不到再看 `~/.cargo/bin/cargo`，然后执行 `cargo build --release`，产物是 `simsidecar/target/release/bgsim`。cinder 已在 `vendor/` 里，第一次构建只需下载它依赖的第三方库，需要几分钟。

bgpanel 启动时发现这个文件存在就会自动启动它；不存在时只是不显示胜率，其余功能照常。测试：在 `simsidecar/` 下运行 `cargo test --release`（只跑 bgsim 的测试，其中包括针对我们那些 cinder 修正的回归测试）；加上 `--workspace` 会连同 cinder 自带的测试一起跑。

## 卡池覆盖度与校验工具

- `python3 -I coverage/build_pool.py`：从本机卡表、Firestone 本版卡牌与英雄统计、存档里出现过的卡牌编号生成本赛季卡池清单 `coverage/pool.json`。
- `cargo run --release --bin bgcoverage`：按 cinder 的逐卡支持表、`coverage/verified.tsv`（实战核对记录）、`coverage/checked.tsv`（对照卡面核对并有单元测试、没有实战样本的记录）和 `coverage/counters.md`（隐藏计数的可得性）生成 `coverage/COVERAGE.md`，每张牌一行：已实现并核对（只指实战）、已实现、按卡面核对、已实现未核对、部分实现、未实现、无战斗效果，附依据。
- `python3 -I coverage/build_popularity.py`：生成 `coverage/popularity.tsv`（有战斗规则的随从按本版打出次数排序，附中文名和核对状态，决定核对的先后），并按 `tests/cards_round4*.rs` 里用到的卡牌编号刷新 `coverage/checked.tsv`。先跑它、再跑 `bgcoverage`、再跑它一次。
- `python3 -I coverage/build_test_cards.py`：把卡池里每张牌的卡表行（不含卡面文字）写到 `tests/fixtures/pool_cards.json`，供 `tests/common` 按卡牌编号搭建战斗；卡池变了以后重新生成。
- `target/release/bgcheck --cards <cards_enUS.json> <日志>...`：用同目录的 `bgsim` 重放存档，逐场打印预测胜/平/负、实际结果（取自日志引擎记下的结尾英雄攻击伤害）、实际结果的预测概率、伤害区间与实际伤害、是否带标记，以及不一致的线索（实际结果概率低于 5%、实际伤害偏离区间 3 点以上、模拟里该方从未获胜、对手是残影）；最后按有无标记、回合段汇总。只输出卡牌编号，不输出玩家昵称。
- `python3 -I coverage/verify_from_logs.py <bgcheck 的输出> <日志>...`：结果级核对。列出在"无标记、实际结果的预测概率 ≥ 50%、实际伤害在预测区间内"的场次里实战真的触发过（亡语、进击、开战、触发、复生等触发块）、而 `COVERAGE.md` 里还是"已实现未核对"的牌，输出可以追加到 `coverage/verified.tsv`。这只说明带着这张牌效果的战斗与模拟一致，不是逐值对照；证据里注明"结果级核对（未逐值）"。
- `cd ../bgpanel && python3 -m bgpanel.cardwatch`：列出 `coverage/card_snapshot.json`（核对时的卡面、身材、等级）和当前卡牌数据不一致的牌，附新旧卡面。复核并改好规则和测试后，用 `--accept <编号>...` 或 `--accept-all` 把快照更新为当前卡面；卡池重建后用 `--init` 重新记一份。bgpanel 启动时做同样的比对，并给含这些牌的战斗打上“可能不准”。
- `target/release/bgtrace --cards <cards_enUS.json> <日志> <回合> [模拟次数] [起始编号]`：诊断用。按 bgsim 的方式重放存档，打印该回合开战前 cinder 构造的局面（双方场面、手牌和挂上的规则，省略默认值）、cinder 报告的 unsupported，以及几次模拟的逐步过程。只有卡牌编号、卡名和数字，没有玩家昵称。

## 卡表

cinder 有少数规则按英文卡名判断，所以要给它英文卡表（HearthstoneJSON 的 enUS `cards.json`）。bgpanel 启动时会把它下载到 `~/Library/Application Support/bgpanel/cards_enUS.json` 并传给本程序。

## 命令行

```
bgsim --cards <enUS cards.json 的路径> [--sims 20000] [--time-limit-ms 1500] [--trace]
```

- `--sims`：每场战斗的模拟次数，1 到 1000000，默认 20000。
- `--time-limit-ms`：每场战斗模拟的时间上限（毫秒），默认 1500；到时按已完成的次数输出。
- `--trace`：诊断用，每输出一条赔率就向标准错误写一行计时（开战行之后过了多久、日志时间差、模拟耗时）。

## 协议

输入：标准输入逐行读入 Power.log 的原始行，原样交给 cinder 的日志引擎。读到文件结束就退出，退出码 0。

以 NUL 字节（`\0`）开头的行是控制行，Power.log 的行不会以它开头。控制行不交给日志引擎，也不计入行号：

- `\0sim off`：之后记录下来的战斗只读入、不模拟，也不输出赔率。bgpanel 补读旧日志时用它，免得把时间花在早已结束的战斗上。
- `\0sim on`：恢复模拟（启动时默认是开）。
- `\0skip N`：发送方已经数过、但没有发过来的 N 行日志（重启或队列溢出时丢掉的行），行号直接加 N，使双方的行号保持一致。
- 其他控制行：向标准错误写一行说明后忽略。

输出：标准输出每行一个 JSON 对象，写完立即刷新。

启动成功后先写一行：

```json
{"type":"ready","sims":20000,"cinder":"f43b1499"}
```

每场战斗写一行（双打见下面的 `duo`）：

```json
{"type":"odds","turn":7,"opponent_player_id":3,
 "win":0.6213,"tie":0.0417,"loss":0.3370,
 "sims":20000,"elapsed_ms":93,"line":138289,
 "unsupported":["BG37_123"],"minions":["BG37_123","BG26_800"],"approx":true,
 "damage_dealt":{"mean":8.4,"min":2,"max":19,"p10":3,"p90":12},
 "damage_taken":{"mean":5.1,"min":2,"max":14,"p10":2,"p90":9},
 "lethal_dealt":0.0,"lethal_taken":0.012}
```

- `turn`：酒馆战棋回合数，等于 GameEntity 的 `TURN` 加 1 再整除 2，与 bgpanel 快照里的 `turn` 同一口径。
- `opponent_player_id`：对手的玩家编号（与 bgpanel 的 `player_id` 相同）；日志里取不到时省略。
- `win`、`tie`、`loss`：本地玩家视角的概率，保留四位小数，用最大余数法分配，三者之和恰好为 1。
- `sims`：实际完成的模拟次数。cinder 判定结果完全确定（没有任何随机因素）时只模拟 1 次，这时 `sims` 为 1；达到时间上限时是已完成的次数。
- `elapsed_ms`：这场战斗模拟所用的毫秒数。
- `line`：记录下这场战斗的那一行日志的行号（从 1 开始，不算控制行，加上 `skip` 的行数）。bgpanel 用它判断赔率属于哪一局：行号早于当前这局 `CREATE_GAME` 行的赔率一律不用。
- `approx`：开战前局面可能不准时为 `true`，否则省略。三种情况：开战时效果在第一次攻击之前结算过，而开战前快照里的阵容和第一次攻击时完全相同（cinder 可能直到第一次攻击才补记快照，这时开战时效果已经算进阵容，模拟器会再算一遍；日志的时间戳分不出这两种情况，所以保守地标出）；cinder 把第一次攻击之前揭示的隐藏实体补进了快照；cinder 报告了没有卡牌编号的不支持效果。
- `unsupported`：cinder 报告为不支持或近似处理的卡牌编号（去重），没有则为空数组。没有卡牌编号的不支持效果不在列表里，改为设置 `approx`。另外，本程序会按 cinder 自带的逐卡支持表（`bg_sim_core::support`）检查双方开战时的场上随从，把下面几类随从也补进列表：效果缺失或只实现了一部分的、表里没有收录的（新卡），以及开战时效果没有实现的。这是兜底，因为 cinder 自己的覆盖检查会漏掉一些。目标是本赛季卡池全覆盖（进度见 `coverage/COVERAGE.md`），届时 `unsupported` 只留给日志里确实没有信息的情况。
- `duo`：双打时为 `true`，否则省略。双打没有 `damage_*` 和 `lethal_*`，另有下面几项：
  - `scope`：`"round"` 时 `win`、`tie`、`loss` 是整轮的胜负（估算，见下）；`"front"` 时只是首发对决，即双方先上场的两个阵容谁先被打光（后手的阵容一次都没见过时只能给这个）。
  - `stage`（仅 `round`）：这一行是这场战斗第几个布阵窗口算出来的。1 是开战时；每有人换上来一次加 1，这时用场上的实际阵容（留在场上的一方是残余阵容）重算并再写一行。一场战斗因此可以有多行，`turn` 相同。日志比动画早，bgpanel 只显示画面上已经播到的窗口的那一行。
  - `reserve_age_own`、`reserve_age_opp`（仅 `round`）：己方、对方还没上场的后手用的是几回合前的阵容（0 是本回合的，只可能是本地玩家自己）；那一方没有后手可上时省略。旧阵容按这一对玩家最近的成长速度放大（每回合的倍率取场上那位这次和上次见到时攻击力加生命值总和之比，不缩小，最多四倍）。
  - `front`（仅 `round` 且 `stage` 为 1）：首发对决的 `win`、`tie`、`loss`。
  - 首发一方没有随从时（队友在第一次攻击之前就上场了）不写首发对决。
  - 准确度（5 份双打存档，70 个回合，实际结果的预测概率不低于一半算对）：开战时的整轮估算 55 个回合里对 38 个（69%），同样这些回合只看首发对决是 55%；每回合最后一行（后手都上场或一方打完）69 个回合里对 64 个（93%）。开战估算偏乐观的情况多，因为对手后手的阵容通常是三回合前的。
  - 整轮模拟用 cinder 的 `simulate_duos`，带随从、日志里看得到的手牌随从、鲜血宝石和亡灵攻击力加成，不带英雄技能、饰品和神明。整轮的行里 `unsupported` 是这一轮自己的清单（需要对手手牌而手牌看不到的卡等），不是首发对决的。
  - 有把握的预测有多可靠（8 份双打存档，约 100 个回合，胜或负的概率不低于 95% 的行；手牌改动之前统计）：阵容都已上场、确实还要打的最后一段 51 行里对 49 行；开战时的整轮估算 40 行里对 32 行；首发对决对它自己的结果 69 行里对 67 行，但拿来当整轮结果只对 47 行。所以 bgpanel 不把首发对决显示成整轮的胜率，对方后手的阵容旧了两回合以上的估算标"可能不准"。
- `minions`：双方开战前场上随从的卡牌编号（去重，按场上顺序，先本方后对手；不含手牌）。bgpanel 用它判断这场战斗里有没有卡面在核对后改过的牌。
- `damage_dealt`：模拟里获胜的那些次中，对对手造成的伤害的平均值（一位小数）、最小值 `min`、最大值 `max`，以及第 10 和第 90 百分位 `p10`、`p90`（整数；`p10`–`p90` 这个区间按定义在两头各漏掉一成的模拟，实际伤害落在区间外、但在 `min`–`max` 之内是正常的）；没有获胜的模拟时整个键省略。`damage_taken` 同理，指失败的那些次里自己受到的伤害。百分位按次数加权、用最近秩法：把这一侧每次模拟的伤害按升序排开，第 p 百分位是第 ceil(p × n / 100) 个，n 为这一侧的次数。bgpanel 只接受 0 到 999 的整数且 `p10` 不大于 `p90` 的区间，否则去掉这两个子键、保留其余。
- `lethal_dealt`、`lethal_taken`：斩杀对手、被对手斩杀的概率（占全部完成次数），只在开战前局面里记有对应英雄生命值时给出。

### 只用开战前的局面

cinder 在战斗步骤开始、任何开战时效果结算之前，把双方局面记成一个"开战前快照"（`Combat.start`），但它只在这场战斗的第一次攻击时才把整场战斗交出来。本程序在这一刻立即调用 `observed::estimate_from_start`，它只读开战前快照：先手方随机决定，开战时效果由模拟器自己结算，不看第一次攻击以后的任何日志，也不看战斗结果。每场战斗只输出一次。

说明：

- 输出时刻是第一次攻击出现在日志里的时刻。在用户的真实对局里，战斗步骤的 `MAIN_START` 一行和第一次攻击大多是同一个时间戳，比回合切到战斗的那一行晚约 0.3 到 2.3 秒（日志时间）；加上模拟本身 0 到 0.9 秒。战斗动画远比这长，所以赔率在战斗画面中途就能显示。
- cinder 在交出战斗之前，会把开战后到第一次攻击之间被揭示的隐藏实体（例如手牌）补进开战前快照。这只发生在开战时效果阶段，攻击开始以后的揭示不会进入结果；发生时赔率带 `approx`。

### 出错

- 单行处理出错（包括 cinder 内部出错）不会退出，只向标准错误写一行说明后继续。
- 某场战斗无法模拟（例如日志里缺少伤害上限或开战前快照）时，向标准错误写一行说明，不输出这场的赔率。
- 卡表读不到或无法解析是致命错误：向标准错误写中文说明，以退出码 1 退出。命令行参数不对时以退出码 2 退出。
