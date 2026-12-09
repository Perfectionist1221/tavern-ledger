"""Who the local player may fight in the combat after this turn's: solo games only. Pure functions.

The rules come from docs/2026-12-07-单排对手匹配规律调研.md (15 archived solo games plus patch 33.2):
- while all eight are alive, the pairings are a fixed seven-turn round robin that then repeats;
- once someone is out, a living opponent is not met again within 3 turns where that is possible
  (fewer living players relax it);
- with an odd number alive when a turn is paired, one player fights a ghost: someone in the last
  three places who has not fought a ghost in the 2 turns before.

Only what the screen shows goes in: the local player's opponents so far, who is alive with their
leaderboard places and health, the turn on screen and the opponent already announced for it.

The next turn is paired at the start of its recruit phase, after this turn's combat, which may knock
players out. Until the panel shows that combat's result, every number of players left that the
combat can lead to is considered (see ``could_fall``) and the answer covers all of them.
"""

CYCLE = 7          # turns of the round robin while all eight are alive
LOBBY = 8
GHOST_COOLDOWN = 2  # a player who fought a ghost in either of the last 2 turns is not picked again
GHOST_POOL = 3      # the ghost goes to one of the last three on the leaderboard


# Combat damage cap of the game, by turn, while more than DAMAGE_CAP_MIN_ALIVE - 1 players are alive.
# Source: the 15 archived solo games (2026-12-05 to 2026-12-06, game version around patch 37.2) as
# measured for docs/2026-12-07-单排对手匹配规律调研.md: the most any hero lost in one combat was 5 on
# turns 1-3, 10 on turns 4-7 and 15 from turn 8 with 5 or more alive (169 combats), and 16 with 4
# alive. If the game changes it, the back-test (tests/test_pairing.py) fails on a combat above the cap.
DAMAGE_CAPS = ((3, 5), (7, 10), (None, 15))   # (last turn, cap); None: every later turn
DAMAGE_CAP_MIN_ALIVE = 5


def damage_cap(turn: int, alive: int) -> int | None:
    """Most a hero can lose in one combat on this turn, or None when nothing caps it (4 or fewer alive)."""
    if alive < DAMAGE_CAP_MIN_ALIVE:
        return None
    for last, cap in DAMAGE_CAPS:
        if last is None or turn <= last:
            return cap
    return None


def could_fall(turn: int, health: dict[int, int], local: int | None = None) -> int:
    """How many of the living players other than the local one this turn's combat could knock out:
    those whose health plus armour is within the damage cap (all of them, without a cap). The local
    player is left out: knocked out, there is no next turn to predict. Conceding is not foreseeable."""
    others = [hp for pid, hp in health.items() if pid != local]
    cap = damage_cap(turn, len(health))
    if cap is None:
        return len(others)
    return sum(1 for hp in others if hp <= cap)


def _exclusion(alive: int) -> int:
    """Turns of recent opponents a player does not meet again, with this many alive."""
    if alive >= 5:
        return 3
    if alive == 4:
        return 2
    if alive == 3:
        return 1
    return 0


def predict(turn: int, local: int, places: dict[int, int], history: dict[int, tuple[int, bool]],
            falls: int = 1, health: dict[int, int] | None = None) -> dict | None:
    """The local player's opponent in the combat of turn ``turn + 1``, as far as it can be told.

    turn     the turn on screen (N); its opponent must already be announced (``history[turn]``).
    local    the local player's id.
    places   leaderboard place (1 = top) of every living player, the local player included.
    history  turn -> (opponent id, fought a ghost) for the turns whose opponent is known; only turns
             up to ``turn`` are used.
    falls    how many players this turn's combat could still knock out before the next pairing
             (0 once nobody can, or the result is known).
    health   health plus armour of every living player, when known. This turn's combat reorders the
             leaderboard before the next pairing, so with it the ghost check asks whether the local
             player can end up in the last three; without it, whether the local player is there now.

    Returns {"turn", "certain", "candidates", "ghost_possible", "basis"} or None when there is no
    sound answer (local player out, opponent of this turn not announced, bad input).

    "certain" comes only from rules that leave no choice: the round robin while all eight are alive
    (its repeat from turn 8, or the one player not met in the first round) and the last two players.
    Excluding recent opponents ("recent") never makes it certain, even with one candidate left: that
    player may be the one sent to the ghost, or the whole lobby's pairing may not allow the exclusion.
    """
    if not isinstance(turn, int) or turn < 1 or local not in places or turn not in history:
        return None
    alive = len(places)
    if alive < 2:
        return None
    known = {t: v for t, v in history.items() if isinstance(t, int) and 1 <= t <= turn}
    current, current_ghost = known[turn]
    others = sorted(pid for pid in places if pid != local)
    # Each combat knocks out at most one of its two players, so no more can fall than there are combats
    # (the ghost's included when the number alive is odd).
    falls = max(0, min(int(falls), alive - 2, (alive + 1) // 2))
    complete = all(t in known for t in range(1, turn + 1))
    next_turn = turn + 1

    candidates: set[int] = set()
    ghost = False
    bases: list[str] = []
    for lost in range(falls + 1):
        left = alive - lost
        if left == LOBBY and complete:
            if next_turn > CYCLE:
                opponent, was_ghost = known[next_turn - CYCLE]
                pool = {opponent} if not was_ghost else set()
                basis = "cycle"
            else:
                met = {known[t][0] for t in range(1, turn + 1)}
                pool = {pid for pid in others if pid not in met}
                basis = "round"
        elif left == 2:
            pool = set(others)
            # Down to two through this turn's combat with four or more alive now: the one left is not this
            # turn's opponent. For that opponent to be the survivor all the others would have to fall, and
            # they fight each other, so at least one of them lives. (With three alive the third fights the
            # ghost and may fall, which leaves this turn's opponent.)
            if lost and alive >= 4 and not current_ghost:
                pool.discard(current)
            basis = "last_two"
        else:
            pool = set()
            for skip in range(_exclusion(left), -1, -1):
                recent = {known[t][0] for t in range(turn - skip + 1, turn + 1) if t in known}
                pool = {pid for pid in others if pid not in recent}
                if pool:
                    break
            basis = "recent"
        candidates |= pool
        if basis not in bases:
            bases.append(basis)
        if left % 2 == 1 and _ghost_possible(turn, local, places, known, current_ghost, health, lost):
            ghost = True
    if not candidates and not ghost:
        return None
    ordered = sorted(candidates)
    certain = len(ordered) == 1 and not ghost and "recent" not in bases
    return {"turn": next_turn, "certain": certain, "candidates": ordered,
            "ghost_possible": ghost, "basis": "+".join(bases)}


def _ghost_possible(turn: int, local: int, places: dict[int, int], known: dict[int, tuple[int, bool]],
                    current_ghost: bool, health: dict[int, int] | None, lost: int) -> bool:
    """Whether the local player can be picked to fight the ghost when turn + 1 is paired, ``lost``
    players having been knocked out by this turn's combat."""
    if current_ghost:
        return False
    for t in range(turn - GHOST_COOLDOWN + 1, turn + 1):
        if t in known and known[t][1]:
            return False
    if health is None or local not in health:
        ranked = sorted(places, key=lambda pid: (places[pid] or LOBBY + 1, pid))  # best first
        return ranked.index(local) >= len(ranked) - GHOST_POOL
    # The leaderboard goes by health. Out of the last three only if three others stay below the local
    # player whatever happens: below even after the local player takes the most damage allowed and
    # they take none. Those knocked out this turn may be among them.
    cap = damage_cap(turn, len(places))
    if cap is None:
        return True
    floor = health[local] - cap
    below = sum(1 for pid, hp in health.items() if pid != local and hp < floor)
    return below - lost < GHOST_POOL
