(() => {
  "use strict";

  /* ==========================================================================
     星光游戏台 v0.15.0 — Module B (Board, Tile, Courtroom & TRPG Multiplayer)
     1. blokus          (星界拼砖)     — 14×14 / 20×20 Crystal Polyomino Canvas + Live Ghost
     2. carcassonne     (星界卡卡颂)   — Auto-Framing Starlight Atlas + Pulsing Slots + Meeples
     3. starlight_court (星穹荒诞法庭) — Brass Courtroom Docket + Anonymous Jury + Judge Gavel
     4. mini_trpg       (10回合微跑团) — 4 Scenarios × 4 Classes + Animated Canvas D20 + DM Story
     Strict CSP: Pure DOM createElement/textContent, zero external assets, 60fps safe
     ========================================================================== */

  const V15_B_GAMES = [
    "blokus",
    "carcassonne",
    "starlight_court",
    "mini_trpg",
  ];

  const GAME_META = {
    blokus: {
      title: "星界拼砖",
      kicker: "CONSTELLATION LIX · BLOKUS STELLAR",
      subtitle: "晶格版图 · 21 块星砖角对角扩张博弈",
      desc: "2 人 14×14 / 3–4 人 20×20 星界棋盘，每人手握 21 块标准多格星砖。首步占角，后续必须与己方星砖对角相接且禁正交共边，拼格最多者称王！",
      min: 2,
      max: 4,
      def: 4,
      counts: [2, 3, 4],
    },
    carcassonne: {
      title: "星界卡卡颂",
      kicker: "CONSTELLATION LX · CARCASSONNE ATLAS",
      subtitle: "动态星图 · 拼合星城星路与米宝争锋",
      desc: "轮流抽取 36 块星城、星路与星院瓦片旋转拼合，派遣星灵米宝抢占领地。每当星城、星路或星院完整封闭即可立即计分并回收米宝！",
      min: 2,
      max: 4,
      def: 4,
      counts: [2, 3, 4],
    },
    starlight_court: {
      title: "星穹荒诞法庭",
      kicker: "CONSTELLATION LXI · CURIA ABSURDA",
      subtitle: "黄铜法槌 · 24 桩离谱奇案辩论与匿名陪审",
      desc: "全员围绕荒诞案情与奇葩证物呈交 140 字内爆笑辩词，匿名洗牌后陪审投票，再由大法官落槌锐评并颁出 MVP 额外加分，三案决出星穹第一大状！",
      min: 3,
      max: 6,
      def: 4,
      counts: [3, 4, 5, 6],
    },
    mini_trpg: {
      title: "10回合微跑团",
      kicker: "CONSTELLATION LXII · CHRONICA D20",
      subtitle: "命运二十面骰 · 四部原创微剧本合作冒险",
      desc: "1–4 人结成星穹冒险小队，任选 4 部 10 回合原创剧本与 4 大职业，结合战术选项或脑洞自由行动掷下真实 D20 检定，合力攻克终章首领！",
      min: 1,
      max: 4,
      def: 3,
      counts: [1, 2, 3, 4],
    },
  };

  const SEAT_PALETTE_DARK = {
    cyan: { fill: "#38bdf8", deep: "#0369a1", hi: "#bae6fd", glow: "rgba(56, 189, 248, 0.55)", stroke: "#7dd3fc" },
    amber: { fill: "#f5b942", deep: "#b45309", hi: "#fef08a", glow: "rgba(245, 185, 66, 0.55)", stroke: "#fde68a" },
    rose: { fill: "#f43f5e", deep: "#9f1239", hi: "#fecdd3", glow: "rgba(244, 63, 94, 0.55)", stroke: "#fda4af" },
    emerald: { fill: "#34d399", deep: "#047857", hi: "#a7f3d0", glow: "rgba(52, 211, 153, 0.55)", stroke: "#6ee7b7" },
  };

  const SEAT_PALETTE_LIGHT = {
    cyan: { fill: "#0284c7", deep: "#075985", hi: "#7dd3fc", glow: "rgba(2, 132, 199, 0.35)", stroke: "#0369a1" },
    amber: { fill: "#d97706", deep: "#92400e", hi: "#fde68a", glow: "rgba(217, 119, 6, 0.35)", stroke: "#b45309" },
    rose: { fill: "#e11d48", deep: "#881337", hi: "#fda4af", glow: "rgba(225, 29, 72, 0.35)", stroke: "#be123c" },
    emerald: { fill: "#059669", deep: "#065f46", hi: "#6ee7b7", glow: "rgba(5, 150, 105, 0.35)", stroke: "#047857" },
  };

  const COLOR_ORDER = ["cyan", "amber", "rose", "emerald"];

  const ZONE_LABELS = {
    N: "北边 (N)",
    E: "东边 (E)",
    S: "南边 (S)",
    W: "西边 (W)",
    C: "中心 (C)",
  };

  const FEATURE_LABELS = {
    city: "星城",
    road: "星路",
    cloister: "星院",
    field: "星原",
    crossroad: "星岔",
  };

  const TRPG_LOBBY_SCENARIOS = [
    { id: "", title: "随机剧本", tag: "惊喜开团" },
    { id: "ghost_frigate", title: "星海幽灵船", tag: "太空悬疑" },
    { id: "clockwork_spire", title: "秘法钟楼谜案", tag: "蒸汽奇幻" },
    { id: "neon_heist", title: "霓虹星港潜入", tag: "赛博潜行" },
    { id: "mist_whisper", title: "雾都古神低语", tag: "神秘克系" },
  ];

  const TRPG_CLASS_ICONS = {
    bow: "🏹",
    book: "📖",
    chip: "⚙",
    harp: "♪",
  };

  const STAT_KEYS = ["might", "arcana", "agility", "wit"];
  const STAT_SHORT = { might: "武", arcana: "奥", agility: "敏", wit: "智" };
  const STAT_FULL = { might: "武勇", arcana: "奥秘", agility: "身手", wit: "机智" };

  /* ---------- Pure DOM & Geometry Helpers ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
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

  function prepCanvas(canvas, logicalW, logicalH) {
    if (!canvas) return null;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const targetW = Math.round(logicalW * dpr);
    const targetH = Math.round(logicalH * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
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

  function seatPalette(color, isLight) {
    const map = isLight ? SEAT_PALETTE_LIGHT : SEAT_PALETTE_DARK;
    return map[color] || map.cyan;
  }

  function isTypingTarget(target) {
    if (!target) return false;
    const tag = String(target.tagName || "").toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || Boolean(target.isContentEditable);
  }

  /* ---------- Blokus Geometry & Client Legality Mirror ---------- */

  function blokusTransformCells(cells, rotation = 0, flip = false) {
    if (!Array.isArray(cells) || !cells.length) return [[0, 0]];
    const rot = ((Number(rotation) || 0) % 4 + 4) % 4;
    const pts = cells.map(([r, c]) => {
      let x = Number(r) || 0;
      let y = flip ? -(Number(c) || 0) : (Number(c) || 0);
      for (let i = 0; i < rot; i += 1) {
        const nx = y;
        const ny = -x;
        x = nx;
        y = ny;
      }
      return [x, y];
    });
    const minR = Math.min(...pts.map((p) => p[0]));
    const minC = Math.min(...pts.map((p) => p[1]));
    return pts
      .map(([r, c]) => [r - minR, c - minC])
      .sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]));
  }

  function buildMiniPieceGrid(cells, color, isLarge = false) {
    const maxR = cells.reduce((m, p) => Math.max(m, p[0]), 0);
    const maxC = cells.reduce((m, p) => Math.max(m, p[1]), 0);
    const cols = clamp(maxC + 1, 1, 5);
    const rows = clamp(maxR + 1, 1, 5);
    const set = new Set(cells.map(([r, c]) => `${r},${c}`));
    const wrap = el("div", `blk-mini-shape${isLarge ? " is-lg" : ""} is-cols-${cols}`);
    for (let r = 0; r < rows; r += 1) {
      for (let c = 0; c < cols; c += 1) {
        const filled = set.has(`${r},${c}`);
        wrap.append(el("span", `blk-mini-cell ${filled ? `is-${color}` : "is-empty"}`));
      }
    }
    return wrap;
  }

  function validateBlokusPlacement(g, seat, pieceSpec, rotation, flip, row, col) {
    if (!g || !seat || !pieceSpec) return { valid: false, reason: "请先选择一块星砖", cells: [] };
    const n = Number(g.board_size || 20);
    const board = Array.isArray(g.board) ? g.board : [];
    const rel = blokusTransformCells(pieceSpec.cells, rotation, flip);
    const abs = [];
    for (let i = 0; i < rel.length; i += 1) {
      const rr = row + rel[i][0];
      const cc = col + rel[i][1];
      if (rr < 0 || rr >= n || cc < 0 || cc >= n) {
        return { valid: false, reason: "拼砖超出星界棋盘边界", cells: abs };
      }
      abs.push([rr, cc]);
    }
    for (let i = 0; i < abs.length; i += 1) {
      const [rr, cc] = abs[i];
      if ((board[rr]?.[cc] ?? -1) !== -1) {
        return { valid: false, reason: "落点与已有星砖重叠", cells: abs };
      }
    }
    const sidx = Number(seat.seat_index);
    const isFirstMove = Number(seat.placed_squares || 0) === 0;
    if (isFirstMove) {
      const sc = Array.isArray(seat.start_corner) ? seat.start_corner : [0, 0];
      const hitsCorner = abs.some(([rr, cc]) => rr === sc[0] && cc === sc[1]);
      if (!hitsCorner) {
        return { valid: false, reason: `首块星砖必须覆盖己方起始角落 (${sc[0]}, ${sc[1]})`, cells: abs };
      }
      return { valid: true, reason: `可合法落子于 (${row}, ${col}) · 点击棋盘放置`, cells: abs };
    }

    let touchesDiag = false;
    for (let i = 0; i < abs.length; i += 1) {
      const [rr, cc] = abs[i];
      const ortho = [[rr - 1, cc], [rr + 1, cc], [rr, cc - 1], [rr, cc + 1]];
      for (let j = 0; j < ortho.length; j += 1) {
        const [nr, nc] = ortho[j];
        if (nr >= 0 && nr < n && nc >= 0 && nc < n && board[nr]?.[nc] === sidx) {
          return { valid: false, reason: "不可与己方星砖共享正交边", cells: abs };
        }
      }
      if (!touchesDiag) {
        const diag = [[rr - 1, cc - 1], [rr - 1, cc + 1], [rr + 1, cc - 1], [rr + 1, cc + 1]];
        for (let j = 0; j < diag.length; j += 1) {
          const [nr, nc] = diag[j];
          if (nr >= 0 && nr < n && nc >= 0 && nc < n && board[nr]?.[nc] === sidx) {
            touchesDiag = true;
            break;
          }
        }
      }
    }
    if (!touchesDiag) {
      return { valid: false, reason: "后续拼砖须至少与一块己方星砖对角相接", cells: abs };
    }
    return { valid: true, reason: `合法落点 (${row}, ${col}) · 点击即可落砖！`, cells: abs };
  }

  function computeBlokusFrontier(g, seat) {
    if (!g || !seat) return [];
    const n = Number(g.board_size || 20);
    const board = Array.isArray(g.board) ? g.board : [];
    const sidx = Number(seat.seat_index);
    if (Number(seat.placed_squares || 0) === 0) {
      const sc = Array.isArray(seat.start_corner) ? seat.start_corner : [0, 0];
      return board[sc[0]]?.[sc[1]] === -1 ? [sc] : [];
    }
    const pts = [];
    const seen = new Set();
    for (let r = 0; r < n; r += 1) {
      for (let c = 0; c < n; c += 1) {
        if (board[r]?.[c] !== sidx) continue;
        const diag = [[r - 1, c - 1], [r - 1, c + 1], [r + 1, c - 1], [r + 1, c + 1]];
        for (let k = 0; k < diag.length; k += 1) {
          const [nr, nc] = diag[k];
          if (nr < 0 || nr >= n || nc < 0 || nc >= n) continue;
          if (board[nr]?.[nc] !== -1) continue;
          const key = `${nr},${nc}`;
          if (seen.has(key)) continue;
          const orthoTouch =
            (nr > 0 && board[nr - 1]?.[nc] === sidx) ||
            (nr + 1 < n && board[nr + 1]?.[nc] === sidx) ||
            (nc > 0 && board[nr]?.[nc - 1] === sidx) ||
            (nc + 1 < n && board[nr]?.[nc + 1] === sidx);
          if (!orthoTouch) {
            seen.add(key);
            pts.push([nr, nc]);
          }
        }
      }
    }
    return pts;
  }

  /* ---------- Carcassonne Geometry & Tile Painting ---------- */

  function rotateCarcEdges(edges, rotation) {
    const rot = ((Number(rotation) || 0) % 4 + 4) % 4;
    if (!Array.isArray(edges) || edges.length < 4) return ["field", "field", "field", "field"];
    if (rot === 0) return edges.slice(0, 4);
    return [
      edges[(0 - rot + 4) % 4],
      edges[(1 - rot + 4) % 4],
      edges[(2 - rot + 4) % 4],
      edges[(3 - rot + 4) % 4],
    ];
  }

  function zoneCoordOnTile(x, y, size, zone) {
    if (zone === "N") return { x: x + size * 0.5, y: y + size * 0.21 };
    if (zone === "E") return { x: x + size * 0.79, y: y + size * 0.5 };
    if (zone === "S") return { x: x + size * 0.5, y: y + size * 0.79 };
    if (zone === "W") return { x: x + size * 0.21, y: y + size * 0.5 };
    return { x: x + size * 0.5, y: y + size * 0.5 };
  }

  function drawMeepleFigure(ctx, cx, cy, scale, color, isLight) {
    const pal = seatPalette(color, isLight);
    const s = Math.max(6, scale);
    ctx.save();
    ctx.translate(cx, cy);

    // Subtle ground halo
    ctx.fillStyle = isLight ? "rgba(26, 35, 59, 0.24)" : "rgba(0, 0, 0, 0.48)";
    ctx.beginPath();
    ctx.ellipse(0, s * 0.72, s * 0.65, s * 0.24, 0, 0, Math.PI * 2);
    ctx.fill();

    // Classic Meeple silhouette
    ctx.fillStyle = pal.fill;
    ctx.strokeStyle = isLight ? "#1a233b" : "#fff8eb";
    ctx.lineWidth = Math.max(1.2, s * 0.14);
    ctx.lineJoin = "round";

    ctx.beginPath();
    // Head & torso/arms/legs path
    ctx.moveTo(0, -s * 0.30);
    ctx.lineTo(s * 0.76, -s * 0.14);
    ctx.lineTo(s * 0.76, s * 0.12);
    ctx.lineTo(s * 0.36, s * 0.14);
    ctx.lineTo(s * 0.58, s * 0.72);
    ctx.lineTo(s * 0.16, s * 0.72);
    ctx.lineTo(0, s * 0.36);
    ctx.lineTo(-s * 0.16, s * 0.72);
    ctx.lineTo(-s * 0.58, s * 0.72);
    ctx.lineTo(-s * 0.36, s * 0.14);
    ctx.lineTo(-s * 0.76, s * 0.12);
    ctx.lineTo(-s * 0.76, -s * 0.14);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Rounded head
    ctx.beginPath();
    ctx.arc(0, -s * 0.54, s * 0.32, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Specular star glint on chest
    ctx.fillStyle = pal.hi;
    ctx.beginPath();
    ctx.arc(0, 0, s * 0.14, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  function drawCarcassonneTile(ctx, tile, x, y, size, isLight, opts = {}) {
    const edges = Array.isArray(opts.edgesOverride) ? opts.edgesOverride : (tile.edges || ["field", "field", "field", "field"]);
    const cx = x + size / 2;
    const cy = y + size / 2;
    const half = size / 2;

    ctx.save();
    if (opts.alpha !== undefined) ctx.globalAlpha = opts.alpha;

    // Clip to crisp tile square
    roundRectPath(ctx, x + 0.5, y + 0.5, size - 1, size - 1, Math.max(2, size * 0.05));
    ctx.clip();

    // 1. Starlight Meadow Base (Field)
    const fieldGrad = ctx.createLinearGradient(x, y, x + size, y + size);
    if (isLight) {
      fieldGrad.addColorStop(0, "#d7e3c8");
      fieldGrad.addColorStop(1, "#bed1ab");
    } else {
      fieldGrad.addColorStop(0, "#122938");
      fieldGrad.addColorStop(1, "#0d1f2d");
    }
    ctx.fillStyle = fieldGrad;
    ctx.fillRect(x, y, size, size);

    // Subtle botanical / starlight speckles
    ctx.fillStyle = isLight ? "rgba(63, 98, 52, 0.14)" : "rgba(245, 216, 150, 0.12)";
    const seed = (tile.x || 0) * 31 + (tile.y || 0) * 17 + (tile.rotation || 0) * 7;
    for (let i = 0; i < 6; i += 1) {
      const fx = x + ((Math.abs(seed * 13 + i * 37) % 80) + 10) * size * 0.01;
      const fy = y + ((Math.abs(seed * 29 + i * 53) % 80) + 10) * size * 0.01;
      ctx.beginPath();
      ctx.arc(fx, fy, Math.max(0.8, size * 0.014), 0, Math.PI * 2);
      ctx.fill();
    }

    // Helper coordinates for N, E, S, W edge endpoints & midpoints
    const edgeCorners = [
      [{ x: x, y: y }, { x: x + size, y: y }], // N
      [{ x: x + size, y: y }, { x: x + size, y: y + size }], // E
      [{ x: x + size, y: y + size }, { x: x, y: y + size }], // S
      [{ x: x, y: y + size }, { x: x, y: y }], // W
    ];
    const edgeMids = [
      { x: cx, y: y }, // N
      { x: x + size, y: cy }, // E
      { x: cx, y: y + size }, // S
      { x: x, y: cy }, // W
    ];

    // 2. Starlight Walled Cities
    const cityDirs = [];
    for (let d = 0; d < 4; d += 1) {
      if (edges[d] === "city") cityDirs.push(d);
    }

    const cityFill = ctx.createLinearGradient(x, y, x + size, y + size);
    if (isLight) {
      cityFill.addColorStop(0, "#d9a95c");
      cityFill.addColorStop(0.55, "#b88235");
      cityFill.addColorStop(1, "#8e5f1e");
    } else {
      cityFill.addColorStop(0, "#a87932");
      cityFill.addColorStop(0.5, "#7d5520");
      cityFill.addColorStop(1, "#553815");
    }
    const wallStroke = isLight ? "#5e3d10" : "#f7dfa6";
    const wallW = Math.max(1.6, size * 0.042);

    const drawCapCity = (dir) => {
      const [p1, p2] = edgeCorners[dir];
      const mid = edgeMids[dir];
      const vx = cx - mid.x;
      const vy = cy - mid.y;
      const cpx = mid.x + vx * 0.68;
      const cpy = mid.y + vy * 0.68;
      ctx.fillStyle = cityFill;
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.quadraticCurveTo(cpx, cpy, p2.x, p2.y);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = wallStroke;
      ctx.lineWidth = wallW;
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.quadraticCurveTo(cpx, cpy, p2.x, p2.y);
      ctx.stroke();
    };

    if (cityDirs.length === 4) {
      ctx.fillStyle = cityFill;
      ctx.fillRect(x, y, size, size);
      // Inner brass citadel dome
      ctx.strokeStyle = wallStroke;
      ctx.lineWidth = Math.max(1.2, size * 0.025);
      ctx.strokeRect(x + size * 0.14, y + size * 0.14, size * 0.72, size * 0.72);
    } else if (cityDirs.length === 3) {
      const openDir = [0, 1, 2, 3].find((d) => !cityDirs.includes(d));
      const [p1, p2] = edgeCorners[openDir];
      const mid = edgeMids[openDir];
      const cpx = mid.x + (cx - mid.x) * 0.56;
      const cpy = mid.y + (cy - mid.y) * 0.56;
      ctx.fillStyle = cityFill;
      ctx.fillRect(x, y, size, size);
      // Carve out concave meadow bay on open side
      ctx.fillStyle = fieldGrad;
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.quadraticCurveTo(cpx, cpy, p2.x, p2.y);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = wallStroke;
      ctx.lineWidth = wallW;
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.quadraticCurveTo(cpx, cpy, p2.x, p2.y);
      ctx.stroke();
    } else if (cityDirs.length === 2 && tile.city_connected !== false) {
      const [d1, d2] = cityDirs;
      if ((d1 + 2) % 4 === d2) {
        // Opposite corridor city
        ctx.fillStyle = cityFill;
        ctx.beginPath();
        if (d1 === 0 || d1 === 2) {
          // N-S corridor
          ctx.moveTo(x, y);
          ctx.lineTo(x + size, y);
          ctx.quadraticCurveTo(x + size * 0.74, cy, x + size, y + size);
          ctx.lineTo(x, y + size);
          ctx.quadraticCurveTo(x + size * 0.26, cy, x, y);
        } else {
          // E-W corridor
          ctx.moveTo(x, y);
          ctx.quadraticCurveTo(cx, y + size * 0.26, x + size, y);
          ctx.lineTo(x + size, y + size);
          ctx.quadraticCurveTo(cx, y + size * 0.74, x, y + size);
        }
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = wallStroke;
        ctx.lineWidth = wallW;
        ctx.stroke();
      } else {
        // Adjacent corner city
        const isPair = (a, b) => (d1 === a && d2 === b) || (d1 === b && d2 === a);
        let cornerX = x;
        let cornerY = y;
        let a1 = { x: x, y: y };
        let a2 = { x: x, y: y };
        if (isPair(0, 1)) {
          cornerX = x + size; cornerY = y;
          a1 = { x: x, y: y }; a2 = { x: x + size, y: y + size };
        } else if (isPair(1, 2)) {
          cornerX = x + size; cornerY = y + size;
          a1 = { x: x + size, y: y }; a2 = { x: x, y: y + size };
        } else if (isPair(2, 3)) {
          cornerX = x; cornerY = y + size;
          a1 = { x: x + size, y: y + size }; a2 = { x: x, y: y };
        } else {
          cornerX = x; cornerY = y;
          a1 = { x: x, y: y + size }; a2 = { x: x + size, y: y };
        }
        ctx.fillStyle = cityFill;
        ctx.beginPath();
        ctx.moveTo(cornerX, cornerY);
        ctx.lineTo(a1.x, a1.y);
        ctx.quadraticCurveTo(cx, cy, a2.x, a2.y);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = wallStroke;
        ctx.lineWidth = wallW;
        ctx.beginPath();
        ctx.moveTo(a1.x, a1.y);
        ctx.quadraticCurveTo(cx, cy, a2.x, a2.y);
        ctx.stroke();
      }
    } else {
      cityDirs.forEach(drawCapCity);
    }

    // Heraldic Star Shield emblem if tile.shield
    if (tile.shield && cityDirs.length > 0) {
      let sx = cx;
      let sy = cy;
      if (cityDirs.length === 2 && (cityDirs[0] + 2) % 4 !== cityDirs[1]) {
        const sumX = cityDirs.reduce((acc, d) => acc + edgeMids[d].x, 0) / 2;
        const sumY = cityDirs.reduce((acc, d) => acc + edgeMids[d].y, 0) / 2;
        sx = (sumX + cx) * 0.52;
        sy = (sumY + cy) * 0.52;
      } else if (cityDirs.length === 1) {
        sx = (edgeMids[cityDirs[0]].x * 0.72 + cx * 0.28);
        sy = (edgeMids[cityDirs[0]].y * 0.72 + cy * 0.28);
      }
      const sr = Math.max(4.5, size * 0.11);
      ctx.fillStyle = "#2563eb";
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = Math.max(1.2, size * 0.025);
      ctx.beginPath();
      ctx.moveTo(sx, sy - sr);
      ctx.lineTo(sx + sr * 0.85, sy - sr * 0.35);
      ctx.lineTo(sx + sr * 0.65, sy + sr * 0.55);
      ctx.lineTo(sx, sy + sr);
      ctx.lineTo(sx - sr * 0.65, sy + sr * 0.55);
      ctx.lineTo(sx - sr * 0.85, sy - sr * 0.35);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }

    // 3. Starlight Roads
    const roadDirs = [];
    for (let d = 0; d < 4; d += 1) {
      if (edges[d] === "road") roadDirs.push(d);
    }
    if (roadDirs.length > 0) {
      const roadOuterW = Math.max(5, size * 0.17);
      const roadInnerW = Math.max(2.6, size * 0.095);
      const curbColor = isLight ? "#7a684a" : "#324364";
      const laneColor = isLight ? "#f8f2e4" : "#e8d5a8";

      const strokeRoads = (color, width) => {
        ctx.strokeStyle = color;
        ctx.lineWidth = width;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        if (roadDirs.length === 2 && tile.road_connected !== false && tile.center !== "crossroad" && tile.center !== "cloister") {
          const m1 = edgeMids[roadDirs[0]];
          const m2 = edgeMids[roadDirs[1]];
          ctx.beginPath();
          ctx.moveTo(m1.x, m1.y);
          ctx.quadraticCurveTo(cx, cy, m2.x, m2.y);
          ctx.stroke();
        } else {
          roadDirs.forEach((d) => {
            const m = edgeMids[d];
            ctx.beginPath();
            ctx.moveTo(m.x, m.y);
            ctx.lineTo(cx, cy);
            ctx.stroke();
          });
        }
      };

      strokeRoads(curbColor, roadOuterW);
      strokeRoads(laneColor, roadInnerW);

      if (tile.center === "crossroad" || roadDirs.length >= 3) {
        ctx.fillStyle = isLight ? "#b68a3d" : "#cfa962";
        ctx.strokeStyle = isLight ? "#5e3d10" : "#0b1123";
        ctx.lineWidth = Math.max(1.2, size * 0.024);
        ctx.beginPath();
        ctx.arc(cx, cy, Math.max(4, size * 0.11), 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    }

    // 4. Starlight Cloister Dome
    if (tile.center === "cloister") {
      const dr = Math.max(7, size * 0.22);
      // Courtyard
      ctx.fillStyle = isLight ? "rgba(139, 92, 246, 0.20)" : "rgba(167, 139, 250, 0.24)";
      ctx.beginPath();
      ctx.arc(cx, cy, dr * 1.28, 0, Math.PI * 2);
      ctx.fill();
      // Dome base
      const domeGrad = ctx.createRadialGradient(cx - dr * 0.25, cy - dr * 0.25, dr * 0.1, cx, cy, dr);
      domeGrad.addColorStop(0, "#f5d896");
      domeGrad.addColorStop(0.55, "#8b5cf6");
      domeGrad.addColorStop(1, "#4c1d95");
      ctx.fillStyle = domeGrad;
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = Math.max(1.4, size * 0.032);
      ctx.beginPath();
      ctx.arc(cx, cy, dr, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Brass spire star
      ctx.fillStyle = "#fff8eb";
      ctx.beginPath();
      ctx.arc(cx, cy, dr * 0.26, 0, Math.PI * 2);
      ctx.fill();
    }

    // 5. Crisp Tile Outer Engraved Rim
    ctx.strokeStyle = opts.highlight
      ? "#f7dfa6"
      : (isLight ? "rgba(92, 72, 38, 0.42)" : "rgba(207, 169, 98, 0.34)");
    ctx.lineWidth = opts.highlight ? Math.max(2.4, size * 0.05) : 1;
    ctx.strokeRect(x + 0.5, y + 0.5, size - 1, size - 1);

    ctx.restore();

    // 6. Meeple Figure on top (unclipped slightly for crisp silhouette)
    if (tile.meeple && tile.meeple.zone) {
      const mp = zoneCoordOnTile(x, y, size, tile.meeple.zone);
      drawMeepleFigure(ctx, mp.x, mp.y, size * 0.16, tile.meeple.color || "cyan", isLight);
    }

    // Optional compass guide letters (for preview card)
    if (opts.showCompass && half > 30) {
      ctx.save();
      ctx.font = '800 10px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const badges = [
        { lbl: "N", px: cx, py: y + 10 },
        { lbl: "E", px: x + size - 10, py: cy },
        { lbl: "S", px: cx, py: y + size - 10 },
        { lbl: "W", px: x + 10, py: cy },
      ];
      badges.forEach((b) => {
        ctx.fillStyle = isLight ? "rgba(255, 252, 245, 0.84)" : "rgba(7, 11, 24, 0.78)";
        ctx.beginPath();
        ctx.arc(b.px, b.py, 8, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = isLight ? "#7e5918" : "#f7dfa6";
        ctx.fillText(b.lbl, b.px, b.py + 0.5);
      });
      ctx.restore();
    }
  }

  /* ==========================================================================
     Module Factory
     ========================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let celebratedKey = "";
    let activeKeyHandler = null;
    const activeTimers = new Set();

    // Persistent stage shell inside #v15Stage
    let shell = null;

    // Lobby options per game
    const lobbyOpts = {
      blokus: { fill_ai: true, target_players: 4 },
      carcassonne: { fill_ai: true, target_players: 4 },
      starlight_court: { fill_ai: true, target_players: 4 },
      mini_trpg: { fill_ai: true, target_players: 3, scenario_id: "" },
    };

    // Render diff keys to prevent 1s-poll flicker
    const renderKeys = {
      blokus: "",
      carcassonne: "",
      starlight_court: "",
      mini_trpg: "",
    };

    // --- 1. Blokus Local State ---
    let blSeqSig = "";
    let blSelectedPiece = "";
    let blRotation = 0;
    let blFlip = false;
    let blHoverAnchor = null; // { row, col }
    let blPinnedAnchor = null; // { row, col } (e.g. hint or touch tap)
    let blBoardGeom = { pad: 24, cellSize: 25, n: 20 };

    // --- 2. Carcassonne Local State ---
    let carcSeqSig = "";
    let carcRotation = 0;
    let carcZoom = 1.0;
    let carcHoveredSlot = null; // { x, y }
    let carcView = { minX: -1, minY: -1, tileSize: 80, originX: 0, originY: 0 };

    // --- 3. Starlight Court Local State ---
    let scRoundSig = "";
    let scArgDraft = "";

    // --- 4. Mini-TRPG Local State ---
    let trpgRoundSig = "";
    let trpgActionDraft = "";
    let trpgSelectedStat = "";
    let trpgSelectedItem = "";
    let trpgHealTarget = "";
    let trpgAnimKey = "";
    let trpgAnimStart = 0;

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function getTheme() {
      return typeof host?.getTheme === "function" ? host.getTheme() : "dark";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function getStartPayload(gameType) {
      if (!V15_B_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      if (gameType === "mini_trpg" && !opts.scenario_id) {
        delete opts.scenario_id;
      }
      return {
        ...opts,
        options: opts,
      };
    }

    /* ---------- Key & Timer & RAF Lifecycle ---------- */

    function detachKeyListener() {
      if (activeKeyHandler) {
        window.removeEventListener("keydown", activeKeyHandler);
        activeKeyHandler = null;
      }
    }

    function attachKeyListener(fn) {
      detachKeyListener();
      activeKeyHandler = fn;
      window.addEventListener("keydown", fn);
    }

    function clearTimers() {
      activeTimers.forEach((id) => window.clearTimeout(id));
      activeTimers.clear();
    }

    function shouldAnimateActive() {
      if (isLite()) return false;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!room || !g || !shell) return false;
      if (room.game_type === "carcassonne" && g.phase === "place_tile" && g.can_act && !g.finished) {
        return true;
      }
      if (room.game_type === "mini_trpg" && (g.phase === "resolution" || g.phase === "finished") && g.last_resolution) {
        const elapsed = performance.now() - trpgAnimStart;
        return elapsed < 1900;
      }
      return false;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      const tick = (now) => {
        const room = host.getRoom?.();
        const t = room?.game_type;
        if (!room || !room.game || !shell) {
          rafId = 0;
          return;
        }
        if (t === "carcassonne") {
          drawCarcassonneMap(room.game, now);
        } else if (t === "mini_trpg") {
          drawTrpgD20Canvas(room.game, now);
        }
        if (!shouldAnimateActive()) {
          rafId = 0;
          return;
        }
        rafId = window.requestAnimationFrame(tick);
      };
      rafId = window.requestAnimationFrame(tick);
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      clearTimers();
      detachKeyListener();
      blHoverAnchor = null;
      carcHoveredSlot = null;
    }

    /* ---------- Network Helpers ---------- */

    async function sendAction(action, payload = {}, errPrefix = "操作失败") {
      if (busy) return null;
      const token = host.getVisitorToken?.();
      if (!token) {
        host.showToast?.("尚未获取访客身份，请稍候重试");
        return null;
      }
      busy = true;
      const activeType = host.getRoom?.()?.game_type;
      if (activeType) invalidate(activeType);
      render();
      try {
        const data = await host.request("POST", "v15/action", {
          visitor_token: token,
          action,
          ...payload,
        });
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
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

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.seq || 0}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      const winners = Array.isArray(g.winner_seat_ids) ? g.winner_seat_ids : [];
      const won = Boolean(
        g.winner === "party" ||
        (g.viewer_seat_id && winners.includes(g.viewer_seat_id)) ||
        (g.viewer_seat_id && g.winner === g.viewer_seat_id),
      );
      if (won) {
        host.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    /* ---------- Persistent Stage Shell Builder (#v15Stage) ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v15Owner === "v15b" &&
        stage.dataset.v15Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v15Owner = "v15b";
      stage.dataset.v15Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v15b-root v15b-game-${gameType}`);

      const header = el("header", "v15b-header");
      const headerCopy = el("div", "v15b-header-copy");
      headerCopy.append(
        el("span", "v15b-kicker", meta.kicker),
        el("h2", "v15b-title", meta.title),
        el("span", "v15b-subtitle", meta.subtitle),
      );
      const headerPills = el("div", "v15b-pills");
      header.append(headerCopy, headerPills);

      const lobby = el("section", "v15b-lobby");
      const playWrap = el("div", "v15b-play-wrap");

      const finishBanner = el("div", "v15b-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v15b-summary-bar");
      const summaryText = el("span", "v15b-summary-text");
      summaryBar.append(summaryText);

      const body = el("div", "v15b-body");

      const eventsWrap = el("footer", "v15b-events");
      eventsWrap.append(el("div", "v15b-events-head", "对局纪要 · CHRONICLE"));
      const eventsList = el("div", "v15b-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, lobby, playWrap);
      stage.append(root);

      const refs = {};

      if (gameType === "blokus") {
        refs.seatsGrid = el("div", "blk-seats-grid");
        refs.arena = el("div", "blk-arena");

        refs.canvasCard = el("div", "blk-canvas-card");
        refs.boardCanvas = el("canvas", "blk-board-canvas");
        refs.boardCanvas.width = 560;
        refs.boardCanvas.height = 560;
        refs.hoverStatus = el("div", "blk-hover-status", "移动鼠标或点击星界棋盘预览落砖位置");
        refs.canvasCard.append(refs.boardCanvas, refs.hoverStatus);

        refs.sideCol = el("div", "blk-side-col");
        refs.controlsBox = el("div", "v15b-card-box is-highlight");
        refs.trayBox = el("div", "v15b-card-box");
        refs.sideCol.append(refs.controlsBox, refs.trayBox);

        refs.arena.append(refs.canvasCard, refs.sideCol);
        body.append(refs.seatsGrid, refs.arena);

        bindBlokusPersistentEvents(refs);
      } else if (gameType === "carcassonne") {
        refs.seatsGrid = el("div", "carc-seats-grid");
        refs.arena = el("div", "carc-arena");

        refs.mapCard = el("div", "carc-map-card");
        refs.mapToolbar = el("div", "carc-map-toolbar");
        refs.mapMeta = el("span", "v15b-sec-meta", "点击发光星槽拼放瓦片");
        refs.zoomGroup = el("div", "v15b-seg");
        refs.zoomOutBtn = el("button", "v15b-btn v15b-btn-xs", "－");
        refs.zoomOutBtn.type = "button";
        refs.zoomResetBtn = el("button", "v15b-btn v15b-btn-xs", "自动居中");
        refs.zoomResetBtn.type = "button";
        refs.zoomInBtn = el("button", "v15b-btn v15b-btn-xs", "＋");
        refs.zoomInBtn.type = "button";
        refs.zoomGroup.append(refs.zoomOutBtn, refs.zoomResetBtn, refs.zoomInBtn);
        refs.mapToolbar.append(refs.mapMeta, refs.zoomGroup);

        refs.mapCanvas = el("canvas", "carc-map-canvas");
        refs.mapCanvas.width = 600;
        refs.mapCanvas.height = 460;
        refs.mapLegend = el("div", "carc-legend-row");
        refs.mapLegend.append(
          el("span", "", "✦ 金框槽位：当前角度可直接点击拼放"),
          el("span", "", "↻ 银框槽位：点击自动旋转对齐角度"),
        );
        refs.mapCard.append(refs.mapToolbar, refs.mapCanvas, refs.mapLegend);

        refs.sideCol = el("div", "carc-side-col");
        refs.tileCard = el("div", "carc-tile-preview-card");
        refs.previewCanvas = el("canvas", "carc-preview-canvas");
        refs.previewCanvas.width = 144;
        refs.previewCanvas.height = 144;
        refs.tileInfoWrap = el("div", "v15b-row-wrap");
        refs.tileCard.append(refs.previewCanvas, refs.tileInfoWrap);

        refs.meepleBox = el("div", "v15b-card-box is-highlight");
        refs.meepleBox.hidden = true;
        refs.sideCol.append(refs.tileCard, refs.meepleBox);

        refs.arena.append(refs.mapCard, refs.sideCol);
        body.append(refs.seatsGrid, refs.arena);

        bindCarcassonnePersistentEvents(refs);
      } else if (gameType === "starlight_court") {
        refs.caseScroll = el("section", "sc-case-scroll");
        refs.rosterStrip = el("div", "sc-roster-strip");
        refs.progressBox = el("div", "v15b-card-box");

        // Persistent Argument Composer (survives 1s polling uninterrupted!)
        refs.composerBox = el("div", "v15b-card-box is-highlight");
        refs.composerBox.hidden = true;
        const compHead = el("div", "v15b-sec-head");
        compHead.append(
          el("h3", "v15b-sec-title", "⚖ 呈交你的荒诞法庭辩词"),
          el("span", "v15b-sec-meta", "结合证物 A / B 强行甩锅或一本正经胡说八道"),
        );
        refs.argInput = el("textarea", "v15b-textarea");
        refs.argInput.maxLength = 140;
        refs.argInput.rows = 3;
        refs.argInput.placeholder = "法官大人请听我狡辩……（最多 140 字，Ctrl+Enter 快速呈交）";
        const compFoot = el("div", "sc-composer-footer");
        refs.argCounter = el("span", "sc-char-count", "0 / 140");
        refs.argSubmitBtn = el("button", "v15b-btn v15b-btn-primary", "呈交法庭辩词");
        refs.argSubmitBtn.type = "button";
        compFoot.append(refs.argCounter, refs.argSubmitBtn);
        refs.composerBox.append(compHead, refs.argInput, compFoot);

        refs.sealedBox = el("div", "sc-my-sealed");
        refs.sealedBox.hidden = true;

        refs.verdictBox = el("section", "sc-verdict-banner");
        refs.verdictBox.hidden = true;

        refs.argsWrap = el("div", "v15b-card-box");
        refs.argsWrap.hidden = true;

        refs.historyBox = el("div", "v15b-card-box");
        refs.historyBox.hidden = true;

        body.append(
          refs.caseScroll,
          refs.rosterStrip,
          refs.progressBox,
          refs.composerBox,
          refs.sealedBox,
          refs.verdictBox,
          refs.argsWrap,
          refs.historyBox,
        );

        bindCourtPersistentEvents(refs);
      } else if (gameType === "mini_trpg") {
        refs.campaignHead = el("section", "trpg-campaign-head");
        refs.partyGrid = el("div", "trpg-party-grid");

        // Phase 1: pick_class
        refs.pickWrap = el("div", "v15b-body");
        refs.pickWrap.hidden = true;
        refs.scenarioBox = el("div", "v15b-card-box is-highlight");
        refs.classBox = el("div", "v15b-card-box");
        refs.pickWrap.append(refs.scenarioBox, refs.classBox);

        // Phase 2: scene
        refs.sceneWrap = el("div", "v15b-body");
        refs.sceneWrap.hidden = true;
        refs.sceneStoryBox = el("div", "trpg-scene-box");
        refs.itemBarBox = el("div", "v15b-card-box");
        refs.choicesBox = el("div", "v15b-card-box");

        // Persistent Custom Free-Text Action Composer (survives 1s polling!)
        refs.customActBox = el("div", "v15b-card-box is-highlight");
        const caHead = el("div", "v15b-sec-head");
        caHead.append(
          el("h3", "v15b-sec-title", "✦ 自由行动宣言（自定义脑洞检定）"),
          el("span", "v15b-sec-meta", "可选定检定属性，或留空交由系统按动词智能判定"),
        );
        refs.statPickerRow = el("div", "v15b-row-wrap");
        refs.customInput = el("textarea", "v15b-textarea");
        refs.customInput.maxLength = 140;
        refs.customInput.rows = 2;
        refs.customInput.placeholder = "描述你的临场奇招（如：借吊灯绳索荡到首领背后斩断供能管）…";
        const caFoot = el("div", "sc-composer-footer");
        refs.customCounter = el("span", "sc-char-count", "0 / 140");
        refs.customSubmitBtn = el("button", "v15b-btn v15b-btn-primary", "宣言自由行动 · 掷 D20");
        refs.customSubmitBtn.type = "button";
        caFoot.append(refs.customCounter, refs.customSubmitBtn);
        refs.customActBox.append(caHead, refs.statPickerRow, refs.customInput, caFoot);

        refs.actedStatusBox = el("div", "v15b-card-box");
        refs.actedStatusBox.hidden = true;
        refs.sceneWrap.append(
          refs.sceneStoryBox,
          refs.itemBarBox,
          refs.choicesBox,
          refs.customActBox,
          refs.actedStatusBox,
        );

        // Phase 3: resolution (+ D20 Canvas!)
        refs.resWrap = el("div", "v15b-body");
        refs.resWrap.hidden = true;
        refs.d20Frame = el("div", "trpg-d20-frame");
        refs.d20Canvas = el("canvas", "trpg-d20-canvas");
        refs.d20Canvas.width = 620;
        refs.d20Canvas.height = 215;
        refs.d20Hint = el("span", "v15b-sec-meta", "点击二十面骰可重播掷骰星光动画");
        refs.d20Frame.append(refs.d20Canvas, refs.d20Hint);
        refs.dmBox = el("div", "v15b-card-box is-highlight");
        refs.rollsBox = el("div", "trpg-rolls-grid");
        refs.resWrap.append(refs.d20Frame, refs.dmBox, refs.rollsBox);

        refs.chronicleBox = el("div", "v15b-card-box");
        refs.chronicleBox.hidden = true;

        body.append(
          refs.campaignHead,
          refs.partyGrid,
          refs.pickWrap,
          refs.sceneWrap,
          refs.resWrap,
          refs.chronicleBox,
        );

        bindTrpgPersistentEvents(refs);
      }

      shell = {
        gameType,
        root,
        header,
        headerPills,
        lobby,
        playWrap,
        finishBanner,
        summaryText,
        body,
        eventsList,
        refs,
      };
      return shell;
    }

    /* ---------- Shared Lobby & Active Chrome ---------- */

    function lobbyVisitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room.is_player ? 1 : 0}:${room.player_confirmed ? 1 : 0}:${room.admin_room ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    function renderLobby(sh, room, gameType) {
      const meta = GAME_META[gameType];
      const opts = lobbyOpts[gameType];
      const visitors = Array.isArray(room.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);
      const target = clamp(Number(opts.target_players || meta.def), meta.min, meta.max);
      opts.target_players = target;
      const aiCount = opts.fill_ai ? Math.max(0, target - seated.length) : 0;

      sh.headerPills.replaceChildren(
        el("span", "v15b-pill is-gold", `${meta.min}–${meta.max} 人联机`),
        el("span", "v15b-pill", "准备集结"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v15b-lobby-hero");
      hero.append(
        el("div", "v15b-sec-title", `✦ ${meta.title} · 联机集结厅`),
        el("p", "v15b-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      // Seated chips + AI preview
      const seatsBox = el("div", "v15b-card-box");
      const totalPlanned = opts.fill_ai ? Math.max(target, seated.length) : seated.length;
      const countText = opts.fill_ai
        ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${totalPlanned} 人）`
        : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
      const seatsHead = el("div", "v15b-sec-head");
      seatsHead.append(
        el("h3", "v15b-sec-title", "席位一览"),
        el("span", "v15b-sec-meta", countText),
      );
      const seatsRow = el("div", "v15b-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v15b-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v15b-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
        );
        seatsRow.append(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v15b-seat-chip is-ai");
        const botLbl = i === 0
          ? `${host.botDisplayName?.() || host.botName?.() || "星澜"} · 伴游 AI`
          : `星穹 AI #${i + 1}`;
        chip.append(el("span", "v15b-seat-avatar", "AI"), el("span", "", botLbl));
        seatsRow.append(chip);
      }
      if (!seated.length && !aiCount) {
        seatsRow.append(el("span", "v15b-muted", "等待首位星客入座…"));
      }
      seatsBox.append(seatsHead, seatsRow);
      sh.lobby.append(seatsBox);

      // Controls: AI fill + Target players (+ optional TRPG scenario pre-select)
      const controls = el("div", "v15b-lobby-controls");

      const aiGroup = el("div", "v15b-ctrl-group");
      aiGroup.append(el("span", "v15b-ctrl-label", "AI 自动补位："));
      const aiBtn = el("button", `v15b-btn v15b-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
      aiBtn.type = "button";
      aiBtn.addEventListener("click", () => {
        opts.fill_ai = !opts.fill_ai;
        getSfx().click?.();
        invalidate(gameType);
        render();
      });
      aiGroup.append(aiBtn);

      const countGroup = el("div", "v15b-ctrl-group");
      countGroup.append(el("span", "v15b-ctrl-label", "目标人数："));
      const seg = el("div", "v15b-seg");
      meta.counts.forEach((n) => {
        const label = gameType === "blokus"
          ? `${n}人 (${n === 2 ? "14×14" : "20×20"})`
          : (gameType === "mini_trpg" && n === 1 ? "1人单刷" : `${n}人`);
        const btn = el("button", `v15b-btn v15b-btn-sm${target === n ? " is-active" : ""}`, label);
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

      if (gameType === "mini_trpg") {
        const scGroup = el("div", "v15b-ctrl-group");
        scGroup.append(el("span", "v15b-ctrl-label", "开团剧本："));
        const scSeg = el("div", "v15b-seg");
        TRPG_LOBBY_SCENARIOS.forEach((sc) => {
          const sb = el("button", `v15b-btn v15b-btn-xs${opts.scenario_id === sc.id ? " is-active" : ""}`, sc.title);
          sb.type = "button";
          sb.addEventListener("click", () => {
            opts.scenario_id = sc.id;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          scSeg.append(sb);
        });
        scGroup.append(scSeg);
        controls.append(scGroup);
      }

      sh.lobby.append(controls);

      // Action buttons
      const actions = el("div", "v15b-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v15b-btn v15b-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v15b-btn v15b-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(el("span", "v15b-muted", room.player_confirmed ? "入座后即可点击开启对局" : "请先在聊天窗口确认身份后再入座"));
      } else if (!enough) {
        actions.append(el("span", "v15b-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions);
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const curSeat = seats.find((s) => s.seat_id === g.current_seat_id);
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id);

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v15b-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      if (g.finished) {
        sh.headerPills.append(el("span", "v15b-pill is-gold", "对局已结束"));
      } else if (g.can_act) {
        sh.headerPills.append(el("span", "v15b-pill is-cinnabar", "✦ 轮到你行动"));
      } else if (curSeat) {
        sh.headerPills.append(el("span", "v15b-pill is-info", `当前：${shortName(curSeat.name, 6)}`));
      }
      sh.headerPills.append(
        el("span", "v15b-pill", viewerSeat ? `你的席位：${shortName(viewerSeat.name, 6)}` : "观战席"),
      );

      if (g.finished || room.status === "finished") {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v15b-banner-finish-copy");
        const statusMsg = g.status_text || g.summary || "可点击右侧按钮快速再来一局。";
        copy.append(
          el("div", "v15b-banner-finish-title", g.winner_label || "本局已圆满收官！"),
          el("div", "v15b-banner-finish-sub", statusMsg),
        );
        const rematchBtn = el("button", "v15b-btn v15b-btn-primary", "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || !room.is_player;
        rematchBtn.addEventListener("click", () => rematchMatch(gameType));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || g.summary || "对局进行中…";

      sh.eventsList.replaceChildren();
      const rawEvents = Array.isArray(g.event_log) ? g.event_log : (Array.isArray(g.events) ? g.events : []);
      const evs = rawEvents.slice(-8).reverse();
      if (!evs.length) {
        sh.eventsList.append(el("span", "v15b-muted", "对局刚刚启幕，暂无记录…"));
      } else {
        evs.forEach((ev) => {
          const txt = typeof ev === "string" ? ev : (ev?.text || "");
          if (txt) sh.eventsList.append(el("div", "v15b-event-row", txt));
        });
      }
    }

    /* ========================================================================
       GAME 1: BLOKUS (星界拼砖)
       ======================================================================== */

    function blokusFindPieceSpec(g, pieceId) {
      const list = Array.isArray(g?.pieces_meta) ? g.pieces_meta : [];
      return list.find((p) => p.id === pieceId) || null;
    }

    function blokusActiveAnchor() {
      return blHoverAnchor || blPinnedAnchor;
    }

    function blokusAnchorFromPointer(canvas, ev, g, pieceSpec) {
      const n = Number(g?.board_size || 20);
      const pt = canvasPoint(canvas, ev, 560, 560);
      if (!pt) return null;
      const { pad, cellSize } = blBoardGeom;
      const hc = Math.floor((pt.x - pad) / cellSize);
      const hr = Math.floor((pt.y - pad) / cellSize);
      if (hr < 0 || hr >= n || hc < 0 || hc >= n) return null;
      const rel = blokusTransformCells(pieceSpec?.cells || [[0, 0]], blRotation, blFlip);
      const maxR = rel.reduce((m, p) => Math.max(m, p[0]), 0);
      const maxC = rel.reduce((m, p) => Math.max(m, p[1]), 0);
      const row = clamp(hr - Math.floor(maxR / 2), 0, Math.max(0, n - 1 - maxR));
      const col = clamp(hc - Math.floor(maxC / 2), 0, Math.max(0, n - 1 - maxC));
      return { row, col };
    }

    function updateBlokusHoverStatus(refs, g) {
      if (!refs?.hoverStatus || !g) return;
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      refs.hoverStatus.classList.remove("is-valid", "is-invalid");
      if (g.finished) {
        refs.hoverStatus.textContent = "星界拼砖已终局结算。";
        return;
      }
      if (!mySeat) {
        refs.hoverStatus.textContent = "观战模式：实时观测各方晶砖布局。";
        return;
      }
      if (!g.can_act) {
        refs.hoverStatus.textContent = "等待当前轮次玩家落砖…（可提前点选右侧星砖并按 R 旋转 / F 翻转）";
        return;
      }
      const spec = blokusFindPieceSpec(g, blSelectedPiece);
      const anchor = blokusActiveAnchor();
      if (!spec || !anchor) {
        refs.hoverStatus.textContent = "移动光标或点击棋盘落砖 · 快捷键 R 旋转 / F 翻转 · 或点击「参考落点」";
        return;
      }
      const check = validateBlokusPlacement(g, mySeat, spec, blRotation, blFlip, anchor.row, anchor.col);
      refs.hoverStatus.textContent = check.reason;
      refs.hoverStatus.classList.add(check.valid ? "is-valid" : "is-invalid");
    }

    function drawBlokusBoard(g) {
      if (!shell || shell.gameType !== "blokus" || !shell.refs?.boardCanvas || !g) return;
      const canvas = shell.refs.boardCanvas;
      const W = 560;
      const H = 560;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const n = Number(g.board_size || 20);
      const pad = 24;
      const gridPx = W - pad * 2;
      const cellSize = gridPx / n;
      blBoardGeom = { pad, cellSize, n };

      const board = Array.isArray(g.board) ? g.board : [];
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;

      // 1. Background well
      ctx.fillStyle = isLight ? "#efe7d6" : "#070c1c";
      ctx.fillRect(0, 0, W, H);

      // Subtle brass outer border
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.45)" : "rgba(207, 169, 98, 0.36)";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(pad - 1, pad - 1, gridPx + 2, gridPx + 2);

      // 2. Checkerboard star grid
      for (let r = 0; r < n; r += 1) {
        for (let c = 0; c < n; c += 1) {
          const x = pad + c * cellSize;
          const y = pad + r * cellSize;
          const even = (r + c) % 2 === 0;
          ctx.fillStyle = isLight
            ? (even ? "#f7f2e6" : "#ece3d0")
            : (even ? "#0d152c" : "#091023");
          ctx.fillRect(x, y, cellSize, cellSize);
        }
      }

      // Grid hairlines
      ctx.strokeStyle = isLight ? "rgba(110, 90, 56, 0.22)" : "rgba(207, 169, 98, 0.14)";
      ctx.lineWidth = 0.8;
      for (let i = 0; i <= n; i += 1) {
        const pos = pad + i * cellSize;
        ctx.beginPath();
        ctx.moveTo(pad, pos);
        ctx.lineTo(pad + gridPx, pos);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(pos, pad);
        ctx.lineTo(pos, pad + gridPx);
        ctx.stroke();
      }

      // Coordinate labels
      ctx.fillStyle = isLight ? "#6e5c3b" : "#8b95b3";
      ctx.font = '700 9.5px "PingFang SC", "Microsoft YaHei", monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let i = 0; i < n; i += 1) {
        const mid = pad + (i + 0.5) * cellSize;
        ctx.fillText(String(i), mid, pad * 0.52);
        ctx.fillText(String(i), pad * 0.52, mid);
      }

      // 3. Starting corner crystal beacons
      seats.forEach((seat) => {
        const sc = Array.isArray(seat.start_corner) ? seat.start_corner : null;
        if (!sc) return;
        const [sr, scCol] = sc;
        if (board[sr]?.[scCol] !== -1) return;
        const cx = pad + (scCol + 0.5) * cellSize;
        const cy = pad + (sr + 0.5) * cellSize;
        const pal = seatPalette(seat.color, isLight);
        ctx.save();
        ctx.strokeStyle = pal.fill;
        ctx.fillStyle = pal.glow;
        ctx.lineWidth = 1.6;
        const d = cellSize * 0.30;
        ctx.beginPath();
        ctx.moveTo(cx, cy - d);
        ctx.lineTo(cx + d, cy);
        ctx.lineTo(cx, cy + d);
        ctx.lineTo(cx - d, cy);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      });

      // 4. Viewer's diagonal anchor frontier hints (subtle glowing dots when can_act)
      if (g.can_act && mySeat && !g.finished) {
        const frontier = computeBlokusFrontier(g, mySeat);
        const pal = seatPalette(mySeat.color, isLight);
        ctx.save();
        frontier.forEach(([fr, fc]) => {
          const cx = pad + (fc + 0.5) * cellSize;
          const cy = pad + (fr + 0.5) * cellSize;
          ctx.fillStyle = pal.fill;
          ctx.globalAlpha = 0.52;
          ctx.beginPath();
          ctx.arc(cx, cy, Math.max(2.2, cellSize * 0.12), 0, Math.PI * 2);
          ctx.fill();
        });
        ctx.restore();
      }

      // 5. Placed Crystal Tiles
      const lastSet = new Set(
        Array.isArray(g.last_placement?.cells)
          ? g.last_placement.cells.map(([r, c]) => `${r},${c}`)
          : [],
      );
      for (let r = 0; r < n; r += 1) {
        for (let c = 0; c < n; c += 1) {
          const sidx = board[r]?.[c];
          if (sidx === undefined || sidx === null || sidx < 0) continue;
          const color = seats[sidx]?.color || COLOR_ORDER[sidx % COLOR_ORDER.length];
          const pal = seatPalette(color, isLight);
          const x = pad + c * cellSize + 1.1;
          const y = pad + r * cellSize + 1.1;
          const sz = cellSize - 2.2;

          // Crystal body bevel gradient
          const grad = ctx.createLinearGradient(x, y, x + sz, y + sz);
          grad.addColorStop(0, pal.hi);
          grad.addColorStop(0.32, pal.fill);
          grad.addColorStop(1, pal.deep);
          ctx.fillStyle = grad;
          roundRectPath(ctx, x, y, sz, sz, 2.5);
          ctx.fill();

          // Inner crystal facet sheen
          ctx.fillStyle = "rgba(255, 255, 255, 0.24)";
          ctx.beginPath();
          ctx.moveTo(x + 2, y + 2);
          ctx.lineTo(x + sz - 2, y + 2);
          ctx.lineTo(x + sz * 0.65, y + sz * 0.36);
          ctx.lineTo(x + 2, y + sz * 0.36);
          ctx.closePath();
          ctx.fill();

          // Last move gold shimmer frame
          if (lastSet.has(`${r},${c}`)) {
            ctx.strokeStyle = isLight ? "#1a233b" : "#fff4d2";
            ctx.lineWidth = 1.9;
            ctx.strokeRect(x + 0.5, y + 0.5, sz - 1, sz - 1);
          }
        }
      }

      // 6. Live Semi-Transparent Ghost Preview
      const anchor = blokusActiveAnchor();
      const spec = blokusFindPieceSpec(g, blSelectedPiece);
      if (g.can_act && mySeat && !g.finished && spec && anchor) {
        const check = validateBlokusPlacement(g, mySeat, spec, blRotation, blFlip, anchor.row, anchor.col);
        const rel = blokusTransformCells(spec.cells, blRotation, blFlip);
        const pal = seatPalette(mySeat.color, isLight);

        ctx.save();
        rel.forEach(([dr, dc]) => {
          const rr = anchor.row + dr;
          const cc = anchor.col + dc;
          if (rr < 0 || rr >= n || cc < 0 || cc >= n) return;
          const x = pad + cc * cellSize + 1.2;
          const y = pad + rr * cellSize + 1.2;
          const sz = cellSize - 2.4;

          if (check.valid) {
            ctx.fillStyle = pal.fill;
            ctx.globalAlpha = 0.54;
            roundRectPath(ctx, x, y, sz, sz, 2.5);
            ctx.fill();
            ctx.globalAlpha = 0.96;
            ctx.strokeStyle = isLight ? "#15803d" : "#fde68a";
            ctx.lineWidth = 2.1;
            ctx.stroke();
          } else {
            ctx.fillStyle = "rgba(228, 107, 88, 0.36)";
            ctx.globalAlpha = 1;
            roundRectPath(ctx, x, y, sz, sz, 2.5);
            ctx.fill();
            ctx.strokeStyle = "#e46b58";
            ctx.lineWidth = 1.8;
            ctx.stroke();
            // Crimson X hatch
            ctx.beginPath();
            ctx.moveTo(x + 3, y + 3);
            ctx.lineTo(x + sz - 3, y + sz - 3);
            ctx.moveTo(x + sz - 3, y + 3);
            ctx.lineTo(x + 3, y + sz - 3);
            ctx.stroke();
          }
        });
        ctx.restore();
      }

      updateBlokusHoverStatus(shell.refs, g);
    }

    function bindBlokusPersistentEvents(refs) {
      const canvas = refs.boardCanvas;

      canvas.addEventListener("pointermove", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (room?.game_type !== "blokus" || !g || !g.can_act || g.finished) return;
        const spec = blokusFindPieceSpec(g, blSelectedPiece);
        if (!spec) return;
        const anchor = blokusAnchorFromPointer(canvas, ev, g, spec);
        if (
          anchor &&
          (!blHoverAnchor || blHoverAnchor.row !== anchor.row || blHoverAnchor.col !== anchor.col)
        ) {
          blHoverAnchor = anchor;
          drawBlokusBoard(g);
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (!blHoverAnchor) return;
        blHoverAnchor = null;
        const g = host.getRoom?.()?.game;
        if (g) drawBlokusBoard(g);
      });

      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (room?.game_type !== "blokus" || !g || !g.can_act || g.finished || busy) return;
        const spec = blokusFindPieceSpec(g, blSelectedPiece);
        if (!spec) {
          host.showToast?.("请先在右侧星砖盘中选择一块星砖");
          return;
        }
        const seats = Array.isArray(g.seats) ? g.seats : [];
        const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id);
        if (!mySeat) return;

        const anchor = blokusAnchorFromPointer(canvas, ev, g, spec) || blPinnedAnchor;
        if (!anchor) return;
        const check = validateBlokusPlacement(g, mySeat, spec, blRotation, blFlip, anchor.row, anchor.col);
        if (!check.valid) {
          blPinnedAnchor = anchor;
          getSfx().click?.();
          drawBlokusBoard(g);
          host.showToast?.(check.reason);
          invalidate("blokus");
          render();
          return;
        }
        blPinnedAnchor = null;
        blHoverAnchor = null;
        getSfx().place?.();
        sendAction(
          "place",
          {
            piece_id: spec.id,
            rotation: blRotation,
            flip: blFlip,
            row: anchor.row,
            col: anchor.col,
          },
          "落砖失败",
        );
      });
    }

    function bindBlokusKeys() {
      attachKeyListener((ev) => {
        if (isTypingTarget(ev.target)) return;
        const room = host.getRoom?.();
        const g = room?.game;
        if (room?.game_type !== "blokus" || !g || g.finished) return;
        const key = String(ev.key || "").toLowerCase();
        if (key === "r") {
          ev.preventDefault();
          blRotation = (blRotation + 1) % 4;
          getSfx().click?.();
          invalidate("blokus");
          render();
        } else if (key === "f") {
          ev.preventDefault();
          blFlip = !blFlip;
          getSfx().click?.();
          invalidate("blokus");
          render();
        } else if (key === "enter" && g.can_act && blPinnedAnchor && !busy) {
          const spec = blokusFindPieceSpec(g, blSelectedPiece);
          const mySeat = (g.seats || []).find((s) => s.seat_id === g.viewer_seat_id);
          if (spec && mySeat) {
            const check = validateBlokusPlacement(g, mySeat, spec, blRotation, blFlip, blPinnedAnchor.row, blPinnedAnchor.col);
            if (check.valid) {
              ev.preventDefault();
              const target = blPinnedAnchor;
              blPinnedAnchor = null;
              getSfx().place?.();
              sendAction("place", {
                piece_id: spec.id,
                rotation: blRotation,
                flip: blFlip,
                row: target.row,
                col: target.col,
              }, "落砖失败");
            }
          }
        }
      });
    }

    function renderBlokus(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const pinSig = blPinnedAnchor ? `${blPinnedAnchor.row},${blPinnedAnchor.col}` : "";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.blokus)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.viewer_seat_id || ""}:${blSelectedPiece}:${blRotation}:${blFlip ? 1 : 0}:${pinSig}:${busy ? 1 : 0}`;
      if (sig === renderKeys.blokus) return;
      renderKeys.blokus = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        detachKeyListener();
        renderLobby(sh, room, "blokus");
        return;
      }

      maybeCelebrate(room, g);
      bindBlokusKeys();

      const seats = Array.isArray(g.seats) ? g.seats : [];
      const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const myRem = Array.isArray(g.my_remaining_pieces) ? g.my_remaining_pieces : [];
      const piecesMeta = Array.isArray(g.pieces_meta) ? g.pieces_meta : [];

      const turnSig = `${g.seq}:${g.current_seat_id || ""}`;
      if (turnSig !== blSeqSig) {
        blSeqSig = turnSig;
        blPinnedAnchor = null;
        blHoverAnchor = null;
        if (!blSelectedPiece || !myRem.includes(blSelectedPiece)) {
          // Pick largest remaining piece (save p1 for last when possible)
          const sortedRem = [...myRem].sort((a, b) => {
            const sa = blokusFindPieceSpec(g, a)?.size || 0;
            const sb = blokusFindPieceSpec(g, b)?.size || 0;
            return sb - sa;
          });
          blSelectedPiece = sortedRem[0] || "";
          blRotation = 0;
          blFlip = false;
        }
      } else if (blSelectedPiece && myRem.length && !myRem.includes(blSelectedPiece)) {
        blSelectedPiece = myRem[myRem.length - 1] || "";
      }

      const pills = [
        { text: `${g.board_size || 20}×${g.board_size || 20} 星盘`, cls: "is-gold" },
        { text: `第 ${g.round || 1} 轮` },
      ];
      if (mySeat) {
        pills.push({ text: `余砖 ${mySeat.remaining_count}/21`, cls: "is-info" });
      }
      renderCommonActiveChrome(sh, room, g, "blokus", pills);

      const refs = sh.refs;
      refs.boardCanvas.classList.toggle("is-readonly", !g.can_act || g.finished);

      // 1. Seats Score Strip
      refs.seatsGrid.replaceChildren();
      seats.forEach((seat) => {
        const isMe = seat.seat_id === g.viewer_seat_id;
        const card = el("div", `blk-seat-card${seat.is_current ? " is-current" : ""}${seat.passed ? " is-passed" : ""}`);
        const top = el("div", "blk-seat-top");
        const idWrap = el("div", "blk-seat-id");
        idWrap.append(
          el("span", `v15b-swatch is-${seat.color || "cyan"}`),
          el("span", "", `${shortName(seat.name, 7)}${isMe ? " (你)" : ""}${seat.is_ai ? " · AI" : ""}`),
        );
        top.append(idWrap, el("span", "blk-seat-score", `${seat.score} 分`));

        const meta = el("div", "blk-seat-meta");
        meta.append(
          el("span", "", `${seat.color_label || ""} · 已拼 ${seat.placed_squares} 格`),
          el("span", "", seat.passed ? "已停手" : `余 ${seat.remaining_count} 块`),
        );
        card.append(top, meta);
        refs.seatsGrid.append(card);
      });

      // 2. Active Piece Preview + Controls (Rotate R, Flip F, Hint, Confirm, Pass)
      refs.controlsBox.replaceChildren();
      const selSpec = blokusFindPieceSpec(g, blSelectedPiece);
      const myColor = mySeat?.color || "cyan";
      const transformed = selSpec ? blokusTransformCells(selSpec.cells, blRotation, blFlip) : null;

      const prevBox = el("div", "blk-preview-box");
      const prevGridWrap = el("div", "blk-preview-grid-wrap");
      if (transformed) {
        prevGridWrap.append(buildMiniPieceGrid(transformed, myColor, true));
      } else {
        prevGridWrap.append(el("span", "v15b-muted", "无"));
      }
      const prevInfo = el("div", "blk-preview-info");
      prevInfo.append(
        el("div", "blk-preview-title", selSpec ? `${selSpec.name} (${selSpec.code} · ${selSpec.size}格)` : "未选中星砖"),
        el("span", "v15b-sec-meta", `旋转 ${blRotation * 90}° · ${blFlip ? "已镜像翻转" : "正向"}`),
      );
      prevBox.append(prevGridWrap, prevInfo);

      const ctrlRow = el("div", "blk-ctrl-row");
      const rotBtn = el("button", "v15b-btn v15b-btn-sm v15b-btn-brass", "↻ 旋转 90° (R)");
      rotBtn.type = "button";
      rotBtn.disabled = busy || !selSpec || g.finished;
      rotBtn.addEventListener("click", () => {
        blRotation = (blRotation + 1) % 4;
        getSfx().click?.();
        invalidate("blokus");
        render();
      });

      const flipBtn = el("button", "v15b-btn v15b-btn-sm v15b-btn-brass", "⇄ 翻转 (F)");
      flipBtn.type = "button";
      flipBtn.disabled = busy || !selSpec || g.finished;
      flipBtn.addEventListener("click", () => {
        blFlip = !blFlip;
        getSfx().click?.();
        invalidate("blokus");
        render();
      });

      const hint = g.legal_hint_move;
      const hintBtn = el("button", "v15b-btn v15b-btn-sm", "✦ 一键参考落子");
      hintBtn.type = "button";
      hintBtn.disabled = busy || !g.can_act || !hint || g.finished;
      hintBtn.addEventListener("click", () => {
        if (!hint) return;
        blSelectedPiece = hint.piece_id;
        blRotation = Number(hint.rotation || 0);
        blFlip = Boolean(hint.flip);
        blPinnedAnchor = { row: Number(hint.row), col: Number(hint.col) };
        blHoverAnchor = null;
        getSfx().chime?.();
        host.showToast?.("已在星盘标出推荐落点，点击「确认落子」或直接点击棋盘即可放置！");
        invalidate("blokus");
        render();
      });

      const passBtn = el("button", "v15b-btn v15b-btn-sm v15b-btn-danger", "宣告停手");
      passBtn.type = "button";
      passBtn.disabled = busy || !g.can_act || g.finished;
      passBtn.addEventListener("click", () => {
        getSfx().click?.();
        sendAction("pass", {}, "停手失败");
      });

      ctrlRow.append(rotBtn, flipBtn, hintBtn, passBtn);
      refs.controlsBox.append(prevBox, ctrlRow);

      // Show instant Confirm button when a valid pinned anchor (e.g. from Hint) is active
      if (g.can_act && mySeat && selSpec && blPinnedAnchor && !g.finished) {
        const chk = validateBlokusPlacement(g, mySeat, selSpec, blRotation, blFlip, blPinnedAnchor.row, blPinnedAnchor.col);
        if (chk.valid) {
          const confirmBtn = el(
            "button",
            "v15b-btn v15b-btn-primary",
            `✦ 确认落子：${selSpec.name} 于 (${blPinnedAnchor.row}, ${blPinnedAnchor.col})`,
          );
          confirmBtn.type = "button";
          confirmBtn.disabled = busy;
          confirmBtn.addEventListener("click", () => {
            const target = blPinnedAnchor;
            blPinnedAnchor = null;
            getSfx().place?.();
            sendAction("place", {
              piece_id: selSpec.id,
              rotation: blRotation,
              flip: blFlip,
              row: target.row,
              col: target.col,
            }, "落砖失败");
          });
          refs.controlsBox.append(confirmBtn);
        }
      }

      // 3. 21-Piece Interactive Tray
      refs.trayBox.replaceChildren();
      const th = el("div", "v15b-sec-head");
      th.append(
        el("h3", "v15b-sec-title", mySeat ? `我的星砖盘 (${myRem.length}/21)` : "21 块标准星砖图鉴"),
        el("span", "v15b-sec-meta", "点击选砖 · 大的优先更易铺开"),
      );
      const trayGrid = el("div", "blk-tray-grid");
      const remSet = new Set(myRem);
      // Display largest pieces first (size 5 -> 1)
      const orderedPieces = [...piecesMeta].sort((a, b) => (b.size - a.size) || a.id.localeCompare(b.id));
      orderedPieces.forEach((p) => {
        const available = mySeat ? remSet.has(p.id) : true;
        const isSel = blSelectedPiece === p.id;
        const btn = el("button", `blk-piece-btn${isSel ? " is-selected" : ""}${!available ? " is-used" : ""}`);
        btn.type = "button";
        btn.disabled = !available || !mySeat || g.finished;
        btn.append(
          buildMiniPieceGrid(p.cells, myColor, false),
          el("span", "blk-piece-label", `${p.name}·${p.size}`),
        );
        btn.addEventListener("click", () => {
          blSelectedPiece = p.id;
          blRotation = 0;
          blFlip = false;
          blPinnedAnchor = null;
          getSfx().click?.();
          invalidate("blokus");
          render();
        });
        trayGrid.append(btn);
      });
      refs.trayBox.append(th, trayGrid);

      // 4. Paint Canvas
      drawBlokusBoard(g);
    }

    /* ========================================================================
       GAME 2: CARCASSONNE (星界卡卡颂)
       ======================================================================== */

    function drawCarcassonnePreview(g) {
      if (!shell || shell.gameType !== "carcassonne" || !shell.refs?.previewCanvas) return;
      const canvas = shell.refs.previewCanvas;
      const S = 144;
      const ctx = prepCanvas(canvas, S, S);
      if (!ctx) return;
      const isLight = getTheme() === "light";

      ctx.clearRect(0, 0, S, S);
      ctx.fillStyle = isLight ? "#ebe3d2" : "#070c1c";
      ctx.fillRect(0, 0, S, S);

      if (g?.current_tile) {
        const rotEdges = rotateCarcEdges(g.current_tile.edges, carcRotation);
        drawCarcassonneTile(ctx, g.current_tile, 8, 8, S - 16, isLight, {
          edgesOverride: rotEdges,
          showCompass: true,
          highlight: true,
        });
      } else if (g?.phase === "place_meeple" && Array.isArray(g.last_placed_pos)) {
        const [lx, ly] = g.last_placed_pos;
        const placed = (g.tiles || []).find((t) => t.x === lx && t.y === ly);
        if (placed) {
          drawCarcassonneTile(ctx, placed, 8, 8, S - 16, isLight, {
            showCompass: true,
            highlight: true,
          });
          // Mark legal meeple zone pins
          const zones = Array.isArray(g.legal_meeple_zones) ? g.legal_meeple_zones : [];
          zones.forEach((z) => {
            const p = zoneCoordOnTile(8, 8, S - 16, z);
            ctx.fillStyle = "rgba(245, 216, 150, 0.92)";
            ctx.strokeStyle = "#1a233b";
            ctx.lineWidth = 1.6;
            ctx.beginPath();
            ctx.arc(p.x, p.y, 11, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
            ctx.fillStyle = "#1a233b";
            ctx.font = '900 10px "PingFang SC", sans-serif';
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText(z, p.x, p.y + 0.5);
          });
        }
      } else {
        ctx.fillStyle = isLight ? "#6e778f" : "#7f89a6";
        ctx.font = '700 12px "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("瓦片已全部拼完", S / 2, S / 2);
      }
    }

    function drawCarcassonneMap(g, now = performance.now()) {
      if (!shell || shell.gameType !== "carcassonne" || !shell.refs?.mapCanvas || !g) return;
      const canvas = shell.refs.mapCanvas;
      const W = 600;
      const H = 460;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const tiles = Array.isArray(g.tiles) ? g.tiles : [];
      const slots = (g.phase === "place_tile" && Array.isArray(g.legal_placements)) ? g.legal_placements : [];

      // Compute dynamic auto-framing bounds covering all tiles + legal drop slots
      let minX = 0;
      let maxX = 0;
      let minY = 0;
      let maxY = 0;
      let hasAny = false;
      const includePos = (x, y) => {
        if (!hasAny) {
          minX = maxX = x;
          minY = maxY = y;
          hasAny = true;
        } else {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      };
      tiles.forEach((t) => includePos(t.x, t.y));
      slots.forEach((s) => includePos(s.x, s.y));

      const spanX = Math.max(3, maxX - minX + 1);
      const spanY = Math.max(3, maxY - minY + 1);
      const pad = 20;
      const autoSize = clamp(Math.floor(Math.min((W - pad * 2) / spanX, (H - pad * 2) / spanY)), 40, 114);
      const tileSize = clamp(Math.round(autoSize * carcZoom), 32, 138);
      const totalW = (maxX - minX + 1) * tileSize;
      const totalH = (maxY - minY + 1) * tileSize;
      const originX = Math.round((W - totalW) / 2);
      const originY = Math.round((H - totalH) / 2);
      carcView = { minX, minY, tileSize, originX, originY };

      // 1. Starlight Atlas backdrop
      const bg = ctx.createRadialGradient(W / 2, H / 2, 30, W / 2, H / 2, W * 0.65);
      if (isLight) {
        bg.addColorStop(0, "#f9f4e8");
        bg.addColorStop(1, "#e4d8be");
      } else {
        bg.addColorStop(0, "#0e1833");
        bg.addColorStop(1, "#050915");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Subtle faint atlas coordinate grid
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.12)" : "rgba(207, 169, 98, 0.08)";
      ctx.lineWidth = 0.7;
      for (let gx = originX % tileSize; gx < W; gx += tileSize) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, H);
        ctx.stroke();
      }
      for (let gy = originY % tileSize; gy < H; gy += tileSize) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(W, gy);
        ctx.stroke();
      }

      // 2. Placed Tiles
      const lastPos = Array.isArray(g.last_placed_pos) ? g.last_placed_pos : null;
      tiles.forEach((tile) => {
        const px = originX + (tile.x - minX) * tileSize;
        const py = originY + (tile.y - minY) * tileSize;
        const isLast = Boolean(lastPos && lastPos[0] === tile.x && lastPos[1] === tile.y);
        drawCarcassonneTile(ctx, tile, px, py, tileSize, isLight, { highlight: isLast });
      });

      // 3. Pulsing Legal Drop Slots during place_tile
      const pulse = isLite() ? 0.85 : (0.55 + 0.45 * Math.sin(now * 0.0055));
      if (g.phase === "place_tile" && g.can_act && !g.finished) {
        slots.forEach((slot) => {
          const px = originX + (slot.x - minX) * tileSize;
          const py = originY + (slot.y - minY) * tileSize;
          const matchesRot = Array.isArray(slot.rotations) && slot.rotations.includes(carcRotation);
          const isHovered = Boolean(carcHoveredSlot && carcHoveredSlot.x === slot.x && carcHoveredSlot.y === slot.y);

          if (isHovered && matchesRot && g.current_tile) {
            const rotEdges = rotateCarcEdges(g.current_tile.edges, carcRotation);
            drawCarcassonneTile(ctx, g.current_tile, px, py, tileSize, isLight, {
              edgesOverride: rotEdges,
              alpha: 0.74,
              highlight: true,
            });
          } else {
            ctx.save();
            roundRectPath(ctx, px + 2, py + 2, tileSize - 4, tileSize - 4, 4);
            if (matchesRot) {
              ctx.fillStyle = isLight
                ? `rgba(180, 134, 48, ${0.14 + pulse * 0.14})`
                : `rgba(245, 216, 150, ${0.12 + pulse * 0.16})`;
              ctx.fill();
              ctx.strokeStyle = isLight ? "#9c7124" : "#f7dfa6";
              ctx.lineWidth = isHovered ? 2.6 : 1.9;
              ctx.stroke();

              // Golden plus star
              ctx.fillStyle = isLight ? "#7e5918" : "#fef08a";
              ctx.font = `800 ${Math.max(13, Math.round(tileSize * 0.28))}px Georgia, serif`;
              ctx.textAlign = "center";
              ctx.textBaseline = "middle";
              ctx.fillText("✦", px + tileSize / 2, py + tileSize / 2);
            } else {
              ctx.setLineDash([4, 3]);
              ctx.fillStyle = isLight ? "rgba(63, 75, 104, 0.07)" : "rgba(139, 180, 248, 0.07)";
              ctx.fill();
              ctx.strokeStyle = isLight ? "rgba(63, 75, 104, 0.45)" : "rgba(139, 180, 248, 0.42)";
              ctx.lineWidth = 1.2;
              ctx.stroke();
              ctx.setLineDash([]);
              ctx.fillStyle = isLight ? "#3f4b68" : "#8bb4f8";
              ctx.font = `700 ${Math.max(11, Math.round(tileSize * 0.22))}px sans-serif`;
              ctx.textAlign = "center";
              ctx.textBaseline = "middle";
              ctx.fillText("↻", px + tileSize / 2, py + tileSize / 2);
            }
            ctx.restore();
          }
        });
      }

      // 4. Interactive Zone Pins directly on last_placed_pos during place_meeple
      if (g.phase === "place_meeple" && g.can_act && !g.finished && lastPos) {
        const px = originX + (lastPos[0] - minX) * tileSize;
        const py = originY + (lastPos[1] - minY) * tileSize;
        const zones = Array.isArray(g.legal_meeple_zones) ? g.legal_meeple_zones : [];
        ctx.save();
        ctx.strokeStyle = "#f7dfa6";
        ctx.lineWidth = 2.8;
        ctx.strokeRect(px - 1, py - 1, tileSize + 2, tileSize + 2);
        zones.forEach((z) => {
          const p = zoneCoordOnTile(px, py, tileSize, z);
          const r = clamp(tileSize * 0.14, 7, 13);
          ctx.fillStyle = "rgba(245, 216, 150, 0.94)";
          ctx.strokeStyle = "#1a233b";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = "#1a233b";
          ctx.font = `900 ${Math.max(9, Math.round(r * 1.05))}px sans-serif`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(z, p.x, p.y + 0.5);
        });
        ctx.restore();
      }
    }

    function bindCarcassonnePersistentEvents(refs) {
      const canvas = refs.mapCanvas;

      refs.zoomOutBtn.addEventListener("click", () => {
        carcZoom = clamp(Number((carcZoom - 0.15).toFixed(2)), 0.70, 1.50);
        getSfx().click?.();
        const g = host.getRoom?.()?.game;
        if (g) drawCarcassonneMap(g);
      });
      refs.zoomResetBtn.addEventListener("click", () => {
        carcZoom = 1.0;
        getSfx().click?.();
        const g = host.getRoom?.()?.game;
        if (g) drawCarcassonneMap(g);
      });
      refs.zoomInBtn.addEventListener("click", () => {
        carcZoom = clamp(Number((carcZoom + 0.15).toFixed(2)), 0.70, 1.50);
        getSfx().click?.();
        const g = host.getRoom?.()?.game;
        if (g) drawCarcassonneMap(g);
      });

      canvas.addEventListener("pointermove", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (room?.game_type !== "carcassonne" || !g || g.phase !== "place_tile" || !g.can_act) return;
        const pt = canvasPoint(canvas, ev, 600, 460);
        if (!pt) return;
        const gx = Math.floor((pt.x - carcView.originX) / carcView.tileSize) + carcView.minX;
        const gy = Math.floor((pt.y - carcView.originY) / carcView.tileSize) + carcView.minY;
        const found = (g.legal_placements || []).find((s) => s.x === gx && s.y === gy);
        const nextHover = found ? { x: gx, y: gy } : null;
        if (
          (nextHover?.x ?? null) !== (carcHoveredSlot?.x ?? null) ||
          (nextHover?.y ?? null) !== (carcHoveredSlot?.y ?? null)
        ) {
          carcHoveredSlot = nextHover;
          drawCarcassonneMap(g);
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (!carcHoveredSlot) return;
        carcHoveredSlot = null;
        const g = host.getRoom?.()?.game;
        if (g) drawCarcassonneMap(g);
      });

      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (room?.game_type !== "carcassonne" || !g || !g.can_act || g.finished || busy) return;
        const pt = canvasPoint(canvas, ev, 600, 460);
        if (!pt) return;
        const gx = Math.floor((pt.x - carcView.originX) / carcView.tileSize) + carcView.minX;
        const gy = Math.floor((pt.y - carcView.originY) / carcView.tileSize) + carcView.minY;

        if (g.phase === "place_tile") {
          const slot = (g.legal_placements || []).find((s) => s.x === gx && s.y === gy);
          if (!slot) return;
          const rots = Array.isArray(slot.rotations) ? slot.rotations : [];
          if (rots.includes(carcRotation)) {
            carcHoveredSlot = null;
            getSfx().place?.();
            sendAction("place_tile", { x: gx, y: gy, rotation: carcRotation }, "拼放瓦片失败");
          } else if (rots.length > 0) {
            carcRotation = Number(rots[0]);
            carcHoveredSlot = { x: gx, y: gy };
            getSfx().click?.();
            host.showToast?.("已自动旋转至匹配角度，再点一次确认拼放！");
            invalidate("carcassonne");
            render();
          }
          return;
        }

        if (g.phase === "place_meeple" && Array.isArray(g.last_placed_pos)) {
          const [lx, ly] = g.last_placed_pos;
          if (gx !== lx || gy !== ly) return;
          const px = carcView.originX + (lx - carcView.minX) * carcView.tileSize;
          const py = carcView.originY + (ly - carcView.minY) * carcView.tileSize;
          const zones = Array.isArray(g.legal_meeple_zones) ? g.legal_meeple_zones : [];
          let nearest = null;
          let bestDist = Infinity;
          zones.forEach((z) => {
            const zp = zoneCoordOnTile(px, py, carcView.tileSize, z);
            const d = Math.hypot(pt.x - zp.x, pt.y - zp.y);
            if (d < bestDist) {
              bestDist = d;
              nearest = z;
            }
          });
          if (nearest && bestDist <= carcView.tileSize * 0.42) {
            getSfx().chime?.();
            sendAction("place_meeple", { zone: nearest }, "派遣米宝失败");
          }
        }
      });
    }

    function bindCarcassonneKeys() {
      attachKeyListener((ev) => {
        if (isTypingTarget(ev.target)) return;
        const room = host.getRoom?.();
        const g = room?.game;
        if (room?.game_type !== "carcassonne" || !g || g.phase !== "place_tile" || g.finished) return;
        if (String(ev.key || "").toLowerCase() === "r") {
          ev.preventDefault();
          carcRotation = (carcRotation + 1) % 4;
          getSfx().click?.();
          invalidate("carcassonne");
          render();
        }
      });
    }

    function carcassonneZoneDesc(tile, zone) {
      if (!tile) return ZONE_LABELS[zone] || zone;
      let ftype = "field";
      if (zone === "C") {
        ftype = tile.center || "field";
      } else {
        const idx = { N: 0, E: 1, S: 2, W: 3 }[zone];
        ftype = tile.edges?.[idx] || "field";
      }
      return FEATURE_LABELS[ftype] || ftype;
    }

    function renderCarcassonne(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.carcassonne)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${carcRotation}:${carcZoom}:${busy ? 1 : 0}`;
      if (sig === renderKeys.carcassonne) return;
      renderKeys.carcassonne = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        detachKeyListener();
        renderLobby(sh, room, "carcassonne");
        return;
      }

      maybeCelebrate(room, g);
      bindCarcassonneKeys();

      const seqKey = `${g.seq}:${g.phase}:${g.current_tile?.id || ""}`;
      if (seqKey !== carcSeqSig) {
        carcSeqSig = seqKey;
        carcHoveredSlot = null;
        if (g.phase === "place_tile" && Array.isArray(g.legal_placements) && g.legal_placements.length) {
          const fitsNow = g.legal_placements.some((s) => (s.rotations || []).includes(carcRotation));
          if (!fitsNow) {
            carcRotation = Number(g.legal_placements[0].rotations?.[0] ?? 0);
          }
        }
      }

      const seats = Array.isArray(g.seats) ? g.seats : [];
      const phaseLabels = {
        place_tile: "拼放星域瓦片",
        place_meeple: "派遣星灵米宝",
        finished: "终局算分完毕",
      };
      const pills = [
        { text: phaseLabels[g.phase] || g.phase, cls: g.phase === "place_meeple" ? "is-cinnabar" : "is-gold" },
        { text: `余牌 ${g.deck_remaining ?? 0}/${g.total_tiles ?? 36}` },
        { text: `第 ${g.round || 1} 轮` },
      ];
      renderCommonActiveChrome(sh, room, g, "carcassonne", pills);

      const refs = sh.refs;

      // 1. Seats Score & Meeples Strip
      refs.seatsGrid.replaceChildren();
      seats.forEach((seat) => {
        const isMe = seat.seat_id === g.viewer_seat_id;
        const card = el("div", `blk-seat-card${seat.is_current ? " is-current" : ""}`);
        const top = el("div", "blk-seat-top");
        const idWrap = el("div", "blk-seat-id");
        idWrap.append(
          el("span", `v15b-swatch is-${seat.color || "cyan"}`),
          el("span", "", `${shortName(seat.name, 7)}${isMe ? " (你)" : ""}${seat.is_ai ? " · AI" : ""}`),
        );
        top.append(idWrap, el("span", "blk-seat-score", `${seat.score} 分`));

        const meta = el("div", "blk-seat-meta");
        const dots = el("span", "carc-meeple-dots");
        const maxM = Number(seat.max_meeples || 7);
        const leftM = Number(seat.meeples_left || 0);
        for (let i = 0; i < maxM; i += 1) {
          dots.append(el("span", `carc-meeple-dot${i < leftM ? ` is-${seat.color || "cyan"}` : ""}`));
        }
        meta.append(
          dots,
          el("span", "", `城${seat.completed_cities || 0} 路${seat.completed_roads || 0} 院${seat.completed_cloisters || 0}`),
        );
        card.append(top, meta);
        refs.seatsGrid.append(card);
      });

      // 2. Map toolbar status
      const matchingCount = (g.legal_placements || []).filter((s) => (s.rotations || []).includes(carcRotation)).length;
      if (g.phase === "place_tile" && g.can_act) {
        refs.mapMeta.textContent = `当前角度可拼槽位：${matchingCount} 处（总合法格 ${(g.legal_placements || []).length} 处）`;
      } else if (g.phase === "place_meeple" && g.can_act) {
        refs.mapMeta.textContent = "点击高亮瓦片上的字母标点，或使用右侧按钮派遣星灵米宝";
      } else {
        refs.mapMeta.textContent = `已拼放 ${g.placed_count || 1} / ${g.total_tiles || 36} 块星域瓦片`;
      }

      // 3. Current Tile Preview Card & Rotation Controls
      refs.tileInfoWrap.replaceChildren();
      if (g.phase === "place_tile" && g.current_tile) {
        const t = g.current_tile;
        const nameEl = el("div", "carc-tile-name", `【${t.name}】`);
        const tags = el("div", "v15b-pills");
        tags.append(el("span", "v15b-pill is-gold", `旋转 ${carcRotation * 90}°`));
        if (t.shield) tags.append(el("span", "v15b-pill is-info", "✦ 圣徽 +2分"));
        if (t.center === "cloister") tags.append(el("span", "v15b-pill is-violet", "◎ 星院"));

        const rotBtn = el("button", "v15b-btn v15b-btn-brass", "↻ 旋转 90° (R)");
        rotBtn.type = "button";
        rotBtn.disabled = busy || g.finished;
        rotBtn.addEventListener("click", () => {
          carcRotation = (carcRotation + 1) % 4;
          getSfx().click?.();
          invalidate("carcassonne");
          render();
        });

        refs.tileInfoWrap.append(nameEl, tags, rotBtn);

        // Quick next-valid-angle helper if current rotation has 0 matches
        if (matchingCount === 0 && (g.legal_placements || []).length > 0) {
          const validRots = new Set();
          g.legal_placements.forEach((s) => (s.rotations || []).forEach((r) => validRots.add(Number(r))));
          const firstValid = [...validRots][0];
          if (firstValid !== undefined) {
            const snapBtn = el("button", "v15b-btn v15b-btn-sm v15b-btn-primary", `切换至可用角度 (${firstValid * 90}°)`);
            snapBtn.type = "button";
            snapBtn.addEventListener("click", () => {
              carcRotation = firstValid;
              getSfx().click?.();
              invalidate("carcassonne");
              render();
            });
            refs.tileInfoWrap.append(snapBtn);
          }
        }
      } else if (g.phase === "place_meeple") {
        refs.tileInfoWrap.append(
          el("div", "carc-tile-name", "瓦片已拼合 · 决策是否派驻米宝"),
          el("span", "v15b-sec-meta", "封闭后米宝将自动计分并归队"),
        );
      } else {
        refs.tileInfoWrap.append(el("div", "carc-tile-name", "36 块星域拼接完成"));
      }

      // 4. Meeple Zone Selector Drawer
      const isMeeplePhase = g.phase === "place_meeple" && !g.finished;
      refs.meepleBox.hidden = !isMeeplePhase;
      if (isMeeplePhase) {
        refs.meepleBox.replaceChildren();
        const mh = el("div", "v15b-sec-head");
        mh.append(
          el("h3", "v15b-sec-title", "✦ 派遣星灵米宝"),
          el("span", "v15b-sec-meta", g.can_act ? "选定区域占领，或保留米宝" : "等待当前玩家决定…"),
        );
        refs.meepleBox.append(mh);

        const lastPos = Array.isArray(g.last_placed_pos) ? g.last_placed_pos : null;
        const placedTile = lastPos ? (g.tiles || []).find((t) => t.x === lastPos[0] && t.y === lastPos[1]) : null;
        const zones = Array.isArray(g.legal_meeple_zones) ? g.legal_meeple_zones : [];

        const zGrid = el("div", "carc-zone-grid");
        zones.forEach((z) => {
          const btn = el("button", "carc-zone-btn");
          btn.type = "button";
          btn.disabled = busy || !g.can_act;
          btn.append(
            el("span", "carc-zone-code", ZONE_LABELS[z] || z),
            el("span", "carc-zone-feat", `占领${carcassonneZoneDesc(placedTile, z)}`),
          );
          btn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("place_meeple", { zone: z }, "派遣米宝失败");
          });
          zGrid.append(btn);
        });
        refs.meepleBox.append(zGrid);

        const skipBtn = el("button", "v15b-btn v15b-btn-sm", "跳过放置米宝");
        skipBtn.type = "button";
        skipBtn.disabled = busy || !g.can_act;
        skipBtn.addEventListener("click", () => {
          getSfx().click?.();
          sendAction("skip_meeple", {}, "跳过失败");
        });
        refs.meepleBox.append(skipBtn);
      }

      // 5. Paint Preview + Dynamic Map & Start Pulse RAF
      drawCarcassonnePreview(g);
      drawCarcassonneMap(g, performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ========================================================================
       GAME 3: STARLIGHT COURT (星穹荒诞法庭)
       ======================================================================== */

    function updateCourtCounter(refs, maxLen = 140) {
      if (!refs?.argInput || !refs?.argCounter) return;
      const len = refs.argInput.value.length;
      refs.argCounter.textContent = `${len} / ${maxLen}`;
      refs.argCounter.classList.toggle("is-warn", len >= maxLen - 15);
    }

    function bindCourtPersistentEvents(refs) {
      refs.argInput.addEventListener("input", () => {
        scArgDraft = refs.argInput.value;
        const maxLen = Number(host.getRoom?.()?.game?.max_argument_length || 140);
        updateCourtCounter(refs, maxLen);
      });

      const doSubmitArg = () => {
        const g = host.getRoom?.()?.game;
        if (!g || g.phase !== "argue" || !g.can_act || busy) return;
        const text = refs.argInput.value.trim();
        if (!text) {
          host.showToast?.("请先输入你的荒诞辩词！");
          return;
        }
        getSfx().chime?.();
        sendAction("submit_argument", { text }, "提交辩词失败").then((res) => {
          if (res) {
            scArgDraft = "";
            refs.argInput.value = "";
            updateCourtCounter(refs, Number(g.max_argument_length || 140));
          }
        });
      };

      refs.argSubmitBtn.addEventListener("click", doSubmitArg);
      refs.argInput.addEventListener("keydown", (ev) => {
        if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
          ev.preventDefault();
          doSubmitArg();
        }
      });
    }

    function renderStarlightCourt(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.starlight_court)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.round}:${g.viewer_seat_id || ""}:${g.verdict?.source || ""}:${busy ? 1 : 0}`;
      if (sig === renderKeys.starlight_court) return;
      renderKeys.starlight_court = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "starlight_court");
        return;
      }

      maybeCelebrate(room, g);

      const refs = sh.refs;
      const maxLen = Number(g.max_argument_length || 140);
      refs.argInput.maxLength = maxLen;

      // Preserve user draft across 1s polls; clear only on new round/case!
      const curRoundSig = `${g.round}:${g.case?.case_id || ""}`;
      if (curRoundSig !== scRoundSig) {
        scRoundSig = curRoundSig;
        scArgDraft = "";
        refs.argInput.value = "";
      } else if (document.activeElement !== refs.argInput && refs.argInput.value !== scArgDraft) {
        refs.argInput.value = scArgDraft;
      }
      updateCourtCounter(refs, maxLen);

      const phaseLabels = {
        argue: "辩词呈堂中",
        vote: "匿名陪审投票",
        verdict: "大法官落槌裁决",
        finished: "三案终审结案",
      };
      const pills = [
        { text: `第 ${g.round || 1}/${g.max_rounds || 3} 案`, cls: "is-gold" },
        { text: phaseLabels[g.phase] || g.phase, cls: g.phase === "verdict" ? "is-violet" : "is-info" },
      ];
      renderCommonActiveChrome(sh, room, g, "starlight_court", pills);

      // 1. Top Brass Case Scroll
      const c = g.case || {};
      refs.caseScroll.replaceChildren();
      const ch = el("div", "sc-case-head");
      ch.append(
        el("span", "v15b-pill is-gold", `⚖ 星穹案卷 #${g.round || 1}`),
        el("span", "v15b-pill is-violet", c.judge_persona || "星穹大法官"),
      );
      const exGrid = el("div", "sc-exhibits-grid");
      exGrid.append(
        el("div", "sc-exhibit-card", c.exhibit_a || "证物 A：暂缺"),
        el("div", "sc-exhibit-card", c.exhibit_b || "证物 B：暂缺"),
      );
      refs.caseScroll.append(
        ch,
        el("h3", "sc-case-title", c.title ? `《${c.title}》` : "星穹荒诞奇案"),
        el("p", "sc-case-prompt", c.prompt || ""),
        exGrid,
      );

      // 2. Courtroom Roster & Live Scoreboard
      const seats = Array.isArray(g.seats) ? g.seats : [];
      refs.rosterStrip.replaceChildren();
      seats.forEach((s) => {
        const isMe = s.seat_id === g.viewer_seat_id;
        const card = el("div", `sc-seat-pill-card${isMe ? " is-me" : ""}${s.is_mvp ? " is-mvp" : ""}`);
        const top = el("div", "blk-seat-top");
        top.append(
          el("span", "blk-seat-id", `${s.is_mvp ? "♛ " : ""}${shortName(s.name, 7)}${isMe ? " (你)" : ""}${s.is_ai ? " · AI" : ""}`),
          el("span", "blk-seat-score", `${s.score} 分`),
        );
        let statusTag = "";
        if (g.phase === "argue") statusTag = s.has_argued ? "✓ 已呈词" : "构思辩词中…";
        else if (g.phase === "vote") statusTag = s.has_voted ? "✓ 已投票" : "匿名审阅中…";
        else statusTag = `本轮 +${s.round_points ?? 0} 分 · 累计 ${s.total_votes || 0} 票`;
        card.append(top, el("span", "v15b-sec-meta", statusTag));
        refs.rosterStrip.append(card);
      });

      // 3. Phase Progress Strip (argue / vote)
      if (g.phase === "argue" || g.phase === "vote") {
        refs.progressBox.hidden = false;
        refs.progressBox.replaceChildren();
        const isArgue = g.phase === "argue";
        const done = isArgue ? Number(g.argue_progress?.submitted || 0) : Number(g.vote_progress?.voted || 0);
        const total = Math.max(1, isArgue ? Number(g.argue_progress?.total || seats.length) : Number(g.vote_progress?.total || seats.length));
        const ph = el("div", "v15b-sec-head");
        ph.append(
          el("h3", "v15b-sec-title", isArgue ? "法庭呈词进度" : "匿名陪审投票进度"),
          el("span", "v15b-pill is-gold", `${done} / ${total}`),
        );
        const bar = el("progress", "v15b-progress");
        bar.max = total;
        bar.value = done;
        refs.progressBox.append(ph, bar);
      } else {
        refs.progressBox.hidden = true;
      }

      // 4. Argue Composer vs Sealed Argument Plaque
      const showComposer = g.phase === "argue" && g.can_act && !g.finished;
      refs.composerBox.hidden = !showComposer;
      refs.argSubmitBtn.disabled = busy || !showComposer;

      if (g.phase === "argue" && g.my_argument) {
        refs.sealedBox.hidden = false;
        refs.sealedBox.replaceChildren(
          el("div", "v15b-sec-title", "✦ 你的辩词已封存呈堂（等待其余辩手）"),
          el("div", "", `「${g.my_argument}」`),
        );
      } else {
        refs.sealedBox.hidden = true;
      }

      // 5. Verdict Banner (verdict / finished)
      const verdict = g.verdict;
      if ((g.phase === "verdict" || g.phase === "finished") && verdict) {
        refs.verdictBox.hidden = false;
        refs.verdictBox.replaceChildren();
        const vh = el("div", "v15b-sec-head");
        const isLlm = verdict.source === "llm";
        vh.append(
          el("h3", "v15b-sec-title", `⚖ ${verdict.judge_persona || "星穹大法官"} · 落槌裁决`),
          el("span", `v15b-pill ${isLlm ? "is-violet" : "is-gold"}`, isLlm ? "✦ 模型大法官锐评" : "⚙ 规则法典锐评"),
        );
        const commentEl = el("blockquote", "sc-verdict-comment", verdict.comment || "");
        const footer = el("div", "v15b-sec-head");
        if (verdict.bonus_seat_name) {
          footer.append(el("span", "v15b-pill is-gold", `♛ 法官锐评 MVP (+1分)：${verdict.bonus_seat_name}`));
        }
        if (g.phase === "verdict" && !g.finished) {
          const isLast = Number(g.round || 1) >= Number(g.max_rounds || 3);
          const nextBtn = el("button", "v15b-btn v15b-btn-primary", isLast ? "宣布终局大状" : "敲槌进入下一案");
          nextBtn.type = "button";
          nextBtn.disabled = busy || !g.can_act;
          nextBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("next_round", {}, "推进下一案失败");
          });
          footer.append(nextBtn);
        }
        refs.verdictBox.append(vh, commentEl, footer);
      } else {
        refs.verdictBox.hidden = true;
      }

      // 6. Arguments Gallery (Anonymous Vote Cards OR Revealed Vote Tally Bars)
      const args = Array.isArray(g.arguments) ? g.arguments : [];
      if (args.length > 0 && (g.phase === "vote" || g.phase === "verdict" || g.phase === "finished")) {
        refs.argsWrap.hidden = false;
        refs.argsWrap.replaceChildren();
        const ah = el("div", "v15b-sec-head");
        ah.append(
          el("h3", "v15b-sec-title", g.phase === "vote" ? "匿名法庭呈堂辩词（选出最绝的一席）" : "本案辩词揭晓与得票统计"),
          el("span", "v15b-sec-meta", g.phase === "vote" ? "每获 1 票 +2 分 · 不可自投" : "按本轮得分由高到低排序"),
        );

        const grid = el("div", "sc-args-grid");
        const maxVotes = Math.max(1, ...args.map((a) => Number(a.votes || 0)));

        args.forEach((arg) => {
          const votedThis = Boolean(g.my_vote && g.my_vote === arg.target_seat_id);
          const card = el(
            "article",
            `sc-arg-card${votedThis ? " is-voted" : ""}${arg.judge_bonus ? " is-mvp" : ""}${arg.is_self ? " is-self" : ""}`,
          );
          const top = el("div", "v15b-sec-head");
          const titleLabel = arg.author_name
            ? `${arg.judge_bonus ? "♛ " : ""}${arg.author_name}${arg.is_self ? " (你)" : ""}`
            : `${arg.label || "匿名辩席"}${arg.is_self ? " (你的辩词)" : ""}`;
          top.append(el("strong", "v15b-sec-title", titleLabel));

          if (arg.judge_bonus) {
            top.append(el("span", "v15b-pill is-gold", "♛ 法官 MVP +1"));
          } else if (votedThis && g.phase === "vote") {
            top.append(el("span", "v15b-pill is-cinnabar", "★ 已投此席"));
          } else if (arg.round_points !== null && arg.round_points !== undefined) {
            top.append(el("span", "v15b-pill is-emerald", `+${arg.round_points} 分`));
          }

          const quote = el("p", "sc-arg-quote", `「${arg.text || ""}」`);
          card.append(top, quote);

          if (g.phase === "vote") {
            if (arg.is_self) {
              const dis = el("button", "v15b-btn v15b-btn-sm", "本人辩词（不可自投）");
              dis.type = "button";
              dis.disabled = true;
              card.append(dis);
            } else {
              const vBtn = el(
                "button",
                `v15b-btn v15b-btn-sm ${votedThis ? "v15b-btn-brass" : "v15b-btn-primary"}`,
                votedThis ? "★ 已投陪审票" : "投给此辩词 (+2分)",
              );
              vBtn.type = "button";
              vBtn.disabled = busy || !g.can_act;
              vBtn.addEventListener("click", () => {
                getSfx().place?.();
                sendAction("vote", { target_seat_id: arg.target_seat_id }, "投票失败");
              });
              card.append(vBtn);
            }
          } else {
            // Revealed tally bar & voter list
            const tally = el("div", "sc-vote-bar-row");
            const vCnt = Number(arg.votes || 0);
            const tHead = el("div", "v15b-sec-head");
            tHead.append(
              el("span", "v15b-sec-meta", `陪审得票：${vCnt} 票 (+${arg.vote_points || 0}分)`),
              el("span", "v15b-sec-meta", arg.judge_bonus ? "含法官锐评 +1 分" : ""),
            );
            const bar = el("progress", `v15b-progress${arg.judge_bonus ? "" : " is-info"}`);
            bar.max = maxVotes;
            bar.value = vCnt;
            tally.append(tHead, bar);

            if (Array.isArray(arg.voters) && arg.voters.length) {
              const vRow = el("div", "sc-voters-row");
              vRow.append(el("span", "", `投票陪审员：${arg.voters.map((v) => v.name).join("、")}`));
              tally.append(vRow);
            }
            card.append(tally);
          }

          grid.append(card);
        });

        refs.argsWrap.append(ah, grid);
      } else {
        refs.argsWrap.hidden = true;
      }

      // 7. Past Cases History (when >1 round completed)
      const hist = Array.isArray(g.round_history) ? g.round_history : [];
      if (hist.length > 0 && (g.round > 1 || g.finished)) {
        refs.historyBox.hidden = false;
        refs.historyBox.replaceChildren(el("h3", "v15b-sec-title", "历案判词归档"));
        const list = el("div", "trpg-chronicle-list");
        hist.slice().reverse().forEach((h) => {
          list.append(
            el("div", "trpg-chronicle-item", `第 ${h.round} 案《${h.case_title}》：${h.comment}`),
          );
        });
        refs.historyBox.append(list);
      } else {
        refs.historyBox.hidden = true;
      }
    }

    /* ========================================================================
       GAME 4: MINI-TRPG (10回合微跑团 — ANIMATED CANVAS D20!)
       ======================================================================== */

    function drawSingleD20(ctx, cx, cy, R, roll, progress, isLight) {
      const settling = progress < 1;
      const easeOut = 1 - Math.pow(1 - Math.min(1, progress), 3);
      const spinAngle = settling ? (1 - easeOut) * Math.PI * 3.2 : 0;
      const bounce = settling ? Math.sin(progress * Math.PI * 5) * (1 - easeOut) * 6 : 0;
      const scale = settling ? (0.86 + 0.14 * easeOut + Math.sin(progress * Math.PI) * 0.08) : 1;

      const isCrit20 = !settling && Boolean(roll.crit_success);
      const isCrit1 = !settling && Boolean(roll.crit_fail);
      const isSuccess = !settling && Boolean(roll.success);

      ctx.save();
      ctx.translate(cx, cy + bounce);

      // 1. Nat 20 Golden Starburst Aura / Nat 1 Crimson Glow
      if (isCrit20) {
        const rays = 12;
        const rot = (performance.now() * 0.0012) % (Math.PI * 2);
        const aura = ctx.createRadialGradient(0, 0, R * 0.4, 0, 0, R * 1.55);
        aura.addColorStop(0, "rgba(255, 232, 150, 0.55)");
        aura.addColorStop(0.55, "rgba(245, 185, 66, 0.22)");
        aura.addColorStop(1, "rgba(245, 185, 66, 0)");
        ctx.fillStyle = aura;
        ctx.beginPath();
        ctx.arc(0, 0, R * 1.55, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = "rgba(254, 240, 138, 0.72)";
        ctx.lineWidth = 1.6;
        for (let i = 0; i < rays; i += 1) {
          const a = rot + (i * Math.PI * 2) / rays;
          ctx.beginPath();
          ctx.moveTo(Math.cos(a) * (R * 1.02), Math.sin(a) * (R * 1.02));
          ctx.lineTo(Math.cos(a) * (R * 1.38), Math.sin(a) * (R * 1.38));
          ctx.stroke();
        }
      } else if (isCrit1) {
        const aura = ctx.createRadialGradient(0, 0, R * 0.3, 0, 0, R * 1.45);
        aura.addColorStop(0, "rgba(228, 107, 88, 0.48)");
        aura.addColorStop(1, "rgba(228, 107, 88, 0)");
        ctx.fillStyle = aura;
        ctx.beginPath();
        ctx.arc(0, 0, R * 1.45, 0, Math.PI * 2);
        ctx.fill();
      }

      // 2. Faceted 20-Sided Icosahedron Body
      ctx.save();
      ctx.scale(scale, scale);
      ctx.rotate(spinAngle);

      const outerPts = [];
      for (let i = 0; i < 6; i += 1) {
        const a = -Math.PI / 2 + (i * Math.PI) / 3;
        outerPts.push([Math.cos(a) * R, Math.sin(a) * R]);
      }
      const innerPts = [
        [0, -R * 0.56],
        [R * 0.52, R * 0.32],
        [-R * 0.52, R * 0.32],
      ];

      // Body gradient by outcome
      const bodyGrad = ctx.createLinearGradient(-R, -R, R, R);
      if (isCrit20) {
        bodyGrad.addColorStop(0, "#fff2b2");
        bodyGrad.addColorStop(0.45, "#d49b35");
        bodyGrad.addColorStop(1, "#7c4a0d");
      } else if (isCrit1) {
        bodyGrad.addColorStop(0, "#fca5a5");
        bodyGrad.addColorStop(0.45, "#b91c1c");
        bodyGrad.addColorStop(1, "#450a0a");
      } else if (isSuccess) {
        bodyGrad.addColorStop(0, isLight ? "#34d399" : "#256d57");
        bodyGrad.addColorStop(0.5, isLight ? "#059669" : "#153f43");
        bodyGrad.addColorStop(1, isLight ? "#065f46" : "#0b222c");
      } else {
        bodyGrad.addColorStop(0, isLight ? "#64748b" : "#273b72");
        bodyGrad.addColorStop(0.55, isLight ? "#334155" : "#142042");
        bodyGrad.addColorStop(1, isLight ? "#1e293b" : "#091024");
      }

      ctx.beginPath();
      outerPts.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
      ctx.closePath();
      ctx.fillStyle = bodyGrad;
      ctx.fill();

      // Specular top facets
      ctx.fillStyle = "rgba(255, 255, 255, 0.14)";
      ctx.beginPath();
      ctx.moveTo(outerPts[0][0], outerPts[0][1]);
      ctx.lineTo(outerPts[1][0], outerPts[1][1]);
      ctx.lineTo(innerPts[0][0], innerPts[0][1]);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = "rgba(0, 0, 0, 0.18)";
      ctx.beginPath();
      ctx.moveTo(outerPts[3][0], outerPts[3][1]);
      ctx.lineTo(outerPts[2][0], outerPts[2][1]);
      ctx.lineTo(innerPts[1][0], innerPts[1][1]);
      ctx.closePath();
      ctx.fill();

      // Brass icosahedron facet lines
      const wireColor = isCrit20 ? "#fff8db" : (isCrit1 ? "#fecaca" : "#e6c37a");
      ctx.strokeStyle = wireColor;
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Outer hexagon rim
      ctx.beginPath();
      outerPts.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
      ctx.closePath();
      ctx.stroke();

      // Inner triangle + spokes connecting to hexagon vertices
      ctx.lineWidth = 1.1;
      ctx.globalAlpha = 0.78;
      ctx.beginPath();
      ctx.moveTo(innerPts[0][0], innerPts[0][1]);
      ctx.lineTo(innerPts[1][0], innerPts[1][1]);
      ctx.lineTo(innerPts[2][0], innerPts[2][1]);
      ctx.closePath();
      ctx.stroke();

      const spokes = [
        [0, 0], [1, 0], [5, 0],
        [1, 1], [2, 1], [3, 1],
        [3, 2], [4, 2], [5, 2],
      ];
      spokes.forEach(([oi, ii]) => {
        ctx.beginPath();
        ctx.moveTo(outerPts[oi][0], outerPts[oi][1]);
        ctx.lineTo(innerPts[ii][0], innerPts[ii][1]);
        ctx.stroke();
      });

      // Crimson fracture cracks on Nat 1!
      if (isCrit1) {
        ctx.globalAlpha = 0.95;
        ctx.strokeStyle = "#fef2f2";
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(-R * 0.55, -R * 0.35);
        ctx.lineTo(-R * 0.15, -R * 0.08);
        ctx.lineTo(R * 0.22, -R * 0.42);
        ctx.moveTo(-R * 0.15, -R * 0.08);
        ctx.lineTo(R * 0.34, R * 0.38);
        ctx.stroke();
      }
      ctx.restore();

      // 3. Number readout (cycles smoothly during tumble, locks onto authoritative roll.d20!)
      const displayVal = settling
        ? (((Math.floor(performance.now() / 55) + Number(roll.d20 || 1) * 7) % 20) + 1)
        : Number(roll.d20 || 1);
      ctx.fillStyle = isCrit20 ? "#1a1204" : "#fff8eb";
      ctx.font = `900 ${Math.round(R * 0.54)}px Georgia, "Songti SC", serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(String(displayVal), 0, 2);

      // 4. Hero name + outcome tag beneath die
      ctx.fillStyle = isLight ? "#1a233b" : "#f1eadb";
      ctx.font = '800 12px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.fillText(shortName(roll.name, 7), 0, R + 18);

      let badge = `${roll.total} / DC ${roll.dc}`;
      let badgeColor = isLight ? "#3f4b68" : "#bcc3d8";
      if (!settling) {
        if (isCrit20) {
          badge = "✦ 大成功 NAT 20!";
          badgeColor = isLight ? "#9c7124" : "#fde68a";
        } else if (isCrit1) {
          badge = "✹ 大失败 NAT 1!";
          badgeColor = isLight ? "#b53d2a" : "#fca5a5";
        } else if (isSuccess) {
          badge = `✓ 成功 (${roll.total}/${roll.dc})`;
          badgeColor = isLight ? "#166a49" : "#7ee3b8";
        } else {
          badge = `✕ 失利 (${roll.total}/${roll.dc})`;
          badgeColor = isLight ? "#b53d2a" : "#e46b58";
        }
      }
      ctx.fillStyle = badgeColor;
      ctx.font = '800 11.5px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.fillText(badge, 0, R + 36);

      if (!settling && roll.rerolled) {
        ctx.fillStyle = isLight ? "#5b3a9e" : "#bfa8f6";
        ctx.font = '700 10px "PingFang SC", sans-serif';
        ctx.fillText(`烟雾重掷 ${roll.original_d20}→${roll.d20}`, 0, -R - 12);
      }

      ctx.restore();
    }

    function drawTrpgD20Canvas(g, now = performance.now()) {
      if (!shell || shell.gameType !== "mini_trpg" || !shell.refs?.d20Canvas || !g?.last_resolution) return;
      const canvas = shell.refs.d20Canvas;
      const W = 620;
      const H = 215;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const rolls = Array.isArray(g.last_resolution.rolls) ? g.last_resolution.rolls : [];

      // Background cosmic velvet / parchment
      const bg = ctx.createRadialGradient(W / 2, H / 2 - 10, 20, W / 2, H / 2, W * 0.56);
      if (isLight) {
        bg.addColorStop(0, "#fdf9ef");
        bg.addColorStop(1, "#e7dcc4");
      } else {
        bg.addColorStop(0, "#142042");
        bg.addColorStop(1, "#060b19");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Decorative engraved brass frame lines
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.35)" : "rgba(207, 169, 98, 0.28)";
      ctx.lineWidth = 1;
      ctx.strokeRect(8, 8, W - 16, H - 16);

      if (!rolls.length) return;
      const count = rolls.length;
      const slotW = (W - 36) / count;
      const radius = clamp(Math.min(slotW * 0.33, 46), 30, 46);
      const elapsed = isLite() ? 2000 : Math.max(0, now - trpgAnimStart);

      rolls.forEach((roll, idx) => {
        const cx = 18 + slotW * (idx + 0.5);
        const cy = H * 0.45;
        const stagger = idx * 120;
        const p = clamp((elapsed - stagger) / 760, 0, 1);
        drawSingleD20(ctx, cx, cy, radius, roll, p, isLight);
      });
    }

    function updateTrpgCounter(refs, maxLen = 140) {
      if (!refs?.customInput || !refs?.customCounter) return;
      const len = refs.customInput.value.length;
      refs.customCounter.textContent = `${len} / ${maxLen}`;
      refs.customCounter.classList.toggle("is-warn", len >= maxLen - 15);
    }

    function buildTrpgActPayload(base) {
      const payload = { ...base };
      if (trpgSelectedItem) {
        payload.use_item = trpgSelectedItem;
        if (trpgSelectedItem === "star_potion" && trpgHealTarget) {
          payload.target_seat_id = trpgHealTarget;
        }
      }
      return payload;
    }

    function bindTrpgPersistentEvents(refs) {
      refs.customInput.addEventListener("input", () => {
        trpgActionDraft = refs.customInput.value;
        const maxLen = Number(host.getRoom?.()?.game?.max_action_text_length || 140);
        updateTrpgCounter(refs, maxLen);
      });

      const doSubmitCustom = () => {
        const g = host.getRoom?.()?.game;
        if (!g || g.phase !== "scene" || !g.can_act || busy) return;
        const text = refs.customInput.value.trim();
        if (!text) {
          host.showToast?.("请输入自由行动描述，或直接点击上方推荐战术卡片！");
          return;
        }
        const payload = buildTrpgActPayload({ text });
        if (trpgSelectedStat) payload.stat = trpgSelectedStat;
        getSfx().place?.();
        sendAction("act", payload, "提交行动失败").then((res) => {
          if (res) {
            trpgActionDraft = "";
            trpgSelectedStat = "";
            trpgSelectedItem = "";
            trpgHealTarget = "";
            refs.customInput.value = "";
            updateTrpgCounter(refs, Number(g.max_action_text_length || 140));
          }
        });
      };

      refs.customSubmitBtn.addEventListener("click", doSubmitCustom);
      refs.customInput.addEventListener("keydown", (ev) => {
        if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
          ev.preventDefault();
          doSubmitCustom();
        }
      });

      refs.d20Canvas.addEventListener("click", () => {
        const g = host.getRoom?.()?.game;
        if (!g?.last_resolution) return;
        trpgAnimStart = performance.now();
        getSfx().chime?.();
        drawTrpgD20Canvas(g, trpgAnimStart);
        if (shouldAnimateActive()) ensureRaf();
      });
    }

    function renderMiniTrpg(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.mini_trpg)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.round}:${g.viewer_seat_id || ""}:${g.last_resolution?.narration_source || ""}:${trpgSelectedStat}:${trpgSelectedItem}:${trpgHealTarget}:${busy ? 1 : 0}`;
      if (sig === renderKeys.mini_trpg) return;
      renderKeys.mini_trpg = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "mini_trpg");
        return;
      }

      maybeCelebrate(room, g);

      const refs = sh.refs;
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const maxLen = Number(g.max_action_text_length || 140);
      refs.customInput.maxLength = maxLen;

      // Preserve free-text draft across 1s polls; clear only when round changes!
      const roundKey = `${g.round}:${g.phase === "pick_class" ? "pick" : "run"}`;
      if (roundKey !== trpgRoundSig) {
        trpgRoundSig = roundKey;
        trpgActionDraft = "";
        trpgSelectedStat = "";
        trpgSelectedItem = "";
        trpgHealTarget = "";
        refs.customInput.value = "";
      } else if (document.activeElement !== refs.customInput && refs.customInput.value !== trpgActionDraft) {
        refs.customInput.value = trpgActionDraft;
      }
      if (trpgSelectedItem && (!mySeat || !(mySeat.items || []).includes(trpgSelectedItem))) {
        trpgSelectedItem = "";
        trpgHealTarget = "";
      }
      updateTrpgCounter(refs, maxLen);

      const scene = g.scene || {};
      const scenario = g.scenario || {};
      const isBossRound = Boolean(scene.is_boss_scene || Number(g.round || 1) >= 8);
      const phaseLabels = {
        pick_class: "集结选职",
        scene: isBossRound ? "首领高潮" : "探索行动",
        resolution: "D20 检定结算",
        finished: g.winner === "party" ? "冒险凯旋" : "冒险落幕",
      };
      const pills = [
        { text: `第 ${g.round || 1}/${g.max_rounds || 10} 幕`, cls: isBossRound ? "is-cinnabar" : "is-gold" },
        { text: phaseLabels[g.phase] || g.phase, cls: "is-violet" },
      ];
      if (g.boss_weakened) pills.push({ text: "✦ 弱点洞穿 +2伤", cls: "is-emerald" });
      renderCommonActiveChrome(sh, room, g, "mini_trpg", pills);

      // 1. Campaign Header + Progress & Boss HP Meters
      refs.campaignHead.classList.toggle("is-boss", isBossRound && g.phase !== "pick_class");
      refs.campaignHead.replaceChildren();
      const ch = el("div", "v15b-sec-head");
      ch.append(
        el("h3", "sc-case-title", scenario.title ? `《${scenario.title}》` : "星穹十幕微跑团"),
        el("span", "v15b-pill is-gold", scenario.theme_tag || "星穹剧本"),
      );
      refs.campaignHead.append(ch);
      if (scenario.subtitle) {
        refs.campaignHead.append(el("div", "v15b-muted", `${scenario.subtitle} · 终章首领：${scenario.boss_name || ""}`));
      }

      if (g.phase !== "pick_class") {
        const meters = el("div", "trpg-meters-grid");
        // Exploration Progress Meter
        const progBox = el("div", "trpg-meter-box");
        const pHead = el("div", "v15b-sec-head");
        pHead.append(
          el("span", "v15b-sec-title", "✦ 探索进度"),
          el("span", "v15b-sec-meta", g.boss_weakened ? `${g.progress}/${g.progress_goal} (已达标 · 破防+2)` : `${g.progress || 0} / ${g.progress_goal || 6}`),
        );
        const pBar = el("progress", `v15b-progress${g.boss_weakened ? " is-emerald" : ""}`);
        pBar.max = Math.max(1, Number(g.progress_goal || 6));
        pBar.value = Math.min(pBar.max, Number(g.progress || 0));
        progBox.append(pHead, pBar);
        meters.append(progBox);

        // Boss HP Meter (highlighted on climax rounds 8-10, visible anytime during adventure!)
        const bossBox = el("div", `trpg-meter-box${isBossRound ? " is-boss" : ""}`);
        const bHead = el("div", "v15b-sec-head");
        bHead.append(
          el("span", "v15b-sec-title", `${isBossRound ? "⚔ " : ""}${scenario.boss_name || "终章首领"}`),
          el("span", "v15b-sec-meta", `HP ${g.boss_hp ?? 0} / ${g.boss_max_hp || 1}`),
        );
        const bBar = el("progress", "v15b-progress is-danger");
        bBar.max = Math.max(1, Number(g.boss_max_hp || 1));
        bBar.value = Math.max(0, Number(g.boss_hp ?? 0));
        bossBox.append(bHead, bBar);
        meters.append(bossBox);

        refs.campaignHead.append(meters);
      }

      // 2. Party Roster Bar
      refs.partyGrid.replaceChildren();
      seats.forEach((s) => {
        const isMe = s.seat_id === g.viewer_seat_id;
        const card = el("div", `trpg-hero-card${isMe ? " is-me" : ""}${!s.alive ? " is-downed" : ""}`);
        const top = el("div", "blk-seat-top");
        top.append(
          el("span", "blk-seat-id", `${shortName(s.name, 7)}${isMe ? " (你)" : ""}${s.is_ai ? " · AI" : ""}`),
          el("span", `v15b-pill ${!s.alive ? "is-cinnabar" : "is-gold"}`, s.class_name || "待选职业"),
        );

        const hpRow = el("div", "v15b-sec-head");
        hpRow.append(
          el("span", "v15b-sec-meta", s.alive ? `HP ${s.hp}/${s.max_hp || 20}` : "☠ 濒危倒地（药剂可救）"),
          el("span", "v15b-sec-meta", g.phase === "scene" ? (s.acted ? "✓ 已宣言" : "待行动") : ""),
        );
        const hpBar = el("progress", `v15b-progress ${s.hp <= Math.ceil((s.max_hp || 20) * 0.35) ? "is-danger" : "is-emerald"}`);
        hpBar.max = Math.max(1, Number(s.max_hp || 20));
        hpBar.value = Math.max(0, Number(s.hp || 0));

        card.append(top, hpRow, hpBar);

        if (s.class_id && s.stats) {
          const stRow = el("div", "trpg-stats-row");
          STAT_KEYS.forEach((k) => {
            const chip = el("div", "trpg-stat-chip");
            chip.append(el("span", "", STAT_SHORT[k]), el("strong", "", `+${s.stats[k] ?? 0}`));
            stRow.append(chip);
          });
          card.append(stRow);
        }

        const itemDetails = Array.isArray(s.items_detail) ? s.items_detail : [];
        if (itemDetails.length) {
          const iRow = el("div", "v15b-pills");
          itemDetails.forEach((it) => {
            iRow.append(el("span", "v15b-pill is-info", `${it.name}`));
          });
          card.append(iRow);
        }

        refs.partyGrid.append(card);
      });

      // 3. Phase Switching
      const isPick = g.phase === "pick_class";
      const isScene = g.phase === "scene";
      const isRes = g.phase === "resolution" || (g.phase === "finished" && Boolean(g.last_resolution));
      refs.pickWrap.hidden = !isPick;
      refs.sceneWrap.hidden = !isScene;
      refs.resWrap.hidden = !isRes;

      // --- PHASE 1: pick_class ---
      if (isPick) {
        // 4-Scenario Selector
        refs.scenarioBox.replaceChildren();
        const shHead = el("div", "v15b-sec-head");
        shHead.append(
          el("h3", "v15b-sec-title", "✦ 第一步：选择 10 回合星穹剧本"),
          el("span", "v15b-sec-meta", "点击随时切换，全员同步"),
        );
        const scGrid = el("div", "trpg-scenarios-grid");
        (g.scenarios_catalog || []).forEach((sc) => {
          const isSel = sc.scenario_id === scenario.scenario_id;
          const btn = el("button", `trpg-scenario-card${isSel ? " is-selected" : ""}`);
          btn.type = "button";
          btn.disabled = busy || !g.can_act;
          const top = el("div", "v15b-sec-head");
          top.append(
            el("strong", "v15b-sec-title", `《${sc.title}》`),
            el("span", "v15b-pill is-gold", sc.theme_tag),
          );
          btn.append(
            top,
            el("span", "v15b-muted", sc.subtitle),
            el("span", "v15b-sec-meta", `首领：${sc.boss_name}`),
          );
          btn.addEventListener("click", () => {
            getSfx().click?.();
            sendAction("select_scenario", { scenario_id: sc.scenario_id }, "切换剧本失败");
          });
          scGrid.append(btn);
        });
        refs.scenarioBox.append(shHead, scGrid);
        if (scenario.intro) {
          refs.scenarioBox.append(el("div", "sc-my-sealed", scenario.intro));
        }

        // 4 Class Cards + Start Adventure Button
        refs.classBox.replaceChildren();
        const clHead = el("div", "v15b-sec-head");
        clHead.append(
          el("h3", "v15b-sec-title", "✦ 第二步：挑选你的冒险职业"),
          el("span", "v15b-sec-meta", mySeat?.class_name ? `当前已选：${mySeat.class_name}` : "选好即刻整装，或直接点开始自动补齐"),
        );
        const clGrid = el("div", "trpg-classes-grid");
        const itemsCat = g.items_catalog || {};
        (g.classes_catalog || []).forEach((cls) => {
          const isSel = mySeat?.class_id === cls.class_id;
          const btn = el("button", `trpg-class-card${isSel ? " is-selected" : ""}`);
          btn.type = "button";
          btn.disabled = busy || !g.can_act;
          const top = el("div", "v15b-sec-head");
          top.append(
            el("strong", "v15b-sec-title", `${TRPG_CLASS_ICONS[cls.icon] || "✦"} ${cls.name}`),
            el("span", "v15b-pill is-emerald", `HP ${cls.max_hp}`),
          );
          const stRow = el("div", "trpg-stats-row");
          STAT_KEYS.forEach((k) => {
            const chip = el("div", "trpg-stat-chip");
            chip.append(el("span", "", STAT_FULL[k]), el("strong", "", `+${cls.stats?.[k] ?? 0}`));
            stRow.append(chip);
          });
          const itNames = (cls.starting_items || []).map((id) => itemsCat[id]?.name || id).join(" · ");
          btn.append(
            top,
            el("span", "v15b-sec-meta", `${cls.role_tag} · 初始道具：${itNames}`),
            stRow,
            el("span", "v15b-muted", cls.passive),
          );
          btn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("choose_class", { class_id: cls.class_id }, "选择职业失败");
          });
          clGrid.append(btn);
        });

        const startRow = el("div", "v15b-lobby-actions");
        const launchBtn = el("button", "v15b-btn v15b-btn-primary", "⚔ 开始冒险（未选职自动分配）");
        launchBtn.type = "button";
        launchBtn.disabled = busy || !g.can_act;
        launchBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction("start_adventure", {}, "启动冒险失败");
        });
        startRow.append(launchBtn);
        refs.classBox.append(clHead, clGrid, startRow);
      }

      // --- PHASE 2: scene ---
      if (isScene) {
        refs.sceneStoryBox.replaceChildren();
        const stHead = el("div", "v15b-sec-head");
        stHead.append(
          el("span", `v15b-pill ${isBossRound ? "is-cinnabar" : "is-gold"}`, isBossRound ? `⚔ 第 ${g.round} 幕 · 首领激战` : `第 ${g.round} / ${g.max_rounds || 10} 幕`),
          el("span", "v15b-pill is-info", `已宣言 ${g.party_acted_count || 0}/${g.party_alive_count || seats.length}`),
        );
        refs.sceneStoryBox.append(
          stHead,
          el("h3", "trpg-scene-title", scene.title || "星穹遭遇"),
          el("p", "trpg-scene-desc", scene.description || ""),
        );

        const canSubmitAct = Boolean(g.can_act && mySeat && mySeat.alive && !mySeat.acted && !g.finished);

        // Consumable Item Toggle Bar
        refs.itemBarBox.hidden = !canSubmitAct;
        if (canSubmitAct) {
          refs.itemBarBox.replaceChildren();
          const ih = el("div", "v15b-sec-head");
          ih.append(
            el("h3", "v15b-sec-title", "随身消耗道具（可叠加于本次行动）"),
            el("span", "v15b-sec-meta", trpgSelectedItem ? "已挂载道具 · 将随本次检定触发" : "点击选择，再点取消"),
          );
          const iRow = el("div", "v15b-row-wrap");
          const myItems = Array.isArray(mySeat.items_detail) ? mySeat.items_detail : [];
          if (!myItems.length) {
            iRow.append(el("span", "v15b-muted", "背包道具已耗尽（掷出大成功 20 有机会拾获补给！）"));
          } else {
            const seenItemIds = new Set();
            myItems.forEach((it) => {
              if (seenItemIds.has(it.item_id)) return;
              seenItemIds.add(it.item_id);
              const count = myItems.filter((x) => x.item_id === it.item_id).length;
              const isSel = trpgSelectedItem === it.item_id;
              const ib = el(
                "button",
                `v15b-btn v15b-btn-sm${isSel ? " is-active" : ""}`,
                `${it.name}${count > 1 ? ` ×${count}` : ""} (${it.short_effect})`,
              );
              ib.type = "button";
              ib.title = it.desc || "";
              ib.addEventListener("click", () => {
                trpgSelectedItem = isSel ? "" : it.item_id;
                if (trpgSelectedItem !== "star_potion") trpgHealTarget = "";
                getSfx().click?.();
                invalidate("mini_trpg");
                render();
              });
              iRow.append(ib);
            });
          }
          refs.itemBarBox.append(ih, iRow);

          // Optional heal target selector when star_potion is armed and >1 seat
          if (trpgSelectedItem === "star_potion" && seats.length > 1) {
            const tRow = el("div", "v15b-row-wrap");
            tRow.append(el("span", "v15b-ctrl-label", "药剂施救目标："));
            seats.forEach((s) => {
              const chosen = (trpgHealTarget || mySeat.seat_id) === s.seat_id;
              const tb = el(
                "button",
                `v15b-btn v15b-btn-xs${chosen ? " is-active" : ""}`,
                `${shortName(s.name, 6)} (${s.alive ? `HP ${s.hp}/${s.max_hp}` : "倒地急需救治!"})`,
              );
              tb.type = "button";
              tb.addEventListener("click", () => {
                trpgHealTarget = s.seat_id;
                getSfx().click?.();
                invalidate("mini_trpg");
                render();
              });
              tRow.append(tb);
            });
            refs.itemBarBox.append(tRow);
          }
        }

        // 3 One-Click Tactical Approach Cards
        refs.choicesBox.hidden = !canSubmitAct;
        if (canSubmitAct) {
          refs.choicesBox.replaceChildren();
          const chHead = el("div", "v15b-sec-head");
          chHead.append(
            el("h3", "v15b-sec-title", "一键战术行动方案"),
            el("span", "v15b-sec-meta", "点击立即宣言并掷 D20 检定"),
          );
          const cGrid = el("div", "trpg-choices-grid");
          (scene.choices || []).forEach((choice) => {
            const myStatBonus = Number(mySeat?.stats?.[choice.stat] ?? 0);
            const itemBonus = trpgSelectedItem === "fate_charm" ? 4 : 0;
            const needRoll = clamp(Number(choice.dc) - myStatBonus - itemBonus, 2, 20);
            const btn = el("button", "trpg-choice-btn");
            btn.type = "button";
            btn.disabled = busy;
            const tags = el("div", "v15b-pills");
            tags.append(
              el("span", "v15b-pill is-gold", `${choice.stat_label} +${myStatBonus}`),
              el("span", "v15b-pill is-cinnabar", `DC ${choice.dc}`),
              el("span", "v15b-pill is-emerald", `需骰 ≥ ${needRoll}`),
            );
            btn.append(el("div", "trpg-choice-label", choice.label), tags);
            btn.addEventListener("click", () => {
              getSfx().place?.();
              sendAction("act", buildTrpgActPayload({ choice_index: choice.index }), "执行战术行动失败").then((res) => {
                if (res) {
                  trpgSelectedItem = "";
                  trpgHealTarget = "";
                }
              });
            });
            cGrid.append(btn);
          });
          refs.choicesBox.append(chHead, cGrid);
        }

        // Persistent Custom Free-Text Action Composer
        refs.customActBox.hidden = !canSubmitAct;
        refs.customSubmitBtn.disabled = busy || !canSubmitAct;
        if (canSubmitAct) {
          refs.statPickerRow.replaceChildren();
          const autoBtn = el("button", `v15b-btn v15b-btn-xs${!trpgSelectedStat ? " is-active" : ""}`, "自动匹配属性");
          autoBtn.type = "button";
          autoBtn.addEventListener("click", () => {
            trpgSelectedStat = "";
            getSfx().click?.();
            invalidate("mini_trpg");
            render();
          });
          refs.statPickerRow.append(autoBtn);
          STAT_KEYS.forEach((k) => {
            const bonus = Number(mySeat?.stats?.[k] ?? 0);
            const sb = el("button", `v15b-btn v15b-btn-xs${trpgSelectedStat === k ? " is-active" : ""}`, `${STAT_FULL[k]} +${bonus}`);
            sb.type = "button";
            sb.addEventListener("click", () => {
              trpgSelectedStat = k;
              getSfx().click?.();
              invalidate("mini_trpg");
              render();
            });
            refs.statPickerRow.append(sb);
          });
        }

        // Already acted or downed banner
        if (!canSubmitAct) {
          refs.actedStatusBox.hidden = false;
          refs.actedStatusBox.replaceChildren();
          if (!mySeat) {
            refs.actedStatusBox.append(el("span", "v15b-muted", "观战席正在见证冒险小队的抉择…"));
          } else if (!mySeat.alive) {
            refs.actedStatusBox.append(
              el("strong", "v15b-sec-title", "☠ 你当前处于濒危倒地状态"),
              el("span", "v15b-muted", "等待存活队友使用「星辉药剂」将你救起或推进本幕…"),
            );
          } else {
            refs.actedStatusBox.append(
              el("strong", "v15b-sec-title", `✦ 已宣言本幕行动：${mySeat.last_action || "准备就绪"}`),
              el("span", "v15b-muted", "等待其余冒险者完成宣言后同时掷下 D20！"),
            );
          }
        } else {
          refs.actedStatusBox.hidden = true;
        }
      }

      // --- PHASE 3: resolution (+ Animated D20 Canvas!) ---
      if (isRes && g.last_resolution) {
        const res = g.last_resolution;
        const rolls = Array.isArray(res.rolls) ? res.rolls : [];
        const nextAnimKey = `${res.round}:${rolls.map((r) => `${r.seat_id}=${r.d20}`).join(",")}`;
        if (nextAnimKey !== trpgAnimKey) {
          trpgAnimKey = nextAnimKey;
          trpgAnimStart = performance.now();
          getSfx().chime?.();
        }

        // DM Narration Card + Next Scene Button
        refs.dmBox.replaceChildren();
        const isLlm = res.narration_source === "llm";
        const dh = el("div", "v15b-sec-head");
        dh.append(
          el("h3", "v15b-sec-title", `第 ${res.round} 幕 · ${res.scene_title || "检定结算"}`),
          el("span", `v15b-pill ${isLlm ? "is-violet" : "is-gold"}`, isLlm ? "✦ AI 地下城主叙事" : "⚙ 星穹编年史叙事"),
        );
        const dmNar = el("div", "trpg-narration-box", res.narration || "");

        const deltaRow = el("div", "v15b-sec-head");
        const deltaPills = el("div", "v15b-pills");
        if (Number(res.total_progress_delta || 0) > 0) {
          deltaPills.append(el("span", "v15b-pill is-emerald", `探索进度 +${res.total_progress_delta}`));
        }
        if (Number(res.total_boss_damage || 0) > 0) {
          deltaPills.append(el("span", "v15b-pill is-cinnabar", `首领受创 -${res.total_boss_damage} HP`));
        }
        deltaRow.append(deltaPills);

        if (g.phase === "resolution" && !g.finished) {
          const isEnding = res.outcome_preview && res.outcome_preview !== "continue";
          const nextBtn = el("button", "v15b-btn v15b-btn-primary", isEnding ? "揭晓最终冒险结局" : "继续下一幕 ▸");
          nextBtn.type = "button";
          nextBtn.disabled = busy || !g.can_act;
          nextBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("next_scene", {}, "推进下一幕失败");
          });
          deltaRow.append(nextBtn);
        }
        refs.dmBox.append(dh, dmNar, deltaRow);

        // Individual Hero Roll Breakdown Cards
        refs.rollsBox.replaceChildren();
        rolls.forEach((r) => {
          const cls = r.crit_success
            ? "is-crit-success"
            : (r.crit_fail ? "is-crit-fail" : (r.success ? "is-success" : ""));
          const card = el("article", `trpg-roll-card ${cls}`);
          const top = el("div", "v15b-sec-head");
          top.append(
            el("strong", "v15b-sec-title", `${r.name} · ${r.class_name}`),
            el(
              "span",
              `v15b-pill ${r.crit_success ? "is-gold" : (r.crit_fail ? "is-cinnabar" : (r.success ? "is-emerald" : "is-cinnabar"))}`,
              r.crit_success ? "✦ NAT 20 大成功" : (r.crit_fail ? "✹ NAT 1 大失败" : (r.success ? "✓ 检定成功" : "✕ 检定失利")),
            ),
          );

          const itemPart = Number(r.item_bonus || 0) > 0 ? ` + 道具(${r.item_bonus})` : "";
          const formula = `D20(${r.d20}) + ${r.stat_label}(+${r.stat_bonus})${itemPart} = ${r.total} vs DC ${r.dc}`;
          const fEl = el("div", "trpg-roll-formula", formula);

          const actLine = el("div", "v15b-sec-meta", `行动：${r.action_text || ""}${r.used_item_name ? ` · 使用【${r.used_item_name}】` : ""}`);
          const outLine = el("div", "v15b-muted", r.outcome_text || "");

          const badges = el("div", "v15b-pills");
          if (Number(r.hp_delta || 0) !== 0) {
            const hd = Number(r.hp_delta);
            badges.append(el("span", `v15b-pill ${hd > 0 ? "is-emerald" : "is-cinnabar"}`, `HP ${hd > 0 ? `+${hd}` : hd} (${r.hp_after}/${r.max_hp})`));
          }
          if (Number(r.boss_damage || 0) > 0) {
            badges.append(el("span", "v15b-pill is-cinnabar", `⚔ 首领 -${r.boss_damage}`));
          }
          if (Number(r.progress_delta || 0) > 0) {
            badges.append(el("span", "v15b-pill is-gold", `进度 +${r.progress_delta}`));
          }
          if (r.loot_item) {
            badges.append(el("span", "v15b-pill is-violet", `拾获【${r.loot_item}】`));
          }

          card.append(top, fEl, actLine, outLine, badges);
          refs.rollsBox.append(card);
        });

        drawTrpgD20Canvas(g, performance.now());
        if (shouldAnimateActive()) ensureRaf();
      }

      // 4. Campaign Chronicle Archive
      const chron = Array.isArray(g.chronicle) ? g.chronicle : [];
      if (chron.length > 0 && g.phase !== "pick_class") {
        refs.chronicleBox.hidden = false;
        refs.chronicleBox.replaceChildren(el("h3", "v15b-sec-title", "冒险编年史 · 过往章节"));
        const list = el("div", "trpg-chronicle-list");
        chron.slice().reverse().forEach((c) => {
          list.append(el("div", "trpg-chronicle-item", `第 ${c.round} 幕「${c.scene_title}」：${c.narration}`));
        });
        refs.chronicleBox.append(list);
      } else {
        refs.chronicleBox.hidden = true;
      }
    }

    /* ========================================================================
       Public Module Interface
       ======================================================================== */

    function redrawActiveCanvas() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!room || !g || !shell) return;
      if (room.game_type === "blokus") {
        drawBlokusBoard(g);
      } else if (room.game_type === "carcassonne") {
        drawCarcassonnePreview(g);
        drawCarcassonneMap(g, performance.now());
        if (shouldAnimateActive()) ensureRaf();
      } else if (room.game_type === "mini_trpg" && g.last_resolution) {
        drawTrpgD20Canvas(g, performance.now());
        if (shouldAnimateActive()) ensureRaf();
      }
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });

      blSeqSig = "";
      blSelectedPiece = "";
      blRotation = 0;
      blFlip = false;
      blHoverAnchor = null;
      blPinnedAnchor = null;

      carcSeqSig = "";
      carcRotation = 0;
      carcZoom = 1.0;
      carcHoveredSlot = null;

      scRoundSig = "";
      scArgDraft = "";

      trpgRoundSig = "";
      trpgActionDraft = "";
      trpgSelectedStat = "";
      trpgSelectedItem = "";
      trpgHealTarget = "";
      trpgAnimKey = "";
      trpgAnimStart = 0;

      shell = null;
    }

    function render() {
      const room = host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v15Stage");

      if (!t || !V15_B_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v15Owner === "v15b") {
          stage.replaceChildren();
          delete stage.dataset.v15Owner;
          delete stage.dataset.v15Game;
          shell = null;
        }
        return;
      }

      if (!stage) return;
      stage.hidden = false;
      const sh = ensureShell(stage, t);

      if (t === "blokus") renderBlokus(sh, room);
      else if (t === "carcassonne") renderCarcassonne(sh, room);
      else if (t === "starlight_court") renderStarlightCourt(sh, room);
      else if (t === "mini_trpg") renderMiniTrpg(sh, room);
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

  window.GameCompanionV15B = {
    createModule,
    create: createModule,
  };
})();
