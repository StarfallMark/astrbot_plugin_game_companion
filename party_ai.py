from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Awaitable, Callable
from typing import Any

from .undercover import UndercoverGame, contains_secret_word
from .werewolf import WerewolfGame

LLMCallable = Callable[[str, str], Awaitable[str]]

DEFAULT_LLM_TIMEOUT = 5.5
MAX_AI_SPEECH_CHARS = 90

_LEADING_SPEAKER_PREFIX_RE = re.compile(
    r"^(?:\[?[\w\u4e00-\u9fff]{1,16}\]?\s*[:：]\s*)"
)

# Strictly blocks wolves from accidentally confessing their role or night kills
_WOLF_LEAK_RE = re.compile(
    r"(?:我是狼|我就是狼|我其实?是狼|我狼人|作为狼人|我们狼|狼队友|狼同伴|狼队|"
    r"昨晚我刀|我刀了|今晚刀|我们刀|我晚上杀|我袭击了|我拿的?是狼|我的身份是狼)"
)

# Blocks undercover / blank players from meta-leaking role or phrasing "我的词是..."
_UNDERCOVER_META_LEAK_RE = re.compile(
    r"(?:我是卧底|我是平民|我是白板|我其实?是白板|我没有词|我没拿到词|我的词是|"
    r"我拿到的词是|卧底词是|平民词是|白板身份)"
)


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Safely extract the first valid JSON object from arbitrary LLM text."""
    decoder = json.JSONDecoder()
    value = str(text or "").strip()
    for index, character in enumerate(value):
        if character != "{":
            continue
        try:
            parsed, _end = decoder.raw_decode(value[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _clean_line(raw: Any, *, max_len: int = MAX_AI_SPEECH_CHARS) -> str:
    text = " ".join(str(raw or "").strip().split())
    text = text.strip("\"'“”‘’`")
    text = _LEADING_SPEAKER_PREFIX_RE.sub("", text).strip()
    text = text.strip("\"'“”‘’`")
    if not text:
        return ""
    if len(text) <= max_len:
        return text
    # Prefer cutting cleanly at Chinese punctuation if near limit
    trimmed = text[:max_len]
    for sep in ("。", "！", "？", "；", "，"):
        pos = trimmed.rfind(sep)
        if pos >= max_len // 2:
            return trimmed[: pos + 1]
    return trimmed


def sanitize_werewolf_speech(
    raw: Any,
    *,
    role: str,
    max_len: int = MAX_AI_SPEECH_CHARS,
) -> str:
    """Sanitize one werewolf speech and block any wolf self-leak or malformed text."""
    text = _clean_line(raw, max_len=max_len)
    if len(text) < 4:
        return ""
    if "{" in text or "}" in text:
        return ""
    if role == "werewolf" and _WOLF_LEAK_RE.search(text):
        return ""
    return text


def sanitize_undercover_speech(
    raw: Any,
    *,
    own_word: str,
    is_blank: bool = False,
    max_len: int = MAX_AI_SPEECH_CHARS,
) -> str:
    """Sanitize one undercover clue and strictly block secret-word or role leaks."""
    text = _clean_line(raw, max_len=max_len)
    if len(text) < 4:
        return ""
    if "{" in text or "}" in text:
        return ""
    if _UNDERCOVER_META_LEAK_RE.search(text):
        return ""
    if not is_blank and own_word and contains_secret_word(own_word, text):
        return ""
    return text


def _decision_client_usable(decision_client: Any) -> bool:
    if decision_client is None:
        return False
    if not callable(getattr(decision_client, "choose", None)):
        return False
    checker = getattr(decision_client, "is_configured", None)
    if callable(checker):
        try:
            return bool(checker())
        except Exception:
            return False
    return True


# ---------------------------------------------------------------------------
# 1. Werewolf AI Speech Generator (1-batch LLM + vivid 0-token rule fallback)
# ---------------------------------------------------------------------------


def _format_target(num: int | None, name: str) -> str:
    if num is not None and name:
        return f"{num}号{name}"
    if name:
        return name
    return "场上某位玩家"


def _rule_werewolf_speech(
    item: dict[str, Any],
    game: WerewolfGame,
    *,
    stance_override: str = "",
) -> str:
    """Generate vivid, archetype-varied, strictly non-cheating Werewolf speech."""
    role = str(item.get("role") or "villager")
    archetype = str(item.get("archetype") or "逻辑派")
    seat_num = int(item.get("seat_number") or 1)
    round_num = int(item.get("round") or game.round)
    dawn = item.get("dawn_report") or {}
    peaceful = bool(dawn.get("peaceful", True))
    death_names: list[str] = list(dawn.get("death_names") or [])
    suspect_label = _format_target(
        item.get("suggested_suspect_number"),
        str(item.get("suggested_suspect_name") or ""),
    )

    pub = game.snapshot()
    last_tally: list[dict[str, Any]] = list(pub.get("last_vote_tally") or [])
    recent_speeches: list[dict[str, Any]] = list(pub.get("speeches_this_round") or [])
    variant = (seat_num + round_num) % 3

    # 1. Seer: authentically shares check intel!
    if role == "seer":
        checks: list[dict[str, Any]] = list(item.get("seer_checks") or [])
        if checks:
            latest = checks[-1]
            c_target = _format_target(
                latest.get("target_seat_number"),
                str(latest.get("target_name") or ""),
            )
            if latest.get("result") == "wolves":
                templates = (
                    f"我直接起跳预言家！昨晚查验了{c_target}，是一张查杀狼牌，今天请大家齐票出他！",
                    f"好人听我说，我是真预言家。第{round_num}夜我验到{c_target}是狼人，警下别犹豫直接推他。",
                    f"不藏了，我跳预言家报查杀：{c_target}就是昨晚验出的狼，今天优先出这张狼牌！",
                )
                return templates[variant]
            templates = (
                f"我起跳预言家报金水：昨晚查验{c_target}是好人！目前我重点怀疑{suspect_label}，听听他的发言。",
                f"我是预言家，昨晚验了{c_target}是金水好人，可以放心保一手。今天建议把目光放在{suspect_label}身上。",
                f"报一下预言家视野：{c_target}是昨晚的查验好人。场上我感觉{suspect_label}有点划水，先重点盯他。",
            )
            return templates[variant]

    # 2. Witch: subtle, tactical hints without reckless early exposure
    if role == "witch":
        saved_names: list[str] = list(item.get("witch_saved_names") or [])
        if peaceful and saved_names and round_num == 1:
            saved_one = saved_names[-1]
            templates = (
                f"昨晚平安夜说明好人轮次很稳，我感觉{saved_one}整体状态偏正，倒是{suspect_label}让我有点拿不准。",
                f"第一天平安夜信息不多，但我直觉{saved_one}大概率是好人，今天先重点听听{suspect_label}的解释。",
                f"平安夜大家别慌着乱推，我偏向先保一下{saved_one}，把票型压力给到{suspect_label}试试反应。",
            )
            return templates[variant]
        if archetype in {"逻辑派", "谨慎派"}:
            return (
                f"第{round_num}天局势渐明了，我手里有自己的判断。综合发言和票型，"
                f"我觉得{suspect_label}嫌疑最大，建议先盘清他的立场。"
            )
        return (
            f"刚才仔细听了一圈，{suspect_label}的逻辑有点飘忽，今天我大概率会把票投给{suspect_label}。"
        )

    # 3. Hunter: fearless & assertive
    if role == "hunter":
        if stance_override == "cautious":
            return (
                f"我是一张不怕验也不怕推的好人牌。目前看下来{suspect_label}的视角很奇怪，"
                "大家先别急着乱站边，重点审他。"
            )
        templates = (
            f"先表个态，我身份很硬不怕对冲！这轮我看{suspect_label}一直在带节奏，今天优先把压力给到他。",
            f"我是好人而且底气很足，狼人别想轻松扛推我。从目前信息看，{suspect_label}最像藏在暗处的那张牌。",
            f"我性格直话直说：{suspect_label}这轮发言有点心虚，要是没人给更硬的逻辑，我就认准出{suspect_label}。",
        )
        return templates[variant]

    # 4. Werewolf: blends smoothly, NEVER leaks wolf identity or teammates!
    if role == "werewolf":
        dawn_lead = (
            "昨晚平安夜大家信息都很少，"
            if peaceful
            else f"昨晚{'、'.join(death_names)}倒牌挺意外的，"
        )
        if archetype == "逻辑派":
            return (
                f"{dawn_lead}我是普通好人。按现有信息盘下来，{suspect_label}的行为逻辑对不太上，今天我倾向先出{suspect_label}。"
            )
        if archetype == "谨慎派":
            return (
                f"{dawn_lead}我觉得现在别盲目跟风，但{suspect_label}给我的感觉偏狼面，建议大家重点关注他的投票。"
            )
        if archetype == "活跃派":
            return (
                f"{dawn_lead}兄弟们别划水啦！我怎么越看越觉得{suspect_label}像在装好人，这轮不如直接把{suspect_label}送上公投台！"
            )
        if archetype == "直觉派":
            return (
                f"我这人靠直觉打牌，今天不知怎么总觉得{suspect_label}眼神躲闪、发言浮躁，先挂他一张焦点票。"
            )
        return (
            f"{dawn_lead}我仔细观察了全场节奏，{suspect_label}刚才的站位最可疑，如果后面没反转我会投{suspect_label}。"
        )

    # 5. Villager: authentic, grounded in dawn / votes / earlier speeches
    vote_note = ""
    if last_tally and round_num >= 2:
        vote_note = "结合上一轮的公投票型，"
    elif recent_speeches:
        prev = recent_speeches[-1]
        vote_note = f"听完前面{prev['seat_number']}号{prev['name']}的发言，"

    dawn_note = (
        "昨晚是平安夜，信息量偏少。"
        if peaceful
        else f"昨晚{'、'.join(death_names)}倒牌，狼队刀法挺果断。"
    )

    if archetype == "逻辑派":
        return f"{dawn_note}{vote_note}我站在好人视角盘下来，{suspect_label}的逻辑漏洞最明显，今天优先查清或票他。"
    if archetype == "直觉派":
        return f"{dawn_note}我纯好人一枚，直觉告诉我{suspect_label}有点不对劲，说话太刻意了，今天先投{suspect_label}试试水。"
    if archetype == "谨慎派":
        return f"{dawn_note}{vote_note}我觉得先别急着被带节奏，但目前{suspect_label}的嫌疑确实偏高，大家投票前再核对一下。"
    if archetype == "活跃派":
        return f"{dawn_note}好人们快支棱起来！{vote_note}我强烈怀疑{suspect_label}在浑水摸鱼，今天不如集中火力投{suspect_label}！"
    return f"{dawn_note}{vote_note}我一直在观察各位的发言细节，感觉{suspect_label}最像藏身份的人，本轮暂定投他。"


def _build_werewolf_batch_prompt(
    pending: list[dict[str, Any]],
    game: WerewolfGame,
) -> tuple[str, str]:
    pub = game.snapshot()
    dawn = pub.get("dawn_report") or {}
    if dawn.get("peaceful", True):
        dawn_desc = "昨夜平安夜，无人倒牌"
    else:
        dawn_desc = "昨夜倒牌：" + "、".join(dawn.get("death_names") or [])

    living_desc = "、".join(
        f"{s['seat_number']}号{s['name']}"
        for s in pub.get("seats", [])
        if s.get("alive")
    )

    recent_lines: list[str] = []
    for sp in (pub.get("speeches_this_round") or [])[-6:]:
        recent_lines.append(f"{sp['seat_number']}号{sp['name']}: {sp['text'][:55]}")

    last_votes: list[str] = []
    for vt in (pub.get("last_vote_tally") or [])[:9]:
        last_votes.append(f"{vt['voter_seat_number']}号->{vt['target_name']}")

    seat_specs: list[str] = []
    for item in pending:
        role = item["role"]
        suspect = _format_target(
            item.get("suggested_suspect_number"),
            str(item.get("suggested_suspect_name") or ""),
        )
        priv_note = ""
        if role == "werewolf":
            allies = "、".join(
                f"{a['seat_number']}号{a['name']}"
                for a in item.get("known_allies", [])
            )
            priv_note = (
                f"秘密身份=狼人(同伴:{allies or '无'})；严禁自爆或提狼队友，伪装好人把矛头引向{suspect}"
            )
        elif role == "seer":
            checks = item.get("seer_checks") or []
            if checks:
                last_c = checks[-1]
                priv_note = (
                    f"秘密身份=预言家(昨晚验了{last_c['target_seat_number']}号{last_c['target_name']}={last_c['result_label']})；"
                    "可果断跳预言家报查验"
                )
            else:
                priv_note = "秘密身份=预言家"
        elif role == "witch":
            saved = "、".join(item.get("witch_saved_names") or [])
            priv_note = (
                f"秘密身份=女巫(救过:{saved or '无'})；谨慎引导好人，怀疑{suspect}"
            )
        elif role == "hunter":
            priv_note = f"秘密身份=猎人；发言硬气，重点怀疑{suspect}"
        else:
            priv_note = f"秘密身份=村民；按场上公开信息推理，怀疑{suspect}"

        persona = f" 人设:{item['persona'][:30]}" if item.get("persona") else ""
        seat_specs.append(
            f"- {item['seat_id']} ({item['seat_number']}号{item['name']}, {item['archetype']}{persona}): {priv_note}"
        )

    system = (
        "你是《月影狼人杀》多角色AI发言编剧。为下列AI座位各写一句25-70字自然口语中文白天发言。"
        "严格遵守角色立场与性格差异，严禁狼人自爆或泄露同伴，严禁使用非本角色可知的作弊信息。"
        "只输出单个JSON对象，键为seat_id，值为发言字符串，不要Markdown代码块或额外说明。"
    )
    parts = [
        f"当前：第{game.round}天白天 | {dawn_desc}",
        f"存活：{living_desc}",
    ]
    if last_votes:
        parts.append("上轮投票：" + "，".join(last_votes))
    if recent_lines:
        parts.append("本轮已有发言：\n" + "\n".join(recent_lines))
    parts.append("需要生成发言的AI座位：\n" + "\n".join(seat_specs))
    example_keys = ", ".join(
        f'"{item["seat_id"]}":"..."' for item in pending[:2]
    )
    parts.append(f"只输出JSON：{{{example_keys}}}")
    return system, "\n".join(parts)


async def generate_werewolf_speeches(
    game: WerewolfGame,
    *,
    mode: str = "llm",
    decision_client: Any = None,
    llm_call: LLMCallable | None = None,
    timeout: float = DEFAULT_LLM_TIMEOUT,
) -> dict[str, str]:
    """Generate all pending living AI speeches for Werewolf in at most ONE LLM call."""
    pending = game.pending_ai_speeches()
    if not pending:
        return {}

    # Optional lightweight stance choice via DecisionClient when LLM is not provided
    stance_map: dict[str, str] = {}
    if (
        mode != "rule"
        and llm_call is None
        and _decision_client_usable(decision_client)
    ):
        try:
            state = {
                "game": "werewolf",
                "round": game.round,
                "living_count": sum(1 for s in game.seats if s.alive),
            }
            answer = await asyncio.wait_for(
                decision_client.choose(
                    "选择本轮白天讨论整体发言风格基调",
                    {"bold": "强势施压", "cautious": "谨慎分析"},
                    state=state,
                ),
                timeout=min(float(timeout), 2.5),
            )
            chosen_stance = str(getattr(answer, "value", "") or "")
            if chosen_stance in {"bold", "cautious"}:
                for item in pending:
                    stance_map[item["seat_id"]] = chosen_stance
        except Exception:
            stance_map = {}

    fallback: dict[str, str] = {
        item["seat_id"]: _rule_werewolf_speech(
            item, game, stance_override=stance_map.get(item["seat_id"], "")
        )
        for item in pending
    }

    if str(mode or "llm").strip().lower() == "rule" or llm_call is None:
        return fallback

    system, prompt = _build_werewolf_batch_prompt(pending, game)
    parsed: dict[str, Any] = {}
    try:
        raw = await asyncio.wait_for(llm_call(system, prompt), timeout=float(timeout))
        parsed = extract_json_object(raw) or {}
    except Exception:
        return fallback

    result: dict[str, str] = {}
    for item in pending:
        sid = item["seat_id"]
        cleaned = sanitize_werewolf_speech(parsed.get(sid), role=str(item["role"]))
        result[sid] = cleaned if cleaned else fallback[sid]
    return result


# ---------------------------------------------------------------------------
# 2. Undercover AI Speech Generator (1-batch LLM + trait-based 0-token fallback)
# ---------------------------------------------------------------------------

_ARCHETYPE_CLUE_WRAPPERS: dict[str, tuple[str, ...]] = {
    "逻辑派": (
        "从核心属性来看，{hint}。",
        "按我的理解，它最大的特点就是{hint}。",
    ),
    "直觉派": (
        "我第一反应就是{hint}。",
        "说起这个，我脑海里立刻浮现出{hint}。",
    ),
    "谨慎派": (
        "我先给个稳妥点的描述：{hint}。",
        "尽量别说太直白吧，大概就是{hint}。",
    ),
    "活跃派": (
        "哈哈这个太熟了！{hint}！",
        "一看到词就懂了，关键特点在于{hint}！",
    ),
    "观察派": (
        "细想一下它的场景，{hint}。",
        "平时留心观察会发现，{hint}。",
    ),
}

_BLANK_CHAMELEON_TEMPLATES: tuple[str, ...] = (
    "听前面几位的方向我挺有共鸣的，日常里确实很容易碰到它。",
    "大家描述的感觉蛮贴切的，我觉得它在特定场合存在感很强。",
    "顺着这个思路说，这东西很多人都不陌生，细节上各有特色。",
    "从体验上来说挺直观的，大家心里应该都有一个熟悉画面。",
    "我也觉得前面说得挺准，它确实算大家生活里常聊到的那一类。",
)


def _rule_undercover_speech(
    item: dict[str, Any],
    used_sentences: set[str],
) -> str:
    """Generate clever, varied, strictly non-leaking Undercover clue without LLM."""
    own_word = str(item.get("my_word") or "")
    is_blank = bool(item.get("is_blank", False))
    archetype = str(item.get("archetype") or "逻辑派")
    seat_num = int(item.get("seat_number") or 1)
    round_num = int(item.get("round") or 1)
    cat_label = str(item.get("category_label") or "生活")

    if is_blank:
        prior = list(item.get("round_clues") or []) + list(item.get("prior_clues") or [])
        base_idx = (seat_num + round_num) % len(_BLANK_CHAMELEON_TEMPLATES)
        for offset in range(len(_BLANK_CHAMELEON_TEMPLATES)):
            cand = _BLANK_CHAMELEON_TEMPLATES[
                (base_idx + offset) % len(_BLANK_CHAMELEON_TEMPLATES)
            ]
            if prior and offset == 0 and round_num >= 2:
                cand = "结合前几轮大家的线索，我感觉它的定位和大家说的挺一致，挺常见的。"
            if cand not in used_sentences:
                used_sentences.add(cand)
                return cand
        return _BLANK_CHAMELEON_TEMPLATES[base_idx]

    shared_hints = [str(h) for h in (item.get("shared_hints") or []) if h]
    own_hints = [str(h) for h in (item.get("own_hints") or []) if h]

    # Round 1 prefers broader/shared traits; Round 2+ leans toward distinctive own traits!
    if round_num == 1:
        ordered_hints = shared_hints + own_hints
    else:
        ordered_hints = own_hints + shared_hints

    wrappers = _ARCHETYPE_CLUE_WRAPPERS.get(
        archetype, _ARCHETYPE_CLUE_WRAPPERS["逻辑派"]
    )

    if ordered_hints:
        start_idx = (seat_num + round_num - 2) % len(ordered_hints)
        for offset in range(len(ordered_hints)):
            raw_hint = ordered_hints[(start_idx + offset) % len(ordered_hints)]
            if own_word and contains_secret_word(own_word, raw_hint):
                continue
            wrapper = wrappers[(seat_num + round_num + offset) % len(wrappers)]
            sentence = wrapper.format(hint=raw_hint.rstrip("。！？"))
            sentence = sanitize_undercover_speech(
                sentence, own_word=own_word, is_blank=False
            )
            if sentence and sentence not in used_sentences:
                used_sentences.add(sentence)
                return sentence
        # If all wrapped variants already used, return raw hint with mild suffix
        for raw_hint in ordered_hints:
            if own_word and contains_secret_word(own_word, raw_hint):
                continue
            alt = f"我补充一点：{raw_hint.rstrip('。！？')}。"
            if alt not in used_sentences:
                used_sentences.add(alt)
                return alt

    # Custom word or exhausted hints: safe generic category/length-aware clues
    word_len = max(1, len(own_word))
    generics = (
        f"这个词和「{cat_label}」挺相关，平时一提大家脑海里很快就有画面。",
        f"它是一个 {word_len} 个字的常见概念，外观或用途都有鲜明辨识度。",
        "和同类事物放在一起比较的话，它有自己非常独特的小特征。",
        "在对应的生活场景里几乎离不开它，体验上挺有代表性的。",
    )
    base = generics[(seat_num + round_num) % len(generics)]
    used_sentences.add(base)
    return base


def _build_undercover_batch_prompt(
    pending: list[dict[str, Any]],
    game: UndercoverGame,
) -> tuple[str, str]:
    prior_lines: list[str] = []
    pub = game.snapshot()
    for clue in (pub.get("clue_history") or [])[-10:]:
        prior_lines.append(f"第{clue['round']}轮 {clue['seat_number']}号{clue['name']}: {clue['text'][:45]}")

    seat_specs: list[str] = []
    for item in pending:
        persona = f" 人设:{item['persona'][:28]}" if item.get("persona") else ""
        if item.get("is_blank"):
            secret_desc = "秘密词语=【白板(没有词)】；请结合场上已有线索含糊伪装，不要暴露没词"
        else:
            secret_desc = (
                f"秘密词语=「{item['my_word']}」；用一句自然中文描述它的特征，"
                "严禁出现原词中完整词语，也别太直白送分"
            )
        seat_specs.append(
            f"- {item['seat_id']} ({item['seat_number']}号{item['name']}, {item['archetype']}{persona}): {secret_desc}"
        )

    system = (
        "你是《谁是卧底》多角色AI线索编剧。为下列AI座位各写一句14-45字自然中文描述线索。"
        "每个座位只知道自己的词（不知道其他人的词）。严禁直接包含自己的原词，严禁说出“我是卧底/平民/白板”。"
        "不同座位表达角度尽量差异化。只输出单个JSON对象，键为seat_id，值为线索字符串，不要Markdown代码块。"
    )
    parts = [
        f"当前：第{game.round}轮 | 主题：{pub.get('category_label', '词海迷局')}",
    ]
    if prior_lines:
        parts.append("场上已有线索：\n" + "\n".join(prior_lines))
    parts.append("需要生成线索的AI座位：\n" + "\n".join(seat_specs))
    example_keys = ", ".join(
        f'"{item["seat_id"]}":"..."' for item in pending[:2]
    )
    parts.append(f"只输出JSON：{{{example_keys}}}")
    return system, "\n".join(parts)


async def generate_undercover_speeches(
    game: UndercoverGame,
    *,
    mode: str = "llm",
    decision_client: Any = None,
    llm_call: LLMCallable | None = None,
    timeout: float = DEFAULT_LLM_TIMEOUT,
) -> dict[str, str]:
    """Generate all pending living AI clues for Undercover in at most ONE LLM call."""
    _ = decision_client  # Reserved for unified signature compatibility
    pending = game.pending_ai_speeches()
    if not pending:
        return {}

    used_sentences: set[str] = {
        str(c.get("text") or "") for c in game.snapshot().get("clue_history", [])
    }
    fallback: dict[str, str] = {
        item["seat_id"]: _rule_undercover_speech(item, used_sentences)
        for item in pending
    }

    if str(mode or "llm").strip().lower() == "rule" or llm_call is None:
        return fallback

    system, prompt = _build_undercover_batch_prompt(pending, game)
    parsed: dict[str, Any] = {}
    try:
        raw = await asyncio.wait_for(llm_call(system, prompt), timeout=float(timeout))
        parsed = extract_json_object(raw) or {}
    except Exception:
        return fallback

    result: dict[str, str] = {}
    for item in pending:
        sid = item["seat_id"]
        cleaned = sanitize_undercover_speech(
            parsed.get(sid),
            own_word=str(item.get("my_word") or ""),
            is_blank=bool(item.get("is_blank", False)),
        )
        result[sid] = cleaned if cleaned else fallback[sid]
    return result
