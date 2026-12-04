(() => {
  "use strict";

  const XIANGQI_INITIAL = [
    "rnbakabnr",
    ".........",
    ".c.....c.",
    "p.p.p.p.p",
    ".........",
    ".........",
    "P.P.P.P.P",
    ".C.....C.",
    ".........",
    "RNBAKABNR",
  ];

  const TIER_LABELS = {
    bronze: "青铜",
    silver: "白银",
    gold: "黄金",
    mythic: "琉璃神话",
  };

  const JEWEL_HEX = ["#10b981", "#f59e0b", "#ef4444", "#3b82f6", "#8b5cf6", "#e2e8f0"];
  const JEWEL_SYM = ["◆", "●", "▲", "■", "★", "○"];

  function othelloApplyFlips(board, row, col, color, explicitFlips) {
    board[row][col] = color;
    if (Array.isArray(explicitFlips) && explicitFlips.length) {
      explicitFlips.forEach(([fr, fc]) => {
        if (board[fr] && board[fr][fc] !== undefined) board[fr][fc] = color;
      });
      return;
    }
    const opp = color === 1 ? 2 : 1;
    const dirs = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]];
    dirs.forEach(([dy, dx]) => {
      const line = [];
      let y = row + dy;
      let x = col + dx;
      while (y >= 0 && y < 8 && x >= 0 && x < 8 && board[y][x] === opp) {
        line.push([y, x]);
        y += dy;
        x += dx;
      }
      if (line.length && y >= 0 && y < 8 && x >= 0 && x < 8 && board[y][x] === color) {
        line.forEach(([fr, fc]) => { board[fr][fc] = color; });
      }
    });
  }

  function wrapCanvasText(ctx, text, maxWidth, maxLines = 3) {
    const clean = String(text || "").replace(/\s+/g, " ").trim();
    if (!clean) return [];
    const lines = [];
    let current = "";
    for (const ch of clean) {
      const candidate = current + ch;
      if (ctx.measureText(candidate).width > maxWidth && current) {
        lines.push(current);
        current = ch;
        if (lines.length >= maxLines - 1) break;
      } else {
        current = candidate;
      }
    }
    if (current) {
      let tail = current;
      while (lines.length === maxLines - 1 && ctx.measureText(`${tail}…`).width > maxWidth && tail.length > 1) {
        tail = tail.slice(0, -1);
      }
      if (lines.length === maxLines - 1 && clean.length > lines.join("").length + tail.length) {
        tail = `${tail}…`;
      }
      lines.push(tail);
    }
    return lines;
  }

  function createModule(host) {
    // Replay state
    let replayGameKey = "";
    let replaySteps = [];
    let replayIndex = 0;
    let replayTimer = 0;
    let replayActive = false;

    // Match card state
    let latestCardDataUrl = "";
    let latestCardBlob = null;

    // Achievement banner queue/dedup
    const shownBadges = new Set();
    let badgeTimer = 0;

    /* ======================================================================
       1. Endgame Replay Scrubber (Gomoku, Xiangqi, Othello, TicTacToe, Connect4)
       ====================================================================== */
    function stopReplayPlay() {
      if (replayTimer) {
        window.clearInterval(replayTimer);
        replayTimer = 0;
      }
      updateReplayPlayButton();
    }

    function updateReplayPlayButton() {
      const btn = document.getElementById("replayPlay");
      const label = document.getElementById("replayPlayLabel");
      if (!btn || !label) return;
      const playing = Boolean(replayTimer);
      label.textContent = playing ? "暂停" : "回放";
      const iconWrap = btn.querySelector("i, svg");
      if (iconWrap) {
        const fresh = document.createElement("i");
        fresh.id = "replayPlayIcon";
        fresh.setAttribute("data-lucide", playing ? "pause" : "play");
        iconWrap.replaceWith(fresh);
        host.icons();
      }
    }

    function reconstructBoard(gameType, steps, stepCount) {
      const limit = Math.max(0, Math.min(steps.length, stepCount));
      const lastStep = limit > 0 ? steps[limit - 1] : null;
      const isFinal = limit === steps.length;

      if (gameType === "gomoku") {
        const board = Array.from({ length: 15 }, () => Array(15).fill(0));
        for (let i = 0; i < limit; i += 1) {
          const s = steps[i];
          if (board[s.row] && board[s.row][s.col] !== undefined) board[s.row][s.col] = s.color;
        }
        return { board, lastMove: lastStep ? [lastStep.row, lastStep.col] : null, isFinal };
      }

      if (gameType === "tictactoe") {
        const board = Array.from({ length: 3 }, () => Array(3).fill(0));
        for (let i = 0; i < limit; i += 1) {
          const s = steps[i];
          if (board[s.row] && board[s.row][s.col] !== undefined) board[s.row][s.col] = s.mark;
        }
        return { board, lastMove: lastStep ? [lastStep.row, lastStep.col] : null, isFinal };
      }

      if (gameType === "connect4") {
        const board = Array.from({ length: 6 }, () => Array(7).fill(0));
        for (let i = 0; i < limit; i += 1) {
          const s = steps[i];
          if (board[s.row] && board[s.row][s.col] !== undefined) board[s.row][s.col] = s.color;
        }
        return { board, lastMove: lastStep ? [lastStep.row, lastStep.col] : null, isFinal };
      }

      if (gameType === "othello") {
        const board = Array.from({ length: 8 }, () => Array(8).fill(0));
        board[3][3] = 2; board[3][4] = 1; board[4][3] = 1; board[4][4] = 2;
        for (let i = 0; i < limit; i += 1) {
          const s = steps[i];
          othelloApplyFlips(board, s.row, s.col, s.color, s.flips);
        }
        let blackCount = 0;
        let whiteCount = 0;
        board.forEach((row) => row.forEach((c) => {
          if (c === 1) blackCount += 1;
          else if (c === 2) whiteCount += 1;
        }));
        return { board, lastMove: lastStep ? [lastStep.row, lastStep.col] : null, isFinal, blackCount, whiteCount };
      }

      if (gameType === "xiangqi") {
        const board = XIANGQI_INITIAL.map((r) => r.split(""));
        for (let i = 0; i < limit; i += 1) {
          const s = steps[i];
          if (board[s.from_row] && board[s.to_row]) {
            board[s.to_row][s.to_col] = board[s.from_row][s.from_col];
            board[s.from_row][s.from_col] = ".";
          }
        }
        return {
          board,
          lastMove: lastStep ? [lastStep.from_row, lastStep.from_col, lastStep.to_row, lastStep.to_col] : null,
          isFinal,
        };
      }

      return null;
    }

    function syncReplayUi() {
      const bar = document.getElementById("replayBar");
      const room = host.getRoom();
      const game = room?.game;
      const supported = Boolean(
        bar && game && game.replay_supported && (game.finished || game.winner || game.draw || room.status === "finished")
        && Array.isArray(game.move_history) && game.move_history.length > 0
        && ["gomoku", "xiangqi", "othello", "tictactoe", "connect4"].includes(room.game_type)
      );

      if (!supported) {
        if (bar) bar.hidden = true;
        if (replayActive) {
          stopReplayPlay();
          replayActive = false;
          replaySteps = [];
          replayGameKey = "";
        }
        return;
      }

      const key = `${room.room_id}:${room.game_type}:${game.move_history.length}:${room.score?.games || 0}`;
      if (key !== replayGameKey) {
        stopReplayPlay();
        replayGameKey = key;
        replaySteps = game.move_history.slice();
        replayIndex = replaySteps.length;
        replayActive = true;
      }

      bar.hidden = false;
      const slider = document.getElementById("replaySlider");
      slider.max = String(replaySteps.length);
      slider.value = String(replayIndex);

      const step = replayIndex > 0 ? replaySteps[replayIndex - 1] : null;
      const caption = step
        ? `第 ${replayIndex} / ${replaySteps.length} 手 · ${step.label || ""}`
        : `第 0 / ${replaySteps.length} 手 · 开局盘面`;
      document.getElementById("replayCaption").textContent = caption;
      document.getElementById("replayFirst").disabled = replayIndex <= 0;
      document.getElementById("replayPrev").disabled = replayIndex <= 0;
      document.getElementById("replayNext").disabled = replayIndex >= replaySteps.length;
      document.getElementById("replayLast").disabled = replayIndex >= replaySteps.length;
    }

    function setReplayIndex(nextIndex) {
      if (!replayActive) return;
      replayIndex = Math.max(0, Math.min(replaySteps.length, Number(nextIndex)));
      syncReplayUi();
      const room = host.getRoom();
      if (room?.game_type === "othello") {
        const snap = getReplayOverride();
        if (snap) {
          const total = Math.max(1, snap.blackCount + snap.whiteCount);
          document.getElementById("othelloBlackCount").textContent = snap.blackCount;
          document.getElementById("othelloWhiteCount").textContent = snap.whiteCount;
          document.getElementById("othelloBarBlack").style.width = `${(snap.blackCount / total) * 100}%`;
          document.getElementById("othelloBarWhite").style.width = `${(snap.whiteCount / total) * 100}%`;
        }
      }
      host.drawBoard();
    }

    function getReplayOverride() {
      const room = host.getRoom();
      if (!replayActive || !room?.game || !replaySteps.length) return null;
      if (replayIndex >= replaySteps.length) return null;
      const snap = reconstructBoard(room.game_type, replaySteps, replayIndex);
      return snap ? { ...snap, index: replayIndex, total: replaySteps.length } : null;
    }

    /* ======================================================================
       2. Shareable High-DPI Match Card PNG (900x1200 Client-Side Canvas)
       ====================================================================== */
    function resolveOutcomeSummary(room) {
      const type = room?.game_type;
      const game = room?.game || {};
      let tier = "draw";
      let headline = "对局完成";
      let subline = `${host.gameLabel()} · ${host.difficultyLabel(room?.difficulty)}`;

      if (["gomoku", "xiangqi", "tictactoe", "othello", "connect4"].includes(type)) {
        const humanSide = type === "xiangqi" ? game.human_side : type === "tictactoe" ? game.human_mark : game.human_color;
        if (game.draw) { tier = "draw"; headline = "棋逢对手 · 平局"; }
        else if (game.winner === humanSide) { tier = "victory"; headline = "运筹帷幄 · 胜利！"; }
        else { tier = "defeat"; headline = "惜败收官 · 再战"; }
      } else if (type === "turtle_soup" || type === "twenty_questions" || type === "draw_guess") {
        if (game.solved) { tier = "victory"; headline = "心有灵犀 · 完美通关！"; }
        else if (game.bot_solved) { tier = "victory"; headline = "默契满分 · Bot 猜中！"; }
        else { tier = "draw"; headline = "谜底揭晓 · 精彩回合"; }
      } else if (type === "blackjack") {
        const own = game.hands?.[String(room?.visitor_number)];
        if (own?.result === "blackjack_win") { tier = "victory"; headline = "BLACKJACK 21 · 天牌大胜！"; }
        else if (own?.result === "win") { tier = "victory"; headline = "击败庄家 · 牌局胜利！"; }
        else if (own?.result === "push") { tier = "draw"; headline = "点数持平 · 平局"; }
        else { tier = "defeat"; headline = "庄家胜出 · 下局再战"; }
      } else if (["pig_dice", "liars_dice", "battleship", "mastermind", "fate_roulette", "ludo", "liars_bar", "old_maid", "custom_board"].includes(type)) {
        if (game.winner === "human") { tier = "victory"; headline = "精彩绝伦 · 赢得对局！"; }
        else if (game.winner === "bot") { tier = "defeat"; headline = "Bot 险胜 · 下局翻盘"; }
        else { tier = "draw"; headline = "势均力敌 · 平局"; }
      } else if (type === "truth_or_dare") {
        tier = "victory";
        headline = "真心相印 · 圆满收场！";
      } else if (["laser_chess", "azul", "chain_reaction", "tsuro", "peggle"].includes(type)) {
        const winTitles = {
          laser_chess: "星芒折光 · 绝杀法老！",
          azul: "琉璃花窗 · 桂冠落成！",
          chain_reaction: "量子链爆 · 全盘同化！",
          tsuro: "星河航道 · 领航群星！",
          peggle: "星辉弹珠 · 狂热封王！",
        };
        if (game.draw || game.winner === "draw") {
          tier = "draw";
          headline = "旗鼓相当 · 精彩平局";
        } else if (game.winner === "human") {
          tier = "victory";
          headline = winTitles[type] || "精彩绝伦 · 赢得对局！";
        } else {
          tier = "defeat";
          headline = "精彩交锋 · 下局再战";
        }
      } else if (["hanabi", "bomb_defusal", "boss_raid", "coop_minesweeper", "codenames_duet", "the_mind"].includes(type)) {
        const won = Boolean(game.coop_won || game.winner === "team" || game.winner === "human");
        tier = won ? "victory" : "defeat";
        const titles = {
          hanabi: won ? "二十五重花火 · 协作完满！" : "烟花协奏 · 精彩收官",
          bomb_defusal: won ? "全数拆解 · 拆弹大捷！" : "拆弹行动 · 下局再战",
          boss_raid: won ? "并肩破阵 · 斩落星穹古龙！" : "秘境共斗 · 整装再战",
          coop_minesweeper: won ? "雷区清零 · 翠影凯旋！" : "协力扫雷 · 稳步再来",
          codenames_duet: won ? "词海默契 · 全员接头！" : "双人代号 · 下局破局",
          the_mind: won ? "百步同频 · 心灵相通！" : "心灵感应 · 再觅同频",
        };
        headline = titles[type] || (won ? "双人协作 · 完美通关！" : "协作惜败 · 下局再战");
      } else if (["werewolf", "avalon", "undercover", "uno", "draw_relay", "texas_holdem"].includes(type)) {
        const seatCount = Array.isArray(game.seats) ? game.seats.length : 0;
        subline = `${host.gameLabel()} · 多人派对${seatCount ? ` (${seatCount}人局)` : ""}`;
        const viewerSeatId = game.viewer_seat_id;
        let viewerWon = false;
        if (type === "draw_relay") {
          viewerWon = true;
        } else if (type === "werewolf" || type === "avalon") {
          viewerWon = Boolean(viewerSeatId && game.my_intel?.faction && game.winner === game.my_intel.faction);
        } else if (type === "undercover") {
          const r = game.my_intel?.my_role;
          viewerWon = Boolean(
            (game.winner === "civilians" && r === "civilian")
            || (game.winner === "undercover" && r === "undercover")
            || (game.winner === "blank" && r === "blank")
          );
        } else if (type === "uno") {
          viewerWon = Boolean(viewerSeatId && game.winner === viewerSeatId);
        } else if (type === "texas_holdem") {
          viewerWon = Boolean(viewerSeatId && String(game.winner || "").split(",").includes(viewerSeatId));
        }
        tier = viewerWon ? "victory" : "draw";
        headline = game.winner_label || `${host.gameLabel()} · 派对圆满收官！`;
      }
      return { tier, headline, subline };
    }

    function drawVisualPreviewOnCard(ctx, room, boxX, boxY, boxW, boxH, isLight) {
      const type = room.game_type;
      const game = room.game || {};

      // Card gallery frame
      ctx.save();
      host.roundedRectPath(ctx, boxX, boxY, boxW, boxH, 24);
      ctx.fillStyle = isLight ? "rgba(255, 255, 255, 0.88)" : "rgba(12, 22, 30, 0.88)";
      ctx.fill();
      ctx.strokeStyle = isLight ? "rgba(25, 72, 55, 0.22)" : "rgba(240, 185, 91, 0.34)";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Snapshot live Canvas for 5 board games + Draw & Guess + Ludo + 4 v9 Canvas flagships + 4 v10 party Canvas arenas
      if ([
        "gomoku", "xiangqi", "othello", "tictactoe", "connect4", "draw_guess", "ludo",
        "laser_chess", "chain_reaction", "tsuro", "peggle",
        "werewolf", "avalon", "uno", "texas_holdem",
      ].includes(type)) {
        const canvasMap = {
          draw_guess: "drawCanvas",
          ludo: "ludoCanvas",
          laser_chess: "lcCanvas",
          chain_reaction: "crCanvas",
          tsuro: "tsCanvas",
          peggle: "pgCanvas",
          werewolf: "wwCanvas",
          avalon: "avCanvas",
          uno: "unoCanvas",
          texas_holdem: "thCanvas",
        };
        const srcCanvas = document.getElementById(canvasMap[type] || "board");
        if (srcCanvas && srcCanvas.width > 0 && srcCanvas.height > 0) {
          const pad = 22;
          const availW = boxW - pad * 2;
          const availH = boxH - pad * 2;
          const ratio = srcCanvas.width / srcCanvas.height;
          let drawW = availW;
          let drawH = drawW / ratio;
          if (drawH > availH) {
            drawH = availH;
            drawW = drawH * ratio;
          }
          const dx = boxX + (boxW - drawW) / 2;
          const dy = boxY + (boxH - drawH) / 2;
          ctx.save();
          host.roundedRectPath(ctx, dx, dy, drawW, drawH, 16);
          ctx.clip();
          ctx.drawImage(srcCanvas, dx, dy, drawW, drawH);
          ctx.restore();
          ctx.restore();
          return;
        }
      }

      // Bespoke clean vector miniatures for non-Canvas games
      const textMain = isLight ? "#16231d" : "#eef5f1";
      const textMuted = isLight ? "#5b6e64" : "#8ea49a";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      if (type === "battleship") {
        // Draw twin 8x8 emerald sonar mini-radars
        const gridSize = 236;
        const gap = 46;
        const startX = boxX + (boxW - (gridSize * 2 + gap)) / 2;
        const startY = boxY + 94;
        const drawGrid = (board, gx, title) => {
          ctx.fillStyle = textMuted;
          ctx.font = '700 20px "PingFang SC", "Microsoft YaHei", sans-serif';
          ctx.fillText(title, gx + gridSize / 2, startY - 26);
          host.roundedRectPath(ctx, gx - 8, startY - 8, gridSize + 16, gridSize + 16, 14);
          ctx.fillStyle = "#082219";
          ctx.fill();
          const c = gridSize / 8;
          for (let r = 0; r < 8; r += 1) {
            for (let col = 0; col < 8; col += 1) {
              const v = Number(board?.[r]?.[col] || 0);
              ctx.fillStyle = v === 4 ? "#f59e0b" : v === 3 ? "#ef4444" : v === 2 ? "#38bdf8" : v === 1 ? "#22c58b" : "#123b2c";
              ctx.fillRect(gx + col * c + 2, startY + r * c + 2, c - 4, c - 4);
            }
          }
        };
        drawGrid(game.enemy_board, startX, `敌方海域（沉 ${4 - Number(game.enemy_ships_remaining || 0)}/4）`);
        drawGrid(game.human_board, startX + gridSize + gap, `我方海域（存 ${Number(game.human_ships_remaining || 0)}/4）`);
      } else if (type === "mastermind") {
        const secret = Array.isArray(game.bot_secret) && game.bot_secret.length === 4 ? game.bot_secret : [0, 1, 2, 3];
        ctx.fillStyle = textMuted;
        ctx.font = '700 22px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText("最终密码宝库", boxX + boxW / 2, boxY + 95);
        secret.forEach((cIdx, idx) => {
          const cx = boxX + boxW / 2 + (idx - 1.5) * 96;
          const cy = boxY + 188;
          ctx.beginPath();
          ctx.arc(cx, cy, 34, 0, Math.PI * 2);
          ctx.fillStyle = JEWEL_HEX[cIdx % 6] || "#22c58b";
          ctx.fill();
          ctx.fillStyle = cIdx === 1 || cIdx === 5 ? "#16231d" : "#ffffff";
          ctx.font = '800 28px "PingFang SC", sans-serif';
          ctx.fillText(JEWEL_SYM[cIdx % 6] || "◆", cx, cy + 2);
        });
        ctx.fillStyle = textMain;
        ctx.font = '700 26px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(`共推演 ${(game.human_guesses || []).length} / ${game.max_attempts || 10} 回合`, boxX + boxW / 2, boxY + 305);
      } else if (type === "liars_dice") {
        const hDice = Array.isArray(game.human_dice) ? game.human_dice : [];
        const bDice = Array.isArray(game.bot_dice) ? game.bot_dice : [];
        const drawDiceRow = (dice, cy, label) => {
          ctx.fillStyle = textMuted;
          ctx.font = '700 20px "PingFang SC", "Microsoft YaHei", sans-serif';
          ctx.fillText(label, boxX + boxW / 2, cy - 52);
          const list = dice.length ? dice : [0];
          list.forEach((v, idx) => {
            const dx = boxX + boxW / 2 + (idx - (list.length - 1) / 2) * 76 - 28;
            host.roundedRectPath(ctx, dx, cy - 28, 56, 56, 12);
            ctx.fillStyle = v ? "#f7f1e3" : "rgba(148,198,178,0.14)";
            ctx.fill();
            ctx.fillStyle = v === 1 ? "#dc2626" : "#16231d";
            ctx.font = '800 28px "JetBrains Mono", monospace';
            ctx.fillText(v ? String(v) : "0", dx + 28, cy + 2);
          });
        };
        drawDiceRow(bDice, boxY + 140, `Bot 最终余骰 (${game.bot_dice_count ?? bDice.length})`);
        drawDiceRow(hDice, boxY + 296, `你的最终余骰 (${game.human_dice_count ?? hDice.length})`);
      } else if (type === "blackjack") {
        const own = game.hands?.[String(room.visitor_number)] || Object.values(game.hands || {})[0];
        ctx.fillStyle = "#114a32";
        host.roundedRectPath(ctx, boxX + 26, boxY + 26, boxW - 52, boxH - 52, 18);
        ctx.fill();
        const drawCardStrip = (cards, cy, label) => {
          ctx.fillStyle = "#fde68a";
          ctx.font = '700 20px "PingFang SC", "Microsoft YaHei", sans-serif';
          ctx.fillText(label, boxX + boxW / 2, cy - 58);
          const list = Array.isArray(cards) ? cards : [];
          list.forEach((c, i) => {
            const cx = boxX + boxW / 2 + (i - (list.length - 1) / 2) * 76 - 30;
            host.roundedRectPath(ctx, cx, cy - 38, 60, 82, 9);
            ctx.fillStyle = "#ffffff";
            ctx.fill();
            ctx.fillStyle = (c.suit === "♥" || c.suit === "♦") ? "#c42b2b" : "#19211d";
            ctx.font = '800 24px "PingFang SC", sans-serif';
            ctx.fillText(`${c.rank}${c.suit}`, cx + 30, cy + 4);
          });
        };
        drawCardStrip(game.dealer_cards, boxY + 135, `庄家 Bot · ${game.dealer_total ?? "?"} 点`);
        drawCardStrip(own?.cards, boxY + 298, `你的手牌 · ${own?.value ?? "?"} 点`);
      } else if (type === "pig_dice") {
        ctx.fillStyle = textMuted;
        ctx.font = '700 22px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(`目标 ${game.target_score || 50} 分`, boxX + boxW / 2, boxY + 90);
        ctx.fillStyle = "#22c58b";
        ctx.font = '900 84px "JetBrains Mono", monospace';
        ctx.fillText(String(game.human_score ?? 0), boxX + boxW * 0.3, boxY + 215);
        ctx.fillStyle = textMuted;
        ctx.font = '800 42px sans-serif';
        ctx.fillText("VS", boxX + boxW * 0.5, boxY + 215);
        ctx.fillStyle = "#f06a60";
        ctx.font = '900 84px "JetBrains Mono", monospace';
        ctx.fillText(String(game.bot_score ?? 0), boxX + boxW * 0.7, boxY + 215);
        ctx.fillStyle = textMuted;
        ctx.font = '700 20px "PingFang SC", sans-serif';
        ctx.fillText("玩家得分", boxX + boxW * 0.3, boxY + 286);
        ctx.fillText("Bot 得分", boxX + boxW * 0.7, boxY + 286);
      } else if (type === "fate_roulette") {
        // Revolving chamber emblem + HP standoff
        const cx = boxX + boxW / 2;
        const cy = boxY + 178;
        ctx.beginPath();
        ctx.arc(cx, cy, 82, 0, Math.PI * 2);
        ctx.fillStyle = "#101e26";
        ctx.fill();
        ctx.strokeStyle = "#f0b95b";
        ctx.lineWidth = 4;
        ctx.stroke();
        for (let i = 0; i < 8; i += 1) {
          const ang = (Math.PI * 2 * i) / 8;
          ctx.beginPath();
          ctx.arc(cx + Math.cos(ang) * 50, cy + Math.sin(ang) * 50, 13, 0, Math.PI * 2);
          ctx.fillStyle = i < Number(game.live_remaining || 0) ? "#ef4444" : "#38bdf8";
          ctx.fill();
        }
        ctx.fillStyle = "#22c58b";
        ctx.font = '800 32px "JetBrains Mono", monospace';
        ctx.fillText(`你的生命 ${game.human_hp ?? 0}/${game.max_hp ?? 4}`, boxX + boxW * 0.28, boxY + 345);
        ctx.fillStyle = "#f06a60";
        ctx.fillText(`Bot 生命 ${game.bot_hp ?? 0}/${game.max_hp ?? 4}`, boxX + boxW * 0.72, boxY + 345);
      } else if (type === "liars_bar") {
        // Gilded saloon target rank medallion + 6-chamber survival tallies
        const cx = boxX + boxW / 2;
        const cy = boxY + 165;
        ctx.beginPath();
        ctx.arc(cx, cy, 74, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(240, 185, 91, 0.16)";
        ctx.fill();
        ctx.strokeStyle = "#f0b95b";
        ctx.lineWidth = 4;
        ctx.stroke();
        ctx.fillStyle = "#f0b95b";
        ctx.font = '900 72px "Songti SC", Georgia, serif';
        ctx.fillText(String(game.target_rank || "Q"), cx, cy + 4);
        ctx.fillStyle = textMain;
        ctx.font = '700 24px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(`命运转轮 · 你 ${game.human_triggers ?? 0}/6  vs  Bot ${game.bot_triggers ?? 0}/6`, cx, boxY + 320);
        ctx.fillStyle = textMuted;
        ctx.font = '600 20px "PingFang SC", sans-serif';
        ctx.fillText(`共激战 ${game.round_number || 1} 轮 · 桌面牌堆 ${game.pile_count || 0} 张`, cx, boxY + 365);
      } else if (type === "old_maid") {
        ctx.fillStyle = "#a855f7";
        ctx.font = '800 74px "PingFang SC", sans-serif';
        ctx.fillText("👻", boxX + boxW / 2, boxY + 150);
        ctx.fillStyle = textMain;
        ctx.font = '800 32px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(`累计消除 ${game.pairs_discarded ?? 0} 对手牌`, boxX + boxW / 2, boxY + 258);
        ctx.fillStyle = textMuted;
        ctx.font = '600 22px "PingFang SC", sans-serif';
        ctx.fillText(game.winner === "human" ? "成功脱手，把鬼牌稳稳留给了 Bot！" : "最后一张鬼牌落在了自己手里～", boxX + boxW / 2, boxY + 322);
      } else if (type === "custom_board") {
        const size = Math.max(1, Number(game.board_size || (game.cells || []).length || 28));
        ctx.fillStyle = "#f0b95b";
        ctx.font = '800 34px "Songti SC", "PingFang SC", serif';
        ctx.fillText(game.template_name || "自定义冒险棋", boxX + boxW / 2, boxY + 125);
        // Mini 28-dot progress track
        const barX = boxX + 70;
        const barW = boxW - 140;
        host.roundedRectPath(ctx, barX, boxY + 215, barW, 22, 11);
        ctx.fillStyle = "rgba(148, 198, 178, 0.2)";
        ctx.fill();
        const hRatio = Math.min(1, (Number(game.human_pos || 0) + 1) / size);
        host.roundedRectPath(ctx, barX, boxY + 215, Math.max(22, barW * hRatio), 22, 11);
        ctx.fillStyle = "#22c58b";
        ctx.fill();
        ctx.fillStyle = textMain;
        ctx.font = '700 24px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(`最终落点：你 第 ${Number(game.human_pos || 0) + 1} 格 · Bot 第 ${Number(game.bot_pos || 0) + 1} 格（共 ${size} 格）`, boxX + boxW / 2, boxY + 305);
      } else if (type === "truth_or_dare") {
        const tierNames = { chill: "轻松破冰", fun: "趣味脑洞", sweet: "轻甜心动", custom: "专属自定义" };
        ctx.fillStyle = "#f472b6";
        ctx.font = '800 32px "Songti SC", "PingFang SC", serif';
        ctx.fillText(`真心话大冒险 · ${tierNames[game.tier] || "伴侣派对"}`, boxX + boxW / 2, boxY + 130);
        ctx.fillStyle = "#22c58b";
        ctx.font = '900 66px "JetBrains Mono", monospace';
        ctx.fillText(String(game.completed_human ?? 0), boxX + boxW * 0.3, boxY + 245);
        ctx.fillStyle = "#f0b95b";
        ctx.fillText(String(game.completed_bot ?? 0), boxX + boxW * 0.7, boxY + 245);
        ctx.fillStyle = textMuted;
        ctx.font = '700 20px "PingFang SC", sans-serif';
        ctx.fillText("你完成打卡", boxX + boxW * 0.3, boxY + 308);
        ctx.fillText("Bot 完成打卡", boxX + boxW * 0.7, boxY + 308);
        ctx.fillText(`共 ${game.round_number || 1} 轮 · 跳过 ${game.skipped || 0} 次`, boxX + boxW / 2, boxY + 372);
      } else if (type === "hanabi") {
        const suits = [
          { k: "emerald", n: "翠玉", c: "#22c58b" },
          { k: "amber", n: "琥珀", c: "#f59e0b" },
          { k: "ruby", n: "绯红", c: "#f43f5e" },
          { k: "sapphire", n: "星蓝", c: "#38bdf8" },
          { k: "amethyst", n: "紫晶", c: "#c084fc" },
        ];
        const fw = game.fireworks || {};
        ctx.fillStyle = "#f0b95b";
        ctx.font = '900 56px "JetBrains Mono", monospace';
        ctx.fillText(`${game.score ?? 0} / ${game.max_score ?? 25}`, boxX + boxW / 2, boxY + 106);
        const colW = (boxW - 120) / 5;
        suits.forEach((s, i) => {
          const h = Math.max(0, Math.min(5, Number(fw[s.k] || 0)));
          const sx = boxX + 60 + i * colW + colW / 2;
          for (let lv = 1; lv <= 5; lv += 1) {
            host.roundedRectPath(ctx, sx - 32, boxY + 332 - lv * 32, 64, 24, 6);
            ctx.fillStyle = lv <= h ? s.c : (isLight ? "rgba(25,72,55,0.1)" : "rgba(255,255,255,0.08)");
            ctx.fill();
          }
          ctx.fillStyle = textMain;
          ctx.font = '700 17px "PingFang SC", sans-serif';
          ctx.fillText(`${s.n} ${h}`, sx, boxY + 365);
        });
        ctx.fillStyle = textMuted;
        ctx.font = '600 18px "PingFang SC", sans-serif';
        ctx.fillText(`剩余线索 ${game.clues ?? 0}/${game.max_clues ?? 8} · 剩余引信 ${game.fuses ?? 0}/${game.max_fuses ?? 3}`, boxX + boxW / 2, boxY + 418);
      } else if (type === "bomb_defusal") {
        const secs = Math.max(0, Math.ceil(Number(game.remaining_seconds ?? 0)));
        const mm = String(Math.floor(secs / 60)).padStart(2, "0");
        const ss = String(secs % 60).padStart(2, "0");
        host.roundedRectPath(ctx, boxX + boxW / 2 - 150, boxY + 72, 300, 108, 18);
        ctx.fillStyle = "#081312";
        ctx.fill();
        ctx.strokeStyle = game.coop_won ? "#22c58b" : "#f06a60";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.fillStyle = game.coop_won ? "#34d399" : "#fb7185";
        ctx.font = '900 60px "JetBrains Mono", monospace';
        ctx.fillText(`${mm}:${ss}`, boxX + boxW / 2, boxY + 130);
        const mods = Array.isArray(game.modules) ? game.modules : [];
        const total = Math.max(1, Number(game.total_modules || mods.length || 4));
        const step = Math.min(126, (boxW - 100) / total);
        for (let i = 0; i < total; i += 1) {
          const m = mods[i];
          const mx = boxX + boxW / 2 + (i - (total - 1) / 2) * step;
          host.roundedRectPath(ctx, mx - 48, boxY + 225, 96, 66, 12);
          ctx.fillStyle = m?.disarmed ? "rgba(34, 197, 139, 0.24)" : "rgba(240, 106, 96, 0.2)";
          ctx.fill();
          ctx.strokeStyle = m?.disarmed ? "#22c58b" : "#f06a60";
          ctx.lineWidth = 2;
          ctx.stroke();
          ctx.fillStyle = textMain;
          ctx.font = '700 16px "PingFang SC", sans-serif';
          ctx.fillText(m?.disarmed ? "已拆除 ✓" : `模块 ${i + 1}`, mx, boxY + 260);
        }
        ctx.fillStyle = textMuted;
        ctx.font = '700 21px "PingFang SC", sans-serif';
        ctx.fillText(`拆除 ${game.disarmed_count ?? 0}/${total} · 失误 ${game.strikes ?? 0}/${game.max_strikes ?? 3} · SN ${game.serial_number || "---"}`, boxX + boxW / 2, boxY + 358);
      } else if (type === "boss_raid") {
        const bName = host.botName ? host.botName() : "搭档";
        ctx.fillStyle = "#f06a60";
        ctx.font = '800 38px "Songti SC", "PingFang SC", serif';
        ctx.fillText(`第 ${game.stage ?? 1}/${game.total_stages ?? 3} 层 · ${game.boss?.name || "秘境巨兽"}`, boxX + boxW / 2, boxY + 112);
        const hHp = game.human?.hp ?? 0;
        const hMax = game.human?.max_hp ?? 30;
        const bHp = game.bot?.hp ?? 0;
        const bMax = game.bot?.max_hp ?? 30;
        ctx.fillStyle = "#22c58b";
        ctx.font = '800 32px "JetBrains Mono", monospace';
        ctx.fillText(`你 ${hHp}/${hMax} HP`, boxX + boxW * 0.28, boxY + 236);
        ctx.fillStyle = "#38bdf8";
        ctx.fillText(`${bName.slice(0, 6)} ${bHp}/${bMax} HP`, boxX + boxW * 0.72, boxY + 236);
        ctx.fillStyle = "#f0b95b";
        ctx.font = '700 24px "PingFang SC", sans-serif';
        ctx.fillText(`双人羁绊能量 ${game.bond_gauge ?? 0}% · 激战 ${game.turn_number ?? 1} 回合`, boxX + boxW / 2, boxY + 345);
      } else if (type === "coop_minesweeper") {
        const cells = Array.isArray(game.cells) ? game.cells : [];
        const rows = cells.length || Number(game.rows || 9);
        const cols = (cells[0] && cells[0].length) || Number(game.cols || 9);
        const cellSz = Math.min(30, Math.floor(270 / Math.max(rows, cols)));
        const gridW = cols * (cellSz + 3);
        const gridH = rows * (cellSz + 3);
        const gx = boxX + (boxW - gridW) / 2;
        const gy = boxY + 56;
        for (let r = 0; r < rows; r += 1) {
          for (let c = 0; c < cols; c += 1) {
            const st = cells[r]?.[c]?.state || "hidden";
            const cx = gx + c * (cellSz + 3);
            const cy = gy + r * (cellSz + 3);
            host.roundedRectPath(ctx, cx, cy, cellSz, cellSz, 4);
            ctx.fillStyle = st === "revealed"
              ? (isLight ? "#d1fae5" : "rgba(34, 197, 139, 0.32)")
              : st === "flagged"
              ? "#f59e0b"
              : st === "defused"
              ? "#f06a60"
              : (isLight ? "rgba(25,72,55,0.14)" : "rgba(148,198,178,0.16)");
            ctx.fill();
          }
        }
        ctx.fillStyle = textMain;
        ctx.font = '700 22px "PingFang SC", sans-serif';
        ctx.fillText(`安全格 ${game.safe_revealed ?? 0}/${game.safe_total ?? 71} · 剩余护盾 ${game.shields ?? 0}/${game.max_shields ?? 3}`, boxX + boxW / 2, gy + gridH + 46);
      } else if (type === "codenames_duet") {
        const cards = Array.isArray(game.cards) ? game.cards : [];
        const cw = 136;
        const ch = 58;
        const gap = 10;
        const gw = cw * 4 + gap * 3;
        const gx = boxX + (boxW - gw) / 2;
        const gy = boxY + 62;
        cards.slice(0, 16).forEach((card, i) => {
          const r = Math.floor(i / 4);
          const c = i % 4;
          const x = gx + c * (cw + gap);
          const y = gy + r * (ch + gap);
          host.roundedRectPath(ctx, x, y, cw, ch, 10);
          const role = card.revealed ? card.role : "hidden";
          ctx.fillStyle = role === "agent"
            ? "rgba(34, 197, 139, 0.34)"
            : role === "assassin"
            ? "rgba(239, 68, 68, 0.44)"
            : role === "bystander"
            ? (isLight ? "rgba(100,116,139,0.18)" : "rgba(148,163,184,0.16)")
            : (isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.07)");
          ctx.fill();
          ctx.strokeStyle = role === "agent" ? "#22c58b" : role === "assassin" ? "#ef4444" : "rgba(148,198,178,0.22)";
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.fillStyle = textMain;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText(String(card.word || "").slice(0, 5), x + cw / 2, y + ch / 2 + 1);
        });
        ctx.fillStyle = textMuted;
        ctx.font = '700 21px "PingFang SC", sans-serif';
        ctx.fillText(`已联络特工 ${game.agents_found ?? 0}/${game.agents_total ?? 8} · 剩余 ${game.turns_left ?? 0}/${game.max_turns ?? 9} 回合`, boxX + boxW / 2, boxY + 392);
      } else if (type === "azul") {
        // Twin 5x5 Cathedral Stained-Glass Wall Miniatures
        const azHex = {
          emerald: "#10b981",
          amber: "#f59e0b",
          sapphire: "#0ea5e9",
          ruby: "#f43f5e",
          amethyst: "#a855f7",
        };
        const azSym = { emerald: "◆", amber: "☀", sapphire: "≈", ruby: "❀", amethyst: "★" };
        const azOrder = ["emerald", "amber", "sapphire", "ruby", "amethyst"];
        const pattern = Array.isArray(game.wall_pattern) ? game.wall_pattern : null;
        const gridSz = 230;
        const gap = 52;
        const startX = boxX + (boxW - (gridSz * 2 + gap)) / 2;
        const startY = boxY + 94;
        const drawWall = (playerData, gx, title) => {
          ctx.fillStyle = textMain;
          ctx.font = '800 21px "PingFang SC", "Microsoft YaHei", sans-serif';
          ctx.fillText(title, gx + gridSz / 2, startY - 30);
          host.roundedRectPath(ctx, gx - 8, startY - 8, gridSz + 16, gridSz + 16, 14);
          ctx.fillStyle = isLight ? "#e5efe9" : "#0b1822";
          ctx.fill();
          ctx.strokeStyle = isLight ? "rgba(154,98,8,0.32)" : "rgba(240,185,91,0.42)";
          ctx.lineWidth = 2;
          ctx.stroke();
          const cSz = gridSz / 5;
          for (let r = 0; r < 5; r += 1) {
            for (let c = 0; c < 5; c += 1) {
              const color = pattern?.[r]?.[c] || azOrder[(c - r + 5) % 5];
              const placed = Boolean(playerData?.wall?.[r]?.[c]);
              const tx = gx + c * cSz + 3;
              const ty = startY + r * cSz + 3;
              const tw = cSz - 6;
              host.roundedRectPath(ctx, tx, ty, tw, tw, 6);
              ctx.fillStyle = placed ? (azHex[color] || "#22c58b") : (isLight ? "rgba(25,72,55,0.10)" : "rgba(255,255,255,0.06)");
              ctx.fill();
              ctx.fillStyle = placed ? (color === "amber" ? "#291400" : "#ffffff") : (isLight ? "rgba(25,72,55,0.35)" : "rgba(255,255,255,0.22)");
              ctx.font = '800 18px "PingFang SC", sans-serif';
              ctx.fillText(azSym[color] || "◆", tx + tw / 2, ty + tw / 2 + 1);
            }
          }
        };
        const bName = host.botName ? host.botName() : "Bot";
        drawWall(game.human, startX, `你的花窗 · ${game.human?.score ?? 0} 分`);
        drawWall(game.bot, startX + gridSz + gap, `${bName.slice(0, 6)} 花窗 · ${game.bot?.score ?? 0} 分`);
        ctx.fillStyle = textMuted;
        ctx.font = '700 19px "PingFang SC", sans-serif';
        ctx.fillText(
          `第 ${game.round_number ?? 1} 轮收官 · 满行 ${game.human_completed_rows ?? 0} · 满列 ${game.human_completed_cols ?? 0} · 同色 ${game.human_completed_colors ?? 0}`,
          boxX + boxW / 2,
          startY + gridSz + 46,
        );
      } else if (type === "the_mind") {
        const cx = boxX + boxW / 2;
        const cy = boxY + 178;
        ctx.beginPath();
        ctx.arc(cx, cy, 86, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(34, 197, 139, 0.16)";
        ctx.fill();
        ctx.strokeStyle = "#22c58b";
        ctx.lineWidth = 4;
        ctx.stroke();
        ctx.fillStyle = textMain;
        ctx.font = '900 66px "JetBrains Mono", monospace';
        ctx.fillText(game.pile_top ? String(game.pile_top) : "--", cx, cy + 4);
        ctx.fillStyle = "#f0b95b";
        ctx.font = '800 26px "PingFang SC", sans-serif';
        ctx.fillText(`第 ${game.level ?? 1} / ${game.max_level ?? 6} 关 · 同步率 ${Math.round(Number(game.sync_rate ?? 100))}%`, cx, boxY + 324);
        ctx.fillStyle = textMuted;
        ctx.font = '600 20px "PingFang SC", sans-serif';
        ctx.fillText(`剩余生命 ${game.lives ?? 0}/${game.max_lives ?? 3} · 飞镖 ${game.stars ?? 0}/${game.max_stars ?? 2} · 完美层数 ${game.perfect_levels ?? 0}`, cx, boxY + 372);
      } else if (type === "undercover") {
        ctx.fillStyle = "#a78bfa";
        ctx.font = '800 24px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(`词库：${game.category_label || "词海迷局"} · 共 ${game.round || 1} 轮`, boxX + boxW / 2, boxY + 96);
        const cardW = 260;
        const cardH = 148;
        const gap = 42;
        const sx = boxX + (boxW - cardW * 2 - gap) / 2;
        const sy = boxY + 146;
        // Civilian word box
        host.roundedRectPath(ctx, sx, sy, cardW, cardH, 16);
        ctx.fillStyle = "rgba(34, 197, 139, 0.2)";
        ctx.fill();
        ctx.strokeStyle = "#22c58b";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = textMuted;
        ctx.font = '700 18px "PingFang SC", sans-serif';
        ctx.fillText("平民词", sx + cardW / 2, sy + 42);
        ctx.fillStyle = textMain;
        ctx.font = '900 40px "Songti SC", "PingFang SC", serif';
        ctx.fillText(String(game.civilian_word || "保密"), sx + cardW / 2, sy + 98);
        // Undercover word box
        host.roundedRectPath(ctx, sx + cardW + gap, sy, cardW, cardH, 16);
        ctx.fillStyle = "rgba(244, 63, 94, 0.2)";
        ctx.fill();
        ctx.strokeStyle = "#f43f5e";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = textMuted;
        ctx.font = '700 18px "PingFang SC", sans-serif';
        ctx.fillText("卧底词", sx + cardW + gap + cardW / 2, sy + 42);
        ctx.fillStyle = textMain;
        ctx.font = '900 40px "Songti SC", "PingFang SC", serif';
        ctx.fillText(String(game.undercover_word || "保密"), sx + cardW + gap + cardW / 2, sy + 98);
        ctx.fillStyle = textMuted;
        ctx.font = '600 20px "PingFang SC", sans-serif';
        ctx.fillText(`参战 ${(game.seats || []).length} 人 · ${game.winner_label || "真相大白"}`, boxX + boxW / 2, boxY + 356);
      } else if (type === "draw_relay") {
        const chains = Array.isArray(game.chains) ? game.chains : [];
        const first = chains[0];
        const entries = Array.isArray(first?.entries) ? first.entries : [];
        const startText = entries[0]?.text || "灵魂脑洞开场";
        const endText = entries[entries.length - 1]?.text || "魔性演变收官";
        ctx.fillStyle = "#f0b95b";
        ctx.font = '800 26px "PingFang SC", sans-serif';
        ctx.fillText(`灵魂画廊 · 共 ${chains.length} 条魔性演变链`, boxX + boxW / 2, boxY + 96);
        ctx.fillStyle = textMain;
        ctx.font = '800 30px "Songti SC", "PingFang SC", serif';
        wrapCanvasText(ctx, `起：「${startText}」`, boxW - 88, 2).forEach((ln, i) => {
          ctx.fillText(ln, boxX + boxW / 2, boxY + 178 + i * 38);
        });
        ctx.fillStyle = "#38bdf8";
        ctx.font = '800 26px sans-serif';
        ctx.fillText("↓  魔性演变  ↓", boxX + boxW / 2, boxY + 266);
        ctx.fillStyle = "#22c58b";
        ctx.font = '800 30px "Songti SC", "PingFang SC", serif';
        wrapCanvasText(ctx, `终：「${endText}」`, boxW - 88, 2).forEach((ln, i) => {
          ctx.fillText(ln, boxX + boxW / 2, boxY + 332 + i * 38);
        });
      } else {
        // Turtle Soup / 20 Questions literary dossier centerpiece
        const title = type === "turtle_soup"
          ? (game.puzzle?.title || "海龟汤谜案")
          : `谜底：${game.answer || "默契猜心"}`;
        ctx.fillStyle = "#f0b95b";
        ctx.font = '700 34px "Songti SC", "STSong", serif';
        wrapCanvasText(ctx, title, boxW - 80, 2).forEach((ln, i) => {
          ctx.fillText(ln, boxX + boxW / 2, boxY + 135 + i * 44);
        });
        const detail = type === "turtle_soup"
          ? `提问 ${game.question_count || 0} 次 · 提示 ${game.hints_used || 0} 次 · 事实 ${game.discovered_fact_count || 0}/${game.key_fact_count || 0}`
          : `提问 ${game.question_count || 0}/${game.max_questions || 20} 次 · 最终默契热度 ${game.heat || 0}%`;
        ctx.fillStyle = textMain;
        ctx.font = '600 22px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(detail, boxX + boxW / 2, boxY + 280);
      }

      ctx.restore();
    }

    async function openMatchCardModal() {
      const room = host.getRoom();
      if (!room) return;

      // Ensure live board is on the final step before snapshotting
      const savedReplayIndex = replayIndex;
      const wasScrubbed = replayActive && replayIndex < replaySteps.length;
      if (wasScrubbed) {
        replayIndex = replaySteps.length;
        host.drawBoard();
      }

      const W = 900;
      const H = 1200;
      const canvas = document.createElement("canvas");
      canvas.width = W;
      canvas.height = H;
      const ctx = canvas.getContext("2d");
      const isLight = host.getTheme() === "light";

      // Starlight Observatory / Antique Star Atlas backdrop
      const bg = ctx.createLinearGradient(0, 0, W, H);
      if (isLight) {
        bg.addColorStop(0, "#f6efe0");
        bg.addColorStop(0.55, "#efe6d4");
        bg.addColorStop(1, "#e8dcc4");
      } else {
        bg.addColorStop(0, "#050916");
        bg.addColorStop(0.5, "#0a1228");
        bg.addColorStop(1, "#060b1c");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Subtle cosmic indigo & champagne-brass radial depth glows
      const orb1 = ctx.createRadialGradient(160, 140, 20, 160, 140, 440);
      orb1.addColorStop(0, isLight ? "rgba(156, 113, 36, 0.12)" : "rgba(56, 88, 178, 0.20)");
      orb1.addColorStop(1, "rgba(56, 88, 178, 0)");
      ctx.fillStyle = orb1;
      ctx.fillRect(0, 0, W, H);

      const orb2 = ctx.createRadialGradient(760, 190, 20, 760, 190, 380);
      orb2.addColorStop(0, isLight ? "rgba(42, 60, 102, 0.08)" : "rgba(207, 169, 98, 0.14)");
      orb2.addColorStop(1, "rgba(207, 169, 98, 0)");
      ctx.fillStyle = orb2;
      ctx.fillRect(0, 0, W, H);

      // Delicate deterministic starlight dust on dark card
      if (!isLight) {
        ctx.save();
        for (let si = 0; si < 42; si++) {
          const sx = ((si * 173 + 67) % (W - 96)) + 48;
          const sy = ((si * 293 + 91) % (H - 96)) + 48;
          const sr = si % 7 === 0 ? 1.6 : 0.9;
          ctx.fillStyle = si % 5 === 0 ? "rgba(247, 223, 166, 0.48)" : "rgba(218, 232, 255, 0.34)";
          ctx.beginPath();
          ctx.arc(sx, sy, sr, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }

      // Architectural brass double atlas frame
      host.roundedRectPath(ctx, 32, 32, W - 64, H - 64, 6);
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.48)" : "rgba(207, 169, 98, 0.56)";
      ctx.lineWidth = 2.0;
      ctx.stroke();

      host.roundedRectPath(ctx, 42, 42, W - 84, H - 84, 4);
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.22)" : "rgba(207, 169, 98, 0.24)";
      ctx.lineWidth = 1.0;
      ctx.stroke();

      const textMain = isLight ? "#1a233b" : "#f1eadb";
      const textMuted = isLight ? "#6e778f" : "#8e99b8";
      const gold = isLight ? "#9c7124" : "#f5d896";
      const accent = isLight ? "#8c6218" : "#d4ae64";

      // Brand header + game constellation
      const cMeta = window.StarlightSky && window.StarlightSky.constellations
        ? window.StarlightSky.constellations[room.game_type]
        : null;
      const headerLabel = cMeta && cMeta.zh
        ? `STARLIGHT OBSERVATORY · 星光游戏台 · ${cMeta.zh}`
        : "STARLIGHT OBSERVATORY · 星光游戏台";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = accent;
      ctx.font = '800 17px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.fillText(headerLabel, 76, 94);

      ctx.textAlign = "right";
      ctx.fillStyle = textMuted;
      ctx.font = '600 16px "JetBrains Mono", monospace';
      const dateStr = new Date().toLocaleDateString("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit" });
      ctx.fillText(`ROOM ${room.room_id || ""} · ${dateStr}`, W - 76, 94);

      // Outcome crest
      const outcome = resolveOutcomeSummary(room);
      ctx.textAlign = "center";
      ctx.fillStyle = outcome.tier === "victory" ? gold : outcome.tier === "defeat" ? "#e46b58" : textMain;
      ctx.font = '900 54px "Songti SC", "STSong", "Microsoft YaHei", serif';
      ctx.fillText(outcome.headline, W / 2, 178);

      ctx.fillStyle = textMuted;
      ctx.font = '600 22px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.fillText(outcome.subline, W / 2, 232);

      // Centerpiece board / table miniature
      drawVisualPreviewOnCard(ctx, room, 76, 276, W - 152, 470, isLight);

      // 3-Column Match Stats strip
      const statY = 780;
      const statH = 114;
      host.roundedRectPath(ctx, 76, statY, W - 152, statH, 6);
      ctx.fillStyle = isLight ? "rgba(255, 252, 245, 0.92)" : "rgba(12, 19, 38, 0.92)";
      ctx.fill();
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.30)" : "rgba(207, 169, 98, 0.32)";
      ctx.lineWidth = 1.4;
      ctx.stroke();

      const playerDisplay = room.visitor_display_name || (room.visitor_number ? `${room.visitor_number}号玩家` : "星穹访客");
      const isCoopV7 = ["hanabi", "bomb_defusal", "boss_raid", "coop_minesweeper", "codenames_duet", "the_mind"].includes(room.game_type);
      const isPartyV10 = ["werewolf", "avalon", "undercover", "uno", "draw_relay", "texas_holdem"].includes(room.game_type);
      const bName = host.botName ? host.botName() : (String(room?.bot_name || "").trim() || "Bot");
      const statsCols = isCoopV7
        ? [
          { k: "协作战绩", v: `${room.score?.human ?? 0} 胜 / ${room.score?.games ?? 1} 局` },
          { k: "搭档伴侣", v: bName.slice(0, 10) },
          { k: "协作玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isPartyV10
        ? [
          { k: "派对阵容", v: `${(room.game?.seats || []).length || 0} 人同乐` },
          { k: "对局轮次", v: `第 ${room.game?.hand_number || room.game?.round || 1} 轮` },
          { k: "派对成员", v: playerDisplay.slice(0, 10) },
        ]
        : [
          { k: "房间总比分", v: `${room.score?.human ?? 0} : ${room.score?.bot ?? 0}` },
          { k: "本局记录", v: `${room.game?.move_count || room.game?.question_count || room.game?.round_number || (room.game?.human_guesses || []).length || room.game?.shots_fired_human || room.score?.games || 1} 回合` },
          { k: "对弈玩家", v: playerDisplay.slice(0, 10) },
        ];
      statsCols.forEach((col, i) => {
        const cx = 76 + ((W - 152) / 3) * (i + 0.5);
        ctx.fillStyle = textMuted;
        ctx.font = '600 17px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.fillText(col.k, cx, statY + 36);
        ctx.fillStyle = i === 0 ? gold : textMain;
        ctx.font = '800 28px "PingFang SC", "JetBrains Mono", sans-serif';
        ctx.fillText(col.v, cx, statY + 76);
      });

      // Bot's latest closing persona quote box
      const botMsgs = (Array.isArray(room.messages) ? room.messages : []).filter((m) => m.role === "bot" && m.content);
      const latestQuote = botMsgs.length
        ? botMsgs[botMsgs.length - 1].content
        : "这局切磋真畅快，期待下次再与你对弈一局！";

      const quoteY = 924;
      const quoteH = 166;
      host.roundedRectPath(ctx, 76, quoteY, W - 152, quoteH, 6);
      ctx.fillStyle = isLight ? "rgba(156, 113, 36, 0.08)" : "rgba(207, 169, 98, 0.08)";
      ctx.fill();
      ctx.strokeStyle = isLight ? "rgba(140, 108, 52, 0.30)" : "rgba(207, 169, 98, 0.34)";
      ctx.lineWidth = 1.4;
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.fillStyle = gold;
      ctx.font = '700 17px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.fillText(`✦ ${bName} 赛后评语`, 108, quoteY + 34);

      ctx.fillStyle = textMain;
      ctx.font = '600 22px "Songti SC", "PingFang SC", serif';
      const quoteLines = wrapCanvasText(ctx, `“${latestQuote}”`, W - 216, 3);
      quoteLines.forEach((line, idx) => {
        ctx.fillText(line, 108, quoteY + 76 + idx * 32);
      });

      // Footer signature
      ctx.textAlign = "center";
      ctx.fillStyle = textMuted;
      ctx.font = '600 15px "JetBrains Mono", monospace';
      ctx.fillText("星光游戏伴侣 · Starlight Game Companion", W / 2, H - 62);

      // Restore replay scrub position if needed
      if (wasScrubbed) {
        replayIndex = savedReplayIndex;
        host.drawBoard();
      }

      latestCardDataUrl = canvas.toDataURL("image/png");
      latestCardBlob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
      const img = document.getElementById("matchCardPreview");
      img.src = latestCardDataUrl;
      const dialog = document.getElementById("matchCardDialog");
      if (dialog?.showModal) dialog.showModal();
      host.SoundFX.chime();
    }

    /* ======================================================================
       3. Career Profile & 16-Badge Achievements Wall Modal + Unlock Toast
       ====================================================================== */
    function safeLucideIcon(name) {
      const raw = String(name || "award").trim();
      const iconsMap = window.lucide?.icons;
      if (!iconsMap) return raw;
      const pascal = raw.split("-").map((p) => (p ? p[0].toUpperCase() + p.slice(1) : "")).join("");
      return iconsMap[pascal] ? raw : "award";
    }

    function checkNewBadges(room) {
      const badges = Array.isArray(room?.newly_unlocked_badges) ? room.newly_unlocked_badges : [];
      if (!badges.length) return;
      const fresh = badges.filter((b) => {
        const key = `${b.id}:${room.score?.games || 0}`;
        if (shownBadges.has(key)) return false;
        shownBadges.add(key);
        return true;
      });
      if (!fresh.length) return;
      const badge = fresh[0];
      const banner = document.getElementById("achievementBanner");
      if (!banner) return;
      window.clearTimeout(badgeTimer);
      document.getElementById("achievementTitle").textContent = fresh.length > 1
        ? `${badge.name} 等 ${fresh.length} 枚徽章`
        : badge.name;
      document.getElementById("achievementDesc").textContent = badge.desc || "已永久收录至你的个人战绩墙";
      host.setButtonIcon(document.getElementById("achievementEmblem"), safeLucideIcon(badge.icon));
      banner.hidden = false;
      host.SoundFX.win();
      badgeTimer = window.setTimeout(() => { banner.hidden = true; }, 4800);
    }

    async function openProfileModal() {
      const dialog = document.getElementById("profileDialog");
      const body = document.getElementById("profileBody");
      if (!dialog || !body) return;
      body.replaceChildren();
      const loading = document.createElement("div");
      loading.className = "profile-empty";
      loading.textContent = "正在读取生涯战绩与成就徽章…";
      body.appendChild(loading);
      if (dialog.showModal) dialog.showModal();

      try {
        const response = await window.fetch(
          host.endpoint("profile", `?visitor_token=${encodeURIComponent(host.getVisitorToken())}`),
          { cache: "no-store" },
        );
        const payload = await response.json();
        const data = payload?.data ?? payload;
        renderProfileContent(data);
      } catch (error) {
        body.replaceChildren();
        const err = document.createElement("div");
        err.className = "profile-empty";
        err.textContent = error?.message || "暂时无法读取战绩档案";
        body.appendChild(err);
      }
    }

    function renderProfileContent(data) {
      const body = document.getElementById("profileBody");
      body.replaceChildren();
      if (!data?.bound || !data?.profile) {
        const empty = document.createElement("div");
        empty.className = "profile-empty";
        const icon = document.createElement("span");
        icon.className = "overlay-emblem";
        icon.innerHTML = '<i data-lucide="shield-check"></i>';
        const strong = document.createElement("strong");
        strong.textContent = "绑定 QQ 身份后解锁个人战绩墙";
        const p = document.createElement("p");
        p.textContent = data?.message || "匿名观众的对局不会跨房间保存。在 QQ 中发送页面绑定令牌后，即可永久记录 36 款游戏的胜率、最高连胜并解锁 41 枚专属成就徽章！";
        empty.append(icon, strong, p);
        body.appendChild(empty);
        host.icons();
        return;
      }

      const p = data.profile;
      document.getElementById("profileModalTitle").textContent = `${p.display_name || "玩家"} 的生涯档案`;

      // KPI Strip
      const kpis = document.createElement("section");
      kpis.className = "profile-kpis";
      [
        { label: "累计对局", value: `${p.total_games ?? 0} 局`, cls: "" },
        { label: "综合胜率", value: `${Math.round(Number(p.win_rate || 0))}%`, cls: "accent" },
        { label: "最高连胜", value: `${p.best_win_streak ?? 0} 连胜`, cls: "gold" },
        { label: "成就解锁", value: `${p.unlocked_badge_count ?? 0} / ${p.total_badge_count ?? 41}`, cls: "gold" },
      ].forEach((item) => {
        const card = document.createElement("div");
        card.className = `profile-kpi ${item.cls}`;
        const sp = document.createElement("span");
        sp.textContent = item.label;
        const st = document.createElement("strong");
        st.textContent = item.value;
        card.append(sp, st);
        kpis.appendChild(card);
      });
      body.appendChild(kpis);

      // Per-Game Breakdown (all 36 games)
      const totalCatalog = Object.keys(p.per_game || {}).length || 36;
      const gamesSec = document.createElement("section");
      gamesSec.className = "profile-section";
      const gamesHead = document.createElement("div");
      gamesHead.className = "profile-section-head";
      const h3g = document.createElement("h3");
      h3g.textContent = `全游戏战绩分布（已体验 ${p.distinct_games_played ?? 0} / ${totalCatalog} 款）`;
      gamesHead.appendChild(h3g);
      const gamesGrid = document.createElement("div");
      gamesGrid.className = "profile-games-grid";
      const entries = Object.values(p.per_game || {}).sort((a, b) => Number(b.played || 0) - Number(a.played || 0));
      entries.forEach((g) => {
        const played = Number(g.played || 0);
        const wins = Number(g.wins || 0);
        const rate = played > 0 ? Math.round((wins / played) * 100) : 0;
        const row = document.createElement("div");
        row.className = `profile-game-row${played === 0 ? " is-unplayed" : ""}`;
        const top = document.createElement("div");
        top.className = "profile-game-top";
        const name = document.createElement("strong");
        name.textContent = g.label || g.game_type;
        const meta = document.createElement("span");
        meta.textContent = played > 0
          ? `${wins}胜 ${g.draws || 0}平 ${g.losses || 0}负 · ${rate}%`
          : "尚未体验";
        top.append(name, meta);
        const bar = document.createElement("div");
        bar.className = "profile-bar";
        const fill = document.createElement("span");
        fill.className = "profile-bar-fill";
        fill.style.width = `${rate}%`;
        bar.appendChild(fill);
        row.append(top, bar);
        gamesGrid.appendChild(row);
      });
      gamesSec.append(gamesHead, gamesGrid);
      body.appendChild(gamesSec);

      // 16-Badge Achievements Wall
      const badgeSec = document.createElement("section");
      badgeSec.className = "profile-section";
      const badgeHead = document.createElement("div");
      badgeHead.className = "profile-section-head";
      const h3b = document.createElement("h3");
      h3b.textContent = "成就徽章墙";
      badgeHead.appendChild(h3b);
      const bGrid = document.createElement("div");
      bGrid.className = "badges-grid";
      const badges = Array.isArray(p.badges) ? p.badges : [];
      badges.forEach((b) => {
        const card = document.createElement("article");
        const tier = b.tier || "bronze";
        card.className = `badge-card tier-${tier} ${b.unlocked ? "is-unlocked" : "is-locked"}`;
        const top = document.createElement("div");
        top.className = "badge-top";
        const ico = document.createElement("span");
        ico.className = "badge-icon-wrap";
        const iEl = document.createElement("i");
        iEl.setAttribute("data-lucide", safeLucideIcon(b.icon));
        ico.appendChild(iEl);
        const tag = document.createElement("span");
        tag.className = "badge-tier-tag";
        tag.textContent = b.unlocked ? (TIER_LABELS[tier] || tier) : "未解锁";
        top.append(ico, tag);
        const title = document.createElement("strong");
        title.textContent = b.name;
        const desc = document.createElement("p");
        desc.textContent = b.desc;
        card.append(top, title, desc);
        bGrid.appendChild(card);
      });
      badgeSec.append(badgeHead, bGrid);
      body.appendChild(badgeSec);
      host.icons();
    }

    function syncMatchCardTrigger() {
      const btn = document.getElementById("matchCardTrigger");
      const room = host.getRoom();
      if (!btn || !room) return;
      const finished = Boolean(
        room.status === "finished" || room.game?.finished || room.game?.winner || room.game?.draw
      );
      btn.hidden = !finished || !room.game;
    }

    /* ======================================================================
       Bind Modal & Replay Controls
       ====================================================================== */
    function bindEvents() {
      // Replay controls
      document.getElementById("replayFirst")?.addEventListener("click", () => {
        stopReplayPlay();
        setReplayIndex(0);
      });
      document.getElementById("replayPrev")?.addEventListener("click", () => {
        stopReplayPlay();
        setReplayIndex(replayIndex - 1);
      });
      document.getElementById("replayNext")?.addEventListener("click", () => {
        stopReplayPlay();
        setReplayIndex(replayIndex + 1);
      });
      document.getElementById("replayLast")?.addEventListener("click", () => {
        stopReplayPlay();
        setReplayIndex(replaySteps.length);
      });
      document.getElementById("replaySlider")?.addEventListener("input", (event) => {
        stopReplayPlay();
        setReplayIndex(Number(event.target.value));
      });
      document.getElementById("replayPlay")?.addEventListener("click", () => {
        if (replayTimer) {
          stopReplayPlay();
          return;
        }
        if (replayIndex >= replaySteps.length) setReplayIndex(0);
        replayTimer = window.setInterval(() => {
          if (replayIndex >= replaySteps.length) {
            stopReplayPlay();
            return;
          }
          setReplayIndex(replayIndex + 1);
        }, 720);
        updateReplayPlayButton();
      });

      // Match Card controls
      document.getElementById("matchCardTrigger")?.addEventListener("click", openMatchCardModal);
      const cardDialog = document.getElementById("matchCardDialog");
      document.getElementById("matchCardClose")?.addEventListener("click", () => cardDialog?.close());
      cardDialog?.addEventListener("click", (event) => {
        if (event.target === cardDialog) cardDialog.close();
      });
      document.getElementById("matchCardDownload")?.addEventListener("click", () => {
        if (!latestCardDataUrl) return;
        const room = host.getRoom();
        const a = document.createElement("a");
        a.href = latestCardDataUrl;
        a.download = `game-companion-${room?.game_type || "match"}-${room?.room_id || "card"}.png`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        host.showToast("战报卡 PNG 已开始保存");
      });
      document.getElementById("matchCardCopy")?.addEventListener("click", async () => {
        if (!latestCardBlob) return;
        try {
          if (window.navigator.clipboard?.write && typeof window.ClipboardItem === "function") {
            await window.navigator.clipboard.write([
              new window.ClipboardItem({ "image/png": latestCardBlob }),
            ]);
            host.showToast("战报图片已复制到剪贴板");
            return;
          }
        } catch (_error) {
          // Fall back to guidance toast
        }
        host.showToast("当前浏览器不支持直接复制图片，请点击「保存 PNG」");
      });

      // Career Profile controls
      document.getElementById("profileButton")?.addEventListener("click", openProfileModal);
      const profileDialog = document.getElementById("profileDialog");
      document.getElementById("profileClose")?.addEventListener("click", () => profileDialog?.close());
      profileDialog?.addEventListener("click", (event) => {
        if (event.target === profileDialog) profileDialog.close();
      });
    }

    bindEvents();

    return {
      syncReplayUi,
      getReplayOverride,
      stopReplayPlay,
      syncMatchCardTrigger,
      checkNewBadges,
      openMatchCardModal,
      openProfileModal,
    };
  }

  window.GameCompanionV4Features = { create: createModule };
})();
