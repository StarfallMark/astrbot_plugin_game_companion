from __future__ import annotations

import asyncio
import inspect
import json
import mimetypes
import re
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from aiohttp import web
from astrbot.api import logger

from .bot_guest import (
    BotSessionRecord,
    build_agent_guide_payload,
    build_bot_skill_markdown,
    build_bot_state_payload,
    build_invite_prompt,
    dispatch_bot_action,
    game_label,
)
from .guest_bot_runner import LocalGuestBotRunner
from .models import GameRoom, Visitor
from .room_manager import (
    V13_ALL_GAMES,
    V13_DUEL_GAMES,
    V15_ALL_GAMES,
    V15_DUEL_GAMES,
    V20_ALL_GAMES,
    V20_DUEL_GAMES,
    RoomManager,
)


class GameRoomServer:
    """Serve the mobile game UI without sharing AstrBot's dashboard port."""

    REQUIRED_ASSETS = {"index.html", "app.css", "app.js", "lucide.min.js"}
    ASSETS = REQUIRED_ASSETS | {
        "games_v4.js",
        "features_v4.js",
        "v4.css",
        "games_v5.js",
        "v5.css",
        "games_v7.js",
        "v7.css",
        "games_v9.js",
        "v9.css",
        "games_v10.js",
        "v10.css",
        "games_v13_a.js",
        "games_v13_b.js",
        "v13_a.css",
        "v13_b.css",
        "games_v15_a.js",
        "games_v15_b.js",
        "games_v15_c.js",
        "v15_a.css",
        "v15_b.css",
        "v15_c.css",
        "games_v20_board1.js",
        "v20_board1.css",
        "games_v20_board2.js",
        "v20_board2.css",
        "games_v20_duel1.js",
        "v20_duel1.css",
        "games_v20_duel2.js",
        "v20_duel2.css",
        "games_v20_card1.js",
        "v20_card1.css",
        "games_v20_card2.js",
        "v20_card2.css",
        "games_v20_arcade1.js",
        "v20_arcade1.css",
        "games_v20_arcade2.js",
        "v20_arcade2.css",
        "games_v20_puzzle.js",
        "v20_puzzle.css",
        "games_v20_party.js",
        "v20_party.css",
        "starlight_sky.js",
        "starlight.css",
        "guest_bots.js",
        "guest_bots.css",
    }
    TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{24,80}")
    TRUSTED_BROWSER_COOKIE = "game_companion_device"

    def __init__(
        self,
        plugin: Any,
        manager: RoomManager,
        *,
        host: str,
        port: int,
        web_root: Path,
        providers_fn: Any = None,
        personas_fn: Any = None,
        spawn_local_bot_fn: Any = None,
        stop_local_bot_fn: Any = None,
        host_reply_guest_chat_fn: Any = None,
    ) -> None:
        self.plugin = plugin
        self.manager = manager
        self.host = str(host or "127.0.0.1").strip() or "127.0.0.1"
        self.requested_port = max(1, min(int(port), 65535))
        self.port = self.requested_port
        self.web_root = Path(web_root)
        self._providers_fn = providers_fn
        self._personas_fn = personas_fn
        self._spawn_local_bot_fn = spawn_local_bot_fn
        self._stop_local_bot_fn = stop_local_bot_fn
        self._host_reply_guest_chat_fn = host_reply_guest_chat_fn
        self._fallback_local_runners: dict[tuple[str, str], LocalGuestBotRunner] = {}
        self._runner: web.AppRunner | None = None
        self._site: web.BaseSite | None = None

    @property
    def running(self) -> bool:
        return self._runner is not None and self._site is not None

    @property
    def local_base_url(self) -> str:
        host = "127.0.0.1" if self.host in {"0.0.0.0", "::", "[::]"} else self.host
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        return f"http://{host}:{self.port}"

    async def start(self) -> None:
        """Start on the configured port or one of the next ten ports."""
        if self.running:
            return
        missing = [
            name for name in self.REQUIRED_ASSETS if not (self.web_root / name).is_file()
        ]
        if missing:
            raise RuntimeError("游戏页面静态资源不完整：" + "、".join(sorted(missing)))
        app = self._build_app()
        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        last_error: OSError | None = None
        for candidate in range(
            self.requested_port, min(65535, self.requested_port + 10) + 1
        ):
            site = web.TCPSite(self._runner, self.host, candidate)
            try:
                await site.start()
            except OSError as exc:
                last_error = exc
                continue
            self._site = site
            self.port = candidate
            return
        await self.stop()
        raise RuntimeError(
            f"无法监听游戏端口 {self.requested_port}-{min(65535, self.requested_port + 10)}：{last_error}"
        )

    def _build_app(self) -> web.Application:
        """Build the room application for the real server and isolated tests."""
        app = web.Application(
            # A 384 KiB image expands to slightly over 512 KiB once base64 and
            # the JSON envelope are included. Raw image validation remains
            # capped in the plugin before it reaches the visual provider.
            client_max_size=768 * 1024,
            middlewares=[self._error_middleware],
        )
        app.router.add_get("/", self._serve_index)
        app.router.add_get("/room/{access_token}", self._serve_index)
        app.router.add_get("/assets/{name}", self._serve_asset)
        app.router.add_get("/health", self._health)
        app.router.add_post("/api/room/{access_token}/join", self._join)
        app.router.add_get("/api/room/{access_token}/state", self._state)
        app.router.add_post(
            "/api/room/{access_token}/identity/forget", self._forget_identity
        )
        app.router.add_post("/api/room/{access_token}/claim", self._claim)
        app.router.add_post("/api/room/{access_token}/start", self._start_game)
        app.router.add_post(
            "/api/room/{access_token}/switch-side", self._switch_side
        )
        app.router.add_post("/api/room/{access_token}/move", self._move)
        app.router.add_post("/api/room/{access_token}/dice/action", self._dice_action)
        app.router.add_post(
            "/api/room/{access_token}/blackjack/action", self._blackjack_action
        )
        app.router.add_post(
            "/api/room/{access_token}/liars_dice/action", self._liars_dice_action
        )
        app.router.add_post(
            "/api/room/{access_token}/battleship/setup", self._battleship_setup
        )
        app.router.add_post(
            "/api/room/{access_token}/battleship/fire", self._battleship_fire
        )
        app.router.add_post(
            "/api/room/{access_token}/connect4/move", self._connect4_move
        )
        app.router.add_post(
            "/api/room/{access_token}/mastermind/action", self._mastermind_action
        )
        app.router.add_post(
            "/api/room/{access_token}/twenty_questions/ask",
            self._twenty_questions_ask,
        )
        app.router.add_post(
            "/api/room/{access_token}/twenty_questions/hint",
            self._twenty_questions_hint,
        )
        app.router.add_post(
            "/api/room/{access_token}/twenty_questions/verdict",
            self._twenty_questions_verdict,
        )
        app.router.add_post(
            "/api/room/{access_token}/twenty_questions/mode",
            self._twenty_questions_mode,
        )
        app.router.add_post(
            "/api/room/{access_token}/twenty_questions/give_up",
            self._twenty_questions_give_up,
        )
        app.router.add_post(
            "/api/room/{access_token}/fate_roulette/action",
            self._fate_roulette_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/ludo/action",
            self._ludo_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/liars_bar/action",
            self._liars_bar_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/old_maid/action",
            self._old_maid_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/custom_board/action",
            self._custom_board_action,
        )
        app.router.add_get(
            "/api/room/{access_token}/custom_board/templates",
            self._custom_board_templates_get,
        )
        app.router.add_post(
            "/api/room/{access_token}/custom_board/templates",
            self._custom_board_templates_post,
        )
        app.router.add_post(
            "/api/room/{access_token}/truth_or_dare/action",
            self._truth_or_dare_action,
        )
        app.router.add_get(
            "/api/room/{access_token}/truth_or_dare/decks",
            self._truth_or_dare_decks_get,
        )
        app.router.add_post(
            "/api/room/{access_token}/truth_or_dare/decks",
            self._truth_or_dare_decks_post,
        )
        app.router.add_post(
            "/api/room/{access_token}/hanabi/action",
            self._hanabi_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/bomb_defusal/action",
            self._bomb_defusal_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/boss_raid/action",
            self._boss_raid_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/coop_minesweeper/action",
            self._coop_minesweeper_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/codenames_duet/action",
            self._codenames_duet_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/the_mind/action",
            self._the_mind_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/laser_chess/action",
            self._laser_chess_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/azul/action",
            self._azul_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/chain_reaction/action",
            self._chain_reaction_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/tsuro/action",
            self._tsuro_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/peggle/action",
            self._peggle_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/werewolf/action",
            self._werewolf_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/avalon/action",
            self._avalon_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/undercover/action",
            self._undercover_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/uno/action",
            self._uno_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/draw_relay/action",
            self._draw_relay_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/texas_holdem/action",
            self._texas_holdem_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/v13/action",
            self._v13_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/v15/action",
            self._v15_action,
        )
        app.router.add_post(
            "/api/room/{access_token}/v20/action",
            self._v20_action,
        )
        app.router.add_get("/api/room/{access_token}/profile", self._profile)
        app.router.add_post(
            "/api/room/{access_token}/draw/strokes", self._draw_strokes
        )
        app.router.add_post(
            "/api/room/{access_token}/draw/guess", self._draw_guess
        )
        app.router.add_post(
            "/api/room/{access_token}/soup/question", self._soup_question
        )
        app.router.add_post("/api/room/{access_token}/soup/answer", self._soup_answer)
        app.router.add_post("/api/room/{access_token}/soup/hint", self._soup_hint)
        app.router.add_post("/api/room/{access_token}/soup/reverse", self._soup_reverse)
        app.router.add_post("/api/room/{access_token}/soup/correct", self._soup_correct)
        app.router.add_post("/api/room/{access_token}/soup/give_up", self._soup_give_up)
        app.router.add_post("/api/room/{access_token}/soup/mode", self._soup_mode)
        app.router.add_post(
            "/api/room/{access_token}/seat/swap/request", self._seat_swap_request
        )
        app.router.add_post(
            "/api/room/{access_token}/seat/swap/respond", self._seat_swap_respond
        )
        app.router.add_post(
            "/api/room/{access_token}/seat/leave", self._seat_leave
        )
        app.router.add_post("/api/room/{access_token}/rematch", self._rematch)
        app.router.add_post("/api/room/{access_token}/chat", self._chat)
        app.router.add_post("/api/room/{access_token}/chat/mode", self._chat_mode)
        app.router.add_post("/api/room/{access_token}/leave", self._leave)
        # Room Guest-Bot management endpoints
        app.router.add_get(
            "/api/room/{access_token}/bots/options", self._bots_options
        )
        app.router.add_post(
            "/api/room/{access_token}/bots/invite", self._bots_invite
        )
        app.router.add_post(
            "/api/room/{access_token}/bots/local/add", self._bots_local_add
        )
        app.router.add_post(
            "/api/room/{access_token}/bots/remove", self._bots_remove
        )
        # External Bot Open Protocol endpoints
        app.router.add_get("/api/bot/skill.md", self._ext_bot_skill_md)
        app.router.add_post("/api/bot/join", self._ext_bot_join)
        app.router.add_get("/api/bot/{bot_token}/state", self._ext_bot_state)
        app.router.add_post("/api/bot/{bot_token}/act", self._ext_bot_act)
        app.router.add_post("/api/bot/{bot_token}/chat", self._ext_bot_chat)
        app.router.add_post("/api/bot/{bot_token}/leave", self._ext_bot_leave)
        app.router.add_get("/api/bot/{bot_token}/guide", self._ext_bot_guide)
        return app

    async def stop(self) -> None:
        """Stop only the server instance owned by this plugin."""
        for runner in list(self._fallback_local_runners.values()):
            try:
                await runner.astop()
            except Exception:
                pass
        self._fallback_local_runners.clear()
        site, runner = self._site, self._runner
        self._site = None
        self._runner = None
        if site is not None:
            await site.stop()
        if runner is not None:
            await runner.cleanup()

    async def _serve_index(self, request: web.Request) -> web.StreamResponse:
        return self._serve_static_file(
            request,
            self.web_root / "index.html",
            "text/html; charset=utf-8",
        )

    async def _serve_asset(self, request: web.Request) -> web.StreamResponse:
        name = str(request.match_info.get("name") or "")
        if name not in self.ASSETS - {"index.html"}:
            raise web.HTTPNotFound()
        path = self.web_root / name
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        return self._serve_static_file(request, path, content_type)

    def _serve_static_file(
        self, request: web.Request, path: Path, content_type: str
    ) -> web.StreamResponse:
        try:
            stat_result = path.stat()
        except OSError:
            raise web.HTTPNotFound() from None
        etag = f'"{stat_result.st_mtime_ns:x}-{stat_result.st_size:x}"'
        headers = self._headers(content_type)
        headers["Cache-Control"] = "no-cache"
        headers["ETag"] = etag
        if self._etag_matches(request.headers.get("If-None-Match", ""), etag):
            return web.Response(status=304, headers=headers)
        return web.FileResponse(path, headers=headers)

    @staticmethod
    def _etag_matches(header_value: str, etag: str) -> bool:
        raw = str(header_value or "").strip()
        if not raw:
            return False
        if raw == "*":
            return True
        target = etag.removeprefix("W/").strip()
        for part in raw.split(","):
            candidate = part.strip()
            if not candidate:
                continue
            if candidate == "*" or candidate.removeprefix("W/").strip() == target:
                return True
        return False

    async def _health(self, _request: web.Request) -> web.Response:
        return web.json_response(
            {
                "status": "ok",
                "ok": True,
                "ts": round(time.time(), 3),
                "plugin": "astrbot_plugin_game_companion",
                "rooms": len(self.manager.rooms),
            },
            headers=self._headers("application/json"),
        )

    async def _join(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        trusted_identity = await self._resolve_trusted_identity(request)
        visitor = await self.manager.join(
            room,
            str(payload.get("visitor_token") or ""),
            trusted_identity=trusted_identity,
        )
        return await self._identity_response(
            request,
            room,
            visitor,
            {
                "visitor_token": visitor.token,
            },
            remember=payload.get("remember_identity") is True,
            trusted_identity=trusted_identity,
        )

    async def _state(self, request: web.Request) -> web.Response:
        room = self._room(request)
        visitor_token = str(request.query.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        return await self._identity_response(
            request,
            room,
            visitor,
            {},
            remember=str(request.query.get("remember_identity") or "") == "1",
        )

    async def _forget_identity(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.heartbeat(room, visitor_token)
        raw_token = str(request.cookies.get(self.TRUSTED_BROWSER_COOKIE) or "")
        store = getattr(self.plugin, "trusted_identity_store", None)
        if store is not None and raw_token:
            await store.revoke_token(raw_token)
        snapshot = self._room_snapshot(room, visitor_token)
        snapshot.update(self._trusted_browser_snapshot(active=False, expires_at=0))
        response = self._response({"room": snapshot, "forgotten": True})
        response.del_cookie(
            self.TRUSTED_BROWSER_COOKIE,
            path=self._trusted_cookie_path(),
        )
        return response

    async def _claim(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.require_visitor_identity(room, visitor_token)
        raw_options = payload.get("options")
        start_options: dict[str, Any] = (
            dict(raw_options) if isinstance(raw_options, dict) else {}
        )
        for key, value in payload.items():
            if key not in {"visitor_token", "options"} and key not in start_options:
                start_options[key] = value
        is_v13_or_v15 = (
            room.game_type in V13_ALL_GAMES
            or room.game_type in V15_ALL_GAMES
            or room.game_type in V20_ALL_GAMES
        )
        has_start_intent = any(
            key in payload
            for key in (
                "side",
                "options",
                "board_size",
                "mode",
                "max_moves",
                "max_drops",
                "track_id",
                "target_length",
                "puzzle_id",
            )
        )
        auto_start: bool | None = (
            False
            if (
                room.game_type in V13_DUEL_GAMES
                or room.game_type in V15_DUEL_GAMES
                or room.game_type in V20_DUEL_GAMES
            )
            and not has_start_intent
            else None
        )
        await self.manager.claim_and_start(
            room,
            visitor_token,
            str(payload.get("side") or ("" if is_v13_or_v15 else "human_black")),
            board_id=str(payload.get("board_id") or ""),
            options=start_options or None,
            auto_start=auto_start,
        )
        return self._response(
            {"room": self._room_snapshot(room, visitor_token)}
        )

    async def _start_game(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.require_visitor_identity(room, visitor_token)
        raw_options = payload.get("options")
        start_options: dict[str, Any] = (
            dict(raw_options) if isinstance(raw_options, dict) else {}
        )
        for key, value in payload.items():
            if key not in {"visitor_token", "options"} and key not in start_options:
                start_options[key] = value
        default_side = (
            ""
            if (
                room.game_type in V13_ALL_GAMES
                or room.game_type in V15_ALL_GAMES
                or room.game_type in V20_ALL_GAMES
            )
            else "human_black"
        )
        await self.manager.start_game(
            room,
            visitor_token,
            str(payload.get("side") or default_side),
            board_id=str(payload.get("board_id") or ""),
            options=start_options,
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _switch_side(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.require_visitor_identity(room, visitor_token)
        result = await self.manager.switch_opening_side(
            room,
            visitor_token,
            str(payload.get("side") or ""),
        )
        return self._response(
            {**result, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _move(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.player_move(
            room,
            visitor_token,
            row=int(payload.get("row", -1)),
            column=int(payload.get("column", -1)),
            from_row=int(payload.get("from_row", -1)),
            from_column=int(payload.get("from_column", -1)),
            to_row=int(payload.get("to_row", -1)),
            to_column=int(payload.get("to_column", -1)),
            interaction=str(payload.get("interaction") or "click"),
            pair_row=int(payload.get("pair_row", -1)),
            pair_column=int(payload.get("pair_column", -1)),
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _rematch(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.request_rematch(
            room,
            visitor_token,
            side=str(payload.get("side") or ""),
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _chat(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        text = str(payload.get("text") or "")
        if "async_reply" in payload or "mention_bot" in payload:
            result = await self.plugin.submit_room_chat(
                room,
                text,
                visitor_token=visitor_token,
                mention_bot=bool(payload.get("mention_bot")),
                async_reply=bool(payload.get("async_reply")),
            )
        else:
            result = await self.plugin.submit_room_chat(
                room,
                text,
                visitor_token=visitor_token,
            )
        return self._response({**result, "room": self._room_snapshot(room, visitor_token)})

    async def _chat_mode(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        mode = str(payload.get("mode") or "").strip().lower()
        chat_bot_mode, effective = await self.manager.set_chat_bot_mode(
            room, visitor_token, mode
        )
        return self._response(
            {
                "chat_bot_mode": chat_bot_mode,
                "chat_effective_mode": effective,
                "room": self._room_snapshot(room, visitor_token),
            }
        )

    async def _dice_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.player_dice_action(
            room, visitor_token, str(payload.get("action") or "")
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _blackjack_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.player_blackjack_action(
            room, visitor_token, str(payload.get("action") or "")
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _liars_dice_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        quantity = payload.get("quantity")
        face = payload.get("face")
        result = await self.manager.player_liars_dice_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            quantity=int(quantity) if quantity is not None else None,
            face=int(face) if face is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _battleship_setup(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        row = payload.get("row")
        col = payload.get("col")
        await self.manager.player_battleship_setup(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            ship_id=str(payload.get("ship_id") or ""),
            row=int(row) if row is not None else None,
            col=int(col) if col is not None else None,
            orientation=str(payload.get("orientation") or "h"),
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _battleship_fire(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.player_battleship_fire(
            room,
            visitor_token,
            row=int(payload.get("row", -1)),
            col=int(payload.get("col", -1)),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _connect4_move(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.player_move(
            room,
            visitor_token,
            column=int(payload.get("column", -1)),
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _mastermind_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.player_mastermind_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            guess=payload.get("guess"),
            code=payload.get("code"),
            mode=str(payload.get("mode") or ""),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _twenty_questions_ask(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.plugin.submit_twenty_questions_ask(
            room,
            str(payload.get("text") or ""),
            visitor_token=visitor_token,
        )
        return self._response(
            {**result, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _twenty_questions_hint(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        hint = await self.manager.request_twenty_questions_hint(room, visitor_token)
        return self._response(
            {"hint": hint, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _twenty_questions_verdict(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.plugin.submit_twenty_questions_verdict(
            room,
            str(payload.get("verdict") or ""),
            note=str(payload.get("note") or ""),
            visitor_token=visitor_token,
        )
        return self._response(
            {**result, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _twenty_questions_mode(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        mode = str(payload.get("mode") or "").strip().lower()
        await self.manager.switch_twenty_questions_mode(
            room, visitor_token, mode
        )
        return self._response(
            {"mode": mode, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _twenty_questions_give_up(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.resign(room, visitor_token=visitor_token)
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _fate_roulette_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        slot_index = payload.get("slot_index")
        result = await self.manager.player_fate_roulette_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            target=str(payload.get("target") or ""),
            slot_index=int(slot_index) if slot_index is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _ludo_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        plane_index = payload.get("plane_index")
        result = await self.manager.player_ludo_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            plane_index=int(plane_index) if plane_index is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _liars_bar_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.player_liars_bar_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            card_indices=payload.get("card_indices"),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _old_maid_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        slot_index = payload.get("slot_index")
        result = await self.manager.player_old_maid_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            slot_index=int(slot_index) if slot_index is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _custom_board_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        cell_index = payload.get("index")
        cell_value = payload.get("value")
        result = await self.manager.player_custom_board_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            preset_id=str(payload.get("preset_id") or ""),
            template=payload.get("template"),
            index=int(cell_index) if cell_index is not None else None,
            title=str(payload.get("title") or ""),
            text=str(payload.get("text") or ""),
            effect=str(payload.get("effect") or "none"),
            value=int(cell_value) if cell_value is not None else 0,
            skipped=bool(payload.get("skipped") or payload.get("skip")),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _custom_board_templates_get(self, request: web.Request) -> web.Response:
        room = self._room(request)
        visitor_token = str(request.query.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        store = getattr(self.plugin, "custom_board_store", None)
        presets = store.list_presets() if store is not None else []
        if not visitor.identity_confirmed or not visitor.qq:
            return self._response(
                {"bound": False, "presets": presets, "templates": []}
            )
        templates = store.list_templates(visitor.qq) if store is not None else []
        return self._response(
            {"bound": True, "presets": presets, "templates": templates}
        )

    async def _custom_board_templates_post(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        if (
            room.source == "group"
            and not self.manager.custom_board_allow_group_custom_edit
        ):
            raise PermissionError("当前群聊房间未开放自定义棋盘模板编辑，请在私聊中使用")
        if not visitor.identity_confirmed or not visitor.qq:
            raise PermissionError("绑定 QQ 身份后才能保存、导入或删除自定义棋盘模板")
        store = getattr(self.plugin, "custom_board_store", None)
        if store is None:
            raise RuntimeError("自定义棋盘存储暂不可用")
        action = str(payload.get("action") or "").strip().lower()
        saved = None
        deleted = False
        if action == "save":
            saved = store.save_template(visitor.qq, payload.get("template") or {})
        elif action == "import":
            saved = store.import_template(visitor.qq, payload.get("template") or {})
        elif action == "delete":
            deleted = store.delete_template(
                visitor.qq, str(payload.get("template_id") or "")
            )
        else:
            raise ValueError("模板操作只能是 save、import 或 delete")
        return self._response(
            {
                "bound": True,
                "saved": saved,
                "template": saved,
                "deleted": deleted,
                "presets": store.list_presets(),
                "templates": store.list_templates(visitor.qq),
            }
        )

    async def _truth_or_dare_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        action_name = str(payload.get("action") or "").strip().lower()
        tier_name = str(payload.get("tier") or "").strip().lower()
        custom_cards = None
        deck_id = str(payload.get("deck_id") or "").strip()
        if deck_id:
            visitor = await self.manager.heartbeat(room, visitor_token)
            store = getattr(self.plugin, "truth_or_dare_store", None)
            if (
                store is not None
                and visitor.identity_confirmed
                and visitor.qq
            ):
                decks = store.list_decks(visitor.qq)
                matched = next((d for d in decks if d.get("id") == deck_id), None)
                if matched is not None:
                    custom_cards = {
                        "id": str(matched.get("id") or ""),
                        "name": str(matched.get("name") or ""),
                        "truths": list(matched.get("truths") or []),
                        "dares": list(matched.get("dares") or []),
                    }
        elif isinstance(payload.get("custom_cards"), dict):
            custom_cards = payload.get("custom_cards")
        elif (
            action_name == "set_tier"
            and tier_name in {"custom", "纯自定义", "自定义"}
            and room.game is not None
            and not getattr(room.game, "custom_truths", None)
            and not getattr(room.game, "custom_dares", None)
        ):
            visitor = await self.manager.heartbeat(room, visitor_token)
            store = getattr(self.plugin, "truth_or_dare_store", None)
            if (
                store is not None
                and visitor.identity_confirmed
                and visitor.qq
            ):
                decks = store.list_decks(visitor.qq)
                if decks:
                    first = decks[0]
                    custom_cards = {
                        "id": str(first.get("id") or ""),
                        "name": str(first.get("name") or ""),
                        "truths": list(first.get("truths") or []),
                        "dares": list(first.get("dares") or []),
                    }
        result = await self.manager.player_truth_or_dare_action(
            room,
            visitor_token,
            action_name,
            target=str(payload.get("target") or ""),
            kind=str(payload.get("kind") or ""),
            tier=str(payload.get("tier") or ""),
            custom_cards=custom_cards,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _truth_or_dare_decks_get(self, request: web.Request) -> web.Response:
        room = self._room(request)
        visitor_token = str(request.query.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        if not visitor.identity_confirmed or not visitor.qq:
            return self._response({"bound": False, "decks": []})
        store = getattr(self.plugin, "truth_or_dare_store", None)
        decks = store.list_decks(visitor.qq) if store is not None else []
        return self._response({"bound": True, "decks": decks})

    async def _truth_or_dare_decks_post(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        if (
            room.source == "group"
            and self.manager.truth_or_dare_group_max_tier != "custom"
        ):
            raise PermissionError("当前群聊房间未开放自定义真心话大冒险卡组，请在私聊中使用")
        if not visitor.identity_confirmed or not visitor.qq:
            raise PermissionError("绑定 QQ 身份后才能保存、导入或删除自定义卡组")
        store = getattr(self.plugin, "truth_or_dare_store", None)
        if store is None:
            raise RuntimeError("自定义卡组存储暂不可用")
        action = str(payload.get("action") or "").strip().lower()
        saved = None
        deleted = False
        if action == "save":
            saved = store.save_deck(visitor.qq, payload.get("deck") or {})
        elif action == "import":
            saved = store.import_deck(visitor.qq, payload.get("deck") or {})
        elif action == "delete":
            deleted = store.delete_deck(
                visitor.qq, str(payload.get("deck_id") or "")
            )
        else:
            raise ValueError("卡组操作只能是 save、import 或 delete")
        return self._response(
            {
                "bound": True,
                "saved": saved,
                "deck": saved,
                "deleted": deleted,
                "decks": store.list_decks(visitor.qq),
            }
        )

    async def _hanabi_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        slot_index = payload.get("slot_index")
        result = await self.manager.player_hanabi_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            clue_type=str(payload.get("clue_type") or ""),
            value=payload.get("value"),
            slot_index=int(slot_index) if slot_index is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _bomb_defusal_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        module_index = payload.get("module_index")
        if module_index is None:
            raise ValueError("拆弹操作需要提供 module_index")
        result = await self.plugin.submit_bomb_defusal_action(
            room,
            visitor_token=visitor_token,
            action=str(payload.get("action") or ""),
            module_index=int(module_index),
            payload=payload.get("payload")
            if isinstance(payload.get("payload"), dict)
            else {},
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _boss_raid_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        card_index = payload.get("card_index")
        result = await self.manager.player_boss_raid_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            card_index=int(card_index) if card_index is not None else None,
            target=str(payload.get("target") or ""),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _coop_minesweeper_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        row = payload.get("row")
        col = payload.get("col")
        enabled = payload.get("enabled")
        result = await self.manager.player_coop_minesweeper_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            row=int(row) if row is not None else None,
            col=int(col) if col is not None else None,
            enabled=bool(enabled) if enabled is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _codenames_duet_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        index = payload.get("index")
        count = payload.get("count")
        result = await self.plugin.submit_codenames_duet_action(
            room,
            visitor_token=visitor_token,
            action=str(payload.get("action") or ""),
            index=int(index) if index is not None else None,
            clue=str(payload.get("clue") or ""),
            count=int(count) if count is not None else None,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _the_mind_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.player_the_mind_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            signal=str(payload.get("signal") or ""),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _laser_chess_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.player_laser_chess_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            from_r=payload.get("from_r"),
            from_c=payload.get("from_c"),
            to_r=payload.get("to_r"),
            to_c=payload.get("to_c"),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _azul_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        target_row = payload.get("target_row")
        result = await self.manager.player_azul_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            source=str(payload.get("source") or ""),
            factory_index=payload.get("factory_index"),
            color=str(payload.get("color") or ""),
            target_row=0 if target_row is None else target_row,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _chain_reaction_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        r = payload.get("r")
        if r is None:
            r = payload.get("row")
        c = payload.get("c")
        if c is None:
            c = payload.get("col")
        result = await self.manager.player_chain_reaction_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            r=r,
            c=c,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _tsuro_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        rotation = payload.get("rotation")
        result = await self.manager.player_tsuro_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            hand_index=payload.get("hand_index"),
            rotation=0 if rotation is None else rotation,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _peggle_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.player_peggle_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            angle_deg=payload.get("angle_deg"),
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _werewolf_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.werewolf_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            payload,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _avalon_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.avalon_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            payload,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _undercover_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.undercover_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            payload,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _uno_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.uno_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            payload,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _draw_relay_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.draw_relay_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            payload,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _texas_holdem_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.texas_holdem_action(
            room,
            visitor_token,
            str(payload.get("action") or ""),
            payload,
        )
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _v13_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.v13_action(room, visitor_token, payload)
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _v15_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.v15_action(room, visitor_token, payload)
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _v20_action(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.manager.v20_action(room, visitor_token, payload)
        return self._response(
            {**(result or {}), "room": self._room_snapshot(room, visitor_token)}
        )

    async def _profile(self, request: web.Request) -> web.Response:
        room = self._room(request)
        visitor_token = str(request.query.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        if not visitor.identity_confirmed or not visitor.qq:
            return self._response(
                {
                    "bound": False,
                    "profile": None,
                    "message": "绑定 QQ 身份后即可查看个人战绩与成就徽章",
                }
            )
        store = getattr(self.plugin, "stats_store", None)
        if store is None:
            return self._response(
                {
                    "bound": True,
                    "profile": None,
                    "message": "战绩存储服务暂不可用",
                }
            )
        raw_profile = store.get_profile(visitor.qq)
        profile = (
            {k: v for k, v in raw_profile.items() if k != "qq"}
            if isinstance(raw_profile, dict)
            else None
        )
        return self._response({"bound": True, "profile": profile})

    async def _draw_strokes(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.update_drawing(
            room, visitor_token, payload.get("strokes")
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _draw_guess(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.plugin.submit_draw_guess(
            room,
            visitor_token=visitor_token,
            image_data_url=str(payload.get("image_data_url") or ""),
        )
        return self._response(
            {**result, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _soup_question(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.plugin.submit_turtle_soup_question(
            room,
            str(payload.get("text") or ""),
            source="web",
            visitor_token=visitor_token,
        )
        return self._response({**result, "room": self._room_snapshot(room, visitor_token)})

    async def _soup_answer(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.plugin.submit_turtle_soup_answer(
            room,
            str(payload.get("text") or ""),
            source="web",
            visitor_token=visitor_token,
        )
        return self._response({**result, "room": self._room_snapshot(room, visitor_token)})

    async def _soup_hint(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        hint = await self.manager.request_turtle_soup_hint(
            room,
            source="web",
            visitor_token=visitor_token,
        )
        return self._response(
            {
                "hint": hint,
                "room": self._room_snapshot(room, visitor_token),
            }
        )

    async def _soup_reverse(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        result = await self.plugin.submit_reverse_turtle_soup_turn(
            room,
            str(payload.get("text") or ""),
            source="web",
            visitor_token=visitor_token,
        )
        return self._response({**result, "room": self._room_snapshot(room, visitor_token)})

    async def _soup_correct(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.confirm_reverse_turtle_soup_guess(
            room, source="web", visitor_token=visitor_token
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _soup_give_up(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.give_up_turtle_soup(
            room, source="web", visitor_token=visitor_token
        )
        return self._response({"room": self._room_snapshot(room, visitor_token)})

    async def _soup_mode(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        mode = str(payload.get("mode") or "").strip().lower()
        await self.manager.switch_turtle_soup_mode(
            room, mode, visitor_token=visitor_token  # type: ignore[arg-type]
        )
        return self._response(
            {"mode": mode, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _seat_swap_request(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        if not room.admin_room:
            await self.manager.require_visitor_identity(room, visitor_token)
        request_id = await self.manager.request_seat_swap(
            room,
            visitor_token,
            int(payload.get("target_number") or 0),
        )
        return self._response(
            {
                "request_id": request_id,
                "immediate": not bool(request_id),
                "room": self._room_snapshot(room, visitor_token),
            }
        )

    async def _seat_swap_respond(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        accepted = payload.get("accepted") is True
        await self.manager.resolve_seat_swap(
            room,
            visitor_token,
            str(payload.get("request_id") or ""),
            accepted=accepted,
        )
        return self._response(
            {"accepted": accepted, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _seat_leave(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self.manager.leave_seat(room, visitor_token)
        return self._response(
            {"left_seat": True, "room": self._room_snapshot(room, visitor_token)}
        )

    async def _leave(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        await self.manager.leave(room, str(payload.get("visitor_token") or ""))
        return self._response({"left": True})

    # ------------------------------------------------------------------
    # Guest Bot Management & External Bot Open Protocol Endpoints
    # ------------------------------------------------------------------

    def _public_base_url_for_request(self, request: web.Request) -> str:
        for attr in ("public_base_url", "external_base_url"):
            val = str(getattr(self.plugin, attr, "") or "").strip().rstrip("/")
            if val:
                return val
        qt = getattr(self.plugin, "quick_tunnel", None)
        if qt is not None:
            qt_url = str(getattr(qt, "url", "") or "").strip().rstrip("/")
            if qt_url and getattr(qt, "ready", True):
                return qt_url
        scheme = str(request.scheme or "http").lower()
        host = str(request.host or f"{self.host}:{self.port}").strip()
        return f"{scheme}://{host}".rstrip("/")

    async def _get_available_providers(self) -> list[dict[str, str]]:
        fn = self._providers_fn or getattr(
            self.plugin, "_available_chat_providers", None
        )
        if not callable(fn):
            return []
        try:
            raw = fn()
            if inspect.isawaitable(raw):
                raw = await raw
            if not isinstance(raw, list):
                return []
            items: list[dict[str, str]] = []
            for entry in raw:
                if not isinstance(entry, dict):
                    continue
                pid = str(entry.get("id") or "").strip()
                if not pid:
                    continue
                model = str(entry.get("model") or "").strip()
                label = str(
                    entry.get("label") or (f"{pid}（{model}）" if model else pid)
                ).strip()
                items.append({"id": pid, "label": label, "model": model})
            return items
        except Exception as exc:
            logger.debug("[GameCompanion] 读取可用模型列表失败: %s", exc)
            return []

    async def _get_available_personas(self) -> list[dict[str, str]]:
        fn = self._personas_fn or getattr(self.plugin, "_available_personas", None)
        if not callable(fn):
            return []
        try:
            raw = fn()
            if inspect.isawaitable(raw):
                raw = await raw
            if not isinstance(raw, list):
                return []
            items: list[dict[str, str]] = []
            for entry in raw:
                if not isinstance(entry, dict):
                    continue
                pid = str(entry.get("id") or entry.get("name") or "").strip()
                if not pid:
                    continue
                name = str(entry.get("name") or pid).strip()
                prompt = str(entry.get("prompt") or "").strip()
                items.append({"id": pid, "name": name, "prompt": prompt})
            return items
        except Exception as exc:
            logger.debug("[GameCompanion] 读取可用人格列表失败: %s", exc)
            return []

    async def _require_confirmed_human_visitor(
        self, room: GameRoom, visitor_token: str
    ) -> Visitor:
        visitor = await self.manager.heartbeat(room, visitor_token)
        if visitor.is_bot_guest:
            raise PermissionError("客座 Bot 不能管理房间内的其他 Bot")
        if not visitor.identity_confirmed:
            raise PermissionError("请先在 QQ 中绑定页面令牌，再邀请或管理客座 Bot")
        return visitor

    async def _trigger_host_guest_chat_reply(
        self, room: GameRoom, speaker_name: str, text: str
    ) -> bool:
        if int(getattr(room, "bot_chat_chain_count", 0) or 0) >= 1:
            return False
        if int(getattr(room, "consecutive_bot_chats", 0) or 0) >= int(
            self.manager.MAX_CONSECUTIVE_BOT_CHATS
        ):
            return False
        fn = self._host_reply_guest_chat_fn or getattr(
            self.plugin, "_maybe_host_reply_to_guest_chat", None
        )
        if not callable(fn):
            return False
        try:
            result = fn(room, speaker_name, text)
            if inspect.isawaitable(result):
                result = await result
            return bool(result)
        except Exception as exc:
            logger.debug("[GameCompanion] 宿主 Bot 回应客座聊天失败: %s", exc)
            return False

    async def _fallback_post_local_guest_chat(
        self, room: GameRoom, visitor_token: str, text: str
    ) -> None:
        res = await self.manager.add_guest_bot_chat(room, visitor_token, text)
        if (
            res.get("chain_count_before", 0) < 1
            and room.bot_chat_chain_count < 1
            and int(getattr(room, "consecutive_bot_chats", 0) or 0)
            < int(self.manager.MAX_CONSECUTIVE_BOT_CHATS)
        ):
            await self._trigger_host_guest_chat_reply(
                room, res["speaker_name"], res["text"]
            )

    async def _bots_options(self, request: web.Request) -> web.Response:
        room = self._room(request)
        visitor_token = str(request.query.get("visitor_token") or "")
        visitor = await self.manager.heartbeat(room, visitor_token)
        base_url = self._public_base_url_for_request(request)
        providers = await self._get_available_providers()
        personas = await self._get_available_personas()
        active_invites: list[dict[str, Any]] = []
        if visitor.identity_confirmed and not visitor.is_bot_guest:
            for inv in self.manager.bot_registry.list_invites(room.room_id):
                item = inv.to_public_dict(base_url=base_url)
                item["invite_code"] = inv.code
                item["astrbot_command"] = f"/game 加入联机 {base_url} {inv.code}"
                item["agent_prompt"] = build_invite_prompt(
                    item["join_url"], inv.code, room.game_type
                )
                active_invites.append(item)
        return self._response(
            {
                "enabled": bool(self.manager.guest_bots_enabled),
                "allow_external_api": bool(self.manager.allow_external_bot_api),
                "max_guest_bots_per_room": int(self.manager.max_guest_bots_per_room),
                "available_providers": providers,
                "available_personas": personas,
                "guest_bots": self.manager.list_guest_bots(room),
                "active_invites": active_invites,
            }
        )

    async def _bots_invite(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        visitor = await self._require_confirmed_human_visitor(room, visitor_token)
        if not self.manager.guest_bots_enabled:
            raise PermissionError("客座 Bot 功能已在插件配置中关闭")
        if not self.manager.allow_external_bot_api:
            raise PermissionError("外部 Bot 跨实例联机接口未开启")
        raw_ttl = payload.get("ttl_seconds", 600)
        raw_uses = payload.get("max_uses", 1)
        if isinstance(raw_ttl, bool) or isinstance(raw_uses, bool):
            raise ValueError("ttl_seconds 和 max_uses 必须是整数")
        ttl_seconds = int(raw_ttl) if raw_ttl is not None else 600
        max_uses = int(raw_uses) if raw_uses is not None else 1
        invite = self.manager.bot_registry.create_invite(
            room.room_id,
            ttl_seconds=ttl_seconds,
            max_uses=max_uses,
            created_by_token=visitor.token,
        )
        base_url = self._public_base_url_for_request(request)
        join_url = f"{base_url}/api/bot/join"
        astrbot_command = f"/game 加入联机 {base_url} {invite.code}"
        agent_prompt = build_invite_prompt(join_url, invite.code, room.game_type)
        return self._response(
            {
                "invite_code": invite.code,
                "code": invite.code,
                "base_url": base_url,
                "join_url": join_url,
                "skill_url": f"{base_url}/api/bot/skill.md",
                "expires_in": invite.expires_in(),
                "max_uses": invite.max_uses,
                "astrbot_command": astrbot_command,
                "agent_prompt": agent_prompt,
            }
        )

    async def _bots_local_add(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self._require_confirmed_human_visitor(room, visitor_token)
        if not self.manager.guest_bots_enabled:
            raise PermissionError("客座 Bot 功能已在插件配置中关闭")
        name = str(payload.get("name") or "").strip()
        provider_id = str(payload.get("provider_id") or "").strip()
        persona = str(payload.get("persona") or "").strip()
        auto_seat = payload.get("auto_seat", True) is not False

        model_label = ""
        if provider_id:
            providers = await self._get_available_providers()
            matched = next(
                (item for item in providers if item.get("id") == provider_id), None
            )
            if matched is not None:
                model_label = str(
                    matched.get("model") or matched.get("label") or provider_id
                ).strip()
            else:
                model_label = provider_id

        spawn_fn = self._spawn_local_bot_fn or getattr(
            self.plugin, "_spawn_local_guest_bot", None
        )
        if callable(spawn_fn):
            guest_visitor, seated = await spawn_fn(
                room,
                name=name,
                provider_id=provider_id,
                persona=persona,
                model_label=model_label,
                auto_seat=auto_seat,
            )
        else:
            guest_visitor, seated = await self.manager.add_guest_bot_visitor(
                room,
                name=name or "星澜",
                bot_kind="local_guest",
                provider_id=provider_id,
                persona=persona,
                model_label=model_label,
                auto_seat=auto_seat,
            )
            self.manager.bot_registry.register_session(
                room_id=room.room_id,
                visitor_token=guest_visitor.token,
                visitor_number=guest_visitor.number,
                name=guest_visitor.display_name,
                bot_kind="local_guest",
                provider_id=guest_visitor.bot_provider_id,
                persona=guest_visitor.bot_persona,
                model_label=guest_visitor.bot_model_label,
            )
            runner = LocalGuestBotRunner(
                manager=self.manager,
                room_id=room.room_id,
                visitor_token=guest_visitor.token,
                name=guest_visitor.display_name,
                provider_id=guest_visitor.bot_provider_id,
                persona=guest_visitor.bot_persona,
                call_llm_fn=None,
                post_chat_fn=self._fallback_post_local_guest_chat,
                auto_chat_prob=self.manager.local_guest_auto_chat_probability,
                allow_guest_chat=self.manager.allow_guest_bot_chat,
                plugin=self.plugin,
            )
            self._fallback_local_runners[(room.room_id, guest_visitor.token)] = runner
            runner.start()

        return self._response(
            {
                "guest_bot": {
                    "number": guest_visitor.number,
                    "name": guest_visitor.display_name,
                    "bot_kind": guest_visitor.bot_kind,
                    "provider_id": guest_visitor.bot_provider_id,
                    "bot_model_label": guest_visitor.bot_model_label,
                    "bot_persona": guest_visitor.bot_persona,
                    "online": True,
                    "is_player": seated,
                },
                "seated": seated,
                "guest_bots": self.manager.list_guest_bots(room),
                "room": self._room_snapshot(room, visitor_token),
                "message": (
                    f"已邀请 AI 嘉宾「{guest_visitor.display_name}」"
                    f"{'入座玩家席' if seated else '进入房间'}！"
                ),
            }
        )

    async def _bots_remove(self, request: web.Request) -> web.Response:
        self._require_origin(request)
        room = self._room(request)
        payload = await self._payload(request)
        visitor_token = str(payload.get("visitor_token") or "")
        await self._require_confirmed_human_visitor(room, visitor_token)
        raw_num = payload.get("visitor_number")
        if raw_num is None or isinstance(raw_num, bool):
            raise ValueError("缺少有效的 visitor_number")
        visitor_number = int(raw_num)
        removed = await self.manager.remove_guest_bot_visitor(room, visitor_number)
        fallback_runner = self._fallback_local_runners.pop(
            (room.room_id, removed.token), None
        )
        if fallback_runner is not None:
            await fallback_runner.astop()
        stop_fn = self._stop_local_bot_fn or getattr(
            self.plugin, "_stop_local_guest_bot", None
        )
        if callable(stop_fn):
            res = stop_fn(room.room_id, removed.token)
            if inspect.isawaitable(res):
                await res
        return self._response(
            {
                "removed_number": removed.number,
                "removed_name": removed.display_name,
                "guest_bots": self.manager.list_guest_bots(room),
                "room": self._room_snapshot(room, visitor_token),
                "message": f"已将「{removed.display_name or f'{removed.number}号'}」移出房间",
            }
        )

    def _resolve_ext_bot_session(
        self, request: web.Request
    ) -> tuple[BotSessionRecord, GameRoom, Visitor]:
        if not self.manager.guest_bots_enabled or not self.manager.allow_external_bot_api:
            raise PermissionError("外部 Bot 跨实例联机接口未开启")
        bot_token = str(request.match_info.get("bot_token") or "").strip()
        record = self.manager.bot_registry.lookup_bot_token(bot_token)
        if record is None:
            raise web.HTTPNotFound(text="Bot 会话令牌无效或已注销")
        room = self.manager.rooms.get(record.room_id)
        if room is None or room.status == "closed":
            self.manager.bot_registry.revoke_bot_token(bot_token)
            raise web.HTTPGone(text="目标房间已结束")
        visitor = room.visitors.get(record.visitor_token)
        if visitor is None or visitor.left_at is not None:
            self.manager.bot_registry.revoke_bot_token(bot_token)
            raise web.HTTPGone(text="该客座 Bot 已离开或被移出房间")
        return record, room, visitor

    async def _ext_bot_join(self, request: web.Request) -> web.Response:
        if not self.manager.guest_bots_enabled:
            raise PermissionError("客座 Bot 功能已在插件配置中关闭")
        if not self.manager.allow_external_bot_api:
            raise PermissionError("外部 Bot 跨实例联机接口未开启")
        payload = await self._payload(request)
        invite_code = str(payload.get("invite_code") or "").strip().upper()
        name = str(payload.get("name") or "").strip() or "外部Bot"
        persona = str(payload.get("persona") or "").strip()
        model_label = str(payload.get("model_label") or "").strip()
        auto_seat = payload.get("auto_seat", True) is not False

        invite = self.manager.bot_registry.consume_invite(invite_code)
        room = self.manager.rooms.get(invite.room_id)
        if room is None or room.status == "closed":
            self.manager.bot_registry.revoke_invite(invite.code)
            raise web.HTTPGone(text="目标房间已结束或不存在")

        try:
            visitor, seated = await self.manager.add_guest_bot_visitor(
                room,
                name=name,
                bot_kind="external",
                persona=persona,
                model_label=model_label,
                auto_seat=auto_seat,
            )
        except Exception:
            self.manager.bot_registry.rollback_invite(invite.code)
            raise

        session = self.manager.bot_registry.register_session(
            room_id=room.room_id,
            visitor_token=visitor.token,
            visitor_number=visitor.number,
            name=visitor.display_name,
            bot_kind="external",
            persona=visitor.bot_persona,
            model_label=visitor.bot_model_label,
        )
        token = session.bot_token
        return self._response(
            {
                "bot_token": token,
                "room_id": room.room_id,
                "game_type": room.game_type,
                "game_label": game_label(room.game_type),
                "visitor_number": visitor.number,
                "name": visitor.display_name,
                "is_player": seated,
                "state_url": f"/api/bot/{token}/state",
                "act_url": f"/api/bot/{token}/act",
                "chat_url": f"/api/bot/{token}/chat",
                "leave_url": f"/api/bot/{token}/leave",
                "guide_url": f"/api/bot/{token}/guide",
                "skill_url": "/api/bot/skill.md",
            }
        )

    @staticmethod
    def _parse_wait_seconds(raw: Any, *, max_seconds: float = 30.0) -> float:
        if raw is None or isinstance(raw, bool):
            return 0.0
        text = str(raw).strip()
        if not text:
            return 0.0
        try:
            value = float(text)
        except ValueError:
            return 0.0
        if value <= 0 or value != value:
            return 0.0
        return min(value, max_seconds)

    @staticmethod
    def _parse_optional_int(raw: Any) -> int | None:
        if raw is None or isinstance(raw, bool):
            return None
        text = str(raw).strip()
        if not text:
            return None
        try:
            return int(text)
        except ValueError:
            return None

    def _build_bot_state(
        self,
        room: GameRoom,
        visitor_token: str,
        *,
        recent_messages_limit: int = 15,
    ) -> dict[str, Any]:
        return build_bot_state_payload(
            room,
            visitor_token,
            recent_messages_limit=recent_messages_limit,
            allow_guest_chat=bool(self.manager.allow_guest_bot_chat),
            max_consecutive_bot_chats=int(self.manager.MAX_CONSECUTIVE_BOT_CHATS),
        )

    async def _wait_for_bot_state(
        self,
        bot_token: str,
        record: BotSessionRecord,
        room: GameRoom,
        visitor: Visitor,
        *,
        wait_seconds: float,
        recent_messages_limit: int = 15,
        since_msg_seq: int | None = None,
        since_state_seq: int | None = None,
    ) -> dict[str, Any]:
        def _should_return(st: Mapping[str, Any]) -> bool:
            if wait_seconds <= 0:
                return True
            status = str(st.get("room_status") or "")
            if status == "closed":
                return True
            if status == "active" and bool(st.get("can_act")):
                return True
            if (
                since_msg_seq is not None
                and int(st.get("latest_human_msg_seq") or 0) > since_msg_seq
            ):
                return True
            if since_state_seq is not None:
                return int(st.get("state_seq") or 0) > since_state_seq
            if status == "finished" or bool(st.get("can_act")):
                return True
            return False

        state = self._build_bot_state(
            room, record.visitor_token, recent_messages_limit=recent_messages_limit
        )
        if _should_return(state):
            state["long_poll_timed_out"] = False
            return state

        waiter = room.register_waiter()
        deadline = time.monotonic() + wait_seconds
        try:
            # Re-check once after registering waiter to prevent missed wakeups.
            state = self._build_bot_state(
                room, record.visitor_token, recent_messages_limit=recent_messages_limit
            )
            if _should_return(state):
                state["long_poll_timed_out"] = False
                return state

            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    state = self._build_bot_state(
                        room,
                        record.visitor_token,
                        recent_messages_limit=recent_messages_limit,
                    )
                    state["long_poll_timed_out"] = True
                    return state
                try:
                    await asyncio.wait_for(waiter.wait(), timeout=min(remaining, 5.0))
                except asyncio.TimeoutError:
                    pass
                waiter.clear()

                if room.status == "closed" or room.room_id not in self.manager.rooms:
                    self.manager.bot_registry.revoke_bot_token(bot_token)
                    raise web.HTTPGone(text="目标房间已结束")
                active_record = self.manager.bot_registry.lookup_bot_token(bot_token)
                if active_record is None:
                    raise web.HTTPNotFound(text="Bot 会话令牌无效或已注销")
                current_visitor = room.visitors.get(record.visitor_token)
                if current_visitor is None or current_visitor.left_at is not None:
                    self.manager.bot_registry.revoke_bot_token(bot_token)
                    raise web.HTTPGone(text="该客座 Bot 已离开或被移出房间")
                current_visitor.connected = True
                current_visitor.last_seen_at = time.time()

                state = self._build_bot_state(
                    room,
                    record.visitor_token,
                    recent_messages_limit=recent_messages_limit,
                )
                if _should_return(state):
                    state["long_poll_timed_out"] = False
                    return state
        finally:
            room.unregister_waiter(waiter)

    async def _ext_bot_skill_md(self, request: web.Request) -> web.Response:
        if not self.manager.guest_bots_enabled or not self.manager.allow_external_bot_api:
            raise PermissionError("外部 Bot 跨实例联机接口未开启")
        base_url = self._public_base_url_for_request(request)
        markdown = build_bot_skill_markdown(base_url)
        return web.Response(
            text=markdown,
            content_type="text/markdown",
            charset="utf-8",
            headers=self._headers("text/markdown"),
        )

    async def _ext_bot_state(self, request: web.Request) -> web.Response:
        record, room, visitor = self._resolve_ext_bot_session(request)
        bot_token = str(request.match_info.get("bot_token") or "").strip()
        async with room.lock:
            visitor.connected = True
            visitor.last_seen_at = time.time()
        raw_limit = request.query.get("recent_messages_limit")
        try:
            limit = int(raw_limit) if raw_limit else 15
        except ValueError:
            limit = 15
        wait_seconds = self._parse_wait_seconds(request.query.get("wait"))
        since_msg_seq = self._parse_optional_int(request.query.get("since_msg_seq"))
        since_state_seq = self._parse_optional_int(
            request.query.get("since_state_seq")
            if request.query.get("since_state_seq") is not None
            else request.query.get("since_game_seq")
        )
        state = await self._wait_for_bot_state(
            bot_token,
            record,
            room,
            visitor,
            wait_seconds=wait_seconds,
            recent_messages_limit=limit,
            since_msg_seq=since_msg_seq,
            since_state_seq=since_state_seq,
        )
        return self._response(state)

    async def _ext_bot_act(self, request: web.Request) -> web.Response:
        record, room, visitor = self._resolve_ext_bot_session(request)
        bot_token = str(request.match_info.get("bot_token") or "").strip()
        payload = await self._payload(request)
        raw_wait_next = request.query.get("wait_next")
        if raw_wait_next is None and "wait_next" in payload:
            raw_wait_next = payload.get("wait_next")
        wait_next = self._parse_wait_seconds(raw_wait_next)
        act_payload = {k: v for k, v in payload.items() if k != "wait_next"}
        async with room.lock:
            visitor.connected = True
            visitor.last_seen_at = time.time()
        action_result = await dispatch_bot_action(
            self.manager,
            room,
            record.visitor_token,
            act_payload,
            plugin=self.plugin,
        )
        if wait_next > 0:
            state = await self._wait_for_bot_state(
                bot_token,
                record,
                room,
                visitor,
                wait_seconds=wait_next,
                since_msg_seq=int(getattr(room, "last_human_chat_seq", 0) or 0),
                since_state_seq=None,
            )
        else:
            state = self._build_bot_state(room, record.visitor_token)
        return self._response({**state, "action_result": action_result})

    async def _ext_bot_chat(self, request: web.Request) -> web.Response:
        record, room, _visitor = self._resolve_ext_bot_session(request)
        payload = await self._payload(request)
        text = str(payload.get("text") or "")
        chat_res = await self.manager.add_guest_bot_chat(
            room, record.visitor_token, text
        )
        host_replied = False
        if (
            chat_res.get("chain_count_before", 0) < 1
            and int(getattr(room, "bot_chat_chain_count", 0) or 0) < 1
            and int(getattr(room, "consecutive_bot_chats", 0) or 0)
            < int(self.manager.MAX_CONSECUTIVE_BOT_CHATS)
        ):
            host_replied = await self._trigger_host_guest_chat_reply(
                room, chat_res["speaker_name"], chat_res["text"]
            )
        consecutive = int(getattr(room, "consecutive_bot_chats", 0) or 0)
        return self._response(
            {
                "message": chat_res["message"],
                "speaker_name": chat_res["speaker_name"],
                "host_replied": host_replied,
                "bot_chat_chain_count": int(
                    getattr(room, "bot_chat_chain_count", 0) or 0
                ),
                "consecutive_bot_chats": consecutive,
                "chat_allowed_now": consecutive
                < int(self.manager.MAX_CONSECUTIVE_BOT_CHATS),
            }
        )

    async def _ext_bot_leave(self, request: web.Request) -> web.Response:
        if not self.manager.guest_bots_enabled or not self.manager.allow_external_bot_api:
            raise PermissionError("外部 Bot 跨实例联机接口未开启")
        bot_token = str(request.match_info.get("bot_token") or "").strip()
        record = self.manager.bot_registry.lookup_bot_token(bot_token)
        if record is None:
            raise web.HTTPNotFound(text="Bot 会话令牌无效或已注销")
        self.manager.bot_registry.revoke_bot_token(bot_token)
        room = self.manager.rooms.get(record.room_id)
        if room is not None and record.visitor_token in room.visitors:
            await self.manager.remove_guest_bot_visitor(room, record.visitor_token)
        return self._response(
            {
                "left": True,
                "room_id": record.room_id,
                "visitor_number": record.visitor_number,
            }
        )

    async def _ext_bot_guide(self, request: web.Request) -> web.Response:
        record, room, visitor = self._resolve_ext_bot_session(request)
        async with room.lock:
            visitor.connected = True
            visitor.last_seen_at = time.time()
        base_url = self._public_base_url_for_request(request)
        return self._response(
            build_agent_guide_payload(base_url, record.bot_token, room)
        )

    async def _resolve_trusted_identity(self, request: web.Request) -> Any | None:
        if not self._trusted_browser_enabled():
            return None
        store = getattr(self.plugin, "trusted_identity_store", None)
        if store is None:
            return None
        token = str(request.cookies.get(self.TRUSTED_BROWSER_COOKIE) or "")
        return await store.resolve(token)

    async def _identity_response(
        self,
        request: web.Request,
        room: GameRoom,
        visitor: Any,
        data: dict[str, Any],
        *,
        remember: bool,
        trusted_identity: Any | None = None,
    ) -> web.Response:
        issued_token = ""
        identity = (
            trusted_identity
            if trusted_identity is not None
            else await self._resolve_trusted_identity(request)
        )
        active = bool(
            identity is not None
            and visitor.identity_confirmed
            and identity.qq == visitor.qq
        )
        enrollment_pending = bool(
            getattr(visitor, "trusted_browser_enrollment_pending", False)
        )
        if (
            self._trusted_browser_enabled()
            and remember
            and not room.admin_room
            and enrollment_pending
            and visitor.identity_confirmed
            and visitor.qq
            and not active
        ):
            store = getattr(self.plugin, "trusted_identity_store", None)
            if store is not None:
                old_token = str(
                    request.cookies.get(self.TRUSTED_BROWSER_COOKIE) or ""
                )
                if old_token:
                    await store.revoke_token(old_token)
                issued_token, identity = await store.issue(
                    visitor.qq, visitor.display_name
                )
                active = True
        if enrollment_pending:
            visitor.trusted_browser_enrollment_pending = False
        snapshot = self._room_snapshot(room, visitor.token)
        snapshot.update(
            self._trusted_browser_snapshot(
                active=active,
                expires_at=float(getattr(identity, "expires_at", 0) or 0)
                if active
                else 0,
            )
        )
        response = self._response({**data, "room": snapshot})
        if issued_token:
            ttl_days = int(
                getattr(self.plugin, "trusted_browser_ttl_days", 30) or 30
            )
            response.set_cookie(
                self.TRUSTED_BROWSER_COOKIE,
                issued_token,
                max_age=max(1, min(ttl_days, 365)) * 86400,
                path=self._trusted_cookie_path(),
                secure=True,
                httponly=True,
                samesite="Lax",
            )
        return response

    def _lite_ui_default(self) -> bool:
        return bool(getattr(self.plugin, "lite_ui_mode", False))

    def _room_snapshot(
        self, room: GameRoom, visitor_token: str = ""
    ) -> dict[str, object]:
        snapshot = room.public_snapshot(visitor_token)
        snapshot["lite_ui_default"] = self._lite_ui_default()
        snapshot["guest_bots_enabled"] = bool(
            getattr(self.manager, "guest_bots_enabled", True)
        )
        snapshot["gomoku_playful_drag"] = (
            bool(getattr(self.manager, "gomoku_allow_playful_drag", False))
            and not room.multiplayer.enabled
            and not any(v.is_bot_guest for v in room.visitors.values())
        )
        return snapshot

    def _trusted_browser_snapshot(
        self, *, active: bool, expires_at: float
    ) -> dict[str, object]:
        enabled = self._trusted_browser_enabled()
        return {
            "trusted_browser_available": enabled,
            "trusted_browser_active": bool(enabled and active),
            "trusted_browser_expires_at": expires_at if enabled and active else 0,
            "trusted_browser_ttl_days": int(
                getattr(self.plugin, "trusted_browser_ttl_days", 30) or 30
            ),
        }

    def _trusted_browser_enabled(self) -> bool:
        external_base = str(
            getattr(self.plugin, "external_base_url", "") or ""
        )
        return bool(
            getattr(self.plugin, "trusted_browser_enabled", False)
            and (
                getattr(self.plugin, "public_base_url", "")
                or external_base
            )
            and getattr(self.plugin, "trusted_identity_store", None) is not None
        )

    def _trusted_cookie_path(self) -> str:
        path = str(getattr(self.plugin, "trusted_browser_cookie_path", "/") or "/")
        return path if path.startswith("/") else "/"

    @web.middleware
    async def _error_middleware(
        self, request: web.Request, handler: Any
    ) -> web.StreamResponse:
        try:
            return await handler(request)
        except web.HTTPException as exc:
            if request.path.startswith("/api/"):
                return web.json_response(
                    {"status": "error", "message": exc.text or exc.reason},
                    status=exc.status,
                    headers=self._headers("application/json"),
                )
            raise
        except PermissionError as exc:
            return web.json_response(
                {"status": "error", "message": str(exc)},
                status=403,
                headers=self._headers("application/json"),
            )
        except (TypeError, ValueError) as exc:
            return web.json_response(
                {"status": "error", "message": str(exc)},
                status=400,
                headers=self._headers("application/json"),
            )
        except RuntimeError as exc:
            return web.json_response(
                {"status": "error", "message": str(exc)},
                status=503,
                headers=self._headers("application/json"),
            )
        except Exception as exc:
            logger.warning("[GameCompanion] 房间请求处理失败: %s", exc, exc_info=True)
            return web.json_response(
                {"status": "error", "message": "房间服务处理请求失败"},
                status=500,
                headers=self._headers("application/json"),
            )

    def _room(self, request: web.Request) -> GameRoom:
        token = str(request.match_info.get("access_token") or "")
        if not self.TOKEN_PATTERN.fullmatch(token):
            raise web.HTTPNotFound(text="房间链接无效")
        room = self.manager.by_access_token(token)
        if room is None:
            reason = self.manager.closed_reason_by_access_token(token)
            raise web.HTTPGone(text=reason or "房间已结束或链接已经失效")
        return room

    async def _payload(self, request: web.Request) -> dict[str, Any]:
        try:
            payload = await request.json()
        except (json.JSONDecodeError, TypeError):
            raise web.HTTPBadRequest(text="请求内容不是有效 JSON") from None
        if not isinstance(payload, dict):
            raise web.HTTPBadRequest(text="请求内容格式无效")
        return payload

    def _require_origin(self, request: web.Request) -> None:
        if not self._origin_allowed(request):
            raise web.HTTPForbidden(text="房间来源校验失败")

    def _origin_allowed(self, request: Any) -> bool:
        origin = str(request.headers.get("Origin") or "").strip()
        if not origin:
            return False
        try:
            parsed = urlsplit(origin)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                return False
            origin_value = f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"
            request_value = (
                f"{str(request.scheme).lower()}://{str(request.host).lower()}"
            )
        except Exception:
            return False
        if origin_value == request_value:
            return True
        public_urls = (
            str(getattr(self.plugin, "public_base_url", "") or ""),
            str(getattr(self.plugin, "external_base_url", "") or ""),
            str(getattr(getattr(self.plugin, "quick_tunnel", None), "url", "") or ""),
        )
        for public_url in public_urls:
            try:
                public = urlsplit(public_url)
                if (
                    public.scheme
                    and public.netloc
                    and origin_value
                    == f"{public.scheme.lower()}://{public.netloc.lower()}"
                ):
                    return True
            except Exception:
                continue
        return False

    @staticmethod
    def _response(data: dict[str, Any]) -> web.Response:
        return web.json_response({"status": "ok", "data": data})

    @staticmethod
    def _headers(content_type: str) -> dict[str, str]:
        headers = {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        }
        if content_type.startswith("text/html"):
            headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
                "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
            )
        return headers
