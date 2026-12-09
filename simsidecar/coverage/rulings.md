# 用户确认的规则

卡面没有写明、由用户（资深玩家）亲自确认的规则。模拟器按这里实现；每条都有回归测试（`simsidecar/tests/cards_round2.rs` 与 `cards_round3.rs`，测试名以 `ruling_` 开头）。新的待确认问题见 `questions.md`。

## 1. 木乃伊化只给没有复生的亡灵（2026-12-07）

- 规则原意：木乃伊工匠（Mummifier，`BG28_309`/`_G`）亡语"使一个不同的友方亡灵获得复生"，只在**还没有复生**的友方亡灵里选，也不选它自己；没有符合条件的目标就没有效果。金色选两个不同的目标。
- 影响到的牌：`BG28_309`、`BG28_309_G`（cinder 里唯一授予复生的 `FriendlyDeathrattle::GrantKeyword`）。
- 代码位置：`vendor/cinder-hs/bg-sim-core/src/fight/mod.rs` 的 `friendly_deathrattle`，`GrantKeyword` 分支（PATCHES #2 排除自身，#27 排除已有复生的）。
- 测试：`ruling_1_mummifier_only_gives_reborn_to_undead_without_it`。

## 2. 满场时放不下的召唤（2026-12-07）

- 规则原意（用户原话）：场面已满（7 个随从）时，亡语等效果召唤的随从不会被召唤出来，而是"放不下"；这会触发卡面写明"放不下"的那类效果（如雷鸣憎恶的 +6/+6）。
- **推论（用户原话没有直接说，按协调者的理解实现）**：卡面没有"放不下"字样的普通"每当你召唤……"效果，在满场放不下时不触发。
- 核对结果：cinder 的 `Board::insert` 在满场时只走"放不下"分支（雷鸣憎恶的 `BuffSelfOnUndeadSummon` 溢出部分、`OnExcessSummonEffect`（Catacomb Crasher、Saronite Colossus）、饰品的溢出增益），然后返回、不插入，也不触发任何 `on_summon` 监听；本轮新增的召唤类效果（Arms Dealer、Ride-or-Die 光环、Carrier 的拦截机、Kangor's Apprentice、Scourfin、Zergling）都经由 `insert`，同样遵守。从手牌召唤的效果在满场时先检查空位，不会先把牌拿出手牌。与规则一致，代码没有改。
- 代码位置：`vendor/cinder-hs/bg-sim-core/src/fight/mod.rs` 的 `insert` 开头的满场分支；PATCHES #1（满场时重复亡语照样结算、照样喂"放不下"效果）。
- 测试：`ruling_2_a_summon_that_does_not_fit_triggers_only_no_room_effects`（满场时亡语召唤两个，只进场一个，"召唤后"监听只触发一次）；PATCHES #1 的 `every_titus_repeat_of_a_deathrattle_feeds_thundering_abomination_on_a_full_board`。

## 3. 从手牌召唤的牌在本场战斗中被锁住（2026-12-07）

- 规则原意：从手牌召唤随从的效果（斯尼德的新伐木机"召唤手牌中生命值最高的随从"、Diremuck Forager、Bassgill 等）召唤出的那张手牌在本场战斗中被"锁住"，所以同一效果再次触发（提图斯等）时召唤的是第二高的那张；手牌耗尽则无效果。战斗结束后一切恢复（那张牌回到手上），除非有明确"保留战斗中增益"的效果。
- 核对结果：cinder 的所有从手牌召唤（`take_hand_for_summon`：伐木机/Bassgill 的 `SummonHighestHealthFromHand`、Diremuck 的空位召唤、Deathly Striker、Choral 之外的开战召唤、本轮的 Scourfin）都把牌从模拟的手牌里移走，再次触发时从剩下的牌里选，手牌为空就停止；模拟只覆盖一场战斗，战斗后的恢复不在模拟范围内。好斗的斥候"在手牌中时召唤复制"不移走手牌，与实战一致。与规则一致，代码没有改。
- 2026-12-07 第 3 轮更新（PATCHES #37）：被召唤的牌不再从模拟的手牌里拿走，而是留在手里并锁住——不会再被任何"从手牌召唤"的效果选中（所以"再次触发取第二高"不变），但读手牌的效果（合唱鱼人、时空扭曲合唱鱼人、戏剧鱼人、手牌数等）仍看得到它。依据是 Firestone 模拟器的处理（规则参考），与用户原话"被锁住"一致。时空扭曲寻宝鱼人在手牌全部被锁时，+7/+7 仍加到其中一张上，但不再召唤。
- `20261206-142413_game5.log` 第 5 回合（待查项）：对手手牌只有一张金色好斗的斥候（6/6），开战前的身份就是最终身份（战斗中 `SHOW_ENTITY` 揭示的也是 `BG32_330_G`、6/6）；开战时它召唤 12/12 复制（模拟一致），伐木机阵亡后从手牌召唤它并给圣盾（模拟一致，召唤的是同一张牌、6/6 带圣盾）。没有发现实现问题；这场实际结果（胜）的预测概率 0.32，属于模拟分布里少数的一支。
- 代码位置：`vendor/cinder-hs/bg-sim-core/src/fight/mod.rs` 的 `take_hand_for_summon` 及各调用处。
- 测试：`ruling_3_a_hand_card_summoned_in_combat_is_locked_for_the_rest_of_it`（提图斯下伐木机两次触发召唤两张不同的牌；手牌只有一张时第二次无效果）。

## 4. "一个相邻随从"随机选一个，"相邻随从"两侧都触发（2026-12-07，用户确认）

- 规则原意：卡面写"一个相邻随从"的，两侧都有合格目标时随机选一个（各半）；只有一侧合格就选那一侧。卡面写"相邻随从"（不带"一个"）的，两侧都生效。这是通则。
- 时空扭曲战争食尸鬼（`BG34_Giant_331`）："亡语：触发一个相邻随从的亡语（时空扭曲战争食尸鬼除外）"——随机选一个带亡语的邻居，另一个战争食尸鬼不算合格目标；金色（"触发相邻随从的亡语"）两侧都触发。
- 按通则逐张核对了卡池里所有带"相邻"的战斗效果，现有实现都符合各自卡面措辞，代码没有改：黑曜石掠夺者 `BG27_017`（"目标及一个相邻的随从"，随机一侧；金色两侧）、野火元素 `BGS_126`（"一个相邻的敌人"，随机；金色两侧）、时空扭曲双头飞龙 `BG37_Giant_300`（"触发相邻随从的战吼"，两侧）、刀剑收藏家、巨像、雷兽、时空扭曲收藏家（攻击目标两侧）、不朽者、时空扭曲泡泡机器人、时空扭曲合唱鱼人（两侧）。
- 代码位置：`vendor/cinder-hs/bg-sim-core/src/fight/mod.rs` 的 `FriendlyDeathrattle::TriggerAdjacentDeathrattle`、`TriggerAdjacentBattlecry`、`RallyEffect::DamageTargetAndNeighbors`，以及攻击结算里的 `excess_damage_cleave`。
- 测试：`simsidecar/tests/cards_round3.rs` 的 `ruling_4_one_adjacent_minion_is_random_and_skips_other_warghouls`。

## 5. "本随从右边（左边）的随从"只看紧邻的那一个（2026-12-07，用户确认）

- 规则原意：卡面写"本随从右边（或左边）的某类随从"时，只看紧挨着的那一个；它不是该类就没有效果，不再往外找。只有卡面写"最右边／最左边"才按位置搜索。这是通则。
- 时空扭曲魔巫（`BG34_Giant_342`）："使本随从右边的亡灵获得复生……"——右边紧邻的不是亡灵时没有效果。
- 按通则核对：加德林大师（伙伴）、缝合回收者、海床招募者、时空扭曲变色龙、"倾心于左"附魔都只看紧邻；"最左边／最右边"类（金刚鹦鹉、全视长者、诺兹多姆的子嗣、Wingmen、高级探墓员、时空扭曲护植绿龙、逐亡陆行鸟、时尚魅影、卡度休斯反应堆）按位置搜索存活随从。现有实现都符合，代码没有改。
- 测试：`ruling_5_the_minion_to_the_right_means_the_next_one_only`；以及第 2 轮的 `hag_gives_the_undead_to_the_right_a_full_reborn`（左边的亡灵不受影响）。

## 6. 复生回来的属性（2026-12-07，用户确认普通复生；完整复生的细节见 questions.md）

- 规则原意：普通复生回来是 1 点生命值；攻击力是该牌本身的数值，再加上当时生效的其他加成（光环、玩家级的种族攻击加成等，按各自规则）。
- 核对结果：cinder 的 `resolve_reborn` 普通分支取 `reborn_attack`（卡牌攻击力，开战时已加上本局亡灵攻击加成），再加上战斗中新增的亡灵攻击加成；生命值为 1；光环类（如亡命骑手）由各自的进场逻辑再加。与规则一致，代码没有改。
- 时空扭曲魔巫与超级电容器给的"复生时会具有所有生命值和附加效果"：用户不确定细节。存档里有一个样本：`20261206-204011_game14.log` 第 13 回合，魔巫右边的冬拥食尸鬼（`BG34_694`，开战时 31/7，带 `BG29_120e`）阵亡后以新实体复生，日志先写入基础属性，再把附魔逐个重新挂上，最终是 31/7（第 438758–438761 行），与阵亡时相同。它在开战到阵亡之间没有获得别的增益，所以分不出"阵亡时"与"开战时"。现按 Firestone 模拟器的处理和卡面字面实现：阵亡时的攻击力、生命值上限，保留附魔带来的亡语等附加效果，关键词按开战时的永久关键词；问题留在 `questions.md`。
- 测试：`ruling_6_plain_reborn_is_the_cards_attack_and_one_health`。

## 7. "原始版"就是普通、不带任何增益的版本（2026-12-07，用户确认）

- 规则原意：原始版是普通（非金色）、不带任何增益的版本；原始版与金色是对立概念，一个随从不可能既是原始版又是金色。
- 坎格尔的学徒（`BGS_012`/`TB_BaconUps_087`）"召唤你本场战斗中最先死亡的 2（4）个机械的原始版复制"：召出来的一律是普通版基础身材，即使死的是金色机械。改动前（PATCHES #19）召唤的是金色的基础版。代码：PATCHES #31。
- 卡池里其他带"原始版"的战斗效果只有小巫妖囤积者（`BG36_848`/`_G`，复仇（3）：获取初始战队中一个随从的原始版复制）。上游复制的是初始战队里那个随从本身（带开战时的增益、金色仍是金色），同样改为原始版。
- 测试：`ruling_7_original_copies_are_plain_even_of_golden_mechs`、`ruling_7_the_log_layer_gives_golden_mechs_their_plain_version`。

## 8. 给手牌加增益的效果：手牌没有随从牌就没有效果；满场时增益照样加（2026-12-07，用户确认）

- 规则原意：给手牌加属性的效果，手牌里没有随从牌就没有效果。时空扭曲寻宝鱼人（`BG34_Giant_017`/`_G`）"亡语：随机使你手牌中的一张随从牌获得 +7/+7 并召唤它，其登场仅限本场战斗"：场面已满时召唤不出来，但 +7/+7（金色 +14/+14）照样加在那张手牌上（用户："不理解满场为何会影响给手牌加增益"；Firestone 模拟器也是这样）。
- 改动前：满场时整个效果都不发生。代码：PATCHES #30。
- 测试：`ruling_8_scourfin_buffs_the_hand_card_even_when_the_board_is_full`（提图斯让亡语触发两次：第一次召唤一张，场面重新满；第二次只给另一张 +7/+7，之后戏剧鱼人把这张 8/8 的属性给了两个鱼人）。

## 9. 协调者核对卡面后直接裁定的几条（2026-12-07，依据卡面；用户确认采用）

- 航母（`BG31_HERO_802pt1`/`_G`）"复仇（4）：召唤一架 7/7 的拦截机。然后永久提升此效果"：基础 7/7（金色 14/14）。提升幅度存档里没有样本（唯一出现过的航母只记了 3 次复仇），按 Firestone 模拟器的做法（规则参考，未复制代码）：每召唤一架，此后的拦截机 +7/+7（金色 +14/+14）。日志里航母的 `TAG_SCRIPT_DATA_NUM_2` 是当前拦截机大小（`20261206-134215_game3.log` 为 7），`NUM_1` 是已累计的提升；有 `NUM_2` 用 `NUM_2`，否则用基础加 `NUM_1`。召唤位置在航母右边。代码：PATCHES #28。测试：`ruling_9_carrier_interceptors_grow_by_seven`、第 2 轮的 `carrier_summons_an_interceptor_after_four_deaths`。
- 腐肉食尸鬼（Flesheating Ghoul，`BG26_tt_004`）"每当一个随从死亡，便获得 +1 攻击力"：双方的随从死亡都算。现有实现（PATCHES #18）就是这样，测试 `undead_and_deathrattle_listeners_by_card_text`。
- 亡命骑手（Ride-or-Die，`BG33_115`）"复生。你的其他亡灵拥有 +1 攻击力"：光环随它在场与否生效，阵亡时撤掉，复生回来重新生效。现有实现（PATCHES #22）就是这样，测试 `ride_or_die_aura_leaves_with_it_and_comes_back_with_its_reborn`。
- 戏剧鱼人（Dramaloc，`BG34_143`/`_G`）"进击：使 2 个友方鱼人获得你手牌中攻击力最高的随从牌的属性值（戏剧鱼人除外）"：不选自己。按卡面字面，"戏剧鱼人除外"同时适用于两个目标和手牌里的牌，所以场上的其他戏剧鱼人也不会被选（Firestone 只排除自己；两者只在场上有两只戏剧鱼人时不同，记入 questions.md）。代码：PATCHES #29。测试：`ruling_9_dramaloc_never_picks_itself`。

## 10. 按实战或参考核对后确认现实现的几条（2026-12-07，第 3 轮）

原在 `questions.md` 里，本轮按用户"自己搜索或按默认"的指示，用存档实战或 Firestone 模拟器的做法核对，结论与现实现一致，代码没有改：

- 虚空辉光舰（`BG31_HERO_802pt5`）"每当一个友方随从攻击时，使其和本随从永久获得 +5 攻击力"：它自己攻击时共 +10（攻击者和本随从各 +5）。依据：参考（Firestone 模拟器同样处理）。测试：第 2 轮 `void_ray_gives_the_attacker_and_itself_attack`。
- 金色火铸唤魔师（`BG32_822_G`）、金色巨像（`BG31_HERO_802pt_G`）：随从身上记录的数值（`TAG_SCRIPT_DATA_NUM_1/2`）已是最终数值，不再乘 2。依据：参考（Firestone 同样不再乘 2），与金色 Hammer Hero 一致；金色版没有实战样本。
- 雷鸣憎恶（`BG30_124`）的增益数值：依据：实战。20 份存档里 41 个雷鸣憎恶实体的 `TAG_SCRIPT_DATA_NUM_1/2/3/4` 恒为 2/2/6/6（卡面值），所以按卡面取值与读标签结果相同。

## 11. "友方元素获得额外关键词"其实是任何友方随从（2026-12-08，用户确认）

- 规则原意：沙漠决斗者（Desert Duelist，`BG37_888`/`_G`）"每当一个友方元素获得一个额外关键词，使你的随从获得 +6/+6"和飘荡灯神（Driftaway Djinni，`BG37_887`/`_G`）"每当一个友方元素获得一个额外关键词，获得 +3/+4"，简体中文卡面的"友方元素"是翻译错误：实战中任何友方随从获得额外关键词都触发（英文等其他语言的卡面写的就是"友方随从"）。用户在实战中也注意到了这一点。
- 影响到的牌：`BG37_888`、`BG37_888_G`、`BG37_887`、`BG37_887_G`。
- 代码：与原实现一致，没有改动。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `bonus_keyword_listeners`（琥珀卫士给一条龙圣盾，两张牌都触发）。

## 12. 丛林狮王的加成在战斗中施法后也提升，只在这场战斗内有效（2026-12-08，用户确认）

- 规则原意：时空扭曲丛林狮王（Timewarped Jungle King，`BG34_PreMadeChamp_004`/`_G`）"在你召唤一只野兽后，使其获得 +4/+3。在你施放一个法术后提升"——战斗中施放法术（例如时空扭曲戈德林、时空扭曲啮笼鼠施放的戈德林的祝福）也会提升；卡面没有写"永久"，所以战斗结束后恢复成战斗前的数值。
- 未确认的部分：每次提升多少。现在按 Firestone 模拟器的数值，每次 +3/+2（金色 +6/+4），仍记在 `questions.md` 第 13 条。
- 影响到的牌：`BG34_PreMadeChamp_004`、`BG34_PreMadeChamp_004_G`。
- 代码位置：`vendor/cinder-hs/bg-sim-core/src/fight/mod.rs` 的 `cast_combat_spell`（提升）与召唤处的 `BuffSummonedTribe`（结算）；`rules/minions.rs`（幅度）。PATCHES #50。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `jungle_king_improves_when_a_spell_is_cast_in_combat`。

## 13. 金色无情的看守：第二次重新找目标，没有存活目标就不打（2026-12-08，用户确认）

- 规则原意：金色无情的看守（Merciless Warden，`BG37_510_G`）"复仇（4）：对生命值最高的敌方随从造成等同于本随从攻击力的伤害，触发两次"——第二次打当时生命值最高的存活敌方随从；敌方没有存活随从就不打。两次伤害都在亡语结算之前：第一次打死的随从即使有"召唤随从"的亡语，召出来的随从也不会吃到第二次伤害。
- 影响到的牌：`BG37_510_G`。
- 代码：与原实现一致（PATCHES #45），没有改动。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `golden_merciless_warden_picks_its_second_target_anew_before_deathrattles`。

## 14. 变色龙变成的复制不再执行开战效果（2026-12-08，用户确认）

- 规则原意：时空扭曲变色龙（`BG34_Giant_042`/`_G`）"战斗开始时：变形成为本随从左边的随从的复制"。"战斗开始时"效果从左往右触发，轮到变色龙时左边的随从已经触发完了：变色龙变成的是触发之后的那个随从（带着当时的属性值和附加效果），复制本身不再执行一次开战效果。
- 影响到的牌：`BG34_Giant_042`、`BG34_Giant_042_G`。
- 代码：与原实现一致（PATCHES #48），没有改动。
- 测试：`simsidecar/tests/cards_round4.rs` 的 `timewarped_chameleon_becomes_a_copy_of_the_minion_to_its_left`。

