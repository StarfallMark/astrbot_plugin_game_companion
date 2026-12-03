(() => {
  "use strict";

  const HANABI_SUITS = [
    { key: "emerald", label: "翠玉", short: "翠" },
    { key: "amber", label: "琥珀", short: "琥" },
    { key: "ruby", label: "绯红", short: "绯" },
    { key: "sapphire", label: "星蓝", short: "蓝" },
    { key: "amethyst", label: "紫晶", short: "紫" },
  ];

  const HANABI_SUIT_MAP = Object.fromEntries(HANABI_SUITS.map((s) => [s.key, s]));

  const RAID_KIND_LABELS = {
    attack: "攻击",
    multi_attack: "连击",
    block: "护盾",
    shield: "护盾",
    debuff: "破甲",
    charge: "充能",
    heal: "治愈",
    heal_shield: "护愈",
    support: "支援",
  };

  const RAID_STAGE_NAMES = ["Ⅰ 迷雾傀儡", "Ⅱ 曜石巨像", "Ⅲ 星穹古龙"];

  const TM_SIGNAL_LABELS = {
    very_low: "很小",
    low: "偏小",
    mid: "居中",
    high: "偏大",
    wait: "等等我",
    go: "你先出",
  };

  function historyLine(ev, botName) {
    if (!ev) return "";
    if (typeof ev === "string") return ev.replace(/\bBot\b/g, botName);
    const explicit = String(ev.summary || ev.message || ev.text || ev.label || "");
    if (explicit) return explicit.replace(/\bBot\b/g, botName);
    const who = ev.actor === "bot" ? botName : ev.actor === "human" ? "你" : "";
    const act = String(ev.action || ev.type || "");
    if (act === "give_clue" || act === "clue") {
      if (ev.clue_type === "color") {
        const s = HANABI_SUIT_MAP[ev.value];
        return `${who}提示颜色「${s ? s.label : ev.value}」（命中 ${ev.matched_count ?? (ev.matched_slots || []).length} 张）`;
      }
      if (ev.clue_type === "number") {
        return `${who}提示数字「${ev.value}」（命中 ${ev.matched_count ?? (ev.matched_slots || []).length} 张）`;
      }
      if (ev.clue) return `${who}给出暗号：「${ev.clue} · ${ev.count ?? 1}」`;
    }
    if (act === "turn_end") {
      const reason = String(ev.reason || "");
      if (reason === "manual_stop") return `${who || "你"}主动结束本轮猜词`;
      if (reason === "bystander") return "翻到路人，换边继续";
      if (reason === "limit_reached") return "猜词次数用尽，换边继续";
      if (reason === "bot_stop") return `${botName}谨慎收手，换边继续`;
      return "本轮结束，换边继续";
    }
    if (act === "play") {
      const card = ev.card || {};
      const s = HANABI_SUIT_MAP[card.color];
      const cText = `${s ? s.label : ""}${card.number || ""}`;
      return ev.success
        ? `${who}成功点燃 ${cText} 烟花${ev.clue_refunded ? "（满 5 回赠 1 线索！）" : ""}`
        : `${who}误打 ${cText}，引信 -1`;
    }
    if (act === "discard") {
      const card = ev.card || {};
      const s = HANABI_SUIT_MAP[card.color];
      return `${who}弃置 ${s ? s.label : ""}${card.number || ""}，回收 1 线索`;
    }
    if (act === "request_brief") return `已向 ${botName} 汇报「${ev.module_title || "模块"}」`;
    if (act === "act_module") {
      return (ev.module_disarmed || ev.disarmed)
        ? `成功拆除「${ev.module_title || "机关"}」✓`
        : ev.correct
        ? `「${ev.module_title || "机关"}」操作正确`
        : `「${ev.module_title || "机关"}」触发警告！失误 +1`;
    }
    if (act === "play_card") return `${who}打出「${ev.card_name || ev.card || "技能牌"}」`;
    if (act === "end_turn") return `${who || "本回合"}结束，${botName} 与首领结算回合`;
    if (act === "flag" || act === "recommend" || act === "bot_assist") {
      if (ev.reason) return String(ev.reason).replace(/\bBot\b/g, botName);
    }
    if (act === "sonar_scan") {
      const decCnt = Array.isArray(ev.cells_decoded) ? ev.cells_decoded.length : Number(ev.cells_decoded || 0);
      return `${botName}声呐扫描 (${Number(ev.row) + 1}, ${Number(ev.col) + 1})：3×3 共 ${ev.mines_in_3x3 ?? 0} 雷${decCnt > 0 ? `，破译 ${decCnt} 格干扰` : ""}`;
    }
    if (act === "reveal" || act === "chord") {
      if (ev.reason && /[\u4e00-\u9fff]/.test(String(ev.reason))) {
        return String(ev.reason).replace(/\bBot\b/g, botName);
      }
      return ev.hit_mine
        ? `${who}触发地雷（护盾吸收，已安全排爆）`
        : `${who}安全勘探了 ${ev.revealed_count ?? 1} 格`;
    }
    if (act === "toggle_flag") return `${who}${ev.flagged ? "插上" : "拔除"}了 (${Number(ev.row) + 1}, ${Number(ev.col) + 1}) 的旗帜`;
    if (act === "guess") {
      const rMap = { agent: "特工 ✓", bystander: "路人", assassin: "杀手 ☠" };
      return `${who}翻开「${ev.word || ""}」→ ${rMap[ev.role] || ev.role || ""}`;
    }
    if (act === "play_lowest") {
      const num = ev.card ?? ev.played_card ?? "";
      return ev.mistake
        ? `${who}打出 ${num}，节奏错拍！生命 -1`
        : `${who}稳健打出 ${num}`;
    }
    if (act === "signal" || act === "send_signal") {
      const sigLabel = ev.signal_label || TM_SIGNAL_LABELS[ev.signal] || ev.signal || "";
      if (ev.bot_played && ev.bot_card !== undefined && ev.bot_card !== null) {
        return `你发出「${sigLabel}」，${botName}打出 ${ev.bot_card}${ev.mistake ? "（错拍 -1命）" : ""}`;
      }
      return `你发出直觉信号「${sigLabel}」`;
    }
    if (act === "use_star") {
      const parts = [];
      if (ev.human_discarded !== undefined && ev.human_discarded !== null) parts.push(`你的 ${ev.human_discarded}`);
      if (ev.bot_discarded !== undefined && ev.bot_discarded !== null) parts.push(`${botName} 的 ${ev.bot_discarded}`);
      return parts.length ? `发射飞镖！安全弃出 ${parts.join(" 与 ")}` : "发射飞镖！双方同时安全弃出最小牌";
    }
    if (act === "timeout") return "倒计时归零，任务结束";
    if (act === "resign") return "你选择了结束本局";
    if (ev.reason && /[\u4e00-\u9fff]/.test(String(ev.reason))) {
      return String(ev.reason).replace(/\bBot\b/g, botName);
    }
    return "";
  }

  function renderHistoryBox(el, history, botName, emptyText) {
    if (!el) return;
    el.replaceChildren();
    const list = Array.isArray(history) ? history.slice(-6).reverse() : [];
    if (!list.length) {
      const span = document.createElement("span");
      span.className = "v5-sub-meta";
      span.textContent = emptyText;
      el.appendChild(span);
      return;
    }
    list.forEach((ev) => {
      const text = historyLine(ev, botName);
      if (!text) return;
      const item = document.createElement("div");
      item.className = "v4-history-item";
      item.textContent = text;
      el.appendChild(item);
    });
  }

  function formatMmSs(totalSeconds) {
    const secs = Math.max(0, Math.ceil(Number(totalSeconds) || 0));
    const mm = String(Math.floor(secs / 60)).padStart(2, "0");
    const ss = String(secs % 60).padStart(2, "0");
    return `${mm}:${ss}`;
  }

  function createModule(host) {
    let busy = false;

    // Diff keys to eliminate 1s polling flicker
    let lastHanabiKey = "";
    let lastBombKey = "";
    let lastRaidKey = "";
    let lastMsKey = "";
    let lastCdKey = "";
    let lastTmKey = "";

    // Transient per-game UI states
    let hanabiSelectedSlot = -1;
    let prevHanabiFives = new Set();

    let bombSelectedMod = 0;
    let bombLocalFreq = new Map();
    let bombLocalSwitches = new Map();
    let bombClockAnchor = { remaining: 0, syncedAt: 0, active: false };

    let raidAllyTarget = "human";
    let msMode = "reveal";
    let cdClueCount = 2;
    let cdShowMyKey = false;

    // Boss Raid staged battle choreography state
    let raidHydrated = false;
    let raidRoomId = "";
    let raidLastEventSeq = 0;
    let raidPlaybackQueue = [];
    let raidPlaybackActive = false;
    let raidPlaybackStep = null;
    let raidPlaybackTimer = 0;
    let raidPopupTimers = {};

    // Codenames Duet staged Bot guess replay state
    let cdHydrated = false;
    let cdRoomId = "";
    let cdLastSeq = 0;
    let cdPrevCards = null;
    let cdBotGuessQueue = [];
    let cdBotReplayActive = false;
    let cdBotReplayStep = null;
    let cdBotReplayCards = null;
    let cdBotReplayTimer = 0;

    function clearRaidFxClasses() {
      const ids = ["raidBossCard", "raidHumanCard", "raidBotCard"];
      ids.forEach((id) => {
        document.getElementById(id)?.classList.remove(
          "is-hit-shake",
          "is-shield-clang",
          "is-acting-pulse",
          "is-boss-attack",
          "is-synergy-burst",
          "is-heal-flash",
        );
      });
      ["raidBossPopup", "raidHumanPopup", "raidBotPopup"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) {
          el.hidden = true;
          el.classList.remove("is-pop");
        }
      });
      const banner = document.getElementById("raidBattleBanner");
      if (banner) banner.hidden = true;
    }

    function resetRaidPlayback() {
      window.clearTimeout(raidPlaybackTimer);
      Object.values(raidPopupTimers).forEach((t) => window.clearTimeout(t));
      raidPlaybackTimer = 0;
      raidPopupTimers = {};
      raidHydrated = false;
      raidRoomId = "";
      raidLastEventSeq = 0;
      raidPlaybackQueue = [];
      raidPlaybackActive = false;
      raidPlaybackStep = null;
      clearRaidFxClasses();
    }

    function resetCdReplay() {
      window.clearTimeout(cdBotReplayTimer);
      cdBotReplayTimer = 0;
      cdHydrated = false;
      cdRoomId = "";
      cdLastSeq = 0;
      cdPrevCards = null;
      cdBotGuessQueue = [];
      cdBotReplayActive = false;
      cdBotReplayStep = null;
      cdBotReplayCards = null;
    }

    function resetTransient() {
      lastHanabiKey = "";
      lastBombKey = "";
      lastRaidKey = "";
      lastMsKey = "";
      lastCdKey = "";
      lastTmKey = "";
      hanabiSelectedSlot = -1;
      prevHanabiFives = new Set();
      bombSelectedMod = 0;
      bombLocalFreq.clear();
      bombLocalSwitches.clear();
      bombClockAnchor = { remaining: 0, syncedAt: 0, active: false };
      raidAllyTarget = "human";
      msMode = "reveal";
      cdClueCount = 2;
      cdShowMyKey = false;
      resetRaidPlayback();
      resetCdReplay();
    }

    function canAct(room, game) {
      return Boolean(!busy && room && room.is_player && room.status === "active" && game && !game.finished);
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

    /* ======================================================================
       Game 20: 烟花协奏 (Hanabi 1v1)
       ====================================================================== */
    function renderHanabi() {
      const room = host.getRoom();
      if (!room || room.game_type !== "hanabi") return;
      const g = room.game;
      const bName = host.botName();
      const titleEl = document.getElementById("hanabiBotHandTitle");
      if (titleEl) titleEl.textContent = `${bName} 的手牌 · 你可见`;

      if (!g) {
        document.getElementById("hanabiScorePill").textContent = "等待开局";
        document.getElementById("hanabiTowers")?.replaceChildren();
        document.getElementById("hanabiBotHand")?.replaceChildren();
        document.getElementById("hanabiClueBar")?.replaceChildren();
        document.getElementById("hanabiHumanHand")?.replaceChildren();
        document.getElementById("hanabiDiscardPile")?.replaceChildren();
        document.getElementById("hanabiPlayBtn").disabled = true;
        document.getElementById("hanabiDiscardBtn").disabled = true;
        renderHistoryBox(document.getElementById("hanabiHistory"), [], bName, "点击右侧「点燃烟花协奏」开始协作");
        return;
      }

      // Celebrate any newly completed 5-height firework tower!
      const fw = g.fireworks || {};
      const nowFives = new Set(HANABI_SUITS.filter((s) => Number(fw[s.key] || 0) >= 5).map((s) => s.key));
      let newlyFive = false;
      nowFives.forEach((k) => { if (!prevHanabiFives.has(k)) newlyFive = true; });
      if (newlyFive && prevHanabiFives.size > 0 || (newlyFive && lastHanabiKey)) {
        host.SoundFX.win();
        host.celebrate?.("victory");
      }
      prevHanabiFives = nowFives;

      const humanHand = Array.isArray(g.human_hand) ? g.human_hand : [];
      if (hanabiSelectedSlot >= humanHand.length) hanabiSelectedSlot = -1;

      const renderKey = JSON.stringify({
        g,
        sel: hanabiSelectedSlot,
        busy,
        isPlayer: room.is_player,
        status: room.status,
        bName,
      });
      if (renderKey === lastHanabiKey) return;
      lastHanabiKey = renderKey;

      const score = Number(g.score ?? 0);
      const maxScore = Number(g.max_score ?? 25);
      const clues = Number(g.clues ?? 0);
      const maxClues = Number(g.max_clues ?? 8);
      const fuses = Number(g.fuses ?? 0);
      const maxFuses = Number(g.max_fuses ?? 3);

      document.getElementById("hanabiScorePill").textContent = `得分 ${score} / ${maxScore}`;
      document.getElementById("hanabiDeckPill").textContent = `牌库 ${g.deck_remaining ?? 0}`;
      const finalPill = document.getElementById("hanabiFinalPill");
      if (finalPill) {
        const left = Number(g.final_turns_left ?? 0);
        finalPill.hidden = !(left > 0 && !g.finished);
        finalPill.textContent = `终局剩余 ${left} 步`;
      }

      document.getElementById("hanabiClueText").textContent = `${clues} / ${maxClues}`;
      document.getElementById("hanabiFuseText").textContent = `${fuses} / ${maxFuses}`;

      const clueOrbs = document.getElementById("hanabiClueOrbs");
      clueOrbs.replaceChildren();
      for (let i = 0; i < maxClues; i += 1) {
        const orb = document.createElement("span");
        orb.className = `hanabi-orb${i < clues ? " is-lit" : ""}`;
        clueOrbs.appendChild(orb);
      }

      const fuseOrbs = document.getElementById("hanabiFuseOrbs");
      fuseOrbs.replaceChildren();
      for (let i = 0; i < maxFuses; i += 1) {
        const orb = document.createElement("span");
        orb.className = `hanabi-orb${i < fuses ? " is-lit" : ""}`;
        fuseOrbs.appendChild(orb);
      }

      // 5 Firework Towers
      const towersEl = document.getElementById("hanabiTowers");
      towersEl.replaceChildren();
      HANABI_SUITS.forEach((suit) => {
        const height = Number(fw[suit.key] || 0);
        const tower = document.createElement("div");
        tower.className = `hanabi-tower${height >= 5 ? " is-complete" : ""}`;
        tower.dataset.suit = suit.key;
        const head = document.createElement("div");
        head.className = "hanabi-tower-head";
        const nameSpan = document.createElement("span");
        nameSpan.textContent = suit.label;
        const valSpan = document.createElement("span");
        valSpan.textContent = height >= 5 ? "★5" : `${height}/5`;
        head.append(nameSpan, valSpan);

        const rungs = document.createElement("div");
        rungs.className = "hanabi-tower-rungs";
        for (let n = 1; n <= 5; n += 1) {
          const rung = document.createElement("span");
          rung.className = `hanabi-rung${n <= height ? " is-lit" : ""}`;
          rung.textContent = String(n);
          rungs.appendChild(rung);
        }
        tower.append(head, rungs);
        towersEl.appendChild(tower);
      });

      const activeTurn = canAct(room, g) && (g.turn === "human" || !g.turn);

      // Partner's visible hand (masked for spectators)
      const botHandEl = document.getElementById("hanabiBotHand");
      botHandEl.replaceChildren();
      const botHand = Array.isArray(g.bot_hand) ? g.bot_hand : [];
      const availableColors = new Set();
      const availableNums = new Set();
      if (!botHand.length) {
        const empty = document.createElement("span");
        empty.className = "v5-sub-meta";
        empty.textContent = room.is_player ? `${bName} 手牌已打空` : "观众席不展示双方未打出暗牌";
        botHandEl.appendChild(empty);
      } else {
        botHand.forEach((card, idx) => {
          const el = document.createElement("div");
          const suit = card?.color && HANABI_SUIT_MAP[card.color] ? HANABI_SUIT_MAP[card.color] : null;
          el.className = `hanabi-card${suit ? "" : " is-mystery"}`;
          if (suit) {
            el.dataset.suit = suit.key;
            availableColors.add(suit.key);
          }
          if (card?.number) availableNums.add(Number(card.number));

          const slot = document.createElement("span");
          slot.className = "hanabi-card-slot";
          slot.textContent = `#${idx + 1}`;

          const num = document.createElement("strong");
          num.className = "hanabi-card-num";
          num.textContent = card?.number ? String(card.number) : "?";

          const suitTag = document.createElement("span");
          suitTag.className = "hanabi-card-suit-tag";
          suitTag.textContent = suit ? suit.label : "未知";

          const known = document.createElement("span");
          known.className = "hanabi-card-known";
          const knownParts = [];
          if (card?.known_color && HANABI_SUIT_MAP[card.known_color]) knownParts.push(`已知${HANABI_SUIT_MAP[card.known_color].short}`);
          if (card?.known_number) knownParts.push(`已知${card.known_number}`);
          known.textContent = knownParts.join("·") || "未提示";

          el.append(slot, num, suitTag, known);
          botHandEl.appendChild(el);
        });
      }

      // 1-Click Clue Bar
      const clueBar = document.getElementById("hanabiClueBar");
      clueBar.replaceChildren();
      const canClue = activeTurn && clues > 0 && botHand.length > 0 && (availableColors.size > 0 || availableNums.size > 0);
      HANABI_SUITS.forEach((s) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "hanabi-clue-btn";
        btn.dataset.suit = s.key;
        btn.textContent = `提示${s.short}`;
        btn.disabled = !canClue || !availableColors.has(s.key);
        btn.addEventListener("click", () => {
          host.SoundFX.chime();
          sendAction("hanabi/action", { action: "give_clue", clue_type: "color", value: s.key });
        });
        clueBar.appendChild(btn);
      });
      for (let n = 1; n <= 5; n += 1) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "hanabi-clue-btn";
        btn.textContent = `提示 ${n}`;
        btn.disabled = !canClue || !availableNums.has(n);
        btn.addEventListener("click", () => {
          host.SoundFX.chime();
          sendAction("hanabi/action", { action: "give_clue", clue_type: "number", value: n });
        });
        clueBar.appendChild(btn);
      }

      // Human's Mystery Hand (STRICTLY displays ONLY received clue metadata while active)
      const humanHandEl = document.getElementById("hanabiHumanHand");
      humanHandEl.replaceChildren();
      humanHand.forEach((card, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        const unveiledSuit = g.finished && card?.color && HANABI_SUIT_MAP[card.color] ? HANABI_SUIT_MAP[card.color] : null;
        const knownSuit = card?.known_color && HANABI_SUIT_MAP[card.known_color] ? HANABI_SUIT_MAP[card.known_color] : null;
        const displaySuit = unveiledSuit || knownSuit;
        const displayNum = g.finished && card?.number ? card.number : (card?.known_number || null);

        btn.className = `hanabi-card is-mystery${hanabiSelectedSlot === idx ? " is-selected" : ""}`;
        if (displaySuit) btn.dataset.suit = displaySuit.key;
        btn.disabled = !activeTurn;

        const slot = document.createElement("span");
        slot.className = "hanabi-card-slot";
        slot.textContent = `手牌 #${idx + 1}`;

        const num = document.createElement("strong");
        num.className = "hanabi-card-num";
        num.textContent = displayNum ? String(displayNum) : "?";

        const suitTag = document.createElement("span");
        suitTag.className = "hanabi-card-suit-tag";
        suitTag.textContent = displaySuit ? displaySuit.label : "未知色";

        const hint = document.createElement("span");
        hint.className = "hanabi-card-known";
        const exC = Array.isArray(card?.excluded_colors) ? card.excluded_colors.length : 0;
        const exN = Array.isArray(card?.excluded_numbers) ? card.excluded_numbers.length : 0;
        if (g.finished && unveiledSuit) hint.textContent = "终局揭晓";
        else if (knownSuit || card?.known_number) hint.textContent = `${bName} 已提示`;
        else if (exC || exN) hint.textContent = `排除 ${exC + exN} 项`;
        else hint.textContent = "尚无线索";

        btn.append(slot, num, suitTag, hint);
        btn.addEventListener("click", () => {
          hanabiSelectedSlot = hanabiSelectedSlot === idx ? -1 : idx;
          host.SoundFX.chime();
          lastHanabiKey = "";
          renderHanabi();
        });
        humanHandEl.appendChild(btn);
      });

      const playBtn = document.getElementById("hanabiPlayBtn");
      const discardBtn = document.getElementById("hanabiDiscardBtn");
      const slotReady = activeTurn && hanabiSelectedSlot >= 0 && hanabiSelectedSlot < humanHand.length;
      playBtn.disabled = !slotReady;
      discardBtn.disabled = !slotReady || clues >= maxClues;
      document.getElementById("hanabiTurnNote").textContent = g.finished
        ? (g.coop_won ? "烟花盛典圆满落幕！" : "本局已结束，可申请再来一局")
        : slotReady
        ? `已选中手牌 #${hanabiSelectedSlot + 1} · 可盲打出牌或弃牌回币`
        : "点击选中一张手牌，或向搭档发送颜色/数字提示";

      // Discard pile
      const discardEl = document.getElementById("hanabiDiscardPile");
      discardEl.replaceChildren();
      const discards = Array.isArray(g.discard_pile) ? g.discard_pile : [];
      if (!discards.length) {
        const sp = document.createElement("span");
        sp.className = "v5-sub-meta";
        sp.textContent = "暂无弃牌";
        discardEl.appendChild(sp);
      } else {
        discards.forEach((d) => {
          const tag = document.createElement("span");
          const s = HANABI_SUIT_MAP[d?.color];
          tag.className = "hanabi-discard-tag";
          if (s) tag.dataset.suit = s.key;
          tag.textContent = `${s ? s.short : "?"}${d?.number || "?"}`;
          discardEl.appendChild(tag);
        });
      }

      renderHistoryBox(document.getElementById("hanabiHistory"), g.history, bName, "向搭档发出第一条线索吧");
    }

    /* ======================================================================
       Game 21: 双人拆弹专家 (Bomb Defusal 1v1)
       ====================================================================== */
    function updateBombTimerDom(secs) {
      const lcd = document.getElementById("bombTimerLcd");
      if (!lcd) return;
      lcd.textContent = formatMmSs(secs);
      lcd.classList.toggle("is-urgent", secs <= 60 && secs > 0);
      lcd.classList.toggle("is-warn", secs > 60 && secs <= 120);
    }

    function tickBombCountdown() {
      if (!bombClockAnchor.active) return;
      const elapsed = (performance.now() - bombClockAnchor.syncedAt) / 1000;
      const rem = Math.max(0, bombClockAnchor.remaining - elapsed);
      updateBombTimerDom(rem);
    }

    function renderBombDefusal() {
      const room = host.getRoom();
      if (!room || room.game_type !== "bomb_defusal") return;
      const g = room.game;
      const bName = host.botName();
      if (!g) {
        bombClockAnchor = { remaining: 0, syncedAt: 0, active: false };
        updateBombTimerDom(300);
        document.getElementById("bombModuleTabs")?.replaceChildren();
        document.getElementById("bombModuleBody")?.replaceChildren();
        document.getElementById("bombBriefBox").hidden = true;
        document.getElementById("bombBriefBtn").disabled = true;
        document.getElementById("bombBriefBtnText").textContent = `向 ${bName} 汇报此模块`;
        document.getElementById("bombActiveModTitle").textContent = "等待启动拆弹行动";
        renderHistoryBox(document.getElementById("bombHistory"), [], bName, "点击右侧「启动拆弹行动」开始协作");
        return;
      }

      const isActive = room.status === "active" && !g.finished;
      const serverRem = Number(g.remaining_seconds ?? g.time_limit_seconds ?? 300);
      if (Math.abs(serverRem - bombClockAnchor.remaining) >= 0.4 || bombClockAnchor.active !== isActive) {
        bombClockAnchor = { remaining: serverRem, syncedAt: performance.now(), active: isActive };
      }
      updateBombTimerDom(isActive ? Math.max(0, bombClockAnchor.remaining - (performance.now() - bombClockAnchor.syncedAt) / 1000) : serverRem);

      const modules = Array.isArray(g.modules) ? g.modules : [];
      if (bombSelectedMod >= modules.length) bombSelectedMod = 0;
      const curMod = modules[bombSelectedMod] || modules[0];

      // Initialize local controls for frequency / led_sequence if missing
      modules.forEach((m) => {
        if (m.kind === "frequency" && !bombLocalFreq.has(m.index)) {
          bombLocalFreq.set(m.index, Number(m.state?.current_index ?? 0));
        }
        if (m.kind === "led_sequence" && !bombLocalSwitches.has(m.index)) {
          const sw = Array.isArray(m.state?.switches) ? m.state.switches.map(Boolean) : [false, false, false, false];
          bombLocalSwitches.set(m.index, sw);
        }
      });

      const localStateSig = {
        sel: bombSelectedMod,
        freq: curMod ? bombLocalFreq.get(curMod.index) : 0,
        sw: curMod ? bombLocalSwitches.get(curMod.index) : null,
      };
      const renderKey = JSON.stringify({
        phase: g.phase,
        finished: g.finished,
        strikes: g.strikes,
        disarmed: g.disarmed_count,
        modules,
        last_brief: g.last_brief,
        history: g.history,
        localStateSig,
        busy,
        isPlayer: room.is_player,
        status: room.status,
        bName,
      });
      if (renderKey === lastBombKey) return;
      lastBombKey = renderKey;

      // Strike LEDs
      const strikesEl = document.getElementById("bombStrikes");
      strikesEl.replaceChildren();
      const strikes = Number(g.strikes ?? 0);
      const maxStrikes = Number(g.max_strikes ?? 3);
      for (let i = 0; i < maxStrikes; i += 1) {
        const led = document.createElement("span");
        led.className = `bomb-strike-led${i < strikes ? " is-lit" : ""}`;
        led.title = `失误灯 ${i + 1}`;
        strikesEl.appendChild(led);
      }

      document.getElementById("bombSerial").textContent = g.serial_number || "------";
      document.getElementById("bombBatteries").textContent = `${g.batteries ?? 0} 节`;
      document.getElementById("bombIndicator").textContent = g.indicator_code || "---";
      document.getElementById("bombProgressText").textContent = `${g.disarmed_count ?? 0} / ${g.total_modules ?? modules.length}`;

      // Module tabs
      const tabsEl = document.getElementById("bombModuleTabs");
      tabsEl.replaceChildren();
      modules.forEach((mod, idx) => {
        const tab = document.createElement("button");
        tab.type = "button";
        tab.role = "tab";
        tab.className = `bomb-mod-tab${idx === bombSelectedMod ? " is-active" : ""}${mod.disarmed ? " is-disarmed" : ""}`;
        tab.setAttribute("aria-selected", String(idx === bombSelectedMod));
        const led = document.createElement("span");
        led.className = "bomb-mod-led";
        const label = document.createElement("span");
        label.textContent = `${idx + 1}. ${mod.title || mod.kind}${mod.disarmed ? " ✓" : ""}`;
        tab.append(led, label);
        tab.addEventListener("click", () => {
          bombSelectedMod = idx;
          host.SoundFX.chime();
          lastBombKey = "";
          renderBombDefusal();
        });
        tabsEl.appendChild(tab);
      });

      const active = canAct(room, g);
      const briefBtn = document.getElementById("bombBriefBtn");
      document.getElementById("bombBriefBtnText").textContent = `向 ${bName} 汇报此模块`;
      briefBtn.disabled = !active || !curMod || Boolean(curMod.disarmed);

      const briefBox = document.getElementById("bombBriefBox");
      if (g.last_brief && g.last_brief.brief) {
        briefBox.hidden = false;
        document.getElementById("bombBriefSpeaker").textContent = `${bName} 手册核验 · ${g.last_brief.module_title || `模块 ${Number(g.last_brief.module_index ?? 0) + 1}`}`;
        document.getElementById("bombBriefText").textContent = g.last_brief.brief;
      } else {
        briefBox.hidden = true;
      }

      if (!curMod) return;
      document.getElementById("bombActiveModTag").textContent = `模块 ${bombSelectedMod + 1} / ${modules.length}`;
      document.getElementById("bombActiveModTitle").textContent = curMod.title || curMod.kind;

      const body = document.getElementById("bombModuleBody");
      body.replaceChildren();

      if (curMod.disarmed) {
        const done = document.createElement("div");
        done.className = "bomb-disarmed-banner";
        done.textContent = `✓ 「${curMod.title || "此模块"}」已安全解除！请切换至其他未拆除模块。`;
        body.appendChild(done);
      } else if (curMod.kind === "wires") {
        const list = document.createElement("div");
        list.className = "bomb-wires-list";
        const wires = Array.isArray(curMod.state?.wires) ? curMod.state.wires : [];
        wires.forEach((w) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `bomb-wire-btn${w.cut ? " is-cut" : ""}`;
          btn.disabled = !active || Boolean(w.cut);
          const idxSpan = document.createElement("span");
          idxSpan.textContent = `导线 ${Number(w.index) + 1} · ${w.label || w.color}`;
          const cable = document.createElement("span");
          cable.className = "bomb-wire-cable";
          cable.dataset.wireColor = w.color || "white";
          const actSpan = document.createElement("span");
          actSpan.className = "v5-sub-meta";
          actSpan.textContent = w.cut ? "已剪断" : "点击剪断";
          btn.append(idxSpan, cable, actSpan);
          btn.addEventListener("click", () => {
            host.SoundFX.capture();
            sendAction("bomb_defusal/action", {
              action: "act_module",
              module_index: curMod.index,
              payload: { wire_index: w.index },
            }, selectNextArmedBombModule);
          });
          list.appendChild(btn);
        });
        body.appendChild(list);
      } else if (curMod.kind === "keypad") {
        const pressedOrder = Array.isArray(curMod.state?.pressed_order) ? curMod.state.pressed_order : [];
        const hint = document.createElement("span");
        hint.className = "v5-sub-meta";
        hint.textContent = pressedOrder.length
          ? `已按顺序：${pressedOrder.join(" → ")}`
          : "请按手册指示顺序依次按下 4 枚符文键";
        const grid = document.createElement("div");
        grid.className = "bomb-keypad-grid";
        const keys = Array.isArray(curMod.state?.keys) ? curMod.state.keys : [];
        keys.forEach((k) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `bomb-key-btn${k.pressed ? " is-pressed" : ""}`;
          btn.disabled = !active || Boolean(k.pressed);
          const sym = document.createElement("strong");
          sym.textContent = k.symbol || "?";
          const nm = document.createElement("span");
          nm.textContent = k.pressed ? `${k.name || ""} ✓` : (k.name || `按键 ${Number(k.index) + 1}`);
          btn.append(sym, nm);
          btn.addEventListener("click", () => {
            host.SoundFX.chime();
            sendAction("bomb_defusal/action", {
              action: "act_module",
              module_index: curMod.index,
              payload: { key_index: k.index, symbol: k.symbol },
            }, selectNextArmedBombModule);
          });
          grid.appendChild(btn);
        });
        body.append(hint, grid);
      } else if (curMod.kind === "frequency") {
        const panel = document.createElement("div");
        panel.className = "bomb-freq-panel";
        const freqs = Array.isArray(curMod.state?.frequencies) ? curMod.state.frequencies : [3.505, 3.525, 3.550, 3.575, 3.600];
        const selIdx = Math.max(0, Math.min(freqs.length - 1, Number(bombLocalFreq.get(curMod.index) ?? 0)));
        const display = document.createElement("div");
        display.className = "bomb-freq-display";
        const cs = document.createElement("span");
        cs.textContent = `呼号：${curMod.state?.callsign || "ALPHA"}`;
        const hz = document.createElement("strong");
        hz.textContent = `${Number(freqs[selIdx]).toFixed(3)} MHz`;
        display.append(cs, hz);

        const chips = document.createElement("div");
        chips.className = "bomb-freq-chips";
        freqs.forEach((f, idx) => {
          const chip = document.createElement("button");
          chip.type = "button";
          chip.className = `bomb-freq-chip${idx === selIdx ? " is-active" : ""}`;
          chip.textContent = Number(f).toFixed(3);
          chip.disabled = !active;
          chip.addEventListener("click", () => {
            bombLocalFreq.set(curMod.index, idx);
            host.SoundFX.chime();
            lastBombKey = "";
            renderBombDefusal();
          });
          chips.appendChild(chip);
        });

        const lockBtn = document.createElement("button");
        lockBtn.type = "button";
        lockBtn.className = "primary-action";
        lockBtn.disabled = !active;
        lockBtn.textContent = `锁定频段 ${Number(freqs[selIdx]).toFixed(3)} MHz`;
        lockBtn.addEventListener("click", () => {
          host.SoundFX.wood();
          sendAction("bomb_defusal/action", {
            action: "act_module",
            module_index: curMod.index,
            payload: { freq_index: selIdx, frequency: freqs[selIdx] },
          }, selectNextArmedBombModule);
        });
        panel.append(display, chips, lockBtn);
        body.appendChild(panel);
      } else if (curMod.kind === "led_sequence") {
        const leds = Array.isArray(curMod.state?.leds) ? curMod.state.leds : [];
        const sw = bombLocalSwitches.get(curMod.index) || [false, false, false, false];
        const grid = document.createElement("div");
        grid.className = "bomb-led-grid";
        leds.forEach((led, idx) => {
          const card = document.createElement("div");
          card.className = "bomb-switch-card";
          const bulb = document.createElement("span");
          bulb.className = "bomb-led-bulb";
          bulb.dataset.ledColor = led.color || "emerald";
          const lbl = document.createElement("span");
          lbl.className = "v5-sub-meta";
          lbl.textContent = led.label || `灯 ${idx + 1}`;
          const tog = document.createElement("button");
          tog.type = "button";
          tog.className = `bomb-switch-toggle${sw[idx] ? " is-on" : ""}`;
          tog.disabled = !active;
          tog.textContent = sw[idx] ? "ON · 1" : "OFF · 0";
          tog.addEventListener("click", () => {
            const next = sw.slice();
            next[idx] = !next[idx];
            bombLocalSwitches.set(curMod.index, next);
            host.SoundFX.chime();
            lastBombKey = "";
            renderBombDefusal();
          });
          card.append(bulb, lbl, tog);
          grid.appendChild(card);
        });
        const submitBtn = document.createElement("button");
        submitBtn.type = "button";
        submitBtn.className = "primary-action";
        submitBtn.disabled = !active;
        submitBtn.textContent = "提交四位拨码组合";
        submitBtn.addEventListener("click", () => {
          host.SoundFX.wood();
          sendAction("bomb_defusal/action", {
            action: "act_module",
            module_index: curMod.index,
            payload: { switches: sw.slice(0, 4) },
          }, selectNextArmedBombModule);
        });
        body.append(grid, submitBtn);
      }

      renderHistoryBox(document.getElementById("bombHistory"), g.history, bName, "先点击「汇报此模块」让搭档查阅拆弹手册");
    }

    function selectNextArmedBombModule(data) {
      const mods = data?.room?.game?.modules;
      if (!Array.isArray(mods)) return;
      const cur = mods[bombSelectedMod];
      if (cur && cur.disarmed) {
        const nextIdx = mods.findIndex((m) => !m.disarmed);
        if (nextIdx >= 0) bombSelectedMod = nextIdx;
      }
    }

    /* ======================================================================
       Game 22: 双人秘境共斗 (Boss Raid 1v1 — Battle Choreography & Clear HUD)
       ====================================================================== */
    function showRaidPopup(elId, text, toneClass) {
      const el = document.getElementById(elId);
      if (!el || !text) return;
      el.hidden = false;
      el.textContent = text;
      el.className = `raid-float-popup ${toneClass}`;
      void el.offsetWidth;
      el.classList.add("is-pop");
      window.clearTimeout(raidPopupTimers[elId]);
      raidPopupTimers[elId] = window.setTimeout(() => {
        el.hidden = true;
        el.classList.remove("is-pop");
      }, 920);
    }

    function advanceRaidPlayback() {
      window.clearTimeout(raidPlaybackTimer);
      raidPlaybackTimer = 0;

      const bossCard = document.getElementById("raidBossCard");
      const humanCard = document.getElementById("raidHumanCard");
      const botCard = document.getElementById("raidBotCard");
      [bossCard, humanCard, botCard].forEach((c) => c?.classList.remove(
        "is-hit-shake", "is-shield-clang", "is-acting-pulse", "is-boss-attack", "is-synergy-burst", "is-heal-flash",
      ));

      if (!raidPlaybackQueue.length) {
        raidPlaybackActive = false;
        raidPlaybackStep = null;
        const banner = document.getElementById("raidBattleBanner");
        if (banner) banner.hidden = true;
        lastRaidKey = "";
        renderBossRaid(true);
        return;
      }

      const beat = raidPlaybackQueue.shift();
      raidPlaybackActive = true;
      raidPlaybackStep = beat;
      const isLite = Boolean(host.isLiteEffects?.());
      const step = String(beat.step || "");

      if (step === "human_card") {
        if (!isLite) humanCard?.classList.add("is-acting-pulse");
        const rawDmg = Number(beat.raw_damage || 0);
        const hpDmg = Number(beat.hp_damage || 0);
        const blkAbs = Number(beat.block_absorbed || 0);
        const blkGain = Number(beat.block_gain || 0);
        const heal = Number(beat.heal || 0);
        const bondDelta = Number(beat.bond_delta || 0);
        if (rawDmg > 0) {
          if (!isLite) bossCard?.classList.add(hpDmg > 0 ? "is-hit-shake" : "is-shield-clang");
          const dmgLabel = hpDmg > 0
            ? `-${hpDmg}${blkAbs > 0 ? ` (盾-${blkAbs})` : ""}${beat.vulnerable_bonus ? " 易伤!" : ""}`
            : `护盾 -${blkAbs}`;
          showRaidPopup("raidBossPopup", dmgLabel, hpDmg > 0 ? "is-damage" : "is-block");
          host.SoundFX.capture();
        } else if (blkGain > 0 || heal > 0) {
          const targetBoth = beat.card_kind === "heal_shield" || beat.target === "both";
          if (targetBoth) {
            if (!isLite) {
              humanCard?.classList.add(heal > 0 ? "is-heal-flash" : "is-shield-clang");
              botCard?.classList.add(heal > 0 ? "is-heal-flash" : "is-shield-clang");
            }
            const tag = `${heal > 0 ? `+${heal} HP ` : ""}${blkGain > 0 ? `+${blkGain} 盾` : ""}`.trim();
            showRaidPopup("raidHumanPopup", tag, heal > 0 ? "is-heal" : "is-block");
            showRaidPopup("raidBotPopup", tag, heal > 0 ? "is-heal" : "is-block");
          } else {
            const toBot = beat.target === "bot";
            if (!isLite) (toBot ? botCard : humanCard)?.classList.add(heal > 0 ? "is-heal-flash" : "is-shield-clang");
            showRaidPopup(toBot ? "raidBotPopup" : "raidHumanPopup", blkGain > 0 ? `+${blkGain} 盾` : `+${heal} HP`, blkGain > 0 ? "is-block" : "is-heal");
          }
          host.SoundFX.chime();
        } else if (bondDelta > 0) {
          showRaidPopup("raidHumanPopup", `羁绊 +${bondDelta}%`, "is-gold");
          host.SoundFX.chime();
        }
      } else if (step === "bot_ultimate") {
        if (!isLite) {
          bossCard?.classList.add("is-hit-shake", "is-synergy-burst");
          humanCard?.classList.add("is-synergy-burst");
          botCard?.classList.add("is-synergy-burst");
        }
        const rawDmg = Number(beat.raw_damage || 18);
        showRaidPopup("raidBossPopup", `★ -${rawDmg} 合击!`, "is-ultimate");
        showRaidPopup("raidHumanPopup", "+6 盾 · +3 HP", "is-heal");
        showRaidPopup("raidBotPopup", "+6 盾 · +3 HP", "is-heal");
        host.SoundFX.win();
        if (!isLite) host.celebrate?.("victory");
      } else if (step === "bot_skill") {
        if (!isLite) botCard?.classList.add("is-acting-pulse");
        const rawDmg = Number(beat.raw_damage || 0);
        const hBlk = Number(beat.human_block_gain || 0);
        const bBlk = Number(beat.bot_block_gain || 0);
        const hHeal = Number(beat.human_heal || 0);
        const bHeal = Number(beat.bot_heal || 0);
        if (rawDmg > 0) {
          if (!isLite) bossCard?.classList.add("is-hit-shake");
          showRaidPopup("raidBossPopup", `-${rawDmg}${beat.vulnerable_applied ? " 破甲!" : ""}`, "is-damage");
          host.SoundFX.capture();
        }
        if (hBlk > 0 || hHeal > 0) {
          if (!isLite) humanCard?.classList.add(hHeal > 0 ? "is-heal-flash" : "is-shield-clang");
          showRaidPopup("raidHumanPopup", `${hHeal > 0 ? `+${hHeal} HP ` : ""}${hBlk > 0 ? `+${hBlk} 盾` : ""}`.trim(), hHeal > 0 ? "is-heal" : "is-block");
          if (rawDmg <= 0) host.SoundFX.chime();
        }
        if (bBlk > 0 || bHeal > 0) {
          if (!isLite) botCard?.classList.add(bHeal > 0 ? "is-heal-flash" : "is-shield-clang");
          showRaidPopup("raidBotPopup", `${bHeal > 0 ? `+${bHeal} HP ` : ""}${bBlk > 0 ? `+${bBlk} 盾` : ""}`.trim(), bHeal > 0 ? "is-heal" : "is-block");
        }
      } else if (step === "boss_action") {
        if (!isLite) bossCard?.classList.add("is-boss-attack");
        const hDmg = Number(beat.human_hp_damage || 0);
        const hBlk = Number(beat.human_blocked || 0);
        const bDmg = Number(beat.bot_hp_damage || 0);
        const bBlk = Number(beat.bot_blocked || 0);
        const bossBlk = Number(beat.boss_block_gain || 0);
        if (hDmg > 0) {
          if (!isLite) humanCard?.classList.add("is-hit-shake");
          showRaidPopup("raidHumanPopup", `-${hDmg} HP${hBlk > 0 ? ` (挡${hBlk})` : ""}`, "is-damage");
        } else if (hBlk > 0) {
          if (!isLite) humanCard?.classList.add("is-shield-clang");
          showRaidPopup("raidHumanPopup", `完美格挡 ${hBlk}!`, "is-block");
        }
        if (bDmg > 0) {
          if (!isLite) botCard?.classList.add("is-hit-shake");
          showRaidPopup("raidBotPopup", `-${bDmg} HP${bBlk > 0 ? ` (挡${bBlk})` : ""}`, "is-damage");
        } else if (bBlk > 0) {
          if (!isLite) botCard?.classList.add("is-shield-clang");
          showRaidPopup("raidBotPopup", `完美格挡 ${bBlk}!`, "is-block");
        }
        if (bossBlk > 0) {
          if (!isLite) bossCard?.classList.add("is-shield-clang");
          showRaidPopup("raidBossPopup", `+${bossBlk} 护盾`, "is-block");
        }
        if (hDmg > 0 || bDmg > 0) host.SoundFX.capture();
        else host.SoundFX.wood();
      } else if (step === "stage_clear") {
        const healAmt = Number(beat.team_heal || 0);
        if (healAmt > 0) {
          showRaidPopup("raidHumanPopup", `阶段突破 +${healAmt} HP`, "is-heal");
          showRaidPopup("raidBotPopup", `阶段突破 +${healAmt} HP`, "is-heal");
        }
        host.SoundFX.win();
        if (!isLite) host.celebrate?.("victory");
      }

      lastRaidKey = "";
      renderBossRaid(true);

      const dur = isLite
        ? (step === "turn_reset" ? 120 : 320)
        : (step === "bot_ultimate"
          ? 1050
          : step === "stage_clear"
          ? 980
          : step === "boss_action"
          ? 860
          : step === "bot_skill"
          ? 780
          : step === "turn_reset"
          ? 240
          : 520);
      raidPlaybackTimer = window.setTimeout(advanceRaidPlayback, dur);
    }

    function enqueueRaidBeatsFromGame(room, g) {
      if (!room || !g) return;
      const curSeq = Number(g.event_seq || 0);
      if (raidRoomId !== room.room_id || curSeq < raidLastEventSeq) {
        resetRaidPlayback();
        raidRoomId = room.room_id;
      }
      if (!raidHydrated) {
        raidHydrated = true;
        raidLastEventSeq = curSeq;
        return;
      }
      if (curSeq <= raidLastEventSeq) return;
      raidLastEventSeq = curSeq;

      const beats = Array.isArray(g.last_turn_events) ? g.last_turn_events : [];
      if (!beats.length) return;
      const isLite = Boolean(host.isLiteEffects?.());
      // In Lite Mode, only stage multi-beat Bot/Boss turns (single human card applies immediately)
      if (isLite && beats.length === 1 && beats[0].step === "human_card") {
        return;
      }
      beats.forEach((b) => raidPlaybackQueue.push(b));
      if (!raidPlaybackActive) {
        advanceRaidPlayback();
      }
    }

    function renderBossRaid(fromPlayback = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "boss_raid") return;
      const g = room.game;
      const bName = host.botName();
      if (!g) {
        document.getElementById("raidHand")?.replaceChildren();
        document.getElementById("raidEndTurnBtn").disabled = true;
        document.getElementById("raidEndTurnText").textContent = `结束回合 · ${bName} 接力`;
        document.getElementById("raidBotName").textContent = `${bName}（策应）`;
        renderHistoryBox(document.getElementById("raidHistory"), [], bName, "点击右侧「踏入三层秘境」开始共斗");
        return;
      }

      if (!fromPlayback) {
        enqueueRaidBeatsFromGame(room, g);
      }

      const renderKey = JSON.stringify({
        g,
        target: raidAllyTarget,
        busy,
        isPlayer: room.is_player,
        status: room.status,
        bName,
        pb: raidPlaybackActive ? `${raidPlaybackStep?.seq || 0}:${raidPlaybackStep?.beat_index ?? 0}` : "",
      });
      if (renderKey === lastRaidKey) return;
      lastRaidKey = renderKey;

      const beatState = (raidPlaybackActive && raidPlaybackStep?.state_after) ? raidPlaybackStep.state_after : null;
      const stage = Number(beatState?.stage ?? g.stage ?? 1);
      const totalStages = Number(g.total_stages ?? 3);
      const isFinView = Boolean(beatState ? beatState.finished : g.finished);
      const isWonView = Boolean(beatState ? beatState.coop_won : g.coop_won);

      const stepper = document.getElementById("raidStageStepper");
      stepper.replaceChildren();
      for (let i = 1; i <= totalStages; i += 1) {
        const pill = document.createElement("span");
        const cleared = isFinView && isWonView ? true : i < stage;
        const current = !cleared && i === stage;
        pill.className = `raid-step-pill${cleared ? " is-cleared" : current ? " is-current" : ""}`;
        pill.textContent = RAID_STAGE_NAMES[i - 1] || `第 ${i} 层`;
        stepper.appendChild(pill);
      }

      // Choreography Battle Banner
      const battleBanner = document.getElementById("raidBattleBanner");
      const battleBannerText = document.getElementById("raidBattleBannerText");
      if (battleBanner && battleBannerText) {
        if (raidPlaybackActive && raidPlaybackStep) {
          const st = String(raidPlaybackStep.step || "");
          const tone = st === "bot_ultimate"
            ? "is-ultimate"
            : st === "boss_action"
            ? "is-boss"
            : st === "stage_clear"
            ? "is-stage"
            : st === "bot_skill"
            ? "is-bot"
            : "is-human";
          battleBanner.hidden = false;
          battleBanner.className = `raid-battle-banner ${tone}`;
          battleBannerText.textContent = String(raidPlaybackStep.summary || raidPlaybackStep.skill || "战斗结算中…").replace(/\bBot\b/g, bName);
        } else {
          battleBanner.hidden = true;
        }
      }

      const boss = g.boss || {};
      const bossName = beatState?.boss_name || boss.name || "秘境巨兽";
      const bossHp = Math.max(0, Number(beatState?.boss_hp ?? boss.hp ?? 0));
      const bossMax = Math.max(1, Number(beatState?.boss_max_hp ?? boss.max_hp ?? 36));
      const vulnVal = Number(beatState?.boss_vulnerable ?? boss.vulnerable ?? 0);
      const bBlk = Number(beatState?.boss_block ?? boss.block ?? 0);

      document.getElementById("raidBossName").textContent = bossName;
      document.getElementById("raidBossHpText").textContent = `HP ${bossHp} / ${bossMax}`;
      const bossBar = document.getElementById("raidBossHpBar");
      bossBar.max = bossMax;
      bossBar.value = bossHp;

      const bossVuln = document.getElementById("raidBossVuln");
      bossVuln.hidden = vulnVal <= 0;
      bossVuln.textContent = `易伤 ${vulnVal} 回合 (+50% 伤)`;

      const bossBlock = document.getElementById("raidBossBlock");
      bossBlock.hidden = bBlk <= 0;
      bossBlock.textContent = `护盾 ${bBlk}`;

      const intent = boss.intent || {};
      const intentDetail = g.intent_detail || null;
      const targetStr = intent.target === "human" ? "瞄准你" : intent.target === "bot" ? `瞄准 ${bName}` : intent.target === "both" ? "横扫双人" : "";
      const intentVal = Number(intent.value || 0);
      document.getElementById("raidBossIntentText").textContent = intent.label
        ? `${intent.label}${targetStr ? ` · ${targetStr}` : ""}${intentVal > 0 && !String(intent.label).includes(String(intentVal)) ? ` (${intentVal})` : ""}`
        : "蓄势待发";

      const intentDetailEl = document.getElementById("raidBossIntentDetail");
      if (intentDetailEl) {
        if (!isFinView && intentDetail?.desc) {
          intentDetailEl.hidden = false;
          intentDetailEl.textContent = String(intentDetail.desc).replace(/搭档/g, bName);
        } else {
          intentDetailEl.hidden = true;
        }
      }

      // Human & Bot status (respects beatState during choreography so shields don't vanish early!)
      const human = g.human || {};
      const hHp = Math.max(0, Number(beatState?.human_hp ?? human.hp ?? 30));
      const hMax = Math.max(1, Number(beatState?.human_max_hp ?? human.max_hp ?? 30));
      const hBlock = Number(beatState?.human_block ?? human.block ?? 0);
      const energy = Number(beatState?.human_energy ?? human.energy ?? 0);
      const maxEnergy = Number(human.max_energy ?? 3);

      document.getElementById("raidHumanHpText").textContent = `HP ${hHp} / ${hMax}`;
      const hBar = document.getElementById("raidHumanHpBar");
      hBar.max = hMax;
      hBar.value = hHp;
      const hBlockEl = document.getElementById("raidHumanBlock");
      hBlockEl.hidden = hBlock <= 0;
      hBlockEl.textContent = `护盾 ${hBlock}`;

      const hThreat = document.getElementById("raidHumanThreat");
      if (hThreat) {
        const hInc = Number(intentDetail?.human_incoming || 0);
        const hUnb = Math.max(0, hInc - hBlock);
        if (!isFinView && hInc > 0) {
          hThreat.hidden = false;
          hThreat.className = `v7-chip-pill ${hUnb === 0 ? "is-jade" : "is-urgent"}`;
          hThreat.textContent = hUnb === 0 ? "已满防" : `预伤 -${hUnb}`;
        } else {
          hThreat.hidden = true;
        }
      }

      const energyLabel = document.getElementById("raidEnergyLabel");
      if (energyLabel) energyLabel.textContent = `能量 ${energy}/${maxEnergy}`;
      const crystals = document.getElementById("raidEnergyCrystals");
      crystals.replaceChildren();
      for (let i = 0; i < maxEnergy; i += 1) {
        const c = document.createElement("span");
        c.className = `raid-crystal${i < energy ? " is-lit" : ""}`;
        crystals.appendChild(c);
      }

      const bot = g.bot || {};
      const btHp = Math.max(0, Number(beatState?.bot_hp ?? bot.hp ?? 30));
      const btMax = Math.max(1, Number(beatState?.bot_max_hp ?? bot.max_hp ?? 30));
      const btBlock = Number(beatState?.bot_block ?? bot.block ?? 0);
      document.getElementById("raidBotName").textContent = `${bName}（策应）`;
      document.getElementById("raidTargetBotBtn").textContent = bName;
      document.getElementById("raidBotHpText").textContent = `HP ${btHp} / ${btMax}`;
      const btBar = document.getElementById("raidBotHpBar");
      btBar.max = btMax;
      btBar.value = btHp;
      const btBlockEl = document.getElementById("raidBotBlock");
      btBlockEl.hidden = btBlock <= 0;
      btBlockEl.textContent = `护盾 ${btBlock}`;

      const bThreat = document.getElementById("raidBotThreat");
      if (bThreat) {
        const bInc = Number(intentDetail?.bot_incoming || 0);
        const bUnb = Math.max(0, bInc - btBlock);
        if (!isFinView && bInc > 0) {
          bThreat.hidden = false;
          bThreat.className = `v7-chip-pill ${bUnb === 0 ? "is-jade" : "is-urgent"}`;
          bThreat.textContent = bUnb === 0 ? "已满防" : `预伤 -${bUnb}`;
        } else {
          bThreat.hidden = true;
        }
      }

      const bondMax = Math.max(1, Number(g.bond_max ?? 100));
      const bond = Math.max(0, Math.min(bondMax, Number(beatState?.bond_gauge ?? g.bond_gauge ?? 0)));
      const synergyReady = bond >= bondMax;
      document.getElementById("raidBondText").textContent = `${bond}%`;
      const bondBar = document.getElementById("raidBondBar");
      bondBar.max = bondMax;
      bondBar.value = bond;
      document.getElementById("raidBondWrap").classList.toggle("is-ready", synergyReady);
      document.getElementById("raidBondHint").textContent = synergyReady
        ? `★ 羁绊满溢！点击结束回合时将与 ${bName} 协同发动「双人羁绊合击」！`
        : `出牌与协防累积羁绊，满 ${bondMax}% 时与 ${bName} 发动双人合击！`;

      const botPreview = g.bot_preview || null;
      const botPlanEl = document.getElementById("raidBotPlan");
      if (botPlanEl) {
        botPlanEl.classList.toggle("is-ultimate", Boolean(botPreview?.bond_ready || synergyReady));
        if (botPreview?.skill && !isFinView) {
          botPlanEl.textContent = `接力预告：${botPreview.skill}`;
          botPlanEl.title = String(botPreview.desc || "").replace(/搭档/g, bName);
        } else {
          botPlanEl.textContent = synergyReady ? "★ 合击蓄力就绪！" : "随时准备接力协防";
          botPlanEl.title = "";
        }
      }

      // Dynamic Tactical Guide Strip
      const guideEl = document.getElementById("raidGuideText");
      if (guideEl) {
        if (isFinView) {
          guideEl.textContent = isWonView
            ? `恭喜与 ${bName} 携手击破三层秘境首领！可生成战报卡或开启新一局。`
            : "秘境探险暂告段落，可复盘战术并随时重新挑战！";
        } else if (raidPlaybackActive) {
          guideEl.textContent = "回合战斗演播中… 请观看双人协同与首领交锋！";
        } else if (synergyReady) {
          guideEl.textContent = `★ 羁绊已满！用完能量后点击「结束回合」，${bName} 将立刻施放「双人羁绊合击」重创首领并护愈全队！`;
        } else if (energy <= 0) {
          guideEl.textContent = `本回合能量已用完 → 点击下方「结束回合」，${bName} 将接力施放「${botPreview?.skill || "协防技能"}」！`;
        } else if (intentDetail && (intentDetail.human_unblocked > 0 || intentDetail.bot_unblocked > 0)) {
          const warnParts = [];
          if (intentDetail.human_unblocked > 0) warnParts.push(`你预计损血 ${intentDetail.human_unblocked}`);
          if (intentDetail.bot_unblocked > 0) warnParts.push(`${bName} 预计损血 ${intentDetail.bot_unblocked}`);
          guideEl.textContent = `战术提示：${warnParts.join("，")}；${bName} 接力计划为「${botPreview?.skill || "协防"}」（${String(botPreview?.desc || "").replace(/搭档/g, bName)}）`;
        } else {
          guideEl.textContent = `已防稳首领攻势！可全力输出或叠易伤 · ${bName} 接力预告：「${botPreview?.skill || "协同星击"}」`;
        }
      }

      // Target toggle buttons
      document.querySelectorAll("[data-raid-target]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.raidTarget === raidAllyTarget);
      });

      // Hand cards (locked during playback)
      const active = canAct(room, g) && !raidPlaybackActive;
      const handEl = document.getElementById("raidHand");
      handEl.replaceChildren();
      const hand = Array.isArray(g.hand) ? g.hand : [];
      if (!hand.length) {
        const empty = document.createElement("span");
        empty.className = "v5-sub-meta";
        empty.textContent = g.finished ? "秘境战斗已结算" : "本回合手牌已出完，请点击下方结束回合";
        handEl.appendChild(empty);
      } else {
        hand.forEach((card, idx) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "raid-skill-card";
          btn.dataset.kind = card.kind || "attack";
          const cost = Number(card.cost ?? 1);
          btn.disabled = !active || energy < cost;

          const top = document.createElement("div");
          top.className = "raid-card-top";
          const costEl = document.createElement("span");
          costEl.className = "raid-cost-gem";
          costEl.textContent = String(cost);
          const kindEl = document.createElement("span");
          kindEl.className = "raid-card-kind";
          kindEl.textContent = RAID_KIND_LABELS[card.kind] || card.kind || "技能";
          top.append(costEl, kindEl);

          const name = document.createElement("strong");
          name.textContent = card.name || "战术牌";
          const desc = document.createElement("p");
          desc.textContent = card.desc || "";

          const tMode = String(card.target_mode || "");
          const isAllyCard = tMode === "ally" || (!tMode && ["block", "shield", "heal"].includes(card.kind));
          const isTeamCard = tMode === "none" || ["charge", "heal_shield"].includes(card.kind);
          const targetBadge = document.createElement("span");
          targetBadge.className = `raid-card-target${isAllyCard ? " is-ally" : isTeamCard ? " is-team" : " is-boss"}`;
          targetBadge.textContent = isAllyCard
            ? `目标：${raidAllyTarget === "bot" ? bName : "自己"}`
            : isTeamCard
            ? "目标：全队"
            : "目标：首领";

          btn.append(top, name, desc, targetBadge);
          btn.addEventListener("click", () => {
            if (raidPlaybackActive) return;
            host.SoundFX.wood();
            const target = tMode === "boss"
              ? "boss"
              : tMode === "none"
              ? ""
              : isAllyCard
              ? raidAllyTarget
              : "boss";
            sendAction("boss_raid/action", {
              action: "play_card",
              card_index: card.index !== undefined ? card.index : idx,
              target,
            });
          });
          handEl.appendChild(btn);
        });
      }

      document.getElementById("raidDeckMeta").textContent = `回合 ${g.turn_number ?? 1} · 牌堆 ${g.deck_remaining ?? 0} · 弃牌 ${g.discard_count ?? 0}`;
      document.getElementById("raidEndTurnText").textContent = raidPlaybackActive
        ? "回合演播中…"
        : synergyReady
        ? `★ 结束回合 · 发动羁绊合击！`
        : `结束回合 · ${bName} 接力`;
      document.getElementById("raidEndTurnBtn").disabled = !active;

      host.icons();
      const rawRaidHist = Array.isArray(g.history) ? g.history : [];
      const visibleRaidHist = (raidPlaybackActive && raidPlaybackStep)
        ? rawRaidHist.filter((ev) => Number(ev?.seq || 0) < Number(raidPlaybackStep.seq || 0))
        : rawRaidHist;
      renderHistoryBox(document.getElementById("raidHistory"), visibleRaidHist, bName, `打出战术牌，再交由 ${bName} 协同接力`);
    }

    /* ======================================================================
       Game 23: 双人协力扫雷 (Co-op Minesweeper 1v1 — Dual-Role Sonar & Resonance)
       ====================================================================== */
    function renderCoopMinesweeper() {
      const room = host.getRoom();
      if (!room || room.game_type !== "coop_minesweeper") return;
      const g = room.game;
      const bName = host.botName();
      if (!g) {
        document.getElementById("msGrid")?.replaceChildren();
        document.getElementById("msAssistBanner").hidden = true;
        const jNote = document.getElementById("msJammedNote");
        if (jNote) jNote.hidden = true;
        document.getElementById("msAssistBtn").disabled = true;
        document.getElementById("msAutoAssistBtn").disabled = true;
        document.getElementById("msAssistBtnText").textContent = `请 ${bName} 协防`;
        const botRoleEl = document.getElementById("msBotRoleName");
        if (botRoleEl) botRoleEl.textContent = `${bName} · 声呐侦察员`;
        renderHistoryBox(document.getElementById("msHistory"), [], bName, "点击右侧「开始协力排雷」进入雷区");
        return;
      }

      const sonarCharges = Number(g.sonar_charges ?? 0);
      const maxSonar = Number(g.max_sonar_charges ?? 4);
      if (msMode === "sonar" && sonarCharges <= 0) {
        msMode = "reveal";
      }

      const renderKey = JSON.stringify({
        g,
        msMode,
        busy,
        isPlayer: room.is_player,
        status: room.status,
        bName,
      });
      if (renderKey === lastMsKey) return;
      lastMsKey = renderKey;

      const shields = Number(g.shields ?? 0);
      const maxShields = Number(g.max_shields ?? 3);
      const shieldsEl = document.getElementById("msShields");
      shieldsEl.replaceChildren();
      for (let i = 0; i < maxShields; i += 1) {
        const wrap = document.createElement("span");
        wrap.className = `ms-shield-icon${i >= shields ? " is-lost" : ""}`;
        const ico = document.createElement("i");
        ico.setAttribute("data-lucide", "shield");
        wrap.appendChild(ico);
        shieldsEl.appendChild(wrap);
      }

      const sonarPill = document.getElementById("msSonarPill");
      if (sonarPill) {
        sonarPill.textContent = `声呐 ${sonarCharges}/${maxSonar}`;
        sonarPill.className = `v7-chip-pill ${sonarCharges > 0 ? "is-info" : ""}`;
      }

      const minesLeft = Math.max(0, Number(g.total_mines ?? 10) - Number(g.flags_placed ?? 0));
      document.getElementById("msMinesPill").textContent = `剩余雷 ${minesLeft}`;

      const botRoleEl = document.getElementById("msBotRoleName");
      if (botRoleEl) botRoleEl.textContent = `${bName} · 声呐侦察员`;
      const hMovesEl = document.getElementById("msHumanMovesText");
      if (hMovesEl) hMovesEl.textContent = `翻开/标旗 · ${Number(g.human_moves ?? 0)} 步`;
      const bMovesEl = document.getElementById("msBotMovesText");
      if (bMovesEl) bMovesEl.textContent = `声呐破译与自动协防 · ${Number(g.bot_moves ?? 0)} 步`;

      const safeRev = Number(g.safe_revealed ?? 0);
      const safeTot = Math.max(1, Number(g.safe_total ?? 71));
      document.getElementById("msSafeText").textContent = `${safeRev} / ${safeTot}`;
      const bar = document.getElementById("msSafeBar");
      bar.max = safeTot;
      bar.value = safeRev;

      const resonance = Number(g.resonance ?? 0);
      const maxResonance = Math.max(1, Number(g.max_resonance ?? 100));
      const resText = document.getElementById("msResonanceText");
      const resBar = document.getElementById("msResonanceBar");
      if (resText) resText.textContent = `${resonance} / ${maxResonance}`;
      if (resBar) {
        resBar.max = maxResonance;
        resBar.value = resonance;
      }

      const active = canAct(room, g);
      document.getElementById("msModeReveal").classList.toggle("is-active", msMode === "reveal");
      document.getElementById("msModeFlag").classList.toggle("is-active", msMode === "flag");
      const sonarBtn = document.getElementById("msModeSonar");
      const sonarLbl = document.getElementById("msModeSonarLabel");
      if (sonarBtn) {
        sonarBtn.classList.toggle("is-active", msMode === "sonar");
        sonarBtn.disabled = !active || sonarCharges <= 0;
      }
      if (sonarLbl) sonarLbl.textContent = `声呐扫描 (${sonarCharges})`;

      document.getElementById("msAssistBtnText").textContent = `请 ${bName} 协防`;
      document.getElementById("msAssistBtn").disabled = !active;

      const autoBtn = document.getElementById("msAutoAssistBtn");
      const autoOn = Boolean(g.auto_assist);
      autoBtn.disabled = !active;
      autoBtn.setAttribute("aria-pressed", String(autoOn));
      const autoSpan = autoBtn.querySelector("span");
      if (autoSpan) autoSpan.textContent = `自动协防：${autoOn ? "开" : "关"}`;

      const jammedExposed = Number(g.jammed_exposed ?? 0);
      const jammedRemaining = Number(g.jammed_remaining ?? 0);
      const jammedNote = document.getElementById("msJammedNote");
      const jammedText = document.getElementById("msJammedNoteText");
      if (jammedNote && jammedText) {
        if (!g.finished && (jammedExposed > 0 || jammedRemaining > 0)) {
          jammedNote.hidden = false;
          jammedNote.classList.toggle("is-urgent", jammedExposed > 0);
          jammedText.textContent = jammedExposed > 0
            ? `发现 ${jammedExposed} 格加密干扰数字（?）！切换到「声呐扫描」点选其 3×3 区域，由 ${bName} 破译并测算雷数！`
            : `雷区潜伏着 ${jammedRemaining} 格信号干扰格，揭开后可用「声呐扫描」由 ${bName} 破译。`;
        } else {
          jammedNote.hidden = true;
        }
      }

      const assistBanner = document.getElementById("msAssistBanner");
      if (g.last_assist && g.last_assist.reason) {
        assistBanner.hidden = false;
        document.getElementById("msAssistText").textContent = String(g.last_assist.reason).replace(/\bBot\b/g, bName);
      } else {
        assistBanner.hidden = true;
      }

      // Precompute 3x3 sonar scan overlay & recent Bot partner steps
      const sonarScans = Array.isArray(g.sonar_scans) ? g.sonar_scans : [];
      const sonarCenters = new Map();
      const sonarZones = new Set();
      sonarScans.forEach((sc) => {
        const sr = Number(sc.row);
        const scCol = Number(sc.col);
        if (Number.isNaN(sr) || Number.isNaN(scCol)) return;
        sonarCenters.set(`${sr},${scCol}`, sc);
        for (let dr = -1; dr <= 1; dr += 1) {
          for (let dc = -1; dc <= 1; dc += 1) {
            sonarZones.add(`${sr + dr},${scCol + dc}`);
          }
        }
      });

      const recentBotCoords = new Set();
      if (Array.isArray(g.last_bot_steps)) {
        g.last_bot_steps.forEach((st) => {
          if (st?.row !== undefined && st?.col !== undefined) {
            recentBotCoords.add(`${st.row},${st.col}`);
          }
        });
      }

      const grid = document.getElementById("msGrid");
      const cols = Number(g.cols ?? 9);
      grid.dataset.cols = cols >= 10 ? "10" : "9";
      grid.classList.toggle("is-sonar-mode", msMode === "sonar" && active);
      grid.replaceChildren();

      const cells = Array.isArray(g.cells) ? g.cells : [];
      const assistR = g.last_assist?.row;
      const assistC = g.last_assist?.col;
      const revealedMines = new Set(
        g.finished && Array.isArray(g.mines) ? g.mines.map(([mr, mc]) => `${mr},${mc}`) : [],
      );

      cells.forEach((rowArr, r) => {
        if (!Array.isArray(rowArr)) return;
        rowArr.forEach((cell, c) => {
          const coordKey = `${r},${c}`;
          const btn = document.createElement("button");
          btn.type = "button";
          const st = cell?.state || "hidden";
          const isJammed = Boolean(st === "revealed" && cell?.jammed && !cell?.decoded);
          const isDecoded = Boolean(cell?.decoded);
          const adj = cell?.adjacent === null || cell?.adjacent === undefined ? 0 : Number(cell.adjacent);
          const isPostMine = revealedMines.has(coordKey) && st === "hidden";
          const centerScan = sonarCenters.get(coordKey) || null;
          const inSonarZone = Boolean(cell?.scanned || sonarZones.has(coordKey));

          const classes = ["ms-cell"];
          if (st === "revealed") {
            classes.push("is-revealed");
            if (isJammed) classes.push("is-jammed");
            else if (adj > 0) classes.push(`n-${Math.min(8, adj)}`);
            if (isDecoded) classes.push("is-decoded");
          } else if (st === "flagged") {
            classes.push("is-flagged");
            if (cell?.by === "bot") classes.push("is-bot-flag");
          } else if (st === "defused" || isPostMine) {
            classes.push("is-defused");
          }
          if (cell?.by === "bot") classes.push("is-bot-marked");
          if (recentBotCoords.has(coordKey)) classes.push("is-bot-step");
          if (assistR === r && assistC === c) classes.push("is-assist-ring");
          if (inSonarZone) classes.push("is-sonar-zone");
          if (centerScan) classes.push("is-sonar-center");

          btn.className = classes.join(" ");
          btn.setAttribute(
            "aria-label",
            isJammed
              ? `第 ${r + 1} 行第 ${c + 1} 列，加密干扰格，需声呐扫描破译`
              : `第 ${r + 1} 行第 ${c + 1} 列`,
          );

          const isSonarMode = msMode === "sonar" && sonarCharges > 0;
          if (st === "revealed") {
            btn.textContent = isJammed ? "?" : (adj > 0 ? String(adj) : "");
            btn.disabled = !active || (!isSonarMode && (isJammed || adj <= 0));
          } else if (st === "flagged") {
            btn.textContent = "⚑";
            btn.disabled = !active;
          } else if (st === "defused" || isPostMine) {
            btn.textContent = "✦";
            btn.disabled = !active || !isSonarMode;
          } else {
            btn.textContent = "";
            btn.disabled = !active;
          }

          if (centerScan) {
            const scTag = document.createElement("span");
            scTag.className = "ms-sonar-badge";
            scTag.textContent = `${centerScan.mines_in_3x3}雷`;
            scTag.title = `3×3 声呐探测：共 ${centerScan.mines_in_3x3} 颗雷`;
            btn.appendChild(scTag);
          }

          btn.addEventListener("click", () => {
            if (!active) return;
            if (isSonarMode) {
              host.SoundFX.chime();
              sendAction("coop_minesweeper/action", { action: "sonar_scan", row: r, col: c });
              return;
            }
            if (st === "revealed" && !isJammed && adj > 0) {
              host.SoundFX.chime();
              sendAction("coop_minesweeper/action", { action: "chord", row: r, col: c });
            } else if (st === "flagged") {
              host.SoundFX.chime();
              sendAction("coop_minesweeper/action", { action: "toggle_flag", row: r, col: c });
            } else if (st === "hidden") {
              host.SoundFX.wood();
              sendAction("coop_minesweeper/action", {
                action: msMode === "flag" ? "toggle_flag" : "reveal",
                row: r,
                col: c,
              });
            }
          });
          btn.addEventListener("contextmenu", (event) => {
            event.preventDefault();
            if (!active || (st !== "hidden" && st !== "flagged")) return;
            host.SoundFX.chime();
            sendAction("coop_minesweeper/action", { action: "toggle_flag", row: r, col: c });
          });

          grid.appendChild(btn);
        });
      });

      host.icons();
      renderHistoryBox(document.getElementById("msHistory"), g.history, bName, "首步必安全！点击任意格子开始勘探");
    }

    /* ======================================================================
       Game 24: 双人代号 (Codenames Duet 1v1 — Dual Keycard + Staged Bot Guesses)
       ====================================================================== */
    function cloneCdCards(cards) {
      return Array.isArray(cards) ? cards.map((c) => ({ ...c })) : [];
    }

    function advanceCdBotReplay() {
      window.clearTimeout(cdBotReplayTimer);
      cdBotReplayTimer = 0;

      if (!cdBotGuessQueue.length) {
        cdBotReplayActive = false;
        cdBotReplayStep = null;
        cdBotReplayCards = null;
        const liveG = host.getRoom()?.game;
        if (liveG) cdPrevCards = cloneCdCards(liveG.cards);
        lastCdKey = "";
        renderCodenamesDuet(true);
        return;
      }

      const ev = cdBotGuessQueue.shift();
      cdBotReplayActive = true;
      cdBotReplayStep = ev;

      if (cdBotReplayCards && ev.index !== undefined) {
        const card = cdBotReplayCards.find((c) => Number(c.index) === Number(ev.index));
        if (card) {
          if (ev.role === "agent" || ev.role === "assassin") {
            card.revealed = true;
            card.revealed_by = "bot";
            card.role = ev.role;
          } else if (ev.role === "bystander") {
            card.missed_by_bot = true;
          }
        }
      }

      if (ev.role === "agent") host.SoundFX.win();
      else if (ev.role === "assassin") host.SoundFX.capture();
      else host.SoundFX.flip();

      lastCdKey = "";
      renderCodenamesDuet(true);

      const delay = host.isLiteEffects?.() ? 340 : 760;
      cdBotReplayTimer = window.setTimeout(advanceCdBotReplay, delay);
    }

    function enqueueCdBotGuessesFromGame(room, g) {
      if (!room || !g) return;
      const curSeq = Number(g.event_seq || 0);
      if (cdRoomId !== room.room_id || curSeq < cdLastSeq) {
        resetCdReplay();
        cdRoomId = room.room_id;
      }
      if (!cdHydrated) {
        cdHydrated = true;
        cdLastSeq = curSeq;
        cdPrevCards = cloneCdCards(g.cards);
        return;
      }
      if (curSeq <= cdLastSeq) {
        if (!cdBotReplayActive) cdPrevCards = cloneCdCards(g.cards);
        return;
      }
      const prevSeq = cdLastSeq;
      cdLastSeq = curSeq;

      const hist = Array.isArray(g.history) ? g.history : [];
      const botGuesses = hist.filter(
        (ev) => ev && Number(ev.seq || 0) > prevSeq && ev.actor === "bot" && ev.type === "guess",
      );
      if (!botGuesses.length) {
        if (!cdBotReplayActive) cdPrevCards = cloneCdCards(g.cards);
        return;
      }

      if (!cdBotReplayActive) {
        cdBotReplayCards = cdPrevCards ? cloneCdCards(cdPrevCards) : cloneCdCards(g.cards);
      }
      botGuesses.forEach((ev) => cdBotGuessQueue.push(ev));
      if (!cdBotReplayActive) {
        advanceCdBotReplay();
      }
    }

    function renderCodenamesDuet(fromReplay = false) {
      const room = host.getRoom();
      if (!room || room.game_type !== "codenames_duet") return;
      const g = room.game;
      const bName = host.botName();
      if (!g) {
        document.getElementById("cdGrid")?.replaceChildren();
        document.getElementById("cdHumanGuessActions").hidden = true;
        document.getElementById("cdClueForm").hidden = true;
        document.getElementById("cdRolePill").textContent = "等待开局";
        document.getElementById("cdClueTitle").textContent = "等待展开暗号行动…";
        renderHistoryBox(document.getElementById("cdHistory"), [], bName, "点击右侧「展开暗号行动」生成 4×4 词板");
        return;
      }

      if (!fromReplay) {
        enqueueCdBotGuessesFromGame(room, g);
      }

      const renderKey = JSON.stringify({
        g,
        cdClueCount,
        cdShowMyKey,
        busy,
        isPlayer: room.is_player,
        status: room.status,
        bName,
        rp: cdBotReplayActive ? `${cdBotReplayStep?.seq || 0}:${cdBotGuessQueue.length}` : "",
      });
      if (renderKey === lastCdKey) return;
      lastCdKey = renderKey;

      const turnsLeft = Number(g.turns_left ?? 0);
      const maxTurns = Number(g.max_turns ?? 9);
      const agentsFound = cdBotReplayActive && cdBotReplayStep?.agents_found !== undefined
        ? Number(cdBotReplayStep.agents_found)
        : Number(g.agents_found ?? 0);
      const agentsTotal = Number(g.agents_total ?? 8);
      const hKeyFound = cdBotReplayActive && cdBotReplayStep?.human_key_agents_found !== undefined
        ? Number(cdBotReplayStep.human_key_agents_found)
        : Number(g.human_key_agents_found ?? 0);
      const hKeyTotal = Number(g.human_key_agents_total ?? 5);
      const bKeyFound = cdBotReplayActive && cdBotReplayStep?.bot_key_agents_found !== undefined
        ? Number(cdBotReplayStep.bot_key_agents_found)
        : Number(g.bot_key_agents_found ?? 0);
      const bKeyTotal = Number(g.bot_key_agents_total ?? 5);

      document.getElementById("cdTurnsPill").textContent = `剩余 ${turnsLeft} / ${maxTurns} 回合`;
      const rolePill = document.getElementById("cdRolePill");
      if (cdBotReplayActive) {
        rolePill.textContent = `${bName} 破译猜词中…`;
        rolePill.className = "v7-chip-pill is-gold";
      } else if (g.finished) {
        rolePill.textContent = g.coop_won ? "全员接头成功" : "任务结束";
        rolePill.className = `v7-chip-pill ${g.coop_won ? "is-jade" : "is-urgent"}`;
      } else if (g.turn_role === "bot_guess") {
        rolePill.textContent = `你给 ${bName} 出暗号`;
        rolePill.className = "v7-chip-pill is-gold";
      } else {
        rolePill.textContent = "你来破译猜词";
        rolePill.className = "v7-chip-pill is-jade";
      }

      document.getElementById("cdAgentsText").textContent = `${agentsFound} / ${agentsTotal}`;
      const gems = document.getElementById("cdAgentGems");
      gems.replaceChildren();
      for (let i = 0; i < agentsTotal; i += 1) {
        const gem = document.createElement("span");
        gem.className = `cd-gem${i < agentsFound ? " is-found" : ""}`;
        gems.appendChild(gem);
      }

      // Dual Keycard Legend & Toggle
      const hKeyCounter = document.getElementById("cdHumanKeyCounter");
      const bKeyCounter = document.getElementById("cdBotKeyCounter");
      const keyLegendCopy = document.getElementById("cdKeyLegendCopy");
      const toggleKeyBtn = document.getElementById("cdToggleKeyBtn");
      const toggleKeyLabel = document.getElementById("cdToggleKeyLabel");
      if (hKeyCounter) hKeyCounter.textContent = `你密钥特工 ${hKeyFound}/${hKeyTotal}`;
      if (bKeyCounter) bKeyCounter.textContent = `${bName}密钥特工 ${bKeyFound}/${bKeyTotal}`;

      const showMyKeyCorners = Boolean(
        room.is_player && !g.finished && (g.turn_role === "bot_guess" || cdShowMyKey),
      );
      if (toggleKeyBtn && toggleKeyLabel) {
        if (!room.is_player || g.finished) {
          toggleKeyBtn.hidden = true;
        } else if (g.turn_role === "bot_guess") {
          toggleKeyBtn.hidden = false;
          toggleKeyBtn.disabled = true;
          toggleKeyBtn.setAttribute("aria-pressed", "true");
          toggleKeyLabel.textContent = "出暗号中 · 已显我方密钥";
        } else {
          toggleKeyBtn.hidden = false;
          toggleKeyBtn.disabled = false;
          toggleKeyBtn.setAttribute("aria-pressed", String(cdShowMyKey));
          toggleKeyLabel.textContent = cdShowMyKey ? "隐藏我方密钥" : "查看我方密钥";
        }
      }
      if (keyLegendCopy) {
        if (g.finished) {
          keyLegendCopy.textContent = "终局已揭晓双方完整密钥（2 张双方共有特工 + 各 3 张专属特工 + 各 1 张杀手）";
        } else if (!room.is_player) {
          keyLegendCopy.textContent = "观众视角保密双方密钥，仅显示公开已翻开词卡与路人标记";
        } else if (g.turn_role === "bot_guess") {
          keyLegendCopy.textContent = `右上角标是你持有的密钥：请引导 ${bName} 猜「给对方猜」，避开「对方禁碰」！`;
        } else {
          keyLegendCopy.textContent = cdShowMyKey
            ? `本轮需猜 ${bName} 密钥中的特工（对你不公开）；当前角标仅为你给对方出题用的密钥（含 2 张共有特工）`
            : `本轮需猜 ${bName} 密钥中的特工（对你不公开）；我方密钥已默认隐藏，想对照排除可点右侧查看`;
        }
      }

      // Active clue banner (or Bot replay spotlight)
      const clueTitle = document.getElementById("cdClueTitle");
      const clueSub = document.getElementById("cdClueSub");
      if (cdBotReplayActive && cdBotReplayStep) {
        const rMap = { agent: "命中特工 ✓", bystander: "踩中路人 · 本轮结束", assassin: "误触杀手 ☠" };
        clueTitle.textContent = `${bName} 正在破译暗号：点选了「${cdBotReplayStep.word || ""}」`;
        clueSub.textContent = `判定结果：${rMap[cdBotReplayStep.role] || cdBotReplayStep.role || ""}`;
      } else if (g.finished) {
        clueTitle.textContent = g.coop_won
          ? `恭喜！与 ${bName} 联结了全部 ${agentsTotal} 位特工！`
          : "本轮秘密行动已结束 · 双密钥真相已全部揭晓";
        clueSub.textContent = historyLine(g.last_event, bName) || "可点击右侧「申请再来一局」开启新词板";
      } else if (g.turn_role === "bot_guess") {
        clueTitle.textContent = `轮到你给 ${bName} 发送暗号`;
        clueSub.textContent = room.is_player
          ? `带「给对方猜」角标的是需要 ${bName} 猜出的目标词，切记避开「对方禁碰」！`
          : `观众视角隐藏密钥，正在等待玩家给 ${bName} 发送暗号`;
      } else if (g.active_clue && g.active_clue.word) {
        clueTitle.textContent = `当前暗号：「${g.active_clue.word} · ${g.active_clue.count}」`;
        clueSub.textContent = `${bName} 给出的暗语 · 本轮还可猜 ${g.guesses_remaining ?? 1} 次（点击词卡翻开）`;
      } else {
        clueTitle.textContent = `等待 ${bName} 发出加密暗号…`;
        clueSub.textContent = "稍候即可在下方 4×4 词板中点选特工代号";
      }

      const active = canAct(room, g) && !cdBotReplayActive;
      const canHumanGuess = active && g.turn_role === "human_guess";
      const grid = document.getElementById("cdGrid");
      grid.replaceChildren();
      const cards = (cdBotReplayActive && cdBotReplayCards)
        ? cdBotReplayCards
        : (Array.isArray(g.cards) ? g.cards : []);

      cards.forEach((card, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        const revealed = Boolean(card.revealed);
        const missedHuman = Boolean(card.missed_by_human);
        const missedBot = Boolean(card.missed_by_bot);
        const isSpotlight = Boolean(cdBotReplayActive && Number(cdBotReplayStep?.index) === Number(card.index ?? idx));
        const myKey = (card.human_key_role && card.human_key_role !== "hidden")
          ? card.human_key_role
          : (card.key_role && card.key_role !== "hidden" ? card.key_role : "");

        const classes = ["cd-card"];
        if (revealed) classes.push("is-revealed");
        if (missedHuman) classes.push("is-missed-human");
        if (missedBot) classes.push("is-missed-bot");
        if (isSpotlight) classes.push("is-bot-spotlight");
        btn.className = classes.join(" ");

        if (revealed && card.role) btn.dataset.role = card.role;
        if (!revealed && showMyKeyCorners && (myKey === "agent" || myKey === "assassin")) {
          btn.dataset.keyRole = myKey;
        }
        if (g.finished && !revealed && card.role && card.role !== "hidden") {
          btn.dataset.postRole = card.role;
        }

        // Block clicking revealed cards OR cards human already missed as bystander!
        const blocked = revealed || missedHuman;
        btn.disabled = !canHumanGuess || blocked;

        // Private corner keycard pip (strictly distinct from revealed full-card stamp)
        if (!revealed && showMyKeyCorners && (myKey === "agent" || myKey === "assassin")) {
          const pip = document.createElement("span");
          pip.className = `cd-key-pip is-${myKey}`;
          pip.textContent = myKey === "agent" ? "给对方猜" : "对方禁碰";
          btn.appendChild(pip);
        }

        const word = document.createElement("span");
        word.className = "cd-word";
        word.textContent = card.word || "";
        btn.appendChild(word);

        const roleMap = { agent: "✓ 特工", assassin: "☠ 杀手", bystander: "路人" };
        if (revealed && roleMap[card.role]) {
          const badge = document.createElement("span");
          badge.className = "cd-badge";
          badge.textContent = roleMap[card.role];
          btn.appendChild(badge);
        }

        // Per-side bystander miss chips (card stays unrevealed for the other side!)
        if (!revealed && (missedHuman || missedBot)) {
          const missRow = document.createElement("div");
          missRow.className = "cd-miss-row";
          if (missedHuman) {
            const tag = document.createElement("span");
            tag.className = "cd-miss-tag is-human";
            tag.textContent = "你踩路人";
            missRow.appendChild(tag);
          }
          if (missedBot) {
            const tag = document.createElement("span");
            tag.className = "cd-miss-tag is-bot";
            tag.textContent = `${bName}踩路人`;
            missRow.appendChild(tag);
          }
          btn.appendChild(missRow);
        }

        // Post-game dual-keycard full truth strip
        if (g.finished) {
          const hRole = card.human_key_role || "";
          const bRole = card.bot_key_role || "";
          const truthParts = [];
          if (hRole === "agent" && bRole === "agent") truthParts.push("双键共有特工");
          else {
            if (hRole === "agent") truthParts.push("你键特工");
            if (hRole === "assassin") truthParts.push("你键杀手");
            if (bRole === "agent") truthParts.push(`${bName}键特工`);
            if (bRole === "assassin") truthParts.push(`${bName}键杀手`);
          }
          if (truthParts.length) {
            const truth = document.createElement("span");
            truth.className = "cd-truth-meta";
            truth.textContent = truthParts.join(" · ");
            btn.appendChild(truth);
          }
        }

        btn.addEventListener("click", () => {
          if (!canHumanGuess || blocked) return;
          host.SoundFX.flip();
          sendAction("codenames_duet/action", {
            action: "guess",
            index: card.index !== undefined ? card.index : idx,
          });
        });
        grid.appendChild(btn);
      });

      const guessBox = document.getElementById("cdHumanGuessActions");
      const clueForm = document.getElementById("cdClueForm");
      guessBox.hidden = !(active && g.turn_role === "human_guess");
      clueForm.hidden = !(active && g.turn_role === "bot_guess");
      document.getElementById("cdEndTurnBtn").disabled = !canHumanGuess;
      document.getElementById("cdGuessesLeftNote").textContent = `剩余可猜 ${g.guesses_remaining ?? 0} 次 · 拿不准可先结束本轮`;
      document.getElementById("cdGiveClueText").textContent = `发送暗号给 ${bName}`;
      document.getElementById("cdGiveClueBtn").disabled = !(active && g.turn_role === "bot_guess");

      document.querySelectorAll("[data-cd-count]").forEach((b) => {
        b.classList.toggle("is-active", Number(b.dataset.cdCount) === cdClueCount);
      });

      host.icons();
      const rawCdHist = Array.isArray(g.history) ? g.history : [];
      const visibleCdHist = (cdBotReplayActive && cdBotReplayStep)
        ? rawCdHist.filter((ev) => Number(ev?.seq || 0) <= Number(cdBotReplayStep.seq || 0))
        : rawCdHist;
      renderHistoryBox(document.getElementById("cdHistory"), visibleCdHist, bName, "仔细品味暗语中的意象联结吧");
    }

    /* ======================================================================
       Game 25: 心灵感应 (The Mind 1v1)
       ====================================================================== */
    function renderTheMind() {
      const room = host.getRoom();
      if (!room || room.game_type !== "the_mind") return;
      const g = room.game;
      const bName = host.botName();
      if (!g) {
        document.getElementById("tmHumanHand")?.replaceChildren();
        document.getElementById("tmBotBacks")?.replaceChildren();
        document.getElementById("tmPileTrail")?.replaceChildren();
        document.getElementById("tmPileTop").textContent = "--";
        document.getElementById("tmBotName").textContent = `${bName} 的感应手牌`;
        document.getElementById("tmPlayLowestBtn").disabled = true;
        document.getElementById("tmUseStarBtn").disabled = true;
        document.querySelectorAll("[data-tm-signal]").forEach((btn) => { btn.disabled = true; });
        renderHistoryBox(document.getElementById("tmHistory"), [], bName, "点击右侧「开启心灵感应」进入第 1 关");
        return;
      }

      const renderKey = JSON.stringify({
        g,
        busy,
        isPlayer: room.is_player,
        status: room.status,
        bName,
      });
      if (renderKey === lastTmKey) return;
      lastTmKey = renderKey;

      const level = Number(g.level ?? 1);
      const maxLevel = Number(g.max_level ?? 6);
      const syncRate = Math.round(Number(g.sync_rate ?? 100));
      const lives = Number(g.lives ?? 0);
      const maxLives = Number(g.max_lives ?? 3);
      const stars = Number(g.stars ?? 0);
      const maxStars = Number(g.max_stars ?? 2);

      document.getElementById("tmLevelPill").textContent = `第 ${level} / ${maxLevel} 关`;
      document.getElementById("tmSyncPill").textContent = `同步率 ${syncRate}%`;
      document.getElementById("tmPerfectPill").textContent = `完美通关 ${g.perfect_levels ?? 0} 层`;

      const livesEl = document.getElementById("tmLives");
      livesEl.replaceChildren();
      for (let i = 0; i < maxLives; i += 1) {
        const s = document.createElement("span");
        s.className = `tm-heart${i >= lives ? " is-lost" : ""}`;
        const ico = document.createElement("i");
        ico.setAttribute("data-lucide", "heart");
        s.appendChild(ico);
        livesEl.appendChild(s);
      }

      const starsEl = document.getElementById("tmStars");
      starsEl.replaceChildren();
      for (let i = 0; i < maxStars; i += 1) {
        const s = document.createElement("span");
        s.className = `tm-star${i >= stars ? " is-lost" : ""}`;
        const ico = document.createElement("i");
        ico.setAttribute("data-lucide", "star");
        s.appendChild(ico);
        starsEl.appendChild(s);
      }

      // Partner count ONLY while active (never shows hidden bot card numbers until finished!)
      const botCount = Number(g.bot_card_count ?? 0);
      document.getElementById("tmBotName").textContent = `${bName} 的感应手牌`;
      document.getElementById("tmBotCount").textContent = `剩余 ${botCount} 张`;
      const backsEl = document.getElementById("tmBotBacks");
      backsEl.replaceChildren();
      if (g.finished && Array.isArray(g.bot_hand) && g.bot_hand.length) {
        g.bot_hand.forEach((val) => {
          const back = document.createElement("span");
          back.className = "tm-card-back";
          back.textContent = String(val);
          backsEl.appendChild(back);
        });
      } else if (botCount <= 0) {
        const sp = document.createElement("span");
        sp.className = "v5-sub-meta";
        sp.textContent = `${bName} 本层手牌已清空`;
        backsEl.appendChild(sp);
      } else {
        for (let i = 0; i < botCount; i += 1) {
          const back = document.createElement("span");
          back.className = "tm-card-back";
          back.textContent = "✦";
          backsEl.appendChild(back);
        }
      }
      document.getElementById("tmBotThought").textContent = g.bot_status_text
        ? String(g.bot_status_text).replace(/\bBot\b/g, bName)
        : `${bName} 正在静心感受你的节奏…`;

      // Center ascending pile medallion
      const pileTop = Number(g.pile_top ?? 0);
      document.getElementById("tmPileTop").textContent = pileTop > 0 ? String(pileTop) : "--";
      const trailEl = document.getElementById("tmPileTrail");
      trailEl.replaceChildren();
      const pile = Array.isArray(g.pile) ? g.pile : [];
      if (!pile.length) {
        const sp = document.createElement("span");
        sp.className = "v5-sub-meta";
        sp.textContent = "本层尚未出牌 · 1 到 100 升序推进";
        trailEl.appendChild(sp);
      } else {
        pile.slice(-10).forEach((num) => {
          const chip = document.createElement("span");
          chip.className = "tm-trail-chip";
          chip.textContent = String(num);
          trailEl.appendChild(chip);
        });
      }

      // Signals bar
      const active = canAct(room, g);
      document.querySelectorAll("[data-tm-signal]").forEach((btn) => {
        btn.disabled = !active;
        btn.classList.toggle("is-last", btn.dataset.tmSignal === g.last_signal);
      });

      // Human sorted hand
      const hand = Array.isArray(g.human_hand) ? g.human_hand.slice().sort((a, b) => a - b) : [];
      const handEl = document.getElementById("tmHumanHand");
      handEl.replaceChildren();
      if (!hand.length) {
        const sp = document.createElement("span");
        sp.className = "v5-sub-meta";
        sp.textContent = room.is_player
          ? (g.finished ? "本局已结算" : `你的手牌已清空，发送「你先出」让 ${bName} 出完余牌！`)
          : "观众席隐藏玩家未打出的数字牌";
        handEl.appendChild(sp);
      } else {
        hand.forEach((val, idx) => {
          const card = document.createElement("div");
          card.className = `tm-num-card${idx === 0 ? " is-lowest" : ""}`;
          const num = document.createElement("strong");
          num.textContent = String(val);
          const tag = document.createElement("small");
          tag.textContent = idx === 0 ? "最小牌" : `第 ${idx + 1} 张`;
          card.append(num, tag);
          handEl.appendChild(card);
        });
      }

      const playBtn = document.getElementById("tmPlayLowestBtn");
      const starBtn = document.getElementById("tmUseStarBtn");
      playBtn.disabled = !active || hand.length === 0;
      document.getElementById("tmPlayLowestText").textContent = hand.length
        ? `打出最小牌 (${hand[0]})`
        : "暂无手牌可出";
      starBtn.disabled = !active || stars <= 0 || (hand.length === 0 && botCount === 0);
      document.getElementById("tmUseStarText").textContent = `使用飞镖 (余 ${stars})`;

      host.icons();
      renderHistoryBox(document.getElementById("tmHistory"), g.history, bName, "发送直觉信号或直接打出你的最小牌");
    }

    /* ======================================================================
       Bind Persistent DOM Listeners (once at boot)
       ====================================================================== */
    function bindEvents() {
      // Hanabi buttons
      document.getElementById("hanabiPlayBtn")?.addEventListener("click", () => {
        if (hanabiSelectedSlot < 0) return;
        const slot = hanabiSelectedSlot;
        hanabiSelectedSlot = -1;
        host.SoundFX.wood();
        sendAction("hanabi/action", { action: "play", slot_index: slot });
      });
      document.getElementById("hanabiDiscardBtn")?.addEventListener("click", () => {
        if (hanabiSelectedSlot < 0) return;
        const slot = hanabiSelectedSlot;
        hanabiSelectedSlot = -1;
        host.SoundFX.flip();
        sendAction("hanabi/action", { action: "discard", slot_index: slot });
      });

      // Bomb Defusal brief button
      document.getElementById("bombBriefBtn")?.addEventListener("click", () => {
        const room = host.getRoom();
        const mod = room?.game?.modules?.[bombSelectedMod];
        if (!mod) return;
        host.SoundFX.chime();
        sendAction("bomb_defusal/action", { action: "request_brief", module_index: mod.index });
      });

      // Boss Raid target toggle & end turn
      document.querySelectorAll("[data-raid-target]").forEach((btn) => {
        btn.addEventListener("click", () => {
          raidAllyTarget = btn.dataset.raidTarget === "bot" ? "bot" : "human";
          host.SoundFX.chime();
          lastRaidKey = "";
          renderBossRaid();
        });
      });
      document.getElementById("raidEndTurnBtn")?.addEventListener("click", () => {
        if (raidPlaybackActive) return;
        host.SoundFX.capture();
        sendAction("boss_raid/action", { action: "end_turn" });
      });

      // Co-op Minesweeper controls
      document.getElementById("msModeReveal")?.addEventListener("click", () => {
        msMode = "reveal";
        host.SoundFX.chime();
        lastMsKey = "";
        renderCoopMinesweeper();
      });
      document.getElementById("msModeFlag")?.addEventListener("click", () => {
        msMode = "flag";
        host.SoundFX.chime();
        lastMsKey = "";
        renderCoopMinesweeper();
      });
      document.getElementById("msModeSonar")?.addEventListener("click", () => {
        const charges = Number(host.getRoom()?.game?.sonar_charges ?? 0);
        if (charges <= 0) {
          host.showToast("声呐充能已用尽，继续协作填满共振槽即可补给声呐！");
          return;
        }
        msMode = msMode === "sonar" ? "reveal" : "sonar";
        host.SoundFX.chime();
        lastMsKey = "";
        renderCoopMinesweeper();
      });
      document.getElementById("msAssistBtn")?.addEventListener("click", () => {
        host.SoundFX.chime();
        sendAction("coop_minesweeper/action", { action: "bot_assist" });
      });
      document.getElementById("msAutoAssistBtn")?.addEventListener("click", () => {
        const g = host.getRoom()?.game;
        if (!g) return;
        host.SoundFX.chime();
        sendAction("coop_minesweeper/action", { action: "set_auto_assist", enabled: !g.auto_assist });
      });

      // Codenames Duet controls
      document.getElementById("cdToggleKeyBtn")?.addEventListener("click", () => {
        const g = host.getRoom()?.game;
        if (!g || g.turn_role === "bot_guess" || g.finished) return;
        cdShowMyKey = !cdShowMyKey;
        host.SoundFX.chime();
        lastCdKey = "";
        renderCodenamesDuet();
      });
      document.getElementById("cdEndTurnBtn")?.addEventListener("click", () => {
        if (cdBotReplayActive) return;
        host.SoundFX.chime();
        sendAction("codenames_duet/action", { action: "end_turn" });
      });
      document.querySelectorAll("[data-cd-count]").forEach((btn) => {
        btn.addEventListener("click", () => {
          cdClueCount = Math.max(1, Math.min(5, Number(btn.dataset.cdCount) || 2));
          host.SoundFX.chime();
          lastCdKey = "";
          renderCodenamesDuet();
        });
      });
      document.getElementById("cdClueForm")?.addEventListener("submit", (event) => {
        event.preventDefault();
        const input = document.getElementById("cdClueWord");
        const clue = String(input?.value || "").trim();
        if (!clue) {
          host.showToast("请先输入 1 个暗号词");
          input?.focus();
          return;
        }
        host.SoundFX.chime();
        sendAction("codenames_duet/action", { action: "give_clue", clue, count: cdClueCount }, () => {
          if (input) input.value = "";
        });
      });

      // The Mind controls
      document.querySelectorAll("[data-tm-signal]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const signal = btn.dataset.tmSignal;
          if (!signal) return;
          host.SoundFX.chime();
          sendAction("the_mind/action", { action: "send_signal", signal });
        });
      });
      document.getElementById("tmPlayLowestBtn")?.addEventListener("click", () => {
        host.SoundFX.wood();
        sendAction("the_mind/action", { action: "play_lowest" });
      });
      document.getElementById("tmUseStarBtn")?.addEventListener("click", () => {
        host.SoundFX.flip();
        sendAction("the_mind/action", { action: "use_star" });
      });
    }

    bindEvents();

    return {
      resetTransient,
      renderHanabi,
      renderBombDefusal,
      tickBombCountdown,
      renderBossRaid,
      renderCoopMinesweeper,
      renderCodenamesDuet,
      renderTheMind,
    };
  }

  window.GameCompanionV7Games = { create: createModule };
})();
