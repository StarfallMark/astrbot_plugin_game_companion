from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from astrbot_plugin_game_companion.decision_client import (
    DEFAULT_LAYA_MODEL,
    DEFAULT_LAYA_URL,
    DecisionClient,
    DecisionUnavailableError,
    _resolve_laya_url,
)
from astrbot_plugin_game_companion.main import (
    FORCE_MAIN_PROVIDER_SENTINEL,
    GameCompanionPlugin,
)
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager

ROOT = Path(__file__).resolve().parents[1]


class _StubProvider:
    def __init__(self, pid: str, model: str, reply: str = "ok") -> None:
        self._pid = pid
        self._model = model
        self.reply = reply
        self.calls: list[dict[str, object]] = []

    def meta(self) -> SimpleNamespace:
        return SimpleNamespace(id=self._pid, model=self._model, type="openai_chat_completion")

    async def text_chat(
        self,
        *,
        prompt: str = "",
        system_prompt: str = "",
        image_urls: list[str] | None = None,
    ) -> SimpleNamespace:
        self.calls.append(
            {"prompt": prompt, "system_prompt": system_prompt, "image_urls": image_urls}
        )
        return SimpleNamespace(completion_text=self.reply)


def _make_plugin_with_providers(
    providers: dict[str, _StubProvider],
    default_provider: _StubProvider,
    *,
    config: dict | None = None,
    has_native_decision: bool = False,
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.config = config if config is not None else {}
    plugin.manager = RoomManager()
    plugin.blackjack_max_players = 1
    plugin.default_game_provider_id = ""
    plugin.draw_guess_vision_provider_id = ""
    plugin.game_provider_ids = {g: "" for g in SUPPORTED_GAMES}
    plugin.xiangqi_engine = SimpleNamespace(allow_download=True, auto_download=False)
    plugin._settings_lock = asyncio.Lock()

    ctx_kwargs: dict[str, object] = {
        "get_all_providers": lambda: list(providers.values()),
        "get_provider_by_id": lambda pid: providers.get(pid),
        "get_using_provider": lambda _sid: default_provider,
    }
    if has_native_decision:
        ctx_kwargs["decision"] = SimpleNamespace(ask=AsyncMock())
    plugin.context = SimpleNamespace(**ctx_kwargs)
    plugin.decision_client = DecisionClient(
        plugin.context,
        enabled=True,
        adapter="none",
    )
    plugin._apply_game_settings_runtime()
    return plugin


def test_schema_has_per_game_provider_id_and_decision_defaults_to_none() -> None:
    schema_text = (ROOT / "_conf_schema.json").read_text(encoding="utf-8")
    assert '"type": "select"' not in schema_text
    schema = json.loads(schema_text)

    for game_type in SUPPORTED_GAMES:
        items = schema[game_type]["items"]
        assert "provider_id" in items, f"{game_type} missing provider_id in schema"
        assert items["provider_id"]["type"] == "string"
        assert items["provider_id"]["default"] == ""
        assert items["provider_id"]["_special"] == "select_provider"

    assert schema["models"]["items"]["default_provider_id"]["type"] == "string"
    assert schema["models"]["items"]["default_provider_id"]["default"] == ""
    assert schema["models"]["items"]["default_provider_id"]["_special"] == "select_provider"

    dec = schema["decision"]["items"]
    assert dec["adapter"]["default"] == "none"
    assert dec["adapter"]["type"] == "string"
    for opt in ("none", "laya", "jev", "gemini_decision", "astrbot", "auto"):
        assert opt in dec["adapter"]["options"]
    assert dec["api_base"]["default"] == ""
    assert dec["api_key"]["default"] == ""
    assert dec["model"]["default"] == ""


def test_decision_client_none_laya_and_jev_url_and_detection() -> None:
    older_ctx = SimpleNamespace()

    # Default 'none' is strictly disabled even if keys/urls exist
    dc_none = DecisionClient(
        older_ctx,
        adapter="none",
        api_key="lsk_live_secret_123456",
        api_base="https://api.laya.studio/v1/systemone",
    )
    assert dc_none.is_configured() is False
    assert dc_none.active_adapter() == ""

    # Explicit laya & jev direct modes work on AstrBot <4.29 without context.decision
    dc_laya = DecisionClient(older_ctx, adapter="laya", api_key="lsk_live_test_9999")
    assert dc_laya.is_configured() is True
    assert dc_laya.active_adapter() == "laya"
    assert dc_laya.has_astrbot_native_service() is False

    # Keyless self-hosted Laya via local api_base
    dc_laya_local = DecisionClient(
        older_ctx, adapter="laya", api_base="http://127.0.0.1:8000/v1/systemone"
    )
    assert dc_laya_local.is_configured() is True
    assert dc_laya_local.active_adapter() == "laya"

    # Explicit jev mode
    dc_jev = DecisionClient(older_ctx, adapter="jev", api_key="jev_secret_key")
    assert dc_jev.is_configured() is True
    assert dc_jev.active_adapter() == "system_one"

    # Auto mode recognizes lsk_ / laya URL
    dc_auto_laya = DecisionClient(older_ctx, adapter="auto", api_key="lsk_auto_key")
    assert dc_auto_laya.active_adapter() == "laya"

    # Laya URL resolution
    assert _resolve_laya_url("") == DEFAULT_LAYA_URL
    assert _resolve_laya_url("http://127.0.0.1:8000/v1") == "http://127.0.0.1:8000/v1/systemone"
    assert _resolve_laya_url("http://127.0.0.1:8000/v1/decide") == "http://127.0.0.1:8000/v1/decide"
    assert _resolve_laya_url("http://127.0.0.1:8000/custom/") == "http://127.0.0.1:8000/custom"
    with pytest.raises(DecisionUnavailableError):
        _resolve_laya_url("ftp://bad.host/v1")


@pytest.mark.asyncio
async def test_decision_client_laya_direct_http_roundtrip_and_none_raises() -> None:
    received: list[dict[str, object]] = []

    async def handle_laya(request: web.Request) -> web.Response:
        body = await request.json()
        received.append(
            {
                "auth": request.headers.get("Authorization", ""),
                "body": body,
            }
        )
        return web.json_response(
            {
                "answers": {
                    "answer": {
                        "choice": "yes",
                        "probabilities": {"yes": 0.91, "no": 0.09},
                        "confidence": 0.91,
                    }
                }
            }
        )

    app = web.Application()
    app.router.add_post("/v1/systemone", handle_laya)
    async with TestServer(app) as srv:
        url = str(srv.make_url("/v1"))
        client = DecisionClient(
            SimpleNamespace(),
            adapter="laya",
            api_base=url,
            api_key="lsk_secret_token_abcd",
            timeout_seconds=5.0,
        )
        ans = await client.choose(
            "玩家问题是否成立？",
            {"yes": "是", "no": "否"},
            state={"question": "是人类吗"},
        )
        await client.close()

    assert ans.value == "yes"
    assert ans.confidence == pytest.approx(0.91)
    assert len(received) == 1
    assert received[0]["auth"] == "Bearer lsk_secret_token_abcd"
    assert received[0]["body"]["model"] == DEFAULT_LAYA_MODEL

    # adapter='none' raises DecisionUnavailableError immediately
    disabled = DecisionClient(SimpleNamespace(), adapter="none", api_key="lsk_test")
    with pytest.raises(DecisionUnavailableError):
        await disabled.yes_no("是否继续？")


@pytest.mark.asyncio
async def test_per_game_provider_routing_and_main_model_fallback() -> None:
    main_p = _StubProvider("main_chat", "gpt-4o", reply="from-main")
    wolf_p = _StubProvider("deepseek_fast", "deepseek-chat", reply="from-wolf")
    vision_p = _StubProvider("qwen_vl", "qwen2.5-vl", reply="太阳")
    plugin = _make_plugin_with_providers(
        {"main_chat": main_p, "deepseek_fast": wolf_p, "qwen_vl": vision_p},
        default_provider=main_p,
        config={
            "werewolf": {"provider_id": "deepseek_fast"},
            "gomoku": {"provider_id": ""},
            "xiangqi": {"provider_id": "deleted_missing_provider"},
            "draw_guess": {"provider_id": "deepseek_fast", "vision_provider_id": ""},
        },
    )

    # 1. Werewolf uses its dedicated provider override
    room_wolf = SimpleNamespace(game_type="werewolf", session_id="s1")
    out_wolf = await plugin._call_room_model(
        room_wolf, system_prompt="sys", prompt="hi", timeout=10
    )
    assert out_wolf == "from-wolf"
    assert len(wolf_p.calls) == 1
    assert len(main_p.calls) == 0

    # 2. Gomoku has provider_id="" (none) -> uses main chat provider
    room_gomoku = SimpleNamespace(game_type="gomoku", session_id="s1")
    out_gomoku = await plugin._call_room_model(
        room_gomoku, system_prompt="sys", prompt="hi", timeout=10
    )
    assert out_gomoku == "from-main"
    assert len(main_p.calls) == 1

    # 3. Xiangqi points to a deleted provider -> gracefully falls back to main chat provider
    room_xq = SimpleNamespace(game_type="xiangqi", session_id="s1")
    assert plugin._resolve_room_provider(room_xq) is main_p

    # 4. DrawGuess resolves per-game provider when vision_provider_id is blank
    room_dg = SimpleNamespace(game_type="draw_guess", session_id="s1")
    assert plugin._resolve_room_provider(room_dg) is wolf_p


@pytest.mark.asyncio
async def test_admin_settings_snapshot_masks_secret_and_hot_reloads_models_and_decision() -> None:
    main_p = _StubProvider("main_chat", "gpt-4o")
    fast_p = _StubProvider("deepseek_v3", "deepseek-chat")
    plugin = _make_plugin_with_providers(
        {"main_chat": main_p, "deepseek_v3": fast_p},
        default_provider=main_p,
        has_native_decision=False,
    )

    snap0 = plugin._game_settings_snapshot()
    assert len(snap0["available_providers"]) == 2
    assert snap0["available_providers"][1]["label"] == "deepseek_v3（deepseek-chat）"
    assert snap0["decision"]["adapter"] == "none"
    assert snap0["decision"]["api_key_configured"] is False
    assert snap0["decision"]["astrbot_native_supported"] is False
    assert "api_key" not in snap0["decision"]

    # Every one of 36 games exposes provider_id field defaulting to ""
    games_map = {g["game_type"]: g for g in snap0["games"]}
    assert len(games_map) == len(SUPPORTED_GAMES)
    for g in games_map.values():
        f_map = {f["key"]: f for f in g["fields"]}
        assert "provider_id" in f_map
        assert f_map["provider_id"]["type"] == "provider"
        assert f_map["provider_id"]["value"] == ""

    # Save per-game model + direct Laya decision API & Key
    changes = plugin._validated_game_settings(
        {
            "games": {
                "turtle_soup": {"enabled": True, "provider_id": "deepseek_v3"},
                "gomoku": {"enabled": True, "provider_id": ""},
            },
            "decision": {
                "adapter": "laya",
                "api_base": "https://api.laya.studio/v1/systemone",
                "api_key": "lsk_live_supersecret9876",
                "model": "multilingual",
                "timeout_seconds": 8,
                "proxy": "http://127.0.0.1:7890",
            },
        }
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes))
    plugin._apply_game_settings_runtime()

    assert plugin.game_provider_ids["turtle_soup"] == "deepseek_v3"
    assert plugin.game_provider_ids["gomoku"] == ""
    assert plugin.decision_client.adapter == "laya"
    assert plugin.decision_client.active_adapter() == "laya"
    assert plugin.decision_client.api_key == "lsk_live_supersecret9876"
    assert plugin.decision_client.timeout_seconds == 8.0

    # Snapshot masks key and NEVER exposes raw secret
    snap1 = plugin._game_settings_snapshot()
    assert snap1["decision"]["api_key_configured"] is True
    assert snap1["decision"]["api_key_masked"] == "lsk****9876"
    assert "lsk_live_supersecret9876" not in json.dumps(snap1, ensure_ascii=False)

    # Saving decision with blank api_key preserves existing stored key!
    changes2 = plugin._validated_game_settings(
        {"decision": {"adapter": "jev", "api_key": "", "model": "jev-latest"}}
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes2))
    plugin._apply_game_settings_runtime()
    assert plugin.decision_client.adapter == "jev"
    assert plugin.decision_client.active_adapter() == "system_one"
    assert plugin.decision_client.api_key == "lsk_live_supersecret9876"

    # Explicit clear_api_key clears stored key, and switching to 'none' disables decision client
    changes3 = plugin._validated_game_settings(
        {"decision": {"adapter": "none", "clear_api_key": True}}
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes3))
    plugin._apply_game_settings_runtime()
    assert plugin.decision_client.api_key == ""
    assert plugin.decision_client.is_configured() is False

    # Invalid decision URL / adapter / timeout are rejected atomically
    for bad in (
        {"decision": {"adapter": "unknown_engine"}},
        {"decision": {"api_base": "javascript:alert(1)"}},
        {"decision": {"timeout_seconds": 99}},
        {"decision": {"proxy": "ftp://invalid"}},
    ):
        with pytest.raises(ValueError):
            plugin._validated_game_settings(bad)


@pytest.mark.asyncio
async def test_three_tier_global_model_and_force_main_override() -> None:
    main_p = _StubProvider("main_chat", "gpt-4o", reply="from-main")
    global_p = _StubProvider("deepseek_v3", "deepseek-chat", reply="from-global")
    wolf_p = _StubProvider("claude_rp", "claude-3.7-sonnet", reply="from-wolf")
    plugin = _make_plugin_with_providers(
        {"main_chat": main_p, "deepseek_v3": global_p, "claude_rp": wolf_p},
        default_provider=main_p,
        config={
            "models": {"default_provider_id": "deepseek_v3"},
            "werewolf": {"provider_id": "claude_rp"},
            "gomoku": {"provider_id": FORCE_MAIN_PROVIDER_SENTINEL},
            "turtle_soup": {"provider_id": ""},
            "xiangqi": {"provider_id": "deleted_game_provider"},
        },
    )

    # 1. Per-game exact override beats global default
    assert plugin._resolve_room_provider(SimpleNamespace(game_type="werewolf", session_id="s1")) is wolf_p

    # 2. Explicit '__main__' bypasses global default and forces main chat model
    out_gomoku = await plugin._call_room_model(
        SimpleNamespace(game_type="gomoku", session_id="s1"),
        system_prompt="sys",
        prompt="hi",
        timeout=10,
    )
    assert out_gomoku == "from-main"
    assert len(main_p.calls) == 1
    assert len(global_p.calls) == 0

    # 3. Blank per-game provider inherits global default
    out_soup = await plugin._call_room_model(
        SimpleNamespace(game_type="turtle_soup", session_id="s1"),
        system_prompt="sys",
        prompt="hi",
        timeout=10,
    )
    assert out_soup == "from-global"
    assert len(global_p.calls) == 1

    # 4. Missing per-game provider cascades down to global default
    assert plugin._resolve_room_provider(SimpleNamespace(game_type="xiangqi", session_id="s1")) is global_p

    # 5. Missing global default cascades all the way down to main chat model
    plugin.default_game_provider_id = "deleted_global_provider"
    assert plugin._resolve_room_provider(SimpleNamespace(game_type="turtle_soup", session_id="s1")) is main_p

    # 6. Clearing global default causes blank per-game to fall back to main chat model
    plugin.default_game_provider_id = ""
    assert plugin._resolve_room_provider(SimpleNamespace(game_type="turtle_soup", session_id="s1")) is main_p


@pytest.mark.asyncio
async def test_dedicated_models_panel_snapshot_save_and_validation() -> None:
    main_p = _StubProvider("main_chat", "gpt-4o")
    global_p = _StubProvider("deepseek_v3", "deepseek-chat")
    wolf_p = _StubProvider("claude_rp", "claude-3.7-sonnet")
    vl_p = _StubProvider("qwen_vl", "qwen2.5-vl")
    plugin = _make_plugin_with_providers(
        {
            "main_chat": main_p,
            "deepseek_v3": global_p,
            "claude_rp": wolf_p,
            "qwen_vl": vl_p,
        },
        default_provider=main_p,
    )

    snap0 = plugin._game_settings_snapshot()
    assert "models" in snap0
    assert snap0["models"]["default_provider_id"] == ""
    assert snap0["models"]["draw_guess_vision_provider_id"] == ""
    assert snap0["models"]["force_main_value"] == FORCE_MAIN_PROVIDER_SENTINEL
    assert len(snap0["models"]["games"]) == len(SUPPORTED_GAMES)

    # Save via dedicated 'models' payload (as submitted by the new 模型配置 tab)
    changes = plugin._validated_game_settings(
        {
            "models": {
                "default_provider_id": "deepseek_v3",
                "draw_guess_vision_provider_id": "qwen_vl",
                "games": {
                    "werewolf": "claude_rp",
                    "gomoku": FORCE_MAIN_PROVIDER_SENTINEL,
                    "turtle_soup": "",
                },
            }
        }
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes))
    plugin._apply_game_settings_runtime()

    assert plugin.default_game_provider_id == "deepseek_v3"
    assert plugin.draw_guess_vision_provider_id == "qwen_vl"
    assert plugin.game_provider_ids["werewolf"] == "claude_rp"
    assert plugin.game_provider_ids["gomoku"] == FORCE_MAIN_PROVIDER_SENTINEL
    assert plugin.game_provider_ids["turtle_soup"] == ""

    snap1 = plugin._game_settings_snapshot()
    assert snap1["models"]["default_provider_id"] == "deepseek_v3"
    assert snap1["models"]["draw_guess_vision_provider_id"] == "qwen_vl"
    by_gt = {item["game_type"]: item["provider_id"] for item in snap1["models"]["games"]}
    assert by_gt["werewolf"] == "claude_rp"
    assert by_gt["gomoku"] == FORCE_MAIN_PROVIDER_SENTINEL
    assert by_gt["turtle_soup"] == ""

    # Sentinel passed to global default normalizes cleanly to ""
    changes_reset = plugin._validated_game_settings(
        {"models": {"default_provider_id": FORCE_MAIN_PROVIDER_SENTINEL}}
    )
    assert changes_reset["models.default_provider_id"] == ""

    # Reject unknown top-level field, unknown game, or overlong provider ID
    for bad in (
        {"models": {"unknown_key": "x"}},
        {"models": {"games": {"nonexistent_game": "deepseek_v3"}}},
        {"models": {"default_provider_id": "a" * 201}},
        {"models": {"games": {"werewolf": "b" * 201}}},
    ):
        with pytest.raises(ValueError):
            plugin._validated_game_settings(bad)


class _FailingProvider(_StubProvider):
    async def text_chat(
        self,
        *,
        prompt: str = "",
        system_prompt: str = "",
        image_urls: list[str] | None = None,
    ) -> SimpleNamespace:
        raise RuntimeError("401 Unauthorized: invalid token")


@pytest.mark.asyncio
async def test_model_connectivity_test_all_targets_and_secret_masking() -> None:
    main_p = _StubProvider("main_chat", "gpt-4o", reply="OK")
    global_p = _StubProvider("deepseek_v3", "deepseek-chat", reply="OK")
    wolf_p = _StubProvider("claude_rp", "claude-sonnet-4", reply="OK")
    vl_p = _StubProvider("qwen_vl", "qwen2.5-vl", reply="OK")
    bad_p = _FailingProvider("broken_p", "broken-model")

    plugin = _make_plugin_with_providers(
        {
            "main_chat": main_p,
            "deepseek_v3": global_p,
            "claude_rp": wolf_p,
            "qwen_vl": vl_p,
            "broken_p": bad_p,
        },
        default_provider=main_p,
        config={
            "decision": {
                "adapter": "laya",
                "api_key": "lsk_saved_secret_7788",
            }
        },
    )

    # 1. Global model test (specific + none fallback)
    res_global = await plugin._run_model_test({"target": "global", "provider_id": "deepseek_v3"})
    assert res_global["ok"] is True
    assert res_global["provider_id"] == "deepseek_v3"
    assert res_global["latency_ms"] >= 1
    assert len(global_p.calls) == 1

    res_global_none = await plugin._run_model_test({"target": "global", "provider_id": ""})
    assert res_global_none["ok"] is True
    assert res_global_none["provider_id"] == "main_chat"
    assert res_global_none["source"] == "默认对话主模型"

    # 2. Vision model test actually sends a real PNG data URL in image_urls
    res_vis = await plugin._run_model_test(
        {"target": "vision", "provider_id": "qwen_vl", "default_provider_id": "deepseek_v3"}
    )
    assert res_vis["ok"] is True
    assert "视觉识图正常" in res_vis["message"]
    assert len(vl_p.calls) == 1
    assert vl_p.calls[0]["image_urls"] is not None
    assert str(vl_p.calls[0]["image_urls"][0]).startswith("data:image/png;base64,")

    # 3. Per-game tests honor 3-tier priority including __main__ override
    res_wolf = await plugin._run_model_test(
        {
            "target": "game",
            "game_type": "werewolf",
            "provider_id": "claude_rp",
            "default_provider_id": "deepseek_v3",
        }
    )
    assert res_wolf["ok"] is True
    assert res_wolf["provider_id"] == "claude_rp"

    res_gomoku_main = await plugin._run_model_test(
        {
            "target": "game",
            "game_type": "gomoku",
            "provider_id": FORCE_MAIN_PROVIDER_SENTINEL,
            "default_provider_id": "deepseek_v3",
        }
    )
    assert res_gomoku_main["ok"] is True
    assert res_gomoku_main["provider_id"] == "main_chat"
    assert res_gomoku_main["source"] == "强制回退对话主模型"

    res_soup_follow = await plugin._run_model_test(
        {
            "target": "game",
            "game_type": "turtle_soup",
            "provider_id": "",
            "default_provider_id": "deepseek_v3",
        }
    )
    assert res_soup_follow["ok"] is True
    assert res_soup_follow["provider_id"] == "deepseek_v3"
    assert res_soup_follow["source"] == "跟随通用模型"

    # 4. Failing provider & missing provider report clean ok=False diagnostics
    res_fail = await plugin._run_model_test({"target": "global", "provider_id": "broken_p"})
    assert res_fail["ok"] is False
    assert "401 Unauthorized" in res_fail["message"]

    res_missing = await plugin._run_model_test({"target": "global", "provider_id": "does_not_exist"})
    assert res_missing["ok"] is False
    assert "未找到模型" in res_missing["message"]

    # 5. Decision model test: adapter='none' returns skipped=True
    res_dec_none = await plugin._run_model_test({"target": "decision", "decision": {"adapter": "none"}})
    assert res_dec_none["ok"] is False
    assert res_dec_none["skipped"] is True

    # 6. Decision model test: live Laya HTTP roundtrip using saved key when input is blank
    auth_seen: list[str] = []

    async def handle_laya(request: web.Request) -> web.Response:
        auth_seen.append(request.headers.get("Authorization", ""))
        return web.json_response(
            {
                "answers": {
                    "answer": {
                        "choice": "ok",
                        "probabilities": {"ok": 0.99, "fail": 0.01},
                        "confidence": 0.99,
                    }
                }
            }
        )

    app = web.Application()
    app.router.add_post("/v1/systemone", handle_laya)
    async with TestServer(app) as srv:
        res_dec_ok = await plugin._run_model_test(
            {
                "target": "decision",
                "decision": {
                    "adapter": "laya",
                    "api_base": str(srv.make_url("/v1")),
                    "api_key": "",
                    "timeout_seconds": 5,
                },
            }
        )
    assert res_dec_ok["ok"] is True
    assert res_dec_ok["choice"] == "ok"
    assert res_dec_ok["adapter"] == "laya"
    assert auth_seen == ["Bearer lsk_saved_secret_7788"]

    # 7. Decision model failure masks secret key if echoed in error text
    async def handle_laya_err(request: web.Request) -> web.Response:
        return web.Response(status=401, text="bad key lsk_typed_secret_4321 rejected")

    app_err = web.Application()
    app_err.router.add_post("/v1/systemone", handle_laya_err)
    async with TestServer(app_err) as srv_err:
        res_dec_err = await plugin._run_model_test(
            {
                "target": "decision",
                "decision": {
                    "adapter": "laya",
                    "api_base": str(srv_err.make_url("/v1")),
                    "api_key": "lsk_typed_secret_4321",
                    "timeout_seconds": 5,
                },
            }
        )
    assert res_dec_err["ok"] is False
    assert "lsk_typed_secret_4321" not in res_dec_err["message"]

    # 8. Decision model 3-round speed benchmark (cold + warm keep-alive latency)
    bench_calls = 0

    async def handle_laya_bench(request: web.Request) -> web.Response:
        nonlocal bench_calls
        bench_calls += 1
        return web.json_response(
            {
                "answers": {
                    "answer": {
                        "choice": "ok",
                        "probabilities": {"ok": 0.97, "fail": 0.03},
                        "confidence": 0.97,
                    }
                }
            }
        )

    app_bench = web.Application()
    app_bench.router.add_post("/v1/systemone", handle_laya_bench)
    async with TestServer(app_bench) as srv_bench:
        res_bench = await plugin._run_model_test(
            {
                "target": "decision",
                "rounds": 3,
                "decision": {
                    "adapter": "laya",
                    "api_base": str(srv_bench.make_url("/v1")),
                    "api_key": "",
                    "timeout_seconds": 5,
                },
            }
        )
    assert bench_calls == 3
    assert res_bench["ok"] is True
    assert res_bench["benchmark"] is True
    assert res_bench["total_rounds"] == 3
    assert res_bench["success_count"] == 3
    assert len(res_bench["rounds_ms"]) == 3
    assert res_bench["min_ms"] <= res_bench["avg_ms"] <= res_bench["max_ms"]
    assert res_bench["grade"] in {"极速", "流畅", "一般", "较慢"}
    assert "热连接" in res_bench["message"]

    # 9. Invalid target / game_type / rounds rejected
    with pytest.raises(ValueError):
        await plugin._run_model_test({"target": "invalid"})
    with pytest.raises(ValueError):
        await plugin._run_model_test({"target": "game", "game_type": "unknown_game"})
    with pytest.raises(ValueError):
        await plugin._run_model_test({"target": "decision", "rounds": 99})
