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
    // v0.20.0 Constellations LXIII - XCIV (32 new WebUI games)
    ["jungle_chess", "斗兽棋"],
    ["dark_xiangqi", "象棋翻翻棋"],
    ["luzhanqi", "军棋"],
    ["chinese_checkers", "中国跳棋"],
    ["quoridor", "步步为营"],
    ["mancala", "播棋"],
    ["dots_boxes", "点格棋"],
    ["rummikub", "拉密"],
    ["jaipur", "斋浦尔"],
    ["lost_cities", "失落的城市"],
    ["hanamikoji", "花见小路"],
    ["yahtzee", "快艇骰子"],
    ["starlight_duel", "星穹双城对决"],
    ["paodekuai", "跑得快"],
    ["hearts", "红心大战"],
    ["sevens", "憋七"],
    ["six_nimmt", "谁是牛头王"],
    ["coup", "政变"],
    ["skull", "骷髅玫瑰"],
    ["diamant", "星窟探险"],
    ["tetris_vs", "星穹俄罗斯方块对战"],
    ["air_hockey", "霓虹空气曲棍球"],
    ["bubble_bobble", "星晶泡泡龙对决"],
    ["match3_duel", "星穹三消对战"],
    ["neon_snake", "光轮贪吃蛇"],
    ["starlight_zuma", "星轨祖玛"],
    ["memory_duel", "技能记忆翻牌"],
    ["handle_idiom", "汉兜成语"],
    ["nonogram", "星图数织"],
    ["mirror_escape", "星穹镜像密室"],
    ["fake_artist", "伪装画家"],
    ["starlight_dixit", "星穹画语"],
  ];

  const DIRECTORY_CATEGORY_ORDER = [
    "chess",
    "duel",
    "cards",
    "party",
    "arcade",
    "coop",
    "economy",
    "deduction",
  ];

  const categoryLabels = {
    chess: "经典棋类",
    duel: "双人桌游",
    cards: "经典牌局",
    party: "派对综艺",
    arcade: "视觉街机",
    coop: "协作肉鸽",
    economy: "经济版图",
    deduction: "推理解谜",
  };

  const categoryIcons = {
    chess: "crown",
    duel: "swords",
    cards: "spade",
    party: "party-popper",
    arcade: "gamepad-2",
    coop: "shield",
    economy: "landmark",
    deduction: "search",
  };

  const gameMeta = {
    // 1. 经典棋类 (chess, 18)
    gomoku: { label: "五子棋", icon: "grid-3x3", category: "chess", aliases: ["五子棋", "连珠", "五子连珠", "gobang"], tags: ["棋类", "双人", "1v1", "经典"], summary: "15×15 纵横连五，步步攻防的经典黑白棋局。" },
    xiangqi: { label: "中国象棋", icon: "crown", category: "chess", aliases: ["象棋", "中国象棋", "楚河汉界", "pikafish"], tags: ["棋类", "双人", "传统", "国粹"], summary: "楚河汉界车马炮纵横驰骋，支持 Pikafish 专业棋力引擎。" },
    tictactoe: { label: "井字棋", icon: "grid-2x2", category: "chess", aliases: ["井字棋", "圈叉棋", "三子棋", "ox"], tags: ["棋类", "双人", "快节奏", "上手快"], summary: "3×3 极简三连对决，随时开一局的轻快热身棋。" },
    othello: { label: "黑白棋", icon: "circle-dot", category: "chess", aliases: ["黑白棋", "奥赛罗", "翻转棋", "reversi"], tags: ["棋类", "双人", "翻转", "策略"], summary: "8×8 夹子翻转风云突变，占角控边逆转乾坤。" },
    connect4: { label: "四子棋", icon: "grip", category: "chess", aliases: ["四子棋", "立体四子棋", "重力四子棋"], tags: ["棋类", "双人", "连线", "轻策略"], summary: "重力下落叠子成四，纵横斜线抢占先机。" },
    ludo: { label: "飞行棋", icon: "plane", category: "chess", aliases: ["飞行棋", "航空棋", "童年飞行棋"], tags: ["棋类", "童年", "骰子", "休闲"], summary: "掷骰起飞、同色跳跃与叠机撞返，童年经典复刻。" },
    laser_chess: { label: "星镜折射", icon: "zap", category: "chess", aliases: ["激光棋", "折射棋", "星镜折射", "khet"], tags: ["棋类", "双人", "激光", "烧脑"], summary: "旋转棱镜折射光束，巧设光路精准击破敌方星核。" },
    tsuro: { label: "星河航道", icon: "orbit", category: "chess", aliases: ["通路棋", "星河航道", "航道棋"], tags: ["棋类", "双人", "拼图", "优雅"], summary: "拼接蜿蜒星轨瓦片，在交错航线中避开边界留到最后。" },
    chess: { label: "国际象棋", icon: "crown", category: "chess", aliases: ["国际象棋", "西洋棋", "chess"], tags: ["棋类", "双人", "经典", "深度"], summary: "64 格王后车马象兵完整规则，含王车易位与升变。" },
    go: { label: "迷你围棋", icon: "circle-dot", category: "chess", aliases: ["围棋", "迷你围棋", "9路围棋", "13路围棋"], tags: ["棋类", "双人", "传统", "策略"], summary: "9路/13路星穹手谈，提子打劫与数目决胜。" },
    hive: { label: "昆虫棋", icon: "hexagon", category: "chess", aliases: ["昆虫棋", "蜂巢棋", "六角昆虫棋"], tags: ["棋类", "双人", "抽象棋", "无棋盘"], summary: "无棋盘六角虫群博弈，率先六面合围对手蜂后即胜。" },
    jungle_chess: { label: "斗兽棋", icon: "paw-print", category: "chess", aliases: ["斗兽棋", "兽棋", "动物棋", "十二兽棋", "象狮虎豹", "doushouqi"], tags: ["棋类", "双人", "1v1", "传统", "童年", "策略"], summary: "9×7 河道兽穴，象狮虎豹狼狗猫鼠食物链克制与狮虎跳河。" },
    dark_xiangqi: { label: "象棋翻翻棋", icon: "layers", category: "chess", aliases: ["象棋翻翻棋", "翻翻棋", "暗棋", "象棋暗棋", "盲棋", "半盘象棋", "banqi"], tags: ["棋类", "双人", "1v1", "暗棋", "快节奏"], summary: "4×8 暗棋半盘，首翻定红黑，兵卒克帅将、炮可隔子远击。" },
    luzhanqi: { label: "军棋", icon: "shield", category: "chess", aliases: ["军棋", "陆战棋", "军旗", "翻翻军棋", "暗棋军棋", "stratego"], tags: ["棋类", "双人", "1v1", "暗棋", "军事", "童年"], summary: "12×5 铁路行营，暗棋侦察、工兵排雷直夺敌方军旗。" },
    chinese_checkers: { label: "中国跳棋", icon: "star", category: "chess", aliases: ["中国跳棋", "跳棋", "玻璃球跳棋", "六角跳棋", "弹珠跳棋", "halma"], tags: ["棋类", "多人", "双人", "童年", "家庭"], summary: "121 孔六角星盘，2-6 人连环搭桥飞跳先入对角星巢。" },
    quoridor: { label: "步步为营", icon: "blocks", category: "chess", aliases: ["步步为营", "围墙棋", "挡板棋", "迷宫围堵", "筑墙棋"], tags: ["棋类", "双人", "1v1", "抽象棋", "烧脑"], summary: "9×9 迷宫筑墙，十道星墙封路绕行与越子借跳先抵彼岸。" },
    mancala: { label: "播棋", icon: "circle-dashed", category: "chess", aliases: ["播棋", "播种棋", "非洲播棋", "卡拉棋", "分豆棋", "曼卡拉", "kalah"], tags: ["棋类", "双人", "1v1", "抽象棋", "计算"], summary: "2×6 星坑播种，尾子入库连动与空坑对侧截胡满仓决胜。" },
    dots_boxes: { label: "点格棋", icon: "grid-3x3", category: "chess", aliases: ["点格棋", "圈地棋", "连点成格", "点线棋", "格子棋"], tags: ["棋类", "双人", "1v1", "纸笔", "烧脑"], summary: "星点连线封格连走，布下长链与双交叉陷阱收割满盘星格。" },

    // 2. 双人桌游 (duel, 14)
    battleship: { label: "海战棋", icon: "radar", category: "duel", aliases: ["海战棋", "战舰棋", "潜艇战"], tags: ["桌游", "双人", "盲射", "策略"], summary: "隐蔽布阵与声呐坐标齐射，抢先击沉敌方全舰队。" },
    azul: { label: "琉璃花窗", icon: "gem", category: "duel", aliases: ["花砖物语", "琉璃花窗", "瓷砖桌游"], tags: ["桌游", "双人", "德策", "拿取"], summary: "工坊挑砖拼砌琉璃星窗，连横纵贯与满色加成计分。" },
    chain_reaction: { label: "量子链爆", icon: "atom", category: "duel", aliases: ["量子链爆", "链式反应", "原子爆炸"], tags: ["桌游", "双人", "爽快", "翻盘"], summary: "临界充能引爆全屏连锁同化，一步反杀全场能量球。" },
    pig_dice: { label: "贪心骰子", icon: "dice-5", category: "duel", aliases: ["贪心骰子", "猪骰子", "风险骰"], tags: ["桌游", "双人", "骰子", "博弈"], summary: "见好就收还是孤注一掷？掷出 1 点归零的心跳压注。" },
    liars_dice: { label: "大话骰", icon: "dices", category: "duel", aliases: ["大话骰", "吹牛骰", "摇骰子"], tags: ["桌游", "双人", "吹牛", "心理"], summary: "暗盅摇骰叫点加码，1 点百搭虚实交锋果断劈盅。" },
    fate_roulette: { label: "命运轮盘", icon: "crosshair", category: "duel", aliases: ["命运轮盘", "恶魔轮盘", "俄罗斯轮盘"], tags: ["桌游", "双人", "道具", "博弈"], summary: "实弹空弹概率推演与道具奇招，心跳拉满的轮盘对决。" },
    blokus: { label: "星界拼砖", icon: "blocks", category: "duel", aliases: ["格格不入", "角斗士棋", "星界拼砖"], tags: ["桌游", "双人", "空间", "策略"], summary: "21 块多格星砖角对角延展抢地盘，卡位封锁寸土必争。" },
    auto_battler: { label: "星穹迷你自走棋", icon: "swords", category: "duel", aliases: ["自走棋", "迷你自走棋", "羁绊战棋"], tags: ["桌游", "双人", "构筑", "羁绊"], summary: "刷商店升星凑羁绊排阵自动激战，轻快爽局自走棋。" },
    rummikub: { label: "拉密", icon: "layout-grid", category: "duel", aliases: ["拉密", "拉密数字牌", "以色列麻将", "数字麻将", "魔力桥", "rummy"], tags: ["桌游", "多人", "双人", "数字", "烧脑", "家庭"], summary: "106 块数字砖，破冰 30 分与全场自由拆牌重组率先清手。" },
    jaipur: { label: "斋浦尔", icon: "store", category: "duel", aliases: ["斋浦尔", "斋普尔", "骆驼商队", "印度集市"], tags: ["桌游", "双人", "1v1", "卡牌", "商贸"], summary: "星市商贸博弈，骆驼换货与三四五连售红利三局两胜。" },
    lost_cities: { label: "失落的城市", icon: "compass", category: "duel", aliases: ["失落的城市", "失落之城", "遗迹探险"], tags: ["桌游", "双人", "1v1", "卡牌", "风险管理"], summary: "五大遗迹升序探险，加倍投资卡与 20 分启动成本豪赌。" },
    hanamikoji: { label: "花见小路", icon: "flower-2", category: "duel", aliases: ["花见小路", "花见", "星灵花魁", "艺伎小路"], tags: ["桌游", "双人", "1v1", "心理博弈", "快节奏"], summary: "七位星灵花魁，密藏、弃二、赠一留二与分堆心理暗战。" },
    yahtzee: { label: "快艇骰子", icon: "dices", category: "duel", aliases: ["快艇骰子", "快艇", "游艇骰子", "五骰子", "雅兹骰子", "yacht"], tags: ["桌游", "双人", "1v1", "骰子", "休闲"], summary: "五骰三掷 13 轮计分表，冲刺上区 63 分红利与五同快艇。" },
    starlight_duel: { label: "星穹双城对决", icon: "castle", category: "duel", aliases: ["星穹双城对决", "双城对决", "七大奇迹对决", "七大奇迹", "7 wonders duel"], tags: ["桌游", "双人", "1v1", "德策", "文明", "烧脑"], summary: "三纪元金字塔选牌，军事拔河、六大科技符号与星光奇观三路争胜。" },

    // 3. 经典牌局 (cards, 11)
    blackjack: { label: "二十一点", icon: "spade", category: "cards", aliases: ["21点", "二十一点", "黑杰克"], tags: ["扑克", "卡牌", "经典", "博弈"], summary: "要牌停牌加倍分牌，紧贴 21 点却绝不爆牌的经典牌局。" },
    liars_bar: { label: "骗子酒馆", icon: "wine", category: "cards", aliases: ["骗子酒馆", "说谎酒馆", "吹牛牌"], tags: ["扑克", "卡牌", "吹牛", "刺激"], summary: "暗出目标牌面质疑拆穿，输家扣响左轮扳机的心跳牌局。" },
    old_maid: { label: "抽鬼牌", icon: "ghost", category: "cards", aliases: ["抽鬼牌", "抽乌龟", "潜乌龟"], tags: ["扑克", "卡牌", "休闲", "双人"], summary: "配对弃牌互抽盲牌，千万别把最后那张小丑鬼牌留在手里。" },
    uno: { label: "霓虹UNO", icon: "flame", category: "cards", aliases: ["uno", "乌诺", "霓虹uno"], tags: ["卡牌", "多人", "派对", "叠加"], summary: "同色同数变色反转与 +2/+4 叠加狂欢，抢先喊 UNO 清牌。" },
    texas_holdem: { label: "星曜德州扑克", icon: "spade", category: "cards", aliases: ["德州扑克", "德扑", "holdem", "梭哈"], tags: ["扑克", "卡牌", "多人", "心理"], summary: "翻牌转牌河牌全套下注加注全下，多席位星曜筹码对决。" },
    doudizhu: { label: "斗地主", icon: "spade", category: "cards", aliases: ["斗地主", "三人斗地主", "抢地主"], tags: ["扑克", "卡牌", "国民", "多人"], summary: "经典三人抢地主，炸弹王炸飞机连对一爽到底。" },
    mahjong: { label: "星穹麻将", icon: "layout-grid", category: "cards", aliases: ["麻将", "星穹麻将", "国标麻将", "二人麻将"], tags: ["麻将", "牌局", "多人", "国民"], summary: "吃碰杠胡番种齐全，支持双人速战与四人满桌搓麻。" },
    exploding_kittens: { label: "超新星炸弹猫", icon: "flame", category: "cards", aliases: ["炸弹猫", "爆炸猫", "超新星炸弹猫"], tags: ["卡牌", "派对", "欢乐", "策略"], summary: "透视洗牌跳过拆弹与嫁祸攻击，把炸弹猫精准塞给下一家。" },
    paodekuai: { label: "跑得快", icon: "zap", category: "cards", aliases: ["跑得快", "关牌", "争上游", "锄大地", "pdk"], tags: ["扑克", "卡牌", "多人", "快节奏", "国民"], summary: "三人 48 张极速跑牌，黑桃 3 先手、有大必管、报单顶大与炸弹加分。" },
    hearts: { label: "红心大战", icon: "heart", category: "cards", aliases: ["红心大战", "拱猪", "红桃大战", "黑桃皇后"], tags: ["扑克", "卡牌", "多人", "经典", "心理博弈"], summary: "四人 52 张避分墩牌，开局传三牌躲避红心与黑桃 Q，或逆天猪羊变色全收。" },
    sevens: { label: "憋七", icon: "layers", category: "cards", aliases: ["憋七", "排七", "接竹竿七", "接七", "扑克接龙", "fantan"], tags: ["扑克", "卡牌", "多人", "轻策略", "聚会"], summary: "黑桃 7 起手四花色双向接龙，控牌卡位逼迫对手扣大牌罚分。" },

    // 4. 派对综艺 (party, 16)
    werewolf: { label: "月影狼人杀", icon: "moon", category: "party", aliases: ["狼人杀", "月影狼人杀", "预女猎"], tags: ["派对", "多人", "社交推理", "发言"], summary: "6人速局与 9人标准局，天黑闭眼睁眼发言票决狼人。" },
    avalon: { label: "阿瓦隆", icon: "shield", category: "party", aliases: ["阿瓦隆", "抵抗组织", "梅林派西"], tags: ["派对", "多人", "阵营", "推理"], summary: "梅林暗引好人做任务，刺客终局寻剑一击定胜负。" },
    undercover: { label: "谁是卧底", icon: "eye-off", category: "party", aliases: ["谁是卧底", "卧底", "猜词派对"], tags: ["派对", "多人", "文字", "欢乐"], summary: "似是而非的词语描述与犀利投票，隐藏身份或揪出卧底。" },
    draw_relay: { label: "灵魂画手传声筒", icon: "brush", category: "party", aliases: ["传声筒", "你画我猜接龙", "gartic"], tags: ["派对", "多人", "画画", "爆笑"], summary: "画一笔猜一句层层跑偏，终局全景相册笑到停不下来。" },
    custom_board: { label: "自定义冒险棋", icon: "map", category: "party", aliases: ["冒险棋", "大富翁自定义", "情侣棋", "飞行冒险棋"], tags: ["派对", "自定义", "掷骰", "互动"], summary: "自由定制格子事件与奖励惩罚，专属双人奇遇冒险棋盘。" },
    truth_or_dare: { label: "真心话大冒险", icon: "heart", category: "party", aliases: ["真心话", "大冒险", "破冰转盘"], tags: ["派对", "破冰", "聊天", "自定义"], summary: "轻松破冰到轻甜心动多档题库，支持自定义题目与安全档位。" },
    wavelength: { label: "星盘波长", icon: "compass", category: "party", aliases: ["波长", "星盘波长", "默契刻度"], tags: ["派对", "默契", "创意", "猜刻度"], summary: "用一句神来之笔的线索描述光谱位置，测试灵魂同频度。" },
    starlight_court: { label: "星穹荒诞法庭", icon: "scale", category: "party", aliases: ["荒诞法庭", "星穹法庭", "辩论派对"], tags: ["派对", "多人", "整活", "角色扮演"], summary: "离谱案情当庭对峙举证申辩，陪审团一锤定音谁最有理。" },
    mini_trpg: { label: "10回合微跑团", icon: "scroll-text", category: "party", aliases: ["跑团", "微跑团", "trpg", "dnd", "coc"], tags: ["派对", "多人", "剧情", "掷骰"], summary: "10 回合精炼奇幻/悬疑跑团，属性检定与分支结局一气呵成。" },
    draw_guess: { label: "你画我猜", icon: "palette", category: "party", aliases: ["你画我猜", "画画猜词", "视觉猜画"], tags: ["派对", "画画", "多模态", "互动"], summary: "随手涂鸦由多模态视觉模型实时看图猜词，趣味满分。" },
    six_nimmt: { label: "谁是牛头王", icon: "flame", category: "party", aliases: ["谁是牛头王", "牛头王", "6nimmt", "take 5"], tags: ["派对", "聚会", "卡牌", "多人", "欢乐"], summary: "2-8 人同步暗出 104 张牛头牌，踩中第六张全行吞牛头爆雷。" },
    coup: { label: "政变", icon: "crown", category: "party", aliases: ["政变", "宫廷政变", "星穹政变"], tags: ["派对", "聚会", "卡牌", "吹牛", "心理博弈"], summary: "2-6 人宫廷吹牛暗战，公爵刺客船长大使质疑反制与十币政变。" },
    skull: { label: "骷髅玫瑰", icon: "skull", category: "party", aliases: ["骷髅玫瑰", "骷髅与玫瑰", "玫瑰骷髅"], tags: ["派对", "聚会", "桌游", "吹牛", "破冰"], summary: "2-6 人极简心理叫价，三玫一骷盲翻赌胆，翻出玫瑰得胜遇骷损牌。" },
    diamant: { label: "星窟探险", icon: "gem", category: "party", aliases: ["星窟探险", "印加宝藏", "印加黄金", "钻石探险", "incan gold"], tags: ["派对", "聚会", "桌游", "风险管理", "欢乐"], summary: "2-6 人五轮贪心探宝，同步抉择见好就收独吞圣物或撞双险归零。" },
    fake_artist: { label: "伪装画家", icon: "pen-tool", category: "party", aliases: ["伪装画家", "假画家", "纽约伪装画家", "一笔共画", "画画卧底"], tags: ["派对", "聚会", "画画", "涂鸦", "推理", "多人"], summary: "3-6 人每人一笔共绘主题，揪出不知题词的潜伏画师或反杀猜词。" },
    starlight_dixit: { label: "星穹画语", icon: "image", category: "party", aliases: ["星穹画语", "画语", "只言片语", "说书人", "妙语说书人", "dixit"], tags: ["派对", "聚会", "脑洞", "创意", "卡牌", "治愈"], summary: "3-6 人 64 张星象意境牌，诗意线索与混淆视听投票恰到好处得分。" },

    // 5. 视觉街机 (arcade, 12)
    peggle: { label: "星辉弹珠", icon: "star", category: "arcade", aliases: ["幻幻球", "弹珠", "星辉弹珠", "打砖块"], tags: ["街机", "物理", "弹射", "解压"], summary: "精准瞄准抛物线弹射星钉，连消狂热清场爽感爆棚。" },
    game_2048: { label: "星穹2048", icon: "grid-2x2", category: "arcade", aliases: ["2048", "数字合成", "星穹2048"], tags: ["街机", "益智", "合成", "单人"], summary: "滑动合并倍增星能方块，冲刺 2048 与更高星穹纪录。" },
    planet_merge: { label: "行星大合成", icon: "orbit", category: "arcade", aliases: ["合成大西瓜", "大西瓜", "行星大合成"], tags: ["街机", "物理", "合成", "解压"], summary: "物理下落碰撞逐级合成星体，一路合出耀眼恒星。" },
    starlight_echo: { label: "星盘回响", icon: "music", category: "arcade", aliases: ["记忆音符", "西蒙说", "星盘回响"], tags: ["街机", "音乐", "记忆", "反应"], summary: "聆听星盘光音序列逐层加码复现，挑战瞬时听觉记忆极限。" },
    starlight_rhythm: { label: "星轨节拍", icon: "disc-3", category: "arcade", aliases: ["音游", "节奏大师", "星轨节拍", "下落式音游"], tags: ["街机", "音乐", "节奏", "连击"], summary: "四轨星光音符随拍下落，精准踩点打出满连 Perfect。" },
    tetris_vs: { label: "星穹俄罗斯方块对战", icon: "blocks", category: "arcade", aliases: ["星穹俄罗斯方块对战", "俄罗斯方块对战", "俄罗斯方块", "俄方块", "tetris"], tags: ["街机", "实时", "双人", "单人", "消除", "竞技"], summary: "7-Bag 双屏竞技对战，T-Spin 与连消互攻垃圾行，支持 40 行单人竞速。" },
    air_hockey: { label: "霓虹空气曲棍球", icon: "target", category: "arcade", aliases: ["霓虹空气曲棍球", "空气曲棍球", "桌上冰球", "冰球对战", "气垫球"], tags: ["街机", "实时", "物理", "反应", "双人", "爽快"], summary: "60fps 霓虹物理冰球台，高速贴墙折射抽射 7 球决胜。" },
    bubble_bobble: { label: "星晶泡泡龙对决", icon: "sparkles", category: "arcade", aliases: ["星晶泡泡龙对决", "泡泡龙对决", "泡泡龙", "泡泡射击", "puzzle bobble"], tags: ["街机", "消除", "弹射", "双人", "单人", "解压"], summary: "六角蜂窝折射发射三连爆破，悬空雪崩坠落向对手倾泻压力泡。" },
    match3_duel: { label: "星穹三消对战", icon: "gem", category: "arcade", aliases: ["星穹三消对战", "三消对战", "宝石三消", "消消乐对战", "消消乐", "match3"], tags: ["街机", "消除", "双人", "1v1", "RPG", "解压"], summary: "8×8 共享宝石盘实时攻防，四消连动蓄蓝释放新星爆破技能。" },
    neon_snake: { label: "光轮贪吃蛇", icon: "zap", category: "arcade", aliases: ["光轮贪吃蛇", "贪吃蛇对战", "霓虹贪吃蛇", "贪吃蛇", "光轮摩托", "tron", "snake"], tags: ["街机", "双人", "1v1", "实时", "反应", "经典"], summary: "20×16 霓虹光轨场，五局三胜抢食黄金星果与光尾围堵封杀。" },
    starlight_zuma: { label: "星轨祖玛", icon: "orbit", category: "arcade", aliases: ["星轨祖玛", "星光祖玛", "祖玛", "祖玛消除", "zuma"], tags: ["街机", "消除", "弹珠", "双人", "单人", "解压"], summary: "螺旋星轨精准嵌射，触发磁吸回退连锁爆破守卫星穹黑洞。" },
    memory_duel: { label: "技能记忆翻牌", icon: "brain", category: "arcade", aliases: ["技能记忆翻牌", "记忆翻牌", "翻牌配对", "对对碰", "连连翻", "memory match"], tags: ["街机", "记忆", "双人", "1v1", "休闲", "轻策略"], summary: "6×6 十八星象配对连击加分，巧用星视偷窥、星云洗牌与双倍星辉。" },

    // 6. 协作肉鸽 (coop, 8)
    hanabi: { label: "烟花协奏", icon: "party-popper", category: "coop", aliases: ["烟花", "花花火", "烟花协奏"], tags: ["协作", "合作", "双人", "卡牌", "推理"], summary: "只能看见对方手牌，巧用有限提示齐心燃放 25 分满格星穹烟花。" },
    bomb_defusal: { label: "双人拆弹", icon: "bomb", category: "coop", aliases: ["拆弹", "保持通话炸弹不炸", "ktane"], tags: ["协作", "合作", "双人", "限时", "沟通"], summary: "一读手册一剪线，倒计时下默契配合破解多重拆弹模块。" },
    boss_raid: { label: "秘境共斗", icon: "swords", category: "coop", aliases: ["共斗", "打boss", "秘境共斗", "副本"], tags: ["协作", "合作", "肉鸽", "RPG"], summary: "三关星穹首领连战，蓄满羁绊共鸣技合力讨伐强敌。" },
    coop_minesweeper: { label: "协力扫雷", icon: "flag", category: "coop", aliases: ["扫雷", "双人扫雷", "协力扫雷"], tags: ["协作", "合作", "解谜", "经典"], summary: "共享雷区标旗排险，携护盾默契推理清空全部安全星格。" },
    codenames_duet: { label: "双人代号", icon: "fingerprint", category: "coop", aliases: ["行动代号", "双人代号", "codenames"], tags: ["协作", "合作", "联想", "文字"], summary: "双向互给关键词串联 25 张特工词卡，避开杀手全员接头。" },
    the_mind: { label: "心灵感应", icon: "brain", category: "coop", aliases: ["心灵感应", "心有灵犀", "the mind"], tags: ["协作", "合作", "默契", "数字"], summary: "禁言凭直觉按升序默契打出所有手牌，挑战灵魂同步率。" },
    spire_climb: { label: "星穹爬塔", icon: "mountain", category: "coop", aliases: ["杀戮尖塔", "爬塔", "卡牌肉鸽", "roguelike"], tags: ["协作", "肉鸽", "DBG", "构筑"], summary: "肉鸽卡牌构筑逐层攀登星塔，遗物联动击败塔顶守望者。" },
    mirror_escape: { label: "星穹镜像密室", icon: "door-open", category: "coop", aliases: ["星穹镜像密室", "镜像密室", "双人密室", "密室逃脱", "we were here"], tags: ["解谜", "密室", "逃生", "合作", "协作", "双人"], summary: "双人非对称协作解谜，领航员星图蓝图配合操作员机关三关逃生。" },

    // 7. 经济版图 (economy, 5)
    splendor: { label: "璀璨宝石", icon: "gem", category: "economy", aliases: ["璀璨宝石", "宝石商人", "splendor"], tags: ["经济", "桌游", "德策", "引擎构筑"], summary: "收集五色星晶筹码购入矿脉发展卡，吸引贵族率先冲刺 15 分。" },
    starlight_auction: { label: "星穹拍卖行", icon: "gavel", category: "economy", aliases: ["拍卖行", "现代艺术", "拍卖桌游"], tags: ["经济", "拍卖", "心理", "竞价"], summary: "明拍暗标心理叫价抢拍星界稀世藏品，低买高卖赚取差价。" },
    mini_monopoly: { label: "迷你星际大富翁", icon: "landmark", category: "economy", aliases: ["大富翁", "地产大亨", "强手棋", "monopoly"], tags: ["经济", "地产", "掷骰", "经典"], summary: "买地建站收过路费叠加星际机遇卡，笑傲银河地产版图。" },
    starlight_settlers: { label: "星海拓荒", icon: "compass", category: "economy", aliases: ["卡坦岛", "星海拓荒", "catan", "资源交易"], tags: ["经济", "版图", "资源", "建设"], summary: "六角星域产出资源拓路建城，运筹版图率先凑齐胜利点数。" },
    carcassonne: { label: "星界卡卡颂", icon: "castle", category: "economy", aliases: ["卡卡颂", "星界卡卡颂", "拼图版图"], tags: ["经济", "版图", "拼图", "工人放置"], summary: "逐片拼出星城道路与修道院，落子星徒圈地争抢终局大城。" },

    // 8. 推理解谜 (deduction, 10)
    mastermind: { label: "珠玑妙算", icon: "gem", category: "deduction", aliases: ["珠玑妙算", "猜密码", "密码破译"], tags: ["推理", "解谜", "逻辑", "密码"], summary: "依据黑白位置与颜色反馈逐步排除，在限定步数内破译密匙。" },
    turtle_soup: { label: "海龟汤", icon: "help-circle", category: "deduction", aliases: ["海龟汤", "情境推理", "水平思考"], tags: ["推理", "文字", "对话", "烧脑"], summary: "通过「是/否/无关」抽丝剥茧还原离奇汤面背后的完整真相。" },
    twenty_questions: { label: "20问", icon: "message-circle-question", category: "deduction", aliases: ["20问", "二十问", "猜物"], tags: ["推理", "文字", "问答", "互动"], summary: "20 次是非追问锁定神秘事物，热度条实时反馈逼近程度。" },
    love_letter: { label: "星穹密信", icon: "mail", category: "deduction", aliases: ["情书", "星穹密信", "love letter"], tags: ["推理", "卡牌", "心理", "快节奏"], summary: "16 张宫廷角色极简推理，一抽一打暗算身份送达星穹密信。" },
    da_vinci_code: { label: "达芬奇密码", icon: "key-round", category: "deduction", aliases: ["达芬奇密码", "黑白数字牌", "猜数字牌"], tags: ["推理", "数字", "逻辑", "经典"], summary: "黑白升序暗牌严谨逻辑推导，精准点破对手全部隐藏数字。" },
    micro_mystery: { label: "迷你搜证推理", icon: "search", category: "deduction", aliases: ["剧本杀", "迷你搜证", "探案推理"], tags: ["推理", "搜证", "盘问", "剧情"], summary: "搜查现场线索并盘问 AI 嫌疑人，指认真凶还原作案手法。" },
    word_connections: { label: "星穹连词", icon: "link-2", category: "deduction", aliases: ["连词", "connections", "词组归类"], tags: ["推理", "文字", "联想", "解谜"], summary: "从 16 个词卡中洞察四组暗藏主题脉络，零失误完美归类。" },
    starlight_chase: { label: "星海追凶", icon: "footprints", category: "deduction", aliases: ["苏格兰场", "白教堂", "追凶", "猫鼠追逐"], tags: ["推理", "追踪", "地图", "心理"], summary: "非对称星图隐匿潜行与交通线索围堵，步步紧逼锁定怪盗。" },
    handle_idiom: { label: "汉兜成语", icon: "type", category: "deduction", aliases: ["汉兜成语", "汉兜", "汉字wordle", "成语wordle", "猜成语", "拼音猜成语", "wordle"], tags: ["解谜", "文字", "成语", "推理", "双人", "单人"], summary: "四字成语融合字形、声母、韵母与声调四维提示，10 步竞速猜谜。" },
    nonogram: { label: "星图数织", icon: "grid-3x3", category: "deduction", aliases: ["星图数织", "数织", "逻辑绘图", "绘图方块", "picross", "griddlers"], tags: ["解谜", "像素", "推理", "单人", "双人", "协作"], summary: "依据行列数字线索逻辑填色，在 5×5 至 10×10 网格点亮像素星画。" },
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
  let lastLuckyGameType = "";
  let luckyHighlightTimer = 0;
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
    return gameMeta[gameType]?.category || "chess";
  }

  function gameCategoryLabel(gameType) {
    return categoryLabels[gameCategory(gameType)] || "其他";
  }

  function gameSearchTerms(gameType) {
    const meta = gameMeta[gameType];
    if (!meta) return "";
    return [
      meta.label || "",
      meta.category || "",
      categoryLabels[meta.category] || "",
      meta.summary || "",
      ...(Array.isArray(meta.aliases) ? meta.aliases : []),
      ...(Array.isArray(meta.tags) ? meta.tags : []),
    ].join(" ");
  }

  function updateDirectorySummaryCounts() {
    const webCount = gameSettings.length > 0 ? gameSettings.length : gameOptions.length;
    const chatCatalog = chatGamesSnapshot ? getCatalogList(chatGamesSnapshot) : [];
    const chatCount = chatCatalog.length > 0
      ? chatCatalog.length
      : (Number.isFinite(Number(chatGamesSnapshot?.total_count)) && Number(chatGamesSnapshot.total_count) > 0
        ? Number(chatGamesSnapshot.total_count)
        : 13);
    const total = webCount + chatCount;
    const text = `${total} 款游戏 · ${webCount} 房间 + ${chatCount} 日常`;
    const headerPill = document.getElementById("directorySummaryPill");
    if (headerPill) headerPill.textContent = text;
    const settingsPill = document.getElementById("settingsDirectorySummary");
    if (settingsPill) settingsPill.textContent = text;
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
    if (document.querySelector("dialog[open]")) return true;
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
    const modernProgress = room.v20_progress || room.v15_progress || room.v13_progress;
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
      chess: 0,
      duel: 0,
      cards: 0,
      party: 0,
      arcade: 0,
      coop: 0,
      economy: 0,
      deduction: 0,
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
        gameSearchTerms(gameType),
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
        badge.className = `game-badge cat-${gameCategory(game.game_type)} game-${game.game_type}`;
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

    const byCategory = new Map();
    DIRECTORY_CATEGORY_ORDER.forEach((cat) => byCategory.set(cat, []));
    gameSettings.forEach((game) => {
      const cat = gameCategory(game.game_type);
      if (!byCategory.has(cat)) byCategory.set(cat, []);
      byCategory.get(cat).push(game);
    });

    byCategory.forEach((groupGames, cat) => {
      if (!groupGames.length) return;
      const heading = document.createElement("div");
      heading.className = "game-category-heading";
      heading.dataset.categoryHeading = cat;

      const headingLeft = document.createElement("div");
      headingLeft.className = "game-category-heading-left";
      const headingIcon = document.createElement("span");
      headingIcon.className = `game-category-icon cat-${cat}`;
      headingIcon.setAttribute("aria-hidden", "true");
      headingIcon.appendChild(createLucideIcon(categoryIcons[cat] || "gamepad-2"));
      headingLeft.append(
        headingIcon,
        createText("span", categoryLabels[cat] || cat, "game-category-heading-title"),
      );

      const headingCount = createText("span", `${groupGames.length} 款`, "game-category-heading-count");
      headingCount.dataset.categoryHeadingCount = cat;
      heading.append(headingLeft, headingCount);
      grid.appendChild(heading);

      groupGames.forEach((game) => {
        const card = document.createElement("article");
        card.className = `game-setting-card ${game.enabled ? "enabled" : "disabled"}`;
        card.dataset.game = game.game_type;
        card.dataset.category = cat;

        const header = document.createElement("header");
        const headLeft = document.createElement("div");
        headLeft.className = "game-setting-head";

        const badge = document.createElement("span");
        badge.className = `game-badge cat-${cat} game-${game.game_type}`;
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
          createText("span", game.game_type, "game-id-tag"),
          modelTag,
        );
        identity.append(titleRow);
        identity.append(createText("p", game.description || gameMeta[game.game_type]?.summary || ""));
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
    });

    if (settingsSearchInput && gameSettings.length > 0) {
      settingsSearchInput.placeholder = `搜索 ${gameSettings.length} 款游戏（中文名 / ID / 分类 / 别名标签）…`;
    }
    if (modelsSearchInput && gameSettings.length > 0) {
      modelsSearchInput.placeholder = `搜索 ${gameSettings.length} 款游戏、ID、别名或模型名…`;
    }

    document.getElementById("settingsNotice").textContent = data.notice || "";
    savedSettingsSnapshot = snapshotCurrentSettings();
    updateSettingsDirtyState();
    updateDirectorySummaryCounts();
    applySettingsVisibility({ animate: animate && (target === "settings" || target === "all") });
    icons();
  }

  function updateSettingsFilterCounts() {
    const counts = {
      all: gameSettings.length,
      chess: 0,
      duel: 0,
      cards: 0,
      party: 0,
      arcade: 0,
      coop: 0,
      economy: 0,
      deduction: 0,
    };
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
    const visibleByCategory = {};
    const totalByCategory = {};

    grid.querySelectorAll(".game-setting-card").forEach((card) => {
      const gameType = card.dataset.game || "";
      const category = gameCategory(gameType);
      totalByCategory[category] = (totalByCategory[category] || 0) + 1;
      const game = gameSettings.find((item) => item.game_type === gameType);
      const matchesCategory = activeSettingsFilter === "all" || category === activeSettingsFilter;
      const haystack = [
        gameType,
        game?.label || "",
        game?.description || "",
        gameSearchTerms(gameType),
        ...(game?.fields || []).map((f) => `${f.label || ""} ${f.hint || ""}`),
      ].join(" ").toLowerCase();
      const matchesQuery = !query || haystack.includes(query);
      const visible = matchesCategory && matchesQuery;
      card.hidden = !visible;
      if (visible) {
        visibleByCategory[category] = (visibleByCategory[category] || 0) + 1;
        if (animate && shouldAnimate()) {
          card.classList.remove("is-card-enter");
          for (let i = 1; i <= 13; i += 1) card.classList.remove(`stagger-${i}`);
          void card.offsetWidth;
          applyCardStagger(card, visibleCount);
        }
        visibleCount += 1;
      }
    });

    grid.querySelectorAll(".game-category-heading").forEach((heading) => {
      const cat = heading.dataset.categoryHeading || "";
      const vis = visibleByCategory[cat] || 0;
      const tot = totalByCategory[cat] || 0;
      heading.hidden = vis === 0;
      const countEl = heading.querySelector("[data-category-heading-count]");
      if (countEl) {
        countEl.textContent = query ? `命中 ${vis} / ${tot} 款` : `${vis} 款`;
      }
    });

    grid.hidden = visibleCount === 0;
    grid.classList.toggle("single-card", visibleCount === 1);
    if (settingsFilterEmpty) {
      settingsFilterEmpty.hidden = visibleCount > 0 || gameSettings.length === 0;
    }
  }

  function highlightLuckyCard(card) {
    if (!card) return;
    window.clearTimeout(luckyHighlightTimer);
    document.querySelectorAll("#gameSettingsGrid .game-setting-card.is-lucky-highlight").forEach((el) => {
      el.classList.remove("is-lucky-highlight");
    });
    void card.offsetWidth;
    card.classList.add("is-lucky-highlight");
    card.scrollIntoView({
      behavior: shouldAnimate() ? "smooth" : "auto",
      block: "center",
    });
    luckyHighlightTimer = window.setTimeout(() => {
      card.classList.remove("is-lucky-highlight");
    }, 4800);
  }

  function renderLuckyPickBanner(game, card, isEnabled) {
    const banner = document.getElementById("settingsLuckyBanner");
    if (!banner || !game) return;
    const cat = gameCategory(game.game_type);
    const meta = gameMeta[game.game_type] || {};
    const label = game.label || meta.label || game.game_type;
    const summary = game.description || meta.summary || "点击下方按钮即可快速定位配置或复制开房指令。";
    const launchCmd = `/game ${label}`;

    const left = document.createElement("div");
    left.className = "lucky-pick-main";

    const badge = document.createElement("span");
    badge.className = `game-badge cat-${cat} game-${game.game_type}`;
    badge.setAttribute("aria-hidden", "true");
    setIconContent(badge, gameIcon(game.game_type));

    const copy = document.createElement("div");
    copy.className = "lucky-pick-copy";
    const headRow = document.createElement("div");
    headRow.className = "lucky-pick-head-row";
    headRow.append(
      createText("span", "🎲 手气不错 · 随机推荐", "lucky-pick-kicker"),
      createText("strong", label, "lucky-pick-title"),
      createText("span", gameCategoryLabel(game.game_type), "game-category-tag"),
      createText("span", isEnabled ? "已开放" : "当前已关闭", isEnabled ? "cg-pill is-accent" : "cg-pill is-gold"),
    );

    const desc = createText("p", summary, "lucky-pick-desc");
    const hintRow = document.createElement("div");
    hintRow.className = "lucky-pick-hints";
    hintRow.appendChild(makeChip(`聊天快捷开房：${launchCmd}`));
    if (Array.isArray(meta.tags) && meta.tags.length > 0) {
      meta.tags.slice(0, 3).forEach((t) => hintRow.appendChild(makeChip(t)));
    }
    copy.append(headRow, desc, hintRow);
    left.append(badge, copy);

    const actions = document.createElement("div");
    actions.className = "lucky-pick-actions";

    if (!isEnabled && card) {
      actions.appendChild(
        makeCgButton("一键开启", "check", "primary-button compact btn-shimmer", () => {
          const toggleInput = card.querySelector('[data-setting="enabled"]');
          if (toggleInput && !toggleInput.checked) {
            toggleInput.checked = true;
            toggleInput.dispatchEvent(new Event("change"));
            renderLuckyPickBanner(game, card, true);
            showToast(`已勾选开启「${label}」，记得点击右上角「保存配置」生效`, "success");
          }
        }),
      );
    }

    actions.append(
      makeCgButton("复制开房指令", "copy", "secondary-button compact", () => {
        copyText(launchCmd, `已复制开房指令：${launchCmd}`);
      }),
      makeCgButton("定位卡片", "compass", "secondary-button compact", () => {
        highlightLuckyCard(card);
      }),
      makeCgButton("再换一个", "dices", "secondary-button compact btn-shimmer", () => {
        pickLuckySettingsGame();
      }),
    );

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "icon-button lucky-close-btn";
    closeBtn.title = "关闭推荐条";
    closeBtn.setAttribute("aria-label", "关闭推荐条");
    closeBtn.appendChild(createLucideIcon("x"));
    closeBtn.addEventListener("click", () => {
      banner.hidden = true;
    });
    actions.appendChild(closeBtn);

    banner.replaceChildren(left, actions);
    banner.hidden = false;
    icons();
  }

  function pickLuckySettingsGame() {
    const grid = document.getElementById("gameSettingsGrid");
    if (!grid) return;
    const visibleCards = [...grid.querySelectorAll(".game-setting-card")].filter((c) => !c.hidden);
    if (!visibleCards.length) {
      showToast("当前筛选范围内没有可推荐的游戏，请清空搜索或切换分类", "info");
      return;
    }
    const enabledCards = visibleCards.filter((c) => Boolean(c.querySelector('[data-setting="enabled"]')?.checked));
    let pool = enabledCards.length > 0 ? enabledCards : visibleCards;
    if (pool.length > 1 && lastLuckyGameType) {
      const nonRepeat = pool.filter((c) => c.dataset.game !== lastLuckyGameType);
      if (nonRepeat.length > 0) pool = nonRepeat;
    }
    const chosenCard = pool[Math.floor(Math.random() * pool.length)];
    const gameType = chosenCard?.dataset.game || "";
    const game = gameSettings.find((g) => g.game_type === gameType);
    if (!chosenCard || !game) return;
    lastLuckyGameType = gameType;
    const isEnabled = Boolean(chosenCard.querySelector('[data-setting="enabled"]')?.checked);
    renderLuckyPickBanner(game, chosenCard, isEnabled);
    highlightLuckyCard(chosenCard);
    showToast(
      isEnabled
        ? `🎲 为你推荐「${game.label}」（发送 /game ${game.label} 即可开房）`
        : `🎲 当前筛选下全部游戏已关闭，已为你定位「${game.label}」，可一键开启`,
      "success",
    );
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
  // CHAT-NATIVE GAMES TAB (7-GAME SUITE & PRIVATE-CHAT SCOPING WORKBENCH)
  // =========================================================================
  let chatGamesSnapshot = null;
  let activeChatGameId = "surprise_box";
  let editingPoolId = "";
  let poolScopeController = null;
  let cgItemDialogCtx = null;
  let jsonDialogMode = "export";
  let sealRowCounter = 0;
  const cgConvPickerMemory = {};

  function unwrapChatGamesSnapshot(raw) {
    if (!raw || typeof raw !== "object") return null;
    if (raw.snapshot && typeof raw.snapshot === "object") return raw.snapshot;
    return raw;
  }

  function getCatalogList(snap) {
    if (Array.isArray(snap?.catalog)) return snap.catalog;
    if (Array.isArray(snap?.games)) return snap.games;
    return [];
  }

  function getGameDetail(snap, gameId) {
    const gamesObj = snap?.games && !Array.isArray(snap.games) ? snap.games : {};
    if (gamesObj[gameId] && typeof gamesObj[gameId] === "object") return gamesObj[gameId];
    if (gameId === "surprise_box" && snap?.surprise_box && typeof snap.surprise_box === "object") {
      return snap.surprise_box;
    }
    return {};
  }

  function getRecentConversations(snap) {
    if (Array.isArray(snap?.recent_conversations)) return snap.recent_conversations;
    if (Array.isArray(snap?.conversations)) return snap.conversations;
    return [];
  }

  function getPrivateConversations(snap) {
    if (Array.isArray(snap?.private_conversations)) return snap.private_conversations;
    return getRecentConversations(snap).filter((c) => c && c.scope === "private");
  }

  function formatCgTime(epochSeconds) {
    const ts = Number(epochSeconds);
    if (!Number.isFinite(ts) || ts <= 0) return "";
    const d = new Date(ts * 1000);
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function makeChip(text, extraClass) {
    const span = document.createElement("span");
    span.className = extraClass ? `service-meta-pill ${extraClass}` : "service-meta-pill";
    span.textContent = text;
    return span;
  }

  function makeCgPill(text, variant = "") {
    const span = document.createElement("span");
    span.className = variant ? `cg-pill is-${variant}` : "cg-pill";
    span.textContent = text;
    return span;
  }

  function makeCgField(labelText, controlEl, hintText = "") {
    const label = document.createElement("label");
    label.className = "dialog-field";
    const span = document.createElement("span");
    span.textContent = labelText;
    label.append(span, controlEl);
    if (hintText) {
      const hint = document.createElement("small");
      hint.className = "field-hint";
      hint.textContent = hintText;
      label.appendChild(hint);
    }
    return label;
  }

  function makeCgToggle(labelText, checked = true) {
    const label = document.createElement("label");
    label.className = "cg-toggle-item";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = Boolean(checked);
    const span = document.createElement("span");
    span.textContent = labelText;
    label.append(input, span);
    return { label, input };
  }

  function makeCgButton(text, iconName, className, onClick) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = className;
    if (iconName) {
      btn.appendChild(createLucideIcon(iconName));
    }
    if (text) {
      btn.appendChild(createText("span", text));
    }
    if (typeof onClick === "function") {
      btn.addEventListener("click", onClick);
    }
    return btn;
  }

  function normalizeTargetTokens(raw) {
    if (!raw) return [];
    const list = Array.isArray(raw) ? raw : String(raw).split(/[,，;；\r\n]+/);
    const out = [];
    const seen = new Set();
    list.forEach((item) => {
      const clean = String(item || "").trim();
      if (!clean || seen.has(clean)) return;
      seen.add(clean);
      out.push(clean);
    });
    return out;
  }

  function privateConvMatchKeys(conv) {
    const keys = new Set();
    const rawVals = [conv?.conversation_key, conv?.session_id, conv?.sender_id];
    const sid = String(conv?.session_id || "").trim();
    if (sid.includes(":")) {
      rawVals.push(sid.split(":").pop());
    }
    rawVals.forEach((val) => {
      const clean = String(val || "").trim();
      if (!clean) return;
      keys.add(clean);
      if (clean.startsWith("session:")) {
        const stripped = clean.slice("session:".length).trim();
        if (stripped) keys.add(stripped);
      }
    });
    return keys;
  }

  function resolvePrivateTargetLabel(target, privateConvs) {
    const clean = String(target || "").trim();
    if (!clean) return "";
    const stripped = clean.startsWith("session:") ? clean.slice("session:".length).trim() : clean;
    for (const conv of privateConvs) {
      const keys = privateConvMatchKeys(conv);
      if (keys.has(clean) || (stripped && keys.has(stripped))) {
        return conv.label || `私聊 · ${conv.sender_name || conv.sender_id || conv.session_id}`;
      }
    }
    return clean;
  }

  function makeScopeBadge(privateTargets, privateConvs, entryScopedCount = 0) {
    const targets = normalizeTargetTokens(privateTargets);
    const badge = document.createElement("span");
    if (targets.length > 0) {
      badge.className = "cg-scope-badge is-private";
      badge.append(createLucideIcon("lock"), createText("span", `仅指定私聊 (${targets.length})`));
      const labels = targets.map((t) => resolvePrivateTargetLabel(t, privateConvs));
      badge.title = `仅在以下私聊生效：${labels.join("、")}`;
    } else if (entryScopedCount > 0) {
      badge.className = "cg-scope-badge is-mixed";
      badge.append(createLucideIcon("globe"), createText("span", `全局生效 · 含 ${entryScopedCount} 条私聊专属`));
      badge.title = `盒池全局可见，其中 ${entryScopedCount} 条内容仅在指定私聊生效`;
    } else {
      badge.className = "cg-scope-badge is-global";
      badge.append(createLucideIcon("globe"), createText("span", "全局生效"));
      badge.title = "在所有已开放的群聊与私聊中均可生效";
    }
    return badge;
  }

  function createPrivateScopePicker(initialTargets = [], privateConvs = []) {
    const existing = normalizeTargetTokens(initialTargets);
    let mode = existing.length > 0 ? "private" : "global";

    const wrap = document.createElement("fieldset");
    wrap.className = "cg-scope-picker";

    const head = document.createElement("div");
    head.className = "cg-scope-picker-head";
    const title = document.createElement("span");
    title.className = "cg-scope-picker-title";
    title.textContent = "生效范围（全局 / 仅指定私聊）";
    const statusHint = document.createElement("span");
    statusHint.className = "field-hint";
    head.append(title, statusHint);

    const modesRow = document.createElement("div");
    modesRow.className = "cg-scope-modes";
    const globalBtn = makeCgButton("全局生效（所有已开放会话）", "globe", "cg-scope-mode-btn", null);
    const privateBtn = makeCgButton("仅对指定私聊生效", "lock", "cg-scope-mode-btn", null);
    modesRow.append(globalBtn, privateBtn);

    const privateBody = document.createElement("div");
    privateBody.className = "cg-scope-private-body";

    const matchedTargets = new Set();
    const checkboxes = [];

    if (privateConvs.length > 0) {
      const chipsLabel = document.createElement("span");
      chipsLabel.className = "cg-sub-label";
      chipsLabel.textContent = "勾选已知私聊会话（绝不泄露到群聊或其他私聊）";
      const chipsWrap = document.createElement("div");
      chipsWrap.className = "cg-private-chips";

      privateConvs.forEach((conv) => {
        const value = conv.conversation_key || conv.session_id || conv.sender_id || "";
        if (!value) return;
        const matchKeys = privateConvMatchKeys(conv);
        let isInitiallyChecked = false;
        existing.forEach((t) => {
          const stripped = t.startsWith("session:") ? t.slice("session:".length).trim() : t;
          if (matchKeys.has(t) || (stripped && matchKeys.has(stripped))) {
            isInitiallyChecked = true;
            matchedTargets.add(t);
          }
        });

        const chip = document.createElement("label");
        chip.className = isInitiallyChecked ? "cg-private-chip is-selected" : "cg-private-chip";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.value = value;
        cb.checked = isInitiallyChecked;
        cb.addEventListener("change", () => {
          chip.classList.toggle("is-selected", cb.checked);
        });
        const labelText = conv.label || `私聊 · ${conv.sender_name || conv.sender_id || conv.session_id}`;
        chip.append(cb, createText("span", labelText));
        chipsWrap.appendChild(chip);
        checkboxes.push(cb);
      });
      privateBody.append(chipsLabel, chipsWrap);
    } else {
      const note = document.createElement("span");
      note.className = "field-hint";
      note.textContent = "暂未记录近期私聊会话；可直接在下方输入私聊会话 ID 或用户 ID，私聊触发一次后也会自动出现在这里。";
      privateBody.appendChild(note);
    }

    const unmatched = existing.filter((t) => !matchedTargets.has(t));
    const manualInput = document.createElement("textarea");
    manualInput.className = "cg-textarea cg-mono";
    manualInput.rows = 2;
    manualInput.placeholder = "例如：10001, aiocqhttp:FriendMessage:10001（逗号或换行分隔）";
    manualInput.value = unmatched.join("\n");
    privateBody.appendChild(
      makeCgField(
        "补充私聊会话 ID 或用户 ID（逗号/换行分隔，可选）",
        manualInput,
        "支持填完整会话 ID（unified_msg_origin）或纯 QQ / 用户 ID；仅匹配对应私聊，绝不出现在群聊中。",
      ),
    );

    const syncMode = () => {
      const isPrivate = mode === "private";
      globalBtn.classList.toggle("is-active", !isPrivate);
      privateBtn.classList.toggle("is-active", isPrivate);
      globalBtn.setAttribute("aria-pressed", String(!isPrivate));
      privateBtn.setAttribute("aria-pressed", String(isPrivate));
      privateBody.hidden = !isPrivate;
      statusHint.textContent = isPrivate ? "严格私聊隔离" : "群聊与私聊均可见";
    };

    globalBtn.addEventListener("click", () => {
      mode = "global";
      syncMode();
    });
    privateBtn.addEventListener("click", () => {
      mode = "private";
      syncMode();
    });
    syncMode();

    wrap.append(head, modesRow, privateBody);

    return {
      element: wrap,
      readTargets() {
        if (mode !== "private") {
          return { ok: true, targets: [] };
        }
        const selected = checkboxes.filter((cb) => cb.checked).map((cb) => cb.value);
        const manual = normalizeTargetTokens(manualInput.value);
        const merged = normalizeTargetTokens([...selected, ...manual]);
        if (merged.length === 0) {
          return {
            ok: false,
            error: "已选择「仅对指定私聊生效」，请至少勾选 1 个私聊会话或在下方填入私聊 ID / 用户 ID",
          };
        }
        return { ok: true, targets: merged };
      },
    };
  }

  function createConversationPicker(pickerKey, recentConvs = []) {
    const wrap = document.createElement("div");
    wrap.className = "cg-conv-picker";

    const convSelect = document.createElement("select");
    recentConvs.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.conversation_key || "";
      opt.textContent = c.label || c.session_id || c.conversation_key;
      convSelect.appendChild(opt);
    });
    const manualOpt = document.createElement("option");
    manualOpt.value = "__manual__";
    manualOpt.textContent = "手动输入目标会话 ID / 群号…";
    convSelect.appendChild(manualOpt);

    const remembered = cgConvPickerMemory[pickerKey];
    if (remembered && [...convSelect.options].some((o) => o.value === remembered)) {
      convSelect.value = remembered;
    } else {
      convSelect.value = recentConvs.length > 0 ? convSelect.options[0].value : "__manual__";
    }

    const manualGrid = document.createElement("div");
    manualGrid.className = "cg-manual-fields";
    manualGrid.hidden = convSelect.value !== "__manual__";

    const scopeSelect = document.createElement("select");
    [
      ["private", "私聊"],
      ["group", "群聊"],
    ].forEach(([val, txt]) => {
      const o = document.createElement("option");
      o.value = val;
      o.textContent = txt;
      scopeSelect.appendChild(o);
    });

    const sessionInput = document.createElement("input");
    sessionInput.type = "text";
    sessionInput.placeholder = "如 aiocqhttp:FriendMessage:123456";

    const platformInput = document.createElement("input");
    platformInput.type = "text";
    platformInput.placeholder = "如 aiocqhttp";

    const groupInput = document.createElement("input");
    groupInput.type = "text";
    groupInput.placeholder = "如 20001";

    manualGrid.append(
      makeCgField("会话类型", scopeSelect),
      makeCgField("会话 ID（unified_msg_origin）", sessionInput),
      makeCgField("平台 ID（群聊建议填写）", platformInput),
      makeCgField("群号（群聊填写）", groupInput),
    );

    convSelect.addEventListener("change", () => {
      cgConvPickerMemory[pickerKey] = convSelect.value;
      manualGrid.hidden = convSelect.value !== "__manual__";
    });

    wrap.append(makeCgField("目标会话", convSelect), manualGrid);

    return {
      element: wrap,
      readTarget() {
        if (convSelect.value !== "__manual__") {
          const found = recentConvs.find((c) => c.conversation_key === convSelect.value);
          if (found) {
            return {
              conversation_key: found.conversation_key || "",
              session_id: found.session_id || "",
              platform: found.platform || "",
              group_id: found.group_id || "",
              scope: found.scope || "private",
            };
          }
        }
        return {
          scope: scopeSelect.value || "private",
          session_id: sessionInput.value.trim(),
          platform: platformInput.value.trim(),
          group_id: groupInput.value.trim(),
        };
      },
    };
  }

  function summarizeChatGameStats(game, detail) {
    const gid = game?.game_id || "";
    const st = detail?.stats || game?.stats || {};
    if (gid === "surprise_box") {
      return `拆盒 ${st.total_opened || 0} · 活跃暗箱 ${st.active_batches || 0} · 自定义池 ${st.custom_pools || 0}`;
    }
    if (gid === "taboo_trap") {
      return `局数 ${st.total_rounds || 0} · 引爆 ${st.total_detonations || 0} · 进行中 ${st.active_rounds || 0}`;
    }
    if (gid === "coupon_pouch") {
      return `抽券 ${st.total_draws || 0} · 兑现 ${st.total_redeemed || 0} · 未兑 ${st.unredeemed_items || 0}`;
    }
    if (gid === "daily_fortune") {
      return `求签 ${st.total_draws || 0} · 合签 ${st.total_duo_draws || 0} · 打卡 ${st.total_quests_completed || 0}`;
    }
    if (gid === "telepathy_sync") {
      return `开牌 ${st.total_revealed || 0} · 命中 ${st.total_matched || 0} · 进行中 ${st.active_rounds || 0}`;
    }
    if (gid === "fate_dice") {
      return `投骰 ${st.total_rolls || 0} · 剧情卡 ${st.events_drawn || 0} · 大成功 ${st.crit_successes || 0}`;
    }
    if (gid === "secret_capsule") {
      return `已封存 ${st.active_sealed || 0} · 累计解锁 ${st.total_unlocked || 0}`;
    }
    if (gid === "number_bomb") {
      return `开局 ${st.total_rounds || 0} · 踩雷 ${st.total_booms || 0} · 进行中 ${st.active_rounds || 0} · 自定义卡 ${st.custom_cards || 0}`;
    }
    if (gid === "would_you_rather") {
      return `开牌 ${st.total_revealed || 0} · 默契 ${st.global_match_rate || 0}% · 进行中 ${st.active_rounds || 0} · 自定义 ${st.custom_dilemmas || 0}`;
    }
    if (gid === "idiom_relay") {
      return `对局 ${st.total_matches || 0} · 最高连击 ${st.best_streak || 0} · 进行中 ${st.active_rounds || 0} · 自定义 ${st.custom_items || 0}`;
    }
    if (gid === "story_relay") {
      return `故事 ${st.total_started || 0} · 完结归档 ${st.total_archives || 0} · 进行中 ${st.active_stories || 0} · 自定义 ${st.custom_items || 0}`;
    }
    if (gid === "emoji_charades") {
      return `开局 ${st.total_rounds || 0} · 猜中 ${st.total_solved || 0} · 进行中 ${st.active_rounds || 0} · 自定义 ${st.custom_puzzles || 0}`;
    }
    if (gid === "daily_quest") {
      return `打卡 ${st.total_completed || 0} · 兑换 ${st.total_redeemed || 0} · 悬赏 ${st.custom_quests || 0} · 奖励 ${st.custom_rewards || 0}`;
    }
    return game?.tagline || "";
  }

  function renderChatGamesSnapshot(rawData) {
    const data = unwrapChatGamesSnapshot(rawData);
    if (!data) return;
    chatGamesSnapshot = data;
    if (Array.isArray(data.available_providers) && data.available_providers.length) {
      availableProviders = data.available_providers;
    }

    const catalog = getCatalogList(data);
    const recentConvs = getRecentConversations(data);
    const privateConvs = getPrivateConversations(data);

    if (catalog.length > 0 && !catalog.some((g) => g.game_id === activeChatGameId)) {
      activeChatGameId = catalog[0].game_id;
    }

    const totalGames = Number.isFinite(Number(data.total_count)) ? Number(data.total_count) : catalog.length;
    const enabledGames = Number.isFinite(Number(data.enabled_count))
      ? Number(data.enabled_count)
      : catalog.filter((g) => g.enabled).length;

    const box = getGameDetail(data, "surprise_box");
    const taboo = getGameDetail(data, "taboo_trap");
    const coupon = getGameDetail(data, "coupon_pouch");
    const fortune = getGameDetail(data, "daily_fortune");
    const telepathy = getGameDetail(data, "telepathy_sync");
    const fate = getGameDetail(data, "fate_dice");
    const capsule = getGameDetail(data, "secret_capsule");
    const numberBomb = getGameDetail(data, "number_bomb");
    const wyr = getGameDetail(data, "would_you_rather");
    const idiomRelay = getGameDetail(data, "idiom_relay");
    const storyRelay = getGameDetail(data, "story_relay");
    const emojiCharades = getGameDetail(data, "emoji_charades");
    const dailyQuest = getGameDetail(data, "daily_quest");

    const boxSt = box.stats || {};
    const tabooSt = taboo.stats || {};
    const couponSt = coupon.stats || {};
    const fortuneSt = fortune.stats || {};
    const telepathySt = telepathy.stats || {};
    const fateSt = fate.stats || {};
    const capsuleSt = capsule.stats || {};
    const nbSt = numberBomb.stats || {};
    const wyrSt = wyr.stats || {};
    const idiomSt = idiomRelay.stats || {};
    const storySt = storyRelay.stats || {};
    const emojiSt = emojiCharades.stats || {};
    const dqSt = dailyQuest.stats || {};

    const v20Interactions =
      (nbSt.total_rounds || 0)
      + (wyrSt.total_rounds || 0)
      + (idiomSt.total_matches || 0)
      + (storySt.total_started || 0)
      + (emojiSt.total_rounds || 0)
      + (dqSt.total_completed || 0);

    const totalInteractions =
      (boxSt.total_opened || 0)
      + (tabooSt.total_rounds || 0)
      + (couponSt.total_draws || 0)
      + (fortuneSt.total_draws || 0)
      + (telepathySt.total_rounds || 0)
      + (fateSt.total_rolls || 0)
      + (capsuleSt.total_sealed || 0)
      + v20Interactions;

    const v20Active =
      (nbSt.active_rounds || 0)
      + (wyrSt.active_rounds || 0)
      + (idiomSt.active_rounds || 0)
      + (storySt.active_stories || 0)
      + (emojiSt.active_rounds || 0);

    const activeTotal =
      (boxSt.active_batches || 0)
      + (tabooSt.active_rounds || 0)
      + (telepathySt.active_rounds || 0)
      + (capsuleSt.active_sealed || 0)
      + v20Active;

    const v20CustomTotal =
      (nbSt.custom_cards || 0)
      + (wyrSt.custom_dilemmas || 0)
      + (idiomSt.custom_items || 0)
      + (storySt.custom_items || 0)
      + (emojiSt.custom_puzzles || 0)
      + (dqSt.custom_quests || 0)
      + (dqSt.custom_rewards || 0);

    const customTotal =
      (boxSt.custom_pools || 0)
      + (tabooSt.custom_words || 0)
      + (tabooSt.custom_penalties || 0)
      + (couponSt.custom_coupons || 0)
      + (fortuneSt.custom_slips || 0)
      + (telepathySt.custom_prompts || 0)
      + (fateSt.custom_events || 0)
      + v20CustomTotal;

    const tabCg = document.getElementById("tabChatGamesCount");
    if (tabCg) tabCg.textContent = `${enabledGames}/${totalGames}`;
    const pill = document.getElementById("cgSummaryPill");
    if (pill) pill.textContent = `${totalGames} 个已注册玩法 · ${enabledGames} 个启用 · ${privateConvs.length} 个近期私聊`;
    updateDirectorySummaryCounts();

    const setText = (id, value) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(value);
    };
    setText("cgRegisteredCount", totalGames);
    setText("cgEnabledGamesSub", `${enabledGames} 个启用`);
    setText("cgOpenedCount", totalInteractions);
    setText(
      "cgSecretSub",
      `盲盒 ${boxSt.total_opened || 0} · 抽券 ${couponSt.total_draws || 0} · 奇遇签 ${fortuneSt.total_draws || 0} · 炸弹/接龙/悬赏 ${v20Interactions}`,
    );
    setText("cgBotPickedCount", activeTotal);
    setText(
      "cgUserSealedSub",
      `暗箱 ${boxSt.active_batches || 0} · 禁词 ${tabooSt.active_rounds || 0} · 盲答 ${(telepathySt.active_rounds || 0) + (wyrSt.active_rounds || 0)} · 接龙/猜词/胶囊 ${(idiomSt.active_rounds || 0) + (storySt.active_stories || 0) + (emojiSt.active_rounds || 0) + (nbSt.active_rounds || 0) + (capsuleSt.active_sealed || 0)}`,
    );
    setText("cgPoolCount", customTotal);
    setText(
      "cgPoolSplitSub",
      `盒池 ${boxSt.custom_pools || 0} · 经典词条 ${(tabooSt.custom_words || 0) + (tabooSt.custom_penalties || 0) + (couponSt.custom_coupons || 0) + (fortuneSt.custom_slips || 0) + (telepathySt.custom_prompts || 0) + (fateSt.custom_events || 0)} · v20 创意库 ${v20CustomTotal}`,
    );

    // 1. 7-Game Interactive Catalog Grid
    const catalogGrid = document.getElementById("cgCatalogGrid");
    if (catalogGrid) {
      const nodes = catalog.map((g) => {
        const detail = getGameDetail(data, g.game_id);
        const isSelected = g.game_id === activeChatGameId;
        const card = document.createElement("button");
        card.type = "button";
        card.className = [
          "cg-game-card",
          isSelected ? "is-active" : "",
          g.enabled ? "" : "is-disabled",
        ].filter(Boolean).join(" ");
        card.dataset.cgGame = g.game_id;
        card.setAttribute("role", "tab");
        card.setAttribute("aria-selected", String(isSelected));
        card.setAttribute("aria-pressed", String(isSelected));

        const top = document.createElement("div");
        top.className = "cg-game-card-top";
        const titleWrap = document.createElement("div");
        titleWrap.className = "cg-game-title-wrap";
        const iconWrap = document.createElement("span");
        iconWrap.className = isSelected ? "engine-icon icon-gold" : "engine-icon icon-jade";
        iconWrap.setAttribute("aria-hidden", "true");
        iconWrap.appendChild(createLucideIcon(g.icon || "gift"));

        const copy = document.createElement("div");
        copy.className = "cg-game-title-copy";
        const strong = document.createElement("strong");
        strong.textContent = g.name || g.game_id;
        const tag = document.createElement("span");
        tag.className = "cg-game-tagline";
        tag.textContent = g.tagline || "";
        copy.append(strong, tag);
        titleWrap.append(iconWrap, copy);

        const badge = document.createElement("span");
        badge.className = g.enabled ? "service-badge online" : "service-badge";
        badge.textContent = g.enabled ? "已启用" : "已关闭";
        top.append(titleWrap, badge);

        const statsLine = document.createElement("div");
        statsLine.className = "cg-game-stats-line";
        statsLine.textContent = summarizeChatGameStats(g, detail);

        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        const cmds = Array.isArray(g.commands) ? g.commands.slice(0, 2) : [];
        cmds.forEach((cmd) => chips.appendChild(makeChip(cmd)));
        if (isSelected) {
          chips.appendChild(makeCgPill("当前工作台", "gold"));
        }

        card.append(top, statsLine, chips);
        card.addEventListener("click", () => {
          if (activeChatGameId === g.game_id) return;
          activeChatGameId = g.game_id;
          renderChatGamesSnapshot(chatGamesSnapshot);
        });
        return card;
      });
      catalogGrid.replaceChildren(...nodes);
    }

    // 2. Render active game workbench
    renderActiveChatGameWorkbench(data, catalog, recentConvs, privateConvs);
    icons();
  }

  function renderActiveChatGameWorkbench(data, catalog, recentConvs, privateConvs) {
    const activeMeta = catalog.find((g) => g.game_id === activeChatGameId);
    const hintEl = document.getElementById("cgActiveGameHint");
    if (hintEl && activeMeta) {
      hintEl.textContent = `当前：${activeMeta.name || activeChatGameId}`;
    }

    const boxWrap = document.getElementById("cgWorkbenchSurpriseBox");
    const dynWrap = document.getElementById("cgDynamicWorkbench");
    const importBtn = document.getElementById("cgImportPoolsBtn");
    const exportBtn = document.getElementById("cgExportPoolsBtn");

    const isBox = activeChatGameId === "surprise_box";
    if (boxWrap) boxWrap.hidden = !isBox;
    if (dynWrap) dynWrap.hidden = isBox;
    if (importBtn) importBtn.hidden = !isBox;
    if (exportBtn) exportBtn.hidden = !isBox;

    if (isBox) {
      renderSurpriseBoxWorkbench(getGameDetail(data, "surprise_box"), recentConvs, privateConvs);
      return;
    }

    if (!dynWrap) return;
    const detail = getGameDetail(data, activeChatGameId);
    if (activeChatGameId === "taboo_trap") {
      renderTabooWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "coupon_pouch") {
      renderCouponWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "daily_fortune") {
      renderFortuneWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "telepathy_sync") {
      renderTelepathyWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "fate_dice") {
      renderFateWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "secret_capsule") {
      renderCapsuleWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "number_bomb") {
      renderNumberBombWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "would_you_rather") {
      renderWouldYouRatherWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "idiom_relay") {
      renderIdiomRelayWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "story_relay") {
      renderStoryRelayWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "emoji_charades") {
      renderEmojiCharadesWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else if (activeChatGameId === "daily_quest") {
      renderDailyQuestWorkbench(dynWrap, activeMeta, detail, recentConvs, privateConvs);
    } else {
      const empty = document.createElement("p");
      empty.className = "cg-empty-note";
      empty.textContent = "该玩法暂无专属配置面板。";
      dynWrap.replaceChildren(empty);
    }
  }

  function buildGameConfigCard(gameId, gameName, config, extraOptions = []) {
    const cfg = config || {};
    const card = document.createElement("section");
    card.className = "panel-card cg-section-card";
    card.setAttribute("aria-label", `${gameName}基础配置`);

    const head = document.createElement("div");
    head.className = "cg-card-head";
    const titleBox = document.createElement("div");
    titleBox.append(
      createText("span", `${gameName} · 即时热生效`, "eyebrow"),
      createText("h3", "基础规则与触发开关"),
    );

    const enabledToggle = makeCgToggle(`启用「${gameName}」`, cfg.enabled !== false);
    const groupToggle = makeCgToggle("允许在群聊触发（兼容 unique_session）", cfg.allow_group !== false);
    const privateToggle = makeCgToggle("允许在私聊触发", cfg.allow_private !== false);

    const extraToggles = {};
    const togglesWrap = document.createElement("div");
    togglesWrap.className = "cg-config-toggles";
    togglesWrap.append(enabledToggle.label, groupToggle.label, privateToggle.label);

    extraOptions.forEach((opt) => {
      const t = makeCgToggle(opt.label, Boolean(opt.checked));
      extraToggles[opt.key] = t.input;
      togglesWrap.appendChild(t.label);
    });

    const saveBtn = makeCgButton(`保存${gameName}配置`, "save", "primary-button btn-shimmer", async () => {
      const flatPayload = {
        [`${gameId}_enabled`]: Boolean(enabledToggle.input.checked),
        [`${gameId}_allow_group`]: Boolean(groupToggle.input.checked),
        [`${gameId}_allow_private`]: Boolean(privateToggle.input.checked),
      };
      Object.entries(extraToggles).forEach(([k, inputEl]) => {
        flatPayload[k] = Boolean(inputEl.checked);
      });
      await saveChatGameConfigPayload(flatPayload, saveBtn, `${gameName}配置已保存并热生效`);
    });

    head.append(titleBox, saveBtn);
    card.append(head, togglesWrap);
    return card;
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 1: SURPRISE BOX (双向惊喜盲盒)
  // -------------------------------------------------------------------------
  function renderSurpriseBoxWorkbench(box, recentConvs, privateConvs) {
    const cfg = box.config || {};
    const pools = Array.isArray(box.pools) ? box.pools : [];
    const batches = Array.isArray(box.active_batches) ? box.active_batches : [];

    const setChecked = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.checked = Boolean(val);
    };
    setChecked("cgEnabled", cfg.enabled !== false);
    setChecked("cgAllowGroup", cfg.allow_group !== false);
    setChecked("cgAllowPrivate", cfg.allow_private !== false);
    setChecked("cgAllowPeek", cfg.allow_peek !== false);
    setChecked("cgAllowInstantTheme", cfg.allow_instant_theme !== false);
    setChecked("cgInstantAllowGroup", cfg.instant_allow_group !== false);
    const countEl = document.getElementById("cgDefaultCount");
    if (countEl && Number.isFinite(Number(cfg.default_box_count))) {
      countEl.value = String(cfg.default_box_count);
    }
    const secretEl = document.getElementById("cgSecretRate");
    if (secretEl && Number.isFinite(Number(cfg.secret_rate))) {
      secretEl.value = String(cfg.secret_rate);
    }

    // Conversation selector for private sealing
    const convSelect = document.getElementById("cgSealConvSelect");
    if (convSelect) {
      const prevVal = convSelect.value;
      const opts = [];
      recentConvs.forEach((c) => {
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
        convSelect.value = recentConvs.length > 0 ? convSelect.options[0].value : "__manual__";
      }
      const manualWrap = document.getElementById("cgSealManualFields");
      if (manualWrap) manualWrap.hidden = convSelect.value !== "__manual__";
    }

    const sealRowsEl = document.getElementById("cgSealRows");
    if (sealRowsEl && sealRowsEl.children.length === 0) {
      addSealRow("星轨蓝方盒", "");
      addSealRow("丝绒红礼盒", "");
      addSealRow("神秘小铁罐", "");
    }

    // Active sealed batches list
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
          const clearBtn = makeCgButton("清空", "", "secondary-button compact danger-ghost", () => {
            runChatGameAction("surprise_box", "clear_batch", { conversation_key: b.conversation_key });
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

    // Pools grid
    const poolsGrid = document.getElementById("cgPoolsGrid");
    if (poolsGrid) {
      const nodes = pools.map((p) => {
        const card = document.createElement("article");
        card.className = p.enabled ? "cg-pool-card" : "cg-pool-card is-disabled";

        const head = document.createElement("div");
        head.className = "cg-pool-head";
        const left = document.createElement("div");
        left.append(
          createText("div", p.name || p.pool_id, "cg-pool-name"),
          createText("div", p.pool_id, "cg-pool-id"),
        );

        const tag = document.createElement("span");
        tag.className = p.builtin ? "service-meta-pill" : "game-model-tag";
        tag.textContent = p.builtin
          ? "内置主题"
          : (
            p.mode === "ai_prompt"
              ? (p.ai_pregenerate ? "自定义 · AI 预生成封箱" : "自定义 · AI 即兴生成")
              : (p.mode === "slots" ? "自定义 · 多槽位" : "自定义 · 清单")
          );
        head.append(left, tag);

        const desc = document.createElement("p");
        desc.className = "cg-pool-desc";
        desc.textContent = p.description || "";

        const metaChips = document.createElement("div");
        metaChips.className = "cg-chip-row";
        if (p.mode === "ai_prompt") {
          metaChips.appendChild(
            makeChip(p.ai_pregenerate ? "方案B · 后台预生成真封箱" : "方案A · 开盒零延迟即兴"),
          );
          const dimCount = Array.isArray(p.ai_dimensions) ? p.ai_dimensions.length : 0;
          if (dimCount > 0) metaChips.appendChild(makeChip(`${dimCount} 个内容维度`));
        } else if (p.mode === "slots") {
          const slotCount = Array.isArray(p.slots) ? p.slots.length : 0;
          metaChips.appendChild(makeChip(`${slotCount} 个槽位`));
        } else {
          const entryCount = Array.isArray(p.entries) ? p.entries.length : 0;
          metaChips.appendChild(makeChip(`${entryCount} 条内容`));
        }
        const secretCount = Array.isArray(p.secrets) ? p.secrets.length : 0;
        if (secretCount > 0) metaChips.appendChild(makeChip(`${secretCount} 条彩蛋`));
        if (!p.enabled) metaChips.appendChild(makeChip("已停用"));

        const entryScopedCount = !p.builtin && p.mode === "simple" && Array.isArray(p.entries)
          ? p.entries.filter((e) => normalizeTargetTokens(e?.private_targets).length > 0).length
          : 0;

        const actions = document.createElement("div");
        actions.className = "cg-pool-actions";
        if (!p.builtin) {
          actions.appendChild(makeScopeBadge(p.private_targets, privateConvs, entryScopedCount));
        } else {
          actions.appendChild(makeScopeBadge([], privateConvs, 0));
        }

        const btnGroup = document.createElement("div");
        btnGroup.className = "cg-pool-action-btns";
        if (p.builtin) {
          btnGroup.appendChild(
            makeCgButton(p.enabled ? "停用" : "启用", "", "secondary-button compact", () => {
              runChatGameAction("surprise_box", "toggle_builtin_pool", {
                pool_id: p.pool_id,
                enabled: !p.enabled,
              });
            }),
          );
        } else {
          btnGroup.append(
            makeCgButton("编辑", "pencil", "secondary-button compact", () => openBoxPoolDialog(p)),
            makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
              runChatGameAction("surprise_box", "delete_pool", { pool_id: p.pool_id });
            }),
          );
        }
        actions.appendChild(btnGroup);
        card.append(head, desc, metaChips, actions);
        return card;
      });
      poolsGrid.replaceChildren(...nodes);
    }
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 2: TABOO TRAP (禁词地雷)
  // -------------------------------------------------------------------------
  function renderTabooWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "禁词地雷";
    const configCard = buildGameConfigCard("taboo_trap", gameName, detail.config);

    // Action + Active Rounds Card
    const actionCard = document.createElement("section");
    actionCard.className = "panel-card cg-section-card";
    const actionHead = document.createElement("div");
    actionHead.className = "cg-card-head";
    const actionTitle = document.createElement("div");
    actionTitle.append(
      createText("span", "反向埋雷 · 全程暗箱不经过聊天记录", "eyebrow"),
      createText("h3", "私密给 Bot 埋禁词"),
    );
    actionHead.appendChild(actionTitle);

    const split = document.createElement("div");
    split.className = "cg-split-layout";

    const formWrap = document.createElement("div");
    formWrap.className = "cg-action-form";
    const convPicker = createConversationPicker("taboo_seal", recentConvs);

    const botWordInput = document.createElement("input");
    botWordInput.type = "text";
    botWordInput.maxLength = 20;
    botWordInput.placeholder = "例如：好的 / 当然 / 哈哈（1-20字）";

    const userWordInput = document.createElement("input");
    userWordInput.type = "text";
    userWordInput.maxLength = 20;
    userWordInput.placeholder = "留空则在双向模式下自动随机抽词";

    const trapWordsRow = document.createElement("div");
    trapWordsRow.className = "cg-form-grid";
    trapWordsRow.append(
      makeCgField("Bot 的秘密禁词（Bot 看不到）", botWordInput),
      makeCgField("用户禁词（可选）", userWordInput),
    );

    const mutualToggle = makeCgToggle("双向埋雷（同时给用户也暗箱配一颗禁词地雷）", false);

    const penaltyInput = document.createElement("input");
    penaltyInput.type = "text";
    penaltyInput.maxLength = 180;
    penaltyInput.placeholder = "留空则踩雷时自动抽取惩罚/彩蛋卡";

    const submitRow = document.createElement("div");
    submitRow.className = "cg-seal-submit-row";
    const hint = createText(
      "span",
      "埋好后直接回聊天和 Bot 自然闲聊、不动声色套话，只要 Bot 回复中说出该词就会立刻自动引爆！",
      "field-hint",
    );
    const submitBtn = makeCgButton("暗箱埋雷", "bomb", "primary-button btn-shimmer", async () => {
      const botWord = botWordInput.value.trim();
      if (!botWord) {
        showToast("请填写要给 Bot 埋下的禁词", "error");
        botWordInput.focus();
        return;
      }
      submitBtn.disabled = true;
      try {
        const res = await runChatGameAction("taboo_trap", "seal_bot_trap", {
          ...convPicker.readTarget(),
          bot_word: botWord,
          user_word: userWordInput.value.trim(),
          mutual: Boolean(mutualToggle.input.checked),
          penalty: penaltyInput.value.trim(),
        });
        if (res) {
          botWordInput.value = "";
          userWordInput.value = "";
          penaltyInput.value = "";
        }
      } finally {
        submitBtn.disabled = false;
      }
    });
    submitRow.append(hint, submitBtn);

    formWrap.append(
      convPicker.element,
      trapWordsRow,
      mutualToggle.label,
      makeCgField("自定义踩雷惩罚 / 彩蛋卡（可选）", penaltyInput),
      submitRow,
    );

    // Active rounds list
    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const listHead = document.createElement("div");
    listHead.className = "cg-seal-rows-head";
    listHead.appendChild(createText("span", "当前活跃 / 近期禁词回合（管理台全视野）", "cg-sub-label"));
    const listWrap = document.createElement("div");
    listWrap.className = "cg-log-list";

    const rounds = Array.isArray(detail.active_rounds) ? detail.active_rounds : [];
    const modeMap = {
      mutual: "双向地雷",
      user_sets_bot: "用户暗箱埋雷",
      bot_only: "仅 Bot 禁词",
      user_only: "仅用户禁词",
    };
    if (!rounds.length) {
      listWrap.appendChild(createText("p", "暂无进行中的禁词地雷回合。", "cg-empty-note"));
    } else {
      rounds.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const rTitle = createText("span", r.conversation_label || r.conversation_key, "cg-batch-title");
        const cancelBtn = makeCgButton("取消本轮", "x", "secondary-button compact danger-ghost", () => {
          runChatGameAction("taboo_trap", "cancel_round", { conversation_key: r.conversation_key });
        });
        rHead.append(rTitle, cancelBtn);

        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(modeMap[r.mode] || r.mode, "info"));
        chips.appendChild(
          makeCgPill(r.status === "detonated" ? "已引爆" : "潜伏检测中", r.status === "detonated" ? "danger" : "accent"),
        );
        if (r.bot_word) chips.appendChild(makeCgPill(`Bot 禁词：${r.bot_word}`, "gold"));
        if (r.user_word) chips.appendChild(makeChip(`用户禁词：${r.user_word}`));
        chips.appendChild(makeChip(`已检测 ${r.turns_checked || 0} 轮`));

        item.append(rHead, chips);
        if (r.status === "detonated" && r.resolved_penalty) {
          item.appendChild(
            createText(
              "p",
              `引爆方：${r.victim === "bot" ? "Bot" : "用户"}（「${r.triggered_word}」）· 惩罚：${r.resolved_penalty}`,
              "cg-record-body",
            ),
          );
        } else if (r.custom_penalty) {
          item.appendChild(createText("p", `预设惩罚：${r.custom_penalty}`, "cg-batch-meta"));
        }
        listWrap.appendChild(item);
      });
    }
    listPanel.append(listHead, listWrap);
    split.append(formWrap, listPanel);
    actionCard.append(actionHead, split);

    // Custom Workshop: Words & Penalties
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置词库 + 自定义私聊专属禁词与惩罚卡", "eyebrow"),
      createText("h3", "自定义禁词 & 惩罚卡工坊"),
    );
    wsHead.appendChild(wsTitle);

    const catLabelMap = {};
    (Array.isArray(detail.categories) ? detail.categories : []).forEach((c) => {
      catLabelMap[c.id] = c.label;
    });

    // Sub 1: Custom Words
    const wordsSub = document.createElement("div");
    wordsSub.className = "cg-sub-workshop";
    const wordsBar = document.createElement("div");
    wordsBar.className = "cg-builtin-strip";
    const builtinWordsCount = Array.isArray(detail.builtin_words) ? detail.builtin_words.length : 36;
    const customWords = Array.isArray(detail.custom_words) ? detail.custom_words : [];
    wordsBar.append(
      createText("span", `自定义禁词库（内置 ${builtinWordsCount} 个常用禁词 · 自定义 ${customWords.length} 个）`),
      makeCgButton("新建自定义禁词", "plus", "primary-button compact btn-shimmer", () => {
        openCgItemDialog("taboo_word", null, detail);
      }),
    );

    const wordsGrid = document.createElement("div");
    wordsGrid.className = "cg-items-grid";
    if (!customWords.length) {
      wordsGrid.appendChild(createText("p", "还没有自定义禁词，点击上方按钮添加（可限定仅指定私聊生效）。", "cg-empty-note"));
    } else {
      customWords.forEach((w) => {
        const card = document.createElement("article");
        card.className = w.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", w.word, "cg-pool-name"),
          makeChip(catLabelMap[w.category] || w.category || "自定义"),
        );
        const cChips = document.createElement("div");
        cChips.className = "cg-chip-row";
        if (w.enabled === false) cChips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(w.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("taboo_word", w, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("taboo_trap", "delete_custom_word", { id: w.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, cChips, cAct);
        wordsGrid.appendChild(card);
      });
    }
    wordsSub.append(wordsBar, wordsGrid);

    // Sub 2: Custom Penalties
    const penSub = document.createElement("div");
    penSub.className = "cg-sub-workshop";
    const penBar = document.createElement("div");
    penBar.className = "cg-builtin-strip";
    const builtinPenCount = Array.isArray(detail.builtin_penalties) ? detail.builtin_penalties.length : 16;
    const customPens = Array.isArray(detail.custom_penalties) ? detail.custom_penalties : [];
    penBar.append(
      createText("span", `自定义惩罚 / 彩蛋卡（内置 ${builtinPenCount} 张 · 自定义 ${customPens.length} 张）`),
      makeCgButton("新建自定义惩罚卡", "plus", "primary-button compact btn-shimmer", () => {
        openCgItemDialog("taboo_penalty", null, detail);
      }),
    );

    const penGrid = document.createElement("div");
    penGrid.className = "cg-items-grid";
    if (!customPens.length) {
      penGrid.appendChild(createText("p", "还没有自定义惩罚/彩蛋卡，点击上方按钮添加。", "cg-empty-note"));
    } else {
      customPens.forEach((p) => {
        const card = document.createElement("article");
        card.className = p.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const desc = createText("p", p.text, "cg-pool-desc");
        const cChips = document.createElement("div");
        cChips.className = "cg-chip-row";
        if (p.enabled === false) cChips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(p.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("taboo_penalty", p, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("taboo_trap", "delete_custom_penalty", { id: p.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(desc, cChips, cAct);
        penGrid.appendChild(card);
      });
    }
    penSub.append(penBar, penGrid);

    workshopCard.append(wsHead, wordsSub, penSub);
    container.replaceChildren(configCard, actionCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 3: COUPON POUCH (心动扭蛋券包)
  // -------------------------------------------------------------------------
  function rarityPillVariant(rarity) {
    if (rarity === "ssr") return "ssr";
    if (rarity === "rare") return "rare";
    return "";
  }

  function rarityDisplayLabel(rarity, fallback = "") {
    if (fallback) return fallback;
    return { common: "常规券", rare: "稀有券", ssr: "SSR 闪卡券" }[rarity] || "常规券";
  }

  function renderCouponWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "心动扭蛋券包";
    const configCard = buildGameConfigCard("coupon_pouch", gameName, detail.config);

    const builtins = Array.isArray(detail.builtin_coupons) ? detail.builtin_coupons : [];
    const customs = Array.isArray(detail.custom_coupons) ? detail.custom_coupons : [];
    const allCoupons = [...builtins, ...customs];

    // Action + Active Pouches Card
    const actionCard = document.createElement("section");
    actionCard.className = "panel-card cg-section-card";
    const actionHead = document.createElement("div");
    actionHead.className = "cg-card-head";
    const actionTitle = document.createElement("div");
    actionTitle.append(
      createText("span", "直发赠礼券 · 实时写入会话券包", "eyebrow"),
      createText("h3", "直接发券到会话券包"),
    );
    actionHead.appendChild(actionTitle);

    const split = document.createElement("div");
    split.className = "cg-split-layout";

    const formWrap = document.createElement("div");
    formWrap.className = "cg-action-form";
    const convPicker = createConversationPicker("coupon_grant", recentConvs);

    const holderSel = document.createElement("select");
    [
      ["user", "发给用户持有（用户可对 Bot 兑现）"],
      ["bot", "发给 Bot 持有（Bot 可向用户亮券）"],
    ].forEach(([v, t]) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = t;
      holderSel.appendChild(o);
    });

    const presetSel = document.createElement("select");
    const customOpt = document.createElement("option");
    customOpt.value = "__custom__";
    customOpt.textContent = "自定义临时兑换券（手动填写名称与效果）";
    presetSel.appendChild(customOpt);
    allCoupons.forEach((c) => {
      const o = document.createElement("option");
      o.value = c.id;
      o.textContent = `[${rarityDisplayLabel(c.rarity, c.rarity_label)}] ${c.name}${c.builtin === false ? "（自定义）" : ""}`;
      presetSel.appendChild(o);
    });
    if (allCoupons.length > 0) {
      presetSel.value = allCoupons[0].id;
    }

    const row2 = document.createElement("div");
    row2.className = "cg-form-grid";
    row2.append(
      makeCgField("发给哪一方", holderSel),
      makeCgField("选择预设兑换券或自定义", presetSel),
    );

    const customNameInput = document.createElement("input");
    customNameInput.type = "text";
    customNameInput.maxLength = 40;
    customNameInput.placeholder = "例如：专属早安语音券";

    const raritySel = document.createElement("select");
    [
      ["common", "常规券 (common)"],
      ["rare", "稀有券 (rare)"],
      ["ssr", "SSR 闪卡券 (ssr)"],
    ].forEach(([v, t]) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = t;
      raritySel.appendChild(o);
    });
    raritySel.value = "rare";

    const customFieldsRow = document.createElement("div");
    customFieldsRow.className = "cg-form-grid";
    customFieldsRow.append(
      makeCgField("临时券名称", customNameInput),
      makeCgField("稀有度", raritySel),
    );

    const descInput = document.createElement("input");
    descInput.type = "text";
    descInput.maxLength = 200;
    descInput.placeholder = "留空则使用所选券的默认效果说明";

    const syncGrantFields = () => {
      customFieldsRow.hidden = presetSel.value !== "__custom__";
    };
    presetSel.addEventListener("change", syncGrantFields);
    syncGrantFields();

    const submitRow = document.createElement("div");
    submitRow.className = "cg-seal-submit-row";
    const submitBtn = makeCgButton("立即发券", "ticket", "primary-button btn-shimmer", async () => {
      const isCustom = presetSel.value === "__custom__";
      const targetNameOrId = isCustom ? customNameInput.value.trim() : presetSel.value;
      if (!targetNameOrId) {
        showToast("请选择一张兑换券或填写自定义券名称", "error");
        return;
      }
      submitBtn.disabled = true;
      try {
        const res = await runChatGameAction("coupon_pouch", "grant_coupon", {
          ...convPicker.readTarget(),
          holder: holderSel.value,
          coupon_id_or_name: targetNameOrId,
          rarity: raritySel.value,
          custom_desc: descInput.value.trim(),
        });
        if (res) {
          customNameInput.value = "";
          descInput.value = "";
        }
      } finally {
        submitBtn.disabled = false;
      }
    });
    submitRow.append(
      createText("span", "发出的券会立刻出现在目标会话券包中，聊天里直接说「用某某券」即可兑现。", "field-hint"),
      submitBtn,
    );

    formWrap.append(
      convPicker.element,
      row2,
      customFieldsRow,
      makeCgField("附加/覆盖效果说明（可选）", descInput),
      submitRow,
    );

    // Active Pouches panel
    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const listHead = document.createElement("div");
    listHead.className = "cg-seal-rows-head";
    listHead.appendChild(createText("span", "各会话当前未兑现券包总览", "cg-sub-label"));
    const listWrap = document.createElement("div");
    listWrap.className = "cg-log-list";

    const pouches = Array.isArray(detail.pouches) ? detail.pouches : [];
    if (!pouches.length) {
      listWrap.appendChild(createText("p", "暂无活跃券包记录。在左侧发券或聊天发 /game 扭蛋 即可生成。", "cg-empty-note"));
    } else {
      pouches.forEach((pouch) => {
        const card = document.createElement("div");
        card.className = "cg-record-item";
        const pHead = document.createElement("div");
        pHead.className = "cg-batch-head";
        pHead.append(
          createText("span", pouch.conversation_label || pouch.conversation_key, "cg-batch-title"),
          makeChip(`累计 ${pouch.total_draws || 0} 抽 · SSR保底 ${pouch.pity_ssr || 0}/10`),
        );
        card.appendChild(pHead);

        const items = Array.isArray(pouch.items) ? pouch.items : [];
        if (!items.length) {
          card.appendChild(createText("span", "当前无未兑现券。", "cg-batch-meta"));
        } else {
          const itemsBox = document.createElement("div");
          itemsBox.className = "cg-pouch-items";
          items.forEach((it) => {
            const row = document.createElement("div");
            row.className = "cg-pouch-item";
            const copy = document.createElement("div");
            copy.className = "cg-pouch-item-copy";
            const rowHead = document.createElement("div");
            rowHead.className = "cg-pouch-item-head";
            rowHead.append(
              makeCgPill(it.holder === "bot" ? "Bot 持有" : "用户持有", it.holder === "bot" ? "accent" : "info"),
              makeCgPill(rarityDisplayLabel(it.rarity, it.rarity_label), rarityPillVariant(it.rarity)),
              createText("span", it.name, "cg-pouch-item-name"),
            );
            copy.append(rowHead, createText("span", it.description || "", "cg-pouch-item-desc"));

            const rmBtn = makeCgButton("移除", "trash-2", "secondary-button compact danger-ghost", () => {
              runChatGameAction("coupon_pouch", "remove_pouch_item", {
                conversation_key: pouch.conversation_key,
                coupon_uid: it.coupon_uid,
              });
            });
            row.append(copy, rmBtn);
            itemsBox.appendChild(row);
          });
          card.appendChild(itemsBox);
        }
        listWrap.appendChild(card);
      });
    }
    listPanel.append(listHead, listWrap);
    split.append(formWrap, listPanel);
    actionCard.append(actionHead, split);

    // Custom Coupons Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "5 抽必出稀有 · 10 抽必出 SSR · 支持私聊专属券", "eyebrow"),
      createText("h3", "自定义兑换券工坊"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建自定义兑换券", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("coupon", null, detail);
      }),
    );

    const commonCnt = builtins.filter((c) => c.rarity === "common").length;
    const rareCnt = builtins.filter((c) => c.rarity === "rare").length;
    const ssrCnt = builtins.filter((c) => c.rarity === "ssr").length;
    const builtinStrip = document.createElement("div");
    builtinStrip.className = "cg-builtin-strip";
    builtinStrip.append(
      createText("span", `内置卡池共 ${builtins.length} 张互动券（常规 ${commonCnt} · 稀有 ${rareCnt} · SSR ${ssrCnt}），始终对所有会话开放。`),
      makeChip(`自定义 ${customs.length} 张`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customs.length) {
      grid.appendChild(createText("p", "还没有自定义兑换券，点击右上角创建（支持限定仅指定私聊可抽到）。", "cg-empty-note"));
    } else {
      customs.forEach((c) => {
        const card = document.createElement("article");
        card.className = c.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", c.name, "cg-pool-name"),
          makeCgPill(rarityDisplayLabel(c.rarity, c.rarity_label), rarityPillVariant(c.rarity)),
        );
        const desc = createText("p", c.description || "", "cg-pool-desc");
        const cChips = document.createElement("div");
        cChips.className = "cg-chip-row";
        if (c.enabled === false) cChips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(c.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("coupon", c, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("coupon_pouch", "delete_custom_coupon", { id: c.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, desc, cChips, cAct);
        grid.appendChild(card);
      });
    }

    workshopCard.append(wsHead, builtinStrip, grid);
    container.replaceChildren(configCard, actionCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 4: DAILY FORTUNE (每日奇遇签)
  // -------------------------------------------------------------------------
  function renderFortuneWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "每日奇遇签";
    const cfg = detail.config || {};
    const configCard = buildGameConfigCard("daily_fortune", gameName, cfg, [
      {
        key: "daily_fortune_allow_reroll",
        label: "允许每日改命重抽 1 次",
        checked: cfg.allow_reroll !== false,
      },
    ]);

    // Custom Slips Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "每日锁签 · 双人合签 · 微任务打卡连击", "eyebrow"),
      createText("h3", "自定义奇遇签筒"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建自定义奇遇签", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("fortune_slip", null, detail);
      }),
    );

    const builtinSlips = Array.isArray(detail.builtin_slips) ? detail.builtin_slips : [];
    const customSlips = Array.isArray(detail.custom_slips) ? detail.custom_slips : [];
    const builtinStrip = document.createElement("div");
    builtinStrip.className = "cg-builtin-strip";
    builtinStrip.append(
      createText("span", `内置奇遇签筒包含 ${builtinSlips.length} 支签文（含 SSR隐藏金签 / 上上签 / 大吉 / 中吉 / 小吉 / 奇遇签）。`),
      makeChip(`自定义 ${customSlips.length} 支`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customSlips.length) {
      grid.appendChild(createText("p", "还没有自定义奇遇签，点击右上角添加专属签文与微任务。", "cg-empty-note"));
    } else {
      customSlips.forEach((s) => {
        const card = document.createElement("article");
        card.className = s.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", s.title, "cg-pool-name"),
          makeCgPill(s.tier || "大吉", String(s.tier || "").includes("SSR") ? "ssr" : "gold"),
        );
        const poem = createText("p", `「${s.poem || ""}」`, "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (s.lucky_item) chips.appendChild(makeChip(`幸运物：${s.lucky_item}`));
        if (s.lucky_color) chips.appendChild(makeChip(`幸运色：${s.lucky_color}`));
        if (s.enabled === false) chips.appendChild(makeChip("已停用"));

        const quest = createText("div", `🎯 微任务：${s.micro_quest || ""}`, "cg-batch-meta");
        const advice = s.advice ? createText("div", `💡 寄语：${s.advice}`, "cg-batch-meta") : null;

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(s.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("fortune_slip", s, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("daily_fortune", "delete_custom_slip", { id: s.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, poem, chips, quest);
        if (advice) card.appendChild(advice);
        card.appendChild(cAct);
        grid.appendChild(card);
      });
    }
    workshopCard.append(wsHead, builtinStrip, grid);

    // Recent Fortune Records
    const recCard = document.createElement("section");
    recCard.className = "panel-card cg-section-card";
    const recHead = document.createElement("div");
    recHead.className = "cg-card-head";
    const recTitle = document.createElement("div");
    recTitle.append(
      createText("span", "各会话近期抽签与微任务打卡连击", "eyebrow"),
      createText("h3", "近期奇遇签记录"),
    );
    recHead.appendChild(recTitle);

    const recList = document.createElement("div");
    recList.className = "cg-items-grid";
    const records = Array.isArray(detail.recent_records) ? detail.recent_records : [];
    if (!records.length) {
      recList.appendChild(createText("p", "暂无抽签记录，聊天中发 /运势 或让 Bot 抽一签即可记录。", "cg-empty-note"));
    } else {
      records.forEach((rec) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        rHead.append(
          createText("span", rec.conversation_label || rec.conversation_key, "cg-batch-title"),
          makeChip(rec.latest_date || "最近"),
        );
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (rec.latest_user_title) chips.appendChild(makeCgPill(`用户签：${rec.latest_user_title}`, "gold"));
        if (rec.latest_bot_title) chips.appendChild(makeCgPill(`Bot 签：${rec.latest_bot_title}`, "info"));
        chips.appendChild(
          makeCgPill(
            rec.user_quest_completed ? "今日任务已打卡" : "今日任务待打卡",
            rec.user_quest_completed ? "accent" : "",
          ),
        );
        const metaLine = createText(
          "div",
          `连续打卡：用户 ${rec.user_streak || 0} 天 · Bot ${rec.bot_streak || 0} 天`,
          "cg-batch-meta",
        );
        item.append(rHead, chips, metaLine);
        recList.appendChild(item);
      });
    }
    recCard.append(recHead, recList);
    container.replaceChildren(configCard, workshopCard, recCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 5: TELEPATHY SYNC (心灵感应盲答)
  // -------------------------------------------------------------------------
  function renderTelepathyWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "心灵感应盲答";
    const configCard = buildGameConfigCard("telepathy_sync", gameName, detail.config);
    const categories = Array.isArray(detail.categories) ? detail.categories : [];
    const catMap = {};
    categories.forEach((c) => {
      catMap[c.id] = c.label;
    });

    // Action + Active/Reveals Card
    const actionCard = document.createElement("section");
    actionCard.className = "panel-card cg-section-card";
    const actionHead = document.createElement("div");
    actionHead.className = "cg-card-head";
    const actionTitle = document.createElement("div");
    actionTitle.append(
      createText("span", "双向防剧透 Commit-Reveal · 暗锁后再同步开牌", "eyebrow"),
      createText("h3", "私密先锁答案让 Bot 盲猜"),
    );
    actionHead.appendChild(actionTitle);

    const split = document.createElement("div");
    split.className = "cg-split-layout";

    const formWrap = document.createElement("div");
    formWrap.className = "cg-action-form";
    const convPicker = createConversationPicker("telepathy_commit", recentConvs);

    const catSel = document.createElement("select");
    const randOpt = document.createElement("option");
    randOpt.value = "";
    randOpt.textContent = "随机分类 / 接续当前回合";
    catSel.appendChild(randOpt);
    categories.forEach((c) => {
      const o = document.createElement("option");
      o.value = c.id;
      o.textContent = c.label;
      catSel.appendChild(o);
    });

    const customQInput = document.createElement("input");
    customQInput.type = "text";
    customQInput.maxLength = 200;
    customQInput.placeholder = "留空则按分类随机抽题，或接续进行中的回合";

    const optionsInput = document.createElement("input");
    optionsInput.type = "text";
    optionsInput.maxLength = 240;
    optionsInput.placeholder = "可选，用 | 分隔，如：火锅 | 烧烤 | 日料";

    const answerInput = document.createElement("input");
    answerInput.type = "text";
    answerInput.maxLength = 160;
    answerInput.placeholder = "你的真实答案（Bot 亮牌前绝看不到）";

    const reasonInput = document.createElement("input");
    reasonInput.type = "text";
    reasonInput.maxLength = 200;
    reasonInput.placeholder = "可选：亮牌时一并揭晓你的小理由";

    const forceNewToggle = makeCgToggle("强制新开一轮题目（覆盖该会话现有未开牌回合）", false);

    const qRow = document.createElement("div");
    qRow.className = "cg-form-grid";
    qRow.append(
      makeCgField("题库分类", catSel),
      makeCgField("可选选项（| 分隔）", optionsInput),
    );

    const ansRow = document.createElement("div");
    ansRow.className = "cg-form-grid";
    ansRow.append(
      makeCgField("你的私密答案（必填）", answerInput),
      makeCgField("补充理由（可选）", reasonInput),
    );

    const submitRow = document.createElement("div");
    submitRow.className = "cg-seal-submit-row";
    const submitBtn = makeCgButton("暗锁答案", "lock", "primary-button btn-shimmer", async () => {
      const ans = answerInput.value.trim();
      if (!ans) {
        showToast("请填写要暗锁的答案", "error");
        answerInput.focus();
        return;
      }
      submitBtn.disabled = true;
      try {
        const res = await runChatGameAction("telepathy_sync", "seal_user_commit", {
          ...convPicker.readTarget(),
          category: catSel.value,
          custom_question: customQInput.value.trim(),
          options: optionsInput.value.trim(),
          answer: ans,
          reason: reasonInput.value.trim(),
          force_new: Boolean(forceNewToggle.input.checked),
        });
        if (res) {
          answerInput.value = "";
          reasonInput.value = "";
          customQInput.value = "";
          optionsInput.value = "";
        }
      } finally {
        submitBtn.disabled = false;
      }
    });
    submitRow.append(
      createText("span", "锁定后回聊天叫 Bot 盲答同步开牌；如果 Bot 已先锁好答案，提交后将立刻开牌！", "field-hint"),
      submitBtn,
    );

    formWrap.append(
      convPicker.element,
      makeCgField("自定义默契题目（可选）", customQInput),
      qRow,
      ansRow,
      forceNewToggle.label,
      submitRow,
    );

    // Active Rounds + Recent Reveals panel
    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    listPanel.appendChild(createText("span", "进行中的盲答回合", "cg-sub-label"));

    const activeList = document.createElement("div");
    activeList.className = "cg-log-list";
    const activeRounds = Array.isArray(detail.active_rounds) ? detail.active_rounds : [];
    if (!activeRounds.length) {
      activeList.appendChild(createText("p", "当前没有等待开牌的心灵感应回合。", "cg-empty-note"));
    } else {
      activeRounds.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        rHead.append(
          createText("span", r.question || "默契盲答", "cg-batch-title"),
          makeCgButton("取消", "x", "secondary-button compact danger-ghost", () => {
            runChatGameAction("telepathy_sync", "cancel_round", { conversation_key: r.conversation_key });
          }),
        );
        const rMeta = createText("div", r.conversation_label || r.conversation_key, "cg-batch-meta");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (r.category_label) chips.appendChild(makeChip(r.category_label));
        chips.appendChild(makeCgPill(r.user_committed ? "用户已暗锁" : "待用户作答", r.user_committed ? "accent" : ""));
        chips.appendChild(makeCgPill(r.bot_committed ? "Bot 已暗锁" : "待 Bot 作答", r.bot_committed ? "gold" : ""));
        if (Array.isArray(r.options) && r.options.length > 0) {
          chips.appendChild(makeChip(`选项：${r.options.join(" / ")}`));
        }
        item.append(rHead, rMeta, chips);
        activeList.appendChild(item);
      });
    }

    const revealHeading = createText("span", "近期同步开牌记录", "cg-sub-label");
    const revealsList = document.createElement("div");
    revealsList.className = "cg-log-list";
    const reveals = Array.isArray(detail.recent_reveals) ? detail.recent_reveals.slice(0, 8) : [];
    if (!reveals.length) {
      revealsList.appendChild(createText("p", "暂无近期开牌记录。", "cg-empty-note"));
    } else {
      reveals.forEach((rev) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        rHead.append(
          createText("span", rev.question || "", "cg-batch-title"),
          makeCgPill(`${rev.score || 0} 分 · ${rev.matched ? "心有灵犀" : "奇妙反差"}`, rev.matched ? "gold" : "info"),
        );
        const body = createText(
          "p",
          `用户：${rev.user_answer || ""}  ｜  Bot：${rev.bot_answer || ""}`,
          "cg-record-body",
        );
        const metaLine = createText(
          "div",
          `${rev.conversation_label || rev.conversation_key}${rev.revealed_at ? ` · ${formatCgTime(rev.revealed_at)}` : ""}`,
          "cg-batch-meta",
        );
        item.append(rHead, body, metaLine);
        revealsList.appendChild(item);
      });
    }

    listPanel.append(activeList, revealHeading, revealsList);
    split.append(formWrap, listPanel);
    actionCard.append(actionHead, split);

    // Custom Prompts Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置 24 题 + 自定义默契题（支持私聊专属）", "eyebrow"),
      createText("h3", "自定义默契题库"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建自定义默契题", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("telepathy_prompt", null, detail);
      }),
    );

    const builtinCount = Array.isArray(detail.builtin_prompts) ? detail.builtin_prompts.length : 24;
    const customPrompts = Array.isArray(detail.custom_prompts) ? detail.custom_prompts : [];
    const strip = document.createElement("div");
    strip.className = "cg-builtin-strip";
    strip.append(
      createText("span", `内置题库共 ${builtinCount} 题（覆盖日常 / 口味偏好 / 脑洞 / 陪伴默契）。`),
      makeChip(`自定义 ${customPrompts.length} 题`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customPrompts.length) {
      grid.appendChild(createText("p", "还没有自定义默契题，点击右上角创建（支持限定仅指定私聊出题）。", "cg-empty-note"));
    } else {
      customPrompts.forEach((p) => {
        const card = document.createElement("article");
        card.className = p.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", p.question, "cg-pool-name"),
          makeChip(catMap[p.category] || p.category || "陪伴"),
        );
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        (Array.isArray(p.options) ? p.options : []).forEach((opt) => chips.appendChild(makeChip(opt)));
        if (p.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(p.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("telepathy_prompt", p, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("telepathy_sync", "delete_custom_prompt", { prompt_id: p.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, chips, cAct);
        grid.appendChild(card);
      });
    }

    workshopCard.append(wsHead, strip, grid);
    container.replaceChildren(configCard, actionCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 6: FATE DICE (命运骰与剧情卡)
  // -------------------------------------------------------------------------
  function renderFateWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "命运骰与剧情卡";
    const configCard = buildGameConfigCard("fate_dice", gameName, detail.config);
    const genres = Array.isArray(detail.genres) ? detail.genres : [];
    const genreMap = {};
    genres.forEach((g) => {
      genreMap[g.id] = g.label;
    });

    // Custom Events Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "支持 coin / fate / NdM±K · 自定义突发剧情转折卡", "eyebrow"),
      createText("h3", "自定义突发剧情卡"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建自定义剧情卡", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("fate_event", null, detail);
      }),
    );

    const builtinCount = Array.isArray(detail.builtin_events) ? detail.builtin_events.length : 24;
    const customEvents = Array.isArray(detail.custom_events) ? detail.custom_events : [];
    const strip = document.createElement("div");
    strip.className = "cg-builtin-strip";
    strip.append(
      createText("span", `内置突发剧情卡共 ${builtinCount} 张（日常轻喜 / 甜度升温 / 整活混沌 / 冒险奇遇）。`),
      makeChip(`自定义 ${customEvents.length} 张`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customEvents.length) {
      grid.appendChild(createText("p", "还没有自定义突发剧情卡，点击右上角添加（可限定仅指定私聊抽到）。", "cg-empty-note"));
    } else {
      customEvents.forEach((ev) => {
        const card = document.createElement("article");
        card.className = ev.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", ev.title, "cg-pool-name"),
          makeCgPill(genreMap[ev.genre] || ev.genre || "日常", "info"),
        );
        const scene = createText("p", ev.scene || "", "cg-pool-desc");
        const hook = ev.hook ? createText("div", `🎣 剧情钩子：${ev.hook}`, "cg-batch-meta") : null;
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (ev.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(ev.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("fate_event", ev, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("fate_dice", "delete_custom_event", { event_id: ev.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, scene);
        if (hook) card.appendChild(hook);
        card.append(chips, cAct);
        grid.appendChild(card);
      });
    }
    workshopCard.append(wsHead, strip, grid);

    // Recent Rolls & Event Logs
    const logCard = document.createElement("section");
    logCard.className = "panel-card cg-section-card";
    const logHead = document.createElement("div");
    logHead.className = "cg-card-head";
    const logTitle = document.createElement("div");
    logTitle.append(
      createText("span", "最近 30 条命运检定与剧情卡记录", "eyebrow"),
      createText("h3", "近期投骰与剧情记录"),
    );
    logHead.appendChild(logTitle);

    const logList = document.createElement("div");
    logList.className = "cg-items-grid";
    const rolls = Array.isArray(detail.recent_rolls) ? detail.recent_rolls : [];
    if (!rolls.length) {
      logList.appendChild(createText("p", "暂无投骰或剧情卡记录，在聊天发 /game 命运骰 1d20 即可体验。", "cg-empty-note"));
    } else {
      rolls.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const outcomeVariant = r.crit === "crit_success"
          ? "gold"
          : (r.crit === "fumble" ? "danger" : "info");
        rHead.append(
          makeCgPill(r.expr || r.kind || "dice", ""),
          makeCgPill(r.outcome || String(r.total ?? ""), outcomeVariant),
        );
        const lines = [];
        if (r.reason) lines.push(`事项：${r.reason}`);
        if (r.event_title) lines.push(`剧情卡：${r.event_title}`);
        if (lines.length) {
          item.appendChild(createText("p", lines.join(" · "), "cg-record-body"));
        }
        const metaLine = createText(
          "div",
          `${r.conversation_label || r.conversation_key}${r.created_at ? ` · ${formatCgTime(r.created_at)}` : ""}`,
          "cg-batch-meta",
        );
        item.append(rHead, metaLine);
        logList.appendChild(item);
      });
    }
    logCard.append(logHead, logList);
    container.replaceChildren(configCard, workshopCard, logCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 7: SECRET CAPSULE (暗号惊喜胶囊)
  // -------------------------------------------------------------------------
  function renderCapsuleWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "暗号惊喜胶囊";
    const configCard = buildGameConfigCard("secret_capsule", gameName, detail.config);

    const actionCard = document.createElement("section");
    actionCard.className = "panel-card cg-section-card";
    const actionHead = document.createElement("div");
    actionHead.className = "cg-card-head";
    const actionTitle = document.createElement("div");
    actionTitle.append(
      createText("span", "暗号词自动监听 / 延迟定时解锁 · 解锁前对 Bot 严格保密", "eyebrow"),
      createText("h3", "私密封存暗号 / 延迟胶囊"),
    );
    actionHead.appendChild(actionTitle);

    const split = document.createElement("div");
    split.className = "cg-split-layout";

    const formWrap = document.createElement("div");
    formWrap.className = "cg-action-form";
    const convPicker = createConversationPicker("capsule_seal", recentConvs);

    const titleInput = document.createElement("input");
    titleInput.type = "text";
    titleInput.maxLength = 40;
    titleInput.placeholder = "例如：深夜暖心小纸条（可选）";

    const authorInput = document.createElement("input");
    authorInput.type = "text";
    authorInput.maxLength = 40;
    authorInput.placeholder = "封存人称呼（可选）";

    const row1 = document.createElement("div");
    row1.className = "cg-form-grid";
    row1.append(
      makeCgField("胶囊标题", titleInput),
      makeCgField("封存人称呼（可选）", authorInput),
    );

    const contentInput = document.createElement("textarea");
    contentInput.className = "cg-textarea";
    contentInput.rows = 4;
    contentInput.maxLength = 400;
    contentInput.placeholder = "写下触发后才会揭晓的隐藏惊喜、彩蛋文案或约定（Bot 解锁前完全看不到）";

    const kwInput = document.createElement("input");
    kwInput.type = "text";
    kwInput.maxLength = 200;
    kwInput.placeholder = "逗号分隔，如：想你, 晚安, 彩蛋";

    const delayInput = document.createElement("input");
    delayInput.type = "number";
    delayInput.min = "0";
    delayInput.max = "43200";
    delayInput.value = "0";

    const triggerOnSel = document.createElement("select");
    [
      ["bot", "Bot 说到暗号时解锁"],
      ["user", "用户说到暗号时解锁"],
      ["any", "双方任意一人说到暗号解锁"],
    ].forEach(([v, t]) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = t;
      triggerOnSel.appendChild(o);
    });

    const trigRow = document.createElement("div");
    trigRow.className = "cg-form-grid-3";
    trigRow.append(
      makeCgField("触发暗号词（逗号分隔）", kwInput),
      makeCgField("延迟解锁（分钟，0 为不定时）", delayInput),
      makeCgField("谁的发言触发暗号", triggerOnSel),
    );

    const oneShotToggle = makeCgToggle("单次胶囊（解锁一次后自动消耗）", true);

    const submitRow = document.createElement("div");
    submitRow.className = "cg-seal-submit-row";
    const submitBtn = makeCgButton("封存惊喜胶囊", "mail-plus", "primary-button btn-shimmer", async () => {
      const content = contentInput.value.trim();
      const keywords = kwInput.value.trim();
      const delayMins = Math.max(0, Number(delayInput.value || 0));
      if (!content) {
        showToast("请填写要封存的惊喜内容", "error");
        contentInput.focus();
        return;
      }
      if (!keywords && delayMins <= 0) {
        showToast("请至少填写 1 个触发暗号词，或设置大于 0 的延迟分钟数", "error");
        return;
      }
      submitBtn.disabled = true;
      try {
        const res = await runChatGameAction("secret_capsule", "seal_capsule", {
          ...convPicker.readTarget(),
          title: titleInput.value.trim(),
          author_name: authorInput.value.trim(),
          content,
          trigger_keywords: keywords,
          delay_minutes: delayMins,
          trigger_on: triggerOnSel.value,
          one_shot: Boolean(oneShotToggle.input.checked),
        });
        if (res) {
          titleInput.value = "";
          contentInput.value = "";
          kwInput.value = "";
          delayInput.value = "0";
        }
      } finally {
        submitBtn.disabled = false;
      }
    });
    submitRow.append(
      createText("span", "暗号词与延迟分钟数可二选一或同时设置；命中暗号或到点聊到时自动弹出惊喜！", "field-hint"),
      submitBtn,
    );

    formWrap.append(
      convPicker.element,
      row1,
      makeCgField("隐藏惊喜内容（必填）", contentInput),
      trigRow,
      oneShotToggle.label,
      submitRow,
    );

    // Sealed & Unlocked Capsules Panel
    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const sealed = Array.isArray(detail.sealed_capsules) ? detail.sealed_capsules : [];
    const unlocked = Array.isArray(detail.unlocked_capsules) ? detail.unlocked_capsules : [];

    listPanel.appendChild(createText("span", `已封存待触发胶囊（${sealed.length}）`, "cg-sub-label"));
    const sealedList = document.createElement("div");
    sealedList.className = "cg-log-list";
    const modeLabels = { keyword: "暗号触发", timer: "定时解锁", hybrid: "暗号+定时" };
    const trigLabels = { bot: "Bot 触发", user: "用户触发", any: "双方触发" };

    if (!sealed.length) {
      sealedList.appendChild(createText("p", "暂无已封存的待触发胶囊。", "cg-empty-note"));
    } else {
      sealed.forEach((cap) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const cHead = document.createElement("div");
        cHead.className = "cg-batch-head";
        cHead.append(
          createText("span", cap.title || "神秘惊喜胶囊", "cg-batch-title"),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("secret_capsule", "delete_capsule", {
              capsule_id: cap.capsule_id,
              conversation_key: cap.conversation_key,
            });
          }),
        );
        const metaLine = createText("div", cap.conversation_label || cap.conversation_key, "cg-batch-meta");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(modeLabels[cap.mode] || "暗号", "gold"));
        if (cap.trigger_on) chips.appendChild(makeChip(trigLabels[cap.trigger_on] || cap.trigger_on));
        (Array.isArray(cap.trigger_keywords) ? cap.trigger_keywords : []).forEach((kw) => {
          chips.appendChild(makeCgPill(`暗号：${kw}`, "info"));
        });
        if (Number(cap.unlock_at) > 0) {
          chips.appendChild(makeChip(`定时：${formatCgTime(cap.unlock_at)}`));
        }
        chips.appendChild(makeChip(cap.one_shot === false ? "可重复触发" : "单次消耗"));
        const body = createText("p", cap.content || "", "cg-record-body");
        item.append(cHead, metaLine, chips, body);
        sealedList.appendChild(item);
      });
    }

    listPanel.append(sealedList, createText("span", `近期已解锁胶囊（${unlocked.length}）`, "cg-sub-label"));
    const unlockedList = document.createElement("div");
    unlockedList.className = "cg-log-list";
    if (!unlocked.length) {
      unlockedList.appendChild(createText("p", "暂无已解锁历史记录。", "cg-empty-note"));
    } else {
      unlocked.slice(0, 10).forEach((cap) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const cHead = document.createElement("div");
        cHead.className = "cg-batch-head";
        cHead.append(
          createText("span", cap.title || "已解锁胶囊", "cg-batch-title"),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("secret_capsule", "delete_capsule", {
              capsule_id: cap.capsule_id,
              conversation_key: cap.conversation_key,
            });
          }),
        );
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (cap.trigger_reason) chips.appendChild(makeCgPill(cap.trigger_reason, "accent"));
        if (cap.unlocked_at) chips.appendChild(makeChip(formatCgTime(cap.unlocked_at)));
        const metaLine = createText("div", cap.conversation_label || cap.conversation_key, "cg-batch-meta");
        const body = createText("p", cap.content || "", "cg-record-body");
        item.append(cHead, metaLine, chips, body);
        unlockedList.appendChild(item);
      });
    }
    listPanel.appendChild(unlockedList);

    split.append(formWrap, listPanel);
    actionCard.append(actionHead, split);
    container.replaceChildren(configCard, actionCard);
  }

  // -------------------------------------------------------------------------
  // SHARED HELPER: CONVERSATION RESET PANEL FOR V20 CHAT GAMES
  // -------------------------------------------------------------------------
  async function confirmAndResetChatSession(gameId, gameName, targetPayload, labelText = "") {
    const ok = await confirmAction({
      title: `重置「${gameName}」会话数据`,
      message: labelText
        ? `确定清空「${labelText}」在该玩法中的活跃回合与统计记录吗？自定义创意库不受影响。`
        : `确定重置所选目标会话在「${gameName}」中的活跃回合与记录吗？自定义创意库不受影响。`,
      label: "确认重置",
      danger: true,
    });
    if (!ok) return null;
    return runChatGameAction(gameId, "reset_conversation", targetPayload);
  }

  function buildQuickResetSessionForm(gameId, gameName, pickerKey, recentConvs, extraHint = "") {
    const formWrap = document.createElement("div");
    formWrap.className = "cg-action-form";
    const convPicker = createConversationPicker(pickerKey, recentConvs);
    const submitRow = document.createElement("div");
    submitRow.className = "cg-seal-submit-row";
    const hintText = extraHint || "若某个群聊或私聊卡在半途或想重新计分，可在此一键重置该会话状态（不影响自定义词库）。";
    const resetBtn = makeCgButton("重置目标会话", "rotate-ccw", "secondary-button danger-ghost", async () => {
      const target = convPicker.readTarget();
      if (!target.conversation_key && !target.session_id && !target.group_id) {
        showToast("请选择或填写要重置的目标会话", "error");
        return;
      }
      resetBtn.disabled = true;
      try {
        await confirmAndResetChatSession(gameId, gameName, target);
      } finally {
        resetBtn.disabled = false;
      }
    });
    submitRow.append(createText("span", hintText, "field-hint"), resetBtn);
    formWrap.append(convPicker.element, submitRow);
    return formWrap;
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 8: NUMBER BOMB (数字炸弹)
  // -------------------------------------------------------------------------
  function renderNumberBombWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "数字炸弹";
    const configCard = buildGameConfigCard("number_bomb", gameName, detail.config);
    const st = detail.stats || {};
    const categories = Array.isArray(detail.categories) ? detail.categories : [];
    const catMap = {};
    categories.forEach((c) => {
      catMap[c.id] = c.label;
    });

    // Overview & Active Rounds + Session Reset
    const liveCard = document.createElement("section");
    liveCard.className = "panel-card cg-section-card";
    const liveHead = document.createElement("div");
    liveHead.className = "cg-card-head";
    const liveTitle = document.createElement("div");
    liveTitle.append(
      createText("span", "实时区间监控（管理台全视野）· 活跃回合与会话重置", "eyebrow"),
      createText("h3", "进行中的数字炸弹 & 近期引爆记录"),
    );
    const liveStatsChips = document.createElement("div");
    liveStatsChips.className = "cg-chip-row";
    liveStatsChips.append(
      makeChip(`累计开局 ${st.total_rounds || 0}`),
      makeChip(`累计报数 ${st.total_guesses || 0}`),
      makeCgPill(`踩雷 ${st.total_booms || 0}（玩家 ${st.user_booms || 0} / Bot ${st.bot_booms || 0}）`, "gold"),
    );
    liveHead.append(liveTitle, liveStatsChips);

    const split = document.createElement("div");
    split.className = "cg-split-layout";

    const leftForm = buildQuickResetSessionForm(
      "number_bomb",
      gameName,
      "nb_reset",
      recentConvs,
      "可随时清理某个会话的进行中数字炸弹、引爆统计与抽卡去重历史。",
    );

    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const rounds = Array.isArray(detail.active_rounds) ? detail.active_rounds : [];
    listPanel.appendChild(createText("span", `活跃与近期炸弹局（${rounds.length}）`, "cg-sub-label"));
    const roundsList = document.createElement("div");
    roundsList.className = "cg-log-list";
    if (!rounds.length) {
      roundsList.appendChild(createText("p", "当前暂无数字炸弹对局；在聊天发 /game 炸弹 即可开一局。", "cg-empty-note"));
    } else {
      rounds.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const actBtns = document.createElement("div");
        actBtns.className = "cg-pool-action-btns";
        if (r.status === "active") {
          actBtns.appendChild(
            makeCgButton("取消本轮", "x", "secondary-button compact", () => {
              runChatGameAction("number_bomb", "cancel_round", { conversation_key: r.conversation_key });
            }),
          );
        }
        actBtns.appendChild(
          makeCgButton("重置会话", "rotate-ccw", "secondary-button compact danger-ghost", () => {
            confirmAndResetChatSession(
              "number_bomb",
              gameName,
              { conversation_key: r.conversation_key },
              r.conversation_label || r.conversation_key,
            );
          }),
        );
        rHead.append(createText("span", r.conversation_label || r.conversation_key, "cg-batch-title"), actBtns);

        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(
          makeCgPill(r.status === "active" ? "进行中" : "已引爆", r.status === "active" ? "accent" : "danger"),
        );
        chips.appendChild(makeCgPill(`安全区间 ${r.low} ~ ${r.high}`, "info"));
        if (Number.isFinite(Number(r.bomb))) {
          chips.appendChild(makeCgPill(`暗箱炸弹：${r.bomb}`, "gold"));
        }
        const guessCount = Array.isArray(r.guesses) ? r.guesses.length : Number(r.guess_count || 0);
        chips.appendChild(makeChip(`已报 ${guessCount} 次`));
        item.append(rHead, chips);
        if (r.drawn_card?.title || r.drawn_card?.text) {
          item.appendChild(
            createText(
              "p",
              `引爆方：${r.detonated_by || "未知"} · 彩蛋/惩罚卡「${r.drawn_card.title || ""}」：${r.drawn_card.text || ""}`,
              "cg-record-body",
            ),
          );
        }
        roundsList.appendChild(item);
      });
    }

    const booms = Array.isArray(detail.recent_booms) ? detail.recent_booms.slice(0, 6) : [];
    if (booms.length > 0) {
      listPanel.append(roundsList, createText("span", `近期引爆战报（${booms.length}）`, "cg-sub-label"));
      const boomList = document.createElement("div");
      boomList.className = "cg-log-list";
      booms.forEach((b) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const bHead = document.createElement("div");
        bHead.className = "cg-batch-head";
        bHead.append(
          createText("span", `${b.detonated_by || "玩家"} 踩中炸弹 ${b.bomb}`, "cg-batch-title"),
          makeChip(b.exploded_at ? formatCgTime(b.exploded_at) : `${b.guess_count || 0} 步`),
        );
        const metaLine = createText("div", b.conversation_label || b.conversation_key || "", "cg-batch-meta");
        item.append(bHead, metaLine);
        if (b.drawn_card?.text) {
          item.appendChild(createText("p", `🎴 ${b.drawn_card.title || "彩蛋卡"}：${b.drawn_card.text}`, "cg-record-body"));
        }
        boomList.appendChild(item);
      });
      listPanel.appendChild(boomList);
    } else {
      listPanel.appendChild(roundsList);
    }

    split.append(leftForm, listPanel);
    liveCard.append(liveHead, split);

    // Custom Cards Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置 28 张趣味彩蛋/惩罚卡 + 自定义卡片（支持私聊隔离）", "eyebrow"),
      createText("h3", "自定义彩蛋 / 惩罚卡工坊"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建彩蛋 / 惩罚卡", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("number_bomb_card", null, detail);
      }),
    );

    const builtinCards = Array.isArray(detail.builtin_cards)
      ? detail.builtin_cards
      : (Array.isArray(detail.builtin_items) ? detail.builtin_items : []);
    const customCards = Array.isArray(detail.custom_cards)
      ? detail.custom_cards
      : (Array.isArray(detail.custom_items) ? detail.custom_items : []);

    const strip = document.createElement("div");
    strip.className = "cg-builtin-strip";
    strip.append(
      createText("span", `内置 ${builtinCards.length || 28} 张卡片（趣味惩罚 / 轻松真心话 / 限时戏精 / 反转彩蛋）。`),
      makeChip(`自定义 ${customCards.length} 张`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customCards.length) {
      grid.appendChild(createText("p", "还没有自定义数字炸弹彩蛋/惩罚卡，点击右上角添加（可仅对指定私聊生效）。", "cg-empty-note"));
    } else {
      customCards.forEach((c) => {
        const card = document.createElement("article");
        card.className = c.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", c.title || "自定义卡片", "cg-pool-name"),
          makeCgPill(c.category_label || catMap[c.category] || c.category || "自定义", "info"),
        );
        const body = createText("p", c.text || "", "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (c.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(c.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("number_bomb_card", c, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("number_bomb", "delete_custom_item", { id: c.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, body, chips, cAct);
        grid.appendChild(card);
      });
    }

    workshopCard.append(wsHead, strip, grid);
    container.replaceChildren(configCard, liveCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 9: WOULD YOU RATHER (灵魂二选一)
  // -------------------------------------------------------------------------
  function renderWouldYouRatherWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "灵魂二选一";
    const configCard = buildGameConfigCard("would_you_rather", gameName, detail.config);
    const st = detail.stats || {};
    const categories = Array.isArray(detail.categories) ? detail.categories : [];
    const catMap = {};
    categories.forEach((c) => {
      catMap[c.id] = c.label;
    });

    const liveCard = document.createElement("section");
    liveCard.className = "panel-card cg-section-card";
    const liveHead = document.createElement("div");
    liveHead.className = "cg-card-head";
    const liveTitle = document.createElement("div");
    liveTitle.append(
      createText("span", "双向防剧透盲锁同步开牌 · 默契统计与会话重置", "eyebrow"),
      createText("h3", "活跃盲锁回合 & 近期开牌记录"),
    );
    const liveStats = document.createElement("div");
    liveStats.className = "cg-chip-row";
    liveStats.append(
      makeChip(`累计开牌 ${st.total_revealed || 0}`),
      makeCgPill(`全局默契率 ${st.global_match_rate || 0}%`, "gold"),
      makeChip(`即兴出题 ${st.total_ad_hoc || 0}`),
    );
    liveHead.append(liveTitle, liveStats);

    const split = document.createElement("div");
    split.className = "cg-split-layout";
    const leftForm = buildQuickResetSessionForm(
      "would_you_rather",
      gameName,
      "wyr_reset",
      recentConvs,
      "清空指定会话的未开牌二选一回合、连击与默契率统计（不影响自定义题库）。",
    );

    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const activeRounds = Array.isArray(detail.active_rounds) ? detail.active_rounds : [];
    listPanel.appendChild(createText("span", `等待开牌的二选一回合（${activeRounds.length}）`, "cg-sub-label"));
    const activeList = document.createElement("div");
    activeList.className = "cg-log-list";
    if (!activeRounds.length) {
      activeList.appendChild(createText("p", "当前暂无等待开牌的灵魂二选一回合。", "cg-empty-note"));
    } else {
      activeRounds.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("取消", "x", "secondary-button compact", () => {
            runChatGameAction("would_you_rather", "cancel_round", { conversation_key: r.conversation_key });
          }),
          makeCgButton("重置会话", "rotate-ccw", "secondary-button compact danger-ghost", () => {
            confirmAndResetChatSession(
              "would_you_rather",
              gameName,
              { conversation_key: r.conversation_key },
              r.conversation_label || r.conversation_key,
            );
          }),
        );
        rHead.append(createText("span", r.prompt || "灵魂二选一", "cg-batch-title"), btns);
        const body = createText("p", `A：${r.option_a || ""}  ｜  B：${r.option_b || ""}`, "cg-record-body");
        const metaLine = createText("div", r.conversation_label || r.conversation_key || "", "cg-batch-meta");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (r.category_label) chips.appendChild(makeChip(r.category_label));
        chips.appendChild(makeCgPill(r.user_locked ? "用户已盲锁" : "待用户锁选", r.user_locked ? "accent" : ""));
        chips.appendChild(makeCgPill(r.bot_locked ? "Bot 已盲锁" : "待 Bot 锁选", r.bot_locked ? "gold" : ""));
        item.append(rHead, body, metaLine, chips);
        activeList.appendChild(item);
      });
    }

    const reveals = Array.isArray(detail.recent_reveals) ? detail.recent_reveals.slice(0, 6) : [];
    listPanel.append(activeList, createText("span", `近期同步开牌（${reveals.length}）`, "cg-sub-label"));
    const revealList = document.createElement("div");
    revealList.className = "cg-log-list";
    if (!reveals.length) {
      revealList.appendChild(createText("p", "暂无近期灵魂二选一开牌记录。", "cg-empty-note"));
    } else {
      reveals.forEach((rev) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        rHead.append(
          createText("span", rev.prompt || "灵魂二选一", "cg-batch-title"),
          makeCgPill(rev.matched ? "默契合拍" : "观点碰撞", rev.matched ? "gold" : "info"),
        );
        item.append(
          rHead,
          createText("p", `用户选 ${rev.user_choice || "?"} ｜ Bot 选 ${rev.bot_choice || "?"}（A：${rev.option_a || ""} / B：${rev.option_b || ""}）`, "cg-record-body"),
          createText("div", `${rev.conversation_label || rev.conversation_key || ""}${rev.revealed_at ? ` · ${formatCgTime(rev.revealed_at)}` : ""}`, "cg-batch-meta"),
        );
        revealList.appendChild(item);
      });
    }
    listPanel.appendChild(revealList);
    split.append(leftForm, listPanel);
    liveCard.append(liveHead, split);

    // Custom Dilemmas Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置 48 道脑洞/日常/心动/荒诞题 + 自定义 A/B 题目（支持私聊专属）", "eyebrow"),
      createText("h3", "自定义灵魂二选一题库"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建二选一题目", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("wyr_dilemma", null, detail);
      }),
    );

    const builtins = Array.isArray(detail.builtin_dilemmas)
      ? detail.builtin_dilemmas
      : (Array.isArray(detail.builtin_items) ? detail.builtin_items : []);
    const customs = Array.isArray(detail.custom_dilemmas)
      ? detail.custom_dilemmas
      : (Array.isArray(detail.custom_items) ? detail.custom_items : []);

    const strip = document.createElement("div");
    strip.className = "cg-builtin-strip";
    strip.append(
      createText("span", `内置 ${builtins.length || 48} 道精选二选一（脑洞 / 日常 / 心动 / 荒诞）。`),
      makeChip(`自定义 ${customs.length} 题`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customs.length) {
      grid.appendChild(createText("p", "还没有自定义灵魂二选一题目，点击右上角添加（可限定仅指定私聊生效）。", "cg-empty-note"));
    } else {
      customs.forEach((d) => {
        const card = document.createElement("article");
        card.className = d.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", d.prompt || "灵魂二选一", "cg-pool-name"),
          makeCgPill(d.category_label || catMap[d.category] || d.category || "脑洞", "info"),
        );
        const abBox = document.createElement("div");
        abBox.className = "cg-wyr-options";
        abBox.append(
          createText("div", `A：${d.option_a || ""}`, "cg-wyr-opt"),
          createText("div", `B：${d.option_b || ""}`, "cg-wyr-opt"),
        );
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (d.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(d.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("wyr_dilemma", d, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("would_you_rather", "delete_custom_item", { id: d.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, abBox, chips, cAct);
        grid.appendChild(card);
      });
    }

    workshopCard.append(wsHead, strip, grid);
    container.replaceChildren(configCard, liveCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 10: IDIOM RELAY & FEIHUALING (成语接龙 / 飞花令)
  // -------------------------------------------------------------------------
  function renderIdiomRelayWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "成语接龙/飞花令";
    const configCard = buildGameConfigCard("idiom_relay", gameName, detail.config);
    const st = detail.stats || {};

    const liveCard = document.createElement("section");
    liveCard.className = "panel-card cg-section-card";
    const liveHead = document.createElement("div");
    liveHead.className = "cg-card-head";
    const liveTitle = document.createElement("div");
    liveTitle.append(
      createText("span", "成语接龙（精准/谐音）+ 诗词飞花令 · 活跃擂台监控", "eyebrow"),
      createText("h3", "进行中的接龙 / 飞花令 & 会话重置"),
    );
    const liveChips = document.createElement("div");
    liveChips.className = "cg-chip-row";
    liveChips.append(
      makeChip(`累计对局 ${st.total_matches || 0}`),
      makeChip(`成语 ${st.idiom_matches || 0} · 飞花令 ${st.feihualing_matches || 0}`),
      makeCgPill(`最高连击 ${st.best_streak || 0}`, "gold"),
    );
    liveHead.append(liveTitle, liveChips);

    const split = document.createElement("div");
    split.className = "cg-split-layout";
    const leftForm = buildQuickResetSessionForm(
      "idiom_relay",
      gameName,
      "idiom_reset",
      recentConvs,
      "清空指定会话的成语接龙/飞花令进行中回合与胜负连击记录（不影响自定义词库）。",
    );

    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const rounds = Array.isArray(detail.active_rounds) ? detail.active_rounds : [];
    listPanel.appendChild(createText("span", `活跃与近期擂台（${rounds.length}）`, "cg-sub-label"));
    const listWrap = document.createElement("div");
    listWrap.className = "cg-log-list";
    if (!rounds.length) {
      listWrap.appendChild(createText("p", "当前暂无进行中的成语接龙或飞花令。", "cg-empty-note"));
    } else {
      rounds.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        if (r.status === "active") {
          btns.appendChild(
            makeCgButton("取消本轮", "x", "secondary-button compact", () => {
              runChatGameAction("idiom_relay", "cancel_round", { conversation_key: r.conversation_key });
            }),
          );
        }
        btns.appendChild(
          makeCgButton("重置会话", "rotate-ccw", "secondary-button compact danger-ghost", () => {
            confirmAndResetChatSession(
              "idiom_relay",
              gameName,
              { conversation_key: r.conversation_key },
              r.conversation_label || r.conversation_key,
            );
          }),
        );
        const headline = r.mode === "feihualing"
          ? `飞花令「${r.theme_keyword || "?"}」字令`
          : `成语接龙 · 当前「${r.current_idiom || "—"}」`;
        rHead.append(createText("span", headline, "cg-batch-title"), btns);

        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(r.mode === "feihualing" ? "飞花令" : "成语接龙", "info"));
        chips.appendChild(makeCgPill(r.status === "active" ? "对局中" : "已结束", r.status === "active" ? "accent" : ""));
        if (r.mode === "idiom" && r.required_char) {
          chips.appendChild(makeCgPill(`需接：${r.required_char}${r.homophone ? "（谐音放水）" : ""}`, "gold"));
        }
        const hp = r.hp || {};
        chips.appendChild(makeChip(`HP 玩家 ${hp.user ?? 3} : Bot ${hp.bot ?? 3}`));
        chips.appendChild(makeChip(`连击 ${r.streak || 0}`));
        item.append(rHead, createText("div", r.conversation_label || r.conversation_key || "", "cg-batch-meta"), chips);
        listWrap.appendChild(item);
      });
    }
    listPanel.appendChild(listWrap);
    split.append(leftForm, listPanel);
    liveCard.append(liveHead, split);

    // Dual Workshop: Custom Starter Idioms + Custom Feihualing Themes
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置成语大词库 + 24 主题飞花令 + 私聊专属扩展", "eyebrow"),
      createText("h3", "自定义起手成语 & 飞花令主题工坊"),
    );
    wsHead.appendChild(wsTitle);

    const customIdioms = Array.isArray(detail.custom_idioms)
      ? detail.custom_idioms
      : (Array.isArray(detail.custom_items) ? detail.custom_items.filter((i) => i.kind === "idiom") : []);
    const customThemes = Array.isArray(detail.custom_themes)
      ? detail.custom_themes
      : (Array.isArray(detail.custom_items) ? detail.custom_items.filter((i) => i.kind === "theme") : []);

    // Sub 1: Custom Idioms
    const idiomsSub = document.createElement("div");
    idiomsSub.className = "cg-sub-workshop";
    const idiomsBar = document.createElement("div");
    idiomsBar.className = "cg-builtin-strip";
    idiomsBar.append(
      createText("span", `自定义起手成语（内置 ${detail.builtin_idiom_count || 957} 条标准四字成语 · 自定义 ${customIdioms.length} 条）`),
      makeCgButton("新建自定义成语", "plus", "primary-button compact btn-shimmer", () => {
        openCgItemDialog("idiom_relay_idiom", null, detail);
      }),
    );
    const idiomsGrid = document.createElement("div");
    idiomsGrid.className = "cg-items-grid";
    if (!customIdioms.length) {
      idiomsGrid.appendChild(createText("p", "还没有自定义起手成语，点击上方按钮添加（可限定仅指定私聊生效）。", "cg-empty-note"));
    } else {
      customIdioms.forEach((it) => {
        const card = document.createElement("article");
        card.className = it.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", it.idiom || "", "cg-pool-name"),
          makeChip(it.category || "custom"),
        );
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (it.first_pinyin || it.last_pinyin) {
          chips.appendChild(makeCgPill(`${it.first_pinyin || "?"} → ${it.last_pinyin || "?"}`, "info"));
        }
        if (it.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(it.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("idiom_relay_idiom", it, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("idiom_relay", "delete_custom_item", { id: it.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, chips, cAct);
        idiomsGrid.appendChild(card);
      });
    }
    idiomsSub.append(idiomsBar, idiomsGrid);

    // Sub 2: Custom Feihualing Themes
    const themesSub = document.createElement("div");
    themesSub.className = "cg-sub-workshop";
    const themesBar = document.createElement("div");
    themesBar.className = "cg-builtin-strip";
    const builtinThemesCount = Array.isArray(detail.builtin_themes) ? detail.builtin_themes.length : 24;
    themesBar.append(
      createText("span", `自定义飞花令主题令（内置 ${builtinThemesCount} 个古风诗词主题 · 自定义 ${customThemes.length} 个）`),
      makeCgButton("新建飞花令主题", "plus", "primary-button compact btn-shimmer", () => {
        openCgItemDialog("idiom_relay_theme", null, detail);
      }),
    );
    const themesGrid = document.createElement("div");
    themesGrid.className = "cg-items-grid";
    if (!customThemes.length) {
      themesGrid.appendChild(createText("p", "还没有自定义飞花令主题，点击上方按钮添加专属关键字与示例诗句。", "cg-empty-note"));
    } else {
      customThemes.forEach((th) => {
        const card = document.createElement("article");
        card.className = th.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", th.title || `「${th.keyword}」字令`, "cg-pool-name"),
          makeCgPill(`关键字：${th.keyword}`, "gold"),
        );
        const desc = createText("p", th.description || "", "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        const sampleCount = Array.isArray(th.sample_lines) ? th.sample_lines.length : 0;
        if (sampleCount > 0) chips.appendChild(makeChip(`${sampleCount} 句示例诗句`));
        if (th.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(th.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("idiom_relay_theme", th, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("idiom_relay", "delete_custom_item", { id: th.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, desc, chips, cAct);
        themesGrid.appendChild(card);
      });
    }
    themesSub.append(themesBar, themesGrid);

    workshopCard.append(wsHead, idiomsSub, themesSub);
    container.replaceChildren(configCard, liveCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 11: STORY RELAY (一句故事接龙)
  // -------------------------------------------------------------------------
  function renderStoryRelayWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "一句故事接龙";
    const configCard = buildGameConfigCard("story_relay", gameName, detail.config);
    const st = detail.stats || {};

    const liveCard = document.createElement("section");
    liveCard.className = "panel-card cg-section-card";
    const liveHead = document.createElement("div");
    liveHead.className = "cg-card-head";
    const liveTitle = document.createElement("div");
    liveTitle.append(
      createText("span", "一人一句轮流续写 · 终局反转装订归档", "eyebrow"),
      createText("h3", "进行中的故事接龙 & 近期完结归档"),
    );
    const liveChips = document.createElement("div");
    liveChips.className = "cg-chip-row";
    liveChips.append(
      makeChip(`累计开篇 ${st.total_started || 0}`),
      makeChip(`累计续写 ${st.total_sentences || 0} 句`),
      makeCgPill(`完结归档 ${st.total_archives || 0} 篇`, "gold"),
    );
    liveHead.append(liveTitle, liveChips);

    const split = document.createElement("div");
    split.className = "cg-split-layout";
    const leftForm = buildQuickResetSessionForm(
      "story_relay",
      gameName,
      "sr_reset",
      recentConvs,
      "重置将清除该会话进行中的故事草稿与历史归档（不影响自定义题材和开篇库）。",
    );

    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const activeStories = Array.isArray(detail.active_stories) ? detail.active_stories : [];
    listPanel.appendChild(createText("span", `进行中的故事（${activeStories.length}）`, "cg-sub-label"));
    const activeList = document.createElement("div");
    activeList.className = "cg-log-list";
    if (!activeStories.length) {
      activeList.appendChild(createText("p", "当前没有进行中的故事接龙，在聊天发 /game 故事 即可起笔。", "cg-empty-note"));
    } else {
      activeStories.forEach((story) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("取消本篇", "x", "secondary-button compact", () => {
            runChatGameAction("story_relay", "cancel_story", { conversation_key: story.conversation_key });
          }),
          makeCgButton("重置会话", "rotate-ccw", "secondary-button compact danger-ghost", () => {
            confirmAndResetChatSession(
              "story_relay",
              gameName,
              { conversation_key: story.conversation_key, include_archive: true },
              story.conversation_label || story.conversation_key,
            );
          }),
        );
        rHead.append(createText("span", `${story.genre_badge || story.genre || "故事接龙"}`, "cg-batch-title"), btns);
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(`第 ${story.turn_count || 0} / ${story.target_length || 8} 句`, "info"));
        chips.appendChild(makeCgPill(story.expected_speaker === "bot" ? "待 Bot 续写" : "待玩家续写", "accent"));
        if (Array.isArray(story.contributors) && story.contributors.length) {
          chips.appendChild(makeChip(`执笔：${story.contributors.join("、")}`));
        }
        item.append(rHead, createText("div", story.conversation_label || story.conversation_key || "", "cg-batch-meta"), chips);
        activeList.appendChild(item);
      });
    }

    const archives = Array.isArray(detail.recent_archives) ? detail.recent_archives.slice(0, 6) : [];
    listPanel.append(activeList, createText("span", `近期完结归档（${archives.length}）`, "cg-sub-label"));
    const arcList = document.createElement("div");
    arcList.className = "cg-log-list";
    if (!archives.length) {
      arcList.appendChild(createText("p", "暂无已归档完结故事。", "cg-empty-note"));
    } else {
      archives.forEach((arc) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const aHead = document.createElement("div");
        aHead.className = "cg-batch-head";
        aHead.append(
          createText("span", `《${arc.title || "无题怪诞故事"}》`, "cg-batch-title"),
          makeCgPill(arc.genre_badge || arc.genre || "", "gold"),
        );
        item.append(
          aHead,
          createText(
            "div",
            `${arc.conversation_label || arc.conversation_key || ""} · ${arc.turn_count || 0} 句${arc.completed_at ? ` · ${formatCgTime(arc.completed_at)}` : ""}`,
            "cg-batch-meta",
          ),
        );
        arcList.appendChild(item);
      });
    }
    listPanel.appendChild(arcList);
    split.append(leftForm, listPanel);
    liveCard.append(liveHead, split);

    // Custom Genres & Openers Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置 6 大题材 · 36 个氛围开篇钩子 + 自定义专属题材/开篇", "eyebrow"),
      createText("h3", "自定义故事题材 & 开篇钩子工坊"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建题材 / 开篇", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("story_relay_opener", null, detail);
      }),
    );

    const builtinOpenersCount = Array.isArray(detail.builtin_openers) ? detail.builtin_openers.length : 36;
    const customItems = Array.isArray(detail.custom_items) ? detail.custom_items : [];
    const strip = document.createElement("div");
    strip.className = "cg-builtin-strip";
    strip.append(
      createText("span", `内置 ${builtinOpenersCount} 个故事开篇（悬疑探案 / 甜宠日常 / 沙雕离谱 / 克苏鲁低语 / 星际漫游 / 古风奇谈）。`),
      makeChip(`自定义 ${customItems.length} 条`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customItems.length) {
      grid.appendChild(createText("p", "还没有自定义故事题材或开篇钩子，点击右上角添加（可限定仅指定私聊触发）。", "cg-empty-note"));
    } else {
      customItems.forEach((op) => {
        const card = document.createElement("article");
        card.className = op.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", op.title_seed || op.genre || "自定义故事", "cg-pool-name"),
          makeCgPill(op.badge || op.genre || "自定义", "info"),
        );
        const body = createText("p", op.opening || "", "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (op.description) chips.appendChild(makeChip(op.description));
        if (op.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(op.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("story_relay_opener", op, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("story_relay", "delete_custom_item", { id: op.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, body, chips, cAct);
        grid.appendChild(card);
      });
    }

    workshopCard.append(wsHead, strip, grid);
    container.replaceChildren(configCard, liveCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 12: EMOJI CHARADES (Emoji 猜词大作战)
  // -------------------------------------------------------------------------
  function renderEmojiCharadesWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "Emoji猜词大作战";
    const configCard = buildGameConfigCard("emoji_charades", gameName, detail.config);
    const st = detail.stats || {};

    const liveCard = document.createElement("section");
    liveCard.className = "panel-card cg-section-card";
    const liveHead = document.createElement("div");
    liveHead.className = "cg-card-head";
    const liveTitle = document.createElement("div");
    liveTitle.append(
      createText("span", "双向出题猜词（Bot 出题 / 玩家出题 Bot 猜）· 活跃回合监控", "eyebrow"),
      createText("h3", "进行中的 Emoji 猜词 & 会话重置"),
    );
    const liveChips = document.createElement("div");
    liveChips.className = "cg-chip-row";
    liveChips.append(
      makeChip(`累计开局 ${st.total_rounds || 0}`),
      makeCgPill(`猜中 ${st.total_solved || 0}`, "accent"),
      makeChip(`玩家出题 ${st.user_hosts_rounds || 0}`),
    );
    liveHead.append(liveTitle, liveChips);

    const split = document.createElement("div");
    split.className = "cg-split-layout";
    const leftForm = buildQuickResetSessionForm(
      "emoji_charades",
      gameName,
      "ec_reset",
      recentConvs,
      "重置指定会话的 Emoji 猜词回合、积分与历史去重记录（不影响自定义谜题库）。",
    );

    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const activeRounds = Array.isArray(detail.active_rounds) ? detail.active_rounds : [];
    listPanel.appendChild(createText("span", `活跃与近期猜词回合（${activeRounds.length}）`, "cg-sub-label"));
    const listWrap = document.createElement("div");
    listWrap.className = "cg-log-list";
    if (!activeRounds.length) {
      listWrap.appendChild(createText("p", "当前暂无进行中的 Emoji 猜词回合，发送 /game emoji 即可开题。", "cg-empty-note"));
    } else {
      activeRounds.forEach((r) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const rHead = document.createElement("div");
        rHead.className = "cg-batch-head";
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        if (r.status === "active") {
          btns.appendChild(
            makeCgButton("取消本轮", "x", "secondary-button compact", () => {
              runChatGameAction("emoji_charades", "cancel_round", { conversation_key: r.conversation_key });
            }),
          );
        }
        btns.appendChild(
          makeCgButton("重置会话", "rotate-ccw", "secondary-button compact danger-ghost", () => {
            confirmAndResetChatSession(
              "emoji_charades",
              gameName,
              { conversation_key: r.conversation_key },
              r.conversation_label || r.conversation_key,
            );
          }),
        );
        rHead.append(createText("span", r.emojis || "🧩 Emoji 猜词", "cg-batch-title cg-emoji-headline"), btns);

        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(r.mode === "user_hosts" ? "玩家出题 → Bot 猜" : "Bot 出题 → 玩家猜", "info"));
        chips.appendChild(makeCgPill(r.status === "active" ? "竞猜中" : (r.status === "solved" ? "已猜中" : "已结束"), r.status === "active" ? "accent" : "gold"));
        if (r.category) chips.appendChild(makeChip(r.category));
        if (r.answer) chips.appendChild(makeCgPill(`谜底：${r.answer}`, "gold"));
        chips.appendChild(makeChip(`尝试 ${r.tries_used || 0}/${r.max_tries || 6}`));
        item.append(rHead, createText("div", r.conversation_label || r.conversation_key || "", "cg-batch-meta"), chips);
        listWrap.appendChild(item);
      });
    }
    listPanel.appendChild(listWrap);
    split.append(leftForm, listPanel);
    liveCard.append(liveHead, split);

    // Custom Emoji Puzzles Workshop
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "内置 66 道 Emoji 谜题 + 自定义表情串谜题（支持别名与私聊专属）", "eyebrow"),
      createText("h3", "自定义 Emoji 猜词题库"),
    );
    wsHead.append(
      wsTitle,
      makeCgButton("新建 Emoji 谜题", "plus", "primary-button btn-shimmer", () => {
        openCgItemDialog("emoji_charades_puzzle", null, detail);
      }),
    );

    const builtins = Array.isArray(detail.builtin_puzzles) ? detail.builtin_puzzles : [];
    const customs = Array.isArray(detail.custom_puzzles)
      ? detail.custom_puzzles
      : (Array.isArray(detail.custom_items) ? detail.custom_items : []);
    const strip = document.createElement("div");
    strip.className = "cg-builtin-strip";
    strip.append(
      createText("span", `内置 ${builtins.length || 66} 道谜题（电影动漫 / 成语俗语 / 日常美食 / 生活物品 / 动物自然 / 游戏流行）。`),
      makeChip(`自定义 ${customs.length} 道`),
    );

    const grid = document.createElement("div");
    grid.className = "cg-items-grid";
    if (!customs.length) {
      grid.appendChild(createText("p", "还没有自定义 Emoji 猜词题目，点击右上角添加（支持专属内部梗与私聊隔离）。", "cg-empty-note"));
    } else {
      customs.forEach((p) => {
        const card = document.createElement("article");
        card.className = p.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", p.emojis || "", "cg-pool-name cg-emoji-headline"),
          makeCgPill(p.category || "自定义", "info"),
        );
        const ansLine = createText("p", `谜底：${p.answer || ""}${p.hint ? ` · 提示：${p.hint}` : ""}`, "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        (Array.isArray(p.aliases) ? p.aliases : []).forEach((al) => chips.appendChild(makeChip(`别名：${al}`)));
        if (p.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(p.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("emoji_charades_puzzle", p, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("emoji_charades", "delete_custom_item", { id: p.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, ansLine, chips, cAct);
        grid.appendChild(card);
      });
    }

    workshopCard.append(wsHead, strip, grid);
    container.replaceChildren(configCard, liveCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // WORKBENCH 13: DAILY QUEST (日常心动悬赏)
  // -------------------------------------------------------------------------
  function renderDailyQuestWorkbench(container, meta, detail, recentConvs, privateConvs) {
    const gameName = meta?.name || "日常心动悬赏";
    const configCard = buildGameConfigCard("daily_quest", gameName, detail.config);
    const st = detail.stats || {};

    // Starlight Ledger & Adjust / Reset Card
    const liveCard = document.createElement("section");
    liveCard.className = "panel-card cg-section-card";
    const liveHead = document.createElement("div");
    liveHead.className = "cg-card-head";
    const liveTitle = document.createElement("div");
    liveTitle.append(
      createText("span", "日常悬赏集星 · 连续打卡 · 星光商店兑换（可联动扭蛋券包）", "eyebrow"),
      createText("h3", "星光账本调整 & 会话进度总览"),
    );
    const liveChips = document.createElement("div");
    liveChips.className = "cg-chip-row";
    liveChips.append(
      makeChip(`领任务 ${st.total_drawn || 0}`),
      makeCgPill(`已完成 ${st.total_completed || 0}`, "accent"),
      makeCgPill(`累计星光 ${st.total_stars_earned || 0}★`, "gold"),
      makeChip(`已兑换 ${st.total_redeemed || 0}`),
    );
    liveHead.append(liveTitle, liveChips);

    const split = document.createElement("div");
    split.className = "cg-split-layout";

    // Left: Adjust Stars + Reset Session
    const formWrap = document.createElement("div");
    formWrap.className = "cg-action-form";
    const convPicker = createConversationPicker("dq_ledger", recentConvs);

    const deltaInput = document.createElement("input");
    deltaInput.type = "number";
    deltaInput.min = "-100";
    deltaInput.max = "100";
    deltaInput.step = "1";
    deltaInput.value = "3";

    const reasonInput = document.createElement("input");
    reasonInput.type = "text";
    reasonInput.maxLength = 80;
    reasonInput.placeholder = "例如：周末全勤奖励 / 手动补发星光";

    const adjustRow = document.createElement("div");
    adjustRow.className = "cg-form-grid";
    adjustRow.append(
      makeCgField("星光增减（正数发放 / 负数扣除）", deltaInput),
      makeCgField("变动原因（可选）", reasonInput),
    );

    const actionRow = document.createElement("div");
    actionRow.className = "cg-seal-submit-row";
    const actionBtns = document.createElement("div");
    actionBtns.className = "cg-pool-action-btns";

    const adjustBtn = makeCgButton("调整星光", "sparkles", "primary-button compact btn-shimmer", async () => {
      const target = convPicker.readTarget();
      const delta = Number.parseInt(deltaInput.value, 10);
      if (!Number.isFinite(delta) || delta === 0) {
        showToast("请输入非零整数星光增减值", "error");
        deltaInput.focus();
        return;
      }
      if (!target.conversation_key && !target.session_id && !target.group_id) {
        showToast("请选择或输入目标会话", "error");
        return;
      }
      adjustBtn.disabled = true;
      try {
        const res = await runChatGameAction("daily_quest", "adjust_stars", {
          ...target,
          delta,
          reason: reasonInput.value.trim() || "管理员星光调整",
        });
        if (res) reasonInput.value = "";
      } finally {
        adjustBtn.disabled = false;
      }
    });

    const resetBtn = makeCgButton("重置会话账本", "rotate-ccw", "secondary-button compact danger-ghost", async () => {
      const target = convPicker.readTarget();
      if (!target.conversation_key && !target.session_id && !target.group_id) {
        showToast("请选择或输入要重置的目标会话", "error");
        return;
      }
      resetBtn.disabled = true;
      try {
        await confirmAndResetChatSession("daily_quest", gameName, target);
      } finally {
        resetBtn.disabled = false;
      }
    });

    actionBtns.append(adjustBtn, resetBtn);
    actionRow.append(
      createText("span", "支持实时发放/扣除会话星光，或重置某会话的悬赏任务与星光账本。", "field-hint"),
      actionBtns,
    );
    formWrap.append(convPicker.element, adjustRow, actionRow);

    // Right: Conversation Ledgers
    const listPanel = document.createElement("div");
    listPanel.className = "cg-list-panel";
    const convs = Array.isArray(detail.conversations) ? detail.conversations : [];
    listPanel.appendChild(createText("span", `会话星光账本（${convs.length}）`, "cg-sub-label"));
    const convList = document.createElement("div");
    convList.className = "cg-log-list";
    if (!convs.length) {
      convList.appendChild(createText("p", "暂无日常悬赏打卡记录，聊天发送 /game 悬赏 即可领取今日悬赏。", "cg-empty-note"));
    } else {
      convs.slice(0, 10).forEach((c) => {
        const item = document.createElement("div");
        item.className = "cg-record-item";
        const cHead = document.createElement("div");
        cHead.className = "cg-batch-head";
        cHead.append(
          createText("span", c.conversation_label || c.conversation_key, "cg-batch-title"),
          makeCgButton("重置", "rotate-ccw", "secondary-button compact danger-ghost", () => {
            confirmAndResetChatSession(
              "daily_quest",
              gameName,
              { conversation_key: c.conversation_key },
              c.conversation_label || c.conversation_key,
            );
          }),
        );
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(`⭐ ${c.stars || 0} 星光`, "gold"));
        chips.appendChild(makeChip(`打卡 ${c.stamps || 0} 次`));
        chips.appendChild(makeChip(`连续 ${c.streak_days || 0} 天（最高 ${c.best_streak_days || 0}）`));
        const activeQ = Array.isArray(c.active_quests) ? c.active_quests : [];
        if (activeQ.length > 0) {
          chips.appendChild(makeCgPill(`进行中 ${activeQ.length} 项`, "accent"));
        }
        item.append(cHead, chips);
        if (activeQ.length > 0) {
          const names = activeQ.map((q) => `「${q.title || q.description || "悬赏"}」(${q.stars || 1}★)`).join("、");
          item.appendChild(createText("p", `当前任务：${names}`, "cg-record-body"));
        }
        convList.appendChild(item);
      });
    }
    listPanel.appendChild(convList);
    split.append(formWrap, listPanel);
    liveCard.append(liveHead, split);

    // Dual Custom Workshop: Quests + Starlight Rewards
    const workshopCard = document.createElement("section");
    workshopCard.className = "panel-card cg-section-card";
    const wsHead = document.createElement("div");
    wsHead.className = "cg-card-head";
    const wsTitle = document.createElement("div");
    wsTitle.append(
      createText("span", "自定义悬赏任务池 & 星光兑换商店（支持仅指定私聊生效）", "eyebrow"),
      createText("h3", "自定义悬赏任务 & 星光奖励工坊"),
    );
    wsHead.appendChild(wsTitle);

    const customQuests = Array.isArray(detail.custom_quests) ? detail.custom_quests : [];
    const customRewards = Array.isArray(detail.custom_rewards) ? detail.custom_rewards : [];
    const builtinQCount = Array.isArray(detail.builtin_quests) ? detail.builtin_quests.length : 28;
    const builtinRCount = Array.isArray(detail.builtin_rewards) ? detail.builtin_rewards.length : 8;

    // Sub 1: Custom Quests
    const qSub = document.createElement("div");
    qSub.className = "cg-sub-workshop";
    const qBar = document.createElement("div");
    qBar.className = "cg-builtin-strip";
    qBar.append(
      createText("span", `自定义日常悬赏（内置 ${builtinQCount} 项日常悬赏 · 自定义 ${customQuests.length} 项）`),
      makeCgButton("新建自定义悬赏", "plus", "primary-button compact btn-shimmer", () => {
        openCgItemDialog("daily_quest_quest", null, detail);
      }),
    );
    const qGrid = document.createElement("div");
    qGrid.className = "cg-items-grid";
    if (!customQuests.length) {
      qGrid.appendChild(createText("p", "还没有自定义日常悬赏任务，点击上方按钮添加专属打卡任务。", "cg-empty-note"));
    } else {
      customQuests.forEach((q) => {
        const card = document.createElement("article");
        card.className = q.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", q.title || "自定义悬赏", "cg-pool-name"),
          makeCgPill(`+${q.stars || 2}★`, "gold"),
        );
        const body = createText("p", q.description || "", "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        if (q.category) chips.appendChild(makeChip(q.category));
        if (q.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(q.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("daily_quest_quest", q, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("daily_quest", "delete_custom_quest", { id: q.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, body, chips, cAct);
        qGrid.appendChild(card);
      });
    }
    qSub.append(qBar, qGrid);

    // Sub 2: Custom Starlight Rewards
    const rSub = document.createElement("div");
    rSub.className = "cg-sub-workshop";
    const rBar = document.createElement("div");
    rBar.className = "cg-builtin-strip";
    rBar.append(
      createText("span", `自定义星光商店奖励（内置 ${builtinRCount} 项星光奖励 · 自定义 ${customRewards.length} 项）`),
      makeCgButton("新建星光奖励", "plus", "primary-button compact btn-shimmer", () => {
        openCgItemDialog("daily_quest_reward", null, detail);
      }),
    );
    const rGrid = document.createElement("div");
    rGrid.className = "cg-items-grid";
    if (!customRewards.length) {
      rGrid.appendChild(createText("p", "还没有自定义星光奖励，点击上方按钮定制兑换特权或联动发券奖励。", "cg-empty-note"));
    } else {
      const rwTypeMap = { privilege: "特权兑换", coupon: "联动发券", custom: "自定义奖励" };
      customRewards.forEach((rw) => {
        const card = document.createElement("article");
        card.className = rw.enabled !== false ? "cg-item-card" : "cg-item-card is-disabled";
        const cHead = document.createElement("div");
        cHead.className = "cg-pool-head";
        cHead.append(
          createText("div", rw.name || "星光奖励", "cg-pool-name"),
          makeCgPill(`消耗 ${rw.cost_stars || 5}★`, "gold"),
        );
        const body = createText("p", rw.description || "", "cg-pool-desc");
        const chips = document.createElement("div");
        chips.className = "cg-chip-row";
        chips.appendChild(makeCgPill(rwTypeMap[rw.reward_type] || rw.reward_type || "特权兑换", "info"));
        if (rw.coupon_hook?.grant_coupon) {
          chips.appendChild(makeCgPill(`自动发放 ${rarityDisplayLabel(rw.coupon_hook.rarity || "rare")}`, rarityPillVariant(rw.coupon_hook.rarity || "rare")));
        }
        if (rw.enabled === false) chips.appendChild(makeChip("已停用"));

        const cAct = document.createElement("div");
        cAct.className = "cg-pool-actions";
        cAct.appendChild(makeScopeBadge(rw.private_targets, privateConvs));
        const btns = document.createElement("div");
        btns.className = "cg-pool-action-btns";
        btns.append(
          makeCgButton("编辑", "pencil", "secondary-button compact", () => openCgItemDialog("daily_quest_reward", rw, detail)),
          makeCgButton("删除", "trash-2", "secondary-button compact danger-ghost", () => {
            runChatGameAction("daily_quest", "delete_custom_reward", { id: rw.id });
          }),
        );
        cAct.appendChild(btns);
        card.append(cHead, body, chips, cAct);
        rGrid.appendChild(card);
      });
    }
    rSub.append(rBar, rGrid);

    workshopCard.append(wsHead, qSub, rSub);
    container.replaceChildren(configCard, liveCard, workshopCard);
  }

  // -------------------------------------------------------------------------
  // UNIVERSAL CUSTOM ITEM DIALOG (#cgItemDialog) FOR ALL 13 CHAT GAMES
  // (JS validation only — NEVER sets HTML5 `required` so Cancel/×/Esc/Backdrop
  //  always close smoothly without validation traps!)
  // -------------------------------------------------------------------------
  function openCgItemDialog(kind, existingItem, detail) {
    const dlg = document.getElementById("cgItemDialog");
    const fieldsHost = document.getElementById("cgItemFields");
    const scopeHost = document.getElementById("cgItemPrivateScopeMount");
    const titleEl = document.getElementById("cgItemDialogTitle");
    const eyebrowEl = document.getElementById("cgItemDialogEyebrow");
    const iconWrap = document.getElementById("cgItemDialogIconWrap");
    if (!dlg || !fieldsHost || !scopeHost) return;

    const isEdit = Boolean(existingItem);
    const privateConvs = getPrivateConversations(chatGamesSnapshot);
    const scopeCtrl = createPrivateScopePicker(existingItem?.private_targets || [], privateConvs);
    scopeHost.replaceChildren(scopeCtrl.element);

    let gameId = "";
    let action = "";
    let iconName = "sparkles";
    let eyebrow = "自定义工坊";
    let title = isEdit ? "编辑自定义条目" : "新建自定义条目";
    let readFields = () => ({ ok: false, error: "未知表单" });

    fieldsHost.replaceChildren();

    if (kind === "taboo_word") {
      gameId = "taboo_trap";
      action = "save_custom_word";
      iconName = "bomb";
      eyebrow = "禁词地雷 · 自定义词库";
      title = isEdit ? "编辑自定义禁词" : "新建自定义禁词";

      const wordInput = document.createElement("input");
      wordInput.type = "text";
      wordInput.maxLength = 20;
      wordInput.placeholder = "1-20 个字符，如：绝对 / 晚安";
      wordInput.value = existingItem?.word || "";

      const catSel = document.createElement("select");
      const cats = Array.isArray(detail?.categories) && detail.categories.length
        ? detail.categories
        : [
          { id: "daily", label: "高频口头禅" },
          { id: "emotion", label: "情绪与态度" },
          { id: "companion", label: "互动与称呼" },
          { id: "custom", label: "自定义分类" },
        ];
      cats.forEach((c) => {
        const o = document.createElement("option");
        o.value = c.id;
        o.textContent = c.label;
        catSel.appendChild(o);
      });
      if (![...catSel.options].some((o) => o.value === "custom")) {
        const o = document.createElement("option");
        o.value = "custom";
        o.textContent = "自定义分类";
        catSel.appendChild(o);
      }
      catSel.value = existingItem?.category || "custom";

      const enabledToggle = makeCgToggle("启用此自定义禁词", existingItem ? existingItem.enabled !== false : true);
      const grid = document.createElement("div");
      grid.className = "cg-form-grid";
      grid.append(makeCgField("禁词内容（必填）", wordInput), makeCgField("词库分类", catSel));
      fieldsHost.append(grid, enabledToggle.label);

      readFields = () => {
        const word = wordInput.value.trim();
        if (!word) return { ok: false, error: "禁词内容不能为空" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            word,
            category: catSel.value || "custom",
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "taboo_penalty") {
      gameId = "taboo_trap";
      action = "save_custom_penalty";
      iconName = "bomb";
      eyebrow = "禁词地雷 · 自定义惩罚卡";
      title = isEdit ? "编辑自定义惩罚 / 彩蛋卡" : "新建自定义惩罚 / 彩蛋卡";

      const textInput = document.createElement("textarea");
      textInput.className = "cg-textarea";
      textInput.rows = 4;
      textInput.maxLength = 180;
      textInput.placeholder = "例如：用撒娇语气认真夸对方三句不重样！";
      textInput.value = existingItem?.text || "";

      const enabledToggle = makeCgToggle("启用此惩罚 / 彩蛋卡", existingItem ? existingItem.enabled !== false : true);
      fieldsHost.append(makeCgField("惩罚 / 彩蛋卡文案（必填）", textInput), enabledToggle.label);

      readFields = () => {
        const text = textInput.value.trim();
        if (!text) return { ok: false, error: "惩罚/彩蛋卡内容不能为空" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            text,
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "coupon") {
      gameId = "coupon_pouch";
      action = "save_custom_coupon";
      iconName = "ticket";
      eyebrow = "心动扭蛋券包 · 自定义卡池";
      title = isEdit ? "编辑自定义兑换券" : "新建自定义兑换券";

      const nameInput = document.createElement("input");
      nameInput.type = "text";
      nameInput.maxLength = 40;
      nameInput.placeholder = "例如：周末点歌优先券";
      nameInput.value = existingItem?.name || "";

      const raritySel = document.createElement("select");
      [
        ["common", "常规券 (common)"],
        ["rare", "稀有券 (rare)"],
        ["ssr", "SSR 闪卡券 (ssr)"],
      ].forEach(([v, t]) => {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = t;
        raritySel.appendChild(o);
      });
      raritySel.value = existingItem?.rarity || "rare";

      const descInput = document.createElement("textarea");
      descInput.className = "cg-textarea";
      descInput.rows = 3;
      descInput.maxLength = 200;
      descInput.placeholder = "说明亮出这张券后要兑现什么互动效果";
      descInput.value = existingItem?.description || "";

      const enabledToggle = makeCgToggle("启用此自定义兑换券", existingItem ? existingItem.enabled !== false : true);
      const grid = document.createElement("div");
      grid.className = "cg-form-grid";
      grid.append(makeCgField("兑换券名称（必填）", nameInput), makeCgField("稀有度", raritySel));
      fieldsHost.append(grid, makeCgField("券面效果说明（必填）", descInput), enabledToggle.label);

      readFields = () => {
        const name = nameInput.value.trim();
        const description = descInput.value.trim();
        if (!name) return { ok: false, error: "兑换券名称不能为空" };
        if (!description) return { ok: false, error: "请填写券面效果说明" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            name,
            rarity: raritySel.value || "common",
            description,
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "fortune_slip") {
      gameId = "daily_fortune";
      action = "save_custom_slip";
      iconName = "sparkles";
      eyebrow = "每日奇遇签 · 自定义签筒";
      title = isEdit ? "编辑自定义奇遇签" : "新建自定义奇遇签";

      const tiers = Array.isArray(detail?.tiers) && detail.tiers.length
        ? detail.tiers
        : ["SSR隐藏金签", "上上签", "大吉", "中吉", "小吉", "奇遇签"];
      const tierSel = document.createElement("select");
      tiers.forEach((t) => {
        const o = document.createElement("option");
        o.value = t;
        o.textContent = t;
        tierSel.appendChild(o);
      });
      tierSel.value = existingItem?.tier || "大吉";

      const slipTitleInput = document.createElement("input");
      slipTitleInput.type = "text";
      slipTitleInput.maxLength = 32;
      slipTitleInput.placeholder = "例如：星河糖霜日";
      slipTitleInput.value = existingItem?.title || "";

      const poemInput = document.createElement("input");
      poemInput.type = "text";
      poemInput.maxLength = 120;
      poemInput.placeholder = "如：轻风拂过晚云边，今日好事自上门";
      poemInput.value = existingItem?.poem || "";

      const itemInput = document.createElement("input");
      itemInput.type = "text";
      itemInput.maxLength = 40;
      itemInput.placeholder = "例如：温热桂花拿铁";
      itemInput.value = existingItem?.lucky_item || "";

      const colorInput = document.createElement("input");
      colorInput.type = "text";
      colorInput.maxLength = 32;
      colorInput.placeholder = "例如：香槟金";
      colorInput.value = existingItem?.lucky_color || "";

      const questInput = document.createElement("textarea");
      questInput.className = "cg-textarea";
      questInput.rows = 2;
      questInput.maxLength = 140;
      questInput.placeholder = "今天可以一起完成的小互动任务";
      questInput.value = existingItem?.micro_quest || "";

      const adviceInput = document.createElement("input");
      adviceInput.type = "text";
      adviceInput.maxLength = 160;
      adviceInput.placeholder = "一句温柔或俏皮的今日寄语";
      adviceInput.value = existingItem?.advice || "";

      const enabledToggle = makeCgToggle("启用此自定义签文", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid";
      row1.append(makeCgField("签等级", tierSel), makeCgField("签标题（必填）", slipTitleInput));
      const row2 = document.createElement("div");
      row2.className = "cg-form-grid";
      row2.append(makeCgField("幸运物", itemInput), makeCgField("幸运色", colorInput));

      fieldsHost.append(
        row1,
        makeCgField("签诗（必填）", poemInput),
        row2,
        makeCgField("今日微任务（必填）", questInput),
        makeCgField("解签寄语", adviceInput),
        enabledToggle.label,
      );

      readFields = () => {
        const stitle = slipTitleInput.value.trim();
        const poem = poemInput.value.trim();
        const micro_quest = questInput.value.trim();
        if (!stitle) return { ok: false, error: "签标题不能为空" };
        if (!poem) return { ok: false, error: "签诗不能为空" };
        if (!micro_quest) return { ok: false, error: "今日微任务不能为空" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            tier: tierSel.value,
            title: stitle,
            poem,
            lucky_item: itemInput.value.trim() || "星光书签",
            lucky_color: colorInput.value.trim() || "暖金色",
            micro_quest,
            advice: adviceInput.value.trim() || "保持好心情，今天会收到小小惊喜。",
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "telepathy_prompt") {
      gameId = "telepathy_sync";
      action = "save_custom_prompt";
      iconName = "heart-handshake";
      eyebrow = "心灵感应盲答 · 自定义题库";
      title = isEdit ? "编辑自定义默契题" : "新建自定义默契题";

      const cats = Array.isArray(detail?.categories) && detail.categories.length
        ? detail.categories
        : [
          { id: "daily", label: "日常瞬间" },
          { id: "taste", label: "口味偏好" },
          { id: "brainhole", label: "奇思脑洞" },
          { id: "companion", label: "陪伴默契" },
        ];
      const catSel = document.createElement("select");
      cats.forEach((c) => {
        const o = document.createElement("option");
        o.value = c.id;
        o.textContent = c.label;
        catSel.appendChild(o);
      });
      catSel.value = existingItem?.category || "companion";

      const qInput = document.createElement("textarea");
      qInput.className = "cg-textarea";
      qInput.rows = 3;
      qInput.maxLength = 200;
      qInput.placeholder = "例如：如果突然多出一天假期，最想立刻去做什么？";
      qInput.value = existingItem?.question || "";

      const optsInput = document.createElement("input");
      optsInput.type = "text";
      optsInput.maxLength = 240;
      optsInput.placeholder = "可选，用 | 分隔选项，如：海边吹风 | 宅家补番 | 逛夜市";
      optsInput.value = Array.isArray(existingItem?.options) ? existingItem.options.join(" | ") : "";

      const enabledToggle = makeCgToggle("启用此默契题", existingItem ? existingItem.enabled !== false : true);
      fieldsHost.append(
        makeCgField("题目分类", catSel),
        makeCgField("默契题目（必填）", qInput),
        makeCgField("可选选项（| 分隔，留空为开放简答题）", optsInput),
        enabledToggle.label,
      );

      readFields = () => {
        const question = qInput.value.trim();
        if (question.length < 2) return { ok: false, error: "题目内容至少需要 2 个字" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            category: catSel.value || "companion",
            question,
            options: optsInput.value.trim(),
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "fate_event") {
      gameId = "fate_dice";
      action = "save_custom_event";
      iconName = "dices";
      eyebrow = "命运骰与剧情卡 · 自定义卡组";
      title = isEdit ? "编辑自定义突发剧情卡" : "新建自定义突发剧情卡";

      const genres = Array.isArray(detail?.genres) && detail.genres.length
        ? detail.genres
        : [
          { id: "daily", label: "日常轻喜" },
          { id: "sweet", label: "甜度升温" },
          { id: "chaos", label: "整活混沌" },
          { id: "adventure", label: "冒险奇遇" },
        ];
      const genreSel = document.createElement("select");
      genres.forEach((g) => {
        const o = document.createElement("option");
        o.value = g.id;
        o.textContent = g.label;
        genreSel.appendChild(o);
      });
      genreSel.value = existingItem?.genre || "daily";

      const evTitleInput = document.createElement("input");
      evTitleInput.type = "text";
      evTitleInput.maxLength = 48;
      evTitleInput.placeholder = "例如：天台意外流星雨";
      evTitleInput.value = existingItem?.title || "";

      const sceneInput = document.createElement("textarea");
      sceneInput.className = "cg-textarea";
      sceneInput.rows = 3;
      sceneInput.maxLength = 260;
      sceneInput.placeholder = "描述突发的小场景与转折氛围";
      sceneInput.value = existingItem?.scene || "";

      const hookInput = document.createElement("input");
      hookInput.type = "text";
      hookInput.maxLength = 180;
      hookInput.placeholder = "可选：抛给对方的选择或接戏钩子";
      hookInput.value = existingItem?.hook || "";

      const enabledToggle = makeCgToggle("启用此突发剧情卡", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid";
      row1.append(makeCgField("剧情类型", genreSel), makeCgField("剧情卡标题（必填）", evTitleInput));
      fieldsHost.append(
        row1,
        makeCgField("场景描述（必填）", sceneInput),
        makeCgField("互动钩子（可选）", hookInput),
        enabledToggle.label,
      );

      readFields = () => {
        const evTitle = evTitleInput.value.trim();
        const scene = sceneInput.value.trim();
        if (!evTitle) return { ok: false, error: "剧情卡标题不能为空" };
        if (scene.length < 2) return { ok: false, error: "场景描述至少需要 2 个字" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            genre: genreSel.value || "daily",
            title: evTitle,
            scene,
            hook: hookInput.value.trim(),
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "number_bomb_card") {
      gameId = "number_bomb";
      action = "save_custom_item";
      iconName = "flame";
      eyebrow = "数字炸弹 · 自定义彩蛋 / 惩罚卡";
      title = isEdit ? "编辑彩蛋 / 惩罚卡" : "新建彩蛋 / 惩罚卡";

      const cardTitleInput = document.createElement("input");
      cardTitleInput.type = "text";
      cardTitleInput.maxLength = 40;
      cardTitleInput.placeholder = "例如：深夜奶茶欠条（留空自动取正文前 14 字）";
      cardTitleInput.value = existingItem?.title || "";

      const cats = Array.isArray(detail?.categories) && detail.categories.length
        ? detail.categories
        : [
          { id: "playful", label: "趣味惩罚" },
          { id: "truth", label: "轻松真心话" },
          { id: "roleplay", label: "限时戏精" },
          { id: "lucky", label: "反转彩蛋" },
          { id: "custom", label: "自定义卡片" },
        ];
      const catSel = document.createElement("select");
      cats.forEach((c) => {
        const o = document.createElement("option");
        o.value = c.id;
        o.textContent = c.label;
        catSel.appendChild(o);
      });
      catSel.value = existingItem?.category || "custom";

      const textInput = document.createElement("textarea");
      textInput.className = "cg-textarea";
      textInput.rows = 4;
      textInput.maxLength = 200;
      textInput.placeholder = "踩中数字炸弹时触发的趣味彩蛋或轻松惩罚内容（至少 2 字）";
      textInput.value = existingItem?.text || "";

      const enabledToggle = makeCgToggle("启用此彩蛋 / 惩罚卡", existingItem ? existingItem.enabled !== false : true);
      const row = document.createElement("div");
      row.className = "cg-form-grid";
      row.append(makeCgField("卡片标题（可选）", cardTitleInput), makeCgField("卡片分类", catSel));
      fieldsHost.append(row, makeCgField("彩蛋 / 惩罚卡内容（必填）", textInput), enabledToggle.label);

      readFields = () => {
        const text = textInput.value.trim();
        if (text.length < 2) return { ok: false, error: "彩蛋/惩罚卡内容至少需要 2 个字" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            title: cardTitleInput.value.trim(),
            category: catSel.value || "custom",
            text,
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "wyr_dilemma") {
      gameId = "would_you_rather";
      action = "save_custom_item";
      iconName = "split";
      eyebrow = "灵魂二选一 · 自定义题库";
      title = isEdit ? "编辑自定义二选一题目" : "新建自定义二选一题目";

      const cats = Array.isArray(detail?.categories) && detail.categories.length
        ? detail.categories
        : [
          { id: "brainhole", label: "脑洞" },
          { id: "daily", label: "日常" },
          { id: "heartbeat", label: "心动" },
          { id: "absurd", label: "荒诞" },
        ];
      const catSel = document.createElement("select");
      cats.forEach((c) => {
        const o = document.createElement("option");
        o.value = c.id;
        o.textContent = c.label;
        catSel.appendChild(o);
      });
      catSel.value = existingItem?.category || "brainhole";

      const promptInput = document.createElement("input");
      promptInput.type = "text";
      promptInput.maxLength = 160;
      promptInput.placeholder = "留空默认为「如果只能二选一，你会选？」";
      promptInput.value = existingItem?.prompt || "";

      const optAInput = document.createElement("textarea");
      optAInput.className = "cg-textarea";
      optAInput.rows = 2;
      optAInput.maxLength = 100;
      optAInput.placeholder = "例如：永远不用睡觉且精力满格";
      optAInput.value = existingItem?.option_a || "";

      const optBInput = document.createElement("textarea");
      optBInput.className = "cg-textarea";
      optBInput.rows = 2;
      optBInput.maxLength = 100;
      optBInput.placeholder = "例如：吃任何美食都绝对不会长胖";
      optBInput.value = existingItem?.option_b || "";

      const enabledToggle = makeCgToggle("启用此二选一题目", existingItem ? existingItem.enabled !== false : true);
      const topRow = document.createElement("div");
      topRow.className = "cg-form-grid";
      topRow.append(makeCgField("题目分类", catSel), makeCgField("题面引导语（可选）", promptInput));
      const abRow = document.createElement("div");
      abRow.className = "cg-form-grid";
      abRow.append(makeCgField("选项 A（必填）", optAInput), makeCgField("选项 B（必填）", optBInput));
      fieldsHost.append(topRow, abRow, enabledToggle.label);

      readFields = () => {
        const option_a = optAInput.value.trim();
        const option_b = optBInput.value.trim();
        if (!option_a || !option_b) return { ok: false, error: "选项 A 与选项 B 均不能为空" };
        if (option_a.toLowerCase() === option_b.toLowerCase()) {
          return { ok: false, error: "选项 A 与选项 B 不能完全相同" };
        }
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            category: catSel.value || "brainhole",
            prompt: promptInput.value.trim() || "如果只能二选一，你会选？",
            option_a,
            option_b,
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "idiom_relay_idiom") {
      gameId = "idiom_relay";
      action = "save_custom_idiom";
      iconName = "scroll-text";
      eyebrow = "成语接龙 · 自定义起手成语";
      title = isEdit ? "编辑自定义起手成语" : "新建自定义起手成语";

      const idiomInput = document.createElement("input");
      idiomInput.type = "text";
      idiomInput.maxLength = 8;
      idiomInput.placeholder = "4 个纯中文汉字，如：星月交辉";
      idiomInput.value = existingItem?.idiom || "";

      const firstPyInput = document.createElement("input");
      firstPyInput.type = "text";
      firstPyInput.maxLength = 10;
      firstPyInput.placeholder = "可选，首字无声调拼音如 xing";
      firstPyInput.value = existingItem?.first_pinyin || "";

      const lastPyInput = document.createElement("input");
      lastPyInput.type = "text";
      lastPyInput.maxLength = 10;
      lastPyInput.placeholder = "可选，尾字无声调拼音如 hui";
      lastPyInput.value = existingItem?.last_pinyin || "";

      const catInput = document.createElement("input");
      catInput.type = "text";
      catInput.maxLength = 24;
      catInput.placeholder = "默认 custom";
      catInput.value = existingItem?.category || "custom";

      const enabledToggle = makeCgToggle("启用此自定义成语", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid";
      row1.append(makeCgField("四字成语（必填）", idiomInput), makeCgField("分类标签（可选）", catInput));
      const row2 = document.createElement("div");
      row2.className = "cg-form-grid";
      row2.append(
        makeCgField("首字拼音（可选，用于谐音放水）", firstPyInput),
        makeCgField("尾字拼音（可选，用于谐音放水）", lastPyInput),
      );
      fieldsHost.append(row1, row2, enabledToggle.label);

      readFields = () => {
        const idiom = idiomInput.value.trim();
        if (!/^[\u4e00-\u9fff]{4}$/.test(idiom)) {
          return { ok: false, error: "自定义成语必须是 4 个纯中文汉字" };
        }
        if (new Set(idiom.split("")).size === 1) {
          return { ok: false, error: "自定义成语不能由四个完全相同的字组成" };
        }
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            kind: "idiom",
            idiom,
            first_pinyin: firstPyInput.value.trim(),
            last_pinyin: lastPyInput.value.trim(),
            category: catInput.value.trim() || "custom",
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "idiom_relay_theme") {
      gameId = "idiom_relay";
      action = "save_custom_theme";
      iconName = "feather";
      eyebrow = "飞花令 · 自定义诗词主题词";
      title = isEdit ? "编辑自定义飞花令主题" : "新建自定义飞花令主题";

      const kwInput = document.createElement("input");
      kwInput.type = "text";
      kwInput.maxLength = 8;
      kwInput.placeholder = "1-8 字关键字，如：星 / 糖 / 晚风";
      kwInput.value = existingItem?.keyword || "";

      const themeTitleInput = document.createElement("input");
      themeTitleInput.type = "text";
      themeTitleInput.maxLength = 32;
      themeTitleInput.placeholder = "可选，留空自动生成「X」字飞花令";
      themeTitleInput.value = existingItem?.title || "";

      const descInput = document.createElement("input");
      descInput.type = "text";
      descInput.maxLength = 120;
      descInput.placeholder = "可选：简要描述此飞花令主题氛围";
      descInput.value = existingItem?.description || "";

      const samplesInput = document.createElement("textarea");
      samplesInput.className = "cg-textarea";
      samplesInput.rows = 3;
      samplesInput.maxLength = 600;
      samplesInput.placeholder = "可选，每行一句包含关键字的示例诗句或文艺短句（最多 8 句）";
      samplesInput.value = Array.isArray(existingItem?.sample_lines) ? existingItem.sample_lines.join("\n") : "";

      const enabledToggle = makeCgToggle("启用此飞花令主题", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid";
      row1.append(makeCgField("主题关键字（必填，1-8字）", kwInput), makeCgField("主题名称（可选）", themeTitleInput));
      fieldsHost.append(
        row1,
        makeCgField("主题简介（可选）", descInput),
        makeCgField("示例诗句（每行一句且须含关键字，可选）", samplesInput),
        enabledToggle.label,
      );

      readFields = () => {
        const keyword = kwInput.value.trim();
        if (!keyword) return { ok: false, error: "飞花令关键字不能为空" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            kind: "theme",
            keyword,
            title: themeTitleInput.value.trim(),
            description: descInput.value.trim(),
            sample_lines: samplesInput.value.trim(),
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "story_relay_opener") {
      gameId = "story_relay";
      action = "save_custom_item";
      iconName = "book-open";
      eyebrow = "一句故事接龙 · 自定义题材与开篇";
      title = isEdit ? "编辑故事题材 / 开篇" : "新建故事题材 / 开篇";

      const genreInput = document.createElement("input");
      genreInput.type = "text";
      genreInput.maxLength = 24;
      genreInput.placeholder = "可填内置题材（悬疑探案/甜宠日常等）或任意新题材名";
      genreInput.value = existingItem?.genre || "";

      const quickGenres = document.createElement("div");
      quickGenres.className = "cg-chip-row";
      const builtinGenres = Array.isArray(detail?.builtin_genres) && detail.builtin_genres.length
        ? detail.builtin_genres.map((g) => g.name)
        : ["悬疑探案", "甜宠日常", "沙雕离谱", "克苏鲁低语", "星际漫游", "古风奇谈"];
      builtinGenres.forEach((gName) => {
        const btn = makeCgButton(gName, "", "chip-action-button", () => {
          genreInput.value = gName;
        });
        quickGenres.appendChild(btn);
      });

      const titleSeedInput = document.createElement("input");
      titleSeedInput.type = "text";
      titleSeedInput.maxLength = 32;
      titleSeedInput.placeholder = "可选，如：凌晨三点的糖果电车";
      titleSeedInput.value = existingItem?.title_seed || "";

      const badgeInput = document.createElement("input");
      badgeInput.type = "text";
      badgeInput.maxLength = 28;
      badgeInput.placeholder = "可选徽章，如：🌙 午夜奇谭";
      badgeInput.value = existingItem?.badge || "";

      const openingInput = document.createElement("textarea");
      openingInput.className = "cg-textarea";
      openingInput.rows = 4;
      openingInput.maxLength = 240;
      openingInput.placeholder = "写一句充满画面感的故事开头（至少 4 个字符）";
      openingInput.value = existingItem?.opening || "";

      const descInput = document.createElement("input");
      descInput.type = "text";
      descInput.maxLength = 120;
      descInput.placeholder = "可选：新题材的风格简述";
      descInput.value = existingItem?.description || "";

      const enabledToggle = makeCgToggle("启用此故事开篇", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid";
      row1.append(makeCgField("题材名称（必填）", genreInput), makeCgField("故事标题种子（可选）", titleSeedInput));
      const row2 = document.createElement("div");
      row2.className = "cg-form-grid";
      row2.append(makeCgField("题材徽章（可选）", badgeInput), makeCgField("题材简述（可选）", descInput));
      fieldsHost.append(
        row1,
        quickGenres,
        makeCgField("故事开篇第一句（必填，至少 4 字）", openingInput),
        row2,
        enabledToggle.label,
      );

      readFields = () => {
        const genre = genreInput.value.trim();
        const opening = openingInput.value.trim();
        if (!genre) return { ok: false, error: "题材名称不能为空" };
        if (opening.length < 4) return { ok: false, error: "开篇句子至少需要 4 个字符" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            genre,
            title_seed: titleSeedInput.value.trim(),
            badge: badgeInput.value.trim(),
            opening,
            description: descInput.value.trim(),
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "emoji_charades_puzzle") {
      gameId = "emoji_charades";
      action = "save_custom_item";
      iconName = "smile";
      eyebrow = "Emoji 猜词大作战 · 自定义题库";
      title = isEdit ? "编辑自定义 Emoji 谜题" : "新建自定义 Emoji 谜题";

      const emojisInput = document.createElement("input");
      emojisInput.type = "text";
      emojisInput.maxLength = 64;
      emojisInput.placeholder = "例如：🦁👑🌅 或 🍵🐱📖";
      emojisInput.value = existingItem?.emojis || "";

      const answerInput = document.createElement("input");
      answerInput.type = "text";
      answerInput.maxLength = 48;
      answerInput.placeholder = "例如：狮子王";
      answerInput.value = existingItem?.answer || "";

      const cats = Array.isArray(detail?.categories) && detail.categories.length
        ? detail.categories
        : ["电影动漫", "成语俗语", "日常美食", "生活物品", "动物自然", "游戏流行", "自定义"];
      const catSel = document.createElement("select");
      cats.forEach((c) => {
        const val = typeof c === "string" ? c : (c.id || c.label || "自定义");
        const txt = typeof c === "string" ? c : (c.label || c.id || "自定义");
        const o = document.createElement("option");
        o.value = val;
        o.textContent = txt;
        catSel.appendChild(o);
      });
      catSel.value = existingItem?.category || "自定义";

      const aliasesInput = document.createElement("input");
      aliasesInput.type = "text";
      aliasesInput.maxLength = 180;
      aliasesInput.placeholder = "可选，逗号或 | 分隔同义答案，如：The Lion King, 辛巴";
      aliasesInput.value = Array.isArray(existingItem?.aliases) ? existingItem.aliases.join(", ") : "";

      const hintInput = document.createElement("input");
      hintInput.type = "text";
      hintInput.maxLength = 120;
      hintInput.placeholder = "可选：不含谜底原字的温和提示线索";
      hintInput.value = existingItem?.hint || "";

      const enabledToggle = makeCgToggle("启用此 Emoji 谜题", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid";
      row1.append(makeCgField("Emoji 谜面（必填）", emojisInput), makeCgField("谜底答案（必填）", answerInput));
      const row2 = document.createElement("div");
      row2.className = "cg-form-grid";
      row2.append(makeCgField("题目分类", catSel), makeCgField("可接受别名（逗号/|分隔，可选）", aliasesInput));
      fieldsHost.append(row1, row2, makeCgField("线索提示（可选，避免包含答案字）", hintInput), enabledToggle.label);

      readFields = () => {
        const emojis = emojisInput.value.trim();
        const answer = answerInput.value.trim();
        if (!emojis) return { ok: false, error: "Emoji 谜面不能为空" };
        if (!answer) return { ok: false, error: "谜底答案不能为空" };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            emojis,
            answer,
            category: catSel.value || "自定义",
            aliases: aliasesInput.value.trim(),
            hint: hintInput.value.trim(),
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "daily_quest_quest") {
      gameId = "daily_quest";
      action = "save_custom_quest";
      iconName = "award";
      eyebrow = "日常心动悬赏 · 自定义任务池";
      title = isEdit ? "编辑自定义悬赏任务" : "新建自定义悬赏任务";

      const qTitleInput = document.createElement("input");
      qTitleInput.type = "text";
      qTitleInput.maxLength = 48;
      qTitleInput.placeholder = "例如：今日晚霞打卡";
      qTitleInput.value = existingItem?.title || "";

      const cats = Array.isArray(detail?.categories) && detail.categories.length
        ? detail.categories
        : ["暖心陪伴", "轻松整活", "元气打卡", "深度聊天", "默契挑战", "自定义"];
      const catSel = document.createElement("select");
      cats.forEach((c) => {
        const val = typeof c === "string" ? c : (c.id || c.label || "自定义");
        const txt = typeof c === "string" ? c : (c.label || c.id || "自定义");
        const o = document.createElement("option");
        o.value = val;
        o.textContent = txt;
        catSel.appendChild(o);
      });
      catSel.value = existingItem?.category || "自定义";

      const starsInput = document.createElement("input");
      starsInput.type = "number";
      starsInput.min = "1";
      starsInput.max = "5";
      starsInput.step = "1";
      starsInput.value = String(existingItem?.stars ?? 2);

      const descInput = document.createElement("textarea");
      descInput.className = "cg-textarea";
      descInput.rows = 3;
      descInput.maxLength = 220;
      descInput.placeholder = "描述完成这个悬赏任务需要做什么";
      descInput.value = existingItem?.description || "";

      const enabledToggle = makeCgToggle("启用此自定义悬赏", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid-3";
      row1.append(
        makeCgField("悬赏标题（必填）", qTitleInput),
        makeCgField("任务分类", catSel),
        makeCgField("奖励星光（1-5★）", starsInput),
      );
      fieldsHost.append(row1, makeCgField("任务说明（必填）", descInput), enabledToggle.label);

      readFields = () => {
        const qTitle = qTitleInput.value.trim();
        const description = descInput.value.trim();
        const stars = Number.parseInt(starsInput.value, 10);
        if (!qTitle && !description) return { ok: false, error: "悬赏标题或任务说明不能同时为空" };
        if (!Number.isFinite(stars) || stars < 1 || stars > 5) {
          return { ok: false, error: "奖励星光必须是 1 到 5 之间的整数" };
        }
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            item_type: "quest",
            title: qTitle || description.slice(0, 24),
            description: description || qTitle,
            category: catSel.value || "自定义",
            stars,
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    } else if (kind === "daily_quest_reward") {
      gameId = "daily_quest";
      action = "save_custom_reward";
      iconName = "trophy";
      eyebrow = "日常心动悬赏 · 自定义星光商店奖励";
      title = isEdit ? "编辑自定义星光奖励" : "新建自定义星光奖励";

      const rwNameInput = document.createElement("input");
      rwNameInput.type = "text";
      rwNameInput.maxLength = 48;
      rwNameInput.placeholder = "例如：专属睡前故事点播权";
      rwNameInput.value = existingItem?.name || "";

      const costInput = document.createElement("input");
      costInput.type = "number";
      costInput.min = "1";
      costInput.max = "50";
      costInput.step = "1";
      costInput.value = String(existingItem?.cost_stars ?? 5);

      const rwTypeSel = document.createElement("select");
      [
        ["privilege", "特权兑换 (privilege)"],
        ["coupon", "联动发扭蛋券 (coupon)"],
        ["custom", "自定义奖励 (custom)"],
      ].forEach(([v, t]) => {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = t;
        rwTypeSel.appendChild(o);
      });
      rwTypeSel.value = existingItem?.reward_type || "privilege";

      const raritySel = document.createElement("select");
      [
        ["common", "常规券 (common)"],
        ["rare", "稀有券 (rare)"],
        ["ssr", "SSR 闪卡券 (ssr)"],
      ].forEach(([v, t]) => {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = t;
        raritySel.appendChild(o);
      });
      raritySel.value = existingItem?.coupon_hook?.rarity || "rare";

      const rarityField = makeCgField("联动发放扭蛋券稀有度", raritySel);
      const syncCouponField = () => {
        rarityField.hidden = rwTypeSel.value !== "coupon";
      };
      rwTypeSel.addEventListener("change", syncCouponField);
      syncCouponField();

      const descInput = document.createElement("textarea");
      descInput.className = "cg-textarea";
      descInput.rows = 3;
      descInput.maxLength = 220;
      descInput.placeholder = "说明花费星光兑换后可享受什么专属特权或惊喜";
      descInput.value = existingItem?.description || "";

      const enabledToggle = makeCgToggle("启用此星光奖励", existingItem ? existingItem.enabled !== false : true);
      const row1 = document.createElement("div");
      row1.className = "cg-form-grid-3";
      row1.append(
        makeCgField("奖励名称（必填）", rwNameInput),
        makeCgField("所需星光（1-50★）", costInput),
        makeCgField("奖励类型", rwTypeSel),
      );
      fieldsHost.append(row1, rarityField, makeCgField("奖励说明（可选）", descInput), enabledToggle.label);

      readFields = () => {
        const name = rwNameInput.value.trim();
        const cost_stars = Number.parseInt(costInput.value, 10);
        if (!name) return { ok: false, error: "自定义奖励名称不能为空" };
        if (!Number.isFinite(cost_stars) || cost_stars < 1 || cost_stars > 50) {
          return { ok: false, error: "所需星光必须是 1 到 50 之间的整数" };
        }
        const reward_type = rwTypeSel.value || "privilege";
        const coupon_hook = reward_type === "coupon"
          ? {
            grant_coupon: true,
            coupon_id: existingItem?.coupon_hook?.coupon_id || "",
            coupon_name: name,
            rarity: raritySel.value || "rare",
          }
          : { grant_coupon: false };
        return {
          ok: true,
          payload: {
            ...(existingItem?.id ? { id: existingItem.id } : {}),
            item_type: "reward",
            name,
            description: descInput.value.trim() || "专属星光兑换特权奖励",
            cost_stars,
            reward_type,
            coupon_hook,
            enabled: Boolean(enabledToggle.input.checked),
          },
        };
      };
    }

    if (eyebrowEl) eyebrowEl.textContent = eyebrow;
    if (titleEl) titleEl.textContent = title;
    if (iconWrap) setIconContent(iconWrap, iconName);

    cgItemDialogCtx = { gameId, action, kind, scopeCtrl, readFields };
    dlg.showModal();
    icons();
  }

  async function saveCgItemFromDialog() {
    if (!cgItemDialogCtx) return;
    const { gameId, action, scopeCtrl, readFields } = cgItemDialogCtx;
    const fieldsRes = readFields();
    if (!fieldsRes.ok) {
      showToast(fieldsRes.error || "请检查必填项", "error");
      return;
    }
    const scopeRes = scopeCtrl.readTargets();
    if (!scopeRes.ok) {
      showToast(scopeRes.error, "error");
      return;
    }

    const saveBtn = document.getElementById("cgItemSaveBtn");
    if (saveBtn) saveBtn.disabled = true;
    try {
      const payload = {
        ...fieldsRes.payload,
        private_targets: scopeRes.targets,
      };
      const res = await runChatGameAction(gameId, action, payload, { toastSuccess: true });
      if (res) {
        document.getElementById("cgItemDialog")?.close();
      }
    } finally {
      if (saveBtn) saveBtn.disabled = false;
    }
  }

  // -------------------------------------------------------------------------
  // SURPRISE BOX SEAL ROWS, POOL DIALOG & JSON DIALOG
  // -------------------------------------------------------------------------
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
    rmBtn.appendChild(createLucideIcon("x"));
    rmBtn.addEventListener("click", () => {
      if (container.children.length <= 2) return;
      row.remove();
      refreshSealRowIndices();
    });

    row.append(idx, wrapInput, contentInput, secretInput, rmBtn);
    container.appendChild(row);
    refreshSealRowIndices();
    icons();
  }

  async function loadChatGames({ animate = false, silent = false } = {}) {
    try {
      await bridge();
      const data = await endpoint("GET", "chat-games");
      renderChatGamesSnapshot(data);
      if (animate) {
        const panel = document.getElementById("chatGamesPanel");
        if (panel) animatePanelEnter(panel);
      }
    } catch (error) {
      if (!silent) {
        showToast(error?.message || "加载对话互动配置失败", "error");
      }
    }
  }

  async function saveChatGameConfigPayload(payload, triggerBtn = null, successText = "对话互动配置已保存并热生效") {
    if (triggerBtn) triggerBtn.disabled = true;
    try {
      const data = await endpoint("POST", "chat-games/config", payload);
      const snap = unwrapChatGamesSnapshot(data);
      if (snap) renderChatGamesSnapshot(snap);
      showToast(successText, "success");
    } catch (error) {
      showToast(error?.message || "保存配置失败", "error");
    } finally {
      if (triggerBtn) triggerBtn.disabled = false;
    }
  }

  async function saveChatGamesConfig() {
    const btn = document.getElementById("cgSaveConfigBtn");
    const payload = {
      surprise_box_enabled: Boolean(document.getElementById("cgEnabled")?.checked),
      surprise_box_allow_group: Boolean(document.getElementById("cgAllowGroup")?.checked),
      surprise_box_allow_private: Boolean(document.getElementById("cgAllowPrivate")?.checked),
      surprise_box_allow_peek: Boolean(document.getElementById("cgAllowPeek")?.checked),
      surprise_box_allow_instant_theme: Boolean(document.getElementById("cgAllowInstantTheme")?.checked),
      surprise_box_instant_allow_group: Boolean(document.getElementById("cgInstantAllowGroup")?.checked),
      surprise_box_default_count: Number(document.getElementById("cgDefaultCount")?.value || 3),
      surprise_box_secret_rate: Number(document.getElementById("cgSecretRate")?.value || 18),
    };
    await saveChatGameConfigPayload(payload, btn, "双向惊喜盲盒配置已保存并热生效");
  }

  async function runChatGameAction(gameId, action, payload = {}, { toastSuccess = true } = {}) {
    try {
      const body = { game_id: gameId || "surprise_box", action, payload };
      const data = await endpoint("POST", "chat-games/action", body);
      if (action === "export_pools") return data;
      const snap = unwrapChatGamesSnapshot(data);
      if (snap && (snap.catalog || snap.games || snap.surprise_box)) {
        renderChatGamesSnapshot(snap);
      }
      if (toastSuccess) {
        const msg = data?.result?.message || data?.message || "操作已生效";
        showToast(msg, "success");
      }
      return data;
    } catch (error) {
      showToast(error?.message || "操作失败", "error");
      return null;
    }
  }

  async function submitSealCustomBoxes() {
    const btn = document.getElementById("cgSubmitSealBtn");
    const convSelect = document.getElementById("cgSealConvSelect");
    const convs = getRecentConversations(chatGamesSnapshot);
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
        "surprise_box",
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
    const aiWrap = document.getElementById("poolAiWrap");
    const pregenEl = document.getElementById("poolAiPregenInput");
    const provWrap = document.getElementById("poolAiProviderWrap");
    if (simpleWrap) simpleWrap.hidden = mode !== "simple";
    if (slotsWrap) slotsWrap.hidden = mode !== "slots";
    if (aiWrap) aiWrap.hidden = mode !== "ai_prompt";
    if (provWrap) provWrap.hidden = mode !== "ai_prompt" || !Boolean(pregenEl?.checked);
  }

  function populateAiBoxProviderSelect(currentId = "") {
    const sel = document.getElementById("poolAiProviderSelect");
    if (!sel) return;
    const wanted = String(currentId || "").trim();
    const opts = [];
    const autoOpt = document.createElement("option");
    autoOpt.value = "";
    autoOpt.textContent = "自动（优先游戏全局模型 → 当前会话模型）";
    opts.push(autoOpt);

    const seen = new Set([""]);
    const list = Array.isArray(availableProviders) ? availableProviders : [];
    list.forEach((prov) => {
      const pid = String(prov?.id || "").trim();
      if (!pid || seen.has(pid)) return;
      seen.add(pid);
      const opt = document.createElement("option");
      opt.value = pid;
      const modelName = prov?.model ? ` · ${prov.model}` : "";
      opt.textContent = `${prov?.label || pid}${modelName}`;
      opts.push(opt);
    });
    if (wanted && !seen.has(wanted)) {
      const customOpt = document.createElement("option");
      customOpt.value = wanted;
      customOpt.textContent = `已保存模型 ID：${wanted}`;
      opts.push(customOpt);
    }
    sel.replaceChildren(...opts);
    sel.value = wanted;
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
    if (modeSel) {
      modeSel.value =
        pool?.mode === "ai_prompt"
          ? "ai_prompt"
          : (pool?.mode === "slots" ? "slots" : "simple");
    }

    const entryLines = (Array.isArray(pool?.entries) ? pool.entries : []).map((e) => {
      const prefix = e.rarity === "secret" ? "[隐藏] " : (e.rarity === "rare" ? "[稀有] " : "");
      const detail = e.detail ? ` | ${e.detail}` : "";
      const sec = e.secret_note ? ` // ${e.secret_note}` : "";
      const entryTargets = normalizeTargetTokens(e.private_targets);
      const targetSuffix = entryTargets.length ? ` @private:${entryTargets.join(",")}` : "";
      return `${prefix}${e.title || ""}${detail}${sec}${targetSuffix}`;
    }).join("\n");
    setVal("poolEntriesInput", entryLines);

    const slotLines = (Array.isArray(pool?.slots) ? pool.slots : []).map((s) => (
      `${s.label || ""}: ${(Array.isArray(s.options) ? s.options : []).join(" | ")}`
    )).join("\n");
    setVal("poolSlotsInput", slotLines);

    setVal("poolAiPromptInput", pool?.ai_prompt || "");
    setVal(
      "poolAiDimensionsInput",
      Array.isArray(pool?.ai_dimensions) ? pool.ai_dimensions.join(" | ") : "",
    );
    setVal("poolAiSecretPromptInput", pool?.ai_secret_prompt || "");
    const pregenEl = document.getElementById("poolAiPregenInput");
    if (pregenEl) pregenEl.checked = Boolean(pool?.ai_pregenerate);
    populateAiBoxProviderSelect(pool?.ai_provider_id || "");

    setVal("poolSecretsInput", Array.isArray(pool?.secrets) ? pool.secrets.join("\n") : "");
    setVal("poolFollowupsInput", Array.isArray(pool?.followups) ? pool.followups.join("\n") : "");
    setVal("poolVisualInput", pool?.visual_hint_template || "");
    const enEl = document.getElementById("poolEnabledInput");
    if (enEl) enEl.checked = pool ? pool.enabled !== false : true;

    const scopeMount = document.getElementById("poolPrivateScopeMount");
    if (scopeMount) {
      poolScopeController = createPrivateScopePicker(
        pool?.private_targets || [],
        getPrivateConversations(chatGamesSnapshot),
      );
      scopeMount.replaceChildren(poolScopeController.element);
    }

    syncPoolModeFields();
    dlg.showModal();
    icons();
  }

  async function saveBoxPoolFromDialog() {
    const poolId = document.getElementById("poolIdInput")?.value?.trim().toLowerCase() || "";
    const name = document.getElementById("poolNameInput")?.value?.trim() || "";
    if (!/^[a-z0-9_]{2,32}$/.test(poolId)) {
      showToast("盒池英文 ID 需为 2-32 位小写字母、数字或下划线", "error");
      return;
    }
    if (!name) {
      showToast("请填写盒池显示名称", "error");
      return;
    }

    let privateTargets = [];
    if (poolScopeController) {
      const scopeRes = poolScopeController.readTargets();
      if (!scopeRes.ok) {
        showToast(scopeRes.error, "error");
        return;
      }
      privateTargets = scopeRes.targets;
    }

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
      private_targets: privateTargets,
    };

    if (mode === "ai_prompt") {
      const aiPrompt = document.getElementById("poolAiPromptInput")?.value?.trim() || "";
      if (aiPrompt.length < 2) {
        showToast("AI 自由生成模式请填写内容生成提示词（至少 2 个字）", "error");
        return;
      }
      const aiDimensions = (document.getElementById("poolAiDimensionsInput")?.value || "")
        .split(/[|｜,，、\r\n]+/)
        .map((s) => s.trim())
        .filter(Boolean);
      const aiSecretPrompt = document.getElementById("poolAiSecretPromptInput")?.value?.trim() || "";
      const aiPregenerate = Boolean(document.getElementById("poolAiPregenInput")?.checked);
      const aiProviderId = aiPregenerate
        ? (document.getElementById("poolAiProviderSelect")?.value?.trim() || "")
        : "";
      pool.ai_prompt = aiPrompt;
      pool.ai_dimensions = aiDimensions;
      pool.ai_secret_prompt = aiSecretPrompt;
      pool.ai_pregenerate = aiPregenerate;
      pool.ai_provider_id = aiProviderId;
    } else if (mode === "simple") {
      const lines = (document.getElementById("poolEntriesInput")?.value || "")
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean);
      pool.entries = lines.map((line) => {
        let rarity = "common";
        let rest = line;
        let entryPrivateTargets = [];
        const privMatch = rest.match(/\s*(?:@private[:：]\s*|【私聊[:：]\s*)([^】\r\n]+?)(?:】)?\s*$/i);
        if (privMatch) {
          entryPrivateTargets = normalizeTargetTokens(privMatch[1]);
          rest = rest.slice(0, privMatch.index).trim();
        }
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
          private_targets: entryPrivateTargets,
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

    const res = await runChatGameAction("surprise_box", "save_pool", { pool }, { toastSuccess: false });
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
      const res = await runChatGameAction("surprise_box", "export_pools", {}, { toastSuccess: false });
      if (!res) return;
      const exported = res?.result?.export || res?.export || { pools: [] };
      if (titleEl) titleEl.textContent = "导出自定义盒池 JSON";
      if (hintEl) hintEl.textContent = "复制下方 JSON 即可备份或分享给其他星光游戏伴侣实例。";
      if (area) {
        area.readOnly = true;
        area.value = JSON.stringify(exported, null, 2);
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
      await copyText(text, "自定义盒池 JSON 已复制到剪贴板");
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
    const res = await runChatGameAction("surprise_box", "import_pools", { data: parsed, overwrite }, { toastSuccess: false });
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
  document.getElementById("poolAiPregenInput")?.addEventListener("change", syncPoolModeFields);
  document.getElementById("saveBoxPoolBtn")?.addEventListener("click", saveBoxPoolFromDialog);
  document.getElementById("cgItemSaveBtn")?.addEventListener("click", saveCgItemFromDialog);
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

  document.getElementById("settingsLuckyBtn")?.addEventListener("click", pickLuckySettingsGame);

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

  confirmDialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    resolveConfirmation(false);
  });

  confirmDialog.addEventListener("close", () => {
    if (confirmResolver) resolveConfirmation(false);
  });

  function initAllDialogs() {
    const formSubmitHandlers = {
      boxPoolForm: saveBoxPoolFromDialog,
      cgItemForm: saveCgItemFromDialog,
      boxJsonForm: handleBoxJsonDialogSubmit,
      assignForm: confirmAssign,
      confirmForm: () => resolveConfirmation(true),
    };

    document.querySelectorAll("dialog").forEach((dlg) => {
      const closeDialog = () => {
        if (dlg === confirmDialog) {
          resolveConfirmation(false);
        } else if (dlg.open) {
          dlg.close("cancel");
        }
      };

      dlg.querySelectorAll("[data-dialog-close]").forEach((btn) => {
        btn.addEventListener("click", (event) => {
          event.preventDefault();
          closeDialog();
        });
      });

      dlg.addEventListener("click", (event) => {
        if (event.target === dlg) {
          closeDialog();
        }
      });

      if (dlg !== confirmDialog) {
        dlg.addEventListener("cancel", (event) => {
          event.preventDefault();
          closeDialog();
        });
      }

      const form = dlg.querySelector("form");
      if (form) {
        form.noValidate = true;
        form.addEventListener("submit", (event) => {
          event.preventDefault();
          const handler = formSubmitHandlers[form.id];
          if (typeof handler === "function") {
            handler();
          }
        });
      }
    });
  }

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

  initAllDialogs();
  initPerfMode();
  initTheme();
  initServicesDock();
  updateDirectorySummaryCounts();
  icons();
  loadRooms({ force: true });
  loadSettings({ animate: false, target: "none", silent: true });
  loadChatGames({ animate: false, silent: true });
})();
