(() => {
  "use strict";

  /* ==========================================================================
     Starlight Observatory v0.15.0 — UI Module C (5 Duel / Arcade / Music / Roguelike)
     1. planet_merge     (行星大合成) — 60fps 2D Rigid-Body Physics + Duel Meteors
     2. word_connections (星穹连词)   — 4x4 Starlight Word Grouping + Duel/Co-op
     3. starlight_echo   (星盘回响)   — 8-Key Circular Brass Harp Astrolabe (0ms Web Audio)
     4. starlight_rhythm (星轨节拍)   — 4-Lane AudioContext.currentTime Highway (0ms Judge)
     5. spire_climb      (星穹爬塔)   — 3-Act Roguelike Deckbuilder + Co-op Partner
     Strict CSP: Pure DOM createElement/textContent, zero external URLs
     ========================================================================== */

  const V15_C_GAMES = [
    "planet_merge",
    "word_connections",
    "starlight_echo",
    "starlight_rhythm",
    "spire_climb",
  ];

  /* ---------------- Planet Merge Constants ---------------- */

  const PM_W = 380;
  const PM_H = 490;
  const PM_LEFT = 18;
  const PM_RIGHT = 362;
  const PM_TOP = 84;
  const PM_BOTTOM = 474;
  const PM_CHAMBER_W = PM_RIGHT - PM_LEFT;
  const PM_CHAMBER_H = PM_BOTTOM - PM_TOP;
  const PM_DROP_Y = 44;
  const PM_DANGER_Y = 104;
  const PM_GRAVITY = 1140;
  const PM_FROST_R = 20;
  const PM_PHYS_RADII = [14, 19, 25, 31, 38, 45, 53, 61, 70, 79];

  const PM_DEFAULT_TIERS = [
    { tier: 0, name: "微陨石", radius: 16, color: "#94a3b8", glow: "#cbd5e1", score: 2 },
    { tier: 1, name: "冰慧星", radius: 22, color: "#38bdf8", glow: "#bae6fd", score: 6 },
    { tier: 2, name: "月卫", radius: 28, color: "#e2e8f0", glow: "#f8fafc", score: 14 },
    { tier: 3, name: "火星", radius: 35, color: "#f97316", glow: "#fdba74", score: 30 },
    { tier: 4, name: "蓝星", radius: 43, color: "#3b82f6", glow: "#93c5fd", score: 64 },
    { tier: 5, name: "海王星", radius: 52, color: "#6366f1", glow: "#a5b4fc", score: 128 },
    { tier: 6, name: "土星", radius: 62, color: "#eab308", glow: "#fef08a", score: 256 },
    { tier: 7, name: "红巨星", radius: 73, color: "#ef4444", glow: "#fca5a5", score: 512 },
    { tier: 8, name: "蓝超巨星", radius: 86, color: "#06b6d4", glow: "#67e8f9", score: 1024 },
    { tier: 9, name: "超新星", radius: 100, color: "#f59e0b", glow: "#fef9c3", score: 2048 },
  ];

  /* ---------------- Rhythm & Echo Constants ---------------- */

  const RHYTHM_W = 440;
  const RHYTHM_H = 480;
  const RHYTHM_JUDGE_Y = 416;
  const RHYTHM_LANE_COLORS = ["#f5b942", "#38bdf8", "#a78bfa", "#34d399"];
  const RHYTHM_LANE_NAMES = ["天枢", "天璇", "玉衡", "摇光"];
  const RHYTHM_DEFAULT_TRACKS = [
    { id: "star_waltz", title: "星穹圆舞曲", subtitle: "优雅三拍星光华尔兹 · 适合热身与精准连击", bpm: 108, duration_ms: 18000 },
    { id: "nebula_pulse", title: "星云脉冲", subtitle: "迷幻合成器脉冲节拍 · 灵动切分交替轨道", bpm: 124, duration_ms: 20000 },
    { id: "nova_sprint", title: "超新星疾走", subtitle: "高速街机星轨冲刺 · 挑战全连与极限准度", bpm: 140, duration_ms: 22000 },
  ];

  const SPIRE_NODE_ICONS = {
    battle: "⚔",
    elite: "★",
    campfire: "🔥",
    shop: "🛒",
    event: "✦",
    boss: "👑",
  };

  const SPIRE_KIND_LABEL = {
    attack: "攻击",
    skill: "技能",
    power: "能力",
  };

  const SPIRE_RARITY_LABEL = {
    starter: "基础",
    common: "普通",
    uncommon: "精良",
    rare: "稀有",
  };

  /* ---------------- Pure DOM & Canvas Helpers ---------------- */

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

  function renderEventsList(listEl, events, emptyText) {
    if (!listEl) return;
    listEl.replaceChildren();
    const list = Array.isArray(events) ? events.slice(-10).reverse() : [];
    if (!list.length) {
      listEl.appendChild(el("div", "v15c-history-empty", emptyText || "暂无观测记录"));
      return;
    }
    list.forEach((ev) => {
      const txt = typeof ev === "string" ? ev : (ev?.text || "");
      if (!txt) return;
      const cls = ev?.kind ? `v15c-history-item v15c-sp-log-item is-${ev.kind}` : "v15c-history-item";
      listEl.appendChild(el("div", cls, txt));
    });
  }

  /* ---------------- Local Web Audio Synthesizer (0ms Latency) ---------------- */

  function createAudioEngine() {
    let ctx = null;
    const activeNodes = new Set();

    function ensureCtx() {
      const AudioCtor = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtor) return null;
      if (!ctx) {
        try {
          ctx = new AudioCtor();
        } catch (_err) {
          return null;
        }
      }
      if (ctx.state === "suspended") {
        ctx.resume().catch(() => {});
      }
      return ctx;
    }

    function trackNode(osc) {
      activeNodes.add(osc);
      osc.onended = () => {
        activeNodes.delete(osc);
      };
    }

    function stopScheduled() {
      activeNodes.forEach((osc) => {
        try {
          osc.stop();
          osc.disconnect();
        } catch (_err) {}
      });
      activeNodes.clear();
    }

    function suspendQuietly() {
      stopScheduled();
      if (ctx && ctx.state === "running") {
        ctx.suspend().catch(() => {});
      }
    }

    function playHarpNote(freq, opts = {}) {
      const c = ensureCtx();
      if (!c || !Number.isFinite(freq) || freq <= 0) return;
      const now = c.currentTime + (opts.delay || 0);
      const dur = opts.duration || 0.72;
      const peak = opts.gain || 0.22;

      const master = c.createGain();
      master.gain.setValueAtTime(0.0001, now);
      master.gain.linearRampToValueAtTime(peak, now + 0.009);
      master.gain.exponentialRampToValueAtTime(peak * 0.42, now + 0.14);
      master.gain.exponentialRampToValueAtTime(0.0008, now + dur);
      master.connect(c.destination);

      // Fundamental triangle wave (warm plucked brass string)
      const osc1 = c.createOscillator();
      osc1.type = "triangle";
      osc1.frequency.setValueAtTime(freq, now);
      osc1.connect(master);
      trackNode(osc1);
      osc1.start(now);
      osc1.stop(now + dur + 0.02);

      // Second harmonic sine shimmer
      const osc2 = c.createOscillator();
      const g2 = c.createGain();
      osc2.type = "sine";
      osc2.frequency.setValueAtTime(freq * 2, now);
      g2.gain.setValueAtTime(0.32, now);
      g2.gain.exponentialRampToValueAtTime(0.001, now + dur * 0.65);
      osc2.connect(g2);
      g2.connect(master);
      trackNode(osc2);
      osc2.start(now);
      osc2.stop(now + dur * 0.7);

      // Subtle third harmonic sparkle
      const osc3 = c.createOscillator();
      const g3 = c.createGain();
      osc3.type = "sine";
      osc3.frequency.setValueAtTime(freq * 3, now);
      g3.gain.setValueAtTime(0.11, now);
      g3.gain.exponentialRampToValueAtTime(0.001, now + dur * 0.35);
      osc3.connect(g3);
      g3.connect(master);
      trackNode(osc3);
      osc3.start(now);
      osc3.stop(now + dur * 0.38);
    }

    function playMergeChime(tier) {
      const pentatonic = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0];
      const idx = clamp(Number(tier) || 0, 0, pentatonic.length - 1);
      playHarpNote(pentatonic[idx], { duration: 0.45, gain: 0.18 });
      if (idx >= 4) {
        playHarpNote(pentatonic[Math.min(pentatonic.length - 1, idx + 2)], {
          duration: 0.55,
          gain: 0.14,
          delay: 0.06,
        });
      }
    }

    function playRhythmHit(freq, judge) {
      if (judge === "miss") {
        const c = ensureCtx();
        if (!c) return;
        const now = c.currentTime;
        const osc = c.createOscillator();
        const g = c.createGain();
        osc.type = "sawtooth";
        osc.frequency.setValueAtTime(125, now);
        osc.frequency.exponentialRampToValueAtTime(72, now + 0.11);
        g.gain.setValueAtTime(0.09, now);
        g.gain.exponentialRampToValueAtTime(0.001, now + 0.12);
        osc.connect(g);
        g.connect(c.destination);
        trackNode(osc);
        osc.start(now);
        osc.stop(now + 0.13);
        return;
      }
      const f = Number(freq) || 440;
      if (judge === "perfect") {
        playHarpNote(f, { duration: 0.38, gain: 0.24 });
        playHarpNote(f * 1.5, { duration: 0.22, gain: 0.09, delay: 0.015 });
      } else if (judge === "great") {
        playHarpNote(f, { duration: 0.32, gain: 0.19 });
      } else {
        playHarpNote(f, { duration: 0.22, gain: 0.13 });
      }
    }

    function playBeatTick(atAudioTime, isDownbeat) {
      const c = ensureCtx();
      if (!c) return;
      const t = Math.max(c.currentTime, atAudioTime);
      const osc = c.createOscillator();
      const g = c.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(isDownbeat ? 196 : 146.83, t);
      osc.frequency.exponentialRampToValueAtTime(isDownbeat ? 98 : 73.42, t + 0.09);
      g.gain.setValueAtTime(isDownbeat ? 0.11 : 0.06, t);
      g.gain.exponentialRampToValueAtTime(0.0008, t + 0.10);
      osc.connect(g);
      g.connect(c.destination);
      trackNode(osc);
      osc.start(t);
      osc.stop(t + 0.11);
    }

    function playUiBlip(kind) {
      if (kind === "solve" || kind === "victory") {
        playHarpNote(392.0, { duration: 0.32, gain: 0.16 });
        playHarpNote(523.25, { duration: 0.42, gain: 0.17, delay: 0.08 });
        playHarpNote(659.25, { duration: 0.55, gain: 0.18, delay: 0.16 });
      } else if (kind === "one_away") {
        playHarpNote(440.0, { duration: 0.24, gain: 0.15 });
        playHarpNote(392.0, { duration: 0.30, gain: 0.14, delay: 0.11 });
      } else if (kind === "error") {
        playRhythmHit(110, "miss");
      } else if (kind === "card") {
        playHarpNote(523.25, { duration: 0.2, gain: 0.11 });
      } else if (kind === "select") {
        playHarpNote(440.0, { duration: 0.14, gain: 0.08 });
      }
    }

    return {
      ensureCtx,
      stopScheduled,
      suspendQuietly,
      playHarpNote,
      playMergeChime,
      playRhythmHit,
      playBeatTick,
      playUiBlip,
    };
  }

  /* ==========================================================================
     Main Module Factory
     ========================================================================== */

  function createModule(host) {
    const audio = createAudioEngine();

    let busy = false;
    let activeMountedGame = "";
    let mountedRefs = null;
    let fxBannerTimer = 0;
    let resignTimer = 0;
    let keyListenerAttached = false;

    const setupOpts = {
      planet_merge: { mode: "duel" },
      word_connections: { mode: "duel" },
      starlight_echo: { mode: "duel", target_length: 10 },
      starlight_rhythm: { mode: "duel", track_id: "star_waltz" },
      spire_climb: { mode: "solo" },
    };

    const renderKeys = {
      planet_merge: "",
      word_connections: "",
      starlight_echo: "",
      starlight_rhythm: "",
      spire_climb: "",
    };

    const resignConfirm = {
      planet_merge: false,
      word_connections: false,
      starlight_echo: false,
      starlight_rhythm: false,
      spire_climb: false,
    };

    /* ---------------- Per-Game Local State ---------------- */

    // 1. Planet Merge Physics Engine State
    const pmState = {
      roomKey: "",
      bodies: [],
      particles: [],
      popups: [],
      rings: [],
      stars: Array.from({ length: 34 }, (_, i) => ({
        x: PM_LEFT + 12 + ((i * 97) % (PM_CHAMBER_W - 24)),
        y: PM_TOP + 14 + ((i * 131) % (PM_CHAMBER_H - 28)),
        r: (i % 3 === 0 ? 1.6 : 1.0),
        phase: i * 0.7,
      })),
      aimX: PM_W / 2,
      dragging: false,
      dropSession: null,
      rafId: 0,
      lastTs: 0,
      bodyUid: 1,
    };

    // 2. Word Connections Local State
    const wcState = {
      roomKey: "",
      selected: [],
      shakeWords: new Set(),
      shakeKind: "",
      shakeTimer: 0,
      lastFxSeq: 0,
    };

    // 3. Starlight Echo Local State
    const echoState = {
      roomKey: "",
      lastAutoKey: "",
      playing: false,
      playingStep: -1,
      litKey: -1,
      litTimer: 0,
      playTimers: [],
      inputNotes: [],
      appendReady: false,
      lastMistakeStep: -1,
    };

    // 4. Starlight Rhythm Local State
    const rhState = {
      roomKey: "",
      playing: false,
      submitting: false,
      rafId: 0,
      audioStartTime: 0,
      perfStartTime: 0,
      useAudioClock: false,
      durationMs: 18000,
      leadInMs: 1400,
      bpm: 108,
      approachMs: 1350,
      windows: { perfect: 55, great: 110, good: 165 },
      notes: [],
      perfect: 0,
      great: 0,
      good: 0,
      miss: 0,
      combo: 0,
      maxCombo: 0,
      score: 0,
      laneFlash: [0, 0, 0, 0],
      lanePressed: [false, false, false, false],
      judgeFx: null,
      bursts: [],
      lastNoteTimeMs: 0,
    };

    // 5. Spire Climb Local State
    const spState = {
      roomKey: "",
      selectedTargetIdx: 0,
      showDeck: false,
      selectedRelicId: "",
      campfireUpgradeOpen: false,
    };

    /* ---------------- Shared Host Utilities ---------------- */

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

    function armResignReset(gameType) {
      window.clearTimeout(resignTimer);
      resignTimer = window.setTimeout(() => {
        resignConfirm[gameType] = false;
        renderKeys[gameType] = "";
        render();
      }, 4000);
    }

    async function sendV15Action(payload, errFallback = "操作失败") {
      if (busy) return null;
      const token = host.getVisitorToken();
      if (!token) {
        host.showToast("尚未获取访客身份，请稍候重试");
        return null;
      }
      busy = true;
      try {
        const data = await host.request("POST", "v15/action", {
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
        stopAllEffects();
        resetPerGameTransient();
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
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

    function getStartPayload(arg) {
      const gameType = typeof arg === "string" ? arg : arg?.game_type;
      if (!gameType || !V15_C_GAMES.includes(gameType)) return {};
      const opts = { ...setupOpts[gameType] };
      return { ...opts, options: { ...opts } };
    }

    function attachKeyListener() {
      if (keyListenerAttached) return;
      window.addEventListener("keydown", onGlobalKeyDown);
      window.addEventListener("keyup", onGlobalKeyUp);
      keyListenerAttached = true;
    }

    function detachKeyListener() {
      if (!keyListenerAttached) return;
      window.removeEventListener("keydown", onGlobalKeyDown);
      window.removeEventListener("keyup", onGlobalKeyUp);
      keyListenerAttached = false;
    }

    /* ---------------- Shared Shell Mounting ---------------- */

    function ensureShell(gameType, titleText, subtitleText, buildBodyFn) {
      const stage = document.getElementById("v15Stage");
      if (!stage) return null;
      const sameOwner = stage.dataset.v15Owner === "v15c"
        && stage.dataset.v15Game === gameType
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
      stage.dataset.v15Owner = "v15c";
      stage.dataset.v15Game = gameType;
      attachKeyListener();

      const root = el("div", "v15c-root");
      root.dataset.game = gameType;

      const header = el("header", "v15c-header");
      const copy = el("div", "v15c-header-copy");
      const titleEl = el("h2", "v15c-title", titleText);
      const subEl = el("p", "v15c-subtitle", subtitleText);
      copy.append(titleEl, subEl);
      const pillsEl = el("div", "v15c-pills");
      header.append(copy, pillsEl);

      const fxBanner = el("div", "v15c-fx-banner");
      fxBanner.hidden = true;

      const body = el("div", "v15c-body");
      const setupWrap = el("div", "v15c-setup");
      const activeWrap = el("div", "v15c-active");

      const finishBar = el("div", "v15c-finish-bar");
      finishBar.hidden = true;
      const finishCopy = el("div", "v15c-finish-copy");
      const finishTitle = el("div", "v15c-finish-title");
      const finishSub = el("div", "v15c-finish-sub");
      finishCopy.append(finishTitle, finishSub);
      const rematchBtn = el("button", "v15c-btn is-primary", "再来一局");
      rematchBtn.type = "button";
      rematchBtn.addEventListener("click", requestRematch);
      finishBar.append(finishCopy, rematchBtn);

      const historyBox = el("div", "v15c-history-box");
      historyBox.appendChild(el("div", "v15c-history-head", "观测记录"));
      const historyList = el("div", "v15c-history-list");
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
        pillsEl.appendChild(el("span", `v15c-pill${it.cls ? ` ${it.cls}` : ""}`, it.text));
      });
    }

    function buildSetupFooter(room, gameType, startLabel = "开启对局") {
      const actions = el("div", "v15c-setup-actions");
      if (!room?.is_player && !room?.admin_room) {
        const joinBtn = el("button", "v15c-btn is-gold", "入座玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || !room?.player_confirmed;
        joinBtn.addEventListener("click", claimSeat);
        actions.appendChild(joinBtn);
        if (!room?.player_confirmed) {
          actions.appendChild(el("span", "v15c-subtitle", "请先在聊天窗口确认访客绑定令牌后入座。"));
        }
      }
      const startBtn = el("button", "v15c-btn is-primary", startLabel);
      startBtn.type = "button";
      startBtn.disabled = busy || !room?.is_player;
      startBtn.addEventListener("click", () => startGameFromSetup(gameType));
      actions.appendChild(startBtn);
      return actions;
    }

    function renderFinishBar(refs, room, g, customTitle, customSub) {
      const done = Boolean(g?.finished || room?.status === "finished");
      refs.finishBar.hidden = !done;
      if (!done) return;
      refs.finishTitle.textContent = customTitle || (
        g?.winner === "draw"
          ? "✦ 势均力敌 · 平局收官"
          : g?.winner === "human"
          ? "✦ 星象佑胜 · 挑战达成！"
          : g?.winner === "bot"
          ? `${getBotName()} 略胜一筹`
          : "对局结束"
      );
      refs.finishSub.textContent = customSub || g?.status_text || g?.summary || "点击再来一局开启新一轮星穹博弈";
      refs.rematchBtn.disabled = busy || !room?.is_player;
    }

    function makeResignButton(gameType) {
      const btn = el("button", "v15c-btn is-danger is-sm", "认输");
      btn.type = "button";
      btn.addEventListener("click", () => {
        const room = host.getRoom();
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
        stopAllEffects();
        sendV15Action({ action: "resign" }, "认输操作失败");
      });
      return btn;
    }

    /* ========================================================================
       GAME 1: PLANET MERGE (行星大合成) — Real 60fps 2D Rigid-Body Physics
       ======================================================================== */

    function pmTierMeta(g, tier) {
      const list = Array.isArray(g?.tiers_meta) && g.tiers_meta.length >= 10
        ? g.tiers_meta
        : PM_DEFAULT_TIERS;
      if (tier < 0) {
        return { tier: -1, name: "冰霜陨石", color: "#38bdf8", glow: "#e0f2fe", score: 0 };
      }
      return list[clamp(tier, 0, list.length - 1)] || PM_DEFAULT_TIERS[0];
    }

    function pmPhysRadius(tier) {
      if (tier < 0) return PM_FROST_R;
      return PM_PHYS_RADII[clamp(tier, 0, PM_PHYS_RADII.length - 1)];
    }

    function pmResetLocal() {
      if (pmState.rafId) {
        window.cancelAnimationFrame(pmState.rafId);
        pmState.rafId = 0;
      }
      pmState.roomKey = "";
      pmState.bodies = [];
      pmState.particles = [];
      pmState.popups = [];
      pmState.rings = [];
      pmState.dropSession = null;
      pmState.dragging = false;
      pmState.aimX = PM_W / 2;
      pmState.lastTs = 0;
    }

    function pmHydrateFromServer(g) {
      const raw = Array.isArray(g?.human_planets) ? g.human_planets : [];
      pmState.bodies = raw.map((p) => {
        const tier = Number(p.tier ?? 0);
        const r = pmPhysRadius(tier);
        const x = clamp(PM_LEFT + Number(p.x ?? 0.5) * PM_CHAMBER_W, PM_LEFT + r, PM_RIGHT - r);
        const y = clamp(PM_TOP + Number(p.y ?? 0.8) * PM_CHAMBER_H, PM_TOP + r, PM_BOTTOM - r);
        return {
          uid: pmState.bodyUid++,
          tier,
          x,
          y,
          vx: 0,
          vy: 0,
          r,
          age: 2.0,
          popScale: 1,
          ttl: tier < 0 ? Number(p.ttl ?? 3) : 0,
          dead: false,
        };
      });
    }

    function pmSpawnParticles(x, y, color, count = 16, speed = 150) {
      for (let i = 0; i < count; i += 1) {
        const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.45;
        const spd = speed * (0.45 + Math.random() * 0.75);
        pmState.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 35,
          r: 2 + Math.random() * 3.2,
          color,
          life: 0.48 + Math.random() * 0.28,
          maxLife: 0.76,
        });
      }
    }

    function pmSpawnPopup(x, y, text, color) {
      pmState.popups.push({
        x,
        y,
        text,
        color,
        life: 0.95,
        maxLife: 0.95,
      });
    }

    function pmSpawnRing(x, y, maxR, color) {
      pmState.rings.push({
        x,
        y,
        r: 8,
        maxR,
        color,
        life: 0.42,
        maxLife: 0.42,
      });
    }

    function pmTriggerDrop(customX) {
      const room = host.getRoom();
      const g = room?.game;
      if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human") return;
      if (busy || pmState.dropSession) return;

      const droppedTier = Number(g.human_next_tier ?? 0);
      const r = pmPhysRadius(droppedTier);
      const rawX = typeof customX === "number" ? customX : pmState.aimX;
      const dropX = clamp(rawX, PM_LEFT + r + 2, PM_RIGHT - r - 2);
      const dropXNorm = clamp((dropX - PM_LEFT) / PM_CHAMBER_W, 0.02, 0.98);
      const meta = pmTierMeta(g, droppedTier);

      // Tick existing frost meteors TTL before dropping
      for (let i = pmState.bodies.length - 1; i >= 0; i -= 1) {
        const b = pmState.bodies[i];
        if (b.tier < 0) {
          b.ttl = (b.ttl || 1) - 1;
          if (b.ttl <= 0) {
            pmSpawnParticles(b.x, b.y, "#bae6fd", 10, 95);
            pmState.bodies.splice(i, 1);
          }
        }
      }

      // Inject incoming opponent frost meteors for this turn
      const incoming = Math.max(0, Number(g.pending_meteors_for_human || 0));
      for (let m = 0; m < incoming; m += 1) {
        const mx = PM_LEFT + 36 + ((m + 0.5) / Math.max(1, incoming)) * (PM_CHAMBER_W - 72);
        pmState.bodies.push({
          uid: pmState.bodyUid++,
          tier: -1,
          x: clamp(mx + (Math.random() - 0.5) * 18, PM_LEFT + PM_FROST_R, PM_RIGHT - PM_FROST_R),
          y: PM_TOP + 12 + m * 8,
          vx: (Math.random() - 0.5) * 35,
          vy: 70,
          r: PM_FROST_R,
          age: 0,
          popScale: 1.15,
          ttl: 3,
          dead: false,
        });
      }
      if (incoming > 0) {
        pmSpawnPopup(PM_W / 2, PM_TOP + 34, `❄ 冰霜陨石 ×${incoming}`, "#7dd3fc");
      }

      // Spawn dropped planet
      pmState.bodies.push({
        uid: pmState.bodyUid++,
        tier: droppedTier,
        x: dropX,
        y: PM_DROP_Y,
        vx: (Math.random() - 0.5) * 6,
        vy: 55,
        r,
        age: 0,
        popScale: 1.08,
        ttl: 0,
        dead: false,
      });

      audio.playHarpNote(220 + droppedTier * 36, { duration: 0.16, gain: 0.11 });

      pmState.dropSession = {
        droppedTier,
        dropXNorm: Number(dropXNorm.toFixed(4)),
        scoreGain: Number(meta.score || 2),
        merges: 0,
        maxTier: Math.max(Number(g.human_max_tier || 0), droppedTier),
        sentMeteors: 0,
        elapsed: 0,
        quietTime: 0,
        synced: false,
      };
      pmEnsureLoop();
    }

    function pmStepPhysics(dt, g) {
      const substeps = 4;
      const sdt = dt / substeps;
      const bodies = pmState.bodies;

      for (let s = 0; s < substeps; s += 1) {
        // 1. Integrate forces & boundaries
        for (let i = 0; i < bodies.length; i += 1) {
          const b = bodies[i];
          if (b.dead) continue;
          b.age += sdt;
          if (b.popScale > 1) {
            b.popScale = Math.max(1, b.popScale - sdt * 2.4);
          }
          b.vy += PM_GRAVITY * sdt;
          b.vx *= 0.996;
          b.vy *= 0.997;
          b.x += b.vx * sdt;
          b.y += b.vy * sdt;

          // Left / Right walls
          if (b.x - b.r < PM_LEFT) {
            b.x = PM_LEFT + b.r;
            b.vx = Math.abs(b.vx) * 0.24;
          } else if (b.x + b.r > PM_RIGHT) {
            b.x = PM_RIGHT - b.r;
            b.vx = -Math.abs(b.vx) * 0.24;
          }
          // Floor
          if (b.y + b.r > PM_BOTTOM) {
            b.y = PM_BOTTOM - b.r;
            if (Math.abs(b.vy) < 28) b.vy = 0;
            else b.vy = -Math.abs(b.vy) * 0.18;
            b.vx *= 0.90;
          }
        }

        // 2. Circle-circle collisions & same-tier chain merges
        const toSpawn = [];
        for (let i = 0; i < bodies.length; i += 1) {
          const a = bodies[i];
          if (a.dead) continue;
          for (let j = i + 1; j < bodies.length; j += 1) {
            const b = bodies[j];
            if (b.dead) continue;
            const dx = b.x - a.x;
            const dy = b.y - a.y;
            const distSq = dx * dx + dy * dy;
            const minDist = a.r + b.r;
            if (distSq >= minDist * minDist) continue;

            // Same-tier merge!
            if (a.tier >= 0 && a.tier === b.tier) {
              a.dead = true;
              b.dead = true;
              const mx = (a.x + b.x) * 0.5;
              const my = (a.y + b.y) * 0.5;
              const mvx = (a.vx + b.vx) * 0.3;
              const mvy = Math.min(-35, (a.vy + b.vy) * 0.3);

              let gain = 0;
              let resultTier = a.tier;
              if (a.tier >= 9) {
                // Twin Supernovas implode!
                gain = 2500;
                resultTier = 9;
                pmSpawnParticles(mx, my, "#fef08a", 34, 260);
                pmSpawnRing(mx, my, 128, "#fef08a");
                pmSpawnPopup(mx, my - 12, "✦ 双超新星湮灭 +2500", "#fef08a");
                audio.playMergeChime(9);
                if (pmState.dropSession && g?.mode === "duel") {
                  pmState.dropSession.sentMeteors = Math.min(3, pmState.dropSession.sentMeteors + 2);
                }
              } else {
                const nextTier = a.tier + 1;
                resultTier = nextTier;
                const nextMeta = pmTierMeta(g, nextTier);
                const nextR = pmPhysRadius(nextTier);
                gain = Number(nextMeta.score || 10);
                toSpawn.push({
                  uid: pmState.bodyUid++,
                  tier: nextTier,
                  x: clamp(mx, PM_LEFT + nextR, PM_RIGHT - nextR),
                  y: clamp(my, PM_TOP + nextR, PM_BOTTOM - nextR),
                  vx: mvx,
                  vy: mvy,
                  r: nextR,
                  age: 0.45,
                  popScale: 1.32,
                  ttl: 0,
                  dead: false,
                });
                pmSpawnParticles(mx, my, nextMeta.glow || nextMeta.color, 14 + nextTier * 2, 130 + nextTier * 14);
                pmSpawnRing(mx, my, nextR * 1.9, nextMeta.glow || nextMeta.color);
                const attackTag = nextTier >= 4 && g?.mode === "duel" ? " ❄攻击!" : "";
                pmSpawnPopup(mx, my - nextR * 0.4, `${nextMeta.name} +${gain}${attackTag}`, nextMeta.glow || "#f7dfa6");
                audio.playMergeChime(nextTier);
                if (pmState.dropSession && nextTier >= 4 && g?.mode === "duel") {
                  pmState.dropSession.sentMeteors = Math.min(3, pmState.dropSession.sentMeteors + 1);
                }
              }

              // Shatter adjacent frost meteors
              const shatterR = pmPhysRadius(resultTier) + PM_FROST_R + 36;
              for (let k = 0; k < bodies.length; k += 1) {
                const fk = bodies[k];
                if (!fk.dead && fk.tier < 0) {
                  const fdx = fk.x - mx;
                  const fdy = fk.y - my;
                  if (fdx * fdx + fdy * fdy <= shatterR * shatterR) {
                    fk.dead = true;
                    pmSpawnParticles(fk.x, fk.y, "#e0f2fe", 14, 150);
                    pmSpawnPopup(fk.x, fk.y, "❄ 碎裂!", "#bae6fd");
                  }
                }
              }

              if (pmState.dropSession) {
                pmState.dropSession.merges += 1;
                pmState.dropSession.scoreGain += gain;
                pmState.dropSession.maxTier = Math.max(pmState.dropSession.maxTier, resultTier);
                pmState.dropSession.quietTime = 0;
              }
              break;
            }

            // Elastic/inelastic circle separation
            const dist = Math.sqrt(distSq) || 0.001;
            const nx = dx / dist;
            const ny = dy / dist;
            const overlap = minDist - dist;
            const ma = a.r * a.r;
            const mb = b.r * b.r;
            const invSum = 1 / (ma + mb);
            const corrA = overlap * (mb * invSum);
            const corrB = overlap * (ma * invSum);
            a.x -= nx * corrA;
            a.y -= ny * corrA;
            b.x += nx * corrB;
            b.y += ny * corrB;

            const rvx = b.vx - a.vx;
            const rvy = b.vy - a.vy;
            const velAlongNormal = rvx * nx + rvy * ny;
            if (velAlongNormal < 0) {
              const restitution = 0.16;
              const jImp = (-(1 + restitution) * velAlongNormal) / (1 / ma + 1 / mb);
              a.vx -= (jImp / ma) * nx;
              a.vy -= (jImp / ma) * ny;
              b.vx += (jImp / mb) * nx;
              b.vy += (jImp / mb) * ny;
              // Gentle tangential friction to stop jitter
              const tx = -ny;
              const ty = nx;
              const vt = rvx * tx + rvy * ty;
              const fr = vt * 0.08;
              a.vx += fr * tx * (mb * invSum);
              a.vy += fr * ty * (mb * invSum);
              b.vx -= fr * tx * (ma * invSum);
              b.vy -= fr * ty * (ma * invSum);
            }
          }
        }

        if (toSpawn.length > 0 || bodies.some((b) => b.dead)) {
          for (let i = bodies.length - 1; i >= 0; i -= 1) {
            if (bodies[i].dead) bodies.splice(i, 1);
          }
          toSpawn.forEach((nb) => bodies.push(nb));
        }
      }

      // 3. Update visual FX particles, rings, popups
      for (let i = pmState.particles.length - 1; i >= 0; i -= 1) {
        const p = pmState.particles[i];
        p.life -= dt;
        if (p.life <= 0) {
          pmState.particles.splice(i, 1);
          continue;
        }
        p.vy += 260 * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
      }
      for (let i = pmState.rings.length - 1; i >= 0; i -= 1) {
        const ring = pmState.rings[i];
        ring.life -= dt;
        if (ring.life <= 0) {
          pmState.rings.splice(i, 1);
          continue;
        }
        const prog = 1 - ring.life / ring.maxLife;
        ring.r = 10 + ring.maxR * prog;
      }
      for (let i = pmState.popups.length - 1; i >= 0; i -= 1) {
        const pop = pmState.popups[i];
        pop.life -= dt;
        if (pop.life <= 0) {
          pmState.popups.splice(i, 1);
          continue;
        }
        pop.y -= 36 * dt;
      }

      // 4. Settle detection & atomic sync_drop to server
      const ds = pmState.dropSession;
      if (ds && !ds.synced) {
        ds.elapsed += dt;
        let maxSpeed = 0;
        for (let i = 0; i < bodies.length; i += 1) {
          const spd = Math.hypot(bodies[i].vx, bodies[i].vy);
          if (spd > maxSpeed) maxSpeed = spd;
        }
        if (maxSpeed < 75) ds.quietTime += dt;
        else ds.quietTime = 0;

        if ((ds.elapsed >= 0.56 && ds.quietTime >= 0.14) || ds.elapsed >= 1.18) {
          ds.synced = true;
          let overflow = false;
          for (let i = 0; i < bodies.length; i += 1) {
            const b = bodies[i];
            if (b.age > 0.72 && (b.y - b.r) < PM_DANGER_Y) {
              overflow = true;
              break;
            }
          }
          const planetsPayload = bodies.slice(0, 48).map((b) => ({
            tier: b.tier,
            x: Number(clamp((b.x - PM_LEFT) / PM_CHAMBER_W, 0, 1).toFixed(4)),
            y: Number(clamp((b.y - PM_TOP) / PM_CHAMBER_H, 0, 1).toFixed(4)),
            is_frost: b.tier < 0,
          }));

          const syncPayload = {
            action: "sync_drop",
            x: ds.dropXNorm,
            score_gain: Math.max(0, Math.round(ds.scoreGain)),
            max_tier: ds.maxTier,
            merges: ds.merges,
            sent_meteors: ds.sentMeteors,
            overflow,
            planets: planetsPayload,
          };
          pmState.dropSession = null;
          sendV15Action(syncPayload, "同步星体投放失败").finally(() => {
            renderKeys.planet_merge = "";
            renderPlanetMerge();
          });
        }
      }
    }

    function drawPlanetOrb(ctx, x, y, r, tier, g, nowSec, opts = {}) {
      ctx.save();
      ctx.translate(x, y);
      const scale = opts.scale || 1;
      if (scale !== 1) ctx.scale(scale, scale);

      if (tier < 0) {
        // Crystalline Frost Meteor
        ctx.beginPath();
        for (let i = 0; i < 6; i += 1) {
          const ang = (Math.PI / 3) * i - Math.PI / 6;
          const rad = i % 2 === 0 ? r : r * 0.84;
          const px = Math.cos(ang) * rad;
          const py = Math.sin(ang) * rad;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.closePath();
        const grad = ctx.createRadialGradient(-r * 0.28, -r * 0.28, r * 0.1, 0, 0, r);
        grad.addColorStop(0, "#e0f2fe");
        grad.addColorStop(0.55, "#38bdf8");
        grad.addColorStop(1, "#0c4a6e");
        ctx.fillStyle = grad;
        ctx.fill();
        ctx.strokeStyle = "#bae6fd";
        ctx.lineWidth = 1.6;
        ctx.stroke();

        ctx.fillStyle = "#082f49";
        ctx.font = `800 ${Math.max(10, Math.round(r * 0.56))}px sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(opts.ttl ? `❄${opts.ttl}` : "❄", 0, 1);
        ctx.restore();
        return;
      }

      const meta = pmTierMeta(g, tier);
      const baseColor = meta.color || "#94a3b8";
      const glowColor = meta.glow || "#f8fafc";

      // Back half of Saturn rings (tier 6)
      if (tier === 6) {
        ctx.save();
        ctx.rotate(-0.28);
        ctx.strokeStyle = "rgba(254, 240, 138, 0.52)";
        ctx.lineWidth = Math.max(3, r * 0.14);
        ctx.beginPath();
        ctx.ellipse(0, 0, r * 1.48, r * 0.34, 0, Math.PI, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // Supernova solar corona rays (tier 9)
      if (tier === 9) {
        ctx.save();
        ctx.rotate(nowSec * 0.55);
        for (let k = 0; k < 12; k += 1) {
          const ang = (Math.PI * 2 * k) / 12;
          ctx.beginPath();
          ctx.moveTo(Math.cos(ang) * (r * 0.92), Math.sin(ang) * (r * 0.92));
          ctx.lineTo(Math.cos(ang) * (r * 1.24), Math.sin(ang) * (r * 1.24));
          ctx.strokeStyle = "rgba(254, 249, 195, 0.72)";
          ctx.lineWidth = 2.4;
          ctx.stroke();
        }
        ctx.restore();
      }

      // Outer atmospheric glow
      if (tier >= 4) {
        ctx.beginPath();
        ctx.arc(0, 0, r + 4, 0, Math.PI * 2);
        ctx.fillStyle = tier === 9 ? "rgba(254, 240, 138, 0.24)" : "rgba(147, 197, 253, 0.14)";
        ctx.fill();
      }

      // 3D Spherical gradient
      const grad = ctx.createRadialGradient(-r * 0.34, -r * 0.34, r * 0.12, 0, 0, r);
      grad.addColorStop(0, glowColor);
      grad.addColorStop(0.55, baseColor);
      grad.addColorStop(1, "#0b1124");
      ctx.beginPath();
      ctx.arc(0, 0, r, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();

      // Subtle atmospheric band for mid-large planets
      if (tier >= 3 && tier <= 8) {
        ctx.save();
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.96, 0, Math.PI * 2);
        ctx.clip();
        ctx.fillStyle = "rgba(255, 255, 255, 0.12)";
        ctx.fillRect(-r, -r * 0.24, r * 2, r * 0.18);
        ctx.fillStyle = "rgba(0, 0, 0, 0.13)";
        ctx.fillRect(-r, r * 0.16, r * 2, r * 0.15);
        ctx.restore();
      }

      // Specular rim
      ctx.beginPath();
      ctx.arc(0, 0, r - 0.8, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(255, 255, 255, 0.28)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // Front half of Saturn rings
      if (tier === 6) {
        ctx.save();
        ctx.rotate(-0.28);
        ctx.strokeStyle = "rgba(254, 240, 138, 0.85)";
        ctx.lineWidth = Math.max(3, r * 0.14);
        ctx.beginPath();
        ctx.ellipse(0, 0, r * 1.48, r * 0.34, 0, 0, Math.PI);
        ctx.stroke();
        ctx.restore();
      }

      // Crisp short label inside larger planets
      if (!opts.mini && r >= 22) {
        ctx.fillStyle = tier === 2 || tier === 6 || tier === 9 ? "#1e1608" : "#f8fafc";
        ctx.font = `800 ${clamp(Math.round(r * 0.36), 10, 18)}px Georgia, serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(meta.name.slice(0, 2), 0, 1);
      }
      ctx.restore();
    }

    function drawPlanetMergeCanvas() {
      const refs = mountedRefs?.pm;
      if (!refs?.canvas) return;
      const room = host.getRoom();
      const g = room?.game;
      const ctx = prepCanvas(refs.canvas, PM_W, PM_H);
      if (!ctx) return;

      const nowSec = performance.now() / 1000;

      // Deep space observatory background
      const bgGrad = ctx.createLinearGradient(0, 0, 0, PM_H);
      bgGrad.addColorStop(0, "#090f24");
      bgGrad.addColorStop(0.5, "#060a18");
      bgGrad.addColorStop(1, "#040711");
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, PM_W, PM_H);

      // Twinkling stars inside chamber
      pmState.stars.forEach((st) => {
        const alpha = 0.22 + 0.32 * Math.sin(nowSec * 1.6 + st.phase);
        ctx.fillStyle = `rgba(247, 223, 166, ${alpha.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // Containment chamber walls (champagne brass)
      ctx.strokeStyle = "rgba(212, 174, 100, 0.56)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(PM_LEFT, PM_TOP - 8);
      ctx.lineTo(PM_LEFT, PM_BOTTOM);
      ctx.lineTo(PM_RIGHT, PM_BOTTOM);
      ctx.lineTo(PM_RIGHT, PM_TOP - 8);
      ctx.stroke();

      // Check danger proximity
      let nearDanger = false;
      for (let i = 0; i < pmState.bodies.length; i += 1) {
        const b = pmState.bodies[i];
        if (b.age > 0.7 && (b.y - b.r) < PM_DANGER_Y + 38) {
          nearDanger = true;
          break;
        }
      }

      // Danger horizon line
      ctx.save();
      ctx.setLineDash([7, 6]);
      const dangerPulse = nearDanger ? (0.55 + 0.4 * Math.sin(nowSec * 7)) : 0.34;
      ctx.strokeStyle = nearDanger
        ? `rgba(239, 68, 68, ${dangerPulse.toFixed(2)})`
        : "rgba(207, 169, 98, 0.35)";
      ctx.lineWidth = nearDanger ? 2 : 1.2;
      ctx.beginPath();
      ctx.moveTo(PM_LEFT + 2, PM_DANGER_Y);
      ctx.lineTo(PM_RIGHT - 2, PM_DANGER_Y);
      ctx.stroke();
      ctx.restore();

      ctx.fillStyle = nearDanger ? "#f87171" : "rgba(207, 169, 98, 0.55)";
      ctx.font = "700 10px sans-serif";
      ctx.textAlign = "right";
      ctx.fillText(nearDanger ? "⚠ 临界线" : "星穹上限", PM_RIGHT - 6, PM_DANGER_Y - 5);

      // Aiming rail & preview planet when ready to drop
      const canAim = Boolean(
        room?.is_player && room.status === "active" && g && !g.finished
        && g.turn === "human" && !pmState.dropSession && !busy
      );
      if (canAim) {
        const nextTier = Number(g.human_next_tier ?? 0);
        const nr = pmPhysRadius(nextTier);
        const ax = clamp(pmState.aimX, PM_LEFT + nr + 2, PM_RIGHT - nr - 2);

        // Vertical guide laser
        ctx.save();
        ctx.setLineDash([4, 5]);
        ctx.strokeStyle = "rgba(247, 223, 166, 0.44)";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(ax, PM_DROP_Y + nr);
        ctx.lineTo(ax, PM_BOTTOM - 2);
        ctx.stroke();
        ctx.restore();

        // Hanging preview orb
        drawPlanetOrb(ctx, ax, PM_DROP_Y, nr, nextTier, g, nowSec, { scale: 1 });
      }

      // Draw all live rigid-body planets
      for (let i = 0; i < pmState.bodies.length; i += 1) {
        const b = pmState.bodies[i];
        drawPlanetOrb(ctx, b.x, b.y, b.r, b.tier, g, nowSec, {
          scale: b.popScale,
          ttl: b.ttl,
        });
      }

      // Shockwave rings
      for (let i = 0; i < pmState.rings.length; i += 1) {
        const ring = pmState.rings[i];
        const a = clamp(ring.life / ring.maxLife, 0, 1);
        ctx.save();
        ctx.globalAlpha = a * 0.78;
        ctx.strokeStyle = ring.color;
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        ctx.arc(ring.x, ring.y, ring.r, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // Starburst particles
      for (let i = 0; i < pmState.particles.length; i += 1) {
        const p = pmState.particles[i];
        ctx.save();
        ctx.globalAlpha = clamp(p.life / p.maxLife, 0, 1);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // Score popups
      for (let i = 0; i < pmState.popups.length; i += 1) {
        const pop = pmState.popups[i];
        ctx.save();
        ctx.globalAlpha = clamp(pop.life / pop.maxLife, 0, 1);
        ctx.font = "800 13px Georgia, serif";
        ctx.textAlign = "center";
        ctx.fillStyle = pop.color;
        ctx.fillText(pop.text, clamp(pop.x, 60, PM_W - 60), pop.y);
        ctx.restore();
      }
    }

    function drawPlanetMergeMiniBot(g) {
      const refs = mountedRefs?.pm;
      if (!refs?.miniCanvas || !g) return;
      const mw = 150;
      const mh = 186;
      const ctx = prepCanvas(refs.miniCanvas, mw, mh);
      if (!ctx) return;

      ctx.fillStyle = "#060b19";
      ctx.fillRect(0, 0, mw, mh);

      ctx.strokeStyle = "rgba(207, 169, 98, 0.42)";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(6, 18, mw - 12, mh - 24);

      const botPlanets = Array.isArray(g.bot_planets) ? g.bot_planets : [];
      const innerW = mw - 16;
      const innerH = mh - 30;
      const nowSec = performance.now() / 1000;
      botPlanets.forEach((p) => {
        const tier = Number(p.tier ?? 0);
        const r = tier < 0 ? 7 : clamp(6 + tier * 2.1, 6, 22);
        const px = clamp(8 + Number(p.x ?? 0.5) * innerW, 8 + r, mw - 8 - r);
        const py = clamp(20 + Number(p.y ?? 0.8) * innerH, 20 + r, mh - 8 - r);
        drawPlanetOrb(ctx, px, py, r, tier, g, nowSec, { mini: true });
      });

      if (!botPlanets.length) {
        ctx.fillStyle = "rgba(188, 195, 216, 0.45)";
        ctx.font = "600 11px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("等待对手投放…", mw / 2, mh / 2);
      }
    }

    function pmEnsureLoop() {
      if (pmState.rafId) return;
      pmState.lastTs = performance.now();
      const tick = (now) => {
        pmState.rafId = 0;
        const room = host.getRoom();
        if (!room || room.game_type !== "planet_merge" || activeMountedGame !== "planet_merge") {
          return;
        }
        const g = room.game;
        if (!g) return;
        const dt = Math.min(0.025, Math.max(0.001, (now - pmState.lastTs) / 1000));
        pmState.lastTs = now;

        if (room.status === "active" && !g.finished) {
          pmStepPhysics(dt, g);
        }
        drawPlanetMergeCanvas();

        const hasFx = pmState.particles.length > 0 || pmState.popups.length > 0 || pmState.rings.length > 0;
        if ((room.status === "active" && !g.finished) || hasFx) {
          pmState.rafId = window.requestAnimationFrame(tick);
        }
      };
      pmState.rafId = window.requestAnimationFrame(tick);
    }

    function mountPlanetMergeBody(refs) {
      const statusBar = el("div", "v15c-status-bar");
      const statusText = el("span", "v15c-status-text");
      const resignBtn = makeResignButton("planet_merge");
      statusBar.append(statusText, resignBtn);

      const meteorAlert = el("div", "v15c-pm-alert");
      meteorAlert.hidden = true;

      const arena = el("div", "v15c-pm-arena");
      const canvasCol = el("div", "v15c-pm-canvas-col");
      const canvasWrap = el("div", "v15c-pm-canvas-wrap");
      const canvas = el("canvas", "v15c-pm-canvas");
      canvas.id = "v15cPlanetCanvas";
      canvasWrap.appendChild(canvas);

      const controls = el("div", "v15c-pm-controls");
      const dropBtn = el("button", "v15c-btn is-primary", "✦ 快速投放");
      dropBtn.type = "button";
      const swapBtn = el("button", "v15c-btn is-gold", "⇄ 切换暂存球");
      swapBtn.type = "button";
      const finishSoloBtn = el("button", "v15c-btn is-sm", "结算本局");
      finishSoloBtn.type = "button";
      finishSoloBtn.hidden = true;
      controls.append(dropBtn, swapBtn, finishSoloBtn);
      canvasCol.append(canvasWrap, controls);

      const side = el("div", "v15c-pm-side");

      const scorePanel = el("div", "v15c-pm-panel");
      scorePanel.appendChild(el("div", "v15c-pm-panel-title", "星穹观测仪"));
      const scoreGrid = el("div", "v15c-pm-score-grid");
      scorePanel.appendChild(scoreGrid);

      const queuePanel = el("div", "v15c-pm-panel");
      queuePanel.appendChild(el("div", "v15c-pm-panel-title", "投放星体队列"));
      const queueRow = el("div", "v15c-pm-queue-row");
      queuePanel.appendChild(queueRow);

      const botPanel = el("div", "v15c-pm-panel");
      const botTitle = el("div", "v15c-pm-panel-title", "对手星域实时投影");
      const miniWrap = el("div", "v15c-pm-mini-wrap");
      const miniCanvas = el("canvas", "v15c-pm-mini-canvas");
      const botMeta = el("div", "v15c-subtitle");
      miniWrap.append(miniCanvas, botMeta);
      botPanel.append(botTitle, miniWrap);

      side.append(scorePanel, queuePanel, botPanel);
      arena.append(canvasCol, side);

      const evoBar = el("div", "v15c-pm-evo-bar");

      refs.activeWrap.append(statusBar, meteorAlert, arena, evoBar);
      refs.pm = {
        statusBar,
        statusText,
        resignBtn,
        meteorAlert,
        arena,
        canvas,
        dropBtn,
        swapBtn,
        finishSoloBtn,
        scoreGrid,
        queueRow,
        botPanel,
        botTitle,
        miniCanvas,
        botMeta,
        evoBar,
      };

      dropBtn.addEventListener("click", () => pmTriggerDrop(pmState.aimX));
      swapBtn.addEventListener("click", () => {
        if (busy || pmState.dropSession) return;
        sendV15Action({ action: "swap_hold" }, "切换暂存球失败");
      });
      finishSoloBtn.addEventListener("click", () => {
        const g = host.getRoom()?.game;
        if (busy || pmState.dropSession || !g || g.finished) return;
        sendV15Action({
          action: "finish",
          score: g.human_score,
          max_tier: g.human_max_tier,
          reason: "主动结束并结算单人星穹演化。",
        }, "结束单人挑战失败");
      });

      const updateAimFromEvent = (ev) => {
        const pt = canvasPoint(canvas, ev, PM_W, PM_H);
        if (!pt) return null;
        pmState.aimX = clamp(pt.x, PM_LEFT + 16, PM_RIGHT - 16);
        drawPlanetMergeCanvas();
        return pmState.aimX;
      };

      canvas.addEventListener("pointerdown", (ev) => {
        if (ev.button !== undefined && ev.button !== 0) return;
        pmState.dragging = true;
        try { canvas.setPointerCapture(ev.pointerId); } catch (_err) {}
        updateAimFromEvent(ev);
      });

      canvas.addEventListener("pointermove", (ev) => {
        if (pmState.dragging || ev.pointerType === "mouse") {
          updateAimFromEvent(ev);
        }
      });

      canvas.addEventListener("pointerup", (ev) => {
        if (!pmState.dragging) return;
        pmState.dragging = false;
        const x = updateAimFromEvent(ev);
        pmTriggerDrop(x ?? pmState.aimX);
      });

      canvas.addEventListener("pointercancel", () => {
        pmState.dragging = false;
      });
    }

    function renderPlanetMerge() {
      const room = host.getRoom();
      if (!room || room.game_type !== "planet_merge") return;
      const refs = ensureShell(
        "planet_merge",
        "行星大合成 · Starlight Planet Merge",
        "60fps 星体引力碰撞合成 · 合成蓝星（4阶）以上投掷冰霜陨石压制对手",
        mountPlanetMergeBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const sig = `${room.id}:${room.status}:${g?.seq || 0}:${g?.seed || 0}:${setupOpts.planet_merge.mode}:${resignConfirm.planet_merge ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;
      if (renderKeys.planet_merge === sig) {
        if (!isSetup && !g.finished) pmEnsureLoop();
        return;
      }
      renderKeys.planet_merge = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        pmResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "星穹街机物理", cls: "is-gold" },
          { text: setupOpts.planet_merge.mode === "duel" ? "1v1 干扰对战" : "单人无尽演化", cls: "is-info" },
        ]);

        refs.setupWrap.replaceChildren();
        const hero = el("div", "v15c-setup-hero");
        hero.append(
          el("h3", "", "✦ 星穹引力容器已就绪"),
          el("p", "", "在 60fps 真实物理容器内瞄准并投放星体，相同星体相撞即可跃迁进化（微陨石 → 冰慧星 → … → 超新星）！")
        );

        const modeGrp = el("div", "v15c-opt-group");
        modeGrp.appendChild(el("div", "v15c-opt-label", "选择模式"));
        const pills = el("div", "v15c-opt-pills");
        [
          ["duel", "⚔ 1v1 干扰对决（36次投放 · 高阶合成发冰霜陨石）"],
          ["solo", "🌌 单人演化挑战（冲击土星或 1500 分通关）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v15c-btn is-sm${setupOpts.planet_merge.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.planet_merge.mode = val;
            renderKeys.planet_merge = "";
            renderPlanetMerge();
          });
          pills.appendChild(btn);
        });
        modeGrp.appendChild(pills);

        const rules = el(
          "div",
          "v15c-setup-rules",
          "操作提示：在星穹画布上拖动瞄准、松手投放（也可用 ←/→ 方向键 + 空格投放）。可随时点击「切换暂存球」微调节奏；合成 4 阶「蓝星」及以上将向对手投掷冰霜陨石！"
        );

        refs.setupWrap.append(hero, modeGrp, rules, buildSetupFooter(room, "planet_merge", "启动星穹容器"));
        return;
      }

      // Active or Finished
      const rk = `${room.id}:${g.seed}`;
      if (pmState.roomKey !== rk) {
        pmResetLocal();
        pmState.roomKey = rk;
        if (Array.isArray(g.human_planets) && g.human_planets.length > 0) {
          pmHydrateFromServer(g);
        }
      } else if (pmState.bodies.length === 0 && Array.isArray(g.human_planets) && g.human_planets.length > 0) {
        pmHydrateFromServer(g);
      }

      const isDuel = g.mode === "duel";
      const p = refs.pm;
      p.arena.classList.toggle("is-solo", !isDuel);
      p.botPanel.hidden = !isDuel;
      p.finishSoloBtn.hidden = isDuel || g.finished || !room.is_player;

      const dropsLeft = Math.max(0, Number(g.max_drops || 36) - Number(g.drops_used || 0));
      setPills(refs.pillsEl, [
        { text: isDuel ? "1v1 干扰对决" : "单人演化", cls: "is-info" },
        { text: `你的得分 ${g.human_score}`, cls: "is-gold" },
        isDuel ? { text: `${getBotName()} ${g.bot_score}`, cls: "is-violet" } : null,
        isDuel ? { text: `余 ${dropsLeft} 投`, cls: dropsLeft <= 5 ? "is-danger" : "" } : { text: `已投 ${g.drops_used} 次` },
      ]);

      p.statusText.textContent = g.status_text || "点击或拖动星穹画布投放星体";
      p.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      p.resignBtn.hidden = g.finished || !room.is_player;
      p.resignBtn.textContent = resignConfirm.planet_merge ? "确认认输？" : "认输";

      const pendingH = Number(g.pending_meteors_for_human || 0);
      if (pendingH > 0 && !g.finished) {
        p.meteorAlert.hidden = false;
        p.meteorAlert.textContent = `❄ 冰霜陨石警报：对手发来 ${pendingH} 颗冰霜陨石，将在你本次投放时降落！邻近合成可震碎冰霜。`;
      } else {
        p.meteorAlert.hidden = true;
      }

      const canAct = Boolean(room.is_player && room.status === "active" && !g.finished && g.turn === "human" && !busy && !pmState.dropSession);
      p.dropBtn.disabled = !canAct;
      p.swapBtn.disabled = !canAct;
      p.finishSoloBtn.disabled = !canAct;

      // Score stats grid
      p.scoreGrid.replaceChildren();
      const hBest = pmTierMeta(g, g.human_max_tier || 0).name;
      const stats = [
        ["我的得分", String(g.human_score ?? 0), true],
        ["最高星体", hBest, false],
        ["累计合成", `${g.human_merges ?? 0} 次`, false],
        [isDuel ? "剩余投放" : "已投放", isDuel ? `${dropsLeft}/${g.max_drops}` : `${g.drops_used}`, false],
      ];
      stats.forEach(([lbl, val, gold]) => {
        const box = el("div", "v15c-pm-stat");
        box.append(
          el("span", "v15c-pm-stat-lbl", lbl),
          el("span", `v15c-pm-stat-val${gold ? " is-gold" : ""}`, val)
        );
        p.scoreGrid.appendChild(box);
      });

      // Next & Hold orb cards
      p.queueRow.replaceChildren();
      [
        ["当前投放", g.human_next_tier ?? 0, true],
        ["暂存星体", g.human_hold_tier ?? 0, false],
      ].forEach(([tag, tier, isNext]) => {
        const meta = pmTierMeta(g, tier);
        const card = el("div", `v15c-pm-orb-card${isNext ? " is-next" : ""}`);
        const dot = el("div", "v15c-pm-orb-dot");
        dot.dataset.tier = String(clamp(Number(tier) || 0, 0, 9));
        card.append(
          el("span", "v15c-pm-orb-tag", tag),
          dot,
          el("span", "v15c-pm-orb-name", meta.name)
        );
        p.queueRow.appendChild(card);
      });

      // Opponent mini panel
      if (isDuel) {
        const bBest = pmTierMeta(g, g.bot_max_tier || 0).name;
        p.botTitle.textContent = `${getBotName()} · ${g.bot_score} 分`;
        const pendingB = Number(g.pending_meteors_for_bot || 0);
        p.botMeta.textContent = `最高 ${bBest} · 合成 ${g.bot_merges ?? 0} 次${pendingB > 0 ? ` · 待受陨石 ×${pendingB}` : ""}`;
        drawPlanetMergeMiniBot(g);
      }

      // Visual Tier Evolution Bar (0..9)
      p.evoBar.replaceChildren();
      const tiers = Array.isArray(g.tiers_meta) && g.tiers_meta.length ? g.tiers_meta : PM_DEFAULT_TIERS;
      const bestTier = Number(g.human_max_tier || 0);
      tiers.forEach((tm) => {
        const tIdx = Number(tm.tier);
        const cls = tIdx === bestTier ? "v15c-pm-evo-item is-best" : (tIdx <= bestTier ? "v15c-pm-evo-item is-reached" : "v15c-pm-evo-item");
        const item = el("span", cls);
        const dot = el("span", "v15c-pm-evo-dot");
        dot.dataset.tier = String(clamp(tIdx, 0, 9));
        item.append(dot, el("span", "", `${tm.name}`));
        p.evoBar.appendChild(item);
      });

      drawPlanetMergeCanvas();
      if (!g.finished) pmEnsureLoop();

      renderFinishBar(refs, room, g);
      renderEventsList(refs.historyList, g.events, "等待首次星体投放…");
    }

    /* ========================================================================
       GAME 2: WORD CONNECTIONS (星穹连词)
       ======================================================================== */

    function wcResetLocal() {
      window.clearTimeout(wcState.shakeTimer);
      wcState.shakeTimer = 0;
      wcState.roomKey = "";
      wcState.selected = [];
      wcState.shakeWords.clear();
      wcState.shakeKind = "";
      wcState.lastFxSeq = 0;
    }

    function mountWordConnectionsBody(refs) {
      const statusBar = el("div", "v15c-status-bar");
      const statusText = el("span", "v15c-status-text");
      const resignBtn = makeResignButton("word_connections");
      statusBar.append(statusText, resignBtn);

      const topStrip = el("div", "v15c-wc-top-strip");
      const themeEl = el("div", "v15c-wc-theme");
      const mistakesEl = el("div", "v15c-wc-mistakes");
      topStrip.append(themeEl, mistakesEl);

      const botStrip = el("div", "v15c-wc-bot-strip");
      botStrip.hidden = true;

      const solvedStack = el("div", "v15c-wc-solved-stack");
      const hintsBox = el("div", "v15c-wc-hints-box");
      const grid = el("div", "v15c-wc-grid");

      const footer = el("div", "v15c-wc-footer");
      const actionRow = el("div", "v15c-btn-row");
      const submitBtn = el("button", "v15c-btn is-primary", "提交分组 (0/4)");
      submitBtn.type = "button";
      const clearBtn = el("button", "v15c-btn is-sm", "取消全选");
      clearBtn.type = "button";
      const shuffleBtn = el("button", "v15c-btn is-sm", "打乱词语");
      shuffleBtn.type = "button";
      const hintBtn = el("button", "v15c-btn is-gold is-sm", "星穹提示");
      hintBtn.type = "button";
      actionRow.append(submitBtn, clearBtn, shuffleBtn, hintBtn);
      footer.appendChild(actionRow);

      refs.activeWrap.append(statusBar, topStrip, botStrip, solvedStack, hintsBox, grid, footer);
      refs.wc = {
        statusBar,
        statusText,
        resignBtn,
        themeEl,
        mistakesEl,
        botStrip,
        solvedStack,
        hintsBox,
        grid,
        submitBtn,
        clearBtn,
        shuffleBtn,
        hintBtn,
      };

      submitBtn.addEventListener("click", async () => {
        const g = host.getRoom()?.game;
        if (!g || g.finished || busy || wcState.selected.length !== 4) return;
        const chosen = [...wcState.selected];
        const prevSolvedByHuman = (g.solved_groups || []).filter((s) => s.solved_by !== "bot").length;
        const data = await sendV15Action({ action: "submit", words: chosen }, "提交分组失败");
        if (!data) return;
        const updated = host.getRoom()?.game;
        const nowSolvedByHuman = (updated?.solved_groups || []).filter((s) => s.solved_by !== "bot").length;
        const fx = updated?.last_fx || null;
        const isCorrect = Boolean(
          data.correct
          || data.result?.correct
          || nowSolvedByHuman > prevSolvedByHuman
          || (fx?.actor === "human" && (fx?.type === "solve" || fx?.type === "victory"))
        );
        const isOneAway = Boolean(
          data.one_away
          || data.result?.one_away
          || (fx?.actor === "human" && (fx?.one_away || fx?.type === "one_away"))
        );
        if (isCorrect) {
          wcState.selected = [];
          audio.playUiBlip("solve");
          flashStageBanner("✦ 星象归位！成功解出分组！", 2000);
        } else {
          wcState.shakeWords = new Set(chosen);
          wcState.shakeKind = isOneAway ? "one-away" : "miss";
          window.clearTimeout(wcState.shakeTimer);
          wcState.shakeTimer = window.setTimeout(() => {
            wcState.shakeWords.clear();
            wcState.shakeKind = "";
            renderKeys.word_connections = "";
            renderWordConnections();
          }, 700);
          if (isOneAway) {
            audio.playUiBlip("one_away");
            flashStageBanner("✦ 差一个就对了！其中 3 个词属于同一组！", 2600);
          } else {
            audio.playUiBlip("error");
            wcState.selected = [];
          }
        }
        renderKeys.word_connections = "";
        renderWordConnections();
      });

      clearBtn.addEventListener("click", () => {
        if (!wcState.selected.length) return;
        wcState.selected = [];
        renderKeys.word_connections = "";
        renderWordConnections();
      });

      shuffleBtn.addEventListener("click", () => {
        if (busy) return;
        sendV15Action({ action: "shuffle" }, "打乱顺序失败");
      });

      hintBtn.addEventListener("click", () => {
        if (busy) return;
        sendV15Action({ action: "hint" }, "获取提示失败");
      });
    }

    function createWordGroupBanner(grp, opts = {}) {
      const tier = clamp(Number(grp.tier ?? 0), 0, 3);
      const card = el("div", `v15c-wc-group-banner is-t${tier}${opts.isSolution ? " is-solution" : ""}`);
      const head = el("div", "v15c-wc-group-head");
      const tierLbl = grp.tier_label || ["金", "翠", "蓝", "紫"][tier];
      head.appendChild(el("span", "v15c-wc-group-title", `【${tierLbl}】${grp.title}`));
      const badgeTxt = opts.isSolution
        ? "答案揭晓"
        : (grp.solved_by === "bot" ? `${getBotName()}解出` : "已解出");
      head.appendChild(el("span", "v15c-wc-group-meta", badgeTxt));
      const wordsTxt = Array.isArray(grp.words) ? grp.words.join(" · ") : "";
      card.append(head, el("div", "v15c-wc-group-words", wordsTxt));
      if (grp.hint) {
        card.appendChild(el("div", "v15c-wc-group-hint", grp.hint));
      }
      return card;
    }

    function renderWordConnections() {
      const room = host.getRoom();
      if (!room || room.game_type !== "word_connections") return;
      const refs = ensureShell(
        "word_connections",
        "星穹连词 · Starlight Connections",
        "将 16 个星穹词汇划分为 4 组隐藏关联 · 金/翠/蓝/紫四阶推理",
        mountWordConnectionsBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const sig = `${room.id}:${room.status}:${g?.seq || 0}:${wcState.selected.join("|")}:${wcState.shakeKind}:${wcState.shakeWords.size}:${setupOpts.word_connections.mode}:${resignConfirm.word_connections ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;
      if (renderKeys.word_connections === sig) return;
      renderKeys.word_connections = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        wcResetLocal();
        refs.finishBar.hidden = true;
        const modeMap = { duel: "1v1 竞速对决", solo: "单人挑战", coop: "双人协作" };
        setPills(refs.pillsEl, [
          { text: "32 组精选词库", cls: "is-gold" },
          { text: modeMap[setupOpts.word_connections.mode] || "1v1 竞速", cls: "is-info" },
        ]);

        refs.setupWrap.replaceChildren();
        const hero = el("div", "v15c-setup-hero");
        hero.append(
          el("h3", "", "✦ 星穹连词推理席"),
          el("p", "", "从 4×4 词阵中敏锐洞察 4 组隐藏主题（每组 4 个词），共有 4 次容错与 2 次星穹提示机会！")
        );

        const modeGrp = el("div", "v15c-opt-group");
        modeGrp.appendChild(el("div", "v15c-opt-label", "选择模式"));
        const pills = el("div", "v15c-opt-pills");
        [
          ["duel", "⚔ 1v1 竞速（率先解出 4 组获胜）"],
          ["coop", "🤝 双人协作（与搭档共享词板与 4 次容错）"],
          ["solo", "✦ 单人挑战（静心全解 4 组）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v15c-btn is-sm${setupOpts.word_connections.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.word_connections.mode = val;
            renderKeys.word_connections = "";
            renderWordConnections();
          });
          pills.appendChild(btn);
        });
        modeGrp.appendChild(pills);

        const rules = el(
          "div",
          "v15c-setup-rules",
          "难度阶梯：金（简单）→ 翠（中等）→ 蓝（进阶）→ 紫（刁钻）。若提交的 4 个词中恰有 3 个同组，星盘将提示「差一个就对了！」"
        );
        refs.setupWrap.append(hero, modeGrp, rules, buildSetupFooter(room, "word_connections", "展开星穹词阵"));
        return;
      }

      const rk = `${room.id}:${g.puzzle_id}`;
      if (wcState.roomKey !== rk) {
        wcResetLocal();
        wcState.roomKey = rk;
      }

      // Prune stale selections
      const remaining = Array.isArray(g.remaining_words) ? g.remaining_words : [];
      const remSet = new Set(remaining);
      wcState.selected = wcState.selected.filter((w) => remSet.has(w));

      const w = refs.wc;
      const modeName = { duel: "1v1 竞速", solo: "单人", coop: "双人协作" }[g.mode] || g.mode;
      setPills(refs.pillsEl, [
        { text: modeName, cls: "is-info" },
        { text: `已解 ${(g.solved_groups || []).length}/4`, cls: "is-emerald" },
        { text: `得分 ${g.human_score ?? 0}`, cls: "is-gold" },
      ]);

      w.statusText.textContent = g.status_text || "请选择 4 个具有共同关联的词语";
      w.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      w.statusBar.classList.toggle("is-alert", g.last_fx?.type === "one_away");
      w.resignBtn.hidden = g.finished || !room.is_player;
      w.resignBtn.textContent = resignConfirm.word_connections ? "确认认输？" : "认输";

      w.themeEl.textContent = `✦ 星穹主题：${g.puzzle_theme || "未知星域"}`;

      // Live mistake orbs
      w.mistakesEl.replaceChildren();
      w.mistakesEl.appendChild(el("span", "", "剩余容错："));
      const maxM = Number(g.max_mistakes || 4);
      const leftM = Number(g.mistakes_left ?? maxM);
      for (let i = 0; i < maxM; i += 1) {
        w.mistakesEl.appendChild(el("span", `v15c-wc-orb${i >= leftM ? " is-lost" : ""}`, "✦"));
      }
      w.mistakesEl.appendChild(el("span", "", `${leftM}/${maxM}`));

      // Bot progress strip (duel & coop)
      if (g.mode === "duel" || g.mode === "coop") {
        w.botStrip.hidden = false;
        w.botStrip.replaceChildren();
        if (g.mode === "duel") {
          const leftTxt = el(
            "span",
            "",
            `${getBotName()} 进度：${g.bot_solved_count ?? 0}/4 组 · ${g.bot_score ?? 0} 分${g.bot_busted ? "（已耗尽容错停赛）" : ` · 余 ${g.bot_mistakes_left ?? 4} 容错`}`
          );
          const pips = el("div", "v15c-wc-bot-pips");
          const botSolved = Array.isArray(g.bot_solved_groups) ? g.bot_solved_groups : [];
          for (let i = 0; i < 4; i += 1) {
            const entry = botSolved[i];
            if (entry) {
              pips.appendChild(el("span", `v15c-wc-bot-pip is-t${entry.tier}`, entry.tier_label || "✓"));
            } else {
              pips.appendChild(el("span", "v15c-wc-bot-pip", "·"));
            }
          }
          w.botStrip.append(leftTxt, pips);
        } else {
          const coopMsg = g.last_fx?.type === "bot_one_away" && Array.isArray(g.last_fx.words)
            ? `🤝 ${getBotName()} 刚试过「${g.last_fx.words.join("、")}」差一词命中！`
            : `🤝 与 ${getBotName()} 共享词阵协力破译（搭档已贡献 ${g.bot_score ?? 0} 分）`;
          w.botStrip.appendChild(el("span", "", coopMsg));
        }
      } else {
        w.botStrip.hidden = true;
      }

      // Solved groups + revealed solutions when finished
      w.solvedStack.replaceChildren();
      const solved = Array.isArray(g.solved_groups) ? g.solved_groups : [];
      const solvedTierSet = new Set(solved.map((sg) => Number(sg.tier)));
      solved.forEach((sg) => {
        w.solvedStack.appendChild(createWordGroupBanner(sg));
      });
      if (g.finished && Array.isArray(g.solution_groups)) {
        g.solution_groups.forEach((sg) => {
          if (!solvedTierSet.has(Number(sg.tier))) {
            w.solvedStack.appendChild(createWordGroupBanner(sg, { isSolution: true }));
          }
        });
      }

      // Hints strip
      w.hintsBox.replaceChildren();
      const hints = Array.isArray(g.revealed_hints) ? g.revealed_hints : [];
      w.hintsBox.hidden = !hints.length;
      hints.forEach((h) => {
        const samples = Array.isArray(h.sample_words) ? h.sample_words.join("、") : "";
        w.hintsBox.appendChild(
          el("div", "v15c-wc-hint-card", `💡 提示【${h.tier_label}·${h.title}】：${h.hint}（参考词：${samples}）`)
        );
      });

      // 4x4 Word Tile Grid
      w.grid.replaceChildren();
      const canInteract = Boolean(room.is_player && room.status === "active" && !g.finished && !g.human_busted && g.turn === "human" && !busy);
      if (!g.finished && remaining.length > 0) {
        w.grid.hidden = false;
        remaining.forEach((word) => {
          const isSel = wcState.selected.includes(word);
          const isShake = wcState.shakeWords.has(word);
          const cls = [
            "v15c-wc-tile",
            isSel ? "is-selected" : "",
            isShake ? (wcState.shakeKind === "one-away" ? "is-one-away" : "is-shake") : "",
          ].filter(Boolean).join(" ");
          const tile = el("button", cls, word);
          tile.type = "button";
          tile.disabled = !canInteract;
          tile.setAttribute("aria-pressed", isSel ? "true" : "false");
          tile.addEventListener("click", () => {
            if (!canInteract) return;
            const idx = wcState.selected.indexOf(word);
            if (idx >= 0) {
              wcState.selected.splice(idx, 1);
            } else if (wcState.selected.length < 4) {
              wcState.selected.push(word);
              audio.playUiBlip("select");
            }
            renderKeys.word_connections = "";
            renderWordConnections();
          });
          w.grid.appendChild(tile);
        });
      } else {
        w.grid.hidden = true;
      }

      // Action Buttons
      w.submitBtn.textContent = `提交分组 (${wcState.selected.length}/4)`;
      w.submitBtn.disabled = !canInteract || wcState.selected.length !== 4;
      w.clearBtn.disabled = !canInteract || wcState.selected.length === 0;
      w.shuffleBtn.disabled = !canInteract || remaining.length <= 1;
      const hintsLeft = Number(g.hints_left ?? 0);
      w.hintBtn.textContent = `星穹提示 (${hintsLeft}/${g.max_hints ?? 2})`;
      w.hintBtn.disabled = !canInteract || hintsLeft <= 0;

      renderFinishBar(refs, room, g);
      renderEventsList(refs.historyList, g.events, "等待首次分组提交…");
    }

    /* ========================================================================
       GAME 3: STARLIGHT ECHO (星盘回响) — 8-Key Circular Brass Harp Astrolabe
       ======================================================================== */

    function echoClearTimers() {
      echoState.playTimers.forEach((id) => window.clearTimeout(id));
      echoState.playTimers = [];
      window.clearTimeout(echoState.litTimer);
      echoState.litTimer = 0;
      echoState.playing = false;
      echoState.playingStep = -1;
      echoState.litKey = -1;
    }

    function echoResetLocal() {
      echoClearTimers();
      echoState.roomKey = "";
      echoState.lastAutoKey = "";
      echoState.inputNotes = [];
      echoState.appendReady = false;
      echoState.lastMistakeStep = -1;
    }

    function echoFlashKey(noteIdx, durationMs = 300) {
      echoState.litKey = noteIdx;
      window.clearTimeout(echoState.litTimer);
      updateEchoAstrolabeVisuals();
      echoState.litTimer = window.setTimeout(() => {
        if (echoState.litKey === noteIdx) {
          echoState.litKey = -1;
          updateEchoAstrolabeVisuals();
        }
      }, durationMs);
    }

    function echoPlaySequenceLocally(seq, notesMeta) {
      echoClearTimers();
      if (!Array.isArray(seq) || !seq.length) return;
      echoState.playing = true;
      echoState.playingStep = 0;
      const stepMs = seq.length >= 8 ? 390 : 480;

      seq.forEach((noteIdx, stepIdx) => {
        const tid = window.setTimeout(() => {
          echoState.playingStep = stepIdx;
          const meta = notesMeta?.[noteIdx];
          if (meta) {
            audio.playHarpNote(Number(meta.freq), { duration: 0.62, gain: 0.23 });
          }
          echoFlashKey(noteIdx, Math.round(stepMs * 0.68));
          updateEchoAstrolabeVisuals();
        }, stepIdx * stepMs);
        echoState.playTimers.push(tid);
      });

      const endTid = window.setTimeout(() => {
        echoState.playing = false;
        echoState.playingStep = -1;
        echoState.litKey = -1;
        updateEchoAstrolabeVisuals();
      }, seq.length * stepMs + 140);
      echoState.playTimers.push(endTid);
      updateEchoAstrolabeVisuals();
    }

    function echoHandleKeyTap(noteIdx) {
      const room = host.getRoom();
      const g = room?.game;
      if (!room?.is_player || room.status !== "active" || !g || g.finished || g.turn !== "human" || busy) return;
      const notesMeta = Array.isArray(g.notes_meta) ? g.notes_meta : [];
      const meta = notesMeta[noteIdx];
      if (!meta) return;

      // Interrupt preview cleanly for instant responsive play
      if (echoState.playing) {
        echoClearTimers();
      }

      // 0ms Local Web Audio Harp Pluck & Visual Glow
      audio.playHarpNote(Number(meta.freq), { duration: 0.68, gain: 0.25 });
      echoFlashKey(noteIdx, 290);

      const targetSeq = Array.isArray(g.sequence) ? g.sequence : [];

      if (!echoState.appendReady) {
        const pos = echoState.inputNotes.length;
        const expected = targetSeq[pos];
        echoState.inputNotes.push(noteIdx);

        if (noteIdx !== expected) {
          echoState.lastMistakeStep = pos;
          audio.playUiBlip("error");
          const attempt = [...echoState.inputNotes];
          updateEchoAstrolabeVisuals();
          sendV15Action({ action: "play_sequence", notes: attempt }, "提交旋律失败").then((data) => {
            if (data) {
              echoState.inputNotes = [];
              echoState.appendReady = false;
              echoState.lastMistakeStep = -1;
              updateEchoAstrolabeVisuals();
            }
          });
          return;
        }

        if (echoState.inputNotes.length === targetSeq.length) {
          if (g.mode === "coop" && targetSeq.length >= Number(g.target_length || 10)) {
            const doneNotes = [...echoState.inputNotes];
            sendV15Action({ action: "play_sequence", notes: doneNotes }, "提交旋律失败").then((data) => {
              if (data) {
                echoState.inputNotes = [];
                updateEchoAstrolabeVisuals();
              }
            });
          } else {
            echoState.appendReady = true;
            flashStageBanner("✦ 旋律复现完成！请再点 1 颗星键谱写新音！", 2200);
          }
        }
        updateEchoAstrolabeVisuals();
        return;
      }

      // Append 1 new star note and atomically submit!
      const finalNotes = [...echoState.inputNotes, noteIdx];
      echoState.inputNotes = finalNotes;
      echoState.appendReady = false;
      updateEchoAstrolabeVisuals();
      sendV15Action({ action: "play_sequence", notes: finalNotes }, "提交旋律失败").then((data) => {
        if (data) {
          echoState.inputNotes = [];
          echoState.appendReady = false;
          updateEchoAstrolabeVisuals();
        }
      });
    }

    function updateEchoAstrolabeVisuals() {
      const refs = mountedRefs?.echo;
      const g = host.getRoom()?.game;
      if (!refs || !g) return;
      const notesMeta = Array.isArray(g.notes_meta) ? g.notes_meta : [];
      const seq = Array.isArray(g.sequence) ? g.sequence : [];

      refs.keyBtns.forEach((btn, idx) => {
        btn.classList.toggle("is-lit", echoState.litKey === idx);
      });

      // Central Astrolabe Core Readout
      if (echoState.litKey >= 0 && notesMeta[echoState.litKey]) {
        const m = notesMeta[echoState.litKey];
        refs.coreStar.textContent = m.label;
        refs.coreSub.textContent = `${m.pitch} · ${Math.round(m.freq)}Hz`;
        refs.coreEl.dataset.echoNote = String(echoState.litKey);
        refs.coreEl.dataset.echoState = "lit";
      } else if (echoState.playing) {
        refs.coreStar.textContent = "聆听星韵";
        refs.coreSub.textContent = `第 ${echoState.playingStep + 1} / ${seq.length} 音`;
        delete refs.coreEl.dataset.echoNote;
        refs.coreEl.dataset.echoState = "playing";
      } else if (g.finished) {
        refs.coreStar.textContent = g.winner === "human" ? "✦ 共鸣通关" : "乐章终结";
        refs.coreSub.textContent = `共 ${seq.length} 音`;
        delete refs.coreEl.dataset.echoNote;
        refs.coreEl.dataset.echoState = "idle";
      } else if (echoState.appendReady) {
        refs.coreStar.textContent = "+ 谱写新音";
        refs.coreSub.textContent = "轻触任意星键延续旋律";
        delete refs.coreEl.dataset.echoNote;
        refs.coreEl.dataset.echoState = "append";
      } else {
        refs.coreStar.textContent = `${echoState.inputNotes.length} / ${seq.length}`;
        refs.coreSub.textContent = "依次复现星穹旋律";
        delete refs.coreEl.dataset.echoNote;
        refs.coreEl.dataset.echoState = "idle";
      }

      // Progress beads
      refs.progressEl.replaceChildren();
      for (let i = 0; i < seq.length; i += 1) {
        let cls = "v15c-echo-step";
        let txt = String(i + 1);
        if (echoState.playing && echoState.playingStep === i) {
          cls += " is-playing";
          txt = "♪";
        } else if (echoState.lastMistakeStep === i && echoState.inputNotes.length > i) {
          cls += " is-error";
          txt = "✕";
        } else if (i < echoState.inputNotes.length) {
          cls += " is-done";
          txt = "✓";
        }
        refs.progressEl.appendChild(el("span", cls, txt));
      }
      if (!g.finished && (g.mode === "duel" || seq.length < Number(g.target_length || 10))) {
        const plusCls = echoState.appendReady ? "v15c-echo-step is-append is-playing" : "v15c-echo-step is-append";
        refs.progressEl.appendChild(el("span", plusCls, "+"));
      }

      refs.submitExactBtn.hidden = !echoState.appendReady || g.finished;
    }

    function mountStarlightEchoBody(refs) {
      const statusBar = el("div", "v15c-status-bar");
      const statusText = el("span", "v15c-status-text");
      const resignBtn = makeResignButton("starlight_echo");
      statusBar.append(statusText, resignBtn);

      const hud = el("div", "v15c-echo-hud");
      const stage = el("div", "v15c-echo-stage");

      const wheel = el("div", "v15c-echo-wheel");
      const ringOuter = el("div", "v15c-echo-ring-outer");
      const ringInner = el("div", "v15c-echo-ring-inner");
      const coreEl = el("div", "v15c-echo-core");
      const coreStar = el("div", "v15c-echo-core-star", "星盘回响");
      const coreSub = el("div", "v15c-echo-core-sub", "准备聆听");
      coreEl.append(coreStar, coreSub);
      wheel.append(ringOuter, ringInner, coreEl);

      const keyBtns = [];
      for (let i = 0; i < 8; i += 1) {
        const btn = el("button", "v15c-echo-key");
        btn.type = "button";
        btn.dataset.echoIdx = String(i);
        const nameSpan = el("span", "v15c-echo-key-name", "");
        const pitchSpan = el("span", "v15c-echo-key-pitch", "");
        const numSpan = el("span", "v15c-echo-key-num", String(i + 1));
        btn.append(nameSpan, pitchSpan, numSpan);
        btn.addEventListener("pointerdown", (ev) => {
          ev.preventDefault();
          echoHandleKeyTap(i);
        });
        wheel.appendChild(btn);
        keyBtns.push(btn);
      }

      const progressEl = el("div", "v15c-echo-progress");
      const controls = el("div", "v15c-btn-row");
      const replayBtn = el("button", "v15c-btn is-gold", "🔊 重听旋律 (R)");
      replayBtn.type = "button";
      const submitExactBtn = el("button", "v15c-btn is-emerald is-sm", "仅复现提交（不追加新音）");
      submitExactBtn.type = "button";
      submitExactBtn.hidden = true;
      controls.append(replayBtn, submitExactBtn);

      stage.append(wheel, progressEl, controls);
      refs.activeWrap.append(statusBar, hud, stage);
      refs.echo = {
        statusBar,
        statusText,
        resignBtn,
        hud,
        wheel,
        coreEl,
        coreStar,
        coreSub,
        keyBtns,
        progressEl,
        replayBtn,
        submitExactBtn,
      };

      replayBtn.addEventListener("click", () => {
        const g = host.getRoom()?.game;
        if (!g) return;
        echoPlaySequenceLocally(g.sequence, g.notes_meta);
      });

      submitExactBtn.addEventListener("click", () => {
        if (!echoState.appendReady || busy) return;
        const exact = [...echoState.inputNotes];
        echoState.appendReady = false;
        sendV15Action({ action: "play_sequence", notes: exact }, "提交旋律失败").then(() => {
          echoState.inputNotes = [];
        });
      });
    }

    function renderStarlightEcho() {
      const room = host.getRoom();
      if (!room || room.game_type !== "starlight_echo") return;
      const refs = ensureShell(
        "starlight_echo",
        "星盘回响 · Starlight Echo Harp",
        "8 音键五声音阶星穹竖琴 · 纯本地 0ms Web Audio 旋律记忆接龙",
        mountStarlightEchoBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const sig = `${room.id}:${room.status}:${g?.seq || 0}:${setupOpts.starlight_echo.mode}:${setupOpts.starlight_echo.target_length}:${resignConfirm.starlight_echo ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;
      if (renderKeys.starlight_echo === sig) return;
      renderKeys.starlight_echo = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        echoResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "纯本地 Web Audio 竖琴", cls: "is-gold" },
          { text: setupOpts.starlight_echo.mode === "duel" ? "1v1 轮替对决" : "双星协奏挑战", cls: "is-violet" },
        ]);

        refs.setupWrap.replaceChildren();
        const hero = el("div", "v15c-setup-hero");
        hero.append(
          el("h3", "", "✦ 八星五声音阶星盘"),
          el("p", "", "聆听天枢至北极八颗星键奏响的五声音阶，完整复现旋律并追加 1 个新音，与星穹对手展开记忆接力！")
        );

        const modeGrp = el("div", "v15c-opt-group");
        modeGrp.appendChild(el("div", "v15c-opt-label", "选择模式"));
        const pills = el("div", "v15c-opt-pills");
        [
          ["duel", "⚔ 1v1 记忆对决（轮流追加 · 零失误胜出）"],
          ["coop", "🎵 双星协奏（2 次容错 · 共同谱完目标乐章）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v15c-btn is-sm${setupOpts.starlight_echo.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.starlight_echo.mode = val;
            renderKeys.starlight_echo = "";
            renderStarlightEcho();
          });
          pills.appendChild(btn);
        });
        modeGrp.appendChild(pills);

        refs.setupWrap.append(hero, modeGrp);

        if (setupOpts.starlight_echo.mode === "coop") {
          const lenGrp = el("div", "v15c-opt-group");
          lenGrp.appendChild(el("div", "v15c-opt-label", "协奏目标长度"));
          const lpills = el("div", "v15c-opt-pills");
          [8, 10, 12].forEach((n) => {
            const btn = el("button", `v15c-btn is-sm${setupOpts.starlight_echo.target_length === n ? " is-active" : ""}`, `${n} 音星章`);
            btn.type = "button";
            btn.addEventListener("click", () => {
              setupOpts.starlight_echo.target_length = n;
              renderKeys.starlight_echo = "";
              renderStarlightEcho();
            });
            lpills.appendChild(btn);
          });
          lenGrp.appendChild(lpills);
          refs.setupWrap.appendChild(lenGrp);
        }

        const rules = el(
          "div",
          "v15c-setup-rules",
          "操作提示：每回合星盘将自动重播当前乐句（可随时点击「重听旋律」或按 R 键重听）。支持点击星键或按数字键 1–8 零延迟拨弦！"
        );
        refs.setupWrap.append(rules, buildSetupFooter(room, "starlight_echo", "唤醒星盘竖琴"));
        return;
      }

      const ec = refs.echo;
      const notesMeta = Array.isArray(g.notes_meta) ? g.notes_meta : [];
      const seq = Array.isArray(g.sequence) ? g.sequence : [];

      setPills(refs.pillsEl, [
        { text: g.mode === "duel" ? "1v1 记忆对决" : `双星协奏 · 目标 ${g.target_length} 音`, cls: "is-violet" },
        { text: `旋律 ${seq.length} 音`, cls: "is-gold" },
        { text: `容错 ${g.lives_left}/${g.max_lives}`, cls: g.lives_left <= 1 ? "is-danger" : "is-emerald" },
      ]);

      ec.statusText.textContent = g.status_text || "聆听星盘旋律并接力演奏";
      ec.statusBar.classList.toggle("is-turn", !g.finished && g.turn === "human");
      ec.statusBar.classList.toggle("is-alert", Boolean(g.last_mistake));
      ec.resignBtn.hidden = g.finished || !room.is_player;
      ec.resignBtn.textContent = resignConfirm.starlight_echo ? "确认认输？" : "认输";

      // HUD cards
      ec.hud.replaceChildren();
      [
        ["当前乐章", `${seq.length} / ${g.mode === "coop" ? g.target_length : g.max_duel_length} 音`],
        ["我的演奏分", `${g.human_score ?? 0}`],
        [g.mode === "coop" ? "搭档演奏分" : `${getBotName()} 演奏分`, `${g.bot_score ?? 0}`],
      ].forEach(([lbl, val]) => {
        const card = el("div", "v15c-echo-card");
        card.append(el("span", "v15c-echo-card-lbl", lbl), el("span", "v15c-echo-card-val", val));
        ec.hud.appendChild(card);
      });

      // Populate 8 keys labels & colors
      const canTap = Boolean(room.is_player && room.status === "active" && !g.finished && g.turn === "human" && !busy);
      ec.keyBtns.forEach((btn, idx) => {
        const m = notesMeta[idx];
        btn.disabled = !canTap;
        if (m) {
          btn.dataset.echoIdx = String(idx);
          if (btn.children[0]) btn.children[0].textContent = m.label;
          if (btn.children[1]) btn.children[1].textContent = m.pitch;
        }
      });

      // Auto-play sequence on new round / replay_nonce change
      const autoKey = `${room.id}:${g.replay_nonce}:${seq.length}:${g.round}`;
      if (echoState.lastAutoKey !== autoKey && !g.finished && g.turn === "human") {
        echoState.lastAutoKey = autoKey;
        echoState.inputNotes = [];
        echoState.appendReady = false;
        echoState.lastMistakeStep = -1;
        const delayTid = window.setTimeout(() => {
          const curRoom = host.getRoom();
          if (curRoom?.game_type === "starlight_echo" && curRoom.status === "active" && !curRoom.game?.finished) {
            echoPlaySequenceLocally(curRoom.game.sequence, curRoom.game.notes_meta);
          }
        }, 320);
        echoState.playTimers.push(delayTid);
      }

      updateEchoAstrolabeVisuals();
      renderFinishBar(refs, room, g);
      renderEventsList(refs.historyList, g.events, "星盘已奏响起始乐句…");
    }

    /* ========================================================================
       GAME 4: STARLIGHT RHYTHM (星轨节拍) — AudioContext.currentTime 4-Lane Highway
       ======================================================================== */

    function rhStopLocal() {
      if (rhState.rafId) {
        window.cancelAnimationFrame(rhState.rafId);
        rhState.rafId = 0;
      }
      rhState.playing = false;
      rhState.submitting = false;
      rhState.lanePressed = [false, false, false, false];
      audio.stopScheduled();
    }

    function rhResetLocal() {
      rhStopLocal();
      rhState.roomKey = "";
      rhState.notes = [];
      rhState.perfect = 0;
      rhState.great = 0;
      rhState.good = 0;
      rhState.miss = 0;
      rhState.combo = 0;
      rhState.maxCombo = 0;
      rhState.score = 0;
      rhState.judgeFx = null;
      rhState.bursts = [];
    }

    function rhCurrentMs() {
      const ctx = audio.ensureCtx();
      if (rhState.useAudioClock && ctx && ctx.state === "running") {
        return (ctx.currentTime - rhState.audioStartTime) * 1000;
      }
      return performance.now() - rhState.perfStartTime;
    }

    function rhUpdateLiveHud() {
      const refs = mountedRefs?.rh;
      if (!refs) return;
      const judged = rhState.perfect + rhState.great + rhState.good + rhState.miss;
      const acc = judged > 0
        ? (((rhState.perfect + rhState.great * 0.75 + rhState.good * 0.4) / judged) * 100).toFixed(1)
        : "100.0";
      refs.hudScore.textContent = String(rhState.score);
      refs.hudCombo.textContent = `${rhState.combo} (MAX ${rhState.maxCombo})`;
      refs.hudAcc.textContent = `${acc}%`;
      refs.hudProgTxt.textContent = `${judged}/${rhState.notes.length}`;
      const pct = clamp((rhCurrentMs() / Math.max(1000, rhState.durationMs)) * 100, 0, 100);
      refs.progressFill.value = Number(pct.toFixed(1));
    }

    function rhHandleLaneHit(lane) {
      if (!rhState.playing || lane < 0 || lane > 3) return;
      const nowMs = rhCurrentMs();
      const nowPerf = performance.now();
      rhState.laneFlash[lane] = nowPerf;
      rhState.lanePressed[lane] = true;
      const pad = mountedRefs?.rh?.padBtns?.[lane];
      if (pad) pad.classList.add("is-pressed");

      // Find earliest pending note in this lane within good window
      const win = rhState.windows;
      let target = null;
      let bestDelta = Infinity;
      for (let i = 0; i < rhState.notes.length; i += 1) {
        const n = rhState.notes[i];
        if (n.state !== "pending" || n.lane !== lane) continue;
        const delta = Math.abs(nowMs - n.time_ms);
        if (delta <= win.good && delta < bestDelta) {
          bestDelta = delta;
          target = n;
          break;
        }
        if (n.time_ms - nowMs > win.good) break;
      }

      if (!target) {
        // Tactile ghost tap
        audio.playHarpNote(180 + lane * 40, { duration: 0.08, gain: 0.05 });
        return;
      }

      target.state = "hit";
      let judge = "good";
      let pts = 100;
      let color = "#34d399";
      if (bestDelta <= win.perfect) {
        judge = "perfect";
        pts = 300;
        color = "#fde047";
        rhState.perfect += 1;
      } else if (bestDelta <= win.great) {
        judge = "great";
        pts = 200;
        color = "#38bdf8";
        rhState.great += 1;
      } else {
        rhState.good += 1;
      }

      rhState.combo += 1;
      if (rhState.combo > rhState.maxCombo) rhState.maxCombo = rhState.combo;
      rhState.score += pts + Math.min(rhState.combo, 40) * 5;
      rhState.judgeFx = { text: judge.toUpperCase(), color, ts: nowPerf };
      rhState.bursts.push({ lane, color, ts: nowPerf });
      audio.playRhythmHit(target.freq, judge);
      rhUpdateLiveHud();
    }

    function rhReleaseLane(lane) {
      if (lane < 0 || lane > 3) return;
      rhState.lanePressed[lane] = false;
      const pad = mountedRefs?.rh?.padBtns?.[lane];
      if (pad) pad.classList.remove("is-pressed");
    }

    function drawRhythmCanvas() {
      const refs = mountedRefs?.rh;
      if (!refs?.canvas) return;
      const ctx = prepCanvas(refs.canvas, RHYTHM_W, RHYTHM_H);
      if (!ctx) return;

      const laneW = RHYTHM_W / 4;
      const nowPerf = performance.now();
      const nowMs = rhState.playing ? rhCurrentMs() : 0;

      // Deep highway backdrop
      const bg = ctx.createLinearGradient(0, 0, 0, RHYTHM_H);
      bg.addColorStop(0, "#050918");
      bg.addColorStop(0.75, "#0a122a");
      bg.addColorStop(1, "#121a36");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, RHYTHM_W, RHYTHM_H);

      // 4 Lanes & pressed beams
      for (let i = 0; i < 4; i += 1) {
        const lx = i * laneW;
        const flashAge = nowPerf - rhState.laneFlash[i];
        if (rhState.lanePressed[i] || flashAge < 170) {
          const alpha = rhState.lanePressed[i] ? 0.24 : clamp(0.24 * (1 - flashAge / 170), 0, 0.24);
          const beam = ctx.createLinearGradient(0, RHYTHM_JUDGE_Y, 0, 40);
          beam.addColorStop(0, RHYTHM_LANE_COLORS[i]);
          beam.addColorStop(1, "rgba(0,0,0,0)");
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.fillStyle = beam;
          ctx.fillRect(lx + 2, 40, laneW - 4, RHYTHM_JUDGE_Y - 40);
          ctx.restore();
        }
        if (i > 0) {
          ctx.strokeStyle = "rgba(207, 169, 98, 0.22)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(lx, 0);
          ctx.lineTo(lx, RHYTHM_H);
          ctx.stroke();
        }
      }

      // Scrolling beat lines
      const beatMs = 60000 / Math.max(60, rhState.bpm);
      if (rhState.playing) {
        const firstBeat = Math.floor(nowMs / beatMs) * beatMs;
        for (let bt = firstBeat; bt < nowMs + rhState.approachMs; bt += beatMs) {
          const dt = bt - nowMs;
          const y = RHYTHM_JUDGE_Y - (dt / rhState.approachMs) * (RHYTHM_JUDGE_Y - 26);
          if (y < 0 || y > RHYTHM_H) continue;
          ctx.strokeStyle = "rgba(247, 223, 166, 0.14)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(0, y);
          ctx.lineTo(RHYTHM_W, y);
          ctx.stroke();
        }
      }

      // Brass Judgment Horizon Line
      ctx.strokeStyle = "#f7dfa6";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(0, RHYTHM_JUDGE_Y);
      ctx.lineTo(RHYTHM_W, RHYTHM_JUDGE_Y);
      ctx.stroke();

      // 4 Receptor targets on judgment line
      const keys = ["D", "F", "J", "K"];
      for (let i = 0; i < 4; i += 1) {
        const cx = i * laneW + laneW / 2;
        const pressed = rhState.lanePressed[i];
        roundRectPath(ctx, cx - 34, RHYTHM_JUDGE_Y - 12, 68, 24, 6);
        ctx.fillStyle = pressed ? RHYTHM_LANE_COLORS[i] : "rgba(15, 23, 46, 0.88)";
        ctx.fill();
        ctx.strokeStyle = RHYTHM_LANE_COLORS[i];
        ctx.lineWidth = pressed ? 2.5 : 1.6;
        ctx.stroke();

        ctx.fillStyle = pressed ? "#070b18" : "#f1eadb";
        ctx.font = "800 13px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(keys[i], cx, RHYTHM_JUDGE_Y + 0.5);
      }

      // Falling Starlight Notes
      if (rhState.playing) {
        for (let i = 0; i < rhState.notes.length; i += 1) {
          const n = rhState.notes[i];
          if (n.state !== "pending") continue;
          const dt = n.time_ms - nowMs;
          if (dt > rhState.approachMs + 120 || dt < -rhState.windows.good - 40) continue;
          const y = RHYTHM_JUDGE_Y - (dt / rhState.approachMs) * (RHYTHM_JUDGE_Y - 26);
          const cx = n.lane * laneW + laneW / 2;
          const col = RHYTHM_LANE_COLORS[n.lane];

          // Subtle trailing tail
          const tailGrad = ctx.createLinearGradient(0, y - 34, 0, y);
          tailGrad.addColorStop(0, "rgba(0,0,0,0)");
          tailGrad.addColorStop(1, col);
          ctx.save();
          ctx.globalAlpha = 0.25;
          ctx.fillStyle = tailGrad;
          ctx.fillRect(cx - 24, y - 34, 48, 34);
          ctx.restore();

          // Faceted note gem
          roundRectPath(ctx, cx - 34, y - 10, 68, 20, 5);
          ctx.fillStyle = col;
          ctx.fill();
          ctx.strokeStyle = "#fffbeb";
          ctx.lineWidth = 1.6;
          ctx.stroke();

          ctx.fillStyle = "rgba(255, 255, 255, 0.65)";
          ctx.fillRect(cx - 22, y - 4, 44, 3);
        }
      }

      // Hit burst rings
      for (let i = rhState.bursts.length - 1; i >= 0; i -= 1) {
        const b = rhState.bursts[i];
        const age = nowPerf - b.ts;
        if (age > 280) {
          rhState.bursts.splice(i, 1);
          continue;
        }
        const prog = age / 280;
        const cx = b.lane * laneW + laneW / 2;
        ctx.save();
        ctx.globalAlpha = 1 - prog;
        ctx.strokeStyle = b.color;
        ctx.lineWidth = 3 * (1 - prog) + 1;
        ctx.beginPath();
        ctx.arc(cx, RHYTHM_JUDGE_Y, 16 + prog * 42, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // Lead-in countdown
      if (rhState.playing && nowMs < rhState.leadInMs - 100) {
        const rem = Math.ceil((rhState.leadInMs - nowMs) / 450);
        ctx.save();
        ctx.fillStyle = "#fde68a";
        ctx.font = "900 42px Georgia, serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(rem > 0 ? String(rem) : "GO!", RHYTHM_W / 2, RHYTHM_H * 0.42);
        ctx.restore();
      }

      // Center Judge Flash & Live Combo
      if (rhState.playing && rhState.judgeFx) {
        const age = nowPerf - rhState.judgeFx.ts;
        if (age < 460) {
          const alpha = clamp(1 - age / 460, 0, 1);
          const scale = 1 + 0.14 * Math.max(0, 1 - age / 120);
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.translate(RHYTHM_W / 2, RHYTHM_H * 0.44);
          ctx.scale(scale, scale);
          ctx.font = "900 28px Georgia, serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = rhState.judgeFx.color;
          ctx.fillText(rhState.judgeFx.text, 0, 0);
          if (rhState.combo >= 2) {
            ctx.font = "800 18px sans-serif";
            ctx.fillStyle = "#f7dfa6";
            ctx.fillText(`${rhState.combo} COMBO`, 0, 28);
          }
          ctx.restore();
        }
      }
    }

    function rhFinishAndSubmit() {
      if (!rhState.playing || rhState.submitting) return;
      rhStopLocal();
      rhState.submitting = true;

      // Mark any unjudged notes as miss and guarantee exact total invariant
      for (let i = 0; i < rhState.notes.length; i += 1) {
        if (rhState.notes[i].state === "pending") {
          rhState.notes[i].state = "miss";
          rhState.miss += 1;
        }
      }
      const total = rhState.notes.length;
      const sum = rhState.perfect + rhState.great + rhState.good + rhState.miss;
      if (sum !== total) {
        rhState.miss = Math.max(0, rhState.miss + (total - sum));
      }
      const hits = rhState.perfect + rhState.great + rhState.good;
      const maxCombo = clamp(rhState.maxCombo, 0, hits);

      flashStageBanner("✦ 演奏完成！正在上传星轨成绩…", 2400);
      sendV15Action({
        action: "submit_run",
        perfect: rhState.perfect,
        great: rhState.great,
        good: rhState.good,
        miss: rhState.miss,
        max_combo: maxCombo,
      }, "提交演奏成绩失败").finally(() => {
        rhState.submitting = false;
        renderKeys.starlight_rhythm = "";
        renderStarlightRhythm();
      });
    }

    function startRhythmRun(g) {
      if (!g?.track || rhState.playing || rhState.submitting || busy) return;
      const track = g.track;
      const rawNotes = Array.isArray(track.notes) ? track.notes : [];
      if (!rawNotes.length) return;

      rhStopLocal();
      const ctx = audio.ensureCtx();
      rhState.useAudioClock = Boolean(ctx);
      const leadHeadroomSec = 0.14;
      rhState.audioStartTime = ctx ? ctx.currentTime + leadHeadroomSec : 0;
      rhState.perfStartTime = performance.now() + leadHeadroomSec * 1000;
      rhState.durationMs = Number(track.duration_ms || 18000);
      rhState.leadInMs = Number(track.lead_in_ms || 1400);
      rhState.bpm = Number(track.bpm || 108);
      rhState.approachMs = g.difficulty === "hard" ? 1120 : (g.difficulty === "easy" ? 1540 : 1320);
      rhState.windows = {
        perfect: Number(track.windows_ms?.perfect || 55),
        great: Number(track.windows_ms?.great || 110),
        good: Number(track.windows_ms?.good || 165),
      };
      rhState.notes = rawNotes.map((n) => ({
        id: n.id,
        lane: Number(n.lane) % 4,
        time_ms: Number(n.time_ms),
        freq: Number(n.freq || 440),
        state: "pending",
      }));
      rhState.lastNoteTimeMs = rhState.notes.reduce((mx, n) => Math.max(mx, n.time_ms), 0);
      rhState.perfect = 0;
      rhState.great = 0;
      rhState.good = 0;
      rhState.miss = 0;
      rhState.combo = 0;
      rhState.maxCombo = 0;
      rhState.score = 0;
      rhState.judgeFx = null;
      rhState.bursts = [];
      rhState.playing = true;

      // Schedule subtle Web Audio metronome pulse throughout the track
      if (ctx) {
        const beatSec = 60 / rhState.bpm;
        const totalBeats = Math.floor((rhState.durationMs / 1000) / beatSec);
        for (let b = 0; b <= totalBeats; b += 1) {
          audio.playBeatTick(rhState.audioStartTime + b * beatSec, b % 4 === 0);
        }
      }

      if (mountedRefs?.rh?.readyOverlay) {
        mountedRefs.rh.readyOverlay.hidden = true;
      }
      if (mountedRefs?.rh?.tracksWrap) {
        mountedRefs.rh.tracksWrap.hidden = true;
      }
      rhUpdateLiveHud();

      const loop = () => {
        rhState.rafId = 0;
        if (!rhState.playing || activeMountedGame !== "starlight_rhythm") return;
        const nowMs = rhCurrentMs();
        const nowPerf = performance.now();

        // Auto-miss notes past the good window
        let pendingCount = 0;
        for (let i = 0; i < rhState.notes.length; i += 1) {
          const n = rhState.notes[i];
          if (n.state !== "pending") continue;
          if (nowMs - n.time_ms > rhState.windows.good) {
            n.state = "miss";
            rhState.miss += 1;
            rhState.combo = 0;
            rhState.judgeFx = { text: "MISS", color: "#f87171", ts: nowPerf };
            audio.playRhythmHit(n.freq, "miss");
          } else {
            pendingCount += 1;
          }
        }

        drawRhythmCanvas();
        rhUpdateLiveHud();

        if ((pendingCount === 0 && nowMs >= rhState.lastNoteTimeMs + 480) || nowMs >= rhState.durationMs + 260) {
          rhFinishAndSubmit();
          return;
        }
        rhState.rafId = window.requestAnimationFrame(loop);
      };
      rhState.rafId = window.requestAnimationFrame(loop);
    }

    function createRhythmResultCard(title, res, isWinner) {
      const card = el("div", `v15c-rh-result-card${isWinner ? " is-winner" : ""}`);
      const head = el("div", "v15c-rh-res-head");
      const left = el("div", "v15c-header-copy");
      left.append(
        el("div", "v15c-rh-track-title", title),
        el("div", "v15c-subtitle", `得分 ${res.score} · 准度 ${Number(res.accuracy).toFixed(2)}% · 最大连击 ${res.max_combo}`)
      );
      const grade = String(res.grade || "C");
      const gradeCls = grade === "S+" ? "is-splus" : (grade === "A" ? "is-a" : (grade === "B" ? "is-b" : (grade === "C" ? "is-c" : "")));
      const badge = el("div", `v15c-rh-grade ${gradeCls}`, grade);
      head.append(left, badge);
      card.appendChild(head);

      if (res.all_perfect || res.full_combo) {
        const fcRow = el("div", "v15c-btn-row");
        fcRow.appendChild(
          el("span", "v15c-rh-fc-badge", res.all_perfect ? "✦ ALL PERFECT 完美全连!" : "✦ FULL COMBO 零失误全连!")
        );
        card.appendChild(fcRow);
      }

      const bd = el("div", "v15c-rh-breakdown");
      [
        ["PERFECT", res.perfect, "is-perfect"],
        ["GREAT", res.great, "is-great"],
        ["GOOD", res.good, "is-good"],
        ["MISS", res.miss, "is-miss"],
      ].forEach(([k, v, cls]) => {
        const cell = el("div", "v15c-rh-bcell");
        const kEl = el("span", `v15c-rh-bcell-k ${cls}`, k);
        cell.append(kEl, el("span", "v15c-rh-bcell-v", String(v ?? 0)));
        bd.appendChild(cell);
      });
      card.appendChild(bd);
      return card;
    }

    function mountStarlightRhythmBody(refs) {
      const statusBar = el("div", "v15c-status-bar");
      const statusText = el("span", "v15c-status-text");
      const resignBtn = makeResignButton("starlight_rhythm");
      statusBar.append(statusText, resignBtn);

      const tracksWrap = el("div", "v15c-rh-tracks");

      const hud = el("div", "v15c-rh-hud");
      const makeStat = (lbl, init) => {
        const box = el("div", "v15c-rh-stat");
        const v = el("span", "v15c-rh-stat-val", init);
        box.append(el("span", "v15c-rh-stat-lbl", lbl), v);
        hud.appendChild(box);
        return v;
      };
      const hudScore = makeStat("实时得分", "0");
      const hudCombo = makeStat("连击", "0");
      const hudAcc = makeStat("准度", "100.0%");
      const hudProgTxt = makeStat("音符进度", "0/0");

      const progressTrack = el("div", "v15c-rh-progress-track");
      const progressFill = el("progress", "v15c-rh-progress-fill");
      progressFill.max = 100;
      progressFill.value = 0;
      progressTrack.appendChild(progressFill);

      const highwayWrap = el("div", "v15c-rh-highway-wrap");
      const canvasShell = el("div", "v15c-rh-canvas-shell");
      const canvas = el("canvas", "v15c-rh-canvas");
      canvas.id = "v15cRhythmCanvas";

      const readyOverlay = el("div", "v15c-rh-ready-overlay");
      const readyTitle = el("div", "v15c-rh-ready-title");
      const readyDesc = el("div", "v15c-rh-ready-desc");
      const playBtn = el("button", "v15c-btn is-primary is-lg", "✦ 开始演奏");
      playBtn.type = "button";
      readyOverlay.append(readyTitle, readyDesc, playBtn);

      canvasShell.append(canvas, readyOverlay);

      const pads = el("div", "v15c-rh-pads");
      const padBtns = [];
      ["D", "F", "J", "K"].forEach((k, idx) => {
        const pad = el("button", "v15c-rh-pad");
        pad.type = "button";
        pad.dataset.lane = String(idx);
        pad.append(
          el("span", "v15c-rh-pad-key", k),
          el("span", "v15c-rh-pad-lbl", RHYTHM_LANE_NAMES[idx])
        );
        pad.addEventListener("pointerdown", (ev) => {
          ev.preventDefault();
          rhHandleLaneHit(idx);
        });
        pad.addEventListener("pointerup", () => rhReleaseLane(idx));
        pad.addEventListener("pointerleave", () => rhReleaseLane(idx));
        pad.addEventListener("pointercancel", () => rhReleaseLane(idx));
        pads.appendChild(pad);
        padBtns.push(pad);
      });

      // Allow tapping directly on canvas lanes too
      canvas.addEventListener("pointerdown", (ev) => {
        if (!rhState.playing) return;
        ev.preventDefault();
        const pt = canvasPoint(canvas, ev, RHYTHM_W, RHYTHM_H);
        if (!pt) return;
        const lane = clamp(Math.floor(pt.x / (RHYTHM_W / 4)), 0, 3);
        rhHandleLaneHit(lane);
      });
      canvas.addEventListener("pointerup", () => {
        for (let i = 0; i < 4; i += 1) rhReleaseLane(i);
      });

      highwayWrap.append(canvasShell, pads);

      const resultsWrap = el("div", "v15c-rh-results");
      resultsWrap.hidden = true;

      refs.activeWrap.append(statusBar, tracksWrap, hud, progressTrack, highwayWrap, resultsWrap);
      refs.rh = {
        statusBar,
        statusText,
        resignBtn,
        tracksWrap,
        hud,
        hudScore,
        hudCombo,
        hudAcc,
        hudProgTxt,
        progressTrack,
        progressFill,
        highwayWrap,
        canvas,
        readyOverlay,
        readyTitle,
        readyDesc,
        playBtn,
        padBtns,
        resultsWrap,
      };

      playBtn.addEventListener("click", () => {
        const g = host.getRoom()?.game;
        if (g && g.phase === "ready") startRhythmRun(g);
      });
    }

    function renderStarlightRhythm() {
      const room = host.getRoom();
      if (!room || room.game_type !== "starlight_rhythm") return;
      const refs = ensureShell(
        "starlight_rhythm",
        "星轨节拍 · Starlight Rhythm",
        "4 轨 AudioContext 0ms 本地判定 · 键盘 D/F/J/K 或触控星键演奏",
        mountStarlightRhythmBody
      );
      if (!refs) return;

      const g = room.game;
      // Do NOT disturb active 60fps rhythm playback during 1s server polls
      if (rhState.playing && g && !g.finished && g.phase === "ready") {
        return;
      }

      const isSetup = room.status === "setup" || !g;
      const sig = `${room.id}:${room.status}:${g?.seq || 0}:${g?.phase || ""}:${g?.track?.id || ""}:${rhState.submitting ? 1 : 0}:${setupOpts.starlight_rhythm.mode}:${setupOpts.starlight_rhythm.track_id}:${resignConfirm.starlight_rhythm ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;
      if (renderKeys.starlight_rhythm === sig) return;
      renderKeys.starlight_rhythm = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        rhResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "0ms 本地音频时钟", cls: "is-gold" },
          { text: setupOpts.starlight_rhythm.mode === "duel" ? "1v1 同谱面竞速" : "单人打歌", cls: "is-info" },
        ]);

        refs.setupWrap.replaceChildren();
        const hero = el("div", "v15c-setup-hero");
        hero.append(
          el("h3", "", "✦ 星轨节拍演奏台"),
          el("p", "", "音符沿四道星光轨道倾泻而下，精准踩点按下 D / F / J / K 或下方触控键。全本地 AudioContext 计时，彻底免疫网络延迟！")
        );

        const modeGrp = el("div", "v15c-opt-group");
        modeGrp.appendChild(el("div", "v15c-opt-label", "选择模式"));
        const mpills = el("div", "v15c-opt-pills");
        [
          ["duel", "⚔ 1v1 同谱面竞速（与对手同曲比拼分数与准度）"],
          ["solo", "🎵 单人打歌挑战（准度达 B 级即通关）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v15c-btn is-sm${setupOpts.starlight_rhythm.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.starlight_rhythm.mode = val;
            renderKeys.starlight_rhythm = "";
            renderStarlightRhythm();
          });
          mpills.appendChild(btn);
        });
        modeGrp.appendChild(mpills);

        const trackGrp = el("div", "v15c-opt-group");
        trackGrp.appendChild(el("div", "v15c-opt-label", "初始演奏曲目（进入舞台后也可切换）"));
        const tpills = el("div", "v15c-opt-pills");
        RHYTHM_DEFAULT_TRACKS.forEach((tr) => {
          const btn = el(
            "button",
            `v15c-btn is-sm${setupOpts.starlight_rhythm.track_id === tr.id ? " is-active" : ""}`,
            `${tr.title} (${tr.bpm} BPM)`
          );
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.starlight_rhythm.track_id = tr.id;
            renderKeys.starlight_rhythm = "";
            renderStarlightRhythm();
          });
          tpills.appendChild(btn);
        });
        trackGrp.appendChild(tpills);

        const rules = el(
          "div",
          "v15c-setup-rules",
          "判定窗口：PERFECT ≤55ms (300分) · GREAT ≤110ms (200分) · GOOD ≤165ms (100分)。达成 FULL COMBO / ALL PERFECT 享高额额外加分！"
        );
        refs.setupWrap.append(hero, modeGrp, trackGrp, rules, buildSetupFooter(room, "starlight_rhythm", "登台准备演奏"));
        return;
      }

      const rh = refs.rh;
      const track = g.track || {};
      const isReady = g.phase === "ready" && !g.finished;

      setPills(refs.pillsEl, [
        { text: g.mode === "duel" ? "1v1 同谱面竞速" : "单人打歌", cls: "is-info" },
        { text: `《${track.title || "星穹乐章"}》`, cls: "is-gold" },
        { text: `${track.bpm || 108} BPM · ${track.note_count || 0} 音符`, cls: "is-violet" },
      ]);

      rh.statusText.textContent = rhState.submitting
        ? "正在上传演奏成绩单并与星穹对手同谱面结算…"
        : (g.status_text || "选择曲目后点击开始演奏");
      rh.statusBar.classList.toggle("is-turn", isReady);
      rh.resignBtn.hidden = g.finished || !room.is_player;
      rh.resignBtn.textContent = resignConfirm.starlight_rhythm ? "确认退出？" : "退出演出";

      // Track selector cards in ready phase
      rh.tracksWrap.hidden = !isReady;
      if (isReady) {
        rh.tracksWrap.replaceChildren();
        const catalog = Array.isArray(track.tracks_catalog) ? track.tracks_catalog : RHYTHM_DEFAULT_TRACKS;
        catalog.forEach((tr) => {
          const isCur = tr.id === track.id;
          const cnt = tr.counts?.[g.difficulty] || track.note_count || 32;
          const card = el("button", `v15c-rh-track-card${isCur ? " is-selected" : ""}`);
          card.type = "button";
          card.disabled = busy || !room.is_player || isCur;
          card.append(
            el("div", "v15c-rh-track-title", `♪ ${tr.title}`),
            el("div", "v15c-rh-track-meta", `${tr.bpm} BPM · ${Math.round((tr.duration_ms || 18000) / 1000)}s · ${cnt} 音符`),
            el("div", "v15c-rh-track-sub", tr.subtitle || "")
          );
          card.addEventListener("click", () => {
            if (busy || isCur) return;
            sendV15Action({ action: "select_track", track_id: tr.id }, "切换曲目失败");
          });
          rh.tracksWrap.appendChild(card);
        });
      }

      // Highway visibility
      const showHighway = !g.finished && g.phase !== "finished";
      rh.highwayWrap.hidden = !showHighway;
      rh.hud.hidden = !showHighway;
      rh.progressTrack.hidden = !showHighway;

      if (showHighway) {
        rh.readyOverlay.hidden = !isReady || rhState.submitting;
        rh.readyTitle.textContent = `《${track.title || "星轨节拍"}》`;
        rh.readyDesc.textContent = `${track.subtitle || ""}（${track.bpm || 108} BPM · 共 ${track.note_count || 0} 音符，键盘 D/F/J/K 或点击下方四轨星键）`;
        rh.playBtn.disabled = busy || !room.is_player || rhState.submitting;
        rh.hudProgTxt.textContent = `0/${track.note_count || 0}`;
        rh.progressFill.value = 0;
        drawRhythmCanvas();
      }

      // Finished Side-by-Side Result Cards
      if (g.finished && g.human_result) {
        rh.resultsWrap.hidden = false;
        rh.resultsWrap.classList.toggle("is-solo", g.mode !== "duel" || !g.bot_result);
        rh.resultsWrap.replaceChildren();
        rh.resultsWrap.appendChild(
          createRhythmResultCard("✦ 你的演奏成绩", g.human_result, g.winner === "human")
        );
        if (g.mode === "duel" && g.bot_result) {
          rh.resultsWrap.appendChild(
            createRhythmResultCard(`🤖 ${getBotName()} 同谱面成绩`, g.bot_result, g.winner === "bot")
          );
        }
      } else {
        rh.resultsWrap.hidden = true;
      }

      renderFinishBar(refs, room, g);
      renderEventsList(refs.historyList, g.events, "选好曲目后开始星轨演奏…");
    }

    /* ========================================================================
       GAME 5: SPIRE CLIMB (星穹爬塔) — Full Multi-Phase Roguelike Deckbuilder
       ======================================================================== */

    function spResetLocal() {
      spState.roomKey = "";
      spState.selectedTargetIdx = 0;
      spState.showDeck = false;
      spState.selectedRelicId = "";
      spState.campfireUpgradeOpen = false;
    }

    function createSpireCardEl(card, opts = {}) {
      const tag = opts.clickable ? "button" : "div";
      const cls = [
        "v15c-sp-card",
        `is-kind-${card.kind || "attack"}`,
        card.rarity === "rare" ? "is-rare" : "",
        card.upgraded ? "is-upgraded" : "",
        opts.playable ? "is-playable" : "",
        opts.compact ? "is-compact" : "",
      ].filter(Boolean).join(" ");
      const node = el(tag, cls);
      if (opts.clickable) {
        node.type = "button";
        node.disabled = Boolean(opts.disabled);
      }

      const head = el("div", "v15c-sp-card-head");
      const costNum = Number(card.cost ?? card.base_cost ?? 1);
      const isFreeBonus = costNum === 0 && Number(card.base_cost ?? 0) > 0;
      const costBadge = el("span", `v15c-sp-card-cost${isFreeBonus ? " is-free" : ""}`, String(costNum));
      const nameEl = el("span", "v15c-sp-card-name", card.name || card.base_name || card.card_id);
      head.append(costBadge, nameEl);

      const tags = el("div", "v15c-sp-card-tags");
      tags.appendChild(el("span", "v15c-sp-card-tag", SPIRE_KIND_LABEL[card.kind] || card.kind));
      tags.appendChild(el("span", "v15c-sp-card-tag", SPIRE_RARITY_LABEL[card.rarity] || card.rarity));
      if (card.exhaust) tags.appendChild(el("span", "v15c-sp-card-tag", "消耗"));
      if (card.target_mode === "all_enemies") tags.appendChild(el("span", "v15c-sp-card-tag", "群体"));

      const desc = el("div", "v15c-sp-card-desc", card.desc || "");
      node.append(head, tags, desc);

      const previews = [];
      if (opts.showPreview) {
        if (Number(card.preview_damage || 0) > 0) previews.push(`⚔ 预计 ${card.preview_damage} 伤`);
        if (Number(card.preview_block || 0) > 0) previews.push(`🛡 预计 +${card.preview_block} 挡`);
      }
      if (opts.footerText) previews.push(opts.footerText);
      if (previews.length) {
        node.appendChild(el("div", "v15c-sp-card-preview", previews.join(" · ")));
      }
      return node;
    }

    function mountSpireClimbBody(refs) {
      const statusBar = el("div", "v15c-status-bar");
      const statusText = el("span", "v15c-status-text");
      const resignBtn = makeResignButton("spire_climb");
      statusBar.append(statusText, resignBtn);

      const hud = el("div", "v15c-sp-hud");
      const partnerBox = el("div", "v15c-sp-partner");
      partnerBox.hidden = true;
      const deckDrawer = el("div", "v15c-sp-deck-drawer");
      deckDrawer.hidden = true;
      const phaseStage = el("div", "v15c-active");

      refs.activeWrap.append(statusBar, hud, partnerBox, deckDrawer, phaseStage);
      refs.sp = {
        statusBar,
        statusText,
        resignBtn,
        hud,
        partnerBox,
        deckDrawer,
        phaseStage,
      };
    }

    function renderSpireHud(sp, g) {
      const pl = g.player || {};
      sp.hud.replaceChildren();

      const top = el("div", "v15c-sp-hud-top");
      // HP Bar
      const hpWrap = el("div", "v15c-sp-hp-wrap");
      hpWrap.appendChild(el("span", "v15c-pill is-danger", "❤"));
      const bar = el("div", "v15c-sp-bar");
      const fill = el("progress", "v15c-sp-bar-fill is-player");
      fill.max = 100;
      const hpPct = clamp((Number(pl.hp || 0) / Math.max(1, Number(pl.max_hp || 72))) * 100, 0, 100);
      fill.value = Number(hpPct.toFixed(1));
      bar.append(fill, el("div", "v15c-sp-bar-txt", `${pl.hp ?? 0} / ${pl.max_hp ?? 72}`));
      hpWrap.appendChild(bar);

      const metrics = el("div", "v15c-sp-metrics");
      if (Number(pl.block || 0) > 0) metrics.appendChild(el("span", "v15c-pill is-info", `🛡 格挡 ${pl.block}`));
      metrics.appendChild(el("span", "v15c-pill is-gold", `⚡ ${pl.energy ?? 0}/${pl.max_energy ?? 3}`));
      metrics.appendChild(el("span", "v15c-pill is-gold", `🪙 ${pl.gold ?? 0}`));
      if (Number(pl.strength || 0) > 0) metrics.appendChild(el("span", "v15c-pill is-danger", `💪 力量 +${pl.strength}`));
      if (Number(pl.dexterity || 0) > 0) metrics.appendChild(el("span", "v15c-pill is-emerald", `🌀 敏捷 +${pl.dexterity}`));
      if (Number(pl.vulnerable || 0) > 0) metrics.appendChild(el("span", "v15c-pill is-danger", `易伤 ${pl.vulnerable}`));
      if (Number(pl.weak || 0) > 0) metrics.appendChild(el("span", "v15c-pill is-violet", `虚弱 ${pl.weak}`));
      if (Number(pl.frail || 0) > 0) metrics.appendChild(el("span", "v15c-pill is-violet", `脆弱 ${pl.frail}`));
      if (pl.void_mirror_ready) metrics.appendChild(el("span", "v15c-pill is-info", "🪞 首牌 0 费"));

      const deckBtn = el("button", `v15c-btn is-sm${spState.showDeck ? " is-active" : ""}`, `📚 牌组 (${(g.deck || []).length})`);
      deckBtn.type = "button";
      deckBtn.addEventListener("click", () => {
        spState.showDeck = !spState.showDeck;
        renderKeys.spire_climb = "";
        renderSpireClimb();
      });
      metrics.appendChild(deckBtn);
      top.append(hpWrap, metrics);
      sp.hud.appendChild(top);

      // Relics strip
      const relics = Array.isArray(g.relics) ? g.relics : [];
      if (relics.length) {
        const rRow = el("div", "v15c-sp-relics");
        let activeRelicObj = null;
        relics.forEach((rel) => {
          const chip = el("button", `v15c-sp-relic-chip${rel.spent ? " is-spent" : ""}`, `${rel.icon || "✦"} ${rel.name}`);
          chip.type = "button";
          chip.title = `${rel.name}：${rel.desc}`;
          if (spState.selectedRelicId === rel.relic_id) activeRelicObj = rel;
          chip.addEventListener("click", () => {
            spState.selectedRelicId = spState.selectedRelicId === rel.relic_id ? "" : rel.relic_id;
            renderKeys.spire_climb = "";
            renderSpireClimb();
          });
          rRow.appendChild(chip);
        });
        sp.hud.appendChild(rRow);
        if (activeRelicObj) {
          sp.hud.appendChild(el("div", "v15c-sp-relic-tip", `${activeRelicObj.icon || "✦"} ${activeRelicObj.name}：${activeRelicObj.desc}`));
        }
      }

      // Partner banner (co-op)
      if (g.partner) {
        sp.partnerBox.hidden = false;
        sp.partnerBox.replaceChildren();
        const main = el("div", "v15c-sp-partner-main");
        main.appendChild(
          el("div", "v15c-sp-partner-name", `✦ ${g.partner.name}（协同 ${g.partner.assists_count ?? 0} 次）`)
        );
        if (g.partner.next_preview && g.phase === "combat") {
          const np = g.partner.next_preview;
          main.appendChild(
            el("div", "v15c-sp-partner-desc", `本回合结束将施放「${np.name}」：${np.desc}`)
          );
          if (np.quote) main.appendChild(el("div", "v15c-sp-partner-quote", np.quote));
        } else if (g.partner.last_action?.summary) {
          main.appendChild(el("div", "v15c-sp-partner-desc", g.partner.last_action.summary));
        } else {
          main.appendChild(el("div", "v15c-sp-partner-desc", g.partner.aura_desc || "每回合结束自动施放协同星灵牌。"));
        }
        sp.partnerBox.appendChild(main);
      } else {
        sp.partnerBox.hidden = true;
      }

      // Deck viewer drawer
      sp.deckDrawer.hidden = !spState.showDeck;
      if (spState.showDeck) {
        sp.deckDrawer.replaceChildren();
        const dHead = el("div", "v15c-sp-panel-head");
        dHead.appendChild(el("div", "v15c-pm-panel-title", `当前完整牌组（共 ${(g.deck || []).length} 张）`));
        const closeBtn = el("button", "v15c-btn is-sm", "收起");
        closeBtn.type = "button";
        closeBtn.addEventListener("click", () => {
          spState.showDeck = false;
          renderKeys.spire_climb = "";
          renderSpireClimb();
        });
        dHead.appendChild(closeBtn);
        const grid = el("div", "v15c-sp-deck-grid");
        (g.deck || []).forEach((c) => {
          grid.appendChild(createSpireCardEl(c, { compact: true }));
        });
        sp.deckDrawer.append(dHead, grid);
      }
    }

    function renderSpireMap(container, room, g) {
      const mapWrap = el("div", "v15c-sp-map");
      const nodes = Array.isArray(g.map_nodes) ? g.map_nodes : [];
      const actNames = { 1: "第 1 幕 · 星尘外环", 2: "第 2 幕 · 日蚀回廊", 3: "第 3 幕 · 虚空星巅" };
      const canAct = Boolean(room.is_player && !g.finished && !busy);

      for (let act = 1; act <= 3; act += 1) {
        const actNodes = nodes.filter((n) => Number(n.act) === act);
        if (!actNodes.length) continue;
        const isCurrentAct = Number(g.act) === act || (Number(g.floor) === 0 && act === 1);
        const block = el("div", `v15c-sp-act-block${isCurrentAct ? " is-active-act" : ""}`);
        const head = el("div", "v15c-sp-act-head");
        head.append(
          el("span", "", actNames[act] || `第 ${act} 幕`),
          el("span", "v15c-subtitle", isCurrentAct ? "当前星域" : (act < Number(g.act) ? "✓ 已征服" : "待探索"))
        );
        block.appendChild(head);

        const floors = [...new Set(actNodes.map((n) => Number(n.floor)))].sort((a, b) => a - b);
        floors.forEach((fl) => {
          const row = el("div", "v15c-sp-floor-row");
          row.appendChild(el("div", "v15c-sp-floor-num", `F${fl}`));
          const fNodes = actNodes.filter((n) => Number(n.floor) === fl);
          const isBossRow = fNodes.length === 1 && fNodes[0].is_boss;
          const nWrap = el("div", `v15c-sp-floor-nodes${isBossRow ? " is-boss-row" : ""}`);

          fNodes.forEach((node) => {
            const cls = [
              "v15c-sp-node",
              node.available ? "is-available" : "",
              node.visited ? "is-visited" : "",
              node.current ? "is-current" : "",
              node.is_boss ? "is-boss" : "",
            ].filter(Boolean).join(" ");
            const btn = el("button", cls);
            btn.type = "button";
            btn.disabled = !canAct || !node.available;

            const icon = el("span", "v15c-sp-node-icon", SPIRE_NODE_ICONS[node.kind] || "✦");
            const copy = el("div", "v15c-sp-node-copy");
            const tag = node.available ? " · 可前往" : (node.current ? " · 当前" : (node.visited ? " · ✓" : ""));
            copy.append(
              el("div", "v15c-sp-node-title", `${node.label}${tag}`),
              el("div", "v15c-sp-node-sub", node.subtitle || "")
            );
            btn.append(icon, copy);
            if (node.available) {
              btn.addEventListener("click", () => {
                if (!canAct) return;
                audio.playUiBlip("select");
                sendV15Action({ action: "choose_node", node_id: node.node_id }, "前往星图节点失败");
              });
            }
            nWrap.appendChild(btn);
          });
          row.appendChild(nWrap);
          block.appendChild(row);
        });
        mapWrap.appendChild(block);
      }
      container.appendChild(mapWrap);
    }

    function renderSpireCombat(container, room, g) {
      const enemies = Array.isArray(g.enemies) ? g.enemies : [];
      const aliveIndices = enemies.filter((e) => e.alive).map((e) => Number(e.index));
      if (!aliveIndices.includes(spState.selectedTargetIdx)) {
        spState.selectedTargetIdx = aliveIndices.length ? aliveIndices[0] : 0;
      }

      // 1. Enemy Arena
      const enemyGrid = el("div", "v15c-sp-enemies");
      enemies.forEach((enemy) => {
        const idx = Number(enemy.index);
        const isTargeted = enemy.alive && idx === spState.selectedTargetIdx;
        const card = el("button", `v15c-sp-enemy${isTargeted ? " is-targeted" : ""}${!enemy.alive ? " is-dead" : ""}`);
        card.type = "button";
        card.disabled = !enemy.alive;
        card.addEventListener("click", () => {
          if (!enemy.alive) return;
          spState.selectedTargetIdx = idx;
          renderKeys.spire_climb = "";
          renderSpireClimb();
        });

        const head = el("div", "v15c-sp-enemy-head");
        const tierTag = enemy.tier === "boss" ? "👑 " : (enemy.tier === "elite" ? "★ " : "");
        head.appendChild(el("span", "v15c-sp-enemy-name", `${tierTag}${enemy.name}`));
        if (isTargeted) head.appendChild(el("span", "v15c-pill is-danger", "🎯 目标"));
        else if (!enemy.alive) head.appendChild(el("span", "v15c-pill", "已击败"));

        // HP bar
        const hpBar = el("div", "v15c-sp-bar");
        const fill = el("progress", "v15c-sp-bar-fill is-enemy");
        fill.max = 100;
        fill.value = Number(clamp((Number(enemy.hp || 0) / Math.max(1, Number(enemy.max_hp || 1))) * 100, 0, 100).toFixed(1));
        hpBar.append(fill, el("div", "v15c-sp-bar-txt", `${enemy.hp}/${enemy.max_hp}`));

        // Status chips
        const eStatus = el("div", "v15c-sp-metrics");
        if (Number(enemy.block || 0) > 0) eStatus.appendChild(el("span", "v15c-pill is-info", `🛡 ${enemy.block}`));
        if (Number(enemy.strength || 0) > 0) eStatus.appendChild(el("span", "v15c-pill is-danger", `力量 +${enemy.strength}`));
        if (Number(enemy.vulnerable || 0) > 0) eStatus.appendChild(el("span", "v15c-pill is-gold", `易伤 ${enemy.vulnerable}`));
        if (Number(enemy.weak || 0) > 0) eStatus.appendChild(el("span", "v15c-pill is-violet", `虚弱 ${enemy.weak}`));

        card.append(head, hpBar);
        if (eStatus.childNodes.length) card.appendChild(eStatus);

        // Telegraphed Intent Badge
        if (enemy.alive && enemy.intent) {
          const intent = enemy.intent;
          const iCls = intent.kind === "defend"
            ? "is-defend"
            : (intent.kind === "buff" ? "is-buff" : "");
          let iTxt = intent.label || "行动";
          if (Number(intent.effective_damage || 0) > 0) {
            iTxt = intent.hits > 1
              ? `⚔ 攻击 ${intent.value}×${intent.hits} (${intent.effective_damage})`
              : `⚔ 攻击 ${intent.effective_damage}`;
          } else if (Number(intent.block_gain || 0) > 0) {
            iTxt = `🛡 格挡 +${intent.block_gain}`;
          } else if (Number(intent.strength_gain || 0) > 0) {
            iTxt = `▲ 强化 +${intent.strength_gain}`;
          }
          card.append(
            el("div", `v15c-sp-intent ${iCls}`, iTxt),
            el("div", "v15c-sp-intent-desc", intent.desc || "")
          );
        }
        enemyGrid.appendChild(card);
      });
      container.appendChild(enemyGrid);

      // 2. Combat Deck Bar & End Turn
      const bar = el("div", "v15c-sp-combat-bar");
      const piles = el("div", "v15c-btn-row");
      piles.append(
        el("span", "v15c-pill", `第 ${g.combat_turn ?? 1} 回合`),
        el("span", "v15c-pill is-info", `抽牌 ${g.draw_count ?? 0}`),
        el("span", "v15c-pill", `弃牌 ${g.discard_count ?? 0}`)
      );
      if (Number(g.exhaust_count || 0) > 0) {
        piles.appendChild(el("span", "v15c-pill is-violet", `消耗 ${g.exhaust_count}`));
      }
      const rightCtrl = el("div", "v15c-btn-row");
      const pl = g.player || {};
      rightCtrl.appendChild(el("div", "v15c-sp-energy-orb", `⚡ ${pl.energy ?? 0} / ${pl.max_energy ?? 3}`));
      const endBtn = el("button", "v15c-btn is-primary", "结束回合");
      endBtn.type = "button";
      endBtn.disabled = busy || !room.is_player || g.finished;
      endBtn.addEventListener("click", () => {
        if (busy) return;
        sendV15Action({ action: "end_turn" }, "结束回合失败");
      });
      rightCtrl.appendChild(endBtn);
      bar.append(piles, rightCtrl);
      container.appendChild(bar);

      // 3. Fanned Hand of Starlight Cards
      const handWrap = el("div", "v15c-sp-hand");
      const hand = Array.isArray(g.hand) ? g.hand : [];
      if (!hand.length) {
        handWrap.appendChild(el("div", "v15c-subtitle", "当前手牌已出空，请点击「结束回合」。"));
      } else {
        hand.forEach((card, idx) => {
          const canPlay = Boolean(room.is_player && !g.finished && !busy && card.playable);
          const cardEl = createSpireCardEl(card, {
            clickable: true,
            playable: canPlay,
            disabled: !canPlay,
            showPreview: true,
          });
          cardEl.addEventListener("click", () => {
            if (!canPlay) return;
            audio.playUiBlip("card");
            const payload = { action: "play_card", card_index: Number(card.index ?? idx) };
            if (card.target_mode === "single_enemy") {
              payload.target_index = spState.selectedTargetIdx;
            }
            sendV15Action(payload, "出牌失败");
          });
          handWrap.appendChild(cardEl);
        });
      }
      container.appendChild(handWrap);
    }

    function renderSpireReward(container, room, g) {
      const panel = el("div", "v15c-sp-panel");
      const meta = g.reward_meta || {};
      const head = el("div", "v15c-sp-panel-head");
      head.appendChild(el("h3", "v15c-sp-panel-title", "✦ 战斗胜利 · 挑选星穹战利品"));
      const skipBtn = el("button", "v15c-btn is-sm", "跳过加牌 (+10 金币)");
      skipBtn.type = "button";
      skipBtn.disabled = busy || !room.is_player;
      skipBtn.addEventListener("click", () => sendV15Action({ action: "skip_reward" }, "跳过奖励失败"));
      head.appendChild(skipBtn);
      panel.appendChild(head);

      const lootParts = [];
      if (meta.gold_gained) lootParts.push(`🪙 金币 +${meta.gold_gained}`);
      if (meta.heal_gained) lootParts.push(`❤ 生命 +${meta.heal_gained}`);
      if (meta.relic_gained) lootParts.push(`${meta.relic_gained.icon || "✦"} 获得遗物「${meta.relic_gained.name}」`);
      if (lootParts.length) {
        panel.appendChild(el("div", "v15c-sp-relic-tip", `战利品结算：${lootParts.join(" · ")}`));
      }

      const choices = Array.isArray(g.reward_choices) ? g.reward_choices : [];
      const grid = el("div", "v15c-sp-choices-3");
      choices.forEach((card, idx) => {
        const canPick = Boolean(room.is_player && !busy);
        const cEl = createSpireCardEl(card, {
          clickable: true,
          playable: canPick,
          disabled: !canPick,
          footerText: "点击收入牌组",
        });
        cEl.addEventListener("click", () => {
          if (!canPick) return;
          audio.playUiBlip("solve");
          sendV15Action({ action: "pick_card", index: Number(card.index ?? idx), card_id: card.card_id }, "领取卡牌失败");
        });
        grid.appendChild(cEl);
      });
      panel.appendChild(grid);
      container.appendChild(panel);
    }

    function renderSpireCampfire(container, room, g) {
      const panel = el("div", "v15c-sp-panel");
      const info = g.campfire_info || {};
      const restHeal = Number(info.rest_heal || 20);
      const upgradable = (g.deck || []).filter((c) => c.can_upgrade);
      const canAct = Boolean(room.is_player && !busy);

      panel.append(
        el("h3", "v15c-sp-panel-title", "🔥 星火营地 · 休整或锻造"),
        el("p", "v15c-sp-panel-desc", "星火摇曳，你可以选择安心休整回复生命，或在星火中永久强化 1 张卡牌（威力提升或费用降低）！")
      );

      const optRow = el("div", "v15c-btn-row");
      const restBtn = el("button", "v15c-btn is-emerald", `❤ 休整回复 (+${restHeal} 生命)`);
      restBtn.type = "button";
      restBtn.disabled = !canAct;
      restBtn.addEventListener("click", () => {
        audio.playUiBlip("solve");
        sendV15Action({ action: "rest" }, "营地休整失败");
      });

      const forgeBtn = el(
        "button",
        `v15c-btn is-gold${spState.campfireUpgradeOpen ? " is-active" : ""}`,
        `⚒ 锻造强化卡牌 (${upgradable.length} 张可强化)`
      );
      forgeBtn.type = "button";
      forgeBtn.disabled = !canAct || upgradable.length === 0;
      forgeBtn.addEventListener("click", () => {
        spState.campfireUpgradeOpen = !spState.campfireUpgradeOpen;
        renderKeys.spire_climb = "";
        renderSpireClimb();
      });
      optRow.append(restBtn, forgeBtn);
      panel.appendChild(optRow);

      if (spState.campfireUpgradeOpen && upgradable.length > 0) {
        panel.appendChild(el("div", "v15c-opt-label", "点击下方任意一张卡牌立即完成永久强化："));
        const grid = el("div", "v15c-sp-deck-grid");
        upgradable.forEach((card) => {
          const cEl = createSpireCardEl(card, {
            clickable: true,
            playable: canAct,
            disabled: !canAct,
            compact: true,
            footerText: "⚒ 点击强化为 +",
          });
          cEl.addEventListener("click", () => {
            if (!canAct) return;
            spState.campfireUpgradeOpen = false;
            audio.playUiBlip("solve");
            sendV15Action({ action: "upgrade", deck_index: Number(card.deck_index) }, "强化卡牌失败");
          });
          grid.appendChild(cEl);
        });
        panel.appendChild(grid);
      }

      container.appendChild(panel);
    }

    function renderSpireShop(container, room, g) {
      const panel = el("div", "v15c-sp-panel");
      const shop = g.shop_items || {};
      const canAct = Boolean(room.is_player && !busy);

      const head = el("div", "v15c-sp-panel-head");
      head.appendChild(el("h3", "v15c-sp-panel-title", `🛒 星港商栈 · 持有 🪙 ${g.player?.gold ?? 0}`));
      const leaveBtn = el("button", "v15c-btn is-primary is-sm", "离开商栈");
      leaveBtn.type = "button";
      leaveBtn.disabled = !canAct;
      leaveBtn.addEventListener("click", () => sendV15Action({ action: "leave_shop" }, "离开商栈失败"));
      head.appendChild(leaveBtn);
      panel.appendChild(head);

      if (Number(shop.discount_pct || 0) > 0) {
        panel.appendChild(el("div", "v15c-sp-relic-tip", `🪙 星辉金币袋生效：全场商品立享 ${100 - shop.discount_pct}% 折扣！`));
      }

      // Cards shelf
      panel.appendChild(el("div", "v15c-opt-label", "星穹卡牌货架"));
      const cGrid = el("div", "v15c-sp-choices-3");
      (shop.cards || []).forEach((card) => {
        const canBuy = canAct && Boolean(card.affordable) && !card.sold;
        const cEl = createSpireCardEl(card, {
          clickable: true,
          playable: canBuy,
          disabled: !canBuy,
          footerText: card.sold ? "已售罄" : `🪙 ${card.price} 金币购买`,
        });
        cEl.addEventListener("click", () => {
          if (!canBuy) return;
          audio.playUiBlip("solve");
          sendV15Action({ action: "buy_card", index: Number(card.index) }, "购买卡牌失败");
        });
        cGrid.appendChild(cEl);
      });
      panel.appendChild(cGrid);

      // Relics & Heal shelf
      panel.appendChild(el("div", "v15c-opt-label", "星穹遗物与补给"));
      const rGrid = el("div", "v15c-sp-shop-relics");
      (shop.relics || []).forEach((rel) => {
        const box = el("div", `v15c-sp-shop-item${rel.sold ? " is-sold" : ""}`);
        box.append(
          el("div", "v15c-sp-node-title", `${rel.icon || "✦"} ${rel.name}`),
          el("div", "v15c-sp-node-sub", rel.desc || "")
        );
        const btn = el("button", "v15c-btn is-gold is-sm", rel.sold ? "已售罄" : `🪙 ${rel.price} 购买`);
        btn.type = "button";
        btn.disabled = !canAct || !rel.affordable || rel.sold;
        btn.addEventListener("click", () => {
          audio.playUiBlip("solve");
          sendV15Action({ action: "buy_relic", index: Number(rel.index) }, "购买遗物失败");
        });
        box.appendChild(btn);
        rGrid.appendChild(box);
      });

      if (shop.heal) {
        const h = shop.heal;
        const hBox = el("div", `v15c-sp-shop-item${h.purchased ? " is-sold" : ""}`);
        hBox.append(
          el("div", "v15c-sp-node-title", "🧪 星露治疗服务"),
          el("div", "v15c-sp-node-sub", `立即回复 ${h.heal_amount} 点生命（满血时不可购买）`)
        );
        const hBtn = el("button", "v15c-btn is-emerald is-sm", h.purchased ? "已享用" : `🪙 ${h.price} 回复生命`);
        hBtn.type = "button";
        hBtn.disabled = !canAct || !h.affordable || h.purchased;
        hBtn.addEventListener("click", () => {
          audio.playUiBlip("solve");
          sendV15Action({ action: "heal_shop" }, "购买治疗失败");
        });
        hBox.appendChild(hBtn);
        rGrid.appendChild(hBox);
      }

      panel.appendChild(rGrid);
      container.appendChild(panel);
    }

    function renderSpireEvent(container, room, g) {
      const ev = g.event_data || {};
      const panel = el("div", "v15c-sp-panel");
      panel.append(
        el("h3", "v15c-sp-panel-title", `✦ 星海奇遇 · ${ev.title || "未知事件"}`),
        el("p", "v15c-sp-panel-desc", ev.desc || "")
      );

      const optsGrid = el("div", "v15c-sp-event-opts");
      const canAct = Boolean(room.is_player && !busy);
      (ev.options || []).forEach((opt, idx) => {
        const btn = el("button", "v15c-sp-event-btn");
        btn.type = "button";
        btn.disabled = !canAct;
        btn.append(
          el("span", "v15c-sp-event-btn-title", opt.label || `选项 ${idx + 1}`),
          el("span", "v15c-sp-event-btn-hint", opt.hint || "")
        );
        btn.addEventListener("click", () => {
          if (!canAct) return;
          audio.playUiBlip("select");
          sendV15Action({ action: "choose_event", option: Number(opt.option ?? idx) }, "选择奇遇选项失败");
        });
        optsGrid.appendChild(btn);
      });
      panel.appendChild(optsGrid);
      container.appendChild(panel);
    }

    function renderSpireFinished(container, g) {
      const stats = g.run_stats || {};
      const panel = el("div", "v15c-sp-panel");
      panel.appendChild(
        el("h3", "v15c-sp-panel-title", g.winner === "human" ? "👑 星穹登顶 · 凯旋战报" : "✦ 星穹远征记录")
      );
      const grid = el("div", "v15c-sp-summary-grid");
      [
        ["星穹总分", String(stats.score ?? 0)],
        ["征服层数", `${stats.floors_cleared ?? 0}/${g.total_floors ?? 12}`],
        ["胜利战斗", `${stats.combats_won ?? 0} 场`],
        ["精英/首领", `${stats.elites_defeated ?? 0} / ${stats.bosses_defeated ?? 0}`],
        ["打出卡牌", `${stats.cards_played ?? 0} 张`],
        ["总计伤害", `${stats.total_damage_dealt ?? 0}`],
        ["收集遗物", `${(g.relics || []).length} 件`],
        ["累计金币", `${stats.gold_earned ?? 0}`],
      ].forEach(([lbl, val]) => {
        const box = el("div", "v15c-pm-stat");
        box.append(el("span", "v15c-pm-stat-lbl", lbl), el("span", "v15c-pm-stat-val is-gold", val));
        grid.appendChild(box);
      });
      panel.appendChild(grid);
      container.appendChild(panel);
    }

    function renderSpireClimb() {
      const room = host.getRoom();
      if (!room || room.game_type !== "spire_climb") return;
      const refs = ensureShell(
        "spire_climb",
        "星穹爬塔 · Starlight Spire Climb",
        "3 幕 12 层星图构筑爬塔 · 24 张星穹卡牌 × 12 件遗物 × 双星协同",
        mountSpireClimbBody
      );
      if (!refs) return;

      const g = room.game;
      const isSetup = room.status === "setup" || !g;
      const sig = `${room.id}:${room.status}:${g?.seq || 0}:${g?.phase || ""}:${spState.selectedTargetIdx}:${spState.showDeck ? 1 : 0}:${spState.selectedRelicId}:${spState.campfireUpgradeOpen ? 1 : 0}:${setupOpts.spire_climb.mode}:${resignConfirm.spire_climb ? 1 : 0}:${busy ? 1 : 0}:${visitorsSig(room)}`;
      if (renderKeys.spire_climb === sig) return;
      renderKeys.spire_climb = sig;

      refs.setupWrap.hidden = !isSetup;
      refs.activeWrap.hidden = isSetup;
      refs.historyBox.hidden = isSetup;

      if (isSetup) {
        spResetLocal();
        refs.finishBar.hidden = true;
        setPills(refs.pillsEl, [
          { text: "Roguelike 构筑爬塔", cls: "is-gold" },
          { text: setupOpts.spire_climb.mode === "coop" ? "双星共攀 (含搭档露米娜)" : "单人孤星攀登", cls: "is-violet" },
        ]);

        refs.setupWrap.replaceChildren();
        const hero = el("div", "v15c-setup-hero");
        hero.append(
          el("h3", "", "✦ 星穹尖塔远征入口"),
          el("p", "", "穿越「星尘外环」「日蚀回廊」「虚空星巅」三大星域，在战斗、精英、营火、商栈与星海奇遇间构筑你的终极牌组，击败第 12 层最终首领虚空星穹龙！")
        );

        const modeGrp = el("div", "v15c-opt-group");
        modeGrp.appendChild(el("div", "v15c-opt-label", "选择攀登模式"));
        const pills = el("div", "v15c-opt-pills");
        [
          ["solo", "⚔ 单人爬塔（纯正构筑挑战）"],
          ["coop", "✦ 双星共攀（星灵搭档「露米娜」每回合自动协同支援！）"],
        ].forEach(([val, lbl]) => {
          const btn = el("button", `v15c-btn is-sm${setupOpts.spire_climb.mode === val ? " is-active" : ""}`, lbl);
          btn.type = "button";
          btn.addEventListener("click", () => {
            setupOpts.spire_climb.mode = val;
            renderKeys.spire_climb = "";
            renderSpireClimb();
          });
          pills.appendChild(btn);
        });
        modeGrp.appendChild(pills);

        const rules = el(
          "div",
          "v15c-setup-rules",
          "初始携「黄铜星盘」遗物（首回合 +1 能量）与 10 张基础星牌。战斗中点击敌人可切换锁定目标，留意敌人头顶的意图预告，合理分配能量格挡与输出！"
        );
        refs.setupWrap.append(hero, modeGrp, rules, buildSetupFooter(room, "spire_climb", "启程攀登星穹"));
        return;
      }

      if (g.phase !== "campfire") spState.campfireUpgradeOpen = false;

      const sp = refs.sp;
      setPills(refs.pillsEl, [
        { text: `第 ${g.act}/${g.acts_total ?? 3} 幕 · ${g.act_name || ""}`, cls: "is-gold" },
        { text: `第 ${g.floor}/${g.total_floors ?? 12} 层`, cls: "is-info" },
        { text: g.mode === "coop" ? "双星共攀" : "单人爬塔", cls: "is-violet" },
      ]);

      sp.statusText.textContent = g.status_text || "请选择下一步行动";
      sp.statusBar.classList.toggle("is-turn", !g.finished);
      sp.resignBtn.hidden = g.finished || !room.is_player;
      sp.resignBtn.textContent = resignConfirm.spire_climb ? "确认撤离？" : "撤离星穹";

      renderSpireHud(sp, g);

      sp.phaseStage.replaceChildren();
      if (g.phase === "map") renderSpireMap(sp.phaseStage, room, g);
      else if (g.phase === "combat") renderSpireCombat(sp.phaseStage, room, g);
      else if (g.phase === "reward") renderSpireReward(sp.phaseStage, room, g);
      else if (g.phase === "campfire") renderSpireCampfire(sp.phaseStage, room, g);
      else if (g.phase === "shop") renderSpireShop(sp.phaseStage, room, g);
      else if (g.phase === "event") renderSpireEvent(sp.phaseStage, room, g);
      else renderSpireFinished(sp.phaseStage, g);

      renderFinishBar(
        refs,
        room,
        g,
        g.winner === "human" ? "👑 征服星穹之巅 · 通关达成！" : "✦ 远征落幕 · 整装再战"
      );
      renderEventsList(refs.historyList, g.combat_log, "远征日志待记录…");
    }

    /* ========================================================================
       Global Keyboard Shortcuts (Attached ONLY while a v15c game is active)
       ======================================================================== */

    function onGlobalKeyDown(ev) {
      const room = host.getRoom();
      const t = room?.game_type;
      if (!t || !V15_C_GAMES.includes(t) || activeMountedGame !== t) return;

      const activeTag = String(document.activeElement?.tagName || "").toUpperCase();
      if (activeTag === "INPUT" || activeTag === "TEXTAREA" || activeTag === "SELECT" || document.activeElement?.isContentEditable) {
        return;
      }

      if (t === "starlight_rhythm" && rhState.playing) {
        if (ev.repeat) return;
        const map = { d: 0, D: 0, f: 1, F: 1, j: 2, J: 2, k: 3, K: 3 };
        if (map[ev.key] !== undefined) {
          ev.preventDefault();
          rhHandleLaneHit(map[ev.key]);
        }
        return;
      }

      if (t === "starlight_echo" && room.status === "active" && !room.game?.finished) {
        if (ev.key >= "1" && ev.key <= "8") {
          ev.preventDefault();
          echoHandleKeyTap(Number(ev.key) - 1);
        } else if (ev.key === "r" || ev.key === "R") {
          ev.preventDefault();
          echoPlaySequenceLocally(room.game?.sequence, room.game?.notes_meta);
        }
        return;
      }

      if (t === "planet_merge" && room.status === "active" && !room.game?.finished) {
        if (ev.key === "ArrowLeft" || ev.key === "a" || ev.key === "A") {
          ev.preventDefault();
          pmState.aimX = clamp(pmState.aimX - 18, PM_LEFT + 18, PM_RIGHT - 18);
          drawPlanetMergeCanvas();
        } else if (ev.key === "ArrowRight" || ev.key === "d" || ev.key === "D") {
          ev.preventDefault();
          pmState.aimX = clamp(pmState.aimX + 18, PM_LEFT + 18, PM_RIGHT - 18);
          drawPlanetMergeCanvas();
        } else if (ev.key === " " || ev.key === "Enter" || ev.key === "ArrowDown") {
          ev.preventDefault();
          pmTriggerDrop(pmState.aimX);
        }
      }
    }

    function onGlobalKeyUp(ev) {
      if (activeMountedGame !== "starlight_rhythm") return;
      const map = { d: 0, D: 0, f: 1, F: 1, j: 2, J: 2, k: 3, K: 3 };
      if (map[ev.key] !== undefined) {
        rhReleaseLane(map[ev.key]);
      }
    }

    /* ========================================================================
       Public Module Contract
       ======================================================================== */

    function resetPerGameTransient() {
      pmResetLocal();
      wcResetLocal();
      echoResetLocal();
      rhResetLocal();
      spResetLocal();
      Object.keys(resignConfirm).forEach((k) => { resignConfirm[k] = false; });
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });
    }

    function stopAllEffects() {
      window.clearTimeout(fxBannerTimer);
      window.clearTimeout(resignTimer);
      window.clearTimeout(wcState.shakeTimer);
      fxBannerTimer = 0;
      resignTimer = 0;
      wcState.shakeTimer = 0;

      if (pmState.rafId) {
        window.cancelAnimationFrame(pmState.rafId);
        pmState.rafId = 0;
      }
      pmState.dragging = false;

      echoClearTimers();
      rhStopLocal();
      audio.suspendQuietly();
      detachKeyListener();
    }

    function redrawActiveCanvas() {
      const t = host.getRoom()?.game_type;
      if (t === "planet_merge") {
        drawPlanetMergeCanvas();
        if (host.getRoom()?.game?.mode === "duel") {
          drawPlanetMergeMiniBot(host.getRoom().game);
        }
      } else if (t === "starlight_rhythm") {
        drawRhythmCanvas();
      }
    }

    function resetLocalState() {
      stopAllEffects();
      activeMountedGame = "";
      mountedRefs = null;
      resetPerGameTransient();
    }

    function render() {
      const room = host.getRoom();
      const t = room?.game_type;
      if (!t || !V15_C_GAMES.includes(t)) {
        if (activeMountedGame) {
          stopAllEffects();
          activeMountedGame = "";
          mountedRefs = null;
        }
        return;
      }
      if (t === "planet_merge") renderPlanetMerge();
      else if (t === "word_connections") renderWordConnections();
      else if (t === "starlight_echo") renderStarlightEcho();
      else if (t === "starlight_rhythm") renderStarlightRhythm();
      else if (t === "spire_climb") renderSpireClimb();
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

  window.GameCompanionV15C = {
    createModule,
    create: createModule,
  };
})();
