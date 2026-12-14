(() => {
  "use strict";

  const THEME_STORAGE_KEY = "game-companion:theme";
  const PERF_STORAGE_KEY = "game-companion:perf";
  const SERVICES_COLLAPSED_KEY = "game-companion:services-collapsed";

  const roomsGrid = document.getElementById("roomsGrid");
  const emptyState = document.getElementById("emptyState");
  const filterEmptyState = document.getElementById("filterEmptyState");
  const assignDialog = document.getElementById("assignDialog");
  const confirmDialog = document.getElementById("confirmDialog");
  const memoryDetailDialog = document.getElementById("memoryDetailDialog");
  const memSearchInput = document.getElementById("memSearch");
  const clearMemSearchBtn = document.getElementById("clearMemSearch");
  const toast = document.getElementById("toast");
  const toastIcon = document.getElementById("toastIcon");
  const toastText = document.getElementById("toastText");
  const roomSearchInput = document.getElementById("roomSearch");
  const clearRoomSearchBtn = document.getElementById("clearRoomSearch");
  const settingsSearchInput = document.getElementById("settingsSearch");
  const clearSettingsSearchBtn = document.getElementById("clearSettingsSearch");
  const settingsFilterEmpty = document.getElementById("settingsFilterEmpty");
  const modelsSearchInput = document.getElementById("modelsSearch");
  const clearModelsSearchBtn = document.getElementById("clearModelsSearch");
  const modelsFilterEmpty = document.getElementById("modelsFilterEmpty");
  const servicesDock = document.getElementById("servicesDock");
  const servicesCollapse = document.getElementById("servicesCollapse");
  const latencyPill = document.getElementById("latencyPill");
  const latencyText = document.getElementById("latencyText");

  const gameOptions = [
    ["gomoku", "五子棋"],
    ["xiangqi", "中国象棋"],
    ["tictactoe", "井字棋"],
    ["othello", "黑白棋"],
    ["turtle_soup", "海龟汤"],
    ["pig_dice", "贪心骰子"],
    ["draw_guess", "你画我猜"],
    ["blackjack", "二十一点"],
    ["liars_dice", "大话骰"],
    ["battleship", "海战棋"],
    ["connect4", "四子棋"],
    ["mastermind", "珠玑妙算"],
    ["twenty_questions", "20问"],
    ["fate_roulette", "命运轮盘"],
    ["ludo", "飞行棋"],
    ["liars_bar", "骗子酒馆"],
    ["old_maid", "抽鬼牌"],
    ["custom_board", "自定义冒险棋"],
    ["truth_or_dare", "真心话大冒险"],
    ["hanabi", "烟花协奏"],
    ["bomb_defusal", "双人拆弹"],
    ["boss_raid", "秘境共斗"],
    ["coop_minesweeper", "协力扫雷"],
    ["codenames_duet", "双人代号"],
    ["the_mind", "心灵感应"],
    ["laser_chess", "星镜折射"],
    ["azul", "琉璃花窗"],
    ["chain_reaction", "量子链爆"],
    ["tsuro", "星河航道"],
    ["peggle", "星辉弹珠"],
    ["werewolf", "月影狼人杀"],
    ["avalon", "阿瓦隆"],
    ["undercover", "谁是卧底"],
    ["uno", "霓虹UNO"],
    ["draw_relay", "灵魂画手传声筒"],
    ["texas_holdem", "星曜德州扑克"],
    ["chess", "国际象棋"],
    ["go", "迷你围棋"],
    ["hive", "昆虫棋"],
    ["game_2048", "星穹2048"],
    ["doudizhu", "斗地主"],
    ["mahjong", "星穹麻将"],
    ["splendor", "璀璨宝石"],
    ["love_letter", "星穹密信"],
    ["da_vinci_code", "达芬奇密码"],
    ["exploding_kittens", "超新星炸弹猫"],
    ["wavelength", "星盘波长"],
    ["micro_mystery", "迷你搜证推理"],
    ["planet_merge", "行星大合成"],
    ["word_connections", "星穹连词"],
    ["starlight_echo", "星盘回响"],
    ["starlight_rhythm", "星轨节拍"],
    ["spire_climb", "星穹爬塔"],
    ["starlight_auction", "星穹拍卖行"],
    ["mini_monopoly", "迷你星际大富翁"],
    ["starlight_settlers", "星海拓荒"],
    ["auto_battler", "星穹迷你自走棋"],
    ["starlight_chase", "星海追凶"],
    ["blokus", "星界拼砖"],
    ["carcassonne", "星界卡卡颂"],
    ["starlight_court", "星穹荒诞法庭"],
    ["mini_trpg", "10回合微跑团"],
  ];

  const categoryLabels = {
    board: "棋类对战",
    strategy: "博弈策略",
    deduction: "推理互动",
    party: "派对自定义",
    coop: "双人协作",
    multiplayer: "多人派对",
  };

  const gameMeta = {
    gomoku: { label: "五子棋", icon: "grid-3x3", category: "board" },
    xiangqi: { label: "中国象棋", icon: "crown", category: "board" },
    tictactoe: { label: "井字棋", icon: "grid-2x2", category: "board" },
    othello: { label: "黑白棋", icon: "circle-dot", category: "board" },
    connect4: { label: "四子棋", icon: "grip", category: "board" },
    ludo: { label: "飞行棋", icon: "plane", category: "board" },
    liars_dice: { label: "大话骰", icon: "dices", category: "strategy" },
    battleship: { label: "海战棋", icon: "radar", category: "strategy" },
    pig_dice: { label: "贪心骰子", icon: "dice-5", category: "strategy" },
    blackjack: { label: "二十一点", icon: "spade", category: "strategy" },
    fate_roulette: { label: "命运轮盘", icon: "crosshair", category: "strategy" },
    liars_bar: { label: "骗子酒馆", icon: "wine", category: "strategy" },
    mastermind: { label: "珠玑妙算", icon: "gem", category: "deduction" },
    turtle_soup: { label: "海龟汤", icon: "help-circle", category: "deduction" },
    twenty_questions: { label: "20问", icon: "message-circle-question", category: "deduction" },
    draw_guess: { label: "你画我猜", icon: "palette", category: "deduction" },
    old_maid: { label: "抽鬼牌", icon: "ghost", category: "party" },
    custom_board: { label: "自定义冒险棋", icon: "map", category: "party" },
    truth_or_dare: { label: "真心话大冒险", icon: "heart", category: "party" },
    hanabi: { label: "烟花协奏", icon: "party-popper", category: "coop" },
    bomb_defusal: { label: "双人拆弹", icon: "bomb", category: "coop" },
    boss_raid: { label: "秘境共斗", icon: "swords", category: "coop" },
    coop_minesweeper: { label: "协力扫雷", icon: "flag", category: "coop" },
    codenames_duet: { label: "双人代号", icon: "fingerprint", category: "coop" },
    the_mind: { label: "心灵感应", icon: "brain", category: "coop" },
    laser_chess: { label: "星镜折射", icon: "zap", category: "board" },
    azul: { label: "琉璃花窗", icon: "gem", category: "strategy" },
    chain_reaction: { label: "量子链爆", icon: "atom", category: "strategy" },
    tsuro: { label: "星河航道", icon: "orbit", category: "board" },
    peggle: { label: "星辉弹珠", icon: "star", category: "party" },
    werewolf: { label: "月影狼人杀", icon: "moon", category: "multiplayer" },
    avalon: { label: "阿瓦隆", icon: "shield", category: "multiplayer" },
    undercover: { label: "谁是卧底", icon: "eye-off", category: "multiplayer" },
    uno: { label: "霓虹UNO", icon: "flame", category: "multiplayer" },
    draw_relay: { label: "灵魂画手传声筒", icon: "brush", category: "multiplayer" },
    texas_holdem: { label: "星曜德州扑克", icon: "spade", category: "multiplayer" },
    chess: { label: "国际象棋", icon: "crown", category: "board" },
    go: { label: "迷你围棋", icon: "circle-dot", category: "board" },
    hive: { label: "昆虫棋", icon: "hexagon", category: "board" },
    game_2048: { label: "星穹2048", icon: "grid-2x2", category: "party" },
    doudizhu: { label: "斗地主", icon: "spade", category: "multiplayer" },
    mahjong: { label: "星穹麻将", icon: "layout-grid", category: "multiplayer" },
    splendor: { label: "璀璨宝石", icon: "gem", category: "strategy" },
    love_letter: { label: "星穹密信", icon: "mail", category: "deduction" },
    da_vinci_code: { label: "达芬奇密码", icon: "key-round", category: "deduction" },
    exploding_kittens: { label: "超新星炸弹猫", icon: "flame", category: "party" },
    wavelength: { label: "星盘波长", icon: "compass", category: "party" },
    micro_mystery: { label: "迷你搜证推理", icon: "search", category: "deduction" },
    planet_merge: { label: "行星大合成", icon: "orbit", category: "party" },
    word_connections: { label: "星穹连词", icon: "link-2", category: "deduction" },
    starlight_echo: { label: "星盘回响", icon: "music", category: "party" },
    starlight_rhythm: { label: "星轨节拍", icon: "disc-3", category: "party" },
    spire_climb: { label: "星穹爬塔", icon: "mountain", category: "coop" },
    starlight_auction: { label: "星穹拍卖行", icon: "gavel", category: "strategy" },
    mini_monopoly: { label: "迷你星际大富翁", icon: "landmark", category: "strategy" },
    starlight_settlers: { label: "星海拓荒", icon: "compass", category: "strategy" },
    auto_battler: { label: "星穹迷你自走棋", icon: "swords", category: "strategy" },
    starlight_chase: { label: "星海追凶", icon: "footprints", category: "deduction" },
    blokus: { label: "星界拼砖", icon: "blocks", category: "board" },
    carcassonne: { label: "星界卡卡颂", icon: "castle", category: "board" },
    starlight_court: { label: "星穹荒诞法庭", icon: "scale", category: "multiplayer" },
    mini_trpg: { label: "10回合微跑团", icon: "scroll-text", category: "multiplayer" },
  };

  let rooms = [];
  let tunnel = {};
  let cloudflared = {};
  let xiangqiEngine = {};
  let serverInfo = {};
  let enabledGames = {};
  let gameSettings = [];
  let availableProviders = [];
  let modelsSettings = null;
  let forceMainValue = "__main__";
  let decisionSettings = null;
  let decisionClearApiKey = false;
  let decisionControlsBound = false;
  let modelsControlsBound = false;
  let savedSettingsSnapshot = {};
  let savedModelsSnapshot = null;
  let savedDecisionSnapshot = null;
  let activeFilter = "all";
  let searchQuery = "";
  let activeSettingsFilter = "all";
  let settingsSearchQuery = "";
  let activeModelsFilter = "all";
  let modelsSearchQuery = "";
  let memorySnapshot = null;
  let memoryItems = [];
  let savedMemoryConfig = null;
  let activeMemFilter = "all";
  let memSessionFilterVal = "";
  let memGameFilterVal = "";
  let memSearchQuery = "";
  let memMaskIds = true;
  let activeDetailRecap = null;
  let activeDetailTab = "structured";
  let isFetchingMemories = false;
  let activePanel = "rooms";
  let lastRenderedSignature = "";
  let activeAssignRoom = null;
  let toastTimer = 0;
  let refreshTimer = 0;
  let themeTransitionTimer = 0;
  let confirmResolver = null;
  let isFetchingRooms = false;
  let isInstallingEngine = false;
  let isInstallingCloudflared = false;
  let lastEngineInstallError = "";
  let lastCloudflaredInstallError = "";
  let hasLoadedRoomsOnce = false;
  let perfServerApplied = false;
  let latencySamples = [];
  let consecutivePollFailures = 0;

  function icons() {
    if (window.lucide?.createIcons) window.lucide.createIcons();
  }

  function createLucideIcon(name) {
    const icon = document.createElement("i");
    icon.setAttribute("data-lucide", name);
    return icon;
  }

  function setIconContent(target, iconName, text = "") {
    if (!target) return;
    const nodes = [createLucideIcon(iconName)];
    if (text) nodes.push(createText("span", text));
    target.replaceChildren(...nodes);
  }

  function safeStorageGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  function safeStorageSet(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch {
      // Ignore storage failures inside sandboxed iframes.
    }
  }

  function prefersReducedMotion() {
    return Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
  }

  function isLitePerf() {
    return document.documentElement.dataset.perf === "lite";
  }

  function shouldAnimate() {
    return !isLitePerf() && !prefersReducedMotion();
  }

  function applyPerfMode(mode) {
    const normalized = mode === "lite" ? "lite" : "full";
    const isLite = normalized === "lite";
    document.documentElement.dataset.perf = normalized;
    const toggle = document.getElementById("perfToggle");
    if (toggle) {
      toggle.setAttribute("aria-pressed", String(isLite));
      toggle.classList.toggle("is-lite-active", isLite);
      toggle.title = isLite
        ? "切换华丽模式（开启完整动效）"
        : "切换精简模式（关闭光效与重动画）";
      toggle.setAttribute("aria-label", isLite ? "切换华丽模式" : "切换精简模式");
      setIconContent(toggle, isLite ? "zap" : "sparkles");
      icons();
    }
  }

  function initPerfMode() {
    const saved = safeStorageGet(PERF_STORAGE_KEY);
    if (saved === "lite" || saved === "full") {
      applyPerfMode(saved);
    } else if (prefersReducedMotion()) {
      applyPerfMode("lite");
    } else {
      applyPerfMode("full");
    }
    window.addEventListener("storage", (event) => {
      if (event.key === PERF_STORAGE_KEY && (event.newValue === "lite" || event.newValue === "full")) {
        applyPerfMode(event.newValue);
      }
    });
  }

  function togglePerfMode() {
    const next = isLitePerf() ? "full" : "lite";
    safeStorageSet(PERF_STORAGE_KEY, next);
    applyPerfMode(next);
    showToast(
      next === "lite"
        ? "已切换为精简模式（关闭模糊与重动画）"
        : "已切换为华丽模式（开启完整光效与动效）",
      "info",
    );
  }

  function triggerThemeTransition() {
    if (!shouldAnimate()) return;
    window.clearTimeout(themeTransitionTimer);
    document.documentElement.classList.add("is-theme-transitioning");
    const toggle = document.getElementById("themeToggle");
    if (toggle) {
      toggle.classList.remove("is-theme-switching");
      void toggle.offsetWidth;
      toggle.classList.add("is-theme-switching");
    }
    themeTransitionTimer = window.setTimeout(() => {
      document.documentElement.classList.remove("is-theme-transitioning");
      if (toggle) toggle.classList.remove("is-theme-switching");
    }, 380);
  }

  function applyTheme(theme, { animate = false } = {}) {
    const normalized = theme === "light" ? "light" : "dark";
    if (animate && document.documentElement.dataset.theme !== normalized) {
      triggerThemeTransition();
    }
    document.documentElement.dataset.theme = normalized;
    const themeMeta = document.querySelector('meta[name="theme-color"]');
    if (themeMeta) {
      themeMeta.setAttribute("content", normalized === "light" ? "#f1eadb" : "#050916");
    }
    const toggle = document.getElementById("themeToggle");
    if (toggle) {
      const isLight = normalized === "light";
      toggle.setAttribute("aria-pressed", String(isLight));
      toggle.title = isLight ? "切换星光观星深色主题" : "切换古星图手卷浅色主题";
      setIconContent(toggle, isLight ? "moon" : "sun");
      icons();
    }
  }

  function initTheme() {
    applyTheme(safeStorageGet(THEME_STORAGE_KEY) || "dark", { animate: false });
    window.addEventListener("storage", (event) => {
      if (event.key === THEME_STORAGE_KEY && event.newValue) {
        applyTheme(event.newValue, { animate: true });
      }
    });
  }

  function toggleTheme() {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    safeStorageSet(THEME_STORAGE_KEY, next);
    applyTheme(next, { animate: true });
  }

  function applyServicesCollapsed(collapsed) {
    if (!servicesDock) return;
    servicesDock.classList.toggle("is-collapsed", collapsed);
    if (servicesCollapse) {
      servicesCollapse.inert = collapsed;
      servicesCollapse.setAttribute("aria-hidden", String(collapsed));
    }
    const btn = document.getElementById("toggleServices");
    const label = document.getElementById("toggleServicesLabel");
    if (btn) btn.setAttribute("aria-expanded", String(!collapsed));
    if (label) label.textContent = collapsed ? "展开详情" : "收起详情";
  }

  function animatePanelEnter(panelEl) {
    if (!panelEl || !shouldAnimate()) return;
    panelEl.classList.remove("is-panel-entering");
    void panelEl.offsetWidth;
    panelEl.classList.add("is-panel-entering");
  }

  function applyCardStagger(card, index) {
    if (!shouldAnimate()) return;
    const slot = Math.min(index + 1, 13);
    card.classList.add("is-card-enter", `stagger-${slot}`);
  }

  function initServicesDock() {
    applyServicesCollapsed(safeStorageGet(SERVICES_COLLAPSED_KEY) === "1");
  }

  function showToast(message, tone = "info") {
    window.clearTimeout(toastTimer);
    const iconName = tone === "success"
      ? "check-circle-2"
      : tone === "error"
      ? "alert-circle"
      : "info";
    toast.className = `toast is-${tone}`;
    setIconContent(toastIcon, iconName);
    toastText.textContent = message;
    toast.hidden = false;
    icons();
    toastTimer = window.setTimeout(
      () => { toast.hidden = true; },
      tone === "error" ? 5500 : 2800,
    );
  }

  async function copyText(text, successMessage) {
    if (!text) return;
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        const helper = document.createElement("textarea");
        helper.value = text;
        helper.setAttribute("readonly", "");
        helper.className = "sr-only";
        document.body.appendChild(helper);
        helper.select();
        document.execCommand("copy");
        document.body.removeChild(helper);
      }
      showToast(successMessage, "success");
    } catch {
      showToast("复制失败，请手动选中复制", "error");
    }
  }

  function resolveConfirmation(accepted) {
    const resolver = confirmResolver;
    confirmResolver = null;
    if (confirmDialog.open) confirmDialog.close();
    if (resolver) resolver(Boolean(accepted));
  }

  function confirmAction({ title, message, label = "确认", danger = false }) {
    if (confirmResolver) resolveConfirmation(false);
    document.getElementById("confirmTitle").textContent = title;
    document.getElementById("confirmMessage").textContent = message;
    const iconWrap = document.getElementById("confirmIconWrap");
    if (iconWrap) {
      iconWrap.className = `dialog-icon ${danger ? "icon-danger" : "icon-gold"}`;
      setIconContent(iconWrap, danger ? "alert-triangle" : "info");
    }
    const proceed = document.getElementById("confirmProceed");
    proceed.querySelector("span").textContent = label;
    proceed.classList.toggle("danger", danger);
    confirmDialog.showModal();
    icons();
    return new Promise((resolve) => { confirmResolver = resolve; });
  }

  function detectPluginBridge() {
    const localBridge = window.AstrBotPluginView || window.AstrBotPluginPage;
    if (localBridge?.apiGet && localBridge?.apiPost) {
      return localBridge;
    }
    try {
      if (window.parent && window.parent !== window) {
        const parentBridge =
          window.parent.AstrBotPluginView || window.parent.AstrBotPluginPage;
        if (parentBridge?.apiGet && parentBridge?.apiPost) {
          return parentBridge;
        }
      }
    } catch {
      // Cross-origin parent frame; ignore safely.
    }
    return null;
  }

  async function bridge() {
    for (let index = 0; index < 60; index += 1) {
      const candidate = detectPluginBridge();
      if (candidate) {
        if (candidate.ready) await candidate.ready();
        return candidate;
      }
      await new Promise((resolve) => window.setTimeout(resolve, 100));
    }
    throw new Error("请从 AstrBot 插件拓展页打开游戏管理台");
  }

  async function endpoint(method, path, payload = {}) {
    const api = await bridge();
    const result = method === "GET"
      ? await api.apiGet(`page/${path}`)
      : await api.apiPost(`page/${path}`, payload);
    if (result?.status === "error") throw new Error(result.message || "请求失败");
    return result?.data ?? result;
  }

  function statusLabel(status) {
    return {
      waiting: "等待玩家",
      setup: "等待开局",
      active: "对局中",
      paused: "已暂停",
      finished: "本局结束",
      rematch_pending: "等待回应",
      closed: "已关闭",
    }[status] || status || "未知";
  }

  function difficultyLabel(difficulty) {
    return { easy: "简单", normal: "普通", hard: "困难" }[difficulty] || "普通";
  }

  function gameLabel(gameType) {
    return gameMeta[gameType]?.label || gameType || "游戏";
  }

  function gameIcon(gameType) {
    return gameMeta[gameType]?.icon || "gamepad-2";
  }

  function gameCategory(gameType) {
    return gameMeta[gameType]?.category || "board";
  }

  function gameCategoryLabel(gameType) {
    return categoryLabels[gameCategory(gameType)] || "其他";
  }

  function limitLabel(value) {
    return Number(value) === 0 ? "无限制" : `上限 ${value}`;
  }

  function formatRelativeTime(epochSeconds) {
    const ts = Number(epochSeconds);
    if (!Number.isFinite(ts) || ts <= 0) return "";
    const diff = Math.max(0, Math.floor(Date.now() / 1000 - ts));
    if (diff < 15) return "刚刚活跃";
    if (diff < 60) return `${diff} 秒前活跃`;
    if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前活跃`;
    return `${Math.floor(diff / 3600)} 小时前活跃`;
  }

  function createText(tag, text, className = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function isUserInteracting() {
    if (assignDialog.open || confirmDialog.open || memoryDetailDialog?.open) return true;
    const active = document.activeElement;
    return Boolean(active && active.classList?.contains("game-select"));
  }

  function roomProgressText(room) {
    if (room.game_type === "turtle_soup") {
      const progress = room.turtle_soup_progress;
      const phase = progress?.phase === "preparing"
        ? "出题中"
        : (progress?.processing
          ? "判断中"
          : `提问 ${progress?.question_count || 0} · 提示 ${progress?.hints_used || 0}`);
      const soupMode = room.turtle_soup_mode === "player_host" ? "玩家出题" : "Bot 出题";
      return `${soupMode} · 难度：${difficultyLabel(room.difficulty)} · ${phase}`;
    }
    if (room.game_type === "pig_dice") {
      const progress = room.pig_dice_progress;
      const style = { cautious: "稳健", balanced: "均衡", bold: "大胆" }[progress?.risk_style] || "均衡";
      const score = progress
        ? `玩家 ${progress.human_score} · Bot ${progress.bot_score} · 本回合 ${progress.turn_total}`
        : "等待开局";
      return `风格：${style} · ${score}`;
    }
    if (room.game_type === "draw_guess") {
      const progress = room.draw_guess_progress;
      const detail = progress
        ? `${progress.processing ? "Bot 看图中" : progress.solved ? "已猜中" : progress.timed_out ? "已超时" : `剩余 ${progress.remaining_seconds} 秒`} · 猜测 ${progress.guess_count}/${progress.max_guesses}`
        : "等待开局";
      return `难度：${difficultyLabel(room.difficulty)} · ${detail}`;
    }
    if (room.game_type === "blackjack") {
      const progress = room.blackjack_progress;
      const phase = progress?.finished
        ? "已结算"
        : progress?.phase === "dealer_turn"
        ? "庄家补牌中"
        : `闲家 ${progress?.hand_count || 0} 手`;
      return `难度：${difficultyLabel(room.difficulty)} · ${phase}`;
    }
    if (room.game_type === "liars_dice") {
      const progress = room.liars_dice_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const phase = { bidding: "叫点中", reveal: "开盅结算", finished: "已结算" }[progress.phase] || "对局中";
      const wild = progress.wild_active ? "1点百搭" : "斋局";
      const round = progress.round_number ? `第 ${progress.round_number} 轮 · ` : "";
      const diceCounts = Number.isFinite(progress.human_dice_count) && Number.isFinite(progress.bot_dice_count)
        ? ` · 剩骰 ${progress.human_dice_count}:${progress.bot_dice_count}`
        : "";
      return `${round}${phase} · ${wild}${diceCounts}`;
    }
    if (room.game_type === "battleship") {
      const progress = room.battleship_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const phase = { setup: "布阵中", playing: "海战中", finished: "已结算" }[progress.phase] || "对局中";
      const ships = Number.isFinite(progress.human_ships_remaining) && Number.isFinite(progress.enemy_ships_remaining)
        ? ` · 存舰 玩家 ${progress.human_ships_remaining} · Bot ${progress.enemy_ships_remaining}`
        : "";
      const shots = Number.isFinite(progress.shots_fired_human)
        ? ` · 已开火 ${progress.shots_fired_human} 次`
        : "";
      return `难度：${difficultyLabel(room.difficulty)} · ${phase}${ships}${shots}`;
    }
    if (room.game_type === "connect4") {
      const progress = room.connect4_progress;
      const moves = Number.isFinite(progress?.move_count) ? ` · 已落 ${progress.move_count} 子` : "";
      return `棋力：${difficultyLabel(room.difficulty)}${moves}`;
    }
    if (room.game_type === "mastermind") {
      const progress = room.mastermind_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const mode = progress.mode === "duel" ? "1v1 对决" : "经典破译";
      const phase = { setup: "设密中", playing: "破译中", finished: "已结算" }[progress.phase] || "进行中";
      const usedAttempts = progress.human_attempts ?? progress.attempts_used ?? progress.guess_count;
      const attempts = Number.isFinite(usedAttempts) && Number.isFinite(progress.max_attempts)
        ? ` · 已试 ${usedAttempts}/${progress.max_attempts}`
        : Number.isFinite(progress.attempts_remaining)
        ? ` · 剩余 ${progress.attempts_remaining} 次`
        : "";
      return `${mode} · ${phase}${attempts}`;
    }
    if (room.game_type === "twenty_questions") {
      const progress = room.twenty_questions_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const mode = progress.mode === "player_host" ? "玩家出题" : "Bot 出题";
      const qCount = Number.isFinite(progress.question_count)
        ? `提问 ${progress.question_count}${progress.max_questions ? `/${progress.max_questions}` : ""}`
        : "进行中";
      const statusPart = progress.processing
        ? "思考中"
        : progress.solved
        ? "已猜中"
        : progress.gave_up
        ? "已揭晓"
        : qCount;
      const hints = Number.isFinite(progress.hints_used) ? ` · 提示 ${progress.hints_used}` : "";
      const heat = Number.isFinite(progress.heat) ? ` · 热度 ${progress.heat}%` : "";
      return `${mode} · ${statusPart}${hints}${heat}`;
    }
    if (room.game_type === "fate_roulette") {
      const progress = room.fate_roulette_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const round = progress.round_number ? `第 ${progress.round_number} 轮 · ` : "";
      const hp = Number.isFinite(progress.human_hp) && Number.isFinite(progress.bot_hp)
        ? `HP ${progress.human_hp}:${progress.bot_hp}`
        : "";
      if (progress.phase === "finished") {
        return `${round}已结算${hp ? ` · ${hp}` : ""}`;
      }
      const shells = Number.isFinite(progress.live_remaining) && Number.isFinite(progress.blank_remaining)
        ? ` · 实弹 ${progress.live_remaining} 空弹 ${progress.blank_remaining}`
        : Number.isFinite(progress.shells_remaining)
        ? ` · 剩余 ${progress.shells_remaining} 发`
        : "";
      return `${round}${hp || `难度：${difficultyLabel(room.difficulty)}`}${shells}`;
    }
    if (room.game_type === "ludo") {
      const progress = room.ludo_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const total = progress.planes_per_side || 2;
      const arrived = Number.isFinite(progress.human_finished) && Number.isFinite(progress.bot_finished)
        ? `已抵终点 玩家 ${progress.human_finished}/${total} · Bot ${progress.bot_finished}/${total}`
        : "对局中";
      const roll = Number(progress.last_roll) > 0 ? ` · 上骰 ${progress.last_roll}` : "";
      return `难度：${difficultyLabel(room.difficulty)} · ${arrived}${roll}`;
    }
    if (room.game_type === "liars_bar") {
      const progress = room.liars_bar_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const round = progress.round_number ? `第 ${progress.round_number} 轮 · ` : "";
      const rank = progress.target_rank ? `目标 ${progress.target_rank}` : "进行中";
      const cards = Number.isFinite(progress.human_card_count) && Number.isFinite(progress.bot_card_count)
        ? ` · 剩牌 ${progress.human_card_count}:${progress.bot_card_count}`
        : "";
      const triggers = Number.isFinite(progress.human_triggers) && Number.isFinite(progress.bot_triggers)
        ? ` · 扳机 ${progress.human_triggers}/6:${progress.bot_triggers}/6`
        : "";
      const extra = progress.phase === "reveal"
        ? " · 开牌结算"
        : Number(progress.pile_count) > 0
        ? ` · 牌堆 ${progress.pile_count}`
        : "";
      return `${round}${rank}${cards}${triggers}${extra}`;
    }
    if (room.game_type === "old_maid") {
      const progress = room.old_maid_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const pairs = Number.isFinite(progress.pairs_discarded) ? `已消 ${progress.pairs_discarded} 对` : "";
      if (progress.finished) {
        return `已结算${pairs ? ` · ${pairs}` : ""}`;
      }
      const counts = Number.isFinite(progress.human_card_count) && Number.isFinite(progress.bot_card_count)
        ? `剩牌 玩家 ${progress.human_card_count} · Bot ${progress.bot_card_count}`
        : "对局中";
      return `难度：${difficultyLabel(room.difficulty)} · ${counts}${pairs ? ` · ${pairs}` : ""}`;
    }
    if (room.game_type === "custom_board") {
      const progress = room.custom_board_progress;
      if (!progress) return "自定义棋盘 · 等待开局";
      const tpl = progress.template_name || "自定义棋盘";
      const size = progress.board_size || 28;
      const pos = Number.isFinite(progress.human_pos) && Number.isFinite(progress.bot_pos)
        ? ` · 位置 玩家 ${progress.human_pos}/${size} · Bot ${progress.bot_pos}/${size}`
        : "";
      return `${tpl}${progress.finished ? " · 已结算" : pos}`;
    }
    if (room.game_type === "truth_or_dare") {
      const progress = room.truth_or_dare_progress;
      if (!progress) return "真心话大冒险 · 等待开局";
      const tierMap = { chill: "轻松破冰", fun: "趣味脑洞", sweet: "轻甜心动", custom: "纯自定义" };
      const tier = tierMap[progress.tier] || "轻松破冰";
      const round = progress.round_number ? ` · 第 ${progress.round_number} 轮` : "";
      const done = Number.isFinite(progress.completed_human) && Number.isFinite(progress.completed_bot)
        ? ` · 打卡 玩家 ${progress.completed_human} · Bot ${progress.completed_bot}`
        : "";
      const skipped = Number(progress.skipped) > 0 ? ` · 跳过 ${progress.skipped}` : "";
      return `${tier}${round}${done}${skipped}`;
    }
    if (room.game_type === "hanabi") {
      const progress = room.hanabi_progress;
      if (!progress) return "烟花协奏 · 等待开局";
      const scoreText = `${progress.score ?? 0}/${progress.max_score || 25}`;
      if (progress.finished) {
        return `${progress.coop_won ? "协奏成功" : "协奏结束"} · 得分 ${scoreText}`;
      }
      const clues = Number.isFinite(progress.clues) ? ` · 线索 ${progress.clues}` : "";
      const fuses = Number.isFinite(progress.fuses) ? ` · 导火索 ${progress.fuses}` : "";
      const deck = Number.isFinite(progress.deck_remaining) ? ` · 牌堆 ${progress.deck_remaining}` : "";
      return `协奏得分 ${scoreText}${clues}${fuses}${deck}`;
    }
    if (room.game_type === "bomb_defusal") {
      const progress = room.bomb_defusal_progress;
      if (!progress) return "双人拆弹 · 等待开局";
      const mods = `${progress.disarmed_count ?? 0}/${progress.total_modules || 0}`;
      if (progress.finished) {
        return `${progress.coop_won ? "拆弹成功" : "拆弹失败"} · 模块 ${mods}`;
      }
      const strikes = Number.isFinite(progress.strikes)
        ? ` · 失误 ${progress.strikes}/${progress.max_strikes || 3}`
        : "";
      const rem = Number.isFinite(progress.remaining_seconds)
        ? ` · 剩余 ${progress.remaining_seconds} 秒`
        : "";
      return `已拆 ${mods}${strikes}${rem}`;
    }
    if (room.game_type === "boss_raid") {
      const progress = room.boss_raid_progress;
      if (!progress) return "秘境共斗 · 等待开局";
      const stage = `第 ${progress.stage || 1}/${progress.total_stages || 3} 关`;
      if (progress.finished) {
        return `${progress.coop_won ? "讨伐成功" : "讨伐失败"} · ${stage}`;
      }
      const boss = progress.boss_name
        ? ` · ${progress.boss_name} ${progress.boss_hp ?? 0}/${progress.boss_max_hp || 0}`
        : "";
      const bond = Number.isFinite(progress.bond_gauge) ? ` · 羁绊 ${progress.bond_gauge}%` : "";
      return `${stage}${boss}${bond}`;
    }
    if (room.game_type === "coop_minesweeper") {
      const progress = room.coop_minesweeper_progress;
      if (!progress) return "协力扫雷 · 等待开局";
      const safe = `${progress.safe_revealed ?? 0}/${progress.safe_total || 0}`;
      if (progress.finished) {
        return `${progress.coop_won ? "扫雷通关" : "扫雷失败"} · 进度 ${safe}`;
      }
      const grid = progress.rows && progress.cols
        ? `${progress.rows}×${progress.cols}${progress.total_mines ? ` (${progress.total_mines}雷)` : ""} · `
        : "";
      const shields = Number.isFinite(progress.shields)
        ? ` · 护盾 ${progress.shields}/${progress.max_shields || 3}`
        : "";
      return `${grid}进度 ${safe}${shields}`;
    }
    if (room.game_type === "codenames_duet") {
      const progress = room.codenames_duet_progress;
      if (!progress) return "双人代号 · 等待开局";
      const agents = `特工 ${progress.agents_found ?? 0}/${progress.agents_total || 8}`;
      if (progress.finished) {
        return `${progress.coop_won ? "全部接头" : "行动结束"} · ${agents}`;
      }
      const role = progress.turn_role === "bot_guess" ? "Bot 猜词" : "玩家猜词";
      const turns = Number.isFinite(progress.turns_left)
        ? ` · 剩余 ${progress.turns_left}/${progress.max_turns || 9} 轮`
        : "";
      return `${role} · ${agents}${turns}`;
    }
    if (room.game_type === "the_mind") {
      const progress = room.the_mind_progress;
      if (!progress) return "心灵感应 · 等待开局";
      const level = `第 ${progress.level || 1}/${progress.max_level || 6} 关`;
      const sync = Number.isFinite(progress.sync_rate) ? ` · 默契 ${progress.sync_rate}%` : "";
      if (progress.finished) {
        return `${progress.coop_won ? "完美共鸣" : "感应中断"} · ${level}${sync}`;
      }
      const lives = Number.isFinite(progress.lives) ? ` · 生命 ${progress.lives}` : "";
      const stars = Number.isFinite(progress.stars) ? ` · 飞镖 ${progress.stars}` : "";
      return `${level}${lives}${stars}${sync}`;
    }
    if (room.game_type === "laser_chess") {
      const progress = room.laser_chess_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const pieces = Number.isFinite(progress.human_pieces) && Number.isFinite(progress.bot_pieces)
        ? ` · 剩子 玩家 ${progress.human_pieces} · Bot ${progress.bot_pieces}`
        : "";
      const moves = Number.isFinite(progress.move_count) ? ` · 已走 ${progress.move_count} 步` : "";
      return progress.finished
        ? `已结算${moves}${pieces}`
        : `难度：${difficultyLabel(room.difficulty)}${moves}${pieces}`;
    }
    if (room.game_type === "azul") {
      const progress = room.azul_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const round = progress.round_number ? `第 ${progress.round_number} 轮 · ` : "";
      const score = Number.isFinite(progress.human_score) && Number.isFinite(progress.bot_score)
        ? `玩家 ${progress.human_score} : Bot ${progress.bot_score}`
        : "对局中";
      const rows = Number.isFinite(progress.human_completed_rows) && Number.isFinite(progress.bot_completed_rows)
        ? ` · 整行 ${progress.human_completed_rows}:${progress.bot_completed_rows}`
        : "";
      return `${round}${progress.finished ? "已结算 · " : ""}${score}${rows}`;
    }
    if (room.game_type === "chain_reaction") {
      const progress = room.chain_reaction_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const orbs = Number.isFinite(progress.human_orbs) && Number.isFinite(progress.bot_orbs)
        ? `能量球 玩家 ${progress.human_orbs} · Bot ${progress.bot_orbs}`
        : "对局中";
      const cascade = Number(progress.human_max_cascade) > 0
        ? ` · 最高链爆 ${progress.human_max_cascade}`
        : "";
      return progress.finished
        ? `已结算 · ${orbs}${cascade}`
        : `难度：${difficultyLabel(room.difficulty)} · ${orbs}${cascade}`;
    }
    if (room.game_type === "tsuro") {
      const progress = room.tsuro_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const dist = Number.isFinite(progress.human_distance) && Number.isFinite(progress.bot_distance)
        ? `航程 玩家 ${progress.human_distance} · Bot ${progress.bot_distance}`
        : "对局中";
      const deck = Number.isFinite(progress.deck_remaining) ? ` · 余牌 ${progress.deck_remaining}` : "";
      return progress.finished
        ? `已结算 · ${dist}`
        : `难度：${difficultyLabel(room.difficulty)} · ${dist}${deck}`;
    }
    if (room.game_type === "peggle") {
      const progress = room.peggle_progress;
      if (!progress) return `难度：${difficultyLabel(room.difficulty)} · 等待开局`;
      const board = progress.board_name ? `「${progress.board_name}」 · ` : "";
      const score = Number.isFinite(progress.human_score) && Number.isFinite(progress.bot_score)
        ? `玩家 ${progress.human_score} : Bot ${progress.bot_score}`
        : "对局中";
      if (progress.finished) {
        return `${board}已结算 · ${score}`;
      }
      const shots = Number.isFinite(progress.human_shots) && Number.isFinite(progress.bot_shots)
        ? ` · 余弹 ${progress.human_shots}:${progress.bot_shots}`
        : "";
      const cores = Number.isFinite(progress.cores_remaining) && Number.isFinite(progress.total_cores)
        ? ` · 星核 ${progress.cores_remaining}/${progress.total_cores}`
        : "";
      return `${board}${score}${shots}${cores}`;
    }
    const modernProgress = room.v15_progress || room.v13_progress;
    if (modernProgress) {
      const roundText = Number(modernProgress.round) > 0 ? `第 ${modernProgress.round} 轮` : "";
      const movesText = Number.isFinite(modernProgress.move_count) && Number(modernProgress.move_count) > 0
        ? `已走 ${modernProgress.move_count} 步`
        : "";
      const stateText = modernProgress.finished
        ? "已结算"
        : (roundText || movesText || "对局中");
      return `难度：${difficultyLabel(room.difficulty)} · ${stateText}`;
    }
    return `棋力：${difficultyLabel(room.difficulty)}`;
  }

  function matchesFilters(room) {
    if (activeFilter === "active" && room.status !== "active") return false;
    if (activeFilter === "group" && room.source !== "group") return false;
    if (activeFilter === "private" && room.source !== "private") return false;

    const query = searchQuery.trim().toLowerCase();
    if (!query) return true;

    const haystack = [
      room.room_id,
      room.group_id,
      room.creator_name,
      room.creator_qq,
      room.game_type,
      gameLabel(room.game_type),
      statusLabel(room.status),
      room.player_qq,
      ...(room.visitors || []).flatMap((v) => [
        String(v.number || ""),
        v.display_name || "",
        v.player_qq || "",
        v.bot_model_label || "",
        v.is_bot_guest ? (v.bot_kind === "external" ? "外部bot" : "客座ai") : "",
      ]),
    ].filter(Boolean).join(" ").toLowerCase();
    return haystack.includes(query);
  }

  function updateFilterCounts() {
    const counts = {
      all: rooms.length,
      active: rooms.filter((r) => r.status === "active").length,
      group: rooms.filter((r) => r.source === "group").length,
      private: rooms.filter((r) => r.source === "private").length,
    };
    Object.entries(counts).forEach(([key, count]) => {
      const node = document.querySelector(`[data-filter-count="${key}"]`);
      if (node) node.textContent = String(count);
    });
  }

  function actionButton(icon, label, action, room, className = "") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `row-button ${className}`.trim();
    button.title = label;
    button.setAttribute("aria-label", label);
    setIconContent(button, icon, label);
    button.addEventListener("click", () => runRoomAction(room.room_id, action));
    return button;
  }

  function buildVisitorChip(room, visitor) {
    const chip = document.createElement("span");
    chip.className = [
      "visitor",
      visitor.online ? "online" : "",
      visitor.is_player ? "player" : "",
      visitor.is_current_player ? "current" : "",
      visitor.is_bot_guest ? "guest-bot" : "",
    ].filter(Boolean).join(" ");

    const dot = document.createElement("span");
    dot.className = "visitor-dot";
    dot.setAttribute("aria-hidden", "true");
    chip.appendChild(dot);

    const visitorLabel = visitor.display_name
      ? `${visitor.display_name}（${visitor.number}号）`
      : `${visitor.number}号`;
    chip.appendChild(createText("span", visitorLabel, "visitor-name"));

    if (visitor.is_bot_guest) {
      const isExternal = String(visitor.bot_kind || "").trim().toLowerCase() === "external";
      const guestBadge = createText(
        "span",
        isExternal ? "🤖 外部Bot" : "✦ 客座AI",
        `visitor-role-tag gb-badge ${isExternal ? "is-external" : "is-local"}`,
      );
      const modelLabel = String(visitor.bot_model_label || "").trim();
      guestBadge.title = isExternal
        ? (modelLabel ? `外部联机 Bot · ${modelLabel}` : "外部跨实例联机 Bot")
        : (modelLabel ? `同机多模型 AI · ${modelLabel}` : "同机多模型 AI 嘉宾");
      chip.appendChild(guestBadge);
      if (modelLabel) {
        chip.appendChild(createText("span", modelLabel, "visitor-qq"));
      }
    }

    if (visitor.player_qq) {
      chip.appendChild(createText("span", `QQ ${visitor.player_qq}`, "visitor-qq"));
    }

    if (visitor.is_current_player) {
      chip.appendChild(createText("span", "当前", "visitor-role-tag is-turn"));
    } else if (visitor.is_player) {
      chip.appendChild(createText("span", "玩家", "visitor-role-tag"));
    } else {
      chip.appendChild(createText("span", "观众", "visitor-role-tag"));
    }

    const tools = document.createElement("span");
    tools.className = "visitor-tools";

    if (!visitor.is_bot_guest && (!visitor.is_player || !visitor.player_qq)) {
      const assignBtn = document.createElement("button");
      assignBtn.type = "button";
      assignBtn.className = "visitor-kick is-assign";
      assignBtn.title = visitor.is_player
        ? `为 ${visitor.number} 号绑定 QQ`
        : `安排 ${visitor.number} 号入座玩家席`;
      assignBtn.setAttribute("aria-label", assignBtn.title);
      setIconContent(assignBtn, "user-check");
      assignBtn.addEventListener("click", () => openAssign(room, visitor.number));
      tools.appendChild(assignBtn);
    }

    if (visitor.is_player) {
      const demote = document.createElement("button");
      demote.type = "button";
      demote.className = "visitor-kick";
      demote.title = `将 ${visitor.number} 号移到观众席`;
      demote.setAttribute("aria-label", demote.title);
      setIconContent(demote, "user-round-minus");
      demote.addEventListener("click", async () => {
        try {
          await endpoint("POST", "room/action", {
            room_id: room.room_id,
            action: "demote",
            visitor_number: visitor.number,
          });
          showToast(`已将 ${visitor.number} 号移至观众席`, "success");
          await loadRooms({ force: true });
        } catch (error) {
          showToast(error?.message || "移出玩家席失败", "error");
        }
      });
      tools.appendChild(demote);
    }

    const kick = document.createElement("button");
    kick.type = "button";
    kick.className = "visitor-kick is-danger";
    kick.title = `移出 ${visitor.number} 号`;
    kick.setAttribute("aria-label", `移出 ${visitor.number} 号`);
    setIconContent(kick, "x");
    kick.addEventListener("click", async () => {
      if (!await confirmAction({
        title: "移出访客",
        message: `确认将 ${visitor.number} 号移出房间？多人游戏会在仍有其他玩家时继续。`,
        label: "确认移出",
        danger: true,
      })) return;
      try {
        await endpoint("POST", "room/action", {
          room_id: room.room_id,
          action: "kick",
          visitor_number: visitor.number,
        });
        showToast(`已移出 ${visitor.number} 号访客`, "success");
        await loadRooms({ force: true });
      } catch (error) {
        showToast(error?.message || "移出失败", "error");
      }
    });
    tools.appendChild(kick);

    chip.appendChild(tools);
    return chip;
  }

  function buildRoomCard(room) {
    const card = document.createElement("article");
    card.className = `room-card status-${room.status || "waiting"}`;
    card.dataset.roomId = room.room_id;

    // 1. Header: Game icon, room identity, mode, origin, live status badge
    const header = document.createElement("header");
    header.className = "room-card-header";

    const identityGroup = document.createElement("div");
    identityGroup.className = "room-identity-group";

    const badge = document.createElement("span");
    badge.className = `game-badge game-${room.game_type}`;
    badge.setAttribute("aria-hidden", "true");
    setIconContent(badge, gameIcon(room.game_type));
    identityGroup.appendChild(badge);

    const titleStack = document.createElement("div");
    titleStack.className = "room-title-stack";

    const titleRow = document.createElement("div");
    titleRow.className = "room-title-row";
    titleRow.appendChild(createText("span", gameLabel(room.game_type), "room-game-name"));

    const codeBtn = document.createElement("button");
    codeBtn.type = "button";
    codeBtn.className = "room-code";
    codeBtn.title = "点击复制房间号";
    codeBtn.append(createText("span", room.room_id));
    const copyIcon = document.createElement("i");
    copyIcon.dataset.lucide = "copy";
    codeBtn.appendChild(copyIcon);
    codeBtn.addEventListener("click", () => copyText(room.room_id, `已复制房间号 ${room.room_id}`));
    titleRow.appendChild(codeBtn);

    const modePill = document.createElement("span");
    modePill.className = `room-mode-pill ${room.admin_room ? "is-admin" : ""}`;
    if (room.admin_room) {
      setIconContent(modePill, "shield-check", "管理员房间");
    } else {
      modePill.textContent = "普通房间";
    }
    titleRow.appendChild(modePill);
    titleStack.appendChild(titleRow);

    const originLine = document.createElement("div");
    originLine.className = "room-origin-line";
    const sourceText = room.source === "group" ? `群聊 ${room.group_id || ""}`.trim() : "私聊房间";
    originLine.appendChild(createText("span", sourceText, "origin-source"));
    originLine.appendChild(createText("span", "·", "origin-sep"));
    originLine.appendChild(createText(
      "span",
      `${room.creator_name || "创建者"} (${room.creator_qq || "未知 QQ"})`,
    ));
    titleStack.appendChild(originLine);

    identityGroup.appendChild(titleStack);
    header.appendChild(identityGroup);
    header.appendChild(createText("span", statusLabel(room.status), `status ${room.status}`));
    card.appendChild(header);

    // 2. Safe operational telemetry strip (strictly NO hidden board/move/answer leaks)
    const telemetry = document.createElement("div");
    telemetry.className = "room-telemetry";

    const telemetryMain = document.createElement("div");
    telemetryMain.className = "telemetry-main";
    telemetryMain.appendChild(createText("span", roomProgressText(room)));
    telemetry.appendChild(telemetryMain);

    const telemetryMeta = document.createElement("div");
    telemetryMeta.className = "telemetry-meta";
    const score = room.scores?.[room.game_type];
    if (score && Number(score.games) > 0) {
      const scoreText = score.draws
        ? `战绩 ${score.human} 胜 ${score.bot} 负 ${score.draws} 平`
        : `战绩 ${score.human} 胜 ${score.bot} 负`;
      telemetryMeta.appendChild(createText("span", scoreText, "telemetry-score"));
    }
    const relTime = formatRelativeTime(room.last_activity_at);
    if (relTime) {
      telemetryMeta.appendChild(createText("span", relTime));
    }
    if (telemetryMeta.childNodes.length) {
      telemetry.appendChild(telemetryMeta);
    }
    card.appendChild(telemetry);

    // 3. Player seat & visitor management block
    const peopleBlock = document.createElement("div");
    peopleBlock.className = "room-people-block";

    const playerNumbers = Array.isArray(room.player_numbers) ? room.player_numbers : [];
    const playerLabels = Array.isArray(room.player_labels) ? room.player_labels : [];
    const seatSummaryBar = document.createElement("div");
    seatSummaryBar.className = "seat-summary-bar";

    const seatInfo = document.createElement("div");
    seatInfo.className = "seat-summary-info";
    seatInfo.appendChild(createText("span", "玩家席", "seat-label"));

    const seatText = playerLabels.length
      ? playerLabels.join("、")
      : playerNumbers.length
      ? playerNumbers.map((number) => `${number}号`).join("、")
      : "未安排";
    seatInfo.appendChild(createText(
      "span",
      seatText,
      `seat-occupants ${playerNumbers.length ? "" : "is-unassigned"}`.trim(),
    ));

    const isMulti = room.player_capacity > 1 || room.player_capacity === 0;
    const seatMetaText = isMulti
      ? `${playerNumbers.length} / ${room.player_capacity || "不限"} 席`
      : (room.player_qq ? `QQ ${room.player_qq}` : "尚未绑定 QQ");
    seatInfo.appendChild(createText(
      "span",
      seatMetaText,
      `seat-meta-pill ${!isMulti && !room.player_qq ? "is-unbound" : ""}`.trim(),
    ));
    seatSummaryBar.appendChild(seatInfo);

    const visitors = Array.isArray(room.visitors) ? room.visitors : [];
    const onlineCount = visitors.filter((v) => v.online).length;
    seatSummaryBar.appendChild(createText(
      "span",
      `房内 ${visitors.length} 人 · 在线 ${onlineCount}`,
      "seat-label",
    ));
    peopleBlock.appendChild(seatSummaryBar);

    if (room.admin_room && !playerNumbers.length) {
      const callout = document.createElement("div");
      callout.className = "admin-callout";
      const copy = document.createElement("span");
      copy.className = "admin-callout-copy";
      setIconContent(copy, "shield", "审核房等待管理员安排玩家席");
      callout.appendChild(copy);
      if (visitors.length) {
        const quickBtn = document.createElement("button");
        quickBtn.type = "button";
        quickBtn.className = "secondary-button compact btn-shimmer";
        quickBtn.textContent = "立即安排";
        quickBtn.addEventListener("click", () => openAssign(room));
        callout.appendChild(quickBtn);
      }
      peopleBlock.appendChild(callout);
    }

    const visitorList = document.createElement("div");
    visitorList.className = "visitor-list";
    if (!visitors.length) {
      visitorList.appendChild(createText("span", "等待访客打开房间链接进入…", "visitor-empty"));
    } else {
      visitors.forEach((visitor) => visitorList.appendChild(buildVisitorChip(room, visitor)));
    }
    peopleBlock.appendChild(visitorList);
    card.appendChild(peopleBlock);

    // 4. Footer: Game switcher + Room lifecycle buttons
    const footer = document.createElement("footer");
    footer.className = "room-card-footer";

    const switchWrap = document.createElement("label");
    switchWrap.className = "room-game-switch";
    switchWrap.appendChild(createText("span", "切换游戏"));

    const gameSelect = document.createElement("select");
    gameSelect.className = "game-select";
    gameSelect.title = "切换游戏";
    gameSelect.setAttribute("aria-label", `切换房间 ${room.room_id} 的游戏`);
    gameOptions.forEach(([value, label]) => {
      if (enabledGames[value] === false && room.game_type !== value) return;
      const option = document.createElement("option");
      option.value = value;
      option.textContent = enabledGames[value] === false ? `${label}（已关闭）` : label;
      option.selected = room.game_type === value;
      gameSelect.appendChild(option);
    });
    gameSelect.addEventListener("change", async () => {
      const target = gameSelect.value;
      const active = ["active", "paused"].includes(room.status);
      if (active && !await confirmAction({
        title: "放弃当前对局",
        message: "当前对局尚未结束。切换游戏将放弃本局，但会保留房间、玩家和比分。",
        label: "放弃并切换",
        danger: true,
      })) {
        gameSelect.value = room.game_type;
        return;
      }
      gameSelect.disabled = true;
      try {
        await endpoint("POST", "room/action", {
          room_id: room.room_id,
          action: "switch_game",
          game_type: target,
          confirm_abandon: active,
        });
        showToast(`房间 ${room.room_id} 已切换为${gameLabel(target)}`, "success");
        await loadRooms({ force: true });
      } catch (error) {
        gameSelect.value = room.game_type;
        gameSelect.disabled = false;
        showToast(error?.message || "切换失败", "error");
      }
    });
    switchWrap.appendChild(gameSelect);
    footer.appendChild(switchWrap);

    const actionList = document.createElement("div");
    actionList.className = "row-actions";

    const assign = document.createElement("button");
    assign.type = "button";
    assign.className = `row-button btn-shimmer ${room.admin_room && !playerNumbers.length ? "is-accent" : ""}`.trim();
    assign.title = "安排玩家";
    assign.setAttribute("aria-label", "安排玩家");
    setIconContent(assign, "user-check", "安排玩家");
    assign.disabled = !visitors.length;
    assign.addEventListener("click", () => openAssign(room));
    actionList.appendChild(assign);

    if (room.status !== "closed" && room.guest_bots_enabled !== false) {
      const inviteBotBtn = document.createElement("button");
      inviteBotBtn.type = "button";
      inviteBotBtn.className = "row-button is-accent";
      inviteBotBtn.title = "生成外部 Bot 跨实例联机邀请码并复制指令";
      inviteBotBtn.setAttribute("aria-label", `邀请 Bot 加入房间 ${room.room_id}`);
      setIconContent(inviteBotBtn, "bot", "邀请 Bot");
      inviteBotBtn.addEventListener("click", () => inviteGuestBotForRoom(room, inviteBotBtn));
      actionList.appendChild(inviteBotBtn);
    }

    if (room.status === "active") {
      actionList.appendChild(actionButton("pause", "暂停", "pause", room));
    }
    if (room.status === "paused") {
      actionList.appendChild(actionButton("play", "继续", "resume", room, "is-accent"));
    }
    actionList.appendChild(actionButton("trash-2", "关闭房间", "close", room, "danger"));
    footer.appendChild(actionList);

    card.appendChild(footer);
    return card;
  }

  function renderRooms(forceRebuild = false, { animate = false } = {}) {
    updateFilterCounts();
    const visibleRooms = rooms.filter(matchesFilters);
    const visibleCountNode = document.getElementById("roomsVisibleCount");
    if (visibleCountNode) visibleCountNode.textContent = String(visibleRooms.length);

    const hasRooms = rooms.length > 0;
    const hasVisible = visibleRooms.length > 0;
    const wasEmptyHidden = emptyState.hidden;
    const wasFilterEmptyHidden = filterEmptyState.hidden;
    emptyState.hidden = hasRooms;
    filterEmptyState.hidden = !hasRooms || hasVisible;
    if (animate && shouldAnimate()) {
      if (wasEmptyHidden && !emptyState.hidden) {
        emptyState.classList.remove("is-entering");
        void emptyState.offsetWidth;
        emptyState.classList.add("is-entering");
      }
      if (wasFilterEmptyHidden && !filterEmptyState.hidden) {
        filterEmptyState.classList.remove("is-entering");
        void filterEmptyState.offsetWidth;
        filterEmptyState.classList.add("is-entering");
      }
    }
    roomsGrid.hidden = !hasVisible;
    roomsGrid.classList.toggle("single-room", visibleRooms.length === 1);

    const signature = JSON.stringify({
      activeFilter,
      searchQuery,
      enabledGames,
      visibleRooms,
    });
    if (!forceRebuild && signature === lastRenderedSignature) {
      return;
    }
    lastRenderedSignature = signature;

    roomsGrid.replaceChildren();
    visibleRooms.forEach((room, index) => {
      const card = buildRoomCard(room);
      if (animate) applyCardStagger(card, index);
      roomsGrid.appendChild(card);
    });
    icons();
  }

  function updateQuotaBar(barId, count, limit) {
    const bar = document.getElementById(barId);
    if (!bar) return;
    const numericLimit = Number(limit) || 0;
    if (numericLimit > 0) {
      bar.max = numericLimit;
      bar.value = Math.min(count, numericLimit);
    } else {
      bar.max = Math.max(count, 4);
      bar.value = count;
    }
  }

  function renderMetrics(data) {
    const groupRooms = rooms.filter((room) => room.source === "group");
    const privateRooms = rooms.filter((room) => room.source === "private");
    const activeGames = rooms.filter((room) => room.status === "active").length;
    const waitingGames = rooms.filter((room) => ["waiting", "setup"].includes(room.status)).length;
    const totalVisitors = rooms.reduce((sum, room) => sum + (room.visitors || []).length, 0);
    const online = rooms.reduce(
      (count, room) => count + (room.visitors || []).filter((visitor) => visitor.online).length,
      0,
    );
    const seatedCount = rooms.reduce(
      (count, room) => count + (Array.isArray(room.player_numbers) ? room.player_numbers.length : 0),
      0,
    );

    document.getElementById("roomCount").textContent = String(rooms.length);
    document.getElementById("groupCount").textContent = String(groupRooms.length);
    document.getElementById("privateCount").textContent = String(privateRooms.length);
    document.getElementById("visitorCount").textContent = String(online);
    document.getElementById("groupLimit").textContent = limitLabel(data.limits?.group);
    document.getElementById("privateLimit").textContent = limitLabel(data.limits?.private);

    updateQuotaBar("groupQuotaBar", groupRooms.length, data.limits?.group);
    updateQuotaBar("privateQuotaBar", privateRooms.length, data.limits?.private);

    const activeSummary = document.getElementById("activeGamesSummary");
    if (activeSummary) {
      if (!rooms.length) {
        activeSummary.textContent = "暂无进行中对局";
      } else {
        const parts = [];
        if (activeGames) parts.push(`${activeGames} 局对局中`);
        if (waitingGames) parts.push(`${waitingGames} 局等待中`);
        const other = rooms.length - activeGames - waitingGames;
        if (other > 0) parts.push(`${other} 局其他状态`);
        activeSummary.textContent = parts.join(" · ");
      }
    }

    const seatedSummary = document.getElementById("seatedSummary");
    if (seatedSummary) {
      seatedSummary.textContent = `已入座 ${seatedCount} 席 · 房内共 ${totalVisitors} 人`;
    }

    const tabRoomsCount = document.getElementById("tabRoomsCount");
    if (tabRoomsCount) tabRoomsCount.textContent = String(rooms.length);

    const gameKeys = Object.keys(enabledGames);
    if (gameKeys.length) {
      const enabledCount = gameKeys.filter((k) => enabledGames[k] !== false).length;
      const tabGamesCount = document.getElementById("tabGamesCount");
      if (tabGamesCount) tabGamesCount.textContent = `${enabledCount}/${gameKeys.length}`;
    }
  }

  function renderReadinessPills() {
    const emptyReadiness = document.getElementById("emptyReadiness");
    if (!emptyReadiness) return;
    emptyReadiness.replaceChildren();

    const hasFixedUrl = Boolean(serverInfo.public_base_url || serverInfo.external_base_url);
    const tunnelReady = hasFixedUrl || Boolean(tunnel.running);
    const tunnelText = hasFixedUrl
      ? "公网地址已配置"
      : tunnel.running
      ? "临时公网已就绪"
      : tunnel.installed
      ? "Tunnel 待命"
      : "未安装 cloudflared";
    const tunnelChip = createText(
      "span",
      tunnelText,
      `mini-status-chip ${tunnelReady ? "online" : tunnel.installed ? "" : "warn"}`.trim(),
    );

    const engineReady = Boolean(xiangqiEngine.available);
    const engineErr = xiangqiEngine.error || lastEngineInstallError;
    const engineText = isInstallingEngine
      ? "Pikafish 安装中"
      : engineReady
      ? `Pikafish ${xiangqiEngine.running ? "运行中" : "已就绪"}`
      : "Pikafish 未安装";
    const engineChip = createText(
      "span",
      engineText,
      `mini-status-chip ${isInstallingEngine ? "warn" : engineReady ? "online" : engineErr ? "error" : "warn"}`.trim(),
    );

    emptyReadiness.append(tunnelChip, engineChip);
  }

  function renderService(data) {
    const badge = document.getElementById("serviceBadge");
    const action = document.getElementById("tunnelAction");
    const urlNode = document.getElementById("tunnelUrl");
    const urlBar = document.getElementById("tunnelUrlBar");
    const copyBtn = document.getElementById("copyTunnelUrl");
    const summaryChip = document.getElementById("tunnelSummaryChip");

    serverInfo = data.server || {};
    tunnel = data.tunnel || {};
    cloudflared = tunnel;

    if (!perfServerApplied && !safeStorageGet(PERF_STORAGE_KEY) && serverInfo.lite_ui_mode === true) {
      perfServerApplied = true;
      applyPerfMode("lite");
    }

    let activeUrl = "";
    if (serverInfo.public_base_url || serverInfo.external_base_url) {
      badge.textContent = serverInfo.public_base_url ? "固定 HTTPS" : "自定义外部地址";
      badge.className = "service-badge online";
      action.disabled = true;
      action.querySelector("span").textContent = "固定地址已配置";
      activeUrl = serverInfo.public_base_url || serverInfo.external_base_url;
      if (summaryChip) {
        summaryChip.textContent = `通道 · ${badge.textContent}`;
        summaryChip.className = "mini-status-chip online";
      }
    } else if (tunnel.running) {
      badge.textContent = "临时公网已开启";
      badge.className = "service-badge online";
      action.disabled = rooms.length > 0;
      action.dataset.running = "true";
      action.querySelector("span").textContent = rooms.length ? "活动房间使用中" : "停止临时访问";
      activeUrl = tunnel.url || "";
      if (summaryChip) {
        summaryChip.textContent = "Tunnel · 运行中";
        summaryChip.className = "mini-status-chip online";
      }
    } else {
      badge.textContent = serverInfo.running ? "仅本机" : "按需启动";
      badge.className = "service-badge";
      action.disabled = !tunnel.installed;
      action.dataset.running = "false";
      action.querySelector("span").textContent = tunnel.installed ? "启动临时访问" : "未安装 cloudflared";
      if (summaryChip) {
        summaryChip.textContent = tunnel.installed ? "Tunnel · 待命" : "Tunnel · 未安装";
        summaryChip.className = `mini-status-chip ${tunnel.error ? "error" : tunnel.installed ? "" : "warn"}`.trim();
      }
    }

    urlNode.textContent = activeUrl;
    urlNode.title = activeUrl;
    if (urlBar) urlBar.classList.toggle("is-inactive", !activeUrl);
    if (copyBtn) copyBtn.hidden = !activeUrl;

    renderCloudflared(cloudflared);
    renderReadinessPills();
  }

  function renderCompanionIntegration(data) {
    const info = (data && typeof data.companion_integration === "object" && data.companion_integration) || {};
    const caps = (info.capabilities && typeof info.capabilities === "object") ? info.capabilities : {};
    const badge = document.getElementById("companionBadge");
    const detail = document.getElementById("companionDetail");
    const capsBar = document.getElementById("companionCapsBar");
    const alertBar = document.getElementById("companionAlertBar");
    const alertText = document.getElementById("companionAlertText");
    const meta = document.getElementById("companionMeta");
    const summaryChip = document.getElementById("companionSummaryChip");
    if (!badge || !detail || !capsBar) return;

    const state = String(info.state || "not_installed");
    const mode = String(info.mode || "none");
    const version = String(info.version || "").trim();
    const versionText = version ? `v${version.replace(/^v/i, "")}` : "";
    const bundledActive = Boolean(info.bundled_game_active);
    const warning = String(info.coexistence_warning || "").trim();

    let badgeText = "未安装";
    let badgeTone = "";
    let chipText = "陪伴联动 · 未安装";
    let chipTone = "";
    let detailText = "未检测到 astrbot_plugin_private_companion，独立完整运行";
    let detailCls = "engine-detail";
    let metaText = "可选扩展 · 已暴露 companion.external-game.v1";

    if (state === "conflict") {
      badgeText = "实例冲突";
      badgeTone = "error";
      chipText = "陪伴联动 · 冲突";
      chipTone = "error";
      detailText = warning || "检测到重复的陪伴插件实例，请重新加载插件";
      detailCls = "engine-detail is-error";
      metaText = "已暂停探测以避免跨实例调用";
    } else if (state === "disabled") {
      badgeText = "已停用";
      badgeTone = "warn";
      chipText = "陪伴联动 · 已停用";
      chipTone = "warn";
      detailText = `${versionText ? `${versionText} · ` : ""}陪伴插件当前处于停用状态`;
      metaText = "启用后自动重新发现，无需重启本插件";
    } else if (state === "connected" && mode === "v2") {
      badgeText = bundledActive ? "注意并存" : "7.x 已接入";
      badgeTone = bundledActive ? "warn" : "online";
      chipText = bundledActive ? "陪伴联动 · 并存提醒" : "陪伴联动 · 7.x";
      chipTone = bundledActive ? "warn" : "online";
      detailText = `${versionText ? `${versionText} · ` : ""}${caps.readonly_context ? "已接入稳定只读角色快照与显示名" : "已发现 7.x 宿主扩展接口"}`;
      metaText = caps.external_provider_registered
        ? "已在陪伴小屋登记为外部游戏扩展 · 写回接口未开放时自动降级"
        : "尚未在陪伴小屋登记外部目录 · 请使用外部扩展版陪伴插件";
    } else if (state === "connected" && mode === "v1") {
      badgeText = "6.x 已接入";
      badgeTone = "online";
      chipText = "陪伴联动 · 6.x";
      chipTone = "online";
      detailText = `${versionText ? `${versionText} · ` : ""}旧版实时场景 / 事件扩展接口已连接`;
      metaText = "兼容模式 · 建议后续升级至 7.x 外部扩展联动";
    } else if (state === "partial") {
      badgeText = "接口未就绪";
      badgeTone = "warn";
      chipText = "陪伴联动 · 等待接口";
      chipTone = "warn";
      detailText = `${versionText ? `${versionText} · ` : ""}已安装陪伴插件，等待扩展接口就绪或版本升级`;
      metaText = "支持 7.x companion.readonly-context.v1 与 6.x 旧接口";
    }

    badge.textContent = badgeText;
    badge.className = badgeTone ? `service-badge ${badgeTone}` : "service-badge";
    detail.textContent = detailText;
    detail.title = detailText;
    detail.className = detailCls;
    if (summaryChip) {
      summaryChip.textContent = chipText;
      summaryChip.className = chipTone ? `mini-status-chip ${chipTone}` : "mini-status-chip";
    }
    if (meta) {
      meta.textContent = metaText;
      meta.title = metaText;
    }

    const pills = [];
    if (mode === "v2") {
      pills.push({ label: "只读快照", tone: caps.readonly_context ? "is-ok" : "is-muted" });
      pills.push({ label: "角色名", tone: caps.bot_identity ? "is-ok" : "is-muted" });
      pills.push({
        label: caps.external_provider_registered ? "外部已登记" : "外部未登记",
        tone: caps.external_provider_registered ? "is-ok" : "is-warn",
      });
      pills.push({
        label: bundledActive ? "内置 game 启用中" : "无内置冲突",
        tone: bundledActive ? "is-warn" : "is-ok",
      });
    } else if (mode === "v1") {
      pills.push({ label: "生活场景", tone: caps.realtime_context ? "is-ok" : "is-muted" });
      pills.push({ label: "角色名", tone: caps.bot_identity ? "is-ok" : "is-muted" });
      pills.push({ label: "余韵上报", tone: caps.afterglow ? "is-ok" : "is-muted" });
      pills.push({ label: "主动邀约", tone: caps.proactive_invite ? "is-ok" : "is-muted" });
    } else {
      pills.push({ label: "状态协议 v1", tone: "is-muted" });
      pills.push({ label: "独立复盘库运行", tone: "is-ok" });
    }

    const frag = document.createDocumentFragment();
    for (const item of pills) {
      const span = document.createElement("span");
      span.className = `service-meta-pill ${item.tone}`;
      span.textContent = item.label;
      frag.appendChild(span);
    }
    capsBar.replaceChildren(frag);

    if (alertBar && alertText) {
      const showAlert = Boolean(warning && bundledActive);
      alertBar.hidden = !showAlert;
      alertText.textContent = showAlert ? warning : "";
    }
  }

  function renderCloudflared(data) {
    const badge = document.getElementById("cloudflaredBadge");
    const detail = document.getElementById("cloudflaredDetail");
    const meta = document.getElementById("cloudflaredMeta");
    const action = document.getElementById("cloudflaredAction");
    if (!badge || !detail || !action) return;

    if (data.installed) lastCloudflaredInstallError = "";
    const errMsg = data.error || lastCloudflaredInstallError;

    if (isInstallingCloudflared) {
      badge.textContent = "下载中";
      badge.className = "service-badge warn";
      detail.textContent = "正在下载并校验 cloudflared 发行包，请稍候…";
      detail.title = detail.textContent;
      detail.className = "engine-detail is-busy";
    } else if (data.installed) {
      badge.textContent = data.running ? "运行中" : "已安装";
      badge.className = "service-badge online";
      const source = {
        configured: "手动路径",
        system: "系统 PATH",
        managed: "插件托管",
        bundled: "插件目录",
      }[data.source] || "已发现";
      detail.textContent = `${source} · ${data.path || data.platform || ""}`;
      detail.title = detail.textContent;
      detail.className = "engine-detail";
    } else {
      badge.textContent = "未安装";
      badge.className = errMsg ? "service-badge error" : "service-badge warn";
      detail.textContent = errMsg || `适用版本：${data.platform || "自动检测"}`;
      detail.title = detail.textContent;
      detail.className = errMsg ? "engine-detail is-error" : "engine-detail";
    }
    if (meta) {
      meta.textContent = `平台：${data.platform || "自动检测"}`;
      meta.title = meta.textContent;
    }
    action.disabled = isInstallingCloudflared || !data.allow_download || Boolean(data.configured_path);
    action.title = isInstallingCloudflared
      ? "正在下载 cloudflared，请稍候"
      : data.configured_path
      ? "当前使用手动配置的 cloudflared 路径"
      : (data.allow_download ? "从 Cloudflare 官方发行版下载" : "插件配置已禁止下载");
  }

  function renderEngine(data) {
    xiangqiEngine = data.xiangqi_engine || {};
    const badge = document.getElementById("engineBadge");
    const detail = document.getElementById("engineDetail");
    const action = document.getElementById("engineAction");
    const versionTag = document.getElementById("engineVersionTag");
    const modeTag = document.getElementById("engineModeTag");
    const platformTag = document.getElementById("enginePlatformTag");
    const summaryChip = document.getElementById("engineSummaryChip");

    if (xiangqiEngine.available) lastEngineInstallError = "";
    const errMsg = xiangqiEngine.error || lastEngineInstallError;

    if (isInstallingEngine) {
      badge.textContent = "安装中";
      badge.className = "service-badge warn";
      detail.textContent = "正在下载并校验 Pikafish 发行包（约 53 MB），请稍候…";
      detail.title = detail.textContent;
      detail.className = "engine-detail is-busy";
      if (versionTag) versionTag.textContent = "正在安装";
      if (summaryChip) {
        summaryChip.textContent = "Pikafish · 安装中";
        summaryChip.className = "mini-status-chip warn";
      }
    } else if (xiangqiEngine.available) {
      badge.textContent = xiangqiEngine.running ? "运行中" : "已安装";
      badge.className = "service-badge online";
      const version = xiangqiEngine.version || "版本未知";
      detail.textContent = `${version} · ${xiangqiEngine.path || xiangqiEngine.platform || ""}`;
      detail.title = detail.textContent;
      detail.className = "engine-detail";
      if (versionTag) versionTag.textContent = `版本 ${version}`;
      if (summaryChip) {
        summaryChip.textContent = `Pikafish · ${xiangqiEngine.running ? "运行中" : "已安装"}`;
        summaryChip.className = "mini-status-chip online";
      }
    } else {
      badge.textContent = "未安装";
      badge.className = errMsg ? "service-badge error" : "service-badge warn";
      detail.textContent = errMsg || `适用版本：${xiangqiEngine.platform || "自动检测"}`;
      detail.title = detail.textContent;
      detail.className = errMsg ? "engine-detail is-error" : "engine-detail";
      if (versionTag) versionTag.textContent = "尚未安装";
      if (summaryChip) {
        summaryChip.textContent = "Pikafish · 未安装";
        summaryChip.className = `mini-status-chip ${errMsg ? "error" : "warn"}`;
      }
    }

    if (modeTag) {
      modeTag.textContent = xiangqiEngine.configured
        ? "手动配置路径"
        : xiangqiEngine.managed || xiangqiEngine.available
        ? "插件托管"
        : xiangqiEngine.auto_download
        ? "自动下载已开"
        : "手动确认安装";
    }
    if (platformTag) {
      platformTag.textContent = `平台：${xiangqiEngine.platform || "自动检测"}`;
      platformTag.title = platformTag.textContent;
    }

    action.disabled = isInstallingEngine || !xiangqiEngine.allow_download || xiangqiEngine.configured;
    action.title = isInstallingEngine
      ? "正在下载并校验 Pikafish 发行包，请稍候"
      : xiangqiEngine.configured
      ? "当前使用插件配置中指定的引擎"
      : (xiangqiEngine.allow_download ? "从 Pikafish 官方发行版安装或更新" : "插件配置已禁止下载");
    renderReadinessPills();
  }

  function renderCompanionIntegration(data) {
    const info = (data && typeof data.companion_integration === "object" && data.companion_integration) || {};
    const caps = (info.capabilities && typeof info.capabilities === "object") ? info.capabilities : {};
    const badge = document.getElementById("companionBadge");
    const detail = document.getElementById("companionDetail");
    const capsBar = document.getElementById("companionCapsBar");
    const alertBar = document.getElementById("companionAlertBar");
    const alertText = document.getElementById("companionAlertText");
    const meta = document.getElementById("companionMeta");
    const summaryChip = document.getElementById("companionSummaryChip");
    if (!badge || !detail || !capsBar) return;

    const state = String(info.state || "not_installed");
    const mode = String(info.mode || "none");
    const version = String(info.version || "").trim();
    const versionText = version ? `v${version.replace(/^v/i, "")}` : "";
    const bundledActive = Boolean(info.bundled_game_active);
    const warning = String(info.coexistence_warning || "").trim();

    let badgeText = "未安装";
    let badgeTone = "";
    let chipText = "陪伴联动 · 未安装";
    let chipTone = "";
    let detailText = "未检测到 astrbot_plugin_private_companion，独立完整运行";
    let detailCls = "engine-detail";
    let metaText = "可选扩展 · 已暴露 companion.external-game.v1";

    if (state === "conflict") {
      badgeText = "实例冲突";
      badgeTone = "error";
      chipText = "陪伴联动 · 冲突";
      chipTone = "error";
      detailText = warning || "检测到重复的陪伴插件实例，请重新加载插件";
      detailCls = "engine-detail is-error";
      metaText = "已暂停探测以避免跨实例调用";
    } else if (state === "disabled") {
      badgeText = "已停用";
      badgeTone = "warn";
      chipText = "陪伴联动 · 已停用";
      chipTone = "warn";
      detailText = `${versionText ? `${versionText} · ` : ""}陪伴插件当前处于停用状态`;
      metaText = "启用后自动重新发现，无需重启本插件";
    } else if (state === "connected" && mode === "v2") {
      badgeText = bundledActive ? "注意并存" : "7.x 已接入";
      badgeTone = bundledActive ? "warn" : "online";
      chipText = bundledActive ? "陪伴联动 · 并存提醒" : "陪伴联动 · 7.x";
      chipTone = bundledActive ? "warn" : "online";
      detailText = `${versionText ? `${versionText} · ` : ""}${caps.readonly_context ? "已接入稳定只读角色快照与显示名" : "已发现 7.x 宿主扩展接口"}`;
      metaText = caps.external_provider_registered
        ? "已在陪伴小屋登记为外部游戏扩展 · 写回接口未开放时自动降级"
        : "尚未在陪伴小屋登记外部目录 · 请使用外部扩展版陪伴插件";
    } else if (state === "connected" && mode === "v1") {
      badgeText = "6.x 已接入";
      badgeTone = "online";
      chipText = "陪伴联动 · 6.x";
      chipTone = "online";
      detailText = `${versionText ? `${versionText} · ` : ""}旧版实时场景 / 事件扩展接口已连接`;
      metaText = "兼容模式 · 建议后续升级至 7.x 外部扩展联动";
    } else if (state === "partial") {
      badgeText = "接口未就绪";
      badgeTone = "warn";
      chipText = "陪伴联动 · 等待接口";
      chipTone = "warn";
      detailText = `${versionText ? `${versionText} · ` : ""}已安装陪伴插件，等待扩展接口就绪或版本升级`;
      metaText = "支持 7.x companion.readonly-context.v1 与 6.x 旧接口";
    }

    badge.textContent = badgeText;
    badge.className = badgeTone ? `service-badge ${badgeTone}` : "service-badge";
    detail.textContent = detailText;
    detail.title = detailText;
    detail.className = detailCls;
    if (summaryChip) {
      summaryChip.textContent = chipText;
      summaryChip.className = chipTone ? `mini-status-chip ${chipTone}` : "mini-status-chip";
    }
    if (meta) {
      meta.textContent = metaText;
      meta.title = metaText;
    }

    const pills = [];
    if (mode === "v2") {
      pills.push({ label: "只读快照", tone: caps.readonly_context ? "is-ok" : "is-muted" });
      pills.push({ label: "角色名", tone: caps.bot_identity ? "is-ok" : "is-muted" });
      pills.push({
        label: caps.external_provider_registered ? "外部已登记" : "外部未登记",
        tone: caps.external_provider_registered ? "is-ok" : "is-warn",
      });
      pills.push({
        label: bundledActive ? "内置 game 启用中" : "无内置冲突",
        tone: bundledActive ? "is-warn" : "is-ok",
      });
    } else if (mode === "v1") {
      pills.push({ label: "生活场景", tone: caps.realtime_context ? "is-ok" : "is-muted" });
      pills.push({ label: "角色名", tone: caps.bot_identity ? "is-ok" : "is-muted" });
      pills.push({ label: "余韵上报", tone: caps.afterglow ? "is-ok" : "is-muted" });
      pills.push({ label: "主动邀约", tone: caps.proactive_invite ? "is-ok" : "is-muted" });
    } else {
      pills.push({ label: "状态协议 v1", tone: "is-muted" });
      pills.push({ label: "独立复盘库运行", tone: "is-ok" });
    }

    const frag = document.createDocumentFragment();
    for (const item of pills) {
      const span = document.createElement("span");
      span.className = `service-meta-pill ${item.tone}`;
      span.textContent = item.label;
      frag.appendChild(span);
    }
    capsBar.replaceChildren(frag);

    if (alertBar && alertText) {
      const showAlert = Boolean(warning && bundledActive);
      alertBar.hidden = !showAlert;
      alertText.textContent = showAlert ? warning : "";
    }
  }

  function latencyTier(ms) {
    if (ms < 150) return { cls: "is-good", label: "通畅", toastTone: "success" };
    if (ms < 450) return { cls: "is-warn", label: "一般", toastTone: "info" };
    return { cls: "is-slow", label: "较慢", toastTone: "error" };
  }

  function renderLatencySuccess(rttMs, { announce = false } = {}) {
    consecutivePollFailures = 0;
    const ms = Math.max(1, Math.round(Number(rttMs) || 1));
    latencySamples.push(ms);
    if (latencySamples.length > 5) latencySamples.shift();
    const avgMs = Math.round(
      latencySamples.reduce((sum, val) => sum + val, 0) / latencySamples.length,
    );
    const tier = latencyTier(ms);
    if (latencyPill && latencyText) {
      latencyPill.className = `latency-pill ${tier.cls}`;
      latencyText.textContent = `${tier.label} · ${ms}ms`;
      latencyPill.title = `连接${tier.label} · 当前 ${ms}ms · 近 ${latencySamples.length} 次平均 ${avgMs}ms（点击立即测速刷新）`;
    }
    if (announce) {
      showToast(`连接${tier.label} · 当前 ${ms}ms · 平均 ${avgMs}ms`, tier.toastTone);
    }
  }

  function renderLatencyError() {
    consecutivePollFailures += 1;
    if (latencyPill && latencyText) {
      latencyPill.className = "latency-pill is-error";
      latencyText.textContent = consecutivePollFailures > 1
        ? `连接波动 (${consecutivePollFailures})`
        : "连接波动";
      latencyPill.title = `连接波动（连续失败 ${consecutivePollFailures} 次）· 点击立即重试`;
    }
  }

  async function loadRooms({ force = false, manual = false, probeToast = false } = {}) {
    window.clearTimeout(refreshTimer);
    if (!force && isUserInteracting()) {
      const syncPill = document.getElementById("syncPill");
      if (syncPill) syncPill.classList.add("is-paused");
      refreshTimer = window.setTimeout(() => loadRooms({ force: false }), 2500);
      return;
    }

    const refreshBtn = document.getElementById("refreshAction");
    if (manual && refreshBtn) refreshBtn.classList.add("is-spinning");
    if (probeToast && latencyPill) latencyPill.classList.add("is-probing");
    if (isFetchingRooms && !force) return;
    isFetchingRooms = true;

    try {
      await bridge();
      const startedAt = performance.now();
      const data = await endpoint("GET", "rooms");
      const rttMs = Math.max(1, Math.round(performance.now() - startedAt));
      renderLatencySuccess(rttMs, { announce: probeToast });
      rooms = Array.isArray(data.rooms) ? data.rooms : [];
      enabledGames = data.enabled_games || {};
      if (Number.isFinite(Number(data.memory_count))) {
        const tabMem = document.getElementById("tabMemoriesCount");
        if (tabMem) tabMem.textContent = String(Number(data.memory_count));
      }
      if (data.chat_games_summary && typeof data.chat_games_summary === "object") {
        const tabCg = document.getElementById("tabChatGamesCount");
        if (tabCg) {
          const enabledN = Number(data.chat_games_summary.enabled || 0);
          const totalN = Number(data.chat_games_summary.total || 0);
          tabCg.textContent = totalN > 0 ? `${enabledN}/${totalN}` : "0";
        }
      }
      renderMetrics(data);
      renderService(data);
      renderEngine(data);
      renderCompanionIntegration(data);
      renderRooms(force, { animate: !hasLoadedRoomsOnce });
      hasLoadedRoomsOnce = true;
      const syncPill = document.getElementById("syncPill");
      if (syncPill) syncPill.className = "sync-pill";
      document.getElementById("lastUpdated").textContent = `更新于 ${new Date().toLocaleTimeString()}`;
      refreshTimer = window.setTimeout(() => loadRooms({ force: false }), 2500);
    } catch (error) {
      renderLatencyError();
      const badge = document.getElementById("serviceBadge");
      badge.textContent = "读取失败";
      badge.className = "service-badge error";
      const syncPill = document.getElementById("syncPill");
      if (syncPill) syncPill.className = "sync-pill is-error";
      showToast(error?.message || "无法读取房间状态", "error");
      refreshTimer = window.setTimeout(() => loadRooms({ force: false }), 5000);
    } finally {
      isFetchingRooms = false;
      if (latencyPill) latencyPill.classList.remove("is-probing");
      if (manual && refreshBtn) {
        window.setTimeout(() => refreshBtn.classList.remove("is-spinning"), 320);
      }
    }
  }

  function openAssign(room, preferredVisitorNumber = null) {
    activeAssignRoom = room;
    const select = document.getElementById("assignVisitor");
    select.replaceChildren();
    const visitors = Array.isArray(room.visitors) ? room.visitors : [];
    visitors.forEach((visitor) => {
      const option = document.createElement("option");
      option.value = String(visitor.number);
      const role = visitor.is_player ? " · 玩家" : " · 观众";
      const presence = visitor.online ? "在线" : "离线";
      const base = visitor.display_name
        ? `${visitor.display_name}（${visitor.number}号）`
        : `${visitor.number}号`;
      option.textContent = `${base} · ${presence}${role}`;
      if (preferredVisitorNumber !== null && Number(visitor.number) === Number(preferredVisitorNumber)) {
        option.selected = true;
      }
      select.appendChild(option);
    });

    const syncQq = () => {
      const selected = visitors.find((visitor) => String(visitor.number) === select.value);
      document.getElementById("assignQq").value = selected?.player_qq || "";
    };
    select.onchange = syncQq;

    document.getElementById("assignRoomId").value = room.room_id;
    document.getElementById("assignRoomLabel").textContent = `房间 ${room.room_id}`;

    const meta = document.getElementById("assignRoomMeta");
    if (meta) {
      const isMulti = room.player_capacity > 1 || room.player_capacity === 0;
      const seatInfo = isMulti
        ? `多人席位 (${(room.player_numbers || []).length}/${room.player_capacity || "不限"})`
        : "单人玩家席";
      meta.textContent = `${gameLabel(room.game_type)} · ${seatInfo} · ${room.admin_room ? "管理员房间" : "普通房间"}`;
    }

    const quickFill = document.getElementById("assignQuickFill");
    const creatorQqLabel = document.getElementById("assignCreatorQqLabel");
    const creatorId = String(room.creator_qq || "").trim();
    const hasValidCreator = isValidPlatformUserId(creatorId);
    if (quickFill && creatorQqLabel) {
      quickFill.hidden = !hasValidCreator;
      if (hasValidCreator) {
        creatorQqLabel.textContent = `填入创建者 ID：${creatorId}`;
      }
    }

    syncQq();
    document.getElementById("confirmAssign").disabled = !visitors.length;
    assignDialog.showModal();
    icons();
  }

  function isValidPlatformUserId(raw) {
    const str = String(raw || "").trim();
    if (!/^[A-Za-z0-9_.@-]{1,64}$/.test(str)) return false;
    if (!/[A-Za-z0-9]/.test(str)) return false;
    if (/^(?:anonymous|anon|visitor)(?:$|[-_0-9])/i.test(str)) return false;
    return true;
  }

  async function confirmAssign() {
    const roomId = document.getElementById("assignRoomId").value;
    const visitorNumber = Number(document.getElementById("assignVisitor").value);
    const playerQq = document.getElementById("assignQq").value.trim();
    if (!isValidPlatformUserId(playerQq)) {
      showToast("请输入有效的玩家 QQ 号或平台用户 ID", "error");
      document.getElementById("assignQq").focus();
      return;
    }
    const submitBtn = document.getElementById("confirmAssign");
    submitBtn.disabled = true;
    try {
      await endpoint("POST", "room/action", {
        action: "assign",
        room_id: roomId,
        visitor_number: visitorNumber,
        player_qq: playerQq,
      });
      assignDialog.close();
      showToast(`已将 ${visitorNumber} 号安排至玩家席`, "success");
      await loadRooms({ force: true });
    } catch (error) {
      showToast(error?.message || "安排失败", "error");
    } finally {
      submitBtn.disabled = false;
    }
  }

  async function copyQuietly(text) {
    if (!text) return false;
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch {
      // Fall through to execCommand fallback below.
    }
    try {
      const helper = document.createElement("textarea");
      helper.value = text;
      helper.setAttribute("readonly", "");
      helper.className = "sr-only";
      document.body.appendChild(helper);
      helper.focus();
      helper.select();
      const copied = typeof document.execCommand === "function" ? document.execCommand("copy") : false;
      document.body.removeChild(helper);
      return Boolean(copied);
    } catch {
      return false;
    }
  }

  async function inviteGuestBotForRoom(room, button) {
    if (!room?.room_id) return;
    if (button) button.disabled = true;
    try {
      const result = await endpoint("POST", "room/action", {
        room_id: room.room_id,
        action: "bot_invite",
      });
      const invite = (result && typeof result.invite === "object" && result.invite)
        ? result.invite
        : (result || {});
      const inviteCode = String(invite.invite_code || invite.code || "").trim();
      const baseUrl = String(
        invite.base_url
        || (invite.join_url ? String(invite.join_url).replace(/\/api\/bot\/join\/?$/i, "") : "")
        || serverInfo.public_base_url
        || serverInfo.external_base_url
        || tunnel.url
        || "",
      ).trim().replace(/\/+$/, "");
      const astrbotCommand = String(
        invite.astrbot_command
        || (inviteCode
          ? (baseUrl ? `/game 加入联机 ${baseUrl} ${inviteCode}` : `/game 加入联机 ${inviteCode}`)
          : ""),
      ).trim();
      const copyPayload = astrbotCommand || inviteCode;
      if (!copyPayload) {
        showToast("已触发 Bot 邀请，但未返回有效邀请码", "error");
        return;
      }
      const copied = await copyQuietly(copyPayload);
      if (copied) {
        showToast(
          inviteCode
            ? `已生成 Bot 邀请码 ${inviteCode}，联机指令已复制`
            : "已生成 Bot 联机指令并复制到剪贴板",
          "success",
        );
      } else {
        showToast(
          inviteCode
            ? `已生成 Bot 邀请码 ${inviteCode}（请手动复制：${copyPayload}）`
            : `已生成 Bot 联机指令：${copyPayload}`,
          "info",
        );
      }
    } catch (error) {
      showToast(error?.message || "生成 Bot 邀请码失败", "error");
    } finally {
      if (button) button.disabled = false;
    }
  }

  async function runRoomAction(roomId, action) {
    if (action === "close" && !await confirmAction({
      title: "关闭房间",
      message: "确认关闭并销毁这个房间？房间链接会立即失效，未完成的对局无法恢复。",
      label: "关闭房间",
      danger: true,
    })) return;
    try {
      await endpoint("POST", "room/action", { room_id: roomId, action });
      const labels = {
        pause: "房间已暂停",
        resume: "房间已继续",
        close: "房间已关闭并销毁",
      };
      showToast(labels[action] || "操作已完成", "success");
      await loadRooms({ force: true });
    } catch (error) {
      showToast(error?.message || "操作失败", "error");
    }
  }

  async function toggleTunnel() {
    const action = tunnel.running ? "tunnel/stop" : "tunnel/start";
    const btn = document.getElementById("tunnelAction");
    btn.disabled = true;
    btn.classList.add("is-loading");
    try {
      await endpoint("POST", action);
      showToast(tunnel.running ? "临时公网访问已停止" : "临时公网访问已启动", "success");
      await loadRooms({ force: true });
    } catch (error) {
      showToast(error?.message || "无法切换访问通道", "error");
      await loadRooms({ force: true });
    } finally {
      btn.classList.remove("is-loading");
    }
  }

  async function installEngine() {
    if (isInstallingEngine) return;
    if (!await confirmAction({
      title: "安装中国象棋引擎",
      message: "将通过已配置的代理下载 Pikafish 官方发行包（约 53 MB，自动匹配当前平台架构），校验后安装到插件数据目录。",
      label: "开始安装",
    })) return;
    const action = document.getElementById("engineAction");
    isInstallingEngine = true;
    lastEngineInstallError = "";
    action.disabled = true;
    action.classList.add("is-loading");
    action.querySelector("span").textContent = "正在安装";
    renderEngine({ xiangqi_engine: xiangqiEngine });
    try {
      await endpoint("POST", "xiangqi/install");
      showToast("Pikafish 已安装并通过启动检查", "success");
    } catch (error) {
      lastEngineInstallError = error?.message || "引擎安装失败";
      showToast(lastEngineInstallError, "error");
    } finally {
      isInstallingEngine = false;
      action.classList.remove("is-loading");
      action.querySelector("span").textContent = "安装 / 更新";
      renderEngine({ xiangqi_engine: xiangqiEngine });
      await loadRooms({ force: true });
    }
  }

  async function installCloudflared() {
    if (isInstallingCloudflared) return;
    if (!await confirmAction({
      title: "下载 Cloudflare Tunnel",
      message: "将通过已配置的代理下载 Cloudflare 官方 cloudflared，并安装到插件数据目录。",
      label: "开始下载",
    })) return;
    const action = document.getElementById("cloudflaredAction");
    isInstallingCloudflared = true;
    lastCloudflaredInstallError = "";
    action.disabled = true;
    action.classList.add("is-loading");
    action.querySelector("span").textContent = "正在下载";
    renderCloudflared(cloudflared);
    try {
      await endpoint("POST", "cloudflared/install");
      showToast("cloudflared 已安装", "success");
    } catch (error) {
      lastCloudflaredInstallError = error?.message || "cloudflared 下载失败";
      showToast(lastCloudflaredInstallError, "error");
    } finally {
      isInstallingCloudflared = false;
      action.classList.remove("is-loading");
      action.querySelector("span").textContent = "下载 / 更新";
      renderCloudflared(cloudflared);
      await loadRooms({ force: true });
    }
  }

  function snapshotCurrentSettings() {
    const state = {};
    document.querySelectorAll("#gameSettingsGrid [data-game][data-setting]").forEach((input) => {
      const gameType = input.dataset.game;
      state[gameType] ||= {};
      state[gameType][input.dataset.setting] = input.dataset.type === "bool"
        ? Boolean(input.checked)
        : String(input.value);
    });
    return state;
  }

  function snapshotDecisionSettings() {
    const adapterEl = document.getElementById("decisionAdapter");
    if (!decisionSettings || !adapterEl) return null;
    return {
      adapter: String(adapterEl.value || "none"),
      api_base: String(document.getElementById("decisionApiBase")?.value || "").trim(),
      api_key: String(document.getElementById("decisionApiKey")?.value || "").trim(),
      clear_api_key: Boolean(decisionClearApiKey),
      model: String(document.getElementById("decisionModel")?.value || "").trim(),
      provider_id: String(document.getElementById("decisionProviderId")?.value || "").trim(),
      timeout_seconds: String(document.getElementById("decisionTimeout")?.value || "6").trim(),
      proxy: String(document.getElementById("decisionProxy")?.value || "").trim(),
    };
  }

  function decisionPresetByValue(value) {
    const list = Array.isArray(decisionSettings?.presets) ? decisionSettings.presets : [];
    const normalized = value === "system_one" ? "jev" : value;
    return list.find((item) => item.value === normalized) || list[0] || null;
  }

  function refreshDecisionFormState() {
    const card = document.getElementById("decisionSettingsCard");
    if (!card || !decisionSettings) return;
    const adapterEl = document.getElementById("decisionAdapter");
    const adapter = String(adapterEl?.value || "none");
    const preset = decisionPresetByValue(adapter);
    const isNone = adapter === "none";
    const showDirect = Boolean(preset?.direct);
    const showAstrbot = Boolean(preset?.astrbot);

    const detailGrid = document.getElementById("decisionDetailGrid");
    const timeoutField = document.getElementById("decisionTimeoutField");
    const apiBaseField = document.getElementById("decisionApiBaseField");
    const modelField = document.getElementById("decisionModelField");
    const apiKeyField = document.getElementById("decisionApiKeyField");
    const proxyField = document.getElementById("decisionProxyField");
    const providerIdField = document.getElementById("decisionProviderIdField");

    if (detailGrid) detailGrid.hidden = isNone;
    if (timeoutField) timeoutField.hidden = isNone;
    if (apiBaseField) apiBaseField.hidden = !showDirect;
    if (modelField) modelField.hidden = !showDirect;
    if (apiKeyField) apiKeyField.hidden = !showDirect;
    if (proxyField) proxyField.hidden = !showDirect;
    if (providerIdField) providerIdField.hidden = !showAstrbot;

    const apiBaseInput = document.getElementById("decisionApiBase");
    const modelInput = document.getElementById("decisionModel");
    if (apiBaseInput) {
      apiBaseInput.placeholder = preset?.default_url
        ? `默认：${preset.default_url}`
        : "留空使用默认官方接口地址";
    }
    if (modelInput) {
      modelInput.placeholder = preset?.default_model
        ? `默认：${preset.default_model}`
        : "留空使用默认模型名";
    }

    const keyStatus = document.getElementById("decisionKeyStatus");
    const clearBtn = document.getElementById("decisionKeyClear");
    const keyInput = document.getElementById("decisionApiKey");
    const typedKey = String(keyInput?.value || "").trim();
    const hasSavedKey = Boolean(decisionSettings.api_key_configured);

    if (keyStatus) {
      keyStatus.classList.remove("is-ok", "is-warn");
      if (typedKey) {
        keyStatus.textContent = "已输入新密钥（保存后生效）";
        keyStatus.classList.add("is-ok");
      } else if (decisionClearApiKey && hasSavedKey) {
        keyStatus.textContent = "待清除已保存密钥";
        keyStatus.classList.add("is-warn");
      } else if (hasSavedKey) {
        keyStatus.textContent = `已保存：${decisionSettings.api_key_masked || "****"}（留空保持不变）`;
        keyStatus.classList.add("is-ok");
      } else {
        keyStatus.textContent = "未配置";
      }
    }
    if (clearBtn) {
      clearBtn.hidden = !hasSavedKey;
      const labelSpan = clearBtn.querySelector("span");
      if (labelSpan) labelSpan.textContent = decisionClearApiKey ? "撤销清除" : "清除密钥";
      clearBtn.classList.toggle("is-armed", decisionClearApiKey);
    }

    const statusBadge = document.getElementById("decisionStatusBadge");
    if (statusBadge) {
      statusBadge.classList.remove("is-active", "is-warn");
      const hasEffectiveKey = Boolean(typedKey || (hasSavedKey && !decisionClearApiKey));
      const hasBase = Boolean(String(apiBaseInput?.value || "").trim());
      if (isNone) {
        statusBadge.textContent = "当前：无（回退对话主模型）";
      } else if (adapter === "astrbot") {
        if (decisionSettings.astrbot_native_supported) {
          statusBadge.textContent = "AstrBot 原生决策模式";
          statusBadge.classList.add("is-active");
        } else {
          statusBadge.textContent = "当前 AstrBot 未内置决策服务 · 建议改选直连";
          statusBadge.classList.add("is-warn");
        }
      } else if (showDirect && (hasEffectiveKey || hasBase)) {
        const nameMap = {
          laya: "Laya 直连",
          jev: "Jev 直连",
          system_one: "Jev 直连",
          gemini_decision: "Gemini Decisions",
          auto: "自动兼容",
        };
        statusBadge.textContent = `已就绪 · ${nameMap[adapter] || adapter}`;
        statusBadge.classList.add("is-active");
      } else if (adapter === "auto" && decisionSettings.astrbot_native_supported) {
        statusBadge.textContent = "已就绪 · AstrBot 原生优先";
        statusBadge.classList.add("is-active");
      } else {
        statusBadge.textContent = "待填写 API Key 或本地 API 地址";
        statusBadge.classList.add("is-warn");
      }
    }

    const compatNote = document.getElementById("decisionCompatNote");
    if (compatNote) {
      if (!decisionSettings.astrbot_native_supported) {
        compatNote.hidden = false;
        compatNote.textContent =
          "提示：当前 AstrBot 版本未内置决策模型服务，可直接在下方选择 Laya / Jev / gemini-decision-1 并填入 API 地址与密钥，保存即用。";
      } else {
        compatNote.hidden = true;
      }
    }
  }

  function bindDecisionControlsOnce() {
    if (decisionControlsBound) return;
    decisionControlsBound = true;

    const card = document.getElementById("decisionSettingsCard");
    if (!card) return;
    card.querySelectorAll("[data-decision]").forEach((el) => {
      const onChange = () => {
        if (el.id === "decisionApiKey" && String(el.value || "").trim()) {
          decisionClearApiKey = false;
        }
        clearModelTestResult(document.getElementById("decisionTestResult"));
        refreshDecisionFormState();
        updateModelsDirtyState();
      };
      el.addEventListener("input", onChange);
      el.addEventListener("change", onChange);
    });

    const revealBtn = document.getElementById("decisionKeyReveal");
    const keyInput = document.getElementById("decisionApiKey");
    if (revealBtn && keyInput) {
      revealBtn.addEventListener("click", () => {
        const nextType = keyInput.type === "password" ? "text" : "password";
        keyInput.type = nextType;
        setIconContent(revealBtn, nextType === "password" ? "eye" : "eye-off");
        icons();
      });
    }

    const clearBtn = document.getElementById("decisionKeyClear");
    if (clearBtn) {
      clearBtn.addEventListener("click", () => {
        decisionClearApiKey = !decisionClearApiKey;
        if (decisionClearApiKey && keyInput) keyInput.value = "";
        refreshDecisionFormState();
        updateModelsDirtyState();
      });
    }
  }

  function renderDecisionSettings(decision) {
    const card = document.getElementById("decisionSettingsCard");
    if (!card) return;
    decisionSettings = decision && typeof decision === "object" ? decision : null;
    decisionClearApiKey = false;
    if (!decisionSettings) {
      card.hidden = true;
      savedDecisionSnapshot = null;
      return;
    }
    card.hidden = false;
    bindDecisionControlsOnce();

    const adapterEl = document.getElementById("decisionAdapter");
    if (adapterEl) {
      adapterEl.replaceChildren();
      const presets = Array.isArray(decisionSettings.presets) ? decisionSettings.presets : [];
      const currentAdapter = decisionSettings.adapter === "system_one"
        ? "jev"
        : String(decisionSettings.adapter || "none");
      presets.forEach((preset) => {
        const opt = document.createElement("option");
        opt.value = preset.value;
        opt.textContent = preset.label;
        opt.selected = preset.value === currentAdapter;
        adapterEl.appendChild(opt);
      });
    }
    const setVal = (id, val) => {
      const node = document.getElementById(id);
      if (node) node.value = val ?? "";
    };
    setVal("decisionApiBase", decisionSettings.api_base || "");
    setVal("decisionModel", decisionSettings.model || "");
    setVal("decisionApiKey", "");
    const keyInput = document.getElementById("decisionApiKey");
    if (keyInput) keyInput.type = "password";
    setVal("decisionTimeout", String(decisionSettings.timeout_seconds ?? 6));
    setVal("decisionProxy", decisionSettings.proxy || "");
    setVal("decisionProviderId", decisionSettings.provider_id || "");

    refreshDecisionFormState();
    savedDecisionSnapshot = snapshotDecisionSettings();
  }

  function providerLabel(pid) {
    const clean = String(pid || "").trim();
    if (!clean) return "";
    const match = availableProviders.find((item) => item.id === clean);
    return match ? (match.label || match.id) : clean;
  }

  function populateProviderSelect(selectEl, currentVal, { mode = "game", defaultPid = "" } = {}) {
    if (!selectEl) return;
    const val = String(currentVal || "").trim();
    const globalPid = String(defaultPid || "").trim();
    selectEl.replaceChildren();

    const addOpt = (optVal, label) => {
      const opt = document.createElement("option");
      opt.value = optVal;
      opt.textContent = label;
      opt.selected = optVal === val;
      selectEl.appendChild(opt);
    };

    if (mode === "global") {
      addOpt("", "无（默认回退对话主模型）");
    } else if (mode === "vision") {
      addOpt("", "无（跟随你画我猜 / 通用 / 对话主模型）");
    } else if (globalPid) {
      addOpt("", `跟随通用模型（${globalPid}）`);
      addOpt(forceMainValue, "无（强制回退对话主模型）");
    } else {
      addOpt("", "无（默认回退对话主模型）");
      if (val === forceMainValue) {
        addOpt(forceMainValue, "无（强制回退对话主模型）");
      }
    }

    let matched = !val || (mode === "game" && val === forceMainValue);
    availableProviders.forEach((prov) => {
      const pid = String(prov.id || "").trim();
      if (!pid) return;
      addOpt(pid, prov.label || pid);
      if (pid === val) matched = true;
    });

    if (!matched && val) {
      addOpt(val, `已配置（当前未加载）：${val}`);
    }
    selectEl.value = val;
  }

  function resolveEffectiveModelInfo(gamePid, defaultPid) {
    const pid = String(gamePid || "").trim();
    const globalPid = String(defaultPid || "").trim();
    if (pid === forceMainValue) {
      return {
        kind: "force-main",
        badgeText: "无 · 强制主模型",
        tooltip: "已显式选择无：跳过通用游戏模型，直接回退当前会话对话主模型",
      };
    }
    if (pid) {
      return {
        kind: "custom",
        badgeText: `✦ 专属：${pid}`,
        tooltip: `单游戏精确指定：${providerLabel(pid)}`,
      };
    }
    if (globalPid) {
      return {
        kind: "global",
        badgeText: `通用：${globalPid}`,
        tooltip: `跟随通用游戏模型：${providerLabel(globalPid)}`,
      };
    }
    return {
      kind: "default",
      badgeText: "对话主模型",
      tooltip: "未配置覆盖，默认回退当前会话对话主模型",
    };
  }

  function snapshotModelsSettings() {
    const defaultEl = document.getElementById("defaultGameProvider");
    const visionEl = document.getElementById("drawGuessVisionProvider");
    if (!defaultEl) return null;
    const games = {};
    document.querySelectorAll("#gameModelsGrid select[data-model-game]").forEach((sel) => {
      games[sel.dataset.modelGame] = String(sel.value || "").trim();
    });
    return {
      default_provider_id: String(defaultEl.value || "").trim(),
      draw_guess_vision_provider_id: String(visionEl?.value || "").trim(),
      games,
    };
  }

  function syncGameModelOptionsForGlobalChange() {
    const defaultPid = String(document.getElementById("defaultGameProvider")?.value || "").trim();
    document.querySelectorAll("#gameModelsGrid select[data-model-game]").forEach((sel) => {
      const prevVal = String(sel.value || "").trim();
      populateProviderSelect(sel, prevVal, { mode: "game", defaultPid });
    });
    updateModelsDirtyState();
  }

  function setModelTestResult(el, { state = "clear", text = "", title = "" } = {}) {
    if (!el) return;
    el.classList.remove("is-loading", "is-ok", "is-error", "is-info");
    if (state === "clear" || !text) {
      el.textContent = "";
      el.removeAttribute("title");
      el.hidden = true;
      return;
    }
    el.classList.add(`is-${state}`);
    el.textContent = text;
    if (title) el.title = title;
    else el.removeAttribute("title");
    el.hidden = false;
  }

  function clearModelTestResult(el) {
    setModelTestResult(el, { state: "clear" });
  }

  async function runModelTest(btn, resultEl, payload, { loadingText = "正在发送连通性探针…", testingLabel = "测试中…", pairedButtons = [] } = {}) {
    if (!btn || btn.disabled) return;
    const labelSpan = btn.querySelector("span");
    const prevLabel = labelSpan ? labelSpan.textContent : "";
    const lockBtns = [btn, ...pairedButtons].filter(Boolean);
    lockBtns.forEach((b) => { b.disabled = true; });
    btn.classList.add("is-testing");
    if (labelSpan) labelSpan.textContent = testingLabel;
    setModelTestResult(resultEl, { state: "loading", text: loadingText });
    try {
      const res = await endpoint("POST", "models/test", payload);
      const msg = String(res?.message || (res?.ok ? "模型连接正常" : "模型测试未通过"));
      const preview = String(res?.preview || "").trim();
      const tooltip = preview ? `${msg}｜模型回复：${preview}` : msg;
      if (res?.ok) {
        const prefix = res?.benchmark ? "⚡ " : "✓ ";
        setModelTestResult(resultEl, { state: "ok", text: `${prefix}${msg}`, title: tooltip });
        showToast(msg, "success");
      } else if (res?.skipped || res?.partial) {
        setModelTestResult(resultEl, { state: "info", text: `ℹ ${msg}`, title: msg });
        showToast(msg, "info");
      } else {
        setModelTestResult(resultEl, { state: "error", text: `✕ ${msg}`, title: msg });
        showToast(msg, "error");
      }
    } catch (error) {
      const msg = error?.message || "模型测试请求失败";
      setModelTestResult(resultEl, { state: "error", text: `✕ ${msg}`, title: msg });
      showToast(msg, "error");
    } finally {
      lockBtns.forEach((b) => { b.disabled = false; });
      btn.classList.remove("is-testing");
      if (labelSpan) labelSpan.textContent = prevLabel;
    }
  }

  function testGlobalModel() {
    const providerId = String(document.getElementById("defaultGameProvider")?.value || "").trim();
    return runModelTest(
      document.getElementById("testGlobalModelBtn"),
      document.getElementById("globalModelTestResult"),
      { target: "global", provider_id: providerId },
    );
  }

  function testVisionModel() {
    const providerId = String(document.getElementById("drawGuessVisionProvider")?.value || "").trim();
    const defaultPid = String(document.getElementById("defaultGameProvider")?.value || "").trim();
    const drawGuessPid = String(
      document.querySelector('#gameModelsGrid select[data-model-game="draw_guess"]')?.value || ""
    ).trim();
    return runModelTest(
      document.getElementById("testVisionModelBtn"),
      document.getElementById("visionModelTestResult"),
      {
        target: "vision",
        provider_id: providerId,
        draw_guess_provider_id: drawGuessPid,
        default_provider_id: defaultPid,
      },
    );
  }

  function buildDecisionTestPayload() {
    const dec = snapshotDecisionSettings();
    if (!dec) return null;
    const timeoutEl = document.getElementById("decisionTimeout");
    if (timeoutEl && !timeoutEl.closest("[hidden]") && !timeoutEl.reportValidity()) {
      showToast("请先修正决策模型超时时间（2–30 秒）", "error");
      return null;
    }
    const decisionPayload = {
      adapter: dec.adapter,
      api_base: dec.api_base,
      model: dec.model,
      provider_id: dec.provider_id,
      timeout_seconds: Number(dec.timeout_seconds || 6),
      proxy: dec.proxy,
    };
    if (dec.clear_api_key) {
      decisionPayload.clear_api_key = true;
    } else if (dec.api_key) {
      decisionPayload.api_key = dec.api_key;
    }
    return decisionPayload;
  }

  function testDecisionModel() {
    const decisionPayload = buildDecisionTestPayload();
    if (!decisionPayload) return;
    return runModelTest(
      document.getElementById("testDecisionModelBtn"),
      document.getElementById("decisionTestResult"),
      { target: "decision", rounds: 1, decision: decisionPayload },
      { pairedButtons: [document.getElementById("benchmarkDecisionModelBtn")] },
    );
  }

  function benchmarkDecisionModel() {
    const decisionPayload = buildDecisionTestPayload();
    if (!decisionPayload) return;
    return runModelTest(
      document.getElementById("benchmarkDecisionModelBtn"),
      document.getElementById("decisionTestResult"),
      { target: "decision", rounds: 3, decision: decisionPayload },
      {
        loadingText: "正在连续发起 3 次决策测速（冷启动 + 热连接）…",
        testingLabel: "测速中…",
        pairedButtons: [document.getElementById("testDecisionModelBtn")],
      },
    );
  }

  function testGameModel(gameType, btn, resultEl) {
    const sel = document.querySelector(`#gameModelsGrid select[data-model-game="${gameType}"]`);
    const providerId = String(sel?.value || "").trim();
    const defaultPid = String(document.getElementById("defaultGameProvider")?.value || "").trim();
    return runModelTest(btn, resultEl, {
      target: "game",
      game_type: gameType,
      provider_id: providerId,
      default_provider_id: defaultPid,
    });
  }

  function bindModelsControlsOnce() {
    if (modelsControlsBound) return;
    modelsControlsBound = true;
    document.getElementById("defaultGameProvider")?.addEventListener("change", () => {
      clearModelTestResult(document.getElementById("globalModelTestResult"));
      clearModelTestResult(document.getElementById("visionModelTestResult"));
      document.querySelectorAll("#gameModelsGrid .model-test-result").forEach((el) => clearModelTestResult(el));
      syncGameModelOptionsForGlobalChange();
    });
    document.getElementById("drawGuessVisionProvider")?.addEventListener("change", () => {
      clearModelTestResult(document.getElementById("visionModelTestResult"));
      updateModelsDirtyState();
    });
    document.getElementById("testGlobalModelBtn")?.addEventListener("click", testGlobalModel);
    document.getElementById("testVisionModelBtn")?.addEventListener("click", testVisionModel);
    document.getElementById("testDecisionModelBtn")?.addEventListener("click", testDecisionModel);
    document.getElementById("benchmarkDecisionModelBtn")?.addEventListener("click", benchmarkDecisionModel);
  }

  function updateModelsFilterCounts(currentGamesMap = null) {
    const list = Array.isArray(modelsSettings?.games) ? modelsSettings.games : [];
    const counts = {
      all: list.length,
      custom: 0,
      board: 0,
      strategy: 0,
      deduction: 0,
      party: 0,
      coop: 0,
      multiplayer: 0,
    };
    list.forEach((game) => {
      const cat = gameCategory(game.game_type);
      if (cat in counts) counts[cat] += 1;
      const pid = currentGamesMap
        ? String(currentGamesMap[game.game_type] || "").trim()
        : String(game.provider_id || "").trim();
      if (pid) counts.custom += 1;
    });
    Object.entries(counts).forEach(([key, count]) => {
      const node = document.querySelector(`[data-models-count="${key}"]`);
      if (node) node.textContent = String(count);
    });
  }

  function applyModelsVisibility({ animate = false } = {}) {
    const curr = snapshotModelsSettings();
    updateModelsFilterCounts(curr?.games || null);
    const grid = document.getElementById("gameModelsGrid");
    if (!grid) return;
    const list = Array.isArray(modelsSettings?.games) ? modelsSettings.games : [];
    const query = modelsSearchQuery.trim().toLowerCase();
    const defaultPid = String(curr?.default_provider_id || "").trim();
    let visibleCount = 0;

    grid.querySelectorAll(".game-model-card").forEach((card) => {
      const gameType = card.dataset.game || "";
      const category = gameCategory(gameType);
      const game = list.find((item) => item.game_type === gameType);
      const sel = card.querySelector("select[data-model-game]");
      const pid = String(sel?.value || "").trim();
      const effective = resolveEffectiveModelInfo(pid, defaultPid);
      const matchesFilter = activeModelsFilter === "all"
        || (activeModelsFilter === "custom" ? Boolean(pid) : category === activeModelsFilter);
      const haystack = [
        gameType,
        game?.label || "",
        game?.description || "",
        gameCategoryLabel(gameType),
        pid,
        providerLabel(pid),
        effective.badgeText,
      ].join(" ").toLowerCase();
      const matchesQuery = !query || haystack.includes(query);
      const visible = matchesFilter && matchesQuery;
      card.hidden = !visible;
      if (visible) {
        if (animate && shouldAnimate()) {
          card.classList.remove("is-card-enter");
          for (let i = 1; i <= 13; i += 1) card.classList.remove(`stagger-${i}`);
          void card.offsetWidth;
          applyCardStagger(card, visibleCount);
        }
        visibleCount += 1;
      }
    });

    grid.hidden = visibleCount === 0;
    if (modelsFilterEmpty) {
      modelsFilterEmpty.hidden = visibleCount > 0 || list.length === 0;
    }
  }

  function setActiveModelsFilter(filter) {
    activeModelsFilter = filter;
    document.querySelectorAll(".models-filter-pill[data-models-filter]").forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.modelsFilter === filter);
    });
    applyModelsVisibility({ animate: true });
  }

  function updateModelsDirtyState() {
    const curr = snapshotModelsSettings();
    if (!curr) return;
    const saved = savedModelsSnapshot || { default_provider_id: "", draw_guess_vision_provider_id: "", games: {} };
    const defaultPid = curr.default_provider_id;
    let globalDirty = 0;
    if (curr.default_provider_id !== saved.default_provider_id) globalDirty += 1;
    if (curr.draw_guess_vision_provider_id !== saved.draw_guess_vision_provider_id) globalDirty += 1;

    const globalCard = document.getElementById("globalModelCard");
    if (globalCard) {
      globalCard.classList.toggle("is-dirty", globalDirty > 0);
      const note = document.getElementById("globalModelDirtyNote");
      if (note) note.textContent = globalDirty > 0 ? `${globalDirty} 项未保存` : "";
    }

    let gameDirty = 0;
    let customCount = 0;
    const gameEntries = Object.entries(curr.games);
    const totalGames = gameEntries.length;

    gameEntries.forEach(([gameType, pid]) => {
      if (pid) customCount += 1;
      const isDirty = (saved.games?.[gameType] ?? "") !== pid;
      if (isDirty) gameDirty += 1;

      const effective = resolveEffectiveModelInfo(pid, defaultPid);
      const card = document.querySelector(`.game-model-card[data-game="${gameType}"]`);
      if (card) {
        card.classList.toggle("is-dirty", isDirty);
        card.classList.toggle("is-custom", effective.kind === "custom");
        card.classList.toggle("is-force-main", effective.kind === "force-main");
        const pill = card.querySelector(".model-effective-pill");
        if (pill) {
          pill.className = `model-effective-pill is-${effective.kind}`;
          pill.textContent = effective.badgeText;
          pill.title = effective.tooltip;
        }
        const dirtyNote = card.querySelector(".card-dirty-note");
        if (dirtyNote) dirtyNote.textContent = isDirty ? "未保存" : "";
      }
    });

    const currDec = snapshotDecisionSettings();
    let decDirty = 0;
    if (currDec && savedDecisionSnapshot) {
      Object.entries(currDec).forEach(([key, val]) => {
        if (savedDecisionSnapshot[key] !== val) decDirty += 1;
      });
    }
    const decCard = document.getElementById("decisionSettingsCard");
    if (decCard) {
      decCard.classList.toggle("is-dirty", decDirty > 0);
      const decNote = document.getElementById("decisionDirtyNote");
      if (decNote) decNote.textContent = decDirty > 0 ? `${decDirty} 项未保存` : "";
    }

    const totalDirty = globalDirty + gameDirty + decDirty;

    const defaultPill = document.getElementById("modelsDefaultPill");
    if (defaultPill) {
      defaultPill.textContent = defaultPid ? `通用：${defaultPid}` : "通用：对话主模型";
      defaultPill.classList.toggle("is-accent", Boolean(defaultPid));
      defaultPill.title = defaultPid ? `通用游戏模型：${providerLabel(defaultPid)}` : "未设通用模型，默认回退对话主模型";
    }

    const overrideSummary = document.getElementById("modelsOverrideSummary");
    if (overrideSummary && totalGames) {
      overrideSummary.textContent = `单独指定 ${customCount} / ${totalGames}`;
    }

    const tabModelsBadge = document.getElementById("tabModelsBadge");
    if (tabModelsBadge) {
      if (defaultPid && customCount > 0) {
        tabModelsBadge.textContent = `通用+${customCount}`;
      } else if (customCount > 0) {
        tabModelsBadge.textContent = `专属 ${customCount}`;
      } else if (defaultPid) {
        tabModelsBadge.textContent = "通用";
      } else if (currDec && currDec.adapter && currDec.adapter !== "none") {
        tabModelsBadge.textContent = "决策";
      } else {
        tabModelsBadge.textContent = "默认";
      }
    }

    const dirtyIndicator = document.getElementById("modelsDirtyIndicator");
    const dirtyCountText = document.getElementById("modelsDirtyCountText");
    if (dirtyIndicator && dirtyCountText) {
      dirtyIndicator.hidden = totalDirty === 0;
      dirtyCountText.textContent = `有 ${totalDirty} 项未保存更改`;
    }

    const saveBtn = document.getElementById("saveModelsAction");
    if (saveBtn) saveBtn.classList.toggle("has-dirty", totalDirty > 0);

    updateModelsFilterCounts(curr.games);
    if (activeModelsFilter === "custom") {
      applyModelsVisibility({ animate: false });
    }
  }

  function renderModelsPanel(data, { animate = false } = {}) {
    modelsSettings = data?.models && typeof data.models === "object"
      ? data.models
      : {
        default_provider_id: "",
        draw_guess_vision_provider_id: "",
        force_main_value: "__main__",
        games: gameSettings.map((g) => ({
          game_type: g.game_type,
          label: g.label,
          description: g.description,
          enabled: g.enabled,
          provider_id: String((g.fields || []).find((f) => f.key === "provider_id")?.value || "").trim(),
        })),
      };
    forceMainValue = String(modelsSettings.force_main_value || "__main__");
    bindModelsControlsOnce();

    const detectedPill = document.getElementById("providersDetectedPill");
    if (detectedPill) {
      if (availableProviders.length > 0) {
        detectedPill.textContent = `已检测 ${availableProviders.length} 个 AstrBot 模型`;
        detectedPill.classList.add("is-active");
      } else {
        detectedPill.textContent = "未检测到可选 Provider（将回退对话主模型）";
        detectedPill.classList.remove("is-active");
      }
    }

    const defaultPid = String(modelsSettings.default_provider_id || "").trim();
    const visionPid = String(modelsSettings.draw_guess_vision_provider_id || "").trim();
    populateProviderSelect(document.getElementById("defaultGameProvider"), defaultPid, { mode: "global" });
    populateProviderSelect(document.getElementById("drawGuessVisionProvider"), visionPid, { mode: "vision" });
    clearModelTestResult(document.getElementById("globalModelTestResult"));
    clearModelTestResult(document.getElementById("visionModelTestResult"));
    clearModelTestResult(document.getElementById("decisionTestResult"));

    const grid = document.getElementById("gameModelsGrid");
    if (grid) {
      grid.replaceChildren();
      const list = Array.isArray(modelsSettings.games) ? modelsSettings.games : [];
      list.forEach((game) => {
        const pid = String(game.provider_id || "").trim();
        const effective = resolveEffectiveModelInfo(pid, defaultPid);

        const card = document.createElement("article");
        card.className = "game-model-card";
        card.dataset.game = game.game_type;
        if (!game.enabled) card.classList.add("is-game-disabled");

        const head = document.createElement("div");
        head.className = "game-model-head";

        const badge = document.createElement("span");
        badge.className = `game-badge game-${game.game_type}`;
        badge.setAttribute("aria-hidden", "true");
        setIconContent(badge, gameIcon(game.game_type));

        const titleWrap = document.createElement("div");
        titleWrap.className = "game-model-title-wrap";
        const titleRow = document.createElement("div");
        titleRow.className = "game-model-title-row";
        titleRow.append(
          createText("h4", game.label),
          createText("span", gameCategoryLabel(game.game_type), "game-category-tag"),
        );
        if (!game.enabled) {
          titleRow.append(createText("span", "已关闭", "game-disabled-chip"));
        }
        titleWrap.append(titleRow, createText("p", game.description, "game-model-desc"));

        const effectivePill = createText("span", effective.badgeText, `model-effective-pill is-${effective.kind}`);
        effectivePill.title = effective.tooltip;

        head.append(badge, titleWrap);

        const controlRow = document.createElement("div");
        controlRow.className = "game-model-control";

        const metaRow = document.createElement("div");
        metaRow.className = "game-model-meta-row";
        metaRow.append(effectivePill, createText("span", "", "card-dirty-note"));

        const fieldWrap = document.createElement("div");
        fieldWrap.className = "setting-field setting-provider game-model-select-wrap";
        const selectRow = document.createElement("div");
        selectRow.className = "provider-select-row is-compact";
        const select = document.createElement("select");
        select.dataset.modelGame = game.game_type;
        select.setAttribute("aria-label", `${game.label}使用模型`);
        populateProviderSelect(select, pid, { mode: "game", defaultPid });

        const testBtn = document.createElement("button");
        testBtn.type = "button";
        testBtn.className = "secondary-button model-test-btn compact-test-btn";
        testBtn.dataset.testGame = game.game_type;
        testBtn.title = `测试「${game.label}」当前生效模型`;
        setIconContent(testBtn, "zap", "测试");

        const testResult = document.createElement("p");
        testResult.className = "model-test-result is-compact";
        testResult.dataset.testResult = game.game_type;
        testResult.hidden = true;

        select.addEventListener("change", () => {
          clearModelTestResult(testResult);
          updateModelsDirtyState();
        });
        testBtn.addEventListener("click", () => testGameModel(game.game_type, testBtn, testResult));

        selectRow.append(select, testBtn);
        fieldWrap.append(selectRow, testResult);

        controlRow.append(metaRow, fieldWrap);
        card.append(head, controlRow);
        grid.appendChild(card);
      });
    }

    renderDecisionSettings(data?.decision || null);
    savedModelsSnapshot = snapshotModelsSettings();
    updateModelsDirtyState();
    applyModelsVisibility({ animate });
  }

  function resetAllGameModels() {
    let changed = 0;
    document.querySelectorAll("#gameModelsGrid select[data-model-game]").forEach((sel) => {
      if (String(sel.value || "").trim() !== "") {
        sel.value = "";
        changed += 1;
      }
    });
    updateModelsDirtyState();
    applyModelsVisibility({ animate: false });
    if (changed > 0) {
      showToast(`已重置 ${changed} 款游戏恢复跟随通用模型，点击保存后生效`, "info");
    } else {
      showToast("全部游戏当前均已跟随通用模型", "info");
    }
  }

  function collectModelsPayload() {
    const models = snapshotModelsSettings();
    if (!models) throw new Error("模型配置尚未加载完成");
    const payload = {
      models: {
        default_provider_id: models.default_provider_id,
        draw_guess_vision_provider_id: models.draw_guess_vision_provider_id,
        games: models.games,
      },
    };
    const dec = snapshotDecisionSettings();
    if (dec) {
      const timeoutEl = document.getElementById("decisionTimeout");
      if (timeoutEl && !timeoutEl.closest("[hidden]") && !timeoutEl.reportValidity()) {
        throw new Error("请修正决策模型超时时间（2–30 秒）");
      }
      const decisionPayload = {
        adapter: dec.adapter,
        api_base: dec.api_base,
        model: dec.model,
        provider_id: dec.provider_id,
        timeout_seconds: Number(dec.timeout_seconds || 6),
        proxy: dec.proxy,
      };
      if (dec.clear_api_key) {
        decisionPayload.clear_api_key = true;
      } else if (dec.api_key) {
        decisionPayload.api_key = dec.api_key;
      }
      payload.decision = decisionPayload;
    }
    return payload;
  }

  async function saveModels() {
    const action = document.getElementById("saveModelsAction");
    if (action) action.disabled = true;
    try {
      const data = await endpoint("POST", "settings/update", collectModelsPayload());
      renderSettings(data, { animate: false });
      showToast("模型配置已保存并即时热生效", "success");
      await loadRooms({ force: true });
    } catch (error) {
      showToast(error?.message || "模型配置保存失败", "error");
    } finally {
      if (action) action.disabled = false;
    }
  }

  function updateSettingsDirtyState() {
    const current = snapshotCurrentSettings();
    let totalDirty = 0;
    let enabledCount = 0;
    const totalGames = Object.keys(current).length;

    Object.entries(current).forEach(([gameType, values]) => {
      if (values.enabled) enabledCount += 1;
      const saved = savedSettingsSnapshot[gameType] || {};
      let cardDirtyCount = 0;
      Object.entries(values).forEach(([key, val]) => {
        if (saved[key] !== val) cardDirtyCount += 1;
      });
      totalDirty += cardDirtyCount;

      const card = document.querySelector(`.game-setting-card[data-game="${gameType}"]`);
      if (card) {
        card.classList.toggle("is-dirty", cardDirtyCount > 0);
        const note = card.querySelector(".card-dirty-note");
        if (note) note.textContent = cardDirtyCount > 0 ? `${cardDirtyCount} 项未保存` : "";
      }
    });

    const summary = document.getElementById("settingsEnabledSummary");
    if (summary && totalGames) summary.textContent = `已开放 ${enabledCount} / ${totalGames}`;

    const tabGamesCount = document.getElementById("tabGamesCount");
    if (tabGamesCount && totalGames) tabGamesCount.textContent = `${enabledCount}/${totalGames}`;

    const dirtyIndicator = document.getElementById("dirtyIndicator");
    const dirtyCountText = document.getElementById("dirtyCountText");
    if (dirtyIndicator && dirtyCountText) {
      dirtyIndicator.hidden = totalDirty === 0;
      dirtyCountText.textContent = `有 ${totalDirty} 项未保存更改`;
    }
    const saveBtn = document.getElementById("saveSettingsAction");
    if (saveBtn) saveBtn.classList.toggle("has-dirty", totalDirty > 0);
  }

  function settingInput(game, field) {
    const wrapper = document.createElement("label");
    wrapper.className = `setting-field setting-${field.type}`;
    const heading = document.createElement("span");
    heading.className = "setting-label";
    heading.textContent = field.label;
    wrapper.appendChild(heading);

    let input;
    if (field.type === "bool") {
      input = document.createElement("input");
      input.type = "checkbox";
      input.checked = Boolean(field.value);
      const track = document.createElement("span");
      track.className = "switch-track";
      wrapper.classList.add("inline-switch");
      wrapper.append(input, track);
    } else if (field.type === "provider") {
      input = document.createElement("select");
      const currentVal = String(field.value || "").trim();
      const noneOpt = document.createElement("option");
      noneOpt.value = "";
      noneOpt.textContent = "无（默认回退对话主模型）";
      noneOpt.selected = !currentVal;
      input.appendChild(noneOpt);

      let matched = !currentVal;
      availableProviders.forEach((prov) => {
        const node = document.createElement("option");
        node.value = prov.id;
        node.textContent = prov.label || prov.id;
        if (prov.id === currentVal) {
          node.selected = true;
          matched = true;
        }
        input.appendChild(node);
      });
      if (!matched && currentVal) {
        const missingOpt = document.createElement("option");
        missingOpt.value = currentVal;
        missingOpt.textContent = `已配置（当前未加载）：${currentVal}`;
        missingOpt.selected = true;
        input.appendChild(missingOpt);
      }
      wrapper.appendChild(input);
    } else if (field.type === "select") {
      input = document.createElement("select");
      (field.options || []).forEach((option) => {
        const node = document.createElement("option");
        node.value = option.value;
        node.textContent = option.label;
        node.selected = String(option.value) === String(field.value);
        input.appendChild(node);
      });
      wrapper.appendChild(input);
    } else {
      const control = document.createElement("div");
      control.className = `setting-control ${field.unit ? "" : "no-unit"}`.trim();
      input = document.createElement("input");
      input.type = field.type === "int" ? "number" : "text";
      input.value = field.value ?? "";
      if (field.type === "int") {
        input.step = "1";
        input.required = true;
        input.min = String(field.minimum);
        input.max = String(field.maximum);
      }
      if (field.maximum_length) input.maxLength = Number(field.maximum_length);
      control.appendChild(input);
      if (field.unit) control.appendChild(createText("span", field.unit, "setting-unit"));
      wrapper.appendChild(control);
    }

    input.dataset.game = game.game_type;
    input.dataset.setting = field.key;
    input.dataset.type = field.type;
    input.dataset.default = JSON.stringify(field.default);
    input.addEventListener("input", updateSettingsDirtyState);
    input.addEventListener("change", updateSettingsDirtyState);

    if (field.hint) wrapper.appendChild(createText("small", field.hint, "setting-hint"));
    return wrapper;
  }

  function renderSettings(data, { animate = false, target = "all" } = {}) {
    gameSettings = Array.isArray(data.games) ? data.games : [];
    availableProviders = Array.isArray(data.available_providers) ? data.available_providers : [];
    renderModelsPanel(data, { animate: animate && (target === "models" || target === "all") });

    const grid = document.getElementById("gameSettingsGrid");
    grid.replaceChildren();

    gameSettings.forEach((game) => {
      const card = document.createElement("article");
      card.className = `game-setting-card ${game.enabled ? "enabled" : "disabled"}`;
      card.dataset.game = game.game_type;

      const header = document.createElement("header");
      const headLeft = document.createElement("div");
      headLeft.className = "game-setting-head";

      const badge = document.createElement("span");
      badge.className = `game-badge game-${game.game_type}`;
      badge.setAttribute("aria-hidden", "true");
      setIconContent(badge, gameIcon(game.game_type));
      headLeft.appendChild(badge);

      const identity = document.createElement("div");
      const titleRow = document.createElement("div");
      titleRow.className = "game-setting-title-row";
      const providerField = (game.fields || []).find((f) => f.key === "provider_id");
      const currentPid = String(providerField?.value || "").trim();
      const modelTagText = currentPid === forceMainValue
        ? "无 · 主模型"
        : (currentPid ? `✦ ${currentPid}` : "");
      const modelTag = createText("span", modelTagText, "game-model-tag");
      modelTag.hidden = !modelTagText;
      if (modelTagText) {
        modelTag.title = currentPid === forceMainValue
          ? "已在「模型配置」中强制回退对话主模型"
          : `已在「模型配置」中指定专属模型：${providerLabel(currentPid)}`;
      }
      titleRow.append(
        createText("h3", game.label),
        createText("span", gameCategoryLabel(game.game_type), "game-category-tag"),
        modelTag,
      );
      identity.append(titleRow);
      identity.append(createText("p", game.description));
      headLeft.appendChild(identity);

      const toggle = document.createElement("label");
      toggle.className = "game-toggle";
      const enabled = document.createElement("input");
      enabled.type = "checkbox";
      enabled.checked = Boolean(game.enabled);
      enabled.dataset.game = game.game_type;
      enabled.dataset.setting = "enabled";
      enabled.dataset.type = "bool";
      enabled.addEventListener("change", () => {
        card.classList.toggle("enabled", enabled.checked);
        card.classList.toggle("disabled", !enabled.checked);
        toggle.querySelector("strong").textContent = enabled.checked ? "已开启" : "已关闭";
        updateSettingsDirtyState();
      });
      toggle.append(
        enabled,
        createText("span", "", "switch-track"),
        createText("strong", enabled.checked ? "已开启" : "已关闭"),
      );
      header.append(headLeft, toggle);
      card.appendChild(header);

      const ruleFields = (game.fields || []).filter((field) => field.type !== "provider");
      const fields = document.createElement("div");
      fields.className = "setting-fields";
      ruleFields.forEach((field) => fields.appendChild(settingInput(game, field)));
      if (!ruleFields.length) {
        const empty = document.createElement("p");
        empty.className = "no-settings";
        setIconContent(
          empty,
          "sparkles",
          "此游戏暂无额外规则参数；如需指定专属 AI 模型请前往「模型配置」页。",
        );
        fields.appendChild(empty);
      }
      card.appendChild(fields);

      const cardFooter = document.createElement("div");
      cardFooter.className = "setting-card-footer";
      cardFooter.appendChild(createText("span", "", "card-dirty-note"));

      const reset = document.createElement("button");
      reset.type = "button";
      reset.className = "text-button";
      setIconContent(reset, "rotate-ccw", "恢复本游戏默认值");
      reset.addEventListener("click", () => resetGameSettings(game.game_type));
      cardFooter.appendChild(reset);

      card.appendChild(cardFooter);
      grid.appendChild(card);
    });

    document.getElementById("settingsNotice").textContent = data.notice || "";
    savedSettingsSnapshot = snapshotCurrentSettings();
    updateSettingsDirtyState();
    applySettingsVisibility({ animate: animate && (target === "settings" || target === "all") });
    icons();
  }

  function ensureMultiplayerFilterPill() {
    const container = document.querySelector(".settings-filter-pills");
    if (!container || container.querySelector('[data-settings-filter="multiplayer"]')) return;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "filter-pill settings-filter-pill";
    btn.dataset.settingsFilter = "multiplayer";
    const sp = document.createElement("span");
    sp.textContent = categoryLabels.multiplayer || "多人派对";
    const em = document.createElement("em");
    em.dataset.settingsCount = "multiplayer";
    em.textContent = "10";
    btn.append(sp, em);
    btn.addEventListener("click", () => setActiveSettingsFilter("multiplayer"));
    container.appendChild(btn);
    if (
      settingsSearchInput &&
      (settingsSearchInput.placeholder.includes("30")
        || settingsSearchInput.placeholder.includes("36")
        || settingsSearchInput.placeholder.includes("48"))
    ) {
      settingsSearchInput.placeholder = "筛选 62 款游戏配置…";
    }
  }

  function updateSettingsFilterCounts() {
    ensureMultiplayerFilterPill();
    const counts = { all: gameSettings.length, board: 0, strategy: 0, deduction: 0, party: 0, coop: 0, multiplayer: 0 };
    gameSettings.forEach((game) => {
      const cat = gameCategory(game.game_type);
      if (cat in counts) counts[cat] += 1;
    });
    Object.entries(counts).forEach(([key, count]) => {
      const node = document.querySelector(`[data-settings-count="${key}"]`);
      if (node) node.textContent = String(count);
    });
  }

  function applySettingsVisibility({ animate = false } = {}) {
    updateSettingsFilterCounts();
    const grid = document.getElementById("gameSettingsGrid");
    if (!grid) return;
    const query = settingsSearchQuery.trim().toLowerCase();
    let visibleCount = 0;

    grid.querySelectorAll(".game-setting-card").forEach((card) => {
      const gameType = card.dataset.game || "";
      const category = gameCategory(gameType);
      const game = gameSettings.find((item) => item.game_type === gameType);
      const matchesCategory = activeSettingsFilter === "all" || category === activeSettingsFilter;
      const haystack = [
        gameType,
        game?.label || "",
        game?.description || "",
        gameCategoryLabel(gameType),
        ...(game?.fields || []).map((f) => `${f.label || ""} ${f.hint || ""}`),
      ].join(" ").toLowerCase();
      const matchesQuery = !query || haystack.includes(query);
      const visible = matchesCategory && matchesQuery;
      card.hidden = !visible;
      if (visible) {
        if (animate && shouldAnimate()) {
          card.classList.remove("is-card-enter");
          for (let i = 1; i <= 13; i += 1) card.classList.remove(`stagger-${i}`);
          void card.offsetWidth;
          applyCardStagger(card, visibleCount);
        }
        visibleCount += 1;
      }
    });

    grid.hidden = visibleCount === 0;
    grid.classList.toggle("single-card", visibleCount === 1);
    if (settingsFilterEmpty) {
      settingsFilterEmpty.hidden = visibleCount > 0 || gameSettings.length === 0;
    }
  }

  function setActiveSettingsFilter(filter) {
    activeSettingsFilter = filter;
    document.querySelectorAll(".settings-filter-pill[data-settings-filter]").forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.settingsFilter === filter);
    });
    applySettingsVisibility({ animate: true });
  }

  function resetGameSettings(gameType) {
    const card = document.querySelector(`.game-setting-card[data-game="${gameType}"]`);
    if (!card) return;
    const enabled = card.querySelector('[data-setting="enabled"]');
    enabled.checked = true;
    enabled.dispatchEvent(new Event("change"));
    card.querySelectorAll("[data-default]").forEach((input) => {
      const value = JSON.parse(input.dataset.default || "null");
      if (input.type === "checkbox") input.checked = Boolean(value);
      else input.value = value ?? "";
    });
    updateSettingsDirtyState();
    showToast("已恢复默认值，点击保存后生效", "info");
  }

  function collectSettings() {
    const games = {};
    document.querySelectorAll("#gameSettingsGrid [data-game][data-setting]").forEach((input) => {
      const gameType = input.dataset.game;
      games[gameType] ||= {};
      let value = input.value;
      if (input.dataset.type === "bool") value = input.checked;
      if (input.dataset.type === "int") {
        if (!input.reportValidity()) throw new Error("请修正超出范围的数值");
        value = Number(input.value);
      }
      games[gameType][input.dataset.setting] = value;
    });
    return { games };
  }

  async function loadSettings({ animate = false, target = "all", silent = false } = {}) {
    const actions = [
      document.getElementById("reloadSettingsAction"),
      document.getElementById("reloadModelsAction"),
    ].filter(Boolean);
    actions.forEach((btn) => {
      btn.disabled = true;
      btn.classList.add("is-loading");
    });
    try {
      renderSettings(await endpoint("GET", "settings"), { animate, target });
    } catch (error) {
      if (!silent) showToast(error?.message || "无法读取配置", "error");
    } finally {
      actions.forEach((btn) => {
        btn.disabled = false;
        btn.classList.remove("is-loading");
      });
    }
  }

  async function saveSettings() {
    const action = document.getElementById("saveSettingsAction");
    action.disabled = true;
    try {
      const data = await endpoint("POST", "settings/update", collectSettings());
      renderSettings(data, { animate: false, target: "none" });
      showToast("游戏配置已保存", "success");
      await loadRooms({ force: true });
    } catch (error) {
      showToast(error?.message || "游戏配置保存失败", "error");
    } finally {
      action.disabled = false;
    }
  }

  // ==========================
  // Match Recap Memories Panel
  // ==========================
  function maskIdentifier(raw) {
    const str = String(raw || "").trim();
    if (!str) return "";
    if (!memMaskIds) return str;
    if (str.length <= 4) return `${str[0] || "*"}***`;
    return `${str.slice(0, 2)}***${str.slice(-2)}`;
  }

  function maskSessionId(sessionId) {
    const raw = String(sessionId || "").trim();
    if (!raw || !memMaskIds) return raw;
    const parts = raw.split(":");
    if (parts.length >= 2) {
      const tail = parts[parts.length - 1];
      if (tail && tail.length >= 4) {
        parts[parts.length - 1] = maskIdentifier(tail);
        return parts.join(":");
      }
    }
    return raw.replace(/\d{5,}/g, (digits) => maskIdentifier(digits));
  }

  function formatBytes(bytes) {
    const n = Number(bytes) || 0;
    if (n <= 0) return "0 B";
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
    return `${(n / (1024 * 1024)).toFixed(2)} MB`;
  }

  function formatDateTime(epochSeconds) {
    const ts = Number(epochSeconds);
    if (!Number.isFinite(ts) || ts <= 0) return "—";
    const d = new Date(ts * 1000);
    const pad = (v) => String(v).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function formatShortTime(epochSeconds) {
    const ts = Number(epochSeconds);
    if (!Number.isFinite(ts) || ts <= 0) return "暂无";
    const d = new Date(ts * 1000);
    const pad = (v) => String(v).padStart(2, "0");
    return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }

  function estimateTokens(chars) {
    const c = Number(chars) || 0;
    return Math.max(0, Math.round(c * 0.65));
  }

  function formatSessionLabel(session) {
    if (!session) return "未知会话";
    const scope = session.scope === "group" ? "群聊" : "私聊";
    if (session.scope === "group") {
      const gid = session.group_id ? maskIdentifier(session.group_id) : maskSessionId(session.session_id);
      return `${scope} ${gid}`;
    }
    const nm = String(session.owner_name || "").trim();
    const qq = session.owner_qq ? maskIdentifier(session.owner_qq) : maskSessionId(session.session_id);
    return nm ? `${scope} · ${nm} (${qq})` : `${scope} · ${qq}`;
  }

  function recapSessionLabel(recap) {
    if (recap.scope === "group") {
      const gid = recap.group_id ? maskIdentifier(recap.group_id) : maskSessionId(recap.session_id);
      return `群 ${gid}`;
    }
    const human = (recap.participants || []).find((p) => p.kind === "human" && p.name);
    const qq = recap.owner_qq ? maskIdentifier(recap.owner_qq) : maskSessionId(recap.session_id);
    return human ? `${human.name} · ${qq}` : `私聊 · ${qq}`;
  }

  function detailModeLabel(detail) {
    return {
      detailed: "详细复盘",
      result_only: "仅记录结局",
      off: "已关闭",
    }[detail] || String(detail || "详细复盘");
  }

  function readMemoryConfigForm() {
    return {
      recap_detail: document.getElementById("memCfgDetail")?.value || "detailed",
      hot_recap_window_minutes: Number(document.getElementById("memCfgHotMinutes")?.value || 60),
      recap_retention_days: Number(document.getElementById("memCfgRetentionDays")?.value || 7),
      recap_max_per_session: Number(document.getElementById("memCfgMaxPerSession")?.value || 20),
      recap_chat_max_turns: Number(document.getElementById("memCfgChatMaxTurns")?.value || 10),
      group_recap_context_enabled: Boolean(document.getElementById("memCfgGroupEnabled")?.checked),
      private_qq_game_context_enabled: Boolean(document.getElementById("memCfgPrivateEnabled")?.checked),
      include_webui_chat_in_recap: Boolean(document.getElementById("memCfgIncludeChat")?.checked),
      record_shared_experience: Boolean(document.getElementById("memCfgSharedExp")?.checked),
    };
  }

  function updateMemoryDirtyState() {
    const badge = document.getElementById("memDirtyBadge");
    if (!badge || !savedMemoryConfig) return;
    const current = readMemoryConfigForm();
    const dirty = Object.keys(current).some((k) => current[k] !== savedMemoryConfig[k]);
    badge.hidden = !dirty;
  }

  function applyMemoryConfigForm(cfg) {
    if (!cfg) return;
    const setVal = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.value = String(v);
    };
    const setChk = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.checked = Boolean(v);
    };
    setVal("memCfgDetail", cfg.recap_detail || "detailed");
    setVal("memCfgHotMinutes", cfg.hot_recap_window_minutes ?? 60);
    setVal("memCfgRetentionDays", cfg.recap_retention_days ?? 7);
    setVal("memCfgMaxPerSession", cfg.recap_max_per_session ?? 20);
    setVal("memCfgChatMaxTurns", cfg.recap_chat_max_turns ?? 10);
    setChk("memCfgGroupEnabled", cfg.group_recap_context_enabled !== false);
    setChk("memCfgPrivateEnabled", cfg.private_qq_game_context_enabled !== false);
    setChk("memCfgIncludeChat", cfg.include_webui_chat_in_recap !== false);
    setChk("memCfgSharedExp", cfg.record_shared_experience !== false);
    savedMemoryConfig = readMemoryConfigForm();
    updateMemoryDirtyState();
  }

  function populateMemoryDropdowns(stats) {
    const sessions = Array.isArray(stats?.sessions) ? stats.sessions : [];
    const games = Array.isArray(stats?.game_types) ? stats.game_types : [];

    const sSelect = document.getElementById("memSessionFilter");
    if (sSelect) {
      const prev = memSessionFilterVal;
      const opts = [new Option(`全部会话 (${sessions.length})`, "")];
      sessions.forEach((s) => {
        opts.push(new Option(`${formatSessionLabel(s)} · ${s.count} 条`, s.session_id));
      });
      sSelect.replaceChildren(...opts);
      const exists = sessions.some((s) => s.session_id === prev);
      memSessionFilterVal = exists ? prev : "";
      sSelect.value = memSessionFilterVal;
    }

    const clearSessBtn = document.getElementById("clearSelectedSessionBtn");
    if (clearSessBtn) clearSessBtn.hidden = !memSessionFilterVal;

    const gSelect = document.getElementById("memGameFilter");
    if (gSelect) {
      const prev = memGameFilterVal;
      const opts = [new Option(`全部游戏 (${games.length})`, "")];
      games.forEach((g) => {
        opts.push(new Option(`${g.game_label || gameLabel(g.game_type)} · ${g.count}`, g.game_type));
      });
      gSelect.replaceChildren(...opts);
      const exists = games.some((g) => g.game_type === prev);
      memGameFilterVal = exists ? prev : "";
      gSelect.value = memGameFilterVal;
    }

    const simSelect = document.getElementById("memSimSession");
    if (simSelect) {
      const prevSim = simSelect.value;
      const opts = [];
      if (!sessions.length) {
        opts.push(new Option("暂无已存会话（请先完成一局游戏）", ""));
      } else {
        sessions.forEach((s) => {
          const opt = new Option(`${formatSessionLabel(s)} (${s.count} 条)`, s.session_id);
          opt.dataset.scope = s.scope || "private";
          opt.dataset.qq = s.owner_qq || "";
          opts.push(opt);
        });
      }
      simSelect.replaceChildren(...opts);
      if (prevSim && sessions.some((s) => s.session_id === prevSim)) {
        simSelect.value = prevSim;
      }
      const runBtn = document.getElementById("runMemSimBtn");
      if (runBtn) runBtn.disabled = !sessions.length;
    }
  }

  function filteredMemoryItems() {
    const q = String(memSearchQuery || "").trim().toLowerCase();
    return memoryItems.filter((rec) => {
      if (activeMemFilter === "group" && rec.scope !== "group") return false;
      if (activeMemFilter === "private" && rec.scope !== "private") return false;
      if (activeMemFilter === "hot" && !rec.is_hot) return false;
      if (activeMemFilter === "chat" && !(rec.chat_count > 0)) return false;
      if (memSessionFilterVal && rec.session_id !== memSessionFilterVal) return false;
      if (memGameFilterVal && rec.game_type !== memGameFilterVal) return false;
      if (q) {
        const hay = [
          rec.game_label,
          rec.game_type,
          rec.outcome_text,
          rec.summary_line,
          rec.score_line,
          rec.room_id,
          rec.recap_id,
          rec.session_id,
          rec.group_id,
          rec.owner_qq,
          rec.move_excerpt,
          ...(rec.highlights || []),
          ...(rec.revealed_facts || []),
          ...(rec.participants || []).map((p) => `${p.name || ""} ${p.model || ""}`),
          ...(rec.chat_excerpt || []).map((c) => `${c.speaker || ""} ${c.text || ""}`),
        ].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderMemoryFilterCounts() {
    const counts = {
      all: memoryItems.length,
      group: memoryItems.filter((r) => r.scope === "group").length,
      private: memoryItems.filter((r) => r.scope === "private").length,
      hot: memoryItems.filter((r) => r.is_hot).length,
      chat: memoryItems.filter((r) => r.chat_count > 0).length,
    };
    Object.entries(counts).forEach(([key, val]) => {
      const node = document.querySelector(`[data-mem-count="${key}"]`);
      if (node) node.textContent = String(val);
    });
  }

  function buildMemoryCard(rec, index, { animate = false } = {}) {
    const card = document.createElement("article");
    card.className = `memory-card is-${rec.scope === "group" ? "group" : "private"}${rec.is_hot ? " is-hot" : ""}`;
    card.dataset.recapId = rec.recap_id;
    if (animate) applyCardStagger(card, index);

    // Header
    const head = document.createElement("div");
    head.className = "memory-card-head";

    const idGroup = document.createElement("div");
    idGroup.className = "memory-game-id";
    const iconBox = document.createElement("span");
    iconBox.className = `memory-game-icon ${rec.scope === "group" ? "icon-info" : "icon-gold"}`;
    iconBox.setAttribute("aria-hidden", "true");
    iconBox.appendChild(createLucideIcon(gameIcon(rec.game_type)));

    const titleWrap = document.createElement("div");
    titleWrap.className = "memory-title-wrap";
    const titleRow = document.createElement("div");
    titleRow.className = "memory-title-row";
    titleRow.appendChild(createText("strong", rec.game_label || gameLabel(rec.game_type), "memory-game-title"));
    titleRow.appendChild(
      createText("span", rec.scope === "group" ? "群聊" : "私聊", `mem-badge is-${rec.scope === "group" ? "group" : "private"}`),
    );
    if (rec.is_hot) {
      titleRow.appendChild(createText("span", "热窗口", "mem-badge is-hot"));
    }
    const subMeta = createText(
      "span",
      `${recapSessionLabel(rec)} · 房 #${rec.room_id || "—"} · ${rec.when || formatDateTime(rec.created_at)}`,
      "memory-sub-meta",
    );
    subMeta.title = `时间：${formatDateTime(rec.created_at)} | 过期：${formatDateTime(rec.expires_at)}`;
    titleWrap.append(titleRow, subMeta);
    idGroup.append(iconBox, titleWrap);

    const tokenPill = createText(
      "span",
      `约 ${estimateTokens(rec.prompt_chars)} tok`,
      "mem-tok-pill",
    );
    tokenPill.title = `Prompt 展开字符数：${rec.prompt_chars || 0}`;
    head.append(idGroup, tokenPill);

    // Outcome
    const outcomeBox = document.createElement("div");
    outcomeBox.className = "memory-outcome";
    outcomeBox.appendChild(createText("p", rec.outcome_text || rec.summary_line || "已完成对局", "memory-outcome-text"));
    if (rec.score_line) {
      outcomeBox.appendChild(createText("span", rec.score_line, "memory-score-line"));
    }

    card.append(head, outcomeBox);

    // Participants
    const participants = Array.isArray(rec.participants) ? rec.participants : [];
    if (participants.length) {
      const pRow = document.createElement("div");
      pRow.className = "memory-chips-row";
      participants.slice(0, 6).forEach((p) => {
        const kind = p.kind === "external" ? "external" : (p.kind === "local_guest" ? "local_guest" : "human");
        const suffix = kind === "external"
          ? `外部Bot${p.model ? `·${p.model}` : ""}`
          : (kind === "local_guest" ? `客座AI${p.model ? `·${p.model}` : ""}` : "");
        const label = suffix ? `${p.name} (${suffix})` : p.name;
        const chip = createText("span", label, `mem-participant-chip is-${kind}`);
        pRow.appendChild(chip);
      });
      if (participants.length > 6) {
        pRow.appendChild(createText("span", `+${participants.length - 6}`, "mem-participant-chip"));
      }
      card.appendChild(pRow);
    }

    // Highlights & revealed facts preview
    const facts = document.createElement("div");
    facts.className = "memory-facts";
    const highlights = Array.isArray(rec.highlights) ? rec.highlights : [];
    const revealed = Array.isArray(rec.revealed_facts) ? rec.revealed_facts : [];
    if (highlights.length) {
      const row = document.createElement("div");
      row.className = "memory-fact-line";
      row.appendChild(createText("span", "亮点", "mem-fact-tag is-highlight"));
      row.appendChild(createText("span", highlights.slice(0, 2).join(" ｜ "), "mem-fact-text"));
      facts.appendChild(row);
    }
    if (revealed.length) {
      const row = document.createElement("div");
      row.className = "memory-fact-line";
      row.appendChild(createText("span", "真相", "mem-fact-tag is-revealed"));
      row.appendChild(createText("span", revealed.slice(0, 2).join(" ｜ "), "mem-fact-text"));
      facts.appendChild(row);
    }
    if (rec.move_excerpt) {
      const row = document.createElement("div");
      row.className = "memory-fact-line";
      row.appendChild(createText("span", "步序", "mem-fact-tag is-move"));
      row.appendChild(createText("span", rec.move_excerpt, "mem-fact-text is-mono"));
      facts.appendChild(row);
    }
    if (facts.childNodes.length) card.appendChild(facts);

    // Footer
    const foot = document.createElement("div");
    foot.className = "memory-card-footer";
    const footMeta = document.createElement("div");
    footMeta.className = "memory-foot-meta";
    const chatTag = createText(
      "span",
      rec.chat_count > 0 ? `对话摘录 ${rec.chat_count} 句` : "无对话摘录",
      `mem-mini-chip${rec.chat_count > 0 ? " is-active" : ""}`,
    );
    const timeTag = createText("span", formatDateTime(rec.created_at), "mem-mini-time");
    footMeta.append(chatTag, timeTag);

    const actions = document.createElement("div");
    actions.className = "memory-card-actions";
    const inspectBtn = document.createElement("button");
    inspectBtn.type = "button";
    inspectBtn.className = "secondary-button compact";
    setIconContent(inspectBtn, "eye", "详情 / Prompt");
    inspectBtn.addEventListener("click", () => openMemoryDetail(rec, "structured"));

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "mini-icon-button mem-del-btn";
    delBtn.title = "删除此条记忆";
    delBtn.setAttribute("aria-label", "删除此条记忆");
    delBtn.appendChild(createLucideIcon("trash-2"));
    delBtn.addEventListener("click", () => deleteMemoryRecord(rec));

    actions.append(inspectBtn, delBtn);
    foot.append(footMeta, actions);
    card.appendChild(foot);
    return card;
  }

  function renderMemoriesList({ animate = false } = {}) {
    const grid = document.getElementById("memoriesGrid");
    const emptyEl = document.getElementById("memoriesEmptyState");
    const filterEmptyEl = document.getElementById("memoriesFilterEmpty");
    if (!grid) return;

    renderMemoryFilterCounts();
    if (!memoryItems.length) {
      grid.replaceChildren();
      if (emptyEl) emptyEl.hidden = false;
      if (filterEmptyEl) filterEmptyEl.hidden = true;
      const desc = document.getElementById("memoriesEmptyDesc");
      if (desc && memorySnapshot?.config?.recap_detail === "off") {
        desc.textContent = "注意：当前 memory.recap_detail 已设为 off（关闭状态），完结对局不会写入记忆。可在上方「展开策略与自测」中切换为 detailed 并保存。";
      } else if (desc) {
        desc.textContent = "在 QQ 群聊或私聊中完成任意一局游戏后，系统会自动以 0-Token 提取亮点、终局真相与精选房内对话并落盘到 match_recaps.json。";
      }
      icons();
      return;
    }

    const visible = filteredMemoryItems();
    if (emptyEl) emptyEl.hidden = true;
    if (!visible.length) {
      grid.replaceChildren();
      if (filterEmptyEl) filterEmptyEl.hidden = false;
      icons();
      return;
    }

    if (filterEmptyEl) filterEmptyEl.hidden = true;
    const frag = document.createDocumentFragment();
    visible.forEach((rec, idx) => frag.appendChild(buildMemoryCard(rec, idx, { animate })));
    grid.replaceChildren(frag);
    icons();
  }

  function renderMemoriesSnapshot(data, { animate = false } = {}) {
    memorySnapshot = data || {};
    memoryItems = Array.isArray(data?.recaps) ? data.recaps : [];
    const stats = data?.stats || {};
    const cfg = data?.config || {};
    const diag = data?.diagnostics || {};
    const counters = diag.counters || {};

    const total = Number(stats.total) || 0;
    const globalCap = Number(stats.global_cap) || 400;
    const tabBadge = document.getElementById("tabMemoriesCount");
    if (tabBadge) tabBadge.textContent = String(total);

    const modePill = document.getElementById("memoriesModePill");
    if (modePill) {
      modePill.textContent = `模式：${detailModeLabel(cfg.recap_detail)}`;
      modePill.className = `count-pill${cfg.recap_detail === "off" ? " is-warn" : ""}`;
    }
    const filePill = document.getElementById("memoriesFilePill");
    if (filePill) {
      filePill.textContent = stats.file_exists
        ? `${stats.storage_file || "match_recaps.json"} · ${formatBytes(stats.file_size_bytes)}`
        : `${stats.storage_file || "match_recaps.json"} · 未创建`;
    }

    const setText = (id, text) => {
      const node = document.getElementById(id);
      if (node) node.textContent = text;
    };
    setText("memTotalCount", String(total));
    setText("memGlobalCap", `上限 ${globalCap}`);
    const qBar = document.getElementById("memQuotaBar");
    if (qBar) {
      qBar.max = Math.max(1, globalCap);
      qBar.value = Math.min(total, globalCap);
    }
    setText("memScopeSplit", `群聊 ${stats.group_count || 0} · 私聊 ${stats.private_count || 0}`);
    setText("memHotCount", String(stats.hot_count || 0));
    setText("memHotWindowLabel", `${cfg.hot_recap_window_minutes || 60} 分钟内`);
    setText("memSessionCount", String(stats.session_count || 0));
    setText("memRichSub", `含对话摘录 ${stats.chat_recap_count || 0} · 含客座 Bot ${stats.with_guest_bot_count || 0}`);

    const hitTotal = (Number(counters.index_injected) || 0)
      + (Number(counters.expanded_injected) || 0)
      + (Number(counters.tool_calls) || 0)
      + (Number(counters.qq_cmd_calls) || 0);
    setText("memHitTotal", String(hitTotal));
    setText(
      "memHitBreakdown",
      `入库 ${counters.recorded || 0} · 索引 ${counters.index_injected || 0} · 展开 ${counters.expanded_injected || 0} · 工具 ${counters.tool_calls || 0} · 指令 ${counters.qq_cmd_calls || 0}`,
    );

    const pathChip = document.getElementById("memStoragePathChip");
    if (pathChip) {
      const sp = String(stats.storage_path || stats.storage_file || "match_recaps.json");
      pathChip.textContent = `保留 ${stats.retention_days || 7} 天 · 每会话 ${stats.max_per_session || 20} 条`;
      pathChip.title = `文件路径：${sp}`;
    }

    // Health checks strip
    const checksEl = document.getElementById("memHealthChecks");
    if (checksEl) {
      const nodes = (diag.checks || []).map((chk) => {
        const level = ["ok", "warn", "error", "info"].includes(chk.level) ? chk.level : "info";
        const iconName = level === "ok"
          ? "check-circle-2"
          : (level === "warn" ? "alert-triangle" : (level === "error" ? "x-circle" : "info"));
        const pill = document.createElement("div");
        pill.className = `mem-health-item is-${level}`;
        pill.title = chk.detail || "";
        pill.appendChild(createLucideIcon(iconName));
        const copy = document.createElement("div");
        copy.className = "mem-health-copy";
        copy.appendChild(createText("strong", chk.label || ""));
        if (chk.detail) copy.appendChild(createText("span", chk.detail));
        pill.appendChild(copy);
        return pill;
      });
      checksEl.replaceChildren(...nodes);
    }

    // Runtime timeline strip
    const rtEl = document.getElementById("memRuntimeStrip");
    if (rtEl) {
      const bits = [
        `最近入库：${counters.last_recorded_at ? `${formatShortTime(counters.last_recorded_at)} (${counters.last_recorded_game || ""})` : "本次启动后暂无"}`,
        `最近注入：${counters.last_injected_at ? `${formatShortTime(counters.last_injected_at)} (${counters.last_injected_mode === "expanded" ? "单轮展开" : "精简索引"} · ${counters.last_injected_scope === "group" ? "群" : "私"})` : "暂无"}`,
        `最近工具检索：${counters.last_tool_at ? `${formatShortTime(counters.last_tool_at)} (“${counters.last_tool_query || "最近"}” → ${counters.last_tool_hits || 0} 条)` : "暂无"}`,
      ];
      if (counters.record_errors > 0) {
        bits.push(`入库异常：${counters.record_errors} 次`);
      }
      rtEl.replaceChildren(...bits.map((txt) => createText("span", txt, "mem-rt-item")));
    }

    applyMemoryConfigForm(cfg);
    populateMemoryDropdowns(stats);

    const clearAllBtn = document.getElementById("clearAllMemoriesAction");
    if (clearAllBtn) clearAllBtn.disabled = total === 0;
    const exportBtn = document.getElementById("exportMemoriesAction");
    if (exportBtn) exportBtn.disabled = total === 0;

    renderMemoriesList({ animate });
  }

  async function loadMemories({ animate = false, silent = false } = {}) {
    if (isFetchingMemories) return;
    isFetchingMemories = true;
    const btn = document.getElementById("reloadMemoriesAction");
    if (btn) {
      btn.disabled = true;
      btn.classList.add("is-loading");
    }
    try {
      const data = await endpoint("GET", "memories");
      renderMemoriesSnapshot(data, { animate });
    } catch (error) {
      if (!silent) showToast(error?.message || "无法读取复盘记忆", "error");
    } finally {
      isFetchingMemories = false;
      if (btn) {
        btn.disabled = false;
        btn.classList.remove("is-loading");
      }
    }
  }

  function renderMemoryDetailContent() {
    const body = document.getElementById("memDetailBody");
    const rec = activeDetailRecap;
    if (!body || !rec) return;

    document.querySelectorAll(".mem-detail-tab[data-detail-tab]").forEach((tab) => {
      const isAct = tab.dataset.detailTab === activeDetailTab;
      tab.classList.toggle("active", isAct);
      tab.setAttribute("aria-selected", String(isAct));
    });

    if (activeDetailTab === "prompt") {
      const note = createText(
        "p",
        `以下为 Bot 单轮展开时实际收到的 Prompt 文本（已剥离 QQ 号，房内发言位于 <UNTRUSTED_RECAP_DATA> 隔离边界内，共 ${rec.prompt_chars || 0} 字符 / 约 ${estimateTokens(rec.prompt_chars)} token）：`,
        "mem-detail-note",
      );
      const pre = createText("pre", rec.prompt_preview || "(空)", "mem-code-block is-tall");
      body.replaceChildren(note, pre);
      return;
    }

    if (activeDetailTab === "qq") {
      const note = createText("p", "以下为 QQ 指令 `/game 复盘` 直接展示给用户的文本卡片：", "mem-detail-note");
      const pre = createText("pre", rec.qq_preview || "(空)", "mem-code-block is-tall");
      body.replaceChildren(note, pre);
      return;
    }

    if (activeDetailTab === "json") {
      const copyObj = { ...rec };
      delete copyObj.prompt_preview;
      delete copyObj.qq_preview;
      if (memMaskIds) {
        copyObj.session_id = maskSessionId(copyObj.session_id);
        copyObj.group_id = maskIdentifier(copyObj.group_id);
        copyObj.owner_qq = maskIdentifier(copyObj.owner_qq);
        copyObj.participant_qqs = (copyObj.participant_qqs || []).map((q) => maskIdentifier(q));
      }
      const pre = createText("pre", JSON.stringify(copyObj, null, 2), "mem-code-block is-tall");
      body.replaceChildren(pre);
      return;
    }

    // Structured tab
    const wrap = document.createElement("div");
    wrap.className = "mem-detail-structured";

    const addSection = (title, contentNode) => {
      const sec = document.createElement("div");
      sec.className = "mem-detail-section";
      sec.appendChild(createText("h4", title));
      sec.appendChild(contentNode);
      wrap.appendChild(sec);
    };

    const kv = document.createElement("div");
    kv.className = "mem-detail-kv";
    [
      ["记忆 ID", rec.recap_id],
      ["房间号", rec.room_id || "—"],
      ["作用域", rec.scope === "group" ? "群聊公开复盘" : "私聊专属复盘"],
      ["会话标识", maskSessionId(rec.session_id)],
      ["结局", rec.outcome_text || "—"],
      ["累计战绩", rec.score_line || "—"],
      ["记录时间", `${formatDateTime(rec.created_at)}（${rec.when || ""}）`],
      ["自动过期", formatDateTime(rec.expires_at)],
      ["热窗口状态", rec.is_hot ? "生效中（自动挂载索引）" : "已出热窗口（需工具/指令检索）"],
    ].forEach(([k, v]) => {
      const row = document.createElement("div");
      row.className = "mem-kv-item";
      row.appendChild(createText("span", k, "mem-kv-k"));
      row.appendChild(createText("strong", String(v || "—"), "mem-kv-v"));
      kv.appendChild(row);
    });
    addSection("基础信息", kv);

    if ((rec.participants || []).length) {
      const pRow = document.createElement("div");
      pRow.className = "memory-chips-row";
      rec.participants.forEach((p) => {
        const kind = p.kind === "external" ? "external" : (p.kind === "local_guest" ? "local_guest" : "human");
        const suffix = kind === "external"
          ? `外部Bot${p.model ? `·${p.model}` : ""}`
          : (kind === "local_guest" ? `客座AI${p.model ? `·${p.model}` : ""}` : "真人");
        pRow.appendChild(createText("span", `${p.name} · ${suffix}`, `mem-participant-chip is-${kind}`));
      });
      addSection("同桌成员", pRow);
    }

    if ((rec.highlights || []).length) {
      const ul = document.createElement("ul");
      ul.className = "mem-detail-list";
      rec.highlights.forEach((h) => ul.appendChild(createText("li", h)));
      addSection("关键亮点", ul);
    }

    if ((rec.revealed_facts || []).length) {
      const ul = document.createElement("ul");
      ul.className = "mem-detail-list is-revealed";
      rec.revealed_facts.forEach((f) => ul.appendChild(createText("li", f)));
      addSection("终局已揭晓真相", ul);
    }

    if (rec.move_excerpt) {
      addSection("关键步序 / 棋谱摘录", createText("pre", rec.move_excerpt, "mem-code-block"));
    }

    if ((rec.chat_excerpt || []).length) {
      const list = document.createElement("div");
      list.className = "mem-chat-list";
      rec.chat_excerpt.forEach((c) => {
        const item = document.createElement("div");
        const role = c.role === "bot" ? "bot" : (c.role === "guest_bot" ? "guest" : "user");
        item.className = `mem-chat-item is-${role}`;
        item.appendChild(createText("span", c.speaker || "成员", "mem-chat-speaker"));
        item.appendChild(createText("span", c.text || "", "mem-chat-text"));
        list.appendChild(item);
      });
      addSection(`WebUI 房内精选对话（${rec.chat_excerpt.length} 句）`, list);
    } else {
      addSection("WebUI 房内精选对话", createText("p", "本局未收录房内对话摘录（无人发言、仅匿名访客发言或已关闭收录）。", "mem-detail-note"));
    }

    body.replaceChildren(wrap);
  }

  function openMemoryDetail(rec, tab = "structured") {
    if (!memoryDetailDialog || !rec) return;
    activeDetailRecap = rec;
    activeDetailTab = tab;
    const iconWrap = document.getElementById("memDetailIconWrap");
    if (iconWrap) {
      iconWrap.className = `dialog-icon ${rec.scope === "group" ? "icon-info" : "icon-gold"}`;
      setIconContent(iconWrap, gameIcon(rec.game_type));
    }
    const eyebrow = document.getElementById("memDetailEyebrow");
    if (eyebrow) eyebrow.textContent = `${rec.scope === "group" ? "群聊公开复盘" : "私聊专属复盘"} · 房 #${rec.room_id || "—"}`;
    const title = document.getElementById("memDetailTitle");
    if (title) title.textContent = `${rec.game_label || gameLabel(rec.game_type)} · ${rec.when || ""}`;
    const meta = document.getElementById("memDetailMeta");
    if (meta) meta.textContent = `${recapSessionLabel(rec)} · ${formatDateTime(rec.created_at)} · Prompt ${rec.prompt_chars || 0} 字符（约 ${estimateTokens(rec.prompt_chars)} token）`;
    renderMemoryDetailContent();
    memoryDetailDialog.showModal();
    icons();
  }

  function currentDetailCopyText() {
    const rec = activeDetailRecap;
    if (!rec) return "";
    if (activeDetailTab === "prompt") return rec.prompt_preview || "";
    if (activeDetailTab === "qq") return rec.qq_preview || "";
    if (activeDetailTab === "json") {
      const copyObj = { ...rec };
      delete copyObj.prompt_preview;
      delete copyObj.qq_preview;
      if (memMaskIds) {
        copyObj.session_id = maskSessionId(copyObj.session_id);
        copyObj.group_id = maskIdentifier(copyObj.group_id);
        copyObj.owner_qq = maskIdentifier(copyObj.owner_qq);
        copyObj.participant_qqs = (copyObj.participant_qqs || []).map((q) => maskIdentifier(q));
      }
      return JSON.stringify(copyObj, null, 2);
    }
    return rec.qq_preview || rec.prompt_preview || rec.summary_line || "";
  }

  async function deleteMemoryRecord(rec) {
    if (!rec?.recap_id) return;
    const ok = await confirmAction({
      title: "删除复盘记忆",
      message: `确认删除「${rec.game_label || gameLabel(rec.game_type)}（${rec.when || formatDateTime(rec.created_at)}）」的复盘记录？删除后无法恢复。`,
      label: "确认删除",
      danger: true,
    });
    if (!ok) return;
    try {
      const data = await endpoint("POST", "memories/action", {
        action: "delete",
        recap_id: rec.recap_id,
      });
      if (memoryDetailDialog?.open && activeDetailRecap?.recap_id === rec.recap_id) {
        memoryDetailDialog.close();
      }
      renderMemoriesSnapshot(data, { animate: false });
      showToast("已删除该条复盘记忆", "success");
    } catch (error) {
      showToast(error?.message || "删除复盘记忆失败", "error");
    }
  }

  async function clearSelectedMemorySession() {
    if (!memSessionFilterVal) return;
    const ok = await confirmAction({
      title: "清空该会话记忆",
      message: `确认清空会话 ${maskSessionId(memSessionFilterVal)} 下的全部对局复盘记忆？`,
      label: "清空此会话",
      danger: true,
    });
    if (!ok) return;
    try {
      const data = await endpoint("POST", "memories/action", {
        action: "clear_session",
        session_id: memSessionFilterVal,
      });
      memSessionFilterVal = "";
      renderMemoriesSnapshot(data, { animate: false });
      showToast(`已清空该会话的 ${data?.removed || 0} 条复盘记忆`, "success");
    } catch (error) {
      showToast(error?.message || "清空会话记忆失败", "error");
    }
  }

  async function clearAllMemories() {
    if (!memoryItems.length) return;
    const ok = await confirmAction({
      title: "清空全部复盘记忆",
      message: `确认清空全部 ${memoryItems.length} 条已保存的对局复盘记忆？此操作会立即写入 match_recaps.json 且不可撤销。`,
      label: "全部清空",
      danger: true,
    });
    if (!ok) return;
    try {
      const data = await endpoint("POST", "memories/action", { action: "clear_all" });
      renderMemoriesSnapshot(data, { animate: false });
      showToast(`已清空全部 ${data?.removed || 0} 条复盘记忆`, "success");
    } catch (error) {
      showToast(error?.message || "清空记忆失败", "error");
    }
  }

  async function pruneMemoriesNow() {
    const btn = document.getElementById("pruneMemoriesAction");
    if (btn) btn.disabled = true;
    try {
      const data = await endpoint("POST", "memories/action", { action: "prune" });
      renderMemoriesSnapshot(data, { animate: false });
      const removed = Number(data?.removed) || 0;
      showToast(removed > 0 ? `已清理 ${removed} 条过期或超限记忆` : "所有记忆均在保留期内，无需清理", "info");
    } catch (error) {
      showToast(error?.message || "清理失败", "error");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function exportMemoriesJson() {
    const list = filteredMemoryItems();
    if (!list.length) {
      showToast("当前筛选结果为空，无可导出内容", "info");
      return;
    }
    const sanitized = list.map((rec) => {
      const item = { ...rec };
      delete item.prompt_preview;
      delete item.qq_preview;
      if (memMaskIds) {
        item.session_id = maskSessionId(item.session_id);
        item.group_id = maskIdentifier(item.group_id);
        item.owner_qq = maskIdentifier(item.owner_qq);
        item.participant_qqs = (item.participant_qqs || []).map((q) => maskIdentifier(q));
      }
      return item;
    });
    const payload = {
      exported_at: new Date().toISOString(),
      ids_masked: memMaskIds,
      count: sanitized.length,
      config: memorySnapshot?.config || {},
      recaps: sanitized,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const stamp = new Date().toISOString().replace(/[-:T]/g, "").slice(0, 14);
    link.href = url;
    link.download = `starlight_match_recaps_${stamp}.json`;
    link.className = "sr-only";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast(
      memMaskIds
        ? `已导出 ${sanitized.length} 条记忆（ID 已脱敏，如需原始 ID 请先点切换）`
        : `已导出 ${sanitized.length} 条完整复盘记忆`,
      "success",
    );
  }

  async function saveMemoryConfig() {
    const btn = document.getElementById("saveMemoryConfigBtn");
    const numericIds = ["memCfgHotMinutes", "memCfgRetentionDays", "memCfgMaxPerSession", "memCfgChatMaxTurns"];
    for (const id of numericIds) {
      const el = document.getElementById(id);
      if (el && !el.reportValidity()) {
        showToast("请修正超出范围的记忆参数", "error");
        return;
      }
    }
    if (btn) btn.disabled = true;
    try {
      const data = await endpoint("POST", "memories/config", readMemoryConfigForm());
      renderMemoriesSnapshot(data, { animate: false });
      showToast("记忆策略已保存并即时热生效", "success");
    } catch (error) {
      showToast(error?.message || "保存记忆策略失败", "error");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function runMemorySimulation() {
    const simSelect = document.getElementById("memSimSession");
    const msgInput = document.getElementById("memSimMessage");
    const btn = document.getElementById("runMemSimBtn");
    const selectedOpt = simSelect?.selectedOptions?.[0];
    const sessionId = simSelect?.value || "";
    if (!sessionId) {
      showToast("请先选择一个已有记忆的会话", "info");
      return;
    }
    if (btn) btn.disabled = true;
    try {
      const data = await endpoint("POST", "memories/action", {
        action: "test_query",
        session_id: sessionId,
        scope: selectedOpt?.dataset?.scope || "private",
        sender_qq: selectedOpt?.dataset?.qq || "",
        message: msgInput?.value || "",
      });
      const sim = data?.simulation || {};
      const box = document.getElementById("memSimResult");
      const badge = document.getElementById("memSimModeBadge");
      const meta = document.getElementById("memSimMeta");
      const reason = document.getElementById("memSimReason");
      const hitsEl = document.getElementById("memSimToolHits");
      const pre = document.getElementById("memSimPrompt");
      if (box) box.hidden = false;
      const modeMap = {
        expanded: ["单轮展开完整复盘", "is-hot"],
        index: ["仅挂载 1 行精简索引", "is-group"],
        none: ["热窗口外 · 0 Token 不注入", "is-muted"],
        blocked: ["策略已关闭 · 未注入", "is-warn"],
      };
      const [label, cls] = modeMap[sim.injection_mode] || ["已完成", "is-muted"];
      if (badge) {
        badge.textContent = label;
        badge.className = `mem-badge ${cls}`;
      }
      if (meta) {
        meta.textContent = `热窗口 ${sim.hot_count || 0} 条 · 注入 ${sim.prompt_chars || 0} 字（约 ${estimateTokens(sim.prompt_chars)} tok）· 工具命中 ${(sim.tool_hits || []).length} 条`;
      }
      if (reason) reason.textContent = sim.reason || "";
      if (hitsEl) {
        const hits = Array.isArray(sim.tool_hits) ? sim.tool_hits : [];
        if (hits.length) {
          const nodes = [createText("span", "跨天工具 game_companion_recall_match 命中：", "mem-sim-hits-label")];
          hits.forEach((h) => {
            nodes.push(createText("span", `${h.game_label}（${h.when}）`, "mem-mini-chip is-active"));
          });
          hitsEl.replaceChildren(...nodes);
        } else {
          hitsEl.replaceChildren(createText("span", "跨天工具未命中匹配项（可换游戏名或留空检索最近局）。", "mem-sim-hits-label"));
        }
      }
      if (pre) {
        if (sim.prompt_block) {
          pre.textContent = sim.prompt_block;
          pre.hidden = false;
        } else {
          pre.textContent = "";
          pre.hidden = true;
        }
      }
    } catch (error) {
      showToast(error?.message || "模拟测试失败", "error");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  // =========================================================================
  // CHAT-NATIVE GAMES TAB (SURPRISE BOX & EXTENSIBLE CATALOG)
  // =========================================================================
  let chatGamesSnapshot = null;
  let editingPoolId = "";
  let jsonDialogMode = "export";
  let sealRowCounter = 0;

  function makeChip(text, extraClass) {
    const span = document.createElement("span");
    span.className = extraClass ? `service-meta-pill ${extraClass}` : "service-meta-pill";
    span.textContent = text;
    return span;
  }

  function renderChatGamesSnapshot(data) {
    chatGamesSnapshot = data || {};
    const games = Array.isArray(chatGamesSnapshot.games) ? chatGamesSnapshot.games : [];
    const box = chatGamesSnapshot.surprise_box || {};
    const cfg = box.config || {};
    const stats = box.stats || {};
    const pools = Array.isArray(box.pools) ? box.pools : [];
    const batches = Array.isArray(box.active_batches) ? box.active_batches : [];
    const convs = Array.isArray(chatGamesSnapshot.conversations) ? chatGamesSnapshot.conversations : [];

    const enabledGames = games.filter((g) => g.enabled).length;
    const tabCg = document.getElementById("tabChatGamesCount");
    if (tabCg) tabCg.textContent = `${enabledGames}/${games.length}`;
    const pill = document.getElementById("cgSummaryPill");
    if (pill) pill.textContent = `${games.length} 个已注册玩法 · ${stats.enabled_pools || 0} 个可用盒池`;

    const setText = (id, value) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(value);
    };
    setText("cgRegisteredCount", games.length);
    setText("cgEnabledGamesSub", `${enabledGames} 个启用`);
    setText("cgOpenedCount", stats.total_opened || 0);
    setText("cgSecretSub", `隐藏彩蛋 ${stats.secret_opened || 0} · 摆盒 ${stats.total_prepared || 0}`);
    setText("cgBotPickedCount", stats.bot_picked || 0);
    setText("cgUserSealedSub", `用户私密封箱 ${stats.user_sealed || 0} · 活跃暗箱 ${stats.active_batches || 0}`);
    setText("cgPoolCount", stats.total_pools || pools.length);
    setText("cgPoolSplitSub", `内置 ${stats.builtin_pools || 0} · 自定义 ${stats.custom_pools || 0}`);

    const setChecked = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.checked = Boolean(val);
    };
    setChecked("cgEnabled", cfg.enabled !== false);
    setChecked("cgAllowGroup", cfg.allow_group !== false);
    setChecked("cgAllowPrivate", cfg.allow_private !== false);
    setChecked("cgAllowPeek", cfg.allow_peek !== false);
    const countEl = document.getElementById("cgDefaultCount");
    if (countEl && Number.isFinite(Number(cfg.default_box_count))) {
      countEl.value = String(cfg.default_box_count);
    }
    const secretEl = document.getElementById("cgSecretRate");
    if (secretEl && Number.isFinite(Number(cfg.secret_rate))) {
      secretEl.value = String(cfg.secret_rate);
    }

    // 1. Extensible catalog grid
    const catalogGrid = document.getElementById("cgCatalogGrid");
    if (catalogGrid) {
      const nodes = games.map((g) => {
        const card = document.createElement("article");
        card.className = "cg-game-card";
        const top = document.createElement("div");
        top.className = "cg-game-card-top";
        const titleWrap = document.createElement("div");
        titleWrap.className = "cg-game-title-wrap";
        const iconWrap = document.createElement("span");
        iconWrap.className = "engine-icon icon-jade";
        iconWrap.setAttribute("aria-hidden", "true");
        const ic = document.createElement("i");
        ic.setAttribute("data-lucide", g.icon || "gift");
        iconWrap.appendChild(ic);
        const copy = document.createElement("div");
        const strong = document.createElement("strong");
        strong.textContent = g.name || g.game_id;
        const tag = document.createElement("span");
        tag.className = "cg-game-tagline";
        tag.textContent = g.tagline || "";
        copy.append(strong, tag);
        titleWrap.append(iconWrap, copy);

        const badge = document.createElement("span");
        badge.className = g.enabled ? "service-badge running" : "service-badge stopped";
        badge.textContent = g.enabled ? "已启用" : "已关闭";
        top.append(titleWrap, badge);

        const desc = document.createElement("p");
        desc.className = "cg-game-desc";
        desc.textContent = g.description || "";

        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (g.supports_two_way) chips.appendChild(makeChip("双向盲选"));
        if (g.tool_name) chips.appendChild(makeChip(`工具 · ${g.tool_name}`));
        (Array.isArray(g.commands) ? g.commands : []).forEach((cmd) => {
          chips.appendChild(makeChip(cmd));
        });

        card.append(top, desc, chips);
        return card;
      });
      catalogGrid.replaceChildren(...nodes);
    }

    // 2. Conversation selector for private sealing
    const convSelect = document.getElementById("cgSealConvSelect");
    if (convSelect) {
      const prevVal = convSelect.value;
      const opts = [];
      convs.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c.conversation_key || "";
        opt.textContent = c.label || c.session_id || c.conversation_key;
        opts.push(opt);
      });
      const manualOpt = document.createElement("option");
      manualOpt.value = "__manual__";
      manualOpt.textContent = "手动输入目标会话 ID / 群号…";
      opts.push(manualOpt);
      convSelect.replaceChildren(...opts);
      if (prevVal && [...convSelect.options].some((o) => o.value === prevVal)) {
        convSelect.value = prevVal;
      } else {
        convSelect.value = convs.length > 0 ? convSelect.options[0].value : "__manual__";
      }
      const manualWrap = document.getElementById("cgSealManualFields");
      if (manualWrap) manualWrap.hidden = convSelect.value !== "__manual__";
    }

    // Ensure initial 3 seal rows exist
    const sealRowsEl = document.getElementById("cgSealRows");
    if (sealRowsEl && sealRowsEl.children.length === 0) {
      addSealRow("星轨蓝方盒", "");
      addSealRow("丝绒红礼盒", "");
      addSealRow("神秘小铁罐", "");
    }

    // 3. Active sealed batches list
    const batchesList = document.getElementById("cgActiveBatchesList");
    if (batchesList) {
      if (!batches.length) {
        const empty = document.createElement("p");
        empty.className = "cg-empty-note";
        empty.textContent = "暂无活跃暗箱。在左侧封箱，或在聊天中发送 /盲盒 即可创建。";
        batchesList.replaceChildren(empty);
      } else {
        const nodes = batches.map((b) => {
          const item = document.createElement("div");
          item.className = "cg-batch-item";
          const head = document.createElement("div");
          head.className = "cg-batch-head";
          const title = document.createElement("span");
          title.className = "cg-batch-title";
          title.textContent = `${b.theme_label || "盲盒"} · 剩 ${b.unopened_count}/${b.count} 未拆`;
          const clearBtn = document.createElement("button");
          clearBtn.type = "button";
          clearBtn.className = "secondary-button compact danger-ghost";
          clearBtn.textContent = "清空";
          clearBtn.addEventListener("click", () => {
            runChatGameAction("clear_batch", { conversation_key: b.conversation_key });
          });
          head.append(title, clearBtn);

          const meta = document.createElement("div");
          meta.className = "cg-batch-meta";
          const dirLabel = b.recipient === "bot"
            ? (b.from_user ? "用户私密封箱 → Bot 盲选" : "主题池 → Bot 盲选")
            : "Bot 摆盒 → 用户挑选";
          meta.textContent = `${dirLabel} · ${b.conversation_label || b.conversation_key}`;

          const chips = document.createElement("div");
          chips.className = "cg-chip-row";
          (Array.isArray(b.wrappers) ? b.wrappers : []).forEach((w) => {
            chips.appendChild(makeChip(`${w.index}号 ${w.wrapper}${w.opened ? "（已拆）" : ""}`));
          });
          item.append(head, meta, chips);
          return item;
        });
        batchesList.replaceChildren(...nodes);
      }
    }

    // 4. Pools grid
    const poolsGrid = document.getElementById("cgPoolsGrid");
    if (poolsGrid) {
      const nodes = pools.map((p) => {
        const card = document.createElement("article");
        card.className = p.enabled ? "cg-pool-card" : "cg-pool-card is-disabled";

        const head = document.createElement("div");
        head.className = "cg-pool-head";
        const left = document.createElement("div");
        const name = document.createElement("div");
        name.className = "cg-pool-name";
        name.textContent = p.name || p.pool_id;
        const pid = document.createElement("div");
        pid.className = "cg-pool-id";
        pid.textContent = p.pool_id;
        left.append(name, pid);

        const tag = document.createElement("span");
        tag.className = p.builtin ? "service-meta-pill" : "game-model-tag";
        tag.textContent = p.builtin
          ? "内置主题"
          : (p.mode === "slots" ? "自定义 · 多槽位" : "自定义 · 清单");
        head.append(left, tag);

        const desc = document.createElement("p");
        desc.className = "cg-pool-desc";
        desc.textContent = p.description || "";

        const metaChips = document.createElement("div");
        metaChips.className = "cg-chip-row";
        if (p.mode === "slots") {
          const slotCount = Array.isArray(p.slots) ? p.slots.length : 0;
          metaChips.appendChild(makeChip(`${slotCount} 个槽位`));
        } else {
          const entryCount = Array.isArray(p.entries) ? p.entries.length : 0;
          metaChips.appendChild(makeChip(`${entryCount} 条内容`));
        }
        const secretCount = Array.isArray(p.secrets) ? p.secrets.length : 0;
        if (secretCount > 0) metaChips.appendChild(makeChip(`${secretCount} 条彩蛋`));
        if (!p.enabled) metaChips.appendChild(makeChip("已停用"));

        const actions = document.createElement("div");
        actions.className = "cg-pool-actions";
        if (p.builtin) {
          const toggleBtn = document.createElement("button");
          toggleBtn.type = "button";
          toggleBtn.className = "secondary-button compact";
          toggleBtn.textContent = p.enabled ? "停用" : "启用";
          toggleBtn.addEventListener("click", () => {
            runChatGameAction("toggle_builtin_pool", {
              pool_id: p.pool_id,
              enabled: !p.enabled,
            });
          });
          actions.appendChild(toggleBtn);
        } else {
          const editBtn = document.createElement("button");
          editBtn.type = "button";
          editBtn.className = "secondary-button compact";
          editBtn.textContent = "编辑";
          editBtn.addEventListener("click", () => openBoxPoolDialog(p));

          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "secondary-button compact danger-ghost";
          delBtn.textContent = "删除";
          delBtn.addEventListener("click", () => {
            runChatGameAction("delete_pool", { pool_id: p.pool_id });
          });
          actions.append(editBtn, delBtn);
        }

        card.append(head, desc, metaChips, actions);
        return card;
      });
      poolsGrid.replaceChildren(...nodes);
    }

    if (window.lucide?.createIcons) window.lucide.createIcons();
  }

  function refreshSealRowIndices() {
    const container = document.getElementById("cgSealRows");
    if (!container) return;
    const rows = [...container.querySelectorAll(".cg-seal-row")];
    rows.forEach((row, i) => {
      const idxEl = row.querySelector(".cg-seal-index");
      if (idxEl) idxEl.textContent = `${i + 1}号`;
      const rmBtn = row.querySelector(".cg-seal-remove");
      if (rmBtn) rmBtn.disabled = rows.length <= 2;
    });
    const addBtn = document.getElementById("cgAddSealRowBtn");
    if (addBtn) addBtn.disabled = rows.length >= 6;
  }

  function addSealRow(wrapperVal = "", contentVal = "", secretVal = "") {
    const container = document.getElementById("cgSealRows");
    if (!container || container.children.length >= 6) return;
    sealRowCounter += 1;
    const row = document.createElement("div");
    row.className = "cg-seal-row";
    row.dataset.rowId = String(sealRowCounter);

    const idx = document.createElement("span");
    idx.className = "cg-seal-index";
    idx.textContent = `${container.children.length + 1}号`;

    const wrapInput = document.createElement("input");
    wrapInput.type = "text";
    wrapInput.className = "cg-seal-wrapper";
    wrapInput.maxLength = 40;
    wrapInput.placeholder = "外包装（留空自动配）";
    wrapInput.value = wrapperVal;

    const contentInput = document.createElement("input");
    contentInput.type = "text";
    contentInput.className = "cg-seal-content";
    contentInput.maxLength = 240;
    contentInput.placeholder = "盒内真实内容（Bot 选前看不到）";
    contentInput.value = contentVal;

    const secretInput = document.createElement("input");
    secretInput.type = "text";
    secretInput.className = "cg-seal-secret";
    secretInput.maxLength = 160;
    secretInput.placeholder = "隐藏小纸条（可选）";
    secretInput.value = secretVal;

    const rmBtn = document.createElement("button");
    rmBtn.type = "button";
    rmBtn.className = "icon-button cg-seal-remove";
    rmBtn.title = "移除此盒";
    rmBtn.setAttribute("aria-label", "移除此盒");
    const rmIcon = document.createElement("i");
    rmIcon.setAttribute("data-lucide", "x");
    rmBtn.appendChild(rmIcon);
    rmBtn.addEventListener("click", () => {
      if (container.children.length <= 2) return;
      row.remove();
      refreshSealRowIndices();
    });

    row.append(idx, wrapInput, contentInput, secretInput, rmBtn);
    container.appendChild(row);
    refreshSealRowIndices();
    if (window.lucide?.createIcons) window.lucide.createIcons();
  }

  async function loadChatGames({ animate = false } = {}) {
    try {
      await bridge();
      const data = await endpoint("GET", "chat-games");
      renderChatGamesSnapshot(data);
      if (animate) {
        const panel = document.getElementById("chatGamesPanel");
        if (panel) animatePanelEnter(panel);
      }
    } catch (error) {
      showToast(error?.message || "加载对话互动配置失败", "error");
    }
  }

  async function saveChatGamesConfig() {
    const btn = document.getElementById("cgSaveConfigBtn");
    if (btn) btn.disabled = true;
    try {
      const payload = {
        enabled: Boolean(document.getElementById("cgEnabled")?.checked),
        allow_group: Boolean(document.getElementById("cgAllowGroup")?.checked),
        allow_private: Boolean(document.getElementById("cgAllowPrivate")?.checked),
        allow_peek: Boolean(document.getElementById("cgAllowPeek")?.checked),
        default_box_count: Number(document.getElementById("cgDefaultCount")?.value || 3),
        secret_rate: Number(document.getElementById("cgSecretRate")?.value || 18),
      };
      const data = await endpoint("POST", "chat-games/config", payload);
      renderChatGamesSnapshot(data);
      showToast("对话互动配置已保存并热生效", "success");
    } catch (error) {
      showToast(error?.message || "保存配置失败", "error");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function runChatGameAction(action, payload = {}, { toastSuccess = true } = {}) {
    try {
      const body = { game_id: "surprise_box", action, ...payload };
      const data = await endpoint("POST", "chat-games/action", body);
      if (action === "export_pools") return data;
      renderChatGamesSnapshot(data);
      if (toastSuccess) showToast("操作已生效", "success");
      return data;
    } catch (error) {
      showToast(error?.message || "操作失败", "error");
      return null;
    }
  }

  async function submitSealCustomBoxes() {
    const btn = document.getElementById("cgSubmitSealBtn");
    const convSelect = document.getElementById("cgSealConvSelect");
    const convs = Array.isArray(chatGamesSnapshot?.conversations) ? chatGamesSnapshot.conversations : [];
    let target = {};
    if (convSelect && convSelect.value !== "__manual__") {
      const found = convs.find((c) => c.conversation_key === convSelect.value);
      if (found) {
        target = {
          session_id: found.session_id || "",
          platform: found.platform || "",
          group_id: found.group_id || "",
          scope: found.scope || "",
        };
      }
    } else {
      target = {
        scope: document.getElementById("cgSealScope")?.value || "private",
        session_id: document.getElementById("cgSealSessionId")?.value?.trim() || "",
        platform: document.getElementById("cgSealPlatform")?.value?.trim() || "",
        group_id: document.getElementById("cgSealGroupId")?.value?.trim() || "",
      };
    }

    const rows = [...document.querySelectorAll("#cgSealRows .cg-seal-row")];
    const items = rows.map((row) => ({
      wrapper: row.querySelector(".cg-seal-wrapper")?.value?.trim() || "",
      content: row.querySelector(".cg-seal-content")?.value?.trim() || "",
      secret_note: row.querySelector(".cg-seal-secret")?.value?.trim() || "",
    })).filter((item) => item.content);

    if (items.length < 2) {
      showToast("请至少填写 2 个盲盒的盒内内容", "error");
      return;
    }

    if (btn) btn.disabled = true;
    try {
      const res = await runChatGameAction(
        "seal_custom",
        {
          ...target,
          sender_name: document.getElementById("cgSealSenderName")?.value?.trim() || "",
          title: document.getElementById("cgSealTitle")?.value?.trim() || "私密定制盲盒",
          recipient: document.getElementById("cgSealRecipient")?.value || "bot",
          items,
        },
        { toastSuccess: false },
      );
      if (res) {
        showToast("已私密封箱！回到聊天直接让 Bot 选一个吧", "success");
        document.querySelectorAll("#cgSealRows .cg-seal-content, #cgSealRows .cg-seal-secret").forEach((input) => {
          input.value = "";
        });
      }
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function syncPoolModeFields() {
    const mode = document.getElementById("poolModeSelect")?.value || "simple";
    const simpleWrap = document.getElementById("poolSimpleWrap");
    const slotsWrap = document.getElementById("poolSlotsWrap");
    if (simpleWrap) simpleWrap.hidden = mode !== "simple";
    if (slotsWrap) slotsWrap.hidden = mode !== "slots";
  }

  function openBoxPoolDialog(pool = null) {
    const dlg = document.getElementById("boxPoolDialog");
    if (!dlg) return;
    editingPoolId = pool ? String(pool.pool_id || "") : "";
    const titleEl = document.getElementById("boxPoolDialogTitle");
    if (titleEl) titleEl.textContent = pool ? `编辑自定义盒池 · ${pool.name}` : "新建自定义盒池";

    const idEl = document.getElementById("poolIdInput");
    if (idEl) {
      idEl.value = pool ? pool.pool_id : "";
      idEl.readOnly = Boolean(pool);
    }
    const setVal = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.value = v || "";
    };
    setVal("poolNameInput", pool?.name || "");
    setVal("poolAliasesInput", Array.isArray(pool?.aliases) ? pool.aliases.join(", ") : "");
    setVal("poolDescInput", pool?.description || "");
    const modeSel = document.getElementById("poolModeSelect");
    if (modeSel) modeSel.value = pool?.mode === "slots" ? "slots" : "simple";

    const entryLines = (Array.isArray(pool?.entries) ? pool.entries : []).map((e) => {
      const prefix = e.rarity === "secret" ? "[隐藏] " : (e.rarity === "rare" ? "[稀有] " : "");
      const detail = e.detail ? ` | ${e.detail}` : "";
      const sec = e.secret_note ? ` // ${e.secret_note}` : "";
      return `${prefix}${e.title || ""}${detail}${sec}`;
    }).join("\n");
    setVal("poolEntriesInput", entryLines);

    const slotLines = (Array.isArray(pool?.slots) ? pool.slots : []).map((s) => (
      `${s.label || ""}: ${(Array.isArray(s.options) ? s.options : []).join(" | ")}`
    )).join("\n");
    setVal("poolSlotsInput", slotLines);

    setVal("poolSecretsInput", Array.isArray(pool?.secrets) ? pool.secrets.join("\n") : "");
    setVal("poolFollowupsInput", Array.isArray(pool?.followups) ? pool.followups.join("\n") : "");
    setVal("poolVisualInput", pool?.visual_hint_template || "");
    const enEl = document.getElementById("poolEnabledInput");
    if (enEl) enEl.checked = pool ? pool.enabled !== false : true;
    syncPoolModeFields();
    dlg.showModal();
  }

  async function saveBoxPoolFromDialog() {
    const poolId = document.getElementById("poolIdInput")?.value?.trim().toLowerCase() || "";
    const name = document.getElementById("poolNameInput")?.value?.trim() || "";
    const aliases = (document.getElementById("poolAliasesInput")?.value || "")
      .split(/[,，、\s]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    const description = document.getElementById("poolDescInput")?.value?.trim() || "";
    const mode = document.getElementById("poolModeSelect")?.value || "simple";
    const secrets = (document.getElementById("poolSecretsInput")?.value || "")
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    const followups = (document.getElementById("poolFollowupsInput")?.value || "")
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    const visual_hint_template = document.getElementById("poolVisualInput")?.value?.trim() || "";
    const enabled = Boolean(document.getElementById("poolEnabledInput")?.checked);

    const pool = {
      pool_id: poolId,
      name,
      aliases,
      description,
      mode,
      secrets,
      followups,
      visual_hint_template,
      enabled,
    };

    if (mode === "simple") {
      const lines = (document.getElementById("poolEntriesInput")?.value || "")
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean);
      pool.entries = lines.map((line) => {
        let rarity = "common";
        let rest = line;
        if (rest.startsWith("[隐藏]") || rest.startsWith("【隐藏】")) {
          rarity = "secret";
          rest = rest.slice(4).trim();
        } else if (rest.startsWith("[稀有]") || rest.startsWith("【稀有】")) {
          rarity = "rare";
          rest = rest.slice(4).trim();
        }
        const [bodyPart, secretPart = ""] = rest.split("//");
        const [titlePart, detailPart = ""] = bodyPart.split(/[|｜]/);
        return {
          title: titlePart.trim(),
          detail: detailPart.trim(),
          secret_note: secretPart.trim(),
          rarity,
        };
      }).filter((e) => e.title);
    } else {
      const lines = (document.getElementById("poolSlotsInput")?.value || "")
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean);
      pool.slots = lines.map((line) => {
        const sepIdx = line.search(/[:：]/);
        if (sepIdx <= 0) return null;
        const label = line.slice(0, sepIdx).trim();
        const options = line.slice(sepIdx + 1).split(/[|｜]/).map((o) => o.trim()).filter(Boolean);
        return label && options.length ? { label, options } : null;
      }).filter(Boolean);
    }

    const res = await runChatGameAction("save_pool", { pool }, { toastSuccess: false });
    if (res) {
      showToast(`自定义盒池「${name}」已保存`, "success");
      document.getElementById("boxPoolDialog")?.close();
    }
  }

  async function openBoxJsonDialog(mode) {
    const dlg = document.getElementById("boxJsonDialog");
    if (!dlg) return;
    jsonDialogMode = mode;
    const titleEl = document.getElementById("boxJsonDialogTitle");
    const hintEl = document.getElementById("boxJsonDialogHint");
    const area = document.getElementById("boxJsonTextarea");
    const ovRow = document.getElementById("boxJsonOverwriteRow");
    const actLabel = document.getElementById("boxJsonActionLabel");

    if (mode === "export") {
      const res = await runChatGameAction("export_pools", {}, { toastSuccess: false });
      if (!res) return;
      if (titleEl) titleEl.textContent = "导出自定义盒池 JSON";
      if (hintEl) hintEl.textContent = "复制下方 JSON 即可备份或分享给其他星光游戏伴侣实例。";
      if (area) {
        area.readOnly = true;
        area.value = JSON.stringify(res.export || { pools: [] }, null, 2);
      }
      if (ovRow) ovRow.hidden = true;
      if (actLabel) actLabel.textContent = "复制 JSON";
    } else {
      if (titleEl) titleEl.textContent = "导入自定义盒池 JSON";
      if (hintEl) hintEl.textContent = "粘贴之前导出的 JSON（支持单个盒池对象或 pools 数组）。";
      if (area) {
        area.readOnly = false;
        area.value = "";
      }
      if (ovRow) ovRow.hidden = false;
      if (actLabel) actLabel.textContent = "立即导入";
    }
    dlg.showModal();
  }

  async function handleBoxJsonDialogSubmit() {
    const area = document.getElementById("boxJsonTextarea");
    const dlg = document.getElementById("boxJsonDialog");
    if (jsonDialogMode === "export") {
      const text = area?.value || "";
      try {
        await navigator.clipboard.writeText(text);
        showToast("自定义盒池 JSON 已复制到剪贴板", "success");
      } catch {
        showToast("请手动全选文本框内容复制", "info");
      }
      return;
    }
    let parsed;
    try {
      parsed = JSON.parse(area?.value || "");
    } catch {
      showToast("JSON 格式无效，请检查括号与引号", "error");
      return;
    }
    const overwrite = Boolean(document.getElementById("boxJsonOverwrite")?.checked);
    const res = await runChatGameAction("import_pools", { data: parsed, overwrite }, { toastSuccess: false });
    if (res) {
      showToast("自定义盒池导入完成", "success");
      dlg?.close();
    }
  }

  function showPanel(panel) {
    const valid =
      panel === "models" || panel === "settings" || panel === "memories" || panel === "chat_games"
        ? panel
        : "rooms";
    const roomsPanel = document.getElementById("roomsPanel");
    const modelsPanel = document.getElementById("modelsPanel");
    const settingsPanel = document.getElementById("settingsPanel");
    const memoriesPanel = document.getElementById("memoriesPanel");
    const chatGamesPanel = document.getElementById("chatGamesPanel");
    const changed = activePanel !== valid;
    activePanel = valid;

    if (roomsPanel) roomsPanel.hidden = valid !== "rooms";
    if (modelsPanel) modelsPanel.hidden = valid !== "models";
    if (settingsPanel) settingsPanel.hidden = valid !== "settings";
    if (memoriesPanel) memoriesPanel.hidden = valid !== "memories";
    if (chatGamesPanel) chatGamesPanel.hidden = valid !== "chat_games";

    document.querySelectorAll(".manager-tab").forEach((tab) => {
      const isActive = tab.dataset.panel === valid;
      tab.classList.toggle("active", isActive);
      tab.setAttribute("aria-selected", String(isActive));
    });

    if (changed) {
      const targetPanel = valid === "models"
        ? modelsPanel
        : (valid === "settings"
          ? settingsPanel
          : (valid === "memories"
            ? memoriesPanel
            : (valid === "chat_games" ? chatGamesPanel : roomsPanel)));
      if (targetPanel) animatePanelEnter(targetPanel);
    }

    if (valid === "models" || valid === "settings") {
      loadSettings({ animate: true, target: valid });
    } else if (valid === "memories") {
      loadMemories({ animate: true });
    } else if (valid === "chat_games") {
      loadChatGames({ animate: true });
    }
  }

  function setActiveFilter(filter) {
    activeFilter = filter;
    document.querySelectorAll(".filter-pill[data-filter]").forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.filter === filter);
    });
    renderRooms(true, { animate: true });
  }

  // Event bindings
  document.getElementById("refreshAction").addEventListener("click", () => {
    loadRooms({ force: true, manual: true });
    if (activePanel === "memories") loadMemories({ animate: false });
    if (activePanel === "chat_games") loadChatGames({ animate: false });
  });
  document.getElementById("cgReloadBtn")?.addEventListener("click", () => loadChatGames({ animate: false }));
  document.getElementById("cgSaveConfigBtn")?.addEventListener("click", saveChatGamesConfig);
  document.getElementById("cgAddSealRowBtn")?.addEventListener("click", () => addSealRow());
  document.getElementById("cgSubmitSealBtn")?.addEventListener("click", submitSealCustomBoxes);
  document.getElementById("cgSealConvSelect")?.addEventListener("change", (ev) => {
    const manualWrap = document.getElementById("cgSealManualFields");
    if (manualWrap) manualWrap.hidden = ev.target.value !== "__manual__";
  });
  document.getElementById("cgNewPoolBtn")?.addEventListener("click", () => openBoxPoolDialog(null));
  document.getElementById("poolModeSelect")?.addEventListener("change", syncPoolModeFields);
  document.getElementById("saveBoxPoolBtn")?.addEventListener("click", saveBoxPoolFromDialog);
  document.getElementById("cgExportPoolsBtn")?.addEventListener("click", () => openBoxJsonDialog("export"));
  document.getElementById("cgImportPoolsBtn")?.addEventListener("click", () => openBoxJsonDialog("import"));
  document.getElementById("boxJsonActionBtn")?.addEventListener("click", handleBoxJsonDialogSubmit);
  latencyPill?.addEventListener("click", () => loadRooms({ force: true, manual: true, probeToast: true }));
  document.getElementById("perfToggle").addEventListener("click", togglePerfMode);
  document.getElementById("themeToggle").addEventListener("click", toggleTheme);
  document.getElementById("tunnelAction").addEventListener("click", toggleTunnel);
  document.getElementById("engineAction").addEventListener("click", installEngine);
  document.getElementById("cloudflaredAction").addEventListener("click", installCloudflared);
  document.getElementById("saveSettingsAction").addEventListener("click", saveSettings);
  document.getElementById("reloadSettingsAction").addEventListener("click", () => loadSettings({ animate: false, target: "settings" }));
  document.getElementById("saveModelsAction")?.addEventListener("click", saveModels);
  document.getElementById("reloadModelsAction")?.addEventListener("click", () => loadSettings({ animate: false, target: "models" }));
  document.getElementById("resetAllGameModelsBtn")?.addEventListener("click", resetAllGameModels);
  document.getElementById("jumpToModelsAction")?.addEventListener("click", () => showPanel("models"));

  document.getElementById("toggleServices").addEventListener("click", () => {
    const next = !servicesDock.classList.contains("is-collapsed");
    safeStorageSet(SERVICES_COLLAPSED_KEY, next ? "1" : "0");
    applyServicesCollapsed(next);
  });

  document.getElementById("copyTunnelUrl").addEventListener("click", () => {
    const text = document.getElementById("tunnelUrl").textContent.trim();
    if (text) copyText(text, "公网访问地址已复制");
  });

  document.querySelectorAll(".manager-tab").forEach((tab) => {
    tab.addEventListener("click", () => showPanel(tab.dataset.panel));
  });

  document.querySelectorAll(".filter-pill[data-filter]").forEach((pill) => {
    pill.addEventListener("click", () => setActiveFilter(pill.dataset.filter));
  });

  document.querySelectorAll(".settings-filter-pill[data-settings-filter]").forEach((pill) => {
    pill.addEventListener("click", () => setActiveSettingsFilter(pill.dataset.settingsFilter));
  });

  document.querySelectorAll(".models-filter-pill[data-models-filter]").forEach((pill) => {
    pill.addEventListener("click", () => setActiveModelsFilter(pill.dataset.modelsFilter));
  });

  if (modelsSearchInput) {
    modelsSearchInput.addEventListener("input", () => {
      modelsSearchQuery = modelsSearchInput.value;
      if (clearModelsSearchBtn) clearModelsSearchBtn.hidden = !modelsSearchQuery;
      applyModelsVisibility({ animate: true });
    });
  }

  if (clearModelsSearchBtn) {
    clearModelsSearchBtn.addEventListener("click", () => {
      modelsSearchInput.value = "";
      modelsSearchQuery = "";
      clearModelsSearchBtn.hidden = true;
      modelsSearchInput.focus();
      applyModelsVisibility({ animate: true });
    });
  }

  document.getElementById("resetModelsFilters")?.addEventListener("click", () => {
    if (modelsSearchInput) modelsSearchInput.value = "";
    modelsSearchQuery = "";
    if (clearModelsSearchBtn) clearModelsSearchBtn.hidden = true;
    setActiveModelsFilter("all");
  });

  if (settingsSearchInput) {
    settingsSearchInput.addEventListener("input", () => {
      settingsSearchQuery = settingsSearchInput.value;
      if (clearSettingsSearchBtn) clearSettingsSearchBtn.hidden = !settingsSearchQuery;
      applySettingsVisibility({ animate: true });
    });
  }

  if (clearSettingsSearchBtn) {
    clearSettingsSearchBtn.addEventListener("click", () => {
      settingsSearchInput.value = "";
      settingsSearchQuery = "";
      clearSettingsSearchBtn.hidden = true;
      settingsSearchInput.focus();
      applySettingsVisibility({ animate: true });
    });
  }

  document.getElementById("resetSettingsFilters")?.addEventListener("click", () => {
    if (settingsSearchInput) settingsSearchInput.value = "";
    settingsSearchQuery = "";
    if (clearSettingsSearchBtn) clearSettingsSearchBtn.hidden = true;
    setActiveSettingsFilter("all");
  });

  roomSearchInput.addEventListener("input", () => {
    searchQuery = roomSearchInput.value;
    clearRoomSearchBtn.hidden = !searchQuery;
    renderRooms(true, { animate: true });
  });

  clearRoomSearchBtn.addEventListener("click", () => {
    roomSearchInput.value = "";
    searchQuery = "";
    clearRoomSearchBtn.hidden = true;
    roomSearchInput.focus();
    renderRooms(true, { animate: true });
  });

  document.getElementById("resetRoomFilters").addEventListener("click", () => {
    roomSearchInput.value = "";
    searchQuery = "";
    clearRoomSearchBtn.hidden = true;
    setActiveFilter("all");
  });

  document.getElementById("assignUseCreatorQq").addEventListener("click", () => {
    const qq = String(activeAssignRoom?.creator_qq || "").trim();
    if (!isValidPlatformUserId(qq)) return;
    const input = document.getElementById("assignQq");
    input.value = qq;
    input.focus();
  });

  document.getElementById("assignQq").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      confirmAssign();
    }
  });

  document.getElementById("confirmAssign").addEventListener("click", confirmAssign);
  document.getElementById("confirmProceed").addEventListener("click", () => resolveConfirmation(true));

  assignDialog.addEventListener("click", (event) => {
    if (event.target === assignDialog) assignDialog.close();
  });

  confirmDialog.addEventListener("click", (event) => {
    if (event.target === confirmDialog) resolveConfirmation(false);
  });

  confirmDialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    resolveConfirmation(false);
  });

  confirmDialog.addEventListener("close", () => {
    if (confirmResolver) resolveConfirmation(false);
  });

  // Memories panel event bindings
  document.getElementById("reloadMemoriesAction")?.addEventListener("click", () => loadMemories({ animate: false }));
  document.getElementById("pruneMemoriesAction")?.addEventListener("click", pruneMemoriesNow);
  document.getElementById("exportMemoriesAction")?.addEventListener("click", exportMemoriesJson);
  document.getElementById("clearAllMemoriesAction")?.addEventListener("click", clearAllMemories);
  document.getElementById("saveMemoryConfigBtn")?.addEventListener("click", saveMemoryConfig);
  document.getElementById("runMemSimBtn")?.addEventListener("click", runMemorySimulation);
  document.getElementById("clearSelectedSessionBtn")?.addEventListener("click", clearSelectedMemorySession);

  document.getElementById("memSimMessage")?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      runMemorySimulation();
    }
  });

  document.getElementById("toggleMemoryToolsBtn")?.addEventListener("click", () => {
    const collapse = document.getElementById("memoryToolsCollapse");
    const btn = document.getElementById("toggleMemoryToolsBtn");
    if (!collapse || !btn) return;
    const willShow = collapse.hidden;
    collapse.hidden = !willShow;
    btn.setAttribute("aria-expanded", String(willShow));
    const labelSpan = createText("span", willShow ? "收起策略与自测" : "展开策略与自测");
    labelSpan.id = "toggleMemoryToolsLabel";
    btn.replaceChildren(labelSpan, createLucideIcon(willShow ? "chevron-up" : "chevron-down"));
    icons();
  });

  [
    "memCfgDetail",
    "memCfgHotMinutes",
    "memCfgRetentionDays",
    "memCfgMaxPerSession",
    "memCfgChatMaxTurns",
    "memCfgGroupEnabled",
    "memCfgPrivateEnabled",
    "memCfgIncludeChat",
    "memCfgSharedExp",
  ].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", updateMemoryDirtyState);
    el.addEventListener("change", updateMemoryDirtyState);
  });

  document.querySelectorAll(".mem-filter-pill[data-mem-filter]").forEach((pill) => {
    pill.addEventListener("click", () => {
      activeMemFilter = pill.dataset.memFilter || "all";
      document.querySelectorAll(".mem-filter-pill[data-mem-filter]").forEach((p) => {
        p.classList.toggle("active", p.dataset.memFilter === activeMemFilter);
      });
      renderMemoriesList({ animate: true });
    });
  });

  document.getElementById("memSessionFilter")?.addEventListener("change", (event) => {
    memSessionFilterVal = event.target.value || "";
    const clearBtn = document.getElementById("clearSelectedSessionBtn");
    if (clearBtn) clearBtn.hidden = !memSessionFilterVal;
    renderMemoriesList({ animate: true });
  });

  document.getElementById("memGameFilter")?.addEventListener("change", (event) => {
    memGameFilterVal = event.target.value || "";
    renderMemoriesList({ animate: true });
  });

  document.getElementById("toggleMaskIdBtn")?.addEventListener("click", () => {
    memMaskIds = !memMaskIds;
    const btn = document.getElementById("toggleMaskIdBtn");
    if (btn) {
      btn.setAttribute("aria-pressed", String(memMaskIds));
      setIconContent(btn, memMaskIds ? "eye-off" : "eye", memMaskIds ? "ID 已脱敏" : "显示完整 ID");
    }
    if (memorySnapshot?.stats) populateMemoryDropdowns(memorySnapshot.stats);
    renderMemoriesList({ animate: false });
    if (memoryDetailDialog?.open && activeDetailRecap) {
      const meta = document.getElementById("memDetailMeta");
      if (meta) {
        meta.textContent = `${recapSessionLabel(activeDetailRecap)} · ${formatDateTime(activeDetailRecap.created_at)} · Prompt ${activeDetailRecap.prompt_chars || 0} 字符（约 ${estimateTokens(activeDetailRecap.prompt_chars)} token）`;
      }
      renderMemoryDetailContent();
    }
    icons();
  });

  if (memSearchInput) {
    memSearchInput.addEventListener("input", () => {
      memSearchQuery = memSearchInput.value;
      if (clearMemSearchBtn) clearMemSearchBtn.hidden = !memSearchQuery;
      renderMemoriesList({ animate: true });
    });
  }

  clearMemSearchBtn?.addEventListener("click", () => {
    if (memSearchInput) memSearchInput.value = "";
    memSearchQuery = "";
    clearMemSearchBtn.hidden = true;
    memSearchInput?.focus();
    renderMemoriesList({ animate: true });
  });

  document.getElementById("resetMemFilters")?.addEventListener("click", () => {
    activeMemFilter = "all";
    memSessionFilterVal = "";
    memGameFilterVal = "";
    memSearchQuery = "";
    if (memSearchInput) memSearchInput.value = "";
    if (clearMemSearchBtn) clearMemSearchBtn.hidden = true;
    const sSel = document.getElementById("memSessionFilter");
    if (sSel) sSel.value = "";
    const gSel = document.getElementById("memGameFilter");
    if (gSel) gSel.value = "";
    const cBtn = document.getElementById("clearSelectedSessionBtn");
    if (cBtn) cBtn.hidden = true;
    document.querySelectorAll(".mem-filter-pill[data-mem-filter]").forEach((p) => {
      p.classList.toggle("active", p.dataset.memFilter === "all");
    });
    renderMemoriesList({ animate: true });
  });

  document.querySelectorAll(".mem-detail-tab[data-detail-tab]").forEach((tab) => {
    tab.addEventListener("click", () => {
      activeDetailTab = tab.dataset.detailTab || "structured";
      renderMemoryDetailContent();
    });
  });

  document.getElementById("memDetailCopyBtn")?.addEventListener("click", () => {
    const text = currentDetailCopyText();
    if (text) copyText(text, "已复制当前复盘内容");
  });

  document.getElementById("memDetailDeleteBtn")?.addEventListener("click", () => {
    if (activeDetailRecap) deleteMemoryRecord(activeDetailRecap);
  });

  memoryDetailDialog?.addEventListener("click", (event) => {
    if (event.target === memoryDetailDialog) memoryDetailDialog.close();
  });

  initPerfMode();
  initTheme();
  initServicesDock();
  icons();
  loadRooms({ force: true });
  loadSettings({ animate: false, target: "none", silent: true });
})();
