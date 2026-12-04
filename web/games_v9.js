(() => {
  "use strict";

  /* ========================================================================
     Shared Constants & Geometry Helpers (Strict CSP · Zero inline style mutations)
     ======================================================================== */

  const AZUL_COLORS = ["emerald", "amber", "sapphire", "ruby", "amethyst"];
  const AZUL_META = {
    emerald: { sym: "◆", name: "翠玉" },
    amber: { sym: "☀", name: "琥珀" },
    sapphire: { sym: "≈", name: "星蓝" },
    ruby: { sym: "❀", name: "绯红" },
    amethyst: { sym: "★", name: "紫晶" },
    starter: { sym: "★", name: "先手" },
  };
  const AZUL_FLOOR_PENALTIES = [-1, -1, -2, -2, -2, -3, -3];

  const LC_PIECE_NAMES = {
    sphinx: "激光塔",
    pharaoh: "法老核心",
    anubis: "护盾方尖碑",
    pyramid: "单面棱镜",
    scarab: "双面晶镜",
  };
  const LC_DIR_DELTAS = [
    [-1, 0], // 0 N
    [0, 1],  // 1 E
    [1, 0],  // 2 S
    [0, -1], // 3 W
  ];

  // Tsuro 8 clockwise perimeter ports (0..7) matching tsuro.py exactly
  const TSURO_PORTS = [
    { x: 1 / 3, y: 0, nx: 0, ny: 1 },     // 0 top-left
    { x: 2 / 3, y: 0, nx: 0, ny: 1 },     // 1 top-right
    { x: 1, y: 1 / 3, nx: -1, ny: 0 },    // 2 right-top
    { x: 1, y: 2 / 3, nx: -1, ny: 0 },    // 3 right-bottom
    { x: 2 / 3, y: 1, nx: 0, ny: -1 },    // 4 bottom-right
    { x: 1 / 3, y: 1, nx: 0, ny: -1 },    // 5 bottom-left
    { x: 0, y: 2 / 3, nx: 1, ny: 0 },     // 6 left-bottom
    { x: 0, y: 1 / 3, nx: 1, ny: 0 },     // 7 left-top
  ];
  const TSURO_CROSS = {
    0: [-1, 0, 5],
    1: [-1, 0, 4],
    2: [0, 1, 7],
    3: [0, 1, 6],
    4: [1, 0, 1],
    5: [1, 0, 0],
    6: [0, -1, 3],
    7: [0, -1, 2],
  };

  // Peggle constants matching peggle.py bit-for-bit
  const PG_W = 600;
  const PG_H = 680;
  const PG_LX = 300;
  const PG_LY = 44;
  const PG_BARREL = 26;
  const PG_RBALL = 8.5;
  const PG_RPEG = 13.0;
  const PG_COLL = PG_RBALL + PG_RPEG;
  const PG_COLL_SQ = PG_COLL * PG_COLL;
  const PG_G = 560;
  const PG_V = 620;
  const PG_DT = 1 / 120;
  const PG_WALL_REST = 0.86;
  const PG_PEG_REST = 0.84;
  const PG_MIN_ANG = -76;
  const PG_MAX_ANG = 76;
  const PG_BUCKET_Y = 648;
  const PG_BUCKET_W = 112;
  const PG_BUCKET_CX = 300;
  const PG_BUCKET_AMP = 215;
  const PG_BUCKET_OMEGA = 1.35;
  const PG_NOVA_R = 82;

  const PG_BOARD_LABELS = {
    "": "随机星图",
    star_sanctuary: "星穹圣殿",
    jade_rings: "翠影双环",
    neon_galaxy: "霓虹银河",
  };

  // Lightweight deterministic preview silhouettes for Peggle setup stage
  function buildPeggleSetupPreview(boardId) {
    const id = boardId || "star_sanctuary";
    const pts = [];
    if (id === "jade_rings") {
      [168, 432].forEach((cx) => {
        pts.push({ x: cx, y: 356, kind: "nova", alive: true });
        for (let k = 0; k < 8; k += 1) {
          const a = (k * Math.PI) / 4;
          pts.push({ x: cx + 78 * Math.cos(a), y: 356 + 78 * Math.sin(a), kind: k % 2 === 0 ? "core" : "star", alive: true });
        }
      });
      [290, 356, 422].forEach((y) => pts.push({ x: 300, y, kind: "core", alive: true }));
      [242, 358].forEach((x) => pts.push({ x, y: 230, kind: "prism", alive: true }));
      [96, 164, 232, 300, 368, 436, 504].forEach((x, i) => {
        pts.push({ x, y: [200, 174, 160, 156, 160, 174, 200][i], kind: i % 2 ? "core" : "star", alive: true });
      });
      return pts;
    }
    if (id === "neon_galaxy") {
      const half = [
        [246, 330, "nova"], [178, 342, "core"], [108, 352, "star"],
        [312, 294, "core"], [234, 260, "core"], [160, 276, "star"],
        [88, 286, "core"], [382, 274, "star"], [454, 288, "core"],
        [296, 224, "prism"], [366, 208, "core"], [438, 218, "star"],
        [222, 188, "star"], [152, 206, "core"], [294, 158, "star"],
      ];
      half.forEach(([x, y, kind]) => {
        pts.push({ x, y, kind, alive: true });
        pts.push({ x: 600 - x, y: 712 - y, kind, alive: true });
      });
      return pts;
    }
    // star_sanctuary
    const rows = [
      [[120, 180, 240, 300, 360, 420, 480], [204, 178, 162, 156, 162, 178, 204], ["star", "core", "star", "core", "star", "core", "star"]],
      [[76, 140, 204, 268, 332, 396, 460, 524], [268, 250, 242, 236, 236, 242, 250, 268], ["star", "prism", "core", "star", "star", "core", "prism", "star"]],
      [[108, 172, 236, 300, 364, 428, 492], [328, 314, 304, 298, 304, 314, 328], ["core", "star", "core", "star", "core", "star", "core"]],
      [[74, 138, 206, 270, 330, 394, 462, 526], [394, 382, 376, 370, 370, 376, 382, 394], ["star", "core", "nova", "core", "core", "nova", "core", "star"]],
      [[108, 172, 236, 300, 364, 428, 492], [462, 446, 444, 448, 444, 446, 462], ["star", "star", "core", "core", "core", "star", "star"]],
      [[84, 156, 228, 300, 372, 444, 516], [532, 518, 524, 536, 524, 518, 532], ["star", "core", "star", "star", "star", "core", "star"]],
    ];
    rows.forEach(([xs, ys, kinds]) => {
      xs.forEach((x, idx) => pts.push({ x, y: ys[idx], kind: kinds[idx], alive: true }));
    });
    return pts;
  }

  // Deterministic starfield points for Tsuro & Peggle cosmic canvases
  const COSMIC_STARS = Array.from({ length: 68 }, (_, i) => {
    const s1 = Math.sin(i * 127.1 + 311.7) * 43758.5453;
    const s2 = Math.sin(i * 269.5 + 183.3) * 43758.5453;
    const s3 = Math.sin(i * 419.2 + 71.9) * 43758.5453;
    return {
      u: s1 - Math.floor(s1),
      v: s2 - Math.floor(s2),
      r: 0.7 + (s3 - Math.floor(s3)) * 1.6,
      phase: (i * 0.93) % (Math.PI * 2),
      tint: i % 5 === 0 ? "#fde68a" : i % 3 === 0 ? "#99f6e4" : "#e2e8f0",
    };
  });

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

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function deepClone(obj) {
    try {
      return JSON.parse(JSON.stringify(obj));
    } catch (_err) {
      return obj;
    }
  }

  function playChimeStep(host, step, variant = "crystal") {
    if (typeof host.SoundFX?.chimeStep === "function") {
      host.SoundFX.chimeStep(step, variant);
    } else {
      host.SoundFX?.chime?.();
    }
  }

  function renderHistoryPills(el, lines, emptyText) {
    if (!el) return;
    el.replaceChildren();
    if (!lines.length) {
      const span = document.createElement("span");
      span.className = "v9-sub-meta";
      span.textContent = emptyText;
      el.appendChild(span);
      return;
    }
    lines.slice(-6).reverse().forEach((line) => {
      if (!line) return;
      const item = document.createElement("div");
      item.className = "v4-history-item";
      item.textContent = line;
      el.appendChild(item);
    });
  }

  function rotateTsuroPairs(pairs, rotSteps) {
    const shift = (((Number(rotSteps) || 0) % 4) + 4) % 4 * 2;
    return (Array.isArray(pairs) ? pairs : []).map(([a, b]) => [
      (Number(a) + shift) % 8,
      (Number(b) + shift) % 8,
    ]);
  }

  function tsuroBezierPoints(ox, oy, size, pA, pB) {
    const a = TSURO_PORTS[pA];
    const b = TSURO_PORTS[pB];
    const x0 = ox + a.x * size;
    const y0 = oy + a.y * size;
    const x3 = ox + b.x * size;
    const y3 = oy + b.y * size;
    const sameEdge = Math.floor(pA / 2) === Math.floor(pB / 2);
    const pull = sameEdge ? size * 0.30 : size * 0.42;
    return [
      { x: x0, y: y0 },
      { x: x0 + a.nx * pull, y: y0 + a.ny * pull },
      { x: x3 + b.nx * pull, y: y3 + b.ny * pull },
      { x: x3, y: y3 },
    ];
  }

  function evalCubic(pts, t) {
    const u = 1 - t;
    const tt = t * t;
    const uu = u * u;
    const uuu = uu * u;
    const ttt = tt * t;
    return {
      x: uuu * pts[0].x + 3 * uu * t * pts[1].x + 3 * u * tt * pts[2].x + ttt * pts[3].x,
      y: uuu * pts[0].y + 3 * uu * t * pts[1].y + 3 * u * tt * pts[2].y + ttt * pts[3].y,
    };
  }

  function evalCubicTangent(pts, t) {
    const u = 1 - t;
    return {
      x: 3 * u * u * (pts[1].x - pts[0].x) + 6 * u * t * (pts[2].x - pts[1].x) + 3 * t * t * (pts[3].x - pts[2].x),
      y: 3 * u * u * (pts[1].y - pts[0].y) + 6 * u * t * (pts[2].y - pts[1].y) + 3 * t * t * (pts[3].y - pts[2].y),
    };
  }

  function createModule(host) {
    let busy = false;
    let rafId = 0;

    // ===================== Laser Chess State =====================
    const LC_W = 760;
    const LC_H = 616;
    const LC_PAD = 20;
    const LC_CELL = 72;
    let lcRoomId = "";
    let lcHydrated = false;
    let lcLastSeq = 0;
    let lcSelected = null; // { r, c }
    let lcHover = null; // { r, c }
    let lcPrevBoard = null;
    let lcQueue = [];
    let lcActiveEv = null;
    let lcBeamStart = 0;
    let lcBeamDuration = 600;
    let lcBouncePlayed = 0;
    let lcImpactPlayed = false;
    let lcParticles = [];
    let lcHoldTimer = 0;
    let lcDisplayBoard = null;
    let lcLastStaticLaser = null;
    let lcLastRenderKey = "";

    // ===================== Azul State =====================
    let azRoomId = "";
    let azHydrated = false;
    let azLastSeq = 0;
    let azSelection = null; // { source, factoryIndex, color }
    let azMobileTab = "human";
    let azQueue = [];
    let azPlaybackActive = false;
    let azPlaybackState = null;
    let azPlaybackStep = null;
    let azPlaybackTimer = 0;
    let azFreshWallKeys = new Set();
    let azLastRenderKey = "";

    // ===================== Chain Reaction State =====================
    const CR_W = 792;
    const CR_H = 540;
    const CR_PAD = 18;
    const CR_CELL = 84;
    let crRoomId = "";
    let crHydrated = false;
    let crLastSeq = 0;
    let crHover = null;
    let crQueue = [];
    let crPlaybackActive = false;
    let crDisplayBoard = null;
    let crActiveEv = null;
    let crWaveIndex = -1;
    let crWaveStart = 0;
    let crWaveDur = 240;
    let crRunningExplosions = 0;
    let crPlaceRipple = null;
    let crFlashCells = []; // { r, c, owner, start }
    let crLastBoardBackup = null;
    let crBackupSeq = -1;
    let crPrevMaxCascade = 0;
    let crBadgeTimer = 0;
    let crLastRenderKey = "";
    let crSpriteCache = { key: "", sprites: null, bg: null };

    // ===================== Tsuro State =====================
    const TS_W = 640;
    const TS_H = 640;
    const TS_PAD = 32;
    const TS_CELL = 96;
    let tsRoomId = "";
    let tsHydrated = false;
    let tsLastSeq = 0;
    let tsSelectedIdx = 0;
    let tsRotation = 0;
    let tsQueue = [];
    let tsPlaybackActive = false;
    let tsActiveEv = null;
    let tsDisplayBoard = null;
    let tsDisplayShips = null;
    let tsSegStart = 0;
    let tsSegIndex = 0;
    let tsTrails = { human: [], bot: [] };
    let tsExplosions = []; // { x, y, owner, start }
    let tsLastBoardBackup = null;
    let tsLastShipsBackup = null;
    let tsLastRenderKey = "";

    // ===================== Peggle State =====================
    let pgRoomId = "";
    let pgHydrated = false;
    let pgLastSeq = 0;
    let pgSelectedBoard = "";
    let pgAimAngle = 0;
    let pgDragging = false;
    let pgLastDragPt = null;
    let pgQueue = [];
    let pgPlaybackActive = false;
    let pgActiveEv = null;
    let pgSubPhase = ""; // "telegraph" | "flight" | "dissolve"
    let pgPhaseStart = 0;
    let pgTelegraphFrom = 0;
    let pgFlightT = 0;
    let pgHitApplied = 0;
    let pgLitPegIds = new Set();
    let pgPopups = []; // { x, y, text, color, start }
    let pgRipples = []; // { x, y, maxR, color, start }
    let pgParticles = []; // { x, y, vx, vy, color, life, maxLife, r }
    let pgDisplayPegs = null;
    let pgDisplayStats = null;
    let pgPrevPegsBackup = null;
    let pgPrevStatsBackup = null;
    let pgBackupSeq = -1;
    let pgPreviewCache = { key: "", pts: [] };
    let pgSpriteCache = { key: "", pegs: null, bg: null };
    let pgBannerTimer = 0;
    let pgFeverTimer = 0;
    let pgLastRenderKey = "";

    function isLite() {
      return Boolean(host.isLiteEffects?.());
    }

    function isLight() {
      return host.getTheme?.() === "light";
    }

    function botName() {
      return host.botName ? host.botName() : "Bot";
    }

    function isPlaybackRunning(gameType) {
      const type = gameType || host.getRoom()?.game_type;
      if (type === "laser_chess") return Boolean(lcActiveEv || lcQueue.length);
      if (type === "azul") return Boolean(azPlaybackActive || azQueue.length);
      if (type === "chain_reaction") return Boolean(crPlaybackActive || crQueue.length);
      if (type === "tsuro") return Boolean(tsPlaybackActive || tsQueue.length);
      if (type === "peggle") return Boolean(pgPlaybackActive || pgQueue.length);
      return false;
    }

    function getStartPayload(gameType) {
      if (gameType === "peggle" && pgSelectedBoard) {
        return { board_id: pgSelectedBoard };
      }
      return {};
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      window.clearTimeout(lcHoldTimer);
      window.clearTimeout(azPlaybackTimer);
      window.clearTimeout(crBadgeTimer);
      window.clearTimeout(pgBannerTimer);
      window.clearTimeout(pgFeverTimer);
      lcHoldTimer = 0;
      azPlaybackTimer = 0;
      crBadgeTimer = 0;
      pgBannerTimer = 0;
      pgFeverTimer = 0;
      lcQueue = [];
      lcActiveEv = null;
      lcDisplayBoard = null;
      lcParticles = [];
      azQueue = [];
      azPlaybackActive = false;
      azPlaybackState = null;
      azPlaybackStep = null;
      crQueue = [];
      crPlaybackActive = false;
      crActiveEv = null;
      crDisplayBoard = null;
      crFlashCells = [];
      tsQueue = [];
      tsPlaybackActive = false;
      tsActiveEv = null;
      tsDisplayBoard = null;
      tsDisplayShips = null;
      tsExplosions = [];
      pgQueue = [];
      pgPlaybackActive = false;
      pgActiveEv = null;
      pgSubPhase = "";
      pgDisplayPegs = null;
      pgDisplayStats = null;
      pgPopups = [];
      pgRipples = [];
      pgParticles = [];
      const chainBadge = document.getElementById("crChainBadge");
      if (chainBadge) chainBadge.hidden = true;
      const lcBanner = document.getElementById("lcLaserBanner");
      if (lcBanner) lcBanner.hidden = true;
      const pgFever = document.getElementById("pgFeverBanner");
      if (pgFever) pgFever.hidden = true;
      const pgBucket = document.getElementById("pgBucketBanner");
      if (pgBucket) pgBucket.hidden = true;
    }

    function resetTransient() {
      stopAllEffects();
      lcRoomId = "";
      lcHydrated = false;
      lcLastSeq = 0;
      lcSelected = null;
      lcHover = null;
      lcPrevBoard = null;
      lcLastStaticLaser = null;
      lcLastRenderKey = "";

      azRoomId = "";
      azHydrated = false;
      azLastSeq = 0;
      azSelection = null;
      azFreshWallKeys = new Set();
      azLastRenderKey = "";

      crRoomId = "";
      crHydrated = false;
      crLastSeq = 0;
      crHover = null;
      crLastBoardBackup = null;
      crBackupSeq = -1;
      crPrevMaxCascade = 0;
      crLastRenderKey = "";

      tsRoomId = "";
      tsHydrated = false;
      tsLastSeq = 0;
      tsSelectedIdx = 0;
      tsRotation = 0;
      tsLastBoardBackup = null;
      tsLastShipsBackup = null;
      tsLastRenderKey = "";

      pgRoomId = "";
      pgHydrated = false;
      pgLastSeq = 0;
      pgAimAngle = 0;
      pgDragging = false;
      pgLastDragPt = null;
      pgLitPegIds = new Set();
      pgPrevPegsBackup = null;
      pgPrevStatsBackup = null;
      pgBackupSeq = -1;
      pgPreviewCache = { key: "", pts: [] };
      pgLastRenderKey = "";
    }

    async function sendAction(endpointAction, payload, onSuccess) {
      const room = host.getRoom();
      if (!room || busy) return;
      busy = true;
      try {
        const data = await host.request("POST", endpointAction, {
          visitor_token: host.getVisitorToken(),
          ...payload,
        });
        if (data?.room) host.setRoom(data.room);
        if (typeof onSuccess === "function") onSuccess(data);
        host.render();
      } catch (error) {
        host.showToast(error?.message || "操作失败");
        try { await host.loadState(); } catch (_ignored) { /* polling recovers */ }
      } finally {
        busy = false;
        host.render();
      }
    }

    function ensureRaf() {
      if (rafId) return;
      const type = host.getRoom()?.game_type;
      const needsAmbient = !isLite() && ["laser_chess", "chain_reaction", "tsuro", "peggle"].includes(type);
      const needsPlayback = isPlaybackRunning(type);
      if (!needsAmbient && !needsPlayback) return;
      rafId = window.requestAnimationFrame(tickRaf);
    }

    function tickRaf(now) {
      rafId = 0;
      const room = host.getRoom();
      const type = room?.game_type;
      if (!room || !["laser_chess", "chain_reaction", "tsuro", "peggle"].includes(type)) return;

      if (type === "laser_chess") drawLaserChessCanvas(now);
      else if (type === "chain_reaction") drawChainReactionCanvas(now);
      else if (type === "tsuro") drawTsuroCanvas(now);
      else if (type === "peggle") drawPeggleCanvas(now);

      const keepGoing = isPlaybackRunning(type)
        || (!isLite() && (room.game || type === "peggle" || type === "tsuro"))
        || lcParticles.length > 0
        || crFlashCells.length > 0
        || tsExplosions.length > 0
        || pgParticles.length > 0;
      if (keepGoing) {
        rafId = window.requestAnimationFrame(tickRaf);
      }
    }

    function redrawActiveCanvas() {
      const type = host.getRoom()?.game_type;
      const now = performance.now();
      if (type === "laser_chess") drawLaserChessCanvas(now);
      else if (type === "chain_reaction") drawChainReactionCanvas(now);
      else if (type === "tsuro") {
        drawTsuroCanvas(now);
        renderTsuroHandCanvases();
      } else if (type === "peggle") drawPeggleCanvas(now);
      ensureRaf();
    }

    /* ======================================================================
       GAME 26: 《星镜折射》 Laser Mirror Chess (8x10 High-DPI Canvas + VFX)
       ====================================================================== */

    function lcCountPieces(boardData) {
      let human = 0;
      let bot = 0;
      if (Array.isArray(boardData)) {
        for (let r = 0; r < boardData.length; r += 1) {
          const row = boardData[r];
          if (!Array.isArray(row)) continue;
          for (let c = 0; c < row.length; c += 1) {
            const p = row[c];
            if (p?.owner === "human") human += 1;
            else if (p?.owner === "bot") bot += 1;
          }
        }
      }
      return { human, bot };
    }

    function lcCellCenter(r, c) {
      return {
        x: LC_PAD + (c + 0.5) * LC_CELL,
        y: LC_PAD + (r + 0.5) * LC_CELL,
      };
    }

    function lcBuildPreHitBoard(ev, prevBoard) {
      const boardAfter = ev?.state_after?.board;
      if (!Array.isArray(boardAfter)) return null;
      const copy = deepClone(boardAfter);
      const hit = ev.destroyed;
      if (hit && copy[hit.r] && copy[hit.r][hit.c] === null) {
        const oldPiece = prevBoard?.[hit.r]?.[hit.c];
        const movedIntoHit = ev.move && ev.move.to_r === hit.r && ev.move.to_c === hit.c;
        copy[hit.r][hit.c] = {
          type: hit.piece_type,
          owner: hit.owner,
          ori: movedIntoHit ? (ev.move.new_ori ?? 0) : (oldPiece?.ori ?? 0),
        };
      }
      return copy;
    }

    function lcSegmentPoints(laser) {
      const segs = Array.isArray(laser?.segments) ? laser.segments : [];
      if (!segs.length) return [];
      const out = [];
      const minX = LC_PAD;
      const maxX = LC_PAD + 10 * LC_CELL;
      const minY = LC_PAD;
      const maxY = LC_PAD + 8 * LC_CELL;

      segs.forEach((seg, idx) => {
        const a = lcCellCenter(seg.from_r, seg.from_c);
        let x1 = a.x;
        let y1 = a.y;
        if (idx === 0 && typeof laser.origin_dir === "number") {
          const [dr, dc] = LC_DIR_DELTAS[laser.origin_dir % 4] || [0, 0];
          x1 += dc * 22;
          y1 += dr * 22;
        }
        const b = lcCellCenter(seg.to_r, seg.to_c);
        const x2 = clamp(b.x, minX, maxX);
        const y2 = clamp(b.y, minY, maxY);
        const len = Math.hypot(x2 - x1, y2 - y1);
        out.push({ x1, y1, x2, y2, len, to_r: seg.to_r, to_c: seg.to_c });
      });
      return out;
    }

    function startNextLaserEvent() {
      window.clearTimeout(lcHoldTimer);
      lcHoldTimer = 0;
      if (!lcQueue.length) {
        lcActiveEv = null;
        lcDisplayBoard = null;
        const g = host.getRoom()?.game;
        if (g?.board) lcPrevBoard = deepClone(g.board);
        const banner = document.getElementById("lcLaserBanner");
        if (banner) banner.hidden = true;
        lcLastRenderKey = "";
        host.render();
        return;
      }

      const ev = lcQueue.shift();
      lcActiveEv = ev;
      lcBouncePlayed = 0;
      lcImpactPlayed = false;
      lcDisplayBoard = lcBuildPreHitBoard(ev, lcPrevBoard) || ev.state_after?.board || null;
      lcLastStaticLaser = ev.laser || null;

      const pts = lcSegmentPoints(ev.laser);
      const totalLen = pts.reduce((acc, s) => acc + s.len, 0);
      lcBeamDuration = isLite() ? 220 : clamp(totalLen * 0.85, 340, 1450);
      lcBeamStart = performance.now();

      const banner = document.getElementById("lcLaserBanner");
      if (banner) {
        const who = ev.actor === "human" ? "你" : botName();
        const bounces = Number(ev.laser?.bounce_count || 0);
        const hitName = ev.destroyed ? (LC_PIECE_NAMES[ev.destroyed.piece_type] || "棋子") : "";
        banner.className = `lc-laser-banner${ev.actor === "bot" ? " is-bot" : ""}${ev.destroyed ? " is-kill" : ""}`;
        banner.textContent = ev.destroyed
          ? `${who}发射激光 · 折射 ${bounces} 次 · 击碎${ev.destroyed.owner === "human" ? "我方" : "敌方"}${hitName}！`
          : ev.laser?.outcome === "absorbed"
          ? `${who}发射激光 · 折射 ${bounces} 次 · 被神盾正面吸收`
          : `${who}发射激光 · 折射 ${bounces} 次`;
        banner.hidden = false;
      }

      if (ev.action_kind === "move") host.SoundFX?.wood?.();
      else host.SoundFX?.flip?.();

      lcLastRenderKey = "";
      renderLaserChess(true);
      ensureRaf();
      drawLaserChessCanvas(performance.now());
    }

    function enqueueLaserEvents(room, g) {
      const seq = Number(g.action_seq || 0);
      if (lcRoomId !== room.room_id || seq < lcLastSeq) {
        window.clearTimeout(lcHoldTimer);
        lcRoomId = room.room_id;
        lcHydrated = false;
        lcLastSeq = 0;
        lcQueue = [];
        lcActiveEv = null;
        lcDisplayBoard = null;
        lcSelected = null;
        lcLastStaticLaser = g.last_laser || null;
      }
      if (!lcHydrated) {
        lcHydrated = true;
        lcLastSeq = seq;
        lcPrevBoard = deepClone(g.board);
        lcLastStaticLaser = g.last_laser || null;
        return;
      }
      const events = Array.isArray(g.turn_events) ? g.turn_events : [];
      const fresh = events.filter((ev) => Number(ev?.seq || 0) > lcLastSeq && ev.action_kind !== "resign");
      if (!fresh.length) {
        if (!lcActiveEv) lcPrevBoard = deepClone(g.board);
        return;
      }
      lcLastSeq = Number(fresh[fresh.length - 1].seq || seq);
      lcSelected = null;
      fresh.forEach((ev) => lcQueue.push(ev));
      if (!lcActiveEv) startNextLaserEvent();
    }

    function drawLaserPiece(ctx, piece, cx, cy, now, light, isSelected) {
      const isHuman = piece.owner === "human";
      const main = isHuman
        ? (light ? "#0f8a5f" : "#10b981")
        : (light ? "#c26d0a" : "#f59e0b");
      const bright = isHuman
        ? (light ? "#34d399" : "#6ee7b7")
        : (light ? "#fbbf24" : "#fde68a");
      const deep = isHuman
        ? (light ? "#064e3b" : "#064e3b")
        : (light ? "#78350f" : "#5c2608");
      const ori = Number(piece.ori || 0) % 4;

      ctx.save();
      ctx.translate(cx, cy);

      if (isSelected) {
        ctx.beginPath();
        ctx.arc(0, 0, 31, 0, Math.PI * 2);
        ctx.strokeStyle = "#5eead4";
        ctx.lineWidth = 2.6;
        ctx.stroke();
      }

      if (piece.type === "pharaoh") {
        // Radiant lotus crystal core
        const pulse = isLite() ? 0.5 : (0.5 + 0.5 * Math.sin(now * 0.0045));
        const aura = ctx.createRadialGradient(0, 0, 6, 0, 0, 29 + pulse * 4);
        aura.addColorStop(0, isHuman ? "rgba(94, 234, 212, 0.55)" : "rgba(251, 191, 36, 0.55)");
        aura.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = aura;
        ctx.beginPath();
        ctx.arc(0, 0, 32, 0, Math.PI * 2);
        ctx.fill();

        // 8-point royal medallion
        ctx.beginPath();
        for (let i = 0; i < 16; i += 1) {
          const r = i % 2 === 0 ? 24 : 15;
          const a = (i * Math.PI) / 8;
          if (i === 0) ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r);
          else ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
        }
        ctx.closePath();
        const grad = ctx.createRadialGradient(-5, -5, 3, 0, 0, 24);
        grad.addColorStop(0, "#ffffff");
        grad.addColorStop(0.32, bright);
        grad.addColorStop(0.8, main);
        grad.addColorStop(1, deep);
        ctx.fillStyle = grad;
        ctx.fill();
        ctx.strokeStyle = "#fef3c7";
        ctx.lineWidth = 1.6;
        ctx.stroke();

        // Inner diamond crest
        ctx.beginPath();
        ctx.moveTo(0, -10);
        ctx.lineTo(10, 0);
        ctx.lineTo(0, 10);
        ctx.lineTo(-10, 0);
        ctx.closePath();
        ctx.fillStyle = "#ffffff";
        ctx.globalAlpha = 0.88;
        ctx.fill();
        ctx.restore();
        return;
      }

      if (piece.type === "pyramid") {
        // Rotate by ori * 90deg CW: ori=0 reflects N&E (hypotenuse NW->SE facing NE, back at SW)
        ctx.rotate(ori * (Math.PI / 2));
        const h = 23;
        // Opaque triangular stone body
        ctx.beginPath();
        ctx.moveTo(-h, -h);
        ctx.lineTo(h, h);
        ctx.lineTo(-h, h);
        ctx.closePath();
        const bodyGrad = ctx.createLinearGradient(-h, h, h * 0.2, -h * 0.2);
        bodyGrad.addColorStop(0, deep);
        bodyGrad.addColorStop(0.65, main);
        bodyGrad.addColorStop(1, bright);
        ctx.fillStyle = bodyGrad;
        ctx.fill();
        ctx.strokeStyle = light ? "rgba(15, 23, 42, 0.45)" : "rgba(255, 255, 255, 0.25)";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        // Dark recessed vulnerable back indicator on SW corner
        ctx.beginPath();
        ctx.moveTo(-h + 4, 2);
        ctx.lineTo(-h + 4, h - 4);
        ctx.lineTo(-2, h - 4);
        ctx.strokeStyle = "rgba(0, 0, 0, 0.42)";
        ctx.lineWidth = 2.4;
        ctx.stroke();

        // Gleaming silver-cyan mirror plate along hypotenuse (-h,-h) -> (+h,+h)
        ctx.beginPath();
        ctx.moveTo(-h + 1, -h + 1);
        ctx.lineTo(h - 1, h - 1);
        ctx.strokeStyle = "#e0f2fe";
        ctx.lineWidth = 5.5;
        ctx.lineCap = "round";
        ctx.stroke();

        ctx.beginPath();
        ctx.moveTo(-h + 1, -h + 1);
        ctx.lineTo(h - 1, h - 1);
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2.2;
        ctx.stroke();

        // Tiny outward specular sparkle on reflective face (NE normal)
        ctx.beginPath();
        ctx.moveTo(4, -4);
        ctx.lineTo(10, -10);
        ctx.strokeStyle = bright;
        ctx.lineWidth = 1.8;
        ctx.stroke();
        ctx.restore();
        return;
      }

      if (piece.type === "scarab") {
        // ori % 2 === 0 -> "/" (SW to NE); ori % 2 === 1 -> "\" (NW to SE)
        const angle = (ori % 2 === 0) ? -Math.PI / 4 : Math.PI / 4;
        ctx.rotate(angle);
        // Subtle floating pedestal ring
        ctx.beginPath();
        ctx.arc(0, 0, 19, 0, Math.PI * 2);
        ctx.strokeStyle = isHuman ? "rgba(94, 234, 212, 0.34)" : "rgba(251, 191, 36, 0.36)";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        // Double-sided iridescent crystal mirror blade
        host.roundedRectPath(ctx, -27, -5.5, 54, 11, 5);
        const blade = ctx.createLinearGradient(-27, -6, 27, 6);
        blade.addColorStop(0, bright);
        blade.addColorStop(0.5, "#ffffff");
        blade.addColorStop(1, bright);
        ctx.fillStyle = blade;
        ctx.fill();
        ctx.strokeStyle = main;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Central jewel hub
        ctx.beginPath();
        ctx.moveTo(0, -10);
        ctx.lineTo(9, 0);
        ctx.lineTo(0, 10);
        ctx.lineTo(-9, 0);
        ctx.closePath();
        ctx.fillStyle = main;
        ctx.fill();
        ctx.strokeStyle = "#fef08a";
        ctx.lineWidth = 1.6;
        ctx.stroke();
        ctx.restore();
        return;
      }

      if (piece.type === "anubis") {
        // Armored shield pylon: front golden barrier faces -y (North when ori=0)
        ctx.rotate(ori * (Math.PI / 2));
        host.roundedRectPath(ctx, -19, -15, 38, 34, 7);
        const pylon = ctx.createLinearGradient(0, -15, 0, 19);
        pylon.addColorStop(0, main);
        pylon.addColorStop(1, deep);
        ctx.fillStyle = pylon;
        ctx.fill();
        ctx.strokeStyle = light ? "rgba(15, 23, 42, 0.35)" : "rgba(255,255,255,0.22)";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        // Bright golden shield bar on front (-y) face
        ctx.beginPath();
        ctx.moveTo(-22, -16);
        ctx.quadraticCurveTo(0, -25, 22, -16);
        ctx.strokeStyle = "#fde047";
        ctx.lineWidth = 5.5;
        ctx.lineCap = "round";
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(-19, -16.5);
        ctx.quadraticCurveTo(0, -24, 19, -16.5);
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.8;
        ctx.stroke();

        // Center shield emblem
        ctx.beginPath();
        ctx.moveTo(0, -8);
        ctx.lineTo(8, 0);
        ctx.lineTo(0, 10);
        ctx.lineTo(-8, 0);
        ctx.closePath();
        ctx.fillStyle = "rgba(254, 240, 138, 0.35)";
        ctx.fill();
        ctx.restore();
        return;
      }

      // Sphinx (Laser Cannon Emitter pointing along ori, -y when ori=0)
      ctx.rotate(ori * (Math.PI / 2));
      ctx.beginPath();
      ctx.arc(0, 2, 22, 0, Math.PI * 2);
      const baseGrad = ctx.createRadialGradient(-4, -2, 3, 0, 2, 22);
      baseGrad.addColorStop(0, bright);
      baseGrad.addColorStop(0.55, main);
      baseGrad.addColorStop(1, deep);
      ctx.fillStyle = baseGrad;
      ctx.fill();
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = 1.8;
      ctx.stroke();

      // Cannon barrel pointing -y
      host.roundedRectPath(ctx, -7, -27, 14, 24, 4);
      ctx.fillStyle = deep;
      ctx.fill();
      ctx.strokeStyle = bright;
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Glowing crystal lens muzzle
      ctx.beginPath();
      ctx.arc(0, -25, 5, 0, Math.PI * 2);
      ctx.fillStyle = "#ffffff";
      ctx.fill();
      ctx.beginPath();
      ctx.arc(0, -25, 8.5, 0, Math.PI * 2);
      ctx.fillStyle = isHuman ? "rgba(52, 211, 153, 0.45)" : "rgba(251, 191, 36, 0.45)";
      ctx.fill();
      ctx.restore();
    }

    function drawLaserBeamPath(ctx, laser, progress, now) {
      const segs = lcSegmentPoints(laser);
      if (!segs.length) return;
      const totalLen = segs.reduce((acc, s) => acc + s.len, 0);
      if (totalLen <= 0) return;

      const isHuman = laser.owner === "human";
      const glowColor = isHuman ? "rgba(34, 197, 139, 0.34)" : "rgba(245, 158, 11, 0.36)";
      const midColor = isHuman ? "#34d399" : "#fbbf24";
      const drawBudget = totalLen * clamp(progress, 0, 1);

      let remaining = drawBudget;
      let tip = { x: segs[0].x1, y: segs[0].y1 };
      const reachedBounces = [];

      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      // Build polyline up to drawBudget
      const pathPts = [{ x: segs[0].x1, y: segs[0].y1 }];
      for (let i = 0; i < segs.length; i += 1) {
        const s = segs[i];
        if (remaining <= 0) break;
        if (remaining >= s.len) {
          pathPts.push({ x: s.x2, y: s.y2 });
          tip = { x: s.x2, y: s.y2 };
          remaining -= s.len;
          if (i < segs.length - 1) reachedBounces.push({ x: s.x2, y: s.y2, idx: i });
        } else {
          const ratio = s.len > 0 ? remaining / s.len : 1;
          tip = {
            x: s.x1 + (s.x2 - s.x1) * ratio,
            y: s.y1 + (s.y2 - s.y1) * ratio,
          };
          pathPts.push(tip);
          remaining = 0;
          break;
        }
      }

      if (pathPts.length >= 2) {
        const tracePolyline = () => {
          ctx.beginPath();
          ctx.moveTo(pathPts[0].x, pathPts[0].y);
          for (let i = 1; i < pathPts.length; i += 1) {
            ctx.lineTo(pathPts[i].x, pathPts[i].y);
          }
        };

        // Multi-layer bloom beam
        if (!isLite()) {
          tracePolyline();
          ctx.strokeStyle = glowColor;
          ctx.lineWidth = 14;
          ctx.stroke();
        }
        tracePolyline();
        ctx.strokeStyle = midColor;
        ctx.lineWidth = 5.5;
        ctx.stroke();

        tracePolyline();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2.1;
        ctx.stroke();
      }

      // Trigger ascending crystal bounce sounds & star-flares at each reached bounce
      if (lcActiveEv && reachedBounces.length > lcBouncePlayed) {
        while (lcBouncePlayed < reachedBounces.length) {
          playChimeStep(host, lcBouncePlayed, "crystal");
          lcBouncePlayed += 1;
        }
      }
      reachedBounces.forEach((pt) => {
        const pulse = isLite() ? 1 : (0.85 + 0.25 * Math.sin(now * 0.02 + pt.idx));
        const r = 10 * pulse;
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, r, 0, Math.PI * 2);
        ctx.fillStyle = glowColor;
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(pt.x - r, pt.y);
        ctx.lineTo(pt.x + r, pt.y);
        ctx.moveTo(pt.x, pt.y - r);
        ctx.lineTo(pt.x, pt.y + r);
        ctx.stroke();
      });

      // Glowing laser tip head
      ctx.beginPath();
      ctx.arc(tip.x, tip.y, progress < 1 ? 7 : 5, 0, Math.PI * 2);
      ctx.fillStyle = "#ffffff";
      ctx.fill();
      ctx.restore();
    }

    function spawnLaserImpact(ev) {
      const hit = ev?.laser?.hit;
      if (!hit) return;
      const pt = lcCellCenter(hit.r, hit.c);
      if (ev.destroyed) {
        if (ev.destroyed.piece_type === "pharaoh") host.SoundFX?.win?.();
        else host.SoundFX?.capture?.();
        if (!isLite()) {
          const isHumanVictim = ev.destroyed.owner === "human";
          const colors = isHumanVictim ? ["#34d399", "#a7f3d0", "#ffffff"] : ["#fbbf24", "#fde68a", "#ffffff"];
          for (let i = 0; i < 24; i += 1) {
            const ang = (Math.PI * 2 * i) / 24 + (i % 3) * 0.14;
            const spd = 1.4 + (i % 5) * 0.85;
            lcParticles.push({
              x: pt.x,
              y: pt.y,
              vx: Math.cos(ang) * spd,
              vy: Math.sin(ang) * spd,
              r: 2.2 + (i % 3) * 1.4,
              color: colors[i % colors.length],
              life: 1,
            });
          }
        }
      } else if (ev.laser?.outcome === "absorbed") {
        host.SoundFX?.flip?.();
        if (!isLite()) {
          for (let i = 0; i < 12; i += 1) {
            const ang = (Math.PI * 2 * i) / 12;
            lcParticles.push({
              x: pt.x,
              y: pt.y,
              vx: Math.cos(ang) * 1.8,
              vy: Math.sin(ang) * 1.8,
              r: 2.2,
              color: "#fde047",
              life: 0.75,
            });
          }
        }
      }
    }

    function drawLaserChessCanvas(now = performance.now()) {
      const canvas = document.getElementById("lcCanvas");
      const room = host.getRoom();
      if (!canvas || room?.game_type !== "laser_chess") return;
      const ctx = prepCanvas(canvas, LC_W, LC_H);
      if (!ctx) return;

      const g = room.game;
      const light = isLight();
      const boardData = (lcActiveEv && lcDisplayBoard) ? lcDisplayBoard : g?.board;

      // Obsidian / Celadon slab backdrop
      const bg = ctx.createLinearGradient(0, 0, LC_W, LC_H);
      if (light) {
        bg.addColorStop(0, "#e8f2ec");
        bg.addColorStop(1, "#d3e5db");
      } else {
        bg.addColorStop(0, "#09131a");
        bg.addColorStop(1, "#0f1e28");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, LC_W, LC_H);

      // 8x10 beveled stone tiles
      for (let r = 0; r < 8; r += 1) {
        for (let c = 0; c < 10; c += 1) {
          const x = LC_PAD + c * LC_CELL;
          const y = LC_PAD + r * LC_CELL;
          const alt = (r + c) % 2 === 1;
          ctx.fillStyle = light
            ? (alt ? "#dcebe2" : "#ecf5f0")
            : (alt ? "#11212c" : "#0c1821");
          ctx.fillRect(x + 1, y + 1, LC_CELL - 2, LC_CELL - 2);

          // Subtle bevel border
          ctx.strokeStyle = light ? "rgba(20, 82, 60, 0.14)" : "rgba(148, 198, 178, 0.12)";
          ctx.lineWidth = 1;
          ctx.strokeRect(x + 1.5, y + 1.5, LC_CELL - 3, LC_CELL - 3);

          // Glowing corner Sphinx pedestals
          if ((r === 7 && c === 9) || (r === 0 && c === 0)) {
            const isHumanCorner = r === 7 && c === 9;
            ctx.fillStyle = isHumanCorner
              ? (light ? "rgba(16, 185, 129, 0.18)" : "rgba(34, 197, 139, 0.16)")
              : (light ? "rgba(245, 158, 11, 0.18)" : "rgba(245, 158, 11, 0.16)");
            ctx.fillRect(x + 2, y + 2, LC_CELL - 4, LC_CELL - 4);
            ctx.strokeStyle = isHumanCorner ? "#22c58b" : "#f59e0b";
            ctx.lineWidth = 1.6;
            ctx.strokeRect(x + 3, y + 3, LC_CELL - 6, LC_CELL - 6);
          }
        }
      }

      // Highlight legal move/swap cells for selected piece
      const legalInfo = (!lcActiveEv && g && !g.finished && g.turn === "human" && lcSelected)
        ? g.legal_actions?.[`${lcSelected.r},${lcSelected.c}`]
        : null;
      if (legalInfo && Array.isArray(legalInfo.moves)) {
        legalInfo.moves.forEach((mv) => {
          const x = LC_PAD + mv.to_c * LC_CELL;
          const y = LC_PAD + mv.to_r * LC_CELL;
          ctx.fillStyle = mv.swap
            ? "rgba(245, 158, 11, 0.22)"
            : "rgba(56, 189, 248, 0.18)";
          ctx.fillRect(x + 3, y + 3, LC_CELL - 6, LC_CELL - 6);
          ctx.strokeStyle = mv.swap ? "#fbbf24" : "#38bdf8";
          ctx.lineWidth = 2;
          ctx.strokeRect(x + 4, y + 4, LC_CELL - 8, LC_CELL - 8);

          const cx = x + LC_CELL / 2;
          const cy = y + LC_CELL / 2;
          if (mv.swap) {
            ctx.fillStyle = "#fde047";
            ctx.font = '800 18px "PingFang SC", sans-serif';
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText("⇄", cx, cy - 22);
          } else {
            ctx.beginPath();
            ctx.arc(cx, cy, 8, 0, Math.PI * 2);
            ctx.fillStyle = "rgba(56, 189, 248, 0.85)";
            ctx.fill();
          }
        });
      }

      // Hover cell outline
      if (lcHover && !lcActiveEv) {
        const hx = LC_PAD + lcHover.c * LC_CELL;
        const hy = LC_PAD + lcHover.r * LC_CELL;
        ctx.strokeStyle = light ? "rgba(15, 138, 95, 0.45)" : "rgba(94, 234, 212, 0.42)";
        ctx.lineWidth = 1.6;
        ctx.strokeRect(hx + 2.5, hy + 2.5, LC_CELL - 5, LC_CELL - 5);
      }

      // Draw all board pieces
      if (Array.isArray(boardData)) {
        for (let r = 0; r < 8; r += 1) {
          for (let c = 0; c < 10; c += 1) {
            const p = boardData[r]?.[c];
            if (!p) continue;
            const center = lcCellCenter(r, c);
            const isSel = Boolean(lcSelected && lcSelected.r === r && lcSelected.c === c);
            drawLaserPiece(ctx, p, center.x, center.y, now, light, isSel);
          }
        }
      } else {
        // Setup preview message
        ctx.fillStyle = light ? "rgba(22, 35, 29, 0.65)" : "rgba(238, 245, 241, 0.72)";
        ctx.font = '700 22px "Songti SC", "PingFang SC", serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("点击右侧开局 · 激光星镜阵即将展开", LC_W / 2, LC_H / 2);
      }

      // Active animated laser playback OR faint static trace of last shot
      if (lcActiveEv && lcActiveEv.laser) {
        const progress = clamp((now - lcBeamStart) / lcBeamDuration, 0, 1);
        drawLaserBeamPath(ctx, lcActiveEv.laser, progress, now);
        if (progress >= 1 && !lcImpactPlayed) {
          lcImpactPlayed = true;
          lcDisplayBoard = lcActiveEv.state_after?.board || lcDisplayBoard;
          lcPrevBoard = deepClone(lcDisplayBoard);
          spawnLaserImpact(lcActiveEv);
          lcLastRenderKey = "";
          renderLaserChess(true);
          const holdMs = isLite() ? 220 : (lcActiveEv.destroyed ? 640 : 420);
          lcHoldTimer = window.setTimeout(startNextLaserEvent, holdMs);
        }
      } else if (lcLastStaticLaser && g) {
        ctx.save();
        ctx.globalAlpha = 0.34;
        drawLaserBeamPath(ctx, lcLastStaticLaser, 1, now);
        ctx.restore();
      }

      // Crystal shatter / shield spark particles
      if (lcParticles.length) {
        for (let i = lcParticles.length - 1; i >= 0; i -= 1) {
          const p = lcParticles[i];
          p.x += p.vx;
          p.y += p.vy;
          p.vx *= 0.96;
          p.vy *= 0.96;
          p.life -= 0.032;
          if (p.life <= 0) {
            lcParticles.splice(i, 1);
            continue;
          }
          ctx.save();
          ctx.globalAlpha = clamp(p.life, 0, 1);
          ctx.fillStyle = p.color;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        }
      }
    }

    function renderLaserChess(fromPlayback = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "laser_chess") return;
      const g = room.game;
      const bName = botName();
      const botLegend = document.getElementById("lcBotLegend");
      if (botLegend) botLegend.textContent = `${bName} · 琥珀激光塔 (左上)`;

      if (!fromPlayback && g) enqueueLaserEvents(room, g);

      const canAct = Boolean(
        !busy && room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !lcActiveEv,
      );

      if (!g) {
        document.getElementById("lcTurnPill").textContent = "等待开局";
        document.getElementById("lcBouncePill").textContent = "折射 0 次";
        document.getElementById("lcPiecePill").textContent = "我 13 · 敌 13";
        document.getElementById("lcStatusText").textContent = "点击右侧开局按钮展开 8×10 星镜棋盘";
        document.getElementById("lcSelectedLabel").textContent = "未选中棋子";
        document.getElementById("lcSelectedLabel").className = "lc-selected-badge";
        document.getElementById("lcSelectedHint").textContent = "每回合可移动或旋转一枚棋子，随后自动发射星芒激光";
        document.getElementById("lcRotateCcwBtn").disabled = true;
        document.getElementById("lcRotateCwBtn").disabled = true;
        document.getElementById("lcResignBtn").disabled = true;
        renderHistoryPills(document.getElementById("lcHistory"), [], "开局后将记录每回合的折射光路与战果");
        if (!fromPlayback) drawLaserChessCanvas(performance.now());
        return;
      }

      const key = JSON.stringify({
        seq: g.action_seq,
        turn: g.turn,
        winner: g.winner,
        sel: lcSelected,
        busy,
        playing: Boolean(lcActiveEv),
        activeSeq: lcActiveEv?.seq || 0,
        impact: lcImpactPlayed,
        isPlayer: room.is_player,
        status: room.status,
      });
      if (key !== lcLastRenderKey) {
        lcLastRenderKey = key;
        const turnPill = document.getElementById("lcTurnPill");
        if (lcActiveEv) {
          turnPill.textContent = lcActiveEv.actor === "bot" ? `${bName} 发射激光中…` : "激光折射中…";
          turnPill.className = "v9-chip-pill is-gold";
        } else if (g.finished) {
          turnPill.textContent = g.winner === "human" ? "你赢得胜利！" : g.winner === "bot" ? `${bName} 获胜` : "平局";
          turnPill.className = `v9-chip-pill ${g.winner === "human" ? "is-jade" : "is-gold"}`;
        } else {
          turnPill.textContent = g.turn === "human" ? "轮到你布镜" : `${bName} 思考中…`;
          turnPill.className = `v9-chip-pill ${g.turn === "human" ? "is-jade" : "is-gold"}`;
        }

        if (lcActiveEv) {
          document.getElementById("lcBouncePill").textContent = lcImpactPlayed
            ? `本束折射 ${Number(lcActiveEv.laser?.bounce_count || 0)} 次`
            : "激光追踪中…";
          const livePc = lcCountPieces(lcDisplayBoard || g.board);
          document.getElementById("lcPiecePill").textContent = `我 ${livePc.human} · 敌 ${livePc.bot}`;
        } else {
          const bounces = Number(g.last_laser?.bounce_count || 0);
          document.getElementById("lcBouncePill").textContent = `上束折射 ${bounces} 次`;
          const pc = g.piece_counts || {};
          document.getElementById("lcPiecePill").textContent = `我 ${pc.human ?? 0} · 敌 ${pc.bot ?? 0}`;
        }

        const selInfo = lcSelected ? g.legal_actions?.[`${lcSelected.r},${lcSelected.c}`] : null;
        const selPiece = lcSelected ? g.board?.[lcSelected.r]?.[lcSelected.c] : null;
        const selBadge = document.getElementById("lcSelectedLabel");
        const selHint = document.getElementById("lcSelectedHint");
        if (selPiece && selInfo && canAct) {
          selBadge.textContent = `已选：${LC_PIECE_NAMES[selPiece.type] || selPiece.type}`;
          selBadge.className = "lc-selected-badge is-picked";
          const mvCnt = (selInfo.moves || []).length;
          selHint.textContent = selPiece.type === "sphinx"
            ? "激光塔固定在角落，点击旋转按钮改变发射方向"
            : `可移 ${mvCnt} 格（高亮蓝点移动 / 金色 ⇄ 互换）或 Q / E 旋转`;
        } else {
          selBadge.textContent = "未选中棋子";
          selBadge.className = "lc-selected-badge";
          selHint.textContent = canAct
            ? "点击任意翠玉棋子选中，再点击亮起目标格或 Q / E 旋转"
            : (!lcActiveEv && g.finished)
            ? "本局已结束，可生成高光战报卡或再来一局"
            : "等待当前行动完成…";
        }

        document.getElementById("lcRotateCcwBtn").disabled = !(canAct && selInfo?.can_rotate_ccw);
        document.getElementById("lcRotateCwBtn").disabled = !(canAct && selInfo?.can_rotate_cw);
        document.getElementById("lcResignBtn").disabled = !canAct;

        const statusText = document.getElementById("lcStatusText");
        if (lcActiveEv) {
          const who = lcActiveEv.actor === "human" ? "你" : bName;
          statusText.textContent = lcImpactPlayed && lcActiveEv.destroyed
            ? `${who}折射 ${lcActiveEv.laser?.bounce_count || 0} 次，击毁${lcActiveEv.destroyed.owner === "human" ? "我方" : "敌方"}${LC_PIECE_NAMES[lcActiveEv.destroyed.piece_type] || "棋子"}！`
            : `${who}正在发射星芒激光…`;
        } else if (g.finished) {
          statusText.textContent = g.winner === "human"
            ? "星芒破阵！成功击碎敌方法老核心！"
            : g.win_reason === "self_pharaoh_destroyed"
            ? "激光意外折射回己方法老核心，下局小心镜面角度！"
            : `${bName} 的激光阵攻破防线，点击右侧可再来一局`;
        } else if (g.last_event?.destroyed) {
          const d = g.last_event.destroyed;
          const who = g.last_event.actor === "human" ? "你" : bName;
          statusText.textContent = `上一手：${who}折射 ${g.last_event.laser?.bounce_count || 0} 次，击毁${d.owner === "human" ? "我方" : "敌方"}${LC_PIECE_NAMES[d.piece_type] || "棋子"}`;
        } else {
          statusText.textContent = canAct ? "点击己方翠玉棋子移动或旋转，每回合自动发射星芒激光" : `${bName} 正在计算光学折射线…`;
        }

        const visibleHistory = (g.history || []).filter((ev) => {
          if (!lcActiveEv) return true;
          const evSeq = Number(ev?.seq || 0);
          const actSeq = Number(lcActiveEv.seq || 0);
          return lcImpactPlayed ? evSeq <= actSeq : evSeq < actSeq;
        });
        const histLines = visibleHistory.map((ev) => {
          const who = ev.actor === "human" ? "你" : bName;
          if (ev.action_kind === "resign") return `${who}选择认输`;
          const pName = LC_PIECE_NAMES[ev.move?.piece_type] || "棋子";
          const actLabel = ev.action_kind === "rotate_cw" ? "顺时针转" : ev.action_kind === "rotate_ccw" ? "逆时针转" : ev.move?.swapped ? "互换" : "移动";
          const bCnt = ev.laser?.bounce_count || 0;
          const kill = ev.destroyed ? ` · 击毁${LC_PIECE_NAMES[ev.destroyed.piece_type] || ""}` : "";
          return `${who}${actLabel}${pName}（折射${bCnt}次${kill}）`;
        });
        renderHistoryPills(document.getElementById("lcHistory"), histLines, "点击翠玉棋子开启首束折射激光");
      }

      if (!fromPlayback) {
        drawLaserChessCanvas(performance.now());
        ensureRaf();
      }
    }

    function lcCommitRotate(direction) {
      const room = host.getRoom();
      const g = room?.game;
      if (!room || room.game_type !== "laser_chess" || !g || !lcSelected || busy || lcActiveEv) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const info = g.legal_actions?.[`${lcSelected.r},${lcSelected.c}`];
      if (direction === "rotate_cw" && !info?.can_rotate_cw) return;
      if (direction === "rotate_ccw" && !info?.can_rotate_ccw) return;
      const { r, c } = lcSelected;
      lcSelected = null;
      sendAction("laser_chess/action", {
        action: direction,
        from_r: r,
        from_c: c,
      });
    }

    function handleLaserClick(event) {
      const canvas = document.getElementById("lcCanvas");
      const room = host.getRoom();
      const g = room?.game;
      if (!canvas || !g || busy || lcActiveEv) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const pt = canvasPoint(canvas, event, LC_W, LC_H);
      if (!pt) return;
      const c = Math.floor((pt.x - LC_PAD) / LC_CELL);
      const r = Math.floor((pt.y - LC_PAD) / LC_CELL);
      if (r < 0 || r >= 8 || c < 0 || c >= 10) return;

      // If a piece is already selected and user clicked a legal destination -> move/swap!
      if (lcSelected) {
        const info = g.legal_actions?.[`${lcSelected.r},${lcSelected.c}`];
        const moveTarget = (info?.moves || []).find((m) => m.to_r === r && m.to_c === c);
        if (moveTarget) {
          const fromR = lcSelected.r;
          const fromC = lcSelected.c;
          lcSelected = null;
          sendAction("laser_chess/action", {
            action: "move",
            from_r: fromR,
            from_c: fromC,
            to_r: r,
            to_c: c,
          });
          return;
        }
        if (lcSelected.r === r && lcSelected.c === c) {
          lcSelected = null;
          lcLastRenderKey = "";
          renderLaserChess();
          return;
        }
      }

      // Otherwise try selecting own piece at (r, c)
      const piece = g.board?.[r]?.[c];
      if (piece && piece.owner === "human" && g.legal_actions?.[`${r},${c}`]) {
        lcSelected = { r, c };
        host.SoundFX?.chime?.();
        lcLastRenderKey = "";
        renderLaserChess();
      } else if (piece && piece.owner === "bot") {
        host.showToast("只能移动或旋转己方的翠玉棋子");
      }
    }

    /* ======================================================================
       GAME 27: 《琉璃花窗》 Azul Stained-Glass Mosaic (DOM + Jewel CSS)
       ====================================================================== */

    function createAzulTileEl(color, extraClass = "", asButton = false) {
      const el = document.createElement(asButton ? "button" : "span");
      if (asButton) el.type = "button";
      el.className = `az-tile${extraClass ? ` ${extraClass}` : ""}`;
      el.dataset.tileColor = color;
      const meta = AZUL_META[color] || { sym: "◆", name: color };
      el.textContent = meta.sym;
      el.title = meta.name;
      return el;
    }

    function advanceAzulPlayback() {
      window.clearTimeout(azPlaybackTimer);
      azPlaybackTimer = 0;
      if (!azQueue.length) {
        azPlaybackActive = false;
        azPlaybackState = null;
        azPlaybackStep = null;
        azFreshWallKeys = new Set();
        azLastRenderKey = "";
        host.render();
        return;
      }
      const ev = azQueue.shift();
      azPlaybackActive = true;
      azPlaybackStep = ev;
      azPlaybackState = ev.state_after || null;
      azFreshWallKeys = new Set();

      if (ev.action_kind === "round_tiling") {
        const tilings = Array.isArray(ev.tiling_events) ? ev.tiling_events : [];
        tilings.forEach((t, idx) => {
          azFreshWallKeys.add(`${t.actor}:${t.row}:${t.col}`);
          window.setTimeout(() => playChimeStep(host, idx, "harp"), Math.min(idx * 90, 480));
        });
        if (!tilings.length) host.SoundFX?.chime?.();
      } else if (ev.action_kind === "draft") {
        host.SoundFX?.card?.();
      }

      azLastRenderKey = "";
      renderAzul(true);
      const holdMs = isLite()
        ? (ev.action_kind === "round_tiling" ? 450 : 220)
        : (ev.action_kind === "round_tiling" ? 1350 : (ev.actor === "bot" ? 640 : 320));
      azPlaybackTimer = window.setTimeout(advanceAzulPlayback, holdMs);
    }

    function enqueueAzulEvents(room, g) {
      const seq = Number(g.action_seq || 0);
      if (azRoomId !== room.room_id || seq < azLastSeq) {
        window.clearTimeout(azPlaybackTimer);
        azRoomId = room.room_id;
        azHydrated = false;
        azLastSeq = 0;
        azQueue = [];
        azPlaybackActive = false;
        azPlaybackState = null;
        azPlaybackStep = null;
        azSelection = null;
        azFreshWallKeys = new Set();
      }
      if (!azHydrated) {
        azHydrated = true;
        azLastSeq = seq;
        return;
      }
      const evs = Array.isArray(g.last_turn_events) ? g.last_turn_events : [];
      const fresh = evs.filter((ev) => Number(ev?.seq || 0) > azLastSeq && ev.action_kind !== "resign");
      if (!fresh.length) return;
      azLastSeq = Number(fresh[fresh.length - 1].seq || seq);
      azSelection = null;
      // Only stage playback if there's a Bot draft or round-end tiling cascade
      const worthStaging = fresh.some((ev) => ev.actor === "bot" || ev.action_kind === "round_tiling");
      if (!worthStaging) return;
      fresh.forEach((ev) => azQueue.push(ev));
      if (!azPlaybackActive) advanceAzulPlayback();
    }

    function renderAzulPlayerBoard(side, boardData, wallPattern, canTarget, legalRows, selColor, selTaken) {
      const prefix = side === "human" ? "azHuman" : "azBot";
      document.getElementById(`${prefix}Score`).textContent = `${boardData?.score ?? 0} 分`;
      document.getElementById(`${prefix}FloorPenalty`).textContent = `${boardData?.floor_penalty ?? 0} 分`;

      // Pattern lines 0..4
      const patEl = document.getElementById(`${prefix}Pattern`);
      patEl.replaceChildren();
      const lines = Array.isArray(boardData?.pattern_lines) ? boardData.pattern_lines : [];
      for (let r = 0; r < 5; r += 1) {
        const line = lines[r] || { color: null, count: 0, capacity: r + 1 };
        const cap = Number(line.capacity || r + 1);
        const cnt = Number(line.count || 0);
        const isLegal = Boolean(side === "human" && canTarget && legalRows.includes(r));
        const rowEl = document.createElement(side === "human" ? "button" : "div");
        if (side === "human") {
          rowEl.type = "button";
          rowEl.disabled = !isLegal;
          if (isLegal) {
            rowEl.addEventListener("click", () => commitAzulDraft(r));
          }
        }
        rowEl.className = `az-pattern-row${isLegal ? " is-legal-target" : (side === "human" && canTarget ? " is-disabled-target" : "")}`;

        let ghostCount = 0;
        if (isLegal && selColor && selTaken > 0) {
          const space = Math.max(0, cap - cnt);
          ghostCount = Math.min(selTaken, space);
          const overflow = selTaken - ghostCount;
          const tag = document.createElement("span");
          tag.className = `az-row-preview-tag${overflow > 0 ? " is-overflow" : ""}`;
          tag.textContent = overflow > 0
            ? `溢+${overflow}`
            : (cnt + ghostCount >= cap ? "满行!" : `+${ghostCount}`);
          rowEl.appendChild(tag);
        }

        // Right-aligned slots (empty slots on left, filled slots on right)
        const emptyBefore = Math.max(0, cap - cnt - ghostCount);
        for (let s = 0; s < cap; s += 1) {
          const slot = document.createElement("span");
          if (s >= cap - cnt && line.color) {
            slot.className = "az-slot is-filled";
            slot.appendChild(createAzulTileEl(line.color, "is-mini"));
          } else if (s >= emptyBefore && ghostCount > 0 && selColor) {
            slot.className = "az-slot is-filled";
            slot.appendChild(createAzulTileEl(selColor, "is-mini is-ghost"));
          } else {
            slot.className = "az-slot";
          }
          rowEl.appendChild(slot);
        }
        patEl.appendChild(rowEl);
      }

      // 5x5 Cathedral Wall
      const wallEl = document.getElementById(`${prefix}Wall`);
      wallEl.replaceChildren();
      const wall = Array.isArray(boardData?.wall) ? boardData.wall : [];
      for (let r = 0; r < 5; r += 1) {
        for (let c = 0; c < 5; c += 1) {
          const color = wallPattern?.[r]?.[c] || AZUL_COLORS[(c - r + 5) % 5];
          const placed = Boolean(wall?.[r]?.[c]);
          const cell = document.createElement("div");
          const fresh = azFreshWallKeys.has(`${side}:${r}:${c}`);
          cell.className = `az-wall-cell ${placed ? "is-placed" : "is-stencil"}${fresh ? " is-fresh" : ""}`;
          cell.dataset.tileColor = color;
          if (placed) {
            cell.appendChild(createAzulTileEl(color));
          } else {
            cell.textContent = AZUL_META[color]?.sym || "◆";
            cell.title = `${AZUL_META[color]?.name || color}花窗位`;
          }
          wallEl.appendChild(cell);
        }
      }

      // 7-Slot Floor Tray
      const floorSlotsEl = document.getElementById(`${prefix}FloorSlots`);
      floorSlotsEl.replaceChildren();
      const floorItems = Array.isArray(boardData?.floor) ? boardData.floor : [];
      const floorLegal = Boolean(side === "human" && canTarget && legalRows.includes(-1));
      if (side === "human") {
        const floorBtn = document.getElementById("azHumanFloorBtn");
        floorBtn.disabled = !floorLegal;
        floorBtn.classList.toggle("is-legal-target", floorLegal);
      }
      for (let i = 0; i < 7; i += 1) {
        const cell = document.createElement("div");
        cell.className = "az-floor-cell";
        const pen = document.createElement("span");
        pen.className = "az-floor-pen";
        pen.textContent = String(AZUL_FLOOR_PENALTIES[i]);
        const box = document.createElement("span");
        box.className = "az-floor-box";
        if (floorItems[i]) {
          box.appendChild(createAzulTileEl(floorItems[i], "is-mini"));
        } else if (floorLegal && selColor && i < floorItems.length + selTaken) {
          box.appendChild(createAzulTileEl(selColor, "is-mini is-ghost"));
        }
        cell.append(pen, box);
        floorSlotsEl.appendChild(cell);
      }
    }

    function commitAzulDraft(targetRow) {
      const room = host.getRoom();
      const g = room?.game;
      if (!azSelection || !g || busy || azPlaybackActive) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const pick = { ...azSelection };
      azSelection = null;
      host.SoundFX?.wood?.();
      sendAction("azul/action", {
        action: "draft",
        source: pick.source,
        factory_index: pick.source === "factory" ? pick.factoryIndex : null,
        color: pick.color,
        target_row: targetRow,
      });
    }

    function renderAzul(fromPlayback = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "azul") return;
      const g = room.game;
      const bName = botName();
      document.getElementById("azBotBoardName").textContent = `${bName} 的花窗`;
      document.getElementById("azTabBot").textContent = `${bName} 花窗`;

      if (!fromPlayback && g) enqueueAzulEvents(room, g);

      const boardsGrid = document.getElementById("azBoardsGrid");
      if (boardsGrid) boardsGrid.dataset.mobileTab = azMobileTab;
      document.getElementById("azTabHuman")?.classList.toggle("is-active", azMobileTab === "human");
      document.getElementById("azTabBot")?.classList.toggle("is-active", azMobileTab === "bot");

      if (!g) {
        document.getElementById("azRoundPill").textContent = "等待开局";
        document.getElementById("azScorePill").textContent = "你 0 : 0 " + bName;
        document.getElementById("azBagPill").textContent = "料袋 100";
        document.getElementById("azStatusText").textContent = "点击右侧开局，抽取彩色琉璃拼织大教堂花窗！";
        document.getElementById("azCancelPickBtn").hidden = true;
        document.getElementById("azulFactories").replaceChildren();
        document.getElementById("azulCenter").replaceChildren();
        document.getElementById("azBonusCard").hidden = true;
        document.getElementById("azResignBtn").disabled = true;
        renderHistoryPills(document.getElementById("azHistory"), [], "开局后将展示每一轮的琉璃选料与镶嵌计分");
        return;
      }

      const view = (azPlaybackActive && azPlaybackState) ? azPlaybackState : g;
      const canAct = Boolean(
        !busy && room.is_player && room.status === "active" && !g.finished && g.turn === "human" && !azPlaybackActive,
      );

      // Validate current selection still exists in view
      if (azSelection && canAct) {
        const key = azSelection.source === "center" ? "center" : `factory:${azSelection.factoryIndex}`;
        if (!g.legal_drafts?.[key]?.[azSelection.color]) azSelection = null;
      } else if (!canAct) {
        azSelection = null;
      }

      const rKey = JSON.stringify({
        view,
        sel: azSelection,
        tab: azMobileTab,
        busy,
        playing: azPlaybackActive,
        stepSeq: azPlaybackStep?.seq || 0,
        isPlayer: room.is_player,
        status: room.status,
      });
      if (rKey === azLastRenderKey) return;
      azLastRenderKey = rKey;

      document.getElementById("azRoundPill").textContent = `第 ${view.round_number ?? 1} 轮`;
      document.getElementById("azScorePill").textContent = `你 ${view.human?.score ?? 0} : ${view.bot?.score ?? 0} ${bName}`;
      document.getElementById("azBagPill").textContent = `料袋 ${view.bag_count ?? 0}`;
      document.getElementById("azResignBtn").disabled = !canAct;

      document.getElementById("azHumanBoardCard")?.classList.toggle("is-active-turn", !view.finished && view.turn === "human");
      document.getElementById("azBotBoardCard")?.classList.toggle("is-active-turn", !view.finished && view.turn === "bot");
      document.getElementById("azHumanStarterTag").hidden = view.next_round_starter !== "human";
      document.getElementById("azBotStarterTag").hidden = view.next_round_starter !== "bot";

      // Compute selected tile count & legal target rows
      let selTaken = 0;
      let legalRows = [];
      if (azSelection && canAct) {
        const srcKey = azSelection.source === "center" ? "center" : `factory:${azSelection.factoryIndex}`;
        legalRows = g.legal_drafts?.[srcKey]?.[azSelection.color] || [];
        const pile = azSelection.source === "center"
          ? (view.center || [])
          : (view.factories?.[azSelection.factoryIndex] || []);
        selTaken = pile.filter((c) => c === azSelection.color).length;
      }

      // Spotlight bar copy
      const spot = document.getElementById("azSpotlightBar");
      const statusEl = document.getElementById("azStatusText");
      const cancelBtn = document.getElementById("azCancelPickBtn");
      cancelBtn.hidden = !azSelection;
      if (azPlaybackActive && azPlaybackStep) {
        spot.className = "v9-spotlight-bar is-gold";
        if (azPlaybackStep.action_kind === "round_tiling") {
          const cnt = (azPlaybackStep.tiling_events || []).length;
          statusEl.textContent = `✨ 第 ${azPlaybackStep.round_number} 轮花窗镶嵌完成（共镶嵌 ${cnt} 块琉璃）！`;
        } else {
          const who = azPlaybackStep.actor === "human" ? "你" : bName;
          const cname = AZUL_META[azPlaybackStep.color]?.name || azPlaybackStep.color;
          const where = azPlaybackStep.source === "center" ? "中央展台" : `${Number(azPlaybackStep.factory_index) + 1}号工坊`;
          statusEl.textContent = `${who}从${where}选取了 ${azPlaybackStep.taken} 枚${cname}琉璃`;
        }
      } else if (view.finished) {
        spot.className = "v9-spotlight-bar is-gold";
        statusEl.textContent = view.winner === "human"
          ? `大教堂花窗璀璨落成！你以 ${view.human?.score ?? 0} 分战胜 ${bName}！`
          : view.winner === "bot"
          ? `${bName} 以 ${view.bot?.score ?? 0} 分险胜，再来一局冲刺满列奖励！`
          : "双方得分相同 · 势均力敌的琉璃佳作！";
      } else if (azSelection) {
        spot.className = "v9-spotlight-bar is-active";
        const cname = AZUL_META[azSelection.color]?.name || azSelection.color;
        statusEl.textContent = `已选 ${selTaken} 枚${cname}琉璃 · 请点击下方高亮备料行或弃料区放置`;
      } else {
        spot.className = "v9-spotlight-bar";
        statusEl.textContent = canAct
          ? "第 1 步：点击任意工坊盘或中央展台的彩色琉璃，再选择备料槽行"
          : `${bName} 正在甄选花窗琉璃…`;
      }

      // 5 Mandala Factory Saucers
      const factoriesEl = document.getElementById("azulFactories");
      factoriesEl.replaceChildren();
      const factories = Array.isArray(view.factories) ? view.factories : [[], [], [], [], []];
      factories.forEach((pile, idx) => {
        const disc = document.createElement("div");
        const isEmpty = !Array.isArray(pile) || pile.length === 0;
        const isSrcSel = Boolean(azSelection && azSelection.source === "factory" && azSelection.factoryIndex === idx);
        disc.className = `az-factory${isEmpty ? " is-empty" : ""}${isSrcSel ? " is-source-selected" : ""}`;
        if (!isEmpty) {
          pile.forEach((color) => {
            const tile = createAzulTileEl(
              color,
              isSrcSel && azSelection.color === color ? "is-selected" : "",
              true,
            );
            tile.disabled = !canAct;
            tile.addEventListener("click", () => {
              if (!canAct) return;
              if (azSelection && azSelection.source === "factory" && azSelection.factoryIndex === idx && azSelection.color === color) {
                azSelection = null;
              } else {
                azSelection = { source: "factory", factoryIndex: idx, color };
                host.SoundFX?.chime?.();
              }
              azLastRenderKey = "";
              renderAzul();
            });
            disc.appendChild(tile);
          });
        }
        const idxLbl = document.createElement("span");
        idxLbl.className = "az-factory-index";
        idxLbl.textContent = String(idx + 1);
        disc.appendChild(idxLbl);
        factoriesEl.appendChild(disc);
      });

      // Central Mosaic Pool
      const centerEl = document.getElementById("azulCenter");
      centerEl.replaceChildren();
      if (view.center_has_starter) {
        const st = document.createElement("span");
        st.className = "az-starter-pill";
        st.textContent = "★ 先手标记";
        st.title = "首位从中央拿料的玩家将获得下轮先手（计入弃料区 -1 分）";
        centerEl.appendChild(st);
      }
      const centerTiles = Array.isArray(view.center) ? view.center : [];
      const counts = {};
      centerTiles.forEach((c) => { counts[c] = (counts[c] || 0) + 1; });
      const presentColors = AZUL_COLORS.filter((c) => counts[c] > 0);
      if (!presentColors.length) {
        const empty = document.createElement("span");
        empty.className = "v9-sub-meta";
        empty.textContent = "中央展台暂无余料（拿取工坊后剩余琉璃将落入此处）";
        centerEl.appendChild(empty);
      } else {
        presentColors.forEach((color) => {
          const isSel = Boolean(azSelection && azSelection.source === "center" && azSelection.color === color);
          const groupBtn = document.createElement("button");
          groupBtn.type = "button";
          groupBtn.disabled = !canAct;
          groupBtn.className = `az-center-group${isSel ? " is-selected" : ""}`;
          const previewCnt = Math.min(counts[color], 4);
          for (let i = 0; i < previewCnt; i += 1) {
            groupBtn.appendChild(createAzulTileEl(color, `is-compact${isSel ? " is-selected" : ""}`));
          }
          const badge = document.createElement("span");
          badge.className = "az-center-count";
          badge.textContent = `×${counts[color]}`;
          groupBtn.appendChild(badge);
          groupBtn.addEventListener("click", () => {
            if (!canAct) return;
            if (isSel) azSelection = null;
            else {
              azSelection = { source: "center", factoryIndex: null, color };
              host.SoundFX?.chime?.();
            }
            azLastRenderKey = "";
            renderAzul();
          });
          centerEl.appendChild(groupBtn);
        });
      }

      // Render Human & Bot Mosaic Boards
      const wallPattern = g.wall_pattern || null;
      renderAzulPlayerBoard("human", view.human, wallPattern, Boolean(canAct && azSelection), legalRows, azSelection?.color || "", selTaken);
      renderAzulPlayerBoard("bot", view.bot, wallPattern, false, [], "", 0);

      // Endgame bonus summary
      const bonusEl = document.getElementById("azBonusCard");
      if (g.endgame_bonuses && view.finished) {
        const hb = g.endgame_bonuses.human || {};
        const bb = g.endgame_bonuses.bot || {};
        bonusEl.hidden = false;
        bonusEl.textContent = `终局加分结算 — 你：满行+${hb.row_bonus || 0} / 满列+${hb.col_bonus || 0} / 同色+${hb.color_bonus || 0}（共+${hb.total_bonus || 0}） · ${bName}：满行+${bb.row_bonus || 0} / 满列+${bb.col_bonus || 0} / 同色+${bb.color_bonus || 0}（共+${bb.total_bonus || 0}）`;
      } else {
        bonusEl.hidden = true;
      }

      const visibleAzHist = (g.history || []).filter((ev) => {
        if (!azPlaybackActive || !azPlaybackStep) return true;
        return Number(ev?.seq || 0) <= Number(azPlaybackStep.seq || 0);
      });
      const histLines = visibleAzHist.map((ev) => {
        if (ev.action_kind === "round_tiling") {
          return `第 ${ev.round_number} 轮镶嵌结算（${(ev.tiling_events || []).length} 块入墙）`;
        }
        const who = ev.actor === "human" ? "你" : bName;
        if (ev.action_kind === "resign") return `${who}选择认输`;
        const cname = AZUL_META[ev.color]?.name || ev.color;
        const rowTxt = ev.target_row === -1 ? "弃料区" : `第${Number(ev.target_row) + 1}行`;
        return `${who}选 ${ev.taken} 枚${cname} → ${rowTxt}`;
      });
      renderHistoryPills(document.getElementById("azHistory"), histLines, "点击工坊中的琉璃开启第一轮选料");
    }

    /* ======================================================================
       GAME 28: 《量子链爆》 Quantum Chain Reaction (6x9 High-DPI Canvas)
       ====================================================================== */

    function crComputeStats(boardData) {
      let humanOrbs = 0;
      let botOrbs = 0;
      let humanCells = 0;
      let botCells = 0;
      if (Array.isArray(boardData)) {
        for (let r = 0; r < boardData.length; r += 1) {
          const row = boardData[r];
          if (!Array.isArray(row)) continue;
          for (let c = 0; c < row.length; c += 1) {
            const cell = row[c];
            const cnt = Number(cell?.count || 0);
            if (cnt <= 0) continue;
            if (cell.owner === "human") {
              humanOrbs += cnt;
              humanCells += 1;
            } else if (cell.owner === "bot") {
              botOrbs += cnt;
              botCells += 1;
            }
          }
        }
      }
      return { humanOrbs, botOrbs, humanCells, botCells };
    }

    function crCellCenter(r, c) {
      return {
        x: CR_PAD + (c + 0.5) * CR_CELL,
        y: CR_PAD + (r + 0.5) * CR_CELL,
      };
    }

    function showCrChainBadge(count, actor) {
      const badge = document.getElementById("crChainBadge");
      if (!badge) return;
      window.clearTimeout(crBadgeTimer);
      if (count <= 0) {
        badge.hidden = true;
        return;
      }
      badge.textContent = `CHAIN ×${count}!`;
      badge.dataset.actor = actor || "human";
      badge.dataset.tier = count >= 8 ? "mega" : count >= 4 ? "high" : "mid";
      badge.hidden = false;
    }

    function startNextCrEvent() {
      if (!crQueue.length) {
        crPlaybackActive = false;
        crActiveEv = null;
        crDisplayBoard = null;
        const g = host.getRoom()?.game;
        if (g?.board) crLastBoardBackup = deepClone(g.board);
        if (g) crPrevMaxCascade = Number(g.human_max_cascade || 0);
        crBadgeTimer = window.setTimeout(() => {
          const badge = document.getElementById("crChainBadge");
          if (badge) badge.hidden = true;
        }, 720);
        crLastRenderKey = "";
        host.render();
        return;
      }

      const ev = crQueue.shift();
      crPlaybackActive = true;
      crActiveEv = ev;
      crRunningExplosions = 0;

      // Apply initial placement visually onto crDisplayBoard
      if (!crDisplayBoard) {
        crDisplayBoard = deepClone(crLastBoardBackup || host.getRoom()?.game?.board);
      }
      if (crDisplayBoard?.[ev.r]?.[ev.c]) {
        crDisplayBoard[ev.r][ev.c] = {
          owner: ev.actor,
          count: Number(crDisplayBoard[ev.r][ev.c].count || 0) + 1,
        };
      }
      crPlaceRipple = { r: ev.r, c: ev.c, owner: ev.actor, start: performance.now() };
      playChimeStep(host, 0, "orb");

      const waves = Array.isArray(ev.waves) ? ev.waves : [];
      if (!waves.length || isLite()) {
        // No explosions or Lite Mode: show brief state commit then next
        crDisplayBoard = deepClone(ev.state_after?.board || crDisplayBoard);
        if (ev.total_explosions > 0) {
          showCrChainBadge(ev.total_explosions, ev.actor);
          playChimeStep(host, Math.min(ev.total_explosions, 10), "orb");
        }
        crWaveIndex = -1;
        crWaveStart = performance.now();
        crWaveDur = isLite() ? 220 : 280;
      } else {
        crWaveIndex = 0;
        crWaveStart = performance.now();
        crWaveDur = 250;
      }
      crLastRenderKey = "";
      renderChainReaction(true);
      ensureRaf();
      drawChainReactionCanvas(performance.now());
    }

    function enqueueCrEvents(room, g) {
      const seq = Number(g.action_seq || 0);
      if (crRoomId !== room.room_id || seq < crLastSeq) {
        crRoomId = room.room_id;
        crHydrated = false;
        crLastSeq = 0;
        crQueue = [];
        crPlaybackActive = false;
        crActiveEv = null;
        crDisplayBoard = null;
        crFlashCells = [];
      }
      if (!crHydrated) {
        crHydrated = true;
        crLastSeq = seq;
        crBackupSeq = seq;
        crLastBoardBackup = deepClone(g.board);
        crPrevMaxCascade = Number(g.human_max_cascade || 0);
        return;
      }
      const evs = Array.isArray(g.last_turn_events) ? g.last_turn_events : [];
      const fresh = evs.filter((ev) => Number(ev?.seq || 0) > crLastSeq && ev.action_kind === "place");
      if (!fresh.length) {
        if (!crPlaybackActive && seq !== crBackupSeq) {
          crBackupSeq = seq;
          crLastBoardBackup = deepClone(g.board);
          crPrevMaxCascade = Number(g.human_max_cascade || 0);
        }
        return;
      }
      crLastSeq = Number(fresh[fresh.length - 1].seq || seq);
      if (!crPlaybackActive) {
        crDisplayBoard = deepClone(crLastBoardBackup || g.board);
      }
      fresh.forEach((ev) => crQueue.push(ev));
      if (!crPlaybackActive) startNextCrEvent();
    }

    function getCrSpritePack(light, lite, dpr) {
      const key = `${light ? 1 : 0}|${lite ? 1 : 0}|${dpr}`;
      if (crSpriteCache.key === key && crSpriteCache.sprites && crSpriteCache.bg) {
        return crSpriteCache;
      }
      const makeOrb = (isHuman, armed) => {
        const size = 48;
        const half = size / 2;
        const r = 14.5;
        const c = document.createElement("canvas");
        c.width = Math.round(size * dpr);
        c.height = Math.round(size * dpr);
        const octx = c.getContext("2d");
        if (!octx) return c;
        octx.setTransform(dpr, 0, 0, dpr, 0, 0);
        if (!lite) {
          octx.beginPath();
          octx.arc(half, half, r * (armed ? 1.55 : 1.25), 0, Math.PI * 2);
          octx.fillStyle = isHuman
            ? (armed ? "rgba(52, 211, 153, 0.32)" : "rgba(34, 197, 139, 0.18)")
            : (armed ? "rgba(251, 191, 36, 0.34)" : "rgba(245, 158, 11, 0.18)");
          octx.fill();
        }
        const grad = octx.createRadialGradient(
          half - r * 0.34, half - r * 0.34, r * 0.14,
          half, half, r,
        );
        if (isHuman) {
          grad.addColorStop(0, "#ffffff");
          grad.addColorStop(0.28, armed ? "#a7f3d0" : "#6ee7b7");
          grad.addColorStop(0.72, light ? "#0d9466" : "#10b981");
          grad.addColorStop(1, "#064e3b");
        } else {
          grad.addColorStop(0, "#ffffff");
          grad.addColorStop(0.28, armed ? "#fef08a" : "#fde68a");
          grad.addColorStop(0.72, light ? "#d97706" : "#f59e0b");
          grad.addColorStop(1, "#78350f");
        }
        octx.beginPath();
        octx.arc(half, half, r, 0, Math.PI * 2);
        octx.fillStyle = grad;
        octx.fill();
        return c;
      };

      const bgCanvas = document.createElement("canvas");
      bgCanvas.width = Math.round(CR_W * dpr);
      bgCanvas.height = Math.round(CR_H * dpr);
      const bctx = bgCanvas.getContext("2d");
      if (bctx) {
        bctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        const bg = bctx.createLinearGradient(0, 0, CR_W, CR_H);
        if (light) {
          bg.addColorStop(0, "#e7f3ec");
          bg.addColorStop(1, "#d3e6dc");
        } else {
          bg.addColorStop(0, "#081218");
          bg.addColorStop(1, "#0d1c26");
        }
        bctx.fillStyle = bg;
        bctx.fillRect(0, 0, CR_W, CR_H);
        const emptyFill = light ? "rgba(255, 255, 255, 0.56)" : "rgba(18, 34, 44, 0.65)";
        const emptyStroke = light ? "rgba(25, 72, 55, 0.16)" : "rgba(148, 198, 178, 0.16)";
        const emptyPip = light ? "rgba(25, 72, 55, 0.22)" : "rgba(148, 198, 178, 0.22)";
        for (let r = 0; r < 6; r += 1) {
          for (let c = 0; c < 9; c += 1) {
            const x = CR_PAD + c * CR_CELL;
            const y = CR_PAD + r * CR_CELL;
            const crit = (r === 0 || r === 5) && (c === 0 || c === 8) ? 2 : (r === 0 || r === 5 || c === 0 || c === 8) ? 3 : 4;
            host.roundedRectPath(bctx, x + 3, y + 3, CR_CELL - 6, CR_CELL - 6, 11);
            bctx.fillStyle = emptyFill;
            bctx.fill();
            bctx.strokeStyle = emptyStroke;
            bctx.lineWidth = 1.1;
            bctx.stroke();
            bctx.fillStyle = emptyPip;
            for (let p = 0; p < crit; p += 1) {
              bctx.beginPath();
              bctx.arc(x + 12 + p * 7, y + 12, 1.8, 0, Math.PI * 2);
              bctx.fill();
            }
          }
        }
      }

      crSpriteCache = {
        key,
        bg: bgCanvas,
        sprites: {
          hc: makeOrb(true, false),
          ha: makeOrb(true, true),
          bc: makeOrb(false, false),
          ba: makeOrb(false, true),
        },
      };
      return crSpriteCache;
    }

    function drawPlasmaOrb(ctx, x, y, radius, isHuman, armed, sprites) {
      const sprite = isHuman ? (armed ? sprites.ha : sprites.hc) : (armed ? sprites.ba : sprites.bc);
      const drawSize = radius * (48 / 14.5);
      const half = drawSize * 0.5;
      ctx.drawImage(sprite, x - half, y - half, drawSize, drawSize);
    }

    function drawChainReactionCanvas(now = performance.now()) {
      const canvas = document.getElementById("crCanvas");
      const room = host.getRoom();
      if (!canvas || room?.game_type !== "chain_reaction") return;
      const ctx = prepCanvas(canvas, CR_W, CR_H);
      if (!ctx) return;

      const g = room.game;
      const light = isLight();
      const lite = isLite();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const pack = getCrSpritePack(light, lite, dpr);
      const sprites = pack.sprites;

      // Advance wave state machine
      if (crPlaybackActive && crActiveEv) {
        const waves = Array.isArray(crActiveEv.waves) ? crActiveEv.waves : [];
        const elapsed = now - crWaveStart;
        if (crWaveIndex === -1) {
          if (elapsed >= crWaveDur) startNextCrEvent();
        } else if (crWaveIndex < waves.length) {
          if (elapsed >= crWaveDur) {
            const wave = waves[crWaveIndex];
            const prev = crDisplayBoard;
            crDisplayBoard = deepClone(wave.board_after);
            crRunningExplosions += (wave.explosions || []).length;
            showCrChainBadge(crRunningExplosions, crActiveEv.actor);
            playChimeStep(host, Math.min(crWaveIndex + 1, 14), "orb");

            // Track assimilated cells for flash effect
            if (prev && crDisplayBoard && !lite) {
              for (let r = 0; r < 6; r += 1) {
                for (let c = 0; c < 9; c += 1) {
                  const oldOw = prev[r]?.[c]?.owner || "";
                  const newOw = crDisplayBoard[r]?.[c]?.owner || "";
                  if (oldOw && newOw && oldOw !== newOw) {
                    crFlashCells.push({ r, c, owner: newOw, start: now });
                  }
                }
              }
            }

            crWaveIndex += 1;
            crWaveStart = now;
            crWaveDur = crWaveIndex < 4 ? 250 : crWaveIndex < 10 ? 170 : 120;
            if (crWaveIndex >= waves.length) {
              crDisplayBoard = deepClone(crActiveEv.state_after?.board || crDisplayBoard);
              crWaveIndex = -1;
              crWaveDur = 240;
            }
            crLastRenderKey = "";
            renderChainReaction(true);
          }
        }
      }

      // Blit pre-rendered quantum glass background + empty grid in 1 drawImage call
      ctx.drawImage(pack.bg, 0, 0, CR_W, CR_H);

      const boardData = (crPlaybackActive && crDisplayBoard) ? crDisplayBoard : g?.board;
      const critGrid = g?.critical_mass_grid;

      for (let r = 0; r < 6; r += 1) {
        for (let c = 0; c < 9; c += 1) {
          const x = CR_PAD + c * CR_CELL;
          const y = CR_PAD + r * CR_CELL;
          const cell = boardData?.[r]?.[c] || { owner: "", count: 0 };
          const crit = Number(critGrid?.[r]?.[c] || ((r === 0 || r === 5) && (c === 0 || c === 8) ? 2 : (r === 0 || r === 5 || c === 0 || c === 8) ? 3 : 4));
          const armed = cell.count >= crit - 1 && cell.count > 0;
          const isHuman = cell.owner === "human";
          const isBot = cell.owner === "bot";

          // Only redraw cell surface & active pips when occupied
          if (isHuman || isBot) {
            host.roundedRectPath(ctx, x + 3, y + 3, CR_CELL - 6, CR_CELL - 6, 11);
            if (isHuman) {
              ctx.fillStyle = light
                ? (armed ? "rgba(16, 185, 129, 0.24)" : "rgba(16, 185, 129, 0.12)")
                : (armed ? "rgba(34, 197, 139, 0.20)" : "rgba(34, 197, 139, 0.09)");
              ctx.strokeStyle = armed ? "#34d399" : "rgba(34, 197, 139, 0.45)";
            } else {
              ctx.fillStyle = light
                ? (armed ? "rgba(245, 158, 11, 0.24)" : "rgba(245, 158, 11, 0.12)")
                : (armed ? "rgba(245, 158, 11, 0.20)" : "rgba(245, 158, 11, 0.09)");
              ctx.strokeStyle = armed ? "#fbbf24" : "rgba(245, 158, 11, 0.45)";
            }
            ctx.fill();
            ctx.lineWidth = armed ? 2 : 1.1;
            ctx.stroke();

            ctx.fillStyle = isHuman ? "#22c58b" : "#f59e0b";
            const litPips = Math.min(cell.count, crit);
            for (let p = 0; p < litPips; p += 1) {
              ctx.beginPath();
              ctx.arc(x + 12 + p * 7, y + 12, 1.8, 0, Math.PI * 2);
              ctx.fill();
            }
          }

          // Hover indicator on legal cell
          if (crHover && crHover.r === r && crHover.c === c && !crPlaybackActive && g && !g.finished && g.turn === "human" && (cell.owner === "" || cell.owner === "human")) {
            host.roundedRectPath(ctx, x + 4, y + 4, CR_CELL - 8, CR_CELL - 8, 10);
            ctx.strokeStyle = "#5eead4";
            ctx.lineWidth = 2.2;
            ctx.stroke();
          }

          // Draw living orbiting / vibrating plasma orbs via pre-rendered sprites!
          if (cell.count > 0 && cell.owner) {
            const cx = x + CR_CELL / 2;
            const cy = y + CR_CELL / 2 + 2;
            const count = Math.min(cell.count, 4);
            const speed = armed ? 0.0068 : 0.0024;
            const baseAng = lite ? 0.4 : (now * speed + (r * 7 + c * 13) * 0.7);
            const jx = (armed && !lite) ? Math.sin(now * 0.045 + r * 3 + c) * 2.4 : 0;
            const jy = (armed && !lite) ? Math.cos(now * 0.052 + c * 5 + r) * 2.4 : 0;

            if (armed && lite) {
              ctx.save();
              ctx.setLineDash([4, 3]);
              ctx.beginPath();
              ctx.arc(cx, cy, 26, 0, Math.PI * 2);
              ctx.strokeStyle = isHuman ? "#34d399" : "#fbbf24";
              ctx.lineWidth = 1.6;
              ctx.stroke();
              ctx.restore();
            }

            if (count === 1) {
              const bob = lite ? 0 : Math.sin(now * 0.004 + r + c) * 2;
              drawPlasmaOrb(ctx, cx + jx, cy + bob + jy, 14.5, isHuman, armed, sprites);
            } else {
              const orbitR = count === 2 ? 12.5 : 14.5;
              const orbR = count === 2 ? 12.2 : 10.6;
              for (let k = 0; k < count; k += 1) {
                const a = baseAng + (k * Math.PI * 2) / count;
                drawPlasmaOrb(
                  ctx,
                  cx + Math.cos(a) * orbitR + jx,
                  cy + Math.sin(a) * orbitR + jy,
                  orbR,
                  isHuman,
                  armed,
                  sprites,
                );
              }
            }
          }
        }
      }

      // Assimilation flash highlights
      for (let i = crFlashCells.length - 1; i >= 0; i -= 1) {
        const fc = crFlashCells[i];
        const age = (now - fc.start) / 280;
        if (age >= 1) {
          crFlashCells.splice(i, 1);
          continue;
        }
        const x = CR_PAD + fc.c * CR_CELL;
        const y = CR_PAD + fc.r * CR_CELL;
        ctx.save();
        ctx.globalAlpha = (1 - age) * 0.55;
        host.roundedRectPath(ctx, x + 3, y + 3, CR_CELL - 6, CR_CELL - 6, 11);
        ctx.fillStyle = fc.owner === "human" ? "#6ee7b7" : "#fde68a";
        ctx.fill();
        ctx.restore();
      }

      // Placement ripple
      if (crPlaceRipple && !isLite()) {
        const age = (now - crPlaceRipple.start) / 360;
        if (age >= 1) {
          crPlaceRipple = null;
        } else {
          const p = crCellCenter(crPlaceRipple.r, crPlaceRipple.c);
          ctx.save();
          ctx.globalAlpha = 1 - age;
          ctx.beginPath();
          ctx.arc(p.x, p.y, 12 + age * 34, 0, Math.PI * 2);
          ctx.strokeStyle = crPlaceRipple.owner === "human" ? "#5eead4" : "#fde047";
          ctx.lineWidth = 2.5;
          ctx.stroke();
          ctx.restore();
        }
      }

      // Active wave explosion shockwaves & flying energy projectiles!
      if (crPlaybackActive && crActiveEv && crWaveIndex >= 0) {
        const wave = crActiveEv.waves?.[crWaveIndex];
        if (wave) {
          const t = clamp((now - crWaveStart) / crWaveDur, 0, 1);
          const ease = 1 - Math.pow(1 - t, 3);
          const isHuman = crActiveEv.actor === "human";
          (wave.explosions || []).forEach((exp) => {
            const origin = crCellCenter(exp.r, exp.c);
            // Shockwave ring
            ctx.save();
            ctx.globalAlpha = (1 - t) * 0.85;
            ctx.beginPath();
            ctx.arc(origin.x, origin.y, 12 + ease * 46, 0, Math.PI * 2);
            ctx.strokeStyle = isHuman ? "#a7f3d0" : "#fef08a";
            ctx.lineWidth = 3.2;
            ctx.stroke();
            ctx.beginPath();
            ctx.arc(origin.x, origin.y, 24 * (1 - t), 0, Math.PI * 2);
            ctx.fillStyle = "#ffffff";
            ctx.fill();
            ctx.restore();

            // Flying projectiles into orthogonal neighbors
            (exp.targets || []).forEach(([nr, nc]) => {
              const dst = crCellCenter(nr, nc);
              const px = origin.x + (dst.x - origin.x) * ease;
              const py = origin.y + (dst.y - origin.y) * ease;
              // Luminous tail
              ctx.save();
              ctx.beginPath();
              ctx.moveTo(origin.x + (dst.x - origin.x) * Math.max(0, ease - 0.35), origin.y + (dst.y - origin.y) * Math.max(0, ease - 0.35));
              ctx.lineTo(px, py);
              ctx.strokeStyle = isHuman ? "rgba(94, 234, 212, 0.72)" : "rgba(253, 224, 71, 0.75)";
              ctx.lineWidth = 5;
              ctx.lineCap = "round";
              ctx.stroke();
              ctx.restore();
              drawPlasmaOrb(ctx, px, py, 9.5, isHuman, true, sprites);
            });
          });
        }
      }
    }

    function renderChainReaction(fromPlayback = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "chain_reaction") return;
      const g = room.game;
      const bName = botName();
      document.getElementById("crBotLabel").textContent = bName;

      if (!fromPlayback && g) enqueueCrEvents(room, g);

      const canAct = Boolean(
        !busy && room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !crPlaybackActive,
      );

      if (!g) {
        document.getElementById("crTurnPill").textContent = "等待开局";
        document.getElementById("crMaxChainPill").textContent = "最高链爆 0";
        document.getElementById("crHumanOrbs").textContent = "0";
        document.getElementById("crBotOrbs").textContent = "0";
        document.getElementById("crHumanCells").textContent = "0 格";
        document.getElementById("crBotCells").textContent = "0 格";
        document.getElementById("crBalanceProgress").value = 50;
        document.getElementById("crResignBtn").disabled = true;
        renderHistoryPills(document.getElementById("crHistory"), [], "点击任意空格或翠玉格开始蓄能");
        if (!fromPlayback) drawChainReactionCanvas(performance.now());
        return;
      }

      const rKey = JSON.stringify({
        seq: g.action_seq,
        turn: g.turn,
        winner: g.winner,
        playing: crPlaybackActive,
        activeSeq: crActiveEv?.seq || 0,
        waveIdx: crWaveIndex,
        runExp: crRunningExplosions,
        busy,
        isPlayer: room.is_player,
        status: room.status,
      });
      if (rKey !== crLastRenderKey) {
        crLastRenderKey = rKey;
        const turnPill = document.getElementById("crTurnPill");
        if (crPlaybackActive) {
          turnPill.textContent = crActiveEv?.actor === "bot" ? `${bName} 量子链爆中…` : "量子链爆进行中…";
          turnPill.className = "v9-chip-pill is-gold";
        } else if (g.finished) {
          turnPill.textContent = g.winner === "human" ? "全盘同化 · 胜利！" : `${bName} 引爆全盘`;
          turnPill.className = `v9-chip-pill ${g.winner === "human" ? "is-jade" : "is-gold"}`;
        } else {
          turnPill.textContent = g.turn === "human" ? "轮到你充能" : `${bName} 蓄能中…`;
          turnPill.className = `v9-chip-pill ${g.turn === "human" ? "is-jade" : "is-gold"}`;
        }

        let hOrbs;
        let bOrbs;
        let hCells;
        let bCells;
        if (crPlaybackActive && crDisplayBoard) {
          const live = crComputeStats(crDisplayBoard);
          hOrbs = live.humanOrbs;
          bOrbs = live.botOrbs;
          hCells = live.humanCells;
          bCells = live.botCells;
          const liveMax = Math.max(crPrevMaxCascade, crActiveEv?.actor === "human" ? crRunningExplosions : 0);
          document.getElementById("crMaxChainPill").textContent = `最高链爆 ×${liveMax}`;
        } else {
          hOrbs = Number(g.human_orbs ?? 0);
          bOrbs = Number(g.bot_orbs ?? 0);
          hCells = Number(g.human_cells ?? 0);
          bCells = Number(g.bot_cells ?? 0);
          document.getElementById("crMaxChainPill").textContent = `最高链爆 ×${g.human_max_cascade ?? 0}`;
        }
        document.getElementById("crHumanOrbs").textContent = String(hOrbs);
        document.getElementById("crBotOrbs").textContent = String(bOrbs);
        document.getElementById("crHumanCells").textContent = `${hCells} 格`;
        document.getElementById("crBotCells").textContent = `${bCells} 格`;
        const total = hOrbs + bOrbs;
        document.getElementById("crBalanceProgress").value = total > 0 ? Math.round((hOrbs / total) * 100) : 50;
        document.getElementById("crResignBtn").disabled = !canAct;

        const visibleCrHist = (g.history || []).filter((ev) => {
          if (!crPlaybackActive || !crActiveEv) return true;
          return Number(ev?.seq || 0) < Number(crActiveEv.seq || 0);
        });
        const histLines = visibleCrHist.map((ev) => {
          const who = ev.actor === "human" ? "你" : bName;
          if (ev.action_kind === "resign") return `${who}选择认输`;
          const ex = Number(ev.total_explosions || 0);
          return ex > 0
            ? `${who}充能 (${ev.r + 1},${ev.c + 1}) → 链爆 ×${ex}（同化 ${ev.assimilated_count || 0} 格）`
            : `${who}在 (${ev.r + 1},${ev.c + 1}) 注入能量球`;
        });
        renderHistoryPills(document.getElementById("crHistory"), histLines, "点击任意空格或翠玉格开始蓄能");
      }

      if (!fromPlayback) {
        if (!rafId) drawChainReactionCanvas(performance.now());
        ensureRaf();
      }
    }

    function handleCrClick(event) {
      const canvas = document.getElementById("crCanvas");
      const room = host.getRoom();
      const g = room?.game;
      if (!canvas || !g || busy || crPlaybackActive) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const pt = canvasPoint(canvas, event, CR_W, CR_H);
      if (!pt) return;
      const c = Math.floor((pt.x - CR_PAD) / CR_CELL);
      const r = Math.floor((pt.y - CR_PAD) / CR_CELL);
      if (r < 0 || r >= 6 || c < 0 || c >= 9) return;
      const cell = g.board?.[r]?.[c];
      if (cell && cell.owner && cell.owner !== "human") {
        host.showToast("不能在对手占领的格子里充能");
        return;
      }
      sendAction("chain_reaction/action", { action: "place", r, c });
    }

    /* ======================================================================
       GAME 29: 《星河航道》 Starlight Tsuro (6x6 Bezier Starlanes + Ships)
       ====================================================================== */

    function drawTsuroTileCurves(ctx, ox, oy, size, pairs, opts = {}) {
      const { light = false, ghost = false, highlightPort = -1, danger = false, placedBy = "" } = opts;
      ctx.save();
      // Tile body
      host.roundedRectPath(ctx, ox + 2, oy + 2, size - 4, size - 4, 8);
      if (ghost) {
        ctx.fillStyle = danger
          ? "rgba(240, 106, 96, 0.18)"
          : (light ? "rgba(20, 133, 93, 0.16)" : "rgba(34, 197, 139, 0.16)");
      } else {
        ctx.fillStyle = light
          ? "rgba(255, 255, 255, 0.92)"
          : "rgba(15, 28, 42, 0.90)";
      }
      ctx.fill();
      ctx.strokeStyle = ghost
        ? (danger ? "#f87171" : "#34d399")
        : placedBy === "human"
        ? (light ? "rgba(20, 133, 93, 0.36)" : "rgba(52, 211, 153, 0.34)")
        : placedBy === "bot"
        ? (light ? "rgba(180, 83, 9, 0.36)" : "rgba(251, 191, 36, 0.34)")
        : (light ? "rgba(154, 98, 8, 0.30)" : "rgba(148, 198, 178, 0.25)");
      ctx.lineWidth = ghost ? 2 : 1.2;
      if (ghost) ctx.setLineDash([5, 4]);
      ctx.stroke();
      ctx.setLineDash([]);

      // Draw all 4 silky bezier port-pair curves
      (Array.isArray(pairs) ? pairs : []).forEach(([a, b]) => {
        const pts = tsuroBezierPoints(ox, oy, size, a, b);
        const isPath = highlightPort >= 0 && (a === highlightPort || b === highlightPort);

        const trace = () => {
          ctx.beginPath();
          ctx.moveTo(pts[0].x, pts[0].y);
          ctx.bezierCurveTo(pts[1].x, pts[1].y, pts[2].x, pts[2].y, pts[3].x, pts[3].y);
        };

        // Outer nebula silk glow
        trace();
        ctx.lineCap = "round";
        ctx.strokeStyle = isPath
          ? (danger ? "rgba(248, 113, 113, 0.45)" : "rgba(52, 211, 153, 0.46)")
          : (light ? "rgba(180, 130, 42, 0.22)" : "rgba(129, 140, 248, 0.26)");
        ctx.lineWidth = isPath ? 9 : 6;
        ctx.stroke();

        // Crisp gilded / emerald core thread
        trace();
        ctx.strokeStyle = isPath
          ? (danger ? "#f87171" : "#5eead4")
          : ghost
          ? (light ? "#0f7653" : "#99f6e4")
          : (light ? "#9a6208" : "#f0d38a");
        ctx.lineWidth = isPath ? 3.2 : 2.2;
        ctx.stroke();
      });

      // 8 perimeter port anchor dots
      for (let p = 0; p < 8; p += 1) {
        const pt = TSURO_PORTS[p];
        ctx.beginPath();
        ctx.arc(ox + pt.x * size, oy + pt.y * size, 2.3, 0, Math.PI * 2);
        ctx.fillStyle = light ? "#0f7653" : "#cbd5e1";
        ctx.fill();
      }
      ctx.restore();
    }

    function simulateTsuroPreview(board, ships, rotatedPairs) {
      const hShip = ships?.human;
      if (!hShip || !hShip.alive || !Array.isArray(hShip.waiting_cell)) return null;
      const [wr, wc] = hShip.waiting_cell;
      let r = wr;
      let c = wc;
      let inPort = Number(hShip.port);
      const segs = [];
      let alive = true;
      let dangerReason = "";
      const visited = new Set();

      for (let step = 0; step < 36; step += 1) {
        const key = `${r},${c},${inPort}`;
        if (visited.has(key)) break;
        visited.add(key);
        const tilePairs = (r === wr && c === wc) ? rotatedPairs : board?.[r]?.[c]?.pairs;
        if (!Array.isArray(tilePairs)) break;
        let outPort = -1;
        for (const [a, b] of tilePairs) {
          if (a === inPort) { outPort = b; break; }
          if (b === inPort) { outPort = a; break; }
        }
        if (outPort < 0) break;
        segs.push({ r, c, in_port: inPort, out_port: outPort });
        const [dr, dc, nextEntry] = TSURO_CROSS[outPort];
        const nr = r + dr;
        const nc = c + dc;
        if (nr < 0 || nr >= 6 || nc < 0 || nc >= 6) {
          alive = false;
          dangerReason = "edge";
          break;
        }
        const bShip = ships?.bot;
        if (bShip?.alive && bShip.r === nr && bShip.c === nc && bShip.port === nextEntry) {
          alive = false;
          dangerReason = "collision";
          break;
        }
        r = nr;
        c = nc;
        inPort = nextEntry;
      }
      return { wr, wc, segs, alive, dangerReason };
    }

    function drawStarship(ctx, x, y, angleRad, owner, light) {
      const isHuman = owner === "human";
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angleRad);

      // Luminous engine aura
      if (!isLite()) {
        const aura = ctx.createRadialGradient(0, 0, 2, 0, 0, 18);
        aura.addColorStop(0, isHuman ? "rgba(94, 234, 212, 0.72)" : "rgba(251, 191, 36, 0.72)");
        aura.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = aura;
        ctx.beginPath();
        ctx.arc(0, 0, 18, 0, Math.PI * 2);
        ctx.fill();
      }

      // Sleek triangular starship hull pointing +x
      ctx.beginPath();
      ctx.moveTo(14, 0);
      ctx.lineTo(-9, -9);
      ctx.lineTo(-4, 0);
      ctx.lineTo(-9, 9);
      ctx.closePath();
      ctx.fillStyle = isHuman ? (light ? "#0f8a5f" : "#34d399") : (light ? "#d97706" : "#fbbf24");
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.8;
      ctx.stroke();
      ctx.restore();
    }

    function shipDockTransform(ship) {
      const pt = TSURO_PORTS[Number(ship.port || 0)];
      const ox = TS_PAD + ship.c * TS_CELL;
      const oy = TS_PAD + ship.r * TS_CELL;
      return {
        x: ox + pt.x * TS_CELL,
        y: oy + pt.y * TS_CELL,
        angle: Math.atan2(pt.ny, pt.nx),
      };
    }

    function startNextTsuroEvent() {
      if (!tsQueue.length) {
        tsPlaybackActive = false;
        tsActiveEv = null;
        tsDisplayBoard = null;
        tsDisplayShips = null;
        tsTrails = { human: [], bot: [] };
        const g = host.getRoom()?.game;
        if (g) {
          tsLastBoardBackup = deepClone(g.board);
          tsLastShipsBackup = deepClone(g.ships);
        }
        tsLastRenderKey = "";
        host.render();
        return;
      }
      const ev = tsQueue.shift();
      tsPlaybackActive = true;
      tsActiveEv = ev;
      if (!tsDisplayBoard) tsDisplayBoard = deepClone(tsLastBoardBackup || host.getRoom()?.game?.board);
      if (!tsDisplayShips) tsDisplayShips = deepClone(tsLastShipsBackup || host.getRoom()?.game?.ships);

      // Place the new tile immediately on tsDisplayBoard
      if (ev.placed && tsDisplayBoard?.[ev.placed.r]) {
        tsDisplayBoard[ev.placed.r][ev.placed.c] = {
          tile_id: ev.placed.tile_id,
          rotation: ev.placed.rotation,
          pairs: ev.placed.pairs,
          placed_by: ev.actor,
        };
      }
      host.SoundFX?.wood?.();
      tsSegIndex = 0;
      tsSegStart = performance.now();
      tsTrails = { human: [], bot: [] };
      tsLastRenderKey = "";
      renderTsuro(true);
      ensureRaf();
      drawTsuroCanvas(performance.now());
    }

    function enqueueTsuroEvents(room, g) {
      const seq = Number(g.action_seq || 0);
      if (tsRoomId !== room.room_id || seq < tsLastSeq) {
        tsRoomId = room.room_id;
        tsHydrated = false;
        tsLastSeq = 0;
        tsQueue = [];
        tsPlaybackActive = false;
        tsActiveEv = null;
        tsDisplayBoard = null;
        tsDisplayShips = null;
        tsSelectedIdx = 0;
        tsRotation = 0;
      }
      if (!tsHydrated) {
        tsHydrated = true;
        tsLastSeq = seq;
        tsLastBoardBackup = deepClone(g.board);
        tsLastShipsBackup = deepClone(g.ships);
        return;
      }
      const evs = Array.isArray(g.last_turn_events) ? g.last_turn_events : [];
      const fresh = evs.filter((ev) => Number(ev?.seq || 0) > tsLastSeq && ev.action === "place_tile");
      if (!fresh.length) {
        if (!tsPlaybackActive) {
          tsLastBoardBackup = deepClone(g.board);
          tsLastShipsBackup = deepClone(g.ships);
        }
        return;
      }
      tsLastSeq = Number(fresh[fresh.length - 1].seq || seq);
      if (isLite()) {
        tsLastBoardBackup = deepClone(g.board);
        tsLastShipsBackup = deepClone(g.ships);
        return;
      }
      if (!tsPlaybackActive) {
        tsDisplayBoard = deepClone(tsLastBoardBackup || g.board);
        tsDisplayShips = deepClone(tsLastShipsBackup || g.ships);
      }
      fresh.forEach((ev) => tsQueue.push(ev));
      if (!tsPlaybackActive) startNextTsuroEvent();
    }

    function drawTsuroCanvas(now = performance.now()) {
      const canvas = document.getElementById("tsCanvas");
      const room = host.getRoom();
      if (!canvas || room?.game_type !== "tsuro") return;
      const ctx = prepCanvas(canvas, TS_W, TS_H);
      if (!ctx) return;

      const g = room.game;
      const light = isLight();

      // Deep-space starfield (dark) / Gilded astronomical chart (light)
      const bg = ctx.createRadialGradient(TS_W * 0.5, TS_H * 0.45, 40, TS_W * 0.5, TS_H * 0.5, TS_W * 0.72);
      if (light) {
        bg.addColorStop(0, "#fbfdf9");
        bg.addColorStop(0.65, "#edf4ee");
        bg.addColorStop(1, "#dde9e2");
      } else {
        bg.addColorStop(0, "#102033");
        bg.addColorStop(0.55, "#091321");
        bg.addColorStop(1, "#050a12");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, TS_W, TS_H);

      // Twinkling stars or celestial rings
      if (light) {
        ctx.strokeStyle = "rgba(154, 98, 8, 0.14)";
        ctx.lineWidth = 1;
        [140, 235, 300].forEach((rad) => {
          ctx.beginPath();
          ctx.arc(TS_W / 2, TS_H / 2, rad, 0, Math.PI * 2);
          ctx.stroke();
        });
      } else {
        COSMIC_STARS.forEach((st) => {
          const tw = isLite() ? 0.55 : (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(now * 0.002 + st.phase)));
          ctx.fillStyle = st.tint;
          ctx.globalAlpha = tw * 0.7;
          ctx.beginPath();
          ctx.arc(st.u * TS_W, st.v * TS_H, st.r, 0, Math.PI * 2);
          ctx.fill();
        });
        ctx.globalAlpha = 1;
      }

      // Outer gilded astrolabe border
      ctx.strokeStyle = light ? "rgba(154, 98, 8, 0.45)" : "rgba(240, 185, 91, 0.36)";
      ctx.lineWidth = 2;
      ctx.strokeRect(TS_PAD, TS_PAD, TS_CELL * 6, TS_CELL * 6);

      // 6x6 grid lines & subtle cell frames
      ctx.strokeStyle = light ? "rgba(25, 72, 55, 0.14)" : "rgba(148, 198, 178, 0.15)";
      ctx.lineWidth = 1;
      for (let i = 1; i < 6; i += 1) {
        const p = TS_PAD + i * TS_CELL;
        ctx.beginPath();
        ctx.moveTo(p, TS_PAD);
        ctx.lineTo(p, TS_PAD + 6 * TS_CELL);
        ctx.moveTo(TS_PAD, p);
        ctx.lineTo(TS_PAD + 6 * TS_CELL, p);
        ctx.stroke();
      }

      const boardData = (tsPlaybackActive && tsDisplayBoard) ? tsDisplayBoard : g?.board;
      const shipsData = (tsPlaybackActive && tsDisplayShips) ? tsDisplayShips : g?.ships;

      // Placed starlight tiles
      if (Array.isArray(boardData)) {
        for (let r = 0; r < 6; r += 1) {
          for (let c = 0; c < 6; c += 1) {
            const tile = boardData[r]?.[c];
            if (!tile) continue;
            drawTsuroTileCurves(ctx, TS_PAD + c * TS_CELL, TS_PAD + r * TS_CELL, TS_CELL, tile.pairs, {
              light,
              placedBy: tile.placed_by || "",
            });
          }
        }
      }

      // Live Ghost Preview on Human's waiting_cell!
      const canAct = Boolean(
        !busy && room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !tsPlaybackActive,
      );
      const hand = Array.isArray(g?.human_hand) ? g.human_hand : [];
      const previewPill = document.getElementById("tsPreviewPill");
      if (canAct && hand[tsSelectedIdx] && shipsData?.human?.alive && Array.isArray(shipsData.human.waiting_cell)) {
        const rotPairs = rotateTsuroPairs(hand[tsSelectedIdx].pairs, tsRotation);
        const sim = simulateTsuroPreview(boardData, shipsData, rotPairs);
        if (sim) {
          const ox = TS_PAD + sim.wc * TS_CELL;
          const oy = TS_PAD + sim.wr * TS_CELL;
          drawTsuroTileCurves(ctx, ox, oy, TS_CELL, rotPairs, {
            light,
            ghost: true,
            highlightPort: Number(shipsData.human.port),
            danger: !sim.alive,
          });
          // Highlight predicted multi-tile glide path
          ctx.save();
          ctx.strokeStyle = sim.alive ? "#5eead4" : "#f87171";
          ctx.lineWidth = 4;
          ctx.lineCap = "round";
          ctx.setLineDash([7, 5]);
          sim.segs.forEach((seg) => {
            const pts = tsuroBezierPoints(TS_PAD + seg.c * TS_CELL, TS_PAD + seg.r * TS_CELL, TS_CELL, seg.in_port, seg.out_port);
            ctx.beginPath();
            ctx.moveTo(pts[0].x, pts[0].y);
            ctx.bezierCurveTo(pts[1].x, pts[1].y, pts[2].x, pts[2].y, pts[3].x, pts[3].y);
            ctx.stroke();
          });
          ctx.restore();

          if (previewPill) {
            previewPill.hidden = false;
            previewPill.className = `ts-preview-pill${sim.alive ? "" : " is-danger"}`;
            previewPill.textContent = sim.alive
              ? `预演安全 · 将滑行 ${sim.segs.length} 格（点击高亮格或下方按钮放置）`
              : sim.dangerReason === "collision"
              ? "⚠ 危险：此角度将与敌舰迎面相撞！按 R 旋转"
              : "⚠ 危险：此角度将冲出星域边界！按 R 旋转";
          }
        }
      } else if (previewPill) {
        previewPill.hidden = true;
      }

      // Comet Ship Animation or Resting Ships
      if (tsPlaybackActive && tsActiveEv) {
        const traces = tsActiveEv.move_traces || { human: [], bot: [] };
        const maxSegs = Math.max((traces.human || []).length, (traces.bot || []).length);
        const segDur = 360;
        const t = clamp((now - tsSegStart) / segDur, 0, 1);

        ["human", "bot"].forEach((owner) => {
          const list = traces[owner] || [];
          const shipAfter = tsActiveEv.ships_after?.[owner];
          if (list.length > 0 && tsSegIndex < list.length) {
            const seg = list[tsSegIndex];
            const pts = tsuroBezierPoints(TS_PAD + seg.c * TS_CELL, TS_PAD + seg.r * TS_CELL, TS_CELL, seg.in_port, seg.out_port);
            const pos = evalCubic(pts, t);
            const tan = evalCubicTangent(pts, t);
            const ang = Math.atan2(tan.y, tan.x);
            tsTrails[owner].push({ x: pos.x, y: pos.y });
            if (tsTrails[owner].length > 22) tsTrails[owner].shift();

            // Stardust comet trail
            const tr = tsTrails[owner];
            for (let i = 1; i < tr.length; i += 1) {
              const alpha = i / tr.length;
              ctx.beginPath();
              ctx.moveTo(tr[i - 1].x, tr[i - 1].y);
              ctx.lineTo(tr[i].x, tr[i].y);
              ctx.strokeStyle = owner === "human"
                ? `rgba(94, 234, 212, ${(alpha * 0.7).toFixed(2)})`
                : `rgba(251, 191, 36, ${(alpha * 0.7).toFixed(2)})`;
              ctx.lineWidth = alpha * 5;
              ctx.lineCap = "round";
              ctx.stroke();
            }
            drawStarship(ctx, pos.x, pos.y, ang, owner, light);
          } else if (shipAfter?.alive) {
            const st = shipDockTransform(shipAfter);
            drawStarship(ctx, st.x, st.y, st.angle, owner, light);
          }
        });

        if (t >= 1) {
          // Check if either ship hit edge or collision on this segment
          ["human", "bot"].forEach((owner) => {
            const seg = (traces[owner] || [])[tsSegIndex];
            if (seg && (seg.edge_exit || seg.collision)) {
              const pts = tsuroBezierPoints(TS_PAD + seg.c * TS_CELL, TS_PAD + seg.r * TS_CELL, TS_CELL, seg.in_port, seg.out_port);
              tsExplosions.push({ x: pts[3].x, y: pts[3].y, owner, start: now });
              host.SoundFX?.capture?.();
            }
          });
          playChimeStep(host, tsSegIndex, "crystal");
          tsSegIndex += 1;
          tsSegStart = now;
          if (tsSegIndex >= maxSegs) {
            tsDisplayShips = deepClone(tsActiveEv.ships_after || tsDisplayShips);
            startNextTsuroEvent();
          }
        }
      } else if (shipsData) {
        ["human", "bot"].forEach((owner) => {
          const ship = shipsData[owner];
          if (!ship || !ship.alive) return;
          const st = shipDockTransform(ship);
          drawStarship(ctx, st.x, st.y, st.angle, owner, light);
        });
      }

      // Supernova exit/collision rings
      for (let i = tsExplosions.length - 1; i >= 0; i -= 1) {
        const ex = tsExplosions[i];
        const age = (now - ex.start) / 620;
        if (age >= 1) {
          tsExplosions.splice(i, 1);
          continue;
        }
        ctx.save();
        ctx.globalAlpha = 1 - age;
        ctx.beginPath();
        ctx.arc(ex.x, ex.y, 10 + age * 44, 0, Math.PI * 2);
        ctx.strokeStyle = ex.owner === "human" ? "#5eead4" : "#fbbf24";
        ctx.lineWidth = 3.5;
        ctx.stroke();
        ctx.restore();
      }
    }

    function renderTsuroHandCanvases() {
      const room = host.getRoom();
      const g = room?.game;
      const grid = document.getElementById("tsHandGrid");
      if (!grid) return;
      grid.replaceChildren();
      const hand = Array.isArray(g?.human_hand) ? g.human_hand : [];
      const canAct = Boolean(
        !busy && room?.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !tsPlaybackActive,
      );
      if (tsSelectedIdx >= hand.length) tsSelectedIdx = 0;
      const light = isLight();

      if (!hand.length) {
        const empty = document.createElement("span");
        empty.className = "v9-sub-meta";
        empty.textContent = g ? (room.is_player ? "手牌已全部打出" : "观战模式隐藏玩家手牌") : "开局后将自动分发 3 张星轨板块";
        grid.appendChild(empty);
        return;
      }

      hand.forEach((tile, idx) => {
        const isSel = idx === tsSelectedIdx;
        const card = document.createElement("button");
        card.type = "button";
        card.disabled = !canAct;
        card.className = `ts-hand-card${isSel ? " is-selected" : ""}`;
        const mini = document.createElement("canvas");
        mini.className = "ts-hand-canvas";
        mini.width = 112;
        mini.height = 112;
        const label = document.createElement("span");
        label.className = "ts-hand-label";
        label.textContent = isSel ? `星轨 #${idx + 1} · 已选中` : `星轨 #${idx + 1}`;
        card.append(mini, label);
        card.addEventListener("click", () => {
          if (!canAct) return;
          if (tsSelectedIdx === idx) {
            tsRotation = (tsRotation + 1) % 4;
            host.SoundFX?.flip?.();
          } else {
            tsSelectedIdx = idx;
            tsRotation = 0;
            host.SoundFX?.chime?.();
          }
          tsLastRenderKey = "";
          renderTsuro();
        });
        grid.appendChild(card);

        // Draw crisp High-DPI mini tile curves
        const mctx = prepCanvas(mini, 112, 112);
        if (mctx) {
          mctx.fillStyle = light ? "#edf4ee" : "#07101c";
          mctx.fillRect(0, 0, 112, 112);
          const rotPairs = isSel ? rotateTsuroPairs(tile.pairs, tsRotation) : tile.pairs;
          drawTsuroTileCurves(mctx, 6, 6, 100, rotPairs, { light });
        }
      });
    }

    function commitTsuroPlace() {
      const room = host.getRoom();
      const g = room?.game;
      if (!g || busy || tsPlaybackActive) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const hand = Array.isArray(g.human_hand) ? g.human_hand : [];
      if (!hand[tsSelectedIdx]) return;
      const idx = tsSelectedIdx;
      const rot = tsRotation;
      tsRotation = 0;
      sendAction("tsuro/action", {
        action: "place",
        hand_index: idx,
        rotation: rot,
      });
    }

    function renderTsuro(fromPlayback = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "tsuro") return;
      const g = room.game;
      const bName = botName();
      document.getElementById("tsBotTitle").textContent = `${bName} 琥珀星舰`;

      if (!fromPlayback && g) enqueueTsuroEvents(room, g);

      const canAct = Boolean(
        !busy && room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !tsPlaybackActive,
      );

      if (!g) {
        document.getElementById("tsTurnPill").textContent = "等待开局";
        document.getElementById("tsDeckPill").textContent = "星轨余牌 29";
        document.getElementById("tsHumanDist").textContent = "航程 0 格";
        document.getElementById("tsBotDist").textContent = "航程 0 格";
        document.getElementById("tsHumanState").textContent = "待命";
        document.getElementById("tsBotState").textContent = "待命";
        document.getElementById("tsRotReadout").textContent = "旋转 0°";
        document.getElementById("tsRotateBtn").disabled = true;
        document.getElementById("tsPlaceBtn").disabled = true;
        document.getElementById("tsResignBtn").disabled = true;
        renderTsuroHandCanvases();
        renderHistoryPills(document.getElementById("tsHistory"), [], "铺设你的首块星轨板块，引领翠玉星舰启航");
        if (!fromPlayback) drawTsuroCanvas(performance.now());
        return;
      }

      const key = JSON.stringify({
        seq: g.action_seq,
        turn: g.turn,
        winner: g.winner,
        sel: tsSelectedIdx,
        rot: tsRotation,
        playing: tsPlaybackActive,
        activeSeq: tsActiveEv?.seq || 0,
        busy,
        isPlayer: room.is_player,
        status: room.status,
      });
      if (key !== tsLastRenderKey) {
        tsLastRenderKey = key;
        const turnPill = document.getElementById("tsTurnPill");
        if (tsPlaybackActive) {
          turnPill.textContent = tsActiveEv?.actor === "bot" ? `${bName} 星舰航行中…` : "星舰滑行中…";
          turnPill.className = "v9-chip-pill is-gold";
        } else if (g.finished) {
          turnPill.textContent = g.winner === "human" ? "星海领航 · 胜利！" : g.winner === "bot" ? `${bName} 险胜` : "双舰同陨 · 平局";
          turnPill.className = `v9-chip-pill ${g.winner === "human" ? "is-jade" : "is-gold"}`;
        } else {
          turnPill.textContent = g.turn === "human" ? "轮到你铺设星轨" : `${bName} 规划航线…`;
          turnPill.className = `v9-chip-pill ${g.turn === "human" ? "is-jade" : "is-gold"}`;
        }
        const shipsView = (tsPlaybackActive && tsDisplayShips) ? tsDisplayShips : g.ships;
        const hs = shipsView?.human;
        const bs = shipsView?.bot;
        document.getElementById("tsDeckPill").textContent = `星轨余牌 ${g.deck_remaining ?? 0}`;
        document.getElementById("tsHumanDist").textContent = `航程 ${hs?.distance ?? g.human_distance ?? 0} 格`;
        document.getElementById("tsBotDist").textContent = `航程 ${bs?.distance ?? g.bot_distance ?? 0} 格`;
        const hState = document.getElementById("tsHumanState");
        hState.textContent = hs?.alive ? "在轨巡航" : (hs?.elim_reason === "collision" ? "相撞出局" : "飞出边界");
        hState.className = `v9-chip-pill ${hs?.alive ? "is-jade" : "is-danger"}`;
        const bState = document.getElementById("tsBotState");
        bState.textContent = bs?.alive ? `在轨 · ${g.bot_hand_count ?? 0} 牌` : (bs?.elim_reason === "collision" ? "相撞出局" : "飞出边界");
        bState.className = `v9-chip-pill ${bs?.alive ? "is-gold" : "is-danger"}`;

        document.getElementById("tsRotReadout").textContent = `旋转 ${(tsRotation * 90) % 360}°`;
        const hasHand = Array.isArray(g.human_hand) && g.human_hand.length > 0;
        document.getElementById("tsRotateBtn").disabled = !(canAct && hasHand);
        document.getElementById("tsPlaceBtn").disabled = !(canAct && hasHand);
        document.getElementById("tsResignBtn").disabled = !canAct;

        renderTsuroHandCanvases();

        const visibleTsHist = (g.history || []).filter((ev) => {
          if (!tsPlaybackActive || !tsActiveEv) return true;
          return Number(ev?.seq || 0) < Number(tsActiveEv.seq || 0);
        });
        const histLines = visibleTsHist.map((ev) => {
          const who = ev.actor === "human" ? "你" : bName;
          if (ev.action === "resign") return `${who}选择认输`;
          const p = ev.placed || {};
          const hSteps = (ev.move_traces?.human || []).length;
          const bSteps = (ev.move_traces?.bot || []).length;
          return `${who}在 (${(p.r ?? 0) + 1},${(p.c ?? 0) + 1}) 铺设星轨（我滑${hSteps}格 · 敌滑${bSteps}格）`;
        });
        renderHistoryPills(document.getElementById("tsHistory"), histLines, "选中下方手牌并旋转，点击高亮格放置星轨");
      }

      if (!fromPlayback) {
        if (!rafId) drawTsuroCanvas(performance.now());
        ensureRaf();
      }
    }

    function handleTsuroCanvasClick(event) {
      const canvas = document.getElementById("tsCanvas");
      const room = host.getRoom();
      const g = room?.game;
      if (!canvas || !g || busy || tsPlaybackActive) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const pt = canvasPoint(canvas, event, TS_W, TS_H);
      if (!pt) return;
      const c = Math.floor((pt.x - TS_PAD) / TS_CELL);
      const r = Math.floor((pt.y - TS_PAD) / TS_CELL);
      const wait = g.ships?.human?.waiting_cell;
      if (Array.isArray(wait) && wait[0] === r && wait[1] === c) {
        commitTsuroPlace();
      }
    }

    /* ======================================================================
       GAME 30: 《星辉弹珠》 Arcane Peggle (600x680 High-DPI Physics VFX)
       ====================================================================== */

    function computePegglePreview(angleDeg, pegs, cacheKey = "") {
      if (cacheKey && pgPreviewCache.key === cacheKey) {
        return pgPreviewCache.pts;
      }
      const rad = (clamp(angleDeg, PG_MIN_ANG, PG_MAX_ANG) * Math.PI) / 180;
      let x = PG_LX + PG_BARREL * Math.sin(rad);
      let y = PG_LY + PG_BARREL * Math.cos(rad);
      let vx = PG_V * Math.sin(rad);
      let vy = PG_V * Math.cos(rad);
      const active = (Array.isArray(pegs) ? pegs : []).filter((p) => p.alive);
      const pts = [{ x, y, bounce: false }];
      let bounces = 0;

      for (let step = 1; step < 145; step += 1) {
        vy += PG_G * PG_DT;
        x += vx * PG_DT;
        y += vy * PG_DT;
        let hit = false;
        if (x < PG_RBALL) {
          x = PG_RBALL;
          vx = Math.abs(vx) * PG_WALL_REST;
          hit = true;
        } else if (x > PG_W - PG_RBALL) {
          x = PG_W - PG_RBALL;
          vx = -Math.abs(vx) * PG_WALL_REST;
          hit = true;
        }
        if (y < PG_RBALL) {
          y = PG_RBALL;
          vy = Math.abs(vy) * PG_WALL_REST;
          hit = true;
        }
        for (let i = 0; i < active.length; i += 1) {
          const peg = active[i];
          const dx = x - peg.x;
          const dy = y - peg.y;
          if (dx * dx + dy * dy < PG_COLL_SQ) {
            const dist = Math.hypot(dx, dy);
            const nx = dist > 1e-6 ? dx / dist : 0;
            const ny = dist > 1e-6 ? dy / dist : -1;
            x = peg.x + nx * PG_COLL;
            y = peg.y + ny * PG_COLL;
            const vn = vx * nx + vy * ny;
            if (vn < 0) {
              vx -= (1 + PG_PEG_REST) * vn * nx;
              vy -= (1 + PG_PEG_REST) * vn * ny;
            }
            hit = true;
            break;
          }
        }
        if (hit) {
          pts.push({ x, y, bounce: true });
          bounces += 1;
          if (bounces > 1) break;
        } else if (step % 4 === 0) {
          pts.push({ x, y, bounce: false });
        }
        if (y > PG_BUCKET_Y) break;
      }
      if (cacheKey) pgPreviewCache = { key: cacheKey, pts };
      return pts;
    }

    function samplePegglePath(ballPath, t) {
      if (!Array.isArray(ballPath) || !ballPath.length) return { x: PG_LX, y: PG_LY + PG_BARREL };
      if (t <= ballPath[0][2]) return { x: ballPath[0][0], y: ballPath[0][1] };
      const last = ballPath[ballPath.length - 1];
      if (t >= last[2]) return { x: last[0], y: last[1] };
      let lo = 0;
      let hi = ballPath.length - 1;
      while (lo + 1 < hi) {
        const mid = (lo + hi) >> 1;
        if (ballPath[mid][2] <= t) lo = mid;
        else hi = mid;
      }
      const p0 = ballPath[lo];
      const p1 = ballPath[hi];
      const span = Math.max(1e-5, p1[2] - p0[2]);
      const frac = clamp((t - p0[2]) / span, 0, 1);
      return {
        x: p0[0] + (p1[0] - p0[0]) * frac,
        y: p0[1] + (p1[1] - p0[1]) * frac,
      };
    }

    function spawnPeggleParticles(x, y, color, count = 14) {
      if (isLite()) return;
      for (let i = 0; i < count; i += 1) {
        const a = (Math.PI * 2 * i) / count + (i % 3) * 0.2;
        const spd = 1.4 + (i % 4) * 0.9;
        pgParticles.push({
          x,
          y,
          vx: Math.cos(a) * spd,
          vy: Math.sin(a) * spd - 0.6,
          color,
          r: 2 + (i % 3) * 1.1,
          life: 1,
        });
      }
    }

    function capturePeggleStats(g) {
      if (!g) return null;
      return {
        human_score: Number(g.human_score ?? 0),
        bot_score: Number(g.bot_score ?? 0),
        human_shots: Number(g.human_shots ?? 0),
        bot_shots: Number(g.bot_shots ?? 0),
        human_bucket_refunds: Number(g.human_bucket_refunds ?? 0),
        bot_bucket_refunds: Number(g.bot_bucket_refunds ?? 0),
        human_bucket_catches: Number(g.human_bucket_catches ?? 0),
        bot_bucket_catches: Number(g.bot_bucket_catches ?? 0),
        human_max_combo: Number(g.human_max_combo ?? 0),
        bot_max_combo: Number(g.bot_max_combo ?? 0),
        cores_remaining: Number(g.cores_remaining ?? 0),
        fever_multiplier: Number(g.fever_multiplier ?? 1),
        turn: g.turn || "human",
        finished: Boolean(g.finished),
        winner: g.winner || "",
      };
    }

    function startNextPeggleEvent() {
      if (!pgQueue.length) {
        pgPlaybackActive = false;
        pgActiveEv = null;
        pgSubPhase = "";
        pgDisplayPegs = null;
        pgDisplayStats = null;
        pgLitPegIds = new Set();
        const g = host.getRoom()?.game;
        if (g?.pegs) pgPrevPegsBackup = deepClone(g.pegs);
        if (g) pgPrevStatsBackup = capturePeggleStats(g);
        pgLastRenderKey = "";
        host.render();
        return;
      }

      const ev = pgQueue.shift();
      pgPlaybackActive = true;
      pgActiveEv = ev;
      pgLitPegIds = new Set();
      pgHitApplied = 0;
      pgFlightT = 0;
      if (!pgDisplayPegs) {
        pgDisplayPegs = deepClone(pgPrevPegsBackup || host.getRoom()?.game?.pegs || []);
      }
      if (!pgDisplayStats) {
        pgDisplayStats = deepClone(pgPrevStatsBackup || capturePeggleStats(host.getRoom()?.game));
      }

      if (ev.actor === "bot" && !isLite()) {
        pgSubPhase = "telegraph";
        pgTelegraphFrom = pgAimAngle;
        pgPhaseStart = performance.now();
      } else {
        pgSubPhase = "flight";
        pgAimAngle = Number(ev.angle_deg ?? pgAimAngle);
        pgPhaseStart = performance.now();
        host.SoundFX?.flip?.();
      }
      pgLastRenderKey = "";
      renderPeggle(true);
      ensureRaf();
      drawPeggleCanvas(performance.now());
    }

    function enqueuePeggleEvents(room, g) {
      const seq = Number(g.action_seq || 0);
      if (pgRoomId !== room.room_id || seq < pgLastSeq) {
        pgRoomId = room.room_id;
        pgHydrated = false;
        pgLastSeq = 0;
        pgQueue = [];
        pgPlaybackActive = false;
        pgActiveEv = null;
        pgSubPhase = "";
        pgDisplayPegs = null;
        pgDisplayStats = null;
        pgLitPegIds = new Set();
      }
      if (!pgHydrated) {
        pgHydrated = true;
        pgLastSeq = seq;
        pgBackupSeq = seq;
        pgPrevPegsBackup = deepClone(g.pegs || []);
        pgPrevStatsBackup = capturePeggleStats(g);
        pgPreviewCache = { key: "", pts: [] };
        return;
      }
      const evs = Array.isArray(g.last_turn_events) ? g.last_turn_events : [];
      const fresh = evs.filter((ev) => Number(ev?.seq || 0) > pgLastSeq && ev.action === "fire");
      if (!fresh.length) {
        if (!pgPlaybackActive && seq !== pgBackupSeq) {
          pgBackupSeq = seq;
          pgPrevPegsBackup = deepClone(g.pegs || []);
          pgPrevStatsBackup = capturePeggleStats(g);
          pgPreviewCache = { key: "", pts: [] };
        }
        return;
      }
      pgLastSeq = Number(fresh[fresh.length - 1].seq || seq);
      pgPreviewCache = { key: "", pts: [] };

      if (isLite()) {
        const lastEv = fresh[fresh.length - 1];
        if (lastEv.fever_triggered) triggerPeggleFeverBanner(lastEv);
        if (lastEv.bucket_caught) triggerPeggleBucketBanner(lastEv);
        pgBackupSeq = seq;
        pgPrevPegsBackup = deepClone(g.pegs || []);
        pgPrevStatsBackup = capturePeggleStats(g);
        return;
      }

      if (!pgPlaybackActive) {
        pgDisplayPegs = deepClone(pgPrevPegsBackup || g.pegs || []);
        pgDisplayStats = deepClone(pgPrevStatsBackup || capturePeggleStats(g));
      }
      fresh.forEach((ev) => pgQueue.push(ev));
      if (!pgPlaybackActive) startNextPeggleEvent();
    }

    function triggerPeggleFeverBanner(ev) {
      const el = document.getElementById("pgFeverBanner");
      const sub = document.getElementById("pgFeverSub");
      if (!el) return;
      window.clearTimeout(pgFeverTimer);
      if (sub) {
        const who = ev.actor === "human" ? "你" : botName();
        sub.textContent = `${who}打出 ${ev.combo || 0} 连击 · 单发狂揽 +${ev.shot_score || 0} 分！`;
      }
      el.hidden = false;
      host.SoundFX?.win?.();
      if (ev.actor === "human") host.celebrate?.("victory");
      pgFeverTimer = window.setTimeout(() => { el.hidden = true; }, 2200);
    }

    function triggerPeggleBucketBanner(ev) {
      const el = document.getElementById("pgBucketBanner");
      if (!el) return;
      window.clearTimeout(pgBannerTimer);
      const who = ev.actor === "human" ? "你" : botName();
      el.textContent = ev.shot_refunded
        ? `⚡ ${who}触发能量桶接球！+500 分 · 回充 +1 颗弹珠`
        : `⚡ ${who}触发能量桶接球！+500 分奖励`;
      el.hidden = false;
      host.SoundFX?.win?.();
      pgBannerTimer = window.setTimeout(() => { el.hidden = true; }, 1700);
    }

    function getPgSpritePack(light, dpr) {
      const key = `${light ? 1 : 0}|${dpr}`;
      if (pgSpriteCache.key === key && pgSpriteCache.pegs && pgSpriteCache.bg) {
        return pgSpriteCache;
      }
      const palettes = {
        core: { hi: "#fef08a", mid: "#f59e0b", lo: "#9a3412" },
        star: { hi: "#e0f2fe", mid: "#0ea5e9", lo: "#1e3a8a" },
        prism: { hi: "#f3e8ff", mid: "#a855f7", lo: "#4c1d95" },
        nova: { hi: "#ffe4e6", mid: "#f43f5e", lo: "#881337" },
      };
      const pegs = {};
      const r = PG_RPEG;
      const size = 48;
      const half = size / 2;
      Object.keys(palettes).forEach((kind) => {
        const pal = palettes[kind];
        [0, 1].forEach((litFlag) => {
          const isLit = litFlag === 1;
          const c = document.createElement("canvas");
          c.width = Math.round(size * dpr);
          c.height = Math.round(size * dpr);
          const pctx = c.getContext("2d");
          if (pctx) {
            pctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            pctx.translate(half, half);
            const grad = pctx.createRadialGradient(-4, -4, 1.8, 0, 0, r);
            grad.addColorStop(0, "#ffffff");
            grad.addColorStop(0.28, isLit ? "#ffffff" : pal.hi);
            grad.addColorStop(0.75, pal.mid);
            grad.addColorStop(1, pal.lo);
            pctx.beginPath();
            pctx.arc(0, 0, r, 0, Math.PI * 2);
            pctx.fillStyle = grad;
            pctx.fill();
            pctx.strokeStyle = isLit ? "#ffffff" : (light ? "rgba(15, 23, 42, 0.25)" : "rgba(255, 255, 255, 0.42)");
            pctx.lineWidth = isLit ? 2.4 : 1.2;
            pctx.stroke();

            pctx.fillStyle = "#ffffff";
            pctx.textAlign = "center";
            pctx.textBaseline = "middle";
            if (kind === "prism") {
              pctx.font = '900 10px "JetBrains Mono", monospace';
              pctx.fillText("2×", 0, 0.5);
            } else if (kind === "nova") {
              pctx.font = "900 12px sans-serif";
              pctx.fillText("✦", 0, 0.5);
            } else if (kind === "core") {
              pctx.beginPath();
              pctx.arc(0, 0, 3.6, 0, Math.PI * 2);
              pctx.fillStyle = "rgba(255, 255, 255, 0.85)";
              pctx.fill();
            }
          }
          pegs[`${kind}_${litFlag}`] = c;
        });
      });

      const bgCanvas = document.createElement("canvas");
      bgCanvas.width = Math.round(PG_W * dpr);
      bgCanvas.height = Math.round(PG_H * dpr);
      const bctx = bgCanvas.getContext("2d");
      if (bctx) {
        bctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        const bg = bctx.createRadialGradient(PG_W / 2, 160, 40, PG_W / 2, PG_H / 2, 520);
        if (light) {
          bg.addColorStop(0, "#f7fbf8");
          bg.addColorStop(0.6, "#e6f0ea");
          bg.addColorStop(1, "#d4e4dc");
        } else {
          bg.addColorStop(0, "#142038");
          bg.addColorStop(0.55, "#0a1324");
          bg.addColorStop(1, "#050912");
        }
        bctx.fillStyle = bg;
        bctx.fillRect(0, 0, PG_W, PG_H);
        if (light) {
          bctx.strokeStyle = "rgba(20, 133, 93, 0.11)";
          bctx.lineWidth = 1.2;
          [150, 260, 360].forEach((rad) => {
            bctx.beginPath();
            bctx.arc(PG_W / 2, 340, rad, 0, Math.PI * 2);
            bctx.stroke();
          });
        }
        bctx.strokeStyle = light ? "rgba(154, 98, 8, 0.28)" : "rgba(240, 185, 91, 0.25)";
        bctx.lineWidth = 2;
        bctx.strokeRect(4, 4, PG_W - 8, PG_H - 8);
      }

      pgSpriteCache = { key, pegs, bg: bgCanvas };
      return pgSpriteCache;
    }

    function drawPegglePeg(ctx, peg, isLit, now, lite, pegSprites) {
      const r = PG_RPEG;
      const kind = peg.kind in { core: 1, star: 1, prism: 1, nova: 1 } ? peg.kind : "star";

      // Ambient pulse rings for Core, Prism & Nova
      if (!lite) {
        if (kind === "core" || isLit) {
          const p = 0.5 + 0.5 * Math.sin(now * 0.005 + peg.x * 0.03);
          ctx.beginPath();
          ctx.arc(peg.x, peg.y, r + (isLit ? 9 : 4 + p * 3.5), 0, Math.PI * 2);
          ctx.fillStyle = isLit ? "rgba(255, 255, 255, 0.45)" : "rgba(245, 158, 11, 0.45)";
          ctx.fill();
        } else if (kind === "nova") {
          const p = 0.5 + 0.5 * Math.sin(now * 0.006);
          ctx.beginPath();
          ctx.arc(peg.x, peg.y, r + 5 + p * 4, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(244, 63, 94, 0.5)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
        } else if (kind === "prism") {
          ctx.save();
          ctx.translate(peg.x, peg.y);
          ctx.rotate(now * 0.002);
          ctx.strokeStyle = "rgba(216, 180, 254, 0.72)";
          ctx.lineWidth = 1.5;
          ctx.strokeRect(-r + 1, -r + 1, (r - 1) * 2, (r - 1) * 2);
          ctx.restore();
        }
      }

      const sprite = pegSprites[`${kind}_${isLit ? 1 : 0}`] || pegSprites.star_0;
      ctx.drawImage(sprite, peg.x - 24, peg.y - 24, 48, 48);
    }

    function drawPeggleCanvas(now = performance.now()) {
      const canvas = document.getElementById("pgCanvas");
      const room = host.getRoom();
      if (!canvas || room?.game_type !== "peggle") return;
      const ctx = prepCanvas(canvas, PG_W, PG_H);
      if (!ctx) return;

      const g = room.game;
      const light = isLight();
      const lite = isLite();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const pack = getPgSpritePack(light, dpr);

      // Advance shot playback state machine
      let activeBall = null;
      let cannonAngle = pgAimAngle;
      let bucketPhase = Number(g?.bucket_phase ?? 0);
      let bucketT = 0;

      if (pgPlaybackActive && pgActiveEv) {
        const ev = pgActiveEv;
        bucketPhase = Number(ev.bucket_start_phase ?? bucketPhase);
        if (pgSubPhase === "telegraph") {
          const frac = clamp((now - pgPhaseStart) / 420, 0, 1);
          const ease = 1 - Math.pow(1 - frac, 3);
          cannonAngle = pgTelegraphFrom + (Number(ev.angle_deg) - pgTelegraphFrom) * ease;
          if (frac >= 1) {
            pgSubPhase = "flight";
            pgAimAngle = Number(ev.angle_deg);
            pgPhaseStart = now;
            host.SoundFX?.flip?.();
          }
        } else if (pgSubPhase === "flight") {
          cannonAngle = Number(ev.angle_deg);
          const totalFlight = Math.max(0.15, Number(ev.flight_time || 1.2));
          const speedScale = totalFlight > 3.6 ? (totalFlight / 3.6) : 1.0;
          pgFlightT = ((now - pgPhaseStart) / 1000) * speedScale;
          bucketT = Math.min(pgFlightT, totalFlight);
          activeBall = samplePegglePath(ev.ball_path, bucketT);

          // Trigger hit_events whose timestamp <= bucketT
          const hits = Array.isArray(ev.hit_events) ? ev.hit_events : [];
          while (pgHitApplied < hits.length && Number(hits[pgHitApplied].t || 0) <= bucketT) {
            const he = hits[pgHitApplied];
            pgHitApplied += 1;
            pgLitPegIds.add(he.peg_id);
            const colMap = { core: "#fbbf24", star: "#38bdf8", prism: "#c084fc", nova: "#f43f5e" };
            const col = colMap[he.kind] || "#5eead4";
            pgRipples.push({ x: he.x, y: he.y, maxR: 38, color: col, start: now });
            spawnPeggleParticles(he.x, he.y, col, 10);
            const tag = he.kind === "prism" ? `2× +${he.points}` : he.kind === "nova" ? `NOVA! +${he.points}` : `+${he.points}`;
            pgPopups.push({ x: he.x, y: he.y - 14, text: tag, color: col, start: now });
            playChimeStep(host, Number(he.combo || pgHitApplied), "harp");

            if (Array.isArray(he.nova_splash_ids) && he.nova_splash_ids.length) {
              pgRipples.push({ x: he.x, y: he.y, maxR: PG_NOVA_R, color: "#fb7185", start: now });
              he.nova_splash_ids.forEach((sid) => pgLitPegIds.add(sid));
            }
          }

          if (pgFlightT >= totalFlight) {
            // Clear struck pegs with dissolve sparkles!
            const cleared = new Set(ev.cleared_peg_ids || []);
            if (Array.isArray(pgDisplayPegs)) {
              pgDisplayPegs.forEach((p) => {
                if (cleared.has(p.id)) {
                  p.alive = false;
                  spawnPeggleParticles(p.x, p.y, p.kind === "core" ? "#fde047" : "#5eead4", 6);
                }
              });
            }
            if (ev.bucket_caught) {
              const bx = PG_BUCKET_CX + PG_BUCKET_AMP * Math.sin(PG_BUCKET_OMEGA * totalFlight + bucketPhase);
              spawnPeggleParticles(bx, PG_BUCKET_Y, "#fde047", 20);
              triggerPeggleBucketBanner(ev);
            }
            if (ev.fever_triggered) {
              triggerPeggleFeverBanner(ev);
            }
            const prevS = pgDisplayStats || {};
            const nextStats = { ...prevS, ...(ev.state_after || {}) };
            if (ev.actor === "human") {
              nextStats.human_max_combo = Math.max(Number(prevS.human_max_combo || 0), Number(ev.combo || 0));
              nextStats.human_bucket_catches = Number(prevS.human_bucket_catches || 0) + (ev.bucket_caught ? 1 : 0);
            } else {
              nextStats.bot_max_combo = Math.max(Number(prevS.bot_max_combo || 0), Number(ev.combo || 0));
              nextStats.bot_bucket_catches = Number(prevS.bot_bucket_catches || 0) + (ev.bucket_caught ? 1 : 0);
            }
            pgDisplayStats = nextStats;
            pgSubPhase = "dissolve";
            pgPhaseStart = now;
            pgLastRenderKey = "";
            renderPeggle(true);
          }
        } else if (pgSubPhase === "dissolve") {
          cannonAngle = Number(ev.angle_deg);
          bucketPhase = Number(ev.bucket_end_phase ?? bucketPhase);
          bucketT = 0;
          if (now - pgPhaseStart >= 360) {
            startNextPeggleEvent();
          }
        }
      }

      // Blit pre-rendered cosmic dome backdrop + side rails in 1 drawImage call
      ctx.drawImage(pack.bg, 0, 0, PG_W, PG_H);

      // Background twinkling cosmic stars (dark theme)
      if (!light) {
        for (let i = 0; i < COSMIC_STARS.length; i += 1) {
          const st = COSMIC_STARS[i];
          const tw = lite ? 0.5 : (0.3 + 0.7 * (0.5 + 0.5 * Math.sin(now * 0.0024 + st.phase)));
          ctx.fillStyle = st.tint;
          ctx.globalAlpha = tw * 0.65;
          ctx.beginPath();
          ctx.arc(st.u * PG_W, st.v * PG_H, st.r, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }

      // Pegs list (live, playback, or setup preview)
      const pegsToDraw = !g
        ? buildPeggleSetupPreview(pgSelectedBoard)
        : (pgPlaybackActive && pgDisplayPegs)
        ? pgDisplayPegs
        : (g.pegs || []);

      // Live parabolic aim preview (cached by angle + board state -> 0 checks/frame while idle!)
      const canAim = Boolean(
        !busy && room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !pgPlaybackActive,
      );
      if (canAim || pgSubPhase === "telegraph") {
        const previewCacheKey = `${cannonAngle.toFixed(2)}|${g ? `${g.action_seq}:${g.pegs_remaining}:${pgPlaybackActive ? pgActiveEv?.seq || 0 : 0}` : `setup:${pgSelectedBoard}`}`;
        const previewPts = computePegglePreview(cannonAngle, pegsToDraw, previewCacheKey);
        const isBotTele = pgSubPhase === "telegraph";
        ctx.save();
        for (let i = 1; i < previewPts.length; i += 1) {
          const pt = previewPts[i];
          const fade = 1 - i / (previewPts.length + 4);
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, pt.bounce ? 5 : 2.6, 0, Math.PI * 2);
          ctx.fillStyle = isBotTele
            ? `rgba(251, 191, 36, ${(fade * 0.85).toFixed(2)})`
            : `rgba(94, 234, 212, ${(fade * 0.88).toFixed(2)})`;
          ctx.fill();
          if (pt.bounce) {
            ctx.beginPath();
            ctx.arc(pt.x, pt.y, 10, 0, Math.PI * 2);
            ctx.strokeStyle = isBotTele ? "rgba(251, 191, 36, 0.65)" : "rgba(94, 234, 212, 0.65)";
            ctx.lineWidth = 1.6;
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      // Draw all alive rune pegs via pre-rendered sprites
      for (let i = 0; i < pegsToDraw.length; i += 1) {
        const peg = pegsToDraw[i];
        if (!peg.alive) continue;
        drawPegglePeg(ctx, peg, pgLitPegIds.has(peg.id), now, lite, pack.pegs);
      }

      // Shockwave ripples (peg hits & Nova 82px AoE)
      for (let i = pgRipples.length - 1; i >= 0; i -= 1) {
        const rp = pgRipples[i];
        const age = (now - rp.start) / 420;
        if (age >= 1) {
          pgRipples.splice(i, 1);
          continue;
        }
        ctx.save();
        ctx.globalAlpha = (1 - age) * 0.85;
        ctx.beginPath();
        ctx.arc(rp.x, rp.y, PG_RPEG + age * (rp.maxR - PG_RPEG), 0, Math.PI * 2);
        ctx.strokeStyle = rp.color;
        ctx.lineWidth = rp.maxR > 60 ? 3.5 : 2.2;
        ctx.stroke();
        ctx.restore();
      }

      // Oscillating Bottom Energy Bucket
      const bx = PG_BUCKET_CX + PG_BUCKET_AMP * Math.sin(PG_BUCKET_OMEGA * bucketT + bucketPhase);
      const bw = PG_BUCKET_W;
      ctx.save();
      const bGrad = ctx.createLinearGradient(bx - bw / 2, PG_BUCKET_Y - 8, bx + bw / 2, PG_BUCKET_Y + 14);
      bGrad.addColorStop(0, "#10b981");
      bGrad.addColorStop(0.5, "#fde047");
      bGrad.addColorStop(1, "#10b981");
      host.roundedRectPath(ctx, bx - bw / 2, PG_BUCKET_Y - 6, bw, 18, 9);
      ctx.fillStyle = bGrad;
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Subtle glowing collector mouth beam
      ctx.fillStyle = "rgba(253, 224, 71, 0.25)";
      ctx.fillRect(bx - bw / 2 + 8, PG_BUCKET_Y - 12, bw - 16, 6);
      ctx.fillStyle = "#082018";
      ctx.font = '800 10.5px "PingFang SC", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("能量桶 +500 · +1发", bx, PG_BUCKET_Y + 3.5);
      ctx.restore();

      // Top Rotating Arcane Crystal Cannon at (300, 44)
      ctx.save();
      ctx.translate(PG_LX, PG_LY);
      const cRad = (cannonAngle * Math.PI) / 180;
      ctx.rotate(-cRad); // 0° is +y (down), +angle tilts right (+x) -> clockwise is -cRad on +y axis!
      // Verify: point (0, L) rotated by theta in canvas (+x right, +y down):
      // x' = x cos(theta) - y sin(theta) = -L sin(theta). For x' = +L sin(angle), theta = -angle!
      host.roundedRectPath(ctx, -9, 0, 18, PG_BARREL + 6, 5);
      const barGrad = ctx.createLinearGradient(-9, 0, 9, 0);
      barGrad.addColorStop(0, "#1e3a4c");
      barGrad.addColorStop(0.5, "#94a3b8");
      barGrad.addColorStop(1, "#1e3a4c");
      ctx.fillStyle = barGrad;
      ctx.fill();
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Muzzle crystal tip
      ctx.beginPath();
      ctx.arc(0, PG_BARREL + 4, 5, 0, Math.PI * 2);
      ctx.fillStyle = pgActiveEv?.actor === "bot" ? "#fbbf24" : "#5eead4";
      ctx.fill();
      ctx.restore();

      // Cannon dome hub
      ctx.save();
      ctx.beginPath();
      ctx.arc(PG_LX, PG_LY, 22, 0, Math.PI * 2);
      const hub = ctx.createRadialGradient(PG_LX - 5, PG_LY - 5, 3, PG_LX, PG_LY, 22);
      hub.addColorStop(0, "#fef08a");
      hub.addColorStop(0.48, "#0f8a5f");
      hub.addColorStop(1, "#062c22");
      ctx.fillStyle = hub;
      ctx.fill();
      ctx.strokeStyle = "#f0b95b";
      ctx.lineWidth = 2.2;
      ctx.stroke();
      ctx.restore();

      // Active Flying Comet Ball & Luminous Ribbon Trail
      if (activeBall && pgActiveEv) {
        const isBotBall = pgActiveEv.actor === "bot";
        const trailPts = [];
        for (let k = 12; k >= 0; k -= 1) {
          const st = Math.max(0, bucketT - k * 0.014);
          trailPts.push(samplePegglePath(pgActiveEv.ball_path, st));
        }
        for (let i = 1; i < trailPts.length; i += 1) {
          const frac = i / trailPts.length;
          ctx.beginPath();
          ctx.moveTo(trailPts[i - 1].x, trailPts[i - 1].y);
          ctx.lineTo(trailPts[i].x, trailPts[i].y);
          ctx.strokeStyle = isBotBall
            ? `rgba(251, 191, 36, ${(frac * 0.78).toFixed(2)})`
            : `rgba(94, 234, 212, ${(frac * 0.82).toFixed(2)})`;
          ctx.lineWidth = frac * 11;
          ctx.lineCap = "round";
          ctx.stroke();
        }
        const bGrad2 = ctx.createRadialGradient(activeBall.x - 2.5, activeBall.y - 2.5, 1.5, activeBall.x, activeBall.y, PG_RBALL);
        bGrad2.addColorStop(0, "#ffffff");
        bGrad2.addColorStop(0.45, isBotBall ? "#fde047" : "#a7f3d0");
        bGrad2.addColorStop(1, isBotBall ? "#d97706" : "#059669");
        ctx.beginPath();
        ctx.arc(activeBall.x, activeBall.y, PG_RBALL, 0, Math.PI * 2);
        ctx.fillStyle = bGrad2;
        ctx.fill();
      }

      // Sparkle particles
      for (let i = pgParticles.length - 1; i >= 0; i -= 1) {
        const p = pgParticles[i];
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.08;
        p.life -= 0.032;
        if (p.life <= 0) {
          pgParticles.splice(i, 1);
          continue;
        }
        ctx.save();
        ctx.globalAlpha = clamp(p.life, 0, 1);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // Floating score popups on Canvas
      for (let i = pgPopups.length - 1; i >= 0; i -= 1) {
        const pop = pgPopups[i];
        const age = (now - pop.start) / 760;
        if (age >= 1) {
          pgPopups.splice(i, 1);
          continue;
        }
        ctx.save();
        ctx.globalAlpha = 1 - age;
        ctx.font = '900 15px "JetBrains Mono", "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.strokeStyle = "rgba(0, 0, 0, 0.72)";
        ctx.lineWidth = 3;
        ctx.strokeText(pop.text, pop.x, pop.y - age * 28);
        ctx.fillStyle = pop.color;
        ctx.fillText(pop.text, pop.x, pop.y - age * 28);
        ctx.restore();
      }
    }

    function setPeggleAngle(nextAngle) {
      const clamped = Math.round(clamp(nextAngle, PG_MIN_ANG, PG_MAX_ANG) * 10) / 10;
      pgAimAngle = Object.is(clamped, -0) ? 0 : clamped;
      const readout = document.getElementById("pgAngleReadout");
      if (readout) readout.textContent = `${pgAimAngle > 0 ? "+" : ""}${pgAimAngle.toFixed(1)}°`;
      const slider = document.getElementById("pgAngleSlider");
      if (slider && document.activeElement !== slider) {
        slider.value = pgAimAngle.toFixed(1);
      }
      if (!rafId) drawPeggleCanvas(performance.now());
    }

    function aimPeggleAtEvent(event, { fineDrag = false } = {}) {
      const canvas = document.getElementById("pgCanvas");
      const room = host.getRoom();
      const g = room?.game;
      if (!canvas || !g || busy || pgPlaybackActive) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      const pt = canvasPoint(canvas, event, PG_W, PG_H);
      if (!pt) return;
      if (fineDrag && pgLastDragPt) {
        const prevDeg = (Math.atan2(pgLastDragPt.x - PG_LX, Math.max(18, pgLastDragPt.y - PG_LY)) * 180) / Math.PI;
        const currDeg = (Math.atan2(pt.x - PG_LX, Math.max(18, pt.y - PG_LY)) * 180) / Math.PI;
        pgLastDragPt = pt;
        setPeggleAngle(pgAimAngle + (currDeg - prevDeg) * 0.25);
        return;
      }
      pgLastDragPt = pt;
      const dx = pt.x - PG_LX;
      const dy = Math.max(18, pt.y - PG_LY);
      const deg = (Math.atan2(dx, dy) * 180) / Math.PI;
      setPeggleAngle(deg);
    }

    function firePeggle() {
      const room = host.getRoom();
      const g = room?.game;
      if (!g || busy || pgPlaybackActive) return;
      if (!room.is_player || room.status !== "active" || g.finished || g.turn !== "human") return;
      sendAction("peggle/action", {
        action: "fire",
        angle_deg: pgAimAngle,
      });
    }

    function renderPeggle(fromPlayback = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "peggle") return;
      const g = room.game;
      const bName = botName();
      document.getElementById("pgBotName").textContent = `${bName} 星辉得分`;

      if (!fromPlayback && g) enqueuePeggleEvents(room, g);

      const selector = document.getElementById("pgBoardSelector");
      if (selector) {
        selector.hidden = Boolean(g);
        selector.querySelectorAll("[data-pg-board]").forEach((btn) => {
          btn.classList.toggle("is-active", btn.dataset.pgBoard === pgSelectedBoard);
        });
      }

      if (!g) {
        document.getElementById("pgBoardPill").textContent = PG_BOARD_LABELS[pgSelectedBoard] || "随机星图";
        document.getElementById("pgCoresPill").textContent = "星核 18 / 18";
        document.getElementById("pgFeverPill").textContent = "倍率 1×";
        document.getElementById("pgHumanScore").textContent = "0";
        document.getElementById("pgBotScore").textContent = "0";
        document.getElementById("pgHumanShots").textContent = "余弹 10";
        document.getElementById("pgBotShots").textContent = "余弹 10";
        document.getElementById("pgHumanMeta").textContent = "最高连击 0 · 能量桶接球 0";
        document.getElementById("pgBotMeta").textContent = "最高连击 0 · 能量桶接球 0";
        document.getElementById("pgFireBtn").disabled = true;
        document.getElementById("pgResignBtn").disabled = true;
        ["pgAngleM5", "pgAngleM1", "pgAngleM02", "pgAngleP02", "pgAngleP1", "pgAngleP5", "pgAngleSlider"].forEach((id) => {
          const el = document.getElementById(id);
          if (el) el.disabled = true;
        });
        document.getElementById("pgAngleReadout").textContent = `${pgAimAngle > 0 ? "+" : ""}${pgAimAngle.toFixed(1)}°`;
        const slider = document.getElementById("pgAngleSlider");
        if (slider) slider.value = pgAimAngle.toFixed(1);
        renderHistoryPills(document.getElementById("pgHistory"), [], "可选定心仪星图后点击右侧开局！");
        if (!rafId) drawPeggleCanvas(performance.now());
        ensureRaf();
        return;
      }

      const view = (pgPlaybackActive && pgDisplayStats) ? pgDisplayStats : g;
      const canAct = Boolean(
        !busy && room.is_player && room.status === "active" && !g.finished && g.turn === "human" && !pgPlaybackActive,
      );

      // Scalar-only render diff key (never JSON.stringify full pegs / ball_path on 1s poll!)
      const key = [
        g.action_seq,
        g.board_id,
        view.human_score ?? 0,
        view.bot_score ?? 0,
        view.human_shots ?? 0,
        view.bot_shots ?? 0,
        view.human_max_combo ?? 0,
        view.bot_max_combo ?? 0,
        view.human_bucket_catches ?? 0,
        view.bot_bucket_catches ?? 0,
        view.human_bucket_refunds ?? 0,
        view.bot_bucket_refunds ?? 0,
        view.cores_remaining ?? 0,
        view.fever_multiplier ?? 1,
        view.turn || "",
        view.finished ? 1 : 0,
        pgPlaybackActive ? 1 : 0,
        pgActiveEv?.seq || 0,
        pgSubPhase,
        (g.history || []).length,
        busy ? 1 : 0,
        room.is_player ? 1 : 0,
        room.status,
      ].join("|");
      if (key !== pgLastRenderKey) {
        pgLastRenderKey = key;
        document.getElementById("pgBoardPill").textContent = g.board_name || PG_BOARD_LABELS[g.board_id] || "星穹圣殿";
        document.getElementById("pgCoresPill").textContent = `星核 ${view.cores_remaining ?? 0} / ${g.total_cores ?? 18}`;
        const mult = Number(view.fever_multiplier ?? 1);
        const feverPill = document.getElementById("pgFeverPill");
        feverPill.textContent = `倍率 ${mult}×`;
        feverPill.className = `v9-chip-pill ${mult >= 3 ? "is-danger" : mult >= 2 ? "is-gold" : "is-jade"}`;

        document.getElementById("pgHumanScore").textContent = String(view.human_score ?? 0);
        document.getElementById("pgBotScore").textContent = String(view.bot_score ?? 0);
        document.getElementById("pgHumanShots").textContent = `余弹 ${view.human_shots ?? 0}`;
        document.getElementById("pgBotShots").textContent = `余弹 ${view.bot_shots ?? 0}`;
        document.getElementById("pgHumanMeta").textContent = `最高连击 ${view.human_max_combo ?? 0} · 接球 ${view.human_bucket_catches ?? 0}（回充 ${view.human_bucket_refunds ?? 0}/3）`;
        document.getElementById("pgBotMeta").textContent = `最高连击 ${view.bot_max_combo ?? 0} · 接球 ${view.bot_bucket_catches ?? 0}（回充 ${view.bot_bucket_refunds ?? 0}/3）`;

        const humanCardActive = pgPlaybackActive
          ? pgActiveEv?.actor === "human"
          : (!view.finished && view.turn === "human");
        const botCardActive = pgPlaybackActive
          ? pgActiveEv?.actor === "bot"
          : (!view.finished && view.turn === "bot");
        document.getElementById("pgHumanCard")?.classList.toggle("is-active-turn", humanCardActive);
        document.getElementById("pgBotCard")?.classList.toggle("is-active-turn", botCardActive);

        document.getElementById("pgFireBtn").disabled = !canAct;
        document.getElementById("pgResignBtn").disabled = !canAct;
        ["pgAngleM5", "pgAngleM1", "pgAngleM02", "pgAngleP02", "pgAngleP1", "pgAngleP5", "pgAngleSlider"].forEach((id) => {
          const el = document.getElementById(id);
          if (el) el.disabled = !canAct;
        });
        document.getElementById("pgAngleReadout").textContent = `${pgAimAngle > 0 ? "+" : ""}${pgAimAngle.toFixed(1)}°`;
        const slider = document.getElementById("pgAngleSlider");
        if (slider && document.activeElement !== slider) {
          slider.value = pgAimAngle.toFixed(1);
        }

        const visiblePgHist = (g.history || []).filter((ev) => {
          if (!pgPlaybackActive || !pgActiveEv) return true;
          const evSeq = Number(ev?.seq || 0);
          const actSeq = Number(pgActiveEv.seq || 0);
          return pgSubPhase === "dissolve" ? evSeq <= actSeq : evSeq < actSeq;
        });
        const histLines = visiblePgHist.map((ev) => {
          const who = ev.actor === "human" ? "你" : bName;
          if (ev.action === "resign") return `${who}选择认输`;
          const extra = [
            ev.bucket_caught ? "能量桶接球!" : "",
            ev.fever_triggered ? "★狂热" : "",
          ].filter(Boolean).join(" ");
          return `${who} ${Number(ev.angle_deg || 0).toFixed(1)}° → ${ev.combo || 0}连击 +${ev.shot_score || 0}分${extra ? ` (${extra})` : ""}`;
        });
        renderHistoryPills(document.getElementById("pgHistory"), histLines, "拖动或点选画布瞄准抛物线，发射你的第一颗星辉弹珠！");
      }

      if (!fromPlayback) {
        if (!rafId) drawPeggleCanvas(performance.now());
        ensureRaf();
      }
    }

    /* ======================================================================
       Event Wiring (Strict CSP · Zero inline handlers)
       ====================================================================== */
    function bindEvents() {
      // Laser Chess
      const lcCanvas = document.getElementById("lcCanvas");
      lcCanvas?.addEventListener("click", handleLaserClick);
      lcCanvas?.addEventListener("pointermove", (ev) => {
        const pt = canvasPoint(lcCanvas, ev, LC_W, LC_H);
        if (!pt) return;
        const c = Math.floor((pt.x - LC_PAD) / LC_CELL);
        const r = Math.floor((pt.y - LC_PAD) / LC_CELL);
        const next = (r >= 0 && r < 8 && c >= 0 && c < 10) ? { r, c } : null;
        if ((next?.r !== lcHover?.r) || (next?.c !== lcHover?.c)) {
          lcHover = next;
          drawLaserChessCanvas(performance.now());
        }
      });
      lcCanvas?.addEventListener("pointerleave", () => {
        lcHover = null;
        drawLaserChessCanvas(performance.now());
      });
      document.getElementById("lcRotateCcwBtn")?.addEventListener("click", () => lcCommitRotate("rotate_ccw"));
      document.getElementById("lcRotateCwBtn")?.addEventListener("click", () => lcCommitRotate("rotate_cw"));
      document.getElementById("lcResignBtn")?.addEventListener("click", () => sendAction("laser_chess/action", { action: "resign" }));

      // Azul
      document.getElementById("azCancelPickBtn")?.addEventListener("click", () => {
        azSelection = null;
        azLastRenderKey = "";
        renderAzul();
      });
      document.getElementById("azHumanFloorBtn")?.addEventListener("click", () => commitAzulDraft(-1));
      document.querySelectorAll("[data-az-board-tab]").forEach((btn) => {
        btn.addEventListener("click", () => {
          azMobileTab = btn.dataset.azBoardTab === "bot" ? "bot" : "human";
          azLastRenderKey = "";
          renderAzul();
        });
      });
      document.getElementById("azResignBtn")?.addEventListener("click", () => sendAction("azul/action", { action: "resign" }));

      // Chain Reaction
      const crCanvas = document.getElementById("crCanvas");
      crCanvas?.addEventListener("click", handleCrClick);
      crCanvas?.addEventListener("pointermove", (ev) => {
        const pt = canvasPoint(crCanvas, ev, CR_W, CR_H);
        if (!pt) return;
        const c = Math.floor((pt.x - CR_PAD) / CR_CELL);
        const r = Math.floor((pt.y - CR_PAD) / CR_CELL);
        const next = (r >= 0 && r < 6 && c >= 0 && c < 9) ? { r, c } : null;
        if ((next?.r !== crHover?.r) || (next?.c !== crHover?.c)) {
          crHover = next;
          if (!rafId) drawChainReactionCanvas(performance.now());
        }
      });
      crCanvas?.addEventListener("pointerleave", () => {
        crHover = null;
        if (!rafId) drawChainReactionCanvas(performance.now());
      });
      document.getElementById("crResignBtn")?.addEventListener("click", () => sendAction("chain_reaction/action", { action: "resign" }));

      // Tsuro
      const tsCanvas = document.getElementById("tsCanvas");
      tsCanvas?.addEventListener("click", handleTsuroCanvasClick);
      tsCanvas?.addEventListener("contextmenu", (ev) => {
        if (host.getRoom()?.game_type !== "tsuro") return;
        ev.preventDefault();
        tsRotation = (tsRotation + 1) % 4;
        host.SoundFX?.flip?.();
        tsLastRenderKey = "";
        renderTsuro();
      });
      document.getElementById("tsRotateBtn")?.addEventListener("click", () => {
        tsRotation = (tsRotation + 1) % 4;
        host.SoundFX?.flip?.();
        tsLastRenderKey = "";
        renderTsuro();
      });
      document.getElementById("tsPlaceBtn")?.addEventListener("click", commitTsuroPlace);
      document.getElementById("tsResignBtn")?.addEventListener("click", () => sendAction("tsuro/action", { action: "resign" }));

      // Peggle
      document.querySelectorAll("[data-pg-board]").forEach((btn) => {
        btn.addEventListener("click", () => {
          pgSelectedBoard = btn.dataset.pgBoard || "";
          pgPreviewCache = { key: "", pts: [] };
          host.SoundFX?.chime?.();
          pgLastRenderKey = "";
          renderPeggle();
        });
      });
      const pgCanvas = document.getElementById("pgCanvas");
      pgCanvas?.addEventListener("pointerdown", (ev) => {
        pgDragging = true;
        pgLastDragPt = null;
        pgCanvas.setPointerCapture?.(ev.pointerId);
        aimPeggleAtEvent(ev, { fineDrag: false });
      });
      pgCanvas?.addEventListener("pointermove", (ev) => {
        if (pgDragging) aimPeggleAtEvent(ev, { fineDrag: Boolean(ev.shiftKey) });
      });
      pgCanvas?.addEventListener("pointerup", () => {
        pgDragging = false;
        pgLastDragPt = null;
      });
      pgCanvas?.addEventListener("pointercancel", () => {
        pgDragging = false;
        pgLastDragPt = null;
      });
      pgCanvas?.addEventListener("wheel", (ev) => {
        const fireBtn = document.getElementById("pgFireBtn");
        if (!fireBtn || fireBtn.disabled) return;
        ev.preventDefault();
        const dir = ev.deltaY > 0 ? 1 : -1;
        const step = ev.shiftKey ? 0.1 : 0.2;
        setPeggleAngle(pgAimAngle + dir * step);
      }, { passive: false });
      document.getElementById("pgAngleSlider")?.addEventListener("input", (ev) => {
        const fireBtn = document.getElementById("pgFireBtn");
        if (!fireBtn || fireBtn.disabled) return;
        setPeggleAngle(Number(ev.target.value));
      });
      document.getElementById("pgAngleM5")?.addEventListener("click", () => setPeggleAngle(pgAimAngle - 5));
      document.getElementById("pgAngleM1")?.addEventListener("click", () => setPeggleAngle(pgAimAngle - 1));
      document.getElementById("pgAngleM02")?.addEventListener("click", () => setPeggleAngle(pgAimAngle - 0.2));
      document.getElementById("pgAngleP02")?.addEventListener("click", () => setPeggleAngle(pgAimAngle + 0.2));
      document.getElementById("pgAngleP1")?.addEventListener("click", () => setPeggleAngle(pgAimAngle + 1));
      document.getElementById("pgAngleP5")?.addEventListener("click", () => setPeggleAngle(pgAimAngle + 5));
      document.getElementById("pgFireBtn")?.addEventListener("click", firePeggle);
      document.getElementById("pgResignBtn")?.addEventListener("click", () => sendAction("peggle/action", { action: "resign" }));

      // Keyboard shortcuts (guarded so typing in chat inputs is never intercepted!)
      window.addEventListener("keydown", (ev) => {
        const tag = (document.activeElement?.tagName || "").toLowerCase();
        if (tag === "input" || tag === "textarea" || tag === "select") return;
        const type = host.getRoom()?.game_type;
        if (type === "laser_chess") {
          if (ev.key === "q" || ev.key === "Q") {
            ev.preventDefault();
            lcCommitRotate("rotate_ccw");
          } else if (ev.key === "e" || ev.key === "E") {
            ev.preventDefault();
            lcCommitRotate("rotate_cw");
          }
        } else if (type === "azul" && ev.key === "Escape" && azSelection) {
          azSelection = null;
          azLastRenderKey = "";
          renderAzul();
        } else if (type === "tsuro" && (ev.key === "r" || ev.key === "R")) {
          const btn = document.getElementById("tsRotateBtn");
          if (btn && !btn.disabled) {
            ev.preventDefault();
            tsRotation = (tsRotation + 1) % 4;
            host.SoundFX?.flip?.();
            tsLastRenderKey = "";
            renderTsuro();
          }
        } else if (type === "peggle") {
          const fireBtn = document.getElementById("pgFireBtn");
          if (!fireBtn || fireBtn.disabled) return;
          if (ev.key === "ArrowLeft") {
            ev.preventDefault();
            const step = ev.shiftKey ? 0.1 : ev.altKey ? 5 : 0.5;
            setPeggleAngle(pgAimAngle - step);
          } else if (ev.key === "ArrowRight") {
            ev.preventDefault();
            const step = ev.shiftKey ? 0.1 : ev.altKey ? 5 : 0.5;
            setPeggleAngle(pgAimAngle + step);
          } else if (ev.key === "q" || ev.key === "Q") {
            ev.preventDefault();
            setPeggleAngle(pgAimAngle - 5);
          } else if (ev.key === "e" || ev.key === "E") {
            ev.preventDefault();
            setPeggleAngle(pgAimAngle + 5);
          } else if (ev.key === " ") {
            ev.preventDefault();
            firePeggle();
          }
        }
      });
    }

    bindEvents();

    return {
      resetTransient,
      stopAllEffects,
      redrawActiveCanvas,
      isPlaybackRunning,
      getStartPayload,
      renderLaserChess,
      renderAzul,
      renderChainReaction,
      renderTsuro,
      renderPeggle,
    };
  }

  window.GameCompanionV9 = {
    createModule,
    create: createModule,
  };
})();
