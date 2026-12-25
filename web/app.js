(() => {
  "use strict";

  const match = window.location.pathname.match(/\/room\/([A-Za-z0-9_-]{24,80})\/?$/);
  const accessToken = match ? match[1] : "";
  const storageKey = `game-companion:${accessToken}:visitor`;
  const rememberIdentityKey = "game-companion:remember-identity";
  const themeStorageKey = "game-companion:theme";
  const soundStorageKey = "game-companion:sound";
  const perfStorageKey = "game-companion:perf";
  const mobileVisitorToken = new URLSearchParams(window.location.search).get("visitor_token") || "";

  const board = document.getElementById("board");
  const boardColumn = document.getElementById("boardColumn");
  const boardStage = document.querySelector(".board-stage");
  const soupStage = document.getElementById("soupStage");
  const diceStage = document.getElementById("diceStage");
  const blackjackStage = document.getElementById("blackjackStage");
  const drawStage = document.getElementById("drawStage");
  const liarsDiceStage = document.getElementById("liarsDiceStage");
  const battleshipStage = document.getElementById("battleshipStage");
  const mastermindStage = document.getElementById("mastermindStage");
  const twentyQStage = document.getElementById("twentyQStage");
  const fateRouletteStage = document.getElementById("fateRouletteStage");
  const ludoStage = document.getElementById("ludoStage");
  const liarsBarStage = document.getElementById("liarsBarStage");
  const oldMaidStage = document.getElementById("oldMaidStage");
  const customBoardStage = document.getElementById("customBoardStage");
  const truthOrDareStage = document.getElementById("truthOrDareStage");
  const hanabiStage = document.getElementById("hanabiStage");
  const bombDefusalStage = document.getElementById("bombDefusalStage");
  const bossRaidStage = document.getElementById("bossRaidStage");
  const coopMinesweeperStage = document.getElementById("coopMinesweeperStage");
  const codenamesDuetStage = document.getElementById("codenamesDuetStage");
  const theMindStage = document.getElementById("theMindStage");
  const laserChessStage = document.getElementById("laserChessStage");
  const azulStage = document.getElementById("azulStage");
  const chainReactionStage = document.getElementById("chainReactionStage");
  const tsuroStage = document.getElementById("tsuroStage");
  const peggleStage = document.getElementById("peggleStage");
  const werewolfStage = document.getElementById("werewolfStage");
  const avalonStage = document.getElementById("avalonStage");
  const undercoverStage = document.getElementById("undercoverStage");
  const unoStage = document.getElementById("unoStage");
  const drawRelayStage = document.getElementById("drawRelayStage");
  const texasHoldemStage = document.getElementById("texasHoldemStage");
  const v13Stage = document.getElementById("v13Stage");
  const v15Stage = document.getElementById("v15Stage");
  const v20Stage = document.getElementById("v20Stage");
  const drawCanvas = document.getElementById("drawCanvas");
  const drawContext = drawCanvas.getContext("2d");
  const fxCanvas = document.getElementById("fxCanvas");
  const fxContext = fxCanvas ? fxCanvas.getContext("2d") : null;
  const chatInput = document.getElementById("chatInput");
  const context = board.getContext("2d");
  const toast = document.getElementById("toast");

  const V7_COOP_GAMES = [
    "hanabi",
    "bomb_defusal",
    "boss_raid",
    "coop_minesweeper",
    "codenames_duet",
    "the_mind",
  ];
  const V9_GAMES = [
    "laser_chess",
    "azul",
    "chain_reaction",
    "tsuro",
    "peggle",
  ];
  const V10_GAMES = [
    "werewolf",
    "avalon",
    "undercover",
    "uno",
    "draw_relay",
    "texas_holdem",
  ];
  const V13_GAMES_A = [
    "chess",
    "go",
    "hive",
    "game_2048",
    "doudizhu",
    "mahjong",
  ];
  const V13_GAMES_B = [
    "splendor",
    "love_letter",
    "da_vinci_code",
    "exploding_kittens",
    "wavelength",
    "micro_mystery",
  ];
  const V13_DUEL_GAMES = [
    "chess",
    "go",
    "hive",
    "game_2048",
  ];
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
  const V13_GAMES = [...V13_GAMES_A, ...V13_GAMES_B];
  const V15_A_GAMES = [
    "starlight_auction",
    "mini_monopoly",
    "starlight_settlers",
    "auto_battler",
    "starlight_chase",
  ];
  const V15_B_GAMES = [
    "blokus",
    "carcassonne",
    "starlight_court",
    "mini_trpg",
  ];
  const V15_C_GAMES = [
    "planet_merge",
    "word_connections",
    "starlight_echo",
    "starlight_rhythm",
    "spire_climb",
  ];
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
  const V15_GAMES = [...V15_A_GAMES, ...V15_B_GAMES, ...V15_C_GAMES];

  const V20_BOARD1_GAMES = [
    "jungle_chess",
    "dark_xiangqi",
    "luzhanqi",
  ];
  const V20_BOARD2_GAMES = [
    "chinese_checkers",
    "quoridor",
    "mancala",
    "dots_boxes",
  ];
  const V20_DUEL1_GAMES = [
    "rummikub",
    "jaipur",
    "lost_cities",
  ];
  const V20_DUEL2_GAMES = [
    "hanamikoji",
    "yahtzee",
    "starlight_duel",
  ];
  const V20_CARD1_GAMES = [
    "paodekuai",
    "hearts",
    "sevens",
  ];
  const V20_CARD2_GAMES = [
    "six_nimmt",
    "coup",
    "skull",
    "diamant",
  ];
  const V20_ARCADE1_GAMES = [
    "tetris_vs",
    "air_hockey",
    "bubble_bobble",
  ];
  const V20_ARCADE2_GAMES = [
    "match3_duel",
    "neon_snake",
    "starlight_zuma",
    "memory_duel",
  ];
  const V20_PUZZLE_GAMES = [
    "handle_idiom",
    "nonogram",
    "mirror_escape",
  ];
  const V20_PARTY_GAMES = [
    "fake_artist",
    "starlight_dixit",
  ];
  const V20_DUEL_GAMES = [
    "jungle_chess",
    "dark_xiangqi",
    "luzhanqi",
    "quoridor",
    "mancala",
    "dots_boxes",
    "jaipur",
    "lost_cities",
    "hanamikoji",
    "yahtzee",
    "starlight_duel",
    "tetris_vs",
    "air_hockey",
    "bubble_bobble",
    "match3_duel",
    "neon_snake",
    "starlight_zuma",
    "memory_duel",
    "handle_idiom",
    "nonogram",
  ];
  const V20_MULTI_GAMES = [
    "chinese_checkers",
    "rummikub",
    "paodekuai",
    "hearts",
    "sevens",
    "six_nimmt",
    "coup",
    "skull",
    "diamant",
    "mirror_escape",
    "fake_artist",
    "starlight_dixit",
  ];
  const V20_ALL_GAMES = [
    ...V20_BOARD1_GAMES,
    ...V20_BOARD2_GAMES,
    ...V20_DUEL1_GAMES,
    ...V20_DUEL2_GAMES,
    ...V20_CARD1_GAMES,
    ...V20_CARD2_GAMES,
    ...V20_ARCADE1_GAMES,
    ...V20_ARCADE2_GAMES,
    ...V20_PUZZLE_GAMES,
    ...V20_PARTY_GAMES,
  ];
  const V20_GAMES = V20_ALL_GAMES;

  const V20_GAME_META = {
    jungle_chess: {
      name: "斗兽棋",
      tagline: "九乘七兽盘 · 狮虎跃河",
      kind: "duel",
      category: "board",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "swords",
      glyph: "🦁",
      startLabel: "开启斗兽棋局",
    },
    dark_xiangqi: {
      name: "象棋翻翻棋",
      tagline: "暗棋半盘 · 翻子隔山炮",
      kind: "duel",
      category: "board",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "eye-off",
      glyph: "將",
      startLabel: "翻开象棋暗盘",
    },
    luzhanqi: {
      name: "军棋",
      tagline: "铁道行营 · 暗棋夺旗",
      kind: "duel",
      category: "board",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "shield",
      glyph: "⚑",
      startLabel: "部署军棋阵线",
    },
    chinese_checkers: {
      name: "中国跳棋",
      tagline: "六角星盘 · 连环搭桥飞跳",
      kind: "multi",
      category: "board",
      minPlayers: 2,
      maxPlayers: 6,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "star",
      glyph: "✡",
      startLabel: "入座开启跳棋",
    },
    quoridor: {
      name: "步步为营",
      tagline: "九乘九迷宫 · 筑墙围堵",
      kind: "duel",
      category: "board",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "blocks",
      glyph: "▥",
      startLabel: "开启迷宫筑墙",
    },
    mancala: {
      name: "播棋",
      tagline: "星坑播种 · 尾子连动截胡",
      kind: "duel",
      category: "board",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "circle-dot",
      glyph: "◉",
      startLabel: "开启星石播种",
    },
    dots_boxes: {
      name: "点格棋",
      tagline: "星点连线 · 连锁封格",
      kind: "duel",
      category: "board",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "grid-3x3",
      glyph: "⊞",
      startLabel: "开始连点成格",
    },
    rummikub: {
      name: "拉密",
      tagline: "数字砖阵 · 破冰拆牌重组",
      kind: "multi",
      category: "duel_tabletop",
      minPlayers: 2,
      maxPlayers: 4,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "layout-grid",
      glyph: "▣",
      startLabel: "入座开局拉密",
    },
    jaipur: {
      name: "斋浦尔",
      tagline: "星市商贸 · 骆驼连售红利",
      kind: "duel",
      category: "duel_tabletop",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "gem",
      glyph: "💎",
      startLabel: "开启星市商战",
    },
    lost_cities: {
      name: "失落的城市",
      tagline: "五大遗迹 · 升序投资探险",
      kind: "duel",
      category: "duel_tabletop",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "compass",
      glyph: "🧭",
      startLabel: "启程遗迹探险",
    },
    hanamikoji: {
      name: "花见小路",
      tagline: "星灵花魁 · 四令分堆暗战",
      kind: "duel",
      category: "duel_tabletop",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "sparkles",
      glyph: "❀",
      startLabel: "步入花见小路",
    },
    yahtzee: {
      name: "快艇骰子",
      tagline: "五骰三掷 · 上区红利快艇",
      kind: "duel",
      category: "duel_tabletop",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "dices",
      glyph: "⚄",
      startLabel: "摇响快艇五骰",
    },
    starlight_duel: {
      name: "星穹双城对决",
      tagline: "三纪金字塔 · 军科奇观三路",
      kind: "duel",
      category: "duel_tabletop",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "landmark",
      glyph: "▲",
      startLabel: "开启双城对决",
    },
    paodekuai: {
      name: "跑得快",
      tagline: "三人疾风 · 有大必管报单",
      kind: "multi",
      category: "card_party",
      minPlayers: 3,
      maxPlayers: 3,
      defaultPlayers: 3,
      supportsSolo: false,
      supportsCoop: false,
      icon: "zap",
      glyph: "♠",
      startLabel: "发牌开启跑得快",
    },
    hearts: {
      name: "红心大战",
      tagline: "四人传牌 · 避分红心黑桃Q",
      kind: "multi",
      category: "card_party",
      minPlayers: 4,
      maxPlayers: 4,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "flame",
      glyph: "♥",
      startLabel: "发牌开启红心大战",
    },
    sevens: {
      name: "憋七",
      tagline: "黑桃七起手 · 双向接龙卡位",
      kind: "multi",
      category: "card_party",
      minPlayers: 3,
      maxPlayers: 4,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "spade",
      glyph: "7",
      startLabel: "发牌开启憋七",
    },
    six_nimmt: {
      name: "谁是牛头王",
      tagline: "同步暗出 · 第六张爆雷吞牛",
      kind: "multi",
      category: "card_party",
      minPlayers: 2,
      maxPlayers: 8,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "flame",
      glyph: "🐮",
      startLabel: "发牌开启牛头王",
    },
    coup: {
      name: "政变",
      tagline: "宫廷吹牛 · 质疑反制掌权",
      kind: "multi",
      category: "card_party",
      minPlayers: 2,
      maxPlayers: 6,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "crown",
      glyph: "♛",
      startLabel: "开启宫廷政变",
    },
    skull: {
      name: "骷髅玫瑰",
      tagline: "三玫一骷 · 叫价盲翻赌胆",
      kind: "multi",
      category: "card_party",
      minPlayers: 2,
      maxPlayers: 6,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "ghost",
      glyph: "🌹",
      startLabel: "开启骷髅玫瑰",
    },
    diamant: {
      name: "星窟探险",
      tagline: "五轮探宝 · 独返圣物避双险",
      kind: "multi",
      category: "card_party",
      minPlayers: 2,
      maxPlayers: 6,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "gem",
      glyph: "⛏",
      startLabel: "踏入星窟探险",
    },
    tetris_vs: {
      name: "星穹俄罗斯方块对战",
      tagline: "双屏七包 · 消行垃圾对轰",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: true,
      supportsCoop: false,
      icon: "blocks",
      glyph: "▤",
      startLabel: "启动方块对战",
    },
    air_hockey: {
      name: "霓虹空气曲棍球",
      tagline: "物理冰台 · 七球极速折射",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "disc-3",
      glyph: "◎",
      startLabel: "开球霓虹冰台",
    },
    bubble_bobble: {
      name: "星晶泡泡龙对决",
      tagline: "六角折射 · 悬空雪崩连爆",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: true,
      supportsCoop: false,
      icon: "sparkles",
      glyph: "🫧",
      startLabel: "启动晶泡发射",
    },
    match3_duel: {
      name: "星穹三消对战",
      tagline: "八乘八晶盘 · 四连技能攻防",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "gem",
      glyph: "✦",
      startLabel: "开启三消对战",
    },
    neon_snake: {
      name: "光轮贪吃蛇",
      tagline: "霓虹光轨 · 五局三胜围堵",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "zap",
      glyph: "〰",
      startLabel: "启动光轮竞速",
    },
    starlight_zuma: {
      name: "星轨祖玛",
      tagline: "螺旋星链 · 磁吸回退连消",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: true,
      supportsCoop: false,
      icon: "orbit",
      glyph: "🌀",
      startLabel: "启动星轨祖玛",
    },
    memory_duel: {
      name: "技能记忆翻牌",
      tagline: "十八星象 · 连击与星视技能",
      kind: "duel",
      category: "arcade",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: false,
      icon: "brain",
      glyph: "🎴",
      startLabel: "开启记忆翻牌",
    },
    handle_idiom: {
      name: "汉兜成语",
      tagline: "字形声韵调 · 四维成语破译",
      kind: "duel",
      category: "puzzle_party",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: true,
      supportsCoop: false,
      icon: "book-open",
      glyph: "汉",
      startLabel: "开启汉兜猜词",
    },
    nonogram: {
      name: "星图数织",
      tagline: "行列线索 · 逻辑像素星画",
      kind: "duel",
      category: "puzzle_party",
      minPlayers: 1,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: true,
      supportsCoop: true,
      icon: "grid-2x2",
      glyph: "▦",
      startLabel: "点亮星图数织",
    },
    mirror_escape: {
      name: "星穹镜像密室",
      tagline: "非对称协作 · 领航操作三关",
      kind: "multi",
      category: "puzzle_party",
      minPlayers: 2,
      maxPlayers: 2,
      defaultPlayers: 2,
      supportsSolo: false,
      supportsCoop: true,
      icon: "key-round",
      glyph: "🔑",
      startLabel: "潜入镜像密室",
    },
    fake_artist: {
      name: "伪装画家",
      tagline: "一笔共画 · 揪出潜伏画师",
      kind: "multi",
      category: "puzzle_party",
      minPlayers: 3,
      maxPlayers: 6,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "paintbrush",
      glyph: "🎨",
      startLabel: "执笔开启伪装画家",
    },
    starlight_dixit: {
      name: "星穹画语",
      tagline: "意境星牌 · 诗意线索共鸣",
      kind: "multi",
      category: "puzzle_party",
      minPlayers: 3,
      maxPlayers: 6,
      defaultPlayers: 4,
      supportsSolo: false,
      supportsCoop: false,
      icon: "moon",
      glyph: "🌙",
      startLabel: "发牌开启星穹画语",
    },
  };

  const V20_BUNDLES = [
    { key: "v20_board1", globalName: "GameCompanionV20_BOARD1", games: V20_BOARD1_GAMES, instance: null },
    { key: "v20_board2", globalName: "GameCompanionV20_BOARD2", games: V20_BOARD2_GAMES, instance: null },
    { key: "v20_duel1", globalName: "GameCompanionV20_DUEL1", games: V20_DUEL1_GAMES, instance: null },
    { key: "v20_duel2", globalName: "GameCompanionV20_DUEL2", games: V20_DUEL2_GAMES, instance: null },
    { key: "v20_card1", globalName: "GameCompanionV20_CARD1", games: V20_CARD1_GAMES, instance: null },
    { key: "v20_card2", globalName: "GameCompanionV20_CARD2", games: V20_CARD2_GAMES, instance: null },
    { key: "v20_arcade1", globalName: "GameCompanionV20_ARCADE1", games: V20_ARCADE1_GAMES, instance: null },
    { key: "v20_arcade2", globalName: "GameCompanionV20_ARCADE2", games: V20_ARCADE2_GAMES, instance: null },
    { key: "v20_puzzle", globalName: "GameCompanionV20_PUZZLE", games: V20_PUZZLE_GAMES, instance: null },
    { key: "v20_party", globalName: "GameCompanionV20_PARTY", games: V20_PARTY_GAMES, instance: null },
  ];

  let v4Games = null;
  let v5Games = null;
  let v7Games = null;
  let v9Games = null;
  let v10Games = null;
  let v13GamesA = null;
  let v13GamesB = null;
  let v15GamesA = null;
  let v15GamesB = null;
  let v15GamesC = null;
  let guestBots = null;
  let v4Features = null;

  let visitorToken = accessToken
    ? window.localStorage.getItem(storageKey) || mobileVisitorToken
    : "";
  let room = null;
  let selectedSide = "human_black";
  let selectedPiece = null;
  let pollTimer = 0;
  let toastTimer = 0;
  let busy = false;
  let chatBusy = false;
  let chatMentionActive = false;
  let chatModeBusy = false;
  let soupBusy = false;
  let soupBusyLabel = "";
  let soupGiveUpArmed = false;
  let soupGiveUpTimer = 0;
  let soupFeedbackState = null;
  let soupRoundKey = "";
  let pendingMove = null;
  let pendingGomokuMoves = [];
  let gomokuDrag = null;
  let gomokuDragCommitTimer = 0;
  let gomokuDropAnimations = [];
  let lastTurnSignature = "";
  let boardLongPressTimer = 0;
  let suppressNextBoardClick = false;
  let xiangqiDragStart = null;
  let activeRoomView = "game";
  let lastSeenMessageId = 0;
  let lastRenderedMessageId = 0;
  let lastBoardSignature = "";
  let lastSoupEntrySignature = "";
  let lastBlackjackEventSignature = "";
  let renderedDiceSequence = 0;
  let diceRollParity = 0;
  let diceHopParity = 0;
  let diceAnimTimer = 0;
  let dicePlaybackQueue = [];
  let dicePlaybackActive = false;
  let dicePlaybackStep = null;
  let dicePlaybackTimer = 0;
  let diceEnqueuedSeq = 0;
  let diceLastRolledValue = 0;
  let lastOptimisticXiangqiMoveKey = "";
  let drawStrokes = [];
  let activeDrawStroke = null;
  let drawSyncBusy = false;
  let drawSyncPromise = null;
  let drawDirty = false;
  let drawRevision = -1;
  let drawEraserActive = false;
  let drawLastColor = "#1c2320";

  // Server clock alignment for smooth countdowns between polls
  let serverClockOffsetMs = 0;

  // Live connection health & rolling RTT latency telemetry
  const LATENCY_WINDOW = 5;
  let latencySamples = [];
  let lastRttMs = null;
  let consecutiveFailures = 0;
  let healthProbeBusy = false;

  // Render diff keys to eliminate 1s polling flicker and preserve text selection
  let lastPeopleKey = "";
  let lastMessagesKey = "";
  let lastSoupHistoryKey = "";
  let lastSoupSeatsKey = "";
  let lastSoupFactsKey = "";
  let lastDiceHistoryKey = "";
  let lastBlackjackDealerKey = "";
  let lastBlackjackHandsKey = "";
  let lastBlackjackHistoryKey = "";
  let lastDrawHistoryKey = "";
  let lastSeatActionMarkup = "";
  let lastBrandIconName = "";
  const seenIncomingSwapIds = new Set();

  // Interactive hover & animation states for the 4 canvas games
  let boardHover = null;
  let prevBoardSnapshot = null;
  let prevLastMoveKey = "";
  let prevWinnerKey = "";
  let animFrameId = 0;
  let animNow = 0;
  let gomokuRipple = null;
  let xiangqiSlide = null;
  let xiangqiCaptureFx = null;
  let tttMarkAnim = null;
  let othelloFlipAnims = [];
  let winBeamAnim = null;
  const textureCache = new Map();

  // Celebration particles, milestone banner, Xiangqi seal & transition timers
  let fxParticles = [];
  let fxAnimFrameId = 0;
  let milestoneTimer = 0;
  let milestoneLeaveTimer = 0;
  let lastOutcomeKey = "";
  let xiangqiSealTimer = 0;
  let xiangqiSealFadeTimer = 0;
  let lastXiangqiSealKey = "";
  let themeTransitionTimer = 0;

  // Preferences
  let currentTheme = window.localStorage.getItem(themeStorageKey) === "light" ? "light" : "dark";
  let soundEnabled = window.localStorage.getItem(soundStorageKey) !== "0";
  let explicitPerfChoice = window.localStorage.getItem(perfStorageKey);
  if (explicitPerfChoice !== "lite" && explicitPerfChoice !== "full") explicitPerfChoice = null;
  let currentPerf = explicitPerfChoice || (isReducedMotion() ? "lite" : "full");

  function isReducedMotion() {
    return Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
  }

  function isLiteEffects() {
    return currentPerf === "lite" || isReducedMotion();
  }

  function icons() {
    if (window.lucide?.createIcons) window.lucide.createIcons();
  }

  function setButtonIcon(container, iconName, iconId = "") {
    if (!container) return;
    const node = document.createElement("i");
    if (iconId) node.id = iconId;
    node.setAttribute("data-lucide", iconName);
    container.replaceChildren(node);
    icons();
  }

  /* ========================================================================
     Tactile Web Audio Synthesizer (zero external files, headless safe)
     ======================================================================== */
  const SoundFX = (() => {
    let audioCtx = null;

    function ctx() {
      if (!soundEnabled) return null;
      try {
        const AudioCtor = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtor) return null;
        if (!audioCtx) audioCtx = new AudioCtor();
        if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
        return audioCtx;
      } catch (_error) {
        return null;
      }
    }

    function tone(freq, duration, type = "sine", gainPeak = 0.06, endFreq = null, delay = 0) {
      const ac = ctx();
      if (!ac) return;
      try {
        const now = ac.currentTime + delay;
        const osc = ac.createOscillator();
        const gain = ac.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, now);
        if (endFreq) osc.frequency.exponentialRampToValueAtTime(endFreq, now + duration);
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.exponentialRampToValueAtTime(gainPeak, now + 0.012);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
        osc.connect(gain);
        gain.connect(ac.destination);
        osc.start(now);
        osc.stop(now + duration + 0.02);
      } catch (_error) {
        // Ignore audio errors in restricted environments
      }
    }

    return {
      wood() {
        tone(280, 0.07, "triangle", 0.08, 120, 0);
        tone(820, 0.03, "sine", 0.03, 420, 0.004);
      },
      click() {
        tone(640, 0.04, "sine", 0.035, 760, 0);
      },
      place() {
        tone(300, 0.065, "triangle", 0.075, 140, 0);
        tone(760, 0.025, "sine", 0.025, 440, 0.004);
      },
      flip() {
        tone(420, 0.06, "sine", 0.05, 640, 0);
        tone(560, 0.06, "triangle", 0.04, 340, 0.04);
      },
      chime() {
        tone(520, 0.11, "sine", 0.055, 680, 0);
      },
      dice() {
        tone(240, 0.04, "triangle", 0.06, 150, 0);
        tone(310, 0.04, "triangle", 0.05, 190, 0.055);
        tone(210, 0.05, "triangle", 0.06, 130, 0.11);
      },
      card() {
        tone(580, 0.05, "triangle", 0.045, 220, 0);
      },
      win() {
        tone(523.25, 0.16, "sine", 0.055, null, 0);
        tone(659.25, 0.18, "sine", 0.055, null, 0.09);
        tone(783.99, 0.28, "sine", 0.06, null, 0.18);
      },
      bust() {
        tone(220, 0.14, "sawtooth", 0.035, 110, 0);
        tone(150, 0.18, "triangle", 0.045, 92, 0.09);
      },
      capture() {
        tone(190, 0.11, "triangle", 0.095, 78, 0);
        tone(660, 0.06, "sine", 0.04, 380, 0.015);
      },
      check() {
        tone(392, 0.18, "triangle", 0.07, 370, 0);
        tone(587.33, 0.26, "sine", 0.055, 554.37, 0.06);
      },
      tone,
      chimeStep(step = 0, variant = "crystal") {
        // Pentatonic ascending frequencies (C5..A6) for laser bounces, chain cascades & Peggle harp combos
        const scale = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0];
        const idx = Math.max(0, Math.min(scale.length - 1, Math.floor(Number(step) || 0)));
        const base = scale[idx];
        if (variant === "orb") {
          tone(base * 0.65, 0.09, "triangle", 0.055, base * 0.92, 0);
          tone(base, 0.08, "sine", 0.032, null, 0.015);
        } else if (variant === "harp") {
          tone(base, 0.15, "sine", 0.055, null, 0);
          tone(base * 1.5, 0.10, "triangle", 0.024, null, 0.018);
        } else {
          tone(base, 0.09, "sine", 0.048, base * 1.04, 0);
          tone(base * 2, 0.06, "triangle", 0.018, null, 0.01);
        }
      },
    };
  })();

  /* ========================================================================
     Theme, Lite Performance Mode, Sound & Stage Transitions
     ======================================================================== */
  function applyTheme(theme, animate = false) {
    currentTheme = theme === "light" ? "light" : "dark";
    if (animate && !isLiteEffects()) {
      window.clearTimeout(themeTransitionTimer);
      document.documentElement.classList.add("is-theme-transitioning");
      themeTransitionTimer = window.setTimeout(() => {
        document.documentElement.classList.remove("is-theme-transitioning");
      }, 360);
    }
    if (currentTheme === "light") {
      document.documentElement.dataset.theme = "light";
    } else {
      delete document.documentElement.dataset.theme;
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", currentTheme === "light" ? "#f1eadb" : "#050916");
    const btn = document.getElementById("themeToggle");
    if (btn) {
      btn.setAttribute("aria-pressed", currentTheme === "light" ? "true" : "false");
      btn.setAttribute("title", currentTheme === "light" ? "切换到星穹深靛暗色" : "切换到古星图手卷浅色");
      setButtonIcon(btn, currentTheme === "light" ? "moon" : "sun", "themeToggleIcon");
    }
    window.localStorage.setItem(themeStorageKey, currentTheme);
    window.StarlightSky?.setTheme(currentTheme);
    if (room) {
      drawBoard();
      if (room.game_type === "ludo") v5Games?.drawLudoCanvas?.();
      if (V9_GAMES.includes(room.game_type)) v9Games?.redrawActiveCanvas?.();
      if (V10_GAMES.includes(room.game_type)) v10Games?.redrawActiveCanvas?.();
      if (V13_GAMES_A.includes(room.game_type)) v13GamesA?.redrawActiveCanvas?.();
      if (V13_GAMES_B.includes(room.game_type)) v13GamesB?.redrawActiveCanvas?.();
      if (V15_A_GAMES.includes(room.game_type)) v15GamesA?.redrawActiveCanvas?.();
      if (V15_B_GAMES.includes(room.game_type)) v15GamesB?.redrawActiveCanvas?.();
      if (V15_C_GAMES.includes(room.game_type)) v15GamesC?.redrawActiveCanvas?.();
      redrawActiveV20Canvas();
    }
  }

  function applyPerfMode(mode, persist = false) {
    currentPerf = mode === "lite" ? "lite" : "full";
    if (currentPerf === "lite") {
      document.documentElement.dataset.perf = "lite";
    } else {
      delete document.documentElement.dataset.perf;
    }
    if (persist) {
      explicitPerfChoice = currentPerf;
      window.localStorage.setItem(perfStorageKey, currentPerf);
    }
    const btn = document.getElementById("perfToggle");
    if (btn) {
      const lite = currentPerf === "lite";
      const label = lite ? "切换华丽模式（开启完整动效）" : "切换精简模式（关闭光效与重动画）";
      btn.setAttribute("aria-pressed", lite ? "true" : "false");
      btn.setAttribute("title", label);
      btn.setAttribute("aria-label", label);
      setButtonIcon(btn, lite ? "zap" : "sparkles", "perfToggleIcon");
    }
    if (currentPerf === "lite") {
      stopAllEffects();
      window.StarlightSky?.setLite(true);
      if (room) {
        drawBoard();
        if (V9_GAMES.includes(room.game_type)) v9Games?.redrawActiveCanvas?.();
        if (V10_GAMES.includes(room.game_type)) v10Games?.redrawActiveCanvas?.();
        if (V13_GAMES_A.includes(room.game_type)) v13GamesA?.redrawActiveCanvas?.();
        if (V13_GAMES_B.includes(room.game_type)) v13GamesB?.redrawActiveCanvas?.();
        if (V15_A_GAMES.includes(room.game_type)) v15GamesA?.redrawActiveCanvas?.();
        if (V15_B_GAMES.includes(room.game_type)) v15GamesB?.redrawActiveCanvas?.();
        if (V15_C_GAMES.includes(room.game_type)) v15GamesC?.redrawActiveCanvas?.();
        redrawActiveV20Canvas();
      }
    } else {
      window.StarlightSky?.setLite(false);
      if (room && V9_GAMES.includes(room.game_type)) {
        v9Games?.redrawActiveCanvas?.();
      } else if (room && V10_GAMES.includes(room.game_type)) {
        v10Games?.redrawActiveCanvas?.();
      } else if (room && V13_GAMES_A.includes(room.game_type)) {
        v13GamesA?.redrawActiveCanvas?.();
      } else if (room && V13_GAMES_B.includes(room.game_type)) {
        v13GamesB?.redrawActiveCanvas?.();
      } else if (room && V15_A_GAMES.includes(room.game_type)) {
        v15GamesA?.redrawActiveCanvas?.();
      } else if (room && V15_B_GAMES.includes(room.game_type)) {
        v15GamesB?.redrawActiveCanvas?.();
      } else if (room && V15_C_GAMES.includes(room.game_type)) {
        v15GamesC?.redrawActiveCanvas?.();
      } else if (room && V20_ALL_GAMES.includes(room.game_type)) {
        redrawActiveV20Canvas();
      }
    }
  }

  function stopAllEffects() {
    if (animFrameId) {
      window.cancelAnimationFrame(animFrameId);
      animFrameId = 0;
    }
    if (fxAnimFrameId) {
      window.cancelAnimationFrame(fxAnimFrameId);
      fxAnimFrameId = 0;
    }
    fxParticles = [];
    if (fxContext && fxCanvas) fxContext.clearRect(0, 0, fxCanvas.width, fxCanvas.height);
    gomokuRipple = null;
    gomokuDropAnimations = [];
    xiangqiSlide = null;
    xiangqiCaptureFx = null;
    tttMarkAnim = null;
    othelloFlipAnims = [];
    winBeamAnim = null;
    v4Games?.stopDropAnim?.();
    v9Games?.stopAllEffects?.();
    v10Games?.stopAllEffects?.();
    v13GamesA?.stopAllEffects?.();
    v13GamesB?.stopAllEffects?.();
    v15GamesA?.stopAllEffects?.();
    v15GamesB?.stopAllEffects?.();
    v15GamesC?.stopAllEffects?.();
    stopAllV20Effects();
  }

  function redrawActiveV20Canvas() {
    const gType = room?.game_type;
    if (!gType || !V20_ALL_GAMES.includes(gType)) return;
    for (const entry of V20_BUNDLES) {
      if (entry.games.includes(gType)) {
        entry.instance?.redrawActiveCanvas?.();
        break;
      }
    }
  }

  function stopAllV20Effects() {
    for (const entry of V20_BUNDLES) {
      entry.instance?.stopAllEffects?.();
    }
  }

  function resetAllV20LocalState() {
    for (const entry of V20_BUNDLES) {
      if (typeof entry.instance?.resetLocalState === "function") {
        entry.instance.resetLocalState();
      } else {
        entry.instance?.resetTransient?.();
      }
    }
  }

  function getV20StartPayload(gameType) {
    if (!gameType || !V20_ALL_GAMES.includes(gameType)) return {};
    for (const entry of V20_BUNDLES) {
      if (entry.games.includes(gameType)) {
        return entry.instance?.getStartPayload?.(gameType) || {};
      }
    }
    return {};
  }

  function renderV20Stage() {
    const gType = room?.game_type;
    const active = Boolean(gType && V20_ALL_GAMES.includes(gType));
    if (v20Stage) v20Stage.hidden = !active;
    let activeEntry = null;
    for (const entry of V20_BUNDLES) {
      if (active && entry.games.includes(gType)) {
        activeEntry = entry;
      } else {
        entry.instance?.render?.(room);
      }
    }
    if (activeEntry) {
      activeEntry.instance?.render?.(room);
    }
  }

  function getMySeatId(currentRoom = room) {
    const r = currentRoom || room;
    if (!r) return "";
    const g = r.game;
    if (g) {
      if (typeof g.viewer_id === "string" && g.viewer_id) return g.viewer_id;
      if (typeof g.viewer_seat_id === "string" && g.viewer_seat_id) return g.viewer_seat_id;
      if (typeof g.my_seat_id === "string" && g.my_seat_id) return g.my_seat_id;
      if (typeof g.my_id === "string" && g.my_id) return g.my_id;
      const list = Array.isArray(g.seats)
        ? g.seats
        : (Array.isArray(g.players) ? g.players : null);
      if (list) {
        const me = list.find((item) => item && (
          item.is_me
          || item.is_self
          || (r.visitor_number && Number(item.visitor_number) === Number(r.visitor_number))
        ));
        if (me) return String(me.seat_id || me.id || "");
      }
    }
    if (r.is_player) {
      if (V20_DUEL_GAMES.includes(r.game_type)) return "human";
      if (r.visitor_number) return `p${r.visitor_number}`;
    }
    return "";
  }

  function playSfx(name, ...args) {
    if (!name) {
      SoundFX.click?.();
      return;
    }
    const key = String(name).trim().toLowerCase();
    if (typeof SoundFX[key] === "function") {
      SoundFX[key](...args);
      return;
    }
    const aliases = {
      move: "wood",
      step: "wood",
      drop: "place",
      tile: "place",
      gem: "chime",
      pop: "chime",
      clear: "chimeStep",
      combo: "chimeStep",
      goal: "win",
      victory: "win",
      lose: "bust",
      defeat: "bust",
      fail: "bust",
      error: "bust",
      hit: "capture",
      bomb: "capture",
      alert: "check",
      roll: "dice",
      deal: "card",
      draw: "card",
      tap: "click",
    };
    const mapped = aliases[key];
    if (mapped && typeof SoundFX[mapped] === "function") {
      SoundFX[mapped](...args);
    } else {
      SoundFX.click?.();
    }
  }

  function pulse(element, className, duration = 520) {
    if (!element || isLiteEffects()) return;
    window.clearTimeout(Number(element.dataset.pulseTimer || 0));
    element.classList.remove(className);
    void element.offsetWidth;
    element.classList.add(className);
    const timer = window.setTimeout(() => element.classList.remove(className), duration);
    element.dataset.pulseTimer = String(timer);
  }

  function triggerStageEnter(element) {
    if (!element || isLiteEffects()) return;
    element.classList.remove("stage-enter");
    void element.offsetWidth;
    element.classList.add("stage-enter");
    window.setTimeout(() => element.classList.remove("stage-enter"), 340);
  }

  /* ========================================================================
     Victory / Milestone Canvas Stardust Celebration & Floating Banner
     ======================================================================== */
  function hideMilestoneBanner() {
    window.clearTimeout(milestoneTimer);
    window.clearTimeout(milestoneLeaveTimer);
    const banner = document.getElementById("milestoneBanner");
    if (!banner) return;
    banner.hidden = true;
    banner.classList.remove("is-leaving", "is-victory", "is-blackjack", "is-draw", "is-defeat");
  }

  function showMilestoneBanner({ kind = "victory", title = "", subtitle = "", icon = "trophy", celebrate = false }) {
    const banner = document.getElementById("milestoneBanner");
    if (!banner || !title) return;
    window.clearTimeout(milestoneTimer);
    window.clearTimeout(milestoneLeaveTimer);
    banner.className = `milestone-banner is-${kind}`;
    document.getElementById("milestoneTitle").textContent = title;
    document.getElementById("milestoneSubtitle").textContent = subtitle || "";
    setButtonIcon(document.getElementById("milestoneEmblem"), icon);
    banner.hidden = false;
    if (celebrate && !isLiteEffects()) launchCelebration(kind);
    milestoneTimer = window.setTimeout(() => {
      if (isLiteEffects()) {
        banner.hidden = true;
        return;
      }
      banner.classList.add("is-leaving");
      milestoneLeaveTimer = window.setTimeout(() => {
        banner.hidden = true;
        banner.classList.remove("is-leaving");
      }, 340);
    }, 4400);
  }

  function launchCelebration(kind = "victory") {
    if (!fxCanvas || !fxContext || isLiteEffects()) return;
    const width = window.innerWidth || 1280;
    const height = window.innerHeight || 800;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    fxCanvas.width = Math.round(width * dpr);
    fxCanvas.height = Math.round(height * dpr);
    fxContext.setTransform(dpr, 0, 0, dpr, 0, 0);

    const palette = kind === "blackjack"
      ? ["#f5c969", "#fbbf24", "#fde68a", "#22c58b", "#ffffff"]
      : ["#22c58b", "#6ee7b7", "#f0b95b", "#fde68a", "#38bdf8", "#fffbeb"];
    const origins = [
      { x: width * 0.24, y: height * 0.34, dir: 1 },
      { x: width * 0.76, y: height * 0.34, dir: -1 },
    ];
    const now = performance.now();
    origins.forEach((origin) => {
      for (let i = 0; i < 36; i += 1) {
        const angle = (origin.dir > 0 ? -Math.PI * 0.36 : -Math.PI * 0.64) + (Math.random() - 0.5) * 1.15;
        const speed = 4.2 + Math.random() * 6.8;
        fxParticles.push({
          x: origin.x + (Math.random() - 0.5) * 28,
          y: origin.y + (Math.random() - 0.5) * 20,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - 1.4,
          size: 4.5 + Math.random() * 5.5,
          color: palette[i % palette.length],
          star: i % 3 === 0,
          rot: Math.random() * Math.PI * 2,
          vrot: (Math.random() - 0.5) * 0.22,
          spin: Math.random() * Math.PI * 2,
          vspin: 0.14 + Math.random() * 0.16,
          born: now,
          life: 1550 + Math.random() * 750,
        });
      }
    });

    if (fxAnimFrameId) return;
    const tick = (t) => {
      if (isLiteEffects()) {
        fxParticles = [];
        fxContext.clearRect(0, 0, width, height);
        fxAnimFrameId = 0;
        return;
      }
      fxContext.clearRect(0, 0, width, height);
      fxParticles = fxParticles.filter((p) => t - p.born < p.life);
      fxParticles.forEach((p) => {
        const age = (t - p.born) / p.life;
        p.vx *= 0.985;
        p.vy = p.vy * 0.988 + 0.16;
        p.x += p.vx;
        p.y += p.vy;
        p.rot += p.vrot;
        p.spin += p.vspin;
        const alpha = age < 0.12 ? age / 0.12 : Math.max(0, 1 - (age - 0.12) / 0.88);
        fxContext.save();
        fxContext.globalAlpha = alpha;
        fxContext.translate(p.x, p.y);
        fxContext.rotate(p.rot);
        fxContext.fillStyle = p.color;
        if (p.star) {
          const r = p.size * 0.82;
          fxContext.beginPath();
          fxContext.moveTo(0, -r);
          fxContext.quadraticCurveTo(0, 0, r, 0);
          fxContext.quadraticCurveTo(0, 0, 0, r);
          fxContext.quadraticCurveTo(0, 0, -r, 0);
          fxContext.quadraticCurveTo(0, 0, 0, -r);
          fxContext.fill();
        } else {
          const w = p.size * 1.25;
          const h = Math.max(1.6, p.size * 0.58 * Math.abs(Math.cos(p.spin)));
          fxContext.fillRect(-w / 2, -h / 2, w, h);
        }
        fxContext.restore();
      });
      if (fxParticles.length) {
        fxAnimFrameId = window.requestAnimationFrame(tick);
      } else {
        fxContext.clearRect(0, 0, width, height);
        fxAnimFrameId = 0;
      }
    };
    fxAnimFrameId = window.requestAnimationFrame(tick);
  }

  /* ========================================================================
     Xiangqi Deterministic 10x9 Check Detector & Vermilion Seal Stamp
     ======================================================================== */
  function findXiangqiGeneral(cells, side) {
    if (!Array.isArray(cells) || cells.length !== 10) return null;
    const target = side === "red" ? "K" : "k";
    for (let r = 0; r < 10; r += 1) {
      for (let c = 0; c < 9; c += 1) {
        if (cells[r]?.[c] === target) return [r, c];
      }
    }
    return null;
  }

  function isXiangqiSideInCheck(cells, side) {
    const pos = findXiangqiGeneral(cells, side);
    if (!pos) return false;
    const [kr, kc] = pos;
    const isRed = side === "red";
    const enemyR = isRed ? "r" : "R";
    const enemyC = isRed ? "c" : "C";
    const enemyN = isRed ? "n" : "N";
    const enemyP = isRed ? "p" : "P";
    const enemyK = isRed ? "k" : "K";

    // Orthogonal rays: Chariot, Flying General (0 screens), Cannon (1 screen)
    const dirs = [[-1, 0], [1, 0], [0, -1], [0, 1]];
    for (const [dr, dc] of dirs) {
      let r = kr + dr;
      let c = kc + dc;
      let screens = 0;
      while (r >= 0 && r < 10 && c >= 0 && c < 9) {
        const piece = cells[r]?.[c];
        if (piece && piece !== ".") {
          if (screens === 0) {
            if (piece === enemyR) return true;
            if (piece === enemyK && dc === 0) return true;
            screens = 1;
          } else {
            if (piece === enemyC) return true;
            break;
          }
        }
        r += dr;
        c += dc;
      }
    }

    // Horse / Knight with authentic leg-blocking (蹩马腿)
    const knightOffsets = [
      [-2, -1], [-2, 1], [2, -1], [2, 1],
      [-1, -2], [-1, 2], [1, -2], [1, 2],
    ];
    for (const [dr, dc] of knightOffsets) {
      const nr = kr + dr;
      const nc = kc + dc;
      if (nr < 0 || nr >= 10 || nc < 0 || nc >= 9) continue;
      if (cells[nr]?.[nc] !== enemyN) continue;
      const legR = Math.abs(dr) === 2 ? nr - Math.sign(dr) : nr;
      const legC = Math.abs(dc) === 2 ? nc - Math.sign(dc) : nc;
      if (cells[legR]?.[legC] === ".") return true;
    }

    // Pawn / Soldier (forward + sideways after river)
    if (isRed) {
      if (cells[kr - 1]?.[kc] === enemyP) return true;
      if (kr >= 5 && (cells[kr]?.[kc - 1] === enemyP || cells[kr]?.[kc + 1] === enemyP)) return true;
    } else {
      if (cells[kr + 1]?.[kc] === enemyP) return true;
      if (kr <= 4 && (cells[kr]?.[kc - 1] === enemyP || cells[kr]?.[kc + 1] === enemyP)) return true;
    }
    return false;
  }

  function hideXiangqiSeal() {
    window.clearTimeout(xiangqiSealTimer);
    window.clearTimeout(xiangqiSealFadeTimer);
    const seal = document.getElementById("xiangqiSeal");
    if (!seal) return;
    seal.hidden = true;
    seal.classList.remove("is-fading", "is-checkmate");
  }

  function showXiangqiSeal(isCheckmate = false) {
    const seal = document.getElementById("xiangqiSeal");
    if (!seal) return;
    window.clearTimeout(xiangqiSealTimer);
    window.clearTimeout(xiangqiSealFadeTimer);
    document.getElementById("xiangqiSealText").textContent = isCheckmate ? "絕殺" : "將軍";
    document.getElementById("xiangqiSealSub").textContent = isCheckmate ? "CHECKMATE" : "CHECK";
    seal.className = `xiangqi-seal ${isCheckmate ? "is-checkmate" : ""}`;
    seal.hidden = false;
    const holdMs = isCheckmate ? 2500 : 1450;
    xiangqiSealTimer = window.setTimeout(() => {
      if (isLiteEffects()) {
        seal.hidden = true;
        return;
      }
      seal.classList.add("is-fading");
      xiangqiSealFadeTimer = window.setTimeout(() => {
        seal.hidden = true;
        seal.classList.remove("is-fading");
      }, 420);
    }, holdMs);
  }

  function spawnXiangqiCaptureFx(row, col, major = false) {
    if (isLiteEffects()) return;
    const sparks = [];
    const count = major ? 16 : 12;
    for (let i = 0; i < count; i += 1) {
      const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.25;
      sparks.push({
        angle,
        speed: (major ? 44 : 34) + Math.random() * 24,
        len: 7 + Math.random() * 7,
        gold: i % 2 === 0,
      });
    }
    xiangqiCaptureFx = { row, col, start: performance.now(), duration: 580, major, sparks };
    startBoardAnimation();
  }

  function applySoundPreference(enabled) {
    soundEnabled = Boolean(enabled);
    const btn = document.getElementById("soundToggle");
    if (btn) {
      btn.setAttribute("aria-pressed", soundEnabled ? "true" : "false");
      btn.setAttribute("title", soundEnabled ? "关闭触感音效" : "开启触感音效");
      setButtonIcon(btn, soundEnabled ? "volume-2" : "volume-x", "soundToggleIcon");
    }
    window.localStorage.setItem(soundStorageKey, soundEnabled ? "1" : "0");
  }

  async function copyText(text, successLabel) {
    if (!text) return;
    try {
      if (window.navigator.clipboard?.writeText) {
        await window.navigator.clipboard.writeText(text);
        showToast(successLabel);
        return;
      }
    } catch (_error) {
      // Fall back to execCommand below
    }
    try {
      const area = document.createElement("textarea");
      area.value = text;
      area.className = "sr-only";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
      showToast(successLabel);
    } catch (_error) {
      showToast("请手动选中复制");
    }
  }

  function endpoint(action, query = "") {
    return new URL(`../../api/room/${accessToken}/${action}${query}`, window.location.href).toString();
  }

  function healthEndpoint() {
    const rel = window.location.pathname.endsWith("/") ? "../../health" : "../health";
    return new URL(rel, window.location.href).toString();
  }

  function showToast(message) {
    window.clearTimeout(toastTimer);
    toast.textContent = message;
    toast.hidden = false;
    toastTimer = window.setTimeout(() => { toast.hidden = true; }, 2600);
  }

  function rememberIdentity() {
    return window.localStorage.getItem(rememberIdentityKey) !== "0";
  }

  function currentServerSeconds() {
    return (Date.now() - serverClockOffsetMs) / 1000;
  }

  function onGameTypeChanged() {
    selectedPiece = null;
    pendingMove = null;
    pendingGomokuMoves = [];
    window.clearTimeout(gomokuDragCommitTimer);
    gomokuDragCommitTimer = 0;
    cancelGomokuDrag();
    cancelBoardLongPress();
    xiangqiDragStart = null;
    suppressNextBoardClick = false;
    lastBoardSignature = "";
    lastSoupEntrySignature = "";
    resetSoupTransient(true);
    lastBlackjackEventSignature = "";
    lastTurnSignature = "";
    gomokuDropAnimations = [];
    boardHover = null;
    prevBoardSnapshot = Array.isArray(room?.game?.board)
      ? room.game.board.map((row) => (Array.isArray(row) ? row.slice() : row))
      : null;
    prevLastMoveKey = "";
    prevWinnerKey = "";
    lastXiangqiSealKey = "";
    lastOutcomeKey = "";
    drawStrokes = [];
    activeDrawStroke = null;
    drawDirty = false;
    drawRevision = -1;
    window.clearTimeout(diceAnimTimer);
    window.clearTimeout(dicePlaybackTimer);
    renderedDiceSequence = 0;
    dicePlaybackQueue = [];
    dicePlaybackActive = false;
    dicePlaybackStep = null;
    diceEnqueuedSeq = 0;
    diceLastRolledValue = 0;
    lastOptimisticXiangqiMoveKey = "";
    lastSoupHistoryKey = "";
    lastSoupSeatsKey = "";
    lastSoupFactsKey = "";
    lastDiceHistoryKey = "";
    lastBlackjackDealerKey = "";
    lastBlackjackHandsKey = "";
    lastBlackjackHistoryKey = "";
    lastDrawHistoryKey = "";
    lastSeatActionMarkup = "";

    stopAllEffects();
    hideMilestoneBanner();
    hideXiangqiSeal();
    v4Games?.resetTransient?.();
    v5Games?.resetTransient?.();
    v7Games?.resetTransient?.();
    v9Games?.resetTransient?.();
    v10Games?.resetLocalState?.();
    v13GamesA?.resetLocalState?.();
    v13GamesB?.resetLocalState?.();
    v15GamesA?.resetLocalState?.();
    v15GamesB?.resetLocalState?.();
    v15GamesC?.resetLocalState?.();
    resetAllV20LocalState();
    if (v13Stage && !V13_GAMES.includes(room?.game_type)) {
      v13Stage.replaceChildren();
      delete v13Stage.dataset.v13Owner;
      delete v13Stage.dataset.v13Game;
    }
    if (v15Stage && !V15_GAMES.includes(room?.game_type)) {
      v15Stage.replaceChildren();
      delete v15Stage.dataset.v15Owner;
      delete v15Stage.dataset.v15Game;
    }
    if (v20Stage && !V20_ALL_GAMES.includes(room?.game_type)) {
      v20Stage.replaceChildren();
      delete v20Stage.dataset.v20Owner;
      delete v20Stage.dataset.v20Game;
    }
    v4Features?.stopReplayPlay?.();
    v4Features?.syncReplayUi?.();
    const replayBar = document.getElementById("replayBar");
    if (replayBar) replayBar.hidden = true;

    ["matchCardDialog", "customBoardDialog", "todDeckDialog"].forEach((id) => {
      const dlg = document.getElementById(id);
      if (dlg?.open && typeof dlg.close === "function") dlg.close();
    });

    const overlay = document.getElementById("boardOverlay");
    if (overlay) overlay.hidden = true;

    syncGameUi();
    drawBoard();
    SoundFX.chime();
    showToast(`已切换为 ${gameLabel()}`);
  }

  function setRoom(nextRoom) {
    if (!nextRoom) {
      room = nextRoom;
      return;
    }
    if (nextRoom.server_time) {
      serverClockOffsetMs = Date.now() - Number(nextRoom.server_time) * 1000;
    }
    if (room) {
      [
        "trusted_browser_available",
        "trusted_browser_active",
        "trusted_browser_expires_at",
        "trusted_browser_ttl_days",
        "lite_ui_default",
      ].forEach((key) => {
        if (nextRoom[key] === undefined) nextRoom[key] = room[key];
      });
    }
    if (explicitPerfChoice === null) {
      const serverLite = nextRoom.lite_ui_default === true || isReducedMotion();
      const desired = serverLite ? "lite" : "full";
      if (desired !== currentPerf) applyPerfMode(desired, false);
    }
    const previousRoom = room;
    const prevType = previousRoom?.game_type;
    const nextType = nextRoom.game_type;
    if (prevType && nextType && prevType !== nextType) {
      room = nextRoom;
      onGameTypeChanged();
      return;
    }
    if (nextType === "pig_dice") {
      enqueuePigDiceEvents(previousRoom, nextRoom);
    }
    detectBoardTransitions(previousRoom, nextRoom);
    detectOutcomeCelebration(previousRoom, nextRoom);
    room = nextRoom;
  }

  function detectOutcomeCelebration(oldRoom, nextRoom) {
    const type = nextRoom?.game_type;
    const game = nextRoom?.game;
    if (!game) {
      lastOutcomeKey = "";
      hideMilestoneBanner();
      return;
    }

    const oldGame = oldRoom?.game_type === type ? oldRoom?.game : null;
    const isFinished = Boolean(
      game.finished || game.winner || game.draw || nextRoom.status === "finished",
    );
    const wasFinished = Boolean(
      oldGame && (oldGame.finished || oldGame.winner || oldGame.draw || oldRoom?.status === "finished"),
    );

    if (!isFinished) {
      // Check for live natural Blackjack milestone even before table finishes
      if (type === "blackjack") {
        const ownHand = game.hands?.[String(nextRoom.visitor_number)];
        const oldOwnHand = oldGame?.hands?.[String(oldRoom?.visitor_number)];
        const bjKey = ownHand?.status === "blackjack" ? `bj-nat:${game.started_at || ""}:${nextRoom.visitor_number}` : "";
        if (bjKey && bjKey !== lastOutcomeKey && oldRoom && oldOwnHand?.status !== "blackjack") {
          lastOutcomeKey = bjKey;
          SoundFX.win();
          showMilestoneBanner({
            kind: "blackjack",
            title: "BLACKJACK 21！",
            subtitle: "天牌起手，坐等庄家开牌结算",
            icon: "crown",
            celebrate: true,
          });
          return;
        }
      }
      if (wasFinished) {
        lastOutcomeKey = "";
        hideMilestoneBanner();
      }
      return;
    }

    if (!oldRoom) return; // Avoid popping old confetti on reload of an already-finished room

    const outcomeKey = `${type}:${nextRoom.score?.games || 0}:${game.move_count || game.action_count || game.turn_count || game.guess_count || game.seq || game.started_at || "end"}:${game.winner || game.solved || game.phase || "done"}`;
    if (outcomeKey === lastOutcomeKey) return;
    lastOutcomeKey = outcomeKey;

    if (type === "gomoku" || type === "xiangqi" || type === "tictactoe" || type === "othello" || type === "connect4") {
      const humanSide = type === "xiangqi"
        ? game.human_side
        : type === "tictactoe"
        ? game.human_mark
        : game.human_color;
      if (game.draw) {
        showMilestoneBanner({
          kind: "draw",
          title: "棋逢对手 · 平局收官",
          subtitle: "可在右侧点击「申请再来一局」",
          icon: "award",
          celebrate: false,
        });
      } else if (game.winner === humanSide) {
        const winTitles = {
          gomoku: "五子连珠 · 获胜！",
          xiangqi: "絕殺制胜 · 获胜！",
          tictactoe: "三连成势 · 获胜！",
          othello: "反客为主 · 获胜！",
          connect4: "四子连珠 · 获胜！",
        };
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: winTitles[type] || "对局获胜！",
          subtitle: "精彩的一局，下方可复盘或生成战报卡",
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner) {
        showMilestoneBanner({
          kind: "defeat",
          title: "Bot 拿下这一局",
          subtitle: "胜败乃兵家常事，点击右侧再战一局",
          icon: "swords",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "liars_dice") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "虚实莫测 · 心理完胜！",
          subtitle: "成功清空 Bot 的全部骰子",
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "Bot 看穿了你的布局",
          subtitle: "下局不妨虚虚实实再来较量",
          icon: "dices",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "battleship") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "全歼敌舰 · 制海完胜！",
          subtitle: `共发射 ${game.shots_fired_human || 0} 炮击沉敌方全部战舰`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "舰队沉没 · Bot 夺得制海权",
          subtitle: "调整阵型，再战深海",
          icon: "radar",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "mastermind") {
      if (game.draw) {
        showMilestoneBanner({
          kind: "draw",
          title: "棋逢对手 · 同回合破译平局",
          subtitle: "势均力敌的逻辑交锋",
          icon: "award",
          celebrate: false,
        });
      } else if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "宝库开启 · 完美破译！",
          subtitle: "精准还原全部宝石密码",
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "密码守卫 · Bot 胜出",
          subtitle: "谜底密码已揭晓，再来一局试试",
          icon: "gem",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "twenty_questions") {
      if (game.solved) {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "心有灵犀 · 猜中谜底！",
          subtitle: `共用 ${game.question_count || 0} 问解锁「${game.answer || "答案"}」`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.bot_solved) {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "Bot 精准猜中你的词！",
          subtitle: `共用了 ${game.question_count || 0} 问完成读心`,
          icon: "sparkles",
          celebrate: true,
        });
      } else {
        showMilestoneBanner({
          kind: "draw",
          title: "本轮结束 · 谜底揭晓",
          subtitle: game.answer ? `谜底：「${game.answer}」` : "点击右侧再来一题",
          icon: "message-circle-question",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "fate_roulette") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "命运主宰 · 轮盘完胜！",
          subtitle: `以 ${game.human_hp ?? 0} 点生命赢得惊险对决`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "命运偏转 · Bot 胜出",
          subtitle: "重新装填弹巢，再战一局",
          icon: "target",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "ludo") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "王牌机长 · 全机凯旋！",
          subtitle: "你的编队率先全员抵达中心终点",
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "Bot 编队率先着陆",
          subtitle: "整装待发，下局抢占捷径",
          icon: "plane",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "liars_bar") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "酒馆赌王 · 心理完胜！",
          subtitle: "在霓虹牌桌上成功笑到最后",
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "Bot 笑傲骗子酒馆",
          subtitle: "下局再和 Bot 比拼虚实演技",
          icon: "wine",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "old_maid") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "捉鬼大师 · 完美脱手！",
          subtitle: `成功消除 ${game.pairs_discarded || 0} 对，把鬼牌留给了 Bot`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "鬼牌落袋 · Bot 胜出",
          subtitle: "洗牌重来，下局反将一军",
          icon: "ghost",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "custom_board") {
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "冒险冲线 · 抵达终点！",
          subtitle: `完成「${game.template_name || "自定义冒险棋"}」精彩旅程`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "Bot 抢先抵达终点",
          subtitle: "可以编辑新棋盘或再玩一局",
          icon: "map",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "truth_or_dare") {
      SoundFX.win();
      showMilestoneBanner({
        kind: "victory",
        title: "真心相印 · 本场收官！",
        subtitle: `共完成 ${Number(game.completed_human || 0) + Number(game.completed_bot || 0)} 次真心话大冒险打卡`,
        icon: "heart-handshake",
        celebrate: true,
      });
      return;
    }

    if (V7_COOP_GAMES.includes(type)) {
      const won = Boolean(game.coop_won || game.winner === "team" || game.winner === "human");
      const bName = botDisplayName(nextRoom);
      const meta = {
        hanabi: {
          winTitle: "二十五重花火 · 协作完满！",
          winSub: `与 ${bName} 默契斩获 ${game.score ?? 0} / ${game.max_score ?? 25} 分`,
          loseTitle: "引信燃尽 · 烟花散场",
          loseSub: `最终得分 ${game.score ?? 0} / ${game.max_score ?? 25}，再来一局磨合暗号`,
          icon: "sparkles",
        },
        bomb_defusal: {
          winTitle: "全数拆解 · 绝境生还！",
          winSub: `与 ${bName} 成功拆除全部 ${game.total_modules ?? 4} 个精密机关`,
          loseTitle: "警戒引爆 · 拆弹惜败",
          loseSub: `已拆除 ${game.disarmed_count ?? 0}/${game.total_modules ?? 4} 个模块，下次更默契`,
          icon: "bomb",
        },
        boss_raid: {
          winTitle: "秘境凯旋 · 斩落星穹古龙！",
          winSub: `与 ${bName} 并肩通关全部 ${game.total_stages ?? 3} 层强敌`,
          loseTitle: "秘境受挫 · 暂避锋芒",
          loseSub: `止步第 ${game.stage ?? 1}/${game.total_stages ?? 3} 层，整装再战`,
          icon: "swords",
        },
        coop_minesweeper: {
          winTitle: "雷区清零 · 翠影凯旋！",
          winSub: `与 ${bName} 共同勘探全部 ${game.safe_total ?? 71} 处安全格`,
          loseTitle: "护盾耗尽 · 触雷止步",
          loseSub: `已勘探 ${game.safe_revealed ?? 0}/${game.safe_total ?? 71} 格，下局稳步推进`,
          icon: "shield-check",
        },
        codenames_duet: {
          winTitle: "全员接头 · 词海默契！",
          winSub: `与 ${bName} 携手找齐全部 ${game.agents_total ?? 8} 位特工`,
          loseTitle: "行动中止 · 暗语未竟",
          loseSub: `已联络 ${game.agents_found ?? 0}/${game.agents_total ?? 8} 位特工，再来一局`,
          icon: "key-round",
        },
        the_mind: {
          winTitle: "百步同频 · 心灵相通！",
          winSub: `与 ${bName} 通关 ${game.max_level ?? 6} 层 · 同步率 ${Math.round(Number(game.sync_rate ?? 100))}%`,
          loseTitle: "节奏错拍 · 感应中断",
          loseSub: `止步第 ${game.level ?? 1}/${game.max_level ?? 6} 关 · 同步率 ${Math.round(Number(game.sync_rate ?? 0))}%`,
          icon: "brain",
        },
      }[type];
      if (won) SoundFX.win();
      showMilestoneBanner({
        kind: won ? "victory" : "defeat",
        title: won ? meta.winTitle : meta.loseTitle,
        subtitle: won ? meta.winSub : meta.loseSub,
        icon: won ? "trophy" : meta.icon,
        celebrate: won,
      });
      return;
    }

    if (V9_GAMES.includes(type)) {
      const bName = botDisplayName(nextRoom);
      if (game.draw || game.winner === "draw") {
        showMilestoneBanner({
          kind: "draw",
          title: `${gameLabel()} · 势均力敌平局`,
          subtitle: "旗鼓相当的精彩对决，可点击右侧再来一局",
          icon: "award",
          celebrate: false,
        });
        return;
      }
      const won = game.winner === "human";
      const meta = {
        laser_chess: {
          winTitle: "星芒折光 · 绝杀法老！",
          winSub: `激光折射破阵，成功击败 ${bName}`,
          loseTitle: "镜阵告破 · 下局反击",
          loseSub: `${bName} 击中了核心，调整镜面角度再战`,
          icon: "zap",
        },
        azul: {
          winTitle: "琉璃大教堂 · 桂冠落成！",
          winSub: `以 ${game.human?.score ?? 0} : ${game.bot?.score ?? 0} 胜出`,
          loseTitle: "花窗收官 · 惜败一筹",
          loseSub: `终局 ${game.human?.score ?? 0} : ${game.bot?.score ?? 0}，下局冲刺满列奖励`,
          icon: "gem",
        },
        chain_reaction: {
          winTitle: "量子链爆 · 全盘同化！",
          winSub: `最高单回合链爆 ×${game.human_max_cascade ?? 0}，清场获胜`,
          loseTitle: "反应失控 · 对手引爆全盘",
          loseSub: `${bName} 抢先完成链式同化，再开一局抢占边角`,
          icon: "atom",
        },
        tsuro: {
          winTitle: "星河领航 · 傲视群星！",
          winSub: `稳健巡航 ${game.human_distance ?? 0} 格，成功逼退 ${bName}`,
          loseTitle: "偏离航道 · 星舰出界",
          loseSub: `本局巡航 ${game.human_distance ?? 0} 格，再来一局织就绝妙航路`,
          icon: "orbit",
        },
        peggle: {
          winTitle: "星辉璀璨 · 弹珠封王！",
          winSub: `最终比分 ${game.human_score ?? 0} : ${game.bot_score ?? 0}（最高 ${game.human_max_combo ?? 0} 连击）`,
          loseTitle: "星穹收官 · 惜败数分",
          loseSub: `最终 ${game.human_score ?? 0} : ${game.bot_score ?? 0}，下局瞄准星核与新星`,
          icon: "star",
        },
      }[type];
      if (won) SoundFX.win();
      showMilestoneBanner({
        kind: won ? "victory" : "defeat",
        title: won ? meta.winTitle : meta.loseTitle,
        subtitle: won ? meta.winSub : meta.loseSub,
        icon: won ? "trophy" : meta.icon,
        celebrate: won,
      });
      return;
    }

    if (V10_GAMES.includes(type)) {
      const iconsMap = {
        werewolf: "moon",
        avalon: "shield",
        undercover: "eye-off",
        uno: "flame",
        draw_relay: "brush",
        texas_holdem: "spade",
      };
      const viewerSeatId = game.viewer_seat_id;
      let viewerWon = false;
      if (type === "draw_relay") {
        viewerWon = true;
      } else if (type === "werewolf" || type === "avalon") {
        viewerWon = Boolean(viewerSeatId && game.my_intel?.faction && game.winner === game.my_intel.faction);
      } else if (type === "undercover") {
        const myRole = game.my_intel?.my_role;
        viewerWon = Boolean(
          (game.winner === "civilians" && myRole === "civilian")
          || (game.winner === "undercover" && myRole === "undercover")
          || (game.winner === "blank" && myRole === "blank")
        );
      } else if (type === "uno") {
        viewerWon = Boolean(viewerSeatId && game.winner === viewerSeatId);
      } else if (type === "texas_holdem") {
        const winIds = String(game.winner || "").split(",");
        viewerWon = Boolean(viewerSeatId && winIds.includes(viewerSeatId));
      }
      if (viewerWon) SoundFX.win();
      showMilestoneBanner({
        kind: viewerWon ? "victory" : "draw",
        title: game.winner_label || `${gameLabel()} · 派对收官！`,
        subtitle: game.summary || "精彩的多人派对对局，可生成高光战报卡分享",
        icon: viewerWon ? "trophy" : (iconsMap[type] || "users"),
        celebrate: viewerWon,
      });
      return;
    }

    if (V13_DUEL_GAMES.includes(type)) {
      const bName = botDisplayName(nextRoom);
      if (game.draw || game.winner === "draw") {
        showMilestoneBanner({
          kind: "draw",
          title: `${gameLabel()} · 势均力敌平局`,
          subtitle: game.summary || "旗鼓相当的精彩对决，可点击右侧再来一局",
          icon: "award",
          celebrate: false,
        });
        return;
      }
      const won = game.winner === "human";
      const meta = {
        chess: {
          winTitle: "皇冠将杀 · 国际象棋大胜！",
          winSub: game.summary || `运筹帷幄，在 ${game.move_count ?? 0} 步内击败 ${bName}`,
          loseTitle: "棋阵告破 · 下局反击",
          loseSub: game.summary || `${bName} 锁定将杀，调整开局再战`,
          icon: "crown",
        },
        go: {
          winTitle: "天元星阵 · 围棋胜势收官！",
          winSub: game.summary || `妙手围地，成功战胜 ${bName}`,
          loseTitle: "纹枰收官 · 惜败数目",
          loseSub: game.summary || `${bName} 略胜一筹，下局再续手谈`,
          icon: "circle-dot",
        },
        hive: {
          winTitle: "蜂巢合围 · 锁定胜局！",
          winSub: game.summary || `六面围死敌方蜂后，精彩击败 ${bName}`,
          loseTitle: "蜂后受困 · 再启蜂阵",
          loseSub: game.summary || `${bName} 抢先完成合围，再来一局`,
          icon: "hexagon",
        },
        game_2048: {
          winTitle: game.mode === "solo" ? "星穹倍增 · 高分凯旋！" : "星穹倍增 · 竞速大捷！",
          winSub: game.mode === "solo"
            ? `单人最终 ${game.human_score ?? 0} 分 · 最高星核 ${game.human_max_tile ?? 0}`
            : `以 ${game.human_score ?? 0} : ${game.bot_score ?? 0} 击败 ${bName}`,
          loseTitle: "星轨收官 · 惜败一筹",
          loseSub: `最终 ${game.human_score ?? 0} : ${game.bot_score ?? 0}，下局冲刺更大合成`,
          icon: "grid-2x2",
        },
      }[type];
      if (won) SoundFX.win();
      showMilestoneBanner({
        kind: won ? "victory" : "defeat",
        title: won ? meta.winTitle : meta.loseTitle,
        subtitle: won ? meta.winSub : meta.loseSub,
        icon: won ? "trophy" : meta.icon,
        celebrate: won,
      });
      return;
    }

    if (V13_MULTI_GAMES.includes(type)) {
      const iconsMap = {
        doudizhu: "spade",
        mahjong: "layout-grid",
        splendor: "gem",
        love_letter: "mail",
        da_vinci_code: "key-round",
        exploding_kittens: "flame",
        wavelength: "compass",
        micro_mystery: "search",
      };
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
      if (viewerWon) SoundFX.win();
      showMilestoneBanner({
        kind: viewerWon ? "victory" : (isDefeat ? "defeat" : "draw"),
        title: game.winner_label || `${gameLabel()} · 牌桌收官！`,
        subtitle: game.summary || "精彩的多人桌游对局，可生成高光战报卡分享",
        icon: viewerWon ? "trophy" : (iconsMap[type] || "users"),
        celebrate: viewerWon,
      });
      return;
    }

    if (V15_DUEL_GAMES.includes(type)) {
      const bName = botDisplayName(nextRoom);
      if (game.draw || game.winner === "draw") {
        showMilestoneBanner({
          kind: "draw",
          title: `${gameLabel()} · 势均力敌平局`,
          subtitle: game.status_text || game.summary || "旗鼓相当的精彩对决，可点击右侧再来一局",
          icon: "award",
          celebrate: false,
        });
        return;
      }
      const won = game.winner === "human";
      const meta = {
        planet_merge: {
          winTitle: game.mode === "solo" ? "超新星诞生 · 星海凯旋！" : "行星合成 · 竞速大捷！",
          winSub: game.mode === "solo"
            ? `单人最终 ${game.human_score ?? 0} 分 · 最高星阶 Lv.${Number(game.human_max_tier ?? 0) + 1}`
            : `以 ${game.human_score ?? 0} : ${game.bot_score ?? 0} 击败 ${bName}`,
          loseTitle: "星海满溢 · 下局再聚",
          loseSub: `最终 ${game.human_score ?? 0} : ${game.bot_score ?? 0}，下局冲刺更高阶星体`,
          icon: "globe",
        },
        word_connections: {
          winTitle: game.mode === "coop" ? "词海同频 · 协作通关！" : "星穹连词 · 完美破译！",
          winSub: game.status_text || `成功归类四组星穹词群，展现绝佳联想力`,
          loseTitle: "词雾未散 · 错失容错",
          loseSub: game.status_text || "四个隐藏分类已揭晓，下题再战",
          icon: "link-2",
        },
        starlight_echo: {
          winTitle: game.mode === "coop" ? "双星协奏 · 完美回响！" : "星盘回响 · 乐律封王！",
          winSub: game.status_text || `记忆旋律高达 ${(game.sequence || []).length} 音，击败 ${bName}`,
          loseTitle: "琴弦微偏 · 音律中断",
          loseSub: game.status_text || `本局旋律已达 ${(game.sequence || []).length} 音，再听一曲重来`,
          icon: "music",
        },
        starlight_rhythm: {
          winTitle: game.mode === "solo" ? "星轨全连 · 演奏圆满！" : "星轨节拍 · 音游大捷！",
          winSub: game.human_result
            ? `评级 ${game.human_result.grade || "A"} · ${game.human_result.score ?? 0} 分（准度 ${Math.round(Number(game.human_result.accuracy ?? 0))}%）`
            : (game.status_text || "精准踩点，星音绕梁"),
          loseTitle: "节拍惜败 · 再冲高评",
          loseSub: game.status_text || `${bName} 略胜一筹，换首星穹曲目再战`,
          icon: "disc-3",
        },
        spire_climb: {
          winTitle: game.mode === "coop" ? "双星登顶 · 征服星塔！" : "星穹爬塔 · 凯旋登顶！",
          winSub: game.status_text || `构筑星穹牌组连克三层首领，成功登顶`,
          loseTitle: "折戟星塔 · 重整牌组",
          loseSub: game.status_text || `止步第 ${game.floor ?? 1} 层，下局换一套遗物连招`,
          icon: "mountain",
        },
      }[type];
      if (won) SoundFX.win();
      showMilestoneBanner({
        kind: won ? "victory" : "defeat",
        title: won ? meta.winTitle : meta.loseTitle,
        subtitle: won ? meta.winSub : meta.loseSub,
        icon: won ? "trophy" : meta.icon,
        celebrate: won,
      });
      return;
    }

    if (V15_MULTI_GAMES.includes(type)) {
      const iconsMap = {
        starlight_auction: "gavel",
        mini_monopoly: "landmark",
        starlight_settlers: "hexagon",
        auto_battler: "swords",
        starlight_chase: "footprints",
        blokus: "blocks",
        carcassonne: "castle",
        starlight_court: "scale",
        mini_trpg: "scroll-text",
      };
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
      if (viewerWon) SoundFX.win();
      showMilestoneBanner({
        kind: viewerWon ? "victory" : (isDefeat ? "defeat" : "draw"),
        title: game.winner_label || `${gameLabel()} · 圆满收官！`,
        subtitle: game.status_text || game.summary || "精彩的星穹多人对局，可生成高光战报卡分享",
        icon: viewerWon ? "trophy" : (iconsMap[type] || "users"),
        celebrate: viewerWon,
      });
      return;
    }

    if (V20_DUEL_GAMES.includes(type)) {
      const bName = botDisplayName(nextRoom);
      const meta = V20_GAME_META[type] || { name: gameLabel(), icon: "trophy" };
      const winIds = Array.isArray(game.winner_ids) ? game.winner_ids : [];
      if (game.draw || game.winner === "draw") {
        showMilestoneBanner({
          kind: "draw",
          title: `${meta.name} · 势均力敌平局`,
          subtitle: game.status_text || game.summary || "旗鼓相当的精彩对决，可点击右侧再来一局",
          icon: "award",
          celebrate: false,
        });
        return;
      }
      const won = Boolean(
        game.winner === "human"
        || game.winner === "coop"
        || game.winner === "victory"
        || winIds.includes("human"),
      );
      if (won) SoundFX.win();
      const winTitle = game.mode === "solo"
        ? `${meta.name} · 单人挑战凯旋！`
        : game.mode === "coop"
        ? `${meta.name} · 双星协作通关！`
        : `${meta.name} · 精彩获胜！`;
      const loseTitle = game.mode === "solo"
        ? `${meta.name} · 本局挑战结束`
        : game.mode === "coop"
        ? `${meta.name} · 差之毫厘`
        : `${meta.name} · ${bName} 略胜一筹`;
      showMilestoneBanner({
        kind: won ? "victory" : "defeat",
        title: won ? winTitle : loseTitle,
        subtitle: game.status_text || game.summary || (won ? `成功击败 ${bName}，可点击右侧再来一局` : "总结复盘，下局再战"),
        icon: won ? "trophy" : (meta.icon || "award"),
        celebrate: won,
      });
      return;
    }

    if (V20_MULTI_GAMES.includes(type)) {
      const meta = V20_GAME_META[type] || { name: gameLabel(), icon: "users" };
      const viewerId = getMySeatId(nextRoom);
      const winIds = Array.isArray(game.winner_ids) && game.winner_ids.length
        ? game.winner_ids
        : Array.isArray(game.winner_seat_ids) && game.winner_seat_ids.length
        ? game.winner_seat_ids
        : String(game.winner || "").split(",").filter(Boolean);
      let viewerWon = false;
      let isDefeat = false;
      if (type === "mirror_escape") {
        viewerWon = Boolean(
          game.winner === "coop"
          || game.winner === "party"
          || game.winner === "victory"
          || game.winner === "human"
          || (viewerId && winIds.includes(viewerId)),
        );
        isDefeat = Boolean(game.finished && !viewerWon && game.winner !== "draw");
      } else {
        viewerWon = Boolean(viewerId && winIds.includes(viewerId));
        isDefeat = Boolean(viewerId && winIds.length > 0 && game.winner !== "draw" && !viewerWon);
      }
      if (viewerWon) SoundFX.win();
      showMilestoneBanner({
        kind: viewerWon ? "victory" : (isDefeat ? "defeat" : "draw"),
        title: game.winner_label || (viewerWon ? `${meta.name} · 摘得星冠！` : `${meta.name} · 圆满收官！`),
        subtitle: game.status_text || game.summary || "精彩的星穹多人对局，可生成高光战报卡分享",
        icon: viewerWon ? "trophy" : (meta.icon || "users"),
        celebrate: viewerWon,
      });
      return;
    }

    if (type === "turtle_soup") {
      if (game.solved) {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "真相大白 · 成功解谜！",
          subtitle: `共用 ${game.question_count || 0} 次提问揭开完整汤底`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.mode === "player_host" && game.bot_solved) {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "Bot 成功猜中汤底！",
          subtitle: "精彩的反转出题局",
          icon: "sparkles",
          celebrate: true,
        });
      } else {
        showMilestoneBanner({
          kind: "draw",
          title: "卷宗归档 · 完整汤底已揭晓",
          subtitle: "点击右侧可申请再来一道新谜题",
          icon: "scroll-text",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "pig_dice") {
      if (dicePlaybackActive || dicePlaybackQueue.length > 0) return;
      if (game.winner === "human") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "胆识过人 · 率先冲线！",
          subtitle: `以 ${game.human_score} 分率先突破 ${game.target_score || 50} 分目标`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (game.winner === "bot") {
        showMilestoneBanner({
          kind: "defeat",
          title: "Bot 抢先冲线",
          subtitle: `Bot 以 ${game.bot_score} 分获胜，下局见好就收`,
          icon: "dice-5",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "draw_guess") {
      if (game.solved) {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "心有灵犀 · Bot 猜中了！",
          subtitle: game.answer ? `灵魂画作「${game.answer}」大获成功` : "默契合作成功",
          icon: "sparkles",
          celebrate: true,
        });
      } else {
        showMilestoneBanner({
          kind: "draw",
          title: game.timed_out ? "时间到 · 揭晓答案" : "本轮结束 · 揭晓答案",
          subtitle: game.answer ? `本题答案：「${game.answer}」` : "下轮换个角度再画",
          icon: "paintbrush",
          celebrate: false,
        });
      }
      return;
    }

    if (type === "blackjack") {
      const ownHand = game.hands?.[String(nextRoom.visitor_number)];
      if (!ownHand) return;
      if (ownHand.result === "blackjack_win") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "blackjack",
          title: "BLACKJACK 21 · 天牌大胜！",
          subtitle: `庄家 ${game.dealer_total} 点，精彩绝伦`,
          icon: "crown",
          celebrate: true,
        });
      } else if (ownHand.result === "win") {
        SoundFX.win();
        showMilestoneBanner({
          kind: "victory",
          title: "击败庄家 · 本局获胜！",
          subtitle: `你的 ${ownHand.value} 点胜过庄家 ${game.dealer_total} 点`,
          icon: "trophy",
          celebrate: true,
        });
      } else if (ownHand.result === "push") {
        showMilestoneBanner({
          kind: "draw",
          title: "点数持平 · 平局收场",
          subtitle: `双方同为 ${ownHand.value} 点`,
          icon: "award",
          celebrate: false,
        });
      } else if (ownHand.result === "loss") {
        showMilestoneBanner({
          kind: "defeat",
          title: ownHand.status === "bust" ? "遗憾爆牌 · 庄家胜出" : "庄家略胜一筹",
          subtitle: `庄家最终 ${game.dealer_total} 点`,
          icon: "spade",
          celebrate: false,
        });
      }
    }
  }

  function detectBoardTransitions(oldRoom, nextRoom) {
    if (!nextRoom?.game) {
      prevBoardSnapshot = null;
      prevLastMoveKey = "";
      prevWinnerKey = "";
      lastXiangqiSealKey = "";
      hideXiangqiSeal();
      return;
    }
    const type = nextRoom.game_type;
    if (oldRoom && oldRoom.game_type !== type) {
      prevBoardSnapshot = null;
      prevLastMoveKey = "";
      prevWinnerKey = "";
      lastXiangqiSealKey = "";
      hideXiangqiSeal();
      gomokuRipple = null;
      xiangqiSlide = null;
      xiangqiCaptureFx = null;
      tttMarkAnim = null;
      othelloFlipAnims = [];
      winBeamAnim = null;
      v4Games?.resetTransient?.();
      v5Games?.resetTransient?.();
      v7Games?.resetTransient?.();
      v9Games?.resetTransient?.();
      v10Games?.resetLocalState?.();
      v13GamesA?.resetLocalState?.();
      v13GamesB?.resetLocalState?.();
      v15GamesA?.resetLocalState?.();
      v15GamesB?.resetLocalState?.();
      v15GamesC?.resetLocalState?.();
      resetAllV20LocalState();
      v4Features?.stopReplayPlay?.();
    }

    const now = performance.now();
    const lastMove = nextRoom.game.last_move;
    const lastMoveKey = Array.isArray(lastMove) ? `${type}:${nextRoom.game.move_count || 0}:${lastMove.join(",")}` : "";
    const winnerKey = nextRoom.game.winner ? `${type}:${nextRoom.game.winner}:${nextRoom.game.move_count || 0}` : "";

    if (lastMoveKey && lastMoveKey !== prevLastMoveKey && oldRoom) {
      if (type === "gomoku" && Array.isArray(lastMove)) {
        SoundFX.wood();
        if (!isLiteEffects()) {
          gomokuRipple = { row: lastMove[0], col: lastMove[1], start: now, duration: 480 };
          startBoardAnimation();
        }
      } else if (type === "xiangqi" && Array.isArray(lastMove) && lastMove.length === 4) {
        const xqSig = `${nextRoom.game.move_count || 0}:${lastMove.join(",")}`;
        if (xqSig && xqSig === lastOptimisticXiangqiMoveKey) {
          lastOptimisticXiangqiMoveKey = "";
        } else {
          const capturedPiece = prevBoardSnapshot?.[lastMove[2]]?.[lastMove[3]];
          const wasCapture = Boolean(capturedPiece && capturedPiece !== ".");
          if (wasCapture) {
            SoundFX.capture();
            const major = ["r", "c", "n"].includes(String(capturedPiece).toLowerCase());
            spawnXiangqiCaptureFx(lastMove[2], lastMove[3], major);
          } else {
            SoundFX.wood();
          }
          if (!isLiteEffects()) {
            xiangqiSlide = {
              fromRow: lastMove[0],
              fromCol: lastMove[1],
              toRow: lastMove[2],
              toCol: lastMove[3],
              start: now,
              duration: 230,
            };
            startBoardAnimation();
          }
        }
      } else if (type === "tictactoe" && Array.isArray(lastMove)) {
        SoundFX.chime();
        if (!isLiteEffects()) {
          tttMarkAnim = { row: lastMove[0], col: lastMove[1], start: now, duration: 300 };
          startBoardAnimation();
        }
      } else if (type === "othello" && Array.isArray(prevBoardSnapshot) && Array.isArray(nextRoom.game.board)) {
        const flips = [];
        const originRow = Array.isArray(lastMove) ? lastMove[0] : 3.5;
        const originCol = Array.isArray(lastMove) ? lastMove[1] : 3.5;
        nextRoom.game.board.forEach((rowArr, r) => {
          rowArr.forEach((cellColor, c) => {
            const oldColor = prevBoardSnapshot?.[r]?.[c] || 0;
            if (oldColor && cellColor && oldColor !== cellColor) {
              const dist = Math.hypot(r - originRow, c - originCol);
              flips.push({
                row: r,
                col: c,
                fromColor: oldColor,
                toColor: cellColor,
                start: now + Math.min(dist * 34, 180),
                duration: 340,
              });
            }
          });
        });
        if (flips.length) {
          SoundFX.flip();
          if (!isLiteEffects()) {
            othelloFlipAnims = flips;
            startBoardAnimation();
          }
        }
      } else if (type === "connect4" && Array.isArray(lastMove)) {
        SoundFX.wood();
        v4Games?.onConnect4Transition?.(oldRoom, nextRoom);
      }
    }

    // Xiangqi Check / Checkmate Vermilion Seal Stamp detection
    if (type === "xiangqi" && Array.isArray(nextRoom.game.board)) {
      if (nextRoom.game.winner) {
        const sealKey = `mate:${nextRoom.game.move_count || 0}:${nextRoom.game.winner}`;
        if (sealKey !== lastXiangqiSealKey && oldRoom) {
          lastXiangqiSealKey = sealKey;
          showXiangqiSeal(true);
        }
      } else if (!nextRoom.game.draw && isXiangqiSideInCheck(nextRoom.game.board, nextRoom.game.turn)) {
        const sealKey = `check:${nextRoom.game.move_count || 0}:${nextRoom.game.turn}`;
        if (sealKey !== lastXiangqiSealKey) {
          lastXiangqiSealKey = sealKey;
          if (oldRoom) SoundFX.check();
          showXiangqiSeal(false);
        }
      }
    }

    if (winnerKey && winnerKey !== prevWinnerKey && oldRoom) {
      if (!isLiteEffects()) {
        winBeamAnim = { start: now, duration: 460 };
        startBoardAnimation();
      }
    }

    prevLastMoveKey = lastMoveKey;
    prevWinnerKey = winnerKey;
    if (Array.isArray(nextRoom.game.board)) {
      prevBoardSnapshot = nextRoom.game.board.map((row) => (Array.isArray(row) ? row.slice() : row));
    }
  }

  function startBoardAnimation() {
    if (isLiteEffects() || animFrameId) return;
    const step = (now) => {
      if (isLiteEffects()) {
        stopAllEffects();
        drawBoard(now);
        return;
      }
      let active = false;
      if (gomokuRipple) {
        if (now - gomokuRipple.start < gomokuRipple.duration) active = true;
        else gomokuRipple = null;
      }
      if (gomokuDropAnimations.length) {
        gomokuDropAnimations = gomokuDropAnimations.filter((item) => now - item.startedAt < 430);
        if (gomokuDropAnimations.length) active = true;
      }
      if (xiangqiSlide) {
        if (now - xiangqiSlide.start < xiangqiSlide.duration) active = true;
        else xiangqiSlide = null;
      }
      if (xiangqiCaptureFx) {
        if (now - xiangqiCaptureFx.start < xiangqiCaptureFx.duration) active = true;
        else xiangqiCaptureFx = null;
      }
      if (tttMarkAnim) {
        if (now - tttMarkAnim.start < tttMarkAnim.duration) active = true;
        else tttMarkAnim = null;
      }
      if (othelloFlipAnims.length) {
        othelloFlipAnims = othelloFlipAnims.filter((item) => now - item.start < item.duration);
        if (othelloFlipAnims.length) active = true;
      }
      if (winBeamAnim) {
        if (now - winBeamAnim.start < winBeamAnim.duration) active = true;
        else winBeamAnim = null;
      }
      if (v4Games?.stepConnect4Animation?.(now)) active = true;
      drawBoard(now);
      if (active) {
        animFrameId = window.requestAnimationFrame(step);
      } else {
        animFrameId = 0;
      }
    };
    animFrameId = window.requestAnimationFrame(step);
  }

  async function request(method, action, payload = {}) {
    const response = await window.fetch(endpoint(action), {
      method,
      headers: method === "POST" ? { "Content-Type": "application/json" } : {},
      body: method === "POST" ? JSON.stringify(payload) : undefined,
      cache: "no-store",
    });
    let data = null;
    try { data = await response.json(); } catch (_error) { data = null; }
    if (!response.ok || data?.status === "error") {
      throw new Error(data?.message || data?.error || "请求失败");
    }
    return data?.data ?? data;
  }

  async function postV20Action(payload = {}, extra = null) {
    const token = visitorToken;
    if (!token) {
      showToast("尚未获取访客身份，请稍候重试");
      return null;
    }
    const body = typeof payload === "string"
      ? { ...(extra && typeof extra === "object" ? extra : {}), action: payload }
      : (payload && typeof payload === "object" ? { ...payload } : {});
    const errPrefix = typeof extra === "string" ? extra : "操作失败";
    try {
      const data = await request("POST", "v20/action", {
        ...body,
        visitor_token: token,
      });
      if (data?.room) {
        setRoom(data.room);
        render();
      } else {
        await loadState();
      }
      return data;
    } catch (error) {
      showToast(error?.message || errPrefix);
      return null;
    }
  }

  async function join() {
    if (!accessToken) throw new Error("房间链接无效");
    const t0 = performance.now();
    const data = await request("POST", "join", {
      visitor_token: visitorToken,
      remember_identity: rememberIdentity(),
    });
    recordLatency(performance.now() - t0);
    visitorToken = String(data.visitor_token || "");
    window.localStorage.setItem(storageKey, visitorToken);
    setRoom(data.room);
    lastSeenMessageId = latestMessageId(room);
    lastRenderedMessageId = lastSeenMessageId;
    syncGameUi();
    render();
  }

  async function poll() {
    window.clearTimeout(pollTimer);
    if (!visitorToken) return;
    try {
      await loadState();
      const fastPolling = (
        room?.game_type === "pig_dice" && room.game?.turn === "bot"
      ) || (
        room?.game_type === "blackjack" && room.game?.phase === "dealer_turn"
      );
      const interval = fastPolling ? 300 : (room?.bot_replying ? 550 : 1000);
      pollTimer = window.setTimeout(poll, interval);
    } catch (error) {
      recordConnectionFailure();
      setConnection("error", "连接中断");
      document.getElementById("overlayTitle").textContent = "房间不可用";
      document.getElementById("overlayText").textContent = error?.message || "链接已失效";
      document.getElementById("boardOverlay").hidden = false;
      if (boardStage.hidden) showToast(error?.message || "连接中断，正在重试");
      pollTimer = window.setTimeout(poll, 3000);
    }
  }

  async function loadState() {
    const t0 = performance.now();
    const response = await window.fetch(
      endpoint(
        "state",
        `?visitor_token=${encodeURIComponent(visitorToken)}&remember_identity=${rememberIdentity() ? "1" : "0"}`,
      ),
      { cache: "no-store" },
    );
    const data = await response.json();
    if (!response.ok) throw new Error(data?.message || "房间状态不可用");
    recordLatency(performance.now() - t0);
    const boardOverlay = document.getElementById("boardOverlay");
    if (boardOverlay) boardOverlay.hidden = true;
    const previousMessageId = latestMessageId(room);
    setRoom(data?.data?.room);
    syncDrawState();
    if (
      activeRoomView !== "chat"
      && latestMessageId(room) > Math.max(previousMessageId, lastSeenMessageId)
    ) {
      document.getElementById("chatUnread").hidden = false;
    }
    render();
  }

  function notifyLeave() {
    if (!visitorToken) return;
    const body = JSON.stringify({ visitor_token: visitorToken });
    if (typeof window.navigator.sendBeacon === "function") {
      const payload = new Blob([body], { type: "application/json" });
      if (window.navigator.sendBeacon(endpoint("leave"), payload)) return;
    }
    window.fetch(endpoint("leave"), {
      method: "POST", headers: { "Content-Type": "application/json" }, body, keepalive: true,
    }).catch(() => {});
  }

  function latencyTier(ms) {
    if (ms < 150) return { cls: "is-good", dot: "online", label: "通畅" };
    if (ms < 450) return { cls: "is-warn", dot: "warn", label: "一般" };
    return { cls: "is-slow", dot: "slow", label: "较慢" };
  }

  function averageLatencyMs() {
    if (!latencySamples.length) return lastRttMs;
    const total = latencySamples.reduce((sum, val) => sum + val, 0);
    return Math.round(total / latencySamples.length);
  }

  function renderConnectionPill() {
    const pill = document.getElementById("connPill");
    const dot = document.getElementById("connectionDot");
    const fullEl = document.getElementById("connFullText");
    const shortEl = document.getElementById("connShortText");
    if (!pill || !dot || !fullEl || !shortEl) return;

    pill.classList.remove("is-connecting", "is-good", "is-warn", "is-slow", "is-error");
    if (consecutiveFailures > 0) {
      pill.classList.add("is-error");
      dot.className = "connection-dot error";
      fullEl.textContent = `连接波动 · 重连中 (${consecutiveFailures})`;
      shortEl.textContent = "重连中";
      const tip = `连接波动 · 已重试 ${consecutiveFailures} 次 · 点击立即测速`;
      pill.title = tip;
      pill.setAttribute("aria-label", tip);
      return;
    }

    if (lastRttMs === null) {
      pill.classList.add("is-connecting");
      dot.className = "connection-dot";
      fullEl.textContent = "连接中…";
      shortEl.textContent = "连接中";
      pill.title = "正在测量连接延迟 · 点击立即测速";
      pill.setAttribute("aria-label", "正在测量连接延迟，点击立即测速");
      return;
    }

    const tier = latencyTier(lastRttMs);
    const avgMs = averageLatencyMs();
    pill.classList.add(tier.cls);
    dot.className = `connection-dot ${tier.dot}`;
    fullEl.textContent = `${tier.label} · ${lastRttMs}ms`;
    shortEl.textContent = `${lastRttMs}ms`;
    const avgPart = latencySamples.length > 1 ? ` · 近 ${latencySamples.length} 次平均 ${avgMs}ms` : "";
    const tip = `连接${tier.label} · 当前 ${lastRttMs}ms${avgPart} · 点击立即测速`;
    pill.title = tip;
    pill.setAttribute("aria-label", tip);
  }

  function recordLatency(rttMs) {
    const safeMs = Math.max(1, Math.round(Number(rttMs) || 1));
    consecutiveFailures = 0;
    lastRttMs = safeMs;
    latencySamples.push(safeMs);
    if (latencySamples.length > LATENCY_WINDOW) latencySamples.shift();
    renderConnectionPill();
    if (room) {
      const statusEl = document.getElementById("roomStatus");
      if (statusEl) statusEl.textContent = statusLabel(room.status);
    }
    return { rtt: safeMs, avg: averageLatencyMs(), tier: latencyTier(safeMs) };
  }

  function recordConnectionFailure() {
    consecutiveFailures += 1;
    renderConnectionPill();
  }

  async function probeHealthLatency() {
    if (healthProbeBusy) return;
    const pill = document.getElementById("connPill");
    healthProbeBusy = true;
    if (pill) {
      pill.classList.add("is-probing");
      pill.disabled = true;
    }
    const controller = typeof window.AbortController === "function" ? new window.AbortController() : null;
    const timer = controller ? window.setTimeout(() => controller.abort(), 6000) : 0;
    const t0 = performance.now();
    try {
      const response = await window.fetch(healthEndpoint(), {
        cache: "no-store",
        signal: controller ? controller.signal : undefined,
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      try { await response.json(); } catch (_ignored) { /* allow plain 200 ok */ }
      const measured = recordLatency(performance.now() - t0);
      showToast(`连接${measured.tier.label} · 当前 ${measured.rtt}ms · 平均 ${measured.avg}ms`);
    } catch (_error) {
      recordConnectionFailure();
      showToast("测速失败：无法连接服务器，正在自动重连");
    } finally {
      if (timer) window.clearTimeout(timer);
      healthProbeBusy = false;
      if (pill) {
        pill.classList.remove("is-probing");
        pill.disabled = false;
      }
    }
  }

  function setConnection(mode, label) {
    const dot = document.getElementById("connectionDot");
    const statusEl = document.getElementById("roomStatus");
    if (mode === "error") {
      if (dot) dot.className = "connection-dot error";
      if (statusEl && label) statusEl.textContent = label;
    } else if (statusEl && label && !room) {
      statusEl.textContent = label;
    }
  }

  function statusLabel(status) {
    return {
      waiting: "等待玩家", setup: "等待开局", active: "对局中", paused: "已暂停",
      finished: "本局结束", rematch_pending: "等待 Bot 回应", closed: "房间已结束",
    }[status] || "等待中";
  }

  function latestMessageId(currentRoom) {
    const messages = Array.isArray(currentRoom?.messages) ? currentRoom.messages : [];
    return messages.reduce((latest, message) => {
      const value = Number(message.id || 0);
      return Number.isFinite(value) ? Math.max(latest, value) : latest;
    }, 0);
  }

  function setRoomView(view, animate = false) {
    const nextView = view === "chat" ? "chat" : "game";
    const changed = nextView !== activeRoomView;
    activeRoomView = nextView;
    const workspace = document.getElementById("gameWorkspace");
    const chatPanel = document.getElementById("chatPanel");
    workspace.classList.toggle("room-view-hidden", activeRoomView !== "game");
    chatPanel.classList.toggle("room-view-hidden", activeRoomView !== "chat");
    document.querySelectorAll("[data-room-view]").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.roomView === activeRoomView);
    });
    if (animate && changed) {
      triggerStageEnter(activeRoomView === "chat" ? chatPanel : workspace);
    }
    if (activeRoomView === "chat") {
      lastSeenMessageId = latestMessageId(room);
      document.getElementById("chatUnread").hidden = true;
      window.setTimeout(() => chatInput.focus(), 0);
    }
  }

  function difficultyLabel(value) {
    return { easy: "简单", normal: "普通", hard: "困难" }[value] || "普通";
  }

  function botDisplayName(currentRoom = room) {
    const raw = String(currentRoom?.bot_name || "").trim();
    return raw || "Bot";
  }

  function hasNamedBot(currentRoom = room) {
    const raw = String(currentRoom?.bot_name || "").trim();
    return Boolean(raw && raw !== "Bot");
  }

  function gameLabel() {
    return {
      gomoku: "五子棋",
      xiangqi: "中国象棋",
      tictactoe: "井字棋",
      othello: "黑白棋",
      turtle_soup: "海龟汤",
      pig_dice: "贪心骰子",
      draw_guess: "你画我猜",
      blackjack: "二十一点",
      liars_dice: "大话骰",
      battleship: "海战棋",
      connect4: "四子棋",
      mastermind: "珠玑妙算",
      twenty_questions: "20 问",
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
      jungle_chess: "斗兽棋",
      dark_xiangqi: "象棋翻翻棋",
      luzhanqi: "军棋",
      chinese_checkers: "中国跳棋",
      quoridor: "步步为营",
      mancala: "播棋",
      dots_boxes: "点格棋",
      rummikub: "拉密",
      jaipur: "斋浦尔",
      lost_cities: "失落的城市",
      hanamikoji: "花见小路",
      yahtzee: "快艇骰子",
      starlight_duel: "星穹双城对决",
      paodekuai: "跑得快",
      hearts: "红心大战",
      sevens: "憋七",
      six_nimmt: "谁是牛头王",
      coup: "政变",
      skull: "骷髅玫瑰",
      diamant: "星窟探险",
      tetris_vs: "星穹俄罗斯方块对战",
      air_hockey: "霓虹空气曲棍球",
      bubble_bobble: "星晶泡泡龙对决",
      match3_duel: "星穹三消对战",
      neon_snake: "光轮贪吃蛇",
      starlight_zuma: "星轨祖玛",
      memory_duel: "技能记忆翻牌",
      handle_idiom: "汉兜成语",
      nonogram: "星图数织",
      mirror_escape: "星穹镜像密室",
      fake_artist: "伪装画家",
      starlight_dixit: "星穹画语",
    }[room?.game_type] || "棋类游戏";
  }

  function gameTagline() {
    if (V20_GAME_META[room?.game_type]?.tagline) {
      return V20_GAME_META[room.game_type].tagline;
    }
    return {
      gomoku: "十五路手谈 · 连珠成势",
      xiangqi: "楚河汉界 · 纵横谋略",
      tictactoe: "三路棋阵 · 机锋瞬决",
      othello: "八路纵横 · 反客为主",
      turtle_soup: "迷雾卷宗 · 抽丝剥茧",
      pig_dice: "孤注一掷 · 见好就收",
      draw_guess: "灵犀妙笔 · 看图猜词",
      blackjack: "二十一点 · 皇家牌桌",
      liars_dice: "摇盅博弈 · 虚实难测",
      battleship: "翠影声呐 · 碧海猎舰",
      connect4: "纵横落子 · 重力四连",
      mastermind: "宝石密码 · 逻辑破译",
      twenty_questions: "默契猜心 · 渐入佳境",
      fate_roulette: "战术弹巢 · 虚实生机",
      ludo: "翠玉航站 · 掷六起飞",
      liars_bar: "霓虹牌桌 · 暗牌博弈",
      old_maid: "心照不宣 · 抽牌捉鬼",
      custom_board: "自由工坊 · 专属格旅",
      truth_or_dare: "伴侣派对 · 心动问答",
      hanabi: "盲牌传讯 · 二十五重花火",
      bomb_defusal: "信息隔离 · 默契拆解机关",
      boss_raid: "三层秘境 · 羁绊合击破阵",
      coop_minesweeper: "翠影排雷 · 共享护盾清场",
      codenames_duet: "词海暗语 · 联结八位特工",
      the_mind: "无声同频 · 升序直觉出牌",
      laser_chess: "晶镜折光 · 破阵击心",
      azul: "彩绘琉璃 · 大教堂花窗",
      chain_reaction: "临界充能 · 多米诺链爆",
      tsuro: "星轨纵横 · 彗星巡航",
      peggle: "星穹抛物 · 狂热连击",
      werewolf: "血月村庄 · 暗夜推理",
      avalon: "星辉圆桌 · 圣杯远征",
      undercover: "词海迷局 · 真假难辨",
      uno: "色彩风暴 · 极速叠牌",
      draw_relay: "脑洞接力 · 演变影院",
      texas_holdem: "星曜牌桌 · 筹码博弈",
      chess: "皇冠棋阵 · 纵横将军",
      go: "天元纹枰 · 围地争锋",
      hive: "六芒蜂阵 · 昆虫合围",
      game_2048: "星核倍增 · 冰霜竞速",
      doudizhu: "叫分抢庄 · 王炸争雄",
      mahjong: "四风雀桌 · 立直听牌",
      splendor: "星辉矿脉 · 宝石贵族",
      love_letter: "黄铜密笺 · 宫廷心计",
      da_vinci_code: "黑白密牌 · 连击破译",
      exploding_kittens: "危星卡堆 · 拆弹求生",
      wavelength: "黄铜星盘 · 心灵同频",
      micro_mystery: "侦探案卷 · 搜证指凶",
      starlight_auction: "五派画作 · 暗标竞拍",
      mini_monopoly: "星港购地 · 资产争雄",
      starlight_settlers: "六角星域 · 拓荒贸易",
      auto_battler: "星灵羁绊 · 棋盘自走",
      starlight_chase: "隐身星盗 · 智网追凶",
      blokus: "角对角拼 · 领地扩张",
      carcassonne: "星城拼图 · 米宝夺分",
      starlight_court: "荒诞辩论 · 法庭裁决",
      mini_trpg: "D20 检定 · 十回冒险",
      planet_merge: "星体碰撞 · 超新星合成",
      word_connections: "四组联想 · 词海破译",
      starlight_echo: "五声竖琴 · 星盘回响",
      starlight_rhythm: "四轨星音 · 节拍竞速",
      spire_climb: "三层星塔 · 构筑攀登",
    }[room?.game_type] || "雅室手谈 · 伴游对弈";
  }

  function logicalBoardWidth() {
    if (room?.game_type === "xiangqi") return 720;
    if (room?.game_type === "connect4") return 770;
    return 760;
  }

  function logicalBoardHeight() {
    if (room?.game_type === "xiangqi") return 800;
    if (room?.game_type === "connect4") return 660;
    return 760;
  }

  function resizeBoardCanvas() {
    const logicalW = logicalBoardWidth();
    const logicalH = logicalBoardHeight();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const targetW = Math.round(logicalW * dpr);
    const targetH = Math.round(logicalH * dpr);
    if (board.width !== targetW || board.height !== targetH) {
      board.width = targetW;
      board.height = targetH;
    }
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  const CLASSIC_SIDE_GAMES = ["gomoku", "xiangqi", "tictactoe", "othello", "connect4"];

  function isClassicSideGame(type) {
    return CLASSIC_SIDE_GAMES.includes(type);
  }

  function currentRoomSideValue(r) {
    if (!r?.game || !isClassicSideGame(r.game_type)) return "";
    if (r.game_type === "xiangqi") {
      return r.game.human_side === "black" ? "human_black" : "human_red";
    }
    if (r.game_type === "tictactoe") {
      return Number(r.game.human_mark) === 2 ? "human_o" : "human_x";
    }
    if (r.game_type === "connect4") {
      return Number(r.game.human_color) === 2 ? "bot_red" : "human_red";
    }
    return Number(r.game.human_color) === 2 ? "bot_black" : "human_black";
  }

  function applySelectedSide(sideValue) {
    const buttons = Array.from(document.querySelectorAll("[data-side]"));
    if (!buttons.length) return;
    const valid = buttons.some((btn) => btn.dataset.side === sideValue);
    selectedSide = valid ? sideValue : (buttons[0].dataset.side || "human_black");
    buttons.forEach((button) => {
      button.classList.toggle("is-active", button.dataset.side === selectedSide);
    });
  }

  function canSwitchOpeningSide(r) {
    if (!r || !isClassicSideGame(r.game_type)) return false;
    if (!r.is_player || r.multiplayer_enabled) return false;
    if (r.status !== "active" || !r.game || r.game.finished) return false;
    return Number(r.game.move_count || 0) === 0;
  }

  function syncGameUi() {
    if (!room) return;
    const xiangqi = room.game_type === "xiangqi";
    const tictactoe = room.game_type === "tictactoe";
    const othello = room.game_type === "othello";
    const connect4 = room.game_type === "connect4";
    const turtleSoup = room.game_type === "turtle_soup";
    const pigDice = room.game_type === "pig_dice";
    const drawGuess = room.game_type === "draw_guess";
    const blackjack = room.game_type === "blackjack";
    const liarsDice = room.game_type === "liars_dice";
    const battleship = room.game_type === "battleship";
    const mastermind = room.game_type === "mastermind";
    const twentyQ = room.game_type === "twenty_questions";
    const fateRoulette = room.game_type === "fate_roulette";
    const ludo = room.game_type === "ludo";
    const liarsBar = room.game_type === "liars_bar";
    const oldMaid = room.game_type === "old_maid";
    const customBoard = room.game_type === "custom_board";
    const truthOrDare = room.game_type === "truth_or_dare";
    const hanabi = room.game_type === "hanabi";
    const bombDefusal = room.game_type === "bomb_defusal";
    const bossRaid = room.game_type === "boss_raid";
    const coopMinesweeper = room.game_type === "coop_minesweeper";
    const codenamesDuet = room.game_type === "codenames_duet";
    const theMind = room.game_type === "the_mind";
    const laserChess = room.game_type === "laser_chess";
    const azul = room.game_type === "azul";
    const chainReaction = room.game_type === "chain_reaction";
    const tsuro = room.game_type === "tsuro";
    const peggle = room.game_type === "peggle";
    const werewolf = room.game_type === "werewolf";
    const avalon = room.game_type === "avalon";
    const undercover = room.game_type === "undercover";
    const uno = room.game_type === "uno";
    const drawRelay = room.game_type === "draw_relay";
    const texasHoldem = room.game_type === "texas_holdem";
    const v13Game = V13_GAMES.includes(room.game_type);
    const v15Game = V15_GAMES.includes(room.game_type);
    const v20Game = V20_ALL_GAMES.includes(room.game_type);
    const isBoardGame = !(
      turtleSoup || pigDice || blackjack || drawGuess
      || liarsDice || battleship || mastermind || twentyQ
      || fateRoulette || ludo || liarsBar || oldMaid || customBoard || truthOrDare
      || hanabi || bombDefusal || bossRaid || coopMinesweeper || codenamesDuet || theMind
      || laserChess || azul || chainReaction || tsuro || peggle
      || werewolf || avalon || undercover || uno || drawRelay || texasHoldem
      || v13Game
      || v15Game
      || v20Game
    );

    document.title = `星光游戏台 · ${gameLabel()}`;
    document.getElementById("gameTitle").textContent = gameLabel();
    const tagline = document.getElementById("gameTagline");
    if (tagline) tagline.textContent = gameTagline();

    const v13IconMap = {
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
    };
    const v15IconMap = {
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
    const iconName = V20_GAME_META[room.game_type]?.icon
      ? V20_GAME_META[room.game_type].icon
      : v15IconMap[room.game_type]
      ? v15IconMap[room.game_type]
      : v13IconMap[room.game_type]
      ? v13IconMap[room.game_type]
      : turtleSoup
      ? "shell"
      : pigDice
      ? "dice-5"
      : blackjack
      ? "spade"
      : drawGuess
      ? "paintbrush"
      : liarsDice
      ? "dices"
      : battleship
      ? "radar"
      : connect4
      ? "grip"
      : mastermind
      ? "gem"
      : twentyQ
      ? "message-circle-question"
      : fateRoulette
      ? "target"
      : ludo
      ? "plane"
      : liarsBar
      ? "wine"
      : oldMaid
      ? "ghost"
      : customBoard
      ? "map"
      : truthOrDare
      ? "heart-handshake"
      : hanabi
      ? "sparkles"
      : bombDefusal
      ? "bomb"
      : bossRaid
      ? "swords"
      : coopMinesweeper
      ? "shield"
      : codenamesDuet
      ? "key-round"
      : theMind
      ? "brain"
      : laserChess
      ? "zap"
      : azul
      ? "gem"
      : chainReaction
      ? "atom"
      : tsuro
      ? "orbit"
      : peggle
      ? "star"
      : werewolf
      ? "moon"
      : avalon
      ? "shield"
      : undercover
      ? "eye-off"
      : uno
      ? "flame"
      : drawRelay
      ? "brush"
      : texasHoldem
      ? "spade"
      : xiangqi || othello
      ? "circle-dot"
      : tictactoe
      ? "grid-2x2"
      : "grid-3x3";
    if (iconName !== lastBrandIconName) {
      lastBrandIconName = iconName;
      setButtonIcon(document.querySelector(".brand-mark"), iconName, "brandIcon");
    }

    boardColumn.hidden = !isBoardGame;
    boardStage.hidden = !isBoardGame;
    syncGomokuTray();
    soupStage.hidden = !turtleSoup;
    diceStage.hidden = !pigDice;
    blackjackStage.hidden = !blackjack;
    drawStage.hidden = !drawGuess;
    if (liarsDiceStage) liarsDiceStage.hidden = !liarsDice;
    if (battleshipStage) battleshipStage.hidden = !battleship;
    if (mastermindStage) mastermindStage.hidden = !mastermind;
    if (twentyQStage) twentyQStage.hidden = !twentyQ;
    if (fateRouletteStage) fateRouletteStage.hidden = !fateRoulette;
    if (ludoStage) ludoStage.hidden = !ludo;
    if (liarsBarStage) liarsBarStage.hidden = !liarsBar;
    if (oldMaidStage) oldMaidStage.hidden = !oldMaid;
    if (customBoardStage) customBoardStage.hidden = !customBoard;
    if (truthOrDareStage) truthOrDareStage.hidden = !truthOrDare;
    if (hanabiStage) hanabiStage.hidden = !hanabi;
    if (bombDefusalStage) bombDefusalStage.hidden = !bombDefusal;
    if (bossRaidStage) bossRaidStage.hidden = !bossRaid;
    if (coopMinesweeperStage) coopMinesweeperStage.hidden = !coopMinesweeper;
    if (codenamesDuetStage) codenamesDuetStage.hidden = !codenamesDuet;
    if (theMindStage) theMindStage.hidden = !theMind;
    if (laserChessStage) laserChessStage.hidden = !laserChess;
    if (azulStage) azulStage.hidden = !azul;
    if (chainReactionStage) chainReactionStage.hidden = !chainReaction;
    if (tsuroStage) tsuroStage.hidden = !tsuro;
    if (peggleStage) peggleStage.hidden = !peggle;
    if (werewolfStage) werewolfStage.hidden = !werewolf;
    if (avalonStage) avalonStage.hidden = !avalon;
    if (undercoverStage) undercoverStage.hidden = !undercover;
    if (unoStage) unoStage.hidden = !uno;
    if (drawRelayStage) drawRelayStage.hidden = !drawRelay;
    if (texasHoldemStage) texasHoldemStage.hidden = !texasHoldem;
    if (v13Stage) {
      v13Stage.hidden = !v13Game;
      if (v13Game) v13Stage.setAttribute("aria-label", gameLabel());
    }
    if (v15Stage) {
      v15Stage.hidden = !v15Game;
      if (v15Game) v15Stage.setAttribute("aria-label", gameLabel());
    }
    if (v20Stage) {
      v20Stage.hidden = !v20Game;
      if (v20Game) v20Stage.setAttribute("aria-label", gameLabel());
    }
    if (!xiangqi) hideXiangqiSeal();
    const activeStageEl = isBoardGame
      ? boardColumn
      : turtleSoup
      ? soupStage
      : pigDice
      ? diceStage
      : blackjack
      ? blackjackStage
      : drawGuess
      ? drawStage
      : liarsDice
      ? liarsDiceStage
      : battleship
      ? battleshipStage
      : mastermind
      ? mastermindStage
      : twentyQ
      ? twentyQStage
      : fateRoulette
      ? fateRouletteStage
      : ludo
      ? ludoStage
      : liarsBar
      ? liarsBarStage
      : oldMaid
      ? oldMaidStage
      : customBoard
      ? customBoardStage
      : truthOrDare
      ? truthOrDareStage
      : hanabi
      ? hanabiStage
      : bombDefusal
      ? bombDefusalStage
      : bossRaid
      ? bossRaidStage
      : coopMinesweeper
      ? coopMinesweeperStage
      : codenamesDuet
      ? codenamesDuetStage
      : theMind
      ? theMindStage
      : laserChess
      ? laserChessStage
      : azul
      ? azulStage
      : chainReaction
      ? chainReactionStage
      : tsuro
      ? tsuroStage
      : peggle
      ? peggleStage
      : werewolf
      ? werewolfStage
      : avalon
      ? avalonStage
      : undercover
      ? undercoverStage
      : uno
      ? unoStage
      : drawRelay
      ? drawRelayStage
      : texasHoldem
      ? texasHoldemStage
      : v13Game
      ? v13Stage
      : v15Game
      ? v15Stage
      : v20Stage;
    triggerStageEnter(activeStageEl);

    if (!turtleSoup) soupStage.classList.remove("is-revealed");
    boardColumn.classList.toggle("xiangqi-col", xiangqi);
    boardColumn.classList.toggle("tictactoe-col", tictactoe);
    boardColumn.classList.toggle("connect4-col", connect4);
    boardStage.classList.toggle("xiangqi", xiangqi);
    boardStage.classList.toggle("tictactoe", tictactoe);
    boardStage.classList.toggle("othello", othello);
    boardStage.classList.toggle("connect4", connect4);
    resizeBoardCanvas();

    board.setAttribute(
      "aria-label",
      turtleSoup
        ? "海龟汤问答区"
        : pigDice
        ? "贪心骰子操作区"
        : blackjack
        ? "二十一点牌桌"
        : liarsDice
        ? "大话骰博弈区"
        : battleship
        ? "海战棋雷达图"
        : mastermind
        ? "珠玑妙算密码盘"
        : twentyQ
        ? "20 问互动区"
        : xiangqi
        ? "九乘十中国象棋棋盘"
        : connect4
        ? "七乘六四子棋棋盘"
        : drawGuess
        ? "你画我猜作画区"
        : (tictactoe ? "三乘三井字棋棋盘" : othello ? "八乘八黑白棋棋盘" : "十五乘十五五子棋棋盘"),
    );

    const buttons = Array.from(document.querySelectorAll("[data-side]"));
    let values = [["human_black", "我先手"], ["bot_black", "Bot先手"], ["random", "随机"]];
    if (xiangqi) {
      values = [["human_red", "我执红"], ["human_black", "我执黑"], ["random", "随机"]];
    } else if (tictactoe) {
      values = [["human_x", "我执 X"], ["human_o", "我执 O"], ["random", "随机"]];
    } else if (othello) {
      values = [["human_black", "我执黑"], ["bot_black", "我执白"], ["random", "随机"]];
    } else if (connect4) {
      values = [["human_red", "我执红（先）"], ["bot_red", "Bot先手"], ["random", "随机"]];
    }
    buttons.forEach((button, index) => {
      button.dataset.side = values[index][0];
      button.textContent = values[index][1];
    });
    const activeSide = currentRoomSideValue(room) || values[0][0];
    applySelectedSide(activeSide);
    syncDrawState();
    updateBrushPreview();
  }

  function render() {
    if (!room) return;
    window.StarlightSky?.syncRoom(room);
    document.getElementById("roomId").textContent = room.room_id || "";
    document.getElementById("roomStatus").textContent = statusLabel(room.status);

    const modePill = document.getElementById("gameModePill");
    if (modePill) {
      if (
        V10_GAMES.includes(room.game_type)
        || V13_MULTI_GAMES.includes(room.game_type)
        || V15_MULTI_GAMES.includes(room.game_type)
        || V20_MULTI_GAMES.includes(room.game_type)
      ) {
        const seatedCount = room.player_numbers?.length || 0;
        const cap = Number(room.player_capacity || V20_GAME_META[room.game_type]?.maxPlayers || 8);
        const multiTag = V10_GAMES.includes(room.game_type)
          ? "多人派对"
          : room.game_type === "mini_trpg"
          ? "星穹跑团"
          : room.game_type === "starlight_court"
          ? "多人法庭"
          : room.game_type === "mirror_escape"
          ? "双人密室"
          : (room.game_type === "fake_artist" || room.game_type === "starlight_dixit")
          ? "创意派对"
          : room.game_type === "chinese_checkers"
          ? "星盘跳棋"
          : "多人牌桌";
        modePill.textContent = cap > 1 ? `${multiTag} · ${seatedCount}/${cap}` : multiTag;
        modePill.hidden = false;
      } else if (room.multiplayer_enabled && Number(room.player_capacity || 1) > 1) {
        modePill.textContent = `多人 · ${room.player_numbers?.length || 0}/${room.player_capacity}`;
        modePill.hidden = false;
      } else if (room.admin_room) {
        modePill.textContent = "管理台房间";
        modePill.hidden = false;
      } else {
        modePill.hidden = true;
      }
    }

    document.getElementById("visitorLabel").textContent = room.visitor_number
      ? (room.visitor_display_name
        ? `${room.visitor_display_name}（${room.visitor_number}号）`
        : `${room.visitor_number} 号`)
      : "访客";
    document.getElementById("chatIdentity").textContent = room.is_player
      ? (room.visitor_display_name
        ? `${room.visitor_display_name}（玩家）`
        : `${room.visitor_number || "?"}号玩家`)
      : room.player_confirmed
      ? (room.visitor_display_name
        ? `${room.visitor_display_name}（观众）`
        : `${room.visitor_number || "?"}号观众`)
      : `匿名观众（${room.visitor_number || "?"}号）`;
    const bName = botDisplayName();
    const namedBot = hasNamedBot();
    const shortBot = bName.slice(0, 6);
    const chatTitleEl = document.getElementById("chatPanelTitle");
    if (chatTitleEl) chatTitleEl.textContent = namedBot ? bName : "Bot 对话";
    const chatPanelEl = document.getElementById("chatPanel");
    if (chatPanelEl) chatPanelEl.setAttribute("aria-label", namedBot ? `和 ${bName} 对话` : "Bot 对话");

    const onlineHumans = Number(room.online_human_count || 0);
    const effChatMode = room.chat_effective_mode === "mention" ? "mention" : "all";
    const mentionOnly = effChatMode === "mention";
    if (!mentionOnly) chatMentionActive = false;

    const chatModeBar = document.getElementById("chatModeBar");
    const chatModeHint = document.getElementById("chatModeHint");
    const chatModeToggle = document.getElementById("chatModeToggle");
    const showModeBar = onlineHumans >= 2 || (room.chat_bot_mode && room.chat_bot_mode !== "auto");
    if (chatModeBar) {
      chatModeBar.hidden = !showModeBar;
      if (showModeBar) {
        if (chatModeHint) {
          chatModeHint.textContent = onlineHumans >= 2
            ? (mentionOnly ? `多人畅聊（${onlineHumans}人）· 仅 @${shortBot} 回复` : `多人畅聊（${onlineHumans}人）· 全员自动回复`)
            : (mentionOnly ? `当前已设为：仅 @${shortBot} 回复` : "当前已设为：全员自动回复");
        }
        if (chatModeToggle) {
          chatModeToggle.textContent = mentionOnly ? "切为全员回复" : "切为仅@回复";
          const hasPlayers = Boolean(room.player_numbers?.length || room.player_confirmed);
          const canToggle = Boolean(room.is_player || !hasPlayers);
          chatModeToggle.disabled = chatModeBusy || !canToggle;
          chatModeToggle.title = canToggle ? "切换多人聊天栏的 Bot 回复模式" : "仅玩家席可切换聊天回复模式";
        }
      }
    }

    const chatMentionBtn = document.getElementById("chatMentionBtn");
    if (chatMentionBtn) {
      chatMentionBtn.hidden = !mentionOnly;
      chatMentionBtn.textContent = `@${shortBot}`;
      chatMentionBtn.classList.toggle("is-active", chatMentionActive);
      chatMentionBtn.setAttribute("aria-pressed", chatMentionActive ? "true" : "false");
      chatMentionBtn.disabled = chatBusy;
    }

    chatInput.placeholder = mentionOnly
      ? (chatMentionActive
        ? `正在 @${shortBot}，输入想问的话…`
        : `畅聊中，点 @${shortBot} 呼叫`)
      : room.game_type === "turtle_soup"
      ? `和 ${bName} 闲聊（提问/猜测请用左侧回答栏）`
      : room.game_type === "twenty_questions"
      ? `和 ${bName} 闲聊或问规则（正式猜词请用左侧）`
      : room.game_type === "bomb_defusal"
      ? `向 ${bName} 询问拆弹手册，或聊点什么`
      : V7_COOP_GAMES.includes(room.game_type)
      ? `和 ${bName} 交流配合，或随便聊聊`
      : V10_GAMES.includes(room.game_type)
      ? `在派对公共聊天区畅聊，或向 ${bName} 询问规则`
      : room.game_type === "micro_mystery"
      ? `在公共讨论区交流推理，或向 ${bName} 询问案情`
      : room.game_type === "starlight_court"
      ? `在旁听席闲聊讨论，或向 ${bName} 询问庭审规则`
      : room.game_type === "mini_trpg"
      ? `与队友商讨冒险策略，或向 ${bName} 询问跑团规则`
      : room.game_type === "mirror_escape"
      ? `向搭档描述你看到的星图线索，或向 ${bName} 询问提示`
      : (room.game_type === "fake_artist" || room.game_type === "starlight_dixit")
      ? `在创意派对聊天区畅聊，或向 ${bName} 询问规则`
      : (V13_MULTI_GAMES.includes(room.game_type) || V15_MULTI_GAMES.includes(room.game_type) || V20_MULTI_GAMES.includes(room.game_type))
      ? `在牌桌公共聊天区畅聊，或向 ${bName} 询问规则`
      : (room.game_type === "truth_or_dare" || room.game_type === "custom_board")
      ? `回复互动题目，或和 ${bName} 聊天`
      : (namedBot ? `和 ${bName} 说点什么` : "和 Bot 说点什么");
    document.getElementById("chatSend").disabled = chatBusy;

    const typing = document.getElementById("chatTyping");
    const typingText = document.getElementById("chatTypingText");
    const chatStatus = document.getElementById("chatStatusText");
    const botWorking = Boolean(room.bot_replying || room.game?.processing || room.game?.preparing);
    if (typing) {
      typing.hidden = !botWorking;
      if (botWorking && typingText) {
        typingText.textContent = room.game?.preparing
          ? `${bName} 正在构思题目`
          : room.game_type === "draw_guess" && room.game?.processing
          ? `${bName} 正在端详你的画作`
          : room.game_type === "turtle_soup" && room.game?.processing
          ? `${bName} 正在核对线索`
          : room.game_type === "twenty_questions" && room.game?.processing
          ? `${bName} 正在思考线索`
          : `${bName} 正在回复（可继续发送消息）`;
      }
    }
    if (chatStatus) {
      chatStatus.textContent = botWorking
        ? `${bName} 思考中…`
        : (onlineHumans >= 2 ? "多人实时聊天室" : "实时伴游对话");
    }

    const pigDice = room.game_type === "pig_dice";
    const drawGuess = room.game_type === "draw_guess";
    const twentyQ = room.game_type === "twenty_questions";
    const liarsDice = room.game_type === "liars_dice";
    const battleship = room.game_type === "battleship";
    const mastermind = room.game_type === "mastermind";
    const truthOrDare = room.game_type === "truth_or_dare";
    const v5DuelGame = ["fate_roulette", "ludo", "liars_bar", "old_maid", "custom_board"].includes(room.game_type);
    const v7CoopGame = V7_COOP_GAMES.includes(room.game_type);
    const v10PartyGame = V10_GAMES.includes(room.game_type);
    const v13MultiGame = V13_MULTI_GAMES.includes(room.game_type);
    const v13CoopGame = room.game_type === "wavelength" || room.game_type === "micro_mystery";
    const v15MultiGame = V15_MULTI_GAMES.includes(room.game_type);
    const v15CoopGame = room.game_type === "mini_trpg"
      || (V15_DUEL_GAMES.includes(room.game_type) && room.game?.mode === "coop");
    const v20MultiGame = V20_MULTI_GAMES.includes(room.game_type);
    const v20CoopGame = room.game_type === "mirror_escape"
      || (V20_DUEL_GAMES.includes(room.game_type) && room.game?.mode === "coop");
    const isMultiParty = v10PartyGame || v13MultiGame || v15MultiGame || v20MultiGame;
    document.getElementById("difficulty").textContent = pigDice
      ? ({ easy: "稳健", normal: "均衡", hard: "大胆" }[room.difficulty] || "均衡")
      : difficultyLabel(room.difficulty);
    document.getElementById("humanScore").textContent = truthOrDare
      ? (room.game?.completed_human ?? room.score?.human ?? 0)
      : (room.score?.human ?? 0);
    document.getElementById("botScore").textContent = truthOrDare
      ? (room.game?.completed_bot ?? room.score?.bot ?? 0)
      : (room.score?.bot ?? 0);
    document.getElementById("drawScore").textContent = room.score?.draws ?? 0;
    const turtleSoup = room.game_type === "turtle_soup";
    const playerHostedSoup = turtleSoup && room.turtle_soup_mode === "player_host";
    const playerHostedTq = twentyQ && room.game?.mode === "player_host";
    document.getElementById("humanScoreLabel").textContent = drawGuess
      ? "猜中"
      : turtleSoup
      ? (playerHostedSoup ? "玩家" : "解开")
      : twentyQ
      ? (playerHostedTq ? "玩家" : "猜中")
      : mastermind
      ? "破译"
      : truthOrDare
      ? "你打卡"
      : (v7CoopGame || v13CoopGame || v15CoopGame || v20CoopGame)
      ? "协作胜"
      : isMultiParty
      ? "真人胜"
      : "玩家";
    document.getElementById("drawScoreLabel").textContent = drawGuess
      ? "总轮数"
      : (turtleSoup || twentyQ)
      ? "总题数"
      : truthOrDare
      ? "总场数"
      : (pigDice || liarsDice || battleship || v5DuelGame || v7CoopGame || isMultiParty)
      ? "总局数"
      : "平局";
    document.getElementById("botScoreLabel").textContent = drawGuess
      ? "未猜中"
      : turtleSoup
      ? (playerHostedSoup ? `${bName} 猜中` : "放弃")
      : twentyQ
      ? (playerHostedTq ? `${bName} 猜中` : "放弃")
      : truthOrDare
      ? `${bName} 打卡`
      : (v7CoopGame || v13CoopGame || v15CoopGame || v20CoopGame)
      ? "惜败"
      : isMultiParty
      ? "AI 胜"
      : bName;
    if (turtleSoup || pigDice || drawGuess || twentyQ || liarsDice || battleship || v5DuelGame || truthOrDare || v7CoopGame || isMultiParty) {
      document.getElementById("drawScore").textContent = room.score?.games ?? 0;
    }

    renderSeat();
    renderPeople();
    guestBots?.syncRoom?.(room);
    const inviteBotBtn = document.getElementById("inviteBotBtn");
    if (inviteBotBtn) {
      const canInviteBots = Boolean(room && room.status !== "closed" && room.guest_bots_enabled !== false);
      inviteBotBtn.hidden = !canInviteBots;
      if (!canInviteBots) guestBots?.closeDialog?.();
    }
    renderMessages();
    renderTurtleSoup();
    renderPigDice();
    renderBlackjack();
    renderDrawGuess();
    v4Games?.renderLiarsDice();
    v4Games?.renderBattleship();
    v4Games?.renderMastermind();
    v4Games?.renderTwentyQuestions();
    v5Games?.renderFateRoulette();
    v5Games?.renderLudo();
    v5Games?.renderLiarsBar();
    v5Games?.renderOldMaid();
    v5Games?.renderCustomBoard();
    v5Games?.renderTruthOrDare();
    v7Games?.renderHanabi();
    v7Games?.renderBombDefusal();
    v7Games?.renderBossRaid();
    v7Games?.renderCoopMinesweeper();
    v7Games?.renderCodenamesDuet();
    v7Games?.renderTheMind();
    v9Games?.renderLaserChess();
    v9Games?.renderAzul();
    v9Games?.renderChainReaction();
    v9Games?.renderTsuro();
    v9Games?.renderPeggle();
    v10Games?.render();
    if (v13Stage) v13Stage.hidden = !V13_GAMES.includes(room.game_type);
    if (V13_GAMES_A.includes(room.game_type)) {
      v13GamesB?.render?.(room);
      v13GamesA?.render?.(room);
    } else if (V13_GAMES_B.includes(room.game_type)) {
      v13GamesA?.render?.(room);
      v13GamesB?.render?.(room);
    } else {
      v13GamesA?.render?.(room);
      v13GamesB?.render?.(room);
    }
    if (v15Stage) v15Stage.hidden = !V15_GAMES.includes(room.game_type);
    if (V15_A_GAMES.includes(room.game_type)) {
      v15GamesB?.render?.(room);
      v15GamesC?.render?.(room);
      v15GamesA?.render?.(room);
    } else if (V15_B_GAMES.includes(room.game_type)) {
      v15GamesA?.render?.(room);
      v15GamesC?.render?.(room);
      v15GamesB?.render?.(room);
    } else if (V15_C_GAMES.includes(room.game_type)) {
      v15GamesA?.render?.(room);
      v15GamesB?.render?.(room);
      v15GamesC?.render?.(room);
    } else {
      v15GamesA?.render?.(room);
      v15GamesB?.render?.(room);
      v15GamesC?.render?.(room);
    }
    renderV20Stage();
    v4Features?.syncReplayUi();
    v4Features?.syncMatchCardTrigger();
    v4Features?.checkNewBadges(room);
    renderBoardHud();
    syncGomokuTray();
    drawBoard();
    animateBoardChange();
    renderTurn();
  }

  function renderSeat() {
    const badge = document.getElementById("seatBadge");
    const action = document.getElementById("seatAction");
    const leaveSeatBtn = document.getElementById("leaveSeatBtn");
    const note = document.getElementById("seatNote");
    const identityChallenge = document.getElementById("identityChallenge");
    const identityToken = document.getElementById("identityToken");
    const identityTokenNote = document.getElementById("identityTokenNote");
    const rememberOption = document.getElementById("rememberIdentityOption");
    const rememberInput = document.getElementById("rememberIdentity");
    const trustedStatus = document.getElementById("trustedIdentityStatus");
    const trustedText = document.getElementById("trustedIdentityText");
    const forgetIdentity = document.getElementById("forgetIdentity");
    const sideChoice = document.getElementById("sideChoice");

    badge.textContent = room.is_player ? "玩家席" : "观众席";
    badge.className = `seat-badge ${room.is_player ? "player" : ""}`;
    const openingSideSwitchable = canSwitchOpeningSide(room);
    sideChoice.hidden = ["turtle_soup", "pig_dice", "draw_guess", "blackjack"].includes(room.game_type)
      || !isClassicSideGame(room.game_type)
      || !(["waiting", "setup", "finished"].includes(room.status) || openingSideSwitchable);
    document.querySelectorAll("[data-side]").forEach((btn) => {
      btn.disabled = busy;
    });
    if (openingSideSwitchable && !busy) {
      const liveSide = currentRoomSideValue(room);
      if (liveSide && selectedSide !== liveSide) {
        applySelectedSide(liveSide);
      }
    }
    action.hidden = false;
    action.disabled = busy;
    if (leaveSeatBtn) {
      leaveSeatBtn.hidden = !room.can_leave_seat;
      leaveSeatBtn.disabled = busy;
    }
    const identityRequired = !room.admin_room && !room.player_confirmed;
    identityChallenge.hidden = !identityRequired;
    rememberOption.hidden = !(identityRequired && room.trusted_browser_available);
    rememberInput.checked = rememberIdentity();
    trustedStatus.hidden = !(room.trusted_browser_available && room.player_confirmed);
    if (!trustedStatus.hidden) {
      trustedText.textContent = room.trusted_browser_active
        ? "此浏览器已记住你的身份"
        : "身份仅在当前房间有效";
      forgetIdentity.hidden = !room.trusted_browser_active;
    }
    if (identityRequired) {
      identityToken.textContent = room.identity_token || "--------";
      identityTokenNote.textContent = room.identity_token
        ? (room.source === "group" ? "请在原群聊中 @Bot 直接发送令牌，或发送：" : "请在原私聊中发送令牌，或发送：")
          + "绑定玩家 " + room.identity_token
        : "令牌已过期，刷新页面后重新获取";
    }

    let nextActionSpec = null;
    if (!room.is_player && room.admin_room) {
      nextActionSpec = ["clock-3", "等待管理员安排"];
      action.disabled = true;
      note.textContent = "管理员将在游戏管理台绑定玩家序号与 QQ。";
    } else if (!room.is_player) {
      const capacity = Number(room.player_capacity || 1);
      const full = capacity > 0 && (room.player_numbers || []).length >= capacity;
      const canTakeover = Boolean(room.can_takeover_seat);
      const takeoverMode = canTakeover && (
        Boolean(room.player_offline)
        || room.status === "active"
        || room.status === "paused"
      );
      nextActionSpec = takeoverMode
        ? ["user-check", "接管玩家席"]
        : ["log-in", "加入对局"];
      action.disabled = busy || identityRequired || (full && !canTakeover);
      note.textContent = identityRequired
        ? "请先用页面令牌在 QQ 中绑定身份。"
        : room.player_offline && canTakeover
        ? "原玩家已离线，点击上方即可接管玩家席继续游玩。"
        : takeoverMode
        ? "当前玩家席空缺，点击上方即可接管当前对局。"
        : full
        ? "玩家席已满，可在下方「房间成员」向席内玩家申请交换。"
        : room.multiplayer_enabled
        ? `玩家席 ${room.player_numbers?.length || 0} / ${capacity || "不限"}，加入后即可同台游玩。`
        : room.player_number ? `${room.player_number} 号正在玩家席。` : "第一个加入玩家席的人开始对局。";
    } else if (room.status === "setup") {
      nextActionSpec = room.game_type === "turtle_soup"
        ? room.turtle_soup_mode === "player_host"
          ? ["message-circle-question", "开始让 Bot 猜"]
          : ["sparkles", "开始出题"]
        : room.game_type === "pig_dice"
        ? ["dice-5", "开始掷骰"]
        : room.game_type === "draw_guess"
        ? ["paintbrush", "开始作画"]
        : room.game_type === "blackjack"
        ? ["spade", "开始发牌"]
        : room.game_type === "liars_dice"
        ? ["dices", "开始摇盅"]
        : room.game_type === "battleship"
        ? ["radar", "部署舰队"]
        : room.game_type === "connect4"
        ? ["grip", "开始落子"]
        : room.game_type === "mastermind"
        ? ["gem", "开启宝库"]
        : room.game_type === "twenty_questions"
        ? ["message-circle-question", "开始 20 问"]
        : room.game_type === "fate_roulette"
        ? ["target", "装填弹巢"]
        : room.game_type === "ludo"
        ? ["plane", "启航飞行棋"]
        : room.game_type === "liars_bar"
        ? ["wine", "进入酒馆"]
        : room.game_type === "old_maid"
        ? ["ghost", "发牌抽鬼"]
        : room.game_type === "custom_board"
        ? ["map", "开启冒险之旅"]
        : room.game_type === "truth_or_dare"
        ? ["heart-handshake", "开启派对问答"]
        : room.game_type === "hanabi"
        ? ["sparkles", "点燃烟花协奏"]
        : room.game_type === "bomb_defusal"
        ? ["bomb", "启动拆弹行动"]
        : room.game_type === "boss_raid"
        ? ["swords", "踏入三层秘境"]
        : room.game_type === "coop_minesweeper"
        ? ["shield", "开始协力排雷"]
        : room.game_type === "codenames_duet"
        ? ["key-round", "展开暗号行动"]
        : room.game_type === "the_mind"
        ? ["brain", "开启心灵感应"]
        : room.game_type === "laser_chess"
        ? ["zap", "启动星镜棋阵"]
        : room.game_type === "azul"
        ? ["gem", "开启琉璃工坊"]
        : room.game_type === "chain_reaction"
        ? ["atom", "启动量子反应"]
        : room.game_type === "tsuro"
        ? ["orbit", "展开星河航图"]
        : room.game_type === "peggle"
        ? ["star", "开启星辉弹射"]
        : V10_GAMES.includes(room.game_type)
        ? ["users", "开始发牌 · 开启派对"]
        : room.game_type === "chess"
        ? ["crown", "开启国际象棋"]
        : room.game_type === "go"
        ? ["circle-dot", "落子迷你围棋"]
        : room.game_type === "hive"
        ? ["hexagon", "开启昆虫棋阵"]
        : room.game_type === "game_2048"
        ? ["grid-2x2", "启动星穹2048"]
        : V13_MULTI_GAMES.includes(room.game_type)
        ? ["users", "入座发牌 · 开启对局"]
        : room.game_type === "planet_merge"
        ? ["globe", "开启行星合成"]
        : room.game_type === "word_connections"
        ? ["link-2", "开启星穹连词"]
        : room.game_type === "starlight_echo"
        ? ["music", "拨响星盘竖琴"]
        : room.game_type === "starlight_rhythm"
        ? ["disc-3", "启动星轨节拍"]
        : room.game_type === "spire_climb"
        ? ["mountain", "踏上星穹爬塔"]
        : room.game_type === "mini_trpg"
        ? ["scroll-text", "启程微跑团冒险"]
        : room.game_type === "starlight_court"
        ? ["scale", "开庭审理奇案"]
        : V15_MULTI_GAMES.includes(room.game_type)
        ? ["users", "入座就绪 · 开启对局"]
        : V20_GAME_META[room.game_type]
        ? [V20_GAME_META[room.game_type].icon || "play", V20_GAME_META[room.game_type].startLabel || "开启对局"]
        : ["play", "开始新一局"];
      note.textContent = (
        V10_GAMES.includes(room.game_type)
        || V13_MULTI_GAMES.includes(room.game_type)
        || V15_MULTI_GAMES.includes(room.game_type)
        || V20_MULTI_GAMES.includes(room.game_type)
      )
        ? "可在左侧大厅调整人数、AI 补位与专属玩法选项，点击即可开局。"
        : (V13_DUEL_GAMES.includes(room.game_type) || V15_DUEL_GAMES.includes(room.game_type) || V20_DUEL_GAMES.includes(room.game_type))
        ? "可在左侧选择模式或规则配置，点击即可开局。"
        : room.player_confirmed ? "身份已确认，点击即可开局。" : "身份尚未通过 QQ 确认，暂不允许进入玩家席。";
    } else if (room.status === "finished") {
      nextActionSpec = room.game_type === "turtle_soup"
        ? ["rotate-ccw", room.turtle_soup_mode === "player_host" ? "申请再出一题" : "申请再来一道"]
        : room.game_type === "twenty_questions"
        ? ["rotate-ccw", "申请再来一题"]
        : ["rotate-ccw", "申请再来一局"];
      note.textContent = isClassicSideGame(room.game_type)
        ? `${botDisplayName()} 会结合当前人格决定是否接受；上方可先切换下局先后手。`
        : `${botDisplayName()} 会结合当前人格决定是否接受。`;
    } else if (room.status === "rematch_pending") {
      nextActionSpec = ["loader-circle", "等待 Bot 回应"];
      action.disabled = true;
      note.textContent = "";
    } else {
      action.hidden = true;
      note.textContent = openingSideSwitchable
        ? "尚未落子，点击上方可立刻切换先后手（选 Bot 先手将由 Bot 立刻先落子）。"
        : room.player_confirmed ? "身份已确认，祝你对局愉快。" : "请先在 QQ 中绑定页面令牌。";
    }

    if (nextActionSpec) {
      const nextKey = `${nextActionSpec[0]}|${nextActionSpec[1]}`;
      if (nextKey !== lastSeatActionMarkup) {
        lastSeatActionMarkup = nextKey;
        const iconEl = document.createElement("i");
        iconEl.setAttribute("data-lucide", nextActionSpec[0]);
        const spanEl = document.createElement("span");
        spanEl.textContent = nextActionSpec[1];
        action.replaceChildren(iconEl, spanEl);
        icons();
      }
    }
  }

  function createGuestBotBadge(entry) {
    if (!entry) return null;
    const fromModule = guestBots?.renderGuestBadge?.(entry);
    if (fromModule) return fromModule;
    const kind = String(entry.bot_kind || "").trim().toLowerCase();
    const isExternal = kind === "external";
    const badge = document.createElement("span");
    badge.className = `gb-badge ${isExternal ? "is-external" : "is-local"}`;
    badge.textContent = isExternal ? "🤖 外部Bot" : "✦ 客座AI";
    const modelLabel = String(entry.bot_model_label || "").trim();
    badge.title = isExternal
      ? (modelLabel ? `外部联机 Bot · ${modelLabel}` : "外部跨实例联机 Bot")
      : (modelLabel ? `同机多模型 AI · ${modelLabel}` : "同机多模型 AI 嘉宾");
    badge.setAttribute("data-bot-kind", isExternal ? "external" : "local_guest");
    return badge;
  }

  function renderPeople() {
    const visitors = Array.isArray(room.visitors) ? room.visitors : [];
    document.getElementById("peopleCount").textContent = `${visitors.length} 人`;
    const incomingSwaps = Array.isArray(room.incoming_swap_requests) ? room.incoming_swap_requests : [];
    incomingSwaps.forEach((swap) => {
      if (swap?.request_id && !seenIncomingSwapIds.has(swap.request_id)) {
        seenIncomingSwapIds.add(swap.request_id);
        const who = swap.requester_name ? `${swap.requester_name}（${swap.requester_number}号）` : `${swap.requester_number}号`;
        showToast(`${who} 申请与你交换玩家席，可在「房间成员」中处理`);
      }
    });
    const key = JSON.stringify({
      v: visitors,
      isPlayer: room.is_player,
      me: room.visitor_number,
      confirmed: room.player_confirmed,
      canSwap: Boolean(room.can_request_swap),
      admin: Boolean(room.admin_room),
      inSwaps: incomingSwaps,
      outSwap: Boolean(room.outgoing_swap_request),
      cooling: Number(room.swap_cooldown_until || 0) > currentServerSeconds(),
    });
    if (key === lastPeopleKey) return;
    lastPeopleKey = key;

    const list = document.getElementById("peopleList");
    list.replaceChildren();
    visitors.forEach((visitor) => {
      const chip = document.createElement("span");
      const isOfflinePlayer = visitor.is_player && !visitor.online;
      chip.className = `person-chip ${visitor.online ? "online" : "offline"} ${visitor.is_player ? "player" : ""} ${visitor.is_current_player ? "current-turn" : ""} ${visitor.is_bot_guest ? "guest-bot" : ""}`.trim();
      const label = visitor.display_name ? `${visitor.display_name}（${visitor.number}号）` : `${visitor.number}号`;
      const mainText = document.createElement("span");
      mainText.textContent = `${label}${visitor.is_player ? " · 玩家" : ""}`;
      chip.appendChild(mainText);
      if (visitor.is_bot_guest) {
        const guestBadge = createGuestBotBadge(visitor);
        if (guestBadge) chip.appendChild(guestBadge);
      }
      if (isOfflinePlayer) {
        const offTag = document.createElement("span");
        offTag.className = "person-offline-tag";
        offTag.textContent = visitor.departed ? "已离线" : "离线";
        chip.appendChild(offTag);
      }
      if (room.can_request_swap && !room.is_player && visitor.is_player) {
        const canDirectTakeover = !room.admin_room && Boolean(visitor.departed);
        const requestBtn = document.createElement("button");
        requestBtn.type = "button";
        requestBtn.textContent = canDirectTakeover ? "直接接管" : "申请交换";
        const cooldown = Number(room.swap_cooldown_until || 0);
        const needsBind = !room.admin_room && !room.player_confirmed;
        requestBtn.disabled = needsBind || (
          !canDirectTakeover
          && (Boolean(room.outgoing_swap_request) || (cooldown && cooldown > currentServerSeconds()))
        );
        requestBtn.addEventListener("click", () => requestSeatSwap(visitor.number));
        chip.appendChild(requestBtn);
      }
      if (visitor.number === room.visitor_number && room.is_player) {
        incomingSwaps.forEach((swap) => {
          const who = swap.requester_name ? `${swap.requester_name}(${swap.requester_number}号)` : `${swap.requester_number}号`;
          const accept = document.createElement("button");
          accept.type = "button";
          accept.textContent = `${who}申请，接受`;
          accept.addEventListener("click", () => respondSeatSwap(swap.request_id, true));
          chip.appendChild(accept);
          const decline = document.createElement("button");
          decline.type = "button";
          decline.textContent = "拒绝";
          decline.addEventListener("click", () => respondSeatSwap(swap.request_id, false));
          chip.appendChild(decline);
        });
      }
      list.appendChild(chip);
    });
  }

  async function requestSeatSwap(targetNumber) {
    if (busy || room?.is_player) return;
    busy = true;
    try {
      const data = await request("POST", "seat/swap/request", {
        visitor_token: visitorToken,
        target_number: targetNumber,
      });
      setRoom(data.room);
      showToast(data.immediate ? "原玩家已离线，已为你直接接管玩家席！" : "交换申请已发送，等待对方确认");
    } catch (error) {
      showToast(error?.message || "无法发送交换申请");
    } finally {
      busy = false;
      render();
    }
  }

  async function leaveSeat() {
    if (busy || !room?.is_player) return;
    busy = true;
    renderSeat();
    try {
      const data = await request("POST", "seat/leave", {
        visitor_token: visitorToken,
      });
      setRoom(data.room);
      showToast("已让出玩家席，退回观众席");
    } catch (error) {
      showToast(error?.message || "暂时无法让出玩家席");
    } finally {
      busy = false;
      render();
    }
  }

  async function respondSeatSwap(requestId, accepted) {
    if (busy || !room?.is_player) return;
    busy = true;
    try {
      const data = await request("POST", "seat/swap/respond", {
        visitor_token: visitorToken,
        request_id: requestId,
        accepted,
      });
      setRoom(data.room);
      showToast(accepted ? "席位已交换" : "已拒绝交换申请");
    } catch (error) {
      showToast(error?.message || "无法处理交换申请");
    } finally {
      busy = false;
      render();
    }
  }

  async function forgetTrustedIdentity() {
    if (busy || !room?.trusted_browser_active) return;
    busy = true;
    try {
      const data = await request("POST", "identity/forget", {
        visitor_token: visitorToken,
      });
      setRoom(data.room);
      window.localStorage.setItem(rememberIdentityKey, "0");
      showToast("此浏览器已不再记住身份");
    } catch (error) {
      showToast(error?.message || "无法取消浏览器信任");
    } finally {
      busy = false;
      render();
    }
  }

  function renderMessages() {
    const messages = Array.isArray(room.messages) ? room.messages.slice(-60) : [];
    const bName = botDisplayName();
    const myNum = Number(room.visitor_number || 0);
    const key = `${bName}|${myNum}\n` + messages.map((m) => {
      const rq = m.reply_to ? `${m.reply_to.id || ""}:${m.reply_to.show ? 1 : 0}:${m.reply_to.batch_count || 1}` : "";
      return `${m.id || ""}|${m.role}|${m.speaker_name || ""}|${m.sender_name || ""}|${m.sender_number || ""}|${m.bot_kind || ""}|${m.bot_model_label || ""}|${m.message_type}|${rq}|${m.content}`;
    }).join("\n");
    if (key === lastMessagesKey) return;
    lastMessagesKey = key;

    const list = document.getElementById("messages");
    const wasNearBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 64;
    const previousRenderedMessageId = lastRenderedMessageId;
    list.replaceChildren();
    if (!messages.length) {
      const empty = document.createElement("span");
      empty.className = "empty-message";
      empty.textContent = `房间对话会显示在这里，随时可以和 ${bName} 聊聊局势。`;
      list.appendChild(empty);
      lastRenderedMessageId = 0;
      return;
    }
    messages.forEach((message) => {
      const role = message.role || "system";
      const item = document.createElement("article");
      const messageId = Number(message.id || 0);
      const isNew = messageId > previousRenderedMessageId;
      const isPeer = role === "user" && Boolean(myNum && message.sender_number && Number(message.sender_number) !== myNum);
      item.className = `message ${role}${role === "user" ? (isPeer ? " is-peer" : " is-self") : ""} ${message.message_type || "chat"}${isNew ? " is-new" : ""}`;
      if (messageId > 0) item.dataset.msgId = String(messageId);
      if (role !== "system") {
        const meta = document.createElement("span");
        meta.className = "message-meta";
        if (role === "bot") {
          const botSender = String(message.sender_name || "").trim();
          meta.textContent = botSender || bName;
        } else if (role === "guest_bot") {
          const speaker = String(message.speaker_name || message.sender_name || "").trim()
            || (message.sender_number ? `客座 Bot（${message.sender_number}号）` : "客座 Bot");
          const speakerNode = document.createElement("span");
          speakerNode.className = "gb-speaker-name";
          speakerNode.textContent = speaker;
          meta.appendChild(speakerNode);
          const guestBadge = createGuestBotBadge(message);
          if (guestBadge) meta.appendChild(guestBadge);
          const modelLabel = String(message.bot_model_label || "").trim();
          if (modelLabel) {
            const modelPill = document.createElement("span");
            modelPill.className = "gb-model-tag guide-tag";
            modelPill.textContent = modelLabel;
            meta.appendChild(modelPill);
          }
        } else {
          const sender = String(message.sender_name || "匿名观众");
          meta.textContent = message.sender_number
            ? `${sender}（${message.sender_number}号）`
            : sender;
        }
        item.appendChild(meta);
      }
      if (role === "bot" && message.reply_to && message.reply_to.show) {
        const rq = message.reply_to;
        const quote = document.createElement("button");
        quote.type = "button";
        quote.className = "message-quote";
        const who = rq.sender_number
          ? `${rq.sender_name || "玩家"}（${rq.sender_number}号）`
          : (rq.sender_name || "玩家");
        const batchSuffix = Number(rq.batch_count || 1) > 1 ? ` 等${rq.batch_count}条` : "";
        quote.textContent = `↪ 回复 ${who}${batchSuffix}：${rq.preview || ""}`;
        quote.title = quote.textContent;
        quote.addEventListener("click", () => {
          const targetEl = list.querySelector(`.message[data-msg-id="${Number(rq.id || 0)}"]`);
          if (!targetEl) return;
          targetEl.scrollIntoView({
            behavior: isLiteEffects() ? "auto" : "smooth",
            block: "center",
          });
          pulse(targetEl, "is-quoted-flash", 1200);
        });
        item.appendChild(quote);
      }
      const content = document.createElement("p");
      content.className = "message-content";
      content.textContent = String(message.content || "");
      item.appendChild(content);
      list.appendChild(item);
    });
    if (wasNearBottom || activeRoomView === "chat") list.scrollTop = list.scrollHeight;
    lastRenderedMessageId = latestMessageId(room);
    if (activeRoomView === "chat") lastSeenMessageId = latestMessageId(room);
  }

  /* ========================================================================
     Game 5: 海龟汤 (Turtle Soup) — Atmospheric Mystery Dossier
     ======================================================================== */
  function soupVerdictMeta(entry) {
    if (entry.pending) return { cls: "pending", label: "推理中…" };
    if (entry.kind === "hint") return { cls: "hint", label: "线索提示" };
    if (entry.kind === "answer") return { cls: "answer", label: "真相核验" };
    if (entry.kind === "reverse") {
      return {
        cls: entry.bot_action === "guess" ? "answer" : "partial",
        label: entry.bot_action === "guess" ? "Bot 猜答案" : "Bot 追问",
      };
    }
    const map = {
      yes: { cls: "yes", label: "是" },
      no: { cls: "no", label: "否" },
      partial: { cls: "partial", label: "部分正确" },
      irrelevant: { cls: "irrelevant", label: "无关" },
      compound: { cls: "compound", label: "一次一问" },
    };
    return map[entry.verdict] || { cls: "irrelevant", label: entry.response || "已回复" };
  }

  function disarmSoupGiveUp() {
    window.clearTimeout(soupGiveUpTimer);
    soupGiveUpTimer = 0;
    soupGiveUpArmed = false;
  }

  function resetSoupTransient(clearInput = false) {
    disarmSoupGiveUp();
    soupBusy = false;
    soupBusyLabel = "";
    soupFeedbackState = null;
    soupRoundKey = "";
    if (clearInput) {
      const input = document.getElementById("soupPlayInput");
      if (input) input.value = "";
    }
  }

  function renderTurtleSoup() {
    if (room?.game_type !== "turtle_soup") return;
    const game = room.game;
    const puzzle = game?.puzzle;
    const playerHosted = game?.mode === "player_host" || room.turtle_soup_mode === "player_host";

    const nextRoundKey = `${room.room_id || ""}|${playerHosted ? "player_host" : "bot_host"}|${puzzle?.title || ""}|${Boolean(game?.preparing)}|${room.status === "setup" || room.status === "waiting" ? "idle" : "run"}`;
    if (soupRoundKey && soupRoundKey !== nextRoundKey) {
      disarmSoupGiveUp();
      soupFeedbackState = null;
    }
    soupRoundKey = nextRoundKey;

    document.getElementById("soupModeTag").textContent = playerHosted ? "玩家出题 · Bot 推理" : "Bot 出题 · 协作解谜";
    document.getElementById("soupTitle").textContent = playerHosted
      ? "玩家出题 · Bot 猜"
      : puzzle?.title || "正在准备题目";
    document.getElementById("soupSurface").textContent = playerHosted
      ? "玩家轮流在下方回答栏提供公开线索或回答 Bot 的问题；Bot 不会提前看到隐藏汤底。"
      : puzzle?.surface || (game?.failure_reason ? "Bot 正在重新整理题目。" : "Bot 正在构思一道新的海龟汤。");
    document.getElementById("soupContentLevel").textContent = {
      all_ages: "全年龄", normal: "普通", unrestricted: "不限制",
    }[puzzle?.content_level || game?.content_level] || "普通";

    const modeSwitchDisabled = Boolean(
      !room.is_player || soupBusy || room.status === "active" || room.status === "paused"
    );
    document.querySelectorAll("[data-soup-mode]").forEach((btn) => {
      const targetMode = btn.dataset.soupMode || "bot_host";
      const isCurrent = (playerHosted && targetMode === "player_host") || (!playerHosted && targetMode === "bot_host");
      btn.classList.toggle("is-active", isCurrent);
      btn.disabled = modeSwitchDisabled;
      btn.title = (room.status === "active" || room.status === "paused")
        ? "请先点击回答栏「结束本题」后再切换出题方"
        : (!room.is_player ? "仅玩家席可切换出题方" : "");
    });

    document.getElementById("soupQuestionCount").textContent = game?.question_count ?? 0;
    document.getElementById("soupHintCount").textContent = playerHosted
      ? `${room.player_numbers?.length || 0} 人`
      : `${game?.hints_used ?? 0} / ${game?.hint_limit ?? 0}`;
    document.getElementById("soupAnswerCount").textContent = game?.answer_attempts ?? 0;
    const discovered = Number(game?.discovered_fact_count ?? 0);
    const totalFacts = Number(game?.key_fact_count ?? 0);
    document.getElementById("soupFactCount").textContent = playerHosted
      ? game?.turn_count ?? 0
      : `${discovered} / ${totalFacts}`;

    const progressLabels = document.querySelectorAll(".soup-progress dt");
    if (progressLabels.length === 4) {
      progressLabels[0].textContent = playerHosted ? "Bot 提问" : "提问";
      progressLabels[1].textContent = playerHosted ? "参与玩家" : "提示";
      progressLabels[2].textContent = playerHosted ? "Bot 猜测" : "答案尝试";
      progressLabels[3].textContent = playerHosted ? "公开回合" : "关键事实";
    }

    const factWrap = document.getElementById("soupFactProgress");
    if (!playerHosted && totalFacts > 0) {
      factWrap.hidden = false;
      const pct = Math.max(0, Math.min(100, Math.round((discovered / totalFacts) * 100)));
      document.getElementById("soupFactPercent").textContent = `${pct}%`;
      document.getElementById("soupFactProgressFill").style.width = `${pct}%`;
    } else {
      factWrap.hidden = true;
    }

    updateTurtleSoupCountdown();

    // Multiplayer seats strip
    const playerLabels = Array.isArray(room.player_labels) ? room.player_labels : [];
    const playerNumbers = Array.isArray(room.player_numbers) ? room.player_numbers : [];
    const seatsKey = JSON.stringify({ playerLabels, playerNumbers, current: room.current_player_number });
    if (seatsKey !== lastSoupSeatsKey) {
      lastSoupSeatsKey = seatsKey;
      const seatsEl = document.getElementById("soupSeats");
      seatsEl.replaceChildren();
      if (playerNumbers.length > 1) {
        seatsEl.hidden = false;
        playerNumbers.forEach((num, idx) => {
          const chip = document.createElement("span");
          const isCur = num === room.current_player_number;
          chip.className = `soup-seat-chip ${isCur ? "is-current" : ""}`;
          chip.textContent = (playerLabels[idx] || `${num}号`) + (isCur ? " · 发言中" : "");
          seatsEl.appendChild(chip);
        });
      } else {
        seatsEl.hidden = true;
      }
    }

    const entries = Array.isArray(game?.entries) ? game.entries.slice() : [];
    const historyKey = JSON.stringify({ entries, preparing: Boolean(game?.preparing), playerHosted });
    if (historyKey !== lastSoupHistoryKey) {
      lastSoupHistoryKey = historyKey;
      const history = document.getElementById("soupHistory");
      history.replaceChildren();
      if (!entries.length) {
        lastSoupEntrySignature = "";
        const empty = document.createElement("span");
        empty.className = "soup-empty";
        empty.textContent = game?.preparing
          ? "题目生成并校验后会显示在这里"
          : playerHosted
          ? "还没有公开线索，请在下方回答栏输入你的海龟汤「汤面」开始吧。"
          : "还没有公开问答，请在下方回答栏提出第一个是非问题吧。（右侧聊天栏仅负责闲聊）";
        history.appendChild(empty);
      } else {
        const latestIndex = entries.length - 1;
        const latestEntry = entries[latestIndex] || {};
        const latestSignature = `${latestEntry.kind || ""}|${latestEntry.prompt || ""}|${latestEntry.response || ""}|${Boolean(latestEntry.pending)}`;
        const latestChanged = Boolean(lastSoupEntrySignature && latestSignature && latestSignature !== lastSoupEntrySignature);
        entries.forEach((entry, index) => {
          const verdictMeta = soupVerdictMeta(entry);
          const item = document.createElement("article");
          item.className = `soup-entry ${entry.kind || "question"} verdict-${verdictMeta.cls} ${entry.pending ? "pending" : ""}${latestChanged && index === latestIndex ? " is-latest" : ""}`;

          const prompt = document.createElement("p");
          prompt.className = "prompt";
          prompt.textContent = entry.kind === "reverse"
            ? `${entry.player_number || "?"} 号线索/回答：${entry.prompt || ""}`
            : entry.kind === "hint"
            ? "玩家申请了提示"
            : `${entry.player_number ? `${entry.player_number} 号` : "玩家"}${entry.kind === "answer" ? "猜测" : "提问"}：${entry.prompt || ""}`;

          const responseRow = document.createElement("div");
          responseRow.className = "response-row";

          const badge = document.createElement("span");
          badge.className = `verdict-badge ${verdictMeta.cls}`;
          badge.textContent = verdictMeta.label;
          responseRow.appendChild(badge);

          const detailText = entry.kind === "reverse" && entry.pending
            ? entry.response || "Bot 推理中…"
            : entry.kind === "reverse"
            ? entry.response || ""
            : entry.kind === "question" && entry.verdict && entry.response === verdictMeta.label
            ? ""
            : entry.response || "Bot 判断中…";

          if (detailText) {
            const response = document.createElement("p");
            response.className = "response";
            response.textContent = detailText;
            responseRow.appendChild(response);
          }

          item.append(prompt, responseRow);
          history.appendChild(item);
        });
        lastSoupEntrySignature = latestSignature;
        history.scrollTop = history.scrollHeight;
      }
    }

    const solution = document.getElementById("soupSolution");
    const wasSolutionHidden = solution.hidden;
    const isSolutionVisible = !playerHosted && Boolean(puzzle?.solution);
    solution.hidden = !isSolutionVisible;
    soupStage.classList.toggle("is-revealed", isSolutionVisible);
    document.getElementById("soupSolutionText").textContent = puzzle?.solution || "";

    const keyFacts = Array.isArray(puzzle?.key_facts) ? puzzle.key_facts : [];
    const factsKey = JSON.stringify({ keyFacts, visible: isSolutionVisible });
    if (factsKey !== lastSoupFactsKey) {
      lastSoupFactsKey = factsKey;
      const factList = document.getElementById("soupKeyFacts");
      factList.replaceChildren();
      if (keyFacts.length && isSolutionVisible) {
        factList.hidden = false;
        keyFacts.forEach((fact, idx) => {
          const li = document.createElement("li");
          li.textContent = `${idx + 1}. ${fact}`;
          factList.appendChild(li);
        });
      } else {
        factList.hidden = true;
      }
    }

    if (wasSolutionHidden && isSolutionVisible) {
      window.requestAnimationFrame(() => {
        if (!solution.hidden) {
          solution.scrollIntoView({
            behavior: isLiteEffects() ? "auto" : "smooth",
            block: "nearest",
          });
        }
      });
    }

    // Dedicated Answer Bar (回答栏) — strictly separated from right-hand Chat Bar
    const canAct = Boolean(
      room.is_current_player
      && room.status === "active"
      && game
      && game.phase === "ready"
      && !game.finished
      && !game.processing
      && !soupBusy
    );
    if (!canAct && soupGiveUpArmed) {
      disarmSoupGiveUp();
    }

    const bName = botDisplayName();
    const dockHeading = document.getElementById("soupDockHeading");
    const dockStatus = document.getElementById("soupDockStatus");
    const feedbackEl = document.getElementById("soupFeedback");
    const quickBar = document.getElementById("soupQuickReplies");
    const playInput = document.getElementById("soupPlayInput");
    const botPrimary = document.getElementById("soupBotHostPrimary");
    const playerPrimary = document.getElementById("soupPlayerHostPrimary");
    const askBtn = document.getElementById("soupAskBtn");
    const guessBtn = document.getElementById("soupGuessBtn");
    const reverseBtn = document.getElementById("soupReverseBtn");
    const reverseLabel = document.getElementById("soupReverseLabel");
    const correctBtn = document.getElementById("soupCorrectBtn");
    const hintBtn = document.getElementById("soupHintBtn");
    const hintLabel = document.getElementById("soupHintLabel");
    const giveUpBtn = document.getElementById("soupGiveUpBtn");
    const giveUpLabel = document.getElementById("soupGiveUpLabel");

    if (dockHeading) {
      dockHeading.textContent = playerHosted ? "出题回答栏" : "推理回答栏";
    }
    if (dockStatus) {
      let statusText = "右侧聊天栏仅负责闲聊";
      let busyMark = false;
      if (soupBusy) {
        statusText = soupBusyLabel || `${bName} 处理中…`;
        busyMark = true;
      } else if (game?.preparing) {
        statusText = `${bName} 正在构思并校验题目…`;
        busyMark = true;
      } else if (game?.processing) {
        statusText = `${bName} 正在核对线索…`;
        busyMark = true;
      } else if (room.status === "finished" || game?.finished) {
        statusText = "本题已结案，可申请再来一道或在右侧复盘闲聊";
      } else if (room.status === "paused") {
        statusText = "当前对局已暂停";
      } else if (room.status === "waiting" || room.status === "setup") {
        statusText = "请先加入对局并开始新一局";
      } else if (!room.is_player) {
        statusText = "观众席仅可观战或去右侧闲聊";
      } else if (!room.is_current_player) {
        const curName = room.current_player_name
          ? `${room.current_player_name}（${room.current_player_number}号）`
          : `${room.current_player_number || "?"}号玩家`;
        statusText = `等待 ${curName} 在回答栏发言`;
      }
      dockStatus.textContent = statusText;
      dockStatus.classList.toggle("is-busy", busyMark);
    }

    if (feedbackEl) {
      if (soupFeedbackState?.text) {
        feedbackEl.hidden = false;
        feedbackEl.className = `soup-feedback tone-${soupFeedbackState.tone || "info"}`;
        feedbackEl.textContent = soupFeedbackState.text;
      } else {
        feedbackEl.hidden = true;
      }
    }

    if (botPrimary) botPrimary.hidden = playerHosted;
    if (playerPrimary) playerPrimary.hidden = !playerHosted;
    if (hintBtn) hintBtn.hidden = playerHosted;

    const turnCount = Number(game?.turn_count || 0);
    if (quickBar) {
      quickBar.hidden = !playerHosted || turnCount <= 0;
      quickBar.querySelectorAll("[data-soup-quick]").forEach((btn) => {
        btn.disabled = !canAct;
      });
    }

    if (playInput) {
      playInput.disabled = !canAct;
      playInput.placeholder = playerHosted
        ? (turnCount <= 0
          ? `先输入你的海龟汤「汤面」，让 ${bName} 开始推理（Enter 发送）…`
          : `回复 ${bName} 的提问或补充公开线索（Enter 发送）…`)
        : "输入是非问题（Enter 提问），或写下完整推理后点击「猜测汤底」…";
    }

    if (askBtn) askBtn.disabled = !canAct;
    if (guessBtn) guessBtn.disabled = !canAct;

    if (reverseBtn) reverseBtn.disabled = !canAct;
    if (reverseLabel) reverseLabel.textContent = turnCount <= 0 ? "发送汤面" : "发送回复";
    const canConfirmCorrect = canAct && game?.last_bot_action === "guess";
    if (correctBtn) {
      correctBtn.disabled = !canConfirmCorrect;
      correctBtn.title = canConfirmCorrect
        ? `确认 ${bName} 已猜中真相并结案`
        : `等 ${bName} 发起正式猜测后可点此确认`;
    }

    const hintsUsed = Number(game?.hints_used || 0);
    const hintLimit = Number(game?.hint_limit || 0);
    if (hintLabel) {
      hintLabel.textContent = hintLimit > 0
        ? `要提示 (${hintsUsed}/${hintLimit})`
        : "暂无提示";
    }
    if (hintBtn) {
      hintBtn.disabled = !canAct || hintLimit <= 0 || hintsUsed >= hintLimit;
    }

    if (giveUpBtn) {
      giveUpBtn.disabled = !canAct;
      giveUpBtn.classList.toggle("is-armed", Boolean(canAct && soupGiveUpArmed));
    }
    if (giveUpLabel) {
      giveUpLabel.textContent = canAct && soupGiveUpArmed
        ? (playerHosted ? "再次点击确认结束" : "再次点击确认看汤底")
        : "结束本题";
    }
  }

  function updateTurtleSoupCountdown() {
    if (room?.game_type !== "turtle_soup") return;
    const turn = document.getElementById("soupTurn");
    const barWrap = document.getElementById("soupTurnBar");
    const barFill = document.getElementById("soupTurnBarFill");
    const deadline = Number(room.turn_deadline || 0);
    const timeout = Number(room.turn_timeout_seconds || 60);
    const remaining = deadline ? Math.max(0, Math.ceil(deadline - currentServerSeconds())) : 0;
    const currentPlayerLabel = room.current_player_name
      ? `${room.current_player_name}（${room.current_player_number}号）`
      : (room.current_player_number ? `${room.current_player_number}号` : "未知玩家");
    turn.textContent = room.current_player_number
      ? `当前轮到 ${currentPlayerLabel}${remaining ? ` · 剩余 ${remaining} 秒` : ""}${room.is_current_player ? " · 轮到你" : ""}`
      : "等待玩家加入";
    if (deadline && timeout > 0 && room.status === "active" && !room.game?.finished) {
      const exactRem = Math.max(0, deadline - currentServerSeconds());
      const ratio = Math.max(0, Math.min(100, (exactRem / timeout) * 100));
      barWrap.hidden = false;
      barFill.style.width = `${ratio}%`;
      barFill.classList.toggle("urgent", exactRem <= 12);
    } else {
      barWrap.hidden = true;
    }
  }

  /* ========================================================================
     Game 6: 贪心骰子 (Pig Dice) — Racing Progress, Zero-Jitter 3D Die & Staged Replay
     ======================================================================== */
  const PIG_DIE_PIPS = {
    1: ["p-center"],
    2: ["p-tl", "p-br"],
    3: ["p-tl", "p-center", "p-br"],
    4: ["p-tl", "p-tr", "p-bl", "p-br"],
    5: ["p-tl", "p-tr", "p-center", "p-bl", "p-br"],
    6: ["p-tl", "p-tr", "p-ml", "p-mr", "p-bl", "p-br"],
  };

  function renderFlatDieFace(value, isBust = false) {
    const flat = document.getElementById("diceFlatFace");
    if (!flat) return;
    flat.className = `dice-flat-face${isBust ? " is-bust" : ""}${!value ? " is-waiting" : ""}`;
    flat.replaceChildren();
    const pips = PIG_DIE_PIPS[value] || [];
    if (!pips.length) {
      const mark = document.createElement("span");
      mark.className = "dice-flat-wait";
      mark.textContent = "?";
      flat.appendChild(mark);
      return;
    }
    pips.forEach((pos) => {
      const pip = document.createElement("i");
      pip.className = `pip ${pos}${value === 1 ? " pip-ruby" : ""}`;
      flat.appendChild(pip);
    });
  }

  function resetPigDicePlayback() {
    window.clearTimeout(dicePlaybackTimer);
    window.clearTimeout(diceAnimTimer);
    dicePlaybackTimer = 0;
    diceAnimTimer = 0;
    dicePlaybackQueue = [];
    dicePlaybackActive = false;
    dicePlaybackStep = null;
    diceEnqueuedSeq = 0;
    renderedDiceSequence = 0;
    diceLastRolledValue = 0;
  }

  function triggerPigDiceStepFx(ev) {
    const cube = document.getElementById("diceCube");
    const rig = document.getElementById("diceTumbleRig");
    const spin = document.getElementById("diceSpinShell");
    const shadow = document.getElementById("diceShadow");
    const burst = document.getElementById("diceBurstRing");
    const table = document.getElementById("diceTable");
    if (!cube || !table) return;

    window.clearTimeout(diceAnimTimer);
    const val = Number(ev?.value || 0);
    if (val >= 1 && val <= 6) {
      diceLastRolledValue = val;
    }
    const faceVal = val >= 1 && val <= 6 ? val : diceLastRolledValue;
    const isBust = ev?.action === "bust";
    const isBank = ev?.action === "hold" || ev?.action === "win";

    cube.classList.remove("waiting", "is-bust", "is-face-1", "is-face-2", "is-face-3", "is-face-4", "is-face-5", "is-face-6");
    if (faceVal >= 1 && faceVal <= 6) {
      cube.classList.add(`is-face-${faceVal}`);
    } else {
      cube.classList.add("waiting");
    }
    if (isBust) cube.classList.add("is-bust");
    cube.setAttribute("aria-label", faceVal ? `骰子点数 ${faceVal}` : "尚未掷骰");
    renderFlatDieFace(faceVal, isBust);

    rig?.classList.remove("is-hop-a", "is-hop-b", "is-bust");
    shadow?.classList.remove("is-airborne-a", "is-airborne-b");
    burst?.classList.remove("is-bust-burst", "is-bank-burst");
    table.classList.remove("is-bust", "is-banked");

    if (isBust) {
      table.classList.add("is-bust");
      SoundFX.bust();
      if (!isLiteEffects()) {
        diceRollParity = 1 - diceRollParity;
        if (spin) {
          spin.classList.toggle("spin-odd", diceRollParity === 1);
          spin.classList.toggle("spin-even", diceRollParity === 0);
        }
        void rig?.offsetWidth;
        rig?.classList.add("is-bust");
        burst?.classList.add("is-bust-burst");
      }
      diceAnimTimer = window.setTimeout(() => {
        cube.classList.remove("is-bust");
        rig?.classList.remove("is-bust");
        burst?.classList.remove("is-bust-burst");
        table.classList.remove("is-bust");
      }, 760);
    } else if (isBank) {
      table.classList.add("is-banked");
      SoundFX.win();
      if (!isLiteEffects()) {
        void burst?.offsetWidth;
        burst?.classList.add("is-bank-burst");
      }
      diceAnimTimer = window.setTimeout(() => {
        burst?.classList.remove("is-bank-burst");
        table.classList.remove("is-banked");
      }, 720);
    } else if (ev?.action === "roll") {
      SoundFX.dice();
      if (!isLiteEffects()) {
        diceRollParity = 1 - diceRollParity;
        diceHopParity = 1 - diceHopParity;
        if (spin) {
          spin.classList.toggle("spin-odd", diceRollParity === 1);
          spin.classList.toggle("spin-even", diceRollParity === 0);
        }
        void rig?.offsetWidth;
        rig?.classList.add(diceHopParity ? "is-hop-a" : "is-hop-b");
        shadow?.classList.add(diceHopParity ? "is-airborne-a" : "is-airborne-b");
        diceAnimTimer = window.setTimeout(() => {
          rig?.classList.remove("is-hop-a", "is-hop-b");
          shadow?.classList.remove("is-airborne-a", "is-airborne-b");
        }, 680);
      }
    }
  }

  function advancePigDicePlayback() {
    if (!room || room.game_type !== "pig_dice" || !room.game) {
      resetPigDicePlayback();
      return;
    }
    if (!dicePlaybackQueue.length) {
      dicePlaybackActive = false;
      dicePlaybackStep = null;
      dicePlaybackTimer = 0;
      renderPigDice();
      renderTurn();
      if (room.game.finished) {
        detectOutcomeCelebration({ game_type: "pig_dice", game: { finished: false } }, room);
      }
      return;
    }
    const ev = dicePlaybackQueue.shift();
    dicePlaybackActive = true;
    dicePlaybackStep = ev;
    renderedDiceSequence = Math.max(renderedDiceSequence, Number(ev.sequence || 0));
    triggerPigDiceStepFx(ev);
    pulse(document.querySelector(".dice-table"), "dice-action", 500);
    renderPigDice();
    renderTurn();

    const isBot = ev.actor === "bot";
    const isTerminalBeat = ev.action === "bust" || ev.action === "hold" || ev.action === "win";
    const beatMs = isLiteEffects()
      ? 240
      : isBot
      ? (isTerminalBeat ? 980 : 860)
      : (isTerminalBeat ? 740 : 520);
    window.clearTimeout(dicePlaybackTimer);
    dicePlaybackTimer = window.setTimeout(advancePigDicePlayback, beatMs);
  }

  function enqueuePigDiceEvents(oldRoom, nextRoom) {
    const nextGame = nextRoom?.game;
    if (!nextGame) {
      resetPigDicePlayback();
      return;
    }
    const actionCount = Number(nextGame.action_count || 0);
    const history = Array.isArray(nextGame.history) ? nextGame.history : [];

    // New game reset detection
    if (actionCount < diceEnqueuedSeq) {
      resetPigDicePlayback();
    }

    // Initial page load into an already-progressed match: snap without replaying stale history
    if (!oldRoom && diceEnqueuedSeq === 0 && actionCount > 0) {
      diceEnqueuedSeq = actionCount;
      renderedDiceSequence = actionCount;
      const lastRollEv = [...history].reverse().find((h) => Number(h?.value || 0) >= 1 && Number(h?.value || 0) <= 6);
      diceLastRolledValue = Number(nextGame.last_roll || lastRollEv?.value || 0);
      return;
    }

    const unseen = history
      .filter((ev) => Number(ev?.sequence || 0) > diceEnqueuedSeq)
      .sort((a, b) => Number(a.sequence || 0) - Number(b.sequence || 0));

    if (!unseen.length) {
      if (actionCount > diceEnqueuedSeq) {
        diceEnqueuedSeq = actionCount;
      }
      return;
    }

    if (isLiteEffects()) {
      const latest = unseen[unseen.length - 1];
      diceEnqueuedSeq = Math.max(diceEnqueuedSeq, Number(latest.sequence || actionCount));
      renderedDiceSequence = diceEnqueuedSeq;
      const lastRollEv = [...unseen].reverse().find((h) => Number(h?.value || 0) >= 1 && Number(h?.value || 0) <= 6);
      if (lastRollEv) diceLastRolledValue = Number(lastRollEv.value);
      triggerPigDiceStepFx(latest);
      return;
    }

    unseen.forEach((ev) => {
      diceEnqueuedSeq = Math.max(diceEnqueuedSeq, Number(ev.sequence || 0));
      dicePlaybackQueue.push(ev);
    });
    if (!dicePlaybackActive) {
      // Defer 1 microtask so `room = nextRoom` is committed before rendering the first queued beat
      window.setTimeout(() => {
        if (!dicePlaybackActive && dicePlaybackQueue.length) advancePigDicePlayback();
      }, 0);
    }
  }

  function renderPigDice() {
    if (room?.game_type !== "pig_dice") return;
    const game = room.game;
    const bName = botDisplayName();
    if (!game) {
      resetPigDicePlayback();
    }

    const step = dicePlaybackActive ? dicePlaybackStep : null;
    const target = Math.max(1, Number(game?.target_score ?? 50));
    const humanScore = Number(step ? step.human_score : (game?.human_score ?? 0));
    const botScore = Number(step ? step.bot_score : (game?.bot_score ?? 0));
    const turnTotal = Number(step ? step.turn_total : (game?.turn_total ?? 0));
    const turnRolls = Number(step ? step.turn_rolls : (game?.turn_rolls ?? 0));
    const displayFinished = step ? Boolean(step.finished) : Boolean(game?.finished);
    const displayWinner = step ? (step.winner || null) : (game?.winner || null);
    const displayTurn = step
      ? (step.next_turn || (step.action === "roll" ? step.actor : (step.actor === "human" ? "bot" : "human")))
      : (game?.turn || "human");
    const potOwner = step ? step.actor : displayTurn;

    document.getElementById("diceTarget").textContent = target;
    document.getElementById("diceHumanScore").textContent = humanScore;
    document.getElementById("diceBotScore").textContent = botScore;
    document.getElementById("diceTurnTotal").textContent = turnTotal;
    document.getElementById("diceTurnRolls").textContent = turnRolls > 0
      ? `本回合已连掷 ${turnRolls} 次`
      : (displayFinished ? "本局已结束" : "准备掷骰");
    document.getElementById("dicePotCard").classList.toggle("is-hot", turnTotal >= 12);

    // Update dual race bars with live pending preview segment
    const humanPct = Math.min(100, (humanScore / target) * 100);
    const botPct = Math.min(100, (botScore / target) * 100);
    const humanPreviewPct = potOwner === "human" && !displayFinished
      ? Math.min(100, ((humanScore + turnTotal) / target) * 100)
      : humanPct;
    const botPreviewPct = potOwner === "bot" && !displayFinished
      ? Math.min(100, ((botScore + turnTotal) / target) * 100)
      : botPct;

    document.getElementById("diceHumanBar").style.width = `${humanPct}%`;
    document.getElementById("diceHumanPreview").style.width = `${humanPreviewPct}%`;
    document.getElementById("diceBotBar").style.width = `${botPct}%`;
    document.getElementById("diceBotPreview").style.width = `${botPreviewPct}%`;

    document.getElementById("diceRisk").textContent = `${bName} 风格：${{
      cautious: "稳健", balanced: "均衡", bold: "大胆",
    }[game?.risk_style] || "均衡"}`;

    // Sync idle die face ONLY when not mid-animation (never clobber active tumble/bust!)
    if (!dicePlaybackActive) {
      const cube = document.getElementById("diceCube");
      const rawVal = Number(game?.last_roll || 0);
      if (rawVal >= 1 && rawVal <= 6) diceLastRolledValue = rawVal;
      const showVal = diceLastRolledValue;
      if (cube) {
        const keepBust = cube.classList.contains("is-bust");
        cube.classList.remove("waiting", "is-face-1", "is-face-2", "is-face-3", "is-face-4", "is-face-5", "is-face-6");
        if (showVal >= 1 && showVal <= 6) {
          cube.classList.add(`is-face-${showVal}`);
        } else {
          cube.classList.add("waiting");
        }
        if (keepBust) cube.classList.add("is-bust");
        cube.setAttribute("aria-label", showVal ? `骰子点数 ${showVal}` : "尚未掷骰");
      }
      renderFlatDieFace(showVal, Boolean(cube?.classList.contains("is-bust")));
    }

    const diceStageEl = document.getElementById("diceStage");
    if (diceStageEl) {
      diceStageEl.classList.toggle("is-finished", displayFinished);
      diceStageEl.classList.toggle(
        "is-bust",
        step ? step.action === "bust" : Number(game?.last_roll || 0) === 1,
      );
    }

    const actorPill = document.getElementById("diceActorPill");
    if (actorPill) {
      if (step && step.actor === "bot") {
        actorPill.hidden = false;
        actorPill.className = `dice-actor-pill is-bot${step.action === "bust" ? " is-bust" : ""}`;
        actorPill.textContent = step.action === "bust"
          ? `${bName} 爆掉清零`
          : step.action === "hold" || step.action === "win"
          ? `${bName} 收手存分`
          : `${bName} 掷出 ${step.value} 点`;
      } else if (step && step.actor === "human") {
        actorPill.hidden = false;
        actorPill.className = `dice-actor-pill is-human${step.action === "bust" ? " is-bust" : ""}`;
        actorPill.textContent = step.action === "bust"
          ? "掷出 1 点爆掉"
          : step.action === "hold" || step.action === "win"
          ? `稳稳存入 +${step.banked || 0}`
          : `你掷出 ${step.value} 点`;
      } else {
        actorPill.hidden = true;
      }
    }

    const status = document.getElementById("diceStatus");
    const tip = document.getElementById("diceTip");
    if (!game) {
      status.textContent = "等待开局";
      tip.textContent = "掷出 2-6 累积本回合分数；掷出 1 则本回合清零换手。";
    } else if (step) {
      const who = step.actor === "human" ? "你" : bName;
      if (step.action === "roll") {
        status.textContent = `${who}掷出 ${step.value} 点！`;
        tip.textContent = step.actor === "bot"
          ? `${bName} 本回合已累计 ${step.turn_total} 分（连掷 ${step.turn_rolls} 次），正在权衡是否继续…`
          : `本回合已暂存 ${step.turn_total} 分，继续搏一搏还是见好就收？`;
      } else if (step.action === "bust") {
        status.textContent = `${who}掷出 1 点 · 本回合清零！`;
        tip.textContent = `损失暂存的 ${step.lost || 0} 分，攻守互换！`;
      } else if (step.action === "hold") {
        status.textContent = `${who}收手存下 +${step.banked || 0} 分`;
        tip.textContent = step.actor === "bot"
          ? `${bName} 总分来到 ${step.bot_score} 分，轮到你反击！`
          : `你的总分来到 ${step.human_score} 分，接下来看 ${bName} 表演！`;
      } else if (step.action === "win") {
        status.textContent = step.actor === "human" ? "玩家冲线获胜！" : `${bName} 冲线获胜`;
        tip.textContent = `${who}存下 +${step.banked || 0} 分，率先突破 ${target} 分目标！`;
      }
    } else if (displayFinished) {
      status.textContent = displayWinner === "human" ? "玩家获胜！" : `${bName} 获胜`;
      tip.textContent = displayWinner === "human"
        ? `率先突破 ${target} 分目标线，胆识与时机俱佳！`
        : `${bName} 抢先冲线，点击右侧可以申请再来一局。`;
    } else if (room.status === "paused") {
      status.textContent = "对局已暂停";
      tip.textContent = "等待恢复对局。";
    } else if (displayTurn === "human") {
      status.textContent = "轮到你决策";
      tip.textContent = turnTotal > 0
        ? `现在收手可稳拿 +${turnTotal} 分（总计 ${humanScore + turnTotal} 分），或继续掷搏更高分！`
        : "点击「继续掷」开启本回合，看手感如何。";
    } else {
      status.textContent = `${bName} 正在掷骰…`;
      tip.textContent = `留意 ${bName} 本回合累计分数，看它何时收手。`;
    }

    const fullHist = Array.isArray(game?.history) ? game.history : [];
    const visibleHist = step
      ? fullHist.filter((entry) => Number(entry?.sequence || 0) <= Number(step.sequence || 0))
      : fullHist;
    const entries = visibleHist.slice(-10).reverse();
    const histKey = JSON.stringify({ entries, bName });
    if (histKey !== lastDiceHistoryKey) {
      lastDiceHistoryKey = histKey;
      const history = document.getElementById("diceHistory");
      history.replaceChildren();
      if (!entries.length) {
        const empty = document.createElement("p");
        empty.className = "dice-empty";
        empty.textContent = "开局后，每次掷骰和存分都会记录在这里。";
        history.appendChild(empty);
      } else {
        entries.forEach((entry) => {
          const item = document.createElement("div");
          item.className = `dice-event ${entry.actor || "human"} ${entry.action || "roll"}`;
          const actor = entry.actor === "human" ? "玩家" : bName;
          let text = `${actor} 掷出 ${entry.value} 点`;
          let tag = `+${entry.value}`;
          if (entry.action === "bust") {
            text = `${actor} 掷出 1，本回合清零`;
            tag = `-${entry.lost || 0}`;
          } else if (entry.action === "hold") {
            text = `${actor} 及时收手，存下 ${entry.banked || 0} 分`;
            tag = `存 +${entry.banked || 0}`;
          } else if (entry.action === "win") {
            text = `${actor} 存下 ${entry.banked || 0} 分，冲线获胜！`;
            tag = "胜出";
          } else if (entry.action === "resign") {
            text = "玩家投降，本局结束";
            tag = "投降";
          }
          const spanText = document.createElement("span");
          spanText.textContent = text;
          const spanTag = document.createElement("strong");
          spanTag.textContent = tag;
          item.append(spanText, spanTag);
          history.appendChild(item);
        });
      }
    }

    const canAct = Boolean(
      room.is_player && room.status === "active" && game && !displayFinished
      && displayTurn === "human" && !busy && !dicePlaybackActive && dicePlaybackQueue.length === 0
    );
    document.getElementById("diceRollAction").disabled = !canAct;
    document.getElementById("diceHoldAction").disabled = !canAct || !(turnTotal > 0);
    document.getElementById("diceHoldLabel").textContent = turnTotal > 0
      ? `收手存分 (+${turnTotal})`
      : "收手存分";
  }

  /* ========================================================================
     Game 8: 二十一点 (Blackjack) — True 3D Flip Cards & Felt Casino Table
     ======================================================================== */
  function updateBlackjackCardFront(slot, card) {
    const front = slot.querySelector(".playing-card-front");
    if (!front || !card) return;
    const red = card.suit === "♥" || card.suit === "♦";
    front.className = `playing-card playing-card-front ${red ? "red" : ""}`;
    front.setAttribute("aria-label", `${card.rank}${card.suit}`);
    front.querySelector(".card-rank-val").textContent = card.rank;
    front.querySelector(".card-mini-suit").textContent = card.suit;
    front.querySelector(".card-center-suit").textContent = card.suit;
    slot.dataset.cardKey = `${card.rank}${card.suit}`;
  }

  function blackjackCardNode(card, hidden = false, animateDeal = false) {
    const slot = document.createElement("span");
    slot.className = `playing-card-slot ${animateDeal && !isLiteEffects() ? "is-dealt" : ""}`;
    slot.dataset.cardKey = hidden || !card ? "HIDDEN" : `${card.rank}${card.suit}`;

    const inner = document.createElement("span");
    inner.className = `playing-card-inner ${hidden || !card ? "is-flipped" : ""}`;

    // Front face
    const front = document.createElement("span");
    const red = card && (card.suit === "♥" || card.suit === "♦");
    front.className = `playing-card playing-card-front ${red ? "red" : ""}`;
    front.setAttribute("aria-label", card ? `${card.rank}${card.suit}` : "");

    const corner = document.createElement("span");
    corner.className = "card-corner";
    const rank = document.createElement("strong");
    rank.className = "card-rank-val";
    rank.textContent = card ? card.rank : "";
    const miniSuit = document.createElement("span");
    miniSuit.className = "card-mini-suit";
    miniSuit.textContent = card ? card.suit : "";
    corner.append(rank, miniSuit);

    const centerSuit = document.createElement("span");
    centerSuit.className = "card-center-suit";
    centerSuit.setAttribute("aria-hidden", "true");
    centerSuit.textContent = card ? card.suit : "";

    const sheen = document.createElement("span");
    sheen.className = "card-sheen";
    sheen.setAttribute("aria-hidden", "true");

    front.append(corner, centerSuit, sheen);

    // Back face (emerald & gilded diamond lattice)
    const back = document.createElement("span");
    back.className = "playing-card playing-card-back face-down";
    back.setAttribute("aria-label", "庄家暗牌");
    const emblem = document.createElement("span");
    emblem.textContent = "✦";
    back.appendChild(emblem);

    inner.append(front, back);
    slot.appendChild(inner);

    if (animateDeal && !hidden && card && !isLiteEffects()) {
      inner.classList.add("is-revealing");
      window.setTimeout(() => inner.classList.remove("is-revealing"), 900);
    }
    return slot;
  }

  function syncBlackjackDealerCards(dealerList, dealerHidden) {
    const dealerCards = document.getElementById("blackjackDealerCards");
    const desired = dealerList.map((card) => ({ card, hidden: false }));
    if (dealerHidden) desired.push({ card: null, hidden: true });

    const existing = Array.from(dealerCards.children);
    const sameRound = existing.length > 0
      && desired.length >= existing.length
      && desired[0]
      && existing[0].dataset.cardKey === (desired[0].hidden ? "HIDDEN" : `${desired[0].card.rank}${desired[0].card.suit}`);

    if (!sameRound) {
      dealerCards.replaceChildren();
      desired.forEach((item) => dealerCards.appendChild(blackjackCardNode(item.card, item.hidden, true)));
      return;
    }

    desired.forEach((item, index) => {
      const slot = existing[index];
      if (!slot) {
        SoundFX.card();
        const dealt = blackjackCardNode(item.card, item.hidden, true);
        dealt.classList.add("is-new-card");
        dealerCards.appendChild(dealt);
        return;
      }
      const nextKey = item.hidden ? "HIDDEN" : `${item.card.rank}${item.card.suit}`;
      if (slot.dataset.cardKey === "HIDDEN" && !item.hidden && item.card) {
        // True 3D hole-card reveal flip in place!
        updateBlackjackCardFront(slot, item.card);
        const inner = slot.querySelector(".playing-card-inner");
        if (inner) {
          SoundFX.card();
          if (isLiteEffects()) {
            inner.classList.remove("is-flipped");
          } else {
            window.requestAnimationFrame(() => {
              inner.classList.remove("is-flipped");
              inner.classList.add("is-revealing");
              window.setTimeout(() => inner.classList.remove("is-revealing"), 920);
            });
          }
        }
      } else if (slot.dataset.cardKey !== nextKey) {
        if (item.hidden) {
          slot.dataset.cardKey = "HIDDEN";
          slot.querySelector(".playing-card-inner")?.classList.add("is-flipped");
        } else {
          updateBlackjackCardFront(slot, item.card);
          slot.querySelector(".playing-card-inner")?.classList.remove("is-flipped");
        }
      }
    });
  }

  function renderBlackjack() {
    if (room?.game_type !== "blackjack") return;
    const game = room.game || {};
    const historyEntries = Array.isArray(game.history) ? game.history : [];
    const latestHistory = historyEntries[historyEntries.length - 1] || {};
    const latestEventSignature = `${latestHistory.action || ""}|${latestHistory.number || ""}|${latestHistory.card?.rank || ""}|${latestHistory.dealer_total || ""}|${latestHistory.value || ""}`;
    const latestEventChanged = Boolean(lastBlackjackEventSignature && latestEventSignature && latestEventSignature !== lastBlackjackEventSignature);
    document.getElementById("blackjackStage")?.classList.toggle("is-finished", Boolean(game.finished));
    document.getElementById("blackjackDifficulty").textContent = difficultyLabel(room.difficulty);
    document.getElementById("blackjackHouseRule").textContent = room.difficulty === "hard"
      ? "BLACKJACK 21 · 庄家软 17 补牌"
      : "BLACKJACK 21 · 庄家 17 点停牌";

    const dealerList = Array.isArray(game.dealer_cards) ? game.dealer_cards : [];
    const dealerKey = JSON.stringify({ cards: dealerList, hidden: Boolean(game.dealer_hidden), start: game.started_at || 0 });
    if (dealerKey !== lastBlackjackDealerKey) {
      lastBlackjackDealerKey = dealerKey;
      syncBlackjackDealerCards(dealerList, Boolean(game.dealer_hidden));
    }

    let dealerText = game.dealer_hidden
      ? (dealerList.length ? `${game.dealer_total ?? "?"} + ?` : "?")
      : `${game.dealer_total ?? "?"} 点`;
    if (!game.dealer_hidden && game.dealer_soft && !game.dealer_blackjack && Number(game.dealer_total) <= 21) {
      dealerText = `软 ${dealerText}`;
    }
    if (game.dealer_blackjack) dealerText = "21 点 · Blackjack";
    document.getElementById("blackjackDealerTotal").textContent = dealerText;

    const resultLabels = { blackjack_win: "21点大胜", win: "获胜", push: "平局", loss: "惜败" };
    const statusLabels = {
      playing: "进行中", stand: "已停牌", bust: "爆牌", blackjack: "BLACKJACK", surrendered: "已投降",
    };

    const handsKey = JSON.stringify({
      hands: game.hands || {},
      visitor: room.visitor_number,
      current: room.current_player_number,
      isCur: room.is_current_player,
      labels: room.player_labels || [],
      start: game.started_at || 0,
      finished: Boolean(game.finished),
      busy: Boolean(busy),
    });
    if (handsKey !== lastBlackjackHandsKey) {
      lastBlackjackHandsKey = handsKey;
      const hands = document.getElementById("blackjackHands");
      const entries = Object.entries(game.hands || {}).sort(([left], [right]) => Number(left) - Number(right));
      const existingMap = new Map(Array.from(hands.children).map((el) => [el.dataset.handNumber, el]));
      const sameSeats = existingMap.size === entries.length
        && entries.every(([num]) => existingMap.has(String(num)))
        && hands.dataset.roundStart === String(game.started_at || 0);

      if (!sameSeats) {
        hands.replaceChildren();
        hands.dataset.roundStart = String(game.started_at || 0);
      }

      entries.forEach(([number, hand]) => {
        const own = number === String(room.visitor_number);
        const current = !game.finished && game.phase === "player_turns" && number === String(room.current_player_number);
        const label = (room.player_labels || []).find((entry) => entry.includes(`${number}号`)) || `${number}号`;
        const handCards = Array.isArray(hand.cards) ? hand.cards : [];

        let item = sameSeats ? existingMap.get(String(number)) : null;
        if (!item) {
          item = document.createElement("article");
          item.dataset.handNumber = String(number);
          const header = document.createElement("header");
          const title = document.createElement("strong");
          title.className = "hand-title";
          const badge = document.createElement("span");
          badge.className = "hand-status";
          header.append(title, badge);

          const cards = document.createElement("div");
          cards.className = "playing-cards";
          handCards.forEach((card) => cards.appendChild(blackjackCardNode(card, false, true)));

          const footer = document.createElement("footer");
          const total = document.createElement("strong");
          total.className = "hand-total";
          footer.appendChild(total);

          item.append(header, cards, footer);
          hands.appendChild(item);
        } else {
          // Smart append-only card sync so existing cards never flicker on Hit
          const cardsWrap = item.querySelector(".playing-cards");
          const existingSlots = Array.from(cardsWrap.children);
          if (handCards.length < existingSlots.length) {
            cardsWrap.replaceChildren();
            handCards.forEach((card) => cardsWrap.appendChild(blackjackCardNode(card, false, true)));
          } else {
            handCards.forEach((card, idx) => {
              const slot = existingSlots[idx];
              const key = `${card.rank}${card.suit}`;
              if (!slot) {
                const dealt = blackjackCardNode(card, false, true);
                dealt.classList.add("is-new-card");
                cardsWrap.appendChild(dealt);
              } else if (slot.dataset.cardKey !== key) {
                updateBlackjackCardFront(slot, card);
              }
            });
          }
        }

        const cardsWrapRef = item.querySelector(".playing-cards");
        const canDragCard = Boolean(own && current && !busy && !game.finished && room.status === "active");
        if (cardsWrapRef) {
          Array.from(cardsWrapRef.children).forEach((slot) => {
            slot.draggable = canDragCard;
            if (!slot.dataset.dragBound) {
              slot.dataset.dragBound = "1";
              slot.addEventListener("dragstart", (event) => {
                if (!slot.draggable) {
                  event.preventDefault();
                  return;
                }
                event.dataTransfer?.setData("text/plain", "hit");
                event.dataTransfer?.setData("application/x-game-action", "hit");
              });
            }
          });
        }

        item.className = `blackjack-hand ${hand.status || "playing"} ${own ? "own" : ""} ${current ? "current" : ""}`;
        item.querySelector(".hand-title").textContent = own ? `${label}（你）` : label;
        const badge = item.querySelector(".hand-status");
        badge.className = `hand-status ${hand.status || "playing"}`;
        badge.textContent = statusLabels[hand.status] || "进行中";

        const footer = item.querySelector("footer");
        footer.querySelector(".hand-total").textContent = hand.soft && hand.value <= 21 && !hand.blackjack
          ? `软 ${hand.value} 点`
          : `${hand.value} 点`;
        let resNode = footer.querySelector(".hand-result-pill");
        if (hand.result) {
          if (!resNode) {
            resNode = document.createElement("span");
            footer.appendChild(resNode);
          }
          resNode.className = `hand-result-pill ${hand.result}`;
          resNode.textContent = resultLabels[hand.result] || "";
        } else if (resNode) {
          resNode.remove();
        }
      });
    }

    updateBlackjackCountdown();

    const events = historyEntries.slice(-12).reverse();
    const histKey = JSON.stringify(events);
    if (histKey !== lastBlackjackHistoryKey) {
      lastBlackjackHistoryKey = histKey;
      const history = document.getElementById("blackjackHistory");
      history.replaceChildren();
      if (!events.length) {
        lastBlackjackEventSignature = "";
        const empty = document.createElement("p");
        empty.className = "blackjack-empty";
        empty.textContent = "发牌后，要牌、停牌和庄家补牌都会记录在这里。";
        history.appendChild(empty);
      } else {
        events.forEach((entry, index) => {
          const item = document.createElement("div");
          const isLatest = latestEventChanged && index === 0;
          item.className = `blackjack-event ${entry.action || ""}${isLatest ? " is-latest" : ""}`;
          let text;
          if (entry.action === "hit") {
            text = `${entry.number} 号要牌 ${entry.card?.rank || ""}${entry.card?.suit || ""}，当前 ${entry.value} 点`;
          } else if (entry.action === "stand") {
            text = `${entry.number} 号停牌，定格 ${entry.value} 点`;
          } else if (entry.action === "surrender") {
            text = `${entry.number} 号投降`;
          } else if (entry.action === "dealer_hit") {
            text = `庄家补牌 ${entry.card?.rank || ""}${entry.card?.suit || ""}，当前 ${entry.dealer_total} 点`;
          } else if (entry.action === "settle") {
            text = `本局结算，庄家最终 ${entry.dealer_total} 点`;
          } else {
            text = "牌局进展";
          }
          item.textContent = text;
          history.appendChild(item);
        });
        lastBlackjackEventSignature = latestEventSignature;
      }
    }

    const hand = game.hands?.[String(room.visitor_number)];
    const canAct = Boolean(
      room.is_current_player
      && room.is_player
      && room.status === "active"
      && game.phase === "player_turns"
      && !game.finished
      && hand?.status === "playing"
      && !busy
    );
    document.getElementById("blackjackHitAction").disabled = !canAct;
    document.getElementById("blackjackStandAction").disabled = !canAct;
  }

  function updateBlackjackCountdown() {
    if (room?.game_type !== "blackjack") return;
    const game = room.game || {};
    const turn = document.getElementById("blackjackTurn");
    const barWrap = document.getElementById("blackjackTurnBar");
    const barFill = document.getElementById("blackjackTurnBarFill");
    const deadline = Number(room.turn_deadline || 0);
    const timeout = Number(room.turn_timeout_seconds || 60);
    const remaining = deadline ? Math.max(0, Math.ceil(deadline - currentServerSeconds())) : 0;
    turn.classList.toggle(
      "is-your-turn",
      Boolean(room.is_current_player && !game.finished && room.status === "active" && game.phase === "player_turns"),
    );

    if (game.finished) {
      turn.textContent = "本局已经结算，可在右侧申请再来一局";
      barWrap.hidden = true;
    } else if (game.phase === "dealer_turn") {
      turn.textContent = "庄家已经开牌，正在按规则补牌…";
      barWrap.hidden = true;
    } else if (!room.game) {
      turn.textContent = "准备就绪，等待发牌开局";
      barWrap.hidden = true;
    } else {
      const currentLabel = room.current_player_name
        ? `${room.current_player_name}（${room.current_player_number}号）`
        : `${room.current_player_number || "?"}号`;
      turn.textContent = room.is_current_player
        ? `轮到你行动：要牌还是停牌${remaining ? ` · 剩余 ${remaining} 秒` : ""}`
        : `轮到 ${currentLabel}${remaining ? ` · 剩余 ${remaining} 秒` : ""}`;
      if (deadline && timeout > 0 && room.status === "active") {
        const exactRem = Math.max(0, deadline - currentServerSeconds());
        barWrap.hidden = false;
        barFill.style.width = `${Math.max(0, Math.min(100, (exactRem / timeout) * 100))}%`;
        barFill.classList.toggle("urgent", exactRem <= 12);
      } else {
        barWrap.hidden = true;
      }
    }
  }

  async function blackjackAction(action) {
    if (busy) return;
    busy = true;
    SoundFX.card();
    render();
    try {
      const data = await request("POST", "blackjack/action", {
        visitor_token: visitorToken,
        action,
      });
      setRoom(data.room);
      render();
    } catch (error) {
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "无法完成操作");
    } finally {
      busy = false;
      render();
    }
  }

  /* ========================================================================
     Game 7: 你画我猜 (Draw & Guess) — Creative Studio
     ======================================================================== */
  function updateBrushPreview() {
    const preview = document.getElementById("drawWidthPreview");
    const colorInput = document.getElementById("drawColor");
    const widthInput = document.getElementById("drawWidth");
    if (!preview || !colorInput || !widthInput) return;
    const size = Math.max(3, Math.min(20, Number(widthInput.value || 6)));
    preview.style.width = `${size}px`;
    preview.style.height = `${size}px`;
    preview.style.background = drawEraserActive ? "#d7d3c8" : (colorInput.value || "#1c2320");
  }

  function syncDrawSwatches(activeHex) {
    const normalized = String(activeHex || "").toLowerCase();
    document.querySelectorAll("[data-swatch]").forEach((btn) => {
      btn.classList.toggle("is-active", !drawEraserActive && btn.dataset.swatch.toLowerCase() === normalized);
    });
    const eraserBtn = document.getElementById("drawEraser");
    if (eraserBtn) eraserBtn.setAttribute("aria-pressed", drawEraserActive ? "true" : "false");
    updateBrushPreview();
  }

  function syncDrawState() {
    if (room?.game_type !== "draw_guess") return;
    const serverGame = room.game || {};
    if (
      !activeDrawStroke
      && !drawSyncBusy
      && !drawDirty
      && Number(serverGame.revision ?? -1) >= drawRevision
    ) {
      drawStrokes = Array.isArray(serverGame.strokes) ? serverGame.strokes : [];
      drawRevision = Number(serverGame.revision ?? 0);
    }
  }

  function updateDrawCountdown() {
    if (room?.game_type !== "draw_guess") return;
    const game = room.game || {};
    const pill = document.getElementById("drawTimerPill");
    const timer = document.getElementById("drawTimer");
    const bar = document.getElementById("drawTimerBar");
    const totalDuration = Math.max(10, Number(game.deadline && game.started_at ? game.deadline - game.started_at : 120));
    const remainingExact = room.status === "paused"
      ? Number(game.remaining_seconds || 0)
      : Math.max(0, Number(game.deadline || 0) - currentServerSeconds());
    const remaining = Math.ceil(remainingExact);

    if (!room.game) {
      drawStage?.classList.remove("is-urgent", "is-finished");
      timer.textContent = "等待开始";
      pill.className = "draw-timer-pill";
      bar.className = "draw-timer-fill";
      bar.style.width = "100%";
      return;
    }
    if (game.finished) {
      drawStage?.classList.remove("is-urgent");
      drawStage?.classList.add("is-finished");
      timer.textContent = game.solved ? "已猜中" : game.timed_out ? "已超时" : "本轮结束";
      pill.className = "draw-timer-pill";
      bar.className = "draw-timer-fill";
      bar.style.width = game.solved ? "100%" : "0%";
      return;
    }

    drawStage?.classList.toggle(
      "is-urgent",
      Boolean(room.status === "active" && remaining > 0 && remaining <= 10),
    );
    drawStage?.classList.remove("is-finished");
    timer.textContent = `${remaining} 秒`;
    const pct = Math.max(0, Math.min(100, (remainingExact / totalDuration) * 100));
    const urgent = remaining <= 15;
    const warning = !urgent && remaining <= 35;
    pill.className = `draw-timer-pill ${urgent ? "is-urgent" : warning ? "is-warning" : ""}`;
    bar.className = `draw-timer-fill ${urgent ? "is-urgent" : warning ? "is-warning" : ""}`;
    bar.style.width = `${pct}%`;
  }

  function renderDrawGuess() {
    if (room?.game_type !== "draw_guess") return;
    syncDrawState();
    const game = room.game || {};
    updateDrawCountdown();

    const maxGuesses = Number(game.max_guesses || 5);
    const guessCount = Number(game.guess_count || 0);
    document.getElementById("drawGuessCount").textContent = `猜测 ${guessCount} / ${maxGuesses}`;

    const dots = document.getElementById("drawGuessDots");
    if (dots) {
      const guesses = Array.isArray(game.guesses) ? game.guesses : [];
      dots.replaceChildren();
      for (let i = 0; i < maxGuesses; i += 1) {
        const dot = document.createElement("i");
        if (guesses[i]) dot.className = guesses[i].correct ? "solved" : "used";
        dots.appendChild(dot);
      }
    }

    const prompt = document.getElementById("drawPrompt");
    if (game.finished && game.answer) {
      prompt.textContent = `揭晓答案：「${game.answer}」。${game.solved ? "默契满分，合作成功！" : "下一轮可以换个角度来画。"}`;
    } else if (game.answer && room.is_player) {
      prompt.textContent = `秘密题目：「${game.answer}」 — 请把它画出来，观众和 Bot 不会看到答案。`;
    } else if (game.processing) {
      prompt.textContent = "Bot 正在认真看图推理中，本次只会消耗一次猜测机会…";
    } else if (!room.game) {
      prompt.textContent = room.is_player ? "点击右侧「开始作画」，题目会在这里单独展示给你。" : "等待玩家开始新一轮作画。";
    } else {
      prompt.textContent = room.is_player ? "画完后点击「让 Bot 猜」，猜不中时还可以继续补画细节。" : "玩家正在作画，你可以在右侧对话区和 Bot 聊聊。";
    }

    drawContext.clearRect(0, 0, drawCanvas.width, drawCanvas.height);
    drawContext.fillStyle = "#fffdf8";
    drawContext.fillRect(0, 0, drawCanvas.width, drawCanvas.height);
    drawStrokes.forEach(drawStroke);

    const readonly = busy || !room.is_player || room.status !== "active" || game.processing || game.finished;
    document.getElementById("drawColor").disabled = readonly;
    document.getElementById("drawWidth").disabled = readonly;
    document.querySelectorAll("[data-swatch]").forEach((btn) => { btn.disabled = readonly; });
    const eraserBtn = document.getElementById("drawEraser");
    if (eraserBtn) eraserBtn.disabled = readonly;
    document.getElementById("drawUndo").disabled = readonly || !drawStrokes.length || drawSyncBusy;
    document.getElementById("drawClear").disabled = readonly || !drawStrokes.length || drawSyncBusy;
    document.getElementById("drawGuessAction").disabled = readonly || !drawStrokes.length || drawSyncBusy;
    const guessLabel = document.getElementById("drawGuessLabel");
    if (guessLabel) guessLabel.textContent = game.processing ? "Bot 正在看图…" : "让 Bot 猜";

    const overlay = document.getElementById("drawCanvasOverlay");
    overlay.hidden = !(room.status === "waiting" || room.status === "setup") || !room.is_player;
    document.getElementById("drawOverlayTitle").textContent = room.status === "waiting" ? "先加入玩家席" : "准备开始作画";
    document.getElementById("drawOverlayText").textContent = room.status === "waiting" ? "绑定身份后点击加入对局" : "点击右侧开始作画";

    const guesses = Array.isArray(game.guesses) ? game.guesses : [];
    const guessKey = JSON.stringify(guesses);
    if (guessKey !== lastDrawHistoryKey) {
      lastDrawHistoryKey = guessKey;
      const history = document.getElementById("drawHistory");
      history.replaceChildren();
      if (!guesses.length) {
        const empty = document.createElement("p");
        empty.className = "draw-empty";
        empty.textContent = "Bot 的每次猜测会显示在这里";
        history.appendChild(empty);
      } else {
        guesses.forEach((item) => {
          const entry = document.createElement("div");
          entry.className = `draw-guess ${item.correct ? "correct" : "wrong"}`;
          entry.textContent = `${item.correct ? "✓" : "✕"} 第 ${item.number} 次：${item.guess}`;
          history.appendChild(entry);
        });
      }
    }
  }

  function drawStroke(stroke) {
    const points = Array.isArray(stroke?.points) ? stroke.points : [];
    if (!points.length) return;
    drawContext.save();
    drawContext.beginPath();
    drawContext.strokeStyle = stroke.color || "#1c2320";
    drawContext.lineWidth = Number(stroke.width || 6);
    drawContext.lineCap = "round";
    drawContext.lineJoin = "round";
    if (points.length === 1) {
      const px = Number(points[0][0]) * drawCanvas.width;
      const py = Number(points[0][1]) * drawCanvas.height;
      drawContext.moveTo(px, py);
      drawContext.lineTo(px + 0.1, py + 0.1);
    } else if (points.length === 2) {
      drawContext.moveTo(Number(points[0][0]) * drawCanvas.width, Number(points[0][1]) * drawCanvas.height);
      drawContext.lineTo(Number(points[1][0]) * drawCanvas.width, Number(points[1][1]) * drawCanvas.height);
    } else {
      // Smooth quadratic curve interpolation
      drawContext.moveTo(Number(points[0][0]) * drawCanvas.width, Number(points[0][1]) * drawCanvas.height);
      for (let i = 1; i < points.length - 1; i += 1) {
        const x1 = Number(points[i][0]) * drawCanvas.width;
        const y1 = Number(points[i][1]) * drawCanvas.height;
        const x2 = Number(points[i + 1][0]) * drawCanvas.width;
        const y2 = Number(points[i + 1][1]) * drawCanvas.height;
        drawContext.quadraticCurveTo(x1, y1, (x1 + x2) / 2, (y1 + y2) / 2);
      }
      const last = points[points.length - 1];
      drawContext.lineTo(Number(last[0]) * drawCanvas.width, Number(last[1]) * drawCanvas.height);
    }
    drawContext.stroke();
    drawContext.restore();
  }

  function drawPoint(event) {
    const rect = drawCanvas.getBoundingClientRect();
    return [
      Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)),
      Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height)),
    ];
  }

  function beginDrawing(event) {
    if (busy || !room?.is_player || room.status !== "active" || room.game?.processing || room.game?.finished) return;
    event.preventDefault();
    drawCanvas.setPointerCapture?.(event.pointerId);
    const activeColor = drawEraserActive ? "#fffdf8" : (document.getElementById("drawColor").value || "#1c2320");
    activeDrawStroke = {
      color: activeColor,
      width: Number(document.getElementById("drawWidth").value || 6),
      points: [drawPoint(event)],
    };
    drawStrokes.push(activeDrawStroke);
    drawDirty = true;
    renderDrawGuess();
  }

  function continueDrawing(event) {
    if (!activeDrawStroke) return;
    event.preventDefault();
    activeDrawStroke.points.push(drawPoint(event));
    renderDrawGuess();
  }

  async function finishDrawing(event) {
    if (!activeDrawStroke) return;
    event.preventDefault();
    activeDrawStroke = null;
    drawDirty = true;
    await syncDrawing();
  }

  function syncDrawing() {
    if (!room?.is_player) return Promise.resolve(false);
    if (drawSyncPromise) return drawSyncPromise;
    if (!drawDirty) return Promise.resolve(true);
    drawSyncBusy = true;
    renderDrawGuess();
    drawSyncPromise = (async () => {
      try {
        while (drawDirty) {
          drawDirty = false;
          const strokes = drawStrokes.map((stroke) => ({
            color: stroke.color,
            width: stroke.width,
            points: stroke.points.map((point) => [...point]),
          }));
          const data = await request("POST", "draw/strokes", { visitor_token: visitorToken, strokes });
          setRoom(data.room);
          drawRevision = Number(room.game?.revision ?? drawRevision);
        }
        return true;
      } catch (error) {
        drawDirty = true;
        showToast(error?.message || "画布同步失败");
        return false;
      } finally {
        drawSyncBusy = false;
        drawSyncPromise = null;
        render();
      }
    })();
    return drawSyncPromise;
  }

  async function changeDrawing(nextStrokes) {
    if (busy || !room?.is_player || room.status !== "active" || room.game?.processing || room.game?.finished) return;
    drawStrokes = nextStrokes;
    drawDirty = true;
    await syncDrawing();
  }

  async function guessDrawing() {
    if (busy || !room?.is_player || room.status !== "active" || !drawStrokes.length) return;
    busy = true;
    renderDrawGuess();
    try {
      if (activeDrawStroke) {
        activeDrawStroke = null;
        drawDirty = true;
      }
      if (!(await syncDrawing())) return;
      const format = drawCanvas.toDataURL("image/webp", 0.78);
      const data = await request("POST", "draw/guess", { visitor_token: visitorToken, image_data_url: format });
      setRoom(data.room);
      if (data.correct) SoundFX.win();
      else SoundFX.bust();
      showToast(data.correct ? "Bot 猜中了！" : `Bot 猜：${data.guess}`);
    } catch (error) {
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "Bot 暂时无法看图");
    } finally {
      busy = false;
      render();
    }
  }

  async function diceAction(action) {
    if (busy || room?.game_type !== "pig_dice") return;
    busy = true;
    renderPigDice();
    try {
      const data = await request("POST", "dice/action", { visitor_token: visitorToken, action });
      setRoom(data.room);
      render();
    } catch (error) {
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "骰子操作失败");
    } finally {
      busy = false;
      render();
    }
  }

  async function soupPost(actionPath, payload = {}, options = {}) {
    if (soupBusy || room?.game_type !== "turtle_soup") return;
    disarmSoupGiveUp();
    soupBusy = true;
    soupBusyLabel = options.busyLabel || `${botDisplayName()} 处理中…`;
    renderTurtleSoup();
    try {
      const data = await request("POST", `soup/${actionPath}`, {
        visitor_token: visitorToken,
        ...payload,
      });
      if (options.clearInputOnSuccess) {
        const input = document.getElementById("soupPlayInput");
        if (input) input.value = "";
      }
      setRoom(data.room);
      if (typeof options.onSuccess === "function") {
        options.onSuccess(data);
      }
    } catch (error) {
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      const message = error?.message || "操作失败，请稍后重试";
      soupFeedbackState = { text: message, tone: "error" };
      showToast(message);
    } finally {
      soupBusy = false;
      soupBusyLabel = "";
      render();
    }
  }

  function submitSoupQuestion() {
    const input = document.getElementById("soupPlayInput");
    const text = input ? input.value.trim() : "";
    if (!text) {
      showToast("请先在回答栏输入一个是非问题");
      input?.focus();
      return;
    }
    soupPost("question", { text }, {
      busyLabel: "正在裁判你的提问…",
      clearInputOnSuccess: true,
      onSuccess(data) {
        SoundFX.chime();
        const verdict = String(data?.verdict || "irrelevant");
        const tone = verdict === "yes" ? "yes" : verdict === "no" ? "no" : verdict === "partial" ? "partial" : "info";
        soupFeedbackState = {
          text: String(data?.reply || data?.verdict_label || "已记录本次提问"),
          tone,
        };
      },
    });
  }

  function submitSoupAnswer() {
    const input = document.getElementById("soupPlayInput");
    const text = input ? input.value.trim() : "";
    if (!text) {
      showToast("请先在回答栏写下完整推理，再点击「猜测汤底」");
      input?.focus();
      return;
    }
    soupPost("answer", { text }, {
      busyLabel: "正在核验你的汤底推理…",
      clearInputOnSuccess: true,
      onSuccess(data) {
        if (data?.solved) SoundFX.win();
        else SoundFX.chime();
        soupFeedbackState = {
          text: String(data?.reply || (data?.solved ? "推理正确，汤底已揭晓！" : "还缺少关键线索，再试试吧。")),
          tone: data?.solved ? "yes" : "answer",
        };
      },
    });
  }

  function submitSoupHint() {
    soupPost("hint", {}, {
      busyLabel: "正在解锁渐进提示…",
      clearInputOnSuccess: false,
      onSuccess(data) {
        SoundFX.chime();
        soupFeedbackState = {
          text: data?.hint ? `提示：${data.hint}` : "已解锁一条新提示",
          tone: "hint",
        };
      },
    });
  }

  function submitSoupReverse(quickText = "") {
    const input = document.getElementById("soupPlayInput");
    const text = quickText || (input ? input.value.trim() : "");
    if (!text) {
      showToast("请先在回答栏输入汤面、线索或回复");
      input?.focus();
      return;
    }
    soupPost("reverse", { text }, {
      busyLabel: `${botDisplayName()} 正在思考下一问…`,
      clearInputOnSuccess: !quickText,
      onSuccess(data) {
        SoundFX.chime();
        const prefix = data?.bot_action === "guess" ? `${botDisplayName()} 发起猜测：` : `${botDisplayName()} 追问：`;
        soupFeedbackState = {
          text: data?.reply ? `${prefix}${data.reply}` : "已记录本轮线索",
          tone: data?.bot_action === "guess" ? "answer" : "partial",
        };
      },
    });
  }

  function submitSoupCorrect() {
    soupPost("correct", {}, {
      busyLabel: "正在确认结案…",
      clearInputOnSuccess: false,
      onSuccess() {
        SoundFX.win();
        soupFeedbackState = {
          text: `已确认 ${botDisplayName()} 猜中真相，本题结案！`,
          tone: "yes",
        };
      },
    });
  }

  function submitSoupGiveUp() {
    if (soupBusy || room?.game_type !== "turtle_soup") return;
    if (!soupGiveUpArmed) {
      soupGiveUpArmed = true;
      window.clearTimeout(soupGiveUpTimer);
      soupGiveUpTimer = window.setTimeout(() => {
        disarmSoupGiveUp();
        renderTurtleSoup();
      }, 4500);
      renderTurtleSoup();
      return;
    }
    soupPost("give_up", {}, {
      busyLabel: "正在结束本题…",
      clearInputOnSuccess: true,
      onSuccess() {
        SoundFX.chime();
        const playerHosted = room?.game?.mode === "player_host" || room?.turtle_soup_mode === "player_host";
        soupFeedbackState = {
          text: playerHosted ? "本题已结束。" : "本题已结束，完整汤底已在上方揭晓。",
          tone: "partial",
        };
      },
    });
  }

  function submitSoupMode(mode) {
    if (!mode || soupBusy || room?.game_type !== "turtle_soup") return;
    const current = room?.game?.mode || room?.turtle_soup_mode || "bot_host";
    if (mode === current) return;
    soupPost("mode", { mode }, {
      busyLabel: "正在切换出题方…",
      clearInputOnSuccess: true,
      onSuccess() {
        SoundFX.chime();
        soupRoundKey = "";
        soupFeedbackState = {
          text: mode === "player_host" ? "已切换为「我来出题 · Bot 猜」，点击开始新一局即可出题。" : "已切换为「Bot 出题 · 协作解谜」，点击开始新一局即可开题。",
          tone: "info",
        };
      },
    });
  }

  async function submitChat(event) {
    event.preventDefault();
    if (chatBusy || !room) return;
    const text = chatInput.value.trim();
    if (!text) return;
    const mentionBot = Boolean(chatMentionActive);
    chatBusy = true;
    chatInput.value = "";
    chatInput.style.height = "";
    chatMentionActive = false;
    const optimisticId = `pending-${Date.now()}`;
    if (!Array.isArray(room.messages)) room.messages = [];
    room.messages.push({
      id: optimisticId,
      role: "user",
      message_type: "chat",
      content: text,
      sender_name: room.player_confirmed ? (room.visitor_display_name || "已绑定观众") : "匿名观众",
      sender_number: room.visitor_number,
    });
    render();
    try {
      const data = await request("POST", "chat", {
        visitor_token: visitorToken,
        text,
        async_reply: true,
        mention_bot: mentionBot,
      });
      setRoom(data.room);
      if (data.queued) {
        window.clearTimeout(pollTimer);
        pollTimer = window.setTimeout(poll, 550);
      }
    } catch (error) {
      room.messages = room.messages.filter((message) => message.id !== optimisticId);
      if (!chatInput.value.trim()) chatInput.value = text;
      chatMentionActive = mentionBot;
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "消息发送失败");
    } finally {
      chatBusy = false;
      render();
    }
  }

  async function toggleChatBotMode() {
    if (chatModeBusy || !room) return;
    const effMode = room.chat_effective_mode === "mention" ? "mention" : "all";
    const nextMode = effMode === "mention" ? "all" : "mention";
    chatModeBusy = true;
    render();
    try {
      const data = await request("POST", "chat/mode", {
        visitor_token: visitorToken,
        mode: nextMode,
      });
      setRoom(data.room);
      SoundFX.chime();
    } catch (error) {
      showToast(error?.message || "无法切换聊天回复模式");
    } finally {
      chatModeBusy = false;
      render();
    }
  }

  /* ========================================================================
     Turn Card & Live Board HUD
     ======================================================================== */
  function renderTurn() {
    const panel = document.getElementById("turnPanel");
    const stone = document.getElementById("turnStone");
    const label = document.getElementById("turnLabel");
    const turnSignature = `${room?.game_type || ""}|${room?.game?.turn ?? ""}|${room?.current_player_number ?? ""}|${room?.status || ""}`;
    if (lastTurnSignature && turnSignature !== lastTurnSignature) {
      pulse(panel, "turn-swapped", 560);
    }
    lastTurnSignature = turnSignature;
    stone.className = "turn-stone";
    stone.textContent = "";
    panel.classList.remove("is-human-turn", "is-thinking");

    if (room.game_type === "turtle_soup") {
      stone.classList.add("o");
      stone.textContent = "?";
      const game = room.game;
      if (game?.preparing || game?.processing) panel.classList.add("is-thinking");
      else if (room.is_current_player && room.status === "active") panel.classList.add("is-human-turn");
      label.textContent = game?.preparing
        ? "Bot 出题中"
        : game?.processing
          ? "Bot 判断中"
          : room.status === "finished"
            ? (game?.mode === "player_host" ? (game?.bot_solved ? "Bot 已猜中" : "出题结束") : (game?.solved ? "已经解开" : "汤底揭晓"))
            : room.status === "paused"
              ? "已经暂停"
              : game?.phase === "ready"
                ? `轮到 ${room.current_player_name ? `${room.current_player_name}（${room.current_player_number}号）` : `${room.current_player_number || "?"}号`}${game?.mode === "player_host" ? "给线索" : "提问"}`
                : statusLabel(room.status);
      return;
    }
    if (room.game_type === "draw_guess") {
      stone.classList.add("o");
      stone.textContent = room.game?.solved ? "✓" : "✎";
      if (room.game?.processing) panel.classList.add("is-thinking");
      else if (room.is_player && room.status === "active") panel.classList.add("is-human-turn");
      label.textContent = room.game?.processing
        ? "Bot 看图中"
        : room.status === "finished"
        ? (room.game?.solved ? "合作猜中" : "本轮结束")
        : room.is_player ? "轮到你作画" : "观看玩家作画";
      return;
    }
    if (room.game_type === "pig_dice") {
      const step = dicePlaybackActive ? dicePlaybackStep : null;
      const displayVal = step ? (step.value || diceLastRolledValue || "⚄") : (room.game?.last_roll || diceLastRolledValue || "⚄");
      const displayFinished = step ? Boolean(step.finished) : Boolean(room.game?.finished);
      const displayWinner = step ? step.winner : room.game?.winner;
      const displayTurn = step
        ? (step.actor === "bot" ? "bot" : (step.next_turn || "human"))
        : room.game?.turn;
      stone.classList.add("o");
      stone.textContent = displayVal;
      if (displayTurn === "human" && !displayFinished && !dicePlaybackActive) panel.classList.add("is-human-turn");
      else if ((displayTurn === "bot" || dicePlaybackActive) && !displayFinished) panel.classList.add("is-thinking");
      label.textContent = displayFinished
        ? (displayWinner === "human" ? "玩家获胜" : `${botDisplayName()} 获胜`)
        : room.status === "paused"
          ? "已经暂停"
          : (dicePlaybackActive && step?.actor === "bot")
          ? `${botDisplayName()} 掷骰中`
          : displayTurn === "human" ? "玩家回合" : `${botDisplayName()} 回合`;
      return;
    }
    if (room.game_type === "blackjack") {
      stone.classList.add("o");
      stone.textContent = "♠";
      if (room.game?.phase === "dealer_turn") panel.classList.add("is-thinking");
      else if (room.is_current_player && room.status === "active" && !room.game?.finished) panel.classList.add("is-human-turn");
      label.textContent = !room.game
        ? statusLabel(room.status)
        : room.game.finished
        ? "本局已结算"
        : room.game.phase === "dealer_turn"
        ? "庄家补牌中"
        : room.is_current_player ? "轮到你行动" : "等待闲家行动";
      return;
    }
    if (room.game_type === "liars_dice") {
      stone.classList.add("o");
      stone.textContent = "⚄";
      const g = room.game;
      if (g && !g.finished && g.turn === "human" && room.is_player) panel.classList.add("is-human-turn");
      else if (g && !g.finished && g.turn === "bot") panel.classList.add("is-thinking");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "玩家获胜" : "Bot 获胜")
        : g.phase === "reveal"
        ? "开盅验骰"
        : g.turn === "human" ? "轮到你叫骰" : "Bot 叫骰中";
      return;
    }
    if (room.game_type === "battleship") {
      stone.classList.add("o");
      stone.textContent = "◎";
      const g = room.game;
      if (g && !g.finished && (g.phase === "setup" || g.turn === "human") && room.is_player) panel.classList.add("is-human-turn");
      else if (g && !g.finished && g.turn === "bot") panel.classList.add("is-thinking");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "全歼敌舰" : "Bot 制海胜出")
        : g.phase === "setup"
        ? "部署我方舰队"
        : g.turn === "human" ? "轮到你开火" : "敌方炮击中";
      return;
    }
    if (room.game_type === "mastermind") {
      stone.classList.add("o");
      stone.textContent = "◆";
      const g = room.game;
      if (g && !g.finished && room.is_player) panel.classList.add("is-human-turn");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.draw ? "势均力敌 · 平局" : g.winner === "human" ? "破译成功" : "Bot 胜出")
        : g.phase === "setup"
        ? "设定你的密码"
        : `第 ${(g.human_guesses || []).length + 1} / ${g.max_attempts || 10} 次破译`;
      return;
    }
    if (room.game_type === "twenty_questions") {
      stone.classList.add("o");
      stone.textContent = "?";
      const g = room.game;
      if (g?.processing) panel.classList.add("is-thinking");
      else if (g && !g.finished && room.is_player && room.status === "active") panel.classList.add("is-human-turn");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.processing
        ? "Bot 思考中"
        : g.finished
        ? (g.solved ? "猜中谜底" : g.bot_solved ? "Bot 已猜中" : "谜底揭晓")
        : g.mode === "player_host"
        ? `请给 Bot 反馈（第 ${g.question_count || 0} 问）`
        : `轮到你提问（第 ${g.question_count || 0} / ${g.max_questions || 20} 问）`;
      return;
    }
    if (room.game_type === "fate_roulette") {
      stone.classList.add("o");
      stone.textContent = "◎";
      const g = room.game;
      if (g && !g.finished && g.turn === "human" && room.is_player) panel.classList.add("is-human-turn");
      else if (g && !g.finished && g.turn === "bot") panel.classList.add("is-thinking");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "玩家获胜" : "Bot 获胜")
        : g.turn === "human" ? "轮到你扣扳机" : "Bot 行动中";
      return;
    }
    if (room.game_type === "ludo") {
      stone.classList.add("o");
      stone.textContent = "✈";
      const g = room.game;
      if (g && !g.finished && g.turn === "human" && room.is_player) panel.classList.add("is-human-turn");
      else if (g && !g.finished && g.turn === "bot") panel.classList.add("is-thinking");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "玩家全机凯旋" : "Bot 率先抵达")
        : g.turn === "human"
        ? (g.phase === "move" ? `掷出 ${g.current_roll} · 请选飞机` : "轮到你掷骰")
        : "Bot 飞行中";
      return;
    }
    if (room.game_type === "liars_bar") {
      stone.classList.add("o");
      stone.textContent = room.game?.target_rank || "Q";
      const g = room.game;
      if (g && !g.finished && g.turn === "human" && room.is_player) panel.classList.add("is-human-turn");
      else if (g && !g.finished && g.turn === "bot") panel.classList.add("is-thinking");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "酒馆完胜" : "Bot 获胜")
        : g.phase === "reveal"
        ? "翻牌验真伪"
        : g.turn === "human" ? "轮到你出牌/质疑" : "Bot 出牌中";
      return;
    }
    if (room.game_type === "old_maid") {
      stone.classList.add("o");
      stone.textContent = "👻";
      const g = room.game;
      if (g && !g.finished && g.turn === "human" && room.is_player) panel.classList.add("is-human-turn");
      else if (g && !g.finished && g.turn === "bot") panel.classList.add("is-thinking");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "成功脱手！" : "抱鬼落败")
        : g.turn === "human" ? "轮到你抽 Bot 的牌" : "Bot 抽牌中";
      return;
    }
    if (room.game_type === "custom_board") {
      stone.classList.add("o");
      stone.textContent = "⚑";
      const g = room.game;
      const tp = g?.turn_phase || (g?.turn === "bot" ? "bot_roll" : "human_roll");
      if (g && !g.finished && (tp === "human_roll" || tp === "human_tile_event" || tp === "bot_tile_event") && room.is_player) {
        panel.classList.add("is-human-turn");
      } else if (g && !g.finished && (tp === "bot_roll" || g.awaiting_bot_reply)) {
        panel.classList.add("is-thinking");
      }
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? (g.winner === "human" ? "率先抵达终点" : `${botDisplayName()} 率先抵达`)
        : tp === "human_tile_event"
        ? "互动事件待确认"
        : tp === "bot_tile_event"
        ? (g.awaiting_bot_reply ? `${botDisplayName()} 回应事件中` : "确认搭档互动事件")
        : tp === "bot_roll"
        ? `${botDisplayName()} 掷骰前进中`
        : "轮到你掷骰前进";
      return;
    }
    if (room.game_type === "truth_or_dare") {
      stone.classList.add("o");
      stone.textContent = "♥";
      const g = room.game;
      if (g && !g.finished && room.is_player) panel.classList.add("is-human-turn");
      label.textContent = !g
        ? statusLabel(room.status)
        : g.finished
        ? "本场已收官"
        : g.phase === "spin"
        ? "点击转盘抽签"
        : g.phase === "choose"
        ? `${g.current_target === "bot" ? botDisplayName() : "你"}：选择真心话/大冒险`
        : `${g.current_target === "bot" ? botDisplayName() : "你"}：进行中`;
      return;
    }
    if (V7_COOP_GAMES.includes(room.game_type)) {
      const g = room.game;
      const bName = botDisplayName();
      const glyphs = {
        hanabi: "✦",
        bomb_defusal: "⏱",
        boss_raid: "⚔",
        coop_minesweeper: "⚑",
        codenames_duet: "🔑",
        the_mind: "◎",
      };
      stone.classList.add("o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g) {
        label.textContent = statusLabel(room.status);
        return;
      }
      if (g.finished) {
        const won = Boolean(g.coop_won || g.winner === "team" || g.winner === "human");
        label.textContent = won ? "协作胜利！" : "协作惜败";
        return;
      }
      if (room.is_player) panel.classList.add("is-human-turn");
      if (room.game_type === "hanabi") {
        label.textContent = `得分 ${g.score ?? 0}/${g.max_score ?? 25} · 线索 ${g.clues ?? 0}`;
      } else if (room.game_type === "bomb_defusal") {
        label.textContent = `已拆 ${g.disarmed_count ?? 0}/${g.total_modules ?? 4} · 失误 ${g.strikes ?? 0}/${g.max_strikes ?? 3}`;
      } else if (room.game_type === "boss_raid") {
        label.textContent = `第 ${g.stage ?? 1}/${g.total_stages ?? 3} 层 · 能量 ${g.human?.energy ?? 0}/${g.human?.max_energy ?? 3}`;
      } else if (room.game_type === "coop_minesweeper") {
        label.textContent = `已探 ${g.safe_revealed ?? 0}/${g.safe_total ?? 71} · 护盾 ${g.shields ?? 0}`;
      } else if (room.game_type === "codenames_duet") {
        label.textContent = g.turn_role === "bot_guess" ? `轮到你给 ${bName} 出暗号` : `轮到你猜词（余 ${g.turns_left ?? 0} 轮）`;
      } else if (room.game_type === "the_mind") {
        label.textContent = `第 ${g.level ?? 1}/${g.max_level ?? 6} 关 · 同步率 ${Math.round(Number(g.sync_rate ?? 100))}%`;
      }
      return;
    }
    if (V9_GAMES.includes(room.game_type)) {
      const g = room.game;
      const bName = botDisplayName();
      const glyphs = {
        laser_chess: "⚡",
        azul: "◆",
        chain_reaction: "⚛",
        tsuro: "✦",
        peggle: "★",
      };
      stone.classList.add(g?.turn === "bot" ? "x" : "o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g) {
        label.textContent = statusLabel(room.status);
        return;
      }
      if (g.finished) {
        label.textContent = g.draw || g.winner === "draw"
          ? "平局收官"
          : g.winner === "human"
          ? "玩家获胜！"
          : `${bName} 获胜`;
        return;
      }
      const humanTurn = g.turn === "human";
      panel.classList.add(humanTurn ? "is-human-turn" : "is-thinking");
      if (room.game_type === "azul") {
        label.textContent = `${humanTurn ? "轮到你选料" : `${bName} 选料中`} · ${g.human?.score ?? 0}:${g.bot?.score ?? 0}`;
      } else if (room.game_type === "chain_reaction") {
        label.textContent = `${humanTurn ? "轮到你充能" : `${bName} 蓄能中`} · ${g.human_orbs ?? 0}:${g.bot_orbs ?? 0}`;
      } else if (room.game_type === "tsuro") {
        label.textContent = `${humanTurn ? "轮到你铺轨" : `${bName} 航行中`} · ${g.human_distance ?? 0}:${g.bot_distance ?? 0}格`;
      } else if (room.game_type === "peggle") {
        label.textContent = `${humanTurn ? "轮到你发射" : `${bName} 瞄准中`} · ${g.human_score ?? 0}:${g.bot_score ?? 0}`;
      } else {
        label.textContent = humanTurn ? "轮到你布镜" : `${bName} 思考中`;
      }
      return;
    }
    if (V10_GAMES.includes(room.game_type)) {
      const g = room.game;
      const glyphs = {
        werewolf: "☾",
        avalon: "✦",
        undercover: "◎",
        uno: "🔥",
        draw_relay: "✎",
        texas_holdem: "♠",
      };
      stone.classList.add("o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g || room.status === "setup") {
        label.textContent = "派对大厅准备中";
        return;
      }
      if (g.finished) {
        label.textContent = g.winner_label || "本场派对收官";
        return;
      }
      const canAct = Boolean(
        g.my_intel?.can_act
        || (room.game_type === "uno" && g.viewer_seat_id && g.current_seat_id === g.viewer_seat_id)
        || (room.game_type === "texas_holdem" && g.viewer_seat_id && (g.current_seat_id === g.viewer_seat_id || g.phase === "showdown"))
        || (room.game_type === "draw_relay" && g.viewer_seat_id && !g.my_submitted && g.phase !== "cinema")
      );
      if (canAct) panel.classList.add("is-human-turn");
      else if (g.ai_speeches_pending) panel.classList.add("is-thinking");
      const rawSummary = g.summary ? String(g.summary).trim() : "";
      label.textContent = rawSummary
        ? (rawSummary.length > 24 ? `${rawSummary.slice(0, 24).replace(/[（([【，,、：:\s]+$/, "")}…` : rawSummary)
        : `第 ${g.round || 1} 轮进行中`;
      return;
    }
    if (V13_DUEL_GAMES.includes(room.game_type)) {
      const g = room.game;
      const bName = botDisplayName();
      const glyphs = {
        chess: "♔",
        go: "●",
        hive: "⬡",
        game_2048: "⊞",
      };
      stone.classList.add(g?.turn === "bot" ? "x" : "o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g || room.status === "setup") {
        label.textContent = statusLabel(room.status);
        return;
      }
      if (g.finished) {
        label.textContent = g.draw || g.winner === "draw"
          ? "平局收官"
          : g.winner === "human"
          ? (room.game_type === "game_2048" && g.mode === "solo" ? "星穹挑战收官！" : "玩家获胜！")
          : `${bName} 获胜`;
        return;
      }
      const humanTurn = g.turn === "human" || (room.game_type === "game_2048" && g.mode === "solo");
      panel.classList.add(humanTurn ? "is-human-turn" : "is-thinking");
      if (room.game_type === "chess") {
        label.textContent = `${humanTurn ? (g.in_check ? "将军！轮到你应将" : "轮到你行棋") : `${bName} 思考中`} · 第 ${g.move_count ?? 0} 步`;
      } else if (room.game_type === "go") {
        label.textContent = `${humanTurn ? "轮到你落子" : `${bName} 思考中`} · ${g.size ?? 9}×${g.size ?? 9}`;
      } else if (room.game_type === "hive") {
        label.textContent = `${humanTurn ? (g.must_place_queen ? "须落蜂后！" : "轮到你行虫") : `${bName} 思考中`} · 围后 ${g.queen_surrounded?.bot ?? 0}/6`;
      } else if (room.game_type === "game_2048") {
        label.textContent = g.mode === "solo"
          ? `单人冲刺 · ${g.human_score ?? 0} 分`
          : `${humanTurn ? "轮到你滑动" : `${bName} 滑块中`} · ${g.human_score ?? 0}:${g.bot_score ?? 0}`;
      } else {
        label.textContent = humanTurn ? "轮到你行动" : `${bName} 思考中`;
      }
      return;
    }
    if (V13_MULTI_GAMES.includes(room.game_type)) {
      const g = room.game;
      const glyphs = {
        doudizhu: "♠",
        mahjong: "發",
        splendor: "◆",
        love_letter: "✉",
        da_vinci_code: "◈",
        exploding_kittens: "✹",
        wavelength: "◎",
        micro_mystery: "⌕",
      };
      stone.classList.add("o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g || room.status === "setup") {
        label.textContent = "多人大厅准备中";
        return;
      }
      if (g.finished) {
        label.textContent = g.winner_label || `${gameLabel()}收官`;
        return;
      }
      const canAct = Boolean(
        g.can_act
        || (g.viewer_seat_id && g.current_seat_id && g.current_seat_id === g.viewer_seat_id),
      );
      if (canAct) {
        panel.classList.add("is-human-turn");
      } else if (
        g.current_seat_id
        && Array.isArray(g.seats)
        && g.seats.some((s) => s.seat_id === g.current_seat_id && s.is_ai)
      ) {
        panel.classList.add("is-thinking");
      }
      const rawSummary = g.summary ? String(g.summary).trim() : "";
      label.textContent = rawSummary
        ? (rawSummary.length > 24 ? `${rawSummary.slice(0, 24).replace(/[（([【，,、：:\s]+$/, "")}…` : rawSummary)
        : `第 ${g.round || 1} 轮进行中`;
      return;
    }
    if (V15_DUEL_GAMES.includes(room.game_type)) {
      const g = room.game;
      const bName = botDisplayName();
      const glyphs = {
        planet_merge: "🪐",
        word_connections: "⊞",
        starlight_echo: "♪",
        starlight_rhythm: "♫",
        spire_climb: "▲",
      };
      stone.classList.add(g?.turn === "bot" ? "x" : "o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g || room.status === "setup") {
        label.textContent = statusLabel(room.status);
        return;
      }
      if (g.finished) {
        label.textContent = g.draw || g.winner === "draw"
          ? "平局收官"
          : g.winner === "human"
          ? (g.mode === "solo" ? "星穹挑战通关！" : g.mode === "coop" ? "双星协作通关！" : "玩家获胜！")
          : (g.mode === "solo" ? "挑战结束" : `${bName} 获胜`);
        return;
      }
      const humanTurn = g.turn === "human" || g.mode === "solo";
      panel.classList.add(humanTurn ? "is-human-turn" : "is-thinking");
      if (room.game_type === "planet_merge") {
        label.textContent = g.mode === "solo"
          ? `无尽合成 · ${g.human_score ?? 0} 分`
          : `${humanTurn ? "轮到你投放" : `${bName} 合成中`} · ${g.human_score ?? 0}:${g.bot_score ?? 0}`;
      } else if (room.game_type === "word_connections") {
        const solved = Array.isArray(g.solved_groups) ? g.solved_groups.length : 0;
        label.textContent = `${humanTurn ? "轮到你连词" : `${bName} 推理中`} · 已破 ${solved}/4 组`;
      } else if (room.game_type === "starlight_echo") {
        const seqLen = Array.isArray(g.sequence) ? g.sequence.length : 0;
        label.textContent = `${humanTurn ? "轮到你弹奏" : `${bName} 奏乐中`} · ${seqLen} 音阶`;
      } else if (room.game_type === "starlight_rhythm") {
        label.textContent = g.phase === "ready"
          ? `准备打歌 · ${g.track?.title || "星穹谱面"}`
          : `${bName} 同谱面演奏中`;
      } else if (room.game_type === "spire_climb") {
        label.textContent = `星塔第 ${g.floor ?? 1} 层 · HP ${g.player?.hp ?? g.hp ?? "?"}/${g.player?.max_hp ?? g.max_hp ?? "?"}`;
      } else {
        label.textContent = humanTurn ? "轮到你行动" : `${bName} 思考中`;
      }
      return;
    }
    if (V15_MULTI_GAMES.includes(room.game_type)) {
      const g = room.game;
      const glyphs = {
        starlight_auction: "⚖",
        mini_monopoly: "◈",
        starlight_settlers: "⬡",
        auto_battler: "⚔",
        starlight_chase: "◎",
        blokus: "▦",
        carcassonne: "♜",
        starlight_court: "⚖",
        mini_trpg: "❖",
      };
      stone.classList.add("o");
      stone.textContent = glyphs[room.game_type] || "✦";
      if (!g || room.status === "setup") {
        label.textContent = "多人大厅准备中";
        return;
      }
      if (g.finished) {
        label.textContent = g.winner_label || `${gameLabel()}收官`;
        return;
      }
      const simulPhases = ["prep", "argue", "vote", "pick_class", "scene", "resolution", "battle_replay", "verdict"];
      const canAct = Boolean(
        g.can_act
        || (g.viewer_seat_id && g.current_seat_id && g.current_seat_id === g.viewer_seat_id)
        || (g.viewer_seat_id && simulPhases.includes(g.phase)),
      );
      if (canAct) {
        panel.classList.add("is-human-turn");
      } else if (
        g.current_seat_id
        && Array.isArray(g.seats)
        && g.seats.some((s) => s.seat_id === g.current_seat_id && s.is_ai)
      ) {
        panel.classList.add("is-thinking");
      }
      const rawSummary = String(g.status_text || g.summary || "").trim();
      label.textContent = rawSummary
        ? (rawSummary.length > 24 ? `${rawSummary.slice(0, 24).replace(/[（([【，,、：:\s]+$/, "")}…` : rawSummary)
        : `第 ${g.round || 1} 轮进行中`;
      return;
    }
    if (V20_DUEL_GAMES.includes(room.game_type)) {
      const g = room.game;
      const bName = botDisplayName();
      const meta = V20_GAME_META[room.game_type] || { glyph: "✦" };
      stone.classList.add(g?.turn === "bot" ? "x" : "o");
      stone.textContent = meta.glyph || "✦";
      if (!g || room.status === "setup") {
        label.textContent = statusLabel(room.status);
        return;
      }
      if (g.finished) {
        label.textContent = g.draw || g.winner === "draw"
          ? "平局收官"
          : (g.winner === "human" || g.winner === "coop" || g.winner === "victory")
          ? (g.mode === "solo" ? "星穹挑战通关！" : g.mode === "coop" ? "双星协作通关！" : "玩家获胜！")
          : (g.mode === "solo" ? "挑战结束" : `${bName} 获胜`);
        return;
      }
      const humanTurn = g.turn === "human" || g.mode === "solo" || g.can_act;
      panel.classList.add(humanTurn ? "is-human-turn" : "is-thinking");
      const rawStatus = String(g.status_text || g.summary || "").trim();
      label.textContent = rawStatus
        ? (rawStatus.length > 24 ? `${rawStatus.slice(0, 24).replace(/[（([【，,、：:\s]+$/, "")}…` : rawStatus)
        : (humanTurn ? "轮到你行动" : `${bName} 思考中`);
      return;
    }
    if (V20_MULTI_GAMES.includes(room.game_type)) {
      const g = room.game;
      const meta = V20_GAME_META[room.game_type] || { glyph: "✦" };
      stone.classList.add("o");
      stone.textContent = meta.glyph || "✦";
      if (!g || room.status === "setup") {
        label.textContent = "多人大厅准备中";
        return;
      }
      if (g.finished) {
        label.textContent = g.winner_label || `${gameLabel()}收官`;
        return;
      }
      const viewerId = getMySeatId(room);
      const curId = g.current_turn_player_id || g.current_seat_id || "";
      const simulPhases = ["passing", "choose_card", "choose", "decoy_pick", "voting", "decision", "simultaneous"];
      const canAct = Boolean(
        g.can_act
        || (viewerId && curId && curId === viewerId)
        || (viewerId && simulPhases.includes(g.phase)),
      );
      const pendingAi = Array.isArray(g.pending_ai_ids) && g.pending_ai_ids.length > 0;
      const seatList = Array.isArray(g.players) ? g.players : (Array.isArray(g.seats) ? g.seats : []);
      if (canAct) {
        panel.classList.add("is-human-turn");
      } else if (
        pendingAi
        || (curId && seatList.some((s) => (s.id || s.seat_id) === curId && s.is_ai))
      ) {
        panel.classList.add("is-thinking");
      }
      const rawSummary = String(g.status_text || g.summary || "").trim();
      label.textContent = rawSummary
        ? (rawSummary.length > 24 ? `${rawSummary.slice(0, 24).replace(/[（([【，,、：:\s]+$/, "")}…` : rawSummary)
        : `第 ${g.round || 1} 轮进行中`;
      return;
    }
    if (!room.game) {
      label.textContent = statusLabel(room.status);
      return;
    }
    const xiangqi = room.game_type === "xiangqi";
    const tictactoe = room.game_type === "tictactoe";
    const othello = room.game_type === "othello";
    const connect4 = room.game_type === "connect4";
    const humanSide = xiangqi
      ? room.game.human_side
      : (tictactoe ? room.game.human_mark : room.game.human_color);
    const humanTurn = room.game.turn === humanSide;
    if (pendingMove) {
      label.textContent = "Bot 思考中";
      panel.classList.add("is-thinking");
    } else if (room.game.winner || room.game.draw) {
      label.textContent = room.game.winner
        ? (room.game.winner === humanSide ? "玩家获胜" : "Bot 获胜")
        : "平局";
    } else {
      label.textContent = humanTurn ? "轮到你走棋" : "Bot 思考中";
      panel.classList.add(humanTurn ? "is-human-turn" : "is-thinking");
    }

    if (xiangqi) {
      stone.classList.add(room.game.turn === "red" ? "red" : "black");
    } else if (tictactoe) {
      stone.classList.add(room.game.turn === 1 ? "x" : "o");
      stone.textContent = room.game.turn === 1 ? "X" : "O";
    } else if (connect4) {
      stone.classList.add(room.game.turn === 1 ? "red" : "yellow");
    } else if (othello) {
      stone.classList.add(room.game.turn === 1 ? "black" : "white");
      const black = Number(room.game.black_count || 0);
      const white = Number(room.game.white_count || 0);
      if (room.game.winner || room.game.draw) {
        label.textContent = `${room.game.draw ? "平局" : room.game.winner === humanSide ? "玩家获胜" : "Bot 获胜"} · ${black}:${white}`;
      } else if (pendingMove) {
        label.textContent = `Bot 思考中 · ${black}:${white}`;
      } else {
        const side = room.game.turn === 1 ? "黑" : "白";
        label.textContent = `${room.game.turn === humanSide ? "玩家" : "Bot"}走${side} · ${black}:${white}`;
      }
    } else {
      stone.classList.add(room.game.turn === 1 ? "black" : "white");
    }
  }

  function renderBoardHud() {
    if (!room || [
      "turtle_soup", "pig_dice", "draw_guess", "blackjack",
      "liars_dice", "battleship", "mastermind", "twenty_questions",
      "fate_roulette", "ludo", "liars_bar", "old_maid", "custom_board", "truth_or_dare",
      ...V7_COOP_GAMES,
      ...V9_GAMES,
      ...V10_GAMES,
      ...V13_GAMES,
      ...V15_GAMES,
      ...V20_ALL_GAMES,
    ].includes(room.game_type)) return;
    const primary = document.getElementById("boardHudPrimary");
    const secondary = document.getElementById("boardHudSecondary");
    const othelloBal = document.getElementById("othelloBalance");
    const game = room.game;
    const replay = v4Features?.getReplayOverride?.();

    primary.className = "hud-pill hud-primary";
    othelloBal.hidden = room.game_type !== "othello";

    if (!game) {
      primary.textContent = statusLabel(room.status);
      secondary.textContent = room.is_player ? "选择先后手后即可开局" : "等待玩家入座";
      return;
    }

    const moveCount = Number(game.move_count || 0);
    if (room.game_type === "connect4") {
      if (game.winner || game.draw) {
        primary.classList.add("is-win");
        primary.textContent = game.draw ? "满盘平局" : (game.winner === game.human_color ? "四子连珠 · 获胜！" : "Bot 四连胜出");
        secondary.textContent = replay ? `复盘中 · 第 ${replay.index} / ${replay.total} 手` : `共 ${moveCount} 手`;
      } else {
        primary.textContent = game.human_color === 1 ? "你执红子（先手）" : "你执黄子（后手）";
        secondary.textContent = `第 ${moveCount} 手 · 点击任意未满列落子`;
      }
      return;
    }
    if (room.game_type === "othello") {
      const black = Number(game.black_count ?? 2);
      const white = Number(game.white_count ?? 2);
      const total = Math.max(1, black + white);
      document.getElementById("othelloBlackCount").textContent = black;
      document.getElementById("othelloWhiteCount").textContent = white;
      document.getElementById("othelloBarBlack").style.width = `${(black / total) * 100}%`;
      document.getElementById("othelloBarWhite").style.width = `${(white / total) * 100}%`;

      if (game.winner || game.draw) {
        primary.classList.add("is-win");
        primary.textContent = game.draw ? "势均力敌 · 平局" : (game.winner === game.human_color ? "恭喜获胜！" : "Bot 胜出");
        secondary.textContent = replay ? `复盘中 · 第 ${replay.index} / ${replay.total} 手` : `终局 ${black} : ${white}`;
      } else if (game.last_passed) {
        primary.classList.add("is-alert");
        primary.textContent = "对方无子可落 · 连续落子";
        secondary.textContent = `第 ${moveCount} 手`;
      } else {
        primary.textContent = game.human_color === 1 ? "你执黑子" : "你执白子";
        secondary.textContent = boardHover?.flipCount
          ? `预计翻转 +${boardHover.flipCount} 子`
          : `第 ${moveCount} 手 · 可落点 ${(game.legal_moves || []).length}`;
      }
      return;
    }

    if (room.game_type === "xiangqi") {
      const labels = {
        K: "帅", A: "仕", B: "相", N: "马", R: "车", C: "炮", P: "兵",
        k: "将", a: "士", b: "象", n: "马", r: "车", c: "炮", p: "卒",
      };
      const inCheck = !game.winner && !game.draw && isXiangqiSideInCheck(game.board, game.turn);
      if (game.winner || game.draw) {
        primary.classList.add("is-win");
        primary.textContent = game.draw ? "和棋收官" : (game.winner === game.human_side ? "絕殺获胜！" : "Bot 胜出");
        secondary.textContent = replay ? `复盘中 · 第 ${replay.index} / ${replay.total} 手` : `共 ${moveCount} 回合`;
      } else if (inCheck) {
        primary.classList.add("is-alert");
        primary.textContent = game.turn === "red" ? "將軍！红方应将" : "將軍！黑方应将";
        secondary.textContent = selectedPiece
          ? `已选：${labels[game.board?.[selectedPiece[0]]?.[selectedPiece[1]]] || ""} · 解将走法已标出`
          : `第 ${moveCount} 手 · 请化解将军`;
      } else {
        primary.textContent = game.human_side === "red" ? "你执红方" : "你执黑方";
        if (selectedPiece) {
          const piece = game.board?.[selectedPiece[0]]?.[selectedPiece[1]] || "";
          secondary.textContent = `已选：${labels[piece] || piece} · 点击绿点走子或红环吃子`;
        } else {
          secondary.textContent = `第 ${moveCount} 手 · 点击己方棋子查看着法`;
        }
      }
      return;
    }

    if (room.game_type === "tictactoe") {
      if (game.winner || game.draw) {
        primary.classList.add("is-win");
        primary.textContent = game.draw ? "握手言和" : (game.winner === game.human_mark ? "三连获胜！" : "Bot 胜出");
        secondary.textContent = replay ? `复盘中 · 第 ${replay.index} / ${replay.total} 步` : `共 ${moveCount} 步`;
      } else {
        primary.textContent = game.human_mark === 1 ? "你执 X（先手）" : "你执 O（后手）";
        secondary.textContent = `第 ${moveCount} 步`;
      }
      return;
    }

    // Gomoku
    if (game.winner || game.draw) {
      primary.classList.add("is-win");
      primary.textContent = game.draw ? "满盘平局" : (game.winner === game.human_color ? "五子连珠 · 获胜！" : "Bot 五连胜出");
      secondary.textContent = replay ? `复盘中 · 第 ${replay.index} / ${replay.total} 手` : `共 ${moveCount} 手`;
    } else {
      primary.textContent = game.human_color === 1 ? "你执黑子" : "你执白子";
      secondary.textContent = `第 ${moveCount} 手`;
    }
  }

  /* ========================================================================
     Procedural Surface Textures (cached offscreen for silky 60fps rendering)
     ======================================================================== */
  function getWoodTexture(key, width, height, baseColors, grainColor) {
    if (textureCache.has(key)) return textureCache.get(key);
    const off = document.createElement("canvas");
    off.width = width;
    off.height = height;
    const g = off.getContext("2d");

    const bg = g.createLinearGradient(0, 0, width * 0.85, height);
    bg.addColorStop(0, baseColors[0]);
    bg.addColorStop(0.48, baseColors[1]);
    bg.addColorStop(1, baseColors[2]);
    g.fillStyle = bg;
    g.fillRect(0, 0, width, height);

    // Subtle organic wood fibers
    g.save();
    for (let y = 0; y < height; y += 3) {
      const alpha = 0.025 + Math.abs(Math.sin(y * 0.045) * Math.cos(y * 0.013)) * 0.045;
      g.strokeStyle = grainColor.replace("ALPHA", alpha.toFixed(3));
      g.lineWidth = 1.2 + (y % 5 === 0 ? 0.8 : 0);
      g.beginPath();
      const wave = Math.sin(y * 0.02) * 6;
      g.moveTo(0, y);
      g.bezierCurveTo(width * 0.33, y + wave, width * 0.66, y - wave * 0.8, width, y + wave * 0.4);
      g.stroke();
    }
    g.restore();

    // Soft studio overhead spotlight & warm edge vignette
    const vignette = g.createRadialGradient(
      width * 0.48, height * 0.44, width * 0.12,
      width * 0.5, height * 0.5, width * 0.78,
    );
    vignette.addColorStop(0, "rgba(255, 248, 224, 0.16)");
    vignette.addColorStop(0.68, "rgba(255, 248, 224, 0)");
    vignette.addColorStop(1, "rgba(56, 32, 8, 0.22)");
    g.fillStyle = vignette;
    g.fillRect(0, 0, width, height);

    textureCache.set(key, off);
    return off;
  }

  function getFeltTexture(width, height) {
    const key = `felt:${width}x${height}`;
    if (textureCache.has(key)) return textureCache.get(key);
    const off = document.createElement("canvas");
    off.width = width;
    off.height = height;
    const g = off.getContext("2d");

    const bg = g.createRadialGradient(
      width * 0.46, height * 0.42, width * 0.08,
      width * 0.5, height * 0.5, width * 0.72,
    );
    bg.addColorStop(0, "#238057");
    bg.addColorStop(0.55, "#196342");
    bg.addColorStop(1, "#0d3a26");
    g.fillStyle = bg;
    g.fillRect(0, 0, width, height);

    // Subtle woven felt micro-texture
    g.strokeStyle = "rgba(255, 255, 255, 0.022)";
    g.lineWidth = 1;
    for (let i = 0; i < width; i += 8) {
      g.beginPath(); g.moveTo(i, 0); g.lineTo(i, height); g.stroke();
      g.beginPath(); g.moveTo(0, i); g.lineTo(width, i); g.stroke();
    }

    textureCache.set(key, off);
    return off;
  }

  function roundedRectPath(ctx, x, y, w, h, r) {
    const radius = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.arcTo(x + w, y, x + w, y + h, radius);
    ctx.arcTo(x + w, y + h, x, y + h, radius);
    ctx.arcTo(x, y + h, x, y, radius);
    ctx.arcTo(x, y, x + w, y, radius);
    ctx.closePath();
  }

  /* ========================================================================
     Board Dispatcher & Winning Line Helpers
     ======================================================================== */
  function drawBoard(now = performance.now()) {
    if (!room || [
      "turtle_soup", "pig_dice", "draw_guess", "blackjack",
      "liars_dice", "battleship", "mastermind", "twenty_questions",
      "fate_roulette", "ludo", "liars_bar", "old_maid", "custom_board", "truth_or_dare",
      ...V7_COOP_GAMES,
      ...V9_GAMES,
      ...V10_GAMES,
      ...V13_GAMES,
      ...V15_GAMES,
      ...V20_ALL_GAMES,
    ].includes(room?.game_type)) return;
    animNow = now;
    resizeBoardCanvas();
    if (room?.game_type === "xiangqi") drawXiangqi();
    else if (room?.game_type === "tictactoe") drawTicTacToe();
    else if (room?.game_type === "othello") drawOthello();
    else if (room?.game_type === "connect4") {
      v4Games?.drawConnect4(context, logicalBoardWidth(), logicalBoardHeight(), pendingMove, animNow || performance.now());
    }
    else drawGomoku();
  }

  function findGomokuWinLine(cells, winner) {
    if (!winner || !Array.isArray(cells) || cells.length !== 15) return null;
    const dirs = [[0, 1], [1, 0], [1, 1], [1, -1]];
    for (let r = 0; r < 15; r += 1) {
      for (let c = 0; c < 15; c += 1) {
        if (cells[r][c] !== winner) continue;
        for (const [dr, dc] of dirs) {
          const line = [[r, c]];
          let nr = r + dr;
          let nc = c + dc;
          while (nr >= 0 && nr < 15 && nc >= 0 && nc < 15 && cells[nr][nc] === winner) {
            line.push([nr, nc]);
            nr += dr;
            nc += dc;
          }
          if (line.length >= 5) return [line[0], line[line.length - 1]];
        }
      }
    }
    return null;
  }

  function findTicTacToeWinLine(cells, winner) {
    if (!winner || !Array.isArray(cells) || cells.length !== 3) return null;
    const lines = [
      [[0, 0], [0, 2]], [[1, 0], [1, 2]], [[2, 0], [2, 2]],
      [[0, 0], [2, 0]], [[0, 1], [2, 1]], [[0, 2], [2, 2]],
      [[0, 0], [2, 2]], [[0, 2], [2, 0]],
    ];
    for (const [start, end] of lines) {
      const midR = (start[0] + end[0]) / 2;
      const midC = (start[1] + end[1]) / 2;
      if (cells[start[0]][start[1]] === winner && cells[midR][midC] === winner && cells[end[0]][end[1]] === winner) {
        return [start, end];
      }
    }
    return null;
  }

  /* ========================================================================
     Game 4: 黑白棋 (Othello) — Velvet Emerald Tournament Board + 3D Coin Flip
     ======================================================================== */
  function drawOthello() {
    const now = animNow || performance.now();
    const size = logicalBoardWidth();
    const margin = 40;
    const cell = (size - margin * 2) / 8;

    context.clearRect(0, 0, size, size);
    context.drawImage(getFeltTexture(size, size), 0, 0, size, size);

    // Subtle inlaid outer frame & coordinates
    context.save();
    context.strokeStyle = "rgba(240, 185, 91, 0.34)";
    context.lineWidth = 2;
    context.strokeRect(margin - 8, margin - 8, size - (margin - 8) * 2, size - (margin - 8) * 2);

    context.fillStyle = "rgba(232, 248, 239, 0.52)";
    context.font = '600 12px "JetBrains Mono", ui-monospace, monospace';
    context.textAlign = "center";
    context.textBaseline = "middle";
    const cols = "ABCDEFGH";
    for (let i = 0; i < 8; i += 1) {
      const pos = margin + (i + 0.5) * cell;
      context.fillText(cols[i], pos, 18);
      context.fillText(cols[i], pos, size - 18);
      context.fillText(String(i + 1), 18, pos);
      context.fillText(String(i + 1), size - 18, pos);
    }

    // Crisp grid lines
    context.strokeStyle = "rgba(7, 34, 21, 0.68)";
    context.lineWidth = 1.6;
    for (let index = 0; index <= 8; index += 1) {
      const position = margin + index * cell;
      context.beginPath(); context.moveTo(position, margin); context.lineTo(position, size - margin); context.stroke();
      context.beginPath(); context.moveTo(margin, position); context.lineTo(size - margin, position); context.stroke();
    }

    // 4 inlaid tournament star dots
    context.fillStyle = "rgba(240, 185, 91, 0.55)";
    [[2, 2], [2, 6], [6, 2], [6, 6]].forEach(([r, c]) => {
      context.beginPath();
      context.arc(margin + c * cell, margin + r * cell, 4, 0, Math.PI * 2);
      context.fill();
    });
    context.restore();

    const replay = v4Features?.getReplayOverride?.();
    const cells = replay
      ? replay.board
      : (room?.game?.board || []).map((row) => row.slice());
    if (!replay && pendingMove?.kind === "othello") {
      const flips = othelloFlips(cells, pendingMove.row, pendingMove.column, pendingMove.color);
      cells[pendingMove.row][pendingMove.column] = pendingMove.color;
      flips.forEach(([row, column]) => { cells[row][column] = pendingMove.color; });
    }

    const canHover = !replay && !pendingMove && room?.status === "active" && room.game?.turn === room.game?.human_color && room.is_player;
    const legal = Array.isArray(room?.game?.legal_moves) ? room.game.legal_moves : [];
    const hoverFlips = (
      canHover && boardHover?.kind === "othello" && Array.isArray(boardHover.flips)
    ) ? boardHover.flips : [];
    const hoverFlipSet = new Set(hoverFlips.map(([r, c]) => `${r},${c}`));

    // Draw discs (with 3D horizontal coin-flip animation if flipping)
    const animMap = new Map();
    if (!replay) othelloFlipAnims.forEach((anim) => animMap.set(`${anim.row},${anim.col}`, anim));

    cells.forEach((row, rowIndex) => row.forEach((color, columnIndex) => {
      if (!color) return;
      const anim = animMap.get(`${rowIndex},${columnIndex}`);
      let renderColor = color;
      let scaleX = 1;
      let scaleY = 1;
      if (anim) {
        const rawT = (now - anim.start) / anim.duration;
        if (rawT < 0) {
          renderColor = anim.fromColor;
        } else if (rawT < 1) {
          const t = Math.max(0, Math.min(1, rawT));
          renderColor = t < 0.5 ? anim.fromColor : anim.toColor;
          scaleX = Math.max(0.06, Math.abs(Math.cos(t * Math.PI)));
          scaleY = 1 + 0.12 * Math.sin(t * Math.PI);
        }
      }
      drawOthelloDisk(rowIndex, columnIndex, renderColor, margin, cell, scaleX, scaleY, 1);

      if (hoverFlipSet.has(`${rowIndex},${columnIndex}`)) {
        const x = margin + (columnIndex + 0.5) * cell;
        const y = margin + (rowIndex + 0.5) * cell;
        context.save();
        context.beginPath();
        context.arc(x, y, cell * 0.42, 0, Math.PI * 2);
        context.strokeStyle = "rgba(240, 185, 91, 0.9)";
        context.lineWidth = 3;
        context.setLineDash([6, 4]);
        context.stroke();
        context.restore();
      }
    }));

    // Legal move indicators & hover ghost preview
    if (canHover) {
      legal.forEach(([row, column]) => {
        const cx = margin + (column + 0.5) * cell;
        const cy = margin + (row + 0.5) * cell;
        const hovered = boardHover?.kind === "othello" && boardHover.row === row && boardHover.col === column;
        if (hovered) {
          drawOthelloDisk(row, column, room.game.human_color, margin, cell, 1, 1, 0.52);
          context.save();
          context.beginPath();
          context.arc(cx, cy, cell * 0.43, 0, Math.PI * 2);
          context.strokeStyle = "#f0b95b";
          context.lineWidth = 2.5;
          context.stroke();
          if (hoverFlips.length) {
            context.fillStyle = "rgba(11, 17, 22, 0.84)";
            roundedRectPath(context, cx - 18, cy - 11, 36, 22, 11);
            context.fill();
            context.strokeStyle = "rgba(240, 185, 91, 0.85)";
            context.lineWidth = 1.2;
            context.stroke();
            context.fillStyle = "#fde68a";
            context.font = '700 12px "JetBrains Mono", ui-monospace, monospace';
            context.textAlign = "center";
            context.textBaseline = "middle";
            context.fillText(`+${hoverFlips.length}`, cx, cy + 0.5);
          }
          context.restore();
        } else {
          context.save();
          context.beginPath();
          context.arc(cx, cy, cell * 0.14, 0, Math.PI * 2);
          context.fillStyle = "rgba(236, 253, 245, 0.28)";
          context.fill();
          context.beginPath();
          context.arc(cx, cy, cell * 0.24, 0, Math.PI * 2);
          context.strokeStyle = "rgba(236, 253, 245, 0.35)";
          context.lineWidth = 1.5;
          context.stroke();
          context.restore();
        }
      });
    }

    // Last move luminous gold beacon
    const lastMove = replay
      ? replay.lastMove
      : pendingMove?.kind === "othello"
      ? [pendingMove.row, pendingMove.column]
      : room?.game?.last_move;
    if (Array.isArray(lastMove)) {
      const x = margin + (lastMove[1] + 0.5) * cell;
      const y = margin + (lastMove[0] + 0.5) * cell;
      context.save();
      context.beginPath();
      context.arc(x, y, cell * 0.44, 0, Math.PI * 2);
      context.strokeStyle = "#f0b95b";
      context.lineWidth = 3;
      context.shadowColor = "rgba(240, 185, 91, 0.65)";
      context.shadowBlur = 10;
      context.stroke();
      context.beginPath();
      context.arc(x, y, 4.5, 0, Math.PI * 2);
      context.fillStyle = "#f0b95b";
      context.fill();
      context.restore();
    }
  }

  function drawOthelloDisk(row, column, color, margin, cell, scaleX = 1, scaleY = 1, alpha = 1) {
    const x = margin + (column + 0.5) * cell;
    const y = margin + (row + 0.5) * cell;
    const radius = cell * 0.39;

    context.save();
    context.globalAlpha = alpha;
    context.translate(x, y);
    context.scale(scaleX, scaleY);

    // Realistic cast shadow
    context.save();
    context.beginPath();
    context.arc(2, 4, radius, 0, Math.PI * 2);
    context.fillStyle = "rgba(3, 18, 11, 0.42)";
    context.shadowColor = "rgba(3, 18, 11, 0.45)";
    context.shadowBlur = 8;
    context.fill();
    context.restore();

    // Subtle opposite-color 3D edge thickness lip underneath
    context.beginPath();
    context.arc(0, 2.2, radius, 0, Math.PI * 2);
    context.fillStyle = color === 1 ? "#cfd7d2" : "#222926";
    context.fill();

    // Main glossy disc body
    const gradient = context.createRadialGradient(-radius * 0.32, -radius * 0.36, radius * 0.06, 0, 0, radius);
    if (color === 1) {
      gradient.addColorStop(0, "#5c6661");
      gradient.addColorStop(0.45, "#232926");
      gradient.addColorStop(1, "#0b0e0c");
    } else {
      gradient.addColorStop(0, "#ffffff");
      gradient.addColorStop(0.6, "#eef2ef");
      gradient.addColorStop(1, "#c4cdc7");
    }
    context.beginPath();
    context.arc(0, 0, radius, 0, Math.PI * 2);
    context.fillStyle = gradient;
    context.fill();

    // Crisp rim & recessed inner groove
    context.strokeStyle = color === 1 ? "rgba(255, 255, 255, 0.12)" : "rgba(110, 124, 116, 0.45)";
    context.lineWidth = 1.4;
    context.stroke();

    context.beginPath();
    context.arc(0, 0, radius * 0.78, 0, Math.PI * 2);
    context.strokeStyle = color === 1 ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.06)";
    context.lineWidth = 1;
    context.stroke();

    context.restore();
  }

  function othelloFlips(cells, row, column, color) {
    const opponent = color === 1 ? 2 : 1;
    const directions = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]];
    const flips = [];
    directions.forEach(([dy, dx]) => {
      const line = [];
      let y = row + dy;
      let x = column + dx;
      while (y >= 0 && y < 8 && x >= 0 && x < 8 && cells[y][x] === opponent) {
        line.push([y, x]);
        y += dy;
        x += dx;
      }
      if (line.length && y >= 0 && y < 8 && x >= 0 && x < 8 && cells[y][x] === color) flips.push(...line);
    });
    return flips;
  }

  /* ========================================================================
     Game 3: 井字棋 (Tic-Tac-Toe) — Glowing Geometric Architectural Grid
     ======================================================================== */
  function drawTicTacToe() {
    const now = animNow || performance.now();
    const size = logicalBoardWidth();
    const inset = 56;
    const playSize = size - inset * 2;
    const cell = playSize / 3;
    const isLight = currentTheme === "light";

    context.clearRect(0, 0, size, size);

    // Rich theme-aware architectural canvas backdrop
    const bg = context.createRadialGradient(size * 0.46, size * 0.42, 40, size * 0.5, size * 0.5, size * 0.72);
    if (isLight) {
      bg.addColorStop(0, "#faf8f2");
      bg.addColorStop(1, "#e7e2d5");
    } else {
      bg.addColorStop(0, "#172530");
      bg.addColorStop(1, "#0c141a");
    }
    context.fillStyle = bg;
    context.fillRect(0, 0, size, size);

    const replay = v4Features?.getReplayOverride?.();
    const cells = replay
      ? replay.board
      : (room?.game?.board || []).map((row) => row.slice());
    if (
      !replay
      && pendingMove?.kind === "tictactoe"
      && !cells?.[pendingMove.row]?.[pendingMove.column]
    ) {
      cells[pendingMove.row][pendingMove.column] = pendingMove.mark;
    }
    const lastMove = replay
      ? replay.lastMove
      : pendingMove?.kind === "tictactoe"
      ? [pendingMove.row, pendingMove.column]
      : room?.game?.last_move;

    // Subtle recessed tile wells
    for (let r = 0; r < 3; r += 1) {
      for (let c = 0; c < 3; c += 1) {
        const rx = inset + c * cell + 12;
        const ry = inset + r * cell + 12;
        const rw = cell - 24;
        const isLast = Array.isArray(lastMove) && lastMove[0] === r && lastMove[1] === c;
        const isHovered = boardHover?.kind === "tictactoe" && boardHover.row === r && boardHover.col === c && !cells?.[r]?.[c];
        context.save();
        roundedRectPath(context, rx, ry, rw, rw, 22);
        if (isLast) {
          context.fillStyle = isLight ? "rgba(20, 133, 93, 0.11)" : "rgba(34, 197, 139, 0.13)";
        } else if (isHovered) {
          context.fillStyle = isLight ? "rgba(20, 133, 93, 0.06)" : "rgba(255, 255, 255, 0.055)";
        } else {
          context.fillStyle = isLight ? "rgba(255, 255, 255, 0.58)" : "rgba(255, 255, 255, 0.025)";
        }
        context.fill();
        context.strokeStyle = isLast
          ? (isLight ? "rgba(20, 133, 93, 0.35)" : "rgba(34, 197, 139, 0.42)")
          : (isLight ? "rgba(60, 74, 67, 0.08)" : "rgba(148, 198, 178, 0.09)");
        context.lineWidth = 1.5;
        context.stroke();
        context.restore();
      }
    }

    // Sleek luminous grid channels
    context.save();
    context.strokeStyle = isLight ? "rgba(44, 64, 54, 0.34)" : "rgba(148, 198, 178, 0.32)";
    context.lineWidth = 7;
    context.lineCap = "round";
    for (let index = 1; index < 3; index += 1) {
      const position = inset + index * cell;
      context.beginPath(); context.moveTo(position, inset + 6); context.lineTo(position, size - inset - 6); context.stroke();
      context.beginPath(); context.moveTo(inset + 6, position); context.lineTo(size - inset - 6, position); context.stroke();
    }
    context.restore();

    // Hover preview mark
    const canHover = !replay && !pendingMove && room?.status === "active" && room.game?.turn === room.game?.human_mark && room.is_player;
    if (canHover && boardHover?.kind === "tictactoe" && !cells?.[boardHover.row]?.[boardHover.col]) {
      drawTicTacToeMark(boardHover.row, boardHover.col, room.game.human_mark, inset, cell, 1, 0.32);
    }

    // Placed X / O marks with draw-in animation
    cells.forEach((row, rowIndex) => row.forEach((mark, columnIndex) => {
      if (!mark) return;
      let progress = 1;
      if (!replay && tttMarkAnim && tttMarkAnim.row === rowIndex && tttMarkAnim.col === columnIndex) {
        progress = Math.max(0.05, Math.min(1, (now - tttMarkAnim.start) / tttMarkAnim.duration));
      }
      drawTicTacToeMark(rowIndex, columnIndex, mark, inset, cell, progress, 1);
    }));

    // Glowing winning beam across 3-in-a-row
    const winLine = (!replay || replay.isFinal) ? findTicTacToeWinLine(cells, room?.game?.winner) : null;
    if (winLine) {
      const [[r1, c1], [r2, c2]] = winLine;
      const x1 = inset + (c1 + 0.5) * cell;
      const y1 = inset + (r1 + 0.5) * cell;
      const x2 = inset + (c2 + 0.5) * cell;
      const y2 = inset + (r2 + 0.5) * cell;
      const t = winBeamAnim ? Math.max(0.05, Math.min(1, (now - winBeamAnim.start) / winBeamAnim.duration)) : 1;
      const ex = x1 + (x2 - x1) * t;
      const ey = y1 + (y2 - y1) * t;

      context.save();
      context.lineCap = "round";
      context.lineWidth = 14;
      context.strokeStyle = "#f0b95b";
      context.shadowColor = "rgba(240, 185, 91, 0.85)";
      context.shadowBlur = 22;
      context.beginPath();
      context.moveTo(x1, y1);
      context.lineTo(ex, ey);
      context.stroke();
      context.lineWidth = 5;
      context.strokeStyle = "#fffbeb";
      context.stroke();
      context.restore();
    }
  }

  function drawTicTacToeMark(row, column, mark, inset, cell, progress = 1, alpha = 1) {
    const centerX = inset + (column + 0.5) * cell;
    const centerY = inset + (row + 0.5) * cell;
    const radius = cell * 0.27;
    const isLight = currentTheme === "light";

    context.save();
    context.globalAlpha = alpha;
    context.lineWidth = 16;
    context.lineCap = "round";

    if (mark === 1) {
      const grad = context.createLinearGradient(centerX - radius, centerY - radius, centerX + radius, centerY + radius);
      grad.addColorStop(0, isLight ? "#dc2626" : "#ff6b6b");
      grad.addColorStop(1, isLight ? "#ea580c" : "#f59e0b");
      context.strokeStyle = grad;
      context.shadowColor = isLight ? "rgba(220, 38, 38, 0.28)" : "rgba(255, 107, 107, 0.55)";
      context.shadowBlur = isLight ? 10 : 18;

      const p1 = Math.min(1, progress * 2);
      context.beginPath();
      context.moveTo(centerX - radius, centerY - radius);
      context.lineTo(centerX - radius + radius * 2 * p1, centerY - radius + radius * 2 * p1);
      context.stroke();

      if (progress > 0.5) {
        const p2 = (progress - 0.5) * 2;
        context.beginPath();
        context.moveTo(centerX + radius, centerY - radius);
        context.lineTo(centerX + radius - radius * 2 * p2, centerY - radius + radius * 2 * p2);
        context.stroke();
      }
      context.restore();
      return;
    }

    const grad = context.createLinearGradient(centerX - radius, centerY - radius, centerX + radius, centerY + radius);
    grad.addColorStop(0, isLight ? "#0d9488" : "#2dd4bf");
    grad.addColorStop(1, isLight ? "#0284c7" : "#38bdf8");
    context.strokeStyle = grad;
    context.shadowColor = isLight ? "rgba(13, 148, 136, 0.26)" : "rgba(45, 212, 191, 0.55)";
    context.shadowBlur = isLight ? 10 : 18;
    context.beginPath();
    context.arc(centerX, centerY, radius, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progress);
    context.stroke();
    context.restore();
  }

  /* ========================================================================
     Game 1: 五子棋 (Gomoku) — Hon-Kaya Wood Board, 3D Stones & Winning Beam
     ======================================================================== */
  function drawGomoku() {
    const now = animNow || performance.now();
    const size = logicalBoardWidth();
    const margin = 48;
    const gap = (size - margin * 2) / 14;

    context.clearRect(0, 0, size, size);
    const wood = getWoodTexture(
      `gomoku:${size}`,
      size,
      size,
      ["#e6c37d", "#d8aa5b", "#c79343"],
      "rgba(96, 58, 18, ALPHA)",
    );
    context.drawImage(wood, 0, 0, size, size);

    // Engraved coordinates & ornate double border
    context.save();
    context.fillStyle = "rgba(82, 54, 24, 0.65)";
    context.font = '600 11px "JetBrains Mono", ui-monospace, monospace';
    context.textAlign = "center";
    context.textBaseline = "middle";
    const cols = "ABCDEFGHIJKLMNO";
    for (let i = 0; i < 15; i += 1) {
      const pos = margin + i * gap;
      context.fillText(cols[i], pos, 20);
      context.fillText(cols[i], pos, size - 20);
      context.fillText(String(15 - i), 20, pos);
      context.fillText(String(15 - i), size - 20, pos);
    }

    // Grid lines
    context.strokeStyle = "rgba(74, 49, 22, 0.85)";
    context.lineWidth = 1.4;
    for (let index = 0; index < 15; index += 1) {
      const point = margin + index * gap;
      context.beginPath(); context.moveTo(margin, point); context.lineTo(size - margin, point); context.stroke();
      context.beginPath(); context.moveTo(point, margin); context.lineTo(point, size - margin); context.stroke();
    }

    // Crisp emphasized outer border
    context.strokeStyle = "rgba(62, 39, 16, 0.92)";
    context.lineWidth = 2.6;
    context.strokeRect(margin, margin, size - margin * 2, size - margin * 2);

    // Inlaid bronze star-points (星位 & 天元)
    [[3, 3], [3, 11], [7, 7], [11, 3], [11, 11]].forEach(([row, column]) => {
      const sx = margin + column * gap;
      const sy = margin + row * gap;
      context.beginPath();
      context.arc(sx, sy, 5.2, 0, Math.PI * 2);
      context.fillStyle = "#3f2912";
      context.fill();
      context.beginPath();
      context.arc(sx - 1, sy - 1, 1.8, 0, Math.PI * 2);
      context.fillStyle = "rgba(255, 228, 168, 0.55)";
      context.fill();
    });
    context.restore();

    const replay = v4Features?.getReplayOverride?.();
    const cells = replay ? replay.board : (room?.game?.board || []);

    // Hover ghost stone preview (or active tray-drag snapped ghost — zero DOM .style.*)
    const dragHover = !replay && gomokuDrag?.hoverPoint && gomokuPointIsValid(gomokuDrag.hoverPoint)
      ? gomokuDrag.hoverPoint
      : null;
    const canHover = !replay && !dragHover && !pendingMove && room?.status === "active" && room.game?.turn === room.game?.human_color && room.is_player;
    if (canHover && boardHover?.kind === "gomoku" && !cells?.[boardHover.row]?.[boardHover.col]) {
      const hx = margin + boardHover.col * gap;
      const hy = margin + boardHover.row * gap;
      drawGomokuStone(boardHover.row, boardHover.col, room.game.human_color, margin, gap, 0.45, 1);
      context.save();
      context.beginPath();
      context.arc(hx, hy, gap * 0.46, 0, Math.PI * 2);
      context.strokeStyle = "rgba(34, 197, 139, 0.85)";
      context.lineWidth = 2;
      context.stroke();
      context.restore();
    }

    // Render all placed stones (with cubic ease-out drop scale/opacity animation)
    cells.forEach((row, rowIndex) => row.forEach((color, columnIndex) => {
      if (color) {
        const drop = !replay
          ? gomokuDropAnimations.find((item) => item.row === rowIndex && item.column === columnIndex)
          : null;
        if (drop && !isLiteEffects()) {
          const progress = Math.max(0, Math.min(1, (now - drop.startedAt) / 430));
          const eased = 1 - ((1 - progress) ** 3);
          drawGomokuStone(rowIndex, columnIndex, color, margin, gap, 0.35 + eased * 0.65, 0.72 + eased * 0.28);
        } else {
          drawGomokuStone(rowIndex, columnIndex, color, margin, gap, 1, 1);
        }
      }
    }));

    const previewMoves = !replay
      ? (pendingMove?.kind === "gomoku" ? [...pendingGomokuMoves, pendingMove] : pendingGomokuMoves)
      : [];
    previewMoves.forEach((move) => {
      if (!room?.game?.board?.[move.row]?.[move.column]) {
        drawGomokuStone(move.row, move.column, move.color, margin, gap, 0.92, 1);
      }
    });

    if (dragHover) {
      const occupied = Boolean(
        cells?.[dragHover.row]?.[dragHover.column]
        || previewMoves.some((m) => m.row === dragHover.row && m.column === dragHover.column),
      );
      const dx = margin + dragHover.column * gap;
      const dy = margin + dragHover.row * gap;
      if (!occupied) {
        drawGomokuStone(dragHover.row, dragHover.column, gomokuDrag.color, margin, gap, 0.68, 1.08);
      }
      context.save();
      context.beginPath();
      context.arc(dx, dy, gap * 0.5, 0, Math.PI * 2);
      context.strokeStyle = occupied ? "rgba(240, 106, 96, 0.92)" : "rgba(34, 197, 139, 0.95)";
      context.lineWidth = 2.6;
      context.stroke();
      context.restore();
    }

    // Placement ripple wave
    if (!replay && gomokuRipple) {
      const t = Math.max(0, Math.min(1, (now - gomokuRipple.start) / gomokuRipple.duration));
      const rx = margin + gomokuRipple.col * gap;
      const ry = margin + gomokuRipple.row * gap;
      context.save();
      context.beginPath();
      context.arc(rx, ry, gap * (0.42 + t * 0.72), 0, Math.PI * 2);
      context.strokeStyle = `rgba(240, 185, 91, ${(1 - t) * 0.85})`;
      context.lineWidth = 3 * (1 - t * 0.5);
      context.stroke();
      context.restore();
    }

    // Glowing last-move jewel marker
    const lastMove = replay
      ? replay.lastMove
      : previewMoves.length
      ? [previewMoves[previewMoves.length - 1].row, previewMoves[previewMoves.length - 1].column]
      : room?.game?.last_move;
    if (Array.isArray(lastMove)) {
      const lx = margin + lastMove[1] * gap;
      const ly = margin + lastMove[0] * gap;
      context.save();
      context.beginPath();
      context.arc(lx, ly, 7.5, 0, Math.PI * 2);
      context.strokeStyle = "rgba(240, 185, 91, 0.95)";
      context.lineWidth = 2.2;
      context.stroke();
      context.beginPath();
      context.arc(lx, ly, 4.2, 0, Math.PI * 2);
      context.fillStyle = "#e04f44";
      context.shadowColor = "rgba(224, 79, 68, 0.75)";
      context.shadowBlur = 8;
      context.fill();
      context.restore();
    }

    // Golden winning 5-in-a-row beam
    const winLine = (!replay || replay.isFinal) ? findGomokuWinLine(cells, room?.game?.winner) : null;
    if (winLine) {
      const [[r1, c1], [r2, c2]] = winLine;
      const x1 = margin + c1 * gap;
      const y1 = margin + r1 * gap;
      const x2 = margin + c2 * gap;
      const y2 = margin + r2 * gap;
      const t = winBeamAnim ? Math.max(0.05, Math.min(1, (now - winBeamAnim.start) / winBeamAnim.duration)) : 1;
      context.save();
      context.lineCap = "round";
      context.lineWidth = 10;
      context.strokeStyle = "rgba(240, 185, 91, 0.92)";
      context.shadowColor = "rgba(240, 185, 91, 0.95)";
      context.shadowBlur = 18;
      context.beginPath();
      context.moveTo(x1, y1);
      context.lineTo(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t);
      context.stroke();
      context.lineWidth = 3.5;
      context.strokeStyle = "#fffbeb";
      context.stroke();
      context.restore();
    }
  }

  function drawGomokuStone(row, column, color, margin, gap, alpha = 1, scale = 1) {
    const x = margin + column * gap;
    const y = margin + row * gap;
    const radius = gap * 0.43 * scale;

    context.save();
    context.globalAlpha = alpha;

    // Ambient drop shadow
    context.beginPath();
    context.arc(x + 2.2, y + 3.4, radius, 0, Math.PI * 2);
    context.fillStyle = "rgba(38, 22, 6, 0.34)";
    context.fill();

    // 3D radial shading
    const grad = context.createRadialGradient(
      x - radius * 0.34, y - radius * 0.36, radius * 0.06,
      x, y, radius,
    );
    if (color === 1) {
      grad.addColorStop(0, "#5c6460");
      grad.addColorStop(0.35, "#232826");
      grad.addColorStop(1, "#090b0a");
    } else {
      grad.addColorStop(0, "#ffffff");
      grad.addColorStop(0.62, "#f3f1ea");
      grad.addColorStop(1, "#c7cac2");
    }

    context.beginPath();
    context.arc(x, y, radius, 0, Math.PI * 2);
    context.fillStyle = grad;
    context.fill();

    context.strokeStyle = color === 1 ? "rgba(0, 0, 0, 0.75)" : "rgba(130, 134, 126, 0.55)";
    context.lineWidth = 1.2;
    context.stroke();

    // Crisp specular crescent highlight
    context.beginPath();
    context.arc(x - radius * 0.28, y - radius * 0.28, radius * 0.18, 0, Math.PI * 2);
    context.fillStyle = color === 1 ? "rgba(255, 255, 255, 0.16)" : "rgba(255, 255, 255, 0.65)";
    context.fill();

    context.restore();
  }

  function animateGomokuDrops(moves) {
    if (isLiteEffects()) {
      gomokuDropAnimations = [];
      return;
    }
    const now = performance.now();
    gomokuDropAnimations = (Array.isArray(moves) ? moves : [])
      .filter((move) => move && gomokuPointIsValid(move))
      .map((move) => ({ row: move.row, column: move.column, startedAt: now }));
    if (gomokuDropAnimations.length) startBoardAnimation();
  }

  /* ========================================================================
     Game 2: 中国象棋 (Xiangqi) — Sculpted Rosewood & Carved Ivory Pieces
     ======================================================================== */
  function xiangqiFlipped() {
    return room?.game?.human_side === "black";
  }

  function displayPoint(row, column) {
    return xiangqiFlipped() ? [9 - row, 8 - column] : [row, column];
  }

  function modelPoint(displayRow, displayColumn) {
    return xiangqiFlipped() ? [9 - displayRow, 8 - displayColumn] : [displayRow, displayColumn];
  }

  function drawXiangqiCornerMark(x, y, col) {
    const gap = 5.5;
    const len = 11;
    context.beginPath();
    if (col > 0) {
      context.moveTo(x - gap - len, y - gap); context.lineTo(x - gap, y - gap); context.lineTo(x - gap, y - gap - len);
      context.moveTo(x - gap - len, y + gap); context.lineTo(x - gap, y + gap); context.lineTo(x - gap, y + gap + len);
    }
    if (col < 8) {
      context.moveTo(x + gap + len, y - gap); context.lineTo(x + gap, y - gap); context.lineTo(x + gap, y - gap - len);
      context.moveTo(x + gap + len, y + gap); context.lineTo(x + gap, y + gap); context.lineTo(x + gap, y + gap + len);
    }
    context.stroke();
  }

  function drawCornerBrackets(cx, cy, half, color, width = 3, dashed = false) {
    const arm = half * 0.42;
    context.save();
    context.strokeStyle = color;
    context.lineWidth = width;
    context.lineCap = "round";
    if (dashed) context.setLineDash([4, 4]);
    const corners = [[-1, -1], [1, -1], [-1, 1], [1, 1]];
    corners.forEach(([sx, sy]) => {
      context.beginPath();
      context.moveTo(cx + sx * half, cy + sy * (half - arm));
      context.lineTo(cx + sx * half, cy + sy * half);
      context.lineTo(cx + sx * (half - arm), cy + sy * half);
      context.stroke();
    });
    context.restore();
  }

  function drawXiangqi() {
    const now = animNow || performance.now();
    const width = logicalBoardWidth();
    const height = logicalBoardHeight();
    const marginX = 54;
    const marginY = 48;
    const gapX = (width - marginX * 2) / 8;
    const gapY = (height - marginY * 2) / 9;

    context.clearRect(0, 0, width, height);
    const wood = getWoodTexture(
      `xiangqi:${width}x${height}`,
      width,
      height,
      ["#e5be79", "#d5a256", "#be873b"],
      "rgba(90, 48, 16, ALPHA)",
    );
    context.drawImage(wood, 0, 0, width, height);

    // Ornate double outer frame
    context.save();
    context.strokeStyle = "#4d2f16";
    context.lineWidth = 3.2;
    context.strokeRect(marginX - 11, marginY - 11, width - (marginX - 11) * 2, height - (marginY - 11) * 2);
    context.lineWidth = 1.2;
    context.strokeStyle = "rgba(77, 47, 22, 0.55)";
    context.strokeRect(marginX - 5, marginY - 5, width - (marginX - 5) * 2, height - (marginY - 5) * 2);

    // Subtle river band shimmer
    const riverY = marginY + 4 * gapY;
    const riverGrad = context.createLinearGradient(marginX, riverY, width - marginX, riverY + gapY);
    riverGrad.addColorStop(0, "rgba(255, 245, 220, 0.16)");
    riverGrad.addColorStop(0.5, "rgba(182, 214, 198, 0.22)");
    riverGrad.addColorStop(1, "rgba(255, 245, 220, 0.16)");
    context.fillStyle = riverGrad;
    context.fillRect(marginX, riverY, width - marginX * 2, gapY);

    // Grid lines
    context.strokeStyle = "#53351c";
    context.lineWidth = 1.65;
    for (let row = 0; row < 10; row += 1) {
      const y = marginY + row * gapY;
      context.beginPath(); context.moveTo(marginX, y); context.lineTo(width - marginX, y); context.stroke();
    }
    for (let column = 0; column < 9; column += 1) {
      const x = marginX + column * gapX;
      context.beginPath();
      context.moveTo(x, marginY);
      if (column === 0 || column === 8) {
        context.lineTo(x, height - marginY);
      } else {
        context.lineTo(x, marginY + 4 * gapY);
        context.moveTo(x, marginY + 5 * gapY);
        context.lineTo(x, height - marginY);
      }
      context.stroke();
    }

    // Nine-palace diagonals
    [[0, 3, 2, 5], [0, 5, 2, 3], [7, 3, 9, 5], [7, 5, 9, 3]].forEach(([r1, c1, r2, c2]) => {
      const first = displayPoint(r1, c1);
      const second = displayPoint(r2, c2);
      context.beginPath();
      context.moveTo(marginX + first[1] * gapX, marginY + first[0] * gapY);
      context.lineTo(marginX + second[1] * gapX, marginY + second[0] * gapY);
      context.stroke();
    });

    // Authentic Cannon & Soldier position corner crosshairs
    context.strokeStyle = "rgba(83, 53, 28, 0.72)";
    context.lineWidth = 1.4;
    [
      [2, 1], [2, 7], [3, 0], [3, 2], [3, 4], [3, 6], [3, 8],
      [7, 1], [7, 7], [6, 0], [6, 2], [6, 4], [6, 6], [6, 8],
    ].forEach(([mr, mc]) => {
      const [dr, dc] = displayPoint(mr, mc);
      drawXiangqiCornerMark(marginX + dc * gapX, marginY + dr * gapY, dc);
    });

    // River calligraphy
    context.fillStyle = "rgba(82, 48, 22, 0.82)";
    context.font = '700 31px "Songti SC", "STSong", "Noto Serif CJK SC", serif';
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.fillText(xiangqiFlipped() ? "漢  界" : "楚  河", width * 0.28, height / 2);
    context.fillText(xiangqiFlipped() ? "楚  河" : "漢  界", width * 0.72, height / 2);
    context.restore();

    const replay = v4Features?.getReplayOverride?.();
    const cells = replay
      ? replay.board
      : (room?.game?.board || []).map((row) => row.slice());
    const xqPendingNotCommitted = Boolean(
      !replay
      && pendingMove?.kind === "xiangqi"
      && Number(room?.game?.move_count || 0) <= Number(pendingMove.baseMoveCount ?? -1)
    );
    if (xqPendingNotCommitted) {
      const srcPiece = cells[pendingMove.from_row]?.[pendingMove.from_column];
      const movedPiece = (srcPiece && srcPiece !== ".") ? srcPiece : (pendingMove.piece || "");
      if (movedPiece && movedPiece !== ".") {
        cells[pendingMove.to_row][pendingMove.to_column] = movedPiece;
        cells[pendingMove.from_row][pendingMove.from_column] = ".";
      }
    }

    // Last move origin & destination corner brackets
    const lastMove = replay
      ? replay.lastMove
      : xqPendingNotCommitted
      ? [pendingMove.from_row, pendingMove.from_column, pendingMove.to_row, pendingMove.to_column]
      : room?.game?.last_move;
    if (Array.isArray(lastMove) && lastMove.length === 4) {
      const [fr, fc] = displayPoint(lastMove[0], lastMove[1]);
      const [tr, tc] = displayPoint(lastMove[2], lastMove[3]);
      drawCornerBrackets(marginX + fc * gapX, marginY + fr * gapY, gapX * 0.38, "rgba(180, 62, 53, 0.6)", 2.2, true);
      drawCornerBrackets(marginX + tc * gapX, marginY + tr * gapY, gapX * 0.42, "#c63932", 3, false);
    }

    // Legal move targets for selected piece (split into empty move targets & enemy capture targets)
    const legal = Array.isArray(room?.game?.legal_moves) ? room.game.legal_moves : [];
    const selectedTargets = selectedPiece
      ? legal.filter((move) => move[0] === selectedPiece[0] && move[1] === selectedPiece[1])
      : [];
    const captureSet = new Set();

    selectedTargets.forEach((move) => {
      const targetPiece = cells?.[move[2]]?.[move[3]];
      if (targetPiece && targetPiece !== ".") {
        captureSet.add(`${move[2]},${move[3]}`);
        return;
      }
      const [row, column] = displayPoint(move[2], move[3]);
      const tx = marginX + column * gapX;
      const ty = marginY + row * gapY;
      const hovered = boardHover?.kind === "xiangqi" && boardHover.row === move[2] && boardHover.col === move[3];
      context.save();
      context.beginPath();
      context.arc(tx, ty, hovered ? 16 : 13, 0, Math.PI * 2);
      context.fillStyle = hovered ? "rgba(34, 197, 139, 0.34)" : "rgba(22, 138, 92, 0.24)";
      context.fill();
      context.beginPath();
      context.arc(tx, ty, hovered ? 8.5 : 7, 0, Math.PI * 2);
      context.fillStyle = "#16a36e";
      context.strokeStyle = "#ecfdf5";
      context.lineWidth = 2;
      context.fill();
      context.stroke();
      context.restore();
    });

    // Draw all static pieces (skip sliding piece during slide, draw it last on top)
    const checkedSide = !replay && !room?.game?.winner && !room?.game?.draw && room?.game?.turn
      && isXiangqiSideInCheck(cells, room.game.turn)
      ? room.game.turn
      : "";
    let slidingPiece = null;
    cells.forEach((row, modelRow) => row.forEach((piece, modelColumn) => {
      if (piece === ".") return;
      if (!replay && xiangqiSlide && xiangqiSlide.toRow === modelRow && xiangqiSlide.toCol === modelColumn) {
        slidingPiece = { piece, modelRow, modelColumn };
        return;
      }
      const isCaptureTarget = captureSet.has(`${modelRow},${modelColumn}`);
      drawXiangqiPiece(modelRow, modelColumn, piece, marginX, marginY, gapX, gapY, null, isCaptureTarget, checkedSide);
    }));

    // Draw sliding piece smoothly on top
    if (!replay && slidingPiece && xiangqiSlide) {
      const rawT = Math.max(0, Math.min(1, (now - xiangqiSlide.start) / xiangqiSlide.duration));
      const easeT = 1 - Math.pow(1 - rawT, 3);
      const [fr, fc] = displayPoint(xiangqiSlide.fromRow, xiangqiSlide.fromCol);
      const [tr, tc] = displayPoint(xiangqiSlide.toRow, xiangqiSlide.toCol);
      const interpX = marginX + (fc + (tc - fc) * easeT) * gapX;
      const interpY = marginY + (fr + (tr - fr) * easeT) * gapY;
      drawXiangqiPiece(
        slidingPiece.modelRow,
        slidingPiece.modelColumn,
        slidingPiece.piece,
        marginX,
        marginY,
        gapX,
        gapY,
        [interpX, interpY],
        false,
        checkedSide,
      );
    }

    // Xiangqi capture shockwave ring & radial crimson/gold sparks
    if (xiangqiCaptureFx && !isLiteEffects()) {
      const t = Math.max(0, Math.min(1, (now - xiangqiCaptureFx.start) / xiangqiCaptureFx.duration));
      const [cr, cc] = displayPoint(xiangqiCaptureFx.row, xiangqiCaptureFx.col);
      const cx = marginX + cc * gapX;
      const cy = marginY + cr * gapY;
      const easeOut = 1 - Math.pow(1 - t, 3);
      const alpha = Math.max(0, 1 - t);

      context.save();
      // Brief center golden flash
      if (t < 0.35) {
        const flashAlpha = (1 - t / 0.35) * 0.52;
        const flashGrad = context.createRadialGradient(cx, cy, 4, cx, cy, gapX * 0.72);
        flashGrad.addColorStop(0, `rgba(255, 236, 179, ${flashAlpha})`);
        flashGrad.addColorStop(0.55, `rgba(239, 68, 68, ${flashAlpha * 0.7})`);
        flashGrad.addColorStop(1, "rgba(239, 68, 68, 0)");
        context.fillStyle = flashGrad;
        context.beginPath();
        context.arc(cx, cy, gapX * 0.72, 0, Math.PI * 2);
        context.fill();
      }
      // Primary crimson shockwave ring
      context.beginPath();
      context.arc(cx, cy, gapX * (0.28 + easeOut * (xiangqiCaptureFx.major ? 0.92 : 0.74)), 0, Math.PI * 2);
      context.strokeStyle = `rgba(239, 68, 68, ${alpha * 0.92})`;
      context.lineWidth = 4.5 * (1 - t * 0.55);
      context.shadowColor = "rgba(239, 68, 68, 0.75)";
      context.shadowBlur = 12;
      context.stroke();
      // Secondary gilded ring
      context.beginPath();
      context.arc(cx, cy, gapX * (0.18 + easeOut * 0.56), 0, Math.PI * 2);
      context.strokeStyle = `rgba(240, 185, 91, ${alpha * 0.9})`;
      context.lineWidth = 2.4 * (1 - t * 0.4);
      context.stroke();
      // Radial sparks
      context.lineCap = "round";
      xiangqiCaptureFx.sparks.forEach((sp) => {
        const dist = easeOut * sp.speed;
        const x1 = cx + Math.cos(sp.angle) * dist;
        const y1 = cy + Math.sin(sp.angle) * dist;
        const x2 = cx + Math.cos(sp.angle) * (dist + sp.len * (1 - t * 0.6));
        const y2 = cy + Math.sin(sp.angle) * (dist + sp.len * (1 - t * 0.6));
        context.strokeStyle = sp.gold
          ? `rgba(253, 224, 71, ${alpha})`
          : `rgba(248, 113, 113, ${alpha})`;
        context.lineWidth = sp.gold ? 2.6 : 2.2;
        context.beginPath();
        context.moveTo(x1, y1);
        context.lineTo(x2, y2);
        context.stroke();
      });
      context.restore();
    }
  }

  function drawXiangqiPiece(modelRow, modelColumn, piece, marginX, marginY, gapX, gapY, overrideXY = null, isCaptureTarget = false, checkedSide = "") {
    const [row, column] = displayPoint(modelRow, modelColumn);
    const isSelected = selectedPiece?.[0] === modelRow && selectedPiece?.[1] === modelColumn;
    const isHovered = boardHover?.kind === "xiangqi" && boardHover.row === modelRow && boardHover.col === modelColumn;
    const baseX = overrideXY ? overrideXY[0] : marginX + column * gapX;
    const baseY = overrideXY ? overrideXY[1] : marginY + row * gapY;
    const lift = isSelected ? -4 : (overrideXY ? -2 : 0);
    const x = baseX;
    const y = baseY + lift;
    const radius = Math.min(gapX, gapY) * 0.415;
    const red = piece === piece.toUpperCase();
    const labels = {
      K: "帅", A: "仕", B: "相", N: "马", R: "车", C: "炮", P: "兵",
      k: "将", a: "士", b: "象", n: "马", r: "车", c: "炮", p: "卒",
    };

    context.save();

    // Check danger crimson halo or Victory/Checkmate halo on Generals
    const isCheckedGeneral = (checkedSide === "red" && piece === "K")
      || (checkedSide === "black" && piece === "k");
    if (isCheckedGeneral) {
      context.beginPath();
      context.arc(x, y, radius + 7, 0, Math.PI * 2);
      context.strokeStyle = "#ef4444";
      context.lineWidth = 4.2;
      context.shadowColor = "rgba(239, 68, 68, 0.92)";
      context.shadowBlur = 18;
      context.stroke();
      context.shadowBlur = 0;
    } else if (room?.game?.winner && (piece === "K" || piece === "k")) {
      const isWinningGeneral = (room.game.winner === "red" && piece === "K")
        || (room.game.winner === "black" && piece === "k");
      context.beginPath();
      context.arc(x, y, radius + 6, 0, Math.PI * 2);
      context.strokeStyle = isWinningGeneral ? "#f0b95b" : "#ef4444";
      context.lineWidth = 4;
      context.shadowColor = isWinningGeneral ? "rgba(240, 185, 91, 0.85)" : "rgba(239, 68, 68, 0.85)";
      context.shadowBlur = 16;
      context.stroke();
      context.shadowBlur = 0;
    }

    // Cast shadow
    context.beginPath();
    context.arc(baseX + 2.5, baseY + (isSelected ? 7.5 : 4.2), radius, 0, Math.PI * 2);
    context.fillStyle = isSelected ? "rgba(28, 16, 4, 0.44)" : "rgba(38, 22, 6, 0.34)";
    context.fill();

    // 3D wooden base lip
    context.beginPath();
    context.arc(x, y + 3, radius, 0, Math.PI * 2);
    context.fillStyle = "#b98a47";
    context.fill();

    // Ivory-wood carved piece face
    const face = context.createRadialGradient(x - radius * 0.3, y - radius * 0.32, radius * 0.08, x, y, radius);
    face.addColorStop(0, "#fff8e7");
    face.addColorStop(0.65, "#f3dba8");
    face.addColorStop(1, "#d9b16e");
    context.beginPath();
    context.arc(x, y, radius, 0, Math.PI * 2);
    context.fillStyle = face;
    context.fill();

    const inkColor = red ? "#b02626" : "#1c2824";

    // Outer beveled rim + concentric engraved inner ring
    context.strokeStyle = "#8d6229";
    context.lineWidth = 1.6;
    context.stroke();

    context.beginPath();
    context.arc(x, y, radius * 0.82, 0, Math.PI * 2);
    context.strokeStyle = inkColor;
    context.lineWidth = 2;
    context.stroke();

    context.beginPath();
    context.arc(x, y, radius * 0.72, 0, Math.PI * 2);
    context.strokeStyle = red ? "rgba(176, 38, 38, 0.3)" : "rgba(28, 40, 36, 0.25)";
    context.lineWidth = 0.9;
    context.stroke();

    // Carved calligraphy text with subtle highlight emboss
    const fontSize = Math.floor(Math.min(gapX, gapY) * 0.46);
    context.font = `700 ${fontSize}px "Songti SC", "STSong", "Noto Serif CJK SC", serif`;
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.fillStyle = "rgba(255, 252, 240, 0.65)";
    context.fillText(labels[piece] || piece, x + 0.8, y + 2);
    context.fillStyle = inkColor;
    context.fillText(labels[piece] || piece, x, y + 1);

    // Selection glowing emerald-gold aura
    if (isSelected) {
      context.beginPath();
      context.arc(x, y, radius + 3.5, 0, Math.PI * 2);
      context.strokeStyle = "#22c58b";
      context.lineWidth = 3.5;
      context.shadowColor = "rgba(34, 197, 139, 0.78)";
      context.shadowBlur = 14;
      context.stroke();
    } else if (isCaptureTarget) {
      context.beginPath();
      context.arc(x, y, radius + 4, 0, Math.PI * 2);
      context.strokeStyle = "#ef4444";
      context.lineWidth = 3.6;
      context.setLineDash([7, 4]);
      context.shadowColor = "rgba(239, 68, 68, 0.75)";
      context.shadowBlur = 12;
      context.stroke();
    } else if (isHovered && !busy && room?.is_player && room?.status === "active") {
      context.beginPath();
      context.arc(x, y, radius + 2.5, 0, Math.PI * 2);
      context.strokeStyle = "rgba(240, 185, 91, 0.8)";
      context.lineWidth = 2.2;
      context.stroke();
    }

    context.restore();
  }

  /* ========================================================================
     Board Pointer Hover Tracking
     ======================================================================== */
  function handleBoardPointerMove(event) {
    if (!room?.game || room.status !== "active" || !room.is_player || busy) {
      let dirty = false;
      if (boardHover) { boardHover = null; dirty = true; }
      if (v4Games?.clearConnect4Hover?.()) dirty = true;
      if (dirty) { drawBoard(); renderBoardHud(); }
      return;
    }
    const rect = board.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = (event.clientX - rect.left) * (logicalBoardWidth() / rect.width);
    const y = (event.clientY - rect.top) * (logicalBoardHeight() / rect.height);
    let nextHover = null;

    if (room.game_type === "connect4") {
      if (room.game.turn === room.game.human_color) {
        if (v4Games?.hoverConnect4?.(x, logicalBoardWidth(), logicalBoardHeight())) {
          drawBoard();
        }
      } else if (v4Games?.clearConnect4Hover?.()) {
        drawBoard();
      }
      return;
    }

    if (room.game_type === "gomoku" && room.game.turn === room.game.human_color) {
      const margin = 48;
      const gap = (logicalBoardWidth() - margin * 2) / 14;
      const col = Math.round((x - margin) / gap);
      const row = Math.round((y - margin) / gap);
      if (row >= 0 && row <= 14 && col >= 0 && col <= 14 && !room.game.board?.[row]?.[col]) {
        nextHover = { kind: "gomoku", row, col };
      }
    } else if (room.game_type === "othello" && room.game.turn === room.game.human_color) {
      const margin = 40;
      const cell = (logicalBoardWidth() - margin * 2) / 8;
      const col = Math.floor((x - margin) / cell);
      const row = Math.floor((y - margin) / cell);
      const legal = Array.isArray(room.game.legal_moves) ? room.game.legal_moves : [];
      if (legal.some(([lr, lc]) => lr === row && lc === col)) {
        const flips = othelloFlips(room.game.board || [], row, col, room.game.human_color);
        nextHover = { kind: "othello", row, col, flips, flipCount: flips.length };
      }
    } else if (room.game_type === "tictactoe" && room.game.turn === room.game.human_mark) {
      const inset = 56;
      const cell = (logicalBoardWidth() - inset * 2) / 3;
      const col = Math.floor((x - inset) / cell);
      const row = Math.floor((y - inset) / cell);
      if (row >= 0 && row <= 2 && col >= 0 && col <= 2 && !room.game.board?.[row]?.[col]) {
        nextHover = { kind: "tictactoe", row, col };
      }
    } else if (room.game_type === "xiangqi" && room.game.turn === room.game.human_side) {
      const marginX = 54;
      const marginY = 48;
      const gapX = (logicalBoardWidth() - marginX * 2) / 8;
      const gapY = (logicalBoardHeight() - marginY * 2) / 9;
      const dc = Math.round((x - marginX) / gapX);
      const dr = Math.round((y - marginY) / gapY);
      if (dr >= 0 && dr <= 9 && dc >= 0 && dc <= 8) {
        const [row, col] = modelPoint(dr, dc);
        nextHover = { kind: "xiangqi", row, col };
      }
    }

    const changed = JSON.stringify(nextHover) !== JSON.stringify(boardHover);
    if (changed) {
      boardHover = nextHover;
      drawBoard();
      if (room.game_type === "othello") renderBoardHud();
    }
  }

  function handleBoardPointerLeave() {
    let dirty = false;
    if (boardHover) {
      boardHover = null;
      dirty = true;
    }
    if (v4Games?.clearConnect4Hover?.()) {
      dirty = true;
    }
    if (!dirty) return;
    drawBoard();
    if (room?.game_type === "othello") renderBoardHud();
  }

  /* ========================================================================
     Seat Actions & Move Submission (Preserving Optimistic Rendering Contracts)
     ======================================================================== */
  async function seatAction() {
    if (busy || !room) return;
    busy = true;
    renderSeat();
    try {
      const extraStart = {
        ...(v9Games?.getStartPayload?.(room.game_type) || {}),
        ...(v10Games?.getStartPayload?.(room.game_type) || {}),
        ...(v13GamesA?.getStartPayload?.(room.game_type) || {}),
        ...(v13GamesB?.getStartPayload?.(room.game_type) || {}),
        ...(v15GamesA?.getStartPayload?.(room.game_type) || {}),
        ...(v15GamesB?.getStartPayload?.(room.game_type) || {}),
        ...(v15GamesC?.getStartPayload?.(room.game_type) || {}),
        ...getV20StartPayload(room.game_type),
      };
      if (!room.is_player) {
        await request("POST", "claim", { visitor_token: visitorToken, side: selectedSide, ...extraStart });
      } else if (room.status === "setup") {
        await request("POST", "start", { visitor_token: visitorToken, side: selectedSide, ...extraStart });
      } else if (room.status === "finished") {
        const rematchBody = isClassicSideGame(room.game_type)
          ? { visitor_token: visitorToken, side: selectedSide }
          : { visitor_token: visitorToken };
        await request("POST", "rematch", rematchBody);
      }
      await loadState();
    } catch (error) {
      showToast(error?.message || "操作失败");
    } finally {
      busy = false;
      renderSeat();
    }
  }

  async function switchOpeningSide(nextSide) {
    if (busy || !room || !canSwitchOpeningSide(room)) return;
    busy = true;
    renderSeat();
    renderTurn();
    try {
      const data = await request("POST", "switch-side", {
        visitor_token: visitorToken,
        side: nextSide,
      });
      if (data?.room) {
        setRoom(data.room);
      } else {
        await loadState();
      }
      const liveSide = currentRoomSideValue(room);
      if (liveSide) applySelectedSide(liveSide);
      render();
      if (room?.game_type === "gomoku" && Array.isArray(room?.game?.last_move)) {
        const [r, c] = room.game.last_move;
        animateGomokuDrops([{ row: r, column: c }]);
      }
      showToast(data?.bot_first ? "已切换为 Bot 先手" : "本局由你先手");
    } catch (error) {
      const liveSide = currentRoomSideValue(room);
      if (liveSide) applySelectedSide(liveSide);
      showToast(error?.message || "切换先后手失败");
    } finally {
      busy = false;
      renderSeat();
      renderTurn();
    }
  }

  async function moveAt(event) {
    if (suppressNextBoardClick) {
      suppressNextBoardClick = false;
      return;
    }
    if (busy || !room?.is_player || room.status !== "active" || !room.game) return;
    if (room.game_type === "gomoku" && (pendingGomokuMoves.length || gomokuDragCommitTimer)) return;
    if ([
      "pig_dice", "turtle_soup", "draw_guess", "blackjack",
      "liars_dice", "battleship", "mastermind", "twenty_questions",
      "fate_roulette", "ludo", "liars_bar", "old_maid", "custom_board", "truth_or_dare",
      ...V7_COOP_GAMES,
      ...V9_GAMES,
      ...V10_GAMES,
      ...V13_GAMES,
      ...V15_GAMES,
      ...V20_ALL_GAMES,
    ].includes(room.game_type)) return;
    if (room.game_type === "connect4") {
      const rect = board.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const x = (event.clientX - rect.left) * (logicalBoardWidth() / rect.width);
      busy = true;
      try {
        await v4Games?.moveConnect4(x, logicalBoardWidth(), logicalBoardHeight(), (val) => { pendingMove = val; });
      } finally {
        busy = false;
        render();
      }
      return;
    }
    if (room.game_type === "xiangqi") await moveXiangqi(event);
    else if (room.game_type === "tictactoe") await moveTicTacToe(event);
    else if (room.game_type === "othello") await moveOthello(event);
    else await moveGomoku(event);
  }

  async function moveOthello(event) {
    if (room.game.turn !== room.game.human_color) return;
    const rect = board.getBoundingClientRect();
    const scaleX = logicalBoardWidth() / rect.width;
    const scaleY = logicalBoardHeight() / rect.height;
    const x = (event.clientX - rect.left) * scaleX;
    const y = (event.clientY - rect.top) * scaleY;
    const margin = 40;
    const cell = (logicalBoardWidth() - margin * 2) / 8;
    const column = Math.floor((x - margin) / cell);
    const row = Math.floor((y - margin) / cell);
    if (row < 0 || row > 7 || column < 0 || column > 7) return;
    const legal = Array.isArray(room.game.legal_moves) ? room.game.legal_moves : [];
    if (!legal.some(([legalRow, legalColumn]) => legalRow === row && legalColumn === column)) {
      showToast("这里不能夹住对方棋子，请选择带提示点的位置");
      return;
    }
    busy = true;
    boardHover = null;
    SoundFX.flip();
    pendingMove = { kind: "othello", row, column, color: room.game.human_color };
    render();
    try {
      const data = await request("POST", "move", { visitor_token: visitorToken, row, column });
      pendingMove = null;
      setRoom(data.room);
      render();
    } catch (error) {
      pendingMove = null;
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "无法落子");
    } finally {
      busy = false;
      render();
    }
  }

  async function moveTicTacToe(event) {
    if (room.game.turn !== room.game.human_mark) return;
    const rect = board.getBoundingClientRect();
    const scaleX = logicalBoardWidth() / rect.width;
    const scaleY = logicalBoardHeight() / rect.height;
    const x = (event.clientX - rect.left) * scaleX;
    const y = (event.clientY - rect.top) * scaleY;
    const inset = 56;
    const cell = (logicalBoardWidth() - inset * 2) / 3;
    const column = Math.floor((x - inset) / cell);
    const row = Math.floor((y - inset) / cell);
    if (row < 0 || row > 2 || column < 0 || column > 2) return;
    if (room.game.board?.[row]?.[column]) {
      showToast("这个位置已经有棋子了");
      return;
    }
    busy = true;
    boardHover = null;
    SoundFX.chime();
    pendingMove = { kind: "tictactoe", row, column, mark: room.game.human_mark };
    render();
    try {
      const data = await request("POST", "move", { visitor_token: visitorToken, row, column });
      pendingMove = null;
      setRoom(data.room);
      render();
    } catch (error) {
      pendingMove = null;
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "无法落子");
    } finally {
      busy = false;
      render();
    }
  }

  function canUsePlayfulGomokuDrag() {
    const guestSeated = Array.isArray(room?.guest_bots) && room.guest_bots.length > 0;
    return Boolean(room?.gomoku_playful_drag && !room?.multiplayer_enabled && !guestSeated);
  }

  function syncGomokuTray() {
    const tray = document.getElementById("gomokuTray");
    if (!tray) return;
    const isGomoku = room?.game_type === "gomoku";
    tray.hidden = !isGomoku;
    if (!isGomoku) {
      tray.classList.remove("is-playful");
      return;
    }
    const game = room.game;
    const playful = canUsePlayfulGomokuDrag();
    tray.classList.toggle("is-playful", playful);
    const humanPiece = document.getElementById("gomokuHumanPiece");
    const botPiece = document.getElementById("gomokuBotPiece");
    const hint = document.getElementById("gomokuTrayHint");
    const humanColor = Number(game?.human_color || 1);
    const botColor = Number(game?.bot_color || 2);
    const activePlay = Boolean(room.is_player && room.status === "active" && game && !game.finished && !busy);

    if (humanPiece) {
      humanPiece.classList.toggle("black", humanColor === 1);
      humanPiece.classList.toggle("white", humanColor !== 1);
      const labelEl = humanPiece.querySelector("span:last-child");
      if (labelEl) labelEl.textContent = `玩家棋子（${humanColor === 1 ? "黑" : "白"}）`;
      humanPiece.disabled = !activePlay || game.turn !== humanColor;
    }
    if (botPiece) {
      botPiece.hidden = !playful;
      botPiece.classList.toggle("black", botColor === 1);
      botPiece.classList.toggle("white", botColor !== 1);
      const labelEl = botPiece.querySelector("span:last-child");
      if (labelEl) labelEl.textContent = `Bot 棋子（${botColor === 1 ? "黑" : "白"}）`;
      botPiece.disabled = !activePlay;
    }
    if (hint) {
      if (!room.is_player) {
        hint.textContent = "入座成为玩家后可拖拽或点击落子";
      } else if (game?.finished || room.status === "finished") {
        hint.textContent = "本局已结束，可使用下方复盘或再来一局";
      } else if (playful && pendingGomokuMoves.length === 1) {
        hint.textContent = "已放己方棋子，可立即补拖 Bot 棋子完成双落";
      } else if (playful) {
        hint.textContent = "趣味拖拽已开启：支持快拖己子 + Bot 子双落，Bot 回合可拖子或长按代下";
      } else {
        hint.textContent = "支持拖拽己方棋子或直接点击交叉点落子";
      }
    }
  }

  function animateBoardChange() {
    if (!boardStage || !room?.game || isLiteEffects()) return;
    if (!["gomoku", "xiangqi", "tictactoe", "othello", "connect4"].includes(room.game_type)) return;
    const move = room.game.last_move;
    const moveKey = Array.isArray(move) ? move.join(",") : String(move ?? "");
    const signature = `${room.game_type}:${room.game.move_count ?? ""}:${moveKey}:${room.status}`;
    if (!lastBoardSignature) {
      lastBoardSignature = signature;
      return;
    }
    if (signature === lastBoardSignature) return;
    lastBoardSignature = signature;
    pulse(boardStage, "board-updated", 480);
  }

  function gomokuPointFromClient(clientX, clientY) {
    const rect = board.getBoundingClientRect();
    if (!rect.width || !rect.height) return { row: -1, column: -1 };
    const size = logicalBoardWidth();
    const scale = size / rect.width;
    const x = (clientX - rect.left) * scale;
    const y = (clientY - rect.top) * scale;
    const margin = 48;
    const gap = (size - margin * 2) / 14;
    return {
      row: Math.round((y - margin) / gap),
      column: Math.round((x - margin) / gap),
    };
  }

  function gomokuPointIsValid(point) {
    return Boolean(point && point.row >= 0 && point.row <= 14 && point.column >= 0 && point.column <= 14);
  }

  function gomokuColorForToken(token) {
    return token === "bot" ? Number(room?.game?.bot_color || 2) : Number(room?.game?.human_color || 1);
  }

  function queueGomokuDrag(point, token) {
    const color = gomokuColorForToken(token);
    if (!gomokuPointIsValid(point) || room?.game?.board?.[point.row]?.[point.column]) {
      showToast("把棋子放在空的交叉点上");
      return;
    }
    if (pendingGomokuMoves.some((move) => move.row === point.row && move.column === point.column)) {
      showToast("这两枚棋子不能落在同一个位置");
      return;
    }
    const playful = canUsePlayfulGomokuDrag();
    const isBotTurn = room?.game?.turn === room?.game?.bot_color;
    if (token === "bot" && !playful) {
      showToast("当前房间未开启五子棋趣味双落 / 代下");
      return;
    }
    if (isBotTurn) {
      if (!playful || token !== "bot") {
        showToast("当前轮到对方思考，请稍候");
        return;
      }
      pendingGomokuMoves = [{ ...point, color, token: "bot" }];
      SoundFX.wood();
      submitGomokuDrag();
      return;
    }
    if (pendingGomokuMoves.length === 0 && token === "bot") {
      showToast("双落请先拖己方棋子，再补拖 Bot 棋子");
      return;
    }
    if (pendingGomokuMoves.length === 1 && token !== "bot") {
      showToast("第二枚请拖 Bot 棋子完成双落");
      return;
    }
    pendingGomokuMoves.push({ ...point, color, token });
    SoundFX.wood();
    render();
    window.clearTimeout(gomokuDragCommitTimer);
    gomokuDragCommitTimer = 0;
    if (!playful || pendingGomokuMoves.length >= 2) {
      submitGomokuDrag();
    } else {
      gomokuDragCommitTimer = window.setTimeout(() => {
        gomokuDragCommitTimer = 0;
        submitGomokuDrag();
      }, 360);
    }
  }

  async function submitGomokuDrag() {
    if (busy || !pendingGomokuMoves.length || !room?.game) return;
    const moves = pendingGomokuMoves.slice(0, 2);
    pendingGomokuMoves = moves;
    busy = true;
    boardHover = null;
    render();
    const first = moves[0];
    const second = moves[1];
    const playful = canUsePlayfulGomokuDrag();
    const interaction = playful && room.game.turn === room.game.bot_color
      ? "drag_assist"
      : (playful && second && first.token === "human" && second.token === "bot" ? "drag_pair" : "drag");
    const payload = {
      visitor_token: visitorToken,
      row: first.row,
      column: first.column,
      interaction,
    };
    if (interaction === "drag_pair" && second) {
      payload.pair_row = second.row;
      payload.pair_column = second.column;
    }
    try {
      const data = await request("POST", "move", payload);
      pendingGomokuMoves = [];
      setRoom(data.room);
      render();
      const settledMoves = [first];
      if (interaction === "drag_pair" && second) {
        settledMoves.push(second);
      } else {
        const lastMove = data.room?.game?.last_move;
        if (Array.isArray(lastMove) && (lastMove[0] !== first.row || lastMove[1] !== first.column)) {
          settledMoves.push({ row: lastMove[0], column: lastMove[1] });
        }
      }
      animateGomokuDrops(settledMoves);
    } catch (error) {
      pendingGomokuMoves = [];
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "这枚棋子暂时放不上去");
    } finally {
      busy = false;
      render();
    }
  }

  function beginGomokuDrag(event) {
    if (
      busy
      || room?.game_type !== "gomoku"
      || !room?.is_player
      || room.status !== "active"
      || !room.game
      || room.game.finished
    ) return;
    const button = event.currentTarget;
    if (button?.disabled) return;
    const colorToken = button?.dataset?.pieceColor === "bot" ? "bot" : "human";
    if (colorToken === "bot" && !canUsePlayfulGomokuDrag()) return;
    if (colorToken === "human" && room.game.turn !== room.game.human_color) {
      showToast("当前轮到对方思考，请稍候");
      return;
    }
    if (
      colorToken === "bot"
      && room.game.turn === room.game.human_color
      && !(pendingGomokuMoves.length === 1 && pendingGomokuMoves[0].token === "human")
    ) {
      showToast("双落请先拖己方棋子，再补拖 Bot 棋子");
      return;
    }
    event.preventDefault();
    cancelGomokuDrag();
    gomokuDrag = {
      pointerId: event.pointerId,
      token: colorToken,
      color: gomokuColorForToken(colorToken),
      button,
      hoverPoint: null,
    };
    button.classList.add("is-dragging");
    boardStage?.classList.add("is-gomoku-dragging");
    updateGomokuDrag(event);
    window.addEventListener("pointermove", updateGomokuDrag, { passive: false });
    window.addEventListener("pointerup", finishGomokuDrag);
    window.addEventListener("pointercancel", cancelGomokuDrag);
  }

  function updateGomokuDrag(event) {
    if (!gomokuDrag) return;
    if (event.pointerId !== undefined && gomokuDrag.pointerId !== undefined && event.pointerId !== gomokuDrag.pointerId) {
      return;
    }
    event.preventDefault?.();
    const point = gomokuPointFromClient(event.clientX, event.clientY);
    const nextHover = gomokuPointIsValid(point) ? point : null;
    const prevHover = gomokuDrag.hoverPoint;
    if (prevHover?.row !== nextHover?.row || prevHover?.column !== nextHover?.column) {
      gomokuDrag.hoverPoint = nextHover;
      drawBoard();
    }
  }

  function clearGomokuDragListeners() {
    window.removeEventListener("pointermove", updateGomokuDrag);
    window.removeEventListener("pointerup", finishGomokuDrag);
    window.removeEventListener("pointercancel", cancelGomokuDrag);
    gomokuDrag?.button?.classList.remove("is-dragging");
    boardStage?.classList.remove("is-gomoku-dragging");
  }

  function cancelGomokuDrag(event) {
    if (!gomokuDrag) return;
    if (event?.pointerId !== undefined && gomokuDrag.pointerId !== undefined && event.pointerId !== gomokuDrag.pointerId) {
      return;
    }
    clearGomokuDragListeners();
    gomokuDrag = null;
    if (room?.game_type === "gomoku") drawBoard();
  }

  function finishGomokuDrag(event) {
    if (!gomokuDrag) return;
    if (event?.pointerId !== undefined && gomokuDrag.pointerId !== undefined && event.pointerId !== gomokuDrag.pointerId) {
      return;
    }
    const drag = gomokuDrag;
    clearGomokuDragListeners();
    gomokuDrag = null;
    const point = gomokuPointFromClient(event.clientX, event.clientY);
    if (gomokuPointIsValid(point)) {
      queueGomokuDrag(point, drag.token);
    } else {
      drawBoard();
      showToast("把棋子拖到棋盘交叉点上");
    }
  }

  async function moveGomoku(event) {
    if (room.game.turn !== room.game.human_color) return;
    const { row, column } = gomokuPointFromClient(event.clientX, event.clientY);
    if (!gomokuPointIsValid({ row, column })) return;
    if (room.game.board?.[row]?.[column]) {
      showToast("这个位置已经有棋子了");
      return;
    }
    busy = true;
    boardHover = null;
    SoundFX.wood();
    pendingMove = { kind: "gomoku", row, column, color: room.game.human_color };
    render();
    try {
      const data = await request("POST", "move", { visitor_token: visitorToken, row, column });
      pendingMove = null;
      setRoom(data.room);
      render();
      const settledMoves = [{ row, column }];
      const botMove = data.room?.game?.last_move;
      if (Array.isArray(botMove) && (botMove[0] !== row || botMove[1] !== column)) {
        settledMoves.push({ row: botMove[0], column: botMove[1] });
      }
      animateGomokuDrops(settledMoves);
    } catch (error) {
      pendingMove = null;
      try { await loadState(); } catch (_syncError) { /* polling will retry */ }
      showToast(error?.message || "无法落子");
    } finally {
      busy = false;
      render();
    }
  }

  function beginBoardLongPress(event) {
    if (room?.game_type === "xiangqi") {
      beginXiangqiDrag(event);
      return;
    }
    if (
      room?.game_type !== "gomoku"
      || !canUsePlayfulGomokuDrag()
      || busy
      || !room?.is_player
      || room.status !== "active"
      || !room.game
      || room.game.finished
    ) return;
    const isBotTurn = room.game.turn === room.game.bot_color;
    const completingPair = room.game.turn === room.game.human_color
      && pendingGomokuMoves.length === 1
      && pendingGomokuMoves[0].token === "human";
    if (!isBotTurn && !completingPair) return;
    const point = gomokuPointFromClient(event.clientX, event.clientY);
    if (!gomokuPointIsValid(point) || room.game.board?.[point.row]?.[point.column]) return;
    window.clearTimeout(boardLongPressTimer);
    boardLongPressTimer = window.setTimeout(() => {
      boardLongPressTimer = 0;
      if (busy || !canUsePlayfulGomokuDrag() || room.game?.board?.[point.row]?.[point.column]) return;
      suppressNextBoardClick = true;
      pulse(boardStage, "board-long-press", 520);
      queueGomokuDrag(point, "bot");
    }, 520);
  }

  function cancelBoardLongPress() {
    window.clearTimeout(boardLongPressTimer);
    boardLongPressTimer = 0;
  }

  function xiangqiPointFromClient(clientX, clientY) {
    const rect = board.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    const width = logicalBoardWidth();
    const height = logicalBoardHeight();
    const scaleX = width / rect.width;
    const scaleY = height / rect.height;
    const marginX = 54;
    const marginY = 48;
    const gapX = (width - marginX * 2) / 8;
    const gapY = (height - marginY * 2) / 9;
    const displayColumn = Math.round(((clientX - rect.left) * scaleX - marginX) / gapX);
    const displayRow = Math.round(((clientY - rect.top) * scaleY - marginY) / gapY);
    if (displayRow < 0 || displayRow > 9 || displayColumn < 0 || displayColumn > 8) return null;
    const [row, column] = modelPoint(displayRow, displayColumn);
    return { row, column, displayRow, displayColumn };
  }

  function beginXiangqiDrag(event) {
    if (busy || !room?.is_player || room.status !== "active" || !room.game || room.game.finished) return;
    if (room.game.turn !== room.game.human_side) return;
    const point = xiangqiPointFromClient(event.clientX, event.clientY);
    if (!point) return;
    const legal = Array.isArray(room.game.legal_moves) ? room.game.legal_moves : [];
    if (!legal.some((move) => move[0] === point.row && move[1] === point.column)) return;
    xiangqiDragStart = { x: event.clientX, y: event.clientY, point };
    selectedPiece = [point.row, point.column];
    drawBoard();
  }

  function finishXiangqiDrag(event) {
    if (!xiangqiDragStart) return;
    const start = xiangqiDragStart;
    xiangqiDragStart = null;
    const distance = Math.hypot(event.clientX - start.x, event.clientY - start.y);
    if (distance < 8) return;
    const target = xiangqiPointFromClient(event.clientX, event.clientY);
    if (!target) return;
    suppressNextBoardClick = true;
    moveXiangqi(event);
  }

  async function moveXiangqi(event) {
    if (room.game.turn !== room.game.human_side) return;
    const rect = board.getBoundingClientRect();
    const scaleX = logicalBoardWidth() / rect.width;
    const scaleY = logicalBoardHeight() / rect.height;
    const x = (event.clientX - rect.left) * scaleX;
    const y = (event.clientY - rect.top) * scaleY;
    const marginX = 54;
    const marginY = 48;
    const gapX = (logicalBoardWidth() - marginX * 2) / 8;
    const gapY = (logicalBoardHeight() - marginY * 2) / 9;
    const displayColumn = Math.round((x - marginX) / gapX);
    const displayRow = Math.round((y - marginY) / gapY);
    if (displayRow < 0 || displayRow > 9 || displayColumn < 0 || displayColumn > 8) return;
    const [row, column] = modelPoint(displayRow, displayColumn);
    const legal = Array.isArray(room.game.legal_moves) ? room.game.legal_moves : [];
    if (selectedPiece) {
      const move = legal.find((item) => (
        item[0] === selectedPiece[0] && item[1] === selectedPiece[1]
        && item[2] === row && item[3] === column
      ));
      if (move) {
        busy = true;
        boardHover = null;
        const movingPiece = room.game.board?.[move[0]]?.[move[1]] || "";
        const baseMoveCount = Number(room.game.move_count || 0);
        const capturedTarget = room.game.board?.[move[2]]?.[move[3]];
        if (capturedTarget && capturedTarget !== ".") {
          SoundFX.capture();
          const major = ["r", "c", "n"].includes(String(capturedTarget).toLowerCase());
          spawnXiangqiCaptureFx(move[2], move[3], major);
        } else {
          SoundFX.wood();
        }
        pendingMove = {
          kind: "xiangqi",
          from_row: move[0],
          from_column: move[1],
          to_row: move[2],
          to_column: move[3],
          piece: movingPiece,
          baseMoveCount,
        };
        lastOptimisticXiangqiMoveKey = `${baseMoveCount + 1}:${move[0]},${move[1]},${move[2]},${move[3]}`;
        if (!isLiteEffects()) {
          xiangqiSlide = {
            fromRow: move[0],
            fromCol: move[1],
            toRow: move[2],
            toCol: move[3],
            start: performance.now(),
            duration: 210,
          };
          startBoardAnimation();
        }
        selectedPiece = null;
        render();
        try {
          const submittedMove = pendingMove;
          const data = await request("POST", "move", {
            visitor_token: visitorToken,
            from_row: submittedMove.from_row,
            from_column: submittedMove.from_column,
            to_row: submittedMove.to_row,
            to_column: submittedMove.to_column,
          });
          if (
            Array.isArray(prevBoardSnapshot)
            && submittedMove?.kind === "xiangqi"
            && Number(room?.game?.move_count || 0) <= submittedMove.baseMoveCount
          ) {
            const movedPiece = prevBoardSnapshot[submittedMove.from_row]?.[submittedMove.from_column];
            if (movedPiece && movedPiece !== ".") {
              prevBoardSnapshot[submittedMove.to_row][submittedMove.to_column] = movedPiece;
              prevBoardSnapshot[submittedMove.from_row][submittedMove.from_column] = ".";
            }
          }
          pendingMove = null;
          setRoom(data.room);
          render();
        } catch (error) {
          pendingMove = null;
          lastOptimisticXiangqiMoveKey = "";
          try { await loadState(); } catch (_syncError) { /* polling will retry */ }
          showToast(error?.message || "无法走棋");
        } finally {
          busy = false;
          render();
        }
        return;
      }
    }
    const selectable = legal.some((item) => item[0] === row && item[1] === column);
    selectedPiece = selectable ? [row, column] : null;
    if (selectable) SoundFX.chime();
    if (!selectable && room.game.board?.[row]?.[column] !== ".") showToast("当前不能移动这枚棋子");
    renderBoardHud();
    drawBoard();
  }

  /* ========================================================================
     Event Wiring & Bootstrap
     ======================================================================== */
  document.getElementById("themeToggle")?.addEventListener("click", () => {
    applyTheme(currentTheme === "light" ? "dark" : "light", true);
  });
  document.getElementById("perfToggle")?.addEventListener("click", () => {
    const nextMode = currentPerf === "lite" ? "full" : "lite";
    applyPerfMode(nextMode, true);
    showToast(nextMode === "lite" ? "已切换为精简模式（关闭光效与重动画）" : "已切换为华丽模式（开启完整动效）");
  });
  document.getElementById("soundToggle")?.addEventListener("click", () => {
    applySoundPreference(!soundEnabled);
    if (soundEnabled) SoundFX.chime();
  });
  document.getElementById("connPill")?.addEventListener("click", probeHealthLatency);
  document.getElementById("roomIdCopy")?.addEventListener("click", () => {
    if (room?.room_id) copyText(room.room_id, `已复制房间号：${room.room_id}`);
  });
  document.getElementById("copyIdentityToken")?.addEventListener("click", () => {
    const token = room?.identity_token || "";
    if (!token) return;
    copyText(`绑定玩家 ${token}`, "已复制绑定指令，去 QQ 发送即可完成身份绑定");
  });

  document.querySelectorAll("[data-side]").forEach((button) => {
    button.addEventListener("click", () => {
      if (busy) return;
      const nextSide = button.dataset.side || "";
      applySelectedSide(nextSide);
      if (canSwitchOpeningSide(room)) {
        const liveSide = currentRoomSideValue(room);
        if (nextSide === "random" || (nextSide && nextSide !== liveSide)) {
          switchOpeningSide(nextSide);
        }
      }
    });
  });
  document.querySelectorAll("[data-room-view]").forEach((button) => {
    button.addEventListener("click", () => setRoomView(button.dataset.roomView, true));
  });
  document.getElementById("seatAction").addEventListener("click", seatAction);
  document.getElementById("leaveSeatBtn")?.addEventListener("click", leaveSeat);
  document.getElementById("rememberIdentity").addEventListener("change", (event) => {
    window.localStorage.setItem(rememberIdentityKey, event.target.checked ? "1" : "0");
  });
  document.getElementById("forgetIdentity").addEventListener("click", forgetTrustedIdentity);
  document.getElementById("chatComposer").addEventListener("submit", submitChat);
  document.getElementById("chatMentionBtn")?.addEventListener("click", () => {
    if (chatBusy) return;
    chatMentionActive = !chatMentionActive;
    render();
    chatInput.focus();
  });
  document.getElementById("chatModeToggle")?.addEventListener("click", toggleChatBotMode);
  chatInput.addEventListener("keydown", (event) => {
    if (event.isComposing || event.keyCode === 229) return;
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      document.getElementById("chatComposer").requestSubmit();
    }
  });
  chatInput.addEventListener("input", () => {
    chatInput.style.height = "auto";
    chatInput.style.height = `${Math.min(chatInput.scrollHeight, 126)}px`;
  });

  // Turtle Soup dedicated Answer Bar (回答栏) bindings
  document.querySelectorAll("[data-soup-mode]").forEach((btn) => {
    btn.addEventListener("click", () => submitSoupMode(btn.dataset.soupMode || "bot_host"));
  });
  document.getElementById("soupPlayInput")?.addEventListener("keydown", (event) => {
    if (event.isComposing || event.keyCode === 229) return;
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (room?.game_type !== "turtle_soup") return;
      const playerHosted = room?.game?.mode === "player_host" || room?.turtle_soup_mode === "player_host";
      if (playerHosted) {
        submitSoupReverse();
      } else if (event.ctrlKey || event.metaKey) {
        submitSoupAnswer();
      } else {
        submitSoupQuestion();
      }
    }
  });
  document.getElementById("soupPlayInput")?.addEventListener("input", () => {
    if (soupGiveUpArmed) {
      disarmSoupGiveUp();
      renderTurtleSoup();
    }
  });
  document.getElementById("soupAskBtn")?.addEventListener("click", submitSoupQuestion);
  document.getElementById("soupGuessBtn")?.addEventListener("click", submitSoupAnswer);
  document.getElementById("soupHintBtn")?.addEventListener("click", submitSoupHint);
  document.getElementById("soupReverseBtn")?.addEventListener("click", () => submitSoupReverse());
  document.getElementById("soupCorrectBtn")?.addEventListener("click", submitSoupCorrect);
  document.getElementById("soupGiveUpBtn")?.addEventListener("click", submitSoupGiveUp);
  document.querySelectorAll("[data-soup-quick]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const quick = btn.dataset.soupQuick || "";
      if (quick) submitSoupReverse(quick);
    });
  });

  const diceRollAction = document.getElementById("diceRollAction");
  diceRollAction.addEventListener("click", () => diceAction("roll"));
  diceRollAction.addEventListener("pointerdown", () => diceRollAction.classList.add("is-pressed"));
  ["pointerup", "pointercancel", "pointerleave"].forEach((name) => {
    diceRollAction.addEventListener(name, () => diceRollAction.classList.remove("is-pressed"));
  });
  document.getElementById("diceHoldAction").addEventListener("click", () => diceAction("hold"));
  const blackjackHitAction = document.getElementById("blackjackHitAction");
  const blackjackStandAction = document.getElementById("blackjackStandAction");
  blackjackHitAction.addEventListener("click", () => blackjackAction("hit"));
  blackjackStandAction.addEventListener("click", () => blackjackAction("stand"));
  [
    [blackjackHitAction, "hit"],
    [blackjackStandAction, "stand"],
  ].forEach(([target, action]) => {
    target.addEventListener("dragover", (event) => {
      if (target.disabled) return;
      event.preventDefault();
      target.classList.add("drop-ready");
    });
    target.addEventListener("dragleave", () => target.classList.remove("drop-ready"));
    target.addEventListener("drop", (event) => {
      event.preventDefault();
      target.classList.remove("drop-ready");
      if (target.disabled) return;
      if (event.dataTransfer?.getData("application/x-game-action") === "hit") blackjackAction(action);
    });
  });

  document.querySelectorAll("[data-swatch]").forEach((btn) => {
    btn.addEventListener("click", () => {
      drawEraserActive = false;
      drawLastColor = btn.dataset.swatch;
      document.getElementById("drawColor").value = drawLastColor;
      syncDrawSwatches(drawLastColor);
    });
  });
  document.getElementById("drawColor").addEventListener("input", (event) => {
    drawEraserActive = false;
    drawLastColor = event.target.value;
    syncDrawSwatches(drawLastColor);
  });
  document.getElementById("drawWidth").addEventListener("input", updateBrushPreview);
  document.getElementById("drawEraser")?.addEventListener("click", () => {
    drawEraserActive = !drawEraserActive;
    syncDrawSwatches(drawLastColor);
  });

  drawCanvas.addEventListener("pointerdown", beginDrawing);
  drawCanvas.addEventListener("pointermove", continueDrawing);
  drawCanvas.addEventListener("pointerup", finishDrawing);
  drawCanvas.addEventListener("pointercancel", finishDrawing);
  document.getElementById("drawUndo").addEventListener("click", () => changeDrawing(drawStrokes.slice(0, -1)));
  document.getElementById("drawClear").addEventListener("click", () => changeDrawing([]));
  document.getElementById("drawGuessAction").addEventListener("click", guessDrawing);

  board.addEventListener("click", moveAt);
  board.addEventListener("pointerdown", beginBoardLongPress);
  board.addEventListener("pointerup", cancelBoardLongPress);
  board.addEventListener("pointerup", finishXiangqiDrag);
  board.addEventListener("pointercancel", cancelBoardLongPress);
  board.addEventListener("pointercancel", () => { xiangqiDragStart = null; });
  board.addEventListener("pointermove", handleBoardPointerMove);
  board.addEventListener("pointerleave", cancelBoardLongPress);
  board.addEventListener("pointerleave", handleBoardPointerLeave);
  document.querySelectorAll(".tray-piece").forEach((piece) => {
    piece.addEventListener("pointerdown", beginGomokuDrag);
    piece.addEventListener("dragstart", (event) => event.preventDefault());
  });

  window.addEventListener("resize", () => {
    if (room) {
      drawBoard();
      if (room.game_type === "ludo") v5Games?.drawLudoCanvas?.();
      if (V9_GAMES.includes(room.game_type)) v9Games?.redrawActiveCanvas?.();
      if (V10_GAMES.includes(room.game_type)) v10Games?.redrawActiveCanvas?.();
      if (V13_GAMES_A.includes(room.game_type)) v13GamesA?.redrawActiveCanvas?.();
      if (V13_GAMES_B.includes(room.game_type)) v13GamesB?.redrawActiveCanvas?.();
      if (V15_A_GAMES.includes(room.game_type)) v15GamesA?.redrawActiveCanvas?.();
      if (V15_B_GAMES.includes(room.game_type)) v15GamesB?.redrawActiveCanvas?.();
      if (V15_C_GAMES.includes(room.game_type)) v15GamesC?.redrawActiveCanvas?.();
      redrawActiveV20Canvas();
    }
  });

  window.addEventListener("storage", (event) => {
    if (event.key === themeStorageKey && (event.newValue === "light" || event.newValue === "dark")) {
      if (event.newValue !== currentTheme) applyTheme(event.newValue, true);
    } else if (event.key === perfStorageKey && (event.newValue === "lite" || event.newValue === "full")) {
      explicitPerfChoice = event.newValue;
      if (event.newValue !== currentPerf) applyPerfMode(event.newValue, false);
    }
  });

  window.addEventListener("pagehide", (event) => {
    if (!event.persisted) notifyLeave();
  });

  // Lightweight smooth UI countdown tick (no network overhead)
  window.setInterval(() => {
    if (!room) return;
    if (room.game_type === "turtle_soup") updateTurtleSoupCountdown();
    else if (room.game_type === "blackjack") updateBlackjackCountdown();
    else if (room.game_type === "draw_guess") updateDrawCountdown();
    else if (room.game_type === "bomb_defusal") v7Games?.tickBombCountdown?.();
  }, 250);

  const v4Host = {
    getRoom: () => room,
    getVisitorToken: () => visitorToken,
    getMySeatId: () => getMySeatId(room),
    getTheme: () => currentTheme,
    isDarkTheme: () => currentTheme !== "light",
    isLiteEffects,
    request,
    postV20Action,
    endpoint,
    setRoom,
    loadState,
    render,
    requestRender: () => {
      if (room) render();
    },
    getStage: () => v20Stage,
    drawBoard: () => {
      drawBoard();
      renderBoardHud();
    },
    showToast,
    playSfx,
    SoundFX,
    soundFX: SoundFX,
    celebrate: (kind = "victory") => launchCelebration(kind),
    showMilestone: showMilestoneBanner,
    currentServerSeconds,
    startBoardAnimation,
    roundedRectPath,
    getReplayOverride: () => v4Features?.getReplayOverride?.() || null,
    icons,
    setButtonIcon,
    gameLabel,
    difficultyLabel,
    botName: () => botDisplayName(),
    botDisplayName: () => botDisplayName(),
    focusChat: () => {
      if (window.matchMedia?.("(max-width: 1180px)")?.matches) {
        setRoomView("chat", true);
      }
      window.setTimeout(() => chatInput?.focus(), 60);
    },
  };
  v4Games = window.GameCompanionV4Games?.create(v4Host) || null;
  v5Games = window.GameCompanionV5Games?.create(v4Host) || null;
  v7Games = window.GameCompanionV7Games?.create(v4Host) || null;
  v9Games = window.GameCompanionV9?.createModule?.(v4Host) || null;
  v10Games = window.GameCompanionV10?.createModule?.(v4Host) || null;
  v13GamesA = window.GameCompanionV13A?.createModule?.(v4Host) || null;
  v13GamesB = window.GameCompanionV13B?.createModule?.(v4Host) || null;
  v15GamesA = window.GameCompanionV15A?.createModule?.(v4Host) || window.GameCompanionV15A?.create?.(v4Host) || null;
  v15GamesB = window.GameCompanionV15B?.createModule?.(v4Host) || window.GameCompanionV15B?.create?.(v4Host) || null;
  v15GamesC = window.GameCompanionV15C?.createModule?.(v4Host) || window.GameCompanionV15C?.create?.(v4Host) || null;
  for (const entry of V20_BUNDLES) {
    const ns = window[entry.globalName];
    entry.instance = ns?.createModule?.(v4Host) || ns?.create?.(v4Host) || null;
  }
  guestBots = window.GameCompanionGuestBots?.createModule?.(v4Host) || null;
  v4Features = window.GameCompanionV4Features?.create(v4Host) || null;

  applyTheme(currentTheme, false);
  applyPerfMode(currentPerf, false);
  applySoundPreference(soundEnabled);
  syncDrawSwatches(drawLastColor);
  setRoomView("game", false);
  icons();
  renderConnectionPill();
  join()
    .then(() => { pollTimer = window.setTimeout(poll, 1000); })
    .catch((error) => {
      recordConnectionFailure();
      setConnection("error", "无法进入");
      document.getElementById("boardOverlay").hidden = false;
      document.getElementById("overlayTitle").textContent = "无法进入房间";
      document.getElementById("overlayText").textContent = error?.message || "链接已经失效";
    });
})();
