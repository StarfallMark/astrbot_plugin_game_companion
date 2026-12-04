(() => {
  "use strict";

  /* ========================================================================
     Game Companion v1.0.0 — 6 Multiplayer Party Arenas & Dramatic Canvas FX
     Werewolf · Avalon · Undercover · Neon UNO · Draw Relay · Starlight Hold'em
     Strict CSP: ZERO inline DOM CSS mutations, ZERO external URLs, 60fps safe
     ======================================================================== */

  const V10_GAMES = [
    "werewolf",
    "avalon",
    "undercover",
    "uno",
    "draw_relay",
    "texas_holdem",
  ];

  const WW_ROLE_LISTS = {
    6: "2 狼人 · 1 预言家 · 1 女巫 · 2 村民",
    7: "2 狼人 · 1 预言家 · 1 女巫 · 3 村民",
    8: "2 狼人 · 1 预言家 · 1 女巫 · 1 猎人 · 3 村民",
    9: "3 狼人 · 1 预言家 · 1 女巫 · 1 猎人 · 3 村民",
  };

  const AV_CONFIG_PREVIEW = {
    5: {
      roles: "正义：梅林、派西维尔、忠臣 ｜ 暗影：莫甘娜、刺客",
      quests: "任务人数：2 · 3 · 2 · 3 · 3",
    },
    6: {
      roles: "正义：梅林、派西维尔、2 忠臣 ｜ 暗影：莫甘娜、刺客",
      quests: "任务人数：2 · 3 · 4 · 3 · 4",
    },
    7: {
      roles: "正义：梅林、派西维尔、2 忠臣 ｜ 暗影：莫甘娜、刺客、爪牙",
      quests: "任务人数：2 · 3 · 3 · 4(需2败) · 4",
    },
    8: {
      roles: "正义：梅林、派西维尔、3 忠臣 ｜ 暗影：莫甘娜、刺客、爪牙",
      quests: "任务人数：3 · 4 · 4 · 5(需2败) · 5",
    },
  };

  const UNO_COLOR_META = {
    red: { label: "绯红", hex: "#f43f5e", glow: "rgba(244, 63, 94, 0.72)", dark: "#9f1239", text: "#ffffff" },
    yellow: { label: "琥珀", hex: "#f59e0b", glow: "rgba(245, 158, 11, 0.72)", dark: "#b45309", text: "#1c1002" },
    green: { label: "翠绿", hex: "#10b981", glow: "rgba(16, 185, 129, 0.72)", dark: "#065f46", text: "#ffffff" },
    blue: { label: "星蓝", hex: "#38bdf8", glow: "rgba(56, 189, 248, 0.74)", dark: "#0369a1", text: "#ffffff" },
    wild: { label: "万用", hex: "#a855f7", glow: "rgba(168, 85, 247, 0.74)", dark: "#4c1d95", text: "#ffffff" },
  };

  const UNO_SYMBOLS = {
    skip: "⊘",
    reverse: "⇄",
    draw2: "+2",
    wild: "✦",
    wild4: "+4",
  };

  const DR_INSPIRATIONS = [
    "戴墨镜骑滑板的橘猫",
    "在火山口吃火锅的企鹅",
    "举着光剑切西瓜的宇航员",
    "被UFO吸走的珍珠奶茶",
    "弹电吉他开演唱会的小幽灵",
    "戴皇冠弹钢琴的青蛙王子",
    "背着火箭去上学的小熊",
    "在彩虹上喝奶茶的羊驼",
    "抱着大西瓜冲浪的柯基",
    "坐热气球环游世界的鲸鱼",
    "用星星钓月亮的太空猫",
    "长出翅膀逃跑的草莓蛋糕",
  ];

  const TH_STREET_LABELS = {
    preflop: "翻牌前",
    flop: "翻牌圈",
    turn: "转牌圈",
    river: "河牌圈",
    showdown: "摊牌时刻",
    finished: "锦标赛收官",
  };

  const WW_PHASE_LABELS = {
    night_act: "黑夜行动",
    night_witch: "女巫回合",
    hunter_shoot: "猎人开枪",
    day_speak: "白天讨论",
    day_vote: "放逐公投",
    finished: "终局复盘",
  };

  const AV_PHASE_LABELS = {
    propose: "队长组队",
    team_vote: "圆桌表决",
    quest: "执行远征",
    assassinate: "刺客狙杀",
    finished: "圆桌收官",
  };

  const DR_STEP_LABELS = {
    prompt: "脑洞出题",
    draw: "灵魂作画",
    guess: "看图猜词",
    cinema: "演变影院",
    finished: "放映结束",
  };

  const AMBIENT_MOTES = Array.from({ length: 42 }, (_, i) => {
    const s1 = Math.sin(i * 127.1 + 311.7) * 43758.5453;
    const s2 = Math.sin(i * 269.5 + 183.3) * 43758.5453;
    const s3 = Math.sin(i * 419.2 + 71.9) * 43758.5453;
    return {
      u: s1 - Math.floor(s1),
      v: s2 - Math.floor(s2),
      r: 0.9 + (s3 - Math.floor(s3)) * 1.9,
      speed: 0.22 + (s3 - Math.floor(s3)) * 0.55,
      phase: (i * 0.87) % (Math.PI * 2),
    };
  });

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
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

  function seatEllipsePos(index, total, cx, cy, rx, ry, startAngle = Math.PI / 2) {
    const n = Math.max(1, total);
    const ang = startAngle + (Math.PI * 2 * index) / n;
    return {
      x: cx + Math.cos(ang) * rx,
      y: cy + Math.sin(ang) * ry,
      angle: ang,
    };
  }

  function shortName(name, maxLen = 7) {
    const s = String(name || "").trim();
    if (!s) return "玩家";
    return s.length > maxLen ? `${s.slice(0, maxLen - 1)}…` : s;
  }

  function renderHistoryItems(el, events, emptyText) {
    if (!el) return;
    el.replaceChildren();
    const list = Array.isArray(events) ? events.slice(-8).reverse() : [];
    if (!list.length) {
      const span = document.createElement("span");
      span.className = "v10-sub-meta";
      span.textContent = emptyText;
      el.appendChild(span);
      return;
    }
    list.forEach((ev) => {
      const txt = typeof ev === "string" ? ev : (ev?.text || "");
      if (!txt) return;
      const item = document.createElement("div");
      item.className = "v10-history-item";
      item.textContent = txt;
      el.appendChild(item);
    });
  }

  function renderStrokesToCanvas(canvas, strokes, isLight) {
    const W = 520;
    const H = 360;
    const ctx = prepCanvas(canvas, W, H);
    if (!ctx) return;

    // Warm gallery paper canvas backdrop
    ctx.fillStyle = isLight ? "#fffdf9" : "#faf7f0";
    ctx.fillRect(0, 0, W, H);

    // Subtle sketchbook drafting border
    ctx.strokeStyle = "rgba(30, 41, 59, 0.08)";
    ctx.lineWidth = 1;
    ctx.strokeRect(10, 10, W - 20, H - 20);

    const list = Array.isArray(strokes) ? strokes : [];
    if (!list.length) {
      ctx.fillStyle = "rgba(100, 116, 139, 0.42)";
      ctx.font = '600 15px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("在此挥洒你的灵魂笔触…", W / 2, H / 2);
      return;
    }

    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    list.forEach((stroke) => {
      const pts = Array.isArray(stroke?.points) ? stroke.points : [];
      if (!pts.length) return;
      ctx.strokeStyle = String(stroke.color || "#1e293b");
      ctx.lineWidth = clamp(Number(stroke.width || 5), 1.5, 24);
      ctx.beginPath();
      const x0 = Number(pts[0][0] ?? pts[0].x ?? 0);
      const y0 = Number(pts[0][1] ?? pts[0].y ?? 0);
      ctx.moveTo(x0, y0);
      if (pts.length === 1) {
        ctx.lineTo(x0 + 0.5, y0 + 0.5);
      } else {
        for (let i = 1; i < pts.length; i += 1) {
          const px = Number(pts[i - 1][0] ?? pts[i - 1].x ?? 0);
          const py = Number(pts[i - 1][1] ?? pts[i - 1].y ?? 0);
          const cx = Number(pts[i][0] ?? pts[i].x ?? 0);
          const cy = Number(pts[i][1] ?? pts[i].y ?? 0);
          const mx = (px + cx) / 2;
          const my = (py + cy) / 2;
          ctx.quadraticCurveTo(px, py, mx, my);
        }
        const last = pts[pts.length - 1];
        ctx.lineTo(Number(last[0] ?? last.x ?? 0), Number(last[1] ?? last.y ?? 0));
      }
      ctx.stroke();
    });
  }

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let defaultsRoomId = "";
    const backdropCache = new Map();

    // Shared particle pools & transient FX banners
    const fxParticles = {
      werewolf: [],
      avalon: [],
      uno: [],
      texas_holdem: [],
    };
    const lastFxId = {
      werewolf: 0,
      avalon: 0,
      undercover: 0,
      uno: 0,
      draw_relay: 0,
      texas_holdem: 0,
    };
    const bannerTimers = {};

    // Per-game lobby options (persisted across renders within room)
    const lobbyOpts = {
      werewolf: { fill_ai: true, target_players: 6, preset: "6p_fast", ai_speech_mode: "llm" },
      avalon: { fill_ai: true, target_players: 5 },
      undercover: { fill_ai: true, target_players: 5, category: "random", include_blank: false, ai_speech_mode: "llm" },
      uno: { fill_ai: true, target_players: 4, stack_draw: true },
      draw_relay: { fill_ai: true, target_players: 4, total_steps: 0 },
      texas_holdem: { fill_ai: true, target_players: 4, starting_chips: 1000, max_hands: 8 },
    };

    // Scalar render-diff keys (eliminates 1s-poll flicker!)
    const renderKeys = {
      werewolf: "",
      avalon: "",
      undercover: "",
      uno: "",
      draw_relay: "",
      texas_holdem: "",
    };

    // Per-game local UI state
    let wwRoleFlipped = false;
    let wwSelectedTarget = "";
    let wwHoverSeat = "";
    let wwSeatHitboxes = [];

    let avRoleFlipped = false;
    let avSelectedTeam = [];
    let avSelectedTarget = "";
    let avHoverSeat = "";
    let avSeatHitboxes = [];

    let ucWordRevealed = false;
    let ucSelectedTarget = "";

    let unoPendingWildCardId = "";
    let unoRingAngle = 0;
    let unoSpinBoost = 0;
    let unoLastTick = 0;
    let unoDrawPileBox = null;
    let unoShakeTimer = 0;

    let drStepKey = "";
    let drStrokes = [];
    let drActiveStroke = null;
    let drColor = "#1e293b";
    let drWidth = 6;
    let drAutoTimer = 0;
    let drAutoPlaying = false;
    let drLastViewKey = "";
    let drLastCinemaKey = "";
    let drLocalChainIdx = 0;
    let drLocalStepIdx = 0;

    let thRaiseInitKey = "";
    let thRaiseVal = 40;

    function getSfx() {
      return host.soundFX || host.SoundFX || {};
    }

    function getTheme() {
      return typeof host.getTheme === "function" ? host.getTheme() : "dark";
    }

    function isLite() {
      return Boolean(typeof host.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function getCachedBackdrop(key, logicalW, logicalH, painter) {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const fullKey = `${key}:${getTheme()}:${isLite() ? "lite" : "full"}:${dpr}`;
      const existing = backdropCache.get(fullKey);
      if (existing) return existing;
      if (backdropCache.size > 24) backdropCache.clear();
      const off = document.createElement("canvas");
      off.width = Math.round(logicalW * dpr);
      off.height = Math.round(logicalH * dpr);
      const octx = off.getContext("2d");
      if (octx) {
        octx.setTransform(dpr, 0, 0, dpr, 0, 0);
        painter(octx, logicalW, logicalH, getTheme() === "light", isLite());
      }
      backdropCache.set(fullKey, off);
      return off;
    }

    function spawnParticles(gameKey, cx, cy, palette, count = 24, speedMin = 1.6, speedMax = 4.8) {
      if (isLite()) return;
      const pool = fxParticles[gameKey];
      if (!pool) return;
      const now = performance.now();
      for (let i = 0; i < count; i += 1) {
        const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.45;
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        pool.push({
          x: cx + (Math.random() - 0.5) * 14,
          y: cy + (Math.random() - 0.5) * 14,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          r: 2.2 + Math.random() * 3.4,
          color: palette[i % palette.length],
          born: now,
          life: 620 + Math.random() * 480,
        });
      }
      ensureRaf();
    }

    function drawAndTickParticles(ctx, gameKey, now) {
      const pool = fxParticles[gameKey];
      if (!pool || !pool.length) return;
      for (let i = pool.length - 1; i >= 0; i -= 1) {
        const p = pool[i];
        const age = (now - p.born) / p.life;
        if (age >= 1) {
          pool.splice(i, 1);
          continue;
        }
        p.vx *= 0.96;
        p.vy *= 0.96;
        p.x += p.vx;
        p.y += p.vy;
        ctx.save();
        ctx.globalAlpha = Math.max(0, 1 - age);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * (1 - age * 0.4), 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }

    function flashBanner(elementId, text, extraClass = "", durationMs = 2600) {
      const el = document.getElementById(elementId);
      if (!el || !text) return;
      window.clearTimeout(bannerTimers[elementId]);
      el.textContent = text;
      el.classList.remove("is-day");
      if (extraClass) el.classList.add(extraClass);
      el.hidden = false;
      bannerTimers[elementId] = window.setTimeout(() => {
        el.hidden = true;
      }, durationMs);
    }

    async function sendAction(gameType, payload, toastErrPrefix = "操作失败") {
      if (busy) return null;
      const token = host.getVisitorToken();
      if (!token) {
        host.showToast("尚未获取访客身份，请稍候重试");
        return null;
      }
      busy = true;
      try {
        const data = await host.request("POST", `${gameType}/action`, {
          visitor_token: token,
          ...payload,
        });
        if (data?.room) {
          host.setRoom(data.room);
          host.render();
        }
        return data;
      } catch (err) {
        host.showToast(err?.message || toastErrPrefix);
        return null;
      } finally {
        busy = false;
      }
    }

    async function claimSeatFromLobby() {
      if (busy) return;
      const room = host.getRoom();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host.showToast("请先在 QQ 中发送右侧绑定令牌以确认身份");
        return;
      }
      busy = true;
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken(),
        });
        if (data?.room) {
          host.setRoom(data.room);
          host.render();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
        getSfx().chime?.();
        host.showToast("已成功入座玩家席！");
      } catch (err) {
        host.showToast(err?.message || "加入玩家席失败");
      } finally {
        busy = false;
      }
    }

    function syncPartyDefaults(room) {
      if (!room || room.room_id === defaultsRoomId) return;
      defaultsRoomId = room.room_id || "room";
      const d = room.party_defaults || {};
      if (d.werewolf_default_preset === "9p_std") {
        lobbyOpts.werewolf.preset = "9p_std";
        lobbyOpts.werewolf.target_players = 9;
      } else if (d.werewolf_default_preset === "6p_fast") {
        lobbyOpts.werewolf.preset = "6p_fast";
        lobbyOpts.werewolf.target_players = 6;
      }
      if (d.werewolf_ai_speech_mode === "rule" || d.werewolf_ai_speech_mode === "llm") {
        lobbyOpts.werewolf.ai_speech_mode = d.werewolf_ai_speech_mode;
      }
      if (d.undercover_ai_speech_mode === "rule" || d.undercover_ai_speech_mode === "llm") {
        lobbyOpts.undercover.ai_speech_mode = d.undercover_ai_speech_mode;
      }
      if (typeof d.uno_stack_draw === "boolean") {
        lobbyOpts.uno.stack_draw = d.uno_stack_draw;
      }
      if ([500, 1000, 2000].includes(Number(d.texas_holdem_starting_chips))) {
        lobbyOpts.texas_holdem.starting_chips = Number(d.texas_holdem_starting_chips);
      }
      if ([6, 8, 12].includes(Number(d.texas_holdem_max_hands))) {
        lobbyOpts.texas_holdem.max_hands = Number(d.texas_holdem_max_hands);
      }
    }

    function buildLobbyStartPayload(gameType) {
      const opts = { ...lobbyOpts[gameType] };
      if (gameType === "undercover") {
        const civ = document.getElementById("ucCustomCiv")?.value?.trim() || "";
        const uc = document.getElementById("ucCustomUc")?.value?.trim() || "";
        if (civ) opts.custom_civilian_word = civ;
        if (uc) opts.custom_undercover_word = uc;
      }
      return {
        action: "start",
        ...opts,
        options: opts,
      };
    }

    function getStartPayload(gameType) {
      if (!V10_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      if (gameType === "undercover") {
        const civ = document.getElementById("ucCustomCiv")?.value?.trim() || "";
        const uc = document.getElementById("ucCustomUc")?.value?.trim() || "";
        if (civ) opts.custom_civilian_word = civ;
        if (uc) opts.custom_undercover_word = uc;
      }
      return { options: opts };
    }

    function renderLobbySeats(seatsEl, countEl, joinBtn, startBtn, room, gameType, minPlayers) {
      const visitors = Array.isArray(room.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);
      const opts = lobbyOpts[gameType];
      const target = Number(opts.target_players || minPlayers);
      const aiCount = opts.fill_ai ? Math.max(0, target - seated.length) : 0;

      if (countEl) {
        countEl.textContent = opts.fill_ai
          ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
          : `${seated.length} 位真人入座（需至少 ${minPlayers} 人）`;
      }

      if (seatsEl) {
        seatsEl.replaceChildren();
        seated.forEach((v, idx) => {
          const chip = document.createElement("span");
          chip.className = `v10-seat-chip${idx === 0 ? " is-host" : ""}`;
          const av = document.createElement("span");
          av.className = "v10-seat-avatar";
          av.textContent = idx === 0 ? "♛" : String(v.number || idx + 1);
          const lbl = document.createElement("span");
          lbl.textContent = v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`;
          chip.append(av, lbl);
          seatsEl.appendChild(chip);
        });
        for (let i = 0; i < aiCount; i += 1) {
          const chip = document.createElement("span");
          chip.className = "v10-seat-chip is-ai";
          const av = document.createElement("span");
          av.className = "v10-seat-avatar";
          av.textContent = "AI";
          const lbl = document.createElement("span");
          lbl.textContent = i === 0
            ? `${(host.botDisplayName?.() || host.botName?.() || "星澜")} · 伴游 AI`
            : `派对 AI #${i + 1}`;
          chip.append(av, lbl);
          seatsEl.appendChild(chip);
        }
        if (!seated.length && !aiCount) {
          const empty = document.createElement("span");
          empty.className = "v10-sub-meta";
          empty.textContent = "等待第一位玩家入座…";
          seatsEl.appendChild(empty);
        }
      }

      if (joinBtn) {
        const cap = Number(room.player_capacity || 8);
        const full = cap > 0 && seated.length >= cap;
        joinBtn.hidden = Boolean(room.is_player || room.admin_room);
        joinBtn.disabled = busy || full || !room.player_confirmed;
      }

      if (startBtn) {
        const enoughPlayers = opts.fill_ai || seated.length >= minPlayers;
        startBtn.disabled = busy || !room.is_player || !enoughPlayers;
      }
    }

    function syncToggleBtn(btn, isOn, onText = "已开启", offText = "未开启") {
      if (!btn) return;
      btn.dataset.on = isOn ? "true" : "false";
      const pill = btn.querySelector(".v10-toggle-pill");
      if (pill) pill.textContent = isOn ? onText : offText;
    }

    function lobbyVisitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room.is_player ? 1 : 0}:${room.player_confirmed ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    /* ======================================================================
       GAME 31: 《月影狼人杀》 (Werewolf)
       ====================================================================== */

    function drawWerewolfCanvas(now) {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = document.getElementById("wwCanvas");
      if (!canvas || room?.game_type !== "werewolf" || !g) return;

      const W = 640;
      const H = 440;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isNight = g.phase === "night_act" || g.phase === "night_witch";
      const isLight = getTheme() === "light";
      const lite = isLite();

      // 1. Blit cached stone courtyard backdrop
      const bg = getCachedBackdrop(`ww:${isNight ? "night" : "day"}`, W, H, (bctx, bw, bh, light) => {
        const grad = bctx.createRadialGradient(bw / 2, bh * 0.48, 28, bw / 2, bh * 0.5, bw * 0.62);
        if (isNight) {
          if (light) {
            grad.addColorStop(0, "#2c223c");
            grad.addColorStop(0.6, "#1f1d34");
            grad.addColorStop(1, "#161626");
          } else {
            grad.addColorStop(0, "#1d1022");
            grad.addColorStop(0.58, "#0e1020");
            grad.addColorStop(1, "#070912");
          }
        } else if (light) {
          grad.addColorStop(0, "#f9f1e1");
          grad.addColorStop(0.62, "#ebe2d2");
          grad.addColorStop(1, "#dad1c2");
        } else {
          grad.addColorStop(0, "#241b14");
          grad.addColorStop(0.6, "#14141c");
          grad.addColorStop(1, "#0b0d14");
        }
        bctx.fillStyle = grad;
        bctx.fillRect(0, 0, bw, bh);

        // Engraved concentric village courtyard circles
        bctx.save();
        bctx.strokeStyle = isNight ? "rgba(244, 63, 94, 0.16)" : (light ? "rgba(154, 98, 8, 0.22)" : "rgba(245, 158, 11, 0.2)");
        bctx.lineWidth = 1.4;
        bctx.beginPath();
        bctx.ellipse(bw / 2, bh * 0.51, 240, 152, 0, 0, Math.PI * 2);
        bctx.stroke();

        bctx.setLineDash([6, 8]);
        bctx.beginPath();
        bctx.ellipse(bw / 2, bh * 0.51, 168, 106, 0, 0, Math.PI * 2);
        bctx.stroke();
        bctx.setLineDash([]);

        // Compass tick notches
        for (let i = 0; i < 24; i += 1) {
          const a = (Math.PI * 2 * i) / 24;
          bctx.beginPath();
          bctx.moveTo(bw / 2 + Math.cos(a) * 162, bh * 0.51 + Math.sin(a) * 102);
          bctx.lineTo(bw / 2 + Math.cos(a) * 172, bh * 0.51 + Math.sin(a) * 109);
          bctx.stroke();
        }
        bctx.restore();
      });
      ctx.drawImage(bg, 0, 0, W, H);

      const cx = W / 2;
      const cy = H * 0.51;

      // 2. Ambient drifting mist / embers
      if (!lite) {
        const t = now * 0.001;
        AMBIENT_MOTES.forEach((m, idx) => {
          const mx = (m.u * W + Math.sin(t * m.speed + m.phase) * 18 + W) % W;
          const my = isNight
            ? (m.v * H + Math.cos(t * m.speed * 0.7 + m.phase) * 14 + H) % H
            : ((m.v * H - t * 18 * m.speed) % H + H) % H;
          const alpha = 0.16 + 0.22 * Math.sin(t * 2.1 + m.phase);
          ctx.fillStyle = isNight
            ? (idx % 3 === 0 ? `rgba(251, 113, 133, ${alpha})` : `rgba(196, 181, 253, ${alpha * 0.8})`)
            : `rgba(251, 191, 36, ${alpha})`;
          ctx.beginPath();
          ctx.arc(mx, my, m.r, 0, Math.PI * 2);
          ctx.fill();
        });
      }

      // 3. Centerpiece: Blood Moon (night) or Campfire Sun (day)
      const pulse = lite ? 0 : Math.sin(now * 0.003) * 4;
      ctx.save();
      const coreGlow = ctx.createRadialGradient(cx, cy, 10, cx, cy, 88 + pulse);
      if (isNight) {
        coreGlow.addColorStop(0, "rgba(244, 63, 94, 0.52)");
        coreGlow.addColorStop(0.52, "rgba(190, 18, 60, 0.18)");
        coreGlow.addColorStop(1, "rgba(190, 18, 60, 0)");
      } else {
        coreGlow.addColorStop(0, "rgba(251, 191, 36, 0.52)");
        coreGlow.addColorStop(0.55, "rgba(245, 158, 11, 0.16)");
        coreGlow.addColorStop(1, "rgba(245, 158, 11, 0)");
      }
      ctx.fillStyle = coreGlow;
      ctx.beginPath();
      ctx.arc(cx, cy, 92 + pulse, 0, Math.PI * 2);
      ctx.fill();

      // Moon / Sun disc
      const orbR = 38;
      const orbGrad = ctx.createRadialGradient(cx - 10, cy - 10, 4, cx, cy, orbR);
      if (isNight) {
        orbGrad.addColorStop(0, "#fda4af");
        orbGrad.addColorStop(0.52, "#e11d48");
        orbGrad.addColorStop(1, "#4c0519");
      } else {
        orbGrad.addColorStop(0, "#fef3c7");
        orbGrad.addColorStop(0.55, "#f59e0b");
        orbGrad.addColorStop(1, "#b45309");
      }
      ctx.fillStyle = orbGrad;
      ctx.beginPath();
      ctx.arc(cx, cy, orbR, 0, Math.PI * 2);
      ctx.fill();

      if (isNight) {
        // Moon craters
        ctx.fillStyle = "rgba(76, 5, 25, 0.28)";
        [[cx - 11, cy - 8, 7], [cx + 12, cy + 5, 9], [cx - 3, cy + 14, 5]].forEach(([x, y, r]) => {
          ctx.beginPath();
          ctx.arc(x, y, r, 0, Math.PI * 2);
          ctx.fill();
        });
      } else {
        // Sun rays
        ctx.strokeStyle = "rgba(251, 191, 36, 0.65)";
        ctx.lineWidth = 2;
        const spin = lite ? 0 : now * 0.0004;
        for (let i = 0; i < 12; i += 1) {
          const a = spin + (Math.PI * 2 * i) / 12;
          ctx.beginPath();
          ctx.moveTo(cx + Math.cos(a) * (orbR + 6), cy + Math.sin(a) * (orbR + 6));
          ctx.lineTo(cx + Math.cos(a) * (orbR + 15), cy + Math.sin(a) * (orbR + 15));
          ctx.stroke();
        }
      }

      ctx.fillStyle = "#ffffff";
      ctx.font = '800 13px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(`第 ${g.round || 1} ${isNight ? "夜" : "日"}`, cx, cy - 5);
      ctx.font = '700 11px "PingFang SC", sans-serif';
      ctx.fillStyle = isNight ? "#ffe4e6" : "#fffbeb";
      ctx.fillText(WW_PHASE_LABELS[g.phase] || "", cx, cy + 12);
      ctx.restore();

      // 4. Compute seat coordinates
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const posById = new Map();
      const hitboxes = [];
      seats.forEach((seat, idx) => {
        const pos = seatEllipsePos(idx, seats.length, cx, cy, 232, 148, -Math.PI / 2);
        posById.set(seat.seat_id, pos);
        hitboxes.push({ seat, x: pos.x, y: pos.y, r: 30 });
      });
      wwSeatHitboxes = hitboxes;

      // 5. Active Speaker Golden Spotlight Beam during day_speak
      const speeches = Array.isArray(g.speeches_this_round) ? g.speeches_this_round : [];
      if (g.phase === "day_speak" && speeches.length) {
        const latest = speeches[speeches.length - 1];
        const sp = posById.get(latest.seat_id);
        if (sp) {
          ctx.save();
          const ang = Math.atan2(sp.y - cy, sp.x - cx);
          const dist = Math.hypot(sp.x - cx, sp.y - cy);
          const coneGrad = ctx.createRadialGradient(cx, cy, 24, cx, cy, dist + 20);
          coneGrad.addColorStop(0, "rgba(251, 191, 36, 0.28)");
          coneGrad.addColorStop(1, "rgba(251, 191, 36, 0.02)");
          ctx.fillStyle = coneGrad;
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.arc(cx, cy, dist + 14, ang - 0.19, ang + 0.19);
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }
      }

      // 6. Animated Vote Arrows from last_vote_tally!
      const tally = Array.isArray(g.last_vote_tally) ? g.last_vote_tally : [];
      if (tally.length && (g.phase === "day_vote" || g.phase === "night_act" || g.phase === "finished" || g.phase === "hunter_shoot")) {
        const travel = lite ? 0.55 : ((now * 0.0009) % 1);
        tally.forEach((entry) => {
          const from = posById.get(entry.voter_seat_id);
          const to = posById.get(entry.target_seat_id);
          if (!from || !to) return;
          const midX = (from.x + to.x) * 0.5 + (cx - (from.x + to.x) * 0.5) * 0.34;
          const midY = (from.y + to.y) * 0.5 + (cy - (from.y + to.y) * 0.5) * 0.34;
          ctx.save();
          ctx.strokeStyle = "rgba(245, 158, 11, 0.48)";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(from.x, from.y);
          ctx.quadraticCurveTo(midX, midY, to.x, to.y);
          ctx.stroke();

          // Traveling spark bead along quadratic Bézier
          const u = 1 - travel;
          const bx = u * u * from.x + 2 * u * travel * midX + travel * travel * to.x;
          const by = u * u * from.y + 2 * u * travel * midY + travel * travel * to.y;
          ctx.fillStyle = "#fde047";
          ctx.beginPath();
          ctx.arc(bx, by, 3.6, 0, Math.PI * 2);
          ctx.fill();

          // Arrowhead near target edge
          const tEnd = 0.84;
          const ue = 1 - tEnd;
          const ax = ue * ue * from.x + 2 * ue * tEnd * midX + tEnd * tEnd * to.x;
          const ay = ue * ue * from.y + 2 * ue * tEnd * midY + tEnd * tEnd * to.y;
          const dx = 2 * ue * (midX - from.x) + 2 * tEnd * (to.x - midX);
          const dy = 2 * ue * (midY - from.y) + 2 * tEnd * (to.y - midY);
          const hAng = Math.atan2(dy, dx);
          ctx.fillStyle = "#f59e0b";
          ctx.beginPath();
          ctx.moveTo(ax, ay);
          ctx.lineTo(ax - Math.cos(hAng - 0.45) * 9, ay - Math.sin(hAng - 0.45) * 9);
          ctx.lineTo(ax - Math.cos(hAng + 0.45) * 9, ay - Math.sin(hAng + 0.45) * 9);
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        });
      }

      // 7. Draw Seat Medallions
      const intel = g.my_intel || {};
      const validTargets = new Set(Array.isArray(intel.valid_targets) ? intel.valid_targets : []);
      const wolfTeammates = new Set(
        wwRoleFlipped && Array.isArray(intel.wolf_teammates)
          ? intel.wolf_teammates.map((w) => w.seat_id)
          : [],
      );
      const victimId = wwRoleFlipped ? intel.tonight_victim_seat_id : null;
      const votedSet = new Set(Array.isArray(g.voted_seat_ids) ? g.voted_seat_ids : []);
      const readySet = new Set(Array.isArray(g.ready_vote_seat_ids) ? g.ready_vote_seat_ids : []);
      const latestSpeakerId = speeches.length ? speeches[speeches.length - 1].seat_id : "";

      seats.forEach((seat) => {
        const pos = posById.get(seat.seat_id);
        if (!pos) return;
        const isMe = seat.seat_id === g.viewer_seat_id;
        const isSelected = seat.seat_id === wwSelectedTarget;
        const isHover = seat.seat_id === wwHoverSeat && validTargets.has(seat.seat_id);
        const isTargetable = validTargets.has(seat.seat_id);
        const r = 24;

        ctx.save();
        // Selected pulsing crimson crosshair
        if (isSelected || isHover) {
          const rot = lite ? 0 : now * 0.0022;
          const cr = r + 9 + (lite ? 0 : Math.sin(now * 0.006) * 2.5);
          ctx.strokeStyle = isSelected ? "#f43f5e" : "#fbbf24";
          ctx.lineWidth = isSelected ? 2.6 : 1.8;
          ctx.beginPath();
          ctx.arc(pos.x, pos.y, cr, 0, Math.PI * 2);
          ctx.stroke();
          for (let k = 0; k < 4; k += 1) {
            const a = rot + (k * Math.PI) / 2;
            ctx.beginPath();
            ctx.moveTo(pos.x + Math.cos(a) * (cr - 5), pos.y + Math.sin(a) * (cr - 5));
            ctx.lineTo(pos.x + Math.cos(a) * (cr + 6), pos.y + Math.sin(a) * (cr + 6));
            ctx.stroke();
          }
        }

        // Medallion body
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, r, 0, Math.PI * 2);
        if (!seat.alive) {
          ctx.fillStyle = "rgba(30, 34, 44, 0.78)";
        } else if (isMe) {
          ctx.fillStyle = "#114637";
        } else if (wolfTeammates.has(seat.seat_id)) {
          ctx.fillStyle = "#4c0d22";
        } else {
          ctx.fillStyle = isNight ? "#182236" : (isLight ? "#ffffff" : "#1c2836");
        }
        ctx.fill();

        // Status border ring
        ctx.lineWidth = isMe || isSelected ? 3 : 2;
        if (!seat.alive) {
          ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
        } else if (victimId && victimId === seat.seat_id) {
          ctx.strokeStyle = "#f43f5e";
        } else if (seat.seat_id === latestSpeakerId && g.phase === "day_speak") {
          ctx.strokeStyle = "#fbbf24";
        } else if (isMe) {
          ctx.strokeStyle = "#22c58b";
        } else if (isTargetable) {
          ctx.strokeStyle = "rgba(251, 191, 36, 0.72)";
        } else {
          ctx.strokeStyle = "rgba(148, 198, 178, 0.36)";
        }
        ctx.stroke();

        // Seat number inside orb
        ctx.fillStyle = !seat.alive
          ? "#94a3b8"
          : (isLight && !isNight && !isMe && !wolfTeammates.has(seat.seat_id) ? "#16231d" : "#eef5f1");
        ctx.font = '800 15px "JetBrains Mono", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(seat.alive ? `${seat.seat_number}` : "✕", pos.x, pos.y + 1);

        // Name plate below medallion
        const tag = shortName(seat.name, 6);
        const pillW = Math.max(66, tag.length * 11 + 14);
        roundRectPath(ctx, pos.x - pillW / 2, pos.y + r + 5, pillW, 20, 10);
        ctx.fillStyle = isLight && !isNight ? "rgba(255, 255, 255, 0.9)" : "rgba(8, 14, 22, 0.86)";
        ctx.fill();
        ctx.strokeStyle = isMe ? "rgba(34, 197, 139, 0.65)" : "rgba(148, 198, 178, 0.24)";
        ctx.lineWidth = 1;
        ctx.stroke();

        ctx.fillStyle = isLight && !isNight ? "#16231d" : "#eef5f1";
        ctx.font = '700 11px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(tag, pos.x, pos.y + r + 15);

        // Top micro-badge (Role on finish, or Voted / Ready / Victim / Hunter)
        let topTag = "";
        let topCol = "#f59e0b";
        if (g.finished && seat.role_revealed) {
          topTag = seat.role_label;
          topCol = seat.faction === "wolves" ? "#f43f5e" : "#22c58b";
        } else if (g.pending_hunter_seat_id === seat.seat_id) {
          topTag = "猎人开枪";
          topCol = "#f43f5e";
        } else if (victimId && victimId === seat.seat_id) {
          topTag = "今晚遇袭";
          topCol = "#f43f5e";
        } else if (g.phase === "day_vote" && votedSet.has(seat.seat_id)) {
          topTag = "已投票";
          topCol = "#22c58b";
        } else if (g.phase === "day_speak" && readySet.has(seat.seat_id)) {
          topTag = "待投票";
          topCol = "#38bdf8";
        } else if (!seat.alive) {
          topTag = "已出局";
          topCol = "#64748b";
        } else if (isMe) {
          topTag = "我";
          topCol = "#22c58b";
        }
        if (topTag) {
          const tw = Math.max(38, topTag.length * 10 + 12);
          roundRectPath(ctx, pos.x - tw / 2, pos.y - r - 21, tw, 17, 8);
          ctx.fillStyle = topCol;
          ctx.fill();
          ctx.fillStyle = "#ffffff";
          ctx.font = '800 10px "PingFang SC", sans-serif';
          ctx.fillText(topTag, pos.x, pos.y - r - 12);
        }

        ctx.restore();
      });

      drawAndTickParticles(ctx, "werewolf", now);
    }

    function handleWerewolfFx(g) {
      const fx = g?.last_fx;
      if (!fx || !fx.id || fx.id === lastFxId.werewolf) return;
      lastFxId.werewolf = fx.id;
      const sfx = getSfx();
      if (fx.kind === "night_fall") {
        flashBanner("wwPhaseBanner", `第 ${fx.round || g.round} 夜降临 · 月影暗涌`);
        spawnParticles("werewolf", 320, 224, ["#f43f5e", "#a78bfa", "#fda4af"], 26);
        sfx.check?.();
      } else if (fx.kind === "dawn_peace") {
        flashBanner("wwPhaseBanner", "天亮了 · 昨夜是平安夜！", "is-day");
        spawnParticles("werewolf", 320, 224, ["#22c58b", "#fde68a", "#38bdf8"], 28);
        sfx.chime?.();
      } else if (fx.kind === "dawn_kill") {
        flashBanner("wwPhaseBanner", "天亮了 · 昨夜有人倒下…", "is-day");
        spawnParticles("werewolf", 320, 224, ["#f43f5e", "#f59e0b"], 26);
        sfx.bust?.();
      } else if (fx.kind === "hunter_trigger" || fx.kind === "hunter_shoot") {
        flashBanner("wwPhaseBanner", fx.kind === "hunter_shoot" ? `猎人扣动扳机带走 ${fx.target_name || ""}！` : "猎人临终拔枪！");
        spawnParticles("werewolf", 320, 224, ["#f43f5e", "#fbbf24", "#ffffff"], 34, 2.4, 6.2);
        sfx.capture?.();
      } else if (fx.kind === "exile") {
        flashBanner("wwPhaseBanner", `${fx.name || "玩家"} 被公投放逐出局！`, "is-day");
        spawnParticles("werewolf", 320, 224, ["#f59e0b", "#f43f5e"], 24);
        sfx.capture?.();
      } else if (fx.kind === "game_over") {
        flashBanner("wwPhaseBanner", fx.winner_label || g.winner_label || "月影狼人杀终局！", "is-day", 3800);
        if (g.winner === g.my_intel?.faction) {
          host.celebrate?.("victory");
          sfx.win?.();
        }
      }
    }

    function renderWerewolf() {
      const room = host.getRoom();
      if (room?.game_type !== "werewolf") return;
      syncPartyDefaults(room);

      const stage = document.getElementById("werewolfStage");
      const lobby = document.getElementById("wwLobby");
      const arena = document.getElementById("wwArena");
      const g = room.game;
      const inLobby = !g || room.status === "setup";

      const key = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.werewolf)}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${g.ai_speech_mode}:${g.ai_speeches_pending ? 1 : 0}:${wwRoleFlipped ? 1 : 0}:${wwSelectedTarget}:${busy ? 1 : 0}`;
      if (key === renderKeys.werewolf) return;
      renderKeys.werewolf = key;

      const phasePill = document.getElementById("wwPhasePill");
      const alivePill = document.getElementById("wwAlivePill");
      const modeToggle = document.getElementById("wwSpeechModeToggle");
      const modeLabel = document.getElementById("wwSpeechModeLabel");

      if (inLobby) {
        stage.dataset.wwPhase = "lobby";
        lobby.hidden = false;
        arena.hidden = true;
        phasePill.textContent = "派对大厅";
        alivePill.textContent = `${lobbyOpts.werewolf.target_players} 人局`;
        modeToggle.hidden = true;

        syncToggleBtn(document.getElementById("wwOptFillAi"), lobbyOpts.werewolf.fill_ai);
        document.querySelectorAll("[data-ww-preset]").forEach((btn) => {
          btn.classList.toggle("is-active", btn.dataset.wwPreset === lobbyOpts.werewolf.preset);
        });
        document.querySelectorAll("[data-ww-count]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.wwCount) === Number(lobbyOpts.werewolf.target_players));
        });
        document.querySelectorAll("[data-ww-speech]").forEach((btn) => {
          btn.classList.toggle("is-active", btn.dataset.wwSpeech === lobbyOpts.werewolf.ai_speech_mode);
        });
        const preview = document.getElementById("wwLobbyRoles");
        if (preview) {
          preview.textContent = `当前板子配置：${WW_ROLE_LISTS[lobbyOpts.werewolf.target_players] || WW_ROLE_LISTS[6]}`;
        }
        renderLobbySeats(
          document.getElementById("wwLobbySeats"),
          document.getElementById("wwLobbySeatCount"),
          document.getElementById("wwJoinBtn"),
          document.getElementById("wwStartBtn"),
          room,
          "werewolf",
          6,
        );
        host.icons();
        return;
      }

      lobby.hidden = true;
      arena.hidden = false;
      stage.dataset.wwPhase = g.phase || "night_act";
      handleWerewolfFx(g);

      phasePill.textContent = `第 ${g.round || 1} 轮 · ${WW_PHASE_LABELS[g.phase] || g.phase}`;
      alivePill.textContent = `存活 ${g.living_count ?? 0}/${g.total_count ?? 0}`;
      modeToggle.hidden = Boolean(g.finished);
      modeToggle.dataset.mode = g.ai_speech_mode || "llm";
      modeLabel.textContent = g.ai_speech_mode === "rule" ? "0-Token 规则发言" : "LLM 自然发言";

      const spot = document.getElementById("wwSpotlight");
      spot.className = `v10-spotlight${g.phase === "night_act" || g.phase === "hunter_shoot" ? " is-urgent" : g.phase === "finished" ? " is-gold" : ""}`;
      document.getElementById("wwStatusText").textContent = g.summary || "月影村庄对局进行中…";

      // Anti-peek Tarot Role Card
      const intel = g.my_intel || {};
      const roleCard = document.getElementById("wwRoleCard");
      const hasSeat = Boolean(g.viewer_seat_id && intel.role);
      roleCard.disabled = !hasSeat;
      roleCard.classList.toggle("is-flipped", hasSeat && wwRoleFlipped);
      roleCard.setAttribute("aria-expanded", String(hasSeat && wwRoleFlipped));
      roleCard.dataset.faction = intel.faction || "good";

      document.getElementById("wwRoleName").textContent = hasSeat ? (intel.role_label || "未知") : "观众观战中";
      document.getElementById("wwRoleFactionBadge").textContent = intel.faction === "wolves" ? "狼人阵营 · 点击收起" : "好人阵营 · 点击收起";
      document.getElementById("wwRoleDesc").textContent = intel.role_desc || "";

      const intelBody = document.getElementById("wwIntelBody");
      intelBody.replaceChildren();
      if (hasSeat) {
        if (Array.isArray(intel.wolf_teammates) && intel.wolf_teammates.length) {
          const row = document.createElement("div");
          row.className = "v10-intel-chip is-evil";
          const names = intel.wolf_teammates.map((w) => `${w.seat_number}号${w.name}${w.alive ? "" : "(出局)"}`).join("、");
          row.textContent = `狼同伴：${names}`;
          intelBody.appendChild(row);
        }
        if (Array.isArray(intel.seer_checks) && intel.seer_checks.length) {
          intel.seer_checks.forEach((chk) => {
            const row = document.createElement("div");
            row.className = `v10-intel-chip ${chk.result === "wolves" ? "is-evil" : "is-good"}`;
            row.textContent = `第${chk.round}夜查验 ${chk.target_seat_number}号${chk.target_name} → ${chk.result_label}`;
            intelBody.appendChild(row);
          });
        }
        if (intel.role === "witch") {
          const row = document.createElement("div");
          row.className = "v10-intel-chip is-mystic";
          row.textContent = `翡翠解药：${intel.antidote_available ? "可用" : "已用"} ｜ 紫晶毒药：${intel.poison_available ? "可用" : "已用"}`;
          intelBody.appendChild(row);
        }
      }

      // Target selection validity
      const validTargets = Array.isArray(intel.valid_targets) ? intel.valid_targets : [];
      if (wwSelectedTarget && !validTargets.includes(wwSelectedTarget)) {
        wwSelectedTarget = "";
      }
      const seatsById = new Map((g.seats || []).map((s) => [s.seat_id, s]));
      const targetStrip = document.getElementById("wwTargetStrip");
      targetStrip.replaceChildren();
      const showTargets = validTargets.length > 0 && !g.finished;
      targetStrip.hidden = !showTargets;
      if (showTargets) {
        validTargets.forEach((sid) => {
          const s = seatsById.get(sid);
          if (!s) return;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `v10-target-pill${wwSelectedTarget === sid ? " is-selected" : ""}`;
          btn.textContent = `${s.seat_number}号 ${shortName(s.name, 5)}`;
          btn.addEventListener("click", () => {
            wwSelectedTarget = wwSelectedTarget === sid ? "" : sid;
            renderKeys.werewolf = "";
            renderWerewolf();
          });
          targetStrip.appendChild(btn);
        });
      }

      const selSeat = wwSelectedTarget ? seatsById.get(wwSelectedTarget) : null;
      document.getElementById("wwSelectedHint").textContent = selSeat
        ? `已锁定：${selSeat.seat_number}号 ${selSeat.name}`
        : (showTargets ? "点击圆桌头像或下方编号锁定目标" : "");

      const avail = new Set(Array.isArray(intel.available_actions) ? intel.available_actions : []);
      const wolfPanel = document.getElementById("wwWolfPanel");
      const seerPanel = document.getElementById("wwSeerPanel");
      const witchPanel = document.getElementById("wwWitchPanel");
      const hunterPanel = document.getElementById("wwHunterPanel");
      const speakPanel = document.getElementById("wwSpeakPanel");
      const votePanel = document.getElementById("wwVotePanel");
      const waitNote = document.getElementById("wwWaitNote");
      const finishedPanel = document.getElementById("wwFinishedPanel");

      wolfPanel.hidden = true;
      seerPanel.hidden = true;
      witchPanel.hidden = true;
      hunterPanel.hidden = true;
      speakPanel.hidden = true;
      votePanel.hidden = true;
      waitNote.hidden = true;
      finishedPanel.hidden = true;

      if (g.finished) {
        finishedPanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "终局身份全揭晓";
        document.getElementById("wwWinnerBanner").textContent = g.winner_label || "本局结束";
        const grid = document.getElementById("wwRevealGrid");
        grid.replaceChildren();
        (g.seats || []).forEach((s) => {
          const card = document.createElement("div");
          card.className = `v10-reveal-card ${s.faction === "wolves" ? "is-evil" : "is-good"}${s.alive ? "" : " is-dead"}`;
          const st = document.createElement("strong");
          st.textContent = `${s.seat_number}号 ${s.name}`;
          const sp = document.createElement("span");
          sp.textContent = `${s.role_label} · ${s.alive ? "存活" : "出局"}`;
          card.append(st, sp);
          grid.appendChild(card);
        });
      } else if (g.phase === "night_act" && intel.role === "werewolf" && intel.alive) {
        wolfPanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "暗夜狩猎 · 狼人频道";
        const log = document.getElementById("wwWolfChatLog");
        log.replaceChildren();
        const msgs = Array.isArray(intel.wolf_chat) ? intel.wolf_chat : [];
        if (!msgs.length) {
          const empty = document.createElement("span");
          empty.className = "v10-sub-meta";
          empty.textContent = "暂无狼队密语，可与同伴商议今晚落刀目标。";
          log.appendChild(empty);
        } else {
          msgs.forEach((m) => {
            const div = document.createElement("div");
            div.className = "ww-wolf-msg";
            div.textContent = `${m.seat_number}号${m.name}：${m.text}`;
            log.appendChild(div);
          });
          log.scrollTop = log.scrollHeight;
        }
        const killBtn = document.getElementById("wwKillBtn");
        killBtn.disabled = busy || !avail.has("night_kill") || !wwSelectedTarget;
        killBtn.querySelector("span").textContent = intel.my_night_submitted ? "已锁定今晚落刀" : "锁定落刀";
      } else if (g.phase === "night_act" && intel.role === "seer" && intel.alive) {
        seerPanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "水晶球查验";
        const seerBtn = document.getElementById("wwSeerBtn");
        seerBtn.disabled = busy || !avail.has("seer_check") || !wwSelectedTarget;
        seerBtn.querySelector("span").textContent = intel.my_night_submitted ? "今晚已完成查验" : "水晶球查验";
      } else if (g.phase === "night_witch" && intel.role === "witch" && intel.alive) {
        witchPanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "女巫炼金回合";
        document.getElementById("wwWitchVictim").textContent = intel.tonight_victim_name
          ? `警报：今晚遇袭者为「${intel.tonight_victim_name}」`
          : "今晚未感知到遇袭者（或解药已用尽）";
        document.getElementById("wwWitchSaveBtn").disabled = busy || !avail.has("witch_save");
        document.getElementById("wwWitchPoisonBtn").disabled = busy || !avail.has("witch_poison") || !wwSelectedTarget;
        document.getElementById("wwWitchPassBtn").disabled = busy || !avail.has("witch_pass");
      } else if (g.phase === "hunter_shoot" && avail.has("hunter_shoot")) {
        hunterPanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "猎人临终开枪！";
        document.getElementById("wwHunterShootBtn").disabled = busy || !wwSelectedTarget;
        document.getElementById("wwHunterSkipBtn").disabled = busy;
      } else if (g.phase === "day_speak" && intel.alive && hasSeat) {
        speakPanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "白天发言讨论";
        document.getElementById("wwSpeakBtn").disabled = busy || !avail.has("speak");
        document.getElementById("wwReadyVoteBtn").disabled = busy || !avail.has("ready_vote");
        document.getElementById("wwAdvanceVoteBtn").disabled = busy || !avail.has("advance_to_vote");
      } else if (g.phase === "day_vote" && intel.alive && hasSeat) {
        votePanel.hidden = false;
        document.getElementById("wwActionTitle").textContent = "白天放逐公投";
        const votedAlready = Boolean(intel.my_vote);
        document.getElementById("wwVoteBtn").disabled = busy || votedAlready || !wwSelectedTarget;
        document.getElementById("wwAbstainBtn").disabled = busy || votedAlready;
        if (votedAlready) {
          waitNote.hidden = false;
          waitNote.textContent = "你已完成本轮投票，等待其余存活玩家表决…";
        }
      } else {
        waitNote.hidden = false;
        document.getElementById("wwActionTitle").textContent = WW_PHASE_LABELS[g.phase] || "观战等待";
        waitNote.textContent = !hasSeat
          ? "你当前在观众席观战（秘密身份与夜晚密谋已严格隐藏）。"
          : !intel.alive
          ? "你已出局，请静观月影村庄的后续演变。"
          : "请耐心等待其他角色完成当前阶段行动…";
      }

      // Speech Wall
      document.getElementById("wwSpeechWallTitle").textContent = `第 ${g.round || 1} 日发言墙`;
      document.getElementById("wwAiThinking").hidden = !g.ai_speeches_pending;
      const speechList = document.getElementById("wwSpeechList");
      speechList.replaceChildren();
      const speeches = Array.isArray(g.speeches_this_round) && g.speeches_this_round.length
        ? g.speeches_this_round
        : (Array.isArray(g.speech_history) ? g.speech_history.slice(-8) : []);
      if (!speeches.length) {
        const empty = document.createElement("span");
        empty.className = "v10-sub-meta";
        empty.textContent = "天亮后，各位玩家的推理发言将实时呈现在这里。";
        speechList.appendChild(empty);
      } else {
        speeches.forEach((sp) => {
          const card = document.createElement("article");
          card.className = `ww-speech-card${sp.is_ai ? "" : " is-human"}`;
          const meta = document.createElement("div");
          meta.className = "ww-speech-meta";
          meta.textContent = `${sp.seat_number}号 ${sp.name}${sp.is_ai ? " · AI" : " · 真人"}`;
          const p = document.createElement("p");
          p.textContent = sp.text || "";
          card.append(meta, p);
          speechList.appendChild(card);
        });
      }

      renderHistoryItems(document.getElementById("wwHistory"), g.events, "等待月影序幕开启…");
      drawWerewolfCanvas(performance.now());
      ensureRaf();
      host.icons();
    }

    /* ======================================================================
       GAME 32: 《阿瓦隆 · 星辉圆桌》 (Avalon)
       ====================================================================== */

    function drawAvalonCanvas(now) {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = document.getElementById("avCanvas");
      if (!canvas || room?.game_type !== "avalon" || !g) return;

      const W = 640;
      const H = 450;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const lite = isLite();
      const isAssassinate = g.phase === "assassinate";

      const bg = getCachedBackdrop(`av:${isAssassinate ? "red" : "star"}`, W, H, (bctx, bw, bh, light) => {
        const grad = bctx.createRadialGradient(bw / 2, bh / 2, 24, bw / 2, bh / 2, bw * 0.62);
        if (isAssassinate) {
          grad.addColorStop(0, light ? "#3d1424" : "#280a16");
          grad.addColorStop(0.65, light ? "#251424" : "#120a16");
          grad.addColorStop(1, "#080610");
        } else if (light) {
          grad.addColorStop(0, "#eff6fa");
          grad.addColorStop(0.6, "#dde9f0");
          grad.addColorStop(1, "#c8dbe6");
        } else {
          grad.addColorStop(0, "#0e1d30");
          grad.addColorStop(0.62, "#08111f");
          grad.addColorStop(1, "#040812");
        }
        bctx.fillStyle = grad;
        bctx.fillRect(0, 0, bw, bh);

        // Starlight astrolabe round table plate
        bctx.save();
        bctx.strokeStyle = isAssassinate
          ? "rgba(244, 63, 94, 0.36)"
          : (light ? "rgba(154, 98, 8, 0.34)" : "rgba(240, 185, 91, 0.32)");
        bctx.lineWidth = 2.2;
        bctx.beginPath();
        bctx.ellipse(bw / 2, bh / 2, 244, 162, 0, 0, Math.PI * 2);
        bctx.stroke();

        bctx.lineWidth = 1;
        bctx.strokeStyle = light && !isAssassinate ? "rgba(2, 132, 199, 0.22)" : "rgba(56, 189, 248, 0.18)";
        bctx.beginPath();
        bctx.ellipse(bw / 2, bh / 2, 182, 120, 0, 0, Math.PI * 2);
        bctx.stroke();
        bctx.restore();
      });
      ctx.drawImage(bg, 0, 0, W, H);

      const cx = W / 2;
      const cy = H / 2;

      // Rotating golden astrolabe rune ring
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(lite ? 0 : now * 0.00028);
      ctx.strokeStyle = isAssassinate
        ? "rgba(251, 113, 133, 0.36)"
        : (isLight ? "rgba(154, 98, 8, 0.35)" : "rgba(240, 185, 91, 0.34)");
      ctx.lineWidth = 1.4;
      ctx.setLineDash([12, 8]);
      ctx.beginPath();
      ctx.arc(0, 0, 112, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
      for (let i = 0; i < 8; i += 1) {
        const a = (Math.PI * 2 * i) / 8;
        ctx.fillStyle = isAssassinate ? "rgba(244, 63, 94, 0.55)" : "rgba(240, 185, 91, 0.55)";
        ctx.beginPath();
        ctx.arc(Math.cos(a) * 112, Math.sin(a) * 112, 3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      // 5 Sacred Grail Quest Towers across the center
      const quests = Array.isArray(g.quests) ? g.quests : [];
      const qStep = 66;
      const qStartX = cx - qStep * 2;
      quests.slice(0, 5).forEach((q, i) => {
        const qx = qStartX + i * qStep;
        const qy = cy;
        const qr = 25;
        const active = q.status === "active";

        ctx.save();
        if (active && !lite) {
          const haloR = qr + 7 + Math.sin(now * 0.005) * 3;
          ctx.strokeStyle = "rgba(251, 191, 36, 0.72)";
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          ctx.arc(qx, qy, haloR, 0, Math.PI * 2);
          ctx.stroke();
        }

        ctx.beginPath();
        ctx.arc(qx, qy, qr, 0, Math.PI * 2);
        if (q.status === "success") {
          const sg = ctx.createRadialGradient(qx - 6, qy - 6, 3, qx, qy, qr);
          sg.addColorStop(0, "#7dd3fc");
          sg.addColorStop(0.55, "#0284c7");
          sg.addColorStop(1, "#0c4a6e");
          ctx.fillStyle = sg;
        } else if (q.status === "fail") {
          const fg = ctx.createRadialGradient(qx - 6, qy - 6, 3, qx, qy, qr);
          fg.addColorStop(0, "#fda4af");
          fg.addColorStop(0.55, "#e11d48");
          fg.addColorStop(1, "#4c0519");
          ctx.fillStyle = fg;
        } else if (active) {
          ctx.fillStyle = isLight && !isAssassinate ? "#fef3c7" : "#241d12";
        } else {
          ctx.fillStyle = isLight && !isAssassinate ? "rgba(255,255,255,0.8)" : "rgba(15, 25, 42, 0.85)";
        }
        ctx.fill();

        ctx.lineWidth = active ? 2.6 : 1.6;
        ctx.strokeStyle = q.status === "success"
          ? "#38bdf8"
          : q.status === "fail"
          ? "#fb7185"
          : active
          ? "#f59e0b"
          : "rgba(148, 198, 178, 0.34)";
        ctx.stroke();

        ctx.fillStyle = q.status === "success" || q.status === "fail"
          ? "#ffffff"
          : (isLight && !isAssassinate ? "#16231d" : "#eef5f1");
        ctx.font = '800 15px "JetBrains Mono", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(
          q.status === "success" ? "✦" : q.status === "fail" ? "✕" : `${q.team_size}人`,
          qx,
          qy - 1,
        );

        ctx.fillStyle = isLight && !isAssassinate ? "#475569" : "#cbd5e1";
        ctx.font = '700 10px "PingFang SC", sans-serif';
        ctx.fillText(`远征${q.round}`, qx, qy + qr + 13);

        if (Number(q.required_fails || 1) >= 2) {
          roundRectPath(ctx, qx - 18, qy - qr - 18, 36, 15, 7);
          ctx.fillStyle = "#f59e0b";
          ctx.fill();
          ctx.fillStyle = "#1c1002";
          ctx.font = '800 9.5px "PingFang SC", sans-serif';
          ctx.fillText("需2败", qx, qy - qr - 10);
        }
        ctx.restore();
      });

      // Orbiting Knight Medallions
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const intel = g.my_intel || {};
      const validTargets = new Set(Array.isArray(intel.valid_targets) ? intel.valid_targets : []);
      const visionMap = new Map(
        avRoleFlipped && Array.isArray(intel.vision)
          ? intel.vision.map((v) => [v.seat_id, v])
          : [],
      );
      const lastVoteMap = new Map(
        Array.isArray(g.last_team_vote?.votes)
          ? g.last_team_vote.votes.map((v) => [v.seat_id, v.approve])
          : [],
      );

      const hitboxes = [];
      seats.forEach((seat, idx) => {
        const pos = seatEllipsePos(idx, seats.length, cx, cy, 240, 160, -Math.PI / 2);
        const r = 24;
        hitboxes.push({ seat, x: pos.x, y: pos.y, r: 30 });

        const isMe = seat.seat_id === g.viewer_seat_id;
        const isPickedPropose = g.phase === "propose" && avSelectedTeam.includes(seat.seat_id);
        const isProposed = seat.on_proposed_team || isPickedPropose;
        const isAssassinateTarget = isAssassinate && avSelectedTarget === seat.seat_id;
        const isHover = avHoverSeat === seat.seat_id && validTargets.has(seat.seat_id);
        const vis = visionMap.get(seat.seat_id);

        ctx.save();
        // Proposed Expedition Shield Aura
        if (isProposed) {
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = 3.2;
          ctx.beginPath();
          ctx.arc(pos.x, pos.y, r + 7, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Assassin Scope Reticle
        if (isAssassinateTarget || (isAssassinate && isHover)) {
          const cr = r + 11 + (lite ? 0 : Math.sin(now * 0.008) * 2.5);
          ctx.strokeStyle = "#f43f5e";
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.arc(pos.x, pos.y, cr, 0, Math.PI * 2);
          ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(pos.x - cr - 6, pos.y);
          ctx.lineTo(pos.x - cr + 6, pos.y);
          ctx.moveTo(pos.x + cr - 6, pos.y);
          ctx.lineTo(pos.x + cr + 6, pos.y);
          ctx.moveTo(pos.x, pos.y - cr - 6);
          ctx.lineTo(pos.x, pos.y - cr + 6);
          ctx.moveTo(pos.x, pos.y + cr - 6);
          ctx.lineTo(pos.x, pos.y + cr + 6);
          ctx.stroke();
        }

        ctx.beginPath();
        ctx.arc(pos.x, pos.y, r, 0, Math.PI * 2);
        if (g.finished && seat.role_revealed) {
          ctx.fillStyle = seat.faction === "evil" ? "#5c1026" : "#0c4a6e";
        } else if (vis) {
          ctx.fillStyle = vis.tag === "mystic" ? "#452c08" : "#4c0d22";
        } else if (isMe) {
          ctx.fillStyle = "#0e4738";
        } else {
          ctx.fillStyle = isLight && !isAssassinate ? "#ffffff" : "#142236";
        }
        ctx.fill();

        ctx.lineWidth = isMe || seat.is_leader ? 2.8 : 1.8;
        ctx.strokeStyle = seat.is_leader
          ? "#fbbf24"
          : vis
          ? (vis.tag === "mystic" ? "#f59e0b" : "#fb7185")
          : isMe
          ? "#22c58b"
          : "rgba(148, 198, 178, 0.42)";
        ctx.stroke();

        ctx.fillStyle = isLight && !isAssassinate && !isMe && !vis && !g.finished ? "#16231d" : "#eef5f1";
        ctx.font = '800 15px "JetBrains Mono", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(String(seat.seat_number), pos.x, pos.y + 1);

        // Leader Crown floating above
        if (seat.is_leader && !g.finished) {
          ctx.fillStyle = "#fbbf24";
          ctx.font = '900 15px sans-serif';
          ctx.fillText("♛", pos.x, pos.y - r - 11);
        }

        // Last team vote mini badge on right shoulder
        if (lastVoteMap.has(seat.seat_id)) {
          const ok = lastVoteMap.get(seat.seat_id);
          ctx.beginPath();
          ctx.arc(pos.x + r - 2, pos.y - r + 4, 9, 0, Math.PI * 2);
          ctx.fillStyle = ok ? "#10b981" : "#e11d48";
          ctx.fill();
          ctx.fillStyle = "#ffffff";
          ctx.font = '900 10px sans-serif';
          ctx.fillText(ok ? "✓" : "✕", pos.x + r - 2, pos.y - r + 5);
        }

        // Nameplate
        const tag = shortName(seat.name, 6);
        const pw = Math.max(66, tag.length * 11 + 14);
        roundRectPath(ctx, pos.x - pw / 2, pos.y + r + 5, pw, 20, 10);
        ctx.fillStyle = isLight && !isAssassinate ? "rgba(255,255,255,0.92)" : "rgba(8, 15, 26, 0.88)";
        ctx.fill();
        ctx.strokeStyle = isProposed ? "#38bdf8" : "rgba(148, 198, 178, 0.24)";
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = isLight && !isAssassinate ? "#16231d" : "#eef5f1";
        ctx.font = '700 11px "PingFang SC", sans-serif';
        ctx.fillText(tag, pos.x, pos.y + r + 15);

        // Role reveal or vision label
        if (g.finished && seat.role_revealed) {
          const rl = seat.role_label;
          const rw = Math.max(46, rl.length * 10 + 12);
          roundRectPath(ctx, pos.x - rw / 2, pos.y - r - 20, rw, 16, 8);
          ctx.fillStyle = seat.faction === "evil" ? "#e11d48" : "#0284c7";
          ctx.fill();
          ctx.fillStyle = "#ffffff";
          ctx.font = '800 10px "PingFang SC", sans-serif';
          ctx.fillText(rl, pos.x, pos.y - r - 12);
        } else if (vis && !seat.is_leader) {
          const vl = vis.tag === "mystic" ? "神秘光辉" : "暗影";
          const vw = Math.max(36, vl.length * 10 + 10);
          roundRectPath(ctx, pos.x - vw / 2, pos.y - r - 20, vw, 16, 8);
          ctx.fillStyle = vis.tag === "mystic" ? "#d97706" : "#e11d48";
          ctx.fill();
          ctx.fillStyle = "#ffffff";
          ctx.font = '800 9.5px "PingFang SC", sans-serif';
          ctx.fillText(vl, pos.x, pos.y - r - 12);
        }
        ctx.restore();
      });
      avSeatHitboxes = hitboxes;

      drawAndTickParticles(ctx, "avalon", now);
    }

    function handleAvalonFx(g) {
      const fx = g?.last_fx;
      if (!fx || !fx.id || fx.id === lastFxId.avalon) return;
      lastFxId.avalon = fx.id;
      const sfx = getSfx();
      if (fx.kind === "quest_pass") {
        spawnParticles("avalon", 320, 225, ["#38bdf8", "#22c58b", "#fde68a"], 30);
        sfx.win?.();
      } else if (fx.kind === "quest_fail") {
        spawnParticles("avalon", 320, 225, ["#f43f5e", "#f97316", "#a855f7"], 30);
        sfx.bust?.();
      } else if (fx.kind === "assassinate_start") {
        spawnParticles("avalon", 320, 225, ["#f43f5e", "#fbbf24"], 34);
        sfx.check?.();
      } else if (fx.kind === "assassinate_hit" || fx.kind === "assassinate_miss") {
        spawnParticles("avalon", 320, 225, fx.kind === "assassinate_hit" ? ["#f43f5e", "#fbbf24"] : ["#38bdf8", "#22c58b", "#fde68a"], 40, 2.2, 6);
        if (g.winner === g.my_intel?.faction) {
          host.celebrate?.("victory");
          sfx.win?.();
        } else {
          sfx.capture?.();
        }
      } else if (fx.kind === "team_proposed" || fx.kind === "team_approved") {
        sfx.chime?.();
      } else if (fx.kind === "team_rejected") {
        sfx.flip?.();
      }
    }

    function renderAvalon() {
      const room = host.getRoom();
      if (room?.game_type !== "avalon") return;
      syncPartyDefaults(room);

      const stage = document.getElementById("avalonStage");
      const lobby = document.getElementById("avLobby");
      const arena = document.getElementById("avArena");
      const g = room.game;
      const inLobby = !g || room.status === "setup";

      const key = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.avalon)}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${avRoleFlipped ? 1 : 0}:${avSelectedTeam.join(",")}:${avSelectedTarget}:${busy ? 1 : 0}`;
      if (key === renderKeys.avalon) return;
      renderKeys.avalon = key;

      const phasePill = document.getElementById("avPhasePill");
      const scorePill = document.getElementById("avScorePill");
      const rejectPill = document.getElementById("avRejectPill");

      if (inLobby) {
        stage.dataset.avPhase = "lobby";
        lobby.hidden = false;
        arena.hidden = true;
        phasePill.textContent = "派对大厅";
        scorePill.textContent = `${lobbyOpts.avalon.target_players} 人圆桌`;
        rejectPill.textContent = "5 轮圣杯";

        syncToggleBtn(document.getElementById("avOptFillAi"), lobbyOpts.avalon.fill_ai);
        document.querySelectorAll("[data-av-count]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.avCount) === Number(lobbyOpts.avalon.target_players));
        });
        const cfg = AV_CONFIG_PREVIEW[lobbyOpts.avalon.target_players] || AV_CONFIG_PREVIEW[5];
        document.getElementById("avLobbyRoles").textContent = `${cfg.roles} ｜ ${cfg.quests}`;
        renderLobbySeats(
          document.getElementById("avLobbySeats"),
          document.getElementById("avLobbySeatCount"),
          document.getElementById("avJoinBtn"),
          document.getElementById("avStartBtn"),
          room,
          "avalon",
          5,
        );
        host.icons();
        return;
      }

      lobby.hidden = true;
      arena.hidden = false;
      stage.dataset.avPhase = g.phase || "propose";
      handleAvalonFx(g);

      phasePill.textContent = `远征 ${g.quest_number || g.round}/5 · ${AV_PHASE_LABELS[g.phase] || g.phase}`;
      scorePill.textContent = `圣光 ${g.good_wins ?? 0} : ${g.evil_wins ?? 0} 暗影`;
      rejectPill.textContent = `否决 ${g.reject_track ?? 0}/${g.max_rejects ?? 5}`;

      const spot = document.getElementById("avSpotlight");
      spot.className = `v10-spotlight${g.phase === "assassinate" ? " is-urgent" : g.phase === "finished" ? " is-gold" : " is-jade"}`;
      document.getElementById("avStatusText").textContent = g.summary || "圆桌议事进行中…";
      document.getElementById("avAssassinBanner").hidden = g.phase !== "assassinate";

      // Reject Track 5 danger orbs
      const rejTrack = document.getElementById("avRejectTrack");
      rejTrack.replaceChildren();
      const maxRej = Number(g.max_rejects || 5);
      for (let i = 1; i <= maxRej; i += 1) {
        const orb = document.createElement("span");
        orb.className = `av-reject-orb${i <= (g.reject_track || 0) ? " is-filled" : ""}${i === maxRej ? " is-danger-slot" : ""}`;
        orb.textContent = String(i);
        rejTrack.appendChild(orb);
      }

      // Role & Vision Anti-Peek Card
      const intel = g.my_intel || {};
      const hasSeat = Boolean(g.viewer_seat_id && intel.role);
      const roleCard = document.getElementById("avRoleCard");
      roleCard.disabled = !hasSeat;
      roleCard.classList.toggle("is-flipped", hasSeat && avRoleFlipped);
      roleCard.setAttribute("aria-expanded", String(hasSeat && avRoleFlipped));
      roleCard.dataset.faction = intel.faction || "good";

      document.getElementById("avRoleName").textContent = hasSeat ? (intel.role_label || "未知") : "观众观战中";
      document.getElementById("avRoleFactionBadge").textContent = intel.faction === "evil" ? "暗影阵营 · 点击收起" : "正义阵营 · 点击收起";
      document.getElementById("avRoleDesc").textContent = intel.role_desc || "";

      const visList = document.getElementById("avVisionList");
      visList.replaceChildren();
      if (hasSeat) {
        const vis = Array.isArray(intel.vision) ? intel.vision : [];
        if (!vis.length) {
          const chip = document.createElement("div");
          chip.className = "v10-intel-chip is-good";
          chip.textContent = "你没有额外秘视情报，请从投票与远征结果中抽丝剥茧。";
          visList.appendChild(chip);
        } else {
          vis.forEach((v) => {
            const chip = document.createElement("div");
            chip.className = `v10-intel-chip ${v.tag === "mystic" ? "is-mystic" : "is-evil"}`;
            chip.textContent = `${v.seat_number}号 ${v.name} → ${v.tag_label}`;
            visList.appendChild(chip);
          });
        }
      }

      // Action Deck
      const avail = new Set(Array.isArray(intel.available_actions) ? intel.available_actions : []);
      const seatsById = new Map((g.seats || []).map((s) => [s.seat_id, s]));
      const proposePanel = document.getElementById("avProposePanel");
      const teamVotePanel = document.getElementById("avTeamVotePanel");
      const questPanel = document.getElementById("avQuestPanel");
      const assassinatePanel = document.getElementById("avAssassinatePanel");
      const waitNote = document.getElementById("avWaitNote");
      const finishedPanel = document.getElementById("avFinishedPanel");

      proposePanel.hidden = true;
      teamVotePanel.hidden = true;
      questPanel.hidden = true;
      assassinatePanel.hidden = true;
      waitNote.hidden = true;
      finishedPanel.hidden = true;

      if (g.finished) {
        finishedPanel.hidden = false;
        document.getElementById("avActionTitle").textContent = "圆桌身份全揭晓";
        document.getElementById("avActionSub").textContent = "";
        document.getElementById("avWinnerBanner").textContent = g.winner_label || "圆桌收官";
        const grid = document.getElementById("avRevealGrid");
        grid.replaceChildren();
        (g.seats || []).forEach((s) => {
          const card = document.createElement("div");
          card.className = `v10-reveal-card ${s.faction === "evil" ? "is-evil" : "is-good"}`;
          const st = document.createElement("strong");
          st.textContent = `${s.seat_number}号 ${s.name}`;
          const sp = document.createElement("span");
          sp.textContent = `${s.role_label} · ${s.faction === "evil" ? "暗影" : "正义"}`;
          card.append(st, sp);
          grid.appendChild(card);
        });
      } else if (g.phase === "propose" && avail.has("propose_team")) {
        proposePanel.hidden = false;
        const req = Number(g.current_quest_size || 2);
        avSelectedTeam = avSelectedTeam.filter((sid) => seatsById.has(sid)).slice(0, req);
        document.getElementById("avActionTitle").textContent = "队长组队提名";
        document.getElementById("avActionSub").textContent = `已选 ${avSelectedTeam.length}/${req}`;
        document.getElementById("avProposeHint").textContent = `点击圆桌骑士或下方编号，恰好选择 ${req} 名出征成员：`;
        const chips = document.getElementById("avProposeChips");
        chips.replaceChildren();
        (g.seats || []).forEach((s) => {
          const btn = document.createElement("button");
          btn.type = "button";
          const picked = avSelectedTeam.includes(s.seat_id);
          btn.className = `v10-target-pill${picked ? " is-selected-gold" : ""}`;
          btn.textContent = `${s.seat_number}号 ${shortName(s.name, 5)}`;
          btn.addEventListener("click", () => {
            if (avSelectedTeam.includes(s.seat_id)) {
              avSelectedTeam = avSelectedTeam.filter((id) => id !== s.seat_id);
            } else if (avSelectedTeam.length < req) {
              avSelectedTeam = [...avSelectedTeam, s.seat_id];
            } else {
              host.showToast(`本次远征最多选择 ${req} 名骑士`);
              return;
            }
            renderKeys.avalon = "";
            renderAvalon();
          });
          chips.appendChild(btn);
        });
        document.getElementById("avProposeBtn").disabled = busy || avSelectedTeam.length !== req;
      } else if (g.phase === "team_vote" && avail.has("approve_team")) {
        teamVotePanel.hidden = false;
        document.getElementById("avActionTitle").textContent = "圆桌组队表决";
        document.getElementById("avActionSub").textContent = "全员同时表决";
        const teamNames = (g.proposed_team || []).map((sid) => {
          const s = seatsById.get(sid);
          return s ? `${s.seat_number}号${s.name}` : sid;
        }).join("、");
        document.getElementById("avVoteTeamSummary").textContent = `当前提名远征小队：${teamNames}`;
        document.getElementById("avApproveBtn").disabled = busy;
        document.getElementById("avRejectBtn").disabled = busy;
      } else if (g.phase === "quest" && avail.has("quest_success")) {
        questPanel.hidden = false;
        document.getElementById("avActionTitle").textContent = "暗箱提交远征任务牌";
        document.getElementById("avActionSub").textContent = "牌面将洗牌匿名揭晓";
        const canFail = avail.has("quest_fail");
        document.getElementById("avQuestSuccessBtn").disabled = busy;
        document.getElementById("avQuestFailBtn").disabled = busy || !canFail;
        document.getElementById("avQuestFailSub").textContent = canFail
          ? "影刃折锋 · 暗中破坏远征"
          : "正义骑士誓言 · 不可投破坏";
      } else if (g.phase === "assassinate" && avail.has("assassinate")) {
        assassinatePanel.hidden = false;
        const valid = Array.isArray(intel.valid_targets) ? intel.valid_targets : [];
        if (avSelectedTarget && !valid.includes(avSelectedTarget)) avSelectedTarget = "";
        document.getElementById("avActionTitle").textContent = "刺客终局狙杀！";
        document.getElementById("avActionSub").textContent = "一剑定乾坤";
        const chips = document.getElementById("avAssassinateChips");
        chips.replaceChildren();
        valid.forEach((sid) => {
          const s = seatsById.get(sid);
          if (!s) return;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `v10-target-pill${avSelectedTarget === sid ? " is-selected" : ""}`;
          btn.textContent = `${s.seat_number}号 ${shortName(s.name, 5)}`;
          btn.addEventListener("click", () => {
            avSelectedTarget = avSelectedTarget === sid ? "" : sid;
            renderKeys.avalon = "";
            renderAvalon();
          });
          chips.appendChild(btn);
        });
        document.getElementById("avAssassinateBtn").disabled = busy || !avSelectedTarget;
      } else {
        waitNote.hidden = false;
        document.getElementById("avActionTitle").textContent = AV_PHASE_LABELS[g.phase] || "等待中";
        document.getElementById("avActionSub").textContent = "";
        waitNote.textContent = !hasSeat
          ? "你正在观众席观战，圆桌骑士的隐藏阵营严格保密。"
          : g.phase === "quest" && intel.my_quest_submitted
          ? "你已匿名投下远征任务牌，等待其余小队成员…"
          : g.phase === "team_vote" && intel.my_team_vote !== null && intel.my_team_vote !== undefined
          ? `你已表决（${intel.my_team_vote ? "赞成" : "反对"}），等待其余骑士亮盾…`
          : "等待当前行动骑士完成指令…";
      }

      // Shuffled Mission Ballot Reveal Strip + Last Team Vote Log
      const ballotWrap = document.getElementById("avBallotReveal");
      const qHist = Array.isArray(g.quest_history) ? g.quest_history : [];
      const latestQ = qHist.length ? qHist[qHist.length - 1] : null;
      const lastTV = g.last_team_vote;
      if (latestQ || lastTV) {
        ballotWrap.hidden = false;
        const cardsEl = document.getElementById("avBallotCards");
        cardsEl.replaceChildren();
        if (latestQ) {
          document.getElementById("avBallotTitle").textContent = `第 ${latestQ.round} 次远征洗牌结果：${latestQ.outcome === "success" ? "圣杯铸成！" : "遭遇暗影破坏！"}`;
          document.getElementById("avBallotSub").textContent = `成功 ${latestQ.success_count} · 破坏 ${latestQ.fail_count}`;
          (latestQ.ballots || []).forEach((b) => {
            const card = document.createElement("div");
            const isFail = b === "fail" || b === false;
            card.className = `av-rune-card${isFail ? " is-fail" : ""}`;
            const gl = document.createElement("span");
            gl.className = "av-rune-glyph";
            gl.textContent = isFail ? "⚔" : "✦";
            const lb = document.createElement("span");
            lb.textContent = isFail ? "暗影破坏" : "圣光成功";
            card.append(gl, lb);
            cardsEl.appendChild(card);
          });
        } else {
          document.getElementById("avBallotTitle").textContent = "上轮圆桌表决记录";
          document.getElementById("avBallotSub").textContent = "";
        }

        const tvLog = document.getElementById("avTeamVoteLog");
        tvLog.replaceChildren();
        if (lastTV && Array.isArray(lastTV.votes)) {
          lastTV.votes.forEach((v) => {
            const chip = document.createElement("span");
            chip.className = `av-vote-chip ${v.approve ? "is-yes" : "is-no"}`;
            chip.textContent = `${v.seat_number}号${shortName(v.name, 4)} ${v.approve ? "✓赞成" : "✕反对"}`;
            tvLog.appendChild(chip);
          });
        }
      } else {
        ballotWrap.hidden = true;
      }

      renderHistoryItems(document.getElementById("avHistory"), g.events, "星辉圆桌已就绪…");
      drawAvalonCanvas(performance.now());
      ensureRaf();
      host.icons();
    }

    /* ======================================================================
       GAME 33: 《谁是卧底 · 词海迷局》 (Undercover)
       ====================================================================== */

    function drawUndercoverVoteChart(g) {
      const wrap = document.getElementById("ucVoteCanvasWrap");
      const canvas = document.getElementById("ucVoteCanvas");
      if (!wrap || !canvas || !g) return;
      const counts = g.last_vote_counts || {};
      const entries = Object.entries(counts).filter(([, cnt]) => Number(cnt) > 0);
      if (!entries.length) {
        wrap.hidden = true;
        return;
      }
      wrap.hidden = false;
      const W = 600;
      const H = 148;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      ctx.fillStyle = isLight ? "#f4f8f6" : "#0b131d";
      ctx.fillRect(0, 0, W, H);

      const seatsById = new Map((g.seats || []).map((s) => [s.seat_id, s]));
      const sorted = entries.sort((a, b) => b[1] - a[1]).slice(0, 4);
      const maxVotes = Math.max(1, sorted[0][1]);

      ctx.fillStyle = isLight ? "#475569" : "#94a3b8";
      ctx.font = '750 11.5px "PingFang SC", sans-serif';
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText("上轮投票张力分布", 14, 18);

      const barLeft = 112;
      const barMaxW = W - 178;
      const rowH = 26;
      sorted.forEach(([sid, cnt], idx) => {
        const seat = seatsById.get(sid);
        const y = 36 + idx * (rowH + 4);
        const isTop = cnt === maxVotes;
        const label = seat ? `${seat.seat_number}号 ${shortName(seat.name, 5)}` : sid;

        ctx.fillStyle = isLight ? "#16231d" : "#eef5f1";
        ctx.font = '750 12px "PingFang SC", sans-serif';
        ctx.textAlign = "right";
        ctx.fillText(label, barLeft - 12, y + rowH / 2);

        // Track
        roundRectPath(ctx, barLeft, y + 3, barMaxW, rowH - 6, 9);
        ctx.fillStyle = isLight ? "rgba(25, 72, 55, 0.08)" : "rgba(255, 255, 255, 0.06)";
        ctx.fill();

        // Glowing fill bar
        const fillW = Math.max(24, (cnt / maxVotes) * barMaxW);
        const grad = ctx.createLinearGradient(barLeft, y, barLeft + fillW, y);
        if (isTop) {
          grad.addColorStop(0, "#e11d48");
          grad.addColorStop(1, "#f59e0b");
        } else {
          grad.addColorStop(0, "#0284c7");
          grad.addColorStop(1, "#38bdf8");
        }
        roundRectPath(ctx, barLeft, y + 3, fillW, rowH - 6, 9);
        ctx.fillStyle = grad;
        ctx.fill();

        ctx.fillStyle = isTop ? "#f59e0b" : (isLight ? "#0369a1" : "#7dd3fc");
        ctx.font = '800 12.5px "JetBrains Mono", monospace';
        ctx.textAlign = "left";
        ctx.fillText(`${cnt} 票`, barLeft + barMaxW + 10, y + rowH / 2);
      });
    }

    function handleUndercoverFx(g) {
      const fx = g?.last_fx;
      if (!fx || !fx.id || fx.id === lastFxId.undercover) return;
      lastFxId.undercover = fx.id;
      const sfx = getSfx();
      if (fx.kind === "eliminate") {
        sfx.capture?.();
      } else if (fx.kind === "vote_open") {
        sfx.check?.();
      } else if (fx.kind === "game_over") {
        const myRole = g.my_intel?.my_role;
        const won = (g.winner === "civilians" && myRole === "civilian")
          || (g.winner === "undercover" && myRole === "undercover")
          || (g.winner === "blank" && myRole === "blank");
        if (won) {
          host.celebrate?.("victory");
          sfx.win?.();
        }
      }
    }

    function renderUndercover() {
      const room = host.getRoom();
      if (room?.game_type !== "undercover") return;
      syncPartyDefaults(room);

      const stage = document.getElementById("undercoverStage");
      const lobby = document.getElementById("ucLobby");
      const arena = document.getElementById("ucArena");
      const g = room.game;
      const inLobby = !g || room.status === "setup";

      const key = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.undercover)}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${g.ai_speech_mode}:${g.ai_speeches_pending ? 1 : 0}:${ucWordRevealed ? 1 : 0}:${ucSelectedTarget}:${busy ? 1 : 0}`;
      if (key === renderKeys.undercover) return;
      renderKeys.undercover = key;

      const catPill = document.getElementById("ucCategoryPill");
      const roundPill = document.getElementById("ucRoundPill");
      const modeToggle = document.getElementById("ucSpeechModeToggle");
      const modeLabel = document.getElementById("ucSpeechModeLabel");

      if (inLobby) {
        stage.dataset.ucPhase = "lobby";
        lobby.hidden = false;
        arena.hidden = true;
        catPill.textContent = "128 组词库";
        roundPill.textContent = `${lobbyOpts.undercover.target_players} 人局`;
        modeToggle.hidden = true;

        syncToggleBtn(document.getElementById("ucOptFillAi"), lobbyOpts.undercover.fill_ai);
        syncToggleBtn(document.getElementById("ucOptBlank"), lobbyOpts.undercover.include_blank);
        document.querySelectorAll("[data-uc-count]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.ucCount) === Number(lobbyOpts.undercover.target_players));
        });
        document.querySelectorAll("[data-uc-cat]").forEach((btn) => {
          btn.classList.toggle("is-active", btn.dataset.ucCat === lobbyOpts.undercover.category);
        });
        document.querySelectorAll("[data-uc-speech]").forEach((btn) => {
          btn.classList.toggle("is-active", btn.dataset.ucSpeech === lobbyOpts.undercover.ai_speech_mode);
        });
        renderLobbySeats(
          document.getElementById("ucLobbySeats"),
          document.getElementById("ucLobbySeatCount"),
          document.getElementById("ucJoinBtn"),
          document.getElementById("ucStartBtn"),
          room,
          "undercover",
          3,
        );
        host.icons();
        return;
      }

      lobby.hidden = true;
      arena.hidden = false;
      stage.dataset.ucPhase = g.phase || "speak";
      handleUndercoverFx(g);

      catPill.textContent = g.category_label || "词海迷局";
      roundPill.textContent = g.finished ? "谜底揭晓" : `第 ${g.round || 1} 轮 · 存活 ${g.living_count}/${g.total_count}`;
      modeToggle.hidden = Boolean(g.finished);
      modeToggle.dataset.mode = g.ai_speech_mode || "llm";
      modeLabel.textContent = g.ai_speech_mode === "rule" ? "0-Token 规则发言" : "LLM 自然发言";

      const spot = document.getElementById("ucSpotlight");
      spot.className = `v10-spotlight${g.phase === "vote" ? " is-urgent" : g.phase === "finished" ? " is-gold" : ""}`;
      document.getElementById("ucStatusText").textContent = g.summary || "谁是卧底进行中…";

      // Holographic Anti-Peek Word Card
      const intel = g.my_intel || {};
      const hasSeat = Boolean(g.viewer_seat_id);
      const wordCard = document.getElementById("ucWordCard");
      wordCard.disabled = !hasSeat;
      wordCard.classList.toggle("is-revealed", hasSeat && ucWordRevealed);
      wordCard.classList.toggle("is-blank", Boolean(hasSeat && ucWordRevealed && intel.is_blank));
      wordCard.setAttribute("aria-expanded", String(hasSeat && ucWordRevealed));

      if (!hasSeat) {
        document.getElementById("ucWordLabel").textContent = "观众观战席 · 秘密词语已加密隐藏";
        document.getElementById("ucWordText").textContent = "观战模式";
        document.getElementById("ucWordHint").textContent = "终局后将揭晓平民词与卧底词";
      } else if (ucWordRevealed) {
        document.getElementById("ucWordLabel").textContent = `我的秘密词卡（${intel.my_role_label || "身份保密"}）`;
        document.getElementById("ucWordText").textContent = intel.is_blank ? "白板 · 无词" : (intel.my_word || "????");
        document.getElementById("ucWordHint").textContent = "点击卡片立即重新遮蔽，防止身旁好友偷看";
      } else {
        document.getElementById("ucWordLabel").textContent = "全息防偷窥词卡 · 点击翻看我的秘密词语";
        document.getElementById("ucWordText").textContent = "••••";
        document.getElementById("ucWordHint").textContent = "已封印，点击后显现专属词语";
      }

      // Dual-Word Reveal Banner on Finish
      const revealBox = document.getElementById("ucRevealWords");
      revealBox.hidden = !g.finished;
      if (g.finished) {
        document.getElementById("ucCivWord").textContent = g.civilian_word || "---";
        document.getElementById("ucUcWord").textContent = g.undercover_word || "---";
        document.getElementById("ucWinnerBanner").textContent = g.winner_label || "本局结束";
      }

      // Suspect Ring + Live Clue Wall
      const validTargets = new Set(Array.isArray(intel.valid_targets) ? intel.valid_targets : []);
      if (ucSelectedTarget && !validTargets.has(ucSelectedTarget)) ucSelectedTarget = "";

      const cluesBySeat = new Map();
      (g.clue_history || []).forEach((c) => {
        if (!cluesBySeat.has(c.seat_id)) cluesBySeat.set(c.seat_id, []);
        cluesBySeat.get(c.seat_id).push(c);
      });

      const grid = document.getElementById("ucSuspectGrid");
      grid.replaceChildren();
      (g.seats || []).forEach((s) => {
        const votable = g.phase === "vote" && validTargets.has(s.seat_id);
        const card = document.createElement("button");
        card.type = "button";
        card.className = `uc-suspect-card${votable ? " is-votable" : ""}${ucSelectedTarget === s.seat_id ? " is-selected" : ""}${s.alive ? "" : " is-eliminated"}`;
        card.disabled = !votable;

        const head = document.createElement("div");
        head.className = "uc-suspect-head";
        const nameEl = document.createElement("span");
        nameEl.className = "uc-suspect-name";
        nameEl.textContent = `${s.seat_number}号 ${s.name}${s.seat_id === g.viewer_seat_id ? " (我)" : ""}`;
        const badge = document.createElement("span");
        badge.className = `v10-pill ${!s.alive ? "is-danger" : s.spoken_this_round ? "is-jade" : "is-gold"}`;
        if (g.finished) {
          badge.textContent = `${s.role_label}·${s.word || "白板"}`;
        } else if (!s.alive) {
          badge.textContent = `出局·${s.role_label}`;
        } else if (g.phase === "speak") {
          badge.textContent = s.spoken_this_round ? "已描述" : "思考中";
        } else {
          badge.textContent = "存活";
        }
        head.append(nameEl, badge);
        card.appendChild(head);

        const bubbles = document.createElement("div");
        bubbles.className = "uc-clue-bubbles";
        const sClues = (cluesBySeat.get(s.seat_id) || []).slice(-3);
        if (!sClues.length) {
          const empty = document.createElement("span");
          empty.className = "v10-sub-meta";
          empty.textContent = "暂无线索发言";
          bubbles.appendChild(empty);
        } else {
          sClues.forEach((c) => {
            const b = document.createElement("div");
            b.className = "uc-clue-bubble";
            const em = document.createElement("em");
            em.textContent = `R${c.round}`;
            b.append(em, document.createTextNode(c.text || ""));
            bubbles.appendChild(b);
          });
        }
        card.appendChild(bubbles);

        if (votable) {
          card.addEventListener("click", () => {
            ucSelectedTarget = ucSelectedTarget === s.seat_id ? "" : s.seat_id;
            renderKeys.undercover = "";
            renderUndercover();
          });
        }
        grid.appendChild(card);
      });

      drawUndercoverVoteChart(g);

      // Action bar
      document.getElementById("ucAiThinking").hidden = !g.ai_speeches_pending;
      const avail = new Set(Array.isArray(intel.available_actions) ? intel.available_actions : []);
      const speakPanel = document.getElementById("ucSpeakPanel");
      const votePanel = document.getElementById("ucVotePanel");
      const waitNote = document.getElementById("ucWaitNote");
      const finActions = document.getElementById("ucFinishedActions");

      speakPanel.hidden = true;
      votePanel.hidden = true;
      waitNote.hidden = true;
      finActions.hidden = true;

      if (g.finished) {
        finActions.hidden = false;
        document.getElementById("ucActionTitle").textContent = "本局卧底揭晓完毕";
      } else if (g.phase === "speak" && avail.has("speak")) {
        speakPanel.hidden = false;
        document.getElementById("ucActionTitle").textContent = `第 ${g.round} 轮 · 发表你的词语线索`;
        document.getElementById("ucSpeakBtn").disabled = busy;
      } else if (g.phase === "vote" && avail.has("vote")) {
        votePanel.hidden = false;
        document.getElementById("ucActionTitle").textContent = `第 ${g.round} 轮 · 指认你怀疑的卧底`;
        const targetSeat = (g.seats || []).find((s) => s.seat_id === ucSelectedTarget);
        document.getElementById("ucVoteTargetHint").textContent = targetSeat
          ? `已锁定目标：${targetSeat.seat_number}号「${targetSeat.name}」`
          : "点击上方任意存活嫌疑人卡片，再确认投票";
        document.getElementById("ucVoteBtn").disabled = busy || !ucSelectedTarget;
      } else {
        waitNote.hidden = false;
        document.getElementById("ucActionTitle").textContent = g.phase === "vote" ? "等待投票结果" : "等待线索发言";
        waitNote.textContent = !hasSeat
          ? "你正在观众席观战，精彩推理尽收眼底。"
          : !intel.alive
          ? "你已出局，静候最终真相大白。"
          : g.phase === "speak"
          ? "你已提交本轮线索，等待其余玩家发言完毕后开启投票…"
          : "你已完成投票，等待其余存活玩家表决…";
      }

      renderHistoryItems(document.getElementById("ucHistory"), g.events, "词海迷局已开启…");
      host.icons();
    }

    /* ======================================================================
       GAME 34: 《霓虹 UNO》 (Neon UNO)
       ====================================================================== */

    function drawMiniUnoCard(ctx, x, y, w, h, card, activeColor) {
      const colKey = card?.color === "wild" ? "wild" : (card?.color || activeColor || "blue");
      const meta = UNO_COLOR_META[colKey] || UNO_COLOR_META.blue;
      const sym = UNO_SYMBOLS[card?.value] || String(card?.value ?? "?");

      ctx.save();
      roundRectPath(ctx, x, y, w, h, 12);
      if (colKey === "wild") {
        const g = ctx.createLinearGradient(x, y, x + w, y + h);
        g.addColorStop(0, "#f43f5e");
        g.addColorStop(0.35, "#f59e0b");
        g.addColorStop(0.68, "#10b981");
        g.addColorStop(1, "#38bdf8");
        ctx.fillStyle = g;
      } else {
        const g = ctx.createLinearGradient(x, y, x + w, y + h);
        g.addColorStop(0, meta.hex);
        g.addColorStop(1, meta.dark);
        ctx.fillStyle = g;
      }
      ctx.fill();
      ctx.strokeStyle = "rgba(255, 255, 255, 0.84)";
      ctx.lineWidth = 2.4;
      ctx.stroke();

      // Angled inner white oval
      ctx.save();
      ctx.translate(x + w / 2, y + h / 2);
      ctx.rotate(-0.42);
      ctx.strokeStyle = "rgba(255, 255, 255, 0.42)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.ellipse(0, 0, w * 0.36, h * 0.44, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      // Corner & center symbols
      ctx.fillStyle = meta.text;
      ctx.font = '900 13px "JetBrains Mono", monospace';
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(sym, x + 7, y + 6);

      ctx.font = '900 32px "PingFang SC", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(sym, x + w / 2, y + h / 2 + 2);
      ctx.restore();
    }

    function drawUnoCanvas(now) {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = document.getElementById("unoCanvas");
      if (!canvas || room?.game_type !== "uno" || !g) return;

      const W = 620;
      const H = 340;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const lite = isLite();
      const activeCol = g.active_color || "blue";
      const colMeta = UNO_COLOR_META[activeCol] || UNO_COLOR_META.blue;

      const dt = unoLastTick ? Math.min(0.06, (now - unoLastTick) / 1000) : 0.016;
      unoLastTick = now;
      if (!lite) {
        unoSpinBoost *= 0.92;
        unoRingAngle += dt * (0.95 + unoSpinBoost) * (Number(g.direction || 1) >= 0 ? 1 : -1);
      }

      const bg = getCachedBackdrop("uno", W, H, (bctx, bw, bh, light) => {
        const grad = bctx.createRadialGradient(bw / 2, bh * 0.58, 22, bw / 2, bh * 0.58, bw * 0.62);
        if (light) {
          grad.addColorStop(0, "#eef6fa");
          grad.addColorStop(1, "#d8e5ed");
        } else {
          grad.addColorStop(0, "#10192b");
          grad.addColorStop(1, "#060912");
        }
        bctx.fillStyle = grad;
        bctx.fillRect(0, 0, bw, bh);

        // Subtle synthwave perspective grid lines
        bctx.strokeStyle = light ? "rgba(15, 23, 42, 0.06)" : "rgba(148, 198, 178, 0.07)";
        bctx.lineWidth = 1;
        for (let x = 30; x < bw; x += 48) {
          bctx.beginPath();
          bctx.moveTo(x, 0);
          bctx.lineTo(x, bh);
          bctx.stroke();
        }
        for (let y = 26; y < bh; y += 44) {
          bctx.beginPath();
          bctx.moveTo(0, y);
          bctx.lineTo(bw, y);
          bctx.stroke();
        }
      });
      ctx.drawImage(bg, 0, 0, W, H);

      const cx = W / 2;
      const cy = 202;

      // Active color radial neon pool
      const pool = ctx.createRadialGradient(cx, cy, 18, cx, cy, 148);
      pool.addColorStop(0, colMeta.glow);
      pool.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.save();
      ctx.globalAlpha = isLight ? 0.28 : 0.34;
      ctx.fillStyle = pool;
      ctx.beginPath();
      ctx.arc(cx, cy, 148, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // Animated Directional Energy Ring
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(unoRingAngle);
      const ringR = 112;
      for (let i = 0; i < 4; i += 1) {
        const startA = (i * Math.PI) / 2 + 0.14;
        const endA = startA + Math.PI / 2 - 0.34;
        ctx.strokeStyle = colMeta.hex;
        ctx.lineWidth = 4;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(0, 0, ringR, startA, endA);
        ctx.stroke();

        // Directional chevron arrow at leading tip
        const dir = Number(g.direction || 1) >= 0 ? 1 : -1;
        const tipA = dir > 0 ? endA : startA;
        const tx = Math.cos(tipA) * ringR;
        const ty = Math.sin(tipA) * ringR;
        const tanA = tipA + (dir > 0 ? Math.PI / 2 : -Math.PI / 2);
        ctx.fillStyle = colMeta.hex;
        ctx.beginPath();
        ctx.moveTo(tx + Math.cos(tanA) * 6, ty + Math.sin(tanA) * 6);
        ctx.lineTo(tx - Math.cos(tanA - 0.65) * 9, ty - Math.sin(tanA - 0.65) * 9);
        ctx.lineTo(tx - Math.cos(tanA + 0.65) * 9, ty - Math.sin(tanA + 0.65) * 9);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();

      // Opponent Seats arcing cleanly across the top
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const others = seats.filter((s) => s.seat_id !== g.viewer_seat_id);
      const displaySeats = others.length ? others : seats;
      const n = displaySeats.length;
      displaySeats.forEach((seat, idx) => {
        const frac = n === 1 ? 0.5 : idx / (n - 1);
        const sx = 84 + frac * (W - 168);
        const sy = 56 - Math.sin(frac * Math.PI) * 14;
        const isTurn = seat.is_current && !g.finished;

        ctx.save();
        // Mini fanned card backs
        const fanCnt = Math.min(5, Math.max(1, Number(seat.hand_count || 0)));
        for (let c = 0; c < fanCnt; c += 1) {
          const offset = (c - (fanCnt - 1) / 2) * 7;
          ctx.save();
          ctx.translate(sx + offset, sy - 6);
          ctx.rotate(offset * 0.025);
          roundRectPath(ctx, -9, -14, 18, 26, 4);
          ctx.fillStyle = "#172033";
          ctx.fill();
          ctx.strokeStyle = isTurn ? colMeta.hex : "rgba(255,255,255,0.45)";
          ctx.lineWidth = 1.2;
          ctx.stroke();
          ctx.restore();
        }

        // Player pill
        const pw = 104;
        roundRectPath(ctx, sx - pw / 2, sy + 12, pw, 32, 10);
        ctx.fillStyle = isTurn
          ? (isLight ? "rgba(255,255,255,0.96)" : "rgba(18, 30, 48, 0.94)")
          : (isLight ? "rgba(255,255,255,0.82)" : "rgba(10, 16, 28, 0.84)");
        ctx.fill();
        ctx.strokeStyle = isTurn ? colMeta.hex : "rgba(148, 198, 178, 0.28)";
        ctx.lineWidth = isTurn ? 2.4 : 1.1;
        ctx.stroke();

        ctx.fillStyle = isLight ? "#16231d" : "#eef5f1";
        ctx.font = '800 11.5px "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`${shortName(seat.name, 5)} · ${seat.hand_count}张`, sx, sy + 23);

        ctx.fillStyle = isTurn ? colMeta.hex : (isLight ? "#64748b" : "#94a3b8");
        ctx.font = '600 9.5px "PingFang SC", sans-serif';
        ctx.fillText(shortName(seat.last_action || (isTurn ? "出牌中…" : "等待中"), 10), sx, sy + 36);

        // UNO flame badge when at 1 card!
        if (seat.hand_count === 1 && !g.finished) {
          roundRectPath(ctx, sx + pw / 2 - 36, sy - 22, 42, 18, 9);
          ctx.fillStyle = seat.uno_called ? "#f59e0b" : "#e11d48";
          ctx.fill();
          ctx.fillStyle = "#ffffff";
          ctx.font = '900 10px "JetBrains Mono", monospace';
          ctx.fillText(seat.uno_called ? "UNO!" : "忘喊!", sx + pw / 2 - 15, sy - 13);
        }
        ctx.restore();
      });

      // Center Draw Pile (left) — clickable!
      const dx = cx - 90;
      const dy = cy - 48;
      const cw = 72;
      const ch = 100;
      unoDrawPileBox = { x: dx, y: dy, w: cw, h: ch };

      for (let layer = 2; layer >= 0; layer -= 1) {
        roundRectPath(ctx, dx - layer * 2.5, dy + layer * 2, cw, ch, 11);
        ctx.fillStyle = layer === 0 ? "#121b2e" : "#0b111e";
        ctx.fill();
        ctx.strokeStyle = layer === 0 ? "rgba(240, 185, 91, 0.72)" : "rgba(148, 163, 184, 0.3)";
        ctx.lineWidth = layer === 0 ? 2.2 : 1;
        ctx.stroke();
      }
      ctx.fillStyle = "#fbbf24";
      ctx.font = '900 16px "JetBrains Mono", monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("UNO", dx + cw / 2, dy + ch / 2 - 8);
      ctx.fillStyle = "#cbd5e1";
      ctx.font = '700 11px "PingFang SC", sans-serif';
      ctx.fillText(`摸牌 (${g.draw_pile_count ?? 0})`, dx + cw / 2, dy + ch / 2 + 14);

      // Center Top Discard Card (right)
      drawMiniUnoCard(ctx, cx + 18, dy, cw, ch, g.top_card, activeCol);

      // Molten +N Pending Stack Bomb Counter
      if (Number(g.pending_draw || 0) > 0) {
        const pulse = lite ? 0 : Math.sin(now * 0.01) * 3.5;
        ctx.save();
        roundRectPath(ctx, cx - 54 - pulse * 0.5, cy - 84, 108 + pulse, 28, 14);
        ctx.fillStyle = "#e11d48";
        ctx.fill();
        ctx.strokeStyle = "#fde047";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        ctx.font = '900 14px "JetBrains Mono", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`⚡ +${g.pending_draw} 叠加炸弹`, cx, cy - 70);
        ctx.restore();
      }

      drawAndTickParticles(ctx, "uno", now);
    }

    function triggerUnoShake() {
      if (isLite()) return;
      const stage = document.getElementById("unoStage");
      if (!stage) return;
      window.clearTimeout(unoShakeTimer);
      stage.classList.remove("is-uno-shake");
      void stage.offsetWidth;
      stage.classList.add("is-uno-shake");
      unoShakeTimer = window.setTimeout(() => stage.classList.remove("is-uno-shake"), 440);
    }

    function handleUnoFx(g) {
      const fx = g?.last_fx;
      if (!fx || !fx.id || fx.id === lastFxId.uno) return;
      lastFxId.uno = fx.id;
      const sfx = getSfx();
      const col = UNO_COLOR_META[g.active_color || "blue"]?.hex || "#38bdf8";

      if (fx.kind === "uno_reverse") {
        unoSpinBoost = 7.5;
        flashBanner("unoFxBanner", `⇄ 极速反转！方向切为${fx.direction > 0 ? "顺时针" : "逆时针"}`);
        spawnParticles("uno", 310, 202, [col, "#fde047", "#ffffff"], 28, 2, 5.8);
        sfx.flip?.();
      } else if (fx.kind === "uno_skip") {
        flashBanner("unoFxBanner", "⊘ 跳过下家回合！");
        spawnParticles("uno", 310, 202, [col, "#ffffff"], 20);
        sfx.chime?.();
      } else if (fx.kind === "uno_stack_add" || fx.kind === "uno_wild4") {
        flashBanner("unoFxBanner", `⚡ 罚抽炸弹叠加至 +${fx.pending_draw || g.pending_draw}！`);
        spawnParticles("uno", 310, 202, ["#f43f5e", "#fbbf24", "#a855f7"], 32, 2.2, 6);
        triggerUnoShake();
        sfx.check?.();
      } else if (fx.kind === "uno_stack_hit") {
        flashBanner("unoFxBanner", `💥 ${fx.name || "玩家"} 吃下 +${fx.count || 0} 张罚抽！`);
        spawnParticles("uno", 310, 202, ["#f43f5e", "#f97316", "#fde047"], 38, 2.5, 6.5);
        triggerUnoShake();
        sfx.bust?.();
      } else if (fx.kind === "uno_call") {
        flashBanner("unoFxBanner", `🔥 ${fx.name || "玩家"} 大喊 UNO！`);
        spawnParticles("uno", 310, 202, ["#fbbf24", "#fde047", "#ffffff"], 28);
        sfx.win?.();
      } else if (fx.kind === "uno_catch") {
        flashBanner("unoFxBanner", `🚨 抓包成功！${fx.target_name || ""} 忘喊 UNO 被罚 +${fx.count || 2}`);
        triggerUnoShake();
        sfx.capture?.();
      } else if (fx.kind === "uno_win") {
        flashBanner("unoFxBanner", `🏆 ${fx.name || "玩家"} 率先清空手牌！`, "", 3800);
        if (fx.seat_id === g.viewer_seat_id) {
          host.celebrate?.("victory");
          sfx.win?.();
        }
      } else if (fx.kind === "uno_play") {
        sfx.card?.();
      }
    }

    function renderUno() {
      const room = host.getRoom();
      if (room?.game_type !== "uno") return;
      syncPartyDefaults(room);

      const stage = document.getElementById("unoStage");
      const lobby = document.getElementById("unoLobby");
      const arena = document.getElementById("unoArena");
      const g = room.game;
      const inLobby = !g || room.status === "setup";

      const key = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.uno)}`
        : `game:${g.seq}:${g.viewer_seat_id || ""}:${g.active_color}:${g.pending_draw}:${unoPendingWildCardId}:${busy ? 1 : 0}`;
      if (key === renderKeys.uno) return;
      renderKeys.uno = key;

      const colorPill = document.getElementById("unoColorPill");
      const dirPill = document.getElementById("unoDirPill");
      const deckPill = document.getElementById("unoDeckPill");
      const stackPill = document.getElementById("unoStackPill");

      if (inLobby) {
        stage.dataset.unoColor = "blue";
        lobby.hidden = false;
        arena.hidden = true;
        colorPill.textContent = "派对大厅";
        dirPill.textContent = `${lobbyOpts.uno.target_players} 人牌桌`;
        deckPill.textContent = "108 张霓虹牌";
        stackPill.hidden = true;

        syncToggleBtn(document.getElementById("unoOptFillAi"), lobbyOpts.uno.fill_ai);
        syncToggleBtn(document.getElementById("unoOptStack"), lobbyOpts.uno.stack_draw);
        document.querySelectorAll("[data-uno-count]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.unoCount) === Number(lobbyOpts.uno.target_players));
        });
        renderLobbySeats(
          document.getElementById("unoLobbySeats"),
          document.getElementById("unoLobbySeatCount"),
          document.getElementById("unoJoinBtn"),
          document.getElementById("unoStartBtn"),
          room,
          "uno",
          2,
        );
        host.icons();
        return;
      }

      lobby.hidden = true;
      arena.hidden = false;
      const activeCol = g.active_color || "blue";
      stage.dataset.unoColor = activeCol;
      handleUnoFx(g);

      const colMeta = UNO_COLOR_META[activeCol] || UNO_COLOR_META.blue;
      colorPill.textContent = `当前色：${colMeta.label}`;
      dirPill.textContent = Number(g.direction || 1) >= 0 ? "顺时针 ↻" : "逆时针 ↺";
      deckPill.textContent = `牌堆 ${g.draw_pile_count ?? 0}`;
      stackPill.hidden = !(Number(g.pending_draw || 0) > 0);
      stackPill.textContent = `罚抽 +${g.pending_draw || 0}`;

      const isMyTurn = !g.finished && g.viewer_seat_id && g.current_seat_id === g.viewer_seat_id;
      const spot = document.getElementById("unoSpotlight");
      spot.className = `v10-spotlight${g.pending_draw > 0 ? " is-urgent" : isMyTurn ? " is-gold" : ""}`;
      document.getElementById("unoStatusText").textContent = g.summary || "霓虹 UNO 进行中…";

      // Wild Color Picker visibility
      const playableSet = new Set(Array.isArray(g.playable_card_ids) ? g.playable_card_ids : []);
      if (unoPendingWildCardId && (!isMyTurn || !playableSet.has(unoPendingWildCardId))) {
        unoPendingWildCardId = "";
      }
      document.getElementById("unoWildBar").hidden = !unoPendingWildCardId;

      // Controls
      const drawBtn = document.getElementById("unoDrawBtn");
      drawBtn.disabled = busy || !isMyTurn || Boolean(g.drawn_playable_card_id);
      document.getElementById("unoDrawLabel").textContent = g.pending_draw > 0
        ? `承接 +${g.pending_draw} 罚抽`
        : "摸一张牌";

      const passBtn = document.getElementById("unoPassBtn");
      passBtn.hidden = !g.can_pass;
      passBtn.disabled = busy;

      const callBtn = document.getElementById("unoCallBtn");
      callBtn.hidden = !g.can_call_uno;
      callBtn.disabled = busy;
      callBtn.classList.toggle("is-ready", Boolean(g.can_call_uno));

      // Catch UNO buttons
      const catchRow = document.getElementById("unoCatchRow");
      catchRow.replaceChildren();
      const seatsById = new Map((g.seats || []).map((s) => [s.seat_id, s]));
      if (g.viewer_seat_id && !g.finished) {
        (g.catchable_seat_ids || []).forEach((sid) => {
          const target = seatsById.get(sid);
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "v10-btn is-crimson uno-catch-btn";
          btn.disabled = busy;
          btn.textContent = `抓包举报 ${target ? target.name : sid} (+2)`;
          btn.addEventListener("click", () => {
            sendAction("uno", { action: "catch_uno", target_seat_id: sid }, "举报失败");
          });
          catchRow.appendChild(btn);
        });
      }

      document.getElementById("unoRematchBtn").hidden = !g.finished;
      const winBanner = document.getElementById("unoWinnerBanner");
      winBanner.hidden = !g.finished;
      if (g.finished) winBanner.textContent = g.winner_label || "本局结束";

      // Fanned Neon Hand
      const hand = Array.isArray(g.my_hand) ? g.my_hand : [];
      document.getElementById("unoHandMeta").textContent = !g.viewer_seat_id
        ? "观众席观战中（手牌保密）"
        : `${hand.length} 张手牌${isMyTurn ? ` · 可打出 ${playableSet.size} 张` : ""}`;
      const handEl = document.getElementById("unoHandCards");
      handEl.replaceChildren();
      if (!g.viewer_seat_id) {
        const sp = document.createElement("span");
        sp.className = "v10-sub-meta";
        sp.textContent = "你正在观战霓虹 UNO 派对。";
        handEl.appendChild(sp);
      } else if (!hand.length) {
        const sp = document.createElement("span");
        sp.className = "v10-sub-meta";
        sp.textContent = g.finished ? "手牌已全部清空！" : "暂无手牌";
        handEl.appendChild(sp);
      } else {
        hand.forEach((card) => {
          const playable = isMyTurn && playableSet.has(card.id);
          const sym = UNO_SYMBOLS[card.value] || String(card.value);
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `uno-card uno-c-${card.color || "wild"}${playable ? " is-playable" : ""}${unoPendingWildCardId === card.id ? " is-selected" : ""}`;
          btn.disabled = busy || !playable;

          const topC = document.createElement("span");
          topC.className = "uno-card-corner";
          topC.textContent = sym;
          const mid = document.createElement("span");
          mid.className = "uno-card-center";
          mid.textContent = sym;
          const botC = document.createElement("span");
          botC.className = "uno-card-corner is-bot";
          botC.textContent = sym;
          btn.append(topC, mid, botC);

          if (playable) {
            btn.addEventListener("click", () => {
              if (card.color === "wild") {
                unoPendingWildCardId = unoPendingWildCardId === card.id ? "" : card.id;
                renderKeys.uno = "";
                renderUno();
              } else {
                unoPendingWildCardId = "";
                sendAction("uno", { action: "play_card", card_id: card.id }, "出牌失败");
              }
            });
          }
          handEl.appendChild(btn);
        });
      }

      renderHistoryItems(document.getElementById("unoHistory"), g.events, "等待第一位牌手出牌…");
      drawUnoCanvas(performance.now());
      ensureRaf();
      host.icons();
    }

    /* ======================================================================
       GAME 35: 《灵魂画手传声筒》 (Draw Relay / Evolution Cinema)
       ====================================================================== */

    function stopDrAutoPlay() {
      if (drAutoTimer) {
        window.clearInterval(drAutoTimer);
        drAutoTimer = 0;
      }
      drAutoPlaying = false;
      const btn = document.getElementById("drCinemaAuto");
      if (btn) btn.textContent = "自动放映";
    }

    function updateDrStrokeCounter() {
      const el = document.getElementById("drStrokeCount");
      if (el) el.textContent = `${drStrokes.length} 笔`;
      const btn = document.getElementById("drDrawSubmitBtn");
      if (btn) btn.disabled = busy || drStrokes.length === 0;
    }

    function redrawDrSketchpad() {
      const canvas = document.getElementById("drDrawCanvas");
      if (!canvas) return;
      renderStrokesToCanvas(canvas, drStrokes, getTheme() === "light");
      updateDrStrokeCounter();
    }

    function handleDrawRelayFx(g) {
      const fx = g?.last_fx;
      if (!fx || !fx.id || fx.id === lastFxId.draw_relay) return;
      lastFxId.draw_relay = fx.id;
      const sfx = getSfx();
      if (fx.kind === "relay_step_advance") {
        sfx.chime?.();
      } else if (fx.kind === "relay_cinema_start") {
        sfx.win?.();
      } else if (fx.kind === "relay_finish") {
        host.celebrate?.("victory");
        sfx.win?.();
      }
    }

    function renderDrawRelay() {
      const room = host.getRoom();
      if (room?.game_type !== "draw_relay") return;
      syncPartyDefaults(room);

      const stage = document.getElementById("drawRelayStage");
      const lobby = document.getElementById("drLobby");
      const arena = document.getElementById("drArena");
      const g = room.game;
      const inLobby = !g || room.status === "setup";

      const key = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.draw_relay)}`
        : `game:${g.seq}:${g.phase}:${g.step_index}:${g.cinema_chain_index}:${g.cinema_step_index}:${g.finished ? `${drLocalChainIdx}:${drLocalStepIdx}` : ""}:${g.my_submitted ? 1 : 0}:${g.viewer_seat_id || ""}:${drAutoPlaying ? 1 : 0}:${busy ? 1 : 0}`;
      if (key === renderKeys.draw_relay) return;
      renderKeys.draw_relay = key;

      const stepPill = document.getElementById("drStepPill");
      const submitPill = document.getElementById("drSubmitPill");

      if (inLobby) {
        stopDrAutoPlay();
        stage.dataset.drPhase = "lobby";
        lobby.hidden = false;
        arena.hidden = true;
        stepPill.textContent = "派对大厅";
        submitPill.textContent = `${lobbyOpts.draw_relay.target_players} 人接力`;

        syncToggleBtn(document.getElementById("drOptFillAi"), lobbyOpts.draw_relay.fill_ai);
        document.querySelectorAll("[data-dr-count]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.drCount) === Number(lobbyOpts.draw_relay.target_players));
        });
        document.querySelectorAll("[data-dr-steps]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.drSteps) === Number(lobbyOpts.draw_relay.total_steps));
        });
        renderLobbySeats(
          document.getElementById("drLobbySeats"),
          document.getElementById("drLobbySeatCount"),
          document.getElementById("drJoinBtn"),
          document.getElementById("drStartBtn"),
          room,
          "draw_relay",
          3,
        );
        host.icons();
        return;
      }

      lobby.hidden = true;
      arena.hidden = false;
      stage.dataset.drPhase = g.phase || "prompt";
      handleDrawRelayFx(g);

      const totalSteps = Number(g.total_steps || 3);
      const inCinema = g.phase === "cinema" || g.phase === "finished";
      stepPill.textContent = inCinema
        ? (g.finished ? "画廊圆满收官" : "演变影院放映中")
        : `第 ${(g.step_index || 0) + 1}/${totalSteps} 步 · ${DR_STEP_LABELS[g.phase] || g.phase}`;
      submitPill.textContent = inCinema
        ? `共 ${(g.chains || []).length} 条脑洞链`
        : `已交卷 ${(g.submitted_seat_ids || []).length}/${(g.seats || []).length}`;

      document.getElementById("drStatusText").textContent = g.summary || "灵魂画手接力中…";
      const spot = document.getElementById("drSpotlight");
      spot.className = `v10-spotlight${inCinema ? " is-gold" : " is-jade"}`;

      // Simultaneous Seat Status Rail
      const rail = document.getElementById("drSeatsRail");
      rail.replaceChildren();
      (g.seats || []).forEach((s) => {
        const pill = document.createElement("span");
        pill.className = `dr-seat-pill${s.submitted || inCinema ? " is-done" : ""}`;
        pill.textContent = `${s.name} · ${inCinema ? "已完赛" : s.submitted ? "✓ 已交卷" : "✎ 创作中"}`;
        rail.appendChild(pill);
      });

      const textPanel = document.getElementById("drTextPanel");
      const drawPanel = document.getElementById("drDrawPanel");
      const waitCard = document.getElementById("drWaitCard");
      const cinemaPanel = document.getElementById("drCinemaPanel");
      textPanel.hidden = true;
      drawPanel.hidden = true;
      waitCard.hidden = true;
      cinemaPanel.hidden = true;

      if (!inCinema) {
        stopDrAutoPlay();
        // Reset local strokes ONLY when genuinely entering a new step!
        const nextStepKey = `${room.room_id}:${g.step_index}:${g.phase}`;
        if (nextStepKey !== drStepKey) {
          drStepKey = nextStepKey;
          drStrokes = [];
          drActiveStroke = null;
          const inp = document.getElementById("drTextInput");
          if (inp) inp.value = "";
        }

        const task = g.my_task;
        if (!task) {
          waitCard.hidden = false;
          document.getElementById("drWaitSub").textContent = "你正在观众席观战，待全员创作完成后将一起进入「演变影院」欣赏魔性进化史！";
        } else if (task.submitted || g.my_submitted) {
          waitCard.hidden = false;
          document.getElementById("drWaitSub").textContent = `已交卷 ${(g.submitted_seat_ids || []).length}/${(g.seats || []).length}，等待其余真人玩家提交…`;
        } else if (task.kind === "prompt" || task.kind === "guess") {
          textPanel.hidden = false;
          const isGuess = task.kind === "guess";
          const viewWrap = document.getElementById("drViewCanvasWrap");
          viewWrap.hidden = !isGuess;
          document.getElementById("drInspireBtn").hidden = isGuess;
          document.getElementById("drTextHeading").textContent = isGuess
            ? "仔细观察上家的灵魂画作，猜猜 TA 画了什么！"
            : "写下一句脑洞大开的出题词（2–40 字）";
          const inp = document.getElementById("drTextInput");
          if (inp) {
            inp.placeholder = isGuess ? "输入你的爆笑猜词…" : "例如：在火山口吃火锅的企鹅…";
          }
          document.getElementById("drTextSubmitBtn").disabled = busy;
          if (isGuess) {
            const vKey = `${room.room_id}:${g.step_index}:${(task.input_strokes || []).length}`;
            if (vKey !== drLastViewKey) {
              drLastViewKey = vKey;
              renderStrokesToCanvas(document.getElementById("drViewCanvas"), task.input_strokes || [], getTheme() === "light");
            }
          }
        } else if (task.kind === "draw") {
          drawPanel.hidden = false;
          document.getElementById("drDrawPromptBanner").textContent = `「${task.input_text || "自由发挥"}」`;
          redrawDrSketchpad();
        }
      } else {
        // Evolution Cinema Mode!
        cinemaPanel.hidden = false;
        const chains = Array.isArray(g.chains) ? g.chains : [];
        const cIdx = clamp(
          Number(g.finished ? drLocalChainIdx : g.cinema_chain_index || 0),
          0,
          Math.max(0, chains.length - 1),
        );
        const chain = chains[cIdx];
        const entries = Array.isArray(chain?.entries) ? chain.entries : [];
        const sIdx = clamp(
          Number(g.finished ? drLocalStepIdx : g.cinema_step_index || 0),
          0,
          Math.max(0, entries.length - 1),
        );
        if (!g.finished) {
          drLocalChainIdx = cIdx;
          drLocalStepIdx = sIdx;
        }
        const entry = entries[sIdx];

        const canNav = Boolean(g.finished || g.viewer_seat_id);
        const tabsEl = document.getElementById("drChainTabs");
        tabsEl.replaceChildren();
        chains.forEach((ch, idx) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `v10-opt-pill${idx === cIdx ? " is-active" : ""}`;
          btn.textContent = `链 #${idx + 1} · ${shortName(ch.owner_name, 5)}`;
          btn.disabled = busy || !canNav;
          btn.addEventListener("click", () => {
            stopDrAutoPlay();
            if (g.finished) {
              drLocalChainIdx = idx;
              drLocalStepIdx = 0;
              renderKeys.draw_relay = "";
              renderDrawRelay();
            } else {
              sendAction("draw_relay", { action: "cinema_select", chain_index: idx, step_index: 0 }, "切换作品链失败");
            }
          });
          tabsEl.appendChild(btn);
        });

        document.getElementById("drCinemaHeader").textContent = chain
          ? `演变影院 · ${chain.owner_name} 的脑洞链（第 ${sIdx + 1}/${entries.length} 帧）`
          : "演变影院";
        document.getElementById("drCinemaAuthor").textContent = entry
          ? `${DR_STEP_LABELS[entry.kind] || entry.kind} · ${entry.author_name}`
          : "";

        const textCard = document.getElementById("drCinemaTextCard");
        const canvasWrap = document.getElementById("drCinemaCanvasWrap");
        if (entry?.kind === "draw") {
          textCard.hidden = true;
          canvasWrap.hidden = false;
          const ck = `${room.room_id}:${cIdx}:${sIdx}:${getTheme()}`;
          if (ck !== drLastCinemaKey) {
            drLastCinemaKey = ck;
            renderStrokesToCanvas(document.getElementById("drCinemaCanvas"), entry.strokes || [], getTheme() === "light");
          }
        } else {
          textCard.hidden = false;
          canvasWrap.hidden = true;
          document.getElementById("drCinemaKindBadge").textContent = entry?.kind === "prompt" ? "原始脑洞出题" : "灵魂看图猜词";
          document.getElementById("drCinemaTextBody").textContent = entry?.text ? `「${entry.text}」` : "…";
        }

        const timeline = document.getElementById("drCinemaTimeline");
        timeline.replaceChildren();
        entries.forEach((en, idx) => {
          const dot = document.createElement("button");
          dot.type = "button";
          dot.className = `dr-step-dot${idx === sIdx ? " is-active" : ""}`;
          dot.textContent = `${idx + 1}. ${DR_STEP_LABELS[en.kind] || en.kind}`;
          dot.disabled = busy || !canNav;
          dot.addEventListener("click", () => {
            stopDrAutoPlay();
            if (g.finished) {
              drLocalStepIdx = idx;
              renderKeys.draw_relay = "";
              renderDrawRelay();
            } else {
              sendAction("draw_relay", { action: "cinema_select", chain_index: cIdx, step_index: idx }, "跳帧失败");
            }
          });
          timeline.appendChild(dot);
        });

        const hasSeat = Boolean(g.viewer_seat_id);
        document.getElementById("drCinemaPrev").disabled = busy || !canNav;
        document.getElementById("drCinemaNext").disabled = busy || !canNav;
        document.getElementById("drCinemaAuto").disabled = !canNav;
        document.getElementById("drCinemaAuto").textContent = drAutoPlaying ? "暂停放映" : "自动放映";
        document.getElementById("drCinemaFinish").hidden = Boolean(g.finished);
        document.getElementById("drCinemaFinish").disabled = busy || !hasSeat;
        document.getElementById("drRematchBtn").hidden = !g.finished;
      }

      renderHistoryItems(document.getElementById("drHistory"), g.events, "灵魂画手准备就绪…");
      host.icons();
    }

    /* ======================================================================
       GAME 36: 《星曜德州扑克》 (Starlight Texas Hold'em)
       ====================================================================== */

    function drawPokerCard(ctx, x, y, w, h, card, { faceDown = false, winning = false, now = 0, lite = false } = {}) {
      ctx.save();
      const lift = winning ? -5 : 0;
      const cy = y + lift;

      if (winning) {
        ctx.shadowColor = "rgba(251, 191, 36, 0.85)";
        ctx.shadowBlur = lite ? 6 : 14 + Math.sin(now * 0.008) * 5;
      }

      roundRectPath(ctx, x, cy, w, h, 7);
      if (faceDown || !card) {
        const bg = ctx.createLinearGradient(x, cy, x + w, cy + h);
        bg.addColorStop(0, "#10352a");
        bg.addColorStop(1, "#071a14");
        ctx.fillStyle = bg;
        ctx.fill();
        ctx.strokeStyle = "rgba(240, 185, 91, 0.72)";
        ctx.lineWidth = 1.5;
        ctx.stroke();

        ctx.strokeStyle = "rgba(240, 185, 91, 0.3)";
        ctx.lineWidth = 1;
        roundRectPath(ctx, x + 4, cy + 4, w - 8, h - 8, 4);
        ctx.stroke();
        ctx.fillStyle = "#f0b95b";
        ctx.font = `700 ${Math.round(w * 0.36)}px sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("✦", x + w / 2, cy + h / 2);
      } else {
        const fg = ctx.createLinearGradient(x, cy, x, cy + h);
        fg.addColorStop(0, "#ffffff");
        fg.addColorStop(1, "#edf2f7");
        ctx.fillStyle = fg;
        ctx.fill();
        ctx.strokeStyle = winning ? "#f59e0b" : "rgba(15, 23, 42, 0.28)";
        ctx.lineWidth = winning ? 2.6 : 1.2;
        ctx.stroke();

        const isRed = card.suit === "H" || card.suit === "D";
        ctx.fillStyle = isRed ? "#dc2626" : "#0f172a";
        ctx.font = `900 ${Math.max(10, Math.round(w * 0.28))}px "JetBrains Mono", monospace`;
        ctx.textAlign = "left";
        ctx.textBaseline = "top";
        ctx.fillText(card.rank_label || String(card.rank || ""), x + 5, cy + 4);

        ctx.font = `800 ${Math.max(14, Math.round(w * 0.5))}px sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(card.suit_symbol || "", x + w / 2, cy + h * 0.6);
      }
      ctx.restore();
    }

    function drawChipStack(ctx, x, y, amount) {
      if (!amount || amount <= 0) return;
      const layers = clamp(Math.ceil(Math.log10(amount + 10)), 1, 5);
      const colors = ["#10b981", "#38bdf8", "#f59e0b", "#e11d48", "#a855f7"];
      ctx.save();
      for (let i = 0; i < layers; i += 1) {
        const ly = y - i * 3.5;
        ctx.beginPath();
        ctx.ellipse(x, ly, 11, 5.5, 0, 0, Math.PI * 2);
        ctx.fillStyle = colors[i % colors.length];
        ctx.fill();
        ctx.strokeStyle = "#fffbeb";
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
      ctx.restore();
    }

    function drawTexasHoldemCanvas(now) {
      const room = host.getRoom();
      const g = room?.game;
      const canvas = document.getElementById("thCanvas");
      if (!canvas || room?.game_type !== "texas_holdem" || !g) return;

      const W = 660;
      const H = 420;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const lite = isLite();

      // 1. Cached Luxury Nocturne Casino Oval Table
      const bg = getCachedBackdrop("th", W, H, (bctx, bw, bh, light) => {
        bctx.fillStyle = light ? "#dbece4" : "#050d0b";
        bctx.fillRect(0, 0, bw, bh);

        const cx = bw / 2;
        const cy = bh / 2;

        // Outer brushed champagne-gold & mahogany rail
        bctx.save();
        roundRectPath(bctx, 34, 42, bw - 68, bh - 84, 156);
        const railGrad = bctx.createLinearGradient(0, 42, 0, bh - 42);
        railGrad.addColorStop(0, light ? "#94642a" : "#3a2915");
        railGrad.addColorStop(0.5, light ? "#5e3d18" : "#1f160c");
        railGrad.addColorStop(1, light ? "#855823" : "#332412");
        bctx.fillStyle = railGrad;
        bctx.fill();
        bctx.strokeStyle = "rgba(240, 185, 91, 0.56)";
        bctx.lineWidth = 2.6;
        bctx.stroke();

        // Inner velvet emerald felt
        roundRectPath(bctx, 50, 58, bw - 100, bh - 116, 140);
        const felt = bctx.createRadialGradient(cx, cy - 12, 24, cx, cy, bw * 0.48);
        felt.addColorStop(0, "#155e43");
        felt.addColorStop(0.62, "#0c3d2c");
        felt.addColorStop(1, "#07241a");
        bctx.fillStyle = felt;
        bctx.fill();

        // Engraved golden felt inner track line
        roundRectPath(bctx, 64, 72, bw - 128, bh - 144, 126);
        bctx.strokeStyle = "rgba(240, 185, 91, 0.28)";
        bctx.lineWidth = 1.4;
        bctx.stroke();

        // Subtle casino watermark
        bctx.fillStyle = "rgba(240, 185, 91, 0.11)";
        bctx.font = '800 13px "JetBrains Mono", monospace';
        bctx.textAlign = "center";
        bctx.textBaseline = "middle";
        bctx.fillText("STARLIGHT CASINO · TEXAS HOLD'EM", cx, cy + 54);
        bctx.restore();
      });
      ctx.drawImage(bg, 0, 0, W, H);

      const cx = W / 2;
      const cy = H / 2;

      // 2. Center Pot Chip Stack + Pot Pill
      const pot = Number(g.pot || 0);
      drawChipStack(ctx, cx - 54, cy - 48, pot);
      roundRectPath(ctx, cx - 40, cy - 64, 108, 26, 13);
      ctx.fillStyle = "rgba(7, 20, 15, 0.88)";
      ctx.fill();
      ctx.strokeStyle = "rgba(240, 185, 91, 0.65)";
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.fillStyle = "#fde68a";
      ctx.font = '800 13px "JetBrains Mono", monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const sideCnt = Array.isArray(g.side_pots) && g.side_pots.length > 1 ? ` (${g.side_pots.length}池)` : "";
      ctx.fillText(`底池 ${pot}${sideCnt}`, cx + 14, cy - 51);

      // 3. 5 Community Cards (with golden aura on winning_card_ids!)
      const community = Array.isArray(g.community_cards) ? g.community_cards : [];
      const winningIds = new Set(Array.isArray(g.showdown?.winning_card_ids) ? g.showdown.winning_card_ids : []);
      const cardW = 50;
      const cardH = 70;
      const cardGap = 9;
      const startX = cx - (cardW * 5 + cardGap * 4) / 2;
      const cardY = cy - 26;

      for (let i = 0; i < 5; i += 1) {
        const x = startX + i * (cardW + cardGap);
        const card = community[i];
        if (!card) {
          roundRectPath(ctx, x, cardY, cardW, cardH, 7);
          ctx.strokeStyle = "rgba(240, 185, 91, 0.24)";
          ctx.lineWidth = 1.3;
          ctx.setLineDash([4, 4]);
          ctx.stroke();
          ctx.setLineDash([]);
        } else {
          drawPokerCard(ctx, x, cardY, cardW, cardH, card, {
            winning: winningIds.has(card.id),
            now,
            lite,
          });
        }
      }

      // 4. Orbiting Seated Players around the Casino Oval
      const seats = Array.isArray(g.seats) ? g.seats : [];
      // Rotate seat layout so viewer sits at bottom center (index 0 visually at +PI/2)
      const viewerIdx = Math.max(0, seats.findIndex((s) => s.seat_id === g.viewer_seat_id));

      seats.forEach((seat, rawIdx) => {
        const relIdx = (rawIdx - viewerIdx + seats.length) % seats.length;
        const pos = seatEllipsePos(relIdx, seats.length, cx, cy, 260, 152, Math.PI / 2);
        const isCurrent = seat.is_current && !g.finished;
        const isFolded = seat.folded || seat.busted;

        ctx.save();
        // ALL-IN Golden Beam Pillar
        if (seat.all_in && !seat.busted && !seat.folded) {
          const beam = ctx.createLinearGradient(pos.x, pos.y - 68, pos.x, pos.y + 18);
          beam.addColorStop(0, "rgba(251, 191, 36, 0)");
          beam.addColorStop(1, "rgba(251, 191, 36, 0.34)");
          ctx.fillStyle = beam;
          ctx.fillRect(pos.x - 24, pos.y - 68, 48, 86);
        }

        if (isFolded) ctx.globalAlpha = 0.5;

        // Mini hole cards (backs during hand, face-up at Showdown!)
        const revealed = Array.isArray(seat.hole_cards) && seat.hole_cards.length === 2;
        if (!seat.busted && !seat.folded) {
          const mcw = 24;
          const mch = 34;
          const my = pos.y - 44;
          drawPokerCard(ctx, pos.x - mcw - 1, my, mcw, mch, revealed ? seat.hole_cards[0] : null, {
            faceDown: !revealed,
            winning: revealed && winningIds.has(seat.hole_cards[0].id),
            now,
            lite,
          });
          drawPokerCard(ctx, pos.x + 1, my, mcw, mch, revealed ? seat.hole_cards[1] : null, {
            faceDown: !revealed,
            winning: revealed && winningIds.has(seat.hole_cards[1].id),
            now,
            lite,
          });
        }

        // Player Name & Chips Capsule
        const bw = 112;
        const bh = 42;
        roundRectPath(ctx, pos.x - bw / 2, pos.y - 8, bw, bh, 11);
        ctx.fillStyle = seat.seat_id === g.viewer_seat_id
          ? "rgba(13, 52, 40, 0.94)"
          : "rgba(9, 17, 22, 0.9)";
        ctx.fill();
        ctx.strokeStyle = isCurrent
          ? "#fbbf24"
          : seat.all_in
          ? "#f59e0b"
          : seat.seat_id === g.viewer_seat_id
          ? "#22c58b"
          : "rgba(148, 198, 178, 0.34)";
        ctx.lineWidth = isCurrent ? 2.8 : 1.3;
        ctx.stroke();

        // Active turn animated golden pulse ring
        if (isCurrent && !lite) {
          ctx.strokeStyle = `rgba(251, 191, 36, ${0.38 + 0.36 * Math.sin(now * 0.007)})`;
          ctx.lineWidth = 2;
          roundRectPath(ctx, pos.x - bw / 2 - 4, pos.y - 12, bw + 8, bh + 8, 14);
          ctx.stroke();
        }

        ctx.fillStyle = "#eef5f1";
        ctx.font = '800 11.5px "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(shortName(seat.name, 6), pos.x, pos.y + 4);

        ctx.fillStyle = "#fde68a";
        ctx.font = '800 11.5px "JetBrains Mono", monospace';
        ctx.fillText(`🪙 ${seat.chips}`, pos.x, pos.y + 20);

        // Last action micro-badge below capsule
        if (seat.last_action) {
          const act = shortName(seat.last_action, 9);
          const aw = Math.max(54, act.length * 9 + 12);
          roundRectPath(ctx, pos.x - aw / 2, pos.y + bh - 4, aw, 16, 8);
          ctx.fillStyle = seat.all_in
            ? "#d97706"
            : seat.folded
            ? "#475569"
            : "#0f766e";
          ctx.fill();
          ctx.fillStyle = "#ffffff";
          ctx.font = '700 9.5px "PingFang SC", sans-serif';
          ctx.fillText(act, pos.x, pos.y + bh + 4);
        }

        // Dealer / SB / BB Pucks on left shoulder
        let roleBadge = "";
        let roleCol = "#fbbf24";
        let roleTxt = "#1c1002";
        if (seat.is_dealer) {
          roleBadge = "D";
        } else if (seat.is_sb) {
          roleBadge = "SB";
          roleCol = "#38bdf8";
          roleTxt = "#062030";
        } else if (seat.is_bb) {
          roleBadge = "BB";
          roleCol = "#f97316";
          roleTxt = "#ffffff";
        }
        if (roleBadge) {
          ctx.beginPath();
          ctx.arc(pos.x - bw / 2 + 4, pos.y - 6, 11, 0, Math.PI * 2);
          ctx.fillStyle = roleCol;
          ctx.fill();
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1.3;
          ctx.stroke();
          ctx.fillStyle = roleTxt;
          ctx.font = '900 9.5px "JetBrains Mono", monospace';
          ctx.fillText(roleBadge, pos.x - bw / 2 + 4, pos.y - 5.5);
        }

        // Current street bet chip + pill towards center
        if (Number(seat.bet || 0) > 0) {
          const bx = pos.x + (cx - pos.x) * 0.34;
          const by = pos.y + (cy - pos.y) * 0.34;
          drawChipStack(ctx, bx - 16, by + 2, seat.bet);
          roundRectPath(ctx, bx - 2, by - 9, 40, 18, 9);
          ctx.fillStyle = "rgba(8, 20, 16, 0.88)";
          ctx.fill();
          ctx.fillStyle = "#5eead4";
          ctx.font = '800 10.5px "JetBrains Mono", monospace';
          ctx.fillText(String(seat.bet), bx + 18, by);
        }

        ctx.restore();
      });

      drawAndTickParticles(ctx, "texas_holdem", now);
    }

    function handleTexasHoldemFx(g) {
      const fx = g?.last_fx;
      if (!fx || !fx.id || fx.id === lastFxId.texas_holdem) return;
      lastFxId.texas_holdem = fx.id;
      const sfx = getSfx();

      if (fx.kind === "holdem_allin") {
        flashBanner("thFxBanner", `🔥 ${fx.name || "玩家"} ALL-IN 全下！`);
        spawnParticles("texas_holdem", 330, 210, ["#fbbf24", "#fde68a", "#f97316"], 34, 2.2, 5.8);
        sfx.check?.();
      } else if (fx.kind === "holdem_street") {
        flashBanner("thFxBanner", `进入${TH_STREET_LABELS[fx.street] || fx.street} · 亮出公共牌`, "", 1900);
        sfx.card?.();
      } else if (fx.kind === "holdem_showdown") {
        const wNames = (fx.winners || []).map((w) => `${w.name}(${w.hand_name} +${w.payout})`).join(" / ");
        flashBanner("thFxBanner", `🏆 摊牌：${wNames || "结算完毕"}`, "", 3200);
        spawnParticles("texas_holdem", 330, 210, ["#fbbf24", "#22c58b", "#fde68a"], 32);
        sfx.win?.();
      } else if (fx.kind === "holdem_win") {
        flashBanner("thFxBanner", `👑 ${fx.winner_label || "牌桌冠军加冕！"}`, "", 4000);
        if ((fx.winner_seat_ids || []).includes(g.viewer_seat_id)) {
          host.celebrate?.("blackjack");
          sfx.win?.();
        }
      } else if (fx.kind === "holdem_bet") {
        sfx.wood?.();
      }
    }

    function renderTexasHoldem() {
      const room = host.getRoom();
      if (room?.game_type !== "texas_holdem") return;
      syncPartyDefaults(room);

      const stage = document.getElementById("texasHoldemStage");
      const lobby = document.getElementById("thLobby");
      const arena = document.getElementById("thArena");
      const g = room.game;
      const inLobby = !g || room.status === "setup";

      const key = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.texas_holdem)}`
        : `game:${g.seq}:${g.phase}:${g.street}:${g.hand_number}:${g.pot}:${g.viewer_seat_id || ""}:${busy ? 1 : 0}`;
      if (key === renderKeys.texas_holdem) return;
      renderKeys.texas_holdem = key;

      const handPill = document.getElementById("thHandPill");
      const streetPill = document.getElementById("thStreetPill");
      const blindsPill = document.getElementById("thBlindsPill");

      if (inLobby) {
        stage.dataset.thPhase = "lobby";
        lobby.hidden = false;
        arena.hidden = true;
        handPill.textContent = "派对大厅";
        streetPill.textContent = `${lobbyOpts.texas_holdem.target_players} 人牌桌`;
        blindsPill.textContent = `${lobbyOpts.texas_holdem.starting_chips} 筹码 · ${lobbyOpts.texas_holdem.max_hands} 局`;

        syncToggleBtn(document.getElementById("thOptFillAi"), lobbyOpts.texas_holdem.fill_ai);
        document.querySelectorAll("[data-th-count]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.thCount) === Number(lobbyOpts.texas_holdem.target_players));
        });
        document.querySelectorAll("[data-th-chips]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.thChips) === Number(lobbyOpts.texas_holdem.starting_chips));
        });
        document.querySelectorAll("[data-th-hands]").forEach((btn) => {
          btn.classList.toggle("is-active", Number(btn.dataset.thHands) === Number(lobbyOpts.texas_holdem.max_hands));
        });
        renderLobbySeats(
          document.getElementById("thLobbySeats"),
          document.getElementById("thLobbySeatCount"),
          document.getElementById("thJoinBtn"),
          document.getElementById("thStartBtn"),
          room,
          "texas_holdem",
          2,
        );
        host.icons();
        return;
      }

      lobby.hidden = true;
      arena.hidden = false;
      stage.dataset.thPhase = g.phase || "preflop";
      handleTexasHoldemFx(g);

      handPill.textContent = `第 ${g.hand_number || 1}/${g.max_hands || 8} 手`;
      streetPill.textContent = TH_STREET_LABELS[g.street] || g.street || "翻牌前";
      blindsPill.textContent = `盲注 ${g.small_blind || 10}/${g.big_blind || 20}`;

      const isMyTurn = !g.finished && g.viewer_seat_id && g.current_seat_id === g.viewer_seat_id;
      const spot = document.getElementById("thSpotlight");
      spot.className = `v10-spotlight${g.phase === "showdown" || g.finished ? " is-gold" : isMyTurn ? " is-jade" : ""}`;
      document.getElementById("thStatusText").textContent = g.summary || "德州扑克激战中…";

      // Viewer Hole Cards Tray
      const myCardsEl = document.getElementById("thMyCards");
      myCardsEl.replaceChildren();
      const myCards = Array.isArray(g.my_cards) ? g.my_cards : [];
      const winningIds = new Set(Array.isArray(g.showdown?.winning_card_ids) ? g.showdown.winning_card_ids : []);
      if (!myCards.length) {
        for (let i = 0; i < 2; i += 1) {
          const back = document.createElement("div");
          back.className = "th-playing-card is-back";
          back.textContent = "✦";
          myCardsEl.appendChild(back);
        }
      } else {
        myCards.forEach((c) => {
          const isRed = c.suit === "H" || c.suit === "D";
          const div = document.createElement("div");
          div.className = `th-playing-card${isRed ? " is-red" : ""}${winningIds.has(c.id) ? " is-winning" : ""}`;
          const cr = document.createElement("span");
          cr.className = "th-card-corner";
          cr.textContent = c.rank_label || String(c.rank);
          const su = document.createElement("span");
          su.className = "th-card-suit";
          su.textContent = c.suit_symbol || "";
          div.append(cr, su);
          myCardsEl.appendChild(div);
        });
      }

      const mySeat = (g.seats || []).find((s) => s.seat_id === g.viewer_seat_id);
      document.getElementById("thHandName").textContent = !g.viewer_seat_id
        ? "观众席观战中"
        : g.my_hand_name
        ? `当前牌型：${g.my_hand_name}`
        : (mySeat?.folded ? "本手已弃牌" : "翻牌前起手牌");
      document.getElementById("thMyStackMeta").textContent = mySeat
        ? `筹码 ${mySeat.chips} ｜ 本轮下注 ${mySeat.bet}`
        : `底池 ${g.pot || 0}`;

      // Tactical Bet Console
      const legal = g.legal_actions || {};
      const betBox = document.getElementById("thBetControls");
      const showdownBox = document.getElementById("thShowdownDeck");
      const waitNote = document.getElementById("thWaitNote");

      const inShowdownOrEnd = g.phase === "showdown" || g.finished;
      betBox.hidden = inShowdownOrEnd || !g.viewer_seat_id;
      showdownBox.hidden = !inShowdownOrEnd;

      if (!inShowdownOrEnd && g.viewer_seat_id) {
        document.getElementById("thFoldBtn").disabled = busy || !legal.can_fold;
        document.getElementById("thCheckBtn").disabled = busy || !legal.can_check;
        const callBtn = document.getElementById("thCallBtn");
        callBtn.disabled = busy || !legal.can_call;
        callBtn.textContent = legal.can_call ? `跟注 ${legal.call_amount}` : "跟注";
        document.getElementById("thAllInBtn").disabled = busy || !legal.can_all_in;

        const raiseRow = document.getElementById("thRaiseRow");
        raiseRow.hidden = !legal.can_raise;
        if (legal.can_raise) {
          const minR = Number(legal.min_raise_to || 40);
          const maxR = Math.max(minR, Number(legal.max_raise_to || minR));
          const slider = document.getElementById("thRaiseSlider");
          const initKey = `${g.hand_number}:${g.street}:${g.current_bet}:${minR}:${maxR}`;
          slider.min = String(minR);
          slider.max = String(maxR);
          slider.step = String(Math.max(5, Number(g.small_blind || 10)));
          if (initKey !== thRaiseInitKey) {
            thRaiseInitKey = initKey;
            thRaiseVal = minR;
          }
          thRaiseVal = clamp(thRaiseVal, minR, maxR);
          slider.value = String(thRaiseVal);
          document.getElementById("thRaiseAmount").textContent = String(thRaiseVal);
          document.getElementById("thRaiseBtn").disabled = busy;
        }
        waitNote.hidden = Boolean(isMyTurn);
        waitNote.textContent = isMyTurn ? "" : "等待当前行动牌手决策…";
      } else if (inShowdownOrEnd) {
        waitNote.hidden = true;
        const sd = g.showdown;
        const winnersTxt = sd && Array.isArray(sd.winners) && sd.winners.length
          ? sd.winners.map((w) => `${w.name}（${w.hand_name} +${w.payout}）`).join(" ｜ ")
          : (g.winner_label || "本手结束");
        document.getElementById("thShowdownSummary").textContent = g.finished
          ? `${g.winner_label || "锦标赛收官"}`
          : `摊牌赢家：${winnersTxt}`;
        document.getElementById("thNextHandBtn").hidden = Boolean(g.finished);
        document.getElementById("thNextHandBtn").disabled = busy || !g.viewer_seat_id;
        document.getElementById("thEndMatchBtn").hidden = Boolean(g.finished);
        document.getElementById("thEndMatchBtn").disabled = busy || !g.viewer_seat_id;
        document.getElementById("thRematchBtn").hidden = !g.finished;
      } else {
        waitNote.hidden = false;
        waitNote.textContent = "你正在观众席观看星曜德州扑克锦标赛。";
      }

      renderHistoryItems(document.getElementById("thHistory"), g.events, "荷官已发牌，等待首位玩家行动…");
      drawTexasHoldemCanvas(performance.now());
      ensureRaf();
      host.icons();
    }

    /* ======================================================================
       Unified 60fps Animation Scheduler (Strictly Paused in Lite / Inactive!)
       ====================================================================== */

    function shouldAnimateActive() {
      if (isLite()) return false;
      const room = host.getRoom();
      if (!room?.game || room.status === "setup") return false;
      const t = room.game_type;
      return t === "werewolf" || t === "avalon" || t === "uno" || t === "texas_holdem";
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      const tick = (now) => {
        if (!shouldAnimateActive()) {
          rafId = 0;
          return;
        }
        const t = host.getRoom()?.game_type;
        if (t === "werewolf") drawWerewolfCanvas(now);
        else if (t === "avalon") drawAvalonCanvas(now);
        else if (t === "uno") drawUnoCanvas(now);
        else if (t === "texas_holdem") drawTexasHoldemCanvas(now);
        rafId = window.requestAnimationFrame(tick);
      };
      rafId = window.requestAnimationFrame(tick);
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      Object.values(fxParticles).forEach((arr) => { arr.length = 0; });
      stopDrAutoPlay();
    }

    function redrawActiveCanvas() {
      backdropCache.clear();
      const now = performance.now();
      const room = host.getRoom();
      const t = room?.game_type;
      if (!room?.game) return;
      if (t === "werewolf") drawWerewolfCanvas(now);
      else if (t === "avalon") drawAvalonCanvas(now);
      else if (t === "undercover") drawUndercoverVoteChart(room.game);
      else if (t === "uno") drawUnoCanvas(now);
      else if (t === "draw_relay") {
        drLastViewKey = "";
        drLastCinemaKey = "";
        renderKeys.draw_relay = "";
        renderDrawRelay();
      } else if (t === "texas_holdem") drawTexasHoldemCanvas(now);
      if (shouldAnimateActive()) ensureRaf();
    }

    function resetLocalState() {
      stopAllEffects();
      backdropCache.clear();
      defaultsRoomId = "";
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });
      Object.keys(lastFxId).forEach((k) => { lastFxId[k] = 0; });
      wwRoleFlipped = false;
      wwSelectedTarget = "";
      wwHoverSeat = "";
      avRoleFlipped = false;
      avSelectedTeam = [];
      avSelectedTarget = "";
      avHoverSeat = "";
      ucWordRevealed = false;
      ucSelectedTarget = "";
      unoPendingWildCardId = "";
      drStepKey = "";
      drStrokes = [];
      drActiveStroke = null;
      drLastViewKey = "";
      drLastCinemaKey = "";
      thRaiseInitKey = "";
    }

    function render() {
      const t = host.getRoom()?.game_type;
      if (!V10_GAMES.includes(t)) {
        if (rafId) {
          window.cancelAnimationFrame(rafId);
          rafId = 0;
        }
        stopDrAutoPlay();
        return;
      }
      if (t === "werewolf") renderWerewolf();
      else if (t === "avalon") renderAvalon();
      else if (t === "undercover") renderUndercover();
      else if (t === "uno") renderUno();
      else if (t === "draw_relay") renderDrawRelay();
      else if (t === "texas_holdem") renderTexasHoldem();
    }

    /* ======================================================================
       Event Bindings (Bound Once at Module Init)
       ====================================================================== */

    function bindEvents() {
      // Join Seat buttons across all 6 lobbies
      ["wwJoinBtn", "avJoinBtn", "ucJoinBtn", "unoJoinBtn", "drJoinBtn", "thJoinBtn"].forEach((id) => {
        document.getElementById(id)?.addEventListener("click", claimSeatFromLobby);
      });

      // Start & Rematch buttons across all 6 games
      const startMap = [
        ["wwStartBtn", "werewolf"],
        ["wwRematchBtn", "werewolf"],
        ["avStartBtn", "avalon"],
        ["avRematchBtn", "avalon"],
        ["ucStartBtn", "undercover"],
        ["ucRematchBtn", "undercover"],
        ["unoStartBtn", "uno"],
        ["unoRematchBtn", "uno"],
        ["drStartBtn", "draw_relay"],
        ["drRematchBtn", "draw_relay"],
        ["thStartBtn", "texas_holdem"],
        ["thRematchBtn", "texas_holdem"],
      ];
      startMap.forEach(([id, gameType]) => {
        document.getElementById(id)?.addEventListener("click", () => {
          sendAction(gameType, buildLobbyStartPayload(gameType), "开启派对失败");
        });
      });

      // ---------------- Werewolf Lobby & Actions ----------------
      document.getElementById("wwOptFillAi")?.addEventListener("click", () => {
        lobbyOpts.werewolf.fill_ai = !lobbyOpts.werewolf.fill_ai;
        renderKeys.werewolf = "";
        renderWerewolf();
      });
      document.querySelectorAll("[data-ww-preset]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const p = btn.dataset.wwPreset;
          lobbyOpts.werewolf.preset = p;
          lobbyOpts.werewolf.target_players = p === "9p_std" ? 9 : 6;
          renderKeys.werewolf = "";
          renderWerewolf();
        });
      });
      document.querySelectorAll("[data-ww-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const c = Number(btn.dataset.wwCount);
          lobbyOpts.werewolf.target_players = c;
          lobbyOpts.werewolf.preset = c >= 8 ? "9p_std" : "6p_fast";
          renderKeys.werewolf = "";
          renderWerewolf();
        });
      });
      document.querySelectorAll("[data-ww-speech]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.werewolf.ai_speech_mode = btn.dataset.wwSpeech;
          renderKeys.werewolf = "";
          renderWerewolf();
        });
      });
      document.getElementById("wwSpeechModeToggle")?.addEventListener("click", () => {
        const cur = host.getRoom()?.game?.ai_speech_mode || "llm";
        const next = cur === "llm" ? "rule" : "llm";
        sendAction("werewolf", { action: "set_speech_mode", mode: next, ai_speech_mode: next }, "切换 AI 发言模式失败");
      });
      document.getElementById("wwRoleCard")?.addEventListener("click", () => {
        wwRoleFlipped = !wwRoleFlipped;
        getSfx().flip?.();
        renderKeys.werewolf = "";
        renderWerewolf();
      });
      document.getElementById("wwKillBtn")?.addEventListener("click", () => {
        if (!wwSelectedTarget) return;
        sendAction("werewolf", { action: "night_kill", target_seat_id: wwSelectedTarget }, "锁定落刀失败");
      });
      const sendWolfChat = () => {
        const inp = document.getElementById("wwWolfChatInput");
        const txt = inp?.value?.trim() || "";
        if (!txt) return;
        sendAction("werewolf", { action: "wolf_chat", text: txt }, "发送狼队密语失败").then((res) => {
          if (res && inp) inp.value = "";
        });
      };
      document.getElementById("wwWolfChatSend")?.addEventListener("click", sendWolfChat);
      document.getElementById("wwWolfChatInput")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); sendWolfChat(); }
      });
      document.getElementById("wwSeerBtn")?.addEventListener("click", () => {
        if (!wwSelectedTarget) return;
        sendAction("werewolf", { action: "seer_check", target_seat_id: wwSelectedTarget }, "查验失败");
      });
      document.getElementById("wwWitchSaveBtn")?.addEventListener("click", () => {
        sendAction("werewolf", { action: "witch_action", sub_action: "save", witch_act: "save", mode: "save" }, "使用解药失败");
      });
      document.getElementById("wwWitchPoisonBtn")?.addEventListener("click", () => {
        if (!wwSelectedTarget) return;
        sendAction("werewolf", {
          action: "witch_action",
          sub_action: "poison",
          witch_act: "poison",
          mode: "poison",
          target_seat_id: wwSelectedTarget,
        }, "使用毒药失败");
      });
      document.getElementById("wwWitchPassBtn")?.addEventListener("click", () => {
        sendAction("werewolf", { action: "witch_action", sub_action: "pass", witch_act: "pass", mode: "pass" }, "跳过失败");
      });
      document.getElementById("wwHunterShootBtn")?.addEventListener("click", () => {
        if (!wwSelectedTarget) return;
        sendAction("werewolf", { action: "hunter_shoot", target_seat_id: wwSelectedTarget }, "开枪失败");
      });
      document.getElementById("wwHunterSkipBtn")?.addEventListener("click", () => {
        sendAction("werewolf", { action: "hunter_shoot", target_seat_id: "skip" }, "操作失败");
      });
      const sendWwSpeak = () => {
        const inp = document.getElementById("wwSpeakInput");
        const txt = inp?.value?.trim() || "";
        if (!txt) return;
        sendAction("werewolf", { action: "speak", text: txt }, "发言失败").then((res) => {
          if (res && inp) inp.value = "";
        });
      };
      document.getElementById("wwSpeakBtn")?.addEventListener("click", sendWwSpeak);
      document.getElementById("wwSpeakInput")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); sendWwSpeak(); }
      });
      document.getElementById("wwReadyVoteBtn")?.addEventListener("click", () => {
        sendAction("werewolf", { action: "ready_vote" }, "准备投票失败");
      });
      document.getElementById("wwAdvanceVoteBtn")?.addEventListener("click", () => {
        sendAction("werewolf", { action: "advance_to_vote" }, "进入投票失败");
      });
      document.getElementById("wwVoteBtn")?.addEventListener("click", () => {
        if (!wwSelectedTarget) return;
        sendAction("werewolf", { action: "vote", target_seat_id: wwSelectedTarget }, "投票失败");
      });
      document.getElementById("wwAbstainBtn")?.addEventListener("click", () => {
        sendAction("werewolf", { action: "vote", target_seat_id: "abstain" }, "弃票失败");
      });

      const wwCanvas = document.getElementById("wwCanvas");
      wwCanvas?.addEventListener("pointermove", (ev) => {
        const pt = canvasPoint(wwCanvas, ev, 640, 440);
        if (!pt) return;
        const hit = wwSeatHitboxes.find((b) => Math.hypot(pt.x - b.x, pt.y - b.y) <= b.r);
        const nextHover = hit ? hit.seat.seat_id : "";
        if (nextHover !== wwHoverSeat) {
          wwHoverSeat = nextHover;
          if (!rafId) drawWerewolfCanvas(performance.now());
        }
      });
      wwCanvas?.addEventListener("click", (ev) => {
        const pt = canvasPoint(wwCanvas, ev, 640, 440);
        const g = host.getRoom()?.game;
        if (!pt || !g) return;
        const valid = new Set(g.my_intel?.valid_targets || []);
        const hit = wwSeatHitboxes.find((b) => Math.hypot(pt.x - b.x, pt.y - b.y) <= b.r);
        if (hit && valid.has(hit.seat.seat_id)) {
          wwSelectedTarget = wwSelectedTarget === hit.seat.seat_id ? "" : hit.seat.seat_id;
          getSfx().chime?.();
          renderKeys.werewolf = "";
          renderWerewolf();
        }
      });

      // ---------------- Avalon Lobby & Actions ----------------
      document.getElementById("avOptFillAi")?.addEventListener("click", () => {
        lobbyOpts.avalon.fill_ai = !lobbyOpts.avalon.fill_ai;
        renderKeys.avalon = "";
        renderAvalon();
      });
      document.querySelectorAll("[data-av-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.avalon.target_players = Number(btn.dataset.avCount);
          renderKeys.avalon = "";
          renderAvalon();
        });
      });
      document.getElementById("avRoleCard")?.addEventListener("click", () => {
        avRoleFlipped = !avRoleFlipped;
        getSfx().flip?.();
        renderKeys.avalon = "";
        renderAvalon();
      });
      document.getElementById("avProposeBtn")?.addEventListener("click", () => {
        sendAction("avalon", { action: "propose_team", team_seat_ids: avSelectedTeam.slice() }, "提名失败").then((res) => {
          if (res) avSelectedTeam = [];
        });
      });
      document.getElementById("avApproveBtn")?.addEventListener("click", () => {
        sendAction("avalon", { action: "vote_team", approve: true }, "投票失败");
      });
      document.getElementById("avRejectBtn")?.addEventListener("click", () => {
        sendAction("avalon", { action: "vote_team", approve: false }, "投票失败");
      });
      document.getElementById("avQuestSuccessBtn")?.addEventListener("click", () => {
        sendAction("avalon", { action: "quest_vote", success: true }, "提交任务牌失败");
      });
      document.getElementById("avQuestFailBtn")?.addEventListener("click", () => {
        sendAction("avalon", { action: "quest_vote", success: false }, "提交破坏失败");
      });
      document.getElementById("avAssassinateBtn")?.addEventListener("click", () => {
        if (!avSelectedTarget) return;
        sendAction("avalon", { action: "assassinate", target_seat_id: avSelectedTarget }, "刺杀失败");
      });

      const avCanvas = document.getElementById("avCanvas");
      avCanvas?.addEventListener("pointermove", (ev) => {
        const pt = canvasPoint(avCanvas, ev, 640, 450);
        if (!pt) return;
        const hit = avSeatHitboxes.find((b) => Math.hypot(pt.x - b.x, pt.y - b.y) <= b.r);
        const nextHover = hit ? hit.seat.seat_id : "";
        if (nextHover !== avHoverSeat) {
          avHoverSeat = nextHover;
          if (!rafId) drawAvalonCanvas(performance.now());
        }
      });
      avCanvas?.addEventListener("click", (ev) => {
        const pt = canvasPoint(avCanvas, ev, 640, 450);
        const g = host.getRoom()?.game;
        if (!pt || !g) return;
        const avail = new Set(g.my_intel?.available_actions || []);
        const valid = new Set(g.my_intel?.valid_targets || []);
        const hit = avSeatHitboxes.find((b) => Math.hypot(pt.x - b.x, pt.y - b.y) <= b.r);
        if (!hit || !valid.has(hit.seat.seat_id)) return;
        const sid = hit.seat.seat_id;
        if (g.phase === "propose" && avail.has("propose_team")) {
          const req = Number(g.current_quest_size || 2);
          if (avSelectedTeam.includes(sid)) {
            avSelectedTeam = avSelectedTeam.filter((id) => id !== sid);
          } else if (avSelectedTeam.length < req) {
            avSelectedTeam = [...avSelectedTeam, sid];
          } else {
            host.showToast(`本次远征最多选择 ${req} 名骑士`);
            return;
          }
          getSfx().chime?.();
          renderKeys.avalon = "";
          renderAvalon();
        } else if (g.phase === "assassinate" && avail.has("assassinate")) {
          avSelectedTarget = avSelectedTarget === sid ? "" : sid;
          getSfx().chime?.();
          renderKeys.avalon = "";
          renderAvalon();
        }
      });

      // ---------------- Undercover Lobby & Actions ----------------
      document.getElementById("ucOptFillAi")?.addEventListener("click", () => {
        lobbyOpts.undercover.fill_ai = !lobbyOpts.undercover.fill_ai;
        renderKeys.undercover = "";
        renderUndercover();
      });
      document.getElementById("ucOptBlank")?.addEventListener("click", () => {
        lobbyOpts.undercover.include_blank = !lobbyOpts.undercover.include_blank;
        renderKeys.undercover = "";
        renderUndercover();
      });
      document.querySelectorAll("[data-uc-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.undercover.target_players = Number(btn.dataset.ucCount);
          renderKeys.undercover = "";
          renderUndercover();
        });
      });
      document.querySelectorAll("[data-uc-cat]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.undercover.category = btn.dataset.ucCat;
          renderKeys.undercover = "";
          renderUndercover();
        });
      });
      document.querySelectorAll("[data-uc-speech]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.undercover.ai_speech_mode = btn.dataset.ucSpeech;
          renderKeys.undercover = "";
          renderUndercover();
        });
      });
      document.getElementById("ucSpeechModeToggle")?.addEventListener("click", () => {
        const cur = host.getRoom()?.game?.ai_speech_mode || "llm";
        const next = cur === "llm" ? "rule" : "llm";
        sendAction("undercover", { action: "set_speech_mode", mode: next, ai_speech_mode: next }, "切换 AI 发言模式失败");
      });
      document.getElementById("ucWordCard")?.addEventListener("click", () => {
        ucWordRevealed = !ucWordRevealed;
        getSfx().flip?.();
        renderKeys.undercover = "";
        renderUndercover();
      });
      const sendUcSpeak = () => {
        const inp = document.getElementById("ucClueInput");
        const txt = inp?.value?.trim() || "";
        if (!txt) return;
        sendAction("undercover", { action: "speak", text: txt }, "提交线索失败").then((res) => {
          if (res && inp) inp.value = "";
        });
      };
      document.getElementById("ucSpeakBtn")?.addEventListener("click", sendUcSpeak);
      document.getElementById("ucClueInput")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); sendUcSpeak(); }
      });
      document.getElementById("ucVoteBtn")?.addEventListener("click", () => {
        if (!ucSelectedTarget) return;
        sendAction("undercover", { action: "vote", target_seat_id: ucSelectedTarget }, "投票失败").then((res) => {
          if (res) ucSelectedTarget = "";
        });
      });

      // ---------------- Neon UNO Lobby & Actions ----------------
      document.getElementById("unoOptFillAi")?.addEventListener("click", () => {
        lobbyOpts.uno.fill_ai = !lobbyOpts.uno.fill_ai;
        renderKeys.uno = "";
        renderUno();
      });
      document.getElementById("unoOptStack")?.addEventListener("click", () => {
        lobbyOpts.uno.stack_draw = !lobbyOpts.uno.stack_draw;
        renderKeys.uno = "";
        renderUno();
      });
      document.querySelectorAll("[data-uno-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.uno.target_players = Number(btn.dataset.unoCount);
          renderKeys.uno = "";
          renderUno();
        });
      });
      [["unoPickRed", "red"], ["unoPickYellow", "yellow"], ["unoPickGreen", "green"], ["unoPickBlue", "blue"]].forEach(([id, col]) => {
        document.getElementById(id)?.addEventListener("click", () => {
          if (!unoPendingWildCardId) return;
          const cid = unoPendingWildCardId;
          unoPendingWildCardId = "";
          sendAction("uno", { action: "play_card", card_id: cid, chosen_color: col }, "打出万用牌失败");
        });
      });
      document.getElementById("unoPickCancel")?.addEventListener("click", () => {
        unoPendingWildCardId = "";
        renderKeys.uno = "";
        renderUno();
      });
      document.getElementById("unoDrawBtn")?.addEventListener("click", () => {
        sendAction("uno", { action: "draw_card" }, "摸牌失败");
      });
      document.getElementById("unoPassBtn")?.addEventListener("click", () => {
        sendAction("uno", { action: "pass_turn" }, "跳过回合失败");
      });
      document.getElementById("unoCallBtn")?.addEventListener("click", () => {
        sendAction("uno", { action: "call_uno" }, "喊 UNO 失败");
      });
      const unoCanvas = document.getElementById("unoCanvas");
      unoCanvas?.addEventListener("click", (ev) => {
        const pt = canvasPoint(unoCanvas, ev, 620, 340);
        const box = unoDrawPileBox;
        const drawBtn = document.getElementById("unoDrawBtn");
        if (!pt || !box || !drawBtn || drawBtn.disabled) return;
        if (pt.x >= box.x && pt.x <= box.x + box.w && pt.y >= box.y && pt.y <= box.y + box.h) {
          sendAction("uno", { action: "draw_card" }, "摸牌失败");
        }
      });

      // ---------------- Draw Relay Lobby, Sketchpad & Cinema ----------------
      document.getElementById("drOptFillAi")?.addEventListener("click", () => {
        lobbyOpts.draw_relay.fill_ai = !lobbyOpts.draw_relay.fill_ai;
        renderKeys.draw_relay = "";
        renderDrawRelay();
      });
      document.querySelectorAll("[data-dr-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.draw_relay.target_players = Number(btn.dataset.drCount);
          renderKeys.draw_relay = "";
          renderDrawRelay();
        });
      });
      document.querySelectorAll("[data-dr-steps]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.draw_relay.total_steps = Number(btn.dataset.drSteps);
          renderKeys.draw_relay = "";
          renderDrawRelay();
        });
      });
      document.getElementById("drInspireBtn")?.addEventListener("click", () => {
        const inp = document.getElementById("drTextInput");
        if (!inp) return;
        inp.value = DR_INSPIRATIONS[Math.floor(Math.random() * DR_INSPIRATIONS.length)];
        getSfx().chime?.();
      });
      const submitDrText = () => {
        const g = host.getRoom()?.game;
        const inp = document.getElementById("drTextInput");
        const txt = inp?.value?.trim() || "";
        if (!g || !txt) return;
        const act = g.phase === "guess" ? "submit_guess" : "submit_prompt";
        sendAction("draw_relay", { action: act, text: txt }, "提交失败").then((res) => {
          if (res && inp) inp.value = "";
        });
      };
      document.getElementById("drTextSubmitBtn")?.addEventListener("click", submitDrText);
      document.getElementById("drTextInput")?.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); submitDrText(); }
      });

      // Sketchpad swatches, widths, undo, clear, pointer drawing
      document.querySelectorAll("[data-dr-color]").forEach((btn) => {
        btn.addEventListener("click", () => {
          drColor = btn.dataset.drColor || "#1e293b";
          document.querySelectorAll("[data-dr-color]").forEach((el) => {
            el.classList.toggle("is-active", el === btn);
          });
        });
      });
      document.querySelectorAll("[data-dr-width]").forEach((btn) => {
        btn.addEventListener("click", () => {
          drWidth = Number(btn.dataset.drWidth || 6);
          document.querySelectorAll("[data-dr-width]").forEach((el) => {
            el.classList.toggle("is-active", el === btn);
          });
        });
      });
      document.getElementById("drUndoBtn")?.addEventListener("click", () => {
        if (!drStrokes.length) return;
        drStrokes.pop();
        redrawDrSketchpad();
      });
      document.getElementById("drClearBtn")?.addEventListener("click", () => {
        drStrokes = [];
        drActiveStroke = null;
        redrawDrSketchpad();
      });
      document.getElementById("drDrawSubmitBtn")?.addEventListener("click", () => {
        if (!drStrokes.length) {
          host.showToast("画布还是空的，请至少画出一笔再交卷");
          return;
        }
        sendAction("draw_relay", { action: "submit_drawing", strokes: drStrokes }, "提交画作失败");
      });

      const drCanvas = document.getElementById("drDrawCanvas");
      drCanvas?.addEventListener("pointerdown", (ev) => {
        const g = host.getRoom()?.game;
        if (!g || g.phase !== "draw" || g.my_submitted) return;
        ev.preventDefault();
        const pt = canvasPoint(drCanvas, ev, 520, 360);
        if (!pt) return;
        if (drCanvas.setPointerCapture) {
          try { drCanvas.setPointerCapture(ev.pointerId); } catch (_err) { /* ignore */ }
        }
        drActiveStroke = {
          color: drColor,
          width: drWidth,
          points: [[Math.round(pt.x * 10) / 10, Math.round(pt.y * 10) / 10]],
        };
        drStrokes.push(drActiveStroke);
        redrawDrSketchpad();
      });
      drCanvas?.addEventListener("pointermove", (ev) => {
        if (!drActiveStroke) return;
        ev.preventDefault();
        const pt = canvasPoint(drCanvas, ev, 520, 360);
        if (!pt) return;
        const pts = drActiveStroke.points;
        const last = pts[pts.length - 1];
        if (!last || Math.hypot(pt.x - last[0], pt.y - last[1]) >= 2.2) {
          pts.push([Math.round(pt.x * 10) / 10, Math.round(pt.y * 10) / 10]);
          redrawDrSketchpad();
        }
      });
      const finishDrStroke = () => {
        if (!drActiveStroke) return;
        drActiveStroke = null;
        redrawDrSketchpad();
      };
      drCanvas?.addEventListener("pointerup", finishDrStroke);
      drCanvas?.addEventListener("pointercancel", finishDrStroke);

      // Evolution Cinema transport controls
      const stepDrLocal = (delta) => {
        const g = host.getRoom()?.game;
        const chains = Array.isArray(g?.chains) ? g.chains : [];
        if (!chains.length) return false;
        const total = Math.max(1, Number(g.total_steps || chains[0]?.entries?.length || 1));
        if (delta > 0) {
          if (drLocalStepIdx + 1 < total) {
            drLocalStepIdx += 1;
          } else if (drLocalChainIdx + 1 < chains.length) {
            drLocalChainIdx += 1;
            drLocalStepIdx = 0;
          } else {
            return false;
          }
        } else if (drLocalStepIdx > 0) {
          drLocalStepIdx -= 1;
        } else if (drLocalChainIdx > 0) {
          drLocalChainIdx -= 1;
          drLocalStepIdx = total - 1;
        }
        renderKeys.draw_relay = "";
        renderDrawRelay();
        return true;
      };
      document.getElementById("drCinemaPrev")?.addEventListener("click", () => {
        stopDrAutoPlay();
        if (host.getRoom()?.game?.finished) stepDrLocal(-1);
        else sendAction("draw_relay", { action: "cinema_prev" }, "切帧失败");
      });
      document.getElementById("drCinemaNext")?.addEventListener("click", () => {
        stopDrAutoPlay();
        if (host.getRoom()?.game?.finished) stepDrLocal(1);
        else sendAction("draw_relay", { action: "cinema_next" }, "切帧失败");
      });
      document.getElementById("drCinemaAuto")?.addEventListener("click", () => {
        if (drAutoPlaying) {
          stopDrAutoPlay();
          return;
        }
        drAutoPlaying = true;
        renderKeys.draw_relay = "";
        renderDrawRelay();
        drAutoTimer = window.setInterval(() => {
          const r = host.getRoom();
          const g = r?.game;
          if (!g || r.game_type !== "draw_relay" || (g.phase !== "cinema" && g.phase !== "finished")) {
            stopDrAutoPlay();
            return;
          }
          if (g.finished) {
            if (!stepDrLocal(1)) stopDrAutoPlay();
            return;
          }
          const chains = g.chains || [];
          const atLast = g.cinema_chain_index >= chains.length - 1
            && g.cinema_step_index >= (g.total_steps || 1) - 1;
          if (atLast) {
            stopDrAutoPlay();
            return;
          }
          sendAction("draw_relay", { action: "cinema_next" }, "自动放映失败");
        }, 2500);
      });
      document.getElementById("drCinemaFinish")?.addEventListener("click", () => {
        stopDrAutoPlay();
        sendAction("draw_relay", { action: "finish_cinema" }, "结算失败");
      });

      // ---------------- Texas Hold'em Lobby & Bet Controls ----------------
      document.getElementById("thOptFillAi")?.addEventListener("click", () => {
        lobbyOpts.texas_holdem.fill_ai = !lobbyOpts.texas_holdem.fill_ai;
        renderKeys.texas_holdem = "";
        renderTexasHoldem();
      });
      document.querySelectorAll("[data-th-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.texas_holdem.target_players = Number(btn.dataset.thCount);
          renderKeys.texas_holdem = "";
          renderTexasHoldem();
        });
      });
      document.querySelectorAll("[data-th-chips]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.texas_holdem.starting_chips = Number(btn.dataset.thChips);
          renderKeys.texas_holdem = "";
          renderTexasHoldem();
        });
      });
      document.querySelectorAll("[data-th-hands]").forEach((btn) => {
        btn.addEventListener("click", () => {
          lobbyOpts.texas_holdem.max_hands = Number(btn.dataset.thHands);
          renderKeys.texas_holdem = "";
          renderTexasHoldem();
        });
      });
      document.getElementById("thFoldBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "fold" }, "弃牌失败");
      });
      document.getElementById("thCheckBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "check" }, "过牌失败");
      });
      document.getElementById("thCallBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "call" }, "跟注失败");
      });
      document.getElementById("thAllInBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "all_in" }, "ALL-IN 失败");
      });
      document.getElementById("thRaiseSlider")?.addEventListener("input", (ev) => {
        thRaiseVal = Number(ev.target.value);
        document.getElementById("thRaiseAmount").textContent = String(thRaiseVal);
      });
      const setRaisePreset = (fn) => {
        const g = host.getRoom()?.game;
        const legal = g?.legal_actions;
        if (!legal?.can_raise) return;
        const minR = Number(legal.min_raise_to || 40);
        const maxR = Number(legal.max_raise_to || minR);
        const pot = Number(g.pot || 0);
        const cur = Number(g.current_bet || 0);
        thRaiseVal = clamp(Math.round(fn(minR, maxR, pot, cur)), minR, maxR);
        const slider = document.getElementById("thRaiseSlider");
        if (slider) slider.value = String(thRaiseVal);
        document.getElementById("thRaiseAmount").textContent = String(thRaiseVal);
      };
      document.getElementById("thPresetMin")?.addEventListener("click", () => setRaisePreset((minR) => minR));
      document.getElementById("thPresetHalf")?.addEventListener("click", () => setRaisePreset((minR, _m, pot, cur) => Math.max(minR, cur + pot * 0.5)));
      document.getElementById("thPresetPot")?.addEventListener("click", () => setRaisePreset((minR, _m, pot, cur) => Math.max(minR, cur + pot)));
      document.getElementById("thPreset2x")?.addEventListener("click", () => setRaisePreset((minR, _m, pot, cur) => Math.max(minR, cur + pot * 2)));
      document.getElementById("thRaiseBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "raise", amount: thRaiseVal }, "加注失败");
      });
      document.getElementById("thNextHandBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "next_hand" }, "进入下一手失败");
      });
      document.getElementById("thEndMatchBtn")?.addEventListener("click", () => {
        sendAction("texas_holdem", { action: "end_match" }, "结算失败");
      });
    }

    bindEvents();

    return {
      render,
      redrawActiveCanvas,
      resetLocalState,
      resetTransient: resetLocalState,
      stopAllEffects,
      getStartPayload,
    };
  }

  window.GameCompanionV10 = {
    createModule,
    create: createModule,
  };
})();
