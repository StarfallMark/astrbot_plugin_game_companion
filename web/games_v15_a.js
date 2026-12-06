(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.15.0 — Module A (5 Economy & Tactical Multiplayer Games)
     Starlight Auction · Mini Monopoly · Starlight Settlers · Auto Battler · Starlight Chase
     Strict CSP: ZERO raw HTML injection, ZERO dynamic code execution, ZERO inline styles, ZERO external URLs
     ======================================================================== */

  const V15_A_GAMES = [
    "starlight_auction",
    "mini_monopoly",
    "starlight_settlers",
    "auto_battler",
    "starlight_chase",
  ];

  const GAME_META = {
    starlight_auction: {
      title: "星穹拍卖行",
      kicker: "CONSTELLATION XLIX · AUCTIO SIDERA",
      subtitle: "五大星派 · 四季名画竞拍与画廊博弈",
      desc: "轮流担当拍卖师上拍五大星派名画（公开竞价/暗标/一口价/荷兰式降价），单派满 5 幅即触发当季封盘，前三热派累加升值结算星币！",
      min: 3,
      max: 5,
      def: 4,
      counts: [3, 4, 5],
    },
    mini_monopoly: {
      title: "迷你星际大富翁",
      kicker: "CONSTELLATION L · MONOPOLIUM ASTRORUM",
      subtitle: "24 格环线星图 · 购港建塔与自由交易",
      desc: "掷双骰环游六大星区，收购星港建造 Lv0–3 观星塔、抽取星运奇遇卡、灵活抵押或自由谈判地块交易，15 轮总资产最高者加冕星际大亨！",
      min: 2,
      max: 4,
      def: 4,
      counts: [2, 3, 4],
    },
    starlight_settlers: {
      title: "星海拓荒",
      kicker: "CONSTELLATION LI · COLONIA NEBULAE",
      subtitle: "19 格六角星域 · 丰收采矿与星路扩张",
      desc: "掷 2d6 收获星铁、晶核、以太、星麦与黑曜，铺设星际航道争夺最长星路、建设前哨并升级星穹巨城，率先达成 8 胜利点者称霸星海！",
      min: 2,
      max: 4,
      def: 4,
      counts: [2, 3, 4],
    },
    auto_battler: {
      title: "星穹迷你自走棋",
      kicker: "CONSTELLATION LII · BELLUM STELLARUM",
      subtitle: "5×5 战术星阵 · 五大羁绊与三合一升星",
      desc: "招募 12 位星灵棋子凑齐骑士/法师/狙击/机甲/疗师羁绊，三合一升星、精妙排兵布阵，观赏 60fps 实时星光交锋回放，活到最后夺冠！",
      min: 2,
      max: 4,
      def: 4,
      counts: [2, 3, 4],
    },
    starlight_chase: {
      title: "星海追凶",
      kicker: "CONSTELLATION LIII · VENATIO UMBRAE",
      subtitle: "24 站星海交通网 · 隐身潜行与合围缉凶",
      desc: "1 名隐身星盗对抗星际侦探团！星盗仅在第 3/6/9/12 回合显形并持有暗道票与连动卡；侦探依托交通票线索步步围堵，12 回合内抓获即胜！",
      min: 2,
      max: 5,
      def: 4,
      counts: [2, 3, 4, 5],
    },
  };

  const SEAT_PALETTE = ["#38bdf8", "#f43f5e", "#facc15", "#10b981", "#a855f7"];

  const AUC_TYPE_META = {
    open: { name: "公开竞价", badge: "公开", desc: "轮流加价，价高者得；全员放弃则拍卖师免费收回。" },
    sealed: { name: "暗标竞价", badge: "暗标", desc: "全员同时秘密出价一次，开标前严格保密，价高者得。" },
    fixed: { name: "一口价", badge: "一口价", desc: "拍卖师定价，顺位首位买下成交；无人买则拍卖师自购。" },
    dutch: { name: "荷兰式降价", badge: "荷兰降价", desc: "从高价起步，拍卖师逐轮降 5 星币，首位抢拍即成交。" },
  };

  const SET_RES_ORDER = ["ore", "crystal", "ether", "grain", "obsidian"];
  const SET_RES_META = {
    ore: { name: "星铁", short: "铁", icon: "⛏", color: "#94a3b8", darkFill: "#2a3548", lightFill: "#cfd8e3" },
    crystal: { name: "晶核", short: "晶", icon: "💎", color: "#38bdf8", darkFill: "#123855", lightFill: "#bae6fd" },
    ether: { name: "以太", short: "醚", icon: "✨", color: "#a855f7", darkFill: "#331a54", lightFill: "#e9d5ff" },
    grain: { name: "星麦", short: "麦", icon: "🌾", color: "#facc15", darkFill: "#4a3a10", lightFill: "#fef08a" },
    obsidian: { name: "黑曜", short: "曜", icon: "🪨", color: "#f43f5e", darkFill: "#4a1728", lightFill: "#fecdd3" },
    void: { name: "虚空星渊", short: "渊", icon: "🕳", color: "#475569", darkFill: "#0b1121", lightFill: "#cbd5e1" },
  };

  const AB_SYN_ICONS = {
    knight: "🛡",
    mage: "✦",
    sniper: "◎",
    mech: "⚙",
    healer: "✚",
  };

  const AB_SYN_COLORS = {
    knight: "#f59e0b",
    mage: "#a855f7",
    sniper: "#38bdf8",
    mech: "#94a3b8",
    healer: "#10b981",
  };

  const CHASE_TICKET_META = {
    rail: { name: "星轨", color: "#d4ae64", lightColor: "#9c7124" },
    warp: { name: "跃迁", color: "#38bdf8", lightColor: "#0284c7" },
    shadow: { name: "暗道", color: "#a855f7", lightColor: "#7e22ce" },
  };

  /* ---------- Pure CSP-Safe Helpers ---------- */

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

  function seatColorForIndex(idx) {
    return SEAT_PALETTE[Math.abs(Number(idx) || 0) % SEAT_PALETTE.length];
  }

  function seatIndexMap(seats) {
    const m = {};
    (seats || []).forEach((s, i) => { m[s.seat_id] = i; });
    return m;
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

  function drawHexPolygon(ctx, cx, cy, r) {
    ctx.beginPath();
    for (let k = 0; k < 6; k += 1) {
      const ang = ((60 * k - 30) * Math.PI) / 180;
      const x = cx + Math.cos(ang) * r;
      const y = cy + Math.sin(ang) * r;
      if (k === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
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

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let celebratedKey = "";
    let shell = null;

    const lobbyOpts = {
      starlight_auction: { fill_ai: true, target_players: 4 },
      mini_monopoly: { fill_ai: true, target_players: 4 },
      starlight_settlers: { fill_ai: true, target_players: 4 },
      auto_battler: { fill_ai: true, target_players: 4 },
      starlight_chase: { fill_ai: true, target_players: 4 },
    };

    const renderKeys = {
      starlight_auction: "",
      mini_monopoly: "",
      starlight_settlers: "",
      auto_battler: "",
      starlight_chase: "",
    };

    // --- 1. Starlight Auction local state ---
    let aucSelectedCardId = "";
    let aucFixedPrice = 15;
    let aucDutchStart = 30;
    let aucBidInput = 1;
    let aucStateSig = "";

    // --- 2. Mini Monopoly local state ---
    let monoSelectedTileId = 0;
    let monoSeqSig = "";
    let monoManageOpen = false;
    let monoTradeOpen = false;
    let monoTradeTarget = "";
    let monoOfferCoins = 0;
    let monoReqCoins = 0;
    let monoOfferTiles = [];
    let monoReqTiles = [];

    // --- 3. Starlight Settlers local state ---
    const SET_W = 640;
    const SET_H = 540;
    let setBuildMode = "none"; // "none" | "lane" | "outpost" | "city"
    let setHoverId = -1;
    let setBankOpen = false;
    let setBankGive = "";
    let setBankRecv = "crystal";
    let setTradeOpen = false;
    let setTradeTarget = "";
    let setTradeGive = { ore: 0, crystal: 0, ether: 0, grain: 0, obsidian: 0 };
    let setTradeWant = { ore: 0, crystal: 0, ether: 0, grain: 0, obsidian: 0 };
    let setTurnSig = "";

    // --- 4. Auto Battler local state & 60fps replay engine ---
    const AB_W = 560;
    const AB_H = 448;
    let abSelectedUnitId = "";
    let abHoverCell = null; // { r, c }
    let abReplayIndex = 0;
    let abReplaySpeed = 1;
    let abReplayKey = "";
    let abReplayState = null; // live animation state for 60fps Canvas
    let abLastFrameTs = 0;

    // --- 5. Starlight Chase local state ---
    const CHASE_W = 680;
    const CHASE_H = 460;
    let chaseHoverNode = -1;
    let chasePendingNode = -1; // when multiple ticket types reach same node
    let chaseDoubleMode = false;
    let chaseDoubleStep1 = null; // { node, ticket }
    let chaseShowShadow = true;
    let chaseTurnSig = "";

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function getTheme() {
      if (typeof host?.getTheme === "function") return host.getTheme();
      return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function getStartPayload(gameType) {
      if (!V15_A_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      return { ...opts, options: opts };
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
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
      const curType = host.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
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
      const wids = Array.isArray(g.winner_seat_ids) ? g.winner_seat_ids : [];
      const won = Boolean(
        g.viewer_seat_id &&
        (wids.includes(g.viewer_seat_id) || g.winner === g.viewer_seat_id),
      );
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
        stage.dataset.v15Owner === "v15a" &&
        stage.dataset.v15Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v15Owner = "v15a";
      stage.dataset.v15Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v15a-root v15a-game-${gameType}`);

      const header = el("header", "v15a-header");
      const headerCopy = el("div", "v15a-header-copy");
      headerCopy.append(
        el("span", "v15a-kicker", meta.kicker),
        el("h2", "v15a-title", meta.title),
        el("span", "v15a-subtitle", meta.subtitle),
      );
      const headerPills = el("div", "v15a-pills");
      header.append(headerCopy, headerPills);

      const lobby = el("section", "v15a-lobby");
      const playWrap = el("div", "v15a-play-wrap");

      const finishBanner = el("div", "v15a-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v15a-summary-bar");
      const summaryText = el("span", "v15a-summary-text");
      summaryBar.append(summaryText);

      const body = el("div", "v15a-body");

      const eventsWrap = el("footer", "v15a-events");
      eventsWrap.append(el("div", "v15a-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v15a-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, lobby, playWrap);
      stage.append(root);

      const refs = {};

      if (gameType === "starlight_settlers") {
        refs.seatsBox = el("div", "v15a-seats-strip");
        refs.tradeAlert = el("div", "v15a-card-box is-alert");
        refs.tradeAlert.hidden = true;

        refs.canvasFrame = el("div", "v15a-canvas-frame");
        refs.canvas = el("canvas", "v15a-stage-canvas");
        refs.canvas.width = SET_W;
        refs.canvas.height = SET_H;
        refs.canvasHint = el("div", "v15a-muted");
        refs.canvasFrame.append(refs.canvas, refs.canvasHint);

        refs.legalStrip = el("div", "v15a-card-box is-highlight");
        refs.legalStrip.hidden = true;
        refs.resBox = el("div", "v15a-card-box");
        refs.controlsBox = el("div", "v15a-card-box");
        refs.bankBox = el("div", "v15a-card-box");
        refs.bankBox.hidden = true;
        refs.playerTradeBox = el("div", "v15a-card-box");
        refs.playerTradeBox.hidden = true;

        body.append(
          refs.seatsBox,
          refs.tradeAlert,
          refs.canvasFrame,
          refs.legalStrip,
          refs.resBox,
          refs.controlsBox,
          refs.bankBox,
          refs.playerTradeBox,
        );
        bindSettlersCanvasEvents(refs.canvas);
      } else if (gameType === "auto_battler") {
        refs.seatsBox = el("div", "v15a-seats-strip");
        refs.arenaLayout = el("div", "ab-arena-layout");
        refs.synergyPanel = el("div", "ab-synergy-panel");
        refs.canvasCol = el("div", "v15a-canvas-frame");
        refs.canvas = el("canvas", "v15a-stage-canvas");
        refs.canvas.width = AB_W;
        refs.canvas.height = AB_H;
        refs.canvasHint = el("div", "v15a-muted");
        refs.canvasCol.append(refs.canvas, refs.canvasHint);
        refs.arenaLayout.append(refs.synergyPanel, refs.canvasCol);

        refs.replayBar = el("div", "ab-replay-bar");
        refs.replayBar.hidden = true;
        refs.selectedBar = el("div", "v15a-card-box is-highlight");
        refs.selectedBar.hidden = true;
        refs.benchBox = el("div", "v15a-card-box");
        refs.shopBox = el("div", "v15a-card-box");

        body.append(
          refs.seatsBox,
          refs.arenaLayout,
          refs.replayBar,
          refs.selectedBar,
          refs.benchBox,
          refs.shopBox,
        );
        bindAutoBattlerCanvasEvents(refs.canvas);
      } else if (gameType === "starlight_chase") {
        refs.roleBanner = el("div", "chase-role-banner");
        refs.ribbonBox = el("div", "v15a-card-box");

        refs.canvasFrame = el("div", "v15a-canvas-frame");
        refs.canvas = el("canvas", "v15a-stage-canvas");
        refs.canvas.width = CHASE_W;
        refs.canvas.height = CHASE_H;
        refs.legendRow = el("div", "chase-legend");
        refs.canvasFrame.append(refs.canvas, refs.legendRow);

        refs.actionBox = el("div", "v15a-card-box is-highlight");
        refs.seatsBox = el("div", "v15a-seats-strip");

        body.append(
          refs.roleBanner,
          refs.ribbonBox,
          refs.canvasFrame,
          refs.actionBox,
          refs.seatsBox,
        );
        bindChaseCanvasEvents(refs.canvas);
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
        el("span", "v15a-pill is-gold", `${meta.min}–${meta.max} 人联机`),
        el("span", "v15a-pill", "准备集结"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v15a-lobby-hero");
      hero.append(
        el("div", "v15a-sec-title", `✦ ${meta.title} · 星穹集结厅`),
        el("p", "v15a-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      const seatsBox = el("div", "v15a-card-box");
      const countText = opts.fill_ai
        ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
        : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
      const seatsHead = el("div", "v15a-sec-head");
      seatsHead.append(
        el("h3", "v15a-sec-title", "席位一览"),
        el("span", "v15a-sec-meta", countText),
      );
      const seatsRow = el("div", "v15a-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v15a-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v15a-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
        );
        seatsRow.append(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v15a-seat-chip is-ai");
        const botLbl = i === 0
          ? `${host.botDisplayName?.() || host.botName?.() || "星澜"} · 伴游 AI`
          : `星穹 AI #${i + 1}`;
        chip.append(el("span", "v15a-seat-avatar", "AI"), el("span", "", botLbl));
        seatsRow.append(chip);
      }
      if (!seated.length && !aiCount) {
        seatsRow.append(el("span", "v15a-muted", "等待首位星客入座…"));
      }
      seatsBox.append(seatsHead, seatsRow);
      sh.lobby.append(seatsBox);

      const controls = el("div", "v15a-lobby-controls");

      const aiGroup = el("div", "v15a-ctrl-group");
      aiGroup.append(el("span", "v15a-ctrl-label", "AI 自动补位："));
      const aiBtn = el("button", `v15a-btn v15a-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
      aiBtn.type = "button";
      aiBtn.addEventListener("click", () => {
        opts.fill_ai = !opts.fill_ai;
        getSfx().click?.();
        invalidate(gameType);
        render();
      });
      aiGroup.append(aiBtn);

      const countGroup = el("div", "v15a-ctrl-group");
      countGroup.append(el("span", "v15a-ctrl-label", "目标人数："));
      const seg = el("div", "v15a-seg");
      meta.counts.forEach((n) => {
        const btn = el("button", `v15a-btn v15a-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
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

      const actions = el("div", "v15a-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v15a-btn v15a-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v15a-btn v15a-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(el("span", "v15a-muted", room.player_confirmed ? "入座后即可点击开启对局" : "请先在聊天窗口确认身份后再入座"));
      } else if (!enough) {
        actions.append(el("span", "v15a-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions);
    }

    function winnerHeadline(g) {
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const wids = Array.isArray(g.winner_seat_ids) ? g.winner_seat_ids : [];
      if (g.winner === "detectives") return "✦ 星际侦探团围捕成功！";
      if (g.winner === "thief") return "✦ 隐身星盗成功逃出生天！";
      const winners = seats.filter((s) => wids.includes(s.seat_id));
      if (winners.length === 1) return `♛ ${winners[0].name} 荣膺本局冠军！`;
      if (winners.length > 1) return `♛ ${winners.map((w) => w.name).join("、")} 并列夺魁！`;
      return "✦ 本局圆满收官！";
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const curSeat = seats.find((s) => s.seat_id === g.current_seat_id);
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id);

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v15a-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      if (g.finished) {
        sh.headerPills.append(el("span", "v15a-pill is-gold", "对局已结束"));
      } else if (g.can_act) {
        sh.headerPills.append(el("span", "v15a-pill is-cinnabar", "✦ 轮到你行动"));
      } else if (curSeat) {
        sh.headerPills.append(el("span", "v15a-pill is-info", `当前：${shortName(curSeat.name, 6)}`));
      }
      sh.headerPills.append(
        el("span", "v15a-pill", viewerSeat ? `你的席位：${shortName(viewerSeat.name, 6)}` : "观战席"),
      );

      if (g.finished || room.status === "finished") {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v15a-banner-finish-copy");
        copy.append(
          el("div", "v15a-banner-finish-title", winnerHeadline(g)),
          el("div", "v15a-banner-finish-sub", g.status_text || "点击右侧按钮快速再来一局。"),
        );
        const rematchBtn = el("button", "v15a-btn v15a-btn-primary", "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || !room.is_player;
        rematchBtn.addEventListener("click", () => rematchMatch(gameType));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || "星穹对局进行中…";

      sh.eventsList.replaceChildren();
      const evs = Array.isArray(g.event_log) ? g.event_log.slice(-10).reverse() : [];
      if (!evs.length) {
        sh.eventsList.append(el("span", "v15a-muted", "对局刚刚启幕，暂无动态…"));
      } else {
        evs.forEach((ev) => {
          const txt = typeof ev === "string" ? ev : (ev?.text || "");
          if (txt) sh.eventsList.append(el("div", "v15a-event-row", txt));
        });
      }
    }

    /* ======================================================================
       GAME 1: STARLIGHT AUCTION (星穹拍卖行)
       ====================================================================== */

    function renderStarlightAuction(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.starlight_auction.fill_ai}:${lobbyOpts.starlight_auction.target_players}:${busy}`;
        if (renderKeys.starlight_auction === key) return;
        renderKeys.starlight_auction = key;
        renderLobby(sh, room, "starlight_auction");
        return;
      }

      maybeCelebrate(room, g);

      const seats = Array.isArray(g.seats) ? g.seats : [];
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const myCoins = viewerSeat ? Number(viewerSeat.coins || 0) : 0;
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const activeAuc = g.active_auction || null;

      // Sync bid defaults when auction or seq changes
      const sig = `${g.round}:${g.phase}:${activeAuc?.card?.card_id || ""}:${activeAuc?.highest_bid || 0}:${activeAuc?.asking_price || 0}`;
      if (aucStateSig !== sig) {
        aucStateSig = sig;
        if (activeAuc) {
          if (activeAuc.auction_type === "open") {
            aucBidInput = Math.min(myCoins, (Number(activeAuc.highest_bid) || 0) + 1);
          } else if (activeAuc.auction_type === "sealed") {
            aucBidInput = Math.min(myCoins, 12);
          }
        }
        if (!myHand.some((c) => c.card_id === aucSelectedCardId)) {
          aucSelectedCardId = "";
        }
        aucFixedPrice = clamp(aucFixedPrice, 0, myCoins);
        aucDutchStart = clamp(Math.min(50, Math.max(15, 25 + 5 * (Number(g.round) || 1))), 5, 80);
      }

      const rKey = `play:${g.seq}:${g.viewer_seat_id}:${busy}:${aucSelectedCardId}:${aucBidInput}:${aucFixedPrice}:${aucDutchStart}`;
      if (renderKeys.starlight_auction === rKey) return;
      renderKeys.starlight_auction = rKey;

      renderCommonActiveChrome(sh, room, g, "starlight_auction", [
        { text: `第 ${g.round || 1}/${g.max_rounds || 4} 季`, cls: "is-gold" },
        { text: `余牌 ${g.deck_remaining ?? 0}`, cls: "" },
        viewerSeat ? { text: `星币 ${myCoins}`, cls: "is-emerald" } : null,
      ].filter(Boolean));

      sh.body.replaceChildren();

      // 1. Market Value Board (5 schools × 4 rounds)
      const marketBox = el("div", "v15a-card-box");
      const mHead = el("div", "v15a-sec-head");
      mHead.append(
        el("h3", "v15a-sec-title", "星派市场行情榜（每季单派满 5 幅封盘 · 前三 +30/+20/+10 累计）"),
        el("span", "v15a-sec-meta", `第 ${g.round}/${g.max_rounds} 季`),
      );
      const mGrid = el("div", "auc-market-grid");
      const history = Array.isArray(g.round_history) ? g.round_history : [];
      (g.schools || []).forEach((sc) => {
        const played = Number(sc.played_count || 0);
        const trig = Number(sc.trigger_count || 5);
        const col = el("div", `auc-school-col${played >= trig - 1 ? " is-near-close" : ""}`);
        const top = el("div", "auc-school-head");
        top.append(
          el("span", `auc-school-badge is-school-${sc.id}`, sc.name),
          el("span", "v15a-sec-meta", `${played}/${trig}`),
        );
        const pips = el("div", "auc-pips");
        for (let i = 0; i < trig; i += 1) {
          pips.append(el("span", `auc-pip${i < played ? ` is-filled is-school-${sc.id}` : ""}`));
        }
        const seasons = el("div", "auc-season-strip");
        for (let r = 1; r <= (g.max_rounds || 4); r += 1) {
          const hist = history.find((h) => h.round === r);
          const topItem = hist?.top_schools?.find((t) => t.school === sc.id);
          const cell = el(
            "span",
            `auc-season-cell${topItem ? " is-scored" : ""}`,
            topItem ? `+${topItem.round_bonus}` : `S${r}`,
          );
          seasons.append(cell);
        }
        col.append(top, pips, seasons, el("div", "auc-cum-val", `累计单价 ${sc.cumulative_value || 0}`));
        mGrid.append(col);
      });
      marketBox.append(mHead, mGrid);
      sh.body.append(marketBox);

      // 2. Brass Auction Podium
      if (activeAuc) {
        const card = activeAuc.card || {};
        const atype = activeAuc.auction_type;
        const typeInfo = AUC_TYPE_META[atype] || { name: activeAuc.auction_type_name || atype, desc: "" };
        const podium = el("div", "auc-podium");

        const artFrame = el("div", `auc-art-frame is-school-${card.school || "aurora"}`);
        const frameTop = el("div", "v15a-sec-head");
        frameTop.append(
          el("span", `auc-school-badge is-school-${card.school || "aurora"}`, card.school_name || card.school),
          el("span", "v15a-pill is-gold", typeInfo.badge || typeInfo.name),
        );
        const artTitle = el("div", "auc-art-title", card.title || "星穹藏品");
        const frameBot = el("div", "v15a-sec-meta", `拍卖师：${activeAuc.auctioneer_name || ""}`);
        artFrame.append(frameTop, artTitle, frameBot);

        const info = el("div", "auc-podium-info");
        info.append(el("div", "v15a-sec-meta", `${typeInfo.name} · ${typeInfo.desc}`));

        if (atype === "open") {
          const hero = el("div", "auc-price-hero");
          hero.append(
            el("span", "auc-price-num", `${activeAuc.highest_bid || 0}`),
            el("span", "v15a-sec-meta", activeAuc.highest_bidder_name ? `星币 · 领先：${activeAuc.highest_bidder_name}` : "星币 · 尚无人出价"),
          );
          info.append(hero);
          if (Array.isArray(activeAuc.passed_seat_ids) && activeAuc.passed_seat_ids.length) {
            const pNames = activeAuc.passed_seat_ids.map((id) => seats.find((s) => s.seat_id === id)?.name || id);
            info.append(el("div", "v15a-muted", `已放弃：${pNames.join("、")}`));
          }
        } else if (atype === "sealed") {
          const hero = el("div", "auc-price-hero");
          hero.append(
            el("span", "auc-price-num", `${activeAuc.submitted_count || 0}/${activeAuc.total_bidders || seats.length}`),
            el("span", "v15a-sec-meta", "位藏家已秘密封标（开标前金额严格隐藏）"),
          );
          info.append(hero);
          const lockGrid = el("div", "auc-sealed-grid");
          const sMap = activeAuc.sealed_status || {};
          seats.forEach((s) => {
            const done = Boolean(sMap[s.seat_id]);
            lockGrid.append(el("span", `v15a-pill${done ? " is-emerald" : ""}`, `${shortName(s.name, 5)}：${done ? "🔒已封标" : "⏳出价中"}`));
          });
          info.append(lockGrid);
          if (g.my_sealed_bid !== null && g.my_sealed_bid !== undefined) {
            info.append(el("span", "v15a-pill is-violet", `🔒 你的秘密暗标已封存：${g.my_sealed_bid} 星币`));
          }
        } else if (atype === "fixed") {
          const hero = el("div", "auc-price-hero");
          hero.append(
            el("span", "auc-price-num", `${activeAuc.asking_price || 0}`),
            el("span", "v15a-sec-meta", "星币 · 一口价直拍（全员跳过则拍卖师自购）"),
          );
          info.append(hero);
        } else if (atype === "dutch") {
          const hero = el("div", "auc-price-hero");
          hero.append(
            el("span", "auc-price-num", `${activeAuc.asking_price || 0}`),
            el("span", "v15a-sec-meta", "星币 · 当前荷兰拍叫价（每轮降 5 星币）"),
          );
          info.append(hero);
        }

        // Interactive Bid Action Bar
        if (g.can_act && g.phase === "bidding" && viewerSeat) {
          const actRow = el("div", "v15a-row-wrap");
          if (atype === "open") {
            const minBid = (Number(activeAuc.highest_bid) || 0) + 1;
            const canAfford = myCoins >= minBid;
            aucBidInput = clamp(aucBidInput, Math.min(minBid, myCoins), myCoins);

            const minusBtn = el("button", "v15a-btn v15a-btn-sm", "-1");
            minusBtn.type = "button";
            minusBtn.disabled = busy || !canAfford || aucBidInput <= minBid;
            minusBtn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput - 1, minBid, myCoins);
              invalidate("starlight_auction");
              render();
            });

            const plusBtn = el("button", "v15a-btn v15a-btn-sm", "+1");
            plusBtn.type = "button";
            plusBtn.disabled = busy || !canAfford || aucBidInput >= myCoins;
            plusBtn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput + 1, minBid, myCoins);
              invalidate("starlight_auction");
              render();
            });

            const plus5Btn = el("button", "v15a-btn v15a-btn-sm", "+5");
            plus5Btn.type = "button";
            plus5Btn.disabled = busy || !canAfford || aucBidInput >= myCoins;
            plus5Btn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput + 5, minBid, myCoins);
              invalidate("starlight_auction");
              render();
            });

            const bidBtn = el("button", "v15a-btn v15a-btn-primary", canAfford ? `出价 ${aucBidInput} 星币` : "星币不足加价");
            bidBtn.type = "button";
            bidBtn.disabled = busy || !canAfford;
            bidBtn.addEventListener("click", () => {
              getSfx().place?.();
              sendAction("bid", { amount: aucBidInput }, "竞价失败");
            });

            const passBtn = el("button", "v15a-btn", "放弃竞价");
            passBtn.type = "button";
            passBtn.disabled = busy;
            passBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendAction("pass_bid", {}, "放弃失败");
            });

            actRow.append(minusBtn, el("span", "v15a-pill is-gold", `${aucBidInput} 币`), plusBtn, plus5Btn, bidBtn, passBtn);
          } else if (atype === "sealed") {
            aucBidInput = clamp(aucBidInput, 0, myCoins);
            [0, 10, 20, 30].forEach((preset) => {
              if (preset <= myCoins) {
                const pb = el("button", `v15a-btn v15a-btn-xs${aucBidInput === preset ? " is-active" : ""}`, `${preset}`);
                pb.type = "button";
                pb.disabled = busy;
                pb.addEventListener("click", () => {
                  aucBidInput = preset;
                  invalidate("starlight_auction");
                  render();
                });
                actRow.append(pb);
              }
            });
            const m5Btn = el("button", "v15a-btn v15a-btn-sm", "-5");
            m5Btn.type = "button";
            m5Btn.disabled = busy || aucBidInput <= 0;
            m5Btn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput - 5, 0, myCoins);
              invalidate("starlight_auction");
              render();
            });
            const m1Btn = el("button", "v15a-btn v15a-btn-sm", "-1");
            m1Btn.type = "button";
            m1Btn.disabled = busy || aucBidInput <= 0;
            m1Btn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput - 1, 0, myCoins);
              invalidate("starlight_auction");
              render();
            });
            const p1Btn = el("button", "v15a-btn v15a-btn-sm", "+1");
            p1Btn.type = "button";
            p1Btn.disabled = busy || aucBidInput >= myCoins;
            p1Btn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput + 1, 0, myCoins);
              invalidate("starlight_auction");
              render();
            });
            const p5Btn = el("button", "v15a-btn v15a-btn-sm", "+5");
            p5Btn.type = "button";
            p5Btn.disabled = busy || aucBidInput >= myCoins;
            p5Btn.addEventListener("click", () => {
              aucBidInput = clamp(aucBidInput + 5, 0, myCoins);
              invalidate("starlight_auction");
              render();
            });
            const lockBtn = el("button", "v15a-btn v15a-btn-primary", `🔒 封存暗标 (${aucBidInput} 星币)`);
            lockBtn.type = "button";
            lockBtn.disabled = busy;
            lockBtn.addEventListener("click", () => {
              getSfx().place?.();
              sendAction("bid", { amount: aucBidInput }, "封存暗标失败");
            });
            const zeroBtn = el("button", "v15a-btn", "0 币弃拍");
            zeroBtn.type = "button";
            zeroBtn.disabled = busy;
            zeroBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendAction("pass_bid", {}, "弃拍失败");
            });
            actRow.append(m5Btn, m1Btn, p1Btn, p5Btn, lockBtn, zeroBtn);
          } else if (atype === "fixed") {
            const ask = Number(activeAuc.asking_price || 0);
            const buyBtn = el("button", "v15a-btn v15a-btn-primary", `立即买下 (${ask} 星币)`);
            buyBtn.type = "button";
            buyBtn.disabled = busy || myCoins < ask;
            buyBtn.addEventListener("click", () => {
              getSfx().chime?.();
              sendAction("buy_now", {}, "买下失败");
            });
            const skipBtn = el("button", "v15a-btn", "跳过一口价");
            skipBtn.type = "button";
            skipBtn.disabled = busy;
            skipBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendAction("pass_bid", {}, "跳过失败");
            });
            actRow.append(buyBtn, skipBtn);
          } else if (atype === "dutch") {
            const ask = Number(activeAuc.asking_price || 0);
            const isAuc = viewerSeat.seat_id === activeAuc.auctioneer_seat_id;
            if (isAuc) {
              const nextP = Math.max(0, ask - 5);
              const dropBtn = el("button", "v15a-btn v15a-btn-brass", ask > 0 ? `降价 -5 星币 (→ ${nextP})` : "免费收回画作");
              dropBtn.type = "button";
              dropBtn.disabled = busy;
              dropBtn.addEventListener("click", () => {
                getSfx().click?.();
                sendAction("drop_price", {}, "降价失败");
              });
              const selfBuy = el("button", "v15a-btn v15a-btn-primary", `自购 (${ask} 星币)`);
              selfBuy.type = "button";
              selfBuy.disabled = busy || myCoins < ask;
              selfBuy.addEventListener("click", () => {
                getSfx().chime?.();
                sendAction("buy_now", {}, "自购失败");
              });
              actRow.append(dropBtn, selfBuy);
            } else {
              const grabBtn = el("button", "v15a-btn v15a-btn-primary", `立即抢拍 (${ask} 星币)`);
              grabBtn.type = "button";
              grabBtn.disabled = busy || myCoins < ask;
              grabBtn.addEventListener("click", () => {
                getSfx().chime?.();
                sendAction("buy_now", {}, "抢拍失败");
              });
              const passBtn = el("button", "v15a-btn", "跳过当前价位");
              passBtn.type = "button";
              passBtn.disabled = busy;
              passBtn.addEventListener("click", () => {
                getSfx().click?.();
                sendAction("pass_bid", {}, "跳过失败");
              });
              actRow.append(grabBtn, passBtn);
            }
          }
          info.append(actRow);
        }

        podium.append(artFrame, info);
        sh.body.append(podium);
      } else {
        // Select Card podium / Last resolved gavel card
        const idleBox = el("div", "v15a-card-box is-highlight");
        const curSeat = seats.find((s) => s.seat_id === g.current_seat_id);
        idleBox.append(
          el("h3", "v15a-sec-title", g.finished ? "✦ 四季拍卖圆满落槌" : (g.can_act ? "✦ 轮到你担任拍卖师 · 请从下方私密手牌选画上拍" : `等待拍卖师 ${curSeat?.name || ""} 选画上拍…`)),
        );
        if (g.last_resolved_auction) {
          const lr = g.last_resolved_auction;
          const lc = lr.card || {};
          const line = el("div", "v15a-sec-meta", `上一拍成交：${lr.buyer_name} 以 ${lr.price} 星币拍得【${lc.school_name || ""}·${lc.title || ""}】${lr.paid_to_bank ? "（付款至银行）" : ""}`);
          idleBox.append(line);
          if (lr.sealed_bids) {
            const sbRow = el("div", "auc-sealed-grid");
            Object.entries(lr.sealed_bids).forEach(([sid, amt]) => {
              const sName = seats.find((s) => s.seat_id === sid)?.name || sid;
              sbRow.append(el("span", "v15a-pill", `${shortName(sName, 5)} 暗标：${amt}`));
            });
            idleBox.append(sbRow);
          }
        }
        sh.body.append(idleBox);
      }

      // 3. Player Strip
      const seatGrid = el("div", "v15a-seats-strip");
      seats.forEach((s, idx) => {
        const card = el(
          "div",
          `v15a-seat-card${s.is_current ? " is-current" : ""}${s.seat_id === g.viewer_seat_id ? " is-viewer" : ""}`,
        );
        const top = el("div", "v15a-seat-card-top");
        const nameEl = el("span", "v15a-seat-name");
        nameEl.append(el("span", `v15a-seat-dot is-seat-${idx % 5}`), el("span", "", s.name));
        top.append(nameEl);
        if (s.is_auctioneer) top.append(el("span", "v15a-pill is-gold", "拍卖师"));
        else if (s.is_ai) top.append(el("span", "v15a-pill", "AI"));

        const stats = el("div", "v15a-seat-stats");
        stats.append(
          el("span", "", `💰 ${s.coins} 星币`),
          el("span", "", `🃏 手牌 ${s.hand_count}`),
          el("span", "", `🖼 藏品 ${s.gallery_count}`),
        );

        const galRow = el("div", "auc-gallery-row");
        (s.gallery || []).forEach((c) => {
          galRow.append(el("span", `auc-gallery-dot is-school-${c.school}`, (c.school_name || c.school).slice(0, 2)));
        });

        card.append(top, stats);
        if (galRow.childNodes.length) card.append(galRow);
        if (s.last_action) card.append(el("div", "v15a-seat-last", s.last_action));
        seatGrid.append(card);
      });
      sh.body.append(seatGrid);

      // 4. Private Hand Fan
      const handBox = el("div", "v15a-card-box is-secret");
      const hHead = el("div", "v15a-sec-head");
      hHead.append(
        el("h3", "v15a-sec-title", viewerSeat ? `你的私密手牌（${myHand.length} 张 · 仅本人可见）` : "观战视野（玩家手牌严格保密）"),
        el("span", "v15a-sec-meta", g.phase === "select_card" && g.can_act ? "点击画作上拍" : "手牌预览"),
      );
      handBox.append(hHead);

      if (!viewerSeat) {
        handBox.append(el("span", "v15a-muted", "遵循零作弊隐私原则，观战席不可查看各位藏家的私密手牌。"));
      } else if (!myHand.length) {
        handBox.append(el("span", "v15a-muted", "本季手牌已全部拍出。"));
      } else {
        const canPick = g.phase === "select_card" && g.can_act && !g.finished;
        const hGrid = el("div", "auc-hand-grid");
        myHand.forEach((c) => {
          const isSel = aucSelectedCardId === c.card_id;
          const btn = el("button", `auc-hand-card is-school-${c.school}${isSel ? " is-selected" : ""}`);
          btn.type = "button";
          btn.disabled = busy || !canPick;
          const badge = el("span", `auc-school-badge is-school-${c.school}`, c.school_name);
          const tName = AUC_TYPE_META[c.auction_type]?.name || c.auction_type_name || c.auction_type;
          btn.append(badge, el("span", "auc-hand-title", c.title), el("span", "auc-hand-type", `方式：${tName}`));
          btn.addEventListener("click", () => {
            aucSelectedCardId = isSel ? "" : c.card_id;
            getSfx().click?.();
            invalidate("starlight_auction");
            render();
          });
          hGrid.append(btn);
        });
        handBox.append(hGrid);

        if (canPick && aucSelectedCardId) {
          const selCard = myHand.find((c) => c.card_id === aucSelectedCardId);
          if (selCard) {
            const scInfo = (g.schools || []).find((x) => x.id === selCard.school);
            const willClose = scInfo && Number(scInfo.played_count) >= Number(scInfo.trigger_count || 5) - 1;
            const offerBar = el("div", "auc-offer-bar");
            const left = el("div", "v15a-header-copy");
            left.append(
              el("span", "v15a-sec-title", `已选：【${selCard.school_name}·${selCard.title}】（${AUC_TYPE_META[selCard.auction_type]?.name || selCard.auction_type_name}）`),
              el("span", "v15a-sec-meta", willClose ? "⚠ 此画为本季第 5 幅同派画作，亮出将立即触发本季结算！" : (AUC_TYPE_META[selCard.auction_type]?.desc || "")),
            );
            const right = el("div", "v15a-row-wrap");
            if (selCard.auction_type === "fixed" && !willClose) {
              aucFixedPrice = clamp(aucFixedPrice, 0, myCoins);
              const fMinus5 = el("button", "v15a-btn v15a-btn-xs", "-5");
              fMinus5.type = "button";
              fMinus5.addEventListener("click", () => {
                aucFixedPrice = clamp(aucFixedPrice - 5, 0, myCoins);
                invalidate("starlight_auction");
                render();
              });
              const fMinus1 = el("button", "v15a-btn v15a-btn-xs", "-1");
              fMinus1.type = "button";
              fMinus1.addEventListener("click", () => {
                aucFixedPrice = clamp(aucFixedPrice - 1, 0, myCoins);
                invalidate("starlight_auction");
                render();
              });
              const fPlus1 = el("button", "v15a-btn v15a-btn-xs", "+1");
              fPlus1.type = "button";
              fPlus1.addEventListener("click", () => {
                aucFixedPrice = clamp(aucFixedPrice + 1, 0, myCoins);
                invalidate("starlight_auction");
                render();
              });
              const fPlus5 = el("button", "v15a-btn v15a-btn-xs", "+5");
              fPlus5.type = "button";
              fPlus5.addEventListener("click", () => {
                aucFixedPrice = clamp(aucFixedPrice + 5, 0, myCoins);
                invalidate("starlight_auction");
                render();
              });
              right.append(el("span", "v15a-sec-meta", "定价："), fMinus5, fMinus1, el("span", "v15a-pill is-gold", `${aucFixedPrice} 币`), fPlus1, fPlus5);
            } else if (selCard.auction_type === "dutch" && !willClose) {
              const dMinus = el("button", "v15a-btn v15a-btn-xs", "-5");
              dMinus.type = "button";
              dMinus.addEventListener("click", () => {
                aucDutchStart = clamp(aucDutchStart - 5, 5, 80);
                invalidate("starlight_auction");
                render();
              });
              const dPlus = el("button", "v15a-btn v15a-btn-xs", "+5");
              dPlus.type = "button";
              dPlus.addEventListener("click", () => {
                aucDutchStart = clamp(aucDutchStart + 5, 5, 80);
                invalidate("starlight_auction");
                render();
              });
              right.append(el("span", "v15a-sec-meta", "起拍价："), dMinus, el("span", "v15a-pill is-gold", `${aucDutchStart} 币`), dPlus);
            }

            const offerBtn = el("button", "v15a-btn v15a-btn-primary", willClose ? "亮出封盘收官！" : "确认上拍");
            offerBtn.type = "button";
            offerBtn.disabled = busy;
            offerBtn.addEventListener("click", () => {
              const payload = { card_id: selCard.card_id };
              if (selCard.auction_type === "fixed") payload.fixed_price = aucFixedPrice;
              if (selCard.auction_type === "dutch") payload.start_price = aucDutchStart;
              getSfx().place?.();
              aucSelectedCardId = "";
              sendAction("offer", payload, "上拍失败");
            });
            right.append(offerBtn);
            offerBar.append(left, right);
            handBox.append(offerBar);
          }
        }
      }
      sh.body.append(handBox);
    }

    /* ======================================================================
       GAME 2: MINI MONOPOLY (迷你星际大富翁)
       ====================================================================== */

    function renderMiniMonopoly(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.mini_monopoly.fill_ai}:${lobbyOpts.mini_monopoly.target_players}:${busy}`;
        if (renderKeys.mini_monopoly === key) return;
        renderKeys.mini_monopoly = key;
        renderLobby(sh, room, "mini_monopoly");
        return;
      }

      maybeCelebrate(room, g);

      const seats = Array.isArray(g.seats) ? g.seats : [];
      const board = Array.isArray(g.board) ? g.board : [];
      const sIdxMap = seatIndexMap(seats);
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const curSeat = seats.find((s) => s.seat_id === g.current_seat_id) || null;

      const seqSig = `${g.seq}:${g.phase}:${g.pending_buy_tile_id}`;
      if (monoSeqSig !== seqSig) {
        monoSeqSig = seqSig;
        if (g.pending_buy_tile_id !== null && g.pending_buy_tile_id !== undefined) {
          monoSelectedTileId = Number(g.pending_buy_tile_id);
        } else if (curSeat) {
          monoSelectedTileId = Number(curSeat.position || 0);
        }
        if (g.phase !== "decision" || !g.can_act) {
          monoTradeOpen = false;
        }
      }

      const rKey = `play:${g.seq}:${g.viewer_seat_id}:${busy}:${monoSelectedTileId}:${monoManageOpen}:${monoTradeOpen}:${monoTradeTarget}:${monoOfferCoins}:${monoReqCoins}:${monoOfferTiles.join(",")}:${monoReqTiles.join(",")}`;
      if (renderKeys.mini_monopoly === rKey) return;
      renderKeys.mini_monopoly = rKey;

      renderCommonActiveChrome(sh, room, g, "mini_monopoly", [
        { text: `第 ${g.round || 1}/${g.max_rounds || 15} 轮`, cls: "is-gold" },
        { text: `自由港奖池 ${g.warp_pot || 0}`, cls: "is-emerald" },
        viewerSeat ? { text: `星币 ${viewerSeat.coins}`, cls: "" } : null,
      ].filter(Boolean));

      sh.body.replaceChildren();

      // 1. Pending Trade Banner (if trade_pending)
      if (g.phase === "trade_pending" && g.pending_trade) {
        const tr = g.pending_trade;
        const alertBox = el("div", "v15a-card-box is-alert");
        alertBox.append(
          el("h3", "v15a-sec-title", `⇄ 星港自由交易提案 · ${tr.proposer_name} → ${tr.target_name}`),
          el("div", "v15a-sec-meta", `${tr.proposer_name} 提供：${tr.offer_coins > 0 ? `${tr.offer_coins} 星币` : ""}${tr.offer_coins > 0 && tr.offer_tile_names?.length ? " + " : ""}${(tr.offer_tile_names || []).join("、") || (tr.offer_coins > 0 ? "" : "无")}`),
          el("div", "v15a-sec-meta", `向 ${tr.target_name} 索取：${tr.request_coins > 0 ? `${tr.request_coins} 星币` : ""}${tr.request_coins > 0 && tr.request_tile_names?.length ? " + " : ""}${(tr.request_tile_names || []).join("、") || (tr.request_coins > 0 ? "" : "无")}`),
        );
        if (g.can_act && viewerSeat && viewerSeat.seat_id === tr.target_seat_id) {
          const row = el("div", "v15a-row-wrap");
          const accBtn = el("button", "v15a-btn v15a-btn-primary", "接受交易");
          accBtn.type = "button";
          accBtn.disabled = busy;
          accBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("respond_trade", { accept: true }, "接受交易失败");
          });
          const rejBtn = el("button", "v15a-btn v15a-btn-danger", "拒绝交易");
          rejBtn.type = "button";
          rejBtn.disabled = busy;
          rejBtn.addEventListener("click", () => {
            getSfx().click?.();
            sendAction("respond_trade", { accept: false }, "拒绝交易失败");
          });
          row.append(accBtn, rejBtn);
          alertBox.append(row);
        }
        sh.body.append(alertBox);
      }

      // 2. 24-Tile Rectangular Starlight Monopoly Board (7×7 perimeter + 5×5 center hub)
      const boardEl = el("div", "mono-board");
      board.forEach((tile) => {
        const isSel = Number(monoSelectedTileId) === Number(tile.tile_id);
        const isPend = g.pending_buy_tile_id === tile.tile_id;
        const btn = el(
          "button",
          `mono-tile mm-pos-${tile.tile_id}${isSel ? " is-selected" : ""}${isPend ? " is-pending-buy" : ""}${tile.mortgaged ? " is-mortgaged" : ""}`,
        );
        btn.type = "button";
        const bandCls = tile.kind === "property" ? `is-grp-${tile.group}` : `is-kind-${tile.kind}`;
        btn.append(el("span", `mono-tile-band ${bandCls}`));

        if (tile.mortgaged) {
          btn.append(el("span", "mono-mortgage-tag", "抵"));
        }

        const inner = el("div", "mono-tile-inner");
        inner.append(el("div", "mono-tile-name", tile.name));

        const metaRow = el("div", "mono-tile-meta");
        if (tile.kind === "property") {
          const leftTxt = tile.owner_seat_id ? `租${tile.current_rent}` : `$${tile.price}`;
          metaRow.append(el("span", "", leftTxt));
          if (tile.owner_seat_id) {
            const oIdx = sIdxMap[tile.owner_seat_id] ?? 0;
            metaRow.append(el("span", `mono-owner-pip is-seat-${oIdx % 5}`));
          }
        } else if (tile.kind === "tax") {
          metaRow.append(el("span", "", `-${tile.tax_amount}`));
        } else if (tile.kind === "start") {
          metaRow.append(el("span", "", "+200"));
        } else if (tile.kind === "warp_gate") {
          metaRow.append(el("span", "", "奖池"));
        } else if (tile.kind === "chance") {
          metaRow.append(el("span", "", "奇遇"));
        } else {
          metaRow.append(el("span", "", "滞留"));
        }
        inner.append(metaRow);

        if (tile.kind === "property" && Number(tile.level || 0) > 0) {
          inner.append(el("div", "mono-tile-stars", "★".repeat(Number(tile.level))));
        }

        // Player tokens standing on this tile
        const here = seats.filter((s) => !s.bankrupt && Number(s.position) === Number(tile.tile_id));
        if (here.length) {
          const tRow = el("div", "mono-tokens-row");
          here.forEach((s) => {
            const sIdx = sIdxMap[s.seat_id] ?? 0;
            tRow.append(el("span", `mono-token-pip is-seat-${sIdx % 5}`, String(sIdx + 1)));
          });
          inner.append(tRow);
        }

        btn.append(inner);
        btn.addEventListener("click", () => {
          monoSelectedTileId = tile.tile_id;
          getSfx().click?.();
          invalidate("mini_monopoly");
          render();
        });
        boardEl.append(btn);
      });

      // Central 5×5 Control Hub inside Monopoly Board
      const center = el("div", "mono-center-hub");
      center.append(
        el("span", "v15a-pill is-gold", `✦ 跃迁自由港奖池：${g.warp_pot || 0} 星币`),
      );

      const diceRow = el("div", "mono-dice-row");
      const d1 = Array.isArray(g.dice) ? g.dice[0] : "✦";
      const d2 = Array.isArray(g.dice) ? g.dice[1] : "✦";
      diceRow.append(
        el("span", "mono-die", String(d1)),
        el("span", "mono-die", String(d2)),
      );
      if (Array.isArray(g.dice)) {
        diceRow.append(el("span", "v15a-pill is-info", `总计 ${Number(d1) + Number(d2)}`));
      }
      center.append(diceRow);

      // Selected Tile Inspector
      const inspTile = board.find((t) => t.tile_id === monoSelectedTileId) || board[0];
      if (inspTile) {
        const insp = el("div", "mono-inspector");
        const iHead = el("div", "v15a-sec-head");
        iHead.append(
          el("strong", "", `#${inspTile.tile_id} ${inspTile.name}`),
          el("span", "v15a-sec-meta", inspTile.owner_name ? `归属：${inspTile.owner_name}` : (inspTile.kind === "property" ? `售价 ${inspTile.price}` : "特殊星港")),
        );
        insp.append(iHead);
        if (inspTile.kind === "property") {
          const rents = Array.isArray(inspTile.rents) ? inspTile.rents : [0, 0, 0, 0];
          insp.append(
            el("div", "v15a-sec-meta", `当前过路费：${inspTile.current_rent} · 观星塔 Lv${inspTile.level || 0}${inspTile.group_monopoly ? " (全套垄断加成)" : ""}${inspTile.mortgaged ? " · 已抵押" : ""}`),
            el("div", "v15a-muted", `各阶租金：${rents.join(" / ")} · 建塔费 ${inspTile.effective_upgrade_cost || inspTile.upgrade_cost}`),
          );
        } else if (inspTile.kind === "tax") {
          insp.append(el("div", "v15a-sec-meta", `途经缴税 ${inspTile.tax_amount} 星币，全额注入自由港奖池。`));
        } else if (inspTile.kind === "start") {
          insp.append(el("div", "v15a-sec-meta", "途经领 +200 星币，精准降落领 +300 星币。"));
        } else if (inspTile.kind === "warp_gate") {
          insp.append(el("div", "v15a-sec-meta", `抵达即可独享当前 ${g.warp_pot || 0} 星币奖池！`));
        } else if (inspTile.kind === "nebula_dock") {
          insp.append(el("div", "v15a-sec-meta", "被星云捕获停泊 1 轮，掷双星免费脱困或交 50 修整费。"));
        } else {
          insp.append(el("div", "v15a-sec-meta", "抽取一张星运奇遇卡触发随机星际事件！"));
        }
        center.append(insp);
      }

      if (g.last_chance_card) {
        center.append(
          el("div", "mono-chance-banner", `✦ 星运卡【${g.last_chance_card.title}】：${g.last_chance_card.desc}`),
        );
      }

      boardEl.append(center);
      sh.body.append(boardEl);

      // 3. Turn Action Bar
      const actBox = el("div", "v15a-card-box is-highlight");
      const actRow = el("div", "v15a-row-wrap");
      const hints = g.legal_hints || {};

      if (g.finished) {
        actRow.append(el("span", "v15a-muted", "本局星际大富翁已结算，可点击上方按钮再来一局。"));
      } else if (!g.can_act) {
        actRow.append(el("span", "v15a-muted", `等待 ${curSeat?.name || "对手"} 行动…`));
      } else if (g.phase === "roll") {
        const rollBtn = el("button", "v15a-btn v15a-btn-primary", "🎲 掷双骰启航");
        rollBtn.type = "button";
        rollBtn.disabled = busy;
        rollBtn.addEventListener("click", () => {
          getSfx().place?.();
          sendAction("roll", {}, "掷骰失败");
        });
        actRow.append(rollBtn);
      } else if (g.phase === "decision") {
        if (g.pending_buy_tile_id !== null && g.pending_buy_tile_id !== undefined) {
          const pTile = board.find((t) => t.tile_id === g.pending_buy_tile_id);
          const buyBtn = el("button", "v15a-btn v15a-btn-primary", `购入【${pTile?.name || ""}】(${pTile?.price || 0} 星币)`);
          buyBtn.type = "button";
          buyBtn.disabled = busy || !hints.can_buy;
          buyBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("buy", {}, "购入星港失败");
          });
          const skipBtn = el("button", "v15a-btn", "放弃购地");
          skipBtn.type = "button";
          skipBtn.disabled = busy;
          skipBtn.addEventListener("click", () => {
            getSfx().click?.();
            sendAction("skip_buy", {}, "跳过购地失败");
          });
          actRow.append(buyBtn, skipBtn);
        }

        const myOwnedCount = viewerSeat ? (viewerSeat.owned_tiles || []).length : 0;
        const mgBtn = el("button", `v15a-btn v15a-btn-brass${monoManageOpen ? " is-active" : ""}`, `管理星港 (${myOwnedCount})`);
        mgBtn.type = "button";
        mgBtn.disabled = myOwnedCount === 0;
        mgBtn.addEventListener("click", () => {
          monoManageOpen = !monoManageOpen;
          if (monoManageOpen) monoTradeOpen = false;
          getSfx().click?.();
          invalidate("mini_monopoly");
          render();
        });

        const trBtn = el("button", `v15a-btn v15a-btn-brass${monoTradeOpen ? " is-active" : ""}`, "⇄ 发起交易");
        trBtn.type = "button";
        trBtn.disabled = busy || seats.filter((s) => !s.bankrupt && s.seat_id !== viewerSeat?.seat_id).length === 0;
        trBtn.addEventListener("click", () => {
          monoTradeOpen = !monoTradeOpen;
          if (monoTradeOpen) {
            monoManageOpen = false;
            const opp = seats.find((s) => !s.bankrupt && s.seat_id !== viewerSeat?.seat_id);
            if (!monoTradeTarget || monoTradeTarget === viewerSeat?.seat_id) {
              monoTradeTarget = opp ? opp.seat_id : "";
            }
          }
          getSfx().click?.();
          invalidate("mini_monopoly");
          render();
        });

        const endBtn = el("button", "v15a-btn v15a-btn-primary", "结束本回合");
        endBtn.type = "button";
        endBtn.disabled = busy;
        endBtn.addEventListener("click", () => {
          getSfx().click?.();
          monoTradeOpen = false;
          sendAction("end_turn", {}, "结束回合失败");
        });

        actRow.append(mgBtn, trBtn, endBtn);
      }

      actBox.append(actRow);
      sh.body.append(actBox);

      // 4. Owned Property Management Panel (Upgrade / Mortgage / Unmortgage)
      const myOwnedIds = viewerSeat ? (viewerSeat.owned_tiles || []) : [];
      if (monoManageOpen && viewerSeat && myOwnedIds.length) {
        const mgBox = el("div", "v15a-card-box");
        mgBox.append(el("h3", "v15a-sec-title", "名下星港资产管理（每回合最多建造 2 次观星塔）"));
        const grid = el("div", "mono-owned-grid");
        const upgSet = new Set(hints.upgradeable_tiles || []);
        const mortSet = new Set(hints.mortgageable_tiles || []);
        const unmortSet = new Set(hints.unmortgageable_tiles || []);

        myOwnedIds.forEach((tid) => {
          const tile = board.find((t) => t.tile_id === tid);
          if (!tile) return;
          const card = el("div", `mono-owned-card is-grp-${tile.group}`);
          card.append(
            el("strong", "", `${tile.name} ${tile.level > 0 ? "★".repeat(tile.level) : ""}`),
            el("span", "v15a-sec-meta", tile.mortgaged ? "已抵押 · 免租中" : `当前过路费 ${tile.current_rent} 星币`),
          );
          const btns = el("div", "v15a-row-wrap");
          if (!tile.mortgaged) {
            const upBtn = el("button", "v15a-btn v15a-btn-xs v15a-btn-brass", `建塔 (-${tile.effective_upgrade_cost})`);
            upBtn.type = "button";
            upBtn.disabled = busy || !upgSet.has(tid);
            upBtn.addEventListener("click", () => {
              getSfx().chime?.();
              sendAction("upgrade", { tile_id: tid }, "建造观星塔失败");
            });
            const mBtn = el("button", "v15a-btn v15a-btn-xs", "抵押套现");
            mBtn.type = "button";
            mBtn.disabled = busy || !mortSet.has(tid);
            mBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendAction("mortgage", { tile_id: tid }, "抵押失败");
            });
            btns.append(upBtn, mBtn);
          } else {
            const uBtn = el("button", "v15a-btn v15a-btn-xs v15a-btn-primary", `赎回 (-${tile.unmortgage_cost})`);
            uBtn.type = "button";
            uBtn.disabled = busy || !unmortSet.has(tid);
            uBtn.addEventListener("click", () => {
              getSfx().chime?.();
              sendAction("unmortgage", { tile_id: tid }, "赎回失败");
            });
            btns.append(uBtn);
          }
          card.append(btns);
          grid.append(card);
        });
        mgBox.append(grid);
        sh.body.append(mgBox);
      }

      // 5. Free Trade Builder Panel
      if (monoTradeOpen && viewerSeat && g.can_act && g.phase === "decision") {
        const opponents = seats.filter((s) => !s.bankrupt && s.seat_id !== viewerSeat.seat_id);
        const targetSeat = opponents.find((s) => s.seat_id === monoTradeTarget) || opponents[0] || null;
        if (targetSeat) monoTradeTarget = targetSeat.seat_id;

        const trBox = el("div", "v15a-card-box is-highlight");
        const tHead = el("div", "v15a-sec-head");
        tHead.append(el("h3", "v15a-sec-title", "⇄ 星港自由交易谈判"));
        const oppRow = el("div", "v15a-row-wrap");
        opponents.forEach((opp) => {
          const ob = el("button", `v15a-btn v15a-btn-xs${opp.seat_id === monoTradeTarget ? " is-active" : ""}`, opp.name);
          ob.type = "button";
          ob.addEventListener("click", () => {
            monoTradeTarget = opp.seat_id;
            monoReqTiles = [];
            monoReqCoins = 0;
            invalidate("mini_monopoly");
            render();
          });
          oppRow.append(ob);
        });
        tHead.append(oppRow);
        trBox.append(tHead);

        if (targetSeat) {
          monoOfferCoins = clamp(monoOfferCoins, 0, viewerSeat.coins);
          monoReqCoins = clamp(monoReqCoins, 0, targetSeat.coins);
          const myTradeable = myOwnedIds.filter((tid) => {
            const tl = board.find((t) => t.tile_id === tid);
            return tl && !tl.mortgaged;
          });
          const theirTradeable = (targetSeat.owned_tiles || []).filter((tid) => {
            const tl = board.find((t) => t.tile_id === tid);
            return tl && !tl.mortgaged;
          });
          monoOfferTiles = monoOfferTiles.filter((tid) => myTradeable.includes(tid));
          monoReqTiles = monoReqTiles.filter((tid) => theirTradeable.includes(tid));

          const cols = el("div", "mono-trade-cols");

          // Offer column
          const offerSide = el("div", "mono-trade-side");
          offerSide.append(el("strong", "", `你提供（余额 ${viewerSeat.coins}）`));
          const ocRow = el("div", "v15a-row-wrap");
          const ocM = el("button", "v15a-btn v15a-btn-xs", "-50");
          ocM.type = "button";
          ocM.addEventListener("click", () => {
            monoOfferCoins = clamp(monoOfferCoins - 50, 0, viewerSeat.coins);
            invalidate("mini_monopoly");
            render();
          });
          const ocP = el("button", "v15a-btn v15a-btn-xs", "+50");
          ocP.type = "button";
          ocP.addEventListener("click", () => {
            monoOfferCoins = clamp(monoOfferCoins + 50, 0, viewerSeat.coins);
            invalidate("mini_monopoly");
            render();
          });
          ocRow.append(el("span", "v15a-sec-meta", "星币："), ocM, el("span", "v15a-pill is-gold", `${monoOfferCoins}`), ocP);
          offerSide.append(ocRow);

          const otWrap = el("div", "v15a-row-wrap");
          myTradeable.forEach((tid) => {
            const tl = board.find((t) => t.tile_id === tid);
            const on = monoOfferTiles.includes(tid);
            const tb = el("button", `v15a-btn v15a-btn-xs${on ? " is-active" : ""}`, tl?.name || `#${tid}`);
            tb.type = "button";
            tb.addEventListener("click", () => {
              monoOfferTiles = on ? monoOfferTiles.filter((x) => x !== tid) : [...monoOfferTiles, tid];
              invalidate("mini_monopoly");
              render();
            });
            otWrap.append(tb);
          });
          if (!myTradeable.length) otWrap.append(el("span", "v15a-muted", "暂无可交易星港"));
          offerSide.append(otWrap);

          // Request column
          const reqSide = el("div", "mono-trade-side");
          reqSide.append(el("strong", "", `向 ${targetSeat.name} 索取（余额 ${targetSeat.coins}）`));
          const rcRow = el("div", "v15a-row-wrap");
          const rcM = el("button", "v15a-btn v15a-btn-xs", "-50");
          rcM.type = "button";
          rcM.addEventListener("click", () => {
            monoReqCoins = clamp(monoReqCoins - 50, 0, targetSeat.coins);
            invalidate("mini_monopoly");
            render();
          });
          const rcP = el("button", "v15a-btn v15a-btn-xs", "+50");
          rcP.type = "button";
          rcP.addEventListener("click", () => {
            monoReqCoins = clamp(monoReqCoins + 50, 0, targetSeat.coins);
            invalidate("mini_monopoly");
            render();
          });
          rcRow.append(el("span", "v15a-sec-meta", "星币："), rcM, el("span", "v15a-pill is-gold", `${monoReqCoins}`), rcP);
          reqSide.append(rcRow);

          const rtWrap = el("div", "v15a-row-wrap");
          theirTradeable.forEach((tid) => {
            const tl = board.find((t) => t.tile_id === tid);
            const on = monoReqTiles.includes(tid);
            const tb = el("button", `v15a-btn v15a-btn-xs${on ? " is-active" : ""}`, tl?.name || `#${tid}`);
            tb.type = "button";
            tb.addEventListener("click", () => {
              monoReqTiles = on ? monoReqTiles.filter((x) => x !== tid) : [...monoReqTiles, tid];
              invalidate("mini_monopoly");
              render();
            });
            rtWrap.append(tb);
          });
          if (!theirTradeable.length) rtWrap.append(el("span", "v15a-muted", "对方暂无可交易星港"));
          reqSide.append(rtWrap);

          cols.append(offerSide, reqSide);
          trBox.append(cols);

          const hasContent = monoOfferCoins > 0 || monoReqCoins > 0 || monoOfferTiles.length > 0 || monoReqTiles.length > 0;
          const sendRow = el("div", "v15a-row-wrap");
          const sendBtn = el("button", "v15a-btn v15a-btn-primary", `发送交易提案给 ${targetSeat.name}`);
          sendBtn.type = "button";
          sendBtn.disabled = busy || !hasContent;
          sendBtn.addEventListener("click", () => {
            getSfx().place?.();
            const payload = {
              target_seat_id: targetSeat.seat_id,
              offer_coins: monoOfferCoins,
              request_coins: monoReqCoins,
              offer_tiles: [...monoOfferTiles],
              request_tiles: [...monoReqTiles],
            };
            monoOfferCoins = 0;
            monoReqCoins = 0;
            monoOfferTiles = [];
            monoReqTiles = [];
            monoTradeOpen = false;
            sendAction("propose_trade", payload, "发起交易失败");
          });
          sendRow.append(sendBtn);
          trBox.append(sendRow);
        }
        sh.body.append(trBox);
      }

      // 6. Player Net-Worth Strip
      const seatGrid = el("div", "v15a-seats-strip");
      seats.forEach((s, idx) => {
        const card = el(
          "div",
          `v15a-seat-card${s.is_current ? " is-current" : ""}${s.seat_id === g.viewer_seat_id ? " is-viewer" : ""}${s.bankrupt ? " is-out" : ""}`,
        );
        const top = el("div", "v15a-seat-card-top");
        const nameEl = el("span", "v15a-seat-name");
        nameEl.append(el("span", `mono-token-pip is-seat-${idx % 5}`, String(idx + 1)), el("span", "", s.name));
        top.append(nameEl);
        if (s.bankrupt) top.append(el("span", "v15a-pill is-cinnabar", "已破产"));
        else if (s.jail_turns > 0) top.append(el("span", "v15a-pill is-violet", "滞留中"));

        const stats = el("div", "v15a-seat-stats");
        stats.append(
          el("span", "", `💰 ${s.coins}`),
          el("span", "", `🏦 总值 ${s.net_worth}`),
          el("span", "", `🏛 ${s.owned_count}港`),
        );
        card.append(top, stats, el("div", "v15a-seat-last", s.last_action || `位于 ${s.tile_name}`));
        seatGrid.append(card);
      });
      sh.body.append(seatGrid);
    }

    /* ======================================================================
       GAME 3: STARLIGHT SETTLERS (星海拓荒)
       ====================================================================== */

    function settlersViewport() {
      const size = Math.min(SET_W - 40, SET_H - 24);
      return { size, ox: (SET_W - size) / 2, oy: (SET_H - size) / 2 };
    }

    function settlersProject(nx, ny) {
      const vp = settlersViewport();
      return { x: vp.ox + nx * vp.size, y: vp.oy + ny * vp.size };
    }

    function settlersHitTest(g, pt) {
      if (!g || !pt || !g.can_act || g.phase !== "action" || setBuildMode === "none") return -1;
      const legal = g.legal_actions || {};
      const nodes = g.nodes || [];
      const edges = g.edges || [];

      if (setBuildMode === "outpost" || setBuildMode === "city") {
        const list = setBuildMode === "outpost" ? (legal.buildable_nodes || []) : (legal.upgradeable_nodes || []);
        let bestId = -1;
        let bestD = 24;
        list.forEach((nid) => {
          const n = nodes[nid];
          if (!n) return;
          const p = settlersProject(n.x, n.y);
          const d = Math.hypot(pt.x - p.x, pt.y - p.y);
          if (d < bestD) {
            bestD = d;
            bestId = nid;
          }
        });
        return bestId;
      }

      if (setBuildMode === "lane") {
        const list = legal.buildable_edges || [];
        let bestId = -1;
        let bestD = 18;
        list.forEach((eid) => {
          const e = edges[eid];
          if (!e) return;
          const a = nodes[e.node_a];
          const b = nodes[e.node_b];
          if (!a || !b) return;
          const pa = settlersProject(a.x, a.y);
          const pb = settlersProject(b.x, b.y);
          const d = pointToSegmentDist(pt.x, pt.y, pa.x, pa.y, pb.x, pb.y);
          if (d < bestD) {
            bestD = d;
            bestId = eid;
          }
        });
        return bestId;
      }

      return -1;
    }

    function bindSettlersCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (ev) => {
        const room = host.getRoom?.();
        if (!room || room.game_type !== "starlight_settlers" || !room.game) return;
        const pt = canvasPoint(canvas, ev, SET_W, SET_H);
        const hit = settlersHitTest(room.game, pt);
        if (hit !== setHoverId) {
          setHoverId = hit;
          drawSettlersCanvas(performance.now());
        }
      });
      canvas.addEventListener("pointerleave", () => {
        if (setHoverId !== -1) {
          setHoverId = -1;
          drawSettlersCanvas(performance.now());
        }
      });
      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!room || room.game_type !== "starlight_settlers" || !g || busy) return;
        if (!g.can_act || g.phase !== "action" || setBuildMode === "none") return;
        const pt = canvasPoint(canvas, ev, SET_W, SET_H);
        const hit = settlersHitTest(g, pt);
        if (hit < 0) return;
        getSfx().place?.();
        if (setBuildMode === "lane") {
          setBuildMode = "none";
          setHoverId = -1;
          sendAction("build_lane", { edge_id: hit }, "铺设航道失败");
        } else if (setBuildMode === "outpost") {
          setBuildMode = "none";
          setHoverId = -1;
          sendAction("build_outpost", { node_id: hit }, "建造前哨失败");
        } else if (setBuildMode === "city") {
          setBuildMode = "none";
          setHoverId = -1;
          sendAction("upgrade_city", { node_id: hit }, "升级巨城失败");
        }
      });
    }

    function drawSettlersCanvas(now = 0) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "starlight_settlers" || !shell.refs.canvas || !g) return;
      const ctx = prepCanvas(shell.refs.canvas, SET_W, SET_H);
      if (!ctx) return;

      const light = getTheme() === "light";
      const seats = g.seats || [];
      const colorBySeat = {};
      seats.forEach((s, idx) => { colorBySeat[s.seat_id] = s.color || seatColorForIndex(idx); });

      // Background Starfield / Parchment
      const bgGrad = ctx.createRadialGradient(SET_W / 2, SET_H / 2, 24, SET_W / 2, SET_H / 2, SET_W * 0.62);
      if (light) {
        bgGrad.addColorStop(0, "#faf6eb");
        bgGrad.addColorStop(1, "#e7decb");
      } else {
        bgGrad.addColorStop(0, "#101a36");
        bgGrad.addColorStop(1, "#050915");
      }
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, SET_W, SET_H);

      // Subtle decorative compass ring
      ctx.save();
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.22)" : "rgba(207, 169, 98, 0.16)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(SET_W / 2, SET_H / 2, Math.min(SET_W, SET_H) * 0.46, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      const hexes = g.hexes || [];
      const nodes = g.nodes || [];
      const edges = g.edges || [];
      if (hexes.length < 2) return;

      const p0 = settlersProject(hexes[0].x, hexes[0].y);
      const p1 = settlersProject(hexes[1].x, hexes[1].y);
      const hexR = Math.hypot(p1.x - p0.x, p1.y - p0.y) / Math.sqrt(3);
      const pulse = 0.5 + 0.5 * Math.sin((now || 0) * 0.0055);

      // 1. Draw 19 Resource Hexes
      hexes.forEach((h) => {
        const pt = settlersProject(h.x, h.y);
        const rm = SET_RES_META[h.resource] || SET_RES_META.void;
        const isRolled = g.last_roll_sum && h.number === g.last_roll_sum;

        drawHexPolygon(ctx, pt.x, pt.y, hexR - 1.5);
        const hg = ctx.createRadialGradient(pt.x - hexR * 0.2, pt.y - hexR * 0.2, 4, pt.x, pt.y, hexR);
        if (light) {
          hg.addColorStop(0, "#fffdf8");
          hg.addColorStop(1, rm.lightFill);
        } else {
          hg.addColorStop(0, rm.darkFill);
          hg.addColorStop(1, "#0a1022");
        }
        ctx.fillStyle = hg;
        ctx.fill();

        ctx.lineWidth = isRolled ? 2.6 : 1.25;
        ctx.strokeStyle = isRolled
          ? "#f7dfa6"
          : (light ? "rgba(120, 92, 42, 0.42)" : "rgba(207, 169, 98, 0.34)");
        ctx.stroke();

        // Resource title above center
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.font = "700 10.5px sans-serif";
        ctx.fillStyle = light ? "#2b3650" : rm.color;
        ctx.fillText(rm.name, pt.x, pt.y - (h.number ? 17 : 0));

        // Number Token
        if (h.number) {
          const isHot = h.number === 6 || h.number === 8;
          ctx.beginPath();
          ctx.arc(pt.x, pt.y + 6, 14, 0, Math.PI * 2);
          ctx.fillStyle = isRolled
            ? "#f5d896"
            : (light ? "#fffaf0" : "rgba(7, 11, 24, 0.88)");
          ctx.fill();
          ctx.lineWidth = isRolled ? 2 : 1.2;
          ctx.strokeStyle = isHot ? "#e46b58" : (light ? "#9c7124" : "#cfa962");
          ctx.stroke();

          ctx.font = "800 13px Georgia, serif";
          ctx.fillStyle = isRolled
            ? "#111827"
            : (isHot ? "#e46b58" : (light ? "#1a233b" : "#f1eadb"));
          ctx.fillText(String(h.number), pt.x, pt.y + 5);

          // Pip dots
          const pips = Number(h.pips || 0);
          if (pips > 0) {
            const dotGap = 3.6;
            const startX = pt.x - ((pips - 1) * dotGap) / 2;
            ctx.fillStyle = isHot ? "#e46b58" : (light ? "#8c6c34" : "#cfa962");
            for (let k = 0; k < pips; k += 1) {
              ctx.beginPath();
              ctx.arc(startX + k * dotGap, pt.y + 15.5, 1.2, 0, Math.PI * 2);
              ctx.fill();
            }
          }
        }
      });

      const legal = g.legal_actions || {};
      const legalEdges = new Set(legal.buildable_edges || []);
      const legalOutposts = new Set(legal.buildable_nodes || []);
      const legalCities = new Set(legal.upgradeable_nodes || []);

      // 2. Draw 30 Star Lanes (Edges)
      edges.forEach((e) => {
        const na = nodes[e.node_a];
        const nb = nodes[e.node_b];
        if (!na || !nb) return;
        const pa = settlersProject(na.x, na.y);
        const pb = settlersProject(nb.x, nb.y);

        if (e.owner_seat_id) {
          const col = colorBySeat[e.owner_seat_id] || "#f5d896";
          ctx.save();
          ctx.lineCap = "round";
          ctx.strokeStyle = col;
          ctx.lineWidth = 6.5;
          ctx.beginPath();
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          ctx.stroke();

          ctx.strokeStyle = "rgba(255, 255, 255, 0.72)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.restore();
        } else if (setBuildMode === "lane" && g.can_act && legalEdges.has(e.edge_id)) {
          const isHov = setHoverId === e.edge_id;
          ctx.save();
          ctx.lineCap = "round";
          ctx.strokeStyle = isHov ? "#ffffff" : `rgba(247, 223, 166, ${0.55 + pulse * 0.42})`;
          ctx.lineWidth = isHov ? 7 : 5;
          ctx.setLineDash([6, 4]);
          ctx.beginPath();
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          ctx.stroke();
          ctx.setLineDash([]);

          // Midpoint badge
          const mx = (pa.x + pb.x) / 2;
          const my = (pa.y + pb.y) / 2;
          ctx.beginPath();
          ctx.arc(mx, my, isHov ? 10 : 8, 0, Math.PI * 2);
          ctx.fillStyle = isHov ? "#f5d896" : "#b8422d";
          ctx.fill();
          ctx.fillStyle = isHov ? "#111827" : "#ffffff";
          ctx.font = "800 9px sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(String(e.edge_id), mx, my);
          ctx.restore();
        } else {
          ctx.save();
          ctx.strokeStyle = light ? "rgba(120, 92, 42, 0.22)" : "rgba(207, 169, 98, 0.18)";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          ctx.stroke();
          ctx.restore();
        }
      });

      // 3. Draw 24 Buildable Nodes
      nodes.forEach((n) => {
        const pt = settlersProject(n.x, n.y);
        const canOutpost = setBuildMode === "outpost" && g.can_act && legalOutposts.has(n.node_id);
        const canCity = setBuildMode === "city" && g.can_act && legalCities.has(n.node_id);
        const isHov = setHoverId === n.node_id;

        if (canOutpost || canCity) {
          ctx.save();
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, (isHov ? 17 : 13) + pulse * 3, 0, Math.PI * 2);
          ctx.strokeStyle = isHov ? "#ffffff" : "#f7dfa6";
          ctx.lineWidth = isHov ? 2.8 : 2;
          ctx.stroke();
          ctx.fillStyle = canCity ? "rgba(245, 158, 11, 0.35)" : "rgba(56, 189, 248, 0.35)";
          ctx.fill();
          ctx.restore();
        }

        if (n.owner_seat_id) {
          const col = colorBySeat[n.owner_seat_id] || "#38bdf8";
          ctx.save();
          if (n.level >= 2) {
            // Star City ★
            drawStarShape(ctx, pt.x, pt.y, 13, 6, 5);
            ctx.fillStyle = col;
            ctx.fill();
            ctx.lineWidth = 2;
            ctx.strokeStyle = "#fff8eb";
            ctx.stroke();
          } else {
            // Outpost ○
            ctx.beginPath();
            ctx.arc(pt.x, pt.y, 8.5, 0, Math.PI * 2);
            ctx.fillStyle = col;
            ctx.fill();
            ctx.lineWidth = 2;
            ctx.strokeStyle = "#fff8eb";
            ctx.stroke();
            ctx.beginPath();
            ctx.arc(pt.x, pt.y, 3, 0, Math.PI * 2);
            ctx.fillStyle = "#070b18";
            ctx.fill();
          }
          ctx.restore();
        } else {
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, canOutpost ? 7 : 3.5, 0, Math.PI * 2);
          ctx.fillStyle = canOutpost ? "#f5d896" : (light ? "rgba(120, 92, 42, 0.45)" : "rgba(207, 169, 98, 0.45)");
          ctx.fill();
        }

        if (canOutpost || canCity) {
          ctx.font = "800 9px sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = light ? "#111827" : "#ffffff";
          ctx.fillText(`#${n.node_id}`, pt.x, pt.y - 16);
        }
      });
    }

    function renderStarlightSettlers(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.starlight_settlers.fill_ai}:${lobbyOpts.starlight_settlers.target_players}:${busy}`;
        if (renderKeys.starlight_settlers === key) return;
        renderKeys.starlight_settlers = key;
        renderLobby(sh, room, "starlight_settlers");
        return;
      }

      maybeCelebrate(room, g);

      const seats = g.seats || [];
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const legal = g.legal_actions || {};

      const turnSig = `${g.seq}:${g.phase}:${g.current_seat_id}`;
      if (setTurnSig !== turnSig) {
        setTurnSig = turnSig;
        if (!g.can_act || g.phase !== "action") {
          setBuildMode = "none";
          setHoverId = -1;
          setBankOpen = false;
          setTradeOpen = false;
        }
      }

      const rKey = `play:${g.seq}:${g.viewer_seat_id}:${busy}:${setBuildMode}:${setBankOpen}:${setBankGive}:${setBankRecv}:${setTradeOpen}:${setTradeTarget}:${JSON.stringify(setTradeGive)}:${JSON.stringify(setTradeWant)}`;
      if (renderKeys.starlight_settlers === rKey) {
        drawSettlersCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
        return;
      }
      renderKeys.starlight_settlers = rKey;

      renderCommonActiveChrome(sh, room, g, "starlight_settlers", [
        { text: `第 ${g.round || 1} 轮`, cls: "is-gold" },
        { text: `目标 ${g.target_vp || 8} VP`, cls: "is-emerald" },
        Array.isArray(g.dice)
          ? { text: g.last_roll_sum === 7 ? "⚡ 7点星云风暴" : `骰点 ${g.dice[0]}+${g.dice[1]}=${g.last_roll_sum}`, cls: g.last_roll_sum === 7 ? "is-cinnabar" : "is-info" }
          : null,
      ].filter(Boolean));

      const refs = sh.refs;

      // 1. Seats Strip
      refs.seatsBox.replaceChildren();
      seats.forEach((s, idx) => {
        const card = el(
          "div",
          `v15a-seat-card${s.is_current ? " is-current" : ""}${s.seat_id === g.viewer_seat_id ? " is-viewer" : ""}`,
        );
        const top = el("div", "v15a-seat-card-top");
        const nm = el("span", "v15a-seat-name");
        nm.append(el("span", `v15a-seat-dot is-seat-${idx % 5}`), el("span", "", s.name));
        top.append(nm, el("span", "v15a-pill is-gold", `${s.vp}/${g.target_vp || 8} VP`));

        const stats = el("div", "v15a-seat-stats");
        stats.append(
          el("span", "", `🃏 矿牌 ${s.resource_count}`),
          el("span", "", `○前哨 ${s.outposts_count}`),
          el("span", "", `★巨城 ${s.cities_count}`),
          el("span", "", `━航道 ${s.lanes_count}`),
        );
        card.append(top, stats);
        if (s.has_longest_lane) {
          card.append(el("span", "v15a-pill is-emerald", `★ 最长星路 (${s.longest_lane_len}段 +2VP)`));
        }
        if (s.last_action) card.append(el("div", "v15a-seat-last", s.last_action));
        refs.seatsBox.append(card);
      });

      // 2. Incoming Trade Pending Alert
      if (g.phase === "trade_pending" && g.pending_trade) {
        const tr = g.pending_trade;
        const fmtRes = (obj) => Object.entries(obj || {}).filter(([, n]) => n > 0).map(([r, n]) => `${SET_RES_META[r]?.name || r}×${n}`).join("、") || "无";
        refs.tradeAlert.hidden = false;
        refs.tradeAlert.replaceChildren(
          el("h3", "v15a-sec-title", `⇄ 星矿交易提案 · ${tr.proposer_name} → ${tr.target_name}`),
          el("div", "v15a-sec-meta", `${tr.proposer_name} 提供【${fmtRes(tr.give)}】换取 ${tr.target_name} 的【${fmtRes(tr.want)}】`),
        );
        if (g.can_act && viewerSeat && viewerSeat.seat_id === tr.target_seat_id) {
          const row = el("div", "v15a-row-wrap");
          const accBtn = el("button", "v15a-btn v15a-btn-primary", "接受交换");
          accBtn.type = "button";
          accBtn.disabled = busy;
          accBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("respond_trade", { accept: true }, "接受交易失败");
          });
          const rejBtn = el("button", "v15a-btn v15a-btn-danger", "拒绝");
          rejBtn.type = "button";
          rejBtn.disabled = busy;
          rejBtn.addEventListener("click", () => {
            getSfx().click?.();
            sendAction("respond_trade", { accept: false }, "拒绝交易失败");
          });
          row.append(accBtn, rejBtn);
          refs.tradeAlert.append(row);
        }
      } else {
        refs.tradeAlert.hidden = true;
      }

      // 3. Canvas & Build Mode Fallback Strip
      const modeHint = {
        none: "图例：○ 前哨 (1VP) · ★ 星穹巨城 (2VP/双倍丰收) · 6/8 为高产红标星域",
        lane: "✦ 铺设航道模式：直接点击星图上闪烁的虚线航道（或点击下方编号按钮）",
        outpost: "✦ 建造前哨模式：直接点击星图上闪烁的节点（或点击下方编号按钮）",
        city: "✦ 升级巨城模式：直接点击你的闪烁前哨（或点击下方编号按钮）",
      }[setBuildMode];
      refs.canvasHint.textContent = modeHint;

      if (g.can_act && g.phase === "action" && setBuildMode !== "none") {
        const ids = setBuildMode === "lane"
          ? (legal.buildable_edges || [])
          : (setBuildMode === "outpost" ? (legal.buildable_nodes || []) : (legal.upgradeable_nodes || []));
        refs.legalStrip.hidden = false;
        refs.legalStrip.replaceChildren();
        const lHead = el("div", "v15a-sec-head");
        const titleMap = { lane: "可选星际航道", outpost: "可选前哨节点", city: "可升级前哨" };
        lHead.append(el("h3", "v15a-sec-title", `${titleMap[setBuildMode]}（点击星图或下方快捷按钮）`));
        const cancelBtn = el("button", "v15a-btn v15a-btn-xs", "取消建造模式");
        cancelBtn.type = "button";
        cancelBtn.addEventListener("click", () => {
          setBuildMode = "none";
          setHoverId = -1;
          invalidate("starlight_settlers");
          render();
        });
        lHead.append(cancelBtn);
        refs.legalStrip.append(lHead);

        const row = el("div", "v15a-row-wrap");
        ids.forEach((id) => {
          const lbl = setBuildMode === "lane" ? `航道 #${id}` : `节点 #${id}`;
          const btn = el("button", "v15a-btn v15a-btn-xs v15a-btn-brass", lbl);
          btn.type = "button";
          btn.disabled = busy;
          btn.addEventListener("click", () => {
            getSfx().place?.();
            const act = setBuildMode === "lane" ? "build_lane" : (setBuildMode === "outpost" ? "build_outpost" : "upgrade_city");
            const keyName = setBuildMode === "lane" ? "edge_id" : "node_id";
            setBuildMode = "none";
            setHoverId = -1;
            sendAction(act, { [keyName]: id }, "建造失败");
          });
          row.append(btn);
        });
        if (!ids.length) row.append(el("span", "v15a-muted", "当前无可建造目标。"));
        refs.legalStrip.append(row);
      } else {
        refs.legalStrip.hidden = true;
      }

      // 4. Private Resources Box
      refs.resBox.replaceChildren();
      const myRes = g.my_resources || {};
      const myDevs = Array.isArray(g.my_dev_cards) ? g.my_dev_cards : [];
      const rHead = el("div", "v15a-sec-head");
      rHead.append(
        el("h3", "v15a-sec-title", viewerSeat ? "你的私密星矿仓库（仅本人可见）" : "观战视野（星矿明细保密）"),
        el("span", "v15a-sec-meta", myDevs.length ? `已研发科技：${myDevs.join("、")}` : `科技牌库剩余 ${g.dev_deck_remaining ?? 0} 张`),
      );
      refs.resBox.append(rHead);

      if (viewerSeat) {
        const rStrip = el("div", "set-res-strip");
        SET_RES_ORDER.forEach((rk) => {
          const rm = SET_RES_META[rk];
          const card = el("div", `set-res-card is-res-${rk}`);
          card.append(
            el("span", "", rm.icon),
            el("span", "set-res-count", String(myRes[rk] || 0)),
            el("span", "set-res-name", rm.name),
          );
          rStrip.append(card);
        });
        refs.resBox.append(rStrip);
      } else {
        refs.resBox.append(el("span", "v15a-muted", "遵循零作弊隐私原则，他人只能看到星矿总张数。"));
      }

      // 5. Action Controls Box
      refs.controlsBox.replaceChildren();
      const cRow = el("div", "v15a-row-wrap");
      if (g.finished) {
        cRow.append(el("span", "v15a-muted", "拓荒对局已结束。"));
      } else if (!g.can_act) {
        const cur = seats.find((s) => s.seat_id === g.current_seat_id);
        cRow.append(el("span", "v15a-muted", `等待 ${cur?.name || "对手"} 行动…`));
      } else if (g.phase === "roll") {
        const rollBtn = el("button", "v15a-btn v15a-btn-primary", "🎲 掷 2d6 星域丰收");
        rollBtn.type = "button";
        rollBtn.disabled = busy;
        rollBtn.addEventListener("click", () => {
          getSfx().place?.();
          sendAction("roll", {}, "掷骰失败");
        });
        cRow.append(rollBtn);
      } else if (g.phase === "action") {
        const laneCnt = (legal.buildable_edges || []).length;
        const outCnt = (legal.buildable_nodes || []).length;
        const cityCnt = (legal.upgradeable_nodes || []).length;
        const bankable = legal.bank_tradeable_resources || [];

        const laneBtn = el("button", `v15a-btn v15a-btn-sm${setBuildMode === "lane" ? " is-active" : ""}`, `━ 铺设航道 (1铁+1曜)`);
        laneBtn.type = "button";
        laneBtn.disabled = busy || laneCnt === 0;
        laneBtn.addEventListener("click", () => {
          setBuildMode = setBuildMode === "lane" ? "none" : "lane";
          setHoverId = -1;
          getSfx().click?.();
          invalidate("starlight_settlers");
          render();
        });

        const outBtn = el("button", `v15a-btn v15a-btn-sm${setBuildMode === "outpost" ? " is-active" : ""}`, `○ 建前哨 (铁+曜+麦+醚)`);
        outBtn.type = "button";
        outBtn.disabled = busy || outCnt === 0;
        outBtn.addEventListener("click", () => {
          setBuildMode = setBuildMode === "outpost" ? "none" : "outpost";
          setHoverId = -1;
          getSfx().click?.();
          invalidate("starlight_settlers");
          render();
        });

        const cityBtn = el("button", `v15a-btn v15a-btn-sm${setBuildMode === "city" ? " is-active" : ""}`, `★ 升巨城 (2晶+2麦)`);
        cityBtn.type = "button";
        cityBtn.disabled = busy || cityCnt === 0;
        cityBtn.addEventListener("click", () => {
          setBuildMode = setBuildMode === "city" ? "none" : "city";
          setHoverId = -1;
          getSfx().click?.();
          invalidate("starlight_settlers");
          render();
        });

        const devBtn = el("button", "v15a-btn v15a-btn-sm v15a-btn-brass", "✦ 买科技卡 (晶+醚+麦)");
        devBtn.type = "button";
        devBtn.disabled = busy || !legal.can_buy_dev;
        devBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction("buy_dev", {}, "购买科技卡失败");
        });

        const bkBtn = el("button", `v15a-btn v15a-btn-sm${setBankOpen ? " is-active" : ""}`, "🏦 银行 4:1");
        bkBtn.type = "button";
        bkBtn.disabled = busy || bankable.length === 0;
        bkBtn.addEventListener("click", () => {
          setBankOpen = !setBankOpen;
          if (setBankOpen) {
            setTradeOpen = false;
            if (!bankable.includes(setBankGive)) setBankGive = bankable[0] || "";
            if (setBankRecv === setBankGive) setBankRecv = SET_RES_ORDER.find((r) => r !== setBankGive) || "crystal";
          }
          invalidate("starlight_settlers");
          render();
        });

        const ptBtn = el("button", `v15a-btn v15a-btn-sm${setTradeOpen ? " is-active" : ""}`, "⇄ 玩家交易");
        ptBtn.type = "button";
        ptBtn.disabled = busy || Object.values(myRes).reduce((a, b) => a + b, 0) <= 0;
        ptBtn.addEventListener("click", () => {
          setTradeOpen = !setTradeOpen;
          if (setTradeOpen) {
            setBankOpen = false;
            const opp = seats.find((s) => s.seat_id !== viewerSeat?.seat_id);
            if (!setTradeTarget || setTradeTarget === viewerSeat?.seat_id) setTradeTarget = opp?.seat_id || "";
          }
          invalidate("starlight_settlers");
          render();
        });

        const endBtn = el("button", "v15a-btn v15a-btn-primary", "结束回合");
        endBtn.type = "button";
        endBtn.disabled = busy;
        endBtn.addEventListener("click", () => {
          setBuildMode = "none";
          setBankOpen = false;
          setTradeOpen = false;
          getSfx().click?.();
          sendAction("end_turn", {}, "结束回合失败");
        });

        cRow.append(laneBtn, outBtn, cityBtn, devBtn, bkBtn, ptBtn, endBtn);
      }
      refs.controlsBox.append(cRow);

      // 6. Bank 4:1 Panel
      const bankable = legal.bank_tradeable_resources || [];
      if (setBankOpen && g.can_act && g.phase === "action" && bankable.length) {
        if (!bankable.includes(setBankGive)) setBankGive = bankable[0];
        if (setBankRecv === setBankGive) setBankRecv = SET_RES_ORDER.find((r) => r !== setBankGive) || "crystal";
        refs.bankBox.hidden = false;
        refs.bankBox.replaceChildren();
        refs.bankBox.append(el("h3", "v15a-sec-title", "🏦 星际银行 4:1 兑换"));

        const gRow = el("div", "v15a-row-wrap");
        gRow.append(el("span", "v15a-sec-meta", "付出 4 份："));
        bankable.forEach((r) => {
          const b = el("button", `v15a-btn v15a-btn-xs${setBankGive === r ? " is-active" : ""}`, `${SET_RES_META[r].icon} ${SET_RES_META[r].name}`);
          b.type = "button";
          b.addEventListener("click", () => {
            setBankGive = r;
            if (setBankRecv === r) setBankRecv = SET_RES_ORDER.find((k) => k !== r) || "crystal";
            invalidate("starlight_settlers");
            render();
          });
          gRow.append(b);
        });

        const rRow = el("div", "v15a-row-wrap");
        rRow.append(el("span", "v15a-sec-meta", "换取 1 份："));
        SET_RES_ORDER.filter((r) => r !== setBankGive).forEach((r) => {
          const b = el("button", `v15a-btn v15a-btn-xs${setBankRecv === r ? " is-active" : ""}`, `${SET_RES_META[r].icon} ${SET_RES_META[r].name}`);
          b.type = "button";
          b.addEventListener("click", () => {
            setBankRecv = r;
            invalidate("starlight_settlers");
            render();
          });
          rRow.append(b);
        });

        const doBtn = el("button", "v15a-btn v15a-btn-primary v15a-btn-sm", `确认 4 ${SET_RES_META[setBankGive].name} → 1 ${SET_RES_META[setBankRecv].name}`);
        doBtn.type = "button";
        doBtn.disabled = busy;
        doBtn.addEventListener("click", () => {
          getSfx().chime?.();
          setBankOpen = false;
          sendAction("bank_trade", { give: setBankGive, receive: setBankRecv }, "银行兑换失败");
        });
        refs.bankBox.append(gRow, rRow, doBtn);
      } else {
        refs.bankBox.hidden = true;
      }

      // 7. Player Resource Trade Panel
      if (setTradeOpen && g.can_act && g.phase === "action" && viewerSeat) {
        const opps = seats.filter((s) => s.seat_id !== viewerSeat.seat_id);
        const target = opps.find((s) => s.seat_id === setTradeTarget) || opps[0];
        if (target) setTradeTarget = target.seat_id;
        refs.playerTradeBox.hidden = false;
        refs.playerTradeBox.replaceChildren();

        const pHead = el("div", "v15a-sec-head");
        pHead.append(el("h3", "v15a-sec-title", "⇄ 发起玩家星矿交易"));
        const oppBar = el("div", "v15a-row-wrap");
        opps.forEach((o) => {
          const ob = el("button", `v15a-btn v15a-btn-xs${o.seat_id === setTradeTarget ? " is-active" : ""}`, `${o.name} (${o.resource_count}张)`);
          ob.type = "button";
          ob.addEventListener("click", () => {
            setTradeTarget = o.seat_id;
            invalidate("starlight_settlers");
            render();
          });
          oppBar.append(ob);
        });
        pHead.append(oppBar);
        refs.playerTradeBox.append(pHead);

        const buildResRow = (label, mapObj, maxMap) => {
          const wrap = el("div", "v15a-card-box");
          wrap.append(el("span", "v15a-sec-meta", label));
          const grid = el("div", "set-trade-grid");
          SET_RES_ORDER.forEach((rk) => {
            const maxVal = maxMap ? Number(maxMap[rk] || 0) : 4;
            mapObj[rk] = clamp(Number(mapObj[rk] || 0), 0, maxVal);
            const cell = el("div", "set-trade-stepper");
            cell.append(el("span", "set-res-name", `${SET_RES_META[rk].icon}${SET_RES_META[rk].short}`));
            const row = el("div", "v15a-row-wrap");
            const mb = el("button", "v15a-btn v15a-btn-xs", "-");
            mb.type = "button";
            mb.disabled = mapObj[rk] <= 0;
            mb.addEventListener("click", () => {
              mapObj[rk] = Math.max(0, mapObj[rk] - 1);
              invalidate("starlight_settlers");
              render();
            });
            const pb = el("button", "v15a-btn v15a-btn-xs", "+");
            pb.type = "button";
            pb.disabled = mapObj[rk] >= maxVal;
            pb.addEventListener("click", () => {
              mapObj[rk] = Math.min(maxVal, mapObj[rk] + 1);
              invalidate("starlight_settlers");
              render();
            });
            row.append(mb, el("strong", "", String(mapObj[rk])), pb);
            cell.append(row);
            grid.append(cell);
          });
          wrap.append(grid);
          return wrap;
        };

        refs.playerTradeBox.append(
          buildResRow("你提供：", setTradeGive, myRes),
          buildResRow(`向 ${target?.name || ""} 索取：`, setTradeWant, null),
        );

        const gTotal = Object.values(setTradeGive).reduce((a, b) => a + b, 0);
        const wTotal = Object.values(setTradeWant).reduce((a, b) => a + b, 0);
        const submitBtn = el("button", "v15a-btn v15a-btn-primary v15a-btn-sm", `向 ${target?.name || ""} 发送矿产交易`);
        submitBtn.type = "button";
        submitBtn.disabled = busy || !target || gTotal <= 0 || wTotal <= 0;
        submitBtn.addEventListener("click", () => {
          const give = {};
          const want = {};
          SET_RES_ORDER.forEach((rk) => {
            if (setTradeGive[rk] > 0) give[rk] = setTradeGive[rk];
            if (setTradeWant[rk] > 0) want[rk] = setTradeWant[rk];
            setTradeGive[rk] = 0;
            setTradeWant[rk] = 0;
          });
          setTradeOpen = false;
          getSfx().place?.();
          sendAction("offer_trade", { target_seat_id: target.seat_id, give, want }, "发起矿产交易失败");
        });
        refs.playerTradeBox.append(submitBtn);
      } else {
        refs.playerTradeBox.hidden = true;
      }

      drawSettlersCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ======================================================================
       GAME 4: AUTO BATTLER (星穹迷你自走棋 — 5×5 Tactical Arena & 60fps Replay)
       ====================================================================== */

    function abGridMetrics() {
      const padX = 56;
      const padTop = 44;
      const padBot = 36;
      const cellW = (AB_W - padX * 2) / 5;
      const cellH = (AB_H - padTop - padBot) / 5;
      return { padX, padTop, cellW, cellH };
    }

    function abCellCenter(r, c) {
      const m = abGridMetrics();
      return {
        x: m.padX + (c + 0.5) * m.cellW,
        y: m.padTop + (r + 0.5) * m.cellH,
      };
    }

    function abPointToCell(pt) {
      if (!pt) return null;
      const m = abGridMetrics();
      const c = Math.floor((pt.x - m.padX) / m.cellW);
      const r = Math.floor((pt.y - m.padTop) / m.cellH);
      if (r < 0 || r >= 5 || c < 0 || c >= 5) return null;
      return { r, c };
    }

    function initAbReplay(replay, viewerSeatId) {
      if (!replay) {
        abReplayState = null;
        return;
      }
      const flip = Boolean(viewerSeatId && replay.seat_b_id === viewerSeatId);
      const units = {};
      (replay.units_initial || []).forEach((u) => {
        const dr = flip ? 4 - u.row : u.row;
        const dc = flip ? 4 - u.col : u.col;
        const pos = abCellCenter(dr, dc);
        units[u.id] = {
          ...u,
          dispR: dr,
          dispC: dc,
          x: pos.x,
          y: pos.y,
          fromX: pos.x,
          fromY: pos.y,
          toX: pos.x,
          toY: pos.y,
          moveProg: 1,
          hitFlash: 0,
          castPulse: 0,
          alive: true,
        };
      });

      // Group events by tick in exact sorted order
      const ticksMap = new Map();
      (replay.events || []).forEach((ev) => {
        const tk = Number(ev.tick || 1);
        if (!ticksMap.has(tk)) ticksMap.set(tk, []);
        ticksMap.get(tk).push(ev);
      });
      const tickKeys = Array.from(ticksMap.keys()).sort((a, b) => a - b);
      const buckets = tickKeys.map((tk) => ({ tick: tk, events: ticksMap.get(tk) }));

      abReplayState = {
        replay,
        flip,
        units,
        buckets,
        bucketIdx: 0,
        tickTimerMs: 0,
        done: buckets.length === 0,
        projectiles: [],
        floats: [],
        particles: [],
        rings: [],
      };
      abLastFrameTs = performance.now();
    }

    function applyAbReplayBucket(st, bucket) {
      const lite = isLite();
      bucket.events.forEach((ev) => {
        const srcU = st.units[ev.src];
        const dstU = st.units[ev.dst];

        if (ev.type === "move" && srcU && Array.isArray(ev.to)) {
          const dr = st.flip ? 4 - ev.to[0] : ev.to[0];
          const dc = st.flip ? 4 - ev.to[1] : ev.to[1];
          const nextPos = abCellCenter(dr, dc);
          srcU.fromX = srcU.x;
          srcU.fromY = srcU.y;
          srcU.toX = nextPos.x;
          srcU.toY = nextPos.y;
          srcU.dispR = dr;
          srcU.dispC = dc;
          srcU.moveProg = 0;
        } else if ((ev.type === "attack" || ev.type === "skill" || ev.type === "thorns") && dstU) {
          dstU.hp = Number(ev.hp_after ?? dstU.hp);
          if (ev.shield_after !== undefined) dstU.shield = Number(ev.shield_after);
          dstU.hitFlash = 1;
          if (srcU) {
            const isSkill = ev.type === "skill";
            if (isSkill) srcU.castPulse = 1;
            const col = ev.type === "thorns"
              ? "#f59e0b"
              : (isSkill ? "#c084fc" : (srcU.side === "A" ? "#38bdf8" : "#f43f5e"));
            st.projectiles.push({
              x0: srcU.x,
              y0: srcU.y,
              x1: dstU.x,
              y1: dstU.y,
              t: 0,
              dur: isSkill ? 280 : 210,
              color: col,
              width: isSkill ? 4 : 2.5,
            });
          }
          st.floats.push({
            x: dstU.x + (Math.random() - 0.5) * 18,
            y: dstU.y - 18,
            text: ev.crit ? `暴击 -${ev.dmg}!` : `-${ev.dmg}`,
            color: ev.crit ? "#facc15" : (ev.type === "skill" ? "#d8b4fe" : "#fb7185"),
            t: 0,
            dur: 760,
            bold: Boolean(ev.crit || ev.type === "skill"),
          });
          if (ev.skill && ev.type === "skill" && srcU) {
            st.floats.push({
              x: srcU.x,
              y: srcU.y - 26,
              text: `✦ ${ev.skill}`,
              color: "#f7dfa6",
              t: 0,
              dur: 850,
              bold: true,
            });
          }
        } else if (ev.type === "heal" && dstU) {
          dstU.hp = Number(ev.hp_after ?? dstU.hp);
          const amt = Number(ev.heal || Math.abs(ev.dmg || 0));
          if (srcU && srcU.id !== dstU.id) {
            st.projectiles.push({
              x0: srcU.x,
              y0: srcU.y,
              x1: dstU.x,
              y1: dstU.y,
              t: 0,
              dur: 260,
              color: "#34d399",
              width: 3,
            });
          }
          st.rings.push({ x: dstU.x, y: dstU.y, r: 8, maxR: 30, color: "#34d399", t: 0, dur: 400 });
          st.floats.push({
            x: dstU.x,
            y: dstU.y - 20,
            text: `+${amt}`,
            color: "#6ee7b7",
            t: 0,
            dur: 700,
            bold: true,
          });
        } else if (ev.type === "shield" && dstU) {
          dstU.shield = Number(ev.shield_after ?? dstU.shield);
          st.rings.push({ x: dstU.x, y: dstU.y, r: 10, maxR: 32, color: "#38bdf8", t: 0, dur: 420 });
          st.floats.push({
            x: dstU.x,
            y: dstU.y - 22,
            text: `🛡+${ev.shield || 0}`,
            color: "#7dd3fc",
            t: 0,
            dur: 680,
            bold: false,
          });
        } else if (ev.type === "death" && dstU) {
          dstU.alive = false;
          dstU.hp = 0;
          const cnt = lite ? 5 : 14;
          for (let i = 0; i < cnt; i += 1) {
            const ang = (Math.PI * 2 * i) / cnt + Math.random() * 0.4;
            const spd = 45 + Math.random() * 85;
            st.particles.push({
              x: dstU.x,
              y: dstU.y,
              vx: Math.cos(ang) * spd,
              vy: Math.sin(ang) * spd,
              color: dstU.side === "A" ? "#7dd3fc" : "#fda4af",
              t: 0,
              dur: 520,
              size: 2.5 + Math.random() * 2.5,
            });
          }
          st.rings.push({ x: dstU.x, y: dstU.y, r: 6, maxR: 38, color: "#f5d896", t: 0, dur: 460 });
        }
      });
    }

    function stepAbReplay(now) {
      const st = abReplayState;
      if (!st) return;
      const dt = clamp((now - (abLastFrameTs || now)), 0, 80);
      abLastFrameTs = now;
      const scaledDt = dt * abReplaySpeed;

      // Advance unit glides & flashes
      Object.values(st.units).forEach((u) => {
        if (u.moveProg < 1) {
          u.moveProg = Math.min(1, u.moveProg + scaledDt / 260);
          const ease = 1 - Math.pow(1 - u.moveProg, 3);
          u.x = u.fromX + (u.toX - u.fromX) * ease;
          u.y = u.fromY + (u.toY - u.fromY) * ease;
        }
        if (u.hitFlash > 0) u.hitFlash = Math.max(0, u.hitFlash - dt / 220);
        if (u.castPulse > 0) u.castPulse = Math.max(0, u.castPulse - dt / 360);
      });

      // Advance projectiles, floats, particles, rings
      st.projectiles = st.projectiles.filter((p) => { p.t += scaledDt; return p.t < p.dur; });
      st.floats = st.floats.filter((f) => { f.t += dt; return f.t < f.dur; });
      st.rings = st.rings.filter((r) => { r.t += dt; return r.t < r.dur; });
      st.particles = st.particles.filter((p) => {
        p.t += dt;
        p.x += (p.vx * dt) / 1000;
        p.y += (p.vy * dt) / 1000;
        p.vx *= 0.94;
        p.vy *= 0.94;
        return p.t < p.dur;
      });

      // Fire next tick bucket
      if (!st.done) {
        st.tickTimerMs += scaledDt;
        const tickGap = 440;
        if (st.tickTimerMs >= tickGap) {
          st.tickTimerMs -= tickGap;
          if (st.bucketIdx < st.buckets.length) {
            applyAbReplayBucket(st, st.buckets[st.bucketIdx]);
            st.bucketIdx += 1;
          }
          if (st.bucketIdx >= st.buckets.length) {
            st.done = true;
          }
        }
      }
    }

    function fastForwardAbReplay() {
      const st = abReplayState;
      if (!st) return;
      while (st.bucketIdx < st.buckets.length) {
        applyAbReplayBucket(st, st.buckets[st.bucketIdx]);
        st.bucketIdx += 1;
      }
      Object.values(st.units).forEach((u) => {
        u.x = u.toX;
        u.y = u.toY;
        u.moveProg = 1;
      });
      st.projectiles = [];
      st.done = true;
      drawAutoBattlerCanvas(performance.now());
    }

    function bindAutoBattlerCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!room || room.game_type !== "auto_battler" || !g || g.phase !== "prep") return;
        const cell = abPointToCell(canvasPoint(canvas, ev, AB_W, AB_H));
        const same = (!cell && !abHoverCell) || (cell && abHoverCell && cell.r === abHoverCell.r && cell.c === abHoverCell.c);
        if (!same) {
          abHoverCell = cell;
          drawAutoBattlerCanvas(performance.now());
        }
      });
      canvas.addEventListener("pointerleave", () => {
        if (abHoverCell) {
          abHoverCell = null;
          drawAutoBattlerCanvas(performance.now());
        }
      });
      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!room || room.game_type !== "auto_battler" || !g || busy) return;
        if (g.phase !== "prep" || !g.can_act) return;
        const cell = abPointToCell(canvasPoint(canvas, ev, AB_W, AB_H));
        if (!cell || (cell.r !== 3 && cell.r !== 4)) return;

        const myBoard = g.my_board || [];
        const unitAtCell = myBoard.find((u) => u.row === cell.r && u.col === cell.c);

        if (abSelectedUnitId) {
          if (unitAtCell && unitAtCell.unit_id === abSelectedUnitId) {
            abSelectedUnitId = "";
            getSfx().click?.();
            invalidate("auto_battler");
            render();
            return;
          }
          const uid = abSelectedUnitId;
          abSelectedUnitId = "";
          getSfx().place?.();
          sendAction("deploy", { unit_id: uid, row: cell.r, col: cell.c }, "部署棋子失败");
        } else if (unitAtCell) {
          abSelectedUnitId = unitAtCell.unit_id;
          getSfx().click?.();
          invalidate("auto_battler");
          render();
        }
      });
    }

    function drawAbUnitToken(ctx, x, y, u, isFriendly, light) {
      const mainSyn = (u.synergies && u.synergies[0]) || "knight";
      const synCol = AB_SYN_COLORS[mainSyn] || "#cfa962";
      const radius = 23 + (u.star >= 2 ? 2.5 : 0);

      ctx.save();
      if (u.castPulse > 0) {
        ctx.beginPath();
        ctx.arc(x, y, radius + 5 + (1 - u.castPulse) * 14, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(247, 223, 166, ${u.castPulse * 0.85})`;
        ctx.lineWidth = 3;
        ctx.stroke();
      }

      // Base medallion
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, Math.PI * 2);
      ctx.fillStyle = u.hitFlash > 0.25
        ? "#ffffff"
        : (isFriendly
          ? (light ? "#1e3a5f" : "#102845")
          : (light ? "#5c1b29" : "#3a1120"));
      ctx.fill();
      ctx.lineWidth = u.star >= 2 ? 3 : 2;
      ctx.strokeStyle = isFriendly ? "#38bdf8" : "#f43f5e";
      ctx.stroke();

      // Inner synergy arc
      ctx.beginPath();
      ctx.arc(x, y, radius - 4, 0, Math.PI * 2);
      ctx.strokeStyle = synCol;
      ctx.lineWidth = 1.4;
      ctx.stroke();

      // Role icon + short name
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = "700 13px sans-serif";
      ctx.fillStyle = "#f8fafc";
      ctx.fillText(AB_SYN_ICONS[mainSyn] || "✦", x, y - 5);

      ctx.font = "700 9.5px sans-serif";
      ctx.fillStyle = "#f1eadb";
      ctx.fillText(String(u.name || "").slice(0, 4), x, y + 9);

      // Star badge on top
      if (u.star >= 1) {
        ctx.font = "800 10px sans-serif";
        ctx.fillStyle = u.star >= 3 ? "#f43f5e" : (u.star === 2 ? "#facc15" : "#e2e8f0");
        ctx.fillText("★".repeat(u.star), x, y - radius - 6);
      }

      // HP & Shield bar below token
      const bw = 44;
      const bh = 6;
      const bx = x - bw / 2;
      const by = y + radius + 3;
      const maxHp = Math.max(1, Number(u.max_hp || u.hp || 1));
      const curHp = clamp(Number(u.hp ?? maxHp), 0, maxHp);
      const shield = Math.max(0, Number(u.shield || 0));

      ctx.fillStyle = "rgba(5, 9, 22, 0.88)";
      ctx.fillRect(bx, by, bw, bh);
      ctx.fillStyle = isFriendly ? "#10b981" : "#f43f5e";
      ctx.fillRect(bx + 1, by + 1, (bw - 2) * (curHp / maxHp), bh - 2);
      if (shield > 0) {
        const shW = Math.min(bw - 2, (bw - 2) * (shield / maxHp));
        ctx.fillStyle = "#38bdf8";
        ctx.fillRect(bx + 1, by + 1, shW, 2.2);
      }
      ctx.strokeStyle = "rgba(247, 223, 166, 0.45)";
      ctx.lineWidth = 0.8;
      ctx.strokeRect(bx, by, bw, bh);
      ctx.restore();
    }

    function drawAutoBattlerCanvas(now = 0) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "auto_battler" || !shell.refs.canvas || !g) return;
      const ctx = prepCanvas(shell.refs.canvas, AB_W, AB_H);
      if (!ctx) return;

      const light = getTheme() === "light";
      const m = abGridMetrics();

      // Arena background
      const grad = ctx.createLinearGradient(0, 0, 0, AB_H);
      if (light) {
        grad.addColorStop(0, "#ede4d3");
        grad.addColorStop(0.5, "#faf6ec");
        grad.addColorStop(1, "#e5dac5");
      } else {
        grad.addColorStop(0, "#121028");
        grad.addColorStop(0.5, "#091229");
        grad.addColorStop(1, "#0d1b36");
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, AB_W, AB_H);

      // Draw 5×5 tactical cells
      const isPrep = g.phase === "prep";
      const pulse = 0.5 + 0.5 * Math.sin((now || 0) * 0.006);

      for (let r = 0; r < 5; r += 1) {
        for (let c = 0; c < 5; c += 1) {
          const x = m.padX + c * m.cellW + 2;
          const y = m.padTop + r * m.cellH + 2;
          const w = m.cellW - 4;
          const h = m.cellH - 4;
          const isDeployRow = r === 3 || r === 4;
          const isHov = isPrep && abHoverCell && abHoverCell.r === r && abHoverCell.c === c && isDeployRow;

          drawRoundedRect(ctx, x, y, w, h, 4);
          if (isPrep && isDeployRow) {
            ctx.fillStyle = isHov
              ? (light ? "rgba(156, 113, 36, 0.28)" : "rgba(247, 223, 166, 0.22)")
              : (abSelectedUnitId
                ? (light ? `rgba(156, 113, 36, ${0.12 + pulse * 0.12})` : `rgba(212, 174, 100, ${0.12 + pulse * 0.12})`)
                : (light ? "rgba(156, 113, 36, 0.09)" : "rgba(212, 174, 100, 0.08)"));
          } else {
            ctx.fillStyle = light ? "rgba(30, 41, 59, 0.05)" : "rgba(255, 255, 255, 0.03)";
          }
          ctx.fill();

          ctx.lineWidth = isHov ? 2 : 1;
          ctx.strokeStyle = isPrep && isDeployRow
            ? (abSelectedUnitId ? "#f7dfa6" : (light ? "rgba(156, 113, 36, 0.42)" : "rgba(207, 169, 98, 0.38)"))
            : (light ? "rgba(100, 116, 139, 0.22)" : "rgba(148, 163, 184, 0.15)");
          ctx.stroke();
        }
      }

      // Dividing midline
      const midY = m.padTop + 2.5 * m.cellH;
      ctx.save();
      ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.35)" : "rgba(207, 169, 98, 0.28)";
      ctx.setLineDash([6, 6]);
      ctx.beginPath();
      ctx.moveTo(m.padX, midY);
      ctx.lineTo(AB_W - m.padX, midY);
      ctx.stroke();
      ctx.restore();

      if (isPrep) {
        // Header labels
        ctx.textAlign = "center";
        ctx.font = "700 12px sans-serif";
        ctx.fillStyle = light ? "#64748b" : "#94a3b8";
        ctx.fillText("▲ 敌军星阵地平线（开战后敌方列阵于第 0–1 行）", AB_W / 2, 24);
        ctx.fillStyle = light ? "#9c7124" : "#f7dfa6";
        ctx.fillText(`▼ 己方布阵区（第 3–4 行 · 当前上阵 ${(g.my_board || []).length}/${g.team_cap || 2}）`, AB_W / 2, AB_H - 14);

        // Draw my deployed units
        (g.my_board || []).forEach((u) => {
          const pt = abCellCenter(u.row, u.col);
          if (abSelectedUnitId === u.unit_id) {
            ctx.save();
            ctx.beginPath();
            ctx.arc(pt.x, pt.y, 29, 0, Math.PI * 2);
            ctx.strokeStyle = "#f7dfa6";
            ctx.lineWidth = 2.5;
            ctx.setLineDash([5, 4]);
            ctx.stroke();
            ctx.restore();
          }
          drawAbUnitToken(ctx, pt.x, pt.y, { ...u, max_hp: u.hp }, true, light);
        });
      } else if (abReplayState) {
        const st = abReplayState;
        const rep = st.replay;
        const topName = st.flip ? rep.seat_a_name : rep.seat_b_name;
        const botName = st.flip ? rep.seat_b_name : rep.seat_a_name;
        const botSide = st.flip ? "B" : "A";

        ctx.textAlign = "center";
        ctx.font = "800 12px sans-serif";
        ctx.fillStyle = "#fb7185";
        ctx.fillText(`▲ 敌方：${topName}`, AB_W / 2, 24);
        ctx.fillStyle = "#7dd3fc";
        ctx.fillText(`▼ 我方视角：${botName}`, AB_W / 2, AB_H - 14);

        // Rings
        st.rings.forEach((rg) => {
          const p = rg.t / rg.dur;
          ctx.save();
          ctx.beginPath();
          ctx.arc(rg.x, rg.y, rg.r + (rg.maxR - rg.r) * p, 0, Math.PI * 2);
          ctx.strokeStyle = rg.color;
          ctx.globalAlpha = 1 - p;
          ctx.lineWidth = 2.5;
          ctx.stroke();
          ctx.restore();
        });

        // Living units
        Object.values(st.units).forEach((u) => {
          if (!u.alive) return;
          drawAbUnitToken(ctx, u.x, u.y, u, u.side === botSide, light);
        });

        // Projectiles / Laser bolts
        st.projectiles.forEach((pr) => {
          const p = pr.t / pr.dur;
          const cx = pr.x0 + (pr.x1 - pr.x0) * p;
          const cy = pr.y0 + (pr.y1 - pr.y0) * p;
          const tail = Math.max(0, p - 0.25);
          const tx = pr.x0 + (pr.x1 - pr.x0) * tail;
          const ty = pr.y0 + (pr.y1 - pr.y0) * tail;
          ctx.save();
          ctx.strokeStyle = pr.color;
          ctx.lineWidth = pr.width;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.moveTo(tx, ty);
          ctx.lineTo(cx, cy);
          ctx.stroke();
          ctx.beginPath();
          ctx.arc(cx, cy, pr.width + 1.2, 0, Math.PI * 2);
          ctx.fillStyle = "#ffffff";
          ctx.fill();
          ctx.restore();
        });

        // KO Shatter Particles
        st.particles.forEach((pt) => {
          const alpha = 1 - pt.t / pt.dur;
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.fillStyle = pt.color;
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, pt.size, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        });

        // Floating Damage / Heal / Skill Texts
        st.floats.forEach((fl) => {
          const p = fl.t / fl.dur;
          ctx.save();
          ctx.globalAlpha = Math.min(1, (1 - p) * 1.4);
          ctx.font = fl.bold ? "900 13px sans-serif" : "800 11.5px sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = "#050916";
          ctx.fillText(fl.text, fl.x + 1, fl.y - p * 26 + 1);
          ctx.fillStyle = fl.color;
          ctx.fillText(fl.text, fl.x, fl.y - p * 26);
          ctx.restore();
        });

        // Final Result Stamp when replay finishes
        if (st.done) {
          const wonSide = rep.winner_side;
          const winName = wonSide === "A" ? rep.seat_a_name : (wonSide === "B" ? rep.seat_b_name : "平局");
          ctx.save();
          drawRoundedRect(ctx, AB_W / 2 - 150, AB_H / 2 - 28, 300, 56, 4);
          ctx.fillStyle = "rgba(7, 11, 24, 0.88)";
          ctx.fill();
          ctx.lineWidth = 1.8;
          ctx.strokeStyle = "#f7dfa6";
          ctx.stroke();
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.font = "800 15px Georgia, serif";
          ctx.fillStyle = "#f7dfa6";
          ctx.fillText(wonSide === "draw" ? "⚔ 势均力敌 · 双方平局" : `✦ 胜者：${winName}`, AB_W / 2, AB_H / 2 - 7);
          ctx.font = "700 11.5px sans-serif";
          ctx.fillStyle = "#fda4af";
          ctx.fillText(`造成 ${rep.hp_damage || 0} 点生命伤害（存活 ${rep.survivors || 0} 枚）`, AB_W / 2, AB_H / 2 + 13);
          ctx.restore();
        }
      }
    }

    function renderAutoBattler(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.auto_battler.fill_ai}:${lobbyOpts.auto_battler.target_players}:${busy}`;
        if (renderKeys.auto_battler === key) return;
        renderKeys.auto_battler = key;
        renderLobby(sh, room, "auto_battler");
        return;
      }

      maybeCelebrate(room, g);

      const seats = g.seats || [];
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const replays = Array.isArray(g.battle_replays) ? g.battle_replays : [];

      // Sync replay initialization when entering battle_replay or switching pair
      if (g.phase === "battle_replay" || (g.phase === "finished" && replays.length > 0)) {
        const roundPrefix = `${g.round}:${g.phase}:`;
        if (!abReplayKey.startsWith(roundPrefix)) {
          const myIdx = replays.findIndex(
            (rep) => g.viewer_seat_id && Array.isArray(rep.pair) && rep.pair.includes(g.viewer_seat_id) && !(rep.is_ghost_b && rep.seat_b_id === g.viewer_seat_id),
          );
          abReplayIndex = myIdx >= 0 ? myIdx : 0;
        }
        if (abReplayIndex >= replays.length) abReplayIndex = 0;
      } else {
        abReplayIndex = 0;
      }

      const activeReplay = replays[abReplayIndex] || g.my_battle_replay || replays[0] || null;
      if (g.phase === "battle_replay" || (g.phase === "finished" && activeReplay)) {
        const repKey = `${g.round}:${g.phase}:${abReplayIndex}:${activeReplay?.pair?.join("-") || ""}`;
        if (abReplayKey !== repKey) {
          abReplayKey = repKey;
          initAbReplay(activeReplay, g.viewer_seat_id);
        }
      } else {
        abReplayKey = "";
        abReplayState = null;
      }

      // Clear stale selected unit
      const allMyUnits = [...(g.my_board || []), ...(g.my_bench || [])];
      if (abSelectedUnitId && !allMyUnits.some((u) => u.unit_id === abSelectedUnitId)) {
        abSelectedUnitId = "";
      }

      const rKey = `play:${g.seq}:${g.viewer_seat_id}:${busy}:${abSelectedUnitId}:${abReplayIndex}:${abReplaySpeed}`;
      if (renderKeys.auto_battler === rKey) {
        drawAutoBattlerCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
        return;
      }
      renderKeys.auto_battler = rKey;

      renderCommonActiveChrome(sh, room, g, "auto_battler", [
        { text: `第 ${g.round || 1}/${g.max_rounds || 12} 回合`, cls: "is-gold" },
        { text: g.phase === "prep" ? "备战布阵" : (g.phase === "battle_replay" ? "战报回放" : "终局结算"), cls: "is-info" },
        viewerSeat ? { text: `💰 ${viewerSeat.gold} 金 · ♥ ${viewerSeat.hp}`, cls: "is-emerald" } : null,
      ].filter(Boolean));

      const refs = sh.refs;

      // 1. Seats Standings Strip
      refs.seatsBox.replaceChildren();
      seats.forEach((s, idx) => {
        const card = el(
          "div",
          `v15a-seat-card${s.seat_id === g.viewer_seat_id ? " is-viewer" : ""}${!s.alive ? " is-out" : ""}${g.phase === "prep" && s.alive && !s.ready ? " is-current" : ""}`,
        );
        const top = el("div", "v15a-seat-card-top");
        const nm = el("span", "v15a-seat-name");
        nm.append(el("span", `v15a-seat-dot is-seat-${idx % 5}`), el("span", "", s.name));
        top.append(nm);
        if (!s.alive) top.append(el("span", "v15a-pill is-cinnabar", "已淘汰"));
        else if (g.phase === "prep") top.append(el("span", `v15a-pill${s.ready ? " is-emerald" : " is-gold"}`, s.ready ? "✓已就绪" : "布阵中"));

        const hpProg = el("progress", `v15a-progress ${s.hp <= 8 ? "is-danger" : "is-hp"}`);
        hpProg.max = Number(s.max_hp || 30);
        hpProg.value = Number(s.hp || 0);

        const stats = el("div", "v15a-seat-stats");
        stats.append(
          el("span", "", `♥ ${s.hp}/${s.max_hp || 30}`),
          el("span", "", `💰 ${s.gold}`),
          el("span", "", `${s.wins}胜${s.losses}负`),
        );
        card.append(top, hpProg, stats);
        refs.seatsBox.append(card);
      });

      // 2. Synergy Sidebar
      refs.synergyPanel.replaceChildren();
      refs.synergyPanel.append(el("h3", "v15a-sec-title", "星灵羁绊（上阵触发）"));
      const synMap = g.my_synergies || {};
      const synMeta = Array.isArray(g.synergies_meta) ? g.synergies_meta : [];
      const sortedSyns = [...synMeta].sort((a, b) => {
        const ta = synMap[a.id]?.tier || 0;
        const tb = synMap[b.id]?.tier || 0;
        if (tb !== ta) return tb - ta;
        return (synMap[b.id]?.count || 0) - (synMap[a.id]?.count || 0);
      });
      sortedSyns.forEach((sm) => {
        const active = synMap[sm.id] || { count: 0, tier: 0 };
        const row = el("div", `ab-syn-row${active.tier >= 2 ? " is-tier-2" : (active.tier === 1 ? " is-tier-1" : "")}`);
        const top = el("div", "ab-syn-top");
        top.append(
          el("span", "", `${AB_SYN_ICONS[sm.id] || "✦"} ${sm.name}`),
          el("span", "v15a-pill is-gold", `${active.count} / ${(sm.tiers || [2, 3]).join("/")}`),
        );
        row.append(top, el("div", "ab-syn-desc", sm.desc));
        refs.synergyPanel.append(row);
      });

      // Canvas Hint
      refs.canvasHint.textContent = g.phase === "prep"
        ? (abSelectedUnitId ? "✦ 点击星盘下方第 3–4 行任意格即可部署/互换位置" : "点击备战席或场上棋子选中，再点第 3–4 行部署调整站位")
        : "60fps 实时战报回放 · 支持变速与重播";

      // 3. Battle Replay Controls Bar
      if (g.phase === "battle_replay" || (g.phase === "finished" && replays.length > 0)) {
        refs.replayBar.hidden = false;
        refs.replayBar.replaceChildren();
        const left = el("div", "v15a-row-wrap");
        if (replays.length > 1) {
          replays.forEach((rep, idx) => {
            const mb = el("button", `v15a-btn v15a-btn-xs${idx === abReplayIndex ? " is-active" : ""}`, `${shortName(rep.seat_a_name, 4)} vs ${shortName(rep.seat_b_name, 4)}`);
            mb.type = "button";
            mb.addEventListener("click", () => {
              abReplayIndex = idx;
              abReplayKey = "";
              invalidate("auto_battler");
              render();
            });
            left.append(mb);
          });
        }
        [1, 2, 3].forEach((spd) => {
          const sb = el("button", `v15a-btn v15a-btn-xs${abReplaySpeed === spd ? " is-active" : ""}`, `${spd}×速`);
          sb.type = "button";
          sb.addEventListener("click", () => {
            abReplaySpeed = spd;
            invalidate("auto_battler");
            render();
          });
          left.append(sb);
        });
        const rplBtn = el("button", "v15a-btn v15a-btn-xs", "↻ 重播");
        rplBtn.type = "button";
        rplBtn.addEventListener("click", () => {
          initAbReplay(activeReplay, g.viewer_seat_id);
          if (shouldAnimateActive()) ensureRaf();
        });
        const skipBtn = el("button", "v15a-btn v15a-btn-xs", "⏭ 跳至结果");
        skipBtn.type = "button";
        skipBtn.addEventListener("click", () => fastForwardAbReplay());
        left.append(rplBtn, skipBtn);

        const right = el("div", "v15a-row-wrap");
        if (g.phase === "battle_replay") {
          const nextBtn = el("button", "v15a-btn v15a-btn-primary", g.can_act ? "下一回合 →" : "已确认，等待其他玩家");
          nextBtn.type = "button";
          nextBtn.disabled = busy || !g.can_act;
          nextBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction("next_round", {}, "进入下一回合失败");
          });
          right.append(nextBtn);
        }
        refs.replayBar.append(left, right);
      } else {
        refs.replayBar.hidden = true;
      }

      // 4. Selected Unit Inspector (during prep)
      const selUnit = allMyUnits.find((u) => u.unit_id === abSelectedUnitId);
      if (g.phase === "prep" && selUnit && g.can_act) {
        refs.selectedBar.hidden = false;
        refs.selectedBar.replaceChildren();
        const sHead = el("div", "v15a-sec-head");
        sHead.append(
          el("h3", "v15a-sec-title", `已选中：${"★".repeat(selUnit.star)} ${selUnit.name}（HP ${selUnit.hp} · ATK ${selUnit.atk} · 射程 ${selUnit.range}）`),
          el("span", "v15a-sec-meta", `技能：${selUnit.skill_name}`),
        );
        const sRow = el("div", "v15a-row-wrap");
        if (!selUnit.deployed) {
          const quickDep = el("button", "v15a-btn v15a-btn-sm v15a-btn-primary", "一键上阵");
          quickDep.type = "button";
          quickDep.disabled = busy || (g.my_board || []).length >= (g.team_cap || 2);
          quickDep.addEventListener("click", () => {
            const occ = new Set((g.my_board || []).map((u) => `${u.row},${u.col}`));
            const rows = selUnit.range <= 1 ? [3, 4] : [4, 3];
            const cols = [2, 1, 3, 0, 4];
            let cell = null;
            for (const r of rows) {
              for (const c of cols) {
                if (!occ.has(`${r},${c}`)) { cell = { r, c }; break; }
              }
              if (cell) break;
            }
            if (!cell) return;
            abSelectedUnitId = "";
            getSfx().place?.();
            sendAction("deploy", { unit_id: selUnit.unit_id, row: cell.r, col: cell.c }, "上阵失败");
          });
          sRow.append(quickDep);
        } else {
          const bBtn = el("button", "v15a-btn v15a-btn-sm v15a-btn-brass", "撤回备战席");
          bBtn.type = "button";
          bBtn.disabled = busy || (g.my_bench || []).length >= (g.bench_limit || 6);
          bBtn.addEventListener("click", () => {
            abSelectedUnitId = "";
            getSfx().click?.();
            sendAction("bench", { unit_id: selUnit.unit_id }, "撤回失败");
          });
          sRow.append(bBtn);
        }
        const sellBtn = el("button", "v15a-btn v15a-btn-sm v15a-btn-danger", `出售 (+${selUnit.sell_value} 金)`);
        sellBtn.type = "button";
        sellBtn.disabled = busy;
        sellBtn.addEventListener("click", () => {
          abSelectedUnitId = "";
          getSfx().click?.();
          sendAction("sell_unit", { unit_id: selUnit.unit_id }, "出售失败");
        });
        const clrBtn = el("button", "v15a-btn v15a-btn-sm", "取消选中");
        clrBtn.type = "button";
        clrBtn.addEventListener("click", () => {
          abSelectedUnitId = "";
          invalidate("auto_battler");
          render();
        });
        sRow.append(sellBtn, clrBtn);
        refs.selectedBar.append(sHead, sRow);
      } else {
        refs.selectedBar.hidden = true;
      }

      // 5. Bench Strip
      refs.benchBox.hidden = g.phase !== "prep" || !viewerSeat;
      if (!refs.benchBox.hidden) {
        refs.benchBox.replaceChildren();
        const bench = g.my_bench || [];
        const bHead = el("div", "v15a-sec-head");
        bHead.append(
          el("h3", "v15a-sec-title", `备战席（${bench.length}/${g.bench_limit || 6}）`),
          el("span", "v15a-sec-meta", "点击棋子选中后，再点棋盘第 3–4 行部署或互换"),
        );
        refs.benchBox.append(bHead);

        if (!bench.length) {
          refs.benchBox.append(el("span", "v15a-muted", "备战席为空，可从下方商店招募星灵棋子。"));
        } else {
          const bGrid = el("div", "ab-bench-grid");
          bench.forEach((u) => {
            const btn = el("button", `ab-unit-chip is-cost-${u.cost}${abSelectedUnitId === u.unit_id ? " is-selected" : ""}`);
            btn.type = "button";
            btn.disabled = busy || !g.can_act;
            btn.append(
              el("span", "ab-unit-stars", `${"★".repeat(u.star)} ${u.name}`),
              el("span", "v15a-sec-meta", `HP ${u.hp} · ATK ${u.atk}`),
            );
            btn.addEventListener("click", () => {
              abSelectedUnitId = abSelectedUnitId === u.unit_id ? "" : u.unit_id;
              getSfx().click?.();
              invalidate("auto_battler");
              render();
            });
            bGrid.append(btn);
          });
          refs.benchBox.append(bGrid);
        }
      }

      // 6. Unit Shop + Ready Action Bar
      refs.shopBox.hidden = g.phase !== "prep" || !viewerSeat;
      if (!refs.shopBox.hidden) {
        refs.shopBox.replaceChildren();
        const sHead = el("div", "v15a-sec-head");
        sHead.append(
          el("h3", "v15a-sec-title", `星灵招募商店 · 持有 ${viewerSeat.gold} 金币 · 上阵 ${(g.my_board || []).length}/${g.team_cap || 2}`),
        );
        const sActions = el("div", "v15a-row-wrap");
        const rerollBtn = el("button", "v15a-btn v15a-btn-sm v15a-btn-brass", `↻ 刷新 (${g.reroll_cost || 2} 金)`);
        rerollBtn.type = "button";
        rerollBtn.disabled = busy || !g.can_act || viewerSeat.gold < (g.reroll_cost || 2);
        rerollBtn.addEventListener("click", () => {
          getSfx().click?.();
          sendAction("reroll", {}, "刷新商店失败");
        });

        const readyBtn = el("button", "v15a-btn v15a-btn-primary", viewerSeat.ready ? "✓ 已锁定布阵，等待开战" : "⚔ 准备就绪 · 开战！");
        readyBtn.type = "button";
        readyBtn.disabled = busy || !g.can_act;
        readyBtn.addEventListener("click", () => {
          abSelectedUnitId = "";
          getSfx().chime?.();
          sendAction("ready", {}, "准备失败");
        });
        sActions.append(rerollBtn, readyBtn);
        sHead.append(sActions);
        refs.shopBox.append(sHead);

        // Count owned star-1 copies to badge merge opportunities
        const star1Count = {};
        allMyUnits.forEach((u) => {
          if (u.star === 1) star1Count[u.blueprint_id] = (star1Count[u.blueprint_id] || 0) + 1;
        });

        const shopGrid = el("div", "ab-shop-grid");
        (g.my_shop || []).forEach((bp, idx) => {
          if (!bp) {
            const sold = el("div", "ab-shop-card is-sold", "已招募");
            shopGrid.append(sold);
            return;
          }
          const owned1 = star1Count[bp.id] || 0;
          const card = el("button", `ab-shop-card is-cost-${bp.cost}`);
          card.type = "button";
          card.disabled = busy || !g.can_act || viewerSeat.gold < bp.cost;
          const top = el("div", "v15a-sec-head");
          top.append(
            el("strong", "", bp.name),
            el("span", "v15a-pill is-gold", `${bp.cost}金`),
          );
          const synNames = (bp.synergies || []).map((sid) => {
            const found = synMeta.find((x) => x.id === sid);
            return `${AB_SYN_ICONS[sid] || ""}${found ? found.name.slice(0, 2) : sid}`;
          }).join(" · ");
          card.append(
            top,
            el("div", "v15a-sec-meta", synNames),
            el("div", "v15a-muted", `HP ${bp.hp} · ATK ${bp.atk} · 射程 ${bp.range}`),
            el("div", "v15a-muted", `技：${bp.skill_name}`),
          );
          if (owned1 >= 2) {
            card.append(el("span", "v15a-pill is-emerald", "✦ 买下即升 2★！"));
          } else if (owned1 === 1) {
            card.append(el("span", "v15a-pill is-info", "已有 1 枚"));
          }
          card.addEventListener("click", () => {
            getSfx().place?.();
            sendAction("buy_unit", { shop_index: idx }, "招募失败");
          });
          shopGrid.append(card);
        });
        refs.shopBox.append(shopGrid);
      }

      drawAutoBattlerCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ======================================================================
       GAME 5: STARLIGHT CHASE (星海追凶 — 24-Node Transit Graph & Zero-Cheat)
       ====================================================================== */

    function chaseProject(n) {
      return {
        x: 34 + Number(n.x || 0.5) * (CHASE_W - 68),
        y: 30 + Number(n.y || 0.5) * (CHASE_H - 60),
      };
    }

    function chaseStep2Moves(g, step1) {
      if (!g || !step1) return [];
      const seats = g.seats || [];
      const viewer = seats.find((s) => s.seat_id === g.viewer_seat_id);
      if (!viewer || viewer.role !== "thief") return [];
      const blocked = new Set(seats.filter((s) => s.role === "detective" && s.node !== null).map((s) => s.node));
      const remTickets = { ...(viewer.tickets || {}) };
      remTickets[step1.ticket] = Math.max(0, (remTickets[step1.ticket] || 0) - 1);

      const moves = [];
      (g.edges || []).forEach((e) => {
        if ((remTickets[e.type] || 0) <= 0) return;
        let dest = -1;
        if (e.from === step1.node) dest = e.to;
        else if (e.to === step1.node) dest = e.from;
        if (dest > 0 && !blocked.has(dest)) {
          moves.push({ to_node: dest, ticket: e.type });
        }
      });
      return moves;
    }

    function chaseActiveLegalMoves(g) {
      if (!g || !g.can_act || g.finished) return [];
      if (chaseDoubleMode && chaseDoubleStep1) {
        return chaseStep2Moves(g, chaseDoubleStep1);
      }
      return Array.isArray(g.legal_moves) ? g.legal_moves : [];
    }

    function chaseHitNode(g, pt) {
      if (!g || !pt) return -1;
      let bestId = -1;
      let bestD = 22;
      (g.nodes || []).forEach((n) => {
        const p = chaseProject(n);
        const d = Math.hypot(pt.x - p.x, pt.y - p.y);
        if (d < bestD) {
          bestD = d;
          bestId = n.id;
        }
      });
      return bestId;
    }

    function executeChaseStep(nodeId, ticket) {
      if (chaseDoubleMode) {
        if (!chaseDoubleStep1) {
          chaseDoubleStep1 = { node: nodeId, ticket };
          chasePendingNode = -1;
          getSfx().click?.();
          invalidate("starlight_chase");
          render();
          return;
        }
        const s1 = chaseDoubleStep1;
        chaseDoubleMode = false;
        chaseDoubleStep1 = null;
        chasePendingNode = -1;
        getSfx().chime?.();
        sendAction("double_move", {
          first_node: s1.node,
          first_ticket: s1.ticket,
          second_node: nodeId,
          second_ticket: ticket,
        }, "连动潜行失败");
        return;
      }
      chasePendingNode = -1;
      getSfx().place?.();
      sendAction("move", { to_node: nodeId, ticket }, "移动失败");
    }

    function bindChaseCanvasEvents(canvas) {
      canvas.addEventListener("pointermove", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!room || room.game_type !== "starlight_chase" || !g) return;
        const hit = chaseHitNode(g, canvasPoint(canvas, ev, CHASE_W, CHASE_H));
        if (hit !== chaseHoverNode) {
          chaseHoverNode = hit;
          drawChaseCanvas(performance.now());
        }
      });
      canvas.addEventListener("pointerleave", () => {
        if (chaseHoverNode !== -1) {
          chaseHoverNode = -1;
          drawChaseCanvas(performance.now());
        }
      });
      canvas.addEventListener("click", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!room || room.game_type !== "starlight_chase" || !g || busy || !g.can_act) return;
        const hit = chaseHitNode(g, canvasPoint(canvas, ev, CHASE_W, CHASE_H));
        if (hit < 0) return;

        const legal = chaseActiveLegalMoves(g);
        const matches = legal.filter((m) => m.to_node === hit);
        if (!matches.length) return;
        if (matches.length === 1) {
          executeChaseStep(matches[0].to_node, matches[0].ticket);
        } else {
          chasePendingNode = hit;
          getSfx().click?.();
          invalidate("starlight_chase");
          render();
        }
      });
    }

    function drawCurvedEdge(ctx, pa, pb, bend) {
      const mx = (pa.x + pb.x) / 2;
      const my = (pa.y + pb.y) / 2;
      const dx = pb.x - pa.x;
      const dy = pb.y - pa.y;
      const len = Math.hypot(dx, dy) || 1;
      const cx = mx - (dy / len) * bend;
      const cy = my + (dx / len) * bend;
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.quadraticCurveTo(cx, cy, pb.x, pb.y);
      ctx.stroke();
    }

    function drawChaseCanvas(now = 0) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!shell || shell.gameType !== "starlight_chase" || !shell.refs.canvas || !g) return;
      const ctx = prepCanvas(shell.refs.canvas, CHASE_W, CHASE_H);
      if (!ctx) return;

      const light = getTheme() === "light";
      const nodes = g.nodes || [];
      const edges = g.edges || [];
      const seats = g.seats || [];
      const nodeById = {};
      nodes.forEach((n) => { nodeById[n.id] = n; });

      // Background
      const bg = ctx.createRadialGradient(CHASE_W / 2, CHASE_H / 2, 30, CHASE_W / 2, CHASE_H / 2, CHASE_W * 0.65);
      if (light) {
        bg.addColorStop(0, "#fbf8ef");
        bg.addColorStop(1, "#e6ddca");
      } else {
        bg.addColorStop(0, "#101936");
        bg.addColorStop(1, "#050915");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, CHASE_W, CHASE_H);

      // Subtle star grid
      ctx.save();
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.12)" : "rgba(207, 169, 98, 0.08)";
      ctx.lineWidth = 1;
      for (let gx = 80; gx < CHASE_W; gx += 120) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, CHASE_H); ctx.stroke();
      }
      for (let gy = 80; gy < CHASE_H; gy += 110) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(CHASE_W, gy); ctx.stroke();
      }
      ctx.restore();

      const legal = chaseActiveLegalMoves(g);
      const legalByNode = new Map();
      legal.forEach((m) => {
        if (!legalByNode.has(m.to_node)) legalByNode.set(m.to_node, []);
        legalByNode.get(m.to_node).push(m.ticket);
      });

      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id);
      const originNodeId = chaseDoubleMode && chaseDoubleStep1
        ? chaseDoubleStep1.node
        : (viewerSeat?.node ?? null);

      const pulse = 0.5 + 0.5 * Math.sin((now || 0) * 0.006);

      // 1. Draw Transit Edges
      edges.forEach((e) => {
        if (e.type === "shadow" && !chaseShowShadow) return;
        const na = nodeById[e.from];
        const nb = nodeById[e.to];
        if (!na || !nb) return;
        const pa = chaseProject(na);
        const pb = chaseProject(nb);

        const isLegalEdge = g.can_act && originNodeId !== null && (
          (e.from === originNodeId && legalByNode.get(e.to)?.includes(e.type)) ||
          (e.to === originNodeId && legalByNode.get(e.from)?.includes(e.type))
        );

        ctx.save();
        if (e.type === "rail") {
          ctx.strokeStyle = isLegalEdge
            ? "#f7dfa6"
            : (light ? "rgba(140, 108, 52, 0.36)" : "rgba(207, 169, 98, 0.30)");
          ctx.lineWidth = isLegalEdge ? 3.2 : 1.7;
          ctx.beginPath();
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          ctx.stroke();
        } else if (e.type === "warp") {
          ctx.strokeStyle = isLegalEdge
            ? "#7dd3fc"
            : (light ? "rgba(2, 132, 199, 0.30)" : "rgba(56, 189, 248, 0.28)");
          ctx.lineWidth = isLegalEdge ? 3 : 1.4;
          ctx.setLineDash([7, 5]);
          drawCurvedEdge(ctx, pa, pb, 16);
        } else {
          ctx.strokeStyle = isLegalEdge
            ? "#d8b4fe"
            : (light ? "rgba(126, 34, 206, 0.22)" : "rgba(168, 85, 247, 0.24)");
          ctx.lineWidth = isLegalEdge ? 2.8 : 1.2;
          ctx.setLineDash([3, 5]);
          drawCurvedEdge(ctx, pa, pb, -16);
        }
        ctx.restore();
      });

      // 2. Post-match Revealed Thief Full Escape Path (ONLY when finished)
      if (g.finished && Array.isArray(g.thief_full_path) && g.thief_full_path.length > 1) {
        ctx.save();
        ctx.strokeStyle = "rgba(244, 63, 94, 0.88)";
        ctx.lineWidth = 3;
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        g.thief_full_path.forEach((step, idx) => {
          const n = nodeById[step.node];
          if (!n) return;
          const p = chaseProject(n);
          if (idx === 0) ctx.moveTo(p.x, p.y);
          else ctx.lineTo(p.x, p.y);
        });
        ctx.stroke();
        ctx.restore();
      }

      // Double-move step 1 marker line
      if (chaseDoubleMode && chaseDoubleStep1 && viewerSeat?.node) {
        const p0 = chaseProject(nodeById[viewerSeat.node]);
        const p1 = chaseProject(nodeById[chaseDoubleStep1.node]);
        if (p0 && p1) {
          ctx.save();
          ctx.strokeStyle = "#f43f5e";
          ctx.lineWidth = 3.5;
          ctx.beginPath();
          ctx.moveTo(p0.x, p0.y);
          ctx.lineTo(p1.x, p1.y);
          ctx.stroke();
          ctx.restore();
        }
      }

      // 3. Draw 24 Nodes + Legal Move Beacons
      nodes.forEach((n) => {
        const pt = chaseProject(n);
        const tickets = legalByNode.get(n.id);
        const isLegal = Boolean(tickets && tickets.length);
        const isHov = chaseHoverNode === n.id;
        const isPend = chasePendingNode === n.id;
        const isStep1 = chaseDoubleStep1 && chaseDoubleStep1.node === n.id;

        if (isLegal) {
          const tCol = tickets.includes("shadow")
            ? "#c084fc"
            : (tickets.includes("warp") ? "#38bdf8" : "#f7dfa6");
          ctx.save();
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, (isHov || isPend ? 19 : 15) + pulse * 4, 0, Math.PI * 2);
          ctx.strokeStyle = isHov || isPend ? "#ffffff" : tCol;
          ctx.lineWidth = isHov || isPend ? 2.8 : 2;
          ctx.stroke();
          ctx.fillStyle = tCol;
          ctx.globalAlpha = 0.22;
          ctx.fill();
          ctx.restore();
        }

        if (isStep1) {
          ctx.save();
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, 17, 0, Math.PI * 2);
          ctx.strokeStyle = "#f43f5e";
          ctx.lineWidth = 2.6;
          ctx.stroke();
          ctx.restore();
        }

        // Station circle
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, isLegal ? 11.5 : 10, 0, Math.PI * 2);
        ctx.fillStyle = isLegal
          ? (light ? "#fff8e7" : "#18274c")
          : (light ? "#f5efe1" : "#0b1329");
        ctx.fill();
        ctx.lineWidth = isLegal ? 2 : 1.2;
        ctx.strokeStyle = isLegal ? "#f7dfa6" : (light ? "#9c7124" : "#8090b2");
        ctx.stroke();

        // Station ID inside circle
        ctx.font = "800 9.5px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = light ? "#1a233b" : "#f1eadb";
        ctx.fillText(String(n.id), pt.x, pt.y);

        // Station Chinese Name underneath
        ctx.font = "600 9px sans-serif";
        ctx.fillStyle = light ? "#475569" : "#94a3b8";
        ctx.fillText(n.name, pt.x, pt.y + 18);
      });

      // 4. Ghost Silhouette at last_revealed_node (when thief is currently hidden)
      if (g.thief_node === null && g.last_revealed_node !== null && nodeById[g.last_revealed_node]) {
        const gp = chaseProject(nodeById[g.last_revealed_node]);
        ctx.save();
        ctx.beginPath();
        ctx.arc(gp.x, gp.y, 16 + pulse * 5, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(192, 132, 252, 0.85)";
        ctx.lineWidth = 2;
        ctx.setLineDash([4, 3]);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.font = "800 9.5px sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = light ? "#6b21a8" : "#e9d5ff";
        ctx.fillText(`👻 上次显形 R${g.last_revealed_round || ""}`, gp.x, gp.y - 20);
        ctx.restore();
      }

      // 5. Detective Tokens
      let detCounter = 0;
      seats.forEach((s, idx) => {
        if (s.role !== "detective" || s.node === null || !nodeById[s.node]) return;
        detCounter += 1;
        const dp = chaseProject(nodeById[s.node]);
        const col = seatColorForIndex(idx);
        ctx.save();
        ctx.beginPath();
        ctx.arc(dp.x, dp.y, 13, 0, Math.PI * 2);
        ctx.fillStyle = col;
        ctx.fill();
        ctx.lineWidth = s.is_current ? 3 : 2;
        ctx.strokeStyle = s.is_current ? "#ffffff" : "#070b18";
        ctx.stroke();

        ctx.font = "900 10px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "#070b18";
        ctx.fillText(`D${detCounter}`, dp.x, dp.y);
        ctx.restore();
      });

      // 6. Visible Thief Token (ONLY when backend exposed g.thief_node!)
      if (g.thief_node !== null && nodeById[g.thief_node]) {
        const tp = chaseProject(nodeById[g.thief_node]);
        ctx.save();
        ctx.beginPath();
        ctx.arc(tp.x, tp.y, 16, 0, Math.PI * 2);
        ctx.fillStyle = "#b8422d";
        ctx.fill();
        ctx.lineWidth = 2.6;
        ctx.strokeStyle = "#f7dfa6";
        ctx.stroke();

        ctx.font = "900 10.5px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "#fff8eb";
        ctx.fillText("★盗", tp.x, tp.y);
        ctx.restore();
      }
    }

    function renderStarlightChase(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.starlight_chase.fill_ai}:${lobbyOpts.starlight_chase.target_players}:${busy}`;
        if (renderKeys.starlight_chase === key) return;
        renderKeys.starlight_chase = key;
        renderLobby(sh, room, "starlight_chase");
        return;
      }

      maybeCelebrate(room, g);

      const seats = g.seats || [];
      const nodes = g.nodes || [];
      const nodeById = {};
      nodes.forEach((n) => { nodeById[n.id] = n; });
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;

      const tSig = `${g.seq}:${g.current_seat_id}:${g.round}`;
      if (chaseTurnSig !== tSig) {
        chaseTurnSig = tSig;
        chasePendingNode = -1;
        if (!g.can_act || !g.can_double_move) {
          chaseDoubleMode = false;
          chaseDoubleStep1 = null;
        }
      }

      const rKey = `play:${g.seq}:${g.viewer_seat_id}:${busy}:${chasePendingNode}:${chaseDoubleMode}:${chaseDoubleStep1?.node || 0}:${chaseDoubleStep1?.ticket || ""}:${chaseShowShadow}`;
      if (renderKeys.starlight_chase === rKey) {
        drawChaseCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
        return;
      }
      renderKeys.starlight_chase = rKey;

      renderCommonActiveChrome(sh, room, g, "starlight_chase", [
        { text: `第 ${g.round || 1}/${g.max_rounds || 12} 回合`, cls: "is-gold" },
        g.next_reveal_round ? { text: `下次显形：R${g.next_reveal_round}`, cls: "is-violet" } : { text: "最终追捕", cls: "is-cinnabar" },
        g.is_reveal_round ? { text: "👁 星盗已显形！", cls: "is-cinnabar" } : null,
      ].filter(Boolean));

      const refs = sh.refs;

      // 1. Role Banner
      const role = g.viewer_role || "spectator";
      refs.roleBanner.className = `chase-role-banner is-role-${role}`;
      refs.roleBanner.replaceChildren();
      const rbCopy = el("div", "v15a-header-copy");
      if (role === "thief") {
        const myNode = viewerSeat?.node ? nodeById[viewerSeat.node] : null;
        rbCopy.append(
          el("strong", "", `🕵 你的身份：隐身星盗（当前隐匿于 #${viewerSeat?.node || "?"} ${myNode?.name || ""}）`),
          el("span", "v15a-sec-meta", `目标：熬过全部 ${g.max_rounds || 12} 回合不被抓获！显形回合：第 ${(g.reveal_rounds || [3, 6, 9, 12]).join(" / ")} 回合`),
        );
      } else if (role === "detective") {
        const myNode = viewerSeat?.node ? nodeById[viewerSeat.node] : null;
        rbCopy.append(
          el("strong", "", `🔍 你的身份：星际侦探（驻守 #${viewerSeat?.node || "?"} ${myNode?.name || ""}）`),
          el("span", "v15a-sec-meta", g.thief_node !== null
            ? `警报！星盗现身于 #${g.thief_node} ${nodeById[g.thief_node]?.name || ""}，速速合围！`
            : (g.last_revealed_node !== null
              ? `星盗当前隐身中 · 上次显形：R${g.last_revealed_round} 于 #${g.last_revealed_node} ${nodeById[g.last_revealed_node]?.name || ""}`
              : "星盗潜行于暗影中 · 结合交通票记录展开网格搜索！")),
        );
      } else {
        rbCopy.append(
          el("strong", "", "🔭 观战席 · 零泄密推理视角"),
          el("span", "v15a-sec-meta", "遵循反作弊规则，非显形回合隐藏星盗真实坐标。"),
        );
      }
      const rbRight = el("div", "v15a-row-wrap");
      const shToggle = el("button", `v15a-btn v15a-btn-xs${chaseShowShadow ? " is-active" : ""}`, chaseShowShadow ? "显示暗道线" : "隐藏暗道线");
      shToggle.type = "button";
      shToggle.addEventListener("click", () => {
        chaseShowShadow = !chaseShowShadow;
        invalidate("starlight_chase");
        render();
      });
      rbRight.append(shToggle);
      refs.roleBanner.append(rbCopy, rbRight);

      // 2. Thief Ticket History Ribbon (R1..R12)
      refs.ribbonBox.replaceChildren();
      refs.ribbonBox.append(
        el("h3", "v15a-sec-title", "星盗交通票踪迹带（👁 标注显形回合）"),
      );
      const ribbon = el("div", "chase-ribbon");
      const logByRound = {};
      (g.thief_move_log || []).forEach((item) => { logByRound[item.round] = item; });
      const revealSet = new Set(g.reveal_rounds || [3, 6, 9, 12]);
      const maxR = Number(g.max_rounds || 12);
      for (let r = 1; r <= maxR; r += 1) {
        const isRev = revealSet.has(r);
        const entry = logByRound[r];
        const slot = el("div", `chase-round-slot${isRev ? " is-reveal" : ""}${r === g.round ? " is-now" : ""}`);
        slot.append(el("span", "v15a-sec-meta", isRev ? `R${r}👁` : `R${r}`));
        if (entry) {
          const tParts = String(entry.ticket || "").split("+");
          const firstT = tParts[0] || "rail";
          const lbl = entry.double
            ? tParts.map((t) => CHASE_TICKET_META[t]?.name?.slice(0, 1) || t).join("+")
            : (CHASE_TICKET_META[firstT]?.name || firstT);
          slot.append(el("span", `chase-ticket-badge is-ticket-${firstT}`, lbl));
          if (entry.revealed_node !== null && entry.revealed_node !== undefined) {
            slot.append(el("strong", "", `#${entry.revealed_node}`));
          }
        } else {
          slot.append(el("span", "v15a-muted", "—"));
        }
        ribbon.append(slot);
      }
      refs.ribbonBox.append(ribbon);

      // 3. Canvas Legend
      refs.legendRow.replaceChildren(
        el("span", "chase-ticket-badge is-ticket-rail", "━ 星轨 (实线)"),
        el("span", "chase-ticket-badge is-ticket-warp", "╌ 跃迁 (青虚弧)"),
        el("span", "chase-ticket-badge is-ticket-shadow", "┈ 暗道 (紫点弧·星盗专属)"),
        el("span", "", "直接点击星图发光目标站即可移动"),
      );

      // 4. Interactive Move Controls & Quick Move Buttons
      refs.actionBox.replaceChildren();
      if (g.finished) {
        refs.actionBox.append(el("span", "v15a-muted", "追捕已结束，星图上红色虚线已揭晓星盗全程潜逃路线！"));
      } else if (!g.can_act) {
        const cur = seats.find((s) => s.seat_id === g.current_seat_id);
        refs.actionBox.append(el("span", "v15a-muted", `当前轮到 ${cur?.name || "对手"}（${cur?.role_label || ""}）行动…`));
      } else {
        const aHead = el("div", "v15a-sec-head");
        aHead.append(
          el("h3", "v15a-sec-title", chaseDoubleMode
            ? (chaseDoubleStep1 ? `⚡ 连动第 2 步：从 #${chaseDoubleStep1.node} 选择终点` : "⚡ 连动第 1 步：选择中转站点")
            : "✦ 轮到你行动 · 点击星图发光站点或下方快捷路线"),
        );

        // Thief double-move toggle
        if (g.can_double_move) {
          const dmRow = el("div", "v15a-row-wrap");
          const dmBtn = el("button", `v15a-btn v15a-btn-sm${chaseDoubleMode ? " is-active" : " v15a-btn-brass"}`, chaseDoubleMode ? "取消连动潜行" : "⚡ 发动连动潜行卡 (×1)");
          dmBtn.type = "button";
          dmBtn.disabled = busy;
          dmBtn.addEventListener("click", () => {
            chaseDoubleMode = !chaseDoubleMode;
            chaseDoubleStep1 = null;
            chasePendingNode = -1;
            getSfx().click?.();
            invalidate("starlight_chase");
            render();
          });
          dmRow.append(dmBtn);
          if (chaseDoubleMode && chaseDoubleStep1) {
            const backBtn = el("button", "v15a-btn v15a-btn-xs", "重选第 1 步");
            backBtn.type = "button";
            backBtn.addEventListener("click", () => {
              chaseDoubleStep1 = null;
              chasePendingNode = -1;
              invalidate("starlight_chase");
              render();
            });
            dmRow.append(backBtn);
          }
          aHead.append(dmRow);
        }
        refs.actionBox.append(aHead);

        const activeMoves = chaseActiveLegalMoves(g);

        // Multi-ticket disambiguation bar when a clicked node has 2+ tickets
        if (chasePendingNode > 0) {
          const choices = activeMoves.filter((m) => m.to_node === chasePendingNode);
          if (choices.length > 0) {
            const pickRow = el("div", "v15a-row-wrap");
            pickRow.append(el("strong", "", `前往 #${chasePendingNode} ${nodeById[chasePendingNode]?.name || ""}，选择交通票：`));
            choices.forEach((mv) => {
              const b = el("button", "v15a-btn v15a-btn-sm v15a-btn-primary", `用【${CHASE_TICKET_META[mv.ticket]?.name || mv.ticket}】前往`);
              b.type = "button";
              b.disabled = busy;
              b.addEventListener("click", () => executeChaseStep(mv.to_node, mv.ticket));
              pickRow.append(b);
            });
            refs.actionBox.append(pickRow);
          }
        }

        // Quick legal move buttons fallback
        const mGrid = el("div", "chase-moves-grid");
        activeMoves.forEach((mv) => {
          const nInfo = nodeById[mv.to_node];
          const tName = CHASE_TICKET_META[mv.ticket]?.name || mv.ticket;
          const btn = el("button", "v15a-btn v15a-btn-xs");
          btn.type = "button";
          btn.disabled = busy;
          btn.append(
            el("span", `chase-ticket-badge is-ticket-${mv.ticket}`, tName),
            el("span", "", `#${mv.to_node} ${nInfo?.name || ""}`),
          );
          btn.addEventListener("click", () => executeChaseStep(mv.to_node, mv.ticket));
          mGrid.append(btn);
        });
        if (!activeMoves.length) {
          if (chaseDoubleMode && chaseDoubleStep1) {
            mGrid.append(el("span", "v15a-muted", "该中转站已无合法第 2 步，请重选第 1 步。"));
          } else {
            const passBtn = el("button", "v15a-btn v15a-btn-danger", "无路可走 · 原地待命 (Pass)");
            passBtn.type = "button";
            passBtn.disabled = busy;
            passBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendAction("pass", {}, "跳过失败");
            });
            mGrid.append(passBtn);
          }
        }
        refs.actionBox.append(mGrid);
      }

      // 5. Seats & Tickets Strip
      refs.seatsBox.replaceChildren();
      let detIdx = 0;
      seats.forEach((s, idx) => {
        const isThief = s.role === "thief";
        if (!isThief) detIdx += 1;
        const card = el(
          "div",
          `v15a-seat-card${s.is_current ? " is-current" : ""}${s.seat_id === g.viewer_seat_id ? " is-viewer" : ""}`,
        );
        const top = el("div", "v15a-seat-card-top");
        const nm = el("span", "v15a-seat-name");
        nm.append(
          el("span", `mono-token-pip is-seat-${idx % 5}`, isThief ? "盗" : `D${detIdx}`),
          el("span", "", s.name),
        );
        top.append(nm, el("span", `v15a-pill${isThief ? " is-violet" : " is-info"}`, s.role_label || (isThief ? "隐身星盗" : "星际侦探")));

        const locTxt = s.node !== null && s.node !== undefined
          ? `📍 #${s.node} ${nodeById[s.node]?.name || ""}`
          : "🕶 隐身潜行中";
        const tk = s.tickets || {};
        const stats = el("div", "v15a-seat-stats");
        stats.append(
          el("span", "", locTxt),
          el("span", "", `轨${tk.rail ?? 0} 跃${tk.warp ?? 0}${isThief ? ` 暗${tk.shadow ?? 0}` : ""}`),
        );
        if (isThief && s.double_move_left > 0) {
          stats.append(el("span", "v15a-pill is-gold", "⚡连动×1"));
        }
        card.append(top, stats);
        if (s.last_action) card.append(el("div", "v15a-seat-last", s.last_action));
        refs.seatsBox.append(card);
      });

      drawChaseCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
    }

    /* ======================================================================
       Unified 60fps Animation Scheduler & Lifecycle API
       ====================================================================== */

    function shouldAnimateActive() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!room || !g || room.status === "setup" || room.status === "waiting") return false;
      const t = room.game_type;

      if (t === "auto_battler") {
        if (g.phase === "prep") return Boolean(abSelectedUnitId && !isLite());
        if (!abReplayState) return false;
        const st = abReplayState;
        return !st.done || st.projectiles.length > 0 || st.floats.length > 0 || st.particles.length > 0 || st.rings.length > 0;
      }

      if (isLite()) return false;

      if (t === "starlight_settlers") {
        return g.phase === "action" && g.can_act && setBuildMode !== "none";
      }
      if (t === "starlight_chase") {
        return !g.finished && (g.can_act || (g.thief_node === null && g.last_revealed_node !== null));
      }
      return false;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      abLastFrameTs = performance.now();
      const tick = (now) => {
        const room = host.getRoom?.();
        const t = room?.game_type;
        if (!shouldAnimateActive()) {
          rafId = 0;
          redrawActiveCanvas();
          return;
        }
        if (t === "auto_battler") {
          if (abReplayState) stepAbReplay(now);
          drawAutoBattlerCanvas(now);
        } else if (t === "starlight_settlers") {
          drawSettlersCanvas(now);
        } else if (t === "starlight_chase") {
          drawChaseCanvas(now);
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
      if (abReplayState) {
        abReplayState.projectiles = [];
        abReplayState.particles = [];
        abReplayState.floats = [];
        abReplayState.rings = [];
      }
    }

    function redrawActiveCanvas() {
      const room = host.getRoom?.();
      if (!room?.game) return;
      const now = performance.now();
      if (room.game_type === "starlight_settlers") {
        drawSettlersCanvas(now);
      } else if (room.game_type === "auto_battler") {
        drawAutoBattlerCanvas(now);
      } else if (room.game_type === "starlight_chase") {
        drawChaseCanvas(now);
      }
      if (shouldAnimateActive()) ensureRaf();
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });

      aucSelectedCardId = "";
      aucFixedPrice = 15;
      aucDutchStart = 30;
      aucBidInput = 1;
      aucStateSig = "";

      monoSelectedTileId = 0;
      monoSeqSig = "";
      monoManageOpen = false;
      monoTradeOpen = false;
      monoTradeTarget = "";
      monoOfferCoins = 0;
      monoReqCoins = 0;
      monoOfferTiles = [];
      monoReqTiles = [];

      setBuildMode = "none";
      setHoverId = -1;
      setBankOpen = false;
      setBankGive = "";
      setBankRecv = "crystal";
      setTradeOpen = false;
      setTradeTarget = "";
      setTradeGive = { ore: 0, crystal: 0, ether: 0, grain: 0, obsidian: 0 };
      setTradeWant = { ore: 0, crystal: 0, ether: 0, grain: 0, obsidian: 0 };
      setTurnSig = "";

      abSelectedUnitId = "";
      abHoverCell = null;
      abReplayIndex = 0;
      abReplaySpeed = 1;
      abReplayKey = "";
      abReplayState = null;

      chaseHoverNode = -1;
      chasePendingNode = -1;
      chaseDoubleMode = false;
      chaseDoubleStep1 = null;
      chaseShowShadow = true;
      chaseTurnSig = "";

      shell = null;
    }

    function render() {
      const room = host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v15Stage");

      if (!V15_A_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v15Owner === "v15a") {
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

      if (t === "starlight_auction") renderStarlightAuction(sh, room);
      else if (t === "mini_monopoly") renderMiniMonopoly(sh, room);
      else if (t === "starlight_settlers") renderStarlightSettlers(sh, room);
      else if (t === "auto_battler") renderAutoBattler(sh, room);
      else if (t === "starlight_chase") renderStarlightChase(sh, room);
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

  window.GameCompanionV15A = {
    createModule,
    create: createModule,
  };
})();
