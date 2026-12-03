from __future__ import annotations

import json
from pathlib import Path

import pytest

from astrbot_plugin_game_companion.custom_board import (
    DEFAULT_BOARD_SIZE,
    MAX_BOARD_SIZE,
    MIN_BOARD_SIZE,
    VALID_EFFECTS,
    CustomBoardGame,
    CustomBoardStore,
    get_builtin_presets,
    validate_template,
)


def make_custom_template(size: int = 16, name: str = "测试冒险图") -> dict[str, object]:
    cells = []
    for idx in range(size):
        if idx == 0:
            cells.append({"index": 0, "title": "出发点", "text": "开始！", "effect": "none", "value": 0})
        elif idx == size - 1:
            cells.append({"index": idx, "title": "终点站", "text": "胜利！", "effect": "none", "value": 0})
        elif idx == 2:
            cells.append({"index": idx, "title": "加速带", "text": "前进3格", "effect": "forward", "value": 3})
        elif idx == 4:
            cells.append({"index": idx, "title": "小插曲", "text": "后退2格", "effect": "back", "value": -2})
        elif idx == 6:
            cells.append({"index": idx, "title": "幸运格", "text": "再掷一次", "effect": "bonus_roll", "value": 0})
        elif idx == 8:
            cells.append({"index": idx, "title": "休息站", "text": "停一轮", "effect": "skip", "value": 0})
        elif idx == 10:
            cells.append({"index": idx, "title": "聊天卡", "text": "夸夸搭档！", "effect": "prompt", "value": 0})
        else:
            cells.append({"index": idx, "title": f"格{idx}", "text": "", "effect": "none", "value": 0})
    return {"name": name, "cells": cells}


def test_builtin_presets_are_wholesome_valid_and_boundary_safe() -> None:
    presets = get_builtin_presets()
    assert set(presets) == {"cozy_daily", "blank"}

    for key, preset in presets.items():
        cells = preset["cells"]
        assert len(cells) == DEFAULT_BOARD_SIZE
        assert cells[0]["effect"] == "none"
        assert cells[-1]["effect"] == "none"
        for idx, cell in enumerate(cells):
            assert cell["index"] == idx
            assert cell["effect"] in VALID_EFFECTS
            assert len(cell["title"]) <= 24
            assert len(cell["text"]) <= 120
        if key == "blank":
            assert all(c["effect"] == "none" for c in cells)
        else:
            effects_used = {c["effect"] for c in cells}
            assert {"forward", "back", "bonus_roll", "skip", "prompt"} <= effects_used


def test_roll_effects_forward_back_bonus_skip_prompt_and_finish() -> None:
    game = CustomBoardGame(template=make_custom_template(16))
    snap = game.snapshot()
    assert snap["kind"] == "custom_board"
    assert snap["board_size"] == 16
    assert snap["turn"] == "human"
    assert snap["human_pos"] == 0

    # Human rolls 2 -> lands on cell 2 (forward +3) -> final_pos 5, turn -> bot
    ev1 = game.roll("human", value=2)
    assert ev1["landed_pos"] == 2
    assert ev1["final_pos"] == 5
    assert ev1["effect"] == "forward"
    assert game.human_pos == 5
    assert game.turn == "bot"

    # Bot rolls 4 -> lands on cell 4 (back 2) -> final_pos 2, turn -> human
    ev2 = game.roll("bot", value=4)
    assert ev2["landed_pos"] == 4
    assert ev2["final_pos"] == 2
    assert ev2["effect"] == "back"
    assert game.bot_pos == 2
    assert game.turn == "human"

    # Human rolls 1 -> lands on cell 6 (bonus_roll) -> stays human turn!
    ev3 = game.roll("human", value=1)
    assert ev3["final_pos"] == 6
    assert ev3["bonus_roll"] is True
    assert game.turn == "human"

    # Human rolls 4 -> lands on cell 10 (prompt) -> sets pending_prompt, turn -> bot
    ev4 = game.roll("human", value=4)
    assert ev4["final_pos"] == 10
    assert ev4["prompt"] is not None
    assert game.pending_prompt["title"] == "聊天卡"
    game.ack_event()
    assert game.pending_prompt is None
    assert game.turn == "bot"

    # Bot rolls 6 -> lands on cell 8 (skip) -> bot_skip=True, turn -> human
    ev5 = game.roll("bot", value=6)
    assert ev5["final_pos"] == 8
    assert game.bot_skip is True
    assert game.turn == "human"

    # Human rolls 1 -> cell 11 (none) -> opponent bot_skip consumed -> human keeps turn!
    ev6 = game.roll("human", value=1)
    assert ev6["final_pos"] == 11
    assert ev6["skipped_opponent"] is True
    assert game.bot_skip is False
    assert game.turn == "human"

    # Human rolls 5 -> reaches/overshoots cell 15 (Finish) -> human wins!
    ev7 = game.roll("human", value=5)
    assert ev7["final_pos"] == 15
    assert ev7["finished"] is True
    assert ev7["winner"] == "human"
    assert game.finished is True
    assert game.winner == "human"

    with pytest.raises(ValueError, match="已经结束"):
        game.roll("human", value=1)


def test_bonus_roll_loop_guard_prevents_infinite_turns() -> None:
    cells = [{"title": "起点", "effect": "none", "value": 0}]
    for i in range(1, 15):
        cells.append({"title": f"连掷{i}", "effect": "bonus_roll", "value": 0})
    cells.append({"title": "终点", "effect": "none", "value": 0})

    game = CustomBoardGame(template={"name": "全连掷测试", "cells": cells})
    # 3 consecutive bonus rolls allowed, 4th hands turn to bot!
    for _ in range(3):
        ev = game.roll("human", value=1)
        assert ev["bonus_roll"] is True
        assert game.turn == "human"
        assert game.turn_phase == "human_roll"
    ev4 = game.roll("human", value=1)
    assert ev4["bonus_roll"] is False
    assert game.turn == "bot"
    assert game.turn_phase == "bot_roll"


def test_turn_phase_pauses_on_prompt_gates_bot_reply_and_defers_skip() -> None:
    tpl = make_custom_template(16)
    # Put prompt cells at 1 and 2, skip at 3
    tpl["cells"][1] = {"index": 1, "title": "玩家夸夸", "text": "夸夸搭档", "effect": "prompt", "value": 0}
    tpl["cells"][2] = {"index": 2, "title": "搭档互动", "text": "讲个小笑话", "effect": "prompt", "value": 0}
    game = CustomBoardGame(template=tpl)
    assert game.turn_phase == "human_roll"

    # Bot cannot roll during human_roll
    with pytest.raises(ValueError, match="轮到"):
        game.roll("bot", value=1)

    # Human lands on prompt cell 1 -> pauses in human_tile_event, roll strictly locked
    ev_h = game.roll("human", value=1)
    assert ev_h["turn_phase"] == "human_tile_event"
    assert game.turn_phase == "human_tile_event"
    assert game.can_ack is True
    assert game.prompt_replied is False
    eid1 = game.event_id
    with pytest.raises(ValueError, match="互动事件"):
        game.roll("human", value=1)
    with pytest.raises(ValueError, match="互动事件"):
        game.roll("bot", value=1)

    # Human reply marks prompt_replied; ack advances to bot_roll
    assert game.mark_prompt_replied(eid1, actor="bot") is False
    assert game.mark_prompt_replied(eid1, actor="human") is True
    assert game.prompt_replied is True
    ack1 = game.ack_event()
    assert ack1["next_turn"] == "bot"
    assert ack1["turn_phase"] == "bot_roll"
    assert game.turn_phase == "bot_roll"

    # Bot lands on prompt cell 2 -> pauses in bot_tile_event, normal ack blocked until Bot replies
    ev_b = game.roll("bot", value=2)
    assert ev_b["turn_phase"] == "bot_tile_event"
    assert game.turn_phase == "bot_tile_event"
    assert game.awaiting_bot_reply is True
    assert game.can_ack is False
    eid2 = game.event_id
    with pytest.raises(ValueError, match="等待搭档"):
        game.ack_event(skipped=False)

    # Failure clears waiting indicator while keeping normal ack locked
    assert game.mark_bot_reply_failed(eid2, "模型超时") is True
    assert game.awaiting_bot_reply is False
    assert game.bot_reply_error == "模型超时"
    assert game.can_ack is False

    # Stale event_id ignored; valid bot reply unlocks ack
    assert game.mark_prompt_replied(eid1, actor="bot") is False
    assert game.mark_prompt_replied(eid2, actor="bot") is True
    assert game.can_ack is True
    assert game.bot_reply_error == ""

    # Deferred human_skip consumed cleanly on ack -> keeps bot_roll!
    game.human_skip = True
    ack2 = game.ack_event()
    assert ack2["skipped_opponent"] is True
    assert game.human_skip is False
    assert game.turn == "bot"
    assert game.turn_phase == "bot_roll"

    # Bot lands on prompt again -> skipped=True escape hatch always works
    game.bot_pos = 0
    game.roll("bot", value=2)
    assert game.turn_phase == "bot_tile_event"
    ack_skip = game.ack_event(skipped=True)
    assert ack_skip["skipped"] is True
    assert game.turn == "human"
    assert game.turn_phase == "human_roll"


def test_edit_cell_export_import_and_xss_sanitization() -> None:
    game = CustomBoardGame(preset_id="blank")
    updated = game.edit_cell(
        3,
        title="<b>神秘驿站</b>",
        text="和搭档分享一首喜欢的歌",
        effect="prompt",
        value=0,
    )
    assert updated["title"] == "神秘驿站"
    assert updated["effect"] == "prompt"
    assert game.preset_id == "custom"

    # Boundary cell 0 always stays effect="none"
    start_updated = game.edit_cell(0, title="我的起点", effect="forward", value=5)
    assert start_updated["effect"] == "none"
    assert start_updated["value"] == 0

    # Script injection rejected strictly
    with pytest.raises(ValueError, match="脚本"):
        game.edit_cell(5, title="<script>alert(1)</script>", text="bad")
    with pytest.raises(ValueError, match="脚本"):
        game.edit_cell(5, title="正常", text="javascript:alert(1)")

    exported = game.export_template()
    reloaded = CustomBoardGame(template=exported)
    assert reloaded.cells[3]["title"] == "神秘驿站"
    assert reloaded.board_size == DEFAULT_BOARD_SIZE

    # Size bounds enforced
    with pytest.raises(ValueError, match=f"{MIN_BOARD_SIZE} 到 {MAX_BOARD_SIZE}"):
        validate_template({"name": "太短", "cells": [{"title": "a"}] * 10})
    with pytest.raises(ValueError, match=f"{MIN_BOARD_SIZE} 到 {MAX_BOARD_SIZE}"):
        validate_template({"name": "太长", "cells": [{"title": "a"}] * 45})


def test_custom_board_store_bound_qq_gating_persistence_and_corruption_recovery(
    tmp_path: Path,
) -> None:
    store = CustomBoardStore(tmp_path)
    assert len(store.list_presets()) == 2

    # Anonymous visitors strictly cannot save/delete/import and see [] templates
    assert store.list_templates("") == []
    assert store.list_templates("anonymous") == []
    with pytest.raises(PermissionError):
        store.save_template("", make_custom_template())
    with pytest.raises(PermissionError):
        store.delete_template("anon", "board_1")
    with pytest.raises(PermissionError):
        store.import_template("", json.dumps(make_custom_template()))
    assert not (tmp_path / "custom_boards.json").exists()

    # Bound QQ can save, import JSON string, reload, and delete with strict isolation
    saved = store.save_template("10001", make_custom_template(16, "周末图"))
    assert saved["name"] == "周末图"
    assert list(tmp_path.glob("*.tmp")) == []

    imported = store.import_template(
        "10001",
        json.dumps(make_custom_template(20, "导入图"), ensure_ascii=False),
    )
    assert imported["board_size"] == 20

    reloaded = CustomBoardStore(tmp_path / "custom_boards.json")
    user1_list = reloaded.list_templates("10001")
    assert len(user1_list) == 2
    assert reloaded.list_templates("20002") == []

    assert reloaded.delete_template("10001", saved["id"]) is True
    assert len(reloaded.list_templates("10001")) == 1

    # Corrupt file recovers cleanly
    reloaded.path.write_text("{broken json!!!", encoding="utf-8")
    recovered = CustomBoardStore(reloaded.path)
    assert recovered.list_templates("10001") == []
