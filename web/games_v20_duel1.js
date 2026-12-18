(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.20.0 — Duel Tabletop Bundle 1 (LXX–LXXII)
     1. 拉密 (rummikub)      — 106-Tile Ivory Tabletop + Rearrangement Workbench
     2. 斋浦尔 (jaipur)      — Starlight Bazaar + Token Stacks + Adaptive Action Bar
     3. 失落的城市 (lost_cities) — 5-Column Ancient Star-Expedition Board
     Strict CSP: Pure createElement/createElementNS DOM, zero dynamic markup,
                 zero inline CSS mutations, zero external asset links.
     ======================================================================== */

  const V20_DUEL1_GAMES = ["rummikub", "jaipur", "lost_cities"];
  const SVG_NS = "http://www.w3.org/2000/svg";

  const GAME_META = {
    rummikub: {
      title: "拉密",
      kicker: "CONSTELLATION LXX · TEGULAE NUMERORUM",
      subtitle: "106 块数字砖 · 破冰 30 分与全场拆牌重组",
      desc: "以色列经典数字麻将：巧组 3–4 张同点异色刻子或 3+ 张同色连续顺子，首次纯手牌 ≥ 30 分破冰后即可自由拆解重组公共牌阵，率先清空手牌获胜！",
      kind: "multi",
      min: 2,
      max: 4,
      def: 2,
      counts: [2, 3, 4],
      rules: [
        ["牌组规则", "刻子为 3–4 张同点数、花色互异的数字牌；顺子为 3–13 张同花色连续递增牌（1–13 不可首尾循环）。百搭星牌（★）可替代任意缺口。"],
        ["30 分破冰", "首次出牌必须完全使用自己手牌组成 1 组或多组牌，总分 ≥ 30 分；破冰前不能触碰或拆改桌面已有牌组。"],
        ["拆牌重组", "破冰后每回合可直接打出新牌组、向桌面牌组补牌，或进入「自由拆组重组模式」任意拆分移动桌面牌与手牌，只要提交时桌面所有牌组均合法、不遗漏原有桌面牌且至少打出 1 张手牌。"],
        ["摸牌与胜负", "本回合无法出牌时点击「摸一张牌」；率先清空手牌者直接获胜，并按对手剩余手牌点数之和计正分（百搭罚 30 分）。牌池耗尽全员跳过则剩分最少者胜。"],
      ],
    },
    jaipur: {
      title: "斋浦尔",
      kicker: "CONSTELLATION LXXI · FORUM GEMMARUM",
      subtitle: "星市商贸博弈 · 骆驼换货与连售红利三局两胜",
      desc: "执掌七张手牌上限与星驼商队：从五张集市中精选珍稀货品、以驼换货或囤积三四五连售赢取高额暗置红利筹码，率先集齐两枚卓越之印称雄斋浦尔！",
      kind: "duel",
      min: 1,
      max: 2,
      def: 2,
      rules: [
        ["四选一行动", "每回合执行其一：① 拿取集市 1 张商品（手牌上限 7 张）；② 收走集市全部骆驼入商队；③ 市场交换 2–5 张商品（可用手牌与骆驼混合支付，不可交出与拿取同种商品，换后手牌 ≤ 7）；④ 出售同一种商品换取递减分值筹码。"],
        ["珍稀货物门槛", "钻石、黄金、白银每次至少出售 2 张；布匹、香料、皮革 1 张即可出售。单次出售 3 / 4 / 5+ 张可额外抽取 1 枚暗置红利筹码（分别 1–3 / 4–6 / 8–10 分）。"],
        ["骆驼之王与结算", "当任意 3 堆商品筹码售罄或牌堆耗尽无法补满 5 张集市时本轮立即结束。骆驼最多者获 +5 分奖励，本轮总分高者赢得 1 枚卓越之印，先获目标印章者夺冠！"],
      ],
    },
    lost_cities: {
      title: "失落的城市",
      kicker: "CONSTELLATION LXXII · URBES PERDITAE",
      subtitle: "五大遗迹探险 · 升序出牌与加倍投资豪赌",
      desc: "踏足沙漠金、深海蓝、雪峰白、雨林绿与火山红五大古星遗迹：每条开启的探险皆背负 -20 分启动成本，投资卡须先于数字牌打出并令得分翻倍，步步为营赢下三轮总分！",
      kind: "duel",
      min: 1,
      max: 2,
      def: 2,
      rules: [
        ["两步回合流程", "每回合严格分两步：① 选 1 张手牌，派出至己方对应颜色探险列（或弃置至中央同色弃牌堆）；② 从中央牌堆摸 1 张牌，或拾取任意非空弃牌堆顶牌（严禁立刻摸回本回合刚弃置的那一张）。"],
        ["严格升序与投资", "每条探险列必须严格升序出牌（2 → 10）。投资卡（🤝）只能在尚未打出数字牌前置于列首，1/2/3 张投资卡分别令该列最终得分 ×2 / ×3 / ×4！"],
        ["精准计分公式", "未开启（0 张）的探险列计 0 分；一旦派出 ≥ 1 张牌即计 (点数和 − 20) × (1 + 投资数)，单列达 8 张以上额外加 +20 分探险奖励。牌堆摸空当轮立即结算，累计所有轮次总分高者胜！"],
      ],
    },
  };

  /* ---------- Rummikub Constants & Exact Validator ---------- */

  const RMK_COLORS = ["red", "blue", "amber", "violet"];
  const RMK_COLOR_ORDER = { red: 0, blue: 1, amber: 2, violet: 3 };
  const RMK_COLOR_ZH = {
    red: "红",
    blue: "蓝",
    amber: "琥",
    violet: "紫",
    joker: "星",
  };
  const RMK_COLOR_FULL = {
    red: "红砖",
    blue: "蓝砖",
    amber: "琥珀",
    violet: "紫砖",
    joker: "星穹百搭",
  };

  function evaluateRmkGroup(tiles) {
    const n = tiles.length;
    if (n < 3 || n > 4) {
      return { valid: false, reason: "刻子须为 3 或 4 张" };
    }
    const nonJokers = tiles.filter((t) => !t.is_joker);
    const jokers = tiles.filter((t) => t.is_joker);
    if (!nonJokers.length) {
      return { valid: false, reason: "至少须包含 1 张数字牌" };
    }
    const targetNum = nonJokers[0].number;
    const seenColors = new Set();
    for (let i = 0; i < nonJokers.length; i += 1) {
      const t = nonJokers[i];
      if (t.number !== targetNum) {
        return { valid: false, reason: "刻子点数须完全一致" };
      }
      if (seenColors.has(t.color)) {
        return { valid: false, reason: "刻子内花色不可重复" };
      }
      seenColors.add(t.color);
    }
    const orderedNon = nonJokers.slice().sort(
      (a, b) => (RMK_COLOR_ORDER[a.color] ?? 99) - (RMK_COLOR_ORDER[b.color] ?? 99),
    );
    const orderedJokers = jokers.slice().sort((a, b) => a.id.localeCompare(b.id));
    const missingColors = RMK_COLORS.filter((c) => !seenColors.has(c));
    const ordered = orderedNon.concat(orderedJokers);
    const assigned = orderedNon.map((t) => [t.color, t.number]);
    for (let i = 0; i < orderedJokers.length; i += 1) {
      assigned.push([missingColors[i], targetNum]);
    }
    return {
      valid: true,
      kind: "group",
      points: targetNum * n,
      ordered,
      assigned,
      reason: "",
    };
  }

  function evaluateRmkRun(tiles) {
    const n = tiles.length;
    if (n < 3 || n > 13) {
      return { valid: false, reason: "顺子须为 3 至 13 张" };
    }
    const nonJokers = tiles.filter((t) => !t.is_joker);
    const jokers = tiles.filter((t) => t.is_joker).sort((a, b) => a.id.localeCompare(b.id));
    if (!nonJokers.length) {
      return { valid: false, reason: "至少须包含 1 张数字牌" };
    }
    const runColor = nonJokers[0].color;
    const byNum = new Map();
    let minNum = 99;
    let maxNum = 0;
    for (let i = 0; i < nonJokers.length; i += 1) {
      const t = nonJokers[i];
      if (t.color !== runColor) {
        return { valid: false, reason: "顺子须为同花色" };
      }
      if (byNum.has(t.number)) {
        return { valid: false, reason: "顺子点数不可重复" };
      }
      byNum.set(t.number, t);
      if (t.number < minNum) minNum = t.number;
      if (t.number > maxNum) maxNum = t.number;
    }
    if (maxNum - minNum + 1 > n) {
      return { valid: false, reason: "顺子数字跨度过大" };
    }
    const bestStart = Math.min(13 - n + 1, minNum);
    const ordered = [];
    const assigned = [];
    let jIdx = 0;
    let points = 0;
    for (let val = bestStart; val < bestStart + n; val += 1) {
      points += val;
      if (byNum.has(val)) {
        ordered.push(byNum.get(val));
      } else {
        ordered.push(jokers[jIdx]);
        jIdx += 1;
      }
      assigned.push([runColor, val]);
    }
    return {
      valid: true,
      kind: "run",
      points,
      ordered,
      assigned,
      reason: "",
    };
  }

  function validateRmkMeld(tiles) {
    if (!Array.isArray(tiles) || tiles.length < 3) {
      return { valid: false, kind: null, points: 0, ordered: tiles || [], assigned: [], reason: "至少须 3 张牌" };
    }
    const seen = new Set();
    for (let i = 0; i < tiles.length; i += 1) {
      if (!tiles[i] || seen.has(tiles[i].id)) {
        return { valid: false, kind: null, points: 0, ordered: tiles, assigned: [], reason: "存在重复或无效牌" };
      }
      seen.add(tiles[i].id);
    }
    const gEv = evaluateRmkGroup(tiles);
    const rEv = evaluateRmkRun(tiles);
    if (gEv.valid && rEv.valid) {
      return rEv.points >= gEv.points ? rEv : gEv;
    }
    if (rEv.valid) return rEv;
    if (gEv.valid) return gEv;
    return {
      valid: false,
      kind: null,
      points: 0,
      ordered: tiles,
      assigned: [],
      reason: "非合法刻子或顺子",
    };
  }

  function sortRmkTiles(tiles, mode) {
    const arr = (tiles || []).slice();
    if (mode === "number") {
      return arr.sort((a, b) => {
        const aj = a.is_joker ? 1 : 0;
        const bj = b.is_joker ? 1 : 0;
        if (aj !== bj) return aj - bj;
        if (a.number !== b.number) return a.number - b.number;
        const ac = RMK_COLOR_ORDER[a.color] ?? 99;
        const bc = RMK_COLOR_ORDER[b.color] ?? 99;
        if (ac !== bc) return ac - bc;
        return String(a.id).localeCompare(String(b.id));
      });
    }
    return arr.sort((a, b) => {
      const aj = a.is_joker ? 1 : 0;
      const bj = b.is_joker ? 1 : 0;
      if (aj !== bj) return aj - bj;
      const ac = RMK_COLOR_ORDER[a.color] ?? 99;
      const bc = RMK_COLOR_ORDER[b.color] ?? 99;
      if (ac !== bc) return ac - bc;
      if (a.number !== b.number) return a.number - b.number;
      return String(a.id).localeCompare(String(b.id));
    });
  }

  /* ---------- Jaipur Constants ---------- */

  const JP_GOODS_ORDER = ["diamond", "gold", "silver", "cloth", "spice", "leather"];
  const JP_PRECIOUS = new Set(["diamond", "gold", "silver"]);
  const JP_CARD_ZH = {
    diamond: "钻石",
    gold: "黄金",
    silver: "白银",
    cloth: "布匹",
    spice: "香料",
    leather: "皮革",
    camel: "骆驼",
  };
  const JP_BONUS_INFO = [
    { tier: "3", label: "3 连售", range: "1–3 分" },
    { tier: "4", label: "4 连售", range: "4–6 分" },
    { tier: "5", label: "5+ 连售", range: "8–10 分" },
  ];

  /* ---------- Lost Cities Constants & Score Preview ---------- */

  const LC_DEFAULT_COLORS = ["yellow", "blue", "white", "green", "red"];
  const LC_COLOR_META = {
    yellow: { name: "沙漠金", short: "沙漠" },
    blue: { name: "深海蓝", short: "深海" },
    white: { name: "雪峰白", short: "雪峰" },
    green: { name: "雨林绿", short: "雨林" },
    red: { name: "火山红", short: "火山" },
  };

  function previewLcExpeditionScore(cards) {
    if (!cards || !cards.length) return 0;
    let wagers = 0;
    let sum = 0;
    for (let i = 0; i < cards.length; i += 1) {
      if (cards[i].is_wager) wagers += 1;
      else sum += Number(cards[i].value || 0);
    }
    const mult = 1 + wagers;
    const bonus = cards.length >= 8 ? 20 : 0;
    return (sum - 20) * mult + bonus;
  }

  /* ---------- Pure CSP-Safe DOM & Inline SVG Builders ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => {
        node.setAttribute(k, String(attrs[k]));
      });
    }
    return node;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function shortName(name, maxLen = 8) {
    const s = String(name || "").trim();
    if (!s) return "星客";
    return s.length > maxLen ? `${s.slice(0, maxLen - 1)}…` : s;
  }

  function createJaipurSvg(cardType, size = 24) {
    const svg = svgEl("svg", {
      viewBox: "0 0 24 24",
      width: size,
      height: size,
      class: "v20d1-svg-icon",
      "aria-hidden": "true",
    });
    if (cardType === "diamond") {
      svg.append(
        svgEl("polygon", {
          points: "12,2 21,9 12,22 3,9",
          fill: "currentColor",
          "fill-opacity": "0.24",
          stroke: "currentColor",
          "stroke-width": "1.7",
          "stroke-linejoin": "round",
        }),
        svgEl("polyline", {
          points: "3,9 21,9",
          fill: "none",
          stroke: "currentColor",
          "stroke-width": "1.4",
        }),
        svgEl("polyline", {
          points: "12,2 8,9 12,22 16,9 12,2",
          fill: "none",
          stroke: "currentColor",
          "stroke-width": "1.2",
        }),
      );
    } else if (cardType === "gold") {
      svg.append(
        svgEl("polygon", {
          points: "5,17 8,9 16,9 19,17",
          fill: "currentColor",
          "fill-opacity": "0.28",
          stroke: "currentColor",
          "stroke-width": "1.7",
          "stroke-linejoin": "round",
        }),
        svgEl("path", {
          d: "M12 3v3M7 5l1.5 2M17 5l-1.5 2",
          stroke: "currentColor",
          "stroke-width": "1.6",
          "stroke-linecap": "round",
        }),
      );
    } else if (cardType === "silver") {
      svg.append(
        svgEl("circle", {
          cx: "12",
          cy: "12",
          r: "8",
          fill: "currentColor",
          "fill-opacity": "0.22",
          stroke: "currentColor",
          "stroke-width": "1.7",
        }),
        svgEl("path", {
          d: "M14.5 7.5a5 5 0 1 0 0 9a3.8 3.8 0 1 1 0-9z",
          fill: "currentColor",
        }),
      );
    } else if (cardType === "cloth") {
      svg.append(
        svgEl("path", {
          d: "M4 7c3-2 6 2 9 0s5 2 7 0v10c-2 2-4-2-7 0s-6-2-9 0V7z",
          fill: "currentColor",
          "fill-opacity": "0.24",
          stroke: "currentColor",
          "stroke-width": "1.6",
          "stroke-linejoin": "round",
        }),
        svgEl("path", {
          d: "M4 12c3-2 6 2 9 0s5 2 7 0",
          fill: "none",
          stroke: "currentColor",
          "stroke-width": "1.3",
        }),
      );
    } else if (cardType === "spice") {
      svg.append(
        svgEl("path", {
          d: "M12 3l2.2 5.4L20 10.5l-4.5 3.6L17 20l-5-3.2L7 20l1.5-5.9L4 10.5l5.8-2.1L12 3z",
          fill: "currentColor",
          "fill-opacity": "0.26",
          stroke: "currentColor",
          "stroke-width": "1.5",
          "stroke-linejoin": "round",
        }),
      );
    } else if (cardType === "leather") {
      svg.append(
        svgEl("path", {
          d: "M7 4h10l2 4-2 4 2 5-3 3H8l-3-3 2-5-2-4 2-4z",
          fill: "currentColor",
          "fill-opacity": "0.25",
          stroke: "currentColor",
          "stroke-width": "1.6",
          "stroke-linejoin": "round",
        }),
        svgEl("circle", { cx: "12", cy: "12", r: "2", fill: "currentColor" }),
      );
    } else {
      // Camel silhouette crest
      svg.append(
        svgEl("path", {
          d: "M4 18v-5c0-2 1.5-3.5 3-3.5c1.5 0 2 1.8 3.2 1.8c1.2 0 1.8-2.8 3.5-2.8c1.5 0 2.5 1.5 3.2 2.5l1.6-2.8h2v2.2l-1.5 2.4V18h-2v-3.5H14V18h-2v-3.5H8.5V18H6.5v-3.5H5.5V18H4z",
          fill: "currentColor",
          "fill-opacity": "0.32",
          stroke: "currentColor",
          "stroke-width": "1.3",
          "stroke-linejoin": "round",
        }),
      );
    }
    return svg;
  }

  function createLostCitiesSvg(color, size = 14) {
    const svg = svgEl("svg", {
      viewBox: "0 0 24 24",
      width: size,
      height: size,
      class: "v20d1-svg-icon",
      "aria-hidden": "true",
    });
    if (color === "yellow") {
      // Sun / Desert pyramid
      svg.append(
        svgEl("polygon", {
          points: "3,19 12,5 21,19",
          fill: "currentColor",
          "fill-opacity": "0.28",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linejoin": "round",
        }),
      );
    } else if (color === "blue") {
      // Deep sea wave
      svg.append(
        svgEl("path", {
          d: "M3 14c2-3 4-3 6 0s4 3 6 0s4-3 6 0M3 19c2-3 4-3 6 0s4 3 6 0s4-3 6 0",
          fill: "none",
          stroke: "currentColor",
          "stroke-width": "2",
          "stroke-linecap": "round",
        }),
      );
    } else if (color === "white") {
      // Snow peak
      svg.append(
        svgEl("polygon", {
          points: "2,19 9,7 13,13 16,9 22,19",
          fill: "currentColor",
          "fill-opacity": "0.24",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linejoin": "round",
        }),
      );
    } else if (color === "green") {
      // Jungle leaf
      svg.append(
        svgEl("path", {
          d: "M5 19C5 10 11 4 20 4c0 9-6 15-15 15z",
          fill: "currentColor",
          "fill-opacity": "0.28",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linejoin": "round",
        }),
        svgEl("path", {
          d: "M5 19L15 9",
          stroke: "currentColor",
          "stroke-width": "1.5",
          "stroke-linecap": "round",
        }),
      );
    } else {
      // Volcano flame
      svg.append(
        svgEl("path", {
          d: "M12 3c3 4 6 7 6 11a6 6 0 1 1-12 0c0-3 2-5.5 3.5-7.5c0 2 1 3 2.5 3.5c-0.5-2.5 0-5 0-7z",
          fill: "currentColor",
          "fill-opacity": "0.30",
          stroke: "currentColor",
          "stroke-width": "1.7",
          "stroke-linejoin": "round",
        }),
      );
    }
    return svg;
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let celebratedKey = "";
    let shell = null;
    let rulesOpen = false;
    let resignConfirmGame = "";

    const activeTimers = new Set();
    let keyListenerBound = false;

    const lobbyOpts = {
      rummikub: { fill_ai: true, target_players: 2 },
      jaipur: { target_seals: 2 },
      lost_cities: { total_rounds: 3 },
    };

    const renderKeys = {
      rummikub: "",
      jaipur: "",
      lost_cities: "",
    };

    // --- 1. Rummikub local state ---
    let rmkSortMode = "color"; // "color" | "number"
    let rmkSelectedHandIds = []; // Normal mode hand selection
    let rmkStagedMelds = []; // Normal mode multi-meld 破冰 staging: string[][]
    let rmkWorkbench = false;
    let rmkNextSlotId = 1;
    let rmkDraftMelds = []; // { slotId, tileIds: string[], locked: boolean }
    let rmkTrayIds = []; // Table-origin tiles temporarily lifted off melds
    let rmkWbSelectedIds = []; // Selected tile IDs in workbench
    let rmkHintData = null; // { hint, summary }
    let rmkStateSig = "";

    // --- 2. Jaipur local state ---
    let jpSelectedMarket = []; // distinct market indices (non-camel)
    let jpSelectedHand = []; // distinct hand indices
    let jpGiveCamels = 0;
    let jpCamelFocus = false;
    let jpStateSig = "";
    let jpDismissedRound = 0;

    // --- 3. Lost Cities local state ---
    let lcSelectedCardId = "";
    let lcStateSig = "";
    let lcDismissedRound = 0;

    function getSfx() {
      const fx = host?.soundFX || host?.SoundFX;
      if (fx) return fx;
      if (typeof host?.playSfx === "function") {
        return {
          click: () => host.playSfx("click"),
          chime: () => host.playSfx("chime"),
          win: () => host.playSfx("win"),
        };
      }
      return {};
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function invalidateAll() {
      Object.keys(renderKeys).forEach((k) => {
        renderKeys[k] = "";
      });
    }

    function onGlobalKeyDown(event) {
      if (event.key !== "Escape") return;
      const room = host.getRoom?.();
      const t = room?.game_type;
      if (!V20_DUEL1_GAMES.includes(t)) return;
      let changed = false;
      if (rulesOpen) {
        rulesOpen = false;
        changed = true;
      } else if (resignConfirmGame) {
        resignConfirmGame = "";
        changed = true;
      } else if (t === "rummikub") {
        if (rmkWbSelectedIds.length) {
          rmkWbSelectedIds = [];
          changed = true;
        } else if (rmkSelectedHandIds.length) {
          rmkSelectedHandIds = [];
          changed = true;
        }
      } else if (t === "jaipur") {
        if (jpSelectedMarket.length || jpSelectedHand.length || jpGiveCamels || jpCamelFocus) {
          jpSelectedMarket = [];
          jpSelectedHand = [];
          jpGiveCamels = 0;
          jpCamelFocus = false;
          changed = true;
        }
      } else if (t === "lost_cities") {
        if (lcSelectedCardId) {
          lcSelectedCardId = "";
          changed = true;
        }
      }
      if (changed) {
        invalidate(t);
        render();
      }
    }

    function bindGlobalListeners() {
      if (keyListenerBound) return;
      window.addEventListener("keydown", onGlobalKeyDown);
      keyListenerBound = true;
    }

    function unbindGlobalListeners() {
      if (!keyListenerBound) return;
      window.removeEventListener("keydown", onGlobalKeyDown);
      keyListenerBound = false;
    }

    function stopAllEffects() {
      activeTimers.forEach((id) => window.clearTimeout(id));
      activeTimers.clear();
      unbindGlobalListeners();
    }

    function redrawActiveCanvas() {
      // Pure crisp DOM/SVG tabletop bundle — re-syncs cleanly if theme toggles.
      invalidateAll();
      render();
    }

    function getStartPayload(gameType) {
      if (!V20_DUEL1_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      return { ...opts, options: opts };
    }

    /* ---------- Network Helpers ---------- */

    async function sendV20Action(payload, errPrefix = "操作失败") {
      if (busy) return null;
      busy = true;
      const curType = host.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
      render();
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action(payload);
        } else {
          const token = host.getVisitorToken?.();
          if (!token) {
            host.showToast?.("尚未获取访客身份，请稍候重试");
            return null;
          }
          data = await host.request("POST", "v20/action", {
            visitor_token: token,
            ...payload,
          });
        }
        if (data?.room && host.getRoom?.() !== data.room) {
          host.setRoom?.(data.room);
          host.render?.();
        }
        return data;
      } catch (err) {
        host.showToast?.(err?.message || errPrefix);
        return null;
      } finally {
        busy = false;
        const t = host.getRoom?.()?.game_type;
        if (t) invalidate(t);
        render();
      }
    }

    async function startMatch(gameType) {
      if (busy) return;
      const token = host.getVisitorToken?.();
      if (!token) {
        host.showToast?.("尚未获取访客身份，请稍候重试");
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
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast?.(err?.message || "开启对局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function rematchMatch(gameType) {
      if (busy) return;
      const token = host.getVisitorToken?.();
      if (!token) return;
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        resignConfirmGame = "";
        jpDismissedRound = 0;
        lcDismissedRound = 0;
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast?.(err?.message || "再来一局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function claimSeatFromLobby(gameType) {
      if (busy) return;
      const room = host.getRoom?.();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host.showToast?.("请先在聊天窗口发送绑定令牌以确认身份");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken?.(),
        });
        getSfx().chime?.();
        host.showToast?.("已成功入座玩家席！");
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast?.(err?.message || "入座失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    function maybeCelebrate(room, g, viewerId) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.move_count || 0}:fin`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
      const won = Boolean(viewerId && (wids.includes(viewerId) || g.winner === viewerId));
      if (won) {
        host.celebrate?.("victory");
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
        stage.dataset.v20Owner === "v20_duel1" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        bindGlobalListeners();
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_duel1";
      stage.dataset.v20Game = gameType;
      rulesOpen = false;
      resignConfirmGame = "";
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20d1-root v20d1-game-${gameType}`);

      const header = el("header", "v20d1-header");
      const headerCopy = el("div", "v20d1-header-copy");
      headerCopy.append(
        el("span", "v20d1-kicker", meta.kicker),
        el("h2", "v20d1-title", meta.title),
        el("span", "v20d1-subtitle", meta.subtitle),
      );
      const headerRight = el("div", "v20d1-header-right");
      const headerPills = el("div", "v20d1-pills");
      const rulesBtn = el("button", "v20d1-btn v20d1-btn-sm", "📖 规则");
      rulesBtn.type = "button";
      rulesBtn.setAttribute("aria-expanded", "false");
      rulesBtn.addEventListener("click", () => {
        rulesOpen = !rulesOpen;
        getSfx().click?.();
        syncRulesDrawer(shell);
      });
      headerRight.append(headerPills, rulesBtn);
      header.append(headerCopy, headerRight);

      // Inline Rules Drawer
      const rulesDrawer = el("section", "v20d1-rules-drawer");
      rulesDrawer.hidden = true;
      const rHead = el("div", "v20d1-rules-head");
      rHead.append(el("span", "v20d1-rules-title", `✦ ${meta.title} · 规则速览`));
      const rClose = el("button", "v20d1-btn v20d1-btn-xs", "收起");
      rClose.type = "button";
      rClose.addEventListener("click", () => {
        rulesOpen = false;
        syncRulesDrawer(shell);
      });
      rHead.append(rClose);
      const rList = el("ul", "v20d1-rules-list");
      meta.rules.forEach(([label, text]) => {
        const li = el("li");
        li.append(el("strong", "", `${label}：`), document.createTextNode(text));
        rList.append(li);
      });
      rulesDrawer.append(rHead, rList);

      const lobby = el("section", "v20d1-lobby");
      const playWrap = el("div", "v20d1-play-wrap");

      const finishBanner = el("div", "v20d1-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v20d1-summary-bar");
      const summaryText = el("span", "v20d1-summary-text");
      const summaryActions = el("div", "v20d1-summary-actions");
      summaryBar.append(summaryText, summaryActions);

      const body = el("div", "v20d1-body");

      const eventsWrap = el("footer", "v20d1-events");
      eventsWrap.append(el("div", "v20d1-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20d1-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, rulesDrawer, lobby, playWrap);
      stage.append(root);

      shell = {
        gameType,
        root,
        headerPills,
        rulesBtn,
        rulesDrawer,
        lobby,
        playWrap,
        finishBanner,
        summaryText,
        summaryActions,
        body,
        eventsList,
      };
      bindGlobalListeners();
      return shell;
    }

    function syncRulesDrawer(sh) {
      if (!sh) return;
      sh.rulesDrawer.hidden = !rulesOpen;
      sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");
      sh.rulesBtn.className = `v20d1-btn v20d1-btn-sm${rulesOpen ? " is-active" : ""}`;
    }

    function renderEventsFooter(sh, events, emptyText) {
      sh.eventsList.replaceChildren();
      const list = Array.isArray(events) ? events.slice(-10).reverse() : [];
      if (!list.length) {
        sh.eventsList.append(el("div", "v20d1-muted", emptyText));
        return;
      }
      list.forEach((ev, idx) => {
        const txt = typeof ev === "string" ? ev : (ev?.text || "");
        if (!txt) return;
        sh.eventsList.append(
          el("div", `v20d1-event-row${idx === 0 ? " is-latest" : ""}`, txt),
        );
      });
    }

    function renderResignControl(sh, gameType, canResign) {
      sh.summaryActions.replaceChildren();
      if (!canResign) return;
      if (resignConfirmGame === gameType) {
        const confirmBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-danger", "确认认输");
        confirmBtn.type = "button";
        confirmBtn.disabled = busy;
        confirmBtn.addEventListener("click", async () => {
          resignConfirmGame = "";
          await sendV20Action({ action: "resign" }, "认输失败");
        });
        const cancelBtn = el("button", "v20d1-btn v20d1-btn-xs", "取消");
        cancelBtn.type = "button";
        cancelBtn.addEventListener("click", () => {
          resignConfirmGame = "";
          invalidate(gameType);
          render();
        });
        sh.summaryActions.append(confirmBtn, cancelBtn);
      } else {
        const resignBtn = el("button", "v20d1-btn v20d1-btn-xs", "认输");
        resignBtn.type = "button";
        resignBtn.disabled = busy;
        resignBtn.addEventListener("click", () => {
          resignConfirmGame = gameType;
          getSfx().click?.();
          invalidate(gameType);
          render();
        });
        sh.summaryActions.append(resignBtn);
      }
    }

    /* ---------- Shared Lobby Renderer ---------- */

    function lobbyVisitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room.is_player ? 1 : 0}:${room.player_confirmed ? 1 : 0}:${room.admin_room ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    function renderLobby(sh, room, gameType) {
      const meta = GAME_META[gameType];
      const opts = lobbyOpts[gameType];
      const visitors = Array.isArray(room.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);

      sh.lobby.hidden = false;
      sh.playWrap.hidden = true;
      sh.lobby.replaceChildren();

      if (meta.kind === "multi") {
        sh.headerPills.replaceChildren(
          el("span", "v20d1-pill is-gold", `${meta.min}–${meta.max} 人联机`),
          el("span", "v20d1-pill", "准备集结"),
        );
      } else {
        sh.headerPills.replaceChildren(
          el("span", "v20d1-pill is-gold", "1v1 星灵对决"),
          el("span", "v20d1-pill", "待开局"),
        );
      }

      const hero = el("div", "v20d1-lobby-hero");
      hero.append(
        el("div", "v20d1-sec-title", `✦ ${meta.title} · 星穹桌游席`),
        el("p", "v20d1-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      if (meta.kind === "multi") {
        const target = clamp(Number(opts.target_players || meta.def), meta.min, meta.max);
        opts.target_players = target;
        const aiCount = opts.fill_ai ? Math.max(0, target - seated.length) : 0;

        const seatsBox = el("div", "v20d1-card-box");
        const countText = opts.fill_ai
          ? `${seated.length} 位真人入座 · ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
          : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
        const seatsHead = el("div", "v20d1-sec-head");
        seatsHead.append(
          el("h3", "v20d1-sec-title", "席位一览"),
          el("span", "v20d1-sec-meta", countText),
        );
        const seatsRow = el("div", "v20d1-lobby-seats");
        seated.forEach((v, idx) => {
          const chip = el("span", `v20d1-seat-chip${idx === 0 ? " is-host" : ""}`);
          chip.append(
            el("span", "v20d1-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
            el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
          );
          seatsRow.append(chip);
        });
        for (let i = 0; i < aiCount; i += 1) {
          const chip = el("span", "v20d1-seat-chip is-ai");
          const botLbl = i === 0
            ? `${host.botDisplayName?.() || host.botName?.() || "星澜"} · AI`
            : `星穹 AI #${i + 1}`;
          chip.append(el("span", "v20d1-seat-avatar", "AI"), el("span", "", botLbl));
          seatsRow.append(chip);
        }
        if (!seated.length && !aiCount) {
          seatsRow.append(el("span", "v20d1-muted", "等待首位玩家入座…"));
        }
        seatsBox.append(seatsHead, seatsRow);
        sh.lobby.append(seatsBox);

        const controls = el("div", "v20d1-lobby-controls");
        const aiGroup = el("div", "v20d1-ctrl-group");
        aiGroup.append(el("span", "v20d1-ctrl-label", "AI 自动补位："));
        const aiBtn = el("button", `v20d1-btn v20d1-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
        aiBtn.type = "button";
        aiBtn.addEventListener("click", () => {
          opts.fill_ai = !opts.fill_ai;
          getSfx().click?.();
          invalidate(gameType);
          render();
        });
        aiGroup.append(aiBtn);

        const countGroup = el("div", "v20d1-ctrl-group");
        countGroup.append(el("span", "v20d1-ctrl-label", "目标人数："));
        const seg = el("div", "v20d1-seg");
        meta.counts.forEach((n) => {
          const btn = el("button", `v20d1-btn v20d1-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.target_players = n;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          seg.append(btn);
        });
        countGroup.append(seg);
        controls.append(aiGroup, countGroup);
        sh.lobby.append(controls);
      } else if (gameType === "jaipur") {
        const controls = el("div", "v20d1-lobby-controls");
        const sealGroup = el("div", "v20d1-ctrl-group");
        sealGroup.append(el("span", "v20d1-ctrl-label", "决胜赛制："));
        const seg = el("div", "v20d1-seg");
        [
          { val: 1, label: "一局定胜 (1印)" },
          { val: 2, label: "三局两胜 (2印·经典)" },
          { val: 3, label: "五局三胜 (3印)" },
        ].forEach((item) => {
          const btn = el("button", `v20d1-btn v20d1-btn-sm${opts.target_seals === item.val ? " is-active" : ""}`, item.label);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.target_seals = item.val;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          seg.append(btn);
        });
        sealGroup.append(seg);
        controls.append(sealGroup);
        sh.lobby.append(controls);
      } else if (gameType === "lost_cities") {
        const controls = el("div", "v20d1-lobby-controls");
        const roundGroup = el("div", "v20d1-ctrl-group");
        roundGroup.append(el("span", "v20d1-ctrl-label", "探险轮次："));
        const seg = el("div", "v20d1-seg");
        [
          { val: 1, label: "单轮速战 (1轮)" },
          { val: 3, label: "经典三轮 (3轮)" },
        ].forEach((item) => {
          const btn = el("button", `v20d1-btn v20d1-btn-sm${opts.total_rounds === item.val ? " is-active" : ""}`, item.label);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.total_rounds = item.val;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          seg.append(btn);
        });
        roundGroup.append(seg);
        controls.append(roundGroup);
        sh.lobby.append(controls);
      }

      const actions = el("div", "v20d1-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v20d1-btn v20d1-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = meta.kind !== "multi" || opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v20d1-btn v20d1-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || (room.is_player === false) || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (room.is_player === false) {
        actions.append(
          el(
            "span",
            "v20d1-muted",
            room.player_confirmed ? "入座玩家席后即可开启对局" : "请先在聊天窗口确认身份后再入座",
          ),
        );
      } else if (!enough) {
        actions.append(el("span", "v20d1-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions);
    }

    /* ======================================================================
       GAME 1: 拉密 RUMMIKUB
       ====================================================================== */

    function createRmkTileNode(tile, opts = {}) {
      const tag = opts.clickable ? "button" : "div";
      const cls = [
        "rmk-tile",
        tile.is_joker ? "tile-joker" : `tile-${tile.color}`,
        opts.small ? "is-table-sm" : "",
        opts.clickable ? "is-clickable" : "",
        opts.selected ? "is-selected" : "",
        opts.fromHand ? "is-from-hand" : "",
      ].filter(Boolean).join(" ");
      const node = el(tag, cls);
      if (opts.clickable) {
        node.type = "button";
        if (opts.disabled) node.disabled = true;
      }
      if (tile.is_joker) {
        node.append(
          el("span", "rmk-tile-num", "★"),
          el("span", "rmk-tile-suit", "百搭"),
        );
        if (opts.repColor && opts.repNum) {
          node.append(
            el("span", `rmk-tile-rep rep-${opts.repColor}`, `${RMK_COLOR_ZH[opts.repColor] || ""}${opts.repNum}`),
          );
        }
        node.title = opts.repColor && opts.repNum
          ? `百搭牌（当前代表 ${RMK_COLOR_ZH[opts.repColor]}${opts.repNum}）`
          : "星穹百搭牌（可替代任意数字砖）";
      } else {
        node.append(
          el("span", "rmk-tile-num", String(tile.number)),
          el("span", "rmk-tile-suit", RMK_COLOR_ZH[tile.color] || ""),
        );
        node.title = `${RMK_COLOR_FULL[tile.color] || tile.color} ${tile.number}`;
      }
      return node;
    }

    function openRmkWorkbench(g) {
      rmkWorkbench = true;
      rmkSelectedHandIds = [];
      rmkStagedMelds = [];
      rmkWbSelectedIds = [];
      rmkTrayIds = [];
      const tableMelds = Array.isArray(g.table_melds) ? g.table_melds : [];
      rmkDraftMelds = tableMelds.map((m) => ({
        slotId: rmkNextSlotId++,
        tileIds: (m.tiles || []).map((t) => t.id),
        locked: !g.my_has_melded,
      }));
      if (!rmkDraftMelds.length || !g.my_has_melded) {
        rmkDraftMelds.push({
          slotId: rmkNextSlotId++,
          tileIds: [],
          locked: false,
        });
      }
    }

    function loadHintIntoRmkWorkbench(g, hintPayload) {
      if (!hintPayload) return;
      const tableMelds = Array.isArray(g.table_melds) ? g.table_melds : [];
      rmkWorkbench = true;
      rmkSelectedHandIds = [];
      rmkStagedMelds = [];
      rmkWbSelectedIds = [];
      rmkTrayIds = [];
      if (hintPayload.action === "submit_table" && Array.isArray(hintPayload.table_melds)) {
        rmkDraftMelds = hintPayload.table_melds.map((ids) => ({
          slotId: rmkNextSlotId++,
          tileIds: ids.slice(),
          locked: false,
        }));
      } else if (hintPayload.action === "play_meld") {
        const extraMelds = Array.isArray(hintPayload.melds)
          ? hintPayload.melds
          : (Array.isArray(hintPayload.tile_ids) ? [hintPayload.tile_ids] : []);
        rmkDraftMelds = tableMelds.map((m) => ({
          slotId: rmkNextSlotId++,
          tileIds: (m.tiles || []).map((t) => t.id),
          locked: !g.my_has_melded,
        })).concat(extraMelds.map((ids) => ({
          slotId: rmkNextSlotId++,
          tileIds: ids.slice(),
          locked: false,
        })));
      }
    }

    function renderRummikub(sh, room) {
      const g = room.game;
      if (!g || room.status === "waiting") {
        const sig = `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.rummikub)}:${busy ? 1 : 0}`;
        if (renderKeys.rummikub === sig) return;
        renderKeys.rummikub = sig;
        renderLobby(sh, room, "rummikub");
        return;
      }

      const players = Array.isArray(g.players) ? g.players : [];
      const tableMelds = Array.isArray(g.table_melds) ? g.table_melds : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const minIce = Number(g.initial_meld_min_points || 30);
      const isMyTurn = Boolean(!g.finished && g.is_my_turn && room.is_player !== false);

      // Reset local transient selections & workbench whenever server game state advances
      const turnSig = `${room.room_id || ""}:${g.move_count || 0}:${g.current_turn_player_id || ""}:${myHand.length}:${tableMelds.length}:${g.finished ? 1 : 0}`;
      if (rmkStateSig !== turnSig) {
        rmkStateSig = turnSig;
        rmkSelectedHandIds = [];
        rmkStagedMelds = [];
        rmkWorkbench = false;
        rmkDraftMelds = [];
        rmkTrayIds = [];
        rmkWbSelectedIds = [];
        rmkHintData = null;
        resignConfirmGame = "";
      }

      const fullSig = [
        turnSig,
        room.status || "",
        room.is_player === false ? 0 : 1,
        g.viewer_id || "",
        g.my_seat_id || "",
        rmkSortMode,
        rmkWorkbench ? "wb" : "norm",
        rmkSelectedHandIds.join(","),
        rmkStagedMelds.map((m) => m.join("-")).join("|"),
        rmkDraftMelds.map((s) => `${s.slotId}:${s.tileIds.join("-")}`).join("|"),
        rmkTrayIds.join(","),
        rmkWbSelectedIds.join(","),
        rmkHintData ? rmkHintData.summary : "",
        resignConfirmGame,
        busy ? 1 : 0,
      ].join("::");

      if (renderKeys.rummikub === fullSig) return;
      renderKeys.rummikub = fullSig;

      sh.lobby.hidden = true;
      sh.playWrap.hidden = false;
      syncRulesDrawer(sh);
      maybeCelebrate(room, g, g.my_seat_id);

      // Header pills
      sh.headerPills.replaceChildren(
        el("span", "v20d1-pill is-gold", `牌池余 ${Number(g.pool_count || 0)} 张`),
        el("span", "v20d1-pill", `桌面 ${tableMelds.length} 组`),
        g.my_seat_id
          ? el(
              "span",
              `v20d1-pill ${g.my_has_melded ? "is-emerald" : "is-info"}`,
              g.my_has_melded ? "🔥 已破冰" : `❄ 未破冰 (≥${minIce}分)`,
            )
          : el("span", "v20d1-pill is-violet", "观战席"),
        g.finished
          ? el("span", "v20d1-pill is-cinnabar", "已终局")
          : el("span", `v20d1-pill ${isMyTurn ? "is-gold" : ""}`, isMyTurn ? "轮到你出牌" : "等待对手"),
      );

      // Finish Banner
      if (g.finished) {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
        const winners = players.filter((p) => wids.includes(p.id || p.seat_id));
        const headText = winners.length === 1
          ? `♛ ${winners[0].name} 赢得拉密胜利！`
          : (winners.length > 1 ? `♛ ${winners.map((w) => w.name).join("、")} 并列夺魁！` : "✦ 拉密对局收官！");
        const copy = el("div", "v20d1-finish-copy");
        copy.append(
          el("div", "v20d1-finish-headline", headText),
          el("div", "v20d1-finish-sub", g.status_text || ""),
        );
        const isPendingRematch = room.status === "rematch_pending";
        const rematchBtn = el("button", "v20d1-btn v20d1-btn-primary", isPendingRematch ? "已申请再来一局…" : "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || room.is_player === false || isPendingRematch;
        rematchBtn.addEventListener("click", () => rematchMatch("rummikub"));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || "等待行动…";
      renderResignControl(sh, "rummikub", Boolean(!g.finished && g.my_seat_id && room.is_player !== false));

      // Build tile lookup maps
      const tileMap = new Map();
      const tableOriginIds = new Set();
      const handOriginIds = new Set();
      tableMelds.forEach((m) => {
        (m.tiles || []).forEach((t) => {
          tileMap.set(t.id, t);
          tableOriginIds.add(t.id);
        });
      });
      myHand.forEach((t) => {
        tileMap.set(t.id, t);
        handOriginIds.add(t.id);
      });

      sh.body.replaceChildren();

      // 1. Seats Strip
      const seatsGrid = el("div", "rmk-seats-grid");
      players.forEach((p) => {
        const pid = p.id || p.seat_id;
        const isMe = Boolean(g.my_seat_id && pid === g.my_seat_id);
        const card = el("div", `rmk-seat-card${p.is_turn ? " is-turn" : ""}${isMe ? " is-me" : ""}`);
        const top = el("div", "rmk-seat-top");
        top.append(
          el("span", "rmk-seat-name", `${isMe ? "★ " : ""}${shortName(p.name, 9)}${p.is_ai ? " · AI" : ""}`),
          el("span", "rmk-mini-badge", `${Number(p.hand_count || 0)} 张`),
        );
        const badges = el("div", "rmk-seat-badges");
        badges.append(
          el(
            "span",
            `rmk-mini-badge ${p.has_melded ? "is-melded" : "is-ice"}`,
            p.has_melded ? "已破冰" : "未破冰",
          ),
        );
        if (p.is_turn && !g.finished) {
          badges.append(el("span", "rmk-mini-badge is-turn-tag", "行动中"));
        }
        if (g.finished) {
          const sc = Number(p.score || 0);
          badges.append(el("span", "rmk-mini-badge is-turn-tag", `${sc >= 0 ? "+" : ""}${sc} 分`));
        }
        card.append(top, badges);
        if (p.last_action) {
          card.append(el("div", "rmk-seat-last", p.last_action));
        }
        seatsGrid.append(card);
      });
      sh.body.append(seatsGrid);

      // 2. Hint Banner (if auto_hint was requested this turn)
      if (rmkHintData && isMyTurn) {
        const hBox = el("div", "rmk-hint-banner");
        hBox.append(el("span", "", `💡 星灵参谋：${rmkHintData.summary || "已生成建议方案"}`));
        const hBtns = el("div", "rmk-action-group");
        const act = rmkHintData.hint?.action;
        if (act === "submit_table" || act === "play_meld") {
          const loadBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-brass", "载入工作台预览");
          loadBtn.type = "button";
          loadBtn.addEventListener("click", () => {
            loadHintIntoRmkWorkbench(g, rmkHintData.hint);
            getSfx().click?.();
            invalidate("rummikub");
            render();
          });
          const execBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-emerald", "一键采纳出牌");
          execBtn.type = "button";
          execBtn.disabled = busy;
          execBtn.addEventListener("click", async () => {
            const payload = rmkHintData.hint;
            rmkHintData = null;
            await sendV20Action(payload, "执行提示方案失败");
          });
          hBtns.append(loadBtn, execBtn);
        }
        const closeHint = el("button", "v20d1-btn v20d1-btn-xs", "关闭");
        closeHint.type = "button";
        closeHint.addEventListener("click", () => {
          rmkHintData = null;
          invalidate("rummikub");
          render();
        });
        hBtns.append(closeHint);
        hBox.append(hBtns);
        sh.body.append(hBox);
      }

      // 3. Shared Table Melds Workspace (Normal vs Workbench Mode)
      const felt = el("section", `rmk-table-felt${rmkWorkbench ? " is-workbench" : ""}`);
      const feltHead = el("div", "v20d1-sec-head");
      feltHead.append(
        el(
          "h3",
          "v20d1-sec-title",
          rmkWorkbench ? "✦ 自由拆组重组工作台" : "✦ 公共牌阵 · TABLE MELDS",
        ),
        el(
          "span",
          "v20d1-sec-meta",
          rmkWorkbench
            ? (g.my_has_melded
              ? "点击牌面选中 → 点击目标牌组「移入此组」或「建新牌组」，全部合法即可提交"
              : `破冰前原有桌面牌组锁定；可在此同时组建多组纯手牌凑足 ≥ ${minIce} 分`)
            : (isMyTurn && g.my_has_melded && rmkSelectedHandIds.length
              ? "高亮绿色牌组可直接点击补入选中手牌"
              : `共 ${tableMelds.length} 组公共牌`),
        ),
      );
      felt.append(feltHead);

      if (rmkWorkbench && isMyTurn) {
        // Compute Workbench live validation
        const nonEmptySlots = rmkDraftMelds.filter((s) => s.tileIds.length > 0);
        const evalBySlot = new Map();
        let validSlotsCount = 0;
        let placedHandCount = 0;
        let newHandPoints = 0;
        const placedIds = new Set();

        rmkDraftMelds.forEach((slot) => {
          slot.tileIds.forEach((id) => {
            placedIds.add(id);
            if (handOriginIds.has(id)) placedHandCount += 1;
          });
          if (slot.tileIds.length > 0) {
            const tiles = slot.tileIds.map((id) => tileMap.get(id)).filter(Boolean);
            const ev = validateRmkMeld(tiles);
            evalBySlot.set(slot.slotId, ev);
            if (ev.valid) {
              validSlotsCount += 1;
              if (!slot.locked) {
                newHandPoints += ev.points;
              }
            }
          }
        });

        const allNonEmptyValid = nonEmptySlots.length > 0 && validSlotsCount === nonEmptySlots.length;
        const noMissingTable = rmkTrayIds.length === 0;
        const meetsIce = g.my_has_melded || newHandPoints >= minIce;
        const canSubmitWb = allNonEmptyValid && noMissingTable && placedHandCount >= 1 && meetsIce;

        // Workbench Summary & Control Bar
        const wbBar = el("div", "rmk-workbench-bar");
        const wbStats = el("div", "rmk-workbench-stats");
        wbStats.append(
          el("span", `v20d1-pill ${placedHandCount >= 1 ? "is-emerald" : "is-cinnabar"}`, `已出牌 ${placedHandCount} 张`),
          el("span", `v20d1-pill ${allNonEmptyValid ? "is-emerald" : "is-cinnabar"}`, `合法牌组 ${validSlotsCount}/${nonEmptySlots.length}`),
          el("span", `v20d1-pill ${noMissingTable ? "is-emerald" : "is-cinnabar"}`, `待归位桌面牌 ${rmkTrayIds.length}`),
        );
        if (!g.my_has_melded) {
          wbStats.append(
            el("span", `v20d1-pill ${meetsIce ? "is-emerald" : "is-gold"}`, `破冰分 ${newHandPoints}/${minIce}`),
          );
        }

        const wbActions = el("div", "rmk-action-group");
        const newSlotBtn = el(
          "button",
          "v20d1-btn v20d1-btn-sm v20d1-btn-brass",
          rmkWbSelectedIds.length ? `＋ 选中(${rmkWbSelectedIds.length})建新组` : "＋ 新建空牌组",
        );
        newSlotBtn.type = "button";
        newSlotBtn.addEventListener("click", () => {
          const moved = rmkWbSelectedIds.slice();
          if (moved.length) {
            const movedSet = new Set(moved);
            rmkDraftMelds.forEach((s) => {
              if (!s.locked) s.tileIds = s.tileIds.filter((id) => !movedSet.has(id));
            });
            rmkTrayIds = rmkTrayIds.filter((id) => !movedSet.has(id));
            rmkWbSelectedIds = [];
          }
          rmkDraftMelds.push({ slotId: rmkNextSlotId++, tileIds: moved, locked: false });
          getSfx().click?.();
          invalidate("rummikub");
          render();
        });

        if (rmkWbSelectedIds.length) {
          const removeFromSlotsBtn = el("button", "v20d1-btn v20d1-btn-sm", `↩ 取出选中(${rmkWbSelectedIds.length})`);
          removeFromSlotsBtn.type = "button";
          removeFromSlotsBtn.addEventListener("click", () => {
            const movedSet = new Set(rmkWbSelectedIds);
            rmkDraftMelds.forEach((s) => {
              if (!s.locked) s.tileIds = s.tileIds.filter((id) => !movedSet.has(id));
            });
            rmkWbSelectedIds.forEach((id) => {
              if (tableOriginIds.has(id) && !rmkTrayIds.includes(id)) {
                rmkTrayIds.push(id);
              }
            });
            rmkWbSelectedIds = [];
            getSfx().click?.();
            invalidate("rummikub");
            render();
          });
          wbActions.append(removeFromSlotsBtn);
        }

        const resetWbBtn = el("button", "v20d1-btn v20d1-btn-sm", "撤销本轮修改");
        resetWbBtn.type = "button";
        resetWbBtn.addEventListener("click", () => {
          openRmkWorkbench(g);
          getSfx().click?.();
          invalidate("rummikub");
          render();
        });

        const exitWbBtn = el("button", "v20d1-btn v20d1-btn-sm", "退出重组");
        exitWbBtn.type = "button";
        exitWbBtn.addEventListener("click", () => {
          rmkWorkbench = false;
          rmkDraftMelds = [];
          rmkTrayIds = [];
          rmkWbSelectedIds = [];
          getSfx().click?.();
          invalidate("rummikub");
          render();
        });

        const submitWbBtn = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-primary", "提交桌面");
        submitWbBtn.type = "button";
        submitWbBtn.disabled = busy || !canSubmitWb;
        submitWbBtn.addEventListener("click", async () => {
          const payloadMelds = rmkDraftMelds
            .filter((s) => s.tileIds.length > 0)
            .map((s) => s.tileIds.slice());
          await sendV20Action({ action: "submit_table", table_melds: payloadMelds }, "提交桌面重组失败");
        });

        wbActions.append(newSlotBtn, resetWbBtn, exitWbBtn, submitWbBtn);
        wbBar.append(wbStats, wbActions);
        felt.append(wbBar);

        // Unplaced table-origin tiles tray (prevents losing any table tile!)
        if (rmkTrayIds.length > 0) {
          const trayBox = el("div", "rmk-tray-box");
          trayBox.append(
            el("div", "v20d1-sec-title", `⚠ 待归位桌面牌（${rmkTrayIds.length} 张 · 提交前必须全部放回合法牌组）`),
          );
          const trayRow = el("div", "rmk-meld-tiles");
          rmkTrayIds.forEach((tid) => {
            const tile = tileMap.get(tid);
            if (!tile) return;
            const isSel = rmkWbSelectedIds.includes(tid);
            const tNode = createRmkTileNode(tile, { clickable: true, selected: isSel, small: true });
            tNode.addEventListener("click", () => {
              if (isSel) rmkWbSelectedIds = rmkWbSelectedIds.filter((x) => x !== tid);
              else rmkWbSelectedIds = rmkWbSelectedIds.concat(tid);
              getSfx().click?.();
              invalidate("rummikub");
              render();
            });
            trayRow.append(tNode);
          });
          trayBox.append(trayRow);
          felt.append(trayBox);
        }

        // Workbench Meld Slots
        const slotsWrap = el("div", "rmk-melds-wrap");
        rmkDraftMelds.forEach((slot, sIdx) => {
          const ev = evalBySlot.get(slot.slotId);
          const slotCls = [
            "rmk-meld-slot",
            slot.locked ? "is-locked" : "",
            slot.tileIds.length > 0 ? (ev?.valid ? "is-valid" : "is-invalid") : "",
          ].filter(Boolean).join(" ");
          const slotEl = el("div", slotCls);
          const sHead = el("div", "rmk-meld-head");
          sHead.append(el("span", "rmk-meld-meta", `牌组 #${sIdx + 1}${slot.locked ? " · 破冰前锁定" : ""}`));

          if (slot.tileIds.length === 0) {
            sHead.append(el("span", "rmk-meld-meta", "空槽位"));
          } else if (ev?.valid) {
            const kindZh = ev.kind === "run" ? "顺子" : "刻子";
            sHead.append(el("span", "rmk-meld-badge is-ok", `✓ ${kindZh} · ${ev.points}分`));
          } else {
            sHead.append(el("span", "rmk-meld-badge is-bad", `✕ ${ev?.reason || "不合法"}`));
          }

          // Slot tiles (display ordered when valid, raw order otherwise)
          const tRow = el("div", "rmk-meld-tiles");
          const displayTiles = ev?.valid
            ? ev.ordered
            : slot.tileIds.map((id) => tileMap.get(id)).filter(Boolean);
          displayTiles.forEach((tile, tIdx) => {
            const rep = ev?.valid && tile.is_joker ? ev.assigned[tIdx] : null;
            const isSel = rmkWbSelectedIds.includes(tile.id);
            const tNode = createRmkTileNode(tile, {
              small: true,
              clickable: !slot.locked,
              selected: isSel,
              fromHand: handOriginIds.has(tile.id),
              repColor: rep ? rep[0] : "",
              repNum: rep ? rep[1] : 0,
            });
            if (!slot.locked) {
              tNode.addEventListener("click", () => {
                if (isSel) rmkWbSelectedIds = rmkWbSelectedIds.filter((x) => x !== tile.id);
                else rmkWbSelectedIds = rmkWbSelectedIds.concat(tile.id);
                getSfx().click?.();
                invalidate("rummikub");
                render();
              });
            }
            tRow.append(tNode);
          });

          if (!displayTiles.length) {
            tRow.append(el("span", "v20d1-muted", "选中牌后点下方「移入此组」"));
          }

          slotEl.append(sHead, tRow);

          // Slot interactive actions (when unlocked)
          if (!slot.locked) {
            const sActs = el("div", "rmk-meld-actions");
            if (rmkWbSelectedIds.length > 0) {
              const dropBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-emerald", `+ 移入此组(${rmkWbSelectedIds.length})`);
              dropBtn.type = "button";
              dropBtn.addEventListener("click", () => {
                const moved = rmkWbSelectedIds.slice();
                const movedSet = new Set(moved);
                rmkDraftMelds.forEach((other) => {
                  if (!other.locked) other.tileIds = other.tileIds.filter((id) => !movedSet.has(id));
                });
                rmkTrayIds = rmkTrayIds.filter((id) => !movedSet.has(id));
                slot.tileIds = slot.tileIds.concat(moved);
                rmkWbSelectedIds = [];
                getSfx().click?.();
                invalidate("rummikub");
                render();
              });
              sActs.append(dropBtn);
            }

            // Split button when exactly 1 tile inside THIS slot is selected and slot has >= 2 tiles
            const selInThis = displayTiles
              .map((t, idx) => ({ id: t.id, idx }))
              .filter((item) => rmkWbSelectedIds.includes(item.id));
            if (selInThis.length === 1 && displayTiles.length >= 2) {
              const splitPos = selInThis[0].idx === 0 ? 1 : selInThis[0].idx;
              const splitBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-brass", "✂ 由此拆分");
              splitBtn.type = "button";
              splitBtn.addEventListener("click", () => {
                const orderedIds = displayTiles.map((t) => t.id);
                const leftIds = orderedIds.slice(0, splitPos);
                const rightIds = orderedIds.slice(splitPos);
                slot.tileIds = leftIds;
                rmkDraftMelds.splice(sIdx + 1, 0, {
                  slotId: rmkNextSlotId++,
                  tileIds: rightIds,
                  locked: false,
                });
                rmkWbSelectedIds = [];
                getSfx().click?.();
                invalidate("rummikub");
                render();
              });
              sActs.append(splitBtn);
            }

            if (slot.tileIds.length === 0 && rmkDraftMelds.length > 1) {
              const delBtn = el("button", "v20d1-btn v20d1-btn-xs", "删除空槽");
              delBtn.type = "button";
              delBtn.addEventListener("click", () => {
                rmkDraftMelds = rmkDraftMelds.filter((s) => s.slotId !== slot.slotId);
                invalidate("rummikub");
                render();
              });
              sActs.append(delBtn);
            }

            if (sActs.childNodes.length) slotEl.append(sActs);
          }

          slotsWrap.append(slotEl);
        });
        felt.append(slotsWrap);
      } else {
        // Normal Table Melds View
        if (!tableMelds.length) {
          felt.append(el("div", "rmk-empty-table", "桌面尚无牌组 · 首位凑足 ≥ 30 分纯手牌的玩家将率先破冰！"));
        } else {
          const meldsWrap = el("div", "rmk-melds-wrap");
          const selTiles = rmkSelectedHandIds.map((id) => tileMap.get(id)).filter(Boolean);
          tableMelds.forEach((m, idx) => {
            const mTiles = Array.isArray(m.tiles) ? m.tiles : [];
            const canExtend = Boolean(
              isMyTurn &&
              g.my_has_melded &&
              selTiles.length > 0 &&
              validateRmkMeld(mTiles.concat(selTiles)).valid,
            );
            const slot = el("div", `rmk-meld-slot${canExtend ? " is-extendable" : ""}`);
            const mHead = el("div", "rmk-meld-head");
            const kindZh = m.kind === "run" ? "顺子" : "刻子";
            mHead.append(
              el("span", "rmk-meld-meta", `#${idx + 1} · ${kindZh} · ${Number(m.points || 0)}分`),
            );
            if (canExtend) {
              const extBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-emerald", `+ 补入(${selTiles.length})`);
              extBtn.type = "button";
              extBtn.disabled = busy;
              extBtn.addEventListener("click", async (ev) => {
                ev.stopPropagation();
                await sendV20Action(
                  { action: "add_to_meld", meld_index: idx, tile_ids: rmkSelectedHandIds.slice() },
                  "补牌失败",
                );
              });
              mHead.append(extBtn);
            }
            const tRow = el("div", "rmk-meld-tiles");
            mTiles.forEach((tile) => {
              tRow.append(
                createRmkTileNode(tile, {
                  small: true,
                  repColor: tile.represents_color || "",
                  repNum: tile.represents_number || 0,
                }),
              );
            });
            slot.append(mHead, tRow);
            if (canExtend) {
              slot.addEventListener("click", async () => {
                if (busy) return;
                await sendV20Action(
                  { action: "add_to_meld", meld_index: idx, tile_ids: rmkSelectedHandIds.slice() },
                  "补牌失败",
                );
              });
            }
            meldsWrap.append(slot);
          });
          felt.append(meldsWrap);
        }
      }
      sh.body.append(felt);

      // 4. Multi-meld 破冰 staging area (in Normal Mode when player has staged melds)
      if (!rmkWorkbench && rmkStagedMelds.length > 0 && isMyTurn) {
        const stagedBox = el("div", "rmk-staged-wrap");
        let stagedPts = 0;
        const stagedList = el("div", "rmk-melds-wrap");
        rmkStagedMelds.forEach((ids, idx) => {
          const mTiles = ids.map((id) => tileMap.get(id)).filter(Boolean);
          const ev = validateRmkMeld(mTiles);
          stagedPts += ev.points || 0;
          const mSlot = el("div", "rmk-meld-slot is-valid");
          const mh = el("div", "rmk-meld-head");
          mh.append(el("span", "rmk-meld-badge is-ok", `暂存 #${idx + 1} · ${ev.points}分`));
          const rmBtn = el("button", "v20d1-btn v20d1-btn-xs", "退回");
          rmBtn.type = "button";
          rmBtn.addEventListener("click", () => {
            rmkStagedMelds.splice(idx, 1);
            getSfx().click?.();
            invalidate("rummikub");
            render();
          });
          mh.append(rmBtn);
          const tr = el("div", "rmk-meld-tiles");
          (ev.ordered || mTiles).forEach((t) => tr.append(createRmkTileNode(t, { small: true })));
          mSlot.append(mh, tr);
          stagedList.append(mSlot);
        });
        const sHead = el("div", "v20d1-sec-head");
        sHead.append(
          el("span", "v20d1-sec-title", `✦ 破冰暂存牌组 · 累计 ${stagedPts} / ${minIce} 分`),
        );
        const sBtns = el("div", "rmk-action-group");
        const submitStaged = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-primary", `提交破冰 (${stagedPts}分)`);
        submitStaged.type = "button";
        submitStaged.disabled = busy || (!g.my_has_melded && stagedPts < minIce);
        submitStaged.addEventListener("click", async () => {
          const melds = rmkStagedMelds.map((m) => m.slice());
          await sendV20Action({ action: "play_meld", melds }, "破冰出牌失败");
        });
        const clearStaged = el("button", "v20d1-btn v20d1-btn-sm", "清空暂存");
        clearStaged.type = "button";
        clearStaged.addEventListener("click", () => {
          rmkStagedMelds = [];
          invalidate("rummikub");
          render();
        });
        sBtns.append(submitStaged, clearStaged);
        sHead.append(sBtns);
        stagedBox.append(sHead, stagedList);
        sh.body.append(stagedBox);
      }

      // 5. Player Tile Rack (or Revealed Hands on Finish)
      if (g.finished) {
        const revBox = el("div", "v20d1-card-box");
        revBox.append(el("h3", "v20d1-sec-title", "✦ 终局全员剩余手牌与计分"));
        const revGrid = el("div", "rmk-revealed-hands");
        players.forEach((p) => {
          const col = el("div", "rmk-seat-card");
          const sc = Number(p.score || 0);
          col.append(
            el("div", "rmk-seat-name", `${p.name}（${sc >= 0 ? "+" : ""}${sc} 分 · 罚分 ${Number(p.remaining_penalty || 0)}）`),
          );
          const row = el("div", "rmk-meld-tiles");
          const hList = Array.isArray(p.hand) ? sortRmkTiles(p.hand, rmkSortMode) : [];
          if (!hList.length) {
            row.append(el("span", "rmk-meld-badge is-ok", "已清空手牌！"));
          } else {
            hList.forEach((t) => row.append(createRmkTileNode(t, { small: true })));
          }
          col.append(row);
          revGrid.append(col);
        });
        revBox.append(revGrid);
        sh.body.append(revBox);
      } else if (g.my_seat_id) {
        const rackBox = el("section", "rmk-rack-box");
        const placedInWb = new Set();
        if (rmkWorkbench) {
          rmkDraftMelds.forEach((s) => s.tileIds.forEach((id) => placedInWb.add(id)));
        }
        const stagedSet = new Set();
        if (!rmkWorkbench) {
          rmkStagedMelds.forEach((m) => m.forEach((id) => stagedSet.add(id)));
        }

        const visibleHand = sortRmkTiles(
          myHand.filter((t) => !placedInWb.has(t.id) && !stagedSet.has(t.id)),
          rmkSortMode,
        );

        const rackHead = el("div", "v20d1-sec-head");
        rackHead.append(
          el("h3", "v20d1-sec-title", `✦ 我的牌架（${visibleHand.length} 张）`),
        );
        const sortSeg = el("div", "v20d1-seg");
        const byColorBtn = el("button", `v20d1-btn v20d1-btn-xs${rmkSortMode === "color" ? " is-active" : ""}`, "按花色");
        byColorBtn.type = "button";
        byColorBtn.addEventListener("click", () => {
          rmkSortMode = "color";
          getSfx().click?.();
          invalidate("rummikub");
          render();
        });
        const byNumBtn = el("button", `v20d1-btn v20d1-btn-xs${rmkSortMode === "number" ? " is-active" : ""}`, "按点数");
        byNumBtn.type = "button";
        byNumBtn.addEventListener("click", () => {
          rmkSortMode = "number";
          getSfx().click?.();
          invalidate("rummikub");
          render();
        });
        sortSeg.append(byColorBtn, byNumBtn);
        rackHead.append(sortSeg);
        rackBox.append(rackHead);

        const tilesRow = el("div", "rmk-rack-tiles");
        if (!visibleHand.length) {
          tilesRow.append(el("span", "v20d1-muted", rmkWorkbench ? "所有手牌均已放入桌面牌组！" : "手牌为空"));
        } else {
          visibleHand.forEach((tile) => {
            const isSel = rmkWorkbench
              ? rmkWbSelectedIds.includes(tile.id)
              : rmkSelectedHandIds.includes(tile.id);
            const node = createRmkTileNode(tile, {
              clickable: isMyTurn,
              selected: isSel,
              disabled: !isMyTurn,
            });
            if (isMyTurn) {
              node.addEventListener("click", () => {
                if (rmkWorkbench) {
                  if (isSel) rmkWbSelectedIds = rmkWbSelectedIds.filter((id) => id !== tile.id);
                  else rmkWbSelectedIds = rmkWbSelectedIds.concat(tile.id);
                } else {
                  if (isSel) rmkSelectedHandIds = rmkSelectedHandIds.filter((id) => id !== tile.id);
                  else rmkSelectedHandIds = rmkSelectedHandIds.concat(tile.id);
                }
                getSfx().click?.();
                invalidate("rummikub");
                render();
              });
            }
            tilesRow.append(node);
          });
        }
        rackBox.append(tilesRow);

        // Normal Mode Action Bar
        if (!rmkWorkbench) {
          const actRow = el("div", "rmk-action-row");
          const leftGrp = el("div", "rmk-action-group");
          const rightGrp = el("div", "rmk-action-group");

          const selTiles = rmkSelectedHandIds.map((id) => tileMap.get(id)).filter(Boolean);
          const selEv = selTiles.length ? validateRmkMeld(selTiles) : null;

          if (selTiles.length > 0) {
            if (selEv.valid) {
              const kindZh = selEv.kind === "run" ? "顺子" : "刻子";
              leftGrp.append(el("span", "rmk-meld-badge is-ok", `✓ ${kindZh} · ${selEv.points}分`));
            } else {
              leftGrp.append(el("span", "rmk-meld-badge is-bad", `${selTiles.length} 张 · ${selEv.reason}`));
            }
          } else {
            leftGrp.append(
              el(
                "span",
                "v20d1-muted",
                isMyTurn
                  ? (g.my_has_melded
                    ? "点击手牌组成新牌组，或选中手牌后点击高亮桌面牌组补牌"
                    : `尚未破冰：请选中手牌组成 ≥ ${minIce} 分牌组，或暂存多组后一并破冰`)
                  : "等待其他玩家完成回合…",
              ),
            );
          }

          if (isMyTurn) {
            const canDirectPlay = Boolean(
              selEv?.valid && (g.my_has_melded || selEv.points >= minIce),
            );
            const playMeldBtn = el(
              "button",
              "v20d1-btn v20d1-btn-sm v20d1-btn-primary",
              selEv?.valid
                ? (g.my_has_melded ? `打出牌组 (${selEv.points}分)` : `破冰出牌 (${selEv.points}分)`)
                : "打出新牌组",
            );
            playMeldBtn.type = "button";
            playMeldBtn.disabled = busy || !canDirectPlay;
            playMeldBtn.addEventListener("click", async () => {
              await sendV20Action(
                { action: "play_meld", tile_ids: rmkSelectedHandIds.slice() },
                "打出牌组失败",
              );
            });
            rightGrp.append(playMeldBtn);

            // Allow staging partial melds toward 30-pt 破冰!
            if (!g.my_has_melded && selEv?.valid && selEv.points < minIce) {
              const stageBtn = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-emerald", `+ 加入破冰暂存 (${selEv.points}分)`);
              stageBtn.type = "button";
              stageBtn.addEventListener("click", () => {
                rmkStagedMelds.push(rmkSelectedHandIds.slice());
                rmkSelectedHandIds = [];
                getSfx().click?.();
                invalidate("rummikub");
                render();
              });
              rightGrp.append(stageBtn);
            }

            if (rmkSelectedHandIds.length > 0) {
              const clearSelBtn = el("button", "v20d1-btn v20d1-btn-sm", "取消选中");
              clearSelBtn.type = "button";
              clearSelBtn.addEventListener("click", () => {
                rmkSelectedHandIds = [];
                invalidate("rummikub");
                render();
              });
              rightGrp.append(clearSelBtn);
            }

            const wbBtn = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-brass", "✦ 自由拆组重组模式");
            wbBtn.type = "button";
            wbBtn.disabled = busy;
            wbBtn.addEventListener("click", () => {
              openRmkWorkbench(g);
              getSfx().click?.();
              invalidate("rummikub");
              render();
            });

            const hintBtn = el("button", "v20d1-btn v20d1-btn-sm", "💡 参谋提示");
            hintBtn.type = "button";
            hintBtn.disabled = busy;
            hintBtn.addEventListener("click", async () => {
              const res = await sendV20Action({ action: "auto_hint" }, "获取提示失败");
              const inner = res?.result || res;
              if (inner && (inner.hint || inner.summary)) {
                rmkHintData = { hint: inner.hint || null, summary: inner.summary || "" };
                invalidate("rummikub");
                render();
              }
            });

            const drawBtn = el(
              "button",
              "v20d1-btn v20d1-btn-sm",
              Number(g.pool_count || 0) > 0 ? "摸一张牌" : "跳过回合",
            );
            drawBtn.type = "button";
            drawBtn.disabled = busy;
            drawBtn.addEventListener("click", async () => {
              await sendV20Action({ action: "draw" }, "摸牌失败");
            });

            rightGrp.append(wbBtn, hintBtn, drawBtn);
          }

          actRow.append(leftGrp, rightGrp);
          rackBox.append(actRow);
        }

        sh.body.append(rackBox);
      }

      renderEventsFooter(sh, g.events, "拉密牌局已备好，静候破冰第一手…");
    }

    /* ======================================================================
       GAME 2: 斋浦尔 JAIPUR
       ====================================================================== */

    function createJaipurCardNode(cardType, opts = {}) {
      const tag = opts.clickable ? "button" : "div";
      const cls = [
        "jp-card",
        `jp-good-${cardType}`,
        opts.hand ? "jp-hand-card" : "",
        opts.clickable ? "is-clickable" : "",
        opts.selected ? "is-selected" : "",
        opts.blocked ? "is-blocked" : "",
      ].filter(Boolean).join(" ");
      const node = el(tag, cls);
      if (opts.clickable) {
        node.type = "button";
        if (opts.disabled) node.disabled = true;
      }
      if (opts.tagText) {
        node.append(el("span", "jp-card-tag", opts.tagText));
      }
      node.append(
        createJaipurSvg(cardType, opts.hand ? 22 : 24),
        el("span", "jp-card-name", JP_CARD_ZH[cardType] || cardType),
      );
      if (opts.subText) {
        node.append(el("span", "jp-card-sub", opts.subText));
      }
      return node;
    }

    function renderJaipur(sh, room) {
      const g = room.game;
      if (!g || room.status === "waiting") {
        const sig = `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.jaipur)}:${busy ? 1 : 0}`;
        if (renderKeys.jaipur === sig) return;
        renderKeys.jaipur = sig;
        renderLobby(sh, room, "jaipur");
        return;
      }

      const mySide = g.viewer_id === "bot"
        ? "bot"
        : (g.viewer_id === "human"
          ? "human"
          : (g.viewer_id === "spectator" || room.is_player === false ? "" : "human"));
      const oppSide = mySide === "bot" ? "human" : "bot";
      const isMyTurn = Boolean(!g.finished && mySide && g.turn === mySide && room.is_player !== false);

      if (!g.last_round_summary) {
        jpDismissedRound = 0;
      }

      const stateSig = `${room.room_id || ""}:${g.round || 1}:${g.move_count || 0}:${g.turn || ""}:${g.finished ? 1 : 0}`;
      if (jpStateSig !== stateSig) {
        jpStateSig = stateSig;
        jpSelectedMarket = [];
        jpSelectedHand = [];
        jpGiveCamels = 0;
        jpCamelFocus = false;
        resignConfirmGame = "";
      }

      const fullSig = [
        stateSig,
        room.status || "",
        room.is_player === false ? 0 : 1,
        g.viewer_id || "",
        jpSelectedMarket.join(","),
        jpSelectedHand.join(","),
        jpGiveCamels,
        jpCamelFocus ? 1 : 0,
        jpDismissedRound,
        resignConfirmGame,
        busy ? 1 : 0,
      ].join("::");

      if (renderKeys.jaipur === fullSig) return;
      renderKeys.jaipur = fullSig;

      sh.lobby.hidden = true;
      sh.playWrap.hidden = false;
      syncRulesDrawer(sh);
      maybeCelebrate(room, g, mySide);

      const market = Array.isArray(g.market) ? g.market : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const myCamels = Number(g.my_camels ?? g.players?.[mySide || "human"]?.camels ?? 0);
      const handLimit = Number(g.hand_limit || 7);
      const targetSeals = Number(g.target_seals || 2);
      const marketCamels = market.filter((c) => c === "camel").length;
      const goodTokens = g.good_tokens || {};
      const bonusCounts = g.bonus_stack_counts || {};
      const emptyStacks = Number(g.empty_token_stacks || 0);

      const meData = g.players?.[mySide || "human"] || {};
      const oppData = g.players?.[oppSide] || {};
      const botLabel = host.botDisplayName?.() || host.botName?.() || "星灵对手";

      // Header pills
      sh.headerPills.replaceChildren(
        el("span", "v20d1-pill is-gold", `第 ${Number(g.round || 1)} 轮 · 先得 ${targetSeals} 印胜`),
        el("span", "v20d1-pill", `牌堆余 ${Number(g.deck_count || 0)} 张`),
        el("span", `v20d1-pill ${emptyStacks >= 2 ? "is-cinnabar" : ""}`, `售罄筹码堆 ${emptyStacks}/3`),
        g.finished
          ? el("span", "v20d1-pill is-cinnabar", "已终局")
          : el("span", `v20d1-pill ${isMyTurn ? "is-emerald" : ""}`, isMyTurn ? "轮到你交易" : "对手思考中"),
      );

      // Finish Banner
      if (g.finished) {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v20d1-finish-copy");
        const headline = g.winner === mySide
          ? "♛ 恭喜加冕斋浦尔御用首席商人！"
          : (g.winner === "draw" ? "✦ 双方并驾齐驱，平分秋色！" : `✦ ${botLabel}赢得本场商贸对决`);
        copy.append(
          el("div", "v20d1-finish-headline", headline),
          el("div", "v20d1-finish-sub", g.status_text || ""),
        );
        const isPendingRematch = room.status === "rematch_pending";
        const rematchBtn = el("button", "v20d1-btn v20d1-btn-primary", isPendingRematch ? "已申请再来一局…" : "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || room.is_player === false || isPendingRematch;
        rematchBtn.addEventListener("click", () => rematchMatch("jaipur"));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || "欢迎来到星光斋浦尔集市！";
      renderResignControl(sh, "jaipur", Boolean(!g.finished && mySide && room.is_player !== false));

      sh.body.replaceChildren();

      // 1. Top Merchant & Best-of-3 Seals Bar
      const topBar = el("div", "jp-top-bar");
      const makeMerchantCard = (label, data, isTurnNow, isSelf) => {
        const card = el("div", `jp-merchant-card${isTurnNow && !g.finished ? " is-turn" : ""}`);
        const head = el("div", "jp-merchant-head");
        head.append(el("span", "jp-merchant-name", label));
        const sealsRow = el("div", "jp-seals-row");
        const wonSeals = Number(data.seals || 0);
        for (let i = 0; i < targetSeals; i += 1) {
          sealsRow.append(el("span", `jp-seal-pip${i < wonSeals ? " is-won" : ""}`, i < wonSeals ? "♛" : "·"));
        }
        head.append(sealsRow);

        const stats = el("div", "jp-merchant-stats");
        stats.append(
          el("span", "v20d1-pill is-gold", (isSelf || g.finished) && data.exact_score !== undefined
            ? `本轮 ${data.exact_score} 分（明 ${Number(data.visible_score || 0)}）`
            : `明面 ${Number(data.visible_score || 0)} 分`),
          el("span", "v20d1-pill", `手牌 ${Number(data.hand_count || 0)}/${handLimit}`),
          el("span", "v20d1-pill is-info", `🐫 骆驼 ${Number(data.camels || 0)}`),
          el("span", "v20d1-pill is-violet", `红利筹码 ×${Number(data.bonus_count || 0)}`),
        );
        card.append(head, stats);
        return card;
      };

      const roundCenter = el("div", "jp-round-center");
      roundCenter.append(
        el("span", "jp-round-num", `第 ${Number(g.round || 1)} 轮`),
        el("span", "jp-round-sub", `卓越之印 ${Number(meData.seals || 0)} : ${Number(oppData.seals || 0)}`),
        el("span", "jp-round-sub", `累计分 ${Number(meData.total_match_points || 0)} : ${Number(oppData.total_match_points || 0)}`),
      );

      topBar.append(
        makeMerchantCard(mySide ? "★ 我方商队" : "人类商队", meData, g.turn === (mySide || "human"), Boolean(mySide)),
        roundCenter,
        makeMerchantCard(botLabel, oppData, g.turn === oppSide, false),
      );
      sh.body.append(topBar);

      // 2. Last Round Summary Banner (when a previous round just concluded)
      if (g.last_round_summary && g.last_round_summary.round !== jpDismissedRound) {
        const rs = g.last_round_summary;
        const rsBox = el("div", "jp-round-summary-box");
        const rsHead = el("div", "v20d1-sec-head");
        const rwTxt = rs.round_winner === (mySide || "human")
          ? "你赢得卓越之印 ♛"
          : (rs.round_winner === "draw" ? "本轮平手" : `${botLabel}赢得卓越之印`);
        rsHead.append(el("span", "v20d1-sec-title", `✦ 第 ${rs.round} 轮结算 · ${rwTxt}`));
        const dismissBtn = el("button", "v20d1-btn v20d1-btn-xs", "知道了");
        dismissBtn.type = "button";
        dismissBtn.addEventListener("click", () => {
          jpDismissedRound = rs.round;
          invalidate("jaipur");
          render();
        });
        rsHead.append(dismissBtn);

        const rsGrid = el("div", "jp-rs-grid");
        const myRs = rs[mySide || "human"] || {};
        const oppRs = rs[oppSide] || {};
        [
          { title: "我方本轮明细", d: myRs },
          { title: `${botLabel}本轮明细`, d: oppRs },
        ].forEach((side) => {
          const c = el("div", "jp-rs-col");
          const bList = Array.isArray(side.d.bonus_tokens) && side.d.bonus_tokens.length
            ? ` [${side.d.bonus_tokens.join("+")}]`
            : "";
          c.append(
            el("div", "v20d1-sec-title", `${side.title}：${Number(side.d.total || 0)} 分`),
            el(
              "div",
              "v20d1-muted",
              `商品 ${Number(side.d.good_points || 0)} + 红利 ${Number(side.d.bonus_points || 0)}${bList} + 骆驼奖 ${Number(side.d.camel_bonus || 0)}（${Number(side.d.camels || 0)}头）`,
            ),
          );
          rsGrid.append(c);
        });
        rsBox.append(rsHead, rsGrid);
        sh.body.append(rsBox);
      }

      // Analyze current selection to drive both Token Preview & Adaptive Action Bar
      const validSelMarket = jpSelectedMarket.filter((i) => i >= 0 && i < market.length && market[i] !== "camel");
      const validSelHand = jpSelectedHand.filter((i) => i >= 0 && i < myHand.length);
      const takenGoods = validSelMarket.map((i) => market[i]);
      const takenGoodsSet = new Set(takenGoods);
      const selectedHandGoods = validSelHand.map((i) => myHand[i]);
      const distinctHandGoods = Array.from(new Set(selectedHandGoods));

      let previewSellGood = "";
      let previewSellCount = 0;
      if (validSelMarket.length === 0 && distinctHandGoods.length === 1 && selectedHandGoods.length > 0) {
        previewSellGood = distinctHandGoods[0];
        previewSellCount = selectedHandGoods.length;
      }

      // 3. Central Bazaar Grid: Market (left) + Token Stacks & Bonus Piles (right)
      const bazaarGrid = el("div", "jp-bazaar-grid");

      // Market Panel
      const marketPanel = el("section", "jp-market-panel");
      const mHead = el("div", "v20d1-sec-head");
      mHead.append(
        el("h3", "v20d1-sec-title", "✦ 中央星市 · MARKET (5张)"),
        el("span", "v20d1-sec-meta", isMyTurn ? "点选商品拿取或换货 · 点骆驼可收走全队" : "等待回合"),
      );
      const mRow = el("div", "jp-market-row");
      market.forEach((cardType, idx) => {
        const isCamel = cardType === "camel";
        const isSel = isCamel ? jpCamelFocus : validSelMarket.includes(idx);
        const stack = !isCamel && Array.isArray(goodTokens[cardType]) ? goodTokens[cardType] : [];
        const topVal = stack.length ? `顶 ${stack[0]}分` : (isCamel ? "商队" : "筹码空");
        const cNode = createJaipurCardNode(cardType, {
          clickable: isMyTurn,
          disabled: !isMyTurn,
          selected: isSel,
          tagText: isSel ? (isCamel ? "全收" : "已选") : "",
          subText: topVal,
        });
        if (isMyTurn) {
          cNode.addEventListener("click", async () => {
            if (isCamel) {
              if (jpCamelFocus) {
                await sendV20Action({ action: "take_camels" }, "收走骆驼失败");
                return;
              }
              jpCamelFocus = true;
              jpSelectedMarket = [];
              jpSelectedHand = [];
              jpGiveCamels = 0;
            } else {
              jpCamelFocus = false;
              if (validSelMarket.includes(idx)) {
                jpSelectedMarket = validSelMarket.filter((x) => x !== idx);
              } else {
                jpSelectedMarket = validSelMarket.concat(idx);
              }
              // Auto-strip any hand card that overlaps with newly picked market good
              const newTakenSet = new Set(jpSelectedMarket.map((i) => market[i]));
              jpSelectedHand = jpSelectedHand.filter((hi) => !newTakenSet.has(myHand[hi]));
              const maxGiveC = Math.min(myCamels, Math.max(0, jpSelectedMarket.length - jpSelectedHand.length), Math.max(0, handLimit - myHand.length));
              jpGiveCamels = jpSelectedMarket.length >= 2 ? clamp(jpGiveCamels, 0, maxGiveC) : 0;
            }
            getSfx().click?.();
            invalidate("jaipur");
            render();
          });
        }
        mRow.append(cNode);
      });
      marketPanel.append(mHead, mRow);
      bazaarGrid.append(marketPanel);

      // Token Stacks & Bonus Piles Panel
      const tokPanel = el("section", "jp-tokens-panel");
      tokPanel.append(
        el("div", "v20d1-sec-head", ""),
      );
      tokPanel.firstChild.append(
        el("h3", "v20d1-sec-title", "✦ 商品筹码与连售红利"),
        el("span", "v20d1-sec-meta", "3 堆售罄即结算"),
      );
      const tokRows = el("div", "jp-token-rows");
      JP_GOODS_ORDER.forEach((good) => {
        const vals = Array.isArray(goodTokens[good]) ? goodTokens[good] : [];
        const row = el("div", `jp-token-row${vals.length === 0 ? " is-empty" : ""}`);
        const lbl = el("span", "jp-token-label");
        lbl.append(el("span", `jp-token-dot jp-dot-${good}`), el("span", "", JP_CARD_ZH[good]));
        const chips = el("div", "jp-token-chips");
        if (!vals.length) {
          chips.append(el("span", "v20d1-muted", "已售罄"));
        } else {
          vals.forEach((v, i) => {
            const isPrev = previewSellGood === good && i < previewSellCount;
            const cCls = `jp-chip${isPrev ? " is-preview" : (i === 0 ? " is-top" : "")}`;
            chips.append(el("span", cCls, String(v)));
          });
        }
        row.append(lbl, chips);
        tokRows.append(row);
      });
      tokPanel.append(tokRows);

      const bonusRow = el("div", "jp-bonus-row");
      JP_BONUS_INFO.forEach((b) => {
        const rem = Number(bonusCounts[b.tier] || 0);
        const pile = el("div", `jp-bonus-pile${rem === 0 ? " is-empty" : ""}`);
        pile.append(
          el("span", "jp-bonus-tier", `${b.label} · 余 ${rem}`),
          el("span", "jp-bonus-range", b.range),
        );
        bonusRow.append(pile);
      });
      tokPanel.append(bonusRow);
      bazaarGrid.append(tokPanel);
      sh.body.append(bazaarGrid);

      // 4. Adaptive Action Bar (effortless CTA based on current selection!)
      if (!g.finished && mySide) {
        const actBar = el("div", "jp-action-bar");
        const prevCopy = el("div", "jp-preview-copy");
        const actBtns = el("div", "rmk-action-group");

        if (!isMyTurn) {
          prevCopy.append(
            el("div", "jp-preview-title", `等待 ${botLabel} 交易中…`),
            el("div", "jp-preview-detail", "对手完成行动后即轮到你操作。"),
          );
        } else if (jpCamelFocus && marketCamels > 0) {
          prevCopy.append(
            el("div", "jp-preview-title", `收编集市全部 ${marketCamels} 头骆驼`),
            el("div", "jp-preview-detail", "骆驼不占手牌上限，回合末骆驼最多者额外 +5 分。"),
          );
          const takeCBtn = el("button", "v20d1-btn v20d1-btn-primary", `收走全部 ${marketCamels} 头骆驼`);
          takeCBtn.type = "button";
          takeCBtn.disabled = busy;
          takeCBtn.addEventListener("click", async () => {
            await sendV20Action({ action: "take_camels" }, "收走骆驼失败");
          });
          actBtns.append(takeCBtn);
        } else if (validSelMarket.length === 1 && validSelHand.length === 0 && jpGiveCamels === 0) {
          const mIdx = validSelMarket[0];
          const card = market[mIdx];
          const fullHand = myHand.length >= handLimit;
          prevCopy.append(
            el("div", "jp-preview-title", `拿取 1 张${JP_CARD_ZH[card]}`),
            el(
              "div",
              "jp-preview-detail",
              fullHand
                ? `手牌已达上限 ${handLimit} 张，无法直接拿取，请多选 1 张进入市场交换或先出售手牌。`
                : "直接收入手牌（再多选 1+ 张集市商品可切换为「市场交换」）。",
            ),
          );
          const take1Btn = el("button", "v20d1-btn v20d1-btn-primary", `拿取 1 张 · ${JP_CARD_ZH[card]}`);
          take1Btn.type = "button";
          take1Btn.disabled = busy || fullHand;
          take1Btn.addEventListener("click", async () => {
            await sendV20Action({ action: "take_good", market_index: mIdx }, "拿取商品失败");
          });
          actBtns.append(take1Btn);
        } else if (validSelMarket.length >= 2) {
          const k = validSelMarket.length;
          const giveGoods = selectedHandGoods;
          const overlap = giveGoods.filter((c) => takenGoodsSet.has(c));
          const totalGive = giveGoods.length + jpGiveCamels;
          const postHandSize = myHand.length - giveGoods.length + k;
          const canEx = totalGive === k && overlap.length === 0 && postHandSize <= handLimit && jpGiveCamels <= myCamels;
          const takenText = takenGoods.map((c) => JP_CARD_ZH[c]).join("、");

          let detail = `已选交出：手牌 ${giveGoods.length} 张 + 骆驼 ${jpGiveCamels} 头（共 ${totalGive}/${k} 张）`;
          if (overlap.length) detail = "不可交出与拿取同种的商品！";
          else if (postHandSize > handLimit) detail = `换后手牌将达 ${postHandSize} 张，超出上限 ${handLimit} 张（请减少骆驼、多出手牌）`;
          else if (totalGive < k) detail += ` · 请再选 ${k - totalGive} 张手牌或点击右侧骆驼 + 号`;
          else if (totalGive > k) detail += ` · 多选了 ${totalGive - k} 张，请取消多余选择`;

          prevCopy.append(
            el("div", "jp-preview-title", `市场交换（${k} 换 ${k}）：换入 ${takenText}`),
            el("div", "jp-preview-detail", detail),
          );
          const exBtn = el("button", "v20d1-btn v20d1-btn-primary", `确认市场交换 (${k}换${k})`);
          exBtn.type = "button";
          exBtn.disabled = busy || !canEx;
          exBtn.addEventListener("click", async () => {
            await sendV20Action(
              {
                action: "exchange",
                take_indices: validSelMarket.slice(),
                give_cards: giveGoods.slice(),
                give_camels: jpGiveCamels,
              },
              "市场交换失败",
            );
          });
          actBtns.append(exBtn);
        } else if (previewSellGood) {
          const stack = Array.isArray(goodTokens[previewSellGood]) ? goodTokens[previewSellGood] : [];
          const earned = stack.slice(0, previewSellCount);
          const earnedPts = earned.reduce((a, b) => a + b, 0);
          const isPrecious = JP_PRECIOUS.has(previewSellGood);
          const minReq = isPrecious ? 2 : 1;
          const canSell = previewSellCount >= minReq;
          const bTier = previewSellCount >= 5 ? "5" : (previewSellCount >= 3 ? String(previewSellCount) : null);
          const hasBonus = Boolean(bTier && Number(bonusCounts[bTier] || 0) > 0);
          const totalOwned = myHand.filter((c) => c === previewSellGood).length;

          const chipsStr = earned.length ? `[${earned.join("+")}] = +${earnedPts} 分` : "该筹码堆已空（仅计红利）";
          const bonusStr = hasBonus ? ` + ${bTier}连售红利筹码` : "";
          prevCopy.append(
            el("div", "jp-preview-title", `出售 ${previewSellCount} 张${JP_CARD_ZH[previewSellGood]} · 预计 ${chipsStr}${bonusStr}`),
            el(
              "div",
              "jp-preview-detail",
              canSell
                ? "确认后立即获得顶部高分商品筹码并推进回合。"
                : `${JP_CARD_ZH[previewSellGood]}为珍稀货物，每次至少须出售 2 张！`,
            ),
          );
          if (previewSellCount < totalOwned) {
            const allSameBtn = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-brass", `全选${JP_CARD_ZH[previewSellGood]} (${totalOwned}张)`);
            allSameBtn.type = "button";
            allSameBtn.addEventListener("click", () => {
              jpSelectedHand = [];
              myHand.forEach((c, idx) => {
                if (c === previewSellGood) jpSelectedHand.push(idx);
              });
              getSfx().click?.();
              invalidate("jaipur");
              render();
            });
            actBtns.append(allSameBtn);
          }
          const sellBtn = el("button", "v20d1-btn v20d1-btn-primary", `出售换分 (+${earnedPts}分${hasBonus ? "+红利" : ""})`);
          sellBtn.type = "button";
          sellBtn.disabled = busy || !canSell;
          sellBtn.addEventListener("click", async () => {
            await sendV20Action(
              { action: "sell", good: previewSellGood, count: previewSellCount },
              "出售商品失败",
            );
          });
          actBtns.append(sellBtn);
        } else if (validSelHand.length > 0 && distinctHandGoods.length > 1) {
          prevCopy.append(
            el("div", "jp-preview-title", `已选 ${validSelHand.length} 张不同手牌`),
            el("div", "jp-preview-detail", "若要市场交换，请再从中央集市选择 2–5 张不同商品；若要出售换分，请只选同一种商品。"),
          );
        } else {
          prevCopy.append(
            el("div", "jp-preview-title", "轮到你行动 · 请选择集市或手牌"),
            el("div", "jp-preview-detail", "点 1 张集市商品拿取 · 点 2+ 张集市商品交换 · 点同种手牌出售换分"),
          );
        }

        // Always offer quick 1-click "收走全部骆驼" when market has camels and not already shown as primary
        if (isMyTurn && marketCamels > 0 && !jpCamelFocus) {
          const quickCamelBtn = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-brass", `🐫 收走全部骆驼 (${marketCamels})`);
          quickCamelBtn.type = "button";
          quickCamelBtn.disabled = busy;
          quickCamelBtn.addEventListener("click", async () => {
            await sendV20Action({ action: "take_camels" }, "收走骆驼失败");
          });
          actBtns.append(quickCamelBtn);
        }

        if (validSelMarket.length || validSelHand.length || jpGiveCamels || jpCamelFocus) {
          const clearBtn = el("button", "v20d1-btn v20d1-btn-sm", "清空选择");
          clearBtn.type = "button";
          clearBtn.addEventListener("click", () => {
            jpSelectedMarket = [];
            jpSelectedHand = [];
            jpGiveCamels = 0;
            jpCamelFocus = false;
            getSfx().click?.();
            invalidate("jaipur");
            render();
          });
          actBtns.append(clearBtn);
        }

        actBar.append(prevCopy, actBtns);
        sh.body.append(actBar);
      }

      // 5. Player Hand (Limit 7) + Camel Herd Card (hidden for spectators)
      if (mySide) {
        const handSection = el("div", "jp-hand-section");

        const handBox = el("section", "v20d1-card-box");
        const hHead = el("div", "v20d1-sec-head");
        hHead.append(
          el("h3", "v20d1-sec-title", `✦ 我的手牌（${myHand.length} / ${handLimit} 张）`),
          el(
            "span",
            `v20d1-pill ${myHand.length >= handLimit ? "is-cinnabar" : "is-emerald"}`,
            myHand.length >= handLimit ? "已达上限 7 张" : `尚可容纳 ${handLimit - myHand.length} 张`,
          ),
        );
        const hGrid = el("div", "jp-hand-grid");
        if (!myHand.length) {
          hGrid.append(el("span", "v20d1-muted", "手牌为空，请从中央集市拿取商品！"));
        } else {
          myHand.forEach((good, idx) => {
            const isSel = validSelHand.includes(idx);
            const blockedByExchange = validSelMarket.length >= 2 && takenGoodsSet.has(good);
            const cNode = createJaipurCardNode(good, {
              hand: true,
              clickable: isMyTurn && !blockedByExchange,
              disabled: !isMyTurn || blockedByExchange,
              selected: isSel,
              blocked: blockedByExchange,
              tagText: blockedByExchange ? "同种禁换" : (isSel ? "已选" : ""),
              subText: JP_PRECIOUS.has(good) ? "珍稀 ≥2售" : "≥1售",
            });
            if (isMyTurn && !blockedByExchange) {
              cNode.addEventListener("click", () => {
                jpCamelFocus = false;
                if (isSel) {
                  jpSelectedHand = validSelHand.filter((x) => x !== idx);
                } else {
                  jpSelectedHand = validSelHand.concat(idx);
                }
                if (validSelMarket.length >= 2) {
                  const maxC = Math.min(
                    myCamels,
                    Math.max(0, validSelMarket.length - jpSelectedHand.length),
                    Math.max(0, handLimit - myHand.length),
                  );
                  jpGiveCamels = clamp(jpGiveCamels, 0, maxC);
                } else {
                  jpGiveCamels = 0;
                }
                getSfx().click?.();
                invalidate("jaipur");
                render();
              });
            }
            hGrid.append(cNode);
          });
        }
        handBox.append(hHead, hGrid);

        // Camel Herd Box
        const herdBox = el("section", "jp-herd-box");
        herdBox.append(
          el("div", "v20d1-sec-title", "🐫 我的骆驼商队"),
          el("div", "jp-herd-count", `${myCamels}`),
        );
        const oppCamels = Number(oppData.camels || 0);
        const leadText = myCamels > oppCamels
          ? "目前领先（+5分优势）"
          : (myCamels === oppCamels ? "与对手持平" : `落后对手 ${oppCamels - myCamels} 头`);
        herdBox.append(el("div", "v20d1-muted", leadText));

        if (isMyTurn && validSelMarket.length >= 2 && myCamels > 0) {
          const maxCamelsForSwap = Math.min(
            myCamels,
            Math.max(0, validSelMarket.length - validSelHand.length),
            Math.max(0, handLimit - myHand.length),
          );
          const stepWrap = el("div", "jp-stepper");
          const minusBtn = el("button", "v20d1-btn v20d1-btn-xs", "−");
          minusBtn.type = "button";
          minusBtn.disabled = jpGiveCamels <= 0;
          minusBtn.addEventListener("click", () => {
            jpGiveCamels = Math.max(0, jpGiveCamels - 1);
            getSfx().click?.();
            invalidate("jaipur");
            render();
          });
          const plusBtn = el("button", "v20d1-btn v20d1-btn-xs v20d1-btn-brass", "+");
          plusBtn.type = "button";
          plusBtn.disabled = jpGiveCamels >= maxCamelsForSwap;
          plusBtn.addEventListener("click", () => {
            jpGiveCamels = Math.min(maxCamelsForSwap, jpGiveCamels + 1);
            getSfx().click?.();
            invalidate("jaipur");
            render();
          });
          stepWrap.append(
            el("span", "v20d1-muted", "换出:"),
            minusBtn,
            el("span", "jp-stepper-val", String(jpGiveCamels)),
            plusBtn,
          );
          herdBox.append(stepWrap);
        }

        handSection.append(handBox, herdBox);
        sh.body.append(handSection);
      }

      renderEventsFooter(sh, g.events, "斋浦尔集市已开市，祝君商运亨通！");
    }

    /* ======================================================================
       GAME 3: 失落的城市 LOST CITIES
       ====================================================================== */

    function renderLcExpeditionZone(cards, scoreInfo, color, opts = {}) {
      const zoneCls = [
        "lc-exp-zone",
        opts.legalTarget ? "is-target-legal" : "",
        opts.illegalTarget ? "is-target-illegal" : "",
      ].filter(Boolean).join(" ");
      const zone = el("div", zoneCls);

      const meta = el("div", "lc-exp-meta");
      const scoreVal = Number(scoreInfo?.score || 0);
      const started = Boolean(scoreInfo?.started);
      const scCls = `lc-exp-score${started ? (scoreVal >= 0 ? " is-pos" : " is-neg") : ""}`;
      meta.append(
        el("span", "", opts.sideLabel || ""),
        el("span", scCls, started ? `${scoreVal > 0 ? "+" : ""}${scoreVal}` : "0"),
      );
      zone.append(meta);

      // Badges: -20 cost, ×2/×3/×4 wager multiplier, +20 8-card bonus
      if (started) {
        const badges = el("div", "lc-exp-badges");
        badges.append(el("span", "lc-badge-tag is-cost", "-20"));
        if (Number(scoreInfo.wagers || 0) > 0) {
          badges.append(el("span", "lc-badge-tag is-mult", `×${Number(scoreInfo.multiplier || 1)}`));
        }
        if (Number(scoreInfo.bonus || 0) > 0) {
          badges.append(el("span", "lc-badge-tag is-bonus", "+20"));
        }
        zone.append(badges);
      }

      const stack = el("div", "lc-stack");
      if (!cards.length) {
        stack.append(el("span", "lc-stack-empty", opts.legalTarget ? "点此开启" : "未开启"));
      } else {
        cards.forEach((c) => {
          const mini = el("div", `lc-mini-card lc-card-${color}`);
          mini.append(
            el("span", "", c.is_wager ? "🤝" : String(c.value)),
            el("span", "", c.is_wager ? "×" : ""),
          );
          stack.append(mini);
        });
      }
      zone.append(stack);
      return zone;
    }

    function renderLostCities(sh, room) {
      const g = room.game;
      if (!g || room.status === "waiting") {
        const sig = `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.lost_cities)}:${busy ? 1 : 0}`;
        if (renderKeys.lost_cities === sig) return;
        renderKeys.lost_cities = sig;
        renderLobby(sh, room, "lost_cities");
        return;
      }

      const mySide = g.viewer_id === "bot"
        ? "bot"
        : (g.viewer_id === "human"
          ? "human"
          : (g.viewer_id === "spectator" || room.is_player === false ? "" : "human"));
      const oppSide = mySide === "bot" ? "human" : "bot";
      const isMyTurn = Boolean(!g.finished && mySide && g.turn === mySide && room.is_player !== false);
      const phase = g.phase || "play";

      if (!g.last_round_summary) {
        lcDismissedRound = 0;
      }

      const stateSig = `${room.room_id || ""}:${g.round || 1}:${g.move_count || 0}:${g.turn || ""}:${phase}:${g.finished ? 1 : 0}`;
      if (lcStateSig !== stateSig) {
        lcStateSig = stateSig;
        lcSelectedCardId = "";
        resignConfirmGame = "";
      }

      const fullSig = [
        stateSig,
        room.status || "",
        room.is_player === false ? 0 : 1,
        g.viewer_id || "",
        lcSelectedCardId,
        lcDismissedRound,
        resignConfirmGame,
        busy ? 1 : 0,
      ].join("::");

      if (renderKeys.lost_cities === fullSig) return;
      renderKeys.lost_cities = fullSig;

      sh.lobby.hidden = true;
      sh.playWrap.hidden = false;
      syncRulesDrawer(sh);
      maybeCelebrate(room, g, mySide);

      const colors = Array.isArray(g.colors) && g.colors.length ? g.colors : LC_DEFAULT_COLORS;
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const playableSet = new Set(Array.isArray(g.playable_card_ids) ? g.playable_card_ids : []);
      const discards = g.discards || {};
      const forbiddenColor = g.forbidden_discard_color || null;
      const deckCount = Number(g.deck_count || 0);
      const round = Number(g.round || 1);
      const totalRounds = Number(g.total_rounds || 3);
      const meData = g.players?.[mySide || "human"] || {};
      const oppData = g.players?.[oppSide] || {};
      const botLabel = host.botDisplayName?.() || host.botName?.() || "星灵对手";

      const selectedCard = myHand.find((c) => c.id === lcSelectedCardId) || null;
      const canPlayStep = isMyTurn && phase === "play";
      const canDrawStep = isMyTurn && phase === "draw";

      // Header Pills
      sh.headerPills.replaceChildren(
        el("span", "v20d1-pill is-gold", `第 ${round}/${totalRounds} 轮`),
        el("span", `v20d1-pill ${deckCount <= 8 ? "is-cinnabar" : "is-info"}`, `牌堆余 ${deckCount} 张`),
        g.finished
          ? el("span", "v20d1-pill is-cinnabar", "探险收官")
          : el(
              "span",
              `v20d1-pill ${isMyTurn ? "is-emerald" : ""}`,
              isMyTurn ? (phase === "play" ? "步骤 1/2 · 出牌" : "步骤 2/2 · 摸牌") : "对手回合",
            ),
      );

      // Finish Banner
      if (g.finished) {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v20d1-finish-copy");
        const headline = g.winner === mySide
          ? "♛ 探险凯旋！荣登失落的城市传奇榜单！"
          : (g.winner === "draw" ? "✦ 旗鼓相当，双方探险总分平局！" : `✦ ${botLabel}赢得本场探险总冠军`);
        copy.append(
          el("div", "v20d1-finish-headline", headline),
          el("div", "v20d1-finish-sub", g.status_text || ""),
        );
        const isPendingRematch = room.status === "rematch_pending";
        const rematchBtn = el("button", "v20d1-btn v20d1-btn-primary", isPendingRematch ? "已申请再来一局…" : "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || room.is_player === false || isPendingRematch;
        rematchBtn.addEventListener("click", () => rematchMatch("lost_cities"));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || "探险队整装待发…";
      renderResignControl(sh, "lost_cities", Boolean(!g.finished && mySide && room.is_player !== false));

      sh.body.replaceChildren();

      // 1. 3-Round Scoreboard
      const sb = el("div", "lc-scoreboard");
      const mySideCard = el("div", `lc-score-side${g.turn === (mySide || "human") && !g.finished ? " is-turn" : ""}`);
      mySideCard.append(
        el("span", "v20d1-sec-title", "★ 我的探险队"),
        el("span", "lc-score-big", `总分 ${Number(meData.match_score || 0)}`),
        el("span", "v20d1-muted", `本轮实时 ${Number(meData.round_score || 0) >= 0 ? "+" : ""}${Number(meData.round_score || 0)} 分`),
      );

      const centerCard = el("div", "lc-score-center");
      centerCard.append(
        el("span", "jp-round-num", `第 ${round} / ${totalRounds} 轮`),
        el("span", "jp-round-sub", deckCount <= 8 ? `🔥 仅余 ${deckCount} 张即将结算` : `牌堆剩余 ${deckCount} 张`),
      );
      const history = Array.isArray(g.round_history) ? g.round_history : [];
      if (history.length) {
        const rStrip = el("div", "lc-rounds-strip");
        history.forEach((h) => {
          const ms = Number(h[mySide || "human"]?.round_score || 0);
          const os = Number(h[oppSide]?.round_score || 0);
          rStrip.append(el("span", "v20d1-pill", `R${h.round}: ${ms}:${os}`));
        });
        centerCard.append(rStrip);
      }

      const oppSideCard = el("div", `lc-score-side${g.turn === oppSide && !g.finished ? " is-turn" : ""}`);
      oppSideCard.append(
        el("span", "v20d1-sec-title", `${botLabel}`),
        el("span", "lc-score-big", `总分 ${Number(oppData.match_score || 0)}`),
        el("span", "v20d1-muted", `本轮实时 ${Number(oppData.round_score || 0) >= 0 ? "+" : ""}${Number(oppData.round_score || 0)} 分 · 手牌 ${Number(oppData.hand_count || 0)} 张`),
      );
      sb.append(mySideCard, centerCard, oppSideCard);
      sh.body.append(sb);

      // Previous Round Summary Banner
      if (g.last_round_summary && g.last_round_summary.round !== lcDismissedRound) {
        const rs = g.last_round_summary;
        const rsBox = el("div", "jp-round-summary-box");
        const rsHead = el("div", "v20d1-sec-head");
        const myR = Number(rs[mySide || "human"]?.round_score || 0);
        const oppR = Number(rs[oppSide]?.round_score || 0);
        rsHead.append(
          el("span", "v20d1-sec-title", `✦ 第 ${rs.round} 轮结算：我方 ${myR} 分 vs ${botLabel} ${oppR} 分`),
        );
        const closeRs = el("button", "v20d1-btn v20d1-btn-xs", "收起");
        closeRs.type = "button";
        closeRs.addEventListener("click", () => {
          lcDismissedRound = rs.round;
          invalidate("lost_cities");
          render();
        });
        rsHead.append(closeRs);
        rsBox.append(rsHead);
        sh.body.append(rsBox);
      }

      // 2. Clean 2-Step Turn HUD + Draw Deck CTA
      if (!g.finished) {
        const stepHud = el("div", "lc-step-hud");
        const pills = el("div", "lc-step-pills");
        pills.append(
          el(
            "span",
            `lc-step-chip${canPlayStep ? " is-active" : (canDrawStep ? " is-done" : "")}`,
            canDrawStep ? "✓ 1. 已出牌/弃牌" : "1. 选牌出征或弃置",
          ),
          el(
            "span",
            `lc-step-chip${canDrawStep ? " is-active" : ""}`,
            "2. 从牌堆或弃牌堆摸 1 张",
          ),
        );
        stepHud.append(pills);

        const deckBtn = el(
          "button",
          `lc-deck-btn${canDrawStep && deckCount > 0 ? " is-glow" : ""}`,
          canDrawStep ? `✦ 从牌堆摸 1 张（余 ${deckCount} 张）` : `牌堆（余 ${deckCount} 张）`,
        );
        deckBtn.type = "button";
        deckBtn.disabled = busy || !canDrawStep || deckCount <= 0;
        deckBtn.addEventListener("click", async () => {
          await sendV20Action({ action: "draw_deck" }, "摸牌失败");
        });
        stepHud.append(deckBtn);
        sh.body.append(stepHud);
      }

      // 3. 5-Column Ancient Star-Expedition Board
      const board = el("section", "lc-board-grid");
      colors.forEach((color) => {
        const cMeta = LC_COLOR_META[color] || { name: color, short: color };
        const col = el("div", `lc-col lc-c-${color}`);

        const head = el("div", "lc-col-head");
        head.append(createLostCitiesSvg(color, 13), el("span", "", cMeta.short));
        col.append(head);

        // Top: Bot Expedition Stack
        const oppCards = Array.isArray(oppData.expeditions?.[color]) ? oppData.expeditions[color] : [];
        const oppScore = oppData.expedition_scores?.[color] || {};
        col.append(renderLcExpeditionZone(oppCards, oppScore, color, { sideLabel: "对手" }));

        // Middle: Shared Color Discard Pile
        const pile = discards[color] || { count: 0, top: null };
        const pileCount = Number(pile.count || 0);
        const topCard = pile.top || null;
        const isForbidden = Boolean(canDrawStep && forbiddenColor === color);
        const isDiscardTarget = Boolean(canPlayStep && selectedCard && selectedCard.color === color);
        const isDrawTarget = Boolean(canDrawStep && pileCount > 0 && !isForbidden);

        const discCls = [
          "lc-discard-slot",
          (isDiscardTarget || isDrawTarget) ? "is-clickable" : "",
          isDiscardTarget ? "is-discard-target" : "",
          isDrawTarget ? "is-draw-target" : "",
          isForbidden ? "is-forbidden" : "",
        ].filter(Boolean).join(" ");

        const discBtn = el("button", discCls);
        discBtn.type = "button";
        discBtn.disabled = busy || !(isDiscardTarget || isDrawTarget);

        if (topCard) {
          const topMini = el("div", `lc-mini-card lc-card-${color}`);
          topMini.append(
            el("span", "", topCard.is_wager ? "🤝 投资" : String(topCard.value)),
          );
          discBtn.append(topMini);
        } else {
          discBtn.append(el("span", "lc-discard-depth", isDiscardTarget ? "点此弃置" : "弃牌空"));
        }

        if (isForbidden) {
          discBtn.append(el("span", "lc-forbidden-tag", "禁摸回刚弃牌"));
        } else if (isDrawTarget) {
          discBtn.append(el("span", "lc-discard-depth", `拾取 · 堆 ${pileCount}`));
        } else if (isDiscardTarget) {
          discBtn.append(el("span", "lc-discard-depth", `弃至此处 (${pileCount})`));
        } else {
          discBtn.append(el("span", "lc-discard-depth", `堆 ${pileCount} 张`));
        }

        if (isDiscardTarget) {
          discBtn.addEventListener("click", async () => {
            await sendV20Action({ action: "discard", card_id: selectedCard.id }, "弃牌失败");
          });
        } else if (isDrawTarget) {
          discBtn.addEventListener("click", async () => {
            await sendV20Action({ action: "draw_discard", color }, "拾取弃牌失败");
          });
        }
        col.append(discBtn);

        // Bottom: Player Expedition Stack
        const myCards = Array.isArray(meData.expeditions?.[color]) ? meData.expeditions[color] : [];
        const myScore = meData.expedition_scores?.[color] || {};
        const isMatchCol = Boolean(canPlayStep && selectedCard && selectedCard.color === color);
        const isLegalExp = Boolean(isMatchCol && playableSet.has(selectedCard.id));
        const isIllegalExp = Boolean(isMatchCol && !isLegalExp);

        const myExpZone = renderLcExpeditionZone(myCards, myScore, color, {
          sideLabel: "我方",
          legalTarget: isLegalExp,
          illegalTarget: isIllegalExp,
        });
        if (isLegalExp) {
          myExpZone.setAttribute("role", "button");
          myExpZone.tabIndex = 0;
          const onPlayHere = async () => {
            if (busy) return;
            await sendV20Action({ action: "play_expedition", card_id: selectedCard.id }, "派出探险失败");
          };
          myExpZone.addEventListener("click", onPlayHere);
          myExpZone.addEventListener("keydown", (ev) => {
            if (ev.key === "Enter" || ev.key === " ") {
              ev.preventDefault();
              onPlayHere();
            }
          });
        }
        col.append(myExpZone);

        board.append(col);
      });
      sh.body.append(board);

      // 4. Selected Card Action Bar (Step 1 Quick Confirm)
      if (canPlayStep && selectedCard) {
        const sBar = el("div", "lc-selected-bar");
        const canExp = playableSet.has(selectedCard.id);
        const curColCards = Array.isArray(meData.expeditions?.[selectedCard.color])
          ? meData.expeditions[selectedCard.color]
          : [];
        const curSc = Number(meData.expedition_scores?.[selectedCard.color]?.score || 0);
        const nxtSc = previewLcExpeditionScore(curColCards.concat(selectedCard));
        const delta = nxtSc - curSc;
        const deltaStr = `${delta >= 0 ? "+" : ""}${delta} 分`;

        const copy = el("div", "jp-preview-copy");
        copy.append(
          el("div", "jp-preview-title", `已选：${selectedCard.label || (selectedCard.is_wager ? "投资卡" : selectedCard.value)}`),
          el(
            "div",
            "jp-preview-detail",
            canExp
              ? `派出至${LC_COLOR_META[selectedCard.color]?.name || selectedCard.color}探险列（预计变化 ${deltaStr}），或弃置至中央同色弃牌堆。`
              : "该牌低于当前探险列顶牌（或投资卡迟于数字牌），无法出征，但可安全弃置至中央弃牌堆。",
          ),
        );

        const btns = el("div", "rmk-action-group");
        const expBtn = el(
          "button",
          "v20d1-btn v20d1-btn-sm v20d1-btn-primary",
          canExp ? `派出探险 (${deltaStr})` : "不可出征",
        );
        expBtn.type = "button";
        expBtn.disabled = busy || !canExp;
        expBtn.addEventListener("click", async () => {
          await sendV20Action({ action: "play_expedition", card_id: selectedCard.id }, "派出探险失败");
        });

        const disBtn = el("button", "v20d1-btn v20d1-btn-sm v20d1-btn-brass", "弃置至中央堆");
        disBtn.type = "button";
        disBtn.disabled = busy;
        disBtn.addEventListener("click", async () => {
          await sendV20Action({ action: "discard", card_id: selectedCard.id }, "弃牌失败");
        });

        const cancelSel = el("button", "v20d1-btn v20d1-btn-sm", "取消");
        cancelSel.type = "button";
        cancelSel.addEventListener("click", () => {
          lcSelectedCardId = "";
          invalidate("lost_cities");
          render();
        });

        btns.append(expBtn, disBtn, cancelSel);
        sBar.append(copy, btns);
        sh.body.append(sBar);
      }

      // 5. Player 8-Card Hand Row
      if (mySide) {
        const handBox = el("section", "v20d1-card-box lc-hand-wrap");
        const hHead = el("div", "v20d1-sec-head");
        hHead.append(
          el("h3", "v20d1-sec-title", `✦ 我的探险手牌（${myHand.length} 张）`),
          el(
            "span",
            "v20d1-sec-meta",
            canPlayStep
              ? "点击一张手牌，再点击对应探险列或中央弃牌堆"
              : (canDrawStep ? "请先完成步骤 2：点击上方牌堆或任意可用弃牌堆摸 1 张牌" : "等待回合"),
          ),
        );
        const hRow = el("div", "lc-hand-row");
        myHand.forEach((card) => {
          const isSel = card.id === lcSelectedCardId;
          const isPlayable = playableSet.has(card.id);
          const cCls = [
            "lc-hand-card",
            `lc-card-${card.color}`,
            canPlayStep ? "is-clickable" : "",
            isSel ? "is-selected" : "",
            canPlayStep && !isPlayable ? "is-unplayable" : "",
          ].filter(Boolean).join(" ");
          const btn = el("button", cCls);
          btn.type = "button";
          btn.disabled = busy || !canPlayStep;
          btn.append(
            el("span", "lc-hand-col", LC_COLOR_META[card.color]?.short || card.color),
            el("span", "lc-hand-val", card.is_wager ? "🤝" : String(card.value)),
            el(
              "span",
              "lc-hand-flag",
              card.is_wager ? "投资 ×" : (canPlayStep ? (isPlayable ? "可出征" : "仅可弃") : `点数 ${card.value}`),
            ),
          );
          if (canPlayStep) {
            btn.addEventListener("click", () => {
              lcSelectedCardId = isSel ? "" : card.id;
              getSfx().click?.();
              invalidate("lost_cities");
              render();
            });
          }
          hRow.append(btn);
        });
        handBox.append(hHead, hRow);
        sh.body.append(handBox);
      }

      renderEventsFooter(sh, g.events, "古星遗迹之门已启，谨慎规划每条探险路线！");
    }

    /* ---------- Lifecycle: Reset & Main Render ---------- */

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      rulesOpen = false;
      resignConfirmGame = "";
      invalidateAll();

      rmkSortMode = "color";
      rmkSelectedHandIds = [];
      rmkStagedMelds = [];
      rmkWorkbench = false;
      rmkDraftMelds = [];
      rmkTrayIds = [];
      rmkWbSelectedIds = [];
      rmkHintData = null;
      rmkStateSig = "";

      jpSelectedMarket = [];
      jpSelectedHand = [];
      jpGiveCamels = 0;
      jpCamelFocus = false;
      jpStateSig = "";
      jpDismissedRound = 0;

      lcSelectedCardId = "";
      lcStateSig = "";
      lcDismissedRound = 0;

      shell = null;
    }

    function render(roomOverride) {
      const room = roomOverride || host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_DUEL1_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === "v20_duel1") {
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

      if (t === "rummikub") renderRummikub(sh, room);
      else if (t === "jaipur") renderJaipur(sh, room);
      else if (t === "lost_cities") renderLostCities(sh, room);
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

  window.GameCompanionV20_DUEL1 = {
    createModule,
    create: createModule,
  };
})();
