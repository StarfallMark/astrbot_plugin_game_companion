(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.20.0 — Duel Tabletop Bundle 2 (v20_duel2)
     1. 花见小路 (hanamikoji)      — Kyoto Starlight Lantern & Sakura Aesthetics
     2. 快艇骰子 (yahtzee)         — Tactile Velvet Dice Tray & Dual Scorecard
     3. 星穹双城对决 (starlight_duel) — Three-Age Pyramid Civilization Tabletop
     Strict CSP: pure DOM/SVG node creation, zero dynamic code, zero inline CSS
     ======================================================================== */

  const V20_DUEL2_GAMES = ["hanamikoji", "yahtzee", "starlight_duel"];
  const SVG_NS = "http://www.w3.org/2000/svg";

  const GAME_META = {
    hanamikoji: {
      title: "花见小路",
      kicker: "CONSTELLATION LXXIII · VIA FLORUM",
      subtitle: "七位星灵花魁 · 密藏弃二赠一分堆心理暗战",
      desc: "七位魅力各异的星灵花魁静候京都星灯小路。每轮手握四枚一次性行动令，以密藏、弃二、赠一留二与二选二分堆步步试探，赢得 ≥4 位花魁青睐或 ≥11 点魅力值即胜！",
      rules: [
        "7 位星灵花魁对应魅力值与牌数均为 2、2、2、3、3、4、5（合计 21 张）。每轮暗置移除 1 张，双方各发 6 张，每次行动前自动抽 1 张。",
        "每轮 4 枚一次性行动令：【密藏】暗留 1 张至轮末翻开；【弃二】暗弃 2 张不计分；【赠一留二】亮 3 张由对手先挑 1 张；【二选二分堆】亮 4 张分 2+2 两组由对手先选一组。",
        "8 枚行动令全部用尽后翻开密藏结算：每位花魁处礼物严格多于对手则翻动好感标记归己；平局时保留上一轮的好感归属（首轮保持中立）。",
        "获胜条件：单方获得 ≥11 点魅力值（优先判定）或 ≥4 位花魁立即获胜；否则保留好感进入下一轮（最多 3 轮，终局比魅力再比花魁数）。",
      ],
    },
    yahtzee: {
      title: "快艇骰子",
      kicker: "CONSTELLATION LXXIV · ALEA QUINTUPLEX",
      subtitle: "五骰三掷 13 轮 · 上区红利与五同快艇暴击",
      desc: "经典 13 回合双人五骰策略对决。每回合最多掷骰 3 次，自由锁定心仪骰面冲刺葫芦、大小顺与五同快艇，兼顾上半区 ≥63 分的 +35 额外奖励与快艇 +100 百搭红利！",
      rules: [
        "双方各有 13 个标准记分栏，交替进行 13 回合，每回合必须恰好填入 1 个空栏位。",
        "每回合第 1 次全掷 5 颗骰子；第 1、2 掷后可点击任意骰子切换「锁定 LOCK」并重掷其余骰子（最多共 3 掷），也可随时直接点击发光栏位记分。",
        "上半区（一点～六点）合计 ≥ 63 分立即获得 +35 奖励分；下半区包含三条、四条、葫芦(25)、小顺(30)、大顺(40)、快艇(50) 与机会/全选。",
        "官方额外快艇与百搭规则：快艇栏已记 50 分后再次掷出五同立即 +100 分；若对应点数上区栏为空须先填该栏，否则可作百搭记入任意空下区栏获满分！",
      ],
    },
    starlight_duel: {
      title: "星穹双城对决",
      kicker: "CONSTELLATION LXXV · DUO IMPERIA",
      subtitle: "三纪元金字塔选牌 · 军事科技双绝杀与奇观建造",
      desc: "灵感源自《七大奇迹：对决》的三纪元星穹文明对决。逐层揭开明暗交错的金字塔牌阵，发展资源贸易、筑起星光奇观，以军事拔河、科技符号或文明总分称霸双城！",
      rules: [
        "三纪元各 20 张卡牌按正金字塔 / 倒金字塔 / 双城星堡叠放，仅未被下层遮挡的明牌可选；拿走压牌后，被完全揭开的暗牌自动翻面。",
        "点击任意可选牌可执行三选一：【建造】支付缺口贸易金币（无折扣每单位 2+对手产能，有对应黄色折扣仅 1 金币）；【弃置】换取 2+己方黄牌数金币；【建造奇观】垫牌筑起 3 座星光奇观之一。",
        "军事拔河轨（-9..+9）：红色护盾推动标记，突破 ±3 / ±6 分别掠夺对手 2 / 5 金币，抵达 ±9 立即达成【军事绝杀】！",
        "科技圣所（6 种符号）：集齐成对相同符号立即挑选 1 枚星穹发展标记；集齐 5 种不同科技符号立即达成【科技绝杀】！三纪元未绝杀则按 7 项总胜利点决胜。",
      ],
    },
  };

  const HANA_TOKENS = [
    { key: "secret", label: "密藏", cost: 1, hint: "选择 1 张手牌秘密藏起，本轮结算时翻开计入己方礼物。" },
    { key: "discard", label: "弃二", cost: 2, hint: "选择 2 张手牌暗置移出本轮（不计分、不对对手公开）。" },
    { key: "gift", label: "赠一留二", cost: 3, hint: "选择 3 张手牌明置给对手，对手先挑 1 张，你获得余下 2 张。" },
    { key: "competition", label: "二选二分堆", cost: 4, hint: "选择 4 张手牌分成 A组(2张) 与 B组(2张)，对手先挑一组，你获得另一组。" },
  ];

  const YAH_DEFAULT_CATEGORIES = [
    { key: "ones", name: "一点", section: "upper", face: 1, desc: "所有 1 点之和" },
    { key: "twos", name: "二点", section: "upper", face: 2, desc: "所有 2 点之和" },
    { key: "threes", name: "三点", section: "upper", face: 3, desc: "所有 3 点之和" },
    { key: "fours", name: "四点", section: "upper", face: 4, desc: "所有 4 点之和" },
    { key: "fives", name: "五点", section: "upper", face: 5, desc: "所有 5 点之和" },
    { key: "sixes", name: "六点", section: "upper", face: 6, desc: "所有 6 点之和" },
    { key: "three_of_a_kind", name: "三条", section: "lower", desc: "至少 3 颗相同：五骰之和" },
    { key: "four_of_a_kind", name: "四条", section: "lower", desc: "至少 4 颗相同：五骰之和" },
    { key: "full_house", name: "葫芦", section: "lower", desc: "3 同 + 2 同：25 分" },
    { key: "small_straight", name: "小顺", section: "lower", desc: "4 颗连续点数：30 分" },
    { key: "large_straight", name: "大顺", section: "lower", desc: "5 颗连续点数：40 分" },
    { key: "yahtzee", name: "快艇", section: "lower", desc: "5 颗完全相同：50 分" },
    { key: "chance", name: "机会（全选）", section: "lower", desc: "任意组合：五骰之和" },
  ];

  const SD_RES_ORDER = ["star_iron", "crystal", "aether", "moonsand"];
  const SD_RES_FALLBACK = {
    star_iron: { name: "星铁", icon: "⚒️" },
    crystal: { name: "晶核", icon: "💎" },
    aether: { name: "以太", icon: "🌀" },
    moonsand: { name: "月砂", icon: "🌙" },
  };
  const SD_SCI_BASE = ["astrolabe", "quill", "prism", "chronometer", "compass", "codex"];
  const SD_SCI_FALLBACK = {
    astrolabe: { name: "星盘", icon: "🧭" },
    quill: { name: "羽笔", icon: "🪶" },
    prism: { name: "棱镜", icon: "🔮" },
    chronometer: { name: "星钟", icon: "⏱️" },
    compass: { name: "圆规", icon: "📐" },
    codex: { name: "星典", icon: "📜" },
    law: { name: "星律", icon: "⚖️" },
  };
  const SD_COLOR_ORDER = ["brown", "grey", "blue", "red", "green", "yellow"];
  const SD_COLOR_SHORT = {
    brown: "棕",
    grey: "灰",
    blue: "蓝",
    red: "红",
    green: "绿",
    yellow: "黄",
  };
  const SD_GUILD_LABEL = {
    brown_grey: "棕/灰牌",
    blue: "蓝牌",
    red: "红牌",
    yellow: "黄牌",
    wonder: "已建奇观",
  };
  const SD_ROMAN = { 1: "I", 2: "II", 3: "III" };
  const SD_WIN_TYPE_LABEL = {
    military_supremacy: "军事绝杀",
    science_supremacy: "科技绝杀",
    civilian_vp: "文明胜利点决胜",
    resign: "对手认输",
  };

  /* ---------- Pure CSP-Safe DOM & SVG Helpers ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs).forEach((k) => {
      if (attrs[k] !== undefined && attrs[k] !== null) {
        node.setAttribute(k, String(attrs[k]));
      }
    });
    return node;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  /* ---------- Bespoke Vector Artwork Builders (Zero External URLs) ---------- */

  function buildMuseArtSvg(museId) {
    const palette = [
      { main: "#c084fc", soft: "#f3e8ff", dark: "#4c1d95" },
      { main: "#fb7185", soft: "#ffe4e6", dark: "#881337" },
      { main: "#38bdf8", soft: "#e0f2fe", dark: "#0c4a6e" },
      { main: "#34d399", soft: "#d1fae5", dark: "#064e3b" },
      { main: "#f59e0b", soft: "#fef3c7", dark: "#78350f" },
      { main: "#a78bfa", soft: "#ede9fe", dark: "#3b0764" },
      { main: "#f43f5e", soft: "#ffe4e6", dark: "#881337" },
    ];
    const p = palette[museId % palette.length] || palette[0];
    const svg = svgEl("svg", {
      class: "v20d2-hana-art",
      viewBox: "0 0 64 64",
      "aria-hidden": "true",
    });

    // Celestial Kyoto Lantern Aura Ring
    svg.append(
      svgEl("circle", { cx: 32, cy: 32, r: 28, fill: p.dark, "fill-opacity": "0.52", stroke: p.main, "stroke-width": "1.6" }),
      svgEl("circle", { cx: 32, cy: 32, r: 23, fill: "none", stroke: p.soft, "stroke-opacity": "0.35", "stroke-width": "0.9", "stroke-dasharray": "3 3" }),
      // Subtle 4-point star sparkle top-left
      svgEl("path", { d: "M15 13 L16.5 16.5 L20 18 L16.5 19.5 L15 23 L13.5 19.5 L10 18 L13.5 16.5 Z", fill: "#f7dfa6", "fill-opacity": "0.85" }),
    );

    if (museId === 0) {
      // Starlight Teacup (星露茗茶)
      svg.append(
        svgEl("path", { d: "M19 31 H45 C45 43 40 49 32 49 C24 49 19 43 19 31 Z", fill: p.main, stroke: p.soft, "stroke-width": "1.5" }),
        svgEl("ellipse", { cx: 32, cy: 31, rx: 13, ry: 3.2, fill: p.soft, "fill-opacity": "0.9" }),
        svgEl("path", { d: "M25 24 Q27 19 25 15 M32 23 Q35 17 32 13 M39 24 Q41 19 39 15", fill: "none", stroke: "#f7dfa6", "stroke-width": "1.6", "stroke-linecap": "round" }),
        svgEl("path", { d: "M24 51 H40", stroke: p.soft, "stroke-width": "2", "stroke-linecap": "round" }),
      );
    } else if (museId === 1) {
      // Silver Moon Folding Fan (银月团扇)
      svg.append(
        svgEl("path", { d: "M32 47 L13 28 A23 23 0 0 1 51 28 Z", fill: p.main, stroke: p.soft, "stroke-width": "1.5" }),
        svgEl("path", { d: "M32 47 L20 23 M32 47 L28 19 M32 47 L36 19 M32 47 L44 23", stroke: p.soft, "stroke-width": "1", "stroke-opacity": "0.7" }),
        svgEl("circle", { cx: 32, cy: 30, r: 5.5, fill: "#f7dfa6" }),
        svgEl("circle", { cx: 32, cy: 48, r: 2.5, fill: p.soft }),
      );
    } else if (museId === 2) {
      // Glazed Hairpin (琉璃铃簪)
      svg.append(
        svgEl("line", { x1: 16, y1: 48, x2: 45, y2: 19, stroke: "#f7dfa6", "stroke-width": "2.4", "stroke-linecap": "round" }),
        svgEl("circle", { cx: 39, cy: 25, r: 7, fill: p.main, stroke: p.soft, "stroke-width": "1.4" }),
        svgEl("circle", { cx: 39, cy: 25, r: 2.6, fill: "#f7dfa6" }),
        svgEl("line", { x1: 43, y1: 31, x2: 43, y2: 43, stroke: p.soft, "stroke-width": "1.3" }),
        svgEl("circle", { cx: 43, cy: 45, r: 3.2, fill: p.main, stroke: p.soft, "stroke-width": "1.1" }),
      );
    } else if (museId === 3) {
      // Jade Bamboo Flute (苍星玉笛)
      svg.append(
        svgEl("line", { x1: 14, y1: 44, x2: 50, y2: 20, stroke: p.main, "stroke-width": "5.5", "stroke-linecap": "round" }),
        svgEl("line", { x1: 14, y1: 44, x2: 50, y2: 20, stroke: p.soft, "stroke-width": "1.2", "stroke-linecap": "round", "stroke-dasharray": "1 6" }),
        svgEl("circle", { cx: 25, cy: 36.7, r: 1.5, fill: p.dark }),
        svgEl("circle", { cx: 31, cy: 32.7, r: 1.5, fill: p.dark }),
        svgEl("circle", { cx: 37, cy: 28.7, r: 1.5, fill: p.dark }),
        svgEl("path", { d: "M44 25 L47 37 M44 25 L42 36", stroke: "#f7dfa6", "stroke-width": "1.5", "stroke-linecap": "round" }),
      );
    } else if (museId === 4) {
      // Starlight Silk Ribbon (流光星绫)
      svg.append(
        svgEl("path", { d: "M15 44 C21 24 29 44 35 28 C40 16 47 22 50 38", fill: "none", stroke: p.main, "stroke-width": "6", "stroke-linecap": "round" }),
        svgEl("path", { d: "M15 44 C21 24 29 44 35 28 C40 16 47 22 50 38", fill: "none", stroke: p.soft, "stroke-width": "1.6", "stroke-linecap": "round", "stroke-dasharray": "4 4" }),
        svgEl("polygon", { points: "32,14 35,19 32,24 29,19", fill: "#f7dfa6" }),
      );
    } else if (museId === 5) {
      // Celestial Koto (天琴星筝)
      svg.append(
        svgEl("path", { d: "M14 40 L48 20 L52 27 L18 47 Z", fill: p.main, stroke: p.soft, "stroke-width": "1.4" }),
        svgEl("line", { x1: 17, y1: 41, x2: 48, y2: 23, stroke: "#f7dfa6", "stroke-width": "1.1" }),
        svgEl("line", { x1: 19, y1: 44, x2: 50, y2: 26, stroke: p.soft, "stroke-width": "1.1" }),
        svgEl("path", { d: "M28 32 L31 38 M36 27 L39 33", stroke: p.dark, "stroke-width": "1.6" }),
      );
    } else {
      // Crimson Kyoto Parasol (绯樱星伞)
      svg.append(
        svgEl("path", { d: "M12 34 C16 17 48 17 52 34 Z", fill: p.main, stroke: p.soft, "stroke-width": "1.5" }),
        svgEl("path", { d: "M32 19 L21 34 M32 19 L32 34 M32 19 L43 34", stroke: "#f7dfa6", "stroke-width": "1.1" }),
        svgEl("line", { x1: 32, y1: 17, x2: 32, y2: 50, stroke: "#f7dfa6", "stroke-width": "2.2", "stroke-linecap": "round" }),
        svgEl("path", { d: "M32 50 Q32 54 28 53", fill: "none", stroke: "#f7dfa6", "stroke-width": "2.2", "stroke-linecap": "round" }),
        svgEl("circle", { cx: 47, cy: 43, r: 2.3, fill: "#fbcfe8" }),
      );
    }
    return svg;
  }

  function buildDieSvg(face, held, dieIdx) {
    const svg = svgEl("svg", {
      class: "v20d2-yah-die-svg",
      viewBox: "0 0 84 84",
      "aria-hidden": "true",
    });

    const gradId = `v20d2-die-g-${dieIdx}-${held ? "h" : "n"}`;
    const defs = svgEl("defs");
    const lg = svgEl("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "100%", y2: "100%" });
    if (face === 0) {
      lg.append(
        svgEl("stop", { offset: "0%", "stop-color": "#1c2a4d" }),
        svgEl("stop", { offset: "100%", "stop-color": "#0d152b" }),
      );
    } else if (held) {
      lg.append(
        svgEl("stop", { offset: "0%", "stop-color": "#fff4d2" }),
        svgEl("stop", { offset: "55%", "stop-color": "#f2cf82" }),
        svgEl("stop", { offset: "100%", "stop-color": "#c9963b" }),
      );
    } else {
      lg.append(
        svgEl("stop", { offset: "0%", "stop-color": "#fffdf7" }),
        svgEl("stop", { offset: "65%", "stop-color": "#f1e8d6" }),
        svgEl("stop", { offset: "100%", "stop-color": "#d5c7ad" }),
      );
    }
    defs.appendChild(lg);
    svg.appendChild(defs);

    // 3D Outer Shell + Inner Chamfered Face
    svg.append(
      svgEl("rect", {
        x: 4,
        y: 4,
        width: 76,
        height: 76,
        rx: 14,
        fill: `url(#${gradId})`,
        stroke: held ? "#f7dfa6" : (face === 0 ? "#8a6d38" : "#9c8559"),
        "stroke-width": held ? "3" : "2",
      }),
      svgEl("rect", {
        x: 9,
        y: 9,
        width: 66,
        height: 66,
        rx: 10,
        fill: "none",
        stroke: face === 0 ? "rgba(247,223,166,0.28)" : "rgba(255,255,255,0.62)",
        "stroke-width": "1.3",
      }),
    );

    if (face === 0) {
      svg.append(
        svgEl("path", {
          d: "M42 20 L46.5 37.5 L64 42 L46.5 46.5 L42 64 L37.5 46.5 L20 42 L37.5 37.5 Z",
          fill: "#cfa962",
          "fill-opacity": "0.85",
        }),
        svgEl("circle", { cx: 42, cy: 42, r: 4, fill: "#fff8eb" }),
      );
      return svg;
    }

    const pipCoords = {
      1: [[42, 42]],
      2: [[26, 26], [58, 58]],
      3: [[25, 25], [42, 42], [59, 59]],
      4: [[26, 26], [58, 26], [26, 58], [58, 58]],
      5: [[25, 25], [59, 25], [42, 42], [25, 59], [59, 59]],
      6: [[26, 23], [58, 23], [26, 42], [58, 42], [26, 61], [58, 61]],
    };
    const pts = pipCoords[face] || [];
    const isCrimson = face === 1 || face === 4;
    const r = face === 1 ? 8.2 : 5.7;

    pts.forEach(([cx, cy]) => {
      svg.append(
        svgEl("circle", {
          cx,
          cy: cy + 1,
          r,
          fill: "rgba(255,255,255,0.45)",
        }),
        svgEl("circle", {
          cx,
          cy,
          r,
          fill: isCrimson ? "#b83524" : "#18223d",
        }),
        svgEl("circle", {
          cx: cx - r * 0.28,
          cy: cy - r * 0.28,
          r: r * 0.28,
          fill: "rgba(255,255,255,0.38)",
        }),
      );
    });
    return svg;
  }

  function buildUpperProgressSvg(subtotal, threshold = 63) {
    const pct = clamp(subtotal / threshold, 0, 1);
    const fillW = Math.round(pct * 126);
    const svg = svgEl("svg", {
      class: "v20d2-yah-bar-svg",
      viewBox: "0 0 126 8",
      preserveAspectRatio: "none",
      "aria-hidden": "true",
    });
    svg.append(
      svgEl("rect", { class: "v20d2-yah-bar-bg", x: 0, y: 0, width: 126, height: 8, rx: 4 }),
      svgEl("rect", {
        class: `v20d2-yah-bar-fill${subtotal >= threshold ? " is-done" : ""}`,
        x: 0,
        y: 0,
        width: fillW,
        height: 8,
        rx: 4,
      }),
    );
    return svg;
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let shell = null;
    let celebratedKey = "";
    let resignTimer = 0;
    let yahTumbleTimer = 0;

    const setupOpts = {
      hanamikoji: { first_actor: "human" },
      yahtzee: { first_actor: "human" },
      starlight_duel: { first_actor: "human" },
    };

    const rulesOpen = {
      hanamikoji: false,
      yahtzee: false,
      starlight_duel: false,
    };

    const resignArmed = {
      hanamikoji: false,
      yahtzee: false,
      starlight_duel: false,
    };

    const renderKeys = {
      hanamikoji: "",
      yahtzee: "",
      starlight_duel: "",
    };

    // --- 1. Hanamikoji Local State ---
    let hanaTurnSig = "";
    let hanaAction = ""; // "" | "secret" | "discard" | "gift" | "competition"
    let hanaSelected = []; // card_ids for secret / discard / gift
    let hanaPairA = []; // card_ids (max 2)
    let hanaPairB = []; // card_ids (max 2)
    let hanaCompBucket = "a"; // "a" | "b"
    let hanaRecapOpen = false;

    // --- 2. Yahtzee Local State ---
    let yahRollSig = "";
    let yahLocalHold = [false, false, false, false, false];
    let yahTumbleMask = [false, false, false, false, false];

    // --- 3. Starlight Duel Local State ---
    let sdTurnSig = "";
    let sdSelectedSlotId = "";
    let sdWonderOpen = false;

    /* ---------- Host Helpers ---------- */

    function getSfx() {
      const fx = host?.soundFX || host?.SoundFX;
      if (fx) return fx;
      if (typeof host?.playSfx === "function") {
        return {
          chime: () => host.playSfx("chime"),
          win: () => host.playSfx("win"),
          move: () => host.playSfx("move"),
        };
      }
      return {};
    }

    function getBotName() {
      return host?.botDisplayName?.() || host?.botName?.() || "星灵";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function getStartPayload(arg) {
      const gameType = typeof arg === "string" ? arg : arg?.game_type;
      if (!gameType || !V20_DUEL2_GAMES.includes(gameType)) return {};
      const opts = {
        mode: "duel",
        first_actor: setupOpts[gameType]?.first_actor || "human",
      };
      return { ...opts, options: { ...opts } };
    }

    function armResign(gameType) {
      window.clearTimeout(resignTimer);
      resignArmed[gameType] = true;
      invalidate(gameType);
      render();
      resignTimer = window.setTimeout(() => {
        resignArmed[gameType] = false;
        invalidate(gameType);
        render();
      }, 4000);
    }

    async function sendAction(payload, errPrefix = "操作失败") {
      if (busy) return null;
      busy = true;
      const curType = host?.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
      render();
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action(payload);
          if (data?.room && host.getRoom?.() !== data.room) {
            host.setRoom?.(data.room);
            host.render?.();
          }
        } else {
          const token = host?.getVisitorToken?.();
          if (!token) {
            host?.showToast?.("尚未获取访客身份，请稍候重试");
            return null;
          }
          data = await host.request("POST", "v20/action", {
            visitor_token: token,
            ...payload,
          });
          if (data?.room) {
            host.setRoom?.(data.room);
            host.render?.();
          } else if (typeof host?.loadState === "function") {
            await host.loadState();
          }
        }
        return data;
      } catch (err) {
        host?.showToast?.(err?.message || errPrefix);
        return null;
      } finally {
        busy = false;
        const t = host?.getRoom?.()?.game_type;
        if (t) invalidate(t);
        render();
      }
    }

    async function startMatch(gameType) {
      if (busy) return;
      const token = host?.getVisitorToken?.();
      if (!token) {
        host?.showToast?.("尚未获取访客身份，请稍候重试");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "start", {
          visitor_token: token,
          ...getStartPayload(gameType),
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "开启对局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function rematchMatch(gameType) {
      if (busy) return;
      if (host?.getRoom?.()?.status !== "finished") return;
      const token = host?.getVisitorToken?.();
      if (!token) return;
      busy = true;
      stopAllEffects();
      resetTransientOnly();
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "再来一局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function claimSeat(gameType) {
      if (busy) return;
      const room = host?.getRoom?.();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host?.showToast?.("请先在聊天窗口发送右侧绑定令牌以确认身份");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host?.getVisitorToken?.(),
        });
        getSfx().chime?.();
        host?.showToast?.("已成功入座玩家席！");
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "入座失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.move_count || 0}:${g.winner || ""}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      if (g.winner === "human" && room.is_player) {
        host?.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    /* ---------- Persistent Stage Shell ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v20Owner === "v20_duel2" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_duel2";
      stage.dataset.v20Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20d2-root v20d2-game-${gameType}`);

      const header = el("header", "v20d2-header");
      const copy = el("div", "v20d2-header-copy");
      copy.append(
        el("span", "v20d2-kicker", meta.kicker),
        el("h2", "v20d2-title", meta.title),
        el("span", "v20d2-subtitle", meta.subtitle),
      );
      const headerActions = el("div", "v20d2-header-actions");
      const pills = el("div", "v20d2-pills");
      const rulesBtn = el("button", "v20d2-btn v20d2-btn-sm", "规则书");
      rulesBtn.type = "button";
      rulesBtn.addEventListener("click", () => {
        rulesOpen[gameType] = !rulesOpen[gameType];
        invalidate(gameType);
        render();
      });
      const resignBtn = el("button", "v20d2-btn v20d2-btn-sm v20d2-btn-danger", "认输");
      resignBtn.type = "button";
      resignBtn.hidden = true;
      resignBtn.addEventListener("click", () => {
        if (!resignArmed[gameType]) {
          armResign(gameType);
          return;
        }
        window.clearTimeout(resignTimer);
        resignArmed[gameType] = false;
        sendAction({ action: "resign" }, "认输操作失败");
      });
      headerActions.append(pills, rulesBtn, resignBtn);
      header.append(copy, headerActions);

      const statusBar = el("div", "v20d2-status-bar");
      const statusText = el("div", "v20d2-status-text", meta.subtitle);
      const statusRight = el("div", "v20d2-pills");
      statusBar.append(statusText, statusRight);

      // Inline Collapsible Rules Drawer
      const rulesDrawer = el("section", "v20d2-rules-drawer");
      rulesDrawer.hidden = !rulesOpen[gameType];
      const rulesHead = el("div", "v20d2-rules-head");
      rulesHead.append(el("span", "v20d2-rules-title", `✦ ${meta.title} · 星光规则手卷`));
      const rulesClose = el("button", "v20d2-btn v20d2-btn-sm", "收起");
      rulesClose.type = "button";
      rulesClose.addEventListener("click", () => {
        rulesOpen[gameType] = false;
        invalidate(gameType);
        render();
      });
      rulesHead.appendChild(rulesClose);
      const rulesList = el("ul", "v20d2-rules-list");
      meta.rules.forEach((line) => rulesList.appendChild(el("li", "", line)));
      rulesDrawer.append(rulesHead, rulesList);

      // Finish Banner
      const finishBanner = el("section", "v20d2-finish-banner");
      finishBanner.hidden = true;
      const finishCopy = el("div", "v20d2-finish-copy");
      const finishTitle = el("div", "v20d2-finish-title");
      const finishSub = el("div", "v20d2-finish-sub");
      finishCopy.append(finishTitle, finishSub);
      const rematchBtn = el("button", "v20d2-btn v20d2-btn-primary", "再来一局");
      rematchBtn.type = "button";
      rematchBtn.addEventListener("click", () => rematchMatch(gameType));
      finishBanner.append(finishCopy, rematchBtn);

      const body = el("div", "v20d2-body");

      root.append(header, statusBar, rulesDrawer, finishBanner, body);
      stage.appendChild(root);

      shell = {
        gameType,
        root,
        pills,
        rulesBtn,
        resignBtn,
        statusText,
        statusRight,
        rulesDrawer,
        finishBanner,
        finishTitle,
        finishSub,
        rematchBtn,
        body,
      };
      return shell;
    }

    function renderCommonChrome(sh, room, g, extraPills = []) {
      const t = sh.gameType;
      sh.rulesDrawer.hidden = !rulesOpen[t];
      sh.rulesBtn.textContent = rulesOpen[t] ? "收起规则" : "规则书";

      sh.pills.replaceChildren();
      extraPills.forEach((p) => {
        sh.pills.appendChild(el("span", `v20d2-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });

      const inPlay = Boolean(room && g && room.status !== "setup" && room.status !== "waiting" && !g.finished);
      sh.resignBtn.hidden = !(inPlay && room.is_player);
      sh.resignBtn.disabled = busy;
      sh.resignBtn.textContent = resignArmed[t] ? "确认认输?" : "认输";
      sh.resignBtn.classList.toggle("is-armed", Boolean(resignArmed[t]));

      const isYourTurn = Boolean(inPlay && room.is_player && g.turn === "human");
      sh.statusText.textContent = g?.status_text || GAME_META[t].subtitle;
      sh.statusText.classList.toggle("is-your-turn", isYourTurn);

      sh.statusRight.replaceChildren();
      if (inPlay) {
        if (!room.is_player) {
          sh.statusRight.appendChild(el("span", "v20d2-pill is-info", "观战席"));
        } else if (g.turn === "human") {
          sh.statusRight.appendChild(el("span", "v20d2-pill is-gold", "轮到你行动"));
        } else {
          sh.statusRight.appendChild(el("span", "v20d2-pill is-info", `${getBotName()}思考中…`));
        }
      }

      if (g && g.finished) {
        maybeCelebrate(room, g);
        sh.finishBanner.hidden = false;
        const winnerLabel =
          g.winner === "human"
            ? "✦ 凯旋收官 · 玩家获胜！"
            : g.winner === "bot"
              ? `✦ 对局落幕 · ${getBotName()}胜出`
              : "✦ 旗鼓相当 · 双方战平";
        sh.finishTitle.textContent = winnerLabel;
        sh.finishSub.textContent = g.win_reason || g.result_summary?.summary_text || "";
        const rematchPending = room.status === "rematch_pending";
        const roomClosed = room.status === "closed";
        sh.rematchBtn.hidden = !room.is_player || roomClosed;
        sh.rematchBtn.disabled = busy || room.status !== "finished";
        sh.rematchBtn.textContent = rematchPending ? "已申请再来一局…" : "再来一局";
      } else {
        sh.finishBanner.hidden = true;
      }
    }

    function renderSetupLobby(sh, room) {
      const t = sh.gameType;
      const meta = GAME_META[t];
      const box = el("section", "v20d2-lobby");
      box.appendChild(el("p", "v20d2-lobby-desc", meta.desc));

      const optRow = el("div", "v20d2-lobby-row");
      optRow.appendChild(el("span", "v20d2-panel-title", "先手顺序"));
      const seg = el("div", "v20d2-seg");
      [
        { id: "human", label: "玩家先手" },
        { id: "bot", label: `${getBotName()}先手` },
        { id: "random", label: "随机先手" },
      ].forEach((opt) => {
        const b = el(
          "button",
          `v20d2-seg-btn${setupOpts[t].first_actor === opt.id ? " is-active" : ""}`,
          opt.label,
        );
        b.type = "button";
        b.disabled = busy;
        b.addEventListener("click", () => {
          setupOpts[t].first_actor = opt.id;
          invalidate(t);
          render();
        });
        seg.appendChild(b);
      });
      optRow.appendChild(seg);
      box.appendChild(optRow);

      const actRow = el("div", "v20d2-lobby-row");
      if (room.is_player) {
        const startBtn = el("button", "v20d2-btn v20d2-btn-primary", `开启${meta.title}对决`);
        startBtn.type = "button";
        startBtn.disabled = busy;
        startBtn.addEventListener("click", () => startMatch(t));
        actRow.appendChild(startBtn);
      } else {
        const claimBtn = el("button", "v20d2-btn v20d2-btn-gold", "入座玩家席");
        claimBtn.type = "button";
        claimBtn.disabled = busy;
        claimBtn.addEventListener("click", () => claimSeat(t));
        actRow.appendChild(claimBtn);
      }
      box.appendChild(actRow);

      sh.body.replaceChildren(box);
    }

    function buildEventsPanel(events, title = "观测日志") {
      const panel = el("section", "v20d2-panel");
      const head = el("div", "v20d2-panel-head");
      head.appendChild(el("span", "v20d2-panel-title", title));
      panel.appendChild(head);

      const list = el("div", "v20d2-events");
      const items = Array.isArray(events) ? events.slice(-10).reverse() : [];
      if (!items.length) {
        list.appendChild(el("div", "v20d2-event-item", "暂无记录"));
      } else {
        items.forEach((ev) => {
          const text = typeof ev === "string" ? ev : (ev?.text || "");
          if (!text) return;
          const actorCls = ev?.actor === "human" ? " is-human" : ev?.actor === "bot" ? " is-bot" : " is-system";
          list.appendChild(el("div", `v20d2-event-item${actorCls}`, text));
        });
      }
      panel.appendChild(list);
      return panel;
    }

    /* ======================================================================
       GAME 1: 花见小路 (hanamikoji)
       ====================================================================== */

    function renderHanamikoji(sh, room) {
      const g = room?.game;
      if (!g || room.status === "setup" || room.status === "waiting") {
        const key = `setup:${room?.status}:${room?.is_player}:${setupOpts.hanamikoji.first_actor}:${rulesOpen.hanamikoji}:${busy}`;
        if (renderKeys.hanamikoji === key) return;
        renderKeys.hanamikoji = key;
        renderCommonChrome(sh, room, null, [{ text: "双人心理博弈", cls: "is-sakura" }]);
        renderSetupLobby(sh, room);
        return;
      }

      const turnSig = `${g.round_number}:${g.move_count}:${g.phase}:${g.turn}`;
      if (hanaTurnSig !== turnSig) {
        hanaTurnSig = turnSig;
        hanaAction = "";
        hanaSelected = [];
        hanaPairA = [];
        hanaPairB = [];
        hanaCompBucket = "a";
      }

      const human = g.players?.human || {};
      const bot = g.players?.bot || {};
      const myHand = Array.isArray(g.my_hand)
        ? g.my_hand
        : (Array.isArray(human.hand) ? human.hand : []);
      const handIdSet = new Set(myHand.map((c) => c.card_id));

      // Keep local selection valid against current hand
      hanaSelected = hanaSelected.filter((id) => handIdSet.has(id));
      hanaPairA = hanaPairA.filter((id) => handIdSet.has(id));
      hanaPairB = hanaPairB.filter((id) => handIdSet.has(id));

      const canAct = Boolean(room.is_player && !g.finished && g.turn === "human");
      const canChooseAction = canAct && g.phase === "choose_action" && !g.pending_choice;
      const myAvailTokens = HANA_TOKENS.filter((tk) => human.tokens && human.tokens[tk.key]);

      // Auto-select last remaining token for effortless 4th turn
      if (canChooseAction && !hanaAction && myAvailTokens.length === 1) {
        hanaAction = myAvailTokens[0].key;
      }
      if (hanaAction && !(human.tokens && human.tokens[hanaAction])) {
        hanaAction = "";
        hanaSelected = [];
        hanaPairA = [];
        hanaPairB = [];
      }

      const stateKey = [
        turnSig,
        room.status || "",
        room.is_player ? 1 : 0,
        g.finished ? 1 : 0,
        g.deck_count,
        hanaAction,
        hanaSelected.join(","),
        hanaPairA.join(","),
        hanaPairB.join(","),
        hanaCompBucket,
        hanaRecapOpen ? 1 : 0,
        rulesOpen.hanamikoji ? 1 : 0,
        resignArmed.hanamikoji ? 1 : 0,
        busy ? 1 : 0,
      ].join("|");
      if (renderKeys.hanamikoji === stateKey) return;
      renderKeys.hanamikoji = stateKey;

      renderCommonChrome(sh, room, g, [
        { text: `第 ${g.round_number}/${g.max_rounds || 3} 轮`, cls: "is-sakura" },
        { text: `牌堆 ${g.deck_count ?? 0}`, cls: "" },
        { text: `胜负线 4花魁 / 11魅力`, cls: "is-gold" },
      ]);

      const wrap = el("div", "v20d2-hana-wrap");

      // 1. Bot Top Bar (scores + 4 action tokens)
      const botBar = el("div", `v20d2-hana-bar${!g.finished && g.turn === "bot" ? " is-active" : ""}`);
      const botActor = el("div", "v20d2-hana-actor");
      botActor.append(
        el("span", "v20d2-hana-actor-name", `${getBotName()}（对手）`),
        el("span", "v20d2-pill is-info", `花魁 ${bot.muses_won ?? 0}/4`),
        el("span", "v20d2-pill is-sakura", `魅力 ${bot.charm_points ?? 0}/11`),
        el("span", "v20d2-pill", `手牌 ${bot.hand_count ?? 0}`),
      );
      if (bot.has_secret) {
        botActor.appendChild(
          el("span", "v20d2-pill is-gold", bot.secret ? `密藏:${bot.secret.muse_name}` : "密藏 1 暗牌"),
        );
      }
      const botToks = el("div", "v20d2-hana-tokens");
      HANA_TOKENS.forEach((tk) => {
        const used = Boolean(bot.tokens_used?.[tk.key]);
        const badge = el("span", `v20d2-hana-tok is-readonly${used ? " is-used" : ""}`, tk.label);
        botToks.appendChild(badge);
      });
      botBar.append(botActor, botToks);
      wrap.appendChild(botBar);

      // 2. 7 Illustrated Starlight Muses Avenue
      const avenue = el("section", "v20d2-hana-avenue");
      const muses = Array.isArray(g.muses) ? g.muses : [];
      muses.forEach((m) => {
        const favorKey = m.favor === "human" ? "human" : m.favor === "bot" ? "bot" : "none";
        const col = el("div", "v20d2-hana-muse");
        col.dataset.muse = String(m.muse_id);
        col.dataset.favor = favorKey;

        const bCnt = Number(m.bot_gift_count) || 0;
        const hCnt = Number(m.human_gift_count) || 0;
        const maxSlots = Number(m.card_count || m.charm) || 2;

        // Bot Gifts Stack (Top)
        const botStack = el("div", `v20d2-hana-gift-stack${bCnt > hCnt ? " is-leading" : ""}`);
        const botPips = el("div", "v20d2-hana-gift-pips");
        for (let i = 0; i < Math.max(bCnt, 1); i += 1) {
          botPips.appendChild(el("span", `v20d2-hana-pip${i < bCnt ? "" : " is-empty"}`));
        }
        botStack.append(botPips, el("span", "v20d2-hana-gift-num", `${bCnt}`));

        // Muse Illustrated Card + Sliding Favor Rail
        const portrait = el("div", "v20d2-hana-portrait-wrap");
        portrait.title = `${m.title || m.name} · ${m.gift_name}（共 ${maxSlots} 张，魅力 ${m.charm}）`;
        portrait.append(
          el("span", "v20d2-hana-charm-badge", String(m.charm)),
          buildMuseArtSvg(m.muse_id),
          el("div", "v20d2-hana-muse-name", m.name),
          el("div", "v20d2-hana-muse-gift", m.gift_name),
        );

        const rail = el("div", "v20d2-hana-favor-rail");
        const favorTxt =
          favorKey === "bot"
            ? "↑ 星灵好感"
            : favorKey === "human"
              ? "↓ 玩家好感"
              : "· 中立 ·";
        rail.appendChild(el("span", "v20d2-hana-favor-token", favorTxt));
        portrait.appendChild(rail);

        // Human Gifts Stack (Bottom)
        const humStack = el("div", `v20d2-hana-gift-stack${hCnt > bCnt ? " is-leading" : ""}`);
        const humPips = el("div", "v20d2-hana-gift-pips");
        for (let i = 0; i < Math.max(hCnt, 1); i += 1) {
          humPips.appendChild(el("span", `v20d2-hana-pip${i < hCnt ? "" : " is-empty"}`));
        }
        humStack.append(humPips, el("span", "v20d2-hana-gift-num", `${hCnt}`));

        col.append(botStack, portrait, humStack);
        avenue.appendChild(col);
      });
      wrap.appendChild(avenue);

      // 3. Dramatic Opponent-Choice Modal/Banner when Bot offers Gift or Competition!
      const pending = g.pending_choice;
      if (pending && !g.finished) {
        const isHumanChoosing = room.is_player && pending.chooser === "human";
        const stageBox = el("section", "v20d2-hana-choice-stage");

        if (pending.kind === "gift") {
          stageBox.append(
            el(
              "div",
              "v20d2-hana-choice-title",
              isHumanChoosing
                ? `🏮 ${getBotName()}发动【赠一留二】· 请挑选 1 张归己！`
                : `🏮 已向${getBotName()}亮出【赠一留二】赠礼，等待挑选…`,
            ),
            el(
              "div",
              "v20d2-hana-choice-sub",
              isHumanChoosing
                ? "点击下方任意 1 张礼物牌收入你的花魁席，其余 2 张将自动归属对手。"
                : "对手将挑选其中 1 张，其余 2 张将归属你的花魁席。",
            ),
          );

          const grid = el("div", "v20d2-hana-offer-grid");
          (pending.cards || []).forEach((c) => {
            const btn = el("button", "v20d2-hana-card");
            btn.type = "button";
            btn.dataset.muse = String(c.muse_id);
            btn.disabled = !isHumanChoosing || busy;
            btn.append(
              el("span", "v20d2-hana-charm-badge", String(c.charm)),
              buildMuseArtSvg(c.muse_id),
              el("div", "v20d2-hana-muse-name", c.muse_name),
              el("div", "v20d2-hana-muse-gift", c.gift_name),
              el("span", "v20d2-pill is-gold", isHumanChoosing ? "挑走此礼" : "待挑选"),
            );
            if (isHumanChoosing) {
              btn.addEventListener("click", () => {
                getSfx().chime?.();
                sendAction({ action: "choose_gift", card_id: c.card_id }, "选择赠礼失败");
              });
            }
            grid.appendChild(btn);
          });
          stageBox.appendChild(grid);
        } else if (pending.kind === "competition") {
          stageBox.append(
            el(
              "div",
              "v20d2-hana-choice-title",
              isHumanChoosing
                ? `🏮 ${getBotName()}发动【二选二分堆】· 请选择 A组 或 B组！`
                : `🏮 已向${getBotName()}亮出【二选二分堆】，等待挑选…`,
            ),
            el(
              "div",
              "v20d2-hana-choice-sub",
              isHumanChoosing
                ? "选择整组 2 张礼物收入己方，另一组 2 张将归对手所有。"
                : "对手将选走其中一组，另一组将归属你的花魁席。",
            ),
          );

          const pairGrid = el("div", "v20d2-hana-pair-grid");
          [
            { key: "pair_a", label: "A 组", cards: pending.pair_a || [] },
            { key: "pair_b", label: "B 组", cards: pending.pair_b || [] },
          ].forEach((grp) => {
            const box = el("div", "v20d2-hana-pair-box");
            const totalCharm = grp.cards.reduce((acc, c) => acc + (Number(c.charm) || 0), 0);
            const gHead = el("div", "v20d2-panel-head");
            gHead.append(
              el("span", "v20d2-panel-title", `${grp.label}（合计魅力 ${totalCharm}）`),
            );
            box.appendChild(gHead);

            const pCards = el("div", "v20d2-hana-pair-cards");
            grp.cards.forEach((c) => {
              const cardEl = el("div", "v20d2-hana-card");
              cardEl.dataset.muse = String(c.muse_id);
              cardEl.append(
                el("span", "v20d2-hana-charm-badge", String(c.charm)),
                buildMuseArtSvg(c.muse_id),
                el("div", "v20d2-hana-muse-name", c.muse_name),
                el("div", "v20d2-hana-muse-gift", c.gift_name),
              );
              pCards.appendChild(cardEl);
            });
            box.appendChild(pCards);

            if (isHumanChoosing) {
              const pickBtn = el("button", "v20d2-btn v20d2-btn-primary", `选择 ${grp.label}`);
              pickBtn.type = "button";
              pickBtn.disabled = busy;
              pickBtn.addEventListener("click", () => {
                getSfx().chime?.();
                sendAction({ action: "choose_competition", choice: grp.key }, "选择分组失败");
              });
              box.appendChild(pickBtn);
            }
            pairGrid.appendChild(box);
          });
          stageBox.appendChild(pairGrid);
        }
        wrap.appendChild(stageBox);
      }

      // 4. Player Action Token Bar & Score
      const humBar = el("div", `v20d2-hana-bar${!g.finished && g.turn === "human" ? " is-active" : ""}`);
      const humActor = el("div", "v20d2-hana-actor");
      humActor.append(
        el("span", "v20d2-hana-actor-name", "玩家（你）"),
        el("span", "v20d2-pill is-gold", `花魁 ${human.muses_won ?? 0}/4`),
        el("span", "v20d2-pill is-sakura", `魅力 ${human.charm_points ?? 0}/11`),
        el("span", "v20d2-pill", `手牌 ${human.hand_count ?? myHand.length}`),
      );
      const humToks = el("div", "v20d2-hana-tokens");
      HANA_TOKENS.forEach((tk) => {
        const used = Boolean(human.tokens_used?.[tk.key]);
        const selected = hanaAction === tk.key;
        const btn = el(
          "button",
          `v20d2-hana-tok${used ? " is-used" : ""}${selected ? " is-selected" : ""}`,
        );
        btn.type = "button";
        btn.disabled = used || !canChooseAction || busy;
        btn.title = tk.hint;
        btn.append(
          el("span", "", tk.label),
          el("span", "v20d2-hana-tok-cost", `${tk.cost}张`),
        );
        btn.addEventListener("click", () => {
          if (hanaAction === tk.key) {
            hanaAction = "";
          } else {
            hanaAction = tk.key;
          }
          hanaSelected = [];
          hanaPairA = [];
          hanaPairB = [];
          hanaCompBucket = "a";
          invalidate("hanamikoji");
          render();
        });
        humToks.appendChild(btn);
      });
      humBar.append(humActor, humToks);
      wrap.appendChild(humBar);

      // 5. Guided Interactive Action Picker & Player Hand
      if (room.is_player || g.finished) {
        const picker = el("section", "v20d2-hana-picker");
        const activeMeta = HANA_TOKENS.find((tk) => tk.key === hanaAction) || null;

        const pHead = el("div", "v20d2-hana-picker-row");
        if (canChooseAction && activeMeta) {
          let progTxt = "";
          if (hanaAction === "competition") {
            progTxt = `A组 ${hanaPairA.length}/2 · B组 ${hanaPairB.length}/2`;
          } else {
            progTxt = `已选 ${hanaSelected.length}/${activeMeta.cost} 张`;
          }
          pHead.append(
            el("span", "v20d2-panel-title", `【${activeMeta.label}】${activeMeta.hint}`),
            el("span", "v20d2-pill is-gold", progTxt),
          );
        } else if (canChooseAction) {
          pHead.appendChild(
            el("span", "v20d2-panel-title", "请先点击上方一枚未使用的行动令（密藏 / 弃二 / 赠一留二 / 二选二分堆）"),
          );
        } else if (pending && pending.chooser === "human") {
          pHead.appendChild(el("span", "v20d2-panel-title", "你的手牌参考（请先在上方完成对手赠礼/分组选择）"));
        } else {
          pHead.appendChild(el("span", "v20d2-panel-title", "你的手牌"));
        }
        picker.appendChild(pHead);

        // Competition A/B bucket selector controls
        if (canChooseAction && hanaAction === "competition") {
          const bucketRow = el("div", "v20d2-hana-picker-row");
          const seg = el("div", "v20d2-seg");
          [
            { id: "a", label: `分配到 A组 (${hanaPairA.length}/2)` },
            { id: "b", label: `分配到 B组 (${hanaPairB.length}/2)` },
          ].forEach((b) => {
            const btn = el(
              "button",
              `v20d2-seg-btn${hanaCompBucket === b.id ? " is-active" : ""}`,
              b.label,
            );
            btn.type = "button";
            btn.addEventListener("click", () => {
              hanaCompBucket = b.id;
              invalidate("hanamikoji");
              render();
            });
            seg.appendChild(btn);
          });
          bucketRow.appendChild(seg);
          picker.appendChild(bucketRow);
        }

        // Hand Cards Grid
        const handGrid = el("div", "v20d2-hana-hand");
        if (!myHand.length) {
          handGrid.appendChild(el("div", "v20d2-subtitle", "当前无手牌"));
        } else {
          myHand.forEach((c) => {
            const inSel = hanaSelected.includes(c.card_id);
            const inA = hanaPairA.includes(c.card_id);
            const inB = hanaPairB.includes(c.card_id);
            const cls =
              "v20d2-hana-card" +
              (inSel ? " is-picked" : "") +
              (inA ? " is-picked-a" : "") +
              (inB ? " is-picked-b" : "");
            const cardBtn = el("button", cls);
            cardBtn.type = "button";
            cardBtn.dataset.muse = String(c.muse_id);
            cardBtn.disabled = !(canChooseAction && Boolean(hanaAction)) || busy;

            if (inSel && activeMeta) {
              cardBtn.appendChild(el("span", "v20d2-hana-card-badge", activeMeta.label));
            } else if (inA) {
              cardBtn.appendChild(el("span", "v20d2-hana-card-badge", "A 组"));
            } else if (inB) {
              cardBtn.appendChild(el("span", "v20d2-hana-card-badge", "B 组"));
            }

            cardBtn.append(
              el("span", "v20d2-hana-charm-badge", String(c.charm)),
              buildMuseArtSvg(c.muse_id),
              el("div", "v20d2-hana-muse-name", c.muse_name),
              el("div", "v20d2-hana-muse-gift", c.gift_name),
            );

            cardBtn.addEventListener("click", () => {
              if (!canChooseAction || !hanaAction || busy) return;
              if (hanaAction === "competition") {
                if (inA) {
                  hanaPairA = hanaPairA.filter((id) => id !== c.card_id);
                  hanaCompBucket = "a";
                } else if (inB) {
                  hanaPairB = hanaPairB.filter((id) => id !== c.card_id);
                  hanaCompBucket = "b";
                } else if (hanaCompBucket === "a" && hanaPairA.length < 2) {
                  hanaPairA = [...hanaPairA, c.card_id];
                  if (hanaPairA.length === 2 && hanaPairB.length < 2) hanaCompBucket = "b";
                } else if (hanaCompBucket === "b" && hanaPairB.length < 2) {
                  hanaPairB = [...hanaPairB, c.card_id];
                  if (hanaPairB.length === 2 && hanaPairA.length < 2) hanaCompBucket = "a";
                } else if (hanaPairA.length < 2) {
                  hanaPairA = [...hanaPairA, c.card_id];
                } else if (hanaPairB.length < 2) {
                  hanaPairB = [...hanaPairB, c.card_id];
                }
              } else {
                const limit = activeMeta ? activeMeta.cost : 1;
                if (inSel) {
                  hanaSelected = hanaSelected.filter((id) => id !== c.card_id);
                } else if (limit === 1) {
                  hanaSelected = [c.card_id];
                } else if (hanaSelected.length < limit) {
                  hanaSelected = [...hanaSelected, c.card_id];
                }
              }
              invalidate("hanamikoji");
              render();
            });
            handGrid.appendChild(cardBtn);
          });
        }
        picker.appendChild(handGrid);

        // Action Confirm / Reset Footer
        if (canChooseAction && activeMeta) {
          const ready =
            hanaAction === "competition"
              ? hanaPairA.length === 2 && hanaPairB.length === 2
              : hanaSelected.length === activeMeta.cost;

          const foot = el("div", "v20d2-hana-picker-row");
          const clearBtn = el("button", "v20d2-btn v20d2-btn-sm", "清空重选");
          clearBtn.type = "button";
          clearBtn.disabled = busy || (!hanaSelected.length && !hanaPairA.length && !hanaPairB.length);
          clearBtn.addEventListener("click", () => {
            hanaSelected = [];
            hanaPairA = [];
            hanaPairB = [];
            hanaCompBucket = "a";
            invalidate("hanamikoji");
            render();
          });

          const confirmBtn = el("button", "v20d2-btn v20d2-btn-primary", `确认执行【${activeMeta.label}】`);
          confirmBtn.type = "button";
          confirmBtn.disabled = busy || !ready;
          confirmBtn.addEventListener("click", () => {
            if (!ready) return;
            getSfx().chime?.();
            if (hanaAction === "secret") {
              sendAction({ action: "secret", card_id: hanaSelected[0] }, "密藏失败");
            } else if (hanaAction === "discard") {
              sendAction({ action: "discard", card_ids: [...hanaSelected] }, "弃二失败");
            } else if (hanaAction === "gift") {
              sendAction({ action: "gift", card_ids: [...hanaSelected] }, "赠一留二失败");
            } else if (hanaAction === "competition") {
              sendAction(
                { action: "competition", pair_a: [...hanaPairA], pair_b: [...hanaPairB] },
                "二选二分堆失败",
              );
            }
          });
          foot.append(clearBtn, confirmBtn);
          picker.appendChild(foot);
        }

        // Private Secret & Discard Tray
        if (human.secret || (Array.isArray(human.discarded) && human.discarded.length) || g.removed_card) {
          const priv = el("div", "v20d2-hana-private-tray");
          if (human.secret) {
            priv.appendChild(el("span", "", "你的密藏:"));
            const ch = el("span", "v20d2-hana-chip", `${human.secret.muse_name}(${human.secret.charm})`);
            ch.dataset.muse = String(human.secret.muse_id);
            priv.appendChild(ch);
          }
          if (Array.isArray(human.discarded) && human.discarded.length) {
            priv.appendChild(el("span", "", "你的弃牌:"));
            human.discarded.forEach((c) => {
              const ch = el("span", "v20d2-hana-chip", `${c.muse_name}(${c.charm})`);
              ch.dataset.muse = String(c.muse_id);
              priv.appendChild(ch);
            });
          }
          if (g.finished && g.removed_card) {
            priv.appendChild(el("span", "", "本轮暗置移除:"));
            const ch = el("span", "v20d2-hana-chip", `${g.removed_card.muse_name}(${g.removed_card.charm})`);
            ch.dataset.muse = String(g.removed_card.muse_id);
            priv.appendChild(ch);
          }
          picker.appendChild(priv);
        }

        wrap.appendChild(picker);
      }

      // 6. Last Round Reveal Summary (Secret reveal payoff!)
      if (g.last_round_summary) {
        const rs = g.last_round_summary;
        const recap = el("section", "v20d2-hana-round-recap");
        const rHead = el("div", "v20d2-panel-head");
        const hStand = rs.standings?.human || {};
        const bStand = rs.standings?.bot || {};
        rHead.appendChild(
          el(
            "span",
            "v20d2-panel-title",
            `第 ${rs.round} 轮结算揭秘 · 玩家 ${hStand.muses ?? 0}花魁/${hStand.charm ?? 0}魅力 vs ${getBotName()} ${bStand.muses ?? 0}花魁/${bStand.charm ?? 0}魅力`,
          ),
        );
        const toggleBtn = el("button", "v20d2-btn v20d2-btn-sm", hanaRecapOpen ? "收起明细" : "展开密藏揭秘");
        toggleBtn.type = "button";
        toggleBtn.addEventListener("click", () => {
          hanaRecapOpen = !hanaRecapOpen;
          invalidate("hanamikoji");
          render();
        });
        rHead.appendChild(toggleBtn);
        recap.appendChild(rHead);

        if (hanaRecapOpen || g.finished) {
          const hs = rs.revealed_secrets?.human;
          const bs = rs.revealed_secrets?.bot;
          const rem = rs.removed_card;
          const hDisc = (rs.discarded?.human || []).map((c) => `${c.muse_name}(${c.charm})`).join("、");
          const bDisc = (rs.discarded?.bot || []).map((c) => `${c.muse_name}(${c.charm})`).join("、");
          recap.append(
            el(
              "div",
              "",
              `密藏翻开：玩家【${hs ? `${hs.muse_name}(${hs.charm})` : "无"}】 · ${getBotName()}【${bs ? `${bs.muse_name}(${bs.charm})` : "无"}】${rem ? ` · 暗置移除【${rem.muse_name}(${rem.charm})】` : ""}`,
            ),
            el(
              "div",
              "",
              `本轮暗弃：玩家 [${hDisc || "无"}] · ${getBotName()} [${bDisc || "无"}]`,
            ),
          );
        }
        wrap.appendChild(recap);
      }

      wrap.appendChild(buildEventsPanel(g.events, "花见小路 · 观测手札"));
      sh.body.replaceChildren(wrap);
    }

    /* ======================================================================
       GAME 2: 快艇骰子 (yahtzee)
       ====================================================================== */

    function renderYahtzee(sh, room) {
      const g = room?.game;
      if (!g || room.status === "setup" || room.status === "waiting") {
        const key = `setup:${room?.status}:${room?.is_player}:${setupOpts.yahtzee.first_actor}:${rulesOpen.yahtzee}:${busy}`;
        if (renderKeys.yahtzee === key) return;
        renderKeys.yahtzee = key;
        renderCommonChrome(sh, room, null, [{ text: "13 回合经典五骰", cls: "is-gold" }]);
        renderSetupLobby(sh, room);
        return;
      }

      const diceArr = Array.isArray(g.dice) ? g.dice : [];
      const rollsUsed = Number(g.rolls_used) || 0;
      const rollsLeft = Number(g.rolls_left ?? Math.max(0, 3 - rollsUsed));
      const rollSig = `${g.round_number}:${g.turn}:${rollsUsed}:${g.move_count}:${diceArr.join(",")}`;

      if (yahRollSig !== rollSig) {
        const prevSig = yahRollSig;
        yahRollSig = rollSig;
        if (rollsUsed === 0 || diceArr.length !== 5) {
          yahLocalHold = [false, false, false, false, false];
          yahTumbleMask = [false, false, false, false, false];
        } else {
          const serverHold = Array.isArray(g.held) && g.held.length === 5
            ? g.held.map(Boolean)
            : [false, false, false, false, false];
          yahLocalHold = serverHold;
          if (prevSig && !isLite()) {
            yahTumbleMask = serverHold.map((h) => !h);
            window.clearTimeout(yahTumbleTimer);
            yahTumbleTimer = window.setTimeout(() => {
              yahTumbleMask = [false, false, false, false, false];
              invalidate("yahtzee");
              render();
            }, 460);
          } else {
            yahTumbleMask = [false, false, false, false, false];
          }
        }
      }

      const stateKey = [
        rollSig,
        room.status || "",
        room.is_player ? 1 : 0,
        g.finished ? 1 : 0,
        yahLocalHold.map((v) => (v ? 1 : 0)).join(""),
        yahTumbleMask.map((v) => (v ? 1 : 0)).join(""),
        rulesOpen.yahtzee ? 1 : 0,
        resignArmed.yahtzee ? 1 : 0,
        busy ? 1 : 0,
      ].join("|");
      if (renderKeys.yahtzee === stateKey) return;
      renderKeys.yahtzee = stateKey;

      const humanCard = g.scorecards?.human || {};
      const botCard = g.scorecards?.bot || {};
      const canAct = Boolean(room.is_player && !g.finished && g.turn === "human");
      const canToggleHold = canAct && rollsUsed >= 1 && rollsUsed < 3 && diceArr.length === 5;
      const canRoll = canAct && rollsLeft > 0;
      const allLocked = rollsUsed >= 1 && yahLocalHold.every(Boolean);
      const canScoreHuman = canAct && rollsUsed >= 1 && diceArr.length === 5;

      renderCommonChrome(sh, room, g, [
        { text: `第 ${g.round_number}/${g.total_rounds || 13} 回合`, cls: "is-gold" },
        { text: `你 ${humanCard.total_score ?? 0} : ${botCard.total_score ?? 0} ${getBotName()}`, cls: "is-emerald" },
      ]);

      const layout = el("div", "v20d2-yah-layout");

      // LEFT: Tactile Velvet Dice Tray + Roll Controls + Alerts + Events
      const trayCol = el("div", "v20d2-yah-tray-col");
      const tray = el("section", "v20d2-yah-tray");

      const trayHead = el("div", "v20d2-yah-tray-head");
      const activeActorLabel = g.turn === "human" ? "玩家回合" : `${getBotName()}回合`;
      trayHead.append(
        el("span", "", `✦ 星光天鹅绒骰盘 · ${activeActorLabel}`),
        el("span", "", rollsUsed === 0 ? "尚未掷骰" : `第 ${rollsUsed}/3 掷 · 剩余 ${rollsLeft} 次`),
      );
      tray.appendChild(trayHead);

      // 5 Bespoke SVG 3D-Shaded Starlight Dice
      const diceRow = el("div", "v20d2-yah-dice-row");
      for (let i = 0; i < 5; i += 1) {
        const face = diceArr.length === 5 ? (Number(diceArr[i]) || 0) : 0;
        const held = Boolean(yahLocalHold[i]) && face > 0 && rollsUsed < 3;
        const tumbling = Boolean(yahTumbleMask[i]) && face > 0;
        const btn = el(
          "button",
          `v20d2-yah-die-btn${held ? " is-held" : ""}${tumbling ? " is-tumbling" : ""}`,
        );
        btn.type = "button";
        btn.disabled = !canToggleHold || busy;
        btn.setAttribute(
          "aria-label",
          face > 0 ? `第 ${i + 1} 颗骰子 ${face} 点${held ? "（已锁定）" : ""}` : `第 ${i + 1} 颗待掷骰子`,
        );
        btn.append(
          buildDieSvg(face, held, i),
          el(
            "span",
            "v20d2-yah-lock-tag",
            held ? "锁定 LOCK" : (canToggleHold ? "点击锁定" : face > 0 ? `${face} 点` : "待掷"),
          ),
        );
        btn.addEventListener("click", () => {
          if (!canToggleHold || busy) return;
          yahLocalHold[i] = !yahLocalHold[i];
          getSfx().move?.();
          invalidate("yahtzee");
          render();
        });
        diceRow.appendChild(btn);
      }
      tray.appendChild(diceRow);

      // Bold Roll Button + Unlock All
      const ctrlRow = el("div", "v20d2-yah-controls");
      const rollLabel =
        rollsUsed === 0
          ? `掷骰子 (剩余 ${rollsLeft} 次)`
          : rollsLeft > 0
            ? (allLocked ? "已全锁 · 请解锁重掷或直接记分" : `重掷未锁骰子 (剩余 ${rollsLeft} 次)`)
            : "掷骰次数已用尽 · 请点击右侧记分栏";
      const rollBtn = el("button", "v20d2-btn v20d2-btn-primary v20d2-yah-roll-btn", rollLabel);
      rollBtn.type = "button";
      rollBtn.disabled = !canRoll || allLocked || busy;
      rollBtn.addEventListener("click", () => {
        if (!canRoll || allLocked || busy) return;
        getSfx().chime?.();
        if (rollsUsed === 0) {
          sendAction({ action: "roll" }, "掷骰失败");
        } else {
          sendAction({ action: "roll", hold: [...yahLocalHold] }, "重掷失败");
        }
      });
      ctrlRow.appendChild(rollBtn);

      if (canToggleHold && yahLocalHold.some(Boolean)) {
        const unlockBtn = el("button", "v20d2-btn v20d2-btn-gold v20d2-btn-sm", "全部解锁");
        unlockBtn.type = "button";
        unlockBtn.disabled = busy;
        unlockBtn.addEventListener("click", () => {
          yahLocalHold = [false, false, false, false, false];
          invalidate("yahtzee");
          render();
        });
        ctrlRow.appendChild(unlockBtn);
      }
      tray.appendChild(ctrlRow);
      trayCol.appendChild(tray);

      // Bonus Yahtzee & Joker Rule Banners
      if (canScoreHuman && Number(g.yahtzee_bonus_pending) > 0) {
        trayCol.appendChild(
          el("div", "v20d2-yah-alert", `★ 额外快艇触发！本次记分将立即额外奖励 +${g.yahtzee_bonus_pending} 分！`),
        );
      }
      if (canScoreHuman && g.joker_active) {
        const metaList = Array.isArray(g.categories_meta) && g.categories_meta.length
          ? g.categories_meta
          : YAH_DEFAULT_CATEGORIES;
        const forcedMeta = metaList.find((m) => m.key === g.joker_forced_category);
        const jokerMsg = forcedMeta
          ? `🃏 快艇百搭规则：对应的上半区栏【${forcedMeta.name}】尚未填写，必须优先填入该栏！`
          : "🃏 快艇百搭规则生效：可任选下方亮起的下半区空栏直接获得满分！";
        trayCol.appendChild(el("div", "v20d2-yah-alert", jokerMsg));
      }

      if (g.last_scored) {
        const ls = g.last_scored;
        const who = ls.actor === "human" ? "你" : getBotName();
        const extraStr =
          (ls.yahtzee_bonus_awarded ? ` +额外快艇${ls.yahtzee_bonus_awarded}` : "") +
          (ls.upper_bonus_triggered ? " +上区红利35" : "");
        trayCol.appendChild(
          el(
            "div",
            "v20d2-yah-last",
            `上步记分：${who} 将 [${(ls.dice || []).join(" ")}] 记入【${ls.category_name}】得 ${ls.points} 分${extraStr}`,
          ),
        );
      }

      trayCol.appendChild(buildEventsPanel(g.events, "快艇掷骰记录"));
      layout.appendChild(trayCol);

      // RIGHT: Full 13-Category Side-by-Side Scorecard (You vs Bot)
      const cardBox = el("section", "v20d2-yah-card");
      const table = el("div", "v20d2-yah-table");

      // Header Row
      const headRow = el("div", "v20d2-yah-row is-head");
      headRow.append(
        el("div", "v20d2-yah-cell", "记分栏位（13 轮）"),
        el("div", `v20d2-yah-cell is-score${g.turn === "human" ? " is-active-col" : ""}`, "玩家 (你)"),
        el("div", `v20d2-yah-cell is-score${g.turn === "bot" ? " is-active-col" : ""}`, getBotName()),
      );
      table.appendChild(headRow);

      const categories = Array.isArray(g.categories_meta) && g.categories_meta.length
        ? g.categories_meta
        : YAH_DEFAULT_CATEGORIES;
      const upperCats = categories.filter((c) => c.section === "upper");
      const lowerCats = categories.filter((c) => c.section === "lower");
      const legalSet = new Set(Array.isArray(g.legal_categories) ? g.legal_categories : []);
      const previews = g.preview_scores || {};

      const appendCategoryRow = (cat) => {
        const row = el("div", "v20d2-yah-row");
        const labelCell = el("div", "v20d2-yah-cell");
        const displayName = cat.key === "chance" && cat.name === "全选" ? "机会（全选）" : cat.name;
        labelCell.append(
          el("span", "v20d2-yah-cat-name", displayName),
          el("span", "v20d2-yah-cat-desc", cat.desc || ""),
        );

        const hCell = el("div", `v20d2-yah-cell is-score${g.turn === "human" ? " is-active-col" : ""}`);
        const hVal = humanCard.scores?.[cat.key];
        const isRecentH = g.last_scored && g.last_scored.actor === "human" && g.last_scored.category === cat.key;
        if (hVal !== null && hVal !== undefined) {
          hCell.appendChild(el("span", `v20d2-yah-val${isRecentH ? " is-recent" : ""}`, String(hVal)));
        } else if (canScoreHuman && legalSet.has(cat.key) && Object.prototype.hasOwnProperty.call(previews, cat.key)) {
          const pts = Number(previews[cat.key]) || 0;
          const isForced = g.joker_forced_category === cat.key;
          const btn = el(
            "button",
            `v20d2-yah-score-btn${pts === 0 ? " is-zero" : ""}${isForced ? " is-forced" : ""}`,
            pts > 0 ? `+${pts}` : "0",
          );
          btn.type = "button";
          btn.disabled = busy;
          btn.title = `记入【${displayName}】得 ${pts} 分`;
          btn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction({ action: "score", category: cat.key }, "记分失败");
          });
          hCell.appendChild(btn);
        } else {
          hCell.appendChild(el("span", "v20d2-yah-val is-muted", "—"));
        }

        const bCell = el("div", `v20d2-yah-cell is-score${g.turn === "bot" ? " is-active-col" : ""}`);
        const bVal = botCard.scores?.[cat.key];
        const isRecentB = g.last_scored && g.last_scored.actor === "bot" && g.last_scored.category === cat.key;
        if (bVal !== null && bVal !== undefined) {
          bCell.appendChild(el("span", `v20d2-yah-val${isRecentB ? " is-recent" : ""}`, String(bVal)));
        } else {
          bCell.appendChild(el("span", "v20d2-yah-val is-muted", "—"));
        }

        row.append(labelCell, hCell, bCell);
        table.appendChild(row);
      };

      // Upper Section
      table.appendChild(el("div", "v20d2-yah-row is-section", "上半区 · 满 63 分奖励 +35"));
      upperCats.forEach(appendCategoryRow);

      // Upper Bonus Progress Row
      const upRow = el("div", "v20d2-yah-row is-subtotal");
      const upLabel = el("div", "v20d2-yah-cell");
      upLabel.append(
        el("span", "v20d2-yah-cat-name", "上区小计 / 红利 (+35)"),
        el("span", "v20d2-yah-cat-desc", "达 63 分自动触发 +35"),
      );

      const renderUpperProgressCell = (sc) => {
        const cell = el("div", "v20d2-yah-cell is-score");
        const sub = Number(sc.upper_subtotal) || 0;
        const bon = Number(sc.upper_bonus) || 0;
        const wrapBar = el("div", "v20d2-yah-bar-wrap");
        wrapBar.append(
          el("span", "v20d2-yah-val", bon > 0 ? `${sub} (+35)` : `${sub}/63`),
          buildUpperProgressSvg(sub, 63),
        );
        cell.appendChild(wrapBar);
        return cell;
      };
      upRow.append(upLabel, renderUpperProgressCell(humanCard), renderUpperProgressCell(botCard));
      table.appendChild(upRow);

      // Lower Section
      table.appendChild(el("div", "v20d2-yah-row is-section", "下半区 · 组合与快艇"));
      lowerCats.forEach(appendCategoryRow);

      // Yahtzee +100 Bonus Stars Row
      const ybRow = el("div", "v20d2-yah-row is-subtotal");
      const ybLabel = el("div", "v20d2-yah-cell");
      ybLabel.append(
        el("span", "v20d2-yah-cat-name", "额外快艇红利 (+100)"),
        el("span", "v20d2-yah-cat-desc", "50 分后每次再掷快艇 +100"),
      );
      const renderYbCell = (sc) => {
        const cell = el("div", "v20d2-yah-cell is-score");
        const cnt = Number(sc.yahtzee_bonus_count) || 0;
        const pts = Number(sc.yahtzee_bonus) || 0;
        cell.appendChild(
          el(
            "span",
            cnt > 0 ? "v20d2-yah-bonus-stars" : "v20d2-yah-val is-muted",
            cnt > 0 ? `${"★".repeat(Math.min(cnt, 5))} +${pts}` : "—",
          ),
        );
        return cell;
      };
      ybRow.append(ybLabel, renderYbCell(humanCard), renderYbCell(botCard));
      table.appendChild(ybRow);

      // Grand Total Row
      const totRow = el("div", "v20d2-yah-row is-total");
      totRow.append(
        el("div", "v20d2-yah-cell", "总计得分"),
        el("div", "v20d2-yah-cell is-score", String(humanCard.total_score ?? 0)),
        el("div", "v20d2-yah-cell is-score", String(botCard.total_score ?? 0)),
      );
      table.appendChild(totRow);

      cardBox.appendChild(table);
      layout.appendChild(cardBox);

      sh.body.replaceChildren(layout);
    }

    /* ======================================================================
       GAME 3: 星穹双城对决 (starlight_duel)
       ====================================================================== */

    function formatSdCardEffect(card, resMeta, sciMeta) {
      const parts = [];
      const prod = card.produces || {};
      SD_RES_ORDER.forEach((r) => {
        if (prod[r] > 0) {
          const ic = resMeta[r]?.icon || SD_RES_FALLBACK[r].icon;
          parts.push(`产${ic.repeat(prod[r])}`);
        }
      });
      if (card.vp > 0) parts.push(`★${card.vp}`);
      if (card.shields > 0) parts.push(`⚔${card.shields}`);
      if (card.science) {
        const sm = card.science_meta || sciMeta[card.science] || SD_SCI_FALLBACK[card.science];
        parts.push(`${sm?.icon || "🔬"}${sm?.name || card.science}`);
      }
      if (card.coins_gain > 0) parts.push(`+${card.coins_gain}🪙`);
      if (Array.isArray(card.trade_discounts) && card.trade_discounts.length) {
        const dTxt = card.trade_discounts.map((r) => resMeta[r]?.icon || SD_RES_FALLBACK[r]?.icon || r).join("");
        parts.push(`${dTxt}=1🪙`);
      }
      if (card.guild_target) {
        const tgt = SD_GUILD_LABEL[card.guild_target] || card.guild_target;
        const bits = [];
        if (card.guild_vp_per) bits.push(`${card.guild_vp_per}分`);
        if (card.guild_coins_per) bits.push(`${card.guild_coins_per}金`);
        parts.push(`每${tgt}+${bits.join("/")}`);
      }
      return parts.join(" ") || card.color_label || "";
    }

    function formatSdCostReq(costCoins, costRes, resMeta) {
      const parts = [];
      if (costCoins > 0) parts.push(`🪙${costCoins}`);
      SD_RES_ORDER.forEach((r) => {
        const amt = costRes?.[r] || 0;
        if (amt > 0) {
          const ic = resMeta[r]?.icon || SD_RES_FALLBACK[r].icon;
          parts.push(amt > 1 ? `${ic}×${amt}` : ic);
        }
      });
      return parts.length ? parts.join(" ") : "免费";
    }

    function renderStarlightDuel(sh, room) {
      const g = room?.game;
      if (!g || room.status === "setup" || room.status === "waiting") {
        const key = `setup:${room?.status}:${room?.is_player}:${setupOpts.starlight_duel.first_actor}:${rulesOpen.starlight_duel}:${busy}`;
        if (renderKeys.starlight_duel === key) return;
        renderKeys.starlight_duel = key;
        renderCommonChrome(sh, room, null, [{ text: "三纪元文明双人桌游", cls: "is-gold" }]);
        renderSetupLobby(sh, room);
        return;
      }

      const turnSig = `${g.age}:${g.move_count}:${g.phase}:${g.turn}`;
      if (sdTurnSig !== turnSig) {
        sdTurnSig = turnSig;
        sdSelectedSlotId = "";
        sdWonderOpen = false;
      }

      const pyramid = Array.isArray(g.pyramid) ? g.pyramid : [];
      const selectedSlot = pyramid.find((s) => s.slot_id === sdSelectedSlotId && !s.taken && s.available) || null;
      if (!selectedSlot) {
        sdSelectedSlotId = "";
        sdWonderOpen = false;
      }

      const stateKey = [
        turnSig,
        room.status || "",
        room.is_player ? 1 : 0,
        g.finished ? 1 : 0,
        g.military_pos,
        sdSelectedSlotId,
        sdWonderOpen ? 1 : 0,
        rulesOpen.starlight_duel ? 1 : 0,
        resignArmed.starlight_duel ? 1 : 0,
        busy ? 1 : 0,
      ].join("|");
      if (renderKeys.starlight_duel === stateKey) return;
      renderKeys.starlight_duel = stateKey;

      const resMeta = g.resources_meta || SD_RES_FALLBACK;
      const sciMeta = g.science_meta || SD_SCI_FALLBACK;
      const human = g.players?.human || {};
      const bot = g.players?.bot || {};
      const canAct = Boolean(room.is_player && !g.finished && g.turn === "human");
      const canDraft = canAct && g.phase === "drafting";
      const canPickProg = canAct && g.phase === "choose_progress";

      renderCommonChrome(sh, room, g, [
        { text: `第 ${SD_ROMAN[g.age] || g.age}/${SD_ROMAN[g.max_ages || 3] || "III"} 纪元`, cls: "is-gold" },
        { text: `余牌 ${g.remaining_cards ?? 0}`, cls: "" },
        { text: `你 ★${human.total_vp ?? 0} : ★${bot.total_vp ?? 0} ${getBotName()}`, cls: "is-emerald" },
      ]);

      const wrap = el("div", "v20d2-sd-wrap");

      // 1. Military Supremacy Tug-of-War Track (-9 .. 0 .. +9)
      const milPanel = el("section", "v20d2-sd-mil-panel");
      const milPos = Number(g.military_pos) || 0;
      const raids = g.military_raids_triggered || {};
      const milHead = el("div", "v20d2-sd-mil-head");
      milHead.append(
        el("span", "v20d2-pill is-cinnabar", `← ${getBotName()}军锋 (-9 绝杀)`),
        el(
          "span",
          "v20d2-panel-title",
          `⚔ 军事拔河轨：${milPos > 0 ? `+${milPos}（玩家占优）` : milPos < 0 ? `${milPos}（${getBotName()}占优）` : "0（势均力敌）"}`,
        ),
        el("span", "v20d2-pill is-gold", "玩家军锋 (+9 绝杀) →"),
      );
      milPanel.appendChild(milHead);

      const milGrid = el("div", "v20d2-sd-mil-grid");
      for (let pos = -9; pos <= 9; pos += 1) {
        const isActive = pos === milPos;
        const isRaid = pos === -6 || pos === -3 || pos === 3 || pos === 6;
        const raidKey =
          pos === -6 ? "bot_6" : pos === -3 ? "bot_3" : pos === 3 ? "human_3" : pos === 6 ? "human_6" : "";
        const raidSpent = raidKey ? Boolean(raids[raidKey]) : false;
        const isMajor = pos === -9 || pos === -6 || pos === -3 || pos === 0 || pos === 3 || pos === 6 || pos === 9;

        let cls = "v20d2-sd-mil-cell";
        if (pos < 0) cls += " is-bot-zone";
        else if (pos > 0) cls += " is-human-zone";
        else cls += " is-center";
        if (pos === -9) cls += " is-crown";
        if (pos === 9) cls += " is-crown-human";
        if (isRaid) cls += raidSpent ? " is-raid-spent" : " is-raid";
        if (isActive) cls += " is-active";

        const cell = el("div", cls);
        const topGlyph = isActive
          ? "⚔"
          : pos === -9 || pos === 9
            ? "👑"
            : pos === -6 || pos === 6
              ? (raidSpent ? "✓" : "-5")
              : pos === -3 || pos === 3
                ? (raidSpent ? "✓" : "-2")
                : "";
        if (topGlyph) {
          cell.appendChild(el("span", "v20d2-sd-mil-sub", topGlyph));
        }
        cell.appendChild(
          el("span", isMajor ? "" : "v20d2-sd-mil-minor", pos > 0 ? `+${pos}` : String(pos)),
        );
        cell.title =
          pos === -9
            ? `${getBotName()}军事绝杀`
            : pos === 9
              ? "玩家军事绝杀"
              : isRaid
                ? `掠夺线 ${pos > 0 ? `+${pos}` : pos}（${Math.abs(pos) === 6 ? "-5" : "-2"}金币，${raidSpent ? "已触发" : "未触发"}）`
                : `军事轨 ${pos > 0 ? `+${pos}` : pos}`;
        milGrid.appendChild(cell);
      }
      milPanel.appendChild(milGrid);
      wrap.appendChild(milPanel);

      // 2. Science Symbol Slots & Starlight Progress Tokens
      const sciProg = el("div", "v20d2-sd-sci-prog");

      const sciBox = el("section", "v20d2-panel");
      const sciHead = el("div", "v20d2-panel-head");
      const sciWin = Number(g.science_win_symbols) || 5;
      sciHead.append(
        el("span", "v20d2-panel-title", `🔬 科技符号（集齐 ${sciWin} 种立即绝杀）`),
        el(
          "span",
          "v20d2-pill is-emerald",
          `你 ${human.distinct_science_count ?? 0}/${sciWin} · ${getBotName()} ${bot.distinct_science_count ?? 0}/${sciWin}`,
        ),
      );
      sciBox.appendChild(sciHead);

      const hSci = human.science_counts || {};
      const bSci = bot.science_counts || {};
      const symList = [...SD_SCI_BASE];
      if ((hSci.law || 0) > 0 || (bSci.law || 0) > 0) symList.push("law");

      const sciRow = el("div", "v20d2-sd-sci-slots");
      symList.forEach((sym) => {
        const sm = sciMeta[sym] || SD_SCI_FALLBACK[sym] || { name: sym, icon: "🔬" };
        const hc = Number(hSci[sym]) || 0;
        const bc = Number(bSci[sym]) || 0;
        const cls =
          "v20d2-sd-sci-slot" +
          (hc > 0 ? " is-owned" : bc > 0 ? " is-bot-owned" : "");
        const countLabel =
          hc > 0 && bc > 0
            ? ` 你×${hc}/敌×${bc}`
            : hc > 0
              ? (hc > 1 ? ` 你×${hc}` : " 你")
              : bc > 0
                ? (bc > 1 ? ` 敌×${bc}` : " 敌")
                : "";
        const slotEl = el("span", cls, `${sm.icon}${sm.name}${countLabel}`);
        sciRow.appendChild(slotEl);
      });
      sciBox.appendChild(sciRow);
      sciProg.appendChild(sciBox);

      const progBox = el("section", "v20d2-panel");
      const progHead = el("div", "v20d2-panel-head");
      const availProg = Array.isArray(g.available_progress_tokens) ? g.available_progress_tokens : [];
      progHead.append(
        el("span", "v20d2-panel-title", "✦ 星穹发展标记（成对科技触发选取）"),
        el("span", "v20d2-pill", `余 ${availProg.length} 枚`),
      );
      progBox.appendChild(progHead);
      const progList = el("div", "v20d2-sd-prog-list");
      if (!availProg.length) {
        progList.appendChild(el("span", "v20d2-subtitle", "本局发展标记已全部被领取"));
      } else {
        availProg.forEach((tok) => {
          const ch = el("span", "v20d2-sd-prog-chip", `${tok.icon} ${tok.name}`);
          ch.title = tok.desc || "";
          progList.appendChild(ch);
        });
      }
      progBox.appendChild(progList);
      sciProg.appendChild(progBox);
      wrap.appendChild(sciProg);

      // 2b. Dramatic Progress Token Picker Banner when science pair triggers!
      if (canPickProg && availProg.length) {
        const pPick = el("section", "v20d2-sd-prog-picker");
        pPick.appendChild(
          el("div", "v20d2-hana-choice-title", "🔬 达成科技对子！请点击挑选 1 枚星穹发展标记："),
        );
        const pCards = el("div", "v20d2-sd-prog-cards");
        availProg.forEach((tok) => {
          const b = el("button", "v20d2-sd-prog-btn");
          b.type = "button";
          b.disabled = busy;
          b.append(
            el("span", "v20d2-sd-prog-btn-title", `${tok.icon} ${tok.name}`),
            el("span", "v20d2-sd-prog-btn-desc", tok.desc || ""),
          );
          b.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction({ action: "choose_progress", token_id: tok.token_id }, "选取发展标记失败");
          });
          pCards.appendChild(b);
        });
        pPick.appendChild(pCards);
        wrap.appendChild(pPick);
      }

      // 3. Center Interactive Overlapping Age Pyramid
      const pyrBox = el("section", "v20d2-sd-pyramid-box");
      const pyrHead = el("div", "v20d2-panel-head");
      pyrHead.append(
        el("span", "v20d2-panel-title", `第 ${SD_ROMAN[g.age] || g.age} 纪元 · 星穹金字塔牌阵`),
        el(
          "span",
          "v20d2-pill",
          `可选 ${Array.isArray(g.available_slot_ids) ? g.available_slot_ids.length : 0} 张 · 弃牌堆 ${g.discard_count ?? 0}`,
        ),
      );
      pyrBox.appendChild(pyrHead);

      const viewport = el("div", "v20d2-sd-pyramid-viewport");
      const inner = el("div", "v20d2-sd-pyramid-inner");

      const rowMap = new Map();
      pyramid.forEach((slot) => {
        if (!rowMap.has(slot.row)) rowMap.set(slot.row, []);
        rowMap.get(slot.row).push(slot);
      });
      const sortedRows = Array.from(rowMap.keys()).sort((a, b) => a - b);

      sortedRows.forEach((rowIdx) => {
        const hasSelected = Boolean(selectedSlot && selectedSlot.row === rowIdx);
        const rowEl = el("div", `v20d2-sd-row${hasSelected ? " has-selected" : ""}`);
        rowEl.dataset.row = String(rowIdx);
        const rowSlots = rowMap.get(rowIdx).slice().sort((a, b) => a.x - b.x);

        rowSlots.forEach((slot) => {
          const isSel = selectedSlot && selectedSlot.slot_id === slot.slot_id;
          const wrapSlot = el(
            "div",
            `v20d2-sd-slot${slot.taken ? " is-taken" : ""}${isSel ? " is-selected" : ""}`,
          );
          wrapSlot.dataset.x = String(slot.x);

          if (slot.taken) {
            rowEl.appendChild(wrapSlot);
            return;
          }

          if (!slot.face_up || !slot.card) {
            const back = el("div", "v20d2-sd-card is-facedown");
            back.append(
              el("span", "v20d2-sd-back-roman", SD_ROMAN[slot.age || g.age] || String(g.age)),
              el("span", "v20d2-sd-back-sub", "✦ 暗置星牌"),
            );
            wrapSlot.appendChild(back);
            rowEl.appendChild(wrapSlot);
            return;
          }

          const card = slot.card;
          const clickable = Boolean(canDraft && slot.available);
          const tag = clickable ? "button" : "div";
          const cardEl = el(
            tag,
            `v20d2-sd-card${slot.available ? " is-available" : " is-covered"}${isSel ? " is-selected" : ""}`,
          );
          if (clickable) {
            cardEl.type = "button";
            cardEl.disabled = busy;
          }
          cardEl.dataset.color = card.color;

          const head = el("div", "v20d2-sd-card-head");
          head.appendChild(el("span", "v20d2-sd-card-name", card.name));
          if (card.vp > 0) head.appendChild(el("span", "", `★${card.vp}`));
          else if (card.shields > 0) head.appendChild(el("span", "", `⚔${card.shields}`));
          else if (card.science) {
            const sm = card.science_meta || sciMeta[card.science] || SD_SCI_FALLBACK[card.science];
            head.appendChild(el("span", "", sm?.icon || "🔬"));
          }

          const body = el("div", "v20d2-sd-card-body");
          body.appendChild(el("div", "v20d2-sd-card-fx", formatSdCardEffect(card, resMeta, sciMeta)));

          const foot = el("div", "v20d2-sd-card-foot");
          foot.appendChild(el("span", "", formatSdCostReq(card.cost_coins, card.cost_resources, resMeta)));

          if (slot.available) {
            const bCost = Number(slot.build_cost) || 0;
            const costPill = el(
              "span",
              `v20d2-sd-cost-pill${slot.can_build ? " is-ok" : " is-short"}`,
              bCost === 0 ? "免费" : `🪙${bCost}`,
            );
            foot.appendChild(costPill);
          } else {
            foot.appendChild(el("span", "", "遮挡"));
          }

          body.appendChild(foot);
          cardEl.append(head, body);
          cardEl.title = `${card.name}（${card.color_label}）· ${formatSdCardEffect(card, resMeta, sciMeta)}`;

          if (clickable) {
            cardEl.addEventListener("click", () => {
              sdSelectedSlotId = isSel ? "" : slot.slot_id;
              sdWonderOpen = false;
              getSfx().move?.();
              invalidate("starlight_duel");
              render();
            });
          }

          wrapSlot.appendChild(cardEl);
          rowEl.appendChild(wrapSlot);
        });

        inner.appendChild(rowEl);
      });

      viewport.appendChild(inner);
      pyrBox.appendChild(viewport);

      // 3b. Crisp Inline Action Footer for Selected Pyramid Card
      if (canDraft && selectedSlot && selectedSlot.card) {
        const card = selectedSlot.card;
        const bCost = Number(selectedSlot.build_cost) || 0;
        const tCost = Number(selectedSlot.trade_cost) || 0;
        const discGain = Number(human.discard_gain) || 2;
        const unbuiltWonders = (human.wonders || []).filter((w) => !w.built);

        const footer = el("div", "v20d2-sd-action-footer");
        const fTop = el("div", "v20d2-sd-action-top");
        const fInfo = el("div", "");
        fInfo.append(
          el("div", "v20d2-panel-title", `已选中：【${card.name}】(${card.color_label}) · ${formatSdCardEffect(card, resMeta, sciMeta)}`),
          el(
            "div",
            "v20d2-subtitle",
            `基础需求：${formatSdCostReq(card.cost_coins, card.cost_resources, resMeta)} ｜ 实际需付：${bCost} 金币${tCost > 0 ? `（含缺口贸易费 ${tCost} 金币）` : ""}`,
          ),
        );
        const cancelSel = el("button", "v20d2-btn v20d2-btn-sm", "取消选中");
        cancelSel.type = "button";
        cancelSel.addEventListener("click", () => {
          sdSelectedSlotId = "";
          sdWonderOpen = false;
          invalidate("starlight_duel");
          render();
        });
        fTop.append(fInfo, cancelSel);
        footer.appendChild(fTop);

        const btnRow = el("div", "v20d2-sd-action-btns");
        const buildBtn = el(
          "button",
          "v20d2-btn v20d2-btn-primary",
          selectedSlot.can_build
            ? (bCost === 0 ? "建造 (免费)" : `建造 (费用 ${bCost} 金币)`)
            : `金币不足 (需 ${bCost} 金币)`,
        );
        buildBtn.type = "button";
        buildBtn.disabled = !selectedSlot.can_build || busy;
        buildBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction({ action: "build", slot_id: selectedSlot.slot_id }, "建造卡牌失败");
        });

        const discBtn = el("button", "v20d2-btn v20d2-btn-gold", `弃置 (+${discGain} 金币)`);
        discBtn.type = "button";
        discBtn.disabled = busy;
        discBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction({ action: "discard", slot_id: selectedSlot.slot_id }, "弃置卡牌失败");
        });

        const wonderBtn = el(
          "button",
          "v20d2-btn",
          unbuiltWonders.length
            ? (sdWonderOpen ? "收起奇观列表" : `建造奇观 (${unbuiltWonders.length} 座待建)`)
            : "奇观已全部建成",
        );
        wonderBtn.type = "button";
        wonderBtn.disabled = !unbuiltWonders.length || busy;
        wonderBtn.addEventListener("click", () => {
          sdWonderOpen = !sdWonderOpen;
          invalidate("starlight_duel");
          render();
        });

        btnRow.append(buildBtn, discBtn, wonderBtn);
        footer.appendChild(btnRow);

        if (sdWonderOpen && unbuiltWonders.length) {
          const wPick = el("div", "v20d2-sd-wonder-pick");
          unbuiltWonders.forEach((w) => {
            const wb = el("button", "v20d2-sd-wonder v20d2-sd-wonder-btn");
            wb.type = "button";
            wb.disabled = !w.can_build || busy;
            wb.append(
              el("span", "v20d2-sd-wonder-name", `🏛 ${w.name}`),
              el("span", "v20d2-sd-wonder-desc", w.desc || ""),
              el(
                "span",
                "v20d2-sd-wonder-cost",
                `需求 ${formatSdCostReq(0, w.cost_resources, resMeta)} · ${w.can_build ? `花费 🪙${w.build_cost} 立即建造` : `金币不足 (需 🪙${w.build_cost})`}`,
              ),
            );
            wb.addEventListener("click", () => {
              getSfx().chime?.();
              sendAction(
                { action: "build_wonder", slot_id: selectedSlot.slot_id, wonder_id: w.wonder_id },
                "建造奇观失败",
              );
            });
            wPick.appendChild(wb);
          });
          footer.appendChild(wPick);
        }

        pyrBox.appendChild(footer);
      } else if (canDraft) {
        pyrBox.appendChild(
          el("div", "v20d2-subtitle", "点击金字塔中任意高亮可选卡牌，即可展开【建造 / 弃置换金 / 建造奇观】操作栏。"),
        );
      }

      wrap.appendChild(pyrBox);

      // 4. Dual City Dashboards (You & Bot) with Resource Production, Coins & 3 Starlight Wonders
      const buildCityCard = (city, isHumanSide) => {
        const box = el(
          "section",
          `v20d2-sd-city${!g.finished && g.turn === (isHumanSide ? "human" : "bot") ? " is-active" : ""}`,
        );
        const head = el("div", "v20d2-panel-head");
        head.appendChild(
          el("span", "v20d2-panel-title", isHumanSide ? "玩家星城（你）" : `${getBotName()}星城`),
        );
        const stats = el("div", "v20d2-sd-city-stats");
        stats.append(
          el("span", "v20d2-pill is-gold", `🪙 ${city.coins ?? 0}`),
          el("span", "v20d2-pill is-emerald", `★ ${city.total_vp ?? 0} 分`),
          el("span", "v20d2-pill", `弃牌 +${city.discard_gain ?? 2}🪙`),
        );
        head.appendChild(stats);
        box.appendChild(head);

        // Resource Production & Trade Discounts
        const prod = city.production || {};
        const discounts = new Set(Array.isArray(city.trade_discounts) ? city.trade_discounts : []);
        const resStrip = el("div", "v20d2-sd-res-strip");
        SD_RES_ORDER.forEach((r) => {
          const meta = resMeta[r] || SD_RES_FALLBACK[r];
          const hasDisc = discounts.has(r);
          const chip = el(
            "span",
            `v20d2-sd-res-chip${hasDisc ? " is-discounted" : ""}`,
            `${meta.icon}${meta.name} ${prod[r] ?? 0}${hasDisc ? " (1🪙)" : ""}`,
          );
          resStrip.appendChild(chip);
        });
        box.appendChild(resStrip);

        // Built Cards Count by Color & Owned Progress Tokens
        const colStrip = el("div", "v20d2-sd-color-strip");
        const counts = city.card_counts_by_color || {};
        SD_COLOR_ORDER.forEach((c) => {
          const dot = el("span", "v20d2-sd-col-dot", `${SD_COLOR_SHORT[c]} ${counts[c] ?? 0}`);
          dot.dataset.color = c;
          colStrip.appendChild(dot);
        });
        (city.progress_tokens || []).forEach((tok) => {
          const ch = el("span", "v20d2-sd-prog-chip", `${tok.icon}${tok.name}`);
          ch.title = tok.desc || "";
          colStrip.appendChild(ch);
        });
        box.appendChild(colStrip);

        // 3 Starlight Wonders Cards
        const wGrid = el("div", "v20d2-sd-wonders-grid");
        (city.wonders || []).forEach((w) => {
          const canQuickBuild = Boolean(
            isHumanSide && canDraft && selectedSlot && !w.built && w.can_build && !busy,
          );
          const tag = canQuickBuild ? "button" : "div";
          const wEl = el(
            tag,
            `v20d2-sd-wonder${w.built ? " is-built" : ""}${canQuickBuild ? " v20d2-sd-wonder-btn" : ""}`,
          );
          if (canQuickBuild) wEl.type = "button";

          wEl.append(
            el("span", "v20d2-sd-wonder-name", `${w.built ? "✦ " : "🏛 "}${w.name}`),
            el("span", "v20d2-sd-wonder-desc", w.desc || ""),
            el(
              "span",
              "v20d2-sd-wonder-cost",
              w.built
                ? `已建成（第 ${SD_ROMAN[w.built_age] || w.built_age || ""} 纪元）`
                : canQuickBuild
                  ? `点击垫牌建造 (🪙${w.build_cost})`
                  : `${formatSdCostReq(0, w.cost_resources, resMeta)} · 需🪙${w.build_cost}`,
            ),
          );
          if (canQuickBuild) {
            wEl.addEventListener("click", () => {
              getSfx().chime?.();
              sendAction(
                { action: "build_wonder", slot_id: selectedSlot.slot_id, wonder_id: w.wonder_id },
                "建造奇观失败",
              );
            });
          }
          wGrid.appendChild(wEl);
        });
        box.appendChild(wGrid);
        return box;
      };

      const citiesRow = el("div", "v20d2-sd-cities");
      citiesRow.append(buildCityCard(human, true), buildCityCard(bot, false));
      wrap.appendChild(citiesRow);

      // 5. Final VP Breakdown Panel on Finish
      if (g.finished) {
        const vpPanel = el("section", "v20d2-panel");
        const vpHead = el("div", "v20d2-panel-head");
        vpHead.append(
          el("span", "v20d2-panel-title", `终局文明结算 · ${SD_WIN_TYPE_LABEL[g.win_type] || "对决结束"}`),
          el("span", "v20d2-pill is-gold", `玩家 ${human.total_vp ?? 0} 分 vs ${getBotName()} ${bot.total_vp ?? 0} 分`),
        );
        vpPanel.appendChild(vpHead);

        const hbd = human.vp_breakdown || {};
        const bbd = bot.vp_breakdown || {};
        const vpGrid = el("div", "v20d2-sd-vp-table");
        [
          ["蓝牌市政", hbd.blue, bbd.blue],
          ["绿牌科技", hbd.green, bbd.green],
          ["黄牌公会", hbd.yellow, bbd.yellow],
          ["星光奇观", hbd.wonders, bbd.wonders],
          ["发展标记", hbd.progress, bbd.progress],
          ["军事轨分", hbd.military, bbd.military],
          ["国库金币", hbd.treasury, bbd.treasury],
          ["总胜利点", hbd.total, bbd.total],
        ].forEach(([lbl, hv, bv]) => {
          const item = el("div", "v20d2-sd-vp-item");
          item.append(
            el("span", "v20d2-yah-cat-desc", lbl),
            el("strong", "", `你 ${hv ?? 0} : ${bv ?? 0} 敌`),
          );
          vpGrid.appendChild(item);
        });
        vpPanel.appendChild(vpGrid);
        wrap.appendChild(vpPanel);
      }

      wrap.appendChild(buildEventsPanel(g.events, "双城编年史"));
      sh.body.replaceChildren(wrap);
    }

    /* ======================================================================
       Unified Lifecycle API
       ====================================================================== */

    function stopAllEffects() {
      if (resignTimer) {
        window.clearTimeout(resignTimer);
        resignTimer = 0;
      }
      if (yahTumbleTimer) {
        window.clearTimeout(yahTumbleTimer);
        yahTumbleTimer = 0;
      }
      yahTumbleMask = [false, false, false, false, false];
    }

    function resetTransientOnly() {
      hanaTurnSig = "";
      hanaAction = "";
      hanaSelected = [];
      hanaPairA = [];
      hanaPairB = [];
      hanaCompBucket = "a";
      hanaRecapOpen = false;

      yahRollSig = "";
      yahLocalHold = [false, false, false, false, false];
      yahTumbleMask = [false, false, false, false, false];

      sdTurnSig = "";
      sdSelectedSlotId = "";
      sdWonderOpen = false;

      V20_DUEL2_GAMES.forEach((k) => {
        resignArmed[k] = false;
        renderKeys[k] = "";
      });
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      resetTransientOnly();
      V20_DUEL2_GAMES.forEach((k) => {
        rulesOpen[k] = false;
      });
      shell = null;
    }

    function redrawActiveCanvas() {
      // Pure DOM/SVG tabletop bundle — invalidate keys on theme switch for crisp redraw
      const room = host?.getRoom?.();
      const t = room?.game_type;
      if (t && V20_DUEL2_GAMES.includes(t)) {
        invalidate(t);
        render(room);
      }
    }

    function render(roomArg) {
      const room = roomArg && typeof roomArg === "object" ? roomArg : host?.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_DUEL2_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === "v20_duel2") {
          stage.replaceChildren();
          delete stage.dataset.v20Owner;
          delete stage.dataset.v20Game;
          shell = null;
        }
        return;
      }

      if (!stage) return;
      stage.hidden = false;
      const sh = ensureShell(stage, t);

      if (t === "hanamikoji") renderHanamikoji(sh, room);
      else if (t === "yahtzee") renderYahtzee(sh, room);
      else if (t === "starlight_duel") renderStarlightDuel(sh, room);
    }

    return {
      render,
      redrawActiveCanvas,
      resetLocalState,
      resetTransient: resetLocalState,
      stopAllEffects,
      getStartPayload,
    };
  }

  window.GameCompanionV20_DUEL2 = {
    createModule,
    create: createModule,
  };
})();
