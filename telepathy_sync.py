"""Two-way chat-native Telepathy Sync blind-answer game (true Commit-Reveal).

Lives directly in everyday QQ / WeChat chat without WebUI rooms or match recaps:
- Anti-sycophancy commit-reveal: whoever goes first (Bot or User) locks their answer
  privately on the backend. Until BOTH sides have committed, the server NEVER reveals
  the first side's answer, ensuring genuine independent answers and fun reactions.
- Supports 24 built-in prompts across 4 categories plus custom prompts with strict
  private-chat visibility scoping (``private_targets``).
"""

from __future__ import annotations

from copy import deepcopy
from difflib import SequenceMatcher
from pathlib import Path
import random
import re
import secrets
import threading
import time
from typing import Any, Literal, Mapping, Sequence

from .chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

SideKind = Literal["bot", "user"]
ViewerKind = Literal["bot", "user", "admin"]

_DEFAULT_STORAGE_FILENAME = "telepathy_sync.json"
_PROMPT_ID_RE = re.compile(r"^[a-z0-9_-]{2,40}$")
_NORM_STRIP_RE = re.compile(r"[\s`~!@#$%^&*()\-_=+\[\]{}\\|;:'\",.<>/?，。！？、；：‘’“”（）【】《》·…—]+")
_OPTION_NUM_RE = re.compile(r"^(?:第\s*)?(?:选\s*)?([1-4])(?:\s*[号个项\.、])?$")
_OPTION_ALPHA_RE = re.compile(r"^(?:选\s*)?([a-dA-D])(?:\s*[选项\.、])?$")

_DEFAULT_ROUND_TTL_SECONDS = 24 * 3600
_MAX_CUSTOM_PROMPTS = 120
_MAX_ACTIVE_ROUNDS = 120
_MAX_RECENT_PROMPTS = 16
_MAX_RECENT_REVEALS_PER_CONV = 20
_MAX_TRACKED_CONVERSATIONS = 200

PROMPT_CATEGORIES: dict[str, str] = {
    "daily": "日常二选一",
    "taste": "审美偏好",
    "brainhole": "奇思妙想",
    "companion": "默契问答",
}

_CATEGORY_ALIASES: dict[str, str] = {
    "daily": "daily",
    "日常": "daily",
    "日常二选一": "daily",
    "二选一": "daily",
    "生活": "daily",
    "taste": "taste",
    "审美": "taste",
    "偏好": "taste",
    "审美偏好": "taste",
    "品味": "taste",
    "brainhole": "brainhole",
    "脑洞": "brainhole",
    "奇思妙想": "brainhole",
    "幻想": "brainhole",
    "companion": "companion",
    "默契": "companion",
    "默契问答": "companion",
    "搭档": "companion",
    "双人": "companion",
}


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _normalize_category(raw: Any, *, allow_empty: bool = False) -> str:
    text = _clean(raw, 32).lower()
    if not text or text in {"random", "随机", "任意", "随便", "all", "全部"}:
        return "" if allow_empty else "companion"
    mapped = _CATEGORY_ALIASES.get(text)
    if mapped:
        return mapped
    for alias, cat in _CATEGORY_ALIASES.items():
        if alias in text:
            return cat
    if allow_empty:
        valid = "、".join(f"{k}({v})" for k, v in PROMPT_CATEGORIES.items())
        raise ValueError(f"未知的默契题分类「{raw}」；可选分类：{valid}")
    return "companion"


def _normalize_options(raw: Any) -> list[str]:
    if raw is None or raw == "":
        return []
    items: list[Any]
    if isinstance(raw, str):
        items = [seg for seg in re.split(r"[|｜;；\r\n]+", raw) if seg.strip()]
    elif isinstance(raw, (list, tuple)):
        items = list(raw)
    else:
        raise ValueError("选项（options）必须是字符串列表或以 | / 换行分隔的文本。")
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        text = _clean(item, 60)
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen.add(key)
            out.append(text)
    if len(out) == 1:
        raise ValueError("选择题至少需要 2 个选项，留空则为自由填空题。")
    if len(out) > 4:
        raise ValueError("单题最多支持 4 个选项。")
    return out


def _conv_from_admin_payload(payload: Mapping[str, Any]) -> ChatConversation:
    session_id = str(payload.get("session_id") or "").strip()
    platform = str(payload.get("platform") or "").strip()
    group_id = str(payload.get("group_id") or "").strip()
    scope = str(payload.get("scope") or "").strip()
    sender_name = str(payload.get("sender_name") or "").strip()
    conv_key = str(payload.get("conversation_key") or "").strip()
    if not session_id and not group_id and conv_key:
        if conv_key.startswith("session:"):
            session_id = conv_key[len("session:") :].strip()
            scope = scope or "private"
        elif conv_key.startswith("group:"):
            rest = conv_key[len("group:") :]
            if ":" in rest:
                plat, gid = rest.split(":", 1)
                platform = platform or plat.strip()
                group_id = gid.strip()
                scope = "group"
    return ChatConversation.from_admin_target(
        session_id=session_id,
        platform=platform,
        group_id=group_id,
        scope=scope,
        sender_name=sender_name,
    )


BUILTIN_TELEPATHY_PROMPTS: tuple[dict[str, Any], ...] = (
    # daily (6)
    {
        "id": "daily_night_drink",
        "category": "daily",
        "question": "深夜突然想喝点什么，你第一反应会挑？",
        "options": ["热乎乎的甜奶茶", "冰爽气泡水", "微苦美式或纯茶", "喝杯温水直接睡"],
    },
    {
        "id": "daily_weekend",
        "category": "daily",
        "question": "难得一整天完全没人打扰的周末，你更想怎么过？",
        "options": ["睡到自然醒宅家躺平", "约人出门逛吃打卡", "一个人找家安静咖啡馆待一下午"],
    },
    {
        "id": "daily_season",
        "category": "daily",
        "question": "如果一年只能留住一个季节，你会把票投给？",
        "options": ["微风花香的春天", "汽水晚风的夏天", "桂花落叶的秋天", "暖气热饮的冬天"],
    },
    {
        "id": "daily_supper",
        "category": "daily",
        "question": "宵夜摆在面前只能二选一，你的筷子先伸向？",
        "options": ["滋滋冒油的烧烤炸串", "热汤浓香的拉面或米线"],
    },
    {
        "id": "daily_seat",
        "category": "daily",
        "question": "坐长途高铁或飞机，你的固定选座习惯是？",
        "options": ["靠窗看风景发呆", "靠过道方便起身活动"],
    },
    {
        "id": "daily_alarm",
        "category": "daily",
        "question": "早上闹钟响了第一声，你最真实的反应是？",
        "options": ["立刻干脆起床", "按掉再赖五分钟", "连环闹钟响到第三个才醒"],
    },
    # taste (6)
    {
        "id": "taste_rain",
        "category": "taste",
        "question": "下雨天最让你觉得治愈的画面是？",
        "options": ["撑伞走在空荡荡的街上", "隔着玻璃听雨喝热饮", "拉上窗帘戴耳机看老电影"],
    },
    {
        "id": "taste_color",
        "category": "taste",
        "question": "凭第一直觉，此刻最能代表你心情的一种颜色是？（自由作答）",
        "options": [],
    },
    {
        "id": "taste_bgm",
        "category": "taste",
        "question": "如果要给今晚配一首背景音乐，你会偏向哪种氛围？",
        "options": ["慵懒爵士或 Lo-fi", "热血燃系动漫歌", "温柔民谣晚安曲", "复古节奏 CityPop"],
    },
    {
        "id": "taste_gift",
        "category": "taste",
        "question": "收到哪种小礼物会让你瞬间开心起来？",
        "options": ["实用但精致的小物件", "手写卡片或走心小惊喜", "一顿热乎乎的投喂", "可爱但没啥用的小摆件"],
    },
    {
        "id": "taste_sky",
        "category": "taste",
        "question": "一天里你最舍不得错过哪一段天色？",
        "options": ["清晨淡蓝的日出", "橘子汽水般的晚霞", "星光清晰的深夜"],
    },
    {
        "id": "taste_pet",
        "category": "taste",
        "question": "如果现在能养一只超通人性的小动物，你脑海里第一个蹦出来的是？（自由作答）",
        "options": [],
    },
    # brainhole (6)
    {
        "id": "brainhole_power",
        "category": "brainhole",
        "question": "只能挑一个略微离谱的超能力，你会拿走？",
        "options": ["永远不用睡觉且精神饱满", "听懂所有猫猫狗狗说话", "瞬移到去过的任何地方", "吃什么都不会长胖"],
    },
    {
        "id": "brainhole_timemachine",
        "category": "brainhole",
        "question": "如果捡到一台只能往返一次的时光机，你会去？",
        "options": ["十年前给自己递张纸条", "一百年后看未来世界", "留好现在就够了，不用它"],
    },
    {
        "id": "brainhole_island",
        "category": "brainhole",
        "question": "流落风景超美的无人岛一周，除了水和食物，你最先带的一件东西是？（自由作答）",
        "options": [],
    },
    {
        "id": "brainhole_isekai",
        "category": "brainhole",
        "question": "如果明天醒来穿进一部作品里，你最希望是哪种世界观？",
        "options": ["轻松治愈的日常番", "热血升级的奇幻冒险", "悬疑反转的推理片", "星际漫游的科幻大片"],
    },
    {
        "id": "brainhole_door",
        "category": "brainhole",
        "question": "推开一扇任意门，你此刻最想一秒出现在哪里？（自由作答）",
        "options": [],
    },
    {
        "id": "brainhole_cat_day",
        "category": "brainhole",
        "question": "如果突然变成一只猫 24 小时，你最想干的第一件事是？",
        "options": ["找太阳最好的窗台睡大觉", "偷偷去平时进不去的地方探险", "到处撒娇蹭吃蹭喝", "在键盘上踩出一串神秘代码"],
    },
    # companion (6)
    {
        "id": "companion_silence",
        "category": "companion",
        "question": "聊天聊到一半突然安静下来，你觉得对面更可能是？",
        "options": ["正在忙或走神发呆", "有点小累想求顺毛", "在偷偷憋一个神秘大招"],
    },
    {
        "id": "companion_trip",
        "category": "companion",
        "question": "如果我们俩一起去陌生城市自由行，谁会是那个认真做攻略的人？",
        "options": ["用户更爱定详细计划", "Bot 操心路线与攻略", "两个人都随缘走到哪算哪"],
    },
    {
        "id": "companion_feast",
        "category": "companion",
        "question": "说到最能代表『今天值得庆祝一下』的一顿大餐，你会先想到什么？（自由作答）",
        "options": [],
    },
    {
        "id": "companion_vibe",
        "category": "companion",
        "question": "只用一个词形容我们俩平时的聊天氛围，你的第一反应是？（自由作答）",
        "options": [],
    },
    {
        "id": "companion_sleep",
        "category": "companion",
        "question": "如果晚上十一点半突然聊嗨了，最后谁会先催对方快去睡觉？",
        "options": ["Bot 先念叨着催早睡", "用户先撑不住说晚安", "互相催完又多聊半小时"],
    },
    {
        "id": "companion_codename",
        "category": "companion",
        "question": "如果给咱俩起一个秘密搭档代号，你会脱口而出什么名字？（自由作答）",
        "options": [],
    },
)


def _norm_compare(text: str) -> str:
    return _NORM_STRIP_RE.sub("", str(text or "").strip().lower())


def _resolve_option(raw_answer: str, options: Sequence[str]) -> tuple[str, int | None]:
    cleaned = _clean(raw_answer, 160)
    if not options:
        return cleaned, None

    norm_in = _norm_compare(cleaned)
    # 1. Exact text match
    for idx, opt in enumerate(options, start=1):
        if _norm_compare(opt) == norm_in and norm_in:
            return opt, idx

    # 2. Numeric index (1..4, 第1个, 选2, 1号)
    m_num = _OPTION_NUM_RE.fullmatch(cleaned)
    if m_num:
        idx = int(m_num.group(1))
        if 1 <= idx <= len(options):
            return options[idx - 1], idx

    # 3. Letter index (A..D)
    m_alpha = _OPTION_ALPHA_RE.fullmatch(cleaned)
    if m_alpha:
        idx = ord(m_alpha.group(1).upper()) - ord("A") + 1
        if 1 <= idx <= len(options):
            return options[idx - 1], idx

    # 4. Unique substring match when input is at least 2 normalized chars
    if len(norm_in) >= 2:
        hits = [
            (idx, opt)
            for idx, opt in enumerate(options, start=1)
            if norm_in in _norm_compare(opt) or _norm_compare(opt) in norm_in
        ]
        if len(hits) == 1:
            idx, opt = hits[0]
            return opt, idx

    return cleaned, None


def _bigrams(text: str) -> set[str]:
    if len(text) < 2:
        return {text} if text else set()
    return {text[i : i + 2] for i in range(len(text) - 1)}


def _evaluate_compatibility(
    bot_commit: Mapping[str, Any],
    user_commit: Mapping[str, Any],
    options: Sequence[str],
) -> tuple[bool, int, str]:
    bot_opt = bot_commit.get("option_index")
    user_opt = user_commit.get("option_index")
    bot_ans = str(bot_commit.get("answer") or "")
    user_ans = str(user_commit.get("answer") or "")

    # Exact option match
    if bot_opt is not None and user_opt is not None:
        if bot_opt == user_opt:
            return True, 100, "心灵相通 · 满格同频！"
        # Different options chosen
        bot_norm = _norm_compare(bot_ans)
        user_norm = _norm_compare(user_ans)
        overlap = len(set(bot_norm) & set(user_norm))
        score = 42 if overlap >= 2 else 30
        return False, score, "反向默契 · 完美避开同一个选项！"

    a = _norm_compare(bot_ans)
    b = _norm_compare(user_ans)
    if not a or not b:
        return False, 25, "信号微弱 · 下题重新校准频道！"

    if a == b:
        return True, 100, "心灵相通 · 一字不差的满格同频！"

    if (len(a) >= 2 and a in b) or (len(b) >= 2 and b in a):
        return True, 88, "高度默契 · 差点说成同一句话！"

    seq_ratio = SequenceMatcher(None, a, b).ratio()
    a_chars, b_chars = set(a), set(b)
    char_jaccard = len(a_chars & b_chars) / max(1, len(a_chars | b_chars))
    a_bi, b_bi = _bigrams(a), _bigrams(b)
    bi_jaccard = len(a_bi & b_bi) / max(1, len(a_bi | b_bi))

    sim = 0.45 * seq_ratio + 0.35 * bi_jaccard + 0.20 * char_jaccard
    if sim >= 0.72:
        score = min(95, int(round(82 + (sim - 0.72) * 46)))
        return True, score, "高度默契 · 差点说成同一句话！"
    if sim >= 0.48:
        score = int(round(65 + (sim - 0.48) * 68))
        return score >= 70, score, "同频共振 · 脑回路拐到一块去了！"
    if sim >= 0.24:
        score = int(round(45 + (sim - 0.24) * 80))
        return False, score, "微妙擦肩 · 差一点点就猜中彼此！"
    score = max(20, int(round(20 + sim * 100)))
    return False, score, "南辕北辙 · 属于两个平行宇宙的脑洞！"


class TelepathySyncGame(BaseChatGame):
    """True spoiler-free commit-reveal telepathy quiz between Bot and User."""

    descriptor = ChatGameDescriptor(
        game_id="telepathy_sync",
        name="心灵感应盲答",
        tagline="双方先暗锁答案再同步开牌，测测你们的真实默契值",
        description=(
            "真防剧透的双向盲答默契局：Bot 与用户各自先把回答锁进后端，"
            "双方都提交后才同步亮牌并计算默契度与连击，杜绝事后附和；支持自定义私聊专属题库。"
        ),
        category="bond_sync",
        icon="heart-handshake",
        tool_name="game_companion_chat_game",
        commands=("/game 默契", "/game 盲答"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        round_ttl_seconds: int = _DEFAULT_ROUND_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.round_ttl_seconds = max(300, int(round_ttl_seconds))

        self._builtin_prompts: list[dict[str, Any]] = [
            {**deepcopy(item), "builtin": True, "enabled": True, "private_targets": []}
            for item in BUILTIN_TELEPATHY_PROMPTS
        ]
        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in self._builtin_prompts
        }
        self._custom_prompts: dict[str, dict[str, Any]] = {}
        self._rounds: dict[str, dict[str, Any]] = {}
        self._recent_prompts: dict[str, list[str]] = {}
        self._conv_stats: dict[str, dict[str, Any]] = {}
        self._recent_reveals: dict[str, list[dict[str, Any]]] = {}
        self._stats: dict[str, int] = {
            "total_rounds": 0,
            "total_revealed": 0,
            "total_matched": 0,
            "total_cancelled": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "round_ttl_seconds" in settings:
                try:
                    self.round_ttl_seconds = max(300, int(settings["round_ttl_seconds"]))
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Prompt bank & custom prompt CRUD
    # ------------------------------------------------------------------

    def visible_prompts(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        norm_cat = _normalize_category(category, allow_empty=True)
        with self._lock:
            out: list[dict[str, Any]] = []
            for prompt in self._builtin_prompts:
                if norm_cat and prompt["category"] != norm_cat:
                    continue
                out.append(deepcopy(prompt))
            for prompt in self._custom_prompts.values():
                if not include_disabled and prompt.get("enabled", True) is False:
                    continue
                if norm_cat and prompt["category"] != norm_cat:
                    continue
                if not is_target_visible(prompt.get("private_targets"), conv):
                    continue
                out.append(deepcopy(prompt))
            return out

    def save_custom_prompt(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义默契题必须是 JSON 对象。")
        raw_id = str(raw.get("id") or "").strip().lower()
        if raw_id:
            if not _PROMPT_ID_RE.fullmatch(raw_id):
                raise ValueError("题目 ID 仅支持 2-40 位小写字母、数字、下划线或短横线。")
            pid = raw_id
        else:
            pid = f"tp_{secrets.token_hex(4)}"

        category = _normalize_category(raw.get("category") or "companion", allow_empty=False)
        question = _clean(raw.get("question"), 200)
        if len(question) < 2:
            raise ValueError("题目内容至少需要 2 个字。")
        options = _normalize_options(raw.get("options"))
        private_targets = normalize_private_targets(raw.get("private_targets"))
        enabled = raw.get("enabled", True) is not False

        with self._lock:
            if pid in self._builtin_by_id:
                raise ValueError(f"题目 ID「{pid}」与内置题目冲突，请更换。")
            if pid not in self._custom_prompts and len(self._custom_prompts) >= _MAX_CUSTOM_PROMPTS:
                raise ValueError(f"自定义默契题数量已达上限（{_MAX_CUSTOM_PROMPTS} 题）。")
            record = {
                "id": pid,
                "category": category,
                "question": question,
                "options": options,
                "private_targets": private_targets,
                "enabled": enabled,
                "builtin": False,
            }
            self._custom_prompts[pid] = record
            self._save_locked()
            return deepcopy(record)

    def delete_custom_prompt(self, prompt_id: str) -> bool:
        pid = str(prompt_id or "").strip()
        with self._lock:
            if pid not in self._custom_prompts:
                raise ValueError(f"找不到自定义默契题：{pid}")
            del self._custom_prompts[pid]
            self._save_locked()
            return True

    # ------------------------------------------------------------------
    # Commit-Reveal Core Mechanics
    # ------------------------------------------------------------------

    def _pick_prompt_locked(
        self,
        conv: ChatConversation,
        *,
        category: str = "",
        prompt_id: str = "",
    ) -> dict[str, Any]:
        candidates = self.visible_prompts(conv, category=category, include_disabled=False)
        if prompt_id:
            wanted = str(prompt_id).strip()
            all_visible = self.visible_prompts(conv, category="", include_disabled=False)
            for item in all_visible:
                if item["id"] == wanted:
                    return item
            raise ValueError(f"找不到可用的默契题：{wanted}")
        if not candidates:
            raise ValueError("该分类下当前没有可用的默契题。")

        recent = self._recent_prompts.get(conv.canonical_key, [])
        candidate_ids = {p["id"] for p in candidates}
        relevant_recent = [pid for pid in recent if pid in candidate_ids]
        window = min(_MAX_RECENT_PROMPTS, max(0, len(candidates) - 1))
        avoid = set(relevant_recent[-window:]) if window > 0 else set()
        fresh = [p for p in candidates if p["id"] not in avoid]
        pool = fresh if fresh else candidates
        picked = self._rng.choice(pool)

        hist = self._recent_prompts.setdefault(conv.canonical_key, [])
        hist.append(picked["id"])
        if len(hist) > _MAX_RECENT_PROMPTS:
            del hist[:-_MAX_RECENT_PROMPTS]
        return picked

    def start_round(
        self,
        conv: ChatConversation,
        first_side: SideKind = "bot",
        category: str = "",
        custom_question: str = "",
        options: Sequence[str] | str | None = None,
        *,
        prompt_id: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a fresh blind-answer telepathy round in ``waiting_first`` state."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_first: SideKind = "user" if str(first_side or "").strip().lower() == "user" else "bot"
        ts = float(time.time() if now is None else now)
        cleaned_q = _clean(custom_question, 200)

        with self._lock:
            self._prune_expired_locked(ts)
            if cleaned_q:
                norm_opts = _normalize_options(options)
                norm_cat = _normalize_category(category or "companion", allow_empty=False)
                picked_id = "custom_inline"
                question = cleaned_q
            else:
                picked = self._pick_prompt_locked(conv, category=category, prompt_id=prompt_id)
                picked_id = picked["id"]
                norm_cat = picked["category"]
                question = picked["question"]
                norm_opts = list(picked.get("options") or ())

            conv_key = conv.canonical_key
            round_obj: dict[str, Any] = {
                "round_id": f"sync-{secrets.token_hex(4)}",
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "prompt_id": picked_id,
                "category": norm_cat,
                "category_label": PROMPT_CATEGORIES.get(norm_cat, norm_cat),
                "question": question,
                "options": norm_opts,
                "first_side": norm_first,
                "state": "waiting_first",
                "commits": {},
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.round_ttl_seconds, 3),
                "revealed_at": 0.0,
                "reveal_result": None,
            }
            self._rounds[conv_key] = round_obj
            self._stats["total_rounds"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            if norm_first == "bot":
                hint = (
                    "题目已出好！请先不要在聊天里提前说出你的答案，立刻调用 commit 把 Bot 的真实答案暗锁进后端，"
                    "再把题目抛给对方作答，保证真正防剧透！"
                )
            else:
                hint = (
                    "请把这道默契题自然抛给对方先盲答；等对方先暗锁答案后，再由你独立暗锁自己的回答并同步开牌！"
                )
            return {
                "status": "waiting_first",
                "round_id": round_obj["round_id"],
                "first_side": norm_first,
                "waiting_for": norm_first,
                "prompt_id": picked_id,
                "category": norm_cat,
                "category_label": round_obj["category_label"],
                "question": question,
                "options": list(norm_opts),
                "narration_hint": hint,
            }

    def commit_answer(
        self,
        conv: ChatConversation,
        side: SideKind = "bot",
        answer: str = "",
        reason: str = "",
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Lock one side's answer privately; auto-reveals once BOTH sides have committed."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        norm_side_raw = str(side or "").strip().lower()
        if norm_side_raw not in {"bot", "user"}:
            raise ValueError("提交方（side）仅支持 bot 或 user。")
        norm_side: SideKind = "bot" if norm_side_raw == "bot" else "user"
        cleaned_raw = _clean(answer, 160)
        if not cleaned_raw:
            raise ValueError("盲答答案不能为空。")
        cleaned_reason = _clean(reason, 200)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_obj = self._rounds.get(conv_key)
            if round_obj is None or round_obj.get("state") == "revealed":
                raise ValueError("当前会话没有等待作答的心灵感应回合，请先开一道新题。")

            commits: dict[str, dict[str, Any]] = round_obj["commits"]
            if norm_side in commits:
                label = "Bot" if norm_side == "bot" else "用户"
                raise ValueError(f"{label}本轮已经暗锁过答案啦，不能修改哦！")

            options = list(round_obj.get("options") or ())
            resolved_answer, opt_idx = _resolve_option(cleaned_raw, options)
            commits[norm_side] = {
                "answer": resolved_answer,
                "raw_answer": cleaned_raw,
                "option_index": opt_idx,
                "reason": cleaned_reason,
                "committed_at": round(ts, 3),
            }

            if len(commits) < 2:
                other_side: SideKind = "user" if norm_side == "bot" else "bot"
                round_obj["state"] = "waiting_second"
                self._save_locked()
                if norm_side == "bot":
                    hint = (
                        "你的答案已经安全暗锁在后端，绝不会提前剧透！现在请自然把题目和选项抛给对方，"
                        "告诉对方『我已经偷偷锁好答案了，等你选完一起亮牌』，千万别透露你选了什么。"
                    )
                else:
                    hint = (
                        "对方的答案已经暗锁在后端，你现在完全看不到！请按自己真实的想法独立选出答案，"
                        "再调用 commit(side='bot', answer=...) 同步亮牌！"
                    )
                return {
                    "status": "committed",
                    "round_id": round_obj["round_id"],
                    "committed_side": norm_side,
                    "waiting_for": other_side,
                    "question": round_obj["question"],
                    "options": options,
                    "category": round_obj["category"],
                    "category_label": round_obj["category_label"],
                    "narration_hint": hint,
                }

            # Both sides have committed -> automatic reveal!
            bot_commit = commits["bot"]
            user_commit = commits["user"]
            matched, score, verdict = _evaluate_compatibility(bot_commit, user_commit, options)

            stat = self._conv_stats.setdefault(
                conv_key,
                {
                    "total_rounds": 0,
                    "matched_rounds": 0,
                    "streak": 0,
                    "best_streak": 0,
                    "score_sum": 0,
                },
            )
            stat["total_rounds"] += 1
            stat["score_sum"] += score
            if matched:
                stat["matched_rounds"] += 1
                stat["streak"] += 1
                if stat["streak"] > stat["best_streak"]:
                    stat["best_streak"] = stat["streak"]
            else:
                stat["streak"] = 0

            self._stats["total_revealed"] += 1
            if matched:
                self._stats["total_matched"] += 1

            reveal_payload = {
                "status": "revealed",
                "round_id": round_obj["round_id"],
                "question": round_obj["question"],
                "options": options,
                "category": round_obj["category"],
                "category_label": round_obj["category_label"],
                "bot_answer": bot_commit["answer"],
                "bot_reason": bot_commit.get("reason", ""),
                "user_answer": user_commit["answer"],
                "user_reason": user_commit.get("reason", ""),
                "matched": matched,
                "score": score,
                "streak": stat["streak"],
                "best_streak": stat["best_streak"],
                "total_rounds": stat["total_rounds"],
                "avg_score": round(stat["score_sum"] / max(1, stat["total_rounds"]), 1),
                "verdict": verdict,
                "revealed_at": round(ts, 3),
                "narration_hint": (
                    "双方盲答正式同步开牌！请用自然有趣的口吻同时揭晓你（Bot）和对方的答案、默契分与当前连击，"
                    "如果一致可以狠狠击掌庆祝，如果南辕北辙也可以轻松调侃反差感并问要不要再来一题。"
                ),
            }
            round_obj["state"] = "revealed"
            round_obj["revealed_at"] = round(ts, 3)
            round_obj["reveal_result"] = deepcopy(reveal_payload)

            hist = self._recent_reveals.setdefault(conv_key, [])
            hist.append(
                {
                    "round_id": round_obj["round_id"],
                    "conversation_key": conv_key,
                    "conversation_label": round_obj.get("conversation_label", conv_key),
                    "question": round_obj["question"],
                    "bot_answer": bot_commit["answer"],
                    "user_answer": user_commit["answer"],
                    "matched": matched,
                    "score": score,
                    "verdict": verdict,
                    "revealed_at": round(ts, 3),
                }
            )
            if len(hist) > _MAX_RECENT_REVEALS_PER_CONV:
                del hist[:-_MAX_RECENT_REVEALS_PER_CONV]
            self._enforce_caps_locked()
            self._save_locked()
            return reveal_payload

    def start_and_commit(
        self,
        conv: ChatConversation,
        side: SideKind = "bot",
        answer: str = "",
        reason: str = "",
        category: str = "",
        custom_question: str = "",
        options: Sequence[str] | str | None = None,
        *,
        prompt_id: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a prompt and lock ``side``'s hidden answer in a single atomic step."""
        if not _clean(answer, 160):
            raise ValueError("start_and_commit 需要同时提供要暗锁的答案（answer）。")
        norm_side: SideKind = "user" if str(side or "").strip().lower() == "user" else "bot"
        with self._lock:
            self.start_round(
                conv,
                first_side=norm_side,
                category=category,
                custom_question=custom_question,
                options=options,
                prompt_id=prompt_id,
                now=now,
            )
            return self.commit_answer(
                conv,
                side=norm_side,
                answer=answer,
                reason=reason,
                now=now,
            )

    def reveal_with_user(
        self,
        conv: ChatConversation,
        answer: str = "",
        reason: str = "",
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Commit user's answer and reveal immediately if Bot already committed."""
        return self.commit_answer(conv, side="user", answer=answer, reason=reason, now=now)

    def status(
        self,
        conv: ChatConversation,
        viewer: ViewerKind = "bot",
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Return spoiler-free status; NEVER leaks the other side's unrevealed answer."""
        norm_viewer = str(viewer or "bot").strip().lower()
        if norm_viewer not in {"bot", "user", "admin"}:
            norm_viewer = "bot"
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            stat = self._conv_stats.get(
                conv_key,
                {
                    "total_rounds": 0,
                    "matched_rounds": 0,
                    "streak": 0,
                    "best_streak": 0,
                    "score_sum": 0,
                },
            )
            avg_score = (
                round(stat["score_sum"] / stat["total_rounds"], 1)
                if stat["total_rounds"] > 0
                else 0.0
            )
            stat_view = {
                "total_rounds": stat["total_rounds"],
                "matched_rounds": stat["matched_rounds"],
                "streak": stat["streak"],
                "best_streak": stat["best_streak"],
                "avg_score": avg_score,
            }

            round_obj = self._rounds.get(conv_key)
            if round_obj is None:
                return {
                    "enabled": self.enabled,
                    "has_active_round": False,
                    "state": "idle",
                    "active_round": None,
                    "stats": stat_view,
                }

            state = str(round_obj.get("state") or "waiting_first")
            if state == "revealed" and isinstance(round_obj.get("reveal_result"), dict):
                return {
                    "enabled": self.enabled,
                    "has_active_round": False,
                    "state": "revealed",
                    "active_round": None,
                    "last_reveal": deepcopy(round_obj["reveal_result"]),
                    "stats": stat_view,
                }

            commits = round_obj.get("commits") or {}
            bot_committed = "bot" in commits
            user_committed = "user" in commits
            if not bot_committed and not user_committed:
                waiting_for = str(round_obj.get("first_side") or "bot")
            elif bot_committed and not user_committed:
                waiting_for = "user"
            else:
                waiting_for = "bot"

            round_view: dict[str, Any] = {
                "round_id": round_obj["round_id"],
                "state": state,
                "prompt_id": round_obj["prompt_id"],
                "category": round_obj["category"],
                "category_label": round_obj["category_label"],
                "question": round_obj["question"],
                "options": list(round_obj.get("options") or ()),
                "first_side": round_obj["first_side"],
                "bot_committed": bot_committed,
                "user_committed": user_committed,
                "waiting_for": waiting_for,
                "created_at": round_obj["created_at"],
                "expires_at": round_obj["expires_at"],
            }
            # Only reveal viewer's OWN committed answer, NEVER the other side's!
            if norm_viewer in {"bot", "user"} and norm_viewer in commits:
                round_view["your_answer"] = commits[norm_viewer]["answer"]

            return {
                "enabled": self.enabled,
                "has_active_round": True,
                "state": state,
                "active_round": round_view,
                "stats": stat_view,
            }

    def cancel_round(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        """Cancel any active round in the given conversation."""
        key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            existing = self._rounds.pop(key, None)
            if existing is None or existing.get("state") == "revealed":
                return {"cancelled": False, "conversation_key": key}
            self._stats["total_cancelled"] += 1
            self._save_locked()
            return {
                "cancelled": True,
                "conversation_key": key,
                "round_id": existing.get("round_id", ""),
            }

    # ------------------------------------------------------------------
    # Unified LLM tool & Admin UI handlers
    # ------------------------------------------------------------------

    def handle_tool_action(
        self, conv: ChatConversation, action: str, params: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "status").strip().lower()
        if act == "start":
            return self.start_round(
                conv,
                first_side=params.get("first_side") or "bot",
                category=str(params.get("category") or ""),
                custom_question=str(params.get("custom_question") or params.get("question") or ""),
                options=params.get("options"),
                prompt_id=str(params.get("prompt_id") or ""),
            )
        if act == "start_and_commit":
            return self.start_and_commit(
                conv,
                side=params.get("side") or "bot",
                answer=str(params.get("answer") or ""),
                reason=str(params.get("reason") or ""),
                category=str(params.get("category") or ""),
                custom_question=str(params.get("custom_question") or params.get("question") or ""),
                options=params.get("options"),
                prompt_id=str(params.get("prompt_id") or ""),
            )
        if act == "commit":
            return self.commit_answer(
                conv,
                side=params.get("side") or "bot",
                answer=str(params.get("answer") or ""),
                reason=str(params.get("reason") or ""),
            )
        if act == "reveal_with_user":
            return self.reveal_with_user(
                conv,
                answer=str(params.get("answer") or ""),
                reason=str(params.get("reason") or ""),
            )
        if act == "status":
            return self.status(conv, viewer=params.get("viewer", "bot"))
        if act == "cancel":
            res = self.cancel_round(conv)
            return {
                **res,
                "narration_hint": (
                    "这轮心灵感应盲答已取消，随时可以再开一题。"
                    if res["cancelled"]
                    else "当前没有进行中的心灵感应盲答回合。"
                ),
            }
        if act in {"categories", "list_categories"}:
            visible = self.visible_prompts(conv, include_disabled=False)
            counts = {k: 0 for k in PROMPT_CATEGORIES}
            for item in visible:
                cat = item.get("category", "")
                if cat in counts:
                    counts[cat] += 1
            return {
                "categories": [
                    {"id": k, "label": v, "count": counts[k]}
                    for k, v in PROMPT_CATEGORIES.items()
                ],
                "total_prompts": len(visible),
            }
        raise ValueError(
            f"不支持的心灵感应操作：{action}（支持 start/start_and_commit/commit/reveal_with_user/status/cancel/categories）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "save_custom_prompt":
            raw = payload.get("prompt") if isinstance(payload.get("prompt"), Mapping) else payload
            saved = self.save_custom_prompt(raw)
            return {"message": f"自定义默契题「{saved['question'][:18]}」已保存", "prompt": saved}
        if act == "delete_custom_prompt":
            pid = str(payload.get("prompt_id") or payload.get("id") or "").strip()
            self.delete_custom_prompt(pid)
            return {"message": f"已删除自定义默契题 {pid}"}
        if act == "seal_user_commit":
            conv = _conv_from_admin_payload(payload)
            answer = str(payload.get("answer") or "").strip()
            reason = str(payload.get("reason") or "").strip()
            if not answer:
                raise ValueError("请填写要暗锁的用户回答（answer）。")
            custom_q = str(payload.get("custom_question") or payload.get("question") or "").strip()
            category = str(payload.get("category") or "").strip()
            prompt_id = str(payload.get("prompt_id") or "").strip()
            options = payload.get("options")
            force_new = bool(payload.get("force_new", False))

            with self._lock:
                self._prune_expired_locked(time.time())
                existing = self._rounds.get(conv.canonical_key)
                need_start = (
                    force_new
                    or existing is None
                    or existing.get("state") == "revealed"
                    or bool(custom_q)
                    or bool(prompt_id)
                )
                if need_start:
                    self.start_round(
                        conv,
                        first_side="user",
                        category=category,
                        custom_question=custom_q,
                        options=options,
                        prompt_id=prompt_id,
                    )
                res = self.commit_answer(conv, side="user", answer=answer, reason=reason)
            msg = (
                "双方答案均已到齐并同步开牌！"
                if res.get("status") == "revealed"
                else "已私密暗锁你的答案，快去聊天里让 Bot 独立作答并开牌吧！"
            )
            return {
                "message": msg,
                "result": res,
                "conversation": conv.to_meta(),
            }
        if act == "cancel_round":
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                key = _conv_from_admin_payload(payload).canonical_key
            res = self.cancel_round(key)
            return {
                "message": "已取消该会话的进行中盲答回合" if res["cancelled"] else "该会话当前没有进行中的盲答回合",
                "result": res,
            }
        raise ValueError(f"不支持的心灵感应管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active = sum(
                1 for r in self._rounds.values() if r.get("state") != "revealed"
            )
            return {
                **self._stats,
                "active_rounds": active,
                "builtin_prompts": len(self._builtin_prompts),
                "custom_prompts": len(self._custom_prompts),
                "total_prompts": len(self._builtin_prompts) + len(self._custom_prompts),
            }

    def admin_detail(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = []
            for r in sorted(
                self._rounds.values(),
                key=lambda item: float(item.get("created_at", 0.0)),
                reverse=True,
            ):
                if r.get("state") == "revealed":
                    continue
                commits = r.get("commits") or {}
                bot_c = "bot" in commits
                user_c = "user" in commits
                active_rounds.append(
                    {
                        "round_id": r["round_id"],
                        "conversation_key": r["conversation_key"],
                        "conversation_label": r.get("conversation_label", r["conversation_key"]),
                        "state": r["state"],
                        "category": r["category"],
                        "category_label": r["category_label"],
                        "question": r["question"],
                        "options": list(r.get("options") or ()),
                        "bot_committed": bot_c,
                        "user_committed": user_c,
                        "waiting_for": "user" if (bot_c and not user_c) else ("bot" if (user_c and not bot_c) else r["first_side"]),
                        "created_at": r["created_at"],
                        "expires_at": r["expires_at"],
                    }
                )
            all_reveals: list[dict[str, Any]] = []
            for items in self._recent_reveals.values():
                all_reveals.extend(items)
            all_reveals.sort(key=lambda item: float(item.get("revealed_at", 0.0)), reverse=True)
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "round_ttl_seconds": self.round_ttl_seconds,
                },
                "categories": [
                    {"id": k, "label": v} for k, v in PROMPT_CATEGORIES.items()
                ],
                "builtin_prompts": deepcopy(self._builtin_prompts),
                "custom_prompts": [deepcopy(p) for p in self._custom_prompts.values()],
                "active_rounds": active_rounds,
                "recent_reveals": deepcopy(all_reveals[:30]),
                "stats": self.summary_stats(),
            }

    # ------------------------------------------------------------------
    # Persistence & pruning
    # ------------------------------------------------------------------

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, r in self._rounds.items()
            if float(r.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._rounds[key]

    def _enforce_caps_locked(self) -> None:
        if len(self._rounds) > _MAX_ACTIVE_ROUNDS:
            ordered = sorted(
                self._rounds.items(),
                key=lambda kv: float(kv[1].get("created_at", 0.0)),
                reverse=True,
            )[:_MAX_ACTIVE_ROUNDS]
            self._rounds = dict(ordered)
        if len(self._conv_stats) > _MAX_TRACKED_CONVERSATIONS:
            ordered_s = sorted(
                self._conv_stats.items(),
                key=lambda kv: int(kv[1].get("total_rounds", 0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._conv_stats = dict(ordered_s)
        if len(self._recent_reveals) > _MAX_TRACKED_CONVERSATIONS:
            ordered_r = sorted(
                self._recent_reveals.items(),
                key=lambda kv: float((kv[1][-1] if kv[1] else {}).get("revealed_at", 0.0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._recent_reveals = dict(ordered_r)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_prompts"), dict):
            for pid, item in raw["custom_prompts"].items():
                if not isinstance(item, dict):
                    continue
                try:
                    norm_id = str(item.get("id") or pid).strip().lower()
                    if not _PROMPT_ID_RE.fullmatch(norm_id) or norm_id in self._builtin_by_id:
                        continue
                    q = _clean(item.get("question"), 200)
                    if len(q) < 2:
                        continue
                    self._custom_prompts[norm_id] = {
                        "id": norm_id,
                        "category": _normalize_category(item.get("category") or "companion"),
                        "question": q,
                        "options": _normalize_options(item.get("options")),
                        "private_targets": normalize_private_targets(item.get("private_targets")),
                        "enabled": item.get("enabled", True) is not False,
                        "builtin": False,
                    }
                except Exception:
                    continue
        if isinstance(raw.get("rounds"), dict):
            now = time.time()
            for key, r in raw["rounds"].items():
                if (
                    isinstance(r, dict)
                    and isinstance(r.get("commits"), dict)
                    and float(r.get("expires_at", 0.0)) > now
                ):
                    self._rounds[str(key)] = r
        if isinstance(raw.get("recent_prompts"), dict):
            for key, items in raw["recent_prompts"].items():
                if isinstance(items, list):
                    self._recent_prompts[str(key)] = [
                        str(x) for x in items[-_MAX_RECENT_PROMPTS:] if isinstance(x, str)
                    ]
        if isinstance(raw.get("conv_stats"), dict):
            for key, st in raw["conv_stats"].items():
                if isinstance(st, dict):
                    self._conv_stats[str(key)] = {
                        "total_rounds": max(0, int(st.get("total_rounds", 0) or 0)),
                        "matched_rounds": max(0, int(st.get("matched_rounds", 0) or 0)),
                        "streak": max(0, int(st.get("streak", 0) or 0)),
                        "best_streak": max(0, int(st.get("best_streak", 0) or 0)),
                        "score_sum": max(0, int(st.get("score_sum", 0) or 0)),
                    }
        if isinstance(raw.get("recent_reveals"), dict):
            for key, items in raw["recent_reveals"].items():
                if isinstance(items, list):
                    self._recent_reveals[str(key)] = [
                        dict(x) for x in items[-_MAX_RECENT_REVEALS_PER_CONV:] if isinstance(x, dict)
                    ]
        if isinstance(raw.get("stats"), dict):
            for k in self._stats:
                try:
                    self._stats[k] = max(0, int(raw["stats"].get(k, self._stats[k])))
                except (TypeError, ValueError):
                    pass

    def _save_locked(self) -> None:
        try:
            write_json_atomic(
                self.storage_path,
                {
                    "schema": 1,
                    "custom_prompts": self._custom_prompts,
                    "rounds": self._rounds,
                    "recent_prompts": self._recent_prompts,
                    "conv_stats": self._conv_stats,
                    "recent_reveals": self._recent_reveals,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
