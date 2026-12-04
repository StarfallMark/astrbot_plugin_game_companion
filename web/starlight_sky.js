/* ==========================================================================
   STARLIGHT OBSERVATORY SKY ENGINE (星光游戏台 · 宇宙天体与 36 星座引擎)
   6 Procedural Living Celestial Bodies · 36 Bespoke Game Constellations
   3-Act Observatory -> Astrolabe Plunge -> Constellation Title -> Living Sky
   Pure 2D Canvas · Zero CDN · Strict CSP Safe · 60fps
   ========================================================================== */

(function () {
  "use strict";

  // -------------------------------------------------------------------------
  // 1. All 36 Games — Exclusive Constellations & Assigned Celestial Bodies
  //    Bodies: golden_star | black_hole | binary_stars | crimson_eclipse |
  //            ringed_giant | pulsar_nebula
  // -------------------------------------------------------------------------
  const SKY_THEMES = {
    golden_star: {
      top: "#040715",
      mid: "#091128",
      bot: "#050917",
      n1: "rgba(56, 94, 194, 0.23)",
      n2: "rgba(214, 142, 62, 0.19)",
    },
    black_hole: {
      top: "#030510",
      mid: "#080d22",
      bot: "#040712",
      n1: "rgba(44, 78, 174, 0.24)",
      n2: "rgba(204, 108, 48, 0.19)",
    },
    binary_stars: {
      top: "#050618",
      mid: "#0e1230",
      bot: "#06081a",
      n1: "rgba(128, 72, 184, 0.22)",
      n2: "rgba(228, 134, 128, 0.17)",
    },
    crimson_eclipse: {
      top: "#070410",
      mid: "#150b1d",
      bot: "#080512",
      n1: "rgba(154, 42, 58, 0.24)",
      n2: "rgba(68, 52, 132, 0.19)",
    },
    ringed_giant: {
      top: "#040816",
      mid: "#0a132a",
      bot: "#050918",
      n1: "rgba(52, 102, 188, 0.23)",
      n2: "rgba(164, 138, 86, 0.16)",
    },
    pulsar_nebula: {
      top: "#040718",
      mid: "#0c1130",
      bot: "#050818",
      n1: "rgba(62, 118, 224, 0.24)",
      n2: "rgba(148, 76, 206, 0.20)",
    },
  };

  // Compact helper to define normalized constellation points [-0.42..0.42]
  function C(zh, latin, body, label, subtitle, stars, edges) {
    return { zh, latin, body, label, subtitle, stars, edges };
  }

  const GAME_CONSTELLATIONS = {
    // --- 多人派对 (6) ---
    werewolf: C(
      "血月天狼座",
      "CANIS LUNARIS",
      "crimson_eclipse",
      "月影狼人杀",
      "血月蚀月域 · 6–9 人暗夜推理",
      [
        [0.26, -0.34, 1.32, "α"],
        [0.14, -0.26, 0.95, ""],
        [0.08, -0.32, 0.85, ""],
        [0.06, -0.14, 1.18, "β"],
        [0.2, -0.04, 1.1, "γ"],
        [-0.14, -0.08, 1.05, "δ"],
        [-0.34, 0.06, 0.96, "ε"],
        [-0.2, 0.12, 0.88, ""],
        [-0.24, 0.3, 0.84, ""],
        [0.02, 0.12, 0.92, ""],
        [0.14, 0.3, 0.9, "ζ"],
      ],
      [
        [0, 1, 1], [1, 2, 0], [2, 3, 1], [0, 4, 1], [3, 4, 1],
        [3, 5, 1], [5, 6, 1], [6, 7, 0], [5, 7, 1], [7, 8, 0],
        [7, 9, 0], [9, 4, 1], [4, 10, 1], [3, 9, 0],
      ]
    ),
    avalon: C(
      "圣杯圆桌座",
      "CALIX AVALON",
      "ringed_giant",
      "阿瓦隆",
      "星环巨星域 · 5–8 人圣杯远征",
      [
        [-0.24, -0.28, 1.1, "α"],
        [0.0, -0.34, 1.32, "β"],
        [0.24, -0.28, 1.1, "γ"],
        [-0.18, -0.06, 0.96, ""],
        [0.18, -0.06, 0.96, ""],
        [0.0, 0.08, 1.18, "δ"],
        [0.0, 0.24, 0.92, ""],
        [-0.18, 0.32, 0.9, "ε"],
        [0.18, 0.32, 0.9, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [0, 3, 1], [2, 4, 1],
        [3, 5, 1], [4, 5, 1], [5, 6, 1], [6, 7, 1],
        [6, 8, 1], [7, 8, 0], [3, 4, 0],
      ]
    ),
    undercover: C(
      "双面假面座",
      "PERSONA DUPLEX",
      "ringed_giant",
      "谁是卧底",
      "星环巨星域 · 词海迷局推理",
      [
        [-0.3, -0.18, 1.0, "α"],
        [-0.08, -0.24, 1.15, ""],
        [0.0, 0.0, 1.3, "β"],
        [0.08, -0.24, 1.15, ""],
        [0.3, -0.18, 1.0, "γ"],
        [-0.26, 0.14, 0.9, ""],
        [-0.08, 0.26, 0.95, "δ"],
        [0.08, 0.26, 0.95, ""],
        [0.26, 0.14, 0.9, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1],
        [0, 5, 1], [5, 6, 1], [6, 2, 0], [2, 7, 0],
        [7, 8, 1], [8, 4, 1], [6, 7, 1],
      ]
    ),
    uno: C(
      "逆转星环座",
      "ORBIS REVERSUS",
      "pulsar_nebula",
      "霓虹 UNO",
      "脉冲星云域 · 108 张霓虹叠爆牌局",
      [
        [0.0, -0.32, 1.25, "α"],
        [0.26, -0.18, 1.05, ""],
        [0.3, 0.08, 1.15, "β"],
        [0.12, 0.28, 0.95, ""],
        [-0.14, 0.3, 1.2, "γ"],
        [-0.3, 0.1, 1.0, ""],
        [-0.24, -0.16, 1.1, "δ"],
        [0.12, -0.28, 0.82, ""],
        [-0.14, 0.18, 0.82, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 0],
        [4, 5, 1], [5, 6, 1], [6, 0, 0], [0, 7, 1], [4, 8, 1],
      ]
    ),
    draw_relay: C(
      "羽笔星轨座",
      "CALAMA VOLANS",
      "pulsar_nebula",
      "灵魂画手传声筒",
      "脉冲星云域 · 画猜接龙与演变影院",
      [
        [-0.32, 0.28, 1.28, "α"],
        [-0.14, 0.12, 1.05, "β"],
        [0.04, -0.06, 1.18, "γ"],
        [0.22, -0.24, 1.12, "δ"],
        [0.34, -0.32, 0.95, ""],
        [0.02, -0.24, 0.85, ""],
        [0.2, -0.06, 0.85, ""],
        [-0.22, 0.34, 0.82, ""],
        [0.04, 0.24, 0.88, "ε"],
        [0.28, 0.18, 0.82, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1],
        [1, 5, 0], [5, 4, 0], [2, 6, 0], [6, 4, 0],
        [0, 7, 0], [7, 8, 1], [8, 9, 1],
      ]
    ),
    texas_holdem: C(
      "皇家黑桃座",
      "SPICA REGALIS",
      "black_hole",
      "星曜德州扑克",
      "引力黑洞域 · 锦标赛筹码与边池博弈",
      [
        [0.0, -0.34, 1.36, "α"],
        [-0.24, -0.06, 1.1, "β"],
        [-0.28, 0.12, 0.95, ""],
        [-0.1, 0.18, 1.0, ""],
        [0.0, 0.08, 1.15, "γ"],
        [0.1, 0.18, 1.0, ""],
        [0.28, 0.12, 0.95, ""],
        [0.24, -0.06, 1.1, "δ"],
        [-0.12, 0.34, 0.92, ""],
        [0.12, 0.34, 0.92, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1],
        [4, 5, 1], [5, 6, 1], [6, 7, 1], [7, 0, 1],
        [4, 8, 1], [4, 9, 1], [8, 9, 1],
      ]
    ),

    // --- 双人协作 (6) ---
    hanabi: C(
      "花火绽放座",
      "IGNIS FLORENS",
      "golden_star",
      "烟花协奏",
      "炽金恒星域 · 双人盲牌五色花火",
      [
        [0.0, 0.0, 1.4, "α"],
        [0.0, -0.34, 1.08, "β"],
        [0.26, -0.24, 1.02, ""],
        [0.34, 0.0, 1.08, "γ"],
        [0.24, 0.24, 0.95, ""],
        [0.0, 0.34, 1.05, "δ"],
        [-0.24, 0.24, 0.95, ""],
        [-0.34, 0.0, 1.05, "ε"],
        [-0.26, -0.24, 1.02, ""],
      ],
      [
        [0, 1, 1], [0, 2, 0], [0, 3, 1], [0, 4, 0],
        [0, 5, 1], [0, 6, 0], [0, 7, 1], [0, 8, 0],
      ]
    ),
    bomb_defusal: C(
      "精密齿轮座",
      "HOROLOGIUM",
      "binary_stars",
      "双人拆弹",
      "伴生双星域 · 面板操盘与手册核验",
      [
        [-0.14, 0.04, 1.3, "α"],
        [-0.32, 0.04, 0.9, ""],
        [-0.14, -0.16, 0.95, ""],
        [0.04, 0.04, 1.0, "β"],
        [-0.14, 0.24, 0.9, ""],
        [0.22, -0.12, 1.22, "γ"],
        [0.34, -0.26, 0.92, "δ"],
        [0.36, -0.06, 0.85, ""],
        [0.18, -0.28, 0.85, ""],
      ],
      [
        [0, 1, 0], [0, 2, 0], [0, 3, 1], [0, 4, 0],
        [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 1, 1],
        [3, 5, 1], [5, 6, 1], [5, 7, 0], [5, 8, 0],
      ]
    ),
    boss_raid: C(
      "双剑破阵座",
      "GLADII GEMINI",
      "black_hole",
      "秘境共斗",
      "引力黑洞域 · 三层首领羁绊合击",
      [
        [-0.3, -0.3, 1.25, "α"],
        [0.3, -0.3, 1.25, "β"],
        [0.0, 0.0, 1.38, "γ"],
        [-0.28, 0.28, 1.05, "δ"],
        [0.28, 0.28, 1.05, "ε"],
        [-0.18, 0.14, 0.85, ""],
        [0.18, 0.14, 0.85, ""],
        [0.0, -0.22, 0.9, ""],
      ],
      [
        [0, 2, 1], [2, 4, 1], [1, 2, 1], [2, 3, 1],
        [5, 3, 0], [6, 4, 0], [0, 7, 0], [7, 1, 0],
      ]
    ),
    coop_minesweeper: C(
      "声呐罗盘座",
      "PYXIS SONARIS",
      "ringed_giant",
      "协力扫雷",
      "星环巨星域 · 声呐扫描与护盾清场",
      [
        [0.0, 0.0, 1.36, "α"],
        [0.0, -0.34, 1.15, "β"],
        [0.34, 0.0, 1.1, "γ"],
        [0.0, 0.34, 1.1, "δ"],
        [-0.34, 0.0, 1.1, "ε"],
        [0.2, -0.2, 0.85, ""],
        [0.2, 0.2, 0.85, ""],
        [-0.2, 0.2, 0.85, ""],
        [-0.2, -0.2, 0.85, ""],
      ],
      [
        [1, 3, 1], [2, 4, 1], [1, 5, 0], [5, 2, 0],
        [2, 6, 0], [6, 3, 0], [3, 7, 0], [7, 4, 0],
        [4, 8, 0], [8, 1, 0],
      ]
    ),
    codenames_duet: C(
      "密钥沙漏座",
      "CLAVIS DUPLEX",
      "binary_stars",
      "双人代号",
      "伴生双星域 · 双面密钥词海暗号",
      [
        [-0.24, -0.3, 1.15, "α"],
        [0.24, -0.3, 1.15, "β"],
        [0.0, 0.0, 1.36, "γ"],
        [-0.24, 0.3, 1.15, "δ"],
        [0.24, 0.3, 1.15, "ε"],
        [-0.12, -0.15, 0.85, ""],
        [0.12, 0.15, 0.85, ""],
      ],
      [
        [0, 1, 1], [0, 2, 1], [1, 2, 1],
        [2, 3, 1], [2, 4, 1], [3, 4, 1], [5, 6, 0],
      ]
    ),
    the_mind: C(
      "同频双鱼座",
      "HARMONIA",
      "binary_stars",
      "心灵感应",
      "伴生双星域 · 无声同频升序出牌",
      [
        [-0.34, 0.08, 1.05, "α"],
        [-0.18, -0.18, 1.22, "β"],
        [0.0, 0.0, 1.34, "γ"],
        [0.18, 0.18, 1.22, "δ"],
        [0.34, -0.08, 1.05, "ε"],
        [-0.18, 0.18, 0.86, ""],
        [0.18, -0.18, 0.86, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1],
        [0, 5, 0], [5, 2, 0], [2, 6, 0], [6, 4, 0],
      ]
    ),

    // --- 经典棋类 (6) ---
    gomoku: C(
      "五曜连珠座",
      "QUINQUE STELLAE",
      "golden_star",
      "五子棋",
      "炽金恒星域 · 15×15 星穹手谈",
      [
        [-0.34, 0.24, 1.05, "α"],
        [-0.17, 0.12, 0.96, "β"],
        [0.0, 0.0, 1.42, "γ"],
        [0.17, -0.12, 1.0, "δ"],
        [0.34, -0.24, 1.16, "ε"],
        [-0.16, -0.22, 0.74, ""],
        [0.02, -0.34, 0.86, "ζ"],
        [0.36, 0.06, 0.76, ""],
        [0.18, 0.26, 0.84, "η"],
        [-0.02, 0.34, 0.72, ""],
        [-0.36, -0.04, 0.75, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1],
        [0, 10, 0], [10, 5, 0], [5, 6, 0], [6, 4, 0],
        [4, 7, 0], [7, 8, 0], [8, 9, 0], [9, 0, 0],
        [5, 2, 0], [8, 2, 0], [6, 3, 0], [9, 1, 0],
      ]
    ),
    xiangqi: C(
      "楚河将星座",
      "IMPERATOR",
      "ringed_giant",
      "中国象棋",
      "星环巨星域 · 楚河汉界手谈",
      [
        [-0.24, -0.26, 1.15, "α"],
        [0.0, -0.34, 1.38, "β"],
        [0.24, -0.26, 1.15, "γ"],
        [-0.22, -0.04, 1.0, ""],
        [0.22, -0.04, 1.0, ""],
        [-0.34, 0.14, 0.95, "δ"],
        [0.0, 0.12, 1.2, "ε"],
        [0.34, 0.14, 0.95, ""],
        [-0.18, 0.32, 0.9, ""],
        [0.18, 0.32, 0.9, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [0, 3, 1], [2, 4, 1],
        [3, 4, 1], [5, 6, 1], [6, 7, 1],
        [3, 6, 0], [4, 6, 0], [6, 8, 0], [6, 9, 0], [8, 9, 0],
      ]
    ),
    tictactoe: C(
      "井宿星格座",
      "CRUX MINOR",
      "ringed_giant",
      "井字棋",
      "星环巨星域 · 3×3 极速机锋",
      [
        [-0.26, -0.26, 1.18, "α"],
        [0.26, -0.26, 1.18, "β"],
        [0.0, 0.0, 1.38, "γ"],
        [-0.26, 0.26, 1.18, "δ"],
        [0.26, 0.26, 1.18, "ε"],
        [0.0, -0.26, 0.85, ""],
        [0.26, 0.0, 0.85, ""],
        [0.0, 0.26, 0.85, ""],
        [-0.26, 0.0, 0.85, ""],
      ],
      [
        [0, 2, 1], [2, 4, 1], [1, 2, 1], [2, 3, 1],
        [5, 6, 0], [6, 7, 0], [7, 8, 0], [8, 5, 0],
      ]
    ),
    othello: C(
      "蚀月双辉座",
      "ECLIPSIS",
      "ringed_giant",
      "黑白棋",
      "星环巨星域 · 8×8 反客为主",
      [
        [-0.18, -0.24, 1.2, "α"],
        [0.18, -0.24, 1.2, "β"],
        [0.32, 0.0, 1.05, ""],
        [0.18, 0.24, 1.2, "γ"],
        [-0.18, 0.24, 1.2, "δ"],
        [-0.32, 0.0, 1.05, ""],
        [0.0, -0.08, 1.32, "ε"],
        [0.0, 0.08, 1.1, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 0, 1],
        [0, 6, 0], [6, 7, 1], [7, 3, 0],
      ]
    ),
    connect4: C(
      "坠星四连座",
      "CADENS QUATTUOR",
      "ringed_giant",
      "四子棋",
      "星环巨星域 · 6×7 重力落子",
      [
        [-0.28, -0.28, 1.15, "α"],
        [-0.1, -0.1, 1.2, "β"],
        [0.08, 0.08, 1.26, "γ"],
        [0.26, 0.26, 1.34, "δ"],
        [-0.28, 0.26, 0.88, ""],
        [0.26, -0.28, 0.88, ""],
        [-0.1, 0.26, 0.84, ""],
        [0.08, -0.28, 0.84, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1],
        [0, 4, 0], [4, 6, 0], [6, 3, 0], [5, 7, 0], [7, 3, 0],
      ]
    ),
    ludo: C(
      "苍穹翼航座",
      "ALA CAELESTIS",
      "golden_star",
      "飞行棋",
      "炽金恒星域 · 掷六起飞航站竞速",
      [
        [0.0, -0.34, 1.38, "α"],
        [-0.32, 0.14, 1.12, "β"],
        [-0.08, 0.08, 1.0, ""],
        [0.0, 0.28, 1.18, "γ"],
        [0.08, 0.08, 1.0, ""],
        [0.32, 0.14, 1.12, "δ"],
        [0.0, -0.08, 1.15, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 0, 1],
        [0, 6, 1], [6, 3, 1],
      ]
    ),

    // --- 星穹视觉旗舰 (5) ---
    laser_chess: C(
      "折光镜阵座",
      "SPECULUM LUCIS",
      "pulsar_nebula",
      "星镜折射",
      "脉冲星云域 · 8×10 光学镜阵奇袭",
      [
        [-0.34, 0.26, 1.22, "α"],
        [-0.34, -0.18, 1.28, "β"],
        [0.08, -0.18, 1.32, "γ"],
        [0.08, 0.18, 1.26, "δ"],
        [0.36, -0.28, 1.36, "ε"],
        [-0.14, -0.32, 0.82, ""],
        [0.24, 0.28, 0.82, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1],
        [1, 5, 0], [5, 2, 0], [3, 6, 0], [6, 4, 0],
      ]
    ),
    azul: C(
      "玫瑰圣窗座",
      "ROSA VITREA",
      "golden_star",
      "琉璃花窗",
      "炽金恒星域 · 工坊选砖与彩窗镶嵌",
      [
        [0.0, 0.0, 1.4, "α"],
        [0.0, -0.32, 1.12, "β"],
        [0.22, -0.22, 1.0, ""],
        [0.32, 0.0, 1.12, "γ"],
        [0.22, 0.22, 1.0, ""],
        [0.0, 0.32, 1.12, "δ"],
        [-0.22, 0.22, 1.0, ""],
        [-0.32, 0.0, 1.12, "ε"],
        [-0.22, -0.22, 1.0, ""],
      ],
      [
        [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1],
        [5, 6, 1], [6, 7, 1], [7, 8, 1], [8, 1, 1],
        [0, 1, 0], [0, 3, 0], [0, 5, 0], [0, 7, 0],
      ]
    ),
    chain_reaction: C(
      "超新星核座",
      "SUPERNOVA",
      "black_hole",
      "量子链爆",
      "引力黑洞域 · 临界充能多米诺清屏",
      [
        [-0.08, -0.06, 1.38, "α"],
        [0.1, -0.04, 1.32, "β"],
        [0.0, 0.1, 1.28, "γ"],
        [-0.32, -0.24, 1.05, "δ"],
        [0.34, -0.2, 1.05, "ε"],
        [0.26, 0.28, 1.02, ""],
        [-0.26, 0.28, 1.02, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 0, 1],
        [0, 3, 1], [1, 4, 1], [2, 5, 1], [2, 6, 1],
      ]
    ),
    tsuro: C(
      "银河曲航座",
      "FLUMEN ASTRALE",
      "ringed_giant",
      "星河航道",
      "星环巨星域 · 贝塞尔星轨诱敌出界",
      [
        [-0.36, 0.22, 1.15, "α"],
        [-0.2, 0.02, 1.1, ""],
        [-0.02, -0.2, 1.32, "β"],
        [0.16, -0.02, 1.2, "γ"],
        [0.04, 0.22, 1.1, "δ"],
        [0.24, 0.28, 1.05, ""],
        [0.36, -0.14, 1.22, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [3, 6, 1], [1, 4, 0],
      ]
    ),
    peggle: C(
      "抛物彗星座",
      "COMETA ARCUS",
      "pulsar_nebula",
      "星辉弹珠",
      "脉冲星云域 · 0.1° 物理弹射狂热",
      [
        [0.0, -0.34, 1.38, "α"],
        [-0.18, -0.18, 1.12, "β"],
        [-0.28, 0.04, 1.24, "γ"],
        [-0.08, 0.22, 1.15, "δ"],
        [0.16, 0.08, 1.28, "ε"],
        [0.32, 0.26, 1.08, "ζ"],
        [0.22, -0.16, 0.9, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [0, 6, 0], [6, 4, 0],
      ]
    ),

    // --- 博弈策略 (6) ---
    liars_dice: C(
      "六面星骰座",
      "ALEA HEXA",
      "ringed_giant",
      "大话骰",
      "星环巨星域 · 摇盅叫点心理博弈",
      [
        [0.0, -0.32, 1.25, "α"],
        [0.28, -0.16, 1.12, "β"],
        [0.28, 0.16, 1.12, ""],
        [0.0, 0.32, 1.25, "γ"],
        [-0.28, 0.16, 1.12, "δ"],
        [-0.28, -0.16, 1.12, ""],
        [0.0, 0.0, 1.36, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 0, 1],
        [6, 1, 0], [6, 3, 1], [6, 5, 0],
      ]
    ),
    battleship: C(
      "北溟舰首座",
      "ARGO NAVIS",
      "ringed_giant",
      "海战棋",
      "星环巨星域 · 8×8 双雷达舰队追击",
      [
        [-0.36, 0.12, 1.18, "α"],
        [-0.2, 0.28, 1.05, ""],
        [0.18, 0.28, 1.1, "β"],
        [0.36, 0.08, 1.25, "γ"],
        [0.0, 0.12, 1.2, "δ"],
        [0.0, -0.28, 1.35, "ε"],
        [-0.2, -0.06, 0.92, ""],
        [0.22, -0.06, 0.95, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 0, 1],
        [4, 5, 1], [5, 6, 0], [6, 4, 0], [5, 7, 1], [7, 4, 0],
      ]
    ),
    pig_dice: C(
      "黄金天平座",
      "LIBRA FORTUNAE",
      "golden_star",
      "贪心骰子",
      "炽金恒星域 · 搏高分防爆收放之道",
      [
        [0.0, -0.28, 1.35, "α"],
        [-0.3, -0.08, 1.18, "β"],
        [0.3, -0.16, 1.18, "γ"],
        [-0.34, 0.14, 0.95, ""],
        [-0.2, 0.14, 0.95, ""],
        [0.2, 0.08, 0.95, ""],
        [0.36, 0.08, 0.95, ""],
        [0.0, 0.3, 1.15, "δ"],
      ],
      [
        [1, 0, 1], [0, 2, 1], [0, 7, 1],
        [1, 3, 0], [1, 4, 0], [3, 4, 1],
        [2, 5, 0], [2, 6, 0], [5, 6, 1],
      ]
    ),
    blackjack: C(
      "王爵牌冠座",
      "CORONA XXI",
      "ringed_giant",
      "二十一点",
      "星环巨星域 · 皇家牌桌同台对庄",
      [
        [-0.32, 0.18, 1.12, "α"],
        [-0.26, -0.16, 1.18, "β"],
        [-0.1, 0.04, 1.0, ""],
        [0.0, -0.28, 1.38, "γ"],
        [0.1, 0.04, 1.0, ""],
        [0.26, -0.16, 1.18, "δ"],
        [0.32, 0.18, 1.12, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 6, 1], [6, 0, 1],
      ]
    ),
    fate_roulette: C(
      "宿命弹巢座",
      "ROTA FATI",
      "black_hole",
      "命运轮盘",
      "引力黑洞域 · 战术弹巢道具对决",
      [
        [0.0, 0.0, 1.38, "α"],
        [0.0, -0.3, 1.18, "β"],
        [0.26, -0.15, 1.1, "γ"],
        [0.26, 0.15, 1.1, ""],
        [0.0, 0.3, 1.18, "δ"],
        [-0.26, 0.15, 1.1, ""],
        [-0.26, -0.15, 1.1, "ε"],
      ],
      [
        [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 6, 1], [6, 1, 1],
        [0, 1, 0], [0, 3, 0], [0, 5, 0],
      ]
    ),
    liars_bar: C(
      "高脚爵杯座",
      "CRATER MENDAX",
      "black_hole",
      "骗子酒馆",
      "引力黑洞域 · 暗牌虚实与翻牌抓包",
      [
        [-0.26, -0.28, 1.18, "α"],
        [0.26, -0.28, 1.18, "β"],
        [-0.16, -0.02, 1.05, ""],
        [0.16, -0.02, 1.05, ""],
        [0.0, 0.08, 1.32, "γ"],
        [0.0, 0.3, 1.12, "δ"],
        [-0.18, 0.34, 0.92, ""],
        [0.18, 0.34, 0.92, "ε"],
      ],
      [
        [0, 1, 1], [0, 2, 1], [1, 3, 1], [2, 4, 1], [3, 4, 1],
        [4, 5, 1], [5, 6, 1], [5, 7, 1], [6, 7, 0],
      ]
    ),

    // --- 推理 & 派对 DIY (7) ---
    mastermind: C(
      "六芒密锁座",
      "HEXAGRAMMA",
      "ringed_giant",
      "珠玑妙算",
      "星环巨星域 · 六色逻辑密码破译",
      [
        [0.0, -0.34, 1.3, "α"],
        [0.28, 0.16, 1.15, "β"],
        [-0.28, 0.16, 1.15, "γ"],
        [0.0, 0.34, 1.3, "δ"],
        [-0.28, -0.16, 1.15, "ε"],
        [0.28, -0.16, 1.15, "ζ"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 0, 1],
        [3, 4, 1], [4, 5, 1], [5, 3, 1],
      ]
    ),
    turtle_soup: C(
      "迷雾海龟座",
      "TESTUDO NEBULAE",
      "crimson_eclipse",
      "海龟汤",
      "血月蚀月域 · 迷雾卷宗是非推理",
      [
        [-0.18, -0.12, 1.15, "α"],
        [0.02, -0.2, 1.32, "β"],
        [0.2, -0.08, 1.15, "γ"],
        [0.16, 0.14, 1.05, ""],
        [-0.12, 0.16, 1.05, "δ"],
        [0.34, -0.18, 1.2, "ε"],
        [-0.34, 0.08, 0.9, ""],
        [-0.18, 0.3, 0.85, ""],
        [0.18, 0.28, 0.85, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 0, 1],
        [2, 5, 1], [0, 6, 0], [4, 7, 0], [3, 8, 0],
      ]
    ),
    twenty_questions: C(
      "问号星云座",
      "QUAESTIO",
      "binary_stars",
      "20 问",
      "伴生双星域 · 默契猜心与直觉推理",
      [
        [-0.16, -0.22, 1.1, "α"],
        [0.0, -0.34, 1.32, "β"],
        [0.2, -0.24, 1.18, "γ"],
        [0.2, -0.06, 1.12, ""],
        [0.02, 0.06, 1.24, "δ"],
        [0.0, 0.18, 1.05, ""],
        [0.0, 0.34, 1.38, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1],
      ]
    ),
    draw_guess: C(
      "调色星盘座",
      "PICTOR",
      "pulsar_nebula",
      "你画我猜",
      "脉冲星云域 · 灵感画板与视觉猜词",
      [
        [-0.24, -0.24, 1.18, "α"],
        [0.04, -0.32, 1.25, "β"],
        [0.28, -0.14, 1.15, "γ"],
        [0.24, 0.16, 1.12, ""],
        [-0.04, 0.28, 1.22, "δ"],
        [-0.28, 0.08, 1.1, "ε"],
        [-0.06, -0.06, 0.95, ""],
        [0.34, -0.32, 1.32, "ζ"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 0, 1],
        [6, 7, 1],
      ]
    ),
    old_maid: C(
      "愚者弯月座",
      "MORIO LUNA",
      "crimson_eclipse",
      "抽鬼牌",
      "血月蚀月域 · 扇形暗抽心理诱导",
      [
        [-0.3, -0.14, 1.18, "α"],
        [-0.14, 0.14, 1.1, ""],
        [0.0, -0.3, 1.36, "β"],
        [0.14, 0.14, 1.1, ""],
        [0.3, -0.14, 1.18, "γ"],
        [-0.22, 0.28, 1.05, "δ"],
        [0.22, 0.28, 1.05, "ε"],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [1, 5, 1], [3, 6, 1], [5, 6, 1],
      ]
    ),
    custom_board: C(
      "漫游棋旅座",
      "ITER LIBERUM",
      "binary_stars",
      "自定义冒险棋",
      "伴生双星域 · 28 格自由格旅工坊",
      [
        [-0.34, 0.28, 1.15, "α"],
        [-0.18, 0.28, 1.0, ""],
        [-0.18, 0.06, 1.12, "β"],
        [0.02, 0.06, 1.24, "γ"],
        [0.02, -0.14, 1.12, ""],
        [0.22, -0.14, 1.2, "δ"],
        [0.22, -0.32, 1.36, "ε"],
        [0.34, -0.24, 1.05, ""],
      ],
      [
        [0, 1, 1], [1, 2, 1], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 6, 1], [6, 7, 1], [5, 7, 0],
      ]
    ),
    truth_or_dare: C(
      "双星契约座",
      "COR BINARIUM",
      "binary_stars",
      "真心话大冒险",
      "伴生双星域 · 默契问答与心动挑战",
      [
        [-0.16, -0.05, 1.38, "α"],
        [0.16, -0.05, 1.32, "β"],
        [0.0, -0.16, 0.92, "γ"],
        [-0.26, -0.26, 0.85, ""],
        [-0.36, -0.08, 0.82, ""],
        [-0.24, 0.14, 0.88, "δ"],
        [0.0, 0.34, 1.15, "ε"],
        [0.24, 0.14, 0.88, "ζ"],
        [0.36, -0.08, 0.82, ""],
        [0.26, -0.26, 0.85, ""],
      ],
      [
        [0, 1, 1],
        [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 6, 1],
        [6, 7, 1], [7, 8, 1], [8, 9, 1], [9, 2, 1],
        [0, 2, 0], [1, 2, 0], [0, 5, 0], [1, 7, 0], [0, 6, 0], [1, 6, 0],
      ]
    ),
  };

  // -------------------------------------------------------------------------
  // 2. Procedural Cosmos State & Deterministic Starfield Generation
  // -------------------------------------------------------------------------
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const rand = mulberry32(20261204);

  const STAR_PALETTE = [
    "#c2dcff",
    "#e4f0ff",
    "#fdf8ec",
    "#ffe8b8",
    "#ffd18a",
    "#ffb999",
    "#d6c4ff",
  ];

  const BG_STARS = [];
  for (let i = 0; i < 480; i++) {
    let x, y;
    if (i < 220) {
      const u = rand();
      const spread = (rand() + rand() + rand() - 1.5) * 0.22;
      x = u;
      y = 0.72 - u * 0.56 + Math.sin(u * Math.PI) * -0.08 + spread;
    } else {
      x = rand();
      y = rand();
    }
    BG_STARS.push({
      x: (x + 1) % 1,
      y: (y + 1) % 1,
      z: 0.2 + rand() * 1.0,
      r: 0.38 + Math.pow(rand(), 3.6) * 2.1,
      color: STAR_PALETTE[Math.floor(rand() * STAR_PALETTE.length)],
      phase: rand() * Math.PI * 2,
      speed: 0.55 + rand() * 1.8,
      spike: rand() > 0.935,
    });
  }

  const GAME_KEYS = Object.keys(GAME_CONSTELLATIONS);
  const GAME_STARS_36 = GAME_KEYS.map((key, i) => {
    const u = (i + 0.5) / GAME_KEYS.length;
    const wave = Math.sin(u * Math.PI * 3.1 + 0.5) * 0.16;
    const jitterY = (rand() - 0.5) * 0.14;
    return {
      key,
      x: 0.06 + u * 0.88,
      y: Math.max(0.08, Math.min(0.58, 0.30 + wave + jitterY)),
      r: 1.45 + rand() * 1.35,
      phase: rand() * Math.PI * 2,
    };
  });

  const WARP_STARS = [];
  for (let i = 0; i < 180; i++) {
    const ang = rand() * Math.PI * 2;
    const dist = 0.07 + Math.pow(rand(), 0.7) * 0.93;
    WARP_STARS.push({
      ax: Math.cos(ang) * dist,
      ay: Math.sin(ang) * dist,
      z0: 0.12 + rand() * 1.65,
      color: rand() > 0.36 ? "#ffeac0" : rand() > 0.5 ? "#c2dcff" : "#e3c8ff",
      width: 0.75 + rand() * 1.65,
    });
  }

  const SOLAR_RAYS = [];
  for (let i = 0; i < 56; i++) {
    SOLAR_RAYS.push({
      angle: (i / 56) * Math.PI * 2 + (rand() - 0.5) * 0.06,
      len: 1.35 + rand() * 2.1,
      width: 0.05 + rand() * 0.09,
      phase: rand() * Math.PI * 2,
      speed: 0.3 + rand() * 0.6,
      alpha: 0.05 + rand() * 0.11,
    });
  }

  const BINARY_STREAM = [];
  for (let i = 0; i < 110; i++) {
    BINARY_STREAM.push({
      t0: rand(),
      offset: (rand() - 0.5) * 0.4,
      size: 0.7 + rand() * 1.6,
      speed: 0.08 + rand() * 0.14,
      warm: rand() > 0.45,
    });
  }

  const DISK_STREAMS = [];
  for (let i = 0; i < 280; i++) {
    const t = Math.pow(rand(), 1.15);
    const rNorm = 1.07 + t * 2.8;
    DISK_STREAMS.push({
      rNorm,
      angle: rand() * Math.PI * 2,
      arcLen: 0.55 + rand() * 1.5,
      speed: 0.52 / Math.pow(rNorm, 1.35),
      temp: 1 - t,
      thick: 0.55 + (1 - t) * 1.6 + rand() * 0.6,
      alpha: 0.06 + (1 - t) * 0.22,
      yOff: (rand() - 0.5) * 0.06,
    });
  }

  // -------------------------------------------------------------------------
  // 3. Canvas & DOM Bindings
  // -------------------------------------------------------------------------
  let canvas = null;
  let ctx = null;
  let act1El = null;
  let act2aEl = null;
  let act2bEl = null;
  let rafId = 0;
  let lastTs = 0;

  const state = {
    act: "3", // default Act 3 until syncRoom determines whether to play intro
    game: "gomoku",
    roomId: "",
    theme: "dark",
    lite: false,
    time: 1.2,
    plungeProgress: 0,
    titleProgress: 1,
    mouseX: 0,
    mouseY: 0,
    width: window.innerWidth,
    height: window.innerHeight,
    dpr: Math.min(window.devicePixelRatio || 1, 2),
    frozen: false,
  };

  function getDef(gameKey) {
    return GAME_CONSTELLATIONS[gameKey] || GAME_CONSTELLATIONS.gomoku;
  }

  function resize() {
    if (!canvas || !ctx) return;
    state.width = window.innerWidth;
    state.height = window.innerHeight;
    state.dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(state.width * state.dpr);
    canvas.height = Math.round(state.height * state.dpr);
    ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
    renderFrame();
  }

  // -------------------------------------------------------------------------
  // 4. Drawing Primitives & 6 Living Celestial Bodies
  // -------------------------------------------------------------------------
  function drawDiffractionStar(x, y, radius, color, alpha, spikeScale) {
    if (alpha <= 0.01) return;
    ctx.save();
    ctx.globalAlpha = Math.min(1, alpha);

    const halo = ctx.createRadialGradient(x, y, 0, x, y, radius * 5.6);
    halo.addColorStop(0, color);
    halo.addColorStop(0.24, "rgba(255, 232, 178, 0.42)");
    halo.addColorStop(0.62, "rgba(130, 168, 255, 0.11)");
    halo.addColorStop(1, "rgba(255, 220, 150, 0)");
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(x, y, radius * 5.6, 0, Math.PI * 2);
    ctx.fill();

    if (spikeScale > 0) {
      const len = radius * 8.2 * spikeScale;
      const gH = ctx.createLinearGradient(x - len, y, x + len, y);
      gH.addColorStop(0, "rgba(255, 244, 214, 0)");
      gH.addColorStop(0.5, color);
      gH.addColorStop(1, "rgba(255, 244, 214, 0)");
      ctx.strokeStyle = gH;
      ctx.lineWidth = Math.max(0.75, radius * 0.42);
      ctx.beginPath();
      ctx.moveTo(x - len, y);
      ctx.lineTo(x + len, y);
      ctx.stroke();

      const gV = ctx.createLinearGradient(x, y - len * 0.88, x, y + len * 0.88);
      gV.addColorStop(0, "rgba(255, 244, 214, 0)");
      gV.addColorStop(0.5, color);
      gV.addColorStop(1, "rgba(255, 244, 214, 0)");
      ctx.strokeStyle = gV;
      ctx.beginPath();
      ctx.moveTo(x, y - len * 0.88);
      ctx.lineTo(x, y + len * 0.88);
      ctx.stroke();
    }

    ctx.fillStyle = "#fffef9";
    ctx.beginPath();
    ctx.arc(x, y, Math.max(0.85, radius), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawOrganicCosmos(w, h, t, pal) {
    if (state.theme === "light" && state.act === "3") {
      // Antique Star Atlas Parchment (Daylight manuscript mode)
      const bg = ctx.createLinearGradient(0, 0, 0, h);
      bg.addColorStop(0, "#f5efe2");
      bg.addColorStop(0.5, "#eee6d5");
      bg.addColorStop(1, "#e7dec9");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, w, h);

      // Faint antique meridian arcs in muted slate-gold ink
      ctx.save();
      ctx.strokeStyle = "rgba(138, 108, 52, 0.14)";
      ctx.lineWidth = 1;
      const r0 = Math.min(w, h) * 0.45;
      ctx.beginPath();
      ctx.arc(w * 0.36, h * 0.52, r0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(w * 0.36, h * 0.52, r0 * 1.38, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
      return;
    }

    const sky = ctx.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, pal.top);
    sky.addColorStop(0.48, pal.mid);
    sky.addColorStop(1, pal.bot);
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    // Sweeping organic Milky Way dust ribbons
    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const lobes = [
      { x: 0.14, y: 0.64, rx: 0.34, ry: 0.16, rot: -0.42, c: pal.n1 },
      { x: 0.34, y: 0.48, rx: 0.38, ry: 0.18, rot: -0.36, c: pal.n2 },
      { x: 0.56, y: 0.34, rx: 0.42, ry: 0.19, rot: -0.30, c: pal.n1 },
      { x: 0.78, y: 0.22, rx: 0.34, ry: 0.16, rot: -0.28, c: pal.n2 },
      { x: 0.46, y: 0.40, rx: 0.24, ry: 0.10, rot: -0.34, c: "rgba(248, 220, 168, 0.08)" },
      { x: 0.82, y: 0.72, rx: 0.28, ry: 0.18, rot: 0.22, c: pal.n1 },
    ];
    for (let i = 0; i < lobes.length; i++) {
      const lb = lobes[i];
      const breathe = state.lite ? 1 : 1 + Math.sin(t * 0.16 + i * 1.4) * 0.05;
      const driftX = state.lite ? 0 : Math.sin(t * 0.08 + i * 2.1) * 14;
      const driftY = state.lite ? 0 : Math.cos(t * 0.07 + i * 1.7) * 8;
      ctx.save();
      ctx.translate(lb.x * w + driftX, lb.y * h + driftY);
      ctx.rotate(lb.rot);
      ctx.scale(breathe, (lb.ry / lb.rx) * breathe);
      const R = lb.rx * w;
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, R);
      g.addColorStop(0, lb.c);
      g.addColorStop(0.5, lb.c.replace(/[\d.]+\)$/, "0.06)"));
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(0, 0, R, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    ctx.restore();

    if (!state.lite) {
      const meteorCycle = (t * 0.2) % 1;
      if (meteorCycle < 0.35) {
        const mp = meteorCycle / 0.35;
        const mx = w * (0.74 - mp * 0.26);
        const my = h * (0.10 + mp * 0.14);
        const mAlpha = Math.sin(mp * Math.PI) * 0.8;
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        const mg = ctx.createLinearGradient(mx, my, mx + 118, my - 62);
        mg.addColorStop(0, `rgba(255, 248, 224, ${mAlpha.toFixed(3)})`);
        mg.addColorStop(0.35, `rgba(245, 210, 140, ${(mAlpha * 0.45).toFixed(3)})`);
        mg.addColorStop(1, "rgba(180, 210, 255, 0)");
        ctx.strokeStyle = mg;
        ctx.lineWidth = 1.5;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(mx, my);
        ctx.lineTo(mx + 118, my - 62);
        ctx.stroke();
        ctx.fillStyle = `rgba(255, 253, 245, ${mAlpha.toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(mx, my, 1.9, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }
  }

  function drawBackgroundStars(w, h, t, px, py) {
    const isLight = state.theme === "light" && state.act === "3";
    for (const s of BG_STARS) {
      const x = (s.x * w + px * s.z * 10 + w) % w;
      const y = (s.y * h + py * s.z * 6 + h) % h;
      const tw = state.lite ? 0.78 : 0.54 + 0.46 * Math.sin(t * s.speed + s.phase);
      if (isLight) {
        ctx.fillStyle = "rgba(44, 62, 102, 0.22)";
        ctx.globalAlpha = tw;
        ctx.beginPath();
        ctx.arc(x, y, s.r * 0.85, 0, Math.PI * 2);
        ctx.fill();
      } else if (s.spike) {
        drawDiffractionStar(x, y, s.r, s.color, tw * 0.9, 0.62);
      } else {
        ctx.fillStyle = s.color;
        ctx.globalAlpha = tw * 0.84;
        ctx.beginPath();
        ctx.arc(x, y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  // Body 1: Radiant Golden Star (炽金恒星 — 柔和丝绒日冕，温润不刺眼)
  function drawGoldenStar(cx, cy, r, t, opacity) {
    if (opacity <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.globalAlpha = opacity;

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const bloom = ctx.createRadialGradient(0, 0, r * 0.25, 0, 0, r * 5.6);
    bloom.addColorStop(0, "rgba(250, 232, 188, 0.56)");
    bloom.addColorStop(0.22, "rgba(232, 182, 104, 0.34)");
    bloom.addColorStop(0.48, "rgba(196, 114, 54, 0.16)");
    bloom.addColorStop(0.74, "rgba(96, 84, 168, 0.08)");
    bloom.addColorStop(1, "rgba(8, 14, 34, 0)");
    ctx.fillStyle = bloom;
    ctx.beginPath();
    ctx.arc(0, 0, r * 5.6, 0, Math.PI * 2);
    ctx.fill();

    ctx.globalCompositeOperation = "lighter";
    for (const ray of SOLAR_RAYS) {
      const a = ray.angle + Math.sin(t * ray.speed + ray.phase) * 0.04 + t * 0.014;
      const len = r * (ray.len * 0.96 + Math.sin(t * ray.speed * 1.3 + ray.phase) * 0.22);
      const g = ctx.createLinearGradient(0, 0, Math.cos(a) * len, Math.sin(a) * len);
      g.addColorStop(0, `rgba(248, 226, 174, ${(ray.alpha * 0.72).toFixed(3)})`);
      g.addColorStop(0.45, `rgba(226, 158, 72, ${(ray.alpha * 0.42).toFixed(3)})`);
      g.addColorStop(1, "rgba(190, 82, 38, 0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.arc(0, 0, len, a - ray.width * 1.25, a + ray.width * 1.25);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();

    // Softly feathered luminous photosphere (no harsh white glare or hard border)
    const sphere = ctx.createRadialGradient(-r * 0.14, -r * 0.14, r * 0.06, 0, 0, r * 1.12);
    sphere.addColorStop(0, "#fdf2d8");
    sphere.addColorStop(0.45, "#f0cf8c");
    sphere.addColorStop(0.76, "rgba(218, 142, 64, 0.88)");
    sphere.addColorStop(0.94, "rgba(186, 98, 42, 0.35)");
    sphere.addColorStop(1, "rgba(186, 98, 42, 0)");
    ctx.fillStyle = sphere;
    ctx.beginPath();
    ctx.arc(0, 0, r * 1.12, 0, Math.PI * 2);
    ctx.fill();

    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const glint = r * 3.8;
    const g1 = ctx.createLinearGradient(-glint, 0, glint, 0);
    g1.addColorStop(0, "rgba(248, 224, 174, 0)");
    g1.addColorStop(0.5, "rgba(250, 236, 200, 0.38)");
    g1.addColorStop(1, "rgba(248, 224, 174, 0)");
    ctx.strokeStyle = g1;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(-glint, 0);
    ctx.lineTo(glint, 0);
    ctx.stroke();

    const g2 = ctx.createLinearGradient(0, -glint * 0.65, 0, glint * 0.65);
    g2.addColorStop(0, "rgba(248, 224, 174, 0)");
    g2.addColorStop(0.5, "rgba(250, 236, 200, 0.30)");
    g2.addColorStop(1, "rgba(248, 224, 174, 0)");
    ctx.strokeStyle = g2;
    ctx.lineWidth = 1.0;
    ctx.beginPath();
    ctx.moveTo(0, -glint * 0.65);
    ctx.lineTo(0, glint * 0.65);
    ctx.stroke();
    ctx.restore();

    ctx.restore();
  }

  // Body 2: Gargantua Black Hole (引力黑洞 — 深邃丝绒暗金吸积盘，柔和不过曝)
  function drawBlackHole(cx, cy, coreR, tiltRad, t, opacity) {
    if (opacity <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(tiltRad);
    ctx.globalAlpha = opacity;
    const squash = 0.24;

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const corona = ctx.createRadialGradient(0, 0, coreR * 0.9, 0, 0, coreR * 5.2);
    corona.addColorStop(0, "rgba(232, 184, 112, 0.32)");
    corona.addColorStop(0.24, "rgba(206, 122, 54, 0.22)");
    corona.addColorStop(0.50, "rgba(148, 64, 42, 0.12)");
    corona.addColorStop(0.75, "rgba(66, 94, 196, 0.09)");
    corona.addColorStop(1, "rgba(6, 12, 34, 0)");
    ctx.fillStyle = corona;
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 5.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Soft gravitational lensing upper & lower halos (screen blend prevents white blowout)
    ctx.save();
    ctx.globalCompositeOperation = "screen";
    for (let i = 0; i < 6; i++) {
      const f = i / 5;
      const rArc = coreR * (1.03 + f * 0.58);
      const lw = coreR * (0.12 + f * 0.18);
      const aTop = (1 - f) * 0.14;
      const gTop = ctx.createLinearGradient(-rArc, -rArc, rArc, 0);
      gTop.addColorStop(0, `rgba(128, 166, 236, ${(aTop * 0.65).toFixed(3)})`);
      gTop.addColorStop(0.30, `rgba(242, 212, 152, ${(aTop * 0.95).toFixed(3)})`);
      gTop.addColorStop(0.64, `rgba(218, 134, 58, ${(aTop * 0.80).toFixed(3)})`);
      gTop.addColorStop(1, `rgba(166, 62, 34, ${(aTop * 0.45).toFixed(3)})`);
      ctx.strokeStyle = gTop;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.arc(0, coreR * 0.04, rArc, Math.PI * 1.03, Math.PI * 1.97);
      ctx.stroke();

      ctx.strokeStyle = `rgba(214, 128, 56, ${(aTop * 0.40).toFixed(3)})`;
      ctx.lineWidth = lw * 0.58;
      ctx.beginPath();
      ctx.arc(0, -coreR * 0.03, rArc * 0.95, Math.PI * 0.05, Math.PI * 0.95);
      ctx.stroke();
    }
    ctx.restore();

    function drawAccretionHalf(isFront) {
      ctx.save();
      ctx.globalCompositeOperation = "screen";
      ctx.save();
      ctx.scale(1, squash);
      const innerR = coreR * 1.04;
      const outerR = coreR * 4.25;
      const sheet = ctx.createRadialGradient(-coreR * 0.36, 0, innerR * 0.92, 0, 0, outerR);
      sheet.addColorStop(0, "rgba(246, 224, 174, 0.44)");
      sheet.addColorStop(0.16, "rgba(232, 176, 98, 0.34)");
      sheet.addColorStop(0.38, "rgba(206, 118, 48, 0.22)");
      sheet.addColorStop(0.62, "rgba(164, 64, 34, 0.12)");
      sheet.addColorStop(0.82, "rgba(82, 114, 212, 0.09)");
      sheet.addColorStop(1, "rgba(18, 28, 72, 0)");
      ctx.fillStyle = sheet;
      ctx.beginPath();
      if (isFront) {
        ctx.arc(0, 0, outerR, 0, Math.PI);
        ctx.arc(0, 0, innerR, Math.PI, 0, true);
      } else {
        ctx.arc(0, 0, outerR, Math.PI, Math.PI * 2);
        ctx.arc(0, 0, innerR, Math.PI * 2, Math.PI, true);
      }
      ctx.closePath();
      ctx.fill();
      ctx.restore();

      for (const p of DISK_STREAMS) {
        const a0 = p.angle + t * p.speed;
        const midA = a0 + p.arcLen * 0.5;
        if (isFront ? Math.sin(midA) < -0.05 : Math.sin(midA) >= -0.05) continue;
        const r = coreR * p.rNorm;
        const doppler = 0.58 + 0.36 * Math.max(0, -Math.cos(midA));
        let col;
        if (p.temp > 0.72) col = `rgba(246, 222, 168, ${(p.alpha * doppler * 0.65).toFixed(3)})`;
        else if (p.temp > 0.4) col = `rgba(224, 148, 64, ${(p.alpha * doppler * 0.68).toFixed(3)})`;
        else if (Math.cos(midA) < -0.15) col = `rgba(124, 162, 232, ${(p.alpha * 0.56).toFixed(3)})`;
        else col = `rgba(188, 76, 38, ${(p.alpha * 0.58).toFixed(3)})`;
        ctx.strokeStyle = col;
        ctx.lineWidth = p.thick * (coreR / 68);
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.ellipse(0, p.yOff * coreR, r, r * squash, 0, a0, a0 + p.arcLen);
        ctx.stroke();
      }
      ctx.restore();
    }

    drawAccretionHalf(false);

    const voidSphere = ctx.createRadialGradient(0, 0, coreR * 0.45, 0, 0, coreR * 1.02);
    voidSphere.addColorStop(0, "#000104");
    voidSphere.addColorStop(0.86, "#02030a");
    voidSphere.addColorStop(1, "#090d1f");
    ctx.fillStyle = voidSphere;
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 1.01, 0, Math.PI * 2);
    ctx.fill();

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    ctx.strokeStyle = "rgba(244, 212, 152, 0.54)";
    ctx.lineWidth = Math.max(1.0, coreR * 0.022);
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 1.01, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    drawAccretionHalf(true);

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const ridgeG = ctx.createLinearGradient(-coreR * 2.4, 0, coreR * 2.4, 0);
    ridgeG.addColorStop(0, "rgba(124, 164, 236, 0)");
    ridgeG.addColorStop(0.28, "rgba(236, 194, 124, 0.28)");
    ridgeG.addColorStop(0.48, "rgba(248, 226, 178, 0.36)");
    ridgeG.addColorStop(0.74, "rgba(216, 128, 52, 0.20)");
    ridgeG.addColorStop(1, "rgba(176, 66, 32, 0)");
    ctx.strokeStyle = ridgeG;
    ctx.lineWidth = coreR * 0.11;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.ellipse(0, 0, coreR * 1.36, coreR * 1.36 * squash, 0, Math.PI * 0.08, Math.PI * 0.92);
    ctx.stroke();
    ctx.restore();

    ctx.restore();
  }

  // Body 3: Binary Twin Stars (伴生双星)
  function drawBinaryStars(cx, cy, span, t, opacity) {
    if (opacity <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.globalAlpha = opacity;

    const orbitA = -0.22 + Math.sin(t * 0.2) * 0.05;
    const x1 = -Math.cos(orbitA) * span * 0.5;
    const y1 = -Math.sin(orbitA) * span * 0.5;
    const x2 = Math.cos(orbitA) * span * 0.5;
    const y2 = Math.sin(orbitA) * span * 0.5;

    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const bridgeG = ctx.createLinearGradient(x1, y1, x2, y2);
    bridgeG.addColorStop(0, "rgba(255, 214, 142, 0.52)");
    bridgeG.addColorStop(0.5, "rgba(232, 168, 224, 0.32)");
    bridgeG.addColorStop(1, "rgba(138, 196, 255, 0.52)");
    ctx.strokeStyle = bridgeG;
    ctx.lineWidth = span * 0.13;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.bezierCurveTo(x1 * 0.3, y1 - span * 0.2, x2 * 0.3, y2 + span * 0.2, x2, y2);
    ctx.stroke();

    for (const m of BINARY_STREAM) {
      const u = (m.t0 + t * m.speed) % 1;
      const bx = x1 + (x2 - x1) * u;
      const by = y1 + (y2 - y1) * u + Math.sin(u * Math.PI * 2) * span * 0.11 + m.offset * span * 0.2;
      ctx.fillStyle = m.warm ? "rgba(255, 228, 172, 0.7)" : "rgba(164, 212, 255, 0.7)";
      ctx.beginPath();
      ctx.arc(bx, by, m.size, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    drawGoldenStar(x1, y1, span * 0.2, t, opacity);

    ctx.save();
    ctx.translate(x2, y2);
    const r2 = span * 0.165;
    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const b2 = ctx.createRadialGradient(0, 0, r2 * 0.3, 0, 0, r2 * 6.0);
    b2.addColorStop(0, "rgba(232, 246, 255, 0.94)");
    b2.addColorStop(0.2, "rgba(136, 196, 255, 0.6)");
    b2.addColorStop(0.45, "rgba(92, 124, 242, 0.25)");
    b2.addColorStop(1, "rgba(12, 20, 56, 0)");
    ctx.fillStyle = b2;
    ctx.beginPath();
    ctx.arc(0, 0, r2 * 6.0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    const s2 = ctx.createRadialGradient(-r2 * 0.16, -r2 * 0.16, r2 * 0.08, 0, 0, r2);
    s2.addColorStop(0, "#ffffff");
    s2.addColorStop(0.55, "#d8eeff");
    s2.addColorStop(0.86, "#7ab8ff");
    s2.addColorStop(1, "#4478d6");
    ctx.fillStyle = s2;
    ctx.beginPath();
    ctx.arc(0, 0, r2, 0, Math.PI * 2);
    ctx.fill();
    drawDiffractionStar(0, 0, r2 * 0.22, "#e8f6ff", 0.9, 2.3);
    ctx.restore();

    ctx.restore();
  }

  // Body 4: Crimson Lunar Eclipse (血月蚀月)
  function drawCrimsonEclipse(cx, cy, r, t, opacity) {
    if (opacity <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.globalAlpha = opacity;

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const glow = ctx.createRadialGradient(0, 0, r * 0.85, 0, 0, r * 5.2);
    glow.addColorStop(0, "rgba(246, 138, 92, 0.64)");
    glow.addColorStop(0.22, "rgba(196, 54, 48, 0.38)");
    glow.addColorStop(0.52, "rgba(94, 34, 78, 0.17)");
    glow.addColorStop(1, "rgba(10, 6, 18, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, r * 5.2, 0, Math.PI * 2);
    ctx.fill();

    ctx.globalCompositeOperation = "lighter";
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + 0.35 + t * 0.015;
      ctx.save();
      ctx.rotate(a);
      ctx.scale(1.85, 0.72);
      const sg = ctx.createRadialGradient(r * 0.55, 0, r * 0.15, r * 0.55, 0, r * 1.45);
      sg.addColorStop(0, "rgba(255, 178, 130, 0.2)");
      sg.addColorStop(0.5, "rgba(196, 56, 48, 0.1)");
      sg.addColorStop(1, "rgba(120, 30, 48, 0)");
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.arc(r * 0.55, 0, r * 1.45, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    ctx.restore();

    const moon = ctx.createRadialGradient(r * 0.25, -r * 0.25, r * 0.1, 0, 0, r);
    moon.addColorStop(0, "#12070d");
    moon.addColorStop(0.74, "#1c0912");
    moon.addColorStop(0.94, "#59181d");
    moon.addColorStop(1, "#c94a36");
    ctx.fillStyle = moon;
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fill();

    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    ctx.strokeStyle = "rgba(255, 224, 184, 0.92)";
    ctx.lineWidth = Math.max(1.8, r * 0.04);
    ctx.beginPath();
    ctx.arc(0, 0, r * 1.005, -Math.PI * 0.62, Math.PI * 0.12);
    ctx.stroke();

    drawDiffractionStar(Math.cos(-0.68) * r, Math.sin(-0.68) * r, r * 0.12, "#fff2dc", 1.0, 2.7);
    ctx.restore();

    ctx.restore();
  }

  // Body 5: Ringed Gas Giant (星环巨行星 · 静谧史诗感)
  function drawRingedGiant(cx, cy, r, t, opacity) {
    if (opacity <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-0.34);
    ctx.globalAlpha = opacity;

    // Soft planetary atmosphere halo
    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const halo = ctx.createRadialGradient(-r * 0.25, -r * 0.2, r * 0.6, 0, 0, r * 3.8);
    halo.addColorStop(0, "rgba(148, 188, 255, 0.34)");
    halo.addColorStop(0.4, "rgba(222, 184, 114, 0.18)");
    halo.addColorStop(1, "rgba(8, 14, 34, 0)");
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(0, 0, r * 3.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    function drawRings(isFront) {
      ctx.save();
      const bands = [
        { rad: r * 1.48, w: r * 0.14, col: "rgba(218, 188, 132, 0.42)" },
        { rad: r * 1.82, w: r * 0.22, col: "rgba(240, 214, 162, 0.56)" },
        { rad: r * 2.18, w: r * 0.12, col: "rgba(154, 184, 235, 0.36)" },
        { rad: r * 2.42, w: r * 0.06, col: "rgba(232, 206, 152, 0.28)" },
      ];
      for (const b of bands) {
        ctx.strokeStyle = b.col;
        ctx.lineWidth = b.w;
        ctx.beginPath();
        ctx.ellipse(0, 0, b.rad, b.rad * 0.27, 0, isFront ? 0 : Math.PI, isFront ? Math.PI : Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
    }

    drawRings(false);

    // Banded celestial gas giant sphere with crisp crescent sunlit limb
    const planet = ctx.createRadialGradient(-r * 0.38, -r * 0.34, r * 0.12, 0, 0, r * 1.12);
    planet.addColorStop(0, "#f2ddb2");
    planet.addColorStop(0.28, "#8c9dc4");
    planet.addColorStop(0.58, "#2d4072");
    planet.addColorStop(0.84, "#111a36");
    planet.addColorStop(1, "#060a18");
    ctx.fillStyle = planet;
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fill();

    // Rim crescent highlight
    ctx.strokeStyle = "rgba(255, 236, 192, 0.65)";
    ctx.lineWidth = Math.max(1.2, r * 0.035);
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.99, Math.PI * 0.9, Math.PI * 1.65);
    ctx.stroke();

    drawRings(true);
    ctx.restore();
  }

  // Body 6: Pulsar Nebula & Twin Polar Jets (脉冲星云)
  function drawPulsarNebula(cx, cy, r, t, opacity) {
    if (opacity <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-0.46 + Math.sin(t * 0.3) * 0.03);
    ctx.globalAlpha = opacity;

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const neb = ctx.createRadialGradient(0, 0, r * 0.2, 0, 0, r * 4.8);
    neb.addColorStop(0, "rgba(224, 242, 255, 0.85)");
    neb.addColorStop(0.18, "rgba(116, 168, 255, 0.48)");
    neb.addColorStop(0.42, "rgba(164, 96, 232, 0.28)");
    neb.addColorStop(0.72, "rgba(242, 168, 92, 0.12)");
    neb.addColorStop(1, "rgba(8, 12, 34, 0)");
    ctx.fillStyle = neb;
    ctx.beginPath();
    ctx.arc(0, 0, r * 4.8, 0, Math.PI * 2);
    ctx.fill();

    // Twin delicate relativistic polar light jets
    ctx.globalCompositeOperation = "lighter";
    const jetLen = r * 5.2;
    const jg = ctx.createLinearGradient(0, -jetLen, 0, jetLen);
    jg.addColorStop(0, "rgba(130, 190, 255, 0)");
    jg.addColorStop(0.35, "rgba(168, 212, 255, 0.32)");
    jg.addColorStop(0.5, "rgba(255, 250, 238, 0.88)");
    jg.addColorStop(0.65, "rgba(168, 212, 255, 0.32)");
    jg.addColorStop(1, "rgba(130, 190, 255, 0)");
    ctx.strokeStyle = jg;
    ctx.lineWidth = r * 0.12;
    ctx.beginPath();
    ctx.moveTo(0, -jetLen);
    ctx.lineTo(0, jetLen);
    ctx.stroke();

    // Equatorial magnetic dust ring
    ctx.strokeStyle = "rgba(245, 206, 134, 0.42)";
    ctx.lineWidth = r * 0.08;
    ctx.beginPath();
    ctx.ellipse(0, 0, r * 1.9, r * 0.48, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    drawDiffractionStar(0, 0, r * 0.28, "#f0f7ff", 1.0, 2.5);
    ctx.restore();
  }

  function drawCelestialBody(bodyType, cx, cy, size, t, opacity) {
    if (state.theme === "light" && state.act === "3") return;
    if (bodyType === "golden_star") drawGoldenStar(cx, cy, size, t, opacity);
    else if (bodyType === "black_hole") drawBlackHole(cx, cy, size * 1.05, -0.22, t, opacity);
    else if (bodyType === "binary_stars") drawBinaryStars(cx, cy, size * 2.9, t, opacity);
    else if (bodyType === "crimson_eclipse") drawCrimsonEclipse(cx, cy, size * 1.05, t, opacity);
    else if (bodyType === "ringed_giant") drawRingedGiant(cx, cy, size * 0.96, t, opacity);
    else drawPulsarNebula(cx, cy, size * 0.92, t, opacity);
  }

  function drawAstrolabeRings(cx, cy, baseR, rot, alpha) {
    if (alpha <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.globalAlpha = alpha;
    const rings = [
      { r: baseR * 0.56, ticks: 36, w: 0.9, dir: 1 },
      { r: baseR * 0.84, ticks: 72, w: 1.3, dir: -0.7 },
      { r: baseR * 1.12, ticks: 120, w: 2.1, dir: 0.45 },
    ];
    for (const rg of rings) {
      ctx.save();
      ctx.rotate(rot * rg.dir);
      ctx.strokeStyle = "rgba(218, 182, 112, 0.65)";
      ctx.lineWidth = rg.w;
      ctx.beginPath();
      ctx.arc(0, 0, rg.r, 0, Math.PI * 2);
      ctx.stroke();
      for (let i = 0; i < rg.ticks; i++) {
        const a = (i / rg.ticks) * Math.PI * 2;
        const major = i % 6 === 0;
        const inner = rg.r - (major ? 12 : 5);
        ctx.strokeStyle = major ? "rgba(247, 223, 166, 0.72)" : "rgba(207, 169, 98, 0.30)";
        ctx.lineWidth = major ? 1.2 : 0.7;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * inner, Math.sin(a) * inner);
        ctx.lineTo(Math.cos(a) * rg.r, Math.sin(a) * rg.r);
        ctx.stroke();
      }
      ctx.restore();
    }
    ctx.fillStyle = "rgba(246, 222, 166, 0.88)";
    ctx.font = '13px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const degs = [
      { a: -Math.PI / 2, txt: "0°" }, { a: -Math.PI / 4, txt: "45°" },
      { a: 0, txt: "90°" }, { a: Math.PI / 4, txt: "135°" },
      { a: Math.PI / 2, txt: "180°" }, { a: (3 * Math.PI) / 4, txt: "225°" },
      { a: Math.PI, txt: "270°" }, { a: (-3 * Math.PI) / 4, txt: "315°" },
    ];
    for (const d of degs) {
      ctx.fillText(d.txt, Math.cos(d.a) * baseR * 0.97, Math.sin(d.a) * baseR * 0.97);
    }
    ctx.restore();
  }

  function drawConstellation(gameKey, cx, cy, scale, progress, alpha, showLabels, t) {
    const def = getDef(gameKey);
    if (alpha <= 0.01) return;
    const isLight = state.theme === "light" && state.act === "3";
    ctx.save();
    ctx.globalAlpha = alpha;

    const pts = def.stars.map((s) => ({
      x: cx + s[0] * scale,
      y: cy + s[1] * scale,
      mag: s[2],
      label: s[3] || "",
    }));

    if (!isLight) {
      ctx.save();
      ctx.globalCompositeOperation = "screen";
      const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, scale * 0.56);
      glow.addColorStop(0, "rgba(246, 198, 118, 0.14)");
      glow.addColorStop(0.55, "rgba(96, 134, 238, 0.08)");
      glow.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(cx, cy, scale * 0.56, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    const edgeCount = def.edges.length;
    for (let i = 0; i < edgeCount; i++) {
      const [aIdx, bIdx, isPrimary] = def.edges[i];
      const segStart = (i / Math.max(1, edgeCount)) * 0.62;
      const segP = Math.max(0, Math.min(1, (progress - segStart) / 0.38));
      if (segP <= 0) continue;

      const p1 = pts[aIdx];
      const p2 = pts[bIdx];
      if (!p1 || !p2) continue;
      const ex = p1.x + (p2.x - p1.x) * segP;
      const ey = p1.y + (p2.y - p1.y) * segP;

      if (isPrimary && !isLight) {
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        ctx.strokeStyle = "rgba(255, 224, 152, 0.24)";
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y);
        ctx.lineTo(ex, ey);
        ctx.stroke();
        ctx.restore();
      }

      ctx.strokeStyle = isLight
        ? isPrimary
          ? "rgba(42, 62, 108, 0.48)"
          : "rgba(138, 106, 52, 0.28)"
        : isPrimary
          ? "rgba(255, 232, 176, 0.90)"
          : "rgba(210, 176, 112, 0.42)";
      ctx.lineWidth = isPrimary ? 1.75 : 0.95;
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(ex, ey);
      ctx.stroke();
    }

    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      const starP = Math.max(0, Math.min(1, (progress - i * 0.04) / 0.3));
      if (starP <= 0) continue;
      const pulse = state.lite ? 0.94 : 0.88 + 0.12 * Math.sin(t * 2.2 + i * 0.9);
      const isHero = p.mag >= 1.0;
      if (isLight) {
        ctx.fillStyle = isHero ? "#243766" : "#8b6628";
        ctx.beginPath();
        ctx.arc(p.x, p.y, (isHero ? 3.2 : 2.0) * p.mag, 0, Math.PI * 2);
        ctx.fill();
      } else {
        drawDiffractionStar(
          p.x,
          p.y,
          (isHero ? 3.3 : 2.0) * p.mag * starP,
          isHero ? "#fff5d6" : "#dceaff",
          alpha * starP * pulse,
          isHero ? 1.35 : 0.7
        );
      }
      if (showLabels && p.label && starP > 0.7) {
        ctx.fillStyle = isLight ? "rgba(44, 62, 102, 0.65)" : "rgba(246, 220, 162, 0.86)";
        ctx.font = 'italic 12px Georgia, "Times New Roman", serif';
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(p.label, p.x + 11, p.y - 9);
      }
    }
    ctx.restore();
  }

  function renderFrame() {
    if (!ctx) return;
    const w = state.width;
    const h = state.height;
    const t = state.time;
    const px = state.mouseX;
    const py = state.mouseY;
    const def = getDef(state.game);
    const pal = SKY_THEMES[def.body] || SKY_THEMES.golden_star;

    drawOrganicCosmos(w, h, t, pal);
    drawBackgroundStars(w, h, t, px, py);

    if (state.act === "1") {
      // Act I: Flowing Milky Way + subtle distant current-game celestial body + 36 living stars
      drawCelestialBody(
        def.body,
        w * 0.23 + px * 8,
        h * 0.24 + py * 5,
        Math.min(w, h) * 0.042,
        t,
        0.78
      );
      for (const gs of GAME_STARS_36) {
        const isTarget = gs.key === state.game;
        const sx = (isTarget ? 0.56 : gs.x) * w + px * 9;
        const sy = (isTarget ? 0.25 : gs.y) * h + py * 5;
        const tw = 0.68 + 0.32 * Math.sin(t * 2.0 + gs.phase);
        if (isTarget) {
          drawDiffractionStar(sx, sy, 4.4, "#fff5d2", 1.0, 2.35);
        } else {
          drawDiffractionStar(sx, sy, gs.r, "#f4e9cf", tw * 0.9, 0.68);
        }
      }
    } else if (state.act === "2a") {
      const p = state.plungeProgress;
      const ease = 1 - Math.pow(1 - p, 3);
      const cx = w * 0.5;
      const cy = h * 0.48;

      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const ws of WARP_STARS) {
        let z = ws.z0 - p * 1.65;
        while (z <= 0.08) z += 1.65;
        const zPrev = z + 0.17 + Math.sin(p * Math.PI) * 0.24;
        const x1 = cx + (ws.ax * w * 0.42) / z;
        const y1 = cy + (ws.ay * h * 0.42) / z;
        const x0 = cx + (ws.ax * w * 0.42) / zPrev;
        const y0 = cy + (ws.ay * h * 0.42) / zPrev;
        const alpha =
          Math.min(0.95, (1.65 - z) * 0.68) *
          Math.sin(Math.min(1, p * 1.25) * Math.PI * 0.85);
        const grad = ctx.createLinearGradient(x0, y0, x1, y1);
        grad.addColorStop(0, "rgba(255, 240, 200, 0)");
        grad.addColorStop(1, ws.color);
        ctx.strokeStyle = grad;
        ctx.globalAlpha = Math.max(0, alpha);
        ctx.lineWidth = ws.width * Math.min(2.2, 0.8 / z);
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x1, y1);
        ctx.stroke();
      }
      ctx.restore();

      drawAstrolabeRings(
        cx,
        cy,
        Math.min(w, h) * (0.28 + ease * 0.28),
        t * 0.4 + p * 0.9,
        Math.sin(p * Math.PI) * 0.9 + 0.15
      );
      drawConstellation(
        state.game,
        cx,
        cy,
        Math.min(w, h) * (0.22 + ease * 0.34),
        Math.max(0.15, p * 0.85),
        Math.min(1, 0.38 + p * 0.72),
        false,
        t
      );
    } else if (state.act === "2b") {
      drawCelestialBody(def.body, w * 0.2, h * 0.26, Math.min(w, h) * 0.056, t, 0.95);
      drawConstellation(
        state.game,
        w * 0.5,
        h * 0.39,
        Math.min(w, h) * 0.58,
        state.titleProgress,
        1.0,
        true,
        t
      );
    } else {
      // Act III: Spacious breathable living sky — NEVER cram body & constellation together!
      // The bespoke Constellation rests calmly & centered in the open lower-middle sky pocket
      // with generous margin, while the Celestial Body glows softly far off in the deep sky!
      const isMobile = w <= 960;
      const stageW = isMobile ? w : w - 380;
      if (!isMobile) {
        // Distant soft celestial body in the far lower-left / deep horizon margin (low glare)
        drawCelestialBody(
          def.body,
          w * 0.14,
          h * 0.86,
          Math.min(w, h) * 0.044,
          t,
          0.52
        );
        // Auto-center bespoke Constellation inside the real open sky pocket beneath .game-panel
        // so it ALWAYS has generous margin and never touches or crowds the cards above.
        let pocketCx = w * 0.618;
        let pocketCy = h * 0.815;
        let pocketScale = Math.min(w, h) * 0.245;
        const gp = document.querySelector(".game-panel");
        if (gp) {
          const rect = gp.getBoundingClientRect();
          const availH = h - rect.bottom - 20;
          if (rect.width > 120 && availH >= 135) {
            pocketCx = rect.left + rect.width * 0.5;
            pocketCy = rect.bottom + availH * 0.5 + 4;
            pocketScale = Math.min(rect.width * 0.72, availH * 0.82, Math.min(w, h) * 0.27);
          } else if (availH < 135) {
            pocketScale = 0;
          }
        }
        if (pocketScale > 20) {
          drawConstellation(
            state.game,
            pocketCx,
            pocketCy,
            pocketScale,
            1.0,
            state.theme === "light" ? 0.54 : 0.76,
            true,
            t
          );
        }
      } else {
        drawCelestialBody(def.body, stageW * 0.18, 148, 19, t, 0.55);
      }
    }
  }

  // -------------------------------------------------------------------------
  // 5. 3-Act Observatory Interactive State Machine
  // -------------------------------------------------------------------------
  function updateTextForGame(gameKey) {
    const def = getDef(gameKey);
    const targetHint = document.getElementById("slTargetHint");
    if (targetHint) targetHint.textContent = `今日星位：${def.label} · ${def.zh}`;

    const catEl = document.getElementById("slConstellationCatalog");
    if (catEl) {
      const idx = Math.max(1, GAME_KEYS.indexOf(gameKey) + 1);
      catEl.textContent = `CONSTELLATION ${idx} · ${def.latin} · ${def.zh}`;
    }
    const heroTitle = document.getElementById("slGameHeroTitle");
    if (heroTitle) heroTitle.textContent = def.label;
    const heroSub = document.getElementById("slGameHeroSub");
    if (heroSub) heroSub.textContent = def.subtitle;

    const constellationBadge = document.getElementById("slHeaderConstellation");
    if (constellationBadge) constellationBadge.textContent = def.zh;
  }

  function setActDOM(act) {
    document.body.dataset.skyAct = act;
    if (act1El) act1El.classList.toggle("is-visible", act === "1");
    if (act2aEl) act2aEl.classList.toggle("is-visible", act === "2a");
    if (act2bEl) act2bEl.classList.toggle("is-visible", act === "2b");
    if (act === "3") {
      try {
        if (state.roomId && state.game) {
          window.sessionStorage.setItem(`starlight_seen_${state.roomId}_${state.game}`, "1");
        }
      } catch (_e) {
        // ignore storage restrictions
      }
    }
  }

  let audioCtx = null;
  function playStarChime(kind) {
    const soundBtn = document.getElementById("soundToggle");
    if (soundBtn && soundBtn.getAttribute("aria-pressed") === "false") return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) audioCtx = new AC();
      const now = audioCtx.currentTime;
      const notes = kind === "plunge" ? [392, 523.25, 659.25, 783.99] : [523.25, 659.25, 1046.5];
      notes.forEach((freq, idx) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(freq, now + idx * 0.08);
        gain.gain.setValueAtTime(0.0001, now + idx * 0.08);
        gain.gain.exponentialRampToValueAtTime(0.036, now + idx * 0.08 + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.08 + 0.8);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + idx * 0.08);
        osc.stop(now + idx * 0.08 + 0.85);
      });
    } catch (_e) {
      // optional WebAudio
    }
  }

  function enterAct(act, opts = {}) {
    state.act = act;
    if (typeof opts.plungeProgress === "number") state.plungeProgress = opts.plungeProgress;
    if (typeof opts.titleProgress === "number") state.titleProgress = opts.titleProgress;
    setActDOM(act);
    if (act === "2a" && !opts.silent) playStarChime("plunge");
    if (act === "3" && !opts.silent) playStarChime("enter");
    ensureLoop();
    renderFrame();
  }

  function ensureLoop() {
    if (rafId || state.lite) return;
    lastTs = performance.now();
    rafId = window.requestAnimationFrame(tick);
  }

  function stopLoop() {
    if (rafId) {
      window.cancelAnimationFrame(rafId);
      rafId = 0;
    }
  }

  function tick(now) {
    rafId = 0;
    const dt = Math.min(0.05, (now - lastTs) / 1000);
    lastTs = now;
    if (!state.frozen && !state.lite) {
      state.time += dt;
      if (state.act === "2a") {
        state.plungeProgress = Math.min(1, state.plungeProgress + dt / 1.05);
        if (state.plungeProgress >= 1) {
          enterAct("2b", { titleProgress: 0, silent: true });
        }
      } else if (state.act === "2b") {
        state.titleProgress = Math.min(1, state.titleProgress + dt / 0.9);
      }
    }
    renderFrame();
    if (!state.lite) {
      rafId = window.requestAnimationFrame(tick);
    }
  }

  function init() {
    canvas = document.getElementById("starlightSkyCanvas");
    if (!canvas) return;
    ctx = canvas.getContext("2d");
    act1El = document.getElementById("slActObservatory");
    act2aEl = document.getElementById("slActPlunge");
    act2bEl = document.getElementById("slActTitleCard");

    const skip1 = document.getElementById("slSkipIntroBtn");
    const skip2 = document.getElementById("slSkipPlungeBtn");
    const replayBtn = document.getElementById("replaySkyBtn");

    if (act1El) {
      act1El.addEventListener("click", (ev) => {
        if (skip1 && (ev.target === skip1 || skip1.contains(ev.target))) return;
        state.frozen = false;
        enterAct("2a", { plungeProgress: 0 });
      });
    }
    if (act2aEl) {
      act2aEl.addEventListener("click", (ev) => {
        if (skip2 && (ev.target === skip2 || skip2.contains(ev.target))) return;
        state.frozen = false;
        enterAct("2b", { titleProgress: 0.4, silent: true });
      });
    }
    if (act2bEl) {
      act2bEl.addEventListener("click", () => {
        state.frozen = false;
        enterAct("3");
      });
    }
    if (skip1) {
      skip1.addEventListener("click", (ev) => {
        ev.stopPropagation();
        state.frozen = false;
        enterAct("3", { silent: true });
      });
    }
    if (skip2) {
      skip2.addEventListener("click", (ev) => {
        ev.stopPropagation();
        state.frozen = false;
        enterAct("3", { silent: true });
      });
    }
    if (replayBtn) {
      replayBtn.addEventListener("click", () => {
        state.frozen = false;
        enterAct("1", { silent: true });
      });
    }

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", (ev) => {
      if (state.lite) return;
      state.mouseX = (ev.clientX / Math.max(1, state.width) - 0.5) * 2;
      state.mouseY = (ev.clientY / Math.max(1, state.height) - 0.5) * 2;
    });

    resize();
    ensureLoop();
  }

  let initializedRoomKey = "";
  const api = {
    constellations: GAME_CONSTELLATIONS,
    init,
    syncRoom(roomObj, opts = {}) {
      if (!roomObj || !roomObj.game_type) return;
      const gType = String(roomObj.game_type);
      const rId = String(roomObj.room_id || "");
      const key = `${rId}:${gType}`;
      state.game = gType;
      state.roomId = rId;
      updateTextForGame(gType);

      if (key === initializedRoomKey && !opts.forceIntro) {
        renderFrame();
        return;
      }
      initializedRoomKey = key;

      // Determine whether to show the magical 3-Act Observatory Opening
      const urlSkip = new URLSearchParams(window.location.search).get("skip_intro") === "1";
      let seenBefore = false;
      try {
        seenBefore = window.sessionStorage.getItem(`starlight_seen_${rId}_${gType}`) === "1";
      } catch (_e) {
        seenBefore = false;
      }

      if (opts.forceIntro || (!state.lite && !urlSkip && !seenBefore)) {
        enterAct("1", { silent: true });
      } else {
        enterAct("3", { silent: true });
      }
    },
    setTheme(theme) {
      state.theme = theme === "light" ? "light" : "dark";
      renderFrame();
    },
    setLite(on) {
      state.lite = !!on;
      if (state.lite) {
        stopLoop();
        if (state.act !== "3") enterAct("3", { silent: true });
        else renderFrame();
      } else {
        ensureLoop();
      }
    },
    replayIntro() {
      state.frozen = false;
      enterAct("1", { silent: true });
    },
    // Deterministic QA/preview helper
    setActForQA(act, progress = 1.0, timeSec = 2.4, gameType = null) {
      state.frozen = true;
      if (gameType) {
        state.game = gameType;
        updateTextForGame(gameType);
      }
      state.time = timeSec;
      state.plungeProgress = progress;
      state.titleProgress = progress;
      enterAct(act, { plungeProgress: progress, titleProgress: progress, silent: true });
    },
  };

  window.StarlightSky = api;
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
