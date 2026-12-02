from __future__ import annotations

import re
import secrets
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

TwentyQuestionsMode = Literal["bot_host", "player_host"]
TwentyQuestionsPhase = Literal["active", "finished"]
JudgeVerdict = Literal["yes", "no", "close", "irrelevant", "solved"]
PlayerVerdict = Literal["yes", "no", "close", "irrelevant", "correct"]
HistoryActor = Literal["human", "bot", "system"]
HistoryKind = Literal["question", "guess", "verdict", "hint", "system"]

CONCEPT_CATEGORIES: tuple[str, ...] = (
    "日常物品",
    "美食饮品",
    "自然动物",
    "场所建筑",
    "职业爱好",
    "经典文化",
)

VERDICT_LABELS: dict[str, str] = {
    "yes": "是",
    "no": "否",
    "close": "很接近",
    "irrelevant": "无关",
    "solved": "猜中了",
    "correct": "猜中了",
}

DEFAULT_BOT_REPLIES: dict[str, str] = {
    "yes": "是的，思路很对！",
    "no": "不是哦，可以换个方向试试。",
    "close": "非常接近了，再往前推一步！",
    "irrelevant": "和这个不太相关呢。",
    "solved": "答对啦！心有灵犀！",
}

_PLAYER_VERDICT_ALIASES: dict[str, PlayerVerdict] = {
    "yes": "yes",
    "y": "yes",
    "true": "yes",
    "是": "yes",
    "是的": "yes",
    "对": "yes",
    "对的": "yes",
    "没错": "yes",
    "no": "no",
    "n": "no",
    "false": "no",
    "否": "no",
    "不是": "no",
    "不对": "no",
    "错": "no",
    "没有": "no",
    "close": "close",
    "partial": "close",
    "接近": "close",
    "很接近": "close",
    "差不多": "close",
    "快了": "close",
    "有点像": "close",
    "irrelevant": "irrelevant",
    "unknown": "irrelevant",
    "无关": "irrelevant",
    "不相关": "irrelevant",
    "不确定": "irrelevant",
    "correct": "correct",
    "solved": "correct",
    "bingo": "correct",
    "猜中": "correct",
    "猜中了": "correct",
    "答对了": "correct",
    "猜对了": "correct",
    "对了": "correct",
}

_JUDGE_VERDICT_ALIASES: dict[str, JudgeVerdict] = {
    "yes": "yes",
    "是": "yes",
    "是的": "yes",
    "no": "no",
    "否": "no",
    "不是": "no",
    "close": "close",
    "partial": "close",
    "接近": "close",
    "很接近": "close",
    "irrelevant": "irrelevant",
    "无关": "irrelevant",
    "solved": "solved",
    "correct": "solved",
    "猜中": "solved",
    "猜中了": "solved",
}

_LEADING_GUESS_PREFIXES: tuple[str, ...] = (
    "我猜答案是",
    "我的答案是",
    "正确答案是",
    "答案应该是",
    "谜底应该是",
    "我猜应该是",
    "我猜一定是",
    "我猜就是",
    "我猜是",
    "猜答案是",
    "猜一下是",
    "猜一猜是",
    "答案是",
    "谜底是",
    "是不是",
    "该不会是",
    "会不会是",
    "难道是",
    "莫非是",
    "应该是",
    "一定是",
    "肯定是",
    "就是",
    "这是",
    "它是",
    "他是",
    "她是",
    "我猜",
    "猜猜",
    "答案",
    "谜底",
    "是",
)

_TRAILING_GUESS_SUFFIXES: tuple[str, ...] = (
    "对不对",
    "是不是",
    "对吗",
    "对吧",
    "对么",
    "是吗",
    "是吧",
    "吗",
    "嘛",
    "么",
    "吧",
    "呢",
    "呀",
    "啊",
    "啦",
    "哇",
    "咯",
    "哦",
)

_LEADING_CLASSIFIERS: tuple[str, ...] = (
    "一个",
    "一只",
    "一把",
    "一颗",
    "一张",
    "一种",
    "一台",
    "一碗",
    "一杯",
    "一座",
    "一位",
    "一部",
    "一本",
    "一条",
    "一棵",
    "一朵",
    "一件",
    "一双",
    "一副",
    "一块",
    "一片",
    "一盏",
    "一场",
    "一道",
    "一项",
    "一门",
    "一幅",
    "一次",
    "一顿",
)

_ENGLISH_GUESS_PREFIX_RE = re.compile(
    r"^(?:is\s+it|it\s+is|it's|my\s+guess\s+is|answer\s+is|guess)\s+(?:an?\s+|the\s+)?",
    re.IGNORECASE,
)

_DEFAULT_OPENING_QUESTIONS: tuple[str, ...] = (
    "你想好要让我猜什么了吗？我的第一问：它是现实中能直接看到或摸到的具体事物吗？",
    "来试试我们的默契吧！第一问：你心里想的东西是有生命的吗？",
    "准备好了！第一问：它在日常生活里经常会出现在我们身边吗？",
)


@dataclass(frozen=True, slots=True)
class TwentyQuestionsConcept:
    """One secret concept for Bot-hosted 20 Questions."""

    answer: str
    aliases: tuple[str, ...]
    category: str
    hints: tuple[str, ...]
    starter_clue: str

    def normalized_terms(self) -> set[str]:
        terms = {_normalize_token(self.answer)}
        for alias in self.aliases:
            normalized = _normalize_token(alias)
            if normalized:
                terms.add(normalized)
        terms.discard("")
        return terms


def _normalize_token(value: Any) -> str:
    return re.sub(r"[\s\W_]+", "", str(value or "").strip().lower())


def clean_text(value: Any, *, limit: int = 200) -> str:
    cleaned = " ".join(str(value or "").strip().split())
    if not cleaned:
        raise ValueError("内容不能为空")
    if len(cleaned) > limit:
        raise ValueError(f"内容不能超过 {limit} 个字符")
    return cleaned


def clean_tag(value: Any, *, limit: int = 12) -> str:
    raw = " ".join(str(value or "").strip().split())
    raw = raw.strip("，。！？、；：,.!?;:\"'“”‘’()（）[]【】#")
    return raw[:limit]


def normalize_mode(value: Any) -> TwentyQuestionsMode:
    normalized = str(value or "bot_host").strip().lower()
    aliases: dict[str, TwentyQuestionsMode] = {
        "bot_host": "bot_host",
        "bot": "bot_host",
        "bot出题": "bot_host",
        "bot想词": "bot_host",
        "玩家猜": "bot_host",
        "player_host": "player_host",
        "player": "player_host",
        "reverse": "player_host",
        "玩家出题": "player_host",
        "玩家想词": "player_host",
        "bot猜": "player_host",
    }
    mode = aliases.get(normalized)
    if mode is None:
        raise ValueError("不支持的 20 问模式")
    return mode


def normalize_judge_verdict(value: Any) -> JudgeVerdict:
    key = str(value or "").strip().lower()
    return _JUDGE_VERDICT_ALIASES.get(key, "irrelevant")


def normalize_player_verdict(value: Any) -> PlayerVerdict:
    key = str(value or "").strip().lower().strip("！!。.?？，, ")
    verdict = _PLAYER_VERDICT_ALIASES.get(key)
    if verdict is None:
        raise ValueError("无效的判定选项，请选择：是、否、接近、无关或猜中了")
    return verdict


def extract_candidate_guesses(text: str) -> set[str]:
    """Extract safe normalized exact-guess candidates without matching casual mentions."""
    raw = str(text or "").strip()
    if not raw:
        return set()

    candidates: set[str] = set()
    stripped_en = _ENGLISH_GUESS_PREFIX_RE.sub("", raw).strip()
    for base in (raw, stripped_en):
        token = _normalize_token(base)
        if not token:
            continue
        candidates.add(token)

        # Strip explicit trailing conversational particles first.
        trimmed = token
        for _ in range(3):
            changed = False
            for suffix in _TRAILING_GUESS_SUFFIXES:
                if trimmed.endswith(suffix) and len(trimmed) > len(suffix):
                    trimmed = trimmed[: -len(suffix)]
                    candidates.add(trimmed)
                    changed = True
                    break
            if not changed:
                break

        # Strip explicit guessing prefixes only (never arbitrary mid-sentence words).
        prefixed = trimmed
        for _ in range(2):
            changed = False
            for prefix in _LEADING_GUESS_PREFIXES:
                if prefixed.startswith(prefix) and len(prefixed) > len(prefix):
                    prefixed = prefixed[len(prefix) :]
                    candidates.add(prefixed)
                    changed = True
                    break
            if not changed:
                break

        # Strip one leading classifier (e.g. "是一把雨伞吗" -> "一把雨伞" -> "雨伞").
        for classifier in _LEADING_CLASSIFIERS:
            if prefixed.startswith(classifier) and len(prefixed) > len(classifier):
                candidates.add(prefixed[len(classifier) :])
                break

    candidates.discard("")
    return candidates


def _compact_question_tag(question: str, *, limit: int = 8) -> str:
    """Derive a crisp short tag from a Bot question in player_host mode (0 LLM tokens)."""
    cleaned = " ".join(str(question or "").strip().split())
    if not cleaned:
        return ""
    # Take the last clause if the Bot included a short greeting/prefix before a colon.
    for sep in ("：", ":", "，", ","):
        if sep in cleaned:
            tail = cleaned.rsplit(sep, 1)[-1].strip()
            if len(tail) >= 3:
                cleaned = tail
    cleaned = re.sub(
        r"^(?:请问|那么|那|你心里想的|你想象的|你说的|这个东西|它|他|她|这)",
        "",
        cleaned,
    )
    cleaned = re.sub(r"^(?:是不是|会不会|能不能|可不可以|有没有|是否)", "", cleaned)
    cleaned = re.sub(r"(?:吗|嘛|么|呢|吧|对不对|是不是)?[？?！!。.]*$", "", cleaned)
    cleaned = clean_tag(cleaned, limit=limit)
    return cleaned


def concept_from_mapping(data: Mapping[str, Any]) -> TwentyQuestionsConcept:
    """Validate and construct a TwentyQuestionsConcept from a mapping (e.g. custom LLM output)."""
    answer = " ".join(str(data.get("answer") or "").strip().split())[:40]
    if len(answer) < 1:
        raise ValueError("谜底不能为空")
    category = " ".join(str(data.get("category") or "").strip().split())[:20] or "日常物品"
    starter_clue = " ".join(str(data.get("starter_clue") or "").strip().split())[:120]
    if len(starter_clue) < 6:
        raise ValueError("开场提示信息不足")

    raw_aliases = data.get("aliases") or ()
    aliases: list[str] = []
    if isinstance(raw_aliases, (list, tuple)):
        for item in raw_aliases:
            text = " ".join(str(item or "").strip().split())[:40]
            if text and _normalize_token(text) != _normalize_token(answer) and text not in aliases:
                aliases.append(text)
            if len(aliases) >= 10:
                break

    raw_hints = data.get("hints") or ()
    hints: list[str] = []
    if isinstance(raw_hints, (list, tuple)):
        for item in raw_hints:
            text = " ".join(str(item or "").strip().split())[:120]
            if text and text not in hints:
                hints.append(text)
            if len(hints) >= 5:
                break
    if len(hints) < 3:
        raise ValueError("渐进提示至少需要 3 条")

    return TwentyQuestionsConcept(
        answer=answer,
        aliases=tuple(aliases),
        category=category,
        hints=tuple(hints),
        starter_clue=starter_clue,
    )


def pick_concept(
    *,
    exclude_answers: Iterable[str] = (),
    category: str = "",
) -> TwentyQuestionsConcept:
    """Pick a random curated concept using secrets, avoiding recently used answers."""
    excluded = {_normalize_token(item) for item in exclude_answers if str(item or "").strip()}
    cat = str(category or "").strip()
    pool = [c for c in CONCEPT_BANK if not cat or c.category == cat] or list(CONCEPT_BANK)
    fresh = [c for c in pool if _normalize_token(c.answer) not in excluded]
    return secrets.choice(fresh or pool)


def default_opening_question() -> str:
    """Return a zero-token binary-splitting opening question for player_host mode."""
    return secrets.choice(_DEFAULT_OPENING_QUESTIONS)


@dataclass(slots=True)
class TwentyQuestionsGame:
    """Cozy 1v1 20 Questions game supporting bot_host and player_host modes."""

    mode: TwentyQuestionsMode = "bot_host"
    max_questions: int = 20
    max_hints: int = 3
    concept: TwentyQuestionsConcept | None = None
    difficulty: Difficulty = "normal"
    exclude_answers: tuple[str, ...] = ()
    phase: TwentyQuestionsPhase = "active"
    processing: bool = False
    question_count: int = 0
    heat: int = 0
    confirmed_tags: list[str] = field(default_factory=list)
    excluded_tags: list[str] = field(default_factory=list)
    hints_used: int = 0
    revealed_hints: list[str] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    solved: bool = False
    gave_up: bool = False
    bot_solved: bool = False
    last_bot_kind: Literal["question", "guess", ""] = ""
    last_bot_text: str = ""
    failure_reason: str = ""

    def __post_init__(self) -> None:
        self.mode = normalize_mode(self.mode)
        self.max_questions = max(10, min(int(self.max_questions), 30))
        self.max_hints = max(0, min(int(self.max_hints), 5))
        if self.mode == "bot_host" and self.concept is None:
            self.concept = pick_concept(exclude_answers=self.exclude_answers)
        elif self.mode == "player_host":
            self.concept = None

    @staticmethod
    def pick_concept(
        *,
        exclude_answers: Iterable[str] = (),
        category: str = "",
    ) -> TwentyQuestionsConcept:
        return pick_concept(exclude_answers=exclude_answers, category=category)

    @property
    def finished(self) -> bool:
        return self.phase == "finished"

    @property
    def draw(self) -> bool:
        return False

    @property
    def winner(self) -> str:
        if not self.finished:
            return ""
        if self.mode == "bot_host":
            return "human" if self.solved else "bot"
        if self.bot_solved or self.gave_up:
            return "bot"
        return "human"

    @property
    def remaining_questions(self) -> int:
        return max(0, self.max_questions - self.question_count)

    @property
    def available_hints(self) -> int:
        if self.mode != "bot_host" or self.concept is None:
            return 0
        return min(self.max_hints, len(self.concept.hints))

    @property
    def category(self) -> str:
        return self.concept.category if self.concept is not None else ""

    @property
    def starter_clue(self) -> str:
        return self.concept.starter_clue if self.concept is not None else ""

    @property
    def awaiting_verdict(self) -> bool:
        if self.mode != "player_host" or self.finished:
            return False
        pending = self._pending_bot_entry()
        return pending is not None

    def set_mode(
        self,
        mode: TwentyQuestionsMode,
        *,
        exclude_answers: Iterable[str] = (),
    ) -> None:
        """Switch mode before the first question is asked."""
        target = normalize_mode(mode)
        if self.finished:
            raise ValueError("本局已经结束，请重新开局后再切换模式")
        if self.question_count > 0 or self.history:
            raise ValueError("对局已经开始，无法中途切换模式")
        if target == self.mode:
            return
        self.mode = target
        self.processing = False
        self.failure_reason = ""
        self.heat = 0
        self.confirmed_tags.clear()
        self.excluded_tags.clear()
        self.hints_used = 0
        self.revealed_hints.clear()
        self.last_bot_kind = ""
        self.last_bot_text = ""
        if target == "bot_host":
            self.concept = pick_concept(
                exclude_answers=exclude_answers or self.exclude_answers
            )
        else:
            self.concept = None

    def begin_processing(self) -> None:
        if self.finished:
            raise ValueError("本局 20 问已经结束")
        if self.processing:
            raise ValueError("Bot 正在思考上一条内容")
        if self.mode == "bot_host" and self.concept is None:
            raise ValueError("题目尚未准备完成")
        self.processing = True
        self.failure_reason = ""

    def cancel_processing(self, reason: str = "") -> None:
        self.processing = False
        self.failure_reason = str(reason or "").strip()[:160]

    def matches_answer(self, text: str) -> bool:
        """Deterministic zero-token exact answer / alias matcher for bot_host mode."""
        if self.mode != "bot_host" or self.concept is None or self.finished:
            return False
        candidates = extract_candidate_guesses(text)
        if not candidates:
            return False
        return bool(candidates & self.concept.normalized_terms())

    def submit_fast_guess(self, text: str) -> dict[str, Any] | None:
        """Zero-LLM-token fast path when the player hits the exact answer or an alias."""
        if not self.matches_answer(text) or self.concept is None:
            return None
        answer = self.concept.answer
        return self.record_question_turn(
            text,
            verdict="solved",
            heat=100,
            tag=answer[:8],
            reply=f"猜中啦！答案就是「{answer}」！",
            solved=True,
        )

    def record_question_turn(
        self,
        question: str,
        *,
        verdict: str,
        heat: int | None = None,
        tag: str = "",
        reply: str = "",
        solved: bool = False,
    ) -> dict[str, Any]:
        """Record one human question/guess turn and Bot judgment in bot_host mode."""
        if self.mode != "bot_host":
            raise ValueError("当前不是 Bot 想词、玩家猜模式")
        if self.finished:
            raise ValueError("本局 20 问已经结束")
        cleaned_question = clean_text(question, limit=200)
        norm_verdict = normalize_judge_verdict(verdict)
        is_solved = bool(solved or norm_verdict == "solved")
        if is_solved:
            norm_verdict = "solved"

        self.question_count += 1
        if is_solved:
            self.heat = 100
        elif heat is not None:
            self.heat = max(0, min(int(heat), 99))
        else:
            if norm_verdict == "close":
                self.heat = min(96, max(self.heat + 18, 55))
            elif norm_verdict == "yes":
                self.heat = min(92, max(self.heat + 12, 25))
            elif norm_verdict == "no":
                self.heat = max(self.heat, 5)

        cleaned_tag = clean_tag(tag, limit=12)
        if cleaned_tag:
            if norm_verdict in {"yes", "close", "solved"}:
                self._add_confirmed_tag(cleaned_tag)
            elif norm_verdict == "no":
                self._add_excluded_tag(cleaned_tag)

        cleaned_reply = " ".join(str(reply or "").strip().split())[:160]
        if not cleaned_reply:
            if is_solved and self.concept is not None:
                cleaned_reply = f"猜中啦！答案就是「{self.concept.answer}」！"
            else:
                cleaned_reply = DEFAULT_BOT_REPLIES[norm_verdict]

        entry: dict[str, Any] = {
            "turn": self.question_count,
            "actor": "human",
            "kind": "guess" if is_solved else "question",
            "text": cleaned_question,
            "verdict": norm_verdict,
            "verdict_label": VERDICT_LABELS[norm_verdict],
            "heat": self.heat,
            "tag": cleaned_tag,
            "reply": cleaned_reply,
            "at": time.time(),
        }
        self._append_history(entry)
        self.processing = False
        self.failure_reason = ""

        if is_solved:
            self.solved = True
            self.phase = "finished"
        elif self.question_count >= self.max_questions:
            self.phase = "finished"
        return dict(entry)

    def request_hint(self) -> str:
        """Reveal the next progressive curated hint in bot_host mode (0 LLM tokens)."""
        if self.mode != "bot_host":
            raise ValueError("只有 Bot 想词模式支持渐进提示")
        if self.finished or self.concept is None:
            raise ValueError("当前不能申请提示")
        if self.hints_used >= self.available_hints:
            raise ValueError("本题已经没有更多提示")
        hint = self.concept.hints[self.hints_used]
        self.hints_used += 1
        self.revealed_hints.append(hint)
        self._append_history(
            {
                "turn": self.question_count,
                "actor": "bot",
                "kind": "hint",
                "text": hint,
                "verdict": "",
                "verdict_label": "提示",
                "heat": self.heat,
                "tag": "",
                "reply": hint,
                "at": time.time(),
            }
        )
        return hint

    def record_bot_turn(
        self,
        kind: Literal["question", "guess"],
        text: str,
        *,
        heat: int | None = None,
    ) -> dict[str, Any]:
        """Record one Bot question or guess in player_host mode."""
        if self.mode != "player_host":
            raise ValueError("当前不是玩家想词、Bot 来猜模式")
        if self.finished:
            raise ValueError("本局 20 问已经结束")
        if self.question_count >= self.max_questions:
            raise ValueError("已达到最大提问次数")
        norm_kind: Literal["question", "guess"] = (
            "guess" if str(kind or "").strip().lower() == "guess" else "question"
        )
        cleaned = clean_text(text, limit=240)
        self.question_count += 1
        if heat is not None:
            self.heat = max(0, min(int(heat), 99))
        self.last_bot_kind = norm_kind
        self.last_bot_text = cleaned
        entry: dict[str, Any] = {
            "turn": self.question_count,
            "actor": "bot",
            "kind": norm_kind,
            "text": cleaned,
            "verdict": "",
            "verdict_label": "",
            "heat": self.heat,
            "tag": "",
            "reply": "",
            "at": time.time(),
        }
        self._append_history(entry)
        self.processing = False
        self.failure_reason = ""
        return dict(entry)

    def record_player_verdict(
        self,
        verdict: str,
        *,
        note: str = "",
        tag: str = "",
    ) -> dict[str, Any]:
        """Record one player verdict button tap or chat answer in player_host mode."""
        if self.mode != "player_host":
            raise ValueError("当前不是玩家想词、Bot 来猜模式")
        if self.finished:
            raise ValueError("本局 20 问已经结束")
        norm_verdict = normalize_player_verdict(verdict)
        cleaned_note = " ".join(str(note or "").strip().split())[:160]

        if norm_verdict == "correct" and self.question_count == 0:
            raise ValueError("Bot 还没有发出提问或猜测")

        if norm_verdict == "correct":
            self.heat = 100
        elif norm_verdict == "close":
            self.heat = min(95, max(self.heat + 18, 60))
        elif norm_verdict == "yes":
            self.heat = min(90, max(self.heat + 10, 20))
        elif norm_verdict == "no":
            self.heat = max(self.heat, 5)

        pending = self._pending_bot_entry()
        derived_tag = clean_tag(tag, limit=12)
        if not derived_tag and pending is not None:
            derived_tag = _compact_question_tag(str(pending.get("text") or ""), limit=8)

        if derived_tag:
            if norm_verdict in {"yes", "close", "correct"}:
                self._add_confirmed_tag(derived_tag)
            elif norm_verdict == "no":
                self._add_excluded_tag(derived_tag)

        label = VERDICT_LABELS[norm_verdict]
        reply_text = f"{label}（{cleaned_note}）" if cleaned_note else label

        if pending is not None:
            pending["verdict"] = norm_verdict
            pending["verdict_label"] = label
            pending["heat"] = self.heat
            if derived_tag:
                pending["tag"] = derived_tag
            pending["reply"] = reply_text
            result = dict(pending)
        else:
            entry: dict[str, Any] = {
                "turn": self.question_count,
                "actor": "human",
                "kind": "verdict",
                "text": cleaned_note or label,
                "verdict": norm_verdict,
                "verdict_label": label,
                "heat": self.heat,
                "tag": derived_tag,
                "reply": reply_text,
                "at": time.time(),
            }
            self._append_history(entry)
            result = dict(entry)

        self.processing = False
        self.failure_reason = ""
        if norm_verdict == "correct":
            self.solved = True
            self.bot_solved = True
            self.phase = "finished"
        elif self.question_count >= self.max_questions:
            self.phase = "finished"
        return result

    def give_up(self) -> None:
        if self.finished:
            raise ValueError("本局 20 问已经结束")
        self.gave_up = True
        self.phase = "finished"
        self.processing = False
        self.failure_reason = ""
        text = (
            f"已揭晓谜底：{self.concept.answer}"
            if self.mode == "bot_host" and self.concept is not None
            else "已提前结束本局 20 问。"
        )
        self._append_history(
            {
                "turn": self.question_count,
                "actor": "system",
                "kind": "system",
                "text": text,
                "verdict": "",
                "verdict_label": "结束",
                "heat": self.heat,
                "tag": "",
                "reply": "",
                "at": time.time(),
            }
        )

    def snapshot(self) -> dict[str, Any]:
        """Return a privacy-safe public snapshot (never leaks secret answer while active)."""
        reveal_answer = self.finished and self.concept is not None
        return {
            "kind": "twenty_questions",
            "mode": self.mode,
            "phase": self.phase,
            "finished": self.finished,
            "solved": self.solved,
            "gave_up": self.gave_up,
            "bot_solved": self.bot_solved,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "processing": self.processing,
            "failure_reason": self.failure_reason,
            "category": self.category,
            "starter_clue": self.starter_clue,
            "question_count": self.question_count,
            "max_questions": self.max_questions,
            "remaining_questions": self.remaining_questions,
            "heat": self.heat,
            "confirmed_tags": list(self.confirmed_tags),
            "excluded_tags": list(self.excluded_tags),
            "hints_used": self.hints_used,
            "max_hints": self.available_hints,
            "revealed_hints": list(self.revealed_hints),
            "history": [dict(item) for item in self.history[-60:]],
            "last_bot_kind": self.last_bot_kind,
            "last_bot_text": self.last_bot_text,
            "awaiting_verdict": self.awaiting_verdict,
            "answer": self.concept.answer if reveal_answer and self.concept else "",
        }

    public_snapshot = snapshot

    def _pending_bot_entry(self) -> dict[str, Any] | None:
        for entry in reversed(self.history):
            if entry.get("actor") == "bot" and entry.get("kind") in {"question", "guess"}:
                if not entry.get("verdict"):
                    return entry
                return None
        return None

    def _add_confirmed_tag(self, tag: str) -> None:
        if tag in self.excluded_tags:
            self.excluded_tags.remove(tag)
        if tag not in self.confirmed_tags:
            self.confirmed_tags.append(tag)
            del self.confirmed_tags[:-20]

    def _add_excluded_tag(self, tag: str) -> None:
        if tag in self.confirmed_tags:
            return
        if tag not in self.excluded_tags:
            self.excluded_tags.append(tag)
            del self.excluded_tags[:-20]

    def _append_history(self, entry: dict[str, Any]) -> None:
        self.history.append(entry)
        del self.history[:-80]


# ---------------------------------------------------------------------------
# Curated 72-entry Chinese Concept Bank (6 categories x 12 concepts, 0 LLM tokens)
# ---------------------------------------------------------------------------
CONCEPT_BANK: tuple[TwentyQuestionsConcept, ...] = (
    # --- 日常物品 (12) ---
    TwentyQuestionsConcept(
        answer="雨伞",
        aliases=("伞", "折叠伞", "晴雨伞", "长柄伞", "umbrella"),
        category="日常物品",
        hints=(
            "它平时常常静静待在玄关或包里，并不是每天都会打开。",
            "天气一变化，它就会立刻被举过头顶派上用场。",
            "撑开后像一朵移动的小屋顶，帮你挡住天空落下的水滴或烈日。",
        ),
        starter_clue="它平时安静收拢在角落，但一遇到特定天气就会立刻张开陪伴你。",
    ),
    TwentyQuestionsConcept(
        answer="耳机",
        aliases=("蓝牙耳机", "头戴式耳机", "耳麦", "无线耳机", "headphones", "earphones"),
        category="日常物品",
        hints=(
            "它是通勤和独处时很常见的一件随身电子小物。",
            "戴上它以后，外面的喧闹会被隔开，只留下属于你的声音世界。",
            "左右成对贴近耳朵，听歌、通话和看剧都离不开它。",
        ),
        starter_clue="戴上它的那一刻，整座城市的喧嚣仿佛都被按下了静音键。",
    ),
    TwentyQuestionsConcept(
        answer="闹钟",
        aliases=("小闹钟", "床头闹钟", "电子闹钟", "alarm clock"),
        category="日常物品",
        hints=(
            "它常常守在床头，绝大多数时候非常安静。",
            "人们对它又爱又恨，尤其是工作日的清晨。",
            "一旦指针或数字走到约定时刻，它就会响起来催你起床。",
        ),
        starter_clue="它总是在清晨最准时地开口，也是很多人最想伸手按停的家伙。",
    ),
    TwentyQuestionsConcept(
        answer="保温杯",
        aliases=("热水杯", "保温瓶", "随行杯", "thermos"),
        category="日常物品",
        hints=(
            "它是一个很注重“留住温度”的贴身容器。",
            "冬天装热饮、夏天装冰水都很拿手，常被放进背包侧袋。",
            "拧开盖子就能喝一口温热的水，养生党几乎人手一个。",
        ),
        starter_clue="不管外面刮风还是下雪，它都默默帮你留住一份刚刚好的温度。",
    ),
    TwentyQuestionsConcept(
        answer="充电宝",
        aliases=("移动电源", "充电盒", "power bank"),
        category="日常物品",
        hints=(
            "它是出门远行时最让人安心的随身配件之一。",
            "自己需要先在家“吃饱”，出门后才能去救急。",
            "当手机电量只剩百分之十时，一根线连上它就能满血复活。",
        ),
        starter_clue="它像一块揣在口袋里的微型能量站，专治出门在外的电量焦虑。",
    ),
    TwentyQuestionsConcept(
        answer="眼镜",
        aliases=("近视眼镜", "框架眼镜", "墨镜", "平光镜", "glasses"),
        category="日常物品",
        hints=(
            "它是许多人每天睁开眼第一件会伸手去摸的东西。",
            "轻巧地架在鼻梁和耳畔，左右对称。",
            "透过两片清澈的镜片，模糊的世界会瞬间变得清晰锐利。",
        ),
        starter_clue="它轻巧地停在脸庞上，帮你把模糊的世界重新拉回清晰。",
    ),
    TwentyQuestionsConcept(
        answer="键盘",
        aliases=("机械键盘", "电脑键盘", "无线键盘", "keyboard"),
        category="日常物品",
        hints=(
            "它长年铺在书桌正前方，每天承受无数次指尖轻敲。",
            "上面整齐排布着几十甚至上百个小方块，有的还会发光。",
            "打字聊天、写代码和玩游戏都离不开它的清脆敲击声。",
        ),
        starter_clue="指尖在它身上跳跃时，一行行文字和想法就会悄悄流淌出来。",
    ),
    TwentyQuestionsConcept(
        answer="抱枕",
        aliases=("靠枕", "靠垫", "沙发抱枕", "cushion"),
        category="日常物品",
        hints=(
            "它软绵绵的，最常待在客厅沙发或卧室床上。",
            "追剧、发呆或午睡时，搂在怀里会特别有安全感。",
            "方方正正或圆滚滚，外面套着布罩，里面塞满蓬松棉花。",
        ),
        starter_clue="它总是软绵绵地待在沙发角落，随时准备接住你的疲惫。",
    ),
    TwentyQuestionsConcept(
        answer="冰箱",
        aliases=("电冰箱", "冰柜", "冷柜", "fridge", "refrigerator"),
        category="日常物品",
        hints=(
            "它是家里少数一年三百六十五天几乎从不断电的大件。",
            "拉开门时会亮起一盏小灯，迎面吹来一阵凉气。",
            "上面保鲜蔬菜水果，下面冷冻雪糕和肉类，堪称厨房宝库。",
        ),
        starter_clue="半夜忍不住打开它的时候，里面亮起的那束光总带着一点小确幸。",
    ),
    TwentyQuestionsConcept(
        answer="吉他",
        aliases=("木吉他", "电吉他", "民谣吉他", "guitar"),
        category="日常物品",
        hints=(
            "它常出现在校园草坪、海边篝火或舞台聚光灯下。",
            "通常抱在怀里演奏，不需要插电也能发出温柔清亮的声音。",
            "修长的琴颈配着六根琴弦，拨动就能弹唱一首安静的歌。",
        ),
        starter_clue="只要手指轻轻拨动，它就能把傍晚的心事变成温柔的旋律。",
    ),
    TwentyQuestionsConcept(
        answer="望远镜",
        aliases=("双筒望远镜", "天文望远镜", "telescope", "binoculars"),
        category="日常物品",
        hints=(
            "它是一种借助光学原理、延伸人类感官的器具。",
            "观鸟、看演唱会或仰望夜空时都特别好用。",
            "凑近镜筒往远处看，原本遥不可及的风景和星辰仿佛近在眼前。",
        ),
        starter_clue="它能悄悄缩短距离，让远方的风景和星光一瞬间来到你眼前。",
    ),
    TwentyQuestionsConcept(
        answer="台灯",
        aliases=("护眼灯", "书桌灯", "床头灯", "desk lamp"),
        category="日常物品",
        hints=(
            "白天它静静立在桌角，到了傍晚才会展现真正的温柔。",
            "它不像顶灯那样照亮整间屋子，只专注守护桌面这一小片区域。",
            "深夜读书、画画或赶工时，按一下开关就能洒下一圈暖黄光晕。",
        ),
        starter_clue="深夜伏案时，它在桌面上圈出一小片只属于你的温暖光晕。",
    ),
    # --- 美食饮品 (12) ---
    TwentyQuestionsConcept(
        answer="火锅",
        aliases=("麻辣火锅", "鸳鸯锅", "涮锅", "小火锅", "hotpot"),
        category="美食饮品",
        hints=(
            "这是一道越热气腾腾越好吃、特别适合边吃边聊的料理。",
            "食材通常是生着端上桌，由大家亲手放进滚烫汤底里涮熟。",
            "清汤、番茄或牛油红锅咕嘟冒泡，配上一碗调好的蘸料最过瘾。",
        ),
        starter_clue="只要热气升腾起来，再冷的夜晚也会立刻变得热闹又治愈。",
    ),
    TwentyQuestionsConcept(
        answer="珍珠奶茶",
        aliases=("奶茶", "波霸奶茶", "黑糖奶茶", "bubble tea", "milk tea"),
        category="美食饮品",
        hints=(
            "它是逛街、下午茶和加班续命时人气极高的一杯甜饮。",
            "点单时大家常常要纠结糖度、冰量和要不要额外加料。",
            "插上一根粗吸管，既能喝到顺滑茶奶香，又能嚼到 Q 弹的黑糖小圆球。",
        ),
        starter_clue="捧在手里摇一摇，用粗吸管吸上一口，就能收获双倍快乐。",
    ),
    TwentyQuestionsConcept(
        answer="饺子",
        aliases=("水饺", "煎饺", "蒸饺", "饺子皮", "dumpling", "dumplings"),
        category="美食饮品",
        hints=(
            "它是传统佳节餐桌上最有仪式感的主食之一。",
            "外皮柔软包裹着鲜香馅料，水煮、清蒸或油煎都很好吃。",
            "形状弯弯的像小元宝，蘸一点醋和辣椒油就让人停不下来。",
        ),
        starter_clue="白白胖胖、形似小元宝，常常在团圆的夜晚热腾腾地端上餐桌。",
    ),
    TwentyQuestionsConcept(
        answer="冰淇淋",
        aliases=("冰激凌", "雪糕", "甜筒", "冰棍", "ice cream"),
        category="美食饮品",
        hints=(
            "它和夏天简直是天生一对，离开低温就会慢慢融化。",
            "口味五花八门，香草、草莓、抹茶和巧克力都是人气选手。",
            "装在脆皮甜筒或小纸杯里，冰凉绵密、入口即化。",
        ),
        starter_clue="它必须在融化之前赶快品尝，第一口冰甜就能把暑气全部赶走。",
    ),
    TwentyQuestionsConcept(
        answer="咖啡",
        aliases=("拿铁", "美式咖啡", "手冲咖啡", "卡布奇诺", "coffee"),
        category="美食饮品",
        hints=(
            "它源自烘焙过的深色豆子，香气浓郁独特。",
            "带有一丝微苦回甘，是很多人清晨开机和午后提神的伙伴。",
            "加奶可以拉出好看的奶泡图案，不加奶则是清爽纯粹的黑饮。",
        ),
        starter_clue="带着烘焙后的焦香与微苦回甘，常常陪人开启清醒的一天。",
    ),
    TwentyQuestionsConcept(
        answer="披萨",
        aliases=("比萨", "比萨饼", "披萨饼", "pizza"),
        category="美食饮品",
        hints=(
            "它源自地中海沿岸，如今是聚会外卖清单里的常客。",
            "通常是扁圆的一大张，出炉后切成几块三角形分着吃。",
            "烤得金黄微脆的饼底上铺满番茄酱、配料和能拉出长丝的芝士。",
        ),
        starter_clue="热腾腾切开的那一瞬间，能拉出诱人长丝是它最迷人的时刻。",
    ),
    TwentyQuestionsConcept(
        answer="西瓜",
        aliases=("冰西瓜", "甜西瓜", "watermelon"),
        category="美食饮品",
        hints=(
            "它是盛夏最具代表性的清甜水果，水分足到几乎可以“喝”。",
            "挑它的时候，人们总喜欢轻轻拍一拍听声音。",
            "绿皮花纹、红瓤黑籽，冰镇后对半切开拿勺子挖着吃最爽快。",
        ),
        starter_clue="盛夏傍晚吹着空调，用勺子挖下最中间那一口，堪称人间理想。",
    ),
    TwentyQuestionsConcept(
        answer="生日蛋糕",
        aliases=("蛋糕", "奶油蛋糕", "水果蛋糕", "小蛋糕", "birthday cake", "cake"),
        category="美食饮品",
        hints=(
            "它往往伴随着欢笑、掌声和一首大家都会唱的祝福歌登场。",
            "松软绵密的基底外面抹着洁白香甜的奶油，还点缀着水果或巧克力。",
            "在关灯许愿、一口气吹灭上面跳跃的小火苗之后，大家就会一起分切品尝。",
        ),
        starter_clue="它总是在值得纪念的日子压轴登场，还常常伴着许愿的烛光。",
    ),
    TwentyQuestionsConcept(
        answer="烧烤",
        aliases=("烤串", "撸串", "夜宵烧烤", "炭火烧烤", "bbq", "barbecue"),
        category="美食饮品",
        hints=(
            "它的灵魂在于炭火香气和夜晚的烟火气。",
            "各种肉类、蔬菜串在竹签或铁签上翻烤得滋滋作响。",
            "刷油后撒上一把孜然和辣椒面，配着冰饮料在夏夜里吃最惬意。",
        ),
        starter_clue="炭火滋滋作响、香料香气四溢，是夜晚街头最难抵挡的诱惑。",
    ),
    TwentyQuestionsConcept(
        answer="拉面",
        aliases=("日式拉面", "兰州拉面", "汤面", "面条", "ramen"),
        category="美食饮品",
        hints=(
            "它是一碗热气腾腾、能快速抚慰肠胃的暖心主食。",
            "精髓在于熬得醇厚鲜美的高汤和筋道爽滑的面条。",
            "碗里常盖着溏心蛋、笋干、葱花或鲜嫩肉片，嗦一口超满足。",
        ),
        starter_clue="微凉的夜里捧起一大碗热汤，嗦下一口筋道顺滑就瞬间回血。",
    ),
    TwentyQuestionsConcept(
        answer="巧克力",
        aliases=("黑巧克力", "牛奶巧克力", "生巧", "chocolate"),
        category="美食饮品",
        hints=(
            "它是用热带可可豆精制而成的经典甜点，常温下呈丝滑固体。",
            "节日的礼盒里常常能见到它，据说吃一点会让人心情变好。",
            "丝滑微苦又带着奶香，含在嘴里会随体温慢慢化开。",
        ),
        starter_clue="丝滑浓郁、微苦回甜，常常藏在表达心意的小礼盒里。",
    ),
    TwentyQuestionsConcept(
        answer="寿司",
        aliases=("手握寿司", "海苔卷", "刺身寿司", "sushi"),
        category="美食饮品",
        hints=(
            "这是一种造型精致小巧、通常一口一个的东方料理。",
            "底下的米饭带着淡淡的酸甜醋香，吃时常配酱油和芥末。",
            "米团上覆盖鲜嫩鱼生，或用海苔卷入黄瓜、玉子和蟹柳。",
        ),
        starter_clue="小巧精致、色彩明快，是一口就能尝到米香与海洋风味的料理。",
    ),
    # --- 自然动物 (12) ---
    TwentyQuestionsConcept(
        answer="大熊猫",
        aliases=("熊猫", "国宝", "滚滚", "panda", "giant panda"),
        category="自然动物",
        hints=(
            "它虽然属于食肉目，日常最爱的口粮却是一种清脆的绿色植物。",
            "圆滚滚的身材走起路来憨态可掬，还特别擅长卖萌和爬树。",
            "自带标志性的黑眼圈与黑白配色，被大家亲切地称为中国国宝。",
        ),
        starter_clue="它一身极简的黑白配色，只凭吃东西和打滚就能俘获全世界的芳心。",
    ),
    TwentyQuestionsConcept(
        answer="猫咪",
        aliases=("猫", "小猫", "橘猫", "宠物猫", "猫猫", "cat"),
        category="自然动物",
        hints=(
            "它是人类家里最常见、也最有个性的毛茸茸小室友之一。",
            "走路几乎没有声音，特别喜欢钻纸箱、晒太阳和追着逗猫棒跑。",
            "开心时会发出轻柔的呼噜声，饿了就会喵喵叫着蹭你的裤脚。",
        ),
        starter_clue="它步履轻盈、高冷又粘人，总能在阳光最好的窗台蜷成一团。",
    ),
    TwentyQuestionsConcept(
        answer="企鹅",
        aliases=("帝企鹅", "小企鹅", "penguin"),
        category="自然动物",
        hints=(
            "它明明是一种鸟类，却完全不会飞，反而成了游泳健将。",
            "主要生活在南半球的冰天雪地里，喜欢成群结队互相依偎取暖。",
            "黑背白肚宛如穿着燕尾服，在陆地上摇摇摆摆走路的模样超可爱。",
        ),
        starter_clue="它像穿着一身整齐燕尾服的小绅士，在陆地笨拙、入水却灵动无比。",
    ),
    TwentyQuestionsConcept(
        answer="萤火虫",
        aliases=("流萤", "火金姑", "firefly"),
        category="自然动物",
        hints=(
            "它是一种体型极小、只在生态环境很好的夏夜现身的昆虫。",
            "白天几乎没人注意到它，天一黑却会变成草丛里最浪漫的风景。",
            "尾部能发出温柔闪烁的黄绿色微光，像把星星撒进了夏夜树林。",
        ),
        starter_clue="夏夜微风拂过草丛时，它提着自带的小灯笼悄悄飞舞。",
    ),
    TwentyQuestionsConcept(
        answer="海豚",
        aliases=("瓶鼻海豚", "小海豚", "dolphin"),
        category="自然动物",
        hints=(
            "它生活在大海里，但并不是鱼，每隔一会儿必须浮出水面呼吸。",
            "它拥有极高的智商，会用声音回声定位，还常成群追随船只嬉戏。",
            "流线型灰蓝色身躯配着仿佛天生在微笑的吻部，跃出海面时优雅极了。",
        ),
        starter_clue="它在蔚蓝海面划出优雅的弧线，仿佛天生就挂着一抹温柔微笑。",
    ),
    TwentyQuestionsConcept(
        answer="向日葵",
        aliases=("太阳花", "葵花", "sunflower"),
        category="自然动物",
        hints=(
            "它是一种植株高大、充满阳光气息的夏季开花植物。",
            "花朵盛开时像一面明亮的金色小圆盘，看着就让人心情灿烂。",
            "年轻的花盘会追着太阳转动，成熟后花盘里结满大家都爱嗑的瓜子。",
        ),
        starter_clue="它总是朝向最明亮的方向盛开，像把盛夏的阳光存进了花瓣里。",
    ),
    TwentyQuestionsConcept(
        answer="极光",
        aliases=("北极光", "南极光", "欧若拉", "aurora"),
        category="自然动物",
        hints=(
            "它不是生物也不是物品，而是一种可遇不可求的自然奇观。",
            "通常只有在高纬度寒冷地区的晴朗深夜，才有机会亲眼目睹。",
            "太阳带电粒子与地球磁场碰撞，在夜空织出舞动的绿紫色光幕。",
        ),
        starter_clue="它是极地夜空中无声舞动的梦幻丝带，也是许多人的旅行心愿。",
    ),
    TwentyQuestionsConcept(
        answer="彩虹",
        aliases=("虹", "七色彩虹", "rainbow"),
        category="自然动物",
        hints=(
            "它出现在天空之中，既摸不到也留不住，总给人带来好心情。",
            "需要阳光和水滴同时配合，最容易在夏季阵雨刚停的时候邂逅。",
            "红橙黄绿青蓝紫七种颜色弯成一道大拱桥，横跨在放晴的天际。",
        ),
        starter_clue="雨过天晴时它悄悄挂在天边，用七种颜色给天空画上一抹微笑。",
    ),
    TwentyQuestionsConcept(
        answer="樱花",
        aliases=("樱", "樱花树", "cherry blossom", "sakura"),
        category="自然动物",
        hints=(
            "它是春天最温柔也最短暂的花景之一，盛放期往往只有一两周。",
            "成片绽放时像枝头落满了粉白色的云朵，大家常在树下野餐赏春。",
            "微风一吹，粉嫩花瓣纷纷扬扬飘落，美得像一场浪漫的花瓣雨。",
        ),
        starter_clue="春风一吹，满树粉白便簌簌飘落，把整条小路铺成温柔的梦境。",
    ),
    TwentyQuestionsConcept(
        answer="水母",
        aliases=("海月水母", "海蜇", "jellyfish"),
        category="自然动物",
        hints=(
            "它生活在海洋中，身体超过九成都是水分，没有骨头也没有大脑。",
            "在蓝色灯光映衬下，它半透明的身影轻盈舒展，格外治愈梦幻。",
            "伞状的身体一收一放向前漂浮，下方垂着细长优雅、有些带刺的触手。",
        ),
        starter_clue="像一盏半透明的海洋浮灯，在深蓝水波里慢悠悠地舒展舞动。",
    ),
    TwentyQuestionsConcept(
        answer="猫头鹰",
        aliases=("鸮", "夜猫子", "owl"),
        category="自然动物",
        hints=(
            "它是一种作息昼伏夜出、飞行几乎无声的森林鸟类。",
            "它的脖子非常灵活，几乎可以转过一大圈观察周围动静。",
            "圆圆的脸盘配上一双大眼睛，在魔法故事里还常客串送信使者。",
        ),
        starter_clue="白昼隐于林间打盹，夜幕降临才睁开圆溜溜的大眼睛悄然巡航。",
    ),
    TwentyQuestionsConcept(
        answer="仙人掌",
        aliases=("仙人球", "cactus"),
        category="自然动物",
        hints=(
            "它是极其耐旱的绿色植物，就算忘记浇水很久也能顽强活下来。",
            "原产于炎热干燥的沙漠地区，如今也常被种在小花盆里摆在窗台。",
            "浑身长满防身的小尖刺，肥厚的茎部帮它锁住宝贵的水分。",
        ),
        starter_clue="外表满身倔强小刺，内心却悄悄存着一整片沙漠里的温柔水分。",
    ),
    # --- 场所建筑 (12) ---
    TwentyQuestionsConcept(
        answer="图书馆",
        aliases=("市图书馆", "书馆", "library"),
        category="场所建筑",
        hints=(
            "这是一个走进大门大家就会自觉放轻脚步、压低声音的公共空间。",
            "里面一排排高大架子按分类编号整齐排列，常配有宽敞的自习桌。",
            "你可以免费坐着阅读一整天，也能凭卡片把喜欢的故事借回家。",
        ),
        starter_clue="在这里，翻页的沙沙声就是最安心的白噪音。",
    ),
    TwentyQuestionsConcept(
        answer="摩天轮",
        aliases=("观览车", "大转盘", "ferris wheel"),
        category="场所建筑",
        hints=(
            "它是城市天际线或公园里极有辨识度的巨大地标设施。",
            "夜晚亮起彩灯时格外浪漫，转动速度其实非常温柔缓慢。",
            "坐进一个个悬挂在巨轮边缘的小座舱，升到最高点能俯瞰整座城市夜景。",
        ),
        starter_clue="随着它缓缓升向夜空最高点，整座城市的灯火都会在脚下铺开。",
    ),
    TwentyQuestionsConcept(
        answer="咖啡馆",
        aliases=("咖啡店", "咖啡厅", "cafe", "coffee shop"),
        category="场所建筑",
        hints=(
            "推门进去，迎面扑来的是一股温暖醇厚的烘焙香气和轻柔音乐。",
            "很多人喜欢带着笔记本电脑或一本书，靠窗坐上一整个下午。",
            "吧台后面立着滋滋作响的意式机器，菜单上写满拿铁、美式和甜点。",
        ),
        starter_clue="推开门是轻柔的音乐和烘焙香气，最适合挑一个靠窗位置慢慢发呆。",
    ),
    TwentyQuestionsConcept(
        answer="便利店",
        aliases=("24小时便利店", "小超市", "convenience store"),
        category="场所建筑",
        hints=(
            "它面积不大却五脏俱全，常开在社区转角或地铁口旁。",
            "无论深夜几点，它的玻璃门内几乎永远亮着干净温暖的灯光。",
            "收银台边飘着关东煮、烤肠和热包子的香味，进门还常响起清脆迎宾铃。",
        ),
        starter_clue="哪怕凌晨两点走在街头，它那扇透着暖光的玻璃门依然为你亮着。",
    ),
    TwentyQuestionsConcept(
        answer="电影院",
        aliases=("影院", "影城", "cinema", "movie theater"),
        category="场所建筑",
        hints=(
            "这里是一个让素不相识的人在黑暗里一起欢笑或落泪的造梦空间。",
            "进场前大家常会顺手买上一桶甜甜的爆米花和两杯饮料。",
            "灯光暗下，巨幅银幕亮起、环绕音响响起，两小时的奇妙旅程便开始了。",
        ),
        starter_clue="灯光暗下的那一秒，银幕亮起，我们就暂时离开现实去做一场两小时的梦。",
    ),
    TwentyQuestionsConcept(
        answer="灯塔",
        aliases=("海边灯塔", "航标塔", "lighthouse"),
        category="场所建筑",
        hints=(
            "它是一座孤独却无比坚定的高耸建筑，常屹立在礁石或海岸尽头。",
            "白天是海边极具故事感的风景，夜晚才会真正履行自己的使命。",
            "塔顶那束旋转不息的强光穿透黑夜与浓雾，为远航归来的船只指引方向。",
        ),
        starter_clue="独自守在海浪拍岸的尽头，每当夜色降临就旋转起一束指引归途的光。",
    ),
    TwentyQuestionsConcept(
        answer="水族馆",
        aliases=("海洋馆", "海底世界", "aquarium"),
        category="场所建筑",
        hints=(
            "走进这里就像瞬间步入一片幽静清凉的蓝色梦境。",
            "四周是厚实透明的巨型玻璃幕墙，水波折射出斑斓光影。",
            "穿过弧形海底隧道时，成群鱼儿、鳐鱼甚至鲨鱼会从头顶悠然游过。",
        ),
        starter_clue="不用换上潜水装备，也能在幽蓝光影里被成群游鱼温柔环绕。",
    ),
    TwentyQuestionsConcept(
        answer="游乐园",
        aliases=("游乐场", "主题乐园", "amusement park"),
        category="场所建筑",
        hints=(
            "这是一个空气里仿佛都飘着棉花糖甜味与欢呼声的快乐王国。",
            "无论大人还是小孩，走进大门都能暂时找回最纯粹的童心。",
            "里面既有温柔浪漫的旋转木马，也有让人尖叫连连的过山车和烟花秀。",
        ),
        starter_clue="耳边满是笑声、欢呼和童话音乐，是个让大人也能变回小孩的地方。",
    ),
    TwentyQuestionsConcept(
        answer="书店",
        aliases=("独立书店", "新华书店", "bookstore"),
        category="场所建筑",
        hints=(
            "这里充满淡淡的纸张与油墨清香，适合漫无目的地逛上一会儿。",
            "展台上摆着最新推荐的作品、精致文创和手写推荐卡。",
            "和只能借阅的地方不同，遇到心动的那一本可以直接买单带回家珍藏。",
        ),
        starter_clue="空气里混着新纸与油墨的清香，每一张展台都可能藏着一次意外邂逅。",
    ),
    TwentyQuestionsConcept(
        answer="夜市",
        aliases=("小吃街", "美食街", "night market"),
        category="场所建筑",
        hints=(
            "太阳落山后这里才真正苏醒，灯串一亮便人声鼎沸。",
            "道路两旁排满热气腾腾的小摊，空气里混杂着各种诱人香味。",
            "边走边吃臭豆腐、烤冷面、糖水，还能顺手逛逛饰品摊和套圈游戏。",
        ),
        starter_clue="暮色四合时灯火次第亮起，烟火气和此起彼伏的叫卖声让人挪不开步。",
    ),
    TwentyQuestionsConcept(
        answer="天文台",
        aliases=("观星台", "天文馆", "observatory"),
        category="场所建筑",
        hints=(
            "它常建在远离城市光污染的高山之巅或开阔山坡上。",
            "建筑外形极具科幻感，最醒目的是那座洁白硕大的半球形屋顶。",
            "夜晚圆顶缓缓打开，巨型望远镜便会瞄准深空凝望遥远星系与行星。",
        ),
        starter_clue="戴着一顶巨大的白色圆顶，静静伫立在山巅，只为更清晰地倾听宇宙。",
    ),
    TwentyQuestionsConcept(
        answer="温泉",
        aliases=("温泉旅馆", "汤泉", "泡温泉", "hot spring"),
        category="场所建筑",
        hints=(
            "它是秋冬微寒时节最令人向往的放松胜地，常伴着袅袅白雾。",
            "地底天然涌出的温润泉水富含矿物质，能悄悄融化一身倦意。",
            "在露天池子里泡得暖融融的，抬头看星空或飘雪，惬意到不想起身。",
        ),
        starter_clue="白雾袅袅升起，把身心浸入那片温润之中，所有疲惫都随之融化。",
    ),
    # --- 职业爱好 (12) ---
    TwentyQuestionsConcept(
        answer="摄影师",
        aliases=("摄影", "照相师", "拍照", "photographer"),
        category="职业爱好",
        hints=(
            "他们对光线、构图和转瞬即逝的表情有着格外敏锐的直觉。",
            "出门时常背着沉甸甸的器材包，为了等一道晚霞可以守上好几个小时。",
            "按下快门“咔嚓”一声，就能把流动的时间定格成一张永恒画面。",
        ),
        starter_clue="他们擅长用镜头捕捉光影，把转瞬即逝的温柔定格成永恒。",
    ),
    TwentyQuestionsConcept(
        answer="宇航员",
        aliases=("航天员", "太空人", "astronaut"),
        category="职业爱好",
        hints=(
            "这是人类最酷也最考验体能与心理素质的职业之一。",
            "工作地点远在大气层之外，在那里连喝水都要用特制袋子。",
            "身穿洁白厚重的舱外服，在失重环境中飘浮、出舱漫步并俯瞰蔚蓝地球。",
        ),
        starter_clue="他们的工位远在云霄之外，一转身就能透过舷窗凝望整颗蔚蓝星球。",
    ),
    TwentyQuestionsConcept(
        answer="侦探",
        aliases=("私家侦探", "名侦探", "detective"),
        category="职业爱好",
        hints=(
            "他们是悬疑小说和推理动漫里最受欢迎的主角身份。",
            "最拿手的本事是从微不足道的细节与矛盾口供中抽丝剥茧。",
            "手拿放大镜或笔记本，把零散线索串联起来，最终指认真相只有一个。",
        ),
        starter_clue="再微小的蛛丝马迹也逃不过他们的眼睛，抽丝剥茧只为还原真相。",
    ),
    TwentyQuestionsConcept(
        answer="厨师",
        aliases=("大厨", "主厨", "厨子", "chef"),
        category="职业爱好",
        hints=(
            "他们每天与锅碗瓢盆、火候温度以及五味调料打交道。",
            "一双巧手能把平凡的新鲜食材变成色香味俱全的艺术品。",
            "头戴标志性白色高帽，在后厨挥舞炒勺与刀具，用美味治愈食客。",
        ),
        starter_clue="掌控火候与五味调和，把人间烟火端上一张张温暖的餐桌。",
    ),
    TwentyQuestionsConcept(
        answer="程序员",
        aliases=("码农", "软件工程师", "开发者", "programmer", "coder"),
        category="职业爱好",
        hints=(
            "他们经常坐在多块屏幕前，用一种只有机器和同行看得懂的语言写作。",
            "咖啡、机械键盘和“排查奇奇怪怪的小虫子”常出现在他们的日常里。",
            "你现在使用的网页、聊天软件和游戏，全都是由他们一行行敲代码造出来的。",
        ),
        starter_clue="敲下成百上千行神秘符号，把天马行空的想法变成可以运行的数字世界。",
    ),
    TwentyQuestionsConcept(
        answer="魔术师",
        aliases=("变魔术", "近景魔术师", "magician"),
        category="职业爱好",
        hints=(
            "他们最擅长在众目睽睽之下制造令人惊呼“怎么可能”的奇迹。",
            "看似违背物理常识，背后其实是精湛手法、道具和注意力的巧妙引导。",
            "扑克牌、丝巾、硬币甚至从礼帽里变出的白鸽，都是他们的拿手好戏。",
        ),
        starter_clue="明明就在你眼皮底下，却总能在指尖翻转间变出不可思议的惊喜。",
    ),
    TwentyQuestionsConcept(
        answer="露营",
        aliases=("野营", "户外露营", "搭帐篷", "camping"),
        category="职业爱好",
        hints=(
            "这是一项近年大受欢迎、让人暂时逃离都市钢筋水泥的户外休闲活动。",
            "通常会选在草坪、溪边或森林空地，伴着微风、虫鸣和日落度过周末。",
            "支起帐篷天幕、摆开折叠椅、挂上暖黄营地灯，自己煮茶做饭看星星。",
        ),
        starter_clue="把家临时搬进山野草坪，在晚风、灯串和星光下慢悠悠过一个周末。",
    ),
    TwentyQuestionsConcept(
        answer="拼图",
        aliases=("拼图游戏", "拼图玩具", "jigsaw", "puzzle"),
        category="职业爱好",
        hints=(
            "这是一项极考验耐心和眼力、让人一坐下就忘记时间的室内爱好。",
            "开始时桌面上铺满成百上千块杂乱无章、边缘凹凸不平的小纸片。",
            "通常大家会先找齐四条直边搭出边框，再一块块严丝合缝地还原完整图画。",
        ),
        starter_clue="从满桌零散碎片出发，直到最后一块“咔哒”归位，成就感瞬间拉满。",
    ),
    TwentyQuestionsConcept(
        answer="观星",
        aliases=("看星星", "星空观测", "赏星", "stargazing"),
        category="职业爱好",
        hints=(
            "这项安静浪漫的爱好最挑天气，晴朗无云且远离城市灯光时体验最好。",
            "常常需要裹好外套熬到深夜，静静仰起头望向深邃天幕。",
            "对照星图辨认猎户座、北斗七星和银河，运气好还能许愿遇见流星。",
        ),
        starter_clue="挑一个晴朗无云的夜晚仰望深空，去辨认那些跨越光年而来的微光。",
    ),
    TwentyQuestionsConcept(
        answer="烘焙",
        aliases=("烤面包", "做点心", "做甜点", "baking"),
        category="职业爱好",
        hints=(
            "这是一项需要精确称量克数、充满黄油香气的治愈系厨房爱好。",
            "面粉、鸡蛋、砂糖和牛奶在搅拌揉捏后，静静等待温度施展魔法。",
            "透过烤箱玻璃看着饼干、吐司或戚风慢慢膨起上色，满屋都是幸福甜香。",
        ),
        starter_clue="守在暖烘烘的烤箱前，看面团慢慢膨起金黄，满屋立刻飘满甜香。",
    ),
    TwentyQuestionsConcept(
        answer="潜水",
        aliases=("浮潜", "深潜", "水肺潜水", "diving"),
        category="职业爱好",
        hints=(
            "这是一项能让你像鱼儿一样失重漂浮、探索蓝色秘境的水下运动。",
            "下水前需要戴好面镜、脚蹼，深度探索时还要背上压缩气瓶。",
            "潜入海底世界，听着自己的气泡声，与五彩珊瑚和海龟擦肩而过。",
        ),
        starter_clue="潜入寂静的蔚蓝深处，耳边只剩呼吸的气泡声与摇曳的珊瑚鱼群。",
    ),
    TwentyQuestionsConcept(
        answer="调酒师",
        aliases=("调酒", "鸡尾酒师", "bartender"),
        category="职业爱好",
        hints=(
            "他们通常站在柔和灯光映照的吧台后方，面对一整墙晶莹剔透的酒瓶。",
            "不仅懂得风味平衡，还常常是深夜倾听客人们心事的好听众。",
            "手握雪克壶利落摇晃，加冰滤入高脚杯，用薄荷或橙皮点缀出一杯微醺特调。",
        ),
        starter_clue="在吧台摇晃冰块与果香，把微醺心事调成一杯恰到好处的夜色特调。",
    ),
    # --- 经典文化 (12) ---
    TwentyQuestionsConcept(
        answer="西游记",
        aliases=("西游", "journey to the west"),
        category="经典文化",
        hints=(
            "它是家喻户晓的中国古典名著之一，陪伴了无数人的寒暑假。",
            "故事围绕着一支性格迥异的四人团队长途跋涉、降妖除魔展开。",
            "师徒四人历经九九八十一难前往西天取经，其中大徒弟会七十二变和筋斗云。",
        ),
        starter_clue="一部家喻户晓的奇幻冒险史诗，师徒结伴一路降妖除魔奔赴远方。",
    ),
    TwentyQuestionsConcept(
        answer="清明上河图",
        aliases=("上河图", "清明上河"),
        category="经典文化",
        hints=(
            "它是中国美术史上最具盛名的传世长卷之一，出自北宋画家之手。",
            "画面极其精细，数以百计的人物、车马、商铺和船只栩栩如生。",
            "它生动记录了北宋汴京城汴河两岸在春日里的繁华市井百态。",
        ),
        starter_clue="展开这幅五米多长的传世画卷，千年前繁华热烈的市井烟火仿佛就在眼前。",
    ),
    TwentyQuestionsConcept(
        answer="中秋节",
        aliases=("中秋", "八月十五", "团圆节", "mid autumn festival"),
        category="经典文化",
        hints=(
            "这是中国传统文化中最温柔浪漫的秋季重要节日之一。",
            "关于它的美丽传说里，有仙女、桂树，还有一只忙着捣药的小玉兔。",
            "农历八月十五这一晚，家人围坐赏一轮明月、分食香甜月饼共话团圆。",
        ),
        starter_clue="秋风送爽的夜晚，抬头是一年中最圆满温柔的银盘，低头是团圆香气。",
    ),
    TwentyQuestionsConcept(
        answer="围棋",
        aliases=("手谈", "弈棋", "weiqi", "go game"),
        category="经典文化",
        hints=(
            "它起源于数千年前的中国，被称为古代文人“琴棋书画”四艺之一。",
            "规则简洁却变化无穷，双方不吃子为终点，而是比拼谁围出的地盘更大。",
            "在纵横十九道的木质棋盘上，黑白两色圆子交替落子，素有“手谈”之称。",
        ),
        starter_clue="纵横十九道间只有黑白两色，却藏着令古今智者着迷千年的宇宙变化。",
    ),
    TwentyQuestionsConcept(
        answer="京剧",
        aliases=("国粹", "皮黄", "peking opera", "beijing opera"),
        category="经典文化",
        hints=(
            "它是融合了唱、念、做、打的传统舞台综合表演艺术。",
            "胡琴与锣鼓点节奏鲜明，演员服饰华美、身段讲究一招一式。",
            "生旦净丑行当分明，五彩斑斓的脸谱更是一看便知人物忠奸性格。",
        ),
        starter_clue="锣鼓声一起，水袖轻扬、脸谱生辉，把百转千回的传奇唱上戏台。",
    ),
    TwentyQuestionsConcept(
        answer="孔明灯",
        aliases=("天灯", "许愿灯", "sky lantern"),
        category="经典文化",
        hints=(
            "它由轻薄纸张和细竹篾扎成，传说最早曾用来在夜空传递军情。",
            "如今它象征着平安与美好祝福，常在节庆夜空成片升起。",
            "点燃底部的燃料块后，热空气托着写满心愿的纸灯缓缓飘向繁星。",
        ),
        starter_clue="把心愿悄悄写在纸面上，点亮一簇暖火，看它缓缓融进满天星海。",
    ),
    TwentyQuestionsConcept(
        answer="皮影戏",
        aliases=("影子戏", "灯影戏", "shadow puppetry"),
        category="经典文化",
        hints=(
            "它是一门古老又灵动的民间表演艺术，堪称古代的“银幕动画”。",
            "观众坐在洁白幕布前方，艺人们藏在幕后一边唱腔伴奏一边娴熟操控。",
            "灯光从后方照射在镂空彩绘的兽皮人偶上，在幕布上演绎千军万马。",
        ),
        starter_clue="一盏明灯、一方白幕，艺人在幕后巧手翻飞，影子便唱出千古好戏。",
    ),
    TwentyQuestionsConcept(
        answer="长城",
        aliases=("万里长城", "great wall"),
        category="经典文化",
        hints=(
            "它是古代历朝历代修筑的宏伟防御工程，如今举世闻名。",
            "蜿蜒盘踞在北方连绵起伏的群山脊梁之上，气势磅礴。",
            "由无数青砖、城墙与烽火台相连而成，俗话说“不到这里非好汉”。",
        ),
        starter_clue="如同一条沉睡的巨龙蜿蜒在群山之巅，默默守望了千年风霜。",
    ),
    TwentyQuestionsConcept(
        answer="折纸",
        aliases=("千纸鹤", "手工折纸", "origami"),
        category="经典文化",
        hints=(
            "这门安静的手工艺术只需要最普通的平面材料，不需要剪刀和胶水。",
            "只要沿着折痕反复对折翻转，平面就能魔术般长出立体生命。",
            "小船、青蛙、星星以及承载祝福的千纸鹤，全都能用一张方纸折出来。",
        ),
        starter_clue="不借剪刀与胶水，仅凭指尖沿着折痕翻转，一张方纸就能展翅成形。",
    ),
    TwentyQuestionsConcept(
        answer="风筝",
        aliases=("纸鸢", "风鸢", "kite"),
        category="经典文化",
        hints=(
            "它诞生于古代中国，每到春风和煦的时节最常在公园空地看到它。",
            "轻盈的骨架糊上彩绘面料，常常拖着一条随风飘扬的长尾巴。",
            "一手握着线轴迎风小跑放线，就能让燕子、蝴蝶或金鱼高高飞上蓝天。",
        ),
        starter_clue="借一缕春风扶摇直上，不管飞得多高，手里那根细线总牵着它的心。",
    ),
    TwentyQuestionsConcept(
        answer="毛笔",
        aliases=("狼毫", "羊毫", "书法笔", "calligraphy brush"),
        category="经典文化",
        hints=(
            "它是古代文人书房里“文房四宝”之首，用来书写与作画。",
            "笔杆常以竹木制成，前端柔软聚拢，蘸满墨汁后富有弹性。",
            "轻重缓急之间，能在宣纸上写出苍劲铁画银钩或晕染出烟雨山水。",
        ),
        starter_clue="蘸一池墨香落于宣纸之上，刚柔并济间勾勒出千年书法与丹青。",
    ),
    TwentyQuestionsConcept(
        answer="端午节",
        aliases=("端午", "龙舟节", "五月五", "dragon boat festival"),
        category="经典文化",
        hints=(
            "这是农历初夏时节一个充满艾草清香的传统节日。",
            "它与伟大爱国诗人屈原紧密相连，民间还有佩戴香囊和五彩绳的习俗。",
            "这一天江面上锣鼓喧天赛龙舟，家家户户还会剥开清香苇叶吃甜咸粽子。",
        ),
        starter_clue="初夏门前飘起艾草与苇叶清香，江面上鼓声震天、百舸争流。",
    ),
)
