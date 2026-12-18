(() => {
  "use strict";

  /* ========================================================================
     星光游戏台 v0.20.0 — Creative Party Bundle (Constellations XCIII–XCIV)
     Fake Artist (伪装画家) · Starlight Dixit (星穹画语)
     Strict CSP: pure DOM APIs, Canvas 2D rendering, zero dynamic code eval,
     zero raw HTML injection, zero inline element attributes, zero external URLs
     ======================================================================== */

  const V20_PARTY_GAMES = ["fake_artist", "starlight_dixit"];

  const FA_CATEGORIES = [
    { id: "", label: "随机全库 (88题)" },
    { id: "动物", label: "动物" },
    { id: "食物", label: "食物" },
    { id: "交通", label: "交通" },
    { id: "星际", label: "星际" },
    { id: "日常", label: "日常" },
    { id: "自然", label: "自然" },
    { id: "奇幻", label: "奇幻" },
    { id: "建筑", label: "建筑" },
  ];

  const FA_BRUSH_PRESETS = [
    { id: "fine", label: "细笔", width: 2.5 },
    { id: "med", label: "标准", width: 4.0 },
    { id: "bold", label: "粗笔", width: 7.0 },
  ];

  const INK_HEX_TO_IDX = {
    "#e11d48": 0,
    "#2563eb": 1,
    "#059669": 2,
    "#d97706": 3,
    "#7c3aed": 4,
    "#0891b2": 5,
  };

  const GAME_META = {
    fake_artist: {
      title: "伪装画家",
      kicker: "CONSTELLATION XCIII · PICTOR FALSUS",
      subtitle: "3–6 人一笔共画推理 · 揪出不知题词的潜伏画师",
      desc: "每人每轮仅落一笔共同绘制秘密主题！唯有一名伪装画家只知道大类、不知具体题词，全凭临场观察混迹其中。全员画完后秘密投票指认——即便被揪出，伪装画家还有最后一次反猜画题绝地翻盘的机会！",
      min: 3,
      max: 6,
      def: 4,
      counts: [3, 4, 5, 6],
      rules: [
        "【角色分工】每局随机指定 1 名「伪装画家」，仅知大类不知具体题词；其余「真画家」共享同一个秘密画题。",
        "【一笔共画】按顺序每人每轮在共享画布上落一笔连续线条（不可抬笔重连），默认共 2 轮。既要证明自己懂题，又不能画得太直白让伪装画家猜透！",
        "【秘密指认】全员完成作画后，每人投出 1 票指认嫌疑人（不可自投）。",
        "【终极反猜】若伪装画家获得唯一最高票，将触发终极反猜：猜中秘密词则伪装画家绝地翻盘独胜，猜错则真画家阵营获胜；若平票或误投他人，伪装画家直接逃脱获胜！",
      ],
    },
    starlight_dixit: {
      title: "星穹画语",
      kicker: "CONSTELLATION XCIV · FABULA IMAGINUM",
      subtitle: "3–6 人 64 张星象意境牌 · 诗意线索与混淆视听投票",
      desc: "轮流担任讲述者，为手牌中的星象塔罗写下一句半明半暗的诗意线索！其余玩家暗选最贴合的迷惑牌一同洗混展台。只有「有人猜中、又不是全员识破」时讲述者才能拿到高分！",
      min: 3,
      max: 6,
      def: 4,
      counts: [3, 4, 5, 6],
      rules: [
        "【讲述者出题】本轮讲述者从 6 张手牌中暗选 1 张，给出 1 句诗意线索（词语、诗句或意象皆可）。",
        "【暗置迷惑牌】其余玩家根据线索从手牌暗选 1 张最容易混淆视听的牌，与讲述者的真牌匿名洗混展示。",
        "【匿名投票】非讲述者投票寻找讲述者的真牌（不可投自己提交的牌）。",
        "【经典计分】若全员猜中或无人猜中：讲述者 0 分，其余每人 +2 分；若部分人猜中：讲述者与猜中者各 +3 分！此外，任意非讲述者的迷惑牌每诱来 1 票额外 +1 分！",
      ],
    },
  };

  /* ---------- Pure CSP-Safe DOM & Math Helpers ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function round4(n) {
    return Math.round(n * 10000) / 10000;
  }

  function shortName(name, maxLen = 8) {
    const s = String(name || "").trim();
    if (!s) return "星客";
    return s.length > maxLen ? `${s.slice(0, maxLen - 1)}…` : s;
  }

  function inkIdxForPlayer(player, fallbackIdx = 0) {
    const hex = String(player?.color || "").trim().toLowerCase();
    if (Object.prototype.hasOwnProperty.call(INK_HEX_TO_IDX, hex)) {
      return INK_HEX_TO_IDX[hex];
    }
    const seat = Number.isFinite(Number(player?.seat)) ? Number(player.seat) : fallbackIdx;
    return Math.abs(seat) % 6;
  }

  function prepCanvas(canvas, logicalW, logicalH) {
    if (!canvas) return null;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const tw = Math.round(logicalW * dpr);
    const th = Math.round(logicalH * dpr);
    if (canvas.width !== tw || canvas.height !== th) {
      canvas.width = tw;
      canvas.height = th;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return ctx;
  }

  function canvasNormPoint(canvas, event) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    const nx = clamp((event.clientX - rect.left) / rect.width, 0, 1);
    const ny = clamp((event.clientY - rect.top) / rect.height, 0, 1);
    return [round4(nx), round4(ny)];
  }

  function computeStrokeLength(points) {
    if (!Array.isArray(points) || points.length < 2) return 0;
    let total = 0;
    for (let i = 1; i < points.length; i += 1) {
      total += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    }
    return total;
  }

  function prepareStrokePoints(rawPoints, maxPoints = 240) {
    if (!Array.isArray(rawPoints) || rawPoints.length < 2) return [];
    const limit = clamp(Math.floor(Number(maxPoints) || 240), 2, 240);
    let picked = rawPoints;
    if (rawPoints.length > limit) {
      picked = [];
      const step = (rawPoints.length - 1) / (limit - 1);
      for (let i = 0; i < limit; i += 1) {
        const idx = i === limit - 1 ? rawPoints.length - 1 : Math.round(i * step);
        picked.push(rawPoints[idx]);
      }
    }
    return picked.map((pt) => [
      round4(clamp(Number(pt[0]) || 0, 0, 1)),
      round4(clamp(Number(pt[1]) || 0, 0, 1)),
    ]);
  }

  function hashString(str) {
    const s = String(str || "dixit_01");
    let h = 2166136261 >>> 0;
    for (let i = 0; i < s.length; i += 1) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function makeSeededRng(seed) {
    let state = (seed >>> 0) || 1;
    return () => {
      state = (state + 0x6d2b79f5) >>> 0;
      let t = Math.imul(state ^ (state >>> 15), 1 | state);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function hexToRgba(hex, alpha) {
    const raw = String(hex || "#f8fafc").replace("#", "").trim();
    let r = 248;
    let g = 250;
    let b = 252;
    if (raw.length === 3) {
      r = parseInt(raw[0] + raw[0], 16) || 0;
      g = parseInt(raw[1] + raw[1], 16) || 0;
      b = parseInt(raw[2] + raw[2], 16) || 0;
    } else if (raw.length >= 6) {
      r = parseInt(raw.slice(0, 2), 16) || 0;
      g = parseInt(raw.slice(2, 4), 16) || 0;
      b = parseInt(raw.slice(4, 6), 16) || 0;
    }
    return `rgba(${r}, ${g}, ${b}, ${clamp(alpha, 0, 1)})`;
  }

  function drawStarPath(ctx, cx, cy, outerR, innerR, points = 4, rot = -Math.PI / 2) {
    ctx.beginPath();
    const total = points * 2;
    for (let i = 0; i < total; i += 1) {
      const r = i % 2 === 0 ? outerR : innerR;
      const a = rot + (i * Math.PI) / points;
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
  }

  function drawRoundedRectPath(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  /* ========================================================================
     Procedural Starlight Tarot Card Art Engine (64 Distinct Cards)
     Supports ALL 10 sky_moods & ALL 30 motif kinds from starlight_dixit.py
     ======================================================================== */

  function paintSkyMood(ctx, w, h, palette, mood, rng) {
    const p0 = palette[0] || "#0f172a";
    const p1 = palette[1] || "#312e81";
    const p2 = palette[2] || "#fde68a";

    // Base deep sky gradient
    const sky = ctx.createLinearGradient(0, 0, w * 0.25, h);
    sky.addColorStop(0, p0);
    sky.addColorStop(0.56, p1);
    sky.addColorStop(1, p0);
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    // Subtle atmospheric radial warmth
    const amb = ctx.createRadialGradient(w * 0.5, h * 0.36, 4, w * 0.5, h * 0.42, h * 0.62);
    amb.addColorStop(0, hexToRgba(p2, 0.22));
    amb.addColorStop(0.55, hexToRgba(p1, 0.14));
    amb.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = amb;
    ctx.fillRect(0, 0, w, h);

    if (mood === "starfall") {
      // Cascading meteor streaks
      for (let i = 0; i < 9; i += 1) {
        const sx = w * (0.14 + rng() * 0.8);
        const sy = h * (0.06 + rng() * 0.52);
        const len = w * (0.16 + rng() * 0.22);
        const ex = sx - len * 0.85;
        const ey = sy + len * 0.65;
        const mg = ctx.createLinearGradient(sx, sy, ex, ey);
        mg.addColorStop(0, hexToRgba(p2, 0.88));
        mg.addColorStop(0.35, hexToRgba("#ffffff", 0.45));
        mg.addColorStop(1, "rgba(255,255,255,0)");
        ctx.strokeStyle = mg;
        ctx.lineWidth = 1.1 + rng() * 1.4;
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.lineTo(ex, ey);
        ctx.stroke();
        ctx.fillStyle = hexToRgba("#ffffff", 0.9);
        ctx.beginPath();
        ctx.arc(sx, sy, 1.6, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (mood === "aurora") {
      // Sinuous polar light curtains
      const ribbons = [
        { y: h * 0.24, col: p2, amp: h * 0.08 },
        { y: h * 0.34, col: "#67e8f9", amp: h * 0.09 },
        { y: h * 0.18, col: "#a7f3d0", amp: h * 0.06 },
      ];
      ribbons.forEach((rb, idx) => {
        ctx.save();
        const grad = ctx.createLinearGradient(0, rb.y - rb.amp * 1.6, 0, rb.y + rb.amp * 1.8);
        grad.addColorStop(0, "rgba(255,255,255,0)");
        grad.addColorStop(0.45, hexToRgba(rb.col, 0.30));
        grad.addColorStop(0.85, hexToRgba(p1, 0.12));
        grad.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.moveTo(-10, rb.y);
        for (let x = 0; x <= w + 10; x += w / 16) {
          const wave = Math.sin((x / w) * Math.PI * 2.2 + idx * 1.5 + rng() * 0.4) * rb.amp;
          ctx.lineTo(x, rb.y + wave);
        }
        ctx.lineTo(w + 10, rb.y + rb.amp * 2.1);
        ctx.lineTo(-10, rb.y + rb.amp * 2.1);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      });
    } else if (mood === "eclipse") {
      // Dramatic solar corona & astrolabe rings
      const cx = w * 0.5;
      const cy = h * 0.34;
      const r = w * 0.21;
      const corona = ctx.createRadialGradient(cx, cy, r * 0.75, cx, cy, r * 2.4);
      corona.addColorStop(0, hexToRgba(p2, 0.72));
      corona.addColorStop(0.35, hexToRgba(p2, 0.24));
      corona.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = corona;
      ctx.beginPath();
      ctx.arc(cx, cy, r * 2.4, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = hexToRgba(p2, 0.32);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(cx, cy, r * 1.48, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([3, 5]);
      ctx.beginPath();
      ctx.arc(cx, cy, r * 1.85, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.fillStyle = hexToRgba(p0, 0.88);
      ctx.beginPath();
      ctx.arc(cx, cy, r * 0.88, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = hexToRgba(p2, 0.86);
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(cx, cy, r * 0.9, 0, Math.PI * 2);
      ctx.stroke();
    } else if (mood === "twilight") {
      // Layered velvet horizon dusk & silhouette hills
      const dusk = ctx.createLinearGradient(0, h * 0.48, 0, h);
      dusk.addColorStop(0, "rgba(0,0,0,0)");
      dusk.addColorStop(0.55, hexToRgba(p2, 0.26));
      dusk.addColorStop(1, hexToRgba(p0, 0.92));
      ctx.fillStyle = dusk;
      ctx.fillRect(0, h * 0.48, w, h * 0.52);

      for (let layer = 0; layer < 2; layer += 1) {
        const baseY = h * (0.76 + layer * 0.08);
        ctx.fillStyle = hexToRgba(p0, 0.42 + layer * 0.28);
        ctx.beginPath();
        ctx.moveTo(0, h);
        ctx.lineTo(0, baseY);
        ctx.bezierCurveTo(
          w * 0.3,
          baseY - h * (0.06 - layer * 0.02),
          w * 0.65,
          baseY + h * 0.04,
          w,
          baseY - h * 0.03,
        );
        ctx.lineTo(w, h);
        ctx.closePath();
        ctx.fill();
      }
    } else if (mood === "nebula") {
      // Billowing cosmic dust clouds
      for (let i = 0; i < 6; i += 1) {
        const nx = w * (0.15 + rng() * 0.7);
        const ny = h * (0.18 + rng() * 0.62);
        const nr = w * (0.26 + rng() * 0.24);
        const ng = ctx.createRadialGradient(nx, ny, 2, nx, ny, nr);
        const col = i % 2 === 0 ? p2 : p1;
        ng.addColorStop(0, hexToRgba(col, 0.30));
        ng.addColorStop(0.55, hexToRgba(col, 0.10));
        ng.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = ng;
        ctx.beginPath();
        ctx.arc(nx, ny, nr, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (mood === "moonmist") {
      // Drifting silver mist waves & soft moonlight orbs
      for (let i = 0; i < 4; i += 1) {
        const my = h * (0.64 + i * 0.085);
        const mg = ctx.createLinearGradient(0, my - 18, 0, my + 24);
        mg.addColorStop(0, "rgba(255,255,255,0)");
        mg.addColorStop(0.5, hexToRgba(p2, 0.16 - i * 0.02));
        mg.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = mg;
        ctx.beginPath();
        ctx.moveTo(0, my);
        ctx.quadraticCurveTo(w * 0.35, my - 14, w * 0.65, my + 10);
        ctx.quadraticCurveTo(w * 0.85, my + 16, w, my - 4);
        ctx.lineTo(w, my + 26);
        ctx.lineTo(0, my + 26);
        ctx.closePath();
        ctx.fill();
      }
      for (let b = 0; b < 8; b += 1) {
        const bx = w * (0.12 + rng() * 0.76);
        const by = h * (0.14 + rng() * 0.7);
        const br = 6 + rng() * 14;
        const bg = ctx.createRadialGradient(bx, by, 1, bx, by, br);
        bg.addColorStop(0, hexToRgba(p2, 0.24));
        bg.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = bg;
        ctx.beginPath();
        ctx.arc(bx, by, br, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (mood === "dawn" || mood === "golden_hour") {
      // Rising sunbeams & luminous horizon glow
      const sx = w * (mood === "dawn" ? 0.5 : 0.48);
      const sy = h * (mood === "dawn" ? 0.86 : 0.78);
      const sun = ctx.createRadialGradient(sx, sy, 6, sx, sy, w * 0.9);
      sun.addColorStop(0, hexToRgba(p2, 0.55));
      sun.addColorStop(0.45, hexToRgba(p2, 0.18));
      sun.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = sun;
      ctx.fillRect(0, 0, w, h);

      ctx.save();
      for (let rIdx = 0; rIdx < 7; rIdx += 1) {
        const ang = -Math.PI * 0.9 + (rIdx / 6) * Math.PI * 0.8;
        ctx.fillStyle = hexToRgba(p2, 0.08);
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.lineTo(sx + Math.cos(ang - 0.06) * h * 1.1, sy + Math.sin(ang - 0.06) * h * 1.1);
        ctx.lineTo(sx + Math.cos(ang + 0.06) * h * 1.1, sy + Math.sin(ang + 0.06) * h * 1.1);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    } else if (mood === "midnight_sea") {
      // Shimmering starry ocean horizon
      const seaY = h * 0.66;
      const seaGrad = ctx.createLinearGradient(0, seaY, 0, h);
      seaGrad.addColorStop(0, hexToRgba(p1, 0.85));
      seaGrad.addColorStop(0.35, hexToRgba(p0, 0.92));
      seaGrad.addColorStop(1, "#030712");
      ctx.fillStyle = seaGrad;
      ctx.fillRect(0, seaY, w, h - seaY);

      ctx.strokeStyle = hexToRgba(p2, 0.42);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, seaY);
      ctx.lineTo(w, seaY);
      ctx.stroke();

      for (let i = 0; i < 16; i += 1) {
        const ry = seaY + 5 + i * ((h - seaY - 12) / 16);
        const rw = w * (0.16 + rng() * 0.32) * (1 - i * 0.03);
        const rx = w * (0.5 + (rng() - 0.5) * 0.48);
        ctx.strokeStyle = hexToRgba(p2, 0.34 - i * 0.015);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(rx - rw * 0.5, ry);
        ctx.lineTo(rx + rw * 0.5, ry);
        ctx.stroke();
      }
    } else if (mood === "violet_dream") {
      // Concentric astral dream rings & amethyst bokeh
      const cx = w * 0.5;
      const cy = h * 0.46;
      for (let k = 1; k <= 4; k += 1) {
        ctx.strokeStyle = hexToRgba(p2, 0.20 - k * 0.03);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(cx, cy, w * (0.14 * k), 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let b = 0; b < 10; b += 1) {
        const bx = w * (0.1 + rng() * 0.8);
        const by = h * (0.1 + rng() * 0.78);
        const br = 4 + rng() * 11;
        ctx.fillStyle = hexToRgba(p2, 0.12 + rng() * 0.14);
        ctx.beginPath();
        ctx.arc(bx, by, br, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Crisp multi-depth starfield + delicate constellation threads
    const stars = [];
    for (let i = 0; i < 42; i += 1) {
      const sx = w * (0.06 + rng() * 0.88);
      const sy = h * (0.06 + rng() * 0.84);
      const sr = 0.6 + rng() * 1.5;
      const sa = 0.35 + rng() * 0.62;
      stars.push([sx, sy]);
      ctx.fillStyle = i % 5 === 0 ? hexToRgba(p2, sa) : hexToRgba("#ffffff", sa);
      if (sr > 1.75) {
        drawStarPath(ctx, sx, sy, sr * 2.2, sr * 0.55, 4);
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.arc(sx, sy, sr, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.strokeStyle = hexToRgba(p2, 0.13);
    ctx.lineWidth = 0.7;
    for (let c = 0; c < 4; c += 1) {
      const a = stars[c * 3];
      const b = stars[c * 3 + 1];
      if (a && b && Math.hypot(a[0] - b[0], a[1] - b[1]) < w * 0.38) {
        ctx.beginPath();
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
        ctx.stroke();
      }
    }
  }

  function paintDixitMotif(ctx, motif, w, h, palette) {
    const kind = String(motif?.kind || "crescent_moon");
    const cx = clamp(Number(motif?.x ?? 0.5), 0.05, 0.95) * w;
    const cy = clamp(Number(motif?.y ?? 0.5), 0.05, 0.95) * h;
    const sc = clamp(Number(motif?.scale ?? 1.0), 0.35, 1.8);
    const rot = ((Number(motif?.rotation ?? 0) || 0) * Math.PI) / 180;
    const tint = String(motif?.tint || palette[2] || "#fde68a");
    const accent = palette[2] || "#fde68a";
    const baseR = w * 0.19 * sc;

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot);

    // Subtle soft aura glow behind motif
    const halo = ctx.createRadialGradient(0, 0, baseR * 0.1, 0, 0, baseR * 1.45);
    halo.addColorStop(0, hexToRgba(tint, 0.28));
    halo.addColorStop(0.6, hexToRgba(tint, 0.08));
    halo.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(0, 0, baseR * 1.45, 0, Math.PI * 2);
    ctx.fill();

    const r = baseR;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    switch (kind) {
      case "crescent_moon": {
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.84, 0.35, Math.PI * 2 - 0.35);
        ctx.arc(r * 0.32, -r * 0.08, r * 0.68, Math.PI * 2 - 0.58, 0.58, true);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = hexToRgba("#ffffff", 0.75);
        ctx.lineWidth = Math.max(1, r * 0.04);
        ctx.stroke();
        // Hanging thread & 4-point star
        ctx.strokeStyle = hexToRgba(tint, 0.65);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(r * 0.55, -r * 0.45);
        ctx.lineTo(r * 0.55, r * 0.12);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        drawStarPath(ctx, r * 0.55, r * 0.24, r * 0.22, r * 0.06, 4);
        ctx.fill();
        break;
      }

      case "hourglass": {
        // Ornate brass caps
        ctx.fillStyle = tint;
        drawRoundedRectPath(ctx, -r * 0.58, -r * 0.92, r * 1.16, r * 0.14, 4);
        ctx.fill();
        drawRoundedRectPath(ctx, -r * 0.58, r * 0.78, r * 1.16, r * 0.14, 4);
        ctx.fill();
        // Side pillars
        ctx.strokeStyle = hexToRgba(tint, 0.82);
        ctx.lineWidth = Math.max(1.5, r * 0.06);
        ctx.beginPath();
        ctx.moveTo(-r * 0.46, -r * 0.78);
        ctx.lineTo(-r * 0.46, r * 0.78);
        ctx.moveTo(r * 0.46, -r * 0.78);
        ctx.lineTo(r * 0.46, r * 0.78);
        ctx.stroke();
        // Glass bulbs
        ctx.fillStyle = hexToRgba("#e0f2fe", 0.22);
        ctx.strokeStyle = hexToRgba("#ffffff", 0.78);
        ctx.lineWidth = Math.max(1.3, r * 0.045);
        ctx.beginPath();
        ctx.moveTo(-r * 0.4, -r * 0.76);
        ctx.bezierCurveTo(-r * 0.4, -r * 0.18, -r * 0.06, -r * 0.08, -r * 0.05, 0);
        ctx.bezierCurveTo(-r * 0.06, r * 0.08, -r * 0.4, r * 0.18, -r * 0.4, r * 0.76);
        ctx.lineTo(r * 0.4, r * 0.76);
        ctx.bezierCurveTo(r * 0.4, r * 0.18, r * 0.06, r * 0.08, r * 0.05, 0);
        ctx.bezierCurveTo(r * 0.06, -r * 0.08, r * 0.4, -r * 0.18, r * 0.4, -r * 0.76);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        // Golden sand upper & lower & falling stream
        ctx.fillStyle = hexToRgba(tint, 0.88);
        ctx.beginPath();
        ctx.moveTo(-r * 0.26, -r * 0.42);
        ctx.lineTo(r * 0.26, -r * 0.42);
        ctx.lineTo(0, -r * 0.06);
        ctx.closePath();
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-r * 0.34, r * 0.74);
        ctx.quadraticCurveTo(0, r * 0.24, r * 0.34, r * 0.74);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = "#fffbeb";
        ctx.lineWidth = Math.max(1.2, r * 0.04);
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.04);
        ctx.lineTo(0, r * 0.46);
        ctx.stroke();
        break;
      }

      case "paper_boat": {
        // Origami folded sails & hull facets
        ctx.fillStyle = hexToRgba(tint, 0.92);
        ctx.beginPath();
        ctx.moveTo(-r * 0.95, r * 0.12);
        ctx.lineTo(r * 0.95, r * 0.12);
        ctx.lineTo(r * 0.56, r * 0.52);
        ctx.lineTo(-r * 0.56, r * 0.52);
        ctx.closePath();
        ctx.fill();
        // Shaded lower facet
        ctx.fillStyle = hexToRgba(palette[1] || "#1e3a8a", 0.35);
        ctx.beginPath();
        ctx.moveTo(0, r * 0.12);
        ctx.lineTo(r * 0.95, r * 0.12);
        ctx.lineTo(r * 0.56, r * 0.52);
        ctx.lineTo(0, r * 0.52);
        ctx.closePath();
        ctx.fill();
        // Center origami sail peak
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.64);
        ctx.lineTo(r * 0.44, r * 0.12);
        ctx.lineTo(-r * 0.44, r * 0.12);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = hexToRgba(tint, 0.55);
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.64);
        ctx.lineTo(r * 0.44, r * 0.12);
        ctx.lineTo(0, r * 0.12);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = hexToRgba("#ffffff", 0.72);
        ctx.lineWidth = 1.1;
        ctx.stroke();
        // Glowing wake ripples
        ctx.strokeStyle = hexToRgba(accent, 0.6);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.arc(0, r * 0.56, r * 0.78, 0.12, Math.PI - 0.12);
        ctx.stroke();
        break;
      }

      case "lighthouse": {
        // Sweeping twin light beams
        const bL = ctx.createLinearGradient(0, -r * 0.62, -r * 1.55, -r * 0.95);
        bL.addColorStop(0, hexToRgba(accent, 0.68));
        bL.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = bL;
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.64);
        ctx.lineTo(-r * 1.55, -r * 1.05);
        ctx.lineTo(-r * 1.55, -r * 0.35);
        ctx.closePath();
        ctx.fill();

        const bR = ctx.createLinearGradient(0, -r * 0.62, r * 1.55, -r * 0.95);
        bR.addColorStop(0, hexToRgba(accent, 0.68));
        bR.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = bR;
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.64);
        ctx.lineTo(r * 1.55, -r * 1.05);
        ctx.lineTo(r * 1.55, -r * 0.35);
        ctx.closePath();
        ctx.fill();

        // Tower body
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.moveTo(-r * 0.22, -r * 0.44);
        ctx.lineTo(r * 0.22, -r * 0.44);
        ctx.lineTo(r * 0.38, r * 0.84);
        ctx.lineTo(-r * 0.38, r * 0.84);
        ctx.closePath();
        ctx.fill();
        // Horizontal architectural bands
        ctx.fillStyle = hexToRgba(palette[1] || "#312e81", 0.58);
        ctx.fillRect(-r * 0.28, -r * 0.14, r * 0.56, r * 0.18);
        ctx.fillRect(-r * 0.33, r * 0.26, r * 0.66, r * 0.2);
        // Gallery & cupola dome
        ctx.fillStyle = accent;
        ctx.fillRect(-r * 0.30, -r * 0.50, r * 0.60, r * 0.08);
        ctx.fillStyle = "#fffbeb";
        ctx.fillRect(-r * 0.18, -r * 0.74, r * 0.36, r * 0.24);
        ctx.fillStyle = hexToRgba(palette[0] || "#111827", 0.9);
        ctx.beginPath();
        ctx.arc(0, -r * 0.74, r * 0.22, Math.PI, 0);
        ctx.closePath();
        ctx.fill();
        break;
      }

      case "floating_whale": {
        const wg = ctx.createLinearGradient(-r, -r * 0.4, r, r * 0.5);
        wg.addColorStop(0, tint);
        wg.addColorStop(0.65, hexToRgba(palette[1] || "#1d4ed8", 0.9));
        wg.addColorStop(1, hexToRgba(tint, 0.78));
        ctx.fillStyle = wg;
        ctx.beginPath();
        ctx.moveTo(-r * 0.92, r * 0.08);
        ctx.bezierCurveTo(-r * 0.86, -r * 0.56, r * 0.16, -r * 0.58, r * 0.64, -r * 0.05);
        ctx.lineTo(r * 1.05, -r * 0.32);
        ctx.quadraticCurveTo(r * 0.86, r * 0.04, r * 1.06, r * 0.32);
        ctx.lineTo(r * 0.62, r * 0.14);
        ctx.bezierCurveTo(r * 0.14, r * 0.46, -r * 0.72, r * 0.48, -r * 0.92, r * 0.08);
        ctx.closePath();
        ctx.fill();
        // Luminous belly grooves
        ctx.strokeStyle = hexToRgba("#ffffff", 0.45);
        ctx.lineWidth = 1;
        for (let i = 0; i < 3; i += 1) {
          ctx.beginPath();
          ctx.moveTo(-r * 0.68, r * (0.14 + i * 0.07));
          ctx.quadraticCurveTo(-r * 0.2, r * (0.28 + i * 0.06), r * 0.18, r * (0.18 + i * 0.04));
          ctx.stroke();
        }
        // Constellation dots along back
        const pts = [[-0.45, -0.18], [-0.15, -0.26], [0.16, -0.16], [0.42, -0.02]];
        ctx.strokeStyle = hexToRgba(accent, 0.7);
        ctx.lineWidth = 0.9;
        ctx.beginPath();
        pts.forEach((p, idx) => {
          if (idx === 0) ctx.moveTo(p[0] * r, p[1] * r);
          else ctx.lineTo(p[0] * r, p[1] * r);
        });
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        pts.forEach((p) => {
          ctx.beginPath();
          ctx.arc(p[0] * r, p[1] * r, 2.2, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "shattered_mirror": {
        // Baroque oval mirror frame
        ctx.fillStyle = hexToRgba(tint, 0.24);
        ctx.strokeStyle = accent;
        ctx.lineWidth = Math.max(2.2, r * 0.08);
        ctx.beginPath();
        ctx.ellipse(0, 0, r * 0.68, r * 0.92, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        // Reflective sheen
        const mg = ctx.createLinearGradient(-r * 0.5, -r * 0.7, r * 0.5, r * 0.7);
        mg.addColorStop(0, hexToRgba("#ffffff", 0.48));
        mg.addColorStop(0.45, hexToRgba(tint, 0.12));
        mg.addColorStop(1, hexToRgba("#ffffff", 0.32));
        ctx.fillStyle = mg;
        ctx.beginPath();
        ctx.ellipse(0, 0, r * 0.58, r * 0.82, 0, 0, Math.PI * 2);
        ctx.fill();
        // Radiant crack web
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.25;
        const crackRays = [
          [-0.42, -0.58], [0.36, -0.62], [0.54, 0.12],
          [0.24, 0.74], [-0.46, 0.48], [-0.54, -0.08],
        ];
        crackRays.forEach(([ex, ey]) => {
          ctx.beginPath();
          ctx.moveTo(-r * 0.06, -r * 0.04);
          ctx.lineTo(ex * r * 0.52, ey * r * 0.45);
          ctx.lineTo(ex * r, ey * r);
          ctx.stroke();
        });
        // Detached floating shards
        ctx.fillStyle = hexToRgba("#ffffff", 0.76);
        const shards = [
          [[0.74, -0.52], [0.94, -0.64], [0.84, -0.34]],
          [[-0.86, 0.24], [-0.66, 0.14], [-0.74, 0.44]],
          [[0.68, 0.56], [0.88, 0.48], [0.78, 0.76]],
        ];
        shards.forEach((tri) => {
          ctx.beginPath();
          ctx.moveTo(tri[0][0] * r, tri[0][1] * r);
          ctx.lineTo(tri[1][0] * r, tri[1][1] * r);
          ctx.lineTo(tri[2][0] * r, tri[2][1] * r);
          ctx.closePath();
          ctx.fill();
        });
        break;
      }

      case "clockwork_bird": {
        // Sweeping mechanical wing
        ctx.fillStyle = hexToRgba(tint, 0.86);
        ctx.beginPath();
        ctx.moveTo(-r * 0.1, -r * 0.08);
        ctx.quadraticCurveTo(-r * 0.86, -r * 0.86, -r * 0.96, -r * 0.24);
        ctx.quadraticCurveTo(-r * 0.54, -r * 0.02, -r * 0.12, r * 0.16);
        ctx.closePath();
        ctx.fill();
        // Songbird body & head
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.ellipse(0, r * 0.12, r * 0.52, r * 0.34, -0.18, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(r * 0.46, -r * 0.12, r * 0.22, 0, Math.PI * 2);
        ctx.fill();
        // Brass beak & tail plumes
        ctx.fillStyle = accent;
        ctx.beginPath();
        ctx.moveTo(r * 0.64, -r * 0.16);
        ctx.lineTo(r * 0.92, -r * 0.08);
        ctx.lineTo(r * 0.64, -r * 0.02);
        ctx.closePath();
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-r * 0.48, r * 0.2);
        ctx.lineTo(-r * 0.94, r * 0.52);
        ctx.lineTo(-r * 0.74, r * 0.62);
        ctx.lineTo(-r * 0.34, r * 0.32);
        ctx.closePath();
        ctx.fill();
        // Exposed interlocking brass gears on chest
        ctx.strokeStyle = accent;
        ctx.lineWidth = Math.max(1.4, r * 0.055);
        ctx.beginPath();
        ctx.arc(-r * 0.04, r * 0.14, r * 0.18, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(r * 0.22, r * 0.06, r * 0.11, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(r * 0.50, -r * 0.15, r * 0.045, 0, Math.PI * 2);
        ctx.fill();
        break;
      }

      case "stairway_to_stars": {
        // Floating perspective ascending luminous steps
        const steps = 9;
        for (let i = 0; i < steps; i += 1) {
          const t = i / (steps - 1);
          const sw = r * (1.28 - t * 0.84);
          const sh = r * (0.14 - t * 0.055);
          const sy = r * (0.86 - t * 1.66);
          const sx = Math.sin(t * 2.4) * r * 0.26 - sw * 0.5;
          ctx.fillStyle = hexToRgba(tint, 0.34 + t * 0.58);
          drawRoundedRectPath(ctx, sx, sy, sw, sh, 2);
          ctx.fill();
          ctx.strokeStyle = hexToRgba("#ffffff", 0.55);
          ctx.lineWidth = 0.9;
          ctx.stroke();
        }
        ctx.fillStyle = "#ffffff";
        drawStarPath(ctx, 0, -r * 0.94, r * 0.24, r * 0.06, 4);
        ctx.fill();
        break;
      }

      case "lantern_tree": {
        // Gnarled trunk & sweeping branches
        ctx.strokeStyle = hexToRgba(palette[0] || "#14281d", 0.92);
        ctx.lineWidth = Math.max(3.5, r * 0.18);
        ctx.beginPath();
        ctx.moveTo(0, r * 0.92);
        ctx.quadraticCurveTo(-r * 0.08, r * 0.34, 0, -r * 0.12);
        ctx.stroke();
        ctx.strokeStyle = hexToRgba(tint, 0.45);
        ctx.lineWidth = Math.max(1.5, r * 0.06);
        const branches = [
          [0, -r * 0.06, -r * 0.72, -r * 0.44],
          [0, -r * 0.12, r * 0.74, -r * 0.38],
          [0, -r * 0.18, -r * 0.32, -r * 0.78],
          [0, -r * 0.18, r * 0.36, -r * 0.74],
        ];
        branches.forEach(([x0, y0, x1, y1]) => {
          ctx.beginPath();
          ctx.moveTo(x0, y0);
          ctx.quadraticCurveTo((x0 + x1) * 0.5, y0 - r * 0.22, x1, y1);
          ctx.stroke();
        });
        // Soft starry canopy cloud
        ctx.fillStyle = hexToRgba(palette[1] || "#1e463a", 0.62);
        const puffs = [[0, -0.52, 0.52], [-0.48, -0.34, 0.38], [0.50, -0.32, 0.38]];
        puffs.forEach(([px, py, pr]) => {
          ctx.beginPath();
          ctx.arc(px * r, py * r, pr * r, 0, Math.PI * 2);
          ctx.fill();
        });
        // Hanging warm glowing lanterns
        const lanterns = [[-0.64, -0.22], [-0.26, -0.52], [0.22, -0.44], [0.64, -0.18], [0, -0.14]];
        lanterns.forEach(([lx, ly]) => {
          const x = lx * r;
          const y = ly * r;
          ctx.strokeStyle = hexToRgba(tint, 0.65);
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          ctx.moveTo(x, y - r * 0.16);
          ctx.lineTo(x, y);
          ctx.stroke();
          const lg = ctx.createRadialGradient(x, y + r * 0.06, 1, x, y + r * 0.06, r * 0.24);
          lg.addColorStop(0, "#fffbeb");
          lg.addColorStop(0.4, hexToRgba(tint, 0.75));
          lg.addColorStop(1, "rgba(0,0,0,0)");
          ctx.fillStyle = lg;
          ctx.beginPath();
          ctx.arc(x, y + r * 0.06, r * 0.24, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = "#fffbeb";
          ctx.beginPath();
          ctx.ellipse(x, y + r * 0.06, r * 0.065, r * 0.09, 0, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "crystal_key": {
        // Ornate starlight skeleton key
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(2.2, r * 0.09);
        ctx.beginPath();
        ctx.arc(-r * 0.54, 0, r * 0.34, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = hexToRgba("#ffffff", 0.35);
        drawStarPath(ctx, -r * 0.54, 0, r * 0.24, r * 0.08, 4);
        ctx.fill();
        // Shaft
        ctx.beginPath();
        ctx.moveTo(-r * 0.20, 0);
        ctx.lineTo(r * 0.86, 0);
        ctx.stroke();
        // Filigree bit teeth
        ctx.beginPath();
        ctx.moveTo(r * 0.50, 0);
        ctx.lineTo(r * 0.50, r * 0.30);
        ctx.moveTo(r * 0.74, 0);
        ctx.lineTo(r * 0.74, r * 0.36);
        ctx.lineTo(r * 0.60, r * 0.36);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        drawStarPath(ctx, r * 0.86, 0, r * 0.16, r * 0.05, 4);
        ctx.fill();
        break;
      }

      case "cat_on_comet": {
        // Sweeping comet tail
        const tg = ctx.createLinearGradient(r * 0.3, -r * 0.1, -r * 1.15, r * 0.65);
        tg.addColorStop(0, hexToRgba(tint, 0.85));
        tg.addColorStop(0.5, hexToRgba(accent, 0.36));
        tg.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = tg;
        ctx.beginPath();
        ctx.moveTo(r * 0.36, -r * 0.18);
        ctx.quadraticCurveTo(-r * 0.3, r * 0.02, -r * 1.12, r * 0.52);
        ctx.lineTo(-r * 0.84, r * 0.72);
        ctx.quadraticCurveTo(-r * 0.12, r * 0.36, r * 0.44, r * 0.24);
        ctx.closePath();
        ctx.fill();
        // Glowing comet orb
        ctx.fillStyle = "#fff7ed";
        ctx.beginPath();
        ctx.arc(r * 0.34, r * 0.04, r * 0.24, 0, Math.PI * 2);
        ctx.fill();
        // Perched silhouette/lit cat
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.ellipse(r * 0.04, -r * 0.14, r * 0.24, r * 0.20, -0.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(r * 0.24, -r * 0.38, r * 0.16, 0, Math.PI * 2);
        ctx.fill();
        // Pointed cat ears
        ctx.beginPath();
        ctx.moveTo(r * 0.14, -r * 0.48);
        ctx.lineTo(r * 0.12, -r * 0.66);
        ctx.lineTo(r * 0.26, -r * 0.52);
        ctx.moveTo(r * 0.26, -r * 0.52);
        ctx.lineTo(r * 0.38, -r * 0.64);
        ctx.lineTo(r * 0.38, -r * 0.46);
        ctx.fill();
        // Curled cat tail
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(2.2, r * 0.08);
        ctx.beginPath();
        ctx.moveTo(-r * 0.18, -r * 0.12);
        ctx.bezierCurveTo(-r * 0.54, -r * 0.28, -r * 0.46, -r * 0.64, -r * 0.24, -r * 0.54);
        ctx.stroke();
        break;
      }

      case "music_box": {
        // Open antique box base & raised lid
        ctx.fillStyle = hexToRgba(palette[1] || "#7e22ce", 0.85);
        ctx.strokeStyle = tint;
        ctx.lineWidth = 1.6;
        drawRoundedRectPath(ctx, -r * 0.66, r * 0.08, r * 1.32, r * 0.62, 5);
        ctx.fill();
        ctx.stroke();
        // Raised lid
        ctx.fillStyle = hexToRgba(tint, 0.28);
        ctx.beginPath();
        ctx.moveTo(-r * 0.66, r * 0.08);
        ctx.lineTo(-r * 0.46, -r * 0.48);
        ctx.lineTo(r * 0.46, -r * 0.48);
        ctx.lineTo(r * 0.66, r * 0.08);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        // Golden clasp & star emblem inside
        ctx.fillStyle = accent;
        ctx.fillRect(-r * 0.12, r * 0.28, r * 0.24, r * 0.14);
        drawStarPath(ctx, 0, -r * 0.14, r * 0.2, r * 0.07, 5);
        ctx.fill();
        // Floating glowing musical notes
        const notes = [[-0.32, -0.74], [0.28, -0.84], [0.56, -0.46]];
        ctx.strokeStyle = "#ffffff";
        ctx.fillStyle = "#ffffff";
        ctx.lineWidth = 1.2;
        notes.forEach(([nx, ny]) => {
          const x = nx * r;
          const y = ny * r;
          ctx.beginPath();
          ctx.ellipse(x, y, r * 0.07, r * 0.05, -0.35, 0, Math.PI * 2);
          ctx.fill();
          ctx.beginPath();
          ctx.moveTo(x + r * 0.06, y);
          ctx.lineTo(x + r * 0.06, y - r * 0.24);
          ctx.lineTo(x + r * 0.18, y - r * 0.18);
          ctx.stroke();
        });
        break;
      }

      case "star_compass": {
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(1.8, r * 0.06);
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.86, 0, Math.PI * 2);
        ctx.stroke();
        ctx.strokeStyle = hexToRgba(tint, 0.55);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.68, 0, Math.PI * 2);
        ctx.stroke();
        // 8-point faceted compass rose
        ctx.fillStyle = hexToRgba(tint, 0.42);
        drawStarPath(ctx, 0, 0, r * 0.64, r * 0.18, 4, -Math.PI / 4);
        ctx.fill();
        ctx.fillStyle = tint;
        drawStarPath(ctx, 0, 0, r * 0.92, r * 0.22, 4, -Math.PI / 2);
        ctx.fill();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.12, 0, Math.PI * 2);
        ctx.fill();
        break;
      }

      case "glass_bottle": {
        // Translucent apothecary drift bottle
        ctx.fillStyle = hexToRgba(tint, 0.22);
        ctx.strokeStyle = hexToRgba("#ffffff", 0.78);
        ctx.lineWidth = Math.max(1.6, r * 0.05);
        ctx.beginPath();
        ctx.moveTo(-r * 0.18, -r * 0.82);
        ctx.lineTo(-r * 0.18, -r * 0.44);
        ctx.bezierCurveTo(-r * 0.56, -r * 0.30, -r * 0.56, r * 0.56, -r * 0.42, r * 0.82);
        ctx.quadraticCurveTo(0, r * 0.96, r * 0.42, r * 0.82);
        ctx.bezierCurveTo(r * 0.56, r * 0.56, r * 0.56, -r * 0.30, r * 0.18, -r * 0.44);
        ctx.lineTo(r * 0.18, -r * 0.82);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        // Cork stopper
        ctx.fillStyle = "#d97706";
        drawRoundedRectPath(ctx, -r * 0.16, -r * 0.96, r * 0.32, r * 0.18, 3);
        ctx.fill();
        // Swirling luminous stardust inside
        ctx.strokeStyle = hexToRgba(accent, 0.8);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.arc(0, r * 0.22, r * 0.26, 0.4, Math.PI * 1.7);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        drawStarPath(ctx, 0, r * 0.18, r * 0.16, r * 0.05, 4);
        ctx.fill();
        break;
      }

      case "floating_island": {
        // Inverted craggy stone sky island
        const ig = ctx.createLinearGradient(0, -r * 0.2, 0, r * 0.9);
        ig.addColorStop(0, hexToRgba(palette[1] || "#312e81", 0.92));
        ig.addColorStop(1, hexToRgba(palette[0] || "#0f172a", 0.95));
        ctx.fillStyle = ig;
        ctx.beginPath();
        ctx.moveTo(-r * 0.96, -r * 0.08);
        ctx.lineTo(r * 0.96, -r * 0.08);
        ctx.lineTo(r * 0.52, r * 0.44);
        ctx.lineTo(r * 0.14, r * 0.88);
        ctx.lineTo(-r * 0.28, r * 0.54);
        ctx.lineTo(-r * 0.68, r * 0.36);
        ctx.closePath();
        ctx.fill();
        // Luminous grassy / crystal crest
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.ellipse(0, -r * 0.10, r * 0.96, r * 0.22, 0, 0, Math.PI * 2);
        ctx.fill();
        // Cascading waterfall ribbon
        ctx.fillStyle = hexToRgba("#bae6fd", 0.65);
        ctx.fillRect(r * 0.14, r * 0.04, r * 0.14, r * 0.86);
        // Floating orbit stones
        ctx.fillStyle = hexToRgba(tint, 0.65);
        ctx.beginPath();
        ctx.arc(-r * 0.78, r * 0.58, r * 0.09, 0, Math.PI * 2);
        ctx.arc(r * 0.68, r * 0.64, r * 0.07, 0, Math.PI * 2);
        ctx.fill();
        break;
      }

      case "origami_crane": {
        // Sculpted folded paper crane facets
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.moveTo(-r * 0.18, r * 0.12);
        ctx.lineTo(-r * 0.92, -r * 0.56);
        ctx.lineTo(r * 0.22, -r * 0.06);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.moveTo(0, r * 0.18);
        ctx.lineTo(r * 0.92, -r * 0.44);
        ctx.lineTo(r * 0.22, r * 0.16);
        ctx.closePath();
        ctx.fill();
        // Body diamond & neck/tail
        ctx.fillStyle = hexToRgba(tint, 0.78);
        ctx.beginPath();
        ctx.moveTo(-r * 0.42, r * 0.12);
        ctx.lineTo(0, -r * 0.12);
        ctx.lineTo(r * 0.42, r * 0.16);
        ctx.lineTo(0, r * 0.42);
        ctx.closePath();
        ctx.fill();
        // Slender neck & beak
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = Math.max(2, r * 0.075);
        ctx.beginPath();
        ctx.moveTo(r * 0.34, r * 0.12);
        ctx.lineTo(r * 0.62, -r * 0.32);
        ctx.lineTo(r * 0.78, -r * 0.24);
        ctx.moveTo(-r * 0.34, r * 0.12);
        ctx.lineTo(-r * 0.66, -r * 0.24);
        ctx.stroke();
        break;
      }

      case "umbrella_rain": {
        // Slanting starlight rain streaks
        ctx.strokeStyle = hexToRgba("#bae6fd", 0.55);
        ctx.lineWidth = 1;
        for (let i = -3; i <= 3; i += 1) {
          const rx = i * r * 0.28;
          ctx.beginPath();
          ctx.moveTo(rx + r * 0.12, -r * 0.96);
          ctx.lineTo(rx - r * 0.08, -r * 0.52);
          ctx.stroke();
        }
        // Ribbed dome canopy
        ctx.fillStyle = hexToRgba(tint, 0.86);
        ctx.beginPath();
        ctx.arc(0, -r * 0.04, r * 0.82, Math.PI, 0);
        ctx.quadraticCurveTo(r * 0.42, -r * 0.18, 0, -r * 0.04);
        ctx.quadraticCurveTo(-r * 0.42, -r * 0.18, -r * 0.82, -r * 0.04);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = hexToRgba("#ffffff", 0.65);
        ctx.lineWidth = 1.1;
        ctx.stroke();
        // J-hook handle
        ctx.strokeStyle = accent;
        ctx.lineWidth = Math.max(2, r * 0.07);
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.92);
        ctx.lineTo(0, r * 0.68);
        ctx.arc(-r * 0.14, r * 0.68, r * 0.14, 0, Math.PI);
        ctx.stroke();
        break;
      }

      case "pocket_watch": {
        // Crown & top ring
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(2, r * 0.07);
        ctx.beginPath();
        ctx.arc(0, -r * 0.86, r * 0.16, 0, Math.PI * 2);
        ctx.stroke();
        // Watch casing & ivory dial
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.72, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#fffbeb";
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.58, 0, Math.PI * 2);
        ctx.fill();
        // Tick marks & clock hands
        ctx.strokeStyle = "#1e293b";
        ctx.lineWidth = 1.1;
        for (let t = 0; t < 12; t += 1) {
          const a = (t * Math.PI) / 6;
          ctx.beginPath();
          ctx.moveTo(Math.cos(a) * r * 0.46, Math.sin(a) * r * 0.46);
          ctx.lineTo(Math.cos(a) * r * 0.54, Math.sin(a) * r * 0.54);
          ctx.stroke();
        }
        ctx.lineWidth = Math.max(1.8, r * 0.06);
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(-r * 0.22, -r * 0.28);
        ctx.moveTo(0, 0);
        ctx.lineTo(r * 0.34, -r * 0.14);
        ctx.stroke();
        break;
      }

      case "dream_door": {
        // Spilling radiant light wedge
        const lg = ctx.createLinearGradient(0, -r * 0.2, 0, r * 1.15);
        lg.addColorStop(0, hexToRgba("#fffbeb", 0.72));
        lg.addColorStop(0.6, hexToRgba(tint, 0.26));
        lg.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = lg;
        ctx.beginPath();
        ctx.moveTo(-r * 0.42, r * 0.78);
        ctx.lineTo(r * 0.42, r * 0.78);
        ctx.lineTo(r * 0.92, r * 1.18);
        ctx.lineTo(-r * 0.92, r * 1.18);
        ctx.closePath();
        ctx.fill();
        // Arched portal frame filled with blazing light
        ctx.fillStyle = "#fffbeb";
        ctx.beginPath();
        ctx.arc(0, -r * 0.26, r * 0.46, Math.PI, 0);
        ctx.lineTo(r * 0.46, r * 0.78);
        ctx.lineTo(-r * 0.46, r * 0.78);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(2.4, r * 0.08);
        ctx.stroke();
        // Half-open dark door panel
        ctx.fillStyle = hexToRgba(palette[0] || "#1e1b4b", 0.88);
        ctx.beginPath();
        ctx.moveTo(-r * 0.44, -r * 0.34);
        ctx.lineTo(-r * 0.06, -r * 0.22);
        ctx.lineTo(-r * 0.06, r * 0.86);
        ctx.lineTo(-r * 0.44, r * 0.78);
        ctx.closePath();
        ctx.fill();
        break;
      }

      case "prism_tower": {
        // Spectral refraction rays
        const rayCols = ["#f472b6", "#fde047", "#38bdf8"];
        rayCols.forEach((col, i) => {
          ctx.strokeStyle = hexToRgba(col, 0.42);
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(0, -r * 0.42);
          ctx.lineTo(r * 1.1, r * (-0.52 + i * 0.26));
          ctx.stroke();
        });
        // Faceted crystalline spire
        ctx.fillStyle = hexToRgba(tint, 0.82);
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.96);
        ctx.lineTo(-r * 0.44, r * 0.84);
        ctx.lineTo(0, r * 0.96);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = hexToRgba("#ffffff", 0.56);
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.96);
        ctx.lineTo(r * 0.44, r * 0.84);
        ctx.lineTo(0, r * 0.96);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.96);
        ctx.lineTo(0, r * 0.96);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        drawStarPath(ctx, 0, -r * 0.96, r * 0.22, r * 0.06, 4);
        ctx.fill();
        break;
      }

      case "astral_fox": {
        // Seated luminous fox + sweeping glowing tail
        ctx.fillStyle = tint;
        // Fluffy curved tail
        ctx.beginPath();
        ctx.moveTo(-r * 0.14, r * 0.56);
        ctx.bezierCurveTo(-r * 0.98, r * 0.62, -r * 0.96, -r * 0.26, -r * 0.42, -r * 0.18);
        ctx.bezierCurveTo(-r * 0.64, r * 0.14, -r * 0.36, r * 0.34, 0, r * 0.46);
        ctx.closePath();
        ctx.fill();
        // Body
        ctx.beginPath();
        ctx.moveTo(-r * 0.12, r * 0.64);
        ctx.quadraticCurveTo(r * 0.04, -r * 0.16, r * 0.22, -r * 0.18);
        ctx.quadraticCurveTo(r * 0.50, r * 0.18, r * 0.44, r * 0.64);
        ctx.closePath();
        ctx.fill();
        // Fox head & pointed ears
        ctx.beginPath();
        ctx.moveTo(r * 0.02, -r * 0.34);
        ctx.lineTo(r * 0.12, -r * 0.72);
        ctx.lineTo(r * 0.26, -r * 0.46);
        ctx.lineTo(r * 0.42, -r * 0.70);
        ctx.lineTo(r * 0.46, -r * 0.34);
        ctx.lineTo(r * 0.58, -r * 0.18);
        ctx.lineTo(r * 0.22, -r * 0.14);
        ctx.closePath();
        ctx.fill();
        // White tail tip & glowing eye
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(-r * 0.54, -r * 0.12, r * 0.11, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(r * 0.34, -r * 0.32, r * 0.04, 0, Math.PI * 2);
        ctx.fill();
        break;
      }

      case "celestial_harp": {
        // Art Nouveau golden concert harp frame
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(2.6, r * 0.09);
        ctx.beginPath();
        ctx.moveTo(-r * 0.42, r * 0.82);
        ctx.lineTo(-r * 0.42, -r * 0.74);
        ctx.bezierCurveTo(-r * 0.08, -r * 0.92, r * 0.22, -r * 0.38, r * 0.56, -r * 0.52);
        ctx.bezierCurveTo(r * 0.44, r * 0.18, r * 0.14, r * 0.62, -r * 0.42, r * 0.82);
        ctx.stroke();
        // Shimmering vertical strings
        ctx.strokeStyle = hexToRgba("#ffffff", 0.74);
        ctx.lineWidth = 1;
        for (let s = 1; s <= 6; s += 1) {
          const sx = -r * 0.38 + s * r * 0.13;
          const topY = -r * (0.64 - s * 0.03);
          const botY = r * (0.72 - s * 0.14);
          ctx.beginPath();
          ctx.moveTo(sx, topY);
          ctx.lineTo(sx, botY);
          ctx.stroke();
        }
        break;
      }

      case "snow_globe": {
        // Ornate pedestal
        ctx.fillStyle = hexToRgba(palette[1] || "#0369a1", 0.92);
        ctx.strokeStyle = accent;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(-r * 0.48, r * 0.56);
        ctx.lineTo(r * 0.48, r * 0.56);
        ctx.lineTo(r * 0.60, r * 0.88);
        ctx.lineTo(-r * 0.60, r * 0.88);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        // Glass dome
        ctx.fillStyle = hexToRgba(tint, 0.20);
        ctx.strokeStyle = hexToRgba("#ffffff", 0.78);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(0, -r * 0.06, r * 0.72, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        // Miniature snowy hill & star pines inside
        ctx.fillStyle = hexToRgba("#ffffff", 0.84);
        ctx.beginPath();
        ctx.arc(0, -r * 0.06, r * 0.68, 0.35, Math.PI - 0.35);
        ctx.closePath();
        ctx.fill();
        // Specular highlight arc
        ctx.strokeStyle = hexToRgba("#ffffff", 0.68);
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(0, -r * 0.06, r * 0.58, -2.5, -1.7);
        ctx.stroke();
        // Falling snowflakes
        ctx.fillStyle = "#ffffff";
        [[-0.28, -0.32], [0.22, -0.40], [0.02, -0.18], [-0.34, 0.04], [0.30, -0.06]].forEach(([fx, fy]) => {
          ctx.beginPath();
          ctx.arc(fx * r, fy * r, 2, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "constellation_deer": {
        // Noble stag silhouette
        ctx.fillStyle = hexToRgba(tint, 0.86);
        ctx.beginPath();
        ctx.ellipse(-r * 0.10, r * 0.22, r * 0.44, r * 0.22, -0.1, 0, Math.PI * 2);
        ctx.fill();
        // Neck & head
        ctx.beginPath();
        ctx.moveTo(r * 0.16, r * 0.12);
        ctx.lineTo(r * 0.32, -r * 0.32);
        ctx.lineTo(r * 0.54, -r * 0.26);
        ctx.lineTo(r * 0.38, -r * 0.12);
        ctx.lineTo(r * 0.30, r * 0.24);
        ctx.closePath();
        ctx.fill();
        // Slender legs
        ctx.strokeStyle = tint;
        ctx.lineWidth = Math.max(2, r * 0.07);
        ctx.beginPath();
        ctx.moveTo(-r * 0.40, r * 0.34);
        ctx.lineTo(-r * 0.50, r * 0.84);
        ctx.moveTo(-r * 0.22, r * 0.36);
        ctx.lineTo(-r * 0.18, r * 0.84);
        ctx.moveTo(r * 0.18, r * 0.34);
        ctx.lineTo(r * 0.16, r * 0.84);
        ctx.moveTo(r * 0.28, r * 0.30);
        ctx.lineTo(r * 0.46, r * 0.82);
        ctx.stroke();
        // Luminous constellation antlers
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(r * 0.30, -r * 0.34);
        ctx.lineTo(r * 0.16, -r * 0.78);
        ctx.lineTo(r * 0.02, -r * 0.92);
        ctx.moveTo(r * 0.22, -r * 0.62);
        ctx.lineTo(r * 0.42, -r * 0.84);
        ctx.moveTo(r * 0.36, -r * 0.36);
        ctx.lineTo(r * 0.56, -r * 0.72);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        [[0.02, -0.92], [0.42, -0.84], [0.56, -0.72], [0.16, -0.78]].forEach(([ax, ay]) => {
          ctx.beginPath();
          ctx.arc(ax * r, ay * r, 2.4, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "vintage_train": {
        // Headlamp cone
        const hl = ctx.createLinearGradient(r * 0.72, 0, r * 1.55, r * 0.1);
        hl.addColorStop(0, hexToRgba(accent, 0.72));
        hl.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = hl;
        ctx.beginPath();
        ctx.moveTo(r * 0.72, -r * 0.04);
        ctx.lineTo(r * 1.55, -r * 0.34);
        ctx.lineTo(r * 1.55, r * 0.34);
        ctx.closePath();
        ctx.fill();
        // Billowing starry steam clouds
        ctx.fillStyle = hexToRgba("#ffffff", 0.32);
        [[0.26, -0.66, 0.18], [-0.04, -0.78, 0.22], [-0.42, -0.74, 0.20]].forEach(([sx, sy, sr]) => {
          ctx.beginPath();
          ctx.arc(sx * r, sy * r, sr * r, 0, Math.PI * 2);
          ctx.fill();
        });
        // Cab & boiler
        ctx.fillStyle = hexToRgba(palette[1] || "#3730a3", 0.92);
        ctx.strokeStyle = tint;
        ctx.lineWidth = 1.5;
        drawRoundedRectPath(ctx, -r * 0.78, -r * 0.36, r * 0.56, r * 0.68, 4);
        ctx.fill();
        ctx.stroke();
        drawRoundedRectPath(ctx, -r * 0.22, -r * 0.14, r * 0.92, r * 0.46, 5);
        ctx.fill();
        ctx.stroke();
        // Smokestack
        ctx.fillStyle = tint;
        ctx.fillRect(r * 0.32, -r * 0.46, r * 0.18, r * 0.32);
        // Glowing window & brass wheels
        ctx.fillStyle = "#fffbeb";
        ctx.fillRect(-r * 0.64, -r * 0.22, r * 0.26, r * 0.22);
        ctx.strokeStyle = tint;
        ctx.lineWidth = 2;
        [-0.56, -0.06, 0.42].forEach((wx) => {
          ctx.beginPath();
          ctx.arc(wx * r, r * 0.44, r * 0.16, 0, Math.PI * 2);
          ctx.stroke();
        });
        break;
      }

      case "hot_air_balloon": {
        // Striped gore-paneled balloon envelope
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.arc(0, -r * 0.22, r * 0.64, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-r * 0.54, r * 0.08);
        ctx.lineTo(-r * 0.20, r * 0.42);
        ctx.lineTo(r * 0.20, r * 0.42);
        ctx.lineTo(r * 0.54, r * 0.08);
        ctx.closePath();
        ctx.fill();
        // Decorative vertical stripes
        ctx.strokeStyle = hexToRgba("#ffffff", 0.62);
        ctx.lineWidth = 1.3;
        ctx.beginPath();
        ctx.ellipse(0, -r * 0.14, r * 0.28, r * 0.66, 0, 0, Math.PI * 2);
        ctx.stroke();
        // Rigging & basket
        ctx.strokeStyle = hexToRgba(accent, 0.8);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(-r * 0.16, r * 0.42);
        ctx.lineTo(-r * 0.14, r * 0.64);
        ctx.moveTo(r * 0.16, r * 0.42);
        ctx.lineTo(r * 0.14, r * 0.64);
        ctx.stroke();
        ctx.fillStyle = accent;
        drawRoundedRectPath(ctx, -r * 0.20, r * 0.64, r * 0.40, r * 0.24, 3);
        ctx.fill();
        break;
      }

      case "book_wings": {
        // Fanned winged pages soaring left & right
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.moveTo(0, r * 0.22);
        ctx.bezierCurveTo(-r * 0.34, -r * 0.36, -r * 0.92, -r * 0.42, -r * 0.98, r * 0.08);
        ctx.bezierCurveTo(-r * 0.64, r * 0.06, -r * 0.30, r * 0.28, 0, r * 0.42);
        ctx.closePath();
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(0, r * 0.22);
        ctx.bezierCurveTo(r * 0.34, -r * 0.36, r * 0.92, -r * 0.42, r * 0.98, r * 0.08);
        ctx.bezierCurveTo(r * 0.64, r * 0.06, r * 0.30, r * 0.28, 0, r * 0.42);
        ctx.closePath();
        ctx.fill();
        // Secondary feather page arc
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.3;
        ctx.beginPath();
        ctx.moveTo(0, r * 0.26);
        ctx.quadraticCurveTo(-r * 0.56, -r * 0.46, -r * 0.88, -r * 0.22);
        ctx.moveTo(0, r * 0.26);
        ctx.quadraticCurveTo(r * 0.56, -r * 0.46, r * 0.88, -r * 0.22);
        ctx.stroke();
        // Rising golden motes from spine
        ctx.fillStyle = accent;
        drawStarPath(ctx, 0, -r * 0.42, r * 0.16, r * 0.05, 4);
        ctx.fill();
        break;
      }

      case "crystal_rose": {
        // Slender stem & leaves
        ctx.strokeStyle = "#6ee7b7";
        ctx.lineWidth = Math.max(1.8, r * 0.065);
        ctx.beginPath();
        ctx.moveTo(0, -r * 0.02);
        ctx.quadraticCurveTo(r * 0.10, r * 0.44, -r * 0.06, r * 0.88);
        ctx.stroke();
        ctx.fillStyle = hexToRgba("#6ee7b7", 0.72);
        ctx.beginPath();
        ctx.ellipse(-r * 0.22, r * 0.46, r * 0.22, r * 0.09, -0.5, 0, Math.PI * 2);
        ctx.fill();
        // Layered faceted crystal rose blossom
        ctx.fillStyle = hexToRgba(tint, 0.85);
        ctx.beginPath();
        ctx.arc(0, -r * 0.26, r * 0.42, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = hexToRgba("#ffffff", 0.45);
        ctx.beginPath();
        ctx.arc(-r * 0.10, -r * 0.34, r * 0.24, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = "#fff1f2";
        ctx.lineWidth = 1.3;
        ctx.beginPath();
        ctx.arc(0, -r * 0.26, r * 0.26, 0.2, Math.PI * 1.65);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(0, -r * 0.26, r * 0.13, 0.8, Math.PI * 2.1);
        ctx.stroke();
        break;
      }

      case "tea_cup_galaxy": {
        // Porcelain saucer
        ctx.fillStyle = hexToRgba("#ffffff", 0.75);
        ctx.beginPath();
        ctx.ellipse(0, r * 0.56, r * 0.84, r * 0.16, 0, 0, Math.PI * 2);
        ctx.fill();
        // Teacup bowl & ear handle
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = Math.max(2, r * 0.07);
        ctx.beginPath();
        ctx.arc(r * 0.54, r * 0.16, r * 0.20, -Math.PI * 0.5, Math.PI * 0.5);
        ctx.stroke();
        ctx.fillStyle = hexToRgba(palette[1] || "#4f46e5", 0.86);
        ctx.beginPath();
        ctx.moveTo(-r * 0.58, -r * 0.04);
        ctx.bezierCurveTo(-r * 0.54, r * 0.56, r * 0.54, r * 0.56, r * 0.58, -r * 0.04);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.4;
        ctx.stroke();
        // Swirling galaxy inside rim + rising starry steam
        ctx.fillStyle = hexToRgba(tint, 0.88);
        ctx.beginPath();
        ctx.ellipse(0, -r * 0.04, r * 0.56, r * 0.16, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = hexToRgba("#ffffff", 0.75);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(-r * 0.12, -r * 0.24);
        ctx.bezierCurveTo(-r * 0.34, -r * 0.52, r * 0.26, -r * 0.62, r * 0.08, -r * 0.90);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        drawStarPath(ctx, r * 0.10, -r * 0.56, r * 0.14, r * 0.04, 4);
        ctx.fill();
        break;
      }

      case "spiral_shell": {
        // Pearlescent nautilus shell spiral
        ctx.fillStyle = hexToRgba(tint, 0.88);
        ctx.beginPath();
        ctx.arc(0, 0, r * 0.72, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = Math.max(1.6, r * 0.055);
        ctx.beginPath();
        for (let i = 0; i <= 42; i += 1) {
          const t = i / 42;
          const a = t * Math.PI * 4.4;
          const sr = r * 0.72 * t;
          const px = Math.cos(a) * sr;
          const py = Math.sin(a) * sr;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
        // Echo sound-wave ripples
        ctx.strokeStyle = hexToRgba(accent, 0.55);
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.arc(r * 0.36, 0, r * 0.56, -0.7, 0.7);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(r * 0.36, 0, r * 0.76, -0.6, 0.6);
        ctx.stroke();
        break;
      }

      default: {
        ctx.fillStyle = tint;
        drawStarPath(ctx, 0, 0, r * 0.76, r * 0.24, 5);
        ctx.fill();
        break;
      }
    }

    ctx.restore();
  }

  function paintTarotFiligreeFrame(ctx, w, h, palette) {
    const gold = palette[2] || "#f5d896";
    // Subtle dark inner vignette for depth
    const vig = ctx.createRadialGradient(w * 0.5, h * 0.48, w * 0.35, w * 0.5, h * 0.5, h * 0.72);
    vig.addColorStop(0, "rgba(0,0,0,0)");
    vig.addColorStop(1, "rgba(4,6,18,0.46)");
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, w, h);

    // Outer double champagne-brass hairline frame
    const pad = Math.max(7, w * 0.036);
    ctx.strokeStyle = hexToRgba(gold, 0.68);
    ctx.lineWidth = 1.4;
    drawRoundedRectPath(ctx, pad, pad, w - pad * 2, h - pad * 2, 7);
    ctx.stroke();

    const pad2 = pad + 4.5;
    ctx.strokeStyle = hexToRgba(gold, 0.34);
    ctx.lineWidth = 0.85;
    drawRoundedRectPath(ctx, pad2, pad2, w - pad2 * 2, h - pad2 * 2, 4);
    ctx.stroke();

    // Subtle Art Nouveau top celestial arch
    ctx.strokeStyle = hexToRgba(gold, 0.42);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(w * 0.5, pad2 + w * 0.38, w * 0.38, Math.PI * 1.12, Math.PI * 1.88);
    ctx.stroke();

    // Four corner star medallions
    const corners = [
      [pad2 + 6, pad2 + 6],
      [w - pad2 - 6, pad2 + 6],
      [pad2 + 6, h - pad2 - 6],
      [w - pad2 - 6, h - pad2 - 6],
    ];
    ctx.fillStyle = hexToRgba(gold, 0.82);
    corners.forEach(([cx, cy]) => {
      drawStarPath(ctx, cx, cy, 4.2, 1.3, 4);
      ctx.fill();
    });
  }

  function renderDixitCardToCanvas(canvas, card, logicalW, logicalH) {
    const ctx = prepCanvas(canvas, logicalW, logicalH);
    if (!ctx || !card) return;
    const palette = Array.isArray(card.palette) && card.palette.length >= 3
      ? card.palette
      : ["#0f172a", "#312e81", "#fde68a"];
    const mood = String(card.sky_mood || "starfall");
    const rng = makeSeededRng(hashString(card.id || card.title || "dixit"));

    ctx.clearRect(0, 0, logicalW, logicalH);
    paintSkyMood(ctx, logicalW, logicalH, palette, mood, rng);
    const motifs = Array.isArray(card.motifs) ? card.motifs : [];
    motifs.forEach((m) => paintDixitMotif(ctx, m, logicalW, logicalH, palette));
    paintTarotFiligreeFrame(ctx, logicalW, logicalH, palette);
  }

  const MOOD_POETIC_PHRASES = {
    starfall: ["坠落的星尘替夜空写下句点", "许愿要在流星熄灭之前"],
    aurora: ["极光拂过无人抵达的边境", "彩色的沉默在头顶缓缓流动"],
    eclipse: ["光与影重合的那三分钟", "最亮的光环藏在最深的暗里"],
    twilight: ["黄昏把心事拉得很长很长", "天色将暗未暗时最适合怀念"],
    nebula: ["把整片温柔揉进旋转的星雾", "遥远的回声在深空里泛起微光"],
    moonmist: ["月色漫过薄雾，脚步也变轻了", "半梦半醒之间的温柔停留"],
    dawn: ["第一缕微光敲开了静止的梦", "告别昨夜，向着亮处出发"],
    golden_hour: ["夕阳余温里藏着迟来的约定", "金色的时间总让人舍不得翻页"],
    midnight_sea: ["午夜的潮声记住了所有秘密", "在深蓝的海面漂向不知名的彼岸"],
    violet_dream: ["紫色的梦境没有指南针", "醒来以后仍记得那抹微甜的幻影"],
  };

  function generatePoeticInspiration(card, salt = 0) {
    if (!card) return "星光落在安静的角落里";
    const tags = Array.isArray(card.tags) ? card.tags : [];
    const mood = String(card.sky_mood || "starfall");
    const moodLines = MOOD_POETIC_PHRASES[mood] || MOOD_POETIC_PHRASES.starfall;
    const t0 = tags[0] || "星辰";
    const t1 = tags[1] || "梦境";
    const t2 = tags[2] || "温柔";
    const t3 = tags[3] || "微光";

    const pool = [
      `关于「${t0}」与「${t1}」的一场轻声告别`,
      `把${t2}折进夜色，留给懂得${t0}的人`,
      moodLines[0],
      `在${t1}的尽头，听见${t3}悄悄发芽`,
      `并非逃离，只是奔向更远的${t0}`,
      moodLines[1] || moodLines[0],
      `半是${t2}，半是说不出口的${t3}`,
      `如果${t1}有形状，大概就是此刻的安静`,
    ];
    return pool[Math.abs(Number(salt) || 0) % pool.length];
  }

  /* ========================================================================
     Module Factory
     ======================================================================== */

  function createModule(host) {
    let busy = false;
    let rafId = 0;
    let celebratedKey = "";
    let shell = null;
    let rulesOpen = false;

    const lobbyOpts = {
      fake_artist: { fill_ai: true, target_players: 4, draw_rounds: 2, category: "" },
      starlight_dixit: { fill_ai: true, target_players: 4, target_score: 20, max_rounds: 6 },
    };

    const renderKeys = {
      fake_artist: "",
      starlight_dixit: "",
    };

    // --- Fake Artist local state ---
    const FA_W = 720;
    const FA_H = 480;
    let faWordHidden = false;
    let faBrushWidth = 4.0;
    let faDraftPoints = [];
    let faIsPointerDown = false;
    let faActivePointerId = null;
    let faTurnSig = "";
    let faHighlightPlayerId = "";
    let faShowReference = false;
    let faReplay = null; // { startedAt, durationPerStroke }
    let faLastStrokeCount = 0;
    let faLastPhase = "";
    let faMatchRoomId = "";
    let faPulseStrokeId = 0;
    let faPulseUntil = 0;
    let faGuessDraft = "";
    let faGuessTurnSig = "";

    // --- Starlight Dixit local state ---
    const DIXIT_BITMAP_W = 260;
    const DIXIT_BITMAP_H = 364;
    const dixitBitmapCache = new Map();
    let dxSelectedHandCardId = "";
    let dxSelectedVoteCardId = "";
    let dxClueDraft = "";
    let dxInspireCount = 0;
    let dxTurnSig = "";
    let dxZoomCard = null; // full card visual dict for lightbox
    let keydownAttached = false;

    function getSfx() {
      return host?.soundFX || host?.SoundFX || {};
    }

    function playSound(name) {
      if (typeof host?.playSfx === "function") {
        try {
          host.playSfx(name);
          return;
        } catch {
          // fallback below
        }
      }
      const sfx = getSfx();
      if (typeof sfx?.[name] === "function") sfx[name]();
    }

    function getTheme() {
      if (typeof host?.getTheme === "function") return host.getTheme();
      if (typeof host?.isDarkTheme === "function") return host.isDarkTheme() ? "dark" : "light";
      return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
    }

    function isLite() {
      return Boolean(typeof host?.isLiteEffects === "function" ? host.isLiteEffects() : false);
    }

    function invalidate(gameType) {
      if (gameType && Object.prototype.hasOwnProperty.call(renderKeys, gameType)) {
        renderKeys[gameType] = "";
      }
    }

    function getStartPayload(gameType) {
      if (!V20_PARTY_GAMES.includes(gameType)) return {};
      const raw = lobbyOpts[gameType];
      const opts = {
        fill_ai: Boolean(raw.fill_ai),
        target_players: Number(raw.target_players),
      };
      if (gameType === "fake_artist") {
        opts.draw_rounds = clamp(Number(raw.draw_rounds) || 2, 1, 3);
        if (raw.category) opts.category = String(raw.category);
      } else if (gameType === "starlight_dixit") {
        opts.target_score = clamp(Number(raw.target_score) || 20, 6, 50);
        opts.max_rounds = clamp(Number(raw.max_rounds) || 6, 1, 12);
      }
      return { ...opts, options: opts };
    }

    /* ---------- Network Helpers (host.postV20Action primary) ---------- */

    async function sendAction(payload, errPrefix = "操作失败") {
      if (busy) return null;
      busy = true;
      const curType = host.getRoom?.()?.game_type;
      if (curType) invalidate(curType);
      render();
      try {
        if (typeof host?.postV20Action === "function") {
          const data = await host.postV20Action(payload);
          if (data?.room && typeof host.setRoom === "function") {
            host.setRoom(data.room);
          }
          if (typeof host.requestRender === "function") host.requestRender();
          else if (typeof host.render === "function") host.render();
          return data;
        }
        const token = host.getVisitorToken?.();
        if (!token) {
          host.showToast?.("尚未获取访客身份，请稍候重试");
          return null;
        }
        const data = await host.request("POST", "v20/action", {
          visitor_token: token,
          ...payload,
        });
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
        return data;
      } catch (err) {
        host.showToast?.(err?.message || errPrefix);
        return null;
      } finally {
        busy = false;
        const t = host.getRoom?.()?.game_type;
        if (t) invalidate(t);
        render();
      }
    }

    async function startMatch(gameType) {
      if (busy) return;
      const token = host.getVisitorToken?.();
      if (!token) {
        host.showToast?.("尚未获取访客身份，请稍候重试");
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
        playSound("chime");
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast?.(err?.message || "开启对局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function rematchMatch(gameType) {
      if (busy) return;
      const token = host.getVisitorToken?.();
      if (!token) return;
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "rematch", {
          visitor_token: token,
        });
        playSound("chime");
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast?.(err?.message || "再来一局失败");
      } finally {
        busy = false;
        invalidate(gameType);
        render();
      }
    }

    async function claimSeatFromLobby(gameType) {
      if (busy) return;
      const room = host.getRoom?.();
      if (!room || room.is_player) return;
      if (!room.admin_room && !room.player_confirmed) {
        host.showToast?.("请先在群聊/私聊中发送绑定令牌以确认身份");
        return;
      }
      busy = true;
      invalidate(gameType);
      render();
      try {
        const data = await host.request("POST", "claim", {
          visitor_token: host.getVisitorToken?.(),
        });
        playSound("chime");
        host.showToast?.("已成功入座玩家席！");
        if (data?.room) {
          host.setRoom?.(data.room);
          host.render?.();
        } else if (typeof host.loadState === "function") {
          await host.loadState();
        }
      } catch (err) {
        host.showToast?.(err?.message || "入座失败");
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
      const myId = g.viewer_id || host.getMySeatId?.() || "";
      const won = Boolean(myId && wids.includes(myId));
      if (won) {
        host.celebrate?.("victory");
        playSound("win");
      } else {
        playSound("chime");
      }
    }

    /* ---------- Global Keyboard Escape Handler (Lightbox / Rules) ---------- */

    function handleWindowKeydown(ev) {
      if (ev.key === "Escape" && dxZoomCard) {
        dxZoomCard = null;
        detachKeydown();
        invalidate("starlight_dixit");
        render();
      }
    }

    function attachKeydown() {
      if (keydownAttached) return;
      window.addEventListener("keydown", handleWindowKeydown);
      keydownAttached = true;
    }

    function detachKeydown() {
      if (!keydownAttached) return;
      window.removeEventListener("keydown", handleWindowKeydown);
      keydownAttached = false;
    }

    /* ---------- Dixit Bitmap Cache ---------- */

    function getDixitCardBitmap(card) {
      const id = String(card?.id || card?.title || "");
      if (id && dixitBitmapCache.has(id)) {
        return dixitBitmapCache.get(id);
      }
      const off = document.createElement("canvas");
      off.width = DIXIT_BITMAP_W;
      off.height = DIXIT_BITMAP_H;
      const ctx = off.getContext("2d");
      if (ctx) {
        const palette = Array.isArray(card?.palette) && card.palette.length >= 3
          ? card.palette
          : ["#0f172a", "#312e81", "#fde68a"];
        const mood = String(card?.sky_mood || "starfall");
        const rng = makeSeededRng(hashString(id || "dixit"));
        paintSkyMood(ctx, DIXIT_BITMAP_W, DIXIT_BITMAP_H, palette, mood, rng);
        const motifs = Array.isArray(card?.motifs) ? card.motifs : [];
        motifs.forEach((m) => paintDixitMotif(ctx, m, DIXIT_BITMAP_W, DIXIT_BITMAP_H, palette));
        paintTarotFiligreeFrame(ctx, DIXIT_BITMAP_W, DIXIT_BITMAP_H, palette);
      }
      if (id) {
        if (dixitBitmapCache.size >= 80) dixitBitmapCache.clear();
        dixitBitmapCache.set(id, off);
      }
      return off;
    }

    function buildDixitCanvasNode(card, clsName, logicalW = 190, logicalH = 266) {
      const cv = el("canvas", clsName);
      cv.width = logicalW;
      cv.height = logicalH;
      const ctx = cv.getContext("2d");
      if (ctx && card) {
        const bmp = getDixitCardBitmap(card);
        ctx.drawImage(bmp, 0, 0, logicalW, logicalH);
      }
      return cv;
    }

    /* ---------- Persistent Stage Shell ---------- */

    function ensureShell(stage, gameType) {
      if (
        shell &&
        shell.gameType === gameType &&
        stage.dataset.v20Owner === "v20_party" &&
        stage.dataset.v20Game === gameType &&
        stage.contains(shell.root)
      ) {
        return shell;
      }

      stopAllEffects();
      dxZoomCard = null;
      stage.replaceChildren();
      stage.dataset.v20Owner = "v20_party";
      stage.dataset.v20Game = gameType;
      invalidate(gameType);

      const meta = GAME_META[gameType];
      const root = el("div", `v20pt-root v20pt-game-${gameType}`);

      const header = el("header", "v20pt-header");
      const headerCopy = el("div", "v20pt-header-copy");
      headerCopy.append(
        el("span", "v20pt-kicker", meta.kicker),
        el("h2", "v20pt-title", meta.title),
        el("span", "v20pt-subtitle", meta.subtitle),
      );

      const headerRight = el("div", "v20pt-header-right");
      const headerPills = el("div", "v20pt-pills");
      const rulesBtn = el("button", "v20pt-btn v20pt-btn-xs", "📜 规则");
      rulesBtn.type = "button";
      rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");
      rulesBtn.addEventListener("click", () => {
        rulesOpen = !rulesOpen;
        playSound("click");
        invalidate(gameType);
        render();
      });
      headerRight.append(headerPills, rulesBtn);
      header.append(headerCopy, headerRight);

      // Collapsible inline rules drawer
      const rulesDrawer = el("section", "v20pt-rules-drawer");
      rulesDrawer.hidden = !rulesOpen;
      const rulesList = el("ul", "v20pt-rules-list");
      meta.rules.forEach((line) => {
        rulesList.append(el("li", "v20pt-rules-item", line));
      });
      rulesDrawer.append(
        el("div", "v20pt-rules-title", `✦ ${meta.title} · 玩法指南`),
        rulesList,
      );

      const lobby = el("section", "v20pt-lobby");
      const playWrap = el("div", "v20pt-play-wrap");

      const finishBanner = el("div", "v20pt-banner-finish");
      finishBanner.hidden = true;

      const summaryBar = el("div", "v20pt-summary-bar");
      const summaryText = el("span", "v20pt-summary-text");
      summaryBar.append(summaryText);

      const body = el("div", "v20pt-body");

      const eventsWrap = el("footer", "v20pt-events");
      eventsWrap.append(el("div", "v20pt-events-head", "对局纪事 · CHRONICLE"));
      const eventsList = el("div", "v20pt-events-list");
      eventsWrap.append(eventsList);

      playWrap.append(finishBanner, summaryBar, body, eventsWrap);
      root.append(header, rulesDrawer, lobby, playWrap);
      stage.append(root);

      const refs = {};

      if (gameType === "fake_artist") {
        refs.roleBanner = el("div", "v20pt-fa-role-banner");
        refs.seatStrip = el("div", "v20pt-fa-seats");

        // Studio easel container with persistent high-DPI canvas
        const easelWrap = el("div", "v20pt-fa-easel");
        refs.easelHead = el("div", "v20pt-fa-easel-head");
        const canvasFrame = el("div", "v20pt-fa-canvas-frame");
        const canvas = el("canvas", "v20pt-fa-canvas");
        canvas.setAttribute("aria-label", "伪装画家共享画布");
        canvasFrame.append(canvas);
        refs.canvasFrame = canvasFrame;
        refs.faCanvas = canvas;
        refs.easelToolbar = el("div", "v20pt-fa-toolbar");
        easelWrap.append(refs.easelHead, canvasFrame, refs.easelToolbar);

        // Phase action panel (voting / fake_guess / finished breakdown)
        refs.phasePanel = el("div", "v20pt-fa-phase-panel");

        // Persistent custom guess box inside fake_guess so polling never drops user input
        const guessForm = el("div", "v20pt-fa-guess-custom");
        const guessInput = el("input", "v20pt-input v20pt-fa-guess-input");
        guessInput.type = "text";
        guessInput.maxLength = 32;
        guessInput.placeholder = "或输入自定义猜测画题…";
        guessInput.addEventListener("input", () => {
          faGuessDraft = guessInput.value;
          updateFakeGuessSubmitState();
        });
        guessInput.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter") {
            ev.preventDefault();
            submitCustomFakeGuess();
          }
        });
        const guessSubmitBtn = el("button", "v20pt-btn v20pt-btn-primary", "提交反猜");
        guessSubmitBtn.type = "button";
        guessSubmitBtn.addEventListener("click", () => submitCustomFakeGuess());
        guessForm.append(guessInput, guessSubmitBtn);
        refs.guessForm = guessForm;
        refs.guessInput = guessInput;
        refs.guessSubmitBtn = guessSubmitBtn;

        body.append(refs.roleBanner, refs.seatStrip, easelWrap, refs.phasePanel);
        bindFakeArtistCanvasEvents(canvas);
      } else if (gameType === "starlight_dixit") {
        refs.scoreTrack = el("div", "v20pt-dx-scores");
        refs.clueBanner = el("div", "v20pt-dx-clue-banner");
        refs.outcomeBanner = el("div", "v20pt-dx-outcome-banner");
        refs.outcomeBanner.hidden = true;

        // Persistent Storyteller composer so polling never disrupts typing
        const composer = el("div", "v20pt-dx-composer");
        composer.hidden = true;
        refs.composerHead = el("div", "v20pt-dx-composer-head");
        const composerRow = el("div", "v20pt-dx-composer-row");
        const clueInput = el("input", "v20pt-input v20pt-dx-clue-input");
        clueInput.type = "text";
        clueInput.maxLength = 60;
        clueInput.placeholder = "写一句半明半暗的诗意线索（词语、意象或短句皆可）…";
        clueInput.addEventListener("input", () => {
          dxClueDraft = clueInput.value;
          updateDixitComposerMeta();
        });
        clueInput.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter") {
            ev.preventDefault();
            submitDixitStory();
          }
        });
        const inspireBtn = el("button", "v20pt-btn v20pt-btn-brass", "✨ 灵感一闪");
        inspireBtn.type = "button";
        inspireBtn.addEventListener("click", () => {
          const room = host.getRoom?.();
          const hand = Array.isArray(room?.game?.my_hand) ? room.game.my_hand : [];
          const picked = hand.find((c) => c.id === dxSelectedHandCardId) || hand[0];
          if (!picked) return;
          if (!dxSelectedHandCardId) dxSelectedHandCardId = picked.id;
          dxClueDraft = generatePoeticInspiration(picked, dxInspireCount);
          dxInspireCount += 1;
          clueInput.value = dxClueDraft;
          playSound("click");
          updateDixitComposerMeta();
          invalidate("starlight_dixit");
          render();
        });
        const storySubmitBtn = el("button", "v20pt-btn v20pt-btn-primary", "发布线索并出牌");
        storySubmitBtn.type = "button";
        storySubmitBtn.addEventListener("click", () => submitDixitStory());

        composerRow.append(clueInput, inspireBtn, storySubmitBtn);
        refs.composerFoot = el("div", "v20pt-dx-composer-foot");
        composer.append(refs.composerHead, composerRow, refs.composerFoot);
        refs.composer = composer;
        refs.clueInput = clueInput;
        refs.inspireBtn = inspireBtn;
        refs.storySubmitBtn = storySubmitBtn;

        refs.tableSection = el("div", "v20pt-dx-table-sec");
        refs.breakdownSection = el("div", "v20pt-dx-breakdown-sec");
        refs.handSection = el("div", "v20pt-dx-hand-sec");
        refs.historySection = el("div", "v20pt-dx-history-sec");

        // Zoom Lightbox Modal
        const modal = el("div", "v20pt-dx-modal");
        modal.hidden = true;
        modal.addEventListener("click", (ev) => {
          if (ev.target === modal) {
            dxZoomCard = null;
            detachKeydown();
            invalidate("starlight_dixit");
            render();
          }
        });
        const modalCard = el("div", "v20pt-dx-modal-card");
        refs.modalCanvas = el("canvas", "v20pt-dx-modal-canvas");
        refs.modalTitle = el("h3", "v20pt-dx-modal-title");
        refs.modalTags = el("div", "v20pt-dx-modal-tags");
        const modalClose = el("button", "v20pt-btn v20pt-btn-sm v20pt-dx-modal-close", "✕ 关闭鉴赏");
        modalClose.type = "button";
        modalClose.addEventListener("click", () => {
          dxZoomCard = null;
          detachKeydown();
          playSound("click");
          invalidate("starlight_dixit");
          render();
        });
        modalCard.append(refs.modalCanvas, refs.modalTitle, refs.modalTags, modalClose);
        modal.append(modalCard);
        refs.modal = modal;

        body.append(
          refs.scoreTrack,
          refs.clueBanner,
          refs.outcomeBanner,
          composer,
          refs.tableSection,
          refs.breakdownSection,
          refs.handSection,
          refs.historySection,
        );
        root.append(modal);
      }

      shell = {
        gameType,
        root,
        header,
        headerPills,
        rulesBtn,
        rulesDrawer,
        lobby,
        playWrap,
        finishBanner,
        summaryText,
        body,
        eventsList,
        refs,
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

      sh.headerPills.replaceChildren(
        el("span", "v20pt-pill is-gold", `${meta.min}–${meta.max} 人派对`),
        el("span", "v20pt-pill", "准备集结"),
      );

      sh.lobby.replaceChildren();

      const hero = el("div", "v20pt-lobby-hero");
      hero.append(
        el("div", "v20pt-sec-title", `✦ ${meta.title} · 星穹派对厅`),
        el("p", "v20pt-lobby-desc", meta.desc),
      );
      sh.lobby.append(hero);

      const seatsBox = el("div", "v20pt-card-box");
      const countText = opts.fill_ai
        ? `${seated.length} 位真人入座 · 将由 ${aiCount} 位 AI 补位（共 ${Math.max(target, seated.length)} 人）`
        : `${seated.length} 位真人入座（需至少 ${meta.min} 人）`;
      const seatsHead = el("div", "v20pt-sec-head");
      seatsHead.append(
        el("h3", "v20pt-sec-title", "席位一览"),
        el("span", "v20pt-sec-meta", countText),
      );
      const seatsRow = el("div", "v20pt-lobby-seats");
      seated.forEach((v, idx) => {
        const chip = el("span", `v20pt-seat-chip${idx === 0 ? " is-host" : ""}`);
        chip.append(
          el("span", "v20pt-seat-avatar", idx === 0 ? "♛" : String(v.number || idx + 1)),
          el("span", "", v.display_name ? `${v.display_name} (#${v.number})` : `${v.number}号玩家`),
        );
        seatsRow.append(chip);
      });
      for (let i = 0; i < aiCount; i += 1) {
        const chip = el("span", "v20pt-seat-chip is-ai");
        const botLbl = i === 0
          ? `${host.botDisplayName?.() || host.botName?.() || "星澜"} · 伴游 AI`
          : `星穹 AI #${i + 1}`;
        chip.append(el("span", "v20pt-seat-avatar", "AI"), el("span", "", botLbl));
        seatsRow.append(chip);
      }
      if (!seated.length && !aiCount) {
        seatsRow.append(el("span", "v20pt-muted", "等待首位星客入座…"));
      }
      seatsBox.append(seatsHead, seatsRow);
      sh.lobby.append(seatsBox);

      const controls = el("div", "v20pt-lobby-controls");

      const aiGroup = el("div", "v20pt-ctrl-group");
      aiGroup.append(el("span", "v20pt-ctrl-label", "AI 自动补位："));
      const aiBtn = el("button", `v20pt-btn v20pt-btn-sm${opts.fill_ai ? " is-active" : ""}`, opts.fill_ai ? "已开启" : "已关闭");
      aiBtn.type = "button";
      aiBtn.addEventListener("click", () => {
        opts.fill_ai = !opts.fill_ai;
        playSound("click");
        invalidate(gameType);
        render();
      });
      aiGroup.append(aiBtn);

      const countGroup = el("div", "v20pt-ctrl-group");
      countGroup.append(el("span", "v20pt-ctrl-label", "目标人数："));
      const seg = el("div", "v20pt-seg");
      meta.counts.forEach((n) => {
        const btn = el("button", `v20pt-btn v20pt-btn-sm${target === n ? " is-active" : ""}`, `${n}人`);
        btn.type = "button";
        btn.addEventListener("click", () => {
          opts.target_players = n;
          playSound("click");
          invalidate(gameType);
          render();
        });
        seg.append(btn);
      });
      countGroup.append(seg);

      controls.append(aiGroup, countGroup);

      // Game-specific lobby options
      if (gameType === "fake_artist") {
        const roundGroup = el("div", "v20pt-ctrl-group");
        roundGroup.append(el("span", "v20pt-ctrl-label", "作画轮数："));
        const rSeg = el("div", "v20pt-seg");
        [1, 2, 3].forEach((rn) => {
          const btn = el("button", `v20pt-btn v20pt-btn-sm${opts.draw_rounds === rn ? " is-active" : ""}`, `${rn}轮`);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.draw_rounds = rn;
            playSound("click");
            invalidate(gameType);
            render();
          });
          rSeg.append(btn);
        });
        roundGroup.append(rSeg);

        const catGroup = el("div", "v20pt-ctrl-group");
        catGroup.append(el("span", "v20pt-ctrl-label", "主题分类："));
        const catSel = el("select", "v20pt-select");
        FA_CATEGORIES.forEach((c) => {
          const opt = el("option", "", c.label);
          opt.value = c.id;
          if (opts.category === c.id) opt.selected = true;
          catSel.append(opt);
        });
        catSel.addEventListener("change", () => {
          opts.category = catSel.value;
          playSound("click");
          invalidate(gameType);
          render();
        });
        catGroup.append(catSel);
        controls.append(roundGroup, catGroup);
      } else if (gameType === "starlight_dixit") {
        const scoreGroup = el("div", "v20pt-ctrl-group");
        scoreGroup.append(el("span", "v20pt-ctrl-label", "目标分数："));
        const sSeg = el("div", "v20pt-seg");
        [15, 20, 30].forEach((sc) => {
          const btn = el("button", `v20pt-btn v20pt-btn-sm${opts.target_score === sc ? " is-active" : ""}`, `${sc}分`);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.target_score = sc;
            playSound("click");
            invalidate(gameType);
            render();
          });
          sSeg.append(btn);
        });
        scoreGroup.append(sSeg);

        const roundGroup = el("div", "v20pt-ctrl-group");
        roundGroup.append(el("span", "v20pt-ctrl-label", "最大轮数："));
        const mSeg = el("div", "v20pt-seg");
        [4, 6, 8].forEach((mr) => {
          const btn = el("button", `v20pt-btn v20pt-btn-sm${opts.max_rounds === mr ? " is-active" : ""}`, `${mr}轮`);
          btn.type = "button";
          btn.addEventListener("click", () => {
            opts.max_rounds = mr;
            playSound("click");
            invalidate(gameType);
            render();
          });
          mSeg.append(btn);
        });
        roundGroup.append(mSeg);
        controls.append(scoreGroup, roundGroup);
      }

      sh.lobby.append(controls);

      const actions = el("div", "v20pt-lobby-actions");
      if (!room.is_player && !room.admin_room) {
        const cap = Number(room.player_capacity || meta.max);
        const full = cap > 0 && seated.length >= cap;
        const joinBtn = el("button", "v20pt-btn v20pt-btn-brass", full ? "玩家席已满" : "加入玩家席");
        joinBtn.type = "button";
        joinBtn.disabled = busy || full || !room.player_confirmed;
        joinBtn.addEventListener("click", () => claimSeatFromLobby(gameType));
        actions.append(joinBtn);
      }

      const enough = opts.fill_ai || seated.length >= meta.min;
      const startBtn = el("button", "v20pt-btn v20pt-btn-primary", `开启${meta.title}`);
      startBtn.type = "button";
      startBtn.disabled = busy || !room.is_player || !enough;
      startBtn.addEventListener("click", () => startMatch(gameType));
      actions.append(startBtn);

      if (!room.is_player) {
        actions.append(el("span", "v20pt-muted", room.player_confirmed ? "入座后即可点击开启对局" : "请先在聊天窗口确认身份后再入座"));
      } else if (!enough) {
        actions.append(el("span", "v20pt-muted", `至少需要 ${meta.min} 位玩家，或开启 AI 自动补位`));
      }

      sh.lobby.append(actions);
    }

    function renderCommonActiveChrome(sh, room, g, gameType, extraPills = []) {
      const players = Array.isArray(g.players) ? g.players : [];
      const curP = players.find((p) => p.id === g.current_turn_player_id);
      const viewerP = players.find((p) => p.id === g.viewer_id);

      sh.headerPills.replaceChildren();
      extraPills.forEach((p) => {
        sh.headerPills.append(el("span", `v20pt-pill${p.cls ? ` ${p.cls}` : ""}`, p.text));
      });
      if (g.finished) {
        sh.headerPills.append(el("span", "v20pt-pill is-gold", "对局已结束"));
      } else if (g.can_act) {
        sh.headerPills.append(el("span", "v20pt-pill is-cinnabar", "✦ 轮到你行动"));
      } else if (curP) {
        sh.headerPills.append(el("span", "v20pt-pill is-info", `等待：${shortName(curP.name, 6)}`));
      }
      sh.headerPills.append(
        el("span", "v20pt-pill", viewerP ? `席位：${shortName(viewerP.name, 6)}` : "观战席"),
      );

      sh.summaryText.textContent = g.status_text || "";

      if (g.finished) {
        maybeCelebrate(room, g);
        sh.finishBanner.hidden = false;
        sh.finishBanner.replaceChildren();
        const copy = el("div", "v20pt-banner-finish-copy");
        let headline = "✦ 本局圆满落幕！";
        if (gameType === "fake_artist") {
          headline = g.winner === "real"
            ? "✦ 真画家阵营联手识破伪装画家！"
            : "🎭 伪装画家成功搅局独享胜利！";
        } else if (gameType === "starlight_dixit") {
          const wids = Array.isArray(g.winner_ids) ? g.winner_ids : [];
          const winners = players.filter((p) => wids.includes(p.id));
          if (winners.length === 1) headline = `♛ ${winners[0].name} 荣膺「星穹织梦师」！`;
          else if (winners.length > 1) headline = `♛ ${winners.map((w) => w.name).join("、")} 并列夺冠！`;
        }
        copy.append(
          el("div", "v20pt-banner-finish-title", headline),
          el("div", "v20pt-banner-finish-sub", g.status_text || ""),
        );
        sh.finishBanner.append(copy);
        if (room.is_player) {
          const isRematchPending = room.status === "rematch_pending";
          const reBtn = el(
            "button",
            "v20pt-btn v20pt-btn-primary",
            isRematchPending ? "等待再来一局…" : "再来一局",
          );
          reBtn.type = "button";
          reBtn.disabled = busy || isRematchPending;
          reBtn.addEventListener("click", () => rematchMatch(gameType));
          sh.finishBanner.append(reBtn);
        }
      } else {
        sh.finishBanner.hidden = true;
      }

      // Render Chronicle events
      sh.eventsList.replaceChildren();
      const events = Array.isArray(g.events) ? g.events.slice(-8).reverse() : [];
      if (!events.length) {
        sh.eventsList.append(el("div", "v20pt-muted", "暂无对局记录"));
      } else {
        events.forEach((ev) => {
          const item = el("div", "v20pt-event-item");
          item.append(
            el("span", "v20pt-event-seq", `#${ev.seq || "•"}`),
            el("span", "v20pt-event-text", ev.text || ""),
          );
          sh.eventsList.append(item);
        });
      }
    }

    /* ========================================================================
       GAME 1: FAKE ARTIST (伪装画家) — Studio Gallery Canvas & Phase UI
       ======================================================================== */

    function bindFakeArtistCanvasEvents(canvas) {
      canvas.addEventListener("pointerdown", (ev) => {
        const room = host.getRoom?.();
        const g = room?.game;
        if (!g || room.game_type !== "fake_artist") return;
        if (g.phase !== "drawing" || !g.can_act || busy) return;
        if (ev.button !== 0 && ev.pointerType === "mouse") return;
        const pt = canvasNormPoint(canvas, ev);
        if (!pt) return;

        ev.preventDefault();
        faReplay = null;
        faIsPointerDown = true;
        faActivePointerId = ev.pointerId;
        faDraftPoints = [pt];
        try {
          canvas.setPointerCapture(ev.pointerId);
        } catch {
          // ignore if capture unavailable
        }
        drawFakeArtistCanvas(performance.now());
        if (shell && shell.gameType === "fake_artist") {
          renderFakeArtistToolbar(shell, g);
        }
      });

      canvas.addEventListener("pointermove", (ev) => {
        if (!faIsPointerDown || ev.pointerId !== faActivePointerId) return;
        const pt = canvasNormPoint(canvas, ev);
        if (!pt) return;
        ev.preventDefault();
        const prev = faDraftPoints[faDraftPoints.length - 1];
        if (!prev || Math.hypot(pt[0] - prev[0], pt[1] - prev[1]) >= 0.0035) {
          faDraftPoints.push(pt);
          drawFakeArtistCanvas(performance.now());
        }
      });

      const finishStroke = (ev, cancelled) => {
        if (!faIsPointerDown || ev.pointerId !== faActivePointerId) return;
        try {
          canvas.releasePointerCapture(ev.pointerId);
        } catch {
          // ignore
        }
        if (!cancelled) {
          const pt = canvasNormPoint(canvas, ev);
          const prev = faDraftPoints[faDraftPoints.length - 1];
          if (pt && (!prev || Math.hypot(pt[0] - prev[0], pt[1] - prev[1]) >= 0.002)) {
            faDraftPoints.push(pt);
          }
        }
        faIsPointerDown = false;
        faActivePointerId = null;

        const len = computeStrokeLength(faDraftPoints);
        if (cancelled || faDraftPoints.length < 2 || len < 0.006) {
          faDraftPoints = [];
          if (!cancelled) {
            host.showToast?.("笔画太短啦，请在画布上画出一条清晰的线条");
          }
        } else {
          playSound("click");
        }
        const room = host.getRoom?.();
        const g = room?.game;
        if (shell && shell.gameType === "fake_artist" && g) {
          renderFakeArtistToolbar(shell, g);
        }
        drawFakeArtistCanvas(performance.now());
        if (shouldAnimateActive()) ensureRaf();
      };

      canvas.addEventListener("pointerup", (ev) => finishStroke(ev, false));
      canvas.addEventListener("pointercancel", (ev) => finishStroke(ev, true));
    }

    function drawSmoothPolyline(ctx, points, w, h, progress = 1) {
      if (!Array.isArray(points) || points.length < 2) return null;
      const limit = Math.max(2, Math.ceil(points.length * clamp(progress, 0, 1)));
      const slice = points.slice(0, limit);
      const px = (p) => p[0] * w;
      const py = (p) => p[1] * h;

      ctx.beginPath();
      ctx.moveTo(px(slice[0]), py(slice[0]));
      if (slice.length === 2) {
        ctx.lineTo(px(slice[1]), py(slice[1]));
      } else {
        for (let i = 1; i < slice.length - 1; i += 1) {
          const mx = (px(slice[i]) + px(slice[i + 1])) * 0.5;
          const my = (py(slice[i]) + py(slice[i + 1])) * 0.5;
          ctx.quadraticCurveTo(px(slice[i]), py(slice[i]), mx, my);
        }
        const last = slice[slice.length - 1];
        ctx.lineTo(px(last), py(last));
      }
      ctx.stroke();
      const tip = slice[slice.length - 1];
      return [px(tip), py(tip)];
    }

    function drawFakeArtistCanvas(now = performance.now()) {
      if (!shell || shell.gameType !== "fake_artist") return;
      const canvas = shell.refs.faCanvas;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!canvas || !g) return;

      const ctx = prepCanvas(canvas, FA_W, FA_H);
      if (!ctx) return;
      const light = getTheme() === "light";

      // Museum Gallery Easel Background
      const bg = ctx.createLinearGradient(0, 0, 0, FA_H);
      if (light) {
        bg.addColorStop(0, "#fdfbf5");
        bg.addColorStop(1, "#f4ecdc");
      } else {
        bg.addColorStop(0, "#0c1326");
        bg.addColorStop(1, "#080d1b");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, FA_W, FA_H);

      // Subtle drafting paper grid & brass registration marks
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.09)" : "rgba(207, 169, 98, 0.08)";
      ctx.lineWidth = 1;
      for (let gx = 60; gx < FA_W; gx += 60) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, FA_H);
        ctx.stroke();
      }
      for (let gy = 60; gy < FA_H; gy += 60) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(FA_W, gy);
        ctx.stroke();
      }
      // Subtle center guide crosshair
      ctx.strokeStyle = light ? "rgba(140, 108, 52, 0.16)" : "rgba(207, 169, 98, 0.14)";
      ctx.setLineDash([4, 6]);
      ctx.beginPath();
      ctx.moveTo(FA_W * 0.5, 16);
      ctx.lineTo(FA_W * 0.5, FA_H - 16);
      ctx.moveTo(16, FA_H * 0.5);
      ctx.lineTo(FA_W - 16, FA_H * 0.5);
      ctx.stroke();
      ctx.setLineDash([]);

      // Gallery corner brackets
      ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.42)" : "rgba(212, 174, 100, 0.40)";
      ctx.lineWidth = 1.6;
      const m = 12;
      const arm = 14;
      [
        [m, m, 1, 1],
        [FA_W - m, m, -1, 1],
        [m, FA_H - m, 1, -1],
        [FA_W - m, FA_H - m, -1, -1],
      ].forEach(([cx, cy, dx, dy]) => {
        ctx.beginPath();
        ctx.moveTo(cx, cy + dy * arm);
        ctx.lineTo(cx, cy);
        ctx.lineTo(cx + dx * arm, cy);
        ctx.stroke();
      });

      // Optional Reference Guide overlay when finished
      if (g.finished && faShowReference && Array.isArray(g.reference_strokes)) {
        ctx.save();
        ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.38)" : "rgba(245, 216, 150, 0.34)";
        ctx.lineWidth = 2.4;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.setLineDash([7, 6]);
        g.reference_strokes.forEach((guidePts) => {
          drawSmoothPolyline(ctx, guidePts, FA_W, FA_H, 1);
        });
        ctx.setLineDash([]);
        ctx.restore();
      }

      const strokes = Array.isArray(g.strokes) ? g.strokes : [];

      // Empty canvas welcome hint
      if (!strokes.length && !faDraftPoints.length) {
        ctx.save();
        ctx.fillStyle = light ? "rgba(63, 75, 104, 0.45)" : "rgba(188, 195, 216, 0.42)";
        ctx.font = '600 16px "PingFang SC", "Microsoft YaHei", sans-serif';
        ctx.textAlign = "center";
        ctx.fillText(
          g.phase === "drawing" && g.can_act
            ? "✦ 按住拖动，一笔画出你的第一条线索"
            : "✦ 画布静候首位画师落笔…",
          FA_W * 0.5,
          FA_H * 0.5,
        );
        ctx.restore();
      }

      // Determine replay progress if active
      let activeReplayIdx = -1;
      let activeReplayFrac = 1;
      if (faReplay && strokes.length > 0) {
        const elapsed = Math.max(0, now - faReplay.startedAt);
        const per = faReplay.durationPerStroke;
        const idx = Math.floor(elapsed / per);
        if (idx >= strokes.length) {
          faReplay = null;
          invalidate("fake_artist");
          renderFakeArtistToolbar(shell, g);
        } else {
          activeReplayIdx = idx;
          activeReplayFrac = clamp((elapsed - idx * per) / per, 0.04, 1);
        }
      }

      // Render committed strokes
      let replayBadgeText = "";
      strokes.forEach((st, idx) => {
        if (activeReplayIdx >= 0 && idx > activeReplayIdx) return;
        const frac = activeReplayIdx === idx ? activeReplayFrac : 1;
        const pts = st.points;
        if (!Array.isArray(pts) || pts.length < 2) return;

        const isIsolated = Boolean(faHighlightPlayerId && st.player_id !== faHighlightPlayerId);
        const isHighlighted = Boolean(faHighlightPlayerId && st.player_id === faHighlightPlayerId);
        const isPulsing = !isLite() && st.stroke_id === faPulseStrokeId && now < faPulseUntil;
        const isReplayingThis = activeReplayIdx === idx;
        const col = String(st.color || "#e11d48");
        const wPx = clamp(Number(st.width) || 4, 1, 16) * 1.18;

        ctx.save();
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.globalAlpha = isIsolated ? 0.16 : 1;

        // Luminous outer aura on replay / pulse / isolated highlight
        if (isReplayingThis || isPulsing || isHighlighted) {
          const pulseAlpha = isPulsing
            ? 0.25 + 0.25 * Math.sin(((faPulseUntil - now) / 140) * Math.PI)
            : 0.34;
          ctx.strokeStyle = hexToRgba(col, pulseAlpha);
          ctx.lineWidth = wPx + 8;
          drawSmoothPolyline(ctx, pts, FA_W, FA_H, frac);
        }

        // Crisp main ink line
        ctx.strokeStyle = col;
        ctx.lineWidth = wPx;
        const tip = drawSmoothPolyline(ctx, pts, FA_W, FA_H, frac);

        // Glowing nib tip while replaying
        if (isReplayingThis && tip) {
          ctx.fillStyle = "#ffffff";
          ctx.beginPath();
          ctx.arc(tip[0], tip[1], 4.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = col;
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(tip[0], tip[1], 8.5, 0, Math.PI * 2);
          ctx.stroke();
          replayBadgeText = `回放第 ${st.stroke_id}/${strokes.length} 笔 · ${shortName(st.player_name, 8)}（${st.color_name || ""}）`;
        }
        ctx.restore();
      });

      // Render player's local draft stroke preview
      if (faDraftPoints.length >= 2 && g.phase === "drawing" && g.can_act) {
        const me = (g.players || []).find((p) => p.id === g.viewer_id);
        const myCol = String(me?.color || "#d4ae64");
        const wPx = clamp(faBrushWidth, 1, 16) * 1.18;

        ctx.save();
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        const glowPulse = isLite() ? 0.28 : 0.22 + 0.14 * Math.sin(now / 260);
        ctx.strokeStyle = hexToRgba(myCol, glowPulse);
        ctx.lineWidth = wPx + 9;
        drawSmoothPolyline(ctx, faDraftPoints, FA_W, FA_H, 1);

        ctx.strokeStyle = myCol;
        ctx.lineWidth = wPx;
        const tip = drawSmoothPolyline(ctx, faDraftPoints, FA_W, FA_H, 1);
        if (tip && faIsPointerDown) {
          ctx.fillStyle = "#ffffff";
          ctx.beginPath();
          ctx.arc(tip[0], tip[1], 3.5, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      } else if (faDraftPoints.length === 1 && faIsPointerDown) {
        const me = (g.players || []).find((p) => p.id === g.viewer_id);
        ctx.fillStyle = String(me?.color || "#d4ae64");
        ctx.beginPath();
        ctx.arc(faDraftPoints[0][0] * FA_W, faDraftPoints[0][1] * FA_H, 4, 0, Math.PI * 2);
        ctx.fill();
      }

      // Replay caption pill painted cleanly onto canvas corner
      if (replayBadgeText) {
        ctx.save();
        ctx.font = '700 12.5px "PingFang SC", "Microsoft YaHei", sans-serif';
        const tw = ctx.measureText(replayBadgeText).width;
        const bx = 14;
        const by = FA_H - 36;
        ctx.fillStyle = light ? "rgba(255, 252, 245, 0.92)" : "rgba(10, 16, 34, 0.88)";
        drawRoundedRectPath(ctx, bx, by, tw + 22, 24, 4);
        ctx.fill();
        ctx.strokeStyle = light ? "rgba(156, 113, 36, 0.55)" : "rgba(212, 174, 100, 0.55)";
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = light ? "#7e5918" : "#f7dfa6";
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(replayBadgeText, bx + 11, by + 12.5);
        ctx.restore();
      }
    }

    async function submitFakeArtistStroke() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g || g.phase !== "drawing" || !g.can_act || busy) return;
      const maxPts = Number(g.max_points_per_stroke) || 240;
      const points = prepareStrokePoints(faDraftPoints, maxPts);
      if (points.length < 2 || computeStrokeLength(points) < 0.0055) {
        host.showToast?.("笔画过短，请画出一条清晰可见的线条");
        return;
      }
      playSound("place");
      const res = await sendAction(
        { action: "draw_stroke", points, width: faBrushWidth },
        "落笔提交失败",
      );
      if (res) {
        faDraftPoints = [];
      }
    }

    function updateFakeGuessSubmitState() {
      if (!shell || shell.gameType !== "fake_artist") return;
      const btn = shell.refs.guessSubmitBtn;
      if (!btn) return;
      btn.disabled = busy || !String(faGuessDraft || "").trim();
    }

    async function submitCustomFakeGuess() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g || g.phase !== "fake_guess" || !g.can_act || busy) return;
      const word = String(faGuessDraft || "").trim();
      if (!word) {
        host.showToast?.("请输入或选择一个猜测的画题词语");
        return;
      }
      playSound("chime");
      const res = await sendAction({ action: "guess_word", word }, "提交反猜失败");
      if (res) {
        faGuessDraft = "";
        if (shell?.refs?.guessInput) shell.refs.guessInput.value = "";
      }
    }

    function renderFakeArtistToolbar(sh, g) {
      const bar = sh.refs.easelToolbar;
      bar.replaceChildren();
      const strokes = Array.isArray(g.strokes) ? g.strokes : [];

      if (g.phase === "drawing" && g.can_act) {
        // Brush width presets
        const brushGrp = el("div", "v20pt-fa-tool-group");
        brushGrp.append(el("span", "v20pt-ctrl-label", "笔锋："));
        FA_BRUSH_PRESETS.forEach((pr) => {
          const btn = el(
            "button",
            `v20pt-btn v20pt-btn-xs${faBrushWidth === pr.width ? " is-active" : ""}`,
            pr.label,
          );
          btn.type = "button";
          btn.disabled = busy;
          btn.addEventListener("click", () => {
            faBrushWidth = pr.width;
            playSound("click");
            renderFakeArtistToolbar(sh, g);
            drawFakeArtistCanvas(performance.now());
          });
          brushGrp.append(btn);
        });
        bar.append(brushGrp);

        // Submit / Redraw controls
        const actGrp = el("div", "v20pt-fa-tool-group");
        const hasDraft = faDraftPoints.length >= 2 && computeStrokeLength(faDraftPoints) >= 0.006;

        const clearBtn = el("button", "v20pt-btn v20pt-btn-sm", "↺ 重画");
        clearBtn.type = "button";
        clearBtn.disabled = busy || !hasDraft;
        clearBtn.addEventListener("click", () => {
          faDraftPoints = [];
          playSound("click");
          renderFakeArtistToolbar(sh, g);
          drawFakeArtistCanvas(performance.now());
        });

        const submitBtn = el("button", "v20pt-btn v20pt-btn-primary", "✓ 提交这一笔");
        submitBtn.type = "button";
        submitBtn.disabled = busy || !hasDraft;
        submitBtn.addEventListener("click", () => submitFakeArtistStroke());

        actGrp.append(clearBtn, submitBtn);
        bar.append(actGrp);
      } else {
        const hint = g.phase === "drawing"
          ? "请观赏其他画师落笔，留意可疑笔触…"
          : g.phase === "voting"
            ? "点击上方画师席位可单独高亮TA的笔触，辅助揪出伪装者！"
            : g.phase === "fake_guess"
              ? "画作已完成，终极反猜时刻到来！"
              : "共创艺术画作已定格归档！";
        bar.append(el("span", "v20pt-fa-tool-hint", hint));
      }

      // Utility controls: Replay & Finished Reference Overlay
      const utilGrp = el("div", "v20pt-fa-tool-group");
      if (strokes.length > 0) {
        const repBtn = el(
          "button",
          `v20pt-btn v20pt-btn-xs${faReplay ? " is-active" : ""}`,
          faReplay ? "■ 停止回放" : "▶ 逐笔回放",
        );
        repBtn.type = "button";
        repBtn.addEventListener("click", () => {
          if (faReplay) {
            faReplay = null;
          } else {
            faReplay = { startedAt: performance.now(), durationPerStroke: 680 };
            ensureRaf();
          }
          playSound("click");
          renderFakeArtistToolbar(sh, g);
          drawFakeArtistCanvas(performance.now());
        });
        utilGrp.append(repBtn);
      }
      if (faHighlightPlayerId) {
        const allBtn = el("button", "v20pt-btn v20pt-btn-xs is-active", "显示全部笔触");
        allBtn.type = "button";
        allBtn.addEventListener("click", () => {
          faHighlightPlayerId = "";
          playSound("click");
          invalidate("fake_artist");
          render();
        });
        utilGrp.append(allBtn);
      }
      if (g.finished && Array.isArray(g.reference_strokes) && g.reference_strokes.length > 0) {
        const refBtn = el(
          "button",
          `v20pt-btn v20pt-btn-xs${faShowReference ? " is-active" : ""}`,
          faShowReference ? "✦ 隐藏参考原稿" : "✦ 叠显参考原稿",
        );
        refBtn.type = "button";
        refBtn.addEventListener("click", () => {
          faShowReference = !faShowReference;
          playSound("click");
          renderFakeArtistToolbar(sh, g);
          drawFakeArtistCanvas(performance.now());
        });
        utilGrp.append(refBtn);
      }
      if (utilGrp.childNodes.length) bar.append(utilGrp);
    }

    function renderFakeArtist(sh, room) {
      const g = room.game;
      sh.rulesDrawer.hidden = !rulesOpen;
      sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");

      if (!g || room.status === "waiting") {
        faHighlightPlayerId = "";
        faShowReference = false;
        faReplay = null;
        faLastStrokeCount = 0;
        faLastPhase = "";
        faMatchRoomId = "";
        faDraftPoints = [];
        sh.lobby.hidden = false;
        sh.playWrap.hidden = true;
        const lOpts = lobbyOpts.fake_artist;
        const lKey = `lobby:${lobbyVisitorsSig(room)}:${lOpts.fill_ai}:${lOpts.target_players}:${lOpts.draw_rounds}:${lOpts.category}:${busy ? 1 : 0}:${rulesOpen ? 1 : 0}`;
        if (renderKeys.fake_artist !== lKey) {
          renderKeys.fake_artist = lKey;
          renderLobby(sh, room, "fake_artist");
        }
        return;
      }

      sh.lobby.hidden = true;
      sh.playWrap.hidden = false;

      const strokes = Array.isArray(g.strokes) ? g.strokes : [];
      const players = Array.isArray(g.players) ? g.players : [];
      const curRoomId = String(room.room_id || room.id || "");

      // Reset per-match transient state on rematch or room switch
      const isNewMatch =
        strokes.length < faLastStrokeCount ||
        (faLastPhase === "finished" && g.phase !== "finished") ||
        (faMatchRoomId && faMatchRoomId !== curRoomId);
      if (isNewMatch) {
        faHighlightPlayerId = "";
        faShowReference = false;
        faReplay = null;
        faPulseStrokeId = 0;
        faPulseUntil = 0;
        faDraftPoints = [];
        faWordHidden = false;
      }

      // Clear local draft if turn changed
      const curTurnSig = `${curRoomId}:${g.phase}:${g.draw_round}:${g.current_turn_player_id || ""}:${strokes.length}`;
      if (faTurnSig !== curTurnSig) {
        faTurnSig = curTurnSig;
        if (!faIsPointerDown) {
          faDraftPoints = [];
        }
        if (!isNewMatch && strokes.length > faLastStrokeCount && strokes.length > 0) {
          faPulseStrokeId = strokes[strokes.length - 1].stroke_id || 0;
          faPulseUntil = performance.now() + 1250;
          if (!isLite()) ensureRaf();
        }
        faLastStrokeCount = strokes.length;
      }
      faLastPhase = String(g.phase || "");
      faMatchRoomId = curRoomId;

      // Sync fake_guess input cleanly on phase entry
      const gSig = `${room.room_id || ""}:${g.phase}:${g.accused_player_id || ""}`;
      if (faGuessTurnSig !== gSig) {
        faGuessTurnSig = gSig;
        faGuessDraft = "";
        if (sh.refs.guessInput) sh.refs.guessInput.value = "";
      }

      const key = JSON.stringify([
        room.room_id || room.id || "",
        room.status || "",
        g.phase,
        g.move_count,
        g.draw_round,
        g.current_turn_player_id,
        strokes.length,
        g.vote_progress?.voted,
        g.my_vote,
        g.can_act,
        g.finished,
        g.winner,
        faWordHidden,
        faBrushWidth,
        faHighlightPlayerId,
        faShowReference,
        Boolean(faReplay),
        rulesOpen,
        busy,
      ]);

      if (renderKeys.fake_artist === key) {
        drawFakeArtistCanvas(performance.now());
        return;
      }
      renderKeys.fake_artist = key;

      const phaseNames = {
        drawing: `作画第 ${g.draw_round}/${g.draw_rounds} 轮`,
        voting: "秘密投票指认",
        fake_guess: "终极反猜时刻",
        finished: "真相大白",
      };
      renderCommonActiveChrome(sh, room, g, "fake_artist", [
        { text: `分类：${g.category || "—"}`, cls: "is-gold" },
        { text: phaseNames[g.phase] || g.phase, cls: "is-violet" },
        { text: `笔画 ${strokes.length}/${g.total_strokes_target || 0}`, cls: "" },
      ]);

      // 1. Role Secret Banner
      const rb = sh.refs.roleBanner;
      rb.replaceChildren();
      rb.className = "v20pt-fa-role-banner";

      if (g.finished) {
        rb.classList.add(g.winner === "real" ? "is-real-win" : "is-fake-win");
        const fakeP = players.find((p) => p.id === g.fake_artist_id);
        const left = el("div", "v20pt-fa-role-copy");
        left.append(
          el("span", "v20pt-fa-role-tag", "画廊揭晓 · GALLERY REVEAL"),
          el(
            "div",
            "v20pt-fa-role-main",
            `主题：${g.category} · 秘密词：「${g.secret_word || "—"}」`,
          ),
          el(
            "div",
            "v20pt-fa-role-sub",
            fakeP
              ? `潜伏的伪装画家是 ${fakeP.name}（${fakeP.color_name}）${g.fake_guess ? ` · 反猜「${g.fake_guess}」（${g.guess_correct ? "命中！" : "未中"}）` : ""}`
              : "",
          ),
        );
        rb.append(left);
      } else if (g.my_role === "fake") {
        rb.classList.add("is-fake");
        const left = el("div", "v20pt-fa-role-copy");
        left.append(
          el("span", "v20pt-fa-role-tag", "机密身份 · 严防走光"),
          el(
            "div",
            "v20pt-fa-role-main",
            faWordHidden
              ? "🎭 身份已隐藏（点击右侧按钮查看）"
              : `🎭 你是伪装画家！仅知类别：${g.category}`,
          ),
          el(
            "div",
            "v20pt-fa-role-sub",
            faWordHidden
              ? "防窥模式已开启"
              : "细看众人笔迹顺势落笔，隐藏身份或反推画题！",
          ),
        );
        const toggleBtn = el(
          "button",
          "v20pt-btn v20pt-btn-xs v20pt-fa-peek-btn",
          faWordHidden ? "👁 显示身份" : "🙈 隐藏防窥",
        );
        toggleBtn.type = "button";
        toggleBtn.addEventListener("click", () => {
          faWordHidden = !faWordHidden;
          playSound("click");
          invalidate("fake_artist");
          render();
        });
        rb.append(left, toggleBtn);
      } else if (g.my_role === "real") {
        rb.classList.add("is-real");
        const left = el("div", "v20pt-fa-role-copy");
        left.append(
          el("span", "v20pt-fa-role-tag", "真画家秘卡 · 切勿外泄"),
          el(
            "div",
            "v20pt-fa-role-main",
            faWordHidden
              ? `主题：${g.category} · 秘密词：●●●●`
              : `主题：${g.category} · 秘密词：${g.secret_word || "—"}`,
          ),
          el(
            "div",
            "v20pt-fa-role-sub",
            faWordHidden
              ? "防窥模式已开启，点击右侧随时偷看"
              : "落笔既要让队友认出，也别画得太明让伪装者猜透！",
          ),
        );
        const toggleBtn = el(
          "button",
          "v20pt-btn v20pt-btn-xs v20pt-fa-peek-btn",
          faWordHidden ? "👁 查看秘词" : "🙈 隐藏防窥",
        );
        toggleBtn.type = "button";
        toggleBtn.addEventListener("click", () => {
          faWordHidden = !faWordHidden;
          playSound("click");
          invalidate("fake_artist");
          render();
        });
        rb.append(left, toggleBtn);
      } else {
        rb.classList.add("is-spectator");
        const left = el("div", "v20pt-fa-role-copy");
        left.append(
          el("span", "v20pt-fa-role-tag", "画廊观战席"),
          el("div", "v20pt-fa-role-main", `主题分类：${g.category || "—"} · 秘密词将在终局揭晓`),
        );
        rb.append(left);
      }

      // 2. Seat Strip ordered by turn_order
      const orderIds = Array.isArray(g.turn_order) && g.turn_order.length
        ? g.turn_order
        : players.map((p) => p.id);
      const pMap = new Map(players.map((p) => [p.id, p]));
      const ordered = orderIds.map((id) => pMap.get(id)).filter(Boolean);

      sh.refs.seatStrip.replaceChildren();
      ordered.forEach((p, idx) => {
        const inkIdx = inkIdxForPlayer(p, idx);
        const isTurn = !g.finished && g.phase === "drawing" && p.id === g.current_turn_player_id;
        const isIso = faHighlightPlayerId === p.id;
        const isFakeRev = g.finished && p.role === "fake";
        const card = el(
          "button",
          `v20pt-fa-seat v20pt-ink-${inkIdx}${isTurn ? " is-turn" : ""}${isIso ? " is-isolated" : ""}${isFakeRev ? " is-fake-revealed" : ""}${p.id === g.viewer_id ? " is-me" : ""}`,
        );
        card.type = "button";
        card.title = "点击筛选/高亮该画师的笔触";
        card.addEventListener("click", () => {
          faHighlightPlayerId = faHighlightPlayerId === p.id ? "" : p.id;
          playSound("click");
          invalidate("fake_artist");
          render();
        });

        const top = el("div", "v20pt-fa-seat-top");
        top.append(
          el("span", `v20pt-ink-dot v20pt-ink-${inkIdx}`),
          el("span", "v20pt-fa-seat-name", shortName(p.name, 7)),
        );
        if (p.id === g.viewer_id) top.append(el("span", "v20pt-mini-tag", "你"));
        else if (p.is_ai) top.append(el("span", "v20pt-mini-tag is-ai", "AI"));

        const meta = el("div", "v20pt-fa-seat-meta");
        const badgeText = isFakeRev
          ? "🎭 伪装画家"
          : g.finished
            ? "🎨 真画家"
            : isTurn
              ? "✎ 落笔中"
              : g.phase === "voting"
                ? (p.has_voted ? "✓ 已投票" : "思考中…")
                : `${p.color_name || ""} · ${p.strokes_drawn || 0}/${g.draw_rounds}笔`;
        meta.append(el("span", "v20pt-fa-seat-status", badgeText));
        if (p.votes_received !== null && p.votes_received !== undefined) {
          meta.append(el("span", "v20pt-fa-seat-votes", `${p.votes_received}票`));
        }

        card.append(top, meta);
        sh.refs.seatStrip.append(card);
      });

      // 3. Easel Header & Canvas interactive class
      sh.refs.easelHead.replaceChildren();
      const roundPill = el(
        "span",
        "v20pt-pill is-gold",
        g.phase === "drawing"
          ? `第 ${g.draw_round}/${g.draw_rounds} 轮 · 第 ${strokes.length + 1} 笔`
          : `共 ${strokes.length} 笔完成`,
      );
      const easelTitle = el(
        "span",
        "v20pt-fa-easel-title",
        g.phase === "drawing" && g.can_act
          ? "✦ 轮到你落笔！在画布按住拖动绘制唯一连续一笔"
          : faHighlightPlayerId
            ? `✦ 正在高亮 ${shortName(pMap.get(faHighlightPlayerId)?.name, 8)} 的笔触`
            : "✦ 星穹画廊共享画布",
      );
      sh.refs.easelHead.append(easelTitle, roundPill);

      const canDrawNow = g.phase === "drawing" && g.can_act && !busy;
      sh.refs.canvasFrame.className = `v20pt-fa-canvas-frame${canDrawNow ? " is-drawable" : ""}`;
      renderFakeArtistToolbar(sh, g);
      drawFakeArtistCanvas(performance.now());

      // 4. Phase Panel (voting / fake_guess / finished)
      const panel = sh.refs.phasePanel;
      panel.replaceChildren();

      if (g.phase === "voting") {
        const vp = g.vote_progress || { voted: 0, total: players.length };
        const box = el("div", "v20pt-card-box v20pt-fa-vote-box");
        const head = el("div", "v20pt-sec-head");
        head.append(
          el("h3", "v20pt-sec-title", "🔍 秘密指认 · 谁是伪装画家？"),
          el("span", "v20pt-sec-meta", `投票进度 ${vp.voted}/${vp.total}`),
        );
        const prog = el("progress", "v20pt-progress");
        prog.value = vp.voted || 0;
        prog.max = Math.max(1, vp.total || players.length);

        const sub = el(
          "p",
          "v20pt-fa-phase-desc",
          g.my_vote
            ? `✓ 你已秘密指认 ${pMap.get(g.my_vote)?.name || "嫌疑人"}，等待其余画师落票…`
            : g.can_act
              ? "点击下方任意画师卡片投出秘密怀疑票（不可自投；可先点上方席位核对笔触）！"
              : "所有画师正在进行秘密投票，票数将在全员投完后统一揭晓。",
        );

        const grid = el("div", "v20pt-fa-vote-grid");
        ordered.forEach((p, idx) => {
          const inkIdx = inkIdxForPlayer(p, idx);
          const isSelf = p.id === g.viewer_id;
          const isVotedTarget = g.my_vote === p.id;
          const clickable = Boolean(g.can_act && !g.my_vote && !isSelf && !busy);

          const vCard = el(
            "button",
            `v20pt-fa-vote-card v20pt-ink-${inkIdx}${isVotedTarget ? " is-picked" : ""}${isSelf ? " is-self" : ""}`,
          );
          vCard.type = "button";
          vCard.disabled = !clickable;
          if (clickable) {
            vCard.addEventListener("click", () => {
              playSound("click");
              sendAction({ action: "vote", target_id: p.id }, "投票失败");
            });
          }

          const headRow = el("div", "v20pt-fa-vote-head");
          headRow.append(
            el("span", `v20pt-ink-dot v20pt-ink-${inkIdx}`),
            el("span", "v20pt-fa-vote-name", p.name),
          );
          const detail = el(
            "div",
            "v20pt-fa-vote-meta",
            `${p.color_name || ""} · 共落 ${p.strokes_drawn || 0} 笔`,
          );
          const cta = el(
            "div",
            "v20pt-fa-vote-cta",
            isSelf
              ? "自己 · 不可自投"
              : isVotedTarget
                ? "✓ 已指认此人"
                : clickable
                  ? "指认为伪装画家"
                  : (p.has_voted ? "已完成投票" : "思考中…"),
          );
          vCard.append(headRow, detail, cta);
          grid.append(vCard);
        });

        box.append(head, prog, sub, grid);
        panel.append(box);
      } else if (g.phase === "fake_guess") {
        const accused = pMap.get(g.accused_player_id);
        const options = Array.isArray(g.guess_options) ? g.guess_options : [];

        const spotlight = el("div", `v20pt-fa-spotlight${g.can_act ? " is-my-guess" : ""}`);
        spotlight.append(
          el("div", "v20pt-fa-spotlight-kicker", "SPOTLIGHT · LAST CHANCE"),
          el(
            "h3",
            "v20pt-fa-spotlight-title",
            g.can_act
              ? `🎭 你已被高票指认！最后一次反猜「${g.category}」画题翻盘！`
              : `🎯 ${accused ? accused.name : "伪装画家"} 被最高票揪出，正在进行终极反猜！`,
          ),
          el(
            "p",
            "v20pt-fa-spotlight-desc",
            g.can_act
              ? "仔细凝视画布上的每一笔线索，从下方 4 个同分类候选词中速选，或手动输入精准词！"
              : g.secret_word
                ? `正确画题是「${g.secret_word}」——祈祷对方猜错，守住真画家阵营胜利！`
                : "若伪装画家猜中秘密画题，将绝地翻盘独享胜利！",
          ),
        );

        const optGrid = el("div", "v20pt-fa-guess-opts");
        options.forEach((word) => {
          const btn = el("button", "v20pt-fa-guess-opt", word);
          btn.type = "button";
          btn.disabled = busy || !g.can_act;
          if (g.can_act) {
            btn.addEventListener("click", () => {
              playSound("chime");
              sendAction({ action: "guess_word", word }, "提交反猜失败");
            });
          }
          optGrid.append(btn);
        });
        spotlight.append(optGrid);

        if (g.can_act) {
          sh.refs.guessInput.disabled = busy;
          updateFakeGuessSubmitState();
          spotlight.append(sh.refs.guessForm);
        }

        // Also show revealed vote tally below spotlight
        const tallyBox = buildFakeArtistVoteTally(ordered, pMap, g);
        panel.append(spotlight, tallyBox);
      } else if (g.phase === "finished") {
        const tallyBox = buildFakeArtistVoteTally(ordered, pMap, g);
        panel.append(tallyBox);
      }
    }

    function buildFakeArtistVoteTally(ordered, pMap, g) {
      const box = el("div", "v20pt-card-box");
      const head = el("div", "v20pt-sec-head");
      head.append(
        el("h3", "v20pt-sec-title", g.finished ? "📋 终局身份与票型一览" : "📋 本轮票型揭晓"),
        el("span", "v20pt-sec-meta", g.finished ? `秘密画题：${g.category} · 「${g.secret_word || ""}」` : "最高票锁定伪装画家"),
      );
      const list = el("div", "v20pt-fa-tally-list");
      ordered.forEach((p, idx) => {
        const inkIdx = inkIdxForPlayer(p, idx);
        const votedTarget = p.voted_for ? pMap.get(p.voted_for) : null;
        const row = el(
          "div",
          `v20pt-fa-tally-row${p.role === "fake" ? " is-fake-row" : ""}${p.is_winner ? " is-win-row" : ""}`,
        );
        const left = el("div", "v20pt-fa-tally-left");
        left.append(
          el("span", `v20pt-ink-dot v20pt-ink-${inkIdx}`),
          el("span", "v20pt-fa-tally-name", p.name),
        );
        if (g.finished) {
          left.append(
            el(
              "span",
              `v20pt-pill ${p.role === "fake" ? "is-cinnabar" : "is-emerald"}`,
              p.role === "fake" ? "🎭 伪装画家" : "🎨 真画家",
            ),
          );
        }
        const right = el("div", "v20pt-fa-tally-right");
        if (votedTarget) {
          right.append(el("span", "v20pt-muted", `投给 ${shortName(votedTarget.name, 7)}`));
        }
        right.append(el("span", "v20pt-pill is-gold", `获 ${p.votes_received ?? 0} 票`));
        row.append(left, right);
        list.append(row);
      });
      box.append(head, list);
      return box;
    }

    /* ========================================================================
       GAME 2: STARLIGHT DIXIT (星穹画语) — Procedural Tarot Gallery & Scoring
       ======================================================================== */

    function updateDixitComposerMeta() {
      if (!shell || shell.gameType !== "starlight_dixit") return;
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g) return;
      const hand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const picked = hand.find((c) => c.id === dxSelectedHandCardId);
      const maxLen = Number(g.max_clue_chars) || 60;
      const clueLen = String(dxClueDraft || "").trim().length;

      shell.refs.composerHead.replaceChildren(
        el("span", "v20pt-sec-title", "✦ 讲述者出题台"),
        el(
          "span",
          "v20pt-sec-meta",
          picked ? `已选星牌：《${picked.title}》` : "请先点击下方手牌挑选 1 张星象牌",
        ),
      );

      shell.refs.composerFoot.replaceChildren(
        el(
          "span",
          "v20pt-muted",
          picked && Array.isArray(picked.tags)
            ? `意象灵感：${picked.tags.slice(0, 5).join(" · ")}`
            : "提示：线索太直白全员猜中得 0 分，太隐晦无人猜中亦得 0 分！",
        ),
        el("span", "v20pt-dx-char-count", `${clueLen} / ${maxLen}`),
      );

      shell.refs.storySubmitBtn.disabled = busy || !picked || clueLen === 0 || clueLen > maxLen;
      shell.refs.inspireBtn.disabled = busy || !hand.length;
    }

    async function submitDixitStory() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!g || g.phase !== "storyteller_pick" || !g.is_viewer_storyteller || !g.can_act || busy) {
        return;
      }
      const clue = String(dxClueDraft || "").trim();
      if (!dxSelectedHandCardId) {
        host.showToast?.("请先从手牌中选择一张星象牌");
        return;
      }
      if (!clue) {
        host.showToast?.("请写下一句诗意线索，或点击「灵感一闪」");
        return;
      }
      playSound("chime");
      const res = await sendAction(
        { action: "submit_story", card_id: dxSelectedHandCardId, clue },
        "提交故事线索失败",
      );
      if (res) {
        dxSelectedHandCardId = "";
        dxClueDraft = "";
        if (shell?.refs?.clueInput) shell.refs.clueInput.value = "";
      }
    }

    function openDixitZoom(card) {
      if (!card) return;
      dxZoomCard = card;
      attachKeydown();
      playSound("click");
      invalidate("starlight_dixit");
      render();
    }

    function buildDixitTarotCard(card, opts = {}) {
      const {
        interactive = false,
        selected = false,
        isStoryteller = false,
        isMine = false,
        isVoted = false,
        slotLabel = "",
        footerText = "",
        footerBtnLabel = "",
        footerBtnDisabled = false,
        onSelect = null,
        onAction = null,
        voters = null,
        ownerName = "",
        decoyBonusText = "",
        size = "hand",
      } = opts;

      const cardEl = el(
        "div",
        `v20pt-dx-card is-${size}${interactive ? " is-clickable" : ""}${selected ? " is-selected" : ""}${isStoryteller ? " is-storyteller-reveal" : ""}${isMine ? " is-mine" : ""}${isVoted ? " is-voted" : ""}`,
      );

      const artWrap = el("div", "v20pt-dx-art-wrap");
      const cvW = size === "table" ? 210 : 176;
      const cvH = size === "table" ? 294 : 246;
      const cv = buildDixitCanvasNode(card, "v20pt-dx-card-canvas", cvW, cvH);
      artWrap.append(cv);

      // Top overlay badges
      if (slotLabel) {
        artWrap.append(el("span", "v20pt-dx-slot-badge", slotLabel));
      }
      if (isStoryteller) {
        artWrap.append(el("span", "v20pt-dx-crown-badge", "👑 讲述者真牌"));
      } else if (isMine) {
        artWrap.append(el("span", "v20pt-dx-mine-badge", "自己的牌 · 不可投"));
      } else if (isVoted) {
        artWrap.append(el("span", "v20pt-dx-voted-badge", "✓ 你投了这张"));
      } else if (selected) {
        artWrap.append(el("span", "v20pt-dx-picked-badge", "✦ 已选中"));
      }

      // Magnifying glass zoom button
      const zoomBtn = el("button", "v20pt-dx-zoom-btn", "🔍");
      zoomBtn.type = "button";
      zoomBtn.title = "放大鉴赏星象牌";
      zoomBtn.setAttribute("aria-label", `放大查看 ${card.title || "星象牌"}`);
      zoomBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        openDixitZoom(card);
      });
      artWrap.append(zoomBtn);

      if (interactive && typeof onSelect === "function") {
        artWrap.addEventListener("click", () => {
          playSound("click");
          onSelect(card);
        });
      }

      // Caption & meta footer
      const foot = el("div", "v20pt-dx-card-foot");
      foot.append(el("div", "v20pt-dx-card-title", card.title || "星象牌"));

      if (ownerName) {
        foot.append(
          el(
            "div",
            `v20pt-dx-owner-line${isStoryteller ? " is-gold" : ""}`,
            isStoryteller ? `讲述者：${ownerName}` : `迷惑牌：${ownerName}`,
          ),
        );
      }

      if (Array.isArray(voters)) {
        const vRow = el("div", "v20pt-dx-voters-row");
        if (!voters.length) {
          vRow.append(el("span", "v20pt-dx-voter-none", "无人投票"));
        } else {
          voters.forEach((v) => {
            vRow.append(el("span", "v20pt-dx-voter-pill", `🗳 ${shortName(v.name, 6)}`));
          });
        }
        if (decoyBonusText) {
          vRow.append(el("span", "v20pt-dx-bonus-pill", decoyBonusText));
        }
        foot.append(vRow);
      } else if (footerText) {
        foot.append(el("div", "v20pt-dx-card-sub", footerText));
      }

      if (footerBtnLabel && typeof onAction === "function") {
        const actBtn = el(
          "button",
          `v20pt-btn v20pt-btn-xs v20pt-dx-card-cta${selected ? " v20pt-btn-primary" : " v20pt-btn-brass"}`,
          footerBtnLabel,
        );
        actBtn.type = "button";
        actBtn.disabled = footerBtnDisabled;
        actBtn.addEventListener("click", (ev) => {
          ev.stopPropagation();
          onAction(card);
        });
        foot.append(actBtn);
      }

      cardEl.append(artWrap, foot);
      return cardEl;
    }

    function renderStarlightDixit(sh, room) {
      const g = room.game;
      sh.rulesDrawer.hidden = !rulesOpen;
      sh.rulesBtn.setAttribute("aria-expanded", rulesOpen ? "true" : "false");

      if (!g || room.status === "waiting") {
        dxZoomCard = null;
        detachKeydown();
        sh.lobby.hidden = false;
        sh.playWrap.hidden = true;
        sh.refs.modal.hidden = true;
        const lOpts = lobbyOpts.starlight_dixit;
        const lKey = `lobby:${lobbyVisitorsSig(room)}:${lOpts.fill_ai}:${lOpts.target_players}:${lOpts.target_score}:${lOpts.max_rounds}:${busy ? 1 : 0}:${rulesOpen ? 1 : 0}`;
        if (renderKeys.starlight_dixit !== lKey) {
          renderKeys.starlight_dixit = lKey;
          renderLobby(sh, room, "starlight_dixit");
        }
        return;
      }

      sh.lobby.hidden = true;
      sh.playWrap.hidden = false;

      // Reset selections cleanly when round or phase changes
      const tSig = `${room.room_id || ""}:${g.round}:${g.phase}:${g.storyteller_id || ""}`;
      if (dxTurnSig !== tSig) {
        dxTurnSig = tSig;
        dxSelectedHandCardId = "";
        dxSelectedVoteCardId = "";
        dxInspireCount = 0;
        if (g.phase === "storyteller_pick") {
          dxClueDraft = "";
          if (sh.refs.clueInput) sh.refs.clueInput.value = "";
        }
      }

      const players = Array.isArray(g.players) ? g.players : [];
      const myHand = Array.isArray(g.my_hand) ? g.my_hand : [];
      const tableCards = Array.isArray(g.table_cards) ? g.table_cards : [];
      const roundHistory = Array.isArray(g.round_history) ? g.round_history : [];

      const key = JSON.stringify([
        room.room_id || room.id || "",
        room.status || "",
        g.round,
        g.phase,
        g.move_count,
        g.clue,
        g.can_act,
        g.finished,
        g.my_submitted_card_id,
        g.my_vote_card_id,
        g.decoy_progress?.submitted,
        g.vote_progress?.voted,
        myHand.map((c) => c.id),
        tableCards.map((c) => `${c.id}:${c.vote_count ?? ""}`),
        players.map((p) => `${p.id}:${p.score}:${p.has_submitted ? 1 : 0}:${p.has_voted ? 1 : 0}`),
        dxSelectedHandCardId,
        dxSelectedVoteCardId,
        dxZoomCard ? dxZoomCard.id : "",
        rulesOpen,
        busy,
      ]);

      if (renderKeys.starlight_dixit === key) {
        updateDixitComposerMeta();
        return;
      }
      renderKeys.starlight_dixit = key;

      const phaseNames = {
        storyteller_pick: "讲述者出题",
        decoy_pick: "挑选迷惑牌",
        voting: "匿名展台投票",
        round_result: "本轮揭晓",
        finished: "终局加冕",
      };

      renderCommonActiveChrome(sh, room, g, "starlight_dixit", [
        { text: `第 ${g.round}/${g.max_rounds} 轮`, cls: "is-gold" },
        { text: `目标 ${g.target_score} 分`, cls: "" },
        { text: phaseNames[g.phase] || g.phase, cls: "is-violet" },
        { text: `牌库 ${g.deck_remaining ?? 0}`, cls: "" },
      ]);

      // 1. Animated Score Track toward Target Score
      sh.refs.scoreTrack.replaceChildren();
      players.forEach((p, idx) => {
        const inkIdx = idx % 6;
        const pCard = el(
          "div",
          `v20pt-dx-player${p.is_storyteller ? " is-storyteller" : ""}${p.id === g.viewer_id ? " is-me" : ""}${p.is_winner ? " is-winner" : ""}`,
        );
        const top = el("div", "v20pt-dx-player-top");
        const nameWrap = el("div", "v20pt-dx-player-name-wrap");
        nameWrap.append(
          el("span", `v20pt-ink-dot v20pt-ink-${inkIdx}`),
          el("span", "v20pt-dx-player-name", shortName(p.name, 7)),
        );
        if (p.is_storyteller) nameWrap.append(el("span", "v20pt-mini-tag is-gold", "👑 讲述"));
        else if (p.id === g.viewer_id) nameWrap.append(el("span", "v20pt-mini-tag", "你"));
        else if (p.is_ai) nameWrap.append(el("span", "v20pt-mini-tag is-ai", "AI"));

        const scoreWrap = el("div", "v20pt-dx-score-num");
        scoreWrap.append(el("strong", "", String(p.score ?? 0)), el("span", "v20pt-muted", `/${g.target_score}`));
        if (p.round_points !== null && p.round_points !== undefined && p.round_points > 0) {
          scoreWrap.append(el("span", "v20pt-dx-delta", `+${p.round_points}`));
        }
        top.append(nameWrap, scoreWrap);

        const prog = el("progress", "v20pt-progress is-dixit");
        prog.value = clamp(Number(p.score) || 0, 0, Math.max(1, Number(g.target_score) || 20));
        prog.max = Math.max(1, Number(g.target_score) || 20);

        let stLabel = `手牌 ${p.hand_count ?? 0}`;
        if (g.phase === "storyteller_pick") {
          stLabel = p.is_storyteller ? "✦ 构思诗意线索中…" : "静候出题";
        } else if (g.phase === "decoy_pick") {
          stLabel = p.is_storyteller
            ? "✓ 已出题"
            : (p.has_submitted ? "✓ 已暗置迷惑牌" : "挑选迷惑牌中…");
        } else if (g.phase === "voting") {
          stLabel = p.is_storyteller
            ? "👑 本轮不投票"
            : (p.has_voted ? "✓ 已投票" : "鉴赏投票中…");
        } else if (g.phase === "round_result" || g.phase === "finished") {
          stLabel = p.decoy_bonus > 0
            ? `本轮 +${p.round_points ?? 0}（含诱票 +${p.decoy_bonus}）`
            : `本轮 +${p.round_points ?? 0} 分`;
        }

        pCard.append(top, prog, el("div", "v20pt-dx-player-status", stLabel));
        sh.refs.scoreTrack.append(pCard);
      });

      // 2. Poetic Clue Banner
      const cb = sh.refs.clueBanner;
      cb.replaceChildren();
      cb.className = "v20pt-dx-clue-banner";
      if (g.clue) {
        cb.classList.add("has-clue");
        cb.append(
          el("div", "v20pt-dx-clue-kicker", `✦ 第 ${g.round} 轮星语线索 · 讲述者 ${g.storyteller_name}`),
          el("blockquote", "v20pt-dx-clue-quote", `「${g.clue}」`),
        );
        if (g.phase === "decoy_pick") {
          const dp = g.decoy_progress || { submitted: 0, total: Math.max(1, players.length - 1) };
          const waitHint = g.is_viewer_storyteller
            ? " · 你是本轮讲述者，静候众人暗置迷惑牌"
            : g.my_submitted_card_id
              ? " · ✓ 你已暗置迷惑牌，静候其余玩家"
              : " · 请从下方手牌挑选 1 张迷惑牌！";
          cb.append(el("div", "v20pt-dx-clue-sub", `迷惑牌暗置进度：${dp.submitted}/${dp.total}${waitHint}`));
        } else if (g.phase === "voting") {
          const vp = g.vote_progress || { voted: 0, total: Math.max(1, players.length - 1) };
          cb.append(el("div", "v20pt-dx-clue-sub", `匿名投票进度：${vp.voted}/${vp.total} · 找出讲述者的真牌！`));
        }
      } else {
        cb.classList.add("is-waiting");
        cb.append(
          el("div", "v20pt-dx-clue-kicker", `✦ 第 ${g.round} 轮 · 讲述者 ${g.storyteller_name}`),
          el(
            "div",
            "v20pt-dx-clue-wait",
            g.is_viewer_storyteller && g.can_act
              ? "你是本轮讲述者！请从手牌挑选 1 张星象牌，并写下一句诗意线索。"
              : `正在等待讲述者 ${g.storyteller_name} 挑选星象牌并赐予诗意线索…`,
          ),
        );
      }

      // 3. Round Result Outcome Banner + Next Round CTA
      const ob = sh.refs.outcomeBanner;
      if ((g.phase === "round_result" || g.phase === "finished") && g.round_summary) {
        const rs = g.round_summary;
        const badgeMap = {
          partial_correct: { label: "✦ 恰到好处的共鸣 · +3 满分", cls: "is-gold" },
          all_correct: { label: "☀️ 线索太直白 · 全员识破", cls: "is-info" },
          none_correct: { label: "🌑 线索过于隐晦 · 无人猜中", cls: "is-cinnabar" },
        };
        const bm = badgeMap[rs.outcome] || badgeMap.partial_correct;
        ob.hidden = false;
        ob.replaceChildren();
        const obCopy = el("div", "v20pt-dx-outcome-copy");
        obCopy.append(
          el("span", `v20pt-pill ${bm.cls}`, bm.label),
          el("div", "v20pt-dx-outcome-text", rs.outcome_text || ""),
        );
        ob.append(obCopy);
        if (g.phase === "round_result" && g.can_act) {
          const nextBtn = el("button", "v20pt-btn v20pt-btn-primary", `开启第 ${g.round + 1} 轮 ➔`);
          nextBtn.type = "button";
          nextBtn.disabled = busy;
          nextBtn.addEventListener("click", () => {
            playSound("chime");
            sendAction({ action: "next_round" }, "开启下一轮失败");
          });
          ob.append(nextBtn);
        }
      } else {
        ob.hidden = true;
      }

      // 4. Storyteller Composer (visible only for Storyteller in storyteller_pick)
      const showComposer = Boolean(g.phase === "storyteller_pick" && g.is_viewer_storyteller && g.can_act);
      sh.refs.composer.hidden = !showComposer;
      if (showComposer) {
        sh.refs.clueInput.maxLength = Number(g.max_clue_chars) || 60;
        sh.refs.clueInput.disabled = busy;
        updateDixitComposerMeta();
      }

      // 5. Table Gallery (voting / round_result / finished)
      const tblSec = sh.refs.tableSection;
      tblSec.replaceChildren();
      if (tableCards.length > 0) {
        const head = el("div", "v20pt-sec-head");
        const titleText = g.phase === "voting"
          ? "🌌 匿名星象展台 · 寻找讲述者的真牌"
          : "✨ 本轮星象展台揭晓";
        const metaText = g.phase === "voting"
          ? (g.is_viewer_storyteller
            ? "你是本轮讲述者，静候众人投票"
            : g.my_vote_card_id
              ? "✓ 你已完成投票，等待其余玩家"
              : "点击非自己提交的星象牌即可投票")
          : `共 ${tableCards.length} 张展台星牌`;
        head.append(el("h3", "v20pt-sec-title", titleText), el("span", "v20pt-sec-meta", metaText));

        const grid = el("div", "v20pt-dx-table-grid");
        tableCards.forEach((card) => {
          const isReveal = g.phase === "round_result" || g.phase === "finished";
          const canVote = Boolean(g.phase === "voting" && card.can_vote && g.can_act && !busy);
          const isSelected = canVote && dxSelectedVoteCardId === card.id;
          const isVoted = g.my_vote_card_id === card.id;
          const decoyCount = isReveal && !card.is_storyteller_card && Array.isArray(card.voters)
            ? card.voters.length
            : 0;

          const cardNode = buildDixitTarotCard(card, {
            size: "table",
            interactive: canVote,
            selected: isSelected,
            isStoryteller: Boolean(isReveal && card.is_storyteller_card),
            isMine: Boolean(!isReveal && card.is_mine),
            isVoted,
            slotLabel: card.slot_label || "",
            ownerName: isReveal ? (card.owner_name || "") : "",
            voters: isReveal ? (card.voters || []) : null,
            decoyBonusText: decoyCount > 0 ? `+${decoyCount} 诱票分` : "",
            footerText: !isReveal
              ? (card.is_mine
                ? "你提交的牌（不可投票）"
                : isVoted
                  ? "✓ 已投出你的星徽"
                  : g.is_viewer_storyteller
                    ? "静候众人投票…"
                    : "点击放大或直接投票")
              : "",
            footerBtnLabel: canVote ? (isSelected ? "✦ 确认投给这张" : `投给 ${card.slot_label || "此牌"}`) : "",
            footerBtnDisabled: busy,
            onSelect: (c) => {
              dxSelectedVoteCardId = dxSelectedVoteCardId === c.id ? "" : c.id;
              invalidate("starlight_dixit");
              render();
            },
            onAction: (c) => {
              playSound("place");
              sendAction({ action: "vote_card", card_id: c.id }, "投票失败");
            },
          });
          grid.append(cardNode);
        });
        tblSec.append(head, grid);
      }

      // 6. Round Score Breakdown Cards (round_result / finished)
      const bdSec = sh.refs.breakdownSection;
      bdSec.replaceChildren();
      if ((g.phase === "round_result" || g.phase === "finished") && g.round_summary?.breakdown) {
        const bd = g.round_summary.breakdown;
        const box = el("div", "v20pt-card-box");
        const head = el("div", "v20pt-sec-head");
        head.append(
          el("h3", "v20pt-sec-title", "🏅 本轮得分明细"),
          el("span", "v20pt-sec-meta", `真牌：《${g.round_summary.storyteller_card_title || ""}》`),
        );
        const grid = el("div", "v20pt-dx-bd-grid");
        players.forEach((p) => {
          const item = bd[p.id];
          if (!item) return;
          const row = el("div", `v20pt-dx-bd-row${item.is_storyteller ? " is-st" : ""}`);
          const left = el("div", "v20pt-dx-bd-left");
          left.append(
            el("span", "v20pt-dx-bd-name", p.name),
            el(
              "span",
              "v20pt-dx-bd-role",
              item.is_storyteller
                ? "👑 讲述者"
                : (item.guessed_correctly ? "🎯 猜中真牌" : "未猜中"),
            ),
          );
          const badges = el("div", "v20pt-dx-bd-badges");
          if (item.base_points > 0) {
            badges.append(el("span", "v20pt-pill is-gold", `基础 +${item.base_points}`));
          } else {
            badges.append(el("span", "v20pt-pill", "基础 +0"));
          }
          if (item.decoy_bonus > 0) {
            badges.append(el("span", "v20pt-pill is-emerald", `诱票 +${item.decoy_bonus}`));
          }
          badges.append(el("span", "v20pt-pill is-violet", `总分 ${item.total_score}`));
          row.append(left, badges);
          grid.append(row);
        });
        box.append(head, grid);
        bdSec.append(box);
      }

      // 7. Player Hand Gallery (my_hand)
      const handSec = sh.refs.handSection;
      handSec.replaceChildren();
      if (myHand.length > 0 && !g.finished) {
        const isPickStory = g.phase === "storyteller_pick" && g.is_viewer_storyteller && g.can_act;
        const isPickDecoy = g.phase === "decoy_pick" && !g.is_viewer_storyteller && g.can_act;
        const head = el("div", "v20pt-sec-head");
        head.append(
          el("h3", "v20pt-sec-title", `🃏 你的星象手牌（${myHand.length} 张）`),
          el(
            "span",
            "v20pt-sec-meta",
            isPickStory
              ? "点击挑选 1 张作为本轮主题牌"
              : isPickDecoy
                ? "点击最贴合线索的星象牌作为迷惑牌提交"
                : "点击 🔍 可放大细赏每张星象塔罗",
          ),
        );

        const hGrid = el("div", "v20pt-dx-hand-grid");
        myHand.forEach((card) => {
          const selectable = isPickStory || isPickDecoy;
          const isSel = selectable && dxSelectedHandCardId === card.id;
          const tagsPreview = Array.isArray(card.tags) ? card.tags.slice(0, 3).join(" · ") : "";

          const node = buildDixitTarotCard(card, {
            size: "hand",
            interactive: selectable,
            selected: isSel,
            footerText: tagsPreview,
            footerBtnLabel: isPickDecoy ? (isSel ? "✦ 确认暗置迷惑牌" : "选作迷惑牌") : "",
            footerBtnDisabled: busy,
            onSelect: (c) => {
              dxSelectedHandCardId = dxSelectedHandCardId === c.id ? "" : c.id;
              invalidate("starlight_dixit");
              render();
            },
            onAction: (c) => {
              playSound("place");
              sendAction({ action: "submit_decoy", card_id: c.id }, "提交迷惑牌失败");
            },
          });
          hGrid.append(node);
        });

        handSec.append(head, hGrid);
      }

      // 8. Round History Archive (in finished or after round 1)
      const histSec = sh.refs.historySection;
      histSec.replaceChildren();
      if (roundHistory.length > 0 && (g.finished || roundHistory.length > 1)) {
        const box = el("div", "v20pt-card-box");
        box.append(el("h3", "v20pt-sec-title", "📖 星语诗集回顾"));
        const list = el("div", "v20pt-dx-hist-list");
        roundHistory.forEach((h) => {
          const item = el("div", "v20pt-dx-hist-item");
          item.append(
            el("span", "v20pt-pill is-gold", `第 ${h.round} 轮`),
            el("span", "v20pt-dx-hist-clue", `「${h.clue || ""}」`),
            el("span", "v20pt-muted", `${h.storyteller_name || ""} · 《${h.storyteller_card_title || ""}》`),
          );
          list.append(item);
        });
        box.append(list);
        histSec.append(box);
      }

      // 9. Zoom Lightbox Modal
      if (dxZoomCard) {
        sh.refs.modal.hidden = false;
        renderDixitCardToCanvas(sh.refs.modalCanvas, dxZoomCard, 340, 476);
        sh.refs.modalTitle.textContent = `《${dxZoomCard.title || "星象牌"}》`;
        sh.refs.modalTags.replaceChildren();
        (dxZoomCard.tags || []).forEach((tg) => {
          sh.refs.modalTags.append(el("span", "v20pt-pill is-gold", tg));
        });
      } else {
        sh.refs.modal.hidden = true;
      }
    }

    /* ========================================================================
       Animation Loop, Lifecycle & Public Module Contract
       ======================================================================== */

    function shouldAnimateActive() {
      const room = host.getRoom?.();
      const g = room?.game;
      if (!room || !g) return false;
      if (room.game_type === "fake_artist") {
        if (faReplay) return true;
        if (!isLite() && faPulseStrokeId && performance.now() < faPulseUntil) return true;
        if (!isLite() && faDraftPoints.length >= 2 && g.phase === "drawing" && g.can_act) return true;
      }
      return false;
    }

    function ensureRaf() {
      if (rafId || !shouldAnimateActive()) return;
      const tick = (now) => {
        if (!shouldAnimateActive()) {
          rafId = 0;
          redrawActiveCanvas();
          return;
        }
        const room = host.getRoom?.();
        if (room?.game_type === "fake_artist") {
          drawFakeArtistCanvas(now);
        }
        rafId = window.requestAnimationFrame(tick);
      };
      rafId = window.requestAnimationFrame(tick);
    }

    function stopAllEffects() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      faReplay = null;
      faPulseStrokeId = 0;
      faPulseUntil = 0;
      faIsPointerDown = false;
      faActivePointerId = null;
      detachKeydown();
    }

    function redrawActiveCanvas() {
      const room = host.getRoom?.();
      if (!room?.game) return;
      if (room.game_type === "fake_artist") {
        drawFakeArtistCanvas(performance.now());
      } else if (room.game_type === "starlight_dixit" && dxZoomCard && shell?.refs?.modalCanvas) {
        renderDixitCardToCanvas(shell.refs.modalCanvas, dxZoomCard, 340, 476);
      }
      if (shouldAnimateActive()) ensureRaf();
    }

    function resetLocalState() {
      stopAllEffects();
      celebratedKey = "";
      rulesOpen = false;
      Object.keys(renderKeys).forEach((k) => { renderKeys[k] = ""; });

      faWordHidden = false;
      faBrushWidth = 4.0;
      faDraftPoints = [];
      faTurnSig = "";
      faHighlightPlayerId = "";
      faShowReference = false;
      faLastStrokeCount = 0;
      faLastPhase = "";
      faMatchRoomId = "";
      faGuessDraft = "";
      faGuessTurnSig = "";

      dxSelectedHandCardId = "";
      dxSelectedVoteCardId = "";
      dxClueDraft = "";
      dxInspireCount = 0;
      dxTurnSig = "";
      dxZoomCard = null;
      dixitBitmapCache.clear();

      shell = null;
    }

    function render() {
      const room = host.getRoom?.();
      const t = room?.game_type;
      const stage = document.getElementById("v20Stage");

      if (!V20_PARTY_GAMES.includes(t)) {
        stopAllEffects();
        dxZoomCard = null;
        faHighlightPlayerId = "";
        faShowReference = false;
        faLastStrokeCount = 0;
        faLastPhase = "";
        faMatchRoomId = "";
        if (stage && stage.dataset.v20Owner === "v20_party") {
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

      if (t === "fake_artist") renderFakeArtist(sh, room);
      else if (t === "starlight_dixit") renderStarlightDixit(sh, room);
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

  window.GameCompanionV20_PARTY = {
    createModule,
    create: createModule,
  };
})();
