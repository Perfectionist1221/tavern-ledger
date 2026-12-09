//! bgcoverage: writes simsidecar/coverage/COVERAGE.md from coverage/pool.json, cinder's per-card
//! support table (`bg_sim_core::support`, `coverage`, `relevance`), coverage/verified.tsv (checked
//! against a saved fight) and coverage/checked.tsv (checked against the card text, with a unit test).
//!
//! Usage: bgcoverage [<coverage dir>]   (default: the `coverage` directory next to Cargo.toml)
//! Licensed GPL-3.0 like the rest of simsidecar.

use bg_sim_core::coverage::{Status, mechanic_status_by_id};
use bg_sim_core::support::{Support, status};
use serde_json::Value;
use std::collections::{BTreeMap, HashMap};
use std::fmt::Write as _;
use std::path::PathBuf;

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
enum Verdict {
    Missing,
    Partial,
    Unverified,
    /// Checked against the card text and the rulings, pinned by a unit test; no saved fight.
    Checked,
    Verified,
    NoCombatEffect,
}

impl Verdict {
    fn label(self) -> &'static str {
        match self {
            Verdict::Verified => "已实现并核对",
            Verdict::Checked => "已实现、按卡面核对",
            Verdict::Unverified => "已实现未核对",
            Verdict::Partial => "部分实现",
            Verdict::Missing => "未实现",
            Verdict::NoCombatEffect => "无战斗效果",
        }
    }
}

/// Cards whose cinder rule exists but leaves out part of the card; the support table cannot see it.
const KNOWN_PARTIAL: &[(&str, &str)] = &[
];

/// Hero powers cinder's support table calls partial because of its first-attack replay mode. bgsim
/// simulates from before combat, where these are complete; a fight whose log lacks the needed
/// value is still flagged at run time (`unsupported`).
const PRECOMBAT_IMPLEMENTED: &[(&str, &str)] = &[
    ("BG20_HERO_282p", "开战前模式：开战时在攻击力最低的随从里随机选携带者（PATCHES #41 核对）"),
    ("BG22_HERO_000p_Alt", "开战前模式：存的随从按技能的 TAG_SCRIPT_DATA_ENT_1 或 CREATOR 回查，有空位时召唤；对手存的随从在日志里是隐藏实体（20261206-222248_game6 第 11、14 回合），这时报告（PATCHES #41）"),
    ("BG22_HERO_305p", "开战前模式：雏龙大小取技能 TAG_SCRIPT_DATA_NUM_1，同场每只 +1/+1，立即攻击（与 Firestone 一致，PATCHES #41）"),
    ("BG23_HERO_201p", "开战前模式：触手大小取技能 TAG_SCRIPT_DATA_NUM_1，有空位时召唤；20261206-135835_game4 第 3、11 回合实战召唤 2/2 与模拟一致（PATCHES #41）"),
    ("TB_BaconShop_HP_069", "开战前模式：单独一个阶段，之后的先手按回放规则（PATCHES #35）"),
];

fn main() {
    let dir = std::env::args().nth(1).map(PathBuf::from).unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("coverage"));
    let pool: Value = serde_json::from_str(&std::fs::read_to_string(dir.join("pool.json")).expect("pool.json")).expect("pool.json");
    let verified: HashMap<String, String> = std::fs::read_to_string(dir.join("verified.tsv"))
        .unwrap_or_default()
        .lines()
        .filter(|l| !l.starts_with('#') && !l.trim().is_empty())
        .filter_map(|l| l.split_once('\t').map(|(a, b)| (a.to_string(), b.to_string())))
        .collect();
    // Cards checked against the card text and rulings with a unit test, not against a saved fight.
    let checked: HashMap<String, String> = std::fs::read_to_string(dir.join("checked.tsv"))
        .unwrap_or_default()
        .lines()
        .filter(|l| !l.starts_with('#') && !l.trim().is_empty())
        .filter_map(|l| l.split_once('\t').map(|(a, b)| (a.to_string(), b.to_string())))
        .collect();
    let partial: HashMap<&str, &str> = KNOWN_PARTIAL.iter().copied().collect();
    let precombat: HashMap<&str, &str> = PRECOMBAT_IMPLEMENTED.iter().copied().collect();
    // Notes on how a card was implemented (e.g. "仅按卡面": no saved fight to check it against).
    let notes: HashMap<String, String> = std::fs::read_to_string(dir.join("notes.tsv"))
        .unwrap_or_default()
        .lines()
        .filter(|l| !l.starts_with('#') && !l.trim().is_empty())
        .filter_map(|l| l.split_once('\t').map(|(a, b)| (a.to_string(), b.to_string())))
        .collect();
    let mut rows: Vec<(Verdict, &Value, String)> = Vec::new();
    for card in pool["cards"].as_array().expect("cards") {
        let id = card["id"].as_str().unwrap_or_default();
        let kind = card["type"].as_str().unwrap_or("MINION");
        let mechanics: Vec<String> =
            card["mechanics"].as_array().map(|m| m.iter().filter_map(|x| x.as_str().map(String::from)).collect()).unwrap_or_default();
        let kind_for_status = if kind == "MINION" { "MINION" } else { kind };
        let (support, why) = status(id, kind_for_status, &mechanics);
        // A Start of Combat effect needs a rule whether or not the card carries the
        // START_OF_COMBAT tag (Timewarped Chameleon's text says "Start of Combat" without it).
        let opening_missing = mechanic_status_by_id(id, "START_OF_COMBAT") != Status::Supported;
        let mut verdict = match support {
            Support::NoCombatEffect => Verdict::NoCombatEffect,
            Support::Implemented => Verdict::Unverified,
            Support::BeforeFirstAttack if !opening_missing => Verdict::Unverified,
            Support::BeforeFirstAttack => Verdict::Missing,
            Support::Partial => Verdict::Partial,
            Support::Missing => Verdict::Missing,
        };
        let mut basis = why;
        if let Some(note) = precombat.get(id) {
            verdict = Verdict::Unverified;
            basis = (*note).to_string();
        }
        if let Some(note) = partial.get(id) {
            verdict = Verdict::Partial;
            basis = (*note).to_string();
        } else if let Some(evidence) = verified.get(id) {
            verdict = Verdict::Verified;
            basis = evidence.clone();
        } else if let (Verdict::Unverified, Some(evidence)) = (verdict, checked.get(id)) {
            verdict = Verdict::Checked;
            basis = evidence.clone();
        }
        if let Some(note) = notes.get(id) {
            basis = format!("{basis}；{note}");
        }
        if verdict == Verdict::NoCombatEffect {
            let text = card["text"].as_str().unwrap_or_default();
            if !text.is_empty() {
                basis = format!("{basis}；卡面：{text}");
            }
        }
        rows.push((verdict, card, basis));
    }
    // Priority inside each status: seen in saved logs first, then by times played this patch.
    rows.sort_by(|a, b| {
        a.0.cmp(&b.0)
            .then(b.1["seen_in_logs"].as_bool().cmp(&a.1["seen_in_logs"].as_bool()))
            .then(b.1["played"].as_u64().cmp(&a.1["played"].as_u64()))
            .then(a.1["id"].as_str().cmp(&b.1["id"].as_str()))
    });
    let mut counts: BTreeMap<(&str, Verdict), usize> = BTreeMap::new();
    for (v, card, _) in &rows {
        *counts.entry((card["type"].as_str().unwrap_or("?"), *v)).or_default() += 1;
    }
    let verdicts = [Verdict::Verified, Verdict::Checked, Verdict::Unverified, Verdict::Partial, Verdict::Missing, Verdict::NoCombatEffect];
    let mut md = String::new();
    let g = &pool["generated_from"];
    writeln!(md, "# 本赛季卡池的模拟覆盖度\n").unwrap();
    writeln!(md, "由 `cargo run --release --bin bgcoverage` 生成，请勿手改；卡池见 `pool.json`（`build_pool.py` 生成），实战核对记录见 `verified.tsv`，按卡面核对（有单元测试、没有实战样本）的记录见 `checked.tsv`，实现方式的备注（如\"仅按卡面\"）见 `notes.tsv`；按本版打出次数排的核对顺序见 `popularity.tsv`。\n").unwrap();
    writeln!(md, "卡池来源：Firestone 卡牌统计 {}（{}），英雄统计 {}，存档 {} 份。共 {} 张。\n",
        g["card_stats"].as_str().unwrap_or("?"), g["time_period"].as_str().unwrap_or("?"), g["hero_stats"].as_str().unwrap_or("?"),
        g["saved_logs"], rows.len()).unwrap();
    writeln!(md, "状态的判定：先看 cinder 自带的逐卡支持表（`bg_sim_core::support::status`，开战前模式下开战效果必须有规则），再用 `verified.tsv`（有实战核对的）和本程序里的已知部分实现清单覆盖。\"已实现并核对\"只指有实战存档为证的；\"已实现、按卡面核对\"表示对照中文卡面和 `rulings.md` 读过实现、并有单元测试固定住关键行为，但没有实战样本（`checked.tsv`）；\"已实现未核对\"表示 cinder 有规则、支持表认为完整，两种核对都还没有做。\n").unwrap();
    writeln!(md, "| 类型 | {} | 合计 |", verdicts.iter().map(|v| v.label()).collect::<Vec<_>>().join(" | ")).unwrap();
    writeln!(md, "|---|{}---|", "---|".repeat(verdicts.len())).unwrap();
    let types: Vec<&str> = {
        let mut t: Vec<&str> = counts.keys().map(|(t, _)| *t).collect();
        t.dedup();
        t
    };
    for t in &types {
        let cells: Vec<String> = verdicts.iter().map(|v| counts.get(&(*t, *v)).copied().unwrap_or(0).to_string()).collect();
        let total: usize = verdicts.iter().map(|v| counts.get(&(*t, *v)).copied().unwrap_or(0)).sum();
        writeln!(md, "| {t} | {} | {total} |", cells.join(" | ")).unwrap();
    }
    for v in verdicts {
        let list: Vec<_> = rows.iter().filter(|r| r.0 == v).collect();
        writeln!(md, "\n## {}（{} 张）\n", v.label(), list.len()).unwrap();
        writeln!(md, "| 编号 | 名称 | 类型 | 等级 | 存档出现 | 本版出场 | 依据 |").unwrap();
        writeln!(md, "|---|---|---|---|---|---|---|").unwrap();
        for (_, card, basis) in list {
            writeln!(md, "| `{}` | {} | {} | {} | {} | {} | {} |",
                card["id"].as_str().unwrap_or_default(),
                card["name"].as_str().unwrap_or_default().replace('|', "/"),
                card["type"].as_str().unwrap_or_default(),
                card["tier"].as_u64().map_or("-".into(), |t| t.to_string()),
                if card["seen_in_logs"].as_bool() == Some(true) { "是" } else { "" },
                card["played"].as_u64().unwrap_or(0),
                basis.replace('|', "/")).unwrap();
        }
    }
    if let Ok(counters) = std::fs::read_to_string(dir.join("counters.md")) {
        writeln!(md, "\n{}", counters.trim_end()).unwrap();
    }
    std::fs::write(dir.join("COVERAGE.md"), md).expect("write COVERAGE.md");
    for t in &types {
        let parts: Vec<String> = verdicts.iter().map(|v| format!("{} {}", v.label(), counts.get(&(*t, *v)).copied().unwrap_or(0))).collect();
        println!("{t}: {}", parts.join("，"));
    }
}
