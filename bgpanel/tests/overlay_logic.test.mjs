// Pure logic of web/overlay.html. Run: node --test tests/overlay_logic.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../web/overlay.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const sandbox = { module: { exports: {} } };
vm.runInNewContext(script, sandbox);
const { slotRects, slotAt, playerForSlot, renderCard, renderBadges, statusText, mergeLayout, cardBox, cardTop,
        tierCurveSvg, minionToken, overlayVisible, formatStat, tokenWidth, renderOdds, oddsPosition,
        boardStale, renderHeroPicks, picksPosition, renderTimewarp, pickRects,
        renderCalibration, renderNextNext, nextNextText, calibrationDuo, badgeTop } = sandbox.module.exports;

// The side panel's pure render(), loaded the same way.
const indexHtml = readFileSync(new URL("../web/index.html", import.meta.url), "utf8");
const indexSandbox = { module: { exports: {} } };
vm.runInNewContext(indexHtml.match(/<script>([\s\S]*?)<\/script>/)[1], indexSandbox);
const { render } = indexSandbox.module.exports;

const LAYOUT = {
  slot_x: 0.137, first_slot_y: 0.215, slot_step_y: 0.0865,
  slot_w: 0.045, slot_h: 0.078, card_x: 0.36, card_w: 0.30, odds_x: 0.5, odds_y: 0.085, card_y: 0.01,
  picks_y: 0.02, pick_first_x: 0.245, pick_step_x: 0.17, pick_y: 0.20, pick_w: 0.15,
  unplug_x: 0.945, unplug_y: 0.115, comps_y: 0.2,
  duo_first_slot_y: 0.2254, duo_pair_step_y: 0.0707, duo_team_step_y: 0.1713, duo_slot_x: 0.137, duo_slot_w: 0.045,
  duo_slot_h: 0.065, duo_swap_in_team: 0,
};
const W = 1920, H = 1080;

function player(over) {
  return {
    player_id: 1, hero: "BG_HERO", hero_name: "英雄", is_local: false, health: 30, armor: 5,
    place: 1, dead: false, tier: 3, tier_history: [{ tier: 2, turn: 2 }, { tier: 3, turn: 4 }],
    triples: 1, record: { won: 2, lost: 1, tied: 0 },
    last_board: {
      turn: 5, turns_ago: 2, ghost: false, hand_count: 4,
      minions: [
        { card_id: "B", name: "乙", atk: 3, health: 4, golden: false, keywords: ["divine_shield"], position: 2, timewarp: true, tier: 2 },
        { card_id: "A", name: "甲", atk: 8, health: 14, golden: true, keywords: ["taunt", "reborn"], position: 1, timewarp: false, tier: 5 },
      ],
      hand_known: [{ card_id: "C", name: "丙", turn: 3 }],
    },
    ...over,
  };
}

// Visible text of an HTML fragment (tags dropped, &nbsp; as a space).
function text(html) {
  return html.replace(/<[^>]*>/g, "").replace(/&nbsp;/g, " ");
}

// A full lobby of eight: the given players first, then fillers with later places.
function lobby(players) {
  const out = players.slice();
  for (let id = 101; out.length < 8; id++) out.push(player({ player_id: id, place: 0, tier: 1 }));
  return out;
}

function state(players, over) {
  return { in_game: true, turn: 7, phase: "recruit", next_opponent_id: 2, problems: [],
           log_status: "reading", result_gate: "live", players, ...over };
}

test("slotRects: eight boxes, centred on the configured rows", () => {
  const rects = slotRects(LAYOUT, W, H);
  assert.equal(rects.length, 8);
  rects.forEach((r, k) => {
    assert.ok(Math.abs(r.y + r.h / 2 - (LAYOUT.first_slot_y + k * LAYOUT.slot_step_y) * H) < 1e-9);
    assert.ok(Math.abs(r.x + r.w / 2 - LAYOUT.slot_x * W) < 1e-9);
    assert.ok(Math.abs(r.w - LAYOUT.slot_w * W) < 1e-9 && Math.abs(r.h - LAYOUT.slot_h * H) < 1e-9);
  });
});

test("slotAt: each box centre maps to its index, elsewhere -1", () => {
  slotRects(LAYOUT, W, H).forEach((r, k) => {
    assert.equal(slotAt(LAYOUT, W, H, r.x + r.w / 2, r.y + r.h / 2), k);
  });
  assert.equal(slotAt(LAYOUT, W, H, W / 2, H / 2), -1);
  assert.equal(slotAt(LAYOUT, W, H, -1, -1), -1);
});

test("playerForSlot: ordered by place, local player included, place 0 last by id", () => {
  const s = state([
    player({ player_id: 5, place: 3 }),
    player({ player_id: 2, place: 1, is_local: true }),
    player({ player_id: 9, place: 0 }),
    player({ player_id: 4, place: 2 }),
    player({ player_id: 3, place: 0 }),
    player({ player_id: 8, place: 6 }),
    player({ player_id: 7, place: 4 }),
    player({ player_id: 6, place: 5 }),
  ]);
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((k) => playerForSlot(s, k).player_id), [2, 4, 5, 7, 6, 8, 3, 9]);
  assert.equal(playerForSlot(s, 8), null);
  assert.equal(playerForSlot(s, -1), null);
});

test("playerForSlot: tied non-zero places are ordered by player_id", () => {
  const s = state([
    player({ player_id: 6, place: 2 }), player({ player_id: 3, place: 2 }),
    player({ player_id: 1, place: 1 }), player({ player_id: 2, place: 4 }),
    player({ player_id: 5, place: 5 }), player({ player_id: 4, place: 6 }),
    player({ player_id: 8, place: 7 }), player({ player_id: 7, place: 8 }),
  ]);
  assert.deepEqual([0, 1, 2, 3].map((k) => playerForSlot(s, k).player_id), [1, 3, 6, 2]);
});

test("playerForSlot: no card on a partial roster or before any place is known", () => {
  const partial = state([player({ player_id: 1, place: 1 }), player({ player_id: 2, place: 2 })]);
  assert.equal(playerForSlot(partial, 0), null);
  assert.equal(playerForSlot(state([]), 0), null);
  assert.equal(playerForSlot({}, 0), null);
  const unplaced = state(lobby([]).map((p, i) => ({ ...p, player_id: i + 1, place: 0 })));
  for (let k = 0; k < 8; k++) assert.equal(playerForSlot(unplaced, k), null);
});

// Minion tokens of an HTML fragment, in order.
function tokens(html) {
  return html.split(/<div class="mn[ "]/).slice(1);
}

test("renderCard: opponent card has the header, tier curve, last board and record", () => {
  const html = renderCard(player(), state([player()]));
  assert.match(html, /英雄/);
  assert.match(text(html), /★ 3/);
  assert.match(text(html), /三连 ×1/);
  assert.match(text(html), /胜 2/);
  assert.match(text(html), /负 1/);
  assert.doesNotMatch(html, /平/);
  assert.match(html, /<svg/);
  assert.match(html, /2本/);
  assert.match(html, /3本/);
  assert.match(text(html), /上次阵容 · 2 回合前/);
  const toks = tokens(html);
  assert.equal(toks.length, 2);
  assert.match(toks[0], /aria-label="甲"/, "minions in board order");
  assert.match(toks[1], /aria-label="乙"/);
  assert.match(toks[0], /mn-golden/);
  assert.match(toks[0], />8</);
  assert.match(toks[0], />14</);
  assert.match(toks[0], /mn-taunt/);
  assert.match(toks[0], /<span class="tag tag-golden">金色<\/span><span class="tag tag-taunt">嘲讽<\/span><span class="tag tag-reborn">复生<\/span>/,
               "golden and bonus keywords written out");
  assert.match(toks[1], /<span class="tag tag-divine_shield">圣盾<\/span>/);
  assert.match(toks[1], /mn-shield/);
  assert.match(toks[1], /class="mn-tw"/);
  assert.doesNotMatch(html, /⏳/);
  assert.doesNotMatch(toks[0], /mn-tw/);
  assert.match(html, /src="\/art\/BG_HERO\.jpg"/);
  assert.match(html, /href="\/art\/A\.jpg"/);
  assert.match(text(html), /上次阵容 · 2 回合前手牌 4/, "hand count on the title line");
  assert.doesNotMatch(text(html), /手牌 4 张/);
  assert.equal((html.match(/class="cardback"/g) || []).length, 4);
  assert.doesNotMatch(html, /血|护甲|名次|第 \d+ 名/);
  assert.doesNotMatch(html, /战斗中/);
});

test("renderCard: ties, untouched opponents, ghosts, this turn, unknown hand, empty board", () => {
  const tied = renderCard(player({ record: { won: 1, lost: 0, tied: 2 } }), state([]));
  assert.match(text(tied), /胜 1/);
  assert.match(text(tied), /负 0/);
  assert.match(text(tied), /平 2/);
  const fresh = player({ record: { won: 0, lost: 0, tied: 0 }, last_board: null, tier_history: [], tier: 1, triples: 0 });
  const freshHtml = renderCard(fresh, state([]));
  assert.match(freshHtml, /未交手/);
  assert.match(freshHtml, /还没交过手/);
  assert.match(freshHtml, /<svg/);
  assert.doesNotMatch(freshHtml, /三连|手牌|胜 0/);
  const ghost = player();
  ghost.last_board = { ...ghost.last_board, turns_ago: 0, ghost: true, hand_count: null };
  const ghostHtml = renderCard(ghost, state([]));
  assert.match(text(ghostHtml), /上次阵容 · 本回合 · 残影/);
  assert.doesNotMatch(ghostHtml, /手牌|cardback/);
  const empty = player();
  empty.last_board = { ...empty.last_board, minions: [] };
  assert.equal(tokens(renderCard(empty, state([]))).length, 0);
  const many = player();
  many.last_board = { ...many.last_board, hand_count: 25 };
  const manyHtml = renderCard(many, state([]));
  assert.match(text(manyHtml), /手牌 25/);
  assert.equal((manyHtml.match(/class="cardback"/g) || []).length, 10);
});

test("renderCard: local player shows only the header and the tier curve", () => {
  const me = player({ is_local: true });
  const html = renderCard(me, state([me]));
  assert.match(html, /英雄（你）/);
  assert.match(text(html), /★ 3/);
  assert.match(text(html), /三连 ×1/);
  assert.match(html, /升本曲线/);
  assert.match(html, /<svg/);
  assert.doesNotMatch(html, /上次阵容|胜 |负 |未交手|手牌|class="mn[ "]/);
});

test("renderCard: dead players and combat note", () => {
  const html = renderCard(player({ dead: true }), state([], { phase: "combat" }));
  assert.match(html, /已淘汰/);
  assert.match(html, /战斗中：胜负在动画结束后更新/);
});

test("renderCard: strings from the state are escaped, no undefined/NaN/null leaks", () => {
  const evil = player({ hero_name: "<script>alert(1)</script>", hero: "x\" onerror=\"alert(1)" });
  evil.last_board.minions[0].name = "<b>x</b>";
  evil.last_board.minions[1].card_id = "../x";
  evil.last_board.hand_known[0].name = "<i>y</i>";
  evil.tier_history = [{ tier: "<b>", turn: "<i>" }];
  const html = renderCard(evil, state([evil]));
  assert.ok(!html.includes("<script>") && html.includes("&lt;script&gt;"));
  assert.ok(!html.includes("<b>x") && !html.includes("<i>y") && !html.includes("<b>") && !html.includes("<i>"));
  assert.doesNotMatch(html, /onerror="alert|\/art\/\.\.|\/art\/x/);
  const sparse = { player_id: 7, last_board: { minions: [{}], hand_count: 2, hand_known: [{}] } };
  for (const p of [evil, player(), sparse, { ...sparse, is_local: true }, {}]) {
    const out = renderCard(p, {});
    assert.doesNotMatch(out, /undefined|NaN|null/);
  }
});

test("tierCurveSvg: steps with labels, a flat line before any upgrade", () => {
  const svg = tierCurveSvg([{ tier: 2, turn: 2 }, { tier: 3, turn: 5 }], 7);
  assert.ok(svg.startsWith("<svg"));
  assert.match(svg, /2本/);
  assert.match(svg, /3本/);
  assert.equal((svg.match(/<circle class="up"/g) || []).length, 2);
  assert.doesNotMatch(svg, /undefined|NaN|null/);
  const flat = tierCurveSvg([], 3);
  assert.ok(flat.startsWith("<svg") && flat.trim().endsWith("</svg>"));
  assert.doesNotMatch(flat, /2本|<circle class="up"/);
  assert.match(flat, /<path/);
  for (const out of [tierCurveSvg(null, undefined), tierCurveSvg([{}], NaN), tierCurveSvg("x", "7")]) {
    assert.ok(out.startsWith("<svg"));
    assert.doesNotMatch(out, /undefined|NaN|null/);
  }
});

test("tierCurveSvg: every coordinate stays inside the view box (6 quick upgrades, turn 30, tier 7)", () => {
  const cases = [
    [[2, 2], [3, 3], [4, 4], [5, 5], [6, 6], [7, 7]].map(([tier, turn]) => ({ tier, turn })),
    [{ tier: 2, turn: 3 }, { tier: 3, turn: 6 }, { tier: 4, turn: 9 }, { tier: 5, turn: 14 }, { tier: 6, turn: 22 }],
  ];
  for (const [hist, turn] of [[cases[0], 7], [cases[1], 30], [cases[0], 40]]) {
    const svg = tierCurveSvg(hist, turn);
    const [, vw, vh] = svg.match(/viewBox="0 0 (\d+) (\d+)"/).map(Number);
    for (const [, name, v] of svg.matchAll(/\b(x|y|x1|x2|y1|y2|cx|cy)="(-?[\d.]+)"/g)) {
      const limit = name.startsWith("x") || name === "cx" ? vw : vh;
      assert.ok(Number(v) >= 0 && Number(v) <= limit, name + "=" + v);
    }
    assert.doesNotMatch(svg, /undefined|NaN/);
  }
  assert.match(tierCurveSvg(cases[0], 7), /7本/);
});

// Boxes of the "N本" labels in an SVG, estimated from their anchors: a digit is ~0.6 em and 本 1 em wide,
// glyphs reach ~0.85 em above the baseline and ~0.15 em below.
const LABEL_FONT = 12.5;
function labelBoxes(svg) {
  return [...svg.matchAll(/<text class="lbl" x="([\d.]+)" y="([\d.]+)" text-anchor="(\w+)">(\d+)本<\/text>/g)]
    .map(([, x, y, anchor, n]) => {
      const w = (n.length * 0.6 + 1) * LABEL_FONT;
      const left = anchor === "start" ? +x : anchor === "end" ? x - w : x - w / 2;
      return { left, right: left + w, top: y - 0.85 * LABEL_FONT, bottom: +y + 0.15 * LABEL_FONT, n };
    });
}
function intersects(a, b) {
  return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
}

test("tierCurveSvg: upgrade labels never overlap each other and stay in the view box", () => {
  const h = (pairs) => pairs.map(([tier, turn]) => ({ tier, turn }));
  const cases = [
    [h([[2, 2], [3, 3], [4, 4], [5, 5], [6, 6]]), 8],
    [h([[2, 5], [3, 5]]), 8],
    [h([[2, 4], [3, 4], [4, 4]]), 9],
    [h([[2, 2], [3, 3], [4, 4], [5, 5], [6, 6], [7, 7]]), 30],
    [h([[2, 2], [3, 5], [4, 6], [5, 8], [6, 9]]), 10],
  ];
  for (const [hist, turn] of cases) {
    const svg = tierCurveSvg(hist, turn);
    const [, vw, vh] = svg.match(/viewBox="0 0 (\d+) (\d+)"/).map(Number);
    const boxes = labelBoxes(svg);
    assert.equal(boxes.length, hist.length, JSON.stringify(hist));
    boxes.forEach((a, i) => {
      assert.ok(a.left >= 0 && a.right <= vw && a.top >= 0 && a.bottom <= vh, JSON.stringify(a));
      boxes.slice(i + 1).forEach((b) => assert.ok(!intersects(a, b), JSON.stringify([hist, turn, a, b])));
    });
  }
});

test("tierCurveSvg: tiers far enough apart at a 420 px card, y-axis numbers do not collide", () => {
  const scale = (420 - 2 * 12 - 2) / 480;  // card padding and border around the 480-wide view box
  for (const hist of [[{ tier: 3, turn: 4 }], [{ tier: 7, turn: 9 }]]) {
    const svg = tierCurveSvg(hist, 10);
    const ys = [...svg.matchAll(/<line class="grid"[^>]*y1="([\d.]+)"/g)].map((m) => +m[1]);
    const axis = [...svg.matchAll(/<text class="axis" x="[\d.]+" y="([\d.]+)"/g)].map((m) => +m[1]);
    assert.ok(ys.length >= 6);
    for (let i = 1; i < ys.length; i++) assert.ok(Math.abs(ys[i] - ys[i - 1]) * scale >= 9, "tier gap " + ys);
    for (let i = 1; i < axis.length; i++) assert.ok(Math.abs(axis[i] - axis[i - 1]) >= 11, "axis labels " + axis);
  }
});

test("tier zero or below draws no flag: token, header chip, portrait badge", () => {
  for (const tier of [0, -1]) {
    assert.doesNotMatch(minionToken({ card_id: "A", name: "甲", atk: 1, health: 1, tier }), /mn-tier/);
    const html = renderCard(player({ tier }), state([]));
    assert.doesNotMatch(html, /★/);
    const players = lobby([player({ player_id: 1, place: 1, tier })]).map((p, i) => (i ? { ...p, dead: true } : p));
    assert.equal(renderBadges(state(players), LAYOUT, W, H), "");
  }
  assert.doesNotMatch(renderCard(player({ tier: null }), state([])), /★/);
});

const M = { card_id: "BGS_041", name: "奥术守护者", atk: 8, health: 14, golden: false, keywords: [],
            position: 1, timewarp: false, tier: 5 };
const GOLDEN_SIGNALS = [/class="mn-ring"[^>]*stroke="url\(#mn-gold\)" stroke-width="4"/, /stroke="#fff6c8"/, /class="mn-wing"/,
                        /class="mn-atk"[^>]*stroke="#ffd75a" stroke-width="1.5"/,
                        /class="mn-hp"[^>]*stroke="#ffd75a" stroke-width="1.5"/];
const CYAN = /cyan|#8ce1ff|#5fd8f0|200,245,255|225,252,255/i;
const css = html.match(/<style>([\s\S]*?)<\/style>/)[1];

test("formatStat: the game's own K style, at most four characters", () => {
  const cases = [[0, "0"], [7, "7"], [999, "999"], [1000, "1K"], [1049, "1K"], [5700, "5.7K"], [9999, "9.9K"],
                 [10000, "10K"], [19499, "19K"], [123456, "123K"], [999999, "999K"], [1234567, "1.2M"],
                 [2147483647, "2.1B"], [7.9, "7"], [-5, "0"], [NaN, "0"], [Infinity, "0"], [-Infinity, "0"],
                 ["12", "0"], [null, "0"], [undefined, "0"]];
  for (const [n, want] of cases) {
    assert.equal(formatStat(n), want, String(n));
    assert.ok(formatStat(n).length <= 4);
  }
});

test("minionToken: a tall oval of art in one SVG, stats on small gems, nothing else on the art", () => {
  const html = minionToken(M);
  assert.match(html, /<svg class="mn-svg" viewBox="0 0 60 78" width="60" height="78"/);
  assert.match(html, /<image class="mn-img" href="\/art\/BGS_041\.jpg" x="-8" y="0" width="76" height="76" clip-path="url\(#mn-clip\)"/);
  assert.match(html, /<text class="mn-num" x="9" y="69" font-size="14" text-anchor="middle">8<\/text>/);
  assert.match(html, /<text class="mn-num" x="51" y="69" font-size="14" text-anchor="middle">14<\/text>/);
  assert.doesNotMatch(html, /mn-tier|mn-ic|mn-tags/, "no tier flag, no icon, and no chips for a plain minion");
  assert.match(html, /aria-label="奥术守护者"/);
  assert.doesNotMatch(text(html), /奥术守护者/, "the name is not visible text");
  assert.match(html, /class="mn-fb"[^>]*>奥术</, "only its first two characters, shown when the art is missing");
  assert.match(html, /<path class="mn-atk" d="[^"]+" fill="rgba\(70,50,8,0.55\)"/, "dark translucent attack gem");
  assert.match(html, /<path class="mn-hp" d="[^"]+" fill="rgba\(95,14,10,0.55\)"/, "dark translucent health drop");
  const big = minionToken({ ...M, atk: 7808, health: 12283 });
  assert.match(minionToken({ ...M, health: 5700 }), /<text class="mn-num" x="49" y="67.8" font-size="10.5" text-anchor="middle">5.7K</);
  assert.match(big, /<text class="mn-num" x="11" y="67.8" font-size="10.5" text-anchor="middle">7.8K<\/text>/);
  assert.match(big, /<text class="mn-num" x="51" y="68.3" font-size="12" text-anchor="middle">12K<\/text>/);
  assert.match(minionToken({ ...M, atk: 355 }), /font-size="12" text-anchor="middle">355</);
  assert.match(minionToken({ ...M, timewarp: true }), /class="mn-tw"/);
  assert.doesNotMatch(minionToken({ ...M, tier: null }), /null/);
  assert.doesNotMatch(minionToken({}), /undefined|NaN|null|<image/);
});

test("minionToken: numbers green above the printed stats, white when equal or unknown, red health below", () => {
  const nums = (m) => [...minionToken(m).matchAll(/<text class="(mn-num[^"]*)"[^>]*>([^<]*)</g)].map((x) => x[1] + ":" + x[2]);
  assert.deepEqual(nums({ ...M, base_atk: 4, base_health: 14 }), ["mn-num mn-up:8", "mn-num:14"]);
  assert.deepEqual(nums({ ...M, atk: 4, health: 10, base_atk: 4, base_health: 14 }), ["mn-num:4", "mn-num mn-down:10"]);
  assert.deepEqual(nums({ ...M, atk: 2, health: 20, base_atk: 4, base_health: 14 }), ["mn-num:2", "mn-num mn-up:20"],
                   "attack below its printed value stays white");
  for (const base of [undefined, null, "4", NaN, Infinity]) {
    assert.deepEqual(nums({ ...M, base_atk: base, base_health: base }), ["mn-num:8", "mn-num:14"], String(base));
  }
  assert.match(css, /\.mn-num\.mn-up \{ fill: #3dff5a; \}/);
  assert.match(css, /\.mn-num\.mn-down \{ fill: #ff3b30; \}/);
});

test("minionToken: golden ids ask for the plain art, bad ids never become a URL", () => {
  assert.match(minionToken({ ...M, card_id: "BG37_041_G" }), /href="\/art\/BG37_041\.jpg"/);
  assert.match(minionToken({ ...M, card_id: "BG37_041_G" }), /artFailedAt\['BG37_041'\]=Date\.now\(\)/);
  for (const id of ["_G", "../x", "a b", "x".repeat(65), 7, null]) {
    const html = minionToken({ ...M, card_id: id });
    assert.doesNotMatch(html, /<image|\/art\//, String(id));
    assert.match(html, /noart/);
  }
  const evil = minionToken({ ...M, name: "<script>x</script>\" x=\"", card_id: "../x" });
  assert.ok(!evil.includes("<script>") && evil.includes("&lt;script&gt;"));
  assert.match(evil, /aria-label="&lt;script&gt;x&lt;\/script&gt;&quot; x=&quot;"/);
  assert.match(evil, /class="mn-fb"[^>]*>&lt;s</);
  assert.match(minionToken({ ...M, name: "鱼人宝宝" }), /class="mn-fb"[^>]*>鱼人</);
});

test("minionToken: art that failed to load lately is not requested again", () => {
  sandbox.artFailedAt.BGS_999 = Date.now();
  const html = minionToken({ card_id: "BGS_999", name: "坏图", atk: 1, health: 1 });
  assert.doesNotMatch(html, /<image/);
  assert.match(html, /noart/);
  assert.match(html, /class="mn-fb"[^>]*>坏图</);
  assert.match(html, /mn-fbg/, "a tier-coloured disc fills the oval");
  sandbox.artFailedAt.BGS_999 = Date.now() - 600001;
  assert.match(minionToken({ card_id: "BGS_999", name: "坏图" }), /<image/);
  assert.match(minionToken({ card_id: "BGS_041" }), /artFailedAt\['BGS_041'\]=Date\.now\(\)/);
  assert.match(minionToken({ card_id: "BGS_041" }), /onerror="this\.closest\('\.mn'\)\.classList\.add\('noart'\)/);
});

test("minionToken: a golden token carries every golden signal, a normal one none", () => {
  const gold = minionToken({ ...M, golden: true });
  const plain = minionToken(M);
  for (const sig of GOLDEN_SIGNALS) {
    assert.match(gold, sig, String(sig));
    assert.doesNotMatch(plain, sig, String(sig));
  }
  assert.equal((gold.match(/class="mn-wing"/g) || []).length, 2);
  assert.match(gold, /mn-golden/);
  assert.doesNotMatch(plain, /mn-golden|mn-gold|#ffd75a|#fff6c8/);
  assert.match(plain, /class="mn-ring"[^>]*stroke="#8e877b" stroke-width="2"/, "thin stone frame");
  assert.doesNotMatch(gold, /filter=|mn-bubble/, "golden is solid metal, never a glow");
});

// Chip words of a token, in order.
const chips = (html) => [...html.matchAll(/<span class="tag tag-(\w+)">([^<]*)<\/span>/g)].map((m) => m[1] + ":" + m[2]);
// Frame elements of a token (outer edge, ring, inner line, ornaments), as emitted.
const frame = (html) => (html.match(/<(?:ellipse|path) class="mn-(?:edge|ring|inner|wing)"[^>]*>/g) || []).join("");
const num2 = (tag, attr) => Number(new RegExp(attr + '="([\\d.]+)"').exec(tag)[1]);

test("divine shield is a golden halo outside the frame, never cyan, leaving the frame as it is", () => {
  const plain = minionToken(M), gold = minionToken({ ...M, golden: true });
  const plainShield = minionToken({ ...M, keywords: ["divine_shield"] });
  const goldShield = minionToken({ ...M, golden: true, keywords: ["divine_shield"] });
  // the frame elements are byte-identical with and without the shield
  assert.equal(frame(plainShield), frame(plain));
  assert.equal(frame(goldShield), frame(gold));
  assert.notEqual(frame(plain), frame(gold));
  assert.match(frame(gold), /class="mn-ring"[^>]*stroke="url\(#mn-gold\)" stroke-width="4"/);
  assert.match(frame(plain), /class="mn-ring"[^>]*stroke="#8e877b" stroke-width="2"/);
  for (const t of [plainShield, goldShield]) {
    const halo = /<ellipse class="mn-bubble"[^>]*>/.exec(t)[0];
    const edge = /<ellipse class="mn-edge"[^>]*>/.exec(t)[0];
    const hw = num2(halo, "stroke-width") / 2, ew = num2(edge, "stroke-width") / 2;
    assert.ok(num2(halo, "rx") - hw >= num2(edge, "rx") + ew + 1.5, "gap between frame and halo (x) " + halo);
    assert.ok(num2(halo, "ry") - hw >= num2(edge, "ry") + ew + 1.5, "gap between frame and halo (y) " + halo);
    assert.match(halo, /fill="none"/, "the halo does not paint over the frame");
    const [, r, g, b] = /stroke="rgba\((\d+),(\d+),(\d+),[\d.]+\)"/.exec(halo).map(Number);
    assert.ok(r === 255 && g >= 220 && b <= 180, "warm yellow-white ring " + halo);
    assert.match(halo, /filter="url\(#mn-shine\)"/);
    assert.doesNotMatch(halo, /mn-gold|#ffd75a/, "never the golden frame's paint");
    const tint = /<ellipse class="mn-shield-tint"[^>]*>/.exec(t)[0];
    assert.ok(Number(/fill="rgba\([\d,]+,([\d.]+)\)"/.exec(tint)[1]) <= 0.12, "only a faint tint on the art");
    assert.ok(t.indexOf('class="mn-shield-tint"') < t.indexOf('class="mn-ring"'), "the tint is under the frame");
    assert.match(t, /class="mn-bubble-hl"/);
    assert.doesNotMatch(t, CYAN);
  }
  assert.equal(/<ellipse class="mn-bubble"[^>]*>/.exec(goldShield)[0], /<ellipse class="mn-bubble"[^>]*>/.exec(plainShield)[0]);
  const defs = renderCard(player(), state([]));
  assert.match(defs, /<filter id="mn-shine"[\s\S]*?flood-color="#ffd24a"/);
  assert.doesNotMatch(defs, CYAN);
});

test("minionToken: stone taunt plate behind the art, layers in order", () => {
  const both = minionToken({ ...M, keywords: ["taunt", "divine_shield"] });
  const order = ["mn-plate", "mn-img", "mn-shield-tint", "mn-ring", "mn-bubble", "mn-atk", "mn-num"]
    .map((c) => both.indexOf('class="' + c));
  order.forEach((i) => assert.ok(i >= 0));
  assert.deepEqual(order, order.slice().sort((a, b) => a - b), "layer order " + order);
  assert.match(both, /mn-taunt/);
  assert.match(both, /mn-shield/);
  assert.match(both, /class="mn-plate"[^>]*fill="#6d675f" stroke="#2a2622"/);
  const goldTaunt = minionToken({ ...M, golden: true, keywords: ["taunt"] });
  assert.match(goldTaunt, /class="mn-plate"[^>]*fill="#d6a632" stroke="#7a5208"/);
  assert.doesNotMatch(goldTaunt, /mn-bubble/);
  const none = minionToken(M);
  assert.doesNotMatch(none, /mn-plate|mn-bubble|mn-taunt|mn-shield/);
});

test("minionToken: 金色 and the seven bonus keywords written out as chips, in a fixed order", () => {
  const all = minionToken({ ...M, golden: true, keywords: ["resilient", "stealth", "rally", "venomous", "deathrattle", "windfury",
                                                            "reborn", "divine_shield", "taunt"] });
  assert.deepEqual(chips(all), ["golden:金色", "taunt:嘲讽", "divine_shield:圣盾", "reborn:复生", "windfury:风怒",
                                "venomous:剧毒", "stealth:潜行", "resilient:坚韧"]);
  assert.ok(all.indexOf('class="mn-tags"') > all.indexOf("</svg>"), "chips under the token");
  const words = { taunt: "嘲讽", divine_shield: "圣盾", reborn: "复生", windfury: "风怒", venomous: "剧毒", stealth: "潜行",
                  resilient: "坚韧" };
  for (const [k, w] of Object.entries(words)) {
    assert.deepEqual(chips(minionToken({ ...M, keywords: [k] })), [k + ":" + w]);
    assert.deepEqual(chips(minionToken({ ...M, golden: true, keywords: [k] })), ["golden:金色", k + ":" + w]);
  }
  assert.deepEqual(chips(minionToken({ ...M, golden: true })), ["golden:金色"]);
  for (const kws of [[], ["deathrattle"], ["rally"], ["deathrattle", "rally"], "taunt", null]) {
    const t = minionToken({ ...M, keywords: kws });
    assert.deepEqual(chips(t), [], String(kws));
    assert.doesNotMatch(t, /mn-tags/, "no chip area at all " + String(kws));
  }
  assert.deepEqual(chips(minionToken({ ...M, keywords: ["deathrattle", "reborn"] })), ["reborn:复生"]);
  assert.doesNotMatch(all, /亡语|进击|mn-ic|mn-kws/);
  assert.doesNotMatch(html, /mn-ic|mn-kws|mn-legend|keywordIcon|KEYWORD_ICONS|"亡语"|"进击"/, "no icon strip or legend left");
  for (const k of ["golden", "taunt", "divine_shield", "reborn", "windfury", "venomous", "stealth", "resilient"]) {
    assert.match(css, new RegExp("\\.tag-" + k + " \\{ color: #[0-9a-f]{6}; border-color: #[0-9a-f]{6};"), k);
  }
});

test("tokenWidth: seven tokens fill the row, never below 58 or above 96 px, whatever the count", () => {
  assert.equal(tokenWidth(620), 79);
  assert.ok(tokenWidth(620) >= 78 && tokenWidth(620) <= 84);
  assert.equal(tokenWidth(460), 58);
  assert.equal(tokenWidth(300), 58);
  assert.equal(tokenWidth(768), 96);
  assert.equal(tokenWidth(2000), 96);
  for (const bad of [NaN, undefined, -5]) assert.equal(tokenWidth(bad), 58);
  const content = 620 - 2 * 12 - 2;
  assert.ok(7 * tokenWidth(620) + 6 * 6 <= content, "seven fit in one row");
  // every token takes the card-wide size, never stretched to fill a short row
  assert.match(css, /\.mn \{ flex: 0 0 var\(--mn-w, 79px\); width: var\(--mn-w, 79px\); \}/);
  assert.match(css, /\.row \{[^}]*justify-content: center; align-items: flex-start; gap: 6px;/);
  assert.match(html, /cardEl\.style\.setProperty\("--mn-w", px\(tokenWidth\(box\.width\)\)\)/);
});

test("board: chips under the tokens, no chip area for a row without any, no legend", () => {
  const board = (minions, hand) => {
    const p = player();
    p.last_board = { ...p.last_board, minions, hand_count: hand === undefined ? 4 : hand };
    return renderCard(p, state([]));
  };
  const mk = (k, keywords, over) => ({ card_id: "A" + k, name: "随从" + k, atk: k, health: k, keywords, position: k, ...over });
  for (const kws of [[], ["deathrattle"], ["rally"], ["deathrattle", "rally"]]) {
    const plain = board([mk(1, kws), mk(2, [])]);
    assert.doesNotMatch(plain, /mn-tags|class="tag/, String(kws));
  }
  const mixed = board([mk(1, ["deathrattle", "rally"]), mk(2, ["deathrattle", "windfury"])]);
  assert.deepEqual(chips(mixed), ["windfury:风怒"]);
  assert.doesNotMatch(text(mixed), /亡语|进击/);
  assert.deepEqual(chips(board([mk(1, ["taunt", "divine_shield"])])), ["taunt:嘲讽", "divine_shield:圣盾"]);
  const oneTok = tokens(board([mk(1, [])]))[0];
  const seven = board([1, 2, 3, 4, 5, 6, 7].map((k) => mk(k, k === 3 ? ["venomous", "stealth"] : [], { golden: k === 7 })));
  assert.equal((seven.match(/class="row/g) || []).length, 1, "seven minions fit one row");
  assert.match(seven, /class="row"/);
  const toks = tokens(seven);
  assert.equal(toks.length, 7);
  assert.deepEqual(chips(toks[2]), ["venomous:剧毒", "stealth:潜行"]);
  assert.deepEqual(chips(toks[6]), ["golden:金色"]);
  assert.ok([0, 1, 3, 4, 5].every((i) => !toks[i].includes("mn-tags")));
  assert.match(css, /\.row \{[^}]*align-items: flex-start/, "tokens top-aligned: the row is as tall as its tallest token");
  assert.ok(toks.concat(oneTok).every((t) => !/style=|width:/.test(t.slice(0, t.indexOf("<svg")))),
            "no per-token size: one and seven tokens are drawn alike");
  assert.deepEqual(toks.map((t) => /aria-label="随从(\d)"/.exec(t)[1]), ["1", "2", "3", "4", "5", "6", "7"]);
  assert.ok(toks[6].includes("mn-golden") && toks.slice(0, 6).every((t) => !t.includes("mn-golden")));
  assert.doesNotMatch(seven, /mn-legend|mn-kws|mn-ic/);
  // the shared defs are drawn once per card, before the tokens
  assert.equal((seven.match(/id="mn-clip"/g) || []).length, 1);
  assert.equal((seven.match(/id="mn-gold"/g) || []).length, 1);
  assert.ok(seven.indexOf('id="mn-clip"') < seven.indexOf('class="mn-svg"'));
  assert.doesNotMatch(board([]), /id="mn-clip"/);
  const eight = board([1, 2, 3, 4, 5, 6, 7, 8].map((k) => mk(k, [])));
  assert.equal((eight.match(/class="row/g) || []).length, 2);
  assert.match(text(board([mk(1, [])], 0)), /手牌 0/);
});

test("renderBadges: tier flag for living opponents only", () => {
  const players = lobby([
    player({ player_id: 1, place: 1, tier: 4 }),
    player({ player_id: 2, place: 2, tier: 6, is_local: true }),
    player({ player_id: 3, place: 3, tier: 5, dead: true }),
    player({ player_id: 4, place: 4, tier: 2 }),
  ]).map((p, i) => (i >= 4 ? { ...p, dead: true } : p));
  const html = renderBadges(state(players), LAYOUT, W, H);
  const badges = html.match(/class="badge"/g) || [];
  assert.equal(badges.length, 2);
  assert.match(html, />4</);
  assert.match(html, />2</);
  assert.doesNotMatch(html, />6<|>5</);
  // placed just outside the top-right corner of its own slot box
  const r0 = slotRects(LAYOUT, W, H)[0];
  assert.match(html, new RegExp("left:" + (r0.x + r0.w).toFixed(1) + "px"));
  assert.doesNotMatch(html, /undefined|NaN|null/);
  assert.equal(renderBadges(state(players, { in_game: false }), LAYOUT, W, H), "");
  assert.equal(renderBadges(state(players, { log_idle_seconds: 180 }), LAYOUT, W, H), "");
  assert.equal((renderBadges(state(players, { log_idle_seconds: 179 }), LAYOUT, W, H).match(/class="badge"/g) || []).length, 2);
});

test("renderBadges: none on a partial roster or before any place is known", () => {
  const partial = [player({ player_id: 1, place: 1 }), player({ player_id: 4, place: 2 })];
  assert.equal(renderBadges(state(partial), LAYOUT, W, H), "");
  const unplaced = lobby([]).map((p, i) => ({ ...p, player_id: i + 1, place: 0 }));
  assert.equal(renderBadges(state(unplaced), LAYOUT, W, H), "");
});

test("overlayVisible: in game and the log not stalled", () => {
  assert.equal(overlayVisible(state([], { in_game: false })), false);
  assert.equal(overlayVisible(state([], { log_idle_seconds: 180 })), false);
  assert.equal(overlayVisible(state([], { log_idle_seconds: 179 })), true);
  assert.equal(overlayVisible(state([])), true);
  assert.equal(overlayVisible({}), false);
  assert.equal(overlayVisible(null), false);
});

test("hand: the count is shown, the cards in it never are (both pages)", () => {
  const p = player();
  p.last_board.hand_known = [{ card_id: "C", name: "丙", turn: 3 }, { card_id: "D", turn: 4 }];
  const card = renderCard(p, state([p]));
  const side = render(state([p]), { 1: true });
  assert.match(text(card), /手牌 4/);
  assert.match(text(side), /手牌：4 张/);
  for (const html of [card, side]) {
    assert.doesNotMatch(html, /丙|已知|@3|\bD\b|\/art\/C\./);
  }
});

test("mergeLayout: reply over the defaults, key by key, finite numbers in [0, 1] only", () => {
  const d = mergeLayout(null);
  assert.deepEqual({ ...d }, LAYOUT);
  const got = mergeLayout({ slot_x: 0.2, card_w: 1, first_slot_y: 1.5, slot_step_y: -0.1, slot_w: "0.1",
                            slot_h: Infinity, card_x: NaN, extra: 0.5 });
  assert.deepEqual({ ...got }, { ...LAYOUT, slot_x: 0.2, card_w: 1, duo_slot_x: 0.2 });  // the duo column follows
  assert.deepEqual({ ...mergeLayout([0.3]) }, LAYOUT);
  // the team order switch also takes true or false; other keys do not
  assert.equal(mergeLayout({ duo_swap_in_team: true }).duo_swap_in_team, 1);
  assert.equal(mergeLayout({ duo_swap_in_team: false }).duo_swap_in_team, 0);
  assert.equal(mergeLayout({ slot_w: true }).slot_w, LAYOUT.slot_w);
  assert.deepEqual({ ...mergeLayout("x") }, LAYOUT);
});

test("cardBox: the card never leaves the screen horizontally, and is at least 620 px wide", () => {
  assert.deepEqual({ ...cardBox(LAYOUT, W) }, { left: 0.36 * W, width: 620 });
  assert.deepEqual({ ...cardBox({ ...LAYOUT, card_w: 0.4 }, W) }, { left: 0.36 * W, width: 0.4 * W });
  assert.equal(cardBox({ ...LAYOUT, card_w: 0.1 }, W).width, 620);
  const narrow = cardBox(LAYOUT, 400);
  assert.ok(narrow.left >= 0 && narrow.left + narrow.width <= 400 && narrow.width > 0);
  const right = cardBox({ ...LAYOUT, card_x: 0.9, card_w: 0.4 }, W);
  assert.ok(right.left >= 0 && right.left + right.width <= W && Math.abs(right.width - 0.4 * W) < 1e-9);
  const wide = cardBox({ ...LAYOUT, card_x: 0.5, card_w: 1 }, W);
  assert.ok(wide.left >= 0 && wide.left + wide.width <= W && wide.width > 0);
});

test("stale log warning: in game and idle for 3 minutes or more (both pages)", () => {
  const msg = "日志已 3 分钟没有更新，对局信息可能已过时";
  const stale = state([], { log_idle_seconds: 239 });
  assert.equal(statusText(stale, true), msg);
  assert.match(render(stale), new RegExp(msg));
  for (const s of [state([], { log_idle_seconds: 179 }), state([], { log_idle_seconds: 600, in_game: false }), state([])]) {
    assert.equal(statusText(s, true), "");
    assert.doesNotMatch(render(s), /日志已/);
  }
  assert.equal(statusText(state([], { log_idle_seconds: 600, problems: ["甲"] }), true),
               "日志已 10 分钟没有更新，对局信息可能已过时");
  assert.equal(statusText(state([], { log_idle_seconds: 600 }), false), "与读日志的服务断开，正在重连…");
});

test("statusText: the note about an old unplug helper shows in a game, after any other message", () => {
  const note = "亚服拔线要更新一次才会快：退出炉石后在终端运行 sudo bash '/x/install_unplug.sh'";
  assert.equal(statusText(state([], { unplug_note: note }), true), note);
  assert.equal(statusText(state([], { unplug_note: note, problems: ["甲"] }), true), "甲 · " + note);
  assert.equal(statusText(state([], { unplug_note: note, in_game: false }), true), "");
  assert.equal(statusText(state([], { unplug_note: 5 }), true), "");
  assert.equal(statusText(state([], { unplug_note: note }), false), "与读日志的服务断开，正在重连…");
});

test("statusText: disconnected, missing logs, first problem, otherwise empty", () => {
  assert.equal(statusText(state([]), true), "");
  assert.equal(statusText(state([], { log_status: "no_logs" }), true), "没有找到炉石日志");
  assert.equal(statusText(state([], { problems: ["甲", "乙"] }), true), "甲");
  assert.equal(statusText(state([], { log_status: "no_logs" }), false), "与读日志的服务断开，正在重连…");
});


// ---- combat odds bar ----

function odds(over) {
  return { type: "odds", turn: 7, win: 0.6213, tie: 0.0417, loss: 0.337, sims: 20000, unsupported: [], ...over };
}

function combat(o, over) {
  return state([], { phase: "combat", odds: o, ...over });
}

// The three shown percentages, in order 胜 平 负.
function shares(html) {
  const t = text(html);
  return ["胜", "平", "负"].map((k) => {
    const m = t.match(new RegExp(k + " (\\d+)%"));
    assert.ok(m, `${k} missing in ${t}`);
    return Number(m[1]);
  });
}

test("renderOdds: win, tie and loss rounded to whole percents that always add up to 100", () => {
  assert.deepEqual(shares(renderOdds(combat(odds()))), [62, 4, 34]);
  assert.deepEqual(shares(renderOdds(combat(odds({ win: 0.3333, tie: 0.3333, loss: 0.3334 })))), [33, 33, 34]);
  assert.deepEqual(shares(renderOdds(combat(odds({ win: 0.5, tie: 0.25, loss: 0.25 })))), [50, 25, 25]);
  assert.deepEqual(shares(renderOdds(combat(odds({ win: 0, tie: 0, loss: 1 })))), [0, 0, 100]);
  assert.deepEqual(shares(renderOdds(combat(odds({ win: 0.995, tie: 0.0025, loss: 0.0025 })))), [100, 0, 0]);
  assert.deepEqual(shares(renderOdds(combat(odds({ win: 0.4752, tie: 0.0536, loss: 0.4712 })))), [48, 5, 47]);
  let seed = 7;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let k = 0; k < 2000; k++) {
    const a = rand(), b = rand() * (1 - a), w = Math.round(a * 1e4) / 1e4, t = Math.round(b * 1e4) / 1e4;
    const got = shares(renderOdds(combat(odds({ win: w, tie: t, loss: Math.max(0, Math.round((1 - w - t) * 1e4) / 1e4) }))));
    assert.equal(got[0] + got[1] + got[2], 100, JSON.stringify([w, t, got]));
  }
});

test("renderOdds: coloured parts, a bar split in the same proportions, and the number of simulations", () => {
  const html = renderOdds(combat(odds()));
  assert.match(html, /class="o-win"[^>]*>胜 62%/);
  assert.match(html, /class="o-tie"[^>]*>平 4%/);
  assert.match(html, /class="o-loss"[^>]*>负 34%/);
  assert.match(html, /class="m-win" style="width:62%"/);
  assert.match(html, /class="m-tie" style="width:4%"/);
  assert.match(html, /class="m-loss" style="width:34%"/);
  assert.match(text(html), /模拟 20000 次/);
  assert.match(text(renderOdds(combat(odds({ sims: 1, win: 0.5, tie: 0, loss: 0.5 })))), /模拟 1 次/);
  assert.doesNotMatch(text(html), /不支持|斩杀/);
});

test("renderOdds: nothing without odds, outside a combat, out of a game or on a stalled log", () => {
  assert.equal(renderOdds(combat(null)), "");
  assert.equal(renderOdds(combat(undefined)), "");
  assert.equal(renderOdds(state([], { odds: odds() })), "");                      // recruit phase
  assert.equal(renderOdds(combat(odds(), { in_game: false })), "");
  assert.equal(renderOdds(combat(odds(), { log_idle_seconds: 180 })), "");
  assert.notEqual(renderOdds(combat(odds(), { log_idle_seconds: 179 })), "");
  assert.equal(renderOdds(null), "");
  assert.equal(renderOdds({}), "");
});

test("renderOdds: unsupported minions add a warning, never the card ids", () => {
  const html = renderOdds(combat(odds({ unsupported: ["BG34_Giant_311", "<b>x</b>"] })));
  assert.match(text(html), /含模拟器不支持的随从，结果可能不准/);
  assert.doesNotMatch(html, /BG34_Giant_311|<b>/);
  assert.doesNotMatch(text(renderOdds(combat(odds({ unsupported: [] })))), /不支持/);
  assert.doesNotMatch(text(renderOdds(combat(odds({ unsupported: "BG1" })))), /不支持/);
});

test("renderOdds: a card whose text changed after it was checked marks the fight and is named", () => {
  const html = renderOdds(combat(odds({ changed: [{ id: "BG23_017", name: "鲜血勇士" }, { id: "X", name: "<b>豹</b>" }] })));
  assert.match(html, /odds-bar unsure/);
  assert.match(text(html), /可能不准/);
  assert.match(text(html), /卡面在核对后改过：鲜血勇士、/);
  assert.doesNotMatch(html, /<b>豹|BG23_017/);
  assert.doesNotMatch(text(html), /不支持|斩杀/);
  const many = [1, 2, 3, 4, 5].map((n) => ({ id: "C" + n, name: "牌" + n }));
  assert.match(text(renderOdds(combat(odds({ changed: many })))), /牌1、牌2、牌3等，/);
  const both = text(renderOdds(combat(odds({ changed: many, unsupported: ["BG1"] }))));
  assert.match(both, /卡面在核对后改过/);
  assert.match(both, /含模拟器不支持的随从/);
  for (const bad of [[], "x", null, [{ id: "A" }], [null]]) {
    assert.doesNotMatch(renderOdds(combat(odds({ changed: bad }))), /unsure/);
  }
});

test("renderOdds duos: odds for the whole round are called an estimate and say what they rest on", () => {
  const duo = (over) => renderOdds(combat(odds({ duo: true, scope: "round", stage: 1, ...over }), { mode: "duo" }));
  // the opposing partner still to come: his old board makes the estimate an upper bound, so no big
  // numbers, no meter; the figures and what they rest on go in small lines
  const startHtml = duo({ reserve_age_own: 0, reserve_age_opp: 3, front: { win: 0.9, tie: 0.05, loss: 0.05 },
                          lethal_taken: 0.5, damage_dealt: { mean: 5, max: 9, p10: 3, p90: 8 } });
  const start = text(startHtml);
  assert.match(start, /整轮估算/);
  assert.match(start, /对方队友还没上场，整轮结果未定/);
  assert.match(start, /己方后手按本回合的阵容，对方后手按 3 回合前的阵容估算：胜 62% · 平 4% · 负 34%/);
  assert.match(start, /对方队友现在的阵容多半比那时强，实际胜率通常更低/);
  assert.match(start, /首发对决：胜 90% · 平 5% · 负 5%/);
  assert.doesNotMatch(start, /斩杀|赢时多半打|输时多半掉|已按场上阵容重算|只算双方先上场|结果确定|模拟 \d+ 次/);
  assert.doesNotMatch(startHtml, /o-win|o-meter|unsure/);
  for (const age of [0, 1, 2]) assert.match(text(duo({ stage: 2, reserve_age_opp: age })), /整轮结果未定/);
  // 实战：己方第二人上场打对方第一人时报胜 100%，对方第二人上来后才变成负 100%
  const sure = { sims: 1, win: 1, tie: 0, loss: 0 };
  const called = duo({ ...sure, stage: 2, reserve_age_opp: 3 });
  assert.match(text(called), /整轮结果未定/);
  assert.match(text(called), /估算（已按场上阵容重算）：胜 100% · 平 0% · 负 0%/);
  assert.doesNotMatch(called, /o-win|结果确定/);
  assert.match(duo({ reserve_age_opp: 3, unsupported: ["BG1"] }), /odds-bar unsure/);
  // lost even against the old board, with the own partner's board this turn's: that holds, shown in full
  const lost = duo({ win: 0.01, tie: 0.02, loss: 0.97, reserve_age_own: 0, reserve_age_opp: 3 });
  assert.deepEqual(shares(lost), [1, 2, 97]);
  assert.match(text(lost), /整轮估算/);
  assert.match(text(lost), /对方队友还没上场，按他更早的阵容算都打不过/);
  assert.doesNotMatch(text(lost), /整轮结果未定|可能不准|结果确定/);
  assert.deepEqual(shares(duo({ win: 0, tie: 0, loss: 1, reserve_age_opp: 2 })), [0, 0, 100]);
  // ... but not when the own partner's board is an old one too (he is stronger now), or under 95%
  assert.match(text(duo({ win: 0, tie: 0, loss: 1, reserve_age_own: 1, reserve_age_opp: 3 })), /整轮结果未定/);
  assert.match(text(duo({ win: 0.04, tie: 0.02, loss: 0.94, reserve_age_opp: 3 })), /整轮结果未定/);
  // only the own partner still to come: an estimate in full, never called certain
  assert.doesNotMatch(text(duo({ ...sure, stage: 2, reserve_age_own: 1 })), /结果确定/);
  assert.match(text(duo({ ...sure, stage: 3 })), /结果确定/);
  const later = text(duo({ stage: 2, reserve_age_own: 1 }));
  assert.match(later, /整轮估算/);
  assert.match(later, /己方后手按 1 回合前的阵容估算（已按场上阵容重算）/);
  assert.doesNotMatch(later, /对方后手|首发对决：|未定|可能不准/);
  assert.deepEqual(shares(duo({ stage: 2, reserve_age_own: 5 })), [62, 4, 34]);
  const all = text(duo({ stage: 3 }));
  assert.match(all, /整轮(?!估算)/);
  assert.match(all, /后手都已上场，按场上实际阵容计算/);
  for (const bad of [-1, "3", NaN, null]) {
    assert.doesNotMatch(text(duo({ stage: 2, reserve_age_opp: bad })), /对方后手|未定/);
  }
  assert.doesNotMatch(text(duo({ front: { win: "x", tie: 0, loss: 0 }, reserve_age_opp: 1 })), /首发对决：/);
});

test("renderOdds: lethal chances from half a percent up", () => {
  const t = text(renderOdds(combat(odds({ lethal_taken: 0.012, lethal_dealt: 0.3373 }))));
  assert.match(t, /被斩杀 1\.2%/);
  assert.match(t, /斩杀对手 33\.7%/);
  const low = text(renderOdds(combat(odds({ lethal_taken: 0.0049, lethal_dealt: 0 }))));
  assert.doesNotMatch(low, /斩杀/);
  assert.match(text(renderOdds(combat(odds({ lethal_taken: 0.005 })))), /被斩杀 0\.5%/);
});

test("renderOdds: approximate odds get the same warning", () => {
  assert.match(text(renderOdds(combat(odds({ approx: true })))), /含模拟器不支持的随从，结果可能不准/);
  assert.doesNotMatch(text(renderOdds(combat(odds({ approx: false })))), /不支持/);
  assert.doesNotMatch(text(renderOdds(combat(odds({ approx: "yes" })))), /不支持/);
  const both = text(renderOdds(combat(odds({ approx: true, unsupported: ["BG1"] }))));
  assert.equal(both.split("含模拟器不支持的随从").length, 2);   // said once
});

test("renderOdds: a single simulation with a certain result says so", () => {
  for (const o of [odds({ sims: 1, win: 1, tie: 0, loss: 0 }), odds({ sims: 1, win: 0, tie: 0, loss: 1 }),
                   odds({ sims: 1, win: 0, tie: 1, loss: 0 })]) {
    const t = text(renderOdds(combat(o)));
    assert.match(t, /结果确定/);
    assert.doesNotMatch(t, /模拟 1 次/);
  }
  assert.match(text(renderOdds(combat(odds({ sims: 20000, win: 1, tie: 0, loss: 0 })))), /模拟 20000 次/);
});

test("renderOdds: any invalid share hides the bar instead of re-normalising the others", () => {
  for (const o of [odds({ win: NaN }), odds({ tie: "x" }), odds({ loss: Infinity }), odds({ win: -0.5 }),
                   odds({ tie: 2 }), odds({ loss: null }), odds({ win: undefined })]) {
    assert.equal(renderOdds(combat(o)), "", JSON.stringify(o));
  }
});

test("renderOdds: bad numbers never show as NaN or Infinity", () => {
  const bad = [
    odds({ win: NaN }), odds({ tie: "x", loss: Infinity }), odds({ win: -0.5, tie: 2, loss: null }),
    odds({ sims: NaN, lethal_taken: NaN, lethal_dealt: Infinity }), odds({ sims: "many", lethal_taken: "0.5" }),
    odds({ win: NaN, tie: NaN, loss: NaN }), odds({ win: 0, tie: 0, loss: 0 }), odds({ lethal_taken: 7 }),
  ];
  for (const o of bad) {
    const html = renderOdds(combat(o));
    assert.doesNotMatch(html, /NaN|Infinity|undefined|null/, JSON.stringify(o));
    if (html) {
      const got = shares(html);
      assert.equal(got[0] + got[1] + got[2], 100, JSON.stringify(o));
    }
  }
  assert.equal(renderOdds(combat(odds({ win: NaN, tie: NaN, loss: NaN }))), "");
  assert.doesNotMatch(text(renderOdds(combat(odds({ lethal_taken: 7 })))), /被斩杀 700/);
});

test("oddsPosition: top centre from the layout", () => {
  assert.deepEqual({ ...oddsPosition(LAYOUT, W, H) }, { left: 0.5 * W, top: 0.085 * H });
  assert.deepEqual({ ...oddsPosition({ ...LAYOUT, odds_x: 0.25, odds_y: 0.5 }, W, H) }, { left: 0.25 * W, top: 0.5 * H });
});


// ---- triples on the tier curve ----

const TIERS = [{ tier: 2, turn: 2 }, { tier: 3, turn: 4 }];
const diamonds = (svg) => (svg.match(/<path class="tri"/g) || []).length;

test("tierCurveSvg: one gold diamond per triple, above the step at that turn's tier", () => {
  const svg = tierCurveSvg(TIERS, 7, [{ count: 1, turn: 3 }, { count: 2, turn: 6 }]);
  assert.equal(diamonds(svg), 2);
  assert.doesNotMatch(svg, /undefined|NaN|null/);
  // turn 3 is on tier 2, turn 6 on tier 3: the diamonds sit just above those steps
  const step = (tier) => +svg.match(/<line class="grid"[^>]*y1="([\d.]+)"/g)[tier - 1].match(/y1="([\d.]+)"/)[1];
  const tops = [...svg.matchAll(/<path class="tri" d="M([\d.]+) ([\d.]+)/g)].map((m) => +m[2]);
  assert.ok(tops[0] < step(2) && step(2) - tops[0] < 20, "turn 3 above tier 2");
  assert.ok(tops[1] < step(3) && step(3) - tops[1] < 20, "turn 6 above tier 3");
  assert.doesNotMatch(svg, /class="tri-more"/);
});

test("tierCurveSvg: triples in one turn side by side, at most three marks, the third +N", () => {
  const same = (n, turn = 5) => Array.from({ length: n }, (_, k) => ({ count: k + 1, turn }));
  assert.equal(diamonds(tierCurveSvg(TIERS, 7, same(2))), 2);
  assert.equal(diamonds(tierCurveSvg(TIERS, 7, same(3))), 3);
  const five = tierCurveSvg(TIERS, 7, same(5));
  assert.equal(diamonds(five), 2);
  assert.match(five, /<text class="tri-more"[^>]*>\+3<\/text>/);
  const xs = [...tierCurveSvg(TIERS, 7, same(3)).matchAll(/<path class="tri" d="M([\d.]+)/g)].map((m) => +m[1]);
  assert.equal(new Set(xs).size, 3, "side by side");
});

test("tierCurveSvg: without triples the output is unchanged", () => {
  const plain = tierCurveSvg(TIERS, 7);
  assert.equal(tierCurveSvg(TIERS, 7, []), plain);
  assert.equal(tierCurveSvg(TIERS, 7, undefined), plain);
  assert.equal(tierCurveSvg(TIERS, 7, null), plain);
  assert.equal(diamonds(plain), 0);
});

test("tierCurveSvg: invalid triple entries are skipped, never NaN, marks stay in the view box", () => {
  const bad = [null, {}, { turn: 0 }, { turn: -2 }, { turn: 2.5 }, { turn: "3" }, { turn: NaN }, { turn: Infinity }, "x"];
  const svg = tierCurveSvg(TIERS, 7, bad.concat([{ count: 1, turn: 4 }]));
  assert.equal(diamonds(svg), 1);
  assert.doesNotMatch(svg, /undefined|NaN|null|Infinity/);
  assert.equal(tierCurveSvg(TIERS, 7, "x"), tierCurveSvg(TIERS, 7));
  const late = tierCurveSvg([{ tier: 7, turn: 2 }], 30, Array.from({ length: 6 }, () => ({ turn: 30 })));
  const [, vw, vh] = late.match(/viewBox="0 0 (\d+) (\d+)"/).map(Number);
  for (const [, name, v] of late.matchAll(/\b(x|y|cx|cy)="(-?[\d.]+)"/g)) {
    assert.ok(Number(v) >= 0 && Number(v) <= (name.includes("x") ? vw : vh), name + "=" + v);
  }
  for (const [, x, y] of late.matchAll(/<path class="tri" d="M([\d.]+) ([\d.]+)/g)) {
    assert.ok(+x - 4 >= 0 && +x + 4 <= vw && +y >= 0, x + "," + y);
  }
});

test("renderCard: triple history goes on the curve, and the title says so only when there are any", () => {
  const p = player({ triple_history: [{ count: 1, turn: 3 }] });
  const html = renderCard(p, state([p]));
  assert.equal(diamonds(html), 1);
  assert.match(text(html), /升本曲线 · ◆ 三连/);
  const none = renderCard(player(), state([]));
  assert.equal(diamonds(none), 0);
  assert.doesNotMatch(text(none), /◆/);
  assert.doesNotMatch(text(renderCard(player({ triple_history: [{ turn: "x" }] }), state([]))), /◆/);
});


// ---- board title: the tier back then, and a hint that it may have changed ----

function boardOf(over, boardOver) {
  const p = player({ tier: 4, triples: 1, ...over });
  p.last_board = { ...p.last_board, turns_ago: 2, tier: 4, triples: 1, ...boardOver };
  return p;
}

test("renderCard: board title says the tier back then", () => {
  const p = boardOf({}, { turns_ago: 3 });
  assert.match(text(renderCard(p, state([p]))), /上次阵容 · 3 回合前 · 当时 4 本/);
  const ghost = boardOf({}, { turns_ago: 0, ghost: true });
  assert.match(text(renderCard(ghost, state([ghost]))), /上次阵容 · 本回合 · 当时 4 本 · 残影/);
});

test("boardStale: higher tier now, more triples now, or more than two turns ago", () => {
  const stale = (over, boardOver) => { const p = boardOf(over, boardOver); return boardStale(p, p.last_board); };
  assert.equal(stale({}, {}), false);
  assert.equal(stale({ tier: 5 }, {}), true);
  assert.equal(stale({ triples: 2 }, {}), true);
  assert.equal(stale({}, { turns_ago: 3 }), true);
  assert.equal(stale({ tier: 3, triples: 0 }, { turns_ago: 2 }), false);
  assert.equal(stale({}, { tier: null, triples: undefined }), false);
  assert.equal(boardStale(null, null), false);
  assert.equal(boardStale({}, {}), false);
});

test("renderCard: 可能已变 after the title only when the board is stale", () => {
  for (const [over, boardOver] of [[{ tier: 5 }, {}], [{ triples: 3 }, {}], [{}, { turns_ago: 4 }]]) {
    const p = boardOf(over, boardOver);
    const html = renderCard(p, state([p]));
    assert.match(html, /<span class="stale">可能已变<\/span>/, JSON.stringify([over, boardOver]));
  }
  const fresh = boardOf({}, {});
  assert.doesNotMatch(renderCard(fresh, state([fresh])), /可能已变/);
});

test("renderCard: a board without a tier leaves out 当时 and leaks nothing", () => {
  for (const tier of [null, undefined, NaN, "x", 0]) {
    const p = boardOf({ tier: "<b>" }, { tier, triples: undefined, turns_ago: 1 });
    const html = renderCard(p, state([p]));
    assert.doesNotMatch(text(html), /当时/);
    assert.match(text(html), /上次阵容 · 1 回合前/);
    assert.doesNotMatch(html, /undefined|null|NaN/);
  }
});


// ---- damage spread under the odds bar ----

const dmg = (p10, p90) => ({ mean: 5, max: 20, p10, p90 });

test("renderOdds: damage spread for both sides, one side, or a single number", () => {
  assert.match(text(renderOdds(combat(odds({ damage_dealt: dmg(3, 9), damage_taken: dmg(5, 12) })))),
               /赢时多半打 3–9 · 输时多半掉 5–12/);
  const dealtOnly = text(renderOdds(combat(odds({ damage_dealt: dmg(3, 9) }))));
  assert.match(dealtOnly, /赢时多半打 3–9/);
  assert.doesNotMatch(dealtOnly, /输时/);
  const takenOnly = text(renderOdds(combat(odds({ damage_taken: dmg(5, 12) }))));
  assert.match(takenOnly, /输时多半掉 5–12/);
  assert.doesNotMatch(takenOnly, /赢时/);
  assert.match(text(renderOdds(combat(odds({ damage_dealt: dmg(6, 6), damage_taken: dmg(4, 7) })))),
               /赢时多半打 6 · 输时多半掉 4–7/);
  assert.match(renderOdds(combat(odds({ damage_dealt: dmg(3, 9) }))), /<div class="o-dmg">/);
});

test("renderOdds: a certain result shows its damage the same way", () => {
  const t = text(renderOdds(combat(odds({ sims: 1, win: 1, tie: 0, loss: 0, damage_dealt: dmg(7, 7) }))));
  assert.match(t, /结果确定/);
  assert.match(t, /赢时多半打 7/);
});

test("renderOdds: no spread line without percentiles, and bad ones never show", () => {
  assert.doesNotMatch(renderOdds(combat(odds())), /o-dmg|赢时|输时/);
  assert.doesNotMatch(text(renderOdds(combat(odds({ damage_dealt: { mean: 5, max: 9 } })))), /赢时/);
  const bad = [dmg(NaN, 3), dmg(3, Infinity), dmg("3", 4), dmg(null, 4), dmg(5, 3), dmg(-1, 3), dmg(3, 1000),
               dmg(2.5, 4), dmg(undefined, undefined), null, "x", 7];
  for (const d of bad) {
    const html = renderOdds(combat(odds({ damage_dealt: d, damage_taken: d })));
    assert.doesNotMatch(html, /NaN|Infinity|undefined|null|赢时|输时|o-dmg/, JSON.stringify(d));
  }
  const mixed = text(renderOdds(combat(odds({ damage_dealt: dmg(NaN, 3), damage_taken: dmg(2, 8) }))));
  assert.match(mixed, /输时多半掉 2–8/);
  assert.doesNotMatch(mixed, /赢时|NaN/);
});

test("renderOdds: no damage line for a side whose chance shows as 0%", () => {
  const both = { damage_dealt: dmg(3, 10), damage_taken: dmg(5, 12) };
  const noWin = text(renderOdds(combat(odds({ win: 0.004, tie: 0.1, loss: 0.896, ...both }))));
  assert.match(noWin, /胜 0%/);
  assert.match(noWin, /输时多半掉 5–12/);
  assert.doesNotMatch(noWin, /赢时/);
  const noLoss = text(renderOdds(combat(odds({ win: 0.9, tie: 0.096, loss: 0.004, ...both }))));
  assert.match(noLoss, /负 0%/);
  assert.match(noLoss, /赢时多半打 3–10/);
  assert.doesNotMatch(noLoss, /输时/);
  const tieOnly = renderOdds(combat(odds({ win: 0, tie: 1, loss: 0, ...both })));
  assert.doesNotMatch(tieOnly, /赢时|输时|o-dmg/);
  const half = text(renderOdds(combat(odds({ win: 0.006, tie: 0.5, loss: 0.494, ...both }))));
  assert.match(half, /胜 1%/);
  assert.match(half, /赢时多半打 3–10 · 输时多半掉 5–12/);
});

test("cardTop: pinned to the top, below the odds bar when it shows, inside the screen", () => {
  assert.equal(cardTop(LAYOUT, 240, 900, 0), 9);
  assert.equal(cardTop({ ...LAYOUT, card_y: 0 }, 240, 900, 0), 4);
  assert.equal(cardTop(LAYOUT, 240, 900, 130), 136);
  assert.equal(cardTop({ ...LAYOUT, card_y: 0.9 }, 240, 900, 0), 900 - 240 - 4);
  assert.equal(cardTop(LAYOUT, 240, 900, NaN), 9);
});

test("death turn: shown in the card title and as a red cross where the curve stops", () => {
  const dead = { player_id: 3, hero_name: "英雄", dead: true, dead_turn: 7, tier: 4,
                 tier_history: [{ tier: 2, turn: 2 }, { tier: 4, turn: 6 }], triple_history: [] };
  const html = renderCard(dead, { turn: 12, phase: "recruit" });
  assert.match(html, /已淘汰 · 第 7 回合/);
  assert.match(html, /class="died"/);
  assert.doesNotMatch(html, /class="now"/);
  assert.match(html, />7<\/text>/);
  const svg = tierCurveSvg(dead.tier_history, 12, [], 7);
  assert.match(svg, />12<\/text>|class="died"/);
  for (const bad of [undefined, null, NaN, 0, -3, "x"]) {
    const h = renderCard({ ...dead, dead_turn: bad }, { turn: 12 });
    assert.match(h, /已淘汰<\/span>/);
    assert.doesNotMatch(h, /NaN|undefined|null|class="died"/);
  }
  const alive = renderCard({ ...dead, dead: false }, { turn: 12 });
  assert.doesNotMatch(alive, /已淘汰|class="died"/);
  assert.equal(tierCurveSvg(dead.tier_history, 12, []), tierCurveSvg(dead.tier_history, 12, [], 0));
});

// ---- hero picks: one tag above each offered hero ----

const META = { source: "Firestone", mmr: 50, period: "last-patch", updated: "2026-12-06T12:00:00.000Z",
               data_points: 229363, stale: false };

function stats(over) {
  return { pick_rate: 0.16, avg_position: 3.98, conservative: 4.1, top4_rate: 0.58, win_rate: 0.16, games: 1467, ...over };
}

function pick(card, name, over) {
  return { card_id: card, base_card_id: card, locked: false, name, stats: stats(), ...over };
}

function picksState(choices, over) {
  return { in_game: true, turn: 0, phase: "recruit", players: [], problems: [], log_idle_seconds: 0,
           hero_choices: choices, hero_stats_meta: META, ...over };
}

const FOUR = [
  pick("HERO_A", "甲", { stats: stats({ avg_position: 4.2, conservative: 4.3 }) }),
  pick("HERO_B", "乙", { locked: true, stats: stats({ avg_position: 3.5, conservative: 3.6 }) }),
  pick("HERO_C", "丙", { stats: stats({ avg_position: 3.81, conservative: 3.9, games: 17000 }) }),
  pick("HERO_D_SKIN_A", "丁", { base_card_id: "HERO_D", stats: null }),
];

function heroPicks(st) {
  return renderHeroPicks(st, LAYOUT, W, H);
}

function tags(html) {
  return html.split('<div class="pk-foot">')[0].split('<div class="pk-tag').slice(1);
}

function tagPos(tag) {
  const m = tag.match(/left:([\d.]+)px;top:([\d.]+)px;max-width:([\d.]+)px/);
  return m ? m.slice(1).map(Number) : null;
}

function footer(html) {
  const m = html.match(/<div class="pk-foot">([^<]*)<\/div>/);
  return m ? m[1] : null;
}

test("pickRects: four heroes from pick_first_x by pick_step_x, bottom edge at pick_y", () => {
  const r = pickRects(LAYOUT, W, H, 4);
  assert.equal(r.length, 4);
  r.forEach((x, k) => {
    assert.ok(Math.abs(x.x - (0.245 + 0.17 * k) * W) < 1e-6, String(k));
    assert.ok(Math.abs(x.y - 0.20 * H) < 1e-6 && Math.abs(x.w - 0.15 * W) < 1e-6);
  });
});

test("pickRects: fewer heroes are centred on the middle of the four places, same spacing", () => {
  const mid = (0.245 + 0.17 * 1.5) * W, step = 0.17 * W;
  const three = pickRects(LAYOUT, W, H, 3).map((r) => r.x);
  const two = pickRects(LAYOUT, W, H, 2).map((r) => r.x);
  [[three, [-1, 0, 1]], [two, [-0.5, 0.5]]].forEach(([got, offs]) => {
    assert.equal(got.length, offs.length);
    got.forEach((x, k) => assert.ok(Math.abs(x - (mid + offs[k] * step)) < 1e-6, `${got.length}:${k}`));
  });
  assert.equal(pickRects(LAYOUT, W, H, 1)[0].x, mid);
  assert.deepEqual([...pickRects(LAYOUT, W, H, 0)], []);
  assert.deepEqual([...pickRects(LAYOUT, W, H, "x")], []);
  const moved = pickRects({ ...LAYOUT, pick_first_x: 0.1, pick_step_x: 0.2, pick_y: 0.3, pick_w: 0.1 }, W, H, 4);
  assert.deepEqual([...moved.map((r) => Math.round(r.x))], [0.1, 0.3, 0.5, 0.7].map((f) => Math.round(f * W)));
  assert.equal(moved[0].y, 0.3 * H);
  assert.equal(moved[0].w, 0.1 * W);
});

test("renderHeroPicks: one tag per hero, placed above it, with the numbers and no portrait or name", () => {
  const html = heroPicks(picksState(FOUR));
  const t = tags(html);
  assert.equal(t.length, 4);
  const rects = pickRects(LAYOUT, W, H, 4);
  t.forEach((tag, k) => {
    const [left, top, maxw] = tagPos(tag);
    assert.ok(Math.abs(left - rects[k].x) < 0.06 && Math.abs(top - rects[k].y) < 0.06 && Math.abs(maxw - rects[k].w) < 0.06);
  });
  assert.doesNotMatch(tags(html).join(""), /\/art\/|甲|乙|丙|丁|HERO_/);
  const first = text(t[0]);
  for (const part of ["均 4.20", "选 16% · 前四 58% · 吃鸡 16%", "1467局"]) assert.ok(first.includes(part), part);
  assert.ok(text(t[2]).includes("1.7万局"), text(t[2]));
});

test("renderHeroPicks: three heroes are placed like pickRects for three", () => {
  const t = tags(heroPicks(picksState(FOUR.slice(0, 3))));
  const rects = pickRects(LAYOUT, W, H, 3);
  assert.deepEqual(t.map((tag) => Math.round(tagPos(tag)[0])), [...rects.map((r) => Math.round(r.x))]);
});

test("renderHeroPicks: rank badges by conservative estimate, skipping locked heroes and heroes without data", () => {
  const t = tags(heroPicks(picksState(FOUR)));
  const badge = (x) => (x.match(/<span class="hp-rank([^"]*)">(\d+)<\/span>/) || []).slice(1);
  assert.deepEqual(badge(t[2]), [" hp-gold", "1"]);       // 3.9 beats 4.3
  assert.deepEqual(badge(t[0]), ["", "2"]);
  assert.deepEqual(badge(t[1]), []);                       // locked, though its numbers are the best
  assert.deepEqual(badge(t[3]), []);                       // no data
});

test("renderHeroPicks: a locked hero is greyed and says 未解锁, its numbers still shown", () => {
  const t = tags(heroPicks(picksState(FOUR)));
  assert.match(t[1], /^ pk-locked"/);
  assert.match(text(t[1]), /未解锁/);
  assert.match(text(t[1]), /均 3\.50/);
  assert.doesNotMatch(text(t[0]), /未解锁/);
  assert.doesNotMatch(t[0], /pk-locked/);
});

test("renderHeroPicks: a hero without statistics says 暂无数据", () => {
  const t = tags(heroPicks(picksState(FOUR)));
  assert.match(text(t[3]), /暂无数据/);
  assert.doesNotMatch(text(t[3]), /均|选|前四|吃鸡|局/);
});

test("renderHeroPicks: the data source as one line at the bottom centre", () => {
  const html = heroPicks(picksState(FOUR));
  assert.equal(footer(html), "数据来自 Firestone · 前 50% · 最近补丁 · 22.9 万局 · 12-06 更新");
  const seven = heroPicks(picksState(FOUR, { hero_stats_meta: { ...META, period: "past-seven", data_points: 280029 } }));
  assert.equal(footer(seven), "数据来自 Firestone · 前 50% · 最近 7 天 · 28.0 万局 · 12-06 更新");
  const stale = heroPicks(picksState(FOUR, { hero_stats_meta: { ...META, stale: true } }));
  assert.ok(footer(stale).endsWith("· 12-06 更新 · 离线缓存"), footer(stale));
});

test("renderHeroPicks: without statistics only the footer says so", () => {
  const none = heroPicks(picksState(FOUR, { hero_stats_meta: null }));
  assert.equal(footer(none), "英雄数据暂不可用");
  assert.equal(tags(none).length, 0);
  assert.doesNotMatch(text(none), /均|选|前四|吃鸡|暂无数据|未解锁|Firestone/);
});

test("renderHeroPicks: empty without hero choices or when the log has stopped", () => {
  assert.equal(heroPicks(picksState([])), "");
  assert.equal(heroPicks(picksState(undefined)), "");
  assert.equal(heroPicks(picksState("x")), "");
  assert.equal(heroPicks(null), "");
  assert.equal(heroPicks(picksState(FOUR, { log_idle_seconds: 600 })), "");
  assert.equal(heroPicks(picksState(FOUR, { in_game: false })), "");
});

test("renderHeroPicks: bad numbers never show as NaN, undefined or null", () => {
  const bad = [
    pick("HERO_A", "甲", { stats: { pick_rate: NaN, avg_position: "3.5", conservative: Infinity, top4_rate: -1,
                                    win_rate: 7, games: -5 } }),
    pick("HERO_B", "乙", { stats: { pick_rate: null, avg_position: 3.7, conservative: null, top4_rate: undefined,
                                    win_rate: null, games: 1.5e9 } }),
    pick("HERO_C", undefined, { card_id: undefined, base_card_id: null, locked: "yes", stats: "x" }),
    null,
    { stats: stats({ avg_position: 99 }) },
  ];
  const metas = [META, { source: 1, mmr: NaN, period: 7, updated: "garbage", data_points: -1, stale: "x" },
                 { mmr: undefined, updated: null, data_points: Infinity }, "x"];
  for (const meta of metas) {
    const html = heroPicks(picksState(bad, { hero_stats_meta: meta }));
    assert.doesNotMatch(text(html), /NaN|undefined|null|Infinity/, JSON.stringify(meta));
    assert.doesNotMatch(html, /NaN|undefined|Infinity/, JSON.stringify(meta));
  }
  for (const layout of [{}, { ...LAYOUT, pick_w: NaN }]) {
    assert.doesNotMatch(renderHeroPicks(picksState(FOUR), layout, W, H), /NaN|undefined|Infinity/);
  }
  const t = tags(heroPicks(picksState(bad)));
  assert.equal(t.length, 5);
  assert.match(text(t[1]), /均 3\.70/);
  assert.doesNotMatch(text(t[1]), /选|前四|吃鸡/);
  assert.match(text(t[0]), /暂无数据/);           // no usable average place
  assert.doesNotMatch(t.join(""), /hp-rank/);      // no valid conservative estimate anywhere
});

test("renderHeroPicks: names and card ids never reach the page", () => {
  const html = heroPicks(picksState([pick("HERO_A", "<script>alert(1)</script>"),
                                     pick("bad id\" onerror=\"x", "<b>x</b>")]));
  assert.doesNotMatch(html, /<script>|<b>x|alert|onerror/);
});

test("renderCalibration: dashed boxes 英雄 1 to 英雄 4 where the hero tags go, besides the eight slots", () => {
  const html = renderCalibration(LAYOUT, W, H);
  const boxes = html.split('<div class="slot pick-slot"').slice(1);
  assert.equal(boxes.length, 4);
  const rects = pickRects(LAYOUT, W, H, 4);
  boxes.forEach((b, k) => {
    assert.ok(b.includes("<span>英雄 " + (k + 1) + "</span>"), b);
    const m = b.match(/left:([\d.]+)px;top:([\d.]+)px;width:([\d.]+)px;height:([\d.]+)px/).slice(1).map(Number);
    assert.ok(Math.abs(m[0] + m[2] / 2 - rects[k].x) < 0.06, "centred");
    assert.ok(Math.abs(m[1] + m[3] - rects[k].y) < 0.06, "bottom edge");
    assert.ok(Math.abs(m[2] - rects[k].w) < 0.06, "width");
  });
  assert.equal(html.split('<div class="slot"').length - 1, 8);
});

test("picksPosition: centred, top edge from picks_y (the timewarp bar)", () => {
  assert.deepEqual({ ...picksPosition(LAYOUT, W, H) }, { left: W / 2, top: 0.02 * H });
  assert.deepEqual({ ...picksPosition({ ...LAYOUT, picks_y: 0.5 }, W, H) }, { left: W / 2, top: 0.5 * H });
});

// ---- timewarped tavern ----

const TW_META = { source: "Firestone", mmr: 50, period: "last-patch", kind: "timewarp",
                  updated: "2026-12-06T12:00:00.000Z", data_points: 467027, stale: false };

function twStats(over) {
  return { avg_position: 3.4, impact: -0.56, played: 14336, ...over };
}

function offer(card, name, over) {
  return { card_id: card, tier: 3, name, stats: twStats(), ...over };
}

function twState(offers, over) {
  return { in_game: true, turn: 6, phase: "recruit", players: [], problems: [], log_idle_seconds: 0,
           hero_choices: [], timewarp_offers: offers, timewarp_stats_meta: TW_META, ...over };
}

const FIVE = [
  offer("TW_A", "甲", { stats: twStats({ impact: 0.58, avg_position: 4.47, played: 4890 }) }),
  offer("TW_B", "乙"),
  offer("TW_C", "丙", { stats: null }),
  offer("TW_D", "丁", { stats: twStats({ impact: 0.004, avg_position: 3.9 }) }),
  offer("TW_E", "戊", { stats: twStats({ impact: -1.2, avg_position: 2.75, played: 132 }) }),
];

function twCells(html) {
  return html.split('<div class="hp-cell').slice(1);
}

test("renderTimewarp: one cell per offered card, in order, with art, name and numbers", () => {
  const c = twCells(renderTimewarp(twState(FIVE)));
  assert.equal(c.length, 5);
  assert.deepEqual(c.map((x) => (x.match(/\/art\/([A-Za-z0-9_]+)\.jpg/) || [])[1]), ["TW_A", "TW_B", "TW_C", "TW_D", "TW_E"]);
  assert.deepEqual(c.map((x) => (text(x).match(/[甲乙丙丁戊]/) || [])[0]), ["甲", "乙", "丙", "丁", "戊"]);
  const second = text(c[1]);
  for (const part of ["影响 −0.56", "打出后均 3.40", "1.4万次"]) assert.ok(second.includes(part), part);
  assert.ok(text(c[0]).includes("影响 +0.58") && text(c[0]).includes("4890次"), text(c[0]));
  assert.ok(text(c[4]).includes("132次"), text(c[4]));
});

test("renderTimewarp: rank badges by impact among the cards with data, best in gold", () => {
  const c = twCells(renderTimewarp(twState(FIVE)));
  const badge = (x) => (x.match(/<span class="hp-rank([^"]*)">(\d+)<\/span>/) || []).slice(1);
  assert.deepEqual(c.map(badge), [["", "4"], ["", "2"], [], ["", "3"], [" hp-gold", "1"]]);
});

test("renderTimewarp: negative impact green, positive red, near zero grey as ±0.00", () => {
  const c = twCells(renderTimewarp(twState(FIVE)));
  const cls = (x) => (x.match(/class="tw-impact ([a-z-]+)"/) || [])[1];
  assert.deepEqual([cls(c[0]), cls(c[1]), cls(c[3]), cls(c[4])], ["tw-bad", "tw-good", "tw-even", "tw-good"]);
  assert.ok(text(c[3]).includes("影响 ±0.00"), text(c[3]));
  const tiny = twCells(renderTimewarp(twState([offer("TW_A", "甲", { stats: twStats({ impact: -0.0049 }) })])));
  assert.ok(text(tiny[0]).includes("影响 ±0.00") && /tw-even/.test(tiny[0]));
  assert.doesNotMatch(text(renderTimewarp(twState(FIVE))), /-0\.|−0\.00/);   // a real minus sign, never "−0.00"
});


test("renderTimewarp: a card without statistics says 暂无数据", () => {
  const c = twCells(renderTimewarp(twState(FIVE)));
  assert.match(text(c[2]), /暂无数据/);
  assert.doesNotMatch(text(c[2]), /影响|打出后|次/);
});

test("renderTimewarp: footer from the meta, offline cache, and without statistics", () => {
  const html = text(renderTimewarp(twState(FIVE)));
  assert.ok(html.includes("数据来自 Firestone · 前 50% · 最近补丁 · 12-06 更新 · 影响值越小越好"), html);
  const quarter = text(renderTimewarp(twState(FIVE, { timewarp_stats_meta: { ...TW_META, mmr: 25 } })));
  assert.ok(quarter.includes("数据来自 Firestone · 前 25% · 最近补丁 · 12-06 更新 · 影响值越小越好"), quarter);
  const stale = text(renderTimewarp(twState(FIVE, { timewarp_stats_meta: { ...TW_META, stale: true } })));
  assert.ok(stale.includes("12-06 更新 · 离线缓存 · 影响值越小越好"), stale);
  const none = renderTimewarp(twState(FIVE, { timewarp_stats_meta: null }));
  assert.match(text(none), /时空扭曲数据暂不可用/);
  assert.equal(twCells(none).length, 5);
  assert.doesNotMatch(text(none), /影响|打出后|暂无数据|Firestone/);
  assert.doesNotMatch(none, /hp-rank/);
  assert.match(none, /\/art\/TW_A\.jpg/);
  assert.doesNotMatch(html + text(none), /选择率/);
});

test("renderTimewarp: empty without offers or when the log has stopped", () => {
  assert.equal(renderTimewarp(twState([])), "");
  assert.equal(renderTimewarp(twState(undefined)), "");
  assert.equal(renderTimewarp(twState("x")), "");
  assert.equal(renderTimewarp(null), "");
  assert.equal(renderTimewarp(twState(FIVE, { log_idle_seconds: 600 })), "");
  assert.equal(renderTimewarp(twState(FIVE, { in_game: false })), "");
});

test("renderTimewarp: at most seven cells", () => {
  const many = Array.from({ length: 9 }, (_, k) => offer("TW_" + k, "牌" + k));
  const c = twCells(renderTimewarp(twState(many)));
  assert.equal(c.length, 7);
  assert.match(c[6], /\/art\/TW_6\.jpg/);
});

test("renderTimewarp: bad numbers never show as NaN, undefined or null", () => {
  const bad = [
    offer("TW_A", "甲", { stats: { avg_position: "3.5", impact: NaN, played: -5 } }),
    offer("TW_B", "乙", { stats: { avg_position: 3.7, impact: Infinity, played: 1.5e9 } }),
    offer("TW_C", "丙", { stats: { avg_position: 9, impact: -0.3, played: 10 } }),
    offer("TW_D", "丁", { stats: { avg_position: 3.1, impact: -0.2, played: null } }),
    offer(undefined, undefined, { stats: "x", tier: "y" }),
    null,
  ];
  const metas = [TW_META, { source: 1, mmr: NaN, period: 7, updated: "garbage", stale: "x" },
                 { mmr: undefined, updated: null }, "x"];
  for (const meta of metas) {
    const html = renderTimewarp(twState(bad, { timewarp_stats_meta: meta }));
    assert.doesNotMatch(text(html), /NaN|undefined|null|Infinity/, JSON.stringify(meta));
    assert.doesNotMatch(html, /NaN|undefined|null|Infinity/, JSON.stringify(meta));
  }
  const c = twCells(renderTimewarp(twState(bad)));
  assert.equal(c.length, 6);
  for (const k of [0, 1, 2]) assert.match(text(c[k]), /暂无数据/);
  assert.ok(text(c[3]).includes("影响 −0.20") && text(c[3]).includes("打出后均 3.10"), text(c[3]));
  assert.doesNotMatch(text(c[3]), /次/);
  assert.doesNotMatch(renderTimewarp(twState(FIVE)), /全回合|tw-all/);
  assert.deepEqual((c[3].match(/<span class="hp-rank([^"]*)">(\d+)<\/span>/) || []).slice(1), [" hp-gold", "1"]);
});

test("renderTimewarp: names and ids are escaped", () => {
  const html = renderTimewarp(twState([offer("TW_A", "<script>alert(1)</script>"),
                                       offer("bad id\" onerror=\"x", "<b>x</b>")]));
  assert.doesNotMatch(html, /<script>|<b>x/);
  assert.match(html, /&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
  assert.doesNotMatch(html, /onerror="x/);
});

test("renderOdds: an unsure fight is flagged up front and makes no lethal or certainty claims", () => {
  const base = { in_game: true, phase: "combat", log_idle_seconds: 0 };
  const odds = { turn: 12, win: 1, tie: 0, loss: 0, sims: 20000, lethal_dealt: 1, lethal_taken: 0,
                 damage_dealt: { mean: 15, max: 15, p10: 15, p90: 15 } };
  const sure = renderOdds({ ...base, odds: { ...odds, unsupported: [] } });
  assert.doesNotMatch(sure, /unsure|o-warn/);
  assert.match(sure, /斩杀对手 100\.0%/);
  for (const extra of [{ unsupported: ["BG37_014"] }, { unsupported: [], approx: true }]) {
    const html = renderOdds({ ...base, odds: { ...odds, ...extra } });
    assert.match(html, /class="odds-bar unsure"/);
    assert.match(html, /class="o-warn-tag">可能不准</);
    assert.match(html, /含模拟器不支持的随从，结果可能不准/);
    assert.doesNotMatch(html, /斩杀|结果确定|BG37_014/);
  }
  const one = renderOdds({ ...base, odds: { ...odds, sims: 1, unsupported: ["X_1"] } });
  assert.doesNotMatch(one, /结果确定/);
});

test("renderOdds: no damage range for an unsure fight; a ghost opponent is said in words", () => {
  const base = { in_game: true, phase: "combat", log_idle_seconds: 0, turn: 12 };
  const odds = { turn: 12, opponent_player_id: 3, win: 0.6, tie: 0, loss: 0.4, sims: 20000, unsupported: [],
                 damage_dealt: { mean: 26, max: 33, p10: 24, p90: 33 }, damage_taken: { mean: 9, max: 12, p10: 8, p90: 11 } };
  assert.match(renderOdds({ ...base, odds }), /赢时多半打 24–33 · 输时多半掉 8–11/);
  assert.doesNotMatch(renderOdds({ ...base, odds: { ...odds, unsupported: ["BG27_556"] } }), /赢时多半打|输时多半掉/);
  assert.doesNotMatch(renderOdds({ ...base, odds: { ...odds, approx: true } }), /赢时多半打|输时多半掉/);
  const ghost = { player_id: 3, last_board: { ghost: true, turn: 12, minions: [] } };
  const g = renderOdds({ ...base, odds, players: [ghost] });
  assert.match(g, /对手是残影，赢了也不掉血 · 输时多半掉 8–11/);
  assert.doesNotMatch(g, /赢时多半打/);
  // an older ghost board, another player, or a live opponent: the range as usual
  for (const pl of [{ ...ghost, last_board: { ghost: true, turn: 9 } }, { ...ghost, player_id: 4 },
                    { player_id: 3, last_board: { ghost: false, turn: 12 } }, null, { player_id: 3 }]) {
    assert.match(renderOdds({ ...base, odds, players: [pl] }), /赢时多半打 24–33/);
  }
});


// ---- duos: the odds bar is for the first pair of boards only, and the page says so ----

const DUO_NOTICE = "双打模式：整轮胜率是估算";

test("duos: the odds bar shows only odds marked as the first pair's, labelled, without damage or lethal", () => {
  const players = lobby([player({ player_id: 2, place: 1 }), player({ player_id: 3, place: 2, is_teammate: true })]);
  const solo = state(players);
  assert.notEqual(renderCard(players[0], solo), "");
  assert.notEqual(renderBadges(solo, LAYOUT, W, H), "");
  assert.notEqual(renderOdds(combat(odds())), "");
  assert.equal(renderOdds(combat(odds(), { mode: "duo" })), "");            // solo odds in a duos game
  assert.equal(renderOdds(combat(odds({ duo: true }))), "");                // duos odds in a solo game
  const full = odds({ duo: true, lethal_taken: 0.5, lethal_dealt: 0.5, damage_dealt: { mean: 5, max: 9, p10: 3, p90: 8 },
                      damage_taken: { mean: 5, max: 9, p10: 3, p90: 8 } });
  const html = renderOdds(combat(full, { mode: "duo" }));
  // no big numbers and no meter: the round is not decided by the first pair
  assert.doesNotMatch(html, /o-win|o-loss|o-meter|结果确定|模拟 \d+ 次/);
  assert.match(text(html), /首发对决/);
  assert.match(text(html), /整轮结果要等队友上场/);
  assert.match(text(html), /首发对决：胜 62% · 平 4% · 负 34%/);
  assert.match(text(html), /只算双方先上场的阵容谁能打赢，不含后上场的队友/);
  assert.doesNotMatch(text(html), /斩杀|赢时多半打|输时多半掉|残影/);
  const sure = renderOdds(combat(odds({ duo: true, sims: 1, win: 1, tie: 0, loss: 0 }), { mode: "duo" }));
  assert.doesNotMatch(sure, /结果确定|o-win/);
  assert.match(text(sure), /首发对决：胜 100% · 平 0% · 负 0%/);
  const unsure = text(renderOdds(combat(odds({ duo: true, approx: true }), { mode: "duo" })));
  assert.match(unsure, /首发对决/);
  assert.match(unsure, /可能不准/);
});

test("duos: the status line always carries the notice during the game, after any other message", () => {
  assert.equal(statusText(state([], { mode: "duo" }), true), DUO_NOTICE + "；时空扭曲牌没有双打统计");
  assert.ok(statusText(state([], { mode: "duo", problems: ["甲"] }), true).startsWith("甲 · " + DUO_NOTICE));
  assert.equal(statusText(state([], { mode: "duo", in_game: false }), true), "");
  assert.equal(statusText(state([], { mode: "solo" }), true), "");
  assert.equal(statusText(state([], { mode: "duo" }), false), "与读日志的服务断开，正在重连…");
});

test("duos: hero tags still show, with 双打 in the footer and no 前四 rate", () => {
  const duoMeta = { ...META, data_points: 42764, mode: "duo" };
  const choices = FOUR.map((c) => (c.stats ? { ...c, stats: { ...c.stats, top4_rate: null } } : c));
  const html = heroPicks(picksState(choices, { mode: "duo", hero_stats_meta: duoMeta }));
  assert.equal(tags(html).length, 4);
  assert.match(footer(html), /^数据来自 Firestone · 双打 · /);
  assert.doesNotMatch(text(html), /前四/);
  assert.doesNotMatch(footer(heroPicks(picksState(FOUR))), /双打/);   // solo unchanged
});

test("duos: the timewarp bar still lists the cards, without statistics and saying why", () => {
  const html = renderTimewarp(twState(FIVE.map((o) => ({ ...o, stats: null })),
                                      { mode: "duo", timewarp_stats_meta: null }));
  assert.equal(twCells(html).length, 5);
  assert.match(text(html), /时空扭曲牌没有双打统计/);
  assert.doesNotMatch(text(html), /暂无数据|影响/);
  const withMeta = renderTimewarp(twState(FIVE, { mode: "duo", timewarp_stats_meta: { ...TW_META, mode: "duo" } }));
  assert.match(text(withMeta), /数据来自 Firestone · 双打 · /);
  assert.match(text(renderTimewarp(twState(FIVE, { timewarp_stats_meta: null }))), /时空扭曲数据暂不可用/);
});

// ---- the next-next opponent ----

// Eight players by place 1-8 (id = 10 - place for some variety), local player 1 at place 3.
function nnLobby() {
  return [1, 2, 3, 4, 5, 6, 7, 8].map((id) => player({
    player_id: id, place: id === 1 ? 3 : id === 3 ? 1 : id, hero_name: "英雄" + id, is_local: id === 1,
  }));
}

function nnState(nn, over) {
  return state(nnLobby(), { next_next: nn, ...over });
}

const NN_CERTAIN = { turn: 8, certain: true, candidates: [5], ghost_possible: false, basis: "cycle",
                     heroes: [{ player_id: 5, hero_name: "五号" }] };
const NN_OPEN = { turn: 10, certain: false, candidates: [2, 6, 7], ghost_possible: false, basis: "recent",
                  heroes: [{ player_id: 2, hero_name: "二号" }, { player_id: 6, hero_name: "六号" },
                           { player_id: 7, hero_name: "七号" }] };

function nnTags(html) {
  return html.match(/class="nn-tag [^"]*"/g) || [];
}

test("renderNextNext: a gold 下下回合 tag beside the one certain opponent, right of the tier flag", () => {
  const html = renderNextNext(nnState(NN_CERTAIN), LAYOUT, W, H);
  assert.deepEqual(nnTags(html), ['class="nn-tag nn-certain"']);
  assert.equal(text(html), "下下回合");
  const order = [3, 2, 1, 4, 5, 6, 7, 8];                  // ids by place
  const r = slotRects(LAYOUT, W, H)[order.indexOf(5)];
  assert.match(html, new RegExp("left:" + (r.x + r.w + 28).toFixed(1) + "px;top:" + badgeTop(r).toFixed(1) + "px"));
  assert.doesNotMatch(html, /undefined|NaN|null/);
});

test("renderNextNext: grey 下下? tags on each of a few candidates, none for more than four", () => {
  const html = renderNextNext(nnState(NN_OPEN), LAYOUT, W, H);
  assert.equal(nnTags(html).length, 3);
  assert.ok(nnTags(html).every((t) => t === 'class="nn-tag nn-maybe"'));
  assert.equal(text(html), "下下?下下?下下?");
  const four = { ...NN_OPEN, candidates: [2, 4, 6, 7] };
  assert.equal(nnTags(renderNextNext(nnState(four), LAYOUT, W, H)).length, 4);
  const five = { ...NN_OPEN, candidates: [2, 4, 5, 6, 7] };
  assert.equal(renderNextNext(nnState(five), LAYOUT, W, H), "");
});

test("renderNextNext: never on the local player or the dead, nor without a game, in duos or with no data", () => {
  const players = nnLobby().map((p) => (p.player_id === 6 ? { ...p, dead: true } : p));
  const html = renderNextNext(state(players, { next_next: { ...NN_OPEN, candidates: [1, 2, 6] } }), LAYOUT, W, H);
  assert.equal(nnTags(html).length, 1);
  for (const s of [nnState(NN_OPEN, { in_game: false }), nnState(NN_OPEN, { log_idle_seconds: 180 }),
                   nnState(NN_OPEN, { mode: "duo" }), nnState(null), nnState(undefined), nnState("x"), nnState([5]),
                   nnState({ ...NN_OPEN, candidates: "2,6" }), nnState({ ...NN_OPEN, candidates: [] }),
                   nnState({ ...NN_OPEN, candidates: [0, 9, 2.5, "2", null, NaN] }),
                   state(nnLobby().slice(0, 5), { next_next: NN_OPEN })]) {
    assert.equal(renderNextNext(s, LAYOUT, W, H), "");
  }
});

test("statusText: the next-next opponent, after any other message", () => {
  assert.equal(statusText(nnState(NN_CERTAIN), true), "下下回合：五号");
  assert.equal(statusText(nnState(NN_OPEN), true), "下下回合可能：二号、六号、七号");
  assert.equal(statusText(nnState(NN_OPEN, { problems: ["甲"] }), true), "甲 · 下下回合可能：二号、六号、七号");
  assert.equal(statusText(nnState(NN_OPEN), false), "与读日志的服务断开，正在重连…");
  assert.equal(statusText(nnState(NN_OPEN, { log_idle_seconds: 600 }), true),
               "日志已 10 分钟没有更新，对局信息可能已过时");
  assert.equal(statusText(nnState(NN_OPEN, { in_game: false }), true), "");
  assert.equal(statusText(nnState(null), true), "");
});

test("statusText: names four at most, then 等 N 人; the ghost; names from the players when missing", () => {
  const six = { ...NN_OPEN, candidates: [2, 3, 4, 5, 6, 7], heroes: [] };
  assert.equal(nextNextText(nnState(six)), "下下回合可能：英雄2、英雄3、英雄4、英雄5等 6 人");
  assert.equal(nextNextText(nnState({ ...NN_OPEN, ghost_possible: true })),
               "下下回合可能：二号、六号、七号，也可能打残影");
  assert.equal(nextNextText(nnState({ ...NN_OPEN, candidates: [], ghost_possible: true })), "下下回合可能打残影");
  // certain with a ghost possible is contradictory: shown as not certain
  assert.equal(nextNextText(nnState({ ...NN_CERTAIN, ghost_possible: true })), "下下回合可能：五号，也可能打残影");
  assert.equal(nnTags(renderNextNext(nnState({ ...NN_CERTAIN, ghost_possible: true }), LAYOUT, W, H))[0],
               'class="nn-tag nn-maybe"');
  const unknown = { ...NN_CERTAIN, candidates: [8], heroes: [{ player_id: 8, hero_name: null }] };
  const players = nnLobby().map((p) => (p.player_id === 8 ? { ...p, hero_name: "", hero: "" } : p));
  assert.equal(nextNextText(state(players, { next_next: unknown })), "下下回合：未知英雄");
  assert.equal(nextNextText(nnState({ ...NN_OPEN, heroes: "x" })), "下下回合可能：英雄2、英雄6、英雄7");
});

test("statusText: no next-next opponent in duos, where the duos notice stays", () => {
  assert.equal(statusText(nnState(NN_OPEN, { mode: "duo" }), true), DUO_NOTICE + "；时空扭曲牌没有双打统计");
  assert.equal(nextNextText(nnState(NN_OPEN, { mode: "duo" })), "");
});


// ---- duos leaderboard: four teams of two, a gap between teams (task 18) ----

// Eight players in four teams (team ids as in a real game: arbitrary), team places 1-4.
function duoLobby(over) {
  const rows = [
    [1, 4, 2], [8, 4, 2], [2, 1, 3], [3, 1, 3], [4, 2, 1], [5, 2, 1], [6, 3, 4], [7, 3, 4],
  ];
  return rows.map(([id, team, place]) => player({ player_id: id, team_id: team, place, ...((over || {})[id] || {}) }));
}

test("slotRects in duos: four teams of two boxes, team gap from the duo keys, x and size from duo_slot_*", () => {
  const rects = slotRects(LAYOUT, W, H, true);
  assert.equal(rects.length, 8);
  rects.forEach((r, k) => {
    const team = Math.floor(k / 2), member = k % 2;
    assert.equal(r.team, team);
    assert.equal(r.member, member);
    const cy = (LAYOUT.duo_first_slot_y + team * LAYOUT.duo_team_step_y + member * LAYOUT.duo_pair_step_y) * H;
    assert.ok(Math.abs(r.y + r.h / 2 - cy) < 1e-9);
    assert.ok(Math.abs(r.x + r.w / 2 - LAYOUT.duo_slot_x * W) < 1e-9);
    assert.ok(Math.abs(r.w - LAYOUT.duo_slot_w * W) < 1e-9 && Math.abs(r.h - LAYOUT.duo_slot_h * H) < 1e-9);
  });
  // the gap between teams is larger than the step within a team
  assert.ok(rects[2].y - rects[1].y > rects[1].y - rects[0].y);
  // solo boxes are unchanged by the duo keys
  assert.deepEqual(slotRects(LAYOUT, W, H, false), slotRects(LAYOUT, W, H));
});

test("slotAt in duos: each duo box centre maps to its index, the gap between teams to -1", () => {
  slotRects(LAYOUT, W, H, true).forEach((r, k) => {
    assert.equal(slotAt(LAYOUT, W, H, r.x + r.w / 2, r.y + r.h / 2, true), k);
  });
  const r = slotRects(LAYOUT, W, H, true);
  const gapY = (r[1].y + r[1].h + r[2].y) / 2;
  assert.equal(slotAt(LAYOUT, W, H, r[1].x + r[1].w / 2, gapY, true), -1);
});

test("playerForSlot in duos: teams by place top to bottom, the lower player id on top within a team", () => {
  const s = state(duoLobby(), { mode: "duo" });
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((k) => playerForSlot(s, k, LAYOUT).player_id), [4, 5, 1, 8, 2, 3, 6, 7]);
  assert.equal(playerForSlot(s, 8, LAYOUT), null);
});

test("playerForSlot in duos: duo_swap_in_team puts the higher player id on top", () => {
  const s = state(duoLobby(), { mode: "duo" });
  const swapped = { ...LAYOUT, duo_swap_in_team: 1 };
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((k) => playerForSlot(s, k, swapped).player_id), [5, 4, 8, 1, 3, 2, 7, 6]);
});

test("playerForSlot in duos: within a team the player who fights first next combat is on top", () => {
  const s = state(duoLobby({ 8: { fights_first: true }, 1: { fights_first: false }, 3: { fights_first: true },
                             4: { fights_first: true }, 5: { fights_first: false } }), { mode: "duo" });
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((k) => playerForSlot(s, k, LAYOUT).player_id), [4, 5, 8, 1, 3, 2, 6, 7]);
  // the switch turns the order over
  const swapped = { ...LAYOUT, duo_swap_in_team: 1 };
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((k) => playerForSlot(s, k, swapped).player_id), [5, 4, 1, 8, 2, 3, 7, 6]);
});

test("playerForSlot in duos: both or neither marked as fighting first falls back to the lower player id on top", () => {
  const s = state(duoLobby({ 1: { fights_first: true }, 8: { fights_first: true } }), { mode: "duo" });
  assert.deepEqual([2, 3].map((k) => playerForSlot(s, k, LAYOUT).player_id), [1, 8]);
});

test("playerForSlot in duos: a team knocked out is placed by its place; place 0 or above 4 goes last", () => {
  const s = state(duoLobby({ 4: { place: 0 }, 5: { place: 0 }, 6: { place: 5, dead: true }, 7: { place: 5, dead: true } }),
                  { mode: "duo" });
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((k) => playerForSlot(s, k, LAYOUT).player_id), [1, 8, 2, 3, 4, 5, 6, 7]);
});

test("playerForSlot in duos: no card unless the eight players form four teams of two", () => {
  const noTeam = state(duoLobby({ 3: { team_id: null } }), { mode: "duo" });
  assert.equal(playerForSlot(noTeam, 0, LAYOUT), null);
  const three = state(duoLobby({ 3: { team_id: 4 } }), { mode: "duo" });
  assert.equal(playerForSlot(three, 0, LAYOUT), null);
  const unplaced = state(duoLobby(Object.fromEntries([1, 2, 3, 4, 5, 6, 7, 8].map((id) => [id, { place: 0 }]))),
                         { mode: "duo" });
  assert.equal(playerForSlot(unplaced, 0, LAYOUT), null);
});

test("renderCalibration in duos: eight boxes labelled 1上 1下 … 4下 on the duo rows, with a duos banner", () => {
  const html = renderCalibration(LAYOUT, W, H, true);
  const boxes = html.split('<div class="slot"').slice(1);
  assert.equal(boxes.length, 8);
  const rects = slotRects(LAYOUT, W, H, true);
  boxes.forEach((b, k) => {
    assert.ok(b.includes("<span>" + (Math.floor(k / 2) + 1) + (k % 2 ? "下" : "上") + "</span>"), b);
    const m = b.match(/left:([\d.]+)px;top:([\d.]+)px/).slice(1).map(Number);
    assert.ok(Math.abs(m[0] - rects[k].x) < 0.06 && Math.abs(m[1] - rects[k].y) < 0.06);
  });
  assert.match(text(html), /双打/);
  assert.equal(html.split('<div class="slot pick-slot"').length - 1, 4);
  // the solo boxes beside them, faint and dashed
  const alt = html.split('<div class="slot alt-slot"').slice(1);
  assert.equal(alt.length, 8);
  slotRects(LAYOUT, W, H).forEach((r, k) => {
    assert.ok(alt[k].includes("<span>" + (k + 1) + "</span>"));
    assert.ok(alt[k].includes("left:" + r.x.toFixed(1) + "px;top:" + r.y.toFixed(1) + "px"));
  });
});

test("renderCalibration in solo: the eight solo boxes solid as before, the duo boxes faint and dashed, said in the banner", () => {
  const solo = renderCalibration(LAYOUT, W, H, false);
  assert.equal(solo, renderCalibration(LAYOUT, W, H));
  const boxes = solo.split('<div class="slot"').slice(1);
  assert.equal(boxes.length, 8);
  boxes.forEach((b, k) => assert.ok(b.includes("<span>" + (k + 1) + "</span>")));
  const alt = solo.split('<div class="slot alt-slot"').slice(1);
  assert.equal(alt.length, 8);
  const duoRects = slotRects(LAYOUT, W, H, true);
  alt.forEach((b, k) => {
    assert.ok(b.includes("<span>" + (Math.floor(k / 2) + 1) + (k % 2 ? "下" : "上") + "</span>"));
    assert.ok(b.includes("left:" + duoRects[k].x.toFixed(1) + "px;top:" + duoRects[k].y.toFixed(1) + "px"));
  });
  assert.match(text(solo), /淡虚线是双打框/);
  assert.match(text(solo), /Control\+Option\+L 关闭/);
});

test("calibrationDuo: the duo boxes are the solid ones only in a duos game on screen", () => {
  assert.equal(calibrationDuo(state(duoLobby(), { mode: "duo" })), true);
  assert.equal(calibrationDuo(state([])), false);
  assert.equal(calibrationDuo({}), false);                                       // no game: solo
  assert.equal(calibrationDuo(state([], { mode: "duo", in_game: false })), false);
});


// ---- duos: info cards and tier flags back on, the teammate's card, the record by team (task 18) ----

function duoState(over, stateOver) {
  const players = duoLobby(over);
  return state(players, { mode: "duo", ...stateOver });
}

test("renderCard in duos: an opponent's own card, laid out as in solo, with the record against his team", () => {
  const s = duoState({ 2: { record: { won: 2, lost: 1, tied: 0 } } });
  const opp = s.players.find((p) => p.player_id === 2);
  opp.last_board = { ...opp.last_board, tier: 2, triples: 1 };
  const html = renderCard(opp, s);
  const solo = renderCard(opp, state(s.players));
  assert.notEqual(html, "");
  assert.match(html, /<svg/);                          // tier curve
  assert.match(text(html), /三连 ×1/);
  assert.match(text(html), /上次阵容 · 2 回合前 · 当时 2 本可能已变/);
  assert.match(text(html), /对这一队：胜 2 负 1/);
  assert.doesNotMatch(text(html), /平/);
  assert.doesNotMatch(text(html), /（队友）/);
  // the same card as in solo apart from the record chips
  assert.equal(html.replace(/<div class="chips">.*?<\/div>/, ""), solo.replace(/<div class="chips">.*?<\/div>/, ""));
  // solo keeps its own wording
  assert.doesNotMatch(text(solo), /对这一队/);
  assert.match(text(solo), /胜 2负 1/);
});

test("renderCard in duos: ties are added, a team never fought says 未交手", () => {
  const s = duoState({ 2: { record: { won: 1, lost: 0, tied: 2 } }, 6: { record: { won: 0, lost: 0, tied: 0 } } });
  assert.match(text(renderCard(s.players.find((p) => p.player_id === 2), s)), /对这一队：胜 1 负 0 平 2/);
  const never = text(renderCard(s.players.find((p) => p.player_id === 6), s));
  assert.match(never, /未交手/);
  assert.doesNotMatch(never, /对这一队/);
});

test("renderCard in duos: the teammate's card has the curve, triples and last board, (队友), no record", () => {
  const s = duoState({ 5: { is_teammate: true, record: { won: 3, lost: 3, tied: 0 } } });
  const mate = s.players.find((p) => p.player_id === 5);
  const html = renderCard(mate, s);
  assert.match(text(html), /英雄（队友）/);
  assert.match(html, /<svg/);
  assert.match(text(html), /三连 ×1/);
  assert.match(text(html), /上次阵容/);
  assert.doesNotMatch(text(html), /胜 |负 |未交手|对这一队|还没交过手/);
  // no hand known for the teammate: nothing about his hand
  const noHand = renderCard({ ...mate, last_board: { ...mate.last_board, hand_count: null } }, s);
  assert.doesNotMatch(text(noHand), /手牌/);
  // a teammate who has not fought yet
  const fresh = text(renderCard({ ...mate, last_board: null }, s));
  assert.doesNotMatch(fresh, /还没交过手/);
  assert.match(fresh, /还没上场战斗过/);
});

test("renderCard in duos: the local player's card as in solo", () => {
  const s = duoState({ 4: { is_local: true } });
  const me = s.players.find((p) => p.player_id === 4);
  const html = text(renderCard(me, s));
  assert.match(html, /（你）/);
  assert.doesNotMatch(html, /上次阵容|对这一队|未交手/);
});

test("renderBadges in duos: a flag on every living player but the local one, teammate included, on the duo boxes", () => {
  const s = duoState({ 4: { is_local: true, tier: 6 }, 5: { is_teammate: true, tier: 5 }, 6: { dead: true, tier: 2 },
                       7: { dead: true, tier: 2 } });
  const html = renderBadges(s, LAYOUT, W, H);
  assert.equal((html.match(/class="badge"/g) || []).length, 5);
  assert.match(html, />5</);
  assert.doesNotMatch(html, />6</);
  const rects = slotRects(LAYOUT, W, H, true);
  // player 5 is the lower portrait of the top team
  assert.match(html, new RegExp("left:" + (rects[1].x + rects[1].w).toFixed(1) + "px;top:" + badgeTop(rects[1]).toFixed(1) + 'px">5<'));
  assert.equal(renderBadges(duoState({ 3: { team_id: null } }), LAYOUT, W, H), "");
});

test("duos: no next-next tags, and the status line names only what is still unsupported", () => {
  assert.equal(renderNextNext(duoState({}, { next_next: { candidates: [2], certain: true } }), LAYOUT, W, H), "");
  assert.equal(statusText(duoState(), true), "双打模式：整轮胜率是估算；时空扭曲牌没有双打统计");
  assert.doesNotMatch(statusText(duoState(), true), /信息卡/);
});

test("unplug button: only in combat, hit inside its box only", () => {
  const { unplugShown, unplugRect, unplugHit } = sandbox.module.exports;
  const live = { in_game: true, log_idle_seconds: 0 };
  assert.equal(unplugShown({ ...live, phase: "combat" }), true);
  assert.equal(unplugShown({ ...live, phase: "recruit" }), false);
  assert.equal(unplugShown({ in_game: false, phase: "combat" }), false);
  assert.equal(unplugShown(null), false);
  const layout = { unplug_x: 0.9, unplug_y: 0.3 };
  const r = unplugRect(layout, 2000, 1000);
  assert.deepEqual({ ...r }, { left: 1775, top: 275, w: 50, h: 50 });   // a circle 5% of the height across
  const combat = { ...live, phase: "combat" };
  assert.equal(unplugHit(combat, layout, 2000, 1000, 1800, 300), true);
  assert.equal(unplugHit(combat, layout, 2000, 1000, 1824, 300), true);
  assert.equal(unplugHit(combat, layout, 2000, 1000, 1822, 322), false);  // in the box's corner, outside the circle
  assert.equal(unplugHit(combat, layout, 2000, 1000, 1830, 300), false);
  assert.equal(unplugHit(combat, layout, 2000, 1000, -1, -1), false);
  assert.equal(unplugHit({ ...live, phase: "recruit" }, layout, 2000, 1000, 1800, 300), false);
});

// ---- leaderboard ratings ----

const RT = sandbox.module.exports;
const hit = (over) => ({ state: "unique", basis: "current", season: 20, ratings: [9234], count: 1, short: false, ...over });
const rated = (rating, over) => player({ player_id: 2, place: 2, name: "x", rating, ...over });

test("ratingK: one decimal from 1000 up", () => {
  assert.equal(RT.ratingK(9234), "9.2k");
  assert.equal(RT.ratingK(16756), "16.8k");
  assert.equal(RT.ratingK(8000), "8.0k");
  assert.equal(RT.ratingK(950), "950");
  assert.equal(RT.ratingK("junk"), "0");
});

test("ratingBadge: this season, last season, same name, unranked, nothing", () => {
  assert.deepEqual([...RT.ratingBadge(rated(hit()))], ["9.2k", "rt-now"]);
  assert.deepEqual([...RT.ratingBadge(rated(hit({ basis: "last", ratings: [9026] })))], ["上季 9.0k", "rt-last"]);
  assert.deepEqual([...RT.ratingBadge(rated(hit({ state: "same_name", ratings: [8100, 9400], count: 2 })))], ["8.1k–9.4k?", "rt-now"]);
  assert.deepEqual([...RT.ratingBadge(rated(hit({ state: "same_name", basis: "last", ratings: [8010, 8030] })))], ["上季 8.0k?", "rt-last"]);
  assert.deepEqual([...RT.ratingBadge(rated(hit({ short: true })))], ["9.2k", "rt-now rt-weak"]);
  assert.deepEqual([...RT.ratingBadge(rated({ state: "unranked", season: 19, floor: 8000 }))], ["未上榜", "rt-none"]);
  for (const bad of [null, undefined, "9000", [], { state: "unknown" }, { state: "unique" }, { state: "weird", ratings: [1] },
                     hit({ ratings: [] }), hit({ ratings: ["<b>"] }), hit({ basis: "other" })]) {
    assert.equal(RT.ratingBadge(rated(bad)), null);
  }
});

test("renderRatings: a tag under the tier flag of each rated opponent, and the lobby line under the leaderboard", () => {
  const players = lobby([{ player_id: 1, is_local: true, place: 1, rating: hit() },
                         rated(hit({ basis: "last", ratings: [9026] })),
                         rated({ state: "unranked" }, { player_id: 3, place: 3, dead: true }),
                         rated(hit(), { player_id: 4, place: 4, is_teammate: true })]);
  const s = state(players, { lobby_ratings: { seen: 2, ranked: 1, median: 9026, basis: "last" } });
  const html = RT.renderRatings(s, LAYOUT, W, H);
  const tags = [...html.matchAll(/<div class="rt-tag ([^"]+)" style="left:([\d.]+)px;top:([\d.]+)px">([^<]*)</g)];
  assert.deepEqual(tags.map((m) => m[4]), ["上季 9.0k", "未上榜"]);       // not the local player, not the teammate
  const rects = slotRects(LAYOUT, W, H);
  assert.equal(Number(tags[0][2]), Number((rects[1].x + rects[1].w).toFixed(1)));
  assert.equal(Number(tags[0][3]), Number((badgeTop(rects[1]) + 24).toFixed(1)));
  const line = /<div class="lobby" style="left:([\d.]+)px;top:([\d.]+)px">([^<]*)</.exec(html);
  assert.equal(line[3], "已见 2 人 · 1 人上季上榜 · 中位 9.0k");
  assert.ok(Number(line[2]) > rects[7].y + rects[7].h);
  assert.equal(RT.renderRatings({ ...s, in_game: false }, LAYOUT, W, H), "");
  assert.equal(RT.renderRatings(state(lobby([])), LAYOUT, W, H), "");
});

test("lobbyText: wording by basis, and nothing before anyone is met", () => {
  const s = (l) => state(lobby([]), { lobby_ratings: l });
  assert.equal(RT.lobbyText(s({ seen: 5, ranked: 3, median: 8400, basis: "current" })), "已见 5 人 · 3 人上榜 · 中位 8.4k");
  assert.equal(RT.lobbyText(s({ seen: 5, ranked: 3, median: null, basis: "mixed" })), "已见 5 人 · 3 人上榜（含上季）");
  assert.equal(RT.lobbyText(s({ seen: 4, ranked: 0, median: null, basis: null })), "已见 4 人 · 都未上榜");
  assert.equal(RT.lobbyText(s({ seen: 0, ranked: 0 })), "");
  assert.equal(RT.lobbyText(s(null)), "");
  assert.equal(RT.lobbyText(s("junk")), "");
});

test("card: the rating section says which season, that names are not unique, and never the name", () => {
  const meta = { source: "Blizzard", region: "US", stale: false, loading: false,
                 boards: [{ mode: "solo", basis: "last", season: 19, players: 5296, fetched_at: 1796700000, floor: 8000 }] };
  const card = (rating, over, stateOver) => text(renderCard(rated(rating, { name: "SecretName", ...over }),
    state(lobby([]), { ratings_meta: meta, ...stateOver })));
  const last = card(hit({ basis: "last", season: 19, ratings: [9026] }));
  assert.match(last, /排行榜分数/);
  assert.match(last, /上赛季终榜 9026 分（第 19 赛季，不是现在的分数）/);
  assert.match(last, /按昵称匹配官方排行榜（美服） · \d\d-\d\d 抓取 · 昵称不唯一，仅供参考/);
  assert.doesNotMatch(last, /SecretName/);
  assert.match(card(hit()), /当前赛季 9234 分/);
  assert.match(card(hit({ state: "same_name", ratings: [9400, 8100], count: 3 })), /当前赛季上有 3 个同名玩家：9400、8100 等 分/);
  assert.match(card(hit({ short: true })), /昵称很短，撞名的可能更大/);
  assert.match(card({ state: "unranked", season: 19, floor: 8000 }), /未上榜：当前赛季榜和上赛季终榜上都没有这个昵称（上赛季上榜线 8000 分）/);
  assert.match(card({ state: "unranked", solo_last: [9026] }), /上赛季单排上榜：9026 分/);
  assert.match(card({ state: "unknown" }, {}, { ratings_meta: { ...meta, loading: true } }), /排行榜下载中/);
  assert.match(card({ state: "unknown" }), /排行榜数据暂不可用/);
  assert.match(card(null, { name: null }), /交手之后才能查到分数/);
  assert.match(card(hit(), {}, { ratings_meta: { ...meta, stale: true } }), /离线缓存/);
  assert.doesNotMatch(card(hit(), {}, { ratings_meta: null }), /排行榜分数/);       // ratings turned off
  assert.doesNotMatch(card(hit(), { is_local: true }), /排行榜分数/);
  assert.doesNotMatch(card(hit(), { is_teammate: true }), /排行榜分数/);
  assert.doesNotMatch(renderCard(rated(hit({ ratings: ["<img>"] })), state(lobby([]), { ratings_meta: meta })), /<img>/);
});

test("badgeTop: the marks beside a portrait sit a little below the top edge of its slot", () => {
  const r = slotRects(LAYOUT, W, H)[2];
  assert.ok(badgeTop(r) > r.y && badgeTop(r) < r.y + r.h / 4);
  assert.ok(Math.abs(badgeTop(r) - (r.y + 0.22 * r.h)) < 1e-9);
});

// ---- 阵容表 ----

const o = sandbox.module.exports;

function compState(extra) {
  const comp = (id, name, power, lobby, more) => Object.assign({
    id, name, power, difficulty: "易", tribes: ["亡灵"], lobby, missing: [], held: 0, core_held: 0, core: 2,
    sign: "", cards: [] }, more || {});
  return Object.assign({
    in_game: true, log_idle_seconds: 0,
    comps: [comp("a", "亡灵溢出", "S", "in", { held: 2 }), comp("b", "龙<回合>", "A", "unseen", { missing: ["龙"] }),
            comp("c", "恶魔自残", "S", "out", { missing: ["恶魔"] })],
    comps_meta: { source: "Firestone", patch: "37.2.0", stale: false },
    lobby_tribes: { seen: ["亡灵", "野兽"], complete: false } }, extra || {});
}

test("阵容表：不在对局里或没有数据时不显示", () => {
  assert.equal(o.compsShown(compState()), true);
  assert.equal(o.compsShown(compState({ in_game: false })), false);
  assert.equal(o.compsShown(compState({ comps: [] })), false);
  assert.equal(o.renderComps(compState({ comps: [] }), true, null), "");
});

test("阵容表：收起时只有一个标签，贴着屏幕右边", () => {
  const s = compState(), L = o.mergeLayout({});
  const box = o.compsBox(s, L, 1000, 800, false);
  assert.ok(box.left + box.w <= 1000 && box.left + box.w >= 980);
  assert.equal(o.compsHit(s, L, 1000, 800, false, box.left + 5, box.top + 5), "head");
  assert.equal(o.compsHit(s, L, 1000, 800, false, box.left - 5, box.top + 5), null);
  const html = o.renderComps(s, false, null);
  assert.ok(html.includes("阵容") && !html.includes("亡灵溢出"));
});

test("阵容表：展开后每套一行，指到哪一行就是哪一套", () => {
  const s = compState(), L = o.mergeLayout({});
  const box = o.compsBox(s, L, 1000, 800, true);
  const closed = o.compsBox(s, L, 1000, 800, false);
  assert.ok(box.h > closed.h && box.top === closed.top);
  const x = box.left + 20;
  assert.equal(o.compsHit(s, L, 1000, 800, true, x, box.top + 3), "head");
  const first = o.compsHit(s, L, 1000, 800, true, x, box.top + closed.h + 2);
  assert.equal(first, 0);
  const rowH = (box.h - closed.h) / 4;   // 三行加页脚，页脚比行矮，按下面的断言核对最后一行
  assert.equal(o.compsHit(s, L, 1000, 800, true, x, box.top + closed.h + 2 * 24 + 2), 2);
  assert.equal(o.compsHit(s, L, 1000, 800, true, x, box.top + box.h - 2), null);   // 页脚不是一行
  assert.ok(rowH > 0);
});

test("阵容表：行里写明分级、已有几张、本局能不能打，名字要转义", () => {
  const html = o.renderComps(compState(), true, 1);
  assert.ok(html.includes("亡灵溢出") && html.includes("有 2"));
  assert.ok(html.includes("龙&lt;回合&gt;") && !html.includes("龙<回合>"));
  assert.ok(html.includes("还没见到") && html.includes("本局没有"));
  assert.ok(html.includes("cp-row hot dim"));
  assert.ok(html.includes("已见到：亡灵 野兽") && html.includes("37.2.0"));
  const done = o.renderComps(compState({ lobby_tribes: { seen: ["亡灵"], complete: true } }), true, null);
  assert.ok(done.includes("本局种族：亡灵"));
});

test("阵容表：屏幕太矮时整张表仍在屏幕内", () => {
  const s = compState(), L = o.mergeLayout({ comps_y: 0.95 });
  const box = o.compsBox(s, L, 1000, 300, true);
  assert.ok(box.top >= 0 && box.top + box.h <= 300);
});

test("阵容详情：按角色分组，已有的牌打勾，写成型信号", () => {
  const comp = { name: "亡灵溢出", power: "S", difficulty: "易", tribes: ["亡灵", "野兽"], lobby: "partial",
    missing: ["野兽"], sign: "古墓捣蛋鬼 + 提图斯", cards: [
      { card_id: "A", role: "CORE", name: "古墓捣蛋鬼", tier: 4, held: true, spell: false },
      { card_id: "B", role: "CORE", name: "二本<牌>", tier: 2, held: false, spell: false },
      { card_id: "C", role: "CYCLE", name: "法术甲", tier: 3, held: false, spell: true },
      { card_id: "D", role: "TIMEWARP", name: "时空扭曲甲", tier: 5, held: false, spell: false }] };
  const html = o.renderCompCard(comp, { source: "Firestone", patch: "37.2.0" });
  assert.ok(html.includes("S 档") && html.includes("难度易") && html.includes("亡灵、野兽"));
  assert.ok(html.indexOf("二本&lt;牌&gt;") < html.indexOf("古墓捣蛋鬼 ✓"));     // 同组里按本数从低到高
  assert.ok(html.includes('cc-chip held') && html.includes('cc-chip spell'));
  assert.ok(html.indexOf("核心") < html.indexOf("循环") && html.indexOf("循环") < html.indexOf("时空扭曲甲"));
  assert.ok(!html.includes("补强"));                                           // 没有这一组的牌就不写标题
  assert.ok(html.includes("成型信号") && html.includes("古墓捣蛋鬼 + 提图斯"));
  assert.ok(html.includes("本局没有野兽，核心牌凑不齐"));
  assert.equal(o.renderCompCard(null, null), "");
});

test("阵容详情：放在表的左边，不出屏幕", () => {
  const box = { left: 700, top: 100, w: 244, h: 400 };
  const at = o.compCardBox(box, 3, 500, 600);
  assert.ok(at.left + at.width <= box.left);
  assert.ok(at.top >= 0 && at.top + 500 <= 600);
});
