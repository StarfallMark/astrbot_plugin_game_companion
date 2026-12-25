from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_config_defaults_match_product_contract() -> None:
    schema = json.loads((ROOT / "_conf_schema.json").read_text(encoding="utf-8"))
    rooms = schema["rooms"]["items"]

    assert rooms["max_group_rooms"]["default"] == 1
    assert rooms["max_private_rooms"]["default"] == 1
    assert rooms["empty_player_timeout_seconds"]["default"] == 60
    assert rooms["idle_timeout_seconds"]["default"] == 300
    server = schema["server"]["items"]
    assert server["cloudflared_path"]["default"] == ""
    assert server["allow_cloudflared_download"]["default"] is True
    assert server["external_base_url"]["default"] == ""
    assert server["lite_ui_mode"]["default"] is False
    assert schema["logging"]["items"]["level"]["default"] == "inherit"
    assert schema["logging"]["items"]["level"]["type"] == "string"
    assert rooms["allow_non_admin_group_creation"]["default"] is False
    assert "默认创建普通房间" in rooms["allow_non_admin_group_creation"]["hint"]
    identity = schema["identity"]["items"]
    assert identity["enable_trusted_browser"]["default"] is False
    assert identity["trusted_browser_ttl_days"]["default"] == 30
    context = schema["context"]["items"]
    assert context["enable_private_qq_game_context"]["default"] is True
    assert context["recent_game_result_ttl_minutes"]["default"] == 30
    assert schema["xiangqi"]["items"]["allow_engine_download"]["default"] is True
    assert schema["xiangqi"]["items"]["auto_download_engine"]["default"] is False
    assert schema["turtle_soup"]["items"]["max_hints"]["default"] == 3
    assert schema["turtle_soup"]["items"]["content_level"]["default"] == "normal"
    assert schema["turtle_soup"]["items"]["max_players"]["default"] == 6
    assert schema["multiplayer"]["items"]["turn_timeout_seconds"]["default"] == 60
    assert (
        schema["multiplayer"]["items"]["swap_request_cooldown_seconds"]["default"] == 30
    )
    assert (
        schema["multiplayer"]["items"]["swap_request_expiry_seconds"]["default"] == 20
    )
    integration = schema["companion_integration"]["items"]
    assert integration["enable_emotional_afterglow"]["default"] is False
    assert integration["enable_proactive_invites"]["default"] is False
    assert integration["proactive_invite_probability_percent"]["default"] == 18
    assert integration["proactive_invite_cooldown_hours"]["default"] == 24
    draw_guess = schema["draw_guess"]["items"]
    assert draw_guess["duration_seconds"]["default"] == 120
    assert draw_guess["max_guesses"]["default"] == 5
    assert draw_guess["vision_provider_id"]["_special"] == "select_provider"
    for game_type in (
        "gomoku",
        "xiangqi",
        "tictactoe",
        "othello",
        "connect4",
        "liars_dice",
        "battleship",
        "mastermind",
        "twenty_questions",
        "fate_roulette",
        "ludo",
        "liars_bar",
        "old_maid",
        "custom_board",
        "truth_or_dare",
        "hanabi",
        "bomb_defusal",
        "boss_raid",
        "coop_minesweeper",
        "codenames_duet",
        "the_mind",
        "laser_chess",
        "azul",
        "chain_reaction",
        "tsuro",
        "peggle",
        "turtle_soup",
        "pig_dice",
        "draw_guess",
        "blackjack",
        "werewolf",
        "avalon",
        "undercover",
        "uno",
        "draw_relay",
        "texas_holdem",
        "chess",
        "go",
        "hive",
        "game_2048",
        "doudizhu",
        "mahjong",
        "splendor",
        "love_letter",
        "da_vinci_code",
        "exploding_kittens",
        "wavelength",
        "micro_mystery",
    ):
        assert schema[game_type]["items"]["enabled"]["default"] is True
    assert schema["go"]["items"]["board_size"]["default"] == "9"
    assert schema["go"]["items"]["board_size"]["type"] == "string"
    assert schema["go"]["items"]["board_size"]["options"] == ["9", "13"]
    assert schema["mahjong"]["items"]["default_players"]["default"] == 2
    assert schema["wavelength"]["items"]["target_score"]["default"] == 10
    assert schema["micro_mystery"]["items"]["ai_interrogation"]["default"] is True
    assert schema["werewolf"]["items"]["default_preset"]["default"] == "6p_fast"
    assert schema["werewolf"]["items"]["default_preset"]["type"] == "string"
    assert schema["werewolf"]["items"]["default_preset"]["options"] == [
        "6p_fast",
        "9p_std",
    ]
    assert schema["werewolf"]["items"]["ai_speech_mode"]["default"] == "llm"
    assert schema["werewolf"]["items"]["ai_speech_mode"]["options"] == ["llm", "rule"]
    assert schema["undercover"]["items"]["ai_speech_mode"]["default"] == "llm"
    assert schema["undercover"]["items"]["ai_speech_mode"]["options"] == ["llm", "rule"]
    assert schema["uno"]["items"]["stack_draw"]["default"] is True
    assert schema["texas_holdem"]["items"]["starting_chips"]["default"] == 1000
    assert schema["texas_holdem"]["items"]["max_hands"]["default"] == 8
    assert schema["pig_dice"]["items"]["target_score"]["default"] == 50
    assert schema["blackjack"]["items"]["max_players"]["default"] == 1
    assert schema["liars_dice"]["items"]["starting_dice"]["default"] == 5
    assert schema["liars_dice"]["items"]["ones_wild"]["default"] is True
    assert schema["twenty_questions"]["items"]["max_questions"]["default"] == 20
    assert schema["twenty_questions"]["items"]["max_hints"]["default"] == 3
    assert schema["fate_roulette"]["items"]["starting_hp"]["default"] == 4
    assert schema["ludo"]["items"]["planes_per_side"]["default"] == 2
    assert schema["truth_or_dare"]["items"]["default_tier"]["default"] == "chill"
    assert schema["truth_or_dare"]["items"]["group_max_tier"]["default"] == "fun"
    assert schema["truth_or_dare"]["items"]["group_max_tier"]["type"] == "string"
    assert schema["truth_or_dare"]["items"]["group_max_tier"]["options"] == [
        "chill",
        "fun",
        "sweet",
        "custom",
    ]
    assert (
        schema["custom_board"]["items"]["allow_group_custom_edit"]["default"] is False
    )
    assert schema["bomb_defusal"]["items"]["time_limit_seconds"]["default"] == 300
    assert schema["codenames_duet"]["items"]["max_turns"]["default"] == 9
    assert schema["the_mind"]["items"]["max_level"]["default"] == 6
    assert schema["peggle"]["items"]["default_board"]["default"] == "random"
    assert schema["peggle"]["items"]["default_board"]["type"] == "string"
    assert schema["peggle"]["items"]["default_board"]["options"] == [
        "random",
        "star_sanctuary",
        "jade_rings",
        "neon_galaxy",
    ]
    assert schema["peggle"]["items"]["shots_per_side"]["default"] == 10
    models = schema["models"]["items"]
    assert models["default_provider_id"]["type"] == "string"
    assert models["default_provider_id"]["default"] == ""
    assert models["default_provider_id"]["_special"] == "select_provider"
    decision = schema["decision"]["items"]
    assert decision["enabled"]["default"] is True
    assert decision["adapter"]["default"] == "none"
    assert decision["adapter"]["type"] == "string"
    assert decision["adapter"]["options"] == [
        "none",
        "laya",
        "jev",
        "gemini_decision",
        "astrbot",
        "auto",
    ]
    assert decision["provider_id"]["default"] == ""
    assert decision["api_base"]["default"] == ""
    assert decision["api_key"]["default"] == ""
    assert decision["model"]["default"] == ""
    assert decision["timeout_seconds"]["default"] == 6
    assert decision["proxy"]["default"] == ""
    # Guard against unsupported AstrBot schema field type "select"
    for section in schema.values():
        assert section.get("type") != "select"
        for field in (section.get("items") or {}).values():
            assert field.get("type") != "select"


def test_metadata_registers_default_management_page() -> None:
    metadata = yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))

    assert metadata["astrbot_version"] == ">=4.24.2"
    assert metadata["repo"] == (
        "https://github.com/StarfallMark/astrbot_plugin_game_companion"
    )
    # Scheme A: omit `pages`/`views` declarations in metadata.yaml so AstrBot
    # >=4.30 ViewSpec (^[a-zA-Z0-9_-]+$) never rejects the plugin, while both
    # 4.24-4.29 (incl. 4.28.2) and 4.30.x auto-discover pages/游戏管理台/index.html.
    declared_views = metadata.get("views", metadata.get("pages", []))
    assert declared_views == []
    assert (ROOT / "pages" / "游戏管理台" / "index.html").is_file()
    # AstrBot >=4.30 resolve_market_category requires lowercase ASCII slug
    assert metadata.get("category") == "entertainment"
    assert re.fullmatch(r"[a-z0-9][a-z0-9_]*", str(metadata.get("category", "")))
    assert metadata["version"] == "0.20.1"

    # Forward-compat guard: manager.js accepts both AstrBotPluginView (4.30+)
    # and AstrBotPluginPage (4.24-4.29), and main.py avoids bare request.args.
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    assert "AstrBotPluginView" in admin_js and "AstrBotPluginPage" in admin_js
    main_src = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "request.args" not in main_src


def test_frontends_do_not_use_external_cdn_or_inline_scripts() -> None:
    for page in (
        ROOT / "web" / "index.html",
        ROOT / "pages" / "游戏管理台" / "index.html",
    ):
        content = page.read_text(encoding="utf-8")
        assert "https://" not in content
        assert "<script>" not in content


def test_mobile_room_can_resume_its_prebound_player_identity() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert 'new URLSearchParams(window.location.search).get("visitor_token")' in script
    assert "async def mobile_create_room" in source
    assert 'session_id = f"mobile:{normalized_user}"' in source


def test_trusted_browser_controls_are_registered_without_exposing_cookie() -> None:
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    server = (ROOT / "server.py").read_text(encoding="utf-8")

    assert 'id="rememberIdentity"' in page
    assert 'id="forgetIdentity"' in page
    assert 'request("POST", "identity/forget"' in script
    assert 'httponly=True' in server
    assert 'secure=True' in server


def test_player_move_is_rendered_before_waiting_for_bot_response() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")

    optimistic_render = script.index(
        'pendingMove = { kind: "gomoku", row, column, color: room.game.human_color };'
    )
    move_request = script.index(
        'await request("POST", "move", { visitor_token: visitorToken, row, column })',
        optimistic_render,
    )

    assert optimistic_render < move_request
    assert "pendingMove = null;" in script[move_request:]


def test_xiangqi_webui_uses_server_legal_moves_without_game_switcher() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")

    assert "room.game.legal_moves" in script
    assert 'room.game_type === "xiangqi"' in script
    assert "from_row" in script and "to_column" in script
    assert "switch_game" not in script
    assert "切换游戏" not in page


def test_tictactoe_webui_has_three_by_three_board_and_optimistic_move() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    style = (ROOT / "web" / "app.css").read_text(encoding="utf-8")

    assert 'room?.game_type === "tictactoe"' in script
    assert '[["human_x", "我执 X"], ["human_o", "我执 O"]' in script
    optimistic = script.index(
        'pendingMove = { kind: "tictactoe", row, column, mark: room.game.human_mark };'
    )
    request = script.index(
        'await request("POST", "move", { visitor_token: visitorToken, row, column })',
        optimistic,
    )
    assert optimistic < request
    assert "function drawTicTacToe()" in script
    assert ".board-stage.tictactoe" in style


def test_othello_webui_has_eight_by_eight_board_and_legal_move_feedback() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    style = (ROOT / "web" / "app.css").read_text(encoding="utf-8")

    assert 'room?.game_type === "othello"' in script
    assert '["human_black", "我执黑"], ["bot_black", "我执白"]' in script
    assert "function drawOthello()" in script
    assert "room.game.legal_moves" in script
    assert 'pendingMove = { kind: "othello", row, column, color: room.game.human_color };' in script
    assert ".board-stage.othello" in style


def test_management_page_can_switch_games_and_install_engine() -> None:
    script = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    page = (ROOT / "pages" / "游戏管理台" / "index.html").read_text(encoding="utf-8")

    assert 'action: "switch_game"' in script
    assert '["tictactoe", "井字棋"]' in script
    assert '["othello", "黑白棋"]' in script
    assert '["turtle_soup", "海龟汤"]' in script
    assert "confirm_abandon: active" in script
    assert 'endpoint("POST", "xiangqi/install")' in script
    assert "window.confirm" not in script
    assert 'id="confirmDialog"' in page
    assert "confirmAction" in script
    assert 'endpoint("GET", "settings")' in script
    assert 'endpoint("POST", "settings/update"' in script
    assert 'id="gameSettingsGrid"' in page
    assert 'data-panel="settings"' in page
    assert 'data-panel="models"' in page
    assert 'id="modelsPanel"' in page
    assert 'id="defaultGameProvider"' in page
    assert 'id="drawGuessVisionProvider"' in page
    assert 'id="gameModelsGrid"' in page
    assert 'id="saveModelsAction"' in page
    assert 'id="jumpToModelsAction"' in page
    assert 'id="testGlobalModelBtn"' in page
    assert 'id="testVisionModelBtn"' in page
    assert 'id="testDecisionModelBtn"' in page
    assert 'id="benchmarkDecisionModelBtn"' in page
    assert 'endpoint("POST", "models/test"' in script


def test_webui_uses_one_room_chat_composer_for_turtle_soup_and_controls() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    styles = (ROOT / "web" / "app.css").read_text(encoding="utf-8")

    assert 'id="soupStage"' in page
    assert 'id="soupActionDock"' in page
    assert 'id="soupPlayInput"' in page
    assert 'id="soupAskBtn"' in page
    assert 'id="soupGuessBtn"' in page
    assert 'id="soupHintBtn"' in page
    assert 'id="soupGiveUpBtn"' in page
    assert 'id="soupModeSwitch"' in page
    assert 'id="chatComposer"' in page
    assert 'id="chatInput"' in page
    assert 'id="chatModeBar"' in page
    assert 'id="chatModeToggle"' in page
    assert 'id="chatMentionBtn"' in page
    assert 'id="soupSolution"' in page
    assert 'request("POST", "chat"' in script
    assert 'request("POST", "chat/mode"' in script
    assert "async_reply: true" in script
    assert "message-quote" in script
    assert ".message-quote" in styles
    assert 'request("POST", `soup/${actionPath}`' in script
    assert '["turtle_soup", "pig_dice", "draw_guess", "blackjack"].includes(room.game_type)' in script
    assert ".side-choice[hidden] { display: none; }" in styles
    assert 'chatInput.value = "";' in script
    assert "function submitChat" in script
    assert "switch_game" not in script
    assert "切换游戏" not in page
    assert 'request("POST", "seat/swap/request"' in script
    assert 'id="messages"' in page


def test_room_expiry_does_not_stop_the_shared_access_channel() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert "_stop_idle_access" not in source
    assert "self._schedule_tunnel_recovery()" in source


def test_natural_language_rematch_is_routed_to_the_existing_room() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert 'action == "rematch"' in source
    assert "request_rematch" in source
    assert "全部由用户进入 WebUI 后完成" in source


def test_room_creation_tool_exposes_explicit_admin_room_mode() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert "admin_room(boolean)" in source
    assert "_admin_room_requested" in source
    assert "只有游戏管理员可以创建管理员房间" in source


def test_pig_dice_webui_and_qq_menu_are_registered() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    manager = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")

    assert '@filter.command_group("game")' in source
    assert '@game_commands.command("游戏菜单"' in source
    assert '"贪心骰子": "pig_dice"' in source
    assert 'id="diceStage"' in page
    assert 'request("POST", "dice/action"' in script
    assert '["pig_dice", "贪心骰子"]' in manager


def test_draw_guess_webui_and_visual_endpoint_are_registered() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    server = (ROOT / "server.py").read_text(encoding="utf-8")
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    manager = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")

    assert '"你画我猜": "draw_guess"' in source
    assert 'id="drawCanvas"' in page
    assert 'request("POST", "draw/strokes"' in script
    assert 'request("POST", "draw/guess"' in script
    assert '"/api/room/{access_token}/draw/guess"' in server
    assert '["draw_guess", "你画我猜"]' in manager


def test_blackjack_webui_endpoint_and_management_registration() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    server = (ROOT / "server.py").read_text(encoding="utf-8")
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    manager = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")

    assert '"二十一点": "blackjack"' in source
    assert '"/api/room/{access_token}/blackjack/action"' in server
    assert 'id="blackjackStage"' in page
    assert 'request("POST", "blackjack/action"' in script
    assert '["blackjack", "二十一点"]' in manager


def test_draw_guess_queues_local_changes_without_accepting_stale_polling_state() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")

    assert "let drawSyncPromise = null;" in script
    assert "let drawDirty = false;" in script
    assert "&& !drawDirty" in script
    assert "if (drawSyncPromise) return drawSyncPromise;" in script
    assert "while (drawDirty)" in script
    assert "drawDirty = true;" in script
    assert "if (!(await syncDrawing())) return;" in script


def test_fast_game_replies_do_not_pollute_normal_conversation_history() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert "_sync_conversation_pair" not in source
    assert "add_message_pair" not in source
    assert "record_shared_experience" in source
    assert "submit_room_chat" in source
    assert "WebUI 的房间中与用户聊天" in source
    assert "_memory_context_for_visitor" in source


def test_tictactoe_is_available_to_natural_language_tools() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert '"井字棋": "tictactoe"' in source
    assert '"圈叉棋": "tictactoe"' in source
    assert '"tictactoe": "井字棋"' in source


def test_othello_is_available_to_natural_language_tools() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert '"黑白棋": "othello"' in source
    assert '"奥赛罗": "othello"' in source
    assert '"othello": "黑白棋"' in source


def test_room_link_is_delivered_outside_model_rewrite_with_fallback() -> None:
    source = (ROOT / "main.py").read_text(encoding="utf-8")

    assert "link_delivered = await self._deliver_room_link" in source
    assert '"room_url": "" if link_delivered else url' in source
    assert 'MessageChain([Plain("\\n".join(lines))])' in source
    assert "将交由模型回复回退" in source


def test_browser_reports_departure_with_heartbeat_fallback() -> None:
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    manager = (ROOT / "room_manager.py").read_text(encoding="utf-8")

    assert 'window.addEventListener("pagehide"' in script
    assert "window.navigator.sendBeacon" in script
    assert 'endpoint("leave")' in script
    assert "FINISHED_PLAYER_LEAVE_GRACE_SECONDS = 8" in manager
    assert "FINISHED_PLAYER_HEARTBEAT_TIMEOUT_SECONDS = 60" in manager


def test_marketplace_compliance_logger_context_injection_and_metadata() -> None:
    """Guard against recurring AstrBot Cloud marketplace review rejections."""
    import ast

    from astrbot.core.star.updater import _PluginUpdater

    py_files = sorted(ROOT.glob("*.py"))
    assert py_files
    for py_path in py_files:
        src = py_path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=py_path.name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name != "logging", (
                        f"{py_path.name}:{node.lineno} must not import builtin logging"
                    )
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                assert mod != "logging" and not mod.startswith("logging."), (
                    f"{py_path.name}:{node.lineno} must not import from builtin logging"
                )
                assert mod != "astrbot.core.log", (
                    f"{py_path.name}:{node.lineno} must not import LogManager directly"
                )
        assert "getLogger(" not in src, f"{py_path.name} must not call getLogger()"

    main_src = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "@register(" not in main_src
    assert "req.system_prompt =" not in main_src
    assert "extra_user_content_parts" in main_src
    assert "mark_as_temp" in main_src

    metadata = yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))
    _PluginUpdater.validate_plugin_metadata(metadata, "metadata.yaml")
    assert isinstance(metadata.get("short_desc"), str) and metadata["short_desc"].strip()
    reqs = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "aiohttp" in reqs and "pillow" in reqs and "py7zr" in reqs


def test_pr8_and_pr9_frontend_contracts_are_csp_safe() -> None:
    index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    app_css = (ROOT / "web" / "app.css").read_text(encoding="utf-8")
    admin_html = (ROOT / "pages" / "游戏管理台" / "index.html").read_text(encoding="utf-8")
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")

    # PR #8 tray, animations, Xiangqi/Blackjack drag & zero .style.left/top ghost
    assert 'id="gomokuTray"' in index_html
    assert 'data-piece-color="human"' in index_html
    assert 'data-piece-color="bot"' in index_html
    assert "submitGomokuDrag" in app_js
    assert "gomokuDropAnimations" in app_js
    assert "beginXiangqiDrag" in app_js
    assert "drop-ready" in app_js
    assert "gomokuDrag.ghost" not in app_js
    assert ".style.left" not in app_js.split("function beginGomokuDrag")[1].split("function moveGomoku")[0]
    assert ".style.top" not in app_js.split("function beginGomokuDrag")[1].split("function moveGomoku")[0]
    assert ".message.bot.commentary .message-content" in app_css
    assert ".piece-tray" in app_css

    # PR #9 admin UI accepts non-numeric platform user IDs & masks them
    assert 'pattern="[A-Za-z0-9_.@-]{1,64}"' in admin_html
    assert 'id="assignQq"' in admin_html
    assign_line = next(line for line in admin_html.splitlines() if 'id="assignQq"' in line)
    assert 'inputmode="numeric"' not in assign_line
    assert "function isValidPlatformUserId" in admin_js
