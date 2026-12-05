(() => {
  "use strict";

  /* ==========================================================================
     Starlight Observatory v0.13.0 — UI Module A (6 Classic & Table Games)
     1. chess     (国际象棋)
     2. go        (迷你围棋)
     3. hive      (昆虫棋)
     4. game_2048 (星穹2048)
     5. doudizhu  (斗地主)
     6. mahjong   (星穹麻将)
     Strict CSP: Pure createElement/textContent DOM, zero inline CSS, zero external URLs
     ========================================================================== */

  const V13_A_GAMES = ["chess", "go", "hive", "game_2048", "doudizhu", "mahjong"];

  const CHESS_UNICODE = {
    wK: "♔", wQ: "♕", wR: "♖", wB: "♗", wN: "♘", wP: "♙",
    bK: "♚", bQ: "♛", bR: "♜", bB: "♝", bN: "♞", bP: "♟",
  };
  const CHESS_VALUES = { P: 1, N: 3, B: 3, R: 5, Q: 9, K: 0 };
  const CHESS_FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];

  const GO_COL_LABELS = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "M", "N"];

  const HIVE_ORDER = ["queen", "beetle", "spider", "grasshopper", "ant"];
  const HIVE_META = {
    queen: {
      name: "蜂后",
      glyph: "♛",
      accent: "#f5b942",
      hint: "每次沿蜂巢边缘滑动 1 格；须在前 4 回合内落下，被 6 格围满即落败。",
    },
    beetle: {
      name: "甲虫",
      glyph: "❖",
      accent: "#a78bfa",
      hint: "每次移动 1 格，可爬上任意棋子顶部压制并改变该格归属。",
    },
    spider: {
      name: "蜘蛛",
      glyph: "✶",
      accent: "#f0855b",
      hint: "每次沿蜂巢外缘精准滑行 3 格，不可回头或脱离整体。",
    },
    grasshopper: {
      name: "蚂蚱",
      glyph: "➤",
      accent: "#34d399",
      hint: "沿任意直线跨越至少 1 枚棋子，直落于连续棋子后的首个空位。",
    },
    ant: {
      name: "蚂蚁",
      glyph: "✦",
      accent: "#60a5fa",
      hint: "可沿蜂巢外缘滑行任意距离，极擅机动合围敌方蜂后。",
    },
  };
  const HIVE_DIRS = [
    [1, 0],
    [1, -1],
    [0, -1],
    [-1, 0],
    [-1, 1],
    [0, 1],
  ];

  const DDZ_SUIT_SYMBOL = { S: "♠", H: "♥", C: "♣", D: "♦", J: "★" };
  const DDZ_RANK_TEXT = {
    3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8", 9: "9", 10: "10",
    11: "J", 12: "Q", 13: "K", 14: "A", 15: "2", 16: "小王", 17: "大王",
  };

  const MJ_NUM_ZH = {
    "1": "一", "2": "二", "3": "三", "4": "四", "5": "五",
    "6": "六", "7": "七", "8": "八", "9": "九",
  };
  const MJ_SUIT_ZH = { m: "萬", p: "筒", s: "条" };
  const MJ_HONOR_ZH = {
    E: "東", S: "南", W: "西", N: "北", Z: "中", F: "發", B: "白",
  };

  /* ---------------- Pure Utilities ---------------- */

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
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

  function roundRect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function renderEvents(listEl, events, emptyText) {
    if (!listEl) return;
    listEl.replaceChildren();
    const list = Array.isArray(events) ? events.slice(-8).reverse() : [];
    if (!list.length) {
      listEl.appendChild(el("div", "v13a-history-empty", emptyText));
      return;
    }
    list.forEach((ev) => {
      const txt = typeof ev === "string" ? ev : (ev?.text || "");
      if (!txt) return;
      listEl.appendChild(el("div", "v13a-history-item", txt));
    });
  }

  function normalizeChessPiece(cell) {
    if (!cell) return null;
    if (typeof cell === "object") {
      const c = String(cell.color || "").toLowerCase();
      const t = String(cell.type || "").toUpperCase();
      if ((c === "w" || c === "b") && CHESS_VALUES[t] !== undefined) {
        return { color: c, type: t };
      }
      return null;
    }
    const s = String(cell).trim();
    if (!s || s === ".") return null;
    if (s.length === 2 && (s[0] === "w" || s[0] === "b")) {
      const t = s[1].toUpperCase();
      return CHESS_VALUES[t] !== undefined ? { color: s[0], type: t } : null;
    }
    if (s.length === 1) {
      const upper = s.toUpperCase();
      if (CHESS_VALUES[upper] !== undefined) {
        return { color: s === upper ? "w" : "b", type: upper };
      }
    }
    return null;
  }

  function normalizeCapturedType(entry) {
    if (!entry) return "";
    if (typeof entry === "object") return String(entry.type || "").toUpperCase();
    const s = String(entry).trim();
    if (!s) return "";
    if (s.length === 2 && (s[0] === "w" || s[0] === "b")) return s[1].toUpperCase();
    return s[0].toUpperCase();
  }

  function parseMahjongTile(tileOrCode) {
    if (!tileOrCode) return { id: "", code: "", suit: "z", top: "?", bot: "", label: "?" };
    const isObj = typeof tileOrCode === "object";
    const code = String(isObj ? (tileOrCode.code || "") : tileOrCode).trim();
    const id = String(isObj ? (tileOrCode.id || code) : code);
    const label = String(isObj ? (tileOrCode.label || code) : code);
    if (code.length === 2 && MJ_SUIT_ZH[code[1]]) {
      return {
        id,
        code,
        suit: code[1],
        top: MJ_NUM_ZH[code[0]] || code[0],
        bot: MJ_SUIT_ZH[code[1]],
        label: label || `${MJ_NUM_ZH[code[0]] || code[0]}${MJ_SUIT_ZH[code[1]]}`,
      };
    }
    const upper = code.toUpperCase();
    if (MJ_HONOR_ZH[upper]) {
      return {
        id,
        code: upper,
        suit: "z",
        top: MJ_HONOR_ZH[upper],
        bot: "",
        label: label || MJ_HONOR_ZH[upper],
      };
    }
    return {
      id,
      code,
      suit: isObj && tileOrCode.suit ? String(tileOrCode.suit) : "z",
      top: label.slice(0, 1) || code || "?",
      bot: label.slice(1, 2) || "",
      label,
    };
  }

  function createMahjongTileEl(tileOrCode, opts = {}) {
    const info = parseMahjongTile(tileOrCode);
    const tag = opts.clickable ? "button" : "div";
    const node = el(tag, "v13a-mj-tile");
    if (opts.clickable) node.type = "button";
    node.dataset.suit = info.suit;
    node.dataset.code = info.code;
    if (info.id) node.dataset.tileId = info.id;
    node.title = info.label;
    if (opts.mini) node.classList.add("is-mini");
    if (opts.clickable) node.classList.add("is-clickable");
    if (opts.selected) node.classList.add("is-selected");
    if (opts.drawn) node.classList.add("is-drawn");
    if (opts.latest) node.classList.add("is-latest");
    if (opts.riichiCand) node.classList.add("is-riichi-cand");
    node.appendChild(el("span", "v13a-mj-tile-top", info.top));
    if (info.bot) {
      node.appendChild(el("span", "v13a-mj-tile-bot", info.bot));
    }
    return node;
  }

  function createDdzCardEl(card, opts = {}) {
    const tag = opts.interactive ? "button" : "div";
    const cls = opts.interactive ? "v13a-card v13a-ddz-hand-card" : "v13a-card";
    const node = el(tag, cls);
    if (opts.interactive) node.type = "button";
    if (opts.mini) node.classList.add("is-mini");
    if (opts.selected) node.classList.add("is-selected");

    if (opts.back || !card) {
      node.classList.add("is-back");
      node.textContent = "✦";
      return node;
    }

    const rank = Number(card.rank || 0);
    const suit = String(card.suit || "").toUpperCase();
    const isBigJoker = rank === 17 || String(card.label || "").includes("大王");
    const isSmallJoker = rank === 16 || String(card.label || "").includes("小王");

    if (card.id) node.dataset.cardId = String(card.id);
    if (isBigJoker) {
      node.classList.add("is-joker-big");
      node.append(el("span", "v13a-card-rank", "大"), el("span", "v13a-card-suit", "王"));
      node.title = "大王";
    } else if (isSmallJoker) {
      node.classList.add("is-joker-small");
      node.append(el("span", "v13a-card-rank", "小"), el("span", "v13a-card-suit", "王"));
      node.title = "小王";
    } else {
      if (suit === "H" || suit === "D") node.classList.add("is-red");
      const rTxt = DDZ_RANK_TEXT[rank] || String(card.label || "").replace(/[♠♥♣♦]/g, "") || "?";
      const sTxt = DDZ_SUIT_SYMBOL[suit] || (String(card.label || "").match(/[♠♥♣♦]/)?.[0] || "✦");
      node.append(el("span", "v13a-card-rank", rTxt), el("span", "v13a-card-suit", sTxt));
      node.title = card.label || `${sTxt}${rTxt}`;
    }
    return node;
  }

  /* ---------------- Hive Axial Hex Helpers ---------------- */

  function hexToUnit(q, r) {
    return {
      ux: Math.sqrt(3) * (q + r / 2),
      uy: 1.5 * r,
    };
  }

  function cubeRound(qf, rf) {
    const sf = -qf - rf;
    let rq = Math.round(qf);
    let rr = Math.round(rf);
    const rs = Math.round(sf);
    const dq = Math.abs(rq - qf);
    const dr = Math.abs(rr - rf);
    const ds = Math.abs(rs - sf);
    if (dq > dr && dq > ds) rq = -rr - rs;
    else if (dr > ds) rr = -rq - rs;
    return [rq, rr];
  }

  function hexPath(ctx, cx, cy, radius) {
    ctx.beginPath();
    for (let i = 0; i < 6; i += 1) {
      const ang = (Math.PI / 180) * (60 * i - 30);
      const px = cx + radius * Math.cos(ang);
      const py = cy + radius * Math.sin(ang);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
  }

  function drawInsectGlyph(ctx, type, cx, cy, r, accent, ink) {
    ctx.save();
    ctx.translate(cx, cy - r * 0.08);
    ctx.strokeStyle = accent;
    ctx.fillStyle = accent;
    ctx.lineWidth = Math.max(1.4, r * 0.075);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    const s = r * 0.36;

    if (type === "queen") {
      // Royal bee crown + wings
      ctx.beginPath();
      ctx.moveTo(-s * 0.9, s * 0.45);
      ctx.lineTo(-s * 1.0, -s * 0.45);
      ctx.lineTo(-s * 0.4, 0);
      ctx.lineTo(0, -s * 0.72);
      ctx.lineTo(s * 0.4, 0);
      ctx.lineTo(s * 1.0, -s * 0.45);
      ctx.lineTo(s * 0.9, s * 0.45);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = ink;
      ctx.lineWidth = Math.max(1, r * 0.04);
      ctx.stroke();
    } else if (type === "beetle") {
      // Armored split carapace dome
      ctx.beginPath();
      ctx.ellipse(0, s * 0.12, s * 0.68, s * 0.74, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = ink;
      ctx.beginPath();
      ctx.moveTo(0, -s * 0.25);
      ctx.lineTo(0, s * 0.85);
      ctx.moveTo(-s * 0.62, -s * 0.12);
      ctx.lineTo(s * 0.62, -s * 0.12);
      ctx.stroke();
      ctx.strokeStyle = accent;
      ctx.beginPath();
      ctx.moveTo(-s * 0.28, -s * 0.56);
      ctx.lineTo(-s * 0.52, -s * 0.95);
      ctx.moveTo(s * 0.28, -s * 0.56);
      ctx.lineTo(s * 0.52, -s * 0.95);
      ctx.stroke();
    } else if (type === "spider") {
      // Arachnid body + 8 legs
      ctx.beginPath();
      ctx.arc(0, s * 0.24, s * 0.44, 0, Math.PI * 2);
      ctx.arc(0, -s * 0.34, s * 0.27, 0, Math.PI * 2);
      ctx.fill();
      const legAngles = [-0.65, -0.22, 0.22, 0.65];
      legAngles.forEach((a) => {
        ctx.beginPath();
        ctx.moveTo(-s * 0.25, a * s * 0.5);
        ctx.lineTo(-s * 0.95, a * s * 1.05 - s * 0.1);
        ctx.lineTo(-s * 1.15, a * s * 1.35 + s * 0.15);
        ctx.moveTo(s * 0.25, a * s * 0.5);
        ctx.lineTo(s * 0.95, a * s * 1.05 - s * 0.1);
        ctx.lineTo(s * 1.15, a * s * 1.35 + s * 0.15);
        ctx.stroke();
      });
    } else if (type === "grasshopper") {
      // Sleek springing locust silhouette
      ctx.beginPath();
      ctx.ellipse(0, 0, s * 0.34, s * 0.86, 0, 0, Math.PI * 2);
      ctx.fill();
      // Folded spring hind legs
      ctx.beginPath();
      ctx.moveTo(-s * 0.28, s * 0.12);
      ctx.lineTo(-s * 0.98, -s * 0.36);
      ctx.lineTo(-s * 0.65, s * 0.78);
      ctx.moveTo(s * 0.28, s * 0.12);
      ctx.lineTo(s * 0.98, -s * 0.36);
      ctx.lineTo(s * 0.65, s * 0.78);
      ctx.stroke();
      // Antennae
      ctx.beginPath();
      ctx.moveTo(-s * 0.14, -s * 0.8);
      ctx.lineTo(-s * 0.42, -s * 1.15);
      ctx.moveTo(s * 0.14, -s * 0.8);
      ctx.lineTo(s * 0.42, -s * 1.15);
      ctx.stroke();
    } else {
      // Soldier ant: 3 body segments + 6 legs + antennae
      ctx.beginPath();
      ctx.arc(0, -s * 0.62, s * 0.26, 0, Math.PI * 2);
      ctx.arc(0, -s * 0.08, s * 0.24, 0, Math.PI * 2);
      ctx.ellipse(0, s * 0.56, s * 0.35, s * 0.44, 0, 0, Math.PI * 2);
      ctx.fill();
      [-0.4, 0, 0.42].forEach((oy) => {
        ctx.beginPath();
        ctx.moveTo(-s * 0.22, oy * s);
        ctx.lineTo(-s * 0.95, oy * s * 1.35);
        ctx.moveTo(s * 0.22, oy * s);
        ctx.lineTo(s * 0.95, oy * s * 1.35);
        ctx.stroke();
      });
      ctx.beginPath();
      ctx.moveTo(-s * 0.14, -s * 0.84);
      ctx.lineTo(-s * 0.48, -s * 1.16);
      ctx.moveTo(s * 0.14, -s * 0.84);
      ctx.lineTo(s * 0.48, -s * 1.16);
      ctx.stroke();
    }
    ctx.restore();
  }

  /* ==========================================================================
     Main Module Factory
     ========================================================================== */

  function createModule(host) {
    let busy = false;
    let activeMountedGame = "";
    let mountedRefs = null;
    let fxBannerTimer = 0;
    let resignTimer = 0;

    // Persistent setup options per game
    const setupOpts = {
      chess: { side: "human_white" },
      go: { board_size: 9, side: "human_black" },
      hive: { side: "human_white" },
      game_2048: { mode: "duel", max_moves: 120 },
      doudizhu: { fill_ai: true, target_players: 3 },
      mahjong: { fill_ai: true, target_players: 2 },
    };

    // Scalar render-diff keys to prevent 1s poll flicker
    const renderKeys = {
      chess: "",
      go: "",
      hive: "",
      game_2048: "",
      doudizhu: "",
      mahjong: "",
    };

    // Transient per-game UI state
    let chessSelected = null; // [r, c]
    let chessHover = null; // [r, c]
    let chessPromoPending = null; // { from_row, from_col, to_row, to_col }
    let chessResignConfirm = false;

    let goHover = null; // [r, c]
    let goShowTerritory = true;
    let goResignConfirm = false;

    let hiveSelectedReserve = "";
    let hiveSelectedCell = null; // [q, r]
    let hiveHover = null; // [q, r]
    let hiveCamera = { hexR: 38, offsetX: 310, offsetY: 220 };

    let prev2048Human = null;
    let swipe2048Origin = null;

    let ddzSelectedIds = new Set();
    let ddzDragSelecting = false;
    let ddzDragMode = true;
    let ddzLastFxSeq = 0;

    let mjSelectedTileId = "";
    let mjRiichiMode = false;
    let mjLastFxSeq = 0;

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function getTheme() {
      return typeof host?.getTheme === "function" ? host.getTheme() : "dark";
    }

    function getBotName() {
      return host?.botDisplayName?.() || host?.botName?.() || "星澜";
    }

    function visitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room?.is_player ? 1 : 0}:${room?.player_confirmed ? 1 : 0}:${room?.admin_room ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    function flashStageBanner(text, durationMs = 2600) {
      const bannerEl = mountedRefs?.fxBanner;
      if (!bannerEl || !text) return;
      window.clearTimeout(fxBannerTimer);
      bannerEl.textContent = text;
      bannerEl.hidden = false;
      fxBannerTimer = window.setTimeout(() => {
        if (bannerEl) bannerEl.hidden = true;
      }, durationMs);
    }

    function armResignReset(fn) {
      window.clearTimeout(resignTimer);
      resignTimer = window.setTimeout(() => {
        fn();
        render();
      }, 4000);
    }

    async function sendV13Action(payload, errFallback = "操作失败") {
      if (busy) return null;
      const token = host.getVisitorToken();
      if (!token) {
        host.showToast("尚未获取访客身份，请稍候重试");
        return null;
      }
      busy = true;
      try {
        const data = await host.request("POST", "v13/action", {
          visitor_token: token,
          ...payload,
        });
        if (data?.room) {
          host.setRoom(data.room);
          host.render();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
        return data;
      } catch (err) {
        host.showToast(err?.message || errFallback);
        return null;
      } finally {
        busy = false;
        render();
      }
    }

    async function startGameFromSetup(gameType) {
      if (busy) return;
      const token = host.getVisitorToken();
      if (!token) {
        host.showToast("尚未获取访客身份，请稍候重试");
        return;
      }
      busy = true;
      try {
        const startPayload = getStartPayload(gameType);
        const data = await host.request("POST", "start", {
          visitor_token: token,
          ...startPayload,
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom(data.room);
          host.render();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast(err?.message || "开始对局失败");
      } finally {
        busy = false;
        render();
      }
    }

    async function claimSeat() {
      if (busy) return;
      const room = host.getRoom();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host.showToast("请先在聊天窗口发送绑定令牌确认玩家身份");
        return;
      }
      busy = true;
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken(),
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom(data.room);
          host.render();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
        host.showToast("已入座玩家席");
      } catch (err) {
        host.showToast(err?.message || "加入玩家席失败");
      } finally {
        busy = false;
        render();
      }
    }

    async function requestRematch() {
      if (busy) return;
      const token = host.getVisitorToken();
      if (!token) return;
      busy = true;
      try {
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        chessSelected = null;
        chessPromoPending = null;
        chessResignConfirm = false;
        goResignConfirm = false;
        hiveSelectedReserve = "";
        hiveSelectedCell = null;
        prev2048Human = null;
        ddzSelectedIds.clear();
        mjSelectedTileId = "";
        mjRiichiMode = false;
        if (data?.room) {
          host.setRoom(data.room);
          host.render();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast(err?.message || "重新开局失败");
      } finally {
        busy = false;
        render();
      }
    }

    function getStartPayload(gameType) {
      if (!V13_A_GAMES.includes(gameType)) return {};
      const opts = { ...setupOpts[gameType] };
      return { ...opts, options: { ...opts } };
    }

    /* ---------------- Shared Stage Shell Mount ---------------- */

    function ensureShell(gameType, titleText, subtitleText, buildBodyFn) {
      const stage = document.getElementById("v13Stage");
      if (!stage) return null;
      const sameOwner = stage.dataset.v13Owner === "a"
        && stage.dataset.v13Game === gameType
        && activeMountedGame === gameType
        && mountedRefs
        && stage.contains(mountedRefs.root);

      if (sameOwner) {
        stage.hidden = false;
        return mountedRefs;
      }

      stage.replaceChildren();
      stage.hidden = false;
      stage.dataset.v13Owner = "a";
      stage.dataset.v13Game = gameType;

      const root = el("div", "v13a-root");
      root.dataset.game = gameType;

      const header = el("header", "v13a-header");
      const copy = el("div", "v13a-header-copy");
      const titleEl = el("h2", "v13a-title", titleText);
      const subEl = el("p", "v13a-subtitle", subtitleText);
      copy.append(titleEl, subEl);
      const pillsEl = el("div", "v13a-pills");
      header.append(copy, pillsEl);

      const fxBanner = el("div", "v13a-fx-banner");
      fxBanner.hidden = true;

      const body = el("div", "v13a-body");
      const setupWrap = el("div", "v13a-setup");
      const activeWrap = el("div", "v13a-active");
      const finishBar = el("div", "v13a-finish-bar");
      finishBar.hidden = true;
      const finishCopy = el("div", "v13a-finish-copy");
      const finishTitle = el("div", "v13a-finish-title");
      const finishSub = el("div", "v13a-finish-sub");
      finishCopy.append(finishTitle, finishSub);
      const rematchBtn = el("button", "v13a-btn is-primary", "再来一局");
      rematchBtn.type = "button";
      rematchBtn.addEventListener("click", requestRematch);
      finishBar.append(finishCopy, rematchBtn);

      const historyBox = el("div", "v13a-history-box");
      historyBox.appendChild(el("div", "v13a-history-head", "观测记录"));
      const historyList = el("div", "v13a-history-list");
      historyBox.appendChild(historyList);

      body.append(setupWrap, activeWrap, finishBar, historyBox);
      root.append(header, fxBanner, body);
      stage.appendChild(root);

      const refs = {
        stage,
        root,
        titleEl,
        subEl,
        pillsEl,
        fxBanner,
        body,
        setupWrap,
        activeWrap,
        finishBar,
        finishTitle,
        finishSub,
        rematchBtn,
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
        const p = el("span", `v13a-pill${it.cls ? ` ${it.cls}` : ""}`, it.text);
        pillsEl.appendChild(p);
      });
    }

    function buildSetupFooter(room, gameType, opts = {}) {
      const actions = el("div", "v13a-setup-actions");
      const visitors = Array.isArray(room?.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);
      const minPlayers = opts.minPlayers || 1;
      const fillAi = Boolean(opts.fillAi);

      if (!room?.is_player && !room?.admin_room) {
        const joinBtn = el("button", "v13a-btn is-gold", "入座玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || !room?.player_confirmed;
        joinBtn.addEventListener("click", claimSeat);
        actions.appendChild(joinBtn);
        if (!room?.player_confirmed) {
          actions.appendChild(el("span", "v13a-subtitle", "请先在聊天窗口确认访客绑定令牌后入座。"));
        }
      }

      const startBtn = el("button", "v13a-btn is-primary", opts.startLabel || "开启对局");
      startBtn.type = "button";
      const enough = opts.isMulti ? (fillAi || seated.length >= minPlayers) : true;
      startBtn.disabled = busy || !room?.is_player || !enough;
      startBtn.addEventListener("click", () => startGameFromSetup(gameType));
      actions.appendChild(startBtn);

      if (opts.isMulti && !enough) {
        actions.appendChild(el("span", "v13a-subtitle", `至少需要 ${minPlayers} 位玩家入座或开启 AI 补位`));
      }
      return actions;
    }

    function buildLobbySeatsBlock(room, targetPlayers, fillAi, minPlayers) {
      const wrap = el("div", "v13a-opt-group");
      const visitors = Array.isArray(room?.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);
      const aiCount = fillAi ? Math.max(0, targetPlayers - seated.length) : 0;
      const countTxt = fillAi
        ? `当前席位：${seated.length} 位真人 · ${aiCount} 位星穹 AI 补位（共 ${Math.max(targetPlayers, seated.length)} 席）`
        : `当前席位：${seated.length} 位真人入座（需至少 ${minPlayers} 人）`;
      wrap.appendChild(el("div", "v13a-opt-label", countTxt));

      const seatsEl = el("div", "v13a-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v13a-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v13a-seat-badge", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`)
        );
        seatsEl.appendChild(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v13a-seat-chip is-ai");
        chip.append(
          el("span", "v13a-seat-badge", "AI"),
          el("span", "", i === 0 ? `${getBotName()} · 伴游 AI` : `星穹 AI #${i + 1}`)
        );
        seatsEl.appendChild(chip);
      }
      if (!seated.length && !aiCount) {
        seatsEl.appendChild(el("span", "v13a-subtitle", "等待首位玩家入座…"));
      }
      wrap.appendChild(seatsEl);
      return wrap;
    }

    function renderFinishBar(refs, room, g, customTitle, customSub) {
      const done = Boolean(g?.finished || room?.status === "finished");
      refs.finishBar.hidden = !done;
      if (!done) return;
      refs.finishTitle.textContent = customTitle || g?.winner_label || (
        g?.draw || g?.winner === "draw"
          ? "势均力敌 · 平局收官"
          : g?.winner === "human"
          ? "✦ 星象佑胜 · 玩家获胜！"
          : g?.winner === "bot"
          ? `${getBotName()} 略胜一筹`
          : "对局结束"
      );
      refs.finishSub.textContent = customSub || g?.summary || "点击再来一局开启新一轮星穹博弈";
      refs.rematchBtn.disabled = busy || !room?.is_player;
    }

    /* ========================================================================
       GAME 1: CHESS (国际象棋)
       ======================================================================== */

    function mountChessBody(refs) {
      const statusBar = el("div", "v13a-status-bar");
      const statusText = el("span", "v13a-status-text");
      const resignBtn = el("button", "v13a-btn is-danger is-sm", "认输");
      resignBtn.type = "button";
      statusBar.append(statusText, resignBtn);

      const oppTray = el("div", "v13a-chess-tray");
      const canvasWrap = el("div", "v13a-canvas-wrap");
      const canvas = el("canvas", "v13a-canvas");
      canvas.id = "v13aChessCanvas";
      canvasWrap.appendChild(canvas);

      const promoBar = el("div", "v13a-promo-bar");
      promoBar.hidden = true;
      const promoLabel = el("span", "v13a-promo-label", "兵临底线 · 请选择升变棋子：");
      const promoChoices = el("div", "v13a-promo-choices");
      promoBar.append(promoLabel, promoChoices);

      const myTray = el("div", "v13a-chess-tray");
      const movesBar = el("div", "v13a-chess-moves");

      refs.activeWrap.append(statusBar, oppTray, canvasWrap, promoBar, myTray, movesBar);
      refs.chess = { statusBar, statusText, resignBtn, oppTray, canvas, promoBar, promoChoices, myTray, movesBar };

      resignBtn.addEventListener("click", () => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || busy) return;
        if (!chessResignConfirm) {
          chessResignConfirm = true;
          armResignReset(() => { chessResignConfirm = false; });
          renderChess();
          return;
        }
        chessResignConfirm = false;
        sendV13Action({ action: "resign" }, "认输操作失败");
      });

      const sqFromPointer = (ev) => {
        const g = host.getRoom()?.game;
        if (!g) return null;
        const pt = canvasPoint(canvas, ev, 560, 560);
        if (!pt) return null;
        const pad = 28;
        const cell = (560 - pad * 2) / 8;
        const dc = Math.floor((pt.x - pad) / cell);
        const dr = Math.floor((pt.y - pad) / cell);
        if (dr < 0 || dr > 7 || dc < 0 || dc > 7) return null;
        const flipped = g.human_color === "b";
        return [flipped ? 7 - dr : dr, flipped ? 7 - dc : dc];
      };

      canvas.addEventListener("pointermove", (ev) => {
        const sq = sqFromPointer(ev);
        const prevKey = chessHover ? `${chessHover[0]},${chessHover[1]}` : "";
        const nextKey = sq ? `${sq[0]},${sq[1]}` : "";
        if (prevKey !== nextKey) {
          chessHover = sq;
          drawChessCanvas();
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (chessHover) {
          chessHover = null;
          drawChessCanvas();
        }
      });

      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human" || busy) return;
        const sq = sqFromPointer(ev);
        if (!sq) return;
        const [r, c] = sq;
        const legalMap = g.legal_moves && typeof g.legal_moves === "object" ? g.legal_moves : {};

        if (chessSelected) {
          const [sr, sc] = chessSelected;
          const moves = Array.isArray(legalMap[`${sr},${sc}`]) ? legalMap[`${sr},${sc}`] : [];
          const hit = moves.find((m) => Array.isArray(m.to) && m.to[0] === r && m.to[1] === c);
          if (hit) {
            if (hit.promotion) {
              chessPromoPending = { from_row: sr, from_col: sc, to_row: r, to_col: c };
              getSfx().chime?.();
              renderChess();
              return;
            }
            chessSelected = null;
            chessPromoPending = null;
            chessResignConfirm = false;
            if (hit.capture || hit.en_passant) getSfx().capture?.();
            else getSfx().wood?.();
            sendV13Action(
              { action: "move", from_row: sr, from_col: sc, to_row: r, to_col: c },
              "走棋失败"
            );
            return;
          }
          if (sr === r && sc === c) {
            chessSelected = null;
            chessPromoPending = null;
            drawChessCanvas();
            renderChess();
            return;
          }
        }

        const ownMoves = Array.isArray(legalMap[`${r},${c}`]) ? legalMap[`${r},${c}`] : [];
        if (ownMoves.length > 0) {
          chessSelected = [r, c];
          chessPromoPending = null;
          getSfx().chime?.();
          drawChessCanvas();
          renderChess();
        } else if (chessSelected || chessPromoPending) {
          chessSelected = null;
          chessPromoPending = null;
          drawChessCanvas();
          renderChess();
        }
      });
    }

    function drawChessCanvas() {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = mountedRefs?.chess?.canvas;
      if (!canvas || room?.game_type !== "chess" || !g) return;

      const W = 560;
      const H = 560;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const pad = 28;
      const boardSize = W - pad * 2;
      const cell = boardSize / 8;
      const flipped = g.human_color === "b";

      // Observatory outer brass plate
      ctx.fillStyle = isLight ? "#ded3bd" : "#070c1b";
      ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = isLight ? "#9c7124" : "#cfa962";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(pad - 3, pad - 3, boardSize + 6, boardSize + 6);

      const sqLight = isLight ? "#f4ebd7" : "#223156";
      const sqDark = isLight ? "#b99460" : "#111a33";

      const lmFrom = Array.isArray(g.last_move?.from) ? g.last_move.from : null;
      const lmTo = Array.isArray(g.last_move?.to) ? g.last_move.to : null;
      const checkSq = g.in_check && Array.isArray(g.check_square) ? g.check_square : null;
      const legalMap = g.legal_moves && typeof g.legal_moves === "object" ? g.legal_moves : {};
      const selMoves = chessSelected && g.turn === "human" && !g.finished
        ? (Array.isArray(legalMap[`${chessSelected[0]},${chessSelected[1]}`]) ? legalMap[`${chessSelected[0]},${chessSelected[1]}`] : [])
        : [];
      const moveLookup = new Map();
      selMoves.forEach((m) => {
        if (Array.isArray(m.to)) moveLookup.set(`${m.to[0]},${m.to[1]}`, m);
      });

      // Draw 64 squares
      for (let dr = 0; dr < 8; dr += 1) {
        for (let dc = 0; dc < 8; dc += 1) {
          const r = flipped ? 7 - dr : dr;
          const c = flipped ? 7 - dc : dc;
          const x = pad + dc * cell;
          const y = pad + dr * cell;

          ctx.fillStyle = (r + c) % 2 === 0 ? sqLight : sqDark;
          ctx.fillRect(x, y, cell, cell);

          // Last move golden wash
          if ((lmFrom && lmFrom[0] === r && lmFrom[1] === c) || (lmTo && lmTo[0] === r && lmTo[1] === c)) {
            ctx.fillStyle = isLight ? "rgba(217, 155, 38, 0.34)" : "rgba(245, 216, 150, 0.24)";
            ctx.fillRect(x, y, cell, cell);
          }

          // Selected square glow
          if (chessSelected && chessSelected[0] === r && chessSelected[1] === c) {
            ctx.fillStyle = isLight ? "rgba(184, 134, 42, 0.42)" : "rgba(245, 216, 150, 0.32)";
            ctx.fillRect(x, y, cell, cell);
            ctx.strokeStyle = "#f7dfa6";
            ctx.lineWidth = 2.4;
            ctx.strokeRect(x + 1.5, y + 1.5, cell - 3, cell - 3);
          }

          // Check square crimson radial aura
          if (checkSq && checkSq[0] === r && checkSq[1] === c) {
            const grad = ctx.createRadialGradient(
              x + cell / 2, y + cell / 2, cell * 0.08,
              x + cell / 2, y + cell / 2, cell * 0.6
            );
            grad.addColorStop(0, "rgba(239, 68, 68, 0.85)");
            grad.addColorStop(0.7, "rgba(220, 38, 38, 0.40)");
            grad.addColorStop(1, "rgba(220, 38, 38, 0)");
            ctx.fillStyle = grad;
            ctx.fillRect(x, y, cell, cell);
          }

          // Hover indicator
          if (chessHover && chessHover[0] === r && chessHover[1] === c && g.turn === "human" && !g.finished) {
            ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.72)" : "rgba(247, 223, 166, 0.65)";
            ctx.lineWidth = 2;
            ctx.strokeRect(x + 2, y + 2, cell - 4, cell - 4);
          }
        }
      }

      // Draw coordinates along engraved bezel
      ctx.fillStyle = isLight ? "#5e4621" : "#cfa962";
      ctx.font = '700 11px "JetBrains Mono", Consolas, monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let i = 0; i < 8; i += 1) {
        const fileChar = CHESS_FILES[flipped ? 7 - i : i];
        const rankChar = String(flipped ? i + 1 : 8 - i);
        ctx.fillText(fileChar, pad + i * cell + cell / 2, W - pad / 2 + 1);
        ctx.fillText(fileChar, pad + i * cell + cell / 2, pad / 2 - 1);
        ctx.fillText(rankChar, pad / 2 - 1, pad + i * cell + cell / 2);
        ctx.fillText(rankChar, W - pad / 2 + 1, pad + i * cell + cell / 2);
      }

      // Draw pieces
      const board = Array.isArray(g.board) ? g.board : [];
      for (let dr = 0; dr < 8; dr += 1) {
        for (let dc = 0; dc < 8; dc += 1) {
          const r = flipped ? 7 - dr : dr;
          const c = flipped ? 7 - dc : dc;
          const p = normalizeChessPiece(board[r]?.[c]);
          const cx = pad + dc * cell + cell / 2;
          const cy = pad + dr * cell + cell / 2;

          if (p) {
            const sym = CHESS_UNICODE[`${p.color}${p.type}`] || p.type;
            const isWhitePiece = p.color === "w";
            ctx.save();
            ctx.font = `700 ${Math.round(cell * 0.72)}px "Segoe UI Symbol", "Apple Symbols", "Noto Serif", Georgia, serif`;
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";

            // Grounded piece shadow
            ctx.fillStyle = "rgba(4, 7, 18, 0.45)";
            ctx.fillText(sym, cx + 1.4, cy + 3.2);

            // Outer silhouette outline so both sides pop crisply on any square
            ctx.lineWidth = isWhitePiece ? 2.4 : 2.2;
            ctx.strokeStyle = isWhitePiece ? "#251c12" : "#e5c57e";
            ctx.strokeText(sym, cx, cy + 1);

            ctx.fillStyle = isWhitePiece ? "#fff9eb" : "#121a30";
            ctx.fillText(sym, cx, cy + 1);
            ctx.restore();
          }

          // Legal destination markers
          const mv = moveLookup.get(`${r},${c}`);
          if (mv) {
            ctx.save();
            if (mv.capture || mv.en_passant) {
              ctx.beginPath();
              ctx.arc(cx, cy, cell * 0.42, 0, Math.PI * 2);
              ctx.strokeStyle = isLight ? "rgba(184, 52, 42, 0.85)" : "rgba(240, 114, 96, 0.92)";
              ctx.lineWidth = 4;
              ctx.stroke();
            } else {
              const isHov = chessHover && chessHover[0] === r && chessHover[1] === c;
              ctx.beginPath();
              ctx.arc(cx, cy, cell * (isHov ? 0.21 : 0.16), 0, Math.PI * 2);
              ctx.fillStyle = mv.castle
                ? "rgba(139, 180, 248, 0.88)"
                : (isLight ? "rgba(156, 113, 36, 0.75)" : "rgba(245, 216, 150, 0.82)");
              ctx.fill();
              if (mv.castle) {
                ctx.beginPath();
                ctx.arc(cx, cy, cell * 0.29, 0, Math.PI * 2);
                ctx.strokeStyle = "rgba(139, 180, 248, 0.8)";
                ctx.lineWidth = 2;
                ctx.stroke();
              }
            }
            ctx.restore();
          }
        }
      }
    }

    function fillChessTray(trayEl, label, color, capturedList, advDelta, isActiveTurn) {
      trayEl.replaceChildren();
      trayEl.classList.toggle("is-active", Boolean(isActiveTurn));

      const left = el("div", "v13a-chess-player");
      left.append(
        el("span", `v13a-chess-side-dot ${color === "w" ? "is-white" : "is-black"}`),
        el("span", "", `${label}（${color === "w" ? "白方" : "黑方"}）`)
      );

      const right = el("div", "v13a-chess-captured");
      const capColor = color === "w" ? "b" : "w";
      const list = Array.isArray(capturedList) ? capturedList : [];
      list.forEach((raw) => {
        const t = normalizeCapturedType(raw);
        if (!t) return;
        right.appendChild(el("span", "v13a-chess-cap-piece", CHESS_UNICODE[`${capColor}${t}`] || t));
      });
      if (advDelta > 0) {
        right.appendChild(el("span", "v13a-chess-adv", `+${advDelta}`));
      }
      trayEl.append(left, right);
    }

    function renderChess() {
      const room = host.getRoom();
      if (!room || room.game_type !== "chess") return;
      const refs = ensureShell(
        "chess",
        "星穹国际象棋",
        "经典 8×8 观象台棋盘 · 支持王车易位、吃过路兵与底线升变",
        mountChessBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      if (!isSetup && (g.turn !== "human" || g.finished)) {
        chessSelected = null;
        chessPromoPending = null;
      } else if (!isSetup && chessSelected) {
        const lm = g.legal_moves && typeof g.legal_moves === "object" ? g.legal_moves : {};
        if (!Array.isArray(lm[`${chessSelected[0]},${chessSelected[1]}`]) || !lm[`${chessSelected[0]},${chessSelected[1]}`].length) {
          chessSelected = null;
        }
      }
      const key = JSON.stringify({
        isSetup,
        vis: visitorsSig(room),
        sideOpt: setupOpts.chess.side,
        seq: g?.seq,
        mc: g?.move_count,
        ac: g?.active_color,
        turn: g?.turn,
        fin: g?.finished,
        win: g?.winner,
        chk: g?.in_check,
        lm: g?.last_move?.san || "",
        sel: chessSelected,
        promo: chessPromoPending,
        resign: chessResignConfirm,
        busy,
        theme: getTheme(),
      });
      if (renderKeys.chess === key) return;
      renderKeys.chess = key;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        setPills(refs.pillsEl, [{ text: "准备开局", cls: "is-gold" }]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v13a-setup-hero");
        hero.append(
          el("h3", "", "选择执子阵营"),
          el("p", "", "白棋先行，黑棋后发制人。点击己方棋子即可点亮全部星光合法落点。")
        );
        const optGroup = el("div", "v13a-opt-group");
        optGroup.appendChild(el("div", "v13a-opt-label", "先手阵营"));
        const seg = el("div", "v13a-seg-row");
        [
          ["human_white", "♔ 我执白先行"],
          ["human_black", "♚ 我执黑后手"],
          ["random", "✦ 星象随机"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.chess.side === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.chess.side = val;
            renderKeys.chess = "";
            renderChess();
          });
          seg.appendChild(btn);
        });
        optGroup.appendChild(seg);
        refs.setupWrap.append(hero, optGroup, buildSetupFooter(room, "chess", { startLabel: "开启象棋对弈" }));
        return;
      }

      const humanColor = g.human_color || "w";
      const botColor = g.bot_color || (humanColor === "w" ? "b" : "w");
      const pills = [
        { text: `第 ${Number(g.move_count || 0)} 步` },
        { text: g.active_color === "w" ? "白方走棋" : "黑方走棋", cls: g.turn === "human" ? "is-gold" : "" },
      ];
      if (g.checkmate) pills.push({ text: "将杀！", cls: "is-danger" });
      else if (g.stalemate) pills.push({ text: "逼和", cls: "is-info" });
      else if (g.in_check) pills.push({ text: "将军！", cls: "is-danger" });
      setPills(refs.pillsEl, pills);

      const cRefs = refs.chess;
      cRefs.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      cRefs.statusBar.classList.toggle("is-alert", Boolean(g.in_check && !g.finished));
      cRefs.statusText.textContent = g.summary || (
        g.finished ? "对局已结束" : (g.turn === "human" ? "轮到你走棋，请选择棋子" : `${getBotName()} 思考中…`)
      );
      cRefs.resignBtn.hidden = Boolean(g.finished || !room.is_player);
      cRefs.resignBtn.disabled = busy;
      cRefs.resignBtn.textContent = chessResignConfirm ? "确认认输？" : "认输";

      const capW = Array.isArray(g.captured_by_white) ? g.captured_by_white : [];
      const capB = Array.isArray(g.captured_by_black) ? g.captured_by_black : [];
      const valW = capW.reduce((acc, x) => acc + (CHESS_VALUES[normalizeCapturedType(x)] || 0), 0);
      const valB = capB.reduce((acc, x) => acc + (CHESS_VALUES[normalizeCapturedType(x)] || 0), 0);
      const humanCap = humanColor === "w" ? capW : capB;
      const botCap = botColor === "w" ? capW : capB;
      const humanAdv = (humanColor === "w" ? valW - valB : valB - valW);
      const botAdv = -humanAdv;

      fillChessTray(cRefs.oppTray, getBotName(), botColor, botCap, botAdv, !g.finished && g.turn === "bot");
      fillChessTray(cRefs.myTray, "我方", humanColor, humanCap, humanAdv, !g.finished && g.turn === "human");

      // Promotion bar
      cRefs.promoBar.hidden = !chessPromoPending || g.finished;
      if (chessPromoPending && !g.finished) {
        cRefs.promoChoices.replaceChildren();
        [
          ["Q", "后"],
          ["R", "车"],
          ["B", "象"],
          ["N", "马"],
        ].forEach(([ptype, cname]) => {
          const btn = el("button", "v13a-btn is-gold is-sm", `${CHESS_UNICODE[`${humanColor}${ptype}`]} ${cname}`);
          btn.type = "button";
          btn.disabled = busy;
          btn.addEventListener("click", () => {
            const p = chessPromoPending;
            chessPromoPending = null;
            chessSelected = null;
            getSfx().chime?.();
            sendV13Action({ action: "move", ...p, promotion: ptype }, "升变失败");
          });
          cRefs.promoChoices.appendChild(btn);
        });
        const cancelBtn = el("button", "v13a-btn is-sm", "取消");
        cancelBtn.type = "button";
        cancelBtn.addEventListener("click", () => {
          chessPromoPending = null;
          renderKeys.chess = "";
          renderChess();
        });
        cRefs.promoChoices.appendChild(cancelBtn);
      }

      // Move SAN strip
      cRefs.movesBar.replaceChildren();
      const hist = Array.isArray(g.history) ? g.history : [];
      if (!hist.length) {
        cRefs.movesBar.appendChild(el("span", "v13a-history-empty", "棋谱尚空 · 等待首着"));
      } else {
        hist.slice(-24).forEach((item, idx, arr) => {
          const ply = Number(item.ply || idx + 1);
          const prefix = ply % 2 === 1 ? `${Math.ceil(ply / 2)}. ` : "";
          const span = el(
            "span",
            `v13a-chess-san${idx === arr.length - 1 ? " is-last" : ""}`,
            `${prefix}${item.san || "?"}`
          );
          cRefs.movesBar.appendChild(span);
        });
      }

      drawChessCanvas();
      const finishTitle = g.checkmate
        ? (g.winner === "human" ? "✦ 将杀绝胜 · 国际象棋获胜！" : `${getBotName()} 将杀获胜`)
        : (g.stalemate ? "逼和 · 势均力敌平局" : "");
      renderFinishBar(refs, room, g, finishTitle, g.summary);
      renderEvents(refs.historyList, g.events, "星象初开，静待首步落子。");
    }

    /* ========================================================================
       GAME 2: GO (迷你围棋 9×9 / 13×13)
       ======================================================================== */

    function mountGoBody(refs) {
      const scoreboard = el("div", "v13a-go-scoreboard");
      const statusBar = el("div", "v13a-status-bar");
      const statusText = el("span", "v13a-status-text");
      statusBar.appendChild(statusText);

      const canvasWrap = el("div", "v13a-canvas-wrap");
      const canvas = el("canvas", "v13a-canvas");
      canvas.id = "v13aGoCanvas";
      canvasWrap.appendChild(canvas);

      const controls = el("div", "v13a-btn-row");
      const passBtn = el("button", "v13a-btn is-gold", "虚着 Pass");
      passBtn.type = "button";
      const terrBtn = el("button", "v13a-btn", "领地预览：开");
      terrBtn.type = "button";
      const resignBtn = el("button", "v13a-btn is-danger", "认输");
      resignBtn.type = "button";
      controls.append(passBtn, terrBtn, resignBtn);

      refs.activeWrap.append(scoreboard, statusBar, canvasWrap, controls);
      refs.go = { scoreboard, statusBar, statusText, canvas, passBtn, terrBtn, resignBtn };

      passBtn.addEventListener("click", () => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || g.turn !== "human" || busy) return;
        goResignConfirm = false;
        getSfx().flip?.();
        sendV13Action({ action: "pass" }, "虚着失败");
      });

      terrBtn.addEventListener("click", () => {
        goShowTerritory = !goShowTerritory;
        renderKeys.go = "";
        renderGo();
      });

      resignBtn.addEventListener("click", () => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || busy) return;
        if (!goResignConfirm) {
          goResignConfirm = true;
          armResignReset(() => { goResignConfirm = false; });
          renderGo();
          return;
        }
        goResignConfirm = false;
        sendV13Action({ action: "resign" }, "认输失败");
      });

      const ptFromPointer = (ev) => {
        const g = host.getRoom()?.game;
        if (!g) return null;
        const size = Number(g.size || 9);
        const pt = canvasPoint(canvas, ev, 560, 560);
        if (!pt) return null;
        const pad = 44;
        const step = (560 - pad * 2) / Math.max(1, size - 1);
        const c = Math.round((pt.x - pad) / step);
        const r = Math.round((pt.y - pad) / step);
        if (r < 0 || r >= size || c < 0 || c >= size) return null;
        const dist = Math.hypot(pt.x - (pad + c * step), pt.y - (pad + r * step));
        if (dist > step * 0.48) return null;
        return [r, c];
      };

      canvas.addEventListener("pointermove", (ev) => {
        const pt = ptFromPointer(ev);
        const prev = goHover ? `${goHover[0]},${goHover[1]}` : "";
        const next = pt ? `${pt[0]},${pt[1]}` : "";
        if (prev !== next) {
          goHover = pt;
          drawGoCanvas();
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (goHover) {
          goHover = null;
          drawGoCanvas();
        }
      });

      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human" || busy) return;
        const pt = ptFromPointer(ev);
        if (!pt) return;
        const [r, c] = pt;
        if (g.ko_point && g.ko_point[0] === r && g.ko_point[1] === c) {
          host.showToast("此处为打劫禁着点，请先在别处寻劫");
          return;
        }
        if (g.board?.[r]?.[c]) {
          host.showToast("此处已有棋子");
          return;
        }
        const legal = Array.isArray(g.legal_points) ? g.legal_points : [];
        if (legal.length > 0 && !legal.some((p) => p[0] === r && p[1] === c)) {
          host.showToast("此处为自杀禁着点");
          return;
        }
        goResignConfirm = false;
        getSfx().wood?.();
        sendV13Action({ action: "place", row: r, col: c }, "落子失败");
      });
    }

    function drawGoCanvas() {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = mountedRefs?.go?.canvas;
      if (!canvas || room?.game_type !== "go" || !g) return;

      const W = 560;
      const H = 560;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const size = Number(g.size || 9);
      const pad = 44;
      const span = W - pad * 2;
      const step = span / Math.max(1, size - 1);
      const stoneR = step * 0.455;

      // Starlight Goban board surface
      const bgGrad = ctx.createLinearGradient(0, 0, W, H);
      if (isLight) {
        bgGrad.addColorStop(0, "#e9cb8e");
        bgGrad.addColorStop(0.5, "#dfb971");
        bgGrad.addColorStop(1, "#cfa357");
      } else {
        bgGrad.addColorStop(0, "#192035");
        bgGrad.addColorStop(0.5, "#11172a");
        bgGrad.addColorStop(1, "#0b1020");
      }
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, W, H);

      // Subtle engraved border
      ctx.strokeStyle = isLight ? "#7a5514" : "rgba(207, 169, 98, 0.55)";
      ctx.lineWidth = 2;
      ctx.strokeRect(10, 10, W - 20, H - 20);

      // Grid lines
      ctx.strokeStyle = isLight ? "rgba(56, 36, 12, 0.72)" : "rgba(207, 169, 98, 0.48)";
      ctx.lineWidth = 1.2;
      for (let i = 0; i < size; i += 1) {
        const p = pad + i * step;
        ctx.beginPath();
        ctx.moveTo(pad, p);
        ctx.lineTo(W - pad, p);
        ctx.stroke();

        ctx.beginPath();
        ctx.moveTo(p, pad);
        ctx.lineTo(p, H - pad);
        ctx.stroke();
      }

      // Coordinates
      ctx.fillStyle = isLight ? "#593d18" : "#bfa36d";
      ctx.font = '700 11px "JetBrains Mono", Consolas, monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let i = 0; i < size; i += 1) {
        const p = pad + i * step;
        const colLbl = GO_COL_LABELS[i] || String(i + 1);
        const rowLbl = String(size - i);
        ctx.fillText(colLbl, p, 24);
        ctx.fillText(colLbl, p, H - 24);
        ctx.fillText(rowLbl, 24, p);
        ctx.fillText(rowLbl, W - 24, p);
      }

      // Hoshi star points
      const hoshi = size === 13
        ? [[3, 3], [3, 6], [3, 9], [6, 3], [6, 6], [6, 9], [9, 3], [9, 6], [9, 9]]
        : [[2, 2], [2, 6], [4, 4], [6, 2], [6, 6]];
      ctx.fillStyle = isLight ? "#3d280d" : "#e9cb88";
      hoshi.forEach(([r, c]) => {
        ctx.beginPath();
        ctx.arc(pad + c * step, pad + r * step, size === 13 ? 3.5 : 4.2, 0, Math.PI * 2);
        ctx.fill();
      });

      // Territory overlay
      if ((goShowTerritory || g.finished) && g.territory) {
        const drawTerr = (pts, isBlack) => {
          if (!Array.isArray(pts)) return;
          const sz = Math.max(7, step * 0.25);
          pts.forEach(([r, c]) => {
            if (g.board?.[r]?.[c]) return;
            const x = pad + c * step;
            const y = pad + r * step;
            ctx.save();
            ctx.fillStyle = isBlack ? "rgba(15, 23, 42, 0.72)" : "rgba(255, 250, 236, 0.80)";
            ctx.strokeStyle = isBlack ? "#cfa962" : "#7c6538";
            ctx.lineWidth = 1.2;
            ctx.fillRect(x - sz / 2, y - sz / 2, sz, sz);
            ctx.strokeRect(x - sz / 2, y - sz / 2, sz, sz);
            ctx.restore();
          });
        };
        drawTerr(g.territory.black, true);
        drawTerr(g.territory.white, false);
      }

      // Ko marker
      if (Array.isArray(g.ko_point) && g.ko_point.length === 2) {
        const [kr, kc] = g.ko_point;
        const kx = pad + kc * step;
        const ky = pad + kr * step;
        const ks = step * 0.34;
        ctx.save();
        ctx.strokeStyle = "#e46b58";
        ctx.lineWidth = 2.2;
        ctx.strokeRect(kx - ks / 2, ky - ks / 2, ks, ks);
        ctx.restore();
      }

      // 3D shaded stones
      const board = Array.isArray(g.board) ? g.board : [];
      for (let r = 0; r < size; r += 1) {
        for (let c = 0; c < size; c += 1) {
          const val = board[r]?.[c];
          if (val !== 1 && val !== 2) continue;
          const x = pad + c * step;
          const y = pad + r * step;

          ctx.save();
          // Cast shadow
          ctx.beginPath();
          ctx.arc(x + 2, y + 3, stoneR, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(3, 6, 16, 0.42)";
          ctx.fill();

          // Radial stone shading
          const grad = ctx.createRadialGradient(
            x - stoneR * 0.32, y - stoneR * 0.32, stoneR * 0.08,
            x, y, stoneR
          );
          if (val === 1) {
            grad.addColorStop(0, "#515d78");
            grad.addColorStop(0.38, "#1b2234");
            grad.addColorStop(1, "#05070e");
          } else {
            grad.addColorStop(0, "#ffffff");
            grad.addColorStop(0.62, "#efe8d8");
            grad.addColorStop(1, "#bdb39b");
          }
          ctx.beginPath();
          ctx.arc(x, y, stoneR, 0, Math.PI * 2);
          ctx.fillStyle = grad;
          ctx.fill();

          ctx.strokeStyle = val === 1 ? "rgba(207, 169, 98, 0.34)" : "rgba(110, 92, 58, 0.55)";
          ctx.lineWidth = 1;
          ctx.stroke();
          ctx.restore();
        }
      }

      // Last move marker
      if (g.last_move && !g.last_move.pass && typeof g.last_move.r === "number" && typeof g.last_move.c === "number") {
        const lx = pad + g.last_move.c * step;
        const ly = pad + g.last_move.r * step;
        ctx.save();
        ctx.beginPath();
        ctx.arc(lx, ly, stoneR * 0.42, 0, Math.PI * 2);
        ctx.strokeStyle = g.last_move.color === 1 ? "#f7dfa6" : "#b8422d";
        ctx.lineWidth = 2.4;
        ctx.stroke();
        ctx.restore();
      }

      // Hover ghost stone
      if (goHover && room.is_player && !g.finished && g.turn === "human") {
        const [hr, hc] = goHover;
        const legal = Array.isArray(g.legal_points) ? g.legal_points : [];
        const isLegal = !board[hr]?.[hc] && (legal.length === 0 || legal.some((p) => p[0] === hr && p[1] === hc));
        if (isLegal) {
          const hx = pad + hc * step;
          const hy = pad + hr * step;
          ctx.save();
          ctx.globalAlpha = 0.48;
          ctx.beginPath();
          ctx.arc(hx, hy, stoneR, 0, Math.PI * 2);
          ctx.fillStyle = g.human_color === 1 ? "#161d30" : "#fffcf2";
          ctx.fill();
          ctx.strokeStyle = "#f5d896";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.restore();
        }
      }
    }

    function renderGo() {
      const room = host.getRoom();
      if (!room || room.game_type !== "go") return;
      const refs = ensureShell(
        "go",
        "星穹迷你围棋",
        "9×9 速战 / 13×13 进阶 · 提子计目、打劫禁着与实时领地推演",
        mountGoBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const key = JSON.stringify({
        isSetup,
        vis: visitorsSig(room),
        opts: setupOpts.go,
        seq: g?.seq,
        mc: g?.move_count,
        ac: g?.active_color,
        turn: g?.turn,
        fin: g?.finished,
        cp: g?.consecutive_passes,
        caps: g?.captures,
        lm: g?.last_move ? `${g.last_move.r},${g.last_move.c},${g.last_move.pass}` : "",
        terr: goShowTerritory,
        resign: goResignConfirm,
        busy,
        theme: getTheme(),
      });
      if (renderKeys.go === key) return;
      renderKeys.go = key;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        setPills(refs.pillsEl, [{ text: "手谈准备", cls: "is-gold" }]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v13a-setup-hero");
        hero.append(
          el("h3", "", "选择路数与执子"),
          el("p", "", "支持 9 路轻快对杀与 13 路中盘博弈，双方连续虚着即自动数子计目。")
        );

        const sizeGroup = el("div", "v13a-opt-group");
        sizeGroup.appendChild(el("div", "v13a-opt-label", "棋盘规格"));
        const sizeRow = el("div", "v13a-seg-row");
        [
          [9, "9×9 速战棋盘（贴 5.5 目）"],
          [13, "13×13 进阶棋盘（贴 6.5 目）"],
        ].forEach(([sz, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.go.board_size === sz ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.go.board_size = sz;
            renderKeys.go = "";
            renderGo();
          });
          sizeRow.appendChild(btn);
        });
        sizeGroup.appendChild(sizeRow);

        const sideGroup = el("div", "v13a-opt-group");
        sideGroup.appendChild(el("div", "v13a-opt-label", "执子选择"));
        const sideRow = el("div", "v13a-seg-row");
        [
          ["human_black", "● 我执黑先行"],
          ["human_white", "○ 我执白受贴目"],
          ["random", "✦ 随机猜先"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.go.side === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.go.side = val;
            renderKeys.go = "";
            renderGo();
          });
          sideRow.appendChild(btn);
        });
        sideGroup.appendChild(sideRow);

        refs.setupWrap.append(hero, sizeGroup, sideGroup, buildSetupFooter(room, "go", { startLabel: "落子开局" }));
        return;
      }

      const size = Number(g.size || 9);
      const komi = Number(g.komi ?? (size === 13 ? 6.5 : 5.5));
      const pills = [
        { text: `${size}×${size} 路` },
        { text: `贴目 ${komi}`, cls: "is-gold" },
        { text: `第 ${Number(g.move_count || 0)} 手` },
      ];
      if (g.consecutive_passes >= 1 && !g.finished) {
        pills.push({ text: "对方已虚着 · 再虚着即计目", cls: "is-danger" });
      }
      setPills(refs.pillsEl, pills);

      const gRefs = refs.go;
      const caps = g.captures || { black: 0, white: 0 };
      const terr = g.territory || {};
      const bScore = typeof terr.black_score === "number" ? terr.black_score.toFixed(1) : "--";
      const wScore = typeof terr.white_score === "number" ? terr.white_score.toFixed(1) : "--";
      const blackLabel = g.human_color === 1 ? "黑方（我）" : `黑方（${getBotName()}）`;
      const whiteLabel = g.human_color === 2 ? "白方（我）" : `白方（${getBotName()}）`;

      gRefs.scoreboard.replaceChildren();
      const mkCard = (isBlack, name, capCount, scoreTxt, isActive) => {
        const card = el("div", `v13a-go-card${isActive ? " is-active" : ""}`);
        const left = el("div", "v13a-chess-player");
        left.appendChild(el("span", `v13a-go-stone-icon ${isBlack ? "is-black" : "is-white"}`));
        const meta = el("div", "v13a-go-meta");
        meta.append(
          el("span", "v13a-go-name", name),
          el("span", "v13a-go-stat", `提子 ${Number(capCount || 0)}`)
        );
        left.appendChild(meta);
        card.append(left, el("span", "v13a-go-score-num", scoreTxt));
        return card;
      };
      const center = el("div", "v13a-go-center");
      center.append(el("span", "", "白贴目"), el("strong", "", String(komi)));
      gRefs.scoreboard.append(
        mkCard(true, blackLabel, caps.black, bScore, !g.finished && g.active_color === 1),
        center,
        mkCard(false, whiteLabel, caps.white, wScore, !g.finished && g.active_color === 2)
      );

      gRefs.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      gRefs.statusBar.classList.toggle("is-alert", Boolean(g.consecutive_passes >= 1 && !g.finished));
      gRefs.statusText.textContent = g.summary || (
        g.finished ? "终局计目完成" : (g.turn === "human" ? "轮到你落子（点击交叉点或选择虚着）" : `${getBotName()} 正在长考…`)
      );

      gRefs.passBtn.disabled = busy || !room.is_player || g.finished || g.turn !== "human";
      gRefs.terrBtn.classList.toggle("is-active", goShowTerritory);
      gRefs.terrBtn.textContent = `领地预览：${goShowTerritory ? "开" : "关"}`;
      gRefs.resignBtn.hidden = Boolean(g.finished || !room.is_player);
      gRefs.resignBtn.disabled = busy;
      gRefs.resignBtn.textContent = goResignConfirm ? "确认认输？" : "认输";

      drawGoCanvas();
      const goFinishSub = g.finished && typeof terr.black_score === "number" && typeof terr.white_score === "number"
        ? `终局计目：黑方 ${terr.black_score.toFixed(1)} 目 vs 白方 ${terr.white_score.toFixed(1)} 目（含贴目 ${komi}）`
        : g.summary;
      renderFinishBar(refs, room, g, "", goFinishSub);
      renderEvents(refs.historyList, g.events, "清盘已就绪，请黑方落子。");
    }

    /* ========================================================================
       GAME 3: HIVE (昆虫棋 · Axial Hex Grid)
       ======================================================================== */

    function mountHiveBody(refs) {
      const hud = el("div", "v13a-hive-hud");
      const statusBar = el("div", "v13a-status-bar");
      const statusText = el("span", "v13a-status-text");
      const passBtn = el("button", "v13a-btn is-gold is-sm", "无可走步 · 跳过");
      passBtn.type = "button";
      passBtn.hidden = true;
      statusBar.append(statusText, passBtn);

      const canvasWrap = el("div", "v13a-canvas-wrap");
      const canvas = el("canvas", "v13a-canvas is-hive");
      canvas.id = "v13aHiveCanvas";
      canvasWrap.appendChild(canvas);

      const reserveBar = el("div", "v13a-hive-reserve-bar");
      const hintEl = el("div", "v13a-hive-hint", "点击下方备选昆虫放置新子，或点击棋盘上带金点的己方棋子进行移动。");

      refs.activeWrap.append(hud, statusBar, canvasWrap, reserveBar, hintEl);
      refs.hive = { hud, statusBar, statusText, passBtn, canvas, reserveBar, hintEl };

      passBtn.addEventListener("click", () => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || !g || g.finished || g.turn !== "human" || busy) return;
        getSfx().flip?.();
        sendV13Action({ action: "pass" }, "跳过回合失败");
      });

      const hexFromPointer = (ev) => {
        const pt = canvasPoint(canvas, ev, 620, 440);
        if (!pt) return null;
        const { hexR, offsetX, offsetY } = hiveCamera;
        if (!hexR) return null;
        const x = (pt.x - offsetX) / hexR;
        const y = (pt.y - offsetY) / hexR;
        const qf = (Math.sqrt(3) / 3) * x - (1 / 3) * y;
        const rf = (2 / 3) * y;
        const [q, r] = cubeRound(qf, rf);
        const u = hexToUnit(q, r);
        const cx = offsetX + u.ux * hexR;
        const cy = offsetY + u.uy * hexR;
        if (Math.hypot(pt.x - cx, pt.y - cy) > hexR * 1.02) return null;
        return [q, r];
      };

      canvas.addEventListener("pointermove", (ev) => {
        const hx = hexFromPointer(ev);
        const prev = hiveHover ? `${hiveHover[0]},${hiveHover[1]}` : "";
        const next = hx ? `${hx[0]},${hx[1]}` : "";
        if (prev !== next) {
          hiveHover = hx;
          drawHiveCanvas();
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (hiveHover) {
          hiveHover = null;
          drawHiveCanvas();
        }
      });

      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom();
        const g = room?.game;
        if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human" || busy) return;
        const hx = hexFromPointer(ev);
        if (!hx) return;
        const [q, r] = hx;
        const key = `${q},${r}`;
        const legalMoves = g.legal_moves && typeof g.legal_moves === "object" ? g.legal_moves : {};
        const legalPlace = g.legal_placements || { piece_types: [], coords: [] };
        const placeCoords = Array.isArray(legalPlace.coords) ? legalPlace.coords : [];
        const placeTypes = Array.isArray(legalPlace.piece_types) ? legalPlace.piece_types : [];

        // 1. If a reserve piece is selected and user clicked a legal placement hex
        if (hiveSelectedReserve && placeCoords.some((c) => c[0] === q && c[1] === r)) {
          const pieceType = hiveSelectedReserve;
          hiveSelectedReserve = "";
          hiveSelectedCell = null;
          getSfx().wood?.();
          sendV13Action({ action: "place", piece_type: pieceType, q, r }, "放置昆虫失败");
          return;
        }

        // 2. If a board piece is selected and user clicked a legal move destination (including Beetle climbing!)
        if (hiveSelectedCell) {
          const [fq, fr] = hiveSelectedCell;
          const dests = Array.isArray(legalMoves[`${fq},${fr}`]) ? legalMoves[`${fq},${fr}`] : [];
          if (dests.some((d) => d[0] === q && d[1] === r)) {
            hiveSelectedCell = null;
            hiveSelectedReserve = "";
            getSfx().wood?.();
            sendV13Action({ action: "move", from_q: fq, from_r: fr, to_q: q, to_r: r }, "移动昆虫失败");
            return;
          }
          if (fq === q && fr === r) {
            hiveSelectedCell = null;
            renderKeys.hive = "";
            renderHive();
            return;
          }
        }

        // 3. Auto-place Queen if forced on turn 4 and user clicked directly on a legal placement hex
        if (!hiveSelectedReserve && g.must_place_queen && placeTypes.includes("queen") && placeCoords.some((c) => c[0] === q && c[1] === r)) {
          getSfx().wood?.();
          sendV13Action({ action: "place", piece_type: "queen", q, r }, "放置蜂后失败");
          return;
        }

        // 4. Select a movable piece on the board
        const ownDests = Array.isArray(legalMoves[key]) ? legalMoves[key] : [];
        if (ownDests.length > 0) {
          hiveSelectedCell = [q, r];
          hiveSelectedReserve = "";
          getSfx().chime?.();
          renderKeys.hive = "";
          renderHive();
          return;
        }

        // 5. Friendly hint if user clicked an empty legal placement hex without selecting a reserve piece first
        if (!hiveSelectedReserve && !hiveSelectedCell && placeCoords.some((c) => c[0] === q && c[1] === r) && placeTypes.length > 0) {
          host.showToast("请先点击下方备选昆虫，再点击金色虚线格放置");
          return;
        }

        // Deselect if clicked elsewhere
        if (hiveSelectedCell || hiveSelectedReserve) {
          hiveSelectedCell = null;
          hiveSelectedReserve = "";
          renderKeys.hive = "";
          renderHive();
        }
      });
    }

    function drawHiveCanvas() {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = mountedRefs?.hive?.canvas;
      if (!canvas || room?.game_type !== "hive" || !g) return;

      const W = 620;
      const H = 440;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const cells = Array.isArray(g.cells) ? g.cells : [];
      const cellMap = new Map();
      cells.forEach((cell) => {
        if (Array.isArray(cell.stack) && cell.stack.length > 0) {
          cellMap.set(`${cell.q},${cell.r}`, cell);
        }
      });

      const legalPlace = g.legal_placements || { piece_types: [], coords: [] };
      const legalMoves = g.legal_moves && typeof g.legal_moves === "object" ? g.legal_moves : {};
      const showPlacements = room.is_player && !g.finished && g.turn === "human"
        && (Boolean(hiveSelectedReserve) || (cells.length === 0 && (legalPlace.piece_types || []).length > 0));
      const placeCoords = showPlacements && Array.isArray(legalPlace.coords) ? legalPlace.coords : [];
      const moveDests = room.is_player && !g.finished && g.turn === "human" && hiveSelectedCell
        ? (Array.isArray(legalMoves[`${hiveSelectedCell[0]},${hiveSelectedCell[1]}`]) ? legalMoves[`${hiveSelectedCell[0]},${hiveSelectedCell[1]}`] : [])
        : [];

      // Auto-centering camera across all occupied cells & active target hexes
      const focusCoords = [];
      cells.forEach((c) => focusCoords.push([c.q, c.r]));
      placeCoords.forEach((c) => focusCoords.push(c));
      moveDests.forEach((c) => focusCoords.push(c));
      if (!focusCoords.length) focusCoords.push([0, 0]);

      let minUx = Infinity;
      let maxUx = -Infinity;
      let minUy = Infinity;
      let maxUy = -Infinity;
      focusCoords.forEach(([q, r]) => {
        const u = hexToUnit(q, r);
        if (u.ux < minUx) minUx = u.ux;
        if (u.ux > maxUx) maxUx = u.ux;
        if (u.uy < minUy) minUy = u.uy;
        if (u.uy > maxUy) maxUy = u.uy;
      });
      const padUnits = 1.65;
      const spanUx = Math.max(3.6, (maxUx - minUx) + padUnits * 2);
      const spanUy = Math.max(3.2, (maxUy - minUy) + padUnits * 2);
      const hexR = clamp(Math.min((W - 36) / spanUx, (H - 32) / spanUy), 21, 42);
      const midUx = (minUx + maxUx) / 2;
      const midUy = (minUy + maxUy) / 2;
      const offsetX = W / 2 - midUx * hexR;
      const offsetY = H / 2 - midUy * hexR;
      hiveCamera = { hexR, offsetX, offsetY };

      // Observatory cosmic hex field backdrop
      const bg = ctx.createRadialGradient(W / 2, H / 2, 20, W / 2, H / 2, W * 0.62);
      if (isLight) {
        bg.addColorStop(0, "#f7f1e2");
        bg.addColorStop(1, "#e5dac4");
      } else {
        bg.addColorStop(0, "#101933");
        bg.addColorStop(1, "#060a17");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Subtle background constellation compass circle
      ctx.save();
      ctx.strokeStyle = isLight ? "rgba(156, 113, 36, 0.14)" : "rgba(207, 169, 98, 0.10)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(W / 2, H / 2, Math.min(W, H) * 0.42, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      const lastTo = g.last_action
        ? (typeof g.last_action.to_q === "number"
          ? [g.last_action.to_q, g.last_action.to_r]
          : (typeof g.last_action.q === "number" ? [g.last_action.q, g.last_action.r] : null))
        : null;

      // Draw legal placement hexes first (empty spots)
      placeCoords.forEach(([q, r]) => {
        const u = hexToUnit(q, r);
        const cx = offsetX + u.ux * hexR;
        const cy = offsetY + u.uy * hexR;
        const isHov = hiveHover && hiveHover[0] === q && hiveHover[1] === r;
        ctx.save();
        hexPath(ctx, cx, cy, hexR * 0.90);
        ctx.fillStyle = isHov
          ? "rgba(245, 216, 150, 0.30)"
          : "rgba(207, 169, 98, 0.13)";
        ctx.fill();
        ctx.setLineDash([5, 3]);
        ctx.strokeStyle = isHov ? "#f7dfa6" : "#cfa962";
        ctx.lineWidth = isHov ? 2.4 : 1.6;
        ctx.stroke();
        ctx.restore();
      });

      // Draw empty legal move targets
      moveDests.forEach(([q, r]) => {
        if (cellMap.has(`${q},${r}`)) return;
        const u = hexToUnit(q, r);
        const cx = offsetX + u.ux * hexR;
        const cy = offsetY + u.uy * hexR;
        const isHov = hiveHover && hiveHover[0] === q && hiveHover[1] === r;
        ctx.save();
        hexPath(ctx, cx, cy, hexR * 0.90);
        ctx.fillStyle = isHov ? "rgba(74, 222, 128, 0.32)" : "rgba(74, 222, 128, 0.15)";
        ctx.fill();
        ctx.strokeStyle = isHov ? "#86efac" : "#4ade80";
        ctx.lineWidth = isHov ? 2.6 : 1.8;
        ctx.stroke();
        ctx.restore();
      });

      // Draw occupied hex tiles
      cells.forEach((cell) => {
        const stack = Array.isArray(cell.stack) ? cell.stack : [];
        if (!stack.length) return;
        const top = stack[stack.length - 1];
        const u = hexToUnit(cell.q, cell.r);
        const cx = offsetX + u.ux * hexR;
        const cy = offsetY + u.uy * hexR;
        const isSelected = hiveSelectedCell && hiveSelectedCell[0] === cell.q && hiveSelectedCell[1] === cell.r;
        const isClimbTarget = moveDests.some((d) => d[0] === cell.q && d[1] === cell.r);
        const isLast = lastTo && lastTo[0] === cell.q && lastTo[1] === cell.r;
        const movable = room.is_player && !g.finished && g.turn === "human"
          && Array.isArray(legalMoves[`${cell.q},${cell.r}`])
          && legalMoves[`${cell.q},${cell.r}`].length > 0;

        const ownerColor = top.owner === "human" ? (g.human_color || "white") : (g.bot_color || "black");
        const isWhiteTile = ownerColor === "white";
        const meta = HIVE_META[top.type] || { name: top.type, accent: "#cfa962" };
        const lift = isSelected ? -4 : 0;

        ctx.save();
        // Stacked layers depth shadow
        const layers = Math.min(stack.length, 4);
        for (let lv = layers - 1; lv >= 1; lv -= 1) {
          hexPath(ctx, cx, cy + lv * 3.2 + 2, hexR * 0.91);
          ctx.fillStyle = isWhiteTile ? "#8c7a5b" : "#070b18";
          ctx.fill();
          ctx.strokeStyle = "rgba(207, 169, 98, 0.45)";
          ctx.lineWidth = 1;
          ctx.stroke();
        }

        // Drop shadow
        hexPath(ctx, cx + 1.5, cy + 4, hexR * 0.92);
        ctx.fillStyle = "rgba(3, 6, 16, 0.45)";
        ctx.fill();

        // Main hex tile face
        hexPath(ctx, cx, cy + lift, hexR * 0.92);
        const faceGrad = ctx.createLinearGradient(cx - hexR, cy - hexR + lift, cx + hexR, cy + hexR + lift);
        if (isWhiteTile) {
          faceGrad.addColorStop(0, "#fffbf0");
          faceGrad.addColorStop(1, "#e6d8ba");
        } else {
          faceGrad.addColorStop(0, "#243052");
          faceGrad.addColorStop(1, "#0f162b");
        }
        ctx.fillStyle = faceGrad;
        ctx.fill();

        // Rim stroke
        ctx.strokeStyle = isSelected
          ? "#f7dfa6"
          : isClimbTarget
          ? "#4ade80"
          : isLast
          ? "#e46b58"
          : (isWhiteTile ? "#9c7124" : "#cfa962");
        ctx.lineWidth = isSelected || isClimbTarget ? 3 : (isLast ? 2.4 : 1.6);
        ctx.stroke();

        // Inner engraved hex line
        hexPath(ctx, cx, cy + lift, hexR * 0.80);
        ctx.strokeStyle = isWhiteTile ? "rgba(156, 113, 36, 0.25)" : "rgba(247, 223, 166, 0.18)";
        ctx.lineWidth = 1;
        ctx.stroke();

        // Geometric insect glyph
        drawInsectGlyph(
          ctx,
          top.type,
          cx,
          cy + lift - hexR * 0.04,
          hexR * 0.88,
          meta.accent,
          isWhiteTile ? "#23190d" : "#f7dfa6"
        );

        // Crisp mini label at bottom of hex
        ctx.fillStyle = isWhiteTile ? "#2a2217" : "#f1eadb";
        ctx.font = `700 ${Math.max(9, Math.round(hexR * 0.27))}px "PingFang SC", "Microsoft YaHei", sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(meta.name, cx, cy + lift + hexR * 0.50);

        // Movable subtle corner indicator
        if (movable && !isSelected) {
          ctx.beginPath();
          ctx.arc(cx, cy + lift - hexR * 0.66, 3.2, 0, Math.PI * 2);
          ctx.fillStyle = "#4ade80";
          ctx.fill();
        }

        // Queen surround ring segments (checks if queen is anywhere in stack!)
        if (stack.some((p) => p.type === "queen")) {
          const edgeR = hexR * 0.99;
          HIVE_DIRS.forEach(([dq, dr], dirIdx) => {
            const occupied = cellMap.has(`${cell.q + dq},${cell.r + dr}`);
            // Matching pointy-top edge angle for axial direction
            const edgeAngles = [0, -60, -120, 180, 120, 60];
            const midDeg = edgeAngles[dirIdx];
            const a1 = ((midDeg - 24) * Math.PI) / 180;
            const a2 = ((midDeg + 24) * Math.PI) / 180;
            ctx.beginPath();
            ctx.arc(cx, cy + lift, edgeR, a1, a2);
            ctx.strokeStyle = occupied ? "#ef4444" : "rgba(245, 216, 150, 0.30)";
            ctx.lineWidth = occupied ? 3.5 : 1.6;
            ctx.stroke();
          });
        }

        // Stacked beetle badge
        if (stack.length > 1) {
          const bx = cx + hexR * 0.55;
          const by = cy + lift - hexR * 0.48;
          ctx.beginPath();
          ctx.arc(bx, by, Math.max(9, hexR * 0.25), 0, Math.PI * 2);
          ctx.fillStyle = "#b8422d";
          ctx.fill();
          ctx.strokeStyle = "#f7dfa6";
          ctx.lineWidth = 1.4;
          ctx.stroke();
          ctx.fillStyle = "#fff8eb";
          ctx.font = `800 ${Math.max(9, Math.round(hexR * 0.26))}px "JetBrains Mono", monospace`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(`×${stack.length}`, bx, by + 0.5);
        }

        ctx.restore();
      });

      // Empty board helper prompt
      if (!cells.length) {
        ctx.save();
        ctx.fillStyle = isLight ? "#6e5630" : "#cfa962";
        ctx.font = '700 13px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("选择下方备选昆虫，点击中央星格落下首子", W / 2, H / 2 + hexR * 1.45);
        ctx.restore();
      }
    }

    function renderHive() {
      const room = host.getRoom();
      if (!room || room.game_type !== "hive") return;
      const refs = ensureShell(
        "hive",
        "星穹昆虫棋",
        "六角无界蜂巢 · 五大异虫协同，抢先六面合围敌方蜂后",
        mountHiveBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const key = JSON.stringify({
        isSetup,
        vis: visitorsSig(room),
        sideOpt: setupOpts.hive.side,
        seq: g?.seq,
        mc: g?.move_count,
        turn: g?.turn,
        fin: g?.finished,
        mpq: g?.must_place_queen,
        selRes: hiveSelectedReserve,
        selCell: hiveSelectedCell,
        busy,
        theme: getTheme(),
      });
      if (renderKeys.hive === key) return;
      renderKeys.hive = key;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        setPills(refs.pillsEl, [{ text: "蜂巢集结", cls: "is-gold" }]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v13a-setup-hero");
        hero.append(
          el("h3", "", "选择蜂巢阵营"),
          el("p", "", "全员 11 枚昆虫（1蜂后、2甲虫、2蜘蛛、3蚂蚱、3蚂蚁）。须保持单蜂巢连通，第 4 手前必须落下蜂后。")
        );
        const grp = el("div", "v13a-opt-group");
        grp.appendChild(el("div", "v13a-opt-label", "先手选择"));
        const seg = el("div", "v13a-seg-row");
        [
          ["human_white", "⬡ 我执白先行"],
          ["human_black", "⬢ 我执黑后手"],
          ["random", "✦ 随机先手"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.hive.side === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.hive.side = val;
            renderKeys.hive = "";
            renderHive();
          });
          seg.appendChild(btn);
        });
        grp.appendChild(seg);
        refs.setupWrap.append(hero, grp, buildSetupFooter(room, "hive", { startLabel: "开启昆虫棋" }));
        return;
      }

      // Reset stale selections when turn switches away
      if (g.turn !== "human" || g.finished) {
        hiveSelectedReserve = "";
        hiveSelectedCell = null;
      }

      const qs = g.queen_surrounded || { human: 0, bot: 0 };
      const pills = [
        { text: `第 ${Number(g.move_count || 0)} 步` },
        { text: `我方执${g.human_color === "black" ? "黑" : "白"}`, cls: "is-gold" },
      ];
      if (g.must_place_queen && g.turn === "human" && !g.finished) {
        pills.push({ text: "本手必下蜂后！", cls: "is-danger" });
      }
      setPills(refs.pillsEl, pills);

      const hRefs = refs.hive;
      hRefs.hud.replaceChildren();
      const mkQueenCard = (title, surroundCount, reserveObj) => {
        const card = el("div", "v13a-hive-queen-card");
        const top = el("div", "v13a-hive-queen-top");
        top.append(
          el("span", "", title),
          el("span", surroundCount >= 4 ? "v13a-ddz-count is-low" : "v13a-ddz-count", `受围 ${surroundCount}/6`)
        );
        const pips = el("div", "v13a-hive-pips");
        for (let i = 0; i < 6; i += 1) {
          pips.appendChild(el("span", `v13a-hive-pip${i < surroundCount ? " is-filled" : ""}`));
        }
        card.append(top, pips);
        if (reserveObj) {
          const resRow = el("div", "v13a-hive-bot-res");
          HIVE_ORDER.forEach((pt) => {
            const cnt = Number(reserveObj[pt] || 0);
            if (cnt > 0) {
              resRow.appendChild(el("span", "v13a-hive-mini-tag", `${HIVE_META[pt].name}×${cnt}`));
            }
          });
          if (!resRow.childElementCount) {
            resRow.appendChild(el("span", "v13a-hive-mini-tag", "已全员出战"));
          }
          card.appendChild(resRow);
        }
        return card;
      };
      hRefs.hud.append(
        mkQueenCard("我方蜂后安危", Number(qs.human || 0), null),
        mkQueenCard(`${getBotName()} 蜂后 & 备子`, Number(qs.bot || 0), g.bot_reserve || {})
      );

      const legalPlace = g.legal_placements || { piece_types: [], coords: [] };
      const legalMoves = g.legal_moves && typeof g.legal_moves === "object" ? g.legal_moves : {};
      const canPlaceAny = Array.isArray(legalPlace.piece_types) && legalPlace.piece_types.length > 0
        && Array.isArray(legalPlace.coords) && legalPlace.coords.length > 0;
      const canMoveAny = Object.values(legalMoves).some((arr) => Array.isArray(arr) && arr.length > 0);
      const mustPass = room.is_player && !g.finished && g.turn === "human" && !canPlaceAny && !canMoveAny;

      hRefs.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      hRefs.statusBar.classList.toggle("is-alert", Boolean(g.must_place_queen && g.turn === "human" && !g.finished));
      hRefs.statusText.textContent = g.must_place_queen && g.turn === "human" && !g.finished
        ? "第 4 回合规则：本手必须放置蜂后！请点选蜂后并落于金色高亮格。"
        : (g.summary || (g.turn === "human" ? "轮到你行动：放置新昆虫或移动场上棋子" : `${getBotName()} 正在布阵…`));
      hRefs.passBtn.hidden = !mustPass;
      hRefs.passBtn.disabled = busy;

      // Reserve piece selector
      hRefs.reserveBar.replaceChildren();
      const myRes = g.human_reserve || {};
      const allowedTypes = new Set(Array.isArray(legalPlace.piece_types) ? legalPlace.piece_types : []);
      HIVE_ORDER.forEach((pt) => {
        const meta = HIVE_META[pt];
        const cnt = Number(myRes[pt] || 0);
        const isSel = hiveSelectedReserve === pt;
        const canSelect = room.is_player && !g.finished && g.turn === "human" && !busy
          && cnt > 0 && allowedTypes.has(pt) && (legalPlace.coords || []).length > 0;
        const btn = el("button", "v13a-hive-piece-btn");
        btn.type = "button";
        btn.disabled = !canSelect;
        if (isSel) btn.classList.add("is-selected");
        if (pt === "queen" && g.must_place_queen && canSelect) btn.classList.add("is-urgent");
        btn.append(
          el("span", "v13a-hive-glyph", meta.glyph),
          el("span", "v13a-hive-pname", meta.name),
          el("span", "v13a-hive-pcount", `×${cnt}`)
        );
        btn.addEventListener("click", () => {
          hiveSelectedReserve = hiveSelectedReserve === pt ? "" : pt;
          hiveSelectedCell = null;
          getSfx().chime?.();
          renderKeys.hive = "";
          renderHive();
        });
        hRefs.reserveBar.appendChild(btn);
      });

      if (hiveSelectedReserve && HIVE_META[hiveSelectedReserve]) {
        hRefs.hintEl.textContent = `已选【${HIVE_META[hiveSelectedReserve].name}】：${HIVE_META[hiveSelectedReserve].hint} 点击金色虚线格放置。`;
      } else if (hiveSelectedCell) {
        const cell = (g.cells || []).find((c) => c.q === hiveSelectedCell[0] && c.r === hiveSelectedCell[1]);
        const top = cell?.stack?.[cell.stack.length - 1];
        const info = top && HIVE_META[top.type] ? HIVE_META[top.type] : null;
        const stackNote = cell?.stack?.length > 1
          ? `（该格堆叠 ${cell.stack.length} 层：${cell.stack.map((s) => HIVE_META[s.type]?.name || s.type).join(" → ")}）`
          : "";
        hRefs.hintEl.textContent = info
          ? `已选场上【${info.name}】${stackNote}：${info.hint} 点击翠绿高亮格移动。`
          : "点击翠绿高亮格完成移动。";
      } else {
        hRefs.hintEl.textContent = "点击下方备选昆虫可落新子；棋盘上带绿点的己方棋子可点击移动（支持甲虫叠压）。";
      }

      drawHiveCanvas();
      renderFinishBar(refs, room, g);
      renderEvents(refs.historyList, g.events, "蜂巢初启，请落下首枚昆虫。");
    }

    /* ========================================================================
       GAME 4: STARLIGHT 2048 (星穹2048 · Duel / Solo + Frost Meteors)
       ======================================================================== */

    function trigger2048Slide(dir) {
      const room = host.getRoom();
      const g = room?.game;
      if (!room || room.game_type !== "game_2048" || room.status !== "active" || !room.is_player || !g || g.finished || busy) return;
      const legal = Array.isArray(g.legal_dirs) ? g.legal_dirs : [];
      if (legal.length > 0 && !legal.includes(dir)) return;
      getSfx().flip?.();
      sendV13Action({ action: "slide", direction: dir }, "滑动失败");
    }

    function mount2048Body(refs) {
      const statusBar = el("div", "v13a-status-bar");
      const statusText = el("span", "v13a-status-text");
      const finishSoloBtn = el("button", "v13a-btn is-gold is-sm", "提前结算");
      finishSoloBtn.type = "button";
      finishSoloBtn.hidden = true;
      statusBar.append(statusText, finishSoloBtn);

      const arena = el("div", "v13a-2048-arena");
      const humanPanel = el("div", "v13a-2048-panel is-human");
      const humanHead = el("div", "v13a-2048-panel-head");
      const humanTitle = el("span", "", "我方星盘");
      const humanScore = el("span", "v13a-2048-score", "0");
      humanHead.append(humanTitle, humanScore);
      const humanGrid = el("div", "v13a-2048-grid");
      humanPanel.append(humanHead, humanGrid);

      const botPanel = el("div", "v13a-2048-panel");
      const botHead = el("div", "v13a-2048-panel-head");
      const botTitle = el("span", "", `${getBotName()} 星盘`);
      const botScore = el("span", "v13a-2048-score", "0");
      botHead.append(botTitle, botScore);
      const botGrid = el("div", "v13a-2048-grid");
      botPanel.append(botHead, botGrid);

      arena.append(humanPanel, botPanel);

      const controls = el("div", "v13a-2048-controls");
      const dpad = el("div", "v13a-dpad");
      const dBtns = {};
      [
        ["up", "↑", "v13a-dpad-btn v13a-dpad-up"],
        ["left", "←", "v13a-dpad-btn v13a-dpad-left"],
        ["down", "↓", "v13a-dpad-btn v13a-dpad-down"],
        ["right", "→", "v13a-dpad-btn v13a-dpad-right"],
      ].forEach(([dir, sym, cls]) => {
        const b = el("button", cls, sym);
        b.type = "button";
        b.setAttribute("aria-label", dir);
        b.addEventListener("click", () => trigger2048Slide(dir));
        dpad.appendChild(b);
        dBtns[dir] = b;
      });
      const hint = el("span", "v13a-subtitle", "支持方向键 / WASD、触屏滑动与方向盘操控 · 合成大数可向对手投掷冰霜陨石！");
      controls.append(dpad, hint);

      refs.activeWrap.append(statusBar, arena, controls);
      refs.g2048 = {
        statusBar, statusText, finishSoloBtn, arena,
        humanPanel, humanTitle, humanScore, humanGrid,
        botPanel, botTitle, botScore, botGrid,
        dBtns, hint,
      };

      finishSoloBtn.addEventListener("click", () => {
        sendV13Action({ action: "finish" }, "结算失败");
      });

      // Touch / pointer swipe support on human board
      humanGrid.addEventListener("pointerdown", (ev) => {
        swipe2048Origin = { x: ev.clientX, y: ev.clientY };
      });
      humanGrid.addEventListener("pointerup", (ev) => {
        if (!swipe2048Origin) return;
        const dx = ev.clientX - swipe2048Origin.x;
        const dy = ev.clientY - swipe2048Origin.y;
        swipe2048Origin = null;
        if (Math.max(Math.abs(dx), Math.abs(dy)) < 26) return;
        if (Math.abs(dx) >= Math.abs(dy)) trigger2048Slide(dx > 0 ? "right" : "left");
        else trigger2048Slide(dy > 0 ? "down" : "up");
      });
      humanGrid.addEventListener("pointercancel", () => {
        swipe2048Origin = null;
      });
    }

    function fill2048Grid(gridEl, board, frostList, prevBoard) {
      gridEl.replaceChildren();
      const frostMap = new Map();
      (Array.isArray(frostList) ? frostList : []).forEach((f) => {
        frostMap.set(`${f.r},${f.c}`, Number(f.ttl ?? 1));
      });
      for (let r = 0; r < 4; r += 1) {
        for (let c = 0; c < 4; c += 1) {
          const val = Number(board?.[r]?.[c] ?? 0);
          const cell = el("div", "v13a-2048-cell");
          if (val === -1) {
            cell.dataset.val = "frost";
            const ttl = frostMap.get(`${r},${c}`);
            cell.append(
              el("span", "v13a-frost-glyph", "❄"),
              el("span", "v13a-frost-ttl", ttl !== undefined ? `${ttl}步融化` : "冰霜")
            );
          } else if (val > 0) {
            cell.dataset.val = val > 2048 ? "high" : String(val);
            cell.textContent = String(val);
            if (prevBoard && Number(prevBoard?.[r]?.[c] ?? 0) < val) {
              cell.classList.add("is-pop");
            }
          } else {
            cell.dataset.val = "0";
          }
          gridEl.appendChild(cell);
        }
      }
    }

    function render2048() {
      const room = host.getRoom();
      if (!room || room.game_type !== "game_2048") return;
      const refs = ensureShell(
        "game_2048",
        "星穹 2048",
        "双屏对决 / 无尽独奏 · 合成天体能量并召唤冰霜陨石冻结敌盘",
        mount2048Body
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const key = JSON.stringify({
        isSetup,
        vis: visitorsSig(room),
        opts: setupOpts.game_2048,
        seq: g?.seq,
        hm: g?.human_moves,
        hs: g?.human_score,
        bs: g?.bot_score,
        hb: g?.human_board,
        bb: g?.bot_board,
        hf: g?.human_frost,
        bf: g?.bot_frost,
        fin: g?.finished,
        busy,
      });
      if (renderKeys.game_2048 === key) return;
      renderKeys.game_2048 = key;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        setPills(refs.pillsEl, [{ text: "星盘就绪", cls: "is-gold" }]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v13a-setup-hero");
        hero.append(
          el("h3", "", "选择挑战模式"),
          el("p", "", "双屏对决限 120 步，高阶合成可向对手投掷冰霜陨石；独奏模式无步数限制，冲击终极天体 2048+！")
        );
        const grp = el("div", "v13a-opt-group");
        grp.appendChild(el("div", "v13a-opt-label", "游戏模式"));
        const seg = el("div", "v13a-seg-row");
        [
          ["duel", 120, "⚔ 双屏对决 Duel（120步 · 冰霜陨石）"],
          ["solo", 0, "✦ 星穹独奏 Solo（无尽挑战）"],
        ].forEach(([mode, maxMoves, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.game_2048.mode === mode ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.game_2048.mode = mode;
            setupOpts.game_2048.max_moves = maxMoves;
            renderKeys.game_2048 = "";
            render2048();
          });
          seg.appendChild(btn);
        });
        grp.appendChild(seg);
        refs.setupWrap.append(hero, grp, buildSetupFooter(room, "game_2048", { startLabel: "点亮星盘" }));
        return;
      }

      const isSolo = g.mode === "solo";
      const maxMoves = Number(g.max_moves || 0);
      const moves = Number(g.human_moves || 0);
      const pills = [
        { text: isSolo ? "独奏模式" : "双屏对决", cls: "is-gold" },
        { text: maxMoves > 0 ? `步数 ${moves}/${maxMoves}` : `第 ${moves} 步` },
        { text: `最高块 ${Number(g.human_max_tile || 0)}`, cls: "is-violet" },
      ];
      if (!isSolo && Number(g.pending_frost_sent || 0) > 0) {
        pills.push({ text: `❄ 已投掷陨石 ${g.pending_frost_sent}`, cls: "is-info" });
      }
      setPills(refs.pillsEl, pills);

      const mRefs = refs.g2048;
      mRefs.arena.classList.toggle("is-solo", isSolo);
      mRefs.botPanel.hidden = isSolo;
      mRefs.finishSoloBtn.hidden = !isSolo || Boolean(g.finished) || !room.is_player;
      mRefs.finishSoloBtn.disabled = busy;

      mRefs.statusBar.classList.toggle("is-turn", !g.finished && room.is_player);
      mRefs.statusText.textContent = g.summary || (
        g.finished ? "星穹 2048 已收官" : "滑动合并相同星核，冲击更高天体等级！"
      );

      mRefs.humanTitle.textContent = `我方星盘（最高 ${Number(g.human_max_tile || 0)}）`;
      mRefs.humanScore.textContent = `${Number(g.human_score || 0)} 分`;
      fill2048Grid(mRefs.humanGrid, g.human_board, g.human_frost, prev2048Human);
      prev2048Human = Array.isArray(g.human_board) ? g.human_board.map((row) => row.slice()) : null;

      if (!isSolo) {
        mRefs.botTitle.textContent = `${getBotName()} 星盘（最高 ${Number(g.bot_max_tile || 0)}）`;
        mRefs.botScore.textContent = `${Number(g.bot_score || 0)} 分`;
        fill2048Grid(mRefs.botGrid, g.bot_board, g.bot_frost, null);
      }

      const legal = Array.isArray(g.legal_dirs) ? g.legal_dirs : [];
      ["up", "down", "left", "right"].forEach((dir) => {
        const b = mRefs.dBtns[dir];
        if (!b) return;
        const canDir = room.is_player && !g.finished && !busy && (legal.length === 0 || legal.includes(dir));
        b.disabled = !canDir;
      });
      mRefs.hint.textContent = isSolo
        ? "支持方向键 / WASD、触屏滑动或方向盘操作。"
        : "支持方向键 / WASD、触屏滑动或方向盘操作 · 高阶合成将向敌盘投掷冰霜陨石！";

      renderFinishBar(refs, room, g);
      renderEvents(refs.historyList, g.events, "星核已生成，任意方向滑动开始合成。");
    }

    /* ========================================================================
       GAME 5: DOUDIZHU (斗地主 · 3p Multi)
       ======================================================================== */

    function mountDoudizhuBody(refs) {
      const topBanner = el("div", "v13a-ddz-top");
      const opponentsRow = el("div", "v13a-ddz-opponents");
      const tableBox = el("div", "v13a-ddz-table");
      const statusBar = el("div", "v13a-status-bar");
      const statusText = el("span", "v13a-status-text");
      statusBar.appendChild(statusText);

      const handWrap = el("div", "v13a-ddz-hand-wrap");
      const mySeatBar = el("div", "v13a-ddz-seat-head");
      const actionsBar = el("div", "v13a-ddz-actions");
      const handRow = el("div", "v13a-ddz-hand");
      handWrap.append(mySeatBar, actionsBar, handRow);

      refs.activeWrap.append(topBanner, opponentsRow, tableBox, statusBar, handWrap);
      refs.ddz = { topBanner, opponentsRow, tableBox, statusBar, statusText, handWrap, mySeatBar, actionsBar, handRow };
    }

    function renderDoudizhu() {
      const room = host.getRoom();
      if (!room || room.game_type !== "doudizhu") return;
      const refs = ensureShell(
        "doudizhu",
        "星穹斗地主",
        "三人经典牌局 · 叫分抢地主、底牌明示、炸弹王炸倍增与一键提示",
        mountDoudizhuBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;

      // Prune selected card IDs that are no longer in viewer hand
      const myHand = Array.isArray(g?.my_hand) ? g.my_hand : [];
      const handIdSet = new Set(myHand.map((c) => String(c.id)));
      Array.from(ddzSelectedIds).forEach((id) => {
        if (!handIdSet.has(id)) ddzSelectedIds.delete(id);
      });

      const key = JSON.stringify({
        isSetup,
        vis: visitorsSig(room),
        opts: setupOpts.doudizhu,
        seq: g?.seq,
        phase: g?.phase,
        cur: g?.current_seat_id,
        can: g?.can_act,
        fin: g?.finished,
        hb: g?.highest_bid,
        mul: g?.multiplier,
        tp: g?.table_play?.cards?.map((c) => c.id).join(",") || "",
        hand: myHand.map((c) => c.id).join(","),
        sel: Array.from(ddzSelectedIds).sort(),
        busy,
      });
      if (renderKeys.doudizhu === key) return;
      renderKeys.doudizhu = key;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        setPills(refs.pillsEl, [{ text: "3人牌局大厅", cls: "is-gold" }]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v13a-setup-hero");
        hero.append(
          el("h3", "", "斗地主牌桌大厅（3 人）"),
          el("p", "", "支持单人配 2 位 AI 速开，或与好友同桌联机配合对抗地主。")
        );
        const optGrp = el("div", "v13a-opt-group");
        optGrp.appendChild(el("div", "v13a-opt-label", "AI 自动补位"));
        const seg = el("div", "v13a-seg-row");
        [
          [true, "✦ 开启 AI 补位至 3 人"],
          [false, "仅限 3 位真人开局"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.doudizhu.fill_ai === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.doudizhu.fill_ai = val;
            renderKeys.doudizhu = "";
            renderDoudizhu();
          });
          seg.appendChild(btn);
        });
        optGrp.appendChild(seg);

        refs.setupWrap.append(
          hero,
          optGrp,
          buildLobbySeatsBlock(room, 3, setupOpts.doudizhu.fill_ai, 3),
          buildSetupFooter(room, "doudizhu", {
            isMulti: true,
            minPlayers: 3,
            fillAi: setupOpts.doudizhu.fill_ai,
            startLabel: "发牌开局",
          })
        );
        return;
      }

      // Dramatic bomb / rocket banner detection
      const seqNum = Number(g.seq || 0);
      if (seqNum > ddzLastFxSeq) {
        ddzLastFxSeq = seqNum;
        const fxType = String(g.last_fx?.type || g.table_play?.type || "").toLowerCase();
        const fxLbl = String(g.table_play?.label || g.last_fx?.label || "");
        if (fxType.includes("rocket") || fxLbl.includes("王炸")) {
          flashStageBanner("✦ 双王轰顶 · 王炸翻倍！ ✦", 2800);
          getSfx().capture?.();
        } else if (fxType.includes("bomb") || fxLbl.includes("炸弹")) {
          flashStageBanner("✦ 炸弹震场 · 倍率 ×2！ ✦", 2600);
          getSfx().capture?.();
        }
      }

      const phaseLabel = g.phase === "bidding" ? "叫地主阶段" : g.phase === "finished" ? "牌局结算" : "出牌交锋";
      const pills = [
        { text: phaseLabel, cls: "is-gold" },
        { text: `倍率 ×${Number(g.multiplier || 1)}`, cls: Number(g.multiplier || 1) >= 4 ? "is-danger" : "is-info" },
      ];
      if (Number(g.bomb_count || 0) > 0) pills.push({ text: `炸弹 ×${g.bomb_count}`, cls: "is-danger" });
      if (g.spring) pills.push({ text: "春天 ×2", cls: "is-gold" });
      setPills(refs.pillsEl, pills);

      const dRefs = refs.ddz;

      // Top Landlord Bottom 3 Cards Banner
      dRefs.topBanner.replaceChildren();
      const bWrap = el("div", "v13a-ddz-bottom-wrap");
      const bottomCards = Array.isArray(g.bottom_cards) ? g.bottom_cards : [];
      const landlordSeat = (g.seats || []).find((s) => s.seat_id === g.landlord_seat_id);
      bWrap.appendChild(
        el(
          "span",
          "v13a-ddz-bottom-label",
          landlordSeat ? `地主底牌（${landlordSeat.name}）：` : "地主底牌（叫分后明示）："
        )
      );
      const bRow = el("div", "v13a-ddz-bottom-cards");
      if (bottomCards.length > 0) {
        bottomCards.forEach((c) => bRow.appendChild(createDdzCardEl(c, { mini: true })));
      } else {
        for (let i = 0; i < 3; i += 1) {
          bRow.appendChild(createDdzCardEl(null, { mini: true, back: true }));
        }
      }
      bWrap.appendChild(bRow);

      const rightBadges = el("div", "v13a-pills");
      rightBadges.appendChild(el("span", "v13a-pill is-gold", `最高叫分 ${Number(g.highest_bid || 0)}`));
      if (g.spring) rightBadges.appendChild(el("span", "v13a-pill is-danger", "春天！"));
      dRefs.topBanner.append(bWrap, rightBadges);

      // Arrange 3 seats relative to viewer
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const myIdx = seats.findIndex((s) => s.seat_id === g.viewer_seat_id);
      const mySeat = myIdx >= 0 ? seats[myIdx] : null;
      const oppSeats = myIdx >= 0
        ? [seats[(myIdx + 2) % seats.length], seats[(myIdx + 1) % seats.length]].filter(Boolean)
        : seats;

      dRefs.opponentsRow.replaceChildren();
      oppSeats.forEach((seat) => {
        const card = el("div", "v13a-ddz-seat");
        if (seat.is_current && !g.finished) card.classList.add("is-current");
        if (seat.role === "landlord") card.classList.add("is-landlord");

        const head = el("div", "v13a-ddz-seat-head");
        const roleTxt = seat.role === "landlord" ? "♛ 地主" : seat.role === "farmer" ? "✦ 农民" : "待定";
        head.append(
          el("span", "v13a-ddz-seat-name", `${seat.name}${seat.is_ai ? " [AI]" : ""}`),
          el("span", `v13a-pill${seat.role === "landlord" ? " is-gold" : ""}`, roleTxt)
        );

        const metaRow = el("div", "v13a-ddz-seat-head");
        const cnt = Number(seat.hand_count ?? 0);
        metaRow.appendChild(el("span", `v13a-ddz-count${cnt <= 2 && !g.finished ? " is-low" : ""}`, `余 ${cnt} 张`));
        if (g.finished && typeof seat.score_delta === "number") {
          const sign = seat.score_delta >= 0 ? "+" : "";
          metaRow.appendChild(
            el("span", `v13a-pill ${seat.score_delta >= 0 ? "is-emerald" : "is-danger"}`, `${sign}${seat.score_delta} 分`)
          );
        } else if (g.phase === "bidding" && seat.bid !== null && seat.bid !== undefined) {
          metaRow.appendChild(el("span", "v13a-pill is-info", seat.bid === 0 ? "不叫" : `叫 ${seat.bid} 分`));
        } else if (seat.passed) {
          metaRow.appendChild(el("span", "v13a-pill", "不出"));
        }

        const miniPlay = el("div", "v13a-ddz-mini-play");
        if (seat.last_play && Array.isArray(seat.last_play.cards) && seat.last_play.cards.length) {
          seat.last_play.cards.slice(0, 8).forEach((c) => miniPlay.appendChild(createDdzCardEl(c, { mini: true })));
          if (seat.last_play.label) {
            miniPlay.appendChild(el("span", "v13a-pill is-gold", seat.last_play.label));
          }
        } else if (seat.last_action) {
          miniPlay.appendChild(el("span", "v13a-subtitle", seat.last_action));
        }

        card.append(head, metaRow, miniPlay);
        dRefs.opponentsRow.appendChild(card);
      });

      // Center Table Arena
      dRefs.tableBox.replaceChildren();
      if (g.phase === "bidding") {
        dRefs.tableBox.append(
          el("div", "v13a-ddz-play-label", "✦ 叫分定地主 ✦"),
          el("div", "v13a-subtitle", g.summary || "请依次叫分（0–3 分），最高分者成为地主并获得 3 张底牌。")
        );
      } else if (g.table_play && Array.isArray(g.table_play.cards) && g.table_play.cards.length) {
        const owner = seats.find((s) => s.seat_id === g.table_play.seat_id);
        dRefs.tableBox.appendChild(
          el("div", "v13a-ddz-play-label", `${owner ? owner.name : "桌面牌权"} · ${g.table_play.label || g.table_play.type || "出牌"}`)
        );
        const cardsRow = el("div", "v13a-ddz-play-cards");
        g.table_play.cards.forEach((c) => cardsRow.appendChild(createDdzCardEl(c)));
        dRefs.tableBox.appendChild(cardsRow);
      } else {
        dRefs.tableBox.append(
          el("div", "v13a-ddz-play-label", "牌桌清空 · 自由出牌回合"),
          el("div", "v13a-subtitle", g.summary || "当前轮次握有领出权，可打出任意合法牌型。")
        );
      }

      // Status bar
      dRefs.statusBar.classList.toggle("is-turn", Boolean(g.can_act && !g.finished));
      dRefs.statusText.textContent = g.summary || (
        g.can_act ? "轮到你行动！" : "等待其他牌手出牌…"
      );

      // Viewer seat & hand
      dRefs.mySeatBar.replaceChildren();
      if (mySeat) {
        const roleTxt = mySeat.role === "landlord" ? "♛ 地主（我）" : mySeat.role === "farmer" ? "✦ 农民（我）" : "我方席位";
        dRefs.mySeatBar.append(
          el("span", "v13a-ddz-seat-name", `${mySeat.name} · 余 ${myHand.length} 张`),
          el("span", `v13a-pill${mySeat.role === "landlord" ? " is-gold" : ""}`, roleTxt)
        );
        if (g.finished && typeof mySeat.score_delta === "number") {
          const sign = mySeat.score_delta >= 0 ? "+" : "";
          dRefs.mySeatBar.appendChild(
            el("span", `v13a-pill ${mySeat.score_delta >= 0 ? "is-emerald" : "is-danger"}`, `${sign}${mySeat.score_delta} 分`)
          );
        }
      } else {
        dRefs.mySeatBar.appendChild(el("span", "v13a-subtitle", "你正在观众席观战本局斗地主（玩家手牌严格保密）。"));
      }

      // Viewer Actions Bar
      dRefs.actionsBar.replaceChildren();
      if (mySeat && !g.finished) {
        if (g.phase === "bidding" && g.can_act) {
          const legalBids = new Set(Array.isArray(g.legal_bids) ? g.legal_bids.map(Number) : [0, 1, 2, 3]);
          [
            [0, "不叫"],
            [1, "1 分"],
            [2, "2 分"],
            [3, "3 分 · 抢地主"],
          ].forEach(([score, lbl]) => {
            const btn = el("button", `v13a-btn${score === 3 ? " is-primary" : score > 0 ? " is-gold" : ""}`, lbl);
            btn.type = "button";
            btn.disabled = busy || !legalBids.has(score);
            btn.addEventListener("click", () => {
              getSfx().chime?.();
              sendV13Action({ action: "bid", score }, "叫分失败");
            });
            dRefs.actionsBar.appendChild(btn);
          });
        } else if (g.phase === "playing" && g.can_act) {
          const hintBtn = el("button", "v13a-btn is-gold", "✦ 提示出牌");
          hintBtn.type = "button";
          hintBtn.disabled = busy;
          hintBtn.addEventListener("click", () => {
            const hints = Array.isArray(g.hint_cards) ? g.hint_cards.map(String) : [];
            if (!hints.length) {
              host.showToast(g.can_pass ? "暂无更大牌型，可点击「不出」" : "请选择合法牌型出牌");
              return;
            }
            ddzSelectedIds = new Set(hints);
            getSfx().chime?.();
            renderKeys.doudizhu = "";
            renderDoudizhu();
          });

          const clearBtn = el("button", "v13a-btn is-sm", "重选");
          clearBtn.type = "button";
          clearBtn.disabled = busy || ddzSelectedIds.size === 0;
          clearBtn.addEventListener("click", () => {
            ddzSelectedIds.clear();
            renderKeys.doudizhu = "";
            renderDoudizhu();
          });

          const passBtn = el("button", "v13a-btn", "不出");
          passBtn.type = "button";
          passBtn.disabled = busy || !g.can_pass;
          passBtn.addEventListener("click", () => {
            ddzSelectedIds.clear();
            getSfx().flip?.();
            sendV13Action({ action: "pass" }, "过牌失败");
          });

          const playBtn = el(
            "button",
            "v13a-btn is-primary",
            ddzSelectedIds.size > 0 ? `出牌 (${ddzSelectedIds.size})` : "出牌"
          );
          playBtn.type = "button";
          playBtn.disabled = busy || ddzSelectedIds.size === 0;
          playBtn.addEventListener("click", () => {
            const ids = Array.from(ddzSelectedIds);
            if (!ids.length) return;
            getSfx().wood?.();
            sendV13Action({ action: "play", card_ids: ids }, "出牌不合法").then((res) => {
              if (res) ddzSelectedIds.clear();
            });
          });

          dRefs.actionsBar.append(hintBtn, clearBtn, passBtn, playBtn);
        } else {
          dRefs.actionsBar.appendChild(el("span", "v13a-subtitle", "等待当前行动牌手出牌…"));
        }
      }

      // Fan-laid selectable player hand
      dRefs.handRow.replaceChildren();
      if (myHand.length > 0) {
        myHand.forEach((card) => {
          const cid = String(card.id);
          const isSel = ddzSelectedIds.has(cid);
          const btn = createDdzCardEl(card, { interactive: true, selected: isSel });
          btn.addEventListener("pointerdown", (ev) => {
            if (ev.button !== 0 || g.finished) return;
            ddzDragSelecting = true;
            ddzDragMode = !ddzSelectedIds.has(cid);
            if (ddzDragMode) ddzSelectedIds.add(cid);
            else ddzSelectedIds.delete(cid);
            getSfx().flip?.();
            renderKeys.doudizhu = "";
            renderDoudizhu();
          });
          btn.addEventListener("pointerenter", () => {
            if (!ddzDragSelecting || g.finished) return;
            const changed = ddzDragMode ? !ddzSelectedIds.has(cid) : ddzSelectedIds.has(cid);
            if (!changed) return;
            if (ddzDragMode) ddzSelectedIds.add(cid);
            else ddzSelectedIds.delete(cid);
            renderKeys.doudizhu = "";
            renderDoudizhu();
          });
          dRefs.handRow.appendChild(btn);
        });
      } else if (mySeat && g.finished) {
        dRefs.handRow.appendChild(el("span", "v13a-pill is-gold", "手牌已全部出完！"));
      }

      renderFinishBar(refs, room, g, g.winner_label || "斗地主牌局收官", g.summary);
      renderEvents(refs.historyList, g.events, "发牌完毕，等待叫地主。");
    }

    /* ========================================================================
       GAME 6: STARLIGHT MAHJONG (星穹麻将 · 2–4p Multi)
       ======================================================================== */

    function mountMahjongBody(refs) {
      const telemetry = el("div", "v13a-mj-telemetry");
      const opponents = el("div", "v13a-mj-opponents");
      const centerDiscard = el("div", "v13a-mj-center-discard");
      const tenpaiStrip = el("div", "v13a-mj-tenpai-strip");
      tenpaiStrip.hidden = true;
      const callBar = el("div", "v13a-mj-call-bar");
      callBar.hidden = true;
      const fanCard = el("div", "v13a-mj-fan-card");
      fanCard.hidden = true;

      const myPanel = el("div", "v13a-mj-hand-panel");
      const myHeader = el("div", "v13a-mj-seat-head");
      const myMelds = el("div", "v13a-mj-melds");
      const myRiver = el("div", "v13a-mj-river");
      const myHandRow = el("div", "v13a-mj-hand-tiles");
      const myDiscardBar = el("div", "v13a-ddz-actions");
      myPanel.append(myHeader, myMelds, myRiver, myHandRow, myDiscardBar);

      refs.activeWrap.append(telemetry, opponents, centerDiscard, tenpaiStrip, callBar, fanCard, myPanel);
      refs.mj = {
        telemetry, opponents, centerDiscard, tenpaiStrip, callBar, fanCard,
        myPanel, myHeader, myMelds, myRiver, myHandRow, myDiscardBar,
      };
    }

    function renderMahjongMelds(container, melds) {
      container.replaceChildren();
      const list = Array.isArray(melds) ? melds : [];
      container.hidden = list.length === 0;
      list.forEach((m) => {
        const grp = el("div", "v13a-mj-meld-group");
        const tagTxt = m.type === "chi" ? "吃" : m.type === "pon" ? "碰" : m.type === "kan" ? "杠" : "副";
        grp.appendChild(el("span", "v13a-pill is-gold", tagTxt));
        (Array.isArray(m.tiles) ? m.tiles : []).forEach((t) => {
          grp.appendChild(createMahjongTileEl(t, { mini: true }));
        });
        container.appendChild(grp);
      });
    }

    function renderMahjongRiver(container, discards, latestTileId) {
      container.replaceChildren();
      const list = Array.isArray(discards) ? discards : [];
      if (!list.length) {
        container.appendChild(el("span", "v13a-history-empty", "牌河尚空"));
        return;
      }
      list.forEach((t) => {
        const tid = typeof t === "object" ? String(t.id || "") : "";
        container.appendChild(
          createMahjongTileEl(t, { mini: true, latest: Boolean(latestTileId && tid && tid === latestTileId) })
        );
      });
    }

    function renderMahjong() {
      const room = host.getRoom();
      if (!room || room.game_type !== "mahjong") return;
      const refs = ensureShell(
        "mahjong",
        "星穹麻将",
        "2–4 人星光雀桌 · 吃碰杠立直、实时听牌待张与终局番型计分",
        mountMahjongBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;

      const myHand = Array.isArray(g?.my_hand) ? g.my_hand : [];
      if (mjSelectedTileId && !myHand.some((t) => String(t.id) === mjSelectedTileId)) {
        mjSelectedTileId = "";
      }
      const avail = Array.isArray(g?.available_actions) ? g.available_actions : [];
      const riichiAct = avail.find((a) => a.type === "riichi");
      if (!riichiAct) mjRiichiMode = false;

      const key = JSON.stringify({
        isSetup,
        vis: visitorsSig(room),
        opts: setupOpts.mahjong,
        seq: g?.seq,
        phase: g?.phase,
        cur: g?.current_seat_id,
        can: g?.can_act,
        fin: g?.finished,
        wall: g?.wall_remaining,
        hand: myHand.map((t) => t.id).join(","),
        drawn: g?.my_drawn_tile_id || "",
        waits: (g?.my_tenpai_waits || []).join(","),
        avail: avail.map((a) => `${a.type}:${a.label || ""}`).join("|"),
        sel: mjSelectedTileId,
        riichi: mjRiichiMode,
        busy,
      });
      if (renderKeys.mahjong === key) return;
      renderKeys.mahjong = key;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        setPills(refs.pillsEl, [{ text: "星穹雀桌大厅", cls: "is-gold" }]);
        refs.finishBar.hidden = true;
        refs.setupWrap.replaceChildren();
        const hero = el("div", "v13a-setup-hero");
        hero.append(
          el("h3", "", "雀桌人数与 AI 补位"),
          el("p", "", "2 人局轻快高番对决，3–4 人局体验完整东/南/西/北风位与吃碰杠博弈。")
        );

        const cntGrp = el("div", "v13a-opt-group");
        cntGrp.appendChild(el("div", "v13a-opt-label", "目标座位数"));
        const cntRow = el("div", "v13a-seg-row");
        [2, 3, 4].forEach((n) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.mahjong.target_players === n ? " is-active" : ""}`, `${n} 人雀局`);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.mahjong.target_players = n;
            renderKeys.mahjong = "";
            renderMahjong();
          });
          cntRow.appendChild(btn);
        });
        cntGrp.appendChild(cntRow);

        const aiGrp = el("div", "v13a-opt-group");
        aiGrp.appendChild(el("div", "v13a-opt-label", "AI 自动补位"));
        const aiRow = el("div", "v13a-seg-row");
        [
          [true, "✦ 开启 AI 补足空位"],
          [false, "仅限真人玩家开局"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v13a-seg-btn${setupOpts.mahjong.fill_ai === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.mahjong.fill_ai = val;
            renderKeys.mahjong = "";
            renderMahjong();
          });
          aiRow.appendChild(btn);
        });
        aiGrp.appendChild(aiRow);

        refs.setupWrap.append(
          hero,
          cntGrp,
          aiGrp,
          buildLobbySeatsBlock(room, setupOpts.mahjong.target_players, setupOpts.mahjong.fill_ai, 2),
          buildSetupFooter(room, "mahjong", {
            isMulti: true,
            minPlayers: 2,
            fillAi: setupOpts.mahjong.fill_ai,
            startLabel: "洗牌开局",
          })
        );
        return;
      }

      // Dramatic FX banner for Ron / Tsumo / Riichi
      const seqNum = Number(g.seq || 0);
      if (seqNum > mjLastFxSeq) {
        mjLastFxSeq = seqNum;
        const fxType = String(g.last_fx?.type || "").toLowerCase();
        if (fxType === "tsumo" || fxType === "ron") {
          flashStageBanner(fxType === "tsumo" ? "✦ 自摸和牌！ ✦" : "✦ 荣和成立！ ✦", 2800);
          getSfx().capture?.();
        } else if (fxType === "riichi") {
          flashStageBanner("✦ 立直宣告 · 一发入魂！ ✦", 2400);
          getSfx().chime?.();
        }
      }

      const phaseMap = { playing: "摸打行牌", claim: "鸣牌响应", finished: "终局算番" };
      setPills(refs.pillsEl, [
        { text: phaseMap[g.phase] || g.phase || "行牌中", cls: g.phase === "claim" ? "is-danger" : "is-gold" },
        { text: `牌山余 ${Number(g.wall_remaining ?? 0)} 张`, cls: "is-info" },
        { text: `第 ${Number(g.round || 1)} 局` },
      ]);

      const mRefs = refs.mj;

      // Top telemetry bar with Dora indicator
      mRefs.telemetry.replaceChildren();
      mRefs.telemetry.appendChild(el("span", "v13a-status-text", g.summary || "星穹麻将进行中"));
      if (g.dora_indicator) {
        const dWrap = el("div", "v13a-mj-dora-wrap");
        dWrap.append(el("span", "", "宝牌指示"), createMahjongTileEl(g.dora_indicator, { mini: true }));
        mRefs.telemetry.appendChild(dWrap);
      }

      // Opponents
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const oppSeats = mySeat ? seats.filter((s) => s.seat_id !== mySeat.seat_id) : seats;
      const latestDiscardId = g.last_discard?.tile?.id ? String(g.last_discard.tile.id) : "";

      mRefs.opponents.replaceChildren();
      oppSeats.forEach((seat) => {
        const card = el("div", `v13a-mj-seat${seat.is_current && !g.finished ? " is-current" : ""}`);
        const head = el("div", "v13a-mj-seat-head");
        const left = el("div", "v13a-chess-player");
        left.append(
          el("span", "v13a-mj-wind", seat.wind || "风"),
          el("span", "v13a-ddz-seat-name", `${seat.name}${seat.is_ai ? " [AI]" : ""}`)
        );
        if (seat.riichi) left.appendChild(el("span", "v13a-mj-riichi-tag", "立直"));
        const right = el("div", "v13a-pills");
        right.append(
          el("span", "v13a-pill is-gold", `${Number(seat.score ?? 25000)} 点`),
          el("span", "v13a-pill", `手牌 ${Number(seat.hand_count ?? 0)}`)
        );
        head.append(left, right);

        const meldsEl = el("div", "v13a-mj-melds");
        renderMahjongMelds(meldsEl, seat.melds);

        const riverEl = el("div", "v13a-mj-river");
        renderMahjongRiver(
          riverEl,
          seat.discards,
          g.last_discard?.seat_id === seat.seat_id ? latestDiscardId : ""
        );

        card.append(head, meldsEl, riverEl);
        mRefs.opponents.appendChild(card);
      });

      // Center latest discard spotlight
      mRefs.centerDiscard.replaceChildren();
      if (g.last_discard?.tile) {
        const dSeat = seats.find((s) => s.seat_id === g.last_discard.seat_id);
        mRefs.centerDiscard.hidden = false;
        mRefs.centerDiscard.append(
          el("span", "", `${dSeat ? `${dSeat.wind || ""}风 ${dSeat.name}` : "最近舍牌"} 打出`),
          createMahjongTileEl(g.last_discard.tile, { mini: true, latest: true })
        );
      } else {
        mRefs.centerDiscard.hidden = true;
      }

      // Live 听牌 Waiting-Tiles Strip
      const waits = Array.isArray(g.my_tenpai_waits) ? g.my_tenpai_waits : [];
      mRefs.tenpaiStrip.hidden = waits.length === 0 || Boolean(g.finished);
      if (waits.length > 0 && !g.finished) {
        mRefs.tenpaiStrip.replaceChildren();
        mRefs.tenpaiStrip.appendChild(el("span", "", "✦ 听牌待张："));
        waits.forEach((code) => {
          mRefs.tenpaiStrip.appendChild(createMahjongTileEl(code, { mini: true }));
        });
      }

      // Action Call Bar (胡 / 自摸 / 立直 / 杠 / 碰 / 吃 / 过)
      mRefs.callBar.replaceChildren();
      const showCallBar = !g.finished && (avail.length > 0 || mjRiichiMode);
      mRefs.callBar.hidden = !showCallBar;
      if (showCallBar) {
        if (mjRiichiMode) {
          mRefs.callBar.appendChild(el("span", "v13a-promo-label", "立直模式：请点击一张手牌打出并宣告立直"));
          const cancelBtn = el("button", "v13a-btn is-sm", "取消立直");
          cancelBtn.type = "button";
          cancelBtn.addEventListener("click", () => {
            mjRiichiMode = false;
            renderKeys.mahjong = "";
            renderMahjong();
          });
          mRefs.callBar.appendChild(cancelBtn);
        } else {
          avail.forEach((act) => {
            const t = String(act.type || "");
            const defaultLabels = {
              tsumo: "自摸和牌",
              ron: "荣和",
              riichi: "立直",
              kan: "杠",
              pon: "碰",
              chi: "吃",
              pass: "过",
            };
            const btnCls = (t === "tsumo" || t === "ron")
              ? "v13a-btn is-primary"
              : (t === "riichi" ? "v13a-btn is-danger" : (t === "pass" ? "v13a-btn" : "v13a-btn is-gold"));
            const btn = el("button", btnCls, act.label || defaultLabels[t] || t);
            btn.type = "button";
            btn.disabled = busy;
            btn.addEventListener("click", () => {
              if (t === "riichi") {
                const candIds = Array.isArray(act.tiles) ? act.tiles.map(String) : [];
                if (mjSelectedTileId && (!candIds.length || candIds.includes(mjSelectedTileId))) {
                  const tid = mjSelectedTileId;
                  mjSelectedTileId = "";
                  mjRiichiMode = false;
                  getSfx().chime?.();
                  sendV13Action({ action: "riichi", tile_id: tid }, "立直失败");
                } else {
                  mjRiichiMode = true;
                  getSfx().chime?.();
                  renderKeys.mahjong = "";
                  renderMahjong();
                }
                return;
              }
              if (t === "chi") {
                const tileIds = Array.isArray(act.tile_ids) ? act.tile_ids : (Array.isArray(act.tiles) ? act.tiles : []);
                getSfx().wood?.();
                sendV13Action({ action: "chi", tile_ids: tileIds }, "吃牌失败");
                return;
              }
              if (t === "kan") {
                let code = act.code ? String(act.code) : "";
                if (!code && Array.isArray(act.tiles) && act.tiles.length) {
                  const first = String(act.tiles[0]);
                  const matched = myHand.find((x) => String(x.id) === first || String(x.code) === first);
                  code = matched ? String(matched.code) : first;
                }
                getSfx().wood?.();
                sendV13Action({ action: "kan", code }, "杠牌失败");
                return;
              }
              if (t === "tsumo" || t === "ron") getSfx().capture?.();
              else if (t === "pass") getSfx().flip?.();
              else getSfx().wood?.();
              sendV13Action({ action: t }, "鸣牌操作失败");
            });
            mRefs.callBar.appendChild(btn);
          });
        }
      }

      // Finished Fan Breakdown Card
      const wh = g.winning_hand;
      mRefs.fanCard.hidden = !(g.finished && wh);
      if (g.finished && wh) {
        mRefs.fanCard.replaceChildren();
        const winSeat = seats.find((s) => s.seat_id === wh.seat_id);
        mRefs.fanCard.appendChild(
          el("div", "v13a-finish-title", `✦ 和牌赏析 · ${winSeat ? winSeat.name : "胜者"}`)
        );

        const winTilesRow = el("div", "v13a-mj-hand-tiles");
        (Array.isArray(wh.tiles) ? wh.tiles : []).forEach((t) => {
          winTilesRow.appendChild(createMahjongTileEl(t, { mini: true }));
        });
        if (wh.win_tile) {
          winTilesRow.appendChild(createMahjongTileEl(wh.win_tile, { mini: true, drawn: true, latest: true }));
        }
        mRefs.fanCard.appendChild(winTilesRow);

        if (Array.isArray(wh.melds) && wh.melds.length) {
          const wMelds = el("div", "v13a-mj-melds");
          renderMahjongMelds(wMelds, wh.melds);
          mRefs.fanCard.appendChild(wMelds);
        }

        const fanList = el("div", "v13a-mj-fan-list");
        (Array.isArray(wh.fans) ? wh.fans : []).forEach((f) => {
          fanList.appendChild(el("span", "v13a-mj-fan-row", `${f.name || "役种"} · ${Number(f.han || 1)} 番`));
        });
        mRefs.fanCard.appendChild(fanList);
        mRefs.fanCard.appendChild(
          el("div", "v13a-mj-fan-total", `合计 ${Number(wh.total_han || 0)} 番 ｜ 得点 +${Number(wh.points || 0)}`)
        );
      }

      // Viewer own seat panel & hand
      mRefs.myPanel.hidden = !mySeat;
      if (mySeat) {
        mRefs.myHeader.replaceChildren();
        const left = el("div", "v13a-chess-player");
        left.append(
          el("span", "v13a-mj-wind", mySeat.wind || "东"),
          el("span", "v13a-ddz-seat-name", `${mySeat.name}（我方）`)
        );
        if (mySeat.riichi) left.appendChild(el("span", "v13a-mj-riichi-tag", "立直中"));
        const right = el("div", "v13a-pills");
        right.appendChild(el("span", "v13a-pill is-gold", `${Number(mySeat.score ?? 25000)} 点`));
        mRefs.myHeader.append(left, right);

        renderMahjongMelds(mRefs.myMelds, mySeat.melds);
        renderMahjongRiver(
          mRefs.myRiver,
          mySeat.discards,
          g.last_discard?.seat_id === mySeat.seat_id ? latestDiscardId : ""
        );

        // Sort hand so drawn tile is placed cleanly at the right with visual offset
        const drawnId = g.my_drawn_tile_id ? String(g.my_drawn_tile_id) : "";
        const regularTiles = [];
        let drawnTile = null;
        myHand.forEach((t) => {
          if (drawnId && String(t.id) === drawnId && !drawnTile) drawnTile = t;
          else regularTiles.push(t);
        });
        const orderedHand = drawnTile ? [...regularTiles, drawnTile] : regularTiles;

        const canDiscardNow = Boolean(!g.finished && g.phase === "playing" && g.can_act);
        const riichiCandidates = new Set(
          riichiAct && Array.isArray(riichiAct.tiles) ? riichiAct.tiles.map(String) : []
        );

        mRefs.myHandRow.replaceChildren();
        orderedHand.forEach((t) => {
          const tid = String(t.id);
          const isDrawn = Boolean(drawnTile && tid === drawnId);
          const isSel = mjSelectedTileId === tid;
          const isRiichiCand = mjRiichiMode && (riichiCandidates.size === 0 || riichiCandidates.has(tid) || riichiCandidates.has(String(t.code)));
          const tileBtn = createMahjongTileEl(t, {
            clickable: canDiscardNow,
            selected: isSel,
            drawn: isDrawn,
            riichiCand: isRiichiCand,
          });
          if (canDiscardNow) {
            tileBtn.addEventListener("click", () => {
              if (busy) return;
              if (mjRiichiMode) {
                if (riichiCandidates.size > 0 && !riichiCandidates.has(tid) && !riichiCandidates.has(String(t.code))) {
                  host.showToast("打该张牌无法听牌立直，请选择红框标记的手牌");
                  return;
                }
                mjRiichiMode = false;
                mjSelectedTileId = "";
                getSfx().chime?.();
                sendV13Action({ action: "riichi", tile_id: tid }, "立直失败");
                return;
              }
              if (mjSelectedTileId === tid) {
                mjSelectedTileId = "";
                getSfx().wood?.();
                sendV13Action({ action: "discard", tile_id: tid }, "出牌失败");
              } else {
                mjSelectedTileId = tid;
                getSfx().flip?.();
                renderKeys.mahjong = "";
                renderMahjong();
              }
            });
          }
          mRefs.myHandRow.appendChild(tileBtn);
        });

        mRefs.myDiscardBar.replaceChildren();
        if (canDiscardNow) {
          const selTile = orderedHand.find((t) => String(t.id) === mjSelectedTileId);
          const discardBtn = el(
            "button",
            "v13a-btn is-primary",
            selTile ? `打出【${parseMahjongTile(selTile).label}】` : "点击手牌选中（再点一次打出）"
          );
          discardBtn.type = "button";
          discardBtn.disabled = busy || !selTile;
          discardBtn.addEventListener("click", () => {
            if (!selTile) return;
            const tid = String(selTile.id);
            mjSelectedTileId = "";
            getSfx().wood?.();
            sendV13Action({ action: mjRiichiMode ? "riichi" : "discard", tile_id: tid }, "出牌失败");
            mjRiichiMode = false;
          });
          mRefs.myDiscardBar.appendChild(discardBtn);
        } else if (!g.finished) {
          mRefs.myDiscardBar.appendChild(
            el("span", "v13a-subtitle", g.phase === "claim" ? "等待鸣牌响应…" : "等待其他雀士行牌…")
          );
        }
      }

      renderFinishBar(refs, room, g, g.winner_label || "星穹麻将收官", g.summary);
      renderEvents(refs.historyList, g.events, "配牌完成，东家先行。");
    }

    /* ========================================================================
       Global Input Hooks (Safely Scoped to Active Module A Game)
       ======================================================================== */

    function onGlobalPointerUp(ev) {
      ddzDragSelecting = false;
      if (swipe2048Origin && ev && typeof ev.clientX === "number") {
        const dx = ev.clientX - swipe2048Origin.x;
        const dy = ev.clientY - swipe2048Origin.y;
        swipe2048Origin = null;
        if (Math.max(Math.abs(dx), Math.abs(dy)) >= 26) {
          if (Math.abs(dx) >= Math.abs(dy)) trigger2048Slide(dx > 0 ? "right" : "left");
          else trigger2048Slide(dy > 0 ? "down" : "up");
        }
      }
    }

    function onGlobalPointerCancel() {
      ddzDragSelecting = false;
      swipe2048Origin = null;
    }

    function onGlobalKeyDown(ev) {
      const room = host.getRoom();
      const t = room?.game_type;
      if (!t || !V13_A_GAMES.includes(t)) return;

      const activeTag = String(document.activeElement?.tagName || "").toUpperCase();
      if (activeTag === "INPUT" || activeTag === "TEXTAREA" || activeTag === "SELECT" || document.activeElement?.isContentEditable) {
        return;
      }

      if (t === "game_2048" && room.status === "active" && !room.game?.finished) {
        const keyMap = {
          ArrowUp: "up",
          ArrowDown: "down",
          ArrowLeft: "left",
          ArrowRight: "right",
          w: "up",
          W: "up",
          s: "down",
          S: "down",
          a: "left",
          A: "left",
          d: "right",
          D: "right",
        };
        const dir = keyMap[ev.key];
        if (dir) {
          ev.preventDefault();
          trigger2048Slide(dir);
        }
      } else if (ev.key === "Escape") {
        if (t === "chess" && (chessSelected || chessPromoPending)) {
          chessSelected = null;
          chessPromoPending = null;
          renderKeys.chess = "";
          renderChess();
        } else if (t === "hive" && (hiveSelectedReserve || hiveSelectedCell)) {
          hiveSelectedReserve = "";
          hiveSelectedCell = null;
          renderKeys.hive = "";
          renderHive();
        } else if (t === "mahjong" && (mjRiichiMode || mjSelectedTileId)) {
          mjRiichiMode = false;
          mjSelectedTileId = "";
          renderKeys.mahjong = "";
          renderMahjong();
        }
      }
    }

    window.addEventListener("pointerup", onGlobalPointerUp);
    window.addEventListener("pointercancel", onGlobalPointerCancel);
    window.addEventListener("keydown", onGlobalKeyDown);

    /* ========================================================================
       Public Module Contract
       ======================================================================== */

    function stopAllEffects() {
      window.clearTimeout(fxBannerTimer);
      window.clearTimeout(resignTimer);
      fxBannerTimer = 0;
      resignTimer = 0;
      ddzDragSelecting = false;
      swipe2048Origin = null;
    }

    function redrawActiveCanvas() {
      const t = host.getRoom()?.game_type;
      if (t === "chess") drawChessCanvas();
      else if (t === "go") drawGoCanvas();
      else if (t === "hive") drawHiveCanvas();
    }

    function resetLocalState() {
      stopAllEffects();
      activeMountedGame = "";
      mountedRefs = null;
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });
      chessSelected = null;
      chessHover = null;
      chessPromoPending = null;
      chessResignConfirm = false;
      goHover = null;
      goResignConfirm = false;
      hiveSelectedReserve = "";
      hiveSelectedCell = null;
      hiveHover = null;
      prev2048Human = null;
      swipe2048Origin = null;
      ddzSelectedIds.clear();
      ddzLastFxSeq = 0;
      mjSelectedTileId = "";
      mjRiichiMode = false;
      mjLastFxSeq = 0;
    }

    function render() {
      const room = host.getRoom();
      const t = room?.game_type;
      if (!t || !V13_A_GAMES.includes(t)) {
        stopAllEffects();
        activeMountedGame = "";
        return;
      }
      if (t === "chess") renderChess();
      else if (t === "go") renderGo();
      else if (t === "hive") renderHive();
      else if (t === "game_2048") render2048();
      else if (t === "doudizhu") renderDoudizhu();
      else if (t === "mahjong") renderMahjong();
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

  window.GameCompanionV13A = {
    createModule,
    create: createModule,
  };
})();
