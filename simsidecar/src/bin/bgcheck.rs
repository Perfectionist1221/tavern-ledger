//! bgcheck: replays saved Power.logs through `bgsim` and compares every odds line with what really
//! happened, as the log engine recorded it (the damage of the hero attack that ends the fight,
//! `observed_damage`: positive when we dealt it, negative when we took it, 0 for a tie).
//!
//! Usage: bgcheck --cards <enUS cards.json> [--bgsim <path>] <Power.log>...
//! Prints one line per fight and a summary: the predicted chance of the real result, whether the
//! real damage falls inside the predicted 10-90% range, whether the line carries a flag
//! (`unsupported` or `approx`), and the clues of a mismatch. Card ids only; never player names.
//! Licensed GPL-3.0 like the rest of simsidecar.

use bg_state_engine::Tracker;
use serde_json::Value;
use std::collections::HashMap;
use std::fs::File;
use std::io::{BufRead, BufReader};
use std::path::PathBuf;
use std::process::{Command, Stdio};

#[derive(Default)]
struct Tally {
    fights: u32,
    prob_sum: f64,
    rare: u32,
    dmg: [u32; 4], // inside, actual below, actual above, no range
}

fn main() {
    let mut args = std::env::args().skip(1);
    let mut cards = None;
    let mut bgsim = None;
    let mut logs = Vec::new();
    while let Some(a) = args.next() {
        match a.as_str() {
            "--cards" => cards = args.next(),
            "--bgsim" => bgsim = args.next().map(PathBuf::from),
            _ => logs.push(a),
        }
    }
    let cards = cards.expect("用法：bgcheck --cards <cards.json> [--bgsim <bgsim>] <日志>...");
    let bgsim = bgsim.unwrap_or_else(|| std::env::current_exe().unwrap().with_file_name("bgsim"));
    let mut tallies: HashMap<(&str, bool), Tally> = HashMap::new();
    let mut ranges: HashMap<(&str, &str, bool), [u32; 4]> = HashMap::new();
    println!("存档\t回合\t预测胜/平/负\t实际\t实际结果的预测概率\t伤害区间\t实际伤害\t标记\t线索");
    for path in &logs {
        let name = std::path::Path::new(path).file_name().unwrap().to_string_lossy().to_string();
        // What really happened, by round (the last version of every fight).
        let mut tracker = Tracker::default();
        let mut input = BufReader::new(File::open(path).expect("日志"));
        let mut line = Vec::new();
        while input.read_until(b'\n', &mut line).unwrap_or(0) > 0 {
            let b = line.strip_suffix(b"\n").unwrap_or(&line);
            tracker.ingest(b.strip_suffix(b"\r").unwrap_or(b));
            line.clear();
        }
        let real: HashMap<u32, (Option<i16>, bool)> = tracker
            .fights()
            .iter()
            .map(|f| (f.round, (f.observed_damage, f.observed_ghost == Some(true))))
            .collect();
        let out = Command::new(&bgsim)
            .args(["--cards", &cards])
            .stdin(File::open(path).expect("日志"))
            .stderr(Stdio::null())
            .output()
            .expect("无法运行 bgsim");
        for odds in String::from_utf8_lossy(&out.stdout).lines() {
            let Ok(o) = serde_json::from_str::<Value>(odds) else { continue };
            if o["type"] != "odds" {
                continue;
            }
            let round = o["turn"].as_u64().unwrap_or(0) as u32;
            let Some(&(Some(damage), ghost)) = real.get(&round) else { continue };
            let (result, key) = match damage.signum() {
                1 => ("胜", "win"),
                -1 => ("负", "loss"),
                _ => ("平", "tie"),
            };
            let p = o[key].as_f64().unwrap_or(0.0);
            let flagged = o["approx"] == true || o["unsupported"].as_array().is_some_and(|u| !u.is_empty());
            let band = match round {
                0..=7 => "1-7",
                8..=10 => "8-10",
                _ => "11+",
            };
            let mut clues = Vec::new();
            if p < 0.05 {
                clues.push(format!("实际结果的预测概率只有 {:.1}%", p * 100.0));
            }
            let side = if damage > 0 { "damage_dealt" } else { "damage_taken" };
            let mut range_text = "-".to_string();
            let slot = if damage == 0 {
                None
            } else if let (Some(lo), Some(hi)) = (o[side]["p10"].as_i64(), o[side]["p90"].as_i64()) {
                range_text = format!("{lo}-{hi}");
                let actual = i64::from(damage.abs());
                if actual < lo {
                    if lo - actual >= 3 {
                        clues.push(format!("实际伤害 {actual} 低于区间 {lo}-{hi}"));
                    }
                    Some(1)
                } else if actual > hi {
                    if actual - hi >= 3 {
                        clues.push(format!("实际伤害 {actual} 高于区间 {lo}-{hi}"));
                    }
                    Some(2)
                } else {
                    Some(0)
                }
            } else {
                clues.push("实际有伤害，模拟里这一方从未获胜".into());
                Some(3)
            };
            if ghost {
                clues.push("对手是残影（打残影不掉血）".into());
            }
            let t = tallies.entry((band, flagged)).or_default();
            t.fights += 1;
            t.prob_sum += p;
            t.rare += u32::from(p < 0.05);
            if let Some(s) = slot {
                t.dmg[s] += 1;
                ranges.entry((if damage > 0 { "赢时打" } else { "输时掉" }, band, flagged)).or_default()[s] += 1;
            }
            println!(
                "{name}\t{round}\t{:.2}/{:.2}/{:.2}\t{result} {}\t{:.3}\t{range_text}\t{}\t{}\t{}",
                o["win"].as_f64().unwrap_or(0.0),
                o["tie"].as_f64().unwrap_or(0.0),
                o["loss"].as_f64().unwrap_or(0.0),
                damage.abs(),
                p,
                damage.abs(),
                if flagged { format!("标记{}", o["unsupported"]) } else { "无".into() },
                clues.join("；")
            );
        }
    }
    println!("\n== 汇总（胜负）");
    for flagged in [false, true] {
        let mut total = Tally::default();
        for ((_, f), t) in &tallies {
            if *f == flagged {
                total.fights += t.fights;
                total.prob_sum += t.prob_sum;
                total.rare += t.rare;
            }
        }
        if total.fights > 0 {
            println!(
                "{}：{} 场，实际结果的平均预测概率 {:.3}，低于 5% 的 {} 场",
                if flagged { "带标记" } else { "无标记" },
                total.fights,
                total.prob_sum / f64::from(total.fights),
                total.rare
            );
        }
    }
    println!("\n== 汇总（伤害区间 p10-p90）：区间内 / 实际低于 / 实际高于 / 无区间");
    let mut keys: Vec<_> = ranges.keys().copied().collect();
    keys.sort();
    for k in keys {
        let r = ranges[&k];
        println!("{} 回合{} {}：{} / {} / {} / {}", k.0, k.1, if k.2 { "带标记" } else { "无标记" }, r[0], r[1], r[2], r[3]);
    }
}
