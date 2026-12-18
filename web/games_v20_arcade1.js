(() => {
  "use strict";

  /* ==========================================================================
     Starlight Observatory v0.20.0 — Arcade Bundle 1 (v20_arcade1)
     1. tetris_vs     (星穹俄罗斯方块对战) — Dual-Screen 60fps Neon Tetris
     2. air_hockey    (霓虹空气曲棍球)     — 60fps 2D Physics Air-Hockey Rink
     3. bubble_bobble (星晶泡泡龙对决)     — Odd-r Hex-Grid Crystal Shooter
     Strict CSP: Pure DOM API, zero dynamic inline markup, zero direct style mutations
     ========================================================================== */

  const V20_ARCADE1_GAMES = ["tetris_vs", "air_hockey", "bubble_bobble"];

  const GAME_META = {
    tetris_vs: {
      title: "星穹俄罗斯方块对战",
      kicker: "CONSTELLATION LXXXIII · TETROMINO DUALIS",
      subtitle: "7-Bag 竞技对战 · T-Spin 垃圾行互攻与单人竞速",
      desc: "双屏 10×20 同序列 7-Bag 公平开战！支持 60fps 丝滑下落、幽灵落点投影、暂存槽、下 5 块队列、T-Spin 与连消反击垃圾行，亦可切换单人 40 行冲刺或马拉松挑战。",
      rules: [
        "键盘操作：←/→ 移动，↑/X 顺时针旋转，Z 逆时针旋转，↓ 软降，Space 瞬间硬降，C/Shift 暂存（Hold），P 暂停；移动端支持下方大尺寸触控按键。",
        "公平同序列 7-Bag：每 7 块必含全部七种方块；双消发 1 行、三消发 2 行、四消（Tetris）发 4 行，T-Spin 与 Back-to-Back 及 REN 连击可叠加更高垃圾行，且优先抵消左侧红色待抬升垃圾条！",
        "对决模式下对手星灵 AI 会实时响应每一块落子，触顶 KO 或达到回合上限时按垃圾输出与分数决胜；单人模式可选择 40 行竞速冲刺或无尽马拉松。",
      ],
    },
    air_hockey: {
      title: "霓虹空气曲棍球",
      kicker: "CONSTELLATION LXXXIV · DISCUS NEONIS",
      subtitle: "60fps 物理冰球台 · 7 球决胜与高速折射抽射",
      desc: "在 600×900 星穹霓虹冰台上自由滑动击球手，打出贴墙折射与极限抽射，抢夺中场【霓虹加速】【冰冻门框】【双倍球速】三大星能道具，率先攻入目标球数主宰冰台！",
      rules: [
        "操控方式：在冰球台己方（下半场）直接移动鼠标或手指拖动击球器，也可使用 WASD / 方向键操控；无障碍一键【快速模拟一球】由服务端物理引擎完整演算一回合。",
        "中场星能道具：冰球撞击中场漂浮星核后立即生效——霓虹加速（+30% 击球爆发力）、冰冻门框（己方球门宽度缩窄 25%）、双倍球速（球速上限与壁面反弹飙升）。",
        "率先攻入目标球数（默认 7 球）立即赢得比赛；AI 反应速度、预判精度与击球力度随房间难度（简单 / 普通 / 困难）动态分级。",
      ],
    },
    bubble_bobble: {
      title: "星晶泡泡龙对决",
      kicker: "CONSTELLATION LXXXV · BULLAE CRYSTALLI",
      subtitle: "六角蜂窝折射发射 · 悬空雪崩坠落与干扰压制",
      desc: "精准操控多段借墙激光准星发射六角星晶，3 颗及以上同色连消爆破并切断上方支撑引发悬空晶球大雪崩！支持 1v1 压力泡互攻对决与单人清盘挑战。",
      rules: [
        "瞄准与发射：移动鼠标或手指拖动即可实时预览多段借墙反弹激光轨迹与吸附落点，点击/松手发射；右键画布、按 Space/S 或点击切换按钮可交换当前与下一颗星晶。",
        "连消与雪崩：同色 3 颗及以上立即碎裂爆破，失去顶部连接的悬空星晶会触发【雪崩坠落】额外双倍加分，并向对手发送压力泡（同时可抵消己方待压境压力泡）。",
        "对决模式下率先清空己方星晶或令对手星晶阵触底溢出即获胜；下方红线附近出现脉冲警报时请尽快消除底部或高挂支撑点！",
      ],
    },
  };

  /* ---------------- Tetris Constants ---------------- */

  const TET_W = 10;
  const TET_H = 20;
  const TET_DUEL_CW = 720;
  const TET_SOLO_CW = 460;
  const TET_CH = 524;

  const TET_DEFAULT_COLORS = {
    I: { fill: "#38bdf8", glow: "#bae6fd", name: "星轨长条" },
    O: { fill: "#facc15", glow: "#fef08a", name: "恒星方阵" },
    T: { fill: "#a855f7", glow: "#e9d5ff", name: "星枢T块" },
    S: { fill: "#34d399", glow: "#a7f3d0", name: "翠星S块" },
    Z: { fill: "#fb7185", glow: "#fecdd3", name: "绯星Z块" },
    J: { fill: "#60a5fa", glow: "#bfdbfe", name: "蓝星J块" },
    L: { fill: "#fb923c", glow: "#fed7aa", name: "琥珀L块" },
    G: { fill: "#64748b", glow: "#94a3b8", name: "星岩垃圾" },
  };

  const TET_DEFAULT_SHAPES = {
    I: [
      [[0, 0], [0, 1], [0, 2], [0, 3]],
      [[0, 0], [1, 0], [2, 0], [3, 0]],
      [[0, 0], [0, 1], [0, 2], [0, 3]],
      [[0, 0], [1, 0], [2, 0], [3, 0]],
    ],
    O: [
      [[0, 0], [0, 1], [1, 0], [1, 1]],
      [[0, 0], [0, 1], [1, 0], [1, 1]],
      [[0, 0], [0, 1], [1, 0], [1, 1]],
      [[0, 0], [0, 1], [1, 0], [1, 1]],
    ],
    T: [
      [[0, 1], [1, 0], [1, 1], [1, 2]],
      [[0, 0], [1, 0], [1, 1], [2, 0]],
      [[0, 0], [0, 1], [0, 2], [1, 1]],
      [[0, 1], [1, 0], [1, 1], [2, 1]],
    ],
    S: [
      [[0, 1], [0, 2], [1, 0], [1, 1]],
      [[0, 0], [1, 0], [1, 1], [2, 1]],
      [[0, 1], [0, 2], [1, 0], [1, 1]],
      [[0, 0], [1, 0], [1, 1], [2, 1]],
    ],
    Z: [
      [[0, 0], [0, 1], [1, 1], [1, 2]],
      [[0, 1], [1, 0], [1, 1], [2, 0]],
      [[0, 0], [0, 1], [1, 1], [1, 2]],
      [[0, 1], [1, 0], [1, 1], [2, 0]],
    ],
    J: [
      [[0, 0], [1, 0], [1, 1], [1, 2]],
      [[0, 0], [0, 1], [1, 0], [2, 0]],
      [[0, 0], [0, 1], [0, 2], [1, 2]],
      [[0, 1], [1, 1], [2, 0], [2, 1]],
    ],
    L: [
      [[0, 2], [1, 0], [1, 1], [1, 2]],
      [[0, 0], [1, 0], [2, 0], [2, 1]],
      [[0, 0], [0, 1], [0, 2], [1, 0]],
      [[0, 0], [0, 1], [1, 1], [2, 1]],
    ],
  };

  const TET_T_CENTERS = [
    [1, 1],
    [1, 0],
    [0, 1],
    [1, 1],
  ];

  const TET_KICKS = [
    [0, 0],
    [0, -1],
    [0, 1],
    [0, -2],
    [0, 2],
    [-1, 0],
    [1, 0],
    [-1, -1],
    [-1, 1],
    [1, -1],
    [1, 1],
    [-2, 0],
  ];

  /* ---------------- Air Hockey Constants ---------------- */

  const AH_W = 600;
  const AH_H = 900;
  const AH_GOAL_W = 200;
  const AH_PUCK_R = 22;
  const AH_MALLET_R = 36;
  const AH_POWERUP_R = 24;
  const AH_BASE_MAX_SPEED = 1650;
  const AH_HYPER_MAX_SPEED = 2250;
  const AH_MAX_REPORTED_SPEED = 3200;
  const AH_WALL_REST = 0.94;
  const AH_MALLET_REST = 1.04;
  const AH_FROST_SCALE = 0.75;

  const AH_DEFAULT_BOT_PROFILES = {
    easy: { reaction_ms: 170, max_speed: 420, prediction_accuracy: 0.52, aggression: 0.45, error_px: 36, strike_boost: 0.92 },
    normal: { reaction_ms: 95, max_speed: 650, prediction_accuracy: 0.78, aggression: 0.68, error_px: 16, strike_boost: 1.05 },
    hard: { reaction_ms: 35, max_speed: 900, prediction_accuracy: 0.95, aggression: 0.88, error_px: 5, strike_boost: 1.18 },
  };

  const AH_DEFAULT_POWERUPS = {
    neon_boost: { id: "neon_boost", name: "霓虹加速", color: "#38bdf8", desc: "击球瞬间爆发 +30% 霓虹脉冲推力" },
    frost_goal: { id: "frost_goal", name: "冰冻门框", color: "#a5f3fc", desc: "冰封己方球门两侧，门框宽度缩窄 25%" },
    hyper_puck: { id: "hyper_puck", name: "双倍球速", color: "#f43f5e", desc: "星能冰球超频加速，碰撞反弹能量飙升" },
  };

  /* ---------------- Bubble Bobble Constants ---------------- */

  const BB_COLS = 8;
  const BB_ROWS = 12;
  const BB_R = 24;
  const BB_D = 48;
  const BB_ROW_STEP = BB_R * Math.sqrt(3);
  const BB_BOARD_W = (BB_COLS + 0.5) * BB_D; // 408
  const BB_CW = 408;
  const BB_CH = 610;
  const BB_SHOOTER_X = BB_BOARD_W * 0.5; // 204
  const BB_SHOOTER_Y = BB_R + (BB_ROWS + 0.5) * BB_ROW_STEP; // ~543.62
  const BB_COLLIDE_DIST = BB_D * 0.88;
  const BB_RAY_STEP = 3.0;
  const BB_MAX_RAY_STEPS = 1400;
  const BB_MIN_ANG = 12;
  const BB_MAX_ANG = 168;
  const BB_MINI_W = 184;
  const BB_MINI_H = 236;

  const BB_EVEN_DELTAS = [
    [0, -1], [0, 1], [-1, -1], [-1, 0], [1, -1], [1, 0],
  ];
  const BB_ODD_DELTAS = [
    [0, -1], [0, 1], [-1, 0], [-1, 1], [1, 0], [1, 1],
  ];

  const BB_DEFAULT_COLORS = {
    ruby: { id: "ruby", name: "红晶", fill: "#f43f5e", glow: "#fda4af", deep: "#881337" },
    amber: { id: "amber", name: "琥珀", fill: "#f59e0b", glow: "#fde68a", deep: "#78350f" },
    emerald: { id: "emerald", name: "翠晶", fill: "#10b981", glow: "#a7f3d0", deep: "#064e3b" },
    sapphire: { id: "sapphire", name: "蓝晶", fill: "#38bdf8", glow: "#bae6fd", deep: "#0c4a6e" },
    amethyst: { id: "amethyst", name: "紫晶", fill: "#a855f7", glow: "#e9d5ff", deep: "#4c1d95" },
    pearl: { id: "pearl", name: "月珠", fill: "#e2e8f0", glow: "#ffffff", deep: "#475569" },
  };

  /* ---------------- Pure DOM & Geometry Utilities ---------------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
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

  function makeStars(count, w, h, seedStart = 17) {
    const out = [];
    let s = seedStart;
    for (let i = 0; i < count; i += 1) {
      s = (s * 1664525 + 1013904223) >>> 0;
      const rx = (s & 0xffff) / 65535;
      s = (s * 1664525 + 1013904223) >>> 0;
      const ry = (s & 0xffff) / 65535;
      s = (s * 1664525 + 1013904223) >>> 0;
      const rr = (s & 0xffff) / 65535;
      out.push({
        x: rx * w,
        y: ry * h,
        r: 0.7 + rr * 1.4,
        phase: (i * 1.37) % (Math.PI * 2),
      });
    }
    return out;
  }

  /* ---------------- Local Zero-Latency Arcade Web Audio Synth ---------------- */

  function createArcadeAudio() {
    let ctx = null;
    const activeNodes = new Set();

    function ensureCtx() {
      const Ctor = window.AudioContext || window.webkitAudioContext;
      if (!Ctor) return null;
      if (!ctx) {
        try {
          ctx = new Ctor();
        } catch (_err) {
          return null;
        }
      }
      if (ctx.state === "suspended") {
        ctx.resume().catch(() => {});
      }
      return ctx;
    }

    function playTone(freq, opts = {}) {
      const c = ensureCtx();
      if (!c || !Number.isFinite(freq) || freq <= 0) return;
      const now = c.currentTime + (opts.delay || 0);
      const dur = opts.duration || 0.14;
      const peak = opts.gain || 0.12;
      const type = opts.type || "triangle";

      const gain = c.createGain();
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(peak, now + 0.006);
      gain.gain.exponentialRampToValueAtTime(0.0008, now + dur);
      gain.connect(c.destination);

      const osc = c.createOscillator();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, now);
      if (opts.endFreq && Number.isFinite(opts.endFreq) && opts.endFreq > 0) {
        osc.frequency.exponentialRampToValueAtTime(opts.endFreq, now + dur);
      }
      osc.connect(gain);
      activeNodes.add(osc);
      osc.addEventListener("ended", () => {
        activeNodes.delete(osc);
      });
      osc.start(now);
      osc.stop(now + dur + 0.015);
    }

    function stopAll() {
      activeNodes.forEach((osc) => {
        try {
          osc.stop();
          osc.disconnect();
        } catch (_err) {}
      });
      activeNodes.clear();
      if (ctx && ctx.state === "running") {
        ctx.suspend().catch(() => {});
      }
    }

    return {
      tick(pitch = 420) {
        playTone(pitch, { duration: 0.055, gain: 0.06, type: "triangle" });
      },
      lock() {
        playTone(190, { endFreq: 110, duration: 0.09, gain: 0.11, type: "sine" });
      },
      clear(lines = 1) {
        const notes = [392, 493.88, 587.33, 783.99, 987.77];
        const count = clamp(lines + 1, 2, 5);
        for (let i = 0; i < count; i += 1) {
          playTone(notes[i], { delay: i * 0.045, duration: 0.22, gain: 0.12, type: "triangle" });
        }
      },
      hit(intensity = 0.6) {
        const f = 180 + clamp(intensity, 0, 1) * 340;
        playTone(f, { endFreq: f * 0.52, duration: 0.075, gain: 0.08 + clamp(intensity, 0, 1) * 0.08, type: "triangle" });
      },
      wall() {
        playTone(540, { endFreq: 310, duration: 0.055, gain: 0.065, type: "sine" });
      },
      goal(isHuman) {
        const chord = isHuman ? [523.25, 659.25, 783.99, 1046.5] : [329.63, 277.18, 220];
        chord.forEach((f, idx) => {
          playTone(f, { delay: idx * 0.06, duration: 0.34, gain: 0.13, type: "triangle" });
        });
      },
      powerup() {
        [587.33, 739.99, 880, 1174.66].forEach((f, idx) => {
          playTone(f, { delay: idx * 0.04, duration: 0.18, gain: 0.10, type: "sine" });
        });
      },
      pop(count = 3) {
        const base = 440 + Math.min(count, 8) * 35;
        playTone(base, { endFreq: base * 1.45, duration: 0.12, gain: 0.11, type: "sine" });
        if (count >= 4) {
          playTone(base * 1.5, { delay: 0.05, endFreq: base * 2, duration: 0.18, gain: 0.10, type: "triangle" });
        }
      },
      stopAll,
    };
  }

  /* ---------------- Tetris Pure Geometry Mirror ---------------- */

  function tetShapes(g, piece, rot) {
    const shapes = g?.piece_shapes || TET_DEFAULT_SHAPES;
    const rots = shapes[piece] || TET_DEFAULT_SHAPES.T;
    return rots[((rot % 4) + 4) % 4];
  }

  function tetBounds(g, piece, rot) {
    const cells = tetShapes(g, piece, rot);
    let maxR = 0;
    let maxC = 0;
    for (let i = 0; i < cells.length; i += 1) {
      if (cells[i][0] > maxR) maxR = cells[i][0];
      if (cells[i][1] > maxC) maxC = cells[i][1];
    }
    return { h: maxR + 1, w: maxC + 1 };
  }

  function tetCanPlace(grid, g, piece, rot, row, col) {
    if (!Array.isArray(grid) || grid.length < TET_H) return false;
    const cells = tetShapes(g, piece, rot);
    for (let i = 0; i < cells.length; i += 1) {
      const r = row + cells[i][0];
      const c = col + cells[i][1];
      if (r < 0 || r >= TET_H || c < 0 || c >= TET_W) return false;
      if (grid[r]?.[c] !== null && grid[r]?.[c] !== undefined) return false;
    }
    return true;
  }

  function tetHardDropRow(grid, g, piece, rot, col) {
    if (!tetCanPlace(grid, g, piece, rot, 0, col)) return null;
    let r = 0;
    while (tetCanPlace(grid, g, piece, rot, r + 1, col)) {
      r += 1;
    }
    return r;
  }

  function tetTSpinCorners(grid, rot, row, col) {
    const off = TET_T_CENTERS[((rot % 4) + 4) % 4];
    const cr = row + off[0];
    const cc = col + off[1];
    const diags = [[-1, -1], [-1, 1], [1, -1], [1, 1]];
    let filled = 0;
    for (let i = 0; i < diags.length; i += 1) {
      const nr = cr + diags[i][0];
      const nc = cc + diags[i][1];
      if (nc < 0 || nc >= TET_W || nr >= TET_H || (nr >= 0 && grid[nr]?.[nc] !== null && grid[nr]?.[nc] !== undefined)) {
        filled += 1;
      }
    }
    return filled;
  }

  function tetColorInfo(g, token) {
    const map = g?.piece_colors || TET_DEFAULT_COLORS;
    return map[token] || TET_DEFAULT_COLORS[token] || TET_DEFAULT_COLORS.G;
  }

  /* ---------------- Bubble Bobble Pure Hex Raycast Mirror ---------------- */

  function bbCellCenter(row, col) {
    const x = (col + 0.5 + (row % 2 === 1 ? 0.5 : 0)) * BB_D;
    const y = BB_R + row * BB_ROW_STEP;
    return { x, y };
  }

  function bbHexNeighbors(row, col, includeOverflow = false) {
    const deltas = row % 2 === 1 ? BB_ODD_DELTAS : BB_EVEN_DELTAS;
    const maxRow = includeOverflow ? BB_ROWS : BB_ROWS - 1;
    const out = [];
    for (let i = 0; i < deltas.length; i += 1) {
      const nr = row + deltas[i][0];
      const nc = col + deltas[i][1];
      if (nr >= 0 && nr <= maxRow && nc >= 0 && nc < BB_COLS) {
        out.push([nr, nc]);
      }
    }
    return out;
  }

  function bbSnapNeighbor(grid, impactX, impactY, hitCells) {
    const candMap = new Map();
    for (let i = 0; i < hitCells.length; i += 1) {
      const [hr, hc] = hitCells[i];
      const nbrs = bbHexNeighbors(hr, hc, true);
      for (let j = 0; j < nbrs.length; j += 1) {
        const [nr, nc] = nbrs[j];
        if (nr === BB_ROWS || !grid[nr]?.[nc]) {
          candMap.set(`${nr},${nc}`, [nr, nc]);
        }
      }
    }
    if (candMap.size === 0) {
      for (let r = 0; r < BB_ROWS; r += 1) {
        for (let c = 0; c < BB_COLS; c += 1) {
          if (grid[r]?.[c]) continue;
          const ok = r === 0 || bbHexNeighbors(r, c).some(([nr, nc]) => Boolean(grid[nr]?.[nc]));
          if (ok) candMap.set(`${r},${c}`, [r, c]);
        }
      }
    }
    if (candMap.size === 0) return null;
    const list = Array.from(candMap.values()).sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]));
    let best = null;
    let bestD2 = Infinity;
    for (let i = 0; i < list.length; i += 1) {
      const [r, c] = list[i];
      const pt = bbCellCenter(r, c);
      const d2 = (impactX - pt.x) * (impactX - pt.x) + (impactY - pt.y) * (impactY - pt.y);
      if (d2 < bestD2) {
        bestD2 = d2;
        best = { row: r, col: c, x: pt.x, y: pt.y };
      }
    }
    return best;
  }

  function bbTracePreview(grid, angleDeg) {
    const safeGrid = Array.isArray(grid) && grid.length === BB_ROWS
      ? grid
      : Array.from({ length: BB_ROWS }, () => Array(BB_COLS).fill(null));
    const clampedAng = clamp(Number(angleDeg) || 90, BB_MIN_ANG, BB_MAX_ANG);
    const rad = (clampedAng * Math.PI) / 180;
    let vx = Math.cos(rad);
    let vy = -Math.sin(rad);
    let x = BB_SHOOTER_X;
    let y = BB_SHOOTER_Y;
    const trajectory = [{ x, y }];
    let bounces = 0;

    const occupied = [];
    for (let r = 0; r < BB_ROWS; r += 1) {
      for (let c = 0; c < BB_COLS; c += 1) {
        if (safeGrid[r]?.[c]) {
          const pt = bbCellCenter(r, c);
          occupied.push([r, c, pt.x, pt.y]);
        }
      }
    }

    const collideSq = BB_COLLIDE_DIST * BB_COLLIDE_DIST;
    const minX = BB_R;
    const maxX = BB_BOARD_W - BB_R;
    let snapped = null;

    for (let step = 0; step < BB_MAX_RAY_STEPS; step += 1) {
      const prevX = x;
      const prevY = y;
      let nx = x + vx * BB_RAY_STEP;
      let ny = y + vy * BB_RAY_STEP;

      if (nx <= minX) {
        const span = Math.max(1e-9, x - nx);
        const t = (x - minX) / span;
        const hitY = y + (ny - y) * t;
        trajectory.push({ x: minX, y: hitY });
        vx = Math.abs(vx);
        nx = minX + (minX - nx);
        bounces += 1;
      } else if (nx >= maxX) {
        const span = Math.max(1e-9, nx - x);
        const t = (maxX - x) / span;
        const hitY = y + (ny - y) * t;
        trajectory.push({ x: maxX, y: hitY });
        vx = -Math.abs(vx);
        nx = maxX - (nx - maxX);
        bounces += 1;
      }

      if (ny <= BB_R) {
        const emptyTop = [];
        for (let c = 0; c < BB_COLS; c += 1) {
          if (!safeGrid[0]?.[c]) emptyTop.push(c);
        }
        if (emptyTop.length > 0) {
          let bestC = emptyTop[0];
          let bestDx = Infinity;
          for (let i = 0; i < emptyTop.length; i += 1) {
            const c = emptyTop[i];
            const dx = Math.abs(bbCellCenter(0, c).x - nx);
            if (dx < bestDx) {
              bestDx = dx;
              bestC = c;
            }
          }
          const pt = bbCellCenter(0, bestC);
          snapped = { row: 0, col: bestC, x: pt.x, y: pt.y };
        } else {
          const topCells = [];
          for (let c = 0; c < BB_COLS; c += 1) topCells.push([0, c]);
          snapped = bbSnapNeighbor(safeGrid, nx, BB_R, topCells);
        }
        break;
      }

      const hitCells = [];
      for (let i = 0; i < occupied.length; i += 1) {
        const dx = nx - occupied[i][2];
        const dy = ny - occupied[i][3];
        if (dx * dx + dy * dy <= collideSq) {
          hitCells.push([occupied[i][0], occupied[i][1]]);
        }
      }
      if (hitCells.length > 0) {
        snapped = bbSnapNeighbor(safeGrid, prevX, prevY, hitCells);
        break;
      }
      x = nx;
      y = ny;
    }

    if (!snapped || snapped.row >= BB_ROWS) {
      trajectory.push({ x: snapped ? snapped.x : x, y: snapped ? snapped.y : y });
      return { snapped, overflow: true, bounces, trajectory };
    }
    trajectory.push({ x: snapped.x, y: snapped.y });
    return { snapped, overflow: false, bounces, trajectory };
  }

  /* ==========================================================================
     Module Factory
     ========================================================================== */

  function createModule(host) {
    const audio = createArcadeAudio();

    let busy = false;
    let activeMountedGame = "";
    let mountedRefs = null;
    let celebratedKey = "";
    let windowListenersAttached = false;

    const activeTimers = new Set();
    const activeIntervals = new Set();

    const setupOpts = {
      tetris_vs: { mode: "duel", solo_mode: "sprint" },
      air_hockey: { mode: "duel", target_goals: 7 },
      bubble_bobble: { mode: "duel", initial_rows: 5 },
    };

    const resignConfirm = {
      tetris_vs: false,
      air_hockey: false,
      bubble_bobble: false,
    };

    const renderKeys = {
      tetris_vs: "",
      air_hockey: "",
      bubble_bobble: "",
    };

    /* ---------------- Game 1: Tetris Local 60fps State ---------------- */

    const tetState = {
      rafId: 0,
      lastTs: 0,
      roomKey: "",
      seqSig: "",
      paused: false,
      locking: false,
      piece: "",
      rot: 0,
      col: 3,
      row: 0,
      visualRow: 0,
      gravityAcc: 0,
      lockAcc: 0,
      lockResets: 0,
      lastWasRotate: false,
      dasDir: 0,
      dasTimer: 0,
      arrTimer: 0,
      softDropping: false,
      touchHoldTimer: 0,
      lastClearFlash: 0,
      botFlash: 0,
      particles: [],
      popups: [],
      lineFlashes: [],
      stars: makeStars(44, TET_DUEL_CW, TET_CH, 101),
    };

    /* ---------------- Game 2: Air Hockey Local 60fps State ---------------- */

    const ahState = {
      rafId: 0,
      lastTs: 0,
      roomKey: "",
      seqSig: "",
      paused: false,
      syncingGoal: false,
      faceoffPause: 0.45,
      serveTo: "human",
      puck: { x: AH_W * 0.5, y: 540, vx: 0, vy: 0 },
      human: { x: AH_W * 0.5, y: AH_H - 120, vx: 0, vy: 0, targetX: AH_W * 0.5, targetY: AH_H - 120 },
      bot: { x: AH_W * 0.5, y: 120, vx: 0, vy: 0, targetX: AH_W * 0.5, targetY: 120, reactAcc: 0 },
      activePowerup: null, // { id, owner }
      fieldPowerup: null,  // { id, name, color, x, y, radius }
      pickedPowerupThisRally: null,
      lastHitter: "human",
      rallyHits: 0,
      rallyMaxSpeed: 0,
      rallyStartMs: 0,
      lastClientTsMs: 0,
      pointerActive: false,
      keys: { up: false, down: false, left: false, right: false },
      trail: [],
      particles: [],
      waves: [],
      popups: [],
      shake: 0,
      replay: null, // { keyframes, elapsedMs, durationMs }
      stars: makeStars(38, AH_W, AH_H, 202),
    };

    /* ---------------- Game 3: Bubble Bobble Local 60fps State ---------------- */

    const bbState = {
      rafId: 0,
      lastTs: 0,
      roomKey: "",
      seqSig: "",
      aimDeg: 90,
      pointerAiming: false,
      flight: null, // { waypoints, segIdx, segProg, x, y, color, speed, pendingServer, resolvedShot }
      displayGrid: null, // frozen pre-shot grid during flight
      botFlashSeq: 0,
      botTrail: null, // { trajectory, color, life, maxLife }
      particles: [],
      fallingOrbs: [],
      rings: [],
      popups: [],
      stars: makeStars(40, BB_CW, BB_CH, 303),
    };

    /* ---------------- Shared Host & Timer Helpers ---------------- */

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function getTheme() {
      return typeof host?.getTheme === "function" ? host.getTheme() : "dark";
    }

    function isLightTheme() {
      return getTheme() === "light";
    }

    function getBotName() {
      return host?.botDisplayName?.() || host?.botName?.() || "星穹对手";
    }

    function setManagedTimeout(fn, ms) {
      const id = window.setTimeout(() => {
        activeTimers.delete(id);
        fn();
      }, ms);
      activeTimers.add(id);
      return id;
    }

    function clearManagedTimeout(id) {
      if (!id) return;
      window.clearTimeout(id);
      activeTimers.delete(id);
    }

    function setManagedInterval(fn, ms) {
      const id = window.setInterval(fn, ms);
      activeIntervals.add(id);
      return id;
    }

    function clearAllTimers() {
      activeTimers.forEach((id) => window.clearTimeout(id));
      activeTimers.clear();
      activeIntervals.forEach((id) => window.clearInterval(id));
      activeIntervals.clear();
      tetState.touchHoldTimer = 0;
    }

    function flashFxBanner(text, durationMs = 2400) {
      const node = mountedRefs?.fxBanner;
      if (!node || !text) return;
      node.textContent = text;
      node.hidden = false;
      setManagedTimeout(() => {
        if (mountedRefs?.fxBanner === node) {
          node.hidden = true;
        }
      }, durationMs);
    }

    function renderEventsList(listEl, events, emptyText) {
      if (!listEl) return;
      listEl.replaceChildren();
      const list = Array.isArray(events) ? events.slice(-10).reverse() : [];
      if (!list.length) {
        listEl.appendChild(el("div", "v20a1-history-empty", emptyText || "暂无战报记录"));
        return;
      }
      list.forEach((ev) => {
        const txt = typeof ev === "string" ? ev : (ev?.text || "");
        if (!txt) return;
        listEl.appendChild(el("div", "v20a1-history-item", txt));
      });
    }

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.seq || g.move_count || 0}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      if (g.winner === "human") {
        host?.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    function getStartPayload(arg) {
      const gameType = typeof arg === "string" ? arg : arg?.game_type;
      if (!gameType || !V20_ARCADE1_GAMES.includes(gameType)) return {};
      if (gameType === "tetris_vs") {
        const opt = setupOpts.tetris_vs;
        if (opt.mode === "solo") {
          const payload = {
            mode: "solo",
            solo_mode: opt.solo_mode,
            target_lines: opt.solo_mode === "sprint" ? 40 : 0,
          };
          return { ...payload, options: { ...payload } };
        }
        return { mode: "duel", options: { mode: "duel" } };
      }
      if (gameType === "air_hockey") {
        const tg = clamp(Number(setupOpts.air_hockey.target_goals) || 7, 1, 15);
        return { mode: "duel", target_goals: tg, options: { mode: "duel", target_goals: tg } };
      }
      if (gameType === "bubble_bobble") {
        const mode = setupOpts.bubble_bobble.mode === "solo" ? "solo" : "duel";
        const rows = clamp(Number(setupOpts.bubble_bobble.initial_rows) || 5, 2, 7);
        return { mode, initial_rows: rows, options: { mode, initial_rows: rows } };
      }
      return {};
    }

    /* ---------------- Unified v20 Action Dispatcher ---------------- */

    async function sendV20Action(payload, errFallback = "操作失败", opts = {}) {
      if (busy && !opts.allowConcurrent) return null;
      const prevBusy = busy;
      if (!opts.allowConcurrent) busy = true;
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action(payload);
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
        }
        if (data?.room && host?.getRoom?.() !== data.room) {
          host?.setRoom?.(data.room);
          host?.render?.();
        } else if (!data?.room && typeof host?.postV20Action !== "function" && typeof host?.loadState === "function") {
          await host.loadState();
        }
        return data;
      } catch (err) {
        host?.showToast?.(err?.message || errFallback);
        return null;
      } finally {
        if (!opts.allowConcurrent) busy = prevBusy;
        const t = host?.getRoom?.()?.game_type;
        if (t && Object.prototype.hasOwnProperty.call(renderKeys, t)) {
          renderKeys[t] = "";
        }
        if (!opts.skipRender) render();
      }
    }

    async function startFromLobby(gameType) {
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
        const startPayload = getStartPayload(gameType);
        const data = await host.request("POST", "start", {
          visitor_token: token,
          ...startPayload,
        });
        getSfx().chime?.();
        if (data?.room) {
          host?.setRoom?.(data.room);
          host?.render?.();
        } else if (typeof host?.loadState === "function") {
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

    async function claimSeat(gameType) {
      if (busy) return;
      const room = host?.getRoom?.();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host?.showToast?.("请先在聊天窗口发送绑定令牌确认玩家身份");
        return;
      }
      busy = true;
      renderKeys[gameType] = "";
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host?.getVisitorToken?.(),
        });
        getSfx().chime?.();
        host?.showToast?.("已成功入座玩家席");
        if (data?.room) {
          host?.setRoom?.(data.room);
          host?.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "入座失败");
      } finally {
        busy = false;
        renderKeys[gameType] = "";
        render();
      }
    }

    async function requestRematch(gameType) {
      if (busy) return;
      const token = host?.getVisitorToken?.();
      if (!token) return;
      busy = true;
      stopAllEffects();
      resetTransientPerGame();
      try {
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        getSfx().chime?.();
        if (data?.room) {
          host?.setRoom?.(data.room);
          host?.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "再来一局失败");
      } finally {
        busy = false;
        renderKeys[gameType] = "";
        render();
      }
    }

    function makeResignButton(gameType) {
      const btn = el("button", "v20a1-btn is-danger is-sm", "认输");
      btn.type = "button";
      btn.addEventListener("click", () => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || busy) return;
        if (!resignConfirm[gameType]) {
          resignConfirm[gameType] = true;
          btn.textContent = "确认认输？";
          setManagedTimeout(() => {
            if (resignConfirm[gameType]) {
              resignConfirm[gameType] = false;
              btn.textContent = "认输";
            }
          }, 4000);
          return;
        }
        resignConfirm[gameType] = false;
        btn.textContent = "认输";
        stopAllEffects();
        sendV20Action({ action: "resign" }, "认输失败");
      });
      return btn;
    }

    /* ---------------- Global Window Listener Lifecycle ---------------- */

    function onGlobalKeyDown(event) {
      if (isTypingTarget(event.target)) return;
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room || !g || room.status !== "active" || g.finished || !room.is_player) return;

      if (room.game_type === "tetris_vs" && activeMountedGame === "tetris_vs") {
        handleTetrisKeyDown(event, g);
      } else if (room.game_type === "air_hockey" && activeMountedGame === "air_hockey") {
        handleAirHockeyKey(event, true);
      } else if (room.game_type === "bubble_bobble" && activeMountedGame === "bubble_bobble") {
        handleBubbleKeyDown(event, g);
      }
    }

    function onGlobalKeyUp(event) {
      const room = host?.getRoom?.();
      if (!room) return;
      if (room.game_type === "tetris_vs") {
        handleTetrisKeyUp(event);
      } else if (room.game_type === "air_hockey") {
        handleAirHockeyKey(event, false);
      }
    }

    function onWindowBlur() {
      tetState.dasDir = 0;
      tetState.softDropping = false;
      ahState.keys.up = false;
      ahState.keys.down = false;
      ahState.keys.left = false;
      ahState.keys.right = false;
      ahState.pointerActive = false;
      bbState.pointerAiming = false;
    }

    function onGlobalPointerUp() {
      ahState.pointerActive = false;
      if (tetState.touchHoldTimer) {
        clearManagedTimeout(tetState.touchHoldTimer);
        tetState.touchHoldTimer = 0;
      }
    }

    function attachWindowListeners() {
      if (windowListenersAttached) return;
      window.addEventListener("keydown", onGlobalKeyDown);
      window.addEventListener("keyup", onGlobalKeyUp);
      window.addEventListener("blur", onWindowBlur);
      window.addEventListener("pointerup", onGlobalPointerUp);
      window.addEventListener("pointercancel", onGlobalPointerUp);
      windowListenersAttached = true;
    }

    function detachWindowListeners() {
      if (!windowListenersAttached) return;
      window.removeEventListener("keydown", onGlobalKeyDown);
      window.removeEventListener("keyup", onGlobalKeyUp);
      window.removeEventListener("blur", onWindowBlur);
      window.removeEventListener("pointerup", onGlobalPointerUp);
      window.removeEventListener("pointercancel", onGlobalPointerUp);
      windowListenersAttached = false;
    }

    function cancelAllRafs() {
      if (tetState.rafId) {
        window.cancelAnimationFrame(tetState.rafId);
        tetState.rafId = 0;
      }
      if (ahState.rafId) {
        window.cancelAnimationFrame(ahState.rafId);
        ahState.rafId = 0;
      }
      if (bbState.rafId) {
        window.cancelAnimationFrame(bbState.rafId);
        bbState.rafId = 0;
      }
    }

    function stopAllEffects() {
      cancelAllRafs();
      clearAllTimers();
      detachWindowListeners();
      audio.stopAll();
      tetState.dasDir = 0;
      tetState.softDropping = false;
      ahState.pointerActive = false;
      ahState.keys.up = false;
      ahState.keys.down = false;
      ahState.keys.left = false;
      ahState.keys.right = false;
      bbState.pointerAiming = false;
    }

    function resetTransientPerGame() {
      tetState.roomKey = "";
      tetState.seqSig = "";
      tetState.paused = false;
      tetState.locking = false;
      tetState.piece = "";
      tetState.particles = [];
      tetState.popups = [];
      tetState.lineFlashes = [];
      tetState.lastClearFlash = 0;
      tetState.botFlash = 0;

      ahState.roomKey = "";
      ahState.seqSig = "";
      ahState.paused = false;
      ahState.syncingGoal = false;
      ahState.faceoffPause = 0.45;
      ahState.activePowerup = null;
      ahState.fieldPowerup = null;
      ahState.pickedPowerupThisRally = null;
      ahState.rallyHits = 0;
      ahState.rallyMaxSpeed = 0;
      ahState.rallyStartMs = 0;
      ahState.trail = [];
      ahState.particles = [];
      ahState.waves = [];
      ahState.popups = [];
      ahState.shake = 0;
      ahState.replay = null;

      bbState.roomKey = "";
      bbState.seqSig = "";
      bbState.aimDeg = 90;
      bbState.pointerAiming = false;
      bbState.flight = null;
      bbState.displayGrid = null;
      bbState.botFlashSeq = 0;
      bbState.botTrail = null;
      bbState.particles = [];
      bbState.fallingOrbs = [];
      bbState.rings = [];
      bbState.popups = [];
    }

    /* ---------------- Shared Observatory Stage Shell ---------------- */

    function ensureShell(stage, gameType, mountBodyFn) {
      const sameOwner =
        stage.dataset.v20Owner === "v20_arcade1" &&
        stage.dataset.v20Game === gameType &&
        activeMountedGame === gameType &&
        mountedRefs &&
        stage.contains(mountedRefs.root);

      if (sameOwner) {
        stage.hidden = false;
        attachWindowListeners();
        return mountedRefs;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.hidden = false;
      stage.dataset.v20Owner = "v20_arcade1";
      stage.dataset.v20Game = gameType;
      attachWindowListeners();

      const meta = GAME_META[gameType];
      const root = el("div", `v20a1-root v20a1-game-${gameType}`);
      root.dataset.game = gameType;

      const header = el("header", "v20a1-header");
      const copy = el("div", "v20a1-header-copy");
      copy.append(
        el("span", "v20a1-kicker", meta.kicker),
        el("h2", "v20a1-title", meta.title),
        el("p", "v20a1-subtitle", meta.subtitle),
      );
      const pillsEl = el("div", "v20a1-pills");
      header.append(copy, pillsEl);

      const fxBanner = el("div", "v20a1-fx-banner");
      fxBanner.hidden = true;

      const body = el("div", "v20a1-body");
      const setupWrap = el("section", "v20a1-setup");
      const activeWrap = el("div", "v20a1-active");

      const finishBar = el("div", "v20a1-finish-bar");
      finishBar.hidden = true;
      const finishCopy = el("div", "v20a1-finish-copy");
      const finishTitle = el("div", "v20a1-finish-title");
      const finishSub = el("div", "v20a1-finish-sub");
      const finishStats = el("div", "v20a1-finish-stats");
      finishCopy.append(finishTitle, finishSub, finishStats);
      const rematchBtn = el("button", "v20a1-btn is-primary", "✦ 再来一局");
      rematchBtn.type = "button";
      rematchBtn.addEventListener("click", () => requestRematch(gameType));
      finishBar.append(finishCopy, rematchBtn);

      const rulesBox = el("details", "v20a1-rules-box");
      const rulesSum = el("summary", "v20a1-rules-summary");
      rulesSum.append(el("span", "", "✦ 规则与操控指南"), el("span", "", "展开 / 收起"));
      const rulesContent = el("div", "v20a1-rules-content");
      const rulesList = el("ul", "v20a1-rules-list");
      meta.rules.forEach((line) => rulesList.appendChild(el("li", "", line)));
      rulesContent.appendChild(rulesList);
      rulesBox.append(rulesSum, rulesContent);

      const historyBox = el("div", "v20a1-history-box");
      historyBox.appendChild(el("div", "v20a1-history-head", "星穹实时战报"));
      const historyList = el("div", "v20a1-history-list");
      historyBox.appendChild(historyList);

      body.append(setupWrap, activeWrap, finishBar, rulesBox, historyBox);
      root.append(header, fxBanner, body);
      stage.appendChild(root);

      const refs = {
        stage,
        root,
        pillsEl,
        fxBanner,
        body,
        setupWrap,
        activeWrap,
        finishBar,
        finishTitle,
        finishSub,
        finishStats,
        rematchBtn,
        historyBox,
        historyList,
      };
      mountBodyFn(refs);
      activeMountedGame = gameType;
      mountedRefs = refs;
      renderKeys[gameType] = "";
      return refs;
    }

    function setPills(pillsEl, items) {
      pillsEl.replaceChildren();
      items.forEach((it) => {
        if (!it || !it.text) return;
        pillsEl.appendChild(el("span", `v20a1-pill${it.cls ? ` ${it.cls}` : ""}`, it.text));
      });
    }

    function renderSetupFooter(room, gameType, startLabel) {
      const actions = el("div", "v20a1-setup-actions");
      if (!room?.is_player && !room?.admin_room) {
        const joinBtn = el("button", "v20a1-btn is-gold", "入座玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || !room?.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeat(gameType));
        actions.appendChild(joinBtn);
        if (!room?.player_confirmed) {
          actions.appendChild(el("span", "v20a1-subtitle", "请先在聊天窗口发送绑定令牌确认身份后再入座。"));
        }
      }
      const startBtn = el("button", "v20a1-btn is-primary", startLabel || "✦ 开始挑战");
      startBtn.type = "button";
      startBtn.disabled = busy || !room?.is_player;
      startBtn.addEventListener("click", () => startFromLobby(gameType));
      actions.appendChild(startBtn);
      return actions;
    }

    function renderFinishBar(refs, room, g, summaryPills = []) {
      const done = Boolean(g?.finished || room?.status === "finished");
      refs.finishBar.hidden = !done;
      if (!done) return;
      if (g?.winner === "human") {
        refs.finishTitle.textContent = "✦ 星象佑胜 · 精彩获胜！";
      } else if (g?.winner === "bot") {
        refs.finishTitle.textContent = `${getBotName()} 拔得头筹`;
      } else if (g?.winner === "draw") {
        refs.finishTitle.textContent = "✦ 旗鼓相当 · 平局收官";
      } else {
        refs.finishTitle.textContent = "对局已结束";
      }
      refs.finishSub.textContent = g?.status_text || g?.summary || "点击再来一局开启新一轮星穹竞技。";
      refs.finishStats.replaceChildren();
      summaryPills.forEach((p) => {
        if (!p?.text) return;
        refs.finishStats.appendChild(el("span", `v20a1-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      refs.rematchBtn.disabled = busy || !room?.is_player;
    }

    function difficultyLabel(diff) {
      const d = String(diff || "normal").toLowerCase();
      if (d === "easy") return "简单";
      if (d === "hard") return "困难";
      return "普通";
    }

    /* ========================================================================
       GAME 1: TETRIS VS (星穹俄罗斯方块对战) — 60fps Dual-Screen Neon Canvas
       ======================================================================== */

    function tetSpawnParticles(x, y, color, count = 14) {
      for (let i = 0; i < count; i += 1) {
        const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.5;
        const spd = 70 + Math.random() * 170;
        tetState.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 45,
          size: 2.5 + Math.random() * 4.5,
          color,
          life: 0.42 + Math.random() * 0.28,
          maxLife: 0.70,
        });
      }
    }

    function tetSpawnPopup(x, y, text, color) {
      tetState.popups.push({
        x,
        y,
        text,
        color,
        life: 1.05,
        maxLife: 1.05,
      });
    }

    function tetSpawnPieceFromServer(g) {
      const h = g?.human;
      if (!h) return;
      const piece = h.current_piece || "T";
      const bounds = tetBounds(g, piece, 0);
      const startCol = Math.floor((TET_W - bounds.w) / 2);
      tetState.piece = piece;
      tetState.rot = 0;
      tetState.col = clamp(startCol, 0, TET_W - bounds.w);
      tetState.row = 0;
      tetState.visualRow = 0;
      tetState.gravityAcc = 0;
      tetState.lockAcc = 0;
      tetState.lockResets = 0;
      tetState.lastWasRotate = false;
      tetState.locking = false;

      // If completely blocked at spawn and cannot shift left/right, auto-resolve top-out
      const grid = h.grid;
      if (Array.isArray(grid) && !tetCanPlace(grid, g, piece, 0, 0, tetState.col)) {
        let shifted = false;
        for (let dc = -2; dc <= 2; dc += 1) {
          const nc = clamp(tetState.col + dc, 0, TET_W - bounds.w);
          if (tetCanPlace(grid, g, piece, 0, 0, nc)) {
            tetState.col = nc;
            shifted = true;
            break;
          }
        }
        if (!shifted && !g.finished && g.turn === "human" && host?.getRoom?.()?.is_player) {
          tetLockAndSubmit(g, false);
        }
      }
    }

    function tetMoveHorizontal(g, dir) {
      const grid = g?.human?.grid;
      if (!grid || !tetState.piece || tetState.locking || tetState.paused) return false;
      const nc = tetState.col + dir;
      if (!tetCanPlace(grid, g, tetState.piece, tetState.rot, tetState.row, nc)) return false;
      tetState.col = nc;
      tetState.lastWasRotate = false;
      if (!tetCanPlace(grid, g, tetState.piece, tetState.rot, tetState.row + 1, tetState.col) && tetState.lockResets < 12) {
        tetState.lockAcc = 0;
        tetState.lockResets += 1;
      }
      audio.tick(dir < 0 ? 390 : 440);
      return true;
    }

    function tetRotate(g, delta) {
      const grid = g?.human?.grid;
      if (!grid || !tetState.piece || tetState.locking || tetState.paused) return false;
      const oldRot = tetState.rot;
      const newRot = ((oldRot + delta) % 4 + 4) % 4;
      const oldB = tetBounds(g, tetState.piece, oldRot);
      const newB = tetBounds(g, tetState.piece, newRot);
      const centerDr = Math.round((oldB.h - newB.h) / 2);
      const centerDc = Math.round((oldB.w - newB.w) / 2);

      for (let i = 0; i < TET_KICKS.length; i += 1) {
        const nr = tetState.row + centerDr + TET_KICKS[i][0];
        const nc = tetState.col + centerDc + TET_KICKS[i][1];
        if (tetCanPlace(grid, g, tetState.piece, newRot, nr, nc)) {
          tetState.rot = newRot;
          tetState.row = nr;
          tetState.col = nc;
          tetState.visualRow = nr;
          tetState.lastWasRotate = true;
          if (!tetCanPlace(grid, g, tetState.piece, tetState.rot, tetState.row + 1, tetState.col) && tetState.lockResets < 12) {
            tetState.lockAcc = 0;
            tetState.lockResets += 1;
          }
          audio.tick(520);
          return true;
        }
      }
      return false;
    }

    function tetSoftStep(g) {
      const grid = g?.human?.grid;
      if (!grid || !tetState.piece || tetState.locking || tetState.paused) return false;
      if (tetCanPlace(grid, g, tetState.piece, tetState.rot, tetState.row + 1, tetState.col)) {
        tetState.row += 1;
        tetState.gravityAcc = 0;
        tetState.lastWasRotate = false;
        return true;
      }
      return false;
    }

    function tetTriggerHold(g) {
      if (!g || g.finished || g.turn !== "human" || tetState.locking || busy) return;
      if (g.human?.hold_used_this_turn) {
        host?.showToast?.("本回合已暂存过方块，落块后可再次暂存");
        return;
      }
      tetState.locking = true;
      audio.tick(620);
      sendV20Action({ action: "hold" }, "暂存方块失败").finally(() => {
        tetState.locking = false;
      });
    }

    function tetLockAndSubmit(g, hardDrop = false) {
      const room = host?.getRoom?.();
      if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human") return;
      if (tetState.locking || busy) return;
      const grid = g.human?.grid;
      if (!Array.isArray(grid)) return;

      const piece = g.human?.current_piece || tetState.piece || "T";
      const rot = ((tetState.rot % 4) + 4) % 4;
      const bounds = tetBounds(g, piece, rot);
      const col = clamp(tetState.col, 0, TET_W - bounds.w);

      let landRow = tetState.row;
      if (hardDrop) {
        while (tetCanPlace(grid, g, piece, rot, landRow + 1, col)) {
          landRow += 1;
        }
      } else {
        while (tetCanPlace(grid, g, piece, rot, landRow + 1, col)) {
          landRow += 1;
        }
      }

      const hdRow = tetHardDropRow(grid, g, piece, rot, col);
      const canRestHere =
        tetCanPlace(grid, g, piece, rot, landRow, col) &&
        !tetCanPlace(grid, g, piece, rot, landRow + 1, col);
      const isTucked = canRestHere && hdRow !== null && landRow !== hdRow;

      let tSpin = false;
      if (piece === "T" && tetState.lastWasRotate && canRestHere) {
        tSpin = tetTSpinCorners(grid, rot, landRow, col) >= 3;
      }

      // Compute preview cleared rows for instant 0ms visual particles
      const isDuel = g.mode === "duel";
      const wellX = isDuel ? 116 : 114;
      const wellY = 38;
      const cellSz = 23;
      if (canRestHere) {
        const tempGrid = grid.map((r) => r.slice());
        const cells = tetShapes(g, piece, rot);
        const colMeta = tetColorInfo(g, piece);
        cells.forEach(([dr, dc]) => {
          if (tempGrid[landRow + dr]) tempGrid[landRow + dr][col + dc] = piece;
        });
        const cleared = [];
        for (let r = 0; r < TET_H; r += 1) {
          if (tempGrid[r].every((c) => c !== null && c !== undefined)) {
            cleared.push(r);
          }
        }
        tetState.lastClearFlash = 0.22;
        if (cleared.length > 0) {
          audio.clear(cleared.length);
          cleared.forEach((cr) => {
            tetState.lineFlashes.push({ row: cr, life: 0.34, maxLife: 0.34 });
            for (let cc = 0; cc < TET_W; cc += 2) {
              const px = wellX + (cc + 0.5) * cellSz;
              const py = wellY + (cr + 0.5) * cellSz;
              tetSpawnParticles(px, py, colMeta.glow || "#f7dfa6", 5);
            }
          });
          const label = tSpin
            ? `✦ T-SPIN ×${cleared.length}!`
            : cleared.length === 4
              ? "✦ TETRIS 四消!"
              : cleared.length === 3
                ? "三连消!"
                : cleared.length === 2
                  ? "双消!"
                  : "单消";
          tetSpawnPopup(wellX + (TET_W * cellSz) / 2, wellY + cleared[0] * cellSz, label, cleared.length >= 4 || tSpin ? "#facc15" : "#38bdf8");
        } else {
          audio.lock();
          const cx = wellX + (col + bounds.w * 0.5) * cellSz;
          const cy = wellY + (landRow + bounds.h * 0.5) * cellSz;
          tetSpawnParticles(cx, cy, colMeta.fill, 6);
        }
      }

      const payload = {
        action: "drop_piece",
        col,
        rotation: rot,
        t_spin: tSpin,
      };
      if (isTucked) {
        payload.row = landRow;
      }

      tetState.locking = true;
      sendV20Action(payload, "落块失败").then((data) => {
        const res = data?.result || data;
        if (res && Number(res.garbage_sent || 0) > 0) {
          tetSpawnPopup(wellX + 115, wellY + 120, `⚡ 发送 ${res.garbage_sent} 行垃圾!`, "#fb7185");
          flashFxBanner(`⚡ 强势输出！向对手发送 ${res.garbage_sent} 行垃圾行！`, 1800);
        } else if (res && Number(res.garbage_cancelled || 0) > 0) {
          tetSpawnPopup(wellX + 115, wellY + 148, `🛡 抵消 ${res.garbage_cancelled} 行垃圾`, "#34d399");
        }
        if (res && res.perfect_clear) {
          flashFxBanner("✦ PERFECT CLEAR 全清爆发！", 2600);
        }
      }).finally(() => {
        tetState.locking = false;
        tetState.lockAcc = 0;
      });
    }

    function handleTetrisKeyDown(event, g) {
      const code = event.code;
      const key = event.key;
      if (key === "p" || key === "P") {
        event.preventDefault();
        tetState.paused = !tetState.paused;
        renderKeys.tetris_vs = "";
        render();
        return;
      }
      if (tetState.paused || tetState.locking || g.turn !== "human") return;

      if (code === "ArrowLeft" || key === "a" || key === "A") {
        event.preventDefault();
        if (tetState.dasDir !== -1) {
          tetState.dasDir = -1;
          tetState.dasTimer = 0;
          tetState.arrTimer = 0;
          tetMoveHorizontal(g, -1);
        }
      } else if (code === "ArrowRight" || key === "d" || key === "D") {
        event.preventDefault();
        if (tetState.dasDir !== 1) {
          tetState.dasDir = 1;
          tetState.dasTimer = 0;
          tetState.arrTimer = 0;
          tetMoveHorizontal(g, 1);
        }
      } else if (code === "ArrowDown" || key === "s" || key === "S") {
        event.preventDefault();
        if (!tetState.softDropping) {
          tetState.softDropping = true;
          tetSoftStep(g);
        }
      } else if (code === "ArrowUp" || key === "x" || key === "X") {
        event.preventDefault();
        if (!event.repeat) tetRotate(g, 1);
      } else if (key === "z" || key === "Z") {
        event.preventDefault();
        if (!event.repeat) tetRotate(g, -1);
      } else if (code === "Space") {
        event.preventDefault();
        if (!event.repeat) tetLockAndSubmit(g, true);
      } else if (key === "c" || key === "C" || code === "ShiftLeft" || code === "ShiftRight") {
        event.preventDefault();
        if (!event.repeat) tetTriggerHold(g);
      }
    }

    function handleTetrisKeyUp(event) {
      const code = event.code;
      const key = event.key;
      if ((code === "ArrowLeft" || key === "a" || key === "A") && tetState.dasDir === -1) {
        tetState.dasDir = 0;
      } else if ((code === "ArrowRight" || key === "d" || key === "D") && tetState.dasDir === 1) {
        tetState.dasDir = 0;
      } else if (code === "ArrowDown" || key === "s" || key === "S") {
        tetState.softDropping = false;
      }
    }

    function tetStep(dt, g) {
      const room = host?.getRoom?.();
      const active = Boolean(room?.is_player && room.status === "active" && g && !g.finished && g.turn === "human");

      if (tetState.lastClearFlash > 0) tetState.lastClearFlash = Math.max(0, tetState.lastClearFlash - dt);
      if (tetState.botFlash > 0) tetState.botFlash = Math.max(0, tetState.botFlash - dt);

      for (let i = tetState.particles.length - 1; i >= 0; i -= 1) {
        const p = tetState.particles[i];
        p.life -= dt;
        if (p.life <= 0) {
          tetState.particles.splice(i, 1);
          continue;
        }
        p.vy += 320 * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
      }

      for (let i = tetState.lineFlashes.length - 1; i >= 0; i -= 1) {
        tetState.lineFlashes[i].life -= dt;
        if (tetState.lineFlashes[i].life <= 0) tetState.lineFlashes.splice(i, 1);
      }

      for (let i = tetState.popups.length - 1; i >= 0; i -= 1) {
        const pop = tetState.popups[i];
        pop.life -= dt;
        if (pop.life <= 0) {
          tetState.popups.splice(i, 1);
          continue;
        }
        pop.y -= 34 * dt;
      }

      if (!active || tetState.paused || tetState.locking || busy || !tetState.piece) return;

      // DAS / ARR horizontal repeat
      if (tetState.dasDir !== 0) {
        tetState.dasTimer += dt;
        if (tetState.dasTimer >= 0.145) {
          tetState.arrTimer += dt;
          while (tetState.arrTimer >= 0.042) {
            tetState.arrTimer -= 0.042;
            tetMoveHorizontal(g, tetState.dasDir);
          }
        }
      }

      // Smooth visual row interpolation
      tetState.visualRow += (tetState.row - tetState.visualRow) * Math.min(1, dt * 24);

      const grid = g.human?.grid;
      if (!Array.isArray(grid)) return;
      const lines = Number(g.human?.lines_cleared || 0);
      const baseInterval = Math.max(0.18, 0.78 - Math.min(lines, 60) * 0.0095);
      const interval = tetState.softDropping ? 0.045 : baseInterval;

      const canFall = tetCanPlace(grid, g, tetState.piece, tetState.rot, tetState.row + 1, tetState.col);
      if (canFall) {
        tetState.lockAcc = 0;
        tetState.gravityAcc += dt;
        while (tetState.gravityAcc >= interval) {
          tetState.gravityAcc -= interval;
          if (tetCanPlace(grid, g, tetState.piece, tetState.rot, tetState.row + 1, tetState.col)) {
            tetState.row += 1;
            tetState.lastWasRotate = false;
          } else {
            break;
          }
        }
      } else {
        tetState.gravityAcc = 0;
        tetState.lockAcc += dt * (tetState.softDropping ? 2.4 : 1.0);
        if (tetState.lockAcc >= 0.52) {
          tetLockAndSubmit(g, false);
        }
      }
    }

    function drawTetBlock(ctx, x, y, sz, colorInfo, opts = {}) {
      const fill = colorInfo.fill || "#38bdf8";
      const glow = colorInfo.glow || "#bae6fd";
      ctx.save();
      if (opts.alpha !== undefined) ctx.globalAlpha = opts.alpha;
      const pad = Math.max(1, sz * 0.06);
      const bx = x + pad;
      const by = y + pad;
      const bs = sz - pad * 2;
      const r = Math.max(2, sz * 0.14);

      if (opts.ghost) {
        roundRectPath(ctx, bx + 1, by + 1, bs - 2, bs - 2, r);
        ctx.fillStyle = fill;
        ctx.globalAlpha = 0.16;
        ctx.fill();
        ctx.globalAlpha = 0.72;
        ctx.strokeStyle = glow;
        ctx.lineWidth = 1.6;
        ctx.setLineDash([3, 2]);
        ctx.stroke();
        ctx.restore();
        return;
      }

      roundRectPath(ctx, bx, by, bs, bs, r);
      const grad = ctx.createLinearGradient(bx, by, bx + bs, by + bs);
      grad.addColorStop(0, glow);
      grad.addColorStop(0.28, fill);
      grad.addColorStop(1, fill);
      ctx.fillStyle = grad;
      ctx.fill();

      // Inner crystal facet sheen
      ctx.fillStyle = "rgba(255, 255, 255, 0.24)";
      ctx.fillRect(bx + 2, by + 2, bs - 4, Math.max(2, bs * 0.22));
      ctx.fillStyle = "rgba(0, 0, 0, 0.22)";
      ctx.fillRect(bx + 2, by + bs - Math.max(2, bs * 0.2), bs - 4, Math.max(2, bs * 0.18));

      ctx.strokeStyle = opts.isGarbage ? "rgba(226, 232, 240, 0.32)" : "rgba(255, 255, 255, 0.44)";
      ctx.lineWidth = 1;
      roundRectPath(ctx, bx + 0.5, by + 0.5, bs - 1, bs - 1, r);
      ctx.stroke();
      ctx.restore();
    }

    function drawTetMiniPiece(ctx, g, piece, boxX, boxY, boxW, boxH, dimmed = false) {
      if (!piece) return;
      const cells = tetShapes(g, piece, 0);
      const bounds = tetBounds(g, piece, 0);
      const sz = Math.min((boxW - 14) / Math.max(2, bounds.w), (boxH - 14) / Math.max(2, bounds.h), 16);
      const ox = boxX + (boxW - bounds.w * sz) * 0.5;
      const oy = boxY + (boxH - bounds.h * sz) * 0.5;
      const info = tetColorInfo(g, piece);
      for (let i = 0; i < cells.length; i += 1) {
        drawTetBlock(ctx, ox + cells[i][1] * sz, oy + cells[i][0] * sz, sz, info, {
          alpha: dimmed ? 0.36 : 1,
        });
      }
    }

    function drawTetGarbageBar(ctx, x, y, w, h, pending, nowSec, isLight) {
      roundRectPath(ctx, x, y, w, h, 3);
      ctx.fillStyle = isLight ? "rgba(15, 23, 42, 0.08)" : "rgba(15, 23, 42, 0.85)";
      ctx.fill();
      ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.35)" : "rgba(207, 169, 98, 0.28)";
      ctx.lineWidth = 1;
      ctx.stroke();

      const count = clamp(Number(pending || 0), 0, TET_H);
      if (count <= 0) return;
      const segH = h / TET_H;
      const fillH = count * segH;
      const pulse = 0.72 + 0.28 * Math.sin(nowSec * 9);
      const grad = ctx.createLinearGradient(x, y + h - fillH, x, y + h);
      grad.addColorStop(0, `rgba(251, 113, 133, ${pulse.toFixed(2)})`);
      grad.addColorStop(1, "#be123c");
      roundRectPath(ctx, x + 1, y + h - fillH + 1, w - 2, Math.max(4, fillH - 2), 2);
      ctx.fillStyle = grad;
      ctx.fill();

      // Segment notches
      ctx.strokeStyle = "rgba(0, 0, 0, 0.32)";
      ctx.lineWidth = 1;
      for (let i = 1; i < count; i += 1) {
        const ny = y + h - i * segH;
        ctx.beginPath();
        ctx.moveTo(x + 1, ny);
        ctx.lineTo(x + w - 1, ny);
        ctx.stroke();
      }
    }

    function drawTetrisCanvas() {
      const refs = mountedRefs?.tet;
      if (!refs?.canvas) return;
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!g) return;

      const isDuel = g.mode === "duel";
      const cw = isDuel ? TET_DUEL_CW : TET_SOLO_CW;
      const ch = TET_CH;
      refs.canvas.classList.toggle("is-solo", !isDuel);

      const ctx = prepCanvas(refs.canvas, cw, ch);
      if (!ctx) return;

      const isLight = isLightTheme();
      const nowSec = performance.now() / 1000;

      // Starlight Observatory backdrop
      const bg = ctx.createLinearGradient(0, 0, 0, ch);
      if (isLight) {
        bg.addColorStop(0, "#eef3fa");
        bg.addColorStop(1, "#dfe8f4");
      } else {
        bg.addColorStop(0, "#070d20");
        bg.addColorStop(0.55, "#050915");
        bg.addColorStop(1, "#03060f");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, cw, ch);

      // Subtle starlight speckles
      tetState.stars.forEach((st) => {
        if (st.x > cw) return;
        const a = (isLight ? 0.14 : 0.25) + 0.22 * Math.sin(nowSec * 1.5 + st.phase);
        ctx.fillStyle = isLight ? `rgba(156, 113, 36, ${a.toFixed(2)})` : `rgba(247, 223, 166, ${a.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
        ctx.fill();
      });

      const h = g.human || {};
      const b = g.bot || null;
      const wellX = isDuel ? 116 : 114;
      const wellY = 38;
      const cellSz = 23;
      const wellW = TET_W * cellSz;
      const wellH = TET_H * cellSz;

      // Helper to draw side frame boxes
      const drawFrameBox = (bx, by, bw, bh, title) => {
        roundRectPath(ctx, bx, by, bw, bh, 5);
        ctx.fillStyle = isLight ? "rgba(255, 253, 248, 0.92)" : "rgba(11, 18, 38, 0.88)";
        ctx.fill();
        ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.42)" : "rgba(207, 169, 98, 0.36)";
        ctx.lineWidth = 1.2;
        ctx.stroke();
        if (title) {
          ctx.fillStyle = isLight ? "#8c5e12" : "#f5d896";
          ctx.font = "800 10px sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(title, bx + bw / 2, by + 11);
        }
      };

      // 1. HOLD Box (Left)
      drawFrameBox(12, 38, 80, 82, "HOLD 暂存");
      drawTetMiniPiece(ctx, g, h.hold_piece, 14, 56, 76, 60, Boolean(h.hold_used_this_turn));

      // Compact Human side badges under HOLD
      drawFrameBox(12, 130, 80, 128, "状态");
      ctx.textAlign = "center";
      ctx.font = "700 10px sans-serif";
      ctx.fillStyle = isLight ? "#524534" : "#94a3b8";
      ctx.fillText("连击 REN", 52, 158);
      ctx.font = "900 16px sans-serif";
      ctx.fillStyle = Number(h.combo || 0) >= 2 ? "#f59e0b" : (isLight ? "#1e293b" : "#f1eadb");
      ctx.fillText(`${Number(h.combo || 0)}`, 52, 176);

      ctx.font = "700 10px sans-serif";
      ctx.fillStyle = isLight ? "#524534" : "#94a3b8";
      ctx.fillText("B2B 连发", 52, 200);
      ctx.font = "800 12px sans-serif";
      ctx.fillStyle = h.b2b ? "#a855f7" : (isLight ? "#64748b" : "#64748b");
      ctx.fillText(h.b2b ? `激活 ×${Number(h.b2b_streak || 1)}` : "待触发", 52, 218);

      ctx.font = "700 10px sans-serif";
      ctx.fillStyle = Number(h.pending_garbage || 0) > 0 ? "#f43f5e" : (isLight ? "#524534" : "#94a3b8");
      ctx.fillText(`待压 ${Number(h.pending_garbage || 0)} 行`, 52, 244);

      // 2. Human Incoming Garbage Meter Column
      drawTetGarbageBar(ctx, wellX - 16, wellY, 10, wellH, h.pending_garbage || 0, nowSec, isLight);

      // 3. Player Well Header + Backdrop
      ctx.textAlign = "left";
      ctx.font = "800 12px sans-serif";
      ctx.fillStyle = isLight ? "#0284c7" : "#38bdf8";
      ctx.fillText("✦ 你的星穹方阵", wellX, 22);
      ctx.textAlign = "right";
      ctx.fillStyle = isLight ? "#8c5e12" : "#f5d896";
      ctx.fillText(`${Number(h.score || 0)} 分 · ${Number(h.lines_cleared || 0)} 行`, wellX + wellW, 22);

      roundRectPath(ctx, wellX - 2, wellY - 2, wellW + 4, wellH + 4, 4);
      ctx.fillStyle = isLight ? "#f8fafc" : "#070d1f";
      ctx.fill();
      ctx.strokeStyle = Number(h.pending_garbage || 0) >= 4
        ? "#f43f5e"
        : (isLight ? "rgba(2, 132, 199, 0.55)" : "rgba(56, 189, 248, 0.58)");
      ctx.lineWidth = 2;
      ctx.stroke();

      // Grid lines
      ctx.strokeStyle = isLight ? "rgba(15, 23, 42, 0.08)" : "rgba(148, 163, 184, 0.11)";
      ctx.lineWidth = 1;
      for (let c = 1; c < TET_W; c += 1) {
        ctx.beginPath();
        ctx.moveTo(wellX + c * cellSz, wellY);
        ctx.lineTo(wellX + c * cellSz, wellY + wellH);
        ctx.stroke();
      }
      for (let r = 1; r < TET_H; r += 1) {
        ctx.beginPath();
        ctx.moveTo(wellX, wellY + r * cellSz);
        ctx.lineTo(wellX + wellW, wellY + r * cellSz);
        ctx.stroke();
      }

      // Danger horizon at row 4
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = isLight ? "rgba(225, 29, 72, 0.25)" : "rgba(251, 113, 133, 0.24)";
      ctx.beginPath();
      ctx.moveTo(wellX, wellY + 4 * cellSz);
      ctx.lineTo(wellX + wellW, wellY + 4 * cellSz);
      ctx.stroke();
      ctx.restore();

      // Locked blocks on Human board
      const hGrid = Array.isArray(h.grid) ? h.grid : [];
      for (let r = 0; r < TET_H; r += 1) {
        const rowArr = hGrid[r];
        if (!Array.isArray(rowArr)) continue;
        for (let c = 0; c < TET_W; c += 1) {
          const tok = rowArr[c];
          if (!tok) continue;
          drawTetBlock(ctx, wellX + c * cellSz, wellY + r * cellSz, cellSz, tetColorInfo(g, tok), {
            isGarbage: tok === "G",
          });
        }
      }

      // Active Falling Piece + Ghost Projection
      if (!g.finished && room?.status === "active" && tetState.piece && !tetState.locking) {
        const cells = tetShapes(g, tetState.piece, tetState.rot);
        const info = tetColorInfo(g, tetState.piece);
        let ghostR = tetState.row;
        while (tetCanPlace(hGrid, g, tetState.piece, tetState.rot, ghostR + 1, tetState.col)) {
          ghostR += 1;
        }
        if (ghostR >= tetState.row) {
          for (let i = 0; i < cells.length; i += 1) {
            drawTetBlock(
              ctx,
              wellX + (tetState.col + cells[i][1]) * cellSz,
              wellY + (ghostR + cells[i][0]) * cellSz,
              cellSz,
              info,
              { ghost: true },
            );
          }
        }
        const drawR = Math.min(ghostR, tetState.visualRow);
        for (let i = 0; i < cells.length; i += 1) {
          drawTetBlock(
            ctx,
            wellX + (tetState.col + cells[i][1]) * cellSz,
            wellY + (drawR + cells[i][0]) * cellSz,
            cellSz,
            info,
          );
        }
      }

      // Line clear horizontal flash bars
      for (let i = 0; i < tetState.lineFlashes.length; i += 1) {
        const lf = tetState.lineFlashes[i];
        const a = clamp(lf.life / lf.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = a * 0.82;
        ctx.fillStyle = "#fef08a";
        ctx.fillRect(wellX, wellY + lf.row * cellSz, wellW, cellSz);
        ctx.restore();
      }

      // Pause overlay inside player well
      if (tetState.paused && !g.finished) {
        ctx.save();
        ctx.fillStyle = isLight ? "rgba(255, 252, 245, 0.78)" : "rgba(5, 9, 22, 0.76)";
        ctx.fillRect(wellX, wellY, wellW, wellH);
        ctx.fillStyle = isLight ? "#8c5e12" : "#f7dfa6";
        ctx.font = "900 22px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("已暂停", wellX + wellW / 2, wellY + wellH / 2 - 8);
        ctx.font = "700 12px sans-serif";
        ctx.fillStyle = isLight ? "#524534" : "#cbd5e1";
        ctx.fillText("按 P 或点击恢复继续下落", wellX + wellW / 2, wellY + wellH / 2 + 18);
        ctx.restore();
      }

      // 4. NEXT-5 Queue Column
      const nextX = wellX + wellW + 10;
      const nextW = 84;
      drawFrameBox(nextX, 38, nextW, 384, "NEXT 下 5 块");
      const nq = Array.isArray(h.next_queue) ? h.next_queue : [];
      for (let i = 0; i < 5; i += 1) {
        const slotY = 58 + i * 71;
        roundRectPath(ctx, nextX + 6, slotY, nextW - 12, 62, 4);
        ctx.fillStyle = i === 0
          ? (isLight ? "rgba(2, 132, 199, 0.10)" : "rgba(56, 189, 248, 0.12)")
          : (isLight ? "rgba(15, 23, 42, 0.04)" : "rgba(7, 11, 24, 0.55)");
        ctx.fill();
        if (nq[i]) {
          drawTetMiniPiece(ctx, g, nq[i], nextX + 6, slotY, nextW - 12, 62, false);
        }
      }

      // Hurry-Up or Sprint progress panel below Next-5
      drawFrameBox(nextX, 430, nextW, 68, isDuel ? "对战节拍" : "冲刺进度");
      ctx.textAlign = "center";
      if (isDuel) {
        const placed = Number(h.pieces_placed || 0);
        const hurry = Number(g.hurry_up_pieces || 60);
        const isHurry = placed >= hurry;
        ctx.font = "800 11px sans-serif";
        ctx.fillStyle = isHurry ? "#f43f5e" : (isLight ? "#524534" : "#94a3b8");
        ctx.fillText(isHurry ? "⚡ 加速压制!" : `${placed}/${hurry} 块`, nextX + nextW / 2, 464);
        ctx.font = "700 10px sans-serif";
        ctx.fillStyle = isLight ? "#8c5e12" : "#f5d896";
        ctx.fillText(`发垃圾 ${Number(h.garbage_sent || 0)}`, nextX + nextW / 2, 484);
      } else {
        const target = Number(g.target_lines || 0);
        const cur = Number(h.lines_cleared || 0);
        ctx.font = "900 14px sans-serif";
        ctx.fillStyle = isLight ? "#0284c7" : "#38bdf8";
        ctx.fillText(target > 0 ? `${cur}/${target}` : `${cur} 行`, nextX + nextW / 2, 466);
        ctx.font = "700 10px sans-serif";
        ctx.fillStyle = isLight ? "#524534" : "#94a3b8";
        ctx.fillText(target > 0 ? "40行冲刺" : "马拉松模式", nextX + nextW / 2, 486);
      }

      // 5. Bot Live Board (Duel Mode)
      if (isDuel && b) {
        const botCell = 21;
        const botWellW = TET_W * botCell;
        const botWellH = TET_H * botCell;
        const botWellX = cw - botWellW - 22;
        const botWellY = 58;

        // Bot Garbage Meter
        drawTetGarbageBar(ctx, botWellX - 14, botWellY, 9, botWellH, b.pending_garbage || 0, nowSec, isLight);

        // Bot Header
        ctx.textAlign = "left";
        ctx.font = "800 12px sans-serif";
        ctx.fillStyle = isLight ? "#e11d48" : "#fb7185";
        ctx.fillText(`✦ ${getBotName()}`, botWellX, 24);
        ctx.font = "700 11px sans-serif";
        ctx.fillStyle = isLight ? "#524534" : "#cbd5e1";
        ctx.fillText(`${Number(b.score || 0)} 分 · 消 ${Number(b.lines_cleared || 0)} 行 · 发 ${Number(b.garbage_sent || 0)}`, botWellX, 42);

        roundRectPath(ctx, botWellX - 2, botWellY - 2, botWellW + 4, botWellH + 4, 4);
        ctx.fillStyle = isLight ? "#f8fafc" : "#080c1c";
        ctx.fill();
        ctx.strokeStyle = tetState.botFlash > 0
          ? "#fb7185"
          : (isLight ? "rgba(225, 29, 72, 0.45)" : "rgba(251, 113, 133, 0.48)");
        ctx.lineWidth = tetState.botFlash > 0 ? 2.5 : 1.6;
        ctx.stroke();

        // Bot grid lines
        ctx.strokeStyle = isLight ? "rgba(15, 23, 42, 0.06)" : "rgba(148, 163, 184, 0.08)";
        ctx.lineWidth = 1;
        for (let c = 1; c < TET_W; c += 1) {
          ctx.beginPath();
          ctx.moveTo(botWellX + c * botCell, botWellY);
          ctx.lineTo(botWellX + c * botCell, botWellY + botWellH);
          ctx.stroke();
        }
        for (let r = 1; r < TET_H; r += 1) {
          ctx.beginPath();
          ctx.moveTo(botWellX, botWellY + r * botCell);
          ctx.lineTo(botWellX + botWellW, botWellY + r * botCell);
          ctx.stroke();
        }

        const bGrid = Array.isArray(b.grid) ? b.grid : [];
        for (let r = 0; r < TET_H; r += 1) {
          const rowArr = bGrid[r];
          if (!Array.isArray(rowArr)) continue;
          for (let c = 0; c < TET_W; c += 1) {
            const tok = rowArr[c];
            if (!tok) continue;
            drawTetBlock(ctx, botWellX + c * botCell, botWellY + r * botCell, botCell, tetColorInfo(g, tok), {
              isGarbage: tok === "G",
            });
          }
        }

        // Bot next preview footer strip
        ctx.textAlign = "left";
        ctx.font = "700 10px sans-serif";
        ctx.fillStyle = isLight ? "#7a6d5a" : "#94a3b8";
        ctx.fillText(
          `对手下块: ${(Array.isArray(b.next_queue) ? b.next_queue.slice(0, 3).join(" · ") : "-")}  |  暂存: ${b.hold_piece || "无"}`,
          botWellX,
          botWellY + botWellH + 18,
        );
      }

      // 6. Particles & Callout Popups
      for (let i = 0; i < tetState.particles.length; i += 1) {
        const p = tetState.particles[i];
        ctx.save();
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.fillStyle = p.color;
        ctx.fillRect(p.x - p.size * 0.5, p.y - p.size * 0.5, p.size, p.size);
        ctx.restore();
      }
      for (let i = 0; i < tetState.popups.length; i += 1) {
        const pop = tetState.popups[i];
        ctx.save();
        ctx.globalAlpha = clamp(pop.life / pop.maxLife, 0, 1);
        ctx.font = "900 15px sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = pop.color;
        ctx.fillText(pop.text, pop.x, pop.y);
        ctx.restore();
      }
    }

    function tetEnsureLoop() {
      if (tetState.rafId) return;
      tetState.lastTs = performance.now();
      const tick = (now) => {
        tetState.rafId = 0;
        const room = host?.getRoom?.();
        if (!room || room.game_type !== "tetris_vs" || activeMountedGame !== "tetris_vs") return;
        const g = room.game;
        if (!g) return;
        const dt = Math.min(0.04, Math.max(0.001, (now - tetState.lastTs) / 1000));
        tetState.lastTs = now;

        tetStep(dt, g);
        drawTetrisCanvas();

        const hasFx = tetState.particles.length > 0 || tetState.popups.length > 0 || tetState.lineFlashes.length > 0 || tetState.botFlash > 0;
        if ((room.status === "active" && !g.finished) || hasFx) {
          tetState.rafId = window.requestAnimationFrame(tick);
        }
      };
      tetState.rafId = window.requestAnimationFrame(tick);
    }

    function bindTetRepeatBtn(btn, actionFn) {
      btn.addEventListener("pointerdown", (event) => {
        event.preventDefault();
        actionFn();
        if (tetState.touchHoldTimer) clearManagedTimeout(tetState.touchHoldTimer);
        const startRepeat = () => {
          tetState.touchHoldTimer = setManagedTimeout(() => {
            actionFn();
            startRepeat();
          }, 85);
        };
        tetState.touchHoldTimer = setManagedTimeout(startRepeat, 210);
      });
    }

    function mountTetrisBody(refs) {
      const statusBar = el("div", "v20a1-status-bar");
      const statusText = el("span", "v20a1-status-text");
      const statusActions = el("div", "v20a1-status-actions");
      const pauseBtn = el("button", "v20a1-btn is-sm", "⏸ 暂停");
      pauseBtn.type = "button";
      const resignBtn = makeResignButton("tetris_vs");
      statusActions.append(pauseBtn, resignBtn);
      statusBar.append(statusText, statusActions);

      const alertBar = el("div", "v20a1-alert");
      alertBar.hidden = true;

      const layout = el("div", "v20a1-tet-layout");
      const stageWrap = el("div", "v20a1-tet-stage-wrap");
      const canvas = el("canvas", "v20a1-tet-canvas");
      stageWrap.appendChild(canvas);

      const controls = el("div", "v20a1-tet-controls");
      const padGrid = el("div", "v20a1-tet-pad-grid");

      const btnLeft = el("button", "v20a1-btn v20a1-tet-pad-btn", "◀ 左移");
      const btnRight = el("button", "v20a1-btn v20a1-tet-pad-btn", "▶ 右移");
      const btnRotL = el("button", "v20a1-btn v20a1-tet-pad-btn is-violet", "↺ 逆转");
      const btnRotR = el("button", "v20a1-btn v20a1-tet-pad-btn is-cyan", "↻ 顺转");
      const btnDown = el("button", "v20a1-btn v20a1-tet-pad-btn", "▼ 软降");
      const btnHold = el("button", "v20a1-btn v20a1-tet-pad-btn is-gold", "⇄ 暂存");
      const btnHard = el("button", "v20a1-btn v20a1-tet-pad-btn is-primary is-hard", "⤓ 硬降落块 (Space)");

      [btnLeft, btnRight, btnRotL, btnRotR, btnDown, btnHold, btnHard].forEach((b) => { b.type = "button"; });
      padGrid.append(btnLeft, btnRight, btnRotL, btnRotR, btnDown, btnHold, btnHard);

      const keyHints = el("div", "v20a1-key-hints");
      const hintSpecs = [
        ["← / →", "移动"],
        ["↑ / X", "顺转"],
        ["Z", "逆转"],
        ["↓", "软降"],
        ["Space", "硬降"],
        ["C / Shift", "暂存 Hold"],
        ["P", "暂停"],
      ];
      hintSpecs.forEach(([k, lbl]) => {
        const sp = el("span", "");
        sp.append(el("span", "v20a1-kbd", k), ` ${lbl}`);
        keyHints.appendChild(sp);
      });
      controls.append(padGrid, keyHints);

      const hudRow = el("div", "v20a1-tet-hud-row");
      const humanPanel = el("div", "v20a1-panel");
      humanPanel.appendChild(el("div", "v20a1-panel-title", "你的星穹战绩"));
      const humanGrid = el("div", "v20a1-stat-grid is-cols-4");
      humanPanel.appendChild(humanGrid);

      const botPanel = el("div", "v20a1-panel");
      const botTitle = el("div", "v20a1-panel-title", "对手星穹战绩");
      const botGrid = el("div", "v20a1-stat-grid is-cols-4");
      botPanel.append(botTitle, botGrid);

      hudRow.append(humanPanel, botPanel);
      layout.append(stageWrap, controls, hudRow);

      refs.activeWrap.append(statusBar, alertBar, layout);
      refs.tet = {
        statusText,
        pauseBtn,
        resignBtn,
        alertBar,
        canvas,
        btnLeft,
        btnRight,
        btnRotL,
        btnRotR,
        btnDown,
        btnHold,
        btnHard,
        hudRow,
        humanGrid,
        botPanel,
        botTitle,
        botGrid,
      };

      pauseBtn.addEventListener("click", () => {
        tetState.paused = !tetState.paused;
        renderKeys.tetris_vs = "";
        render();
      });
      bindTetRepeatBtn(btnLeft, () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetMoveHorizontal(g, -1);
      });
      bindTetRepeatBtn(btnRight, () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetMoveHorizontal(g, 1);
      });
      bindTetRepeatBtn(btnDown, () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetSoftStep(g);
      });
      btnRotL.addEventListener("click", () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetRotate(g, -1);
      });
      btnRotR.addEventListener("click", () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetRotate(g, 1);
      });
      btnHold.addEventListener("click", () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetTriggerHold(g);
      });
      btnHard.addEventListener("click", () => {
        const g = host?.getRoom?.()?.game;
        if (g) tetLockAndSubmit(g, true);
      });
    }

    function fillStatGrid(gridEl, entries) {
      gridEl.replaceChildren();
      entries.forEach((it) => {
        const card = el("div", "v20a1-stat-card");
        card.append(
          el("span", "v20a1-stat-label", it.label),
          el("span", `v20a1-stat-val${it.cls ? ` ${it.cls}` : ""}`, it.val),
        );
        gridEl.appendChild(card);
      });
    }

    function renderTetris(refs, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "waiting";
      refs.setupWrap.hidden = !inLobby;
      refs.activeWrap.hidden = inLobby;
      refs.historyBox.hidden = inLobby;

      if (inLobby) {
        if (tetState.rafId) {
          window.cancelAnimationFrame(tetState.rafId);
          tetState.rafId = 0;
        }
        const sig = `lobby:${setupOpts.tetris_vs.mode}:${setupOpts.tetris_vs.solo_mode}:${room.is_player}:${room.player_confirmed}:${busy}`;
        if (renderKeys.tetris_vs === sig) return;
        renderKeys.tetris_vs = sig;

        setPills(refs.pillsEl, [
          { text: "10×20 双屏 7-Bag", cls: "is-cyan" },
          { text: `难度 ${difficultyLabel(room.difficulty)}`, cls: "is-gold" },
        ]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        refs.setupWrap.appendChild(el("p", "v20a1-setup-desc", GAME_META.tetris_vs.desc));

        const modeGrp = el("div", "v20a1-setup-group");
        modeGrp.appendChild(el("div", "v20a1-setup-label", "对局模式"));
        const modeRow = el("div", "v20a1-chip-row");
        [
          { id: "duel", label: "⚔ 1v1 星灵对决（垃圾行互攻）" },
          { id: "solo", label: "★ 单人模式（冲刺 / 马拉松）" },
        ].forEach((m) => {
          const b = el("button", `v20a1-btn is-sm${setupOpts.tetris_vs.mode === m.id ? " is-active" : ""}`, m.label);
          b.type = "button";
          b.addEventListener("click", () => {
            setupOpts.tetris_vs.mode = m.id;
            renderKeys.tetris_vs = "";
            render();
          });
          modeRow.appendChild(b);
        });
        modeGrp.appendChild(modeRow);
        refs.setupWrap.appendChild(modeGrp);

        if (setupOpts.tetris_vs.mode === "solo") {
          const soloGrp = el("div", "v20a1-setup-group");
          soloGrp.appendChild(el("div", "v20a1-setup-label", "单人规则"));
          const soloRow = el("div", "v20a1-chip-row");
          [
            { id: "sprint", label: "⚡ 40 行极速冲刺" },
            { id: "marathon", label: "∞ 无尽马拉松冲分" },
          ].forEach((s) => {
            const b = el("button", `v20a1-btn is-sm${setupOpts.tetris_vs.solo_mode === s.id ? " is-active" : ""}`, s.label);
            b.type = "button";
            b.addEventListener("click", () => {
              setupOpts.tetris_vs.solo_mode = s.id;
              renderKeys.tetris_vs = "";
              render();
            });
            soloRow.appendChild(b);
          });
          soloGrp.appendChild(soloRow);
          refs.setupWrap.appendChild(soloGrp);
        }

        refs.setupWrap.appendChild(renderSetupFooter(room, "tetris_vs", "✦ 开启星穹俄罗斯方块"));
        return;
      }

      const h = g.human || {};
      const b = g.bot || null;
      const rKey = `${room.room_id || ""}:${g.seed || 0}`;
      const sSig = `${rKey}:${g.seq || 0}:${h.pieces_placed || 0}:${h.current_piece || ""}:${h.hold_piece || ""}:${h.hold_used_this_turn ? 1 : 0}`;
      if (tetState.roomKey !== rKey) {
        tetState.roomKey = rKey;
        tetState.seqSig = "";
        tetState.paused = false;
        tetState.particles = [];
        tetState.popups = [];
        tetState.lineFlashes = [];
      }
      if (tetState.seqSig !== sSig) {
        const hadPrev = tetState.seqSig !== "";
        tetState.seqSig = sSig;
        if (hadPrev && g.last_fx?.actor === "bot") {
          tetState.botFlash = 0.45;
          if (Number(g.last_fx.garbage_sent || 0) > 0) {
            flashFxBanner(`⚠ ${getBotName()} 向你发来 ${g.last_fx.garbage_sent} 行垃圾行！消行可抵消！`, 2200);
          }
        }
        tetSpawnPieceFromServer(g);
      }

      const uiSig = `${sSig}:${g.finished ? 1 : 0}:${tetState.paused ? 1 : 0}:${busy ? 1 : 0}:${room.is_player ? 1 : 0}`;
      if (renderKeys.tetris_vs !== uiSig) {
        renderKeys.tetris_vs = uiSig;
        const isDuel = g.mode === "duel";
        setPills(refs.pillsEl, [
          { text: isDuel ? "1v1 垃圾互攻" : (Number(g.target_lines || 0) > 0 ? `${g.target_lines} 行冲刺` : "单人马拉松"), cls: "is-cyan" },
          { text: `难度 ${difficultyLabel(g.difficulty)}`, cls: "is-gold" },
          { text: g.finished ? "已结束" : (tetState.paused ? "已暂停" : "进行中"), cls: g.finished ? "is-rose" : "is-emerald" },
        ]);

        const tr = refs.tet;
        tr.statusText.textContent = g.status_text || g.summary || "";
        tr.pauseBtn.textContent = tetState.paused ? "▶ 继续" : "⏸ 暂停";
        tr.pauseBtn.disabled = g.finished || !room.is_player;
        tr.resignBtn.disabled = g.finished || !room.is_player || busy;

        const pendingG = Number(h.pending_garbage || 0);
        tr.alertBar.hidden = pendingG <= 0 || g.finished;
        if (!tr.alertBar.hidden) {
          tr.alertBar.textContent = `⚠ 警报：${pendingG} 行星岩垃圾行即将抬升！立即触发消行可先抵消来袭攻击！`;
        }

        const ctrlDisabled = Boolean(g.finished || !room.is_player || g.turn !== "human" || tetState.paused || busy);
        tr.btnLeft.disabled = ctrlDisabled;
        tr.btnRight.disabled = ctrlDisabled;
        tr.btnRotL.disabled = ctrlDisabled;
        tr.btnRotR.disabled = ctrlDisabled;
        tr.btnDown.disabled = ctrlDisabled;
        tr.btnHard.disabled = ctrlDisabled;
        tr.btnHold.disabled = ctrlDisabled || Boolean(h.hold_used_this_turn);

        tr.hudRow.classList.toggle("is-solo", !isDuel);
        tr.botPanel.hidden = !isDuel;
        fillStatGrid(tr.humanGrid, [
          { label: "得分", val: String(Number(h.score || 0)), cls: "is-gold" },
          { label: "消行", val: String(Number(h.lines_cleared || 0)), cls: "is-cyan" },
          { label: "发垃圾", val: String(Number(h.garbage_sent || 0)), cls: "is-rose" },
          { label: "T-Spin / 四消", val: `${Number(h.t_spins || 0)} / ${Number(h.tetrises || 0)}`, cls: "is-emerald" },
        ]);
        if (isDuel && b) {
          tr.botTitle.textContent = `${getBotName()} 实时战绩`;
          fillStatGrid(tr.botGrid, [
            { label: "对手得分", val: String(Number(b.score || 0)), cls: "is-rose" },
            { label: "对手消行", val: String(Number(b.lines_cleared || 0)) },
            { label: "对手发垃圾", val: String(Number(b.garbage_sent || 0)), cls: "is-rose" },
            { label: "最大连击", val: String(Number(b.max_combo || 0)), cls: "is-gold" },
          ]);
        }

        renderFinishBar(refs, room, g, [
          { text: `你的得分 ${Number(h.score || 0)}`, cls: "is-gold" },
          { text: `消行 ${Number(h.lines_cleared || 0)}`, cls: "is-cyan" },
          ...(isDuel && b ? [{ text: `${getBotName()} ${Number(b.score || 0)} 分`, cls: "is-rose" }] : []),
          { text: `最高连击 ${Number(h.max_combo || 0)}`, cls: "is-emerald" },
        ]);
        renderEventsList(refs.historyList, g.events, "开始下落方块吧！");
        maybeCelebrate(room, g);
      }

      drawTetrisCanvas();
      if (room.status === "active" && !g.finished) {
        tetEnsureLoop();
      }
    }

    /* ========================================================================
       GAME 2: NEON AIR HOCKEY (霓虹空气曲棍球) — 60fps 2D Physics Rink
       ======================================================================== */

    function ahSpawnSparks(x, y, color, count = 12, speed = 260) {
      for (let i = 0; i < count; i += 1) {
        const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.5;
        const spd = speed * (0.4 + Math.random() * 0.8);
        ahState.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          r: 2 + Math.random() * 3,
          color,
          life: 0.28 + Math.random() * 0.25,
          maxLife: 0.53,
        });
      }
    }

    function ahSpawnWave(x, y, maxR, color) {
      ahState.waves.push({
        x,
        y,
        r: 14,
        maxR,
        color,
        life: 0.55,
        maxLife: 0.55,
      });
    }

    function ahSpawnPopup(x, y, text, color) {
      ahState.popups.push({
        x,
        y,
        text,
        color,
        life: 1.15,
        maxLife: 1.15,
      });
    }

    function ahResetFaceoff(g) {
      const serveTo = g?.serve_to === "bot" ? "bot" : "human";
      ahState.serveTo = serveTo;
      const ent = g?.entities || {};
      const puckY = serveTo === "human" ? 540 : 360;
      ahState.puck = {
        x: Number(ent.puck?.x ?? AH_W * 0.5),
        y: Number(ent.puck?.y ?? puckY),
        vx: 0,
        vy: 0,
      };
      ahState.human.x = Number(ent.human_mallet?.x ?? AH_W * 0.5);
      ahState.human.y = Number(ent.human_mallet?.y ?? AH_H - 120);
      ahState.human.vx = 0;
      ahState.human.vy = 0;
      ahState.human.targetX = ahState.human.x;
      ahState.human.targetY = ahState.human.y;

      ahState.bot.x = Number(ent.bot_mallet?.x ?? AH_W * 0.5);
      ahState.bot.y = Number(ent.bot_mallet?.y ?? 120);
      ahState.bot.vx = 0;
      ahState.bot.vy = 0;
      ahState.bot.targetX = ahState.bot.x;
      ahState.bot.targetY = ahState.bot.y;
      ahState.bot.reactAcc = 0;

      ahState.activePowerup = g?.active_powerup ? { ...g.active_powerup } : null;
      ahState.fieldPowerup = g?.field_powerup ? { ...g.field_powerup } : null;
      ahState.pickedPowerupThisRally = null;
      ahState.lastHitter = serveTo;
      ahState.rallyHits = 0;
      ahState.rallyMaxSpeed = 0;
      ahState.rallyStartMs = performance.now();
      ahState.faceoffPause = 0.50;
      ahState.trail = [];
    }

    function ahGoalBounds(narrowed) {
      const w = AH_GOAL_W * (narrowed ? AH_FROST_SCALE : 1.0);
      const l = (AH_W - w) * 0.5;
      return [l, l + w];
    }

    function ahResolveMalletHit(mallet, strikeScale, maxSpeed, isHuman) {
      const p = ahState.puck;
      const dx = p.x - mallet.x;
      const dy = p.y - mallet.y;
      const distSq = dx * dx + dy * dy;
      const minDist = AH_PUCK_R + AH_MALLET_R;
      if (distSq >= minDist * minDist) return false;

      const dist = Math.sqrt(distSq);
      const nx = dist < 1e-6 ? 0 : dx / dist;
      const ny = dist < 1e-6 ? (p.y >= mallet.y ? 1 : -1) : dy / dist;

      const overlap = minDist - dist + 0.6;
      p.x += nx * overlap;
      p.y += ny * overlap;

      const rvx = p.vx - mallet.vx;
      const rvy = p.vy - mallet.vy;
      const velAlongNormal = rvx * nx + rvy * ny;
      if (velAlongNormal < 0) {
        const impulse = -(1 + AH_MALLET_REST) * velAlongNormal;
        p.vx += impulse * nx;
        p.vy += impulse * ny;
      }

      p.vx += mallet.vx * 0.58 * strikeScale;
      p.vy += mallet.vy * 0.58 * strikeScale;

      let speed = Math.hypot(p.vx, p.vy);
      const minPost = 370 * strikeScale;
      if (speed < minPost) {
        if (speed < 1e-3) {
          p.vx = nx * minPost;
          p.vy = ny * minPost;
        } else {
          const s = minPost / speed;
          p.vx *= s;
          p.vy *= s;
        }
        speed = minPost;
      } else if (speed > maxSpeed) {
        const s = maxSpeed / speed;
        p.vx *= s;
        p.vy *= s;
        speed = maxSpeed;
      }

      const cx = mallet.x + nx * AH_MALLET_R;
      const cy = mallet.y + ny * AH_MALLET_R;
      const intensity = clamp(speed / 1400, 0.2, 1.0);
      ahSpawnSparks(cx, cy, isHuman ? "#38bdf8" : "#fb7185", Math.round(8 + intensity * 12), 200 + intensity * 260);
      ahSpawnWave(cx, cy, 42 + intensity * 36, isHuman ? "#7dd3fc" : "#fda4af");
      if (speed > 960) ahState.shake = Math.min(8, (speed - 900) / 140);
      audio.hit(intensity);
      return true;
    }

    function ahMoveMalletToward(m, tx, ty, maxSpeed, dt, yMin, yMax) {
      const cx = clamp(tx, AH_MALLET_R, AH_W - AH_MALLET_R);
      const cy = clamp(ty, yMin, yMax);
      const dx = cx - m.x;
      const dy = cy - m.y;
      const dist = Math.hypot(dx, dy);
      const maxStep = maxSpeed * dt;
      let nx = m.x;
      let ny = m.y;
      if (dist > 1e-5) {
        if (dist <= maxStep) {
          nx = cx;
          ny = cy;
        } else {
          const r = maxStep / dist;
          nx = m.x + dx * r;
          ny = m.y + dy * r;
        }
      }
      m.vx = (nx - m.x) / Math.max(dt, 1e-4);
      m.vy = (ny - m.y) / Math.max(dt, 1e-4);
      m.x = nx;
      m.y = ny;
    }

    function ahReportGoal(scorer) {
      if (ahState.syncingGoal) return;
      ahState.syncingGoal = true;

      const isHuman = scorer === "human";
      const gx = AH_W * 0.5;
      const gy = isHuman ? 28 : AH_H - 28;
      ahSpawnWave(gx, gy, 240, isHuman ? "#38bdf8" : "#fb7185");
      ahSpawnSparks(gx, gy, isHuman ? "#fde68a" : "#fda4af", 28, 360);
      ahSpawnPopup(AH_W * 0.5, AH_H * 0.5, isHuman ? "✦ GOAL! 你破门得分!" : "对手破门得分!", isHuman ? "#38bdf8" : "#fb7185");
      ahState.shake = 10;
      audio.goal(isHuman);

      const elapsedRaw = Math.round(performance.now() - (ahState.rallyStartMs || performance.now()));
      const elapsedMs = clamp(elapsedRaw, 200, 300000);
      const nowClientTs = Math.max(Math.trunc(Date.now()), ahState.lastClientTsMs + 250);
      ahState.lastClientTsMs = nowClientTs;

      const payload = {
        action: "score_goal",
        scorer,
        rally_hits: clamp(Math.round(ahState.rallyHits), 0, 500),
        max_speed: Number(clamp(ahState.rallyMaxSpeed, 0, AH_MAX_REPORTED_SPEED).toFixed(1)),
        elapsed_ms: elapsedMs,
        client_ts_ms: nowClientTs,
      };
      if (ahState.pickedPowerupThisRally) {
        payload.powerup = ahState.pickedPowerupThisRally;
      }

      // Immediately neutralize puck & pause briefly so goal never double-fires
      ahState.puck.x = AH_W * 0.5;
      ahState.puck.y = AH_H * 0.5;
      ahState.puck.vx = 0;
      ahState.puck.vy = 0;
      ahState.trail = [];
      ahState.faceoffPause = 0.65;

      sendV20Action(payload, "上报进球失败", { allowConcurrent: true }).then((data) => {
        if (!data) {
          ahResetFaceoff(host?.getRoom?.()?.game);
        }
      }).finally(() => {
        ahState.syncingGoal = false;
      });
    }

    function ahStepPhysics(dt, g) {
      // Update visual particles, waves, popups, shake
      if (ahState.shake > 0) ahState.shake = Math.max(0, ahState.shake - dt * 28);
      for (let i = ahState.particles.length - 1; i >= 0; i -= 1) {
        const pt = ahState.particles[i];
        pt.life -= dt;
        if (pt.life <= 0) {
          ahState.particles.splice(i, 1);
          continue;
        }
        pt.vx *= 0.94;
        pt.vy *= 0.94;
        pt.x += pt.vx * dt;
        pt.y += pt.vy * dt;
      }
      for (let i = ahState.waves.length - 1; i >= 0; i -= 1) {
        const w = ahState.waves[i];
        w.life -= dt;
        if (w.life <= 0) {
          ahState.waves.splice(i, 1);
          continue;
        }
        const prog = 1 - w.life / w.maxLife;
        w.r = 14 + w.maxR * prog;
      }
      for (let i = ahState.popups.length - 1; i >= 0; i -= 1) {
        const pop = ahState.popups[i];
        pop.life -= dt;
        if (pop.life <= 0) {
          ahState.popups.splice(i, 1);
          continue;
        }
        pop.y -= 28 * dt;
      }

      // Replay keyframes from simulate_rally if active
      if (ahState.replay) {
        const rep = ahState.replay;
        rep.elapsedMs += dt * 1000;
        const kfs = rep.keyframes;
        const frac = clamp(rep.elapsedMs / rep.durationMs, 0, 1);
        const pos = frac * (kfs.length - 1);
        const idx = Math.min(kfs.length - 2, Math.floor(pos));
        const sub = pos - idx;
        const a = kfs[idx];
        const b = kfs[idx + 1] || a;
        const lerp = (u, v) => u + (v - u) * sub;
        ahState.puck.x = lerp(a.puck_x, b.puck_x);
        ahState.puck.y = lerp(a.puck_y, b.puck_y);
        ahState.human.x = lerp(a.human_x, b.human_x);
        ahState.human.y = lerp(a.human_y, b.human_y);
        ahState.bot.x = lerp(a.bot_x, b.bot_x);
        ahState.bot.y = lerp(a.bot_y, b.bot_y);
        ahState.trail.push({ x: ahState.puck.x, y: ahState.puck.y });
        if (ahState.trail.length > 16) ahState.trail.shift();
        if (frac >= 1) {
          ahState.replay = null;
          ahResetFaceoff(g);
        }
        return;
      }

      const room = host?.getRoom?.();
      if (!room?.is_player || room.status !== "active" || !g || g.finished || ahState.paused || ahState.syncingGoal) return;

      // Keyboard movement for human mallet
      const kbSpeed = 920;
      const kx = (ahState.keys.right ? 1 : 0) - (ahState.keys.left ? 1 : 0);
      const ky = (ahState.keys.down ? 1 : 0) - (ahState.keys.up ? 1 : 0);
      if (kx !== 0 || ky !== 0) {
        const len = Math.hypot(kx, ky) || 1;
        ahState.human.targetX = clamp(ahState.human.targetX + (kx / len) * kbSpeed * dt, AH_MALLET_R, AH_W - AH_MALLET_R);
        ahState.human.targetY = clamp(ahState.human.targetY + (ky / len) * kbSpeed * dt, AH_H * 0.5 + AH_MALLET_R, AH_H - AH_MALLET_R);
      }

      // Brief faceoff countdown
      if (ahState.faceoffPause > 0) {
        ahState.faceoffPause = Math.max(0, ahState.faceoffPause - dt);
        ahMoveMalletToward(ahState.human, ahState.human.targetX, ahState.human.targetY, 1650, dt, AH_H * 0.5 + AH_MALLET_R, AH_H - AH_MALLET_R);
        return;
      }

      const prof = g.bot_params || AH_DEFAULT_BOT_PROFILES[g.difficulty] || AH_DEFAULT_BOT_PROFILES.normal;
      const reactSec = Math.max(0.02, Number(prof.reaction_ms || 95) / 1000);
      const botMaxSpd = Number(prof.max_speed || 650);
      const botPred = Number(prof.prediction_accuracy || 0.78);
      const botAggr = Number(prof.aggression || 0.68);
      const botErr = Number(prof.error_px || 16);
      const botStrike = Number(prof.strike_boost || 1.05);

      const pwId = ahState.activePowerup?.id || "";
      const pwOwner = ahState.activePowerup?.owner || "";
      const maxSpeed = pwId === "hyper_puck" ? AH_HYPER_MAX_SPEED : AH_BASE_MAX_SPEED;
      const wallRest = pwId === "hyper_puck" ? 1.02 : AH_WALL_REST;
      const humanStrike = (pwId === "neon_boost" && pwOwner === "human") ? 1.30 : 1.0;
      const botStrikeScale = (pwId === "neon_boost" && pwOwner === "bot") ? botStrike * 1.30 : botStrike;

      // Update Bot AI target on reaction interval
      ahState.bot.reactAcc += dt;
      if (ahState.bot.reactAcc >= reactSec) {
        ahState.bot.reactAcc = 0;
        const p = ahState.puck;
        const jitter = (Math.random() - 0.5) * 2 * botErr;
        if (p.y < AH_H * 0.52 && (p.vy < 80 || p.y < 320)) {
          const leadT = 0.08 * botPred;
          ahState.bot.targetX = p.x + p.vx * leadT + jitter;
          ahState.bot.targetY = p.y > 95 ? (p.y + p.vy * leadT + 10 * botAggr) : Math.max(AH_MALLET_R + 18, p.y - 8);
        } else {
          const trackX = AH_W * 0.5 * (1 - botPred) + p.x * botPred + jitter;
          ahState.bot.targetX = clamp(trackX, 170, AH_W - 170);
          ahState.bot.targetY = 112;
        }
      }

      const substeps = 4;
      const sdt = dt / substeps;

      for (let s = 0; s < substeps; s += 1) {
        ahMoveMalletToward(ahState.human, ahState.human.targetX, ahState.human.targetY, 1750, sdt, AH_H * 0.5 + AH_MALLET_R, AH_H - AH_MALLET_R);
        ahMoveMalletToward(ahState.bot, ahState.bot.targetX, ahState.bot.targetY, botMaxSpd, sdt, AH_MALLET_R, AH_H * 0.5 - AH_MALLET_R);

        const p = ahState.puck;
        p.x += p.vx * sdt;
        p.y += p.vy * sdt;
        const fric = Math.pow(0.9985, sdt * 60);
        p.vx *= fric;
        p.vy *= fric;

        // Side walls
        if (p.x < AH_PUCK_R) {
          p.x = AH_PUCK_R;
          p.vx = Math.abs(p.vx) * wallRest;
          ahSpawnSparks(AH_PUCK_R, p.y, "#f5d896", 6, 150);
          audio.wall();
        } else if (p.x > AH_W - AH_PUCK_R) {
          p.x = AH_W - AH_PUCK_R;
          p.vx = -Math.abs(p.vx) * wallRest;
          ahSpawnSparks(AH_W - AH_PUCK_R, p.y, "#f5d896", 6, 150);
          audio.wall();
        }

        // Top goal / back wall (Bot goal -> Human scores!)
        const topNarrow = pwId === "frost_goal" && pwOwner === "bot";
        const [topGL, topGR] = ahGoalBounds(topNarrow);
        if (p.y < AH_PUCK_R) {
          if (p.x >= topGL + AH_PUCK_R * 0.35 && p.x <= topGR - AH_PUCK_R * 0.35) {
            ahReportGoal("human");
            return;
          }
          p.y = AH_PUCK_R;
          p.vy = Math.abs(p.vy) * wallRest;
          ahSpawnSparks(p.x, AH_PUCK_R, "#fb7185", 6, 150);
          audio.wall();
        }

        // Bottom goal / back wall (Human goal -> Bot scores!)
        const botNarrow = pwId === "frost_goal" && pwOwner === "human";
        const [botGL, botGR] = ahGoalBounds(botNarrow);
        if (p.y > AH_H - AH_PUCK_R) {
          if (p.x >= botGL + AH_PUCK_R * 0.35 && p.x <= botGR - AH_PUCK_R * 0.35) {
            ahReportGoal("bot");
            return;
          }
          p.y = AH_H - AH_PUCK_R;
          p.vy = -Math.abs(p.vy) * wallRest;
          ahSpawnSparks(p.x, AH_H - AH_PUCK_R, "#38bdf8", 6, 150);
          audio.wall();
        }

        // Mallet collisions
        if (ahResolveMalletHit(ahState.human, humanStrike, maxSpeed, true)) {
          ahState.rallyHits += 1;
          ahState.lastHitter = "human";
        }
        if (ahResolveMalletHit(ahState.bot, botStrikeScale, maxSpeed, false)) {
          ahState.rallyHits += 1;
          ahState.lastHitter = "bot";
        }

        // Midfield Starlight Power-Up pickup
        const fpw = ahState.fieldPowerup;
        if (fpw) {
          const dp = Math.hypot(p.x - fpw.x, p.y - fpw.y);
          if (dp <= AH_PUCK_R + (fpw.radius || AH_POWERUP_R)) {
            const pid = fpw.id;
            const owner = ahState.lastHitter || "human";
            const spec = g.powerups_catalog?.[pid] || AH_DEFAULT_POWERUPS[pid] || fpw;
            ahState.activePowerup = { id: pid, owner, name: spec.name, color: spec.color };
            ahState.pickedPowerupThisRally = pid;
            ahState.fieldPowerup = null;
            if (pid === "hyper_puck") {
              p.vx *= 1.32;
              p.vy *= 1.32;
            }
            ahSpawnWave(fpw.x, fpw.y, 120, spec.color || "#f5d896");
            ahSpawnSparks(fpw.x, fpw.y, spec.color || "#f5d896", 18, 240);
            ahSpawnPopup(fpw.x, fpw.y - 16, `✦ ${spec.name}!`, spec.color || "#f5d896");
            audio.powerup();
            flashFxBanner(`✦ ${owner === "human" ? "你" : getBotName()} 激活星能道具【${spec.name}】！`, 2000);
            renderKeys.air_hockey = "";
            render();
          }
        }

        let spd = Math.hypot(p.vx, p.vy);
        if (spd > maxSpeed) {
          const sc = maxSpeed / spd;
          p.vx *= sc;
          p.vy *= sc;
          spd = maxSpeed;
        } else if (ahState.rallyHits > 0 && spd < 45 && Math.abs(p.y - AH_H * 0.5) < 42) {
          p.vy += (p.y >= AH_H * 0.5 ? 1 : -1) * 120 * sdt;
          spd = Math.hypot(p.vx, p.vy);
        }
        if (spd > ahState.rallyMaxSpeed) {
          ahState.rallyMaxSpeed = spd;
        }
      }

      // Motion ribbon trail
      ahState.trail.push({ x: ahState.puck.x, y: ahState.puck.y });
      if (ahState.trail.length > 16) ahState.trail.shift();
    }

    function drawAirHockeyCanvas() {
      const refs = mountedRefs?.ah;
      if (!refs?.canvas) return;
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!g) return;

      const ctx = prepCanvas(refs.canvas, AH_W, AH_H);
      if (!ctx) return;

      const isLight = isLightTheme();
      const nowSec = performance.now() / 1000;

      ctx.save();
      if (ahState.shake > 0.3) {
        const sx = (Math.random() - 0.5) * ahState.shake;
        const sy = (Math.random() - 0.5) * ahState.shake;
        ctx.translate(sx, sy);
      }

      // 1. Ice Rink Surface
      const rinkGrad = ctx.createLinearGradient(0, 0, 0, AH_H);
      if (isLight) {
        rinkGrad.addColorStop(0, "#e6f0fb");
        rinkGrad.addColorStop(0.5, "#f4f8fd");
        rinkGrad.addColorStop(1, "#e5effa");
      } else {
        rinkGrad.addColorStop(0, "#0b1429");
        rinkGrad.addColorStop(0.5, "#070f21");
        rinkGrad.addColorStop(1, "#0a162d");
      }
      ctx.fillStyle = rinkGrad;
      ctx.fillRect(0, 0, AH_W, AH_H);

      // Faint Starlight constellation dots embedded under ice
      ahState.stars.forEach((st) => {
        const a = (isLight ? 0.14 : 0.22) + 0.15 * Math.sin(nowSec * 1.4 + st.phase);
        ctx.fillStyle = isLight ? `rgba(156, 113, 36, ${a.toFixed(2)})` : `rgba(247, 223, 166, ${a.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // 2. Rink Markings (Gold center, Rose Bot crease, Cyan Human crease)
      const goldLine = isLight ? "rgba(180, 128, 32, 0.52)" : "rgba(245, 216, 150, 0.44)";
      const cyanLine = isLight ? "rgba(2, 132, 199, 0.50)" : "rgba(56, 189, 248, 0.52)";
      const roseLine = isLight ? "rgba(225, 29, 72, 0.48)" : "rgba(251, 113, 133, 0.52)";

      // Center line & Observatory astrolabe ring
      ctx.strokeStyle = goldLine;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(14, AH_H * 0.5);
      ctx.lineTo(AH_W - 14, AH_H * 0.5);
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(AH_W * 0.5, AH_H * 0.5, 92, 0, Math.PI * 2);
      ctx.stroke();

      ctx.save();
      ctx.setLineDash([8, 8]);
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(AH_W * 0.5, AH_H * 0.5, 62, nowSec * 0.3, nowSec * 0.3 + Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      ctx.fillStyle = goldLine;
      ctx.beginPath();
      ctx.arc(AH_W * 0.5, AH_H * 0.5, 8, 0, Math.PI * 2);
      ctx.fill();

      // Faceoff circles
      [
        { x: 150, y: 250, c: roseLine },
        { x: 450, y: 250, c: roseLine },
        { x: 150, y: 650, c: cyanLine },
        { x: 450, y: 650, c: cyanLine },
      ].forEach((fc) => {
        ctx.strokeStyle = fc.c;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(fc.x, fc.y, 44, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = fc.c;
        ctx.beginPath();
        ctx.arc(fc.x, fc.y, 4, 0, Math.PI * 2);
        ctx.fill();
      });

      // Goal creases
      ctx.strokeStyle = roseLine;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(AH_W * 0.5, 0, 128, 0, Math.PI);
      ctx.stroke();

      ctx.strokeStyle = cyanLine;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(AH_W * 0.5, AH_H, 128, Math.PI, Math.PI * 2);
      ctx.stroke();

      // 3. Outer Neon Rink Walls & Recessed Goal Mouths
      const pwId = ahState.activePowerup?.id || "";
      const pwOwner = ahState.activePowerup?.owner || "";
      const topNarrow = pwId === "frost_goal" && pwOwner === "bot";
      const botNarrow = pwId === "frost_goal" && pwOwner === "human";
      const [topGL, topGR] = ahGoalBounds(topNarrow);
      const [botGL, botGR] = ahGoalBounds(botNarrow);

      // Goal mouth glows
      ctx.fillStyle = isLight ? "rgba(225, 29, 72, 0.16)" : "rgba(251, 113, 133, 0.24)";
      ctx.fillRect(topGL, 0, topGR - topGL, 14);
      ctx.fillStyle = isLight ? "rgba(2, 132, 199, 0.16)" : "rgba(56, 189, 248, 0.24)";
      ctx.fillRect(botGL, AH_H - 14, botGR - botGL, 14);

      // Rink rail segments
      ctx.strokeStyle = isLight ? "#9c7124" : "#f5d896";
      ctx.lineWidth = 8;
      ctx.lineCap = "round";
      ctx.beginPath();
      // Left wall + top-left wing
      ctx.moveTo(topGL, 4);
      ctx.lineTo(6, 4);
      ctx.lineTo(6, AH_H - 4);
      ctx.lineTo(botGL, AH_H - 4);
      // Right wall + top-right & bottom-right wings
      ctx.moveTo(topGR, 4);
      ctx.lineTo(AH_W - 6, 4);
      ctx.lineTo(AH_W - 6, AH_H - 4);
      ctx.lineTo(botGR, AH_H - 4);
      ctx.stroke();

      // Frost crystal barrier overlays when frost_goal active
      if (topNarrow) {
        ctx.fillStyle = "#7dd3fc";
        ctx.fillRect(200, 0, topGL - 200, 14);
        ctx.fillRect(topGR, 0, 400 - topGR, 14);
      }
      if (botNarrow) {
        ctx.fillStyle = "#7dd3fc";
        ctx.fillRect(200, AH_H - 14, botGL - 200, 14);
        ctx.fillRect(botGR, AH_H - 14, 400 - botGR, 14);
      }

      // Goal posts
      [[topGL, 6, "#fb7185"], [topGR, 6, "#fb7185"], [botGL, AH_H - 6, "#38bdf8"], [botGR, AH_H - 6, "#38bdf8"]].forEach(([gx, gy, col]) => {
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.arc(gx, gy, 7, 0, Math.PI * 2);
        ctx.fill();
      });

      // 4. Midfield Power-up Orb
      if (ahState.fieldPowerup) {
        const fpw = ahState.fieldPowerup;
        const r = fpw.radius || AH_POWERUP_R;
        const pulse = 1 + 0.1 * Math.sin(nowSec * 6);
        ctx.save();
        ctx.translate(fpw.x, fpw.y);
        ctx.strokeStyle = fpw.color || "#38bdf8";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(0, 0, r * pulse * 1.25, nowSec * 2, nowSec * 2 + Math.PI * 1.5);
        ctx.stroke();

        const gOrb = ctx.createRadialGradient(-5, -5, 2, 0, 0, r);
        gOrb.addColorStop(0, "#ffffff");
        gOrb.addColorStop(0.5, fpw.color || "#38bdf8");
        gOrb.addColorStop(1, "rgba(15, 23, 42, 0.7)");
        ctx.fillStyle = gOrb;
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = isLight ? "#0f172a" : "#ffffff";
        ctx.font = "900 11px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const icon = fpw.id === "frost_goal" ? "❄" : (fpw.id === "hyper_puck" ? "🔥" : "⚡");
        ctx.fillText(icon, 0, 1);
        ctx.restore();
      }

      // 5. Expanding Shockwaves
      for (let i = 0; i < ahState.waves.length; i += 1) {
        const w = ahState.waves[i];
        const a = clamp(w.life / w.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = a * 0.75;
        ctx.strokeStyle = w.color;
        ctx.lineWidth = 4 * a + 1;
        ctx.beginPath();
        ctx.arc(w.x, w.y, w.r, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // 6. Neon Puck Ribbon Trail
      const isHyper = pwId === "hyper_puck";
      const trailLen = ahState.trail.length;
      for (let i = 1; i < trailLen; i += 1) {
        const pt = ahState.trail[i];
        const frac = i / trailLen;
        ctx.save();
        ctx.globalAlpha = frac * 0.42;
        ctx.fillStyle = isHyper ? "#f43f5e" : "#facc15";
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, AH_PUCK_R * frac * 0.86, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // 7. Puck Disc
      const p = ahState.puck;
      ctx.save();
      ctx.beginPath();
      ctx.arc(p.x, p.y, AH_PUCK_R + 5, 0, Math.PI * 2);
      ctx.fillStyle = isHyper ? "rgba(244, 63, 94, 0.28)" : "rgba(250, 204, 21, 0.24)";
      ctx.fill();

      const pGrad = ctx.createRadialGradient(p.x - 6, p.y - 6, 3, p.x, p.y, AH_PUCK_R);
      pGrad.addColorStop(0, "#ffffff");
      pGrad.addColorStop(0.45, isHyper ? "#fb7185" : "#fde047");
      pGrad.addColorStop(1, isHyper ? "#9f1239" : "#b45309");
      ctx.fillStyle = pGrad;
      ctx.beginPath();
      ctx.arc(p.x, p.y, AH_PUCK_R, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.restore();

      // 8. Mallets (Bot Top = Rose, Human Bottom = Cyan)
      const drawMallet = (m, mainCol, hiCol, deepCol, boosted) => {
        ctx.save();
        if (boosted) {
          ctx.strokeStyle = "#facc15";
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.arc(m.x, m.y, AH_MALLET_R + 7 + 3 * Math.sin(nowSec * 12), 0, Math.PI * 2);
          ctx.stroke();
        }
        // Outer glow
        ctx.fillStyle = isLight ? "rgba(15, 23, 42, 0.12)" : "rgba(0, 0, 0, 0.42)";
        ctx.beginPath();
        ctx.arc(m.x, m.y + 4, AH_MALLET_R + 2, 0, Math.PI * 2);
        ctx.fill();

        const gM = ctx.createRadialGradient(m.x - 10, m.y - 10, 4, m.x, m.y, AH_MALLET_R);
        gM.addColorStop(0, hiCol);
        gM.addColorStop(0.62, mainCol);
        gM.addColorStop(1, deepCol);
        ctx.fillStyle = gM;
        ctx.beginPath();
        ctx.arc(m.x, m.y, AH_MALLET_R, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2.5;
        ctx.stroke();

        // Inner handle knob
        ctx.fillStyle = deepCol;
        ctx.beginPath();
        ctx.arc(m.x, m.y, AH_MALLET_R * 0.46, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = hiCol;
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.restore();
      };

      drawMallet(ahState.bot, "#f43f5e", "#fecdd3", "#881337", pwId === "neon_boost" && pwOwner === "bot");
      drawMallet(ahState.human, "#38bdf8", "#e0f2fe", "#0c4a6e", pwId === "neon_boost" && pwOwner === "human");

      // 9. Collision Sparks & Popups
      for (let i = 0; i < ahState.particles.length; i += 1) {
        const sp = ahState.particles[i];
        ctx.save();
        ctx.globalAlpha = clamp(sp.life / sp.maxLife, 0, 1);
        ctx.fillStyle = sp.color;
        ctx.beginPath();
        ctx.arc(sp.x, sp.y, sp.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
      for (let i = 0; i < ahState.popups.length; i += 1) {
        const pop = ahState.popups[i];
        ctx.save();
        ctx.globalAlpha = clamp(pop.life / pop.maxLife, 0, 1);
        ctx.font = "900 24px sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = pop.color;
        ctx.fillText(pop.text, pop.x, pop.y);
        ctx.restore();
      }

      // Faceoff / Pause overlay cues
      if (ahState.paused && !g.finished) {
        ctx.fillStyle = isLight ? "rgba(255, 252, 245, 0.72)" : "rgba(5, 9, 22, 0.70)";
        ctx.fillRect(0, 0, AH_W, AH_H);
        ctx.fillStyle = isLight ? "#8c5e12" : "#f7dfa6";
        ctx.font = "900 32px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("冰台已暂停", AH_W * 0.5, AH_H * 0.5);
      } else if (ahState.faceoffPause > 0 && !g.finished && !ahState.replay && room?.status === "active") {
        ctx.fillStyle = isLight ? "#0284c7" : "#f7dfa6";
        ctx.font = "800 18px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(ahState.serveTo === "human" ? "✦ 滑动击球器发球进攻！" : `${getBotName()} 准备发球…`, AH_W * 0.5, AH_H * 0.5 - 114);
      }

      ctx.restore();
    }

    function ahEnsureLoop() {
      if (ahState.rafId) return;
      ahState.lastTs = performance.now();
      const tick = (now) => {
        ahState.rafId = 0;
        const room = host?.getRoom?.();
        if (!room || room.game_type !== "air_hockey" || activeMountedGame !== "air_hockey") return;
        const g = room.game;
        if (!g) return;
        const dt = Math.min(0.025, Math.max(0.001, (now - ahState.lastTs) / 1000));
        ahState.lastTs = now;

        ahStepPhysics(dt, g);
        drawAirHockeyCanvas();

        const hasFx = ahState.particles.length > 0 || ahState.waves.length > 0 || ahState.popups.length > 0 || Boolean(ahState.replay);
        if ((room.status === "active" && !g.finished) || hasFx) {
          ahState.rafId = window.requestAnimationFrame(tick);
        }
      };
      ahState.rafId = window.requestAnimationFrame(tick);
    }

    function handleAirHockeyKey(event, isDown) {
      const code = event.code;
      const key = event.key;
      if (code === "ArrowLeft" || key === "a" || key === "A") {
        event.preventDefault();
        ahState.keys.left = isDown;
      } else if (code === "ArrowRight" || key === "d" || key === "D") {
        event.preventDefault();
        ahState.keys.right = isDown;
      } else if (code === "ArrowUp" || key === "w" || key === "W") {
        event.preventDefault();
        ahState.keys.up = isDown;
      } else if (code === "ArrowDown" || key === "s" || key === "S") {
        event.preventDefault();
        ahState.keys.down = isDown;
      } else if (isDown && (key === "p" || key === "P")) {
        event.preventDefault();
        ahState.paused = !ahState.paused;
        renderKeys.air_hockey = "";
        render();
      }
    }

    function ahUpdatePointerTarget(canvas, event) {
      const pt = canvasPoint(canvas, event, AH_W, AH_H);
      if (!pt) return;
      ahState.human.targetX = clamp(pt.x, AH_MALLET_R, AH_W - AH_MALLET_R);
      ahState.human.targetY = clamp(pt.y, AH_H * 0.5 + AH_MALLET_R, AH_H - AH_MALLET_R);
    }

    function mountAirHockeyBody(refs) {
      const statusBar = el("div", "v20a1-status-bar");
      const statusText = el("span", "v20a1-status-text");
      const statusActions = el("div", "v20a1-status-actions");
      const pauseBtn = el("button", "v20a1-btn is-sm", "⏸ 暂停");
      pauseBtn.type = "button";
      const resignBtn = makeResignButton("air_hockey");
      statusActions.append(pauseBtn, resignBtn);
      statusBar.append(statusText, statusActions);

      // Scoreboard to Target Goals
      const scoreboard = el("div", "v20a1-ah-scoreboard");
      const humanSide = el("div", "v20a1-ah-side is-human");
      const humanName = el("div", "v20a1-ah-name", "✦ 你（青穹击球手）");
      const humanScore = el("div", "v20a1-ah-score-num is-human", "0");
      const humanPips = el("div", "v20a1-ah-pips");
      humanSide.append(humanName, humanScore, humanPips);

      const centerCol = el("div", "v20a1-ah-center");
      centerCol.append(el("div", "v20a1-ah-vs", "VS"));
      const targetLbl = el("div", "v20a1-ah-target", "7 球决胜");
      centerCol.appendChild(targetLbl);

      const botSide = el("div", "v20a1-ah-side is-bot");
      const botName = el("div", "v20a1-ah-name", "星穹对手");
      const botScore = el("div", "v20a1-ah-score-num is-bot", "0");
      const botPips = el("div", "v20a1-ah-pips");
      botSide.append(botName, botScore, botPips);
      scoreboard.append(humanSide, centerCol, botSide);

      const arena = el("div", "v20a1-ah-arena");
      const rinkWrap = el("div", "v20a1-ah-rink-wrap");
      const canvas = el("canvas", "v20a1-ah-canvas");
      const controls = el("div", "v20a1-ah-controls");
      const simBtn = el("button", "v20a1-btn is-gold", "⚡ 快速模拟一球");
      simBtn.type = "button";
      const centerBtn = el("button", "v20a1-btn is-sm", "回中防守");
      centerBtn.type = "button";
      controls.append(simBtn, centerBtn);
      rinkWrap.append(canvas, controls);

      const sidebar = el("div", "v20a1-ah-sidebar");
      const telemetryPanel = el("div", "v20a1-panel");
      telemetryPanel.appendChild(el("div", "v20a1-panel-title", "星穹冰台遥测"));
      const telemetryGrid = el("div", "v20a1-stat-grid");
      telemetryPanel.appendChild(telemetryGrid);

      const pwPanel = el("div", "v20a1-panel");
      pwPanel.appendChild(el("div", "v20a1-panel-title", "中场星能道具"));
      const pwList = el("div", "v20a1-pw-list");
      pwPanel.appendChild(pwList);

      sidebar.append(telemetryPanel, pwPanel);
      arena.append(rinkWrap, sidebar);

      refs.activeWrap.append(statusBar, scoreboard, arena);
      refs.ah = {
        statusText,
        pauseBtn,
        resignBtn,
        humanScore,
        humanPips,
        targetLbl,
        botName,
        botScore,
        botPips,
        canvas,
        simBtn,
        centerBtn,
        telemetryGrid,
        pwList,
      };

      canvas.addEventListener("pointerdown", (event) => {
        event.preventDefault();
        ahState.pointerActive = true;
        try {
          canvas.setPointerCapture(event.pointerId);
        } catch (_err) {}
        ahUpdatePointerTarget(canvas, event);
      });
      canvas.addEventListener("pointermove", (event) => {
        if (event.pointerType === "mouse" || ahState.pointerActive) {
          ahUpdatePointerTarget(canvas, event);
        }
      });
      canvas.addEventListener("pointerup", () => {
        ahState.pointerActive = false;
      });

      pauseBtn.addEventListener("click", () => {
        ahState.paused = !ahState.paused;
        renderKeys.air_hockey = "";
        render();
      });

      centerBtn.addEventListener("click", () => {
        ahState.human.targetX = AH_W * 0.5;
        ahState.human.targetY = AH_H - 120;
      });

      simBtn.addEventListener("click", () => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || busy || ahState.syncingGoal) return;
        const aimNorm = Number(clamp(ahState.human.x / AH_W, 0.1, 0.9).toFixed(3));
        sendV20Action({ action: "simulate_rally", power: 1.05, aim_x: aimNorm }, "模拟回合失败").then((data) => {
          const res = data?.result || data;
          const kfs = res?.keyframes || host?.getRoom?.()?.game?.last_fx?.keyframes;
          if (Array.isArray(kfs) && kfs.length >= 2) {
            ahState.replay = { keyframes: kfs, elapsedMs: 0, durationMs: 580 };
            ahEnsureLoop();
          }
          const scorer = res?.goal?.scorer || host?.getRoom?.()?.game?.last_fx?.goal?.scorer;
          if (scorer) {
            audio.goal(scorer === "human");
            ahSpawnWave(AH_W * 0.5, scorer === "human" ? 28 : AH_H - 28, 220, scorer === "human" ? "#38bdf8" : "#fb7185");
          }
        });
      });
    }

    function renderAirHockey(refs, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "waiting";
      refs.setupWrap.hidden = !inLobby;
      refs.activeWrap.hidden = inLobby;
      refs.historyBox.hidden = inLobby;

      if (inLobby) {
        if (ahState.rafId) {
          window.cancelAnimationFrame(ahState.rafId);
          ahState.rafId = 0;
        }
        const sig = `lobby:${setupOpts.air_hockey.target_goals}:${room.is_player}:${room.player_confirmed}:${busy}`;
        if (renderKeys.air_hockey === sig) return;
        renderKeys.air_hockey = sig;

        setPills(refs.pillsEl, [
          { text: "60fps 物理冰台", cls: "is-cyan" },
          { text: `难度 ${difficultyLabel(room.difficulty)}`, cls: "is-gold" },
        ]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        refs.setupWrap.appendChild(el("p", "v20a1-setup-desc", GAME_META.air_hockey.desc));

        const grp = el("div", "v20a1-setup-group");
        grp.appendChild(el("div", "v20a1-setup-label", "决胜球数"));
        const row = el("div", "v20a1-chip-row");
        [5, 7, 11].forEach((n) => {
          const b = el("button", `v20a1-btn is-sm${setupOpts.air_hockey.target_goals === n ? " is-active" : ""}`, `${n} 球决胜`);
          b.type = "button";
          b.addEventListener("click", () => {
            setupOpts.air_hockey.target_goals = n;
            renderKeys.air_hockey = "";
            render();
          });
          row.appendChild(b);
        });
        grp.appendChild(row);
        refs.setupWrap.appendChild(grp);
        refs.setupWrap.appendChild(renderSetupFooter(room, "air_hockey", "✦ 踏上霓虹冰台"));
        return;
      }

      const rKey = `${room.room_id || ""}:${g.seed || 0}`;
      const sSig = `${rKey}:${g.human_goals || 0}:${g.bot_goals || 0}:${g.rally_count || 0}:${g.finished ? 1 : 0}`;
      if (ahState.roomKey !== rKey) {
        ahState.roomKey = rKey;
        ahState.seqSig = "";
        ahState.paused = false;
        ahState.syncingGoal = false;
        ahState.replay = null;
      }
      if (ahState.seqSig !== sSig) {
        ahState.seqSig = sSig;
        if (!ahState.replay) {
          ahResetFaceoff(g);
        }
      }

      const uiSig = `${sSig}:${g.seq || 0}:${ahState.paused ? 1 : 0}:${busy ? 1 : 0}:${room.is_player ? 1 : 0}`;
      if (renderKeys.air_hockey !== uiSig) {
        renderKeys.air_hockey = uiSig;
        const target = Number(g.target_goals || 7);
        const hGoals = Number(g.human_goals || 0);
        const bGoals = Number(g.bot_goals || 0);

        setPills(refs.pillsEl, [
          { text: `${target} 球决胜`, cls: "is-cyan" },
          { text: `难度 ${difficultyLabel(g.difficulty)}`, cls: "is-gold" },
          { text: g.finished ? "已完赛" : `比分 ${hGoals}:${bGoals}`, cls: g.finished ? "is-rose" : "is-emerald" },
        ]);

        const ar = refs.ah;
        ar.statusText.textContent = g.status_text || g.summary || "";
        ar.pauseBtn.textContent = ahState.paused ? "▶ 继续" : "⏸ 暂停";
        ar.pauseBtn.disabled = g.finished || !room.is_player;
        ar.resignBtn.disabled = g.finished || !room.is_player || busy;
        ar.simBtn.disabled = g.finished || !room.is_player || busy || ahState.syncingGoal;
        ar.centerBtn.disabled = g.finished || !room.is_player;

        ar.humanScore.textContent = String(hGoals);
        ar.botScore.textContent = String(bGoals);
        ar.botName.textContent = `${getBotName()} ✦`;
        ar.targetLbl.textContent = `${target} 球决胜`;

        ar.humanPips.replaceChildren();
        ar.botPips.replaceChildren();
        for (let i = 0; i < target; i += 1) {
          ar.humanPips.appendChild(el("span", `v20a1-ah-pip${i < hGoals ? " is-human-lit" : ""}`));
          ar.botPips.appendChild(el("span", `v20a1-ah-pip${i < bGoals ? " is-bot-lit" : ""}`));
        }

        fillStatGrid(ar.telemetryGrid, [
          { label: "最高球速", val: `${Math.round(Number(g.max_shot_speed || 0))}`, cls: "is-gold" },
          { label: "最长回合", val: `${Number(g.rally_record || 0)} 拍`, cls: "is-cyan" },
          { label: "总击球数", val: String(Number(g.total_rally_hits || 0)) },
          { label: "触发星核", val: String(Number(g.powerups_triggered || 0)), cls: "is-emerald" },
        ]);

        ar.pwList.replaceChildren();
        const catalog = g.powerups_catalog || AH_DEFAULT_POWERUPS;
        Object.keys(catalog).forEach((pid) => {
          const spec = catalog[pid];
          const isActive = (ahState.activePowerup?.id || g.active_powerup?.id) === pid;
          const card = el("div", `v20a1-pw-item${isActive ? " is-active-pw" : ""}`);
          card.append(
            el("span", `v20a1-pw-name is-${pid}`, `${spec.name}${isActive ? " · 生效中" : ""}`),
            el("span", "v20a1-pw-desc", spec.desc || ""),
          );
          ar.pwList.appendChild(card);
        });

        renderFinishBar(refs, room, g, [
          { text: `最终比分 ${hGoals}:${bGoals}`, cls: "is-gold" },
          { text: `最高球速 ${Math.round(Number(g.max_shot_speed || 0))} px/s`, cls: "is-cyan" },
          { text: `最长回合 ${Number(g.rally_record || 0)} 拍`, cls: "is-emerald" },
        ]);
        renderEventsList(refs.historyList, g.events, "拖动青色击球器即可开球！");
        maybeCelebrate(room, g);
      }

      drawAirHockeyCanvas();
      if (room.status === "active" && !g.finished) {
        ahEnsureLoop();
      }
    }

    /* ========================================================================
       GAME 3: BUBBLE BOBBLE (星晶泡泡龙对决) — Hex Crystal Shooter & Avalanche
       ======================================================================== */

    function bbColorMeta(g, colorId) {
      const m = g?.colors_meta?.[colorId] || BB_DEFAULT_COLORS[colorId] || BB_DEFAULT_COLORS.sapphire;
      const def = BB_DEFAULT_COLORS[colorId] || BB_DEFAULT_COLORS.sapphire;
      return {
        id: colorId,
        name: m.name || def.name,
        fill: m.fill || def.fill,
        glow: m.glow || def.glow,
        deep: def.deep,
      };
    }

    function bbSpawnShatter(x, y, colorMeta, count = 11) {
      bbState.rings.push({
        x,
        y,
        r: 8,
        maxR: BB_R * 2.0,
        color: colorMeta.glow,
        life: 0.36,
        maxLife: 0.36,
      });
      for (let i = 0; i < count; i += 1) {
        const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.45;
        const spd = 95 + Math.random() * 190;
        bbState.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 40,
          size: 3 + Math.random() * 4,
          rot: Math.random() * Math.PI,
          vrot: (Math.random() - 0.5) * 10,
          color: i % 2 === 0 ? colorMeta.glow : colorMeta.fill,
          life: 0.45 + Math.random() * 0.28,
          maxLife: 0.73,
        });
      }
    }

    function bbSpawnPopup(x, y, text, color) {
      bbState.popups.push({
        x: clamp(x, 66, BB_CW - 66),
        y,
        text,
        color,
        life: 1.05,
        maxLife: 1.05,
      });
    }

    function bbApplyShotEffects(g, shotRes) {
      if (!shotRes) return;
      const popped = Array.isArray(shotRes.popped_cells) ? shotRes.popped_cells : [];
      const dropped = Array.isArray(shotRes.dropped_cells) ? shotRes.dropped_cells : [];

      if (popped.length > 0) {
        audio.pop(popped.length);
        let sumX = 0;
        let sumY = 0;
        popped.forEach((cell) => {
          const meta = bbColorMeta(g, cell.color);
          const pt = Number.isFinite(cell.x) ? { x: cell.x, y: cell.y } : bbCellCenter(cell.row, cell.col);
          sumX += pt.x;
          sumY += pt.y;
          bbSpawnShatter(pt.x, pt.y, meta, 10);
        });
        const cx = sumX / popped.length;
        const cy = sumY / popped.length;
        const bankTag = Number(shotRes.bounces || 0) > 0 ? "★ 反弹爆破 " : "✦ 爆破 ";
        bbSpawnPopup(cx, cy - 10, `${bankTag}×${popped.length}`, "#fef08a");
      } else {
        audio.lock();
      }

      if (dropped.length > 0) {
        audio.clear(Math.min(4, dropped.length));
        dropped.forEach((cell) => {
          const pt = Number.isFinite(cell.x) ? { x: cell.x, y: cell.y } : bbCellCenter(cell.row, cell.col);
          bbState.fallingOrbs.push({
            x: pt.x,
            y: pt.y,
            vx: (Math.random() - 0.5) * 140,
            vy: -70 - Math.random() * 90,
            color: cell.color,
            life: 1.15,
            maxLife: 1.15,
          });
        });
        bbSpawnPopup(BB_CW * 0.5, 250, `❄ 悬空雪崩坠落 ×${dropped.length}!`, "#7dd3fc");
      }

      if (Number(shotRes.garbage_sent || 0) > 0) {
        flashFxBanner(`⚡ 星晶连爆！向对手发送 ${shotRes.garbage_sent} 颗压力泡！`, 2000);
      } else if (Number(shotRes.garbage_received || 0) > 0) {
        flashFxBanner(`⚠ 承受 ${shotRes.garbage_received} 颗压力泡压境！`, 1800);
      }
    }

    function bbShoot(angleDeg) {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human") return;
      if (busy || bbState.flight) return;

      const h = g.human || {};
      const ang = Number(clamp(angleDeg, BB_MIN_ANG, BB_MAX_ANG).toFixed(2));
      const preview = bbTracePreview(h.grid, ang);

      // Snapshot pre-shot grid so flight renders cleanly before board swaps to post-shot grid
      bbState.displayGrid = Array.isArray(h.grid) ? h.grid.map((row) => row.slice()) : null;
      const waypoints = preview.trajectory && preview.trajectory.length >= 2
        ? preview.trajectory
        : [{ x: BB_SHOOTER_X, y: BB_SHOOTER_Y }, { x: BB_SHOOTER_X, y: BB_R }];

      bbState.flight = {
        waypoints,
        segIdx: 0,
        segProg: 0,
        x: waypoints[0].x,
        y: waypoints[0].y,
        color: h.current_color || "sapphire",
        speed: 1480,
        arrived: false,
        serverDone: false,
        resolvedShot: null,
      };
      audio.tick(480);
      bbEnsureLoop();

      sendV20Action({ action: "shoot", angle_deg: ang }, "发射星晶失败", { allowConcurrent: true, skipRender: true })
        .then((data) => {
          const res = data?.result || data;
          const latestGame = host?.getRoom?.()?.game;
          let humanShot = null;
          if (res && res.action === "shoot" && res.actor === "human") {
            humanShot = res;
          } else if (latestGame?.last_fx?.type === "shot" && latestGame.last_fx.actor === "human") {
            humanShot = latestGame.last_fx;
          } else if (Array.isArray(latestGame?.events)) {
            for (let i = latestGame.events.length - 1; i >= 0; i -= 1) {
              const ev = latestGame.events[i];
              if (ev.kind === "shoot" && ev.actor === "human") {
                humanShot = ev;
                break;
              }
            }
          }
          if (bbState.flight) {
            bbState.flight.serverDone = true;
            bbState.flight.resolvedShot = humanShot;
            if (bbState.flight.arrived) {
              bbFinishFlight(latestGame || g);
            }
          } else {
            bbState.displayGrid = null;
            renderKeys.bubble_bobble = "";
            render();
          }
        })
        .catch(() => {
          bbState.flight = null;
          bbState.displayGrid = null;
          renderKeys.bubble_bobble = "";
          render();
        });
    }

    function bbFinishFlight(g) {
      const shot = bbState.flight?.resolvedShot || null;
      bbState.flight = null;
      bbState.displayGrid = null;
      if (shot) {
        bbApplyShotEffects(g, shot);
      }
      renderKeys.bubble_bobble = "";
      render();
    }

    function bbSwapOrb() {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human") return;
      if (busy || bbState.flight) return;
      audio.tick(640);
      sendV20Action({ action: "swap_bubble" }, "交换星晶失败");
    }

    function handleBubbleKeyDown(event, g) {
      const code = event.code;
      const key = event.key;
      if (code === "ArrowLeft" || key === "a" || key === "A") {
        event.preventDefault();
        bbState.aimDeg = clamp(bbState.aimDeg + 3.5, BB_MIN_ANG, BB_MAX_ANG);
        bbEnsureLoop();
      } else if (code === "ArrowRight" || key === "d" || key === "D") {
        event.preventDefault();
        bbState.aimDeg = clamp(bbState.aimDeg - 3.5, BB_MIN_ANG, BB_MAX_ANG);
        bbEnsureLoop();
      } else if (code === "ArrowUp" || code === "Enter") {
        event.preventDefault();
        if (!event.repeat) bbShoot(bbState.aimDeg);
      } else if (code === "Space" || key === "s" || key === "S" || key === "c" || key === "C") {
        event.preventDefault();
        if (!event.repeat && !g.finished) bbSwapOrb();
      }
    }

    function bbAngleFromCanvasPoint(pt) {
      const dx = pt.x - BB_SHOOTER_X;
      const dy = BB_SHOOTER_Y - pt.y;
      const safeDy = Math.max(14, dy);
      const deg = (Math.atan2(safeDy, dx) * 180) / Math.PI;
      return clamp(deg, BB_MIN_ANG, BB_MAX_ANG);
    }

    function bbIsSwapPedestalHit(pt) {
      const sx = 68;
      const sy = BB_SHOOTER_Y + 12;
      return Math.hypot(pt.x - sx, pt.y - sy) <= 30;
    }

    function bbStep(dt, g) {
      // Advance flying crystal orb
      if (bbState.flight && !bbState.flight.arrived) {
        const fl = bbState.flight;
        let remain = fl.speed * dt;
        while (remain > 0 && fl.segIdx < fl.waypoints.length - 1) {
          const p0 = fl.waypoints[fl.segIdx];
          const p1 = fl.waypoints[fl.segIdx + 1];
          const segLen = Math.hypot(p1.x - p0.x, p1.y - p0.y) || 0.001;
          const distLeft = segLen * (1 - fl.segProg);
          if (remain >= distLeft) {
            remain -= distLeft;
            fl.segIdx += 1;
            fl.segProg = 0;
            fl.x = p1.x;
            fl.y = p1.y;
            if (fl.segIdx < fl.waypoints.length - 1) {
              audio.wall();
              bbSpawnShatter(p1.x, p1.y, bbColorMeta(g, fl.color), 5);
            }
          } else {
            fl.segProg += remain / segLen;
            fl.x = p0.x + (p1.x - p0.x) * fl.segProg;
            fl.y = p0.y + (p1.y - p0.y) * fl.segProg;
            remain = 0;
          }
        }
        if (fl.segIdx >= fl.waypoints.length - 1) {
          fl.arrived = true;
          if (fl.serverDone) {
            bbFinishFlight(g);
          }
        }
      }

      // Shatter particles
      for (let i = bbState.particles.length - 1; i >= 0; i -= 1) {
        const p = bbState.particles[i];
        p.life -= dt;
        if (p.life <= 0) {
          bbState.particles.splice(i, 1);
          continue;
        }
        p.vy += 380 * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.rot += p.vrot * dt;
      }

      // Avalanche falling orbs
      for (let i = bbState.fallingOrbs.length - 1; i >= 0; i -= 1) {
        const fo = bbState.fallingOrbs[i];
        fo.life -= dt;
        if (fo.life <= 0 || fo.y > BB_CH + 40) {
          bbState.fallingOrbs.splice(i, 1);
          continue;
        }
        fo.vy += 780 * dt;
        fo.x += fo.vx * dt;
        fo.y += fo.vy * dt;
      }

      // Rings & popups
      for (let i = bbState.rings.length - 1; i >= 0; i -= 1) {
        const r = bbState.rings[i];
        r.life -= dt;
        if (r.life <= 0) {
          bbState.rings.splice(i, 1);
          continue;
        }
        r.r = 8 + r.maxR * (1 - r.life / r.maxLife);
      }
      for (let i = bbState.popups.length - 1; i >= 0; i -= 1) {
        const pop = bbState.popups[i];
        pop.life -= dt;
        if (pop.life <= 0) {
          bbState.popups.splice(i, 1);
          continue;
        }
        pop.y -= 34 * dt;
      }
      if (bbState.botTrail) {
        bbState.botTrail.life -= dt;
        if (bbState.botTrail.life <= 0) bbState.botTrail = null;
      }
    }

    function drawCrystalOrb(ctx, x, y, r, colorMeta, opts = {}) {
      ctx.save();
      if (opts.alpha !== undefined) ctx.globalAlpha = opts.alpha;
      const grad = ctx.createRadialGradient(x - r * 0.32, y - r * 0.34, r * 0.1, x, y, r);
      grad.addColorStop(0, colorMeta.glow);
      grad.addColorStop(0.54, colorMeta.fill);
      grad.addColorStop(1, colorMeta.deep);

      ctx.beginPath();
      ctx.arc(x, y, r - 0.8, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();

      // Faceted hexagonal starlight core
      ctx.strokeStyle = "rgba(255, 255, 255, 0.35)";
      ctx.lineWidth = Math.max(0.8, r * 0.06);
      ctx.beginPath();
      for (let i = 0; i < 6; i += 1) {
        const ang = (Math.PI / 3) * i - Math.PI / 6;
        const px = x + Math.cos(ang) * r * 0.56;
        const py = y + Math.sin(ang) * r * 0.56;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.stroke();

      // Specular crystal highlight dot
      ctx.fillStyle = "rgba(255, 255, 255, 0.72)";
      ctx.beginPath();
      ctx.ellipse(x - r * 0.32, y - r * 0.34, r * 0.24, r * 0.14, -0.6, 0, Math.PI * 2);
      ctx.fill();

      // Crisp outer rim
      ctx.strokeStyle = "rgba(255, 255, 255, 0.42)";
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.arc(x, y, r - 0.8, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    function drawBubbleMainCanvas() {
      const refs = mountedRefs?.bb;
      if (!refs?.canvas) return;
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!g) return;

      const ctx = prepCanvas(refs.canvas, BB_CW, BB_CH);
      if (!ctx) return;

      const isLight = isLightTheme();
      const nowSec = performance.now() / 1000;
      const h = g.human || {};
      const grid = bbState.displayGrid || h.grid || [];

      // 1. Background
      const bg = ctx.createLinearGradient(0, 0, 0, BB_CH);
      if (isLight) {
        bg.addColorStop(0, "#edf3fb");
        bg.addColorStop(0.75, "#e2ecf7");
        bg.addColorStop(1, "#d5e2f2");
      } else {
        bg.addColorStop(0, "#080f24");
        bg.addColorStop(0.7, "#050918");
        bg.addColorStop(1, "#0a1026");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, BB_CW, BB_CH);

      bbState.stars.forEach((st) => {
        const a = (isLight ? 0.14 : 0.22) + 0.18 * Math.sin(nowSec * 1.6 + st.phase);
        ctx.fillStyle = isLight ? `rgba(156, 113, 36, ${a.toFixed(2)})` : `rgba(247, 223, 166, ${a.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // Side reflection mirrors (brass rails)
      ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.55)" : "rgba(212, 174, 100, 0.55)";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(1.5, 0);
      ctx.lineTo(1.5, BB_CH);
      ctx.moveTo(BB_CW - 1.5, 0);
      ctx.lineTo(BB_CW - 1.5, BB_CH);
      ctx.stroke();

      // 2. Danger / Pressure Row Threshold Line
      const dangerY = BB_R + (BB_ROWS - 0.45) * BB_ROW_STEP;
      const highDanger = Number(h.max_occupied_row ?? -1) >= 8 || Number(h.pending_garbage || 0) > 0;
      const dangerPulse = highDanger ? (0.55 + 0.42 * Math.sin(nowSec * 8)) : 0.35;

      if (highDanger) {
        ctx.fillStyle = `rgba(244, 63, 94, ${(0.07 + 0.06 * Math.sin(nowSec * 8)).toFixed(3)})`;
        ctx.fillRect(3, dangerY - BB_ROW_STEP * 1.4, BB_CW - 6, BB_ROW_STEP * 1.4);
      }
      ctx.save();
      ctx.setLineDash([8, 6]);
      ctx.strokeStyle = highDanger
        ? `rgba(244, 63, 94, ${dangerPulse.toFixed(2)})`
        : (isLight ? "rgba(156, 113, 36, 0.42)" : "rgba(207, 169, 98, 0.38)");
      ctx.lineWidth = highDanger ? 2.4 : 1.4;
      ctx.beginPath();
      ctx.moveTo(4, dangerY);
      ctx.lineTo(BB_CW - 4, dangerY);
      ctx.stroke();
      ctx.restore();

      ctx.font = "800 10px sans-serif";
      ctx.textAlign = "right";
      ctx.fillStyle = highDanger ? "#f43f5e" : (isLight ? "#8c5e12" : "rgba(245, 216, 150, 0.65)");
      ctx.fillText(
        Number(h.pending_garbage || 0) > 0 ? `⚠ 待压境压力泡 ×${h.pending_garbage}` : (highDanger ? "⚠ 危险溢出临界线" : "晶阵警戒线"),
        BB_CW - 10,
        dangerY - 6,
      );

      // 3. Hex Grid Crystal Bubbles
      for (let r = 0; r < BB_ROWS; r += 1) {
        const rowArr = grid[r];
        if (!Array.isArray(rowArr)) continue;
        for (let c = 0; c < BB_COLS; c += 1) {
          const cid = rowArr[c];
          if (!cid) continue;
          const pt = bbCellCenter(r, c);
          drawCrystalOrb(ctx, pt.x, pt.y, BB_R, bbColorMeta(g, cid));
        }
      }

      // 4. Multi-Bounce Dashed Laser Aim Trajectory + Snapped Ghost Cell
      const canAim = Boolean(room?.is_player && room.status === "active" && !g.finished && g.turn === "human" && !bbState.flight);
      if (canAim) {
        const curMeta = bbColorMeta(g, h.current_color || "sapphire");
        const preview = bbTracePreview(grid, bbState.aimDeg);
        const pts = preview.trajectory || [];
        if (pts.length >= 2) {
          const aimStroke = isLight
            ? (curMeta.id === "pearl" ? "#475569" : (curMeta.deep || "#475569"))
            : curMeta.glow;

          ctx.save();
          ctx.setLineDash([7, 6]);
          ctx.lineDashOffset = -(nowSec * 42);
          ctx.strokeStyle = aimStroke;
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          ctx.moveTo(pts[0].x, pts[0].y);
          for (let i = 1; i < pts.length; i += 1) {
            ctx.lineTo(pts[i].x, pts[i].y);
          }
          ctx.stroke();
          ctx.restore();

          // Wall bounce star sparkles
          for (let i = 1; i < pts.length - 1; i += 1) {
            ctx.fillStyle = isLight ? "#d97706" : "#fef08a";
            ctx.beginPath();
            ctx.arc(pts[i].x, pts[i].y, 4.5, 0, Math.PI * 2);
            ctx.fill();
          }

          // Snapped target landing preview ghost orb
          if (preview.snapped && !preview.overflow) {
            ctx.save();
            ctx.strokeStyle = aimStroke;
            ctx.lineWidth = 2.2;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            ctx.arc(preview.snapped.x, preview.snapped.y, BB_R - 2, 0, Math.PI * 2);
            ctx.stroke();
            ctx.globalAlpha = isLight ? 0.22 : 0.25;
            ctx.fillStyle = isLight && curMeta.id === "pearl" ? aimStroke : curMeta.fill;
            ctx.fill();
            ctx.restore();
          }
        }
      }

      // 5. Flying Crystal Orb
      if (bbState.flight) {
        drawCrystalOrb(ctx, bbState.flight.x, bbState.flight.y, BB_R, bbColorMeta(g, bbState.flight.color));
      }

      // 6. Avalanche Falling Orbs
      for (let i = 0; i < bbState.fallingOrbs.length; i += 1) {
        const fo = bbState.fallingOrbs[i];
        drawCrystalOrb(ctx, fo.x, fo.y, BB_R * 0.92, bbColorMeta(g, fo.color), {
          alpha: clamp(fo.life / fo.maxLife, 0.2, 1),
        });
      }

      // 7. Celestial Turret Launcher + Current & Next Pedestal
      const rad = (bbState.aimDeg * Math.PI) / 180;
      ctx.save();
      ctx.translate(BB_SHOOTER_X, BB_SHOOTER_Y);

      // Astrolabe turret ring
      ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.52)" : "rgba(245, 216, 150, 0.48)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(0, 0, 38, Math.PI, Math.PI * 2);
      ctx.stroke();

      // Rotating barrel pointer
      ctx.save();
      ctx.rotate(Math.PI / 2 - rad);
      roundRectPath(ctx, -7, -54, 14, 44, 5);
      const barGrad = ctx.createLinearGradient(-7, -54, 7, -10);
      barGrad.addColorStop(0, "#f7dfa6");
      barGrad.addColorStop(1, "#9c7124");
      ctx.fillStyle = barGrad;
      ctx.fill();
      ctx.strokeStyle = "#fff8eb";
      ctx.lineWidth = 1.2;
      ctx.stroke();
      ctx.restore();

      // Center turret base
      ctx.fillStyle = isLight ? "#fffdf8" : "#101930";
      ctx.strokeStyle = "#cfa962";
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.arc(0, 0, 29, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();

      // Loaded current crystal inside turret
      if (!bbState.flight && h.current_color) {
        drawCrystalOrb(ctx, BB_SHOOTER_X, BB_SHOOTER_Y, BB_R * 0.92, bbColorMeta(g, h.current_color));
      }

      // Next-Orb Swap Pedestal (bottom-left of shooter)
      const nextX = 68;
      const nextY = BB_SHOOTER_Y + 12;
      ctx.save();
      ctx.fillStyle = isLight ? "rgba(255, 253, 248, 0.92)" : "rgba(15, 23, 46, 0.88)";
      ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.45)" : "rgba(207, 169, 98, 0.45)";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(nextX, nextY, 24, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      if (h.next_color) {
        drawCrystalOrb(ctx, nextX, nextY, 16, bbColorMeta(g, h.next_color));
      }
      ctx.fillStyle = isLight ? "#8c5e12" : "#f5d896";
      ctx.font = "800 10px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("⇄ 下一颗", nextX, nextY + 35);
      ctx.restore();

      // Angle readout (bottom-right of shooter)
      ctx.save();
      ctx.textAlign = "center";
      ctx.fillStyle = isLight ? "#524534" : "#cbd5e1";
      ctx.font = "800 12px sans-serif";
      ctx.fillText(`${bbState.aimDeg.toFixed(1)}°`, BB_CW - 68, BB_SHOOTER_Y + 12);
      ctx.font = "700 10px sans-serif";
      ctx.fillStyle = isLight ? "#7a6d5a" : "#94a3b8";
      ctx.fillText(`第 ${Number(h.shots_fired || 0)}/${Number(g.max_shots || 80)} 发`, BB_CW - 68, BB_SHOOTER_Y + 28);
      ctx.restore();

      // 8. Shatter Rings, Prism Shards & Popups
      for (let i = 0; i < bbState.rings.length; i += 1) {
        const rg = bbState.rings[i];
        const a = clamp(rg.life / rg.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = a * 0.8;
        ctx.strokeStyle = rg.color;
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.arc(rg.x, rg.y, rg.r, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }
      for (let i = 0; i < bbState.particles.length; i += 1) {
        const p = bbState.particles[i];
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.moveTo(0, -p.size);
        ctx.lineTo(p.size * 0.7, 0);
        ctx.lineTo(0, p.size);
        ctx.lineTo(-p.size * 0.7, 0);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
      for (let i = 0; i < bbState.popups.length; i += 1) {
        const pop = bbState.popups[i];
        ctx.save();
        ctx.globalAlpha = clamp(pop.life / pop.maxLife, 0, 1);
        ctx.font = "900 15px sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = pop.color;
        ctx.fillText(pop.text, pop.x, pop.y);
        ctx.restore();
      }
    }

    function drawBubbleMiniBot(g) {
      const refs = mountedRefs?.bb;
      if (!refs?.miniCanvas || !g || !g.bot) return;
      const ctx = prepCanvas(refs.miniCanvas, BB_MINI_W, BB_MINI_H);
      if (!ctx) return;

      const isLight = isLightTheme();
      ctx.fillStyle = isLight ? "#eaf1fa" : "#070c1d";
      ctx.fillRect(0, 0, BB_MINI_W, BB_MINI_H);

      const scale = (BB_MINI_W - 12) / BB_BOARD_W;
      const ox = 6;
      const oy = 6;

      // Danger line on mini bot board
      const dangerY = oy + (BB_R + (BB_ROWS - 0.45) * BB_ROW_STEP) * scale;
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = "rgba(244, 63, 94, 0.55)";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(ox, dangerY);
      ctx.lineTo(BB_MINI_W - ox, dangerY);
      ctx.stroke();
      ctx.restore();

      const bGrid = Array.isArray(g.bot.grid) ? g.bot.grid : [];
      for (let r = 0; r < BB_ROWS; r += 1) {
        const rowArr = bGrid[r];
        if (!Array.isArray(rowArr)) continue;
        for (let c = 0; c < BB_COLS; c += 1) {
          const cid = rowArr[c];
          if (!cid) continue;
          const pt = bbCellCenter(r, c);
          drawCrystalOrb(ctx, ox + pt.x * scale, oy + pt.y * scale, BB_R * scale, bbColorMeta(g, cid));
        }
      }

      // Flash Bot's last shot trajectory
      if (bbState.botTrail && Array.isArray(bbState.botTrail.trajectory)) {
        const tr = bbState.botTrail;
        const pts = tr.trajectory;
        if (pts.length >= 2) {
          ctx.save();
          ctx.globalAlpha = clamp(tr.life / tr.maxLife, 0, 1) * 0.85;
          ctx.strokeStyle = bbColorMeta(g, tr.color).glow;
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(ox + pts[0].x * scale, oy + pts[0].y * scale);
          for (let i = 1; i < pts.length; i += 1) {
            ctx.lineTo(ox + pts[i].x * scale, oy + pts[i].y * scale);
          }
          ctx.stroke();
          ctx.restore();
        }
      }

      // Bot current/next miniature dots at bottom
      const footY = BB_MINI_H - 13;
      if (g.bot.current_color) {
        drawCrystalOrb(ctx, BB_MINI_W * 0.5, footY, 9, bbColorMeta(g, g.bot.current_color));
      }
      if (g.bot.next_color) {
        drawCrystalOrb(ctx, BB_MINI_W * 0.5 - 24, footY + 2, 6.5, bbColorMeta(g, g.bot.next_color));
      }
    }

    function bbEnsureLoop() {
      if (bbState.rafId) return;
      bbState.lastTs = performance.now();
      const tick = (now) => {
        bbState.rafId = 0;
        const room = host?.getRoom?.();
        if (!room || room.game_type !== "bubble_bobble" || activeMountedGame !== "bubble_bobble") return;
        const g = room.game;
        if (!g) return;
        const dt = Math.min(0.03, Math.max(0.001, (now - bbState.lastTs) / 1000));
        bbState.lastTs = now;

        bbStep(dt, g);
        drawBubbleMainCanvas();
        if (g.mode === "duel" && g.bot) {
          drawBubbleMiniBot(g);
        }

        const hasFx =
          Boolean(bbState.flight) ||
          bbState.particles.length > 0 ||
          bbState.fallingOrbs.length > 0 ||
          bbState.rings.length > 0 ||
          bbState.popups.length > 0 ||
          Boolean(bbState.botTrail);
        if ((room.status === "active" && !g.finished) || hasFx) {
          bbState.rafId = window.requestAnimationFrame(tick);
        }
      };
      bbState.rafId = window.requestAnimationFrame(tick);
    }

    function mountBubbleBody(refs) {
      const statusBar = el("div", "v20a1-status-bar");
      const statusText = el("span", "v20a1-status-text");
      const resignBtn = makeResignButton("bubble_bobble");
      statusBar.append(statusText, resignBtn);

      const pressureAlert = el("div", "v20a1-alert");
      pressureAlert.hidden = true;

      const arena = el("div", "v20a1-bb-arena");
      const mainCol = el("div", "v20a1-bb-main-col");
      const canvasWrap = el("div", "v20a1-bb-canvas-wrap");
      const canvas = el("canvas", "v20a1-bb-canvas");
      canvasWrap.appendChild(canvas);

      const controls = el("div", "v20a1-bb-controls");
      const aimLeftBtn = el("button", "v20a1-btn is-sm", "◀ 左微调");
      const aimRightBtn = el("button", "v20a1-btn is-sm", "右微调 ▶");
      const shootBtn = el("button", "v20a1-btn is-primary", "✦ 发射星晶");
      const swapBtn = el("button", "v20a1-btn is-gold", "⇄ 切换星晶");
      [aimLeftBtn, aimRightBtn, shootBtn, swapBtn].forEach((b) => { b.type = "button"; });
      controls.append(aimLeftBtn, aimRightBtn, shootBtn, swapBtn);
      mainCol.append(canvasWrap, controls);

      const side = el("div", "v20a1-bb-side");

      const scorePanel = el("div", "v20a1-panel");
      scorePanel.appendChild(el("div", "v20a1-panel-title", "你的星晶观测"));
      const orbRow = el("div", "v20a1-bb-orb-row");
      const scoreGrid = el("div", "v20a1-stat-grid");
      scorePanel.append(orbRow, scoreGrid);

      const botPanel = el("div", "v20a1-panel");
      const botTitle = el("div", "v20a1-panel-title", "对手星晶阵");
      const miniWrap = el("div", "v20a1-bb-mini-wrap");
      const miniCanvas = el("canvas", "v20a1-bb-mini-canvas");
      const botMeta = el("div", "v20a1-subtitle");
      const botPressure = el("div", "v20a1-bb-pressure-tag");
      miniWrap.append(miniCanvas, botMeta, botPressure);
      botPanel.append(botTitle, miniWrap);

      side.append(scorePanel, botPanel);
      arena.append(mainCol, side);

      refs.activeWrap.append(statusBar, pressureAlert, arena);
      refs.bb = {
        statusText,
        resignBtn,
        pressureAlert,
        arena,
        canvas,
        aimLeftBtn,
        aimRightBtn,
        shootBtn,
        swapBtn,
        orbRow,
        scoreGrid,
        botPanel,
        botTitle,
        miniCanvas,
        botMeta,
        botPressure,
      };

      canvas.addEventListener("contextmenu", (event) => {
        event.preventDefault();
        bbSwapOrb();
      });
      canvas.addEventListener("pointerdown", (event) => {
        if (event.button === 2) return;
        event.preventDefault();
        const pt = canvasPoint(canvas, event, BB_CW, BB_CH);
        if (!pt) return;
        if (bbIsSwapPedestalHit(pt)) {
          bbSwapOrb();
          return;
        }
        bbState.aimDeg = bbAngleFromCanvasPoint(pt);
        if (event.pointerType === "touch") {
          bbState.pointerAiming = true;
          try {
            canvas.setPointerCapture(event.pointerId);
          } catch (_err) {}
          bbEnsureLoop();
        } else {
          bbShoot(bbState.aimDeg);
        }
      });
      canvas.addEventListener("pointermove", (event) => {
        const pt = canvasPoint(canvas, event, BB_CW, BB_CH);
        if (!pt) return;
        if (event.pointerType === "mouse" || bbState.pointerAiming) {
          if (!bbIsSwapPedestalHit(pt)) {
            bbState.aimDeg = bbAngleFromCanvasPoint(pt);
            bbEnsureLoop();
          }
        }
      });
      canvas.addEventListener("pointerup", (event) => {
        if (bbState.pointerAiming) {
          bbState.pointerAiming = false;
          const pt = canvasPoint(canvas, event, BB_CW, BB_CH);
          if (pt && !bbIsSwapPedestalHit(pt)) {
            bbState.aimDeg = bbAngleFromCanvasPoint(pt);
          }
          bbShoot(bbState.aimDeg);
        }
      });

      aimLeftBtn.addEventListener("click", () => {
        bbState.aimDeg = clamp(bbState.aimDeg + 4, BB_MIN_ANG, BB_MAX_ANG);
        bbEnsureLoop();
      });
      aimRightBtn.addEventListener("click", () => {
        bbState.aimDeg = clamp(bbState.aimDeg - 4, BB_MIN_ANG, BB_MAX_ANG);
        bbEnsureLoop();
      });
      shootBtn.addEventListener("click", () => bbShoot(bbState.aimDeg));
      swapBtn.addEventListener("click", bbSwapOrb);
    }

    function renderBubbleBobble(refs, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "waiting";
      refs.setupWrap.hidden = !inLobby;
      refs.activeWrap.hidden = inLobby;
      refs.historyBox.hidden = inLobby;

      if (inLobby) {
        if (bbState.rafId) {
          window.cancelAnimationFrame(bbState.rafId);
          bbState.rafId = 0;
        }
        const sig = `lobby:${setupOpts.bubble_bobble.mode}:${setupOpts.bubble_bobble.initial_rows}:${room.is_player}:${room.player_confirmed}:${busy}`;
        if (renderKeys.bubble_bobble === sig) return;
        renderKeys.bubble_bobble = sig;

        setPills(refs.pillsEl, [
          { text: "8×12 六角星晶阵", cls: "is-violet" },
          { text: `难度 ${difficultyLabel(room.difficulty)}`, cls: "is-gold" },
        ]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        refs.setupWrap.appendChild(el("p", "v20a1-setup-desc", GAME_META.bubble_bobble.desc));

        const modeGrp = el("div", "v20a1-setup-group");
        modeGrp.appendChild(el("div", "v20a1-setup-label", "对局模式"));
        const modeRow = el("div", "v20a1-chip-row");
        [
          { id: "duel", label: "⚔ 1v1 压力泡对决" },
          { id: "solo", label: "★ 单人清盘挑战" },
        ].forEach((m) => {
          const b = el("button", `v20a1-btn is-sm${setupOpts.bubble_bobble.mode === m.id ? " is-active" : ""}`, m.label);
          b.type = "button";
          b.addEventListener("click", () => {
            setupOpts.bubble_bobble.mode = m.id;
            renderKeys.bubble_bobble = "";
            render();
          });
          modeRow.appendChild(b);
        });
        modeGrp.appendChild(modeRow);
        refs.setupWrap.appendChild(modeGrp);

        const rowGrp = el("div", "v20a1-setup-group");
        rowGrp.appendChild(el("div", "v20a1-setup-label", "初始星晶行数"));
        const rowChips = el("div", "v20a1-chip-row");
        [4, 5, 6].forEach((r) => {
          const b = el("button", `v20a1-btn is-sm${setupOpts.bubble_bobble.initial_rows === r ? " is-active" : ""}`, `${r} 行星晶`);
          b.type = "button";
          b.addEventListener("click", () => {
            setupOpts.bubble_bobble.initial_rows = r;
            renderKeys.bubble_bobble = "";
            render();
          });
          rowChips.appendChild(b);
        });
        rowGrp.appendChild(rowChips);
        refs.setupWrap.appendChild(rowGrp);

        refs.setupWrap.appendChild(renderSetupFooter(room, "bubble_bobble", "✦ 启动星晶发射台"));
        return;
      }

      const h = g.human || {};
      const b = g.bot || null;
      const rKey = `${room.room_id || ""}:${g.seed || 0}`;
      if (bbState.roomKey !== rKey) {
        bbState.roomKey = rKey;
        bbState.seqSig = "";
        bbState.aimDeg = 90;
        bbState.flight = null;
        bbState.displayGrid = null;
        bbState.particles = [];
        bbState.fallingOrbs = [];
        bbState.rings = [];
        bbState.popups = [];
        bbState.botTrail = null;
        bbState.botFlashSeq = 0;
      }

      // Show bot shot trail flash on mini board when bot acts
      if (g.mode === "duel" && g.last_fx?.actor === "bot" && Number(g.seq || 0) !== bbState.botFlashSeq) {
        bbState.botFlashSeq = Number(g.seq || 0);
        if (Array.isArray(g.last_fx.trajectory)) {
          bbState.botTrail = {
            trajectory: g.last_fx.trajectory,
            color: g.last_fx.color || "ruby",
            life: 0.72,
            maxLife: 0.72,
          };
        }
      }

      const uiSig = `${rKey}:${g.seq || 0}:${h.current_color || ""}:${h.next_color || ""}:${g.finished ? 1 : 0}:${busy ? 1 : 0}:${room.is_player ? 1 : 0}`;
      if (renderKeys.bubble_bobble !== uiSig) {
        renderKeys.bubble_bobble = uiSig;
        const isDuel = g.mode === "duel";

        setPills(refs.pillsEl, [
          { text: isDuel ? "1v1 雪崩对决" : "单人清盘", cls: "is-violet" },
          { text: `难度 ${difficultyLabel(g.difficulty)}`, cls: "is-gold" },
          { text: `余 ${Number(h.remaining_bubbles || 0)} 颗星晶`, cls: "is-cyan" },
        ]);

        const br = refs.bb;
        br.statusText.textContent = g.status_text || g.summary || "";
        br.resignBtn.disabled = g.finished || !room.is_player || busy;

        const pendingG = Number(h.pending_garbage || 0);
        const maxRow = Number(h.max_occupied_row ?? -1);
        const showWarn = !g.finished && (pendingG > 0 || maxRow >= 8);
        br.pressureAlert.hidden = !showWarn;
        if (showWarn) {
          br.pressureAlert.textContent = pendingG > 0
            ? `⚠ 压力警告：${pendingG} 颗压力泡待压境！下发成功爆破可先抵消来袭压力！`
            : "⚠ 底部警戒：星晶阵已逼近红线，请优先切断上方支撑触发雪崩！";
        }

        const ctrlDisabled = Boolean(g.finished || !room.is_player || g.turn !== "human" || busy);
        br.aimLeftBtn.disabled = ctrlDisabled;
        br.aimRightBtn.disabled = ctrlDisabled;
        br.shootBtn.disabled = ctrlDisabled;
        br.swapBtn.disabled = ctrlDisabled;

        // Current & Next crystal chips (zero direct style mutations — uses CSS color classes)
        br.orbRow.replaceChildren();
        const curMeta = bbColorMeta(g, h.current_color || "sapphire");
        const nextMeta = bbColorMeta(g, h.next_color || "amber");
        const curChip = el("span", "v20a1-bb-orb-chip");
        curChip.append(el("span", `v20a1-orb-dot is-${curMeta.id}`), `当前 ${curMeta.name}`);
        const nextChip = el("span", "v20a1-bb-orb-chip");
        nextChip.append(el("span", `v20a1-orb-dot is-${nextMeta.id}`), `下颗 ${nextMeta.name}`);
        br.orbRow.append(curChip, nextChip);

        fillStatGrid(br.scoreGrid, [
          { label: "得分", val: String(Number(h.score || 0)), cls: "is-gold" },
          { label: "余晶", val: String(Number(h.remaining_bubbles || 0)), cls: "is-cyan" },
          { label: "雪崩坠落", val: String(Number(h.total_dropped || 0)), cls: "is-emerald" },
          { label: "连击 / 发压", val: `${Number(h.combo || 0)} / ${Number(h.garbage_sent || 0)}`, cls: "is-rose" },
        ]);

        br.arena.classList.toggle("is-solo", !isDuel);
        br.botPanel.hidden = !isDuel;
        if (isDuel && b) {
          br.botTitle.textContent = `${getBotName()} 星晶阵`;
          br.botMeta.textContent = `${Number(b.score || 0)} 分 · 余 ${Number(b.remaining_bubbles || 0)} 晶 · 雪崩 ${Number(b.total_dropped || 0)}`;
          const bp = Number(b.pending_garbage || 0);
          br.botPressure.className = `v20a1-bb-pressure-tag${bp > 0 ? " is-warn" : ""}`;
          br.botPressure.textContent = bp > 0 ? `⚡ 对手待压 ${bp} 颗压力泡` : `对手已发压 ${Number(b.garbage_sent || 0)} 颗`;
        }

        renderFinishBar(refs, room, g, [
          { text: `你的得分 ${Number(h.score || 0)}`, cls: "is-gold" },
          { text: `爆破 ${Number(h.total_popped || 0)} · 雪崩 ${Number(h.total_dropped || 0)}`, cls: "is-cyan" },
          ...(isDuel && b ? [{ text: `${getBotName()} ${Number(b.score || 0)} 分`, cls: "is-rose" }] : []),
          { text: `反弹爆破 ${Number(h.bank_shot_pops || 0)}`, cls: "is-emerald" },
        ]);
        renderEventsList(refs.historyList, g.events, "移动准星瞄准星晶阵，点击即可发射！");
        maybeCelebrate(room, g);
      }

      drawBubbleMainCanvas();
      if (g.mode === "duel" && g.bot) {
        drawBubbleMiniBot(g);
      }
      if (room.status === "active" && !g.finished) {
        bbEnsureLoop();
      }
    }

    /* ========================================================================
       Public Module Interface
       ======================================================================== */

    function redrawActiveCanvas() {
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room || !g || !mountedRefs) return;
      if (room.game_type === "tetris_vs" && activeMountedGame === "tetris_vs") {
        drawTetrisCanvas();
      } else if (room.game_type === "air_hockey" && activeMountedGame === "air_hockey") {
        drawAirHockeyCanvas();
      } else if (room.game_type === "bubble_bobble" && activeMountedGame === "bubble_bobble") {
        drawBubbleMainCanvas();
        if (g.mode === "duel" && g.bot) drawBubbleMiniBot(g);
      }
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      busy = false;
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });
      Object.keys(resignConfirm).forEach((k) => { resignConfirm[k] = false; });
      resetTransientPerGame();
      activeMountedGame = "";
      mountedRefs = null;
    }

    function render() {
      const room = host?.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!t || !V20_ARCADE1_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === "v20_arcade1") {
          stage.replaceChildren();
          delete stage.dataset.v20Owner;
          delete stage.dataset.v20Game;
        }
        activeMountedGame = "";
        mountedRefs = null;
        return;
      }

      if (!stage) return;
      stage.hidden = false;

      if (t === "tetris_vs") {
        const refs = ensureShell(stage, t, mountTetrisBody);
        renderTetris(refs, room);
      } else if (t === "air_hockey") {
        const refs = ensureShell(stage, t, mountAirHockeyBody);
        renderAirHockey(refs, room);
      } else if (t === "bubble_bobble") {
        const refs = ensureShell(stage, t, mountBubbleBody);
        renderBubbleBobble(refs, room);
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

  window.GameCompanionV20_ARCADE1 = {
    createModule,
    create: createModule,
  };
})();
