(() => {
  "use strict";

  const DIE_PIPS = {
    1: ["p-center"],
    2: ["p-tl", "p-br"],
    3: ["p-tl", "p-center", "p-br"],
    4: ["p-tl", "p-tr", "p-bl", "p-br"],
    5: ["p-tl", "p-tr", "p-center", "p-bl", "p-br"],
    6: ["p-tl", "p-tr", "p-ml", "p-mr", "p-bl", "p-br"],
  };

  const FR_ITEM_META = {
    magnifier: { name: "透视镜", icon: "eye", cls: "is-gold", tip: "私密偷看当前膛内下一发是实弹还是空弹" },
    ejector: { name: "退膛器", icon: "arrow-up-from-line", cls: "", tip: "立即退出当前膛内一发子弹并公布类型" },
    handcuff: { name: "定身锁", icon: "lock", cls: "is-gold", tip: "锁住对手，使其跳过下一个回合" },
    overload: { name: "过载", icon: "zap", cls: "is-danger", tip: "下一次实弹命中造成双倍（2 点）伤害" },
    medkit: { name: "急救晶", icon: "heart-pulse", cls: "", tip: "立即回复 1 点生命值（不超过上限）" },
  };

  const CB_EFFECT_LABELS = {
    none: "",
    forward: "前进",
    back: "后退",
    bonus_roll: "再掷",
    skip: "停步",
    prompt: "互动",
  };

  // 100% Geometrically Symmetrical 40-cell clockwise Ludo outer track on an 11x11 cross grid (0..10, center [5,5])
  // Quadrant 0 (Human start=0 at [10,4] -> [5,0]), Q1 ([4,0] -> [0,5]), Q2 (Bot start=20 at [0,6] -> [5,10]), Q3 ([6,10] -> [10,5])
  const LUDO_OUTER_GRID = [
    [10, 4], [9, 4], [8, 4], [7, 4], [6, 4], [6, 3], [6, 2], [6, 1], [6, 0], [5, 0],
    [4, 0], [4, 1], [4, 2], [4, 3], [4, 4], [3, 4], [2, 4], [1, 4], [0, 4], [0, 5],
    [0, 6], [1, 6], [2, 6], [3, 6], [4, 6], [4, 7], [4, 8], [4, 9], [4, 10], [5, 10],
    [6, 10], [6, 9], [6, 8], [6, 7], [6, 6], [7, 6], [8, 6], [9, 6], [10, 6], [10, 5],
  ];

  // Home runways (pos 40..44) evenly spaced inside center corridor leading straight into Finish Star [5, 5]
  const LUDO_HUMAN_RUNWAY = [[9.15, 5], [8.35, 5], [7.55, 5], [6.75, 5], [5.95, 5]];
  const LUDO_BOT_RUNWAY = [[0.85, 5], [1.65, 5], [2.45, 5], [3.25, 5], [4.05, 5]];

  // Hangar parking slots (pos -1) inside bottom-left (Human) and top-right (Bot) bays
  const LUDO_HUMAN_HANGAR = [[7.8, 1.0], [7.8, 2.4], [9.3, 1.0], [9.3, 2.4]];
  const LUDO_BOT_HANGAR = [[1.0, 7.8], [1.0, 9.3], [2.4, 7.8], [2.4, 9.3]];

  const LUDO_COLORS = ["#22c58b", "#38bdf8", "#f0b95b", "#f06a60"];
  const LUDO_JUMP_PROGRESS = new Set([2, 6, 10, 18, 22, 26, 30, 34]);
  const LUDO_SHORTCUT_FROM = 14;
  const LUDO_SHORTCUT_TO = 26;

  function renderDiePips(container, value) {
    if (!container) return;
    container.replaceChildren();
    const v = Math.max(1, Math.min(6, Number(value || 1)));
    container.setAttribute("aria-label", `${v} 点`);
    (DIE_PIPS[v] || DIE_PIPS[1]).forEach((pos) => {
      const pip = document.createElement("i");
      pip.className = `${pos}${v === 1 ? " ruby" : ""}`;
      container.appendChild(pip);
    });
  }

  function eventText(ev, fallback = "") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    return String(ev.summary || ev.message || ev.text || ev.label || fallback);
  }

  function actorName(actor, botLabel = "Bot") {
    return actor === "bot" ? botLabel : "你";
  }

  function formatFrEvent(ev, fallback = "", botLabel = "Bot") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor, botLabel);
    if (ev.action === "shoot") {
      const targetWho = ev.target === "self" ? "自己" : (ev.target_actor === "bot" ? botLabel : "你");
      if (ev.shell === "live") {
        const dmg = Number(ev.damage || 1);
        return `${who}射向${targetWho}：实弹命中（-${dmg} HP${ev.overloaded ? " · 过载" : ""}）${ev.reloaded ? " · 重新装填" : ""}`;
      }
      return `${who}射向${targetWho}：空弹！${ev.kept_turn ? "连动继续" : ""}${ev.reloaded ? " · 重新装填" : ""}`;
    }
    if (ev.action === "use_item") {
      const itemMeta = FR_ITEM_META[ev.item] || { name: ev.item_name || ev.item || "道具" };
      if (ev.item === "ejector" && ev.ejected_shell) {
        return `${who}使用【${itemMeta.name}】：退出${ev.ejected_shell === "live" ? "实弹" : "空弹"}`;
      }
      if (ev.item === "medkit") return `${who}使用【${itemMeta.name}】：回复 1 点生命`;
      if (ev.item === "handcuff") return `${who}使用【${itemMeta.name}】：锁定对手下回合`;
      if (ev.item === "overload") return `${who}使用【${itemMeta.name}】：下发实弹双倍伤害`;
      if (ev.item === "magnifier") return `${who}使用【${itemMeta.name}】：窥探下一发弹道`;
      return `${who}使用了【${itemMeta.name}】`;
    }
    return eventText(ev, fallback);
  }

  function formatLudoEvent(ev, fallback = "", botLabel = "Bot") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor, botLabel);
    if (ev.action === "roll") {
      if (ev.three_sixes_forfeit || ev.triple_six) return `${who}连续三次掷出 6 点，回合自动结束`;
      if (ev.auto_passed || ev.passed) return `${who}掷出 ${ev.roll} 点，暂无可动棋子`;
      return `${who}掷出 ${ev.roll} 点，等待选择飞机`;
    }
    if (ev.action === "move") {
      const num = Number(ev.plane_index || 0) + 1;
      const tags = [];
      if (ev.launched) tags.push("起飞");
      if (ev.jumped) tags.push("同色跳跃");
      if (ev.shortcut) tags.push("捷径飞跃");
      if (ev.bumped && ev.bumped.length) tags.push("击落敌机");
      if (ev.bounced) tags.push("终点回弹");
      if (ev.finished_plane) tags.push("凯旋抵达");
      if (ev.bonus_roll) tags.push("再掷一次");
      return `${who} ✈${num} 掷 ${ev.roll} 点${tags.length ? `（${tags.join(" · ")}）` : ""}`;
    }
    return eventText(ev, fallback);
  }

  function formatLbEvent(ev, fallback = "") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    if (ev.action === "play") {
      const rank = ev.claimed_rank || ev.target_rank || "";
      return `${actorName(ev.actor)}暗出 ${ev.count || 1} 张「${rank}」`;
    }
    if (ev.action === "call_liar") {
      const caller = actorName(ev.challenger || ev.caller);
      const loser = actorName(ev.loser);
      return `${caller}喊骗子：${ev.was_bluff ? "抓包成功" : "质疑失败"} · ${loser}扣扳机${ev.lethal ? "（实弹！）" : "（空弹）"}`;
    }
    return eventText(ev, fallback);
  }

  function formatOmEvent(ev, fallback = "") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor);
    if (ev.action === "shuffle") return `${who}洗乱了自己的手牌`;
    if (ev.action === "draw") {
      if (ev.paired) {
        const rank = ev.paired_rank || ev.discarded_rank || "";
        return `${who}抽牌配对成功！消除了 ${rank} 对`;
      }
      return `${who}抽走了对方第 ${Number(ev.slot_index || 0) + 1} 张牌`;
    }
    return eventText(ev, fallback);
  }

  function formatCbEvent(ev, fallback = "", botLabel = "Bot") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor, botLabel);
    if (ev.skipped) return `${who}本回合休息一次`;
    if (ev.action === "ack") {
      return `${who}完成了格子互动`;
    }
    if (ev.roll) {
      const title = ev.cell_title ? `【${ev.cell_title}】` : `第 ${Number(ev.final_pos || 0) + 1} 格`;
      const desc = ev.cell_text ? `：${ev.cell_text}` : "";
      const bonus = ev.bonus_roll ? "（再掷一次！）" : "";
      return `${who}掷出 ${ev.roll} 点 → ${title}${desc}${bonus}`;
    }
    return eventText(ev, fallback);
  }

  function parseCardObj(card) {
    if (typeof card === "string") {
      const s = card.trim();
      const upper = s.toUpperCase();
      if (upper === "JOKER" || upper === "GHOST" || s.includes("鬼") || s.includes("👻")) {
        return { rank: "👻", suit: "", label: "鬼牌", isGhost: true, isRed: false, isJoker: true };
      }
      const suitMatch = s.match(/[♠♥♦♣]/);
      const suit = suitMatch ? suitMatch[0] : "";
      const rank = s.replace(/[♠♥♦♣]/g, "").trim() || s;
      return {
        rank,
        suit,
        label: s,
        isGhost: false,
        isRed: suit === "♥" || suit === "♦",
        isJoker: upper.includes("JOKER"),
      };
    }
    const rank = String(card?.rank || card?.value || card?.label || "?");
    const suit = String(card?.suit || "");
    const upper = rank.toUpperCase();
    const isGhost = Boolean(card?.is_ghost || card?.ghost || upper === "GHOST" || upper === "JOKER" && card?.kind === "ghost");
    const isJoker = Boolean(card?.is_joker || upper === "JOKER");
    const isRed = suit === "♥" || suit === "♦" || card?.color === "red";
    return {
      rank: isGhost ? "👻" : (isJoker ? "JOKER" : rank),
      suit: isGhost || isJoker ? "" : suit,
      label: card?.label || `${rank}${suit}`,
      isGhost,
      isRed,
      isJoker,
    };
  }

  function downloadJsonFile(filename, dataObj) {
    const text = JSON.stringify(dataObj, null, 2);
    const blob = new Blob([text], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    return text;
  }

  function extractNewEvents(prevList, nextList) {
    if (!Array.isArray(nextList) || !nextList.length) return [];
    if (!Array.isArray(prevList) || !prevList.length) return nextList.slice();
    const prevSigs = prevList.map((e) => JSON.stringify(e));
    const nextSigs = nextList.map((e) => JSON.stringify(e));
    const maxOverlap = Math.min(prevSigs.length, nextSigs.length);
    for (let overlap = maxOverlap; overlap > 0; overlap -= 1) {
      let ok = true;
      for (let i = 0; i < overlap; i += 1) {
        if (prevSigs[prevSigs.length - overlap + i] !== nextSigs[i]) {
          ok = false;
          break;
        }
      }
      if (ok) return nextList.slice(overlap);
    }
    return nextList.slice(-1);
  }

  function createModule(host) {
    let busyLocal = false;

    // Render diff keys
    let lastFrKey = "";
    let lastLbKey = "";
    let lastOmKey = "";
    let lastCbKey = "";
    let lastTodKey = "";

    // Interactive transient state
    let lbSelectedIndices = [];
    let lbHandSignature = "";
    let ludoClickableTokens = [];
    let ludoHoverPlane = -1;

    // Fate Roulette staged choreography state
    let frHydrated = false;
    let frRoomId = "";
    let frEnqueuedSeq = 0;
    let frPlaybackQueue = [];
    let frPlaybackActive = false;
    let frPlaybackStep = null;
    let frPlaybackPhase = "";
    let frDisplayState = null;
    let frLastLiveState = null;
    let frPlaybackTimer = 0;
    let frSubTimer = 0;
    let frSpinAlt = false;
    let frPopupTimer = 0;

    // Ludo staged choreography & hop animation state
    let ludoHydrated = false;
    let ludoRoomId = "";
    let ludoPrevHistory = [];
    let ludoLastLivePlanes = null;
    let ludoReplayPlanes = null;
    let ludoPlaybackQueue = [];
    let ludoPlaybackActive = false;
    let ludoPlaybackStep = null;
    let ludoPlaybackTimer = 0;
    let ludoRafId = 0;
    let ludoHopAnim = null;
    let ludoDieAlt = false;

    // Custom Board paced bot roll & hop highlight state
    let cbAutoBotRollTimer = 0;
    let cbAutoBotRollKey = "";
    let cbLastEventSig = "";
    let cbHopTimer = 0;
    let cbHopCell = -1;
    let cbDieAlt = false;

    // Custom Board DIY Studio state
    let cbStudioIndex = 1;
    let cbTemplateNameDraft = "";
    let cbSavedTemplates = [];
    let cbBound = false;

    // Truth or Dare Custom Deck Editor state
    let todDraftDeck = { id: "", name: "我的专属卡组", truths: [], dares: [] };
    let todSavedDecks = [];
    let todBound = false;

    function clearFrFxClasses() {
      const hCard = document.getElementById("frHumanFighter");
      const bCard = document.getElementById("frBotFighter");
      const cyl = document.getElementById("frCylinder");
      const hPop = document.getElementById("frHumanPopup");
      const bPop = document.getElementById("frBotPopup");
      const spot = document.getElementById("frSpotlightBar");
      hCard?.classList.remove("is-targeted", "is-hit-shake", "is-heal-flash", "is-acting-pulse");
      bCard?.classList.remove("is-targeted", "is-hit-shake", "is-heal-flash", "is-acting-pulse");
      cyl?.classList.remove("is-spinning-a", "is-spinning-b");
      if (hPop) hPop.hidden = true;
      if (bPop) bPop.hidden = true;
      if (spot) spot.hidden = true;
    }

    function resetFrPlayback() {
      window.clearTimeout(frPlaybackTimer);
      window.clearTimeout(frSubTimer);
      window.clearTimeout(frPopupTimer);
      frPlaybackTimer = 0;
      frSubTimer = 0;
      frPopupTimer = 0;
      frHydrated = false;
      frRoomId = "";
      frEnqueuedSeq = 0;
      frPlaybackQueue = [];
      frPlaybackActive = false;
      frPlaybackStep = null;
      frPlaybackPhase = "";
      frDisplayState = null;
      frLastLiveState = null;
      clearFrFxClasses();
    }

    function resetLudoPlayback() {
      window.clearTimeout(ludoPlaybackTimer);
      if (ludoRafId) window.cancelAnimationFrame(ludoRafId);
      ludoPlaybackTimer = 0;
      ludoRafId = 0;
      ludoHydrated = false;
      ludoRoomId = "";
      ludoPrevHistory = [];
      ludoLastLivePlanes = null;
      ludoReplayPlanes = null;
      ludoPlaybackQueue = [];
      ludoPlaybackActive = false;
      ludoPlaybackStep = null;
      ludoHopAnim = null;
      const die = document.getElementById("ludoDie");
      die?.classList.remove("is-rolling-a", "is-rolling-b");
    }

    function resetCbTransient() {
      window.clearTimeout(cbAutoBotRollTimer);
      window.clearTimeout(cbHopTimer);
      cbAutoBotRollTimer = 0;
      cbHopTimer = 0;
      cbAutoBotRollKey = "";
      cbLastEventSig = "";
      cbHopCell = -1;
      const die = document.getElementById("cbDie");
      die?.classList.remove("is-rolling-a", "is-rolling-b");
    }

    function resetTransient() {
      lastFrKey = "";
      lastLbKey = "";
      lastOmKey = "";
      lastCbKey = "";
      lastTodKey = "";
      lbSelectedIndices = [];
      lbHandSignature = "";
      ludoClickableTokens = [];
      ludoHoverPlane = -1;
      resetFrPlayback();
      resetLudoPlayback();
      resetCbTransient();
    }

    async function postGameAction(pathSuffix, payload, errorFallback = "操作失败") {
      if (busyLocal) return null;
      busyLocal = true;
      host.render();
      try {
        const data = await host.request("POST", pathSuffix, {
          visitor_token: host.getVisitorToken(),
          ...payload,
        });
        if (data?.room) host.setRoom(data.room);
        return data;
      } catch (error) {
        try { await host.loadState(); } catch (_err) { /* polling recovers */ }
        host.showToast(error?.message || errorFallback);
        return null;
      } finally {
        busyLocal = false;
        host.render();
      }
    }

    /* ======================================================================
       Game 14: 命运轮盘 (Fate Roulette 1v1 — Staged Turn Choreography)
       ====================================================================== */
    function captureFrSnapshotState(g) {
      if (!g) return null;
      return {
        round_number: Number(g.round_number || 1),
        turn: g.turn || "human",
        human_hp: Number(g.human_hp ?? g.max_hp ?? 4),
        bot_hp: Number(g.bot_hp ?? g.max_hp ?? 4),
        shells_remaining: Number(g.shells_remaining ?? 0),
        live_remaining: Number(g.live_remaining ?? 0),
        blank_remaining: Number(g.blank_remaining ?? 0),
        chamber_size: Number(g.chamber_size || 8),
        overloaded: Boolean(g.overloaded),
        human_handcuffed: Boolean(g.human_handcuffed),
        bot_handcuffed: Boolean(g.bot_handcuffed),
        human_items: Array.isArray(g.human_items) ? g.human_items.slice() : [],
        bot_items: Array.isArray(g.bot_items) ? g.bot_items.slice() : [],
        finished: Boolean(g.finished),
        winner: g.winner || "",
      };
    }

    function showFrPopup(actorSide, text, toneClass) {
      const el = document.getElementById(actorSide === "human" ? "frHumanPopup" : "frBotPopup");
      if (!el) return;
      el.hidden = false;
      el.textContent = text;
      el.className = `fr-float-popup ${toneClass}`;
      // Restart animation without inline styles by toggling class
      void el.offsetWidth;
      el.classList.add("is-pop");
      window.clearTimeout(frPopupTimer);
      frPopupTimer = window.setTimeout(() => {
        el.hidden = true;
        el.classList.remove("is-pop");
      }, 900);
    }

    function triggerFrCylinderSpin() {
      if (host.isLiteEffects?.()) return;
      const cyl = document.getElementById("frCylinder");
      if (!cyl) return;
      frSpinAlt = !frSpinAlt;
      cyl.classList.remove("is-spinning-a", "is-spinning-b");
      void cyl.offsetWidth;
      cyl.classList.add(frSpinAlt ? "is-spinning-a" : "is-spinning-b");
    }

    function advanceFrPlayback() {
      window.clearTimeout(frPlaybackTimer);
      window.clearTimeout(frSubTimer);
      frPlaybackTimer = 0;
      frSubTimer = 0;

      if (!frPlaybackQueue.length) {
        frPlaybackActive = false;
        frPlaybackStep = null;
        frPlaybackPhase = "";
        frDisplayState = null;
        clearFrFxClasses();
        const liveG = host.getRoom()?.game;
        if (liveG) frLastLiveState = captureFrSnapshotState(liveG);
        lastFrKey = "";
        renderFateRoulette(true);
        return;
      }

      const ev = frPlaybackQueue.shift();
      frPlaybackActive = true;
      frPlaybackStep = ev;
      const isLite = Boolean(host.isLiteEffects?.());
      const bName = host.botName ? host.botName() : "Bot";
      const hCard = document.getElementById("frHumanFighter");
      const bCard = document.getElementById("frBotFighter");
      hCard?.classList.remove("is-targeted", "is-hit-shake", "is-heal-flash", "is-acting-pulse");
      bCard?.classList.remove("is-targeted", "is-hit-shake", "is-heal-flash", "is-acting-pulse");

      const applyImpact = () => {
        frPlaybackPhase = "impact";
        if (ev.state_after) {
          frDisplayState = ev.state_after;
        }
        hCard?.classList.remove("is-targeted");
        bCard?.classList.remove("is-targeted");

        if (ev.action === "shoot") {
          const targetSide = ev.target_actor || (ev.target === "self" ? ev.actor : (ev.actor === "human" ? "bot" : "human"));
          const targetCard = targetSide === "human" ? hCard : bCard;
          if (ev.shell === "live") {
            const dmg = Number(ev.damage || 1);
            if (!isLite) {
              targetCard?.classList.add("is-hit-shake");
            }
            showFrPopup(targetSide, ev.overloaded ? `-${dmg} 过载!` : `-${dmg} HP`, "is-damage");
            host.SoundFX.capture();
          } else {
            showFrPopup(targetSide, ev.kept_turn ? "空弹 · 连动" : "咔哒 · 空弹", "is-blank");
            host.SoundFX.flip();
          }
        } else if (ev.action === "use_item") {
          const actorCard = ev.actor === "human" ? hCard : bCard;
          if (!isLite) actorCard?.classList.add("is-acting-pulse");
          if (ev.item === "medkit") {
            if (!isLite) actorCard?.classList.add("is-heal-flash");
            showFrPopup(ev.actor, "+1 HP", "is-heal");
          } else if (ev.item === "overload") {
            showFrPopup(ev.actor, "⚡ 过载双倍", "is-gold");
          } else if (ev.item === "handcuff") {
            const victim = ev.actor === "human" ? "bot" : "human";
            showFrPopup(victim, "🔒 跳过下回合", "is-gold");
          } else if (ev.item === "ejector" && ev.ejected_shell) {
            showFrPopup(ev.actor, ev.ejected_shell === "live" ? "退膛：实弹" : "退膛：空弹", ev.ejected_shell === "live" ? "is-damage" : "is-blank");
          } else if (ev.item === "magnifier") {
            showFrPopup(ev.actor, "🔍 窥探弹道", "is-gold");
          }
          host.SoundFX.chime();
        }

        lastFrKey = "";
        renderFateRoulette(true);

        const holdMs = isLite
          ? (ev.actor === "bot" ? 300 : 120)
          : (ev.action === "shoot"
            ? (ev.actor === "bot" ? 640 : 420)
            : (ev.actor === "bot" ? 760 : 380));
        frPlaybackTimer = window.setTimeout(advanceFrPlayback, holdMs);
      };

      // Two-stage aim telegraph -> impact for shots (especially tense for Bot!)
      if (ev.action === "shoot" && !isLite && (ev.actor === "bot" || frPlaybackQueue.length > 0)) {
        frPlaybackPhase = "telegraph";
        const targetSide = ev.target_actor || (ev.target === "self" ? ev.actor : (ev.actor === "human" ? "bot" : "human"));
        const targetCard = targetSide === "human" ? hCard : bCard;
        targetCard?.classList.add("is-targeted");
        triggerFrCylinderSpin();
        host.SoundFX.card();
        lastFrKey = "";
        renderFateRoulette(true);
        const aimMs = ev.actor === "bot" ? 440 : 220;
        frSubTimer = window.setTimeout(applyImpact, aimMs);
      } else {
        if (ev.action === "shoot") triggerFrCylinderSpin();
        applyImpact();
      }

      // Update spotlight text explicitly for telegraph vs impact
      const spot = document.getElementById("frSpotlightBar");
      const spotText = document.getElementById("frSpotlightText");
      if (spot && spotText) {
        spot.hidden = false;
        if (frPlaybackPhase === "telegraph") {
          const who = actorName(ev.actor, bName);
          const targetWho = ev.target === "self" ? "自己" : (ev.target_actor === "bot" ? bName : "你");
          spot.className = `fr-spotlight-bar is-aim ${ev.actor === "bot" ? "is-bot" : "is-human"}`;
          spotText.textContent = `${who} 将枪口瞄准了【${targetWho}】… 弹巢旋转中`;
        } else {
          const isLive = ev.action === "shoot" && ev.shell === "live";
          const isBlank = ev.action === "shoot" && ev.shell === "blank";
          spot.className = `fr-spotlight-bar ${ev.actor === "bot" ? "is-bot" : "is-human"}${isLive ? " is-danger" : isBlank ? " is-blank" : ""}`;
          spotText.textContent = formatFrEvent(ev, "", bName);
        }
      }
    }

    function enqueueFrEventsFromGame(room, g) {
      if (!room || !g) return;
      const hist = Array.isArray(g.history) ? g.history : [];
      const curActionSeq = Number(g.action_seq || hist.length || 0);
      if (frRoomId !== room.room_id || curActionSeq < frEnqueuedSeq) {
        resetFrPlayback();
        frRoomId = room.room_id;
      }
      if (!frHydrated) {
        frHydrated = true;
        frEnqueuedSeq = curActionSeq;
        frLastLiveState = captureFrSnapshotState(g);
        return;
      }

      const fresh = [];
      hist.forEach((ev, idx) => {
        const seq = Number(ev?.seq || (idx + 1));
        if (seq > frEnqueuedSeq) {
          fresh.push({ ...ev, _seq: seq });
        }
      });
      if (!fresh.length) {
        if (!frPlaybackActive) frLastLiveState = captureFrSnapshotState(g);
        return;
      }
      frEnqueuedSeq = fresh[fresh.length - 1]._seq;

      // Only stage playback when there is a Bot action or multi-event chain (or a shot in full mode)
      const hasBotStep = fresh.some((e) => e.actor === "bot");
      const isLite = Boolean(host.isLiteEffects?.());
      if (!hasBotStep && (isLite || fresh.every((e) => e.action !== "shoot"))) {
        frLastLiveState = captureFrSnapshotState(g);
        return;
      }

      if (!frPlaybackActive) {
        frDisplayState = frLastLiveState || captureFrSnapshotState(g);
      }
      fresh.forEach((ev) => frPlaybackQueue.push(ev));
      if (!frPlaybackActive) {
        advanceFrPlayback();
      }
    }

    function renderFateRoulette(fromPlayback = false) {
      const room = host.getRoom();
      if (room?.game_type !== "fate_roulette") return;
      const g = room.game;
      if (!fromPlayback && g) {
        enqueueFrEventsFromGame(room, g);
      }

      const bName = host.botName ? host.botName() : "Bot";
      const botLabelEl = document.getElementById("frBotLabel");
      if (botLabelEl) botLabelEl.textContent = `${bName} 生命`;

      const view = (frPlaybackActive && frDisplayState) ? frDisplayState : g;
      const maxHp = Math.max(1, Number(g?.max_hp || 4));
      const hHp = Math.max(0, Number(view?.human_hp ?? maxHp));
      const bHp = Math.max(0, Number(view?.bot_hp ?? maxHp));
      const roundNum = Number(view?.round_number || g?.round_number || 1);
      const chamberSize = Math.max(2, Math.min(8, Number(view?.chamber_size || g?.chamber_size || 8)));
      const remaining = Math.max(0, Number(view?.shells_remaining ?? 0));
      const liveRem = Math.max(0, Number(view?.live_remaining ?? 0));
      const blankRem = Math.max(0, Number(view?.blank_remaining ?? 0));
      const peek = frPlaybackActive ? "" : String(g?.peeked_shell || "").toLowerCase();
      const activeTurn = view?.turn || g?.turn || "human";
      const isFinishedView = frPlaybackActive ? Boolean(view?.finished) : Boolean(g?.finished);
      const canAct = Boolean(
        room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !busyLocal && !frPlaybackActive,
      );

      document.getElementById("frRoundPill").textContent = `第 ${roundNum} 轮装填`;
      document.getElementById("frOverloadPill").hidden = !view?.overloaded;
      document.getElementById("frHumanHpText").textContent = `${hHp} / ${maxHp}`;
      document.getElementById("frBotHpText").textContent = `${bHp} / ${maxHp}`;
      document.getElementById("frHumanLock").hidden = !view?.human_handcuffed;
      document.getElementById("frBotLock").hidden = !view?.bot_handcuffed;

      const hFighter = document.getElementById("frHumanFighter");
      const bFighter = document.getElementById("frBotFighter");
      hFighter?.classList.toggle("is-active-turn", Boolean(g && !isFinishedView && activeTurn === "human"));
      bFighter?.classList.toggle("is-active-turn", Boolean(g && !isFinishedView && activeTurn === "bot"));

      document.getElementById("frLiveCount").textContent = `实弹 ${liveRem}`;
      document.getElementById("frBlankCount").textContent = `空弹 ${blankRem}`;
      document.getElementById("frRemainingCount").textContent = `余弹 ${remaining}`;

      const peekBadge = document.getElementById("frPeekBadge");
      const peekText = document.getElementById("frPeekText");
      if (peek === "live" || peek === "blank") {
        peekBadge.hidden = false;
        peekBadge.className = `fr-peek-badge is-${peek}`;
        peekText.textContent = peek === "live"
          ? "透视镜密报：下一发是【实弹】！"
          : "透视镜密报：下一发是【空弹】（射自己可连动）";
      } else {
        peekBadge.hidden = true;
      }

      const spot = document.getElementById("frSpotlightBar");
      const spotText = document.getElementById("frSpotlightText");
      if (frPlaybackActive && frPlaybackStep && spot && spotText) {
        spot.hidden = false;
        if (frPlaybackPhase === "telegraph") {
          const who = actorName(frPlaybackStep.actor, bName);
          const targetWho = frPlaybackStep.target === "self" ? "自己" : (frPlaybackStep.target_actor === "bot" ? bName : "你");
          spot.className = `fr-spotlight-bar is-aim ${frPlaybackStep.actor === "bot" ? "is-bot" : "is-human"}`;
          spotText.textContent = `${who} 将枪口瞄准了【${targetWho}】… 弹巢旋转中`;
        } else {
          const isLive = frPlaybackStep.action === "shoot" && frPlaybackStep.shell === "live";
          const isBlank = frPlaybackStep.action === "shoot" && frPlaybackStep.shell === "blank";
          spot.className = `fr-spotlight-bar ${frPlaybackStep.actor === "bot" ? "is-bot" : "is-human"}${isLive ? " is-danger" : isBlank ? " is-blank" : ""}`;
          spotText.textContent = formatFrEvent(frPlaybackStep, "", bName);
        }
      } else if (spot) {
        spot.hidden = true;
      }

      const bannerEv = frPlaybackActive && frPlaybackStep ? frPlaybackStep : g?.last_event;
      document.getElementById("frEventBanner").textContent = !g
        ? "点击右侧「开始新一局」装填命运弹巢。"
        : isFinishedView && !frPlaybackActive
        ? (g.winner === "human" ? "你精准掌控了概率与道具，赢得命运轮盘！" : `${bName} 熬过枪林弹雨，拿下本局！`)
        : formatFrEvent(bannerEv, "装填完成！可用战术道具探测或改写弹道，再决定扣下扳机。", bName);

      const cyl = document.getElementById("frCylinder");
      const muzzleEv = frPlaybackActive
        ? (frPlaybackPhase === "impact" ? frPlaybackStep : null)
        : g?.last_event;
      const lastShell = String(muzzleEv?.shell || "").toLowerCase();
      cyl.classList.toggle("is-muzzle-live", lastShell === "live");
      cyl.classList.toggle("is-muzzle-blank", lastShell === "blank");

      const hItems = Array.isArray(view?.human_items) ? view.human_items : [];
      const bItems = Array.isArray(view?.bot_items) ? view.bot_items : [];
      const key = JSON.stringify({
        hHp, bHp, maxHp, chamberSize, remaining, liveRem, blankRem, peek,
        hItems, bItems,
        hist: g?.history || [],
        canAct,
        fin: isFinishedView,
        pb: frPlaybackActive ? `${frPlaybackStep?._seq || 0}:${frPlaybackPhase}` : "",
      });
      if (key !== lastFrKey) {
        lastFrKey = key;

        const fillHearts = (elId, cur) => {
          const el = document.getElementById(elId);
          el.replaceChildren();
          for (let i = 0; i < maxHp; i += 1) {
            const pip = document.createElement("span");
            pip.className = `fr-hp-pip${i >= cur ? " is-lost" : ""}`;
            el.appendChild(pip);
          }
        };
        fillHearts("frHumanHearts", hHp);
        fillHearts("frBotHearts", bHp);

        // 8-slot revolving cylinder
        const slotsWrap = document.getElementById("frCylinderSlots");
        slotsWrap.replaceChildren();
        for (let i = 0; i < 8; i += 1) {
          const slot = document.createElement("span");
          let cls = `fr-slot pos-${i}`;
          if (i < remaining) {
            if (i === 0 && (peek === "live" || peek === "blank")) {
              cls += peek === "live" ? " is-peek-live" : " is-peek-blank";
            } else {
              cls += " is-loaded";
            }
          } else if (i < chamberSize) {
            cls += " is-spent";
          }
          slot.className = cls;
          slotsWrap.appendChild(slot);
        }

        // Human interactive items
        document.getElementById("frHumanItemCount").textContent = `${hItems.length} 件`;
        const hBox = document.getElementById("frHumanItems");
        hBox.replaceChildren();
        if (!hItems.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "本轮道具已用完（下轮装填自动补给）";
          hBox.appendChild(empty);
        } else {
          hItems.forEach((raw, idx) => {
            const itemKey = typeof raw === "string" ? raw : String(raw?.key || raw?.id || "");
            const meta = FR_ITEM_META[itemKey] || { name: raw?.name || itemKey, icon: "sparkles", cls: "", tip: raw?.desc || "" };
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = `fr-item-chip ${meta.cls}`;
            btn.disabled = !canAct;
            btn.title = meta.tip;
            const icon = document.createElement("i");
            icon.setAttribute("data-lucide", meta.icon);
            const txt = document.createElement("span");
            txt.textContent = meta.name;
            btn.append(icon, txt);
            btn.addEventListener("click", () => fateRouletteAction({ action: "use_item", slot_index: idx }));
            hBox.appendChild(btn);
          });
        }

        // Bot visible items
        document.getElementById("frBotItemCount").textContent = `${bItems.length} 件`;
        const bBox = document.getElementById("frBotItems");
        bBox.replaceChildren();
        if (!bItems.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "暂无道具";
          bBox.appendChild(empty);
        } else {
          bItems.forEach((raw) => {
            const itemKey = typeof raw === "string" ? raw : String(raw?.key || raw?.id || "");
            const meta = FR_ITEM_META[itemKey] || { name: raw?.name || itemKey, icon: "sparkles", cls: "", tip: "" };
            const chip = document.createElement("span");
            const isJustUsed = Boolean(
              frPlaybackActive
              && frPlaybackStep?.actor === "bot"
              && frPlaybackStep?.action === "use_item"
              && frPlaybackStep?.item === itemKey,
            );
            chip.className = `fr-item-chip ${meta.cls}${isJustUsed ? " is-spotlight-item" : ""}`;
            chip.title = meta.tip;
            const icon = document.createElement("i");
            icon.setAttribute("data-lucide", meta.icon);
            const txt = document.createElement("span");
            txt.textContent = meta.name;
            chip.append(icon, txt);
            bBox.appendChild(chip);
          });
        }

        // History strip (spoiler-free during staged playback)
        const histEl = document.getElementById("frHistory");
        histEl.replaceChildren();
        const rawHist = Array.isArray(g?.history) ? g.history : [];
        const filteredHist = (frPlaybackActive && frPlaybackStep)
          ? rawHist.filter((h, idx) => {
              const seq = Number(h?.seq || (idx + 1));
              const cur = Number(frPlaybackStep._seq || frPlaybackStep.seq || 0);
              return frPlaybackPhase === "telegraph" ? seq < cur : seq <= cur;
            })
          : rawHist;
        const hist = filteredHist.slice(-8);
        if (!hist.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "装填与开火记录将显示在此";
          histEl.appendChild(empty);
        } else {
          hist.forEach((h) => {
            const chip = document.createElement("span");
            chip.className = `v4-chip-event ${h?.actor || ""}`;
            chip.textContent = formatFrEvent(h, "", bName);
            histEl.appendChild(chip);
          });
        }
        host.icons();
      }

      document.getElementById("frShootBotAction").disabled = !canAct;
      document.getElementById("frShootSelfAction").disabled = !canAct;
    }

    async function fateRouletteAction(payload) {
      const room = host.getRoom();
      if (room?.game_type !== "fate_roulette" || frPlaybackActive) return;
      if (payload.action === "use_item") host.SoundFX.chime();
      else if (host.isLiteEffects?.()) host.SoundFX.capture();
      await postGameAction("fate_roulette/action", payload, "轮盘操作失败");
    }

    /* ======================================================================
       Game 15: 经典飞行棋 (Ludo 1v1 — Upgraded Aviation Tabletop & Hop Replay)
       ====================================================================== */
    function ludoCellCenter(row, col, pad, cell) {
      return [pad + (col + 0.5) * cell, pad + (row + 0.5) * cell];
    }

    function ludoPlaneXY(side, pos, index, pad, cell) {
      if (pos < 0) {
        const slots = side === "human" ? LUDO_HUMAN_HANGAR : LUDO_BOT_HANGAR;
        const [r, c] = slots[index % slots.length];
        return ludoCellCenter(r, c, pad, cell);
      }
      if (pos >= 45) {
        const offset = side === "human" ? [0.2, 0.18] : [-0.2, -0.18];
        const spread = (index - 0.5) * 0.14;
        return ludoCellCenter(5 + offset[0] + spread, 5 + offset[1] - spread, pad, cell);
      }
      if (pos >= 40) {
        const runway = side === "human" ? LUDO_HUMAN_RUNWAY : LUDO_BOT_RUNWAY;
        const [r, c] = runway[Math.min(4, pos - 40)];
        return ludoCellCenter(r, c, pad, cell);
      }
      const [r, c] = LUDO_OUTER_GRID[pos % 40];
      return ludoCellCenter(r, c, pad, cell);
    }

    function ludoPlaneHeading(side, pos) {
      if (pos < 0) return side === "human" ? -Math.PI * 0.25 : Math.PI * 0.75;
      if (pos >= 40 && pos < 45) return side === "human" ? -Math.PI * 0.5 : Math.PI * 0.5;
      if (pos >= 45) return side === "human" ? -Math.PI * 0.5 : Math.PI * 0.5;
      const cur = LUDO_OUTER_GRID[pos % 40];
      const nxt = LUDO_OUTER_GRID[(pos + 1) % 40];
      if (!cur || !nxt) return -Math.PI * 0.5;
      return Math.atan2(nxt[0] - cur[0], nxt[1] - cur[1]);
    }

    function ludoSimulateHumanPreview(fromPos, roll) {
      const steps = [];
      let launched = false;
      let jumped = false;
      let shortcut = false;
      let bounced = false;
      let toProgress = 0;
      if (fromPos < 0) {
        launched = true;
        toProgress = 0;
        steps.push(0);
      } else {
        const raw = fromPos + roll;
        if (raw > 45) {
          bounced = true;
          toProgress = 45 - (raw - 45);
          for (let p = fromPos + 1; p <= 45; p += 1) steps.push(p);
          for (let p = 44; p >= toProgress; p -= 1) steps.push(p);
        } else {
          toProgress = raw;
          for (let p = fromPos + 1; p <= toProgress; p += 1) steps.push(p);
        }
        if (toProgress >= 0 && toProgress < 40) {
          if (toProgress === LUDO_SHORTCUT_FROM) {
            shortcut = true;
            toProgress = LUDO_SHORTCUT_TO;
            steps.push(toProgress);
          } else if (LUDO_JUMP_PROGRESS.has(toProgress)) {
            jumped = true;
            toProgress += 4;
            steps.push(toProgress);
            if (toProgress === LUDO_SHORTCUT_FROM) {
              shortcut = true;
              toProgress = LUDO_SHORTCUT_TO;
              steps.push(toProgress);
            }
          }
        }
      }
      return { toPos: toProgress, steps, launched, jumped, shortcut, bounced };
    }

    function drawStarShape(ctx, cx, cy, outerR, innerR, points = 5) {
      ctx.beginPath();
      for (let i = 0; i < points * 2; i += 1) {
        const r = i % 2 === 0 ? outerR : innerR;
        const angle = (Math.PI / points) * i - Math.PI / 2;
        const x = cx + Math.cos(angle) * r;
        const y = cy + Math.sin(angle) * r;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.closePath();
    }

    function drawChevronArrow(ctx, cx, cy, angle, size, color) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(angle);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(-size * 0.45, -size * 0.55);
      ctx.lineTo(size * 0.4, 0);
      ctx.lineTo(-size * 0.45, size * 0.55);
      ctx.stroke();
      ctx.restore();
    }

    function drawVectorJet(ctx, x, y, radius, angle, side) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      const r = radius * 0.72;
      ctx.beginPath();
      // Sleek swept-wing delta jet silhouette pointing along +X
      ctx.moveTo(r * 1.05, 0);
      ctx.lineTo(r * 0.25, r * 0.24);
      ctx.lineTo(-r * 0.28, r * 0.96);
      ctx.lineTo(-r * 0.58, r * 0.86);
      ctx.lineTo(-r * 0.34, r * 0.22);
      ctx.lineTo(-r * 0.82, r * 0.46);
      ctx.lineTo(-r * 0.96, r * 0.34);
      ctx.lineTo(-r * 0.72, 0);
      ctx.lineTo(-r * 0.96, -r * 0.34);
      ctx.lineTo(-r * 0.82, -r * 0.46);
      ctx.lineTo(-r * 0.34, -r * 0.22);
      ctx.lineTo(-r * 0.58, -r * 0.86);
      ctx.lineTo(-r * 0.28, -r * 0.96);
      ctx.lineTo(r * 0.25, -r * 0.24);
      ctx.closePath();
      ctx.fillStyle = side === "human" ? "#ecfdf5" : "#fffbeb";
      ctx.fill();
      ctx.strokeStyle = side === "human" ? "#064e3b" : "#78350f";
      ctx.lineWidth = 1.25;
      ctx.stroke();
      ctx.restore();
    }

    function drawLudoPlaneToken(ctx, x, y, radius, side, num, isLegal, isHovered, heading, stackCount = 1, lift = 0) {
      ctx.save();
      const drawY = y - lift;

      if (isLegal) {
        ctx.beginPath();
        ctx.arc(x, drawY, radius + (isHovered ? 8.5 : 5.5), 0, Math.PI * 2);
        ctx.strokeStyle = isHovered ? "#ffffff" : "#f5c969";
        ctx.lineWidth = isHovered ? 3.5 : 2.6;
        ctx.shadowColor = "rgba(245, 201, 105, 0.88)";
        ctx.shadowBlur = 14;
        ctx.stroke();
        ctx.shadowBlur = 0;
      }

      // Ground drop shadow (scales subtly with jump elevation)
      ctx.beginPath();
      ctx.ellipse(x + 1.5, y + 4.5, radius * Math.max(0.65, 1 - lift * 0.015), radius * 0.82, 0, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(2, 10, 14, ${Math.max(0.18, 0.44 - lift * 0.012)})`;
      ctx.fill();

      // Glossy enamel fuselage medallion
      const grad = ctx.createRadialGradient(x - radius * 0.32, drawY - radius * 0.35, 2, x, drawY, radius);
      if (side === "human") {
        grad.addColorStop(0, "#6ee7b7");
        grad.addColorStop(0.52, "#10b981");
        grad.addColorStop(1, "#065f46");
      } else {
        grad.addColorStop(0, "#fef08a");
        grad.addColorStop(0.52, "#f59e0b");
        grad.addColorStop(1, "#92400e");
      }
      ctx.beginPath();
      ctx.arc(x, drawY, radius, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.strokeStyle = isHovered ? "#ffffff" : "rgba(255, 255, 255, 0.92)";
      ctx.lineWidth = isHovered ? 2.6 : 2;
      ctx.stroke();

      // Crisp swept-wing jet silhouette rotated along heading
      drawVectorJet(ctx, x, drawY, radius, heading, side);

      // High-contrast aircraft number micro-badge (bottom-right)
      const badgeR = Math.max(7.5, radius * 0.38);
      const bx = x + radius * 0.68;
      const by = drawY + radius * 0.62;
      ctx.beginPath();
      ctx.arc(bx, by, badgeR, 0, Math.PI * 2);
      ctx.fillStyle = side === "human" ? "#042f2e" : "#451a03";
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.font = `800 ${Math.round(badgeR * 1.35)}px "JetBrains Mono", ui-monospace, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(String(num), bx, by + 0.5);

      // Stack badge (top-left) when 2+ friendly planes share a tile
      if (stackCount > 1) {
        const sx = x - radius * 0.68;
        const sy = drawY - radius * 0.62;
        ctx.beginPath();
        ctx.arc(sx, sy, badgeR + 1, 0, Math.PI * 2);
        ctx.fillStyle = "#f5c969";
        ctx.fill();
        ctx.strokeStyle = "#16231d";
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.fillStyle = "#16231d";
        ctx.font = `900 ${Math.round(badgeR * 1.15)}px "JetBrains Mono", ui-monospace, sans-serif`;
        ctx.fillText(`×${stackCount}`, sx, sy + 0.5);
      }

      ctx.restore();
    }

    function drawLudoCanvas() {
      const canvas = document.getElementById("ludoCanvas");
      const room = host.getRoom();
      if (!canvas || room?.game_type !== "ludo") return;
      const ctx = canvas.getContext("2d");
      const size = 720;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const target = Math.round(size * dpr);
      if (canvas.width !== target || canvas.height !== target) {
        canvas.width = target;
        canvas.height = target;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const isLight = host.getTheme() === "light";
      const g = room.game;
      const bName = host.botName ? host.botName() : "Bot";
      const pad = 22;
      const gridSize = size - pad * 2;
      const cell = gridSize / 11;

      ctx.clearRect(0, 0, size, size);

      // Aviation chart backdrop + subtle concentric radar rings
      const bg = ctx.createRadialGradient(size * 0.5, size * 0.48, 36, size * 0.5, size * 0.5, size * 0.72);
      if (isLight) {
        bg.addColorStop(0, "#f7fcf9");
        bg.addColorStop(0.65, "#e6f2ec");
        bg.addColorStop(1, "#d4e6dd");
      } else {
        bg.addColorStop(0, "#152a33");
        bg.addColorStop(0.65, "#0d1b22");
        bg.addColorStop(1, "#071015");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, size, size);

      // Radar concentric rings & axis hairlines
      const [cxMid, cyMid] = ludoCellCenter(5, 5, pad, cell);
      ctx.save();
      ctx.strokeStyle = isLight ? "rgba(18, 92, 66, 0.08)" : "rgba(110, 231, 183, 0.08)";
      ctx.lineWidth = 1;
      [cell * 2.1, cell * 3.6, cell * 5.05].forEach((r) => {
        ctx.beginPath();
        ctx.arc(cxMid, cyMid, r, 0, Math.PI * 2);
        ctx.stroke();
      });
      ctx.restore();

      // Active Corner Hangars (SW Human Emerald, NE Bot Amber) & Decorative Aviation Aprons (NW Radar, SE Legend)
      const drawActiveHangar = (r, c, w, h, color, label, sublabel, active) => {
        const hx = pad + c * cell;
        const hy = pad + r * cell;
        const hw = w * cell;
        const hh = h * cell;
        ctx.save();
        host.roundedRectPath(ctx, hx + 4, hy + 4, hw - 8, hh - 8, 22);
        const hGrad = ctx.createLinearGradient(hx, hy, hx + hw, hy + hh);
        hGrad.addColorStop(0, isLight ? `${color}30` : `${color}28`);
        hGrad.addColorStop(1, isLight ? `${color}12` : `${color}0f`);
        ctx.fillStyle = hGrad;
        ctx.fill();
        if (active) {
          ctx.shadowColor = `${color}80`;
          ctx.shadowBlur = 18;
        }
        ctx.strokeStyle = active ? color : `${color}66`;
        ctx.lineWidth = active ? 2.8 : 1.6;
        ctx.stroke();
        ctx.shadowBlur = 0;

        // Inner runway bezel
        ctx.setLineDash([5, 5]);
        host.roundedRectPath(ctx, hx + 11, hy + 11, hw - 22, hh - 22, 16);
        ctx.strokeStyle = `${color}44`;
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.setLineDash([]);

        // Header strip
        ctx.fillStyle = isLight ? "#12241d" : "#eef8f3";
        ctx.font = '800 13px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(label, hx + hw / 2, hy + 24);
        ctx.fillStyle = isLight ? "rgba(22,35,29,0.62)" : "rgba(226,245,238,0.62)";
        ctx.font = '600 10.5px "PingFang SC", sans-serif';
        ctx.fillText(sublabel, hx + hw / 2, hy + 40);
        ctx.restore();
      };

      const activeTurn = ludoPlaybackActive && ludoPlaybackStep ? ludoPlaybackStep.actor : g?.turn;
      drawActiveHangar(7.15, 0.15, 3.7, 3.7, "#22c58b", "我方翠玉航站", "掷 6 起飞 · 绿道冲线", activeTurn === "human");
      drawActiveHangar(0.15, 7.15, 3.7, 3.7, "#f0b95b", `${bName.slice(0, 6)} 琥珀航站`, "掷 6 起飞 · 金道冲线", activeTurn === "bot");

      // NW Decorative Aviation Compass Rose Apron
      const drawCompassApron = () => {
        const hx = pad + 0.15 * cell;
        const hy = pad + 0.15 * cell;
        const hw = 3.7 * cell;
        const hh = 3.7 * cell;
        const cx = hx + hw / 2;
        const cy = hy + hh / 2 + 6;
        ctx.save();
        host.roundedRectPath(ctx, hx + 4, hy + 4, hw - 8, hh - 8, 22);
        ctx.fillStyle = isLight ? "rgba(56, 189, 248, 0.11)" : "rgba(56, 189, 248, 0.08)";
        ctx.fill();
        ctx.strokeStyle = isLight ? "rgba(56, 189, 248, 0.34)" : "rgba(56, 189, 248, 0.28)";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        ctx.fillStyle = isLight ? "#0369a1" : "#7dd3fc";
        ctx.font = '700 11.5px "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.fillText("顺时针航线罗盘", cx, hy + 24);

        const rOuter = cell * 1.05;
        ctx.beginPath();
        ctx.arc(cx, cy, rOuter, 0, Math.PI * 2);
        ctx.strokeStyle = isLight ? "rgba(3, 105, 161, 0.25)" : "rgba(125, 211, 252, 0.28)";
        ctx.lineWidth = 1.4;
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(cx, cy, rOuter * 0.58, 0, Math.PI * 2);
        ctx.setLineDash([4, 4]);
        ctx.stroke();
        ctx.setLineDash([]);

        // 4-point compass star
        drawStarShape(ctx, cx, cy, rOuter * 0.72, rOuter * 0.2, 4);
        ctx.fillStyle = isLight ? "rgba(56, 189, 248, 0.28)" : "rgba(56, 189, 248, 0.26)";
        ctx.fill();
        ctx.strokeStyle = isLight ? "#0284c7" : "#7dd3fc";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        ctx.fillStyle = isLight ? "#0369a1" : "#bae6fd";
        ctx.font = '800 10.5px "JetBrains Mono", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("N", cx, cy - rOuter - 9);
        ctx.fillText("S", cx, cy + rOuter + 9);
        ctx.fillText("W", cx - rOuter - 10, cy);
        ctx.fillText("E", cx + rOuter + 10, cy);
        ctx.restore();
      };
      drawCompassApron();

      // SE Decorative Flight Rules & Telemetry Apron
      const drawLegendApron = () => {
        const hx = pad + 7.15 * cell;
        const hy = pad + 7.15 * cell;
        const hw = 3.7 * cell;
        const hh = 3.7 * cell;
        const cx = hx + hw / 2;
        ctx.save();
        host.roundedRectPath(ctx, hx + 4, hy + 4, hw - 8, hh - 8, 22);
        ctx.fillStyle = isLight ? "rgba(240, 106, 96, 0.1)" : "rgba(240, 106, 96, 0.08)";
        ctx.fill();
        ctx.strokeStyle = isLight ? "rgba(240, 106, 96, 0.34)" : "rgba(240, 106, 96, 0.28)";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        ctx.fillStyle = isLight ? "#b91c1c" : "#fda4af";
        ctx.font = '800 11.5px "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.fillText("航线战术图例", cx, hy + 26);

        const rows = [
          ["★", "#f59e0b", "星标格 · 触发 +4 连跳"],
          ["⚡", "#22c58b", "虚线航道 · 捷径直飞"],
          ["✈", "#38bdf8", "同格相撞 · 击落返航"],
          ["6", "#f472b6", "掷出 6 点 · 再掷一次"],
        ];
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        rows.forEach(([sym, col, txt], i) => {
          const ry = hy + 56 + i * 38;
          ctx.beginPath();
          ctx.arc(hx + 28, ry, 10, 0, Math.PI * 2);
          ctx.fillStyle = `${col}2e`;
          ctx.fill();
          ctx.strokeStyle = col;
          ctx.lineWidth = 1.3;
          ctx.stroke();
          ctx.fillStyle = isLight ? "#16231d" : "#f8fafc";
          ctx.font = '800 11px "PingFang SC", sans-serif';
          ctx.textAlign = "center";
          ctx.fillText(sym, hx + 28, ry + 0.5);
          ctx.textAlign = "left";
          ctx.fillStyle = isLight ? "#334155" : "#cbd5e1";
          ctx.font = '600 11.5px "PingFang SC", sans-serif';
          ctx.fillText(txt, hx + 46, ry + 0.5);
        });
        ctx.restore();
      };
      drawLegendApron();

      // Hangar parking helipads with subtle slot numbers
      const drawHelipad = ([r, c], idx, col) => {
        const [cx, cy] = ludoCellCenter(r, c, pad, cell);
        ctx.save();
        ctx.beginPath();
        ctx.arc(cx, cy, cell * 0.45, 0, Math.PI * 2);
        ctx.fillStyle = isLight ? "rgba(255,255,255,0.86)" : "rgba(7, 15, 20, 0.72)";
        ctx.fill();
        ctx.strokeStyle = `${col}99`;
        ctx.lineWidth = 1.8;
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(cx, cy, cell * 0.34, 0, Math.PI * 2);
        ctx.setLineDash([3, 3]);
        ctx.strokeStyle = `${col}66`;
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.fillStyle = isLight ? "rgba(22,35,29,0.28)" : "rgba(226,245,238,0.22)";
        ctx.font = '800 12px "JetBrains Mono", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`H${idx + 1}`, cx, cy + 0.5);
        ctx.restore();
      };
      LUDO_HUMAN_HANGAR.forEach((p, idx) => drawHelipad(p, idx, "#22c58b"));
      LUDO_BOT_HANGAR.forEach((p, idx) => drawHelipad(p, idx, "#f0b95b"));

      // Draw 40-cell outer loop with directional chevrons, takeoff pads, star jump pads, and shortcut launchpads
      LUDO_OUTER_GRID.forEach(([r, c], idx) => {
        const x = pad + c * cell + 2.5;
        const y = pad + r * cell + 2.5;
        const s = cell - 5;
        const cx = x + s / 2;
        const cy = y + s / 2;
        const tint = LUDO_COLORS[idx % 4];
        const isStartHuman = idx === 0;
        const isStartBot = idx === 20;
        const isHumanSc = idx === 14;
        const isBotSc = idx === 34;
        const isJumpPad = idx % 4 === 2 && !isHumanSc && !isBotSc;
        const isHumanTurnIn = idx === 39;
        const isBotTurnIn = idx === 19;

        ctx.save();
        host.roundedRectPath(ctx, x, y, s, s, 11);
        const tileGrad = ctx.createLinearGradient(x, y, x, y + s);
        if (isStartHuman) {
          tileGrad.addColorStop(0, isLight ? "rgba(34,197,139,0.45)" : "rgba(34,197,139,0.42)");
          tileGrad.addColorStop(1, isLight ? "rgba(16,185,129,0.22)" : "rgba(6,95,70,0.42)");
        } else if (isStartBot) {
          tileGrad.addColorStop(0, isLight ? "rgba(245,158,11,0.46)" : "rgba(245,158,11,0.4)");
          tileGrad.addColorStop(1, isLight ? "rgba(217,119,6,0.2)" : "rgba(146,64,14,0.4)");
        } else {
          tileGrad.addColorStop(0, isLight ? `${tint}33` : `${tint}2c`);
          tileGrad.addColorStop(1, isLight ? `${tint}1a` : `${tint}14`);
        }
        ctx.fillStyle = tileGrad;
        ctx.fill();
        ctx.strokeStyle = isStartHuman || isHumanSc
          ? "#22c58b"
          : isStartBot || isBotSc
          ? "#f0b95b"
          : `${tint}8c`;
        ctx.lineWidth = (isStartHuman || isStartBot || isHumanSc || isBotSc) ? 2.4 : 1.4;
        ctx.stroke();

        // Subtle inner highlight line
        host.roundedRectPath(ctx, x + 2, y + 2, s - 4, s - 4, 9);
        ctx.strokeStyle = isLight ? "rgba(255,255,255,0.55)" : "rgba(255,255,255,0.08)";
        ctx.lineWidth = 1;
        ctx.stroke();

        if (isStartHuman || isStartBot) {
          ctx.fillStyle = isStartHuman ? (isLight ? "#065f46" : "#a7f3d0") : (isLight ? "#92400e" : "#fef08a");
          ctx.font = '800 11px "PingFang SC", sans-serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText("起飞", cx, cy);
        } else if (isHumanSc || isBotSc) {
          drawStarShape(ctx, cx, cy, s * 0.26, s * 0.12, 5);
          ctx.fillStyle = isHumanSc ? "#22c58b" : "#f59e0b";
          ctx.fill();
          ctx.fillStyle = isLight ? "#0f172a" : "#ffffff";
          ctx.font = '900 9px "PingFang SC", sans-serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText("捷", cx, cy + 0.5);
        } else if (isJumpPad) {
          drawStarShape(ctx, cx, cy, s * 0.24, s * 0.11, 5);
          ctx.fillStyle = isLight ? "rgba(217, 119, 6, 0.35)" : "rgba(245, 201, 105, 0.34)";
          ctx.fill();
          ctx.strokeStyle = isLight ? "#b45309" : "#f5c969";
          ctx.lineWidth = 1.2;
          ctx.stroke();
        } else if (isHumanTurnIn || isBotTurnIn) {
          drawChevronArrow(
            ctx,
            cx,
            cy,
            isHumanTurnIn ? -Math.PI / 2 : Math.PI / 2,
            s * 0.26,
            isHumanTurnIn ? "#22c58b" : "#f59e0b",
          );
        } else if (idx % 2 === 1) {
          // Subtle clockwise track direction chevron
          const nextCell = LUDO_OUTER_GRID[(idx + 1) % 40];
          const ang = Math.atan2(nextCell[0] - r, nextCell[1] - c);
          drawChevronArrow(ctx, cx, cy, ang, s * 0.2, isLight ? "rgba(15,23,42,0.22)" : "rgba(255,255,255,0.22)");
        }
        ctx.restore();
      });

      // Draw illuminated home runways with inward chevrons
      const drawRunway = (coords, color, heading) => {
        coords.forEach(([r, c], stepIdx) => {
          const [cx, cy] = ludoCellCenter(r, c, pad, cell);
          const w = cell * 0.8;
          const h = cell * 0.68;
          ctx.save();
          host.roundedRectPath(ctx, cx - w / 2, cy - h / 2, w, h, 10);
          ctx.fillStyle = isLight ? `${color}3a` : `${color}36`;
          ctx.fill();
          ctx.strokeStyle = color;
          ctx.lineWidth = 1.7;
          ctx.stroke();
          drawChevronArrow(ctx, cx, cy, heading, 8, isLight ? "#16231d" : "#ffffff");
          // Tiny runway progress dot
          ctx.fillStyle = isLight ? "rgba(22,35,29,0.45)" : "rgba(255,255,255,0.55)";
          ctx.font = '700 8.5px "JetBrains Mono", monospace';
          ctx.textAlign = "right";
          ctx.textBaseline = "bottom";
          ctx.fillText(String(stepIdx + 1), cx + w / 2 - 4, cy + h / 2 - 2);
          ctx.restore();
        });
      };
      drawRunway(LUDO_HUMAN_RUNWAY, "#22c58b", -Math.PI / 2);
      drawRunway(LUDO_BOT_RUNWAY, "#f0b95b", Math.PI / 2);

      // Glowing directional shortcut jetstream trails with arrowheads
      const shortcuts = [];
      const rawSc = g?.shortcut_tiles;
      if (rawSc && typeof rawSc === "object" && !Array.isArray(rawSc)) {
        Object.entries(rawSc).forEach(([k, v]) => {
          if (typeof v === "number") shortcuts.push([Number(k), v, "#22c58b"]);
          else if (v && typeof v === "object") {
            const from = Number(v.from ?? v.start ?? k);
            const to = Number(v.to ?? v.end ?? 0);
            shortcuts.push([from, to, k === "bot" ? "#f0b95b" : "#22c58b"]);
          }
        });
      }
      if (!shortcuts.length) {
        shortcuts.push([14, 26, "#22c58b"], [34, 6, "#f0b95b"]);
      }
      shortcuts.forEach(([fromIdx, toIdx, color]) => {
        const p1 = LUDO_OUTER_GRID[((fromIdx % 40) + 40) % 40];
        const p2 = LUDO_OUTER_GRID[((toIdx % 40) + 40) % 40];
        if (!p1 || !p2) return;
        const [x1, y1] = ludoCellCenter(p1[0], p1[1], pad, cell);
        const [x2, y2] = ludoCellCenter(p2[0], p2[1], pad, cell);
        const ang = Math.atan2(y2 - y1, x2 - x1);
        ctx.save();
        ctx.strokeStyle = `${color}40`;
        ctx.lineWidth = 7;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();

        ctx.setLineDash([8, 6]);
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
        ctx.setLineDash([]);

        // Midpoint directional jet chevron
        drawChevronArrow(ctx, (x1 + x2) / 2, (y1 + y2) / 2, ang, 10, color);
        ctx.restore();
      });

      // Central Gilded Finish Star Podium [5, 5]
      const [fx, fy] = ludoCellCenter(5, 5, pad, cell);
      ctx.save();
      ctx.beginPath();
      ctx.arc(fx, fy, cell * 0.62, 0, Math.PI * 2);
      const hubGrad = ctx.createRadialGradient(fx - 4, fy - 4, 4, fx, fy, cell * 0.62);
      hubGrad.addColorStop(0, "#fffbeb");
      hubGrad.addColorStop(0.45, "#f5c969");
      hubGrad.addColorStop(0.85, "#16a36e");
      hubGrad.addColorStop(1, "#064e3b");
      ctx.fillStyle = hubGrad;
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2.5;
      ctx.stroke();
      drawStarShape(ctx, fx, fy, cell * 0.42, cell * 0.2, 5);
      ctx.fillStyle = "rgba(255, 255, 255, 0.24)";
      ctx.fill();
      ctx.fillStyle = "#16231d";
      ctx.font = '900 13px "PingFang SC", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("终点", fx, fy + 0.5);
      ctx.restore();

      // Hover Landing Preview (dashed flight arc + destination halo when hovering legal plane!)
      const legalSet = new Set(Array.isArray(g?.legal_plane_indices) ? g.legal_plane_indices : []);
      const canMove = Boolean(
        room.is_player && room.status === "active" && g && g.phase === "move" && g.turn === "human" && !busyLocal && !ludoPlaybackActive,
      );
      if (canMove && ludoHoverPlane >= 0 && legalSet.has(ludoHoverPlane) && g?.current_roll) {
        const curPos = Number(g.human_planes?.[ludoHoverPlane] ?? -1);
        const sim = ludoSimulateHumanPreview(curPos, Number(g.current_roll));
        const [sx, sy] = ludoPlaneXY("human", curPos, ludoHoverPlane, pad, cell);
        const [tx, ty] = ludoPlaneXY("human", sim.toPos, ludoHoverPlane, pad, cell);
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        const midX = (sx + tx) / 2;
        const midY = (sy + ty) / 2 - Math.min(48, Math.hypot(tx - sx, ty - sy) * 0.24);
        ctx.quadraticCurveTo(midX, midY, tx, ty);
        ctx.setLineDash([6, 5]);
        ctx.strokeStyle = "#6ee7b7";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.beginPath();
        ctx.arc(tx, ty, cell * 0.44, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(34, 197, 139, 0.26)";
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2.4;
        ctx.stroke();

        const previewTag = sim.launched
          ? "起飞"
          : sim.toPos === 45
          ? "冲线!"
          : sim.shortcut
          ? "捷径!"
          : sim.jumped
          ? "连跳!"
          : sim.bounced
          ? "回弹"
          : "落点";
        ctx.fillStyle = "#042f2e";
        host.roundedRectPath(ctx, tx - 22, ty - cell * 0.72, 44, 18, 9);
        ctx.fill();
        ctx.strokeStyle = "#6ee7b7";
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.fillStyle = "#ecfdf5";
        ctx.font = '800 10px "PingFang SC", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(previewTag, tx, ty - cell * 0.72 + 9);
        ctx.restore();
      }

      // Draw active hop wake trail if animating
      if (ludoHopAnim && ludoHopAnim.trail && ludoHopAnim.trail.length > 1) {
        ctx.save();
        ctx.beginPath();
        ludoHopAnim.trail.forEach(([px, py], i) => {
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        });
        ctx.strokeStyle = ludoHopAnim.side === "human" ? "rgba(110, 231, 183, 0.78)" : "rgba(253, 224, 71, 0.78)";
        ctx.lineWidth = 4.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.stroke();
        ctx.restore();
      }

      // Draw planes (using ludoReplayPlanes during staged playback so Bot planes don't teleport)
      ludoClickableTokens = [];
      const tokenRadius = cell * 0.37;
      const botPlanes = (ludoPlaybackActive && ludoReplayPlanes)
        ? ludoReplayPlanes.bot
        : (Array.isArray(g?.bot_planes) ? g.bot_planes : []);
      const humanPlanes = (ludoPlaybackActive && ludoReplayPlanes)
        ? ludoReplayPlanes.human
        : (Array.isArray(g?.human_planes) ? g.human_planes : []);

      // Count same-side stacks on active board tiles
      const countStacks = (planes) => {
        const map = new Map();
        planes.forEach((p) => {
          const n = Number(p);
          if (n >= 0 && n < 45) map.set(n, (map.get(n) || 0) + 1);
        });
        return map;
      };
      const botStacks = countStacks(botPlanes);
      const humanStacks = countStacks(humanPlanes);

      const placed = new Map();
      const placeWithJitter = (x, y) => {
        const key = `${Math.round(x / 6)},${Math.round(y / 6)}`;
        const count = placed.get(key) || 0;
        placed.set(key, count + 1);
        if (count === 0) return [x, y];
        const angle = count * 1.55;
        return [x + Math.cos(angle) * 11, y + Math.sin(angle) * 11];
      };

      // Draw static non-animating planes first, animating plane on top
      botPlanes.forEach((pos, idx) => {
        if (ludoHopAnim && ludoHopAnim.side === "bot" && ludoHopAnim.planeIndex === idx) return;
        const pNum = Number(pos);
        const [bx, by] = placeWithJitter(...ludoPlaneXY("bot", pNum, idx, pad, cell));
        drawLudoPlaneToken(ctx, bx, by, tokenRadius, "bot", idx + 1, false, false, ludoPlaneHeading("bot", pNum), botStacks.get(pNum) || 1, 0);
      });

      humanPlanes.forEach((pos, idx) => {
        if (ludoHopAnim && ludoHopAnim.side === "human" && ludoHopAnim.planeIndex === idx) return;
        const pNum = Number(pos);
        const [hx, hy] = placeWithJitter(...ludoPlaneXY("human", pNum, idx, pad, cell));
        const isLegal = canMove && legalSet.has(idx);
        drawLudoPlaneToken(ctx, hx, hy, tokenRadius, "human", idx + 1, isLegal, isLegal && ludoHoverPlane === idx, ludoPlaneHeading("human", pNum), humanStacks.get(pNum) || 1, 0);
        if (isLegal) {
          ludoClickableTokens.push({ idx, x: hx, y: hy, r: tokenRadius + 10 });
        }
      });

      // Draw currently hopping plane on top with elevation & heading
      if (ludoHopAnim) {
        drawLudoPlaneToken(
          ctx,
          ludoHopAnim.x,
          ludoHopAnim.y,
          tokenRadius * 1.06,
          ludoHopAnim.side,
          ludoHopAnim.planeIndex + 1,
          false,
          false,
          ludoHopAnim.heading,
          1,
          ludoHopAnim.lift,
        );
      }
    }

    function triggerLudoDieSpin(rollVal) {
      const die = document.getElementById("ludoDie");
      renderDiePips(die, rollVal || 6);
      if (!die || host.isLiteEffects?.()) return;
      ludoDieAlt = !ludoDieAlt;
      die.classList.remove("is-rolling-a", "is-rolling-b");
      void die.offsetWidth;
      die.classList.add(ludoDieAlt ? "is-rolling-a" : "is-rolling-b");
    }

    function advanceLudoPlayback() {
      window.clearTimeout(ludoPlaybackTimer);
      if (ludoRafId) {
        window.cancelAnimationFrame(ludoRafId);
        ludoRafId = 0;
      }
      ludoHopAnim = null;

      if (!ludoPlaybackQueue.length) {
        ludoPlaybackActive = false;
        ludoPlaybackStep = null;
        ludoReplayPlanes = null;
        const liveG = host.getRoom()?.game;
        if (liveG) {
          ludoLastLivePlanes = {
            human: (liveG.human_planes || []).map(Number),
            bot: (liveG.bot_planes || []).map(Number),
          };
        }
        renderLudo(true);
        return;
      }

      const ev = ludoPlaybackQueue.shift();
      ludoPlaybackActive = true;
      ludoPlaybackStep = ev;
      const isLite = Boolean(host.isLiteEffects?.());
      const side = ev.actor === "bot" ? "bot" : "human";
      const oppSide = side === "human" ? "bot" : "human";

      if (ev.action === "roll") {
        triggerLudoDieSpin(ev.roll || 6);
        host.SoundFX.dice();
        renderLudo(true);
        const delay = isLite ? (side === "bot" ? 280 : 120) : (side === "bot" ? 560 : 340);
        ludoPlaybackTimer = window.setTimeout(advanceLudoPlayback, delay);
        return;
      }

      if (ev.action === "move") {
        const pIdx = Number(ev.plane_index || 0);
        const fromPos = Number(ev.from_pos ?? -1);
        const toPos = Number(ev.to_pos ?? fromPos);
        const stepList = Array.isArray(ev.steps) && ev.steps.length ? ev.steps.map(Number) : [toPos];

        const commitMove = () => {
          ludoHopAnim = null;
          if (ludoReplayPlanes) {
            ludoReplayPlanes[side][pIdx] = toPos;
            if (Array.isArray(ev.bumped)) {
              ev.bumped.forEach((bIdx) => {
                if (bIdx >= 0 && bIdx < ludoReplayPlanes[oppSide].length) {
                  ludoReplayPlanes[oppSide][bIdx] = -1;
                }
              });
            }
          }
          if (ev.bumped && ev.bumped.length) host.SoundFX.capture();
          else if (ev.finished_plane) host.SoundFX.win();
          else if (ev.shortcut || ev.jumped) host.SoundFX.chime();
          else host.SoundFX.wood();
          renderLudo(true);
          ludoPlaybackTimer = window.setTimeout(advanceLudoPlayback, isLite ? 260 : 340);
        };

        if (isLite) {
          renderLudo(true);
          commitMove();
          return;
        }

        // Smooth hop animation along ev.steps
        const pad = 22;
        const cell = (720 - pad * 2) / 11;
        const waypoints = [ludoPlaneXY(side, fromPos, pIdx, pad, cell)];
        stepList.forEach((pos) => waypoints.push(ludoPlaneXY(side, pos, pIdx, pad, cell)));
        const segCount = Math.max(1, waypoints.length - 1);
        const perSegMs = Math.max(95, Math.min(180, Math.round(780 / segCount)));
        const totalMs = segCount * perSegMs;
        const startTs = window.performance.now();

        renderLudo(true);
        const tick = (now) => {
          const elapsed = now - startTs;
          const progress = Math.min(1, elapsed / totalMs);
          const scaled = progress * segCount;
          const segIdx = Math.min(segCount - 1, Math.floor(scaled));
          const localT = Math.min(1, scaled - segIdx);
          const [x0, y0] = waypoints[segIdx];
          const [x1, y1] = waypoints[segIdx + 1];
          const easeT = localT < 0.5 ? 2 * localT * localT : 1 - Math.pow(-2 * localT + 2, 2) / 2;
          const curX = x0 + (x1 - x0) * easeT;
          const curY = y0 + (y1 - y0) * easeT;
          const dist = Math.hypot(x1 - x0, y1 - y0);
          const arcHeight = dist > cell * 2.2 ? 32 : 16;
          const lift = Math.sin(localT * Math.PI) * arcHeight;
          const heading = dist > 2 ? Math.atan2(y1 - y0, x1 - x0) : ludoPlaneHeading(side, toPos);

          ludoHopAnim = {
            side,
            planeIndex: pIdx,
            x: curX,
            y: curY,
            lift,
            heading,
            trail: [...waypoints.slice(0, segIdx + 1), [curX, curY]],
          };
          drawLudoCanvas();

          if (progress < 1) {
            ludoRafId = window.requestAnimationFrame(tick);
          } else {
            ludoRafId = 0;
            commitMove();
          }
        };
        ludoRafId = window.requestAnimationFrame(tick);
        return;
      }

      // Unknown event type fallback
      renderLudo(true);
      ludoPlaybackTimer = window.setTimeout(advanceLudoPlayback, 200);
    }

    function enqueueLudoEventsFromGame(room, g) {
      if (!room || !g) return;
      const hist = Array.isArray(g.history) ? g.history : [];
      if (ludoRoomId !== room.room_id || (ludoHydrated && hist.length < ludoPrevHistory.length && hist.length === 0)) {
        resetLudoPlayback();
        ludoRoomId = room.room_id;
      }
      if (!ludoHydrated) {
        ludoHydrated = true;
        ludoPrevHistory = hist.slice();
        ludoLastLivePlanes = {
          human: (g.human_planes || []).map(Number),
          bot: (g.bot_planes || []).map(Number),
        };
        return;
      }

      const fresh = extractNewEvents(ludoPrevHistory, hist);
      ludoPrevHistory = hist.slice();
      if (!fresh.length) {
        if (!ludoPlaybackActive) {
          ludoLastLivePlanes = {
            human: (g.human_planes || []).map(Number),
            bot: (g.bot_planes || []).map(Number),
          };
        }
        return;
      }

      const actionable = fresh.filter((e) => e && (e.action === "roll" || e.action === "move"));
      if (!actionable.length) return;

      // Skip queueing single human roll (immediate crisp die spin instead of locking UI!)
      if (actionable.length === 1 && actionable[0].actor === "human" && actionable[0].action === "roll" && !actionable[0].auto_passed) {
        triggerLudoDieSpin(actionable[0].roll || 6);
        ludoLastLivePlanes = {
          human: (g.human_planes || []).map(Number),
          bot: (g.bot_planes || []).map(Number),
        };
        return;
      }

      if (!ludoPlaybackActive) {
        const base = ludoLastLivePlanes || {
          human: (g.human_planes || []).map(Number),
          bot: (g.bot_planes || []).map(Number),
        };
        ludoReplayPlanes = {
          human: base.human.slice(),
          bot: base.bot.slice(),
        };
      }
      actionable.forEach((ev) => ludoPlaybackQueue.push(ev));
      if (!ludoPlaybackActive) {
        advanceLudoPlayback();
      }
    }

    function renderLudo(fromPlayback = false) {
      const room = host.getRoom();
      if (room?.game_type !== "ludo") return;
      const g = room.game;
      if (!fromPlayback && g) {
        enqueueLudoEventsFromGame(room, g);
      }

      const bName = host.botName ? host.botName() : "Bot";
      const perSide = Number(g?.planes_per_side || 2);
      const hPlanes = (ludoPlaybackActive && ludoReplayPlanes) ? ludoReplayPlanes.human : (g?.human_planes || []);
      const bPlanes = (ludoPlaybackActive && ludoReplayPlanes) ? ludoReplayPlanes.bot : (g?.bot_planes || []);
      const hDone = hPlanes.filter((p) => Number(p) >= 45).length;
      const bDone = bPlanes.filter((p) => Number(p) >= 45).length;

      document.getElementById("ludoHumanProgress").textContent = `我方抵达 ${hDone}/${perSide}`;
      document.getElementById("ludoBotProgress").textContent = `${bName} 抵达 ${bDone}/${perSide}`;
      const shownRoll = (ludoPlaybackActive && ludoPlaybackStep?.roll) ? ludoPlaybackStep.roll : (g?.current_roll || 6);
      renderDiePips(document.getElementById("ludoDie"), shownRoll);

      const canRoll = Boolean(
        room.is_player && room.status === "active" && g && !g.finished && g.phase === "roll" && g.turn === "human" && !busyLocal && !ludoPlaybackActive,
      );
      const canMove = Boolean(
        room.is_player && room.status === "active" && g && !g.finished && g.phase === "move" && g.turn === "human" && !busyLocal && !ludoPlaybackActive,
      );

      document.getElementById("ludoPromptTitle").textContent = !g
        ? "等待开局起飞"
        : ludoPlaybackActive && ludoPlaybackStep
        ? (ludoPlaybackStep.actor === "bot" ? `${bName} 航线执行中…` : "我方战机飞行中…")
        : g.finished
        ? (g.winner === "human" ? "全部战机凯旋 · 获胜！" : `${bName} 率先完成全机着陆`)
        : g.phase === "move" && g.turn === "human"
        ? `掷出 ${g.current_roll} 点 · 请选择要移动的飞机`
        : g.turn === "human"
        ? "轮到你掷骰起飞"
        : `${bName} 飞行中…`;

      const shownEv = (ludoPlaybackActive && ludoPlaybackStep) ? ludoPlaybackStep : g?.last_event;
      document.getElementById("ludoEventLine").textContent = formatLudoEvent(
        shownEv,
        "掷出 6 点可起飞并再掷一次，踩中星标格连跳 +4 格！",
        bName,
      );

      const rollBtn = document.getElementById("ludoRollAction");
      rollBtn.disabled = !canRoll;
      document.getElementById("ludoRollLabel").textContent = ludoPlaybackActive
        ? "飞行演播中…"
        : canMove
        ? `已掷出 ${g.current_roll} 点`
        : "掷骰子";

      const planeBtns = document.getElementById("ludoPlaneButtons");
      planeBtns.replaceChildren();
      if (canMove && Array.isArray(g?.legal_plane_indices)) {
        g.legal_plane_indices.forEach((pIdx) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "ludo-plane-btn";
          const pos = Number(g.human_planes?.[pIdx] ?? -1);
          btn.textContent = pos < 0 ? `✈${pIdx + 1} 起飞` : `移动 ✈${pIdx + 1}`;
          btn.addEventListener("pointerenter", () => {
            ludoHoverPlane = pIdx;
            drawLudoCanvas();
          });
          btn.addEventListener("pointerleave", () => {
            if (ludoHoverPlane === pIdx) {
              ludoHoverPlane = -1;
              drawLudoCanvas();
            }
          });
          btn.addEventListener("click", () => ludoAction({ action: "move", plane_index: pIdx }));
          planeBtns.appendChild(btn);
        });
      }

      drawLudoCanvas();
    }

    async function ludoAction(payload) {
      const room = host.getRoom();
      if (room?.game_type !== "ludo" || ludoPlaybackActive) return;
      if (payload.action === "roll") host.SoundFX.dice();
      else host.SoundFX.wood();
      await postGameAction("ludo/action", payload, "飞行棋操作失败");
    }

    /* ======================================================================
       Game 16: 骗子酒馆 (Liar's Bar 1v1)
       ====================================================================== */
    function renderLiarsBar() {
      const room = host.getRoom();
      if (room?.game_type !== "liars_bar") return;
      const g = room.game;
      const phase = g?.phase || "playing";
      const targetRank = String(g?.target_rank || "Q");
      const maxChambers = Number(g?.max_chambers || 6);
      const hTrigs = Number(g?.human_triggers || 0);
      const bTrigs = Number(g?.bot_triggers || 0);
      const pileCount = Number(g?.pile_count || 0);
      const hHand = Array.isArray(g?.human_hand) ? g.human_hand : [];

      // Clear selection if hand changed
      const sig = JSON.stringify(hHand) + `:${g?.round_number || 1}:${phase}`;
      if (sig !== lbHandSignature) {
        lbHandSignature = sig;
        lbSelectedIndices = [];
      }

      document.getElementById("lbRoundPill").textContent = `第 ${g?.round_number || 1} 轮`;
      document.getElementById("lbPilePill").textContent = `牌堆 ${pileCount} 张`;
      document.getElementById("lbTargetRank").textContent = targetRank;
      document.getElementById("lbBotCountBadge").textContent = `手牌 ${g?.bot_card_count ?? 0} 张`;
      document.getElementById("lbHumanCountBadge").textContent = `手牌 ${g?.human_card_count ?? hHand.length} 张`;

      const canAct = Boolean(room.is_player && room.status === "active" && g && !g.finished && phase === "playing" && g.turn === "human" && !busyLocal);
      const inReveal = Boolean(g && phase === "reveal" && !g.finished);

      const renderKey = JSON.stringify({
        phase, targetRank, hTrigs, bTrigs, pileCount, hHand,
        sel: lbSelectedIndices,
        lastPlay: g?.last_play || null,
        lastRev: g?.last_reveal || null,
        hist: g?.history || [],
        canAct, inReveal,
        fin: Boolean(g?.finished),
        win: g?.winner || "",
        isPlayer: room.is_player,
      });

      if (renderKey !== lastLbKey) {
        lastLbKey = renderKey;

        const fillChambers = (elId, pulls, lost) => {
          const el = document.getElementById(elId);
          el.replaceChildren();
          for (let i = 0; i < maxChambers; i += 1) {
            const pip = document.createElement("span");
            const isLethal = lost && i === Math.max(0, pulls - 1);
            pip.className = `lb-chamber-pip${isLethal ? " is-lethal" : i < pulls ? " is-pulled" : ""}`;
            pip.textContent = isLethal ? "!" : `${i + 1}`;
            el.appendChild(pip);
          }
        };
        fillChambers("lbBotChambers", bTrigs, Boolean(g?.finished && g.winner === "human"));
        fillChambers("lbHumanChambers", hTrigs, Boolean(g?.finished && g.winner === "bot"));

        // Center face-down pile fan
        const pileEl = document.getElementById("lbPileFan");
        pileEl.replaceChildren();
        const showCards = Math.min(8, pileCount);
        for (let i = 0; i < showCards; i += 1) {
          const c = document.createElement("span");
          c.className = "lb-pile-card";
          pileEl.appendChild(c);
        }

        // Center banner
        const lp = g?.last_play;
        const banner = document.getElementById("lbLastPlayBanner");
        if (!g) banner.textContent = "点击右侧「开始新一局」进入骗子酒馆。";
        else if (lp) {
          const who = lp.actor === "human" ? "你" : "Bot";
          const cnt = Number(lp.count || lp.card_count || 1);
          banner.textContent = `${who}暗出了 ${cnt} 张「${targetRank}」`;
        } else {
          banner.textContent = g.turn === "human" ? `轮到你先手暗出 1–3 张「${targetRank}」` : "Bot 正在出牌…";
        }

        // Reveal banner & cards
        const revBanner = document.getElementById("lbRevealBanner");
        const revCardsBox = document.getElementById("lbRevealedCards");
        const rev = (phase === "reveal" || g?.finished) ? g?.last_reveal : null;
        if (rev) {
          revBanner.hidden = false;
          const caller = (rev.challenger || rev.caller) === "human" ? "你" : "Bot";
          const loser = rev.loser === "human" ? "你" : "Bot";
          const wasLie = rev.was_bluff ?? rev.was_lie ?? rev.is_liar;
          const hitText = rev.triggered_lethal || rev.lethal ? "触发实弹，对决结束！" : "空弹惊险过关！";
          revBanner.textContent = `${caller}喊骗子！${wasLie ? "抓包成功，果然在撒谎！" : "全是真牌，质疑失误！"} ${loser}扣动命运转轮：${hitText}`;
          const cards = Array.isArray(rev.played_cards || rev.cards || rev.revealed_cards)
            ? (rev.played_cards || rev.cards || rev.revealed_cards)
            : [];
          revCardsBox.hidden = cards.length === 0;
          revCardsBox.replaceChildren();
          cards.forEach((raw) => {
            const p = parseCardObj(raw);
            const isValid = p.isJoker || p.rank.toUpperCase() === targetRank.toUpperCase();
            const cardEl = document.createElement("div");
            cardEl.className = `lb-play-card${p.isJoker ? " is-joker" : ""} ${isValid ? "is-truth" : "is-lie"}`;
            const rk = document.createElement("span");
            rk.className = "card-rank";
            rk.textContent = p.isJoker ? "★" : p.rank;
            const sub = document.createElement("span");
            sub.className = "card-sub";
            sub.textContent = p.isJoker ? "JOKER" : (isValid ? "真牌" : "虚张");
            cardEl.append(rk, sub);
            revCardsBox.appendChild(cardEl);
          });
        } else {
          revBanner.hidden = true;
          revCardsBox.hidden = true;
        }

        // Interactive human hand
        const handEl = document.getElementById("lbHumanHand");
        handEl.replaceChildren();
        if (!hHand.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = room.is_player ? "当前手牌为空" : "玩家手牌已保密";
          handEl.appendChild(empty);
        } else {
          hHand.forEach((raw, idx) => {
            const p = parseCardObj(raw);
            const selected = lbSelectedIndices.includes(idx);
            const isMatch = p.isJoker || p.rank.toUpperCase() === targetRank.toUpperCase();
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = `lb-play-card${p.isJoker ? " is-joker" : ""}${isMatch ? " is-match" : ""}${selected ? " is-selected" : ""}`;
            btn.disabled = !canAct;
            btn.setAttribute("aria-pressed", selected ? "true" : "false");
            const rk = document.createElement("span");
            rk.className = "card-rank";
            rk.textContent = p.isJoker ? "★" : p.rank;
            const sub = document.createElement("span");
            sub.className = "card-sub";
            sub.textContent = p.isJoker ? "万能" : (isMatch ? "目标" : "暗牌");
            btn.append(rk, sub);
            btn.addEventListener("click", () => {
              if (lbSelectedIndices.includes(idx)) {
                lbSelectedIndices = lbSelectedIndices.filter((i) => i !== idx);
              } else if (lbSelectedIndices.length < 3) {
                lbSelectedIndices = [...lbSelectedIndices, idx].sort((a, b) => a - b);
              } else {
                host.showToast("每次最多暗出 3 张牌");
                return;
              }
              host.SoundFX.card();
              lastLbKey = "";
              renderLiarsBar();
            });
            handEl.appendChild(btn);
          });
        }

        // History strip
        const histEl = document.getElementById("lbHistory");
        histEl.replaceChildren();
        const hist = Array.isArray(g?.history) ? g.history.slice(-8) : [];
        if (!hist.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "出牌与质疑记录将显示在此";
          histEl.appendChild(empty);
        } else {
          hist.forEach((h) => {
            const chip = document.createElement("span");
            chip.className = `v4-chip-event ${h?.actor || h?.challenger || ""}`;
            chip.textContent = formatLbEvent(h);
            histEl.appendChild(chip);
          });
        }
      }

      document.getElementById("lbSelectedHint").textContent = `已选 ${lbSelectedIndices.length} / 3 张`;
      const playBtn = document.getElementById("lbPlayAction");
      const callBtn = document.getElementById("lbCallLiarAction");
      const nextBtn = document.getElementById("lbNextRoundAction");
      playBtn.hidden = inReveal;
      callBtn.hidden = inReveal;
      nextBtn.hidden = !inReveal;
      document.getElementById("lbPlayLabel").textContent = `暗出牌 (${lbSelectedIndices.length})`;
      playBtn.disabled = !canAct || lbSelectedIndices.length < 1;
      callBtn.disabled = !canAct || !g?.last_play || g.last_play.actor === "human";
      nextBtn.disabled = !room.is_player || busyLocal;
    }

    async function liarsBarAction(payload) {
      const room = host.getRoom();
      if (room?.game_type !== "liars_bar") return;
      if (payload.action === "call_liar") host.SoundFX.capture();
      else host.SoundFX.card();
      const res = await postGameAction("liars_bar/action", payload, "酒馆操作失败");
      if (res && payload.action === "play") lbSelectedIndices = [];
    }

    /* ======================================================================
       Game 17: 抽鬼牌 (Old Maid 1v1)
       ====================================================================== */
    function renderOldMaid() {
      const room = host.getRoom();
      if (room?.game_type !== "old_maid") return;
      const g = room.game;
      const bCount = Math.max(0, Number(g?.bot_card_count || 0));
      const hHand = Array.isArray(g?.human_hand) ? g.human_hand : [];
      const hCount = Number(g?.human_card_count ?? hHand.length);
      const pairs = Number(g?.pairs_discarded || 0);
      const canDraw = Boolean(room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && bCount > 0 && !busyLocal);

      document.getElementById("omPairsPill").textContent = `已消 ${pairs} 对`;
      document.getElementById("omTurnPill").textContent = !g
        ? "等待开局"
        : g.finished
        ? (g.winner === "human" ? "成功脱手！" : "抱鬼落败")
        : g.turn === "human" ? "轮到你抽牌" : "Bot 抽牌中";
      document.getElementById("omBotCount").textContent = `${bCount} 张`;
      document.getElementById("omHumanCount").textContent = `${hCount} 张`;
      document.getElementById("omTeaseText").textContent = g?.bot_tease
        || (g?.finished
          ? (g.winner === "human" ? "可恶，鬼牌竟然全留在我的手里了！" : "嘻嘻，鬼牌稳稳落进你手里啦！")
          : "挑一张吧，别被我的表情骗到哦～");
      document.getElementById("omEventStrip").textContent = formatOmEvent(
        g?.last_event,
        "点击上方 Bot 暗牌抽取，抽到同点数自动配对消除！",
      );
      document.getElementById("omShuffleAction").disabled = !(
        room.is_player && room.status === "active" && g && !g.finished && hHand.length > 1 && !busyLocal
      );

      const renderKey = JSON.stringify({
        bCount, hHand, pairs, canDraw,
        hist: g?.history || [],
        isPlayer: room.is_player,
      });
      if (renderKey === lastOmKey) return;
      lastOmKey = renderKey;

      const botFan = document.getElementById("omBotFan");
      botFan.replaceChildren();
      if (bCount === 0) {
        const empty = document.createElement("span");
        empty.className = "tq-tag-empty";
        empty.textContent = "Bot 手牌已清空";
        botFan.appendChild(empty);
      } else {
        for (let i = 0; i < bCount; i += 1) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "om-back-card";
          btn.disabled = !canDraw;
          btn.textContent = `${i + 1}`;
          btn.setAttribute("aria-label", `抽取 Bot 第 ${i + 1} 张暗牌`);
          btn.addEventListener("click", () => oldMaidAction({ action: "draw", slot_index: i }));
          botFan.appendChild(btn);
        }
      }

      const humanHandEl = document.getElementById("omHumanHand");
      humanHandEl.replaceChildren();
      if (!hHand.length) {
        const empty = document.createElement("span");
        empty.className = "tq-tag-empty";
        empty.textContent = room.is_player ? "你已成功清空全部手牌！" : "玩家手牌已保密";
        humanHandEl.appendChild(empty);
      } else {
        hHand.forEach((raw) => {
          const p = parseCardObj(raw);
          const card = document.createElement("div");
          card.className = `om-face-card${p.isGhost ? " is-ghost" : p.isRed ? " is-red" : ""}`;
          const rk = document.createElement("strong");
          rk.textContent = p.rank;
          const sub = document.createElement("span");
          sub.textContent = p.isGhost ? "鬼牌" : (p.suit || "✦");
          card.append(rk, sub);
          humanHandEl.appendChild(card);
        });
      }

      const histEl = document.getElementById("omHistory");
      histEl.replaceChildren();
      const hist = Array.isArray(g?.history) ? g.history.slice(-8) : [];
      if (!hist.length) {
        const empty = document.createElement("span");
        empty.className = "tq-tag-empty";
        empty.textContent = "抽牌与消对记录将显示在此";
        histEl.appendChild(empty);
      } else {
        hist.forEach((h) => {
          const chip = document.createElement("span");
          chip.className = `v4-chip-event ${h?.actor || ""}`;
          chip.textContent = formatOmEvent(h);
          histEl.appendChild(chip);
        });
      }
    }

    async function oldMaidAction(payload) {
      const room = host.getRoom();
      if (room?.game_type !== "old_maid") return;
      host.SoundFX.card();
      await postGameAction("old_maid/action", payload, "抽鬼牌操作失败");
    }

    /* ======================================================================
       Game 18: 空白自定义冒险棋 (Custom Board 1v1 — Paced Turns & Event Lock)
       ====================================================================== */
    function effectShortLabel(effect, value) {
      if (!effect || effect === "none") return "";
      if (effect === "forward") return `+${Math.abs(Number(value || 1))}`;
      if (effect === "back") return `-${Math.abs(Number(value || 1))}`;
      return CB_EFFECT_LABELS[effect] || effect;
    }

    function triggerCbDieSpin(rollVal) {
      const die = document.getElementById("cbDie");
      renderDiePips(die, rollVal || 6);
      if (!die || host.isLiteEffects?.()) return;
      cbDieAlt = !cbDieAlt;
      die.classList.remove("is-rolling-a", "is-rolling-b");
      void die.offsetWidth;
      die.classList.add(cbDieAlt ? "is-rolling-a" : "is-rolling-b");
    }

    function startCbHopSequence(ev) {
      window.clearTimeout(cbHopTimer);
      cbHopTimer = 0;
      cbHopCell = -1;
      if (!ev || !ev.roll || host.isLiteEffects?.()) return;
      const fromPos = Number(ev.from_pos ?? 0);
      const landedPos = Number(ev.landed_pos ?? ev.final_pos ?? fromPos);
      const finalPos = Number(ev.final_pos ?? landedPos);
      const path = [];
      const dir1 = landedPos >= fromPos ? 1 : -1;
      for (let p = fromPos + dir1; dir1 > 0 ? p <= landedPos : p >= landedPos; p += dir1) {
        path.push(p);
      }
      if (finalPos !== landedPos) {
        path.push(finalPos);
      }
      if (!path.length) return;
      let step = 0;
      const tick = () => {
        if (step >= path.length) {
          cbHopCell = -1;
          lastCbKey = "";
          renderCustomBoard();
          return;
        }
        cbHopCell = path[step];
        step += 1;
        lastCbKey = "";
        renderCustomBoard();
        cbHopTimer = window.setTimeout(tick, 130);
      };
      tick();
    }

    function renderCustomBoard() {
      const room = host.getRoom();
      if (room?.game_type !== "custom_board") return;
      const g = room.game;
      const bName = host.botName ? host.botName() : "Bot";
      const cells = Array.isArray(g?.cells) ? g.cells : [];
      const size = Number(g?.board_size || cells.length || 28);
      const hPos = Number(g?.human_pos || 0);
      const bPos = Number(g?.bot_pos || 0);
      const turnPhase = g?.finished
        ? "finished"
        : String(g?.turn_phase || (g?.turn === "bot" ? "bot_roll" : "human_roll"));
      const canPlayerAct = Boolean(room.is_player && room.status === "active" && g && !g.finished && !busyLocal);

      // Detect newly arrived roll event -> spin mini die & hop cell highlight
      const evSig = g?.last_event
        ? `${room.room_id}:${g.last_event.at || ""}:${g.last_event.actor || ""}:${g.last_event.roll || 0}:${g.last_event.final_pos ?? ""}`
        : "";
      if (evSig && evSig !== cbLastEventSig) {
        const hadPrev = Boolean(cbLastEventSig);
        cbLastEventSig = evSig;
        if (hadPrev && g?.last_event?.roll) {
          triggerCbDieSpin(g.last_event.roll);
          startCbHopSequence(g.last_event);
        }
      }
      renderDiePips(document.getElementById("cbDie"), g?.last_event?.roll || 6);

      document.getElementById("cbTemplateTitle").textContent = g?.template_name || "温馨日常模板";
      document.getElementById("cbPosPill").textContent = `我 ${hPos + 1}/${size} · ${bName} ${bPos + 1}/${size}`;
      const botLegend = document.getElementById("cbBotLegendLabel");
      if (botLegend) botLegend.textContent = bName;
      document.getElementById("cbSkipNote").textContent = g?.human_skip
        ? "你下回合将休息一次"
        : g?.bot_skip ? `${bName} 下回合休息一次` : "";

      const phasePill = document.getElementById("cbPhasePill");
      if (phasePill) {
        const phaseMap = {
          human_roll: ["轮到你掷骰", "is-jade"],
          human_tile_event: ["等待确认互动", "is-gold"],
          bot_roll: [`${bName} 准备掷骰`, "is-gold"],
          bot_tile_event: [`${bName} 互动进行中`, "is-gold"],
          finished: ["冒险已结束", "is-jade"],
        };
        const [label, cls] = phaseMap[turnPhase] || ["进行中", "is-jade"];
        phasePill.textContent = label;
        phasePill.className = `v7-chip-pill ${cls}`;
      }

      const curCell = cells[hPos] || null;
      document.getElementById("cbEventBadge").textContent = g?.last_event?.roll
        ? `${actorName(g.last_event.actor, bName)}掷 ${g.last_event.roll} 点`
        : (curCell?.title || `第 ${hPos + 1} 格`);
      const promptObj = g?.pending_prompt && typeof g.pending_prompt === "object" ? g.pending_prompt : null;
      const promptFallback = typeof g?.pending_prompt === "string"
        ? g.pending_prompt
        : (promptObj?.text || promptObj?.title || "");
      document.getElementById("cbEventText").textContent = !g
        ? "点击右侧「开始新一局」即可开启冒险棋，随时点击右上角 DIY 任意格子！"
        : g.finished
        ? (g.winner === "human" ? "恭喜率先抵达终点！可生成战报卡或再来一局。" : `${bName} 抢先冲线抵达终点啦！`)
        : formatCbEvent(g.last_event, promptFallback || curCell?.text || "掷骰前进，解锁每一格的专属互动！", bName);

      // Interactive Tile-Event Lock Card (human_tile_event / bot_tile_event)
      const eventCard = document.getElementById("cbEventCard");
      const inTileEvent = Boolean(g && !g.finished && (turnPhase === "human_tile_event" || turnPhase === "bot_tile_event"));
      if (eventCard) {
        eventCard.hidden = !inTileEvent;
        if (inTileEvent) {
          const evActor = promptObj?.actor || (turnPhase === "bot_tile_event" ? "bot" : "human");
          const cellIdx = Number(promptObj?.cell_index ?? (evActor === "bot" ? bPos : hPos));
          const cellRef = cells[cellIdx] || {};
          document.getElementById("cbEventCardActor").textContent = evActor === "bot" ? `${bName} 触发互动` : "你触发了互动";
          document.getElementById("cbEventCardActor").className = `v7-chip-pill ${evActor === "bot" ? "is-gold" : "is-jade"}`;
          document.getElementById("cbEventCardTitle").textContent = promptObj?.title || cellRef.title || "格子互动";
          document.getElementById("cbEventCardCell").textContent = `第 ${cellIdx + 1} 格`;
          document.getElementById("cbEventCardText").textContent = promptObj?.text || cellRef.text || "完成互动后点击下方确认继续冒险！";

          const statusEl = document.getElementById("cbEventCardStatus");
          const jumpBtn = document.getElementById("cbJumpChatBtn");
          const ackBtn = document.getElementById("cbAckEventBtn");
          const ackLabel = document.getElementById("cbAckEventLabel");
          const skipBtn = document.getElementById("cbSkipEventBtn");
          const canAck = g.can_ack !== false;

          if (turnPhase === "bot_tile_event") {
            if (g.prompt_replied) {
              statusEl.className = "cb-event-card-status is-ready";
              statusEl.textContent = `✓ ${bName} 已在聊天室完成回应！点击下方确认进入下一回合。`;
              jumpBtn.hidden = true;
            } else if (g.awaiting_bot_reply) {
              statusEl.className = "cb-event-card-status is-waiting";
              statusEl.textContent = `${bName} 正在聊天室输入回应… 请稍候片刻（也可直接跳过事件）`;
              jumpBtn.hidden = true;
            } else if (g.bot_reply_error) {
              statusEl.className = "cb-event-card-status is-warn";
              statusEl.textContent = `⚠️ ${g.bot_reply_error}（可在聊天室提醒 ${bName}，或点击「跳过事件」）`;
              jumpBtn.hidden = false;
            } else {
              statusEl.className = "cb-event-card-status is-waiting";
              statusEl.textContent = g.ack_block_reason || `等待 ${bName} 在聊天室回应后即可确认继续`;
              jumpBtn.hidden = false;
            }
            ackLabel.textContent = canAck ? "确认完成 · 继续" : `等待 ${bName} 回应…`;
          } else {
            if (g.prompt_replied) {
              statusEl.className = "cb-event-card-status is-ready";
              statusEl.textContent = "✓ 你已在聊天室完成回应！点击「确认完成 · 继续」进入下一回合。";
              jumpBtn.hidden = true;
            } else {
              statusEl.className = "cb-event-card-status is-info";
              statusEl.textContent = "可在右侧聊天室回复互动内容，完成后点击下方确认进入下一回合。";
              jumpBtn.hidden = false;
            }
            ackLabel.textContent = canAck ? "确认完成 · 继续" : (g.ack_block_reason || "请先完成互动");
          }
          ackBtn.disabled = !canPlayerAct || !canAck;
          skipBtn.disabled = !canPlayerAct;
        }
      }

      // Paced Auto bot_roll scheduler + manual fallback button
      const botRollBtn = document.getElementById("cbBotRollAction");
      const botRollLabel = document.getElementById("cbBotRollLabel");
      const rollBtn = document.getElementById("cbRollAction");
      const rollLabel = document.getElementById("cbRollLabel");

      const canHumanRoll = canPlayerAct && turnPhase === "human_roll";
      const inBotRoll = Boolean(g && !g.finished && turnPhase === "bot_roll");
      if (botRollBtn) {
        botRollBtn.hidden = !(inBotRoll && room.is_player);
        botRollBtn.disabled = !canPlayerAct || !inBotRoll;
      }
      if (botRollLabel) botRollLabel.textContent = `立即让 ${bName} 掷骰`;

      rollBtn.disabled = !canHumanRoll;
      rollLabel.textContent = g?.finished
        ? "本局已结束"
        : turnPhase === "human_tile_event" || turnPhase === "bot_tile_event"
        ? "请先处理互动卡"
        : inBotRoll
        ? `${bName} 掷骰中…`
        : "掷骰前进";
      const allowCbEdit = g?.allow_custom_edit !== false;
      const studioBtn = document.getElementById("cbOpenStudioBtn");
      studioBtn.disabled = !g || !allowCbEdit;
      studioBtn.title = allowCbEdit
        ? "编辑棋盘格子与导入导出模板"
        : "当前群聊房间仅开放内置温馨日常模板（私聊或管理员开启配置后可 DIY）";

      if (inBotRoll && canPlayerAct) {
        const autoKey = `${room.room_id}:${g.event_id ?? 0}:${(g.history || []).length}:${hPos}:${bPos}`;
        if (cbAutoBotRollKey !== autoKey) {
          cbAutoBotRollKey = autoKey;
          window.clearTimeout(cbAutoBotRollTimer);
          const delayMs = host.isLiteEffects?.() ? 480 : 920;
          cbAutoBotRollTimer = window.setTimeout(() => {
            cbAutoBotRollTimer = 0;
            const curRoom = host.getRoom();
            if (
              curRoom?.game_type === "custom_board"
              && curRoom.is_player
              && curRoom.status === "active"
              && !curRoom.game?.finished
              && curRoom.game?.turn_phase === "bot_roll"
              && !busyLocal
            ) {
              host.SoundFX.dice();
              postGameAction("custom_board/action", { action: "bot_roll" }, `${bName} 掷骰失败`);
            }
          }, delayMs);
        }
      } else {
        window.clearTimeout(cbAutoBotRollTimer);
        cbAutoBotRollTimer = 0;
        if (!inBotRoll) cbAutoBotRollKey = "";
      }

      const activeEventCell = inTileEvent
        ? Number(promptObj?.cell_index ?? (turnPhase === "bot_tile_event" ? bPos : hPos))
        : -1;
      const key = JSON.stringify({
        cells, hPos, bPos, canHumanRoll,
        fin: Boolean(g?.finished),
        isPlayer: room.is_player,
        cbHopCell,
        activeEventCell,
      });
      if (key === lastCbKey) return;
      lastCbKey = key;

      const grid = document.getElementById("cbBoardGrid");
      grid.replaceChildren();
      cells.forEach((cell, idx) => {
        const ef = String(cell?.effect || "none");
        const el = document.createElement("button");
        el.type = "button";
        const isStart = idx === 0;
        const isFinish = idx === cells.length - 1;
        const isHop = cbHopCell === idx;
        const isEventTile = activeEventCell === idx;
        el.className = `cb-cell ef-${ef}${isStart ? " is-start" : ""}${isFinish ? " is-finish" : ""}${(hPos === idx || bPos === idx) ? " has-player" : ""}${isHop ? " is-hop-cell" : ""}${isEventTile ? " is-active-event" : ""}`;
        el.title = `${idx + 1}. ${cell?.title || "空白格"}${cell?.text ? `：${cell.text}` : ""}`;

        const top = document.createElement("div");
        top.className = "cb-cell-top";
        const num = document.createElement("span");
        num.className = "cb-cell-num";
        num.textContent = String(idx + 1);
        top.appendChild(num);
        const tagText = isStart ? "起点" : isFinish ? "终点" : effectShortLabel(ef, cell?.value);
        if (tagText) {
          const tag = document.createElement("span");
          tag.className = "cb-cell-tag";
          tag.textContent = tagText;
          top.appendChild(tag);
        }

        const title = document.createElement("span");
        title.className = "cb-cell-title";
        title.textContent = cell?.title || (isStart ? "起点" : isFinish ? "终点" : "空白格");

        const pawns = document.createElement("div");
        pawns.className = "cb-cell-pawns";
        if (hPos === idx) {
          const p = document.createElement("span");
          p.className = "cb-pawn is-human";
          p.textContent = "我";
          pawns.appendChild(p);
        }
        if (bPos === idx) {
          const p = document.createElement("span");
          p.className = "cb-pawn is-bot";
          p.textContent = "B";
          pawns.appendChild(p);
        }

        el.append(top, title, pawns);
        el.addEventListener("click", () => {
          if (room.is_player && g && !g.finished && g.allow_custom_edit !== false) {
            cbStudioIndex = idx;
            openCustomBoardStudio();
          } else if (cell?.text) {
            host.showToast(`${idx + 1}. ${cell.title || "格子"}：${cell.text}`);
          }
        });
        grid.appendChild(el);
      });
    }

    async function loadCustomBoardTemplates() {
      try {
        const resp = await window.fetch(
          host.endpoint("custom_board/templates", `?visitor_token=${encodeURIComponent(host.getVisitorToken())}`),
          { cache: "no-store" },
        );
        const payload = await resp.json();
        const data = payload?.data ?? payload;
        cbBound = Boolean(data?.bound);
        cbSavedTemplates = Array.isArray(data?.templates) ? data.templates : [];
      } catch (_err) {
        cbSavedTemplates = [];
      }
      renderCustomBoardStudio();
    }

    function renderCustomBoardStudio() {
      const g = host.getRoom()?.game;
      const cells = Array.isArray(g?.cells) ? g.cells : [];
      const nameInput = document.getElementById("cbTemplateNameInput");
      if (nameInput && nameInput.value !== cbTemplateNameDraft) {
        nameInput.value = cbTemplateNameDraft;
      }

      const savedBox = document.getElementById("cbSavedTemplatesList");
      savedBox.replaceChildren();
      if (!cbBound) {
        const note = document.createElement("span");
        note.className = "v5-sub-meta";
        note.textContent = "提示：在 QQ 绑定身份后，可将自定义棋盘永久保存到本地模板库（当前仍可自由编辑与导入导出 JSON）。";
        savedBox.appendChild(note);
      } else if (!cbSavedTemplates.length) {
        const note = document.createElement("span");
        note.className = "v5-sub-meta";
        note.textContent = "尚无已保存模板，编辑完成后点击上方「保存为我的模板」。";
        savedBox.appendChild(note);
      } else {
        cbSavedTemplates.forEach((tpl) => {
          const chip = document.createElement("span");
          chip.className = "diy-saved-chip";
          const name = document.createElement("span");
          name.textContent = `${tpl.name || "未命名模板"} (${(tpl.cells || []).length}格)`;
          const applyBtn = document.createElement("button");
          applyBtn.type = "button";
          applyBtn.textContent = "载入";
          applyBtn.addEventListener("click", async () => {
            await postGameAction("custom_board/action", { action: "apply_template", template: tpl }, "载入模板失败");
            cbTemplateNameDraft = tpl.name || host.getRoom()?.game?.template_name || "我的自定义棋盘";
            renderCustomBoardStudio();
            host.showToast(`已载入模板：${tpl.name}`);
          });
          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "is-danger";
          delBtn.textContent = "删除";
          delBtn.addEventListener("click", async () => {
            try {
              await host.request("POST", "custom_board/templates", {
                visitor_token: host.getVisitorToken(),
                action: "delete",
                template_id: tpl.id,
              });
              host.showToast("模板已删除");
              await loadCustomBoardTemplates();
            } catch (err) {
              host.showToast(err?.message || "删除失败");
            }
          });
          chip.append(name, applyBtn, delBtn);
          savedBox.appendChild(chip);
        });
      }

      if (cbStudioIndex >= cells.length) cbStudioIndex = Math.max(0, cells.length - 1);
      const miniGrid = document.getElementById("cbStudioCellGrid");
      miniGrid.replaceChildren();
      cells.forEach((c, i) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `diy-cell-mini${i === cbStudioIndex ? " is-selected" : ""}`;
        const n = document.createElement("strong");
        n.textContent = `#${i + 1}`;
        const t = document.createElement("span");
        t.textContent = c?.title || "空白";
        btn.append(n, t);
        btn.addEventListener("click", () => {
          cbStudioIndex = i;
          renderCustomBoardStudio();
        });
        miniGrid.appendChild(btn);
      });

      const cur = cells[cbStudioIndex] || { title: "", text: "", effect: "none", value: 0 };
      const isBoundary = cbStudioIndex === 0 || cbStudioIndex === Math.max(0, cells.length - 1);
      document.getElementById("cbCellFormHeading").textContent = isBoundary
        ? `编辑第 ${cbStudioIndex + 1} 格（${cbStudioIndex === 0 ? "起点" : "终点"}，效果固定）`
        : `编辑第 ${cbStudioIndex + 1} 格`;
      document.getElementById("cbCellTitle").value = cur.title || "";
      document.getElementById("cbCellText").value = cur.text || "";
      const efSelect = document.getElementById("cbCellEffect");
      const valInput = document.getElementById("cbCellValue");
      efSelect.value = isBoundary ? "none" : (cur.effect || "none");
      valInput.value = isBoundary ? "0" : String(cur.value ?? 0);
      efSelect.disabled = isBoundary;
      valInput.disabled = isBoundary;
    }

    function openCustomBoardStudio() {
      const dialog = document.getElementById("customBoardDialog");
      if (!dialog) return;
      cbTemplateNameDraft = host.getRoom()?.game?.template_name || "我的自定义棋盘";
      renderCustomBoardStudio();
      if (dialog.showModal && !dialog.open) dialog.showModal();
      loadCustomBoardTemplates();
      host.icons();
    }

    /* ======================================================================
       Game 19: 真心话大冒险 (Truth or Dare 1v1 + Custom Deck Editor Modal)
       ====================================================================== */
    function renderTruthOrDare() {
      const room = host.getRoom();
      if (room?.game_type !== "truth_or_dare") return;
      const g = room.game;
      const bName = host.botName ? host.botName() : "Bot";
      const phase = g?.phase || "spin";
      const tier = g?.tier || "chill";
      const target = g?.current_target || "";
      const kind = g?.current_kind || "";
      const canAct = Boolean(room.is_player && room.status === "active" && g && !g.finished && !busyLocal);

      const allowedTiers = new Set(
        Array.isArray(g?.allowed_tiers) && g.allowed_tiers.length
          ? g.allowed_tiers
          : ["chill", "fun", "sweet", "custom"],
      );
      const allowCustomDeck = g?.allow_custom_deck !== false;
      const maxTierLabel = g?.max_tier_label || "趣味脑洞";

      document.getElementById("todRoundPill").textContent = `第 ${g?.round_number || 1} 轮`;
      document.querySelectorAll("[data-tod-tier]").forEach((btn) => {
        const tierKey = btn.dataset.todTier;
        const locked = Boolean(g && !allowedTiers.has(tierKey));
        btn.classList.toggle("is-active", tierKey === tier);
        btn.classList.toggle("is-locked", locked);
        btn.disabled = !canAct || locked;
        btn.title = locked
          ? `当前群聊房间最高仅开放至「${maxTierLabel}」档位`
          : "";
      });

      document.getElementById("todSpinAction").disabled = !canAct || phase !== "spin";
      document.getElementById("todPickHumanAction").disabled = !canAct || phase !== "spin";
      document.getElementById("todPickBotAction").disabled = !canAct || phase !== "spin";
      const deckBtn = document.getElementById("todOpenDeckBtn");
      deckBtn.disabled = !g || !allowCustomDeck;
      deckBtn.title = allowCustomDeck
        ? "编辑或导入本地自定义卡组"
        : `当前群聊最高仅开放至「${maxTierLabel}」，未开放自定义卡组`;

      const spinText = document.getElementById("todSpinText");
      if (!g) {
        spinText.textContent = "点击右侧「开始新一局」即可开启真心话大冒险！";
      } else if (g.finished) {
        spinText.textContent = "本场真心话大冒险已圆满结束！可生成纪念战报卡或再来一场。";
      } else if (phase === "spin") {
        spinText.textContent = `点击「转盘抽签」决定本轮对象，或直接指定你 / ${bName}！`;
      } else if (phase === "choose") {
        const who = target === "bot" ? bName : "你";
        const sr = g.spin_result;
        const rollPrefix = (sr?.mode === "spin" && sr.human_roll && sr.bot_roll)
          ? `掷骰 ${sr.human_roll} vs ${sr.bot_roll} → `
          : "转盘定格：";
        spinText.textContent = `${rollPrefix}本轮由【${who}】接受挑战！请选择真心话或大冒险`;
      } else {
        const who = target === "bot" ? bName : "你";
        spinText.textContent = `本轮对象：【${who}】· ${kind === "dare" ? "大冒险" : "真心话"}进行中`;
      }

      const choiceRow = document.getElementById("todChoiceRow");
      const cardStage = document.getElementById("todCardStage");
      choiceRow.hidden = !(g && !g.finished && phase === "choose");
      cardStage.hidden = !(g && !g.finished && phase === "reveal");

      document.getElementById("todChooseTruth").disabled = !canAct;
      document.getElementById("todChooseDare").disabled = !canAct;

      let gateAllows = false;
      if (phase === "reveal" && g) {
        const shell = document.getElementById("todCardShell");
        const isDare = kind === "dare";
        shell.className = `tod-card-shell${isDare ? " is-dare" : ""}`;
        const badge = document.getElementById("todCardKindBadge");
        badge.className = `tod-kind-badge${isDare ? " is-dare" : ""}`;
        badge.textContent = isDare ? "大冒险 DARE" : "真心话 TRUTH";
        document.getElementById("todCardTargetBadge").textContent = `本轮对象：${target === "bot" ? bName : "你"}`;
        document.getElementById("todCardText").textContent = typeof g.current_card === "string"
          ? g.current_card
          : (g.current_card?.text || "请完成本轮挑战！");

        gateAllows = typeof g.can_complete === "boolean"
          ? g.can_complete
          : (target === "bot" ? g.bot_replied !== false : g.human_replied !== false);

        const gateBar = document.getElementById("todReplyGateBar");
        const hintEl = document.getElementById("todCardHint");
        const jumpBtn = document.getElementById("todJumpChatBtn");
        const completeLabel = document.getElementById("todCompleteLabel");

        if (target === "bot") {
          if (gateAllows) {
            if (gateBar) gateBar.className = "tod-reply-gate is-ready";
            hintEl.textContent = `✓ ${bName} 已在聊天室作答！满意后点击下方「完成打卡」进入下一轮。`;
            if (jumpBtn) jumpBtn.hidden = true;
            if (completeLabel) completeLabel.textContent = "完成打卡";
          } else if (g.awaiting_bot_reply) {
            if (gateBar) gateBar.className = "tod-reply-gate is-waiting";
            hintEl.textContent = `${bName} 正在聊天室认真组织回答，请稍候片刻…（也可随时换一题或跳过）`;
            if (jumpBtn) jumpBtn.hidden = true;
            if (completeLabel) completeLabel.textContent = `等待 ${bName} 回复…`;
          } else if (g.bot_reply_error) {
            if (gateBar) gateBar.className = "tod-reply-gate is-warn";
            hintEl.textContent = `⚠️ ${g.bot_reply_error}（可在聊天室催一下 ${bName}，或点击「换一题 / 跳过」）`;
            if (jumpBtn) jumpBtn.hidden = false;
            if (completeLabel) completeLabel.textContent = `等待 ${bName} 回复`;
          } else {
            if (gateBar) gateBar.className = "tod-reply-gate is-waiting";
            hintEl.textContent = g.complete_block_reason || `等待 ${bName} 在聊天室作答后即可打卡。`;
            if (jumpBtn) jumpBtn.hidden = false;
            if (completeLabel) completeLabel.textContent = `等待 ${bName} 回复`;
          }
        } else {
          if (gateAllows) {
            if (gateBar) gateBar.className = "tod-reply-gate is-ready";
            hintEl.textContent = "✓ 你已在聊天室完成回应！点击下方「完成打卡」进入下一轮。";
            if (jumpBtn) jumpBtn.hidden = true;
            if (completeLabel) completeLabel.textContent = "完成打卡";
          } else {
            if (gateBar) gateBar.className = "tod-reply-gate is-locked";
            hintEl.textContent = g.complete_block_reason || "请先在右侧聊天室回复你的回答，发送后将自动解锁「完成打卡」。";
            if (jumpBtn) jumpBtn.hidden = false;
            if (completeLabel) completeLabel.textContent = "先在聊天室回复";
          }
        }
      }

      document.getElementById("todCompleteAction").disabled = !(canAct && phase === "reveal" && gateAllows);
      document.getElementById("todRerollAction").disabled = !canAct;
      document.getElementById("todSkipAction").disabled = !canAct;
      document.getElementById("todFinishAction").disabled = !canAct;
      document.getElementById("todStatsLine").textContent = `已完成：你 ${g?.completed_human || 0} · ${bName} ${g?.completed_bot || 0} · 跳过 ${g?.skipped || 0}`;

      const key = JSON.stringify({ hist: g?.history || [] });
      if (key !== lastTodKey) {
        lastTodKey = key;
        const histEl = document.getElementById("todHistory");
        histEl.replaceChildren();
        const hist = Array.isArray(g?.history) ? g.history.slice(-8) : [];
        if (!hist.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "已完成的真心话与大冒险记录将显示在此";
          histEl.appendChild(empty);
        } else {
          hist.forEach((h) => {
            const chip = document.createElement("span");
            chip.className = `v4-chip-event ${h?.target || ""}`;
            const who = h?.target === "bot" ? bName : "你";
            const k = h?.kind === "dare" ? "大冒险" : "真心话";
            chip.textContent = eventText(h, `${who}·${k}${h?.skipped ? "（跳过）" : "✓"}`);
            histEl.appendChild(chip);
          });
        }
      }
    }

    async function loadTodDecks() {
      try {
        const resp = await window.fetch(
          host.endpoint("truth_or_dare/decks", `?visitor_token=${encodeURIComponent(host.getVisitorToken())}`),
          { cache: "no-store" },
        );
        const payload = await resp.json();
        const data = payload?.data ?? payload;
        todBound = Boolean(data?.bound);
        todSavedDecks = Array.isArray(data?.decks) ? data.decks : [];
        if (
          todSavedDecks.length
          && !todDraftDeck.truths.length
          && !todDraftDeck.dares.length
          && (!todDraftDeck.name || todDraftDeck.name === "我的专属卡组")
        ) {
          const first = todSavedDecks[0];
          todDraftDeck = {
            id: first.id || "",
            name: first.name || "我的专属卡组",
            truths: Array.isArray(first.truths) ? first.truths.slice() : [],
            dares: Array.isArray(first.dares) ? first.dares.slice() : [],
          };
        }
      } catch (_err) {
        todSavedDecks = [];
      }
      renderTodDeckModal();
    }

    function renderTodDeckModal() {
      const deckNameInput = document.getElementById("todDeckNameInput");
      if (deckNameInput && deckNameInput.value !== todDraftDeck.name) {
        deckNameInput.value = todDraftDeck.name;
      }
      const savedBox = document.getElementById("todSavedDecksList");
      savedBox.replaceChildren();
      if (!todBound) {
        const note = document.createElement("span");
        note.className = "v5-sub-meta";
        note.textContent = "提示：在 QQ 绑定身份后可保存专属自定义卡组到本地并随时复用。";
        savedBox.appendChild(note);
      } else if (!todSavedDecks.length) {
        const note = document.createElement("span");
        note.className = "v5-sub-meta";
        note.textContent = "尚无已保存卡组，添加几道专属题目后点击「保存到本地」。";
        savedBox.appendChild(note);
      } else {
        todSavedDecks.forEach((deck) => {
          const chip = document.createElement("span");
          chip.className = "diy-saved-chip";
          const name = document.createElement("span");
          name.textContent = `${deck.name} (${(deck.truths || []).length}/${(deck.dares || []).length})`;
          const loadBtn = document.createElement("button");
          loadBtn.type = "button";
          loadBtn.textContent = "编辑";
          loadBtn.addEventListener("click", () => {
            todDraftDeck = {
              id: deck.id || "",
              name: deck.name || "我的卡组",
              truths: (deck.truths || []).slice(),
              dares: (deck.dares || []).slice(),
            };
            renderTodDeckModal();
          });
          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "is-danger";
          delBtn.textContent = "删除";
          delBtn.addEventListener("click", async () => {
            try {
              await host.request("POST", "truth_or_dare/decks", {
                visitor_token: host.getVisitorToken(),
                action: "delete",
                deck_id: deck.id,
              });
              host.showToast("卡组已删除");
              await loadTodDecks();
            } catch (err) {
              host.showToast(err?.message || "删除失败");
            }
          });
          chip.append(name, loadBtn, delBtn);
          savedBox.appendChild(chip);
        });
      }

      const renderCardList = (elId, countId, list, key) => {
        document.getElementById(countId).textContent = `${list.length} 张`;
        const box = document.getElementById(elId);
        box.replaceChildren();
        if (!list.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "暂无题目，在上方输入框添加";
          box.appendChild(empty);
          return;
        }
        list.forEach((text, idx) => {
          const row = document.createElement("div");
          row.className = "diy-card-item";
          const sp = document.createElement("span");
          sp.textContent = text;
          const del = document.createElement("button");
          del.type = "button";
          del.setAttribute("aria-label", "删除此题");
          const ic = document.createElement("i");
          ic.setAttribute("data-lucide", "trash-2");
          del.appendChild(ic);
          del.addEventListener("click", () => {
            todDraftDeck[key].splice(idx, 1);
            renderTodDeckModal();
          });
          row.append(sp, del);
          box.appendChild(row);
        });
      };

      renderCardList("todTruthList", "todTruthCount", todDraftDeck.truths, "truths");
      renderCardList("todDareList", "todDareCount", todDraftDeck.dares, "dares");
      host.icons();
    }

    function openTodDeckModal() {
      const dialog = document.getElementById("todDeckDialog");
      if (!dialog) return;
      renderTodDeckModal();
      if (dialog.showModal && !dialog.open) dialog.showModal();
      loadTodDecks();
      host.icons();
    }

    /* ======================================================================
       Event Wiring
       ====================================================================== */
    function bindEvents() {
      // Fate Roulette
      document.getElementById("frShootBotAction")?.addEventListener("click", () => {
        fateRouletteAction({ action: "shoot", target: "opponent" });
      });
      document.getElementById("frShootSelfAction")?.addEventListener("click", () => {
        fateRouletteAction({ action: "shoot", target: "self" });
      });

      // Ludo
      document.getElementById("ludoRollAction")?.addEventListener("click", () => {
        ludoAction({ action: "roll" });
      });
      const ludoCanvas = document.getElementById("ludoCanvas");
      ludoCanvas?.addEventListener("pointermove", (ev) => {
        const rect = ludoCanvas.getBoundingClientRect();
        if (!rect.width) return;
        const x = (ev.clientX - rect.left) * (720 / rect.width);
        const y = (ev.clientY - rect.top) * (720 / rect.height);
        const hit = ludoClickableTokens.find((t) => Math.hypot(x - t.x, y - t.y) <= t.r);
        const next = hit ? hit.idx : -1;
        if (next !== ludoHoverPlane) {
          ludoHoverPlane = next;
          drawLudoCanvas();
        }
      });
      ludoCanvas?.addEventListener("pointerleave", () => {
        if (ludoHoverPlane !== -1) {
          ludoHoverPlane = -1;
          drawLudoCanvas();
        }
      });
      ludoCanvas?.addEventListener("click", (ev) => {
        const rect = ludoCanvas.getBoundingClientRect();
        if (!rect.width) return;
        const x = (ev.clientX - rect.left) * (720 / rect.width);
        const y = (ev.clientY - rect.top) * (720 / rect.height);
        const hit = ludoClickableTokens.find((t) => Math.hypot(x - t.x, y - t.y) <= t.r);
        if (hit) ludoAction({ action: "move", plane_index: hit.idx });
      });

      // Liar's Bar
      document.getElementById("lbPlayAction")?.addEventListener("click", () => {
        if (!lbSelectedIndices.length) return;
        liarsBarAction({ action: "play", card_indices: lbSelectedIndices.slice() });
      });
      document.getElementById("lbCallLiarAction")?.addEventListener("click", () => {
        liarsBarAction({ action: "call_liar" });
      });
      document.getElementById("lbNextRoundAction")?.addEventListener("click", () => {
        liarsBarAction({ action: "next_round" });
      });

      // Old Maid
      document.getElementById("omShuffleAction")?.addEventListener("click", () => {
        oldMaidAction({ action: "shuffle" });
      });

      // Custom Board + DIY Studio
      document.getElementById("cbRollAction")?.addEventListener("click", () => {
        host.SoundFX.dice();
        postGameAction("custom_board/action", { action: "roll" }, "冒险棋掷骰失败");
      });
      document.getElementById("cbBotRollAction")?.addEventListener("click", () => {
        window.clearTimeout(cbAutoBotRollTimer);
        cbAutoBotRollTimer = 0;
        host.SoundFX.dice();
        postGameAction("custom_board/action", { action: "bot_roll" }, "Bot 掷骰失败");
      });
      document.getElementById("cbAckEventBtn")?.addEventListener("click", () => {
        const btn = document.getElementById("cbAckEventBtn");
        if (btn?.disabled) return;
        host.SoundFX.chime();
        postGameAction("custom_board/action", { action: "ack" }, "确认事件失败");
      });
      document.getElementById("cbSkipEventBtn")?.addEventListener("click", () => {
        host.SoundFX.flip();
        postGameAction("custom_board/action", { action: "ack", skipped: true }, "跳过事件失败");
      });
      document.getElementById("cbJumpChatBtn")?.addEventListener("click", () => {
        host.focusChat?.();
      });
      document.getElementById("cbOpenStudioBtn")?.addEventListener("click", openCustomBoardStudio);
      const cbDialog = document.getElementById("customBoardDialog");
      document.getElementById("cbStudioClose")?.addEventListener("click", () => cbDialog?.close());
      cbDialog?.addEventListener("click", (ev) => { if (ev.target === cbDialog) cbDialog.close(); });

      document.getElementById("cbTemplateNameInput")?.addEventListener("input", (ev) => {
        cbTemplateNameDraft = ev.target.value;
      });
      document.getElementById("cbPresetCozy")?.addEventListener("click", async () => {
        await postGameAction("custom_board/action", { action: "apply_preset", preset_id: "cozy_daily" }, "切换模板失败");
        cbTemplateNameDraft = host.getRoom()?.game?.template_name || "温馨日常模板";
        renderCustomBoardStudio();
        host.showToast("已切换为温馨日常模板");
      });
      document.getElementById("cbPresetBlank")?.addEventListener("click", async () => {
        await postGameAction("custom_board/action", { action: "apply_preset", preset_id: "blank" }, "切换模板失败");
        cbTemplateNameDraft = host.getRoom()?.game?.template_name || "纯空白模板";
        renderCustomBoardStudio();
        host.showToast("已切换为纯空白模板，点击任意格开始创作");
      });
      document.getElementById("cbExportJson")?.addEventListener("click", () => {
        const g = host.getRoom()?.game;
        if (!g?.cells) return;
        const tpl = {
          name: cbTemplateNameDraft.trim() || g.template_name || "自定义冒险棋",
          cells: g.cells,
        };
        const text = downloadJsonFile("custom-board-template.json", tpl);
        window.navigator.clipboard?.writeText?.(text).catch(() => {});
        host.showToast("棋盘 JSON 已下载并尝试复制到剪贴板");
      });
      document.getElementById("cbToggleImport")?.addEventListener("click", () => {
        const box = document.getElementById("cbImportBox");
        box.hidden = !box.hidden;
      });
      document.getElementById("cbImportFile")?.addEventListener("change", async (ev) => {
        const file = ev.target.files?.[0];
        if (!file) return;
        document.getElementById("cbImportText").value = await file.text();
      });
      document.getElementById("cbApplyImport")?.addEventListener("click", async () => {
        try {
          const parsed = JSON.parse(document.getElementById("cbImportText").value.trim());
          await postGameAction("custom_board/action", { action: "apply_template", template: parsed }, "导入棋盘 JSON 失败");
          cbTemplateNameDraft = String(parsed?.name || host.getRoom()?.game?.template_name || "导入的棋盘");
          document.getElementById("cbImportBox").hidden = true;
          renderCustomBoardStudio();
          host.showToast("自定义棋盘 JSON 导入成功！");
        } catch (err) {
          host.showToast(err?.message || "JSON 格式有误，请检查后重试");
        }
      });
      document.getElementById("cbSaveTemplateBtn")?.addEventListener("click", async () => {
        const g = host.getRoom()?.game;
        if (!g?.cells) return;
        const name = cbTemplateNameDraft.trim() || "我的自定义棋盘";
        try {
          await host.request("POST", "custom_board/templates", {
            visitor_token: host.getVisitorToken(),
            action: "save",
            template: { id: g.template_id || "", name, cells: g.cells },
          });
          host.showToast("模板已保存到本地");
          await loadCustomBoardTemplates();
        } catch (err) {
          host.showToast(err?.message || "绑定 QQ 身份后即可保存到本地模板库");
        }
      });
      document.getElementById("cbCellForm")?.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const title = document.getElementById("cbCellTitle").value.trim();
        const text = document.getElementById("cbCellText").value.trim();
        const effect = document.getElementById("cbCellEffect").value;
        const value = Math.max(0, Math.min(5, Number(document.getElementById("cbCellValue").value || 0)));
        const res = await postGameAction("custom_board/action", {
          action: "edit_cell",
          index: cbStudioIndex,
          title,
          text,
          effect,
          value,
        }, "更新格子失败");
        if (res) {
          renderCustomBoardStudio();
          host.showToast(`第 ${cbStudioIndex + 1} 格已更新`);
        }
      });

      // Truth or Dare + Custom Deck Editor
      document.querySelectorAll("[data-tod-tier]").forEach((btn) => {
        btn.addEventListener("click", () => {
          host.SoundFX.chime();
          const tier = btn.dataset.todTier;
          if (tier === "custom" && !todSavedDecks.length && !(host.getRoom()?.game?.custom_card_counts?.truths || host.getRoom()?.game?.custom_card_counts?.dares)) {
            openTodDeckModal();
            return;
          }
          postGameAction("truth_or_dare/action", { action: "set_tier", tier }, "切换风格档位失败");
        });
      });
      document.getElementById("todSpinAction")?.addEventListener("click", () => {
        host.SoundFX.dice();
        postGameAction("truth_or_dare/action", { action: "spin" }, "转盘抽签失败");
      });
      document.getElementById("todPickHumanAction")?.addEventListener("click", () => {
        host.SoundFX.chime();
        postGameAction("truth_or_dare/action", { action: "pick_target", target: "human" }, "指定对象失败");
      });
      document.getElementById("todPickBotAction")?.addEventListener("click", () => {
        host.SoundFX.chime();
        postGameAction("truth_or_dare/action", { action: "pick_target", target: "bot" }, "指定对象失败");
      });
      document.getElementById("todChooseTruth")?.addEventListener("click", () => {
        host.SoundFX.card();
        postGameAction("truth_or_dare/action", { action: "choose_kind", kind: "truth" }, "抽卡失败");
      });
      document.getElementById("todChooseDare")?.addEventListener("click", () => {
        host.SoundFX.card();
        postGameAction("truth_or_dare/action", { action: "choose_kind", kind: "dare" }, "抽卡失败");
      });
      document.getElementById("todCompleteAction")?.addEventListener("click", () => {
        const btn = document.getElementById("todCompleteAction");
        if (btn?.disabled) return;
        host.SoundFX.win();
        postGameAction("truth_or_dare/action", { action: "complete" }, "打卡失败");
      });
      document.getElementById("todJumpChatBtn")?.addEventListener("click", () => {
        host.focusChat?.();
      });
      document.getElementById("todRerollAction")?.addEventListener("click", () => {
        host.SoundFX.card();
        postGameAction("truth_or_dare/action", { action: "reroll" }, "换题失败");
      });
      document.getElementById("todSkipAction")?.addEventListener("click", () => {
        host.SoundFX.flip();
        postGameAction("truth_or_dare/action", { action: "skip" }, "跳过失败");
      });
      document.getElementById("todFinishAction")?.addEventListener("click", () => {
        postGameAction("truth_or_dare/action", { action: "finish" }, "结束本场失败");
      });

      document.getElementById("todOpenDeckBtn")?.addEventListener("click", openTodDeckModal);
      const todDialog = document.getElementById("todDeckDialog");
      document.getElementById("todDeckClose")?.addEventListener("click", () => todDialog?.close());
      todDialog?.addEventListener("click", (ev) => { if (ev.target === todDialog) todDialog.close(); });

      document.getElementById("todDeckNameInput")?.addEventListener("input", (ev) => {
        todDraftDeck.name = ev.target.value;
      });
      document.getElementById("todAddCardForm")?.addEventListener("submit", (ev) => {
        ev.preventDefault();
        const kind = document.getElementById("todAddKind").value;
        const input = document.getElementById("todAddText");
        const text = input.value.trim();
        if (!text) return;
        if (kind === "dare") todDraftDeck.dares.push(text);
        else todDraftDeck.truths.push(text);
        input.value = "";
        renderTodDeckModal();
      });

      document.getElementById("todExportJson")?.addEventListener("click", () => {
        todDraftDeck.name = document.getElementById("todDeckNameInput").value.trim() || "我的专属卡组";
        const text = downloadJsonFile("truth-or-dare-deck.json", {
          name: todDraftDeck.name,
          truths: todDraftDeck.truths,
          dares: todDraftDeck.dares,
        });
        window.navigator.clipboard?.writeText?.(text).catch(() => {});
        host.showToast("卡组 JSON 已下载并尝试复制到剪贴板");
      });
      document.getElementById("todToggleImport")?.addEventListener("click", () => {
        const box = document.getElementById("todImportBox");
        box.hidden = !box.hidden;
      });
      document.getElementById("todImportFile")?.addEventListener("change", async (ev) => {
        const file = ev.target.files?.[0];
        if (!file) return;
        document.getElementById("todImportText").value = await file.text();
      });
      document.getElementById("todApplyImport")?.addEventListener("click", () => {
        try {
          const parsed = JSON.parse(document.getElementById("todImportText").value.trim());
          const truths = Array.isArray(parsed?.truths) ? parsed.truths.map((s) => String(s).trim()).filter(Boolean) : [];
          const dares = Array.isArray(parsed?.dares) ? parsed.dares.map((s) => String(s).trim()).filter(Boolean) : [];
          if (!truths.length && !dares.length) throw new Error("卡组中至少需要包含 1 道真心话或大冒险");
          todDraftDeck = {
            id: String(parsed?.id || ""),
            name: String(parsed?.name || "导入的卡组").slice(0, 28),
            truths,
            dares,
          };
          document.getElementById("todImportBox").hidden = true;
          renderTodDeckModal();
          host.showToast(`已导入 ${truths.length} 道真心话与 ${dares.length} 道大冒险`);
        } catch (err) {
          host.showToast(err?.message || "卡组 JSON 格式有误");
        }
      });

      async function saveTodDeckToServer() {
        todDraftDeck.name = document.getElementById("todDeckNameInput").value.trim() || "我的专属卡组";
        const data = await host.request("POST", "truth_or_dare/decks", {
          visitor_token: host.getVisitorToken(),
          action: "save",
          deck: {
            id: todDraftDeck.id || "",
            name: todDraftDeck.name,
            truths: todDraftDeck.truths,
            dares: todDraftDeck.dares,
          },
        });
        const saved = data?.deck || data;
        if (saved?.id) todDraftDeck.id = saved.id;
        await loadTodDecks();
        return saved;
      }

      document.getElementById("todSaveDeckBtn")?.addEventListener("click", async () => {
        try {
          await saveTodDeckToServer();
          host.showToast("自定义卡组已保存到本地");
        } catch (err) {
          host.showToast(err?.message || "绑定 QQ 身份后即可保存卡组到本地");
        }
      });
      document.getElementById("todUseCustomDeckBtn")?.addEventListener("click", async () => {
        if (!todDraftDeck.truths.length && !todDraftDeck.dares.length) {
          host.showToast("请先添加至少 1 道真心话或大冒险题目");
          return;
        }
        try {
          const saved = await saveTodDeckToServer();
          const deckId = saved?.id || todDraftDeck.id || "";
          await postGameAction("truth_or_dare/action", {
            action: "set_tier",
            tier: "custom",
            deck_id: deckId,
          }, "启用自定义卡组失败");
          todDialog?.close();
          host.showToast("已切换至你的自定义卡组！");
        } catch (err) {
          host.showToast(err?.message || "启用失败，请先绑定 QQ 身份保存卡组");
        }
      });
    }

    bindEvents();

    return {
      resetTransient,
      renderFateRoulette,
      renderLudo,
      drawLudoCanvas,
      renderLiarsBar,
      renderOldMaid,
      renderCustomBoard,
      renderTruthOrDare,
    };
  }

  window.GameCompanionV5Games = { create: createModule };
})();
