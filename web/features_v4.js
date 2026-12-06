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

  const V13_DUEL_GAMES = ["chess", "go", "hive", "game_2048"];
  const V13_MULTI_GAMES = [
    "doudizhu",
    "mahjong",
    "splendor",
    "love_letter",
    "da_vinci_code",
    "exploding_kittens",
    "wavelength",
    "micro_mystery",
  ];
  const V13_COOP_GAMES = ["wavelength", "micro_mystery"];
  const V15_DUEL_GAMES = [
    "planet_merge",
    "word_connections",
    "starlight_echo",
    "starlight_rhythm",
    "spire_climb",
  ];
  const V15_MULTI_GAMES = [
    "starlight_auction",
    "mini_monopoly",
    "starlight_settlers",
    "auto_battler",
    "starlight_chase",
    "blokus",
    "carcassonne",
    "starlight_court",
    "mini_trpg",
  ];
  const V15_COOP_GAMES = ["mini_trpg"];

  const GAME_LABELS = {
    gomoku: "五子棋",
    xiangqi: "中国象棋",
    tictactoe: "井字棋",
    othello: "黑白棋",
    connect4: "四子棋",
    liars_dice: "大话骰",
    battleship: "海战棋",
    mastermind: "珠玑妙算",
    pig_dice: "贪心骰子",
    blackjack: "二十一点",
    turtle_soup: "海龟汤",
    twenty_questions: "20 问",
    draw_guess: "你画我猜",
    fate_roulette: "命运轮盘",
    ludo: "飞行棋",
    liars_bar: "骗子酒馆",
    old_maid: "抽鬼牌",
    custom_board: "自定义冒险棋",
    truth_or_dare: "真心话大冒险",
    hanabi: "烟花协奏",
    bomb_defusal: "双人拆弹",
    boss_raid: "秘境共斗",
    coop_minesweeper: "协力扫雷",
    codenames_duet: "双人代号",
    the_mind: "心灵感应",
    laser_chess: "星镜折射",
    azul: "琉璃花窗",
    chain_reaction: "量子链爆",
    tsuro: "星河航道",
    peggle: "星辉弹珠",
    werewolf: "月影狼人杀",
    avalon: "阿瓦隆",
    undercover: "谁是卧底",
    uno: "霓虹UNO",
    draw_relay: "灵魂画手传声筒",
    texas_holdem: "星曜德州扑克",
    chess: "国际象棋",
    go: "迷你围棋",
    hive: "昆虫棋",
    game_2048: "星穹2048",
    doudizhu: "斗地主",
    mahjong: "星穹麻将",
    splendor: "璀璨宝石",
    love_letter: "星穹密信",
    da_vinci_code: "达芬奇密码",
    exploding_kittens: "超新星炸弹猫",
    wavelength: "星盘波长",
    micro_mystery: "迷你搜证推理",
    starlight_auction: "星穹拍卖行",
    mini_monopoly: "迷你星际大富翁",
    starlight_settlers: "星海拓荒",
    auto_battler: "星穹迷你自走棋",
    starlight_chase: "星海追凶",
    blokus: "星界拼砖",
    carcassonne: "星界卡卡颂",
    starlight_court: "星穹荒诞法庭",
    mini_trpg: "10回合微跑团",
    planet_merge: "行星大合成",
    word_connections: "星穹连词",
    starlight_echo: "星盘回响",
    starlight_rhythm: "星轨节拍",
    spire_climb: "星穹爬塔",
  };

  const GAME_ICONS = {
    gomoku: "grid-3x3",
    xiangqi: "circle-dot",
    tictactoe: "grid-2x2",
    othello: "circle-dot",
    connect4: "grip",
    liars_dice: "dices",
    battleship: "radar",
    mastermind: "gem",
    pig_dice: "dice-5",
    blackjack: "spade",
    turtle_soup: "shell",
    twenty_questions: "message-circle-question",
    draw_guess: "paintbrush",
    fate_roulette: "target",
    ludo: "plane",
    liars_bar: "wine",
    old_maid: "ghost",
    custom_board: "map",
    truth_or_dare: "heart-handshake",
    hanabi: "sparkles",
    bomb_defusal: "bomb",
    boss_raid: "swords",
    coop_minesweeper: "shield",
    codenames_duet: "key-round",
    the_mind: "brain",
    laser_chess: "zap",
    azul: "gem",
    chain_reaction: "atom",
    tsuro: "orbit",
    peggle: "star",
    werewolf: "moon",
    avalon: "shield",
    undercover: "eye-off",
    uno: "flame",
    draw_relay: "brush",
    texas_holdem: "spade",
    chess: "crown",
    go: "circle-dot",
    hive: "hexagon",
    game_2048: "grid-2x2",
    doudizhu: "spade",
    mahjong: "layout-grid",
    splendor: "gem",
    love_letter: "mail",
    da_vinci_code: "key-round",
    exploding_kittens: "flame",
    wavelength: "compass",
    micro_mystery: "search",
    starlight_auction: "gavel",
    mini_monopoly: "landmark",
    starlight_settlers: "hexagon",
    auto_battler: "swords",
    starlight_chase: "footprints",
    blokus: "blocks",
    carcassonne: "castle",
    starlight_court: "scale",
    mini_trpg: "scroll-text",
    planet_merge: "globe",
    word_connections: "link-2",
    starlight_echo: "music",
    starlight_rhythm: "disc-3",
    spire_climb: "mountain",
  };

  const V13_BADGE_HINT_PATTERNS = [
    { key: "chess", icon: "crown", fallbackName: "皇冠棋王" },
    { key: "go_", icon: "circle-dot", fallbackName: "天元弈士" },
    { key: "hive", icon: "hexagon", fallbackName: "蜂巢统帅" },
    { key: "2048", icon: "grid-2x2", fallbackName: "星核倍增" },
    { key: "doudizhu", icon: "spade", fallbackName: "牌桌地主" },
    { key: "mahjong", icon: "layout-grid", fallbackName: "四风雀神" },
    { key: "splendor", icon: "gem", fallbackName: "瑰宝大亨" },
    { key: "love_letter", icon: "mail", fallbackName: "密信传奇" },
    { key: "da_vinci", icon: "key-round", fallbackName: "密匙破译" },
    { key: "exploding", icon: "flame", fallbackName: "拆弹灵猫" },
    { key: "kitten", icon: "flame", fallbackName: "拆弹灵猫" },
    { key: "wavelength", icon: "compass", fallbackName: "同频共鸣" },
    { key: "mystery", icon: "search", fallbackName: "星镜神探" },
    { key: "planet_supernova", icon: "globe", fallbackName: "超新星铸造师" },
    { key: "word_weaver", icon: "link-2", fallbackName: "星穹织词师" },
    { key: "echo_maestro", icon: "music", fallbackName: "星盘乐师" },
    { key: "rhythm_virtuoso", icon: "disc-3", fallbackName: "星轨演奏家" },
    { key: "spire_conqueror", icon: "mountain", fallbackName: "星塔征服者" },
    { key: "auction_tycoon", icon: "gavel", fallbackName: "拍卖行大亨" },
    { key: "monopoly_baron", icon: "landmark", fallbackName: "星港大亨" },
    { key: "settlers_pioneer", icon: "hexagon", fallbackName: "星海拓荒王" },
    { key: "autobattler_tactician", icon: "swords", fallbackName: "星灵战术家" },
    { key: "chase_mastermind", icon: "footprints", fallbackName: "星海神探" },
    { key: "blokus_architect", icon: "blocks", fallbackName: "星界建筑师" },
    { key: "carcassonne_lord", icon: "castle", fallbackName: "卡卡颂领主" },
    { key: "court_orator", icon: "scale", fallbackName: "金牌大辩手" },
    { key: "trpg_legend", icon: "scroll-text", fallbackName: "微跑团传奇" },
  ];

  const CHESS_GLYPHS = {
    wK: "♔", wQ: "♕", wR: "♖", wB: "♗", wN: "♘", wP: "♙",
    bK: "♚", bQ: "♛", bR: "♜", bB: "♝", bN: "♞", bP: "♟",
  };

  const SPL_GEM_COLORS = [
    { key: "white", label: "钻", fill: "#f1f5f9", ink: "#0f172a" },
    { key: "blue", label: "蓝", fill: "#3b82f6", ink: "#ffffff" },
    { key: "green", label: "翠", fill: "#10b981", ink: "#ffffff" },
    { key: "red", label: "红", fill: "#ef4444", ink: "#ffffff" },
    { key: "black", label: "曜", fill: "#334155", ink: "#f8fafc" },
    { key: "gold", label: "金", fill: "#f59e0b", ink: "#1e1b08" },
  ];

  const TILE_2048_STYLE = {
    [-1]: { bg: "#38bdf8", fg: "#062134" },
    0: { bg: "rgba(148,163,184,0.14)", fg: "transparent" },
    2: { bg: "#1e293b", fg: "#f1eadb" },
    4: { bg: "#273755", fg: "#f5e3b8" },
    8: { bg: "#8c5a2b", fg: "#fff7e6" },
    16: { bg: "#b45309", fg: "#fffbeb" },
    32: { bg: "#c2410c", fg: "#fff7ed" },
    64: { bg: "#b91c1c", fg: "#fef2f2" },
    128: { bg: "#ca8a04", fg: "#fffbeb" },
    256: { bg: "#d97706", fg: "#fffbeb" },
    512: { bg: "#7c3aed", fg: "#f5f3ff" },
    1024: { bg: "#4f46e5", fg: "#eef2ff" },
    2048: { bg: "#eab308", fg: "#1c1304" },
  };

  const MJ_NUM_MAP = { "1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六", "7": "七", "8": "八", "9": "九" };
  const MJ_SUIT_MAP = { m: "萬", p: "筒", s: "条" };
  const MJ_HONOR_MAP = { E: "東", S: "南", W: "西", N: "北", Z: "中", F: "發", B: "白" };

  function formatMiniMahjongTile(tile) {
    if (!tile) return { top: "✦", bot: "", color: "#1e293b" };
    const code = String(typeof tile === "string" ? tile : (tile.code || "")).trim();
    if (MJ_HONOR_MAP[code]) {
      const col = code === "Z" ? "#dc2626" : code === "F" ? "#15803d" : "#1e293b";
      return { top: MJ_HONOR_MAP[code], bot: "", color: col };
    }
    const m = code.match(/^([1-9])([mps])$/i);
    if (m) {
      const s = m[2].toLowerCase();
      const col = s === "m" ? "#b91c1c" : s === "p" ? "#1d4ed8" : "#15803d";
      return { top: MJ_NUM_MAP[m[1]] || m[1], bot: MJ_SUIT_MAP[s] || "", color: col };
    }
    const lbl = String(tile.label || code || "牌").slice(0, 2);
    return { top: lbl[0] || "牌", bot: lbl[1] || "", color: "#1e293b" };
  }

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
    function resolveGameTitle(type) {
      return GAME_LABELS[type] || host.gameLabel?.() || "星光对局";
    }

    function resolveOutcomeSummary(room) {
      const type = room?.game_type;
      const game = room?.game || {};
      const gLabel = resolveGameTitle(type);
      let tier = "draw";
      let headline = "对局完成";
      let subline = `${gLabel} · ${host.difficultyLabel(room?.difficulty)}`;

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
        headline = game.winner_label || `${gLabel} · 派对圆满收官！`;
      } else if (V13_DUEL_GAMES.includes(type)) {
        subline = type === "game_2048" && game.mode === "solo"
          ? `${gLabel} · 单人星穹挑战`
          : `${gLabel} · ${host.difficultyLabel(room?.difficulty)}`;
        const winTitles = {
          chess: "皇冠将杀 · 国际象棋大胜！",
          go: "天元星阵 · 围棋胜势收官！",
          hive: "蜂巢合围 · 昆虫棋胜出！",
          game_2048: game.mode === "solo" ? "星穹倍增 · 高分凯旋！" : "星穹倍增 · 竞速大捷！",
        };
        if (game.draw || game.winner === "draw") {
          tier = "draw";
          headline = "旗鼓相当 · 精彩平局";
        } else if (game.winner === "human") {
          tier = "victory";
          headline = winTitles[type] || `${gLabel} · 精彩获胜！`;
        } else {
          tier = "defeat";
          headline = "星阵交锋 · 下局再战";
        }
      } else if (V13_MULTI_GAMES.includes(type)) {
        const seatCount = Array.isArray(game.seats) ? game.seats.length : 0;
        const modeTag = V13_COOP_GAMES.includes(type) ? "多人协作" : "多人牌桌";
        subline = `${gLabel} · ${modeTag}${seatCount ? ` (${seatCount}人局)` : ""}`;
        const viewerSeatId = game.viewer_seat_id;
        const viewerSeat = Array.isArray(game.seats)
          ? game.seats.find((s) => s.seat_id === viewerSeatId)
          : null;
        let viewerWon = false;
        let isDefeat = false;
        if (type === "doudizhu") {
          viewerWon = Boolean(
            viewerSeat && (
              (game.winner === "landlord" && viewerSeat.role === "landlord")
              || (game.winner === "farmers" && viewerSeat.role === "farmer")
            ),
          );
          isDefeat = Boolean(viewerSeat && game.winner && !viewerWon);
        } else if (type === "wavelength") {
          viewerWon = game.winner === "team";
          isDefeat = game.winner === "miss";
        } else if (type === "micro_mystery") {
          viewerWon = game.winner === "detectives";
          isDefeat = game.winner === "culprit";
        } else if (type === "mahjong") {
          viewerWon = Boolean(viewerSeatId && game.winner && game.winner !== "draw" && game.winner === viewerSeatId);
          isDefeat = Boolean(viewerSeatId && game.winner && game.winner !== "draw" && !viewerWon);
        } else {
          const winIds = String(game.winner || "").split(",").filter(Boolean);
          viewerWon = Boolean(viewerSeatId && winIds.includes(viewerSeatId));
          isDefeat = Boolean(viewerSeatId && winIds.length > 0 && !viewerWon);
        }
        tier = viewerWon ? "victory" : (isDefeat ? "defeat" : "draw");
        const fallbackHeadlines = {
          doudizhu: game.winner === "landlord" ? "地主称雄 · 斗地主收官！" : "农民齐心 · 逆转凯旋！",
          mahjong: game.winner === "draw" ? "荒牌流局 · 雀桌收官" : "和牌收官 · 四风雀神！",
          splendor: "瑰宝登顶 · 声望封冠！",
          love_letter: "密信传情 · 宫廷胜出！",
          da_vinci_code: "密牌破译 · 真相锁定！",
          exploding_kittens: "拆弹幸存 · 笑到最后！",
          wavelength: viewerWon ? "心有灵犀 · 星盘同频！" : "频段惜偏 · 下局再合拍",
          micro_mystery: viewerWon ? "真相大白 · 锁定真凶！" : "迷雾未散 · 下案再破",
        };
        headline = game.winner_label || fallbackHeadlines[type] || `${gLabel} · 精彩收官！`;
      } else if (V15_DUEL_GAMES.includes(type)) {
        subline = game.mode === "solo"
          ? `${gLabel} · 单人星穹挑战`
          : game.mode === "coop"
          ? `${gLabel} · 双星协作模式`
          : `${gLabel} · ${host.difficultyLabel(room?.difficulty)}`;
        const winTitles = {
          planet_merge: game.mode === "solo" ? "超新星诞生 · 星海凯旋！" : "行星合成 · 竞速大捷！",
          word_connections: game.mode === "coop" ? "词海同频 · 协作破译！" : "星穹连词 · 完美归类！",
          starlight_echo: game.mode === "coop" ? "双星协奏 · 完美回响！" : "星盘回响 · 乐律封王！",
          starlight_rhythm: game.mode === "solo" ? "星轨全连 · 演奏圆满！" : "星轨节拍 · 同谱大捷！",
          spire_climb: game.mode === "coop" ? "双星登顶 · 征服星塔！" : "星穹爬塔 · 凯旋登顶！",
        };
        if (game.draw || game.winner === "draw") {
          tier = "draw";
          headline = "旗鼓相当 · 精彩平局";
        } else if (game.winner === "human") {
          tier = "victory";
          headline = winTitles[type] || `${gLabel} · 精彩获胜！`;
        } else {
          tier = "defeat";
          headline = "星穹历练 · 下局再战";
        }
      } else if (V15_MULTI_GAMES.includes(type)) {
        const seatCount = Array.isArray(game.seats) ? game.seats.length : 0;
        const modeTag = type === "mini_trpg"
          ? "星穹跑团"
          : type === "starlight_court"
          ? "多人法庭"
          : "多人策略";
        subline = `${gLabel} · ${modeTag}${seatCount ? ` (${seatCount}人局)` : ""}`;
        const viewerSeatId = game.viewer_seat_id;
        const viewerSeat = Array.isArray(game.seats)
          ? game.seats.find((s) => s.seat_id === viewerSeatId)
          : null;
        const winSeatIds = Array.isArray(game.winner_seat_ids) ? game.winner_seat_ids : [];
        let viewerWon = false;
        let isDefeat = false;
        if (type === "mini_trpg") {
          viewerWon = Boolean(
            game.winner === "party" || game.winner === "victory" || game.winner === "human"
            || (viewerSeatId && winSeatIds.includes(viewerSeatId)),
          );
          isDefeat = Boolean(game.finished && !viewerWon && game.winner !== "draw");
        } else if (type === "starlight_chase") {
          viewerWon = Boolean(
            (viewerSeatId && winSeatIds.includes(viewerSeatId))
            || (viewerSeat?.role && (
              (game.winner === "thief" && viewerSeat.role === "thief")
              || (game.winner === "detectives" && viewerSeat.role === "detective")
            )),
          );
          isDefeat = Boolean(viewerSeat && game.winner && game.winner !== "draw" && !viewerWon);
        } else {
          const winIds = winSeatIds.length
            ? winSeatIds
            : String(game.winner || "").split(",").filter(Boolean);
          viewerWon = Boolean(viewerSeatId && winIds.includes(viewerSeatId));
          isDefeat = Boolean(viewerSeatId && winIds.length > 0 && game.winner !== "draw" && !viewerWon);
        }
        tier = viewerWon ? "victory" : (isDefeat ? "defeat" : "draw");
        const fallbackHeadlines = {
          starlight_auction: "金槌落定 · 藏家夺魁！",
          mini_monopoly: "星港大亨 · 富甲星河！",
          starlight_settlers: "星海拓荒 · 建城称王！",
          auto_battler: "星灵列阵 · 战棋夺冠！",
          starlight_chase: game.winner === "thief" ? "暗影脱身 · 星盗潜逃！" : "天网恢恢 · 追凶告捷！",
          blokus: "棱角纵横 · 拼砖封王！",
          carcassonne: "星城落成 · 卡卡颂封爵！",
          starlight_court: "妙语连珠 · 法庭封神！",
          mini_trpg: viewerWon ? "十回传奇 · 跑团凯旋！" : "冒险落幕 · 下团再启",
        };
        headline = game.winner_label || fallbackHeadlines[type] || `${gLabel} · 精彩收官！`;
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

      // Snapshot live Canvas for 5 board games + Draw & Guess + Ludo + 4 v9 Canvas flagships + 4 v10 party Canvas arenas + 4 v13 Canvas arenas + 4 v15 Canvas arenas
      if ([
        "gomoku", "xiangqi", "othello", "tictactoe", "connect4", "draw_guess", "ludo",
        "laser_chess", "chain_reaction", "tsuro", "peggle",
        "werewolf", "avalon", "uno", "texas_holdem",
        "chess", "go", "hive", "wavelength",
        "planet_merge", "blokus", "carcassonne", "starlight_chase", "starlight_settlers",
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
          chess: "v13aChessCanvas",
          go: "v13aGoCanvas",
          hive: "v13aHiveCanvas",
        };
        const srcCanvas = type === "wavelength"
          ? document.querySelector("#v13Stage .wl-dial-canvas")
          : ["planet_merge", "blokus", "carcassonne", "starlight_chase", "starlight_settlers"].includes(type)
          ? document.querySelector("#v15Stage canvas")
          : document.getElementById(canvasMap[type] || "board");
        if (srcCanvas && srcCanvas.width >= 120 && srcCanvas.height >= 120) {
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
      } else if (type === "chess") {
        // Fallback crisp 8x8 mini Starlight chessboard
        const sz = 312;
        const gx = boxX + (boxW - sz) / 2;
        const gy = boxY + 48;
        const sq = sz / 8;
        const grid = Array.isArray(game.board) ? game.board : [];
        for (let r = 0; r < 8; r += 1) {
          for (let c = 0; c < 8; c += 1) {
            ctx.fillStyle = (r + c) % 2 === 0
              ? (isLight ? "#efe3c8" : "#223052")
              : (isLight ? "#b48d56" : "#111a33");
            ctx.fillRect(gx + c * sq, gy + r * sq, sq, sq);
            const cell = grid[r]?.[c];
            if (cell) {
              const code = typeof cell === "object"
                ? `${String(cell.color || "").toLowerCase()}${String(cell.type || "").toUpperCase()}`
                : String(cell);
              const glyph = CHESS_GLYPHS[code];
              if (glyph) {
                ctx.fillStyle = code.startsWith("w") ? "#fff8e6" : "#d4ae64";
                ctx.font = '700 26px "Segoe UI Symbol", "Apple Symbols", serif';
                ctx.fillText(glyph, gx + c * sq + sq / 2, gy + r * sq + sq / 2 + 1);
              }
            }
          }
        }
        ctx.strokeStyle = "#cfa962";
        ctx.lineWidth = 2;
        ctx.strokeRect(gx, gy, sz, sz);
        ctx.fillStyle = textMuted;
        ctx.font = '700 20px "PingFang SC", sans-serif';
        ctx.fillText(
          `第 ${game.move_count ?? 0} 步${game.checkmate ? " · 将杀终局" : game.stalemate ? " · 逼和" : ""}`,
          boxX + boxW / 2,
          gy + sz + 42,
        );
      } else if (type === "go") {
        // Fallback 9x9 / 13x13 mini Goban
        const n = Number(game.size || (Array.isArray(game.board) ? game.board.length : 9) || 9);
        const sz = 304;
        const pad = 22;
        const gx = boxX + (boxW - sz) / 2;
        const gy = boxY + 46;
        host.roundedRectPath(ctx, gx, gy, sz, sz, 10);
        ctx.fillStyle = isLight ? "#dfbe82" : "#1a233d";
        ctx.fill();
        ctx.strokeStyle = "#cfa962";
        ctx.lineWidth = 2;
        ctx.stroke();
        const step = (sz - pad * 2) / Math.max(1, n - 1);
        ctx.strokeStyle = isLight ? "rgba(60, 42, 16, 0.45)" : "rgba(207, 169, 98, 0.35)";
        ctx.lineWidth = 1;
        for (let i = 0; i < n; i += 1) {
          const p = pad + i * step;
          ctx.beginPath(); ctx.moveTo(gx + pad, gy + p); ctx.lineTo(gx + sz - pad, gy + p); ctx.stroke();
          ctx.beginPath(); ctx.moveTo(gx + p, gy + pad); ctx.lineTo(gx + p, gy + sz - pad); ctx.stroke();
        }
        const grid = Array.isArray(game.board) ? game.board : [];
        const stoneR = Math.max(5, Math.min(13, step * 0.43));
        for (let r = 0; r < n; r += 1) {
          for (let c = 0; c < n; c += 1) {
            const v = Number(grid[r]?.[c] || 0);
            if (!v) continue;
            ctx.beginPath();
            ctx.arc(gx + pad + c * step, gy + pad + r * step, stoneR, 0, Math.PI * 2);
            ctx.fillStyle = v === 1 ? "#0b1020" : "#f8f4e8";
            ctx.fill();
            ctx.strokeStyle = v === 1 ? "#cfa962" : "#94a3b8";
            ctx.lineWidth = 1.2;
            ctx.stroke();
          }
        }
        const bScore = game.territory?.black_score;
        const wScore = game.territory?.white_score;
        ctx.fillStyle = textMain;
        ctx.font = '700 20px "PingFang SC", sans-serif';
        ctx.fillText(
          bScore !== undefined && wScore !== undefined
            ? `${n}×${n} 棋盘 · 黑 ${bScore} 目 : 白 ${wScore} 目（贴 ${game.komi ?? 5.5}）`
            : `${n}×${n} 棋盘 · 黑提 ${game.captures?.black ?? 0} 子 · 白提 ${game.captures?.white ?? 0} 子`,
          boxX + boxW / 2,
          gy + sz + 44,
        );
      } else if (type === "hive") {
        // Fallback Hive hexagonal surround emblem
        const cx = boxX + boxW / 2;
        const cy = boxY + 180;
        const drawHex = (hx, hy, rad, fill, stroke) => {
          ctx.beginPath();
          for (let i = 0; i < 6; i += 1) {
            const ang = (Math.PI / 180) * (60 * i - 30);
            const px = hx + rad * Math.cos(ang);
            const py = hy + rad * Math.sin(ang);
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.closePath();
          ctx.fillStyle = fill;
          ctx.fill();
          ctx.strokeStyle = stroke;
          ctx.lineWidth = 2.5;
          ctx.stroke();
        };
        const botSur = Number(game.queen_surrounded?.bot ?? 0);
        const humSur = Number(game.queen_surrounded?.human ?? 0);
        drawHex(cx, cy, 56, "rgba(245, 185, 66, 0.22)", "#f5b942");
        for (let i = 0; i < 6; i += 1) {
          const ang = (Math.PI / 180) * (60 * i);
          const nx = cx + Math.cos(ang) * 98;
          const ny = cy + Math.sin(ang) * 98;
          const filled = i < botSur;
          drawHex(nx, ny, 34, filled ? "rgba(74, 222, 128, 0.28)" : "rgba(148, 163, 184, 0.10)", filled ? "#4ade80" : "rgba(207, 169, 98, 0.35)");
        }
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 44px serif';
        ctx.fillText("♛", cx, cy + 4);
        ctx.fillStyle = textMain;
        ctx.font = '700 22px "PingFang SC", sans-serif';
        ctx.fillText(`敌方蜂后合围 ${botSur}/6  ·  我方蜂后受围 ${humSur}/6`, cx, boxY + 358);
        ctx.fillStyle = textMuted;
        ctx.font = '600 18px "PingFang SC", sans-serif';
        ctx.fillText(`共激战 ${game.move_count ?? 0} 步 · 棋盘现存 ${(game.cells || []).length} 处蜂巢`, cx, boxY + 402);
      } else if (type === "game_2048") {
        // Crisp 4x4 Starlight 2048 tile board + Duel/Solo scoreboard
        const isDuel = game.mode !== "solo" && Array.isArray(game.bot_board);
        const gridSz = 264;
        const gx = isDuel ? boxX + 54 : boxX + (boxW - gridSz) / 2;
        const gy = boxY + 62;
        host.roundedRectPath(ctx, gx - 10, gy - 10, gridSz + 20, gridSz + 20, 14);
        ctx.fillStyle = isLight ? "#e6dcc8" : "#0b1328";
        ctx.fill();
        ctx.strokeStyle = "rgba(207, 169, 98, 0.45)";
        ctx.lineWidth = 2;
        ctx.stroke();
        const gap = 8;
        const cell = (gridSz - gap * 3) / 4;
        const hBoard = Array.isArray(game.human_board) ? game.human_board : [];
        for (let r = 0; r < 4; r += 1) {
          for (let c = 0; c < 4; c += 1) {
            const val = Number(hBoard[r]?.[c] || 0);
            const st = TILE_2048_STYLE[val] || (val > 2048 ? { bg: "#f59e0b", fg: "#1c1304" } : TILE_2048_STYLE[0]);
            const tx = gx + c * (cell + gap);
            const ty = gy + r * (cell + gap);
            host.roundedRectPath(ctx, tx, ty, cell, cell, 8);
            ctx.fillStyle = st.bg;
            ctx.fill();
            if (val !== 0) {
              ctx.fillStyle = st.fg;
              ctx.font = val >= 1000 ? '900 18px "JetBrains Mono", monospace' : '900 22px "JetBrains Mono", monospace';
              ctx.fillText(val === -1 ? "❄" : String(val), tx + cell / 2, ty + cell / 2 + 1);
            }
          }
        }
        if (isDuel) {
          const rx = gx + gridSz + 46;
          const rw = boxX + boxW - rx - 34;
          const rcx = rx + rw / 2;
          ctx.fillStyle = "#f5d896";
          ctx.font = '800 22px "PingFang SC", sans-serif';
          ctx.fillText("星穹 2048 竞速", rcx, gy + 34);
          ctx.fillStyle = "#4ade80";
          ctx.font = '900 54px "JetBrains Mono", monospace';
          ctx.fillText(String(game.human_score ?? 0), rcx, gy + 108);
          ctx.fillStyle = textMuted;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText(`你的得分（最高 ${game.human_max_tile ?? 0}）`, rcx, gy + 150);
          ctx.fillStyle = "#f06a60";
          ctx.font = '900 48px "JetBrains Mono", monospace';
          ctx.fillText(String(game.bot_score ?? 0), rcx, gy + 220);
          ctx.fillStyle = textMuted;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText(`对手得分（最高 ${game.bot_max_tile ?? 0}）`, rcx, gy + 260);
        }
        ctx.fillStyle = textMain;
        ctx.font = '700 21px "PingFang SC", sans-serif';
        ctx.fillText(
          isDuel
            ? `滑动 ${game.human_moves ?? game.move_count ?? 0} 步 · 发送冰霜陨石 ${game.pending_frost_sent ?? 0} 次`
            : `单人总分 ${game.human_score ?? 0} · 最高星核 ${game.human_max_tile ?? 0} · ${game.human_moves ?? 0} 步`,
          boxX + boxW / 2,
          gy + gridSz + 58,
        );
      } else if (type === "doudizhu") {
        // Landlord bottom-3 cards + multiplier badges + 3-seat score deltas
        const cx = boxX + boxW / 2;
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "PingFang SC", sans-serif';
        const tags = [`倍率 ×${game.multiplier ?? 1}`];
        if (game.bomb_count) tags.push(`炸弹 ${game.bomb_count}`);
        if (game.spring) tags.push("春天 2×");
        ctx.fillText(`斗地主 · ${tags.join(" · ")}`, cx, boxY + 62);

        const bottom = Array.isArray(game.bottom_cards) ? game.bottom_cards : [];
        if (bottom.length) {
          bottom.slice(0, 3).forEach((card, i) => {
            const cw = 72;
            const ch = 96;
            const x = cx + (i - 1) * 92 - cw / 2;
            const y = boxY + 102;
            host.roundedRectPath(ctx, x, y, cw, ch, 10);
            ctx.fillStyle = "#fbf7ee";
            ctx.fill();
            ctx.strokeStyle = "#cfa962";
            ctx.lineWidth = 2;
            ctx.stroke();
            const isRed = card.suit === "H" || card.suit === "D" || Number(card.rank) === 17;
            ctx.fillStyle = isRed ? "#c42b2b" : "#182132";
            ctx.font = '800 24px "PingFang SC", sans-serif';
            ctx.fillText(String(card.label || "?").slice(0, 3), x + cw / 2, y + ch / 2 + 2);
          });
          ctx.fillStyle = textMuted;
          ctx.font = '600 17px "PingFang SC", sans-serif';
          ctx.fillText("地主三张底牌", cx, boxY + 220);
        }

        const seats = Array.isArray(game.seats) ? game.seats : [];
        const seatW = Math.min(200, (boxW - 84) / Math.max(1, seats.length));
        seats.slice(0, 3).forEach((s, i) => {
          const sx = cx + (i - (Math.min(3, seats.length) - 1) / 2) * (seatW + 16) - seatW / 2;
          const sy = boxY + 258;
          const isLd = s.role === "landlord";
          host.roundedRectPath(ctx, sx, sy, seatW, 132, 14);
          ctx.fillStyle = isLd ? "rgba(245, 185, 66, 0.16)" : (isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.06)");
          ctx.fill();
          ctx.strokeStyle = isLd ? "#f5b942" : "rgba(207, 169, 98, 0.3)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.fillStyle = isLd ? "#f5d896" : textMuted;
          ctx.font = '700 16px "PingFang SC", sans-serif';
          ctx.fillText(isLd ? "👑 地主" : "农民", sx + seatW / 2, sy + 28);
          ctx.fillStyle = textMain;
          ctx.font = '800 20px "PingFang SC", sans-serif';
          ctx.fillText(String(s.name || "牌手").slice(0, 7), sx + seatW / 2, sy + 64);
          const delta = Number(s.score_delta ?? 0);
          ctx.fillStyle = delta > 0 ? "#4ade80" : delta < 0 ? "#f06a60" : textMuted;
          ctx.font = '900 24px "JetBrains Mono", monospace';
          ctx.fillText(`${delta >= 0 ? "+" : ""}${delta}`, sx + seatW / 2, sy + 102);
        });
      } else if (type === "mahjong") {
        // Winning Mahjong tiles + fan breakdown (or draw scores)
        const cx = boxX + boxW / 2;
        const wh = game.winning_hand;
        if (wh && Array.isArray(wh.tiles) && wh.tiles.length) {
          const winSeat = (game.seats || []).find((s) => s.seat_id === wh.seat_id);
          ctx.fillStyle = "#f5d896";
          ctx.font = '800 24px "PingFang SC", sans-serif';
          ctx.fillText(
            `${winSeat?.name || "胜者"} 和牌 · ${wh.total_han ?? 1} 番 · ${wh.points ?? 0} 点`,
            cx,
            boxY + 70,
          );
          const tiles = wh.tiles.slice(0, 14);
          const tw = Math.min(44, Math.floor((boxW - 72) / Math.max(1, tiles.length)) - 4);
          const th = Math.round(tw * 1.48);
          const totalW = tiles.length * (tw + 4) - 4;
          const startX = cx - totalW / 2;
          const ty = boxY + 120;
          tiles.forEach((t, idx) => {
            const x = startX + idx * (tw + 4);
            const fmt = formatMiniMahjongTile(t);
            host.roundedRectPath(ctx, x, ty, tw, th, 6);
            ctx.fillStyle = "#faf6ea";
            ctx.fill();
            ctx.strokeStyle = "#cfa962";
            ctx.lineWidth = 1.5;
            ctx.stroke();
            ctx.fillStyle = fmt.color;
            ctx.font = `800 ${Math.max(14, Math.round(tw * 0.48))}px "Songti SC", "PingFang SC", serif`;
            if (fmt.bot) {
              ctx.fillText(fmt.top, x + tw / 2, ty + th * 0.34);
              ctx.fillText(fmt.bot, x + tw / 2, ty + th * 0.72);
            } else {
              ctx.fillText(fmt.top, x + tw / 2, ty + th / 2 + 1);
            }
          });
          const fans = Array.isArray(wh.fans) ? wh.fans : [];
          const fanLine = fans.map((f) => `${f.name || ""} ${f.han || 1}番`).join(" · ") || "门前清自摸和";
          ctx.fillStyle = textMain;
          ctx.font = '700 21px "PingFang SC", sans-serif';
          wrapCanvasText(ctx, fanLine, boxW - 84, 2).forEach((ln, idx) => {
            ctx.fillText(ln, cx, boxY + 258 + idx * 34);
          });
        } else {
          ctx.fillStyle = "#f5d896";
          ctx.font = '800 30px "Songti SC", "PingFang SC", serif';
          ctx.fillText(game.winner === "draw" ? "流局结算 · 星穹麻将" : "星穹麻将收官", cx, boxY + 112);
        }
        const seats = Array.isArray(game.seats) ? game.seats : [];
        const colW = (boxW - 80) / Math.max(1, Math.min(4, seats.length));
        seats.slice(0, 4).forEach((s, i) => {
          const sx = boxX + 40 + colW * (i + 0.5);
          ctx.fillStyle = textMuted;
          ctx.font = '700 17px "PingFang SC", sans-serif';
          ctx.fillText(`${s.wind || ""}家 · ${String(s.name || "").slice(0, 5)}`, sx, boxY + 348);
          ctx.fillStyle = s.seat_id === game.winner ? "#4ade80" : textMain;
          ctx.font = '800 22px "JetBrains Mono", monospace';
          ctx.fillText(`${s.score ?? 25000}`, sx, boxY + 384);
        });
      } else if (type === "splendor") {
        // 5-gem + gold bank medallions + seat prestige leaderboard
        const cx = boxX + boxW / 2;
        SPL_GEM_COLORS.forEach((gem, i) => {
          const gx = cx + (i - 2.5) * 96;
          const gy = boxY + 98;
          ctx.beginPath();
          ctx.arc(gx, gy, 30, 0, Math.PI * 2);
          ctx.fillStyle = gem.fill;
          ctx.fill();
          ctx.strokeStyle = "#cfa962";
          ctx.lineWidth = 2;
          ctx.stroke();
          ctx.fillStyle = gem.ink;
          ctx.font = '800 20px "PingFang SC", sans-serif';
          ctx.fillText(gem.label, gx, gy + 1);
        });
        const ranked = (Array.isArray(game.seats) ? game.seats.slice() : [])
          .sort((a, b) => Number(b.points || 0) - Number(a.points || 0));
        ranked.slice(0, 4).forEach((s, idx) => {
          const ry = boxY + 178 + idx * 62;
          const isWin = s.seat_id === game.winner;
          host.roundedRectPath(ctx, boxX + 52, ry, boxW - 104, 50, 10);
          ctx.fillStyle = isWin ? "rgba(245, 185, 66, 0.18)" : (isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.06)");
          ctx.fill();
          ctx.strokeStyle = isWin ? "#f5b942" : "rgba(207, 169, 98, 0.24)";
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.textAlign = "left";
          ctx.fillStyle = textMain;
          ctx.font = '700 20px "PingFang SC", sans-serif';
          ctx.fillText(`${isWin ? "👑 " : `#${idx + 1} `}${String(s.name || "宝石商").slice(0, 9)}`, boxX + 74, ry + 26);
          ctx.textAlign = "right";
          ctx.fillStyle = isWin ? "#f5d896" : textMuted;
          ctx.font = '800 20px "JetBrains Mono", monospace';
          ctx.fillText(`${s.points ?? 0} 声望 · ${(s.nobles || []).length} 贵族 · ${s.cards_count ?? 0} 卡`, boxX + boxW - 74, ry + 26);
        });
        ctx.textAlign = "center";
      } else if (type === "love_letter") {
        // Royal wax seal scoreboard
        const cx = boxX + boxW / 2;
        const target = Number(game.target_tokens || 4);
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "Songti SC", "PingFang SC", serif';
        ctx.fillText(`星穹密信 · 目标 ${target} 枚火漆印`, cx, boxY + 66);
        const seats = (Array.isArray(game.seats) ? game.seats.slice() : [])
          .sort((a, b) => Number(b.tokens || 0) - Number(a.tokens || 0));
        seats.slice(0, 4).forEach((s, idx) => {
          const ry = boxY + 114 + idx * 66;
          const isWin = s.seat_id === game.winner;
          host.roundedRectPath(ctx, boxX + 54, ry, boxW - 108, 54, 12);
          ctx.fillStyle = isWin ? "rgba(245, 185, 66, 0.18)" : (isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.06)");
          ctx.fill();
          ctx.strokeStyle = isWin ? "#f5b942" : "rgba(207, 169, 98, 0.28)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.textAlign = "left";
          ctx.fillStyle = textMain;
          ctx.font = '700 20px "PingFang SC", sans-serif';
          ctx.fillText(`${isWin ? "✉ " : ""}${String(s.name || "送信者").slice(0, 9)}`, boxX + 76, ry + 28);
          ctx.textAlign = "right";
          const tokens = Number(s.tokens || 0);
          ctx.fillStyle = "#f59e0b";
          ctx.font = '800 22px "PingFang SC", sans-serif';
          ctx.fillText(`${"★".repeat(Math.min(6, tokens))}${"☆".repeat(Math.max(0, Math.min(6, target) - tokens))}  (${tokens}/${target})`, boxX + boxW - 76, ry + 28);
        });
        ctx.textAlign = "center";
        if (game.round_summary) {
          ctx.fillStyle = textMuted;
          ctx.font = '600 18px "PingFang SC", sans-serif';
          wrapCanvasText(ctx, game.round_summary, boxW - 88, 2).forEach((ln, i) => {
            ctx.fillText(ln, cx, boxY + 394 + i * 26);
          });
        }
      } else if (type === "da_vinci_code") {
        // Signature beveled black & ivory sorted code tiles
        const cx = boxX + boxW / 2;
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "PingFang SC", sans-serif';
        ctx.fillText(`达芬奇密码 · 破译密牌总览`, cx, boxY + 60);
        const seats = Array.isArray(game.seats) ? game.seats : [];
        seats.slice(0, 3).forEach((s, rowIdx) => {
          const ry = boxY + 114 + rowIdx * 108;
          const isWin = s.seat_id === game.winner;
          ctx.fillStyle = isWin ? "#4ade80" : textMuted;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText(`${isWin ? "👑 " : ""}${String(s.name || "破译者").slice(0, 9)} (${s.alive ? "幸存" : "出局"})`, cx, ry);
          const tiles = (s.seat_id === game.viewer_seat_id && Array.isArray(game.my_tiles))
            ? game.my_tiles
            : (Array.isArray(s.tiles) ? s.tiles : []);
          const shown = tiles.slice(0, 10);
          const tw = 44;
          const th = 56;
          const gap = 8;
          const startX = cx - (shown.length * (tw + gap) - gap) / 2;
          shown.forEach((t, ti) => {
            const x = startX + ti * (tw + gap);
            const y = ry + 18;
            const isBlack = t.color === "black";
            host.roundedRectPath(ctx, x, y, tw, th, 8);
            ctx.fillStyle = isBlack ? "#111827" : "#f8f4ea";
            ctx.fill();
            ctx.strokeStyle = t.revealed ? "#cfa962" : "#64748b";
            ctx.lineWidth = t.revealed ? 2 : 1.2;
            ctx.stroke();
            ctx.fillStyle = isBlack ? "#f5e3b8" : "#111827";
            ctx.font = '900 22px "JetBrains Mono", monospace';
            const numTxt = (t.number !== null && t.number !== undefined) ? String(t.number) : "?";
            ctx.fillText(numTxt, x + tw / 2, y + th / 2 + 1);
          });
        });
      } else if (type === "exploding_kittens") {
        // Semicircular supernova danger meter + survivor roster
        const cx = boxX + boxW / 2;
        const cy = boxY + 210;
        const r = 108;
        ctx.beginPath();
        ctx.arc(cx, cy, r, Math.PI, Math.PI * 2);
        ctx.strokeStyle = isLight ? "rgba(25,72,55,0.16)" : "rgba(255,255,255,0.12)";
        ctx.lineWidth = 18;
        ctx.lineCap = "round";
        ctx.stroke();
        const prob = Math.max(0, Math.min(100, Number(game.bomb_probability || 0)));
        ctx.beginPath();
        ctx.arc(cx, cy, r, Math.PI, Math.PI + (Math.PI * prob) / 100);
        ctx.strokeStyle = prob >= 50 ? "#ef4444" : prob >= 25 ? "#f59e0b" : "#22c58b";
        ctx.lineWidth = 18;
        ctx.stroke();
        ctx.fillStyle = "#f5d896";
        ctx.font = '900 44px "JetBrains Mono", monospace';
        ctx.fillText(`${Math.round(prob)}%`, cx, cy - 28);
        ctx.fillStyle = textMuted;
        ctx.font = '700 18px "PingFang SC", sans-serif';
        ctx.fillText(`余牌 ${game.deck_count ?? 0} 张 · 超新星引爆概率`, cx, cy + 16);

        const seats = Array.isArray(game.seats) ? game.seats : [];
        const chipW = Math.min(138, (boxW - 88) / Math.max(1, seats.length));
        seats.slice(0, 5).forEach((s, i) => {
          const sx = cx + (i - (Math.min(5, seats.length) - 1) / 2) * (chipW + 10) - chipW / 2;
          const sy = boxY + 276;
          host.roundedRectPath(ctx, sx, sy, chipW, 110, 12);
          ctx.fillStyle = s.alive ? "rgba(34, 197, 139, 0.16)" : "rgba(239, 68, 68, 0.14)";
          ctx.fill();
          ctx.strokeStyle = s.seat_id === game.winner ? "#f5b942" : (s.alive ? "#22c58b" : "#ef4444");
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.fillStyle = textMain;
          ctx.font = '700 17px "PingFang SC", sans-serif';
          ctx.fillText(String(s.name || "猫客").slice(0, 6), sx + chipW / 2, sy + 32);
          ctx.fillStyle = s.alive ? "#4ade80" : "#f06a60";
          ctx.font = '800 18px "PingFang SC", sans-serif';
          ctx.fillText(s.seat_id === game.winner ? "👑 幸存冠军" : (s.alive ? "存活" : "✹ 爆星"), sx + chipW / 2, sy + 68);
          ctx.fillStyle = textMuted;
          ctx.font = '600 14px "PingFang SC", sans-serif';
          ctx.fillText(`拆弹 ${s.defuse_used ?? 0} 次`, sx + chipW / 2, sy + 94);
        });
      } else if (type === "wavelength") {
        // Fallback Brass Astrolabe Dial miniature
        const cx = boxX + boxW / 2;
        const cy = boxY + 266;
        const rad = 166;
        const posToAng = (p) => Math.PI + (Math.max(0, Math.min(100, Number(p))) / 100) * Math.PI;
        ctx.beginPath();
        ctx.arc(cx, cy, rad, Math.PI, Math.PI * 2);
        ctx.closePath();
        ctx.fillStyle = isLight ? "#efe4cc" : "#0b1328";
        ctx.fill();
        ctx.strokeStyle = "#cfa962";
        ctx.lineWidth = 3;
        ctx.stroke();
        if (game.target_center !== null && game.target_center !== undefined) {
          const tc = Number(game.target_center);
          [
            { half: 12, color: "rgba(59, 130, 246, 0.45)" },
            { half: 7, color: "rgba(245, 158, 11, 0.58)" },
            { half: 3, color: "rgba(239, 68, 68, 0.85)" },
          ].forEach((w) => {
            ctx.beginPath();
            ctx.moveTo(cx, cy);
            ctx.arc(cx, cy, rad - 4, posToAng(tc - w.half), posToAng(tc + w.half));
            ctx.closePath();
            ctx.fillStyle = w.color;
            ctx.fill();
          });
        }
        const nAng = posToAng(game.dial_pos ?? 50);
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + Math.cos(nAng) * (rad - 12), cy + Math.sin(nAng) * (rad - 12));
        ctx.strokeStyle = "#f5d896";
        ctx.lineWidth = 4;
        ctx.stroke();
        ctx.fillStyle = textMain;
        ctx.font = '800 22px "PingFang SC", sans-serif';
        ctx.fillText(
          `${game.spectrum?.left || "左端"}  ◀━━━▶  ${game.spectrum?.right || "右端"}`,
          cx,
          boxY + 324,
        );
        ctx.fillStyle = "#f5d896";
        ctx.font = '700 20px "PingFang SC", sans-serif';
        ctx.fillText(
          `线索：「${game.clue || "心灵共鸣"}」 · 协作总分 ${game.total_coop_score ?? 0}/${game.target_score ?? 10}`,
          cx,
          boxY + 372,
        );
      } else if (type === "micro_mystery") {
        // Detective dossier centerpiece
        const cx = boxX + boxW / 2;
        const cTitle = game.case?.title || "星穹悬案卷宗";
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 30px "Songti SC", "PingFang SC", serif';
        wrapCanvasText(ctx, `《${cTitle}》`, boxW - 88, 2).forEach((ln, i) => {
          ctx.fillText(ln, cx, boxY + 94 + i * 38);
        });
        const inspected = (game.evidences || []).filter((e) => e.inspected).length;
        const totalEv = (game.evidences || []).length || 6;
        host.roundedRectPath(ctx, boxX + 92, boxY + 178, boxW - 184, 92, 14);
        ctx.fillStyle = game.winner === "detectives" ? "rgba(34, 197, 139, 0.18)" : "rgba(239, 68, 68, 0.16)";
        ctx.fill();
        ctx.strokeStyle = game.winner === "detectives" ? "#22c58b" : "#ef4444";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = textMain;
        ctx.font = '800 26px "Songti SC", "PingFang SC", serif';
        ctx.fillText(
          game.truth?.culprit_name ? `结案真凶：${game.truth.culprit_name}` : "案卷已封存",
          cx,
          boxY + 214,
        );
        ctx.fillStyle = textMuted;
        ctx.font = '600 18px "PingFang SC", sans-serif';
        ctx.fillText(
          `现场勘验 ${inspected}/${totalEv} 项证物 · 线索时间线 ${(game.timeline || []).length} 条`,
          cx,
          boxY + 248,
        );
        if (game.truth?.motive) {
          ctx.fillStyle = textMain;
          ctx.font = '600 19px "PingFang SC", sans-serif';
          wrapCanvasText(ctx, `作案动机：${game.truth.motive}`, boxW - 96, 2).forEach((ln, i) => {
            ctx.fillText(ln, cx, boxY + 324 + i * 30);
          });
        }
      } else if (type === "planet_merge") {
        // 10-tier cosmic planets showcase + duel/solo score readout
        const cx = boxX + boxW / 2;
        const tiers = ["陨", "彗", "月", "火", "蓝", "海", "土", "红", "超", "✦"];
        const colors = ["#94a3b8", "#38bdf8", "#cbd5e1", "#f97316", "#22c58b", "#3b82f6", "#eab308", "#ef4444", "#8b5cf6", "#f5d896"];
        const maxTier = Math.max(0, Math.min(9, Number(game.human_max_tier ?? 0)));
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "PingFang SC", sans-serif';
        ctx.fillText(`行星大合成 · 最高达成星阶 Lv.${maxTier + 1}`, cx, boxY + 62);
        for (let i = 0; i < 10; i += 1) {
          const px = boxX + 68 + i * ((boxW - 136) / 9);
          const py = boxY + 148;
          const r = 14 + i * 2.1;
          ctx.beginPath();
          ctx.arc(px, py, r, 0, Math.PI * 2);
          ctx.fillStyle = i <= maxTier ? colors[i] : "rgba(148,163,184,0.18)";
          ctx.fill();
          if (i === maxTier) {
            ctx.strokeStyle = "#fff5d6";
            ctx.lineWidth = 3;
            ctx.stroke();
          }
          ctx.fillStyle = i <= maxTier ? "#091022" : textMuted;
          ctx.font = '800 14px "PingFang SC", sans-serif';
          ctx.fillText(tiers[i], px, py + 1);
        }
        const isDuel = game.mode !== "solo";
        if (isDuel) {
          ctx.fillStyle = "#22c58b";
          ctx.font = '900 68px "JetBrains Mono", monospace';
          ctx.fillText(String(game.human_score ?? 0), boxX + boxW * 0.3, boxY + 286);
          ctx.fillStyle = textMuted;
          ctx.font = '800 32px sans-serif';
          ctx.fillText("VS", cx, boxY + 286);
          ctx.fillStyle = "#f06a60";
          ctx.font = '900 68px "JetBrains Mono", monospace';
          ctx.fillText(String(game.bot_score ?? 0), boxX + boxW * 0.7, boxY + 286);
          ctx.fillStyle = textMuted;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText("玩家得分", boxX + boxW * 0.3, boxY + 344);
          ctx.fillText("对手得分", boxX + boxW * 0.7, boxY + 344);
        } else {
          ctx.fillStyle = "#f5d896";
          ctx.font = '900 76px "JetBrains Mono", monospace';
          ctx.fillText(String(game.human_score ?? 0), cx, boxY + 286);
          ctx.fillStyle = textMuted;
          ctx.font = '700 20px "PingFang SC", sans-serif';
          ctx.fillText(`共投放 ${game.drops_used ?? game.move_count ?? 0} 颗星体`, cx, boxY + 350);
        }
      } else if (type === "word_connections") {
        // 4 color-coded solved connection groups
        const cx = boxX + boxW / 2;
        const tierCols = ["#eab308", "#10b981", "#3b82f6", "#a855f7"];
        const groups = Array.isArray(game.solution_groups) && game.solution_groups.length
          ? game.solution_groups
          : (Array.isArray(game.solved_groups) ? game.solved_groups : []);
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "PingFang SC", sans-serif';
        ctx.fillText(`星穹连词 · 已破译 ${(game.solved_groups || []).length} / 4 组`, cx, boxY + 56);
        for (let i = 0; i < 4; i += 1) {
          const gItem = groups[i];
          const ry = boxY + 94 + i * 84;
          host.roundedRectPath(ctx, boxX + 46, ry, boxW - 92, 70, 12);
          ctx.fillStyle = gItem ? tierCols[Number(gItem.tier ?? gItem.difficulty ?? i) % 4] : "rgba(148,163,184,0.16)";
          ctx.fill();
          ctx.fillStyle = gItem ? "#0c1424" : textMuted;
          ctx.font = '800 20px "PingFang SC", sans-serif';
          ctx.fillText(gItem?.title || `未破译词组 #${i + 1}`, cx, ry + 24);
          ctx.font = '600 17px "PingFang SC", sans-serif';
          const wordsStr = Array.isArray(gItem?.words) ? gItem.words.join(" · ") : "？ · ？ · ？ · ？";
          ctx.fillText(wordsStr, cx, ry + 50);
        }
      } else if (type === "starlight_echo") {
        // 8-note Starlight Pentatonic Harp ring
        const cx = boxX + boxW / 2;
        const cy = boxY + 206;
        const rad = 118;
        const labels = ["天枢", "天璇", "天玑", "天权", "玉衡", "开阳", "摇光", "北极"];
        const colors = ["#f5d896", "#38bdf8", "#34d399", "#a78bfa", "#fb7185", "#fbbf24", "#60a5fa", "#c084fc"];
        ctx.beginPath();
        ctx.arc(cx, cy, rad, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(207, 169, 98, 0.36)";
        ctx.lineWidth = 2.5;
        ctx.stroke();
        for (let i = 0; i < 8; i += 1) {
          const ang = -Math.PI / 2 + (Math.PI * 2 * i) / 8;
          const nx = cx + Math.cos(ang) * rad;
          const ny = cy + Math.sin(ang) * rad;
          ctx.beginPath();
          ctx.arc(nx, ny, 24, 0, Math.PI * 2);
          ctx.fillStyle = colors[i];
          ctx.fill();
          ctx.fillStyle = "#091022";
          ctx.font = '800 15px "PingFang SC", sans-serif';
          ctx.fillText(labels[i], nx, ny + 1);
        }
        const seqLen = Array.isArray(game.sequence) ? game.sequence.length : 0;
        ctx.fillStyle = "#f5d896";
        ctx.font = '900 44px "JetBrains Mono", monospace';
        ctx.fillText(`${seqLen} 音`, cx, cy + 2);
        ctx.fillStyle = textMain;
        ctx.font = '700 20px "PingFang SC", sans-serif';
        ctx.fillText(`最高星穹乐章长度 · 得分 ${game.human_score ?? 0}`, cx, boxY + 392);
      } else if (type === "starlight_rhythm") {
        // Rhythm Grade Emblem + Accuracy / Combo / Judgment breakdown
        const cx = boxX + boxW / 2;
        const hr = game.human_result || {};
        const br = game.bot_result || null;
        const grade = hr.grade || "A";
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 22px "PingFang SC", sans-serif';
        ctx.fillText(`曲目：《${game.track?.title || "星穹圆舞曲"}》 · ${game.track?.bpm || 120} BPM`, cx, boxY + 58);
        ctx.beginPath();
        ctx.arc(cx, boxY + 178, 72, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(245, 185, 66, 0.16)";
        ctx.fill();
        ctx.strokeStyle = "#f5b942";
        ctx.lineWidth = 4;
        ctx.stroke();
        ctx.fillStyle = "#f5d896";
        ctx.font = '900 66px "JetBrains Mono", monospace';
        ctx.fillText(grade, cx, boxY + 184);
        ctx.fillStyle = textMain;
        ctx.font = '800 26px "JetBrains Mono", monospace';
        ctx.fillText(
          `${hr.score ?? 0} 分 · 准度 ${Math.round(Number(hr.accuracy ?? 0))}% · MAX ${hr.max_combo ?? 0} 连击`,
          cx,
          boxY + 298,
        );
        ctx.fillStyle = textMuted;
        ctx.font = '700 18px "PingFang SC", sans-serif';
        ctx.fillText(
          `P ${hr.perfect ?? 0}  ·  G ${hr.great ?? 0}  ·  OK ${hr.good ?? 0}  ·  M ${hr.miss ?? 0}`,
          cx,
          boxY + 344,
        );
        if (br) {
          ctx.fillStyle = "#f06a60";
          ctx.font = '700 19px "PingFang SC", sans-serif';
          ctx.fillText(`Bot 同谱成绩：${br.score ?? 0} 分 (${br.grade || "A"})`, cx, boxY + 390);
        }
      } else if (type === "spire_climb") {
        // 3-Act Spire Climb summary emblem
        const cx = boxX + boxW / 2;
        const floor = Number(game.floor ?? 1);
        const maxFloors = Number(game.max_floors ?? 12);
        const hp = game.player?.hp ?? game.hp ?? 0;
        const maxHp = game.player?.max_hp ?? game.max_hp ?? 60;
        const deckLen = Array.isArray(game.deck) ? game.deck.length : 0;
        const relicLen = Array.isArray(game.relics) ? game.relics.length : (Array.isArray(game.player?.relics) ? game.player.relics.length : 0);
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "PingFang SC", sans-serif';
        ctx.fillText(`星穹爬塔 · 攀登进度 ${floor} / ${maxFloors} 层`, cx, boxY + 66);
        host.roundedRectPath(ctx, boxX + 74, boxY + 112, boxW - 148, 34, 17);
        ctx.fillStyle = isLight ? "rgba(25,72,55,0.12)" : "rgba(255,255,255,0.10)";
        ctx.fill();
        const pct = Math.max(0.08, Math.min(1, floor / Math.max(1, maxFloors)));
        host.roundedRectPath(ctx, boxX + 74, boxY + 112, (boxW - 148) * pct, 34, 17);
        ctx.fillStyle = game.winner === "human" ? "#22c58b" : "#f59e0b";
        ctx.fill();
        const badges = [
          { k: "剩余生命", v: `${hp}/${maxHp}` },
          { k: "星穹牌组", v: `${deckLen} 张` },
          { k: "星海遗物", v: `${relicLen} 件` },
        ];
        badges.forEach((b, i) => {
          const bw = 186;
          const bx = cx + (i - 1) * (bw + 20) - bw / 2;
          const by = boxY + 194;
          host.roundedRectPath(ctx, bx, by, bw, 124, 14);
          ctx.fillStyle = isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.06)";
          ctx.fill();
          ctx.strokeStyle = "rgba(207, 169, 98, 0.35)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.fillStyle = textMuted;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText(b.k, bx + bw / 2, by + 38);
          ctx.fillStyle = "#f5d896";
          ctx.font = '900 32px "JetBrains Mono", monospace';
          ctx.fillText(b.v, bx + bw / 2, by + 84);
        });
        ctx.fillStyle = textMuted;
        ctx.font = '600 18px "PingFang SC", sans-serif';
        ctx.fillText(game.mode === "coop" ? "双星共攀模式 · 携手迎战三层首领" : "单人构筑爬塔 · 星穹远征记录", cx, boxY + 382);
      } else if (type === "starlight_court") {
        // Court case title + Judge verdict + top speaker leaderboard
        const cx = boxX + boxW / 2;
        const cTitle = game.case?.title || game.current_case?.title || game.case_title || "星穹荒诞奇案";
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 28px "Songti SC", "PingFang SC", serif';
        wrapCanvasText(ctx, `《${cTitle}》`, boxW - 88, 2).forEach((ln, i) => {
          ctx.fillText(ln, cx, boxY + 72 + i * 36);
        });
        const ranked = (Array.isArray(game.seats) ? game.seats.slice() : [])
          .sort((a, b) => Number(b.score || 0) - Number(a.score || 0));
        ranked.slice(0, 3).forEach((s, idx) => {
          const ry = boxY + 158 + idx * 62;
          const isWin = idx === 0;
          host.roundedRectPath(ctx, boxX + 58, ry, boxW - 116, 50, 10);
          ctx.fillStyle = isWin ? "rgba(245, 185, 66, 0.18)" : (isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.06)");
          ctx.fill();
          ctx.strokeStyle = isWin ? "#f5b942" : "rgba(207, 169, 98, 0.24)";
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.textAlign = "left";
          ctx.fillStyle = textMain;
          ctx.font = '700 20px "PingFang SC", sans-serif';
          ctx.fillText(`${isWin ? "⚖ " : `#${idx + 1} `}${String(s.name || "辩手").slice(0, 9)}`, boxX + 80, ry + 26);
          ctx.textAlign = "right";
          ctx.fillStyle = isWin ? "#f5d896" : textMuted;
          ctx.font = '800 20px "JetBrains Mono", monospace';
          ctx.fillText(`${s.score ?? 0} 分`, boxX + boxW - 80, ry + 26);
        });
        ctx.textAlign = "center";
        const verdictText = (typeof game.verdict === "string" ? game.verdict : game.verdict?.comment)
          || game.judge_verdict
          || game.verdict_comment;
        if (verdictText) {
          ctx.fillStyle = textMuted;
          ctx.font = '600 18px "PingFang SC", sans-serif';
          wrapCanvasText(ctx, `法官裁决：${verdictText}`, boxW - 96, 2).forEach((ln, i) => {
            ctx.fillText(ln, cx, boxY + 374 + i * 26);
          });
        }
      } else if (type === "mini_trpg") {
        // TRPG Scenario dossier + D20 emblem + Party HP strip
        const cx = boxX + boxW / 2;
        const sTitle = game.scenario?.title || game.scenario_title || "星穹微跑团冒险";
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 30px "Songti SC", "PingFang SC", serif';
        wrapCanvasText(ctx, sTitle, boxW - 88, 2).forEach((ln, i) => {
          ctx.fillText(ln, cx, boxY + 76 + i * 38);
        });
        ctx.fillStyle = textMain;
        ctx.font = '700 20px "PingFang SC", sans-serif';
        const progLabel = game.progress_goal
          ? `${game.progress ?? 0}/${game.progress_goal}`
          : `${game.progress ?? 0}%`;
        ctx.fillText(
          `第 ${game.round ?? 1} / ${game.max_rounds ?? 10} 回合 · 线索进度 ${progLabel}`,
          cx,
          boxY + 152,
        );
        const seats = Array.isArray(game.seats) ? game.seats : [];
        const chipW = Math.min(164, (boxW - 92) / Math.max(1, seats.length));
        seats.slice(0, 4).forEach((s, i) => {
          const sx = cx + (i - (Math.min(4, seats.length) - 1) / 2) * (chipW + 12) - chipW / 2;
          const sy = boxY + 198;
          host.roundedRectPath(ctx, sx, sy, chipW, 136, 12);
          ctx.fillStyle = (s.hp ?? 1) > 0 ? "rgba(34, 197, 139, 0.14)" : "rgba(239, 68, 68, 0.14)";
          ctx.fill();
          ctx.strokeStyle = (s.hp ?? 1) > 0 ? "#22c58b" : "#ef4444";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.fillStyle = textMain;
          ctx.font = '700 18px "PingFang SC", sans-serif';
          ctx.fillText(String(s.name || "冒险者").slice(0, 7), sx + chipW / 2, sy + 34);
          ctx.fillStyle = "#f5d896";
          ctx.font = '700 16px "PingFang SC", sans-serif';
          ctx.fillText(String(s.class_name || s.class_id || "旅者").slice(0, 6), sx + chipW / 2, sy + 68);
          ctx.fillStyle = (s.hp ?? 1) > 0 ? "#4ade80" : "#f06a60";
          ctx.font = '800 20px "JetBrains Mono", monospace';
          ctx.fillText(`HP ${s.hp ?? 0}/${s.max_hp ?? 20}`, sx + chipW / 2, sy + 106);
        });
        ctx.fillStyle = textMuted;
        ctx.font = '600 18px "PingFang SC", sans-serif';
        ctx.fillText("真实 D20 命运检定 · 星穹冒险卷宗", cx, boxY + 392);
      } else if (V15_MULTI_GAMES.includes(type)) {
        // Unified rich multi-seat leaderboard for Starlight Auction / Monopoly / Settlers / Auto Battler / Chase / Blokus / Carcassonne
        const cx = boxX + boxW / 2;
        const winSet = new Set(Array.isArray(game.winner_seat_ids) ? game.winner_seat_ids : []);
        const metricOf = (s) => {
          if (type === "starlight_auction") return { sort: Number(s.coins ?? 0), text: `${s.coins ?? 0} 星币` };
          if (type === "mini_monopoly") return { sort: Number(s.net_worth ?? s.coins ?? 0), text: `${s.net_worth ?? s.coins ?? 0} 资产` };
          if (type === "starlight_settlers") return { sort: Number(s.vp ?? s.points ?? 0), text: `${s.vp ?? s.points ?? 0} 胜利分` };
          if (type === "auto_battler") return { sort: Number(s.hp ?? 0), text: (s.hp ?? 0) > 0 ? `HP ${s.hp}` : "淘汰" };
          if (type === "starlight_chase") return { sort: winSet.has(s.seat_id) ? 1 : 0, text: s.role === "thief" ? "隐身星盗" : "星际侦探" };
          if (type === "blokus") return { sort: Number(s.score ?? s.placed_squares ?? 0), text: `${s.score ?? s.placed_squares ?? 0} 分` };
          if (type === "carcassonne") return { sort: Number(s.score ?? 0), text: `${s.score ?? 0} 分` };
          return { sort: Number(s.score ?? 0), text: `${s.score ?? 0} 分` };
        };
        ctx.fillStyle = "#f5d896";
        ctx.font = '800 24px "PingFang SC", sans-serif';
        ctx.fillText(`${resolveGameTitle(type)} · 终局战绩榜`, cx, boxY + 60);
        const ranked = (Array.isArray(game.seats) ? game.seats.slice() : [])
          .sort((a, b) => metricOf(b).sort - metricOf(a).sort);
        ranked.slice(0, 5).forEach((s, idx) => {
          const ry = boxY + 104 + idx * 62;
          const isWin = winSet.has(s.seat_id) || s.seat_id === game.winner || (winSet.size === 0 && idx === 0);
          host.roundedRectPath(ctx, boxX + 52, ry, boxW - 104, 50, 10);
          ctx.fillStyle = isWin ? "rgba(245, 185, 66, 0.18)" : (isLight ? "rgba(25,72,55,0.08)" : "rgba(255,255,255,0.06)");
          ctx.fill();
          ctx.strokeStyle = isWin ? "#f5b942" : "rgba(207, 169, 98, 0.24)";
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.textAlign = "left";
          ctx.fillStyle = textMain;
          ctx.font = '700 20px "PingFang SC", sans-serif';
          ctx.fillText(`${isWin ? "👑 " : `#${idx + 1} `}${String(s.name || "选手").slice(0, 9)}`, boxX + 74, ry + 26);
          ctx.textAlign = "right";
          ctx.fillStyle = isWin ? "#f5d896" : textMuted;
          ctx.font = '800 20px "JetBrains Mono", monospace';
          ctx.fillText(metricOf(s).text, boxX + boxW - 74, ry + 26);
        });
        ctx.textAlign = "center";
        if (game.status_text) {
          ctx.fillStyle = textMuted;
          ctx.font = '600 17px "PingFang SC", sans-serif';
          wrapCanvasText(ctx, game.status_text, boxW - 96, 1).forEach((ln) => {
            ctx.fillText(ln, cx, boxY + 428);
          });
        }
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
      const isV13Coop = V13_COOP_GAMES.includes(room.game_type);
      const isV13Multi = V13_MULTI_GAMES.includes(room.game_type);
      const isV13Duel = V13_DUEL_GAMES.includes(room.game_type);
      const isV15Coop = V15_COOP_GAMES.includes(room.game_type);
      const isV15Multi = V15_MULTI_GAMES.includes(room.game_type);
      const isV15Duel = V15_DUEL_GAMES.includes(room.game_type);
      const bName = host.botName ? host.botName() : (String(room?.bot_name || "").trim() || "Bot");
      const statsCols = isCoopV7
        ? [
          { k: "协作战绩", v: `${room.score?.human ?? 0} 胜 / ${room.score?.games ?? 1} 局` },
          { k: "搭档伴侣", v: bName.slice(0, 10) },
          { k: "协作玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isV13Coop
        ? [
          {
            k: room.game_type === "wavelength" ? "协作成绩" : "勘验进度",
            v: room.game_type === "wavelength"
              ? `${room.game?.total_coop_score ?? 0} / ${room.game?.target_score ?? 10} 分`
              : `${(room.game?.evidences || []).filter((e) => e.inspected).length} / ${(room.game?.evidences || []).length || 6} 证物`,
          },
          { k: "协作阵容", v: `${(room.game?.seats || []).length || 2} 人同行` },
          { k: "协作玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isV15Coop
        ? [
          { k: "冒险进度", v: `第 ${room.game?.round ?? 1} / ${room.game?.max_rounds ?? 10} 回合` },
          { k: "冒险小队", v: `${(room.game?.seats || []).length || 1} 人成团` },
          { k: "冒险玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isV15Multi
        ? [
          { k: "对局阵容", v: `${(room.game?.seats || []).length || 0} 人同台` },
          { k: "对局轮次", v: `第 ${room.game?.round || 1} 轮` },
          { k: "参赛玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isV15Duel
        ? [
          { k: "房间总比分", v: `${room.score?.human ?? 0} : ${room.score?.bot ?? 0}` },
          {
            k: room.game_type === "planet_merge"
              ? "本局得分"
              : room.game_type === "starlight_rhythm"
              ? "打歌评级"
              : room.game_type === "starlight_echo"
              ? "旋律长度"
              : room.game_type === "spire_climb"
              ? "攀登层数"
              : "解组进度",
            v: room.game_type === "planet_merge"
              ? `${room.game?.human_score ?? 0} 分`
              : room.game_type === "starlight_rhythm"
              ? `${room.game?.human_result?.grade || "A"} · ${room.game?.human_result?.score ?? 0}`
              : room.game_type === "starlight_echo"
              ? `${(room.game?.sequence || []).length} 音阶`
              : room.game_type === "spire_climb"
              ? `第 ${room.game?.floor ?? 1} / ${room.game?.max_floors ?? 12} 层`
              : `${(room.game?.solved_groups || []).length} / 4 组`,
          },
          { k: "挑战玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isV13Multi
        ? [
          { k: "牌桌阵容", v: `${(room.game?.seats || []).length || 0} 人同台` },
          {
            k: room.game_type === "doudizhu" ? "本局倍率" : room.game_type === "splendor" ? "目标声望" : "对局轮次",
            v: room.game_type === "doudizhu"
              ? `×${room.game?.multiplier ?? 1} 倍`
              : room.game_type === "splendor"
              ? `${room.game?.target_points ?? 15} 声望`
              : `第 ${room.game?.round || 1} 轮`,
          },
          { k: "参赛玩家", v: playerDisplay.slice(0, 10) },
        ]
        : isPartyV10
        ? [
          { k: "派对阵容", v: `${(room.game?.seats || []).length || 0} 人同乐` },
          { k: "对局轮次", v: `第 ${room.game?.hand_number || room.game?.round || 1} 轮` },
          { k: "派对成员", v: playerDisplay.slice(0, 10) },
        ]
        : isV13Duel
        ? [
          { k: "房间总比分", v: `${room.score?.human ?? 0} : ${room.score?.bot ?? 0}` },
          {
            k: room.game_type === "game_2048" ? "本局得分" : "本局记录",
            v: room.game_type === "game_2048"
              ? `${room.game?.human_score ?? 0} 分`
              : `${room.game?.move_count || room.score?.games || 1} 回合`,
          },
          { k: "对弈玩家", v: playerDisplay.slice(0, 10) },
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

    function resolveBadgeMeta(badge) {
      const id = String(badge?.id || "").toLowerCase();
      const hint = V13_BADGE_HINT_PATTERNS.find((item) => id.includes(item.key));
      const gameIcon = GAME_ICONS[badge?.game_type] || hint?.icon;
      return {
        name: badge?.name || hint?.fallbackName || "星穹勋章",
        desc: badge?.desc || "已永久收录至你的个人战绩墙",
        icon: safeLucideIcon(badge?.icon || gameIcon || "award"),
      };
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
      const meta = resolveBadgeMeta(badge);
      const banner = document.getElementById("achievementBanner");
      if (!banner) return;
      window.clearTimeout(badgeTimer);
      document.getElementById("achievementTitle").textContent = fresh.length > 1
        ? `${meta.name} 等 ${fresh.length} 枚徽章`
        : meta.name;
      document.getElementById("achievementDesc").textContent = meta.desc;
      host.setButtonIcon(document.getElementById("achievementEmblem"), meta.icon);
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
        const shieldEl = document.createElement("i");
        shieldEl.setAttribute("data-lucide", "shield-check");
        icon.appendChild(shieldEl);
        const strong = document.createElement("strong");
        strong.textContent = "绑定 QQ 身份后解锁个人战绩墙";
        const p = document.createElement("p");
        p.textContent = data?.message || "匿名观众的对局不会跨房间保存。在 QQ 中发送页面绑定令牌后，即可永久记录 62 款游戏的胜率、最高连胜并解锁 67 枚专属成就徽章！";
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
        { label: "成就解锁", value: `${p.unlocked_badge_count ?? 0} / ${p.total_badge_count ?? 67}`, cls: "gold" },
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

      // Per-Game Breakdown (all 62 games)
      const totalCatalog = Object.keys(p.per_game || {}).length || 62;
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
        name.textContent = g.label || GAME_LABELS[g.game_type] || g.game_type;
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

      // Achievements Wall (67 badges)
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
        const meta = resolveBadgeMeta(b);
        const card = document.createElement("article");
        const tier = b.tier || "bronze";
        card.className = `badge-card tier-${tier} ${b.unlocked ? "is-unlocked" : "is-locked"}`;
        const top = document.createElement("div");
        top.className = "badge-top";
        const ico = document.createElement("span");
        ico.className = "badge-icon-wrap";
        const iEl = document.createElement("i");
        iEl.setAttribute("data-lucide", meta.icon);
        ico.appendChild(iEl);
        const tag = document.createElement("span");
        tag.className = "badge-tier-tag";
        tag.textContent = b.unlocked ? (TIER_LABELS[tier] || tier) : "未解锁";
        top.append(ico, tag);
        const title = document.createElement("strong");
        title.textContent = meta.name;
        const desc = document.createElement("p");
        desc.textContent = meta.desc;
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
