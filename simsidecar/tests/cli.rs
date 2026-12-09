//! End-to-end checks of the bgsim binary through its stdin/stdout protocol.

use serde_json::Value;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};

fn bgsim(args: &[&str], input: &[u8]) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_bgsim"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("spawn bgsim");
    // A child that exits early (fatal error) closes its stdin: ignore the broken pipe.
    let _ = child.stdin.take().unwrap().write_all(input);
    child.wait_with_output().expect("wait for bgsim")
}

fn temp_file(name: &str, contents: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("bgsim-test-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join(name);
    std::fs::write(&path, contents).unwrap();
    path
}

fn json_lines(out: &Output) -> Vec<Value> {
    String::from_utf8(out.stdout.clone())
        .unwrap()
        .lines()
        .map(|line| serde_json::from_str(line).unwrap_or_else(|e| panic!("not JSON: {line}: {e}")))
        .collect()
}

#[test]
fn missing_card_table_is_fatal_with_a_chinese_message() {
    let out = bgsim(&["--cards", "/no/such/cards.json"], b"");
    assert!(!out.status.success());
    let err = String::from_utf8(out.stderr).unwrap();
    assert!(err.contains("读不到卡表"), "{err}");
    assert!(out.stdout.is_empty());
}

#[test]
fn bad_command_line_is_rejected() {
    let out = bgsim(&["--sims", "0"], b"");
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8(out.stderr).unwrap().contains("用法"));
}

#[test]
fn says_ready_then_survives_garbage_and_exits_at_end_of_input() {
    let cards = temp_file(
        "one_card.json",
        r#"[{"id":"BG_TEST_001","dbfId":1,"name":"Test","set":"BATTLEGROUNDS","type":"MINION","attack":1,"health":1,"techLevel":1}]"#,
    );
    let garbage = "not a log line\n\u{0}\u{1}\u{2}\nD 12:00:00.0000000 GameState.DebugPrintPower() - TAG_CHANGE Entity=[x\n\
                   D 12:00:00.0000000 GameState.DebugPrintPower() - BLOCK_END\n";
    let mut input = garbage.as_bytes().to_vec();
    input.extend_from_slice(&[0xff, 0xfe, b'\n']); // not UTF-8
    let out = bgsim(&["--cards", cards.to_str().unwrap(), "--sims", "100"], &input);
    assert!(out.status.success(), "{:?}", out);
    let lines = json_lines(&out);
    assert_eq!(lines, vec![serde_json::json!({"type": "ready", "sims": 100, "cinder": "f43b1499"})]);
}

fn en_cards() -> Option<PathBuf> {
    let path = std::env::var_os("BGSIM_CARDS").map(PathBuf::from).or_else(|| {
        std::env::var_os("HOME").map(|home| Path::new(&home).join("Library/Application Support/bgpanel/cards_enUS.json"))
    })?;
    path.is_file().then_some(path)
}

/// The public sample log (build 254477, scrubbed, GameState only) holds 14 fights with a
/// pre-combat start, but its GameEntity never logs the combat damage cap, which cinder's
/// strict pre-combat mode requires: every fight is reported on stderr and none gets odds.
/// The program must still read the whole file, keep stdout clean JSON and exit 0.
#[test]
fn public_sample_log_is_read_to_the_end() {
    let log = Path::new(env!("CARGO_MANIFEST_DIR")).join("../bgpanel/tests/fixtures/real/b254477_solo.log");
    let (Ok(input), Some(cards)) = (std::fs::read(&log), en_cards()) else {
        eprintln!("skipped: sample log or enUS card table missing");
        return;
    };
    let out = bgsim(&["--cards", cards.to_str().unwrap(), "--sims", "2000"], &input);
    assert!(out.status.success());
    let lines = json_lines(&out);
    assert_eq!(lines[0]["type"], "ready");
    for odds in &lines[1..] {
        assert_eq!(odds["type"], "odds");
        let sum: f64 = ["win", "tie", "loss"].iter().map(|k| odds[*k].as_f64().unwrap()).sum();
        assert!((sum - 1.0).abs() < 1e-3);
    }
    let err = String::from_utf8(out.stderr).unwrap();
    let skipped = err.lines().filter(|l| l.contains("的战斗无法模拟")).count();
    assert_eq!(lines.len() - 1 + skipped, 14, "{err}");
    assert_eq!(lines.len(), 1, "cinder now scores this sample: tighten this test to expect odds");
}

// ---- a synthetic log: per game one fight that the simulator can score ----

/// What happens between the combat's MAIN_START and its first attack.
#[derive(Clone, Copy)]
enum Opening {
    /// Nothing: no start-of-combat effect.
    Quiet,
    /// A minion's start-of-combat trigger that buffs it (the start position differs from the board
    /// at the first attack, so cinder captured it before the effect).
    Buff,
    /// A minion's start-of-combat trigger that changes nothing on the boards: from the outside this
    /// cannot be told apart from cinder capturing the start only at the first attack.
    NoVisibleChange,
}

/// One small Battlegrounds game whose turn-1 fight is a sure win (a 7/4 against a 2/3).
fn synthetic_game(opening: Opening) -> Vec<String> {
    let p = |clock: &str, body: &str| format!("D {clock} GameState.DebugPrintPower() - {body}");
    let mut out = vec![
        p("10:00:00.0000000", "CREATE_GAME"),
        p("10:00:00.0000000", "GameEntity EntityID=1"),
        p("10:00:00.0000000", "tag=BACON_COMBAT_DAMAGE_CAP value=5"),
        p("10:00:00.0000000", "tag=BACON_COMBAT_DAMAGE_CAP_ENABLED value=1"),
        p("10:00:00.0000000", "Player EntityID=2 PlayerID=1"),
        p("10:00:00.0000000", "tag=HERO_ENTITY value=10"),
        p("10:00:00.0000000", "Player EntityID=3 PlayerID=9"),
        p("10:00:00.0000000", "tag=HERO_ENTITY value=11"),
        "D 10:00:00.0000000 GameState.DebugPrintGame() - GameType=GT_BATTLEGROUNDS".into(),
        "D 10:00:00.0000000 GameState.DebugPrintGame() - PlayerID=1, PlayerName=Test".into(),
    ];
    let entity = |id: u32, card: &str, controller: u32, tags: &[&str]| {
        let mut lines = vec![p("10:00:04.0000000", &format!("FULL_ENTITY - Creating ID={id} CardID={card}"))];
        let base = [format!("tag=CONTROLLER value={controller}"), "tag=ZONE value=PLAY".into()];
        lines.extend(base.iter().map(|t| p("10:00:04.0000000", t)));
        lines.extend(tags.iter().map(|t| p("10:00:04.0000000", t)));
        lines
    };
    out.extend(entity(10, "BG_TEST_HERO_A", 1, &["tag=CARDTYPE value=HERO", "tag=PLAYER_TECH_LEVEL value=3", "tag=HEALTH value=30"]));
    out.push(p("10:00:04.0000000", "TAG_CHANGE Entity=GameEntity tag=TURN value=2"));
    out.extend(entity(11, "BG_TEST_HERO_B", 9, &["tag=CARDTYPE value=HERO", "tag=PLAYER_TECH_LEVEL value=2",
        "tag=HEALTH value=30", "tag=BACON_COMBAT_PHASE_HERO value=1"]));
    out.extend(entity(30, "BG_TEST_A", 1, &["tag=CARDTYPE value=MINION", "tag=ZONE_POSITION value=1",
        "tag=ATK value=7", "tag=HEALTH value=4", "tag=TECH_LEVEL value=1"]));
    out.extend(entity(31, "BG_TEST_B", 9, &["tag=CARDTYPE value=MINION", "tag=ZONE_POSITION value=1",
        "tag=ATK value=2", "tag=HEALTH value=3", "tag=TECH_LEVEL value=1"]));
    out.push(p("10:00:04.1000000", "TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START"));
    if !matches!(opening, Opening::Quiet) {
        out.push(p("10:00:04.2000000", "BLOCK_START BlockType=TRIGGER Entity=[entityName=BG_TEST_A id=30 zone=PLAY zonePos=1 \
            cardId=BG_TEST_A player=1] EffectCardId= EffectIndex=0 Target=0 SubOption=-1"));
        if matches!(opening, Opening::Buff) {
            out.push(p("10:00:04.2000000", "TAG_CHANGE Entity=30 tag=ATK value=8"));
        }
        out.push(p("10:00:04.2000000", "BLOCK_END"));
    }
    for body in [
        "BLOCK_START BlockType=ATTACK Entity=30 EffectCardId= Target=31 SubOption=-1",
        "TAG_CHANGE Entity=31 tag=ZONE value=GRAVEYARD",
        "BLOCK_END",
        "BLOCK_START BlockType=ATTACK Entity=10 EffectCardId= Target=0 SubOption=-1",
        "BLOCK_END",
        "TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE",
    ] {
        out.push(p("10:00:05.0000000", body));
    }
    out
}

fn synthetic_cards() -> PathBuf {
    let minion = |id: &str, dbf: u32| format!(
        r#"{{"id":"{id}","dbfId":{dbf},"name":"{id}","set":"BATTLEGROUNDS","type":"MINION","attack":1,"health":1,"techLevel":1,"isBattlegroundsPoolMinion":true}}"#);
    let hero = |id: &str, dbf: u32| format!(r#"{{"id":"{id}","dbfId":{dbf},"name":"{id}","set":"BATTLEGROUNDS","type":"HERO","health":30}}"#);
    temp_file("synthetic_cards.json", &format!("[{},{},{},{}]",
        minion("BG_TEST_A", 1), minion("BG_TEST_B", 2), hero("BG_TEST_HERO_A", 3), hero("BG_TEST_HERO_B", 4)))
}

fn run_synthetic(lines: &[String]) -> Vec<Value> {
    let input = lines.iter().map(|l| format!("{l}\n")).collect::<String>();
    let out = bgsim(&["--cards", synthetic_cards().to_str().unwrap(), "--sims", "200"], input.as_bytes());
    assert!(out.status.success(), "{out:?}");
    json_lines(&out).into_iter().filter(|v| v["type"] == "odds").collect()
}

fn index_of(lines: &[String], needle: &str, nth: usize) -> u64 {
    // 1-based index among the log lines (control lines excluded) of the nth line containing needle
    let data: Vec<&String> = lines.iter().filter(|l| !l.starts_with('\0')).collect();
    let pos = data.iter().enumerate().filter(|(_, l)| l.contains(needle)).nth(nth).unwrap().0;
    pos as u64 + 1
}

#[test]
fn every_fight_gets_one_odds_line_tagged_with_the_line_that_triggered_it() {
    let lines: Vec<String> = [synthetic_game(Opening::Buff), synthetic_game(Opening::Buff)].concat();
    let odds = run_synthetic(&lines);
    assert_eq!(odds.len(), 2, "{odds:?}");
    for (k, o) in odds.iter().enumerate() {
        assert_eq!(o["turn"], 1);
        assert_eq!(o["win"], 1.0);
        assert_eq!(o["line"], index_of(&lines, "BlockType=ATTACK Entity=30", k));
    }
}

#[test]
fn sim_off_keeps_reading_but_emits_nothing_until_sim_on() {
    let first = synthetic_game(Opening::Buff);
    let lines: Vec<String> = [vec!["\0sim off".to_string()], first, vec!["\0sim on".to_string()], synthetic_game(Opening::Buff)].concat();
    let odds = run_synthetic(&lines);
    assert_eq!(odds.len(), 1, "{odds:?}");
    // control lines are not counted: the odds name the second game's first attack
    assert_eq!(odds[0]["line"], index_of(&lines, "BlockType=ATTACK Entity=30", 1));
}

#[test]
fn skip_control_advances_the_line_index() {
    let lines: Vec<String> = [vec!["\0skip 1000".to_string()], synthetic_game(Opening::Buff)].concat();
    let odds = run_synthetic(&lines);
    assert_eq!(odds[0]["line"], 1000 + index_of(&lines, "BlockType=ATTACK Entity=30", 0));
}

#[test]
fn unknown_control_lines_are_reported_and_ignored() {
    let lines: Vec<String> = [vec!["\0bogus".to_string()], synthetic_game(Opening::Buff)].concat();
    let odds = run_synthetic(&lines);
    assert_eq!(odds.len(), 1);
    assert_eq!(odds[0]["line"], index_of(&lines, "BlockType=ATTACK Entity=30", 0));
}

#[test]
fn a_start_that_may_already_hold_start_of_combat_effects_is_flagged_as_approximate() {
    let quiet = run_synthetic(&synthetic_game(Opening::Quiet));
    let buffed = run_synthetic(&synthetic_game(Opening::Buff));
    let unclear = run_synthetic(&synthetic_game(Opening::NoVisibleChange));
    assert_eq!((quiet.len(), buffed.len(), unclear.len()), (1, 1, 1));
    assert!(quiet[0].get("approx").is_none(), "{quiet:?}");
    assert!(buffed[0].get("approx").is_none(), "{buffed:?}");
    assert_eq!(unclear[0]["approx"], true);
}
