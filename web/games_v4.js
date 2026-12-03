(() => {
  "use strict";

  const JEWEL_SPECS = [
    { id: 0, name: "翠玉", symbol: "◆" },
    { id: 1, name: "琥珀", symbol: "●" },
    { id: 2, name: "绯红", symbol: "▲" },
    { id: 3, name: "蓝宝", symbol: "■" },
    { id: 4, name: "紫晶", symbol: "★" },
    { id: 5, name: "珍珠", symbol: "○" },
  ];

  const SHIP_LABELS = {
    carrier: "航母 (4)",
    cruiser: "巡洋舰 (3)",
    destroyer: "驱逐舰 (3)",
    submarine: "潜艇 (2)",
  };

  const SHIP_SPECS = {
    carrier: { size: 4, short: "航4" },
    cruiser: { size: 3, short: "巡3" },
    destroyer: { size: 3, short: "驱3" },
    submarine: { size: 2, short: "潜2" },
  };

  function buildShipCellMap(ships) {
    const map = new Map();
    if (!Array.isArray(ships)) return map;
    ships.forEach((ship) => {
      if (!ship) return;
      const shipId = String(ship.id || ship.ship_id || "").toLowerCase();
      const rawCells = Array.isArray(ship.cells) ? ship.cells : [];
      if (!rawCells.length) return;
      const ori = String(ship.orientation || "").toLowerCase() === "v"
        ? "v"
        : String(ship.orientation || "").toLowerCase() === "h"
        ? "h"
        : (rawCells.length > 1 && Number(rawCells[1][0]) !== Number(rawCells[0][0]) ? "v" : "h");
      const sorted = rawCells
        .map(([r, c]) => [Number(r), Number(c)])
        .sort((a, b) => (ori === "v" ? a[0] - b[0] : a[1] - b[1]));
      const total = sorted.length;
      sorted.forEach(([r, c], idx) => {
        const seg = total <= 1
          ? "single"
          : idx === 0
          ? "bow"
          : idx === total - 1
          ? "stern"
          : "mid";
        map.set(`${r},${c}`, {
          shipId,
          ori,
          seg,
          idx,
          size: total,
          sunk: Boolean(ship.sunk),
          short: SHIP_SPECS[shipId]?.short || String(total),
        });
      });
    });
    return map;
  }

  const DIE_PIPS = {
    1: ["p-center"],
    2: ["p-tl", "p-br"],
    3: ["p-tl", "p-center", "p-br"],
    4: ["p-tl", "p-tr", "p-bl", "p-br"],
    5: ["p-tl", "p-tr", "p-center", "p-bl", "p-br"],
    6: ["p-tl", "p-tr", "p-ml", "p-mr", "p-bl", "p-br"],
  };

  function createMiniDie(value, { highlightMatch = false, highlightWild = false } = {}) {
    const die = document.createElement("span");
    die.className = `mini-die${highlightMatch ? " is-match" : ""}${highlightWild ? " is-wild" : ""}`;
    die.setAttribute("aria-label", `${value} 点`);
    const pips = DIE_PIPS[value] || [];
    pips.forEach((pos) => {
      const pip = document.createElement("i");
      pip.className = `${pos}${value === 1 ? " ruby" : ""}`;
      die.appendChild(pip);
    });
    return die;
  }

  function createPegButton(colorIndex, { small = false, locked = false, empty = false, interactive = false, label = "" } = {}) {
    const el = document.createElement(interactive ? "button" : "span");
    if (interactive) el.type = "button";
    if (locked) {
      el.className = `mm-peg is-locked${small ? " is-sm" : ""}`;
      el.textContent = "?";
      el.setAttribute("aria-label", "未揭晓密码位");
      return el;
    }
    if (empty || colorIndex === null || colorIndex === undefined || colorIndex < 0) {
      el.className = `mm-peg is-empty${small ? " is-sm" : ""}`;
      el.textContent = "·";
      el.setAttribute("aria-label", label || "空槽位");
      return el;
    }
    const spec = JEWEL_SPECS[Number(colorIndex) % JEWEL_SPECS.length] || JEWEL_SPECS[0];
    el.className = `mm-peg c-${spec.id}${small ? " is-sm" : ""}`;
    el.textContent = spec.symbol;
    el.setAttribute("title", `${spec.name} (${spec.symbol})`);
    el.setAttribute("aria-label", label || `${spec.name}`);
    return el;
  }

  function heatMoodLabel(heat) {
    const v = Number(heat || 0);
    if (v >= 90) return "触手可及！";
    if (v >= 70) return "非常接近！";
    if (v >= 45) return "持续升温";
    if (v >= 20) return "微温线索";
    return "初探方向";
  }

  function createModule(host) {
    let busyLocal = false;

    // Liar's Dice UI state
    let liarsQty = 2;
    let liarsFace = 2;
    let lastLiarsBidKey = "";
    let lastLiarsRenderKey = "";

    // Battleship UI state
    let bsSelectedShip = "carrier";
    let bsOrientation = "h";
    let bsHoverCoord = null;
    let bsHumanCellEls = [];
    let lastBsRenderKey = "";

    // Mastermind UI state
    let mmCurrentGuess = [null, null, null, null];
    let mmSecretDraft = [0, 1, 2, 3];
    let lastMmRenderKey = "";

    // 20 Questions UI state
    let lastTqHistoryKey = "";
    let lastTqTagsKey = "";

    // Connect4 physics drop animation state
    let c4DropAnim = null;
    let c4HoverCol = -1;

    function resetTransient() {
      lastLiarsBidKey = "";
      lastLiarsRenderKey = "";
      bsHoverCoord = null;
      bsHumanCellEls = [];
      lastBsRenderKey = "";
      lastMmRenderKey = "";
      lastTqHistoryKey = "";
      lastTqTagsKey = "";
      c4DropAnim = null;
      c4HoverCol = -1;
    }

    /* ======================================================================
       Game 9: 大话骰 (Liar's Dice 1v1)
       ====================================================================== */
    function minNextBid(currentBid, totalDice) {
      if (!currentBid) return { qty: 1, face: 2 };
      const q = Number(currentBid.quantity || 1);
      const f = Number(currentBid.face || 1);
      if (f < 6) return { qty: q, face: f + 1 };
      return { qty: Math.min(Math.max(1, totalDice), q + 1), face: 1 };
    }

    function isBidStrictlyHigher(qty, face, currentBid, totalDice) {
      if (qty < 1 || qty > Math.max(1, totalDice) || face < 1 || face > 6) return false;
      if (!currentBid) return true;
      const cq = Number(currentBid.quantity || 0);
      const cf = Number(currentBid.face || 0);
      return qty > cq || (qty === cq && face > cf);
    }

    function clampLiarsBid(game) {
      const total = Math.max(1, Number(game?.total_dice || 10));
      const cur = game?.current_bid || null;
      if (!isBidStrictlyHigher(liarsQty, liarsFace, cur, total)) {
        const next = minNextBid(cur, total);
        liarsQty = next.qty;
        liarsFace = next.face;
      }
      if (liarsQty > total) liarsQty = total;
      if (liarsQty < 1) liarsQty = 1;
    }

    function updateLiarsBidControlsUI(game) {
      const room = host.getRoom();
      const total = Math.max(1, Number(game?.total_dice || 10));
      const cur = game?.current_bid || null;
      const canAct = Boolean(
        room?.is_player && room.status === "active" && game && !game.finished
        && game.phase === "bidding" && game.turn === "human" && !busyLocal
      );

      document.getElementById("liarsBidQty").textContent = String(liarsQty);
      document.getElementById("liarsQtyMinus").disabled = !canAct || liarsQty <= (cur ? Number(cur.quantity || 1) : 1);
      document.getElementById("liarsQtyPlus").disabled = !canAct || liarsQty >= total;

      document.querySelectorAll("[data-liars-face]").forEach((btn) => {
        const f = Number(btn.dataset.liarsFace);
        const valid = isBidStrictlyHigher(liarsQty, f, cur, total);
        btn.disabled = !canAct || !valid;
        btn.classList.toggle("is-active", f === liarsFace);
      });

      const validNow = isBidStrictlyHigher(liarsQty, liarsFace, cur, total);
      document.getElementById("liarsBidAction").disabled = !canAct || !validNow;
      document.getElementById("liarsBidBtnLabel").textContent = `叫点：${liarsQty} 个 ${liarsFace}`;
      document.getElementById("liarsChallengeAction").disabled = !canAct || !cur;
    }

    function renderLiarsDice() {
      const room = host.getRoom();
      if (room?.game_type !== "liars_dice") return;
      const game = room.game;
      const round = Number(game?.round_number || 1);
      const totalDice = Number(game?.total_dice || (Number(game?.starting_dice || 5) * 2));
      const startingDice = Number(game?.starting_dice || 5);
      const humanCount = Number(game?.human_dice_count ?? startingDice);
      const botCount = Number(game?.bot_dice_count ?? startingDice);
      const phase = game?.phase || "bidding";

      document.getElementById("liarsRoundPill").textContent = `第 ${round} 轮`;
      const wildPill = document.getElementById("liarsWildPill");
      if (game?.ones_wild === false) {
        wildPill.textContent = "纯点数 · 无万能 1";
        wildPill.className = "v4-accent-pill is-jade";
      } else if (game?.wild_active === false) {
        wildPill.textContent = "斋局（本轮 1 不万能）";
        wildPill.className = "v4-accent-pill is-danger";
      } else {
        wildPill.textContent = "1 点万能";
        wildPill.className = "v4-accent-pill is-gold";
      }

      // Auto-advance bid selector whenever server's current_bid or round changes
      const bidKey = `${round}:${game?.current_bid ? `${game.current_bid.quantity}x${game.current_bid.face}` : "none"}:${totalDice}`;
      if (bidKey !== lastLiarsBidKey) {
        lastLiarsBidKey = bidKey;
        const next = minNextBid(game?.current_bid, totalDice);
        liarsQty = next.qty;
        liarsFace = next.face;
      }
      clampLiarsBid(game);

      const renderKey = JSON.stringify({
        phase,
        round,
        turn: game?.turn,
        hDice: game?.human_dice || [],
        bDice: game?.bot_dice || [],
        hc: humanCount,
        bc: botCount,
        cur: game?.current_bid || null,
        rev: game?.last_reveal || null,
        hist: game?.bid_history || [],
        fin: Boolean(game?.finished),
        win: game?.winner || "",
        isPlayer: room.is_player,
      });

      if (renderKey !== lastLiarsRenderKey) {
        lastLiarsRenderKey = renderKey;

        // Remaining dice pips
        const renderPips = (elId, count, isBot) => {
          const el = document.getElementById(elId);
          el.replaceChildren();
          for (let i = 0; i < startingDice; i += 1) {
            const dot = document.createElement("span");
            dot.className = `liars-pip-dot${isBot ? " bot" : ""}${i >= count ? " lost" : ""}`;
            el.appendChild(dot);
          }
        };
        renderPips("liarsBotPips", botCount, true);
        renderPips("liarsHumanPips", humanCount, false);

        const reveal = phase !== "bidding" ? game?.last_reveal : null;
        const matchFace = reveal?.bid ? Number(reveal.bid.face) : 0;
        const wildActive = reveal ? Boolean(reveal.wild_active) : Boolean(game?.wild_active);

        // Bot shaker cup & revealed dice
        const botCup = document.getElementById("liarsBotCup");
        const botDiceEl = document.getElementById("liarsBotDice");
        const showBotDice = (phase === "reveal" || phase === "finished") && Array.isArray(game?.bot_dice) && game.bot_dice.length > 0;
        botCup.classList.toggle("is-lifted", showBotDice);
        botDiceEl.replaceChildren();
        if (showBotDice) {
          game.bot_dice.forEach((v) => {
            const isWild = wildActive && v === 1 && matchFace !== 1;
            const isMatch = matchFace > 0 && v === matchFace;
            botDiceEl.appendChild(createMiniDie(v, { highlightMatch: isMatch, highlightWild: isWild }));
          });
        }

        // Human private dice
        const humanDiceEl = document.getElementById("liarsHumanDice");
        humanDiceEl.replaceChildren();
        const hDice = Array.isArray(game?.human_dice) ? game.human_dice : [];
        if (hDice.length) {
          hDice.forEach((v) => {
            const isWild = matchFace > 0 && wildActive && v === 1 && matchFace !== 1;
            const isMatch = matchFace > 0 && v === matchFace;
            humanDiceEl.appendChild(createMiniDie(v, { highlightMatch: isMatch, highlightWild: isWild }));
          });
        } else {
          const note = document.createElement("span");
          note.className = "tq-tag-empty";
          note.textContent = room.is_player ? "等待开局摇骰" : "玩家手骰已保密（开盅后公开）";
          humanDiceEl.appendChild(note);
        }

        // Center current bid banner
        const cur = game?.current_bid;
        const bidDisplay = document.getElementById("liarsCurrentBid");
        if (!game) {
          bidDisplay.textContent = "等待开局摇盅";
        } else if (cur) {
          const who = cur.actor === "human" ? "你" : "Bot";
          bidDisplay.textContent = `${who}叫：${cur.quantity} 个 ${cur.face} 点`;
        } else {
          bidDisplay.textContent = game.turn === "human" ? "轮到你先手起叫" : "Bot 正在思考起叫…";
        }
        document.getElementById("liarsTotalInfo").textContent = `场上剩余 ${totalDice} 颗骰子（你 ${humanCount} · Bot ${botCount}）`;

        // Reveal summary card
        const revCard = document.getElementById("liarsRevealCard");
        if (reveal) {
          revCard.hidden = false;
          const challenger = reveal.challenger === "human" ? "你" : "Bot";
          const loser = reveal.loser === "human" ? "你" : "Bot";
          document.getElementById("liarsRevealTitle").textContent = `${challenger}选择开盅！实际共有 ${reveal.actual_count} 个 ${reveal.bid?.face || "?"} 点`;
          document.getElementById("liarsRevealDetail").textContent = `原叫点 ${reveal.bid?.quantity || "?"} 个 ${reveal.bid?.face || "?"} 点（${reveal.wild_active ? "含 1 点万能" : "斋局不含万能"}）→ ${loser} 失掉 1 颗骰子。`;
        } else {
          revCard.hidden = true;
        }

        // Bid history chips
        const histEl = document.getElementById("liarsHistory");
        histEl.replaceChildren();
        const hist = Array.isArray(game?.bid_history) ? game.bid_history.slice(-10) : [];
        if (!hist.length) {
          const empty = document.createElement("span");
          empty.className = "tq-tag-empty";
          empty.textContent = "本轮叫点记录会显示在这里";
          histEl.appendChild(empty);
        } else {
          hist.forEach((b) => {
            const chip = document.createElement("span");
            chip.className = `v4-chip-event ${b.actor || ""}`;
            chip.textContent = `${b.actor === "human" ? "你" : "Bot"} ${b.quantity}×${b.face}`;
            histEl.appendChild(chip);
          });
        }
      }

      const bidControls = document.getElementById("liarsBidControls");
      const bidAction = document.getElementById("liarsBidAction");
      const chalAction = document.getElementById("liarsChallengeAction");
      const nextRoundAction = document.getElementById("liarsNextRoundAction");

      const inReveal = phase === "reveal" && !game?.finished;
      bidControls.hidden = inReveal || Boolean(game?.finished) || !game;
      bidAction.hidden = inReveal;
      chalAction.hidden = inReveal;
      nextRoundAction.hidden = !inReveal;
      nextRoundAction.disabled = !room.is_player || busyLocal;
      updateLiarsBidControlsUI(game);
    }

    async function liarsAction(payload) {
      const room = host.getRoom();
      if (busyLocal || room?.game_type !== "liars_dice") return;
      busyLocal = true;
      renderLiarsDice();
      try {
        if (payload.action === "challenge") host.SoundFX.capture();
        else host.SoundFX.dice();
        const data = await host.request("POST", "liars_dice/action", {
          visitor_token: host.getVisitorToken(),
          ...payload,
        });
        host.setRoom(data.room);
      } catch (error) {
        try { await host.loadState(); } catch (_err) { /* polling recovers */ }
        host.showToast(error?.message || "操作失败");
      } finally {
        busyLocal = false;
        host.render();
      }
    }

    /* ======================================================================
       Game 10: 海战棋 (Battleship 1v1 — Emerald Sonar Radar)
       ====================================================================== */
    function updateBattleshipHoverPreview() {
      if (!bsHumanCellEls.length) return;
      bsHumanCellEls.forEach((cell) => {
        cell.classList.remove("is-preview-valid", "is-preview-invalid");
        delete cell.dataset.previewOri;
        delete cell.dataset.previewSeg;
      });
      const room = host.getRoom();
      const game = room?.game;
      if (
        !bsHoverCoord
        || room?.game_type !== "battleship"
        || !game
        || game.phase !== "setup"
        || !room.is_player
        || room.status !== "active"
        || busyLocal
      ) {
        return;
      }
      const [startR, startC] = bsHoverCoord;
      const spec = SHIP_SPECS[bsSelectedShip] || { size: 3 };
      const size = spec.size;
      const footprint = [];
      let inBounds = true;
      for (let i = 0; i < size; i += 1) {
        const r = bsOrientation === "v" ? startR + i : startR;
        const c = bsOrientation === "h" ? startC + i : startC;
        if (r < 0 || r >= 8 || c < 0 || c >= 8) {
          inBounds = false;
        } else {
          footprint.push({ r, c, idx: i });
        }
      }
      const otherOccupied = new Set();
      (Array.isArray(game.human_ships) ? game.human_ships : []).forEach((ship) => {
        const sid = String(ship?.id || ship?.ship_id || "").toLowerCase();
        if (sid === bsSelectedShip) return;
        (Array.isArray(ship?.cells) ? ship.cells : []).forEach(([sr, sc]) => {
          otherOccupied.add(`${sr},${sc}`);
        });
      });
      const valid = inBounds && footprint.every(({ r, c }) => !otherOccupied.has(`${r},${c}`));
      footprint.forEach(({ r, c, idx }) => {
        const el = bsHumanCellEls[r * 8 + c];
        if (!el) return;
        el.classList.add(valid ? "is-preview-valid" : "is-preview-invalid");
        el.dataset.previewOri = bsOrientation;
        el.dataset.previewSeg = size <= 1
          ? "single"
          : idx === 0
          ? "bow"
          : idx === size - 1
          ? "stern"
          : "mid";
      });
    }

    function renderBattleship() {
      const room = host.getRoom();
      if (room?.game_type !== "battleship") return;
      const game = room.game;
      const phase = game?.phase || "setup";

      const enemyRem = Number(game?.enemy_ships_remaining ?? 4);
      const humanRem = Number(game?.human_ships_remaining ?? 4);
      document.getElementById("bsEnemyRemaining").textContent = `敌舰 ${enemyRem}/4`;
      document.getElementById("bsHumanRemaining").textContent = `我舰 ${humanRem}/4`;
      document.getElementById("bsEnemyStats").textContent = `已开火 ${game?.shots_fired_human ?? 0} 发`;
      document.getElementById("bsHumanStats").textContent = `敌方开火 ${game?.shots_fired_bot ?? 0} 发`;

      const setupBar = document.getElementById("bsSetupBar");
      const inSetup = Boolean(game && phase === "setup" && room.is_player && room.status === "active");
      setupBar.hidden = !inSetup;
      if (!inSetup) bsHoverCoord = null;
      document.getElementById("bsRotateLabel").textContent = bsOrientation === "h" ? "方向：横向 (R)" : "方向：纵向 (R)";
      document.getElementById("bsHumanGridTitle").textContent = inSetup
        ? "我方海域（悬停预览 · R 旋转）"
        : "我方舰队海域";

      const banner = document.getElementById("bsStatusBanner");
      if (!game) {
        banner.textContent = "点击右侧「开始新一局」进入舰队布阵。";
      } else if (phase === "setup") {
        banner.textContent = room.is_player
          ? "布阵阶段：选择下方舰船后在我方海域悬停预览整船占格并点击摆放（右键或按 R 旋转），就绪后点击开战！"
          : "玩家正在部署舰队，稍后正式开战…";
      } else if (game.finished) {
        banner.textContent = game.winner === "human"
          ? "全歼敌舰！深海雷达锁定胜局！"
          : "我方舰队已全数沉没，敌方完整阵型已揭晓。";
      } else {
        const lastH = game.last_human_shot;
        if (lastH) {
          const coord = `${String.fromCharCode(65 + Number(lastH.col || 0))}${Number(lastH.row || 0) + 1}`;
          const sunkObj = lastH.sunk_ship;
          const sunkId = typeof sunkObj === "string" ? sunkObj : (sunkObj?.id || sunkObj?.ship_id || "");
          const sunkLabel = (typeof sunkObj === "object" && sunkObj?.name)
            ? `${sunkObj.name}${sunkObj.size ? ` (${sunkObj.size})` : ""}`
            : (SHIP_LABELS[sunkId] || sunkId);
          const outcome = sunkId
            ? `击沉敌方 ${sunkLabel}！`
            : lastH.hit ? "直接命中！" : "落水未中";
          banner.textContent = `上发 ${coord}：${outcome} · 点击敌方海域继续开火`;
        } else {
          banner.textContent = "雷达已锁定！点击左侧敌方海域任意未知格点发射炮弹。";
        }
      }

      const renderKey = JSON.stringify({
        phase,
        eBoard: game?.enemy_board || [],
        hBoard: game?.human_board || [],
        eSunk: game?.enemy_ships_sunk || [],
        eShips: game?.enemy_ships || [],
        hShips: game?.human_ships || [],
        lastH: game?.last_human_shot || null,
        lastB: game?.last_bot_shot || null,
        selShip: bsSelectedShip,
        ori: bsOrientation,
        canFire: Boolean(room.is_player && room.status === "active" && phase === "playing" && !game?.finished && !busyLocal),
        inSetup,
      });
      if (renderKey === lastBsRenderKey) return;
      lastBsRenderKey = renderKey;

      // Setup ship selector buttons with mini hull silhouette bars
      const selector = document.getElementById("bsShipSelector");
      selector.replaceChildren();
      ["carrier", "cruiser", "destroyer", "submarine"].forEach((shipId) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `bs-ship-btn${bsSelectedShip === shipId ? " is-active" : ""}`;
        btn.dataset.shipId = shipId;
        const mini = document.createElement("span");
        mini.className = "bs-mini-hull";
        mini.setAttribute("aria-hidden", "true");
        const count = SHIP_SPECS[shipId]?.size || 2;
        for (let i = 0; i < count; i += 1) {
          mini.appendChild(document.createElement("i"));
        }
        const lbl = document.createElement("span");
        lbl.textContent = SHIP_LABELS[shipId];
        btn.append(mini, lbl);
        btn.addEventListener("click", () => {
          bsSelectedShip = shipId;
          lastBsRenderKey = "";
          renderBattleship();
        });
        selector.appendChild(btn);
      });

      const canFire = Boolean(
        room.is_player && room.status === "active" && game && phase === "playing" && !game.finished && !busyLocal
      );
      const cellClass = (val) => (
        val === 4 ? "cell-sunk" : val === 3 ? "cell-hit" : val === 2 ? "cell-miss" : val === 1 ? "cell-ship" : ""
      );

      const enemyKnownShips = Array.isArray(game?.enemy_ships) && game.enemy_ships.length
        ? game.enemy_ships
        : (Array.isArray(game?.enemy_ships_sunk) ? game.enemy_ships_sunk : []);
      const enemyShipMap = buildShipCellMap(enemyKnownShips);
      const humanShipMap = buildShipCellMap(game?.human_ships || []);

      const appendHullAndMarker = (cell, val, shipSeg) => {
        if (shipSeg) {
          cell.classList.add("has-hull");
          cell.dataset.shipId = shipSeg.shipId;
          cell.dataset.shipOri = shipSeg.ori;
          cell.dataset.shipSeg = shipSeg.seg;
          const hull = document.createElement("span");
          hull.className = "bs-hull";
          hull.setAttribute("aria-hidden", "true");
          if (shipSeg.seg === "bow") {
            const tag = document.createElement("span");
            tag.className = "bs-hull-tag";
            tag.textContent = shipSeg.short;
            hull.appendChild(tag);
          }
          cell.appendChild(hull);
        }
        if (val === 2 || val === 3 || val === 4) {
          const mark = document.createElement("span");
          mark.className = `bs-shot-mark is-${val === 4 ? "sunk" : val === 3 ? "hit" : "miss"}`;
          mark.setAttribute("aria-hidden", "true");
          if (val === 3) mark.textContent = "✕";
          else if (val === 4) mark.textContent = "✹";
          cell.appendChild(mark);
        }
      };

      // Enemy 8x8 grid
      const enemyGrid = document.getElementById("bsEnemyGrid");
      enemyGrid.replaceChildren();
      const eBoard = Array.isArray(game?.enemy_board) && game.enemy_board.length === 8
        ? game.enemy_board
        : Array.from({ length: 8 }, () => Array(8).fill(0));
      for (let r = 0; r < 8; r += 1) {
        for (let c = 0; c < 8; c += 1) {
          const val = Number(eBoard[r]?.[c] || 0);
          const shipSeg = enemyShipMap.get(`${r},${c}`) || null;
          const cell = document.createElement("button");
          cell.type = "button";
          const isLast = game?.last_human_shot && game.last_human_shot.row === r && game.last_human_shot.col === c;
          cell.className = `bs-cell ${cellClass(val)}${isLast ? " is-last-shot" : ""}`;
          cell.disabled = !canFire || val === 2 || val === 3 || val === 4;
          cell.setAttribute("aria-label", `敌方海域 ${String.fromCharCode(65 + c)}${r + 1}`);
          appendHullAndMarker(cell, val, shipSeg);
          if (!cell.disabled) {
            cell.addEventListener("click", () => battleshipFire(r, c));
          }
          enemyGrid.appendChild(cell);
        }
      }

      // Human 8x8 grid
      const humanGrid = document.getElementById("bsHumanGrid");
      humanGrid.classList.toggle("is-setup", inSetup);
      humanGrid.replaceChildren();
      bsHumanCellEls = [];
      const hBoard = Array.isArray(game?.human_board) && game.human_board.length === 8
        ? game.human_board
        : Array.from({ length: 8 }, () => Array(8).fill(0));
      for (let r = 0; r < 8; r += 1) {
        for (let c = 0; c < 8; c += 1) {
          const val = Number(hBoard[r]?.[c] || 0);
          const shipSeg = humanShipMap.get(`${r},${c}`) || null;
          const cell = document.createElement("button");
          cell.type = "button";
          const isLast = game?.last_bot_shot && game.last_bot_shot.row === r && game.last_bot_shot.col === c;
          cell.className = `bs-cell ${cellClass(val)}${isLast ? " is-last-shot" : ""}`;
          cell.disabled = !inSetup || busyLocal;
          cell.setAttribute("aria-label", `我方海域 ${String.fromCharCode(65 + c)}${r + 1}`);
          appendHullAndMarker(cell, val, shipSeg);
          if (inSetup && !busyLocal) {
            cell.addEventListener("pointerenter", () => {
              bsHoverCoord = [r, c];
              updateBattleshipHoverPreview();
            });
            cell.addEventListener("click", () => battleshipSetup({
              action: "place",
              ship_id: bsSelectedShip,
              row: r,
              col: c,
              orientation: bsOrientation,
            }));
          }
          bsHumanCellEls.push(cell);
          humanGrid.appendChild(cell);
        }
      }
      updateBattleshipHoverPreview();

      // Fleet status chips with per-ship color swatch
      const sunkEnemySet = new Set(
        (Array.isArray(game?.enemy_ships_sunk) ? game.enemy_ships_sunk : [])
          .map((s) => (typeof s === "string" ? s : (s?.id || s?.ship_id || ""))),
      );
      const sunkList = document.getElementById("bsSunkList");
      sunkList.replaceChildren();
      ["carrier", "cruiser", "destroyer", "submarine"].forEach((id) => {
        const chip = document.createElement("span");
        chip.className = `bs-fleet-chip${sunkEnemySet.has(id) ? " is-sunk" : ""}`;
        chip.dataset.shipId = id;
        chip.textContent = SHIP_LABELS[id];
        sunkList.appendChild(chip);
      });

      const humanFleetList = document.getElementById("bsHumanFleetList");
      humanFleetList.replaceChildren();
      const hShips = Array.isArray(game?.human_ships) ? game.human_ships : [];
      ["carrier", "cruiser", "destroyer", "submarine"].forEach((id) => {
        const info = hShips.find((s) => s.id === id || s.ship_id === id);
        const chip = document.createElement("span");
        chip.className = `bs-fleet-chip${info?.sunk ? " is-sunk" : ""}`;
        chip.dataset.shipId = id;
        chip.textContent = SHIP_LABELS[id];
        humanFleetList.appendChild(chip);
      });
    }

    async function battleshipSetup(payload) {
      const room = host.getRoom();
      if (busyLocal || room?.game_type !== "battleship") return;
      busyLocal = true;
      lastBsRenderKey = "";
      renderBattleship();
      try {
        host.SoundFX.chime();
        const data = await host.request("POST", "battleship/setup", {
          visitor_token: host.getVisitorToken(),
          ...payload,
        });
        host.setRoom(data.room);
      } catch (error) {
        host.showToast(error?.message || "布阵失败，请换个位置或方向");
      } finally {
        busyLocal = false;
        host.render();
      }
    }

    async function battleshipFire(row, col) {
      const room = host.getRoom();
      if (busyLocal || room?.game_type !== "battleship") return;
      busyLocal = true;
      lastBsRenderKey = "";
      renderBattleship();
      try {
        const data = await host.request("POST", "battleship/fire", {
          visitor_token: host.getVisitorToken(),
          row,
          col,
        });
        if (data.sunk_ship || data.hit) host.SoundFX.capture();
        else host.SoundFX.flip();
        host.setRoom(data.room);
      } catch (error) {
        try { await host.loadState(); } catch (_err) { /* polling recovers */ }
        host.showToast(error?.message || "开火失败");
      } finally {
        busyLocal = false;
        host.render();
      }
    }

    /* ======================================================================
       Game 11: 四子棋 (Connect4 1v1 — Gravity Drop + Elastic Bounce Physics)
       ====================================================================== */
    function connect4Metrics(width, height) {
      const padX = 42;
      const topBar = 72;
      const padBottom = 42;
      const boardW = width - padX * 2;
      const boardH = height - topBar - padBottom;
      const cell = Math.min(boardW / 7, boardH / 6);
      const gridW = cell * 7;
      const gridH = cell * 6;
      const startX = (width - gridW) / 2;
      const startY = topBar + (boardH - gridH) / 2;
      return { startX, startY, gridW, gridH, cell };
    }

    function onConnect4Transition(oldRoom, nextRoom) {
      const lastMove = nextRoom?.game?.last_move;
      if (!oldRoom || !Array.isArray(lastMove) || lastMove.length < 2 || host.isLiteEffects()) return;
      const [row, col] = lastMove;
      const color = nextRoom.game.board?.[row]?.[col];
      if (!color) return;
      c4DropAnim = {
        row,
        col,
        color,
        yOffset: -(row + 1.4),
        vy: 0,
        lastTime: performance.now(),
        bounces: 0,
      };
      host.startBoardAnimation();
    }

    function stepConnect4Animation(now) {
      if (!c4DropAnim) return false;
      const dt = Math.min(0.05, Math.max(0.001, (now - c4DropAnim.lastTime) / 1000));
      c4DropAnim.lastTime = now;
      c4DropAnim.vy += 38 * dt;
      c4DropAnim.yOffset += c4DropAnim.vy * dt;
      if (c4DropAnim.yOffset >= 0) {
        c4DropAnim.yOffset = 0;
        if (Math.abs(c4DropAnim.vy) > 3.2 && c4DropAnim.bounces < 2) {
          c4DropAnim.vy = -c4DropAnim.vy * 0.36;
          c4DropAnim.bounces += 1;
        } else {
          c4DropAnim = null;
          return false;
        }
      }
      return true;
    }

    function drawConnect4Disc(ctx, cx, cy, radius, color, alpha = 1) {
      ctx.save();
      ctx.globalAlpha = alpha;
      const grad = ctx.createRadialGradient(cx - radius * 0.32, cy - radius * 0.34, radius * 0.08, cx, cy, radius);
      if (color === 1) {
        grad.addColorStop(0, "#fca5a5");
        grad.addColorStop(0.38, "#ef4444");
        grad.addColorStop(1, "#991b1b");
      } else {
        grad.addColorStop(0, "#fef9c3");
        grad.addColorStop(0.42, "#f5b841");
        grad.addColorStop(1, "#b45309");
      }
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();

      // Sculpted recessed inner ring
      ctx.beginPath();
      ctx.arc(cx, cy, radius * 0.72, 0, Math.PI * 2);
      ctx.strokeStyle = color === 1 ? "rgba(255, 226, 226, 0.34)" : "rgba(255, 251, 235, 0.5)";
      ctx.lineWidth = 2.4;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(cx, cy, radius * 0.96, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(0, 0, 0, 0.28)";
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.restore();
    }

    function drawConnect4(ctx, width, height, pendingMove, now) {
      const room = host.getRoom();
      const game = room?.game;
      const isLight = host.getTheme() === "light";
      const { startX, startY, gridW, gridH, cell } = connect4Metrics(width, height);
      const radius = cell * 0.39;

      ctx.clearRect(0, 0, width, height);

      // Rich backdrop
      const bg = ctx.createLinearGradient(0, 0, 0, height);
      if (isLight) {
        bg.addColorStop(0, "#eef5f1");
        bg.addColorStop(1, "#d5e6de");
      } else {
        bg.addColorStop(0, "#0f222a");
        bg.addColorStop(1, "#08141a");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, width, height);

      const replay = host.getReplayOverride();
      const cells = replay
        ? replay.board
        : (Array.isArray(game?.board) && game.board.length === 6
          ? game.board.map((r) => r.slice())
          : Array.from({ length: 6 }, () => Array(7).fill(0)));

      if (!replay && pendingMove?.kind === "connect4") {
        if (pendingMove.row >= 0 && pendingMove.row < 6) {
          cells[pendingMove.row][pendingMove.column] = pendingMove.color;
        }
      }

      const canInteract = Boolean(
        !replay && !pendingMove && room?.is_player && room.status === "active"
        && game && !game.finished && game.turn === game.human_color
      );

      // Hovered column spotlight + poised disc above frame
      if (canInteract && c4HoverCol >= 0 && c4HoverCol < 7 && cells[0][c4HoverCol] === 0) {
        const colX = startX + c4HoverCol * cell;
        ctx.save();
        ctx.fillStyle = isLight ? "rgba(20, 133, 93, 0.09)" : "rgba(34, 197, 139, 0.11)";
        host.roundedRectPath(ctx, colX + 3, startY - 4, cell - 6, gridH + 8, 14);
        ctx.fill();
        ctx.restore();
        drawConnect4Disc(ctx, colX + cell / 2, startY - radius - 10, radius * 0.9, game.human_color, 0.88);
      }

      // Sculpted vertical glass cabinet frame
      ctx.save();
      const frameGrad = ctx.createLinearGradient(startX, startY, startX + gridW, startY + gridH);
      if (isLight) {
        frameGrad.addColorStop(0, "#1c6d52");
        frameGrad.addColorStop(1, "#124c39");
      } else {
        frameGrad.addColorStop(0, "#174b3e");
        frameGrad.addColorStop(0.5, "#113a30");
        frameGrad.addColorStop(1, "#0c2b24");
      }
      host.roundedRectPath(ctx, startX - 14, startY - 12, gridW + 28, gridH + 24, 22);
      ctx.fillStyle = frameGrad;
      ctx.shadowColor = "rgba(2, 10, 14, 0.48)";
      ctx.shadowBlur = 24;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = isLight ? "rgba(255, 255, 255, 0.42)" : "rgba(110, 231, 183, 0.34)";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Column numbers cleanly centered below cabinet rim
      ctx.fillStyle = isLight ? "rgba(22, 68, 52, 0.72)" : "rgba(210, 238, 224, 0.68)";
      ctx.font = '700 13px "JetBrains Mono", ui-monospace, monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let c = 0; c < 7; c += 1) {
        ctx.fillText(String(c + 1), startX + (c + 0.5) * cell, startY + gridH + 26);
      }
      ctx.restore();

      // Porthole wells + static discs (falling disc drawn after so it glides cleanly past every row)
      let fallingDisc = null;
      for (let r = 0; r < 6; r += 1) {
        for (let c = 0; c < 7; c += 1) {
          const cx = startX + (c + 0.5) * cell;
          const cy = startY + (r + 0.5) * cell;

          // Recessed empty porthole
          ctx.save();
          ctx.beginPath();
          ctx.arc(cx, cy, radius + 2, 0, Math.PI * 2);
          ctx.fillStyle = isLight ? "#dfebe5" : "#08141a";
          ctx.fill();
          ctx.strokeStyle = "rgba(255, 255, 255, 0.14)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.restore();

          const val = Number(cells[r]?.[c] || 0);
          if (!val) continue;
          if (!replay && c4DropAnim && c4DropAnim.row === r && c4DropAnim.col === c) {
            fallingDisc = { cx, cy: cy + c4DropAnim.yOffset * cell, val };
            continue;
          }
          drawConnect4Disc(ctx, cx, cy, radius, val, 1);
        }
      }
      if (fallingDisc) {
        drawConnect4Disc(ctx, fallingDisc.cx, fallingDisc.cy, radius, fallingDisc.val, 1);
      }

      // Last move indicator ring
      const lastMove = replay
        ? replay.lastMove
        : pendingMove?.kind === "connect4"
        ? [pendingMove.row, pendingMove.column]
        : game?.last_move;
      if (Array.isArray(lastMove) && lastMove.length >= 2) {
        const lx = startX + (lastMove[1] + 0.5) * cell;
        const ly = startY + (lastMove[0] + 0.5) * cell;
        ctx.save();
        ctx.beginPath();
        ctx.arc(lx, ly, radius * 0.42, 0, Math.PI * 2);
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.restore();
      }

      // Glowing 4-in-a-row winning beam
      const showWin = !replay || replay.isFinal;
      const winLine = showWin && Array.isArray(game?.win_line) && game.win_line.length >= 4 ? game.win_line : null;
      if (winLine) {
        const first = winLine[0];
        const last = winLine[winLine.length - 1];
        const x1 = startX + (first[1] + 0.5) * cell;
        const y1 = startY + (first[0] + 0.5) * cell;
        const x2 = startX + (last[1] + 0.5) * cell;
        const y2 = startY + (last[0] + 0.5) * cell;
        ctx.save();
        ctx.lineCap = "round";
        ctx.lineWidth = 12;
        ctx.strokeStyle = "#f0b95b";
        ctx.shadowColor = "rgba(240, 185, 91, 0.9)";
        ctx.shadowBlur = 20;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
        ctx.lineWidth = 4;
        ctx.strokeStyle = "#fffbeb";
        ctx.stroke();
        ctx.restore();
      }
    }

    function hoverConnect4(x, width, height) {
      const { startX, gridW, cell } = connect4Metrics(width, height);
      const col = x >= startX && x <= startX + gridW ? Math.floor((x - startX) / cell) : -1;
      const changed = col !== c4HoverCol;
      c4HoverCol = col;
      return changed;
    }

    function clearConnect4Hover() {
      const changed = c4HoverCol !== -1;
      c4HoverCol = -1;
      return changed;
    }

    function findLandingRow(boardCells, col) {
      for (let r = 5; r >= 0; r -= 1) {
        if (!boardCells?.[r]?.[col]) return r;
      }
      return -1;
    }

    async function moveConnect4(x, width, height, setPending) {
      const room = host.getRoom();
      const game = room?.game;
      if (!game || game.turn !== game.human_color) return;
      const { startX, gridW, cell } = connect4Metrics(width, height);
      if (x < startX || x > startX + gridW) return;
      const col = Math.floor((x - startX) / cell);
      if (col < 0 || col > 6) return;
      const row = findLandingRow(game.board, col);
      if (row < 0) {
        host.showToast("这一列已经放满了，请选择其他列");
        return;
      }
      c4HoverCol = -1;
      host.SoundFX.wood();
      if (!host.isLiteEffects()) {
        c4DropAnim = { row, col, color: game.human_color, yOffset: -(row + 1.4), vy: 0, lastTime: performance.now(), bounces: 0 };
        host.startBoardAnimation();
      }
      setPending({ kind: "connect4", row, column: col, color: game.human_color });
      host.render();
      try {
        const data = await host.request("POST", "connect4/move", {
          visitor_token: host.getVisitorToken(),
          column: col,
        });
        setPending(null);
        host.setRoom(data.room);
      } catch (error) {
        setPending(null);
        try { await host.loadState(); } catch (_err) { /* polling recovers */ }
        host.showToast(error?.message || "无法落子");
      } finally {
        host.render();
      }
    }

    /* ======================================================================
       Game 12: 珠玑妙算 (Mastermind 1v1 — Luxury Jewel Vault)
       ====================================================================== */
    function renderMmRow(entry, index) {
      const row = document.createElement("div");
      row.className = `mm-row${Number(entry.exact) === 4 ? " is-solved" : ""}`;
      const idx = document.createElement("span");
      idx.className = "mm-row-idx";
      idx.textContent = `#${index + 1}`;

      const pegs = document.createElement("div");
      pegs.className = "mm-row-pegs";
      (Array.isArray(entry.guess) ? entry.guess : []).forEach((c) => {
        pegs.appendChild(createPegButton(c, { small: true }));
      });

      const pins = document.createElement("div");
      pins.className = "mm-pins";
      const exact = Number(entry.exact || 0);
      const misplaced = Number(entry.misplaced || 0);
      for (let i = 0; i < 4; i += 1) {
        const pin = document.createElement("span");
        pin.className = `mm-pin${i < exact ? " exact" : i < exact + misplaced ? " misplaced" : ""}`;
        pins.appendChild(pin);
      }

      const score = document.createElement("span");
      score.className = "mm-row-score";
      score.textContent = `${exact}A${misplaced}B`;

      row.append(idx, pegs, pins, score);
      return row;
    }

    function renderMastermind() {
      const room = host.getRoom();
      if (room?.game_type !== "mastermind") return;
      const game = room.game;
      const mode = game?.mode || "crack";
      const phase = game?.phase || "playing";
      const allowDup = game?.allow_duplicates !== false;
      const maxAttempts = Number(game?.max_attempts || 10);
      const remaining = Number(game?.attempts_remaining ?? maxAttempts);

      document.getElementById("mmAttemptsPill").textContent = game?.finished
        ? (game.winner === "human" ? "破译成功" : game.winner === "bot" ? "Bot 胜出" : "已结束")
        : `剩余 ${remaining} / ${maxAttempts} 次`;
      document.getElementById("mmRuleNote").textContent = `${allowDup ? "允许重复色" : "四色互不重复"} · ● 全对 ○ 仅色对`;

      const canSwitchMode = Boolean(
        room.is_player && room.status === "active" && game && !game.finished
        && (game.human_guesses || []).length === 0 && (game.bot_guesses || []).length === 0 && !busyLocal
      );
      document.querySelectorAll("[data-mm-mode]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.mmMode === mode);
        btn.disabled = !canSwitchMode;
      });

      const inDuelSetup = Boolean(game && mode === "duel" && phase === "setup" && room.is_player);
      document.getElementById("mmDuelSetup").hidden = !inDuelSetup;
      document.getElementById("mmBoardsWrap").hidden = inDuelSetup;
      document.getElementById("mmBotCol").hidden = mode !== "duel";

      const renderKey = JSON.stringify({
        mode,
        phase,
        hGuesses: game?.human_guesses || [],
        bGuesses: game?.bot_guesses || [],
        bSecret: game?.bot_secret || [],
        hSecret: game?.human_secret || [],
        draft: mmCurrentGuess,
        secDraft: mmSecretDraft,
        inDuelSetup,
        fin: Boolean(game?.finished),
        busyLocal,
        isPlayer: room.is_player,
        status: room.status,
      });
      if (renderKey === lastMmRenderKey) return;
      lastMmRenderKey = renderKey;

      // Vault target code slots
      const vaultSlots = document.getElementById("mmSecretSlots");
      vaultSlots.replaceChildren();
      const revealedSecret = Array.isArray(game?.bot_secret) && game.bot_secret.length === 4 ? game.bot_secret : null;
      document.getElementById("mmVaultLabel").textContent = revealedSecret ? "密锁已揭晓" : "Bot 密锁密码";
      for (let i = 0; i < 4; i += 1) {
        vaultSlots.appendChild(revealedSecret
          ? createPegButton(revealedSecret[i], { small: true })
          : createPegButton(null, { small: true, locked: true }));
      }

      // Duel secret builder slots
      if (inDuelSetup) {
        if (!allowDup && new Set(mmSecretDraft).size < 4) {
          mmSecretDraft = [0, 1, 2, 3];
        }
        const builder = document.getElementById("mmSecretBuilder");
        builder.replaceChildren();
        mmSecretDraft.forEach((val, idx) => {
          const btn = createPegButton(val, {
            interactive: true,
            label: `密码第 ${idx + 1} 位`,
          });
          btn.addEventListener("click", () => {
            let next = (Number(mmSecretDraft[idx] || 0) + 1) % 6;
            if (!allowDup) {
              for (let tries = 0; tries < 6; tries += 1) {
                if (!mmSecretDraft.some((other, oi) => oi !== idx && other === next)) break;
                next = (next + 1) % 6;
              }
            }
            mmSecretDraft[idx] = next;
            host.SoundFX.chime();
            lastMmRenderKey = "";
            renderMastermind();
          });
          builder.appendChild(btn);
        });
      }

      // Human & Bot guess history
      const hRows = document.getElementById("mmHumanRows");
      hRows.replaceChildren();
      const hList = Array.isArray(game?.human_guesses) ? game.human_guesses : [];
      document.getElementById("mmHumanCount").textContent = `${hList.length} 次尝试`;
      if (!hList.length) {
        const empty = document.createElement("p");
        empty.className = "tq-tag-empty";
        empty.textContent = "在下方挑选 4 颗宝石提交你的第一组猜测。";
        hRows.appendChild(empty);
      } else {
        hList.forEach((entry, i) => hRows.appendChild(renderMmRow(entry, i)));
      }

      const bRows = document.getElementById("mmBotRows");
      bRows.replaceChildren();
      const bList = Array.isArray(game?.bot_guesses) ? game.bot_guesses : [];
      document.getElementById("mmBotCount").textContent = `${bList.length} 次尝试`;
      if (!bList.length) {
        const empty = document.createElement("p");
        empty.className = "tq-tag-empty";
        empty.textContent = "Bot 将在每轮同步推理你的密码。";
        bRows.appendChild(empty);
      } else {
        bList.forEach((entry, i) => bRows.appendChild(renderMmRow(entry, i)));
      }

      // Current guess composer
      const canCompose = Boolean(
        room.is_player && room.status === "active" && game && !game.finished
        && (phase === "playing" || inDuelSetup) && !busyLocal
      );
      document.getElementById("mmComposer").hidden = inDuelSetup || !game;

      const curSlots = document.getElementById("mmCurrentSlots");
      curSlots.replaceChildren();
      mmCurrentGuess.forEach((val, idx) => {
        const btn = createPegButton(val, {
          empty: val === null,
          interactive: true,
          label: `猜测第 ${idx + 1} 位`,
        });
        btn.disabled = !canCompose;
        btn.addEventListener("click", () => {
          mmCurrentGuess[idx] = null;
          lastMmRenderKey = "";
          renderMastermind();
        });
        curSlots.appendChild(btn);
      });

      const palette = document.getElementById("mmPalette");
      palette.replaceChildren();
      JEWEL_SPECS.forEach((spec) => {
        const btn = createPegButton(spec.id, { interactive: true, label: `选择 ${spec.name}` });
        const duplicateBlocked = !allowDup && mmCurrentGuess.includes(spec.id);
        btn.disabled = !canCompose || duplicateBlocked;
        btn.addEventListener("click", () => {
          const emptyIdx = mmCurrentGuess.indexOf(null);
          if (emptyIdx < 0) return;
          mmCurrentGuess[emptyIdx] = spec.id;
          host.SoundFX.chime();
          lastMmRenderKey = "";
          renderMastermind();
        });
        palette.appendChild(btn);
      });

      const filledCount = mmCurrentGuess.filter((v) => v !== null).length;
      document.getElementById("mmBackspaceAction").disabled = !canCompose || filledCount === 0;
      document.getElementById("mmClearAction").disabled = !canCompose || filledCount === 0;
      document.getElementById("mmSubmitAction").disabled = !canCompose || filledCount !== 4;
    }

    async function mastermindAction(payload) {
      const room = host.getRoom();
      if (busyLocal || room?.game_type !== "mastermind") return;
      busyLocal = true;
      lastMmRenderKey = "";
      renderMastermind();
      try {
        host.SoundFX.chime();
        const data = await host.request("POST", "mastermind/action", {
          visitor_token: host.getVisitorToken(),
          ...payload,
        });
        if (payload.action === "guess") mmCurrentGuess = [null, null, null, null];
        host.setRoom(data.room);
      } catch (error) {
        try { await host.loadState(); } catch (_err) { /* polling recovers */ }
        host.showToast(error?.message || "密码操作失败");
      } finally {
        busyLocal = false;
        host.render();
      }
    }

    /* ======================================================================
       Game 13: 20 问 · 默契猜心 (Twenty Questions 1v1)
       ====================================================================== */
    function renderTwentyQuestions() {
      const room = host.getRoom();
      if (room?.game_type !== "twenty_questions") return;
      const game = room.game;
      const mode = game?.mode || "bot_host";
      const isPlayerHost = mode === "player_host";
      const qCount = Number(game?.question_count || 0);
      const maxQ = Number(game?.max_questions || 20);
      const heat = Math.max(0, Math.min(100, Number(game?.heat || 0)));
      const bName = host.botName ? host.botName() : "Bot";

      document.getElementById("tqCategoryTag").textContent = isPlayerHost
        ? `我来想词 · ${bName} 猜`
        : (game?.category || "默契灵感");
      document.getElementById("tqHeading").textContent = isPlayerHost
        ? `你在心里想一个词，一键给 ${bName} 反馈`
        : `猜猜 ${bName} 心里在想什么`;
      document.getElementById("tqTurnPill").textContent = `第 ${qCount} / ${maxQ} 问`;

      const canSwitchMode = Boolean(
        room.is_player && room.status === "active" && game && !game.finished && qCount === 0 && !busyLocal
      );
      document.querySelectorAll("[data-tq-mode]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.tqMode === mode);
        btn.disabled = !canSwitchMode;
      });

      // Animated heat thermometer
      document.getElementById("tqHeatValue").textContent = `${heat}%`;
      document.getElementById("tqHeatMood").textContent = game?.finished
        ? (game.solved ? "心有灵犀！" : "已揭晓谜底")
        : qCount === 0 ? "等待首问" : heatMoodLabel(heat);
      document.getElementById("tqHeatFill").style.width = `${heat}%`;

      // Starter clue & hints
      document.getElementById("tqClueLabel").textContent = isPlayerHost
        ? (game?.last_bot_text ? `${bName} 当前提问` : "玩法提示")
        : "开场线索";
      document.getElementById("tqStarterClue").textContent = !game
        ? "点击右侧「开始新一局」即可零延迟秒开 20 问。"
        : isPlayerHost
        ? (game.last_bot_text || `在心里想好任意人/物/食物/地点，无需上传谜底！直接点下方快捷按钮回应 ${bName} 的提问。`)
        : (game.starter_clue || "试试从类别、大小或日常用途问起吧。");

      const hints = Array.isArray(game?.revealed_hints) ? game.revealed_hints : [];
      const hintsEl = document.getElementById("tqHintsList");
      hintsEl.hidden = hints.length === 0;
      hintsEl.replaceChildren();
      hints.forEach((h, idx) => {
        const row = document.createElement("span");
        row.textContent = `提示 ${idx + 1}：${h}`;
        hintsEl.appendChild(row);
      });

      // Confirmed / Excluded tag walls
      const confirmed = Array.isArray(game?.confirmed_tags) ? game.confirmed_tags : [];
      const excluded = Array.isArray(game?.excluded_tags) ? game.excluded_tags : [];
      const tagsKey = JSON.stringify({ confirmed, excluded });
      if (tagsKey !== lastTqTagsKey) {
        lastTqTagsKey = tagsKey;
        const fillTags = (id, list, cls, emptyText) => {
          const el = document.getElementById(id);
          el.replaceChildren();
          if (!list.length) {
            const span = document.createElement("span");
            span.className = "tq-tag-empty";
            span.textContent = emptyText;
            el.appendChild(span);
            return;
          }
          list.forEach((tag) => {
            const chip = document.createElement("span");
            chip.className = `tq-tag-chip ${cls}`;
            chip.textContent = tag;
            el.appendChild(chip);
          });
        };
        fillTags("tqConfirmedTags", confirmed, "confirmed", "尚无确认特征");
        fillTags("tqExcludedTags", excluded, "excluded", "尚无排除特征");
      }

      // Q&A history timeline
      const history = Array.isArray(game?.history) ? game.history : [];
      const histKey = JSON.stringify({ history, processing: Boolean(game?.processing), bName, isPlayerHost });
      if (histKey !== lastTqHistoryKey) {
        lastTqHistoryKey = histKey;
        const list = document.getElementById("tqHistory");
        list.replaceChildren();
        if (!history.length) {
          const empty = document.createElement("span");
          empty.className = "soup-empty";
          empty.textContent = isPlayerHost
            ? `点击下方按钮开启互动，${bName} 会逐步向你提问猜词。`
            : "在下方输入框提出第一个是非问题，或直接猜出答案！（右侧聊天框可随时闲聊）";
          list.appendChild(empty);
        } else {
          const vLabels = {
            yes: { cls: "yes", label: "是" },
            no: { cls: "no", label: "否" },
            close: { cls: "partial", label: "很接近" },
            irrelevant: { cls: "irrelevant", label: "无关" },
            solved: { cls: "yes", label: "猜中啦！" },
            correct: { cls: "yes", label: "猜中啦！" },
          };
          history.forEach((entry) => {
            const vm = entry.kind === "hint"
              ? { cls: "hint", label: "渐进提示" }
              : entry.kind === "system"
              ? { cls: "irrelevant", label: entry.verdict_label || "系统" }
              : (vLabels[entry.verdict] || { cls: "irrelevant", label: entry.verdict_label || (entry.kind === "guess" ? "猜测" : "提问") });
            const card = document.createElement("article");
            card.className = `soup-entry verdict-${vm.cls}`;
            const prompt = document.createElement("p");
            prompt.className = "prompt";
            const actorLabel = entry.actor === "bot" ? bName : entry.actor === "system" ? "系统" : "你";
            prompt.textContent = `${actorLabel}：${entry.text || ""}`;
            const respRow = document.createElement("div");
            respRow.className = "response-row";
            if (entry.verdict || entry.kind === "guess" || entry.kind === "hint" || entry.kind === "system") {
              const badge = document.createElement("span");
              badge.className = `verdict-badge ${vm.cls}`;
              badge.textContent = vm.label;
              respRow.appendChild(badge);
            }
            if (entry.reply && entry.kind !== "hint") {
              const resp = document.createElement("p");
              resp.className = "response";
              resp.textContent = entry.reply;
              respRow.appendChild(resp);
            }
            card.append(prompt, respRow);
            list.appendChild(card);
          });
          list.scrollTop = list.scrollHeight;
        }
      }

      // Revealed answer on finish
      const revBox = document.getElementById("tqAnswerReveal");
      if (game?.finished && game.answer) {
        revBox.hidden = false;
        document.getElementById("tqAnswerText").textContent = `谜底：「${game.answer}」${game.solved ? " · 恭喜默契通关！" : ""}`;
      } else {
        revBox.hidden = true;
      }

      // Footer controls: bot_host ask form + hint/giveup vs player_host 1-tap verdicts
      const canAct = Boolean(
        room.is_player && room.status === "active" && game && !game.finished && !game.processing && !busyLocal
      );
      document.getElementById("tqAskForm").hidden = isPlayerHost;
      document.getElementById("tqBotHostTools").hidden = isPlayerHost;
      document.getElementById("tqVerdictBar").hidden = !isPlayerHost;

      document.getElementById("tqAskInput").disabled = !canAct;
      document.getElementById("tqAskSubmit").disabled = !canAct;
      const hintsUsed = Number(game?.hints_used || 0);
      const maxHints = Number(game?.max_hints ?? 3);
      document.getElementById("tqHintLabel").textContent = `获取提示 (${hintsUsed}/${maxHints})`;
      document.getElementById("tqHintAction").disabled = !canAct || hintsUsed >= maxHints;
      document.getElementById("tqGiveUpAction").disabled = !canAct;
      document.querySelectorAll("[data-tq-verdict]").forEach((btn) => {
        btn.disabled = !canAct;
      });
    }

    async function tqPost(actionPath, payload = {}) {
      const room = host.getRoom();
      if (busyLocal || room?.game_type !== "twenty_questions") return;
      busyLocal = true;
      renderTwentyQuestions();
      try {
        host.SoundFX.chime();
        const data = await host.request("POST", `twenty_questions/${actionPath}`, {
          visitor_token: host.getVisitorToken(),
          ...payload,
        });
        host.setRoom(data.room);
      } catch (error) {
        try { await host.loadState(); } catch (_err) { /* polling recovers */ }
        host.showToast(error?.message || "操作失败");
      } finally {
        busyLocal = false;
        host.render();
      }
    }

    /* ======================================================================
       Bind DOM Event Listeners Once
       ====================================================================== */
    function bindEvents() {
      // Liar's Dice controls
      document.getElementById("liarsQtyMinus")?.addEventListener("click", () => {
        const game = host.getRoom()?.game;
        liarsQty = Math.max(1, liarsQty - 1);
        clampLiarsBid(game);
        updateLiarsBidControlsUI(game);
      });
      document.getElementById("liarsQtyPlus")?.addEventListener("click", () => {
        const game = host.getRoom()?.game;
        const total = Math.max(1, Number(game?.total_dice || 10));
        liarsQty = Math.min(total, liarsQty + 1);
        clampLiarsBid(game);
        updateLiarsBidControlsUI(game);
      });
      document.querySelectorAll("[data-liars-face]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const game = host.getRoom()?.game;
          liarsFace = Number(btn.dataset.liarsFace);
          clampLiarsBid(game);
          updateLiarsBidControlsUI(game);
        });
      });
      document.getElementById("liarsBidAction")?.addEventListener("click", () => {
        liarsAction({ action: "bid", quantity: liarsQty, face: liarsFace });
      });
      document.getElementById("liarsChallengeAction")?.addEventListener("click", () => {
        liarsAction({ action: "challenge" });
      });
      document.getElementById("liarsNextRoundAction")?.addEventListener("click", () => {
        liarsAction({ action: "next_round" });
      });

      // Battleship controls
      document.getElementById("bsRotateAction")?.addEventListener("click", () => {
        bsOrientation = bsOrientation === "h" ? "v" : "h";
        host.SoundFX.chime();
        lastBsRenderKey = "";
        renderBattleship();
      });
      document.getElementById("bsHumanGrid")?.addEventListener("pointerleave", () => {
        if (bsHoverCoord) {
          bsHoverCoord = null;
          updateBattleshipHoverPreview();
        }
      });
      document.getElementById("bsHumanGrid")?.addEventListener("contextmenu", (event) => {
        const room = host.getRoom();
        if (room?.game_type === "battleship" && room.game?.phase === "setup" && room.is_player) {
          event.preventDefault();
          bsOrientation = bsOrientation === "h" ? "v" : "h";
          host.SoundFX.chime();
          lastBsRenderKey = "";
          renderBattleship();
        }
      });
      window.addEventListener("keydown", (event) => {
        if (event.key !== "r" && event.key !== "R") return;
        const tag = String(event.target?.tagName || "").toLowerCase();
        if (tag === "input" || tag === "textarea" || tag === "select") return;
        const room = host.getRoom();
        if (room?.game_type === "battleship" && room.game?.phase === "setup" && room.is_player && room.status === "active") {
          bsOrientation = bsOrientation === "h" ? "v" : "h";
          host.SoundFX.chime();
          lastBsRenderKey = "";
          renderBattleship();
        }
      });
      document.getElementById("bsRandomizeAction")?.addEventListener("click", () => {
        battleshipSetup({ action: "randomize" });
      });
      document.getElementById("bsConfirmAction")?.addEventListener("click", () => {
        battleshipSetup({ action: "confirm" });
      });

      // Mastermind controls
      document.querySelectorAll("[data-mm-mode]").forEach((btn) => {
        btn.addEventListener("click", () => {
          mastermindAction({ action: "set_mode", mode: btn.dataset.mmMode });
        });
      });
      document.getElementById("mmRandSecretAction")?.addEventListener("click", () => {
        mastermindAction({ action: "randomize_secret" });
      });
      document.getElementById("mmLockSecretAction")?.addEventListener("click", () => {
        mastermindAction({ action: "set_secret", code: mmSecretDraft.slice() });
      });
      document.getElementById("mmBackspaceAction")?.addEventListener("click", () => {
        for (let i = 3; i >= 0; i -= 1) {
          if (mmCurrentGuess[i] !== null) {
            mmCurrentGuess[i] = null;
            break;
          }
        }
        lastMmRenderKey = "";
        renderMastermind();
      });
      document.getElementById("mmClearAction")?.addEventListener("click", () => {
        mmCurrentGuess = [null, null, null, null];
        lastMmRenderKey = "";
        renderMastermind();
      });
      document.getElementById("mmSubmitAction")?.addEventListener("click", () => {
        if (mmCurrentGuess.some((v) => v === null)) return;
        mastermindAction({ action: "guess", guess: mmCurrentGuess.slice() });
      });

      // 20 Questions controls
      document.querySelectorAll("[data-tq-mode]").forEach((btn) => {
        btn.addEventListener("click", () => {
          tqPost("mode", { mode: btn.dataset.tqMode });
        });
      });
      document.getElementById("tqAskForm")?.addEventListener("submit", (event) => {
        event.preventDefault();
        const input = document.getElementById("tqAskInput");
        const text = input.value.trim();
        if (!text) return;
        input.value = "";
        tqPost("ask", { text });
      });
      document.getElementById("tqHintAction")?.addEventListener("click", () => {
        tqPost("hint", {});
      });
      document.getElementById("tqGiveUpAction")?.addEventListener("click", () => {
        tqPost("give_up", {});
      });
      document.querySelectorAll("[data-tq-verdict]").forEach((btn) => {
        btn.addEventListener("click", () => {
          tqPost("verdict", { verdict: btn.dataset.tqVerdict });
        });
      });
    }

    bindEvents();

    function stopDropAnim() {
      c4DropAnim = null;
    }

    return {
      JEWEL_SPECS,
      resetTransient,
      stopDropAnim,
      renderLiarsDice,
      renderBattleship,
      renderMastermind,
      renderTwentyQuestions,
      drawConnect4,
      hoverConnect4,
      clearConnect4Hover,
      moveConnect4,
      onConnect4Transition,
      stepConnect4Animation,
    };
  }

  window.GameCompanionV4Games = { create: createModule };
})();
