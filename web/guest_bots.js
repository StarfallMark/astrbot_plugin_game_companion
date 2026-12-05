(() => {
  "use strict";

  const STARLIGHT_NAMES = [
    "星澜",
    "莫离",
    "白夜",
    "观星客",
    "璃月",
    "苍穹",
    "绯羽",
    "暮雪",
  ];

  const CURATED_PLAYSTYLES = [
    {
      id: "preset:calm",
      name: "冷静推理派",
      prompt: "冷静缜密的观测台谋士，善于读局推理与捕捉细节，发言简洁克制、偶尔点破关键漏洞。",
    },
    {
      id: "preset:tsundere",
      name: "毒舌护短派",
      prompt: "嘴硬心软的毒舌挚友，喜欢在棋牌桌上精准吐槽调侃，但关键时刻极其讲义气、暗中护短。",
    },
    {
      id: "preset:gambler",
      name: "豪爽赌圣派",
      prompt: "气场十足的星穹赌圣，出手果敢豪迈、热爱心理博弈与虚张声势，发言潇洒带点江湖气。",
    },
    {
      id: "preset:energetic",
      name: "元气整活派",
      prompt: "元气满满的氛围担当，热爱脑洞整活与互动接梗，输赢都能笑出声，把牌桌气氛炒到最热。",
    },
  ];

  const CUSTOM_PRESET_VALUE = "__custom__";
  const MAX_PERSONA_LEN = 200;

  function detectGuestKind(entry) {
    if (!entry || typeof entry !== "object") return "";
    const kind = String(entry.bot_kind || "").trim().toLowerCase();
    if (kind === "external") return "external";
    if (kind === "local_guest" || kind === "local") return "local_guest";
    if (entry.is_bot_guest || entry.role === "guest_bot") return "local_guest";
    return "";
  }

  function formatCountdown(seconds) {
    const safe = Math.max(0, Math.floor(Number(seconds) || 0));
    if (safe <= 0) return "已过期";
    const hours = Math.floor(safe / 3600);
    const mins = Math.floor((safe % 3600) / 60);
    const secs = safe % 60;
    const pad = (n) => String(n).padStart(2, "0");
    if (hours > 0) return `剩余 ${hours}:${pad(mins)}:${pad(secs)}`;
    return `剩余 ${pad(mins)}:${pad(secs)}`;
  }

  function makeIconOrGlyph(iconName, fallbackGlyph) {
    if (typeof window !== "undefined" && window.lucide?.createIcons) {
      const icon = document.createElement("i");
      icon.setAttribute("data-lucide", iconName);
      icon.setAttribute("aria-hidden", "true");
      return icon;
    }
    const span = document.createElement("span");
    span.className = "gb-glyph-fallback";
    span.setAttribute("aria-hidden", "true");
    span.textContent = fallbackGlyph;
    return span;
  }

  function deriveFallbackBaseUrl() {
    try {
      if (typeof window !== "undefined" && window.location?.href) {
        return new URL("../../", window.location.href).toString().replace(/\/+$/, "");
      }
    } catch (_error) {
      // Fall back to origin below
    }
    if (typeof window !== "undefined" && window.location?.origin) {
      return String(window.location.origin).replace(/\/+$/, "");
    }
    return "";
  }

  function deriveBaseUrlFromJoin(joinUrl) {
    const clean = String(joinUrl || "").trim();
    if (!clean) return "";
    return clean.replace(/\/api\/bot\/join\/?$/i, "").replace(/\/+$/, "");
  }

  function createModule(host) {
    let dialogEl = null;
    let els = null;
    let activeTab = "local";
    let latestRoom = host?.getRoom?.() || null;
    let nameCycleIndex = 0;

    let optionsLoaded = false;
    let optionsLoading = false;
    let rosterSource = "room";
    let addBusy = false;
    let inviteBusy = false;
    const removingNumbers = new Set();

    let optionsData = {
      enabled: true,
      allow_external_api: true,
      max_guest_bots_per_room: 4,
      available_providers: [],
      available_personas: [],
      guest_bots: [],
      active_invites: [],
    };

    let activeInvite = null;
    let countdownTimer = 0;
    let lastRosterRenderKey = "";
    const presetPromptMap = new Map();

    function getVisitorToken() {
      return String(host?.getVisitorToken?.() || "");
    }

    function showToast(message) {
      if (typeof host?.showToast === "function") {
        host.showToast(message);
      }
    }

    function refreshIcons() {
      if (typeof host?.icons === "function") {
        host.icons();
      } else if (typeof window !== "undefined" && window.lucide?.createIcons) {
        window.lucide.createIcons();
      }
    }

    async function apiGet(action, query = "") {
      if (typeof host?.request === "function") {
        return host.request("GET", `${action}${query}`);
      }
      if (typeof host?.endpoint === "function") {
        const res = await window.fetch(host.endpoint(action, query), { cache: "no-store" });
        let data = null;
        try { data = await res.json(); } catch (_err) { data = null; }
        if (!res.ok || data?.status === "error") {
          throw new Error(data?.message || data?.error || "请求失败");
        }
        return data?.data ?? data;
      }
      throw new Error("未配置房间请求通道");
    }

    async function apiPost(action, payload) {
      if (typeof host?.request === "function") {
        return host.request("POST", action, payload);
      }
      if (typeof host?.endpoint === "function") {
        const res = await window.fetch(host.endpoint(action), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload || {}),
          cache: "no-store",
        });
        let data = null;
        try { data = await res.json(); } catch (_err) { data = null; }
        if (!res.ok || data?.status === "error") {
          throw new Error(data?.message || data?.error || "请求失败");
        }
        return data?.data ?? data;
      }
      throw new Error("未配置房间请求通道");
    }

    function buildDefaultAgentPrompt(baseUrl, joinUrl, code) {
      const room = latestRoom || host?.getRoom?.() || null;
      const gameLabel = (typeof host?.gameLabel === "function" ? host.gameLabel() : "")
        || room?.game_label
        || room?.game_type
        || "星光游戏台";
      const safeBase = baseUrl || deriveFallbackBaseUrl() || "<服务器地址>";
      const safeJoin = joinUrl || `${safeBase}/api/bot/join`;
      return [
        `请作为独立玩家加入「星光游戏台」联机房间并参与对局（当前游戏：${gameLabel}）：`,
        `0. 完整协议 Skill 文档：GET ${safeBase}/api/bot/skill.md`,
        `1. 调用 POST ${safeJoin}`,
        `   Body JSON: {"invite_code": "${code}", "name": "你的名字", "persona": "一句话人设", "auto_seat": true}`,
        `2. 保存返回的 bot_token，随后事件驱动长轮询 GET ${safeBase}/api/bot/<bot_token>/state?wait=25 等待轮到你行动（can_act == true）或对局结束。`,
        `3. 当 can_act 为 true 时，参考 legal_actions_hint 向 POST ${safeBase}/api/bot/<bot_token>/act 提交合法操作（可附带 "wait_next": 25 一步出招并等待下一回合）。`,
        `4. 防互聊死循环：绝不要和其他 Bot 在聊天室连续对话！仅在轮到自己行动且 chat_allowed_now 为 true 时可选调用 POST ${safeBase}/api/bot/<bot_token>/chat 发 1 句短吐槽；结束对局后调用 POST ${safeBase}/api/bot/<bot_token>/leave 离席。`,
        `5. 如需机器可读协议说明，可查询 GET ${safeBase}/api/bot/<bot_token>/guide。`,
      ].join("\n");
    }

    function normalizeInvite(raw, existing = null) {
      if (!raw || typeof raw !== "object") return null;
      const code = String(raw.invite_code || raw.code || "").trim();
      if (!code) return null;
      const baseUrl = String(
        raw.base_url
        || deriveBaseUrlFromJoin(raw.join_url)
        || (existing && existing.code === code ? existing.baseUrl : "")
        || deriveFallbackBaseUrl(),
      ).replace(/\/+$/, "");
      const joinUrl = String(
        raw.join_url
        || (existing && existing.code === code ? existing.joinUrl : "")
        || (baseUrl ? `${baseUrl}/api/bot/join` : ""),
      ).trim();
      const expiresIn = Math.max(0, Number(raw.expires_in ?? 0));
      const sameExisting = existing && existing.code === code ? existing : null;
      const astrbotCommand = String(
        raw.astrbot_command
        || sameExisting?.astrbotCommand
        || (baseUrl ? `/game 加入联机 ${baseUrl} ${code}` : `/game 加入联机 ${code}`),
      ).trim();
      const agentPrompt = String(
        raw.agent_prompt
        || sameExisting?.agentPrompt
        || buildDefaultAgentPrompt(baseUrl, joinUrl, code),
      ).trim();
      return {
        code,
        baseUrl,
        joinUrl,
        expiresAtMs: Date.now() + expiresIn * 1000,
        astrbotCommand,
        agentPrompt,
      };
    }

    function getInviteRemainingSeconds(invite) {
      if (!invite) return 0;
      return Math.max(0, Math.ceil((invite.expiresAtMs - Date.now()) / 1000));
    }

    async function copyToClipboard(text, successMessage) {
      const clean = String(text || "");
      if (!clean) return false;
      try {
        if (window.navigator?.clipboard?.writeText) {
          await window.navigator.clipboard.writeText(clean);
          showToast(successMessage);
          return true;
        }
      } catch (_error) {
        // Fall through to safe textarea selection fallback
      }
      try {
        const area = document.createElement("textarea");
        area.value = clean;
        area.setAttribute("readonly", "readonly");
        area.setAttribute("aria-hidden", "true");
        area.className = "gb-copy-buffer";
        const mountParent = dialogEl && dialogEl.open ? dialogEl : document.body;
        mountParent.appendChild(area);
        area.focus();
        area.select();
        const ok = typeof document.execCommand === "function" ? document.execCommand("copy") : false;
        area.remove();
        if (ok) {
          showToast(successMessage);
          return true;
        }
      } catch (_error) {
        // Show manual fallback toast below
      }
      showToast("复制失败，请手动选中文本复制");
      return false;
    }

    function collectGuestBots(room) {
      const personaByNumber = new Map();
      const modelByNumber = new Map();
      const optionBots = Array.isArray(optionsData.guest_bots) ? optionsData.guest_bots : [];
      optionBots.forEach((bot) => {
        if (bot && bot.number !== undefined && bot.number !== null) {
          if (bot.bot_persona) personaByNumber.set(Number(bot.number), String(bot.bot_persona));
          if (bot.bot_model_label) modelByNumber.set(Number(bot.number), String(bot.bot_model_label));
        }
      });

      const normalizeOptionBots = () => optionBots.map((b) => ({
        number: Number(b.number),
        name: String(b.name || b.display_name || `${b.number}号`).trim(),
        bot_kind: detectGuestKind(b) || "local_guest",
        bot_model_label: String(b.bot_model_label || "").trim(),
        bot_persona: String(b.bot_persona || "").trim(),
        online: b.online !== false,
        is_player: Boolean(b.is_player),
      }));

      if (rosterSource === "options" && optionsLoaded) {
        return normalizeOptionBots();
      }

      if (room && Array.isArray(room.visitors)) {
        return room.visitors
          .filter((v) => Boolean(detectGuestKind(v)))
          .map((v) => {
            const num = Number(v.number);
            return {
              number: num,
              name: String(v.display_name || v.name || `${num}号`).trim(),
              bot_kind: detectGuestKind(v),
              bot_model_label: String(v.bot_model_label || modelByNumber.get(num) || "").trim(),
              bot_persona: String(v.bot_persona || personaByNumber.get(num) || "").trim(),
              online: Boolean(v.online),
              is_player: Boolean(v.is_player),
            };
          });
      }

      if (room && Array.isArray(room.guest_bots)) {
        return room.guest_bots.map((b) => ({
          number: Number(b.number),
          name: String(b.name || b.display_name || `${b.number}号`).trim(),
          bot_kind: detectGuestKind(b) || "local_guest",
          bot_model_label: String(b.bot_model_label || "").trim(),
          bot_persona: String(b.bot_persona || "").trim(),
          online: b.online !== false,
          is_player: Boolean(b.is_player),
        }));
      }

      return normalizeOptionBots();
    }

    function pickNextStarlightName(currentValue = "") {
      const current = String(currentValue || "").trim();
      const taken = new Set(
        collectGuestBots(latestRoom).map((b) => String(b.name || "").trim()),
      );
      for (let step = 0; step < STARLIGHT_NAMES.length; step += 1) {
        const idx = (nameCycleIndex + step) % STARLIGHT_NAMES.length;
        const candidate = STARLIGHT_NAMES[idx];
        if (candidate !== current && !taken.has(candidate)) {
          nameCycleIndex = (idx + 1) % STARLIGHT_NAMES.length;
          return candidate;
        }
      }
      for (let step = 0; step < STARLIGHT_NAMES.length; step += 1) {
        const idx = (nameCycleIndex + step) % STARLIGHT_NAMES.length;
        const candidate = STARLIGHT_NAMES[idx];
        if (candidate !== current) {
          nameCycleIndex = (idx + 1) % STARLIGHT_NAMES.length;
          return candidate;
        }
      }
      const fallback = STARLIGHT_NAMES[nameCycleIndex % STARLIGHT_NAMES.length];
      nameCycleIndex = (nameCycleIndex + 1) % STARLIGHT_NAMES.length;
      return fallback;
    }

    function renderGuestBadge(member) {
      const kind = detectGuestKind(member);
      if (!kind) return null;
      const isExternal = kind === "external";
      const badge = document.createElement("span");
      badge.className = `gb-badge ${isExternal ? "is-external" : "is-local"}`;
      badge.textContent = isExternal ? "🤖 外部Bot" : "✦ 客座AI";
      const modelLabel = String(member?.bot_model_label || "").trim();
      badge.title = isExternal
        ? (modelLabel ? `外部联机 Bot · ${modelLabel}` : "外部跨实例联机 Bot")
        : (modelLabel ? `同机多模型 AI · ${modelLabel}` : "同机多模型 AI 嘉宾");
      badge.setAttribute("data-bot-kind", kind);
      return badge;
    }

    function setActiveTab(tab) {
      activeTab = tab === "external" ? "external" : "local";
      if (!els) return;
      const isLocal = activeTab === "local";
      els.tabLocal.classList.toggle("is-active", isLocal);
      els.tabLocal.setAttribute("aria-selected", isLocal ? "true" : "false");
      els.tabExternal.classList.toggle("is-active", !isLocal);
      els.tabExternal.setAttribute("aria-selected", isLocal ? "false" : "true");
      els.panelLocal.hidden = !isLocal;
      els.panelExternal.hidden = isLocal;
    }

    function setStatusBanner(message = "", kind = "info") {
      if (!els) return;
      const clean = String(message || "").trim();
      els.statusBanner.hidden = !clean;
      els.statusBanner.textContent = clean;
      els.statusBanner.classList.remove("is-info", "is-warn", "is-error");
      if (clean) {
        els.statusBanner.classList.add(`is-${kind}`);
      }
    }

    function updatePersonaCounter() {
      if (!els) return;
      const len = els.localPersona.value.length;
      els.personaCounter.textContent = `${len} / ${MAX_PERSONA_LEN}`;
      els.personaCounter.classList.toggle("is-near-limit", len >= MAX_PERSONA_LEN - 20);
    }

    function populateProviderSelect() {
      if (!els) return;
      const select = els.localProvider;
      const previous = select.value;
      select.replaceChildren();

      const defaultOpt = document.createElement("option");
      defaultOpt.value = "";
      defaultOpt.textContent = "跟随房间当前模型（默认）";
      select.appendChild(defaultOpt);

      const providers = Array.isArray(optionsData.available_providers)
        ? optionsData.available_providers
        : [];
      const seen = new Set();
      providers.forEach((p) => {
        if (!p || typeof p !== "object") return;
        const id = String(p.id || "").trim();
        if (!id || seen.has(id)) return;
        seen.add(id);
        const opt = document.createElement("option");
        opt.value = id;
        const model = String(p.model || "").trim();
        opt.textContent = String(p.label || (model ? `${id}（${model}）` : id));
        select.appendChild(opt);
      });

      if (previous && seen.has(previous)) {
        select.value = previous;
      } else {
        select.value = "";
      }
    }

    function populatePersonaSelect() {
      if (!els) return;
      const select = els.localPersonaPreset;
      const previous = select.value;
      presetPromptMap.clear();
      select.replaceChildren();

      const emptyOpt = document.createElement("option");
      emptyOpt.value = "";
      emptyOpt.textContent = "选择人格预设（选填，不填则使用默认人格）";
      select.appendChild(emptyOpt);

      const astrPersonas = Array.isArray(optionsData.available_personas)
        ? optionsData.available_personas
        : [];
      if (astrPersonas.length > 0) {
        const group = document.createElement("optgroup");
        group.label = "AstrBot 已配置人格";
        const seen = new Set();
        astrPersonas.forEach((p, idx) => {
          if (!p || typeof p !== "object") return;
          const rawId = String(p.id || p.name || `persona_${idx}`).trim();
          if (!rawId || seen.has(rawId)) return;
          seen.add(rawId);
          const value = `astrbot:${rawId}`;
          const opt = document.createElement("option");
          opt.value = value;
          opt.textContent = String(p.name || rawId);
          const prompt = String(p.prompt || "").trim().slice(0, MAX_PERSONA_LEN);
          presetPromptMap.set(value, prompt);
          group.appendChild(opt);
        });
        if (group.childElementCount > 0) {
          select.appendChild(group);
        }
      }

      const curatedGroup = document.createElement("optgroup");
      curatedGroup.label = "星穹精选风格";
      CURATED_PLAYSTYLES.forEach((style) => {
        const opt = document.createElement("option");
        opt.value = style.id;
        opt.textContent = style.name;
        presetPromptMap.set(style.id, style.prompt.slice(0, MAX_PERSONA_LEN));
        curatedGroup.appendChild(opt);
      });
      select.appendChild(curatedGroup);

      const customOpt = document.createElement("option");
      customOpt.value = CUSTOM_PRESET_VALUE;
      customOpt.textContent = "自定义人设";
      select.appendChild(customOpt);

      if (previous && (previous === CUSTOM_PRESET_VALUE || presetPromptMap.has(previous))) {
        select.value = previous;
      } else {
        select.value = "";
      }
    }

    function stopCountdownTimer() {
      if (countdownTimer) {
        window.clearInterval(countdownTimer);
        countdownTimer = 0;
      }
    }

    function renderInviteExpiry() {
      if (!els || !activeInvite) return;
      const remain = getInviteRemainingSeconds(activeInvite);
      els.inviteExpiry.textContent = formatCountdown(remain);
      els.inviteExpiry.classList.toggle("is-expiring", remain > 0 && remain <= 60);
      els.inviteExpiry.classList.toggle("is-expired", remain <= 0);
      els.inviteCard.classList.toggle("is-expired", remain <= 0);
      if (remain <= 0) {
        stopCountdownTimer();
      }
    }

    function startCountdownTimer() {
      stopCountdownTimer();
      if (!dialogEl?.open || !activeInvite) return;
      if (getInviteRemainingSeconds(activeInvite) <= 0) return;
      countdownTimer = window.setInterval(() => {
        if (!dialogEl?.open || !activeInvite) {
          stopCountdownTimer();
          return;
        }
        renderInviteExpiry();
      }, 1000);
    }

    function renderInviteCard() {
      if (!els) return;
      const extAllowed = optionsData.enabled !== false && optionsData.allow_external_api !== false;
      els.externalNotice.hidden = extAllowed;
      if (!extAllowed) {
        els.externalNotice.textContent = optionsData.enabled === false
          ? "当前插件配置已关闭客座 Bot 功能，请在 AstrBot 插件设置中开启。"
          : "当前插件配置未开启外部 Bot 联机接口（allow_external_api = false）。";
      }

      const guestBots = collectGuestBots(latestRoom);
      const maxBots = Math.max(1, Number(optionsData.max_guest_bots_per_room || 4));
      const atLimit = guestBots.length >= maxBots;
      els.createInviteBtn.disabled = inviteBusy || !extAllowed || atLimit;
      els.createInviteLabel.textContent = inviteBusy ? "正在生成联机邀请码…" : "生成外部 Bot 邀请码";

      if (!activeInvite) {
        els.inviteCard.hidden = true;
        stopCountdownTimer();
        return;
      }

      els.inviteCard.hidden = false;
      els.inviteCode.textContent = activeInvite.code;
      els.inviteBaseUrl.textContent = activeInvite.baseUrl || "当前房间服务器地址";
      els.inviteCmdPreview.textContent = activeInvite.astrbotCommand;
      renderInviteExpiry();
      startCountdownTimer();
    }

    function syncFormAvailability(guestCount) {
      if (!els) return;
      const maxBots = Math.max(1, Number(optionsData.max_guest_bots_per_room || 4));
      const enabled = optionsData.enabled !== false;
      const atLimit = guestCount >= maxBots;

      els.addLocalBtn.disabled = addBusy || !enabled || atLimit;
      els.addLocalLabel.textContent = addBusy
        ? "正在召唤 AI 嘉宾入座…"
        : atLimit
        ? `客座席位已满（${guestCount} / ${maxBots}）`
        : "邀请 AI 嘉宾入座";

      if (!enabled) {
        setStatusBanner("客座 Bot 功能已在插件配置中关闭。", "warn");
      } else if (atLimit) {
        setStatusBanner(`当前房间已达客座 Bot 上限（${guestCount} / ${maxBots}），可先移出一位再邀请。`, "info");
      } else if (!optionsLoading) {
        setStatusBanner("");
      }
    }

    function renderRoster(force = false) {
      if (!els) return;
      const guestBots = collectGuestBots(latestRoom);
      const maxBots = Math.max(1, Number(optionsData.max_guest_bots_per_room || 4));
      const remaining = Math.max(0, maxBots - guestBots.length);

      els.rosterHeading.textContent = `房内客座 Bot（${guestBots.length} / ${maxBots}）`;
      els.rosterCapTag.textContent = remaining > 0 ? `还可邀请 ${remaining} 位` : "已达上限";
      els.rosterCapTag.classList.toggle("is-full", remaining === 0);

      syncFormAvailability(guestBots.length);
      renderInviteCard();

      const key = JSON.stringify({
        bots: guestBots,
        removing: Array.from(removingNumbers).sort((a, b) => a - b),
      });
      if (!force && key === lastRosterRenderKey) return;
      lastRosterRenderKey = key;

      els.rosterList.replaceChildren();
      if (!guestBots.length) {
        const empty = document.createElement("div");
        empty.className = "gb-roster-empty";
        const star = document.createElement("span");
        star.className = "gb-empty-star";
        star.setAttribute("aria-hidden", "true");
        star.textContent = "✦";
        const title = document.createElement("strong");
        title.textContent = "当前房间暂无客座 Bot";
        const hint = document.createElement("p");
        hint.textContent = "可在上方添加同机多模型 AI 嘉宾，或生成联机码邀请外部 Bot 同台对局";
        empty.append(star, title, hint);
        els.rosterList.appendChild(empty);
        return;
      }

      guestBots.forEach((bot) => {
        const isExternal = bot.bot_kind === "external";
        const isRemoving = removingNumbers.has(bot.number);

        const row = document.createElement("article");
        row.className = `gb-roster-item ${isExternal ? "is-external" : "is-local"}`;

        const main = document.createElement("div");
        main.className = "gb-roster-main";

        const identity = document.createElement("div");
        identity.className = "gb-roster-identity";

        const dot = document.createElement("span");
        dot.className = `gb-online-dot ${bot.online ? "is-online" : "is-offline"}`;
        dot.setAttribute("aria-label", bot.online ? "在线" : "离线");
        dot.title = bot.online ? "在线" : "离线";

        const kindTag = document.createElement("span");
        kindTag.className = `gb-kind-badge ${isExternal ? "is-external" : "is-local"}`;
        kindTag.textContent = isExternal ? "🤖 外部Bot" : "✦ 同机AI";

        const nameEl = document.createElement("strong");
        nameEl.className = "gb-roster-name";
        nameEl.textContent = bot.name || `${bot.number}号`;

        identity.append(dot, kindTag, nameEl);

        if (Number.isFinite(bot.number) && bot.number > 0) {
          const numEl = document.createElement("span");
          numEl.className = "gb-roster-num";
          numEl.textContent = `${bot.number}号`;
          identity.appendChild(numEl);
        }

        const meta = document.createElement("div");
        meta.className = "gb-roster-meta";

        const modelTag = document.createElement("span");
        modelTag.className = "gb-model-tag";
        modelTag.textContent = bot.bot_model_label || (isExternal ? "外部自定义模型" : "跟随房间模型");

        const seatTag = document.createElement("span");
        seatTag.className = `gb-seat-tag ${bot.is_player ? "is-seated" : "is-spectating"}`;
        seatTag.textContent = bot.is_player ? "已入座" : "旁观中";

        meta.append(modelTag, seatTag);
        main.append(identity, meta);

        if (bot.bot_persona) {
          const personaEl = document.createElement("p");
          personaEl.className = "gb-roster-persona";
          personaEl.textContent = bot.bot_persona;
          personaEl.title = bot.bot_persona;
          main.appendChild(personaEl);
        }

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "gb-remove-btn";
        removeBtn.disabled = isRemoving;
        removeBtn.textContent = isRemoving ? "移出中…" : "移出房间";
        removeBtn.addEventListener("click", () => handleRemoveBot(bot));

        row.append(main, removeBtn);
        els.rosterList.appendChild(row);
      });
    }

    function updateTriggerButton(room) {
      const btn = document.getElementById("inviteBotBtn");
      if (!btn) return;
      if (!btn.dataset.gbBound) {
        btn.dataset.gbBound = "1";
        btn.addEventListener("click", () => {
          openDialog();
        });
      }
      if (room && room.guest_bots_enabled === false) {
        btn.hidden = true;
      } else if (room && room.guest_bots_enabled === true) {
        btn.hidden = false;
      }

      const guestCount = collectGuestBots(room).length;
      let countBadge = btn.querySelector(".gb-btn-count");
      if (!countBadge) {
        countBadge = document.createElement("span");
        countBadge.className = "gb-btn-count";
        countBadge.hidden = true;
        btn.appendChild(countBadge);
      }
      if (guestCount > 0) {
        countBadge.textContent = String(guestCount);
        countBadge.hidden = false;
        btn.classList.add("has-guests");
        btn.setAttribute("aria-label", `邀请其他 Bot 入座（当前 ${guestCount} 位客座 Bot）`);
      } else {
        countBadge.textContent = "";
        countBadge.hidden = true;
        btn.classList.remove("has-guests");
        btn.setAttribute("aria-label", "邀请其他 Bot 入座");
      }
    }

    async function loadOptions() {
      if (optionsLoading) return;
      const vt = getVisitorToken();
      if (!vt) {
        setStatusBanner("正在等待房间身份连接，请稍后重试。", "warn");
        return;
      }
      optionsLoading = true;
      if (!optionsLoaded) {
        setStatusBanner("正在读取可用模型、人格与客座信息…", "info");
      }
      try {
        const data = await apiGet("bots/options", `?visitor_token=${encodeURIComponent(vt)}`);
        optionsLoaded = true;
        if (data && typeof data === "object") {
          optionsData = {
            enabled: data.enabled !== false,
            allow_external_api: data.allow_external_api !== false,
            max_guest_bots_per_room: Math.max(1, Number(data.max_guest_bots_per_room || 4)),
            available_providers: Array.isArray(data.available_providers) ? data.available_providers : [],
            available_personas: Array.isArray(data.available_personas) ? data.available_personas : [],
            guest_bots: Array.isArray(data.guest_bots) ? data.guest_bots : [],
            active_invites: Array.isArray(data.active_invites) ? data.active_invites : [],
          };
          rosterSource = "options";
          if (optionsData.active_invites.length > 0) {
            const validInvites = optionsData.active_invites.filter((inv) => Number(inv?.expires_in ?? 1) > 0);
            const matchedCurrent = activeInvite
              ? validInvites.find((inv) => String(inv?.invite_code || inv?.code || "").trim() === activeInvite.code)
              : null;
            const freshest = matchedCurrent || validInvites.slice().sort(
              (a, b) => Number(b?.expires_in || 0) - Number(a?.expires_in || 0),
            )[0] || optionsData.active_invites[0];
            const normalized = normalizeInvite(freshest, activeInvite);
            if (normalized) {
              activeInvite = normalized;
            }
          } else {
            activeInvite = null;
          }
        }
        setStatusBanner("");
        populateProviderSelect();
        populatePersonaSelect();
        renderRoster(true);
        updateTriggerButton(latestRoom);
      } catch (error) {
        setStatusBanner(error?.message || "暂时无法读取客座 Bot 配置", "error");
      } finally {
        optionsLoading = false;
        renderRoster(true);
      }
    }

    async function handleAddLocalBot(event) {
      if (event) event.preventDefault();
      if (addBusy || !els) return;
      if (optionsData.enabled === false) {
        showToast("当前插件配置已关闭客座 Bot 功能");
        return;
      }
      const vt = getVisitorToken();
      if (!vt) {
        showToast("房间身份尚未就绪，请稍候再试");
        return;
      }
      const guestBots = collectGuestBots(latestRoom);
      const maxBots = Math.max(1, Number(optionsData.max_guest_bots_per_room || 4));
      if (guestBots.length >= maxBots) {
        showToast(`当前房间客座 Bot 已达上限（${maxBots} 位）`);
        return;
      }

      let name = els.localName.value.trim();
      if (!name) {
        name = pickNextStarlightName("");
        els.localName.value = name;
      }
      const providerId = els.localProvider.value || "";
      const persona = els.localPersona.value.trim().slice(0, MAX_PERSONA_LEN);

      addBusy = true;
      syncFormAvailability(guestBots.length);
      try {
        const res = await apiPost("bots/local/add", {
          visitor_token: vt,
          name,
          provider_id: providerId,
          persona,
          auto_seat: true,
        });
        if (Array.isArray(res?.guest_bots)) {
          optionsData.guest_bots = res.guest_bots;
          rosterSource = "options";
        }
        if (res?.room) {
          latestRoom = res.room;
          rosterSource = "room";
          host?.setRoom?.(res.room);
          host?.render?.();
        } else if (typeof host?.loadState === "function") {
          host.loadState().catch(() => {});
        }
        els.localName.value = "";
        host?.SoundFX?.chime?.();
        showToast(res?.message || `已邀请 AI 嘉宾「${name}」入座！`);
        renderRoster(true);
        updateTriggerButton(latestRoom);
      } catch (error) {
        showToast(error?.message || "邀请 AI 嘉宾失败");
      } finally {
        addBusy = false;
        renderRoster(true);
      }
    }

    async function handleCreateInvite() {
      if (inviteBusy || !els) return;
      if (optionsData.enabled === false || optionsData.allow_external_api === false) {
        showToast("外部 Bot 跨实例联机未开启");
        return;
      }
      const vt = getVisitorToken();
      if (!vt) {
        showToast("房间身份尚未就绪，请稍候再试");
        return;
      }

      inviteBusy = true;
      renderInviteCard();
      try {
        const res = await apiPost("bots/invite", {
          visitor_token: vt,
        });
        const normalized = normalizeInvite(res);
        if (!normalized) {
          throw new Error("服务器未返回有效的联机邀请码");
        }
        activeInvite = normalized;
        host?.SoundFX?.chime?.();
        showToast(`已生成外部 Bot 邀请码：${normalized.code}`);
        renderInviteCard();
      } catch (error) {
        showToast(error?.message || "生成联机邀请码失败");
      } finally {
        inviteBusy = false;
        renderInviteCard();
      }
    }

    async function handleRemoveBot(bot) {
      if (!bot || removingNumbers.has(bot.number)) return;
      const vt = getVisitorToken();
      if (!vt) {
        showToast("房间身份尚未就绪");
        return;
      }
      removingNumbers.add(bot.number);
      renderRoster(true);
      try {
        const res = await apiPost("bots/remove", {
          visitor_token: vt,
          visitor_number: bot.number,
        });
        if (Array.isArray(res?.guest_bots)) {
          optionsData.guest_bots = res.guest_bots;
          rosterSource = "options";
        } else {
          optionsData.guest_bots = (optionsData.guest_bots || []).filter(
            (item) => Number(item?.number) !== Number(bot.number),
          );
          rosterSource = "options";
        }
        if (res?.room) {
          latestRoom = res.room;
          rosterSource = "room";
          host?.setRoom?.(res.room);
          host?.render?.();
        } else if (typeof host?.loadState === "function") {
          host.loadState().catch(() => {});
        }
        host?.SoundFX?.click?.();
        showToast(res?.message || `已将「${bot.name || `${bot.number}号`}」移出房间`);
      } catch (error) {
        showToast(error?.message || "移出客座 Bot 失败");
      } finally {
        removingNumbers.delete(bot.number);
        renderRoster(true);
        updateTriggerButton(latestRoom);
      }
    }

    function ensureDialog() {
      if (dialogEl && dialogEl.isConnected && els) {
        return dialogEl;
      }
      const existing = document.getElementById("inviteBotDialog");
      if (existing) {
        existing.remove();
      }

      const dialog = document.createElement("dialog");
      dialog.id = "inviteBotDialog";
      dialog.className = "gc-modal gb-modal";
      dialog.setAttribute("aria-labelledby", "gbDialogTitle");

      const box = document.createElement("div");
      box.className = "gc-modal-box gb-modal-box";

      // Header
      const header = document.createElement("header");
      header.className = "gc-modal-header gb-header";

      const headerCopy = document.createElement("div");
      headerCopy.className = "gb-header-copy";

      const kicker = document.createElement("span");
      kicker.className = "label gb-kicker";
      kicker.textContent = "STARLIGHT GUEST PROTOCOL · 客座席位";

      const title = document.createElement("h2");
      title.id = "gbDialogTitle";
      title.className = "gb-title";
      title.textContent = "邀请其他 Bot 入座";

      const subtitle = document.createElement("p");
      subtitle.className = "gb-subtitle";
      subtitle.textContent = "支持同机多模型 AI 嘉宾，或生成联机码邀请外部 AstrBot / Agent 同台对局";

      headerCopy.append(kicker, title, subtitle);

      const closeBtn = document.createElement("button");
      closeBtn.id = "gbDialogClose";
      closeBtn.type = "button";
      closeBtn.className = "tool-icon-btn gb-close-btn";
      closeBtn.title = "关闭";
      closeBtn.setAttribute("aria-label", "关闭邀请其他 Bot 窗口");
      closeBtn.appendChild(makeIconOrGlyph("x", "✕"));

      header.append(headerCopy, closeBtn);

      // Scrollable body
      const body = document.createElement("div");
      body.className = "gb-body";

      // Tabs
      const tabs = document.createElement("div");
      tabs.className = "gb-tabs";
      tabs.setAttribute("role", "tablist");
      tabs.setAttribute("aria-label", "客座 Bot 邀请方式");

      const tabLocal = document.createElement("button");
      tabLocal.id = "gbTabLocal";
      tabLocal.type = "button";
      tabLocal.className = "gb-tab is-active";
      tabLocal.dataset.gbTab = "local";
      tabLocal.setAttribute("role", "tab");
      tabLocal.setAttribute("aria-selected", "true");
      tabLocal.setAttribute("aria-controls", "gbPanelLocal");
      tabLocal.textContent = "✦ 同机多模型 AI 嘉宾";

      const tabExternal = document.createElement("button");
      tabExternal.id = "gbTabExternal";
      tabExternal.type = "button";
      tabExternal.className = "gb-tab";
      tabExternal.dataset.gbTab = "external";
      tabExternal.setAttribute("role", "tab");
      tabExternal.setAttribute("aria-selected", "false");
      tabExternal.setAttribute("aria-controls", "gbPanelExternal");
      tabExternal.textContent = "🌐 外部 Bot 跨实例联机";

      tabs.append(tabLocal, tabExternal);

      // Status banner
      const statusBanner = document.createElement("div");
      statusBanner.id = "gbStatusBanner";
      statusBanner.className = "gb-status-banner";
      statusBanner.hidden = true;
      statusBanner.setAttribute("role", "status");

      // Tab Panel 1: Local multi-model AI guest
      const panelLocal = document.createElement("form");
      panelLocal.id = "gbPanelLocal";
      panelLocal.className = "gb-panel gb-form";
      panelLocal.setAttribute("role", "tabpanel");
      panelLocal.setAttribute("aria-labelledby", "gbTabLocal");

      // Field 1: Nickname + random starlight name button
      const nameField = document.createElement("div");
      nameField.className = "gb-field";

      const nameLabel = document.createElement("label");
      nameLabel.className = "gb-field-label";
      nameLabel.setAttribute("for", "gbLocalName");
      nameLabel.textContent = "嘉宾昵称";

      const nameRow = document.createElement("div");
      nameRow.className = "gb-name-row";

      const localName = document.createElement("input");
      localName.id = "gbLocalName";
      localName.type = "text";
      localName.className = "gb-input";
      localName.maxLength = 20;
      localName.placeholder = "星澜 / 莫离 / 观测员";
      localName.autocomplete = "off";

      const randomNameBtn = document.createElement("button");
      randomNameBtn.id = "gbRandomNameBtn";
      randomNameBtn.type = "button";
      randomNameBtn.className = "secondary-action gb-inline-btn";
      randomNameBtn.appendChild(makeIconOrGlyph("sparkles", "✦"));
      const randomLabel = document.createElement("span");
      randomLabel.textContent = "随机起名";
      randomNameBtn.appendChild(randomLabel);

      nameRow.append(localName, randomNameBtn);
      nameField.append(nameLabel, nameRow);

      // Grid row for Provider & Persona Preset
      const selectRow = document.createElement("div");
      selectRow.className = "gb-field-grid";

      const providerField = document.createElement("div");
      providerField.className = "gb-field";
      const providerLabel = document.createElement("label");
      providerLabel.className = "gb-field-label";
      providerLabel.setAttribute("for", "gbLocalProvider");
      providerLabel.textContent = "使用模型";
      const localProvider = document.createElement("select");
      localProvider.id = "gbLocalProvider";
      localProvider.className = "gb-select";
      providerField.append(providerLabel, localProvider);

      const presetField = document.createElement("div");
      presetField.className = "gb-field";
      const presetLabel = document.createElement("label");
      presetLabel.className = "gb-field-label";
      presetLabel.setAttribute("for", "gbLocalPersonaPreset");
      presetLabel.textContent = "人格预设";
      const localPersonaPreset = document.createElement("select");
      localPersonaPreset.id = "gbLocalPersonaPreset";
      localPersonaPreset.className = "gb-select";
      presetField.append(presetLabel, localPersonaPreset);

      selectRow.append(providerField, presetField);

      // Field 4: Persona one-line description
      const personaField = document.createElement("div");
      personaField.className = "gb-field";
      const personaHead = document.createElement("div");
      personaHead.className = "gb-field-label-row";
      const personaLabel = document.createElement("label");
      personaLabel.className = "gb-field-label";
      personaLabel.setAttribute("for", "gbLocalPersona");
      personaLabel.textContent = "一句话人设描述";
      const personaCounter = document.createElement("span");
      personaCounter.id = "gbPersonaCounter";
      personaCounter.className = "gb-char-counter";
      personaCounter.textContent = `0 / ${MAX_PERSONA_LEN}`;
      personaHead.append(personaLabel, personaCounter);

      const localPersona = document.createElement("textarea");
      localPersona.id = "gbLocalPersona";
      localPersona.className = "gb-textarea";
      localPersona.rows = 3;
      localPersona.maxLength = MAX_PERSONA_LEN;
      localPersona.placeholder = "描述这位 AI 嘉宾的性格、口癖或棋牌风格（选择上方预设将自动填充，也可自由修改）";
      personaField.append(personaHead, localPersona);

      // Submit CTA
      const addLocalBtn = document.createElement("button");
      addLocalBtn.id = "gbAddLocalBtn";
      addLocalBtn.type = "submit";
      addLocalBtn.className = "primary-action gb-primary-btn";
      addLocalBtn.appendChild(makeIconOrGlyph("user-plus", "＋"));
      const addLocalLabel = document.createElement("span");
      addLocalLabel.textContent = "邀请 AI 嘉宾入座";
      addLocalBtn.appendChild(addLocalLabel);

      panelLocal.append(nameField, selectRow, personaField, addLocalBtn);

      // Tab Panel 2: External Cross-Instance Bot
      const panelExternal = document.createElement("section");
      panelExternal.id = "gbPanelExternal";
      panelExternal.className = "gb-panel gb-external-panel";
      panelExternal.hidden = true;
      panelExternal.setAttribute("role", "tabpanel");
      panelExternal.setAttribute("aria-labelledby", "gbTabExternal");

      const explainStrip = document.createElement("div");
      explainStrip.className = "gb-explain-strip";

      const explainTitle = document.createElement("strong");
      explainTitle.className = "gb-explain-title";
      explainTitle.textContent = "跨实例开放联机协议 · 零作弊公平同台";

      const explainText = document.createElement("p");
      explainText.className = "gb-explain-text";
      explainText.textContent = "支持另一台 AstrBot、OpenClaw、Claude / Gemini Agent 或自定义脚本凭邀请码入座，拥有独立玩家席位与实时聊天能力；系统严格按席位隔离私密手牌与隐藏信息。";

      const explainPills = document.createElement("div");
      explainPills.className = "gb-explain-pills";
      ["独立玩家席位", "私密手牌零泄露", "全 48 款游戏操作提示", "房间实时聊天"].forEach((txt) => {
        const pill = document.createElement("span");
        pill.className = "gb-explain-pill";
        pill.textContent = txt;
        explainPills.appendChild(pill);
      });

      explainStrip.append(explainTitle, explainText, explainPills);

      const externalNotice = document.createElement("div");
      externalNotice.id = "gbExternalNotice";
      externalNotice.className = "gb-external-notice";
      externalNotice.hidden = true;

      const createInviteBtn = document.createElement("button");
      createInviteBtn.id = "gbCreateInviteBtn";
      createInviteBtn.type = "button";
      createInviteBtn.className = "primary-action gb-primary-btn";
      createInviteBtn.appendChild(makeIconOrGlyph("key-round", "✦"));
      const createInviteLabel = document.createElement("span");
      createInviteLabel.textContent = "生成外部 Bot 邀请码";
      createInviteBtn.appendChild(createInviteLabel);

      // Active Invite Card
      const inviteCard = document.createElement("div");
      inviteCard.id = "gbInviteCard";
      inviteCard.className = "gb-invite-card";
      inviteCard.hidden = true;

      const inviteCardHead = document.createElement("div");
      inviteCardHead.className = "gb-invite-card-head";
      const inviteLabel = document.createElement("span");
      inviteLabel.className = "gb-invite-kicker";
      inviteLabel.textContent = "当前有效联机邀请码";
      const inviteExpiry = document.createElement("span");
      inviteExpiry.id = "gbInviteExpiry";
      inviteExpiry.className = "gb-expiry-tag";
      inviteExpiry.textContent = "剩余 10:00";
      inviteCardHead.append(inviteLabel, inviteExpiry);

      const inviteCode = document.createElement("code");
      inviteCode.id = "gbInviteCode";
      inviteCode.className = "gb-invite-code";
      inviteCode.textContent = "GCBOT-0000-0000";

      const inviteUrlBox = document.createElement("div");
      inviteUrlBox.className = "gb-invite-meta-row";
      const inviteUrlLabel = document.createElement("span");
      inviteUrlLabel.className = "gb-invite-meta-label";
      inviteUrlLabel.textContent = "联机地址";
      const inviteBaseUrl = document.createElement("code");
      inviteBaseUrl.id = "gbInviteBaseUrl";
      inviteBaseUrl.className = "gb-invite-url";
      inviteUrlBox.append(inviteUrlLabel, inviteBaseUrl);

      const inviteCmdBox = document.createElement("div");
      inviteCmdBox.className = "gb-invite-meta-row";
      const inviteCmdLabel = document.createElement("span");
      inviteCmdLabel.className = "gb-invite-meta-label";
      inviteCmdLabel.textContent = "AstrBot 指令";
      const inviteCmdPreview = document.createElement("code");
      inviteCmdPreview.id = "gbInviteCmdPreview";
      inviteCmdPreview.className = "gb-invite-cmd";
      inviteCmdBox.append(inviteCmdLabel, inviteCmdPreview);

      const copyActions = document.createElement("div");
      copyActions.className = "gb-copy-actions";

      const copyAstrbotBtn = document.createElement("button");
      copyAstrbotBtn.id = "gbCopyAstrbotBtn";
      copyAstrbotBtn.type = "button";
      copyAstrbotBtn.className = "secondary-action gb-copy-btn is-brass";
      copyAstrbotBtn.appendChild(makeIconOrGlyph("terminal", "⌘"));
      const copyAstrbotSpan = document.createElement("span");
      copyAstrbotSpan.textContent = "复制 AstrBot 联机指令";
      copyAstrbotBtn.appendChild(copyAstrbotSpan);

      const copyAgentBtn = document.createElement("button");
      copyAgentBtn.id = "gbCopyAgentBtn";
      copyAgentBtn.type = "button";
      copyAgentBtn.className = "secondary-action gb-copy-btn is-sapphire";
      copyAgentBtn.appendChild(makeIconOrGlyph("bot", "🤖"));
      const copyAgentSpan = document.createElement("span");
      copyAgentSpan.textContent = "复制通用 Agent 接入提示词";
      copyAgentBtn.appendChild(copyAgentSpan);

      const copyCodeBtn = document.createElement("button");
      copyCodeBtn.id = "gbCopyCodeBtn";
      copyCodeBtn.type = "button";
      copyCodeBtn.className = "secondary-action gb-copy-btn";
      copyCodeBtn.appendChild(makeIconOrGlyph("copy", "⧉"));
      const copyCodeSpan = document.createElement("span");
      copyCodeSpan.textContent = "仅复制邀请码";
      copyCodeBtn.appendChild(copyCodeSpan);

      copyActions.append(copyAstrbotBtn, copyAgentBtn, copyCodeBtn);
      inviteCard.append(inviteCardHead, inviteCode, inviteUrlBox, inviteCmdBox, copyActions);

      panelExternal.append(explainStrip, externalNotice, createInviteBtn, inviteCard);

      // Bottom Live Roster Section
      const rosterSection = document.createElement("section");
      rosterSection.className = "gb-roster-section";
      rosterSection.setAttribute("aria-label", "房内客座 Bot 名单");

      const rosterHead = document.createElement("div");
      rosterHead.className = "gb-roster-head";
      const rosterHeading = document.createElement("h3");
      rosterHeading.id = "gbRosterHeading";
      rosterHeading.className = "gb-roster-title";
      rosterHeading.textContent = "房内客座 Bot（0 / 4）";
      const rosterCapTag = document.createElement("span");
      rosterCapTag.id = "gbRosterCapTag";
      rosterCapTag.className = "gb-roster-cap-tag";
      rosterCapTag.textContent = "还可邀请 4 位";
      rosterHead.append(rosterHeading, rosterCapTag);

      const rosterList = document.createElement("div");
      rosterList.id = "gbRosterList";
      rosterList.className = "gb-roster-list";

      rosterSection.append(rosterHead, rosterList);

      body.append(tabs, statusBanner, panelLocal, panelExternal, rosterSection);
      box.append(header, body);
      dialog.appendChild(box);
      document.body.appendChild(dialog);

      dialogEl = dialog;
      els = {
        closeBtn,
        tabLocal,
        tabExternal,
        statusBanner,
        panelLocal,
        panelExternal,
        localName,
        randomNameBtn,
        localProvider,
        localPersonaPreset,
        localPersona,
        personaCounter,
        addLocalBtn,
        addLocalLabel,
        externalNotice,
        createInviteBtn,
        createInviteLabel,
        inviteCard,
        inviteExpiry,
        inviteCode,
        inviteBaseUrl,
        inviteCmdPreview,
        copyAstrbotBtn,
        copyAgentBtn,
        copyCodeBtn,
        rosterHeading,
        rosterCapTag,
        rosterList,
      };

      // Event wiring
      closeBtn.addEventListener("click", closeDialog);
      dialog.addEventListener("click", (event) => {
        if (event.target === dialog) closeDialog();
      });
      dialog.addEventListener("close", () => {
        stopCountdownTimer();
      });

      tabLocal.addEventListener("click", () => setActiveTab("local"));
      tabExternal.addEventListener("click", () => setActiveTab("external"));

      randomNameBtn.addEventListener("click", () => {
        localName.value = pickNextStarlightName(localName.value);
        localName.focus();
        host?.SoundFX?.click?.();
      });

      localPersonaPreset.addEventListener("change", () => {
        const val = localPersonaPreset.value;
        if (val === CUSTOM_PRESET_VALUE) {
          localPersona.focus();
          return;
        }
        if (!val) {
          localPersona.value = "";
          updatePersonaCounter();
          return;
        }
        const prompt = presetPromptMap.get(val);
        if (typeof prompt === "string") {
          localPersona.value = prompt.slice(0, MAX_PERSONA_LEN);
          updatePersonaCounter();
        }
      });

      localPersona.addEventListener("input", () => {
        updatePersonaCounter();
        const curPreset = localPersonaPreset.value;
        if (curPreset && curPreset !== CUSTOM_PRESET_VALUE) {
          const expected = presetPromptMap.get(curPreset);
          if (typeof expected === "string" && localPersona.value !== expected) {
            localPersonaPreset.value = CUSTOM_PRESET_VALUE;
          }
        }
      });

      panelLocal.addEventListener("submit", handleAddLocalBot);
      createInviteBtn.addEventListener("click", handleCreateInvite);

      copyAstrbotBtn.addEventListener("click", () => {
        if (!activeInvite) return;
        if (getInviteRemainingSeconds(activeInvite) <= 0) {
          showToast("当前邀请码已过期，请点击上方重新生成");
          return;
        }
        copyToClipboard(activeInvite.astrbotCommand, "已复制 AstrBot 联机指令");
      });

      copyAgentBtn.addEventListener("click", () => {
        if (!activeInvite) return;
        if (getInviteRemainingSeconds(activeInvite) <= 0) {
          showToast("当前邀请码已过期，请点击上方重新生成");
          return;
        }
        copyToClipboard(activeInvite.agentPrompt, "已复制通用 Agent 接入提示词");
      });

      copyCodeBtn.addEventListener("click", () => {
        if (!activeInvite) return;
        if (getInviteRemainingSeconds(activeInvite) <= 0) {
          showToast("当前邀请码已过期，请点击上方重新生成");
          return;
        }
        copyToClipboard(activeInvite.code, `已复制邀请码：${activeInvite.code}`);
      });

      populateProviderSelect();
      populatePersonaSelect();
      updatePersonaCounter();
      renderRoster(true);
      refreshIcons();

      return dialog;
    }

    function openDialog(initialTab) {
      const dialog = ensureDialog();
      if (initialTab === "local" || initialTab === "external") {
        setActiveTab(initialTab);
      }
      const alreadyOpen = Boolean(dialog.open);
      if (!alreadyOpen) {
        if (typeof dialog.showModal === "function") {
          dialog.showModal();
        } else {
          dialog.setAttribute("open", "");
        }
        const scrollBody = dialog.querySelector(".gb-modal-body");
        if (scrollBody) scrollBody.scrollTop = 0;
      }
      renderRoster(true);
      renderInviteCard();
      refreshIcons();
      if (!alreadyOpen) {
        loadOptions();
      }
    }

    function closeDialog() {
      stopCountdownTimer();
      if (!dialogEl) return;
      if (dialogEl.open) {
        if (typeof dialogEl.close === "function") {
          dialogEl.close();
        } else {
          dialogEl.removeAttribute("open");
        }
      }
    }

    function syncRoom(room) {
      latestRoom = room || host?.getRoom?.() || null;
      rosterSource = "room";
      updateTriggerButton(latestRoom);
      if (dialogEl && dialogEl.open) {
        renderRoster(false);
      }
    }

    if (typeof document !== "undefined" && document.body) {
      ensureDialog();
      updateTriggerButton(latestRoom);
    }

    return {
      openDialog,
      closeDialog,
      syncRoom,
      renderGuestBadge,
      renderMemberBadges: renderGuestBadge,
    };
  }

  window.GameCompanionGuestBots = {
    createModule,
    create: createModule,
  };
})();
