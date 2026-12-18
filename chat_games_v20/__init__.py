"""Modular v0.20.0 chat-native interactive games package (6 games).

All 6 games live directly inside QQ / WeChat / AstrBot chats by subclassing
:class:`~astrbot_plugin_game_companion.chat_games.BaseChatGame`:

1. ``number_bomb`` — 数字炸弹 (:class:`NumberBombGame`)
2. ``would_you_rather`` — 灵魂二选一 (:class:`WouldYouRatherGame`)
3. ``idiom_relay`` — 成语接龙 / 飞花令 (:class:`IdiomRelayGame`)
4. ``story_relay`` — 一句故事接龙 (:class:`StoryRelayGame`)
5. ``emoji_charades`` — Emoji 猜词大作战 (:class:`EmojiCharadesGame`)
6. ``daily_quest`` — 日常心动悬赏 (:class:`DailyQuestGame`)

Modules are imported lazily via :func:`load_v20_chat_game_class` and
:func:`create_v20_chat_games` so this package can be safely imported before
individual game modules are created.
"""

from __future__ import annotations

import importlib
import inspect
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..chat_games import BaseChatGame


@dataclass(frozen=True, slots=True)
class V20ChatGameSpec:
    """Immutable metadata descriptor for one v0.20.0 chat-native game."""

    game_id: str
    title_zh: str
    module_name: str
    class_name: str
    storage_filename: str
    aliases: tuple[str, ...]
    tags: tuple[str, ...]


V20_CHAT_GAME_SPECS: tuple[V20ChatGameSpec, ...] = (
    V20ChatGameSpec(
        game_id="number_bomb",
        title_zh="数字炸弹",
        module_name="number_bomb",
        class_name="NumberBombGame",
        storage_filename="number_bomb.json",
        aliases=(
            "number_bomb",
            "number-bomb",
            "numberbomb",
            "数字炸弹",
            "猜数字炸弹",
            "炸弹",
            "猜数字",
        ),
        tags=("对话游戏", "聚会", "破冰", "猜数字", "刺激", "彩蛋惩罚"),
    ),
    V20ChatGameSpec(
        game_id="would_you_rather",
        title_zh="灵魂二选一",
        module_name="would_you_rather",
        class_name="WouldYouRatherGame",
        storage_filename="would_you_rather.json",
        aliases=(
            "would_you_rather",
            "would-you-rather",
            "wyr",
            "灵魂二选一",
            "二选一",
            "灵魂拷问",
            "两难选择",
        ),
        tags=("对话游戏", "默契", "脑洞", "盲答", "互动", "聊天"),
    ),
    V20ChatGameSpec(
        game_id="idiom_relay",
        title_zh="成语接龙/飞花令",
        module_name="idiom_relay",
        class_name="IdiomRelayGame",
        storage_filename="idiom_relay.json",
        aliases=(
            "idiom_relay",
            "idiom-relay",
            "feihualing",
            "成语接龙",
            "接龙",
            "飞花令",
            "诗词接龙",
            "成语擂台",
        ),
        tags=("对话游戏", "文字", "成语", "诗词", "古风", "接龙"),
    ),
    V20ChatGameSpec(
        game_id="story_relay",
        title_zh="一句故事接龙",
        module_name="story_relay",
        class_name="StoryRelayGame",
        storage_filename="story_relay.json",
        aliases=(
            "story_relay",
            "story-relay",
            "storyrelay",
            "一句故事接龙",
            "故事接龙",
            "接龙故事",
            "续写故事",
            "共同写故事",
        ),
        tags=("对话游戏", "文字", "脑洞", "创意", "合作", "故事"),
    ),
    V20ChatGameSpec(
        game_id="emoji_charades",
        title_zh="Emoji猜词大作战",
        module_name="emoji_charades",
        class_name="EmojiCharadesGame",
        storage_filename="emoji_charades.json",
        aliases=(
            "emoji_charades",
            "emoji-charades",
            "emoji",
            "emoji猜词",
            "emoji猜词大作战",
            "表情猜词",
            "表情包猜词",
            "看表情猜词",
        ),
        tags=("对话游戏", "表情", "猜词", "双向出题", "欢乐", "脑洞"),
    ),
    V20ChatGameSpec(
        game_id="daily_quest",
        title_zh="日常心动悬赏",
        module_name="daily_quest",
        class_name="DailyQuestGame",
        storage_filename="daily_quest.json",
        aliases=(
            "daily_quest",
            "daily-quest",
            "quest",
            "日常心动悬赏",
            "心动悬赏",
            "日常悬赏",
            "日常任务",
            "集星打卡",
            "悬赏任务",
        ),
        tags=("对话游戏", "陪伴", "日常", "打卡", "悬赏", "积分兑换"),
    ),
)

V20_CHAT_GAME_IDS: tuple[str, ...] = (
    "number_bomb",
    "would_you_rather",
    "idiom_relay",
    "story_relay",
    "emoji_charades",
    "daily_quest",
)

V20_CHAT_SPECS_BY_ID: Mapping[str, V20ChatGameSpec] = MappingProxyType(
    {spec.game_id: spec for spec in V20_CHAT_GAME_SPECS}
)

V20_CHAT_GAME_ALIASES: Mapping[str, str] = MappingProxyType(
    {
        alias.strip().lower(): spec.game_id
        for spec in V20_CHAT_GAME_SPECS
        for alias in (spec.game_id, spec.title_zh, *spec.aliases)
        if alias and alias.strip()
    }
)

_CHAT_CLASS_NAME_TO_ID: Mapping[str, str] = MappingProxyType(
    {spec.class_name: spec.game_id for spec in V20_CHAT_GAME_SPECS}
)

_CHAT_CLASS_CACHE: dict[str, type[BaseChatGame]] = {}


def clear_v20_chat_class_cache() -> None:
    """Clear the cached chat-game classes (primarily for tests/reloads)."""
    _CHAT_CLASS_CACHE.clear()


def load_v20_chat_game_class(game_id: str) -> type[BaseChatGame]:
    """Lazily import and return the ``BaseChatGame`` subclass for ``game_id``."""
    key = str(game_id or "").strip()
    spec = V20_CHAT_SPECS_BY_ID.get(key)
    if spec is None:
        raise ValueError(f"未知的 v0.20.0 对话游戏：{game_id}")
    cached = _CHAT_CLASS_CACHE.get(key)
    if cached is not None:
        return cached
    pkg = __package__ or "chat_games_v20"
    mod_target = (
        spec.module_name
        if spec.module_name.startswith(".")
        else f".{spec.module_name}"
    )
    module = importlib.import_module(mod_target, package=pkg)
    cls = getattr(module, spec.class_name)
    _CHAT_CLASS_CACHE[key] = cls
    return cls


def _instantiate_chat_game(
    cls: type[BaseChatGame],
    spec: V20ChatGameSpec,
    base_dir: Path,
) -> BaseChatGame:
    """Instantiate a v0.20 chat game, adapting ``storage_path`` vs ``data_dir``."""
    storage_file = base_dir / spec.storage_filename
    try:
        sig = inspect.signature(cls.__init__)
        params = [
            p
            for name, p in sig.parameters.items()
            if name != "self"
            and p.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ]
        if params and params[0].name == "data_dir":
            return cls(base_dir)  # type: ignore[call-arg]
    except (TypeError, ValueError):
        pass
    return cls(storage_file)  # type: ignore[call-arg]


def create_v20_chat_game(
    game_id: str,
    data_dir: Path | str,
) -> BaseChatGame:
    """Instantiate a single v0.20.0 chat-native game backed under ``data_dir``."""
    key = str(game_id or "").strip()
    spec = V20_CHAT_SPECS_BY_ID.get(key)
    if spec is None:
        raise ValueError(f"未知的 v0.20.0 对话游戏：{game_id}")
    cls = load_v20_chat_game_class(key)
    return _instantiate_chat_game(cls, spec, Path(data_dir))


def create_v20_chat_games(
    data_dir: Path | str,
    *,
    strict: bool = False,
) -> list[BaseChatGame]:
    """Instantiate all available v0.20.0 chat-native games in canonical order.

    When ``strict=False`` (default), modules that have not been written yet are
    safely skipped; internal import errors inside an existing module still
    propagate. When ``strict=True``, all 6 modules must exist and instantiate.
    """
    base_dir = Path(data_dir)
    pkg = __package__ or "chat_games_v20"
    instances: list[BaseChatGame] = []
    for game_id in V20_CHAT_GAME_IDS:
        spec = V20_CHAT_SPECS_BY_ID[game_id]
        expected_fqn = f"{pkg}.{spec.module_name}"
        try:
            cls = load_v20_chat_game_class(game_id)
        except ModuleNotFoundError as exc:
            if not strict and exc.name in {expected_fqn, spec.module_name}:
                continue
            raise
        instances.append(_instantiate_chat_game(cls, spec, base_dir))
    return instances


def __getattr__(name: str) -> Any:
    """Lazily resolve any registered v0.20.0 chat-game class by class name."""
    game_id = _CHAT_CLASS_NAME_TO_ID.get(name)
    if game_id is not None:
        return load_v20_chat_game_class(game_id)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted({*__all__, *_CHAT_CLASS_NAME_TO_ID.keys()})


__all__ = [
    "V20ChatGameSpec",
    "V20_CHAT_GAME_ALIASES",
    "V20_CHAT_GAME_IDS",
    "V20_CHAT_GAME_SPECS",
    "V20_CHAT_SPECS_BY_ID",
    "clear_v20_chat_class_cache",
    "create_v20_chat_game",
    "create_v20_chat_games",
    "load_v20_chat_game_class",
]
