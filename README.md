# Tavern Ledger

English | [简体中文](README.zh-CN.md)

An overlay for Hearthstone Battlegrounds on macOS (酒馆账本). It only reads the log files the game writes locally, and only shows what you have already seen: it keeps on screen what the game showed you and then took away, and adds combat odds and pick statistics.

This is an unofficial fan project and is not affiliated with Blizzard Entertainment.

## Install: three lines at most

For an Apple-silicon Mac (M1 or later, macOS 13 or later). Open Terminal and paste the commands below.

**Line 1: the overlay.** Wait a minute or two. No administrator password needed:

```bash
curl -fsSL https://raw.githubusercontent.com/Perfectionist1221/tavern-ledger/main/install.sh | bash
```

Then open Hearthstone and start a Battlegrounds game. **No terminal after that**: the overlay appears when Hearthstone starts, updates itself when there is a new release, and quits when Hearthstone quits. If you do not want the unplug feature, you are done.

**Lines 2 and 3: one-key unplug (optional).** It changes the system firewall, so it is installed separately and asks for your login password. First the system command line tools (a window pops up; click Install and wait a few minutes):

```bash
xcode-select --install
```

Then the unplug helper; restart Hearthstone afterwards:

```bash
sudo bash ~/Library/Application\ Support/TavernLedger/app/tools/install_unplug.sh
```

Line 1 downloads a prebuilt package (no Xcode, Python or Rust needed), turns on Hearthstone's game logging, and adds a login item that follows Hearthstone. Calibration, uninstalling and troubleshooting are in [INSTALL.zh-CN.md](INSTALL.zh-CN.md) (in Chinese); the risks of unplugging are in the unplug section below.

## At a glance

**The four main things**

- **It remembers what you have seen.** For every opponent: the board from your last fight against them, their tavern tier curve and triples, your record against them, how many cards they hold. Hover a portrait to see it.
- **Combat odds.** Each fight is simulated 20,000 times: chances to win, tie and lose, a damage range and lethal chances.
- **Opponent ratings.** Once you have fought someone, their leaderboard rating is shown beside their portrait.
- **One-key disconnect** (optional). Skips the combat animation; everything recorded of the game so far is kept over the reconnect.

**And also**

- At hero selection: average placement, pick rate, top-four rate and win rate above each offered hero.
- In the timewarped tavern: the effect of each card on final placement.
- A prediction of the opponent of the fight after next: the player when it is certain, the candidates otherwise, with a note when a ghost fight is possible.
- A warning when an opponent's board has probably changed (they have upgraded or tripled since you fought them).
- Duos: a card for your teammate and for every opponent, and an estimate of the odds for the whole round.
- Every game is archived and can be replayed and checked afterwards.
- It starts and updates with Hearthstone: open the game and it is there, quit the game and it is gone.

**What is different from other trackers**

- **It only reads the log.** It does not read game memory and never sends input to the game.
- **No spoilers.** The log knows the result before the animation shows it; health, placement and results only update once the animation is over.
- **It says when it is not sure.** Fights it cannot simulate reliably are marked, the duos odds are called an estimate, and a card whose text has changed since it was checked is flagged.
- **Nothing about a game leaves the machine.** Ratings are looked up by downloading the whole leaderboard and matching names locally; no opponent's name is sent anywhere.
- **It does not decide for you.** It gives information, never advice on what to pick.

**The shortcomings, up front**

- macOS only.
- An opponent's rating is only available after the first fight against them, and is matched by name: for a shared name it can only give a range.
- In duos the odds for the round are an estimate at the start of a fight and tend to be too rosy; they become dependable once someone has come on.
- Portrait positions depend on the screen and need calibrating once.

A step-by-step guide for a first install is in [INSTALL.zh-CN.md](INSTALL.zh-CN.md) (in Chinese).

## Principles

- It only reads the log files the game writes on this machine. It does not read game memory.
- It never sends input to the game and never makes decisions for the player.
- It does not send opponents' names or any match content to third parties. The only outbound requests are three kinds of anonymous downloads: card data and card art (HearthstoneJSON), hero and timewarped-card statistics and the composition list (Firestone's public files), and Blizzard's public Battlegrounds leaderboards, fetched whole (a request says only the region, the mode, the season and a page number) and matched against names on this machine. At startup it also asks this repository's remote once (`git fetch`) whether there is a newer version; nothing about any game is sent.
- The overlay never shows the names of cards in an opponent's hand, only how many there are. The combat simulation does use the opponent hand contents found in the log (see "Combat odds" below).

## Features in detail

**Opponent card.** Hover a portrait in the leaderboard on the left and a card for that player appears at the top of the screen.

- Tavern tier curve: the turn of each upgrade, with gold diamonds marking triples.
- The board from your last fight against them: minion art, stats, golden, divine shield, taunt, and keywords such as reborn, windfury, venomous and stealth. The title says how many turns ago it was and which tier they were on, and flags the board as possibly outdated when they have changed since.
- Your win, loss and tie record against them, and how many cards they hold.
- For eliminated players, the turn they were knocked out.

**Always on screen**

- A small tier flag next to every living opponent's portrait.
- A combat odds bar during fights: the fight is simulated 20,000 times to give win, tie and loss percentages, a damage range and lethal chances. Fights that cannot be simulated reliably are marked with an amber warning.

**Statistics when choosing**

- Hero selection: a tag above each offered hero with average placement, pick rate, top-four rate, win rate and sample size, ranked by a conservative placement estimate.
- Timewarped tavern: the effect of each offered card on final placement.

**Opponent prediction**

- Predicts the opponent of the fight after next. When it is certain, that player's portrait is marked; otherwise the candidates are marked, with a note when a ghost fight is possible. The reasoning is in `docs/2026-12-07-单排对手匹配规律调研.md` (in Chinese).

**Opponent ratings**

- Once you have fought an opponent, their leaderboard rating is shown under the tier flag for the rest of the game, and in their card. An opponent's name only appears in the log when the first fight against them starts, so nothing can be shown before that.
- Two boards are kept on this machine: the current season's (downloaded at most once a day) and last season's final one (downloaded once). A rating from last season is marked 上季 ("last season"); early in a season it is usually the only one available.
- The boards list names without the #number, so a match is a hint: several players of the same name are shown as a range with a question mark, and short names are dimmed. Players on neither board are marked 未上榜 ("unranked", below about 8000).
- A line under the leaderboard sums up the lobby so far: how many opponents you have met, how many are ranked, and their median rating.
- The players met in each game are recorded locally in `encounters.json` for 90 days (not shown anywhere yet). Delete the file to clear it.

**One-key disconnect** (optional, not installed by default)

- Control+Option+D, or a click on the round button: cuts the one connection from Hearthstone to the game server once; the client reconnects by itself at once. Used to skip the combat animation. Everything recorded of the game so far is kept over the reconnect.
- Only that one connection is touched, and nothing is sent to the server. The system firewall blocks the connection, and a packet made on this machine makes it speak so that the block takes effect (during the combat animation the connection is idle, and would otherwise only drop when the animation ends).
- The Asia servers do not go along with that (the connection takes a dozen seconds to drop), so there the helper resets the connection on this Mac instead: it makes a temporary virtual interface and feeds in a reset packet that never leaves the machine. It usually drops within 0.2 seconds, the interface is removed afterwards, and no system setting is changed.
- Needs installing once with administrator rights: `sudo bash tools/install_unplug.sh` (`--uninstall` removes it). It is more likely to be judged a violation than the log-reading features; use it at your own risk.
- Automatic updates do not replace an installed unplug helper. If you only play on the US servers you can ignore this; in an Asia game with an old helper, the bottom-left status line tells you to run the install command above again.

**Compositions**

- A "阵容" tab sits at the right edge of the screen. Click its head, or press Control+Option+C, to open and close it. Open, it lists the strong compositions of the current patch by power tier (S to C), with their difficulty.
- Hover over a row to see that composition's cards beside the list, grouped as core, cycle (bought and sold over and over), add-on and timewarped, each with its tavern tier. The cards already on your board or in your hand are ticked. The last line is the sign to commit: the cards that, once you have them, make the composition worth going for.
- Compositions the lobby cannot play are dimmed and moved to the end. Which tribes are in a lobby is not in the log; it is inferred from the minions the tavern has offered. A tribe not seen yet is marked "还没见到"; once five tribes have been seen the others are marked "本局没有".
- The compositions, tiers and card lists come from the composition data Firestone maintains, downloaded at most once a day. Only these facts are taken; the authors' written advice is not shown. The composition names are translated by this project; a new one without a translation keeps its English name.

**Other**

- No spoilers: health, placement, results and timewarped cards only update after the combat animation has finished.
- Every game is archived: the small record of each game is kept for good; the raw log (tens of megabytes a game, for replaying and checking fights afterwards) is kept for the latest 20 solo and 20 duos games and older ones are deleted, so disk use stays bounded.
- A reconnect continues the same game: the records, boards, tier curves and opponent details gathered so far are kept, and the game stays one archive.
- The overlay hides itself when Hearthstone is not the frontmost app.
- It starts and updates with Hearthstone (see "Running" below for the one-time install).

**Duos**

- The leaderboard is read as four teams of two. Hover any portrait to see that player's card; tier flags are shown as usual.
- Each opponent's board is recorded from the part of the fight they were on the board for, and the record is kept per team.
- Your teammate gets the same card as an opponent, with the tier curve and the board from their most recent fight.
- Hero selection uses duos statistics.
- The odds are an estimate for the whole round, and the bar says how many turns old the boards used for the partners in reserve are; once someone has come on on screen they are worked out again from what is on the table. While the opposing partner has not come on, the bar only says the round is undecided and gives the estimate in small print, unless the round is lost even against that partner's old board (see "Known limits" below).
- The leaderboard position and the order within a team are estimates for now; check them in calibration mode and adjust them in `layout.json`.

## Known limits

- In duos the odds for the whole round are an estimate: the board of a partner in reserve (yours or the opponents') is only in the log once that player comes on, so at the start of a fight the last board seen of each is used, grown at the pace they have been growing; the bar says how many turns old each is. Once someone has come on on screen, the odds are worked out again from what is really on the table. When a partner in reserve has never been seen, only the first pair's odds are given (which of the two boards that come on first beats the other), in a small line and not as the odds of the round: winning the first pair does not decide the round. An estimate that rests on an opposing partner's board two or more turns old is marked as possibly wrong (in the archived games such estimates were right about four times in five when they showed 95% or more). There are no damage or lethal chances in duos, opponent prediction is not shown, and there are no duos statistics for timewarped cards. The log does not contain your teammate's board during the recruit phase, so it only updates after they have fought.
- Ratings before the first fight against a player, your own rating, and the lobby's average rating: none of these is in the log. In duos only the opponent who comes on first is named, and the duos boards are small, so ratings are often missing there.

## Layout

| Directory | Contents |
|---|---|
| `bgpanel/bgpanel/` | Log reading, state tracking and the local server (Python, standard library only) |
| `bgpanel/web/` | The overlay page (a single file) |
| `bgpanel/shell/` | The transparent fullscreen overlay shell (Swift) |
| `bgpanel/tests/` | Tests for the Python code and the page logic |
| `simsidecar/` | The combat odds sidecar (Rust, GPL-3.0, a separate program) |
| `simsidecar/coverage/` | Coverage of this season's card pool, confirmed rulings and open questions |
| `docs/` | The pairing rules behind the opponent prediction (in Chinese) |
| `tools/` | Update, autostart and disconnect scripts |

## Install from source

For an Intel Mac, or to change the code. The step-by-step version is in [INSTALL.zh-CN.md](INSTALL.zh-CN.md). The essentials:

1. **Turn on game logging.** In `~/Library/Preferences/Blizzard/Hearthstone/log.config`, enable `Power` (with `Verbose=True`), `LoadingScreen` and `Gameplay`. In `/Applications/Hearthstone/client.config`, add the two lines below to remove the per-file size limit; without them logging stops partway through a game:

   ```
   [Log]
   FileSizeLimit.Int=-1
   ```

   Restart Hearthstone once after changing these.

2. **Requirements:** Python 3.12 or newer, the Xcode command line tools (to build the shell), and Rust (only for combat odds).

3. **Build:**

   ```bash
   bash bgpanel/shell/build.sh
   ```

   ```bash
   bash simsidecar/build.sh
   ```

   Without the odds program everything else still works; the odds bar is simply not shown.

## Running by hand (from source)

Not needed after the one-line install, nor after "Starting and updating with Hearthstone" below. To start it by hand:

```bash
cd bgpanel && python3 -m bgpanel.server
```

The overlay is transparent after it starts and only shows content once you are in a game. Common options:

| Option | Effect |
|---|---|
| `--no-shell` | Start only the local server, without the overlay (for debugging) |
| `--no-sim` | Do not compute combat odds |
| `--no-hero-stats` | Do not download hero and timewarped-card statistics |
| `--no-ratings` | Do not download the leaderboards or show opponents' ratings |
| `--no-update-check` | Do not check at startup whether there is a newer version |
| `--always-show` | Keep the overlay visible when Hearthstone is not frontmost |
| `--logs <dir>` | Hearthstone's Logs directory |
| `--port <port>` | Local server port, 8765 by default, bound to 127.0.0.1 only |

### Starting and updating with Hearthstone

Run once (no administrator rights needed):

```bash
bash tools/install_autostart.sh
```

After that no terminal is needed: when Hearthstone starts, the panel is first brought up to date and then started; when Hearthstone quits, the panel quits. An update shows a system notification. It is a login item of the current user; the small program that waits in the background (`tools/bgpanel_launcher.py`) looks every few seconds whether Hearthstone is running and never touches the game. The update is skipped (and the panel started as it is) when there are uncommitted local changes, no network or no access to the repository. Logs are in `~/Library/Logs/bgpanel/`. To remove it:

```bash
bash tools/install_autostart.sh --uninstall
```

Do not move or delete the folder of this checkout afterwards: the login item records where it is. After moving it, run the install once more.

### Updating by hand

Without the login item above: at every start the panel checks in the background whether the git branch it runs from has new commits on the remote, and if so says in the terminal how many, with the newest few subjects. It only looks; it never changes a file. To update, quit the panel and run:

```bash
bash tools/update.sh
```

The script pulls the new version and rebuilds only what the update touched (the shell, the odds program); then start the panel again. It stops first when there are uncommitted local changes. Card data, statistics and leaderboards need none of this: they are downloaded at startup each day.

Hotkeys:

- Control+Option+B: hide or show the whole overlay.
- Control+Option+L: calibration mode, which draws the hit boxes for the portraits and hero tags.
- Control+Option+C: opens or closes the composition list.

Portrait positions depend on the screen and can be adjusted in `~/Library/Application Support/bgpanel/layout.json` (each value is a fraction of the screen width or height). Game archives and the card and statistics caches live in the same directory.

## Combat odds

Odds are computed by the separate program in `simsidecar/`. It wraps a copy of the open-source engine [cinder-hs](https://github.com/megusto0/cinder-hs) (GPL-3.0), kept under `simsidecar/vendor/` with fixes applied on top; every change and the evidence for it is recorded in `simsidecar/vendor/cinder-hs/PATCHES.md`. The panel talks to it only through standard input and output.

- The goal is full coverage of the current season's card pool. Progress is tracked in `simsidecar/coverage/COVERAGE.md`.
- Rules the card text does not spell out follow what the player has confirmed and what the archived fights show; they are recorded in `simsidecar/coverage/rulings.md`.
- The simulation uses the opponent hand contents found in the log; effects such as "summon from hand" cannot be computed otherwise.
- When the log really lacks a piece of information, the result is unreliable and the fight is marked with an amber warning.
- `simsidecar/target/release/bgcheck` compares predictions with actual results fight by fight over archived logs.
- Balance changes are not always announced. The text, Attack, Health and tier every card had when its simulation was checked are kept in `simsidecar/coverage/card_snapshot.json` and compared with the card data downloaded each day. A fight with a card that has changed since is marked as possibly wrong and names the card, until the card has been looked at again. `cd bgpanel && python3 -m bgpanel.cardwatch` lists the changed cards with the old and the new text; `--accept <id>...` records that they have been re-checked.

## Tests

```bash
cd bgpanel && python3 -m pytest -q
```

```bash
cd bgpanel && node --test tests/overlay_logic.test.mjs
```

```bash
cd simsidecar && cargo test --release
```

## Data sources and license

- Card data and art: [HearthstoneJSON](https://hearthstonejson.com).
- Ratings: Blizzard's public Battlegrounds leaderboards (`hearthstone.blizzard.com`), the same data the official leaderboard page shows.
- Hero and timewarped-card statistics, the composition list: Firestone (Zero to Heroes) public files. The sample comes from players who run Firestone, and rating brackets are relative to those players.
- The whole repository is licensed GPL-3.0 (see `LICENSE`). `simsidecar/` includes a patched copy of cinder-hs, also GPL-3.0; every change to it is listed in `simsidecar/vendor/cinder-hs/PATCHES.md`.

## Language

The overlay's interface, the commit messages and the documents under `docs/` and `simsidecar/coverage/` are in Simplified Chinese. A Chinese version of this README is in `README.zh-CN.md`.
