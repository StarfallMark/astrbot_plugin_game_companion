(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.13.0 — Part B (6 Tabletop, Card & Deduction Games)
     Splendor · Love Letter · Da Vinci Code · Exploding Kittens · Wavelength · Micro Mystery
     Strict CSP: ZERO inline styles, ZERO raw HTML injection, ZERO external URLs, 60fps safe
     ======================================================================== */

  const V13_B_GAMES = [
    "splendor",
    "love_letter",
    "da_vinci_code",
    "exploding_kittens",
    "wavelength",
    "micro_mystery",
  ];

  const GAME_META = {
    splendor: {
      title: "璀璨宝石",
      kicker: "CONSTELLATION XLIII · GEMMA SIDERA",
      subtitle: "星穹矿脉 · 宝石采集与贵族声望竞逐",
      desc: "采集五色星辉宝石、购置发展卡积累永久折扣，吸引星穹贵族拜访，率先达成目标声望者胜出。",
      min: 2,
      max: 4,
      def: 2,
      counts: [2, 3, 4],
    },
    love_letter: {
      title: "星穹密信",
      kicker: "CONSTELLATION XLIV · EPISTULA AUREA",
      subtitle: "黄铜密笺 · 宫廷推理与身份博弈",
      desc: "每轮抽一打一，巧用守卫猜牌、牧师窥视、男爵比点与侍女护盾，成为最后幸存或点数最高的送信者。",
      min: 2,
      max: 4,
      def: 3,
      counts: [2, 3, 4],
    },
    da_vinci_code: {
      title: "达芬奇密码",
      kicker: "CONSTELLATION XLV · CODEX OBSCURA",
      subtitle: "黑白密牌 · 精密排序与连击破译",
      desc: "手牌严格按数字升序排列（同数黑在白左）。摸牌后指认对手暗牌数字，猜中可连击追猜或见好就收！",
      min: 2,
      max: 4,
      def: 2,
      counts: [2, 3, 4],
    },
    exploding_kittens: {
      title: "超新星炸弹猫",
      kicker: "CONSTELLATION XLVI · SUPERNOVA FELIS",
      subtitle: "危星卡堆 · 预知、甩锅与拆弹求生",
      desc: "卡堆暗藏超新星炸弹！打出预知未来、洗牌、跳过、甩锅攻击或双猫偷牌，靠拆除卡秘密回塞炸弹活到最后。",
      min: 2,
      max: 5,
      def: 3,
      counts: [2, 3, 4, 5],
    },
    wavelength: {
      title: "星盘波长",
      kicker: "CONSTELLATION XLVII · ASTROLABIUM",
      subtitle: "黄铜星盘 · 心灵频段同频共振",
      desc: "通灵者洞察隐蔽靶心并给出精准线索词，队友旋转黄铜星盘指针锁定频段，命中靶心狂揽 4 分！",
      min: 2,
      max: 6,
      def: 2,
      counts: [2, 3, 4, 5, 6],
    },
    micro_mystery: {
      title: "迷你搜证推理",
      kicker: "CONSTELLATION XLVIII · ARCHIVUM VERITAS",
      subtitle: "侦探案卷 · 现场勘验与嫌疑人盘问",
      desc: "合理分配行动点（AP），勘验六处现场证物、盘问四名嫌疑人核对不在场证明，锁定时间线破绽并指认真凶。",
      min: 2,
      max: 5,
      def: 2,
      counts: [2, 3, 4, 5],
    },
  };

  /* ---------- Splendor Constants ---------- */
  const SPL_GEM_COLORS = ["white", "blue", "green", "red", "black"];
  const SPL_ALL_COLORS = ["white", "blue", "green", "red", "black", "gold"];
  const SPL_GEM_META = {
    white: { label: "钻白", short: "白", sym: "◇" },
    blue: { label: "星蓝", short: "蓝", sym: "◈" },
    green: { label: "翡翠", short: "翠", sym: "❖" },
    red: { label: "红宝", short: "红", sym: "♦" },
    black: { label: "黑曜", short: "曜", sym: "●" },
    gold: { label: "黄金", short: "金", sym: "★" },
  };
  const SPL_TIER_ROMAN = { 1: "I 阶", 2: "II 阶", 3: "III 阶" };

  /* ---------- Love Letter Constants ---------- */
  const LL_CARDS = {
    1: { name: "守卫", count: 5, needTarget: "opponent", needGuess: true, desc: "指定一名对手并猜测其手牌（2~8，不可猜守卫）；若猜中则该对手立刻出局。" },
    2: { name: "牧师", count: 2, needTarget: "opponent", needGuess: false, desc: "指定一名对手，私密偷看其当前手牌（仅你本人可见）。" },
    3: { name: "男爵", count: 2, needTarget: "opponent", needGuess: false, desc: "与一名对手暗中比较手牌点数，点数较小者出局，平局无事。" },
    4: { name: "侍女", count: 2, needTarget: "none", needGuess: false, desc: "获得星穹护盾保护，直到你下个回合前免疫其他玩家的卡牌效果。" },
    5: { name: "王子", count: 2, needTarget: "any", needGuess: false, desc: "指定任意存活玩家（可选自己）弃置当前手牌并重摸一张；若弃掉公主则出局。" },
    6: { name: "国王", count: 1, needTarget: "opponent", needGuess: false, desc: "与一名对手交换彼此手牌。" },
    7: { name: "女伯爵", count: 1, needTarget: "none", needGuess: false, desc: "无主动效果；但当你同时持有国王或王子时，必须强制打出女伯爵。" },
    8: { name: "公主", count: 1, needTarget: "none", needGuess: false, desc: "最高点数 8！但无论因何种原因打出或弃置公主，你都将立即出局。" },
  };

  /* ---------- Exploding Kittens Constants ---------- */
  const EK_CARD_META = {
    bomb: { name: "超新星炸弹", icon: "✹", cls: "is-attack", playable: false, desc: "抽到立即引爆！除非手握拆除卡。" },
    defuse: { name: "拆弹工具", icon: "✦", cls: "is-defuse", playable: false, desc: "抽到炸弹时自动拆除，并可秘密决定炸弹回塞牌堆的位置。" },
    skip: { name: "跃迁跳过", icon: "⏭", cls: "", playable: true, needTarget: false, desc: "立刻结束当前一次摸牌回合，无需从牌堆抽牌。" },
    attack: { name: "甩锅攻击", icon: "⚡", cls: "is-attack", playable: true, needTarget: false, desc: "立刻免去本回合摸牌，并令下家额外背负 2 次连摸！" },
    see_future: { name: "预知未来", icon: "◎", cls: "is-future", playable: true, needTarget: false, desc: "私密窥视牌堆顶 3 张卡牌顺序（仅你可见）。" },
    shuffle: { name: "星轨洗牌", icon: "⟳", cls: "", playable: true, needTarget: false, desc: "将当前剩余牌堆彻底洗匀，打乱炸弹位置。" },
    favor: { name: "顺手牵羊", icon: "⇄", cls: "", playable: true, needTarget: true, desc: "指定一名存活对手，迫使其自选一张手牌交给你。" },
    nope: { name: "时空否决", icon: "⊘", cls: "", playable: true, needTarget: false, desc: "干扰对手节奏或打乱行动（回合内可打出）。" },
    cat_nebula: { name: "星云猫", icon: "★", cls: "is-cat", cat: true, desc: "猫牌：选中 2 张相同星云猫可从指定对手随机偷走 1 张手牌。" },
    cat_comet: { name: "彗星猫", icon: "☄", cls: "is-cat", cat: true, desc: "猫牌：选中 2 张相同彗星猫可从指定对手随机偷走 1 张手牌。" },
    cat_lunar: { name: "月影猫", icon: "☽", cls: "is-cat", cat: true, desc: "猫牌：选中 2 张相同月影猫可从指定对手随机偷走 1 张手牌。" },
    cat_solar: { name: "烈阳猫", icon: "☀", cls: "is-cat", cat: true, desc: "猫牌：选中 2 张相同烈阳猫可从指定对手随机偷走 1 张手牌。" },
  };

  /* ---------- Utility Helpers ---------- */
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

  function llCardVal(card) {
    if (!card || typeof card !== "object") return Number(card) || 0;
    return Number(card.value ?? card.rank ?? card.card_value ?? 0) || 0;
  }

  function llCardName(card) {
    const v = llCardVal(card);
    if (card && typeof card === "object" && (card.name || card.label || card.title)) {
      return String(card.name || card.label || card.title);
    }
    return LL_CARDS[v]?.name || `牌 ${v}`;
  }

  function ekCardType(card) {
    if (!card || typeof card !== "object") return String(card || "");
    return String(card.type ?? card.kind ?? card.card_type ?? "");
  }

  function ekCardMeta(card) {
    const t = ekCardType(card);
    const base = EK_CARD_META[t] || { name: t || "未知星卡", icon: "✦", cls: "", playable: false, desc: "" };
    return {
      ...base,
      type: t,
      name: (card && typeof card === "object" && (card.name || card.label)) ? String(card.name || card.label) : base.name,
      desc: (card && typeof card === "object" && card.desc) ? String(card.desc) : base.desc,
    };
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let celebratedKey = "";

    // Lobby options per game
    const lobbyOpts = {
      splendor: { fill_ai: true, target_players: 2 },
      love_letter: { fill_ai: true, target_players: 3 },
      da_vinci_code: { fill_ai: true, target_players: 2 },
      exploding_kittens: { fill_ai: true, target_players: 3 },
      wavelength: { fill_ai: true, target_players: 2 },
      micro_mystery: { fill_ai: true, target_players: 2 },
    };

    // Render diff keys to eliminate 1s-poll flicker
    const renderKeys = {
      splendor: "",
      love_letter: "",
      da_vinci_code: "",
      exploding_kittens: "",
      wavelength: "",
      micro_mystery: "",
    };

    // Persistent shell handles inside #v13Stage
    let shell = null;

    // --- Per-Game Local Interactive State ---
    // 1. Splendor
    let splTurnSig = "";
    let splPicked = {};
    let splDiscard = {};

    // 2. Love Letter
    let llSeqSig = "";
    let llSelectedCard = null;
    let llSelectedTarget = "";
    let llGuardGuess = 2;

    // 3. Da Vinci Code
    let dvcSeqSig = "";
    let dvcTarget = null; // { seatId, tileIndex, color, seatName }
    let dvcPickedNum = null;

    // 4. Exploding Kittens
    let ekSeqSig = "";
    let ekSelectedCardId = "";
    let ekSelectedCats = []; // array of card ids
    let ekSelectedTarget = "";
    let ekInsertPos = 0;
    let ekInsertInitSig = "";

    // 5. Wavelength (Showpiece Astrolabe Canvas)
    let wlRoundSig = "";
    let wlLocalDial = 50;
    let wlDragging = false;
    let wlClueDraft = "";
    let wlRevealProgress = 0;
    let wlRevealKey = "";
    let wlLastFrameTime = 0;
    let wlParticles = [];
    let wlLastBurstKey = "";

    // 6. Micro Mystery
    let mmTab = "evidence"; // "evidence" | "suspects" | "timeline"
    let mmSelectedSuspectId = "";
    let mmDrafts = {};
    let mmCaseSig = "";

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function getTheme() {
      return typeof host?.getTheme === "function" ? host.getTheme() : "dark";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function getStartPayload(gameType) {
      if (!V13_B_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      return {
        ...opts,
        options: opts,
      };
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    /* ---------- Network Helpers ---------- */

    async function sendAction(payload, errPrefix = "操作失败") {
      if (busy) return null;
      const token = host.getVisitorToken?.();
      if (!token) {
        host.showToast?.("尚未获取访客身份，请稍候重试");
        return null;
      }
      busy = true;
      render();
      try {
        const data = await host.request("POST", "v13/action", {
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
      const won = Boolean(g.viewer_seat_id && g.winner && (g.winner === g.viewer_seat_id || g.winner === "coop" || g.winner === "detectives" || g.winner === "win"));
      if (won) {
        host.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    /* ---------- Persistent Stage Shell Builder ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v13Owner === "v13b" &&
        stage.dataset.v13Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v13Owner = "v13b";
      stage.dataset.v13Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v13b-root v13b-game-${gameType}`);

      const header = el("header", "v13b-header");
      const headerCopy = el("div", "v13b-header-copy");
      headerCopy.append(
        el("span", "v13b-kicker", meta.kicker),
        el("h2", "v13b-title", meta.title),
        el("span", "v13b-subtitle", meta.subtitle),
      );
      const headerPills = el("div", "v13b-pills");
      header.append(headerCopy, headerPills);

      const lobby = el("section", "v13b-lobby");
      const playWrap = el("div", "v13b-play-wrap");

      const finishBanner = el("div", "v13b-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v13b-summary-bar");
      const summaryText = el("span", "v13b-summary-text");
      summaryBar.append(summaryText);

      const body = el("div", "v13b-body");

      const eventsWrap = el("footer", "v13b-events");
      eventsWrap.append(el("div", "v13b-events-head", "对局动态 · CHRONICLE"));
      const eventsList = el("div", "v13b-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, lobby, playWrap);
      stage.append(root);

      const refs = {};

      // Persistent interactive controls for games needing uninterrupted pointer/input during 1s polls
      if (gameType === "wavelength") {
        refs.spectrumBox = el("div", "wl-spectrum-banner");
        refs.canvasFrame = el("div", "wl-canvas-frame");
        refs.canvas = el("canvas", "wl-dial-canvas");
        refs.canvas.width = 640;
        refs.canvas.height = 368;
        refs.canvasHint = el("div", "v13b-muted");
        refs.canvasFrame.append(refs.canvas, refs.canvasHint);

        refs.clueArea = el("div", "v13b-card-box is-highlight");
        refs.cluePrompt = el("div", "v13b-sec-meta");
        refs.clueInputRow = el("div", "wl-input-row");
        refs.clueInput = el("input", "v13b-input");
        refs.clueInput.type = "text";
        refs.clueInput.maxLength = 32;
        refs.clueInput.placeholder = "输入精准线索词（如：刚泡好的拿铁 / 午夜星云）…";
        refs.clueSubmitBtn = el("button", "v13b-btn v13b-btn-primary", "发送线索");
        refs.clueSubmitBtn.type = "button";
        refs.clueInputRow.append(refs.clueInput, refs.clueSubmitBtn);
        refs.clueArea.append(refs.cluePrompt, refs.clueInputRow);

        refs.cluePlaque = el("div", "wl-clue-plaque");
        refs.dialControls = el("div", "wl-dial-controls");
        refs.dialHeader = el("div", "v13b-sec-head");
        refs.dialValPill = el("span", "v13b-pill is-gold", "星盘读数：50");
        refs.dialHeader.append(el("h3", "v13b-sec-title", "星盘调频控制"), refs.dialValPill);
        refs.sliderRow = el("div", "wl-slider-row");
        refs.btnMinus = el("button", "v13b-btn v13b-btn-sm", "-1");
        refs.btnMinus.type = "button";
        refs.slider = el("input", "v13b-range");
        refs.slider.type = "range";
        refs.slider.min = "0";
        refs.slider.max = "100";
        refs.slider.value = "50";
        refs.btnPlus = el("button", "v13b-btn v13b-btn-sm", "+1");
        refs.btnPlus.type = "button";
        refs.sliderRow.append(refs.btnMinus, refs.slider, refs.btnPlus);
        refs.dialBtnRow = el("div", "v13b-lobby-actions");
        refs.previewBtn = el("button", "v13b-btn v13b-btn-brass", "同步星盘位置");
        refs.previewBtn.type = "button";
        refs.lockBtn = el("button", "v13b-btn v13b-btn-primary", "锁定星盘 (50)");
        refs.lockBtn.type = "button";
        refs.dialBtnRow.append(refs.previewBtn, refs.lockBtn);
        refs.dialControls.append(refs.dialHeader, refs.sliderRow, refs.dialBtnRow);

        refs.revealBox = el("div", "v13b-card-box is-highlight");
        refs.scoreBox = el("div", "v13b-card-box");

        body.append(
          refs.spectrumBox,
          refs.canvasFrame,
          refs.clueArea,
          refs.cluePlaque,
          refs.dialControls,
          refs.revealBox,
          refs.scoreBox,
        );

        bindWavelengthPersistentEvents(refs);
      } else if (gameType === "exploding_kittens") {
        refs.arenaGrid = el("div", "ek-arena-grid");
        refs.gaugePanel = el("div", "ek-gauge-panel");
        refs.gaugeCanvas = el("canvas", "ek-gauge-canvas");
        refs.gaugeCanvas.width = 220;
        refs.gaugeCanvas.height = 148;
        refs.gaugeCaption = el("div", "v13b-sec-meta", "超新星引爆概率");
        refs.gaugePanel.append(refs.gaugeCanvas, refs.gaugeCaption);

        refs.deckPanel = el("div", "ek-deck-panel");
        refs.arenaGrid.append(refs.gaugePanel, refs.deckPanel);

        refs.futureBox = el("div", "v13b-card-box is-secret");
        refs.futureBox.hidden = true;

        refs.defuseBox = el("div", "v13b-card-box is-alert");
        refs.defuseBox.hidden = true;
        refs.defuseHead = el("div", "v13b-sec-head");
        refs.defuseTitle = el("h3", "v13b-sec-title", "超新星炸弹已拆除 · 秘密回塞牌堆");
        refs.defuseBadge = el("span", "v13b-pill is-cinnabar", "位置：0 (牌顶)");
        refs.defuseHead.append(refs.defuseTitle, refs.defuseBadge);
        refs.defuseSlider = el("input", "v13b-range");
        refs.defuseSlider.type = "range";
        refs.defuseSlider.min = "0";
        refs.defuseSlider.max = "0";
        refs.defuseSlider.value = "0";
        refs.defusePresets = el("div", "v13b-lobby-actions");
        refs.defuseConfirmBtn = el("button", "v13b-btn v13b-btn-primary", "确认秘密回塞");
        refs.defuseConfirmBtn.type = "button";
        refs.defuseBox.append(refs.defuseHead, refs.defuseSlider, refs.defusePresets, refs.defuseConfirmBtn);

        refs.favorBox = el("div", "v13b-card-box is-alert");
        refs.favorBox.hidden = true;

        refs.seatsBox = el("div", "ek-seats-strip");
        refs.handBox = el("div", "v13b-card-box");

        body.append(
          refs.arenaGrid,
          refs.futureBox,
          refs.defuseBox,
          refs.favorBox,
          refs.seatsBox,
          refs.handBox,
        );

        refs.defuseSlider.addEventListener("input", () => {
          ekInsertPos = clamp(Number(refs.defuseSlider.value) || 0, 0, Number(refs.defuseSlider.max) || 0);
          updateEkDefuseBadge(refs, Number(refs.defuseSlider.max) || 0);
        });
        refs.defuseConfirmBtn.addEventListener("click", () => {
          getSfx().place?.();
          sendAction({ action: "insert_bomb", position: ekInsertPos }, "回塞炸弹失败");
        });
      } else if (gameType === "micro_mystery") {
        refs.briefingBox = el("div", "mm-briefing");
        refs.truthBox = el("div", "mm-truth-card");
        refs.truthBox.hidden = true;
        refs.voteBox = el("div", "v13b-card-box is-alert");
        refs.voteBox.hidden = true;
        refs.tabsBar = el("div", "mm-tabs");
        refs.evidencePane = el("div", "mm-evidence-grid");
        refs.suspectsPane = el("div", "v13b-card-box");
        refs.suspectsStrip = el("div", "mm-suspects-strip");
        refs.suspectDetail = el("div", "v13b-body");
        refs.askRow = el("div", "wl-input-row");
        refs.askInput = el("input", "v13b-input");
        refs.askInput.type = "text";
        refs.askInput.maxLength = 80;
        refs.askInput.placeholder = "向该嫌疑人自定义追问（消耗 1 AP）…";
        refs.askBtn = el("button", "v13b-btn v13b-btn-primary", "追问 (1 AP)");
        refs.askBtn.type = "button";
        refs.askRow.append(refs.askInput, refs.askBtn);
        refs.suspectsPane.append(refs.suspectsStrip, refs.suspectDetail, refs.askRow);
        refs.timelinePane = el("div", "v13b-card-box");

        body.append(
          refs.briefingBox,
          refs.truthBox,
          refs.voteBox,
          refs.tabsBar,
          refs.evidencePane,
          refs.suspectsPane,
          refs.timelinePane,
        );

        refs.askInput.addEventListener("input", () => {
          if (mmSelectedSuspectId) {
            mmDrafts[mmSelectedSuspectId] = refs.askInput.value;
          }
        });
        const submitCustomAsk = () => {
          const g = host.getRoom?.()?.game;
          const q = refs.askInput.value.trim();
          if (!g || g.phase !== "investigate" || !g.can_act || (Number(g.ap_left) || 0) <= 0) return;
          if (!mmSelectedSuspectId || !q) {
            host.showToast?.("请输入要盘问的问题");
            return;
          }
          getSfx().click?.();
          sendAction({ action: "ask", suspect_id: mmSelectedSuspectId, question: q }, "盘问失败").then((res) => {
            if (res) {
              mmDrafts[mmSelectedSuspectId] = "";
              refs.askInput.value = "";
            }
          });
        };
        refs.askBtn.addEventListener("click", submitCustomAsk);
        refs.askInput.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter") {
            ev.preventDefault();
            submitCustomAsk();
          }
        });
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

    /* ---------- Shared Lobby & Common UI Helpers ---------- */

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
        el("span", "v13b-pill is-gold", `${meta.min}–${meta.max} 人桌游`),
        el("span", "v13b-pill", "准备集结"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v13b-lobby-hero");
      hero.append(
        el("div", "v13b-sec-title", `✦ ${meta.title} · 联机集结厅`),
        el("p", "v13b-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      // Seated chips + AI preview
      const seatsBox = el("div", "v13b-card-box");
      const countText = opts.fill_ai
        ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
        : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
      const seatsHead = el("div", "v13b-sec-head");
      seatsHead.append(
        el("h3", "v13b-sec-title", "席位一览"),
        el("span", "v13b-sec-meta", countText),
      );
      const seatsRow = el("div", "v13b-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v13b-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v13b-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
        );
        seatsRow.append(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v13b-seat-chip is-ai");
        const botLbl = i === 0
          ? `${host.botDisplayName?.() || host.botName?.() || "星澜"} · 伴游 AI`
          : `星穹 AI #${i + 1}`;
        chip.append(el("span", "v13b-seat-avatar", "AI"), el("span", "", botLbl));
        seatsRow.append(chip);
      }
      if (!seated.length && !aiCount) {
        seatsRow.append(el("span", "v13b-muted", "等待首位星客入座…"));
      }
      seatsBox.append(seatsHead, seatsRow);
      sh.lobby.append(seatsBox);

      // Lobby options (AI fill + Target player count)
      const controls = el("div", "v13b-lobby-controls");

      const aiGroup = el("div", "v13b-ctrl-group");
      aiGroup.append(el("span", "v13b-ctrl-label", "AI 自动补位："));
      const aiBtn = el("button", `v13b-btn v13b-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
      aiBtn.type = "button";
      aiBtn.addEventListener("click", () => {
        opts.fill_ai = !opts.fill_ai;
        getSfx().click?.();
        invalidate(gameType);
        render();
      });
      aiGroup.append(aiBtn);

      const countGroup = el("div", "v13b-ctrl-group");
      countGroup.append(el("span", "v13b-ctrl-label", "目标人数："));
      const seg = el("div", "v13b-seg");
      meta.counts.forEach((n) => {
        const btn = el("button", `v13b-btn v13b-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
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

      // Action buttons
      const actions = el("div", "v13b-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v13b-btn v13b-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v13b-btn v13b-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(el("span", "v13b-muted", room.player_confirmed ? "入座后即可点击开启对局" : "请先在聊天窗口确认身份后再入座"));
      } else if (!enough) {
        actions.append(el("span", "v13b-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions);
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const curSeat = seats.find((s) => s.seat_id === g.current_seat_id);
      const viewerSeat = seats.find((s) => s.seat_id === g.viewer_seat_id);

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v13b-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      if (g.finished) {
        sh.headerPills.append(el("span", "v13b-pill is-gold", "对局已结束"));
      } else if (g.can_act) {
        sh.headerPills.append(el("span", "v13b-pill is-cinnabar", "✦ 轮到你行动"));
      } else if (curSeat) {
        sh.headerPills.append(el("span", "v13b-pill is-info", `当前：${shortName(curSeat.name, 6)}`));
      }
      sh.headerPills.append(
        el("span", "v13b-pill", viewerSeat ? `你的席位：${shortName(viewerSeat.name, 6)}` : "观战席"),
      );

      // Finish Banner
      if (g.finished || room.status === "finished") {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v13b-banner-finish-copy");
        copy.append(
          el("div", "v13b-banner-finish-title", g.winner_label || "本局已圆满收官！"),
          el("div", "v13b-banner-finish-sub", g.summary || "可点击右侧按钮快速开启下一局。"),
        );
        const rematchBtn = el("button", "v13b-btn v13b-btn-primary", "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || !room.is_player;
        rematchBtn.addEventListener("click", () => rematchMatch(gameType));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.summary || "对局进行中…";

      // Events chronicle
      sh.eventsList.replaceChildren();
      const evs = Array.isArray(g.events) ? g.events.slice(-8).reverse() : [];
      if (!evs.length) {
        sh.eventsList.append(el("span", "v13b-muted", "对局刚刚启幕，暂无记录…"));
      } else {
        evs.forEach((ev) => {
          const txt = typeof ev === "string" ? ev : (ev?.text || "");
          if (txt) sh.eventsList.append(el("div", "v13b-event-row", txt));
        });
      }
    }

    /* ======================================================================
       GAME 1: SPLENDOR (璀璨宝石)
       ====================================================================== */

    function splPickedTotal(map) {
      return Object.values(map).reduce((a, b) => a + (Number(b) || 0), 0);
    }

    function splCanTakeSelection(bank, picked) {
      const entries = Object.entries(picked).filter(([, n]) => n > 0);
      if (!entries.length) return false;
      const total = entries.reduce((s, [, n]) => s + n, 0);
      if (entries.length === 1 && entries[0][1] === 2) {
        return Number(bank[entries[0][0]] || 0) >= 4;
      }
      if (entries.every(([, n]) => n === 1) && total >= 1 && total <= 3) {
        return entries.every(([c]) => Number(bank[c] || 0) >= 1);
      }
      return false;
    }

    function splToggleGemPick(color, bank) {
      const avail = Number(bank[color] || 0);
      if (avail <= 0) return;
      const cur = Number(splPicked[color] || 0);
      const otherKeys = Object.keys(splPicked).filter((k) => k !== color && splPicked[k] > 0);

      if (otherKeys.length === 0) {
        // Solo color cycle: 0 -> 1 -> 2 (if bank >= 4) -> 0
        if (cur === 0) {
          splPicked = { [color]: 1 };
        } else if (cur === 1 && avail >= 4) {
          splPicked = { [color]: 2 };
        } else {
          splPicked = {};
        }
      } else {
        // Multi-color take-diff mode
        if (cur > 0) {
          delete splPicked[color];
        } else {
          // If any other color had 2, demote it to 1 first
          const next = {};
          otherKeys.forEach((k) => { next[k] = 1; });
          if (Object.keys(next).length < 3) {
            next[color] = 1;
          } else {
            host.showToast?.("最多同时拿取 3 种不同颜色宝石（点击已选色可取消）");
            return;
          }
          splPicked = next;
        }
      }
      getSfx().click?.();
      invalidate("splendor");
      render();
    }

    function renderSplendor(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.splendor)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${g.must_discard_count || 0}:${JSON.stringify(splPicked)}:${JSON.stringify(splDiscard)}:${busy ? 1 : 0}`;
      if (sig === renderKeys.splendor) return;
      renderKeys.splendor = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "splendor");
        return;
      }

      maybeCelebrate(room, g);

      const turnSig = `${g.seq}:${g.current_seat_id || ""}:${g.must_discard_count || 0}`;
      if (turnSig !== splTurnSig) {
        splTurnSig = turnSig;
        splPicked = {};
        splDiscard = {};
      }

      const targetPts = Number(g.target_points || 15);
      const mustDiscard = Number(g.must_discard_count || 0);
      const bank = g.bank || {};
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const mySeat = seats.find((s) => s.seat_id === g.viewer_seat_id) || null;
      const myReserved = Array.isArray(g.my_reserved) ? g.my_reserved : [];
      const affordableSet = new Set(Array.isArray(g.affordable_card_ids) ? g.affordable_card_ids : []);
      const canPlayTurn = Boolean(g.can_act && !g.finished && mustDiscard === 0);

      const pills = [{ text: `目标 ${targetPts} 分`, cls: "is-gold" }];
      if (g.final_round && !g.finished) pills.push({ text: "末轮冲刺！", cls: "is-cinnabar" });
      if (mustDiscard > 0 && g.can_act) pills.push({ text: `需归还 ${mustDiscard} 枚宝石`, cls: "is-cinnabar" });
      renderCommonActiveChrome(sh, room, g, "splendor", pills);

      sh.body.replaceChildren();

      // 1. Excess Token Discard Banner (if > 10 tokens)
      if (mustDiscard > 0 && g.can_act && mySeat) {
        const discBox = el("div", "v13b-card-box is-alert");
        const pickedDiscTotal = splPickedTotal(splDiscard);
        const dh = el("div", "v13b-sec-head");
        dh.append(
          el("h3", "v13b-sec-title", `宝石超出上限 · 请归还 ${mustDiscard} 枚筹码`),
          el("span", "v13b-pill is-cinnabar", `已选归还 ${pickedDiscTotal} / ${mustDiscard}`),
        );
        const dGrid = el("div", "spl-bank-grid");
        const myToks = mySeat.tokens || {};
        SPL_ALL_COLORS.forEach((col) => {
          const own = Number(myToks[col] || 0);
          const sel = Number(splDiscard[col] || 0);
          const chip = el("button", `spl-bank-chip${sel > 0 ? " is-selected" : ""}`);
          chip.type = "button";
          chip.disabled = busy || own <= 0;
          const dot = el("span", `v13b-gem-dot v13b-gem-${col}`, SPL_GEM_META[col].sym);
          chip.append(
            dot,
            el("span", "spl-bank-name", SPL_GEM_META[col].label),
            el("span", "spl-bank-cnt", `持有 ${own}`),
          );
          if (sel > 0) chip.append(el("span", "spl-bank-picked", `-${sel}`));
          chip.addEventListener("click", () => {
            if (sel < own && splPickedTotal(splDiscard) < mustDiscard) {
              splDiscard[col] = sel + 1;
            } else if (sel > 0) {
              delete splDiscard[col];
            }
            getSfx().click?.();
            invalidate("splendor");
            render();
          });
          dGrid.append(chip);
        });
        const dBar = el("div", "spl-picker-bar");
        const dBtns = el("div", "v13b-lobby-actions");
        const confirmDisc = el("button", "v13b-btn v13b-btn-primary", `确认归还 (${pickedDiscTotal}/${mustDiscard})`);
        confirmDisc.type = "button";
        confirmDisc.disabled = busy || pickedDiscTotal !== mustDiscard;
        confirmDisc.addEventListener("click", () => {
          const gems = {};
          Object.entries(splDiscard).forEach(([k, v]) => { if (v > 0) gems[k] = v; });
          getSfx().place?.();
          sendAction({ action: "discard_gems", gems }, "归还宝石失败");
        });
        const resetDisc = el("button", "v13b-btn v13b-btn-sm", "清空");
        resetDisc.type = "button";
        resetDisc.disabled = pickedDiscTotal === 0;
        resetDisc.addEventListener("click", () => {
          splDiscard = {};
          invalidate("splendor");
          render();
        });
        dBtns.append(confirmDisc, resetDisc);
        dBar.append(el("span", "v13b-muted", "点击持有的颜色筹码逐枚加入归还列表"), dBtns);
        discBox.append(dh, dGrid, dBar);
        sh.body.append(discBox);
      }

      // 2. Nobles Row
      const nobles = Array.isArray(g.nobles) ? g.nobles : [];
      if (nobles.length) {
        const nobleBox = el("div", "v13b-card-box");
        const nh = el("div", "v13b-sec-head");
        nh.append(
          el("h3", "v13b-sec-title", "星穹贵族席位"),
          el("span", "v13b-sec-meta", "发展卡折扣达标时自动来访 (+3 声望)"),
        );
        const nRow = el("div", "spl-nobles-row");
        nobles.forEach((nb) => {
          const card = el("div", "spl-noble-card");
          const top = el("div", "spl-noble-top");
          top.append(
            el("span", "spl-noble-name", nb.name || "贵族"),
            el("span", "spl-noble-pts", `♛ ${nb.points || 3}`),
          );
          const reqRow = el("div", "spl-req-row");
          Object.entries(nb.req || {}).forEach(([col, cnt]) => {
            if (Number(cnt) > 0) {
              reqRow.append(el("span", `v13b-gem-dot is-sm v13b-gem-${col}`, String(cnt)));
            }
          });
          card.append(top, reqRow);
          nRow.append(card);
        });
        nobleBox.append(nh, nRow);
        sh.body.append(nobleBox);
      }

      // 3. Gem Token Bank & Picker
      const bankBox = el("div", `v13b-card-box${canPlayTurn ? " is-highlight" : ""}`);
      const bh = el("div", "v13b-sec-head");
      bh.append(
        el("h3", "v13b-sec-title", "星辉宝石矿库"),
        el("span", "v13b-sec-meta", "点选 3 种不同色各 1 枚，或连点 2 次拿取同色 2 枚（需矿库≥4）"),
      );
      const bankGrid = el("div", "spl-bank-grid");
      SPL_ALL_COLORS.forEach((col) => {
        const cnt = Number(bank[col] || 0);
        const picked = Number(splPicked[col] || 0);
        const isGold = col === "gold";
        const chip = el("button", `spl-bank-chip${picked > 0 ? " is-selected" : ""}`);
        chip.type = "button";
        chip.disabled = busy || !canPlayTurn || isGold || cnt <= 0;
        chip.append(
          el("span", `v13b-gem-dot v13b-gem-${col}`, SPL_GEM_META[col].sym),
          el("span", "spl-bank-name", SPL_GEM_META[col].label),
          el("span", "spl-bank-cnt", isGold ? `×${cnt} (预留赠)` : `×${cnt}`),
        );
        if (picked > 0) chip.append(el("span", "spl-bank-picked", `+${picked}`));
        if (!isGold) {
          chip.addEventListener("click", () => splToggleGemPick(col, bank));
        }
        bankGrid.append(chip);
      });

      const pickSummaryEntries = Object.entries(splPicked).filter(([, n]) => n > 0);
      const pickText = pickSummaryEntries.length
        ? `已选：${pickSummaryEntries.map(([c, n]) => `${SPL_GEM_META[c].label}×${n}`).join(" · ")}`
        : (canPlayTurn ? "点击上方宝石开始挑选，或直接购买 / 预留下方发展卡" : "等待当前星商行动…");
      const pickBar = el("div", "spl-picker-bar");
      const pickBtns = el("div", "v13b-lobby-actions");
      const takeBtn = el("button", "v13b-btn v13b-btn-primary v13b-btn-sm", "拿取宝石");
      takeBtn.type = "button";
      takeBtn.disabled = busy || !canPlayTurn || !splCanTakeSelection(bank, splPicked);
      takeBtn.addEventListener("click", () => {
        const gems = {};
        Object.entries(splPicked).forEach(([k, v]) => { if (v > 0) gems[k] = v; });
        getSfx().place?.();
        sendAction({ action: "take_gems", gems }, "拿取宝石失败");
      });
      const clearBtn = el("button", "v13b-btn v13b-btn-sm", "清空");
      clearBtn.type = "button";
      clearBtn.disabled = pickSummaryEntries.length === 0;
      clearBtn.addEventListener("click", () => {
        splPicked = {};
        invalidate("splendor");
        render();
      });
      pickBtns.append(takeBtn, clearBtn);
      pickBar.append(el("span", "v13b-muted", pickText), pickBtns);
      bankBox.append(bh, bankGrid, pickBar);
      sh.body.append(bankBox);

      // 4. 3-Tier Development Cards Grid (3 -> 2 -> 1)
      const marketBox = el("div", "v13b-card-box");
      const mh = el("div", "v13b-sec-head");
      mh.append(
        el("h3", "v13b-sec-title", "发展卡市场"),
        el("span", "v13b-sec-meta", "金框高亮表示当前可直接购入 · 预留可获 1 黄金万用币（上限 3 张）"),
      );
      const tiersWrap = el("div", "spl-tiers");
      const tiersObj = g.tiers || {};
      const deckCounts = g.deck_counts || {};
      [3, 2, 1].forEach((tierNum) => {
        const row = el("div", "spl-tier-row");
        const dCount = Number(deckCounts[String(tierNum)] ?? deckCounts[tierNum] ?? 0);
        const deckEl = el("div", "spl-deck-card");
        deckEl.append(
          el("span", "spl-deck-tier", SPL_TIER_ROMAN[tierNum]),
          el("span", "spl-deck-left", `牌库 ${dCount}`),
        );
        const blindBtn = el("button", "v13b-btn v13b-btn-xs v13b-btn-brass", "盲预留");
        blindBtn.type = "button";
        blindBtn.disabled = busy || !canPlayTurn || dCount <= 0 || myReserved.length >= 3;
        blindBtn.addEventListener("click", () => {
          getSfx().place?.();
          sendAction({ action: "reserve_deck", tier: tierNum }, "盲预留失败");
        });
        deckEl.append(blindBtn);
        row.append(deckEl);

        const cards = Array.isArray(tiersObj[String(tierNum)] ?? tiersObj[tierNum])
          ? (tiersObj[String(tierNum)] ?? tiersObj[tierNum])
          : [];
        for (let i = 0; i < 4; i += 1) {
          const card = cards[i];
          if (!card) {
            const emptyCard = el("div", "spl-dev-card");
            emptyCard.append(el("span", "v13b-muted", "已售罄"));
            row.append(emptyCard);
            continue;
          }
          row.append(buildSplendorCard(card, affordableSet, canPlayTurn, myReserved.length, false));
        }
        tiersWrap.append(row);
      });
      marketBox.append(mh, tiersWrap);
      sh.body.append(marketBox);

      // 5. My Reserved Cards Strip
      if (myReserved.length > 0) {
        const resBox = el("div", "v13b-card-box is-highlight");
        const rh = el("div", "v13b-sec-head");
        rh.append(
          el("h3", "v13b-sec-title", `我的预留卡 (${myReserved.length} / 3)`),
          el("span", "v13b-sec-meta", "仅你自己可见盲预留卡详情"),
        );
        const rGrid = el("div", "spl-reserved-grid");
        myReserved.forEach((card) => {
          rGrid.append(buildSplendorCard(card, affordableSet, canPlayTurn, myReserved.length, true));
        });
        resBox.append(rh, rGrid);
        sh.body.append(resBox);
      }

      // 6. Player Dashboards
      const seatsBox = el("div", "v13b-card-box");
      seatsBox.append(el("h3", "v13b-sec-title", "星商资产与折扣总览"));
      const sGrid = el("div", "spl-seats-grid");
      seats.forEach((s) => {
        const isMe = s.seat_id === g.viewer_seat_id;
        const sc = el("div", `spl-seat-card${s.is_current ? " is-current" : ""}${isMe ? " is-me" : ""}`);
        const head = el("div", "spl-seat-head");
        const nameTag = `${shortName(s.name, 8)}${isMe ? " (你)" : ""}${s.is_ai ? " · AI" : ""}`;
        head.append(
          el("span", "spl-seat-name", nameTag),
          el("span", "spl-seat-score", `♛ ${s.points || 0} / ${targetPts}`),
        );
        const tokTotal = SPL_ALL_COLORS.reduce((acc, c) => acc + Number(s.tokens?.[c] || 0), 0);
        const metaRow = el("div", "v13b-pills");
        metaRow.append(
          el("span", "v13b-pill", `筹码 ${tokTotal}/10`),
          el("span", "v13b-pill", `发展卡 ${s.cards_count || 0}`),
          el("span", "v13b-pill", `预留 ${s.reserved_count || 0}/3`),
        );
        if (Array.isArray(s.nobles) && s.nobles.length) {
          metaRow.append(el("span", "v13b-pill is-gold", `贵族 ×${s.nobles.length}`));
        }

        const ledger = el("div", "spl-seat-ledger");
        SPL_ALL_COLORS.forEach((col) => {
          const cell = el("div", "spl-ledger-col");
          const bonus = col === "gold" ? 0 : Number(s.bonuses?.[col] || 0);
          const tok = Number(s.tokens?.[col] || 0);
          cell.append(
            el("span", `v13b-gem-dot is-sm v13b-gem-${col}`, SPL_GEM_META[col].short),
            el("span", "spl-ledger-bonus", col === "gold" ? "—" : `+${bonus}`),
            el("span", "spl-ledger-tok", `×${tok}`),
          );
          ledger.append(cell);
        });
        sc.append(head, metaRow, ledger);
        if (s.last_action) sc.append(el("div", "v13b-muted", `最近：${s.last_action}`));
        sGrid.append(sc);
      });
      seatsBox.append(sGrid);
      sh.body.append(seatsBox);
    }

    function buildSplendorCard(card, affordableSet, canPlayTurn, reservedCount, isReserved) {
      const canBuy = canPlayTurn && affordableSet.has(card.id);
      const node = el("div", `spl-dev-card${canBuy ? " is-affordable" : ""}`);
      const top = el("div", "spl-dev-top");
      const pts = Number(card.points || 0);
      top.append(
        el("span", `spl-dev-pts${pts > 0 ? "" : " is-zero"}`, pts > 0 ? `♛ ${pts}` : "0 分"),
        el("span", `v13b-gem-dot is-sm v13b-gem-${card.bonus || "white"}`, SPL_GEM_META[card.bonus]?.sym || "◇"),
      );

      const costs = el("div", "spl-dev-costs");
      SPL_GEM_COLORS.forEach((col) => {
        const req = Number(card.cost?.[col] || 0);
        if (req > 0) {
          costs.append(el("span", `v13b-gem-dot is-sm v13b-gem-${col}`, String(req)));
        }
      });

      const acts = el("div", "spl-dev-actions");
      const buyBtn = el("button", `v13b-btn${canBuy ? " v13b-btn-primary" : ""}`, "购买");
      buyBtn.type = "button";
      buyBtn.disabled = busy || !canBuy;
      buyBtn.addEventListener("click", () => {
        getSfx().chime?.();
        sendAction({ action: "buy", card_id: card.id }, "购买发展卡失败");
      });
      acts.append(buyBtn);

      if (!isReserved) {
        const resBtn = el("button", "v13b-btn v13b-btn-brass", "预留");
        resBtn.type = "button";
        resBtn.disabled = busy || !canPlayTurn || reservedCount >= 3;
        resBtn.addEventListener("click", () => {
          getSfx().place?.();
          sendAction({ action: "reserve", card_id: card.id }, "预留发展卡失败");
        });
        acts.append(resBtn);
      }

      node.append(top, costs, acts);
      return node;
    }

    /* ======================================================================
       GAME 2: LOVE LETTER (星穹密信)
       ====================================================================== */

    function renderLoveLetter(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.love_letter)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.round}:${g.viewer_seat_id || ""}:${llSelectedCard}:${llSelectedTarget}:${llGuardGuess}:${busy ? 1 : 0}`;
      if (sig === renderKeys.love_letter) return;
      renderKeys.love_letter = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "love_letter");
        return;
      }

      maybeCelebrate(room, g);

      const seqSig = `${g.seq}:${g.round}:${g.phase}`;
      if (seqSig !== llSeqSig) {
        llSeqSig = seqSig;
        llSelectedCard = null;
        llSelectedTarget = "";
        llGuardGuess = 2;
      }

      const seats = Array.isArray(g.seats) ? g.seats : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const validTargets = Array.isArray(g.valid_targets) ? g.valid_targets : [];
      const targetTokens = Number(g.target_tokens || 4);
      const deckCount = Number(g.deck_count ?? 0);
      const mustCountess = Boolean(g.must_play_countess);

      const pills = [
        { text: `第 ${g.round || 1} 轮`, cls: "is-gold" },
        { text: `牌堆剩 ${deckCount} 张` },
        { text: `胜出需 ${targetTokens} 枚信物`, cls: "is-violet" },
      ];
      renderCommonActiveChrome(sh, room, g, "love_letter", pills);

      sh.body.replaceChildren();

      // 1. Private Priest Peek Banner (ONLY visible when g.my_peek exists for viewer!)
      if (g.my_peek && g.my_peek.card) {
        const peekBox = el("div", "v13b-card-box is-secret");
        const pVal = llCardVal(g.my_peek.card);
        const pName = llCardName(g.my_peek.card);
        const ph = el("div", "v13b-sec-head");
        ph.append(
          el("h3", "v13b-sec-title", "✦ 牧师密报 · 仅你可见"),
          el("span", "v13b-pill is-violet", `第 ${g.my_peek.round || g.round || 1} 轮窥视`),
        );
        peekBox.append(
          ph,
          el("div", "", `你私密偷看到了【${g.my_peek.seat_name || "对手"}】的手牌：${pVal} · ${pName}`),
        );
        sh.body.append(peekBox);
      }

      // 2. Round End Banner
      if (g.phase === "round_end" && !g.finished) {
        const reBox = el("div", "v13b-card-box is-highlight");
        const rh = el("div", "v13b-sec-head");
        rh.append(
          el("h3", "v13b-sec-title", "本轮密信结算"),
          el("span", "v13b-pill is-gold", "等待开启下一轮"),
        );
        reBox.append(rh, el("div", "", g.round_summary || g.summary || "本轮已结束。"));
        const nextBtn = el("button", "v13b-btn v13b-btn-primary", "开启下一轮");
        nextBtn.type = "button";
        nextBtn.disabled = busy || !g.viewer_seat_id;
        nextBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction({ action: "next_round" }, "开启下一轮失败");
        });
        const actRow = el("div", "v13b-lobby-actions");
        actRow.append(nextBtn);
        reBox.append(actRow);
        sh.body.append(reBox);
      }

      // 3. 2p Face-up Removed Cards
      const removed = Array.isArray(g.face_up_removed) ? g.face_up_removed : [];
      if (removed.length > 0) {
        const remBox = el("div", "v13b-card-box");
        const rh = el("div", "v13b-sec-head");
        rh.append(el("h3", "v13b-sec-title", "二人局明置移除牌"), el("span", "v13b-sec-meta", "本轮不会出现"));
        const chips = el("div", "ll-discards");
        removed.forEach((c) => {
          chips.append(el("span", "ll-discard-chip", `${llCardVal(c)} ${llCardName(c)}`));
        });
        remBox.append(rh, chips);
        sh.body.append(remBox);
      }

      // 4. Parlor Seats Grid
      const seatsGrid = el("div", "ll-seats-grid");
      seats.forEach((s) => {
        const isMe = s.seat_id === g.viewer_seat_id;
        const card = el(
          "div",
          `ll-seat-card${s.is_current ? " is-current" : ""}${!s.alive ? " is-dead" : ""}${s.protected ? " is-protected" : ""}`,
        );
        const top = el("div", "spl-seat-head");
        top.append(
          el("span", "spl-seat-name", `${shortName(s.name, 7)}${isMe ? " (你)" : ""}${s.is_ai ? " · AI" : ""}`),
          el("span", "v13b-pill", `手牌 ${s.hand_count ?? 0}`),
        );

        const statusRow = el("div", "v13b-pills");
        if (!s.alive) {
          statusRow.append(el("span", "v13b-pill is-cinnabar", "✕ 已淘汰"));
        } else if (s.protected) {
          statusRow.append(el("span", "v13b-pill is-info", "🛡 侍女护盾"));
        } else {
          statusRow.append(el("span", "v13b-pill is-emerald", "在局中"));
        }

        const seals = el("div", "ll-seals");
        for (let i = 0; i < targetTokens; i += 1) {
          const earned = i < Number(s.tokens || 0);
          seals.append(el("span", `ll-seal${earned ? " is-earned" : ""}`, earned ? "♥" : "·"));
        }

        const discs = el("div", "ll-discards");
        const dList = Array.isArray(s.discards) ? s.discards : [];
        if (!dList.length) {
          discs.append(el("span", "v13b-muted", "暂无弃牌"));
        } else {
          dList.forEach((c) => {
            discs.append(el("span", "ll-discard-chip", `${llCardVal(c)} ${llCardName(c)}`));
          });
        }

        card.append(top, statusRow, seals, discs);
        seatsGrid.append(card);
      });
      sh.body.append(seatsGrid);

      // 5. Interactive Hand & Play Drawer
      if (g.viewer_seat_id) {
        const handBox = el("div", `v13b-card-box${g.can_act && g.phase === "playing" ? " is-highlight" : ""}`);
        const hh = el("div", "v13b-sec-head");
        hh.append(
          el("h3", "v13b-sec-title", "我的密信手牌"),
          el(
            "span",
            "v13b-sec-meta",
            mustCountess
              ? "触发女伯爵规则：同时持有国王或王子，必须打出 7·女伯爵！"
              : (g.can_act && g.phase === "playing" ? "点选一张手牌配置目标并打出" : "等待其他送信者行动…"),
          ),
        );
        handBox.append(hh);

        const handGrid = el("div", "ll-hand-grid");
        const canPick = Boolean(g.can_act && g.phase === "playing" && !g.finished);
        if (!myHand.length) {
          handGrid.append(el("span", "v13b-muted", "当前无手牌（本轮已出局或正在发牌）"));
        } else {
          myHand.forEach((card) => {
            const val = llCardVal(card);
            const info = LL_CARDS[val] || { name: llCardName(card), desc: "" };
            const lockedByCountess = mustCountess && val !== 7;
            const isSel = llSelectedCard === val;
            const btn = el("button", `ll-card${isSel ? " is-selected" : ""}${mustCountess && val === 7 ? " is-forced" : ""}`);
            btn.type = "button";
            btn.disabled = busy || !canPick || lockedByCountess;
            const head = el("div", "ll-card-head");
            const left = el("div", "v13b-ctrl-group");
            left.append(el("span", "ll-card-val", String(val)), el("span", "ll-card-title", llCardName(card)));
            head.append(left);
            if (mustCountess && val === 7) head.append(el("span", "v13b-pill is-cinnabar", "必须打出"));
            else if (val === 8) head.append(el("span", "v13b-pill is-cinnabar", "打出即出局"));
            else if (info.needTarget === "opponent") head.append(el("span", "v13b-pill is-gold", "指定对手"));
            else if (info.needTarget === "any") head.append(el("span", "v13b-pill is-info", "可选自己"));

            const descText = (card && typeof card === "object" && (card.desc || card.ability))
              ? String(card.desc || card.ability)
              : info.desc;
            btn.append(head, el("div", "ll-card-desc", descText));
            btn.addEventListener("click", () => {
              llSelectedCard = isSel ? null : val;
              llSelectedTarget = "";
              getSfx().click?.();
              invalidate("love_letter");
              render();
            });
            handGrid.append(btn);
          });
        }
        handBox.append(handGrid);

        // Inline Play Configuration Drawer when a card is selected
        if (canPick && llSelectedCard !== null && myHand.some((c) => llCardVal(c) === llSelectedCard)) {
          const val = llSelectedCard;
          const info = LL_CARDS[val] || { name: `牌 ${val}`, needTarget: "none", needGuess: false };
          const drawer = el("div", "ll-play-drawer");
          drawer.append(el("div", "v13b-sec-title", `准备打出：${val} · ${info.name}`));

          let targetCandidates = [];
          if (info.needTarget === "opponent") {
            targetCandidates = validTargets.filter((sid) => sid !== g.viewer_seat_id);
          } else if (info.needTarget === "any") {
            const set = new Set(validTargets);
            const me = seats.find((s) => s.seat_id === g.viewer_seat_id);
            if (me && me.alive) set.add(g.viewer_seat_id);
            targetCandidates = Array.from(set);
          }

          if (llSelectedTarget && !targetCandidates.includes(llSelectedTarget)) {
            llSelectedTarget = "";
          }
          if (!llSelectedTarget && targetCandidates.length === 1) {
            llSelectedTarget = targetCandidates[0];
          }

          const needsActualTarget = targetCandidates.length > 0 && info.needTarget !== "none";
          if (info.needTarget !== "none") {
            if (targetCandidates.length === 0) {
              drawer.append(el("span", "v13b-muted", "所有对手均受侍女护盾保护，可直接打出（本牌不产生效果）。"));
            } else {
              drawer.append(el("span", "v13b-ctrl-label", "选择目标席位："));
              const tRow = el("div", "ll-choice-row");
              targetCandidates.forEach((sid) => {
                const s = seats.find((x) => x.seat_id === sid);
                const label = s ? `${shortName(s.name, 7)}${sid === g.viewer_seat_id ? " (自己)" : ""}` : sid;
                const tBtn = el("button", `v13b-btn v13b-btn-sm${llSelectedTarget === sid ? " is-active" : ""}`, label);
                tBtn.type = "button";
                tBtn.addEventListener("click", () => {
                  llSelectedTarget = sid;
                  getSfx().click?.();
                  invalidate("love_letter");
                  render();
                });
                tRow.append(tBtn);
              });
              drawer.append(tRow);
            }
          }

          // Guard guess selector (2..8) when targeting an opponent
          const needGuess = Boolean(info.needGuess && needsActualTarget);
          if (needGuess) {
            drawer.append(el("span", "v13b-ctrl-label", "猜测目标手牌（不可猜 1·守卫）："));
            const gRow = el("div", "ll-choice-row");
            [2, 3, 4, 5, 6, 7, 8].forEach((gv) => {
              const gBtn = el(
                "button",
                `v13b-btn v13b-btn-sm${llGuardGuess === gv ? " is-active" : ""}`,
                `${gv} ${LL_CARDS[gv].name}`,
              );
              gBtn.type = "button";
              gBtn.addEventListener("click", () => {
                llGuardGuess = gv;
                getSfx().click?.();
                invalidate("love_letter");
                render();
              });
              gRow.append(gBtn);
            });
            drawer.append(gRow);
          }

          const actRow = el("div", "v13b-lobby-actions");
          const playBtn = el("button", "v13b-btn v13b-btn-primary", `确认打出 ${val}·${info.name}`);
          playBtn.type = "button";
          playBtn.disabled = busy || (needsActualTarget && !llSelectedTarget);
          playBtn.addEventListener("click", () => {
            getSfx().place?.();
            sendAction(
              {
                action: "play",
                card_value: val,
                target_seat_id: needsActualTarget ? llSelectedTarget : null,
                guess_value: needGuess ? llGuardGuess : null,
              },
              "打出手牌失败",
            );
          });
          const cancelBtn = el("button", "v13b-btn v13b-btn-sm", "取消选择");
          cancelBtn.type = "button";
          cancelBtn.addEventListener("click", () => {
            llSelectedCard = null;
            llSelectedTarget = "";
            invalidate("love_letter");
            render();
          });
          actRow.append(playBtn, cancelBtn);
          drawer.append(actRow);
          handBox.append(drawer);
        }

        sh.body.append(handBox);
      }

      // 6. Card Distribution Reference Strip
      const refBox = el("div", "v13b-card-box");
      refBox.append(el("h3", "v13b-sec-title", "牌库构成参考（共 16 张）"));
      const refStrip = el("div", "ll-ref-strip");
      Object.entries(LL_CARDS).forEach(([v, info]) => {
        refStrip.append(el("span", "v13b-pill", `${v} ${info.name} ×${info.count}`));
      });
      refBox.append(refStrip);
      sh.body.append(refBox);
    }

    /* ======================================================================
       GAME 3: DA VINCI CODE (达芬奇密码)
       ====================================================================== */

    function renderDaVinciCode(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const targetKey = dvcTarget ? `${dvcTarget.seatId}:${dvcTarget.tileIndex}` : "";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.da_vinci_code)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${g.chain_count || 0}:${targetKey}:${dvcPickedNum}:${busy ? 1 : 0}`;
      if (sig === renderKeys.da_vinci_code) return;
      renderKeys.da_vinci_code = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "da_vinci_code");
        return;
      }

      maybeCelebrate(room, g);

      const seqSig = `${g.seq}:${g.phase}`;
      if (seqSig !== dvcSeqSig) {
        dvcSeqSig = seqSig;
        dvcTarget = null;
        dvcPickedNum = null;
      }

      const pool = g.pool_counts || { black: 0, white: 0 };
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const myTiles = Array.isArray(g.my_tiles) ? g.my_tiles : [];
      const chainCount = Number(g.chain_count || 0);
      const canGuess = Boolean(g.can_act && !g.finished && (g.phase === "guess" || g.phase === "continue_or_pass"));
      const canDraw = Boolean(g.can_act && !g.finished && g.phase === "draw");

      const phaseMap = {
        draw: "摸牌阶段",
        guess: "破译猜数",
        continue_or_pass: "连击追猜 / 安全停手",
        finished: "密码揭晓",
      };
      const pills = [
        { text: phaseMap[g.phase] || g.phase, cls: "is-gold" },
        { text: `牌池 黑 ${pool.black ?? 0} · 白 ${pool.white ?? 0}` },
      ];
      if (chainCount > 0) pills.push({ text: `✦ 连破 ${chainCount} 枚`, cls: "is-emerald" });
      renderCommonActiveChrome(sh, room, g, "da_vinci_code", pills);

      sh.body.replaceChildren();

      // Track known revealed numbers per color (public + viewer's own tiles) for deductive UI badge
      const knownByColor = { black: new Set(), white: new Set() };
      seats.forEach((s) => {
        (s.tiles || []).forEach((tile) => {
          if (tile.revealed && tile.number !== null && tile.number !== undefined) {
            knownByColor[tile.color]?.add(Number(tile.number));
          }
        });
      });
      myTiles.forEach((tile) => {
        if (tile.number !== null && tile.number !== undefined) {
          knownByColor[tile.color]?.add(Number(tile.number));
        }
      });

      // 1. Draw Pool & Chain-Guess / Safe Pass Control Bar
      const ctrlBox = el("div", `v13b-card-box${g.can_act && !g.finished ? " is-highlight" : ""}`);
      const poolBar = el("div", "dvc-pool-bar");

      const drawBtns = el("div", "dvc-draw-btns");
      const drawBlack = el("button", "dvc-draw-btn is-black", `摸黑牌（剩 ${pool.black ?? 0}）`);
      drawBlack.type = "button";
      drawBlack.disabled = busy || !canDraw || Number(pool.black || 0) <= 0;
      drawBlack.addEventListener("click", () => {
        getSfx().place?.();
        sendAction({ action: "draw", color: "black" }, "摸黑牌失败");
      });

      const drawWhite = el("button", "dvc-draw-btn is-white", `摸白牌（剩 ${pool.white ?? 0}）`);
      drawWhite.type = "button";
      drawWhite.disabled = busy || !canDraw || Number(pool.white || 0) <= 0;
      drawWhite.addEventListener("click", () => {
        getSfx().place?.();
        sendAction({ action: "draw", color: "white" }, "摸白牌失败");
      });
      drawBtns.append(drawBlack, drawWhite);
      poolBar.append(drawBtns);

      if (g.can_act && g.phase === "continue_or_pass" && !g.finished) {
        const passBtn = el("button", "v13b-btn v13b-btn-primary", `见好就收 · 安全停手 (已连破 ${chainCount})`);
        passBtn.type = "button";
        passBtn.disabled = busy;
        passBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction({ action: "pass" }, "停手结束回合失败");
        });
        poolBar.append(passBtn);
      }

      ctrlBox.append(poolBar);
      if (g.last_guess && typeof g.last_guess === "object") {
        const lg = g.last_guess;
        const lgCol = lg.color === "white" ? "白" : "黑";
        const lgText = `最近破译：${shortName(lg.seat_name || "", 6)} 猜 ${shortName(lg.target_name || "", 6)} #${Number(lg.tile_index || 0) + 1} 为「${lgCol} ${lg.number}」→ ${lg.correct ? "✓ 破译成功！" : "✕ 猜错反噬"}`;
        ctrlBox.append(el("span", `v13b-pill${lg.correct ? " is-emerald" : " is-cinnabar"}`, lgText));
      }
      if (canDraw) {
        ctrlBox.append(el("span", "v13b-muted", "请先从上方牌池抽取 1 张黑牌或白牌，再开始破译对手暗牌。"));
      } else if (canGuess) {
        ctrlBox.append(
          el(
            "span",
            "v13b-muted",
            g.phase === "continue_or_pass"
              ? "已连续猜中！可继续点击下方任意对手的 ? 暗牌追击，或点击安全停手保住新摸暗牌。"
              : "请点击下方任意对手的 ? 暗牌，展开 0–11 数字密码盘进行破译。",
          ),
        );
      }
      sh.body.append(ctrlBox);

      // 2. Opponent Racks
      const oppBox = el("div", "v13b-card-box");
      oppBox.append(el("h3", "v13b-sec-title", "对手密码列（升序排列 · 同数黑在白左）"));
      const racks = el("div", "dvc-racks");
      const opponents = seats.filter((s) => s.seat_id !== g.viewer_seat_id);

      opponents.forEach((s) => {
        const rack = el("div", `dvc-rack-card${s.is_current ? " is-current" : ""}${!s.alive ? " is-dead" : ""}`);
        const head = el("div", "spl-seat-head");
        head.append(
          el("span", "spl-seat-name", `${shortName(s.name, 8)}${s.is_ai ? " · AI" : ""}`),
          el("span", `v13b-pill${!s.alive ? " is-cinnabar" : ""}`, s.alive ? `暗牌 ${s.hidden_count ?? 0} 张` : "已全破出局"),
        );

        const row = el("div", "dvc-tiles-row");
        (s.tiles || []).forEach((tile, idx) => {
          const tIdx = Number(tile.index ?? idx);
          const isHidden = !tile.revealed;
          const clickable = Boolean(canGuess && s.alive && isHidden);
          const isSel = Boolean(dvcTarget && dvcTarget.seatId === s.seat_id && dvcTarget.tileIndex === tIdx);
          const tileEl = el(
            clickable ? "button" : "div",
            `dvc-tile is-${tile.color === "white" ? "white" : "black"}${tile.revealed ? " is-revealed" : ""}${clickable ? " is-clickable" : ""}${isSel ? " is-selected" : ""}`,
          );
          if (clickable) tileEl.type = "button";
          tileEl.append(
            el("span", "dvc-tile-idx", `#${tIdx + 1}`),
            el("span", "dvc-tile-num", tile.revealed && tile.number !== null && tile.number !== undefined ? String(tile.number) : "?"),
            el("span", `dvc-tile-tag${tile.revealed ? " is-exposed" : ""}`, tile.revealed ? "已破" : (clickable ? "可猜" : "暗")),
          );
          if (clickable) {
            tileEl.addEventListener("click", () => {
              dvcTarget = isSel ? null : { seatId: s.seat_id, tileIndex: tIdx, color: tile.color, seatName: s.name };
              dvcPickedNum = null;
              getSfx().click?.();
              invalidate("da_vinci_code");
              render();
            });
          }
          row.append(tileEl);
        });

        rack.append(head, row);
        racks.append(rack);
      });
      oppBox.append(racks);
      sh.body.append(oppBox);

      // 3. Inline 0–11 Number Guess Keypad (shown when an opponent hidden tile is targeted)
      if (canGuess && dvcTarget) {
        const kpBox = el("div", "v13b-card-box is-highlight");
        const colorCn = dvcTarget.color === "white" ? "白牌" : "黑牌";
        const kh = el("div", "v13b-sec-head");
        kh.append(
          el("h3", "v13b-sec-title", `破译密码盘 · 目标：${shortName(dvcTarget.seatName, 7)} #${dvcTarget.tileIndex + 1} (${colorCn})`),
          el("span", "v13b-sec-meta", "标灰表示同色数字已出现在公开牌或自己手牌中"),
        );

        const kpGrid = el("div", "dvc-keypad-grid");
        const seenSet = knownByColor[dvcTarget.color] || new Set();
        for (let num = 0; num <= 11; num += 1) {
          const isSeen = seenSet.has(num);
          const isPicked = dvcPickedNum === num;
          const kBtn = el("button", `dvc-key-btn${isPicked ? " is-picked" : ""}${isSeen ? " is-seen" : ""}`);
          kBtn.type = "button";
          kBtn.disabled = busy;
          kBtn.append(
            el("span", "", String(num)),
            el("span", "dvc-key-sub", isSeen ? "已现" : colorCn),
          );
          kBtn.addEventListener("click", () => {
            dvcPickedNum = num;
            getSfx().click?.();
            invalidate("da_vinci_code");
            render();
          });
          kpGrid.append(kBtn);
        }

        const kActs = el("div", "v13b-lobby-actions");
        const submitGuess = el(
          "button",
          "v13b-btn v13b-btn-primary",
          dvcPickedNum !== null ? `确认破译：${colorCn} ${dvcPickedNum}` : "请选择 0–11 数字",
        );
        submitGuess.type = "button";
        submitGuess.disabled = busy || dvcPickedNum === null;
        submitGuess.addEventListener("click", () => {
          if (!dvcTarget || dvcPickedNum === null) return;
          getSfx().place?.();
          sendAction(
            {
              action: "guess",
              target_seat_id: dvcTarget.seatId,
              tile_index: dvcTarget.tileIndex,
              number: dvcPickedNum,
            },
            "破译猜数失败",
          );
        });
        const cancelTarget = el("button", "v13b-btn v13b-btn-sm", "重选目标");
        cancelTarget.type = "button";
        cancelTarget.addEventListener("click", () => {
          dvcTarget = null;
          dvcPickedNum = null;
          invalidate("da_vinci_code");
          render();
        });
        kActs.append(submitGuess, cancelTarget);
        kpBox.append(kh, kpGrid, kActs);
        sh.body.append(kpBox);
      }

      // 4. Viewer's Own Sorted Rack (with hidden numbers visible + is_new Starlight glow)
      if (g.viewer_seat_id) {
        const myRack = el("div", "dvc-rack-card is-me");
        const mh = el("div", "spl-seat-head");
        mh.append(
          el("span", "v13b-sec-title", "我的密码列 · 仅自己可见隐藏数字"),
          el("span", "v13b-sec-meta", "金光框表示本回合新摸入的密牌（猜错将被翻开）"),
        );
        const mRow = el("div", "dvc-tiles-row");
        if (!myTiles.length) {
          mRow.append(el("span", "v13b-muted", "暂无手牌"));
        } else {
          myTiles.forEach((tile, idx) => {
            const tileEl = el(
              "div",
              `dvc-tile is-${tile.color === "white" ? "white" : "black"}${tile.revealed ? " is-revealed" : ""}${tile.is_new ? " is-new" : ""}`,
            );
            const tagCls = tile.revealed
              ? "dvc-tile-tag is-exposed"
              : (tile.is_new ? "dvc-tile-tag is-new-badge" : "dvc-tile-tag is-hidden-own");
            const tagTxt = tile.revealed ? "已暴露" : (tile.is_new ? "新摸" : "隐藏");
            tileEl.append(
              el("span", "dvc-tile-idx", `#${Number(tile.index ?? idx) + 1}`),
              el("span", "dvc-tile-num", String(tile.number ?? "?")),
              el("span", tagCls, tagTxt),
            );
            mRow.append(tileEl);
          });
        }
        myRack.append(mh, mRow);
        sh.body.append(myRack);
      }
    }

    /* ======================================================================
       GAME 4: EXPLODING KITTENS (超新星炸弹猫)
       ====================================================================== */

    function drawEkHazardGauge(canvas, prob) {
      if (!canvas) return;
      const W = 220;
      const H = 148;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const pct = clamp(Number(prob || 0), 0, 100);
      const cx = W / 2;
      const cy = H - 22;
      const r = 82;

      ctx.clearRect(0, 0, W, H);

      // Background arc track
      ctx.save();
      ctx.lineWidth = 14;
      ctx.lineCap = "butt";
      ctx.strokeStyle = isLight ? "rgba(26, 35, 59, 0.12)" : "rgba(207, 169, 98, 0.14)";
      ctx.beginPath();
      ctx.arc(cx, cy, r, Math.PI, Math.PI * 2);
      ctx.stroke();

      // Colored risk zones along arc
      const dangerColor = pct >= 45 ? "#e46b58" : (pct >= 20 ? "#e6a83e" : "#cfa962");
      const endAng = Math.PI + (Math.PI * pct) / 100;
      ctx.strokeStyle = dangerColor;
      ctx.lineWidth = 14;
      ctx.beginPath();
      ctx.arc(cx, cy, r, Math.PI, endAng);
      ctx.stroke();

      // Engraved brass rim ticks
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.55)" : "rgba(247, 223, 166, 0.45)";
      ctx.lineWidth = 1.2;
      for (let i = 0; i <= 20; i += 1) {
        const a = Math.PI + (Math.PI * i) / 20;
        const inner = i % 5 === 0 ? r - 14 : r - 10;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(a) * inner, cy + Math.sin(a) * inner);
        ctx.lineTo(cx + Math.cos(a) * (r + 7), cy + Math.sin(a) * (r + 7));
        ctx.stroke();
      }

      // Needle
      const nAng = Math.PI + (Math.PI * pct) / 100;
      ctx.strokeStyle = isLight ? "#8f2818" : "#f7dfa6";
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(nAng) * (r - 12), cy + Math.sin(nAng) * (r - 12));
      ctx.stroke();

      ctx.fillStyle = dangerColor;
      ctx.beginPath();
      ctx.arc(cx, cy, 6.5, 0, Math.PI * 2);
      ctx.fill();

      // Center percentage readout
      ctx.fillStyle = isLight ? "#1a233b" : "#f7dfa6";
      ctx.font = '800 22px Georgia, "Songti SC", serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(`${pct.toFixed(1)}%`, cx, cy - 30);

      ctx.fillStyle = dangerColor;
      ctx.font = '700 11px "PingFang SC", "Microsoft YaHei", sans-serif';
      const statusTxt = pct >= 45 ? "高危临爆！" : (pct >= 20 ? "星核警戒" : "航道平稳");
      ctx.fillText(statusTxt, cx, cy - 11);
      ctx.restore();
    }

    function updateEkDefuseBadge(refs, maxIdx) {
      if (!refs?.defuseBadge) return;
      const hint = ekInsertPos === 0
        ? "牌顶（下张即爆！）"
        : (ekInsertPos >= maxIdx ? "牌底（最安全）" : `自顶第 ${ekInsertPos + 1} 张`);
      refs.defuseBadge.textContent = `位置 ${ekInsertPos} / ${maxIdx} · ${hint}`;
    }

    function renderExplodingKittens(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.exploding_kittens)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.viewer_seat_id || ""}:${g.deck_count}:${g.turns_remaining}:${ekSelectedCardId}:${ekSelectedCats.join(",")}:${ekSelectedTarget}:${busy ? 1 : 0}`;
      if (sig === renderKeys.exploding_kittens) return;
      renderKeys.exploding_kittens = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "exploding_kittens");
        return;
      }

      maybeCelebrate(room, g);

      const seqSig = `${g.seq}:${g.phase}`;
      if (seqSig !== ekSeqSig) {
        ekSeqSig = seqSig;
        ekSelectedCardId = "";
        ekSelectedCats = [];
        ekSelectedTarget = "";
      }

      const refs = sh.refs;
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const prob = Number(g.bomb_probability ?? 0);
      const turnsRem = Number(g.turns_remaining ?? 1);
      const deckCount = Number(g.deck_count ?? 0);
      const aliveOpponents = seats.filter((s) => s.alive && s.seat_id !== g.viewer_seat_id);

      const phaseLabels = {
        playing: "出牌 / 摸牌",
        defuse_insert: "拆弹回塞！",
        favor_give: "顺手牵羊交牌",
        finished: "幸存者揭晓",
      };
      const pills = [
        { text: phaseLabels[g.phase] || g.phase, cls: g.phase === "defuse_insert" ? "is-cinnabar" : "is-gold" },
        { text: `危星卡堆 ${deckCount} 张` },
        { text: `爆星率 ${prob.toFixed(1)}%`, cls: prob >= 40 ? "is-cinnabar" : "is-violet" },
      ];
      if (turnsRem > 1 && !g.finished) pills.push({ text: `连摸 ×${turnsRem}`, cls: "is-cinnabar" });
      renderCommonActiveChrome(sh, room, g, "exploding_kittens", pills);

      // 1. Gauge Canvas & Deck Panel
      drawEkHazardGauge(refs.gaugeCanvas, prob);
      refs.deckPanel.replaceChildren();
      const pileRow = el("div", "ek-pile-row");
      const deckBox = el("div", "ek-pile-box");
      deckBox.append(el("span", "ek-pile-label", "星穹危星牌堆"), el("span", "ek-pile-val", `${deckCount} 张待抽`));
      const discBox = el("div", "ek-pile-box");
      const topMeta = g.discard_top ? ekCardMeta(g.discard_top) : null;
      discBox.append(
        el("span", "ek-pile-label", "弃牌堆顶"),
        el("span", "ek-pile-val", topMeta ? `${topMeta.icon} ${topMeta.name}` : "尚无弃牌"),
      );
      pileRow.append(deckBox, discBox);

      const drawRow = el("div", "v13b-lobby-actions");
      const drawLabel = turnsRem > 1 ? `从牌堆摸牌（还需 ${turnsRem} 次）` : "从牌堆摸牌（结束回合）";
      const drawBtn = el("button", "v13b-btn v13b-btn-primary", drawLabel);
      drawBtn.type = "button";
      drawBtn.disabled = busy || !g.can_act || !g.can_draw || g.phase !== "playing" || g.finished;
      drawBtn.addEventListener("click", () => {
        getSfx().place?.();
        sendAction({ action: "draw" }, "摸牌失败");
      });
      drawRow.append(drawBtn);
      refs.deckPanel.append(pileRow, drawRow);

      // 2. Private See-the-Future 3-Card Preview Banner
      const peek = Array.isArray(g.my_future_peek) ? g.my_future_peek : [];
      if (peek.length > 0) {
        refs.futureBox.hidden = false;
        refs.futureBox.replaceChildren();
        const fh = el("div", "v13b-sec-head");
        fh.append(
          el("h3", "v13b-sec-title", "◎ 预知未来 · 牌堆顶顺序（仅你可见）"),
          el("span", "v13b-pill is-violet", "牌堆变动前持续显示"),
        );
        const fRow = el("div", "ek-future-row");
        peek.forEach((card, idx) => {
          const meta = ekCardMeta(card);
          const fc = el("div", `ek-future-card${meta.type === "bomb" ? " is-bomb" : ""}`);
          fc.append(
            el("span", "v13b-sec-meta", idx === 0 ? "第 1 张（牌顶！）" : `第 ${idx + 1} 张`),
            el("strong", "", `${meta.icon} ${meta.name}`),
          );
          fRow.append(fc);
        });
        refs.futureBox.append(fh, fRow);
      } else {
        refs.futureBox.hidden = true;
      }

      // 3. Defuse Secret Position Slider Panel (persistent slider to prevent poll disruption)
      const isDefuseInsert = Boolean(g.phase === "defuse_insert" && (g.can_defuse_insert || g.can_act) && !g.finished);
      refs.defuseBox.hidden = !isDefuseInsert;
      if (isDefuseInsert) {
        const maxIdx = Math.max(0, Number(g.max_insert_index ?? deckCount));
        const initSig = `${g.seq}:${maxIdx}`;
        if (initSig !== ekInsertInitSig) {
          ekInsertInitSig = initSig;
          ekInsertPos = 0;
        }
        ekInsertPos = clamp(ekInsertPos, 0, maxIdx);
        refs.defuseSlider.max = String(maxIdx);
        refs.defuseSlider.value = String(ekInsertPos);
        refs.defuseConfirmBtn.disabled = busy;
        updateEkDefuseBadge(refs, maxIdx);

        refs.defusePresets.replaceChildren();
        const presets = [
          { label: "牌顶 (0)", pos: 0 },
          { label: "第 2 张 (1)", pos: Math.min(1, maxIdx) },
          { label: `中部 (${Math.floor(maxIdx / 2)})`, pos: Math.floor(maxIdx / 2) },
          { label: `牌底 (${maxIdx})`, pos: maxIdx },
        ];
        const seenPos = new Set();
        presets.forEach((p) => {
          if (seenPos.has(p.pos)) return;
          seenPos.add(p.pos);
          const pb = el("button", `v13b-btn v13b-btn-xs${ekInsertPos === p.pos ? " is-active" : ""}`, p.label);
          pb.type = "button";
          pb.addEventListener("click", () => {
            ekInsertPos = p.pos;
            refs.defuseSlider.value = String(ekInsertPos);
            updateEkDefuseBadge(refs, maxIdx);
            getSfx().click?.();
            invalidate("exploding_kittens");
            render();
          });
          refs.defusePresets.append(pb);
        });
      }

      // 4. Favor Card-Give Panel
      if (g.phase === "favor_give" && !g.finished) {
        refs.favorBox.hidden = false;
        refs.favorBox.replaceChildren();
        const fromSeat = seats.find((s) => s.seat_id === g.pending_favor_from);
        const toSeat = seats.find((s) => s.seat_id === g.pending_favor_to);
        const isMeGiving = Boolean(g.viewer_seat_id && g.viewer_seat_id === g.pending_favor_from);
        refs.favorBox.append(
          el("h3", "v13b-sec-title", "⇄ 顺手牵羊生效中"),
          el(
            "div",
            "",
            isMeGiving
              ? `【${toSeat?.name || "对手"}】向你索要 1 张手牌！请直接点击下方任意一张手牌交出。`
              : `等待【${fromSeat?.name || "玩家"}】选择 1 张手牌交给【${toSeat?.name || "对手"}】…`,
          ),
        );
      } else {
        refs.favorBox.hidden = true;
      }

      // 5. Seats Status Row
      refs.seatsBox.replaceChildren();
      seats.forEach((s) => {
        const isMe = s.seat_id === g.viewer_seat_id;
        const sb = el("div", `ek-seat-box${s.is_current ? " is-current" : ""}${!s.alive ? " is-dead" : ""}`);
        sb.append(
          el("span", "spl-seat-name", `${shortName(s.name, 7)}${isMe ? " (你)" : ""}${s.is_ai ? " · AI" : ""}`),
          el(
            "span",
            `v13b-pill${!s.alive ? " is-cinnabar" : ""}`,
            s.alive ? `手牌 ${s.hand_count ?? 0} · 已拆弹 ${s.defuse_used || 0}${s.nope_shield ? " · 🛡护盾" : ""}` : "✹ 已爆星出局",
          ),
        );
        refs.seatsBox.append(sb);
      });

      // 6. Player Hand & Cat-Pair Multi-Select Steal
      refs.handBox.replaceChildren();
      const isFavorGiving = Boolean(g.phase === "favor_give" && g.viewer_seat_id && g.viewer_seat_id === g.pending_favor_from && !g.finished);
      const canPlayHand = Boolean(g.phase === "playing" && g.can_act && !g.finished);

      const hh = el("div", "v13b-sec-head");
      hh.append(
        el("h3", "v13b-sec-title", `我的星卡手牌 (${myHand.length})`),
        el(
          "span",
          "v13b-sec-meta",
          isFavorGiving
            ? "点击任意一张手牌交出"
            : (canPlayHand ? "点选功能卡打出，或连选 2 张同类猫牌发动双猫偷牌" : "等待你的回合…"),
        ),
      );
      refs.handBox.append(hh);

      if (!g.viewer_seat_id) {
        refs.handBox.append(el("span", "v13b-muted", "观战席无法查看玩家私有手牌。"));
        return;
      }

      const handGrid = el("div", "ek-hand-grid");
      myHand.forEach((card) => {
        const meta = ekCardMeta(card);
        const cid = String(card.id || "");
        const isCat = Boolean(meta.cat);
        const isSelCat = ekSelectedCats.includes(cid);
        const isSelAct = ekSelectedCardId === cid;
        const canClick = isFavorGiving || (canPlayHand && (meta.playable || isCat));

        const cardBtn = el("button", `ek-card ${meta.cls}${isSelCat || isSelAct ? " is-selected" : ""}`);
        cardBtn.type = "button";
        cardBtn.disabled = busy || !canClick;

        const top = el("div", "ek-card-top");
        top.append(el("span", "ek-card-icon", meta.icon));
        if (isSelCat) top.append(el("span", "v13b-pill is-gold", "已选配对"));
        else if (isSelAct) top.append(el("span", "v13b-pill is-gold", "待打出"));
        else if (meta.type === "defuse") top.append(el("span", "v13b-pill is-emerald", "被动保命"));
        else if (isCat) top.append(el("span", "v13b-pill", "双猫配对"));

        cardBtn.append(
          top,
          el("div", "ek-card-title", meta.name),
          el("div", "ek-card-desc", meta.desc),
        );

        cardBtn.addEventListener("click", () => {
          if (isFavorGiving) {
            getSfx().place?.();
            sendAction({ action: "give_favor", card_id: cid }, "交出手牌失败");
            return;
          }
          if (!canPlayHand) return;
          if (isCat) {
            ekSelectedCardId = "";
            if (isSelCat) {
              ekSelectedCats = ekSelectedCats.filter((x) => x !== cid);
            } else {
              const firstCard = myHand.find((c) => String(c.id) === ekSelectedCats[0]);
              if (firstCard && ekCardType(firstCard) !== meta.type) {
                ekSelectedCats = [cid];
              } else if (ekSelectedCats.length < 2) {
                ekSelectedCats = [...ekSelectedCats, cid];
              } else {
                ekSelectedCats = [ekSelectedCats[1], cid];
              }
            }
            getSfx().click?.();
            invalidate("exploding_kittens");
            render();
            return;
          }
          if (meta.playable) {
            ekSelectedCats = [];
            if (!meta.needTarget) {
              // Single click select -> or direct play on second click? Show inline confirm drawer OR direct play!
              ekSelectedCardId = isSelAct ? "" : cid;
            } else {
              ekSelectedCardId = isSelAct ? "" : cid;
            }
            getSfx().click?.();
            invalidate("exploding_kittens");
            render();
          }
        });
        handGrid.append(cardBtn);
      });
      refs.handBox.append(handGrid);

      // Action Drawer for Selected Action Card
      if (canPlayHand && ekSelectedCardId) {
        const selCard = myHand.find((c) => String(c.id) === ekSelectedCardId);
        if (selCard) {
          const meta = ekCardMeta(selCard);
          const drawer = el("div", "ll-play-drawer");
          drawer.append(el("div", "v13b-sec-title", `准备打出：${meta.icon} ${meta.name}`));
          const stealable = aliveOpponents.filter((s) => Number(s.hand_count || 0) > 0);
          if (meta.needTarget) {
            if (!stealable.length) {
              drawer.append(el("span", "v13b-muted", "当前没有持有手牌的存活对手可供顺手牵羊。"));
            } else {
              if (!stealable.some((s) => s.seat_id === ekSelectedTarget)) {
                ekSelectedTarget = stealable[0].seat_id;
              }
              drawer.append(el("span", "v13b-ctrl-label", "选择目标对手："));
              const tRow = el("div", "ll-choice-row");
              stealable.forEach((s) => {
                const tb = el("button", `v13b-btn v13b-btn-sm${ekSelectedTarget === s.seat_id ? " is-active" : ""}`, `${shortName(s.name, 7)} (${s.hand_count}张)`);
                tb.type = "button";
                tb.addEventListener("click", () => {
                  ekSelectedTarget = s.seat_id;
                  invalidate("exploding_kittens");
                  render();
                });
                tRow.append(tb);
              });
              drawer.append(tRow);
            }
          }
          const aRow = el("div", "v13b-lobby-actions");
          const playBtn = el("button", "v13b-btn v13b-btn-primary", `立即打出 ${meta.name}`);
          playBtn.type = "button";
          playBtn.disabled = busy || (meta.needTarget && !ekSelectedTarget);
          playBtn.addEventListener("click", () => {
            getSfx().place?.();
            sendAction(
              {
                action: "play",
                card_id: String(selCard.id),
                target_seat_id: meta.needTarget ? ekSelectedTarget : null,
              },
              "打出星卡失败",
            );
          });
          const cancelBtn = el("button", "v13b-btn v13b-btn-sm", "取消");
          cancelBtn.type = "button";
          cancelBtn.addEventListener("click", () => {
            ekSelectedCardId = "";
            invalidate("exploding_kittens");
            render();
          });
          aRow.append(playBtn, cancelBtn);
          drawer.append(aRow);
          refs.handBox.append(drawer);
        }
      }

      // Action Drawer for Cat-Pair Multi-Select Steal
      if (canPlayHand && ekSelectedCats.length > 0) {
        const drawer = el("div", "ll-play-drawer");
        const firstCat = myHand.find((c) => String(c.id) === ekSelectedCats[0]);
        const catMeta = firstCat ? ekCardMeta(firstCat) : { name: "猫牌" };
        drawer.append(
          el("div", "v13b-sec-title", `双猫偷牌：已选 ${ekSelectedCats.length} / 2 张 ${catMeta.name}`),
        );
        if (ekSelectedCats.length === 2) {
          const stealable = aliveOpponents.filter((s) => Number(s.hand_count || 0) > 0);
          if (!stealable.length) {
            drawer.append(el("span", "v13b-muted", "当前没有持有手牌的存活对手可偷取。"));
          } else {
            if (!stealable.some((s) => s.seat_id === ekSelectedTarget)) {
              ekSelectedTarget = stealable[0].seat_id;
            }
            const tRow = el("div", "ll-choice-row");
            stealable.forEach((s) => {
              const tb = el("button", `v13b-btn v13b-btn-sm${ekSelectedTarget === s.seat_id ? " is-active" : ""}`, `${shortName(s.name, 7)} (${s.hand_count}张)`);
              tb.type = "button";
              tb.addEventListener("click", () => {
                ekSelectedTarget = s.seat_id;
                invalidate("exploding_kittens");
                render();
              });
              tRow.append(tb);
            });
            drawer.append(tRow);
          }
          const aRow = el("div", "v13b-lobby-actions");
          const stealBtn = el("button", "v13b-btn v13b-btn-primary", "发动双猫随机偷牌");
          stealBtn.type = "button";
          stealBtn.disabled = busy || !ekSelectedTarget;
          stealBtn.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction(
              {
                action: "play_pair",
                card_ids: [ekSelectedCats[0], ekSelectedCats[1]],
                target_seat_id: ekSelectedTarget,
              },
              "发动双猫偷牌失败",
            );
          });
          const clearBtn = el("button", "v13b-btn v13b-btn-sm", "清空选择");
          clearBtn.type = "button";
          clearBtn.addEventListener("click", () => {
            ekSelectedCats = [];
            invalidate("exploding_kittens");
            render();
          });
          aRow.append(stealBtn, clearBtn);
          drawer.append(aRow);
        } else {
          drawer.append(el("span", "v13b-muted", `请再点击 1 张相同的【${catMeta.name}】以配对偷牌。`));
        }
        refs.handBox.append(drawer);
      }
    }

    /* ======================================================================
       GAME 5: WAVELENGTH (星盘波长 — SHOWPIECE BRASS ASTROLABE DIAL CANVAS)
       ====================================================================== */

    function canDragWavelengthDial(room) {
      const g = room?.game;
      if (!g || g.finished || g.phase !== "dial" || !g.can_act) return false;
      return g.viewer_seat_id !== g.psychic_seat_id;
    }

    function updateWavelengthDialUi(refs) {
      if (!refs) return;
      if (refs.slider) refs.slider.value = String(wlLocalDial);
      if (refs.dialValPill) refs.dialValPill.textContent = `星盘读数：${wlLocalDial}`;
      if (refs.lockBtn) refs.lockBtn.textContent = `锁定星盘 (${wlLocalDial})`;
    }

    function pointerToAstrolabePos(canvas, ev) {
      const pt = canvasPoint(canvas, ev, 640, 368);
      if (!pt) return null;
      const cx = 320;
      const cy = 314;
      const dx = pt.x - cx;
      const dy = cy - pt.y; // up is positive
      if (dy < -36) return null;
      const clampedDy = Math.max(0, dy);
      const ang = Math.atan2(clampedDy, dx); // 0 = right (100), PI = left (0)
      const ratio = 1 - ang / Math.PI;
      return clamp(Math.round(ratio * 100), 0, 100);
    }

    function bindWavelengthPersistentEvents(refs) {
      const canvas = refs.canvas;

      canvas.addEventListener("pointerdown", (ev) => {
        const room = host.getRoom?.();
        if (!canDragWavelengthDial(room) || busy) return;
        const pos = pointerToAstrolabePos(canvas, ev);
        if (pos === null) return;
        ev.preventDefault();
        wlDragging = true;
        canvas.classList.add("is-dragging");
        try { canvas.setPointerCapture?.(ev.pointerId); } catch (_e) { /* ignore */ }
        wlLocalDial = pos;
        updateWavelengthDialUi(refs);
        drawWavelengthCanvas(performance.now());
      });

      canvas.addEventListener("pointermove", (ev) => {
        if (!wlDragging) return;
        const pos = pointerToAstrolabePos(canvas, ev);
        if (pos === null) return;
        ev.preventDefault();
        if (pos !== wlLocalDial) {
          wlLocalDial = pos;
          updateWavelengthDialUi(refs);
          drawWavelengthCanvas(performance.now());
        }
      });

      const endDrag = () => {
        if (!wlDragging) return;
        wlDragging = false;
        canvas.classList.remove("is-dragging");
        getSfx().click?.();
      };
      canvas.addEventListener("pointerup", endDrag);
      canvas.addEventListener("pointercancel", endDrag);

      refs.slider.addEventListener("input", () => {
        wlLocalDial = clamp(Number(refs.slider.value) || 0, 0, 100);
        updateWavelengthDialUi(refs);
        drawWavelengthCanvas(performance.now());
      });

      refs.btnMinus.addEventListener("click", () => {
        wlLocalDial = clamp(wlLocalDial - 1, 0, 100);
        getSfx().click?.();
        updateWavelengthDialUi(refs);
        drawWavelengthCanvas(performance.now());
      });

      refs.btnPlus.addEventListener("click", () => {
        wlLocalDial = clamp(wlLocalDial + 1, 0, 100);
        getSfx().click?.();
        updateWavelengthDialUi(refs);
        drawWavelengthCanvas(performance.now());
      });

      refs.previewBtn.addEventListener("click", () => {
        getSfx().click?.();
        sendAction({ action: "set_dial", position: wlLocalDial, lock: false }, "同步星盘位置失败");
      });

      refs.lockBtn.addEventListener("click", () => {
        getSfx().chime?.();
        sendAction({ action: "set_dial", position: wlLocalDial, lock: true }, "锁定星盘失败");
      });

      refs.clueInput.addEventListener("input", () => {
        wlClueDraft = refs.clueInput.value;
      });
      const submitClue = () => {
        const clue = refs.clueInput.value.trim();
        if (!clue) {
          host.showToast?.("请输入线索词再发送");
          return;
        }
        getSfx().chime?.();
        sendAction({ action: "give_clue", clue }, "发送线索失败").then((res) => {
          if (res) {
            wlClueDraft = "";
            refs.clueInput.value = "";
          }
        });
      };
      refs.clueSubmitBtn.addEventListener("click", submitClue);
      refs.clueInput.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          submitClue();
        }
      });
    }

    function spawnWavelengthBurst(cx, cy, count = 28) {
      if (isLite()) return;
      const now = performance.now();
      const palette = ["#ffe7ad", "#cfa962", "#e46b58", "#8bb4f8", "#ffffff"];
      for (let i = 0; i < count; i += 1) {
        const ang = Math.PI + Math.random() * Math.PI;
        const spd = 1.8 + Math.random() * 4.4;
        wlParticles.push({
          x: cx + (Math.random() - 0.5) * 16,
          y: cy + (Math.random() - 0.5) * 16,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          r: 2 + Math.random() * 3.2,
          color: palette[i % palette.length],
          born: now,
          life: 680 + Math.random() * 520,
        });
      }
      ensureRaf();
    }

    function drawWavelengthCanvas(now) {
      const room = host.getRoom?.();
      const g = room?.game;
      if (room?.game_type !== "wavelength" || !g || !shell?.refs?.canvas) return;

      const canvas = shell.refs.canvas;
      const W = 640;
      const H = 368;
      const ctx = prepCanvas(canvas, W, H);
      if (!ctx) return;

      const isLight = getTheme() === "light";
      const lite = isLite();
      const cx = W / 2;
      const cy = 314;
      const outerR = 264;
      const dialR = 232;
      const innerR = 64;

      // Smooth reveal curtain easing
      const isRevealing = g.phase === "reveal" || g.phase === "finished";
      if (isRevealing) {
        if (lite) {
          wlRevealProgress = 1;
        } else {
          const dt = wlLastFrameTime ? Math.min(0.06, (now - wlLastFrameTime) / 1000) : 0.016;
          wlRevealProgress = Math.min(1, wlRevealProgress + dt * 1.9);
        }
      } else {
        wlRevealProgress = 0;
      }
      wlLastFrameTime = now;

      // 1. Deep Observatory Well / Antique Parchment Plate Backdrop
      const bgGrad = ctx.createRadialGradient(cx, cy - 40, 20, cx, cy - 20, 340);
      if (isLight) {
        bgGrad.addColorStop(0, "#fdf9f0");
        bgGrad.addColorStop(0.68, "#efe7d6");
        bgGrad.addColorStop(1, "#dfd4be");
      } else {
        bgGrad.addColorStop(0, "#142042");
        bgGrad.addColorStop(0.62, "#0a1024");
        bgGrad.addColorStop(1, "#050915");
      }
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, W, H);

      // Subtle starlight constellation hairline arcs in upper corners
      ctx.save();
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.16)" : "rgba(212, 174, 100, 0.14)";
      ctx.lineWidth = 1;
      [outerR + 22, outerR + 42].forEach((rr) => {
        ctx.beginPath();
        ctx.arc(cx, cy, rr, Math.PI, Math.PI * 2);
        ctx.stroke();
      });
      ctx.restore();

      // 2. Engraved Champagne Brass Outer Bezel Ring
      ctx.save();
      const brassGrad = ctx.createLinearGradient(cx - outerR, cy - outerR, cx + outerR, cy);
      if (isLight) {
        brassGrad.addColorStop(0, "#d2aa5e");
        brassGrad.addColorStop(0.5, "#9c7124");
        brassGrad.addColorStop(1, "#6b4b13");
      } else {
        brassGrad.addColorStop(0, "#ffe8b0");
        brassGrad.addColorStop(0.42, "#cfa962");
        brassGrad.addColorStop(0.78, "#946f2c");
        brassGrad.addColorStop(1, "#f4d690");
      }
      ctx.beginPath();
      ctx.arc(cx, cy, outerR, Math.PI, Math.PI * 2);
      ctx.arc(cx, cy, dialR, Math.PI * 2, Math.PI, true);
      ctx.closePath();
      ctx.fillStyle = isLight ? "rgba(156, 113, 36, 0.13)" : "rgba(207, 169, 98, 0.12)";
      ctx.fill();
      ctx.strokeStyle = brassGrad;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.arc(cx, cy, outerR, Math.PI, Math.PI * 2);
      ctx.stroke();
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(cx, cy, dialR, Math.PI, Math.PI * 2);
      ctx.stroke();

      // Engraved Vernier Degree Ticks (0..100)
      for (let i = 0; i <= 100; i += 1) {
        const ang = Math.PI + (Math.PI * i) / 100;
        const isMajor = i % 10 === 0;
        const isMid = i % 5 === 0 && !isMajor;
        const r0 = isMajor ? dialR + 2 : (isMid ? dialR + 8 : dialR + 13);
        const r1 = outerR - 3;
        ctx.strokeStyle = isMajor
          ? (isLight ? "#7a5514" : "#f7dfa6")
          : (isLight ? "rgba(122, 85, 20, 0.45)" : "rgba(207, 169, 98, 0.45)");
        ctx.lineWidth = isMajor ? 1.8 : 0.9;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(ang) * r0, cy + Math.sin(ang) * r0);
        ctx.lineTo(cx + Math.cos(ang) * r1, cy + Math.sin(ang) * r1);
        ctx.stroke();

        if (isMajor) {
          const lr = outerR + 14;
          ctx.fillStyle = isLight ? "#5e4314" : "#d8be86";
          ctx.font = '700 10.5px Georgia, serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(String(i), cx + Math.cos(ang) * lr, cy + Math.sin(ang) * lr);
        }
      }
      ctx.restore();

      // 3. Inner Astrolabe Dial Well
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, dialR - 1, Math.PI, Math.PI * 2);
      ctx.closePath();
      ctx.clip();

      const wellGrad = ctx.createRadialGradient(cx, cy, innerR * 0.4, cx, cy, dialR);
      if (isLight) {
        wellGrad.addColorStop(0, "#f5eee0");
        wellGrad.addColorStop(1, "#e2d6be");
      } else {
        wellGrad.addColorStop(0, "#0f1833");
        wellGrad.addColorStop(1, "#070c1b");
      }
      ctx.fillStyle = wellGrad;
      ctx.fillRect(cx - dialR, cy - dialR, dialR * 2, dialR + 4);

      // Subtle concentric star chart rings & radial hairlines
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.18)" : "rgba(207, 169, 98, 0.16)";
      ctx.lineWidth = 1;
      [112, 162, 204].forEach((rr) => {
        ctx.beginPath();
        ctx.arc(cx, cy, rr, Math.PI, Math.PI * 2);
        ctx.stroke();
      });
      for (let i = 1; i < 10; i += 1) {
        const a = Math.PI + (Math.PI * i) / 10;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(a) * innerR, cy + Math.sin(a) * innerR);
        ctx.lineTo(cx + Math.cos(a) * dialR, cy + Math.sin(a) * dialR);
        ctx.stroke();
      }

      // 4. Target Bullseye Wedge [4 / 3 / 2 pt bands] — STRICT PRIVACY: ONLY when target_center is non-null!
      const hasTarget = g.target_center !== null && g.target_center !== undefined && !Number.isNaN(Number(g.target_center));
      if (hasTarget) {
        const tc = clamp(Number(g.target_center), 0, 100);
        const posToAng = (p) => Math.PI + (Math.PI * clamp(p, 0, 100)) / 100;
        const drawWedge = (halfWidth, fill, stroke, ptLabel, labelOffset) => {
          const a0 = posToAng(tc - halfWidth);
          const a1 = posToAng(tc + halfWidth);
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.arc(cx, cy, dialR - 3, a0, a1);
          ctx.closePath();
          ctx.fillStyle = fill;
          ctx.fill();
          if (stroke) {
            ctx.strokeStyle = stroke;
            ctx.lineWidth = 1.2;
            ctx.stroke();
          }
          if (ptLabel && labelOffset !== null) {
            const la = posToAng(tc + labelOffset);
            if (tc + labelOffset >= 2 && tc + labelOffset <= 98) {
              const lr = dialR - 24;
              ctx.fillStyle = isLight ? "#1a1409" : "#fff9e8";
              ctx.font = '800 12px Georgia, serif';
              ctx.textAlign = "center";
              ctx.textBaseline = "middle";
              ctx.fillText(ptLabel, cx + Math.cos(la) * lr, cy + Math.sin(la) * lr);
            }
          }
        };

        // Exact backend scoring radii: 2pt (<=12), 3pt (<=7), 4pt bullseye (<=3)
        drawWedge(12.5, isLight ? "rgba(181, 118, 42, 0.34)" : "rgba(181, 118, 42, 0.42)", "rgba(247, 223, 166, 0.4)", "2", -10);
        drawWedge(12.5, "rgba(0,0,0,0)", null, "2", 10);
        drawWedge(7.5, isLight ? "rgba(212, 164, 58, 0.56)" : "rgba(218, 173, 78, 0.62)", "rgba(255, 236, 180, 0.55)", "3", -5.5);
        drawWedge(7.5, "rgba(0,0,0,0)", null, "3", 5.5);
        drawWedge(3.5, isLight ? "rgba(196, 68, 46, 0.82)" : "rgba(216, 78, 54, 0.88)", "#ffe8b0", "4", 0);

        // Glowing center hairline
        const ca = posToAng(tc);
        ctx.strokeStyle = "#fff5d6";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(ca) * innerR, cy + Math.sin(ca) * innerR);
        ctx.lineTo(cx + Math.cos(ca) * (dialR - 3), cy + Math.sin(ca) * (dialR - 3));
        ctx.stroke();

        // If revealing, animate dual brass shutter doors sweeping open!
        if (isRevealing && wlRevealProgress < 1) {
          const ease = 1 - Math.pow(1 - wlRevealProgress, 3);
          const sweep = (Math.PI / 2) * (1 - ease);
          ctx.fillStyle = isLight ? "rgba(220, 206, 180, 0.94)" : "rgba(11, 18, 38, 0.94)";
          // Left shutter
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.arc(cx, cy, dialR, Math.PI, Math.PI + sweep);
          ctx.closePath();
          ctx.fill();
          // Right shutter
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.arc(cx, cy, dialR, Math.PI * 2 - sweep, Math.PI * 2);
          ctx.closePath();
          ctx.fill();
        }
      } else {
        // Hidden target: engraved closed brass observatory shutter
        const shutGrad = ctx.createLinearGradient(cx - dialR, cy - dialR, cx + dialR, cy);
        if (isLight) {
          shutGrad.addColorStop(0, "rgba(165, 134, 78, 0.22)");
          shutGrad.addColorStop(0.5, "rgba(226, 214, 188, 0.35)");
          shutGrad.addColorStop(1, "rgba(165, 134, 78, 0.22)");
        } else {
          shutGrad.addColorStop(0, "rgba(20, 32, 64, 0.72)");
          shutGrad.addColorStop(0.5, "rgba(33, 48, 92, 0.56)");
          shutGrad.addColorStop(1, "rgba(14, 23, 46, 0.72)");
        }
        ctx.fillStyle = shutGrad;
        ctx.beginPath();
        ctx.arc(cx, cy, dialR - 3, Math.PI, Math.PI * 2);
        ctx.closePath();
        ctx.fill();

        // Decorative star emblem & inscription
        ctx.fillStyle = isLight ? "rgba(122, 85, 20, 0.78)" : "rgba(247, 223, 166, 0.72)";
        ctx.font = '700 13px "Songti SC", "Noto Serif SC", Georgia, serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("✦ 靶心已隐蔽 · 拖拽指针调频 ✦", cx, cy - 132);
      }

      ctx.restore();

      // 5. Interactive Ornate Brass & Cinnabar Pointer Needle
      const activePos = wlDragging || canDragWavelengthDial(room) ? wlLocalDial : Number(g.dial_pos ?? 50);
      const needleAng = Math.PI + (Math.PI * clamp(activePos, 0, 100)) / 100;
      const tipX = cx + Math.cos(needleAng) * (dialR + 4);
      const tipY = cy + Math.sin(needleAng) * (dialR + 4);
      const perpX = -Math.sin(needleAng);
      const perpY = Math.cos(needleAng);

      ctx.save();
      // Needle shadow
      ctx.fillStyle = "rgba(2, 5, 14, 0.45)";
      ctx.beginPath();
      ctx.moveTo(tipX + 2, tipY + 3);
      ctx.lineTo(cx + perpX * 8 + 2, cy + perpY * 8 + 3);
      ctx.lineTo(cx - perpX * 8 + 2, cy - perpY * 8 + 3);
      ctx.closePath();
      ctx.fill();

      // Tapered Cinnabar-Brass Needle Body
      const needleGrad = ctx.createLinearGradient(cx, cy, tipX, tipY);
      needleGrad.addColorStop(0, "#cfa962");
      needleGrad.addColorStop(0.55, "#e46b58");
      needleGrad.addColorStop(1, "#ffebb8");
      ctx.fillStyle = needleGrad;
      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(cx + perpX * 7.5, cy + perpY * 7.5);
      ctx.lineTo(cx - perpX * 7.5, cy - perpY * 7.5);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "#fff1ca";
      ctx.lineWidth = 1;
      ctx.stroke();

      // Glowing Tip Diamond Knob
      ctx.fillStyle = "#e46b58";
      ctx.strokeStyle = "#fff2cc";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.arc(tipX, tipY, wlDragging ? 8.5 : 6.8, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Horizontal Brass Baseline Bar
      ctx.strokeStyle = brassGrad;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.moveTo(cx - outerR - 8, cy);
      ctx.lineTo(cx + outerR + 8, cy);
      ctx.stroke();

      // Central Engraved Brass Pivot Hub with live numeric readout
      const hubGrad = ctx.createRadialGradient(cx - 10, cy - 10, 4, cx, cy, 40);
      if (isLight) {
        hubGrad.addColorStop(0, "#fff4d6");
        hubGrad.addColorStop(0.58, "#c99e4c");
        hubGrad.addColorStop(1, "#6f4e16");
      } else {
        hubGrad.addColorStop(0, "#243563");
        hubGrad.addColorStop(0.65, "#101831");
        hubGrad.addColorStop(1, "#070b18");
      }
      ctx.fillStyle = hubGrad;
      ctx.beginPath();
      ctx.arc(cx, cy, 38, Math.PI, Math.PI * 2);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = brassGrad;
      ctx.lineWidth = 2.4;
      ctx.stroke();

      ctx.fillStyle = isLight ? "#1a1409" : "#ffe8b0";
      ctx.font = '900 21px Georgia, serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(String(Math.round(activePos)), cx, cy - 15);

      // Left / Right corner horizon markers
      ctx.fillStyle = isLight ? "#5e4314" : "#b8c3dc";
      ctx.font = '700 11.5px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "left";
      ctx.fillText(`◀ ${shortName(g.spectrum?.left || "左极", 10)}`, cx - outerR, cy + 20);
      ctx.textAlign = "right";
      ctx.fillText(`${shortName(g.spectrum?.right || "右极", 10)} ▶`, cx + outerR, cy + 20);
      ctx.textAlign = "center";
      ctx.fillStyle = isLight ? "#7a5514" : "#d4ae64";
      ctx.fillText(hasTarget && !isRevealing ? "✦ 通灵者私密靶心视野 ✦" : "0 ─── 星盘刻度 ─── 100", cx, cy + 20);
      ctx.restore();

      // 6. Celebration Particles on Reveal
      if (wlParticles.length) {
        for (let i = wlParticles.length - 1; i >= 0; i -= 1) {
          const p = wlParticles[i];
          const age = (now - p.born) / p.life;
          if (age >= 1) {
            wlParticles.splice(i, 1);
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
          ctx.arc(p.x, p.y, p.r * (1 - age * 0.35), 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        }
      }
    }

    function renderWavelength(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.wavelength)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.round}:${g.viewer_seat_id || ""}:${g.dial_pos}:${g.clue || ""}:${g.total_coop_score || 0}:${busy ? 1 : 0}`;
      if (sig === renderKeys.wavelength) return;
      renderKeys.wavelength = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "wavelength");
        return;
      }

      maybeCelebrate(room, g);

      const refs = sh.refs;
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const psychic = seats.find((s) => s.seat_id === g.psychic_seat_id);
      const isPsychic = Boolean(g.viewer_seat_id && g.viewer_seat_id === g.psychic_seat_id);
      const canDrag = canDragWavelengthDial(room);

      const roundSig = `${g.round}:${g.phase}`;
      if (roundSig !== wlRoundSig) {
        wlRoundSig = roundSig;
        if (!wlDragging) {
          wlLocalDial = clamp(Number(g.dial_pos ?? 50), 0, 100);
        }
        if (g.phase === "clue") {
          wlClueDraft = "";
          refs.clueInput.value = "";
        }
      } else if (!wlDragging && g.phase !== "dial") {
        wlLocalDial = clamp(Number(g.dial_pos ?? 50), 0, 100);
      }

      // Trigger reveal animation & particle burst once per reveal
      if (g.phase === "reveal" || g.phase === "finished") {
        const revKey = `${g.round}:${g.seq}:${g.phase}`;
        if (revKey !== wlRevealKey) {
          wlRevealKey = revKey;
          wlRevealProgress = isLite() ? 1 : 0.01;
          wlLastFrameTime = performance.now();
          ensureRaf();
        }
        const burstKey = `${g.round}:${g.target_center}:${g.dial_pos}`;
        if (burstKey !== wlLastBurstKey && Number(g.last_round_points || 0) >= 3) {
          wlLastBurstKey = burstKey;
          spawnWavelengthBurst(320, 220, Number(g.last_round_points) >= 4 ? 36 : 22);
          getSfx().chime?.();
        }
      } else {
        wlRevealKey = "";
        wlRevealProgress = 0;
      }

      const phaseMap = {
        clue: "通灵出题",
        dial: "星盘调频",
        reveal: "开盘揭晓",
        finished: "星盘收官",
      };
      const pills = [
        { text: `第 ${g.round || 1} / ${g.max_rounds || 6} 轮`, cls: "is-gold" },
        { text: phaseMap[g.phase] || g.phase, cls: "is-violet" },
        { text: `同频总分 ${g.total_coop_score || 0} / ${g.target_score || 10}`, cls: "is-emerald" },
      ];
      renderCommonActiveChrome(sh, room, g, "wavelength", pills);

      // 1. Opposing Left <-> Right Spectrum Banner
      refs.spectrumBox.replaceChildren();
      const leftPole = el("div", "wl-pole");
      leftPole.append(el("span", "wl-pole-kicker", "◀ 0 · 左侧极点"), el("span", "wl-pole-label", g.spectrum?.left || "极左"));
      const midDiv = el("div", "wl-pole-divider", "◄ 波长光谱 ►");
      const rightPole = el("div", "wl-pole is-right");
      rightPole.append(el("span", "wl-pole-kicker", "右侧极点 · 100 ▶"), el("span", "wl-pole-label", g.spectrum?.right || "极右"));
      refs.spectrumBox.append(leftPole, midDiv, rightPole);

      // 2. Canvas draggable cursor & hint
      refs.canvas.classList.toggle("is-draggable", canDrag && !busy);
      refs.canvasHint.textContent = canDrag
        ? "直接按住拖拽黄铜星盘指针，或使用下方滑块精调后点击锁定"
        : (isPsychic && g.phase === "clue"
          ? `你是本轮通灵者！你的靶心位于 ${g.target_center}，请在下方向队友发出线索词`
          : (isPsychic && g.phase === "dial"
            ? "等待队友根据你的线索调整并锁定黄铜星盘…"
            : (g.phase === "reveal" ? "星盘护门已开启，查看本轮命中精度！" : "观星台调频中…")));

      // 3. Psychic Clue Input Area (persistent input box!)
      const showClueInput = Boolean(g.phase === "clue" && isPsychic && g.can_act && !g.finished);
      refs.clueArea.hidden = !showClueInput;
      if (showClueInput) {
        refs.cluePrompt.textContent = `通灵者密令 · 靶心位置 ${g.target_center}（0=${g.spectrum?.left || "左"}，100=${g.spectrum?.right || "右"}）`;
        if (document.activeElement !== refs.clueInput) {
          refs.clueInput.value = wlClueDraft;
        }
        refs.clueSubmitBtn.disabled = busy;
      }

      // 4. Clue Plaque (when clue given or waiting for psychic)
      if (g.clue) {
        refs.cluePlaque.hidden = false;
        refs.cluePlaque.replaceChildren();
        const cLeft = el("div", "v13b-header-copy");
        cLeft.append(
          el("span", "v13b-sec-meta", `通灵者【${psychic?.name || "通灵者"}】给出的线索：`),
          el("span", "wl-clue-word", `「 ${g.clue} 」`),
        );
        refs.cluePlaque.append(cLeft, el("span", "v13b-pill is-gold", `星盘当前：${Math.round(canDrag ? wlLocalDial : Number(g.dial_pos ?? 50))}`));
      } else if (!showClueInput && !g.finished) {
        refs.cluePlaque.hidden = false;
        refs.cluePlaque.replaceChildren(
          el("span", "v13b-muted", `等待通灵者【${psychic?.name || "通灵者"}】观察隐蔽靶心并构思线索词…`),
        );
      } else {
        refs.cluePlaque.hidden = true;
      }

      // 5. Dial Controls (persistent slider & Lock CTA)
      refs.dialControls.hidden = !canDrag;
      if (canDrag) {
        updateWavelengthDialUi(refs);
        refs.slider.disabled = busy;
        refs.btnMinus.disabled = busy;
        refs.btnPlus.disabled = busy;
        refs.previewBtn.disabled = busy;
        refs.lockBtn.disabled = busy;
      }

      // 6. Reveal Box & Next Round CTA
      if (g.phase === "reveal" && !g.finished) {
        refs.revealBox.hidden = false;
        refs.revealBox.replaceChildren();
        const diff = g.target_center !== null && g.target_center !== undefined
          ? Math.abs(Number(g.target_center) - Number(g.dial_pos ?? 50))
          : 0;
        const pts = Number(g.last_round_points || 0);
        const rh = el("div", "v13b-sec-head");
        rh.append(
          el("h3", "v13b-sec-title", pts >= 4 ? "✦ 靶心正中！完美共振 +4 分！" : (pts > 0 ? `星盘共振命中！本轮 +${pts} 分` : "擦肩而过！本轮 +0 分")),
          el("span", "v13b-pill is-gold", `靶心 ${g.target_center} · 星盘 ${g.dial_pos} · 偏差 ${diff}`),
        );
        const nextBtn = el("button", "v13b-btn v13b-btn-primary", "进入下一轮");
        nextBtn.type = "button";
        nextBtn.disabled = busy || !g.viewer_seat_id;
        nextBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction({ action: "next_round" }, "进入下一轮失败");
        });
        const aRow = el("div", "v13b-lobby-actions");
        aRow.append(nextBtn);
        refs.revealBox.append(rh, aRow);
      } else {
        refs.revealBox.hidden = true;
      }

      // 7. Score Progress Bar & Seats Strip
      refs.scoreBox.replaceChildren();
      const scoreWrap = el("div", "wl-score-bar-box");
      const shHead = el("div", "v13b-sec-head");
      const totalScore = Number(g.total_coop_score || 0);
      const targetScore = Math.max(1, Number(g.target_score || 10));
      shHead.append(
        el("h3", "v13b-sec-title", "星穹同频进度"),
        el("span", "v13b-sec-meta", `${totalScore} / ${targetScore} 分`),
      );
      const prog = el("progress", "v13b-progress");
      prog.max = targetScore;
      prog.value = Math.min(targetScore, totalScore);
      scoreWrap.append(shHead, prog);

      const sRow = el("div", "wl-seats-row");
      seats.forEach((s) => {
        const pill = el("span", `wl-seat-pill${s.is_psychic || s.seat_id === g.psychic_seat_id ? " is-psychic" : ""}`);
        const tag = (s.is_psychic || s.seat_id === g.psychic_seat_id) ? "✦ 通灵者" : "调频员";
        pill.textContent = `${shortName(s.name, 7)} · ${tag} · ${s.score || 0}分`;
        sRow.append(pill);
      });
      refs.scoreBox.append(scoreWrap, sRow);

      drawWavelengthCanvas(performance.now());
    }

    /* ======================================================================
       GAME 6: MICRO MYSTERY (迷你搜证推理)
       ====================================================================== */

    function renderMicroMystery(sh, room) {
      const g = room.game;
      const inLobby = !g || room.status === "setup" || room.status === "waiting";
      const sig = inLobby
        ? `lobby:${lobbyVisitorsSig(room)}:${JSON.stringify(lobbyOpts.micro_mystery)}:${busy ? 1 : 0}`
        : `game:${g.seq}:${g.phase}:${g.ap_left}:${g.viewer_seat_id || ""}:${g.my_vote || ""}:${mmTab}:${mmSelectedSuspectId}:${busy ? 1 : 0}`;
      if (sig === renderKeys.micro_mystery) return;
      renderKeys.micro_mystery = sig;

      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;
      if (inLobby) {
        renderLobby(sh, room, "micro_mystery");
        return;
      }

      maybeCelebrate(room, g);

      const refs = sh.refs;
      const caseInfo = g.case || {};
      const suspects = Array.isArray(g.suspects) ? g.suspects : [];
      const evidences = Array.isArray(g.evidences) ? g.evidences : [];
      const timeline = Array.isArray(g.timeline) ? g.timeline : [];
      const seats = Array.isArray(g.seats) ? g.seats : [];
      const apLeft = Number(g.ap_left ?? 0);
      const apMax = Math.max(1, Number(g.ap_max ?? 8));

      const caseSig = `${caseInfo.id || ""}:${room.room_id || ""}`;
      if (caseSig !== mmCaseSig) {
        mmCaseSig = caseSig;
        mmDrafts = {};
        mmTab = "evidence";
        mmSelectedSuspectId = suspects[0]?.id || "";
      }
      if (!suspects.some((s) => s.id === mmSelectedSuspectId)) {
        mmSelectedSuspectId = suspects[0]?.id || "";
      }

      const inspectedCnt = evidences.filter((e) => e.inspected).length;
      const phaseLabels = {
        investigate: "现场搜证",
        vote: "指认真凶",
        finished: "真相大白",
      };
      const pills = [
        { text: phaseLabels[g.phase] || g.phase, cls: g.phase === "vote" ? "is-cinnabar" : "is-gold" },
        { text: `行动点 AP ${apLeft}/${apMax}`, cls: apLeft > 0 ? "is-emerald" : "is-cinnabar" },
        { text: `已勘验 ${inspectedCnt}/${evidences.length}` },
      ];
      renderCommonActiveChrome(sh, room, g, "micro_mystery", pills);

      // 1. Case Briefing Header & AP Meter
      refs.briefingBox.replaceChildren();
      refs.briefingBox.append(el("h3", "mm-case-title", `【机密案卷】${caseInfo.title || "星穹疑案"}`));
      const metaRow = el("div", "mm-case-meta");
      if (caseInfo.setting) metaRow.append(el("span", "", `案发地：${caseInfo.setting}`));
      if (caseInfo.victim) metaRow.append(el("span", "", `受害者：${caseInfo.victim}`));
      refs.briefingBox.append(metaRow, el("p", "mm-case-summary", caseInfo.summary || "请搜证并盘问嫌疑人，找出真凶。"));

      const apRow = el("div", "mm-ap-row");
      const apLeftBox = el("div", "v13b-ctrl-group");
      apLeftBox.append(el("span", "v13b-ctrl-label", `剩余行动点 (${apLeft}/${apMax})：`));
      const pips = el("div", "mm-ap-pips");
      for (let i = 0; i < apMax; i += 1) {
        pips.append(el("span", `mm-ap-pip${i < apLeft ? " is-full" : ""}`));
      }
      apLeftBox.append(pips);
      apRow.append(apLeftBox);

      if (g.phase === "investigate" && !g.finished) {
        const startVoteBtn = el(
          "button",
          `v13b-btn ${apLeft <= 0 ? "v13b-btn-primary" : "v13b-btn-brass"} v13b-btn-sm`,
          apLeft <= 0 ? "AP 已用尽 · 发起指认投票" : "发起指认投票",
        );
        startVoteBtn.type = "button";
        startVoteBtn.disabled = busy || !g.viewer_seat_id;
        startVoteBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendAction({ action: "start_vote" }, "发起投票失败");
        });
        apRow.append(startVoteBtn);
      }
      refs.briefingBox.append(apRow);

      // 2. Dramatic Truth Reveal Epilogue (ONLY when finished && truth present!)
      if (g.phase === "finished" && g.truth) {
        refs.truthBox.hidden = false;
        refs.truthBox.replaceChildren();
        refs.truthBox.append(
          el("span", "mm-truth-stamp", "CASE CLOSED · 真相大白"),
          el("div", "mm-truth-culprit", `真凶：${g.truth.culprit_name || g.truth.culprit_id || "已揭晓"}`),
        );
        if (g.truth.motive) {
          refs.truthBox.append(el("div", "mm-ev-detail", `作案动机：${g.truth.motive}`));
        }
        if (g.truth.method) {
          refs.truthBox.append(el("div", "mm-ev-detail", `作案手法：${g.truth.method}`));
        }
        if (g.truth.full_story) {
          refs.truthBox.append(el("div", "mm-truth-story", g.truth.full_story));
        }

        // Revealed Votes Summary
        const votePills = el("div", "v13b-pills");
        const suspectNameById = new Map(suspects.map((s) => [s.id, s.name]));
        seats.forEach((s) => {
          const vName = s.vote_suspect_id ? (suspectNameById.get(s.vote_suspect_id) || s.vote_suspect_id) : "未投";
          const hit = s.vote_suspect_id && s.vote_suspect_id === g.truth.culprit_id;
          votePills.append(
            el("span", `v13b-pill${hit ? " is-emerald" : " is-cinnabar"}`, `${shortName(s.name, 6)} → ${vName}${hit ? " ✓" : " ✕"}`),
          );
        });
        refs.truthBox.append(votePills);
      } else {
        refs.truthBox.hidden = true;
      }

      // 3. Accusation Voting Panel (when phase === "vote")
      if (g.phase === "vote" && !g.finished) {
        refs.voteBox.hidden = false;
        refs.voteBox.replaceChildren();
        const vh = el("div", "v13b-sec-head");
        vh.append(
          el("h3", "v13b-sec-title", "终极指认投票 · 锁定唯一真凶"),
          el("span", "v13b-sec-meta", g.my_vote ? "你已完成指认，等待其他侦探表决…" : "点击下方你认定的真凶卡片完成投票"),
        );
        const seatPills = el("div", "v13b-pills");
        seats.forEach((s) => {
          seatPills.append(
            el("span", `v13b-pill${s.voted ? " is-emerald" : ""}`, `${shortName(s.name, 6)}：${s.voted ? "已指认" : "思考中"}`),
          );
        });
        const vGrid = el("div", "mm-vote-grid");
        suspects.forEach((sus) => {
          const isVoted = g.my_vote === sus.id;
          const vCard = el("button", `mm-vote-card${isVoted ? " is-voted" : ""}`);
          vCard.type = "button";
          vCard.disabled = busy || !g.viewer_seat_id || Boolean(g.my_vote);
          vCard.append(
            el("strong", "mm-sus-name", `${sus.name} · ${sus.role || ""}`),
            el("span", "v13b-sec-meta", sus.trait ? `特征：${sus.trait}` : ""),
            el("span", "v13b-muted", sus.alibi ? `不在场声明：${sus.alibi}` : ""),
          );
          if (isVoted) vCard.append(el("span", "v13b-pill is-cinnabar", "✓ 你已指认此人"));
          vCard.addEventListener("click", () => {
            getSfx().chime?.();
            sendAction({ action: "vote", suspect_id: sus.id }, "提交指认投票失败");
          });
          vGrid.append(vCard);
        });
        refs.voteBox.append(vh, seatPills, vGrid);
      } else {
        refs.voteBox.hidden = true;
      }

      // 4. Dossier Folder Tabs
      refs.tabsBar.replaceChildren();
      const tabDefs = [
        { id: "evidence", label: `证据现场 (${inspectedCnt}/${evidences.length})` },
        { id: "suspects", label: `嫌疑人盘问 (${suspects.length})` },
        { id: "timeline", label: `线索时间线 (${timeline.length})` },
      ];
      tabDefs.forEach((td) => {
        const tb = el("button", `mm-tab-btn${mmTab === td.id ? " is-active" : ""}`, td.label);
        tb.type = "button";
        tb.addEventListener("click", () => {
          mmTab = td.id;
          getSfx().click?.();
          invalidate("micro_mystery");
          render();
        });
        refs.tabsBar.append(tb);
      });

      // Tab 1: Evidence Cards (6 clickable forensic evidence files)
      refs.evidencePane.hidden = mmTab !== "evidence";
      if (mmTab === "evidence") {
        refs.evidencePane.replaceChildren();
        const canInspect = Boolean(g.phase === "investigate" && g.can_act && apLeft > 0 && !g.finished);
        evidences.forEach((ev) => {
          const card = el("div", `mm-ev-card${ev.inspected ? " is-inspected" : ""}`);
          const top = el("div", "v13b-sec-head");
          top.append(
            el("strong", "mm-sus-name", ev.title || "现场证物"),
            el("span", `v13b-pill${ev.inspected ? " is-gold" : ""}`, ev.inspected ? "已勘验" : (ev.tag || "待勘验")),
          );
          card.append(top, el("span", "v13b-sec-meta", `位置：${ev.location || "案发现场"}`));
          if (ev.inspected && ev.detail) {
            card.append(el("div", "mm-ev-detail", ev.detail));
          } else {
            const btn = el("button", "v13b-btn v13b-btn-brass v13b-btn-sm", apLeft > 0 ? "消耗 1 AP 勘验取证" : "行动点已耗尽");
            btn.type = "button";
            btn.disabled = busy || !canInspect;
            btn.addEventListener("click", () => {
              getSfx().place?.();
              sendAction({ action: "inspect", evidence_id: ev.id }, "勘验证物失败");
            });
            card.append(btn);
          }
          refs.evidencePane.append(card);
        });
      }

      // Tab 2: Suspect Interrogation (4 suspects + alibi + preset quick-questions + custom input + testimony log)
      refs.suspectsPane.hidden = mmTab !== "suspects";
      if (mmTab === "suspects") {
        refs.suspectsStrip.replaceChildren();
        suspects.forEach((sus) => {
          const tCnt = Array.isArray(sus.testimonies) ? sus.testimonies.length : 0;
          const tab = el("button", `mm-sus-tab${sus.id === mmSelectedSuspectId ? " is-active" : ""}`);
          tab.type = "button";
          tab.append(
            el("span", "mm-sus-name", sus.name),
            el("span", "mm-sus-role", `${sus.role || "嫌疑人"} · 笔录 ${tCnt}`),
          );
          tab.addEventListener("click", () => {
            mmSelectedSuspectId = sus.id;
            refs.askInput.value = mmDrafts[sus.id] || "";
            getSfx().click?.();
            invalidate("micro_mystery");
            render();
          });
          refs.suspectsStrip.append(tab);
        });

        refs.suspectDetail.replaceChildren();
        const activeSus = suspects.find((s) => s.id === mmSelectedSuspectId) || suspects[0];
        const canAsk = Boolean(g.phase === "investigate" && g.can_act && apLeft > 0 && !g.finished);
        if (activeSus) {
          const head = el("div", "v13b-sec-head");
          head.append(
            el("h3", "v13b-sec-title", `${activeSus.name} · ${activeSus.role || ""}`),
            activeSus.trait ? el("span", "v13b-pill is-violet", activeSus.trait) : el("span", "", ""),
          );
          refs.suspectDetail.append(
            head,
            el("div", "mm-alibi-box", `不在场证明：${activeSus.alibi || "尚未陈述"}`),
          );

          const quickQs = Array.isArray(activeSus.questions) ? activeSus.questions : [];
          if (quickQs.length > 0 && g.phase === "investigate") {
            refs.suspectDetail.append(el("span", "v13b-ctrl-label", "快捷盘问（每次消耗 1 AP）："));
            const qWrap = el("div", "mm-quick-qs");
            quickQs.forEach((qText) => {
              const qb = el("button", "v13b-btn v13b-btn-xs v13b-btn-brass", qText);
              qb.type = "button";
              qb.disabled = busy || !canAsk;
              qb.addEventListener("click", () => {
                getSfx().click?.();
                sendAction({ action: "ask", suspect_id: activeSus.id, question: qText }, "盘问嫌疑人失败");
              });
              qWrap.append(qb);
            });
            refs.suspectDetail.append(qWrap);
          }

          // Testimony Log
          const logs = Array.isArray(activeSus.testimonies) ? activeSus.testimonies : [];
          refs.suspectDetail.append(el("span", "v13b-ctrl-label", `口供笔录 (${logs.length})：`));
          const tList = el("div", "mm-testimony-list");
          if (!logs.length) {
            tList.append(el("span", "v13b-muted", "尚未对该嫌疑人进行盘问，点击快捷问题或在下方输入自定义追问。"));
          } else {
            logs.forEach((item) => {
              const row = el("div", "mm-testimony-item");
              row.append(
                el("div", "mm-testimony-q", `问（${item.by || "侦探"}）：${item.q || ""}`),
                el("div", "mm-testimony-a", `答（${activeSus.name}）：${item.a || ""}`),
              );
              tList.append(row);
            });
          }
          refs.suspectDetail.append(tList);
        }

        // Persistent Custom Question Input Row
        refs.askRow.hidden = g.phase !== "investigate" || g.finished;
        if (!refs.askRow.hidden) {
          if (document.activeElement !== refs.askInput) {
            refs.askInput.value = mmDrafts[mmSelectedSuspectId] || "";
          }
          refs.askInput.disabled = busy || !canAsk;
          refs.askBtn.disabled = busy || !canAsk;
        }
      }

      // Tab 3: Clues Timeline
      refs.timelinePane.hidden = mmTab !== "timeline";
      if (mmTab === "timeline") {
        refs.timelinePane.replaceChildren();
        refs.timelinePane.append(el("h3", "v13b-sec-title", "已解锁案发线索时间线"));
        if (!timeline.length) {
          refs.timelinePane.append(el("span", "v13b-muted", "勘验现场物证或盘问嫌疑人后，关键时间节点将自动归档于此。"));
        } else {
          const tl = el("div", "mm-timeline");
          timeline.forEach((ev) => {
            const item = el("div", "mm-tl-item");
            item.append(
              el("span", "mm-tl-time", ev.time || "关键时刻"),
              el("span", "mm-tl-text", ev.text || ""),
            );
            tl.append(item);
          });
          refs.timelinePane.append(tl);
        }
      }
    }

    /* ======================================================================
       Unified Animation Scheduler & Module Lifecycle API
       ====================================================================== */

    function shouldAnimateActive() {
      if (isLite()) return false;
      const room = host.getRoom?.();
      if (!room?.game || room.status === "setup" || room.status === "waiting") return false;
      if (room.game_type !== "wavelength") return false;
      const revealing = (room.game.phase === "reveal" || room.game.phase === "finished") && wlRevealProgress < 1;
      return revealing || wlParticles.length > 0;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      const tick = (now) => {
        if (!shouldAnimateActive()) {
          rafId = 0;
          drawWavelengthCanvas(now);
          return;
        }
        drawWavelengthCanvas(now);
        rafId = window.requestAnimationFrame(tick);
      };
      rafId = window.requestAnimationFrame(tick);
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      wlParticles = [];
      wlDragging = false;
    }

    function redrawActiveCanvas() {
      const room = host.getRoom?.();
      if (!room?.game) return;
      if (room.game_type === "wavelength") {
        drawWavelengthCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
      } else if (room.game_type === "exploding_kittens" && shell?.refs?.gaugeCanvas) {
        drawEkHazardGauge(shell.refs.gaugeCanvas, room.game.bomb_probability);
      }
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });
      splTurnSig = "";
      splPicked = {};
      splDiscard = {};
      llSeqSig = "";
      llSelectedCard = null;
      llSelectedTarget = "";
      llGuardGuess = 2;
      dvcSeqSig = "";
      dvcTarget = null;
      dvcPickedNum = null;
      ekSeqSig = "";
      ekSelectedCardId = "";
      ekSelectedCats = [];
      ekSelectedTarget = "";
      ekInsertPos = 0;
      ekInsertInitSig = "";
      wlRoundSig = "";
      wlLocalDial = 50;
      wlDragging = false;
      wlClueDraft = "";
      wlRevealProgress = 0;
      wlRevealKey = "";
      wlLastBurstKey = "";
      mmTab = "evidence";
      mmSelectedSuspectId = "";
      mmDrafts = {};
      mmCaseSig = "";
      shell = null;
    }

    function render() {
      const room = host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v13Stage");

      if (!V13_B_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v13Owner === "v13b") {
          stage.replaceChildren();
          delete stage.dataset.v13Owner;
          delete stage.dataset.v13Game;
          shell = null;
        }
        return;
      }

      if (!stage) return;
      stage.hidden = false;
      const sh = ensureShell(stage, t);

      if (t === "splendor") renderSplendor(sh, room);
      else if (t === "love_letter") renderLoveLetter(sh, room);
      else if (t === "da_vinci_code") renderDaVinciCode(sh, room);
      else if (t === "exploding_kittens") renderExplodingKittens(sh, room);
      else if (t === "wavelength") renderWavelength(sh, room);
      else if (t === "micro_mystery") renderMicroMystery(sh, room);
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

  window.GameCompanionV13B = {
    createModule,
    create: createModule,
  };
})();
