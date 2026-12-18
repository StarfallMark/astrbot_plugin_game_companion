"""Modular v0.20.0 WebUI game engines package (32 games, Constellations LXIII–XCIV).

Individual game modules are loaded lazily via :func:`load_v20_game_class`,
:func:`all_v20_game_classes`, or PEP 562 attribute access so importing this
package never causes eager circular imports or fails on partial builds.
"""

from __future__ import annotations

from typing import Any

from .base import (
    DEFAULT_EVENT_LIMIT,
    VALID_DIFFICULTIES,
    VALID_V20_CATEGORIES,
    VALID_V20_KINDS,
    V20_ALIAS_MAP,
    V20_ALL_GAMES,
    V20_CATEGORY_LABELS,
    V20_DUEL_GAMES,
    V20_FRONTEND_BUNDLES,
    V20_GAME_SPECS,
    V20_MULTI_GAMES,
    V20_SPECS_BY_TYPE,
    Difficulty,
    V20DuelProtocol,
    V20GameCategory,
    V20GameKind,
    V20GameSpec,
    V20MultiProtocol,
    _CLASS_NAME_TO_TYPE,
    all_v20_game_classes,
    clamp_int,
    clear_v20_class_cache,
    get_v20_spec,
    is_strict_int,
    load_v20_game_class,
    normalize_difficulty,
    push_event,
    search_v20_specs,
    v20_duel_game_classes,
    v20_multi_game_classes,
)


def __getattr__(name: str) -> Any:
    """Lazily resolve any registered v0.20.0 engine class by class name."""
    game_type = _CLASS_NAME_TO_TYPE.get(name)
    if game_type is not None:
        return load_v20_game_class(game_type)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted({*__all__, *_CLASS_NAME_TO_TYPE.keys()})


__all__ = [
    "DEFAULT_EVENT_LIMIT",
    "Difficulty",
    "VALID_DIFFICULTIES",
    "VALID_V20_CATEGORIES",
    "VALID_V20_KINDS",
    "V20DuelProtocol",
    "V20GameCategory",
    "V20GameKind",
    "V20GameSpec",
    "V20MultiProtocol",
    "V20_ALIAS_MAP",
    "V20_ALL_GAMES",
    "V20_CATEGORY_LABELS",
    "V20_DUEL_GAMES",
    "V20_FRONTEND_BUNDLES",
    "V20_GAME_SPECS",
    "V20_MULTI_GAMES",
    "V20_SPECS_BY_TYPE",
    "all_v20_game_classes",
    "clamp_int",
    "clear_v20_class_cache",
    "get_v20_spec",
    "is_strict_int",
    "load_v20_game_class",
    "normalize_difficulty",
    "push_event",
    "search_v20_specs",
    "v20_duel_game_classes",
    "v20_multi_game_classes",
]
