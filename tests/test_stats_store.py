from __future__ import annotations

import json
import re
import threading
from pathlib import Path

import pytest

from astrbot_plugin_game_companion.stats_store import (
    ALL_GAME_TYPES,
    BADGE_DEFINITIONS,
    GAME_LABELS,
    PlayerStatsStore,
)

PLUGIN_ROOT = Path(__file__).resolve().parents[1]


def test_badge_definitions_and_lucide_icons_contract() -> None:
    assert len(ALL_GAME_TYPES) == 25
    assert set(GAME_LABELS) == set(ALL_GAME_TYPES)
    assert len(BADGE_DEFINITIONS) == 28

    expected_ids = {
        "first_win",
        "streak_3",
        "streak_5",
        "veteran_20",
        "polymath_5",
        "grandmaster_10",
        "gomoku_master",
        "xiangqi_general",
        "othello_flip",
        "connect4_drop",
        "liars_bluff",
        "battleship_admiral",
        "mastermind_cracker",
        "blackjack_21",
        "detective_soup",
        "telepathy_20q",
        "fate_survivor",
        "ludo_ace",
        "liars_bar_shark",
        "ghost_dodger",
        "custom_architect",
        "truth_heart",
        "hanabi_maestro",
        "bomb_squad",
        "dragon_slayer",
        "mine_sweepers",
        "duet_agents",
        "telepathic_sync",
    }
    assert {badge.id for badge in BADGE_DEFINITIONS} == expected_ids

    lucide_bundle = (PLUGIN_ROOT / "web" / "lucide.min.js").read_text(encoding="utf-8")
    for badge in BADGE_DEFINITIONS:
        assert badge.tier in {"bronze", "silver", "gold", "mythic"}
        assert badge.name and badge.desc
        pascal = "".join(part.capitalize() for part in badge.icon.split("-"))
        assert re.search(rf"\b{re.escape(pascal)}\b", lucide_bundle), (
            f"Badge {badge.id} icon '{badge.icon}' ({pascal}) not found in web/lucide.min.js"
        )


def test_anonymous_and_invalid_qq_are_strictly_ignored(tmp_path: Path) -> None:
    store = PlayerStatsStore(tmp_path)

    for bad_qq in ("", "   ", None, "anonymous", "visitor-1", "qq10001", "¹²³⁴⁵", "1" * 33):
        unlocked = store.record_match(bad_qq, "路人", "gomoku", "win")
        assert unlocked == []
        profile = store.get_profile(bad_qq)
        assert profile["bound"] is False
        assert profile["total_games"] == 0
        assert "qq" not in profile

    assert store.player_count == 0
    assert not (tmp_path / "player_stats.json").exists()
    assert "暂未识别" in store.format_qq_summary("")


def test_directory_and_json_file_paths_and_atomic_persistence(tmp_path: Path) -> None:
    # Accepts directory path -> resolves to player_stats.json
    store_dir = PlayerStatsStore(tmp_path)
    assert store_dir.path == tmp_path / "player_stats.json"

    unlocked = store_dir.record_match("10001", "小明", "gomoku", "win", now=1000.0)
    assert {b["id"] for b in unlocked} == {"first_win", "gomoku_master"}
    assert store_dir.path.is_file()
    # No leftover temporary files
    assert list(tmp_path.glob("*.tmp")) == []

    # Reload from explicit .json path
    reloaded = PlayerStatsStore(store_dir.path)
    profile = reloaded.get_profile("10001")
    assert profile["bound"] is True
    assert "qq" not in profile
    assert profile["display_name"] == "小明"
    assert profile["total_games"] == 1
    assert profile["total_wins"] == 1
    assert profile["win_rate"] == 100.0
    assert profile["current_win_streak"] == 1
    assert profile["best_win_streak"] == 1
    assert profile["distinct_games_played"] == 1
    assert profile["unlocked_badge_count"] == 2
    assert profile["total_badge_count"] == 28
    assert set(profile["per_game"]) == set(ALL_GAME_TYPES)
    assert profile["per_game"]["gomoku"]["wins"] == 1
    assert profile["per_game"]["gomoku"]["best_streak"] == 1
    assert profile["per_game"]["gomoku"]["last_result"] == "win"


def test_streaks_win_rate_isolation_and_all_28_badges(tmp_path: Path) -> None:
    store = PlayerStatsStore(tmp_path / "stats.json")
    qq = "20002"
    all_unlocked: list[str] = []

    def play(game_type: str, outcome: str, *, special_flags=None) -> list[str]:
        badges = store.record_match(
            qq,
            "伴游达人",
            game_type,
            outcome,
            special_flags=special_flags,
        )
        ids = [b["id"] for b in badges]
        # Every badge unlocks at most once!
        assert not (set(ids) & set(all_unlocked))
        all_unlocked.extend(ids)
        return ids

    # 5 consecutive wins across 5 distinct games -> first_win, streak_3, streak_5, polymath_5 + 5 game badges
    assert set(play("gomoku", "win")) == {"first_win", "gomoku_master"}
    assert set(play("xiangqi", "win")) == {"xiangqi_general"}
    assert set(play("othello", "win")) == {"streak_3", "othello_flip"}
    assert set(play("connect4", "win")) == {"connect4_drop"}
    assert set(play("liars_dice", "win")) == {"streak_5", "polymath_5", "liars_bluff"}

    # Draw resets current_win_streak without losing best_win_streak; blackjack special flag still unlocks blackjack_21
    assert set(
        play("blackjack", "draw", special_flags={"natural_blackjack"})
    ) == {"blackjack_21"}
    profile = store.get_profile(qq)
    assert profile["current_win_streak"] == 0
    assert profile["best_win_streak"] == 5

    # Win remaining v0.4.0 signature games (10th distinct game -> grandmaster_10)
    assert set(play("battleship", "win")) == {"battleship_admiral"}
    assert set(play("mastermind", "win")) == {"mastermind_cracker"}
    assert set(play("turtle_soup", "win")) == {"detective_soup"}
    assert set(play("twenty_questions", "win")) == {"grandmaster_10", "telepathy_20q"}

    # v0.5.0 signature games: 4 competitive wins + 2 completion badges (even on loss/draw!)
    assert set(play("fate_roulette", "win")) == {"fate_survivor"}
    assert set(play("ludo", "win")) == {"ludo_ace"}
    assert set(play("liars_bar", "win")) == {"liars_bar_shark"}
    assert set(play("old_maid", "win")) == {"ghost_dodger"}
    assert set(play("custom_board", "loss")) == {"custom_architect"}
    assert set(play("truth_or_dare", "draw")) == {"truth_heart"}

    # v0.7.0 co-op games (games 17..22; game 20 unlocks veteran_20!)
    assert set(play("hanabi", "win")) == {"hanabi_maestro"}
    assert set(play("bomb_defusal", "win")) == {"bomb_squad"}
    assert set(play("boss_raid", "win")) == {"dragon_slayer"}
    assert set(play("coop_minesweeper", "win")) == {"veteran_20", "mine_sweepers"}
    assert set(play("codenames_duet", "win")) == {"duet_agents"}
    assert set(play("the_mind", "win")) == {"telepathic_sync"}

    # Play remaining 3 games to hit all 25 distinct games
    assert play("tictactoe", "loss") == []
    assert play("pig_dice", "loss") == []
    assert play("draw_guess", "loss") == []

    final_profile = store.get_profile(qq)
    assert final_profile["total_games"] == 25
    assert final_profile["total_wins"] == 19
    assert final_profile["total_losses"] == 4
    assert final_profile["total_draws"] == 2
    assert final_profile["win_rate"] == 76.0
    assert final_profile["distinct_games_played"] == 25
    assert final_profile["unlocked_badge_count"] == 28
    assert len(all_unlocked) == 28

    # Different bound QQ stays strictly isolated.
    other = store.get_profile("30003")
    assert other["bound"] is True
    assert other["total_games"] == 0
    assert other["unlocked_badge_count"] == 0


def test_backwards_compatibility_with_v04_and_v05_stats_json(tmp_path: Path) -> None:
    path = tmp_path / "player_stats.json"
    legacy_payload = {
        "version": 1,
        "players": {
            "10001": {
                "display_name": "老玩家",
                "total_games": 4,
                "total_wins": 3,
                "total_losses": 1,
                "total_draws": 0,
                "current_win_streak": 2,
                "best_win_streak": 2,
                "last_played_at": 1700000000.0,
                "per_game": {
                    "gomoku": {
                        "played": 4,
                        "wins": 3,
                        "losses": 1,
                        "draws": 0,
                        "current_streak": 2,
                        "best_streak": 2,
                        "last_result": "win",
                        "last_played_at": 1700000000.0,
                    }
                },
                "badges": {
                    "first_win": 1699999000.0,
                    "gomoku_master": 1699999000.0,
                },
            }
        },
    }
    path.write_text(json.dumps(legacy_payload, ensure_ascii=False), encoding="utf-8")

    store = PlayerStatsStore(path)
    profile = store.get_profile("10001")
    assert profile["total_games"] == 4
    assert profile["total_wins"] == 3
    assert profile["unlocked_badge_count"] == 2
    assert profile["total_badge_count"] == 28
    assert len(profile["per_game"]) == 25
    assert profile["per_game"]["codenames_duet"]["played"] == 0

    # Playing a new v0.7.0 co-op game preserves old badges and unlocks new ones cleanly
    newly = store.record_match("10001", "老玩家", "codenames_duet", "win")
    assert {b["id"] for b in newly} == {"streak_3", "duet_agents"}


def test_invalid_game_type_or_outcome_raises(tmp_path: Path) -> None:
    store = PlayerStatsStore(tmp_path)
    with pytest.raises(ValueError, match="不支持的游戏类型"):
        store.record_match("10001", "小明", "chess_unknown", "win")
    with pytest.raises(ValueError, match="无效的对局结果"):
        store.record_match("10001", "小明", "gomoku", "forfeit")


def test_corrupted_file_recovers_cleanly(tmp_path: Path) -> None:
    path = tmp_path / "player_stats.json"
    path.write_text("{corrupt json!!!", encoding="utf-8")

    store = PlayerStatsStore(path)
    assert store.player_count == 0
    assert store.get_profile("10001")["total_games"] == 0

    # Partially malformed structure (anonymous keys, negative ints, unknown badges) is sanitized.
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "players": {
                    "anon": {"total_games": 99},
                    "10001": {
                        "display_name": "测试者",
                        "total_games": "bad",
                        "total_wins": -5,
                        "per_game": {
                            "gomoku": {"played": 3, "wins": 2, "last_result": "win"},
                            "unknown_game": {"played": 10},
                        },
                        "badges": {
                            "first_win": 1234.5,
                            "fake_badge": 999.0,
                        },
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    sanitized = PlayerStatsStore(path)
    assert sanitized.player_count == 1
    profile = sanitized.get_profile("10001")
    assert profile["total_games"] == 0
    assert profile["total_wins"] == 0
    assert profile["per_game"]["gomoku"]["played"] == 3
    assert profile["unlocked_badge_count"] == 1


def test_qq_summary_formatting_for_empty_and_active_profiles(tmp_path: Path) -> None:
    store = PlayerStatsStore(tmp_path)
    empty_summary = store.format_qq_summary("10001", display_name="阿星")
    assert "阿星" in empty_summary
    assert "0 / 28" in empty_summary

    store.record_match("10001", "阿星", "gomoku", "win")
    store.record_match("10001", "阿星", "codenames_duet", "win")
    store.record_match("10001", "阿星", "the_mind", "loss")

    summary = store.format_qq_summary("10001")
    assert "阿星" in summary
    assert "3 局" in summary
    assert "66.7%" in summary
    assert "五子棋" in summary
    assert "双人代号" in summary
    assert "初露锋芒" in summary
    assert "10001" not in summary


def test_thread_safety_and_bounded_player_eviction(tmp_path: Path) -> None:
    store = PlayerStatsStore(tmp_path / "threaded.json", max_players=50)
    errors: list[Exception] = []

    def worker(worker_id: int) -> None:
        try:
            for _ in range(10):
                store.record_match("88888", f"并发{worker_id}", "connect4", "win")
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    profile = store.get_profile("88888")
    assert profile["total_games"] == 40
    assert profile["total_wins"] == 40
    assert profile["best_win_streak"] == 40

    # Verify bounded memory eviction when exceeding max_players (50).
    for idx in range(60):
        store.record_match(str(50000 + idx), f"用户{idx}", "tictactoe", "draw", now=float(idx + 1))
    assert store.player_count == 50
