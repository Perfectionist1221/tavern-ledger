//! bgsim: combat odds sidecar for bgpanel.
//!
//! Reads raw Hearthstone Power.log lines on stdin, feeds them to cinder-hs's log engine and,
//! as soon as a Battlegrounds fight is recorded, runs cinder's simulator on the pre-combat
//! position only (`observed::estimate_from_start`) and writes one JSON line on stdout.
//!
//! This program links cinder-hs (GPL-3.0) and is itself licensed GPL-3.0; see LICENSE.

mod duo;

use bg_sim_core::{Settings, observed};
use bg_state_engine::{Combat, Tracker};
use serde_json::{Map, Value, json};
use std::fs::File;
use std::io::{self, BufRead, BufReader, Write};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::PathBuf;
use std::process::ExitCode;
use std::time::{Duration, Instant};

const CINDER: &str = "f43b1499";
const USAGE: &str = "用法：bgsim --cards <enUS cards.json 的路径> [--sims 20000] [--time-limit-ms 1500] [--trace]";

#[derive(Debug, PartialEq)]
struct Args {
    cards: PathBuf,
    sims: u32,
    time_limit_ms: u64,
    trace: bool,
}

fn parse_args(args: impl IntoIterator<Item = String>) -> Result<Args, String> {
    let bad = |what: String| format!("{what}\n{USAGE}");
    let mut cards = None;
    let mut sims = 20_000_u32;
    let mut time_limit_ms = 1_500_u64;
    let mut trace = false;
    let mut args = args.into_iter();
    while let Some(arg) = args.next() {
        let mut value = |name: &str| args.next().ok_or_else(|| bad(format!("{name} 后面缺少取值")));
        match arg.as_str() {
            "--cards" => cards = Some(PathBuf::from(value("--cards")?)),
            "--sims" => {
                let text = value("--sims")?;
                sims = text
                    .parse()
                    .ok()
                    .filter(|n| (1..=1_000_000).contains(n))
                    .ok_or_else(|| bad(format!("--sims 必须是 1 到 1000000 之间的整数，收到 {text}")))?;
            }
            "--time-limit-ms" => {
                let text = value("--time-limit-ms")?;
                time_limit_ms = text
                    .parse()
                    .ok()
                    .filter(|&n| n >= 1)
                    .ok_or_else(|| bad(format!("--time-limit-ms 必须是正整数，收到 {text}")))?;
            }
            "--trace" => trace = true,
            other => return Err(bad(format!("不认识的参数 {other}"))),
        }
    }
    let cards = cards.ok_or_else(|| bad("缺少 --cards".to_string()))?;
    Ok(Args { cards, sims, time_limit_ms, trace })
}

/// Splits three counts into parts of 10000 that sum to exactly 10000 (largest remainder).
fn basis_points(counts: [u32; 3]) -> [u32; 3] {
    let total: u64 = counts.iter().map(|&c| u64::from(c)).sum();
    if total == 0 {
        return [0; 3];
    }
    let scaled = counts.map(|c| u64::from(c) * 10_000);
    let mut parts = scaled.map(|x| (x / total) as u32);
    let mut order = [0_usize, 1, 2];
    // Largest remainder first; on a tie the later outcome (loss, then tie) takes the unit.
    order.sort_by(|&a, &b| (scaled[b] % total).cmp(&(scaled[a] % total)).then(b.cmp(&a)));
    let short = 10_000 - parts.iter().sum::<u32>();
    for &k in order.iter().take(short as usize) {
        parts[k] += 1;
    }
    parts
}

/// What one fight's simulation produced, reduced to what goes on the wire.
#[derive(Debug, Default)]
struct Outcome {
    turn: u32,
    opponent_player_id: Option<u8>,
    wins: u32,
    ties: u32,
    losses: u32,
    elapsed_ms: u64,
    unsupported: Vec<String>,
    /// Card ids of the minions on either start board, each once (never the hand).
    minions: Vec<String>,
    /// Signed damage per trial (positive: we won and dealt it), as (damage, trials).
    damage: Vec<(i16, u32)>,
    /// Trials that killed the opponent / us; None when that hero's health was not logged.
    lethal_dealt: Option<u32>,
    lethal_taken: Option<u32>,
    /// 1-based index of the input line (control lines not counted) whose ingestion recorded the fight.
    line: u64,
    /// The start position is known to be approximate (see `simulate`).
    approx: bool,
    /// A Duos fight: wins, ties and losses are for the first pair of boards only (who beats whom
    /// before a partner comes on), so there is no damage and no lethal chance to give.
    duo: bool,
    /// Duos: the odds of the whole round (see `duo`), when they could be worked out.
    round: Option<duo::RoundOdds>,
}

/// An in-band instruction from bgpanel: a stdin line starting with a NUL byte, which never starts
/// a Power.log line.
#[derive(Debug, PartialEq)]
enum Control {
    /// `sim on` / `sim off`: whether fights recorded from now on are simulated.
    Simulate(bool),
    /// `skip N`: N log lines were counted by the sender but not sent; advance the line index.
    Skip(u64),
}

/// None for an ordinary log line; for a control line, the instruction or why it is not one.
fn control(line: &[u8]) -> Option<Result<Control, String>> {
    let rest = line.strip_prefix(b"\0")?;
    let text = String::from_utf8_lossy(rest);
    Some(match text.split_whitespace().collect::<Vec<_>>().as_slice() {
        ["sim", "on"] => Ok(Control::Simulate(true)),
        ["sim", "off"] => Ok(Control::Simulate(false)),
        ["skip", n] => n.parse().map(Control::Skip).map_err(|_| format!("skip 的行数不对：{n}")),
        _ => Err(format!("不认识的控制行：{}", text.escape_debug())),
    })
}

/// The p-th percentile (nearest rank) of a weighted sample sorted by value: the value at rank
/// ceil(p * n / 100) when every value is repeated by its count, n the total count. None when empty.
fn percentile(sorted: &[(i32, u64)], p: u64) -> Option<i32> {
    let n: u64 = sorted.iter().map(|&(_, count)| count).sum();
    let rank = (p * n).div_ceil(100).max(1);
    let mut seen = 0;
    sorted.iter().find(|&&(_, count)| {
        seen += count;
        seen >= rank
    }).map(|&(value, _)| value)
}

/// The `odds` JSON line, or None when no trial completed.
fn odds_json(o: &Outcome) -> Option<Value> {
    // Duos with odds for the round: those are the line's odds; the first pair's go under "front".
    let shares = |counts: [u32; 3]| basis_points(counts).map(|bp| f64::from(bp) / 10_000.0);
    let front = (o.wins + o.ties + o.losses > 0).then(|| shares([o.wins, o.ties, o.losses]));
    let round = o.round.as_ref().filter(|r| o.duo && r.wins + r.ties + r.losses > 0);
    let (counts, [win, tie, loss]) = match (round, front) {
        (Some(r), _) => ([r.wins, r.ties, r.losses], shares([r.wins, r.ties, r.losses])),
        (None, Some(front)) => ([o.wins, o.ties, o.losses], front),
        (None, None) => return None,
    };
    let completed: u32 = counts.iter().sum();
    let rate = |count: u32| (f64::from(count) / f64::from(completed) * 10_000.0).round() / 10_000.0;
    let mut out = Map::new();
    out.insert("type".into(), json!("odds"));
    out.insert("turn".into(), json!(o.turn));
    if let Some(id) = o.opponent_player_id {
        out.insert("opponent_player_id".into(), json!(id));
    }
    out.insert("win".into(), json!(win));
    out.insert("tie".into(), json!(tie));
    out.insert("loss".into(), json!(loss));
    out.insert("sims".into(), json!(completed));
    out.insert("elapsed_ms".into(), json!(o.elapsed_ms));
    out.insert("unsupported".into(), json!(o.unsupported));
    out.insert("minions".into(), json!(round.map_or(&o.minions, |r| &r.minions)));
    out.insert("line".into(), json!(o.line));
    if o.approx {
        out.insert("approx".into(), json!(true));
    }
    if o.duo {
        out.insert("duo".into(), json!(true));
        out.insert("scope".into(), json!(if round.is_some() { "round" } else { "front" }));
        if let Some(r) = round {
            out.insert("stage".into(), json!(r.stage));
            // the round's own list: the one above is of the first pair of boards only
            out.insert("unsupported".into(), json!(r.unsure));
            if let Some(age) = r.own_reserve_age {
                out.insert("reserve_age_own".into(), json!(age));
            }
            if let Some(age) = r.opp_reserve_age {
                out.insert("reserve_age_opp".into(), json!(age));
            }
            if let Some([win, tie, loss]) = front {
                out.insert("front".into(), json!({"win": win, "tie": tie, "loss": loss}));
            }
        }
        return Some(Value::Object(out));
    }
    // Mean, smallest, largest, 10th and 90th percentile damage over the trials won (dealt) or lost
    // (taken). p10-p90 leaves a tenth of those trials out on either side: "min" and "max" say how far
    // the rest reaches.
    for (key, sign) in [("damage_dealt", 1_i32), ("damage_taken", -1_i32)] {
        let mut side: Vec<(i32, u64)> = o.damage.iter()
            .map(|&(damage, count)| (i32::from(damage) * sign, u64::from(count)))
            .filter(|&(d, count)| d > 0 && count > 0)
            .collect();
        side.sort_unstable();
        let trials: u64 = side.iter().map(|&(_, count)| count).sum();
        if let (Some(&(min, _)), Some(&(max, _)), Some(p10), Some(p90)) =
            (side.first(), side.last(), percentile(&side, 10), percentile(&side, 90))
        {
            let sum: u64 = side.iter().map(|&(d, count)| d as u64 * count).sum();
            let mean = (sum as f64 / trials as f64 * 10.0).round() / 10.0;
            out.insert(key.into(), json!({"mean": mean, "min": min, "max": max, "p10": p10, "p90": p90}));
        }
    }
    if let Some(n) = o.lethal_dealt {
        out.insert("lethal_dealt".into(), json!(rate(n)));
    }
    if let Some(n) = o.lethal_taken {
        out.insert("lethal_taken".into(), json!(rate(n)));
    }
    Some(Value::Object(out))
}

/// Milliseconds since midnight from the "D HH:MM:SS.fffffff" prefix of a log line (for --trace).
fn log_clock_ms(line: &[u8]) -> Option<u32> {
    let text = std::str::from_utf8(line.get(2..14)?).ok()?;
    if !line.starts_with(b"D ") {
        return None;
    }
    let (h, rest) = text.split_once(':')?;
    let (m, rest) = rest.split_once(':')?;
    let (s, frac) = rest.split_once('.')?;
    let num = |t: &str| t.parse::<u32>().ok().filter(|_| t.bytes().all(|b| b.is_ascii_digit()));
    Some(((num(h)? * 60 + num(m)?) * 60 + num(s)?) * 1000 + num(frac.get(..3)?)?)
}

/// The fight as handed to the simulator: the recorded fight itself, the opponent's hand included
/// with the card ids the log gives it (a FULL_ENTITY with a CardID before HIDE_ENTITY moves the copy
/// into the hand). The user decided on 2026-12-07 that the simulation may use them.
///
/// History: until then this erased every identity in the opponent's hand (cards, their
/// enchantments, hand entries in the flat entity list) and kept only the number of cards, because
/// the project then allowed only what the player sees on screen. That left out effects that play
/// from the hand (Diremuck Forager, Sneed's New Shredder and the like) and made late-game odds and
/// damage too rosy. Nothing here or in the odds line ever names a card of the opponent's hand; a
/// card id in `unsupported` marks an effect, it does not list the hand.
fn start_position(fight: &Combat) -> &Combat {
    fight
}

/// Minions on either start board whose combat text cinder does not fully simulate, by cinder's own
/// per-card table (`bg_sim_core::support`): missing or partial effects, cards the table does not
/// classify at all (new cards), and Start of Combat effects without a rule (the pre-combat start runs
/// them). A backstop for cards cinder's coverage check lets through silently; each id once, in board
/// order.
fn unmodeled_minions(fight: &Combat, cards: &[bg_card_db::Card]) -> Vec<String> {
    use bg_sim_core::coverage::{Status, mechanic_status_by_id};
    use bg_sim_core::support::{Support, status};
    let Some(start) = fight.start.as_deref() else {
        return Vec::new();
    };
    let mut out: Vec<String> = Vec::new();
    for minion in start.friendly.iter().chain(&start.opposing) {
        let Some(id) = minion.card_id.as_deref() else {
            continue;
        };
        let mechanics = cards.iter().find(|card| card.id == id).map_or(&[][..], |card| &card.mechanics[..]);
        let (support, _) = status(id, "MINION", mechanics);
        let opening_missing = mechanics.iter().any(|m| m == "START_OF_COMBAT")
            && mechanic_status_by_id(id, "START_OF_COMBAT") != Status::Supported;
        let left_out = match support {
            Support::Missing | Support::Partial => true,
            Support::BeforeFirstAttack => opening_missing,
            Support::Implemented | Support::NoCombatEffect => false,
        };
        if left_out && !out.iter().any(|known| known == id) {
            out.push(id.to_string());
        }
    }
    out
}

/// Simulates one recorded fight from its pre-combat start position only.
///
/// `approx` is set when the start may be imperfect:
/// - start-of-combat blocks ran before the first attack (`start_of_combat`) and the start's boards
///   equal the boards at the first attack, so cinder may have captured the start only then (its
///   fallback), after those effects, which the simulator would then apply a second time. The log's
///   clocks cannot tell: the step, the effects and the first attack share one timestamp;
/// - cinder backfilled hidden entities revealed before the first attack into the start;
/// - cinder reported an unsupported effect that has no card id to list.
fn simulate(
    fight: &Combat,
    cards: &[bg_card_db::Card],
    settings: Settings,
    line: u64,
    start_of_combat: bool,
) -> Result<Outcome, String> {
    let start = Instant::now();
    let fight = start_position(fight);
    let estimate = observed::estimate_from_start(fight, cards, settings).map_err(|e| format!("{e:#}"))?;
    let sim = &estimate.simulation;
    let mut unsupported: Vec<String> = Vec::new();
    let boards = |friendly: &[bg_state_engine::Minion], opposing: &[bg_state_engine::Minion]| {
        (serde_json::to_value(friendly).ok(), serde_json::to_value(opposing).ok())
    };
    let start_unchanged = fight
        .start
        .as_deref()
        .is_some_and(|start| boards(&start.friendly, &start.opposing) == boards(&fight.friendly, &fight.opposing));
    let mut approx = fight.lookahead_revision > 0 || (start_of_combat && start_unchanged);
    for effect in &estimate.unsupported_effects {
        match &effect.card_id {
            Some(id) if !unsupported.contains(id) => unsupported.push(id.clone()),
            Some(_) => {}
            None => approx = true,
        }
    }
    for id in unmodeled_minions(fight, cards) {
        if !unsupported.contains(&id) {
            unsupported.push(id);
        }
    }
    // The cards on the two start boards: bgpanel marks the fight when one of them changed since it
    // was checked (the hand is never listed).
    let mut minions: Vec<String> = Vec::new();
    if let Some(start) = fight.start.as_deref() {
        for id in start.friendly.iter().chain(&start.opposing).filter_map(|m| m.card_id.as_deref()) {
            if !minions.iter().any(|known| known == id) {
                minions.push(id.to_string());
            }
        }
    }
    // Both counts are only meaningful when the start position logged that hero's health.
    let setup = fight.start.as_deref().map(|s| &s.setup);
    let health_known = |friendly: bool| {
        setup.is_some_and(|s| if friendly { &s.friendly } else { &s.opposing }.effective_health.is_some())
    };
    Ok(Outcome {
        turn: fight.round,
        opponent_player_id: fight.observed_opponent_seat.or(fight.expected_opponent_seat),
        wins: sim.wins,
        ties: sim.ties,
        losses: sim.losses,
        elapsed_ms: start.elapsed().as_millis() as u64,
        unsupported,
        minions,
        damage: sim.damage.distribution.iter().map(|b| (b.damage, b.trials)).collect(),
        lethal_dealt: health_known(false).then_some(sim.lethal),
        lethal_taken: health_known(true).then_some(sim.death),
        line,
        approx,
        duo: false,
        round: None,
    })
}

fn emit(out: &mut impl Write, value: &Value) -> io::Result<()> {
    writeln!(out, "{value}")?;
    out.flush()
}

fn find(line: &[u8], needle: &[u8]) -> Option<usize> {
    line.windows(needle.len()).position(|w| w == needle)
}

/// The GameState line that sets the step to MAIN_START (not MAIN_START_TRIGGERS, not NEXT_STEP).
fn is_main_start(line: &[u8]) -> bool {
    const NEEDLE: &[u8] = b"TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START";
    find(line, b"GameState.").is_some()
        && find(line, NEEDLE).is_some_and(|at| matches!(line.get(at + NEEDLE.len()), None | Some(b' ')))
}

/// A GameState block other than an attack whose source is a card entity other than the shop
/// (Bob, the player placeholder), a cosmetic pet or an unknown entity: in combat, a start-of-combat
/// effect.
fn start_of_combat_block(line: &[u8]) -> bool {
    if find(line, b"GameState.").is_none() {
        return false;
    }
    let Some(at) = find(line, b"BLOCK_START BlockType=") else {
        return false;
    };
    let rest = &line[at..];
    if find(rest, b"BlockType=ATTACK ").is_some() {
        return false;
    }
    let Some(entity) = find(rest, b" Entity=[").map(|e| &rest[e..]) else {
        return false; // GameEntity or a player by name
    };
    let Some(card) = find(entity, b" cardId=").map(|c| &entity[c + 8..]) else {
        return false;
    };
    let id: Vec<u8> = card.iter().copied().take_while(|&b| b != b' ' && b != b']').collect();
    // a cosmetic pet (cardId PET_*, zone COSMETIC) reacts to the fight; it is no effect either
    !id.is_empty() && !id.starts_with(b"TB_BaconShop") && !id.starts_with(b"PET_")
}

/// The GameEntity's tag 3533 dropping to 0: a setup window of a combat has ended (both boards are
/// laid out). Solo combats have one; in Duos a new one opens whenever a partner comes on.
fn setup_window_closed(line: &[u8]) -> bool {
    const NEEDLE: &[u8] = b"TAG_CHANGE Entity=GameEntity tag=3533 value=0";
    find(line, b"GameState.").is_some()
        && find(line, NEEDLE).is_some_and(|at| matches!(line.get(at + NEEDLE.len()), None | Some(b' ')))
}

/// GameState's CREATE_GAME: a game (or, after a reconnect, the same game written anew) begins.
fn is_create_game(line: &[u8]) -> bool {
    line.ends_with(b"GameState.DebugPrintPower() - CREATE_GAME")
}

fn is_combat_turn_line(line: &[u8]) -> bool {
    // "TAG_CHANGE Entity=GameEntity tag=TURN value=<even>": the recruit phase has ended.
    const NEEDLE: &[u8] = b"Entity=GameEntity tag=TURN value=";
    find(line, b"GameState.").is_some() && line.windows(NEEDLE.len()).position(|w| w == NEEDLE).is_some_and(|at| {
        let digits: Vec<u8> = line[at + NEEDLE.len()..].iter().copied().take_while(u8::is_ascii_digit).collect();
        digits.last().is_some_and(|d| (d - b'0') % 2 == 0)
    })
}

fn main() -> ExitCode {
    let args = match parse_args(std::env::args().skip(1)) {
        Ok(args) => args,
        Err(message) => {
            eprintln!("bgsim：{message}");
            return ExitCode::from(2);
        }
    };
    let cards = match File::open(&args.cards) {
        Ok(file) => match bg_card_db::import(BufReader::new(file)) {
            Ok(cards) => cards,
            Err(e) => {
                eprintln!("bgsim：卡表无法解析（{}）：{e:#}", args.cards.display());
                return ExitCode::from(1);
            }
        },
        Err(e) => {
            eprintln!("bgsim：读不到卡表 {}：{e}", args.cards.display());
            return ExitCode::from(1);
        }
    };
    std::panic::set_hook(Box::new(|info| {
        let text = info.to_string().replace('\n', " ");
        eprintln!("bgsim：内部错误，已跳过：{text}");
    }));
    let settings = Settings {
        iterations: args.sims,
        seed: 1,
        time_budget: Some(Duration::from_millis(args.time_limit_ms)),
        precision: None,
    };
    let stdout = io::stdout();
    let mut out = stdout.lock();
    if emit(&mut out, &json!({"type": "ready", "sims": args.sims, "cinder": CINDER})).is_err() {
        return ExitCode::SUCCESS; // nobody is listening
    }
    let mut input = io::stdin().lock();
    let mut tracker = Tracker::default();
    let mut line = Vec::with_capacity(512);
    let mut seen_match = tracker.match_number();
    let mut done = 0_usize; // fights of the current match already handled
    let mut line_no = 0_u64; // log lines read (control lines excluded), plus skips
    let mut simulating = true;
    let mut start_of_combat = false; // a start-of-combat block ran since this combat's MAIN_START
    let mut windows_closed = 0_u32; // setup windows ended since this combat turn began
    let mut duo = duo::Duo::default();
    let mut round_at_start: Option<duo::RoundOdds> = None; // Duos: the round's odds at the first window
    let mut combat_seen_at: Option<(Instant, Option<u32>)> = None; // for --trace
    loop {
        line.clear();
        match input.read_until(b'\n', &mut line) {
            Ok(0) => break,
            Ok(_) => {}
            Err(e) => {
                eprintln!("bgsim：读取标准输入出错：{e}");
                break;
            }
        }
        let bytes = line.strip_suffix(b"\n").unwrap_or(&line);
        let bytes = bytes.strip_suffix(b"\r").unwrap_or(bytes);
        match control(bytes) {
            Some(Ok(Control::Simulate(on))) => {
                simulating = on;
                continue;
            }
            Some(Ok(Control::Skip(n))) => {
                line_no += n;
                continue;
            }
            Some(Err(message)) => {
                eprintln!("bgsim：{message}，已忽略");
                continue;
            }
            None => line_no += 1,
        }
        if is_main_start(bytes) {
            start_of_combat = false;
        } else if start_of_combat_block(bytes) {
            start_of_combat = true;
        }
        let combat_turn = is_combat_turn_line(bytes);
        let window_closed = !combat_turn && setup_window_closed(bytes);
        if combat_turn {
            windows_closed = 0;
            round_at_start = None;
            if args.trace {
                combat_seen_at = Some((Instant::now(), log_clock_ms(bytes)));
            }
        } else if window_closed {
            windows_closed += 1;
        }
        if catch_unwind(AssertUnwindSafe(|| tracker.ingest(bytes))).is_err() {
            continue;
        }
        if tracker.match_number() != seen_match {
            seen_match = tracker.match_number();
            done = 0;
        }
        // Duos: who is who, the board of whoever comes on, and the odds of the round at each window.
        // (Forgotten at CREATE_GAME itself: the log engine counts a new match only some lines later,
        // after the Player blocks that say who the local pair is.)
        if is_create_game(bytes) {
            duo.reset();
            round_at_start = None;
        }
        duo.observe(bytes);
        if tracker.mode().contains("DUO") && duo::attacker_entity(bytes).is_some() {
            let _ = catch_unwind(AssertUnwindSafe(|| duo.attack_begins(&tracker, bytes)));
        }
        if tracker.mode().contains("DUO") && (combat_turn || window_closed) {
            let odds = catch_unwind(AssertUnwindSafe(|| {
                if combat_turn {
                    duo.combat_turn(&tracker, &cards);
                    None
                } else {
                    duo.window_closed(&tracker, &cards, simulating.then_some(settings))
                }
            }))
            .unwrap_or(None);
            match odds {
                // the first window: sent with the first pair's odds, when the fight is recorded
                Some(odds) if odds.stage == 1 => round_at_start = Some(odds),
                Some(odds) => {
                    let outcome = Outcome {
                        turn: tracker.snapshot().map_or(0, |s| s.round),
                        line: line_no,
                        duo: true,
                        round: Some(odds),
                        ..Outcome::default()
                    };
                    if let Some(value) = odds_json(&outcome) {
                        if emit(&mut out, &value).is_err() {
                            return ExitCode::SUCCESS;
                        }
                    }
                }
                None => {}
            }
        }
        let fights = tracker.fights().len();
        done = done.min(fights);
        while done < fights {
            let fight = tracker.fights()[done].clone();
            done += 1;
            if !simulating {
                continue; // catching up on old log content
            }
            // Duos: the fight the log engine records is the first pair of boards (ours or our
            // partner's against the opponent who comes on first); it is simulated like any fight.
            let duo = tracker.mode().contains("DUO");
            if duo && windows_closed > 1 {
                // A partner came on before the first attack: one side's first board was empty, and
                // what the log engine recorded is no longer the first pair. Nothing to say.
                eprintln!("bgsim：第 {} 回合首发一方没有随从，不计算首发对决", fight.round);
                round_at_start = None;
                continue;
            }
            let result = catch_unwind(AssertUnwindSafe(|| simulate(&fight, &cards, settings, line_no, start_of_combat)));
            let outcome = match result {
                Ok(Ok(outcome)) => Outcome { duo, round: round_at_start.take().filter(|_| duo), ..outcome },
                Ok(Err(message)) => {
                    eprintln!("bgsim：第 {} 回合的战斗无法模拟：{message}", fight.round);
                    continue;
                }
                Err(_) => continue,
            };
            let Some(value) = odds_json(&outcome) else {
                eprintln!("bgsim：第 {} 回合的战斗没有完成任何一次模拟", fight.round);
                continue;
            };
            if emit(&mut out, &value).is_err() {
                return ExitCode::SUCCESS;
            }
            if let Some((seen, log_start)) = combat_seen_at.filter(|_| args.trace) {
                let log_after = log_start.zip(log_clock_ms(bytes)).map(|(a, b)| b.wrapping_sub(a) as i64);
                eprintln!(
                    "bgsim trace: turn={} line={} approx={} wall_after_combat_start_ms={} log_after_combat_start_ms={} sim_ms={} backfill_revision={}",
                    outcome.turn,
                    outcome.line,
                    outcome.approx,
                    seen.elapsed().as_millis(),
                    log_after.map_or("?".into(), |ms| ms.to_string()),
                    outcome.elapsed_ms,
                    fight.lookahead_revision
                );
            }
        }
    }
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(list: &[&str]) -> Result<Args, String> {
        parse_args(list.iter().map(|s| s.to_string()))
    }

    #[test]
    fn parses_defaults() {
        let a = args(&["--cards", "/x/cards.json"]).unwrap();
        assert_eq!(
            a,
            Args { cards: PathBuf::from("/x/cards.json"), sims: 20000, time_limit_ms: 1500, trace: false }
        );
    }

    #[test]
    fn parses_every_option() {
        let a = args(&["--sims", "500", "--cards", "c.json", "--time-limit-ms", "80", "--trace"]).unwrap();
        assert_eq!(a, Args { cards: PathBuf::from("c.json"), sims: 500, time_limit_ms: 80, trace: true });
    }

    #[test]
    fn rejects_bad_command_lines() {
        for bad in [
            &[][..],
            &["--sims", "100"],
            &["--cards"],
            &["--cards", "c.json", "--sims"],
            &["--cards", "c.json", "--sims", "0"],
            &["--cards", "c.json", "--sims", "abc"],
            &["--cards", "c.json", "--sims", "1000001"],
            &["--cards", "c.json", "--time-limit-ms", "0"],
            &["--cards", "c.json", "--time-limit-ms", "-5"],
            &["--cards", "c.json", "--what"],
            &["c.json"],
        ] {
            let err = args(bad).unwrap_err();
            assert!(err.contains("用法"), "{bad:?} -> {err}");
        }
    }

    #[test]
    fn basis_points_always_sum_to_10000() {
        assert_eq!(basis_points([1, 1, 1]), [3333, 3333, 3334]);
        assert_eq!(basis_points([2, 1, 1]), [5000, 2500, 2500]);
        assert_eq!(basis_points([0, 0, 7]), [0, 0, 10000]);
        // 414.5 and 3372.5: equal remainders, the later outcome takes the unit
        assert_eq!(basis_points([12426, 829, 6745]), [6213, 414, 3373]);
        for counts in [[1, 2, 3], [9505, 1071, 9424], [34, 260, 19706], [1, 0, 0], [6, 6, 7]] {
            assert_eq!(basis_points(counts).iter().sum::<u32>(), 10000, "{counts:?}");
        }
    }

    #[test]
    fn setup_window_end_is_the_game_entity_tag_3533_going_to_zero() {
        let p = "D 16:25:07.4321260 GameState.DebugPrintPower() -     ";
        assert!(setup_window_closed(format!("{p}TAG_CHANGE Entity=GameEntity tag=3533 value=0 ").as_bytes()));
        assert!(setup_window_closed(format!("{p}TAG_CHANGE Entity=GameEntity tag=3533 value=0").as_bytes()));
        assert!(!setup_window_closed(format!("{p}TAG_CHANGE Entity=GameEntity tag=3533 value=1 ").as_bytes()));
        assert!(!setup_window_closed(format!("{p}TAG_CHANGE Entity=GameEntity tag=3533 value=01 ").as_bytes()));
        assert!(!setup_window_closed(b"D 16:25:07.4 PowerTaskList.DebugPrintPower() -     TAG_CHANGE Entity=GameEntity tag=3533 value=0 "));
    }

    #[test]
    fn a_duos_line_says_so_and_gives_no_damage_or_lethal() {
        let v = odds_json(&Outcome { duo: true, ..outcome() }).unwrap();
        assert_eq!(v["duo"], json!(true));
        assert!(v.get("damage_dealt").is_none() && v.get("lethal_taken").is_none());
        assert_eq!(v["win"], odds_json(&outcome()).unwrap()["win"]);
        assert!(odds_json(&outcome()).unwrap().get("duo").is_none());
    }

    #[test]
    fn a_duos_line_with_odds_for_the_round_leads_with_them_and_keeps_the_first_pairs() {
        let round = duo::RoundOdds { wins: 30, ties: 10, losses: 60, stage: 1, own_reserve_age: Some(0),
                                     opp_reserve_age: Some(3), minions: vec!["BG1".into()], unsure: Vec::new() };
        let v = odds_json(&Outcome { duo: true, round: Some(round.clone()), ..outcome() }).unwrap();
        assert_eq!((&v["win"], &v["tie"], &v["loss"]), (&json!(0.3), &json!(0.1), &json!(0.6)));
        assert_eq!((&v["scope"], &v["stage"], &v["sims"]), (&json!("round"), &json!(1), &json!(100)));
        assert_eq!((&v["reserve_age_own"], &v["reserve_age_opp"]), (&json!(0), &json!(3)));
        assert_eq!(v["front"]["win"], odds_json(&outcome()).unwrap()["win"]);
        assert_eq!(v["minions"], json!(["BG1"]));
        // later in the fight: no first pair any more, and nobody left in reserve
        // the round's own list of what makes it unsure replaces the first pair's
        assert_eq!(v["unsupported"], json!([]));
        let late = duo::RoundOdds { stage: 3, own_reserve_age: None, opp_reserve_age: None, unsure: vec!["BG27_556".into()], ..round };
        let v = odds_json(&Outcome { turn: 7, line: 9, duo: true, round: Some(late), ..Outcome::default() }).unwrap();
        assert_eq!(v["unsupported"], json!(["BG27_556"]));
        assert!(v.get("front").is_none() && v.get("reserve_age_own").is_none() && v.get("reserve_age_opp").is_none());
        assert_eq!((&v["scope"], &v["stage"], &v["turn"]), (&json!("round"), &json!(3), &json!(7)));
        // a Duos line without odds for the round is the first pair's
        assert_eq!(odds_json(&Outcome { duo: true, ..outcome() }).unwrap()["scope"], json!("front"));
        assert!(odds_json(&Outcome { duo: true, ..Outcome::default() }).is_none());
    }

    fn outcome() -> Outcome {
        Outcome {
            turn: 7,
            opponent_player_id: Some(3),
            wins: 12426,
            ties: 829,
            losses: 6745,
            elapsed_ms: 93,
            unsupported: vec!["BG37_123".into()],
            minions: vec!["BG37_123".into(), "BG26_800".into()],
            damage: vec![(-14, 45), (-3, 6700), (0, 829), (5, 12000), (19, 426)],
            lethal_dealt: Some(0),
            lethal_taken: Some(240),
            line: 4321,
            approx: false,
            duo: false,
            round: None,
        }
    }

    #[test]
    fn odds_line_carries_the_input_line_and_flags_approximations() {
        let v = odds_json(&outcome()).unwrap();
        assert_eq!(v["line"], 4321);
        assert!(v.get("approx").is_none());
        let v = odds_json(&Outcome { approx: true, ..outcome() }).unwrap();
        assert_eq!(v["approx"], true);
    }

    #[test]
    fn start_of_combat_blocks_are_those_of_card_entities_other_than_the_shop() {
        let p = "D 22:00:00.0000000 GameState.DebugPrintPower() - ";
        let block = |entity: &str, kind: &str| format!("{p}BLOCK_START BlockType={kind} Entity={entity} EffectCardId= EffectIndex=0");
        let minion = "[entityName=Some Name id=30 zone=PLAY zonePos=1 cardId=BG28_309 player=1]";
        assert!(start_of_combat_block(block(minion, "TRIGGER").as_bytes()));
        assert!(!start_of_combat_block(block(minion, "ATTACK").as_bytes()));
        for system in ["GameEntity", "SomePlayer", "[entityName=Bob id=67 zone=PLAY zonePos=0 cardId=TB_BaconShopBob player=9]",
                       "[entityName=x id=5 zone=PLAY zonePos=0 cardId=TB_BaconShop_8P_PlayerE player=1]",
                       "[entityName=x id=145 zone=COSMETIC zonePos=0 cardId=PET_4_3 player=12]",
                       "[entityName=UNKNOWN ENTITY [cardType=INVALID] id=70 zone=SETASIDE zonePos=0 cardId= player=1]"] {
            assert!(!start_of_combat_block(block(system, "TRIGGER").as_bytes()), "{system}");
        }
        let pt = format!("D 22:00:00.0000000 PowerTaskList.DebugPrintPower() - BLOCK_START BlockType=TRIGGER Entity={minion}");
        assert!(!start_of_combat_block(pt.as_bytes()));
    }

    #[test]
    fn combat_main_start_is_the_exact_step() {
        let p = "D 22:00:00.0000000 GameState.DebugPrintPower() - ";
        assert!(is_main_start(format!("{p}TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START ").as_bytes()));
        assert!(is_main_start(format!("{p}TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START").as_bytes()));
        assert!(!is_main_start(format!("{p}TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START_TRIGGERS ").as_bytes()));
        assert!(!is_main_start(format!("{p}    TAG_CHANGE Entity=GameEntity tag=NEXT_STEP value=MAIN_START ").as_bytes()));
    }

    #[test]
    fn control_lines_start_with_a_nul_byte() {
        assert_eq!(control(b"\0sim off"), Some(Ok(Control::Simulate(false))));
        assert_eq!(control(b"\0sim on"), Some(Ok(Control::Simulate(true))));
        assert_eq!(control(b"\0skip 120"), Some(Ok(Control::Skip(120))));
        assert!(matches!(control(b"\0skip x"), Some(Err(_))));
        assert!(matches!(control(b"\0hello"), Some(Err(_))));
        assert_eq!(control(b"D 10:00:00.0000000 GameState.DebugPrintPower() - sim off"), None);
        assert_eq!(control(b""), None);
    }

    #[test]
    fn odds_line_has_the_protocol_fields() {
        let v = odds_json(&outcome()).unwrap();
        assert_eq!(v["type"], "odds");
        assert_eq!(v["turn"], 7);
        assert_eq!(v["opponent_player_id"], 3);
        assert_eq!(v["win"], 0.6213);
        assert_eq!(v["tie"], 0.0414);
        assert_eq!(v["loss"], 0.3373);
        assert_eq!(v["sims"], 20000);
        assert_eq!(v["elapsed_ms"], 93);
        assert_eq!(v["unsupported"], json!(["BG37_123"]));
        assert_eq!(v["minions"], json!(["BG37_123", "BG26_800"]));
        // dealt: (5*12000 + 19*426) / 12426 = 5.48...; taken: (14*45 + 3*6700) / 6745 = 3.07...
        // p10 / p90 by nearest rank: dealt ranks 1243 and 11184 of 12426 both fall on 5; taken 675 and 6071 of 6745 on 3
        assert_eq!(v["damage_dealt"], json!({"mean": 5.5, "min": 5, "max": 19, "p10": 5, "p90": 5}));
        assert_eq!(v["damage_taken"], json!({"mean": 3.1, "min": 3, "max": 14, "p10": 3, "p90": 3}));
        assert_eq!(v["lethal_dealt"], 0.0);
        assert_eq!(v["lethal_taken"], 0.012);
        let line = serde_json::to_string(&v).unwrap();
        assert!(!line.contains('\n'));
        assert!(line.contains("\"win\":0.6213"), "{line}");
    }

    #[test]
    fn odds_line_leaves_out_what_is_unknown() {
        let mut o = outcome();
        o.opponent_player_id = None;
        o.lethal_dealt = None;
        o.lethal_taken = None;
        o.wins = 0;
        o.ties = 0;
        o.losses = 1;
        o.damage = vec![(-4, 1)];
        o.unsupported.clear();
        let v = odds_json(&o).unwrap();
        let keys: Vec<_> = v.as_object().unwrap().keys().cloned().collect();
        for absent in ["opponent_player_id", "lethal_dealt", "lethal_taken", "damage_dealt"] {
            assert!(!keys.iter().any(|k| k == absent), "{absent} in {keys:?}");
        }
        assert_eq!(v["damage_taken"], json!({"mean": 4.0, "min": 4, "max": 4, "p10": 4, "p90": 4}));
        assert_eq!((v["win"].as_f64(), v["tie"].as_f64(), v["loss"].as_f64()), (Some(0.0), Some(0.0), Some(1.0)));
        assert_eq!(v["sims"], 1);
        assert_eq!(v["unsupported"], json!([]));
    }

    fn spread(damage: Vec<(i16, u32)>) -> (Value, Value) {
        let wins = damage.iter().filter(|d| d.0 > 0).map(|d| d.1).sum();
        let losses = damage.iter().filter(|d| d.0 < 0).map(|d| d.1).sum();
        let o = Outcome { wins, losses, ties: 1, damage, ..outcome() };
        let v = odds_json(&o).unwrap();
        (v["damage_dealt"].clone(), v["damage_taken"].clone())
    }

    #[test]
    fn damage_percentiles_are_nearest_rank_over_the_trials_of_each_side() {
        // Ten wins dealing 1..=10 (listed out of order, one value split over two buckets), no loss.
        let (dealt, taken) = spread(vec![(7, 1), (3, 1), (10, 1), (1, 1), (0, 4), (5, 1), (2, 1), (9, 1),
                                         (8, 1), (4, 1), (6, 1)]);
        assert_eq!((dealt["p10"].clone(), dealt["p90"].clone()), (json!(1), json!(9)));
        assert_eq!(taken, Value::Null, "all won: no damage_taken");
        // Weighted: 100 losses taking 2, 1 loss taking 30; 3 wins dealing 4 and 1 dealing 11.
        let (dealt, taken) = spread(vec![(-2, 100), (-30, 1), (4, 3), (11, 1)]);
        assert_eq!((dealt["p10"].clone(), dealt["p90"].clone()), (json!(4), json!(11)));
        assert_eq!((taken["p10"].clone(), taken["p90"].clone()), (json!(2), json!(2)));
        // the range leaves the rare trial out; min and max do not
        assert_eq!((taken["min"].clone(), taken["max"].clone()), (json!(2), json!(30)));
        assert_eq!((dealt["min"].clone(), dealt["max"].clone()), (json!(4), json!(11)));
        // 9 losses taking 1, 1 taking 20: rank ceil(90 * 10 / 100) = 9 is still 1; 10 + 1 more moves it.
        let (_, taken) = spread(vec![(-1, 9), (-20, 1)]);
        assert_eq!((taken["p10"].clone(), taken["p90"].clone()), (json!(1), json!(1)));
        let (_, taken) = spread(vec![(-1, 8), (-20, 2)]);
        assert_eq!((taken["p10"].clone(), taken["p90"].clone()), (json!(1), json!(20)));
    }

    #[test]
    fn damage_percentiles_of_a_single_point_and_of_one_sided_results() {
        let (dealt, taken) = spread(vec![(6, 500)]);
        assert_eq!(dealt, json!({"mean": 6.0, "min": 6, "max": 6, "p10": 6, "p90": 6}));
        assert_eq!(taken, Value::Null);
        let (dealt, taken) = spread(vec![(-9, 1)]);
        assert_eq!(dealt, Value::Null, "all lost: no damage_dealt");
        assert_eq!(taken, json!({"mean": 9.0, "min": 9, "max": 9, "p10": 9, "p90": 9}));
        let (dealt, taken) = spread(vec![(0, 10)]);
        assert_eq!((dealt, taken), (Value::Null, Value::Null), "all tied");
    }

    /// A fight whose first-attack snapshot and start snapshot both hold one card in each hand,
    /// every one logged with its card id (the opponent's with an enchantment), as the log
    /// itself carries them: FULL_ENTITY with a CardID, then HIDE_ENTITY into the hand.
    fn fight_with_hands() -> Combat {
        let card = |id: u32, card: &str, enchantments: Value| {
            json!({"entity_id": id, "card_id": card, "zone": "HAND", "tags": {"ZONE": "HAND"},
                   "enchantments": enchantments})
        };
        let snapshot = json!({
            "friendly": {"seat": 1, "hand": [card(5, "MY_CARD", json!([]))]},
            "opposing": {"seat": 2, "hand": [
                card(9, "THEIR_CARD", json!([{"entity_id": 10, "card_id": "THEIR_BUFF"}])),
                card(11, "THEIR_OTHER", json!([]))],
                "logged_entities": [card(9, "THEIR_CARD", json!([])),
                                    {"entity_id": 12, "card_id": "THEIR_MINION", "zone": "PLAY"}]},
        });
        let setup = serde_json::to_value(bg_state_engine::CombatSetup::default()).unwrap();
        serde_json::from_value(json!({
            "round": 3, "clock": "22:00:00", "friendly": [], "opposing": [], "snapshot": snapshot,
            "start": {"clock": "22:00:00", "friendly": [], "opposing": [], "setup": setup, "snapshot": snapshot},
        }))
        .unwrap()
    }

    #[test]
    fn the_identity_of_the_opponents_hand_reaches_the_simulator_unchanged() {
        let recorded = fight_with_hands();
        let fight = start_position(&recorded);
        assert_eq!(serde_json::to_value(fight).unwrap(), serde_json::to_value(&recorded).unwrap());
        let start = fight.start.as_deref().unwrap().snapshot.as_deref().unwrap();
        for snap in [start, fight.snapshot.as_deref().unwrap()] {
            let theirs: Vec<_> = snap.opposing.hand.iter().map(|c| c.card_id.as_deref()).collect();
            assert_eq!(theirs, [Some("THEIR_CARD"), Some("THEIR_OTHER")]);
            assert_eq!(snap.opposing.hand[0].enchantments[0].card_id.as_deref(), Some("THEIR_BUFF"));
            assert_eq!(snap.friendly.hand[0].card_id.as_deref(), Some("MY_CARD"));
        }
    }

    #[test]
    fn minions_cinder_does_not_fully_simulate_are_listed_once_each() {
        let card = |id: &str, dbf: u32, mechanics: &[&str]| {
            json!({"id": id, "dbfId": dbf, "name": id, "type": "MINION", "set": "BATTLEGROUNDS", "techLevel": 6,
                   "attack": 1, "health": 1, "mechanics": mechanics, "isBattlegroundsPoolMinion": true})
        };
        let cards = bg_card_db::import(
            json!([
                // Timewarped Graverobber: the stored minion is not in the log (not simulated).
                card("BG37_Giant_825", 900001, &[]),
                card("BG37_883", 900002, &["END_OF_TURN_TRIGGER"]), // Wave Watcher: recruit-only
                card("BG19_010", 900003, &["DEATHRATTLE"]), // Sewer Rat: simulated
            ])
            .to_string()
            .as_bytes(),
        )
        .unwrap();
        let minion = |id: u32, card: &str| json!({"entity_id": id, "card_id": card, "position": 1, "attack": 1,
                                                  "health": 1, "keywords": [], "golden": false});
        let friendly = json!([minion(1, "BG19_010"), minion(2, "BG37_Giant_825")]);
        // BG_NOT_A_CARD stands for a card cinder's table does not know yet.
        let opposing = json!([minion(3, "BG37_883"), minion(4, "BG37_Giant_825"), minion(5, "BG_NOT_A_CARD")]);
        let setup = serde_json::to_value(bg_state_engine::CombatSetup::default()).unwrap();
        let fight: Combat = serde_json::from_value(json!({
            "round": 3, "clock": "22:00:00", "friendly": friendly, "opposing": opposing,
            "start": {"clock": "22:00:00", "friendly": friendly, "opposing": opposing, "setup": setup},
        }))
        .unwrap();
        assert_eq!(unmodeled_minions(&fight, &cards), ["BG37_Giant_825", "BG_NOT_A_CARD"]);
    }

    #[test]
    fn no_odds_line_without_completed_trials() {
        let o = Outcome { turn: 3, ..Outcome::default() };
        assert!(odds_json(&o).is_none());
    }

    #[test]
    fn log_clock_is_read_from_the_line_prefix() {
        assert_eq!(log_clock_ms(b"D 21:57:38.1234567 GameState.DebugPrintPower() - x"), Some(79_058_123));
        assert_eq!(log_clock_ms(b"GameState without a clock"), None);
    }
}
