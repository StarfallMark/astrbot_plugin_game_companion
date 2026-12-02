from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from astrbot.core.provider.entities import (
    DecisionBooleanAnswer,
    DecisionBooleanQuestion,
    DecisionChoiceAnswer,
    DecisionChoiceQuestion,
    DecisionScoreAnswer,
    DecisionScoreQuestion,
)
from astrbot_plugin_game_companion.decision_client import (
    ChoiceQuestion,
    DecisionClient,
    DecisionUnavailableError,
    NormalizedDecisionAnswer,
    NoulQuestion,
    ScoreQuestion,
    _resolve_gemini_url,
    _resolve_system_one_url,
)


def test_is_configured_and_adapter_auto_detection() -> None:
    # Unconfigured context (AstrBot 4.24-4.28 without .decision)
    older_ctx = SimpleNamespace()
    client = DecisionClient(older_ctx)
    assert client.is_configured() is False
    assert client.active_adapter() == ""

    # AstrBot >=4.29 with DecisionService but zero configured decision providers
    empty_pm = SimpleNamespace(
        curr_decision_provider_inst=None,
        decision_provider_insts=[],
        inst_map={},
    )
    empty_ctx = SimpleNamespace(
        decision=SimpleNamespace(ask=AsyncMock(), provider_manager=empty_pm)
    )
    client_empty = DecisionClient(empty_ctx)
    assert client_empty.is_configured() is False

    # AstrBot >=4.29 with active default decision provider
    active_pm = SimpleNamespace(
        curr_decision_provider_inst=SimpleNamespace(ask=AsyncMock()),
        decision_provider_insts=[SimpleNamespace(ask=AsyncMock())],
        inst_map={"my_jev": SimpleNamespace(ask=AsyncMock())},
    )
    active_ctx = SimpleNamespace(
        decision=SimpleNamespace(ask=AsyncMock(), provider_manager=active_pm)
    )
    client_native = DecisionClient(active_ctx)
    assert client_native.is_configured() is True
    assert client_native.active_adapter() == "astrbot"

    # Specific provider_id check
    assert DecisionClient(active_ctx, provider_id="my_jev").is_configured() is True
    assert DecisionClient(active_ctx, provider_id="missing_id").is_configured() is False

    # Direct auto-detection: AIza key -> gemini_decision, generic key -> system_one
    client_gemini = DecisionClient(older_ctx, api_key="AIzaSyFakeKeyForUnitTest123456")
    assert client_gemini.active_adapter() == "gemini_decision"
    assert client_gemini.is_configured() is True

    client_jev = DecisionClient(older_ctx, api_key="jev-secret-token")
    assert client_jev.active_adapter() == "system_one"

    # Explicit disabled overrides everything
    client_disabled = DecisionClient(active_ctx, enabled=False, api_key="AIzaSyTest12345")
    assert client_disabled.is_configured() is False
    assert client_disabled.active_adapter() == ""


def test_url_resolution_preserves_exact_trailing_slash_and_appends_paths() -> None:
    assert _resolve_gemini_url("") == (
        "https://generativelanguage.googleapis.com/v1beta/decisions"
    )
    assert _resolve_gemini_url("https://proxy.example.com/v1beta") == (
        "https://proxy.example.com/v1beta/decisions"
    )
    assert _resolve_gemini_url("https://proxy.example.com/v1beta/decisions") == (
        "https://proxy.example.com/v1beta/decisions"
    )
    assert _resolve_gemini_url("https://proxy.example.com/custom-dec/") == (
        "https://proxy.example.com/custom-dec"
    )

    assert _resolve_system_one_url("") == "https://api.typesafe.ai/v1/systemone"
    assert _resolve_system_one_url("https://openrouter.ai/api/v1") == (
        "https://openrouter.ai/api/v1/systemone"
    )
    assert _resolve_system_one_url("https://api.typesafe.ai/v1/systemone") == (
        "https://api.typesafe.ai/v1/systemone"
    )
    assert _resolve_system_one_url("https://custom.local/decide/") == (
        "https://custom.local/decide"
    )

    with pytest.raises(DecisionUnavailableError):
        _resolve_gemini_url("file:///etc/passwd")


@pytest.mark.asyncio
async def test_astrbot_native_multi_head_and_non_ascii_choice_roundtrip() -> None:
    captured: dict[str, object] = {}

    async def fake_ask(questions, state, *, provider_id=None):
        captured["questions"] = questions
        captured["state"] = state
        captured["provider_id"] = provider_id
        assert isinstance(questions["is_compound"], DecisionBooleanQuestion)
        assert isinstance(questions["verdict"], DecisionChoiceQuestion)
        assert isinstance(questions["cn_pick"], DecisionChoiceQuestion)
        assert isinstance(questions["heat"], DecisionScoreQuestion)
        # Non-ASCII Chinese options were safely mapped to o1/o2 on wire
        assert set(questions["cn_pick"].criteria) == {"o1", "o2"}
        return {
            "is_compound": DecisionBooleanAnswer(probability=0.12),
            "verdict": DecisionChoiceAnswer(
                choice="yes",
                probability=0.88,
                probabilities={"yes": 0.88, "no": 0.08, "irrelevant": 0.04},
                confidence=0.85,
            ),
            "cn_pick": DecisionChoiceAnswer(
                choice="o2",
                probability=0.91,
                probabilities={"o1": 0.09, "o2": 0.91},
                confidence=0.90,
            ),
            "heat": DecisionScoreAnswer(
                score=3.2,
                legend={"0": "冷", "1": "微凉", "2": "温", "3": "热", "4": "沸腾"},
                probabilities={"0": 0.0, "1": 0.0, "2": 0.1, "3": 0.6, "4": 0.3},
                confidence=0.78,
            ),
        }

    ctx = SimpleNamespace(decision=SimpleNamespace(ask=fake_ask))
    client = DecisionClient(ctx, adapter="astrbot", provider_id="typesafe_decision")

    answers = await client.ask(
        {
            "is_compound": {"type": "noul", "instructions": "是否包含多个独立问题？", "threshold": 0.6},
            "verdict": {
                "type": "choice",
                "instructions": "判定玩家问题",
                "options": {"yes": "是", "no": "否", "irrelevant": "无关"},
            },
            "cn_pick": ChoiceQuestion(
                instructions="选中文选项",
                options=["偏冷", "很接近"],
            ),
            "heat": ScoreQuestion(
                instructions="评估接近程度",
                criteria=["冷", "微凉", "温", "热", "沸腾"],
            ),
        },
        state={"answer": "雨伞", "question": "下雨天用吗？"},
    )

    assert captured["provider_id"] == "typesafe_decision"
    assert answers["is_compound"] == NormalizedDecisionAnswer(
        kind="noul",
        value=False,
        confidence=pytest.approx(0.76),
        probability=pytest.approx(0.12),
        probabilities={"true": pytest.approx(0.12), "false": pytest.approx(0.88)},
    )
    assert answers["verdict"].value == "yes"
    assert answers["verdict"].confidence == pytest.approx(0.85)
    assert answers["verdict"].probabilities["yes"] == pytest.approx(0.88)
    # Non-ASCII choice mapped cleanly back to original Chinese key!
    assert answers["cn_pick"].value == "很接近"
    assert set(answers["cn_pick"].probabilities) == {"偏冷", "很接近"}
    assert answers["heat"].value == pytest.approx(3.2)
    assert answers["heat"].confidence == pytest.approx(0.78)


@pytest.mark.asyncio
async def test_direct_gemini_decisions_rest_protocol_and_helpers() -> None:
    received: list[dict[str, object]] = []

    async def handle_decisions(request: web.Request) -> web.Response:
        body = await request.json()
        received.append(
            {
                "path": request.path,
                "api_key_header": request.headers.get("x-goog-api-key"),
                "body": body,
            }
        )
        qs = body["questions"]
        out: dict[str, object] = {}
        for head, spec in qs.items():
            if spec["type"] == "noul":
                out[head] = {"type": "noul", "noul": 0.94, "confidence": 0.91}
            elif spec["type"] == "choice":
                keys = list(spec["criteria"].keys())
                probs = {k: (0.85 if i == 0 else 0.15 / (len(keys) - 1)) for i, k in enumerate(keys)}
                out[head] = {
                    "type": "choice",
                    "choice": keys[0],
                    "probabilities": probs,
                    "confidence": 0.86,
                }
            else:
                out[head] = {
                    "type": "score",
                    "score": 2.75,
                    "probabilities": {"0": 0.0, "1": 0.05, "2": 0.25, "3": 0.6, "4": 0.1},
                    "confidence": 0.80,
                }
        return web.json_response({"answers": out})

    app = web.Application()
    app.router.add_post("/v1beta/decisions", handle_decisions)

    async with TestServer(app) as server:
        base = str(server.make_url("/v1beta"))
        client = DecisionClient(
            adapter="gemini_decision",
            api_base=base,
            api_key="AIzaSyGeminiTestSecret",
            model="",
            timeout_seconds=3.0,
        )
        try:
            res = await client.ask(
                {
                    "solved": NoulQuestion("猜中谜底了吗？", threshold=0.75),
                    "verdict": ChoiceQuestion("回答类别", {"yes": "是", "no": "否", "close": "接近"}),
                    "heat": ScoreQuestion("热度", ["冰冷", "微凉", "温和", "火热", "滚烫"]),
                },
                state={"secret": "雨伞", "q": "是雨伞吗？"},
            )
            assert res["solved"].value is True
            assert res["solved"].probability == pytest.approx(0.94)
            assert res["verdict"].value == "yes"
            assert res["heat"].value == pytest.approx(2.75)

            assert received[0]["path"] == "/v1beta/decisions"
            assert received[0]["api_key_header"] == "AIzaSyGeminiTestSecret"
            assert received[0]["body"]["model"] == "gemini-decision-1"
            assert isinstance(received[0]["body"]["input"], str)

            # Ergonomic helpers
            yn = await client.yes_no("是否同意悔棋？", state="玩家请求悔棋", threshold=0.8)
            assert yn.value is True
            ch = await client.choose("选择难度", ["easy", "normal", "hard"], state="新手玩家")
            assert ch.value == "easy"
            sc = await client.score("相关性", ["无关", "一般", "较强", "极强", "完全"], state="上下文")
            assert sc.value == pytest.approx(2.75)
        finally:
            await client.close()


@pytest.mark.asyncio
async def test_direct_system_one_jev_protocol_and_auto_fallback() -> None:
    received: list[dict[str, object]] = []

    async def handle_system_one(request: web.Request) -> web.Response:
        body = await request.json()
        received.append(
            {
                "path": request.path,
                "auth": request.headers.get("Authorization"),
                "body": body,
            }
        )
        return web.json_response(
            {
                "answers": {
                    "answer": {
                        "noul": 0.82,
                    }
                }
            }
        )

    app = web.Application()
    app.router.add_post("/v1/systemone", handle_system_one)

    async with TestServer(app) as server:
        # Native AstrBot fails -> adapter="auto" seamlessly falls back to direct System One!
        failing_ctx = SimpleNamespace(
            decision=SimpleNamespace(ask=AsyncMock(side_effect=RuntimeError("provider down")))
        )
        client = DecisionClient(
            failing_ctx,
            adapter="auto",
            api_base=str(server.make_url("/v1")),
            api_key="jev-live-key-999",
            timeout_seconds=3.0,
        )
        try:
            ans = await client.yes_no("是否允许再来一局？", state={"mood": "happy"})
            assert ans.value is True
            assert ans.probability == pytest.approx(0.82)
            # Calibrated confidence |2*0.82 - 1| = 0.64 when System One omits confidence
            assert ans.confidence == pytest.approx(0.64)
            assert received[0]["path"] == "/v1/systemone"
            assert received[0]["auth"] == "Bearer jev-live-key-999"
            assert received[0]["body"]["model"] == "jev-latest"
            assert received[0]["body"]["state"] == {"mood": "happy"}
        finally:
            await client.close()


@pytest.mark.asyncio
async def test_timeout_http_error_invalid_payload_and_zero_secret_leak(
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret_key = "SUPER_SECRET_DECISION_KEY_XYZ123"

    async def handle_error(request: web.Request) -> web.Response:
        return web.Response(status=401, text=f"Invalid key: {secret_key}")

    async def handle_slow(request: web.Request) -> web.Response:
        await asyncio.sleep(1.5)
        return web.json_response({"answers": {}})

    async def handle_bad_json(request: web.Request) -> web.Response:
        return web.Response(status=200, text="not-json")

    async def handle_bad_prob(request: web.Request) -> web.Response:
        return web.json_response({"answers": {"answer": {"noul": 2.5}}})

    app = web.Application()
    app.router.add_post("/err", handle_error)
    app.router.add_post("/slow", handle_slow)
    app.router.add_post("/badjson", handle_bad_json)
    app.router.add_post("/badprob", handle_bad_prob)

    async with TestServer(app) as server:
        client = DecisionClient(
            adapter="gemini_decision",
            api_base=str(server.make_url("/err/")),
            api_key=secret_key,
            timeout_seconds=0.35,
        )
        assert secret_key not in repr(client)
        assert "***" in repr(client)

        try:
            with caplog.at_level(logging.DEBUG):
                with pytest.raises(DecisionUnavailableError) as exc_info:
                    await client.yes_no("测试401？")
                assert "401" in str(exc_info.value)
                assert secret_key not in str(exc_info.value)
                assert secret_key not in caplog.text

            # Timeout test
            client.configure(api_base=str(server.make_url("/slow/")), timeout_seconds=0.25)
            with pytest.raises(DecisionUnavailableError, match="超时"):
                await client.yes_no("测试超时？")

            # Invalid JSON test
            client.configure(api_base=str(server.make_url("/badjson/")), timeout_seconds=2.0)
            with pytest.raises(DecisionUnavailableError, match="非法 JSON"):
                await client.yes_no("测试坏JSON？")

            # Out-of-range probability test
            client.configure(api_base=str(server.make_url("/badprob/")))
            with pytest.raises(DecisionUnavailableError, match="无效的布尔概率"):
                await client.yes_no("测试越界概率？")
        finally:
            await client.close()


@pytest.mark.asyncio
async def test_validation_errors_and_disabled_client() -> None:
    client = DecisionClient(enabled=False)
    with pytest.raises(DecisionUnavailableError, match="已禁用"):
        await client.yes_no("测试？")

    with pytest.raises(ValueError, match="empty"):
        await client.ask({})
    with pytest.raises(ValueError, match="at least 2"):
        await client.choose("单选", ["only_one"])
    with pytest.raises(ValueError, match="2 to 10"):
        await client.score("评分", ["only_one"])
    with pytest.raises(ValueError, match="threshold"):
        await client.yes_no("阈值越界", threshold=1.5)
