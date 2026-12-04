from __future__ import annotations

import asyncio
import json
import logging
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import urlsplit

import aiohttp

try:
    from astrbot.api import logger
except ImportError:  # pragma: no cover - standalone fallback
    logger = logging.getLogger(__name__)

try:
    from astrbot.core.provider.entities import (
        DecisionBooleanQuestion as _AstrDecisionBooleanQuestion,
        DecisionChoiceQuestion as _AstrDecisionChoiceQuestion,
        DecisionScoreQuestion as _AstrDecisionScoreQuestion,
    )
except ImportError:  # pragma: no cover - AstrBot <4.29 compatibility
    _AstrDecisionBooleanQuestion = None  # type: ignore[assignment]
    _AstrDecisionChoiceQuestion = None  # type: ignore[assignment]
    _AstrDecisionScoreQuestion = None  # type: ignore[assignment]

DecisionAdapter = Literal[
    "none", "laya", "jev", "gemini_decision", "system_one", "astrbot", "auto"
]
DecisionKind = Literal["noul", "choice", "score"]

VALID_ADAPTERS: frozenset[str] = frozenset(
    {"none", "laya", "jev", "gemini_decision", "system_one", "astrbot", "auto"}
)
DEFAULT_LAYA_URL = "https://api.laya.studio/v1/systemone"
DEFAULT_LAYA_MODEL = "multilingual"
DEFAULT_GEMINI_DECISIONS_URL = (
    "https://generativelanguage.googleapis.com/v1beta/decisions"
)
DEFAULT_GEMINI_DECISION_MODEL = "gemini-decision-1"
DEFAULT_SYSTEM_ONE_URL = "https://api.typesafe.ai/v1/systemone"
DEFAULT_SYSTEM_ONE_MODEL = "jev-latest"

_SAFE_OPTION_KEY_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
)


class DecisionUnavailableError(RuntimeError):
    """Raised when no decision backend can answer, signaling safe Main-LLM fallback."""


@dataclass(frozen=True, slots=True)
class NoulQuestion:
    """Binary yes/no decision head."""

    instructions: str
    threshold: float = 0.5


@dataclass(frozen=True, slots=True)
class ChoiceQuestion:
    """Discrete multiple-choice decision head."""

    instructions: str
    options: Mapping[str, str] | Sequence[str]


@dataclass(frozen=True, slots=True)
class ScoreQuestion:
    """Ordered rubric scoring decision head (2..10 levels)."""

    instructions: str
    criteria: Sequence[str]


QuestionSpec = NoulQuestion | ChoiceQuestion | ScoreQuestion | Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class NormalizedDecisionAnswer:
    """Uniform decision answer normalized across AstrBot, Gemini, and System One."""

    kind: DecisionKind
    value: bool | str | float
    confidence: float = 0.0
    probability: float = 0.0
    probabilities: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class _PreparedQuestion:
    head: str
    kind: DecisionKind
    instructions: str
    threshold: float = 0.5
    wire_criteria: dict[str, str] | list[str] | None = None
    wire_to_orig: dict[str, str] = field(default_factory=dict)


def _is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _is_safe_wire_key(key: str) -> bool:
    return bool(key) and len(key) <= 32 and all(ch in _SAFE_OPTION_KEY_CHARS for ch in key)


def _normalize_adapter(value: Any) -> DecisionAdapter:
    raw = str(value or "none").strip().lower()
    if raw in VALID_ADAPTERS:
        return raw  # type: ignore[return-value]
    return "none"


def _resolve_laya_url(api_base: str) -> str:
    raw = str(api_base or "").strip()
    if not raw:
        return DEFAULT_LAYA_URL
    parsed = urlsplit(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise DecisionUnavailableError("Laya Decision API 地址无效")
    exact = raw.endswith("/")
    cleaned = raw.rstrip("/")
    if exact or cleaned.endswith(("/systemone", "/decide", "/predict", "/decisions")):
        return cleaned
    return f"{cleaned}/systemone"


def _resolve_gemini_url(api_base: str) -> str:
    raw = str(api_base or "").strip()
    if not raw:
        return DEFAULT_GEMINI_DECISIONS_URL
    parsed = urlsplit(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise DecisionUnavailableError("Gemini Decisions API 地址无效")
    exact = raw.endswith("/")
    cleaned = raw.rstrip("/")
    if exact or cleaned.endswith("/decisions"):
        return cleaned
    return f"{cleaned}/decisions"


def _resolve_system_one_url(api_base: str) -> str:
    raw = str(api_base or "").strip()
    if not raw:
        return DEFAULT_SYSTEM_ONE_URL
    parsed = urlsplit(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise DecisionUnavailableError("System One API 地址无效")
    exact = raw.endswith("/")
    cleaned = raw.rstrip("/")
    if exact or cleaned.endswith("/systemone"):
        return cleaned
    return f"{cleaned}/systemone"


def _serialize_state_for_gemini(state: Any) -> str:
    if state is None:
        return ""
    if isinstance(state, str):
        return state
    return json.dumps(state, ensure_ascii=False, separators=(",", ":"), default=str)


def _serialize_state_for_system_one(state: Any) -> Any:
    if state is None:
        return {}
    if isinstance(state, (str, dict, list)):
        return state
    if isinstance(state, Mapping):
        return dict(state)
    if isinstance(state, Sequence):
        return list(state)
    return str(state)


def _prepare_questions(
    questions: Mapping[str, QuestionSpec],
) -> dict[str, _PreparedQuestion]:
    if not isinstance(questions, Mapping) or not questions:
        raise ValueError("questions must not be empty")

    prepared: dict[str, _PreparedQuestion] = {}
    for raw_head, spec in questions.items():
        head = str(raw_head or "").strip()
        if not head:
            raise ValueError("question id must not be empty")

        if isinstance(spec, NoulQuestion):
            q_type = "noul"
            instructions = str(spec.instructions or "").strip()
            threshold = float(spec.threshold)
            raw_options: Any = None
            raw_criteria: Any = None
        elif isinstance(spec, ChoiceQuestion):
            q_type = "choice"
            instructions = str(spec.instructions or "").strip()
            threshold = 0.5
            raw_options = spec.options
            raw_criteria = None
        elif isinstance(spec, ScoreQuestion):
            q_type = "score"
            instructions = str(spec.instructions or "").strip()
            threshold = 0.5
            raw_options = None
            raw_criteria = spec.criteria
        elif isinstance(spec, Mapping):
            q_type = str(spec.get("type") or "noul").strip().lower()
            if q_type in {"bool", "boolean", "yes_no"}:
                q_type = "noul"
            instructions = str(spec.get("instructions") or "").strip()
            try:
                threshold = float(spec.get("threshold", 0.5))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"question {head} has invalid threshold") from exc
            raw_options = (
                spec.get("options") if "options" in spec else spec.get("criteria")
            )
            raw_criteria = spec.get("criteria")
        else:
            raise ValueError(f"question {head} has unsupported spec type")

        if not instructions:
            raise ValueError(f"question {head} instructions must not be empty")

        if q_type == "noul":
            if not (0.0 <= threshold <= 1.0):
                raise ValueError(f"question {head} threshold must be in [0, 1]")
            prepared[head] = _PreparedQuestion(
                head=head,
                kind="noul",
                instructions=instructions,
                threshold=threshold,
            )
            continue

        if q_type == "choice":
            if isinstance(raw_options, Mapping):
                pairs = [
                    (str(key).strip(), str(desc or key).strip())
                    for key, desc in raw_options.items()
                ]
            elif isinstance(raw_options, Sequence) and not isinstance(
                raw_options, (str, bytes)
            ):
                pairs = [(str(item).strip(), str(item).strip()) for item in raw_options]
            else:
                raise ValueError(
                    f"question {head} choice options must be a mapping or sequence"
                )
            pairs = [(key, desc or key) for key, desc in pairs if key]
            if len(pairs) < 2:
                raise ValueError(f"question {head} requires at least 2 options")
            keys = [key for key, _ in pairs]
            if len(set(keys)) != len(keys):
                raise ValueError(f"question {head} options must be unique")

            all_safe = all(_is_safe_wire_key(key) for key in keys)
            wire_criteria: dict[str, str] = {}
            wire_to_orig: dict[str, str] = {}
            for index, (orig_key, desc) in enumerate(pairs, start=1):
                wire_key = orig_key if all_safe else f"o{index}"
                wire_criteria[wire_key] = desc
                wire_to_orig[wire_key] = orig_key

            prepared[head] = _PreparedQuestion(
                head=head,
                kind="choice",
                instructions=instructions,
                wire_criteria=wire_criteria,
                wire_to_orig=wire_to_orig,
            )
            continue

        if q_type == "score":
            if not isinstance(raw_criteria, Sequence) or isinstance(
                raw_criteria, (str, bytes)
            ):
                raise ValueError(f"question {head} score criteria must be a sequence")
            levels = [str(item or "").strip() for item in raw_criteria]
            if not (2 <= len(levels) <= 10) or any(not level for level in levels):
                raise ValueError(
                    f"question {head} score criteria requires 2 to 10 non-empty levels"
                )
            prepared[head] = _PreparedQuestion(
                head=head,
                kind="score",
                instructions=instructions,
                wire_criteria=levels,
            )
            continue

        raise ValueError(f"question {head} has unsupported type: {q_type}")

    return prepared


def _parse_rest_answer(
    item: _PreparedQuestion, raw: Any
) -> NormalizedDecisionAnswer:
    if not isinstance(raw, Mapping):
        raise DecisionUnavailableError(f"决策接口缺少 {item.head} 的有效结果")

    if item.kind == "noul":
        prob_raw = raw.get("noul")
        if prob_raw is None:
            prob_raw = raw.get("probability")
        if not _is_finite_number(prob_raw) or not (0.0 <= float(prob_raw) <= 1.0):
            raise DecisionUnavailableError(f"决策接口返回了无效的布尔概率（{item.head}）")
        prob = _clamp01(float(prob_raw))
        conf_raw = raw.get("confidence")
        if _is_finite_number(conf_raw) and 0.0 <= float(conf_raw) <= 1.0:
            confidence = _clamp01(float(conf_raw))
        else:
            confidence = _clamp01(abs(2.0 * prob - 1.0))
        return NormalizedDecisionAnswer(
            kind="noul",
            value=bool(prob >= item.threshold),
            confidence=confidence,
            probability=prob,
            probabilities={"true": prob, "false": _clamp01(1.0 - prob)},
        )

    if item.kind == "choice":
        raw_choice = raw.get("choice")
        raw_probs = raw.get("probabilities")
        if not isinstance(raw_choice, str) or raw_choice not in item.wire_to_orig:
            raise DecisionUnavailableError(f"决策接口返回了无效选项（{item.head}）")
        mapped_probs: dict[str, float] = {}
        if isinstance(raw_probs, Mapping) and raw_probs:
            for wire_key, orig_key in item.wire_to_orig.items():
                val = raw_probs.get(wire_key)
                if not _is_finite_number(val) or not (0.0 <= float(val) <= 1.0):
                    raise DecisionUnavailableError(
                        f"决策接口返回了无效选项概率（{item.head}）"
                    )
                mapped_probs[orig_key] = _clamp01(float(val))
            total = sum(mapped_probs.values())
            if total <= 0.0 or not math.isclose(total, 1.0, rel_tol=0.05, abs_tol=0.05):
                raise DecisionUnavailableError(
                    f"决策接口返回的选项概率分布异常（{item.head}）"
                )
        orig_choice = item.wire_to_orig[raw_choice]
        top_prob = mapped_probs.get(orig_choice)
        if top_prob is None:
            prob_field = raw.get("probability")
            top_prob = (
                _clamp01(float(prob_field))
                if _is_finite_number(prob_field) and 0.0 <= float(prob_field) <= 1.0
                else 1.0
            )
            mapped_probs = {orig_choice: top_prob}
        conf_raw = raw.get("confidence")
        confidence = (
            _clamp01(float(conf_raw))
            if _is_finite_number(conf_raw) and 0.0 <= float(conf_raw) <= 1.0
            else top_prob
        )
        return NormalizedDecisionAnswer(
            kind="choice",
            value=orig_choice,
            confidence=confidence,
            probability=top_prob,
            probabilities=mapped_probs,
        )

    # kind == "score"
    levels = item.wire_criteria if isinstance(item.wire_criteria, list) else []
    max_level = max(1, len(levels) - 1)
    raw_probs = raw.get("probabilities")
    probs_map: dict[str, float] = {}
    if isinstance(raw_probs, Mapping) and raw_probs:
        for idx in range(len(levels)):
            key = str(idx)
            val = raw_probs.get(key)
            if not _is_finite_number(val) or not (0.0 <= float(val) <= 1.0):
                raise DecisionUnavailableError(
                    f"决策接口返回了无效评分概率（{item.head}）"
                )
            probs_map[key] = _clamp01(float(val))
        total = sum(probs_map.values())
        if total <= 0.0 or not math.isclose(total, 1.0, rel_tol=0.05, abs_tol=0.05):
            raise DecisionUnavailableError(f"决策接口返回的评分概率分布异常（{item.head}）")

    raw_score = raw.get("score")
    if _is_finite_number(raw_score):
        score_val = float(raw_score)
    elif probs_map:
        score_val = sum(int(idx) * prob for idx, prob in probs_map.items())
    else:
        raise DecisionUnavailableError(f"决策接口缺少评分数值（{item.head}）")

    if not (0.0 <= score_val <= float(max_level) + 1e-6):
        raise DecisionUnavailableError(f"决策接口返回了越界评分（{item.head}）")
    score_val = max(0.0, min(float(max_level), score_val))

    conf_raw = raw.get("confidence")
    if _is_finite_number(conf_raw) and 0.0 <= float(conf_raw) <= 1.0:
        confidence = _clamp01(float(conf_raw))
    elif probs_map:
        confidence = _clamp01(max(probs_map.values()))
    else:
        confidence = 1.0

    top_prob = _clamp01(max(probs_map.values())) if probs_map else confidence
    return NormalizedDecisionAnswer(
        kind="score",
        value=score_val,
        confidence=confidence,
        probability=top_prob,
        probabilities=probs_map,
    )


class DecisionClient:
    """Universal 3-mode Decision Model client (AstrBot native / Gemini Decisions / Jev).

    Supports:
    - ``astrbot``: AstrBot >=4.29 native ``context.decision`` (``DecisionService``)
    - ``gemini_decision``: direct REST to ``generativelanguage.googleapis.com/v1beta/decisions``
    - ``system_one``: direct REST to System One / Jev ``/v1/systemone``
    - ``auto``: tries AstrBot native first, then direct REST if configured.

    Raises ``DecisionUnavailableError`` on any unconfigured/network/HTTP/parse failure
    so callers fall back seamlessly to the Main LLM without user-facing disruption.
    """

    def __init__(
        self,
        context: Any = None,
        *,
        enabled: bool = True,
        adapter: str = "auto",
        provider_id: str = "",
        api_base: str = "",
        api_key: str = "",
        model: str = "",
        timeout_seconds: float = 6.0,
        proxy: str = "",
    ) -> None:
        self.context = context
        self.enabled: bool = True
        self.adapter: DecisionAdapter = "auto"
        self.provider_id: str = ""
        self.api_base: str = ""
        self.api_key: str = ""
        self.model: str = ""
        self.timeout_seconds: float = 6.0
        self.proxy: str = ""
        self._session: aiohttp.ClientSession | None = None
        self._session_loop: asyncio.AbstractEventLoop | None = None
        self.configure(
            enabled=enabled,
            adapter=adapter,
            provider_id=provider_id,
            api_base=api_base,
            api_key=api_key,
            model=model,
            timeout_seconds=timeout_seconds,
            proxy=proxy,
        )

    def configure(
        self,
        *,
        context: Any = None,
        enabled: bool | None = None,
        adapter: str | None = None,
        provider_id: str | None = None,
        api_base: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
        proxy: str | None = None,
    ) -> None:
        """Update client settings dynamically (safe to call on runtime config reload)."""
        if context is not None:
            self.context = context
        if enabled is not None:
            self.enabled = bool(enabled)
        if adapter is not None:
            self.adapter = _normalize_adapter(adapter)
        if provider_id is not None:
            self.provider_id = str(provider_id or "").strip()
        if api_base is not None:
            self.api_base = str(api_base or "").strip()
        if api_key is not None:
            self.api_key = str(api_key or "").strip()
        if model is not None:
            self.model = str(model or "").strip()
        if timeout_seconds is not None:
            try:
                parsed_timeout = float(timeout_seconds)
            except (TypeError, ValueError):
                parsed_timeout = 6.0
            self.timeout_seconds = max(0.2, min(parsed_timeout, 60.0))
        if proxy is not None:
            self.proxy = str(proxy or "").strip()

    def __repr__(self) -> str:
        masked = "***" if self.api_key else ""
        return (
            f"DecisionClient(enabled={self.enabled!r}, adapter={self.adapter!r}, "
            f"provider_id={self.provider_id!r}, api_base={self.api_base!r}, "
            f"api_key={masked!r}, model={self.model!r}, "
            f"timeout_seconds={self.timeout_seconds!r})"
        )

    def has_astrbot_native_service(self) -> bool:
        """Return True if the host AstrBot exposes context.decision.ask (>=4.29)."""
        service = getattr(self.context, "decision", None)
        return service is not None and callable(getattr(service, "ask", None))

    def _has_astrbot_native_provider(self) -> bool:
        service = getattr(self.context, "decision", None)
        if service is None or not callable(getattr(service, "ask", None)):
            return False
        pm = getattr(service, "provider_manager", None)
        if pm is None:
            return True
        if self.provider_id:
            inst_map = getattr(pm, "inst_map", None)
            if isinstance(inst_map, Mapping):
                inst = inst_map.get(self.provider_id)
                return inst is not None and callable(getattr(inst, "ask", None))
            return True
        has_curr = hasattr(pm, "curr_decision_provider_inst")
        has_list = hasattr(pm, "decision_provider_insts")
        if has_curr or has_list:
            return bool(
                getattr(pm, "curr_decision_provider_inst", None)
                or getattr(pm, "decision_provider_insts", None)
            )
        return True

    def _detect_direct_adapter(
        self,
    ) -> Literal["laya", "gemini_decision", "system_one", ""]:
        if self.adapter == "none":
            return ""
        if self.adapter == "laya":
            return "laya" if (self.api_key or self.api_base) else ""
        if self.adapter == "gemini_decision":
            return "gemini_decision" if (self.api_key or self.api_base) else ""
        if self.adapter in {"jev", "system_one"}:
            return "system_one" if (self.api_key or self.api_base) else ""
        if self.adapter != "auto":
            return ""
        if not self.api_key and not self.api_base:
            return ""

        lower_model = self.model.lower()
        lower_base = self.api_base.lower()
        if (
            "laya" in lower_base
            or "laya" in lower_model
            or self.api_key.startswith("lsk_")
        ):
            return "laya"
        if (
            lower_model.startswith("gemini")
            or "generativelanguage.googleapis.com" in lower_base
            or lower_base.rstrip("/").endswith("/decisions")
        ):
            return "gemini_decision"
        if self.api_base or "jev" in lower_model or "systemone" in lower_model:
            return "system_one"
        if self.api_key.startswith("AIza"):
            return "gemini_decision"
        return "system_one"

    def active_adapter(self) -> str:
        """Return the highest-priority configured adapter name, or empty string."""
        if not self.enabled or self.adapter == "none":
            return ""
        if self.adapter == "astrbot":
            return "astrbot" if self._has_astrbot_native_provider() else ""
        if self.adapter in {"laya", "jev", "gemini_decision", "system_one"}:
            return self._detect_direct_adapter()
        # auto: native AstrBot first, then direct REST
        if self._has_astrbot_native_provider():
            return "astrbot"
        return self._detect_direct_adapter()

    def is_configured(self) -> bool:
        """Return True when enabled and at least one decision backend is usable."""
        return bool(self.active_adapter())

    async def ask(
        self,
        questions: Mapping[str, QuestionSpec],
        state: Any = None,
    ) -> dict[str, NormalizedDecisionAnswer]:
        """Evaluate multiple decision heads in a single request."""
        prepared = _prepare_questions(questions)
        if not self.enabled or self.adapter == "none":
            raise DecisionUnavailableError("决策模型已禁用或设为无")

        backends: list[Literal["astrbot", "laya", "gemini_decision", "system_one"]] = []
        if self.adapter == "astrbot":
            if self._has_astrbot_native_provider():
                backends.append("astrbot")
        elif self.adapter == "laya":
            if self._detect_direct_adapter() == "laya":
                backends.append("laya")
        elif self.adapter == "gemini_decision":
            if self._detect_direct_adapter() == "gemini_decision":
                backends.append("gemini_decision")
        elif self.adapter in {"jev", "system_one"}:
            if self._detect_direct_adapter() == "system_one":
                backends.append("system_one")
        else:  # auto
            if self._has_astrbot_native_provider():
                backends.append("astrbot")
            direct = self._detect_direct_adapter()
            if direct:
                backends.append(direct)

        if not backends:
            raise DecisionUnavailableError("尚未配置可用的决策模型提供商或密钥")

        last_error: DecisionUnavailableError | None = None
        for backend in backends:
            try:
                if backend == "astrbot":
                    return await self._ask_astrbot(prepared, state)
                if backend == "laya":
                    return await self._ask_laya_direct(prepared, state)
                if backend == "gemini_decision":
                    return await self._ask_gemini_direct(prepared, state)
                return await self._ask_system_one_direct(prepared, state)
            except DecisionUnavailableError as exc:
                last_error = exc
                if len(backends) > 1 and backend != backends[-1]:
                    logger.debug(
                        "[GameCompanion] Decision backend %s unavailable (%s), trying fallback",
                        backend,
                        self._redact(str(exc)),
                    )
                    continue
                raise

        raise last_error or DecisionUnavailableError("决策模型调用失败")

    async def yes_no(
        self,
        instructions: str,
        state: Any = None,
        *,
        threshold: float = 0.5,
    ) -> NormalizedDecisionAnswer:
        """Evaluate one binary yes/no decision head."""
        answers = await self.ask(
            {"answer": NoulQuestion(instructions=instructions, threshold=threshold)},
            state,
        )
        return answers["answer"]

    async def choose(
        self,
        instructions: str,
        options: Mapping[str, str] | Sequence[str],
        state: Any = None,
    ) -> NormalizedDecisionAnswer:
        """Evaluate one multiple-choice decision head and return the original option key."""
        answers = await self.ask(
            {"answer": ChoiceQuestion(instructions=instructions, options=options)},
            state,
        )
        return answers["answer"]

    async def score(
        self,
        instructions: str,
        criteria: Sequence[str],
        state: Any = None,
    ) -> NormalizedDecisionAnswer:
        """Evaluate one ordered rubric score head (returns expected score in 0..len-1)."""
        answers = await self.ask(
            {"answer": ScoreQuestion(instructions=instructions, criteria=criteria)},
            state,
        )
        return answers["answer"]

    async def close(self) -> None:
        """Close the cached aiohttp session if open."""
        session = self._session
        self._session = None
        self._session_loop = None
        if session is not None and not session.closed:
            await session.close()

    aclose = close

    def _redact(self, message: str) -> str:
        text = str(message or "")
        if self.api_key and len(self.api_key) >= 4:
            text = text.replace(self.api_key, "***")
        return text

    async def _get_session(self) -> aiohttp.ClientSession:
        loop = asyncio.get_running_loop()
        if (
            self._session is None
            or self._session.closed
            or self._session_loop is not loop
        ):
            if self._session is not None and not self._session.closed:
                try:
                    await self._session.close()
                except Exception:
                    pass
            self._session = aiohttp.ClientSession(trust_env=True)
            self._session_loop = loop
        return self._session

    async def _post_json(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        payload: Mapping[str, Any],
        label: str,
    ) -> Mapping[str, Any]:
        session = await self._get_session()
        timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
        proxy = self.proxy or None
        try:
            async with asyncio.timeout(self.timeout_seconds + 0.5):
                async with session.post(
                    url,
                    json=payload,
                    headers=dict(headers),
                    timeout=timeout,
                    proxy=proxy,
                ) as response:
                    if response.status >= 400:
                        logger.warning(
                            "[GameCompanion] %s returned HTTP %s",
                            label,
                            response.status,
                        )
                        raise DecisionUnavailableError(
                            f"{label} 返回 HTTP {response.status}"
                        )
                    raw_text = await response.text()
        except DecisionUnavailableError:
            raise
        except (asyncio.TimeoutError, TimeoutError) as exc:
            raise DecisionUnavailableError(
                f"{label} 请求超时（>{self.timeout_seconds:g}s）"
            ) from exc
        except aiohttp.ClientError as exc:
            safe_err = self._redact(str(exc))
            logger.warning("[GameCompanion] %s network error: %s", label, safe_err)
            raise DecisionUnavailableError(f"{label} 网络请求失败") from exc

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise DecisionUnavailableError(f"{label} 返回了非法 JSON") from exc
        if not isinstance(data, Mapping):
            raise DecisionUnavailableError(f"{label} 返回格式异常")
        return data

    def _build_wire_questions(
        self, prepared: Mapping[str, _PreparedQuestion]
    ) -> dict[str, dict[str, Any]]:
        wire: dict[str, dict[str, Any]] = {}
        for head, item in prepared.items():
            if item.kind == "noul":
                wire[head] = {
                    "type": "noul",
                    "instructions": item.instructions,
                }
            elif item.kind == "choice":
                wire[head] = {
                    "type": "choice",
                    "instructions": item.instructions,
                    "criteria": dict(item.wire_criteria or {}),
                }
            else:
                wire[head] = {
                    "type": "score",
                    "instructions": item.instructions,
                    "criteria": list(item.wire_criteria or []),
                }
        return wire

    async def _ask_gemini_direct(
        self,
        prepared: Mapping[str, _PreparedQuestion],
        state: Any,
    ) -> dict[str, NormalizedDecisionAnswer]:
        url = _resolve_gemini_url(self.api_base)
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["x-goog-api-key"] = self.api_key
        payload = {
            "model": self.model or DEFAULT_GEMINI_DECISION_MODEL,
            "input": _serialize_state_for_gemini(state),
            "questions": self._build_wire_questions(prepared),
        }
        body = await self._post_json(
            url,
            headers=headers,
            payload=payload,
            label="Gemini Decisions API",
        )
        return self._parse_rest_body(prepared, body, label="Gemini Decisions API")

    async def _ask_laya_direct(
        self,
        prepared: Mapping[str, _PreparedQuestion],
        state: Any,
    ) -> dict[str, NormalizedDecisionAnswer]:
        url = _resolve_laya_url(self.api_base)
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model or DEFAULT_LAYA_MODEL,
            "state": _serialize_state_for_system_one(state),
            "questions": self._build_wire_questions(prepared),
        }
        body = await self._post_json(
            url,
            headers=headers,
            payload=payload,
            label="Laya Decision API",
        )
        return self._parse_rest_body(prepared, body, label="Laya Decision API")

    async def _ask_system_one_direct(
        self,
        prepared: Mapping[str, _PreparedQuestion],
        state: Any,
    ) -> dict[str, NormalizedDecisionAnswer]:
        url = _resolve_system_one_url(self.api_base)
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model or DEFAULT_SYSTEM_ONE_MODEL,
            "state": _serialize_state_for_system_one(state),
            "questions": self._build_wire_questions(prepared),
        }
        body = await self._post_json(
            url,
            headers=headers,
            payload=payload,
            label="System One Decision API",
        )
        return self._parse_rest_body(prepared, body, label="System One Decision API")

    def _parse_rest_body(
        self,
        prepared: Mapping[str, _PreparedQuestion],
        body: Mapping[str, Any],
        *,
        label: str,
    ) -> dict[str, NormalizedDecisionAnswer]:
        raw_answers = body.get("answers")
        if not isinstance(raw_answers, Mapping):
            raise DecisionUnavailableError(f"{label} 响应缺少 answers 字段")
        results: dict[str, NormalizedDecisionAnswer] = {}
        for head, item in prepared.items():
            results[head] = _parse_rest_answer(item, raw_answers.get(head))
        return results

    async def _ask_astrbot(
        self,
        prepared: Mapping[str, _PreparedQuestion],
        state: Any,
    ) -> dict[str, NormalizedDecisionAnswer]:
        service = getattr(self.context, "decision", None)
        ask_fn = getattr(service, "ask", None)
        if service is None or not callable(ask_fn):
            raise DecisionUnavailableError("当前 AstrBot 版本未提供原生 DecisionService")

        native_questions: dict[str, Any] = {}
        for head, item in prepared.items():
            if item.kind == "noul":
                if _AstrDecisionBooleanQuestion is not None:
                    native_questions[head] = _AstrDecisionBooleanQuestion(
                        instructions=item.instructions
                    )
                else:  # pragma: no cover - fallback when entities absent
                    native_questions[head] = {
                        "type": "noul",
                        "instructions": item.instructions,
                    }
            elif item.kind == "choice":
                if _AstrDecisionChoiceQuestion is not None:
                    native_questions[head] = _AstrDecisionChoiceQuestion(
                        instructions=item.instructions,
                        criteria=dict(item.wire_criteria or {}),
                    )
                else:  # pragma: no cover
                    native_questions[head] = {
                        "type": "choice",
                        "instructions": item.instructions,
                        "criteria": dict(item.wire_criteria or {}),
                    }
            else:
                if _AstrDecisionScoreQuestion is not None:
                    native_questions[head] = _AstrDecisionScoreQuestion(
                        instructions=item.instructions,
                        criteria=list(item.wire_criteria or []),
                    )
                else:  # pragma: no cover
                    native_questions[head] = {
                        "type": "score",
                        "instructions": item.instructions,
                        "criteria": list(item.wire_criteria or []),
                    }

        native_state = _serialize_state_for_system_one(state)
        try:
            raw_answers = await asyncio.wait_for(
                ask_fn(
                    native_questions,
                    native_state,
                    provider_id=self.provider_id or None,
                ),
                timeout=self.timeout_seconds,
            )
        except (asyncio.TimeoutError, TimeoutError) as exc:
            raise DecisionUnavailableError(
                f"AstrBot 决策提供商请求超时（>{self.timeout_seconds:g}s）"
            ) from exc
        except Exception as exc:
            safe_err = self._redact(str(exc))
            raise DecisionUnavailableError(
                f"AstrBot 决策提供商调用失败：{safe_err}"
            ) from exc

        if not isinstance(raw_answers, Mapping):
            raise DecisionUnavailableError("AstrBot 决策提供商返回格式无效")

        results: dict[str, NormalizedDecisionAnswer] = {}
        for head, item in prepared.items():
            raw = raw_answers.get(head)
            if raw is None:
                raise DecisionUnavailableError(f"AstrBot 决策提供商缺少 {head} 的结果")
            results[head] = self._normalize_astrbot_answer(item, raw)
        return results

    def _normalize_astrbot_answer(
        self,
        item: _PreparedQuestion,
        raw: Any,
    ) -> NormalizedDecisionAnswer:
        if isinstance(raw, Mapping):
            return _parse_rest_answer(item, raw)

        if item.kind == "noul":
            prob_raw = getattr(raw, "probability", None)
            if not _is_finite_number(prob_raw) or not (0.0 <= float(prob_raw) <= 1.0):
                raise DecisionUnavailableError(
                    f"AstrBot 决策提供商返回了无效布尔结果（{item.head}）"
                )
            prob = _clamp01(float(prob_raw))
            conf_raw = getattr(raw, "confidence", None)
            confidence = (
                _clamp01(float(conf_raw))
                if _is_finite_number(conf_raw) and 0.0 <= float(conf_raw) <= 1.0
                else _clamp01(abs(2.0 * prob - 1.0))
            )
            return NormalizedDecisionAnswer(
                kind="noul",
                value=bool(prob >= item.threshold),
                confidence=confidence,
                probability=prob,
                probabilities={"true": prob, "false": _clamp01(1.0 - prob)},
            )

        if item.kind == "choice":
            choice = getattr(raw, "choice", None)
            raw_probs = getattr(raw, "probabilities", None)
            conf_raw = getattr(raw, "confidence", None)
            prob_raw = getattr(raw, "probability", None)
            if not isinstance(choice, str) or choice not in item.wire_to_orig:
                raise DecisionUnavailableError(
                    f"AstrBot 决策提供商返回了无效选择结果（{item.head}）"
                )
            mapped_probs: dict[str, float] = {}
            if isinstance(raw_probs, Mapping):
                for wire_key, orig_key in item.wire_to_orig.items():
                    val = raw_probs.get(wire_key)
                    if _is_finite_number(val) and 0.0 <= float(val) <= 1.0:
                        mapped_probs[orig_key] = _clamp01(float(val))
            orig_choice = item.wire_to_orig[choice]
            top_prob = (
                _clamp01(float(prob_raw))
                if _is_finite_number(prob_raw) and 0.0 <= float(prob_raw) <= 1.0
                else mapped_probs.get(orig_choice, 1.0)
            )
            if not mapped_probs:
                mapped_probs = {orig_choice: top_prob}
            confidence = (
                _clamp01(float(conf_raw))
                if _is_finite_number(conf_raw) and 0.0 <= float(conf_raw) <= 1.0
                else top_prob
            )
            return NormalizedDecisionAnswer(
                kind="choice",
                value=orig_choice,
                confidence=confidence,
                probability=top_prob,
                probabilities=mapped_probs,
            )

        # kind == "score"
        levels = item.wire_criteria if isinstance(item.wire_criteria, list) else []
        max_level = max(1, len(levels) - 1)
        score_raw = getattr(raw, "score", None)
        raw_probs = getattr(raw, "probabilities", None)
        conf_raw = getattr(raw, "confidence", None)
        if not _is_finite_number(score_raw):
            raise DecisionUnavailableError(
                f"AstrBot 决策提供商返回了无效评分结果（{item.head}）"
            )
        score_val = float(score_raw)
        if not (0.0 <= score_val <= float(max_level) + 1e-6):
            raise DecisionUnavailableError(
                f"AstrBot 决策提供商返回了越界评分（{item.head}）"
            )
        score_val = max(0.0, min(float(max_level), score_val))
        probs_map: dict[str, float] = {}
        if isinstance(raw_probs, Mapping):
            for idx in range(len(levels)):
                val = raw_probs.get(str(idx))
                if _is_finite_number(val) and 0.0 <= float(val) <= 1.0:
                    probs_map[str(idx)] = _clamp01(float(val))
        confidence = (
            _clamp01(float(conf_raw))
            if _is_finite_number(conf_raw) and 0.0 <= float(conf_raw) <= 1.0
            else (_clamp01(max(probs_map.values())) if probs_map else 1.0)
        )
        top_prob = _clamp01(max(probs_map.values())) if probs_map else confidence
        return NormalizedDecisionAnswer(
            kind="score",
            value=score_val,
            confidence=confidence,
            probability=top_prob,
            probabilities=probs_map,
        )
