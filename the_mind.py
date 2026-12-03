from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

MindPhase = Literal["playing", "finished"]
MindSignal = Literal["very_low", "low", "mid", "high", "wait", "go"]

VALID_SIGNALS: tuple[MindSignal, ...] = (
    "very_low",
    "low",
    "mid",
    "high",
    "wait",
    "go",
)

SIGNAL_LABELS: dict[MindSignal, str] = {
    "very_low": "很小",
    "low": "偏小",
    "mid": "居中",
    "high": "偏大",
    "wait": "等等我",
    "go": "你先出",
}

_SIGNAL_THRESHOLDS: dict[str, tuple[int, int]] = {
    # (absolute_bot_ceiling, delta_from_pile_top_ceiling)
    "very_low": (14, 6),
    "low": (30, 11),
    "mid": (52, 16),
    "high": (76, 24),
}


def normalize_signal(value: Any) -> MindSignal:
    raw = str(value or "").strip().lower()
    aliases: dict[str, MindSignal] = {
        "very_low": "very_low",
        "很小": "very_low",
        "low": "low",
        "偏小": "low",
        "mid": "mid",
        "居中": "mid",
        "high": "high",
        "偏大": "high",
        "wait": "wait",
        "等等我": "wait",
        "go": "go",
        "你先出": "go",
    }
    signal = aliases.get(raw)
    if signal is None:
        raise ValueError("无效的心灵信号，可选：very_low / low / mid / high / wait / go")
    return signal


@dataclass(slots=True)
class TheMindGame:
    """Co-op 1v1 ascending-card telepathy game (100% deterministic, 0 LLM tokens)."""

    difficulty: Difficulty = "normal"
    max_level: int = 6
    max_lives: int = 3
    max_stars: int = 2
    level: int = 1
    lives: int = 3
    stars: int = 2
    phase: MindPhase = "playing"
    coop_won: bool = False
    winner: str = ""
    pile: list[int] = field(default_factory=list)
    human_hand: list[int] = field(default_factory=list)
    bot_hand: list[int] = field(default_factory=list)
    cards_played_clean: int = 0
    mistakes_total: int = 0
    perfect_levels: int = 0
    level_mistake: bool = False
    last_signal: str = ""
    bot_status_text: str = "深呼吸，感受彼此的节奏——准备好就出牌或发个默契信号吧！"
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.max_level = max(4, min(int(self.max_level), 10))
        self.max_lives = max(1, min(int(self.max_lives), 5))
        self.max_stars = max(0, min(int(self.max_stars), 4))
        self.lives = self.max_lives
        self.stars = self.max_stars
        self.level = 1
        if not self.human_hand and not self.bot_hand:
            self._deal_level(1)

    @property
    def finished(self) -> bool:
        return self.phase == "finished"

    @property
    def draw(self) -> bool:
        return False

    @property
    def pile_top(self) -> int:
        return self.pile[-1] if self.pile else 0

    @property
    def sync_rate(self) -> int:
        total_weight = self.cards_played_clean + self.mistakes_total * 2
        if total_weight <= 0:
            return 100
        return max(0, min(100, round((self.cards_played_clean / total_weight) * 100)))

    def _deal_level(self, level: int) -> None:
        rng = secrets.SystemRandom()
        drawn = rng.sample(range(1, 101), level * 2)
        self.human_hand = sorted(drawn[:level])
        self.bot_hand = sorted(drawn[level:])
        self.pile = []
        self.level_mistake = False
        self.last_signal = ""
        self.bot_status_text = self._bot_ambient_vibe()

    def _bot_ambient_vibe(self) -> str:
        """Return a warm, zero-leak vibe hint based ONLY on Bot's own lowest card & pile_top."""
        if self.finished:
            return "本局已经尘埃落定啦！"
        if not self.bot_hand:
            return "我手里已经空啦，剩下的数字全部交给你安心收尾！"
        gap = self.bot_hand[0] - self.pile_top
        if gap <= 8:
            return "我感觉自己手里的下一张离牌堆非常近，随时可以「你先出」让我接力~"
        if gap <= 20:
            return "我这边节奏稳稳的，你可以发个大小信号我们再对一下频！"
        return "我手里的牌感觉偏后段，你可以放心先出或告诉我你的区间~"

    def play_lowest(self) -> dict[str, Any]:
        """Human plays their lowest card onto the ascending center pile."""
        if self.finished:
            raise ValueError("本局心灵感应已经结束")
        if not self.human_hand:
            raise ValueError("你手里已经没有牌了，发「你先出」让 Bot 收尾吧")

        card = self.human_hand.pop(0)
        skipped_bot = [item for item in self.bot_hand if item < card]
        mistake = bool(skipped_bot)

        if mistake:
            self.bot_hand = [item for item in self.bot_hand if item >= card]
            self.pile.extend(sorted([*skipped_bot, card]))
            self.lives = max(0, self.lives - 1)
            self.mistakes_total += 1
            self.level_mistake = True
            skipped_str = "、".join(str(x) for x in skipped_bot)
            self.bot_status_text = (
                f"哎呀！我手里还压着更小的 {skipped_str}，差一点点就完全同频啦！"
            )
            if self.lives <= 0:
                self.phase = "finished"
                self.coop_won = False
                self.winner = "failed"
        else:
            self.pile.append(card)
            self.cards_played_clean += 1

        auto_played_bot: list[int] = []
        if not self.finished and not self.human_hand and self.bot_hand:
            # Human emptied hand safely; Bot's remaining cards are strictly > pile_top!
            auto_played_bot = list(self.bot_hand)
            self.pile.extend(auto_played_bot)
            self.cards_played_clean += len(auto_played_bot)
            self.bot_hand.clear()

        level_cleared = False
        cleared_level = self.level
        if not self.finished and not self.human_hand and not self.bot_hand:
            level_cleared = True
            self._complete_level()
        elif not self.finished and not mistake:
            self.bot_status_text = self._bot_ambient_vibe()

        event: dict[str, Any] = {
            "type": "play_lowest",
            "actor": "human",
            "card": card,
            "mistake": mistake,
            "skipped_cards": skipped_bot,
            "auto_played_bot": auto_played_bot,
            "level_cleared": level_cleared,
            "cleared_level": cleared_level if level_cleared else 0,
            "level": self.level,
            "lives": self.lives,
            "stars": self.stars,
            "pile_top": self.pile_top,
            "sync_rate": self.sync_rate,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)
        return dict(event)

    def send_signal(self, signal: str) -> dict[str, Any]:
        """Human shares an intuition cue; Bot decides deterministically without peeking at human_hand."""
        if self.finished:
            raise ValueError("本局心灵感应已经结束")
        norm = normalize_signal(signal)
        self.last_signal = norm

        bot_played = False
        bot_card: int | None = None
        mistake = False
        skipped_human: list[int] = []
        level_cleared = False
        cleared_level = self.level

        if norm == "wait":
            self.bot_status_text = "收到「等等我」！我先按兵不动，等你出牌~"
        elif not self.bot_hand:
            self.bot_status_text = "我这边已经没有手牌啦，轮到你出牌收尾！"
        else:
            should_play = False
            if norm == "go":
                should_play = True
            else:
                abs_limit, gap_limit = _SIGNAL_THRESHOLDS[norm]
                bot_low = self.bot_hand[0]
                gap = bot_low - self.pile_top
                # Difficulty lightly tunes Bot's boldness (strictly without seeing human_hand!).
                offset = {"easy": -3, "normal": 0, "hard": 2}[self.difficulty]
                should_play = (
                    bot_low <= (abs_limit + offset)
                    or gap <= max(3, gap_limit + offset)
                )

            if should_play:
                bot_played = True
                bot_card = self.bot_hand.pop(0)
                skipped_human = [item for item in self.human_hand if item < bot_card]
                if skipped_human:
                    mistake = True
                    self.human_hand = [
                        item for item in self.human_hand if item >= bot_card
                    ]
                    self.pile.extend(sorted([*skipped_human, bot_card]))
                    self.lives = max(0, self.lives - 1)
                    self.mistakes_total += 1
                    self.level_mistake = True
                    skipped_str = "、".join(str(x) for x in skipped_human)
                    self.bot_status_text = (
                        f"呜哇！我出了 {bot_card}，没想到你还藏着更小的 {skipped_str}，下次更稳一点！"
                    )
                    if self.lives <= 0:
                        self.phase = "finished"
                        self.coop_won = False
                        self.winner = "failed"
                else:
                    self.pile.append(bot_card)
                    self.cards_played_clean += 1
                    self.bot_status_text = f"漂亮！我稳稳接住了 {bot_card}，节奏超顺！"

                if not self.finished and not self.human_hand and self.bot_hand:
                    # If human hand emptied on a mistake/drain, Bot drains remaining safely.
                    self.pile.extend(self.bot_hand)
                    self.cards_played_clean += len(self.bot_hand)
                    self.bot_hand.clear()

                if not self.finished and not self.human_hand and not self.bot_hand:
                    level_cleared = True
                    self._complete_level()
                elif not self.finished and not mistake and not self.bot_hand:
                    self.bot_status_text = (
                        f"我出了 {bot_card}，手牌清空啦！剩下的全交给你安心打出~"
                    )
            else:
                self.bot_status_text = (
                    f"收到「{SIGNAL_LABELS[norm]}」，感觉我的牌比你大，你先出吧！"
                )

        event: dict[str, Any] = {
            "type": "signal",
            "actor": "human",
            "signal": norm,
            "signal_label": SIGNAL_LABELS[norm],
            "bot_played": bot_played,
            "bot_card": bot_card,
            "mistake": mistake,
            "skipped_cards": skipped_human,
            "level_cleared": level_cleared,
            "cleared_level": cleared_level if level_cleared else 0,
            "level": self.level,
            "lives": self.lives,
            "stars": self.stars,
            "pile_top": self.pile_top,
            "sync_rate": self.sync_rate,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)
        return dict(event)

    def use_star(self) -> dict[str, Any]:
        """Spend 1 Throwing Star to safely discard & reveal both sides' lowest cards."""
        if self.finished:
            raise ValueError("本局心灵感应已经结束")
        if self.stars <= 0:
            raise ValueError("飞镖已经用完啦")

        self.stars -= 1
        human_discarded = self.human_hand.pop(0) if self.human_hand else None
        bot_discarded = self.bot_hand.pop(0) if self.bot_hand else None
        discarded = sorted(
            item for item in (human_discarded, bot_discarded) if item is not None
        )
        self.pile.extend(discarded)
        self.pile.sort()
        self.cards_played_clean += len(discarded)

        if human_discarded is not None and bot_discarded is not None:
            self.bot_status_text = (
                f"飞镖命中！安全同步弃掉了你的 {human_discarded} 和我的 {bot_discarded}！"
            )
        elif bot_discarded is not None:
            self.bot_status_text = f"飞镖命中！安全弃掉了我手里的 {bot_discarded}！"
        elif human_discarded is not None:
            self.bot_status_text = f"飞镖命中！安全弃掉了你手里的 {human_discarded}！"

        auto_played_bot: list[int] = []
        if not self.human_hand and self.bot_hand:
            auto_played_bot = list(self.bot_hand)
            self.pile.extend(auto_played_bot)
            self.cards_played_clean += len(auto_played_bot)
            self.bot_hand.clear()

        level_cleared = False
        cleared_level = self.level
        if not self.human_hand and not self.bot_hand:
            level_cleared = True
            self._complete_level()

        event: dict[str, Any] = {
            "type": "use_star",
            "actor": "human",
            "human_discarded": human_discarded,
            "bot_discarded": bot_discarded,
            "auto_played_bot": auto_played_bot,
            "level_cleared": level_cleared,
            "cleared_level": cleared_level if level_cleared else 0,
            "level": self.level,
            "lives": self.lives,
            "stars": self.stars,
            "pile_top": self.pile_top,
            "sync_rate": self.sync_rate,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)
        return dict(event)

    def resign_human(self) -> None:
        if self.finished:
            raise ValueError("本局心灵感应已经结束")
        self.phase = "finished"
        self.coop_won = False
        self.winner = "failed"
        self.bot_status_text = "本局先休息一下，下次再来挑战百分百同频！"
        event: dict[str, Any] = {
            "type": "resign",
            "actor": "human",
            "finished": True,
            "coop_won": False,
            "winner": "failed",
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)

    def snapshot(self, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return strictly privacy-safe snapshot (NEVER leaks bot_hand while active!)."""
        data: dict[str, Any] = {
            "kind": "the_mind",
            "phase": self.phase,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "level": self.level,
            "max_level": self.max_level,
            "lives": self.lives,
            "max_lives": self.max_lives,
            "stars": self.stars,
            "max_stars": self.max_stars,
            "sync_rate": self.sync_rate,
            "perfect_levels": self.perfect_levels,
            "pile": list(self.pile),
            "pile_top": self.pile_top,
            "human_hand": (
                list(self.human_hand) if (viewer_is_player or self.finished) else []
            ),
            "human_card_count": len(self.human_hand),
            "bot_card_count": len(self.bot_hand),
            "last_signal": self.last_signal,
            "bot_status_text": self.bot_status_text,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-60:]],
        }
        if self.finished:
            data["bot_hand"] = list(self.bot_hand)
        return data

    public_snapshot = snapshot

    def _complete_level(self) -> None:
        if not self.level_mistake:
            self.perfect_levels += 1
        if self.level >= self.max_level:
            self.phase = "finished"
            self.coop_won = True
            self.winner = "team"
            self.bot_status_text = (
                f"太不可思议了！我们携手通关了全部 {self.max_level} 层，真正的百步同频！"
            )
            return

        completed = self.level
        # Classic The Mind milestone replenishment (bounded by max_lives / max_stars).
        if completed in {2, 5} and self.stars < self.max_stars:
            self.stars += 1
        if completed in {3, 6} and self.lives < self.max_lives:
            self.lives += 1

        self.level += 1
        self._deal_level(self.level)
        self.bot_status_text = (
            f"第 {completed} 层完美通关！进入第 {self.level} 层，继续保持默契吧~"
        )

    def _append_history(self, event: dict[str, Any]) -> None:
        self.history.append(dict(event))
        del self.history[:-80]
