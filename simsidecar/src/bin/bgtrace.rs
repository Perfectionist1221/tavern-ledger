//! bgtrace: diagnosis aid. Replays a saved Power.log like `bgsim` does and, for one round, prints
//! the scenario cinder builds from the pre-combat start (both boards and hands, with every rule
//! cinder attached), cinder's unsupported list and the step-by-step log of a few simulated trials.
//!
//! Usage: bgtrace --cards <enUS cards.json> <Power.log> <round> [trials (default 3)] [first trial]
//! Prints card ids, card names and numbers only; never player names. Licensed GPL-3.0.

use bg_sim_core::{StartMode, observed};
use bg_state_engine::Tracker;
use std::fs::File;
use std::io::{BufRead, BufReader};

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let usage = "用法：bgtrace --cards <cards.json> <日志> <回合> [模拟次数] [起始编号]";
    if args.len() < 4 || args[0] != "--cards" {
        eprintln!("{usage}");
        std::process::exit(2);
    }
    let cards = bg_card_db::import(BufReader::new(File::open(&args[1]).expect("卡表"))).expect("卡表");
    let round: u32 = args[3].parse().expect(usage);
    let trials: u32 = args.get(4).map_or(3, |s| s.parse().expect(usage));
    let first: u32 = args.get(5).map_or(0, |s| s.parse().expect(usage));
    let mut tracker = Tracker::default();
    let mut input = BufReader::new(File::open(&args[2]).expect("日志"));
    let mut line = Vec::new();
    let mut done = 0;
    let mut seen_match = tracker.match_number();
    while input.read_until(b'\n', &mut line).unwrap_or(0) > 0 {
        let b = line.strip_suffix(b"\n").unwrap_or(&line);
        tracker.ingest(b.strip_suffix(b"\r").unwrap_or(b));
        line.clear();
        if tracker.match_number() != seen_match {
            seen_match = tracker.match_number();
            done = 0;
        }
        let fights = tracker.fights().len();
        done = done.min(fights);
        while done < fights {
            let fight = tracker.fights()[done].clone();
            done += 1;
            if fight.round != round {
                continue;
            }
            let scenario = observed::scenario_from_combat(&fight, &cards, StartMode::PreCombat).expect("局面");
            println!("== 第 {round} 回合，开战前局面（cinder 的 Scenario）");
            // Debug output without the default fields, so a board fits on a screen.
            println!("{}", compact(&format!("{:#?}", scenario)));
            let settings = bg_sim_core::Settings { iterations: 2000, seed: 1, time_budget: None, precision: None };
            let estimate = observed::estimate_from_start(&fight, &cards, settings).expect("模拟");
            let sim = &estimate.simulation;
            println!("== 2000 次：胜 {} 平 {} 负 {}", sim.wins, sim.ties, sim.losses);
            for effect in &estimate.unsupported_effects {
                println!("unsupported: {:?} {:?} {}", effect.side, effect.card_id, effect.detail);
            }
            for trial in first..first + trials {
                println!("\n== 模拟 {trial}");
                match bg_sim_core::replay_combat_log(&scenario, 1, trial, StartMode::PreCombat, &[], &[]) {
                    Ok(lines) => lines.iter().for_each(|l| println!("{l}")),
                    Err(e) => println!("（无法回放：{e:#}）"),
                }
            }
            return;
        }
    }
    eprintln!("日志里没有第 {round} 回合的战斗");
}

/// Drops the fields that hold their default value from a pretty Debug dump, and folds
/// `Some(\n x,\n)` and short tuples onto one line.
fn compact(text: &str) -> String {
    let mut joined: Vec<String> = Vec::new();
    let lines: Vec<&str> = text.lines().collect();
    let mut i = 0;
    while i < lines.len() {
        let l = lines[i];
        // Fold an opener followed by scalar lines and a closer: "x: Some(", "  3,", ")," -> "x: Some(3),"
        if l.trim_end().ends_with('(') {
            let mut j = i + 1;
            let mut parts = Vec::new();
            while j < lines.len() && !lines[j].trim().starts_with(')') && !lines[j].trim_end().ends_with('{') && !lines[j].trim_end().ends_with('(') && !lines[j].trim_end().ends_with('[') {
                parts.push(lines[j].trim().trim_end_matches(','));
                j += 1;
            }
            if j < lines.len() && lines[j].trim().starts_with(')') && parts.len() <= 3 {
                joined.push(format!("{}{}{}", l.trim_end(), parts.join(", "), lines[j].trim()));
                i = j + 1;
                continue;
            }
        }
        joined.push(l.to_string());
        i += 1;
    }
    let defaults = [": None,", ": false,", ": 0,", ": [],", ": (0, 0),", ": Some(0),"];
    joined
        .into_iter()
        .filter(|l| !defaults.iter().any(|d| l.trim_end().ends_with(d)))
        .collect::<Vec<_>>()
        .join("\n")
}
