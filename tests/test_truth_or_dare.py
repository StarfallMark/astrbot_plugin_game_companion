from __future__ import annotations

import json
from pathlib import Path

import pytest

from astrbot_plugin_game_companion.truth_or_dare import (
    BUILTIN_CARDS,
    TruthOrDareGame,
    TruthOrDareStore,
    validate_deck,
)


def test_builtin_three_tiers_count_uniqueness_and_strict_wholesome_safety() -> None:
    forbidden_nsfw = (
        "脱衣",
        "裸",
        "色情",
        "床事",
        "性爱",
        "接吻部位",
        "隐私部位",
        "大尺度",
        "约炮",
        "开房",
        "情趣",
        "发裸照",
    )
    for tier in ("chill", "fun", "sweet"):
        truths = BUILTIN_CARDS[tier]["truth"]
        dares = BUILTIN_CARDS[tier]["dare"]
        assert len(truths) >= 20, f"{tier} truths < 20"
        assert len(dares) >= 20, f"{tier} dares < 20"
        assert len(set(truths)) == len(truths)
        assert len(set(dares)) == len(dares)
        for card in (*truths, *dares):
            assert len(card) >= 8
            for bad in forbidden_nsfw:
                assert bad not in card, f"Unsafe token '{bad}' in {tier}: {card}"


def test_truth_or_dare_full_flow_spin_choose_reroll_complete_and_finish() -> None:
    game = TruthOrDareGame(tier="chill")
    snap0 = game.snapshot()
    assert snap0["kind"] == "truth_or_dare"
    assert snap0["phase"] == "spin"
    assert snap0["tier"] == "chill"
    assert snap0["round_number"] == 0

    # Spin showdown: human rolls 2, bot rolls 5 -> human gets challenged
    spin_ev = game.spin("human", human_roll=2, bot_roll=5)
    assert spin_ev["target"] == "human"
    assert game.phase == "choose"

    drawn = game.choose_kind("truth")
    assert drawn["round_number"] == 1
    assert drawn["target"] == "human"
    assert drawn["kind"] == "truth"
    assert drawn["card"] in BUILTIN_CARDS["chill"]["truth"]
    assert game.phase == "reveal"

    # Reroll picks a different card and increments prompt_id
    first_prompt_id = drawn["prompt_id"]
    rerolled = game.reroll()
    assert rerolled["rerolled"] is True
    assert rerolled["card"] != drawn["card"]
    assert rerolled["prompt_id"] > first_prompt_id
    assert game.current_card == rerolled["card"]

    # Completing without replying is strictly blocked
    assert game.can_complete is False
    with pytest.raises(ValueError, match="右侧聊天室"):
        game.complete_round(skipped=False)

    # Stale prompt_id does not unlock; active prompt_id unlocks cleanly
    assert game.mark_human_replied(first_prompt_id) is False
    assert game.can_complete is False
    assert game.mark_human_replied(rerolled["prompt_id"]) is True
    assert game.can_complete is True

    # Complete round -> increments completed_human and returns to spin
    done1 = game.complete_round(skipped=False)
    assert done1["skipped"] is False
    assert game.completed_human == 1
    assert game.phase == "spin"

    # Direct pick_target -> bot + dare -> awaiting_bot_reply blocks complete, skip always allowed
    pick_ev = game.pick_target("bot")
    assert pick_ev["target"] == "bot"
    game.set_tier("sweet")
    drawn2 = game.choose_kind("dare")
    assert drawn2["tier"] == "sweet"
    assert drawn2["card"] in BUILTIN_CARDS["sweet"]["dare"]
    assert game.awaiting_bot_reply is True
    assert game.can_complete is False
    with pytest.raises(ValueError, match="等待搭档"):
        game.complete_round(skipped=False)
    done2 = game.complete_round(skipped=True)
    assert done2["skipped"] is True
    assert game.skipped == 1
    assert game.completed_bot == 0

    # Finish session -> human leads 1-0 -> human wins
    final_snap = game.finish_session()
    assert final_snap["finished"] is True
    assert final_snap["winner"] == "human"
    assert final_snap["draw"] is False
    assert len(final_snap["history"]) == 2


def test_truth_or_dare_bot_reply_gating_and_failure_recovery() -> None:
    game = TruthOrDareGame(tier="fun")
    game.pick_target("bot")
    drawn = game.choose_kind("truth")
    pid1 = drawn["prompt_id"]
    snap = game.snapshot()
    assert snap["prompt_id"] == pid1
    assert snap["awaiting_bot_reply"] is True
    assert snap["bot_replied"] is False
    assert snap["can_complete"] is False
    assert snap["complete_block_reason"]

    # Reroll invalidates prior prompt_id so stale async Bot reply cannot unlock new card
    rerolled = game.reroll()
    pid2 = rerolled["prompt_id"]
    assert pid2 > pid1
    assert game.mark_bot_replied(pid1) is False
    assert game.bot_replied is False
    assert game.awaiting_bot_reply is True

    # Provider timeout clears awaiting_bot_reply and records error, still blocking check-in
    assert game.mark_bot_reply_failed(pid2, "模型响应超时") is True
    assert game.awaiting_bot_reply is False
    assert game.bot_reply_error == "模型响应超时"
    assert game.can_complete is False
    with pytest.raises(ValueError, match="尚未回应"):
        game.complete_round(skipped=False)

    # Once Bot replies (e.g. after chat nudge), completion unlocks and error clears
    assert game.mark_bot_replied(pid2) is True
    assert game.can_complete is True
    assert game.bot_reply_error == ""
    done = game.complete_round(skipped=False)
    assert done["target"] == "bot"
    assert game.completed_bot == 1
    assert game.phase == "spin"


def test_non_repeating_draw_exhausts_pool_before_recycling() -> None:
    custom = {
        "name": "小卡组",
        "truths": ["题目A", "题目B", "题目C"],
        "dares": ["挑战1"],
    }
    game = TruthOrDareGame(tier="custom", custom_cards=custom)
    seen = []
    for _ in range(3):
        game.pick_target("human")
        seen.append(game.choose_kind("truth")["card"])
        game.mark_human_replied()
        game.complete_round()

    assert set(seen) == {"题目A", "题目B", "题目C"}

    # 4th draw recycles gracefully without raising
    game.pick_target("human")
    fourth = game.choose_kind("truth")["card"]
    assert fourth in {"题目A", "题目B", "题目C"}


def test_custom_tier_empty_guard_and_draw_outcome() -> None:
    game = TruthOrDareGame(tier="custom")
    game.pick_target("human")
    with pytest.raises(ValueError, match="还没有真心话题目"):
        game.choose_kind("truth")

    # Equal completions finish as a draw
    final = game.finish_session()
    assert final["finished"] is True
    assert final["draw"] is True
    assert final["winner"] == ""


def test_truth_or_dare_store_bound_qq_gating_validation_and_persistence(
    tmp_path: Path,
) -> None:
    store = TruthOrDareStore(tmp_path)
    sample_deck = {
        "name": "周末专属卡组",
        "truths": ["你最近单曲循环哪首歌？", "最想一起去哪座海边城市？"],
        "dares": ["认真夸对方两句！"],
    }

    # Anonymous strictly blocked
    assert store.list_decks("") == []
    assert store.list_decks("visitor-99") == []
    with pytest.raises(PermissionError):
        store.save_deck("", sample_deck)
    with pytest.raises(PermissionError):
        store.delete_deck("anon", "deck_1")
    with pytest.raises(PermissionError):
        store.import_deck("", json.dumps(sample_deck))
    assert not (tmp_path / "custom_tod_decks.json").exists()

    # Script injection and empty deck rejected
    with pytest.raises(ValueError, match="脚本"):
        validate_deck({"name": "坏卡组", "truths": ["<script>x()</script>"], "dares": []})
    with pytest.raises(ValueError, match="至少需要包含"):
        validate_deck({"name": "空卡组", "truths": [], "dares": []})

    # Bound QQ save, export, import, reload, isolate, delete
    saved = store.save_deck("10001", sample_deck)
    assert saved["name"] == "周末专属卡组"
    assert list(tmp_path.glob("*.tmp")) == []

    exported = store.export_deck("10001", saved["id"])
    assert exported is not None
    assert exported["truths"] == sample_deck["truths"]

    imported = store.import_deck(
        "10001",
        json.dumps(
            {"name": "导入卡组", "truths": ["最喜欢的季节？"], "dares": ["发一个笑脸"]},
            ensure_ascii=False,
        ),
    )
    assert imported["name"] == "导入卡组"

    reloaded = TruthOrDareStore(tmp_path / "custom_tod_decks.json")
    assert len(reloaded.list_decks("10001")) == 2
    assert reloaded.list_decks("20002") == []
    assert reloaded.delete_deck("10001", saved["id"]) is True
    assert len(reloaded.list_decks("10001")) == 1

    # Corrupt JSON recovers cleanly
    reloaded.path.write_text("not-valid-json", encoding="utf-8")
    recovered = TruthOrDareStore(reloaded.path)
    assert recovered.list_decks("10001") == []
