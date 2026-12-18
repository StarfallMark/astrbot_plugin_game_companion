(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.20.0 — Card & Party Bundle 2 (4 Classic Party & Bluff Games)
     谁是牛头王 (six_nimmt) · 政变 (coup) · 骷髅玫瑰 (skull) · 星窟探险 (diamant)
     Strict CSP: ZERO raw HTML injection, ZERO dynamic code execution,
     ZERO inline style mutations, ZERO inline handlers, ZERO external assets.
     ======================================================================== */

  const V20_CARD2_GAMES = ["six_nimmt", "coup", "skull", "diamant"];
  const SVG_NS = "http://www.w3.org/2000/svg";

  const GAME_META = {
    six_nimmt: {
      title: "谁是牛头王",
      kicker: "CONSTELLATION LXXIX · SEXTA CAPUT",
      subtitle: "2–8 人同步暗出 · 104 张牛头牌与第六张爆雷",
      desc: "全员盲选同步翻牌按升序落列，踩中第六张全行吞牛头，牌面小于全列尾牌则须自选收走一列，牛头最少者封王！",
      min: 2,
      max: 8,
      def: 4,
      counts: [2, 3, 4, 5, 6, 7, 8],
      rules: [
        "共 104 张编号牌（1–104），每人每轮发 10 张手牌，桌面初始铺开 4 列各 1 张牌。",
        "牛头罚分：55 号牌 = 7 牛头；11 的倍数 = 5 牛头；10 的倍数 = 3 牛头；其余 5 的倍数 = 2 牛头；其余牌 = 1 牛头。",
        "每手全员同时秘密选出 1 张牌，全部锁定后同时亮牌，并严格按牌面数字从小到大依次落列。",
        "每张牌必须接在「尾牌小于自己且最接近自己」的那一列末尾；若该列已有 5 张，你放下的第 6 张将引爆该列——吃下原本 5 张牌的牛头，并用你的牌开启新列！",
        "若亮出的牌小于全部四列的尾牌，你必须主动选择吃掉其中一列并用该牌顶替。结算时总牛头最少者获胜！",
      ],
    },
    coup: {
      title: "政变",
      kicker: "CONSTELLATION LXXX · CONIURATIO AULAE",
      subtitle: "2–6 人宫廷吹牛暗战 · 质疑反制与十币强制政变",
      desc: "公爵、刺客、船长、大使、伯爵夫人虚实难辨！你可以真实出招或大胆吹牛，识破谎言或巧妙反制，最后存活者掌权！",
      min: 2,
      max: 6,
      def: 4,
      counts: [2, 3, 4, 5, 6],
      rules: [
        "宫廷牌堆共 15 张（五大角色各 3 张），每人开局持有 2 张暗置势力卡与 2 枚星币（2 人局先手 1 币）。",
        "基础行动（不可质疑）：收入 +1 币；外援 +2 币（可被公爵阻挡）；政变 -7 币令目标直接失去 1 张势力（持有 ≥10 币时强制发动政变）。",
        "角色行动（均可吹牛，也可被任意存活对手质疑）：公爵【征税】+3 币；刺客【暗杀】-3 币（伯爵夫人可阻挡）；船长【窃取】夺 2 币（船长/大使可阻挡）；大使【交换】摸 2 张后保留原手牌数。",
        "质疑裁决：若被质疑者确实持有该角色，亮牌自证并重抽一张，质疑者立刻失去 1 张势力；若系吹牛，行动/阻挡取消且吹牛者失去 1 张势力！",
        "失去全部 2 张势力即出局，最后唯一幸存的贵族赢得政变胜利。",
      ],
    },
    skull: {
      title: "骷髅玫瑰",
      kicker: "CONSTELLATION LXXXI · ROSA ET CALVARIA",
      subtitle: "2–6 人极简心理叫价 · 三玫一骷与盲翻赌胆",
      desc: "每人手持 3 朵玫瑰与 1 枚骷髅垫片，暗盖叠牌、轮流叫价，最高价者须先翻己叠再挑敌牌，连翻玫瑰得分、踩骷损牌！",
      min: 2,
      max: 6,
      def: 4,
      counts: [2, 3, 4, 5, 6],
      rules: [
        "每人开局拥有 4 张垫片（3 张玫瑰 + 1 张骷髅），率先赢下目标胜星（默认 2 星）或成为最后幸存者即胜。",
        "每轮开局全员同时暗放第 1 张垫片。之后轮到行动者可选择「追加暗放 1 张」或「开启叫价（1 至桌面总垫片数）」，无手牌时必须叫价。",
        "叫价开始后只能继续加价或放弃，直至仅剩最高叫价者（或叫满桌面全部垫片）进入翻牌阶段。",
        "翻牌铁律：最高叫价者必须先从顶到底翻完自己牌堆的全部垫片，再逐张挑选任意对手牌堆顶翻开。",
        "成功翻出目标数玫瑰即获 1 胜星！若翻到对手骷髅则随机永久失去 1 张垫片；若翻到自己的骷髅则自选永久弃置 1 张垫片；垫片归零即出局。",
      ],
    },
    diamant: {
      title: "星窟探险",
      kicker: "CONSTELLATION LXXXII · SPECUS GEMMARUM",
      subtitle: "2–6 人五轮贪心探宝 · 同步抉择独吞圣物与双险归零",
      desc: "深入星光地窟平分宝石还是见好就收？单人独自撤离即可独吞沿途圣物与散落宝石，贪心撞上重复危机则口袋归零！",
      min: 2,
      max: 6,
      def: 4,
      counts: [2, 3, 4, 5, 6],
      rules: [
        "探险共进行 5 轮（可配置），每轮牌堆包含 15 张宝石卡（1–17 颗）、5 种危机卡（初始各 3 张）以及本轮新混入的古代圣物（1–3 轮 5 分，4–5 轮 10 分）。",
        "每步所有仍在洞内的探险者同时秘密选择「继续深入」或「见好就收」。",
        "撤离结算：同回合撤离者平分沿途所有地上散落宝石，连同各自口袋宝石一并安全存入宝箱；若恰好仅 1 人独自撤离，更可独吞路径上全部未领圣物！",
        "深入结算：翻开下一张洞窟牌——宝石卡由洞内众人平分、余数散落在地；圣物留置路径等待独返者；危机卡首次出现仅作警告。",
        "双重危机爆仓：若翻出本轮已出现过的同类危机，洞内所有人瞬间空手而归（口袋宝石清零），并将 1 张该危机永久移出后续牌堆！五轮总分最高者夺冠。",
      ],
    },
  };

  const COUP_ROLE_ORDER = ["duke", "assassin", "captain", "ambassador", "contessa"];

  const COUP_ROLE_INFO = {
    duke: {
      name: "公爵",
      latin: "DUX",
      action: "征税 +3 币",
      block: "阻挡【外援】",
      cls: "is-role-duke",
    },
    assassin: {
      name: "刺客",
      latin: "SICARIUS",
      action: "暗杀 -3 币",
      block: "无反制",
      cls: "is-role-assassin",
    },
    captain: {
      name: "船长",
      latin: "NAUARCHUS",
      action: "窃取 +2 币",
      block: "阻挡【窃取】",
      cls: "is-role-captain",
    },
    ambassador: {
      name: "大使",
      latin: "LEGATUS",
      action: "换牌 摸2还2",
      block: "阻挡【窃取】",
      cls: "is-role-ambassador",
    },
    contessa: {
      name: "伯爵夫人",
      latin: "COMITISSA",
      action: "无主动技能",
      block: "阻挡【暗杀】",
      cls: "is-role-contessa",
    },
  };

  const COUP_ACTION_BUTTONS = [
    { id: "income", label: "收入 +1", sub: "基础 · 必成", role: null, cost: 0, needsTarget: false, tone: "base" },
    { id: "foreign_aid", label: "外援 +2", sub: "基础 · 公爵可挡", role: null, cost: 0, needsTarget: false, tone: "base" },
    { id: "tax", label: "征税 +3", sub: "宣称【公爵】", role: "duke", cost: 0, needsTarget: false, tone: "duke" },
    { id: "assassinate", label: "暗杀 -3", sub: "宣称【刺客】", role: "assassin", cost: 3, needsTarget: true, tone: "assassin" },
    { id: "steal", label: "窃取 +2", sub: "宣称【船长】", role: "captain", cost: 0, needsTarget: true, tone: "captain" },
    { id: "exchange", label: "交换手牌", sub: "宣称【大使】", role: "ambassador", cost: 0, needsTarget: false, tone: "ambassador" },
    { id: "coup", label: "政变 -7", sub: "强制 · 不可挡", role: null, cost: 7, needsTarget: true, tone: "coup" },
  ];

  const DIAMANT_HAZARDS = [
    { id: "collapse", name: "坍塌", desc: "落石封道" },
    { id: "toxic_mist", name: "毒雾", desc: "瘴气弥漫" },
    { id: "star_bug", name: "星虫", desc: "噬光虫潮" },
    { id: "lava", name: "熔岩", desc: "地脉喷涌" },
    { id: "dark_mine", name: "暗雷", desc: "星核引爆" },
  ];

  /* ========================================================================
     Pure CSP-Safe DOM & Vector Emblem Builders
     ======================================================================== */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs).forEach((k) => {
      if (k === "style") return;
      node.setAttribute(k, String(attrs[k]));
    });
    return node;
  }

  function makeIcon(kind, cls = "") {
    const svg = svgEl("svg", {
      viewBox: "0 0 24 24",
      class: `v20c2-svg ${cls}`.trim(),
      "aria-hidden": "true",
      focusable: "false",
    });

    if (kind === "bull") {
      svg.append(
        svgEl("path", { d: "M3 5c1.2 3.2 3.2 4.6 5.2 4.8l1.2-1.1h5.2l1.2 1.1C17.8 9.6 19.8 8.2 21 5c.2 4.2-1.6 7-4.5 7.8l-1.2 5.4c-.3 1.4-1.5 2.3-3.3 2.3s-3-.9-3.3-2.3l-1.2-5.4C4.6 12 2.8 9.2 3 5z", fill: "currentColor" }),
        svgEl("circle", { cx: "10", cy: "13.2", r: "1", fill: "var(--v20c2-icon-cut, #0a1022)" }),
        svgEl("circle", { cx: "14", cy: "13.2", r: "1", fill: "var(--v20c2-icon-cut, #0a1022)" }),
      );
    } else if (kind === "duke") {
      svg.append(
        svgEl("path", { d: "M3 17l1.8-9.2 4.6 4.1L12 5l2.6 6.9 4.6-4.1L21 17H3z", fill: "currentColor" }),
        svgEl("rect", { x: "4", y: "18.5", width: "16", height: "2.2", rx: "1", fill: "currentColor" }),
        svgEl("circle", { cx: "12", cy: "3.5", r: "1.4", fill: "currentColor" }),
      );
    } else if (kind === "assassin") {
      svg.append(
        svgEl("path", { d: "M19.5 4.5l-9.2 9.2-2.2-2.2 9.2-9.2 2.2 2.2z", fill: "currentColor" }),
        svgEl("path", { d: "M7.5 11.8l4.7 4.7-1.6 1.6-1.7-1.7-2.8 2.8-1.5-1.5 2.8-2.8-1.5-1.5 1.6-1.6z", fill: "currentColor" }),
        svgEl("path", { d: "M4.5 4.5l5.4 5.4-1.6 1.6-3.8-4.8v-2.2z", fill: "currentColor", opacity: "0.7" }),
      );
    } else if (kind === "captain") {
      svg.append(
        svgEl("circle", { cx: "12", cy: "5.5", r: "2.2", fill: "none", stroke: "currentColor", "stroke-width": "2" }),
        svgEl("line", { x1: "12", y1: "7.7", x2: "12", y2: "20", stroke: "currentColor", "stroke-width": "2.2", "stroke-linecap": "round" }),
        svgEl("line", { x1: "7.5", y1: "11", x2: "16.5", y2: "11", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round" }),
        svgEl("path", { d: "M5 14.2c0 3.8 3.2 6.3 7 6.3s7-2.5 7-6.3", fill: "none", stroke: "currentColor", "stroke-width": "2.1", "stroke-linecap": "round" }),
      );
    } else if (kind === "ambassador") {
      svg.append(
        svgEl("line", { x1: "12", y1: "4", x2: "12", y2: "19.5", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round" }),
        svgEl("line", { x1: "5", y1: "7.5", x2: "19", y2: "7.5", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round" }),
        svgEl("path", { d: "M4 13.5h5.5L6.75 8.2 4 13.5zM14.5 13.5H20l-2.75-5.3-2.75 5.3z", fill: "currentColor" }),
        svgEl("rect", { x: "8", y: "19", width: "8", height: "2", rx: "1", fill: "currentColor" }),
      );
    } else if (kind === "contessa") {
      svg.append(
        svgEl("path", { d: "M12 2.8l7.5 3.1v5.8c0 4.6-3.1 8.3-7.5 9.8-4.4-1.5-7.5-5.2-7.5-9.8V5.9L12 2.8z", fill: "none", stroke: "currentColor", "stroke-width": "2" }),
        svgEl("circle", { cx: "12", cy: "11.2", r: "3.3", fill: "currentColor" }),
        svgEl("path", { d: "M12 7.5c2.2 0 3.7 1.7 3.7 3.7S14.2 15 12 15s-3.7-1.7-3.7-3.8", fill: "none", stroke: "currentColor", "stroke-width": "1.6" }),
      );
    } else if (kind === "coin") {
      svg.append(
        svgEl("circle", { cx: "12", cy: "12", r: "9", fill: "none", stroke: "currentColor", "stroke-width": "2" }),
        svgEl("polygon", { points: "12,6.4 13.7,10.2 17.8,10.6 14.7,13.3 15.6,17.3 12,15.2 8.4,17.3 9.3,13.3 6.2,10.6 10.3,10.2", fill: "currentColor" }),
      );
    } else if (kind === "rose") {
      svg.append(
        svgEl("circle", { cx: "12", cy: "10.5", r: "6.2", fill: "currentColor", opacity: "0.24" }),
        svgEl("path", { d: "M12 5.2c2.8 0 5 2.1 5 4.8 0 3-2.4 5.3-5 5.3S7 13 7 10c0-2.7 2.2-4.8 5-4.8z", fill: "currentColor" }),
        svgEl("path", { d: "M10.1 9.5c.6-1.4 2.7-1.6 3.5-.3.7 1.2-.2 2.8-1.6 2.8-1.1 0-1.9-.8-1.9-1.8", fill: "none", stroke: "var(--v20c2-icon-cut, #fff)", "stroke-width": "1.5", "stroke-linecap": "round" }),
        svgEl("path", { d: "M12 15.3V21M12 18.2c1.8-1.4 3.4-1.5 4.6-1M12 18.7c-1.7-1.3-3.2-1.4-4.3-.9", fill: "none", stroke: "currentColor", "stroke-width": "1.8", "stroke-linecap": "round" }),
      );
    } else if (kind === "skull") {
      svg.append(
        svgEl("path", { d: "M12 3.2c-4.7 0-8.2 3.4-8.2 7.8 0 2.5 1.3 4.7 3.2 6v2.6c0 .9.7 1.6 1.6 1.6h6.8c.9 0 1.6-.7 1.6-1.6V17c1.9-1.3 3.2-3.5 3.2-6 0-4.4-3.5-7.8-8.2-7.8z", fill: "currentColor" }),
        svgEl("circle", { cx: "9.2", cy: "11.2", r: "1.9", fill: "var(--v20c2-icon-cut, #0a1022)" }),
        svgEl("circle", { cx: "14.8", cy: "11.2", r: "1.9", fill: "var(--v20c2-icon-cut, #0a1022)" }),
        svgEl("polygon", { points: "12,13.6 10.9,15.8 13.1,15.8", fill: "var(--v20c2-icon-cut, #0a1022)" }),
        svgEl("line", { x1: "10", y1: "18.2", x2: "10", y2: "21", stroke: "var(--v20c2-icon-cut, #0a1022)", "stroke-width": "1.4" }),
        svgEl("line", { x1: "12", y1: "18.2", x2: "12", y2: "21", stroke: "var(--v20c2-icon-cut, #0a1022)", "stroke-width": "1.4" }),
        svgEl("line", { x1: "14", y1: "18.2", x2: "14", y2: "21", stroke: "var(--v20c2-icon-cut, #0a1022)", "stroke-width": "1.4" }),
      );
    } else if (kind === "star") {
      svg.append(
        svgEl("polygon", { points: "12,2.5 14.9,8.4 21.4,9.3 16.7,13.9 17.8,20.4 12,17.3 6.2,20.4 7.3,13.9 2.6,9.3 9.1,8.4", fill: "currentColor" }),
      );
    } else if (kind === "gem") {
      svg.append(
        svgEl("polygon", { points: "6.5,4 17.5,4 21.5,9.8 12,20.8 2.5,9.8", fill: "currentColor", opacity: "0.24" }),
        svgEl("polygon", { points: "6.5,4 17.5,4 21.5,9.8 12,20.8 2.5,9.8", fill: "none", stroke: "currentColor", "stroke-width": "1.9", "stroke-linejoin": "round" }),
        svgEl("polyline", { points: "2.5,9.8 21.5,9.8", fill: "none", stroke: "currentColor", "stroke-width": "1.5" }),
        svgEl("polyline", { points: "6.5,4 9.5,9.8 12,20.8 14.5,9.8 17.5,4", fill: "none", stroke: "currentColor", "stroke-width": "1.4" }),
      );
    } else if (kind === "relic") {
      svg.append(
        svgEl("path", { d: "M7 4h10v4.8c0 3-2.2 5.4-5 5.4s-5-2.4-5-5.4V4z", fill: "currentColor" }),
        svgEl("path", { d: "M7 6H4.2c0 2.6 1.3 4.3 3.2 4.7M17 6h2.8c0 2.6-1.3 4.3-3.2 4.7", fill: "none", stroke: "currentColor", "stroke-width": "1.8" }),
        svgEl("line", { x1: "12", y1: "14.2", x2: "12", y2: "18.8", stroke: "currentColor", "stroke-width": "2.2" }),
        svgEl("rect", { x: "7.5", y: "18.5", width: "9", height: "2.3", rx: "1", fill: "currentColor" }),
      );
    } else if (kind === "collapse") {
      svg.append(
        svgEl("polygon", { points: "3,19 8.5,8 14,19", fill: "currentColor" }),
        svgEl("polygon", { points: "11,19 16,10.5 21,19", fill: "currentColor", opacity: "0.75" }),
        svgEl("polygon", { points: "10,3.5 14,5.5 12,8.5 8.5,6.5", fill: "currentColor" }),
      );
    } else if (kind === "toxic_mist") {
      svg.append(
        svgEl("path", { d: "M6.5 18h11.2c2.1 0 3.8-1.6 3.8-3.7 0-1.9-1.4-3.4-3.2-3.6-.5-2.8-2.9-4.9-5.8-4.9-2.5 0-4.7 1.6-5.5 3.9-2.2.3-4 2.1-4 4.4 0 2.2 1.6 3.9 3.5 3.9z", fill: "currentColor", opacity: "0.85" }),
        svgEl("circle", { cx: "9.5", cy: "13", r: "1.3", fill: "var(--v20c2-icon-cut, #0a1022)" }),
        svgEl("circle", { cx: "14.5", cy: "13", r: "1.3", fill: "var(--v20c2-icon-cut, #0a1022)" }),
      );
    } else if (kind === "star_bug") {
      svg.append(
        svgEl("ellipse", { cx: "12", cy: "13", rx: "4.6", ry: "5.5", fill: "currentColor" }),
        svgEl("circle", { cx: "12", cy: "6.5", r: "2.5", fill: "currentColor" }),
        svgEl("path", { d: "M7.6 10.5L3.5 8.5M7.3 13.5H3M7.8 16.5L4 19M16.4 10.5l4.1-2M16.7 13.5H21M16.2 16.5L20 19", fill: "none", stroke: "currentColor", "stroke-width": "1.8", "stroke-linecap": "round" }),
      );
    } else if (kind === "lava") {
      svg.append(
        svgEl("path", { d: "M3.5 20l5-10h7l5 10H3.5z", fill: "currentColor", opacity: "0.78" }),
        svgEl("path", { d: "M9.5 10c-.4-2.5 1.1-4.8 2.5-6.2 1.4 1.4 2.9 3.7 2.5 6.2l-1.5 4.2-1-2.2-1 2.2L9.5 10z", fill: "currentColor" }),
      );
    } else if (kind === "dark_mine") {
      svg.append(
        svgEl("circle", { cx: "12", cy: "12", r: "5.8", fill: "currentColor" }),
        svgEl("path", { d: "M12 2.5v3.2M12 18.3v3.2M2.5 12h3.2M18.3 12h3.2M5.3 5.3l2.3 2.3M16.4 16.4l2.3 2.3M18.7 5.3l-2.3 2.3M7.6 16.4l-2.3 2.3", fill: "none", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round" }),
      );
    } else if (kind === "pickaxe") {
      svg.append(
        svgEl("path", { d: "M5 7.5C8.5 4.5 15.5 4.5 19 7.5l-1.6 2.1c-2.6-2-7.2-2-9.8 0L5 7.5z", fill: "currentColor" }),
        svgEl("line", { x1: "12", y1: "7.5", x2: "12", y2: "20.5", stroke: "currentColor", "stroke-width": "2.4", "stroke-linecap": "round" }),
      );
    } else if (kind === "tent") {
      svg.append(
        svgEl("polygon", { points: "12,4 21,19.5 3,19.5", fill: "currentColor", opacity: "0.88" }),
        svgEl("polygon", { points: "12,11.5 15.2,19.5 8.8,19.5", fill: "var(--v20c2-icon-cut, #0a1022)" }),
      );
    } else {
      svg.append(
        svgEl("circle", { cx: "12", cy: "12", r: "8", fill: "none", stroke: "currentColor", "stroke-width": "2" }),
      );
    }

    return svg;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function shortName(name, maxLen = 9) {
    const s = String(name || "").trim();
    if (!s) return "星客";
    return s.length > maxLen ? `${s.slice(0, maxLen - 1)}…` : s;
  }

  function bullheadTier(bh) {
    const n = Number(bh) || 1;
    if (n >= 7) return 7;
    if (n >= 5) return 5;
    if (n >= 3) return 3;
    if (n >= 2) return 2;
    return 1;
  }

  function predictSixNimmtRow(rows, cardNum) {
    let bestIdx = -1;
    let bestTail = -1;
    (rows || []).forEach((r, idx) => {
      const tail = Number(r.tail);
      if (tail < cardNum && tail > bestTail) {
        bestTail = tail;
        bestIdx = idx;
      }
    });
    return bestIdx;
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let celebratedKey = "";
    let shell = null;
    let pendingScrollTimer = 0;

    const rulesOpen = {
      six_nimmt: false,
      coup: false,
      skull: false,
      diamant: false,
    };

    const lobbyOpts = {
      six_nimmt: { fill_ai: true, target_players: 4, play_to_66: false },
      coup: { fill_ai: true, target_players: 4 },
      skull: { fill_ai: true, target_players: 4, win_points: 2 },
      diamant: { fill_ai: true, target_players: 4, total_expeditions: 5 },
    };

    const renderKeys = {
      six_nimmt: "",
      coup: "",
      skull: "",
      diamant: "",
    };

    // --- 1. Six Nimmt local state ---
    let snSelectedCard = null;
    let snTurnSig = "";

    // --- 2. Coup local state ---
    let coupPendingAct = "";
    let coupTargetId = "";
    let coupExchangeSel = [];
    let coupCheatOpen = false;
    let coupTurnSig = "";

    // --- 3. Skull local state ---
    let skullBidAmount = 1;
    let skullTurnSig = "";

    // --- 4. Diamant local state ---
    let diaHistoryOpen = false;
    let diaLastPathLen = 0;
    let diaLastExp = 0;

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function getStartPayload(gameType) {
      if (!V20_CARD2_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      return { ...opts, options: opts };
    }

    /* ---------- Network Helpers ---------- */

    async function sendV20Action(payload, errPrefix = "操作失败") {
      if (busy) return null;
      const curType = host?.getRoom?.()?.game_type;
      busy = true;
      if (curType) invalidate(curType);
      render();
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action(payload);
        } else {
          const token = host?.getVisitorToken?.();
          if (!token) {
            host?.showToast?.("尚未获取访客身份，请稍候重试");
            return null;
          }
          data = await host.request("POST", "v20/action", {
            visitor_token: token,
            ...payload,
          });
        }
        if (data?.room && data.room !== host?.getRoom?.()) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (!data?.room && typeof host?.postV20Action !== "function" && typeof host?.loadState === "function") {
          await host.loadState();
        }
        return data;
      } catch (err) {
        host?.showToast?.(err?.message || errPrefix);
        return null;
      } finally {
        busy = false;
        const t = host?.getRoom?.()?.game_type;
        if (t) invalidate(t);
        render();
      }
    }

    async function startMatch(gameType) {
      if (busy) return;
      const token = host?.getVisitorToken?.();
      if (!token) {
        host?.showToast?.("尚未获取访客身份，请稍候重试");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "start", {
          visitor_token: token,
          ...getStartPayload(gameType),
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "开启对局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function rematchMatch(gameType) {
      if (busy) return;
      const token = host?.getVisitorToken?.();
      if (!token) return;
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        getSfx().chime?.();
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "再来一局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function claimSeatFromLobby(gameType) {
      if (busy) return;
      const room = host?.getRoom?.();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host?.showToast?.("请先在群聊/私聊中发送右侧绑定令牌以确认身份");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host?.getVisitorToken?.(),
        });
        getSfx().chime?.();
        host?.showToast?.("已成功入座玩家席！");
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host?.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host?.showToast?.(err?.message || "入座失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    function maybeCelebrate(room, g) {
      if (!room || !g || !g.finished) return;
      const key = `${room.room_id || ""}:${room.game_type}:${g.move_count || 0}:${g.winner || ""}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
      const won = Boolean(
        g.viewer_id &&
        (wids.includes(g.viewer_id) || g.winner === g.viewer_id),
      );
      if (won) {
        host?.celebrate?.("victory");
        getSfx().win?.();
      } else {
        getSfx().chime?.();
      }
    }

    /* ---------- Persistent Stage Shell ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v20Owner === "v20_card2" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_card2";
      stage.dataset.v20Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20c2-root v20c2-game-${gameType}`);

      const header = el("header", "v20c2-header");
      const headerCopy = el("div", "v20c2-header-copy");
      headerCopy.append(
        el("span", "v20c2-kicker", meta.kicker),
        el("h2", "v20c2-title", meta.title),
        el("span", "v20c2-subtitle", meta.subtitle),
      );

      const headerRight = el("div", "v20c2-header-right");
      const headerPills = el("div", "v20c2-pills");
      const rulesBtn = el("button", "v20c2-btn v20c2-btn-xs v20c2-rules-toggle", "📜 规则");
      rulesBtn.type = "button";
      rulesBtn.addEventListener("click", () => {
        rulesOpen[gameType] = !rulesOpen[gameType];
        getSfx().click?.();
        invalidate(gameType);
        render();
      });
      headerRight.append(headerPills, rulesBtn);
      header.append(headerCopy, headerRight);

      const rulesBox = el("section", "v20c2-rules-drawer");
      rulesBox.hidden = !rulesOpen[gameType];
      const rulesList = el("ol", "v20c2-rules-list");
      (meta.rules || []).forEach((line) => {
        rulesList.append(el("li", "", line));
      });
      rulesBox.append(el("div", "v20c2-rules-head", `✦ ${meta.title} · 简明规则`), rulesList);

      const lobby = el("section", "v20c2-lobby");
      const playWrap = el("div", "v20c2-play-wrap");

      const finishBanner = el("div", "v20c2-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v20c2-summary-bar");
      const summaryText = el("span", "v20c2-summary-text");
      summaryBar.append(summaryText);

      const body = el("div", "v20c2-body");

      const eventsWrap = el("footer", "v20c2-events");
      eventsWrap.append(el("div", "v20c2-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20c2-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, rulesBox, lobby, playWrap);
      stage.append(root);

      shell = {
        gameType,
        root,
        header,
        headerPills,
        rulesBtn,
        rulesBox,
        lobby,
        playWrap,
        finishBanner,
        summaryText,
        body,
        eventsList,
        refs: {},
      };
      return shell;
    }

    /* ---------- Shared Lobby & Active Chrome ---------- */

    function lobbyVisitorsSig(room) {
      const vs = Array.isArray(room?.visitors) ? room.visitors : [];
      return `${room.is_player ? 1 : 0}:${room.player_confirmed ? 1 : 0}:${room.admin_room ? 1 : 0}:${vs.map((v) => `${v.number}:${v.is_player ? 1 : 0}:${v.display_name || ""}`).join(",")}`;
    }

    function renderLobby(sh, room, gameType) {
      const meta = GAME_META[gameType];
      const opts = lobbyOpts[gameType];
      const visitors = Array.isArray(room.visitors) ? room.visitors : [];
      const seated = visitors.filter((v) => v.is_player);
      const target = clamp(Number(opts.target_players || meta.def), meta.min, meta.max);
      opts.target_players = target;
      const aiCount = opts.fill_ai ? Math.max(0, target - seated.length) : 0;

      sh.rulesBox.hidden = !rulesOpen[gameType];
      sh.rulesBtn.classList.toggle("is-active", Boolean(rulesOpen[gameType]));
      sh.headerPills.replaceChildren(
        el("span", "v20c2-pill is-gold", `${meta.min}–${meta.max} 人派对`),
        el("span", "v20c2-pill", "准备集结"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v20c2-lobby-hero");
      hero.append(
        el("div", "v20c2-sec-title", `✦ ${meta.title} · 星穹集结厅`),
        el("p", "v20c2-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      const seatsBox = el("div", "v20c2-card-box");
      const countText = opts.fill_ai
        ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
        : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
      const seatsHead = el("div", "v20c2-sec-head");
      seatsHead.append(
        el("h3", "v20c2-sec-title", "席位一览"),
        el("span", "v20c2-sec-meta", countText),
      );
      const seatsRow = el("div", "v20c2-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v20c2-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v20c2-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
        );
        seatsRow.append(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v20c2-seat-chip is-ai");
        const botLbl = i === 0
          ? `${host?.botDisplayName?.() || host?.botName?.() || "星澜"} · 伴游 AI`
          : `星穹 AI #${i + 1}`;
        chip.append(el("span", "v20c2-seat-avatar", "AI"), el("span", "", botLbl));
        seatsRow.append(chip);
      }
      if (!seated.length && !aiCount) {
        seatsRow.append(el("span", "v20c2-muted", "等待首位星客入座…"));
      }
      seatsBox.append(seatsHead, seatsRow);
      sh.lobby.append(seatsBox);

      const controls = el("div", "v20c2-lobby-controls");

      const aiGroup = el("div", "v20c2-ctrl-group");
      aiGroup.append(el("span", "v20c2-ctrl-label", "AI 自动补位："));
      const aiBtn = el("button", `v20c2-btn v20c2-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
      aiBtn.type = "button";
      aiBtn.addEventListener("click", () => {
        opts.fill_ai = !opts.fill_ai;
        getSfx().click?.();
        invalidate(gameType);
        render();
      });
      aiGroup.append(aiBtn);

      const countGroup = el("div", "v20c2-ctrl-group");
      countGroup.append(el("span", "v20c2-ctrl-label", "目标人数："));
      const seg = el("div", "v20c2-seg");
      meta.counts.forEach((n) => {
        const btn = el("button", `v20c2-btn v20c2-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
        btn.type = "button";
        btn.addEventListener("click", () => {
          opts.target_players = n;
          getSfx().click?.();
          invalidate(gameType);
          render();
        });
        seg.append(btn);
      });
      countGroup.append(seg);
      controls.append(aiGroup, countGroup);

      // Game-specific optional lobby setting
      if (gameType === "six_nimmt") {
        const modeGroup = el("div", "v20c2-ctrl-group");
        modeGroup.append(el("span", "v20c2-ctrl-label", "赛制："));
        const mSeg = el("div", "v20c2-seg");
        [
          { val: false, label: "单轮 10 手" },
          { val: true, label: "66 牛头经典赛" },
        ].forEach((opt) => {
          const b = el("button", `v20c2-btn v20c2-btn-sm${Boolean(opts.play_to_66) === opt.val ? " is-active" : ""}`, opt.label);
          b.type = "button";
          b.addEventListener("click", () => {
            opts.play_to_66 = opt.val;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          mSeg.append(b);
        });
        modeGroup.append(mSeg);
        controls.append(modeGroup);
      } else if (gameType === "skull") {
        const wpGroup = el("div", "v20c2-ctrl-group");
        wpGroup.append(el("span", "v20c2-ctrl-label", "获胜目标："));
        const wpSeg = el("div", "v20c2-seg");
        [2, 3].forEach((pts) => {
          const b = el("button", `v20c2-btn v20c2-btn-sm${Number(opts.win_points) === pts ? " is-active" : ""}`, `${pts} 胜星`);
          b.type = "button";
          b.addEventListener("click", () => {
            opts.win_points = pts;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          wpSeg.append(b);
        });
        wpGroup.append(wpSeg);
        controls.append(wpGroup);
      } else if (gameType === "diamant") {
        const expGroup = el("div", "v20c2-ctrl-group");
        expGroup.append(el("span", "v20c2-ctrl-label", "探险轮数："));
        const expSeg = el("div", "v20c2-seg");
        [3, 5].forEach((cnt) => {
          const b = el("button", `v20c2-btn v20c2-btn-sm${Number(opts.total_expeditions) === cnt ? " is-active" : ""}`, `${cnt} 轮`);
          b.type = "button";
          b.addEventListener("click", () => {
            opts.total_expeditions = cnt;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          expSeg.append(b);
        });
        expGroup.append(expSeg);
        controls.append(expGroup);
      }

      sh.lobby.append(controls);

      const actions = el("div", "v20c2-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v20c2-btn v20c2-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v20c2-btn v20c2-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(el("span", "v20c2-muted", room.player_confirmed ? "入座后即可点击开启对局" : "请先在聊天窗口确认身份后再入座"));
      } else if (!enough) {
        actions.append(el("span", "v20c2-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions);
    }

    function winnerHeadline(g) {
      const players = Array.isArray(g.players) ? g.players : [];
      const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
      const winners = players.filter((p) => wids.includes(p.id));
      if (winners.length === 1) return `♛ ${winners[0].name} 荣膺本局冠军！`;
      if (winners.length > 1) return `♛ ${winners.map((w) => w.name).join("、")} 并列夺魁！`;
      return "✦ 本局圆满收官！";
    }

    function buildPodiumList(gameType, g) {
      const players = Array.isArray(g.players) ? [...g.players] : [];
      const wids = new Set(Array.isArray(g.winner_ids) ? g.winner_ids : []);
      if (gameType === "six_nimmt") {
        players.sort((a, b) => a.bullheads - b.bullheads || String(a.id).localeCompare(String(b.id)));
      } else if (gameType === "coup") {
        players.sort((a, b) => (wids.has(a.id) ? 0 : 1) - (wids.has(b.id) ? 0 : 1) || b.influence_count - a.influence_count || b.coins - a.coins);
      } else if (gameType === "skull") {
        players.sort((a, b) => (wids.has(a.id) ? 0 : 1) - (wids.has(b.id) ? 0 : 1) || b.points - a.points || (b.alive ? 1 : 0) - (a.alive ? 1 : 0) || b.total_coasters - a.total_coasters);
      } else if (gameType === "diamant") {
        players.sort((a, b) => b.total_score - a.total_score || b.relic_points - a.relic_points || b.chest - a.chest);
      }

      const strip = el("div", "v20c2-podium-strip");
      players.forEach((p, idx) => {
        const isWin = wids.has(p.id);
        const chip = el("div", `v20c2-podium-chip${isWin ? " is-winner" : ""}`);
        let statTxt = "";
        if (gameType === "six_nimmt") statTxt = `${p.bullheads} 牛头`;
        else if (gameType === "coup") statTxt = `${p.alive ? `存活·${p.influence_count}势` : "已出局"} · ${p.coins}币`;
        else if (gameType === "skull") statTxt = `${p.points}/${g.win_points || 2}星 · ${p.total_coasters}片`;
        else if (gameType === "diamant") statTxt = `${p.total_score}分 (箱${p.chest}+圣${p.relic_points})`;
        chip.append(
          el("span", "v20c2-podium-rank", isWin ? "♛" : `#${idx + 1}`),
          el("span", "v20c2-podium-name", shortName(p.name, 8)),
          el("span", "v20c2-podium-stat", statTxt),
        );
        strip.append(chip);
      });
      return strip;
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const players = Array.isArray(g.players) ? g.players : [];
      const curPlayer = players.find((p) => p.id === g.current_turn_player_id);
      const viewerPlayer = players.find((p) => p.id === g.viewer_id);

      sh.rulesBox.hidden = !rulesOpen[gameType];
      sh.rulesBtn.classList.toggle("is-active", Boolean(rulesOpen[gameType]));

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v20c2-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      if (g.finished) {
        sh.headerPills.append(el("span", "v20c2-pill is-gold", "对局已结束"));
      } else if (g.can_act) {
        sh.headerPills.append(el("span", "v20c2-pill is-cinnabar is-pulse", "✦ 轮到你决策"));
      } else if (curPlayer) {
        sh.headerPills.append(el("span", "v20c2-pill is-info", `当前：${shortName(curPlayer.name, 6)}`));
      }
      sh.headerPills.append(
        el("span", "v20c2-pill", viewerPlayer ? `你的席位：${shortName(viewerPlayer.name, 6)}` : "观战席"),
      );

      if (g.finished || room.status === "finished") {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const topRow = el("div", "v20c2-banner-finish-top");
        const copy = el("div", "v20c2-banner-finish-copy");
        copy.append(
          el("div", "v20c2-banner-finish-title", winnerHeadline(g)),
          el("div", "v20c2-banner-finish-sub", g.status_text || "点击右侧按钮快速再来一局。"),
        );
        const rematchBtn = el("button", "v20c2-btn v20c2-btn-primary", "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || !room.is_player;
        rematchBtn.addEventListener("click", () => rematchMatch(gameType));
        topRow.append(copy, rematchBtn);
        sh.finishBanner.append(topRow, buildPodiumList(gameType, g));
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || `${GAME_META[gameType].title}进行中…`;

      sh.eventsList.replaceChildren();
      const evs = Array.isArray(g.events) ? g.events.slice(-14).reverse() : [];
      if (!evs.length) {
        sh.eventsList.append(el("div", "v20c2-muted", "暂无对局纪事。"));
      } else {
        evs.forEach((ev, idx) => {
          const item = el("div", `v20c2-event-item${idx === 0 ? " is-latest" : ""}`);
          item.textContent = ev.text || ev.kind || "";
          sh.eventsList.append(item);
        });
      }
    }

    /* ======================================================================
       GAME 1: SIX NIMMT! (谁是牛头王)
       ====================================================================== */

    function createSixNimmtCardNode(card, extraCls = "", clickable = false) {
      const num = Number(card?.number ?? 0);
      const bh = Number(card?.bullheads ?? 1);
      const tier = bullheadTier(bh);
      const tag = clickable ? "button" : "div";
      const node = el(tag, `sn-card is-tier-${tier}${extraCls ? ` ${extraCls}` : ""}`);
      if (clickable) node.type = "button";

      const topBar = el("div", "sn-card-top");
      topBar.append(
        el("span", "sn-card-mini-num", String(num)),
        el("span", "sn-card-bh-badge", `${bh}`),
      );

      const centerNum = el("div", "sn-card-num", String(num));

      const bulls = el("div", "sn-card-bulls");
      bulls.setAttribute("aria-label", `${bh} 个牛头`);
      for (let i = 0; i < bh; i += 1) {
        bulls.append(makeIcon("bull", "sn-bull-icon"));
      }

      node.append(topBar, centerNum, bulls);
      return node;
    }

    function renderSixNimmt(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.six_nimmt.fill_ai}:${lobbyOpts.six_nimmt.target_players}:${lobbyOpts.six_nimmt.play_to_66}:${rulesOpen.six_nimmt}:${busy}`;
        if (renderKeys.six_nimmt === key) return;
        renderKeys.six_nimmt = key;
        renderLobby(sh, room, "six_nimmt");
        return;
      }

      maybeCelebrate(room, g);

      const turnSig = `${g.round}:${g.turn_in_round}:${g.phase}:${g.move_count}:${g.my_picked_card?.number || 0}`;
      if (snTurnSig !== turnSig) {
        snTurnSig = turnSig;
        const handNums = new Set((g.my_hand || []).map((c) => Number(c.number)));
        if (g.phase !== "pick" || g.my_picked_card || !handNums.has(snSelectedCard)) {
          snSelectedCard = null;
        }
      }

      const rKey = `play:${g.move_count}:${g.round}:${g.turn_in_round}:${g.phase}:${g.picked_count}:${g.viewer_id}:${g.finished ? 1 : 0}:${snSelectedCard}:${rulesOpen.six_nimmt}:${busy}:${g.status_text || ""}`;
      if (renderKeys.six_nimmt === rKey) return;
      renderKeys.six_nimmt = rKey;

      const phaseLabel = {
        pick: `暗选出牌 (${g.picked_count || 0}/${(g.players || []).length})`,
        choose_row: "⚡ 自选收列",
        finished: "结算完毕",
      }[g.phase] || g.phase;

      renderCommonActiveChrome(sh, room, g, "six_nimmt", [
        { text: g.max_rounds > 1 ? `第 ${g.round} 轮 (目标 <${g.target_bullheads})` : `第 ${g.round} 轮`, cls: "is-gold" },
        { text: `第 ${g.turn_in_round || 1}/${g.total_turns_in_round || 10} 手`, cls: "is-info" },
        { text: phaseLabel, cls: g.phase === "choose_row" ? "is-cinnabar" : "" },
      ]);

      sh.body.replaceChildren();

      const players = Array.isArray(g.players) ? g.players : [];
      const rows = Array.isArray(g.rows) ? g.rows : [];
      const isChooser = g.phase === "choose_row" && g.can_act && g.pending_row_choice?.player_id === g.viewer_id;

      // 1. Dramatic Choose-Row Banner when a card is lower than all 4 rows
      if (g.phase === "choose_row" && g.pending_row_choice) {
        const prc = g.pending_row_choice;
        const modal = el("section", `v20c2-card-box is-alert sn-choose-banner${isChooser ? " is-interactive" : ""}`);
        const top = el("div", "sn-choose-top");
        top.append(createSixNimmtCardNode(prc.card, "is-compact"));
        const info = el("div", "sn-choose-copy");
        info.append(
          el("h3", "v20c2-sec-title", isChooser ? `⚡ 你的 [${prc.card.number}] 号牌小于全部四列尾牌！` : `⚡ ${prc.player_name} 的 [${prc.card.number}] 号牌小于四列尾牌`),
          el("p", "sn-choose-desc", isChooser
            ? "请选择下方牛头代价最小的一列吃下，并用你的牌开启该列的新起点："
            : `等待 ${prc.player_name} 选择要收走的牌列…`),
        );
        top.append(info);
        modal.append(top);

        if (isChooser) {
          const minBh = Math.min(...rows.map((r) => Number(r.bullheads || 0)));
          const btnRow = el("div", "v20c2-row-wrap");
          rows.forEach((r) => {
            const cheapest = Number(r.bullheads) === minBh;
            const b = el(
              "button",
              `v20c2-btn v20c2-btn-sm${cheapest ? " v20c2-btn-brass" : " v20c2-btn-danger"}`,
              `收走第 ${r.row_index + 1} 列 (+${r.bullheads} 牛头${cheapest ? " · 最低" : ""})`,
            );
            b.type = "button";
            b.disabled = busy;
            b.addEventListener("click", () => {
              getSfx().place?.();
              sendV20Action({ action: "choose_row", row: r.row_index }, "选择收列失败");
            });
            btnRow.append(b);
          });
          modal.append(btnRow);
        }
        sh.body.append(modal);
      }

      // 2. Four Horizontal Celestial Rows (Slots 1..5 + Glowing Red Danger Slot #6)
      const boardBox = el("section", "v20c2-card-box sn-board-box");
      const boardHead = el("div", "v20c2-sec-head");
      boardHead.append(
        el("h3", "v20c2-sec-title", "✦ 星穹四列牌阵（第 6 格为爆列陷阱）"),
        el("span", "v20c2-sec-meta", isChooser ? "点击任意一整列即可立即收走该列" : "牌面严格升序接在最接近的尾牌后"),
      );
      boardBox.append(boardHead);

      const predictedRow = (g.phase === "pick" && snSelectedCard !== null)
        ? predictSixNimmtRow(rows, snSelectedCard)
        : -1;
      const minRowBh = rows.length ? Math.min(...rows.map((r) => Number(r.bullheads || 0))) : 0;

      const rowsWrap = el("div", "sn-rows-wrap");
      rows.forEach((r) => {
        const isDanger = Boolean(r.danger) || (r.cards || []).length >= 5;
        const isPredicted = predictedRow === r.row_index;
        const rowEl = el(
          "div",
          `sn-row${isDanger ? " is-danger" : ""}${isPredicted ? " is-predicted" : ""}${isChooser ? " is-choosable" : ""}`,
        );

        const rowLabel = el("div", "sn-row-meta");
        rowLabel.append(
          el("span", "sn-row-idx", `列 ${r.row_index + 1}`),
          el("span", `sn-row-bh${Number(r.bullheads) === minRowBh && isChooser ? " is-cheapest" : ""}`, `🐂 ${r.bullheads}`),
        );
        if (isChooser) {
          const eatBtn = el("button", "v20c2-btn v20c2-btn-xs v20c2-btn-danger", "收此列");
          eatBtn.type = "button";
          eatBtn.disabled = busy;
          eatBtn.addEventListener("click", (ev) => {
            ev.stopPropagation();
            getSfx().place?.();
            sendV20Action({ action: "choose_row", row: r.row_index }, "选择收列失败");
          });
          rowLabel.append(eatBtn);
          rowEl.addEventListener("click", () => {
            if (busy) return;
            getSfx().place?.();
            sendV20Action({ action: "choose_row", row: r.row_index }, "选择收列失败");
          });
        }

        const slots = el("div", "sn-row-slots");
        const cards = Array.isArray(r.cards) ? r.cards : [];
        for (let i = 0; i < 5; i += 1) {
          const slot = el("div", `sn-slot${cards[i] ? " is-filled" : " is-empty"}${i === 4 && cards[i] ? " is-fifth" : ""}`);
          if (cards[i]) {
            slot.append(createSixNimmtCardNode(cards[i], "is-board"));
          } else {
            slot.append(el("span", "sn-slot-num", String(i + 1)));
          }
          slots.append(slot);
        }

        // Slot #6: Glowing Red Danger Slot!
        const dangerSlot = el("div", `sn-slot sn-slot-sixth${isDanger ? " is-armed" : ""}`);
        dangerSlot.append(
          makeIcon("bull", "sn-sixth-icon"),
          el("span", "sn-sixth-lbl", isDanger ? "爆列!" : "#6"),
        );
        slots.append(dangerSlot);

        rowEl.append(rowLabel, slots);
        rowsWrap.append(rowEl);
      });
      boardBox.append(rowsWrap);
      sh.body.append(boardBox);

      // 3. Last Reveal & Resolution Summary Strip
      const lastReveal = Array.isArray(g.last_reveal) ? g.last_reveal : [];
      if (lastReveal.length > 0) {
        const revBox = el("section", "v20c2-card-box sn-reveal-box");
        const stepByPid = {};
        (g.last_turn_steps || []).forEach((st) => { stepByPid[st.player_id] = st; });
        const revHead = el("div", "v20c2-sec-head");
        revHead.append(
          el("h3", "v20c2-sec-title", "上一手亮牌升序结算"),
          el("span", "v20c2-sec-meta", "按数字从小到大依次落列"),
        );
        const revStrip = el("div", "sn-reveal-strip");
        lastReveal.forEach((item) => {
          const st = stepByPid[item.player_id];
          const pill = el("div", `sn-reveal-chip${st?.ate_row ? " is-ate" : ""}`);
          pill.append(
            el("span", "sn-reveal-name", shortName(item.player_name, 6)),
            el("span", `sn-reveal-card is-tier-${bullheadTier(item.card?.bullheads)}`, `#${item.card?.number}`),
          );
          if (st) {
            pill.append(
              el("span", "sn-reveal-res", st.ate_row ? `吃列${st.row + 1} (+${st.bullheads_gained}🐂)` : `→ 列${st.row + 1}`),
            );
          }
          revStrip.append(pill);
        });
        revBox.append(revHead, revStrip);
        sh.body.append(revBox);
      }

      // 4. Interactive Hand & Lock-In Bar
      const handBox = el("section", `v20c2-card-box${g.can_act && g.phase === "pick" ? " is-highlight" : ""}`);
      const viewerPlayer = players.find((p) => p.id === g.viewer_id);
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];

      const handHead = el("div", "v20c2-sec-head");
      handHead.append(
        el("h3", "v20c2-sec-title", viewerPlayer ? `你的手牌（剩余 ${myHand.length} 张）` : "观战视野（手牌保密）"),
        el("span", "v20c2-sec-meta", g.phase === "pick" ? `已暗锁 ${g.picked_count || 0}/${players.length} 人` : "等待本手结算"),
      );
      handBox.append(handHead);

      if (g.my_picked_card && g.phase === "pick") {
        const lockedBar = el("div", "sn-locked-banner");
        lockedBar.append(
          createSixNimmtCardNode(g.my_picked_card, "is-compact"),
          el("div", "sn-locked-copy", `你已暗锁 [${g.my_picked_card.number}] 号牌（${g.my_picked_card.bullheads} 牛头），等待其余玩家锁定后同步亮牌…`),
        );
        handBox.append(lockedBar);
      }

      if (viewerPlayer && myHand.length > 0) {
        const canPick = g.can_act && g.phase === "pick" && !g.my_picked_card && !g.finished;
        const handGrid = el("div", "sn-hand-grid");
        myHand.forEach((card) => {
          const isSel = snSelectedCard === card.number;
          const cardBtn = createSixNimmtCardNode(
            card,
            `is-hand${isSel ? " is-selected" : ""}`,
            true,
          );
          cardBtn.disabled = busy || !canPick;
          cardBtn.addEventListener("click", () => {
            if (!canPick || busy) return;
            snSelectedCard = isSel ? null : card.number;
            getSfx().click?.();
            invalidate("six_nimmt");
            render();
          });
          handGrid.append(cardBtn);
        });
        handBox.append(handGrid);

        if (canPick) {
          const actionBar = el("div", "sn-pick-bar");
          let previewMsg = "点击一张手牌预览落列趋势，再确认暗出。";
          let previewTone = "";
          if (snSelectedCard !== null) {
            const pRowIdx = predictSixNimmtRow(rows, snSelectedCard);
            if (pRowIdx < 0) {
              previewMsg = `⚠ [${snSelectedCard}] 号牌目前小于全部四列尾牌，若无人先出更小牌将触发自选收列！`;
              previewTone = "is-warn";
            } else {
              const targetR = rows[pRowIdx];
              const gap = snSelectedCard - Number(targetR.tail);
              if ((targetR.cards || []).length >= 5) {
                previewMsg = `🔥 [${snSelectedCard}] 指向第 ${pRowIdx + 1} 列（已有 5 张，差值 +${gap}），小心踩中第 6 张爆列！`;
                previewTone = "is-danger";
              } else {
                previewMsg = `✦ [${snSelectedCard}] 当前指向第 ${pRowIdx + 1} 列（尾牌 ${targetR.tail}，差值 +${gap}，现 ${targetR.length}/5 张）。`;
                previewTone = "is-safe";
              }
            }
          }
          actionBar.append(el("span", `sn-pick-hint ${previewTone}`.trim(), previewMsg));

          const confirmBtn = el(
            "button",
            "v20c2-btn v20c2-btn-primary",
            snSelectedCard !== null ? `锁定暗出 [${snSelectedCard}]` : "请先选牌",
          );
          confirmBtn.type = "button";
          confirmBtn.disabled = busy || snSelectedCard === null;
          confirmBtn.addEventListener("click", () => {
            if (snSelectedCard === null || busy) return;
            const chosen = snSelectedCard;
            snSelectedCard = null;
            getSfx().place?.();
            sendV20Action({ action: "play_card", card: chosen }, "暗选出牌失败");
          });
          actionBar.append(confirmBtn);
          handBox.append(actionBar);
        }
      } else if (!viewerPlayer) {
        handBox.append(el("span", "v20c2-muted", "遵循零作弊隐私原则，观战席无法窥视任何玩家的未亮手牌。"));
      } else {
        handBox.append(el("span", "v20c2-muted", "本轮手牌已全部打出。"));
      }
      sh.body.append(handBox);

      // 5. Live Bullhead Leaderboard & Simultaneous Pick Status Pills
      const lbBox = el("section", "v20c2-card-box");
      const lbHead = el("div", "v20c2-sec-head");
      lbHead.append(
        el("h3", "v20c2-sec-title", "实时牛头榜 · 越少越优"),
        el("span", "v20c2-sec-meta", g.max_rounds > 1 ? `任一玩家 ≥ ${g.target_bullheads} 牛头即终局` : "单轮 10 手最低牛头夺冠"),
      );
      const minBhAll = players.length ? Math.min(...players.map((p) => Number(p.bullheads || 0))) : 0;
      const sortedPlayers = [...players].sort((a, b) => a.bullheads - b.bullheads);
      const seatGrid = el("div", "v20c2-seats-grid");
      sortedPlayers.forEach((p, idx) => {
        const isMe = p.id === g.viewer_id;
        const isLead = Number(p.bullheads) === minBhAll;
        const isPending = (g.pending_player_ids || []).includes(p.id);
        const card = el("div", `v20c2-seat-card${isMe ? " is-viewer" : ""}${isPending ? " is-pending" : ""}${isLead ? " is-leader" : ""}`);
        const top = el("div", "v20c2-seat-top");
        const nm = el("span", "v20c2-seat-name");
        nm.append(
          el("span", `v20c2-seat-dot is-seat-${idx % 8}`),
          el("span", "", `${shortName(p.name, 8)}${isMe ? " (你)" : ""}`),
        );
        let statusPill;
        if (g.finished) {
          statusPill = el("span", `v20c2-pill${isLead ? " is-gold" : ""}`, isLead ? "♛ 领先" : `#${idx + 1}`);
        } else if (g.phase === "choose_row" && g.pending_row_choice?.player_id === p.id) {
          statusPill = el("span", "v20c2-pill is-cinnabar", "选列中");
        } else if (g.phase === "pick") {
          statusPill = el("span", `v20c2-pill${p.has_picked ? " is-emerald" : " is-info"}`, p.has_picked ? "✓ 已暗锁" : "选牌中…");
        } else {
          statusPill = el("span", "v20c2-pill", "结算中");
        }
        top.append(nm, statusPill);

        const stats = el("div", "v20c2-seat-stats");
        stats.append(
          el("span", `sn-bh-score${isLead ? " is-lead" : ""}`, `🐂 ${p.bullheads} 牛头`),
          el("span", "", `🃏 余${p.hand_count}张`),
          el("span", "", `吞${p.eaten_count}张`),
        );
        if (p.last_played_card) {
          stats.append(el("span", "v20c2-mini-tag", `上牌 #${p.last_played_card.number}`));
        }
        card.append(top, stats);
        seatGrid.append(card);
      });
      lbBox.append(lbHead, seatGrid);
      sh.body.append(lbBox);
    }

    /* ======================================================================
       GAME 2: COUP (政变)
       ====================================================================== */

    function createCoupCardEl(role, revealed, extraCls = "", clickable = false) {
      const info = role ? COUP_ROLE_INFO[role] : null;
      const tag = clickable ? "button" : "div";
      const cls = [
        "coup-card",
        info ? info.cls : "is-hidden-card",
        revealed ? "is-dead" : "is-alive",
        extraCls,
      ].filter(Boolean).join(" ");
      const node = el(tag, cls);
      if (clickable) node.type = "button";

      if (!info) {
        node.append(
          el("div", "coup-card-back-seal", "✦"),
          el("div", "coup-card-back-lbl", "暗置势力"),
        );
        return node;
      }

      const crest = el("div", "coup-card-crest");
      crest.append(makeIcon(role, "coup-role-svg"));

      const meta = el("div", "coup-card-meta");
      meta.append(
        el("span", "coup-card-name", info.name),
        el("span", "coup-card-latin", info.latin),
      );
      if (!extraCls.includes("is-mini")) {
        meta.append(
          el("span", "coup-card-ability", info.action),
          el("span", "coup-card-block", info.block),
        );
      }

      node.append(crest, meta);
      if (revealed) {
        node.append(
          el("span", "coup-dead-slash", ""),
          el("span", "coup-dead-stamp", "已失势"),
        );
      }
      return node;
    }

    function renderCoup(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.coup.fill_ai}:${lobbyOpts.coup.target_players}:${rulesOpen.coup}:${busy}`;
        if (renderKeys.coup === key) return;
        renderKeys.coup = key;
        renderLobby(sh, room, "coup");
        return;
      }

      maybeCelebrate(room, g);

      const players = Array.isArray(g.players) ? g.players : [];
      const viewer = players.find((p) => p.id === g.viewer_id) || null;
      const aliveOpps = players.filter((p) => p.alive && p.id !== g.viewer_id);

      const turnSig = `${g.move_count}:${g.phase}:${g.active_turn_player_id}:${g.pending_action?.action || ""}`;
      if (coupTurnSig !== turnSig) {
        coupTurnSig = turnSig;
        coupPendingAct = "";
        coupExchangeSel = [];
      }
      if (g.phase === "action" && g.can_act && viewer && viewer.coins >= 10) {
        coupPendingAct = "coup";
      }
      if (!aliveOpps.some((p) => p.id === coupTargetId)) {
        coupTargetId = aliveOpps[0]?.id || "";
      }

      const rKey = `play:${g.move_count}:${g.round}:${g.phase}:${g.viewer_id}:${viewer?.coins ?? -1}:${g.finished ? 1 : 0}:${(g.pending_player_ids || []).join(",")}:${coupPendingAct}:${coupTargetId}:${coupExchangeSel.join(",")}:${coupCheatOpen ? 1 : 0}:${rulesOpen.coup}:${busy}:${g.status_text || ""}`;
      if (renderKeys.coup === rKey) return;
      renderKeys.coup = rKey;

      const phaseNames = {
        action: "主行动回合",
        response_challenge: "⚡ 质疑窗口",
        response_block: "🛡 反制窗口",
        response_block_challenge: "⚡ 质疑反制",
        lose_influence: "💀 失去势力",
        exchange_pick: "📜 大使换牌",
        finished: "政变落幕",
      };

      renderCommonActiveChrome(sh, room, g, "coup", [
        { text: `第 ${g.round || 1} 轮`, cls: "is-gold" },
        { text: `宫廷牌堆 ${g.court_deck_count ?? 0}`, cls: "is-info" },
        { text: phaseNames[g.phase] || g.phase, cls: g.phase.startsWith("response") || g.phase === "lose_influence" ? "is-cinnabar" : "is-violet" },
      ]);

      sh.body.replaceChildren();

      // 1. Reaction / Lose-Influence / Exchange-Pick Priority Banners
      const pa = g.pending_action;
      if (pa && (g.phase === "response_challenge" || g.phase === "response_block" || g.phase === "response_block_challenge")) {
        const banner = el("section", `v20c2-card-box coup-reaction-banner${g.can_act ? " is-alert" : " is-highlight"}`);
        const head = el("div", "v20c2-sec-head");
        let titleTxt = "";
        if (g.phase === "response_challenge") {
          titleTxt = `⚡ 声明裁决：${pa.actor_name} 宣称【${pa.claimed_role_zh || ""}】发动【${pa.action_name}】${pa.target_name ? ` → ${pa.target_name}` : ""}`;
        } else if (g.phase === "response_block") {
          titleTxt = `🛡 反制机会：${pa.actor_name} 发动【${pa.action_name}】${pa.target_name ? ` → ${pa.target_name}` : ""}`;
        } else {
          titleTxt = `⚡ 反制质疑：${pa.blocker_name} 宣称【${pa.block_role_zh || ""}】阻挡了【${pa.action_name}】`;
        }
        head.append(
          el("h3", "v20c2-sec-title", titleTxt),
          el("span", "v20c2-sec-meta", `已放行 ${(pa.passed_responders || []).length}/${(pa.eligible_responders || []).length}`),
        );
        banner.append(head);

        // Responder status chips
        const respRow = el("div", "v20c2-row-wrap coup-resp-row");
        (pa.eligible_responders || []).forEach((pid) => {
          const pl = players.find((x) => x.id === pid);
          const passed = (pa.passed_responders || []).includes(pid);
          respRow.append(
            el("span", `v20c2-pill${passed ? " is-emerald" : " is-info"}`, `${shortName(pl?.name || pid, 6)} · ${passed ? "已放行" : "回应中"}`),
          );
        });
        banner.append(respRow);

        if (g.can_act) {
          const actRow = el("div", "v20c2-row-wrap coup-react-actions");
          if (g.phase === "response_challenge" || g.phase === "response_block_challenge") {
            const chalLabel = g.phase === "response_challenge"
              ? `⚡ 质疑 ${shortName(pa.actor_name, 6)} 没有【${pa.claimed_role_zh || ""}】`
              : `⚡ 质疑 ${shortName(pa.blocker_name, 6)} 没有【${pa.block_role_zh || ""}】`;
            const chalBtn = el("button", "v20c2-btn v20c2-btn-danger", chalLabel);
            chalBtn.type = "button";
            chalBtn.disabled = busy;
            chalBtn.addEventListener("click", () => {
              getSfx().place?.();
              sendV20Action({ action: "challenge" }, "提出质疑失败");
            });
            const passBtn = el("button", "v20c2-btn v20c2-btn-brass", "✓ 放行");
            passBtn.type = "button";
            passBtn.disabled = busy;
            passBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendV20Action({ action: "pass" }, "放行失败");
            });
            actRow.append(chalBtn, passBtn);
          } else if (g.phase === "response_block") {
            const allowedRoles = Array.isArray(pa.allowed_block_roles) ? pa.allowed_block_roles : [];
            const myRoles = new Set((g.my_cards || []).map((c) => c.role));
            allowedRoles.forEach((roleId) => {
              const rName = COUP_ROLE_INFO[roleId]?.name || roleId;
              const isHonest = myRoles.has(roleId);
              const blkBtn = el(
                "button",
                "v20c2-btn v20c2-btn-primary",
                `🛡 用【${rName}】阻挡${isHonest ? " (持有)" : " (吹牛)"}`,
              );
              blkBtn.type = "button";
              blkBtn.disabled = busy;
              blkBtn.addEventListener("click", () => {
                getSfx().place?.();
                sendV20Action({ action: "block", role: roleId }, "宣称阻挡失败");
              });
              actRow.append(blkBtn);
            });
            const passBtn = el("button", "v20c2-btn", "✓ 不阻挡 · 放行");
            passBtn.type = "button";
            passBtn.disabled = busy;
            passBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendV20Action({ action: "pass" }, "放行失败");
            });
            actRow.append(passBtn);
          }
          banner.append(actRow);
        }
        sh.body.append(banner);
      }

      if (g.phase === "lose_influence" && g.pending_lose) {
        const pl = g.pending_lose;
        const isMeLose = g.can_act && pl.player_id === g.viewer_id;
        const loseBox = el("section", `v20c2-card-box is-alert coup-picker-box`);
        loseBox.append(
          el("h3", "v20c2-sec-title", isMeLose ? "💀 必须放弃 1 张暗置势力！" : `💀 等待 ${pl.player_name} 放弃 1 张势力`),
          el("div", "v20c2-sec-meta", `原因：${pl.reason || "裁决落败"}`),
        );
        if (isMeLose) {
          const pickRow = el("div", "coup-cards-row");
          (g.my_cards || []).forEach((mc) => {
            const cBtn = createCoupCardEl(mc.role, false, "is-selectable is-danger-pick", true);
            cBtn.disabled = busy;
            cBtn.append(el("span", "coup-pick-tag is-danger", "点击弃置亮出"));
            cBtn.addEventListener("click", () => {
              getSfx().place?.();
              sendV20Action({ action: "lose_influence", card_index: mc.card_index }, "放弃势力失败");
            });
            pickRow.append(cBtn);
          });
          loseBox.append(pickRow);
        }
        sh.body.append(loseBox);
      }

      if (g.phase === "exchange_pick") {
        const eo = g.exchange_options;
        const exBox = el("section", `v20c2-card-box ${eo ? "is-highlight" : ""} coup-picker-box`);
        if (eo && g.can_act) {
          const keepNeed = Number(eo.keep_count || 1);
          exBox.append(
            el("h3", "v20c2-sec-title", `📜 大使换牌：请从 ${eo.pool.length} 张候选卡中勾选保留 ${keepNeed} 张`),
            el("div", "v20c2-sec-meta", `已选择 ${coupExchangeSel.length} / ${keepNeed} 张（其余将洗回宫廷牌堆）`),
          );
          const poolRow = el("div", "coup-cards-row");
          (eo.pool || []).forEach((item) => {
            const isSel = coupExchangeSel.includes(item.index);
            const cBtn = createCoupCardEl(item.role, false, `is-selectable${isSel ? " is-picked" : ""}`, true);
            cBtn.disabled = busy;
            cBtn.append(el("span", `coup-pick-tag${isSel ? " is-keep" : ""}`, isSel ? "✓ 保留" : "点击选择"));
            cBtn.addEventListener("click", () => {
              if (busy) return;
              if (isSel) {
                coupExchangeSel = coupExchangeSel.filter((i) => i !== item.index);
              } else if (coupExchangeSel.length < keepNeed) {
                coupExchangeSel = [...coupExchangeSel, item.index].sort((a, b) => a - b);
              } else if (keepNeed === 1) {
                coupExchangeSel = [item.index];
              } else {
                host?.showToast?.(`最多只能保留 ${keepNeed} 张，请先取消一张`);
                return;
              }
              getSfx().click?.();
              invalidate("coup");
              render();
            });
            poolRow.append(cBtn);
          });
          const confirmBtn = el(
            "button",
            "v20c2-btn v20c2-btn-primary",
            `确认保留选中的 ${keepNeed} 张势力`,
          );
          confirmBtn.type = "button";
          confirmBtn.disabled = busy || coupExchangeSel.length !== keepNeed;
          confirmBtn.addEventListener("click", () => {
            if (coupExchangeSel.length !== keepNeed || busy) return;
            const keepIndices = [...coupExchangeSel];
            coupExchangeSel = [];
            getSfx().chime?.();
            sendV20Action({ action: "exchange_pick", keep_indices: keepIndices }, "大使换牌提交失败");
          });
          exBox.append(poolRow, confirmBtn);
        } else {
          const curP = players.find((p) => p.id === g.current_turn_player_id);
          exBox.append(el("div", "v20c2-muted", `等待 ${curP?.name || "大使"} 秘密检视宫廷牌堆并挑选保留势力…`));
        }
        sh.body.append(exBox);
      }

      // 2. Neo-Baroque Court Seat Ring
      const ringBox = el("section", "v20c2-card-box coup-court-box");
      const ringHead = el("div", "v20c2-sec-head");
      ringHead.append(
        el("h3", "v20c2-sec-title", "✦ 宫廷议席"),
        el("span", "v20c2-sec-meta", `存活 ${players.filter((p) => p.alive).length}/${players.length} 人`),
      );
      const cheatBtn = el("button", `v20c2-btn v20c2-btn-xs${coupCheatOpen ? " is-active" : ""}`, "角色能力速查");
      cheatBtn.type = "button";
      cheatBtn.addEventListener("click", () => {
        coupCheatOpen = !coupCheatOpen;
        getSfx().click?.();
        invalidate("coup");
        render();
      });
      ringHead.append(cheatBtn);
      ringBox.append(ringHead);

      if (coupCheatOpen) {
        const cheatGrid = el("div", "coup-cheat-grid");
        COUP_ROLE_ORDER.forEach((rk) => {
          const ri = COUP_ROLE_INFO[rk];
          const item = el("div", `coup-cheat-item ${ri.cls}`);
          item.append(
            makeIcon(rk, "coup-cheat-svg"),
            el("div", "coup-cheat-text", `${ri.name}：${ri.action} · ${ri.block}`),
          );
          cheatGrid.append(item);
        });
        ringBox.append(cheatGrid);
      }

      const ringGrid = el("div", "coup-seat-ring");
      players.forEach((p, idx) => {
        const isMe = p.id === g.viewer_id;
        const isTargeted = Boolean(coupPendingAct && coupTargetId === p.id && p.alive && !isMe);
        const card = el(
          "div",
          `coup-seat-card${p.is_current ? " is-current" : ""}${isMe ? " is-viewer" : ""}${p.is_pending ? " is-pending" : ""}${!p.alive ? " is-eliminated" : ""}${isTargeted ? " is-targeted" : ""}`,
        );

        const sTop = el("div", "coup-seat-top");
        const nm = el("span", "v20c2-seat-name");
        nm.append(
          el("span", `v20c2-seat-dot is-seat-${idx % 8}`),
          el("span", "", `${shortName(p.name, 7)}${isMe ? " (你)" : ""}`),
        );
        const coinPill = el("span", `coup-coin-pill${p.coins >= 10 ? " is-mandatory" : ""}`);
        coinPill.append(makeIcon("coin", "coup-coin-svg"), el("span", "", String(p.coins)));
        sTop.append(nm, coinPill);

        const cardsWrap = el("div", "coup-seat-cards");
        (p.cards || []).forEach((c) => {
          cardsWrap.append(createCoupCardEl(c.role, Boolean(c.revealed), "is-mini", false));
        });

        const sFoot = el("div", "coup-seat-foot");
        if (!p.alive) {
          sFoot.append(el("span", "v20c2-pill is-cinnabar", "已出局"));
        } else if (p.coins >= 10) {
          sFoot.append(el("span", "v20c2-pill is-cinnabar", "≥10币 必政变"));
        } else if (p.is_current) {
          sFoot.append(el("span", "v20c2-pill is-gold", "行动回合"));
        } else if (p.is_pending) {
          sFoot.append(el("span", "v20c2-pill is-info", "待回应"));
        } else {
          sFoot.append(el("span", "v20c2-muted", `存活 ${p.influence_count} 势力`));
        }
        if (p.last_action) {
          const actLabel = COUP_ACTION_BUTTONS.find((a) => a.id === p.last_action)?.label || p.last_action;
          sFoot.append(el("span", "v20c2-mini-tag", actLabel));
        }

        card.append(sTop, cardsWrap, sFoot);
        if (coupPendingAct && p.alive && !isMe && g.can_act && g.phase === "action") {
          card.classList.add("is-target-clickable");
          card.addEventListener("click", () => {
            coupTargetId = p.id;
            getSfx().click?.();
            invalidate("coup");
            render();
          });
        }
        ringGrid.append(card);
      });
      ringBox.append(ringGrid);
      sh.body.append(ringBox);

      // 3. Your Secret Influence Hand
      const myBox = el("section", "v20c2-card-box is-secret");
      const myHead = el("div", "v20c2-sec-head");
      myHead.append(
        el("h3", "v20c2-sec-title", viewer ? `你的秘密势力（持有 ${viewer.coins} 枚星币）` : "观战视野（暗牌保密）"),
        el("span", "v20c2-sec-meta", viewer ? (viewer.alive ? `存活 ${viewer.influence_count} 张 · 可如实行动亦可大胆吹牛` : "你已出局，可继续观战") : "仅参战玩家可见本人暗牌"),
      );
      myBox.append(myHead);
      if (viewer) {
        const handCards = el("div", "coup-cards-row");
        (viewer.cards || []).forEach((c) => {
          handCards.append(createCoupCardEl(c.role, Boolean(c.revealed), "is-hand-hero", false));
        });
        myBox.append(handCards);
      }
      sh.body.append(myBox);

      // 4. Main Action Bar (when phase === "action")
      const actBox = el("section", `v20c2-card-box${g.can_act && g.phase === "action" ? " is-highlight" : ""}`);
      const actHead = el("div", "v20c2-sec-head");
      const activeP = players.find((p) => p.id === g.active_turn_player_id);
      actHead.append(
        el("h3", "v20c2-sec-title", "宫廷行动指令台"),
        el("span", "v20c2-sec-meta", g.finished ? "对局已结束" : (g.can_act && g.phase === "action" ? "请选择本回合行动" : `当前阶段：${phaseNames[g.phase] || g.phase} (${activeP?.name || "…"})`)),
      );
      actBox.append(actHead);

      if (g.can_act && g.phase === "action" && viewer && viewer.alive) {
        const validSet = new Set(Array.isArray(g.valid_actions) ? g.valid_actions : []);
        const myRoles = new Set((g.my_cards || []).map((c) => c.role));
        const mustCoup = viewer.coins >= 10;

        if (mustCoup) {
          actBox.append(el("div", "coup-mandatory-alert", "⚠ 你已持有 10 枚及以上星币！依据政变铁律，本回合必须对一名对手发动【政变 -7】！"));
        }

        const btnGrid = el("div", "coup-action-grid");
        COUP_ACTION_BUTTONS.forEach((act) => {
          const allowed = validSet.has(act.id);
          const isSel = coupPendingAct === act.id;
          const isHonest = act.role ? myRoles.has(act.role) : false;
          const btn = el(
            "button",
            `coup-act-btn is-tone-${act.tone}${isSel ? " is-selected" : ""}${mustCoup && act.id === "coup" ? " is-mandatory-btn" : ""}`,
          );
          btn.type = "button";
          btn.disabled = busy || !allowed;

          const topLine = el("div", "coup-act-top");
          topLine.append(el("span", "coup-act-label", act.label));
          if (act.role) {
            topLine.append(el("span", `coup-truth-dot${isHonest ? " is-truth" : " is-bluff"}`, isHonest ? "真牌" : "吹牛"));
          }
          btn.append(topLine, el("span", "coup-act-sub", act.sub));

          btn.addEventListener("click", () => {
            if (busy || !allowed) return;
            if (!act.needsTarget) {
              coupPendingAct = "";
              getSfx().place?.();
              sendV20Action({ action: act.id }, `${act.label}失败`);
            } else {
              coupPendingAct = (isSel && !mustCoup) ? "" : act.id;
              if (!aliveOpps.some((p) => p.id === coupTargetId)) {
                coupTargetId = aliveOpps[0]?.id || "";
              }
              getSfx().click?.();
              invalidate("coup");
              render();
            }
          });
          btnGrid.append(btn);
        });
        actBox.append(btnGrid);

        // Target Selector Panel for assassinate / steal / coup
        if (coupPendingAct && validSet.has(coupPendingAct)) {
          const actMeta = COUP_ACTION_BUTTONS.find((a) => a.id === coupPendingAct);
          const targetBox = el("div", "coup-target-bar");
          targetBox.append(el("span", "v20c2-ctrl-label", `指定【${actMeta?.label || coupPendingAct}】目标：`));
          const tRow = el("div", "v20c2-row-wrap");
          aliveOpps.forEach((opp) => {
            const tBtn = el(
              "button",
              `v20c2-btn v20c2-btn-sm${coupTargetId === opp.id ? " is-active" : ""}`,
              `${shortName(opp.name, 7)} (${opp.coins}币·${opp.influence_count}势)`,
            );
            tBtn.type = "button";
            tBtn.disabled = busy;
            tBtn.addEventListener("click", () => {
              coupTargetId = opp.id;
              getSfx().click?.();
              invalidate("coup");
              render();
            });
            tRow.append(tBtn);
          });
          const fireBtn = el(
            "button",
            `v20c2-btn ${coupPendingAct === "coup" || coupPendingAct === "assassinate" ? "v20c2-btn-danger" : "v20c2-btn-primary"}`,
            `确认对 ${shortName(aliveOpps.find((o) => o.id === coupTargetId)?.name || "目标", 6)} 发动【${actMeta?.label}】`,
          );
          fireBtn.type = "button";
          fireBtn.disabled = busy || !coupTargetId;
          fireBtn.addEventListener("click", () => {
            if (!coupTargetId || busy) return;
            const actId = coupPendingAct;
            const tid = coupTargetId;
            coupPendingAct = "";
            getSfx().place?.();
            sendV20Action({ action: actId, target_id: tid }, `${actMeta?.label || "行动"}失败`);
          });
          targetBox.append(tRow, fireBtn);
          actBox.append(targetBox);
        }
      } else if (!g.finished) {
        actBox.append(el("span", "v20c2-muted", g.can_act ? "请先完成上方的紧急裁决操作。" : "等待其他贵族完成回合或回应…"));
      }
      sh.body.append(actBox);
    }

    /* ======================================================================
       GAME 3: SKULL (骷髅玫瑰)
       ====================================================================== */

    function createCoasterToken(disc, revealed, isPrivatePeek, sizeCls = "") {
      const stateCls = revealed
        ? `is-revealed is-disc-${disc}`
        : (isPrivatePeek && disc ? `is-private-peek is-disc-${disc}` : "is-facedown");
      const token = el("div", `skull-coaster ${stateCls} ${sizeCls}`.trim());

      if (revealed || (isPrivatePeek && disc)) {
        token.append(makeIcon(disc === "skull" ? "skull" : "rose", "skull-coaster-svg"));
        if (!revealed && isPrivatePeek) {
          token.append(el("span", "skull-peek-dot", "暗"));
        }
      } else {
        token.append(el("span", "skull-back-mark", "✦"));
      }
      return token;
    }

    function renderSkull(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.skull.fill_ai}:${lobbyOpts.skull.target_players}:${lobbyOpts.skull.win_points}:${rulesOpen.skull}:${busy}`;
        if (renderKeys.skull === key) return;
        renderKeys.skull = key;
        renderLobby(sh, room, "skull");
        return;
      }

      maybeCelebrate(room, g);

      const totalDiscs = Math.max(1, Number(g.total_discs_on_table || 1));
      const minBid = g.phase === "bidding" ? Number(g.highest_bid || 0) + 1 : 1;
      const turnSig = `${g.move_count}:${g.round}:${g.phase}:${g.highest_bid}`;
      if (skullTurnSig !== turnSig) {
        skullTurnSig = turnSig;
        skullBidAmount = clamp(minBid, 1, totalDiscs);
      } else {
        skullBidAmount = clamp(skullBidAmount, Math.min(minBid, totalDiscs), totalDiscs);
      }

      const rKey = `play:${g.move_count}:${g.round}:${g.phase}:${g.highest_bid}:${g.revealed_roses}:${g.viewer_id}:${g.finished ? 1 : 0}:${skullBidAmount}:${rulesOpen.skull}:${busy}:${g.status_text || ""}`;
      if (renderKeys.skull === rKey) return;
      renderKeys.skull = rKey;

      const phaseZh = {
        initial_place: "首张暗放",
        turn_action: "叠牌 / 开叫",
        bidding: "心理加价",
        flipping: "盲翻验玫",
        choose_discard: "自选弃片",
        finished: "赌局落幕",
      }[g.phase] || g.phase;

      renderCommonActiveChrome(sh, room, g, "skull", [
        { text: `第 ${g.round || 1} 轮`, cls: "is-gold" },
        { text: `桌面 ${g.total_discs_on_table || 0} 张垫片`, cls: "is-info" },
        { text: phaseZh, cls: g.phase === "flipping" || g.phase === "choose_discard" ? "is-cinnabar" : "is-violet" },
      ]);

      sh.body.replaceChildren();

      const players = Array.isArray(g.players) ? g.players : [];
      const viewer = players.find((p) => p.id === g.viewer_id) || null;
      const highestBidder = players.find((p) => p.id === g.highest_bidder_id) || null;
      const validSet = new Set(Array.isArray(g.valid_actions) ? g.valid_actions : []);

      // 1. Center Velvet Pot Banner (Current Bid / Flipping Meter / Last Outcome)
      const potBox = el("section", `v20c2-card-box skull-pot-box${g.phase === "flipping" ? " is-highlight" : ""}`);
      const potStats = el("div", "skull-pot-stats");
      potStats.append(
        el("div", "skull-stat-tile", `🃏 桌面垫片：${g.total_discs_on_table || 0} 张`),
        el("div", `skull-stat-tile${g.highest_bid > 0 ? " is-gold" : ""}`, g.highest_bid > 0
          ? `🌹 最高叫价：${g.highest_bid} 朵（${shortName(highestBidder?.name || "", 7)}）`
          : "🌹 尚未开启叫价"),
        el("div", "skull-stat-tile", `★ 夺冠目标：${g.win_points || 2} 胜星`),
      );
      potBox.append(potStats);

      if (g.phase === "flipping") {
        const flipBanner = el("div", "skull-flip-progress");
        const progTxt = `翻牌进度：已翻出 ${g.revealed_roses || 0} / ${g.highest_bid || 0} 朵玫瑰`;
        const ruleNote = g.must_flip_self
          ? "⚠ 规则：必须先从顶到底翻完自己的全部垫片！"
          : "✦ 己叠已清！现在点击任意对手牌堆顶翻开玫瑰！";
        flipBanner.append(
          el("div", "skull-flip-title", progTxt),
          el("div", "skull-flip-note", ruleNote),
        );
        const progEl = el("progress", "v20c2-progress is-rose");
        progEl.max = Math.max(1, Number(g.highest_bid || 1));
        progEl.value = Number(g.revealed_roses || 0);
        flipBanner.append(progEl);
        potBox.append(flipBanner);
      }

      if (g.last_round_outcome && (g.phase === "initial_place" || g.phase === "choose_discard")) {
        const lo = g.last_round_outcome;
        const outBar = el("div", `skull-outcome-strip${lo.success ? " is-win" : " is-skull"}`);
        const flipSeq = Array.isArray(lo.flips) && lo.flips.length
          ? `（翻牌序：${lo.flips.map((f) => `${shortName(f.target_name, 4)}·${f.disc === "skull" ? "💀" : "🌹"}`).join(" → ")}）`
          : "";
        outBar.textContent = lo.success
          ? `上轮回顾（第 ${lo.round} 轮）：${lo.bidder_name} 成功翻出 ${lo.bid} 朵玫瑰，赢得 1 颗胜星！${flipSeq}`
          : `上轮回顾（第 ${lo.round} 轮）：${lo.bidder_name} 叫价 ${lo.bid} 朵却翻中了 ${lo.hit_own_skull ? "自己" : lo.skull_owner_name} 的骷髅！${flipSeq}`;
        potBox.append(outBar);
      }
      sh.body.append(potBox);

      // 2. Velvet Coasters Table (Seats Grid with Stacked Coasters & Click-to-Flip!)
      const tableBox = el("section", "v20c2-card-box skull-table-box");
      const tableHead = el("div", "v20c2-sec-head");
      tableHead.append(
        el("h3", "v20c2-sec-title", "✦ 丝绒垫片赌桌"),
        el("span", "v20c2-sec-meta", g.phase === "flipping" && g.can_act
          ? (g.must_flip_self ? "点击自己高亮牌堆翻开顶片" : "点击任意高亮对手牌堆翻开顶片")
          : "牌堆由下至上堆叠，翻牌从最顶层开始"),
      );
      tableBox.append(tableHead);

      const matsGrid = el("div", "skull-mats-grid");
      const canFlipNow = g.phase === "flipping" && g.can_act && validSet.has("flip");

      players.forEach((p, idx) => {
        const isMe = p.id === g.viewer_id;
        const isBidder = p.id === g.highest_bidder_id;
        const isFlippable = canFlipNow && p.alive && p.unflipped_count > 0 && (g.must_flip_self ? isMe : !isMe);

        const mat = el(
          "div",
          `skull-mat${isMe ? " is-viewer" : ""}${p.is_pending ? " is-pending" : ""}${isBidder ? " is-bidder" : ""}${!p.alive ? " is-eliminated" : ""}${isFlippable ? " is-flippable" : ""}`,
        );

        const mTop = el("div", "skull-mat-top");
        const nm = el("span", "v20c2-seat-name");
        nm.append(
          el("span", `v20c2-seat-dot is-seat-${idx % 8}`),
          el("span", "", `${shortName(p.name, 7)}${isMe ? " (你)" : ""}`),
        );

        const stars = el("div", "skull-stars");
        const goalPts = Number(g.win_points || 2);
        for (let s = 0; s < goalPts; s += 1) {
          stars.append(makeIcon("star", `skull-star-svg${s < p.points ? " is-lit" : ""}`));
        }
        mTop.append(nm, stars);

        // Coaster stack column (bottom -> top displayed cleanly left-to-right or layered)
        const stackRow = el("div", "skull-stack-row");
        const stackArr = Array.isArray(p.stack) ? p.stack : [];
        if (stackArr.length === 0) {
          stackRow.append(el("span", "skull-empty-mat", p.alive ? "待暗放" : "已出局"));
        } else {
          stackArr.forEach((slot, sIdx) => {
            const isTopUnflipped = !slot.revealed && sIdx === stackArr.length - 1 - Number(p.revealed_count || 0);
            stackRow.append(
              createCoasterToken(
                slot.disc,
                Boolean(slot.revealed),
                isMe || g.finished,
                `is-stack-disc${isTopUnflipped ? " is-top-disc" : ""}`,
              ),
            );
          });
        }

        const mStats = el("div", "skull-mat-stats");
        mStats.append(
          el("span", "", `垫片 ${p.total_coasters}/4`),
          el("span", "", `手牌 ${p.hand_count}`),
          el("span", "", `牌堆 ${p.stack_size}`),
        );
        if (p.has_passed_bid && g.phase === "bidding") {
          mStats.append(el("span", "v20c2-pill", "已弃叫"));
        } else if (isBidder && g.highest_bid > 0) {
          mStats.append(el("span", "v20c2-pill is-gold", `叫 ${g.highest_bid}`));
        } else if (g.phase === "initial_place" && p.alive) {
          mStats.append(el("span", `v20c2-pill${p.has_initial_placed ? " is-emerald" : " is-info"}`, p.has_initial_placed ? "✓ 已首放" : "暗放中…"));
        }

        mat.append(mTop, stackRow, mStats);

        if (isFlippable) {
          const flipBtn = el(
            "button",
            "v20c2-btn v20c2-btn-sm v20c2-btn-primary skull-flip-btn",
            isMe ? `翻开己叠顶片 (余 ${p.unflipped_count})` : `翻开 ${shortName(p.name, 5)} 顶片`,
          );
          flipBtn.type = "button";
          flipBtn.disabled = busy;
          flipBtn.addEventListener("click", (ev) => {
            ev.stopPropagation();
            getSfx().place?.();
            sendV20Action({ action: "flip", target_id: p.id }, "翻牌失败");
          });
          mat.append(flipBtn);
          mat.addEventListener("click", () => {
            if (busy) return;
            getSfx().place?.();
            sendV20Action({ action: "flip", target_id: p.id }, "翻牌失败");
          });
        }

        matsGrid.append(mat);
      });
      tableBox.append(matsGrid);
      sh.body.append(tableBox);

      // 3. Choose Discard Panel (when you flipped your OWN Skull!)
      if (g.phase === "choose_discard") {
        const isMyDiscard = g.can_act && validSet.has("discard");
        const discBox = el("section", "v20c2-card-box is-alert");
        discBox.append(
          el("h3", "v20c2-sec-title", isMyDiscard ? "💀 你翻到了自己的骷髅！请自选永久弃置 1 张垫片" : "💀 等待踩到己方骷髅的玩家选择弃片…"),
        );
        if (isMyDiscard) {
          const myCoasters = Array.isArray(g.my_coasters) ? g.my_coasters : [];
          const rosesLeft = myCoasters.filter((d) => d === "rose").length;
          const skullsLeft = myCoasters.filter((d) => d === "skull").length;
          const row = el("div", "v20c2-row-wrap");
          if (rosesLeft > 0) {
            const rBtn = el("button", "v20c2-btn v20c2-btn-danger", `永久弃置 1 朵玫瑰（现有 ${rosesLeft} 朵）`);
            rBtn.type = "button";
            rBtn.disabled = busy;
            rBtn.addEventListener("click", () => {
              getSfx().place?.();
              sendV20Action({ action: "discard", disc: "rose" }, "弃置垫片失败");
            });
            row.append(rBtn);
          }
          if (skullsLeft > 0) {
            const sBtn = el("button", "v20c2-btn v20c2-btn-brass", `永久弃置 1 枚骷髅（现有 ${skullsLeft} 枚）`);
            sBtn.type = "button";
            sBtn.disabled = busy;
            sBtn.addEventListener("click", () => {
              getSfx().place?.();
              sendV20Action({ action: "discard", disc: "skull" }, "弃置垫片失败");
            });
            row.append(sBtn);
          }
          discBox.append(row);
        }
        sh.body.append(discBox);
      }

      // 4. Your Coaster Hand & Place / Bid Action Panel
      const handBox = el("section", `v20c2-card-box${g.can_act && (g.phase === "initial_place" || g.phase === "turn_action" || g.phase === "bidding") ? " is-highlight" : ""}`);
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const myCoasters = Array.isArray(g.my_coasters) ? g.my_coasters : [];
      const roseInHand = myHand.filter((d) => d === "rose").length;
      const skullInHand = myHand.filter((d) => d === "skull").length;
      const totalRoseOwn = myCoasters.filter((d) => d === "rose").length;
      const totalSkullOwn = myCoasters.filter((d) => d === "skull").length;

      const hHead = el("div", "v20c2-sec-head");
      hHead.append(
        el("h3", "v20c2-sec-title", viewer ? `你的垫片手牌（持有 ${totalRoseOwn} 玫 · ${totalSkullOwn} 骷）` : "观战视野（未翻垫片保密）"),
        el("span", "v20c2-sec-meta", viewer ? `手中剩余 ${myHand.length} 张 · 己叠 ${viewer.stack_size} 张` : "观战席"),
      );
      handBox.append(hHead);

      if (viewer && viewer.alive) {
        const canPlace = g.can_act && validSet.has("place") && myHand.length > 0;
        const canBid = g.can_act && validSet.has("bid");
        const canPass = g.can_act && validSet.has("pass");

        // Hand coasters visual + clickable placement
        const handRow = el("div", "skull-hand-row");
        if (myHand.length === 0) {
          handRow.append(el("span", "v20c2-muted", "手中已无垫片（全部叠在你的丝绒垫上）。"));
        } else {
          const sortedHand = [...myHand].sort((a, b) => (a === "rose" ? 0 : 1) - (b === "rose" ? 0 : 1));
          sortedHand.forEach((disc) => {
            const btn = el("button", `skull-hand-btn is-disc-${disc}${canPlace ? " is-playable" : ""}`);
            btn.type = "button";
            btn.disabled = busy || !canPlace;
            btn.append(
              createCoasterToken(disc, true, false, "is-hand-disc"),
              el("span", "skull-hand-lbl", disc === "rose" ? "暗放玫瑰" : "暗放骷髅"),
            );
            btn.addEventListener("click", () => {
              if (!canPlace || busy) return;
              getSfx().place?.();
              sendV20Action({ action: "place", disc }, "暗放垫片失败");
            });
            handRow.append(btn);
          });
        }
        handBox.append(handRow);

        if (canPlace) {
          handBox.append(el("div", "v20c2-sec-meta", g.phase === "initial_place"
            ? `首放阶段：点击上方【玫瑰 (${roseInHand})】或【骷髅 (${skullInHand})】秘密压上第 1 张垫片。`
            : "轮到你了：点击上方垫片追加暗放，或在下方直接开启叫价！"));
        }

        // Bidding / Raising Controls
        if (canBid || canPass) {
          const bidBox = el("div", "skull-bid-bar");
          if (canBid && minBid <= totalDiscs) {
            const stepper = el("div", "skull-bid-stepper");
            const minusBtn = el("button", "v20c2-btn v20c2-btn-sm", "−");
            minusBtn.type = "button";
            minusBtn.disabled = busy || skullBidAmount <= minBid;
            minusBtn.addEventListener("click", () => {
              skullBidAmount = clamp(skullBidAmount - 1, minBid, totalDiscs);
              getSfx().click?.();
              invalidate("skull");
              render();
            });

            const valPill = el("span", "skull-bid-readout", `${skullBidAmount} / ${totalDiscs} 朵玫瑰`);

            const plusBtn = el("button", "v20c2-btn v20c2-btn-sm", "+");
            plusBtn.type = "button";
            plusBtn.disabled = busy || skullBidAmount >= totalDiscs;
            plusBtn.addEventListener("click", () => {
              skullBidAmount = clamp(skullBidAmount + 1, minBid, totalDiscs);
              getSfx().click?.();
              invalidate("skull");
              render();
            });

            stepper.append(minusBtn, valPill, plusBtn);

            const bidBtn = el(
              "button",
              "v20c2-btn v20c2-btn-primary",
              g.phase === "bidding" ? `加价至 ${skullBidAmount} 朵` : `开启叫价 ${skullBidAmount} 朵`,
            );
            bidBtn.type = "button";
            bidBtn.disabled = busy;
            bidBtn.addEventListener("click", () => {
              getSfx().chime?.();
              sendV20Action({ action: "bid", amount: skullBidAmount }, "叫价失败");
            });

            bidBox.append(stepper, bidBtn);

            if (totalDiscs > minBid) {
              const allInBtn = el("button", "v20c2-btn v20c2-btn-sm v20c2-btn-brass", `满桌全翻 (${totalDiscs})`);
              allInBtn.type = "button";
              allInBtn.disabled = busy;
              allInBtn.addEventListener("click", () => {
                getSfx().chime?.();
                sendV20Action({ action: "bid", amount: totalDiscs }, "满桌叫价失败");
              });
              bidBox.append(allInBtn);
            }
          }

          if (canPass) {
            const passBtn = el("button", "v20c2-btn v20c2-btn-danger", "放弃加价");
            passBtn.type = "button";
            passBtn.disabled = busy;
            passBtn.addEventListener("click", () => {
              getSfx().click?.();
              sendV20Action({ action: "pass" }, "放弃加价失败");
            });
            bidBox.append(passBtn);
          }

          handBox.append(bidBox);
        } else if (!canPlace && !g.finished && g.phase !== "flipping" && g.phase !== "choose_discard") {
          handBox.append(el("span", "v20c2-muted", g.phase === "initial_place" ? "你已完成首放，等待其他玩家暗放垫片…" : "等待其他玩家行动…"));
        }
      } else if (viewer && !viewer.alive) {
        handBox.append(el("span", "v20c2-muted", "你的全部垫片已耗尽出局，可继续观战。"));
      }
      sh.body.append(handBox);
    }

    /* ======================================================================
       GAME 4: DIAMANT / INCAN GOLD (星窟探险)
       ====================================================================== */

    function renderDiamant(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.diamant.fill_ai}:${lobbyOpts.diamant.target_players}:${lobbyOpts.diamant.total_expeditions}:${rulesOpen.diamant}:${busy}`;
        if (renderKeys.diamant === key) return;
        renderKeys.diamant = key;
        renderLobby(sh, room, "diamant");
        return;
      }

      maybeCelebrate(room, g);

      const path = Array.isArray(g.path) ? g.path : [];
      const rKey = `play:${g.move_count}:${g.expedition}:${g.step_in_expedition}:${g.decided_count}:${g.in_cave_count}:${g.floor_gems}:${g.my_choice || ""}:${g.viewer_id}:${g.finished ? 1 : 0}:${diaHistoryOpen ? 1 : 0}:${rulesOpen.diamant}:${busy}:${g.status_text || ""}`;
      if (renderKeys.diamant === rKey) return;
      renderKeys.diamant = rKey;

      const seenHazards = Array.isArray(g.seen_hazards) ? g.seen_hazards : [];
      const removedHazards = Array.isArray(g.removed_hazards) ? g.removed_hazards : [];
      const unclaimedRelics = Array.isArray(g.unclaimed_relics) ? g.unclaimed_relics : [];
      const unclaimedRelicPts = unclaimedRelics.reduce((acc, r) => acc + Number(r.relic_points || 0), 0);

      renderCommonActiveChrome(sh, room, g, "diamant", [
        { text: `探险 ${g.expedition || 1}/${g.total_expeditions || 5}`, cls: "is-gold" },
        { text: `洞内 ${g.in_cave_count ?? 0} 人`, cls: "is-info" },
        { text: `地面散落 ${g.floor_gems ?? 0} 💎`, cls: "is-emerald" },
        seenHazards.length > 0
          ? { text: `⚠ 潜伏危机 ${seenHazards.length} 种`, cls: "is-cinnabar" }
          : { text: "✦ 零爆仓风险", cls: "is-emerald" },
      ]);

      sh.body.replaceChildren();

      const players = Array.isArray(g.players) ? g.players : [];
      const viewer = players.find((p) => p.id === g.viewer_id) || null;
      const playerById = {};
      players.forEach((p) => { playerById[p.id] = p; });

      // 1. Subterranean HUD & Live 5-Hazard Warning Radar
      const radarBox = el("section", "v20c2-card-box dia-radar-box");
      const expBar = el("div", "dia-exp-bar");
      const totalExp = Number(g.total_expeditions || 5);
      const beads = el("div", "dia-exp-beads");
      for (let e = 1; e <= totalExp; e += 1) {
        const cls = e < g.expedition ? "is-done" : (e === g.expedition ? "is-current" : "is-future");
        beads.append(el("span", `dia-exp-bead ${cls}`, `第${e}窟`));
      }
      expBar.append(
        beads,
        el("span", "v20c2-sec-meta", `牌堆余 ${g.deck_remaining ?? 0} 张 · 未领圣物 ${unclaimedRelics.length} 件 (${unclaimedRelicPts}分)`),
      );
      radarBox.append(expBar);

      const hazGrid = el("div", "dia-hazard-radar");
      DIAMANT_HAZARDS.forEach((hz) => {
        const isSeen = seenHazards.includes(hz.id);
        const remCount = removedHazards.filter((x) => x === hz.id).length;
        const leftInDeck = Math.max(0, 3 - remCount - (isSeen ? 1 : 0));
        const chip = el("div", `dia-hz-chip${isSeen ? " is-warning" : ""}${leftInDeck === 0 && !isSeen ? " is-clear" : ""}`);
        chip.append(
          makeIcon(hz.id, "dia-hz-svg"),
          el("span", "dia-hz-name", hz.name),
          el("span", "dia-hz-count", isSeen ? `⚠ 危! 余${leftInDeck}` : `库余${leftInDeck}`),
        );
        hazGrid.append(chip);
      });
      radarBox.append(hazGrid);

      // Show previous expedition summary right as a new expedition begins
      if (g.step_in_expedition <= 1 && Array.isArray(g.expedition_history) && g.expedition_history.length > 0) {
        const lastExp = g.expedition_history[g.expedition_history.length - 1];
        const hzName = DIAMANT_HAZARDS.find((x) => x.id === lastExp.bust_hazard)?.name || lastExp.bust_hazard || "";
        const prevBanner = el("div", `dia-prev-banner${lastExp.busted ? " is-busted" : " is-safe"}`);
        prevBanner.textContent = lastExp.busted
          ? `上轮回顾（第 ${lastExp.expedition} 窟）：遭遇双重【${hzName}】爆仓结束（深入 ${lastExp.steps} 步），1 张【${hzName}】已永久移出牌堆。`
          : `上轮回顾（第 ${lastExp.expedition} 窟）：全员平安撤离营地（深入 ${lastExp.steps} 步）！`;
        radarBox.append(prevBanner);
      } else if (g.last_step_summary && g.last_step_summary.expedition === g.expedition) {
        const ls = g.last_step_summary;
        const retNames = (ls.returners || []).map((pid) => shortName(playerById[pid]?.name || pid, 6));
        const contNames = (ls.continuers || []).map((pid) => shortName(playerById[pid]?.name || pid, 6));
        const stepBar = el("div", "dia-step-recap");
        const parts = [];
        if (retNames.length) {
          parts.push(`⛺ 撤离：${retNames.join("、")}（地上各分 +${ls.floor_share ?? 0}💎）`);
        }
        if (Array.isArray(ls.claimed_relics) && ls.claimed_relics.length) {
          parts.push(`🏺 独吞圣物：${ls.claimed_relics.map((r) => `${r.relic_name}(+${r.points})`).join("、")}`);
        }
        if (contNames.length) {
          parts.push(`⛏ 深入：${contNames.join("、")}`);
        }
        stepBar.textContent = `上步亮牌 · ${parts.join(" ｜ ")}`;
        radarBox.append(stepBar);
      }

      sh.body.append(radarBox);

      // 2. Scrollable Horizontal Starlight Cave Trail
      const trailBox = el("section", "v20c2-card-box dia-trail-box");
      const trailHead = el("div", "v20c2-sec-head");
      trailHead.append(
        el("h3", "v20c2-sec-title", `✦ 第 ${g.expedition || 1} 轮星窟探险路径（已深入 ${path.length} 格）`),
        el("span", "v20c2-sec-meta", `沿途地上散落宝石合计 ${g.floor_gems ?? 0} 颗`),
      );
      trailBox.append(trailHead);

      const scroller = el("div", "dia-trail-scroller");
      const track = el("div", "dia-trail-track");
      path.forEach((tile, idx) => {
        if (idx > 0) {
          track.append(el("div", "dia-trail-link", "›"));
        }
        const isLatest = idx === path.length - 1;
        if (tile.kind === "treasure") {
          const card = el("div", `dia-tile is-treasure${isLatest ? " is-latest" : ""}${Number(tile.floor_gems) > 0 ? " has-floor" : ""}`);
          card.append(
            el("div", "dia-tile-step", `#${tile.step || idx + 1} 宝石窟`),
            makeIcon("gem", "dia-tile-svg is-gem"),
            el("div", "dia-tile-val", String(tile.gems ?? 0)),
            el("div", "dia-tile-sub", `每人 +${tile.split_each ?? 0}`),
          );
          if (Number(tile.floor_gems) > 0) {
            card.append(el("div", "dia-floor-sparkle", `✨ 地上 +${tile.floor_gems}`));
          } else {
            card.append(el("div", "dia-floor-empty", "已分净"));
          }
          track.append(card);
        } else if (tile.kind === "relic") {
          const claimedBy = tile.claimed_by ? playerById[tile.claimed_by] : null;
          const card = el("div", `dia-tile is-relic${isLatest ? " is-latest" : ""}${claimedBy ? " is-claimed" : " is-unclaimed"}`);
          card.append(
            el("div", "dia-tile-step", `#${tile.step || idx + 1} 古圣物`),
            makeIcon("relic", "dia-tile-svg is-relic-icon"),
            el("div", "dia-tile-relic-name", tile.relic_name || "古代圣物"),
            el("div", "dia-tile-val is-gold", `+${tile.relic_points ?? 5} 分`),
            el("div", `dia-relic-status${claimedBy ? " is-taken" : ""}`, claimedBy ? `归 ${shortName(claimedBy.name, 5)}` : "独返独吞!"),
          );
          track.append(card);
        } else {
          const hType = tile.hazard_type || "collapse";
          const isBust = Boolean(tile.is_bust);
          const isDupWarn = !isBust && seenHazards.includes(hType);
          const card = el("div", `dia-tile is-hazard${isBust ? " is-bust" : ""}${isDupWarn ? " is-dup-warn" : ""}${isLatest ? " is-latest" : ""}`);
          card.append(
            el("div", "dia-tile-step", `#${tile.step || idx + 1} 危机`),
            makeIcon(hType, "dia-tile-svg is-hazard-icon"),
            el("div", "dia-tile-hz-name", tile.hazard_name || "未知危机"),
            el("div", "dia-hz-badge", isBust ? "💥 双重爆仓!" : "⚠ 首现警告"),
          );
          track.append(card);
        }
      });

      if (path.length === 0) {
        track.append(el("div", "v20c2-muted", "探险队伍正在步入星窟入口…"));
      }
      scroller.append(track);
      trailBox.append(scroller);
      sh.body.append(trailBox);

      // Smoothly auto-scroll cave trail to newest tile when a new card flips
      if (path.length !== diaLastPathLen || g.expedition !== diaLastExp) {
        diaLastPathLen = path.length;
        diaLastExp = g.expedition;
        if (pendingScrollTimer) window.clearTimeout(pendingScrollTimer);
        pendingScrollTimer = window.setTimeout(() => {
          pendingScrollTimer = 0;
          scroller.scrollLeft = scroller.scrollWidth;
        }, 30);
      }

      // 3. Bold Simultaneous Dual-Button Decision Bar
      const decBox = el("section", `v20c2-card-box dia-decision-box${g.can_act ? " is-highlight" : ""}`);
      if (g.finished) {
        decBox.append(el("div", "v20c2-muted", "全部星窟探险已圆满结束！查看顶部荣誉榜或再来一局。"));
      } else if (!viewer) {
        decBox.append(el("div", "v20c2-muted", `观战席：洞内还有 ${g.in_cave_count ?? 0} 名探险者正在秘密抉择（已锁定 ${g.decided_count ?? 0} 人）。`));
      } else if (!viewer.in_cave) {
        const campBanner = el("div", "dia-camp-banner");
        campBanner.append(
          makeIcon("tent", "dia-camp-svg"),
          el("div", "dia-camp-copy", `你已安全回到营地（宝箱 ${viewer.chest} 💎 · 圣物 ${viewer.relic_points} 分），正围观洞内剩余 ${g.in_cave_count ?? 0} 名冒险者的命运…`),
        );
        decBox.append(campBanner);
      } else if (g.my_choice) {
        const lockBanner = el("div", `dia-lock-banner is-choice-${g.my_choice}`);
        lockBanner.append(
          makeIcon(g.my_choice === "continue" ? "pickaxe" : "tent", "dia-camp-svg"),
          el("div", "dia-camp-copy", `你已秘密锁定【${g.my_choice === "continue" ? "继续深入" : "见好就收"}】！等待洞内其余探险者做出抉择（${g.decided_count ?? 0}/${g.in_cave_count ?? 0}）…`),
        );
        decBox.append(lockBanner);
      } else if (g.can_act) {
        const decHead = el("div", "v20c2-sec-head");
        decHead.append(
          el("h3", "v20c2-sec-title", "✦ 同步秘密抉择：继续搏宝还是平安撤离？"),
          el("span", "v20c2-sec-meta", `口袋暂存 ${viewer.pocket} 💎（爆仓将清零）`),
        );
        decBox.append(decHead);

        const dualRow = el("div", "dia-dual-buttons");

        // Button 1: 继续深入
        const contBtn = el("button", "dia-choice-btn is-continue");
        contBtn.type = "button";
        contBtn.disabled = busy;
        const contHead = el("div", "dia-choice-head");
        contHead.append(makeIcon("pickaxe", "dia-choice-svg"), el("span", "dia-choice-title", "继续深入 ⛏"));
        const contSub = seenHazards.length === 0
          ? "当前零重复危机，安全翻开下一张星窟牌！"
          : `警告：已有 ${seenHazards.length} 种危机现身，再遇同类将痛失口袋 ${viewer.pocket} 💎！`;
        contBtn.append(contHead, el("span", "dia-choice-sub", contSub));
        contBtn.addEventListener("click", () => {
          getSfx().place?.();
          sendV20Action({ action: "decide", choice: "continue" }, "提交深入抉择失败");
        });

        // Button 2: 见好就收
        const retBtn = el("button", "dia-choice-btn is-return");
        retBtn.type = "button";
        retBtn.disabled = busy;
        const retHead = el("div", "dia-choice-head");
        retHead.append(makeIcon("tent", "dia-choice-svg"), el("span", "dia-choice-title", "见好就收 ⛺"));
        const soloPreview = unclaimedRelicPts > 0
          ? `稳收口袋 ${viewer.pocket} + 独返可吞地上 ${g.floor_gems ?? 0}💎 与圣物 +${unclaimedRelicPts}分！`
          : `稳收口袋 ${viewer.pocket} 💎 + 平分地上散落 ${g.floor_gems ?? 0} 💎 安全入箱！`;
        retBtn.append(retHead, el("span", "dia-choice-sub", soloPreview));
        retBtn.addEventListener("click", () => {
          getSfx().chime?.();
          sendV20Action({ action: "decide", choice: "return" }, "提交撤离抉择失败");
        });

        dualRow.append(contBtn, retBtn);
        decBox.append(dualRow);
      }
      sh.body.append(decBox);

      // 4. Explorer Status Cards (In Cave vs Safe at Camp, Pocket vs Banked Chest)
      const expBox = el("section", "v20c2-card-box");
      const expHead = el("div", "v20c2-sec-head");
      expHead.append(
        el("h3", "v20c2-sec-title", "探险小队总览"),
        el("span", "v20c2-sec-meta", "总分 = 宝箱宝石 + 古代圣物分"),
      );
      if (Array.isArray(g.expedition_history) && g.expedition_history.length > 0) {
        const histBtn = el("button", `v20c2-btn v20c2-btn-xs${diaHistoryOpen ? " is-active" : ""}`, `往轮记录 (${g.expedition_history.length})`);
        histBtn.type = "button";
        histBtn.addEventListener("click", () => {
          diaHistoryOpen = !diaHistoryOpen;
          getSfx().click?.();
          invalidate("diamant");
          render();
        });
        expHead.append(histBtn);
      }
      expBox.append(expHead);

      if (diaHistoryOpen && Array.isArray(g.expedition_history) && g.expedition_history.length > 0) {
        const histList = el("div", "dia-hist-strip");
        g.expedition_history.forEach((h) => {
          const hzName = DIAMANT_HAZARDS.find((x) => x.id === h.bust_hazard)?.name || h.bust_hazard || "";
          histList.append(
            el("span", `v20c2-pill${h.busted ? " is-cinnabar" : " is-emerald"}`, h.busted
              ? `第${h.expedition}窟 · 💥 ${hzName}爆仓 (${h.steps}步)`
              : `第${h.expedition}窟 · ⛺ 全员安全 (${h.steps}步)`),
          );
        });
        expBox.append(histList);
      }

      const maxScore = players.length ? Math.max(...players.map((p) => Number(p.total_score || 0))) : 0;
      const teamGrid = el("div", "v20c2-seats-grid");
      players.forEach((p, idx) => {
        const isMe = p.id === g.viewer_id;
        const isLead = maxScore > 0 && Number(p.total_score) === maxScore;
        const card = el(
          "div",
          `v20c2-seat-card dia-explorer-card${isMe ? " is-viewer" : ""}${p.in_cave ? " is-in-cave" : " is-at-camp"}${isLead ? " is-leader" : ""}`,
        );

        const top = el("div", "v20c2-seat-top");
        const nm = el("span", "v20c2-seat-name");
        nm.append(
          el("span", `v20c2-seat-dot is-seat-${idx % 8}`),
          el("span", "", `${shortName(p.name, 8)}${isMe ? " (你)" : ""}`),
        );
        const locPill = el(
          "span",
          `v20c2-pill${p.in_cave ? " is-gold" : " is-emerald"}`,
          p.in_cave ? (p.has_decided ? "⛏ 洞内·已锁" : "⛏ 洞内") : "⛺ 营地安全",
        );
        top.append(nm, locPill);

        const stats = el("div", "v20c2-seat-stats");
        stats.append(
          el("span", "dia-score-total", `★ 总分 ${p.total_score}`),
          el("span", `dia-pocket-stat${p.pocket > 0 ? " is-at-risk" : ""}`, `🎒 口袋 ${p.pocket}`),
          el("span", "", `🧰 宝箱 ${p.chest}`),
          el("span", "", `🏺 圣物 ${p.relic_points}`),
        );
        card.append(top, stats);

        if (Array.isArray(p.claimed_relics) && p.claimed_relics.length > 0) {
          const rRow = el("div", "dia-claimed-row");
          p.claimed_relics.forEach((r) => {
            rRow.append(el("span", "v20c2-mini-tag is-gold", `${r.relic_name} +${r.points}`));
          });
          card.append(rRow);
        }
        teamGrid.append(card);
      });
      expBox.append(teamGrid);
      sh.body.append(expBox);
    }

    /* ======================================================================
       Lifecycle & Cleanup API
       ====================================================================== */

    function stopAllEffects() {
      if (pendingScrollTimer) {
        window.clearTimeout(pendingScrollTimer);
        pendingScrollTimer = 0;
      }
    }

    function redrawActiveCanvas() {
      // Pure vector SVG & CSS layout bundle; no canvas surface needs redraw.
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });

      snSelectedCard = null;
      snTurnSig = "";

      coupPendingAct = "";
      coupTargetId = "";
      coupExchangeSel = [];
      coupCheatOpen = false;
      coupTurnSig = "";

      skullBidAmount = 1;
      skullTurnSig = "";

      diaHistoryOpen = false;
      diaLastPathLen = 0;
      diaLastExp = 0;

      shell = null;
    }

    function render(roomArg) {
      const room = roomArg || host?.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_CARD2_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === "v20_card2") {
          stage.replaceChildren();
          delete stage.dataset.v20Owner;
          delete stage.dataset.v20Game;
          shell = null;
        }
        return;
      }

      if (!stage) return;
      stage.hidden = false;
      const sh = ensureShell(stage, t);

      if (t === "six_nimmt") renderSixNimmt(sh, room);
      else if (t === "coup") renderCoup(sh, room);
      else if (t === "skull") renderSkull(sh, room);
      else if (t === "diamant") renderDiamant(sh, room);
    }

    return {
      render,
      redrawActiveCanvas,
      resetLocalState,
      resetTransient: resetLocalState,
      stopAllEffects,
      getStartPayload,
    };
  }

  window.GameCompanionV20_CARD2 = {
    createModule,
    create: createModule,
  };
})();
