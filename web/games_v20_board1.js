(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.20.0 — Board 1 Bundle (AAA Starlight Observatory Boards)
     1. jungle_chess  (斗兽棋)     — 9x7 Jade & Gold River/Trap/Den Board
     2. dark_xiangqi  (象棋翻翻棋) — 4x8 Mahogany Half-Board & Cannon Jump Arcs
     3. luzhanqi      (军棋)       — 12x5 Tactical Railway, Camps, Mountains & Fog
     Strict CSP: Pure DOM createElement/textContent + Canvas 2D, zero external assets
     ======================================================================== */

  const V20_BOARD1_GAMES = ["jungle_chess", "dark_xiangqi", "luzhanqi"];

  const GAME_META = {
    jungle_chess: {
      title: "斗兽棋",
      kicker: "CONSTELLATION LXIII · BESTIAE ASTRORUM",
      subtitle: "9×7 河道兽穴 · 食物链克制与狮虎跳河",
      desc: "象狮虎豹狼狗猫鼠八兽列阵红蓝对弈！鼠可入河泳渡并反克大象，狮虎可纵身跃过无鼠阻挡的星蓝河道，踏入敌方陷阱将战力归零，率先攻入敌方兽穴或吃光对手即胜！",
      rules: [
        ["食物链克制", "象(8) > 狮(7) > 虎(6) > 豹(5) > 狼(4) > 狗(3) > 猫(2) > 鼠(1)，同级互吃；唯独陆地上的鼠可以反吃大象，大象不可吃鼠。"],
        ["河道与跳河", "中央两片星蓝河道仅鼠可游入；河中与陆地棋子不可互相吃子。狮、虎站在河岸时，若河道直线无鼠阻挡可直接跃至对岸！"],
        ["陷阱与兽穴", "任何棋子踏入敌方陷阱后战斗力降为 0，可被任意敌子吃掉。禁止进入己方兽穴；率先踏入敌方兽穴或吃光对手全部棋子获胜。"],
      ],
    },
    dark_xiangqi: {
      title: "象棋翻翻棋",
      kicker: "CONSTELLATION LXIV · XIANGQI UMBRAE",
      subtitle: "4×8 暗棋半盘 · 翻子定色与隔山打炮",
      desc: "三十二枚古木象棋暗覆星盘，开局首翻决定红黑归属！每回合可翻开一枚暗子，或驱使己方明子移步、吃子与隔架炮击，运筹概率与战术一决胜负！",
      rules: [
        ["首翻定红黑", "开局全部 32 子盖牌暗置；玩家翻开第一枚棋子的颜色即为你方阵营（红或黑），对手自动执另一色。"],
        ["大小与兵克将", "等级序为 帅/将(7) > 仕/士(6) > 相/象(5) > 车(4) > 马(3) > 炮(2) > 兵/卒(1)，同级可吃；唯独兵/卒可吃敌方帅/将，帅/将不可吃兵/卒。"],
        ["隔山打炮", "炮不可直接吃相邻棋子，必须与目标同行或同列且中间恰好隔着 1 枚任意棋子（炮架，明暗不限）方可远距离吃掉任意等级敌方明子！"],
      ],
    },
    luzhanqi: {
      title: "军棋",
      kicker: "CONSTELLATION LXV · STRATEGIA CASTRORUM",
      subtitle: "12×5 铁路行营 · 暗棋侦察与工兵排雷",
      desc: "二十五子精锐严阵以待！开局首步前可切换三大预设阵型或点选换位微调布阵；依托铁道长驱直入、借行营固守反击，以工兵排雷、司令压阵，直夺敌方军旗！",
      rules: [
        ["等级与特技", "司令(9) > 军长(8) > 师长(7) > 旅长(6) > 团长(5) > 营长(4) > 连长(3) > 排长(2) > 工兵(1)。炸弹与任意敌子同归于尽；地雷不可移动，仅工兵可安全排雷（其余撞雷阵亡）。"],
        ["铁路·行营·山界", "铁路线可直线无限畅行（工兵可在无阻铁路任意拐弯！）；10 座圆形行营内棋子免疫攻击且可斜线进出；中线第 2、4 列为山界不可跨越，大本营内棋子不可移动。"],
        ["司令阵亡露旗", "军旗须置己方大本营、地雷仅放后两排、炸弹不可放前线首排。暗棋模式下交战会亮明双方；一旦某方司令阵亡，该方军旗位置将立即标红暴露！"],
      ],
    },
  };

  const DIFF_LABELS = {
    easy: "轻松",
    normal: "标准",
    hard: "大师",
  };

  const LZ_FORMATIONS = [
    { id: "balanced", name: "均衡阵", desc: "攻守兼备 · 双雷护旗" },
    { id: "rush", name: "突击阵", desc: "司令前压 · 铁道速攻" },
    { id: "fortress", name: "堡垒阵", desc: "三雷铁桶 · 稳守反击" },
  ];

  /* ---------- Board Geometry Constants ---------- */

  // 1. Jungle Chess (9x7): 32 + 7*72 + 32 = 568, 32 + 9*72 + 32 = 712
  const JC_W = 568;
  const JC_H = 712;
  const JC_PAD_X = 32;
  const JC_PAD_Y = 32;
  const JC_CELL = 72;
  const JC_ROWS = 9;
  const JC_COLS = 7;
  const JC_ROW_LABELS = ["一", "二", "三", "四", "五", "六", "七", "八", "九"];

  // 2. Dark Xiangqi (4x8): 32 + 8*80 + 32 = 704, 32 + 4*80 + 32 = 384
  const DXQ_W = 704;
  const DXQ_H = 384;
  const DXQ_PAD_X = 32;
  const DXQ_PAD_Y = 32;
  const DXQ_CELL = 80;
  const DXQ_ROWS = 4;
  const DXQ_COLS = 8;
  const DXQ_ROW_LABELS = ["甲", "乙", "丙", "丁"];

  // 3. Luzhanqi (12x5): 540 x 884 with Mountain Frontline Valley between row 5 and row 6
  const LZ_W = 540;
  const LZ_H = 884;
  const LZ_ROWS = 12;
  const LZ_COLS = 5;
  const LZ_PAD_X = 56;
  const LZ_COL_STEP = 107;
  const LZ_PAD_Y = 56;
  const LZ_ROW_STEP = 64;
  const LZ_FRONT_GAP = 68;
  const LZ_PIECE_W = 82;
  const LZ_PIECE_H = 40;

  const LZ_BOT_HQS = new Set(["0,1", "0,3"]);
  const LZ_HUMAN_HQS = new Set(["11,1", "11,3"]);
  const LZ_ALL_HQS = new Set(["0,1", "0,3", "11,1", "11,3"]);
  const LZ_BOT_CAMPS = new Set(["2,1", "2,3", "3,2", "4,1", "4,3"]);
  const LZ_HUMAN_CAMPS = new Set(["7,1", "7,3", "8,2", "9,1", "9,3"]);
  const LZ_ALL_CAMPS = new Set([
    "2,1", "2,3", "3,2", "4,1", "4,3",
    "7,1", "7,3", "8,2", "9,1", "9,3",
  ]);
  const LZ_MOUNTAIN_BLOCKED = new Set([
    "5,1-6,1", "6,1-5,1",
    "5,3-6,3", "6,3-5,3",
  ]);

  function posKey(r, c) {
    return `${r},${c}`;
  }

  function buildLzRailAdj() {
    const map = {};
    const link = (r1, c1, r2, c2) => {
      const a = posKey(r1, c1);
      const b = posKey(r2, c2);
      if (!map[a]) map[a] = [];
      if (!map[b]) map[b] = [];
      if (!map[a].includes(b)) map[a].push(b);
      if (!map[b].includes(a)) map[b].push(a);
    };
    [1, 5, 6, 10].forEach((r) => {
      for (let c = 0; c < LZ_COLS - 1; c += 1) link(r, c, r, c + 1);
    });
    [0, 4].forEach((c) => {
      for (let r = 1; r < 10; r += 1) link(r, c, r + 1, c);
    });
    link(5, 2, 6, 2);
    return map;
  }

  const LZ_RAIL_ADJ = buildLzRailAdj();

  function lzNodeCenter(r, c) {
    const x = LZ_PAD_X + c * LZ_COL_STEP;
    const y = LZ_PAD_Y + r * LZ_ROW_STEP + (r >= 6 ? LZ_FRONT_GAP : 0);
    return { x, y };
  }

  function lzValidateHumanPlacement(pieceType, r, c) {
    if (r < 6 || r >= LZ_ROWS || c < 0 || c >= LZ_COLS) return "棋子必须布置在己方半场";
    const key = posKey(r, c);
    if (LZ_HUMAN_CAMPS.has(key)) return "开局时行营内不能放置棋子";
    if (pieceType === "flag" && !LZ_HUMAN_HQS.has(key)) return "军旗必须放置在己方大本营内";
    if (pieceType === "mine" && r !== 10 && r !== 11) return "地雷只能放置在己方后两排";
    if (pieceType === "bomb" && r === 6) return "炸弹不能放置在己方第一排（前线）";
    return "";
  }

  function lzCanSwapPair(board, r1, c1, r2, c2) {
    if (!board || (r1 === r2 && c1 === c2)) return { ok: false, reason: "" };
    const p1 = board[r1]?.[c1];
    const p2 = board[r2]?.[c2];
    if (!p1 || !p2 || p1.owner !== "human" || p2.owner !== "human") {
      return { ok: false, reason: "只能交换两枚己方半场的棋子" };
    }
    const e1 = lzValidateHumanPlacement(p1.piece_type, r2, c2);
    if (e1) return { ok: false, reason: `${p1.name_zh}不能放置到 (${r2},${c2})：${e1}` };
    const e2 = lzValidateHumanPlacement(p2.piece_type, r1, c1);
    if (e2) return { ok: false, reason: `${p2.name_zh}不能放置到 (${r1},${c1})：${e2}` };
    return { ok: true, reason: "" };
  }

  function lzFindRailPath(board, sr, sc, tr, tc, pieceType) {
    const startKey = posKey(sr, sc);
    const goalKey = posKey(tr, tc);
    if (!LZ_RAIL_ADJ[startKey] || !LZ_RAIL_ADJ[goalKey]) return null;

    if (pieceType !== "sapper") {
      if (sr !== tr && sc !== tc) return null;
      const dr = tr === sr ? 0 : (tr > sr ? 1 : -1);
      const dc = tc === sc ? 0 : (tc > sc ? 1 : -1);
      const path = [[sr, sc]];
      let r = sr;
      let c = sc;
      let guard = 0;
      while ((r !== tr || c !== tc) && guard < 20) {
        guard += 1;
        const nr = r + dr;
        const nc = c + dc;
        const curK = posKey(r, c);
        const nxtK = posKey(nr, nc);
        if (!LZ_RAIL_ADJ[curK]?.includes(nxtK)) return null;
        if ((nr !== tr || nc !== tc) && board?.[nr]?.[nc]) return null;
        path.push([nr, nc]);
        r = nr;
        c = nc;
      }
      return (r === tr && c === tc) ? path : null;
    }

    // Sapper BFS across unobstructed railway junctions
    const prev = {};
    const queue = [[sr, sc]];
    const visited = new Set([startKey]);
    while (queue.length > 0) {
      const [r, c] = queue.shift();
      const k = posKey(r, c);
      const nbrs = LZ_RAIL_ADJ[k] || [];
      for (let i = 0; i < nbrs.length; i += 1) {
        const nk = nbrs[i];
        if (visited.has(nk)) continue;
        const parts = nk.split(",");
        const nr = Number(parts[0]);
        const nc = Number(parts[1]);
        if (nk === goalKey) {
          prev[nk] = k;
          const out = [];
          let cur = nk;
          while (cur) {
            const p = cur.split(",");
            out.push([Number(p[0]), Number(p[1])]);
            cur = prev[cur] || "";
          }
          out.reverse();
          return out;
        }
        if (!board?.[nr]?.[nc]) {
          visited.add(nk);
          prev[nk] = k;
          queue.push([nr, nc]);
        }
      }
    }
    return null;
  }

  /* ---------- Pure CSP-Safe DOM & Canvas Helpers ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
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

  function canvasPoint(canvas, event, logicalW, logicalH) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    return {
      x: (event.clientX - rect.left) * (logicalW / rect.width),
      y: (event.clientY - rect.top) * (logicalH / rect.height),
    };
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  function drawStarShape(ctx, cx, cy, outerR, innerR, points) {
    ctx.beginPath();
    for (let i = 0; i < points * 2; i += 1) {
      const r = i % 2 === 0 ? outerR : innerR;
      const a = (i * Math.PI) / points - Math.PI / 2;
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
  }

  function drawCornerBrackets(ctx, x, y, w, h, len, color, lineW = 1.6) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = lineW;
    ctx.lineCap = "square";
    ctx.beginPath();
    // Top-left
    ctx.moveTo(x, y + len);
    ctx.lineTo(x, y);
    ctx.lineTo(x + len, y);
    // Top-right
    ctx.moveTo(x + w - len, y);
    ctx.lineTo(x + w, y);
    ctx.lineTo(x + w, y + len);
    // Bottom-right
    ctx.moveTo(x + w, y + h - len);
    ctx.lineTo(x + w, y + h);
    ctx.lineTo(x + w - len, y + h);
    // Bottom-left
    ctx.moveTo(x + len, y + h);
    ctx.lineTo(x, y + h);
    ctx.lineTo(x, y + h - len);
    ctx.stroke();
    ctx.restore();
  }

  function drawArrowHead(ctx, tipX, tipY, angle, size, color) {
    ctx.save();
    ctx.translate(tipX, tipY);
    ctx.rotate(angle);
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(-size, -size * 0.52);
    ctx.lineTo(-size * 0.72, 0);
    ctx.lineTo(-size, size * 0.52);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  /* ---------- Animal Iconography (Subtle Vector Crests for Jungle Chess) ---------- */

  function drawJungleAnimalIcon(ctx, pieceId, cx, cy, r, strokeColor) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.strokeStyle = strokeColor;
    ctx.fillStyle = strokeColor;
    ctx.lineWidth = 1.35;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    if (pieceId === "elephant") {
      // Twin curved tusks + broad ears
      ctx.beginPath();
      ctx.arc(-r * 0.55, -r * 0.08, r * 0.34, Math.PI * 0.65, Math.PI * 1.45);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(r * 0.55, -r * 0.08, r * 0.34, -Math.PI * 0.45, Math.PI * 0.35);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(-r * 0.34, r * 0.25);
      ctx.quadraticCurveTo(-r * 0.14, r * 0.52, -r * 0.04, r * 0.30);
      ctx.moveTo(r * 0.34, r * 0.25);
      ctx.quadraticCurveTo(r * 0.14, r * 0.52, r * 0.04, r * 0.30);
      ctx.stroke();
    } else if (pieceId === "lion") {
      // Radiant mane crown
      drawStarShape(ctx, 0, -r * 0.05, r * 0.78, r * 0.56, 10);
      ctx.stroke();
    } else if (pieceId === "tiger") {
      // Classic "王" forehead stripes
      ctx.beginPath();
      ctx.moveTo(-r * 0.32, -r * 0.62);
      ctx.lineTo(r * 0.32, -r * 0.62);
      ctx.moveTo(-r * 0.24, -r * 0.44);
      ctx.lineTo(r * 0.24, -r * 0.44);
      ctx.moveTo(0, -r * 0.62);
      ctx.lineTo(0, -r * 0.28);
      ctx.stroke();
    } else if (pieceId === "leopard") {
      // Twin rosette spots on sides
      [[-0.64, -0.22], [0.64, -0.22], [-0.58, 0.22], [0.58, 0.22]].forEach(([ux, uy]) => {
        ctx.beginPath();
        ctx.arc(ux * r, uy * r, r * 0.11, 0, Math.PI * 2);
        ctx.stroke();
      });
    } else if (pieceId === "wolf") {
      // Pointed wolf ears + crescent moon arc
      ctx.beginPath();
      ctx.moveTo(-r * 0.50, -r * 0.36);
      ctx.lineTo(-r * 0.34, -r * 0.74);
      ctx.lineTo(-r * 0.14, -r * 0.46);
      ctx.moveTo(r * 0.50, -r * 0.36);
      ctx.lineTo(r * 0.34, -r * 0.74);
      ctx.lineTo(r * 0.14, -r * 0.46);
      ctx.stroke();
    } else if (pieceId === "dog") {
      // Guarding chevron + paw dots
      ctx.beginPath();
      ctx.moveTo(-r * 0.40, -r * 0.52);
      ctx.lineTo(0, -r * 0.72);
      ctx.lineTo(r * 0.40, -r * 0.52);
      ctx.stroke();
    } else if (pieceId === "cat") {
      // Whiskers
      ctx.beginPath();
      ctx.moveTo(-r * 0.74, -r * 0.10);
      ctx.lineTo(-r * 0.46, -r * 0.04);
      ctx.moveTo(-r * 0.72, r * 0.12);
      ctx.lineTo(-r * 0.46, r * 0.08);
      ctx.moveTo(r * 0.74, -r * 0.10);
      ctx.lineTo(r * 0.46, -r * 0.04);
      ctx.moveTo(r * 0.72, r * 0.12);
      ctx.lineTo(r * 0.46, r * 0.08);
      ctx.stroke();
    } else if (pieceId === "rat") {
      // Twin round ears
      ctx.beginPath();
      ctx.arc(-r * 0.44, -r * 0.52, r * 0.18, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(r * 0.44, -r * 0.52, r * 0.18, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  /* ---------- Military Vector Emblem (Luzhanqi Plaques) ---------- */

  function drawLzEmblem(ctx, pieceType, rank, x, y, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 1.25;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    if (pieceType === "commander") {
      drawStarShape(ctx, 0, 0, 6.2, 2.7, 5);
      ctx.fill();
    } else if (pieceType === "flag") {
      ctx.beginPath();
      ctx.moveTo(-4, 6);
      ctx.lineTo(-4, -6);
      ctx.lineTo(5.5, -2.5);
      ctx.lineTo(-4, 1);
      ctx.stroke();
      ctx.fill();
    } else if (pieceType === "mine") {
      ctx.beginPath();
      ctx.arc(0, 0, 3.6, 0, Math.PI * 2);
      ctx.fill();
      for (let i = 0; i < 8; i += 1) {
        const a = (i * Math.PI) / 4;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 3.6, Math.sin(a) * 3.6);
        ctx.lineTo(Math.cos(a) * 6.2, Math.sin(a) * 6.2);
        ctx.stroke();
      }
    } else if (pieceType === "bomb") {
      ctx.beginPath();
      ctx.arc(-1, 1.5, 4.4, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(2, -2);
      ctx.quadraticCurveTo(4.5, -6, 6.5, -4.5);
      ctx.stroke();
      drawStarShape(ctx, 6.5, -4.5, 2.4, 1.0, 4);
      ctx.fill();
    } else if (pieceType === "sapper") {
      // Crossed pickaxe / rail wrench
      ctx.beginPath();
      ctx.moveTo(-4.5, 4.5);
      ctx.lineTo(4.5, -4.5);
      ctx.moveTo(1, -5.5);
      ctx.quadraticCurveTo(5.5, -4.5, 5.5, -0.5);
      ctx.stroke();
    } else if (rank >= 7) {
      // Senior officer twin stars
      drawStarShape(ctx, 0, -2.5, 3.3, 1.5, 5);
      ctx.fill();
      drawStarShape(ctx, 0, 3.6, 3.3, 1.5, 5);
      ctx.fill();
    } else if (rank >= 4) {
      // Field officer double chevron
      ctx.beginPath();
      ctx.moveTo(-4.5, 0);
      ctx.lineTo(0, -4);
      ctx.lineTo(4.5, 0);
      ctx.moveTo(-4.5, 4.2);
      ctx.lineTo(0, 0.2);
      ctx.lineTo(4.5, 4.2);
      ctx.stroke();
    } else {
      // Junior officer single chevron
      ctx.beginPath();
      ctx.moveTo(-4.5, 2);
      ctx.lineTo(0, -2.5);
      ctx.lineTo(4.5, 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let resignTimer = 0;
    let resignArmedGame = "";
    let celebratedKey = "";
    let shell = null;
    let rulesOpen = false;
    let keydownAttached = false;

    const lobbyOpts = {
      jungle_chess: { mode: "duel" },
      dark_xiangqi: { mode: "duel" },
      luzhanqi: { mode: "dark", formation: "balanced" },
    };

    const renderKeys = {
      jungle_chess: "",
      dark_xiangqi: "",
      luzhanqi: "",
    };

    // --- 1. Jungle Chess local interaction state ---
    let jcSelected = null; // { r, c } | null
    let jcHover = null; // { r, c } | null
    let jcMoveSig = "";

    // --- 2. Dark Xiangqi local interaction state ---
    let dxqSelected = null; // { r, c } | null
    let dxqHover = null; // { r, c } | null
    let dxqMoveSig = "";

    // --- 3. Luzhanqi local interaction state ---
    let lzSelected = null; // { r, c } | null
    let lzHover = null; // { r, c } | null
    let lzSwapMode = false;
    let lzMoveSig = "";

    function playSound(name) {
      if (typeof host?.playSfx === "function") {
        host.playSfx(name);
        return;
      }
      const sfx = host?.soundFX || host?.SoundFX || {};
      if (typeof sfx[name] === "function") sfx[name]();
    }

    function getTheme() {
      if (typeof host?.getTheme === "function") return host.getTheme();
      if (typeof host?.isDarkTheme === "function") return host.isDarkTheme() ? "dark" : "light";
      return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function getBotName(room) {
      return (
        room?.bot_name ||
        (typeof host?.botDisplayName === "function" ? host.botDisplayName() : "") ||
        (typeof host?.botName === "function" ? host.botName() : "") ||
        "星光 Bot"
      );
    }

    function getHumanName(room) {
      return room?.player_name || (room?.is_player ? "你（玩家）" : "玩家");
    }

    function getStartPayload(gameType) {
      if (!V20_BOARD1_GAMES.includes(gameType)) return {};
      if (gameType === "luzhanqi") {
        const opts = {
          mode: lobbyOpts.luzhanqi.mode === "open" ? "open" : "dark",
          formation: lobbyOpts.luzhanqi.formation || "balanced",
        };
        return { ...opts, options: opts };
      }
      return { mode: "duel", options: { mode: "duel" } };
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function clearResignArm() {
      if (resignTimer) {
        window.clearTimeout(resignTimer);
        resignTimer = 0;
      }
      resignArmedGame = "";
    }

    function onGlobalKeyDown(ev) {
      if (ev.key !== "Escape") return;
      const room = host.getRoom?.();
      const t = room?.game_type;
      if (!V20_BOARD1_GAMES.includes(t)) return;
      let changed = false;
      if (t === "jungle_chess" && jcSelected) {
        jcSelected = null;
        changed = true;
      } else if (t === "dark_xiangqi" && dxqSelected) {
        dxqSelected = null;
        changed = true;
      } else if (t === "luzhanqi" && lzSelected) {
        lzSelected = null;
        changed = true;
      }
      if (changed) {
        invalidate(t);
        render();
      }
    }

    function attachGlobalListeners() {
      if (keydownAttached) return;
      window.addEventListener("keydown", onGlobalKeyDown);
      keydownAttached = true;
    }

    function detachGlobalListeners() {
      if (!keydownAttached) return;
      window.removeEventListener("keydown", onGlobalKeyDown);
      keydownAttached = false;
    }

    /* ---------- Network Helpers ---------- */

    async function sendV20Action(payload, errFallback = "操作失败") {
      if (busy) return null;
      busy = true;
      const curType = host.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
      render();
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action(payload);
          if (data?.room && host.getRoom?.() !== data.room) {
            host.setRoom?.(data.room);
            (host.requestRender || host.render)?.();
          }
        } else {
          const token = host.getVisitorToken?.();
          if (!token) {
            host.showToast?.("尚未获取访客身份，请稍候重试");
            return null;
          }
          data = await host.request?.("POST", "v20/action", {
            visitor_token: token,
            ...payload,
          });
          if (data?.room) {
            host.setRoom?.(data.room);
            (host.requestRender || host.render)?.();
          } else if (typeof host.loadState === "function") {
            await host.loadState();
          }
        }
        return data;
      } catch (err) {
        host.showToast?.(err?.message || errFallback);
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
        playSound("chime");
        if (data?.room) {
          host.setRoom?.(data.room);
          (host.requestRender || host.render)?.();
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
        playSound("chime");
        if (data?.room) {
          host.setRoom?.(data.room);
          (host.requestRender || host.render)?.();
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
        host.showToast?.("请先在群聊/私聊中发送右侧绑定令牌以确认身份");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken?.(),
        });
        playSound("chime");
        host.showToast?.("已成功入座玩家席！");
        if (data?.room) {
          host.setRoom?.(data.room);
          (host.requestRender || host.render)?.();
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

    function handleResignClick(gameType) {
      if (busy) return;
      if (resignArmedGame !== gameType) {
        clearResignArm();
        resignArmedGame = gameType;
        host.showToast?.("再次点击「确认认输」即刻认负");
        resignTimer = window.setTimeout(() => {
          resignArmedGame = "";
          resignTimer = 0;
          invalidate(gameType);
          render();
        }, 3600);
        invalidate(gameType);
        render();
        return;
      }
      clearResignArm();
      playSound("click");
      sendV20Action({ action: "resign" }, "认输操作失败");
    }

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.move_count || 0}:${g.winner || ""}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
      const humanWon = Boolean(
        room.is_player && (g.winner === "human" || wids.includes("human")),
      );
      if (humanWon) {
        host.celebrate?.("victory");
        playSound("win");
      } else {
        playSound("chime");
      }
    }

    /* ---------- Shared Sub-Renderers ---------- */

    function renderRulesDrawer(drawerEl, gameType) {
      const meta = GAME_META[gameType];
      drawerEl.hidden = !rulesOpen;
      drawerEl.replaceChildren();
      if (!rulesOpen || !meta) return;

      const head = el("div", "v20b1-rules-head");
      head.append(el("span", "", `✦ ${meta.title} · 规则速查`));
      const closeBtn = el("button", "v20b1-btn v20b1-btn-xs", "收起");
      closeBtn.type = "button";
      closeBtn.addEventListener("click", () => {
        rulesOpen = false;
        invalidate(gameType);
        render();
      });
      head.append(closeBtn);

      const list = el("ul", "v20b1-rules-list");
      meta.rules.forEach(([topic, body]) => {
        const li = el("li", "");
        li.append(el("strong", "", `${topic}：`), document.createTextNode(body));
        list.append(li);
      });
      drawerEl.append(head, list);
    }

    function renderEvents(listEl, events, emptyText) {
      listEl.replaceChildren();
      const arr = Array.isArray(events) ? events.slice(-14).reverse() : [];
      if (!arr.length) {
        listEl.append(el("div", "v20b1-event-item", emptyText || "对局即将开始。"));
        return;
      }
      arr.forEach((ev, idx) => {
        const txt = typeof ev === "string" ? ev : (ev?.text || "");
        if (!txt) return;
        const kindCls = ev?.kind ? ` is-${ev.kind}` : "";
        const latestCls = idx === 0 ? " is-latest" : "";
        listEl.append(el("div", `v20b1-event-item${kindCls}${latestCls}`, txt));
      });
    }

    function renderFinishBanner(bannerEl, room, g, gameType) {
      if (!g || !g.finished) {
        bannerEl.hidden = true;
        bannerEl.replaceChildren();
        return;
      }
      bannerEl.hidden = false;
      bannerEl.classList.toggle("is-loss", g.winner === "bot");
      bannerEl.replaceChildren();

      const sum = g.result_summary || {};
      const titleText =
        g.winner === "human"
          ? "✦ 胜利凯旋 · 玩家获胜"
          : g.winner === "bot"
            ? `◈ 对局落幕 · ${getBotName(room)}获胜`
            : "◇ 势均力敌 · 双方和棋";

      const top = el("div", "v20b1-finish-top");
      top.append(
        el("div", "v20b1-finish-title", titleText),
        el("span", "v20b1-pill is-gold", sum.score_text || `共 ${g.move_count || 0} 步`),
      );

      const hiBox = el("div", "v20b1-finish-highlights");
      const highlights = Array.isArray(sum.highlights) && sum.highlights.length
        ? sum.highlights
        : [g.status_text || "对局已结束。"];
      highlights.forEach((h) => {
        hiBox.append(el("div", "", h));
      });

      const actions = el("div", "v20b1-finish-actions");
      if (room.is_player) {
        const isRematchPending = room.status === "rematch_pending";
        const isClosed = room.status === "closed";

        if (gameType === "luzhanqi") {
          const curNextMode = lobbyOpts.luzhanqi.mode;
          const darkBtn = el(
            "button",
            `v20b1-btn v20b1-btn-sm v20b1-btn-brass${curNextMode === "dark" ? " is-active" : ""}`,
            "暗棋模式",
          );
          darkBtn.type = "button";
          darkBtn.disabled = busy || isClosed;
          darkBtn.addEventListener("click", () => {
            lobbyOpts.luzhanqi.mode = "dark";
            invalidate("luzhanqi");
            render();
          });

          const openBtn = el(
            "button",
            `v20b1-btn v20b1-btn-sm v20b1-btn-brass${curNextMode === "open" ? " is-active" : ""}`,
            "明棋模式",
          );
          openBtn.type = "button";
          openBtn.disabled = busy || isClosed;
          openBtn.addEventListener("click", () => {
            lobbyOpts.luzhanqi.mode = "open";
            invalidate("luzhanqi");
            render();
          });

          const startNewBtn = el(
            "button",
            "v20b1-btn v20b1-btn-sm v20b1-btn-primary",
            `以${curNextMode === "open" ? "明棋" : "暗棋"}再战一局`,
          );
          startNewBtn.type = "button";
          startNewBtn.disabled = busy || isClosed;
          startNewBtn.addEventListener("click", () => startMatch("luzhanqi"));

          actions.append(darkBtn, openBtn, startNewBtn);
        }

        const rematchBtn = el(
          "button",
          "v20b1-btn v20b1-btn-sm v20b1-btn-brass",
          isRematchPending ? "等待 Bot 回应…" : isClosed ? "房间已关闭" : "请求再来一局",
        );
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || isRematchPending || isClosed;
        rematchBtn.addEventListener("click", () => rematchMatch(gameType));
        actions.append(rematchBtn);
      }

      bannerEl.append(top, hiBox);
      if (actions.childNodes.length) bannerEl.append(actions);
    }

    function renderLobby(sh, room, gameType) {
      const meta = GAME_META[gameType];
      const diffText = DIFF_LABELS[room?.difficulty] || room?.difficulty || "标准";

      sh.headerPills.replaceChildren(
        el("span", "v20b1-pill is-gold", "1v1 经典对弈"),
        el("span", "v20b1-pill is-info", `难度 · ${diffText}`),
      );
      sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");
      renderRulesDrawer(sh.rulesDrawer, gameType);

      sh.lobby.replaceChildren();
      const card = el("div", "v20b1-lobby-card");
      card.append(el("p", "v20b1-lobby-desc", meta.desc));

      if (gameType === "luzhanqi") {
        const modeGroup = el("div", "v20b1-option-group");
        modeGroup.append(el("span", "v20b1-option-label", "视野模式 · VISIBILITY"));
        const modeRow = el("div", "v20b1-seg-row");
        [
          { id: "dark", label: "暗棋迷雾 (经典)", tip: "敌军暗置，交战亮明，司令阵亡露旗" },
          { id: "open", label: "明棋推演 (公开)", tip: "双方全明牌布局，纯战术硬碰硬" },
        ].forEach((m) => {
          const btn = el(
            "button",
            `v20b1-btn v20b1-btn-sm v20b1-btn-brass${lobbyOpts.luzhanqi.mode === m.id ? " is-active" : ""}`,
            m.label,
          );
          btn.type = "button";
          btn.title = m.tip;
          btn.disabled = busy;
          btn.addEventListener("click", () => {
            lobbyOpts.luzhanqi.mode = m.id;
            playSound("click");
            invalidate("luzhanqi");
            render();
          });
          modeRow.append(btn);
        });
        modeGroup.append(modeRow);

        const formGroup = el("div", "v20b1-option-group");
        formGroup.append(el("span", "v20b1-option-label", "初始预设阵型 · FORMATION（开局首步前仍可微调换位）"));
        const formRow = el("div", "v20b1-seg-row");
        LZ_FORMATIONS.forEach((f) => {
          const btn = el(
            "button",
            `v20b1-btn v20b1-btn-sm v20b1-btn-brass${lobbyOpts.luzhanqi.formation === f.id ? " is-active" : ""}`,
            `${f.name} · ${f.desc}`,
          );
          btn.type = "button";
          btn.disabled = busy;
          btn.addEventListener("click", () => {
            lobbyOpts.luzhanqi.formation = f.id;
            playSound("click");
            invalidate("luzhanqi");
            render();
          });
          formRow.append(btn);
        });
        formGroup.append(formRow);
        card.append(modeGroup, formGroup);
      }

      const actions = el("div", "v20b1-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const joinBtn = el("button", "v20b1-btn v20b1-btn-brass", "入座玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const startBtn = el("button", "v20b1-btn v20b1-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(
          el(
            "span",
            "v20b1-muted",
            room.player_confirmed ? "入座后即可开启对局" : "请先在聊天窗口确认玩家身份",
          ),
        );
      }
      card.append(actions);
      sh.lobby.append(card);
    }

    function lobbySig(room, gameType) {
      const extra = gameType === "luzhanqi"
        ? `:${lobbyOpts.luzhanqi.mode}:${lobbyOpts.luzhanqi.formation}`
        : "";
      return `lobby:${room.status}:${room.is_player ? 1 : 0}:${room.player_confirmed ? 1 : 0}:${room.admin_room ? 1 : 0}:${room.difficulty || ""}:${rulesOpen ? 1 : 0}:${busy ? 1 : 0}${extra}`;
    }

    /* ---------- Persistent Stage Shell ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v20Owner === "v20_board1" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_board1";
      stage.dataset.v20Game = gameType;
      invalidate(gameType);
      attachGlobalListeners();

      const meta = GAME_META[gameType];
      const root = el("div", `v20b1-root v20b1-game-${gameType}`);

      const header = el("header", "v20b1-header");
      const headerCopy = el("div", "v20b1-header-copy");
      headerCopy.append(
        el("span", "v20b1-kicker", meta.kicker),
        el("h2", "v20b1-title", meta.title),
        el("span", "v20b1-subtitle", meta.subtitle),
      );
      const headerRight = el("div", "v20b1-header-right");
      const headerPills = el("div", "v20b1-pills");
      const rulesBtn = el("button", "v20b1-btn v20b1-btn-xs v20b1-btn-brass", "规则速查");
      rulesBtn.type = "button";
      rulesBtn.setAttribute("aria-expanded", "false");
      rulesBtn.addEventListener("click", () => {
        rulesOpen = !rulesOpen;
        playSound("click");
        invalidate(gameType);
        render();
      });
      headerRight.append(headerPills, rulesBtn);
      header.append(headerCopy, headerRight);

      const rulesDrawer = el("section", "v20b1-rules-drawer");
      rulesDrawer.hidden = true;

      const lobby = el("section", "v20b1-lobby");
      const playWrap = el("div", "v20b1-play-wrap");

      const finishBanner = el("div", "v20b1-banner-finish");
      finishBanner.hidden = true;

      const duelStrip = el("div", "v20b1-duel-strip");

      const summaryBar = el("div", "v20b1-summary-bar");
      const summaryText = el("span", "v20b1-summary-text");
      const summaryTools = el("div", "v20b1-summary-tools");
      summaryBar.append(summaryText, summaryTools);

      const body = el("div", "v20b1-body");

      const eventsWrap = el("footer", "v20b1-events");
      eventsWrap.append(el("div", "v20b1-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20b1-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, duelStrip, summaryBar, body, eventsWrap);
      root.append(header, rulesDrawer, lobby, playWrap);
      stage.append(root);

      const refs = {};

      if (gameType === "jungle_chess") {
        const arena = el("div", "v20b1-arena is-split-board");
        const boardCol = el("div", "v20b1-board-col");
        const frame = el("div", "v20b1-canvas-frame");
        const canvas = el("canvas", "v20b1-canvas");
        canvas.setAttribute("aria-label", "斗兽棋 9×7 棋盘");
        frame.append(canvas);
        const legend = el(
          "div",
          "v20b1-board-legend",
          "食物链：象(8) > 狮(7) > 虎(6) > 豹(5) > 狼(4) > 狗(3) > 猫(2) > 鼠(1) > 象 · 鼠可下河 · 狮虎跳河",
        );
        boardCol.append(frame, legend);

        const sidePanel = el("aside", "v20b1-side-panel");
        const humanCapTray = el("div", "v20b1-tray");
        const botCapTray = el("div", "v20b1-tray");
        sidePanel.append(humanCapTray, botCapTray);

        arena.append(boardCol, sidePanel);
        body.append(arena);

        canvas.addEventListener("pointermove", onJcPointerMove);
        canvas.addEventListener("pointerleave", onJcPointerLeave);
        canvas.addEventListener("click", onJcCanvasClick);

        refs.canvas = canvas;
        refs.humanCapTray = humanCapTray;
        refs.botCapTray = botCapTray;
      } else if (gameType === "dark_xiangqi") {
        const arena = el("div", "v20b1-arena is-wide-dxq");
        const redGrave = el("aside", "v20b1-tray v20b1-dxq-grave-row");
        const boardCol = el("div", "v20b1-board-col");
        const frame = el("div", "v20b1-canvas-frame is-dxq");
        const canvas = el("canvas", "v20b1-canvas");
        canvas.setAttribute("aria-label", "象棋翻翻棋 4×8 棋盘");
        frame.append(canvas);
        const legend = el(
          "div",
          "v20b1-board-legend",
          "等级：帅/将(7) > 仕/士(6) > 相/象(5) > 车(4) > 马(3) > 炮(2 · 隔子远击) · 兵/卒(1)克帅/将 · 点击暗子即可翻开",
        );
        boardCol.append(frame, legend);
        const blackGrave = el("aside", "v20b1-tray v20b1-dxq-grave-row");

        arena.append(redGrave, boardCol, blackGrave);
        body.append(arena);

        canvas.addEventListener("pointermove", onDxqPointerMove);
        canvas.addEventListener("pointerleave", onDxqPointerLeave);
        canvas.addEventListener("click", onDxqCanvasClick);

        refs.canvas = canvas;
        refs.redGrave = redGrave;
        refs.blackGrave = blackGrave;
      } else if (gameType === "luzhanqi") {
        const combatBanner = el("div", "v20b1-combat-banner");
        combatBanner.hidden = true;
        const flagAlert = el("div", "v20b1-flag-alert");
        flagAlert.hidden = true;
        const setupBar = el("div", "v20b1-lz-setupbar");
        setupBar.hidden = true;

        const arena = el("div", "v20b1-arena is-split-board");
        const boardCol = el("div", "v20b1-board-col");
        const frame = el("div", "v20b1-canvas-frame is-lz");
        const canvas = el("canvas", "v20b1-canvas");
        canvas.setAttribute("aria-label", "军棋 12×5 战术棋盘");
        frame.append(canvas);
        const legend = el(
          "div",
          "v20b1-board-legend",
          "司令(9) > 军(8) > 师(7) > 旅(6) > 团(5) > 营(4) > 连(3) > 排(2) > 工兵(1 · 拐弯排雷) · 炸弹同尽 · 行营免疫",
        );
        boardCol.append(frame, legend);

        const sidePanel = el("aside", "v20b1-side-panel");
        const humanCapTray = el("div", "v20b1-tray");
        const botCapTray = el("div", "v20b1-tray");
        sidePanel.append(humanCapTray, botCapTray);

        arena.append(boardCol, sidePanel);
        body.append(combatBanner, flagAlert, setupBar, arena);

        canvas.addEventListener("pointermove", onLzPointerMove);
        canvas.addEventListener("pointerleave", onLzPointerLeave);
        canvas.addEventListener("click", onLzCanvasClick);

        refs.combatBanner = combatBanner;
        refs.flagAlert = flagAlert;
        refs.setupBar = setupBar;
        refs.canvas = canvas;
        refs.humanCapTray = humanCapTray;
        refs.botCapTray = botCapTray;
      }

      shell = {
        gameType,
        root,
        headerPills,
        rulesBtn,
        rulesDrawer,
        lobby,
        playWrap,
        finishBanner,
        duelStrip,
        summaryText,
        summaryTools,
        body,
        eventsList,
        refs,
      };
      return shell;
    }

    /* ======================================================================
       GAME 1: 斗兽棋 (jungle_chess)
       ====================================================================== */

    function jcGetSelectedLegalMoves(g) {
      if (!jcSelected || !g || g.finished || g.turn !== "human") return [];
      const list = Array.isArray(g.legal_moves) ? g.legal_moves : [];
      return list.filter(
        (m) => m.from[0] === jcSelected.r && m.from[1] === jcSelected.c,
      );
    }

    function jcCellFromPoint(pt) {
      if (!pt) return null;
      const c = Math.floor((pt.x - JC_PAD_X) / JC_CELL);
      const r = Math.floor((pt.y - JC_PAD_Y) / JC_CELL);
      if (r < 0 || r >= JC_ROWS || c < 0 || c >= JC_COLS) return null;
      return { r, c };
    }

    function onJcPointerMove(ev) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "jungle_chess" || !g) return;
      const pt = canvasPoint(shell.refs.canvas, ev, JC_W, JC_H);
      const cell = jcCellFromPoint(pt);
      const changed =
        (cell?.r ?? -1) !== (jcHover?.r ?? -1) ||
        (cell?.c ?? -1) !== (jcHover?.c ?? -1);
      jcHover = cell;

      const canAct = Boolean(room.is_player && !g.finished && g.turn === "human" && !busy);
      let clickable = false;
      if (canAct && cell) {
        const piece = g.board?.[cell.r]?.[cell.c];
        if (piece && piece.owner === "human") clickable = true;
        else if (jcGetSelectedLegalMoves(g).some((m) => m.to[0] === cell.r && m.to[1] === cell.c)) {
          clickable = true;
        }
      }
      shell.refs.canvas.classList.toggle("is-interactive", clickable);
      if (changed) drawJungleCanvas(performance.now());
    }

    function onJcPointerLeave() {
      if (!jcHover) return;
      jcHover = null;
      if (shell?.refs?.canvas) shell.refs.canvas.classList.remove("is-interactive");
      drawJungleCanvas(performance.now());
    }

    function onJcCanvasClick(ev) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "jungle_chess" || !g) return;
      if (!room.is_player || g.finished || g.turn !== "human" || busy) return;

      const pt = canvasPoint(shell.refs.canvas, ev, JC_W, JC_H);
      const cell = jcCellFromPoint(pt);
      if (!cell) return;

      const selMoves = jcGetSelectedLegalMoves(g);
      const matchMove = selMoves.find((m) => m.to[0] === cell.r && m.to[1] === cell.c);
      if (matchMove) {
        const src = jcSelected;
        jcSelected = null;
        playSound("click");
        sendV20Action(
          { action: "move", from: [src.r, src.c], to: [cell.r, cell.c] },
          "走子失败",
        );
        return;
      }

      const piece = g.board?.[cell.r]?.[cell.c];
      if (piece && piece.owner === "human") {
        if (jcSelected && jcSelected.r === cell.r && jcSelected.c === cell.c) {
          jcSelected = null;
        } else {
          jcSelected = { r: cell.r, c: cell.c };
          playSound("click");
        }
        drawJungleCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
        return;
      }

      if (jcSelected) {
        jcSelected = null;
        drawJungleCanvas(performance.now());
      }
    }

    function drawJungleCanvas(now) {
      if (!shell || shell.gameType !== "jungle_chess") return;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g || !shell.refs.canvas) return;

      const ctx = prepCanvas(shell.refs.canvas, JC_W, JC_H);
      if (!ctx) return;

      const light = getTheme() === "light";
      const lite = isLite();
      const pulse = lite ? 0.5 : (0.5 + 0.5 * Math.sin(now * 0.0042));
      const waveT = lite ? 0 : now * 0.0016;

      // Palette
      const P = light
        ? {
            bgOuter: "#ddd2ba",
            bgBoard: "#ebe3cf",
            frameStroke: "#9c7124",
            tileA: "#e3ecd9",
            tileB: "#d8e5cc",
            gridLine: "rgba(56, 94, 68, 0.24)",
            labelText: "#6f5629",
            riverDeep: "#1e6fa6",
            riverLight: "#4aa6db",
            riverRim: "#785c2d",
            riverWave: "rgba(232, 248, 255, 0.42)",
            trapBotBg: "rgba(42, 92, 168, 0.14)",
            trapBotStroke: "#2b5aa0",
            trapHumanBg: "rgba(184, 58, 40, 0.14)",
            trapHumanStroke: "#a83626",
            denBotBg: "rgba(38, 86, 160, 0.22)",
            denHumanBg: "rgba(184, 58, 40, 0.22)",
            gold: "#9e6b12",
            goldBright: "#c78516",
            trail: "rgba(168, 114, 18, 0.72)",
          }
        : {
            bgOuter: "#08121b",
            bgBoard: "#0d1b24",
            frameStroke: "#cfa962",
            tileA: "#112826",
            tileB: "#0e2221",
            gridLine: "rgba(196, 170, 108, 0.20)",
            labelText: "rgba(232, 206, 146, 0.72)",
            riverDeep: "#093159",
            riverLight: "#1b6ca8",
            riverRim: "#cfa962",
            riverWave: "rgba(154, 224, 255, 0.34)",
            trapBotBg: "rgba(58, 128, 224, 0.16)",
            trapBotStroke: "#74b0ff",
            trapHumanBg: "rgba(220, 86, 62, 0.16)",
            trapHumanStroke: "#f0856e",
            denBotBg: "rgba(56, 124, 224, 0.24)",
            denHumanBg: "rgba(218, 82, 58, 0.24)",
            gold: "#e5be6c",
            goldBright: "#ffe6a6",
            trail: "rgba(247, 218, 148, 0.76)",
          };

      // 1. Outer Starlight-Jade Lacquer Frame
      ctx.fillStyle = P.bgOuter;
      ctx.fillRect(0, 0, JC_W, JC_H);

      const frameGrad = ctx.createLinearGradient(0, 0, JC_W, JC_H);
      if (light) {
        frameGrad.addColorStop(0, "#f2ead9");
        frameGrad.addColorStop(1, "#dfd4bc");
      } else {
        frameGrad.addColorStop(0, "#102229");
        frameGrad.addColorStop(0.5, "#0a1720");
        frameGrad.addColorStop(1, "#0d1f26");
      }
      drawRoundedRect(ctx, 6, 6, JC_W - 12, JC_H - 12, 6);
      ctx.fillStyle = frameGrad;
      ctx.fill();
      ctx.strokeStyle = P.frameStroke;
      ctx.lineWidth = 1.6;
      ctx.stroke();

      drawCornerBrackets(ctx, 13, 13, JC_W - 26, JC_H - 26, 16, P.frameStroke, 1.4);

      // Coordinates
      ctx.fillStyle = P.labelText;
      ctx.font = "700 11px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let c = 0; c < JC_COLS; c += 1) {
        const cx = JC_PAD_X + c * JC_CELL + JC_CELL / 2;
        ctx.fillText(String(c + 1), cx, 18);
        ctx.fillText(String(c + 1), cx, JC_H - 17);
      }
      for (let r = 0; r < JC_ROWS; r += 1) {
        const cy = JC_PAD_Y + r * JC_CELL + JC_CELL / 2;
        ctx.fillText(JC_ROW_LABELS[r], 17, cy);
        ctx.fillText(JC_ROW_LABELS[r], JC_W - 17, cy);
      }

      // 2. Terrain Cells (Land, Traps, Dens)
      const terrain = g.terrain || [];
      for (let r = 0; r < JC_ROWS; r += 1) {
        for (let c = 0; c < JC_COLS; c += 1) {
          const x = JC_PAD_X + c * JC_CELL;
          const y = JC_PAD_Y + r * JC_CELL;
          const terr = terrain[r]?.[c] || "land";

          ctx.fillStyle = (r + c) % 2 === 0 ? P.tileA : P.tileB;
          ctx.fillRect(x, y, JC_CELL, JC_CELL);

          if (terr === "trap_bot" || terr === "trap_human") {
            const isBot = terr === "trap_bot";
            const strokeC = isBot ? P.trapBotStroke : P.trapHumanStroke;
            ctx.fillStyle = isBot ? P.trapBotBg : P.trapHumanBg;
            ctx.fillRect(x + 2, y + 2, JC_CELL - 4, JC_CELL - 4);

            // Ornate octagonal engraved net pattern
            const cx = x + JC_CELL / 2;
            const cy = y + JC_CELL / 2;
            ctx.save();
            ctx.strokeStyle = strokeC;
            ctx.globalAlpha = 0.62;
            ctx.lineWidth = 1.25;
            ctx.beginPath();
            for (let k = 0; k < 8; k += 1) {
              const ang = (k * Math.PI) / 4 + Math.PI / 8;
              const px = cx + Math.cos(ang) * 24;
              const py = cy + Math.sin(ang) * 24;
              if (k === 0) ctx.moveTo(px, py);
              else ctx.lineTo(px, py);
            }
            ctx.closePath();
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(cx - 16, cy - 16);
            ctx.lineTo(cx + 16, cy + 16);
            ctx.moveTo(cx + 16, cy - 16);
            ctx.lineTo(cx - 16, cy + 16);
            ctx.stroke();
            ctx.globalAlpha = 0.78;
            ctx.fillStyle = strokeC;
            ctx.font = "700 13px serif";
            ctx.fillText("陷", cx, cy + 1);
            ctx.restore();
          } else if (terr === "den_bot" || terr === "den_human") {
            const isBot = terr === "den_bot";
            const accent = isBot ? P.trapBotStroke : P.trapHumanStroke;
            const cx = x + JC_CELL / 2;
            const cy = y + JC_CELL / 2;
            ctx.fillStyle = isBot ? P.denBotBg : P.denHumanBg;
            ctx.fillRect(x + 1, y + 1, JC_CELL - 2, JC_CELL - 2);

            // Glowing Den Constellation Sanctum
            const aura = ctx.createRadialGradient(cx, cy, 4, cx, cy, 32);
            aura.addColorStop(0, isBot ? "rgba(116, 184, 255, 0.42)" : "rgba(246, 146, 108, 0.42)");
            aura.addColorStop(1, "rgba(0, 0, 0, 0)");
            ctx.fillStyle = aura;
            ctx.beginPath();
            ctx.arc(cx, cy, 32, 0, Math.PI * 2);
            ctx.fill();

            ctx.save();
            ctx.strokeStyle = P.gold;
            ctx.lineWidth = 1.6;
            ctx.beginPath();
            ctx.arc(cx, cy, 24 + pulse * 1.4, 0, Math.PI * 2);
            ctx.stroke();
            drawStarShape(ctx, cx, cy, 20, 12, 8);
            ctx.strokeStyle = accent;
            ctx.lineWidth = 1.1;
            ctx.stroke();
            ctx.fillStyle = P.goldBright;
            ctx.font = "800 13px serif";
            ctx.fillText("兽穴", cx, cy + 1);
            ctx.restore();
          }

          ctx.strokeStyle = P.gridLine;
          ctx.lineWidth = 1;
          ctx.strokeRect(x, y, JC_CELL, JC_CELL);
        }
      }

      // 3. Two Shimmering Sapphire Rivers (rows 3..5, cols 1..2 & 4..5)
      [1, 4].forEach((startCol) => {
        const rx = JC_PAD_X + startCol * JC_CELL + 2;
        const ry = JC_PAD_Y + 3 * JC_CELL + 2;
        const rw = JC_CELL * 2 - 4;
        const rh = JC_CELL * 3 - 4;

        const wGrad = ctx.createLinearGradient(rx, ry, rx + rw, ry + rh);
        wGrad.addColorStop(0, P.riverDeep);
        wGrad.addColorStop(0.5, P.riverLight);
        wGrad.addColorStop(1, P.riverDeep);

        ctx.save();
        drawRoundedRect(ctx, rx, ry, rw, rh, 8);
        ctx.fillStyle = wGrad;
        ctx.fill();
        ctx.clip();

        // Subtle gridlines inside river
        ctx.strokeStyle = "rgba(210, 242, 255, 0.16)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(rx + rw / 2, ry);
        ctx.lineTo(rx + rw / 2, ry + rh);
        ctx.moveTo(rx, ry + rh / 3);
        ctx.lineTo(rx + rw, ry + rh / 3);
        ctx.moveTo(rx, ry + (rh * 2) / 3);
        ctx.lineTo(rx + rw, ry + (rh * 2) / 3);
        ctx.stroke();

        // Animated caustic shimmer ribbons
        ctx.strokeStyle = P.riverWave;
        ctx.lineWidth = 1.5;
        for (let rowW = 0; rowW < 6; rowW += 1) {
          const baseY = ry + 18 + rowW * 34;
          ctx.beginPath();
          for (let sx = 0; sx <= rw; sx += 12) {
            const wy = baseY + Math.sin(waveT + sx * 0.055 + rowW * 1.1 + startCol) * 3.4;
            if (sx === 0) ctx.moveTo(rx + sx, wy);
            else ctx.lineTo(rx + sx, wy);
          }
          ctx.stroke();
        }

        // Star glints on water
        ctx.fillStyle = "rgba(240, 252, 255, 0.55)";
        for (let i = 0; i < 4; i += 1) {
          const gx = rx + 24 + ((i * 37 + startCol * 19) % (rw - 48));
          const gy = ry + 26 + ((i * 53 + startCol * 23) % (rh - 52));
          const glintR = 2.2 + Math.sin(waveT * 1.7 + i * 1.9) * 1.1;
          drawStarShape(ctx, gx, gy, Math.max(1.1, glintR), Math.max(0.5, glintR * 0.4), 4);
          ctx.fill();
        }
        ctx.restore();

        // Stone-brass river embankment border
        drawRoundedRect(ctx, rx, ry, rw, rh, 8);
        ctx.strokeStyle = P.riverRim;
        ctx.lineWidth = 2;
        ctx.stroke();
      });

      // Outer grid frame
      ctx.strokeStyle = P.frameStroke;
      ctx.lineWidth = 1.8;
      ctx.strokeRect(JC_PAD_X, JC_PAD_Y, JC_COLS * JC_CELL, JC_ROWS * JC_CELL);

      // 4. Last-Move Trail
      const lm = g.last_move;
      if (lm && Array.isArray(lm.from) && Array.isArray(lm.to)) {
        const fx = JC_PAD_X + lm.from[1] * JC_CELL + JC_CELL / 2;
        const fy = JC_PAD_Y + lm.from[0] * JC_CELL + JC_CELL / 2;
        const tx = JC_PAD_X + lm.to[1] * JC_CELL + JC_CELL / 2;
        const ty = JC_PAD_Y + lm.to[0] * JC_CELL + JC_CELL / 2;

        ctx.save();
        ctx.fillStyle = light ? "rgba(184, 128, 24, 0.16)" : "rgba(245, 212, 134, 0.16)";
        ctx.fillRect(
          JC_PAD_X + lm.from[1] * JC_CELL + 2,
          JC_PAD_Y + lm.from[0] * JC_CELL + 2,
          JC_CELL - 4,
          JC_CELL - 4,
        );
        ctx.fillRect(
          JC_PAD_X + lm.to[1] * JC_CELL + 2,
          JC_PAD_Y + lm.to[0] * JC_CELL + 2,
          JC_CELL - 4,
          JC_CELL - 4,
        );

        ctx.strokeStyle = P.trail;
        ctx.lineWidth = 2.6;
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        if (lm.jumped_river) {
          const mx = (fx + tx) / 2 + (fy === ty ? 0 : -26);
          const my = (fy + ty) / 2 + (fx === tx ? 0 : -26);
          ctx.moveTo(fx, fy);
          ctx.quadraticCurveTo(mx, my, tx, ty);
        } else {
          ctx.moveTo(fx, fy);
          ctx.lineTo(tx, ty);
        }
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();
      }

      // 5. Hover Cell Subtle Ring
      if (jcHover) {
        const hx = JC_PAD_X + jcHover.c * JC_CELL;
        const hy = JC_PAD_Y + jcHover.r * JC_CELL;
        ctx.save();
        ctx.strokeStyle = P.gold;
        ctx.globalAlpha = 0.45;
        ctx.lineWidth = 1.6;
        ctx.strokeRect(hx + 3, hy + 3, JC_CELL - 6, JC_CELL - 6);
        ctx.restore();
      }

      // 6. Embossed Circular Animal Tokens
      const board = g.board || [];
      for (let r = 0; r < JC_ROWS; r += 1) {
        for (let c = 0; c < JC_COLS; c += 1) {
          const p = board[r]?.[c];
          if (!p) continue;
          const cx = JC_PAD_X + c * JC_CELL + JC_CELL / 2;
          const cy = JC_PAD_Y + r * JC_CELL + JC_CELL / 2;
          const isHuman = p.owner === "human";
          const isSel = Boolean(jcSelected && jcSelected.r === r && jcSelected.c === c);
          const rad = isSel ? 29.5 : 27.5;

          ctx.save();

          // Water ripple ring if swimming
          if (p.in_river) {
            ctx.strokeStyle = "rgba(156, 228, 255, 0.72)";
            ctx.lineWidth = 1.8;
            ctx.beginPath();
            ctx.arc(cx, cy, rad + 3 + pulse * 1.6, 0, Math.PI * 2);
            ctx.stroke();
          }

          // Selection golden aura
          if (isSel) {
            ctx.strokeStyle = P.goldBright;
            ctx.lineWidth = 2.6;
            ctx.beginPath();
            ctx.arc(cx, cy, rad + 4 + pulse * 1.4, 0, Math.PI * 2);
            ctx.stroke();
          }

          // Drop shadow
          ctx.fillStyle = "rgba(3, 8, 16, 0.44)";
          ctx.beginPath();
          ctx.arc(cx + 1.5, cy + 3.2, rad, 0, Math.PI * 2);
          ctx.fill();

          // Embossed metallic medallion fill
          const discGrad = ctx.createRadialGradient(
            cx - rad * 0.32,
            cy - rad * 0.34,
            rad * 0.12,
            cx,
            cy,
            rad,
          );
          if (isHuman) {
            discGrad.addColorStop(0, "#e8684c");
            discGrad.addColorStop(0.58, "#a62b1c");
            discGrad.addColorStop(1, "#62130b");
          } else {
            discGrad.addColorStop(0, "#4c8de0");
            discGrad.addColorStop(0.58, "#1e4786");
            discGrad.addColorStop(1, "#0e2246");
          }

          ctx.fillStyle = discGrad;
          ctx.beginPath();
          ctx.arc(cx, cy, rad, 0, Math.PI * 2);
          ctx.fill();

          // Outer & inner engraved rim
          ctx.strokeStyle = isHuman ? "#f6d28b" : "#a8d2ff";
          ctx.lineWidth = 2.1;
          ctx.stroke();

          ctx.strokeStyle = isHuman ? "rgba(255, 232, 186, 0.46)" : "rgba(202, 230, 255, 0.46)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.arc(cx, cy, rad - 4, 0, Math.PI * 2);
          ctx.stroke();

          // Subtle animal silhouette icon behind character
          drawJungleAnimalIcon(
            ctx,
            p.piece_id,
            cx,
            cy - 1,
            rad - 5,
            isHuman ? "rgba(255, 224, 168, 0.32)" : "rgba(186, 224, 255, 0.34)",
          );

          // Main animal calligraphy
          ctx.fillStyle = isHuman ? "#fff5e0" : "#eef6ff";
          ctx.font = '800 22px "Songti SC", "Noto Serif SC", Georgia, serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(p.name_zh || "?", cx, cy - 2);

          // Rank pip pill at bottom
          const badgeY = cy + 16.5;
          const trapped = Boolean(p.in_trap);
          drawRoundedRect(ctx, cx - 13, badgeY - 6.5, 26, 13, 6);
          ctx.fillStyle = trapped ? "#c83226" : "rgba(7, 13, 24, 0.72)";
          ctx.fill();
          ctx.strokeStyle = trapped ? "#ffb4a8" : (isHuman ? "#f3ca7a" : "#9ac8ff");
          ctx.lineWidth = 1;
          ctx.stroke();

          ctx.fillStyle = trapped ? "#fff3ef" : "#f7e5bc";
          ctx.font = "800 9.5px monospace";
          ctx.fillText(trapped ? "0·困" : `${p.rank}`, cx, badgeY + 0.5);

          ctx.restore();
        }
      }

      // 7. Legal Move Indicators & River-Jump Arcs for Selected Piece
      const selMoves = jcGetSelectedLegalMoves(g);
      if (jcSelected && selMoves.length > 0) {
        const sx = JC_PAD_X + jcSelected.c * JC_CELL + JC_CELL / 2;
        const sy = JC_PAD_Y + jcSelected.r * JC_CELL + JC_CELL / 2;

        selMoves.forEach((mv) => {
          const [tr, tc] = mv.to;
          const tx = JC_PAD_X + tc * JC_CELL + JC_CELL / 2;
          const ty = JC_PAD_Y + tr * JC_CELL + JC_CELL / 2;

          ctx.save();
          if (mv.jump) {
            // Luminous parabolic river-jump arc for Lion / Tiger!
            const mx = (sx + tx) / 2 + (sy === ty ? 0 : (tx < JC_W / 2 ? -34 : 34));
            const my = (sy + ty) / 2 + (sx === tx ? 0 : -34);
            ctx.strokeStyle = P.goldBright;
            ctx.lineWidth = 3;
            ctx.setLineDash([7, 4]);
            ctx.beginPath();
            ctx.moveTo(sx, sy);
            ctx.quadraticCurveTo(mx, my, tx, ty);
            ctx.stroke();
            ctx.setLineDash([]);

            const ang = Math.atan2(ty - my, tx - mx);
            drawArrowHead(ctx, tx - Math.cos(ang) * 18, ty - Math.sin(ang) * 18, ang, 10, P.goldBright);

            // "跃" jump badge along arc apex
            const apexX = 0.25 * sx + 0.5 * mx + 0.25 * tx;
            const apexY = 0.25 * sy + 0.5 * my + 0.25 * ty;
            ctx.fillStyle = "#111a30";
            ctx.strokeStyle = P.goldBright;
            ctx.lineWidth = 1.4;
            ctx.beginPath();
            ctx.arc(apexX, apexY, 10.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
            ctx.fillStyle = "#ffe6a8";
            ctx.font = "800 10.5px sans-serif";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText("跃", apexX, apexY + 0.5);
          }

          if (mv.enters_den) {
            // Radiant den-entry target ring
            ctx.strokeStyle = "#ffe28a";
            ctx.lineWidth = 3;
            ctx.beginPath();
            ctx.arc(tx, ty, 28 + pulse * 2.5, 0, Math.PI * 2);
            ctx.stroke();
            drawRoundedRect(ctx, tx - 18, ty - 28, 36, 15, 4);
            ctx.fillStyle = "#a62b1c";
            ctx.fill();
            ctx.fillStyle = "#fff5dc";
            ctx.font = "800 10px sans-serif";
            ctx.fillText("攻穴", tx, ty - 20);
          } else if (mv.capture) {
            // Glowing capture target ring
            ctx.strokeStyle = "#ff765e";
            ctx.lineWidth = 2.8;
            ctx.beginPath();
            ctx.arc(tx, ty, 30 + pulse * 1.8, 0, Math.PI * 2);
            ctx.stroke();
            drawCornerBrackets(ctx, tx - 30, ty - 30, 60, 60, 10, "#ffe09a", 2);
          } else {
            // Normal step glowing gold target
            ctx.fillStyle = light ? "rgba(180, 126, 20, 0.24)" : "rgba(247, 218, 146, 0.20)";
            ctx.beginPath();
            ctx.arc(tx, ty, 17 + pulse * 2, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = P.goldBright;
            ctx.lineWidth = 2;
            ctx.stroke();
            ctx.fillStyle = P.goldBright;
            ctx.beginPath();
            ctx.arc(tx, ty, 5.5, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        });
      }
    }

    function renderJungleCapturedTray(trayEl, title, items, chipColorClass) {
      trayEl.replaceChildren();
      const list = Array.isArray(items) ? items : [];
      const head = el("div", "v20b1-tray-head");
      head.append(el("span", "", title), el("span", "v20b1-tray-count", `${list.length} 子`));
      const body = el("div", "v20b1-tray-items");
      if (!list.length) {
        body.append(el("span", "v20b1-tray-empty", "尚未俘获"));
      } else {
        list.forEach((p) => {
          const chip = el("span", `v20b1-chip ${chipColorClass}`);
          chip.append(
            document.createTextNode(p.name_zh || "?"),
            el("span", "v20b1-chip-rank", String(p.rank ?? "")),
          );
          body.append(chip);
        });
      }
      trayEl.append(head, body);
    }

    function renderJungleChess(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = lobbySig(room, "jungle_chess");
        if (renderKeys.jungle_chess === key) return;
        renderKeys.jungle_chess = key;
        renderLobby(sh, room, "jungle_chess");
        return;
      }

      const mSig = `${room.room_id || ""}:${g.move_count}:${g.turn}:${g.finished}`;
      if (jcMoveSig !== mSig) {
        jcMoveSig = mSig;
        jcSelected = null;
      }

      maybeCelebrate(room, g);

      const renderSig = JSON.stringify([
        room.status,
        g.move_count,
        g.turn,
        g.finished,
        g.winner,
        g.status_text,
        g.pieces_remaining,
        rulesOpen,
        busy,
        resignArmedGame === "jungle_chess",
        room.is_player,
      ]);

      if (renderKeys.jungle_chess !== renderSig) {
        renderKeys.jungle_chess = renderSig;

        const diffText = DIFF_LABELS[g.difficulty] || g.difficulty || "标准";
        sh.headerPills.replaceChildren(
          el("span", "v20b1-pill is-gold", `步数 ${g.move_count || 0}/${g.max_plies || 120}`),
          el("span", "v20b1-pill is-info", `难度 · ${diffText}`),
          el(
            "span",
            `v20b1-pill ${g.finished ? "is-gold" : (g.turn === "human" ? "is-cinnabar" : "is-info")}`,
            g.finished ? "已终局" : (g.turn === "human" ? "轮到玩家" : "Bot 思考中"),
          ),
        );
        sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");
        renderRulesDrawer(sh.rulesDrawer, "jungle_chess");

        renderFinishBanner(sh.finishBanner, room, g, "jungle_chess");

        // Duel Strip
        const hRem = g.pieces_remaining?.human ?? 0;
        const bRem = g.pieces_remaining?.bot ?? 0;
        sh.duelStrip.replaceChildren();

        const humanCard = el("div", `v20b1-side-card${!g.finished && g.turn === "human" ? " is-turn" : ""}`);
        const hMain = el("div", "v20b1-side-main");
        hMain.append(
          el("span", "v20b1-side-crest is-red", "红"),
          (() => {
            const info = el("div", "v20b1-side-info");
            info.append(
              el("span", "v20b1-side-name", getHumanName(room)),
              el("span", "v20b1-side-meta", "南方红阵 · 守卫南兽穴"),
            );
            return info;
          })(),
        );
        const hCnt = el("div", "v20b1-side-count");
        hCnt.append(el("span", "v20b1-count-num", String(hRem)), el("span", "v20b1-count-label", "余子"));
        humanCard.append(hMain, hCnt);

        const botCard = el("div", `v20b1-side-card${!g.finished && g.turn === "bot" ? " is-turn" : ""}`);
        const bMain = el("div", "v20b1-side-main");
        bMain.append(
          el("span", "v20b1-side-crest is-blue", "蓝"),
          (() => {
            const info = el("div", "v20b1-side-info");
            info.append(
              el("span", "v20b1-side-name", getBotName(room)),
              el("span", "v20b1-side-meta", "北方蓝阵 · 守卫北兽穴"),
            );
            return info;
          })(),
        );
        const bCnt = el("div", "v20b1-side-count");
        bCnt.append(el("span", "v20b1-count-num", String(bRem)), el("span", "v20b1-count-label", "余子"));
        botCard.append(bMain, bCnt);

        sh.duelStrip.append(humanCard, botCard);

        // Summary Bar
        sh.summaryText.textContent = g.status_text || "请选择我方棋子移动。";
        sh.summaryTools.replaceChildren();
        if (room.is_player && !g.finished) {
          const resignBtn = el(
            "button",
            `v20b1-btn v20b1-btn-xs v20b1-btn-danger${resignArmedGame === "jungle_chess" ? " is-confirm" : ""}`,
            resignArmedGame === "jungle_chess" ? "确认认输" : "认输",
          );
          resignBtn.type = "button";
          resignBtn.disabled = busy;
          resignBtn.addEventListener("click", () => handleResignClick("jungle_chess"));
          sh.summaryTools.append(resignBtn);
        }

        // Captured Trays
        renderJungleCapturedTray(
          sh.refs.humanCapTray,
          "我方俘获（敌蓝军）",
          g.captured?.human,
          "is-blue",
        );
        renderJungleCapturedTray(
          sh.refs.botCapTray,
          `${getBotName(room)}俘获（我红军）`,
          g.captured?.bot,
          "is-red",
        );

        renderEvents(sh.eventsList, g.events, "斗兽棋开局，请点击红方棋子出阵。");
      }

      drawJungleCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ======================================================================
       GAME 2: 象棋翻翻棋 (dark_xiangqi)
       ====================================================================== */

    function dxqGetSelectedLegalMoves(g) {
      if (!dxqSelected || !g || g.finished || g.turn !== "human") return [];
      const list = Array.isArray(g.legal_moves) ? g.legal_moves : [];
      return list.filter(
        (m) =>
          m.action === "move" &&
          m.from[0] === dxqSelected.r &&
          m.from[1] === dxqSelected.c,
      );
    }

    function dxqCellFromPoint(pt) {
      if (!pt) return null;
      const c = Math.floor((pt.x - DXQ_PAD_X) / DXQ_CELL);
      const r = Math.floor((pt.y - DXQ_PAD_Y) / DXQ_CELL);
      if (r < 0 || r >= DXQ_ROWS || c < 0 || c >= DXQ_COLS) return null;
      return { r, c };
    }

    function dxqFindScreenPos(board, sr, sc, tr, tc) {
      const dr = tr === sr ? 0 : (tr > sr ? 1 : -1);
      const dc = tc === sc ? 0 : (tc > sc ? 1 : -1);
      let r = sr + dr;
      let c = sc + dc;
      let guard = 0;
      while ((r !== tr || c !== tc) && guard < 12) {
        guard += 1;
        if (board?.[r]?.[c]) return { r, c };
        r += dr;
        c += dc;
      }
      return null;
    }

    function onDxqPointerMove(ev) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "dark_xiangqi" || !g) return;
      const pt = canvasPoint(shell.refs.canvas, ev, DXQ_W, DXQ_H);
      const cell = dxqCellFromPoint(pt);
      const changed =
        (cell?.r ?? -1) !== (dxqHover?.r ?? -1) ||
        (cell?.c ?? -1) !== (dxqHover?.c ?? -1);
      dxqHover = cell;

      const canAct = Boolean(room.is_player && !g.finished && g.turn === "human" && !busy);
      let clickable = false;
      if (canAct && cell) {
        const piece = g.board?.[cell.r]?.[cell.c];
        if (piece && piece.hidden) clickable = true;
        else if (piece && piece.revealed && g.human_color && piece.color === g.human_color) {
          clickable = true;
        } else if (
          dxqGetSelectedLegalMoves(g).some((m) => m.to[0] === cell.r && m.to[1] === cell.c)
        ) {
          clickable = true;
        }
      }
      shell.refs.canvas.classList.toggle("is-interactive", clickable);
      if (changed) drawDarkXiangqiCanvas(performance.now());
    }

    function onDxqPointerLeave() {
      if (!dxqHover) return;
      dxqHover = null;
      if (shell?.refs?.canvas) shell.refs.canvas.classList.remove("is-interactive");
      drawDarkXiangqiCanvas(performance.now());
    }

    function onDxqCanvasClick(ev) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "dark_xiangqi" || !g) return;
      if (!room.is_player || g.finished || g.turn !== "human" || busy) return;

      const pt = canvasPoint(shell.refs.canvas, ev, DXQ_W, DXQ_H);
      const cell = dxqCellFromPoint(pt);
      if (!cell) return;

      const clicked = g.board?.[cell.r]?.[cell.c];

      // 1. Clicking any face-down tile flips it directly
      if (clicked && clicked.hidden && !clicked.revealed_at_end) {
        dxqSelected = null;
        playSound("click");
        sendV20Action({ action: "flip", pos: [cell.r, cell.c] }, "翻棋失败");
        return;
      }

      // 2. Clicking a legal move / capture / cannon-jump target of the selected piece
      const selMoves = dxqGetSelectedLegalMoves(g);
      const matchMove = selMoves.find((m) => m.to[0] === cell.r && m.to[1] === cell.c);
      if (matchMove) {
        const src = dxqSelected;
        dxqSelected = null;
        playSound("click");
        sendV20Action(
          { action: "move", from: [src.r, src.c], to: [cell.r, cell.c] },
          "走子失败",
        );
        return;
      }

      // 3. Selecting / deselecting own revealed piece
      if (clicked && clicked.revealed && g.human_color && clicked.color === g.human_color) {
        if (dxqSelected && dxqSelected.r === cell.r && dxqSelected.c === cell.c) {
          dxqSelected = null;
        } else {
          dxqSelected = { r: cell.r, c: cell.c };
          playSound("click");
        }
        drawDarkXiangqiCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
        return;
      }

      if (dxqSelected) {
        dxqSelected = null;
        drawDarkXiangqiCanvas(performance.now());
      }
    }

    function drawDarkXiangqiCanvas(now) {
      if (!shell || shell.gameType !== "dark_xiangqi") return;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g || !shell.refs.canvas) return;

      const ctx = prepCanvas(shell.refs.canvas, DXQ_W, DXQ_H);
      if (!ctx) return;

      const light = getTheme() === "light";
      const lite = isLite();
      const pulse = lite ? 0.5 : (0.5 + 0.5 * Math.sin(now * 0.0046));
      const canAct = Boolean(room.is_player && !g.finished && g.turn === "human" && !busy);

      const P = light
        ? {
            frameBgA: "#dcb886",
            frameBgB: "#c89b62",
            boardBgA: "#ebd2a8",
            boardBgB: "#dfbe8a",
            brass: "#7e5518",
            brassBright: "#a86f18",
            grid: "rgba(92, 54, 22, 0.42)",
            grain: "rgba(116, 70, 28, 0.06)",
            label: "#6b451a",
            tileBackA: "#7b4528",
            tileBackB: "#4e2815",
            tileBackRim: "#e2b774",
            discLight: "#fff6e3",
            discEdge: "#d8bd90",
            redInk: "#b8251a",
            redRing: "#cc3a2b",
            blackInk: "#172033",
            blackRing: "#2d3b54",
          }
        : {
            frameBgA: "#2a1612",
            frameBgB: "#170b0a",
            boardBgA: "#361e17",
            boardBgB: "#25130f",
            brass: "#cfa962",
            brassBright: "#ffe29e",
            grid: "rgba(214, 174, 102, 0.34)",
            grain: "rgba(255, 214, 162, 0.035)",
            label: "rgba(232, 202, 146, 0.72)",
            tileBackA: "#3f2438",
            tileBackB: "#1b1124",
            tileBackRim: "#d4ae64",
            discLight: "#f6ebd4",
            discEdge: "#c9ae7d",
            redInk: "#be2418",
            redRing: "#d13b2d",
            blackInk: "#141d30",
            blackRing: "#2e3d59",
          };

      // 1. Ornate Mahogany / Camphorwood Board Frame
      const fGrad = ctx.createLinearGradient(0, 0, DXQ_W, DXQ_H);
      fGrad.addColorStop(0, P.frameBgA);
      fGrad.addColorStop(1, P.frameBgB);
      ctx.fillStyle = fGrad;
      ctx.fillRect(0, 0, DXQ_W, DXQ_H);

      // Subtle woodgrain lines
      ctx.strokeStyle = P.grain;
      ctx.lineWidth = 1.5;
      for (let gy = 8; gy < DXQ_H; gy += 11) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.bezierCurveTo(DXQ_W * 0.33, gy + 2, DXQ_W * 0.66, gy - 2, DXQ_W, gy);
        ctx.stroke();
      }

      drawRoundedRect(ctx, 7, 7, DXQ_W - 14, DXQ_H - 14, 6);
      ctx.strokeStyle = P.brass;
      ctx.lineWidth = 1.8;
      ctx.stroke();
      drawCornerBrackets(ctx, 13, 13, DXQ_W - 26, DXQ_H - 26, 15, P.brass, 1.3);

      // Inner sunken playing field
      const bGrad = ctx.createLinearGradient(
        DXQ_PAD_X,
        DXQ_PAD_Y,
        DXQ_PAD_X + DXQ_COLS * DXQ_CELL,
        DXQ_PAD_Y + DXQ_ROWS * DXQ_CELL,
      );
      bGrad.addColorStop(0, P.boardBgA);
      bGrad.addColorStop(1, P.boardBgB);
      ctx.fillStyle = bGrad;
      ctx.fillRect(DXQ_PAD_X, DXQ_PAD_Y, DXQ_COLS * DXQ_CELL, DXQ_ROWS * DXQ_CELL);

      // Coordinates
      ctx.fillStyle = P.label;
      ctx.font = "700 11px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let c = 0; c < DXQ_COLS; c += 1) {
        const cx = DXQ_PAD_X + c * DXQ_CELL + DXQ_CELL / 2;
        ctx.fillText(String(c + 1), cx, 18);
        ctx.fillText(String(c + 1), cx, DXQ_H - 17);
      }
      for (let r = 0; r < DXQ_ROWS; r += 1) {
        const cy = DXQ_PAD_Y + r * DXQ_CELL + DXQ_CELL / 2;
        ctx.fillText(DXQ_ROW_LABELS[r], 17, cy);
        ctx.fillText(DXQ_ROW_LABELS[r], DXQ_W - 17, cy);
      }

      // 2. 4x8 Engraved Grid + Classical Inner Corner Ticks
      for (let r = 0; r < DXQ_ROWS; r += 1) {
        for (let c = 0; c < DXQ_COLS; c += 1) {
          const x = DXQ_PAD_X + c * DXQ_CELL;
          const y = DXQ_PAD_Y + r * DXQ_CELL;
          ctx.strokeStyle = P.grid;
          ctx.lineWidth = 1.1;
          ctx.strokeRect(x, y, DXQ_CELL, DXQ_CELL);
          drawCornerBrackets(ctx, x + 5, y + 5, DXQ_CELL - 10, DXQ_CELL - 10, 6, P.grid, 0.9);
        }
      }
      ctx.strokeStyle = P.brass;
      ctx.lineWidth = 2;
      ctx.strokeRect(DXQ_PAD_X, DXQ_PAD_Y, DXQ_COLS * DXQ_CELL, DXQ_ROWS * DXQ_CELL);

      // 3. Last-Move Highlight (Flip Ring or Move/Cannon Arc)
      const lm = g.last_move;
      if (lm) {
        ctx.save();
        if (lm.action === "flip" && Array.isArray(lm.pos)) {
          const [fr, fc] = lm.pos;
          ctx.fillStyle = light ? "rgba(184, 128, 22, 0.22)" : "rgba(247, 218, 146, 0.20)";
          ctx.fillRect(
            DXQ_PAD_X + fc * DXQ_CELL + 2,
            DXQ_PAD_Y + fr * DXQ_CELL + 2,
            DXQ_CELL - 4,
            DXQ_CELL - 4,
          );
        } else if (lm.action === "move" && Array.isArray(lm.from) && Array.isArray(lm.to)) {
          const fx = DXQ_PAD_X + lm.from[1] * DXQ_CELL + DXQ_CELL / 2;
          const fy = DXQ_PAD_Y + lm.from[0] * DXQ_CELL + DXQ_CELL / 2;
          const tx = DXQ_PAD_X + lm.to[1] * DXQ_CELL + DXQ_CELL / 2;
          const ty = DXQ_PAD_Y + lm.to[0] * DXQ_CELL + DXQ_CELL / 2;
          ctx.fillStyle = light ? "rgba(184, 128, 22, 0.18)" : "rgba(247, 218, 146, 0.16)";
          ctx.fillRect(
            DXQ_PAD_X + lm.from[1] * DXQ_CELL + 2,
            DXQ_PAD_Y + lm.from[0] * DXQ_CELL + 2,
            DXQ_CELL - 4,
            DXQ_CELL - 4,
          );
          ctx.fillRect(
            DXQ_PAD_X + lm.to[1] * DXQ_CELL + 2,
            DXQ_PAD_Y + lm.to[0] * DXQ_CELL + 2,
            DXQ_CELL - 4,
            DXQ_CELL - 4,
          );
          ctx.strokeStyle = lm.cannon_jump ? "#f59e0b" : P.brassBright;
          ctx.lineWidth = 2.4;
          ctx.setLineDash([6, 4]);
          ctx.beginPath();
          if (lm.cannon_jump) {
            const mx = (fx + tx) / 2 + (fy === ty ? 0 : -28);
            const my = (fy + ty) / 2 + (fx === tx ? 0 : -28);
            ctx.moveTo(fx, fy);
            ctx.quadraticCurveTo(mx, my, tx, ty);
          } else {
            ctx.moveTo(fx, fy);
            ctx.lineTo(tx, ty);
          }
          ctx.stroke();
          ctx.setLineDash([]);
        }
        ctx.restore();
      }

      // 4. Hover Cell Highlight
      if (dxqHover) {
        const hx = DXQ_PAD_X + dxqHover.c * DXQ_CELL;
        const hy = DXQ_PAD_Y + dxqHover.r * DXQ_CELL;
        ctx.save();
        ctx.strokeStyle = P.brassBright;
        ctx.globalAlpha = 0.55;
        ctx.lineWidth = 1.8;
        ctx.strokeRect(hx + 3, hy + 3, DXQ_CELL - 6, DXQ_CELL - 6);
        ctx.restore();
      }

      // 5. Render Pieces (Face-Down Constellation Wood Tiles & Flipped Engraved Discs)
      const board = g.board || [];
      const firstFlipPrompt = canAct && g.move_count === 0;

      for (let r = 0; r < DXQ_ROWS; r += 1) {
        for (let c = 0; c < DXQ_COLS; c += 1) {
          const p = board[r]?.[c];
          if (!p) continue;
          const cx = DXQ_PAD_X + c * DXQ_CELL + DXQ_CELL / 2;
          const cy = DXQ_PAD_Y + r * DXQ_CELL + DXQ_CELL / 2;
          const isHov = Boolean(dxqHover && dxqHover.r === r && dxqHover.c === c);

          if (p.hidden && !p.revealed && !p.revealed_at_end) {
            // Face-down embossed constellation wood tile
            const sz = 62;
            const x0 = cx - sz / 2;
            const y0 = cy - sz / 2;

            ctx.save();
            // Shadow
            drawRoundedRect(ctx, x0 + 2, y0 + 4, sz, sz, 11);
            ctx.fillStyle = "rgba(4, 5, 12, 0.45)";
            ctx.fill();

            // Tile body
            const backGrad = ctx.createLinearGradient(x0, y0, x0 + sz, y0 + sz);
            backGrad.addColorStop(0, P.tileBackA);
            backGrad.addColorStop(1, P.tileBackB);
            drawRoundedRect(ctx, x0, y0, sz, sz, 11);
            ctx.fillStyle = backGrad;
            ctx.fill();

            const glowRim = isHov && canAct;
            ctx.strokeStyle = glowRim ? "#ffe7a3" : P.tileBackRim;
            ctx.lineWidth = glowRim ? 2.4 : 1.5;
            ctx.stroke();

            // Inner engraved constellation compass
            drawRoundedRect(ctx, x0 + 5, y0 + 5, sz - 10, sz - 10, 7);
            ctx.strokeStyle = "rgba(242, 208, 134, 0.34)";
            ctx.lineWidth = 1;
            ctx.stroke();

            ctx.strokeStyle = glowRim || firstFlipPrompt
              ? `rgba(255, 228, 152, ${0.52 + pulse * 0.36})`
              : "rgba(226, 188, 112, 0.48)";
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            ctx.arc(cx, cy, 17, 0, Math.PI * 2);
            ctx.stroke();

            drawStarShape(ctx, cx, cy, 14, 5.5, 8);
            ctx.fillStyle = glowRim || firstFlipPrompt
              ? `rgba(248, 214, 132, ${0.30 + pulse * 0.28})`
              : "rgba(218, 176, 98, 0.24)";
            ctx.fill();
            ctx.stroke();

            ctx.fillStyle = "#f7dfa6";
            ctx.beginPath();
            ctx.arc(cx, cy, 2.8, 0, Math.PI * 2);
            ctx.fill();

            if (glowRim) {
              ctx.fillStyle = "#ffeaa8";
              ctx.font = "800 10px sans-serif";
              ctx.textAlign = "center";
              ctx.textBaseline = "middle";
              ctx.fillText("翻", cx, cy + 22);
            }
            ctx.restore();
            continue;
          }

          // Flipped (or end-of-game revealed) Xiangqi Disc
          const isRed = p.color === "red";
          const isSel = Boolean(dxqSelected && dxqSelected.r === r && dxqSelected.c === c);
          const isOwn = Boolean(g.human_color && p.color === g.human_color);
          const rad = isSel ? 32.5 : 30.5;

          ctx.save();
          if (p.revealed_at_end) {
            ctx.globalAlpha = 0.72;
          }

          if (isSel) {
            ctx.strokeStyle = "#ffe59c";
            ctx.lineWidth = 2.8;
            ctx.beginPath();
            ctx.arc(cx, cy, rad + 4 + pulse * 1.5, 0, Math.PI * 2);
            ctx.stroke();
          }

          // Drop shadow
          ctx.fillStyle = "rgba(4, 6, 12, 0.46)";
          ctx.beginPath();
          ctx.arc(cx + 1.5, cy + 3.5, rad, 0, Math.PI * 2);
          ctx.fill();

          // Carved ivory-sandalwood disc
          const dGrad = ctx.createRadialGradient(
            cx - rad * 0.3,
            cy - rad * 0.32,
            rad * 0.1,
            cx,
            cy,
            rad,
          );
          dGrad.addColorStop(0, "#fffbf0");
          dGrad.addColorStop(0.68, P.discLight);
          dGrad.addColorStop(1, P.discEdge);
          ctx.fillStyle = dGrad;
          ctx.beginPath();
          ctx.arc(cx, cy, rad, 0, Math.PI * 2);
          ctx.fill();

          ctx.strokeStyle = isRed ? P.redRing : P.blackRing;
          ctx.lineWidth = 2.2;
          ctx.stroke();

          // Traditional recessed double groove ring
          ctx.strokeStyle = isRed ? "rgba(196, 46, 34, 0.56)" : "rgba(32, 46, 72, 0.52)";
          ctx.lineWidth = 1.25;
          ctx.beginPath();
          ctx.arc(cx, cy, rad - 5, 0, Math.PI * 2);
          ctx.stroke();

          // Traditional Xiangqi calligraphy
          ctx.fillStyle = isRed ? P.redInk : P.blackInk;
          ctx.font = '800 26px "Songti SC", "Noto Serif SC", Georgia, serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(p.name_zh || "?", cx, cy - 1);

          // Tiny rank pip at bottom edge
          ctx.fillStyle = isRed ? "rgba(166, 30, 22, 0.78)" : "rgba(26, 38, 62, 0.78)";
          ctx.font = "800 9.5px monospace";
          ctx.fillText(String(p.rank ?? ""), cx, cy + 19);

          // Subtle own-piece star pip at top-right rim
          if (isOwn && !p.revealed_at_end) {
            drawStarShape(ctx, cx + 17, cy - 17, 4.4, 2.0, 5);
            ctx.fillStyle = "#d49b2a";
            ctx.fill();
          }

          if (p.revealed_at_end) {
            drawRoundedRect(ctx, cx - 14, cy - 27, 28, 12, 4);
            ctx.fillStyle = "rgba(15, 22, 38, 0.85)";
            ctx.fill();
            ctx.fillStyle = "#f2dfa8";
            ctx.font = "700 8.5px sans-serif";
            ctx.fillText("未翻", cx, cy - 20.5);
          }

          ctx.restore();
        }
      }

      // 6. Selected Piece Legal Moves & Cannon Jump Arcs
      const selMoves = dxqGetSelectedLegalMoves(g);
      if (dxqSelected && selMoves.length > 0) {
        const sx = DXQ_PAD_X + dxqSelected.c * DXQ_CELL + DXQ_CELL / 2;
        const sy = DXQ_PAD_Y + dxqSelected.r * DXQ_CELL + DXQ_CELL / 2;

        selMoves.forEach((mv) => {
          const [tr, tc] = mv.to;
          const tx = DXQ_PAD_X + tc * DXQ_CELL + DXQ_CELL / 2;
          const ty = DXQ_PAD_Y + tr * DXQ_CELL + DXQ_CELL / 2;

          ctx.save();
          if (mv.cannon_jump) {
            // Highlight cannon screen piece ("炮架")
            const screen = dxqFindScreenPos(board, dxqSelected.r, dxqSelected.c, tr, tc);
            if (screen) {
              const scx = DXQ_PAD_X + screen.c * DXQ_CELL + DXQ_CELL / 2;
              const scy = DXQ_PAD_Y + screen.r * DXQ_CELL + DXQ_CELL / 2;
              ctx.strokeStyle = "rgba(122, 206, 255, 0.86)";
              ctx.lineWidth = 2;
              ctx.setLineDash([4, 3]);
              ctx.beginPath();
              ctx.arc(scx, scy, 33, 0, Math.PI * 2);
              ctx.stroke();
              ctx.setLineDash([]);
            }

            // Curved glowing ballistic cannon jump arc
            const mx = (sx + tx) / 2 + (sy === ty ? 0 : -34);
            const my = (sy + ty) / 2 + (sx === tx ? 0 : -34);
            ctx.strokeStyle = "#f5a524";
            ctx.lineWidth = 3;
            ctx.setLineDash([7, 4]);
            ctx.beginPath();
            ctx.moveTo(sx, sy);
            ctx.quadraticCurveTo(mx, my, tx, ty);
            ctx.stroke();
            ctx.setLineDash([]);

            const ang = Math.atan2(ty - my, tx - mx);
            drawArrowHead(ctx, tx - Math.cos(ang) * 24, ty - Math.sin(ang) * 24, ang, 10, "#f5a524");

            // Target crosshair + "炮击" badge
            ctx.strokeStyle = "#ff684e";
            ctx.lineWidth = 2.8;
            ctx.beginPath();
            ctx.arc(tx, ty, 33 + pulse * 1.8, 0, Math.PI * 2);
            ctx.stroke();

            drawRoundedRect(ctx, tx - 17, ty - 35, 34, 15, 4);
            ctx.fillStyle = "#b82e1e";
            ctx.fill();
            ctx.fillStyle = "#fff4dc";
            ctx.font = "800 10px sans-serif";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText("炮击", tx, ty - 27);
          } else if (mv.capture) {
            ctx.strokeStyle = "#ff684e";
            ctx.lineWidth = 2.8;
            ctx.beginPath();
            ctx.arc(tx, ty, 33 + pulse * 1.8, 0, Math.PI * 2);
            ctx.stroke();
            drawCornerBrackets(ctx, tx - 34, ty - 34, 68, 68, 10, "#ffe09a", 2);
          } else {
            ctx.fillStyle = light ? "rgba(180, 126, 20, 0.24)" : "rgba(247, 218, 146, 0.20)";
            ctx.beginPath();
            ctx.arc(tx, ty, 17 + pulse * 1.8, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = P.brassBright;
            ctx.lineWidth = 2;
            ctx.stroke();
            ctx.fillStyle = P.brassBright;
            ctx.beginPath();
            ctx.arc(tx, ty, 5.5, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        });
      }
    }

    function renderDxqGraveyard(trayEl, title, items, colorCls) {
      trayEl.replaceChildren();
      const list = Array.isArray(items) ? items : [];
      const head = el("div", "v20b1-tray-head");
      head.append(el("span", "", title), el("span", "v20b1-tray-count", `失 ${list.length}/16`));
      const body = el("div", "v20b1-tray-items");
      if (!list.length) {
        body.append(el("span", "v20b1-tray-empty", "尚无阵亡"));
      } else {
        list.forEach((p) => {
          const chip = el("span", `v20b1-chip ${colorCls}`);
          chip.append(
            document.createTextNode(p.name_zh || "?"),
            el("span", "v20b1-chip-rank", String(p.rank ?? "")),
          );
          body.append(chip);
        });
      }
      trayEl.append(head, body);
    }

    function renderDarkXiangqi(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = lobbySig(room, "dark_xiangqi");
        if (renderKeys.dark_xiangqi === key) return;
        renderKeys.dark_xiangqi = key;
        renderLobby(sh, room, "dark_xiangqi");
        return;
      }

      const mSig = `${room.room_id || ""}:${g.move_count}:${g.turn}:${g.finished}`;
      if (dxqMoveSig !== mSig) {
        dxqMoveSig = mSig;
        dxqSelected = null;
      }

      maybeCelebrate(room, g);

      const renderSig = JSON.stringify([
        room.status,
        g.move_count,
        g.quiet_moves,
        g.unrevealed_count,
        g.human_color,
        g.bot_color,
        g.turn,
        g.finished,
        g.winner,
        g.status_text,
        g.pieces_remaining,
        rulesOpen,
        busy,
        resignArmedGame === "dark_xiangqi",
        room.is_player,
      ]);

      if (renderKeys.dark_xiangqi !== renderSig) {
        renderKeys.dark_xiangqi = renderSig;

        const colorBadge =
          g.human_color === "red"
            ? el("span", "v20b1-pill is-cinnabar", "你执红方 · 帅")
            : g.human_color === "black"
              ? el("span", "v20b1-pill is-ink", "你执黑方 · 将")
              : el("span", "v20b1-pill is-gold", "待首翻定红黑");

        sh.headerPills.replaceChildren(
          colorBadge,
          el("span", "v20b1-pill is-gold", `暗子 ${g.unrevealed_count ?? 0}`),
          el("span", "v20b1-pill", `无战步 ${g.quiet_moves || 0}/${g.max_quiet_moves || 50}`),
        );
        sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");
        renderRulesDrawer(sh.rulesDrawer, "dark_xiangqi");

        renderFinishBanner(sh.finishBanner, room, g, "dark_xiangqi");

        // Duel Strip with color assignment crests
        const redRem = g.pieces_remaining?.red ?? 16;
        const blkRem = g.pieces_remaining?.black ?? 16;
        const hColor = g.human_color;
        const bColor = g.bot_color;
        const hRem = hColor ? (g.pieces_remaining?.[hColor] ?? 16) : 16;
        const bRem = bColor ? (g.pieces_remaining?.[bColor] ?? 16) : 16;

        sh.duelStrip.replaceChildren();

        const humanCard = el("div", `v20b1-side-card${!g.finished && g.turn === "human" ? " is-turn" : ""}`);
        const hMain = el("div", "v20b1-side-main");
        const hCrestCls = hColor === "red" ? "is-red" : hColor === "black" ? "is-black" : "is-unknown";
        const hCrestTxt = hColor === "red" ? "帅" : hColor === "black" ? "将" : "?";
        hMain.append(
          el("span", `v20b1-side-crest ${hCrestCls}`, hCrestTxt),
          (() => {
            const info = el("div", "v20b1-side-info");
            info.append(
              el("span", "v20b1-side-name", getHumanName(room)),
              el(
                "span",
                "v20b1-side-meta",
                hColor === "red" ? "执红方" : hColor === "black" ? "执黑方" : "首翻决定红黑",
              ),
            );
            return info;
          })(),
        );
        const hCnt = el("div", "v20b1-side-count");
        hCnt.append(el("span", "v20b1-count-num", String(hRem)), el("span", "v20b1-count-label", "存子"));
        humanCard.append(hMain, hCnt);

        const botCard = el("div", `v20b1-side-card${!g.finished && g.turn === "bot" ? " is-turn" : ""}`);
        const bMain = el("div", "v20b1-side-main");
        const bCrestCls = bColor === "red" ? "is-red" : bColor === "black" ? "is-black" : "is-unknown";
        const bCrestTxt = bColor === "red" ? "帅" : bColor === "black" ? "将" : "?";
        bMain.append(
          el("span", `v20b1-side-crest ${bCrestCls}`, bCrestTxt),
          (() => {
            const info = el("div", "v20b1-side-info");
            info.append(
              el("span", "v20b1-side-name", getBotName(room)),
              el(
                "span",
                "v20b1-side-meta",
                bColor === "red" ? "执红方" : bColor === "black" ? "执黑方" : "等待定色",
              ),
            );
            return info;
          })(),
        );
        const bCnt = el("div", "v20b1-side-count");
        bCnt.append(el("span", "v20b1-count-num", String(bRem)), el("span", "v20b1-count-label", "存子"));
        botCard.append(bMain, bCnt);

        sh.duelStrip.append(humanCard, botCard);

        // Summary Bar
        sh.summaryText.textContent = g.status_text || "请点击暗子翻开，或点选己方明子走棋。";
        sh.summaryTools.replaceChildren();
        if (room.is_player && !g.finished) {
          const resignBtn = el(
            "button",
            `v20b1-btn v20b1-btn-xs v20b1-btn-danger${resignArmedGame === "dark_xiangqi" ? " is-confirm" : ""}`,
            resignArmedGame === "dark_xiangqi" ? "确认认输" : "认输",
          );
          resignBtn.type = "button";
          resignBtn.disabled = busy;
          resignBtn.addEventListener("click", () => handleResignClick("dark_xiangqi"));
          sh.summaryTools.append(resignBtn);
        }

        // Graveyards on both sides
        renderDxqGraveyard(
          sh.refs.redGrave,
          `红方阵亡（存 ${redRem}）`,
          g.captured?.red,
          "is-red",
        );
        renderDxqGraveyard(
          sh.refs.blackGrave,
          `黑方阵亡（存 ${blkRem}）`,
          g.captured?.black,
          "is-black",
        );

        renderEvents(sh.eventsList, g.events, "32 枚暗棋已伏盘，点击任意木牌翻开首子。");
      }

      drawDarkXiangqiCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ======================================================================
       GAME 3: 军棋 / 陆战棋 (luzhanqi)
       ====================================================================== */

    function lzGetSelectedLegalMoves(g) {
      if (!lzSelected || lzSwapMode || !g || g.finished || g.turn !== "human") return [];
      const list = Array.isArray(g.legal_moves) ? g.legal_moves : [];
      return list.filter(
        (m) => m.from[0] === lzSelected.r && m.from[1] === lzSelected.c,
      );
    }

    function lzNodeFromPoint(pt) {
      if (!pt) return null;
      let best = null;
      let bestD = 9999;
      for (let r = 0; r < LZ_ROWS; r += 1) {
        for (let c = 0; c < LZ_COLS; c += 1) {
          const center = lzNodeCenter(r, c);
          const dx = Math.abs(pt.x - center.x);
          const dy = Math.abs(pt.y - center.y);
          if (dx <= 46 && dy <= 27) {
            const d = dx * dx + dy * dy;
            if (d < bestD) {
              bestD = d;
              best = { r, c };
            }
          }
        }
      }
      return best;
    }

    function onLzPointerMove(ev) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "luzhanqi" || !g) return;
      const pt = canvasPoint(shell.refs.canvas, ev, LZ_W, LZ_H);
      const cell = lzNodeFromPoint(pt);
      const changed =
        (cell?.r ?? -1) !== (lzHover?.r ?? -1) ||
        (cell?.c ?? -1) !== (lzHover?.c ?? -1);
      lzHover = cell;

      const canAct = Boolean(room.is_player && !g.finished && !busy);
      let clickable = false;
      if (canAct && cell) {
        const piece = g.board?.[cell.r]?.[cell.c];
        if (lzSwapMode && g.can_edit_formation) {
          if (piece && piece.owner === "human") clickable = true;
        } else if (g.turn === "human") {
          if (piece && piece.owner === "human" && !piece.immobile && !LZ_ALL_HQS.has(posKey(cell.r, cell.c))) {
            clickable = true;
          } else if (
            lzGetSelectedLegalMoves(g).some((m) => m.to[0] === cell.r && m.to[1] === cell.c)
          ) {
            clickable = true;
          }
        }
      }
      shell.refs.canvas.classList.toggle("is-interactive", clickable);
      if (changed) drawLuzhanqiCanvas(performance.now());
    }

    function onLzPointerLeave() {
      if (!lzHover) return;
      lzHover = null;
      if (shell?.refs?.canvas) shell.refs.canvas.classList.remove("is-interactive");
      drawLuzhanqiCanvas(performance.now());
    }

    function onLzCanvasClick(ev) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "luzhanqi" || !g) return;
      if (!room.is_player || g.finished || busy) return;

      const pt = canvasPoint(shell.refs.canvas, ev, LZ_W, LZ_H);
      const cell = lzNodeFromPoint(pt);
      if (!cell) return;

      const clicked = g.board?.[cell.r]?.[cell.c];

      // Pre-move-1 Swap Formation Mode
      if (lzSwapMode && g.can_edit_formation) {
        if (!clicked || clicked.owner !== "human") {
          if (lzSelected) {
            lzSelected = null;
            drawLuzhanqiCanvas(performance.now());
          }
          return;
        }
        if (!lzSelected) {
          lzSelected = { r: cell.r, c: cell.c };
          playSound("click");
          drawLuzhanqiCanvas(performance.now());
          if (shouldAnimateActive()) ensureRaf();
          return;
        }
        if (lzSelected.r === cell.r && lzSelected.c === cell.c) {
          lzSelected = null;
          drawLuzhanqiCanvas(performance.now());
          return;
        }
        const check = lzCanSwapPair(g.board, lzSelected.r, lzSelected.c, cell.r, cell.c);
        if (!check.ok) {
          host.showToast?.(check.reason || "该位置不符合布阵规则");
          return;
        }
        const p1 = [lzSelected.r, lzSelected.c];
        const p2 = [cell.r, cell.c];
        lzSelected = null;
        playSound("click");
        sendV20Action({ action: "swap", pos1: p1, pos2: p2 }, "换位调阵失败");
        return;
      }

      // Battle Move Mode
      if (g.turn !== "human") return;

      const selMoves = lzGetSelectedLegalMoves(g);
      const matchMove = selMoves.find((m) => m.to[0] === cell.r && m.to[1] === cell.c);
      if (matchMove) {
        const src = lzSelected;
        lzSelected = null;
        playSound("click");
        sendV20Action(
          { action: "move", from: [src.r, src.c], to: [cell.r, cell.c] },
          "行军操作失败",
        );
        return;
      }

      if (clicked && clicked.owner === "human") {
        if (clicked.immobile || LZ_ALL_HQS.has(posKey(cell.r, cell.c))) {
          host.showToast?.(
            LZ_ALL_HQS.has(posKey(cell.r, cell.c))
              ? "大本营内的棋子不可移动（首步前可开启「换位调阵」调整）"
              : `${clicked.name_zh || "该棋子"}不可移动`,
          );
          return;
        }
        if (lzSelected && lzSelected.r === cell.r && lzSelected.c === cell.c) {
          lzSelected = null;
        } else {
          lzSelected = { r: cell.r, c: cell.c };
          playSound("click");
        }
        drawLuzhanqiCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
        return;
      }

      if (lzSelected) {
        lzSelected = null;
        drawLuzhanqiCanvas(performance.now());
      }
    }

    function drawRailTrackSegment(ctx, ax, ay, bx, by, railColor, tieColor, highlightWidth) {
      const dx = bx - ax;
      const dy = by - ay;
      const len = Math.hypot(dx, dy);
      if (len < 1) return;
      const nx = -dy / len;
      const ny = dx / len;
      const offset = 3.2;

      if (highlightWidth) {
        ctx.save();
        ctx.strokeStyle = railColor;
        ctx.lineWidth = highlightWidth;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(ax, ay);
        ctx.lineTo(bx, by);
        ctx.stroke();
        ctx.restore();
        return;
      }

      ctx.save();
      // Crosstie sleepers
      ctx.strokeStyle = tieColor;
      ctx.lineWidth = 1.3;
      const step = 11;
      for (let d = 6; d < len - 4; d += step) {
        const px = ax + (dx * d) / len;
        const py = ay + (dy * d) / len;
        ctx.beginPath();
        ctx.moveTo(px - nx * 5.2, py - ny * 5.2);
        ctx.lineTo(px + nx * 5.2, py + ny * 5.2);
        ctx.stroke();
      }
      // Dual parallel rail bars
      ctx.strokeStyle = railColor;
      ctx.lineWidth = 1.65;
      ctx.beginPath();
      ctx.moveTo(ax + nx * offset, ay + ny * offset);
      ctx.lineTo(bx + nx * offset, by + ny * offset);
      ctx.moveTo(ax - nx * offset, ay - ny * offset);
      ctx.lineTo(bx - nx * offset, by - ny * offset);
      ctx.stroke();
      ctx.restore();
    }

    function drawMountainEmblem(ctx, cx, cy, light) {
      ctx.save();
      const w = 88;
      const h = 44;
      drawRoundedRect(ctx, cx - w / 2, cy - h / 2, w, h, 8);
      ctx.fillStyle = light ? "rgba(122, 98, 62, 0.22)" : "rgba(15, 24, 42, 0.88)";
      ctx.fill();
      ctx.strokeStyle = light ? "#7d6238" : "#8c774e";
      ctx.lineWidth = 1.4;
      ctx.stroke();

      // Stylized twin mountain ridge peaks
      ctx.beginPath();
      ctx.moveTo(cx - 32, cy + 12);
      ctx.lineTo(cx - 12, cy - 12);
      ctx.lineTo(cx + 2, cy + 4);
      ctx.lineTo(cx + 15, cy - 10);
      ctx.lineTo(cx + 32, cy + 12);
      ctx.closePath();
      ctx.fillStyle = light ? "rgba(96, 76, 44, 0.34)" : "rgba(186, 152, 92, 0.22)";
      ctx.fill();
      ctx.strokeStyle = light ? "#6e542a" : "#c7a460";
      ctx.lineWidth = 1.3;
      ctx.stroke();

      ctx.fillStyle = light ? "#4c3818" : "#f2dfa8";
      ctx.font = '800 12px "Songti SC", "Noto Serif SC", Georgia, serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("山 界", cx, cy + 4);
      ctx.restore();
    }

    function drawLuzhanqiCanvas(now) {
      if (!shell || shell.gameType !== "luzhanqi") return;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g || !shell.refs.canvas) return;

      const ctx = prepCanvas(shell.refs.canvas, LZ_W, LZ_H);
      if (!ctx) return;

      const light = getTheme() === "light";
      const lite = isLite();
      const pulse = lite ? 0.5 : (0.5 + 0.5 * Math.sin(now * 0.005));

      const P = light
        ? {
            bgA: "#eee5d2",
            bgB: "#e2d6bc",
            frame: "#8d6625",
            road: "rgba(94, 74, 46, 0.44)",
            diagRoad: "rgba(94, 74, 46, 0.36)",
            rail: "#3c4b62",
            railTie: "rgba(74, 88, 112, 0.46)",
            railGlow: "rgba(202, 134, 18, 0.65)",
            railHoverGlow: "rgba(232, 148, 12, 0.92)",
            stationFill: "rgba(255, 251, 242, 0.72)",
            stationStroke: "rgba(116, 86, 42, 0.48)",
            campFill: "rgba(24, 132, 92, 0.14)",
            campStroke: "#1a7a56",
            hqFill: "rgba(166, 116, 28, 0.22)",
            hqStroke: "#8a5d14",
            frontBand: "rgba(136, 108, 62, 0.10)",
            zoneText: "rgba(76, 56, 24, 0.62)",
            gold: "#b07612",
            goldBright: "#e09914",
          }
        : {
            bgA: "#0c1524",
            bgB: "#070e1a",
            frame: "#cfa962",
            road: "rgba(176, 160, 126, 0.34)",
            diagRoad: "rgba(154, 142, 116, 0.28)",
            rail: "#98b4d8",
            railTie: "rgba(148, 178, 214, 0.42)",
            railGlow: "rgba(246, 206, 110, 0.52)",
            railHoverGlow: "rgba(255, 224, 130, 0.92)",
            stationFill: "rgba(18, 28, 48, 0.86)",
            stationStroke: "rgba(206, 172, 108, 0.36)",
            campFill: "rgba(26, 148, 104, 0.16)",
            campStroke: "#58d4a4",
            hqFill: "rgba(206, 162, 82, 0.20)",
            hqStroke: "#f0c975",
            frontBand: "rgba(207, 169, 98, 0.06)",
            zoneText: "rgba(232, 206, 148, 0.46)",
            gold: "#e0b864",
            goldBright: "#ffe6a6",
          };

      // 1. Military Star-Map Backdrop
      const bgGrad = ctx.createLinearGradient(0, 0, 0, LZ_H);
      bgGrad.addColorStop(0, P.bgA);
      bgGrad.addColorStop(0.5, P.bgB);
      bgGrad.addColorStop(1, P.bgA);
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, LZ_W, LZ_H);

      drawRoundedRect(ctx, 6, 6, LZ_W - 12, LZ_H - 12, 6);
      ctx.strokeStyle = P.frame;
      ctx.lineWidth = 1.6;
      ctx.stroke();
      drawCornerBrackets(ctx, 13, 13, LZ_W - 26, LZ_H - 26, 16, P.frame, 1.3);

      // Frontline Valley Band between row 5 and row 6
      const y5 = lzNodeCenter(5, 0).y;
      const y6 = lzNodeCenter(6, 0).y;
      const midY = (y5 + y6) / 2;
      ctx.fillStyle = P.frontBand;
      ctx.fillRect(16, y5 + 24, LZ_W - 32, y6 - y5 - 48);

      // Subtle tactical labels
      ctx.fillStyle = P.zoneText;
      ctx.font = "700 10px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("▲ 北境敌阵 · NORTH SECTOR", LZ_W / 2, 16);
      ctx.fillText("▼ 南境我阵 · SOUTH SECTOR", LZ_W / 2, LZ_H - 16);

      // 2. Standard Orthogonal Highways (skip mountain-blocked cols 1 & 3)
      ctx.save();
      ctx.strokeStyle = P.road;
      ctx.lineWidth = 1.6;
      for (let r = 0; r < LZ_ROWS; r += 1) {
        for (let c = 0; c < LZ_COLS; c += 1) {
          const a = lzNodeCenter(r, c);
          if (c + 1 < LZ_COLS) {
            const b = lzNodeCenter(r, c + 1);
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
          if (r + 1 < LZ_ROWS) {
            const edgeK = `${r},${c}-${r + 1},${c}`;
            if (!LZ_MOUNTAIN_BLOCKED.has(edgeK)) {
              const b = lzNodeCenter(r + 1, c);
              ctx.beginPath();
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(b.x, b.y);
              ctx.stroke();
            }
          }
        }
      }

      // Camp Diagonal Roads
      ctx.strokeStyle = P.diagRoad;
      ctx.lineWidth = 1.4;
      LZ_ALL_CAMPS.forEach((ck) => {
        const [cr, cc] = ck.split(",").map(Number);
        const a = lzNodeCenter(cr, cc);
        [[-1, -1], [-1, 1], [1, -1], [1, 1]].forEach(([dr, dc]) => {
          const nr = cr + dr;
          const nc = cc + dc;
          if (nr >= 0 && nr < LZ_ROWS && nc >= 0 && nc < LZ_COLS) {
            const b = lzNodeCenter(nr, nc);
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        });
      });
      ctx.restore();

      // 3. Authentic Double-Line Railways with Crosstie Sleepers
      const drawRailPair = (r1, c1, r2, c2) => {
        const a = lzNodeCenter(r1, c1);
        const b = lzNodeCenter(r2, c2);
        drawRailTrackSegment(ctx, a.x, a.y, b.x, b.y, P.rail, P.railTie, 0);
      };
      [1, 5, 6, 10].forEach((r) => {
        for (let c = 0; c < LZ_COLS - 1; c += 1) drawRailPair(r, c, r, c + 1);
      });
      [0, 4].forEach((c) => {
        for (let r = 1; r < 10; r += 1) drawRailPair(r, c, r + 1, c);
      });
      drawRailPair(5, 2, 6, 2);

      // 4. Highlight Continuous Rail Paths for Selected Piece!
      const board = g.board || [];
      const selMoves = lzGetSelectedLegalMoves(g);
      if (lzSelected && selMoves.length > 0) {
        const selPiece = board[lzSelected.r]?.[lzSelected.c];
        const railMoves = selMoves.filter((m) => m.via_rail);
        const drawnEdges = new Set();
        railMoves.forEach((mv) => {
          const path = lzFindRailPath(
            board,
            lzSelected.r,
            lzSelected.c,
            mv.to[0],
            mv.to[1],
            selPiece?.piece_type || "",
          );
          if (!path || path.length < 2) return;
          for (let i = 0; i < path.length - 1; i += 1) {
            const [r1, c1] = path[i];
            const [r2, c2] = path[i + 1];
            const ek = r1 < r2 || (r1 === r2 && c1 < c2)
              ? `${r1},${c1}-${r2},${c2}`
              : `${r2},${c2}-${r1},${c1}`;
            if (drawnEdges.has(ek)) continue;
            drawnEdges.add(ek);
            const a = lzNodeCenter(r1, c1);
            const b = lzNodeCenter(r2, c2);
            drawRailTrackSegment(ctx, a.x, a.y, b.x, b.y, P.railGlow, P.railGlow, 7.5);
          }
        });

        // Brighten specific hovered rail route!
        if (lzHover) {
          const hovMove = railMoves.find(
            (m) => m.to[0] === lzHover.r && m.to[1] === lzHover.c,
          );
          if (hovMove) {
            const path = lzFindRailPath(
              board,
              lzSelected.r,
              lzSelected.c,
              hovMove.to[0],
              hovMove.to[1],
              selPiece?.piece_type || "",
            );
            if (path && path.length >= 2) {
              for (let i = 0; i < path.length - 1; i += 1) {
                const a = lzNodeCenter(path[i][0], path[i][1]);
                const b = lzNodeCenter(path[i + 1][0], path[i + 1][1]);
                drawRailTrackSegment(ctx, a.x, a.y, b.x, b.y, P.railHoverGlow, P.railHoverGlow, 9.5);
              }
            }
          }
        }
      }

      // 5. Mountain Obstacles ("山界") at cols 1 & 3 + Frontline Pass Chevrons
      const blockedCols = Array.isArray(g.mountain_blocked_cols) ? g.mountain_blocked_cols : [1, 3];
      blockedCols.forEach((mc) => {
        const cx = lzNodeCenter(5, mc).x;
        drawMountainEmblem(ctx, cx, midY, light);
      });
      [0, 2, 4].forEach((pc) => {
        if (blockedCols.includes(pc)) return;
        const cx = lzNodeCenter(5, pc).x;
        ctx.save();
        ctx.fillStyle = P.zoneText;
        ctx.font = "700 9.5px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(pc === 2 ? "铁道中路" : "前线通途", cx, midY);
        ctx.restore();
      });

      // 6. Stations, 10 Circular Safe Camps ("行营"), and 4 Ornate HQs ("大本营")
      for (let r = 0; r < LZ_ROWS; r += 1) {
        for (let c = 0; c < LZ_COLS; c += 1) {
          const { x, y } = lzNodeCenter(r, c);
          const k = posKey(r, c);

          if (LZ_ALL_CAMPS.has(k)) {
            ctx.save();
            ctx.fillStyle = P.campFill;
            ctx.beginPath();
            ctx.arc(x, y, 24.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = P.campStroke;
            ctx.lineWidth = 1.9;
            ctx.stroke();

            ctx.beginPath();
            ctx.arc(x, y, 20, 0, Math.PI * 2);
            ctx.lineWidth = 0.9;
            ctx.setLineDash([3, 3]);
            ctx.stroke();
            ctx.setLineDash([]);

            if (!board[r]?.[c]) {
              ctx.fillStyle = P.campStroke;
              ctx.font = "700 11px serif";
              ctx.textAlign = "center";
              ctx.textBaseline = "middle";
              ctx.fillText("行营", x, y + 0.5);
            }
            ctx.restore();
          } else if (LZ_ALL_HQS.has(k)) {
            ctx.save();
            const hw = LZ_PIECE_W + 8;
            const hh = LZ_PIECE_H + 8;
            drawRoundedRect(ctx, x - hw / 2, y - hh / 2, hw, hh, 7);
            ctx.fillStyle = P.hqFill;
            ctx.fill();
            ctx.strokeStyle = P.hqStroke;
            ctx.lineWidth = 2;
            ctx.stroke();

            drawCornerBrackets(ctx, x - hw / 2 - 2, y - hh / 2 - 2, hw + 4, hh + 4, 8, P.hqStroke, 1.4);
            if (!board[r]?.[c]) {
              ctx.fillStyle = P.hqStroke;
              ctx.font = "800 11px serif";
              ctx.textAlign = "center";
              ctx.textBaseline = "middle";
              ctx.fillText("大本营", x, y + 0.5);
            }
            ctx.restore();
          } else {
            ctx.save();
            drawRoundedRect(ctx, x - 34, y - 15, 68, 30, 4);
            ctx.fillStyle = P.stationFill;
            ctx.fill();
            ctx.strokeStyle = P.stationStroke;
            ctx.lineWidth = 1.1;
            ctx.stroke();
            ctx.restore();
          }
        }
      }

      // 7. Last-Move Trail
      const lm = g.last_move;
      if (lm && Array.isArray(lm.from) && Array.isArray(lm.to)) {
        const a = lzNodeCenter(lm.from[0], lm.from[1]);
        const b = lzNodeCenter(lm.to[0], lm.to[1]);
        ctx.save();
        ctx.strokeStyle = lm.combat ? "#f06a58" : P.goldBright;
        ctx.lineWidth = 2.6;
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.strokeStyle = P.gold;
        ctx.lineWidth = 1.6;
        drawRoundedRect(ctx, a.x - LZ_PIECE_W / 2, a.y - LZ_PIECE_H / 2, LZ_PIECE_W, LZ_PIECE_H, 6);
        ctx.stroke();

        if (lm.combat) {
          drawStarShape(ctx, b.x, b.y, 29 + pulse * 3, 16, 8);
          ctx.fillStyle = "rgba(240, 102, 74, 0.24)";
          ctx.fill();
        }
        ctx.restore();
      }

      // 8. Military Counter Plaques
      const flagRev = g.flag_revealed || {};
      for (let r = 0; r < LZ_ROWS; r += 1) {
        for (let c = 0; c < LZ_COLS; c += 1) {
          const p = board[r]?.[c];
          if (!p) continue;

          const { x, y } = lzNodeCenter(r, c);
          const x0 = x - LZ_PIECE_W / 2;
          const y0 = y - LZ_PIECE_H / 2;
          const isHuman = p.owner === "human";
          const isHidden = Boolean(p.hidden);
          const isSel = Boolean(lzSelected && lzSelected.r === r && lzSelected.c === c);
          const isExposedFlag =
            !isHidden &&
            p.piece_type === "flag" &&
            ((p.owner === "bot" && flagRev.bot) || (p.owner === "human" && flagRev.human)) &&
            g.mode === "dark";

          ctx.save();

          // Glowing Red Flag Reveal Beacon!
          if (isExposedFlag) {
            ctx.strokeStyle = `rgba(255, 84, 68, ${0.65 + pulse * 0.35})`;
            ctx.lineWidth = 3.2;
            drawRoundedRect(ctx, x0 - 6, y0 - 6, LZ_PIECE_W + 12, LZ_PIECE_H + 12, 9);
            ctx.stroke();
          }

          // Camp Sanctuary Shield Aura
          if (LZ_ALL_CAMPS.has(posKey(r, c))) {
            ctx.strokeStyle = "rgba(92, 224, 174, 0.62)";
            ctx.lineWidth = 1.8;
            ctx.beginPath();
            ctx.arc(x, y, 27, 0, Math.PI * 2);
            ctx.stroke();
          }

          // Selection Glow
          if (isSel) {
            ctx.strokeStyle = lzSwapMode ? "#60d4ff" : "#ffe7a0";
            ctx.lineWidth = 2.8;
            drawRoundedRect(ctx, x0 - 4, y0 - 4, LZ_PIECE_W + 8, LZ_PIECE_H + 8, 8);
            ctx.stroke();
          }

          // Drop shadow
          drawRoundedRect(ctx, x0 + 1.5, y0 + 3, LZ_PIECE_W, LZ_PIECE_H, 6);
          ctx.fillStyle = "rgba(3, 7, 16, 0.45)";
          ctx.fill();

          // Plaque surface
          const pGrad = ctx.createLinearGradient(x0, y0, x0, y0 + LZ_PIECE_H);
          if (isHidden) {
            if (isHuman) {
              pGrad.addColorStop(0, "#5c2824");
              pGrad.addColorStop(1, "#321210");
            } else {
              pGrad.addColorStop(0, "#2b3954");
              pGrad.addColorStop(1, "#141d30");
            }
          } else if (isHuman) {
            if (p.piece_type === "flag") {
              pGrad.addColorStop(0, "#d44b34");
              pGrad.addColorStop(1, "#7d1b10");
            } else if (p.piece_type === "bomb" || p.piece_type === "mine") {
              pGrad.addColorStop(0, "#994524");
              pGrad.addColorStop(1, "#54220f");
            } else {
              pGrad.addColorStop(0, "#b83a28");
              pGrad.addColorStop(1, "#6f1c12");
            }
          } else {
            if (p.piece_type === "flag") {
              pGrad.addColorStop(0, "#b82828");
              pGrad.addColorStop(1, "#661218");
            } else {
              pGrad.addColorStop(0, "#2f5ea6");
              pGrad.addColorStop(1, "#16305e");
            }
          }

          drawRoundedRect(ctx, x0, y0, LZ_PIECE_W, LZ_PIECE_H, 6);
          ctx.fillStyle = pGrad;
          ctx.fill();

          // Metallic rim
          ctx.strokeStyle = isHidden
            ? (isHuman ? "#c98872" : "#7892ba")
            : isExposedFlag
              ? "#ff9b8e"
              : isHuman
                ? "#f5ce80"
                : "#9cc8ff";
          ctx.lineWidth = isExposedFlag ? 2.2 : 1.5;
          ctx.stroke();

          if (isHidden) {
            // Subtle tactical diagonal stripes + "?" emblem
            ctx.strokeStyle = isHuman
              ? "rgba(246, 198, 174, 0.14)"
              : "rgba(176, 204, 244, 0.14)";
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(x0 + 10, y0 + LZ_PIECE_H - 4);
            ctx.lineTo(x0 + 24, y0 + 4);
            ctx.moveTo(x0 + LZ_PIECE_W - 24, y0 + LZ_PIECE_H - 4);
            ctx.lineTo(x0 + LZ_PIECE_W - 10, y0 + 4);
            ctx.stroke();

            ctx.fillStyle = isHuman ? "#f5d2c0" : "#c8dcfa";
            ctx.font = "800 17px monospace";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText("?", x, y + 1);
          } else {
            // Emblem on left + crisp rank text on center-right
            const emblemColor = isHuman ? "#ffe4a8" : "#d8ecff";
            drawLzEmblem(ctx, p.piece_type, p.rank || 0, x0 + 15, y, emblemColor);

            ctx.fillStyle = isHuman ? "#fff7e4" : "#eef6ff";
            ctx.font = '800 16px "Songti SC", "Noto Serif SC", Georgia, serif';
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText(p.name_zh || "?", x + 7, y + 0.5);

            // Exposed-in-dark-mode indicator dot
            if (g.mode === "dark" && p.revealed && !isHuman) {
              ctx.fillStyle = "#ffdf7e";
              ctx.beginPath();
              ctx.arc(x0 + LZ_PIECE_W - 7, y0 + 7, 2.8, 0, Math.PI * 2);
              ctx.fill();
            }
          }

          ctx.restore();
        }
      }

      // 9. Legal Destinations (Battle Mode) or Valid Swap Partners (Swap Mode)
      if (lzSwapMode && g.can_edit_formation) {
        if (lzSelected) {
          for (let r = 6; r < LZ_ROWS; r += 1) {
            for (let c = 0; c < LZ_COLS; c += 1) {
              if (r === lzSelected.r && c === lzSelected.c) continue;
              const check = lzCanSwapPair(board, lzSelected.r, lzSelected.c, r, c);
              if (!check.ok) continue;
              const { x, y } = lzNodeCenter(r, c);
              ctx.save();
              ctx.strokeStyle = `rgba(96, 212, 255, ${0.58 + pulse * 0.36})`;
              ctx.lineWidth = 2.2;
              drawRoundedRect(ctx, x - LZ_PIECE_W / 2 - 3, y - LZ_PIECE_H / 2 - 3, LZ_PIECE_W + 6, LZ_PIECE_H + 6, 7);
              ctx.stroke();
              ctx.restore();
            }
          }
        }
      } else if (lzSelected && selMoves.length > 0) {
        selMoves.forEach((mv) => {
          const [tr, tc] = mv.to;
          const { x, y } = lzNodeCenter(tr, tc);
          ctx.save();
          if (mv.attack) {
            ctx.strokeStyle = "#ff6852";
            ctx.lineWidth = 2.8;
            drawRoundedRect(
              ctx,
              x - LZ_PIECE_W / 2 - 4,
              y - LZ_PIECE_H / 2 - 4,
              LZ_PIECE_W + 8,
              LZ_PIECE_H + 8,
              8,
            );
            ctx.stroke();
            drawCornerBrackets(
              ctx,
              x - LZ_PIECE_W / 2 - 6,
              y - LZ_PIECE_H / 2 - 6,
              LZ_PIECE_W + 12,
              LZ_PIECE_H + 12,
              9,
              "#ffe49e",
              1.8,
            );
          } else if (mv.into_camp) {
            ctx.fillStyle = "rgba(62, 212, 152, 0.24)";
            ctx.beginPath();
            ctx.arc(x, y, 24 + pulse * 1.6, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = "#76f0bf";
            ctx.lineWidth = 2.4;
            ctx.stroke();
          } else {
            ctx.fillStyle = mv.via_rail
              ? "rgba(255, 222, 126, 0.28)"
              : "rgba(236, 198, 114, 0.22)";
            drawRoundedRect(ctx, x - 34, y - 15, 68, 30, 5);
            ctx.fill();
            ctx.strokeStyle = P.goldBright;
            ctx.lineWidth = 2.2;
            ctx.stroke();
            ctx.fillStyle = P.goldBright;
            ctx.beginPath();
            ctx.arc(x, y, 4.5, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        });
      }
    }

    function renderLzCombatBanner(bannerEl, g, room) {
      const lm = g.last_move;
      if (!lm || !lm.combat) {
        bannerEl.hidden = true;
        bannerEl.replaceChildren();
        return;
      }

      const actorLabel = lm.actor === "human" ? getHumanName(room) : getBotName(room);
      const pieceName = lm.piece || "棋子";
      const targetName = lm.target || "敌军";
      const combat = lm.combat;

      let cls = "v20b1-combat-banner";
      let tag = "交锋";
      let detail = "";

      if (combat === "capture_flag") {
        cls += " is-flag";
        tag = "夺旗胜利";
        detail = `${actorLabel}的【${pieceName}】直捣黄龙，成功夺取军旗！`;
      } else if (combat === "mine_cleared") {
        cls += " is-mine";
        tag = "工兵排雷";
        detail = `${actorLabel}的【工兵】精准排除了敌方【地雷】！`;
      } else if (combat === "mutual_destroy") {
        cls += " is-mutual";
        tag = "同归于尽";
        detail = `${actorLabel}的【${pieceName}】与【${targetName}】玉石俱焚，同归于尽！`;
      } else if (combat === "attacker_wins") {
        cls += lm.actor === "human" ? " is-win" : " is-lose";
        tag = lm.actor === "human" ? "交锋胜" : "敌方胜";
        detail = `${actorLabel}的【${pieceName}】正面击溃【${targetName}】！`;
      } else if (combat === "defender_wins") {
        cls += lm.actor === "human" ? " is-lose" : " is-win";
        tag = targetName === "地雷" ? "触雷阵亡" : (lm.actor === "human" ? "攻坚负" : "防线胜");
        detail = targetName === "地雷"
          ? `${actorLabel}的【${pieceName}】触发【地雷】当场阵亡！`
          : `${actorLabel}的【${pieceName}】攻打【${targetName}】失利阵亡！`;
      }

      bannerEl.className = cls;
      bannerEl.hidden = false;
      bannerEl.replaceChildren(
        el("span", "v20b1-combat-tag", tag),
        el("span", "v20b1-combat-detail", detail),
      );
    }

    function renderLzCapturedTray(trayEl, title, items, chipCls) {
      trayEl.replaceChildren();
      const list = Array.isArray(items) ? items : [];
      const head = el("div", "v20b1-tray-head");
      head.append(el("span", "", title), el("span", "v20b1-tray-count", `${list.length} 子`));
      const body = el("div", "v20b1-tray-items");
      if (!list.length) {
        body.append(el("span", "v20b1-tray-empty", "暂无战果"));
      } else {
        list.forEach((p) => {
          const chip = el("span", `v20b1-chip is-rect ${chipCls}`, p.name_zh || "?");
          body.append(chip);
        });
      }
      trayEl.append(head, body);
    }

    function renderLuzhanqi(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = lobbySig(room, "luzhanqi");
        if (renderKeys.luzhanqi === key) return;
        renderKeys.luzhanqi = key;
        renderLobby(sh, room, "luzhanqi");
        return;
      }

      if (!g.can_edit_formation && lzSwapMode) {
        lzSwapMode = false;
      }
      const mSig = `${room.room_id || ""}:${g.move_count}:${g.turn}:${g.finished}:${g.human_formation || ""}`;
      if (lzMoveSig !== mSig) {
        lzMoveSig = mSig;
        lzSelected = null;
      }

      maybeCelebrate(room, g);

      const lastEvSeq = Array.isArray(g.events) && g.events.length
        ? (g.events[g.events.length - 1]?.seq || g.events.length)
        : 0;
      const renderSig = JSON.stringify([
        room.status,
        g.move_count,
        g.quiet_moves,
        g.turn,
        g.mode,
        g.can_edit_formation,
        g.human_formation,
        g.flag_revealed,
        g.finished,
        g.winner,
        g.status_text,
        g.pieces_remaining,
        g.last_move?.combat || "",
        g.last_move?.move_number || 0,
        lastEvSeq,
        lzSwapMode,
        lobbyOpts.luzhanqi.mode,
        rulesOpen,
        busy,
        resignArmedGame === "luzhanqi",
        room.is_player,
      ]);

      if (renderKeys.luzhanqi !== renderSig) {
        renderKeys.luzhanqi = renderSig;

        sh.headerPills.replaceChildren(
          el(
            "span",
            `v20b1-pill ${g.mode === "open" ? "is-jade" : "is-info"}`,
            g.mode === "open" ? "明棋模式" : "暗棋模式",
          ),
          el("span", "v20b1-pill is-gold", `回合 ${g.move_count || 0}/${g.max_plies || 240}`),
          el("span", "v20b1-pill", `静步 ${g.quiet_moves || 0}/${g.max_quiet_moves || 60}`),
        );
        sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");
        renderRulesDrawer(sh.rulesDrawer, "luzhanqi");

        renderFinishBanner(sh.finishBanner, room, g, "luzhanqi");

        // Duel Strip
        const hRem = g.pieces_remaining?.human ?? 0;
        const bRem = g.pieces_remaining?.bot ?? 0;
        sh.duelStrip.replaceChildren();

        const humanCard = el("div", `v20b1-side-card${!g.finished && g.turn === "human" ? " is-turn" : ""}`);
        const hMain = el("div", "v20b1-side-main");
        hMain.append(
          el("span", "v20b1-side-crest is-red", "我"),
          (() => {
            const info = el("div", "v20b1-side-info");
            const formMeta = LZ_FORMATIONS.find((f) => f.id === g.human_formation);
            info.append(
              el("span", "v20b1-side-name", getHumanName(room)),
              el("span", "v20b1-side-meta", formMeta ? `南境阵型 · ${formMeta.name}` : "南境红军"),
            );
            return info;
          })(),
        );
        const hCnt = el("div", "v20b1-side-count");
        hCnt.append(el("span", "v20b1-count-num", String(hRem)), el("span", "v20b1-count-label", "兵力"));
        humanCard.append(hMain, hCnt);

        const botCard = el("div", `v20b1-side-card${!g.finished && g.turn === "bot" ? " is-turn" : ""}`);
        const bMain = el("div", "v20b1-side-main");
        bMain.append(
          el("span", "v20b1-side-crest is-blue", "敌"),
          (() => {
            const info = el("div", "v20b1-side-info");
            const bMeta = g.mode === "open" ? "北境蓝军 · 明棋" : "北境蓝军 · 暗棋迷雾";
            info.append(
              el("span", "v20b1-side-name", getBotName(room)),
              el("span", "v20b1-side-meta", bMeta),
            );
            return info;
          })(),
        );
        const bCnt = el("div", "v20b1-side-count");
        bCnt.append(el("span", "v20b1-count-num", String(bRem)), el("span", "v20b1-count-label", "兵力"));
        botCard.append(bMain, bCnt);

        sh.duelStrip.append(humanCard, botCard);

        // Summary Bar
        sh.summaryText.textContent = g.status_text || "请选择棋子推进或调整开局阵型。";
        sh.summaryTools.replaceChildren();
        if (room.is_player && !g.finished) {
          const resignBtn = el(
            "button",
            `v20b1-btn v20b1-btn-xs v20b1-btn-danger${resignArmedGame === "luzhanqi" ? " is-confirm" : ""}`,
            resignArmedGame === "luzhanqi" ? "确认认输" : "认输",
          );
          resignBtn.type = "button";
          resignBtn.disabled = busy;
          resignBtn.addEventListener("click", () => handleResignClick("luzhanqi"));
          sh.summaryTools.append(resignBtn);
        }

        // Combat Outcome Banner
        renderLzCombatBanner(sh.refs.combatBanner, g, room);

        // Flag Revealed Alert (in dark mode)
        const flagAlerts = [];
        if (g.mode === "dark" && !g.finished) {
          if (g.flag_revealed?.bot) flagAlerts.push("敌方司令已阵亡 · 敌军军旗位置已红框标明！");
          if (g.flag_revealed?.human) flagAlerts.push("我方司令已阵亡 · 我军军旗位置已向敌方暴露！");
        }
        if (flagAlerts.length) {
          sh.refs.flagAlert.hidden = false;
          sh.refs.flagAlert.textContent = `⚑ ${flagAlerts.join(" ｜ ")}`;
        } else {
          sh.refs.flagAlert.hidden = true;
          sh.refs.flagAlert.textContent = "";
        }

        // Pre-move-1 Formation Preset & Click-to-Swap Command Bar
        const showSetup = Boolean(g.can_edit_formation && room.is_player && !g.finished);
        sh.refs.setupBar.hidden = !showSetup;
        sh.refs.setupBar.replaceChildren();
        if (showSetup) {
          const row = el("div", "v20b1-lz-setup-row");
          const presets = el("div", "v20b1-lz-setup-group");
          presets.append(el("span", "v20b1-option-label", "开局布阵"));
          const avail = Array.isArray(g.available_formations)
            ? g.available_formations
            : ["balanced", "rush", "fortress"];
          LZ_FORMATIONS.filter((f) => avail.includes(f.id)).forEach((f) => {
            const btn = el(
              "button",
              `v20b1-btn v20b1-btn-xs v20b1-btn-brass${g.human_formation === f.id ? " is-active" : ""}`,
              f.name,
            );
            btn.type = "button";
            btn.title = f.desc;
            btn.disabled = busy;
            btn.addEventListener("click", () => {
              lzSelected = null;
              playSound("click");
              sendV20Action({ action: "select_formation", formation: f.id }, "切换阵型失败");
            });
            presets.append(btn);
          });

          const modeGroup = el("div", "v20b1-lz-setup-group");
          const swapBtn = el(
            "button",
            `v20b1-btn v20b1-btn-xs v20b1-btn-jade${lzSwapMode ? " is-active" : ""}`,
            lzSwapMode ? "✓ 换位模式中（点击退出）" : "⇄ 换位调阵",
          );
          swapBtn.type = "button";
          swapBtn.disabled = busy;
          swapBtn.addEventListener("click", () => {
            lzSwapMode = !lzSwapMode;
            lzSelected = null;
            playSound("click");
            invalidate("luzhanqi");
            render();
          });
          modeGroup.append(swapBtn);

          row.append(presets, modeGroup);
          const hint = el(
            "div",
            "v20b1-lz-setup-hint",
            lzSwapMode
              ? "换位模式：依次点击己方两枚棋子即可互换（军旗须在大本营、地雷须在后两排、炸弹不可放前线首排）。"
              : "首步走子前可一键切换阵型或点击「换位调阵」微调布阵，也可直接点击我方棋子出兵开战！",
          );
          sh.refs.setupBar.append(row, hint);
        }

        // Casualty / Captured Trays
        renderLzCapturedTray(
          sh.refs.humanCapTray,
          "我方歼敌战果",
          g.captured?.human,
          "is-blue",
        );
        renderLzCapturedTray(
          sh.refs.botCapTray,
          `${getBotName(room)}战果（我军阵亡）`,
          g.captured?.bot,
          "is-red",
        );

        renderEvents(sh.eventsList, g.events, "大军已列阵，等待首步调度。");
      }

      drawLuzhanqiCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ======================================================================
       Unified 60fps Animation Scheduler & Lifecycle API
       ====================================================================== */

    function shouldAnimateActive() {
      if (isLite()) return false;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!room || !g || room.status === "setup" || room.status === "waiting") return false;
      const t = room.game_type;
      if (t === "jungle_chess") return !g.finished; // Gentle sapphire river shimmer + selection pulse
      if (t === "dark_xiangqi") {
        return Boolean(!g.finished && (dxqSelected || g.move_count === 0));
      }
      if (t === "luzhanqi") {
        return Boolean(
          !g.finished &&
          (lzSelected || (g.mode === "dark" && (g.flag_revealed?.bot || g.flag_revealed?.human))),
        );
      }
      return false;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      const tick = (now) => {
        const room = host.getRoom?.();
        const t = room?.game_type;
        if (!shouldAnimateActive()) {
          rafId = 0;
          redrawActiveCanvas();
          return;
        }
        if (t === "jungle_chess") drawJungleCanvas(now);
        else if (t === "dark_xiangqi") drawDarkXiangqiCanvas(now);
        else if (t === "luzhanqi") drawLuzhanqiCanvas(now);
        rafId = window.requestAnimationFrame(tick);
      };
      rafId = window.requestAnimationFrame(tick);
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      clearResignArm();
      detachGlobalListeners();
    }

    function redrawActiveCanvas() {
      const room = host.getRoom?.();
      if (!room?.game) return;
      const now = performance.now();
      if (room.game_type === "jungle_chess") drawJungleCanvas(now);
      else if (room.game_type === "dark_xiangqi") drawDarkXiangqiCanvas(now);
      else if (room.game_type === "luzhanqi") drawLuzhanqiCanvas(now);
      if (shouldAnimateActive()) ensureRaf();
    }

    function resetLocalState() {
      stopAllEffects();
      detachGlobalListeners();
      celebratedKey = "";
      rulesOpen = false;
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });

      jcSelected = null;
      jcHover = null;
      jcMoveSig = "";

      dxqSelected = null;
      dxqHover = null;
      dxqMoveSig = "";

      lzSelected = null;
      lzHover = null;
      lzSwapMode = false;
      lzMoveSig = "";

      shell = null;
    }

    function render() {
      const room = host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_BOARD1_GAMES.includes(t)) {
        stopAllEffects();
        detachGlobalListeners();
        if (stage && stage.dataset.v20Owner === "v20_board1") {
          stage.replaceChildren();
          delete stage.dataset.v20Owner;
          delete stage.dataset.v20Game;
          shell = null;
        }
        return;
      }

      if (!stage) return;
      stage.hidden = false;
      attachGlobalListeners();
      const sh = ensureShell(stage, t);

      if (t === "jungle_chess") renderJungleChess(sh, room);
      else if (t === "dark_xiangqi") renderDarkXiangqi(sh, room);
      else if (t === "luzhanqi") renderLuzhanqi(sh, room);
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

  window.GameCompanionV20_BOARD1 = {
    createModule,
    create: createModule,
  };
})();
