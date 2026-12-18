(() => {
  "use strict";

  /* ==========================================================================
     星光游戏台 v0.20.0 — Board Bundle 2 (4 Classic & Tactical Board Games)
     Constellations LXVI–LXIX:
       1. chinese_checkers (中国跳棋)  — 121-node 6-point hex star (2/3/4/6 seats)
       2. quoridor         (步步为营)  — 9×9 labyrinth & wall-blocking duel
       3. mancala          (播棋)      — Carved obsidian & brass 2×6 Kalah board
       4. dots_boxes       (点格棋)    — Constellation dot-grid & chain capture
     Strict CSP: ZERO raw HTML injection, ZERO dynamic code execution, ZERO inline handlers,
                 ZERO direct DOM inline styles, ZERO external assets
     ========================================================================== */

  const V20_BOARD2_GAMES = [
    "chinese_checkers",
    "quoridor",
    "mancala",
    "dots_boxes",
  ];

  const GAME_META = {
    chinese_checkers: {
      title: "中国跳棋",
      kicker: "CONSTELLATION LXVI · STELLA SALIENS",
      subtitle: "121 孔六角星盘 · 2–6 人连环搭桥飞跳",
      desc: "在 121 星点六芒星阵中巧搭人梯一跳千里！支持 2/3/4/6 人同台竞速，点击己方星珠预览单步与连环跳桥路径，率先将 10 枚星珠全数送入对角星巢即胜！",
      kind: "multi",
      min: 2,
      max: 6,
      def: 2,
      counts: [2, 3, 4, 6],
      rules: [
        "目标：将己方 10 枚星珠全部移入正对角的星角营地，率先达成者获胜。",
        "走法一（单步）：将一枚星珠沿星格连线移动 1 步至相邻空位。",
        "走法二（连环飞跳）：跳过相邻的任意一枚星珠（己方或对手皆可）落入其正后方空位，且同一回合内可连续多次借力连跳！",
        "反卡位规则：若目标星巢全部占满且你已入驻至少 7 枚、余子贴近营地而对手滞留占位，将触发反卡位判胜。",
      ],
    },
    quoridor: {
      title: "步步为营",
      kicker: "CONSTELLATION LXVII · LABYRINTHUS VALLI",
      subtitle: "9×9 迷宫筑墙 · 封路绕行与越子借跳",
      desc: "9×9 建筑星光迷宫 1v1 烧脑对决！双方各握 10 堵双格星墙，每回合选择「移动棋子」或「筑起横/竖墙」拉长对手路线，禁止完全封死任一方生路，先抵彼岸底线者加冕！",
      kind: "duel",
      min: 1,
      max: 2,
      def: 2,
      rules: [
        "目标：操控苍蓝星子从底部第 9 行冲向顶部第 1 行（北底线）；对手则从第 1 行冲向第 9 行。",
        "移动棋子：每回合可上下左右移动 1 格（不可穿墙）；若与对手正交相邻且无墙阻隔，可直接飞跃越过对手；若直线落点被墙或边界阻挡，则可斜向侧跳！",
        "放置星墙：每堵墙横跨 2 格长度，不可重叠或交叉；且必须始终为双方保留至少一条通往底线的合法路径。",
        "快捷键：按 1 移动棋子 · 按 2 横墙 H · 按 3 竖墙 V · 按 R 切换横/竖墙方向。",
      ],
    },
    mancala: {
      title: "播棋",
      kicker: "CONSTELLATION LXVIII · SEMINA KALAH",
      subtitle: "2×6 星坑播种 · 尾子入库连动与对坑截胡",
      desc: "黑曜石嵌黄铜星光播棋盘！逆时针依次向右侧大星库与对手星坑播撒星石，末子精准落入己方星库即可「再动一回合」，落入己方空坑更能触发「对岸捕获」满载而归！",
      kind: "duel",
      min: 1,
      max: 2,
      def: 2,
      rules: [
        "布局：下方 6 个星坑与右侧大星库归你所有，上方 6 个星坑与左侧大星库归对手所有。",
        "播种：轮到你时任选己方一个非空星坑，取出其中全部星石，按逆时针方向依次在后续每个星坑与己方星库各放 1 颗（自动跳过对手星库）。",
        "额外回合：若最后一颗星石恰好落入你的大星库，立刻获得「再动一回合」！",
        "对岸捕获：若最后一颗星石落入你自己的空坑，且正对面对手星坑中有星石，则将该坑与对岸全部星石一并收入你的星库！任一方 6 坑清空即终局。",
      ],
    },
    dots_boxes: {
      title: "点格棋",
      kicker: "CONSTELLATION LXIX · PUNCTUM ET ARCA",
      subtitle: "星点连线封格 · 连锁吞格与双交叉陷阱",
      desc: "星图点阵纸笔策略巅峰！轮流点亮相邻两颗星点间的激光连线，每当你封闭一个正方形的第 4 条边即可占领该星格并立刻「连击再动」，巧设长链陷阱收割满盘星徽！",
      kind: "duel",
      min: 1,
      max: 2,
      def: 2,
      rules: [
        "连线：每回合选择棋盘上任意一条尚未点亮的横向或纵向边进行连线。",
        "封格连击：若所画之边恰好补齐某个（或同时两个）方格的第 4 条边，即刻占领对应星格得分，并强制获得额外回合继续连线！",
        "策略提示：尽量避免为未封方格画上第 3 条边（送分给对手）；残局善用「短链让先」与「双交叉」锁定胜局。",
        "胜负：全部方格封闭后，占领星格总数更多者获胜（支持 4×4 经典与 5×5 标准规格）。",
      ],
    },
  };

  /* ---------- Chinese Checkers Constants & Jewel Palettes ---------- */

  const CC_W = 620;
  const CC_H = 620;
  const CC_HEX_DIRS = [
    [1, 0],
    [-1, 0],
    [0, 1],
    [0, -1],
    [1, -1],
    [-1, 1],
  ];

  // Corner triangle extreme axial vertices: [tip, baseA, baseB] matching chinese_checkers.py
  const CC_CORNER_VERTS = {
    0: [[-4, 8], [-4, 5], [-1, 5]],
    1: [[-8, 4], [-5, 4], [-5, 1]],
    2: [[-4, -4], [-4, -1], [-1, -4]],
    3: [[4, -8], [1, -5], [4, -5]],
    4: [[8, -4], [5, -4], [5, -1]],
    5: [[4, 4], [1, 4], [4, 1]],
  };

  // Central 61-node hexagon 6 vertices in clockwise order
  const CC_CENTER_HEX_VERTS = [
    [0, -4],
    [4, -4],
    [4, 0],
    [0, 4],
    [-4, 4],
    [-4, 0],
  ];

  const CC_ZONE_PALETTE = [
    { name: "crimson", label: "南·赤星", main: "#ef4444", hi: "#fca5a5", deep: "#991b1b", tintDark: "rgba(239, 68, 68, 0.16)", tintLight: "rgba(220, 38, 38, 0.13)", stroke: "rgba(248, 113, 113, 0.55)" },
    { name: "amber",   label: "西南·流金", main: "#f59e0b", hi: "#fde68a", deep: "#92400e", tintDark: "rgba(245, 158, 11, 0.16)", tintLight: "rgba(217, 119, 6, 0.13)", stroke: "rgba(251, 191, 36, 0.55)" },
    { name: "emerald", label: "西北·翠曜", main: "#10b981", hi: "#a7f3d0", deep: "#065f46", tintDark: "rgba(16, 185, 129, 0.16)", tintLight: "rgba(5, 150, 105, 0.13)", stroke: "rgba(52, 211, 153, 0.55)" },
    { name: "cyan",    label: "北·苍蓝", main: "#38bdf8", hi: "#bae6fd", deep: "#075985", tintDark: "rgba(56, 189, 248, 0.16)", tintLight: "rgba(2, 132, 199, 0.13)", stroke: "rgba(125, 211, 252, 0.55)" },
    { name: "violet",  label: "东北·紫微", main: "#a855f7", hi: "#e9d5ff", deep: "#581c87", tintDark: "rgba(168, 85, 247, 0.16)", tintLight: "rgba(147, 51, 234, 0.13)", stroke: "rgba(192, 132, 252, 0.55)" },
    { name: "rose",    label: "东南·绯樱", main: "#f43f5e", hi: "#fecdd3", deep: "#881337", tintDark: "rgba(244, 63, 94, 0.16)", tintLight: "rgba(225, 29, 72, 0.13)", stroke: "rgba(251, 113, 133, 0.55)" },
  ];

  const CC_COLOR_MAP = {
    crimson: CC_ZONE_PALETTE[0],
    amber: CC_ZONE_PALETTE[1],
    emerald: CC_ZONE_PALETTE[2],
    cyan: CC_ZONE_PALETTE[3],
    violet: CC_ZONE_PALETTE[4],
    rose: CC_ZONE_PALETTE[5],
  };

  /* ---------- Quoridor Constants ---------- */

  const QD_W = 580;
  const QD_H = 580;
  const QD_PAD = 38;
  const QD_SPAN = QD_W - QD_PAD * 2; // 504 -> 56px per cell!
  const QD_STEP = QD_SPAN / 9;       // 56
  const QD_GROOVE = 11;
  const QD_COL_LABELS = ["A", "B", "C", "D", "E", "F", "G", "H", "I"];

  /* ---------- Mancala Constants ---------- */

  const MC_W = 780;
  const MC_H = 340;
  const MC_GEM_COLORS = [
    { hi: "#e0f2fe", mid: "#38bdf8", deep: "#0369a1" },
    { hi: "#fef3c7", mid: "#f59e0b", deep: "#b45309" },
    { hi: "#f3e8ff", mid: "#a855f7", deep: "#6b21a8" },
    { hi: "#d1fae5", mid: "#10b981", deep: "#047857" },
    { hi: "#ffe4e6", mid: "#f43f5e", deep: "#9f1239" },
    { hi: "#fef9c3", mid: "#eab308", deep: "#854d0e" },
  ];

  /* ---------- Dots & Boxes Constants ---------- */

  const DB_W = 540;
  const DB_H = 540;
  const DB_PAD = 48;

  /* ==========================================================================
     Pure CSP-Safe Utilities & Geometry Helpers
     ========================================================================== */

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

  function pointToSegmentDist(px, py, ax, ay, bx, by) {
    const dx = bx - ax;
    const dy = by - ay;
    const lenSq = dx * dx + dy * dy;
    if (lenSq <= 0.0001) return Math.hypot(px - ax, py - ay);
    const t = clamp(((px - ax) * dx + (py - ay) * dy) / lenSq, 0, 1);
    return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function drawStarShape(ctx, cx, cy, outerR, innerR, points = 4) {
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

  function easeOutCubic(t) {
    const u = 1 - clamp(t, 0, 1);
    return 1 - u * u * u;
  }

  /* ---------- Quoridor Client BFS Helper (Shortest Path Visual Guide) ---------- */

  function qdStepBlocked(r1, c1, r2, c2, hSet, vSet) {
    if (r1 === r2) {
      const c = Math.min(c1, c2);
      return vSet.has(`${r1},${c}`) || vSet.has(`${r1 - 1},${c}`);
    }
    const r = Math.min(r1, r2);
    return hSet.has(`${r},${c1}`) || hSet.has(`${r},${c1 - 1}`);
  }

  function qdFindShortestPath(start, goalRow, hSet, vSet) {
    if (!Array.isArray(start) || start.length < 2) return null;
    const sr = Number(start[0]);
    const sc = Number(start[1]);
    if (sr === goalRow) return [[sr, sc]];
    const visited = new Set([`${sr},${sc}`]);
    const parent = new Map();
    const queue = [[sr, sc]];
    const dirs = [[-1, 0], [1, 0], [0, -1], [0, 1]];
    let goalKey = null;

    while (queue.length > 0) {
      const [r, c] = queue.shift();
      for (let i = 0; i < dirs.length; i += 1) {
        const nr = r + dirs[i][0];
        const nc = c + dirs[i][1];
        if (nr < 0 || nr >= 9 || nc < 0 || nc >= 9) continue;
        const k = `${nr},${nc}`;
        if (visited.has(k)) continue;
        if (qdStepBlocked(r, c, nr, nc, hSet, vSet)) continue;
        visited.add(k);
        parent.set(k, [r, c]);
        if (nr === goalRow) {
          goalKey = k;
          queue.length = 0;
          break;
        }
        queue.push([nr, nc]);
      }
    }
    if (!goalKey) return null;
    const path = [];
    let cur = goalKey.split(",").map(Number);
    while (cur) {
      path.push(cur);
      if (cur[0] === sr && cur[1] === sc) break;
      cur = parent.get(`${cur[0]},${cur[1]}`);
    }
    path.reverse();
    return path;
  }

  /* ---------- Mancala Geometry & Client Sow Preview Mirror ---------- */

  function mcLayoutSlots() {
    // 14 slot centers on MC_W x MC_H (780 x 340)
    // 13 = Bot Store (Left), 6 = Human Store (Right)
    // 0..5 = Human bottom pits (left->right), 7..12 = Bot top pits (right->left!)
    const padX = 24;
    const storeW = 86;
    const storeH = 228;
    const storeY = 56;
    const leftStoreX = padX;
    const rightStoreX = MC_W - padX - storeW;
    const innerLeft = leftStoreX + storeW + 24;
    const innerRight = rightStoreX - 24;
    const colSpan = (innerRight - innerLeft) / 6;
    const topY = 114;
    const botY = 226;
    const pitR = 36;

    const slots = new Array(14);
    for (let i = 0; i < 6; i += 1) {
      const cx = innerLeft + (i + 0.5) * colSpan;
      slots[i] = { idx: i, kind: "pit", owner: "human", x: cx, y: botY, r: pitR, label: String(i + 1) };
      // Opposite of human pit i is bot pit (12 - i)
      const botIdx = 12 - i;
      slots[botIdx] = { idx: botIdx, kind: "pit", owner: "bot", x: cx, y: topY, r: pitR, label: `对${botIdx - 6}` };
    }
    slots[6] = {
      idx: 6,
      kind: "store",
      owner: "human",
      x: rightStoreX + storeW / 2,
      y: storeY + storeH / 2,
      rect: { x: rightStoreX, y: storeY, w: storeW, h: storeH },
      label: "己库",
    };
    slots[13] = {
      idx: 13,
      kind: "store",
      owner: "bot",
      x: leftStoreX + storeW / 2,
      y: storeY + storeH / 2,
      rect: { x: leftStoreX, y: storeY, w: storeW, h: storeH },
      label: "敌库",
    };
    return slots;
  }

  const MC_SLOTS = mcLayoutSlots();

  function simulateHumanSowPreview(board, startPit) {
    if (!Array.isArray(board) || board.length < 14) return null;
    if (startPit < 0 || startPit > 5) return null;
    const seeds = Number(board[startPit] || 0);
    if (seeds <= 0) return null;

    const sim = board.slice(0, 14).map((v) => Number(v) || 0);
    sim[startPit] = 0;
    const path = [];
    const adds = new Array(14).fill(0);
    let cur = startPit;
    let rem = seeds;
    while (rem > 0) {
      cur = (cur + 1) % 14;
      if (cur === 13) continue; // skip Bot store
      sim[cur] += 1;
      adds[cur] += 1;
      path.push(cur);
      rem -= 1;
    }

    const extraTurn = cur === 6;
    let captured = 0;
    let oppPit = -1;
    if (!extraTurn && cur >= 0 && cur <= 5 && sim[cur] === 1) {
      const candidateOpp = 12 - cur;
      if (sim[candidateOpp] > 0) {
        oppPit = candidateOpp;
        captured = sim[cur] + sim[candidateOpp];
      }
    }
    return { startPit, seeds, path, adds, endPit: cur, extraTurn, captured, oppPit };
  }

  /* ==========================================================================
     Module Factory
     ========================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let resignTimer = 0;
    let keyListenerAttached = false;
    let celebratedKey = "";
    let shell = null;

    const lobbyOpts = {
      chinese_checkers: { fill_ai: true, target_players: 2 },
      quoridor: { first_player: "human" },
      mancala: { seeds_per_pit: 4, first_player: "human" },
      dots_boxes: { size: 5, first_player: "human" },
    };

    const renderKeys = {
      chinese_checkers: "",
      quoridor: "",
      mancala: "",
      dots_boxes: "",
    };

    const rulesOpen = {
      chinese_checkers: false,
      quoridor: false,
      mancala: false,
      dots_boxes: false,
    };

    const resignConfirm = {
      chinese_checkers: false,
      quoridor: false,
      mancala: false,
      dots_boxes: false,
    };

    // --- 1. Chinese Checkers Local State ---
    let ccSelectedKey = "";     // "q,r"
    let ccHoverKey = "";        // "q,r"
    let ccLastMoveSig = "";
    let ccAnim = null;          // { path: [[q,r],...], color, startTs, hopMs, sparks: [] }
    let ccNodeByKey = new Map();
    let ccAdjacency = null;     // cached pairs of [keyA, keyB]

    // --- 2. Quoridor Local State ---
    let qdMode = "move";        // "move" | "wall_h" | "wall_v"
    let qdHoverCell = null;     // { r, c }
    let qdHoverWall = null;     // { orient, row, col }
    let qdTouchWall = null;     // { orient, row, col } for touch confirm
    let qdShowGuide = true;
    let qdLastMoveSig = "";
    let qdPawnAnim = null;      // { actor, from: [r,c], to: [r,c], jumpKind, startTs, duration }

    // --- 3. Mancala Local State ---
    let mcHoverPit = -1;        // 0..5
    let mcLastMoveSig = "";
    let mcAnim = null;          // { actor, startPit, path, startTs, stepMs, captured, oppPit, extraTurn, sparks: [] }

    // --- 4. Dots & Boxes Local State ---
    let dbHoverEdge = null;     // { kind, row, col }
    let dbLastMoveSig = "";
    let dbComboStreak = 0;
    let dbParticles = [];       // { x, y, vx, vy, life, maxLife, color, r }
    let dbBoxPop = [];          // { br, bc, actor, startTs }
    let dbLastFrameTs = 0;

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function getTheme() {
      if (typeof host?.getTheme === "function") return host.getTheme();
      return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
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

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function getStartPayload(arg) {
      const gameType = typeof arg === "string"
        ? arg
        : (arg?.game_type || host.getRoom?.()?.game_type || "");
      if (!V20_BOARD2_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      return { ...opts, options: { ...opts } };
    }

    function isRoomInactiveStatus(status) {
      return (
        status === "setup" ||
        status === "waiting" ||
        status === "finished" ||
        status === "rematch_pending" ||
        status === "closed"
      );
    }

    function canDuelHumanAct(room, g) {
      return Boolean(
        room?.is_player &&
        !isRoomInactiveStatus(room.status) &&
        g &&
        !g.finished &&
        g.turn === "human" &&
        !busy,
      );
    }

    function canMultiHumanAct(room, g) {
      return Boolean(
        room?.is_player &&
        !isRoomInactiveStatus(room.status) &&
        g &&
        !g.finished &&
        g.can_act &&
        !busy,
      );
    }

    /* ---------- Network Helpers (Strict host.postV20Action Contract) ---------- */

    async function postAction(payload, errPrefix = "操作失败") {
      if (busy) return null;
      busy = true;
      const curType = host.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
      render();
      try {
        if (typeof host?.postV20Action === "function") {
          const data = await host.postV20Action(payload);
          if (data?.room && data.room !== host.getRoom?.()) {
            host.setRoom?.(data.room);
            host.render?.();
          }
          return data;
        }
        const token = host.getVisitorToken?.();
        if (!token) {
          host.showToast?.("尚未获取访客身份，请稍候重试");
          return null;
        }
        const data = await host.request("POST", "v20/action", {
          visitor_token: token,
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

    function resetMatchTransient() {
      ccSelectedKey = "";
      ccHoverKey = "";
      ccLastMoveSig = "";
      ccAnim = null;

      qdMode = "move";
      qdHoverCell = null;
      qdHoverWall = null;
      qdTouchWall = null;
      qdLastMoveSig = "";
      qdPawnAnim = null;

      mcHoverPit = -1;
      mcLastMoveSig = "";
      mcAnim = null;

      dbHoverEdge = null;
      dbLastMoveSig = "";
      dbComboStreak = 0;
      dbParticles = [];
      dbBoxPop = [];
      celebratedKey = "";
    }

    async function rematchMatch(gameType) {
      if (busy) return;
      const curRoom = host.getRoom?.();
      if (!curRoom || !curRoom.is_player || curRoom.status !== "finished") return;
      const token = host.getVisitorToken?.();
      if (!token) return;
      busy = true;
      stopAllEffects();
      resetMatchTransient();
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

    function armResignReset(gameType) {
      window.clearTimeout(resignTimer);
      resignTimer = window.setTimeout(() => {
        resignConfirm[gameType] = false;
        invalidate(gameType);
        render();
      }, 4200);
    }

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.move_count || 0}:${g.winner || ""}`;
      if (celebratedKey === key) return;
      celebratedKey = key;

      let won = false;
      if (room.game_type === "chinese_checkers") {
        const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
        won = Boolean(g.viewer_id && (wids.includes(g.viewer_id) || g.winner === g.viewer_id));
      } else {
        won = g.winner === "human";
      }
      if (won) {
        host.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    /* ---------- Global Keyboard Shortcuts (Quoridor 1/2/3/R) ---------- */

    function onGlobalKeyDown(event) {
      if (isTypingTarget(event.target)) return;
      const room = host.getRoom?.();
      if (!room || room.game_type !== "quoridor") return;
      const g = room.game;
      if (!canDuelHumanAct(room, g)) return;

      const k = String(event.key || "").toLowerCase();
      const wallsLeft = Number(g.walls_left?.human ?? 0);
      if (k === "1") {
        qdMode = "move";
        qdHoverWall = null;
        qdTouchWall = null;
        getSfx().click?.();
        invalidate("quoridor");
        render();
      } else if (k === "2" && wallsLeft > 0) {
        qdMode = "wall_h";
        qdTouchWall = null;
        getSfx().click?.();
        invalidate("quoridor");
        render();
      } else if (k === "3" && wallsLeft > 0) {
        qdMode = "wall_v";
        qdTouchWall = null;
        getSfx().click?.();
        invalidate("quoridor");
        render();
      } else if (k === "r" && wallsLeft > 0) {
        qdMode = qdMode === "wall_h" ? "wall_v" : "wall_h";
        if (qdTouchWall) {
          qdTouchWall = { ...qdTouchWall, orient: qdMode === "wall_h" ? "H" : "V" };
        }
        getSfx().click?.();
        invalidate("quoridor");
        render();
      } else if (k === "escape" && qdTouchWall) {
        qdTouchWall = null;
        invalidate("quoridor");
        render();
      }
    }

    function attachKeys() {
      if (keyListenerAttached) return;
      window.addEventListener("keydown", onGlobalKeyDown);
      keyListenerAttached = true;
    }

    function detachKeys() {
      if (!keyListenerAttached) return;
      window.removeEventListener("keydown", onGlobalKeyDown);
      keyListenerAttached = false;
    }

    /* ---------- Persistent Stage Shell (#v20Stage) ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v20Owner === "v20_board2" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_board2";
      stage.dataset.v20Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20b2-root v20b2-game-${gameType}`);

      const header = el("header", "v20b2-header");
      const headerCopy = el("div", "v20b2-header-copy");
      headerCopy.append(
        el("span", "v20b2-kicker", meta.kicker),
        el("h2", "v20b2-title", meta.title),
        el("span", "v20b2-subtitle", meta.subtitle),
      );
      const headerRight = el("div", "v20b2-header-right");
      const headerPills = el("div", "v20b2-pills");
      const rulesToggleBtn = el("button", "v20b2-btn v20b2-btn-xs", "规则说明");
      rulesToggleBtn.type = "button";
      rulesToggleBtn.addEventListener("click", () => {
        rulesOpen[gameType] = !rulesOpen[gameType];
        getSfx().click?.();
        if (shell && shell.gameType === gameType) {
          shell.rulesDrawer.hidden = !rulesOpen[gameType];
          shell.rulesToggleBtn.classList.toggle("is-active", rulesOpen[gameType]);
        }
      });
      headerRight.append(headerPills, rulesToggleBtn);
      header.append(headerCopy, headerRight);

      // Collapsible Inline Rules Drawer
      const rulesDrawer = el("section", "v20b2-rules-drawer");
      rulesDrawer.hidden = !rulesOpen[gameType];
      const rulesHead = el("div", "v20b2-rules-head");
      rulesHead.append(el("span", "v20b2-rules-title", `✦ ${meta.title} · 星穹规则手册`));
      const rulesClose = el("button", "v20b2-btn v20b2-btn-xs", "收起");
      rulesClose.type = "button";
      rulesClose.addEventListener("click", () => {
        rulesOpen[gameType] = false;
        rulesDrawer.hidden = true;
        rulesToggleBtn.classList.remove("is-active");
      });
      rulesHead.append(rulesClose);
      const rulesUl = el("ul", "v20b2-rules-list");
      (meta.rules || []).forEach((line) => {
        rulesUl.append(el("li", "", line));
      });
      rulesDrawer.append(rulesHead, rulesUl);

      const lobby = el("section", "v20b2-lobby");
      const playWrap = el("div", "v20b2-play-wrap");

      const finishBanner = el("div", "v20b2-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v20b2-summary-bar");
      const summaryText = el("span", "v20b2-summary-text");
      const summaryActions = el("div", "v20b2-summary-actions");
      const resignBtn = el("button", "v20b2-btn v20b2-btn-xs v20b2-btn-danger", "认输");
      resignBtn.type = "button";
      resignBtn.addEventListener("click", () => {
        const r = host.getRoom?.();
        const g = r?.game;
        if (!r?.is_player || !g || g.finished || isRoomInactiveStatus(r.status) || busy) return;
        if (!resignConfirm[gameType]) {
          resignConfirm[gameType] = true;
          armResignReset(gameType);
          getSfx().click?.();
          invalidate(gameType);
          render();
          return;
        }
        window.clearTimeout(resignTimer);
        resignConfirm[gameType] = false;
        postAction({ action: "resign" }, "认输操作失败");
      });
      summaryActions.append(resignBtn);
      summaryBar.append(summaryText, summaryActions);

      const body = el("div", "v20b2-body");

      const eventsWrap = el("footer", "v20b2-events");
      eventsWrap.append(el("div", "v20b2-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20b2-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, rulesDrawer, lobby, playWrap);
      stage.append(root);

      const refs = {};

      if (gameType === "chinese_checkers") {
        refs.playersBox = el("div", "v20b2-cc-players");
        refs.toolbar = el("div", "v20b2-toolbar");
        refs.canvasFrame = el("div", "v20b2-canvas-frame");
        refs.canvas = el("canvas", "v20b2-stage-canvas is-square-lg");
        refs.canvas.width = CC_W;
        refs.canvas.height = CC_H;
        refs.canvasHint = el("div", "v20b2-canvas-hint");
        refs.canvasFrame.append(refs.canvas, refs.canvasHint);
        body.append(refs.playersBox, refs.toolbar, refs.canvasFrame);
        bindCheckersCanvasEvents(refs.canvas);
      } else if (gameType === "quoridor") {
        refs.hudBox = el("div", "v20b2-duel-hud");
        refs.raceBar = el("div", "v20b2-race-bar");
        refs.toolbar = el("div", "v20b2-toolbar");
        refs.touchBar = el("div", "v20b2-qd-touch-bar");
        refs.touchBar.hidden = true;
        refs.canvasFrame = el("div", "v20b2-canvas-frame");
        refs.canvas = el("canvas", "v20b2-stage-canvas is-square-lg");
        refs.canvas.width = QD_W;
        refs.canvas.height = QD_H;
        refs.canvasHint = el("div", "v20b2-canvas-hint");
        refs.canvasFrame.append(refs.canvas, refs.canvasHint);
        body.append(refs.hudBox, refs.raceBar, refs.toolbar, refs.touchBar, refs.canvasFrame);
        bindQuoridorCanvasEvents(refs.canvas);
      } else if (gameType === "mancala") {
        refs.hudBox = el("div", "v20b2-duel-hud");
        refs.fxBanner = el("div", "v20b2-fx-banner");
        refs.fxBanner.hidden = true;
        refs.canvasFrame = el("div", "v20b2-canvas-frame");
        refs.canvas = el("canvas", "v20b2-stage-canvas is-wide");
        refs.canvas.width = MC_W;
        refs.canvas.height = MC_H;
        refs.canvasHint = el("div", "v20b2-canvas-hint");
        refs.canvasFrame.append(refs.canvas, refs.canvasHint);
        refs.pitsBar = el("div", "v20b2-mc-pits-bar");
        body.append(refs.hudBox, refs.fxBanner, refs.canvasFrame, refs.pitsBar);
        bindMancalaCanvasEvents(refs.canvas);
      } else if (gameType === "dots_boxes") {
        refs.hudBox = el("div", "v20b2-duel-hud");
        refs.fxBanner = el("div", "v20b2-fx-banner is-combo");
        refs.fxBanner.hidden = true;
        refs.canvasFrame = el("div", "v20b2-canvas-frame");
        refs.canvas = el("canvas", "v20b2-stage-canvas is-square-md");
        refs.canvas.width = DB_W;
        refs.canvas.height = DB_H;
        refs.canvasHint = el("div", "v20b2-canvas-hint");
        refs.canvasFrame.append(refs.canvas, refs.canvasHint);
        body.append(refs.hudBox, refs.fxBanner, refs.canvasFrame);
        bindDotsBoxesCanvasEvents(refs.canvas);
      }

      shell = {
        gameType,
        root,
        header,
        headerPills,
        rulesToggleBtn,
        rulesDrawer,
        lobby,
        playWrap,
        finishBanner,
        summaryBar,
        summaryText,
        resignBtn,
        body,
        eventsList,
        refs,
      };
      return shell;
    }

    /* ---------- Shared Lobby & Active Chrome ---------- */

    function lobbyVisitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room?.is_player ? 1 : 0}:${room?.player_confirmed ? 1 : 0}:${room?.admin_room ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    function renderLobby(sh, room, gameType) {
      const meta = GAME_META[gameType];
      const opts = lobbyOpts[gameType];
      const visitors = Array.isArray(room?.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);

      sh.headerPills.replaceChildren(
        el("span", "v20b2-pill is-gold", meta.kind === "multi" ? `${meta.min}–${meta.max} 人棋局` : "1v1 星穹对决"),
        el("span", "v20b2-pill", "开局筹备"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v20b2-lobby-hero");
      hero.append(
        el("div", "v20b2-sec-title", `✦ ${meta.title} · 星穹对局厅`),
        el("p", "v20b2-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      if (gameType === "chinese_checkers") {
        const validCounts = meta.counts;
        const target = validCounts.includes(Number(opts.target_players)) ? Number(opts.target_players) : meta.def;
        opts.target_players = target;
        const aiCount = opts.fill_ai ? Math.max(0, target - seated.length) : 0;

        const seatsBox = el("div", "v20b2-card-box");
        const countText = opts.fill_ai
          ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
          : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
        const seatsHead = el("div", "v20b2-sec-head");
        seatsHead.append(
          el("h3", "v20b2-sec-title", "席位一览"),
          el("span", "v20b2-sec-meta", countText),
        );
        const seatsRow = el("div", "v20b2-lobby-seats");
        seated.forEach((v, idx) => {
          const chip = el("span", `v20b2-seat-chip${idx === 0 ? " is-host" : ""}`);
          chip.append(
            el("span", "v20b2-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
            el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
          );
          seatsRow.append(chip);
        });
        for (let i = 0; i < aiCount; i += 1) {
          const chip = el("span", "v20b2-seat-chip is-ai");
          const botLbl = i === 0 ? `${getBotName()} · 伴游 AI` : `星穹 AI #${i + 1}`;
          chip.append(el("span", "v20b2-seat-avatar", "AI"), el("span", "", botLbl));
          seatsRow.append(chip);
        }
        if (!seated.length && !aiCount) {
          seatsRow.append(el("span", "v20b2-muted", "等待首位星客入座…"));
        }
        seatsBox.append(seatsHead, seatsRow);
        sh.lobby.append(seatsBox);

        const controls = el("div", "v20b2-lobby-controls");
        const aiGroup = el("div", "v20b2-ctrl-group");
        aiGroup.append(el("span", "v20b2-ctrl-label", "AI 自动补位："));
        const aiBtn = el("button", `v20b2-btn v20b2-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
        aiBtn.type = "button";
        aiBtn.addEventListener("click", () => {
          opts.fill_ai = !opts.fill_ai;
          getSfx().click?.();
          invalidate(gameType);
          render();
        });
        aiGroup.append(aiBtn);

        const countGroup = el("div", "v20b2-ctrl-group");
        countGroup.append(el("span", "v20b2-ctrl-label", "星盘人数："));
        const seg = el("div", "v20b2-seg");
        validCounts.forEach((n) => {
          const btn = el("button", `v20b2-btn v20b2-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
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
      } else {
        // Duel game option selectors (Quoridor / Mancala / Dots & Boxes)
        const controls = el("div", "v20b2-lobby-controls");

        if (gameType === "mancala") {
          const seedGroup = el("div", "v20b2-ctrl-group");
          seedGroup.append(el("span", "v20b2-ctrl-label", "每坑星子："));
          const seg = el("div", "v20b2-seg");
          [
            { val: 4, label: "4 颗（标准 48 子）" },
            { val: 6, label: "6 颗（深局 72 子）" },
          ].forEach((item) => {
            const btn = el("button", `v20b2-btn v20b2-btn-sm${opts.seeds_per_pit === item.val ? " is-active" : ""}`, item.label);
            btn.type = "button";
            btn.addEventListener("click", () => {
              opts.seeds_per_pit = item.val;
              getSfx().click?.();
              invalidate(gameType);
              render();
            });
            seg.append(btn);
          });
          seedGroup.append(seg);
          controls.append(seedGroup);
        }

        if (gameType === "dots_boxes") {
          const sizeGroup = el("div", "v20b2-ctrl-group");
          sizeGroup.append(el("span", "v20b2-ctrl-label", "星格规格："));
          const seg = el("div", "v20b2-seg");
          [
            { val: 4, label: "4×4 快节奏（16 格）" },
            { val: 5, label: "5×5 标准盘（25 格）" },
          ].forEach((item) => {
            const btn = el("button", `v20b2-btn v20b2-btn-sm${opts.size === item.val ? " is-active" : ""}`, item.label);
            btn.type = "button";
            btn.addEventListener("click", () => {
              opts.size = item.val;
              getSfx().click?.();
              invalidate(gameType);
              render();
            });
            seg.append(btn);
          });
          sizeGroup.append(seg);
          controls.append(sizeGroup);
        }

        const firstGroup = el("div", "v20b2-ctrl-group");
        firstGroup.append(el("span", "v20b2-ctrl-label", "开局先手："));
        const fSeg = el("div", "v20b2-seg");
        [
          { val: "human", label: "我方先手" },
          { val: "bot", label: `${shortName(getBotName(), 5)}先手` },
        ].forEach((item) => {
          const btn = el("button", `v20b2-btn v20b2-btn-sm${opts.first_player === item.val ? " is-active" : ""}`, item.label);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.first_player = item.val;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          fSeg.append(btn);
        });
        firstGroup.append(fSeg);
        controls.append(firstGroup);
        sh.lobby.append(controls);
      }

      const actions = el("div", "v20b2-lobby-actions");
      if (!room?.is_player && !room?.admin_room) {
        const cap = Number(room?.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v20b2-btn v20b2-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room?.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = gameType !== "chinese_checkers" || opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v20b2-btn v20b2-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room?.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room?.is_player) {
        actions.append(
          el("span", "v20b2-muted", room?.player_confirmed ? "入座玩家席后即可开启对局" : "请先在聊天窗口确认身份后再入座"),
        );
      } else if (!enough) {
        actions.append(el("span", "v20b2-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }
      sh.lobby.append(actions);
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const isMulti = gameType === "chinese_checkers";
      const myTurn = isMulti ? canMultiHumanAct(room, g) : canDuelHumanAct(room, g);

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v20b2-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });

      const isClosed = room.status === "closed";
      const isRematchPending = room.status === "rematch_pending";
      const isDone = Boolean(g.finished || room.status === "finished" || isRematchPending || isClosed);

      if (isDone) {
        sh.headerPills.append(
          el("span", "v20b2-pill is-gold", isClosed ? "房间已关闭" : (isRematchPending ? "等待再来一局…" : "对局已结束")),
        );
      } else if (myTurn) {
        sh.headerPills.append(el("span", "v20b2-pill is-cinnabar", "✦ 轮到你行动"));
      } else if (isMulti) {
        const players = Array.isArray(g.players) ? g.players : [];
        const cur = players.find((p) => p.id === g.current_turn_player_id);
        if (cur) sh.headerPills.append(el("span", "v20b2-pill is-info", `当前：${shortName(cur.name, 6)}`));
      } else {
        sh.headerPills.append(el("span", "v20b2-pill is-rose", `${shortName(getBotName(), 6)}思考中…`));
      }

      // Finish Banner
      if (isDone) {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        let headline = "✦ 对局圆满收官！";
        if (isMulti) {
          const players = Array.isArray(g.players) ? g.players : [];
          const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
          const winners = players.filter((p) => wids.includes(p.id));
          if (g.winner === "draw" || winners.length > 1) {
            headline = `⚖ 双方平分秋色${winners.length ? `（${winners.map((w) => w.name).join("、")}）` : ""}！`;
          } else if (winners.length === 1) {
            headline = winners[0].id === g.viewer_id
              ? `♛ 恭喜 ${winners[0].name} 赢得星盘大捷！`
              : `♛ ${winners[0].name} 率先归巢夺魁！`;
          }
        } else if (g.winner === "human") {
          headline = `♛ 胜利！你击败了${getBotName()}！`;
        } else if (g.winner === "bot") {
          headline = `✦ ${getBotName()}险胜一筹，再战一局？`;
        } else if (g.winner === "draw") {
          headline = "⚖ 旗鼓相当，本局战成平局！";
        }

        const copy = el("div", "v20b2-banner-finish-copy");
        copy.append(
          el("div", "v20b2-banner-finish-title", headline),
          el("div", "v20b2-banner-finish-sub", g.status_text || (isClosed ? "本房间已关闭。" : "点击右侧按钮快速再来一局。")),
        );
        sh.finishBanner.append(copy);
        if (!isClosed) {
          const rematchBtn = el(
            "button",
            "v20b2-btn v20b2-btn-primary",
            isRematchPending ? "已申请再来一局…" : "再来一局",
          );
          rematchBtn.type = "button";
          rematchBtn.disabled = busy || !room?.is_player || room.status !== "finished";
          rematchBtn.addEventListener("click", () => rematchMatch(gameType));
          sh.finishBanner.append(rematchBtn);
        }
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryBar.classList.toggle("is-my-turn", myTurn);
      sh.summaryText.textContent = g.status_text || "星穹对局进行中…";

      // Resign button visibility & two-click confirmation text
      const viewerResigned = isMulti && Boolean(
        (g.players || []).find((p) => p.id === g.viewer_id)?.resigned,
      );
      const canResign = Boolean(
        room?.is_player && !isDone && !viewerResigned,
      );
      sh.resignBtn.hidden = !canResign;
      sh.resignBtn.disabled = busy;
      sh.resignBtn.textContent = resignConfirm[gameType] ? "再次点击确认认输" : "认输";

      // Chronicle Events Footer (engine field is `events`)
      sh.eventsList.replaceChildren();
      const evs = Array.isArray(g.events) ? g.events.slice(-10).reverse() : [];
      if (!evs.length) {
        sh.eventsList.append(el("span", "v20b2-muted", "对局刚刚启幕，暂无动态…"));
      } else {
        evs.forEach((ev) => {
          const txt = typeof ev === "string" ? ev : (ev?.text || "");
          if (txt) sh.eventsList.append(el("div", "v20b2-event-row", txt));
        });
      }
    }

    /* ========================================================================
       GAME 1: CHINESE CHECKERS (中国跳棋 · 121-Node 6-Point Star)
       ======================================================================== */

    function ccScreenPos(nx, ny) {
      return {
        x: nx * CC_W,
        y: ny * CC_H,
      };
    }

    function ccBuildIndex(nodes) {
      ccNodeByKey = new Map();
      (nodes || []).forEach((n) => {
        const p = ccScreenPos(Number(n.x), Number(n.y));
        ccNodeByKey.set(`${n.q},${n.r}`, { ...n, sx: p.x, sy: p.y });
      });
      if (!ccAdjacency && ccNodeByKey.size === 121) {
        const pairs = [];
        const seen = new Set();
        ccNodeByKey.forEach((node, key) => {
          for (let i = 0; i < CC_HEX_DIRS.length; i += 1) {
            const nq = node.q + CC_HEX_DIRS[i][0];
            const nr = node.r + CC_HEX_DIRS[i][1];
            const nKey = `${nq},${nr}`;
            if (!ccNodeByKey.has(nKey)) continue;
            const pairKey = key < nKey ? `${key}|${nKey}` : `${nKey}|${key}`;
            if (seen.has(pairKey)) continue;
            seen.add(pairKey);
            pairs.push([key, nKey]);
          }
        });
        ccAdjacency = pairs;
      }
    }

    function ccHitNode(px, py) {
      let bestKey = "";
      let bestDist = 17.5;
      ccNodeByKey.forEach((node, key) => {
        const d = Math.hypot(px - node.sx, py - node.sy);
        if (d < bestDist) {
          bestDist = d;
          bestKey = key;
        }
      });
      return bestKey;
    }

    function ccDrawExpandedPolygon(ctx, pts, expandPx) {
      if (!pts || pts.length < 3) return;
      let cx = 0;
      let cy = 0;
      pts.forEach((p) => { cx += p.x; cy += p.y; });
      cx /= pts.length;
      cy /= pts.length;

      const out = pts.map((p) => {
        const dx = p.x - cx;
        const dy = p.y - cy;
        const len = Math.hypot(dx, dy) || 1;
        return { x: p.x + (dx / len) * expandPx, y: p.y + (dy / len) * expandPx };
      });

      ctx.beginPath();
      for (let i = 0; i < out.length; i += 1) {
        const prev = out[(i - 1 + out.length) % out.length];
        const cur = out[i];
        const next = out[(i + 1) % out.length];
        const v1x = prev.x - cur.x;
        const v1y = prev.y - cur.y;
        const v2x = next.x - cur.x;
        const v2y = next.y - cur.y;
        const l1 = Math.hypot(v1x, v1y) || 1;
        const l2 = Math.hypot(v2x, v2y) || 1;
        const cr = Math.min(14, l1 * 0.25, l2 * 0.25);
        const p1x = cur.x + (v1x / l1) * cr;
        const p1y = cur.y + (v1y / l1) * cr;
        const p2x = cur.x + (v2x / l2) * cr;
        const p2y = cur.y + (v2y / l2) * cr;
        if (i === 0) ctx.moveTo(p1x, p1y);
        else ctx.lineTo(p1x, p1y);
        ctx.quadraticCurveTo(cur.x, cur.y, p2x, p2y);
      }
      ctx.closePath();
    }

    function ccDrawMarble(ctx, x, y, radius, palette, isLight, opts = {}) {
      const lift = opts.lift || 0;
      const drawY = y - lift;

      // Ground shadow
      ctx.save();
      ctx.beginPath();
      const shadowScale = 1 + lift * 0.015;
      ctx.ellipse(x + 1.5, y + radius * 0.34, radius * 0.92 * shadowScale, radius * 0.62 * shadowScale, 0, 0, Math.PI * 2);
      ctx.fillStyle = isLight ? "rgba(24, 32, 52, 0.26)" : "rgba(0, 0, 0, 0.56)";
      ctx.fill();

      // Glossy glass-sphere body gradient
      const grad = ctx.createRadialGradient(
        x - radius * 0.34,
        drawY - radius * 0.34,
        radius * 0.12,
        x,
        drawY,
        radius,
      );
      grad.addColorStop(0, palette.hi);
      grad.addColorStop(0.42, palette.main);
      grad.addColorStop(0.88, palette.deep);
      grad.addColorStop(1, isLight ? "#1e293b" : "#050914");

      ctx.beginPath();
      ctx.arc(x, drawY, radius, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();

      // Rim bevel
      ctx.lineWidth = opts.selected ? 2.2 : 1.1;
      ctx.strokeStyle = opts.selected ? "#fef08a" : (isLight ? "rgba(255, 255, 255, 0.55)" : "rgba(255, 255, 255, 0.34)");
      ctx.stroke();

      // Crisp glass specular sheen (top-left)
      ctx.beginPath();
      ctx.ellipse(x - radius * 0.32, drawY - radius * 0.34, radius * 0.32, radius * 0.19, -0.58, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255, 255, 255, 0.72)";
      ctx.fill();

      // Secondary tiny caustic bounce (bottom-right)
      ctx.beginPath();
      ctx.arc(x + radius * 0.28, drawY + radius * 0.34, radius * 0.14, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255, 255, 255, 0.28)";
      ctx.fill();

      ctx.restore();
    }

    function drawCheckersCanvas(now) {
      if (!shell || shell.gameType !== "chinese_checkers") return;
      const room = host.getRoom?.();
      const g = room?.game;
      const canvas = shell.refs?.canvas;
      if (!g || !canvas) return;
      const ctx = prepCanvas(canvas, CC_W, CC_H);
      if (!ctx) return;

      const light = isLightTheme();
      const nodes = Array.isArray(g.nodes) ? g.nodes : [];
      ccBuildIndex(nodes);

      // 1. Starlight Observatory Astrolabe Backdrop
      const bgGrad = ctx.createRadialGradient(CC_W * 0.5, CC_H * 0.45, 24, CC_W * 0.5, CC_H * 0.5, CC_W * 0.58);
      if (light) {
        bgGrad.addColorStop(0, "#fdf9ef");
        bgGrad.addColorStop(0.65, "#f2e8d4");
        bgGrad.addColorStop(1, "#e2d4b8");
      } else {
        bgGrad.addColorStop(0, "#101a36");
        bgGrad.addColorStop(0.62, "#080f24");
        bgGrad.addColorStop(1, "#040712");
      }
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, CC_W, CC_H);

      // Engraved observatory astrolabe rings & degree ticks
      ctx.save();
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.18)" : "rgba(207, 169, 98, 0.15)";
      ctx.lineWidth = 1;
      [288, 266, 152].forEach((rad) => {
        ctx.beginPath();
        ctx.arc(CC_W / 2, CC_H / 2, rad, 0, Math.PI * 2);
        ctx.stroke();
      });
      for (let d = 0; d < 72; d += 1) {
        const ang = (d * Math.PI * 2) / 72;
        const r1 = d % 6 === 0 ? 276 : 282;
        const r2 = 288;
        ctx.beginPath();
        ctx.moveTo(CC_W / 2 + Math.cos(ang) * r1, CC_H / 2 + Math.sin(ang) * r1);
        ctx.lineTo(CC_W / 2 + Math.cos(ang) * r2, CC_H / 2 + Math.sin(ang) * r2);
        ctx.stroke();
      }
      ctx.restore();

      // 2. Central Hexagon + 6 Colored Star-Triangle Corner Zones
      const players = Array.isArray(g.players) ? g.players : [];
      const activeCorners = new Map();
      players.forEach((p) => { activeCorners.set(p.corner, p); });
      const viewerPlayer = players.find((p) => p.id === g.viewer_id) || null;
      const viewerTargetCorner = viewerPlayer ? viewerPlayer.target_corner : -1;

      const centerPts = CC_CENTER_HEX_VERTS
        .map(([q, r]) => ccNodeByKey.get(`${q},${r}`))
        .filter(Boolean)
        .map((n) => ({ x: n.sx, y: n.sy }));
      if (centerPts.length === 6) {
        ccDrawExpandedPolygon(ctx, centerPts, 17);
        ctx.fillStyle = light ? "rgba(255, 250, 238, 0.72)" : "rgba(13, 21, 44, 0.84)";
        ctx.fill();
        ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.40)" : "rgba(207, 169, 98, 0.36)";
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      for (let z = 0; z < 6; z += 1) {
        const triVerts = CC_CORNER_VERTS[z]
          .map(([q, r]) => ccNodeByKey.get(`${q},${r}`))
          .filter(Boolean)
          .map((n) => ({ x: n.sx, y: n.sy }));
        if (triVerts.length !== 3) continue;
        const pal = CC_ZONE_PALETTE[z];
        const isViewerGoal = z === viewerTargetCorner;
        ccDrawExpandedPolygon(ctx, triVerts, 17);
        ctx.fillStyle = light ? pal.tintLight : pal.tintDark;
        ctx.fill();
        ctx.strokeStyle = isViewerGoal ? "#f5d896" : pal.stroke;
        ctx.lineWidth = isViewerGoal ? 2.2 : 1.3;
        if (isViewerGoal) ctx.setLineDash([6, 4]);
        ctx.stroke();
        ctx.setLineDash([]);

        // Corner label near outer tip
        const tip = triVerts[0];
        const dx = tip.x - CC_W / 2;
        const dy = tip.y - CC_H / 2;
        const len = Math.hypot(dx, dy) || 1;
        const lx = tip.x + (dx / len) * 23;
        const ly = tip.y + (dy / len) * 23;
        const ownerP = activeCorners.get(z);
        ctx.save();
        ctx.font = "700 11px system-ui, -apple-system, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = isViewerGoal ? (light ? "#7e5918" : "#f7dfa6") : (light ? "#3f4b68" : "#cbd5e1");
        let cornerTxt = ownerP ? shortName(ownerP.name, 5) : pal.label;
        if (isViewerGoal) cornerTxt = `★ 目标 (${cornerTxt})`;
        ctx.fillText(cornerTxt, clamp(lx, 46, CC_W - 46), clamp(ly, 15, CC_H - 15));
        ctx.restore();
      }

      // 3. Exact 121-node Hex Lattice Threads
      if (ccAdjacency) {
        ctx.save();
        ctx.strokeStyle = light ? "rgba(110, 92, 60, 0.22)" : "rgba(207, 169, 98, 0.17)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let i = 0; i < ccAdjacency.length; i += 1) {
          const a = ccNodeByKey.get(ccAdjacency[i][0]);
          const b = ccNodeByKey.get(ccAdjacency[i][1]);
          if (!a || !b) continue;
          ctx.moveTo(a.sx, a.sy);
          ctx.lineTo(b.sx, b.sy);
        }
        ctx.stroke();
        ctx.restore();
      }

      // 4. Last Move Trail (faint glowing arc so players see previous move)
      const lm = g.last_move;
      if (lm && Array.isArray(lm.path) && lm.path.length >= 2) {
        ctx.save();
        ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.42)" : "rgba(245, 216, 150, 0.36)";
        ctx.lineWidth = 2.4;
        ctx.setLineDash([5, 5]);
        for (let i = 0; i < lm.path.length - 1; i += 1) {
          const a = ccNodeByKey.get(`${lm.path[i][0]},${lm.path[i][1]}`);
          const b = ccNodeByKey.get(`${lm.path[i + 1][0]},${lm.path[i + 1][1]}`);
          if (!a || !b) continue;
          const mx = (a.sx + b.sx) / 2;
          const my = (a.sy + b.sy) / 2 - (lm.is_jump ? 14 : 0);
          ctx.beginPath();
          ctx.moveTo(a.sx, a.sy);
          ctx.quadraticCurveTo(mx, my, b.sx, b.sy);
          ctx.stroke();
        }
        ctx.setLineDash([]);
        ctx.restore();
      }

      // 5. Empty Sockets
      const canAct = canMultiHumanAct(room, g);
      const legalByMarble = g.legal_moves_by_marble || {};
      const selectedMoves = (canAct && ccSelectedKey && Array.isArray(legalByMarble[ccSelectedKey]))
        ? legalByMarble[ccSelectedKey]
        : [];
      const destMap = new Map();
      selectedMoves.forEach((mv) => {
        if (Array.isArray(mv.to) && mv.to.length === 2) {
          destMap.set(`${mv.to[0]},${mv.to[1]}`, mv);
        }
      });

      if (ccAnim && Array.isArray(ccAnim.path) && ccAnim.path.length >= 2) {
        if (Math.max(0, now - ccAnim.startTs) >= (ccAnim.path.length - 1) * ccAnim.hopMs) {
          ccAnim = null;
        }
      }

      const animHideDestKey = ccAnim
        ? `${ccAnim.path[ccAnim.path.length - 1][0]},${ccAnim.path[ccAnim.path.length - 1][1]}`
        : "";

      ccNodeByKey.forEach((node) => {
        const zPal = node.zone !== null && node.zone !== undefined ? CC_ZONE_PALETTE[node.zone] : null;
        ctx.beginPath();
        ctx.arc(node.sx, node.sy, 7.2, 0, Math.PI * 2);
        ctx.fillStyle = light ? "rgba(218, 206, 182, 0.92)" : "rgba(5, 9, 22, 0.90)";
        ctx.fill();
        ctx.lineWidth = 1.1;
        ctx.strokeStyle = zPal
          ? zPal.stroke
          : (light ? "rgba(130, 108, 68, 0.35)" : "rgba(207, 169, 98, 0.30)");
        ctx.stroke();
      });

      // 6. Legal Destinations Highlight (Single-Step Cyan vs Chain-Jump Glowing Gold)
      const pulse = 0.5 + 0.5 * Math.sin(now * 0.0055);
      destMap.forEach((mv, dKey) => {
        const dn = ccNodeByKey.get(dKey);
        if (!dn) return;
        const isHov = dKey === ccHoverKey;
        const isJump = Boolean(mv.is_jump);
        ctx.save();

        // Outer breathing halo
        const ringR = (isHov ? 14.5 : 12.2) + pulse * 1.6;
        ctx.beginPath();
        ctx.arc(dn.sx, dn.sy, ringR, 0, Math.PI * 2);
        if (isJump) {
          ctx.fillStyle = isHov ? "rgba(245, 208, 102, 0.34)" : "rgba(245, 208, 102, 0.18)";
          ctx.strokeStyle = isHov ? "#fef08a" : "#f59e0b";
        } else {
          ctx.fillStyle = isHov ? "rgba(56, 189, 248, 0.32)" : "rgba(56, 189, 248, 0.16)";
          ctx.strokeStyle = isHov ? "#bae6fd" : "#38bdf8";
        }
        ctx.fill();
        ctx.lineWidth = isHov ? 2.4 : 1.7;
        ctx.stroke();

        // Inner dot or multi-hop badge
        if (isJump && mv.hops >= 2) {
          ctx.font = "800 10px system-ui, sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = light ? "#78350f" : "#fef08a";
          ctx.fillText(`×${mv.hops}`, dn.sx, dn.sy);
        } else {
          ctx.beginPath();
          ctx.arc(dn.sx, dn.sy, isJump ? 4.2 : 3.6, 0, Math.PI * 2);
          ctx.fillStyle = isJump ? "#f59e0b" : "#38bdf8";
          ctx.fill();
        }
        ctx.restore();
      });

      // 7. Glossy Glass-Sphere Marbles
      ccNodeByKey.forEach((node, key) => {
        if (!node.owner) return;
        if (key === animHideDestKey) return; // animated marble drawn separately in flight!
        const pal = CC_COLOR_MAP[node.color] || CC_ZONE_PALETTE[0];
        const isSelected = key === ccSelectedKey;
        const isMovable = canAct && Boolean(legalByMarble[key]?.length);
        const isHoveredMovable = isMovable && key === ccHoverKey && !isSelected;

        // Subtle movable breath ring when player hasn't selected yet
        if (isMovable && !ccSelectedKey && !isLite()) {
          ctx.beginPath();
          ctx.arc(node.sx, node.sy, 13.6 + pulse * 1.2, 0, Math.PI * 2);
          ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.45)" : "rgba(247, 223, 166, 0.38)";
          ctx.lineWidth = 1.4;
          ctx.stroke();
        }
        if (isSelected) {
          ctx.beginPath();
          ctx.arc(node.sx, node.sy, 15.2 + pulse * 1.8, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(250, 204, 21, 0.22)";
          ctx.fill();
          ctx.strokeStyle = "#fef08a";
          ctx.lineWidth = 2.4;
          ctx.stroke();
        } else if (isHoveredMovable) {
          ctx.beginPath();
          ctx.arc(node.sx, node.sy, 14.4, 0, Math.PI * 2);
          ctx.strokeStyle = "#f7dfa6";
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        ccDrawMarble(ctx, node.sx, node.sy, isSelected ? 11.4 : 10.6, pal, light, {
          selected: isSelected,
          lift: isSelected ? 3.5 : (isHoveredMovable ? 1.8 : 0),
        });
      });

      // 8. Glowing Gold Chain-Jump Hop Arcs on Hover Preview
      const hoveredMove = ccHoverKey ? destMap.get(ccHoverKey) : null;
      if (hoveredMove && Array.isArray(hoveredMove.path) && hoveredMove.path.length >= 2) {
        const pts = hoveredMove.path
          .map(([q, r]) => ccNodeByKey.get(`${q},${r}`))
          .filter(Boolean);
        if (pts.length >= 2) {
          ctx.save();
          const isJump = Boolean(hoveredMove.is_jump);
          ctx.strokeStyle = isJump ? "#facc15" : "#38bdf8";
          ctx.lineWidth = 3;
          ctx.lineCap = "round";
          ctx.shadowColor = isJump ? "rgba(250, 204, 21, 0.85)" : "rgba(56, 189, 248, 0.75)";
          ctx.shadowBlur = 10;

          for (let i = 0; i < pts.length - 1; i += 1) {
            const a = pts[i];
            const b = pts[i + 1];
            const mx = (a.sx + b.sx) / 2;
            const my = (a.sy + b.sy) / 2 - (isJump ? 22 : 4);
            ctx.beginPath();
            ctx.moveTo(a.sx, a.sy);
            ctx.quadraticCurveTo(mx, my, b.sx, b.sy);
            ctx.stroke();

            // Intermediate bounce beacon
            if (i > 0) {
              ctx.beginPath();
              ctx.arc(a.sx, a.sy, 5, 0, Math.PI * 2);
              ctx.fillStyle = "#fef08a";
              ctx.fill();
            }
          }
          ctx.restore();
        }
      }

      // 9. Active Multi-Hop Bounce Animation
      if (ccAnim && Array.isArray(ccAnim.path) && ccAnim.path.length >= 2) {
        const hops = ccAnim.path.length - 1;
        const elapsed = Math.max(0, now - ccAnim.startTs);
        const totalMs = hops * ccAnim.hopMs;
        if (elapsed >= totalMs) {
          ccAnim = null;
        } else {
          const hopIdx = clamp(Math.floor(elapsed / ccAnim.hopMs), 0, hops - 1);
          const segT = clamp((elapsed - hopIdx * ccAnim.hopMs) / ccAnim.hopMs, 0, 1);
          const a = ccNodeByKey.get(`${ccAnim.path[hopIdx][0]},${ccAnim.path[hopIdx][1]}`);
          const b = ccNodeByKey.get(`${ccAnim.path[hopIdx + 1][0]},${ccAnim.path[hopIdx + 1][1]}`);
          if (a && b) {
            const bx = a.sx + (b.sx - a.sx) * segT;
            const by = a.sy + (b.sy - a.sy) * segT;
            const lift = Math.sin(segT * Math.PI) * (ccAnim.isJump ? 22 : 6);

            // Golden hop ribbon behind marble
            ctx.save();
            ctx.strokeStyle = "rgba(250, 204, 21, 0.72)";
            ctx.lineWidth = 2.6;
            for (let i = 0; i <= hopIdx; i += 1) {
              const p1 = ccNodeByKey.get(`${ccAnim.path[i][0]},${ccAnim.path[i][1]}`);
              const p2 = i < hopIdx ? ccNodeByKey.get(`${ccAnim.path[i + 1][0]},${ccAnim.path[i + 1][1]}`) : { sx: bx, sy: by };
              if (!p1 || !p2) continue;
              ctx.beginPath();
              ctx.moveTo(p1.sx, p1.sy);
              ctx.lineTo(p2.sx, p2.sy);
              ctx.stroke();
            }
            ctx.restore();

            const pal = CC_COLOR_MAP[ccAnim.color] || CC_ZONE_PALETTE[0];
            ccDrawMarble(ctx, bx, by, 11.4, pal, light, { selected: true, lift });
          }
        }
      }
    }

    function ccUpdateHint(room, g) {
      const hintEl = shell?.refs?.canvasHint;
      if (!hintEl) return;
      hintEl.className = "v20b2-canvas-hint";
      if (g.finished) {
        hintEl.textContent = "本局中国跳棋已结束，可点击上方「再来一局」。";
        return;
      }
      if (!canMultiHumanAct(room, g)) {
        hintEl.textContent = room?.is_player ? "等待当前回合玩家完成跳棋行动…" : "当前为观战视角";
        return;
      }
      const legalByMarble = g.legal_moves_by_marble || {};
      if (!ccSelectedKey) {
        hintEl.textContent = "点击己方任意发光星珠，查看所有单步与多连跳落点。";
        return;
      }
      const moves = legalByMarble[ccSelectedKey] || [];
      const hov = ccHoverKey ? moves.find((m) => `${m.to[0]},${m.to[1]}` === ccHoverKey) : null;
      if (hov) {
        hintEl.classList.add("is-ok");
        hintEl.textContent = hov.is_jump
          ? `✦ 飞跳落点 (${hov.to[0]}, ${hov.to[1]}) · ${hov.hops} 连跳！点击立即跃迁`
          : `单步移动至 (${hov.to[0]}, ${hov.to[1]}) · 点击落子`;
        return;
      }
      const jumpCnt = moves.filter((m) => m.is_jump).length;
      const stepCnt = moves.length - jumpCnt;
      hintEl.textContent = `已选星珠 (${ccSelectedKey})：${stepCnt} 个单步 · ${jumpCnt} 个飞跳落点（悬停金色光圈可预览完整跳桥轨迹）`;
    }

    function bindCheckersCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (event) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "chinese_checkers") return;
        const pt = canvasPoint(canvas, event, CC_W, CC_H);
        if (!pt) return;
        const hit = ccHitNode(pt.x, pt.y);
        if (hit !== ccHoverKey) {
          ccHoverKey = hit;
          ccUpdateHint(room, g);
          drawCheckersCanvas(performance.now());
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (!ccHoverKey) return;
        ccHoverKey = "";
        const room = host.getRoom?.();
        if (room?.game && room.game_type === "chinese_checkers") {
          ccUpdateHint(room, room.game);
          drawCheckersCanvas(performance.now());
        }
      });

      canvas.addEventListener("click", (event) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "chinese_checkers") return;
        if (!canMultiHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, CC_W, CC_H);
        if (!pt) return;
        const hitKey = ccHitNode(pt.x, pt.y);
        if (!hitKey) return;

        const legalByMarble = g.legal_moves_by_marble || {};
        // 1. If a marble is already selected and clicked node is a legal destination -> execute move!
        if (ccSelectedKey && Array.isArray(legalByMarble[ccSelectedKey])) {
          const mv = legalByMarble[ccSelectedKey].find(
            (m) => Array.isArray(m.to) && `${m.to[0]},${m.to[1]}` === hitKey,
          );
          if (mv) {
            const [sq, sr] = ccSelectedKey.split(",").map(Number);
            ccSelectedKey = "";
            ccHoverKey = "";
            getSfx().click?.();
            postAction(
              { action: "move", from: [sq, sr], to: mv.to, path: mv.path },
              "跳棋落子失败",
            );
            return;
          }
        }

        // 2. Clicking the same selected marble deselects it
        if (hitKey === ccSelectedKey) {
          ccSelectedKey = "";
          getSfx().click?.();
          invalidate("chinese_checkers");
          render();
          return;
        }

        // 3. Clicking any movable own marble selects it
        if (Array.isArray(legalByMarble[hitKey]) && legalByMarble[hitKey].length > 0) {
          ccSelectedKey = hitKey;
          getSfx().click?.();
          invalidate("chinese_checkers");
          render();
        }
      });
    }

    function renderChineseCheckers(sh, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.chinese_checkers.fill_ai}:${lobbyOpts.chinese_checkers.target_players}:${busy}`;
        if (renderKeys.chinese_checkers === key) return;
        renderKeys.chinese_checkers = key;
        renderLobby(sh, room, "chinese_checkers");
        return;
      }

      maybeCelebrate(room, g);

      // Detect new move -> launch smooth multi-hop bounce animation
      const lm = g.last_move;
      const lmSig = lm ? `${g.move_count}:${lm.from?.[0]},${lm.from?.[1]}->${lm.to?.[0]},${lm.to?.[1]}` : `0`;
      if (lmSig !== ccLastMoveSig) {
        const prevSig = ccLastMoveSig;
        ccLastMoveSig = lmSig;
        ccSelectedKey = "";
        if (prevSig && lm && Array.isArray(lm.path) && lm.path.length >= 2 && !isLite()) {
          const actorObj = (g.players || []).find((p) => p.id === lm.actor);
          const hopMs = lm.is_jump ? clamp(210 - (lm.hops || 1) * 14, 125, 210) : 165;
          ccAnim = {
            path: lm.path,
            isJump: Boolean(lm.is_jump),
            color: actorObj?.color || "crimson",
            startTs: performance.now(),
            hopMs,
          };
        }
      }

      // Clear stale selection if no longer legal
      const legalByMarble = g.legal_moves_by_marble || {};
      if (ccSelectedKey && (!canMultiHumanAct(room, g) || !legalByMarble[ccSelectedKey]?.length)) {
        ccSelectedKey = "";
      }

      const players = Array.isArray(g.players) ? g.players : [];
      const rKey = [
        room.room_id || "",
        room.status,
        room.is_player ? 1 : 0,
        g.viewer_id || "",
        g.can_act ? 1 : 0,
        g.move_count,
        g.current_turn_player_id,
        g.finished,
        g.winner,
        ccSelectedKey,
        resignConfirm.chinese_checkers,
        busy,
        players.map((p) => `${p.id}:${p.in_target}:${p.resigned ? 1 : 0}`).join(","),
      ].join("|");

      if (renderKeys.chinese_checkers !== rKey) {
        renderKeys.chinese_checkers = rKey;
        renderCommonActiveChrome(sh, room, g, "chinese_checkers", [
          { text: `${players.length} 人星盘`, cls: "is-gold" },
          { text: `第 ${g.move_count || 0} 步` },
        ]);

        // Player progress cards (2 / 3 / 4 / 6 seats)
        const refs = sh.refs;
        refs.playersBox.replaceChildren();
        players.forEach((p) => {
          const isViewer = p.id === g.viewer_id;
          const card = el(
            "div",
            `v20b2-cc-card${p.is_current ? " is-current" : ""}${isViewer ? " is-viewer" : ""}${p.resigned ? " is-resigned" : ""}`,
          );
          const top = el("div", "v20b2-cc-card-top");
          const nm = el("span", "v20b2-cc-name");
          nm.append(
            el("span", `v20b2-marble-dot is-${p.color || "crimson"}`),
            el("span", "", `${shortName(p.name, 7)}${isViewer ? " (你)" : ""}`),
          );
          const badgeTxt = p.resigned ? "已退" : (p.is_ai ? "AI" : (p.is_current ? "行棋" : `${p.color_label || ""}`));
          top.append(nm, el("span", `v20b2-pill${p.is_current ? " is-gold" : ""}`, badgeTxt));

          const meta = el("div", "v20b2-cc-meta");
          meta.append(
            el("span", "", `归巢 ${p.in_target ?? 0}/10`),
            el("span", "", `推进 ${p.progress ?? 0}`),
          );

          const pips = el("div", "v20b2-cc-pips");
          const inT = clamp(Number(p.in_target || 0), 0, 10);
          for (let i = 0; i < 10; i += 1) {
            pips.append(el("span", `v20b2-cc-pip${i < inT ? ` is-filled is-${p.color || "crimson"}` : ""}`));
          }
          card.append(top, meta, pips);
          refs.playersBox.append(card);
        });

        // Toolbar
        refs.toolbar.replaceChildren();
        const leftG = el("div", "v20b2-toolbar-group");
        leftG.append(
          el("span", "v20b2-pill is-info", "● 蓝圈 = 单步"),
          el("span", "v20b2-pill is-gold", "★ 金圈 = 连环飞跳"),
        );
        const rightG = el("div", "v20b2-toolbar-group");
        if (ccSelectedKey) {
          const clrBtn = el("button", "v20b2-btn v20b2-btn-xs", "取消选中");
          clrBtn.type = "button";
          clrBtn.addEventListener("click", () => {
            ccSelectedKey = "";
            getSfx().click?.();
            invalidate("chinese_checkers");
            render();
          });
          rightG.append(clrBtn);
        }
        refs.toolbar.append(leftG, rightG);

        refs.canvas.classList.toggle("is-disabled", !canMultiHumanAct(room, g));
        ccUpdateHint(room, g);
      }

      drawCheckersCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ========================================================================
       GAME 2: QUORIDOR (步步为营 · 9×9 Architectural Labyrinth)
       ======================================================================== */

    function qdCellCenter(r, c) {
      return {
        x: QD_PAD + (c + 0.5) * QD_STEP,
        y: QD_PAD + (r + 0.5) * QD_STEP,
      };
    }

    function qdWallRect(orient, wr, wc) {
      const thick = QD_GROOVE - 1.5;
      const len = QD_STEP * 2 - QD_GROOVE;
      if (orient === "H") {
        const x = QD_PAD + wc * QD_STEP + QD_GROOVE / 2;
        const y = QD_PAD + (wr + 1) * QD_STEP - thick / 2;
        return { x, y, w: len, h: thick };
      }
      const x = QD_PAD + (wc + 1) * QD_STEP - thick / 2;
      const y = QD_PAD + wr * QD_STEP + QD_GROOVE / 2;
      return { x, y, w: thick, h: len };
    }

    function qdBuildWallSets(g) {
      const hSet = new Set();
      const vSet = new Set();
      (g.h_walls || []).forEach(([r, c]) => hSet.add(`${r},${c}`));
      (g.v_walls || []).forEach(([r, c]) => vSet.add(`${r},${c}`));
      const legalSet = new Set();
      (g.legal_walls || []).forEach((w) => {
        legalSet.add(`${w.orientation}:${w.row}:${w.col}`);
      });
      return { hSet, vSet, legalSet };
    }

    function qdCheckWallLegality(g, orient, wr, wc, sets) {
      if ((g.walls_left?.human ?? 0) <= 0) {
        return { valid: false, reason: "己方 10 堵星墙已全部用完，请切换为「移动棋子」" };
      }
      if (wr < 0 || wr > 7 || wc < 0 || wc > 7) {
        return { valid: false, reason: "墙体坐标超出迷宫交点范围" };
      }
      if (sets.legalSet.has(`${orient}:${wr}:${wc}`)) {
        const dirZh = orient === "H" ? "水平墙 H" : "竖直墙 V";
        return { valid: true, reason: `合法墙位 · 点击筑起${dirZh} (${wr}, ${wc})` };
      }
      const k = `${wr},${wc}`;
      if (sets.hSet.has(k) || sets.vSet.has(k)) {
        return { valid: false, reason: "该交点已存在墙体，不可重叠或交叉" };
      }
      if (orient === "H" && (sets.hSet.has(`${wr},${wc - 1}`) || sets.hSet.has(`${wr},${wc + 1}`))) {
        return { valid: false, reason: "与相邻水平墙发生重叠" };
      }
      if (orient === "V" && (sets.vSet.has(`${wr - 1},${wc}`) || sets.vSet.has(`${wr + 1},${wc}`))) {
        return { valid: false, reason: "与相邻竖直墙发生重叠" };
      }
      return { valid: false, reason: "禁止完全封死己方或对手通往底线的生路！" };
    }

    function qdDrawPawn(ctx, cx, cy, isHuman, light, lift = 0) {
      const r = 16.5;
      const dy = cy - lift;
      ctx.save();
      // Drop shadow
      ctx.beginPath();
      ctx.ellipse(cx + 1.5, cy + r * 0.42, r * 0.88, r * 0.56, 0, 0, Math.PI * 2);
      ctx.fillStyle = light ? "rgba(18, 28, 48, 0.28)" : "rgba(0, 0, 0, 0.62)";
      ctx.fill();

      // Aura glow
      const aura = ctx.createRadialGradient(cx, dy, r * 0.2, cx, dy, r * 1.48);
      if (isHuman) {
        aura.addColorStop(0, "rgba(56, 189, 248, 0.45)");
        aura.addColorStop(1, "rgba(56, 189, 248, 0)");
      } else {
        aura.addColorStop(0, "rgba(244, 63, 94, 0.45)");
        aura.addColorStop(1, "rgba(244, 63, 94, 0)");
      }
      ctx.fillStyle = aura;
      ctx.beginPath();
      ctx.arc(cx, dy, r * 1.48, 0, Math.PI * 2);
      ctx.fill();

      // Crystal Pawn Body
      const grad = ctx.createRadialGradient(cx - 5, dy - 5, 2, cx, dy, r);
      if (isHuman) {
        grad.addColorStop(0, "#e0f2fe");
        grad.addColorStop(0.45, "#38bdf8");
        grad.addColorStop(1, "#0369a1");
      } else {
        grad.addColorStop(0, "#ffe4e6");
        grad.addColorStop(0.45, "#f43f5e");
        grad.addColorStop(1, "#9f1239");
      }
      ctx.beginPath();
      ctx.arc(cx, dy, r, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = isHuman ? "#bae6fd" : "#fda4af";
      ctx.stroke();

      // Inner Star Crest
      drawStarShape(ctx, cx, dy, 8.2, 3.6, 4);
      ctx.fillStyle = "#ffffff";
      ctx.fill();
      ctx.restore();
    }

    function drawQuoridorCanvas(now) {
      if (!shell || shell.gameType !== "quoridor") return;
      const room = host.getRoom?.();
      const g = room?.game;
      const canvas = shell.refs?.canvas;
      if (!g || !canvas) return;
      const ctx = prepCanvas(canvas, QD_W, QD_H);
      if (!ctx) return;

      const light = isLightTheme();
      const canAct = canDuelHumanAct(room, g);
      const sets = qdBuildWallSets(g);
      const pulse = 0.5 + 0.5 * Math.sin(now * 0.0055);

      // 1. Architectural Frame Backdrop
      const bg = ctx.createLinearGradient(0, 0, 0, QD_H);
      if (light) {
        bg.addColorStop(0, "#f6efe0");
        bg.addColorStop(1, "#e7dac1");
      } else {
        bg.addColorStop(0, "#0b132b");
        bg.addColorStop(1, "#050916");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, QD_W, QD_H);

      // Outer brass architectural border around 9×9 labyrinth
      drawRoundedRect(ctx, QD_PAD - 6, QD_PAD - 6, QD_SPAN + 12, QD_SPAN + 12, 6);
      ctx.fillStyle = light ? "#c8b798" : "#070c1b";
      ctx.fill();
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.55)" : "rgba(207, 169, 98, 0.48)";
      ctx.lineWidth = 1.8;
      ctx.stroke();

      // Coordinate Labels A-I & 1-9
      ctx.save();
      ctx.font = "700 11px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = light ? "#6e5c3e" : "#8b98b8";
      for (let i = 0; i < 9; i += 1) {
        const cx = QD_PAD + (i + 0.5) * QD_STEP;
        const cy = QD_PAD + (i + 0.5) * QD_STEP;
        ctx.fillText(QD_COL_LABELS[i], cx, 16);
        ctx.fillText(String(i + 1), 16, cy);
      }
      // Goal direction legend on bottom margin
      ctx.font = "700 10.5px system-ui, sans-serif";
      ctx.fillStyle = light ? "#0369a1" : "#7dd3fc";
      ctx.fillText("↑ 你的目标：行 1 苍蓝底线   ·   ↓ 对手目标：行 9 绯红底线", QD_W / 2, QD_H - 15);
      ctx.restore();

      // 2. 9×9 Labyrinth Stone Tiles + Goal Row Auroras
      const tileSize = QD_STEP - QD_GROOVE;
      for (let r = 0; r < 9; r += 1) {
        for (let c = 0; c < 9; c += 1) {
          const tx = QD_PAD + c * QD_STEP + QD_GROOVE / 2;
          const ty = QD_PAD + r * QD_STEP + QD_GROOVE / 2;
          drawRoundedRect(ctx, tx, ty, tileSize, tileSize, 4);
          if (r === 0) {
            ctx.fillStyle = light ? "rgba(2, 132, 199, 0.14)" : "rgba(56, 189, 248, 0.14)";
          } else if (r === 8) {
            ctx.fillStyle = light ? "rgba(225, 29, 72, 0.11)" : "rgba(244, 63, 94, 0.12)";
          } else {
            ctx.fillStyle = light ? "#fbf6eb" : "#121d38";
          }
          ctx.fill();
          ctx.lineWidth = 1;
          ctx.strokeStyle = r === 0
            ? (light ? "rgba(2, 132, 199, 0.36)" : "rgba(56, 189, 248, 0.34)")
            : r === 8
              ? (light ? "rgba(225, 29, 72, 0.32)" : "rgba(244, 63, 94, 0.30)")
              : (light ? "rgba(140, 108, 52, 0.24)" : "rgba(207, 169, 98, 0.18)");
          ctx.stroke();
        }
      }

      // Junction peg sockets (8×8 interior intersections)
      ctx.fillStyle = light ? "rgba(140, 108, 52, 0.26)" : "rgba(207, 169, 98, 0.22)";
      for (let wr = 0; wr < 8; wr += 1) {
        for (let wc = 0; wc < 8; wc += 1) {
          const jx = QD_PAD + (wc + 1) * QD_STEP;
          const jy = QD_PAD + (wr + 1) * QD_STEP;
          ctx.beginPath();
          ctx.arc(jx, jy, 2.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // 3. Optional Subtle Shortest-Path Guide Lines
      if (qdShowGuide && !g.finished) {
        const drawPathLine = (path, color) => {
          if (!path || path.length < 2) return;
          ctx.save();
          ctx.strokeStyle = color;
          ctx.lineWidth = 2.2;
          ctx.setLineDash([4, 6]);
          ctx.beginPath();
          path.forEach(([pr, pc], idx) => {
            const p = qdCellCenter(pr, pc);
            if (idx === 0) ctx.moveTo(p.x, p.y);
            else ctx.lineTo(p.x, p.y);
          });
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.restore();
        };
        const hp = qdFindShortestPath(g.pawns?.human, g.goal_rows?.human ?? 0, sets.hSet, sets.vSet);
        const bp = qdFindShortestPath(g.pawns?.bot, g.goal_rows?.bot ?? 8, sets.hSet, sets.vSet);
        drawPathLine(hp, light ? "rgba(2, 132, 199, 0.35)" : "rgba(56, 189, 248, 0.34)");
        drawPathLine(bp, light ? "rgba(225, 29, 72, 0.28)" : "rgba(244, 63, 94, 0.28)");
      }

      // 4. Legal Pawn Destinations (in Move mode on Human's turn)
      const legalMoves = Array.isArray(g.legal_moves) ? g.legal_moves : [];
      const hPos = g.pawns?.human || [8, 4];
      if (canAct && qdMode === "move") {
        legalMoves.forEach(([mr, mc]) => {
          const center = qdCellCenter(mr, mc);
          const dr = Math.abs(mr - hPos[0]);
          const dc = Math.abs(mc - hPos[1]);
          const isJump = dr + dc > 1;
          const isHov = qdHoverCell && qdHoverCell.r === mr && qdHoverCell.c === mc;

          ctx.save();
          const tx = QD_PAD + mc * QD_STEP + QD_GROOVE / 2 + 2;
          const ty = QD_PAD + mr * QD_STEP + QD_GROOVE / 2 + 2;
          drawRoundedRect(ctx, tx, ty, tileSize - 4, tileSize - 4, 4);
          if (isJump) {
            ctx.fillStyle = isHov ? "rgba(245, 208, 102, 0.36)" : "rgba(245, 208, 102, 0.18)";
            ctx.strokeStyle = isHov ? "#fef08a" : "#f59e0b";
          } else {
            ctx.fillStyle = isHov ? "rgba(16, 185, 129, 0.34)" : "rgba(56, 189, 248, 0.18)";
            ctx.strokeStyle = isHov ? "#6ee7b7" : "#38bdf8";
          }
          ctx.fill();
          ctx.lineWidth = isHov ? 2.4 : 1.7;
          ctx.stroke();

          ctx.beginPath();
          ctx.arc(center.x, center.y, (isHov ? 7.5 : 5.6) + pulse * 1.2, 0, Math.PI * 2);
          ctx.fillStyle = isJump ? "#f59e0b" : "#38bdf8";
          ctx.fill();

          if (isJump) {
            ctx.font = "800 9.5px system-ui, sans-serif";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillStyle = light ? "#78350f" : "#fef08a";
            ctx.fillText(dr === 1 && dc === 1 ? "斜跳" : "飞跃", center.x, center.y + 14);
          }
          ctx.restore();
        });
      }

      // 5. Placed Architectural Walls
      const lastAct = g.last_action;
      const walls = Array.isArray(g.walls) ? g.walls : [];
      walls.forEach((w) => {
        const rect = qdWallRect(w.orientation, w.row, w.col);
        const isLast = lastAct?.action === "wall" &&
          lastAct.orientation === w.orientation &&
          lastAct.row === w.row &&
          lastAct.col === w.col;
        const isHumanWall = w.owner === "human";

        ctx.save();
        if (isLast) {
          ctx.shadowColor = "#f5d896";
          ctx.shadowBlur = 12;
        }
        drawRoundedRect(ctx, rect.x, rect.y, rect.w, rect.h, 3.5);
        const wGrad = w.orientation === "H"
          ? ctx.createLinearGradient(rect.x, rect.y, rect.x, rect.y + rect.h)
          : ctx.createLinearGradient(rect.x, rect.y, rect.x + rect.w, rect.y);
        if (isHumanWall) {
          wGrad.addColorStop(0, "#7dd3fc");
          wGrad.addColorStop(0.5, "#0284c7");
          wGrad.addColorStop(1, "#075985");
        } else {
          wGrad.addColorStop(0, "#fcd34d");
          wGrad.addColorStop(0.5, "#e11d48");
          wGrad.addColorStop(1, "#881337");
        }
        ctx.fillStyle = wGrad;
        ctx.fill();
        ctx.lineWidth = isLast ? 1.8 : 1.1;
        ctx.strokeStyle = isLast ? "#fef08a" : (isHumanWall ? "#bae6fd" : "#fda4af");
        ctx.stroke();
        ctx.restore();
      });

      // 6. Ghost Wall Preview (Emerald = Legal, Crimson = Invalid/Blocking!)
      const activePreview = qdTouchWall || (canAct && qdMode !== "move" ? qdHoverWall : null);
      if (canAct && qdMode !== "move" && activePreview) {
        const orient = activePreview.orient || (qdMode === "wall_h" ? "H" : "V");
        const check = qdCheckWallLegality(g, orient, activePreview.row, activePreview.col, sets);
        const rect = qdWallRect(orient, activePreview.row, activePreview.col);

        ctx.save();
        ctx.shadowColor = check.valid ? "rgba(16, 185, 129, 0.85)" : "rgba(239, 68, 68, 0.85)";
        ctx.shadowBlur = 14;
        drawRoundedRect(ctx, rect.x - 1, rect.y - 1, rect.w + 2, rect.h + 2, 4);
        ctx.fillStyle = check.valid ? "rgba(16, 185, 129, 0.82)" : "rgba(239, 68, 68, 0.82)";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = check.valid ? "#a7f3d0" : "#fecaca";
        ctx.stroke();

        // Center junction emblem (✓ or ✕)
        const jx = QD_PAD + (activePreview.col + 1) * QD_STEP;
        const jy = QD_PAD + (activePreview.row + 1) * QD_STEP;
        ctx.shadowBlur = 0;
        ctx.beginPath();
        ctx.arc(jx, jy, 9, 0, Math.PI * 2);
        ctx.fillStyle = check.valid ? "#065f46" : "#7f1d1d";
        ctx.fill();
        ctx.strokeStyle = check.valid ? "#6ee7b7" : "#fca5a5";
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.font = "800 11px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "#ffffff";
        ctx.fillText(check.valid ? "✓" : "✕", jx, jy + 0.5);
        ctx.restore();
      }

      // 7. Glowing Star-Pawns (with smooth slide/hop transition)
      const renderActorPawn = (actor) => {
        const pos = g.pawns?.[actor];
        if (!Array.isArray(pos) || pos.length < 2) return;
        let center = qdCellCenter(pos[0], pos[1]);
        let lift = 0;
        if (qdPawnAnim && qdPawnAnim.actor === actor) {
          const t = Math.max(0, (now - qdPawnAnim.startTs) / qdPawnAnim.duration);
          if (t >= 1) {
            qdPawnAnim = null;
          } else {
            const p0 = qdCellCenter(qdPawnAnim.from[0], qdPawnAnim.from[1]);
            const p1 = qdCellCenter(qdPawnAnim.to[0], qdPawnAnim.to[1]);
            const e = easeOutCubic(t);
            center = { x: p0.x + (p1.x - p0.x) * e, y: p0.y + (p1.y - p0.y) * e };
            lift = Math.sin(clamp(t, 0, 1) * Math.PI) * (qdPawnAnim.jumpKind ? 18 : 6);
          }
        }
        qdDrawPawn(ctx, center.x, center.y, actor === "human", light, lift);
      };
      renderActorPawn("bot");
      renderActorPawn("human");
    }

    function qdUpdateHint(room, g) {
      const hintEl = shell?.refs?.canvasHint;
      if (!hintEl) return;
      hintEl.className = "v20b2-canvas-hint";
      if (g.finished) {
        hintEl.textContent = "本局步步为营已结束，可点击上方「再来一局」。";
        return;
      }
      if (!canDuelHumanAct(room, g)) {
        hintEl.textContent = room?.is_player ? `${getBotName()}正在规划迷宫路线…` : "当前为观战视角";
        return;
      }
      if (qdMode === "move") {
        const legal = g.legal_moves || [];
        if (qdHoverCell && legal.some(([r, c]) => r === qdHoverCell.r && c === qdHoverCell.c)) {
          hintEl.classList.add("is-ok");
          hintEl.textContent = `点击移动苍蓝星子至 (${QD_COL_LABELS[qdHoverCell.c]}${qdHoverCell.r + 1})`;
        } else {
          hintEl.textContent = "移动棋子模式：点击棋盘上高亮格前进或借对手跳子，或切换上方放置横/竖星墙。";
        }
        return;
      }
      const preview = qdTouchWall || qdHoverWall;
      if (!preview) {
        const dirZh = qdMode === "wall_h" ? "水平墙 H" : "竖直墙 V";
        hintEl.textContent = `筑墙模式（${dirZh}）：悬停迷宫交点预览墙位，绿色可落、红色禁落（按 R 旋转方向）。`;
        return;
      }
      const sets = qdBuildWallSets(g);
      const orient = preview.orient || (qdMode === "wall_h" ? "H" : "V");
      const check = qdCheckWallLegality(g, orient, preview.row, preview.col, sets);
      hintEl.classList.add(check.valid ? "is-ok" : "is-warn");
      hintEl.textContent = check.reason;
    }

    function qdPointToCell(px, py) {
      if (px < QD_PAD || px > QD_PAD + QD_SPAN || py < QD_PAD || py > QD_PAD + QD_SPAN) return null;
      const c = clamp(Math.floor((px - QD_PAD) / QD_STEP), 0, 8);
      const r = clamp(Math.floor((py - QD_PAD) / QD_STEP), 0, 8);
      return { r, c };
    }

    function qdPointToWall(px, py, mode) {
      if (px < QD_PAD - 8 || px > QD_PAD + QD_SPAN + 8 || py < QD_PAD - 8 || py > QD_PAD + QD_SPAN + 8) {
        return null;
      }
      const orient = mode === "wall_h" ? "H" : "V";
      const wc = clamp(Math.round((px - QD_PAD) / QD_STEP - 1), 0, 7);
      const wr = clamp(Math.round((py - QD_PAD) / QD_STEP - 1), 0, 7);
      return { orient, row: wr, col: wc };
    }

    function bindQuoridorCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "quoridor" || !canDuelHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, QD_W, QD_H);
        if (!pt) return;

        if (qdMode === "move") {
          const cell = qdPointToCell(pt.x, pt.y);
          const same = cell && qdHoverCell && cell.r === qdHoverCell.r && cell.c === qdHoverCell.c;
          if (!same) {
            qdHoverCell = cell;
            qdUpdateHint(room, g);
            drawQuoridorCanvas(performance.now());
          }
        } else {
          const w = qdPointToWall(pt.x, pt.y, qdMode);
          const same = w && qdHoverWall &&
            w.orient === qdHoverWall.orient &&
            w.row === qdHoverWall.row &&
            w.col === qdHoverWall.col;
          if (!same) {
            qdHoverWall = w;
            qdUpdateHint(room, g);
            drawQuoridorCanvas(performance.now());
          }
        }
      });

      canvas.addEventListener("pointerleave", () => {
        qdHoverCell = null;
        qdHoverWall = null;
        const room = host.getRoom?.();
        if (room?.game && room.game_type === "quoridor") {
          qdUpdateHint(room, room.game);
          drawQuoridorCanvas(performance.now());
        }
      });

      canvas.addEventListener("pointerup", (event) => {
        if (event.button && event.button !== 0) return;
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "quoridor" || !canDuelHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, QD_W, QD_H);
        if (!pt) return;

        if (qdMode === "move") {
          const cell = qdPointToCell(pt.x, pt.y);
          if (!cell) return;
          const legal = Array.isArray(g.legal_moves) ? g.legal_moves : [];
          if (!legal.some(([r, c]) => r === cell.r && c === cell.c)) return;
          getSfx().click?.();
          postAction({ action: "move", row: cell.r, col: cell.c }, "移动棋子失败");
          return;
        }

        const w = qdPointToWall(pt.x, pt.y, qdMode);
        if (!w) return;
        const sets = qdBuildWallSets(g);
        const check = qdCheckWallLegality(g, w.orient, w.row, w.col, sets);

        // Touch devices: first tap previews & shows confirm bar; tapping same valid slot again places immediately
        if (event.pointerType === "touch") {
          const sameTouch = qdTouchWall &&
            qdTouchWall.orient === w.orient &&
            qdTouchWall.row === w.row &&
            qdTouchWall.col === w.col;
          if (sameTouch && check.valid) {
            qdTouchWall = null;
            getSfx().click?.();
            postAction(
              { action: "wall", orientation: w.orient, row: w.row, col: w.col },
              "筑墙失败",
            );
          } else {
            qdTouchWall = w;
            getSfx().click?.();
            invalidate("quoridor");
            render();
          }
          return;
        }

        // Desktop mouse: click valid ghost wall immediately
        if (!check.valid) {
          host.showToast?.(check.reason);
          return;
        }
        qdHoverWall = null;
        qdTouchWall = null;
        getSfx().click?.();
        postAction(
          { action: "wall", orientation: w.orient, row: w.row, col: w.col },
          "筑墙失败",
        );
      });
    }

    function renderQuoridor(sh, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        detachKeys();
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.quoridor.first_player}:${busy}`;
        if (renderKeys.quoridor === key) return;
        renderKeys.quoridor = key;
        renderLobby(sh, room, "quoridor");
        return;
      }

      attachKeys();
      maybeCelebrate(room, g);

      const hWallsLeft = Number(g.walls_left?.human ?? 0);
      const bWallsLeft = Number(g.walls_left?.bot ?? 0);
      if (hWallsLeft <= 0 && qdMode !== "move") {
        qdMode = "move";
        qdHoverWall = null;
        qdTouchWall = null;
      }

      // Detect new pawn move for smooth animation
      const la = g.last_action;
      const laSig = la ? `${g.move_count}:${la.action}:${la.actor}` : `0`;
      if (laSig !== qdLastMoveSig) {
        const prev = qdLastMoveSig;
        qdLastMoveSig = laSig;
        qdTouchWall = null;
        if (prev && la?.action === "move" && Array.isArray(la.from) && Array.isArray(la.to) && !isLite()) {
          qdPawnAnim = {
            actor: la.actor,
            from: la.from,
            to: la.to,
            jumpKind: la.jump_kind || null,
            startTs: performance.now(),
            duration: la.jump_kind ? 280 : 210,
          };
        }
      }

      const dh = g.shortest_paths?.human;
      const db = g.shortest_paths?.bot;
      const touchSig = qdTouchWall ? `${qdTouchWall.orient}:${qdTouchWall.row}:${qdTouchWall.col}` : "";
      const rKey = [
        room.room_id || "",
        room.status,
        room.is_player ? 1 : 0,
        g.viewer_id || "",
        g.move_count,
        g.turn,
        g.finished,
        g.winner,
        hWallsLeft,
        bWallsLeft,
        dh,
        db,
        qdMode,
        qdShowGuide ? 1 : 0,
        touchSig,
        resignConfirm.quoridor,
        busy,
      ].join("|");

      if (renderKeys.quoridor !== rKey) {
        renderKeys.quoridor = rKey;
        renderCommonActiveChrome(sh, room, g, "quoridor", [
          { text: `第 ${g.move_count || 0} 步` },
          { text: `余墙 ${hWallsLeft} : ${bWallsLeft}`, cls: "is-gold" },
        ]);

        const refs = sh.refs;
        const canAct = canDuelHumanAct(room, g);

        // 1. Dual Commander HUD with 10-pip Wall Racks & Shortest-Path Distances
        refs.hudBox.replaceChildren();
        const buildCard = (side, name, walls, dist, goalTxt, active) => {
          const card = el("div", `v20b2-duel-card is-${side}${active ? " is-active" : ""}`);
          const head = el("div", "v20b2-duel-head");
          const nm = el("span", "v20b2-duel-name");
          nm.append(el("span", `v20b2-pawn-badge is-${side}`), el("span", "", name));
          head.append(nm, el("span", `v20b2-pill${side === "human" ? " is-info" : " is-rose"}`, `距终点 ${dist ?? "—"} 步`));

          const stat = el("div", "v20b2-duel-stat-row");
          stat.append(el("span", "", goalTxt), el("span", "", `剩余星墙 ${walls}/10`));

          const rack = el("div", "v20b2-wall-rack");
          for (let i = 0; i < 10; i += 1) {
            rack.append(el("span", `v20b2-wall-pip${i < walls ? ` is-lit is-${side}` : ""}`));
          }
          card.append(head, stat, rack);
          return card;
        };
        refs.hudBox.append(
          buildCard("human", "你（苍蓝）", hWallsLeft, dh, "目标：↑ 北底线", !g.finished && g.turn === "human"),
          buildCard("bot", `${shortName(getBotName(), 6)}（绯红）`, bWallsLeft, db, "目标：↓ 南底线", !g.finished && g.turn === "bot"),
        );

        // 2. Live Shortest-Path Progress Differential Bar
        refs.raceBar.replaceChildren();
        let raceMsg = "最短路径势均力敌";
        let racePillCls = "is-gold";
        if (typeof dh === "number" && typeof db === "number") {
          if (dh < db) {
            raceMsg = `你领先 ${db - dh} 步（${dh} 步 vs 对手 ${db} 步）`;
            racePillCls = "is-emerald";
          } else if (db < dh) {
            raceMsg = `对手领先 ${dh - db} 步（你 ${dh} 步 vs 对手 ${db} 步）`;
            racePillCls = "is-rose";
          } else {
            raceMsg = `步数持平（双方距终点各 ${dh} 步）`;
          }
        }
        refs.raceBar.append(
          el("span", "", "✦ 最短路径态势"),
          el("span", `v20b2-pill ${racePillCls}`, raceMsg),
        );

        // 3. Mode Switch Toolbar (Move / H Wall / V Wall + Guide Toggle)
        refs.toolbar.replaceChildren();
        const modeGrp = el("div", "v20b2-toolbar-group");
        const modeDefs = [
          { id: "move", label: "移动棋子", cls: "v20b2-btn-cyan", disabled: false },
          { id: "wall_h", label: `放置水平墙 H (${hWallsLeft})`, cls: "v20b2-btn-emerald", disabled: hWallsLeft <= 0 },
          { id: "wall_v", label: `放置竖直墙 V (${hWallsLeft})`, cls: "v20b2-btn-emerald", disabled: hWallsLeft <= 0 },
        ];
        modeDefs.forEach((m) => {
          const btn = el(
            "button",
            `v20b2-btn v20b2-btn-sm ${m.cls}${qdMode === m.id ? " is-active" : ""}`,
            m.label,
          );
          btn.type = "button";
          btn.disabled = busy || m.disabled || g.finished;
          btn.addEventListener("click", () => {
            qdMode = m.id;
            qdHoverWall = null;
            qdTouchWall = null;
            getSfx().click?.();
            invalidate("quoridor");
            render();
          });
          modeGrp.append(btn);
        });

        const utilGrp = el("div", "v20b2-toolbar-group");
        const guideBtn = el(
          "button",
          `v20b2-btn v20b2-btn-xs${qdShowGuide ? " is-active" : ""}`,
          qdShowGuide ? "最短路辅助：开" : "最短路辅助：关",
        );
        guideBtn.type = "button";
        guideBtn.addEventListener("click", () => {
          qdShowGuide = !qdShowGuide;
          getSfx().click?.();
          invalidate("quoridor");
          render();
        });
        utilGrp.append(guideBtn);
        refs.toolbar.append(modeGrp, utilGrp);

        // 4. Touch Wall Confirm Bar (only visible when touch user tapped a wall junction)
        if (canAct && qdMode !== "move" && qdTouchWall) {
          const sets = qdBuildWallSets(g);
          const check = qdCheckWallLegality(g, qdTouchWall.orient, qdTouchWall.row, qdTouchWall.col, sets);
          refs.touchBar.hidden = false;
          refs.touchBar.replaceChildren();
          const dirZh = qdTouchWall.orient === "H" ? "水平墙 H" : "竖直墙 V";
          refs.touchBar.append(
            el("span", "v20b2-ctrl-label", `预选${dirZh} (${qdTouchWall.row}, ${qdTouchWall.col})`),
          );
          const confirmBtn = el("button", "v20b2-btn v20b2-btn-sm v20b2-btn-primary", "确认筑墙");
          confirmBtn.type = "button";
          confirmBtn.disabled = !check.valid || busy;
          confirmBtn.addEventListener("click", () => {
            const w = qdTouchWall;
            if (!w) return;
            qdTouchWall = null;
            getSfx().click?.();
            postAction({ action: "wall", orientation: w.orient, row: w.row, col: w.col }, "筑墙失败");
          });
          const flipBtn = el("button", "v20b2-btn v20b2-btn-sm", "旋转 H/V");
          flipBtn.type = "button";
          flipBtn.addEventListener("click", () => {
            qdMode = qdMode === "wall_h" ? "wall_v" : "wall_h";
            if (qdTouchWall) {
              qdTouchWall = { ...qdTouchWall, orient: qdMode === "wall_h" ? "H" : "V" };
            }
            invalidate("quoridor");
            render();
          });
          const cancelBtn = el("button", "v20b2-btn v20b2-btn-sm", "取消");
          cancelBtn.type = "button";
          cancelBtn.addEventListener("click", () => {
            qdTouchWall = null;
            invalidate("quoridor");
            render();
          });
          refs.touchBar.append(confirmBtn, flipBtn, cancelBtn);
        } else {
          refs.touchBar.hidden = true;
        }

        refs.canvas.classList.toggle("is-disabled", !canAct);
        qdUpdateHint(room, g);
      }

      drawQuoridorCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ========================================================================
       GAME 3: MANCALA (播棋 · Carved Obsidian & Brass-Inlay Kalah Board)
       ======================================================================== */

    function mcDrawStarGem(ctx, x, y, r, colorIdx) {
      const pal = MC_GEM_COLORS[colorIdx % MC_GEM_COLORS.length];
      const grad = ctx.createRadialGradient(x - r * 0.32, y - r * 0.34, r * 0.1, x, y, r);
      grad.addColorStop(0, pal.hi);
      grad.addColorStop(0.45, pal.mid);
      grad.addColorStop(1, pal.deep);
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x - r * 0.32, y - r * 0.32, r * 0.25, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255, 255, 255, 0.78)";
      ctx.fill();
    }

    function mcDrawClusteredGemsInPit(ctx, cx, cy, pitR, count, seedSalt) {
      const visible = Math.min(count, 22);
      if (visible <= 0) return;
      const gemR = visible > 14 ? 5.1 : (visible > 8 ? 5.9 : 6.8);
      const goldenAngle = 2.399963229728653;
      const maxSpread = pitR - gemR - 5;
      for (let i = 0; i < visible; i += 1) {
        const frac = visible === 1 ? 0 : Math.sqrt((i + 0.5) / visible);
        const rad = frac * maxSpread;
        const ang = i * goldenAngle + seedSalt * 1.17;
        const gx = cx + Math.cos(ang) * rad;
        const gy = cy + Math.sin(ang) * rad;
        mcDrawStarGem(ctx, gx, gy, gemR, i + seedSalt);
      }
    }

    function mcDrawClusteredGemsInStore(ctx, rect, count, seedSalt) {
      const visible = Math.min(count, 36);
      if (visible <= 0) return;
      const gemR = visible > 22 ? 5.2 : 6.1;
      const cols = 4;
      const rows = Math.ceil(visible / cols);
      const usableW = rect.w - 22;
      const usableH = rect.h - 68; // leave top & bottom room for crisp count badge
      const startY = rect.y + 34;
      for (let i = 0; i < visible; i += 1) {
        const col = i % cols;
        const row = Math.floor(i / cols);
        const jitterX = Math.sin((i + seedSalt) * 2.7) * 3.2;
        const jitterY = Math.cos((i + seedSalt) * 1.9) * 3.2;
        const gx = rect.x + 11 + ((col + 0.5) / cols) * usableW + jitterX;
        const gy = startY + ((row + 0.5) / Math.max(rows, 1)) * usableH + jitterY;
        mcDrawStarGem(ctx, gx, gy, gemR, i + seedSalt);
      }
    }

    function mcHitHumanPit(px, py) {
      for (let i = 0; i < 6; i += 1) {
        const s = MC_SLOTS[i];
        if (Math.hypot(px - s.x, py - s.y) <= s.r + 8) return i;
      }
      return -1;
    }

    function drawMancalaCanvas(now) {
      if (!shell || shell.gameType !== "mancala") return;
      const room = host.getRoom?.();
      const g = room?.game;
      const canvas = shell.refs?.canvas;
      if (!g || !canvas) return;
      const ctx = prepCanvas(canvas, MC_W, MC_H);
      if (!ctx) return;

      const light = isLightTheme();
      const board = Array.isArray(g.board) && g.board.length === 14 ? g.board : new Array(14).fill(0);
      const canAct = canDuelHumanAct(room, g);
      const pulse = 0.5 + 0.5 * Math.sin(now * 0.0058);

      // 1. Carved Obsidian / Walnut-Parchment Slab with Engraved Brass Bezel
      ctx.clearRect(0, 0, MC_W, MC_H);
      const slabGrad = ctx.createLinearGradient(0, 0, 0, MC_H);
      if (light) {
        slabGrad.addColorStop(0, "#ede2cb");
        slabGrad.addColorStop(0.5, "#dfd0b2");
        slabGrad.addColorStop(1, "#cbb892");
      } else {
        slabGrad.addColorStop(0, "#141e38");
        slabGrad.addColorStop(0.5, "#0b1124");
        slabGrad.addColorStop(1, "#060a16");
      }
      drawRoundedRect(ctx, 4, 4, MC_W - 8, MC_H - 8, 28);
      ctx.fillStyle = slabGrad;
      ctx.fill();
      ctx.lineWidth = 2.4;
      ctx.strokeStyle = light ? "#9c7124" : "#cfa962";
      ctx.stroke();

      // Inner brass inlay hairline
      drawRoundedRect(ctx, 13, 13, MC_W - 26, MC_H - 26, 22);
      ctx.lineWidth = 1;
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.42)" : "rgba(247, 223, 166, 0.28)";
      ctx.stroke();

      // Subtle center divider filigree + counter-clockwise direction arrows
      ctx.save();
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.25)" : "rgba(207, 169, 98, 0.20)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(138, MC_H / 2);
      ctx.lineTo(MC_W - 138, MC_H / 2);
      ctx.stroke();

      ctx.font = "700 11px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = light ? "rgba(126, 89, 24, 0.72)" : "rgba(247, 223, 166, 0.56)";
      ctx.fillText("◀  对手星坑（逆时针播种）  ◀", MC_W / 2, 34);
      ctx.fillText("▶  你的星坑（点击播种 · 末子入右库再动）  ▶", MC_W / 2, MC_H - 28);
      ctx.restore();

      // Hover preview simulation
      const preview = (canAct && mcHoverPit >= 0) ? simulateHumanSowPreview(board, mcHoverPit) : null;

      // Active sowing animation step state
      let animCurrentSlot = -1;
      let animCometPos = null;
      let animSegT = 0;
      let animInCapturePhase = false;
      if (mcAnim && Array.isArray(mcAnim.path) && mcAnim.path.length > 0) {
        const elapsed = Math.max(0, now - mcAnim.startTs);
        const totalSteps = mcAnim.path.length;
        const sowMs = totalSteps * mcAnim.stepMs;
        const totalMs = sowMs + (mcAnim.captured > 0 ? 480 : 280);
        if (elapsed >= totalMs) {
          mcAnim = null;
        } else {
          const stepFloat = elapsed / mcAnim.stepMs;
          const stepIdx = clamp(Math.floor(stepFloat), 0, totalSteps - 1);
          animCurrentSlot = mcAnim.path[stepIdx];
          if (stepFloat < totalSteps) {
            const fromSlotIdx = stepIdx === 0 ? mcAnim.startPit : mcAnim.path[stepIdx - 1];
            const toSlotIdx = mcAnim.path[stepIdx];
            const pA = MC_SLOTS[fromSlotIdx];
            const pB = MC_SLOTS[toSlotIdx];
            animSegT = clamp(stepFloat - stepIdx, 0, 1);
            if (pA && pB) {
              animCometPos = {
                x: pA.x + (pB.x - pA.x) * animSegT,
                y: pA.y + (pB.y - pA.y) * animSegT - Math.sin(animSegT * Math.PI) * 18,
              };
            }
          } else if (mcAnim.captured > 0 && mcAnim.oppPit >= 0) {
            animInCapturePhase = true;
            animSegT = clamp((elapsed - sowMs) / 480, 0, 1);
          }
        }
      }

      // 2. Render Two Big End Stores (13 = Bot Left, 6 = Human Right)
      [13, 6].forEach((idx) => {
        const s = MC_SLOTS[idx];
        const rect = s.rect;
        const isHuman = idx === 6;
        const count = Number(board[idx] || 0);
        const isPreviewTarget = Boolean(preview && preview.adds[idx] > 0);
        const isExtraPreview = Boolean(preview && preview.extraTurn && idx === 6);
        const isAnimLit = animCurrentSlot === idx;

        ctx.save();
        drawRoundedRect(ctx, rect.x, rect.y, rect.w, rect.h, 38);
        const wellGrad = ctx.createRadialGradient(s.x, s.y, 12, s.x, s.y, rect.h * 0.65);
        if (light) {
          wellGrad.addColorStop(0, isHuman ? "#d7e8f4" : "#f3dfe2");
          wellGrad.addColorStop(1, "#bfa985");
        } else {
          wellGrad.addColorStop(0, isHuman ? "#0c223d" : "#271022");
          wellGrad.addColorStop(1, "#040712");
        }
        ctx.fillStyle = wellGrad;
        ctx.fill();

        ctx.lineWidth = (isExtraPreview || isAnimLit) ? 3 : 2;
        ctx.strokeStyle = isExtraPreview
          ? "#fef08a"
          : isAnimLit
            ? "#f5d896"
            : isHuman
              ? (light ? "#0284c7" : "#38bdf8")
              : (light ? "#be123c" : "#f43f5e");
        ctx.stroke();

        // Star gems inside store
        mcDrawClusteredGemsInStore(ctx, rect, count, idx * 7 + 3);

        // Store title top pill
        ctx.font = "800 11px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = isHuman ? (light ? "#0369a1" : "#7dd3fc") : (light ? "#be123c" : "#fda4af");
        ctx.fillText(isHuman ? "你的星库" : "对手星库", s.x, rect.y + 18);

        // Crisp bottom count medallion
        drawRoundedRect(ctx, s.x - 24, rect.y + rect.h - 32, 48, 24, 12);
        ctx.fillStyle = light ? "rgba(255, 251, 242, 0.94)" : "rgba(8, 14, 30, 0.92)";
        ctx.fill();
        ctx.lineWidth = 1.4;
        ctx.strokeStyle = isHuman ? "#38bdf8" : "#f43f5e";
        ctx.stroke();
        ctx.font = "800 14px system-ui, sans-serif";
        ctx.fillStyle = light ? "#1a233b" : "#f7dfa6";
        ctx.fillText(String(count), s.x, rect.y + rect.h - 20);

        if (isPreviewTarget) {
          ctx.font = "800 11px system-ui, sans-serif";
          ctx.fillStyle = isExtraPreview ? "#fef08a" : "#6ee7b7";
          ctx.fillText(isExtraPreview ? "✦ 再动!" : `+${preview.adds[idx]}`, s.x, rect.y - 12);
        }
        ctx.restore();
      });

      // 3. Render 2×6 Carved Bowls
      const lastPathSet = new Set(Array.isArray(g.last_sow_path) ? g.last_sow_path : []);
      for (let i = 0; i < 14; i += 1) {
        if (i === 6 || i === 13) continue;
        const s = MC_SLOTS[i];
        const count = Number(board[i] || 0);
        const isHumanPit = s.owner === "human";
        const isLegal = canAct && isHumanPit && count > 0;
        const isHover = isLegal && mcHoverPit === i;
        const isPreviewHit = Boolean(preview && preview.adds[i] > 0);
        const isPreviewEnd = Boolean(preview && preview.endPit === i);
        const isPreviewCaptureOpp = Boolean(preview && preview.oppPit === i);
        const isAnimLit = animCurrentSlot === i;
        const inLastPath = lastPathSet.has(i);

        ctx.save();
        // Outer glow for legal hovered or animated bowl
        if (isHover || isAnimLit || isPreviewCaptureOpp) {
          ctx.beginPath();
          ctx.arc(s.x, s.y, s.r + 5.5 + (isHover ? pulse * 1.5 : 0), 0, Math.PI * 2);
          ctx.fillStyle = isPreviewCaptureOpp
            ? "rgba(16, 185, 129, 0.26)"
            : isAnimLit
              ? "rgba(245, 216, 150, 0.30)"
              : "rgba(56, 189, 248, 0.24)";
          ctx.fill();
        }

        // Recessed carved bowl well
        const bowlGrad = ctx.createRadialGradient(s.x + 3, s.y + 4, 4, s.x, s.y, s.r);
        if (light) {
          bowlGrad.addColorStop(0, "#d7c7a8");
          bowlGrad.addColorStop(0.78, "#c2ae89");
          bowlGrad.addColorStop(1, "#a18a62");
        } else {
          bowlGrad.addColorStop(0, "#131f3b");
          bowlGrad.addColorStop(0.75, "#080e20");
          bowlGrad.addColorStop(1, "#03060f");
        }
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fillStyle = bowlGrad;
        ctx.fill();

        ctx.lineWidth = (isHover || isPreviewEnd || isAnimLit) ? 2.6 : (isLegal ? 1.8 : 1.2);
        ctx.strokeStyle = isPreviewCaptureOpp
          ? "#10b981"
          : isPreviewEnd
            ? "#facc15"
            : isHover
              ? "#7dd3fc"
              : isAnimLit
                ? "#fef08a"
                : isLegal
                  ? (light ? "#9c7124" : "#cfa962")
                  : inLastPath
                    ? (light ? "rgba(156, 113, 36, 0.55)" : "rgba(245, 216, 150, 0.45)")
                    : (light ? "rgba(120, 96, 56, 0.36)" : "rgba(207, 169, 98, 0.24)");
        ctx.stroke();

        // Sparkling clustered star-gems inside bowl
        mcDrawClusteredGemsInPit(ctx, s.x, s.y, s.r - 3, count, i * 5 + 1);

        // Crisp Count Badge pill above top pits / below bottom pits
        const badgeY = isHumanPit ? (s.y + s.r + 16) : (s.y - s.r - 16);
        drawRoundedRect(ctx, s.x - 19, badgeY - 10, 38, 20, 10);
        ctx.fillStyle = isHover
          ? (light ? "#0284c7" : "#38bdf8")
          : (light ? "rgba(255, 251, 242, 0.94)" : "rgba(7, 12, 26, 0.92)");
        ctx.fill();
        ctx.lineWidth = 1.2;
        ctx.strokeStyle = isLegal
          ? (light ? "#9c7124" : "#cfa962")
          : (light ? "rgba(120, 96, 56, 0.35)" : "rgba(207, 169, 98, 0.28)");
        ctx.stroke();

        ctx.font = "800 12.5px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = isHover ? "#050916" : (light ? "#1a233b" : "#f7dfa6");
        ctx.fillText(String(count), s.x, badgeY + 0.5);

        // Hover preview +N badge on affected bowls
        if (isPreviewHit) {
          const tagY = isHumanPit ? (s.y - s.r - 10) : (s.y + s.r + 10);
          ctx.font = "800 11px system-ui, sans-serif";
          ctx.fillStyle = isPreviewEnd ? "#facc15" : "#6ee7b7";
          ctx.fillText(`+${preview.adds[i]}`, s.x, tagY);
        }
        ctx.restore();
      }

      // 4. Hover Sowing Trajectory Arcs
      if (preview && preview.path.length > 0) {
        ctx.save();
        ctx.strokeStyle = preview.extraTurn ? "#facc15" : (preview.captured > 0 ? "#10b981" : "#38bdf8");
        ctx.lineWidth = 2.4;
        ctx.setLineDash([6, 4]);
        let prevIdx = preview.startPit;
        const limitSteps = Math.min(preview.path.length, 16);
        for (let k = 0; k < limitSteps; k += 1) {
          const nextIdx = preview.path[k];
          const a = MC_SLOTS[prevIdx];
          const b = MC_SLOTS[nextIdx];
          if (a && b) {
            const mx = (a.x + b.x) / 2;
            const my = (a.y + b.y) / 2 - 14;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.quadraticCurveTo(mx, my, b.x, b.y);
            ctx.stroke();
          }
          prevIdx = nextIdx;
        }
        ctx.setLineDash([]);

        // Opposite-pit capture laser arc preview
        if (preview.captured > 0 && preview.oppPit >= 0) {
          const opp = MC_SLOTS[preview.oppPit];
          const end = MC_SLOTS[preview.endPit];
          const store = MC_SLOTS[6];
          ctx.strokeStyle = "#10b981";
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(opp.x, opp.y);
          ctx.lineTo(end.x, end.y);
          ctx.quadraticCurveTo((end.x + store.x) / 2, end.y - 46, store.x, store.y);
          ctx.stroke();
        }
        ctx.restore();
      }

      // 5. Animated Traveling Comet-Seed along `last_sow_path`
      if (mcAnim && animCometPos) {
        ctx.save();
        const glow = ctx.createRadialGradient(animCometPos.x, animCometPos.y, 2, animCometPos.x, animCometPos.y, 18);
        glow.addColorStop(0, "#ffffff");
        glow.addColorStop(0.4, "#fde047");
        glow.addColorStop(1, "rgba(250, 204, 21, 0)");
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(animCometPos.x, animCometPos.y, 18, 0, Math.PI * 2);
        ctx.fill();

        // Synchronized ripple on current landing slot
        const curSlot = MC_SLOTS[animCurrentSlot];
        if (curSlot) {
          ctx.beginPath();
          ctx.arc(curSlot.x, curSlot.y, 14 + animSegT * 24, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(254, 240, 138, ${(1 - animSegT) * 0.78})`;
          ctx.lineWidth = 2.2;
          ctx.stroke();
        }
        ctx.restore();
      } else if (mcAnim && animInCapturePhase) {
        const endIdx = mcAnim.path[mcAnim.path.length - 1];
        const oppSlot = MC_SLOTS[mcAnim.oppPit];
        const endSlot = MC_SLOTS[endIdx];
        const storeSlot = MC_SLOTS[mcAnim.actor === "human" ? 6 : 13];
        if (oppSlot && endSlot && storeSlot) {
          ctx.save();
          ctx.globalAlpha = 1 - animSegT * 0.65;
          ctx.strokeStyle = "#34d399";
          ctx.shadowColor = "rgba(16, 185, 129, 0.9)";
          ctx.shadowBlur = 14;
          ctx.lineWidth = 3.5;
          ctx.beginPath();
          ctx.moveTo(oppSlot.x, oppSlot.y);
          ctx.lineTo(endSlot.x, endSlot.y);
          ctx.quadraticCurveTo((endSlot.x + storeSlot.x) / 2, endSlot.y - 52, storeSlot.x, storeSlot.y);
          ctx.stroke();
          ctx.restore();
        }
      }
    }

    function mcUpdateHint(room, g) {
      const hintEl = shell?.refs?.canvasHint;
      if (!hintEl) return;
      hintEl.className = "v20b2-canvas-hint";
      if (g.finished) {
        hintEl.textContent = "本局播棋已结束，可点击上方「再来一局」。";
        return;
      }
      if (!canDuelHumanAct(room, g)) {
        hintEl.textContent = room?.is_player ? `${getBotName()}正在盘算播种路线…` : "当前为观战视角";
        return;
      }
      if (mcHoverPit >= 0) {
        const preview = simulateHumanSowPreview(g.board, mcHoverPit);
        if (preview) {
          hintEl.classList.add("is-ok");
          if (preview.extraTurn) {
            hintEl.textContent = `✦ ${mcHoverPit + 1} 号坑（${preview.seeds} 子）末子精准入库，将触发「再动一回合！」`;
          } else if (preview.captured > 0) {
            hintEl.textContent = `⚡ ${mcHoverPit + 1} 号坑（${preview.seeds} 子）落入己方空坑，将触发「对岸捕获 +${preview.captured} 颗！」`;
          } else {
            hintEl.textContent = `${mcHoverPit + 1} 号坑：播撒 ${preview.seeds} 颗星子 · 点击立即播种`;
          }
          return;
        }
      }
      hintEl.textContent = "悬停下方己方星坑可预览逆时针播种落点，点击星坑或下方快捷按钮即可播种。";
    }

    function bindMancalaCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "mancala" || !canDuelHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, MC_W, MC_H);
        if (!pt) return;
        const hit = mcHitHumanPit(pt.x, pt.y);
        const validHit = (hit >= 0 && Number(g.board?.[hit] || 0) > 0) ? hit : -1;
        if (validHit !== mcHoverPit) {
          mcHoverPit = validHit;
          mcUpdateHint(room, g);
          drawMancalaCanvas(performance.now());
          if (shouldAnimateActive()) ensureRaf();
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (mcHoverPit === -1) return;
        mcHoverPit = -1;
        const room = host.getRoom?.();
        if (room?.game && room.game_type === "mancala") {
          mcUpdateHint(room, room.game);
          drawMancalaCanvas(performance.now());
        }
      });

      canvas.addEventListener("click", (event) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "mancala" || !canDuelHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, MC_W, MC_H);
        if (!pt) return;
        const hit = mcHitHumanPit(pt.x, pt.y);
        if (hit < 0 || Number(g.board?.[hit] || 0) <= 0) return;
        mcHoverPit = -1;
        getSfx().click?.();
        postAction({ action: "sow", pit: hit }, "播种操作失败");
      });
    }

    function renderMancala(sh, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.mancala.seeds_per_pit}:${lobbyOpts.mancala.first_player}:${busy}`;
        if (renderKeys.mancala === key) return;
        renderKeys.mancala = key;
        renderLobby(sh, room, "mancala");
        return;
      }

      maybeCelebrate(room, g);

      // Detect new move -> start step-by-step sowing pulse along last_sow_path
      const lm = g.last_move;
      const lmSig = lm ? `${g.move_count}:${lm.actor}:${lm.start_pit}` : `0`;
      if (lmSig !== mcLastMoveSig) {
        const prev = mcLastMoveSig;
        mcLastMoveSig = lmSig;
        mcHoverPit = -1;
        const path = Array.isArray(g.last_sow_path) && g.last_sow_path.length
          ? g.last_sow_path
          : (Array.isArray(lm?.sow_path) ? lm.sow_path : []);
        if (prev && path.length > 0 && !isLite()) {
          const stepMs = clamp(Math.round(1350 / Math.max(path.length, 6)), 75, 130);
          mcAnim = {
            actor: lm?.actor || "human",
            startPit: Number(lm?.start_pit ?? 0),
            path,
            startTs: performance.now(),
            stepMs,
            captured: Number(lm?.captured || 0),
            oppPit: lm?.captured_opposite_pit ?? -1,
            extraTurn: Boolean(lm?.extra_turn),
          };
          if (lm?.extra_turn || (lm?.captured || 0) > 0) {
            getSfx().chime?.();
          }
        }
      }

      const board = Array.isArray(g.board) && g.board.length === 14 ? g.board : new Array(14).fill(0);
      const totalSeeds = Number(g.total_seeds || 48);
      const clinchTarget = Math.floor(totalSeeds / 2) + 1;
      const hScore = Number(g.human_store ?? board[6] ?? 0);
      const bScore = Number(g.bot_store ?? board[13] ?? 0);
      const rKey = [
        room.room_id || "",
        room.status,
        room.is_player ? 1 : 0,
        g.viewer_id || "",
        g.move_count,
        g.turn,
        g.finished,
        g.winner,
        board.join(","),
        lm?.extra_turn ? 1 : 0,
        lm?.captured || 0,
        resignConfirm.mancala,
        busy,
      ].join("|");

      if (renderKeys.mancala !== rKey) {
        renderKeys.mancala = rKey;
        renderCommonActiveChrome(sh, room, g, "mancala", [
          { text: `每坑 ${g.seeds_per_pit || 4} 子 · 过 ${clinchTarget} 胜`, cls: "is-gold" },
          { text: `第 ${g.move_count || 0} 步` },
        ]);

        const refs = sh.refs;
        const canAct = canDuelHumanAct(room, g);

        // 1. Score HUD
        const hSide = board.slice(0, 6).reduce((a, b) => a + b, 0);
        const bSide = board.slice(7, 13).reduce((a, b) => a + b, 0);
        refs.hudBox.replaceChildren();
        const mkCard = (side, name, store, sideRem, active) => {
          const card = el("div", `v20b2-duel-card is-${side}${active ? " is-active" : ""}`);
          const head = el("div", "v20b2-duel-head");
          const nm = el("span", "v20b2-duel-name");
          nm.append(el("span", `v20b2-pawn-badge is-${side}`), el("span", "", name));
          head.append(nm, el("span", `v20b2-duel-score-big is-${side}`, String(store)));
          const stat = el("div", "v20b2-duel-stat-row");
          stat.append(el("span", "", `星库进度 ${store}/${clinchTarget}`), el("span", "", `己侧余子 ${sideRem}`));
          const prog = el("progress", `v20b2-progress-track is-${side}`);
          prog.max = clinchTarget;
          prog.value = Math.min(store, clinchTarget);
          card.append(head, stat, prog);
          return card;
        };
        refs.hudBox.append(
          mkCard("human", "你的星库（右）", hScore, hSide, !g.finished && g.turn === "human"),
          mkCard("bot", `${shortName(getBotName(), 6)}星库（左）`, bScore, bSide, !g.finished && g.turn === "bot"),
        );

        // 2. Glowing Dramatic Banners (Extra Turn / Capture)
        if (!g.finished && lm && (lm.extra_turn || (lm.captured || 0) > 0)) {
          const actorZh = lm.actor === "human" ? "你" : shortName(getBotName(), 6);
          refs.fxBanner.hidden = false;
          if (lm.extra_turn) {
            refs.fxBanner.className = "v20b2-fx-banner";
            refs.fxBanner.textContent = `✦ 再动一回合！${actorZh}末子精准落入星库，继续播种！`;
          } else {
            refs.fxBanner.className = "v20b2-fx-banner is-capture";
            refs.fxBanner.textContent = `⚡ 对岸捕获！${actorZh}一举收割 +${lm.captured} 颗星子入库！`;
          }
        } else {
          refs.fxBanner.hidden = true;
        }

        // 3. Mobile-Friendly Quick-Pick 6-Pit Strip
        refs.pitsBar.replaceChildren();
        for (let i = 0; i < 6; i += 1) {
          const cnt = Number(board[i] || 0);
          const preview = (canAct && cnt > 0) ? simulateHumanSowPreview(board, i) : null;
          const isExtra = Boolean(preview?.extraTurn);
          const isCap = Boolean(preview && preview.captured > 0);
          const btn = el(
            "button",
            `v20b2-mc-pit-btn${isExtra ? " is-extra" : ""}${isCap ? " is-capture" : ""}`,
          );
          btn.type = "button";
          btn.disabled = !canAct || cnt <= 0;
          btn.append(
            el("span", "v20b2-mc-pit-idx", `${i + 1}号坑`),
            el("span", "v20b2-mc-pit-val", String(cnt)),
            el(
              "span",
              `v20b2-mc-pit-tag${isExtra ? " is-gold" : ""}`,
              isExtra ? "✦再动" : (isCap ? `⚡+${preview.captured}` : "·"),
            ),
          );
          btn.addEventListener("pointerenter", () => {
            if (!canAct || cnt <= 0) return;
            mcHoverPit = i;
            mcUpdateHint(room, g);
            drawMancalaCanvas(performance.now());
          });
          btn.addEventListener("pointerleave", () => {
            if (mcHoverPit === i) {
              mcHoverPit = -1;
              mcUpdateHint(room, g);
              drawMancalaCanvas(performance.now());
            }
          });
          btn.addEventListener("click", () => {
            if (!canAct || cnt <= 0) return;
            mcHoverPit = -1;
            getSfx().click?.();
            postAction({ action: "sow", pit: i }, "播种操作失败");
          });
          refs.pitsBar.append(btn);
        }

        refs.canvas.classList.toggle("is-disabled", !canAct);
        mcUpdateHint(room, g);
      }

      drawMancalaCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ========================================================================
       GAME 4: DOTS & BOXES (点格棋 · Constellation Dot-Grid Canvas)
       ======================================================================== */

    function dbGridMetrics(size) {
      const n = clamp(Number(size) || 5, 2, 6);
      const span = DB_W - DB_PAD * 2;
      const step = span / n;
      return { n, pad: DB_PAD, span, step };
    }

    function dbEdgeCoords(m, kind, r, c) {
      if (kind === "h") {
        const y = m.pad + r * m.step;
        return { x1: m.pad + c * m.step, y1: y, x2: m.pad + (c + 1) * m.step, y2: y };
      }
      const x = m.pad + c * m.step;
      return { x1: x, y1: m.pad + r * m.step, x2: x, y2: m.pad + (r + 1) * m.step };
    }

    function dbWillCompleteBoxes(g, edge) {
      if (!g || !edge) return [];
      const size = Number(g.size || 5);
      const h = g.h || [];
      const v = g.v || [];
      const adj = [];
      if (edge.kind === "h") {
        if (edge.row > 0) adj.push([edge.row - 1, edge.col]);
        if (edge.row < size) adj.push([edge.row, edge.col]);
      } else {
        if (edge.col > 0) adj.push([edge.row, edge.col - 1]);
        if (edge.col < size) adj.push([edge.row, edge.col]);
      }
      const out = [];
      adj.forEach(([br, bc]) => {
        const sides =
          (h[br]?.[bc] ? 1 : 0) +
          (h[br + 1]?.[bc] ? 1 : 0) +
          (v[br]?.[bc] ? 1 : 0) +
          (v[br]?.[bc + 1] ? 1 : 0);
        if (sides === 3) out.push([br, bc]);
      });
      return out;
    }

    function dbFindNearestEdge(g, px, py) {
      const m = dbGridMetrics(g.size);
      const legal = Array.isArray(g.legal_edges) ? g.legal_edges : [];
      const threshold = Math.min(28, m.step * 0.36);
      let best = null;
      let bestDist = threshold;
      for (let i = 0; i < legal.length; i += 1) {
        const e = legal[i];
        const seg = dbEdgeCoords(m, e.kind, e.row, e.col);
        const d = pointToSegmentDist(px, py, seg.x1, seg.y1, seg.x2, seg.y2);
        if (d < bestDist) {
          bestDist = d;
          best = e;
        }
      }
      return best;
    }

    function dbSpawnBurst(m, br, bc, actor) {
      const cx = m.pad + (bc + 0.5) * m.step;
      const cy = m.pad + (br + 0.5) * m.step;
      const colors = actor === "human"
        ? ["#38bdf8", "#7dd3fc", "#fef08a", "#ffffff"]
        : ["#f43f5e", "#fbbf24", "#fda4af", "#ffffff"];
      for (let i = 0; i < 16; i += 1) {
        const ang = (i / 16) * Math.PI * 2 + Math.random() * 0.3;
        const spd = 45 + Math.random() * 115;
        dbParticles.push({
          x: cx,
          y: cy,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          life: 0,
          maxLife: 0.45 + Math.random() * 0.30,
          color: colors[i % colors.length],
          r: 2.2 + Math.random() * 2.4,
        });
      }
    }

    function dbStepParticles(dtSec) {
      if (!dbParticles.length) return;
      for (let i = dbParticles.length - 1; i >= 0; i -= 1) {
        const p = dbParticles[i];
        p.life += dtSec;
        if (p.life >= p.maxLife) {
          dbParticles.splice(i, 1);
          continue;
        }
        p.x += p.vx * dtSec;
        p.y += p.vy * dtSec;
        p.vx *= 0.94;
        p.vy *= 0.94;
      }
    }

    function drawDotsBoxesCanvas(now) {
      if (!shell || shell.gameType !== "dots_boxes") return;
      const room = host.getRoom?.();
      const g = room?.game;
      const canvas = shell.refs?.canvas;
      if (!g || !canvas) return;
      const ctx = prepCanvas(canvas, DB_W, DB_H);
      if (!ctx) return;

      const light = isLightTheme();
      const m = dbGridMetrics(g.size);
      const n = m.n;
      const canAct = canDuelHumanAct(room, g);
      const pulse = 0.5 + 0.5 * Math.sin(now * 0.006);

      // 1. Starlight Constellation Chart Backdrop
      const bg = ctx.createRadialGradient(DB_W * 0.5, DB_H * 0.48, 24, DB_W * 0.5, DB_H * 0.5, DB_W * 0.65);
      if (light) {
        bg.addColorStop(0, "#fdf9ef");
        bg.addColorStop(1, "#e8dcc4");
      } else {
        bg.addColorStop(0, "#0f1936");
        bg.addColorStop(1, "#050916");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, DB_W, DB_H);

      // Subtle engraved border frame
      drawRoundedRect(ctx, 14, 14, DB_W - 28, DB_H - 28, 6);
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.34)" : "rgba(207, 169, 98, 0.26)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // 2. Completed Boxes with Translucent Star-Emblems
      const boxes = g.boxes || [];
      const h = g.h || [];
      const v = g.v || [];
      const popMap = new Map();
      for (let i = dbBoxPop.length - 1; i >= 0; i -= 1) {
        const bp = dbBoxPop[i];
        const age = Math.max(0, (now - bp.startTs) / 380);
        if (age >= 1) dbBoxPop.splice(i, 1);
        else popMap.set(`${bp.br},${bp.bc}`, easeOutCubic(age));
      }

      for (let br = 0; br < n; br += 1) {
        for (let bc = 0; bc < n; bc += 1) {
          const owner = boxes[br]?.[bc];
          if (!owner) continue;
          const x = m.pad + bc * m.step + 5;
          const y = m.pad + br * m.step + 5;
          const sz = m.step - 10;
          const cx = x + sz / 2;
          const cy = y + sz / 2;
          const popScale = popMap.has(`${br},${bc}`) ? (0.45 + 0.55 * popMap.get(`${br},${bc}`)) : 1;

          ctx.save();
          ctx.translate(cx, cy);
          ctx.scale(popScale, popScale);
          drawRoundedRect(ctx, -sz / 2, -sz / 2, sz, sz, 6);
          if (owner === "human") {
            ctx.fillStyle = light ? "rgba(2, 132, 199, 0.20)" : "rgba(56, 189, 248, 0.22)";
            ctx.strokeStyle = light ? "rgba(2, 132, 199, 0.45)" : "rgba(125, 211, 252, 0.44)";
          } else {
            ctx.fillStyle = light ? "rgba(225, 29, 72, 0.17)" : "rgba(244, 63, 94, 0.22)";
            ctx.strokeStyle = light ? "rgba(225, 29, 72, 0.42)" : "rgba(251, 191, 36, 0.46)";
          }
          ctx.fill();
          ctx.lineWidth = 1.4;
          ctx.stroke();

          // Star Emblem inside completed box
          const starR = Math.min(22, sz * 0.28);
          if (owner === "human") {
            drawStarShape(ctx, 0, 0, starR, starR * 0.42, 4);
            ctx.fillStyle = light ? "rgba(2, 132, 199, 0.85)" : "rgba(125, 211, 252, 0.92)";
            ctx.fill();
          } else {
            drawStarShape(ctx, 0, 0, starR, starR * 0.46, 5);
            ctx.fillStyle = light ? "rgba(225, 29, 72, 0.82)" : "rgba(251, 113, 133, 0.92)";
            ctx.fill();
          }
          ctx.restore();
        }
      }

      // 3. Hover Capture-Box Preview Glow (when hovering a closing 4th side!)
      const previewCaps = (canAct && dbHoverEdge) ? dbWillCompleteBoxes(g, dbHoverEdge) : [];
      if (previewCaps.length > 0) {
        previewCaps.forEach(([br, bc]) => {
          const x = m.pad + bc * m.step + 6;
          const y = m.pad + br * m.step + 6;
          const sz = m.step - 12;
          ctx.save();
          drawRoundedRect(ctx, x, y, sz, sz, 6);
          ctx.fillStyle = "rgba(250, 204, 21, 0.22)";
          ctx.fill();
          ctx.strokeStyle = "#facc15";
          ctx.lineWidth = 1.6;
          ctx.setLineDash([4, 3]);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.font = "800 12px system-ui, sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = light ? "#854d0e" : "#fef08a";
          ctx.fillText("✦ 封格", x + sz / 2, y + sz / 2);
          ctx.restore();
        });
      }

      // 4. Faint Unclaimed Edge Guides
      ctx.save();
      ctx.strokeStyle = light ? "rgba(120, 96, 56, 0.20)" : "rgba(207, 169, 98, 0.16)";
      ctx.lineWidth = 1.4;
      ctx.setLineDash([3, 7]);
      for (let r = 0; r <= n; r += 1) {
        for (let c = 0; c < n; c += 1) {
          if (h[r]?.[c]) continue;
          const s = dbEdgeCoords(m, "h", r, c);
          ctx.beginPath();
          ctx.moveTo(s.x1, s.y1);
          ctx.lineTo(s.x2, s.y2);
          ctx.stroke();
        }
      }
      for (let r = 0; r < n; r += 1) {
        for (let c = 0; c <= n; c += 1) {
          if (v[r]?.[c]) continue;
          const s = dbEdgeCoords(m, "v", r, c);
          ctx.beginPath();
          ctx.moveTo(s.x1, s.y1);
          ctx.lineTo(s.x2, s.y2);
          ctx.stroke();
        }
      }
      ctx.setLineDash([]);
      ctx.restore();

      // 5. Claimed Neon-Brass Constellation Edges
      const lm = g.last_move;
      const drawClaimedEdge = (kind, r, c, owner) => {
        const s = dbEdgeCoords(m, kind, r, c);
        const isLast = lm && lm.kind === kind && lm.row === r && lm.col === c;
        ctx.save();
        ctx.lineCap = "round";
        if (isLast) {
          ctx.shadowColor = "#facc15";
          ctx.shadowBlur = 14;
        }
        ctx.strokeStyle = isLast
          ? "#fde047"
          : owner === "human"
            ? (light ? "#0284c7" : "#38bdf8")
            : (light ? "#e11d48" : "#f43f5e");
        ctx.lineWidth = isLast ? 6.2 : 5;
        ctx.beginPath();
        ctx.moveTo(s.x1, s.y1);
        ctx.lineTo(s.x2, s.y2);
        ctx.stroke();

        // Crisp inner core filament
        ctx.shadowBlur = 0;
        ctx.strokeStyle = owner === "human" ? "#e0f2fe" : "#ffe4e6";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(s.x1, s.y1);
        ctx.lineTo(s.x2, s.y2);
        ctx.stroke();
        ctx.restore();
      };

      for (let r = 0; r <= n; r += 1) {
        for (let c = 0; c < n; c += 1) {
          if (h[r]?.[c]) drawClaimedEdge("h", r, c, h[r][c]);
        }
      }
      for (let r = 0; r < n; r += 1) {
        for (let c = 0; c <= n; c += 1) {
          if (v[r]?.[c]) drawClaimedEdge("v", r, c, v[r][c]);
        }
      }

      // 6. Glowing Laser Hover Preview Line
      if (canAct && dbHoverEdge) {
        const s = dbEdgeCoords(m, dbHoverEdge.kind, dbHoverEdge.row, dbHoverEdge.col);
        const isCap = previewCaps.length > 0;
        ctx.save();
        ctx.lineCap = "round";
        ctx.shadowColor = isCap ? "rgba(250, 204, 21, 0.95)" : "rgba(56, 189, 248, 0.90)";
        ctx.shadowBlur = 14 + pulse * 4;
        ctx.strokeStyle = isCap ? "#facc15" : "#38bdf8";
        ctx.lineWidth = 5.5;
        ctx.setLineDash([10, 5]);
        ctx.beginPath();
        ctx.moveTo(s.x1, s.y1);
        ctx.lineTo(s.x2, s.y2);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();
      }

      // 7. Constellation Star-Dots (Always Crisp Above Edges)
      const dotR = n <= 4 ? 7.2 : 6.4;
      for (let r = 0; r <= n; r += 1) {
        for (let c = 0; c <= n; c += 1) {
          const x = m.pad + c * m.step;
          const y = m.pad + r * m.step;
          ctx.beginPath();
          ctx.arc(x, y, dotR, 0, Math.PI * 2);
          ctx.fillStyle = light ? "#9c7124" : "#cfa962";
          ctx.fill();
          ctx.beginPath();
          ctx.arc(x, y, dotR * 0.52, 0, Math.PI * 2);
          ctx.fillStyle = light ? "#fffdf7" : "#fef9c3";
          ctx.fill();
        }
      }

      // 8. Burst Particles on Completed Boxes
      if (dbParticles.length > 0) {
        ctx.save();
        for (let i = 0; i < dbParticles.length; i += 1) {
          const p = dbParticles[i];
          const alpha = clamp(1 - p.life / p.maxLife, 0, 1);
          ctx.globalAlpha = alpha;
          ctx.fillStyle = p.color;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r * (0.4 + 0.6 * alpha), 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }
    }

    function dbUpdateHint(room, g) {
      const hintEl = shell?.refs?.canvasHint;
      if (!hintEl) return;
      hintEl.className = "v20b2-canvas-hint";
      if (g.finished) {
        hintEl.textContent = "全部星格已封闭，可点击上方「再来一局」。";
        return;
      }
      if (!canDuelHumanAct(room, g)) {
        hintEl.textContent = room?.is_player ? `${getBotName()}正在寻找最佳连线…` : "当前为观战视角";
        return;
      }
      if (dbHoverEdge) {
        const caps = dbWillCompleteBoxes(g, dbHoverEdge);
        const dirZh = dbHoverEdge.kind === "h" ? "横边" : "竖边";
        if (caps.length >= 2) {
          hintEl.classList.add("is-ok");
          hintEl.textContent = `✦ 一举双封！点击${dirZh} (${dbHoverEdge.row}, ${dbHoverEdge.col}) 同时占领 2 格并连击再动！`;
        } else if (caps.length === 1) {
          hintEl.classList.add("is-ok");
          hintEl.textContent = `✦ 封格连击！点击${dirZh} (${dbHoverEdge.row}, ${dbHoverEdge.col}) 占领星格并获得额外回合！`;
        } else {
          hintEl.textContent = `点击点亮${dirZh} (${dbHoverEdge.row}, ${dbHoverEdge.col})`;
        }
        return;
      }
      hintEl.textContent = "将光标移至任意相邻星点之间预览激光连线，点击即可连线封格！";
    }

    function bindDotsBoxesCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "dots_boxes" || !canDuelHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, DB_W, DB_H);
        if (!pt) return;
        const edge = dbFindNearestEdge(g, pt.x, pt.y);
        const same = edge && dbHoverEdge &&
          edge.kind === dbHoverEdge.kind &&
          edge.row === dbHoverEdge.row &&
          edge.col === dbHoverEdge.col;
        if (!same && (edge || dbHoverEdge)) {
          dbHoverEdge = edge;
          dbUpdateHint(room, g);
          drawDotsBoxesCanvas(performance.now());
          if (shouldAnimateActive()) ensureRaf();
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (!dbHoverEdge) return;
        dbHoverEdge = null;
        const room = host.getRoom?.();
        if (room?.game && room.game_type === "dots_boxes") {
          dbUpdateHint(room, room.game);
          drawDotsBoxesCanvas(performance.now());
        }
      });

      canvas.addEventListener("click", (event) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "dots_boxes" || !canDuelHumanAct(room, g)) return;
        const pt = canvasPoint(canvas, event, DB_W, DB_H);
        if (!pt) return;
        const edge = dbFindNearestEdge(g, pt.x, pt.y);
        if (!edge) return;
        dbHoverEdge = null;
        getSfx().click?.();
        postAction({ action: "draw", kind: edge.kind, row: edge.row, col: edge.col }, "连线操作失败");
      });
    }

    function renderDotsBoxes(sh, room) {
      const g = room?.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.dots_boxes.size}:${lobbyOpts.dots_boxes.first_player}:${busy}`;
        if (renderKeys.dots_boxes === key) return;
        renderKeys.dots_boxes = key;
        renderLobby(sh, room, "dots_boxes");
        return;
      }

      maybeCelebrate(room, g);

      // Detect newly completed boxes -> trigger pop & starburst particles + combo counter
      const lm = g.last_move;
      const lmSig = lm ? `${g.move_count}:${lm.kind}:${lm.row}:${lm.col}` : `0`;
      if (lmSig !== dbLastMoveSig) {
        const prev = dbLastMoveSig;
        dbLastMoveSig = lmSig;
        dbHoverEdge = null;
        if (lm && Array.isArray(lm.completed_boxes) && lm.completed_boxes.length > 0) {
          dbComboStreak = lm.actor === "human" ? (dbComboStreak + lm.completed_boxes.length) : 0;
          if (prev && !isLite()) {
            const m = dbGridMetrics(g.size);
            const ts = performance.now();
            lm.completed_boxes.forEach(([br, bc]) => {
              dbBoxPop.push({ br, bc, actor: lm.actor, startTs: ts });
              dbSpawnBurst(m, br, bc, lm.actor);
            });
            getSfx().chime?.();
          }
        } else {
          dbComboStreak = 0;
        }
      }

      const hScore = Number(g.scores?.human ?? 0);
      const bScore = Number(g.scores?.bot ?? 0);
      const totalBoxes = Number(g.total_boxes || (g.size || 5) * (g.size || 5));
      const winTarget = Math.floor(totalBoxes / 2) + 1;
      const rKey = [
        room.room_id || "",
        room.status,
        room.is_player ? 1 : 0,
        g.viewer_id || "",
        g.move_count,
        g.turn,
        g.finished,
        g.winner,
        g.size,
        hScore,
        bScore,
        g.edges_remaining,
        lm?.extra_turn ? 1 : 0,
        dbComboStreak,
        resignConfirm.dots_boxes,
        busy,
      ].join("|");

      if (renderKeys.dots_boxes !== rKey) {
        renderKeys.dots_boxes = rKey;
        renderCommonActiveChrome(sh, room, g, "dots_boxes", [
          { text: `${g.size || 5}×${g.size || 5} 星格`, cls: "is-gold" },
          { text: `余边 ${g.edges_remaining ?? 0}` },
        ]);

        const refs = sh.refs;
        const canAct = canDuelHumanAct(room, g);

        // 1. Live Score Tally Cards
        refs.hudBox.replaceChildren();
        const mkCard = (side, name, score, active) => {
          const card = el("div", `v20b2-duel-card is-${side}${active ? " is-active" : ""}`);
          const head = el("div", "v20b2-duel-head");
          const nm = el("span", "v20b2-duel-name");
          nm.append(el("span", `v20b2-pawn-badge is-${side}`), el("span", "", name));
          head.append(nm, el("span", `v20b2-duel-score-big is-${side}`, `${score} 格`));
          const stat = el("div", "v20b2-duel-stat-row");
          stat.append(
            el("span", "", `胜局线 ${score}/${winTarget}`),
            el("span", "", `占比 ${Math.round((score / Math.max(totalBoxes, 1)) * 100)}%`),
          );
          const prog = el("progress", `v20b2-progress-track is-${side}`);
          prog.max = winTarget;
          prog.value = Math.min(score, winTarget);
          card.append(head, stat, prog);
          return card;
        };
        refs.hudBox.append(
          mkCard("human", "你（苍蓝星徽）", hScore, !g.finished && g.turn === "human"),
          mkCard("bot", `${shortName(getBotName(), 6)}（绯金星徽）`, bScore, !g.finished && g.turn === "bot"),
        );

        // 2. Combo / Extra Turn Banner
        if (!g.finished && lm?.extra_turn) {
          refs.fxBanner.hidden = false;
          const cnt = Array.isArray(lm.completed_boxes) ? lm.completed_boxes.length : 1;
          if (lm.actor === "human") {
            const streakTag = dbComboStreak >= 2 ? `（累计连收 ${dbComboStreak} 格）` : "";
            refs.fxBanner.textContent = cnt >= 2
              ? `✦ 一举双封 · 连击再动！${streakTag} 继续点亮下一条星线！`
              : `✦ 连击再动！${streakTag} 封格成功，请继续连线！`;
          } else {
            refs.fxBanner.textContent = `✦ ${shortName(getBotName(), 6)}封格触发连击再动…`;
          }
        } else {
          refs.fxBanner.hidden = true;
        }

        refs.canvas.classList.toggle("is-disabled", !canAct);
        dbUpdateHint(room, g);
      }

      drawDotsBoxesCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ========================================================================
       Unified 60fps Animation Scheduler & Public Lifecycle API
       ======================================================================== */

    function shouldAnimateActive() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!room || !g || room.status === "setup" || room.status === "waiting") return false;
      if (isLite()) return false;
      const t = room.game_type;

      if (t === "chinese_checkers") {
        return Boolean(ccAnim || (canMultiHumanAct(room, g) && !g.finished));
      }
      if (t === "quoridor") {
        return Boolean(qdPawnAnim || (canDuelHumanAct(room, g) && qdMode === "move"));
      }
      if (t === "mancala") {
        return Boolean(mcAnim || (canDuelHumanAct(room, g) && mcHoverPit >= 0));
      }
      if (t === "dots_boxes") {
        return Boolean(dbParticles.length > 0 || dbBoxPop.length > 0 || (canDuelHumanAct(room, g) && dbHoverEdge));
      }
      return false;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      dbLastFrameTs = performance.now();
      const tick = (now) => {
        const dtSec = clamp((now - dbLastFrameTs) / 1000, 0.001, 0.05);
        dbLastFrameTs = now;
        const room = host.getRoom?.();
        const t = room?.game_type;

        if (!shouldAnimateActive()) {
          rafId = 0;
          redrawActiveCanvas();
          return;
        }

        if (t === "chinese_checkers") {
          drawCheckersCanvas(now);
        } else if (t === "quoridor") {
          drawQuoridorCanvas(now);
        } else if (t === "mancala") {
          drawMancalaCanvas(now);
        } else if (t === "dots_boxes") {
          dbStepParticles(dtSec);
          drawDotsBoxesCanvas(now);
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
      if (resignTimer) {
        window.clearTimeout(resignTimer);
        resignTimer = 0;
      }
      detachKeys();
      ccAnim = null;
      qdPawnAnim = null;
      mcAnim = null;
      dbParticles = [];
      dbBoxPop = [];
    }

    function redrawActiveCanvas() {
      const room = host.getRoom?.();
      if (!room?.game) return;
      const now = performance.now();
      if (room.game_type === "chinese_checkers") {
        drawCheckersCanvas(now);
      } else if (room.game_type === "quoridor") {
        drawQuoridorCanvas(now);
      } else if (room.game_type === "mancala") {
        drawMancalaCanvas(now);
      } else if (room.game_type === "dots_boxes") {
        drawDotsBoxesCanvas(now);
      }
      if (shouldAnimateActive()) ensureRaf();
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      V20_BOARD2_GAMES.forEach((k) => {
        renderKeys[k] = "";
        rulesOpen[k] = false;
        resignConfirm[k] = false;
      });

      ccSelectedKey = "";
      ccHoverKey = "";
      ccLastMoveSig = "";
      ccNodeByKey = new Map();

      qdMode = "move";
      qdHoverCell = null;
      qdHoverWall = null;
      qdTouchWall = null;
      qdShowGuide = true;
      qdLastMoveSig = "";

      mcHoverPit = -1;
      mcLastMoveSig = "";

      dbHoverEdge = null;
      dbLastMoveSig = "";
      dbComboStreak = 0;

      shell = null;
    }

    function render() {
      const room = host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_BOARD2_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === "v20_board2") {
          stage.replaceChildren();
          delete stage.dataset.v20Owner;
          delete stage.dataset.v20Game;
          shell = null;
        }
        return;
      }

      if (t !== "quoridor") detachKeys();
      if (!stage) return;
      stage.hidden = false;
      const sh = ensureShell(stage, t);

      if (t === "chinese_checkers") renderChineseCheckers(sh, room);
      else if (t === "quoridor") renderQuoridor(sh, room);
      else if (t === "mancala") renderMancala(sh, room);
      else if (t === "dots_boxes") renderDotsBoxes(sh, room);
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

  window.GameCompanionV20_BOARD2 = {
    createModule,
    create: createModule,
  };
})();
