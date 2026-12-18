(() => {
  "use strict";

  /* ==========================================================================
     星光游戏台 v0.20.0 — Puzzle & Coop Module (v20_puzzle)
     1. handle_idiom  (汉兜成语)     — 4D Phonetic Chinese Wordle (Duel / Solo)
     2. nonogram      (星图数织)     — Canvas Constellation Nonogram (Duel / Coop / Solo)
     3. mirror_escape (星穹镜像密室) — Asymmetric 2P Escape Room (Navigator vs Operator)
     Strict CSP: Pure DOM createElement/textContent, zero raw HTML injection,
                 zero dynamic code execution, zero inline styles, zero external URLs
     ========================================================================== */

  const V20_PUZZLE_GAMES = [
    "handle_idiom",
    "nonogram",
    "mirror_escape",
  ];

  const GAME_META = {
    handle_idiom: {
      title: "汉兜成语",
      kicker: "CONSTELLATION XC · VERBUM QUADRATUM",
      subtitle: "汉字声韵调四维推理 · 10 步竞速与单人猜词",
      desc: "四字成语融合字形、声母、韵母与声调四维反馈：翠绿为精准命中、琥珀为存在别处、墨灰为未出现。支持 1v1 星灵竞速与单人连胜解谜！",
      rules: [
        "每局目标为一个常见四字成语，你最多拥有 10 次猜词机会与 2 次星图提示。",
        "每次提交后，每个字块按四维独立染色：顶部为【声母 · 韵母 · 声调号】，中央为【汉字】；零声母记作 ∅。",
        "翠绿（exact）= 该维度位置完全匹配；琥珀（present）= 存在于谜底其他位置；墨灰（absent）= 谜底中不含此项。",
        "双人竞速（duel）模式下，你与星穹对手同猜一词，右侧仅实时显示对手的色块进度（不剧透字母），先猜中者胜；单人（solo）模式累计本地连胜纪录。",
      ],
    },
    nonogram: {
      title: "星图数织",
      kicker: "CONSTELLATION XCI · PICTURA NUMERORUM",
      subtitle: "行列数字逻辑绘图 · 竞速双人协作与像素星画",
      desc: "依据顶部列线索与左侧行线索的连续星格长度，在 5×5 / 8×8 / 10×10 星穹网格中精准点亮与排除。支持左键拖涂、右键标 X、竞速与双人协作！",
      rules: [
        "行/列边缘的数字依次代表该行或该列中各段连续「点亮星格 ■」的长度，多段之间至少间隔 1 格空白。",
        "完成某行或某列的数字组合后，对应线索会自动变暗并亮起翠绿达标徽记；每 5 格以金色星轨线分隔便于计数。",
        "支持点击与按住平滑拖涂（自动合并为批量提交）；点击工具栏可切换「■ 点亮星格」或「✕ 排除标记」，桌面端右键可直接标记 ✕。",
        "双盘竞速（duel）比拼先手还原度；双人协作（coop）中星穹搭档会在你每次落子后逻辑推导并高亮协助一格；完成后将绽放完整像素星图！",
      ],
    },
    mirror_escape: {
      title: "星穹镜像密室",
      kicker: "CONSTELLATION XCII · SPECULUM ARCANA",
      subtitle: "双人非对称协作解谜 · 领航图纸与操作机关三关逃生",
      desc: "经典双人非对称合作逃生！一人担任「星图领航员」独享机密蓝图，一人担任「机关操作员」直面密室控制面板，通过星波通讯默契连破三道星门！",
      rules: [
        "【严格非对称视野】星图领航员只能看到蓝图与密码对照表，无法触碰机关；机关操作员只能看到实体面板与铭文，看不到蓝图。",
        "【第一密室 · 星盘符文锁】操作员汇报星座、星等 M 与旋向 → 领航员查表后将 4 枚基础符文循环左移 (M-1) 位，若逆时针再整体反转。",
        "【第二密室 · 棱镜电路阵】操作员汇报回路代号、稳压模式与 S1~S6 晶石颜色 → 领航员查表定开关，若 S1 与 S6 同开或同关须翻转 S3！",
        "【第三密室 · 引力天平仪】操作员汇报校准星印 → 领航员用目标力矩除以轨道倍率（内×1/中×2/外×3）结合 1/2/4/8 质量表确定四颗星核归属。",
        "全队共享 5 颗密室稳定度水晶，每次错误提交消耗 1 颗；若与星灵 AI 搭档，领航员可通过「下达解码指令」直接指挥 AI 操作员解锁！",
      ],
    },
  };

  const HANDLE_OPENERS = ["山清水秀", "春暖花开", "风和日丽", "画龙点睛"];
  const TONE_SYMBOLS = ["", "ˉ¹", "ˊ²", "ˇ³", "ˋ⁴"];
  const TONE_NAMES = ["", "一声（阴平）", "二声（阳平）", "三声（上声）", "四声（去声）"];
  const SOLO_STREAK_KEY = "gc_v20_handle_idiom_solo_streak_v1";

  const NONO_W = 540;
  const NONO_H = 540;

  const ESCAPE_CHAMBERS = [
    { num: 1, short: "1/3 星盘符文锁", kind: "rune_lock" },
    { num: 2, short: "2/3 棱镜电路阵", kind: "prism_circuit" },
    { num: 3, short: "3/3 引力天平仪", kind: "gravity_scale" },
  ];

  const ESCAPE_RUNES = [
    { symbol: "☉", name: "日轮" },
    { symbol: "☽", name: "银月" },
    { symbol: "★", name: "北辰" },
    { symbol: "✦", name: "星芒" },
    { symbol: "◈", name: "星棱" },
    { symbol: "⟐", name: "菱镜" },
    { symbol: "▲", name: "星塔" },
    { symbol: "❖", name: "星花" },
  ];

  const CRYSTAL_COLOR_CLASS = {
    红晶: "is-crimson",
    蓝晶: "is-azure",
    金晶: "is-gold",
    翠晶: "is-emerald",
    紫晶: "is-violet",
    银晶: "is-silver",
    crimson: "is-crimson",
    azure: "is-azure",
    gold: "is-gold",
    emerald: "is-emerald",
    violet: "is-violet",
    silver: "is-silver",
    amber: "is-amber",
  };

  const RING_LABELS = ["内环 ×1", "中环 ×2", "外环 ×3"];
  const RING_SHORT = ["内环", "中环", "外环"];

  const DIFF_LABELS = {
    easy: "轻松",
    normal: "标准",
    hard: "高手",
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

  function isFourCjk(str) {
    return /^[\u4e00-\u9fff]{4}$/.test(str);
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

  function drawFourPointStar(ctx, cx, cy, outerR, innerR) {
    ctx.beginPath();
    for (let i = 0; i < 8; i += 1) {
      const r = i % 2 === 0 ? outerR : innerR;
      const a = (i * Math.PI) / 4 - Math.PI / 2;
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
  }

  function readSoloStreak() {
    try {
      const raw = window.localStorage?.getItem(SOLO_STREAK_KEY);
      if (!raw) return { current: 0, best: 0, solved: 0, played: 0, lastKey: "" };
      const parsed = JSON.parse(raw);
      return {
        current: Math.max(0, Number(parsed?.current) || 0),
        best: Math.max(0, Number(parsed?.best) || 0),
        solved: Math.max(0, Number(parsed?.solved) || 0),
        played: Math.max(0, Number(parsed?.played) || 0),
        lastKey: String(parsed?.lastKey || ""),
      };
    } catch (_err) {
      return { current: 0, best: 0, solved: 0, played: 0, lastKey: "" };
    }
  }

  function recordSoloOutcome(matchKey, won) {
    const cur = readSoloStreak();
    if (!matchKey || cur.lastKey === matchKey) return cur;
    cur.lastKey = matchKey;
    cur.played += 1;
    if (won) {
      cur.solved += 1;
      cur.current += 1;
      if (cur.current > cur.best) cur.best = cur.current;
    } else {
      cur.current = 0;
    }
    try {
      window.localStorage?.setItem(SOLO_STREAK_KEY, JSON.stringify(cur));
    } catch (_err) {
      // Ignore storage quota errors in restricted WebViews
    }
    return cur;
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let celebratedKey = "";
    let shell = null;

    const rulesOpen = {
      handle_idiom: false,
      nonogram: false,
      mirror_escape: false,
    };

    const resignConfirm = {
      handle_idiom: false,
      nonogram: false,
      mirror_escape: false,
    };

    const setupOpts = {
      handle_idiom: { mode: "duel" },
      nonogram: { mode: "duel" },
      mirror_escape: { fill_ai: true, target_players: 2, swap_roles: false },
    };

    const renderKeys = {
      handle_idiom: "",
      nonogram: "",
      mirror_escape: "",
    };

    // --- 1. Handle Idiom local state ---
    const hiState = {
      draft: "",
      composing: false,
      lastRoomId: "",
      lastMoveCount: -1,
      wasFinished: false,
    };

    // --- 2. Nonogram local state ---
    const nonoState = {
      tool: 1, // 1 = fill, 2 = mark X
      hoverCell: null, // { r, c }
      dragging: false,
      dragPointerId: null,
      dragTarget: 1, // 0, 1, or 2
      dragSkipFilled: false,
      dragChanges: new Map(), // "r,c" -> { row, col, state }
      optimisticCells: new Map(), // "r,c" -> state (cleared on next server snapshot)
      lastBoardSig: "",
      clearConfirm: false,
      showBotBoard: false,
      winWindowBound: false,
    };

    // --- 3. Mirror Escape local state ---
    const meState = {
      lastRoomId: "",
      lastChamberKey: "",
      // Operator Chamber 1 selected target slot (-1 = auto next empty)
      opSelectedSlot: -1,
      // Navigator local bookmark & directive composers
      navBookmarkId: "",
      navDirRunes: ["", "", "", ""],
      navDirSwitches: [false, false, false, false, false, false],
      navDirOrbRings: [0, 0, 1, 2],
      navDirNote: "",
      commsDraft: "",
    };

    /* ---------- Host Integration Helpers ---------- */

    function isLight() {
      if (typeof host?.isDarkTheme === "function") return !host.isDarkTheme();
      if (typeof host?.getTheme === "function") return host.getTheme() === "light";
      return document.documentElement.getAttribute("data-theme") === "light";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function getBotName() {
      return host?.botDisplayName?.() || host?.botName?.() || "星穹对手";
    }

    function sfx(kind) {
      if (typeof host?.playSfx === "function") {
        try {
          host.playSfx(kind);
          return;
        } catch (_err) {
          // Fallback to soundFX object
        }
      }
      const fx = host?.soundFX || host?.SoundFX;
      if (!fx) return;
      if (typeof fx[kind] === "function") {
        try { fx[kind](); } catch (_err) { /* ignore */ }
      } else if (kind === "move" && typeof fx.click === "function") {
        try { fx.click(); } catch (_err) { /* ignore */ }
      }
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function invalidateAll() {
      V20_PUZZLE_GAMES.forEach((k) => { renderKeys[k] = ""; });
    }

    function getStartPayload(arg) {
      const gameType = typeof arg === "string" ? arg : arg?.game_type;
      if (!gameType || !V20_PUZZLE_GAMES.includes(gameType)) return {};
      const opts = { ...setupOpts[gameType] };
      return { ...opts, options: { ...opts } };
    }

    function roomKey(room) {
      return String(room?.room_id || room?.id || "");
    }

    function visitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room?.is_player ? 1 : 0}:${room?.player_confirmed ? 1 : 0}:${room?.admin_room ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    function maybeCelebrate(room, g, won) {
      if (!room || !g || !g.finished) return;
      const key = `${roomKey(room)}:${room.game_type}:${g.move_count || 0}:${g.winner || ""}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      if (won) {
        host?.celebrate?.("victory");
        sfx("win");
      } else {
        sfx("chime");
      }
    }

    /* ---------- Network Actions ---------- */

    async function postAction(payload, errFallback = "操作失败") {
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
        host?.showToast?.(err?.message || errFallback);
        return null;
      } finally {
        busy = false;
        nonoState.optimisticCells.clear();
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
        sfx("chime");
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
      const token = host?.getVisitorToken?.();
      if (!token) return;
      busy = true;
      invalidate(gameType);
      render();
      try {
        stopAllEffects();
        resignConfirm[gameType] = false;
        nonoState.clearConfirm = false;
        nonoState.showBotBoard = false;
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        sfx("chime");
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
        host?.showToast?.("请先在群聊/私聊中发送右侧绑定令牌以确认身份");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken?.(),
        });
        sfx("chime");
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

    /* ---------- Shared Persistent Shell & Chrome ---------- */

    function renderEvents(listEl, events, emptyText) {
      if (!listEl) return;
      listEl.replaceChildren();
      const items = Array.isArray(events) ? events.slice(-12).reverse() : [];
      if (!items.length) {
        listEl.append(el("div", "v20p-event-empty", emptyText || "星象观测仪已就绪，等待首步记录。"));
        return;
      }
      items.forEach((ev) => {
        const txt = typeof ev === "string" ? ev : (ev?.text || "");
        if (!txt) return;
        const kind = ev?.kind ? ` is-${String(ev.kind).replace(/[^a-z0-9_-]/gi, "")}` : "";
        listEl.append(el("div", `v20p-event-item${kind}`, txt));
      });
    }

    function setPills(container, defs) {
      container.replaceChildren();
      defs.forEach((d) => {
        if (!d || !d.text) return;
        container.append(el("span", `v20p-pill${d.cls ? ` ${d.cls}` : ""}`, d.text));
      });
    }

    function buildSetupFooter(room, gameType, startLabel, extraDisabled = false, extraHint = "") {
      const actions = el("div", "v20p-setup-actions");
      const visitors = Array.isArray(room?.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);

      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || 2);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v20p-btn v20p-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeat(gameType));
        actions.append(joinBtn);
      }

      const startBtn = el("button", "v20p-btn v20p-btn-primary", startLabel);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || extraDisabled;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(
          el(
            "span",
            "v20p-muted",
            room.player_confirmed ? "入座玩家席后即可开启本局" : "请先在聊天窗口确认绑定身份后再入座",
          ),
        );
      } else if (extraHint) {
        actions.append(el("span", "v20p-muted", extraHint));
      }

      return actions;
    }

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v20Owner === "v20_puzzle" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      detachNonogramWindowDrag();
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_puzzle";
      stage.dataset.v20Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20p-root v20p-game-${gameType}`);

      const header = el("header", "v20p-header");
      const headerCopy = el("div", "v20p-header-copy");
      headerCopy.append(
        el("span", "v20p-kicker", meta.kicker),
        el("h2", "v20p-title", meta.title),
        el("span", "v20p-subtitle", meta.subtitle),
      );

      const headerRight = el("div", "v20p-header-right");
      const headerPills = el("div", "v20p-pills");
      const rulesBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-xs", "规则说明 ▾");
      rulesBtn.type = "button";
      headerRight.append(headerPills, rulesBtn);
      header.append(headerCopy, headerRight);

      const rulesDrawer = el("section", "v20p-rules-drawer");
      rulesDrawer.hidden = !rulesOpen[gameType];
      const rulesHead = el("div", "v20p-rules-head", `✦ ${meta.title} · 观星台规则手札`);
      const rulesList = el("ul", "v20p-rules-list");
      meta.rules.forEach((line) => {
        rulesList.append(el("li", "", line));
      });
      rulesDrawer.append(rulesHead, rulesList);

      rulesBtn.addEventListener("click", () => {
        rulesOpen[gameType] = !rulesOpen[gameType];
        rulesDrawer.hidden = !rulesOpen[gameType];
        rulesBtn.textContent = rulesOpen[gameType] ? "收起规则 ▴" : "规则说明 ▾";
        rulesBtn.classList.toggle("is-active", rulesOpen[gameType]);
        sfx("click");
      });

      const lobby = el("section", "v20p-lobby");
      const playWrap = el("div", "v20p-play-wrap");

      const finishBanner = el("div", "v20p-banner-finish");
      finishBanner.hidden = true;

      const statusBar = el("div", "v20p-status-bar");
      const statusText = el("span", "v20p-status-text");
      const statusActions = el("div", "v20p-status-actions");
      const resignBtn = el("button", "v20p-btn v20p-btn-danger v20p-btn-xs", "认输");
      resignBtn.type = "button";
      resignBtn.addEventListener("click", async () => {
        if (busy) return;
        if (!resignConfirm[gameType]) {
          resignConfirm[gameType] = true;
          invalidate(gameType);
          render();
          return;
        }
        resignConfirm[gameType] = false;
        await postAction({ action: "resign" }, "结束本局失败");
      });
      statusActions.append(resignBtn);
      statusBar.append(statusText, statusActions);

      const body = el("div", "v20p-body");

      const eventsWrap = el("footer", "v20p-events");
      eventsWrap.append(el("div", "v20p-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20p-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, statusBar, body, eventsWrap);
      root.append(header, rulesDrawer, lobby, playWrap);
      stage.append(root);

      const refs = {};
      if (gameType === "handle_idiom") {
        mountHandleIdiomBody(body, refs);
      } else if (gameType === "nonogram") {
        mountNonogramBody(body, refs);
      } else if (gameType === "mirror_escape") {
        mountMirrorEscapeBody(body, refs);
      }

      shell = {
        gameType,
        root,
        header,
        headerPills,
        rulesBtn,
        rulesDrawer,
        lobby,
        playWrap,
        finishBanner,
        statusBar,
        statusText,
        resignBtn,
        body,
        eventsList,
        refs,
      };
      return shell;
    }

    /* ======================================================================
       GAME 1: 汉兜成语 (handle_idiom)
       ====================================================================== */

    function mountHandleIdiomBody(body, refs) {
      const topStrip = el("div", "v20p-hi-top-strip");
      const legend = el("div", "v20p-hi-legend");
      legend.append(
        el("span", "v20p-hi-leg-chip is-exact", "■ 精准命中"),
        el("span", "v20p-hi-leg-chip is-present", "■ 存在别处"),
        el("span", "v20p-hi-leg-chip is-absent", "■ 未出现"),
        el("span", "v20p-hi-leg-note", "顶栏：声母 · 韵母 · 声调（∅=零声母）"),
      );
      const streakBox = el("div", "v20p-hi-streak");
      streakBox.hidden = true;
      topStrip.append(legend, streakBox);

      const hintsShelf = el("div", "v20p-hi-hints-shelf");
      hintsShelf.hidden = true;

      const arena = el("div", "v20p-hi-arena");

      const mainCol = el("div", "v20p-hi-main");
      const grid = el("div", "v20p-hi-grid");

      // Persistent input dock so IME composition NEVER loses focus across renders
      const inputDock = el("div", "v20p-hi-input-dock");
      const inputRow = el("div", "v20p-hi-input-row");
      const input = el("input", "v20p-input v20p-hi-input");
      input.type = "text";
      input.maxLength = 12;
      input.autocomplete = "off";
      input.spellcheck = false;
      input.placeholder = "输入四字成语（如：山清水秀）";

      const submitBtn = el("button", "v20p-btn v20p-btn-primary", "落墨提交");
      submitBtn.type = "button";

      const hintBtn = el("button", "v20p-btn v20p-btn-brass", "使用提示");
      hintBtn.type = "button";

      inputRow.append(input, submitBtn, hintBtn);

      const openerBar = el("div", "v20p-hi-openers");
      openerBar.append(el("span", "v20p-muted", "推荐起手："));
      HANDLE_OPENERS.forEach((word) => {
        const chip = el("button", "v20p-btn v20p-btn-ghost v20p-btn-xs", word);
        chip.type = "button";
        chip.addEventListener("click", () => {
          if (busy) return;
          hiState.draft = word;
          input.value = word;
          input.focus();
          updateHandleDraftPreview();
          sfx("click");
        });
        openerBar.append(chip);
      });

      const inputTip = el("div", "v20p-hi-input-tip");
      inputDock.append(inputRow, openerBar, inputTip);
      mainCol.append(grid, inputDock);

      const botCol = el("aside", "v20p-hi-bot-panel");
      botCol.hidden = true;

      arena.append(mainCol, botCol);
      body.append(topStrip, hintsShelf, arena);

      async function doSubmitGuess() {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!room || !g || g.finished || busy || !room.is_player) return;
        const cleaned = String(input.value || "").trim();
        if (!isFourCjk(cleaned)) {
          host?.showToast?.("请输入恰好 4 个汉字组成的四字成语");
          input.focus();
          return;
        }
        const prevUsed = Number(g.guesses_used || 0);
        sfx("move");
        const res = await postAction({ action: "guess", idiom: cleaned }, "成语提交失败");
        const nextUsed = Number(host?.getRoom?.()?.game?.guesses_used || 0);
        if ((res && res !== false && !res.error) || nextUsed > prevUsed) {
          hiState.draft = "";
          input.value = "";
          updateHandleDraftPreview();
        }
      }

      input.addEventListener("compositionstart", () => {
        hiState.composing = true;
      });
      input.addEventListener("compositionend", () => {
        hiState.composing = false;
        hiState.draft = String(input.value || "").trim();
        updateHandleDraftPreview();
      });
      input.addEventListener("input", () => {
        if (hiState.composing) return;
        hiState.draft = String(input.value || "").trim();
        updateHandleDraftPreview();
      });
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !hiState.composing) {
          e.preventDefault();
          doSubmitGuess();
        }
      });

      submitBtn.addEventListener("click", () => {
        doSubmitGuess();
      });

      hintBtn.addEventListener("click", async () => {
        if (busy) return;
        sfx("chime");
        await postAction({ action: "use_hint" }, "获取提示失败");
      });

      refs.hi = {
        streakBox,
        hintsShelf,
        arena,
        grid,
        inputDock,
        input,
        submitBtn,
        hintBtn,
        openerBar,
        inputTip,
        botCol,
        draftCells: [],
      };
    }

    function updateHandleDraftPreview() {
      const refs = shell?.refs?.hi;
      if (!refs || !Array.isArray(refs.draftCells) || !refs.draftCells.length) return;
      const chars = Array.from(String(hiState.draft || "").trim()).slice(0, 4);
      refs.draftCells.forEach((cellInfo, idx) => {
        const ch = chars[idx] || "";
        cellInfo.charEl.textContent = ch || cellInfo.hintChar || "";
        cellInfo.charEl.classList.toggle("is-hint-ghost", !ch && Boolean(cellInfo.hintChar));
        cellInfo.tileEl.classList.toggle("has-draft", Boolean(ch));
        cellInfo.tileEl.classList.toggle("is-caret", idx === chars.length && chars.length < 4);
      });
    }

    function buildHandleTile(slot, animate = false) {
      const charSt = slot.char_state || "absent";
      const initSt = slot.initial_state || "absent";
      const finSt = slot.final_state || "absent";
      const toneSt = slot.tone_state || "absent";

      const tile = el("div", `v20p-hi-tile is-eval is-char-${charSt}${animate ? " is-latest" : ""}`);

      const topRow = el("div", "v20p-hi-phonetic");
      const initText = slot.initial ? slot.initial : "∅";
      const initChip = el("span", `v20p-hi-ph is-${initSt}`, initText);
      initChip.title = slot.initial ? `声母：${slot.initial}` : "零声母";

      const finChip = el("span", `v20p-hi-ph is-${finSt}`, slot.final || "·");
      finChip.title = `韵母：${slot.final || ""}`;

      const toneIdx = clamp(Number(slot.tone) || 0, 0, 4);
      const toneChip = el("span", `v20p-hi-ph is-tone is-${toneSt}`, TONE_SYMBOLS[toneIdx] || String(slot.tone || ""));
      toneChip.title = TONE_NAMES[toneIdx] || `第${toneIdx}声`;

      topRow.append(initChip, finChip, toneChip);

      const hanzi = el("div", "v20p-hi-hanzi", slot.char || "");
      const py = el("div", "v20p-hi-pinyin", slot.pinyin || "");

      tile.append(topRow, hanzi, py);
      return tile;
    }

    function renderHandleIdiom(sh, room) {
      const g = room.game;
      const isSetup = room.status === "setup" || room.status === "waiting" || !g;
      const opts = setupOpts.handle_idiom;
      const rid = roomKey(room);
      const roomDiff = String(room.difficulty || "normal").toLowerCase();

      const sig = isSetup
        ? `setup:${rid}:${room.status || ""}:${roomDiff}:${opts.mode}:${busy ? 1 : 0}:${visitorsSig(room)}`
        : `play:${rid}:${room.status || ""}:${g.move_count}:${g.guesses_used}:${g.bot_guesses_used}:${g.hints_left}:${g.turn}:${g.finished ? 1 : 0}:${g.winner}:${resignConfirm.handle_idiom ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;

      if (renderKeys.handle_idiom === sig) return;
      renderKeys.handle_idiom = sig;

      sh.lobby.hidden = !isSetup;
      sh.playWrap.hidden = isSetup;

      if (isSetup) {
        sh.finishBanner.hidden = true;
        const diffZh = DIFF_LABELS[roomDiff] || roomDiff;
        setPills(sh.headerPills, [
          { text: "240 精选成语词库", cls: "is-gold" },
          { text: opts.mode === "duel" ? "1v1 竞速" : "单人解谜", cls: "is-info" },
          { text: `难度 · ${diffZh}`, cls: "" },
        ]);

        sh.lobby.replaceChildren();
        const hero = el("div", "v20p-setup-hero");
        hero.append(
          el("h3", "v20p-sec-title", "✦ 汉兜成语 · 墨韵推理席"),
          el("p", "v20p-setup-desc", GAME_META.handle_idiom.desc),
        );

        const modeGrp = el("div", "v20p-opt-group");
        modeGrp.append(el("span", "v20p-opt-label", "对局模式"));
        const modeSeg = el("div", "v20p-seg");
        [
          ["duel", "⚔ 双人竞速（与星穹对手比拼先猜中）"],
          ["solo", "✦ 单人连胜（10 次机会挑战连胜纪录）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v20p-btn v20p-btn-sm${opts.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.mode = val;
            sfx("click");
            invalidate("handle_idiom");
            render();
          });
          modeSeg.append(btn);
        });
        modeGrp.append(modeSeg);

        const diffInfo = el(
          "div",
          "v20p-muted",
          `当前房间星穹对手强度：${diffZh}（随房间难度设定生效，可在创建或房间设置中调整）`,
        );

        const streak = readSoloStreak();
        const streakPreview = el(
          "div",
          "v20p-muted",
          `单人历史战绩：连胜 ${streak.current} 局 · 最高连胜 ${streak.best} 局 · 共解出 ${streak.solved}/${streak.played} 局`,
        );

        sh.lobby.append(hero, modeGrp, diffInfo, streakPreview, buildSetupFooter(room, "handle_idiom", "提笔开局"));
        return;
      }

      const roomIdStr = rid;
      const curMoves = Number(g.move_count || 0);
      const isNewMatch = hiState.lastRoomId !== roomIdStr
        || (hiState.wasFinished && !g.finished)
        || (hiState.lastMoveCount > 0 && curMoves === 0);
      hiState.lastRoomId = roomIdStr;
      hiState.lastMoveCount = curMoves;
      hiState.wasFinished = Boolean(g.finished);
      if (isNewMatch) {
        hiState.draft = "";
        if (sh.refs.hi?.input && !hiState.composing) {
          sh.refs.hi.input.value = "";
        }
      }

      const refs = sh.refs.hi;
      const modeZh = g.mode === "duel" ? "1v1 竞速" : "单人解谜";
      const maxG = Number(g.max_guesses || 10);
      const usedG = Number(g.guesses_used || 0);

      setPills(sh.headerPills, [
        { text: modeZh, cls: "is-info" },
        { text: `步数 ${usedG}/${maxG}`, cls: "is-gold" },
        { text: `提示余 ${g.hints_left ?? 0}`, cls: "is-emerald" },
        ...(g.mode === "duel" ? [{ text: `强度 · ${DIFF_LABELS[g.difficulty] || g.difficulty}`, cls: "" }] : []),
      ]);

      sh.statusText.textContent = g.status_text || "请输入四字成语展开推理";
      sh.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      sh.resignBtn.hidden = g.finished || !room.is_player;
      sh.resignBtn.textContent = resignConfirm.handle_idiom ? "确认认输？" : "认输";

      // Solo streak tracker
      if (g.mode === "solo") {
        const lastEvSeq = Array.isArray(g.events) && g.events.length ? (g.events[g.events.length - 1]?.seq || 0) : 0;
        const guessTrail = (g.human_guesses || []).map((x) => x.idiom || "").join(",");
        const matchKey = `${roomIdStr}:${g.target?.idiom || ""}:${g.move_count}:${lastEvSeq}:${guessTrail}`;
        const streak = g.finished
          ? recordSoloOutcome(matchKey, g.winner === "human")
          : readSoloStreak();
        refs.streakBox.hidden = false;
        refs.streakBox.replaceChildren(
          el("span", "v20p-pill is-gold", `🔥 当前连胜 ${streak.current}`),
          el("span", "v20p-pill", `最佳 ${streak.best}`),
          el("span", "v20p-pill is-emerald", `胜率 ${streak.played ? Math.round((streak.solved / streak.played) * 100) : 0}%`),
        );
      } else {
        refs.streakBox.hidden = true;
      }

      // Finish banner & revealed idiom scroll
      if (g.finished) {
        maybeCelebrate(room, g, g.winner === "human");
        sh.finishBanner.hidden = false;
        sh.finishBanner.className = `v20p-banner-finish ${g.winner === "human" ? "is-win" : g.winner === "draw" ? "is-draw" : "is-lose"}`;
        sh.finishBanner.replaceChildren();

        const headLine = el(
          "div",
          "v20p-finish-headline",
          g.winner === "human"
            ? `✦ 妙手破局！你在第 ${usedG} 步猜中谜底！`
            : g.winner === "draw"
              ? "✦ 旗鼓相当！双方均未能在步数内揭晓谜底"
              : g.mode === "duel"
                ? `✦ ${getBotName()} 抢先一步揭晓了神秘成语`
                : "✦ 十步已尽，谜底现形",
        );

        const revealWrap = el("div", "v20p-hi-reveal-card");
        if (g.target) {
          const charsRow = el("div", "v20p-hi-reveal-chars");
          (g.target.chars || []).forEach((cp) => {
            const box = el("div", "v20p-hi-reveal-char");
            box.append(
              el("span", "v20p-hi-reveal-py", cp.pinyin || ""),
              el("strong", "v20p-hi-reveal-hz", cp.char || ""),
            );
            charsRow.append(box);
          });
          revealWrap.append(charsRow);
          if (g.target.meaning) {
            revealWrap.append(el("div", "v20p-hi-reveal-meaning", `【释义】${g.target.meaning}`));
          }
        }

        const foot = el("div", "v20p-finish-actions");
        if (room.is_player) {
          const rematchPending = room.status === "rematch_pending";
          const reBtn = el("button", "v20p-btn v20p-btn-primary", rematchPending ? "已发起重开…" : "再来一局");
          reBtn.type = "button";
          reBtn.disabled = busy || rematchPending;
          reBtn.addEventListener("click", () => rematchMatch("handle_idiom"));
          foot.append(reBtn);
        }

        sh.finishBanner.append(headLine, revealWrap, foot);
      } else {
        sh.finishBanner.hidden = true;
      }

      // Revealed hints shelf
      const hints = Array.isArray(g.revealed_hints) ? g.revealed_hints : [];
      const hintByPos = {};
      hints.forEach((h) => {
        if (typeof h.position === "number") hintByPos[h.position] = h;
      });

      if (hints.length > 0) {
        refs.hintsShelf.hidden = false;
        refs.hintsShelf.replaceChildren();
        hints.forEach((h) => {
          const badge = el("div", "v20p-hi-hint-badge");
          badge.append(
            el("span", "v20p-hi-hint-tag", `✦ 提示 ${h.hint_index || ""}`),
            el("span", "v20p-hi-hint-text", h.text || ""),
          );
          refs.hintsShelf.append(badge);
        });
      } else {
        refs.hintsShelf.hidden = true;
      }

      // 10-row x 4-column Tile Grid
      const humanGuesses = Array.isArray(g.human_guesses) ? g.human_guesses : [];
      refs.grid.replaceChildren();
      refs.draftCells = [];

      for (let rowIdx = 0; rowIdx < maxG; rowIdx += 1) {
        const guess = humanGuesses[rowIdx];
        const isActiveRow = !g.finished && rowIdx === humanGuesses.length;
        const rowEl = el("div", `v20p-hi-row${isActiveRow ? " is-active-row" : ""}${guess?.solved ? " is-solved-row" : ""}`);
        rowEl.append(el("span", "v20p-hi-row-num", String(rowIdx + 1).padStart(2, "0")));

        const tilesRow = el("div", "v20p-hi-row-tiles");
        if (guess && Array.isArray(guess.slots)) {
          const isLatest = rowIdx === humanGuesses.length - 1;
          guess.slots.forEach((slot) => {
            tilesRow.append(buildHandleTile(slot, isLatest));
          });
        } else {
          for (let c = 0; c < 4; c += 1) {
            const tile = el("div", `v20p-hi-tile is-empty${isActiveRow ? " is-draft-slot" : ""}`);
            const top = el("div", "v20p-hi-phonetic");
            const hinted = isActiveRow ? hintByPos[c] : null;
            if (hinted) {
              top.append(el("span", "v20p-hi-ph is-hint-ghost", hinted.pinyin || ""));
            }
            const charEl = el("div", `v20p-hi-hanzi${hinted?.char ? " is-hint-ghost" : ""}`, hinted?.char || "");
            const subEl = el("div", "v20p-hi-pinyin", "");
            tile.append(top, charEl, subEl);
            tilesRow.append(tile);
            if (isActiveRow) {
              refs.draftCells.push({ tileEl: tile, charEl, hintChar: hinted?.char || "" });
            }
          }
        }
        rowEl.append(tilesRow);
        refs.grid.append(rowEl);
      }

      updateHandleDraftPreview();

      // Input dock controls state
      const canAct = !g.finished && room.is_player && (g.mode === "solo" || g.turn === "human");
      refs.inputDock.hidden = g.finished;
      refs.input.disabled = busy || !canAct;
      refs.submitBtn.disabled = busy || !canAct;
      refs.hintBtn.disabled = busy || !canAct || Number(g.hints_left || 0) <= 0;
      refs.hintBtn.textContent = `💡 使用提示 (${g.hints_left ?? 0}/${g.max_hints ?? 2})`;
      refs.openerBar.hidden = !canAct || humanGuesses.length > 0;
      refs.inputTip.textContent = !room.is_player
        ? "当前为观战席，无法提交成语"
        : g.turn === "bot"
          ? `${getBotName()} 正在进行四维约束推理…`
          : `已内置 ${g.dictionary_size || 240} 条常用成语及扩展单字注音，按 Enter 快速落墨。`;

      // Duel Bot side-by-side color-tile panel (STRICT ZERO-SPOILER while ongoing!)
      refs.arena.classList.toggle("has-bot-col", g.mode === "duel");
      if (g.mode === "duel") {
        refs.botCol.hidden = false;
        refs.botCol.replaceChildren();

        const botGuesses = Array.isArray(g.bot_guesses) ? g.bot_guesses : [];
        const botHead = el("div", "v20p-sec-head");
        botHead.append(
          el("h3", "v20p-sec-title", `⚔ ${getBotName()} 推演盘`),
          el("span", "v20p-sec-meta", `${g.bot_guesses_used ?? botGuesses.length}/${maxG} 步`),
        );

        const botProg = el("progress", "v20p-progress is-crimson");
        botProg.max = maxG;
        botProg.value = g.bot_guesses_used ?? botGuesses.length;

        const botNote = el(
          "div",
          "v20p-muted",
          g.finished
            ? "对局已结束，现公开星穹对手的完整推演路径："
            : "仅实时同步对手四维色块进度，绝不剧透对手所猜汉字！",
        );

        const botMatrix = el("div", "v20p-hi-bot-matrix");
        for (let r = 0; r < maxG; r += 1) {
          const bg = botGuesses[r];
          const brow = el("div", `v20p-hi-bot-row${bg?.solved ? " is-solved" : ""}`);
          brow.append(el("span", "v20p-hi-bot-idx", String(r + 1).padStart(2, "0")));

          const bslots = el("div", "v20p-hi-bot-slots");
          if (bg && Array.isArray(bg.slots)) {
            bg.slots.forEach((s) => {
              const cell = el("div", `v20p-hi-bot-cell is-${s.char_state || "absent"}`);
              const dots = el("div", "v20p-hi-bot-dots");
              dots.append(
                el("span", `v20p-hi-dot is-${s.initial_state || "absent"}`),
                el("span", `v20p-hi-dot is-${s.final_state || "absent"}`),
                el("span", `v20p-hi-dot is-${s.tone_state || "absent"}`),
              );
              const glyph = el("span", "v20p-hi-bot-glyph", g.finished && s.char ? s.char : "·");
              cell.append(dots, glyph);
              bslots.append(cell);
            });
          } else {
            for (let c = 0; c < 4; c += 1) {
              bslots.append(el("div", "v20p-hi-bot-cell is-pending"));
            }
          }
          brow.append(bslots);
          botMatrix.append(brow);
        }

        refs.botCol.append(botHead, botProg, botNote, botMatrix);
      } else {
        refs.botCol.hidden = true;
      }

      renderEvents(sh.eventsList, g.events, "输入你的第一个四字成语，点亮四维声韵线索！");
    }

    /* ======================================================================
       GAME 2: 星图数织 (nonogram)
       ====================================================================== */

    function nonoLayout(size) {
      const s = clamp(Number(size) || 5, 5, 10);
      const clueLeft = s === 5 ? 104 : s === 8 ? 118 : 132;
      const clueTop = s === 5 ? 104 : s === 8 ? 118 : 132;
      const pad = s === 5 ? 18 : 14;
      const gridSize = Math.min(NONO_W - clueLeft - pad, NONO_H - clueTop - pad);
      const cell = gridSize / s;
      return { size: s, clueLeft, clueTop, gridSize, cell };
    }

    function nonoCellFromPoint(pt, size) {
      if (!pt) return null;
      const lay = nonoLayout(size);
      const gx = pt.x - lay.clueLeft;
      const gy = pt.y - lay.clueTop;
      if (gx < 0 || gy < 0 || gx >= lay.gridSize || gy >= lay.gridSize) return null;
      const c = clamp(Math.floor(gx / lay.cell), 0, lay.size - 1);
      const r = clamp(Math.floor(gy / lay.cell), 0, lay.size - 1);
      return { r, c };
    }

    function getDisplayedNonoBoard(g) {
      if (!g) return [];
      if (g.finished && nonoState.showBotBoard && Array.isArray(g.bot_board)) {
        return g.bot_board;
      }
      if (g.finished && Array.isArray(g.solution)) {
        return g.solution;
      }
      const base = Array.isArray(g.board) ? g.board : [];
      return base.map((row, r) =>
        row.map((val, c) => {
          const key = `${r},${c}`;
          if (nonoState.dragChanges.has(key)) return nonoState.dragChanges.get(key).state;
          if (nonoState.optimisticCells.has(key)) return nonoState.optimisticCells.get(key);
          return val;
        }),
      );
    }

    function getCoopHighlightSet(g) {
      const set = new Set();
      if (!g || g.mode !== "coop") return set;
      const evs = Array.isArray(g.events) ? g.events : [];
      for (let i = evs.length - 1; i >= 0; i -= 1) {
        const ev = evs[i];
        if (ev?.kind === "coop_assist" && typeof ev.row === "number" && typeof ev.col === "number") {
          set.add(`${ev.row},${ev.col}`);
          if (set.size >= 2) break;
        }
      }
      return set;
    }

    function attachNonogramWindowDrag() {
      if (nonoState.winWindowBound) return;
      window.addEventListener("pointerup", onNonogramWindowRelease);
      window.addEventListener("pointercancel", onNonogramWindowRelease);
      nonoState.winWindowBound = true;
    }

    function detachNonogramWindowDrag() {
      if (!nonoState.winWindowBound) return;
      window.removeEventListener("pointerup", onNonogramWindowRelease);
      window.removeEventListener("pointercancel", onNonogramWindowRelease);
      nonoState.winWindowBound = false;
    }

    async function flushNonogramDrag() {
      if (!nonoState.dragging) return;
      nonoState.dragging = false;
      nonoState.dragPointerId = null;
      detachNonogramWindowDrag();

      const room = host?.getRoom?.();
      const g = room?.game;
      const pending = Array.from(nonoState.dragChanges.values());
      nonoState.dragChanges.clear();

      if (!g || g.finished || !pending.length) {
        drawNonogramCanvas(performance.now());
        return;
      }

      const board = Array.isArray(g.board) ? g.board : [];
      const diffs = pending.filter((item) => board[item.row]?.[item.col] !== item.state);
      if (!diffs.length) {
        drawNonogramCanvas(performance.now());
        return;
      }

      // Preserve visual preview while request is in flight
      diffs.forEach((item) => {
        nonoState.optimisticCells.set(`${item.row},${item.col}`, item.state);
      });
      drawNonogramCanvas(performance.now());

      if (diffs.length === 1) {
        const only = diffs[0];
        await postAction(
          { action: "set_cell", row: only.row, col: only.col, state: only.state },
          "星格操作失败",
        );
      } else {
        await postAction(
          { action: "batch_cells", cells: diffs },
          "批量涂色失败",
        );
      }
    }

    function onNonogramWindowRelease(e) {
      if (!nonoState.dragging) return;
      if (nonoState.dragPointerId !== null && e.pointerId !== nonoState.dragPointerId) return;
      flushNonogramDrag();
    }

    function bindNonogramCanvasEvents(canvas) {
      canvas.addEventListener("contextmenu", (e) => {
        e.preventDefault();
      });

      canvas.addEventListener("pointerdown", (e) => {
        if (busy) return;
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!room || !g || g.finished || !room.is_player) return;
        if (g.mode !== "solo" && g.turn !== "human") return;
        if (e.button !== 0 && e.button !== 2) return;

        const pt = canvasPoint(canvas, e, NONO_W, NONO_H);
        const hit = nonoCellFromPoint(pt, g.size);
        if (!hit) return;

        e.preventDefault();
        const curVal = g.board?.[hit.r]?.[hit.c] ?? 0;
        const desired = e.button === 2 ? 2 : nonoState.tool;
        const targetState = curVal === desired ? 0 : desired;

        nonoState.clearConfirm = false;
        nonoState.dragging = true;
        nonoState.dragPointerId = e.pointerId;
        nonoState.dragTarget = targetState;
        // Classic Picross ergonomics: starting X on empty cell won't clobber filled stars while dragging
        nonoState.dragSkipFilled = targetState === 2 && curVal === 0;
        nonoState.dragChanges.clear();
        nonoState.dragChanges.set(`${hit.r},${hit.c}`, {
          row: hit.r,
          col: hit.c,
          state: targetState,
        });
        nonoState.hoverCell = hit;
        attachNonogramWindowDrag();
        sfx("click");
        drawNonogramCanvas(performance.now());
      });

      canvas.addEventListener("pointermove", (e) => {
        const room = host?.getRoom?.();
        const g = room?.game;
        if (!g) return;
        const pt = canvasPoint(canvas, e, NONO_W, NONO_H);
        const hit = nonoCellFromPoint(pt, g.size);
        const prev = nonoState.hoverCell;
        const changedHover = (prev?.r !== hit?.r) || (prev?.c !== hit?.c);
        nonoState.hoverCell = hit;

        if (nonoState.dragging && hit) {
          if (nonoState.dragPointerId !== null && e.pointerId !== nonoState.dragPointerId) return;
          const curVal = g.board?.[hit.r]?.[hit.c] ?? 0;
          if (!(nonoState.dragSkipFilled && curVal === 1)) {
            const key = `${hit.r},${hit.c}`;
            if (!nonoState.dragChanges.has(key)) {
              nonoState.dragChanges.set(key, {
                row: hit.r,
                col: hit.c,
                state: nonoState.dragTarget,
              });
              drawNonogramCanvas(performance.now());
              return;
            }
          }
        }
        if (changedHover) {
          drawNonogramCanvas(performance.now());
        }
      });

      canvas.addEventListener("pointerleave", () => {
        if (!nonoState.dragging && nonoState.hoverCell) {
          nonoState.hoverCell = null;
          drawNonogramCanvas(performance.now());
        }
      });
    }

    function drawNonogramCanvas(now = 0) {
      const room = host?.getRoom?.();
      const g = room?.game;
      const canvas = shell?.refs?.nono?.canvas;
      if (!canvas || !g || room.game_type !== "nonogram") return;

      const ctx = prepCanvas(canvas, NONO_W, NONO_H);
      if (!ctx) return;

      const light = isLight();
      const lay = nonoLayout(g.size);
      const board = getDisplayedNonoBoard(g);
      const rowClues = Array.isArray(g.row_clues) ? g.row_clues : [];
      const colClues = Array.isArray(g.col_clues) ? g.col_clues : [];
      const rowSat = Array.isArray(g.row_satisfied) ? g.row_satisfied : [];
      const colSat = Array.isArray(g.col_satisfied) ? g.col_satisfied : [];
      const hintedSet = new Set((g.hinted_cells || []).map(([r, c]) => `${r},${c}`));
      const coopSet = getCoopHighlightSet(g);
      const revealArt = Boolean(g.finished && g.solution && !nonoState.showBotBoard);

      // Background plate
      ctx.fillStyle = light ? "#f6efe1" : "#080d1d";
      ctx.fillRect(0, 0, NONO_W, NONO_H);

      // Subtle starfield dust inside top-left corner crest
      ctx.save();
      roundRectPath(ctx, 10, 10, lay.clueLeft - 18, lay.clueTop - 18, 6);
      ctx.fillStyle = light ? "rgba(156, 113, 36, 0.08)" : "rgba(212, 174, 100, 0.07)";
      ctx.fill();
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.30)" : "rgba(212, 174, 100, 0.28)";
      ctx.lineWidth = 1;
      ctx.stroke();

      const crestCx = 10 + (lay.clueLeft - 18) / 2;
      const crestCy = 10 + (lay.clueTop - 18) / 2 - 8;
      drawFourPointStar(ctx, crestCx, crestCy, 15, 5.5);
      ctx.fillStyle = light ? "#9c7124" : "#f5d896";
      ctx.fill();

      ctx.font = "700 11px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = light ? "#5e4618" : "#d4ae64";
      ctx.fillText(`${g.size}×${g.size}`, crestCx, crestCy + 24);
      ctx.restore();

      const hov = nonoState.hoverCell;

      // Column clue strips
      for (let c = 0; c < lay.size; c += 1) {
        const x = lay.clueLeft + c * lay.cell;
        const sat = nonoState.showBotBoard ? false : (Boolean(colSat[c]) || revealArt);
        const isHov = hov && hov.c === c && !g.finished;

        ctx.fillStyle = isHov
          ? (light ? "rgba(156, 113, 36, 0.16)" : "rgba(212, 174, 100, 0.15)")
          : sat
            ? (light ? "rgba(16, 125, 84, 0.08)" : "rgba(52, 211, 153, 0.07)")
            : (c % 2 === 0
              ? (light ? "rgba(26, 35, 59, 0.03)" : "rgba(255, 255, 255, 0.025)")
              : "transparent");
        ctx.fillRect(x + 1, 10, lay.cell - 2, lay.clueTop - 14);

        const nums = Array.isArray(colClues[c]) ? colClues[c] : [0];
        const step = Math.min(20, (lay.clueTop - 28) / Math.max(1, nums.length));
        const fontSize = lay.size >= 10 ? 12 : lay.size === 8 ? 13 : 15;
        ctx.font = `700 ${fontSize}px ui-monospace, monospace`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = sat
          ? (light ? "rgba(22, 106, 73, 0.50)" : "rgba(126, 227, 184, 0.44)")
          : isHov
            ? (light ? "#7e5918" : "#ffe6ad")
            : (light ? "#1e2a45" : "#e8dfc9");

        for (let i = 0; i < nums.length; i += 1) {
          const val = nums[nums.length - 1 - i];
          const cy = lay.clueTop - 14 - i * step;
          ctx.fillText(String(val), x + lay.cell / 2, cy);
        }

        if (sat && !revealArt && !nonoState.showBotBoard) {
          ctx.fillStyle = light ? "#168057" : "#4ade80";
          ctx.beginPath();
          ctx.arc(x + lay.cell / 2, 17, 2.8, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Row clue strips
      for (let r = 0; r < lay.size; r += 1) {
        const y = lay.clueTop + r * lay.cell;
        const sat = nonoState.showBotBoard ? false : (Boolean(rowSat[r]) || revealArt);
        const isHov = hov && hov.r === r && !g.finished;

        ctx.fillStyle = isHov
          ? (light ? "rgba(156, 113, 36, 0.16)" : "rgba(212, 174, 100, 0.15)")
          : sat
            ? (light ? "rgba(16, 125, 84, 0.08)" : "rgba(52, 211, 153, 0.07)")
            : (r % 2 === 0
              ? (light ? "rgba(26, 35, 59, 0.03)" : "rgba(255, 255, 255, 0.025)")
              : "transparent");
        ctx.fillRect(10, y + 1, lay.clueLeft - 14, lay.cell - 2);

        const nums = Array.isArray(rowClues[r]) ? rowClues[r] : [0];
        const step = Math.min(22, (lay.clueLeft - 28) / Math.max(1, nums.length));
        const fontSize = lay.size >= 10 ? 12 : lay.size === 8 ? 13 : 15;
        ctx.font = `700 ${fontSize}px ui-monospace, monospace`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = sat
          ? (light ? "rgba(22, 106, 73, 0.50)" : "rgba(126, 227, 184, 0.44)")
          : isHov
            ? (light ? "#7e5918" : "#ffe6ad")
            : (light ? "#1e2a45" : "#e8dfc9");

        for (let i = 0; i < nums.length; i += 1) {
          const val = nums[nums.length - 1 - i];
          const cx = lay.clueLeft - 14 - i * step;
          ctx.fillText(String(val), cx, y + lay.cell / 2);
        }

        if (sat && !revealArt && !nonoState.showBotBoard) {
          ctx.fillStyle = light ? "#168057" : "#4ade80";
          ctx.beginPath();
          ctx.arc(17, y + lay.cell / 2, 2.8, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Grid plate well
      ctx.fillStyle = light ? "#fbf7ee" : "#0b1227";
      ctx.fillRect(lay.clueLeft, lay.clueTop, lay.gridSize, lay.gridSize);

      // Hover crosshair band inside grid
      if (hov && !g.finished) {
        ctx.fillStyle = light ? "rgba(156, 113, 36, 0.07)" : "rgba(245, 216, 150, 0.065)";
        ctx.fillRect(lay.clueLeft, lay.clueTop + hov.r * lay.cell, lay.gridSize, lay.cell);
        ctx.fillRect(lay.clueLeft + hov.c * lay.cell, lay.clueTop, lay.cell, lay.gridSize);
      }

      // Draw cells
      const padIn = Math.max(2, Math.round(lay.cell * 0.075));
      for (let r = 0; r < lay.size; r += 1) {
        for (let c = 0; c < lay.size; c += 1) {
          const val = board[r]?.[c] ?? 0;
          const x = lay.clueLeft + c * lay.cell;
          const y = lay.clueTop + r * lay.cell;
          const key = `${r},${c}`;

          if (val === 1) {
            const innerX = x + padIn;
            const innerY = y + padIn;
            const innerS = lay.cell - padIn * 2;
            const grad = ctx.createLinearGradient(innerX, innerY, innerX + innerS, innerY + innerS);
            if (revealArt) {
              const pulse = isLite() ? 0.5 : 0.5 + 0.5 * Math.sin(now * 0.004 + (r + c) * 0.55);
              if (light) {
                grad.addColorStop(0, "#d49c2a");
                grad.addColorStop(1, pulse > 0.5 ? "#9c6812" : "#b87f1e");
              } else {
                grad.addColorStop(0, "#ffe9a8");
                grad.addColorStop(0.55, "#d8a84b");
                grad.addColorStop(1, "#9a6b20");
              }
            } else if (light) {
              grad.addColorStop(0, "#243b73");
              grad.addColorStop(1, "#16254a");
            } else {
              grad.addColorStop(0, "#f5d896");
              grad.addColorStop(1, "#b68838");
            }
            roundRectPath(ctx, innerX, innerY, innerS, innerS, Math.max(2, innerS * 0.14));
            ctx.fillStyle = grad;
            ctx.fill();

            // Specular top bevel
            ctx.strokeStyle = revealArt
              ? (light ? "rgba(255, 248, 220, 0.75)" : "rgba(255, 250, 226, 0.85)")
              : (light ? "rgba(180, 206, 255, 0.35)" : "rgba(255, 246, 214, 0.45)");
            ctx.lineWidth = 1;
            ctx.stroke();

            if (revealArt) {
              const sparkle = isLite() ? 0.35 : 0.25 + 0.35 * Math.sin(now * 0.005 + r * 1.3 + c * 0.9);
              drawFourPointStar(ctx, x + lay.cell / 2, y + lay.cell / 2, innerS * 0.24, innerS * 0.08);
              ctx.fillStyle = `rgba(255, 252, 236, ${sparkle.toFixed(2)})`;
              ctx.fill();
            }
          } else if (val === 2 && !revealArt) {
            const m = Math.max(6, lay.cell * 0.27);
            ctx.strokeStyle = light ? "rgba(181, 61, 42, 0.65)" : "rgba(228, 107, 88, 0.72)";
            ctx.lineWidth = Math.max(1.8, lay.cell * 0.06);
            ctx.lineCap = "round";
            ctx.beginPath();
            ctx.moveTo(x + m, y + m);
            ctx.lineTo(x + lay.cell - m, y + lay.cell - m);
            ctx.moveTo(x + lay.cell - m, y + m);
            ctx.lineTo(x + m, y + lay.cell - m);
            ctx.stroke();
          }

          // Hint marker dot
          if (hintedSet.has(key) && !revealArt) {
            ctx.fillStyle = light ? "#0284c7" : "#38bdf8";
            ctx.beginPath();
            ctx.arc(x + lay.cell - 6, y + 6, 3, 0, Math.PI * 2);
            ctx.fill();
          }

          // Coop partner assist highlight halo
          if (coopSet.has(key) && !revealArt) {
            ctx.strokeStyle = light ? "#0284c7" : "#38bdf8";
            ctx.lineWidth = 2.2;
            ctx.strokeRect(x + 2, y + 2, lay.cell - 4, lay.cell - 4);
          }
        }
      }

      // Constellation connector filaments on reveal!
      if (revealArt) {
        ctx.save();
        ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.35)" : "rgba(255, 238, 184, 0.42)";
        ctx.lineWidth = 1.4;
        for (let r = 0; r < lay.size; r += 1) {
          for (let c = 0; c < lay.size; c += 1) {
            if (board[r]?.[c] !== 1) continue;
            const cx = lay.clueLeft + (c + 0.5) * lay.cell;
            const cy = lay.clueTop + (r + 0.5) * lay.cell;
            if (c + 1 < lay.size && board[r]?.[c + 1] === 1) {
              ctx.beginPath();
              ctx.moveTo(cx, cy);
              ctx.lineTo(cx + lay.cell, cy);
              ctx.stroke();
            }
            if (r + 1 < lay.size && board[r + 1]?.[c] === 1) {
              ctx.beginPath();
              ctx.moveTo(cx, cy);
              ctx.lineTo(cx, cy + lay.cell);
              ctx.stroke();
            }
          }
        }
        ctx.restore();
      }

      // Fine 1-cell gridlines
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.24)" : "rgba(207, 169, 98, 0.20)";
      ctx.lineWidth = 1;
      for (let i = 1; i < lay.size; i += 1) {
        if (i % 5 === 0) continue;
        const gx = Math.round(lay.clueLeft + i * lay.cell) + 0.5;
        const gy = Math.round(lay.clueTop + i * lay.cell) + 0.5;
        ctx.beginPath();
        ctx.moveTo(gx, lay.clueTop);
        ctx.lineTo(gx, lay.clueTop + lay.gridSize);
        ctx.moveTo(lay.clueLeft, gy);
        ctx.lineTo(lay.clueLeft + lay.gridSize, gy);
        ctx.stroke();
      }

      // Bold 5-cell guide dividers (brass)
      ctx.strokeStyle = light ? "rgba(140, 98, 24, 0.85)" : "rgba(245, 216, 150, 0.82)";
      ctx.lineWidth = 2.4;
      for (let i = 5; i < lay.size; i += 5) {
        const gx = lay.clueLeft + i * lay.cell;
        const gy = lay.clueTop + i * lay.cell;
        ctx.beginPath();
        ctx.moveTo(gx, lay.clueTop);
        ctx.lineTo(gx, lay.clueTop + lay.gridSize);
        ctx.moveTo(lay.clueLeft, gy);
        ctx.lineTo(lay.clueLeft + lay.gridSize, gy);
        ctx.stroke();
      }

      // Crisp outer frame
      ctx.strokeStyle = light ? "rgba(126, 89, 24, 0.88)" : "rgba(245, 216, 150, 0.80)";
      ctx.lineWidth = 2;
      ctx.strokeRect(lay.clueLeft, lay.clueTop, lay.gridSize, lay.gridSize);
    }

    function mountNonogramBody(body, refs) {
      const hudRow = el("div", "v20p-nono-hud");
      const progressCard = el("div", "v20p-card-box v20p-nono-prog-card");
      const oppCard = el("div", "v20p-card-box v20p-nono-opp-card");
      oppCard.hidden = true;
      hudRow.append(progressCard, oppCard);

      const toolbar = el("div", "v20p-nono-toolbar");
      const toolSeg = el("div", "v20p-seg");
      const fillToolBtn = el("button", "v20p-btn v20p-btn-sm is-active", "■ 点亮星格");
      fillToolBtn.type = "button";
      const markToolBtn = el("button", "v20p-btn v20p-btn-sm", "✕ 排除标记");
      markToolBtn.type = "button";
      toolSeg.append(fillToolBtn, markToolBtn);

      const utilGroup = el("div", "v20p-nono-utils");
      const hintBtn = el("button", "v20p-btn v20p-btn-brass v20p-btn-sm", "💡 提示一格");
      hintBtn.type = "button";
      const clearBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-sm", "清空画布");
      clearBtn.type = "button";
      utilGroup.append(hintBtn, clearBtn);

      toolbar.append(toolSeg, utilGroup);

      const canvasFrame = el("div", "v20p-canvas-frame");
      const canvas = el("canvas", "v20p-nono-canvas");
      canvas.width = NONO_W;
      canvas.height = NONO_H;
      const canvasHint = el("div", "v20p-muted", "左键点击或按住拖动批量涂色 · 右键快速标记 ✕");
      canvasFrame.append(canvas, canvasHint);

      bindNonogramCanvasEvents(canvas);

      fillToolBtn.addEventListener("click", () => {
        nonoState.tool = 1;
        nonoState.clearConfirm = false;
        sfx("click");
        invalidate("nonogram");
        render();
      });

      markToolBtn.addEventListener("click", () => {
        nonoState.tool = 2;
        nonoState.clearConfirm = false;
        sfx("click");
        invalidate("nonogram");
        render();
      });

      hintBtn.addEventListener("click", async () => {
        if (busy) return;
        nonoState.clearConfirm = false;
        sfx("chime");
        await postAction({ action: "use_hint" }, "获取星图提示失败");
      });

      clearBtn.addEventListener("click", async () => {
        if (busy) return;
        if (!nonoState.clearConfirm) {
          nonoState.clearConfirm = true;
          invalidate("nonogram");
          render();
          return;
        }
        nonoState.clearConfirm = false;
        sfx("click");
        await postAction({ action: "clear_board" }, "清空画布失败");
      });

      body.append(hudRow, toolbar, canvasFrame);

      refs.nono = {
        progressCard,
        oppCard,
        toolbar,
        fillToolBtn,
        markToolBtn,
        hintBtn,
        clearBtn,
        canvas,
        canvasHint,
      };
    }

    function renderNonogram(sh, room) {
      const g = room.game;
      const isSetup = room.status === "setup" || room.status === "waiting" || !g;
      const opts = setupOpts.nonogram;
      const rid = roomKey(room);
      const roomDiff = String(room.difficulty || "normal").toLowerCase();

      const lastEvSeq = Array.isArray(g?.events) && g.events.length ? (g.events[g.events.length - 1]?.seq || 0) : 0;
      const boardSig = g ? `${g.move_count}:${g.filled_count}:${g.progress_pct}:${g.hints_left}:${g.bot_progress_pct ?? ""}:${g.turn}:${lastEvSeq}` : "";
      const sig = isSetup
        ? `setup:${rid}:${room.status || ""}:${roomDiff}:${opts.mode}:${busy ? 1 : 0}:${visitorsSig(room)}`
        : `play:${rid}:${room.status || ""}:${boardSig}:${g.finished ? 1 : 0}:${g.winner}:${nonoState.tool}:${nonoState.clearConfirm ? 1 : 0}:${nonoState.showBotBoard ? 1 : 0}:${resignConfirm.nonogram ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;

      if (renderKeys.nonogram === sig) return;
      renderKeys.nonogram = sig;

      sh.lobby.hidden = !isSetup;
      sh.playWrap.hidden = isSetup;

      if (isSetup) {
        sh.finishBanner.hidden = true;
        const sizeBadge = { easy: "5×5", normal: "8×8", hard: "10×10" }[roomDiff] || "8×8";
        const diffZh = DIFF_LABELS[roomDiff] || roomDiff;
        setPills(sh.headerPills, [
          { text: "27 幅像素星图", cls: "is-gold" },
          { text: `${sizeBadge} · ${diffZh}`, cls: "is-info" },
        ]);

        sh.lobby.replaceChildren();
        const hero = el("div", "v20p-setup-hero");
        hero.append(
          el("h3", "v20p-sec-title", "✦ 星图数织 · 像素星象绘卷"),
          el("p", "v20p-setup-desc", GAME_META.nonogram.desc),
        );

        const modeGrp = el("div", "v20p-opt-group");
        modeGrp.append(el("span", "v20p-opt-label", "对局模式"));
        const modeSeg = el("div", "v20p-seg");
        [
          ["duel", "⚔ 双盘竞速（与星穹对手竞速破图）"],
          ["coop", "🤝 双人协作（与星穹搭档共绘星图）"],
          ["solo", "✦ 单人星图（静心逻辑推理）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v20p-btn v20p-btn-sm${opts.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.mode = val;
            sfx("click");
            invalidate("nonogram");
            render();
          });
          modeSeg.append(btn);
        });
        modeGrp.append(modeSeg);

        const specInfo = el(
          "div",
          "v20p-muted",
          `当前星图规格：${sizeBadge}（随房间难度「${diffZh}」自动对应：轻松 5×5 / 标准 8×8 / 高手 10×10）`,
        );

        sh.lobby.append(hero, modeGrp, specInfo, buildSetupFooter(room, "nonogram", "展开星图网格"));
        return;
      }

      if (nonoState.lastBoardSig !== boardSig) {
        nonoState.lastBoardSig = boardSig;
        nonoState.optimisticCells.clear();
      }

      const refs = sh.refs.nono;
      const modeZh = { duel: "双盘竞速", coop: "双人协作", solo: "单人星图" }[g.mode] || g.mode;
      const satRows = (g.row_satisfied || []).filter(Boolean).length;
      const satCols = (g.col_satisfied || []).filter(Boolean).length;

      setPills(sh.headerPills, [
        { text: `${g.size}×${g.size} · ${modeZh}`, cls: "is-info" },
        { text: `分类 · ${g.puzzle_category || "星象"}`, cls: "is-violet" },
        { text: `进度 ${g.progress_pct ?? 0}%`, cls: "is-gold" },
        { text: `提示余 ${g.hints_left ?? 0}`, cls: "is-emerald" },
      ]);

      sh.statusText.textContent = g.status_text || "依据行列线索点亮星格";
      sh.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      sh.resignBtn.hidden = g.finished || !room.is_player;
      sh.resignBtn.textContent = resignConfirm.nonogram ? "确认认输？" : "认输";

      // Progress HUD
      refs.progressCard.replaceChildren();
      const pHead = el("div", "v20p-sec-head");
      pHead.append(
        el("h3", "v20p-sec-title", g.mode === "coop" ? "🤝 共享星图进度" : "✦ 我的星图进度"),
        el("span", "v20p-sec-meta", `${g.progress_pct ?? 0}% · 已点亮 ${g.filled_count ?? 0}/${g.target_filled_count ?? 0}`),
      );
      const pBar = el("progress", "v20p-progress is-emerald");
      pBar.max = 100;
      pBar.value = clamp(Number(g.progress_pct) || 0, 0, 100);
      const pMeta = el("div", "v20p-muted", `已完成线索：行 ${satRows}/${g.size} · 列 ${satCols}/${g.size}`);
      refs.progressCard.append(pHead, pBar, pMeta);

      if (g.mode === "duel") {
        refs.oppCard.hidden = false;
        refs.oppCard.replaceChildren();
        const oHead = el("div", "v20p-sec-head");
        oHead.append(
          el("h3", "v20p-sec-title", `⚔ ${getBotName()} 进度`),
          el("span", "v20p-sec-meta", `${g.bot_progress_pct ?? 0}%`),
        );
        const oBar = el("progress", "v20p-progress is-crimson");
        oBar.max = 100;
        oBar.value = clamp(Number(g.bot_progress_pct) || 0, 0, 100);
        const oMeta = el(
          "div",
          "v20p-muted",
          `已解线索：行 ${g.bot_rows_satisfied_count ?? 0}/${g.size} · 列 ${g.bot_cols_satisfied_count ?? 0}/${g.size} · 点亮 ${g.bot_filled_count ?? 0} 格`,
        );
        refs.oppCard.append(oHead, oBar, oMeta);
      } else if (g.mode === "coop") {
        refs.oppCard.hidden = false;
        refs.oppCard.replaceChildren();
        const coopEvs = (g.events || []).filter((e) => e.kind === "coop_assist");
        const lastAssist = coopEvs.length ? coopEvs[coopEvs.length - 1] : null;
        refs.oppCard.append(
          el("h3", "v20p-sec-title", `🤝 ${getBotName()} 实时协助`),
          el(
            "div",
            "v20p-muted",
            lastAssist?.text || "每次你修改星格后，星穹搭档会自动推理并帮你点亮或排除一个确定格（蓝框高亮）。",
          ),
        );
      } else {
        refs.oppCard.hidden = true;
      }

      // Finish reveal plaque
      if (g.finished) {
        const won = g.winner === "human" || g.winner === "team" || Boolean(g.coop_won);
        maybeCelebrate(room, g, won);
        sh.finishBanner.hidden = false;
        sh.finishBanner.className = `v20p-banner-finish ${won ? "is-win" : "is-lose"}`;
        sh.finishBanner.replaceChildren();

        const titleLine = el(
          "div",
          "v20p-finish-headline",
          won
            ? `✦ 星图点亮圆满！揭晓像素星画【${g.puzzle_title || "星穹星图"}】`
            : `✦ 本局结束 · 神秘星图揭晓为【${g.puzzle_title || "星穹星图"}】`,
        );
        const subLine = el(
          "div",
          "v20p-muted",
          `分类：${g.puzzle_category || "星象"} · 规格：${g.size}×${g.size} · 共 ${g.move_count || 0} 步（剩余提示 ${g.hints_left ?? 0}/${g.max_hints ?? 3}）`,
        );

        const foot = el("div", "v20p-finish-actions");
        if (g.mode === "duel" && Array.isArray(g.bot_board)) {
          const toggleBtn = el(
            "button",
            "v20p-btn v20p-btn-brass v20p-btn-sm",
            nonoState.showBotBoard ? "查看完整星图" : `查看${getBotName()}棋盘`,
          );
          toggleBtn.type = "button";
          toggleBtn.addEventListener("click", () => {
            nonoState.showBotBoard = !nonoState.showBotBoard;
            sfx("click");
            invalidate("nonogram");
            render();
          });
          foot.append(toggleBtn);
        }
        if (room.is_player) {
          const rematchPending = room.status === "rematch_pending";
          const reBtn = el("button", "v20p-btn v20p-btn-primary", rematchPending ? "已发起重开…" : "绘制下一幅星图");
          reBtn.type = "button";
          reBtn.disabled = busy || rematchPending;
          reBtn.addEventListener("click", () => rematchMatch("nonogram"));
          foot.append(reBtn);
        }

        sh.finishBanner.append(titleLine, subLine, foot);
      } else {
        sh.finishBanner.hidden = true;
      }

      // Toolbar states
      const canAct = !g.finished && room.is_player && (g.mode === "solo" || g.turn === "human");
      refs.toolbar.hidden = g.finished;
      refs.fillToolBtn.classList.toggle("is-active", nonoState.tool === 1);
      refs.markToolBtn.classList.toggle("is-active", nonoState.tool === 2);
      refs.fillToolBtn.disabled = busy || !canAct;
      refs.markToolBtn.disabled = busy || !canAct;
      refs.hintBtn.disabled = busy || !canAct || Number(g.hints_left || 0) <= 0;
      refs.hintBtn.textContent = `💡 提示一格 (${g.hints_left ?? 0}/${g.max_hints ?? 3})`;
      refs.clearBtn.disabled = busy || !canAct;
      refs.clearBtn.textContent = nonoState.clearConfirm ? "确认清空？" : "清空画布";
      refs.canvasHint.textContent = g.finished
        ? (nonoState.showBotBoard ? `当前预览：${getBotName()} 的最终推演盘` : `✦ 完整像素星画【${g.puzzle_title || "神秘星图"}】`)
        : "点击或按住拖动连涂（批量提交）· 右键快捷标记 ✕ · 蓝色角标为提示格";

      drawNonogramCanvas(performance.now());
      if (shouldAnimateActive()) ensureRaf();
      renderEvents(sh.eventsList, g.events, "根据数字线索开始点亮第一颗星格吧！");
    }

    /* ======================================================================
       GAME 3: 星穹镜像密室 (mirror_escape)
       ====================================================================== */

    function mountMirrorEscapeBody(body, refs) {
      const commandBar = el("div", "v20p-me-command");
      const stepper = el("div", "v20p-me-stepper");
      const stabilityBox = el("div", "v20p-me-stability");
      commandBar.append(stepper, stabilityBox);

      const roleBanner = el("div", "v20p-me-role-banner");
      const mainSplit = el("div", "v20p-me-split");
      const workspace = el("div", "v20p-me-workspace");

      // Persistent comms sidebar so chat input NEVER loses focus!
      const commsPane = el("aside", "v20p-me-comms");
      const commsHead = el("div", "v20p-sec-head");
      commsHead.append(
        el("h3", "v20p-sec-title", "📡 星波通讯频道"),
        el("span", "v20p-sec-meta", "双人实时对讲"),
      );
      const commsList = el("div", "v20p-me-comms-list");
      const commsQuick = el("div", "v20p-me-quick-signals");
      const commsForm = el("div", "v20p-me-comms-form");
      const commsInput = el("input", "v20p-input v20p-me-comms-input");
      commsInput.type = "text";
      commsInput.maxLength = 200;
      commsInput.placeholder = "向搭档发送线索或情报…";
      const commsSendBtn = el("button", "v20p-btn v20p-btn-brass v20p-btn-sm", "发送");
      commsSendBtn.type = "button";
      commsForm.append(commsInput, commsSendBtn);
      commsPane.append(commsHead, commsList, commsQuick, commsForm);

      async function sendCommsText() {
        const msg = String(commsInput.value || "").trim();
        if (!msg || busy) return;
        const prevLen = (host?.getRoom?.()?.game?.comms_log || []).length;
        sfx("click");
        const res = await postAction({ action: "send_signal", message: msg }, "发送星波信号失败");
        const nextLen = (host?.getRoom?.()?.game?.comms_log || []).length;
        if ((res && res !== false && !res.error) || nextLen > prevLen) {
          meState.commsDraft = "";
          commsInput.value = "";
        }
      }

      commsInput.addEventListener("input", () => {
        meState.commsDraft = commsInput.value;
      });
      commsInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          sendCommsText();
        }
      });
      commsSendBtn.addEventListener("click", () => {
        sendCommsText();
      });

      mainSplit.append(workspace, commsPane);
      body.append(commandBar, roleBanner, mainSplit);

      refs.me = {
        stepper,
        stabilityBox,
        roleBanner,
        workspace,
        commsList,
        commsQuick,
        commsForm,
        commsInput,
        commsSendBtn,
      };
    }

    function renderNavigatorBlueprint(workspace, g, canAct) {
      const bp = g.blueprint;
      if (!bp) return;

      const card = el("div", "v20p-card-box v20p-me-blueprint");
      const head = el("div", "v20p-sec-head");
      head.append(
        el("h3", "v20p-sec-title", `📜 ${bp.title || "星穹蓝图档案"}`),
        el("span", "v20p-pill is-gold", "仅领航员可见"),
      );
      card.append(head);

      // Rules list from authoritative blueprint
      if (Array.isArray(bp.rules) && bp.rules.length) {
        const ruleBox = el("div", "v20p-me-bp-rules");
        bp.rules.forEach((line) => {
          ruleBox.append(el("div", "v20p-me-bp-rule-line", line));
        });
        card.append(ruleBox);
      }

      if (bp.kind === "rune_lock") {
        // Zodiac Cipher Table
        const table = el("div", "v20p-me-zodiac-table");
        (bp.zodiac_cipher_table || []).forEach((row) => {
          const isMarked = meState.navBookmarkId === row.zodiac_id;
          const tr = el("button", `v20p-me-zodiac-row${isMarked ? " is-bookmarked" : ""}`);
          tr.type = "button";
          tr.addEventListener("click", () => {
            meState.navBookmarkId = isMarked ? "" : row.zodiac_id;
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          tr.append(el("span", "v20p-me-zodiac-name", row.zodiac_name));
          const runesWrap = el("div", "v20p-me-zodiac-runes");
          (row.base_runes || []).forEach((sym) => {
            runesWrap.append(el("span", "v20p-me-rune-chip", sym));
          });
          tr.append(runesWrap);
          table.append(tr);
        });
        card.append(el("div", "v20p-muted", "点击任意星座行可本地标亮辅助推算（不影响密室状态）"), table);

        // Rune legend
        if (Array.isArray(bp.rune_legend)) {
          const leg = el("div", "v20p-me-rune-legend");
          bp.rune_legend.forEach((item) => {
            leg.append(el("span", "v20p-pill", `${item.symbol} ${item.name}`));
          });
          card.append(leg);
        }

        // Interactive Navigator Directive Composer (Chamber 1)
        const dirBox = el("div", "v20p-card-box is-highlight v20p-me-directive-box");
        dirBox.append(
          el("h4", "v20p-sec-title", "📡 向操作员下达符文解码指令"),
          el("div", "v20p-muted", "点选下方符文填满 4 个槽位（点击已填槽位可清除）；若搭档为 AI 操作员，将自动执行提交！"),
        );

        const slotsRow = el("div", "v20p-me-slots-row");
        meState.navDirRunes.forEach((sym, idx) => {
          const slotBtn = el("button", `v20p-me-slot${sym ? " is-filled" : ""}`);
          slotBtn.type = "button";
          slotBtn.disabled = busy || !canAct;
          slotBtn.append(
            el("span", "v20p-me-slot-idx", `位 ${idx + 1}`),
            el("strong", "v20p-me-slot-sym", sym || "—"),
          );
          slotBtn.addEventListener("click", () => {
            if (!sym) return;
            meState.navDirRunes[idx] = "";
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          slotsRow.append(slotBtn);
        });

        const keypad = el("div", "v20p-me-rune-keypad");
        (bp.rune_legend || ESCAPE_RUNES).forEach((item) => {
          const kBtn = el("button", "v20p-btn v20p-btn-sm v20p-me-rune-key");
          kBtn.type = "button";
          kBtn.disabled = busy || !canAct;
          kBtn.append(
            el("span", "v20p-me-key-sym", item.symbol),
            el("span", "v20p-me-key-lbl", item.name),
          );
          kBtn.addEventListener("click", () => {
            const nextIdx = meState.navDirRunes.indexOf("");
            if (nextIdx === -1) return;
            meState.navDirRunes[nextIdx] = item.symbol;
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          keypad.append(kBtn);
        });

        const dirActions = el("div", "v20p-me-dir-actions");
        const clrBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-sm", "清空序列");
        clrBtn.type = "button";
        clrBtn.disabled = busy || !canAct;
        clrBtn.addEventListener("click", () => {
          meState.navDirRunes = ["", "", "", ""];
          sfx("click");
          invalidate("mirror_escape");
          render();
        });

        const ready = meState.navDirRunes.every(Boolean);
        const sendDirBtn = el("button", "v20p-btn v20p-btn-primary v20p-btn-sm", "📡 下达符文指令");
        sendDirBtn.type = "button";
        sendDirBtn.disabled = busy || !canAct || !ready;
        sendDirBtn.addEventListener("click", async () => {
          sfx("chime");
          await postAction(
            { action: "send_directive", runes: [...meState.navDirRunes] },
            "下达符文指令失败",
          );
        });

        dirActions.append(clrBtn, sendDirBtn);
        dirBox.append(slotsRow, keypad, dirActions);
        workspace.append(card, dirBox);
        return;
      }

      if (bp.kind === "prism_circuit") {
        // Schematics table
        const schGrid = el("div", "v20p-me-schematics");
        (bp.schematics || []).forEach((sch) => {
          const isMarked = meState.navBookmarkId === sch.circuit_code;
          const row = el("button", `v20p-me-sch-card${isMarked ? " is-bookmarked" : ""}`);
          row.type = "button";
          row.addEventListener("click", () => {
            meState.navBookmarkId = isMarked ? "" : sch.circuit_code;
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          row.append(el("div", "v20p-me-sch-code", `回路 ${sch.circuit_code}`));

          const sRow = el("div", "v20p-me-sch-line");
          sRow.append(el("span", "v20p-me-sch-mode", "单频稳压："));
          (sch.on_colors_single || []).forEach((cName) => {
            sRow.append(el("span", `v20p-me-crystal-tag ${CRYSTAL_COLOR_CLASS[cName] || ""}`, cName));
          });

          const dRow = el("div", "v20p-me-sch-line");
          dRow.append(el("span", "v20p-me-sch-mode", "双频共振："));
          (sch.on_colors_dual || []).forEach((cName) => {
            dRow.append(el("span", `v20p-me-crystal-tag ${CRYSTAL_COLOR_CLASS[cName] || ""}`, cName));
          });

          row.append(sRow, dRow);
          schGrid.append(row);
        });
        card.append(schGrid);

        // Crystal wattages
        const wattGrid = el("div", "v20p-me-watt-grid");
        (bp.crystal_wattages || []).forEach((cw) => {
          const chip = el("div", `v20p-me-watt-chip ${CRYSTAL_COLOR_CLASS[cw.color_id] || CRYSTAL_COLOR_CLASS[cw.crystal] || ""}`);
          chip.append(
            el("span", "v20p-me-watt-name", cw.crystal),
            el("strong", "v20p-me-watt-val", `${cw.flux} MW`),
          );
          wattGrid.append(chip);
        });
        card.append(wattGrid);

        if (bp.override_rule) {
          card.append(el("div", "v20p-me-override-alert", `⚠ ${bp.override_rule}`));
        }

        // Navigator Directive Composer (Chamber 2: S1..S6)
        const dirBox = el("div", "v20p-card-box is-highlight v20p-me-directive-box");
        dirBox.append(
          el("h4", "v20p-sec-title", "📡 向操作员下达棱镜开关指令"),
          el("div", "v20p-muted", "勾选需要开启的开关 S1~S6（核对镜像覆写规则后再发送）："),
        );

        const swRow = el("div", "v20p-me-dir-switches");
        meState.navDirSwitches.forEach((on, idx) => {
          const b = el("button", `v20p-btn v20p-btn-sm v20p-me-dir-sw${on ? " is-active" : ""}`, `S${idx + 1} ${on ? "开" : "关"}`);
          b.type = "button";
          b.disabled = busy || !canAct;
          b.addEventListener("click", () => {
            meState.navDirSwitches[idx] = !meState.navDirSwitches[idx];
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          swRow.append(b);
        });

        const dirActions = el("div", "v20p-me-dir-actions");
        const sendBtn = el("button", "v20p-btn v20p-btn-primary v20p-btn-sm", "📡 下达开关指令");
        sendBtn.type = "button";
        sendBtn.disabled = busy || !canAct;
        sendBtn.addEventListener("click", async () => {
          sfx("chime");
          await postAction(
            { action: "send_directive", switches: [...meState.navDirSwitches] },
            "下达开关指令失败",
          );
        });
        dirActions.append(sendBtn);
        dirBox.append(swRow, dirActions);

        workspace.append(card, dirBox);
        return;
      }

      // Chamber 3: gravity_scale blueprint
      const massGrid = el("div", "v20p-me-mass-grid");
      const massByIdx = [];
      (bp.orb_mass_table || []).forEach((orb, idx) => {
        massByIdx[idx] = Number(orb.mass) || 0;
        const mCard = el("div", `v20p-me-mass-card ${CRYSTAL_COLOR_CLASS[orb.color] || ""}`);
        mCard.append(
          el("span", "v20p-me-orb-dot"),
          el("span", "v20p-me-mass-name", orb.name),
          el("strong", "v20p-me-mass-val", `${orb.mass} 星吨`),
        );
        massGrid.append(mCard);
      });
      card.append(massGrid);

      const multRow = el("div", "v20p-me-mult-row");
      (bp.ring_multipliers || []).forEach((r) => {
        multRow.append(el("span", "v20p-pill is-gold", `${r.name} · ×${r.multiplier}`));
      });
      card.append(multRow);

      const sealGrid = el("div", "v20p-me-seals-grid");
      (bp.seal_blueprints || []).forEach((sb) => {
        const isMarked = meState.navBookmarkId === sb.seal_id;
        const sCard = el("button", `v20p-me-seal-card${isMarked ? " is-bookmarked" : ""}`);
        sCard.type = "button";
        sCard.addEventListener("click", () => {
          meState.navBookmarkId = isMarked ? "" : sb.seal_id;
          sfx("click");
          invalidate("mirror_escape");
          render();
        });
        sCard.append(el("div", "v20p-me-seal-title", sb.seal_name));
        const tList = sb.target_torques_list || [
          sb.target_torques?.inner ?? 0,
          sb.target_torques?.middle ?? 0,
          sb.target_torques?.outer ?? 0,
        ];
        const tRow = el("div", "v20p-me-torque-row");
        tRow.append(
          el("span", "v20p-pill is-info", `内环 ${tList[0]} (需${tList[0]}吨)`),
          el("span", "v20p-pill is-violet", `中环 ${tList[1]} (需${tList[1] / 2}吨)`),
          el("span", "v20p-pill is-gold", `外环 ${tList[2]} (需${tList[2] / 3}吨)`),
        );
        sCard.append(tRow);
        sealGrid.append(sCard);
      });
      card.append(sealGrid);

      // Navigator Directive Composer (Chamber 3: 4 orbs -> rings 0/1/2)
      const dirBox = el("div", "v20p-card-box is-highlight v20p-me-directive-box");
      dirBox.append(el("h4", "v20p-sec-title", "📡 向操作员下达引力配平指令"));

      const calcMasses = [0, 0, 0];
      const orbRows = el("div", "v20p-me-dir-orbs");
      (bp.orb_mass_table || []).forEach((orb, idx) => {
        const chosen = clamp(meState.navDirOrbRings[idx] ?? 0, 0, 2);
        calcMasses[chosen] += Number(orb.mass) || 0;
        const row = el("div", "v20p-me-dir-orb-row");
        const label = el("span", `v20p-me-crystal-tag ${CRYSTAL_COLOR_CLASS[orb.color] || ""}`, `${orb.name} (${orb.mass}吨)`);
        const seg = el("div", "v20p-seg");
        [0, 1, 2].forEach((rIdx) => {
          const rb = el("button", `v20p-btn v20p-btn-xs${chosen === rIdx ? " is-active" : ""}`, RING_LABELS[rIdx]);
          rb.type = "button";
          rb.disabled = busy || !canAct;
          rb.addEventListener("click", () => {
            meState.navDirOrbRings[idx] = rIdx;
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          seg.append(rb);
        });
        row.append(label, seg);
        orbRows.append(row);
      });

      const preview = el(
        "div",
        "v20p-me-torque-preview",
        `当前方案推算力矩：内环 ${calcMasses[0] * 1} · 中环 ${calcMasses[1] * 2} · 外环 ${calcMasses[2] * 3}`,
      );

      const dirActions = el("div", "v20p-me-dir-actions");
      const sendBtn = el("button", "v20p-btn v20p-btn-primary v20p-btn-sm", "📡 下达引力配平指令");
      sendBtn.type = "button";
      sendBtn.disabled = busy || !canAct;
      sendBtn.addEventListener("click", async () => {
        sfx("chime");
        await postAction(
          { action: "send_directive", orb_rings: [...meState.navDirOrbRings] },
          "下达引力指令失败",
        );
      });
      dirActions.append(sendBtn);
      dirBox.append(orbRows, preview, dirActions);

      workspace.append(card, dirBox);
    }

    function renderOperatorPanel(workspace, g, canAct) {
      const cp = g.control_panel;
      if (!cp) return;

      const card = el("div", "v20p-card-box v20p-me-panel");
      const head = el("div", "v20p-sec-head");
      head.append(
        el("h3", "v20p-sec-title", `⚙ ${cp.title || "机关室实体控制台"}`),
        el("span", "v20p-pill is-info", "仅操作员可控"),
      );
      card.append(head);

      if (cp.kind === "rune_lock") {
        // Engraved Markings Plaque
        const plaque = el("div", "v20p-me-plaque");
        plaque.append(
          el("div", "v20p-me-plaque-item", `星座铭文：${cp.zodiac_name}`),
          el("div", "v20p-me-plaque-item", `外圈星等：${"★".repeat(cp.star_magnitude || 0)} (${cp.star_magnitude} 颗星)`),
          el("div", "v20p-me-plaque-item", `旋向刻度：${cp.dial_orientation === "clockwise" ? "↻" : "↺"} ${cp.dial_orientation_zh}`),
        );

        const reportBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-xs", "📡 一键汇报面板铭文");
        reportBtn.type = "button";
        reportBtn.disabled = busy || !canAct;
        reportBtn.addEventListener("click", async () => {
          sfx("click");
          const reportMsg = `【面板铭文】星座「${cp.zodiac_name}」，星等 ${cp.star_magnitude} 颗星，方向「${cp.dial_orientation_zh}」！`;
          await postAction({ action: "send_signal", message: reportMsg }, "发送汇报失败");
        });
        plaque.append(reportBtn);
        card.append(plaque);

        // 4 Rune Dial Slots
        const slots = Array.isArray(cp.input_slots) ? cp.input_slots : ["", "", "", ""];
        const slotsRow = el("div", "v20p-me-slots-row");
        slots.forEach((sym, idx) => {
          const selected = meState.opSelectedSlot === idx;
          const slotBtn = el("button", `v20p-me-slot${sym ? " is-filled" : ""}${selected ? " is-selected" : ""}`);
          slotBtn.type = "button";
          slotBtn.disabled = busy || !canAct;
          slotBtn.append(
            el("span", "v20p-me-slot-idx", `槽位 ${idx + 1}`),
            el("strong", "v20p-me-slot-sym", sym || "—"),
            el("span", "v20p-me-slot-tip", sym ? "点击清空" : selected ? "待填入" : "点击选中"),
          );
          slotBtn.addEventListener("click", async () => {
            if (busy || !canAct) return;
            if (sym) {
              meState.opSelectedSlot = idx;
              sfx("click");
              await postAction({ action: "set_rune_slot", slot: idx, rune: "" }, "清空槽位失败");
            } else {
              meState.opSelectedSlot = selected ? -1 : idx;
              sfx("click");
              invalidate("mirror_escape");
              render();
            }
          });
          slotsRow.append(slotBtn);
        });
        card.append(slotsRow);

        // 8 Astral Rune Keypad
        const keypad = el("div", "v20p-me-rune-keypad");
        (cp.available_runes || ESCAPE_RUNES).forEach((item) => {
          const kBtn = el("button", "v20p-btn v20p-btn-sm v20p-me-rune-key");
          kBtn.type = "button";
          kBtn.disabled = busy || !canAct;
          kBtn.append(
            el("span", "v20p-me-key-sym", item.symbol),
            el("span", "v20p-me-key-lbl", item.name),
          );
          kBtn.addEventListener("click", async () => {
            if (busy || !canAct) return;
            sfx("move");
            if (meState.opSelectedSlot >= 0 && meState.opSelectedSlot < 4) {
              const target = meState.opSelectedSlot;
              meState.opSelectedSlot = -1;
              await postAction({ action: "set_rune_slot", slot: target, rune: item.symbol }, "填入符文失败");
            } else {
              await postAction({ action: "press_rune", rune: item.symbol }, "填入符文失败");
            }
          });
          keypad.append(kBtn);
        });
        card.append(keypad);

        const allFilled = slots.every(Boolean);
        const foot = el("div", "v20p-me-op-actions");
        const clrBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-sm", "清空全部槽位");
        clrBtn.type = "button";
        clrBtn.disabled = busy || !canAct || !slots.some(Boolean);
        clrBtn.addEventListener("click", async () => {
          meState.opSelectedSlot = -1;
          sfx("click");
          await postAction({ action: "clear_runes" }, "清空失败");
        });

        const clueBtn = el("button", "v20p-btn v20p-btn-brass v20p-btn-sm", "🆘 请求领航提示");
        clueBtn.type = "button";
        clueBtn.disabled = busy || !canAct;
        clueBtn.addEventListener("click", async () => {
          sfx("chime");
          await postAction({ action: "request_clue" }, "请求提示失败");
        });

        const subBtn = el("button", "v20p-btn v20p-btn-primary", "🔓 锁定提交符文");
        subBtn.type = "button";
        subBtn.disabled = busy || !canAct || !allFilled;
        subBtn.addEventListener("click", async () => {
          sfx("chime");
          await postAction({ action: "submit_chamber" }, "提交符文锁失败");
        });

        foot.append(clrBtn, clueBtn, subBtn);
        card.append(foot);
        workspace.append(card);
        return;
      }

      if (cp.kind === "prism_circuit") {
        const switches = Array.isArray(cp.switches) ? cp.switches : [];

        // Circuit Markings Plaque
        const plaque = el("div", "v20p-me-plaque");
        plaque.append(
          el("div", "v20p-me-plaque-item", `回路代号：${cp.circuit_code}`),
          el("div", "v20p-me-plaque-item", `稳压模式：${cp.relay_mode_zh}`),
        );
        const reportBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-xs", "📡 一键汇报回路与晶石");
        reportBtn.type = "button";
        reportBtn.disabled = busy || !canAct;
        reportBtn.addEventListener("click", async () => {
          sfx("click");
          const swTxt = switches.map((s) => `${s.code}=${s.crystal}`).join("、");
          const reportMsg = `【回路铭文】代号「${cp.circuit_code}」，模式「${cp.relay_mode_zh}」，晶石：${swTxt}。`;
          await postAction({ action: "send_signal", message: reportMsg }, "发送汇报失败");
        });
        plaque.append(reportBtn);
        card.append(plaque);

        // Live Flux Meter
        const fluxBox = el("div", "v20p-me-flux-meter");
        const fluxHead = el("div", "v20p-sec-head");
        fluxHead.append(
          el("span", "v20p-sec-title", "⚡ 实时棱镜通量"),
          el("strong", "v20p-me-flux-val", `${cp.current_flux ?? 0} MW · 已开启 ${cp.active_count ?? 0}/6`),
        );
        const fluxBar = el("progress", "v20p-progress");
        fluxBar.max = 160;
        fluxBar.value = clamp(Number(cp.current_flux) || 0, 0, 160);
        fluxBox.append(fluxHead, fluxBar);
        card.append(fluxBox);

        // 6 Glowing Astral Toggle Switches
        const swGrid = el("div", "v20p-me-switch-grid");
        switches.forEach((sw) => {
          const cCls = CRYSTAL_COLOR_CLASS[sw.crystal] || "";
          const swBtn = el("button", `v20p-me-switch ${cCls}${sw.on ? " is-on" : " is-off"}`);
          swBtn.type = "button";
          swBtn.disabled = busy || !canAct;
          swBtn.append(
            el("span", "v20p-me-sw-code", sw.code),
            el("span", "v20p-me-sw-gem", "◆"),
            el("span", "v20p-me-sw-crystal", sw.crystal),
            el("span", "v20p-me-sw-lamp", sw.on ? "ON" : "OFF"),
          );
          swBtn.addEventListener("click", async () => {
            if (busy || !canAct) return;
            sfx("move");
            await postAction({ action: "toggle_switch", index: sw.index }, "切换开关失败");
          });
          swGrid.append(swBtn);
        });
        card.append(swGrid);

        const foot = el("div", "v20p-me-op-actions");
        const clueBtn = el("button", "v20p-btn v20p-btn-brass v20p-btn-sm", "🆘 请求领航提示");
        clueBtn.type = "button";
        clueBtn.disabled = busy || !canAct;
        clueBtn.addEventListener("click", async () => {
          sfx("chime");
          await postAction({ action: "request_clue" }, "请求提示失败");
        });

        const subBtn = el("button", "v20p-btn v20p-btn-primary", "⚡ 锁定棱镜电路");
        subBtn.type = "button";
        subBtn.disabled = busy || !canAct;
        subBtn.addEventListener("click", async () => {
          sfx("chime");
          await postAction({ action: "submit_chamber" }, "提交棱镜电路失败");
        });
        foot.append(clueBtn, subBtn);
        card.append(foot);
        workspace.append(card);
        return;
      }

      // Chamber 3: gravity_scale control panel
      const orbs = Array.isArray(cp.orbs) ? cp.orbs : [];
      const rings = Array.isArray(cp.rings) ? cp.rings : [
        { ring: 0, name: "内环", multiplier: 1 },
        { ring: 1, name: "中环", multiplier: 2 },
        { ring: 2, name: "外环", multiplier: 3 },
      ];

      const plaque = el("div", "v20p-me-plaque");
      plaque.append(
        el("div", "v20p-me-plaque-item", `校准星印：${cp.seal_name}`),
        el("div", "v20p-me-plaque-item", `已安放星核：${cp.placed_count ?? 0}/4`),
      );
      const reportBtn = el("button", "v20p-btn v20p-btn-ghost v20p-btn-xs", "📡 一键汇报校准星印");
      reportBtn.type = "button";
      reportBtn.disabled = busy || !canAct;
      reportBtn.addEventListener("click", async () => {
        sfx("click");
        await postAction(
          { action: "send_signal", message: `【引力底座铭文】校准星印为「${cp.seal_name}」，请查表计算四颗星核应放的轨道环！` },
          "发送汇报失败",
        );
      });
      plaque.append(reportBtn);
      card.append(plaque);

      // 3 Orbital Ring Bays (live balance readout)
      const ringsGrid = el("div", "v20p-me-rings-grid");
      rings.forEach((r) => {
        const seatedOrbs = orbs.filter((o) => o.ring === r.ring);
        const bay = el("div", `v20p-me-ring-bay is-ring-${r.ring}`);
        const bayHead = el("div", "v20p-me-ring-head");
        bayHead.append(
          el("strong", "", `${r.name} (×${r.multiplier})`),
          el("span", "v20p-sec-meta", `${seatedOrbs.length} 颗星核`),
        );
        const bayOrbs = el("div", "v20p-me-ring-orbs");
        if (!seatedOrbs.length) {
          bayOrbs.append(el("span", "v20p-muted", "空轨道"));
        } else {
          seatedOrbs.forEach((o) => {
            bayOrbs.append(el("span", `v20p-me-orb-pill ${CRYSTAL_COLOR_CLASS[o.color] || ""}`, `● ${o.name}`));
          });
        }
        bay.append(bayHead, bayOrbs);
        ringsGrid.append(bay);
      });
      card.append(ringsGrid);

      // 4 Planetary Orb Controls
      const orbControls = el("div", "v20p-me-orb-controls");
      orbs.forEach((orb, idx) => {
        const row = el("div", "v20p-me-orb-ctrl-row");
        const badge = el("div", `v20p-me-orb-label ${CRYSTAL_COLOR_CLASS[orb.color] || ""}`);
        badge.append(el("span", "v20p-me-orb-dot"), el("strong", "", orb.name));

        const seg = el("div", "v20p-seg");
        [
          [-1, "托盘"],
          [0, "内环×1"],
          [1, "中环×2"],
          [2, "外环×3"],
        ].forEach(([rVal, rLbl]) => {
          const b = el("button", `v20p-btn v20p-btn-xs${orb.ring === rVal ? " is-active" : ""}`, rLbl);
          b.type = "button";
          b.disabled = busy || !canAct;
          b.addEventListener("click", async () => {
            if (busy || !canAct || orb.ring === rVal) return;
            sfx("move");
            await postAction({ action: "place_orb", orb_index: idx, ring: rVal }, "放置星核失败");
          });
          seg.append(b);
        });
        row.append(badge, seg);
        orbControls.append(row);
      });
      card.append(orbControls);

      const foot = el("div", "v20p-me-op-actions");
      const clueBtn = el("button", "v20p-btn v20p-btn-brass v20p-btn-sm", "🆘 请求领航提示");
      clueBtn.type = "button";
      clueBtn.disabled = busy || !canAct;
      clueBtn.addEventListener("click", async () => {
        sfx("chime");
        await postAction({ action: "request_clue" }, "请求提示失败");
      });

      const subBtn = el("button", "v20p-btn v20p-btn-primary", "⚖ 锁定引力校准");
      subBtn.type = "button";
      subBtn.disabled = busy || !canAct || !cp.ready_to_submit;
      subBtn.addEventListener("click", async () => {
        sfx("chime");
        await postAction({ action: "submit_chamber" }, "提交引力校准失败");
      });
      foot.append(clueBtn, subBtn);
      card.append(foot);

      workspace.append(card);
    }

    function renderEscapeSolutionRecap(workspace, g) {
      const recaps = Array.isArray(g.solution_recap) ? g.solution_recap : [];
      const card = el("div", "v20p-card-box v20p-me-recap");
      card.append(el("h3", "v20p-sec-title", "✦ 三重星穹密室终局解密档案"));

      if (!recaps.length) {
        card.append(el("div", "v20p-muted", "本局密室档案已封存。"));
        workspace.append(card);
        return;
      }

      const list = el("div", "v20p-me-recap-list");
      recaps.forEach((item) => {
        const box = el("div", "v20p-me-recap-item");
        box.append(el("strong", "v20p-me-recap-title", item.title || `第 ${item.chamber_number} 密室`));
        const sol = item.solution || {};
        if (item.kind === "rune_lock" && Array.isArray(sol.runes)) {
          box.append(el("div", "v20p-me-recap-val", `符文解：${sol.runes.join("  →  ")}`));
        } else if (item.kind === "prism_circuit" && Array.isArray(sol.switches)) {
          const ons = sol.switches
            .map((v, i) => (v ? `S${i + 1}` : ""))
            .filter(Boolean)
            .join("、") || "全部关闭";
          const ov = sol.override_triggered ? "（触发 S3 镜像覆写）" : "（未触发覆写）";
          box.append(el("div", "v20p-me-recap-val", `开启开关：${ons} · 目标通量 ${sol.target_flux ?? 0} MW ${ov}`));
        } else if (item.kind === "gravity_scale" && Array.isArray(sol.orb_rings)) {
          const names = ["炽星石", "潮汐核", "翡翠晶", "琥珀核"];
          const pairs = sol.orb_rings.map((r, i) => `${names[i]}→${RING_SHORT[r] || r}`).join("，");
          const t = Array.isArray(sol.target_torques) ? sol.target_torques.join(" / ") : "";
          box.append(el("div", "v20p-me-recap-val", `配平：${pairs}（力矩 ${t}）`));
        }
        list.append(box);
      });
      card.append(list);
      workspace.append(card);
    }

    function renderMirrorEscape(sh, room) {
      const g = room.game;
      const isLobby = room.status === "setup" || room.status === "waiting" || !g;
      const opts = setupOpts.mirror_escape;
      const rid = roomKey(room);
      const roomDiff = String(room.difficulty || "normal").toLowerCase();

      const commsCount = Array.isArray(g?.comms_log) ? g.comms_log.length : 0;
      const lastEvSeq = Array.isArray(g?.events) && g.events.length ? (g.events[g.events.length - 1]?.seq || 0) : 0;
      const sig = isLobby
        ? `lobby:${rid}:${room.status || ""}:${roomDiff}:${opts.fill_ai ? 1 : 0}:${opts.swap_roles ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`
        : `play:${rid}:${room.status || ""}:${g.phase}:${g.move_count}:${g.mistakes}:${g.chambers_cleared}:${g.my_role}:${commsCount}:${lastEvSeq}:${g.finished ? 1 : 0}:${meState.opSelectedSlot}:${meState.navBookmarkId}:${meState.navDirRunes.join(",")}:${meState.navDirSwitches.map((x) => (x ? 1 : 0)).join("")}:${meState.navDirOrbRings.join(",")}:${resignConfirm.mirror_escape ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;

      if (renderKeys.mirror_escape === sig) return;
      renderKeys.mirror_escape = sig;

      sh.lobby.hidden = !isLobby;
      sh.playWrap.hidden = isLobby;

      if (isLobby) {
        sh.finishBanner.hidden = true;
        const visitors = Array.isArray(room.visitors) ? room.visitors : [];
        const seated = visitors.filter((v) => v.is_player);
        const aiCount = opts.fill_ai ? Math.max(0, 2 - seated.length) : 0;
        const enough = opts.fill_ai || seated.length >= 2;
        const diffZh = DIFF_LABELS[roomDiff] || roomDiff;

        setPills(sh.headerPills, [
          { text: "2 人非对称协作", cls: "is-gold" },
          { text: "3 重星穹密室", cls: "is-violet" },
          { text: `难度 · ${diffZh}`, cls: "" },
        ]);

        sh.lobby.replaceChildren();
        const hero = el("div", "v20p-setup-hero");
        hero.append(
          el("h3", "v20p-sec-title", "✦ 星穹镜像密室 · 双人集结厅"),
          el("p", "v20p-setup-desc", GAME_META.mirror_escape.desc),
        );

        const seatsBox = el("div", "v20p-card-box");
        const seatsHead = el("div", "v20p-sec-head");
        seatsHead.append(
          el("h3", "v20p-sec-title", "双人分工席位"),
          el(
            "span",
            "v20p-sec-meta",
            opts.fill_ai
              ? `${seated.length} 位真人入座 · ${aiCount} 位星灵 AI 搭档`
              : `${seated.length}/2 位真人入座`,
          ),
        );
        const roleLabels = opts.swap_roles
          ? ["⚙ 机关操作员", "🧭 星图领航员"]
          : ["🧭 星图领航员", "⚙ 机关操作员"];
        const seatsRow = el("div", "v20p-lobby-seats");
        seated.slice(0, 2).forEach((v, idx) => {
          const chip = el("span", `v20p-seat-chip${idx === 0 ? " is-host" : ""}`);
          chip.append(
            el("span", "v20p-seat-badge", roleLabels[idx] || "星客"),
            el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
          );
          seatsRow.append(chip);
        });
        for (let i = 0; i < aiCount; i += 1) {
          const rIdx = seated.length + i;
          const chip = el("span", "v20p-seat-chip is-ai");
          chip.append(
            el("span", "v20p-seat-badge", roleLabels[rIdx] || "AI 搭档"),
            el("span", "", `${getBotName()} · 星灵 AI`),
          );
          seatsRow.append(chip);
        }
        seatsBox.append(seatsHead, seatsRow);

        const ctrlWrap = el("div", "v20p-lobby-controls");

        const roleGrp = el("div", "v20p-opt-group");
        roleGrp.append(el("span", "v20p-opt-label", "1 号席角色分工"));
        const roleSeg = el("div", "v20p-seg");
        [
          [false, "🧭 担任星图领航员（看蓝图指挥）"],
          [true, "⚙ 担任机关操作员（控面板解密）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v20p-btn v20p-btn-sm${opts.swap_roles === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.swap_roles = val;
            sfx("click");
            invalidate("mirror_escape");
            render();
          });
          roleSeg.append(btn);
        });
        roleGrp.append(roleSeg);

        const aiGrp = el("div", "v20p-opt-group");
        aiGrp.append(el("span", "v20p-opt-label", "星灵 AI 搭档补位"));
        const aiBtn = el("button", `v20p-btn v20p-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启（单人可与 AI 搭档）" : "已关闭（仅限 2 位真人）");
        aiBtn.type = "button";
        aiBtn.addEventListener("click", () => {
          opts.fill_ai = !opts.fill_ai;
          sfx("click");
          invalidate("mirror_escape");
          render();
        });
        aiGrp.append(aiBtn);

        const diffInfo = el(
          "div",
          "v20p-muted",
          `当前房间难度：${diffZh}（随房间难度设定决定星灵领航员提示详细度）`,
        );

        ctrlWrap.append(roleGrp, aiGrp, diffInfo);
        sh.lobby.append(
          hero,
          seatsBox,
          ctrlWrap,
          buildSetupFooter(
            room,
            "mirror_escape",
            "步入星穹镜像密室",
            !enough,
            !enough ? "需要 2 位真人入座，或开启星灵 AI 补位" : "",
          ),
        );
        return;
      }

      // Reset per-chamber composer state when advancing chamber or entering a new room
      const roomIdStr = rid;
      const chamberKey = `${roomIdStr}:${g.chamber_number}:${g.chamber_kind}`;
      if (meState.lastRoomId !== roomIdStr) {
        meState.lastRoomId = roomIdStr;
        meState.commsDraft = "";
        if (sh.refs.me?.commsInput) sh.refs.me.commsInput.value = "";
      }
      if (meState.lastChamberKey !== chamberKey) {
        meState.lastChamberKey = chamberKey;
        meState.opSelectedSlot = -1;
        meState.navBookmarkId = "";
        meState.navDirRunes = ["", "", "", ""];
        meState.navDirSwitches = [false, false, false, false, false, false];
        meState.navDirOrbRings = [0, 0, 1, 2];
      }

      const refs = sh.refs.me;
      const stability = Number(g.stability ?? Math.max(0, (g.max_mistakes || 5) - (g.mistakes || 0)));
      const maxM = Number(g.max_mistakes || 5);

      setPills(sh.headerPills, [
        { text: `密室 ${g.chamber_number || 1}/${g.total_chambers || 3}`, cls: "is-gold" },
        { text: g.my_role_zh || "观战星灵", cls: g.my_role === "navigator" ? "is-violet" : g.my_role === "operator" ? "is-info" : "" },
        { text: `稳定度 ${stability}/${maxM}`, cls: stability <= 2 ? "is-cinnabar" : "is-emerald" },
      ]);

      sh.statusText.textContent = g.status_text || g.chamber_subtitle || "通过星波通讯协作破解密室";
      sh.statusBar.classList.toggle("is-turn", !g.finished && (g.my_role === "navigator" || g.my_role === "operator"));
      sh.resignBtn.hidden = g.finished || !room.is_player || g.my_role === "spectator";
      sh.resignBtn.textContent = resignConfirm.mirror_escape ? "确认撤离？" : "紧急撤离";

      // Chamber Stepper Header
      refs.stepper.replaceChildren();
      ESCAPE_CHAMBERS.forEach((ch) => {
        const cleared = (g.chambers_cleared || 0) >= ch.num;
        const active = !g.finished && (g.chamber_number || 1) === ch.num;
        const step = el(
          "div",
          `v20p-me-step${cleared ? " is-cleared" : active ? " is-current" : " is-locked"}`,
        );
        step.append(
          el("span", "v20p-me-step-icon", cleared ? "✓" : active ? "✦" : String(ch.num)),
          el("span", "v20p-me-step-label", `密室 ${ch.short}`),
        );
        refs.stepper.append(step);
      });

      // Stability Heart-Crystal Bar (5 crystals)
      refs.stabilityBox.replaceChildren();
      refs.stabilityBox.append(el("span", "v20p-me-stab-label", "密室稳定度"));
      const crystals = el("div", `v20p-me-crystals${stability <= 2 ? " is-low" : ""}`);
      for (let i = 0; i < maxM; i += 1) {
        const intact = i < stability;
        const crys = el("span", `v20p-me-crystal${intact ? " is-intact" : " is-shattered"}`, intact ? "♥" : "♡");
        crys.title = intact ? "星穹稳定水晶（完好）" : "已碎裂";
        crystals.append(crys);
      }
      refs.stabilityBox.append(crystals, el("span", "v20p-me-stab-num", `${stability}/${maxM}`));

      // Role & Team Banner
      refs.roleBanner.className = `v20p-me-role-banner is-role-${g.my_role || "spectator"}`;
      refs.roleBanner.replaceChildren();
      const roleInfo = el("div", "v20p-me-role-copy");
      const roleHeading = g.my_role === "navigator"
        ? "🧭 你的身份：星图领航员 · 独享星穹蓝图（无法触碰实体机关）"
        : g.my_role === "operator"
          ? "⚙ 你的身份：机关操作员 · 操控密室机关（无法查看星穹蓝图）"
          : "👁 观战视角 · 双人非对称视野严格隔离中";
      roleInfo.append(
        el("strong", "v20p-me-role-title", roleHeading),
        el("span", "v20p-muted", `当前关卡：${g.chamber_title || ""} — ${g.chamber_subtitle || ""}`),
      );

      const teamBadges = el("div", "v20p-me-team-badges");
      (g.players || []).forEach((p) => {
        const isMe = p.id === g.my_id;
        const badge = el("span", `v20p-pill${isMe ? " is-gold" : p.role === "navigator" ? " is-violet" : " is-info"}`);
        badge.textContent = `${p.role === "navigator" ? "🧭" : "⚙"} ${p.name}${p.is_ai ? " [AI]" : ""}${isMe ? " (你)" : ""}`;
        teamBadges.append(badge);
      });
      refs.roleBanner.append(roleInfo, teamBadges);

      // Finish Banner
      if (g.finished) {
        maybeCelebrate(room, g, Boolean(g.coop_won));
        sh.finishBanner.hidden = false;
        sh.finishBanner.className = `v20p-banner-finish ${g.coop_won ? "is-win" : "is-lose"}`;
        sh.finishBanner.replaceChildren();
        sh.finishBanner.append(
          el(
            "div",
            "v20p-finish-headline",
            g.coop_won
              ? "✦ 三重星门洞开！双人默契突破星穹镜像密室！"
              : "✦ 稳定水晶耗尽，镜像密室封锁！再接再厉！",
          ),
          el("div", "v20p-muted", `通关密室：${g.chambers_cleared || 0}/3 · 失误次数：${g.mistakes || 0}/${maxM} · 总交互 ${g.move_count || 0} 次`),
        );
        if (room.is_player) {
          const rematchPending = room.status === "rematch_pending";
          const foot = el("div", "v20p-finish-actions");
          const reBtn = el("button", "v20p-btn v20p-btn-primary", rematchPending ? "等待搭档确认重开…" : "再探新密室");
          reBtn.type = "button";
          reBtn.disabled = busy || rematchPending;
          reBtn.addEventListener("click", () => rematchMatch("mirror_escape"));
          foot.append(reBtn);
          sh.finishBanner.append(foot);
        }
      } else {
        sh.finishBanner.hidden = true;
      }

      // Strictly role-adapted Workspace
      refs.workspace.replaceChildren();
      const canAct = !g.finished && room.is_player && (g.my_role === "navigator" || g.my_role === "operator");

      if (g.finished) {
        renderEscapeSolutionRecap(refs.workspace, g);
      } else if (g.my_role === "navigator" && g.blueprint) {
        renderNavigatorBlueprint(refs.workspace, g, canAct);
      } else if (g.my_role === "operator" && g.control_panel) {
        renderOperatorPanel(refs.workspace, g, canAct);
      } else {
        const specCard = el("div", "v20p-card-box v20p-me-spectator");
        specCard.append(
          el("h3", "v20p-sec-title", "🔒 非对称机密视野保护中"),
          el(
            "p",
            "v20p-muted",
            "为防止剧透，观战席不展示领航员蓝图与操作员机关面板。你可以通过右侧星波通讯频道实时见证双方协作破译全过程！",
          ),
        );
        refs.workspace.append(specCard);
      }

      // Walkie-Talkie Comms Log
      refs.commsList.replaceChildren();
      const comms = Array.isArray(g.comms_log) ? g.comms_log : [];
      if (!comms.length) {
        refs.commsList.append(el("div", "v20p-event-empty", "星波频道已连通，等待首条协作情报…"));
      } else {
        const kindBadgeMap = {
          directive: "解码指令",
          clue: "星图线索",
          report: "机关汇报",
          request: "请求提示",
          signal: "星波信号",
        };
        comms.forEach((c) => {
          const isMine = c.sender_id && c.sender_id === g.my_id;
          const item = el(
            "div",
            `v20p-me-comm-msg is-role-${c.sender_role || "signal"} is-kind-${c.kind || "signal"}${isMine ? " is-mine" : ""}`,
          );
          const metaRow = el("div", "v20p-me-comm-meta");
          metaRow.append(
            el("strong", "", `${c.sender_role === "navigator" ? "🧭" : "⚙"} ${c.sender_name || ""}`),
            el("span", "v20p-me-comm-tag", `密室${c.chamber || 1} · ${kindBadgeMap[c.kind] || "通讯"}`),
          );
          item.append(metaRow, el("div", "v20p-me-comm-text", c.message || ""));
          refs.commsList.append(item);
        });
        refs.commsList.scrollTop = refs.commsList.scrollHeight;
      }

      // Quick Signal Buttons adapted to viewer role
      refs.commsQuick.replaceChildren();
      refs.commsQuick.hidden = !canAct;
      if (canAct) {
        const quickMsgs = g.my_role === "navigator"
          ? ["请汇报你面板上刻着的全部标记！", "已按规则解码完毕，请核对最新指令！"]
          : ["收到指令，正在执行操作！", "请帮我再确认一下规则细节！"];
        quickMsgs.forEach((txt) => {
          const qb = el("button", "v20p-btn v20p-btn-ghost v20p-btn-xs", txt);
          qb.type = "button";
          qb.disabled = busy;
          qb.addEventListener("click", async () => {
            sfx("click");
            await postAction({ action: "send_signal", message: txt }, "发送信号失败");
          });
          refs.commsQuick.append(qb);
        });
      }

      refs.commsForm.hidden = !canAct;
      refs.commsInput.disabled = busy || !canAct;
      refs.commsSendBtn.disabled = busy || !canAct;

      renderEvents(sh.eventsList, g.events, "双人星波频道已建立，携手逃离三重星穹密室！");
    }

    /* ======================================================================
       Unified Animation Loop & Lifecycle API
       ====================================================================== */

    function shouldAnimateActive() {
      if (isLite()) return false;
      const room = host?.getRoom?.();
      const g = room?.game;
      if (!room || !g || room.status === "setup" || room.status === "waiting") return false;
      if (room.game_type === "nonogram") {
        return Boolean(g.finished && g.solution && !nonoState.showBotBoard);
      }
      return false;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      const tick = (now) => {
        if (!shouldAnimateActive()) {
          rafId = 0;
          redrawActiveCanvas();
          return;
        }
        drawNonogramCanvas(now);
        rafId = window.requestAnimationFrame(tick);
      };
      rafId = window.requestAnimationFrame(tick);
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      if (nonoState.dragging) {
        nonoState.dragging = false;
        nonoState.dragPointerId = null;
        nonoState.dragChanges.clear();
      }
      detachNonogramWindowDrag();
    }

    function redrawActiveCanvas() {
      const room = host?.getRoom?.();
      if (!room?.game) return;
      if (room.game_type === "nonogram") {
        drawNonogramCanvas(performance.now());
      }
      if (shouldAnimateActive()) ensureRaf();
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      invalidateAll();

      V20_PUZZLE_GAMES.forEach((k) => {
        resignConfirm[k] = false;
      });

      hiState.draft = "";
      hiState.composing = false;
      hiState.lastRoomId = "";
      hiState.lastMoveCount = -1;
      hiState.wasFinished = false;

      nonoState.tool = 1;
      nonoState.hoverCell = null;
      nonoState.dragging = false;
      nonoState.dragPointerId = null;
      nonoState.dragChanges.clear();
      nonoState.optimisticCells.clear();
      nonoState.lastBoardSig = "";
      nonoState.clearConfirm = false;
      nonoState.showBotBoard = false;

      meState.lastRoomId = "";
      meState.lastChamberKey = "";
      meState.opSelectedSlot = -1;
      meState.navBookmarkId = "";
      meState.navDirRunes = ["", "", "", ""];
      meState.navDirSwitches = [false, false, false, false, false, false];
      meState.navDirOrbRings = [0, 0, 1, 2];
      meState.navDirNote = "";
      meState.commsDraft = "";

      shell = null;
    }

    function render() {
      const room = host?.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_PUZZLE_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === "v20_puzzle") {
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

      if (t === "handle_idiom") renderHandleIdiom(sh, room);
      else if (t === "nonogram") renderNonogram(sh, room);
      else if (t === "mirror_escape") renderMirrorEscape(sh, room);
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

  window.GameCompanionV20_PUZZLE = {
    createModule,
    create: createModule,
  };
})();
