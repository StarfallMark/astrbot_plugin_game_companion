from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

RouletteActor = Literal["human", "bot"]
RoulettePhase = Literal["playing", "finished"]
ShellType = Literal["live", "blank"]
ItemKey = Literal["magnifier", "ejector", "handcuff", "overload", "medkit"]

MIN_HP = 3
MAX_HP = 6
MAX_ITEMS = 8
MIN_CHAMBER_SIZE = 3
MAX_CHAMBER_SIZE = 8
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

ITEM_KEYS: tuple[ItemKey, ...] = (
    "magnifier",
    "ejector",
    "handcuff",
    "overload",
    "medkit",
)

ITEM_DEFS: dict[ItemKey, dict[str, str]] = {
    "magnifier": {
        "key": "magnifier",
        "name": "透视镜",
        "desc": "秘密查看当前膛内最前面一发弹药（仅自己可见）",
        "icon": "search",
    },
    "ejector": {
        "key": "ejector",
        "name": "退膛器",
        "desc": "安全退出并公开当前膛内最前面一发弹药",
        "icon": "arrow-up-from-line",
    },
    "handcuff": {
        "key": "handcuff",
        "name": "定身锁",
        "desc": "跳过对手的下一回合（不可叠加）",
        "icon": "lock",
    },
    "overload": {
        "key": "overload",
        "name": "过载",
        "desc": "本回合下一次实弹射击伤害翻倍（2点）",
        "icon": "zap",
    },
    "medkit": {
        "key": "medkit",
        "name": "急救晶",
        "desc": "恢复 1 点护盾值（不超过上限）",
        "icon": "heart-pulse",
    },
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _secure_shuffle(items: list[Any]) -> None:
    """In-place Fisher-Yates shuffle backed by ``secrets``."""
    for idx in range(len(items) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        items[idx], items[swap] = items[swap], items[idx]


def generate_chamber() -> list[ShellType]:
    """Generate a shuffled 3..8 shell chamber with at least 1 live and 1 blank."""
    size = MIN_CHAMBER_SIZE + secrets.randbelow(MAX_CHAMBER_SIZE - MIN_CHAMBER_SIZE + 1)
    # Keep live/blank balance exciting: at least 1 live, at least 1 blank.
    max_live = size - 1
    min_live = max(1, size // 3)
    live_count = min_live + secrets.randbelow(max(1, max_live - min_live + 1))
    live_count = max(1, min(live_count, size - 1))
    shells: list[ShellType] = ["live"] * live_count + ["blank"] * (size - live_count)
    _secure_shuffle(shells)
    return shells


def deal_items(count: int) -> list[ItemKey]:
    """Deal ``count`` random items using ``secrets``."""
    return [ITEM_KEYS[secrets.randbelow(len(ITEM_KEYS))] for _ in range(count)]


@dataclass(slots=True)
class FateRouletteGame:
    """Authoritative 1v1 Fate Roulette (命运轮盘 / 恶魔轮盘) engine.

    Privacy invariants:
    - Chamber shell sequence is NEVER exposed in ``snapshot()``.
    - ``peeked_shell`` is exposed ONLY when ``viewer_is_player=True`` and the
      human player used ``magnifier`` on the current top shell (never leaks
      Bot's peek or chamber order, and spectators always see ``""``).
    """

    difficulty: Difficulty = "normal"
    starting_hp: int = 4
    first_actor: Literal["human", "bot", "random"] = "human"
    phase: RoulettePhase = "playing"
    round_number: int = 1
    turn: RouletteActor = "human"
    winner: RouletteActor | None = None
    draw: bool = False
    max_hp: int = 4
    human_hp: int = 4
    bot_hp: int = 4
    chamber_size: int = 0
    human_items: list[ItemKey] = field(default_factory=list)
    bot_items: list[ItemKey] = field(default_factory=list)
    human_handcuffed: bool = False
    bot_handcuffed: bool = False
    overloaded: bool = False
    action_seq: int = 0
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _chamber: list[ShellType] = field(default_factory=list, repr=False)
    _human_peek: str = field(default="", repr=False)
    _bot_peek: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        hp = max(MIN_HP, min(int(self.starting_hp), MAX_HP))
        self.starting_hp = hp
        self.max_hp = hp
        self.human_hp = hp
        self.bot_hp = hp

        if self.first_actor == "random":
            starter: RouletteActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        if self._chamber:
            validated: list[ShellType] = []
            for shell in self._chamber:
                if shell not in {"live", "blank"}:
                    raise ValueError("弹药类型必须是 live 或 blank")
                validated.append(shell)
            self._chamber = validated
            self.chamber_size = len(validated)
        else:
            self._chamber = generate_chamber()
            self.chamber_size = len(self._chamber)

        if not self.human_items:
            self.human_items = deal_items(2)
        else:
            self.human_items = self._validate_items(self.human_items)

        if not self.bot_items:
            self.bot_items = deal_items(2)
        else:
            self.bot_items = self._validate_items(self.bot_items)

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None

    @property
    def shells_remaining(self) -> int:
        return len(self._chamber)

    @property
    def live_remaining(self) -> int:
        return sum(1 for shell in self._chamber if shell == "live")

    @property
    def blank_remaining(self) -> int:
        return sum(1 for shell in self._chamber if shell == "blank")

    def use_item(self, actor: RouletteActor, slot_index: int) -> dict[str, Any]:
        """Use one tactical item from ``actor``'s tray without ending their turn."""
        self._require_turn(actor)
        if not _is_strict_int(slot_index):
            raise ValueError("道具槽位必须是整数")
        tray = self.human_items if actor == "human" else self.bot_items
        if not (0 <= slot_index < len(tray)):
            raise ValueError("道具槽位超出范围")

        item = tray[slot_index]
        event: dict[str, Any] = {
            "action": "use_item",
            "actor": actor,
            "item": item,
            "item_name": ITEM_DEFS[item]["name"],
            "round_number": self.round_number,
        }

        if item == "magnifier":
            if not self._chamber:
                raise ValueError("当前弹膛为空，无法透视")
            already = self._human_peek if actor == "human" else self._bot_peek
            if already:
                raise ValueError("已经查看过当前膛内最前方的弹药，无需重复使用")
            top_shell = self._chamber[0]
            if actor == "human":
                self._human_peek = top_shell
            else:
                self._bot_peek = top_shell
            # Strictly omit top_shell from public event/history to preserve privacy!
            event["effect"] = "peeked"

        elif item == "ejector":
            if not self._chamber:
                raise ValueError("当前弹膛为空，无法退膛")
            ejected = self._chamber.pop(0)
            self._human_peek = ""
            self._bot_peek = ""
            event["ejected_shell"] = ejected
            event["reloaded"] = False
            if not self._chamber:
                self._reload_chamber()
                event["reloaded"] = True
                event["new_round_number"] = self.round_number
                event["live_remaining"] = self.live_remaining
                event["blank_remaining"] = self.blank_remaining

        elif item == "handcuff":
            if actor == "human":
                if self.bot_handcuffed:
                    raise ValueError("对手已经被定身锁束缚，不能重复叠加")
                self.bot_handcuffed = True
            else:
                if self.human_handcuffed:
                    raise ValueError("玩家已经被定身锁束缚，不能重复叠加")
                self.human_handcuffed = True
            event["effect"] = "handcuffed"

        elif item == "overload":
            if self.overloaded:
                raise ValueError("当前回合已经处于过载状态")
            self.overloaded = True
            event["effect"] = "overloaded"

        elif item == "medkit":
            current_hp = self.human_hp if actor == "human" else self.bot_hp
            if current_hp >= self.max_hp:
                raise ValueError("护盾已满，无需使用急救晶")
            if actor == "human":
                self.human_hp = min(self.max_hp, self.human_hp + 1)
                event["hp_after"] = self.human_hp
            else:
                self.bot_hp = min(self.max_hp, self.bot_hp + 1)
                event["hp_after"] = self.bot_hp
            event["effect"] = "healed"

        tray.pop(slot_index)
        self._record_event(event)
        return dict(event)

    def shoot(self, actor: RouletteActor, target: str) -> dict[str, Any]:
        """Fire the top shell at ``target`` (``"self"``, ``"opponent"``, ``"human"``, or ``"bot"``)."""
        self._require_turn(actor)
        if not self._chamber:
            self._reload_chamber()

        target_actor, target_relation = self._resolve_target(actor, target)
        shell = self._chamber.pop(0)
        self._human_peek = ""
        self._bot_peek = ""

        was_overloaded = self.overloaded
        self.overloaded = False
        damage = (2 if was_overloaded else 1) if shell == "live" else 0

        if damage > 0:
            if target_actor == "human":
                self.human_hp = max(0, self.human_hp - damage)
            else:
                self.bot_hp = max(0, self.bot_hp - damage)

        kept_turn = False
        skipped_opponent = False
        reloaded = False

        if self.human_hp <= 0:
            self.phase = "finished"
            self.winner = "bot"
        elif self.bot_hp <= 0:
            self.phase = "finished"
            self.winner = "human"
        else:
            if target_relation == "self" and shell == "blank":
                kept_turn = True
                self.turn = actor
            else:
                opponent: RouletteActor = "bot" if actor == "human" else "human"
                if opponent == "bot" and self.bot_handcuffed:
                    self.bot_handcuffed = False
                    skipped_opponent = True
                    self.turn = actor
                elif opponent == "human" and self.human_handcuffed:
                    self.human_handcuffed = False
                    skipped_opponent = True
                    self.turn = actor
                else:
                    self.turn = opponent

            if not self._chamber:
                self._reload_chamber()
                reloaded = True

        event: dict[str, Any] = {
            "action": "shoot",
            "actor": actor,
            "target": target_relation,
            "target_actor": target_actor,
            "shell": shell,
            "damage": damage,
            "overloaded": was_overloaded,
            "kept_turn": kept_turn,
            "skipped_opponent": skipped_opponent,
            "reloaded": reloaded,
            "human_hp": self.human_hp,
            "bot_hp": self.bot_hp,
            "round_number": self.round_number,
            "finished": self.finished,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> None:
        """Forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局命运轮盘已经结束")
        self.phase = "finished"
        self.winner = "bot"
        self._human_peek = ""
        self._bot_peek = ""
        self._record_event({"action": "resign", "actor": "human", "winner": "bot"})

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Choose a deterministic Bot item use or shot using ONLY public counts + Bot's own peek."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的回合")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        live = self.live_remaining
        total = self.shells_remaining
        if self._bot_peek == "live":
            p_live = 1.0
        elif self._bot_peek == "blank":
            p_live = 0.0
        else:
            p_live = (live / total) if total > 0 else 0.5

        def find_item(key: ItemKey) -> int | None:
            for idx, item in enumerate(self.bot_items):
                if item == key:
                    return idx
            return None

        # 1. Medkit when injured
        med_idx = find_item("medkit")
        if med_idx is not None and self.bot_hp < self.max_hp:
            if level != "easy" or rng.random() < 0.72:
                return {"action": "use_item", "slot_index": med_idx}

        # 2. Magnifier when next shell is uncertain
        mag_idx = find_item("magnifier")
        if mag_idx is not None and not self._bot_peek and 0.0 < p_live < 1.0:
            if level != "easy" or rng.random() < 0.55:
                return {"action": "use_item", "slot_index": mag_idx}

        # 3. Handcuff opponent to lock momentum
        cuff_idx = find_item("handcuff")
        if cuff_idx is not None and not self.human_handcuffed and total >= 2:
            if level == "hard" and (p_live >= 0.5 or find_item("overload") is not None):
                return {"action": "use_item", "slot_index": cuff_idx}
            if level == "normal" and p_live >= 0.5 and rng.random() < 0.8:
                return {"action": "use_item", "slot_index": cuff_idx}
            if level == "easy" and rng.random() < 0.35:
                return {"action": "use_item", "slot_index": cuff_idx}

        # 4. Ejector: dump known blank if overloaded, or collapse dangerous 50/50 at 1 HP
        ej_idx = find_item("ejector")
        if ej_idx is not None and total >= 2:
            if self.overloaded and p_live == 0.0:
                return {"action": "use_item", "slot_index": ej_idx}
            if level == "hard" and not self._bot_peek and self.bot_hp == 1 and 0.3 <= p_live <= 0.65:
                return {"action": "use_item", "slot_index": ej_idx}
            if level == "normal" and not self._bot_peek and p_live == 0.5 and rng.random() < 0.4:
                return {"action": "use_item", "slot_index": ej_idx}

        # 5. Overload when live shell is guaranteed or highly probable
        ov_idx = find_item("overload")
        if ov_idx is not None and not self.overloaded:
            if p_live >= 0.99:
                return {"action": "use_item", "slot_index": ov_idx}
            if level == "hard" and p_live >= 0.67 and self.human_hp <= 2:
                return {"action": "use_item", "slot_index": ov_idx}
            if level == "easy" and p_live >= 0.6 and rng.random() < 0.5:
                return {"action": "use_item", "slot_index": ov_idx}

        # 6. Shoot target selection
        if p_live >= 0.99:
            return {"action": "shoot", "target": "opponent"}
        if p_live <= 0.01:
            if level == "easy" and rng.random() < 0.15:
                return {"action": "shoot", "target": "opponent"}
            return {"action": "shoot", "target": "self"}

        if level == "hard":
            threshold = 0.45 if self.overloaded else 0.5
            target = "opponent" if p_live >= threshold else "self"
            return {"action": "shoot", "target": target}
        if level == "normal":
            if p_live > 0.5:
                return {"action": "shoot", "target": "opponent"}
            if p_live < 0.5:
                return {"action": "shoot", "target": "self"}
            return {"action": "shoot", "target": "opponent" if (self.overloaded or rng.random() < 0.6) else "self"}

        # Easy: slightly looser intuition
        target = "opponent" if (p_live >= 0.45 or rng.random() < 0.4) else "self"
        return {"action": "shoot", "target": target}

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe Fate Roulette snapshot (NEVER exposes chamber order or Bot peek)."""
        visible_peek = self._human_peek if (viewer_is_player and not self.finished) else ""
        return {
            "kind": "fate_roulette",
            "phase": self.phase,
            "round_number": self.round_number,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "max_hp": self.max_hp,
            "human_hp": self.human_hp,
            "bot_hp": self.bot_hp,
            "shells_remaining": self.shells_remaining,
            "live_remaining": self.live_remaining,
            "blank_remaining": self.blank_remaining,
            "chamber_size": self.chamber_size,
            "human_items": [
                {"slot": idx, **ITEM_DEFS[key]}
                for idx, key in enumerate(self.human_items)
            ],
            "bot_items": [
                {"slot": idx, **ITEM_DEFS[key]}
                for idx, key in enumerate(self.bot_items)
            ],
            "human_handcuffed": self.human_handcuffed,
            "bot_handcuffed": self.bot_handcuffed,
            "overloaded": self.overloaded,
            "peeked_shell": visible_peek,
            "action_seq": self.action_seq,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-24:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _require_turn(self, actor: RouletteActor) -> None:
        if self.finished:
            raise ValueError("本局命运轮盘已经结束")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方行动")

    @staticmethod
    def _validate_items(items: list[ItemKey]) -> list[ItemKey]:
        validated: list[ItemKey] = []
        for item in items[:MAX_ITEMS]:
            if item not in ITEM_DEFS:
                raise ValueError(f"未知道具：{item}")
            validated.append(item)
        return validated

    @staticmethod
    def _resolve_target(
        actor: RouletteActor, target: str
    ) -> tuple[RouletteActor, Literal["self", "opponent"]]:
        raw = str(target or "").strip().lower()
        opponent: RouletteActor = "bot" if actor == "human" else "human"
        if raw == "self" or raw == actor:
            return actor, "self"
        if raw == "opponent" or raw == opponent:
            return opponent, "opponent"
        raise ValueError("射击目标必须是 self 或 opponent")

    def _reload_chamber(self) -> None:
        self.round_number += 1
        self._chamber = generate_chamber()
        self.chamber_size = len(self._chamber)
        self._human_peek = ""
        self._bot_peek = ""
        self.overloaded = False
        grant = 2 + secrets.randbelow(2)  # 2 or 3 fresh items per side
        if len(self.human_items) < MAX_ITEMS:
            space = MAX_ITEMS - len(self.human_items)
            self.human_items.extend(deal_items(min(grant, space)))
        if len(self.bot_items) < MAX_ITEMS:
            space = MAX_ITEMS - len(self.bot_items)
            self.bot_items.extend(deal_items(min(grant, space)))

    def _public_state_after(self) -> dict[str, Any]:
        """Privacy-safe per-step frame for staged Bot replay (NEVER exposes chamber or peeks)."""
        return {
            "round_number": self.round_number,
            "turn": self.turn,
            "human_hp": self.human_hp,
            "bot_hp": self.bot_hp,
            "shells_remaining": self.shells_remaining,
            "live_remaining": self.live_remaining,
            "blank_remaining": self.blank_remaining,
            "chamber_size": self.chamber_size,
            "overloaded": self.overloaded,
            "human_handcuffed": self.human_handcuffed,
            "bot_handcuffed": self.bot_handcuffed,
            "human_items": [
                {"slot": idx, **ITEM_DEFS[key]}
                for idx, key in enumerate(self.human_items)
            ],
            "bot_items": [
                {"slot": idx, **ITEM_DEFS[key]}
                for idx, key in enumerate(self.bot_items)
            ],
            "finished": self.finished,
            "winner": self.winner,
        }

    def _record_event(self, event: dict[str, Any]) -> None:
        self.action_seq += 1
        event["seq"] = self.action_seq
        event["state_after"] = self._public_state_after()
        self.last_event = dict(event)
        self.history.append(dict(event))
        del self.history[:-48]
