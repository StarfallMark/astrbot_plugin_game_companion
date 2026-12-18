(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.20.0 — Card Bundle 1 (Classic Multi-Seat Card Games)
     跑得快 (paodekuai) · 红心大战 (hearts) · 憋七/排七 (sevens)
     Strict CSP: Pure DOM creation, zero HTML strings, zero dynamic eval,
     zero inline styles, zero external asset URLs.
     ======================================================================== */

  const V20_CARD1_GAMES = ["paodekuai", "hearts", "sevens"];
  const OWNER_KEY = "v20_card1";
  const SVG_NS = "http://www.w3.org/2000/svg";

  const GAME_META = {
    paodekuai: {
      title: "跑得快",
      kicker: "CONSTELLATION LIX · CURSUS RAPIDUS",
      subtitle: "48 张经典十六张 · 有大必管 · 报单顶大与炸弹现结",
      desc: "三人十六张快节奏牌局（去大小王、红/梅/方2与黑桃A）。持 ♠3 先手，有大必管、下家报单出单须顶大；炸弹当场每人现结 10 分，0 张出牌触发春天双倍结算！",
      min: 3,
      max: 3,
      def: 3,
      counts: [3],
      rules: [
        "牌组：48 张（3–K 全花色 + ♥A/♣A/♦A + ♠2），三人各发 16 张，无大小王。",
        "先手与有大必管：持 ♠3 者首手出牌且必须包含 ♠3；跟牌时只要手中有能压过桌面的牌（含炸弹）就必须出牌，仅无牌可管时才能点「不出」。",
        "支持牌型：单张、对子、顺子（5 张起，至 A）、连对（2 连对起）、三带二（任意 2 张散牌）、飞机（连续三张带对应双翅）、炸弹（4 张同点，压一切非炸弹）。",
        "尾牌特例：最后一手清光手牌时，允许裸出三张、三带一或少翅飞机收尾。",
        "报单顶大：当顺位下家仅剩 1 张牌（报单）时，你若出单张必须打出手中最大点数。",
        "计分结算：炸弹现结，每位对手立赔 10 分（打出者 +20 分）；率先出完者赢得对手余牌张数分，对手全程 0 出牌触发「春天」双倍罚分！",
      ],
    },
    hearts: {
      title: "红心大战",
      kicker: "CONSTELLATION LX · CORDA RUBRA",
      subtitle: "四人吃墩避分 · 传牌博弈 · 红心破冰与全收 26 分",
      desc: "经典四人 52 张吃墩卡牌！每局开局轮换左/右/对家传 3 张牌（第 4 局不传）。极力避开每张 1 分的红心与 13 分的 ♠Q，或孤注一掷收齐全部 26 分完成「Shoot the Moon」逆天翻盘！",
      min: 4,
      max: 4,
      def: 4,
      counts: [4],
      rules: [
        "传牌轮换：每局按「向左 → 向右 → 向对家 → 不传」循环，各秘密选出 3 张牌同步交换。",
        "首攻与跟花：持有 ♣2 的玩家必先出 ♣2 领出第 1 墩；后续必须跟出首攻花色，仅缺门时可垫任意牌。",
        "第 1 墩保护：第 1 墩禁止垫出红心或 ♠Q（除非手中全是罚分牌）。",
        "红心破冰：在有人垫出红心「破冰」前，领出方不可主动领出红心（除非手中只剩红心）。",
        "计分与全收：每张红心计 1 分，黑桃 Q（♠Q）计 13 分，共 26 分。若单人一局吃满全部 26 分，则触发「全收 26 分（Shoot the Moon）」——该玩家得 0 分，其余三家各罚 +26 分！",
        "胜负判定：任一玩家累计总分达到目标分（默认 50 分）时对局结束，总分最低者夺冠。",
      ],
    },
    sevens: {
      title: "憋七 · 排七",
      kicker: "CONSTELLATION LXI · SEPTEM STELLAE",
      subtitle: "四花色以 7 居中接龙 · 策略卡位与无牌暗扣",
      desc: "3–4 人 52 张经典排七！持 ♠7 首手开盘，四花色由 7 向两侧延伸（A ← 6 与 8 → K）。巧用关键牌卡死对手高点，无牌可接时只能挑选低点手牌暗扣吃罚分，终局罚分最低者胜！",
      min: 3,
      max: 4,
      def: 4,
      counts: [3, 4],
      rules: [
        "开局首手：发完 52 张牌后，持有黑桃 7（♠7）的玩家必须首手打出 ♠7。",
        "接龙规则：轮到你时，可打出任一尚未开启花色的 7，或在已开出花色的上下端点衔接相邻点数（例如已有 ♠7 可接 ♠6 或 ♠8）。",
        "强制暗扣：只要手中有合法可接的牌就必须出牌；若完全无牌可接，则必须选一张手牌背面暗扣，其点数（A=1，2–10=面值，J=11，Q=12，K=13）计入你的罚分。",
        "零泄密与策略：对局中其他玩家的暗扣牌面与罚分严格保密；卡住 6/8 等枢纽牌可逼对手扣掉 J/Q/K 高分牌！",
        "终局结算：全员手牌耗尽时亮出所有暗扣牌结算罚分，总罚分最低者获胜；全程零扣牌清手额外获得「零扣清手」荣耀勋章！",
      ],
    },
  };

  const SUIT_SYMBOL = { S: "♠", H: "♥", C: "♣", D: "♦" };
  const SUIT_NAME = { S: "黑桃", H: "红心", C: "梅花", D: "方块" };
  const SUIT_COLOR_CLS = { S: "is-black", H: "is-red", C: "is-black", D: "is-red" };
  const SEVENS_SUIT_ORDER = ["S", "H", "C", "D"];
  const SEVENS_RANKS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13];
  const SEVENS_RANK_LABELS = {
    1: "A", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7",
    8: "8", 9: "9", 10: "10", 11: "J", 12: "Q", 13: "K",
  };
  const PDK_SPECIAL_TYPES = new Set(["straight", "pair_straight", "airplane", "bomb"]);
  const PASS_DIR_ARROW = {
    left: { sym: "←", short: "向左传", detail: "传给左侧玩家" },
    right: { sym: "→", short: "向右传", detail: "传给右侧玩家" },
    across: { sym: "↑", short: "向对家传", detail: "传给对面玩家" },
    hold: { sym: "✦", short: "不传牌", detail: "本局直接开打" },
  };
  const HEARTS_TARGET_PRESETS = [30, 50, 100];

  /* ---------- Pure CSP-Safe DOM & SVG Helpers ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs).forEach((k) => {
      node.setAttribute(k, String(attrs[k]));
    });
    return node;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function shortName(name, maxLen = 8) {
    const s = String(name || "").trim();
    if (!s) return "星客";
    return s.length > maxLen ? `${s.slice(0, maxLen - 1)}…` : s;
  }

  function signedNum(n) {
    const num = Number(n || 0);
    return num > 0 ? `+${num}` : String(num);
  }

  function buildRubyCrystalSvg(broken) {
    const svg = svgEl("svg", {
      viewBox: "0 0 36 36",
      width: "26",
      height: "26",
      class: `v20c1-ruby-svg${broken ? " is-broken" : ""}`,
      "aria-hidden": "true",
    });
    svg.append(
      svgEl("polygon", {
        points: "18,3 31,13 26,32 10,32 5,13",
        class: "v20c1-ruby-outer",
      }),
      svgEl("polygon", {
        points: "18,7 26,14 23,28 13,28 10,14",
        class: "v20c1-ruby-inner",
      }),
      svgEl("polyline", {
        points: "5,13 18,16 31,13",
        class: "v20c1-ruby-facet",
      }),
      svgEl("line", {
        x1: "18", y1: "3", x2: "18", y2: "16",
        class: "v20c1-ruby-facet",
      }),
    );
    if (broken) {
      svg.append(
        svgEl("polyline", {
          points: "18,6 15,15 21,20 16,30",
          class: "v20c1-ruby-crack",
        }),
      );
    }
    return svg;
  }

  function buildDirectionArrowSvg(dir) {
    const svg = svgEl("svg", {
      viewBox: "0 0 44 44",
      width: "34",
      height: "34",
      class: `v20c1-dir-svg is-dir-${dir || "hold"}`,
      "aria-hidden": "true",
    });
    svg.append(
      svgEl("circle", {
        cx: "22", cy: "22", r: "19",
        class: "v20c1-dir-ring",
      }),
    );
    if (dir === "left") {
      svg.append(
        svgEl("line", { x1: "31", y1: "22", x2: "13", y2: "22", class: "v20c1-dir-stroke" }),
        svgEl("polyline", { points: "20,15 13,22 20,29", class: "v20c1-dir-stroke" }),
      );
    } else if (dir === "right") {
      svg.append(
        svgEl("line", { x1: "13", y1: "22", x2: "31", y2: "22", class: "v20c1-dir-stroke" }),
        svgEl("polyline", { points: "24,15 31,22 24,29", class: "v20c1-dir-stroke" }),
      );
    } else if (dir === "across") {
      svg.append(
        svgEl("line", { x1: "22", y1: "31", x2: "22", y2: "13", class: "v20c1-dir-stroke" }),
        svgEl("polyline", { points: "15,20 22,13 29,20", class: "v20c1-dir-stroke" }),
      );
    } else {
      svg.append(
        svgEl("polygon", {
          points: "22,11 25,19 33,22 25,25 22,33 19,25 11,22 19,19",
          class: "v20c1-dir-star",
        }),
      );
    }
    return svg;
  }

  function buildBombStarburstSvg() {
    const svg = svgEl("svg", {
      viewBox: "0 0 48 48",
      width: "36",
      height: "36",
      class: "v20c1-bomb-svg",
      "aria-hidden": "true",
    });
    svg.append(
      svgEl("polygon", {
        points: "24,2 29,15 43,10 34,22 46,30 32,32 36,45 24,36 12,45 16,32 2,30 14,22 5,10 19,15",
        class: "v20c1-bomb-burst",
      }),
      svgEl("circle", { cx: "24", cy: "24", r: "8", class: "v20c1-bomb-core" }),
    );
    return svg;
  }

  function buildMoonCrestSvg() {
    const svg = svgEl("svg", {
      viewBox: "0 0 36 36",
      width: "26",
      height: "26",
      class: "v20c1-moon-svg",
      "aria-hidden": "true",
    });
    svg.append(
      svgEl("path", {
        d: "M24 6 A13 13 0 1 0 30 25 A10 10 0 1 1 24 6 Z",
        class: "v20c1-moon-path",
      }),
      svgEl("polygon", {
        points: "26,9 27.2,12 30,13 27.2,14 26,17 24.8,14 22,13 24.8,12",
        class: "v20c1-moon-star",
      }),
    );
    return svg;
  }

  function buildPlayingCardNode(card, opts = {}) {
    const tag = opts.interactive ? "button" : "div";
    const suit = card.suit || "S";
    const sym = SUIT_SYMBOL[suit] || suit;
    const rankLbl = card.rank_label || String(card.rank || "");
    const colorCls = card.color === "red" || suit === "H" || suit === "D" ? "is-red" : "is-black";
    const classes = ["v20c1-card", colorCls];
    if (opts.size) classes.push(`is-size-${opts.size}`);
    if (opts.selected) classes.push("is-selected");
    if (opts.legal) classes.push("is-legal");
    if (opts.illegal) classes.push("is-illegal");
    if (opts.coverable) classes.push("is-coverable");
    if (opts.mustInclude) classes.push("is-must-include");
    if (opts.received) classes.push("is-received");
    if (opts.winner) classes.push("is-trick-win");
    if (opts.danger) classes.push("is-danger-card");
    if (opts.inFan) classes.push("is-in-fan");

    const node = el(tag, classes.join(" "));
    if (opts.interactive) {
      node.type = "button";
      if (opts.disabled) node.disabled = true;
      node.setAttribute("aria-label", opts.ariaLabel || `${SUIT_NAME[suit] || ""}${rankLbl}`);
      if (opts.selected) node.setAttribute("aria-pressed", "true");
      else node.setAttribute("aria-pressed", "false");
    }
    node.dataset.cardId = card.id || "";

    const cornerTop = el("span", "v20c1-card-corner is-top");
    cornerTop.append(
      el("span", "v20c1-card-rank", rankLbl),
      el("span", "v20c1-card-suit-sm", sym),
    );

    const pipCenter = el("span", "v20c1-card-center", sym);

    const cornerBot = el("span", "v20c1-card-corner is-bot");
    cornerBot.append(
      el("span", "v20c1-card-rank", rankLbl),
      el("span", "v20c1-card-suit-sm", sym),
    );

    node.append(cornerTop, pipCenter, cornerBot);

    if (opts.tagText) {
      node.append(el("span", `v20c1-card-ribbon${opts.tagCls ? ` ${opts.tagCls}` : ""}`, opts.tagText));
    }
    if (typeof opts.onClick === "function") {
      node.addEventListener("click", opts.onClick);
    }
    return node;
  }

  function buildCardBackStack(count, maxVisible = 7) {
    const wrap = el("div", "v20c1-back-stack");
    const n = clamp(Number(count || 0), 0, maxVisible);
    for (let i = 0; i < n; i += 1) {
      const back = el("span", "v20c1-card-back");
      back.append(el("span", "v20c1-card-back-emblem", "✦"));
      wrap.append(back);
    }
    if (n === 0) {
      wrap.append(el("span", "v20c1-muted", "已清空"));
    }
    return wrap;
  }

  function buildRulesDrawer(gameType) {
    const meta = GAME_META[gameType];
    const details = el("details", "v20c1-rules-drawer");
    const summary = el("summary", "v20c1-rules-summary");
    summary.append(
      el("span", "v20c1-rules-icon", "❖"),
      el("span", "v20c1-rules-title", `${meta.title} · 规则速查`),
      el("span", "v20c1-rules-hint", "展开 / 收起"),
    );
    const list = el("ul", "v20c1-rules-list");
    (meta.rules || []).forEach((line) => {
      list.append(el("li", "v20c1-rules-item", line));
    });
    details.append(summary, list);
    return details;
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let celebratedKey = "";
    let shell = null;
    const activeTimers = new Set();

    const lobbyOpts = {
      paodekuai: { fill_ai: true, target_players: 3 },
      hearts: { fill_ai: true, target_players: 4, target_score: 50 },
      sevens: { fill_ai: true, target_players: 4 },
    };

    const renderKeys = {
      paodekuai: "",
      hearts: "",
      sevens: "",
    };

    // --- 1. Paodekuai transient UI state ---
    let pdkSelected = new Set();
    let pdkTurnSig = "";
    let pdkLastBombCount = 0;
    let pdkLastMoveSeen = -1;
    let pdkBombFlash = null; // { text, key }
    let pdkComboFlash = null; // { label, handType, key }

    // --- 2. Hearts transient UI state ---
    let hrtPassSelected = []; // ordered array up to 3 card IDs
    let hrtPlaySelected = ""; // selected legal card ID for safe confirm
    let hrtStateSig = "";
    let hrtInitialized = false;
    let hrtPrevBroken = false;
    let hrtBrokenFlash = false;
    let hrtLastMoonKey = "";
    let hrtShowLastTrick = false;

    // --- 3. Sevens transient UI state ---
    let sevSelectedCard = "";
    let sevTurnSig = "";

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function scheduleTimer(fn, delayMs) {
      const id = window.setTimeout(() => {
        activeTimers.delete(id);
        fn();
      }, delayMs);
      activeTimers.add(id);
      return id;
    }

    function stopAllEffects() {
      activeTimers.forEach((id) => window.clearTimeout(id));
      activeTimers.clear();
      pdkBombFlash = null;
      pdkComboFlash = null;
      hrtBrokenFlash = false;
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function getStartPayload(gameType) {
      if (!V20_CARD1_GAMES.includes(gameType)) return {};
      const opts = { ...lobbyOpts[gameType] };
      return { ...opts, options: opts };
    }

    function resolveViewerId(g) {
      if (g && typeof g.viewer_id === "string" && g.viewer_id) {
        return g.viewer_id;
      }
      return host?.getVisitorToken?.() || "";
    }

    /* ---------- Network Helpers ---------- */

    async function sendV20Action(payload, errPrefix = "操作失败") {
      if (busy) return null;
      const token = host?.getVisitorToken?.();
      if (!token) {
        host?.showToast?.("尚未获取访客身份，请稍候重试");
        return null;
      }
      busy = true;
      const curType = host?.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
      render();
      try {
        let data = null;
        if (typeof host?.postV20Action === "function") {
          data = await host.postV20Action({ ...payload });
        } else if (typeof host?.request === "function") {
          data = await host.request("POST", "v20/action", {
            visitor_token: token,
            ...payload,
          });
        } else {
          throw new Error("未检测到对局操作接口");
        }
        if (data?.room) {
          host?.setRoom?.(data.room);
          host?.render?.();
        } else if (typeof host?.postV20Action !== "function" && typeof host?.loadState === "function") {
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
          host?.setRoom?.(data.room);
          host?.render?.();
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
          host?.setRoom?.(data.room);
          host?.render?.();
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
        host?.showToast?.("请先在群聊/私聊中发送绑定令牌以确认身份");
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
          host?.setRoom?.(data.room);
          host?.render?.();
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
      const key = `${room.room_id || ""}:${room.game_type}:${g.move_count || 0}`;
      if (celebratedKey === key) return;
      celebratedKey = key;
      const vid = resolveViewerId(g);
      const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
      const won = Boolean(vid && (wids.includes(vid) || g.winner === vid));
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
        stage.dataset.v20Owner === OWNER_KEY &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      stage.replaceChildren();
      stage.dataset.v20Owner = OWNER_KEY;
      stage.dataset.v20Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20c1-root v20c1-game-${gameType}`);

      const header = el("header", "v20c1-header");
      const headerCopy = el("div", "v20c1-header-copy");
      headerCopy.append(
        el("span", "v20c1-kicker", meta.kicker),
        el("h2", "v20c1-title", meta.title),
        el("span", "v20c1-subtitle", meta.subtitle),
      );
      const headerPills = el("div", "v20c1-pills");
      header.append(headerCopy, headerPills);

      const lobby = el("section", "v20c1-lobby");
      const playWrap = el("div", "v20c1-play-wrap");

      const finishBanner = el("div", "v20c1-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v20c1-summary-bar");
      const summaryText = el("span", "v20c1-summary-text");
      summaryBar.append(summaryText);

      const body = el("div", "v20c1-body");
      const rulesSlot = el("div", "v20c1-rules-slot");
      rulesSlot.append(buildRulesDrawer(gameType));

      const eventsWrap = el("footer", "v20c1-events");
      eventsWrap.append(el("div", "v20c1-events-head", "牌局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20c1-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, rulesSlot, eventsWrap);
      root.append(header, lobby, playWrap);
      stage.append(root);

      shell = {
        gameType,
        root,
        header,
        headerPills,
        lobby,
        playWrap,
        finishBanner,
        summaryText,
        body,
        eventsList,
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

      const countPillText = meta.min === meta.max ? `${meta.min} 人牌局` : `${meta.min}–${meta.max} 人牌局`;
      sh.headerPills.replaceChildren(
        el("span", "v20c1-pill is-gold", countPillText),
        el("span", "v20c1-pill", "准备集结"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v20c1-lobby-hero");
      hero.append(
        el("div", "v20c1-sec-title", `✦ ${meta.title} · 星穹牌桌集结厅`),
        el("p", "v20c1-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      const seatsBox = el("div", "v20c1-card-box");
      const countText = opts.fill_ai
        ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
        : `${seated.length} 位真人入座（需 ${meta.min} 人起开局）`;
      const seatsHead = el("div", "v20c1-sec-head");
      seatsHead.append(
        el("h3", "v20c1-sec-title", "席位一览"),
        el("span", "v20c1-sec-meta", countText),
      );
      const seatsRow = el("div", "v20c1-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v20c1-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v20c1-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
        );
        seatsRow.append(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v20c1-seat-chip is-ai");
        const botLbl = i === 0
          ? `${host?.botDisplayName?.() || host?.botName?.() || "星澜"} · 伴游 AI`
          : `星穹 AI #${i + 1}`;
        chip.append(el("span", "v20c1-seat-avatar", "AI"), el("span", "", botLbl));
        seatsRow.append(chip);
      }
      if (!seated.length && !aiCount) {
        seatsRow.append(el("span", "v20c1-muted", "等待首位牌友入座…"));
      }
      seatsBox.append(seatsHead, seatsRow);
      sh.lobby.append(seatsBox);

      const controls = el("div", "v20c1-lobby-controls");

      const aiGroup = el("div", "v20c1-ctrl-group");
      aiGroup.append(el("span", "v20c1-ctrl-label", "AI 自动补位："));
      const aiBtn = el("button", `v20c1-btn v20c1-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
      aiBtn.type = "button";
      aiBtn.addEventListener("click", () => {
        opts.fill_ai = !opts.fill_ai;
        getSfx().click?.();
        invalidate(gameType);
        render();
      });
      aiGroup.append(aiBtn);
      controls.append(aiGroup);

      if (meta.counts.length > 1) {
        const countGroup = el("div", "v20c1-ctrl-group");
        countGroup.append(el("span", "v20c1-ctrl-label", "对局人数："));
        const seg = el("div", "v20c1-seg");
        meta.counts.forEach((n) => {
          const btn = el("button", `v20c1-btn v20c1-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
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
        controls.append(countGroup);
      }

      if (gameType === "hearts") {
        const scoreGroup = el("div", "v20c1-ctrl-group");
        scoreGroup.append(el("span", "v20c1-ctrl-label", "结束目标分："));
        const seg = el("div", "v20c1-seg");
        HEARTS_TARGET_PRESETS.forEach((pts) => {
          const btn = el("button", `v20c1-btn v20c1-btn-sm${opts.target_score === pts ? " is-active" : ""}`, `${pts}分`);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.target_score = pts;
            getSfx().click?.();
            invalidate(gameType);
            render();
          });
          seg.append(btn);
        });
        scoreGroup.append(seg);
        controls.append(scoreGroup);
      }

      sh.lobby.append(controls);

      const actions = el("div", "v20c1-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v20c1-btn v20c1-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v20c1-btn v20c1-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(
          el("span", "v20c1-muted", room.player_confirmed ? "入座后即可点击开启对局" : "请先在聊天窗口确认身份后再入座"),
        );
      } else if (!enough) {
        actions.append(el("span", "v20c1-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions, buildRulesDrawer(gameType));
    }

    function winnerHeadline(g) {
      const players = Array.isArray(g.players) ? g.players : [];
      const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
      const winners = players.filter((p) => wids.includes(p.id));
      if (winners.length === 1) return `♛ ${winners[0].name} 荣膺本局冠军！`;
      if (winners.length > 1) return `♛ ${winners.map((w) => w.name).join("、")} 并列夺魁！`;
      return "✦ 本局圆满收官！";
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const players = Array.isArray(g.players) ? g.players : [];
      const vid = resolveViewerId(g);
      const curPlayer = players.find((p) => p.id === g.current_turn_player_id);
      const viewerPlayer = players.find((p) => p.id === vid);

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v20c1-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      if (g.finished) {
        sh.headerPills.append(el("span", "v20c1-pill is-gold", "对局已结束"));
      } else if (g.can_act) {
        sh.headerPills.append(el("span", "v20c1-pill is-cinnabar", "✦ 轮到你行动"));
      } else if (curPlayer) {
        sh.headerPills.append(el("span", "v20c1-pill is-info", `当前：${shortName(curPlayer.name, 6)}`));
      } else if (g.phase === "passing") {
        sh.headerPills.append(el("span", "v20c1-pill is-violet", "等待传牌完成"));
      }
      sh.headerPills.append(
        el("span", "v20c1-pill", viewerPlayer ? `你的席位：${shortName(viewerPlayer.name, 6)}` : "观战席"),
      );

      if (g.finished || room.status === "finished") {
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v20c1-banner-finish-copy");
        copy.append(
          el("div", "v20c1-banner-finish-title", winnerHeadline(g)),
          el("div", "v20c1-banner-finish-sub", g.status_text || "点击右侧按钮开启新一局较量。"),
        );
        const rematchBtn = el("button", "v20c1-btn v20c1-btn-primary", "再来一局");
        rematchBtn.type = "button";
        rematchBtn.disabled = busy || !room.is_player;
        rematchBtn.addEventListener("click", () => rematchMatch(gameType));
        sh.finishBanner.append(copy, rematchBtn);
      } else {
        sh.finishBanner.hidden = true;
      }

      sh.summaryText.textContent = g.status_text || "星穹牌局进行中…";

      sh.eventsList.replaceChildren();
      const evs = Array.isArray(g.events) ? g.events.slice(-10).reverse() : [];
      if (!evs.length) {
        sh.eventsList.append(el("span", "v20c1-muted", "牌局刚刚启幕，暂无动态…"));
      } else {
        evs.forEach((ev) => {
          const txt = typeof ev === "string" ? ev : (ev?.text || "");
          if (txt) {
            const row = el("div", `v20c1-event-row${ev?.bomb_bonus > 0 ? " is-bomb" : ""}`, txt);
            sh.eventsList.append(row);
          }
        });
      }
    }

    /* ======================================================================
       GAME 1: PAODEKUAI (跑得快)
       ====================================================================== */

    function renderPaodekuai(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.paodekuai.fill_ai}:${busy}`;
        if (renderKeys.paodekuai === key) return;
        renderKeys.paodekuai = key;
        renderLobby(sh, room, "paodekuai");
        return;
      }

      maybeCelebrate(room, g);

      const players = Array.isArray(g.players) ? g.players : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const myHandIds = new Set(myHand.map((c) => c.id));
      const vid = resolveViewerId(g);

      // Keep selection pruned to existing hand cards; clear when turn/move advances
      const turnSig = `${g.move_count}:${g.current_turn_player_id || ""}:${g.finished ? 1 : 0}`;
      if (pdkTurnSig !== turnSig) {
        pdkTurnSig = turnSig;
        pdkSelected = new Set();
      } else {
        pdkSelected = new Set([...pdkSelected].filter((cid) => myHandIds.has(cid)));
      }

      // Detect newly played bomb or special combo for dramatic flash FX
      const curBombCount = Number(g.bomb_count || 0);
      const curMove = Number(g.move_count || 0);
      if (pdkLastMoveSeen < 0 || curMove < pdkLastMoveSeen) {
        pdkLastBombCount = curBombCount;
        pdkLastMoveSeen = curMove;
      } else if (curMove > pdkLastMoveSeen) {
        pdkLastMoveSeen = curMove;
        if (curBombCount > pdkLastBombCount) {
          pdkLastBombCount = curBombCount;
          const who = g.table_play?.player_name || "牌手";
          pdkBombFlash = {
            text: `💥 ${who} 炸弹现结 +20 分！`,
            key: `bomb:${curMove}:${curBombCount}`,
          };
          pdkComboFlash = null;
          getSfx().chime?.();
          host?.celebrate?.("milestone");
          scheduleTimer(() => {
            pdkBombFlash = null;
            invalidate("paodekuai");
            render();
          }, 2600);
        } else if (g.table_play && PDK_SPECIAL_TYPES.has(g.table_play.hand_type)) {
          pdkComboFlash = {
            label: g.table_play.label || g.table_play.hand_type,
            handType: g.table_play.hand_type,
            key: `combo:${curMove}`,
          };
          scheduleTimer(() => {
            pdkComboFlash = null;
            invalidate("paodekuai");
            render();
          }, 1800);
        }
      }

      const selKey = [...pdkSelected].sort().join(",");
      const key = `play:${turnSig}:${selKey}:${pdkBombFlash?.key || ""}:${pdkComboFlash?.key || ""}:${busy}`;
      if (renderKeys.paodekuai === key) return;
      renderKeys.paodekuai = key;

      const extraPills = [
        { text: `第 ${g.round || 1} 轮`, cls: "is-gold" },
      ];
      if (curBombCount > 0) {
        extraPills.push({ text: `💥 炸弹 ×${curBombCount}`, cls: "is-cinnabar" });
      }
      renderCommonActiveChrome(sh, room, g, "paodekuai", extraPills);

      sh.body.replaceChildren();

      // Determine relative seat placement: South (viewer), Top-Right (下家 = +1), Top-Left (上家 = +2)
      let myIdx = players.findIndex((p) => p.id === vid);
      if (myIdx < 0) myIdx = 0;
      const viewerSeat = players[myIdx] || null;
      const nextSeat = players.length === 3 ? players[(myIdx + 1) % 3] : null; // 下家
      const prevSeat = players.length === 3 ? players[(myIdx + 2) % 3] : null; // 上家

      // --- Spring Banner (when finished & spring triggered) ---
      if (g.finished && g.spring) {
        const victimIds = Array.isArray(g.spring_victims) ? g.spring_victims : [];
        const victimNames = players
          .filter((p) => victimIds.includes(p.id))
          .map((p) => p.name)
          .join("、");
        const springBanner = el("div", "pdk-spring-banner");
        springBanner.append(
          el("span", "pdk-spring-crest", "🌸 春天 · 双倍结算"),
          el(
            "span",
            "pdk-spring-desc",
            victimNames
              ? `${victimNames} 全程 0 出牌被关春天，剩余手牌双倍计分！`
              : "达成春天零出牌双倍结算！",
          ),
        );
        sh.body.append(springBanner);
      }

      // --- Starlight Emerald-Velvet & Gold Circular 3-Seat Card Table ---
      const table = el("section", `pdk-table${pdkBombFlash ? " is-bomb-shake" : ""}`);

      if (pdkBombFlash) {
        const blast = el("div", "pdk-bomb-flash");
        blast.append(
          buildBombStarburstSvg(),
          el("span", "pdk-bomb-flash-text", pdkBombFlash.text),
        );
        table.append(blast);
      }

      // Top opponents row (上家 left, 下家 right)
      const oppRow = el("div", "pdk-opponents-row");
      const buildOppCard = (seat, relLabel, sideCls) => {
        if (!seat) return el("div", "pdk-seat-card");
        const card = el(
          "div",
          `pdk-seat-card ${sideCls}${seat.is_current ? " is-current" : ""}${seat.is_single_alert ? " is-alert-single" : ""}${seat.passed ? " is-passed" : ""}`,
        );
        const top = el("div", "pdk-seat-top");
        const nameWrap = el("div", "pdk-seat-name-wrap");
        nameWrap.append(
          el("span", "pdk-seat-rel", relLabel),
          el("span", "pdk-seat-name", shortName(seat.name, 8)),
        );
        if (seat.is_ai) nameWrap.append(el("span", "v20c1-mini-tag", "AI"));
        top.append(nameWrap);

        const countBadge = el(
          "span",
          `pdk-count-badge${seat.is_single_alert ? " is-danger" : ""}`,
          seat.is_single_alert ? "⚠ 报单 1 张!" : `余 ${seat.hand_count} 张`,
        );
        top.append(countBadge);
        card.append(top);

        // Card-back stack OR revealed leftover hand if finished
        if (g.finished && Array.isArray(seat.revealed_hand) && seat.revealed_hand.length > 0) {
          const revRow = el("div", "pdk-revealed-mini");
          seat.revealed_hand.forEach((c) => {
            revRow.append(buildPlayingCardNode(c, { size: "xs" }));
          });
          card.append(revRow);
        } else {
          card.append(buildCardBackStack(seat.hand_count, 7));
        }

        const metaRow = el("div", "pdk-seat-meta");
        if (seat.passed) {
          metaRow.append(el("span", "pdk-pass-stamp", "要不起"));
        } else if (seat.last_action) {
          metaRow.append(el("span", "pdk-last-act", seat.last_action));
        } else {
          metaRow.append(el("span", "pdk-last-act", "等待出牌"));
        }

        const statsWrap = el("div", "pdk-seat-stats");
        if (seat.bomb_count > 0) {
          statsWrap.append(el("span", "pdk-stat-chip is-bomb", `炸×${seat.bomb_count}`));
        }
        if (seat.bomb_score !== 0 || g.finished) {
          statsWrap.append(
            el(
              "span",
              `pdk-stat-chip${seat.score >= 0 ? " is-pos" : " is-neg"}`,
              `${signedNum(seat.score)}分`,
            ),
          );
        }
        metaRow.append(statsWrap);
        card.append(metaRow);
        return card;
      };

      oppRow.append(
        buildOppCard(prevSeat, "上家", "is-left"),
        buildOppCard(nextSeat, "下家", "is-right"),
      );
      table.append(oppRow);

      // Central Emerald Felt Trick Pile
      const center = el("div", "pdk-felt-center");
      const tp = g.table_play;
      if (tp && Array.isArray(tp.cards) && tp.cards.length > 0) {
        const tpHead = el("div", "pdk-trick-head");
        tpHead.append(
          el("span", "pdk-trick-owner", `${tp.player_name} 打出`),
          el(
            "span",
            `pdk-pattern-badge is-pat-${tp.hand_type}${pdkComboFlash ? " is-pop" : ""}`,
            tp.hand_type === "bomb" ? `💥 ${tp.label}` : tp.label,
          ),
        );
        const cardsRow = el("div", "pdk-trick-cards");
        tp.cards.forEach((c) => {
          cardsRow.append(buildPlayingCardNode(c, { size: "md" }));
        });
        center.append(tpHead, cardsRow);
      } else {
        const emptyCenter = el("div", "pdk-trick-empty");
        emptyCenter.append(
          el("span", "pdk-felt-emblem", "✦"),
          el(
            "span",
            "pdk-felt-hint",
            g.is_first_play ? "首手开局 · 必须包含 ♠3" : "自由领出 · 任意合法牌型",
          ),
        );
        center.append(emptyCenter);
      }
      table.append(center);

      // Viewer seat summary strip at bottom of table
      if (viewerSeat) {
        const selfStrip = el(
          "div",
          `pdk-self-strip${viewerSeat.is_current ? " is-current" : ""}${viewerSeat.is_single_alert ? " is-alert-single" : ""}`,
        );
        const leftInfo = el("div", "pdk-self-info");
        leftInfo.append(
          el("span", "pdk-seat-rel is-me", viewerSeat.id === vid ? "你的席位" : "主视角"),
          el("span", "pdk-seat-name", shortName(viewerSeat.name, 10)),
          el(
            "span",
            `pdk-count-badge${viewerSeat.is_single_alert ? " is-danger" : ""}`,
            viewerSeat.is_single_alert ? "⚠ 已报单 (1张)" : `手牌 ${viewerSeat.hand_count} 张`,
          ),
        );
        const rightInfo = el("div", "pdk-seat-stats");
        if (viewerSeat.bomb_count > 0) {
          rightInfo.append(el("span", "pdk-stat-chip is-bomb", `炸弹 ×${viewerSeat.bomb_count}`));
        }
        rightInfo.append(
          el(
            "span",
            `pdk-stat-chip${viewerSeat.score >= 0 ? " is-pos" : " is-neg"}`,
            `当前分 ${signedNum(viewerSeat.score)}`,
          ),
        );
        selfStrip.append(leftInfo, rightInfo);
        table.append(selfStrip);
      }

      sh.body.append(table);

      // --- Tactical Alert Strip ---
      if (!g.finished && g.can_act) {
        const alerts = [];
        if (g.must_include_card_id) {
          alerts.push({ cls: "is-gold", text: "✦ 首手开局：出牌组合必须包含黑桃 3（♠3）" });
        }
        if (g.next_player_single_warning) {
          alerts.push({ cls: "is-danger", text: "⚠ 下家已报单！若出单张必须打出手中最大单牌（报单顶大）" });
        }
        if (g.must_beat) {
          alerts.push({ cls: "is-gold", text: "⚔ 有大必管：你手中有可压过桌面的牌，本回合不可过牌" });
        } else if (g.can_pass) {
          alerts.push({ cls: "is-info", text: "手牌均无法压过桌面牌型，请点击「不出」过牌" });
        }
        if (alerts.length > 0) {
          const alertStrip = el("div", "v20c1-alert-strip");
          alerts.forEach((a) => {
            alertStrip.append(el("div", `v20c1-alert-pill ${a.cls}`, a.text));
          });
          sh.body.append(alertStrip);
        }
      }

      // --- Finished Game Podium & Score Breakdown ---
      if (g.finished) {
        sh.body.append(buildPaodekuaiPodium(g));
      }

      // --- Interactive Fanned Player Hand & Controls ---
      if (!g.finished && viewerSeat && viewerSeat.id === vid) {
        const dock = el("section", "v20c1-hand-dock");
        const dockHead = el("div", "v20c1-sec-head");
        dockHead.append(
          el("h3", "v20c1-sec-title", `你的手牌（${myHand.length} 张）`),
          el(
            "span",
            "v20c1-sec-meta",
            pdkSelected.size > 0
              ? `已选中 ${pdkSelected.size} 张牌`
              : (g.can_act ? "点击手牌抬起选择，或点「提示出牌」" : "等待其他玩家出牌…"),
          ),
        );
        dock.append(dockHead);

        const fan = el("div", "v20c1-hand-fan");
        myHand.forEach((card) => {
          const isSel = pdkSelected.has(card.id);
          const isMust = g.must_include_card_id === card.id;
          fan.append(
            buildPlayingCardNode(card, {
              interactive: true,
              inFan: true,
              selected: isSel,
              mustInclude: isMust,
              tagText: isMust ? "必含" : "",
              tagCls: isMust ? "is-gold" : "",
              disabled: busy,
              onClick: () => {
                if (pdkSelected.has(card.id)) pdkSelected.delete(card.id);
                else pdkSelected.add(card.id);
                getSfx().click?.();
                invalidate("paodekuai");
                render();
              },
            }),
          );
        });
        dock.append(fan);

        const actions = el("div", "v20c1-action-bar");
        const hintIds = Array.isArray(g.hint_play) ? g.hint_play : [];

        const hintBtn = el("button", "v20c1-btn v20c1-btn-brass", "✦ 提示出牌");
        hintBtn.type = "button";
        hintBtn.disabled = busy || !g.can_act || hintIds.length === 0;
        hintBtn.addEventListener("click", () => {
          pdkSelected = new Set(hintIds);
          getSfx().click?.();
          invalidate("paodekuai");
          render();
        });

        const clearBtn = el("button", "v20c1-btn", "重选");
        clearBtn.type = "button";
        clearBtn.disabled = busy || pdkSelected.size === 0;
        clearBtn.addEventListener("click", () => {
          pdkSelected = new Set();
          getSfx().click?.();
          invalidate("paodekuai");
          render();
        });

        const passBtn = el("button", "v20c1-btn", g.must_beat ? "不出（有大必管）" : "不出");
        passBtn.type = "button";
        passBtn.disabled = busy || !g.can_act || g.must_beat || !g.can_pass;
        passBtn.addEventListener("click", async () => {
          getSfx().click?.();
          await sendV20Action({ action: "pass" }, "过牌失败");
        });

        const playBtn = el(
          "button",
          "v20c1-btn v20c1-btn-primary",
          pdkSelected.size > 0 ? `出牌 (${pdkSelected.size}张)` : "出牌",
        );
        playBtn.type = "button";
        playBtn.disabled = busy || !g.can_act || pdkSelected.size === 0;
        playBtn.addEventListener("click", async () => {
          const orderedIds = myHand.filter((c) => pdkSelected.has(c.id)).map((c) => c.id);
          if (!orderedIds.length) return;
          getSfx().click?.();
          const res = await sendV20Action({ action: "play", card_ids: orderedIds }, "出牌失败");
          if (res && res.ok !== false) {
            pdkSelected = new Set();
          }
        });

        actions.append(hintBtn, clearBtn, passBtn, playBtn);
        dock.append(actions);
        sh.body.append(dock);
      }
    }

    function buildPaodekuaiPodium(g) {
      const box = el("section", "v20c1-podium-box");
      box.append(el("h3", "v20c1-sec-title", "♛ 跑得快终局计分榜"));
      const players = [...(g.players || [])].sort((a, b) => Number(b.score || 0) - Number(a.score || 0));
      const grid = el("div", "v20c1-podium-grid");
      const medals = ["♛", "②", "③"];
      players.forEach((p, idx) => {
        const isWin = (g.winner_ids || []).includes(p.id) || g.winner === p.id;
        const row = el("div", `v20c1-podium-row${isWin ? " is-winner" : ""}`);
        const left = el("div", "v20c1-podium-main");
        left.append(
          el("span", "v20c1-podium-rank", medals[idx] || String(idx + 1)),
          el("span", "v20c1-podium-name", p.name),
        );
        if (isWin) left.append(el("span", "v20c1-pill is-gold", "胜出"));
        if (p.was_spring) left.append(el("span", "v20c1-pill is-cinnabar", "被春天 ×2"));

        const detail = el("div", "v20c1-podium-detail");
        detail.append(
          el("span", "v20c1-muted", `余牌 ${p.hand_count} 张`),
          el("span", "v20c1-muted", `牌分 ${signedNum(p.hand_score)}`),
          el("span", "v20c1-muted", `炸弹 ${p.bomb_count} (${signedNum(p.bomb_score)})`),
          el(
            "span",
            `v20c1-podium-score${Number(p.score) >= 0 ? " is-pos" : " is-neg"}`,
            `${signedNum(p.score)} 分`,
          ),
        );
        row.append(left, detail);
        grid.append(row);
      });
      box.append(grid);
      return box;
    }

    /* ======================================================================
       GAME 2: HEARTS (红心大战)
       ====================================================================== */

    function renderHearts(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.hearts.fill_ai}:${lobbyOpts.hearts.target_score}:${busy}`;
        if (renderKeys.hearts === key) return;
        renderKeys.hearts = key;
        renderLobby(sh, room, "hearts");
        return;
      }

      maybeCelebrate(room, g);

      const players = Array.isArray(g.players) ? g.players : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const myHandIds = new Set(myHand.map((c) => c.id));
      const legalSet = new Set(Array.isArray(g.legal_card_ids) ? g.legal_card_ids : []);
      const receivedSet = new Set(Array.isArray(g.my_received_card_ids) ? g.my_received_card_ids : []);
      const vid = resolveViewerId(g);

      // Sync transient selection cleanly across phase/move transitions
      const stateSig = `${g.round}:${g.phase}:${g.trick_number}:${g.move_count}:${g.current_turn_player_id || ""}`;
      if (hrtStateSig !== stateSig) {
        const prevRound = hrtStateSig.split(":")[0];
        hrtStateSig = stateSig;
        if (g.phase !== "passing" || prevRound !== String(g.round)) {
          hrtPassSelected = [];
        } else {
          hrtPassSelected = hrtPassSelected.filter((cid) => myHandIds.has(cid));
        }
        hrtPlaySelected = "";
        if ((g.current_trick || []).length > 0) {
          hrtShowLastTrick = false;
        }
      } else {
        hrtPassSelected = hrtPassSelected.filter((cid) => myHandIds.has(cid));
        if (hrtPlaySelected && !legalSet.has(hrtPlaySelected)) hrtPlaySelected = "";
      }

      // Detect Hearts-Broken ruby transition & Shoot-the-Moon without false firing on first mount
      const isBroken = Boolean(g.hearts_broken);
      const history = Array.isArray(g.round_history) ? g.round_history : [];
      const latestRound = history.length > 0 ? history[history.length - 1] : null;
      const latestMoonKey = (latestRound && latestRound.moon_shooter_id)
        ? `moon:${latestRound.round_number}:${latestRound.moon_shooter_id}`
        : "";

      if (!hrtInitialized) {
        hrtInitialized = true;
        hrtPrevBroken = isBroken;
        hrtLastMoonKey = latestMoonKey;
      } else {
        if (!isBroken) {
          hrtPrevBroken = false;
        } else if (!hrtPrevBroken) {
          hrtPrevBroken = true;
          hrtBrokenFlash = true;
          getSfx().chime?.();
          scheduleTimer(() => {
            hrtBrokenFlash = false;
            invalidate("hearts");
            render();
          }, 2200);
        }
        if (latestMoonKey && hrtLastMoonKey !== latestMoonKey) {
          hrtLastMoonKey = latestMoonKey;
          host?.celebrate?.("milestone");
          getSfx().win?.();
        }
      }

      const submittedPassIds = Array.isArray(g.my_pass_selection) ? g.my_pass_selection : [];
      const key = `play:${stateSig}:${submittedPassIds.join(",")}:${hrtPassSelected.join(",")}:${hrtPlaySelected}:${hrtBrokenFlash ? 1 : 0}:${hrtShowLastTrick ? 1 : 0}:${busy}`;
      if (renderKeys.hearts === key) return;
      renderKeys.hearts = key;

      const extraPills = [
        { text: `第 ${g.round || 1} 局`, cls: "is-gold" },
        {
          text: g.phase === "passing" ? "传牌阶段" : `第 ${g.trick_number || 1}/13 墩`,
          cls: g.phase === "passing" ? "is-violet" : "is-info",
        },
        { text: `目标 ${g.target_score || 50} 分`, cls: "" },
      ];
      renderCommonActiveChrome(sh, room, g, "hearts", extraPills);

      sh.body.replaceChildren();

      // Seat geometry matching PASS_OFFSETS: South=myIdx, West=(+1), North=(+2), East=(+3)
      let myIdx = players.findIndex((p) => p.id === vid);
      if (myIdx < 0) myIdx = 0;
      const seatSouth = players[myIdx] || null;
      const seatWest = players.length === 4 ? players[(myIdx + 1) % 4] : null;
      const seatNorth = players.length === 4 ? players[(myIdx + 2) % 4] : null;
      const seatEast = players.length === 4 ? players[(myIdx + 3) % 4] : null;

      // --- Shoot the Moon Celebration Banner ---
      const moonRounds = history.filter((r) => r.moon_shooter_id);
      if (moonRounds.length > 0) {
        const lastMoon = moonRounds[moonRounds.length - 1];
        const moonBanner = el("div", "hrt-moon-banner");
        moonBanner.append(
          buildMoonCrestSvg(),
          el(
            "div",
            "hrt-moon-copy",
            `第 ${lastMoon.round_number} 局 · ${lastMoon.moon_shooter_name || "牌手"} 达成【全收 26 分（Shoot the Moon）】！本人 0 分，其余三家各 +26 分！`,
          ),
        );
        sh.body.append(moonBanner);
      }

      // --- 4-Seat Ornate Card Table ---
      const table = el("section", "hrt-table");

      // Table HUD Top Bar: Hearts-Broken Ruby Crystal + Lead Suit / Pass Dir
      const tableHud = el("div", "hrt-table-hud");
      const rubyBadge = el(
        "div",
        `hrt-ruby-indicator${isBroken ? " is-broken" : ""}${hrtBrokenFlash ? " is-flash" : ""}`,
      );
      rubyBadge.append(
        buildRubyCrystalSvg(isBroken),
        el("span", "hrt-ruby-label", isBroken ? "♥ 红心已破冰" : "♥ 红心未破冰"),
      );
      tableHud.append(rubyBadge);

      if (g.phase === "passing") {
        tableHud.append(
          el("span", "v20c1-pill is-violet", `传牌方向：${g.pass_direction_label || ""}`),
        );
      } else if (g.lead_suit) {
        tableHud.append(
          el(
            "span",
            `v20c1-pill ${g.lead_suit === "H" || g.lead_suit === "D" ? "is-cinnabar" : "is-gold"}`,
            `首攻花色：${SUIT_SYMBOL[g.lead_suit] || ""} ${SUIT_NAME[g.lead_suit] || ""}`,
          ),
        );
      } else if (g.phase === "playing") {
        tableHud.append(
          el(
            "span",
            "v20c1-pill is-gold",
            g.trick_number === 1 ? "第 1 墩首攻：须出 ♣2" : "新一墩领出",
          ),
        );
      }

      if (g.last_trick && g.phase === "playing") {
        const toggleLastBtn = el(
          "button",
          `v20c1-btn v20c1-btn-xs${hrtShowLastTrick ? " is-active" : ""}`,
          hrtShowLastTrick ? "返回当前墩" : `查看第${g.last_trick.trick_number}墩`,
        );
        toggleLastBtn.type = "button";
        toggleLastBtn.addEventListener("click", () => {
          hrtShowLastTrick = !hrtShowLastTrick;
          getSfx().click?.();
          invalidate("hearts");
          render();
        });
        tableHud.append(toggleLastBtn);
      }
      table.append(tableHud);

      const buildSeatPill = (seat, compassLabel, posCls) => {
        if (!seat) return el("div", `hrt-seat-slot ${posCls}`);
        const eatenHearts = (seat.penalty_cards || []).filter((c) => c.suit === "H").length;
        const ateQueen = (seat.penalty_cards || []).some((c) => c.id === "QS");
        const box = el(
          "div",
          `hrt-seat-slot ${posCls}${seat.is_current ? " is-current" : ""}${seat.id === vid ? " is-self" : ""}`,
        );
        const row1 = el("div", "hrt-seat-head");
        row1.append(
          el("span", "hrt-seat-dir", compassLabel),
          el("span", "hrt-seat-name", shortName(seat.name, 7)),
        );
        if (seat.is_ai) row1.append(el("span", "v20c1-mini-tag", "AI"));
        box.append(row1);

        const row2 = el("div", "hrt-seat-metrics");
        row2.append(
          el("span", "hrt-metric", `余${seat.hand_count}`),
          el("span", `hrt-metric${seat.round_points > 0 ? " is-danger" : ""}`, `本局+${seat.round_points}`),
          el("span", "hrt-metric is-total", `总${seat.total_score}`),
        );
        box.append(row2);

        const row3 = el("div", "hrt-seat-penalties");
        if (g.phase === "passing") {
          row3.append(
            el(
              "span",
              `hrt-pass-state${seat.has_submitted_pass ? " is-ready" : ""}`,
              seat.has_submitted_pass ? "✓ 已选传牌" : "挑选中…",
            ),
          );
        } else {
          if (eatenHearts > 0) {
            row3.append(el("span", "hrt-eat-chip is-heart", `♥×${eatenHearts}`));
          }
          if (ateQueen) {
            row3.append(el("span", "hrt-eat-chip is-qs", "♠Q (13)"));
          }
          if (eatenHearts === 0 && !ateQueen) {
            row3.append(el("span", "hrt-eat-clean", "无罚分"));
          }
        }
        box.append(row3);
        return box;
      };

      // Build 4-seat compass arena
      const arena = el("div", "hrt-compass-grid");
      arena.append(buildSeatPill(seatNorth, "对家", "is-north"));
      arena.append(buildSeatPill(seatWest, "左侧", "is-west"));

      // Center box: either Passing Panel OR 4-Seat Trick Arena
      const centerStage = el("div", "hrt-center-stage");
      if (g.phase === "passing") {
        const dirInfo = PASS_DIR_ARROW[g.pass_direction] || PASS_DIR_ARROW.left;
        const recipient = g.pass_direction === "left"
          ? seatWest
          : g.pass_direction === "right"
            ? seatEast
            : g.pass_direction === "across"
              ? seatNorth
              : null;

        const passBox = el("div", "hrt-pass-panel");
        const passTop = el("div", "hrt-pass-dir-row");
        passTop.append(buildDirectionArrowSvg(g.pass_direction));
        const passCopy = el("div", "hrt-pass-dir-copy");
        passCopy.append(
          el("div", "hrt-pass-title", `${dirInfo.sym} ${g.pass_direction_label || dirInfo.short}`),
          el(
            "div",
            "hrt-pass-sub",
            recipient ? `目标接收者：${recipient.name}` : dirInfo.detail,
          ),
        );
        passTop.append(passCopy);
        passBox.append(passTop);

        const submitted = Array.isArray(g.my_pass_selection) ? g.my_pass_selection : [];
        const previewIds = submitted.length === 3 ? submitted : hrtPassSelected;
        const handById = {};
        myHand.forEach((c) => { handById[c.id] = c; });

        const slots = el("div", "hrt-pass-slots");
        for (let i = 0; i < 3; i += 1) {
          const cid = previewIds[i];
          const cardObj = cid ? handById[cid] : null;
          if (cardObj) {
            slots.append(
              buildPlayingCardNode(cardObj, {
                size: "sm",
                interactive: g.can_act && submitted.length === 0,
                disabled: busy,
                onClick: () => {
                  hrtPassSelected = hrtPassSelected.filter((id) => id !== cid);
                  getSfx().click?.();
                  invalidate("hearts");
                  render();
                },
              }),
            );
          } else {
            const emptySlot = el("div", "hrt-pass-empty-slot", `待选 ${i + 1}`);
            slots.append(emptySlot);
          }
        }
        passBox.append(slots);

        if (submitted.length === 3) {
          passBox.append(el("div", "v20c1-muted", "✓ 已锁定 3 张传牌，等待其余玩家…"));
        } else if (g.can_act) {
          const confirmPassBtn = el(
            "button",
            "v20c1-btn v20c1-btn-primary",
            `确认传出 3 张牌 (${hrtPassSelected.length}/3)`,
          );
          confirmPassBtn.type = "button";
          confirmPassBtn.disabled = busy || hrtPassSelected.length !== 3;
          confirmPassBtn.addEventListener("click", async () => {
            if (hrtPassSelected.length !== 3) return;
            getSfx().click?.();
            const res = await sendV20Action(
              { action: "pass_cards", card_ids: [...hrtPassSelected] },
              "传牌失败",
            );
            if (res && res.ok !== false) {
              hrtPassSelected = [];
            }
          });
          passBox.append(confirmPassBtn);
        }
        centerStage.append(passBox);
      } else {
        // Playing or Finished: 4-seat trick center
        const curTrick = Array.isArray(g.current_trick) ? g.current_trick : [];
        const showLast = (hrtShowLastTrick || curTrick.length === 0) && Boolean(g.last_trick);
        const trickCards = showLast ? (g.last_trick.cards || []) : curTrick;
        const trickMap = {};
        trickCards.forEach((entry) => {
          trickMap[entry.player_id] = entry.card;
        });

        // Compute leading / winning player ID for highlight
        let trickWinId = showLast ? g.last_trick.winner_id : "";
        if (!showLast && curTrick.length > 0) {
          const lSuit = curTrick[0].card.suit;
          let best = curTrick[0];
          curTrick.forEach((e) => {
            if (e.card.suit === lSuit && e.card.rank > best.card.rank) {
              best = e;
            }
          });
          trickWinId = best.player_id;
        }

        const caption = el("div", "hrt-trick-caption");
        if (showLast && g.last_trick) {
          caption.append(
            el(
              "span",
              "hrt-trick-caption-badge is-gold",
              `第 ${g.last_trick.trick_number} 墩结果：${g.last_trick.winner_name} 赢墩` +
                (g.last_trick.points > 0 ? `（+${g.last_trick.points} 罚分）` : "（安全收墩）"),
            ),
          );
        } else if (curTrick.length > 0) {
          caption.append(
            el("span", "hrt-trick-caption-badge", `第 ${g.trick_number} 墩进行中 (${curTrick.length}/4)`),
          );
        } else {
          caption.append(
            el("span", "hrt-trick-caption-badge", `第 ${g.trick_number} 墩 · 等待首攻`),
          );
        }
        centerStage.append(caption);

        const trickCompass = el("div", "hrt-trick-compass");
        const placeTrickCard = (seat, posCls) => {
          const slot = el("div", `hrt-trick-slot ${posCls}`);
          const c = seat ? trickMap[seat.id] : null;
          if (c) {
            const isWin = seat.id === trickWinId;
            slot.append(
              buildPlayingCardNode(c, {
                size: "sm",
                winner: isWin,
                tagText: isWin ? (showLast ? "赢墩" : "领先") : "",
                tagCls: isWin ? "is-gold" : "",
              }),
            );
          } else {
            slot.append(el("span", "hrt-trick-placeholder", seat ? shortName(seat.name, 4) : "·"));
          }
          return slot;
        };

        trickCompass.append(
          placeTrickCard(seatNorth, "is-n"),
          placeTrickCard(seatWest, "is-w"),
          placeTrickCard(seatEast, "is-e"),
          placeTrickCard(seatSouth, "is-s"),
        );
        centerStage.append(trickCompass);
      }

      arena.append(centerStage);
      arena.append(buildSeatPill(seatEast, "右侧", "is-east"));
      arena.append(buildSeatPill(seatSouth, seatSouth?.id === vid ? "你的席位" : "主视角", "is-south"));

      table.append(arena);
      sh.body.append(table);

      // --- Finished Game Podium ---
      if (g.finished) {
        sh.body.append(buildHeartsPodium(g));
      }

      // --- Interactive Hand Dock ---
      if (!g.finished && seatSouth && seatSouth.id === vid) {
        const dock = el("section", "v20c1-hand-dock");
        const dockHead = el("div", "v20c1-sec-head");
        let handHint = "等待其他玩家行动…";
        if (g.phase === "passing") {
          handHint = g.can_act
            ? `请点击选择 3 张要传出的牌（已选 ${hrtPassSelected.length}/3）`
            : "你已提交传牌，等待其余玩家…";
        } else if (g.can_act) {
          handHint = hrtPlaySelected
            ? "再次点击选中牌或点下方按钮打出"
            : `金边高亮为合法可出牌（共 ${legalSet.size} 张可选）`;
        }
        dockHead.append(
          el("h3", "v20c1-sec-title", `你的手牌（${myHand.length} 张）`),
          el("span", "v20c1-sec-meta", handHint),
        );
        dock.append(dockHead);

        const fan = el("div", "v20c1-hand-fan");
        const submittedPassSet = new Set(submittedPassIds);
        myHand.forEach((card) => {
          const isPassMode = g.phase === "passing";
          const isLegal = legalSet.has(card.id);
          const isLockedPass = isPassMode && submittedPassSet.has(card.id);
          const isSel = isPassMode
            ? (isLockedPass || hrtPassSelected.includes(card.id))
            : hrtPlaySelected === card.id;
          const isReceived = g.phase === "playing" && g.trick_number === 1 && receivedSet.has(card.id);
          const isQS = card.id === "QS";
          const canClick = !busy && g.can_act && (isPassMode ? true : isLegal);

          let tagText = "";
          let tagCls = "";
          if (isLockedPass) {
            tagText = "待传";
            tagCls = "is-violet";
          } else if (isQS) {
            tagText = "13分";
            tagCls = "is-danger";
          } else if (isReceived) {
            tagText = "新收";
            tagCls = "is-violet";
          }

          fan.append(
            buildPlayingCardNode(card, {
              interactive: true,
              inFan: true,
              selected: isSel,
              legal: !isPassMode && g.can_act && isLegal,
              illegal: !isPassMode && g.can_act && !isLegal,
              received: isReceived,
              danger: isQS,
              tagText,
              tagCls,
              disabled: !canClick,
              onClick: async () => {
                if (!canClick) return;
                if (isPassMode) {
                  if (hrtPassSelected.includes(card.id)) {
                    hrtPassSelected = hrtPassSelected.filter((id) => id !== card.id);
                  } else if (hrtPassSelected.length < 3) {
                    hrtPassSelected = [...hrtPassSelected, card.id];
                  } else {
                    host?.showToast?.("最多选择 3 张传牌，请先取消一张");
                    return;
                  }
                  getSfx().click?.();
                  invalidate("hearts");
                  render();
                } else {
                  if (hrtPlaySelected === card.id) {
                    getSfx().click?.();
                    const res = await sendV20Action({ action: "play", card_id: card.id }, "出牌失败");
                    if (res && res.ok !== false) hrtPlaySelected = "";
                  } else {
                    hrtPlaySelected = card.id;
                    getSfx().click?.();
                    invalidate("hearts");
                    render();
                  }
                }
              },
            }),
          );
        });
        dock.append(fan);

        if (g.phase === "playing" && g.can_act) {
          const actions = el("div", "v20c1-action-bar");
          const chosenObj = myHand.find((c) => c.id === hrtPlaySelected);
          const playBtn = el(
            "button",
            "v20c1-btn v20c1-btn-primary",
            chosenObj ? `打出 ${chosenObj.label}` : "请先点选合法手牌",
          );
          playBtn.type = "button";
          playBtn.disabled = busy || !chosenObj;
          playBtn.addEventListener("click", async () => {
            if (!chosenObj) return;
            getSfx().click?.();
            const res = await sendV20Action({ action: "play", card_id: chosenObj.id }, "出牌失败");
            if (res && res.ok !== false) hrtPlaySelected = "";
          });
          actions.append(playBtn);
          dock.append(actions);
        }
        sh.body.append(dock);
      }

      // --- Live Scoreboard & Hearts / ♠Q Eaten Breakdown ---
      sh.body.append(buildHeartsScoreboard(g, history));
    }

    function buildHeartsScoreboard(g, history) {
      const box = el("section", "v20c1-card-box");
      const head = el("div", "v20c1-sec-head");
      head.append(
        el("h3", "v20c1-sec-title", "实时积分榜 · 红心与 ♠Q 追踪"),
        el("span", "v20c1-sec-meta", `先达 ${g.target_score || 50} 分结算（分低者胜）`),
      );
      box.append(head);

      const grid = el("div", "hrt-score-grid");
      const players = [...(g.players || [])].sort((a, b) => Number(a.total_score) - Number(b.total_score));
      players.forEach((p) => {
        const heartsEaten = (p.penalty_cards || []).filter((c) => c.suit === "H");
        const hasQS = (p.penalty_cards || []).some((c) => c.id === "QS");
        const row = el("div", `hrt-score-row${p.is_current ? " is-current" : ""}`);

        const top = el("div", "hrt-score-row-top");
        top.append(
          el("span", "hrt-score-name", p.name),
          el("span", "hrt-score-total", `${p.total_score} 分`),
        );
        row.append(top);

        const prog = el("progress", `v20c1-progress${p.total_score >= (g.target_score || 50) * 0.75 ? " is-danger" : ""}`);
        prog.max = Math.max(1, Number(g.target_score || 50));
        prog.value = clamp(Number(p.total_score || 0), 0, prog.max);
        row.append(prog);

        const meta = el("div", "hrt-score-meta");
        meta.append(
          el("span", "v20c1-muted", `本局 +${p.round_points} · 赢 ${p.tricks_won} 墩`),
        );
        if (heartsEaten.length > 0) {
          meta.append(el("span", "hrt-eat-chip is-heart", `♥ ×${heartsEaten.length}`));
        }
        if (hasQS) {
          meta.append(el("span", "hrt-eat-chip is-qs", "♠Q (+13)"));
        }
        if (p.moons_shot > 0) {
          meta.append(el("span", "hrt-eat-chip is-moon", `🌙 全收 ×${p.moons_shot}`));
        }
        row.append(meta);
        grid.append(row);
      });
      box.append(grid);

      if (history.length > 0) {
        const histList = el("div", "hrt-history-list");
        history.slice(-4).reverse().forEach((r) => {
          const line = el("div", "hrt-history-row");
          const parts = (g.players || []).map((p) => `${shortName(p.name, 5)} +${r.round_deltas?.[p.id] ?? 0}`).join(" · ");
          line.append(
            el("span", "hrt-history-rnd", `第${r.round_number}局`),
            el("span", "v20c1-muted", r.moon_shooter_name ? `🌙 ${r.moon_shooter_name} 全收！${parts}` : parts),
          );
          histList.append(line);
        });
        box.append(histList);
      }
      return box;
    }

    function buildHeartsPodium(g) {
      const box = el("section", "v20c1-podium-box");
      box.append(el("h3", "v20c1-sec-title", "♛ 红心大战终局排名（低分胜出）"));
      const ranked = [...(g.players || [])].sort((a, b) => Number(a.total_score) - Number(b.total_score));
      const medals = ["♛", "②", "③", "④"];
      const grid = el("div", "v20c1-podium-grid");
      ranked.forEach((p, idx) => {
        const isWin = (g.winner_ids || []).includes(p.id) || g.winner === p.id;
        const row = el("div", `v20c1-podium-row${isWin ? " is-winner" : ""}`);
        const left = el("div", "v20c1-podium-main");
        left.append(
          el("span", "v20c1-podium-rank", medals[idx] || String(idx + 1)),
          el("span", "v20c1-podium-name", p.name),
        );
        if (isWin) left.append(el("span", "v20c1-pill is-gold", "最低分夺冠"));
        if (p.moons_shot > 0) left.append(el("span", "v20c1-pill is-violet", `🌙 全收 ×${p.moons_shot}`));

        const detail = el("div", "v20c1-podium-detail");
        detail.append(
          el("span", "v20c1-muted", `共 ${g.round || 1} 局`),
          el("span", `v20c1-podium-score${isWin ? " is-pos" : ""}`, `${p.total_score} 分`),
        );
        row.append(left, detail);
        grid.append(row);
      });
      box.append(grid);
      return box;
    }

    /* ======================================================================
       GAME 3: SEVENS (憋七 / 排七)
       ====================================================================== */

    function renderSevens(sh, room) {
      const g = room.game;
      const inLobby = room.status === "setup" || room.status === "waiting" || !g;
      sh.lobby.hidden = !inLobby;
      sh.playWrap.hidden = inLobby;

      if (inLobby) {
        const key = `lobby:${lobbyVisitorsSig(room)}:${lobbyOpts.sevens.fill_ai}:${lobbyOpts.sevens.target_players}:${busy}`;
        if (renderKeys.sevens === key) return;
        renderKeys.sevens = key;
        renderLobby(sh, room, "sevens");
        return;
      }

      maybeCelebrate(room, g);

      const players = Array.isArray(g.players) ? g.players : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const myCovered = Array.isArray(g.my_covered_cards) ? g.my_covered_cards : [];
      const legalSet = new Set(Array.isArray(g.legal_card_ids) ? g.legal_card_ids : []);
      const coverableSet = new Set(Array.isArray(g.coverable_card_ids) ? g.coverable_card_ids : []);
      const mustCover = Boolean(g.must_cover);
      const vid = resolveViewerId(g);
      const viewerSeat = players.find((p) => p.id === vid) || null;

      const turnSig = `${g.move_count}:${g.current_turn_player_id || ""}:${mustCover ? 1 : 0}:${g.finished ? 1 : 0}`;
      if (sevTurnSig !== turnSig) {
        sevTurnSig = turnSig;
        sevSelectedCard = "";
      } else if (sevSelectedCard) {
        const validSet = mustCover ? coverableSet : legalSet;
        if (!validSet.has(sevSelectedCard)) sevSelectedCard = "";
      }

      const key = `play:${turnSig}:${sevSelectedCard}:${busy}`;
      if (renderKeys.sevens === key) return;
      renderKeys.sevens = key;

      const totalBoardCards = SEVENS_SUIT_ORDER.reduce(
        (acc, s) => acc + ((g.board?.[s]?.cards || []).length),
        0,
      );
      const extraPills = [
        { text: `桌面 ${totalBoardCards}/52 张`, cls: "is-gold" },
      ];
      if (mustCover && g.can_act) {
        extraPills.push({ text: "⚠ 无牌可接 · 必须暗扣", cls: "is-cinnabar" });
      }
      renderCommonActiveChrome(sh, room, g, "sevens", extraPills);

      sh.body.replaceChildren();

      // --- Seats Strip (Remaining Hand + Covered Count + Penalty Score) ---
      const seatsStrip = el("div", `sev-seats-strip is-count-${players.length}`);
      players.forEach((p) => {
        const isMe = p.id === vid;
        const card = el(
          "div",
          `sev-seat-card${p.is_current ? " is-current" : ""}${isMe ? " is-self" : ""}${p.clean_sweep ? " is-sweep" : ""}`,
        );
        const top = el("div", "sev-seat-top");
        const nWrap = el("div", "sev-seat-name-wrap");
        nWrap.append(el("span", "sev-seat-name", shortName(p.name, 8)));
        if (isMe) nWrap.append(el("span", "v20c1-mini-tag is-gold", "你"));
        if (p.is_ai) nWrap.append(el("span", "v20c1-mini-tag", "AI"));
        top.append(nWrap);
        top.append(el("span", "sev-hand-pill", `手牌 ${p.hand_count}`));
        card.append(top);

        const stats = el("div", "sev-seat-stats");
        stats.append(
          el("span", "sev-stat-item", `已接 ${p.played_count}`),
          el("span", `sev-stat-item${p.covered_count > 0 ? " is-cov" : ""}`, `暗扣 ${p.covered_count} 张`),
        );
        const penText = p.penalty_score === null || p.penalty_score === undefined
          ? "罚分 保密"
          : `罚分 ${p.penalty_score}`;
        stats.append(
          el("span", `sev-stat-item${p.penalty_score > 0 ? " is-danger" : " is-safe"}`, penText),
        );
        card.append(stats);

        if (p.clean_sweep) {
          card.append(el("span", "sev-sweep-badge", "✦ 零扣清手"));
        } else if (p.last_action) {
          card.append(el("div", "sev-last-action", p.last_action));
        }
        seatsStrip.append(card);
      });
      sh.body.append(seatsStrip);

      // --- 4-Suit Horizontal Ladder Board (♠ ♥ ♣ ♦ centered on 7, A←6 & 8→K) ---
      const boardBox = el("section", "sev-ladder-board");
      const boardHead = el("div", "v20c1-sec-head");
      boardHead.append(
        el("h3", "v20c1-sec-title", "四花色排七星梯 · 以 7 为枢向 A / K 延展"),
        el(
          "span",
          "v20c1-sec-meta",
          g.is_first_move
            ? "首手必须打出 ♠7"
            : (g.can_act && !mustCover ? "点击金色光晕端位或下方手牌直接接龙" : "金色端位为当前可衔接点数"),
        ),
      );
      boardBox.append(boardHead);

      const ladderGrid = el("div", "sev-ladder-rows");

      // Column axis header (A..6 | 7 | 8..K)
      const axisRow = el("div", "sev-ladder-row is-axis");
      axisRow.append(el("span", "sev-suit-axis", "花色"));
      SEVENS_RANKS.forEach((rk) => {
        axisRow.append(
          el("span", `sev-axis-cell${rk === 7 ? " is-seven" : ""}`, SEVENS_RANK_LABELS[rk]),
        );
      });
      ladderGrid.append(axisRow);

      SEVENS_SUIT_ORDER.forEach((suit) => {
        const rowInfo = g.board?.[suit] || { suit, symbol: SUIT_SYMBOL[suit], min_rank: null, max_rank: null, cards: [], next_low: null, next_high: null };
        const placedByRank = {};
        (rowInfo.cards || []).forEach((c) => {
          placedByRank[c.rank] = c;
        });

        const row = el("div", `sev-ladder-row ${SUIT_COLOR_CLS[suit]}`);
        const suitCell = el("div", `sev-suit-badge ${SUIT_COLOR_CLS[suit]}`);
        suitCell.append(el("span", "sev-suit-sym", SUIT_SYMBOL[suit]));
        row.append(suitCell);

        SEVENS_RANKS.forEach((rk) => {
          const placed = placedByRank[rk];
          const expectedId = `${SEVENS_RANK_LABELS[rk]}${suit}`;
          const isOpenSlot = rowInfo.min_rank === null
            ? (rk === 7 && (!g.is_first_move || suit === "S"))
            : (rk === rowInfo.next_low || rk === rowInfo.next_high);
          const myCanPlayHere = !g.finished && g.can_act && !mustCover && legalSet.has(expectedId);

          if (placed) {
            const cell = el(
              "div",
              `sev-slot is-placed ${SUIT_COLOR_CLS[suit]}${rk === 7 ? " is-center-seven" : ""}`,
            );
            cell.append(
              el("span", "sev-slot-suit", SUIT_SYMBOL[suit]),
              el("span", "sev-slot-rank", placed.rank_label || SEVENS_RANK_LABELS[rk]),
            );
            row.append(cell);
          } else if (myCanPlayHere) {
            const btn = el(
              "button",
              `sev-slot is-playable-end is-my-turn-slot${rk === 7 ? " is-center-seven" : ""}${sevSelectedCard === expectedId ? " is-selected" : ""}`,
            );
            btn.type = "button";
            btn.disabled = busy;
            btn.setAttribute("aria-label", `接龙打出 ${SUIT_NAME[suit]}${SEVENS_RANK_LABELS[rk]}`);
            btn.append(el("span", "sev-slot-rank", SEVENS_RANK_LABELS[rk]));
            btn.addEventListener("click", async () => {
              if (busy) return;
              if (sevSelectedCard === expectedId) {
                getSfx().click?.();
                const res = await sendV20Action({ action: "play", card_id: expectedId }, "接龙出牌失败");
                if (res && res.ok !== false) sevSelectedCard = "";
              } else {
                sevSelectedCard = expectedId;
                getSfx().click?.();
                invalidate("sevens");
                render();
              }
            });
            row.append(btn);
          } else if (isOpenSlot) {
            const slot = el(
              "div",
              `sev-slot is-playable-end${rk === 7 ? " is-center-seven" : ""}`,
            );
            slot.append(el("span", "sev-slot-rank", SEVENS_RANK_LABELS[rk]));
            row.append(slot);
          } else {
            const slot = el("div", `sev-slot is-empty${rk === 7 ? " is-center-seven" : ""}`);
            slot.append(el("span", "sev-slot-dot", rk === 7 ? "7" : "·"));
            row.append(slot);
          }
        });
        ladderGrid.append(row);
      });

      boardBox.append(ladderGrid);
      sh.body.append(boardBox);

      // --- Finished Game Podium & Revealed Covered Cards ---
      if (g.finished) {
        sh.body.append(buildSevensPodium(g));
      }

      // --- Interactive Hand Dock (Gold Play Mode vs Crimson Must-Cover Mode!) ---
      if (!g.finished && viewerSeat) {
        const dock = el(
          "section",
          `v20c1-hand-dock${mustCover && g.can_act ? " is-cover-mode" : ""}`,
        );

        if (mustCover && g.can_act) {
          const coverAlert = el("div", "sev-cover-banner");
          coverAlert.append(
            el("span", "sev-cover-title", "⚠ 无牌可接龙 · 进入暗扣模式"),
            el(
              "span",
              "sev-cover-desc",
              "请选择 1 张手牌背面暗扣（点数即罚分：A=1，J=11，Q=12，K=13，推荐扣低分或已死路径牌）",
            ),
          );
          dock.append(coverAlert);
        }

        const dockHead = el("div", "v20c1-sec-head");
        let handSub = "等待其他玩家行动…";
        if (g.can_act) {
          handSub = mustCover
            ? "点击任意手牌选中后确认暗扣"
            : `金色高亮为当前可接龙手牌（${legalSet.size} 张可选）`;
        }
        dockHead.append(
          el("h3", "v20c1-sec-title", `你的手牌（${myHand.length} 张）`),
          el("span", "v20c1-sec-meta", handSub),
        );
        dock.append(dockHead);

        const fan = el("div", "v20c1-hand-fan");
        myHand.forEach((card) => {
          const isLegal = legalSet.has(card.id);
          const isCov = mustCover && coverableSet.has(card.id);
          const canClick = !busy && g.can_act && (mustCover ? isCov : isLegal);
          const isSel = sevSelectedCard === card.id;

          let tagText = "";
          let tagCls = "";
          if (mustCover && g.can_act) {
            tagText = `+${card.pip_value}分`;
            tagCls = card.pip_value >= 10 ? "is-danger" : "is-muted";
          } else if (isLegal && g.can_act) {
            tagText = "可接";
            tagCls = "is-gold";
          }

          fan.append(
            buildPlayingCardNode(card, {
              interactive: true,
              inFan: true,
              selected: isSel,
              legal: !mustCover && g.can_act && isLegal,
              illegal: !mustCover && g.can_act && !isLegal,
              coverable: mustCover && g.can_act && isCov,
              tagText,
              tagCls,
              disabled: !canClick,
              onClick: async () => {
                if (!canClick) return;
                if (sevSelectedCard === card.id) {
                  getSfx().click?.();
                  const actionName = mustCover ? "cover" : "play";
                  const res = await sendV20Action(
                    { action: actionName, card_id: card.id },
                    mustCover ? "暗扣失败" : "接龙出牌失败",
                  );
                  if (res && res.ok !== false) sevSelectedCard = "";
                } else {
                  sevSelectedCard = card.id;
                  getSfx().click?.();
                  invalidate("sevens");
                  render();
                }
              },
            }),
          );
        });
        dock.append(fan);

        if (g.can_act) {
          const actions = el("div", "v20c1-action-bar");
          const chosenObj = myHand.find((c) => c.id === sevSelectedCard);
          const submitBtn = el(
            "button",
            `v20c1-btn ${mustCover ? "v20c1-btn-danger" : "v20c1-btn-primary"}`,
            mustCover
              ? (chosenObj ? `暗扣 ${chosenObj.label}（+${chosenObj.pip_value} 罚分）` : "请先选择 1 张手牌暗扣")
              : (chosenObj ? `接龙打出 ${chosenObj.label}` : "请先选择可接龙的手牌"),
          );
          submitBtn.type = "button";
          submitBtn.disabled = busy || !chosenObj;
          submitBtn.addEventListener("click", async () => {
            if (!chosenObj) return;
            getSfx().click?.();
            const actionName = mustCover ? "cover" : "play";
            const res = await sendV20Action(
              { action: actionName, card_id: chosenObj.id },
              mustCover ? "暗扣失败" : "接龙出牌失败",
            );
            if (res && res.ok !== false) sevSelectedCard = "";
          });
          actions.append(submitBtn);
          dock.append(actions);
        }

        // Viewer's own private covered cards tray
        const covTray = el("div", "sev-my-covered-tray");
        const covHead = el("div", "v20c1-sec-head");
        covHead.append(
          el("span", "sev-cov-label", `你的暗扣牌堆（仅自己可见 · 共 ${myCovered.length} 张）`),
          el(
            "span",
            `v20c1-pill${Number(g.my_penalty_score || 0) > 0 ? " is-cinnabar" : " is-emerald"}`,
            `累计罚分：${g.my_penalty_score ?? 0}`,
          ),
        );
        covTray.append(covHead);
        if (myCovered.length > 0) {
          const covRow = el("div", "sev-covered-cards-row");
          myCovered.forEach((c) => {
            covRow.append(buildPlayingCardNode(c, { size: "xs", tagText: `${c.pip_value}`, tagCls: "is-danger" }));
          });
          covTray.append(covRow);
        } else {
          covTray.append(el("span", "v20c1-muted", "尚未暗扣任何手牌，冲击零扣牌清手！"));
        }
        dock.append(covTray);

        sh.body.append(dock);
      }
    }

    function buildSevensPodium(g) {
      const box = el("section", "v20c1-podium-box");
      box.append(el("h3", "v20c1-sec-title", "♛ 憋七终局亮牌结算（罚分最低夺冠）"));
      const ranked = [...(g.players || [])].sort(
        (a, b) => Number(a.penalty_score ?? 999) - Number(b.penalty_score ?? 999),
      );
      const medals = ["♛", "②", "③", "④"];
      const grid = el("div", "v20c1-podium-grid");
      ranked.forEach((p, idx) => {
        const isWin = (g.winner_ids || []).includes(p.id) || g.winner === p.id;
        const row = el("div", `v20c1-podium-row is-sevens${isWin ? " is-winner" : ""}`);
        const top = el("div", "v20c1-podium-top-split");
        const left = el("div", "v20c1-podium-main");
        left.append(
          el("span", "v20c1-podium-rank", medals[idx] || String(idx + 1)),
          el("span", "v20c1-podium-name", p.name),
        );
        if (isWin) left.append(el("span", "v20c1-pill is-gold", "最低罚分胜出"));
        if (p.clean_sweep) left.append(el("span", "v20c1-pill is-emerald", `零扣清手 +${p.clean_sweep_bonus || 10}`));

        const detail = el("div", "v20c1-podium-detail");
        detail.append(
          el("span", "v20c1-muted", `暗扣 ${p.covered_count} 张`),
          el(
            "span",
            `v20c1-podium-score${Number(p.penalty_score) === 0 ? " is-pos" : " is-neg"}`,
            `罚分 ${p.penalty_score ?? 0}`,
          ),
        );
        top.append(left, detail);
        row.append(top);

        if (Array.isArray(p.covered_cards) && p.covered_cards.length > 0) {
          const rev = el("div", "sev-covered-cards-row");
          p.covered_cards.forEach((c) => {
            rev.append(buildPlayingCardNode(c, { size: "xs", tagText: `${c.pip_value}`, tagCls: "is-danger" }));
          });
          row.append(rev);
        }
        grid.append(row);
      });
      box.append(grid);
      return box;
    }

    /* ======================================================================
       Lifecycle & Host Entry Points
       ====================================================================== */

    function redrawActiveCanvas() {
      // Card Bundle 1 uses crisp DOM + inline SVG (zero canvases to repaint),
      // so we simply invalidate and sync render on theme/resize switches.
      const t = host?.getRoom?.()?.game_type;
      if (t && V20_CARD1_GAMES.includes(t)) {
        invalidate(t);
        render();
      }
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });

      pdkSelected = new Set();
      pdkTurnSig = "";
      pdkLastBombCount = 0;
      pdkLastMoveSeen = -1;
      pdkBombFlash = null;
      pdkComboFlash = null;

      hrtPassSelected = [];
      hrtPlaySelected = "";
      hrtStateSig = "";
      hrtInitialized = false;
      hrtPrevBroken = false;
      hrtBrokenFlash = false;
      hrtLastMoonKey = "";
      hrtShowLastTrick = false;

      sevSelectedCard = "";
      sevTurnSig = "";

      shell = null;
    }

    function render(roomOverride) {
      const room = (roomOverride && typeof roomOverride === "object") ? roomOverride : host?.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_CARD1_GAMES.includes(t)) {
        stopAllEffects();
        if (stage && stage.dataset.v20Owner === OWNER_KEY) {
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

      if (t === "paodekuai") renderPaodekuai(sh, room);
      else if (t === "hearts") renderHearts(sh, room);
      else if (t === "sevens") renderSevens(sh, room);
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

  window.GameCompanionV20_CARD1 = {
    createModule,
    create: createModule,
  };
})();
