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

  function actorName(actor) {
    return actor === "bot" ? "Bot" : "你";
  }

  function formatFrEvent(ev, fallback = "") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor);
    if (ev.action === "shoot") {
      const targetWho = ev.target === "self" ? "自己" : (ev.target_actor === "bot" ? "Bot" : "你");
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
      return `${who}使用了【${itemMeta.name}】`;
    }
    return eventText(ev, fallback);
  }

  function formatLudoEvent(ev, fallback = "") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor);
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

  function formatCbEvent(ev, fallback = "") {
    if (!ev) return fallback;
    if (typeof ev === "string") return ev;
    const who = actorName(ev.actor);
    if (ev.skipped) return `${who}本回合休息一次`;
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

    // Custom Board DIY Studio state
    let cbStudioIndex = 1;
    let cbTemplateNameDraft = "";
    let cbSavedTemplates = [];
    let cbBound = false;

    // Truth or Dare Custom Deck Editor state
    let todDraftDeck = { id: "", name: "我的专属卡组", truths: [], dares: [] };
    let todSavedDecks = [];
    let todBound = false;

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
       Game 14: 命运轮盘 (Fate Roulette 1v1)
       ====================================================================== */
    function renderFateRoulette() {
      const room = host.getRoom();
      if (room?.game_type !== "fate_roulette") return;
      const g = room.game;
      const maxHp = Math.max(1, Number(g?.max_hp || 4));
      const hHp = Math.max(0, Number(g?.human_hp ?? maxHp));
      const bHp = Math.max(0, Number(g?.bot_hp ?? maxHp));
      const roundNum = Number(g?.round_number || 1);
      const chamberSize = Math.max(2, Math.min(8, Number(g?.chamber_size || 8)));
      const remaining = Math.max(0, Number(g?.shells_remaining ?? 0));
      const liveRem = Math.max(0, Number(g?.live_remaining ?? 0));
      const blankRem = Math.max(0, Number(g?.blank_remaining ?? 0));
      const peek = String(g?.peeked_shell || "").toLowerCase();
      const canAct = Boolean(
        room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !busyLocal,
      );

      document.getElementById("frRoundPill").textContent = `第 ${roundNum} 轮装填`;
      document.getElementById("frOverloadPill").hidden = !g?.overloaded;
      document.getElementById("frHumanHpText").textContent = `${hHp} / ${maxHp}`;
      document.getElementById("frBotHpText").textContent = `${bHp} / ${maxHp}`;
      document.getElementById("frHumanLock").hidden = !g?.human_handcuffed;
      document.getElementById("frBotLock").hidden = !g?.bot_handcuffed;

      const fighters = document.querySelectorAll("#fateRouletteStage .fr-fighter");
      fighters[0]?.classList.toggle("is-active-turn", Boolean(g && !g.finished && g.turn === "human"));
      fighters[1]?.classList.toggle("is-active-turn", Boolean(g && !g.finished && g.turn === "bot"));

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

      document.getElementById("frEventBanner").textContent = !g
        ? "点击右侧「开始新一局」装填命运弹巢。"
        : g.finished
        ? (g.winner === "human" ? "你精准掌控了概率与道具，赢得命运轮盘！" : "Bot 熬过枪林弹雨，拿下本局！")
        : formatFrEvent(g.last_event, "装填完成！可用战术道具探测或改写弹道，再决定扣下扳机。");

      const cyl = document.getElementById("frCylinder");
      const lastShell = String(g?.last_event?.shell || "").toLowerCase();
      cyl.classList.toggle("is-muzzle-live", lastShell === "live");
      cyl.classList.toggle("is-muzzle-blank", lastShell === "blank");

      const key = JSON.stringify({
        hHp, bHp, maxHp, chamberSize, remaining, liveRem, blankRem, peek,
        hItems: g?.human_items || [],
        bItems: g?.bot_items || [],
        hist: g?.history || [],
        canAct,
        fin: Boolean(g?.finished),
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
        const hItems = Array.isArray(g?.human_items) ? g.human_items : [];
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
        const bItems = Array.isArray(g?.bot_items) ? g.bot_items : [];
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
            chip.className = `fr-item-chip ${meta.cls}`;
            chip.title = meta.tip;
            const icon = document.createElement("i");
            icon.setAttribute("data-lucide", meta.icon);
            const txt = document.createElement("span");
            txt.textContent = meta.name;
            chip.append(icon, txt);
            bBox.appendChild(chip);
          });
        }

        // History strip
        const histEl = document.getElementById("frHistory");
        histEl.replaceChildren();
        const hist = Array.isArray(g?.history) ? g.history.slice(-8) : [];
        if (!hist.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "装填与开火记录将显示在此";
          histEl.appendChild(empty);
        } else {
          hist.forEach((h) => {
            const chip = document.createElement("span");
            chip.className = `v4-chip-event ${h?.actor || ""}`;
            chip.textContent = formatFrEvent(h);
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
      if (room?.game_type !== "fate_roulette") return;
      if (payload.action === "shoot") host.SoundFX.capture();
      else host.SoundFX.chime();
      await postGameAction("fate_roulette/action", payload, "轮盘操作失败");
    }

    /* ======================================================================
       Game 15: 经典飞行棋 (Ludo 1v1 — High-DPI Airfield Canvas)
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
        const offset = side === "human" ? [0.22, 0.2] : [-0.22, -0.2];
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

    function drawLudoPlaneToken(ctx, x, y, radius, side, num, isLegal, isHovered) {
      ctx.save();
      if (isLegal) {
        ctx.beginPath();
        ctx.arc(x, y, radius + (isHovered ? 8 : 5), 0, Math.PI * 2);
        ctx.strokeStyle = isHovered ? "#ffffff" : "#f5c969";
        ctx.lineWidth = isHovered ? 3.5 : 2.6;
        ctx.shadowColor = "rgba(245, 201, 105, 0.85)";
        ctx.shadowBlur = 14;
        ctx.stroke();
        ctx.shadowBlur = 0;
      }

      // Drop shadow
      ctx.beginPath();
      ctx.arc(x + 1.5, y + 3, radius, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(2, 10, 14, 0.44)";
      ctx.fill();

      // Glossy enamel badge
      const grad = ctx.createRadialGradient(x - radius * 0.3, y - radius * 0.35, 2, x, y, radius);
      if (side === "human") {
        grad.addColorStop(0, "#6ee7b7");
        grad.addColorStop(0.5, "#16a36e");
        grad.addColorStop(1, "#065f46");
      } else {
        grad.addColorStop(0, "#fef08a");
        grad.addColorStop(0.5, "#f59e0b");
        grad.addColorStop(1, "#92400e");
      }
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Crisp plane delta wing + number
      ctx.fillStyle = side === "human" ? "#03261a" : "#451a03";
      ctx.font = `800 ${Math.round(radius * 0.95)}px "JetBrains Mono", ui-monospace, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(`✈${num}`, x, y + 0.5);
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
      const pad = 24;
      const gridSize = size - pad * 2;
      const cell = gridSize / 11;

      ctx.clearRect(0, 0, size, size);

      // Airfield backdrop
      const bg = ctx.createRadialGradient(size * 0.5, size * 0.45, 40, size * 0.5, size * 0.5, size * 0.72);
      if (isLight) {
        bg.addColorStop(0, "#f5faf7");
        bg.addColorStop(1, "#ddebe4");
      } else {
        bg.addColorStop(0, "#14262e");
        bg.addColorStop(1, "#091318");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, size, size);

      // 4 Symmetrical Corner Hangars (3.65 x 3.65 each around the 11x11 cross)
      const drawHangar = (r, c, w, h, color, label, active) => {
        const hx = pad + c * cell;
        const hy = pad + r * cell;
        const hw = w * cell;
        const hh = h * cell;
        ctx.save();
        host.roundedRectPath(ctx, hx + 4, hy + 4, hw - 8, hh - 8, 22);
        ctx.fillStyle = isLight ? `${color}22` : `${color}1f`;
        ctx.fill();
        ctx.strokeStyle = active ? color : `${color}66`;
        ctx.lineWidth = active ? 2.5 : 1.5;
        ctx.stroke();
        ctx.fillStyle = isLight ? "#16231d" : "#eef5f1";
        ctx.font = '700 13px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(label, hx + hw / 2, hy + 24);
        ctx.restore();
      };

      drawHangar(7.15, 0.15, 3.7, 3.7, "#22c58b", "我方翠玉停机坪", g?.turn === "human");
      drawHangar(0.15, 7.15, 3.7, 3.7, "#f0b95b", "Bot 琥珀停机坪", g?.turn === "bot");
      drawHangar(0.15, 0.15, 3.7, 3.7, "#38bdf8", "北航区", false);
      drawHangar(7.15, 7.15, 3.7, 3.7, "#f06a60", "南航区", false);

      // Hangar parking pads
      [...LUDO_HUMAN_HANGAR.map((p) => [p, "#22c58b"]), ...LUDO_BOT_HANGAR.map((p) => [p, "#f0b95b"])].forEach(([[r, c], col]) => {
        const [cx, cy] = ludoCellCenter(r, c, pad, cell);
        ctx.save();
        ctx.beginPath();
        ctx.arc(cx, cy, cell * 0.44, 0, Math.PI * 2);
        ctx.fillStyle = isLight ? "rgba(255,255,255,0.75)" : "rgba(8, 16, 20, 0.55)";
        ctx.fill();
        ctx.strokeStyle = `${col}88`;
        ctx.lineWidth = 1.6;
        ctx.stroke();
        ctx.restore();
      });

      // Draw 40-cell outer loop
      LUDO_OUTER_GRID.forEach(([r, c], idx) => {
        const x = pad + c * cell + 3;
        const y = pad + r * cell + 3;
        const s = cell - 6;
        const tint = LUDO_COLORS[idx % 4];
        ctx.save();
        host.roundedRectPath(ctx, x, y, s, s, 10);
        ctx.fillStyle = isLight ? `${tint}2c` : `${tint}29`;
        ctx.fill();
        ctx.strokeStyle = idx === 0 ? "#22c58b" : idx === 20 ? "#f0b95b" : `${tint}88`;
        ctx.lineWidth = (idx === 0 || idx === 20) ? 2.6 : 1.4;
        ctx.stroke();
        if (idx === 0 || idx === 20) {
          ctx.fillStyle = idx === 0 ? (isLight ? "#047857" : "#6ee7b7") : (isLight ? "#b45309" : "#fde68a");
          ctx.font = '800 11px "PingFang SC", sans-serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText("起飞", x + s / 2, y + s / 2);
        }
        ctx.restore();
      });

      // Draw home runways (Human emerald vertical up, Bot amber vertical down)
      const drawRunway = (coords, color) => {
        coords.forEach(([r, c]) => {
          const [cx, cy] = ludoCellCenter(r, c, pad, cell);
          const w = cell * 0.78;
          const h = cell * 0.68;
          ctx.save();
          host.roundedRectPath(ctx, cx - w / 2, cy - h / 2, w, h, 9);
          ctx.fillStyle = `${color}3a`;
          ctx.fill();
          ctx.strokeStyle = color;
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.restore();
        });
      };
      drawRunway(LUDO_HUMAN_RUNWAY, "#22c58b");
      drawRunway(LUDO_BOT_RUNWAY, "#f0b95b");

      // Dashed shortcut flight lanes (from backend shortcut_tiles or standard 14->26 / 34->6)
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
        ctx.save();
        ctx.setLineDash([7, 6]);
        ctx.strokeStyle = `${color}aa`;
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
        ctx.restore();
      });

      // Central Finish Star Hub [5, 5]
      const [fx, fy] = ludoCellCenter(5, 5, pad, cell);
      ctx.save();
      ctx.beginPath();
      ctx.arc(fx, fy, cell * 0.56, 0, Math.PI * 2);
      const hubGrad = ctx.createRadialGradient(fx, fy, 4, fx, fy, cell * 0.56);
      hubGrad.addColorStop(0, "#fde68a");
      hubGrad.addColorStop(0.55, "#f0b95b");
      hubGrad.addColorStop(1, "#168a5c");
      ctx.fillStyle = hubGrad;
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2.2;
      ctx.stroke();
      ctx.fillStyle = "#16231d";
      ctx.font = '800 13px "PingFang SC", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("终点", fx, fy + 0.5);
      ctx.restore();

      // Draw planes & collect clickable hit regions
      ludoClickableTokens = [];
      const legalSet = new Set(Array.isArray(g?.legal_plane_indices) ? g.legal_plane_indices : []);
      const canMove = Boolean(room.is_player && room.status === "active" && g && g.phase === "move" && g.turn === "human" && !busyLocal);
      const tokenRadius = cell * 0.36;

      // Stack offset helper so overlapping planes remain individually visible & clickable
      const placed = new Map();
      const placeWithJitter = (x, y) => {
        const key = `${Math.round(x / 6)},${Math.round(y / 6)}`;
        const count = placed.get(key) || 0;
        placed.set(key, count + 1);
        if (count === 0) return [x, y];
        const angle = count * 1.45;
        return [x + Math.cos(angle) * 10, y + Math.sin(angle) * 10];
      };

      const botPlanes = Array.isArray(g?.bot_planes) ? g.bot_planes : [];
      botPlanes.forEach((pos, idx) => {
        const [bx, by] = placeWithJitter(...ludoPlaneXY("bot", Number(pos), idx, pad, cell));
        drawLudoPlaneToken(ctx, bx, by, tokenRadius, "bot", idx + 1, false, false);
      });

      const humanPlanes = Array.isArray(g?.human_planes) ? g.human_planes : [];
      humanPlanes.forEach((pos, idx) => {
        const [hx, hy] = placeWithJitter(...ludoPlaneXY("human", Number(pos), idx, pad, cell));
        const isLegal = canMove && legalSet.has(idx);
        drawLudoPlaneToken(ctx, hx, hy, tokenRadius, "human", idx + 1, isLegal, isLegal && ludoHoverPlane === idx);
        if (isLegal) {
          ludoClickableTokens.push({ idx, x: hx, y: hy, r: tokenRadius + 10 });
        }
      });
    }

    function renderLudo() {
      const room = host.getRoom();
      if (room?.game_type !== "ludo") return;
      const g = room.game;
      const perSide = Number(g?.planes_per_side || 2);
      const hDone = (g?.human_planes || []).filter((p) => Number(p) >= 45).length;
      const bDone = (g?.bot_planes || []).filter((p) => Number(p) >= 45).length;

      document.getElementById("ludoHumanProgress").textContent = `我方抵达 ${hDone}/${perSide}`;
      document.getElementById("ludoBotProgress").textContent = `Bot 抵达 ${bDone}/${perSide}`;
      renderDiePips(document.getElementById("ludoDie"), g?.current_roll || 6);

      const canRoll = Boolean(room.is_player && room.status === "active" && g && !g.finished && g.phase === "roll" && g.turn === "human" && !busyLocal);
      const canMove = Boolean(room.is_player && room.status === "active" && g && !g.finished && g.phase === "move" && g.turn === "human" && !busyLocal);

      document.getElementById("ludoPromptTitle").textContent = !g
        ? "等待开局起飞"
        : g.finished
        ? (g.winner === "human" ? "全部战机凯旋 · 获胜！" : "Bot 率先完成全机着陆")
        : g.phase === "move" && g.turn === "human"
        ? `掷出 ${g.current_roll} 点 · 请选择要移动的飞机`
        : g.turn === "human"
        ? "轮到你掷骰起飞"
        : "Bot 飞行中…";
      document.getElementById("ludoEventLine").textContent = formatLudoEvent(
        g?.last_event,
        "掷出 6 点可起飞并再掷一次，踩中同色格跳跃前进！",
      );

      const rollBtn = document.getElementById("ludoRollAction");
      rollBtn.disabled = !canRoll;
      document.getElementById("ludoRollLabel").textContent = canMove ? `已掷出 ${g.current_roll} 点` : "掷骰子";

      const planeBtns = document.getElementById("ludoPlaneButtons");
      planeBtns.replaceChildren();
      if (canMove && Array.isArray(g?.legal_plane_indices)) {
        g.legal_plane_indices.forEach((pIdx) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "ludo-plane-btn";
          const pos = Number(g.human_planes?.[pIdx] ?? -1);
          btn.textContent = pos < 0 ? `✈${pIdx + 1} 起飞` : `移动 ✈${pIdx + 1}`;
          btn.addEventListener("click", () => ludoAction({ action: "move", plane_index: pIdx }));
          planeBtns.appendChild(btn);
        });
      }

      drawLudoCanvas();
    }

    async function ludoAction(payload) {
      const room = host.getRoom();
      if (room?.game_type !== "ludo") return;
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
       Game 18: 空白自定义冒险棋 (Custom Board 1v1 + DIY Studio Modal)
       ====================================================================== */
    function effectShortLabel(effect, value) {
      if (!effect || effect === "none") return "";
      if (effect === "forward") return `+${Math.abs(Number(value || 1))}`;
      if (effect === "back") return `-${Math.abs(Number(value || 1))}`;
      return CB_EFFECT_LABELS[effect] || effect;
    }

    function renderCustomBoard() {
      const room = host.getRoom();
      if (room?.game_type !== "custom_board") return;
      const g = room.game;
      const cells = Array.isArray(g?.cells) ? g.cells : [];
      const size = Number(g?.board_size || cells.length || 28);
      const hPos = Number(g?.human_pos || 0);
      const bPos = Number(g?.bot_pos || 0);

      document.getElementById("cbTemplateTitle").textContent = g?.template_name || "温馨日常模板";
      document.getElementById("cbPosPill").textContent = `我 ${hPos + 1}/${size} · Bot ${bPos + 1}/${size}`;
      document.getElementById("cbSkipNote").textContent = g?.human_skip
        ? "你下回合将休息一次"
        : g?.bot_skip ? "Bot 下回合休息一次" : "";

      const curCell = cells[hPos] || null;
      document.getElementById("cbEventBadge").textContent = g?.last_event?.roll
        ? `掷出 ${g.last_event.roll} 点`
        : (curCell?.title || `第 ${hPos + 1} 格`);
      const promptFallback = typeof g?.pending_prompt === "string"
        ? g.pending_prompt
        : (g?.pending_prompt?.text || g?.pending_prompt?.title || "");
      document.getElementById("cbEventText").textContent = !g
        ? "点击右侧「开始新一局」即可开启冒险棋，随时点击右上角 DIY 任意格子！"
        : g.finished
        ? (g.winner === "human" ? "恭喜率先抵达终点！可生成战报卡或再来一局。" : "Bot 抢先冲线抵达终点啦！")
        : formatCbEvent(g.last_event, promptFallback || curCell?.text || "掷骰前进，解锁每一格的专属互动！");

      const canRoll = Boolean(room.is_player && room.status === "active" && g && !g.finished && g.turn === "human" && !busyLocal);
      document.getElementById("cbRollAction").disabled = !canRoll;
      document.getElementById("cbRollLabel").textContent = g?.finished ? "本局已结束" : "掷骰前进";
      document.getElementById("cbOpenStudioBtn").disabled = !g;

      const key = JSON.stringify({ cells, hPos, bPos, canRoll, fin: Boolean(g?.finished), isPlayer: room.is_player });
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
        el.className = `cb-cell ef-${ef}${isStart ? " is-start" : ""}${isFinish ? " is-finish" : ""}${(hPos === idx || bPos === idx) ? " has-player" : ""}`;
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
          if (room.is_player && g && !g.finished) {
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
      const phase = g?.phase || "spin";
      const tier = g?.tier || "chill";
      const target = g?.current_target || "";
      const kind = g?.current_kind || "";
      const canAct = Boolean(room.is_player && room.status === "active" && g && !g.finished && !busyLocal);

      document.getElementById("todRoundPill").textContent = `第 ${g?.round_number || 1} 轮`;
      document.querySelectorAll("[data-tod-tier]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.todTier === tier);
        btn.disabled = !canAct;
      });

      document.getElementById("todSpinAction").disabled = !canAct || phase !== "spin";
      document.getElementById("todPickHumanAction").disabled = !canAct || phase !== "spin";
      document.getElementById("todPickBotAction").disabled = !canAct || phase !== "spin";
      document.getElementById("todOpenDeckBtn").disabled = !g;

      const spinText = document.getElementById("todSpinText");
      if (!g) {
        spinText.textContent = "点击右侧「开始新一局」即可开启真心话大冒险！";
      } else if (g.finished) {
        spinText.textContent = "本场真心话大冒险已圆满结束！可生成纪念战报卡或再来一场。";
      } else if (phase === "spin") {
        spinText.textContent = "点击「转盘抽签」决定本轮对象，或直接指定你 / Bot！";
      } else if (phase === "choose") {
        const who = target === "bot" ? "Bot" : "你";
        const sr = g.spin_result;
        const rollPrefix = (sr?.mode === "spin" && sr.human_roll && sr.bot_roll)
          ? `掷骰 ${sr.human_roll} vs ${sr.bot_roll} → `
          : "转盘定格：";
        spinText.textContent = `${rollPrefix}本轮由【${who}】接受挑战！请选择真心话或大冒险`;
      } else {
        const who = target === "bot" ? "Bot" : "你";
        spinText.textContent = `本轮对象：【${who}】· ${kind === "dare" ? "大冒险" : "真心话"}进行中`;
      }

      const choiceRow = document.getElementById("todChoiceRow");
      const cardStage = document.getElementById("todCardStage");
      choiceRow.hidden = !(g && !g.finished && phase === "choose");
      cardStage.hidden = !(g && !g.finished && phase === "reveal");

      document.getElementById("todChooseTruth").disabled = !canAct;
      document.getElementById("todChooseDare").disabled = !canAct;

      if (phase === "reveal" && g) {
        const bName = host.botName ? host.botName() : "Bot";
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
        document.getElementById("todCardHint").textContent = target === "bot"
          ? `${bName} 已在右侧聊天室回应本轮题目，满意后点击「完成打卡」！`
          : "可在右侧聊天室回复你的回答或打卡，然后点击下方进入下一轮。";
      }

      document.getElementById("todCompleteAction").disabled = !canAct;
      document.getElementById("todRerollAction").disabled = !canAct;
      document.getElementById("todSkipAction").disabled = !canAct;
      document.getElementById("todFinishAction").disabled = !canAct;
      document.getElementById("todStatsLine").textContent = `已完成：你 ${g?.completed_human || 0} · Bot ${g?.completed_bot || 0} · 跳过 ${g?.skipped || 0}`;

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
            const who = h?.target === "bot" ? "Bot" : "你";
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
        host.SoundFX.win();
        postGameAction("truth_or_dare/action", { action: "complete" }, "打卡失败");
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
