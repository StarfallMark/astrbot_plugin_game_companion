from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.decision_client import (
    DecisionClient,
    DecisionUnavailableError,
    NormalizedDecisionAnswer,
)
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.models import GameRoom, Visitor
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.turtle_soup import TurtleSoupGame, puzzle_from_mapping
from astrbot_plugin_game_companion.twenty_questions import (
    TwentyQuestionsConcept,
    TwentyQuestionsGame,
)


class _SpyProvider:
    def __init__(self, responses: list[str] | None = None) -> None:
        self.responses = list(responses or [])
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        text = self.responses.pop(0) if self.responses else "好呀，这题确实很有意思呢～"
        return SimpleNamespace(completion_text=text)


class _FakeDecisionClient:
    def __init__(self, handler: Any, *, configured: bool = True) -> None:
        self._handler = handler
        self._configured = configured
        self.calls: list[dict[str, Any]] = []

    def is_configured(self) -> bool:
        return self._configured

    async def ask(
        self, questions: Mapping[str, Any], state: Any = None
    ) -> dict[str, NormalizedDecisionAnswer]:
        self.calls.append({"method": "ask", "questions": dict(questions), "state": state})
        return self._handler("ask", questions, state)

    async def choose(
        self, instructions: str, options: Any, state: Any = None
    ) -> NormalizedDecisionAnswer:
        self.calls.append(
            {"method": "choose", "instructions": instructions, "options": options, "state": state}
        )
        return self._handler("choose", options, state)

    async def yes_no(
        self, instructions: str, state: Any = None, *, threshold: float = 0.5
    ) -> NormalizedDecisionAnswer:
        self.calls.append(
            {"method": "yes_no", "instructions": instructions, "threshold": threshold, "state": state}
        )
        return self._handler("yes_no", threshold, state)


def _sample_puzzle():
    return puzzle_from_mapping(
        {
            "title": "每天准时的空椅子",
            "surface": "餐馆打烊前少摆了一把空椅子，老板立刻报警，警方也认为非常合理。为什么？",
            "solution": "独居老人每天把门口椅子摆好报平安，那天没摆且失联，老板报警及时救了突发疾病的老人。",
            "key_facts": [
                "空椅子是报平安的约定信号",
                "平时由附近独居老人移动椅子",
                "当天老人失联且突发疾病被及时救助",
            ],
            "acceptable_variants": ["用日常物件确认独居老人平安"],
            "hints": [
                "椅子不是给顾客坐的。",
                "椅子位置代表某人是否平安。",
                "这是餐馆与独居老人约定的平安信号。",
            ],
            "theme": "平安信号",
            "trick": "空椅子报平安",
        },
        content_level="normal",
    )


def _make_plugin(
    tmp_path: Path,
    *,
    provider: _SpyProvider | None = None,
    decision_client: Any = None,
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        persona_manager=None,
        conversation_manager=None,
    )
    plugin.config = {}
    plugin.plugin_root = Path(__file__).resolve().parents[1]
    plugin.data_dir = tmp_path
    plugin.server_enabled = True
    plugin.group_rooms_enabled = True
    plugin.private_rooms_enabled = True
    plugin.allow_non_admin_group_creation = True
    plugin.game_admin_ids = set()
    plugin.public_base_url = ""
    plugin.external_base_url = ""
    plugin.lite_ui_mode = False
    plugin.commentary_cooldown = 45
    plugin.private_qq_game_context_enabled = True
    plugin.recent_game_result_ttl_seconds = 1800
    plugin.record_shared_experience = False
    plugin.companion_afterglow_enabled = False
    plugin.companion_invites_enabled = False
    plugin.trusted_browser_enabled = False
    plugin.trusted_identity_store = None
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin.decision_client = decision_client
    plugin._background_tasks = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._settings_lock = asyncio.Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True, auto_download=False, ensure_ready=AsyncMock()
    )
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
    )
    return plugin


def _make_room(game_type: str = "turtle_soup") -> GameRoom:
    return GameRoom(
        room_id="dec1",
        access_token="tok_dec_12345678901234567890123456",
        source="private",
        session_id="aiocqhttp:private:80001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="80001",
        creator_name="测试者",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name="星璃",
    )


@pytest.mark.asyncio
async def test_all_six_decision_sites_offload_zero_main_llm_tokens(tmp_path: Path) -> None:
    spy_llm = _SpyProvider()

    def handler(method: str, spec: Any, _state: Any):
        if method == "ask" and "is_compound" in spec:
            return {
                "is_compound": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
                "verdict": NormalizedDecisionAnswer("choice", "yes", 0.92, 0.92),
                "kf_0": NormalizedDecisionAnswer("noul", True, 0.88, 0.94),
                "kf_1": NormalizedDecisionAnswer("noul", False, 0.8, 0.1),
                "kf_2": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
            }
        if method == "ask" and "solved" in spec and "kf_0" in spec:
            return {
                "solved": NormalizedDecisionAnswer("noul", True, 0.86, 0.93),
                "kf_0": NormalizedDecisionAnswer("noul", True, 0.9, 0.95),
                "kf_1": NormalizedDecisionAnswer("noul", True, 0.85, 0.92),
                "kf_2": NormalizedDecisionAnswer("noul", True, 0.8, 0.9),
            }
        if method == "ask" and "valid" in spec and "safe" in spec:
            return {
                "valid": NormalizedDecisionAnswer("noul", True, 0.9, 0.95),
                "safe": NormalizedDecisionAnswer("noul", True, 0.95, 0.98),
            }
        if method == "ask" and "heat" in spec:
            return {
                "solved": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
                "verdict": NormalizedDecisionAnswer("choice", "yes", 0.88, 0.88),
                "heat": NormalizedDecisionAnswer("score", 2.0, 0.82, 0.82),
            }
        if method == "ask" and "accept" in spec and "difficulty" in spec:
            return {
                "accept": NormalizedDecisionAnswer("noul", True, 0.9, 0.95),
                "difficulty": NormalizedDecisionAnswer("choice", "hard", 0.85, 0.85),
            }
        if method == "choose" and isinstance(spec, Mapping) and "question" in spec:
            return NormalizedDecisionAnswer("choice", "chat", 0.91, 0.91)
        if method == "choose" and isinstance(spec, Mapping) and "hard" in spec:
            return NormalizedDecisionAnswer("choice", "hard", 0.89, 0.89)
        if method == "yes_no":
            return NormalizedDecisionAnswer("noul", False, 0.84, 0.08)
        raise AssertionError(f"Unexpected decision call: {method} {spec}")

    fake_dc = _FakeDecisionClient(handler)
    plugin = _make_plugin(tmp_path, provider=spy_llm, decision_client=fake_dc)
    puzzle = _sample_puzzle()

    # (a) Turtle Soup question judge -> 0 Main LLM tokens
    room = _make_room("turtle_soup")
    game_ts = TurtleSoupGame(difficulty="normal", max_hints=3, content_level="normal")
    game_ts.set_puzzle(puzzle)
    room.game = game_ts
    verdict, matched = await plugin._judge_turtle_question(room, game_ts, "空椅子是报平安用的吗？")
    assert verdict == "yes"
    assert matched == {0}

    # (b) Turtle Soup answer judge -> 0 Main LLM tokens
    solved, coverage, ans_matched = await plugin._judge_turtle_answer(
        room, game_ts, "独居老人每天摆空椅子报平安，那天突发疾病没摆，老板报警救了他。"
    )
    assert solved is True
    assert coverage == 1.0
    assert ans_matched == {0, 1, 2}

    # (c) Turtle Soup puzzle validation -> 0 Main LLM tokens
    assert await plugin._validate_turtle_puzzle(room, puzzle) is True

    # (d) 20 Questions judge -> 0 Main LLM tokens, leak-safe tag & calibrated heat
    room_20q = _make_room("twenty_questions")
    game_20q = TwentyQuestionsGame(mode="bot_host", max_questions=20, max_hints=3)
    game_20q.concept = TwentyQuestionsConcept(
        answer="雨伞",
        aliases=("晴雨伞", "折叠伞"),
        category="日常物品",
        hints=("下雨天常带",),
        starter_clue="天气变化时最常想起它。",
    )
    room_20q.game = game_20q
    parsed_20q = await plugin._judge_twenty_questions_ask(room_20q, game_20q, "下雨天会用到它吗？")
    assert parsed_20q["verdict"] == "yes"
    assert 45 <= parsed_20q["heat"] <= 60  # score 2.0/4.0 -> ~53%
    assert "雨伞" not in parsed_20q["reply"]
    assert "雨伞" not in parsed_20q["tag"]

    # (f) Difficulty picker, undo gate, and rematch gate -> 0 Main LLM tokens
    picked = await plugin._choose_difficulty(session_id=room.session_id, game_type="gomoku")
    assert picked == "hard"

    accepted_undo, undo_reply = await plugin._decide_ui_undo(
        room, Visitor(number=1, qq="80001", display_name="测试者", identity_confirmed=True)
    )
    assert accepted_undo is False
    assert "落子无悔" in undo_reply

    room_rm = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:80001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="80001",
        creator_name="测试者",
        admin_room=False,
        game_type="tictactoe",
        difficulty="normal",
    )
    room_rm.status = "rematch_pending"
    await plugin._decide_rematch(room_rm)
    assert room_rm.difficulty == "hard"

    # ZERO Main LLM calls across ALL offloaded sites!
    assert len(spy_llm.calls) == 0
    assert len(fake_dc.calls) == 7


@pytest.mark.asyncio
async def test_decision_unavailable_and_low_confidence_gracefully_fallback_to_main_llm(
    tmp_path: Path,
) -> None:
    spy_llm = _SpyProvider(
        [
            '{"verdict":"partial","matched_facts":[0]}',
            '{"verdict":"close","heat":70,"tag":"遮雨","reply":"很接近啦！"}',
            '{"accept":true,"reply":"行吧，这次让你悔一步～"}',
        ]
    )

    def failing_handler(method: str, spec: Any, _state: Any):
        if method == "choose":
            # Low confidence triggers fallback to Main LLM
            return NormalizedDecisionAnswer("choice", "chat", 0.2, 0.2)
        raise DecisionUnavailableError("simulated timeout")

    plugin = _make_plugin(
        tmp_path, provider=spy_llm, decision_client=_FakeDecisionClient(failing_handler)
    )
    room = _make_room("turtle_soup")
    game_ts = TurtleSoupGame(difficulty="normal", max_hints=3, content_level="normal")
    game_ts.set_puzzle(_sample_puzzle())
    room.game = game_ts

    verdict, matched = await plugin._judge_turtle_question(room, game_ts, "和椅子有关吗？")
    assert verdict == "partial"
    assert matched == {0}

    room_20q = _make_room("twenty_questions")
    game_20q = TwentyQuestionsGame(mode="bot_host", max_questions=20, max_hints=3)
    game_20q.concept = TwentyQuestionsConcept(
        answer="雨伞",
        aliases=("晴雨伞",),
        category="日常物品",
        hints=("下雨用",),
        starter_clue="出门看天气。",
    )
    room_20q.game = game_20q
    parsed_20q = await plugin._judge_twenty_questions_ask(room_20q, game_20q, "能挡雨吗？")
    assert parsed_20q["verdict"] == "close"
    assert parsed_20q["heat"] == 70

    accepted, reply = await plugin._decide_ui_undo(
        room, Visitor(number=1, qq="80001", display_name="测试者", identity_confirmed=True)
    )
    assert accepted is True
    assert "悔一步" in reply
    assert len(spy_llm.calls) == 3


@pytest.mark.asyncio
async def test_turtle_soup_give_up_no_duplicate_dry_bubble_and_health_and_secret_safety(
    tmp_path: Path,
) -> None:
    secret_key = "SUPER-SECRET-DECISION-API-KEY-999"
    spy_llm = _SpyProvider(
        [
            "这题有点烧脑吧，快来和我一起猜！",
            "唉，这一局确实有点烧脑呢，真相是不是很出人意料呀～",
        ]
    )
    dc = DecisionClient(
        enabled=True,
        adapter="gemini_decision",
        api_key=secret_key,
    )
    plugin = _make_plugin(tmp_path, provider=spy_llm, decision_client=dc)
    server = GameRoomServer(
        plugin,
        plugin.manager,
        host="127.0.0.1",
        port=0,
        web_root=Path(__file__).resolve().parents[1] / "web",
    )

    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:80002",
        platform="aiocqhttp",
        group_id="",
        creator_qq="80002",
        creator_name="海龟汤玩家",
        admin_room=False,
        game_type="turtle_soup",
        difficulty="normal",
        bot_name="星璃",
    )
    player = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="80002",
        display_name="海龟汤玩家",
    )
    await plugin.manager.claim_and_start(room, player.token, "")
    if plugin._background_tasks:
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)
    assert isinstance(room.game, TurtleSoupGame)
    assert room.game.puzzle is not None
    spy_llm.responses = ["唉，这一局确实有点烧脑呢，真相是不是很出人意料呀～"]

    # Zero API key leakage in repr, public snapshot, or admin snapshot
    assert secret_key not in repr(dc)
    assert secret_key not in json.dumps(room.public_snapshot(player.token))
    assert secret_key not in json.dumps(room.admin_snapshot())

    async with TestClient(TestServer(server._build_app())) as client:
        # Ultra-fast GET /health probe contract for live latency HUD
        r_health = await client.get("/health")
        assert r_health.status == 200
        assert r_health.headers.get("Cache-Control") == "no-store"
        h_body = await r_health.json()
        assert h_body["status"] == "ok"
        assert h_body["ok"] is True
        assert isinstance(h_body["ts"], (int, float))

        # Sending "放弃这题，揭晓答案吧" in right-hand chat MUST stay pure chat and NOT end the puzzle!
        spy_llm.responses = [
            "想放弃的话直接点左侧回答栏的「结束本题」哦～",
            "唉，这一局确实有点烧脑呢，真相是不是很出人意料呀～",
        ]
        r_chat = await client.post(
            f"/api/room/{room.access_token}/chat",
            json={"visitor_token": player.token, "text": "放弃这题，揭晓答案吧"},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        assert r_chat.status == 200
        chat_body = await r_chat.json()
        assert chat_body["data"]["action"] == "chat"
        assert room.game.finished is False

        # Give up Turtle Soup via dedicated Answer Bar endpoint -> ONLY ONE warm persona Bot bubble (no dry line!)
        bot_msgs_before_giveup = [m for m in room.messages if m["role"] == "bot"]
        r_giveup = await client.post(
            f"/api/room/{room.access_token}/soup/give_up",
            json={"visitor_token": player.token},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        assert r_giveup.status == 200
        if plugin._background_tasks:
            await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)

        bot_msgs_after = [m for m in room.messages if m["role"] == "bot"]
        assert len(bot_msgs_after) == len(bot_msgs_before_giveup) + 1
        assert "好，这一题就先揭晓到这里。" not in [m["content"] for m in bot_msgs_after]
        assert "烧脑" in str(bot_msgs_after[-1]["content"])
        assert room.game.finished is True
    await dc.close()


@pytest.mark.asyncio
async def test_turtle_soup_decision_hardening_unmarked_routing_no_spurious_facts_and_coverage_guard(
    tmp_path: Path,
) -> None:
    spy_llm = _SpyProvider()

    def handler(method: str, spec: Any, state: Any):
        last_line = str(state).splitlines()[-1] if str(state) else ""
        if method == "choose" and isinstance(spec, Mapping) and "question" in spec:
            if "盲人" in last_line:
                return NormalizedDecisionAnswer("choice", "question", 0.88, 0.88)
            return NormalizedDecisionAnswer("choice", "chat", 0.90, 0.90)
        if method == "ask" and "is_compound" in spec:
            # Verdict is "no", yet kf_0 accidentally returns True -> MUST be stripped!
            if "盲人" in last_line:
                return {
                    "is_compound": NormalizedDecisionAnswer("noul", False, 0.92, 0.04),
                    "verdict": NormalizedDecisionAnswer("choice", "no", 0.91, 0.91),
                    "kf_0": NormalizedDecisionAnswer("noul", True, 0.70, 0.85),
                    "kf_1": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
                    "kf_2": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
                }
            return {
                "is_compound": NormalizedDecisionAnswer("noul", False, 0.95, 0.02),
                "verdict": NormalizedDecisionAnswer("choice", "yes", 0.94, 0.94),
                "kf_0": NormalizedDecisionAnswer("noul", True, 0.90, 0.95),
                "kf_1": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
                "kf_2": NormalizedDecisionAnswer("noul", False, 0.9, 0.05),
            }
        if method == "ask" and "solved" in spec and "kf_0" in spec:
            # Contradictory decision: solved=True with 0/3 matched facts -> MUST fall back to Main LLM!
            assert "此前已确认线索" in str(state)
            return {
                "solved": NormalizedDecisionAnswer("noul", True, 0.50, 0.75),
                "kf_0": NormalizedDecisionAnswer("noul", False, 0.80, 0.10),
                "kf_1": NormalizedDecisionAnswer("noul", False, 0.80, 0.10),
                "kf_2": NormalizedDecisionAnswer("noul", False, 0.80, 0.10),
            }
        raise AssertionError(f"Unexpected decision call: {method} {spec}")

    fake_dc = _FakeDecisionClient(handler)
    plugin = _make_plugin(tmp_path, provider=spy_llm, decision_client=fake_dc)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:80099",
        platform="aiocqhttp",
        group_id="",
        creator_qq="80099",
        creator_name="推理玩家",
        admin_room=False,
        game_type="turtle_soup",
        difficulty="normal",
        bot_name="星璃",
    )
    player = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="80099",
        display_name="推理玩家",
    )
    await plugin.manager.claim_and_start(room, player.token, "")
    assert isinstance(room.game, TurtleSoupGame)
    await plugin.manager.complete_turtle_soup_generation(room, room.game, _sample_puzzle())
    if plugin._background_tasks:
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)
    spy_llm.calls.clear()
    spy_llm.responses = ['{"solved":false,"coverage":0.3,"matched_facts":[0]}']

    # 1. Right-hand chat bar NEVER routes gameplay; unmarked statement stays pure chat.
    #    Submitting that same statement via Answer Bar (submit_turtle_soup_question) uses DecisionClient
    #    (0 Main LLM tokens!) AND strips spurious kf_0 on verdict="no"!
    spy_llm.responses = ["嗯嗯你可以去左侧回答栏正式提问试试～"]
    res_chat = await plugin.submit_room_chat(
        room, "我觉得老板是盲人", visitor_token=player.token
    )
    assert res_chat["action"] == "chat"
    assert room.game.entries == []
    assert len(spy_llm.calls) == 1
    spy_llm.calls.clear()
    spy_llm.responses = ['{"solved":false,"coverage":0.3,"matched_facts":[0]}']

    res1 = await plugin.submit_turtle_soup_question(
        room, "我觉得老板是盲人", source="web", visitor_token=player.token
    )
    assert res1["verdict"] == "no"
    assert "否" in res1["reply"]
    assert room.game.discovered_facts == set()
    assert room.game.entries[-1].response == "否"
    assert len(spy_llm.calls) == 0

    # 2. Regular question with verdict="yes" returns warm 0-token reply & records judge_backend="decision"
    player.last_chat_at = 0.0
    res2 = await plugin.submit_turtle_soup_question(
        room, "空椅子是报平安用的吗？", source="web", visitor_token=player.token
    )
    assert res2["verdict"] == "yes"
    assert res2["verdict_label"] == "是"
    assert res2["judge_backend"] == "decision"
    assert "是" in res2["reply"]
    assert room.game.discovered_facts == {0}
    assert room.game.entries[-1].response == "是"
    assert len(spy_llm.calls) == 0

    # 3. Contradictory DecisionClient answer (solved=True, 0/3 matched) falls back to Main LLM!
    res3 = await plugin.submit_turtle_soup_answer(
        room, "瞎猜一个随便的故事", source="web", visitor_token=player.token
    )
    assert res3["solved"] is False
    assert res3["judge_backend"] == "llm"
    assert len(spy_llm.calls) == 1
