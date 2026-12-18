(() => {
  "use strict";

  /* ==========================================================================
     星光游戏台 v0.20.0 — Arcade Bundle 2 (v20_arcade2)
     1. match3_duel    (星穹三消对战)  — 8x8 Glowing RPG Match-3 Canvas + 3 Skills
     2. neon_snake     (光轮贪吃蛇)    — 20x16 60fps Interpolated Light-Cycle Arena
     3. starlight_zuma (星轨祖玛)      — Cubic Bezier Spiral + Vortex + Rollback
     4. memory_duel    (技能记忆翻牌)  — 6x6 3D Tarot Flip + 18 SVG Constellations
     Strict CSP: Pure DOM createElement / createElementNS, zero inline styling
     ========================================================================== */

  const V20_ARCADE2_GAMES = [
    "match3_duel",
    "neon_snake",
    "starlight_zuma",
    "memory_duel",
  ];

  const SVG_NS = "http://www.w3.org/2000/svg";

  const GAME_META = {
    match3_duel: {
      title: "星穹三消对战",
      kicker: "CONSTELLATION LXXXVI · GEMMAE BELLUM",
      subtitle: "8×8 共享宝石盘 · 四消连动与星灵技能攻防",
      desc: "共享 8×8 星穹宝石棋盘的回合制 RPG 三消对决！消除星焰攻敌、星泉蓄魔、星盾护体、星露疗伤、星核爆发；单次四连及以上立即赢得额外回合，消耗星力释放三大星灵绝技不结束回合！",
      rules: [
        "点击或拖动滑动相邻两颗宝石进行交换，形成横/纵 3 连即可消除并触发连锁掉落。",
        "星焰(红) 3 伤害 · 星泉(蓝) +5 星力 · 星盾(金) +3 护盾 · 星露(绿) +3 生命 · 星核(紫) 4 伤害 + 3 星力。",
        "达成 4 连及以上消除立即获得额外回合！连锁掉落每次提升倍率（最高 ×3.0）。",
        "三大技能（星焰爆裂 40 魔、星轨激光 55 魔、星盾脉冲 35 魔）施放后不结束回合，每回合各限用 1 次。",
      ],
    },
    neon_snake: {
      title: "光轮贪吃蛇",
      kicker: "CONSTELLATION LXXXVII · SERPENS LUCIS",
      subtitle: "20×16 霓虹光轨场 · 五局三胜抢食星果与围堵封杀",
      desc: "在 20×16 霓虹光轮竞技场中与星穹对手同步驰骋！五局三胜制（先赢 3 局夺冠），抢食普通星果 (+10) 与黄金星果 (+25 并触发 8 步加速红利)，用修长光尾封锁对手路线！",
      rules: [
        "使用键盘 WASD / 方向键、下方触控方向键或画布滑动控制青色光轮转向（不可直接 180° 掉头）。",
        "空格 / P 键随时暂停或启动光轮；可切换慢速 / 标准 / 极速节奏，也可单步推进。",
        "普通星果 +10 分，黄金星果 +25 分且赋予 8 步星辉加速红利（期间吃果额外 +5 分）。",
        "撞墙、自撞尾迹或撞上对手光尾即判该回合出局，率先赢下 3 回合即可摘得总冠军！",
      ],
    },
    starlight_zuma: {
      title: "星轨祖玛",
      kicker: "CONSTELLATION LXXXVIII · ORBITA ZUMA",
      subtitle: "螺旋星轨发射 · 磁吸回退连锁与黑洞阻击",
      desc: "操控中央星轨炮台向螺旋星座轨道上的星珠长链精准嵌射！凑齐 3 颗以上同色星珠即可引爆并回退星链，若断口两端同色将触发磁吸回退连环爆破（×2 / ×3 / ×4）！",
      rules: [
        "移动鼠标或手指瞄准螺旋轨道上的目标插槽，点击或轻触即可发射当前星珠。",
        "点击中央炮台、右键画布、按空格/R 或点击「切换星珠」可自由互换当前珠与下一珠。",
        "触发 ×2 及以上磁吸回退连消时，对决模式下将向对手轨道发送黑洞加速冲击！",
        "清空全部星珠立即获胜 (+500 清屏分)；若星珠坠入黑洞漩涡即告败北（对决限 25 发比高分）。",
      ],
    },
    memory_duel: {
      title: "技能记忆翻牌",
      kicker: "CONSTELLATION LXXXIX · MEMORIA ASTRORUM",
      subtitle: "6×6 十八星象配对 · 连击加分与星视乱流战术卡",
      desc: "36 张塔罗星象牌暗藏 18 对黄道与星穹纹章！轮流翻开两张星牌寻找配对，成功配对得 10 分并获额外回合，连击额外 +2 分；巧用星眼透视、乱流洗牌与双倍星辉扭转战局！",
      rules: [
        "轮流点击翻开 2 张未配对星牌：配对成功获得 +10 分并立即获得额外回合！",
        "连续配对（2 连击及以上）每次额外奖励 +2 连击分；未配对则短暂展示后盖回并换手。",
        "星眼透视：暗中窥探 3 张未翻星牌（仅自己可见）；乱流洗牌：随机错位 6 张未翻星牌并扰乱对手记忆。",
        "双倍星辉：本回合下一次成功配对获得双倍积分！三张技能牌每局各限使用 1 次。",
      ],
    },
  };

  /* ---------- Match-3 Palette & Skill Specs ---------- */

  const M3_GEMS = {
    crimson: { name: "星焰", short: "3伤", fill: "#ef4444", hi: "#fecaca", deep: "#991b1b", glow: "rgba(239, 68, 68, 0.55)" },
    azure:   { name: "星泉", short: "+5魔", fill: "#38bdf8", hi: "#e0f2fe", deep: "#075985", glow: "rgba(56, 189, 248, 0.55)" },
    gold:    { name: "星盾", short: "+3盾", fill: "#f59e0b", hi: "#fef3c7", deep: "#92400e", glow: "rgba(245, 158, 11, 0.55)" },
    emerald: { name: "星露", short: "+3命", fill: "#10b981", hi: "#d1fae5", deep: "#065f46", glow: "rgba(16, 185, 129, 0.55)" },
    violet:  { name: "星核", short: "4伤3魔", fill: "#a855f7", hi: "#f3e8ff", deep: "#581c87", glow: "rgba(168, 85, 247, 0.55)" },
  };

  const M3_SKILL_ORDER = [
    { id: "nova_blast", label: "星焰爆裂", engineName: "新星冲击", cost: 40, cls: "is-nova", brief: "无视护盾造成 24 穿透伤害（不结束回合）" },
    { id: "star_beam",  label: "星轨激光", engineName: "星束贯通", cost: 55, cls: "is-beam", brief: "选取目标格清除整行整列并收集全部效果" },
    { id: "aegis_pulse", label: "星盾脉冲", engineName: "圣盾脉冲", cost: 35, cls: "is-aegis", brief: "立刻获得 +18 护盾并恢复 +12 生命" },
  ];

  /* ---------- Zuma Orb Visual Palette ---------- */

  const ZUMA_ORBS = {
    ruby:     { name: "红曜星珠", fill: "#ef4444", hi: "#fecaca", deep: "#991b1b", glow: "rgba(239, 68, 68, 0.60)", glyph: "◆" },
    sapphire: { name: "蓝星曜珠", fill: "#38bdf8", hi: "#e0f2fe", deep: "#0369a1", glow: "rgba(56, 189, 248, 0.60)", glyph: "☽" },
    emerald:  { name: "翠芒星珠", fill: "#10b981", hi: "#d1fae5", deep: "#065f46", glow: "rgba(16, 185, 129, 0.60)", glyph: "✦" },
    amber:    { name: "金辉星珠", fill: "#f59e0b", hi: "#fef08a", deep: "#92400e", glow: "rgba(245, 158, 11, 0.60)", glyph: "▲" },
    amethyst: { name: "紫晶星珠", fill: "#a855f7", hi: "#f3e8ff", deep: "#581c87", glow: "rgba(168, 85, 247, 0.60)", glyph: "❖" },
  };

  /* ---------- Neon Snake Constants ---------- */

  const SN_OPPOSITE = { U: "D", D: "U", L: "R", R: "L" };
  const SN_PACES = [
    { id: "slow", label: "慢速", ms: 280 },
    { id: "normal", label: "标准", ms: 195 },
    { id: "fast", label: "极速", ms: 135 },
  ];
  const SN_DEATH_ZH = {
    wall: "撞击光壁",
    self: "自撞光尾",
    opponent_body: "撞上对手光尾",
    head_on: "迎头对撞",
  };

  /* ---------- Memory Duel 18 Custom Crisp SVG Constellation Emblems ---------- */

  const MEM_SYMBOLS = {
    aries: {
      name: "白羊星纹", color: "#f43f5e",
      paths: ["M12 20 C12 10 22 10 24 22 C26 10 36 10 36 20", "M24 22 L24 39"],
      stars: [[12, 20], [18, 12], [24, 22], [30, 12], [36, 20], [24, 39]],
    },
    taurus: {
      name: "金牛星纹", color: "#f97316",
      paths: ["M11 12 C14 21 34 21 37 12", "M24 21 A9 9 0 1 0 24 39 A9 9 0 1 0 24 21"],
      stars: [[11, 12], [18, 19], [30, 19], [37, 12], [24, 30], [24, 39]],
    },
    gemini: {
      name: "双子星纹", color: "#eab308",
      paths: ["M12 12 Q24 16 36 12", "M12 36 Q24 32 36 36", "M18 14 L18 34", "M30 14 L30 34"],
      stars: [[12, 12], [18, 14], [30, 14], [36, 12], [18, 34], [30, 34]],
    },
    cancer: {
      name: "巨蟹星纹", color: "#84cc16",
      paths: ["M14 18 C20 11 32 13 36 20", "M34 30 C28 37 16 35 12 28"],
      circles: [[14, 18, 4.2], [34, 30, 4.2]],
      stars: [[14, 18], [24, 14], [36, 20], [34, 30], [24, 34], [12, 28]],
    },
    leo: {
      name: "狮子星纹", color: "#f59e0b",
      paths: ["M14 31 A5 5 0 1 1 20 26 C22 14 34 12 33 23 C32 30 27 33 34 37"],
      stars: [[14, 31], [20, 22], [27, 14], [33, 22], [29, 32], [35, 37]],
    },
    virgo: {
      name: "室女星纹", color: "#10b981",
      paths: ["M11 15 L14 34", "M14 18 Q18 12 21 18 L21 33", "M21 18 Q25 12 28 18 L28 33", "M28 19 Q36 14 35 24 Q33 32 23 36", "M28 29 L37 37"],
      stars: [[11, 15], [21, 17], [28, 18], [35, 23], [24, 35], [37, 37]],
    },
    libra: {
      name: "天秤星纹", color: "#14b8a6",
      paths: ["M10 34 L38 34", "M10 27 L17 27 A7 7 0 0 1 31 27 L38 27", "M24 11 L24 20"],
      stars: [[24, 11], [17, 27], [31, 27], [10, 34], [38, 34]],
    },
    scorpio: {
      name: "天蝎星纹", color: "#ec4899",
      paths: ["M10 15 L13 33", "M13 18 Q17 12 20 18 L20 33", "M20 18 Q24 12 27 18 L27 32 Q28 38 35 34 L38 30", "M34 29 L38 30 L37 34"],
      stars: [[10, 15], [20, 17], [27, 18], [28, 35], [38, 30]],
    },
    sagittarius: {
      name: "射手星纹", color: "#6366f1",
      paths: ["M12 36 L36 12", "M25 12 L36 12 L36 23", "M14 23 L25 34"],
      stars: [[12, 36], [20, 28], [28, 20], [36, 12], [25, 12], [36, 23]],
    },
    capricorn: {
      name: "摩羯星纹", color: "#8b5cf6",
      paths: ["M10 16 L18 33 L26 17 C31 15 36 21 32 27 C29 31 35 36 38 31"],
      circles: [[32, 32, 4.2]],
      stars: [[10, 16], [18, 33], [26, 17], [34, 23], [32, 32]],
    },
    aquarius: {
      name: "水瓶星纹", color: "#06b6d4",
      paths: ["M9 20 L15 14 L21 20 L27 14 L33 20 L39 14", "M9 32 L15 26 L21 32 L27 26 L33 32 L39 26"],
      stars: [[15, 14], [27, 14], [39, 14], [15, 26], [27, 26], [39, 26]],
    },
    pisces: {
      name: "双鱼星纹", color: "#3b82f6",
      paths: ["M13 11 Q21 24 13 37", "M35 11 Q27 24 35 37", "M12 24 L36 24"],
      stars: [[13, 11], [35, 11], [17, 24], [31, 24], [13, 37], [35, 37]],
    },
    orion: {
      name: "猎户星环", color: "#38bdf8",
      paths: ["M14 11 L34 13 L29 24 L35 37 L13 35 L19 24 Z", "M19 24 L24 24 L29 24"],
      stars: [[14, 11], [34, 13], [19, 24], [24, 24], [29, 24], [13, 35], [35, 37]],
    },
    lyra: {
      name: "天琴星弦", color: "#c084fc",
      paths: ["M24 10 L33 19 L28 36 L20 36 L15 19 Z", "M21 17 L21 35", "M27 17 L27 35"],
      stars: [[24, 10], [15, 19], [33, 19], [20, 36], [28, 36]],
    },
    cygnus: {
      name: "天鹅星翼", color: "#60a5fa",
      paths: ["M24 9 L24 39", "M9 21 L24 20 L39 21"],
      stars: [[24, 9], [24, 20], [9, 21], [39, 21], [24, 39]],
    },
    draco: {
      name: "天龙星核", color: "#a855f7",
      paths: ["M12 14 L20 11 L24 18 L15 21 Z", "M24 18 L34 23 L26 31 L36 37 L18 37"],
      stars: [[12, 14], [20, 11], [24, 18], [34, 23], [26, 31], [36, 37], [18, 37]],
    },
    phoenix: {
      name: "凤凰星焰", color: "#fb7185",
      paths: ["M24 9 L30 22 L39 18 L31 30 L24 39 L17 30 L9 18 L18 22 Z"],
      stars: [[24, 9], [39, 18], [31, 30], [24, 39], [17, 30], [9, 18], [24, 24]],
    },
    cassiopeia: {
      name: "仙后星冠", color: "#facc15",
      paths: ["M9 17 L16 33 L24 21 L32 33 L39 15"],
      stars: [[9, 17], [16, 33], [24, 21], [32, 33], [39, 15]],
    },
  };

  const MEM_SKILL_CARDS = [
    { id: "star_sight", label: "星眼透视", engineName: "星瞳透视", icon: "👁", desc: "透视 3 张未翻星牌（仅自己可见）" },
    { id: "shuffle_nebula", label: "乱流洗牌", engineName: "星云洗牌", icon: "🌀", desc: "错位 6 张未翻星牌，扰乱对手记忆" },
    { id: "double_star", label: "双倍星辉", engineName: "双星增幅", icon: "✦", desc: "本回合下次配对积分 ×2" },
  ];

  /* ---------- Pure DOM & SVG & Geometry Helpers ---------- */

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

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function isTypingTarget(target) {
    if (!target) return false;
    const tag = String(target.tagName || "").toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || Boolean(target.isContentEditable);
  }

  function prepCanvas(canvas, logicalW, logicalH) {
    if (!canvas) return null;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const tw = Math.round(logicalW * dpr);
    const th = Math.round(logicalH * dpr);
    if (canvas.width !== tw || canvas.height !== th) {
      canvas.width = tw;
      canvas.height = th;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return ctx;
  }

  function canvasPoint(canvas, ev, logicalW, logicalH) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    return {
      x: (ev.clientX - rect.left) * (logicalW / rect.width),
      y: (ev.clientY - rect.top) * (logicalH / rect.height),
    };
  }

  function roundRectPath(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function createSvgGauge(fillClass, ticks = []) {
    const row = el("div", "v20a2-gauge-row");
    const meta = el("div", "v20a2-gauge-meta");
    const lblEl = el("span", "v20a2-gauge-lbl", "");
    const valEl = el("span", "v20a2-gauge-val", "");
    meta.append(lblEl, valEl);

    const svg = svgEl("svg", {
      class: "v20a2-gauge-svg",
      viewBox: "0 0 200 10",
      preserveAspectRatio: "none",
      "aria-hidden": "true",
    });
    svg.appendChild(svgEl("rect", { class: "v20a2-bar-bg", x: 0, y: 0, width: 200, height: 10, rx: 3 }));
    const fillRect = svgEl("rect", { class: `v20a2-bar-fill ${fillClass}`, x: 0, y: 0, width: 0, height: 10, rx: 3 });
    svg.appendChild(fillRect);
    ticks.forEach((pct) => {
      svg.appendChild(svgEl("rect", { class: "v20a2-bar-tick", x: Math.round(pct * 2), y: 0, width: 1.5, height: 10 }));
    });
    row.append(meta, svg);
    return { row, lblEl, valEl, fillRect };
  }

  function updateSvgGauge(gauge, label, valueText, ratio, fillClassOverride) {
    gauge.lblEl.textContent = label;
    gauge.valEl.textContent = valueText;
    const w = Math.round(clamp(ratio, 0, 1) * 200);
    gauge.fillRect.setAttribute("width", String(w));
    if (fillClassOverride) {
      gauge.fillRect.setAttribute("class", `v20a2-bar-fill ${fillClassOverride}`);
    }
  }

  function createTarotBackSvg() {
    const svg = svgEl("svg", { class: "v20a2-tarot-back-svg", viewBox: "0 0 48 48", "aria-hidden": "true" });
    svg.appendChild(svgEl("circle", { cx: 24, cy: 24, r: 17, fill: "none", stroke: "#cfa962", "stroke-width": 1.3, "stroke-dasharray": "2.5 2.5" }));
    svg.appendChild(svgEl("circle", { cx: 24, cy: 24, r: 11, fill: "none", stroke: "#f7dfa6", "stroke-width": 1 }));
    svg.appendChild(svgEl("path", {
      d: "M24 5 L27 21 L43 24 L27 27 L24 43 L21 27 L5 24 L21 21 Z",
      fill: "rgba(245, 216, 150, 0.24)",
      stroke: "#f5d896",
      "stroke-width": 1.2,
      "stroke-linejoin": "round",
    }));
    svg.appendChild(svgEl("circle", { cx: 24, cy: 24, r: 2.4, fill: "#fef08a" }));
    return svg;
  }

  function createConstellationSvg(symbolId, isLight) {
    const spec = MEM_SYMBOLS[symbolId] || MEM_SYMBOLS.orion;
    const strokeCol = spec.color || "#38bdf8";
    const starFill = isLight ? "#1c243b" : "#fff8eb";
    const svg = svgEl("svg", { class: "v20a2-constellation-svg", viewBox: "0 0 48 48", "aria-hidden": "true" });

    // Subtle zodiac halo ring
    svg.appendChild(svgEl("circle", {
      cx: 24,
      cy: 24,
      r: 20,
      fill: "none",
      stroke: strokeCol,
      "stroke-width": 0.9,
      "stroke-opacity": isLight ? 0.34 : 0.28,
      "stroke-dasharray": "3 3",
    }));

    // Constellation strokes
    (spec.paths || []).forEach((d) => {
      svg.appendChild(svgEl("path", {
        d,
        fill: "none",
        stroke: strokeCol,
        "stroke-width": 2.4,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
      }));
    });

    (spec.circles || []).forEach(([cx, cy, r]) => {
      svg.appendChild(svgEl("circle", {
        cx,
        cy,
        r,
        fill: "none",
        stroke: strokeCol,
        "stroke-width": 2.2,
      }));
    });

    // Luminous star vertices
    (spec.stars || []).forEach(([sx, sy], idx) => {
      svg.appendChild(svgEl("circle", {
        cx: sx,
        cy: sy,
        r: idx === 0 ? 3.2 : 2.3,
        fill: strokeCol,
        "fill-opacity": 0.32,
      }));
      svg.appendChild(svgEl("circle", {
        cx: sx,
        cy: sy,
        r: idx === 0 ? 1.8 : 1.35,
        fill: starFill,
      }));
    });
    return svg;
  }

  /* ---------- Match-3 Client Legality & Hint Mirror ---------- */

  function m3HasMatchAt(board, r, c) {
    const n = board.length;
    const gem = board[r]?.[c];
    if (!gem) return false;
    let cnt = 1;
    for (let cc = c - 1; cc >= 0 && board[r][cc] === gem; cc -= 1) cnt += 1;
    for (let cc = c + 1; cc < n && board[r][cc] === gem; cc += 1) cnt += 1;
    if (cnt >= 3) return true;
    cnt = 1;
    for (let rr = r - 1; rr >= 0 && board[rr][c] === gem; rr -= 1) cnt += 1;
    for (let rr = r + 1; rr < n && board[rr][c] === gem; rr += 1) cnt += 1;
    return cnt >= 3;
  }

  function m3SwapCreatesMatch(board, r1, c1, r2, c2) {
    if (!Array.isArray(board) || !board.length) return false;
    const n = board.length;
    if (r1 < 0 || r1 >= n || c1 < 0 || c1 >= n || r2 < 0 || r2 >= n || c2 < 0 || c2 >= n) return false;
    if (Math.abs(r1 - r2) + Math.abs(c1 - c2) !== 1) return false;
    if (board[r1][c1] === board[r2][c2]) return false;
    const clone = board.map((row) => row.slice());
    const tmp = clone[r1][c1];
    clone[r1][c1] = clone[r2][c2];
    clone[r2][c2] = tmp;
    return m3HasMatchAt(clone, r1, c1) || m3HasMatchAt(clone, r2, c2);
  }

  function m3FindBestHint(board) {
    if (!Array.isArray(board) || !board.length) return null;
    const n = board.length;
    let best = null;
    let bestScore = -1;

    const evalSwap = (r1, c1, r2, c2) => {
      if (board[r1][c1] === board[r2][c2]) return;
      const b = board.map((row) => row.slice());
      const tmp = b[r1][c1];
      b[r1][c1] = b[r2][c2];
      b[r2][c2] = tmp;
      if (!m3HasMatchAt(b, r1, c1) && !m3HasMatchAt(b, r2, c2)) return;

      let maxRun = 3;
      let val = 10;
      const checkPos = (r, c) => {
        const g = b[r][c];
        let h = 1;
        for (let cc = c - 1; cc >= 0 && b[r][cc] === g; cc -= 1) h += 1;
        for (let cc = c + 1; cc < n && b[r][cc] === g; cc += 1) h += 1;
        let v = 1;
        for (let rr = r - 1; rr >= 0 && b[rr][c] === g; rr -= 1) v += 1;
        for (let rr = r + 1; rr < n && b[rr][c] === g; rr += 1) v += 1;
        if (h >= 3) {
          maxRun = Math.max(maxRun, h);
          val += h * (g === "violet" || g === "crimson" ? 8 : 5);
        }
        if (v >= 3) {
          maxRun = Math.max(maxRun, v);
          val += v * (g === "violet" || g === "crimson" ? 8 : 5);
        }
      };
      checkPos(r1, c1);
      checkPos(r2, c2);
      if (maxRun >= 4) val += 100;
      if (val > bestScore) {
        bestScore = val;
        best = { r1, c1, r2, c2, extraTurn: maxRun >= 4 };
      }
    };

    for (let r = 0; r < n; r += 1) {
      for (let c = 0; c < n; c += 1) {
        if (c + 1 < n) evalSwap(r, c, r, c + 1);
        if (r + 1 < n) evalSwap(r, c, r + 1, c);
      }
    }
    return best;
  }

  /* ---------- Zuma Client Preview Simulator (for live reticle combo hint) ---------- */

  function zmPreviewCombo(orbs, shotColor, insertPos) {
    if (!Array.isArray(orbs)) return { maxCombo: 0, removed: 0 };
    const chain = orbs.map((o) => o.color);
    const pos = clamp(insertPos, 0, chain.length);
    chain.splice(pos, 0, shotColor);

    let left = pos;
    let right = pos;
    while (left > 0 && chain[left - 1] === shotColor) left -= 1;
    while (right + 1 < chain.length && chain[right + 1] === shotColor) right += 1;
    const runLen = right - left + 1;
    if (runLen < 3) return { maxCombo: 0, removed: 0 };

    let combo = 1;
    let removed = runLen;
    chain.splice(left, runLen);

    let junction = left;
    while (junction > 0 && junction < chain.length) {
      if (chain[junction - 1] !== chain[junction]) break;
      const col = chain[junction];
      let ml = junction - 1;
      let mr = junction;
      while (ml > 0 && chain[ml - 1] === col) ml -= 1;
      while (mr + 1 < chain.length && chain[mr + 1] === col) mr += 1;
      const mlen = mr - ml + 1;
      if (mlen < 3) break;
      combo += 1;
      removed += mlen;
      chain.splice(ml, mlen);
      junction = ml;
    }
    return { maxCombo: combo, removed };
  }

  /* ==========================================================================
     Module Factory
     ========================================================================== */

  function createModule(host) {
    let busy = false;
    let activeMountedGame = "";
    let mountedRefs = null;
    let celebratedKey = "";
    let fxBannerTimer = 0;
    let resignTimer = 0;
    let keyListenerAttached = false;
    const trackedTimers = new Set();

    const setupOpts = {
      match3_duel: { mode: "duel" },
      neon_snake: { mode: "duel" },
      starlight_zuma: { mode: "duel" },
      memory_duel: { mode: "duel" },
    };

    const renderKeys = {
      match3_duel: "",
      neon_snake: "",
      starlight_zuma: "",
      memory_duel: "",
    };

    const resignConfirm = {
      match3_duel: false,
      neon_snake: false,
      starlight_zuma: false,
      memory_duel: false,
    };

    /* ---------- 1. Match-3 Local State ---------- */
    const M3_W = 512;
    const M3_H = 512;
    const M3_PAD = 16;
    const M3_CELL = 60;

    const m3State = {
      roomKey: "",
      selected: null,       // { r, c }
      hoverCell: null,      // { r, c }
      aimingBeam: false,
      pointerDown: null,    // { r, c, x, y, swiped }
      hintSwap: null,       // { r1, c1, r2, c2, extraTurn, until }
      bounce: null,         // { r1, c1, r2, c2, start }
      lastAnimKey: "",
      lastMoveCount: 0,
      prevBoard: null,
      prevHumanHp: null,
      prevBotHp: null,
      animBoard: null,
      cascadeQueue: [],
      activeStep: null,
      stepStart: 0,
      particles: [],
      popups: [],
      rings: [],
      beams: [],
      rafId: 0,
      lastTs: 0,
    };

    /* ---------- 2. Neon Snake Local State ---------- */
    const SN_W = 640;
    const SN_H = 512;
    const SN_CELL = 32;

    const snState = {
      roomKey: "",
      running: false,
      inFlight: false,
      paceId: "normal",
      paceMs: 195,
      tickTimer: 0,
      dirQueue: [],
      prevSnakes: null,
      currSnakes: null,
      lastMoveKey: "",
      lastTickAt: 0,
      lastKoKey: "",
      koFlash: 0,
      particles: [],
      popups: [],
      swipeStart: null,
      rafId: 0,
      lastTs: 0,
    };

    /* ---------- 3. Starlight Zuma Local State ---------- */
    const ZM_W = 600;
    const ZM_H = 500;
    const ZM_PAD = 26;

    const zmState = {
      roomKey: "",
      aimAngle: -Math.PI / 2,
      pointerPos: null,     // { x, y }
      hoverTarget: null,    // { index, side, x, y, insertPos, preview }
      prevOrbPos: new Map(), // orb.id -> { x, y }
      currOrbPos: new Map(), // orb.id -> { x, y }
      lerpStart: 0,
      lastShotKey: "",
      lastFxMove: -1,
      prevHumanScore: 0,
      awaitingShotRes: false,
      projectile: null,     // { sx, sy, tx, ty, color, start, dur }
      particles: [],
      arcs: [],
      banners: [],
      rafId: 0,
      lastTs: 0,
    };

    /* ---------- 4. Memory Duel Local State ---------- */
    const memState = {
      roomKey: "",
      lastMismatchMove: -1,
      mismatchReveal: null, // { moveCount, map: { [idx]: symbol } }
      mismatchTimer: 0,
      lastShuffleSig: "",
      shuffleSet: new Set(),
      shuffleTimer: 0,
      lastMatchSig: "",
      justMatchedSet: new Set(),
      matchTimer: 0,
      cardRefs: [],         // 36 persistent button/front/peek DOM nodes
      cardSymCache: [],     // cached symbolId rendered on front
      cardPeekCache: [],    // cached peek symbolId rendered on back
      cardThemeCache: "",
    };

    /* ---------- Shared Utilities & Timers ---------- */

    function getSfx() {
      const sfx = host?.soundFX || host?.SoundFX;
      if (sfx) return sfx;
      if (typeof host?.playSfx === "function") {
        return {
          click: () => host.playSfx("click"),
          chime: () => host.playSfx("chime"),
          win: () => host.playSfx("win"),
          error: () => host.playSfx("error"),
        };
      }
      return {};
    }

    function getTheme() {
      if (typeof host?.getTheme === "function") return host.getTheme();
      if (typeof host?.isDarkTheme === "function") return host.isDarkTheme() ? "dark" : "light";
      return document.documentElement?.getAttribute?.("data-theme") === "light" ? "light" : "dark";
    }

    function isLightTheme() {
      return getTheme() === "light";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function getBotName() {
      return host?.botDisplayName?.() || host?.botName?.() || "星穹对手";
    }

    function addTrackedTimer(fn, ms) {
      const id = window.setTimeout(() => {
        trackedTimers.delete(id);
        fn();
      }, ms);
      trackedTimers.add(id);
      return id;
    }

    function clearTrackedTimer(id) {
      if (!id) return 0;
      window.clearTimeout(id);
      trackedTimers.delete(id);
      return 0;
    }

    function clearAllTrackedTimers() {
      trackedTimers.forEach((id) => window.clearTimeout(id));
      trackedTimers.clear();
    }

    function visitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room?.is_player ? 1 : 0}:${room?.player_confirmed ? 1 : 0}:${room?.admin_room ? 1 : 0}:${vs.length}`;
    }

    function flashStageBanner(text, durationMs = 2400) {
      const bannerEl = mountedRefs?.fxBanner;
      if (!bannerEl || !text) return;
      fxBannerTimer = clearTrackedTimer(fxBannerTimer);
      bannerEl.textContent = text;
      bannerEl.hidden = false;
      fxBannerTimer = addTrackedTimer(() => {
        if (bannerEl) bannerEl.hidden = true;
        fxBannerTimer = 0;
      }, durationMs);
    }

    function armResignReset(gameType) {
      resignTimer = clearTrackedTimer(resignTimer);
      resignTimer = addTrackedTimer(() => {
        resignConfirm[gameType] = false;
        renderKeys[gameType] = "";
        resignTimer = 0;
        render();
      }, 4000);
    }

    function roomKeyOf(room) {
      return String(room?.room_id || room?.id || "");
    }

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${roomKeyOf(room)}:${room.game_type}:${g.seq || g.move_count || 0}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      if (g.winner === "human") {
        host?.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    /* ---------- Network Action Helpers ---------- */

    async function sendV20Action(payload, errFallback = "操作失败", opts = {}) {
      if (busy && !opts.allowConcurrent) return null;
      const token = host?.getVisitorToken?.();
      if (!token) {
        if (!opts.quietError) host?.showToast?.("尚未获取访客身份，请稍候重试");
        return null;
      }
      const manageBusy = !opts.silentBusy;
      if (manageBusy) {
        busy = true;
        if (activeMountedGame) renderKeys[activeMountedGame] = "";
        render();
      }
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action(payload);
        } else if (typeof host?.request === "function") {
          data = await host.request("POST", "v20/action", {
            visitor_token: token,
            ...payload,
          });
        }
        if (data?.room) {
          if (host?.getRoom?.() !== data.room) {
            host?.setRoom?.(data.room);
          }
          if (typeof host?.render === "function") host.render();
          else host?.requestRender?.();
        } else if (typeof host?.loadState === "function" && typeof host?.postV20Action !== "function") {
          await host.loadState();
        }
        return data;
      } catch (err) {
        if (!opts.quietError) {
          host?.showToast?.(err?.message || errFallback);
        }
        return null;
      } finally {
        if (manageBusy) {
          busy = false;
          if (activeMountedGame) renderKeys[activeMountedGame] = "";
          render();
        }
      }
    }

    function getStartPayload(arg) {
      const gameType = typeof arg === "string" ? arg : arg?.game_type;
      if (!gameType || !V20_ARCADE2_GAMES.includes(gameType)) return {};
      const opts = { ...(setupOpts[gameType] || { mode: "duel" }) };
      return {
        ...opts,
        options: { ...opts },
      };
    }

    async function startGameFromSetup(gameType) {
      if (busy) return;
      const token = host?.getVisitorToken?.();
      if (!token) {
        host?.showToast?.("尚未获取访客身份，请稍候重试");
        return;
      }
      busy = true;
      renderKeys[gameType] = "";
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
        host?.showToast?.(err?.message || "开始对局失败");
      } finally {
        busy = false;
        renderKeys[gameType] = "";
        render();
      }
    }

    async function claimSeat() {
      if (busy) return;
      const room = host?.getRoom?.();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host?.showToast?.("请先在聊天窗口发送绑定令牌确认玩家身份");
        return;
      }
      busy = true;
      if (activeMountedGame) renderKeys[activeMountedGame] = "";
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken?.(),
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
        host?.showToast?.("已入座玩家席！");
      } catch (err) {
        host?.showToast?.(err?.message || "加入玩家席失败");
      } finally {
        busy = false;
        if (activeMountedGame) renderKeys[activeMountedGame] = "";
        render();
      }
    }

    async function requestRematch() {
      if (busy) return;
      const token = host?.getVisitorToken?.();
      if (!token) return;
      busy = true;
      try {
        stopAllEffects();
        resetPerGameTransient();
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "重新开局失败");
      } finally {
        busy = false;
        if (activeMountedGame) renderKeys[activeMountedGame] = "";
        render();
      }
    }

    /* ---------- Global Keyboard Lifecycle ---------- */

    function attachKeyListener() {
      if (keyListenerAttached) return;
      window.addEventListener("keydown", onGlobalKeyDown);
      keyListenerAttached = true;
    }

    function detachKeyListener() {
      if (!keyListenerAttached) return;
      window.removeEventListener("keydown", onGlobalKeyDown);
      keyListenerAttached = false;
    }

    /* ---------- Shared Shell Builder (#v20Stage) ---------- */

    function ensureShell(gameType, buildBodyFn) {
      const stage = document.getElementById("v20Stage");
      if (!stage) return null;
      const sameOwner = stage.dataset.v20Owner === "v20_arcade2"
        && stage.dataset.v20Game === gameType
        && activeMountedGame === gameType
        && mountedRefs
        && stage.contains(mountedRefs.root);

      if (sameOwner) {
        stage.hidden = false;
        attachKeyListener();
        return mountedRefs;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.hidden = false;
      stage.dataset.v20Owner = "v20_arcade2";
      stage.dataset.v20Game = gameType;
      attachKeyListener();

      const meta = GAME_META[gameType];
      const root = el("div", `v20a2-root v20a2-game-${gameType}`);
      root.dataset.game = gameType;

      const header = el("header", "v20a2-header");
      const copy = el("div", "v20a2-header-copy");
      copy.append(
        el("span", "v20a2-kicker", meta.kicker),
        el("h2", "v20a2-title", meta.title),
        el("p", "v20a2-subtitle", meta.subtitle),
      );
      const pillsEl = el("div", "v20a2-pills");
      header.append(copy, pillsEl);

      const fxBanner = el("div", "v20a2-fx-banner");
      fxBanner.hidden = true;

      const statusStrip = el("div", "v20a2-status-strip");
      const statusText = el("span", "v20a2-status-text", "");
      const statusBadge = el("span", "v20a2-pill is-gold", "");
      statusStrip.append(statusText, statusBadge);

      const body = el("div", "v20a2-body");
      const setupWrap = el("section", "v20a2-setup");
      const activeWrap = el("section", "v20a2-active");

      const finishBar = el("div", "v20a2-finish-bar");
      finishBar.hidden = true;
      const finishCopy = el("div", "v20a2-finish-copy");
      const finishTitle = el("div", "v20a2-finish-title");
      const finishSub = el("div", "v20a2-finish-sub");
      const finishStats = el("div", "v20a2-finish-stats");
      finishCopy.append(finishTitle, finishSub, finishStats);
      const rematchBtn = el("button", "v20a2-btn is-primary", "再来一局");
      rematchBtn.type = "button";
      rematchBtn.addEventListener("click", requestRematch);
      finishBar.append(finishCopy, rematchBtn);

      const rulesDrawer = el("details", "v20a2-rules-drawer");
      rulesDrawer.appendChild(el("summary", "", `✦ ${meta.title} 规则速览`));
      const rulesList = el("ul", "v20a2-rules-list");
      meta.rules.forEach((line) => rulesList.appendChild(el("li", "", line)));
      rulesDrawer.appendChild(rulesList);

      const historyBox = el("div", "v20a2-history-box");
      historyBox.appendChild(el("div", "v20a2-history-head", "星穹观测日志"));
      const historyList = el("div", "v20a2-history-list");
      historyBox.appendChild(historyList);

      body.append(setupWrap, finishBar, activeWrap, rulesDrawer, historyBox);
      root.append(header, fxBanner, statusStrip, body);
      stage.appendChild(root);

      const refs = {
        stage,
        root,
        pillsEl,
        fxBanner,
        statusStrip,
        statusText,
        statusBadge,
        body,
        setupWrap,
        activeWrap,
        finishBar,
        finishTitle,
        finishSub,
        finishStats,
        rematchBtn,
        rulesDrawer,
        historyBox,
        historyList,
      };
      buildBodyFn(refs);
      activeMountedGame = gameType;
      mountedRefs = refs;
      renderKeys[gameType] = "";
      return refs;
    }

    function setPills(pillsEl, items) {
      pillsEl.replaceChildren();
      items.forEach((it) => {
        if (!it || !it.text) return;
        pillsEl.appendChild(el("span", `v20a2-pill${it.cls ? ` ${it.cls}` : ""}`, it.text));
      });
    }

    function renderEventsLog(listEl, events) {
      listEl.replaceChildren();
      const arr = Array.isArray(events) ? events.slice(-10).reverse() : [];
      if (!arr.length) {
        listEl.appendChild(el("div", "v20a2-history-item", "等待星穹观测信号…"));
        return;
      }
      arr.forEach((ev) => {
        const cls = ev.kind === "finish"
          ? " is-finish"
          : (ev.actor === "human" ? " is-human" : (ev.actor === "bot" ? " is-bot" : ""));
        listEl.appendChild(el("div", `v20a2-history-item${cls}`, ev.text || ""));
      });
    }

    function buildSetupFooter(room, gameType, startLabel = "开启对局") {
      const actions = el("div", "v20a2-setup-actions");
      if (!room?.is_player && !room?.admin_room) {
        const joinBtn = el("button", "v20a2-btn is-gold", "入座玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || !room?.player_confirmed;
        joinBtn.addEventListener("click", claimSeat);
        actions.appendChild(joinBtn);
        if (!room?.player_confirmed) {
          actions.appendChild(el("span", "v20a2-subtitle", "请先在聊天窗口发送绑定令牌确认身份后入座。"));
        }
      }
      const startBtn = el("button", "v20a2-btn is-primary", startLabel);
      startBtn.type = "button";
      startBtn.disabled = busy || !room?.is_player;
      startBtn.addEventListener("click", () => startGameFromSetup(gameType));
      actions.appendChild(startBtn);
      return actions;
    }

    function makeResignButton(gameType) {
      const btn = el("button", "v20a2-btn is-sm is-danger", "认输");
      btn.type = "button";
      btn.addEventListener("click", () => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || busy) return;
        if (!resignConfirm[gameType]) {
          resignConfirm[gameType] = true;
          armResignReset(gameType);
          renderKeys[gameType] = "";
          render();
          return;
        }
        resignConfirm[gameType] = false;
        resignTimer = clearTrackedTimer(resignTimer);
        if (gameType === "neon_snake") snPause();
        sendV20Action({ action: "resign" }, "认输请求失败");
      });
      return btn;
    }

    function renderFinishBanner(refs, room, g, statsPills = []) {
      if (!g || !g.finished) {
        refs.finishBar.hidden = true;
        return;
      }
      maybeCelebrate(room, g);
      refs.finishBar.hidden = false;
      const title = g.winner === "human"
        ? "✦ 星穹凯旋 · 胜利！"
        : (g.winner === "draw" ? "✦ 星轨均衡 · 平局" : "✦ 对局终结 · 惜败");
      refs.finishTitle.textContent = title;
      refs.finishSub.textContent = g.status_text || "";
      refs.finishStats.replaceChildren();
      statsPills.forEach((p) => {
        if (p && p.text) {
          refs.finishStats.appendChild(el("span", `v20a2-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
        }
      });
      const isRematchPending = room?.status === "rematch_pending";
      const isClosed = room?.status === "closed";
      refs.rematchBtn.hidden = Boolean(isClosed);
      refs.rematchBtn.disabled = busy || !room?.is_player || isRematchPending || isClosed;
      refs.rematchBtn.textContent = isRematchPending ? "等待重新开局…" : "再来一局";
    }

    /* ========================================================================
       GAME 1: 星穹三消对战 (match3_duel)
       ======================================================================== */

    function m3ResetLocal() {
      if (m3State.rafId) {
        window.cancelAnimationFrame(m3State.rafId);
        m3State.rafId = 0;
      }
      m3State.roomKey = "";
      m3State.selected = null;
      m3State.hoverCell = null;
      m3State.aimingBeam = false;
      m3State.pointerDown = null;
      m3State.hintSwap = null;
      m3State.bounce = null;
      m3State.lastAnimKey = "";
      m3State.lastMoveCount = 0;
      m3State.prevBoard = null;
      m3State.prevHumanHp = null;
      m3State.prevBotHp = null;
      m3State.animBoard = null;
      m3State.cascadeQueue = [];
      m3State.activeStep = null;
      m3State.stepStart = 0;
      m3State.particles = [];
      m3State.popups = [];
      m3State.rings = [];
      m3State.beams = [];
    }

    function m3CellCenter(r, c) {
      return {
        x: M3_PAD + c * M3_CELL + M3_CELL / 2,
        y: M3_PAD + r * M3_CELL + M3_CELL / 2,
      };
    }

    function m3PointToCell(pt) {
      if (!pt) return null;
      const c = Math.floor((pt.x - M3_PAD) / M3_CELL);
      const r = Math.floor((pt.y - M3_PAD) / M3_CELL);
      if (r < 0 || r >= 8 || c < 0 || c >= 8) return null;
      return { r, c };
    }

    function m3SpawnGemBurst(r, c, gemId) {
      if (isLite()) return;
      const meta = M3_GEMS[gemId] || M3_GEMS.crimson;
      const { x, y } = m3CellCenter(r, c);
      for (let i = 0; i < 8; i += 1) {
        const ang = (Math.PI * 2 * i) / 8 + Math.random() * 0.5;
        const spd = 65 + Math.random() * 120;
        m3State.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 20,
          r: 2.5 + Math.random() * 2.5,
          color: i % 2 === 0 ? meta.hi : meta.fill,
          life: 0.45 + Math.random() * 0.25,
          maxLife: 0.7,
        });
      }
    }

    function m3PushPopup(x, y, text, color) {
      m3State.popups.push({ x, y, text, color, life: 1.15, maxLife: 1.15 });
    }

    function m3StartStepFx(step, actor) {
      if (!step) return;
      const isHuman = actor === "human";
      const cells = Array.isArray(step.matched_cells) ? step.matched_cells : [];
      let sumX = 0;
      let sumY = 0;
      cells.forEach(([r, c]) => {
        const gem = m3State.animBoard?.[r]?.[c] || "gold";
        m3SpawnGemBurst(r, c, gem);
        const ctr = m3CellCenter(r, c);
        sumX += ctr.x;
        sumY += ctr.y;
      });
      const cx = cells.length ? sumX / cells.length : M3_W / 2;
      const cy = cells.length ? sumY / cells.length : M3_H / 2;

      if (step.skill === "star_beam" && Array.isArray(step.target)) {
        const [tr, tc] = step.target;
        const ctr = m3CellCenter(tr, tc);
        m3State.beams.push({ x: ctr.x, y: ctr.y, life: 0.55, maxLife: 0.55 });
        m3PushPopup(ctr.x, ctr.y - 16, "⚡ 星轨激光!", "#38bdf8");
      } else if (step.skill === "nova_blast") {
        m3State.rings.push({ x: M3_W / 2, y: M3_H / 2, r: 22, maxR: 230, color: "#ef4444", life: 0.65, maxLife: 0.65 });
        m3PushPopup(M3_W / 2, M3_H / 2 - 12, "☄ 星焰爆裂 -24 穿透!", "#fca5a5");
      } else if (step.skill === "aegis_pulse") {
        m3State.rings.push({ x: M3_W / 2, y: M3_H / 2, r: 24, maxR: 210, color: "#10b981", life: 0.65, maxLife: 0.65 });
        m3PushPopup(M3_W / 2, M3_H / 2 - 12, "🛡 星盾脉冲 +18盾 +12命!", "#6ee7b7");
      } else if (step.kind === "reshuffle") {
        m3PushPopup(M3_W / 2, M3_H / 2, "✦ 星盘重排!", "#f5d896");
      }

      const eff = step.effects || {};
      let dy = 0;
      const dmg = Number(eff.damage || 0);
      const pierce = Number(eff.piercing_damage || 0);
      if (dmg > 0) {
        m3PushPopup(cx, cy - 10 - dy, `${isHuman ? "⚔" : "💥"} -${dmg} 伤`, "#f87171");
        dy += 22;
      } else if (pierce > 0 && step.skill !== "nova_blast") {
        m3PushPopup(cx, cy - 10 - dy, `☄ -${pierce} 穿透`, "#fca5a5");
        dy += 22;
      }
      if (Number(eff.mana_gain || 0) > 0) {
        m3PushPopup(cx, cy - 10 - dy, `+${eff.mana_gain} 星力`, "#7dd3fc");
        dy += 20;
      }
      if (Number(eff.shield_gain || 0) > 0 && step.skill !== "aegis_pulse") {
        m3PushPopup(cx, cy - 10 - dy, `+${eff.shield_gain} 护盾`, "#fde68a");
        dy += 20;
      }
      if (Number(eff.heal || 0) > 0 && step.skill !== "aegis_pulse") {
        m3PushPopup(cx, cy - 10 - dy, `+${eff.heal} 生命`, "#6ee7b7");
        dy += 20;
      }
      if (step.extra_turn) {
        m3PushPopup(M3_W / 2, 76, "✦ 四连触发 · 额外回合！", "#f7dfa6");
      } else if (Number(step.multiplier || 1) > 1.01) {
        m3PushPopup(cx, cy + 20, `×${Number(step.multiplier).toFixed(2)} 连锁!`, "#e9d5ff");
      }
    }

    function m3ShouldAnimate() {
      if (activeMountedGame !== "match3_duel" || !mountedRefs?.m3) return false;
      if (m3State.bounce) return true;
      if (m3State.activeStep || m3State.cascadeQueue.length > 0) return true;
      if (m3State.particles.length > 0 || m3State.popups.length > 0 || m3State.rings.length > 0 || m3State.beams.length > 0) return true;
      if (!isLite() && (m3State.selected || m3State.aimingBeam || (m3State.hintSwap && performance.now() < m3State.hintSwap.until))) {
        return true;
      }
      return false;
    }

    function m3EnsureLoop() {
      if (m3State.rafId || !m3ShouldAnimate()) return;
      m3State.lastTs = performance.now();
      const tick = (now) => {
        if (activeMountedGame !== "match3_duel" || !mountedRefs?.m3) {
          m3State.rafId = 0;
          return;
        }
        const dt = Math.min(0.05, Math.max(0.001, (now - m3State.lastTs) / 1000));
        m3State.lastTs = now;

        // Advance cascade queue
        const stepDur = isLite() ? 160 : 340;
        if (!m3State.activeStep && m3State.cascadeQueue.length > 0) {
          const next = m3State.cascadeQueue.shift();
          m3State.activeStep = next;
          m3State.stepStart = now;
          m3StartStepFx(next.step, next.actor);
        } else if (m3State.activeStep && now - m3State.stepStart >= stepDur) {
          if (Array.isArray(m3State.activeStep.step?.board_after)) {
            m3State.animBoard = m3State.activeStep.step.board_after.map((row) => row.slice());
          }
          m3State.activeStep = null;
          if (m3State.cascadeQueue.length === 0) {
            m3State.animBoard = null;
          }
        }

        // Expire bounce & hint
        if (m3State.bounce && now - m3State.bounce.start >= 280) {
          m3State.bounce = null;
        }
        if (m3State.hintSwap && now >= m3State.hintSwap.until) {
          m3State.hintSwap = null;
        }

        // Update particles, popups, rings, beams
        for (let i = m3State.particles.length - 1; i >= 0; i -= 1) {
          const p = m3State.particles[i];
          p.life -= dt;
          if (p.life <= 0) {
            m3State.particles.splice(i, 1);
            continue;
          }
          p.x += p.vx * dt;
          p.y += p.vy * dt;
          p.vy += 260 * dt;
        }
        for (let i = m3State.popups.length - 1; i >= 0; i -= 1) {
          const p = m3State.popups[i];
          p.life -= dt;
          p.y -= 34 * dt;
          if (p.life <= 0) m3State.popups.splice(i, 1);
        }
        for (let i = m3State.rings.length - 1; i >= 0; i -= 1) {
          const rg = m3State.rings[i];
          rg.life -= dt;
          if (rg.life <= 0) m3State.rings.splice(i, 1);
        }
        for (let i = m3State.beams.length - 1; i >= 0; i -= 1) {
          const bm = m3State.beams[i];
          bm.life -= dt;
          if (bm.life <= 0) m3State.beams.splice(i, 1);
        }

        drawMatch3Canvas(host?.getRoom?.()?.game, now);
        if (!m3ShouldAnimate()) {
          m3State.rafId = 0;
          return;
        }
        m3State.rafId = window.requestAnimationFrame(tick);
      };
      m3State.rafId = window.requestAnimationFrame(tick);
    }

    function drawFacetedGem(ctx, cx, cy, rad, gemId, scale = 1) {
      const g = M3_GEMS[gemId] || M3_GEMS.crimson;
      const r = rad * scale;
      ctx.save();
      ctx.translate(cx, cy);

      // Soft ambient aura
      const aura = ctx.createRadialGradient(0, 0, r * 0.2, 0, 0, r * 1.15);
      aura.addColorStop(0, g.glow);
      aura.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = aura;
      ctx.beginPath();
      ctx.arc(0, 0, r * 1.15, 0, Math.PI * 2);
      ctx.fill();

      // Main faceted shape (distinct geometry per gem for clarity!)
      const grad = ctx.createRadialGradient(-r * 0.28, -r * 0.32, r * 0.12, 0, 0, r * 1.05);
      grad.addColorStop(0, g.hi);
      grad.addColorStop(0.45, g.fill);
      grad.addColorStop(1, g.deep);
      ctx.fillStyle = grad;
      ctx.strokeStyle = g.hi;
      ctx.lineWidth = 1.6;
      ctx.lineJoin = "round";

      ctx.beginPath();
      if (gemId === "crimson") {
        // Ruby Flame Diamond
        ctx.moveTo(0, -r * 0.96);
        ctx.lineTo(r * 0.84, 0);
        ctx.lineTo(0, r * 0.96);
        ctx.lineTo(-r * 0.84, 0);
      } else if (gemId === "azure") {
        // Sapphire Octagon Drop
        for (let i = 0; i < 8; i += 1) {
          const a = (Math.PI / 8) + (Math.PI * 2 * i) / 8;
          const px = Math.cos(a) * r * 0.88;
          const py = Math.sin(a) * r * 0.88;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
      } else if (gemId === "gold") {
        // Topaz Hexagon Shield
        for (let i = 0; i < 6; i += 1) {
          const a = -Math.PI / 2 + (Math.PI * 2 * i) / 6;
          const px = Math.cos(a) * r * 0.90;
          const py = Math.sin(a) * r * 0.90;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
      } else if (gemId === "emerald") {
        // Emerald Cut Rounded Square
        const k = r * 0.78;
        const ch = r * 0.26;
        ctx.moveTo(-k + ch, -k);
        ctx.lineTo(k - ch, -k);
        ctx.lineTo(k, -k + ch);
        ctx.lineTo(k, k - ch);
        ctx.lineTo(k - ch, k);
        ctx.lineTo(-k + ch, k);
        ctx.lineTo(-k, k - ch);
        ctx.lineTo(-k, -k + ch);
      } else {
        // Violet Star Prism
        for (let i = 0; i < 10; i += 1) {
          const a = -Math.PI / 2 + (Math.PI * i) / 5;
          const rr = i % 2 === 0 ? r * 0.95 : r * 0.54;
          const px = Math.cos(a) * rr;
          const py = Math.sin(a) * rr;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
      }
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Inner crystal facet reflection
      ctx.fillStyle = "rgba(255, 255, 255, 0.28)";
      ctx.beginPath();
      ctx.ellipse(-r * 0.22, -r * 0.26, r * 0.28, r * 0.14, -0.6, 0, Math.PI * 2);
      ctx.fill();

      ctx.restore();
    }

    function drawMatch3Canvas(g, now = performance.now()) {
      const canvas = mountedRefs?.m3?.canvas;
      if (!canvas || !g) return;
      const ctx = prepCanvas(canvas, M3_W, M3_H);
      if (!ctx) return;

      const light = isLightTheme();
      const board = m3State.animBoard || g.board || [];
      const n = Number(g.grid_size || 8);

      // 1. Background well
      const bgGrad = ctx.createLinearGradient(0, 0, M3_W, M3_H);
      if (light) {
        bgGrad.addColorStop(0, "#ede4d3");
        bgGrad.addColorStop(1, "#dfd3be");
      } else {
        bgGrad.addColorStop(0, "#080e20");
        bgGrad.addColorStop(1, "#0e1730");
      }
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, M3_W, M3_H);

      // 2. Checkerboard wells
      for (let r = 0; r < n; r += 1) {
        for (let c = 0; c < n; c += 1) {
          const x = M3_PAD + c * M3_CELL;
          const y = M3_PAD + r * M3_CELL;
          const alt = (r + c) % 2 === 0;
          ctx.fillStyle = light
            ? (alt ? "rgba(255, 252, 245, 0.72)" : "rgba(232, 222, 204, 0.72)")
            : (alt ? "rgba(20, 31, 60, 0.72)" : "rgba(12, 20, 42, 0.72)");
          roundRectPath(ctx, x + 2, y + 2, M3_CELL - 4, M3_CELL - 4, 6);
          ctx.fill();
        }
      }

      // Outer engraved brass frame
      ctx.strokeStyle = light ? "rgba(140, 100, 32, 0.45)" : "rgba(207, 169, 98, 0.36)";
      ctx.lineWidth = 1.5;
      roundRectPath(ctx, M3_PAD - 2, M3_PAD - 2, M3_CELL * n + 4, M3_CELL * n + 4, 8);
      ctx.stroke();

      // 3. Star Beam Aim Crosshair Preview
      if (m3State.aimingBeam && m3State.hoverCell) {
        const { r: hr, c: hc } = m3State.hoverCell;
        ctx.save();
        ctx.fillStyle = "rgba(56, 189, 248, 0.22)";
        ctx.fillRect(M3_PAD, M3_PAD + hr * M3_CELL + 2, M3_CELL * n, M3_CELL - 4);
        ctx.fillRect(M3_PAD + hc * M3_CELL + 2, M3_PAD, M3_CELL - 4, M3_CELL * n);
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 2;
        ctx.strokeRect(M3_PAD, M3_PAD + hr * M3_CELL + 2, M3_CELL * n, M3_CELL - 4);
        ctx.strokeRect(M3_PAD + hc * M3_CELL + 2, M3_PAD, M3_CELL - 4, M3_CELL * n);
        ctx.restore();
      }

      // 4. Matched cells active highlight
      const matchedSet = new Set();
      let stepProg = 0;
      if (m3State.activeStep?.step) {
        stepProg = clamp((now - m3State.stepStart) / (isLite() ? 160 : 340), 0, 1);
        (m3State.activeStep.step.matched_cells || []).forEach(([mr, mc]) => {
          matchedSet.add(`${mr},${mc}`);
        });
      }

      // 5. Render gems (with bounce offset or pop scale!)
      const bnc = m3State.bounce;
      const bncT = bnc ? Math.sin(clamp((now - bnc.start) / 280, 0, 1) * Math.PI) * 0.42 : 0;

      for (let r = 0; r < n; r += 1) {
        for (let c = 0; c < n; c += 1) {
          const gem = board[r]?.[c];
          if (!gem) continue;
          const ctr = m3CellCenter(r, c);
          let gx = ctr.x;
          let gy = ctr.y;
          let scale = 1.0;

          if (bnc) {
            if (r === bnc.r1 && c === bnc.c1) {
              gx += (bnc.c2 - bnc.c1) * M3_CELL * bncT;
              gy += (bnc.r2 - bnc.r1) * M3_CELL * bncT;
            } else if (r === bnc.r2 && c === bnc.c2) {
              gx += (bnc.c1 - bnc.c2) * M3_CELL * bncT;
              gy += (bnc.r1 - bnc.r2) * M3_CELL * bncT;
            }
          }

          if (matchedSet.has(`${r},${c}`)) {
            scale = stepProg < 0.35 ? 1 + stepProg * 0.5 : Math.max(0.05, 1.18 * (1 - (stepProg - 0.35) / 0.65));
            ctx.save();
            ctx.fillStyle = "rgba(255, 245, 200, 0.28)";
            roundRectPath(ctx, M3_PAD + c * M3_CELL + 3, M3_PAD + r * M3_CELL + 3, M3_CELL - 6, M3_CELL - 6, 6);
            ctx.fill();
            ctx.restore();
          }

          if (m3State.selected && m3State.selected.r === r && m3State.selected.c === c) {
            scale *= 1.08 + Math.sin(now * 0.008) * 0.04;
          }

          drawFacetedGem(ctx, gx, gy, M3_CELL * 0.38, gem, scale);
        }
      }

      // 6. Selected cell golden reticle
      if (m3State.selected && !m3State.aimingBeam) {
        const { r, c } = m3State.selected;
        const x = M3_PAD + c * M3_CELL;
        const y = M3_PAD + r * M3_CELL;
        ctx.save();
        ctx.strokeStyle = "#f7dfa6";
        ctx.lineWidth = 2.6;
        roundRectPath(ctx, x + 3, y + 3, M3_CELL - 6, M3_CELL - 6, 8);
        ctx.stroke();
        // Subtle neighbor indicators
        ctx.fillStyle = "rgba(247, 223, 166, 0.45)";
        [[-1, 0], [1, 0], [0, -1], [0, 1]].forEach(([dr, dc]) => {
          const nr = r + dr;
          const nc = c + dc;
          if (nr >= 0 && nr < n && nc >= 0 && nc < n) {
            const ncCtr = m3CellCenter(nr, nc);
            ctx.beginPath();
            ctx.arc(ncCtr.x, ncCtr.y, 3.5, 0, Math.PI * 2);
            ctx.fill();
          }
        });
        ctx.restore();
      }

      // 7. Hint highlight
      if (m3State.hintSwap && now < m3State.hintSwap.until) {
        const pulse = 0.55 + 0.45 * Math.sin(now * 0.01);
        ctx.save();
        ctx.strokeStyle = m3State.hintSwap.extraTurn ? `rgba(250, 204, 21, ${pulse})` : `rgba(56, 189, 248, ${pulse})`;
        ctx.lineWidth = 3;
        ctx.setLineDash([6, 4]);
        [[m3State.hintSwap.r1, m3State.hintSwap.c1], [m3State.hintSwap.r2, m3State.hintSwap.c2]].forEach(([hr, hc]) => {
          roundRectPath(ctx, M3_PAD + hc * M3_CELL + 4, M3_PAD + hr * M3_CELL + 4, M3_CELL - 8, M3_CELL - 8, 8);
          ctx.stroke();
        });
        ctx.restore();
      }

      // 8. Star Beam laser flash FX
      m3State.beams.forEach((bm) => {
        const a = clamp(bm.life / bm.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = a;
        ctx.fillStyle = "#38bdf8";
        ctx.fillRect(M3_PAD, bm.y - 16 * a, M3_CELL * n, 32 * a);
        ctx.fillRect(bm.x - 16 * a, M3_PAD, 32 * a, M3_CELL * n);
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(M3_PAD, bm.y - 5 * a, M3_CELL * n, 10 * a);
        ctx.fillRect(bm.x - 5 * a, M3_PAD, 10 * a, M3_CELL * n);
        ctx.restore();
      });

      // 9. Shockwave rings (Nova / Aegis)
      m3State.rings.forEach((rg) => {
        const p = 1 - clamp(rg.life / rg.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = 1 - p;
        ctx.strokeStyle = rg.color;
        ctx.lineWidth = 5 * (1 - p) + 1;
        ctx.beginPath();
        ctx.arc(rg.x, rg.y, lerp(rg.r, rg.maxR, p), 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      });

      // 10. Particles
      m3State.particles.forEach((p) => {
        ctx.save();
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      });

      // 11. Floating Combat Popups
      ctx.save();
      ctx.font = '800 16px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      m3State.popups.forEach((p) => {
        const a = clamp(p.life / p.maxLife, 0, 1);
        ctx.globalAlpha = a;
        ctx.lineWidth = 4;
        ctx.strokeStyle = "rgba(5, 9, 22, 0.85)";
        ctx.strokeText(p.text, clamp(p.x, 76, M3_W - 76), clamp(p.y, 24, M3_H - 20));
        ctx.fillStyle = p.color;
        ctx.fillText(p.text, clamp(p.x, 76, M3_W - 76), clamp(p.y, 24, M3_H - 20));
      });
      ctx.restore();
    }

    function m3CanAct(room, g) {
      return Boolean(room?.is_player && room?.status === "active" && g && !g.finished && g.turn === "human" && !busy);
    }

    function m3AttemptSwap(r1, c1, r2, c2) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!m3CanAct(room, g)) return;
      m3State.selected = null;
      m3State.hintSwap = null;
      m3State.animBoard = null;
      m3State.cascadeQueue = [];
      m3State.activeStep = null;

      if (!m3SwapCreatesMatch(g.board, r1, c1, r2, c2)) {
        m3State.bounce = { r1, c1, r2, c2, start: performance.now() };
        getSfx().error?.();
        host?.showToast?.("该交换无法形成三连消除");
        drawMatch3Canvas(g, performance.now());
        m3EnsureLoop();
        return;
      }

      getSfx().click?.();
      m3State.prevBoard = Array.isArray(g.board) ? g.board.map((row) => row.slice()) : null;
      sendV20Action({ action: "swap", r1, c1, r2, c2 }, "宝石交换失败");
    }

    function m3CastSkill(skillId, row, col) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!m3CanAct(room, g)) return;
      m3State.selected = null;
      m3State.aimingBeam = false;
      m3State.prevBoard = Array.isArray(g.board) ? g.board.map((rowArr) => rowArr.slice()) : null;
      const payload = { action: "skill", skill: skillId };
      if (skillId === "star_beam") {
        payload.row = row;
        payload.col = col;
      }
      getSfx().chime?.();
      sendV20Action(payload, "技能施放失败");
    }

    function buildMatch3Body(refs) {
      const hud = el("div", "v20a2-m3-hud");

      const makeFighter = (cls, title) => {
        const card = el("div", `v20a2-fighter-card ${cls}`);
        const head = el("div", "v20a2-fighter-head");
        const nameEl = el("span", "v20a2-fighter-name", title);
        const turnPill = el("span", "v20a2-pill", "");
        head.append(nameEl, turnPill);
        const hp = createSvgGauge(cls === "is-human" ? "is-hp-human" : "is-hp-bot");
        const shield = createSvgGauge("is-shield");
        const mana = createSvgGauge("is-mana", [35, 40, 55]);
        const meta = el("div", "v20a2-fighter-meta");
        card.append(head, hp.row, shield.row, mana.row, meta);
        return { card, nameEl, turnPill, hp, shield, mana, meta };
      };

      const humanHud = makeFighter("is-human", "你 · 星穹旅者");
      const vsCore = el("div", "v20a2-vs-core");
      const vsBadge = el("div", "v20a2-vs-badge", "VS");
      const vsTurn = el("div", "v20a2-vs-turn", "你的回合");
      const vsMoves = el("span", "v20a2-pill", "0 步");
      vsCore.append(vsBadge, vsTurn, vsMoves);
      const botHud = makeFighter("is-bot", getBotName());

      hud.append(humanHud.card, vsCore, botHud.card);

      const aimBanner = el("div", "v20a2-aim-banner");
      aimBanner.hidden = true;
      const aimText = el("span", "", "⚡ 星轨激光已锁定：点击棋盘任意宝石清除整行与整列！");
      const aimCancel = el("button", "v20a2-btn is-sm", "取消瞄准");
      aimCancel.type = "button";
      aimCancel.addEventListener("click", () => {
        m3State.aimingBeam = false;
        renderKeys.match3_duel = "";
        render();
      });
      aimBanner.append(aimText, aimCancel);

      const arena = el("div", "v20a2-m3-arena");
      const frame = el("div", "v20a2-canvas-frame");
      const canvas = el("canvas", "v20a2-canvas");
      canvas.width = M3_W;
      canvas.height = M3_H;
      frame.appendChild(canvas);

      canvas.addEventListener("pointerdown", (ev) => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!m3CanAct(room, g)) return;
        const pt = canvasPoint(canvas, ev, M3_W, M3_H);
        const cell = m3PointToCell(pt);
        if (!cell) return;
        if (m3State.aimingBeam) {
          m3CastSkill("star_beam", cell.r, cell.c);
          return;
        }
        m3State.pointerDown = { r: cell.r, c: cell.c, x: pt.x, y: pt.y, swiped: false };
        if (typeof canvas.setPointerCapture === "function") {
          try { canvas.setPointerCapture(ev.pointerId); } catch (_e) { /* ignore */ }
        }
      });

      canvas.addEventListener("pointermove", (ev) => {
        const room = host?.getRoom?.();
        const g = room?.game;
        const pt = canvasPoint(canvas, ev, M3_W, M3_H);
        const cell = m3PointToCell(pt);
        m3State.hoverCell = cell;

        if (m3State.aimingBeam && g) {
          drawMatch3Canvas(g, performance.now());
          return;
        }
        if (m3State.pointerDown && !m3State.pointerDown.swiped && pt && m3CanAct(room, g)) {
          const dx = pt.x - m3State.pointerDown.x;
          const dy = pt.y - m3State.pointerDown.y;
          if (Math.hypot(dx, dy) >= 20) {
            m3State.pointerDown.swiped = true;
            const dr = Math.abs(dy) > Math.abs(dx) ? (dy > 0 ? 1 : -1) : 0;
            const dc = Math.abs(dx) >= Math.abs(dy) ? (dx > 0 ? 1 : -1) : 0;
            const nr = m3State.pointerDown.r + dr;
            const nc = m3State.pointerDown.c + dc;
            if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
              m3AttemptSwap(m3State.pointerDown.r, m3State.pointerDown.c, nr, nc);
            }
          }
        }
      });

      canvas.addEventListener("pointerup", (ev) => {
        const pd = m3State.pointerDown;
        m3State.pointerDown = null;
        if (!pd || pd.swiped) return;
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!m3CanAct(room, g) || m3State.aimingBeam) return;
        const pt = canvasPoint(canvas, ev, M3_W, M3_H);
        const cell = m3PointToCell(pt) || { r: pd.r, c: pd.c };
        if (!m3State.selected) {
          m3State.selected = cell;
          getSfx().click?.();
          drawMatch3Canvas(g, performance.now());
          m3EnsureLoop();
          return;
        }
        const prev = m3State.selected;
        if (prev.r === cell.r && prev.c === cell.c) {
          m3State.selected = null;
          drawMatch3Canvas(g, performance.now());
          return;
        }
        if (Math.abs(prev.r - cell.r) + Math.abs(prev.c - cell.c) === 1) {
          m3AttemptSwap(prev.r, prev.c, cell.r, cell.c);
        } else {
          m3State.selected = cell;
          getSfx().click?.();
          drawMatch3Canvas(g, performance.now());
          m3EnsureLoop();
        }
      });

      canvas.addEventListener("pointerleave", () => {
        m3State.hoverCell = null;
        if (m3State.aimingBeam) {
          drawMatch3Canvas(host?.getRoom?.()?.game, performance.now());
        }
      });

      const side = el("div", "v20a2-m3-side");
      const skillStack = el("div", "v20a2-skill-stack");
      const skillButtons = {};
      M3_SKILL_ORDER.forEach((sk) => {
        const btn = el("button", `v20a2-skill-btn ${sk.cls}`);
        btn.type = "button";
        const top = el("div", "v20a2-skill-top");
        const nameSpan = el("span", "v20a2-skill-name", `${sk.label}`);
        const costSpan = el("span", "v20a2-skill-cost", `${sk.cost} 魔`);
        top.append(nameSpan, costSpan);
        const desc = el("div", "v20a2-skill-desc", sk.brief);
        btn.append(top, desc);
        btn.addEventListener("click", () => {
          const room = host?.getRoom?.();
          const g = room?.game;
          if (!m3CanAct(room, g)) return;
          if (sk.id === "star_beam") {
            m3State.aimingBeam = !m3State.aimingBeam;
            m3State.selected = null;
            getSfx().click?.();
            renderKeys.match3_duel = "";
            render();
            m3EnsureLoop();
          } else {
            m3CastSkill(sk.id);
          }
        });
        skillButtons[sk.id] = { btn, costSpan, desc };
        skillStack.appendChild(btn);
      });

      const legend = el("div", "v20a2-gem-legend");
      Object.keys(M3_GEMS).forEach((gid) => {
        const gm = M3_GEMS[gid];
        const chip = el("div", "v20a2-gem-chip");
        chip.append(el("span", `v20a2-gem-dot is-${gid}`), el("span", "", `${gm.name} ${gm.short}`));
        legend.appendChild(chip);
      });

      const actionsRow = el("div", "v20a2-toolbar-group");
      const hintBtn = el("button", "v20a2-btn is-sm is-gold", "提示一步");
      hintBtn.type = "button";
      hintBtn.addEventListener("click", () => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!m3CanAct(room, g)) return;
        const best = m3FindBestHint(g.board);
        if (!best) {
          host?.showToast?.("当前无可用三连交换");
          return;
        }
        m3State.hintSwap = { ...best, until: performance.now() + 3600 };
        getSfx().click?.();
        if (best.extraTurn) flashStageBanner("✦ 发现四连额外回合机会！", 1800);
        drawMatch3Canvas(g, performance.now());
        m3EnsureLoop();
      });
      const resignBtn = makeResignButton("match3_duel");
      actionsRow.append(hintBtn, resignBtn);

      side.append(skillStack, legend, actionsRow);
      arena.append(frame, side);

      refs.activeWrap.append(hud, aimBanner, arena);
      refs.m3 = {
        humanHud,
        botHud,
        vsTurn,
        vsMoves,
        aimBanner,
        canvas,
        skillButtons,
        hintBtn,
        resignBtn,
      };
    }

    function renderMatch3(refs, room) {
      const g = room.game;
      const isSetup = room.status === "setup" || room.status === "waiting" || !g;
      const sig = `${roomKeyOf(room)}:${room.status}:${g?.seq || 0}:${g?.move_count || 0}:${g?.turn || ""}:${m3State.aimingBeam ? 1 : 0}:${resignConfirm.match3_duel ? 1 : 0}:${busy ? 1 : 0}:${getTheme()}:${visitorsSig(room)}`;
      if (renderKeys.match3_duel === sig) return;
      renderKeys.match3_duel = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;
      refs.statusStrip.hidden = isSetup;

      if (isSetup) {
        m3ResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "1v1 RPG 三消", cls: "is-gold" },
          { text: "四连额外回合", cls: "is-cyan" },
        ]);
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v20a2-setup-hero");
        hero.append(
          el("h3", "v20a2-setup-title", "✦ 星穹宝石战场已就绪"),
          el("p", "v20a2-setup-desc", GAME_META.match3_duel.desc),
        );
        const gemBox = el("div", "v20a2-setup-group");
        gemBox.appendChild(el("div", "v20a2-setup-label", "五大星穹宝石效果"));
        const leg = el("div", "v20a2-gem-legend");
        Object.keys(M3_GEMS).forEach((gid) => {
          const gm = M3_GEMS[gid];
          const chip = el("div", "v20a2-gem-chip");
          chip.append(el("span", `v20a2-gem-dot is-${gid}`), el("span", "", `${gm.name} · ${gm.short}`));
          leg.appendChild(chip);
        });
        gemBox.appendChild(leg);
        refs.setupWrap.append(hero, gemBox, buildSetupFooter(room, "match3_duel", "开启三消对决"));
        return;
      }

      const rk = `${roomKeyOf(room)}:${g.seed || 0}`;
      if (m3State.roomKey !== rk) {
        m3ResetLocal();
        m3State.roomKey = rk;
        m3State.prevBoard = Array.isArray(g.board) ? g.board.map((r) => r.slice()) : null;
      }

      const human = g.players?.human || {};
      const bot = g.players?.bot || {};
      const canAct = m3CanAct(room, g);
      const usedSkills = Array.isArray(g.used_skills_this_turn) ? g.used_skills_this_turn : [];

      const beamCost = Number(g.skills_meta?.star_beam?.mana_cost ?? 55);
      if (!canAct || Number(human.mana || 0) < beamCost || usedSkills.includes("star_beam")) {
        m3State.aimingBeam = false;
      }

      // Detect new move to trigger cascade FX & hit flashes
      const animKey = `${rk}:${g.move_count || 0}:${g.seq || 0}`;
      const m = refs.m3;
      if (m3State.lastAnimKey && m3State.lastAnimKey !== animKey) {
        const curMove = Number(g.move_count || 0);
        const hHpNow = Number(human.hp ?? 0);
        const bHpNow = Number(bot.hp ?? 0);
        const hLost = m3State.prevHumanHp !== null ? Math.max(0, m3State.prevHumanHp - hHpNow) : 0;
        const bLost = m3State.prevBotHp !== null ? Math.max(0, m3State.prevBotHp - bHpNow) : 0;
        if (hLost > 0) {
          m.humanHud.card.classList.remove("is-hit");
          void m.humanHud.card.offsetWidth;
          m.humanHud.card.classList.add("is-hit");
        }
        if (bLost > 0) {
          m.botHud.card.classList.remove("is-hit");
          void m.botHud.card.offsetWidth;
          m.botHud.card.classList.add("is-hit");
        }
        const steps = Array.isArray(g.cascade_steps) ? g.cascade_steps : [];
        const singlePly = curMove === m3State.lastMoveCount + 1;
        const actor = g.last_action?.actor || "human";
        if (steps.length > 0 && singlePly && m3State.prevBoard) {
          m3State.animBoard = m3State.prevBoard.map((r) => r.slice());
          m3State.cascadeQueue = steps.map((st) => ({ step: st, actor }));
          m3State.activeStep = null;
        } else if (steps.length > 0) {
          // Multi-ply burst (human + auto-bot): keep authoritative board & trigger clean visual bursts
          m3State.animBoard = null;
          m3State.cascadeQueue = [];
          m3State.activeStep = null;
          const lastSt = steps[steps.length - 1];
          (lastSt.matched_cells || []).forEach(([mr, mc]) => {
            m3SpawnGemBurst(mr, mc, g.board?.[mr]?.[mc] || "gold");
          });
          if (bLost > 0) m3PushPopup(M3_W * 0.68, 120, `⚔ 对手 -${bLost} HP`, "#f87171");
          if (hLost > 0) m3PushPopup(M3_W * 0.32, 160, `💥 我方 -${hLost} HP`, "#fda4af");
        }
        if (g.last_action?.extra_turn) {
          flashStageBanner(actor === "human" ? "✦ 四连触发 · 你赢得额外回合！" : "⚡ 对手触发四连额外回合！", 2000);
        }
        if (steps.length > 0) getSfx().chime?.();
      }
      m3State.lastAnimKey = animKey;
      m3State.lastMoveCount = Number(g.move_count || 0);
      m3State.prevHumanHp = Number(human.hp ?? 100);
      m3State.prevBotHp = Number(bot.hp ?? 100);
      if (m3State.cascadeQueue.length === 0 && !m3State.activeStep) {
        m3State.prevBoard = Array.isArray(g.board) ? g.board.map((r) => r.slice()) : null;
      }

      // Header pills & status strip
      setPills(refs.pillsEl, [
        { text: g.turn === "human" ? "✦ 你的回合" : "⏳ 对手回合", cls: g.turn === "human" ? "is-cyan" : "is-danger" },
        { text: `步数 ${g.move_count || 0}`, cls: "is-gold" },
        { text: `可消 ${g.valid_moves_count ?? 0}`, cls: "" },
      ]);
      refs.statusText.textContent = g.status_text || "";
      refs.statusBadge.textContent = g.finished ? "对局已结束" : (g.turn === "human" ? "轮到你行动" : `${getBotName()} 思考中`);

      // Update Human & Bot HUD gauges
      const hHp = Number(human.hp ?? 0);
      const hMaxHp = Number(human.max_hp ?? 100) || 100;
      const bHp = Number(bot.hp ?? 0);
      const bMaxHp = Number(bot.max_hp ?? 100) || 100;

      m.humanHud.card.classList.toggle("is-active-turn", !g.finished && g.turn === "human");
      m.botHud.card.classList.toggle("is-active-turn", !g.finished && g.turn === "bot");
      m.botHud.nameEl.textContent = getBotName();
      m.humanHud.turnPill.textContent = !g.finished && g.turn === "human" ? "行动中" : "待命";
      m.botHud.turnPill.textContent = !g.finished && g.turn === "bot" ? "行动中" : "待命";

      updateSvgGauge(m.humanHud.hp, "生命 HP", `${hHp} / ${hMaxHp}`, hHp / hMaxHp, hHp <= 30 ? "is-hp-low" : "is-hp-human");
      updateSvgGauge(m.humanHud.shield, "护盾 SHD", `${human.shield ?? 0} / ${human.max_shield ?? 30}`, (human.shield ?? 0) / (human.max_shield || 30));
      updateSvgGauge(m.humanHud.mana, "星力 MP", `${human.mana ?? 0} / ${human.max_mana ?? 100}`, (human.mana ?? 0) / (human.max_mana || 100));

      updateSvgGauge(m.botHud.hp, "生命 HP", `${bHp} / ${bMaxHp}`, bHp / bMaxHp, "is-hp-bot");
      updateSvgGauge(m.botHud.shield, "护盾 SHD", `${bot.shield ?? 0} / ${bot.max_shield ?? 30}`, (bot.shield ?? 0) / (bot.max_shield || 30));
      updateSvgGauge(m.botHud.mana, "星力 MP", `${bot.mana ?? 0} / ${bot.max_mana ?? 100}`, (bot.mana ?? 0) / (bot.max_mana || 100));

      m.humanHud.meta.replaceChildren(
        el("span", "v20a2-pill", `总伤 ${human.damage_dealt || 0}`),
        el("span", "v20a2-pill", `最高连消 ${human.max_cascade || 0}`),
        el("span", "v20a2-pill", `额外回合 ${human.extra_turns || 0}`),
      );
      m.botHud.meta.replaceChildren(
        el("span", "v20a2-pill", `总伤 ${bot.damage_dealt || 0}`),
        el("span", "v20a2-pill", `最高连消 ${bot.max_cascade || 0}`),
        el("span", "v20a2-pill", `技能 ${bot.skills_used || 0}`),
      );

      m.vsTurn.textContent = g.finished ? "已决胜" : (g.turn === "human" ? "你的回合" : "对手回合");
      m.vsMoves.textContent = `第 ${g.move_count || 0} 步`;

      // Update Skills
      m.aimBanner.hidden = !m3State.aimingBeam;
      const hMana = Number(human.mana || 0);
      M3_SKILL_ORDER.forEach((sk) => {
        const ref = m.skillButtons[sk.id];
        const metaCost = Number(g.skills_meta?.[sk.id]?.mana_cost ?? sk.cost);
        const alreadyUsed = usedSkills.includes(sk.id);
        const ready = canAct && !alreadyUsed && hMana >= metaCost;
        ref.btn.disabled = !ready;
        ref.btn.classList.toggle("is-ready", ready);
        ref.btn.classList.toggle("is-aiming", sk.id === "star_beam" && m3State.aimingBeam);
        ref.costSpan.textContent = alreadyUsed ? "本回合已用" : `${metaCost} 魔`;
      });

      m.hintBtn.disabled = !canAct;
      m.resignBtn.disabled = !room.is_player || g.finished || busy;
      m.resignBtn.textContent = resignConfirm.match3_duel ? "确认认输？" : "认输";

      renderFinishBanner(refs, room, g, [
        { text: `我方总伤 ${human.damage_dealt || 0}`, cls: "is-cyan" },
        { text: `对手总伤 ${bot.damage_dealt || 0}`, cls: "is-danger" },
        { text: `最高连锁 ${human.max_cascade || 0} 段`, cls: "is-gold" },
      ]);
      renderEventsLog(refs.historyList, g.events);

      drawMatch3Canvas(g, performance.now());
      m3EnsureLoop();
    }

    /* ========================================================================
       GAME 2: 光轮贪吃蛇 (neon_snake)
       ======================================================================== */

    function snPause() {
      snState.running = false;
      snState.tickTimer = clearTrackedTimer(snState.tickTimer);
    }

    function snResetLocal() {
      snPause();
      if (snState.rafId) {
        window.cancelAnimationFrame(snState.rafId);
        snState.rafId = 0;
      }
      snState.roomKey = "";
      snState.inFlight = false;
      snState.dirQueue = [];
      snState.prevSnakes = null;
      snState.currSnakes = null;
      snState.lastMoveKey = "";
      snState.lastTickAt = 0;
      snState.lastKoKey = "";
      snState.koFlash = 0;
      snState.particles = [];
      snState.popups = [];
      snState.swipeStart = null;
    }

    function snCloneSnakes(snakes) {
      if (!snakes) return null;
      const cloneOne = (s) => ({
        body: Array.isArray(s?.body) ? s.body.map((p) => [Number(p[0]), Number(p[1])]) : [],
        dir: String(s?.dir || "R"),
        alive: Boolean(s?.alive),
        boost_ticks: Number(s?.boost_ticks || 0),
        round_score: Number(s?.round_score || 0),
      });
      return {
        human: cloneOne(snakes.human),
        bot: cloneOne(snakes.bot),
      };
    }

    function snSpawnBurst(gx, gy, color, count = 14) {
      if (isLite()) return;
      const cx = gx * SN_CELL + SN_CELL / 2;
      const cy = gy * SN_CELL + SN_CELL / 2;
      for (let i = 0; i < count; i += 1) {
        const ang = (Math.PI * 2 * i) / count + Math.random() * 0.4;
        const spd = 60 + Math.random() * 170;
        snState.particles.push({
          x: cx,
          y: cy,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          r: 2.2 + Math.random() * 3,
          color,
          life: 0.55 + Math.random() * 0.35,
          maxLife: 0.9,
        });
      }
    }

    function snQueueDirection(dir, autoStart = true) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room?.is_player || !g || g.finished || g.phase !== "playing") return;
      const curDir = snState.dirQueue.length > 0
        ? snState.dirQueue[snState.dirQueue.length - 1]
        : String(g.snakes?.human?.dir || "R");
      if (dir === curDir || SN_OPPOSITE[curDir] === dir) {
        if (autoStart && !snState.running) snStartLoop();
        return;
      }
      if (snState.dirQueue.length < 2) {
        snState.dirQueue.push(dir);
      } else {
        snState.dirQueue[1] = dir;
      }
      if (autoStart && !snState.running) {
        snStartLoop();
      }
    }

    async function snStepOnce(explicitDir) {
      if (snState.inFlight) return;
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room?.is_player || !g || g.finished || g.phase !== "playing") {
        snPause();
        return;
      }
      const nextDir = explicitDir || (snState.dirQueue.length > 0 ? snState.dirQueue.shift() : String(g.snakes?.human?.dir || "R"));
      snState.inFlight = true;
      const startedAt = performance.now();
      let stepOk = false;
      try {
        const res = await sendV20Action(
          { action: "step", dir: nextDir },
          "推进光轮失败",
          { silentBusy: true, allowConcurrent: true, quietError: true },
        );
        if (res) {
          stepOk = true;
          const eaten = Array.isArray(res?.eaten)
            ? res.eaten
            : (Array.isArray(res?.result?.eaten) ? res.result.eaten : []);
          if (eaten.length > 0) {
            getSfx().chime?.();
          }
        }
      } finally {
        snState.inFlight = false;
        if (activeMountedGame === "neon_snake") {
          renderKeys.neon_snake = "";
          render();
        }
      }

      const freshRoom = host?.getRoom?.();
      const fg = freshRoom?.game;
      if (!stepOk || activeMountedGame !== "neon_snake" || !fg || fg.finished || fg.phase !== "playing") {
        snPause();
        renderKeys.neon_snake = "";
        render();
        return;
      }
      if (snState.running) {
        const elapsed = performance.now() - startedAt;
        const waitMs = Math.max(36, snState.paceMs - elapsed);
        snState.tickTimer = clearTrackedTimer(snState.tickTimer);
        snState.tickTimer = addTrackedTimer(() => {
          snState.tickTimer = 0;
          if (snState.running) snStepOnce();
        }, waitMs);
      }
    }

    function snStartLoop() {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room?.is_player || !g || g.finished || g.phase !== "playing") return;
      snState.running = true;
      renderKeys.neon_snake = "";
      render();
      snEnsureRaf();
      if (!snState.inFlight) {
        snStepOnce();
      }
    }

    function snNextRound() {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room?.is_player || !g || g.finished || g.phase !== "round_over") return;
      snPause();
      snState.dirQueue = [];
      getSfx().chime?.();
      sendV20Action({ action: "next_round" }, "开启下一回合失败");
    }

    function snEnsureRaf() {
      if (snState.rafId || activeMountedGame !== "neon_snake" || !mountedRefs?.sn) return;
      snState.lastTs = performance.now();
      const tick = (now) => {
        if (activeMountedGame !== "neon_snake" || !mountedRefs?.sn) {
          snState.rafId = 0;
          return;
        }
        const dt = Math.min(0.05, Math.max(0.001, (now - snState.lastTs) / 1000));
        snState.lastTs = now;

        if (snState.koFlash > 0) snState.koFlash = Math.max(0, snState.koFlash - dt * 1.6);
        for (let i = snState.particles.length - 1; i >= 0; i -= 1) {
          const p = snState.particles[i];
          p.life -= dt;
          if (p.life <= 0) {
            snState.particles.splice(i, 1);
            continue;
          }
          p.x += p.vx * dt;
          p.y += p.vy * dt;
          p.vx *= 0.96;
          p.vy *= 0.96;
        }
        for (let i = snState.popups.length - 1; i >= 0; i -= 1) {
          const p = snState.popups[i];
          p.life -= dt;
          p.y -= 28 * dt;
          if (p.life <= 0) snState.popups.splice(i, 1);
        }

        const g = host?.getRoom?.()?.game;
        drawNeonSnakeCanvas(g, now);

        const keepAlive = !isLite()
          ? (Boolean(g && !g.finished) || snState.koFlash > 0 || snState.particles.length > 0 || snState.popups.length > 0)
          : (snState.running || snState.koFlash > 0);
        if (!keepAlive) {
          snState.rafId = 0;
          return;
        }
        snState.rafId = window.requestAnimationFrame(tick);
      };
      snState.rafId = window.requestAnimationFrame(tick);
    }

    function drawLightCycle(ctx, prevBody, currBody, dir, alpha, pal, boostTicks, alive, now) {
      if (!Array.isArray(currBody) || currBody.length === 0) return;
      const pts = currBody.map((seg, i) => {
        const cx = seg[0] * SN_CELL + SN_CELL / 2;
        const cy = seg[1] * SN_CELL + SN_CELL / 2;
        if (!prevBody || !prevBody.length || alpha >= 0.99) return { x: cx, y: cy };
        const pSeg = prevBody[Math.min(i, prevBody.length - 1)];
        const px = pSeg[0] * SN_CELL + SN_CELL / 2;
        const py = pSeg[1] * SN_CELL + SN_CELL / 2;
        if (Math.abs(px - cx) > SN_CELL * 2 || Math.abs(py - cy) > SN_CELL * 2) return { x: cx, y: cy };
        return { x: lerp(px, cx, alpha), y: lerp(py, cy, alpha) };
      });

      ctx.save();
      if (!alive) ctx.globalAlpha = 0.45;

      // Outer neon glow ribbon
      if (pts.length > 1) {
        ctx.lineCap = "round";
        ctx.lineJoin = "round";

        if (boostTicks > 0) {
          ctx.strokeStyle = "rgba(250, 204, 21, 0.36)";
          ctx.lineWidth = SN_CELL * 0.92;
          ctx.beginPath();
          pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
          ctx.stroke();
        }

        ctx.strokeStyle = pal.glow;
        ctx.lineWidth = SN_CELL * 0.72;
        ctx.beginPath();
        pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
        ctx.stroke();

        ctx.strokeStyle = pal.main;
        ctx.lineWidth = SN_CELL * 0.46;
        ctx.beginPath();
        pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
        ctx.stroke();

        ctx.strokeStyle = pal.core;
        ctx.lineWidth = SN_CELL * 0.16;
        ctx.beginPath();
        pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
        ctx.stroke();
      }

      // Light-cycle directional head visor
      const head = pts[0];
      const angMap = { R: 0, D: Math.PI / 2, L: Math.PI, U: -Math.PI / 2 };
      const ang = angMap[dir] || 0;
      ctx.translate(head.x, head.y);
      ctx.rotate(ang);

      const pulse = boostTicks > 0 ? 1.12 + Math.sin(now * 0.015) * 0.08 : 1.0;
      const r = SN_CELL * 0.44 * pulse;
      ctx.fillStyle = pal.main;
      ctx.strokeStyle = boostTicks > 0 ? "#fef08a" : pal.core;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(r * 1.15, 0);
      ctx.lineTo(-r * 0.75, -r * 0.85);
      ctx.lineTo(-r * 0.38, 0);
      ctx.lineTo(-r * 0.75, r * 0.85);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Visor core eye
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(r * 0.25, 0, r * 0.24, 0, Math.PI * 2);
      ctx.fill();

      ctx.restore();
    }

    function drawStarfruit(ctx, fx, fy, isGolden, now) {
      const cx = fx * SN_CELL + SN_CELL / 2;
      const cy = fy * SN_CELL + SN_CELL / 2;
      const pulse = 1 + Math.sin(now * (isGolden ? 0.009 : 0.006)) * 0.14;
      const rot = now * (isGolden ? 0.0022 : 0.0012);

      ctx.save();
      ctx.translate(cx, cy);

      // Radial halo
      const rad = SN_CELL * (isGolden ? 0.74 : 0.56) * pulse;
      const halo = ctx.createRadialGradient(0, 0, 2, 0, 0, rad);
      if (isGolden) {
        halo.addColorStop(0, "rgba(254, 240, 138, 0.92)");
        halo.addColorStop(0.5, "rgba(245, 158, 11, 0.42)");
        halo.addColorStop(1, "rgba(245, 158, 11, 0)");
      } else {
        halo.addColorStop(0, "rgba(167, 243, 208, 0.85)");
        halo.addColorStop(0.55, "rgba(52, 211, 153, 0.34)");
        halo.addColorStop(1, "rgba(52, 211, 153, 0)");
      }
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();

      // Orbit ring for golden starfruit
      if (isGolden) {
        ctx.strokeStyle = "rgba(254, 240, 138, 0.72)";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.arc(0, 0, SN_CELL * 0.46, rot, rot + Math.PI * 1.4);
        ctx.stroke();
      }

      // 5-point celestial star
      ctx.rotate(rot);
      const outer = SN_CELL * (isGolden ? 0.42 : 0.34) * pulse;
      const inner = outer * 0.46;
      ctx.fillStyle = isGolden ? "#f59e0b" : "#10b981";
      ctx.strokeStyle = isGolden ? "#fef9c3" : "#d1fae5";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      for (let i = 0; i < 10; i += 1) {
        const a = -Math.PI / 2 + (Math.PI * i) / 5;
        const rr = i % 2 === 0 ? outer : inner;
        const px = Math.cos(a) * rr;
        const py = Math.sin(a) * rr;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    function drawNeonSnakeCanvas(g, now = performance.now()) {
      const canvas = mountedRefs?.sn?.canvas;
      if (!canvas || !g) return;
      const ctx = prepCanvas(canvas, SN_W, SN_H);
      if (!ctx) return;

      const light = isLightTheme();
      const gw = Number(g.grid_width || 20);
      const gh = Number(g.grid_height || 16);

      // 1. Cyber-Observatory Floor
      ctx.fillStyle = light ? "#ede6d6" : "#060b19";
      ctx.fillRect(0, 0, SN_W, SN_H);

      // Subtle Tron coordinate grid
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.16)" : "rgba(56, 189, 248, 0.10)";
      ctx.lineWidth = 1;
      for (let x = 0; x <= gw; x += 1) {
        ctx.beginPath();
        ctx.moveTo(x * SN_CELL, 0);
        ctx.lineTo(x * SN_CELL, SN_H);
        ctx.stroke();
      }
      for (let y = 0; y <= gh; y += 1) {
        ctx.beginPath();
        ctx.moveTo(0, y * SN_CELL);
        ctx.lineTo(SN_W, y * SN_CELL);
        ctx.stroke();
      }

      // Glowing Arena Rim
      ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.52)" : "rgba(207, 169, 98, 0.46)";
      ctx.lineWidth = 2.5;
      ctx.strokeRect(1.5, 1.5, SN_W - 3, SN_H - 3);

      // 2. Fruits
      (g.fruits || []).forEach((f) => {
        drawStarfruit(ctx, Number(f.x), Number(f.y), f.kind === "golden_starfruit", now);
      });

      // 3. Interpolated Snakes
      const alpha = snState.running && g.phase === "playing"
        ? clamp((now - snState.lastTickAt) / Math.max(80, snState.paceMs), 0, 1)
        : 1;
      const hPal = light
        ? { main: "#0284c7", core: "#e0f2fe", glow: "rgba(2, 132, 199, 0.34)" }
        : { main: "#38bdf8", core: "#f0f9ff", glow: "rgba(56, 189, 248, 0.42)" };
      const bPal = light
        ? { main: "#e11d48", core: "#ffe4e6", glow: "rgba(225, 29, 72, 0.34)" }
        : { main: "#f43f5e", core: "#fff1f2", glow: "rgba(244, 63, 94, 0.42)" };

      if (g.mode !== "solo" && g.snakes?.bot?.body?.length) {
        drawLightCycle(
          ctx,
          snState.prevSnakes?.bot?.body,
          g.snakes.bot.body,
          g.snakes.bot.dir,
          alpha,
          bPal,
          g.snakes.bot.boost_ticks || 0,
          g.snakes.bot.alive !== false,
          now,
        );
      }
      if (g.snakes?.human?.body?.length) {
        drawLightCycle(
          ctx,
          snState.prevSnakes?.human?.body,
          g.snakes.human.body,
          g.snakes.human.dir,
          alpha,
          hPal,
          g.snakes.human.boost_ticks || 0,
          g.snakes.human.alive !== false,
          now,
        );
      }

      // 4. Particles & Popups
      snState.particles.forEach((p) => {
        ctx.save();
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      });

      ctx.save();
      ctx.font = '800 15px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      snState.popups.forEach((p) => {
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.lineWidth = 3.5;
        ctx.strokeStyle = "rgba(5, 9, 22, 0.85)";
        ctx.strokeText(p.text, clamp(p.x, 40, SN_W - 40), clamp(p.y, 20, SN_H - 20));
        ctx.fillStyle = p.color;
        ctx.fillText(p.text, clamp(p.x, 40, SN_W - 40), clamp(p.y, 20, SN_H - 20));
      });
      ctx.restore();

      // 5. Dramatic KO Flash Wave
      if (snState.koFlash > 0) {
        ctx.save();
        ctx.fillStyle = `rgba(244, 63, 94, ${snState.koFlash * 0.28})`;
        ctx.fillRect(0, 0, SN_W, SN_H);
        ctx.strokeStyle = `rgba(254, 205, 211, ${snState.koFlash * 0.85})`;
        ctx.lineWidth = 6 * snState.koFlash;
        ctx.strokeRect(4, 4, SN_W - 8, SN_H - 8);
        ctx.restore();
      }

      // 6. Paused prompt watermark (when playing & paused)
      if (!snState.running && g.phase === "playing" && !g.finished) {
        ctx.save();
        ctx.fillStyle = light ? "rgba(26, 35, 59, 0.72)" : "rgba(5, 9, 22, 0.62)";
        roundRectPath(ctx, SN_W / 2 - 148, SN_H - 46, 296, 32, 6);
        ctx.fill();
        ctx.strokeStyle = "rgba(245, 216, 150, 0.55)";
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.fillStyle = "#f7dfa6";
        ctx.font = '700 13px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("按方向键 / WASD 或点「启动光轮」开跑", SN_W / 2, SN_H - 30);
        ctx.restore();
      }
    }

    function buildNeonSnakeBody(refs) {
      const hud = el("div", "v20a2-sn-hud");

      const makeCard = (cls, label) => {
        const card = el("div", `v20a2-sn-card ${cls}`);
        const top = el("div", "v20a2-fighter-head");
        const nameEl = el("span", "v20a2-fighter-name", label);
        const pips = el("div", "v20a2-sn-pips");
        const pipNodes = [];
        for (let i = 0; i < 3; i += 1) {
          const p = el("span", `v20a2-pip ${cls}`);
          pipNodes.push(p);
          pips.appendChild(p);
        }
        top.append(nameEl, pips);
        const meta = el("div", "v20a2-fighter-meta");
        card.append(top, meta);
        return { card, nameEl, pipNodes, meta };
      };

      const humanCard = makeCard("is-human", "你 · 青焰光轮");
      const vsCore = el("div", "v20a2-vs-core");
      const roundLabel = el("div", "v20a2-vs-badge", "第 1 局");
      const tickLabel = el("div", "v20a2-vs-turn", "0 / 400 步");
      const statePill = el("span", "v20a2-pill is-gold", "就绪");
      vsCore.append(roundLabel, tickLabel, statePill);
      const botCard = makeCard("is-bot", `${getBotName()} · 绯红光轮`);
      hud.append(humanCard.card, vsCore, botCard.card);

      // Control Toolbar
      const toolbar = el("div", "v20a2-toolbar");
      const leftCtrl = el("div", "v20a2-toolbar-group");
      const playBtn = el("button", "v20a2-btn is-primary", "▶ 启动光轮");
      playBtn.type = "button";
      playBtn.addEventListener("click", () => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished) return;
        if (g.phase === "round_over") {
          snNextRound();
          return;
        }
        if (snState.running) {
          snPause();
          renderKeys.neon_snake = "";
          render();
        } else {
          snStartLoop();
        }
      });

      const stepBtn = el("button", "v20a2-btn is-sm is-cyan", "⏭ 单步");
      stepBtn.type = "button";
      stepBtn.addEventListener("click", () => {
        snPause();
        snStepOnce();
      });
      leftCtrl.append(playBtn, stepBtn);

      const rightCtrl = el("div", "v20a2-toolbar-group");
      const paceButtons = {};
      SN_PACES.forEach((p) => {
        const pb = el("button", `v20a2-btn is-sm${snState.paceId === p.id ? " is-active" : ""}`, p.label);
        pb.type = "button";
        pb.addEventListener("click", () => {
          snState.paceId = p.id;
          snState.paceMs = p.ms;
          renderKeys.neon_snake = "";
          render();
        });
        paceButtons[p.id] = pb;
        rightCtrl.appendChild(pb);
      });
      const resignBtn = makeResignButton("neon_snake");
      rightCtrl.appendChild(resignBtn);
      toolbar.append(leftCtrl, rightCtrl);

      // Round Over Banner
      const roundBanner = el("div", "v20a2-sn-round-banner");
      roundBanner.hidden = true;
      const roundCopy = el("div", "v20a2-sn-round-copy");
      const roundTitle = el("div", "v20a2-sn-round-title", "");
      const roundSub = el("div", "v20a2-sn-round-sub", "");
      roundCopy.append(roundTitle, roundSub);
      const nextRoundBtn = el("button", "v20a2-btn is-primary", "开启下一回合 ▸");
      nextRoundBtn.type = "button";
      nextRoundBtn.addEventListener("click", snNextRound);
      roundBanner.append(roundCopy, nextRoundBtn);

      // Canvas Frame
      const frame = el("div", "v20a2-canvas-frame is-wide");
      const canvas = el("canvas", "v20a2-canvas");
      canvas.width = SN_W;
      canvas.height = SN_H;
      frame.appendChild(canvas);

      canvas.addEventListener("pointerdown", (ev) => {
        const pt = canvasPoint(canvas, ev, SN_W, SN_H);
        if (pt) snState.swipeStart = pt;
      });
      canvas.addEventListener("pointermove", (ev) => {
        if (!snState.swipeStart) return;
        const pt = canvasPoint(canvas, ev, SN_W, SN_H);
        if (!pt) return;
        const dx = pt.x - snState.swipeStart.x;
        const dy = pt.y - snState.swipeStart.y;
        if (Math.hypot(dx, dy) >= 24) {
          const dir = Math.abs(dx) >= Math.abs(dy) ? (dx > 0 ? "R" : "L") : (dy > 0 ? "D" : "U");
          snState.swipeStart = pt;
          snQueueDirection(dir, true);
        }
      });
      canvas.addEventListener("pointerup", () => { snState.swipeStart = null; });
      canvas.addEventListener("pointercancel", () => { snState.swipeStart = null; });

      // Mobile D-Pad + Hotkey Guide
      const dpadWrap = el("div", "v20a2-dpad-wrap");
      const dpad = el("div", "v20a2-dpad");
      const makeDpad = (cls, lbl, aria, onClick) => {
        const b = el("button", `v20a2-dpad-btn ${cls}`, lbl);
        b.type = "button";
        b.setAttribute("aria-label", aria);
        b.addEventListener("click", onClick);
        return b;
      };
      const dUp = makeDpad("is-up", "↑", "向上", () => snQueueDirection("U", true));
      const dLeft = makeDpad("is-left", "←", "向左", () => snQueueDirection("L", true));
      const dMid = makeDpad("is-mid", "⏯", "暂停或继续", () => {
        const g = host?.getRoom?.()?.game;
        if (g?.phase === "round_over") snNextRound();
        else if (snState.running) { snPause(); renderKeys.neon_snake = ""; render(); }
        else snStartLoop();
      });
      const dRight = makeDpad("is-right", "→", "向右", () => snQueueDirection("R", true));
      const dDown = makeDpad("is-down", "↓", "向下", () => snQueueDirection("D", true));
      dpad.append(dUp, dLeft, dMid, dRight, dDown);

      const hints = el("div", "v20a2-key-hints");
      hints.append(
        el("span", "", "键盘：W A S D 或 方向键转向"),
        el("span", "", "空格 / P：启动 · 暂停 · 下一局"),
        el("span", "", "触屏：滑动竞技场或点方向键"),
      );
      dpadWrap.append(dpad, hints);

      refs.activeWrap.append(hud, toolbar, roundBanner, frame, dpadWrap);
      refs.sn = {
        hud,
        humanCard,
        botCard,
        roundLabel,
        tickLabel,
        statePill,
        playBtn,
        stepBtn,
        paceButtons,
        resignBtn,
        roundBanner,
        roundTitle,
        roundSub,
        nextRoundBtn,
        canvas,
        dpadBtns: [dUp, dLeft, dMid, dRight, dDown],
      };
    }

    function renderNeonSnake(refs, room) {
      const g = room.game;
      const isSetup = room.status === "setup" || room.status === "waiting" || !g;
      const sig = `${roomKeyOf(room)}:${room.status}:${g?.seq || 0}:${g?.move_count || 0}:${g?.round_number || 0}:${g?.round_ticks || 0}:${g?.phase || ""}:${snState.running ? 1 : 0}:${snState.inFlight ? 1 : 0}:${snState.paceId}:${resignConfirm.neon_snake ? 1 : 0}:${busy ? 1 : 0}:${getTheme()}:${visitorsSig(room)}`;
      if (renderKeys.neon_snake === sig) return;
      renderKeys.neon_snake = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;
      refs.statusStrip.hidden = isSetup;

      if (isSetup) {
        snResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "20×16 霓虹光轨", cls: "is-cyan" },
          { text: "五局三胜", cls: "is-gold" },
        ]);
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v20a2-setup-hero");
        hero.append(
          el("h3", "v20a2-setup-title", "✦ 光轮竞技场充能完毕"),
          el("p", "v20a2-setup-desc", GAME_META.neon_snake.desc),
        );
        refs.setupWrap.append(hero, buildSetupFooter(room, "neon_snake", "启动光轮竞技"));
        return;
      }

      const rk = `${roomKeyOf(room)}:${g.seed || 0}`;
      if (snState.roomKey !== rk) {
        snResetLocal();
        snState.roomKey = rk;
        snState.currSnakes = snCloneSnakes(g.snakes);
      }

      // Sync snake snapshots for 60fps interpolation & eat/KO particles
      const moveKey = `${rk}:${g.round_number}:${g.round_ticks}:${g.move_count}`;
      if (snState.lastMoveKey !== moveKey) {
        const prev = snState.currSnakes;
        const curr = snCloneSnakes(g.snakes);
        if (prev && g.round_ticks > 0) {
          snState.prevSnakes = prev;
          // Fruit eat visual popups
          const hDiff = (curr?.human?.round_score || 0) - (prev?.human?.round_score || 0);
          if (hDiff > 0 && curr?.human?.body?.[0]) {
            const [hx, hy] = curr.human.body[0];
            snSpawnBurst(hx, hy, hDiff >= 25 ? "#fde047" : "#34d399", 12);
            snState.popups.push({ x: hx * SN_CELL + 16, y: hy * SN_CELL, text: `+${hDiff}`, color: hDiff >= 25 ? "#fef08a" : "#6ee7b7", life: 0.9, maxLife: 0.9 });
          }
          const bDiff = (curr?.bot?.round_score || 0) - (prev?.bot?.round_score || 0);
          if (bDiff > 0 && curr?.bot?.body?.[0]) {
            const [bx, by] = curr.bot.body[0];
            snSpawnBurst(bx, by, bDiff >= 25 ? "#fde047" : "#fda4af", 10);
          }
        } else {
          snState.prevSnakes = null;
        }
        snState.currSnakes = curr;
        snState.lastTickAt = performance.now();
        snState.lastMoveKey = moveKey;
      }

      // Detect round KO
      const koKey = `${rk}:${g.round_number}:${g.phase}`;
      if ((g.phase === "round_over" || g.finished) && snState.lastKoKey !== koKey) {
        snState.lastKoKey = koKey;
        snPause();
        snState.koFlash = 1.0;
        if (g.snakes?.human?.alive === false && g.snakes.human.body?.[0]) {
          snSpawnBurst(g.snakes.human.body[0][0], g.snakes.human.body[0][1], "#38bdf8", 24);
        }
        if (g.snakes?.bot?.alive === false && g.snakes.bot.body?.[0]) {
          snSpawnBurst(g.snakes.bot.body[0][0], g.snakes.bot.body[0][1], "#f43f5e", 24);
        }
        const rr = g.last_round_result;
        if (rr) {
          flashStageBanner(rr.winner === "human" ? "⚡ KO！你拿下本回合胜利！" : (rr.winner === "draw" ? "💥 双方光轮同归于尽！" : "💥 本回合光轮失利！"), 2400);
        }
        getSfx().error?.();
      }

      const s = refs.sn;
      const isSolo = g.mode === "solo";
      const targetWins = Number(g.target_round_wins || 3);
      const hWins = Number(g.round_wins?.human || 0);
      const bWins = Number(g.round_wins?.bot || 0);
      const hs = g.snakes?.human || {};
      const bs = g.snakes?.bot || {};

      s.hud.classList.toggle("is-solo", isSolo);
      s.botCard.card.hidden = isSolo;
      s.botCard.nameEl.textContent = `${getBotName()} · 绯红光轮`;

      s.humanCard.pipNodes.forEach((p, idx) => {
        p.hidden = isSolo || idx >= targetWins;
        p.classList.toggle("is-lit", idx < hWins);
      });
      s.botCard.pipNodes.forEach((p, idx) => {
        p.hidden = idx >= targetWins;
        p.classList.toggle("is-lit", idx < bWins);
      });

      s.humanCard.meta.replaceChildren(
        el("span", "v20a2-pill is-cyan", `本局 ${hs.round_score || 0}`),
        el("span", "v20a2-pill", `总分 ${g.total_scores?.human || 0}`),
        el("span", "v20a2-pill", `长度 ${hs.length || hs.body?.length || 0}`),
        ...(Number(hs.boost_ticks || 0) > 0 ? [el("span", "v20a2-pill is-amber", `⚡加速 ${hs.boost_ticks}`)] : []),
      );

      if (!isSolo) {
        s.botCard.meta.replaceChildren(
          el("span", "v20a2-pill is-danger", `本局 ${bs.round_score || 0}`),
          el("span", "v20a2-pill", `总分 ${g.total_scores?.bot || 0}`),
          el("span", "v20a2-pill", `长度 ${bs.length || bs.body?.length || 0}`),
          ...(Number(bs.boost_ticks || 0) > 0 ? [el("span", "v20a2-pill is-amber", `⚡加速 ${bs.boost_ticks}`)] : []),
        );
      }

      s.roundLabel.textContent = `第 ${g.round_number || 1} 局`;
      s.tickLabel.textContent = `${g.round_ticks || 0} / 400 步`;
      s.statePill.textContent = g.finished
        ? "已完赛"
        : (g.phase === "round_over" ? "回合结算" : (snState.running ? "驰骋中" : "已暂停"));

      setPills(refs.pillsEl, [
        { text: isSolo ? "单人光轮" : `比分 ${hWins} : ${bWins}`, cls: "is-gold" },
        { text: `第 ${g.round_number || 1} 回合`, cls: "is-cyan" },
      ]);
      refs.statusText.textContent = g.status_text || "";
      refs.statusBadge.textContent = snState.running ? "实时同步中" : (g.phase === "round_over" ? "等待下一局" : "按方向键启动");

      // Controls state
      const canPlay = Boolean(room.is_player && !g.finished && g.phase === "playing");
      s.playBtn.disabled = !room.is_player || g.finished;
      s.playBtn.textContent = g.phase === "round_over"
        ? "开启下一回合 ▸"
        : (snState.running ? "⏸ 暂停" : "▶ 启动光轮");
      s.stepBtn.disabled = !canPlay || snState.inFlight;
      SN_PACES.forEach((p) => {
        s.paceButtons[p.id].classList.toggle("is-active", snState.paceId === p.id);
      });
      s.resignBtn.disabled = !room.is_player || g.finished || busy;
      s.resignBtn.textContent = resignConfirm.neon_snake ? "确认认输？" : "认输";
      s.dpadBtns.forEach((btn) => { btn.disabled = !room.is_player || g.finished; });

      // Round Over Banner
      const showRoundOver = g.phase === "round_over" && !g.finished;
      s.roundBanner.hidden = !showRoundOver;
      if (showRoundOver && g.last_round_result) {
        const rr = g.last_round_result;
        const winTxt = rr.winner === "human" ? "✦ 你赢下本回合！" : (rr.winner === "draw" ? "⚔ 本回合平局" : "✦ 对手赢下本回合");
        const deathBits = [];
        if (rr.human_death) deathBits.push(`你：${SN_DEATH_ZH[rr.human_death] || rr.human_death}`);
        if (rr.bot_death) deathBits.push(`对手：${SN_DEATH_ZH[rr.bot_death] || rr.bot_death}`);
        s.roundTitle.textContent = `第 ${rr.round} 回合 · ${winTxt}`;
        s.roundSub.textContent = `${rr.reason || ""}${deathBits.length ? `（${deathBits.join(" / ")}）` : ""}`;
        s.nextRoundBtn.disabled = !room.is_player || busy;
      }

      renderFinishBanner(refs, room, g, [
        { text: `总比分 ${hWins} : ${bWins}`, cls: "is-gold" },
        { text: `我方总分 ${g.total_scores?.human || 0}`, cls: "is-cyan" },
        ...(!isSolo ? [{ text: `对手总分 ${g.total_scores?.bot || 0}`, cls: "is-danger" }] : []),
      ]);
      renderEventsLog(refs.historyList, g.events);

      drawNeonSnakeCanvas(g, performance.now());
      snEnsureRaf();
    }

    /* ========================================================================
       GAME 3: 星轨祖玛 (starlight_zuma)
       ======================================================================== */

    function zmResetLocal() {
      if (zmState.rafId) {
        window.cancelAnimationFrame(zmState.rafId);
        zmState.rafId = 0;
      }
      zmState.roomKey = "";
      zmState.aimAngle = -Math.PI / 2;
      zmState.pointerPos = null;
      zmState.hoverTarget = null;
      zmState.prevOrbPos.clear();
      zmState.currOrbPos.clear();
      zmState.lerpStart = 0;
      zmState.lastShotKey = "";
      zmState.lastFxMove = -1;
      zmState.prevHumanScore = 0;
      zmState.awaitingShotRes = false;
      zmState.projectile = null;
      zmState.particles = [];
      zmState.arcs = [];
      zmState.banners = [];
    }

    function zmToCanvas(nx, ny) {
      return {
        x: ZM_PAD + nx * (ZM_W - ZM_PAD * 2),
        y: ZM_PAD + ny * (ZM_H - ZM_PAD * 2),
      };
    }

    function zmCanAct(room, g) {
      return Boolean(room?.is_player && room?.status === "active" && g && !g.finished && g.turn === "human" && !busy);
    }

    function zmComputeHoverTarget(g, pt) {
      const track = g?.tracks?.human;
      if (!track || !pt) return null;
      const shooter = zmToCanvas(g.shooter_pos?.x ?? 0.5, g.shooter_pos?.y ?? 0.5);
      const dx = pt.x - shooter.x;
      const dy = pt.y - shooter.y;
      if (Math.hypot(dx, dy) < 34) return null; // Over central turret (click to swap)

      const orbs = Array.isArray(track.orbs) ? track.orbs : [];
      if (!orbs.length) {
        return { index: 0, side: "before", x: pt.x, y: pt.y, insertPos: 0, preview: { maxCombo: 0, removed: 0 } };
      }

      // 1. Direct proximity hit (super friendly for clicking directly on a marble or mobile tap!)
      let bestIdx = -1;
      let bestDist = Infinity;
      orbs.forEach((o, i) => {
        const op = zmToCanvas(o.x, o.y);
        const d = Math.hypot(pt.x - op.x, pt.y - op.y);
        if (d < 34 && d < bestDist) {
          bestDist = d;
          bestIdx = i;
        }
      });

      // 2. Fallback raycast from central turret along aim angle (matches Python engine!)
      if (bestIdx === -1) {
        const ang = Math.atan2(dy, dx);
        const rx = Math.cos(ang);
        const ry = Math.sin(ang);
        let bestMetric = Infinity;
        orbs.forEach((o, i) => {
          const op = zmToCanvas(o.x, o.y);
          const vx = op.x - shooter.x;
          const vy = op.y - shooter.y;
          const proj = vx * rx + vy * ry;
          if (proj <= 0) return;
          const perp = Math.abs(vx * ry - vy * rx);
          const metric = perp * 3.0 + proj * 0.08;
          if (metric < bestMetric) {
            bestMetric = metric;
            bestIdx = i;
          }
        });
        if (bestIdx === -1) bestIdx = orbs.length - 1;
      }

      const targetOrb = orbs[bestIdx];
      const tp = zmToCanvas(targetOrb.x, targetOrb.y);

      // Compute tangent along the chain to pick before vs after cleanly
      const prevOrb = orbs[Math.max(0, bestIdx - 1)];
      const nextOrb = orbs[Math.min(orbs.length - 1, bestIdx + 1)];
      const pPrev = zmToCanvas(prevOrb.x, prevOrb.y);
      const pNext = zmToCanvas(nextOrb.x, nextOrb.y);
      let tx = pNext.x - pPrev.x;
      let ty = pNext.y - pPrev.y;
      const tLen = Math.hypot(tx, ty) || 1;
      tx /= tLen;
      ty /= tLen;

      const dot = (pt.x - tp.x) * tx + (pt.y - tp.y) * ty;
      const side = dot >= 0 ? "after" : "before";
      const insertPos = side === "before" ? bestIdx : bestIdx + 1;
      const offsetSign = side === "after" ? 1 : -1;
      const preview = zmPreviewCombo(orbs, track.current_orb, insertPos);

      return {
        index: bestIdx,
        side,
        insertPos,
        orbX: tp.x,
        orbY: tp.y,
        x: tp.x + tx * 11 * offsetSign,
        y: tp.y + ty * 11 * offsetSign,
        preview,
      };
    }

    function zmSpawnShatter(x, y, colorId) {
      if (isLite()) return;
      const meta = ZUMA_ORBS[colorId] || ZUMA_ORBS.amber;
      for (let i = 0; i < 10; i += 1) {
        const ang = (Math.PI * 2 * i) / 10 + Math.random() * 0.4;
        const spd = 70 + Math.random() * 140;
        zmState.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          r: 2.2 + Math.random() * 2.8,
          color: i % 2 === 0 ? meta.hi : meta.fill,
          life: 0.5 + Math.random() * 0.3,
          maxLife: 0.8,
        });
      }
    }

    function zmEnsureRaf() {
      if (zmState.rafId || activeMountedGame !== "starlight_zuma" || !mountedRefs?.zm) return;
      zmState.lastTs = performance.now();
      const tick = (now) => {
        if (activeMountedGame !== "starlight_zuma" || !mountedRefs?.zm) {
          zmState.rafId = 0;
          return;
        }
        const dt = Math.min(0.05, Math.max(0.001, (now - zmState.lastTs) / 1000));
        zmState.lastTs = now;

        if (zmState.projectile && now - zmState.projectile.start >= zmState.projectile.dur) {
          zmState.projectile = null;
        }
        for (let i = zmState.particles.length - 1; i >= 0; i -= 1) {
          const p = zmState.particles[i];
          p.life -= dt;
          if (p.life <= 0) { zmState.particles.splice(i, 1); continue; }
          p.x += p.vx * dt;
          p.y += p.vy * dt;
          p.vx *= 0.95;
          p.vy *= 0.95;
        }
        for (let i = zmState.arcs.length - 1; i >= 0; i -= 1) {
          zmState.arcs[i].life -= dt;
          if (zmState.arcs[i].life <= 0) zmState.arcs.splice(i, 1);
        }
        for (let i = zmState.banners.length - 1; i >= 0; i -= 1) {
          const b = zmState.banners[i];
          b.life -= dt;
          b.y -= 24 * dt;
          if (b.life <= 0) zmState.banners.splice(i, 1);
        }

        const g = host?.getRoom?.()?.game;
        drawZumaCanvas(g, now);

        const keepAlive = !isLite()
          ? Boolean(g)
          : Boolean(zmState.projectile || zmState.particles.length || zmState.banners.length);
        if (!keepAlive) {
          zmState.rafId = 0;
          return;
        }
        zmState.rafId = window.requestAnimationFrame(tick);
      };
      zmState.rafId = window.requestAnimationFrame(tick);
    }

    function drawZumaOrb(ctx, x, y, rad, colorId, isHead = false) {
      const m = ZUMA_ORBS[colorId] || ZUMA_ORBS.ruby;
      ctx.save();
      ctx.translate(x, y);

      if (isHead) {
        ctx.strokeStyle = "rgba(254, 240, 138, 0.85)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(0, 0, rad + 3.5, 0, Math.PI * 2);
        ctx.stroke();
      }

      const grad = ctx.createRadialGradient(-rad * 0.32, -rad * 0.35, rad * 0.1, 0, 0, rad);
      grad.addColorStop(0, m.hi);
      grad.addColorStop(0.5, m.fill);
      grad.addColorStop(1, m.deep);
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = "rgba(255, 255, 255, 0.42)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // Inner crisp constellation glyph
      ctx.fillStyle = "rgba(255, 255, 255, 0.88)";
      ctx.font = `800 ${Math.round(rad * 0.95)}px sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(m.glyph, 0, 0.5);

      ctx.restore();
    }

    function drawZumaCanvas(g, now = performance.now()) {
      const canvas = mountedRefs?.zm?.canvas;
      if (!canvas || !g) return;
      const ctx = prepCanvas(canvas, ZM_W, ZM_H);
      if (!ctx) return;

      const light = isLightTheme();
      const track = g.tracks?.human;
      const shooter = zmToCanvas(g.shooter_pos?.x ?? 0.5, g.shooter_pos?.y ?? 0.5);
      const vortex = zmToCanvas(g.vortex_pos?.x ?? 0.64, g.vortex_pos?.y ?? 0.48);

      // 1. Starlight Nebula Arena Background
      const bg = ctx.createRadialGradient(shooter.x, shooter.y, 24, shooter.x, shooter.y, ZM_W * 0.62);
      if (light) {
        bg.addColorStop(0, "#f8f3e7");
        bg.addColorStop(1, "#e5dac5");
      } else {
        bg.addColorStop(0, "#101936");
        bg.addColorStop(0.65, "#090f24");
        bg.addColorStop(1, "#050814");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, ZM_W, ZM_H);

      // Subtle astrolabe compass circles
      ctx.save();
      ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.14)" : "rgba(207, 169, 98, 0.11)";
      ctx.lineWidth = 1;
      [84, 162, 232].forEach((r) => {
        ctx.beginPath();
        ctx.arc(shooter.x, shooter.y, r, 0, Math.PI * 2);
        ctx.stroke();
      });
      ctx.restore();

      // 2. Cubic Bezier Constellation Spiral Track
      const segs = Array.isArray(g.track_bezier_segments) ? g.track_bezier_segments : [];
      if (segs.length > 0) {
        const traceTrack = () => {
          ctx.beginPath();
          segs.forEach((seg, idx) => {
            const p0 = zmToCanvas(seg[0][0], seg[0][1]);
            const p1 = zmToCanvas(seg[1][0], seg[1][1]);
            const p2 = zmToCanvas(seg[2][0], seg[2][1]);
            const p3 = zmToCanvas(seg[3][0], seg[3][1]);
            if (idx === 0) ctx.moveTo(p0.x, p0.y);
            ctx.bezierCurveTo(p1.x, p1.y, p2.x, p2.y, p3.x, p3.y);
          });
        };

        // Deep carved groove
        ctx.save();
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        traceTrack();
        ctx.strokeStyle = light ? "rgba(120, 92, 46, 0.24)" : "rgba(4, 7, 18, 0.85)";
        ctx.lineWidth = 26;
        ctx.stroke();

        // Outer constellation rail
        traceTrack();
        ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.42)" : "rgba(207, 169, 98, 0.34)";
        ctx.lineWidth = 18;
        ctx.stroke();

        // Inner glowing starlight dashed center line
        traceTrack();
        ctx.strokeStyle = light ? "rgba(255, 250, 235, 0.72)" : "rgba(125, 211, 252, 0.26)";
        ctx.lineWidth = 2;
        ctx.setLineDash([6, 8]);
        ctx.stroke();
        ctx.restore();

        // Entrance Portal at seg[0][0]
        const ent = zmToCanvas(segs[0][0][0], segs[0][0][1]);
        ctx.save();
        ctx.fillStyle = light ? "#9c7124" : "#cfa962";
        ctx.beginPath();
        ctx.arc(ent.x, ent.y, 11, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = light ? "#fffdf8" : "#070b18";
        ctx.beginPath();
        ctx.arc(ent.x, ent.y, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // 3. Swirling Black Hole Vortex at track end
      const danger = Number(track?.danger_ratio || 0);
      const vRot = now * (danger > 0.72 ? 0.0045 : 0.0024);
      ctx.save();
      ctx.translate(vortex.x, vortex.y);

      const vAura = ctx.createRadialGradient(0, 0, 4, 0, 0, 34);
      vAura.addColorStop(0, "rgba(0, 0, 0, 0.96)");
      vAura.addColorStop(0.42, danger > 0.75 ? "rgba(239, 68, 68, 0.72)" : "rgba(139, 92, 246, 0.62)");
      vAura.addColorStop(0.76, danger > 0.75 ? "rgba(245, 158, 11, 0.25)" : "rgba(56, 189, 248, 0.20)");
      vAura.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = vAura;
      ctx.beginPath();
      ctx.arc(0, 0, 34, 0, Math.PI * 2);
      ctx.fill();

      // Rotating accretion spiral arms
      ctx.rotate(vRot);
      for (let arm = 0; arm < 3; arm += 1) {
        ctx.save();
        ctx.rotate((Math.PI * 2 * arm) / 3);
        ctx.strokeStyle = danger > 0.75 ? "#fca5a5" : "#d8b4fe";
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.arc(0, 0, 17, 0, Math.PI * 0.75);
        ctx.stroke();
        ctx.strokeStyle = "#f5d896";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.arc(0, 0, 23, 0.4, Math.PI * 0.95);
        ctx.stroke();
        ctx.restore();
      }

      // Event horizon dark core
      ctx.fillStyle = "#03050c";
      ctx.strokeStyle = danger > 0.75 ? "#ef4444" : "#c084fc";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(0, 0, 11, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();

      // 4. Aim Sightline & Insertion Reticle
      const canAct = zmCanAct(host?.getRoom?.(), g);
      if (canAct && zmState.hoverTarget && track) {
        const ht = zmState.hoverTarget;
        const orbMeta = ZUMA_ORBS[track.current_orb] || ZUMA_ORBS.ruby;
        ctx.save();
        ctx.strokeStyle = orbMeta.fill;
        ctx.lineWidth = 2.2;
        ctx.setLineDash([7, 6]);
        ctx.beginPath();
        ctx.moveTo(shooter.x, shooter.y);
        ctx.lineTo(ht.x, ht.y);
        ctx.stroke();
        ctx.setLineDash([]);

        // Glowing ghost orb at insertion slot
        ctx.globalAlpha = 0.75;
        ctx.fillStyle = orbMeta.glow;
        ctx.beginPath();
        ctx.arc(ht.x, ht.y, 15, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = "#fff8eb";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(ht.x, ht.y, 12.5, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // 5. Star-Orbs along the Spiral (with smooth rollback interpolation!)
      const orbs = Array.isArray(track?.orbs) ? track.orbs : [];
      const lerpAlpha = clamp((now - zmState.lerpStart) / 220, 0, 1);
      const orbRad = 12.5;
      orbs.forEach((o, idx) => {
        const targetPos = zmToCanvas(o.x, o.y);
        const prev = zmState.prevOrbPos.get(o.id);
        const ox = prev && lerpAlpha < 1 ? lerp(prev.x, targetPos.x, lerpAlpha) : targetPos.x;
        const oy = prev && lerpAlpha < 1 ? lerp(prev.y, targetPos.y, lerpAlpha) : targetPos.y;
        const isTarget = zmState.hoverTarget && zmState.hoverTarget.index === idx;
        drawZumaOrb(ctx, ox, oy, isTarget ? orbRad + 1.5 : orbRad, o.color, idx === orbs.length - 1);
      });

      // Live tactical combo preview tag above hover target
      if (canAct && zmState.hoverTarget?.preview?.maxCombo >= 1) {
        const ht = zmState.hoverTarget;
        const mc = ht.preview.maxCombo;
        const tag = mc >= 2 ? `⚡ 磁吸连消 ×${mc}!` : `✦ 三连消除 (${ht.preview.removed}珠)`;
        ctx.save();
        ctx.font = '800 12px "PingFang SC", "Microsoft YaHei", sans-serif';
        const tw = ctx.measureText(tag).width + 16;
        const bx = clamp(ht.x - tw / 2, 8, ZM_W - tw - 8);
        const by = clamp(ht.y - 34, 8, ZM_H - 30);
        ctx.fillStyle = mc >= 2 ? "rgba(184, 66, 45, 0.92)" : "rgba(15, 23, 46, 0.90)";
        roundRectPath(ctx, bx, by, tw, 22, 4);
        ctx.fill();
        ctx.strokeStyle = "#f7dfa6";
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.fillStyle = "#fff8eb";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(tag, bx + tw / 2, by + 11);
        ctx.restore();
      }

      // 6. Central Celestial Turret
      ctx.save();
      ctx.translate(shooter.x, shooter.y);
      ctx.rotate(zmState.aimAngle);

      // Outer astrolabe base ring
      const baseGrad = ctx.createRadialGradient(0, 0, 6, 0, 0, 32);
      baseGrad.addColorStop(0, light ? "#d8c49a" : "#22335c");
      baseGrad.addColorStop(1, light ? "#8e6a2a" : "#0e1730");
      ctx.fillStyle = baseGrad;
      ctx.strokeStyle = light ? "#7e5918" : "#cfa962";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(0, 0, 29, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Turret brass barrel pointing right (+X)
      ctx.fillStyle = light ? "#9c7124" : "#cfa962";
      roundRectPath(ctx, 14, -9, 22, 18, 5);
      ctx.fill();
      ctx.strokeStyle = "#fff8eb";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // Current orb in barrel muzzle
      if (track?.current_orb) {
        drawZumaOrb(ctx, 22, 0, 12, track.current_orb, false);
      }
      // Next orb docked on rear socket
      if (track?.next_orb) {
        drawZumaOrb(ctx, -14, 0, 7.5, track.next_orb, false);
      }
      ctx.restore();

      // 7. Animated Launching Marble Projectile
      if (zmState.projectile) {
        const pr = zmState.projectile;
        const p = clamp((now - pr.start) / pr.dur, 0, 1);
        const px = lerp(pr.sx, pr.tx, p);
        const py = lerp(pr.sy, pr.ty, p);
        drawZumaOrb(ctx, px, py, 12.5, pr.color, false);
      }

      // 8. Magnetic Rollback Arcs
      zmState.arcs.forEach((arc) => {
        const a = clamp(arc.life / arc.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = a;
        ctx.strokeStyle = "#f7dfa6";
        ctx.lineWidth = 3 * a + 1;
        ctx.beginPath();
        ctx.arc(arc.x, arc.y, 18 + (1 - a) * 44, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      });

      // 9. Shatter Particles
      zmState.particles.forEach((p) => {
        ctx.save();
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      });

      // 10. Magnetic Chain-Combo Banners
      ctx.save();
      ctx.font = '900 20px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      zmState.banners.forEach((b) => {
        const a = clamp(b.life / b.maxLife, 0, 1);
        ctx.globalAlpha = a;
        ctx.lineWidth = 5;
        ctx.strokeStyle = "rgba(5, 9, 22, 0.88)";
        ctx.strokeText(b.text, clamp(b.x, 96, ZM_W - 96), clamp(b.y, 32, ZM_H - 24));
        ctx.fillStyle = b.color;
        ctx.fillText(b.text, clamp(b.x, 96, ZM_W - 96), clamp(b.y, 32, ZM_H - 24));
      });
      ctx.restore();
    }

    function zmDoSwapOrb() {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!zmCanAct(room, g)) return;
      getSfx().click?.();
      sendV20Action({ action: "swap_orb" }, "切换星珠失败");
    }

    function zmTriggerShotFx(shotData) {
      if (!shotData) return;
      const steps = Array.isArray(shotData.combo_steps) ? shotData.combo_steps : [];
      if (steps.length > 0) {
        steps.forEach((st) => {
          (st.removed_ids || []).forEach((oid) => {
            const pos = zmState.prevOrbPos.get(oid);
            if (pos) zmSpawnShatter(pos.x, pos.y, st.color);
          });
        });
        const mc = Number(shotData.max_combo || 0);
        if (mc >= 2) {
          zmState.arcs.push({ x: ZM_W / 2, y: ZM_H / 2, life: 0.75, maxLife: 0.75 });
          const comboBanner = mc >= 4 ? `🔥 ×${mc} 传奇磁吸连消! +${shotData.score_gain}` : `⚡ ×${mc} 磁吸回退连消! +${shotData.score_gain}`;
          zmState.banners.push({ x: ZM_W / 2, y: ZM_H * 0.36, text: comboBanner, color: "#fef08a", life: 1.5, maxLife: 1.5 });
          flashStageBanner(comboBanner + (shotData.surge_sent_t > 0 ? " · 已向对手发射加速冲击！" : ""), 2400);
          getSfx().win?.();
        } else if (mc === 1) {
          zmState.banners.push({ x: ZM_W / 2, y: ZM_H * 0.40, text: `✦ 三连消除 +${shotData.score_gain}`, color: "#7dd3fc", life: 1.15, maxLife: 1.15 });
          getSfx().chime?.();
        }
      }
    }

    function zmTriggerScoreFallbackFx(hTrack, gain) {
      const liveIds = new Set((hTrack?.orbs || []).map((o) => o.id));
      zmState.prevOrbPos.forEach((pos, oid) => {
        if (!liveIds.has(oid)) zmSpawnShatter(pos.x, pos.y, "amber");
      });
      const tag = gain >= 180 ? `⚡ 磁吸回退连消! +${gain}` : `✦ 命中消除 +${gain}`;
      zmState.banners.push({ x: ZM_W / 2, y: ZM_H * 0.38, text: tag, color: gain >= 180 ? "#fef08a" : "#7dd3fc", life: 1.35, maxLife: 1.35 });
      if (gain >= 180) flashStageBanner(tag, 2200);
    }

    async function zmFireAt(target) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!zmCanAct(room, g) || !target) return;
      const track = g.tracks?.human;
      const shooter = zmToCanvas(g.shooter_pos?.x ?? 0.5, g.shooter_pos?.y ?? 0.5);

      // Snapshot current orb coordinates for smooth post-shot rollback interpolation
      zmState.prevOrbPos.clear();
      (track?.orbs || []).forEach((o) => {
        zmState.prevOrbPos.set(o.id, zmToCanvas(o.x, o.y));
      });

      zmState.projectile = {
        sx: shooter.x,
        sy: shooter.y,
        tx: target.x,
        ty: target.y,
        color: track?.current_orb || "ruby",
        start: performance.now(),
        dur: 155,
      };
      getSfx().click?.();
      zmEnsureRaf();

      const payload = {
        action: "shoot",
        target_index: target.index,
        insert_side: target.side,
      };
      const preScore = Number(track?.score || 0);
      zmState.awaitingShotRes = true;
      try {
        const data = await sendV20Action(payload, "发射星珠失败");
        const freshG = host?.getRoom?.()?.game;
        const curMove = Number(freshG?.move_count ?? -1);
        const shotRes = data?.result || data;
        if (shotRes?.action === "shoot" && shotRes?.actor === "human") {
          zmState.lastFxMove = curMove;
          zmTriggerShotFx(shotRes);
          zmEnsureRaf();
        } else if (freshG && zmState.lastFxMove !== curMove) {
          const ls = freshG.last_shot;
          const hTrackNow = freshG.tracks?.human;
          const hScoreNow = Number(hTrackNow?.score || 0);
          if (ls && ls.actor === "human" && Array.isArray(ls.combo_steps) && ls.combo_steps.length > 0) {
            zmTriggerShotFx(ls);
            zmEnsureRaf();
          } else if (hScoreNow > preScore) {
            zmTriggerScoreFallbackFx(hTrackNow, hScoreNow - preScore);
            zmEnsureRaf();
          }
          zmState.lastFxMove = curMove;
        }
      } finally {
        zmState.awaitingShotRes = false;
        zmState.prevHumanScore = Number(host?.getRoom?.()?.game?.tracks?.human?.score || preScore);
      }
    }

    function buildZumaBody(refs) {
      const hud = el("div", "v20a2-zm-hud");

      const makeTrackCard = (cls, name) => {
        const card = el("div", `v20a2-zm-track-card ${cls}`);
        const head = el("div", "v20a2-fighter-head");
        const nameEl = el("span", "v20a2-fighter-name", name);
        const scorePill = el("span", "v20a2-pill is-gold", "0 分");
        head.append(nameEl, scorePill);
        const dangerGauge = createSvgGauge("is-danger-safe", [75]);
        const meta = el("div", "v20a2-fighter-meta");
        card.append(head, dangerGauge.row, meta);
        return { card, nameEl, scorePill, dangerGauge, meta };
      };

      const humanTrack = makeTrackCard("is-human", "你的星轨");
      const botTrack = makeTrackCard("is-bot", `${getBotName()} 的星轨`);
      hud.append(humanTrack.card, botTrack.card);

      const frame = el("div", "v20a2-canvas-frame is-wide");
      const canvas = el("canvas", "v20a2-canvas");
      canvas.width = ZM_W;
      canvas.height = ZM_H;
      frame.appendChild(canvas);

      canvas.addEventListener("pointermove", (ev) => {
        const g = host?.getRoom?.()?.game;
        if (!g) return;
        const pt = canvasPoint(canvas, ev, ZM_W, ZM_H);
        if (!pt) return;
        zmState.pointerPos = pt;
        const shooter = zmToCanvas(g.shooter_pos?.x ?? 0.5, g.shooter_pos?.y ?? 0.5);
        zmState.aimAngle = Math.atan2(pt.y - shooter.y, pt.x - shooter.x);
        zmState.hoverTarget = zmComputeHoverTarget(g, pt);
        drawZumaCanvas(g, performance.now());
      });

      canvas.addEventListener("pointerdown", (ev) => {
        if (ev.button === 2) return;
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!zmCanAct(room, g)) return;
        const pt = canvasPoint(canvas, ev, ZM_W, ZM_H);
        if (!pt) return;
        const shooter = zmToCanvas(g.shooter_pos?.x ?? 0.5, g.shooter_pos?.y ?? 0.5);
        if (Math.hypot(pt.x - shooter.x, pt.y - shooter.y) < 34) {
          zmDoSwapOrb();
          return;
        }
        zmState.aimAngle = Math.atan2(pt.y - shooter.y, pt.x - shooter.x);
        const target = zmComputeHoverTarget(g, pt);
        zmState.hoverTarget = target;
        if (target) zmFireAt(target);
      });

      canvas.addEventListener("contextmenu", (ev) => {
        ev.preventDefault();
        zmDoSwapOrb();
      });

      canvas.addEventListener("pointerleave", () => {
        zmState.hoverTarget = null;
        drawZumaCanvas(host?.getRoom?.()?.game, performance.now());
      });

      const controls = el("div", "v20a2-zm-controls");
      const orbsBox = el("div", "v20a2-zm-orbs-box");
      const curSlot = el("div", "v20a2-orb-slot");
      const curSwatch = el("span", "v20a2-orb-swatch is-ruby");
      const curText = el("span", "", "当前：红曜");
      curSlot.append(curSwatch, curText);

      const nxtSlot = el("div", "v20a2-orb-slot");
      const nxtSwatch = el("span", "v20a2-orb-swatch is-sapphire");
      const nxtText = el("span", "", "下颗：蓝星");
      nxtSlot.append(nxtSwatch, nxtText);

      const swapBtn = el("button", "v20a2-btn is-sm is-gold", "⇄ 切换星珠 (Space)");
      swapBtn.type = "button";
      swapBtn.addEventListener("click", zmDoSwapOrb);
      orbsBox.append(curSlot, nxtSlot, swapBtn);

      const resignBtn = makeResignButton("starlight_zuma");
      controls.append(orbsBox, resignBtn);

      refs.activeWrap.append(hud, frame, controls);
      refs.zm = {
        hud,
        humanTrack,
        botTrack,
        canvas,
        curSwatch,
        curText,
        nxtSwatch,
        nxtText,
        swapBtn,
        resignBtn,
      };
    }

    function renderZuma(refs, room) {
      const g = room.game;
      const isSetup = room.status === "setup" || room.status === "waiting" || !g;
      const sig = `${roomKeyOf(room)}:${room.status}:${g?.seq || 0}:${g?.move_count || 0}:${g?.tracks?.human?.current_orb || ""}:${g?.tracks?.human?.next_orb || ""}:${setupOpts.starlight_zuma.mode}:${resignConfirm.starlight_zuma ? 1 : 0}:${busy ? 1 : 0}:${getTheme()}:${visitorsSig(room)}`;
      if (renderKeys.starlight_zuma === sig) return;
      renderKeys.starlight_zuma = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;
      refs.statusStrip.hidden = isSetup;

      if (isSetup) {
        zmResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "螺旋 Bézier 星轨", cls: "is-violet" },
          { text: setupOpts.starlight_zuma.mode === "solo" ? "单人挑战" : "1v1 双轨对决", cls: "is-gold" },
        ]);
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v20a2-setup-hero");
        hero.append(
          el("h3", "v20a2-setup-title", "✦ 星轨祖玛发射台就绪"),
          el("p", "v20a2-setup-desc", GAME_META.starlight_zuma.desc),
        );

        const modeGrp = el("div", "v20a2-setup-group");
        modeGrp.appendChild(el("div", "v20a2-setup-label", "选择模式"));
        const mRow = el("div", "v20a2-mode-row");
        [
          ["duel", "⚔ 1v1 双轨竞速（25 发 · 磁吸连消发加速冲击）"],
          ["solo", "🌌 单人清空挑战（无发数上限 · 阻击黑洞）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v20a2-btn is-sm${setupOpts.starlight_zuma.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.starlight_zuma.mode = val;
            renderKeys.starlight_zuma = "";
            render();
          });
          mRow.appendChild(btn);
        });
        modeGrp.appendChild(mRow);

        refs.setupWrap.append(hero, modeGrp, buildSetupFooter(room, "starlight_zuma", "启动星轨祖玛"));
        return;
      }

      const rk = `${roomKeyOf(room)}:${g.seed || 0}`;
      if (zmState.roomKey !== rk) {
        zmResetLocal();
        zmState.roomKey = rk;
      }

      const z = refs.zm;
      const isSolo = g.mode === "solo" || !g.tracks?.bot;
      const hTrack = g.tracks?.human || {};
      const bTrack = g.tracks?.bot || null;
      const canAct = zmCanAct(room, g);

      // Update orb interpolation snapshot & spectator/external combo celebration FX
      const shotKey = `${rk}:${g.move_count || 0}:${g.seq || 0}`;
      if (zmState.lastShotKey !== shotKey) {
        zmState.lerpStart = performance.now();
        const curMove = Number(g.move_count || 0);
        const hScoreNow = Number(hTrack.score || 0);
        if (!zmState.awaitingShotRes) {
          if (zmState.lastShotKey && zmState.lastFxMove !== curMove) {
            const ls = g.last_shot;
            if (ls && ls.actor === "human" && Array.isArray(ls.combo_steps) && ls.combo_steps.length > 0) {
              zmTriggerShotFx(ls);
            } else if (hScoreNow > zmState.prevHumanScore) {
              zmTriggerScoreFallbackFx(hTrack, hScoreNow - zmState.prevHumanScore);
            }
            zmState.lastFxMove = curMove;
          }
          zmState.prevHumanScore = hScoreNow;
        }
        zmState.lastShotKey = shotKey;
      }

      // Sync hover target if pointer is hovering
      if (zmState.pointerPos) {
        zmState.hoverTarget = zmComputeHoverTarget(g, zmState.pointerPos);
      }

      // HUD cards
      z.hud.classList.toggle("is-solo", isSolo);
      z.botTrack.card.hidden = isSolo;
      z.humanTrack.card.classList.toggle("is-active-turn", !g.finished && g.turn === "human");
      z.humanTrack.scorePill.textContent = `${hTrack.score || 0} 分`;

      const hDanger = Number(hTrack.danger_ratio || 0);
      const hDangerCls = hDanger >= 0.78 ? "is-danger-crit" : (hDanger >= 0.56 ? "is-danger-warn" : "is-danger-safe");
      updateSvgGauge(z.humanTrack.dangerGauge, "黑洞迫近度", `${Math.round(hDanger * 100)}%`, hDanger, hDangerCls);

      const hPills = [
        el("span", "v20a2-pill is-cyan", `剩余 ${hTrack.chain_length ?? 0} 珠`),
        el("span", "v20a2-pill", isSolo ? `已射 ${hTrack.shots_used || 0} 发` : `余弹 ${hTrack.shots_remaining ?? 0}/${g.max_shots || 25}`),
        el("span", "v20a2-pill is-gold", `最高连消 ×${hTrack.max_combo || 0}`),
      ];
      if (Number(hTrack.pending_surge_t || 0) > 0) {
        hPills.push(el("span", "v20a2-pill is-danger", `⚡ 待冲 +${Math.round(hTrack.pending_surge_t * 100)}%`));
      }
      z.humanTrack.meta.replaceChildren(...hPills);

      if (!isSolo && bTrack) {
        z.botTrack.nameEl.textContent = `${getBotName()} 的星轨`;
        z.botTrack.card.classList.toggle("is-active-turn", !g.finished && g.turn === "bot");
        z.botTrack.scorePill.textContent = `${bTrack.score || 0} 分`;
        const bDanger = Number(bTrack.danger_ratio || 0);
        const bDangerCls = bDanger >= 0.78 ? "is-danger-crit" : (bDanger >= 0.56 ? "is-danger-warn" : "is-danger-safe");
        updateSvgGauge(z.botTrack.dangerGauge, "对手黑洞迫近度", `${Math.round(bDanger * 100)}%`, bDanger, bDangerCls);
        const bPills = [
          el("span", "v20a2-pill is-danger", `剩余 ${bTrack.chain_length ?? 0} 珠`),
          el("span", "v20a2-pill", `余弹 ${bTrack.shots_remaining ?? 0}/${g.max_shots || 25}`),
          el("span", "v20a2-pill", `最高连消 ×${bTrack.max_combo || 0}`),
        ];
        if (Number(bTrack.pending_surge_t || 0) > 0) {
          bPills.push(el("span", "v20a2-pill is-amber", `⚡ 蓄冲 +${Math.round(bTrack.pending_surge_t * 100)}%`));
        }
        z.botTrack.meta.replaceChildren(...bPills);
      }

      // Controls orb indicators
      const curId = hTrack.current_orb || "ruby";
      const nxtId = hTrack.next_orb || "sapphire";
      z.curSwatch.className = `v20a2-orb-swatch is-${curId}`;
      z.curText.textContent = `当前：${ZUMA_ORBS[curId]?.name || curId}`;
      z.nxtSwatch.className = `v20a2-orb-swatch is-${nxtId}`;
      z.nxtText.textContent = `下颗：${ZUMA_ORBS[nxtId]?.name || nxtId}`;
      z.swapBtn.disabled = !canAct;
      z.resignBtn.disabled = !room.is_player || g.finished || busy;
      z.resignBtn.textContent = resignConfirm.starlight_zuma ? "确认认输？" : "认输";

      setPills(refs.pillsEl, [
        { text: isSolo ? "单人挑战" : "双轨对决", cls: "is-violet" },
        { text: `得分 ${hTrack.score || 0}`, cls: "is-gold" },
        { text: `剩余 ${hTrack.chain_length ?? 0} 珠`, cls: hDanger >= 0.75 ? "is-danger" : "is-cyan" },
      ]);
      refs.statusText.textContent = g.status_text || "";
      refs.statusBadge.textContent = g.finished ? "对局结束" : (g.turn === "human" ? "瞄准发射" : `${getBotName()} 发射中`);

      renderFinishBanner(refs, room, g, [
        { text: `我方 ${hTrack.score || 0} 分`, cls: "is-cyan" },
        ...(!isSolo && bTrack ? [{ text: `对手 ${bTrack.score || 0} 分`, cls: "is-danger" }] : []),
        { text: `最高连消 ×${hTrack.max_combo || 0}`, cls: "is-gold" },
      ]);
      renderEventsLog(refs.historyList, g.events);

      drawZumaCanvas(g, performance.now());
      zmEnsureRaf();
    }

    /* ========================================================================
       GAME 4: 技能记忆翻牌 (memory_duel)
       ======================================================================== */

    function memResetLocal() {
      memState.mismatchTimer = clearTrackedTimer(memState.mismatchTimer);
      memState.shuffleTimer = clearTrackedTimer(memState.shuffleTimer);
      memState.matchTimer = clearTrackedTimer(memState.matchTimer);
      memState.roomKey = "";
      memState.lastMismatchMove = -1;
      memState.mismatchReveal = null;
      memState.lastShuffleSig = "";
      memState.shuffleSet.clear();
      memState.lastMatchSig = "";
      memState.justMatchedSet.clear();
      memState.cardRefs = [];
      memState.cardSymCache = [];
      memState.cardPeekCache = [];
      memState.cardThemeCache = "";
    }

    function memCanAct(room, g) {
      return Boolean(room?.is_player && room?.status === "active" && g && !g.finished && g.turn === "human" && !busy);
    }

    function memFlipCard(idx) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!memCanAct(room, g)) return;
      const card = Array.isArray(g.cards) ? g.cards[idx] : null;
      if (!card || card.matched || card.face_up) return;

      // Immediately clear any lingering mismatch reveal when user takes a new turn
      if (memState.mismatchReveal) {
        memState.mismatchTimer = clearTrackedTimer(memState.mismatchTimer);
        memState.mismatchReveal = null;
      }
      getSfx().click?.();
      sendV20Action({ action: "flip", index: idx }, "翻开星牌失败");
    }

    function memCastSkill(skillId) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!memCanAct(room, g)) return;
      getSfx().chime?.();
      sendV20Action({ action: "skill", skill: skillId }, "施放技能牌失败");
    }

    function buildMemoryBody(refs) {
      const hud = el("div", "v20a2-mem-hud");

      const makeScoreCard = (cls, title) => {
        const card = el("div", `v20a2-fighter-card ${cls}`);
        const top = el("div", "v20a2-fighter-head");
        const nameEl = el("span", "v20a2-fighter-name", title);
        const streakEl = el("span", "v20a2-streak-fire", "");
        streakEl.hidden = true;
        top.append(nameEl, streakEl);
        const scoreBig = el("div", "v20a2-mem-score-big", "0 分");
        const meta = el("div", "v20a2-fighter-meta");
        card.append(top, scoreBig, meta);
        return { card, nameEl, streakEl, scoreBig, meta };
      };

      const humanCard = makeScoreCard("is-human", "你 · 观星者");
      const vsCore = el("div", "v20a2-vs-core");
      const pairCount = el("div", "v20a2-vs-badge", "0 / 18");
      const turnText = el("div", "v20a2-vs-turn", "你的回合");
      vsCore.append(pairCount, turnText);
      const botCard = makeScoreCard("is-bot", getBotName());
      hud.append(humanCard.card, vsCore, botCard.card);

      const doubleBanner = el("div", "v20a2-mem-double-bar", "✦ 双倍星辉已激活！本回合下一次成功配对将获得 ×2 双倍积分！");
      doubleBanner.hidden = true;

      // Persistent 6x6 3D Tarot Card Grid (never destroyed during flips for silky CSS 3D transitions!)
      const grid = el("div", "v20a2-tarot-grid");
      memState.cardRefs = [];
      memState.cardSymCache = new Array(36).fill("");
      memState.cardPeekCache = new Array(36).fill("");

      for (let i = 0; i < 36; i += 1) {
        const btn = el("button", "v20a2-tarot-card");
        btn.type = "button";
        btn.setAttribute("aria-label", `星牌 ${i + 1}`);
        const inner = el("div", "v20a2-tarot-inner");

        const back = el("div", "v20a2-tarot-back");
        back.appendChild(createTarotBackSvg());
        const peekBox = el("div", "v20a2-tarot-peek");
        peekBox.hidden = true;
        back.appendChild(peekBox);

        const front = el("div", "v20a2-tarot-front");
        const frontArt = el("div", "");
        const frontLabel = el("span", "v20a2-tarot-label", "");
        const ownerTag = el("span", "v20a2-tarot-owner", "");
        ownerTag.hidden = true;
        front.append(ownerTag, frontArt, frontLabel);

        inner.append(back, front);
        btn.appendChild(inner);
        btn.addEventListener("click", () => memFlipCard(i));
        grid.appendChild(btn);
        memState.cardRefs.push({ btn, peekBox, front, frontArt, frontLabel, ownerTag });
      }

      // 3 Tactile 1-Use Skill Cards
      const skillsRow = el("div", "v20a2-mem-skills");
      const skillRefs = {};
      MEM_SKILL_CARDS.forEach((sk) => {
        const card = el("button", "v20a2-mem-skill-card");
        card.type = "button";
        const head = el("div", "v20a2-mem-skill-head");
        const titleEl = el("span", "v20a2-mem-skill-title", `${sk.icon} ${sk.label}`);
        const stateEl = el("span", "v20a2-mem-skill-state", "1 次可用");
        head.append(titleEl, stateEl);
        const descEl = el("span", "v20a2-mem-skill-desc", sk.desc);
        card.append(head, descEl);
        card.addEventListener("click", () => memCastSkill(sk.id));
        skillRefs[sk.id] = { card, stateEl, descEl };
        skillsRow.appendChild(card);
      });

      const bottomRow = el("div", "v20a2-toolbar");
      const peekNotice = el("span", "v20a2-pill is-violet", "");
      peekNotice.hidden = true;
      const resignBtn = makeResignButton("memory_duel");
      bottomRow.append(peekNotice, resignBtn);

      refs.activeWrap.append(hud, doubleBanner, grid, skillsRow, bottomRow);
      refs.mem = {
        humanCard,
        botCard,
        pairCount,
        turnText,
        doubleBanner,
        grid,
        skillRefs,
        peekNotice,
        resignBtn,
      };
    }

    function renderMemoryDuel(refs, room) {
      const g = room.game;
      const isSetup = room.status === "setup" || room.status === "waiting" || !g;
      const mismatchKey = memState.mismatchReveal ? memState.mismatchReveal.moveCount : 0;
      const sig = `${roomKeyOf(room)}:${room.status}:${g?.seq || 0}:${g?.move_count || 0}:${mismatchKey}:${memState.shuffleSet.size}:${memState.justMatchedSet.size}:${resignConfirm.memory_duel ? 1 : 0}:${busy ? 1 : 0}:${getTheme()}:${visitorsSig(room)}`;
      if (renderKeys.memory_duel === sig) return;
      renderKeys.memory_duel = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;
      refs.statusStrip.hidden = isSetup;

      if (isSetup) {
        memState.mismatchTimer = clearTrackedTimer(memState.mismatchTimer);
        memState.shuffleTimer = clearTrackedTimer(memState.shuffleTimer);
        memState.matchTimer = clearTrackedTimer(memState.matchTimer);
        memState.mismatchReveal = null;
        memState.shuffleSet.clear();
        memState.justMatchedSet.clear();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "6×6 十八星象", cls: "is-violet" },
          { text: "三大战术技能牌", cls: "is-gold" },
        ]);
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v20a2-setup-hero");
        hero.append(
          el("h3", "v20a2-setup-title", "✦ 星象塔罗牌阵已铺展"),
          el("p", "v20a2-setup-desc", GAME_META.memory_duel.desc),
        );
        refs.setupWrap.append(hero, buildSetupFooter(room, "memory_duel", "开启翻牌对决"));
        return;
      }

      const rk = `${roomKeyOf(room)}:${g.seed || 0}`;
      if (memState.roomKey !== rk) {
        memState.mismatchTimer = clearTrackedTimer(memState.mismatchTimer);
        memState.shuffleTimer = clearTrackedTimer(memState.shuffleTimer);
        memState.matchTimer = clearTrackedTimer(memState.matchTimer);
        memState.roomKey = rk;
        memState.lastMismatchMove = -1;
        memState.mismatchReveal = null;
        memState.lastShuffleSig = "";
        memState.shuffleSet.clear();
        memState.lastMatchSig = "";
        memState.justMatchedSet.clear();
        memState.cardThemeCache = "";
      }

      // Brief reveal pause on new last_mismatch
      if (g.last_mismatch && typeof g.last_mismatch.move_count === "number" && g.last_mismatch.move_count !== memState.lastMismatchMove) {
        memState.lastMismatchMove = g.last_mismatch.move_count;
        const map = {};
        (g.last_mismatch.cards || []).forEach((c) => {
          if (typeof c.index === "number" && c.symbol) map[c.index] = c.symbol;
        });
        memState.mismatchReveal = { moveCount: g.last_mismatch.move_count, map };
        memState.mismatchTimer = clearTrackedTimer(memState.mismatchTimer);
        memState.mismatchTimer = addTrackedTimer(() => {
          memState.mismatchReveal = null;
          memState.mismatchTimer = 0;
          renderKeys.memory_duel = "";
          render();
        }, 1250);
      }

      // Shuffle Nebula swirl highlight (deduplicated by shuffle-use count + indices so follow-up skills never re-fire)
      const shufUsedCount = (g.players?.human?.skills?.shuffle_nebula === false ? 1 : 0)
        + (g.players?.bot?.skills?.shuffle_nebula === false ? 1 : 0);
      const shuffleSig = Array.isArray(g.last_shuffle_indices) && g.last_shuffle_indices.length > 0
        ? `${shufUsedCount}:${g.last_shuffle_indices.join(",")}`
        : "";
      if (shuffleSig && shuffleSig !== memState.lastShuffleSig) {
        memState.lastShuffleSig = shuffleSig;
        memState.shuffleSet = new Set(g.last_shuffle_indices);
        flashStageBanner("🌀 乱流洗牌触发！6 张未翻星牌已发生星轨错位！", 2200);
        memState.shuffleTimer = clearTrackedTimer(memState.shuffleTimer);
        memState.shuffleTimer = addTrackedTimer(() => {
          memState.shuffleSet.clear();
          memState.shuffleTimer = 0;
          renderKeys.memory_duel = "";
          render();
        }, 850);
      }

      // Match celebration (deduplicated by matched_pairs + pair indices so follow-up skills never re-fire)
      const matchSig = g.last_match && Array.isArray(g.last_match.indices)
        ? `${g.matched_pairs || 0}:${g.last_match.indices.join(",")}`
        : "";
      if (matchSig && matchSig !== memState.lastMatchSig) {
        memState.lastMatchSig = matchSig;
        memState.justMatchedSet = new Set(g.last_match.indices || []);
        const lm = g.last_match;
        const who = lm.actor === "human" ? "你" : getBotName();
        const dbl = lm.double_applied ? "【×2双倍星辉】" : "";
        const stk = lm.streak >= 2 ? ` 🔥${lm.streak}连击!` : "";
        flashStageBanner(`✦ ${who}成功配对${dbl}${stk} +${lm.points_gained} 分 · 额外回合！`, 2000);
        getSfx().chime?.();
        memState.matchTimer = clearTrackedTimer(memState.matchTimer);
        memState.matchTimer = addTrackedTimer(() => {
          memState.justMatchedSet.clear();
          memState.matchTimer = 0;
          renderKeys.memory_duel = "";
          render();
        }, 700);
      }

      const m = refs.mem;
      const human = g.players?.human || {};
      const bot = g.players?.bot || {};
      const canAct = memCanAct(room, g);
      const light = isLightTheme();
      const themeChanged = memState.cardThemeCache !== getTheme();
      memState.cardThemeCache = getTheme();

      // Header & Scoreboard
      m.humanCard.card.classList.toggle("is-active-turn", !g.finished && g.turn === "human");
      m.botCard.card.classList.toggle("is-active-turn", !g.finished && g.turn === "bot");
      m.botCard.nameEl.textContent = getBotName();

      m.humanCard.scoreBig.textContent = `${human.score || 0} 分`;
      m.botCard.scoreBig.textContent = `${bot.score || 0} 分`;

      const hStreak = Number(human.streak || 0);
      m.humanCard.streakEl.hidden = hStreak < 1;
      m.humanCard.streakEl.classList.toggle("is-hot", hStreak >= 2);
      m.humanCard.streakEl.textContent = hStreak >= 2 ? `🔥 ${hStreak} 连击 +2` : "✦ 1 连击";

      const bStreak = Number(bot.streak || 0);
      m.botCard.streakEl.hidden = bStreak < 1;
      m.botCard.streakEl.classList.toggle("is-hot", bStreak >= 2);
      m.botCard.streakEl.textContent = bStreak >= 2 ? `🔥 ${bStreak} 连击` : "✦ 1 连击";

      const skillDots = (skObj) => MEM_SKILL_CARDS
        .filter((s) => skObj?.[s.id])
        .map((s) => s.icon)
        .join(" ") || "无余卡";

      m.humanCard.meta.replaceChildren(
        el("span", "v20a2-pill is-cyan", `${human.pairs || 0} 对`),
        el("span", "v20a2-pill", `最高连击 ${human.max_streak || 0}`),
        el("span", "v20a2-pill is-gold", skillDots(human.skills)),
      );
      m.botCard.meta.replaceChildren(
        el("span", "v20a2-pill is-danger", `${bot.pairs || 0} 对`),
        el("span", "v20a2-pill", `最高连击 ${bot.max_streak || 0}`),
        el("span", "v20a2-pill", skillDots(bot.skills)),
      );

      m.pairCount.textContent = `${g.matched_pairs || 0} / ${g.total_pairs || 18}`;
      m.turnText.textContent = g.finished ? "已完赛" : (g.turn === "human" ? "你的回合" : "对手思考中");
      m.doubleBanner.hidden = !g.double_star_active;

      // Update 36 persistent Tarot Cards
      const cards = Array.isArray(g.cards) ? g.cards : [];
      const mmMap = memState.mismatchReveal?.map || null;

      for (let i = 0; i < 36; i += 1) {
        const c = cards[i] || { index: i, matched: false, face_up: false, peeked: false, symbol: null };
        const ref = memState.cardRefs[i];
        if (!ref) continue;

        const mmSym = mmMap && !c.matched && !c.face_up ? mmMap[i] : null;
        const isMismatchShown = Boolean(mmSym);
        const isFlipped = Boolean(g.finished || c.matched || c.face_up || isMismatchShown);
        const displaySym = isMismatchShown ? mmSym : (c.symbol || null);
        const isPeekedBack = Boolean(!isFlipped && c.peeked && c.symbol);

        ref.btn.classList.toggle("is-flipped", isFlipped);
        ref.btn.classList.toggle("is-matched", Boolean(c.matched));
        ref.btn.classList.toggle("is-owner-human", c.matched_by === "human");
        ref.btn.classList.toggle("is-owner-bot", c.matched_by === "bot");
        ref.btn.classList.toggle("is-mismatch", isMismatchShown);
        ref.btn.classList.toggle("is-just-matched", memState.justMatchedSet.has(i));
        ref.btn.classList.toggle("is-shuffled", memState.shuffleSet.has(i));
        ref.btn.disabled = !canAct || Boolean(c.matched) || Boolean(c.face_up);

        // Render front SVG only when visible & changed (strict zero-leak!)
        if (isFlipped && displaySym) {
          if (memState.cardSymCache[i] !== displaySym || themeChanged) {
            memState.cardSymCache[i] = displaySym;
            const svg = createConstellationSvg(displaySym, light);
            ref.front.replaceChild(svg, ref.frontArt);
            ref.frontArt = svg;
            ref.frontLabel.textContent = g.symbols_meta?.[displaySym]?.name || MEM_SYMBOLS[displaySym]?.name || displaySym;
          }
          if (c.matched_by === "human" || c.matched_by === "bot") {
            ref.ownerTag.hidden = false;
            ref.ownerTag.className = `v20a2-tarot-owner is-${c.matched_by}`;
            ref.ownerTag.textContent = c.matched_by === "human" ? "你" : "敌";
          } else {
            ref.ownerTag.hidden = true;
          }
        } else if (memState.cardSymCache[i]) {
          // Clear hidden card art after flipping down so DOM never holds leaked face-down symbols
          memState.cardSymCache[i] = "";
          const blank = el("div", "");
          ref.front.replaceChild(blank, ref.frontArt);
          ref.frontArt = blank;
          ref.frontLabel.textContent = "";
          ref.ownerTag.hidden = true;
        }

        // Render Star Sight peek X-Ray overlay ONLY for peeked cards (server guarantees caster-only!)
        if (isPeekedBack) {
          ref.peekBox.hidden = false;
          if (memState.cardPeekCache[i] !== c.symbol || themeChanged) {
            memState.cardPeekCache[i] = c.symbol;
            ref.peekBox.replaceChildren(
              createConstellationSvg(c.symbol, light),
              el("span", "v20a2-tarot-peek-tag", `👁 ${MEM_SYMBOLS[c.symbol]?.name?.slice(0, 2) || "透视"}`),
            );
          }
        } else {
          ref.peekBox.hidden = true;
          if (memState.cardPeekCache[i]) {
            memState.cardPeekCache[i] = "";
            ref.peekBox.replaceChildren();
          }
        }
      }

      // 3 Tactile Skill Cards
      const hSkills = human.skills || {};
      const faceUpCount = Array.isArray(g.face_up_indices) ? g.face_up_indices.length : 0;
      const unmatchedCount = cards.filter((c) => !c.matched && !c.face_up).length;

      MEM_SKILL_CARDS.forEach((sk) => {
        const ref = m.skillRefs[sk.id];
        const available = Boolean(hSkills[sk.id]);
        let blockedReason = "";
        if (!available) blockedReason = "已消耗";
        else if (sk.id === "shuffle_nebula" && faceUpCount > 0) blockedReason = "需先翻完本对";
        else if (sk.id === "shuffle_nebula" && unmatchedCount < 2) blockedReason = "余牌不足";
        else if (sk.id === "star_sight" && unmatchedCount < 1) blockedReason = "无未翻牌";
        else if (sk.id === "double_star" && g.double_star_active) blockedReason = "已激活 ×2";

        const usable = canAct && available && !blockedReason;
        ref.card.disabled = !usable;
        ref.card.classList.toggle("is-used", !available);
        ref.card.classList.toggle("is-active-buff", sk.id === "double_star" && Boolean(g.double_star_active));
        ref.stateEl.textContent = blockedReason || "1 次可用";
      });

      const peekedList = Array.isArray(g.peeked_cards) ? g.peeked_cards : [];
      if (peekedList.length > 0 && !g.finished) {
        m.peekNotice.hidden = false;
        m.peekNotice.textContent = `👁 星眼透视生效中：已标记 ${peekedList.length} 张星牌（仅你可见）`;
      } else {
        m.peekNotice.hidden = true;
      }

      m.resignBtn.disabled = !room.is_player || g.finished || busy;
      m.resignBtn.textContent = resignConfirm.memory_duel ? "确认认输？" : "认输";

      setPills(refs.pillsEl, [
        { text: `配对 ${g.matched_pairs || 0}/${g.total_pairs || 18}`, cls: "is-violet" },
        { text: `比分 ${human.score || 0} : ${bot.score || 0}`, cls: "is-gold" },
      ]);
      refs.statusText.textContent = g.status_text || "";
      refs.statusBadge.textContent = g.finished ? "对局已结束" : (g.turn === "human" ? "轮到你翻牌" : `${getBotName()} 翻牌中`);

      renderFinishBanner(refs, room, g, [
        { text: `你 ${human.score || 0} 分 (${human.pairs || 0} 对)`, cls: "is-cyan" },
        { text: `对手 ${bot.score || 0} 分 (${bot.pairs || 0} 对)`, cls: "is-danger" },
        { text: `最高连击 ${human.max_streak || 0}`, cls: "is-gold" },
      ]);
      renderEventsLog(refs.historyList, g.events);
    }

    /* ========================================================================
       Global Keyboard Dispatcher (Snake WASD/Arrows + Zuma Swap + Match3 Esc)
       ======================================================================== */

    function onGlobalKeyDown(ev) {
      if (isTypingTarget(ev.target)) return;
      const room = host?.getRoom?.();
      const g = room?.game;
      const t = room?.game_type;
      if (!t || t !== activeMountedGame || !g || room.status === "setup" || room.status === "waiting") return;

      if (t === "neon_snake" && !g.finished) {
        const keyMap = {
          ArrowUp: "U", w: "U", W: "U",
          ArrowDown: "D", s: "D", S: "D",
          ArrowLeft: "L", a: "L", A: "L",
          ArrowRight: "R", d: "R", D: "R",
        };
        if (keyMap[ev.key]) {
          ev.preventDefault();
          snQueueDirection(keyMap[ev.key], true);
          return;
        }
        if (ev.key === " " || ev.key === "p" || ev.key === "P" || ev.key === "Enter") {
          ev.preventDefault();
          if (g.phase === "round_over") {
            snNextRound();
          } else if (snState.running) {
            snPause();
            renderKeys.neon_snake = "";
            render();
          } else {
            snStartLoop();
          }
        }
        return;
      }

      if (t === "starlight_zuma" && !g.finished) {
        if (ev.key === " " || ev.key === "r" || ev.key === "R") {
          ev.preventDefault();
          zmDoSwapOrb();
        }
        return;
      }

      if (t === "match3_duel" && !g.finished) {
        if (ev.key === "Escape" && (m3State.aimingBeam || m3State.selected)) {
          ev.preventDefault();
          m3State.aimingBeam = false;
          m3State.selected = null;
          renderKeys.match3_duel = "";
          render();
        }
      }
    }

    /* ========================================================================
       Public Module Contract
       ======================================================================== */

    function resetPerGameTransient() {
      m3ResetLocal();
      snResetLocal();
      zmResetLocal();
      memResetLocal();
      Object.keys(resignConfirm).forEach((k) => { resignConfirm[k] = false; });
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });
    }

    function stopAllEffects() {
      fxBannerTimer = clearTrackedTimer(fxBannerTimer);
      resignTimer = clearTrackedTimer(resignTimer);
      snPause();
      memState.mismatchTimer = clearTrackedTimer(memState.mismatchTimer);
      memState.shuffleTimer = clearTrackedTimer(memState.shuffleTimer);
      memState.matchTimer = clearTrackedTimer(memState.matchTimer);
      clearAllTrackedTimers();

      if (m3State.rafId) {
        window.cancelAnimationFrame(m3State.rafId);
        m3State.rafId = 0;
      }
      if (snState.rafId) {
        window.cancelAnimationFrame(snState.rafId);
        snState.rafId = 0;
      }
      if (zmState.rafId) {
        window.cancelAnimationFrame(zmState.rafId);
        zmState.rafId = 0;
      }

      m3State.pointerDown = null;
      snState.swipeStart = null;
      detachKeyListener();
    }

    function redrawActiveCanvas() {
      const room = host?.getRoom?.();
      const g = room?.game;
      const t = room?.game_type;
      if (!t || !g || !mountedRefs) return;
      if (t === "match3_duel") {
        drawMatch3Canvas(g, performance.now());
      } else if (t === "neon_snake") {
        drawNeonSnakeCanvas(g, performance.now());
      } else if (t === "starlight_zuma") {
        drawZumaCanvas(g, performance.now());
      } else if (t === "memory_duel") {
        renderKeys.memory_duel = "";
        renderMemoryDuel(mountedRefs, room);
      }
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      activeMountedGame = "";
      mountedRefs = null;
      resetPerGameTransient();
    }

    function render() {
      const room = host?.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!t || !V20_ARCADE2_GAMES.includes(t)) {
        if (activeMountedGame) {
          stopAllEffects();
          activeMountedGame = "";
          mountedRefs = null;
        }
        if (stage && stage.dataset.v20Owner === "v20_arcade2") {
          stage.replaceChildren();
          delete stage.dataset.v20Owner;
          delete stage.dataset.v20Game;
        }
        return;
      }

      if (!stage) return;
      if (t === "match3_duel") {
        const refs = ensureShell("match3_duel", buildMatch3Body);
        if (refs) renderMatch3(refs, room);
      } else if (t === "neon_snake") {
        const refs = ensureShell("neon_snake", buildNeonSnakeBody);
        if (refs) renderNeonSnake(refs, room);
      } else if (t === "starlight_zuma") {
        const refs = ensureShell("starlight_zuma", buildZumaBody);
        if (refs) renderZuma(refs, room);
      } else if (t === "memory_duel") {
        const refs = ensureShell("memory_duel", buildMemoryBody);
        if (refs) renderMemoryDuel(refs, room);
      }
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

  window.GameCompanionV20_ARCADE2 = {
    createModule,
    create: createModule,
  };
})();
