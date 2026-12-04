from __future__ import annotations

import json
import random

import pytest
from astrbot_plugin_game_companion.draw_relay import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    CURATED_PROMPTS,
    MAX_POINTS_PER_STROKE,
    MAX_STROKES,
    DrawRelayGame,
    generate_ai_doodle,
    generate_ai_guess,
    sanitize_strokes,
)


def _make_players(count: int, *, human_count: int = 8) -> list[dict[str, object]]:
    players: list[dict[str, object]] = []
    for i in range(1, count + 1):
        is_ai = i > human_count
        players.append(
            {
                "seat_id": f"p{i}" if not is_ai else f"ai_{i}",
                "visitor_number": None if is_ai else i,
                "name": f"画手{i}" if not is_ai else f"AI画手{i}",
                "is_ai": is_ai,
                "persona": "脑洞清奇" if is_ai else "",
            }
        )
    return players


def _sample_strokes(color: str = "#ef4444") -> list[dict[str, object]]:
    return [
        {"color": color, "width": 4, "points": [[40, 40], [160, 120], [280, 90]]},
        {"color": "#0ea5e9", "width": 6, "points": [[100, 200], [320, 220]]},
    ]


def test_draw_relay_curated_prompts_and_procedural_ai_bounds() -> None:
    assert len(CURATED_PROMPTS) >= 88
    assert len(set(CURATED_PROMPTS)) == len(CURATED_PROMPTS)
    for p in CURATED_PROMPTS:
        assert 2 <= len(p) <= 40

    rng = random.Random(42)
    sample_prompts = [
        "戴墨镜骑滑板的橘猫",
        "在火山口吃火锅的企鹅",
        "被UFO吸走的珍珠奶茶",
        "举着光剑切西瓜的宇航员",
        "完全未命中关键词的神秘抽象物",
    ]
    for prompt in sample_prompts:
        strokes = generate_ai_doodle(prompt, rng=rng)
        assert 1 <= len(strokes) <= MAX_STROKES
        for st in strokes:
            assert st["color"].startswith("#")
            assert 1.0 <= st["width"] <= 28.0
            assert 2 <= len(st["points"]) <= MAX_POINTS_PER_STROKE
            for x, y in st["points"]:
                assert 0.0 <= x <= CANVAS_WIDTH
                assert 0.0 <= y <= CANVAS_HEIGHT

        guess_with_hint = generate_ai_guess(strokes, source_hint=prompt, rng=rng)
        assert 1 <= len(guess_with_hint) <= 40
        guess_no_hint = generate_ai_guess(strokes, source_hint="", rng=rng)
        assert 1 <= len(guess_no_hint) <= 40


def test_draw_relay_stroke_sanitization_normalized_and_pixel_clamping() -> None:
    with pytest.raises(ValueError):
        sanitize_strokes([])
    with pytest.raises(ValueError):
        sanitize_strokes([{"color": "#000", "width": 4, "points": []}])

    # Normalized 0..1 coordinates MUST scale to 520x360!
    norm = sanitize_strokes(
        [{"color": "#ff00aa", "width": 5, "points": [[0.0, 0.5], [0.5, 1.0], [1.0, 0.25]]}]
    )
    assert norm[0]["color"] == "#ff00aa"
    assert norm[0]["points"] == [[0.0, 180.0], [260.0, 360.0], [520.0, 90.0]]

    # Out-of-bounds pixel coords clamped strictly to [0..520] x [0..360], bad color & width fixed!
    clamped = sanitize_strokes(
        [
            {
                "color": "javascript:alert(1)",
                "width": 999,
                "points": [[-50, -20], [999, 888], {"x": 260, "y": 180}],
            }
        ]
    )
    assert clamped[0]["color"] == "#1e293b"
    assert clamped[0]["width"] == 28.0
    assert clamped[0]["points"] == [[0.0, 0.0], [520.0, 360.0], [260.0, 180.0]]

    # Single-point tap expands into 2-point dot; excess points downsampled; excess strokes capped
    dot = sanitize_strokes([{"color": "red", "width": 0.1, "points": [[120, 140]]}])
    assert dot[0]["width"] == 1.0
    assert len(dot[0]["points"]) == 2

    huge_pts = [[float(i % 500), float(i % 350)] for i in range(600)]
    many_strokes = [
        {"color": "#111111", "width": 3, "points": huge_pts}
        for _ in range(MAX_STROKES + 25)
    ]
    bounded = sanitize_strokes(many_strokes)
    assert len(bounded) == MAX_STROKES
    assert all(len(st["points"]) == MAX_POINTS_PER_STROKE for st in bounded)


def test_draw_relay_3p_to_8p_simultaneous_flow_isolation_and_cinema_win() -> None:
    with pytest.raises(ValueError):
        DrawRelayGame(_make_players(2), seed=1)
    with pytest.raises(ValueError):
        DrawRelayGame(_make_players(9), seed=1)
    with pytest.raises(ValueError):
        DrawRelayGame(_make_players(4), total_steps=4, seed=1)  # even steps rejected

    # Verify default step scaling: 3-4p -> 3 steps, 5-8p -> 5 steps
    assert DrawRelayGame(_make_players(3), seed=1).total_steps == 3
    assert DrawRelayGame(_make_players(4), seed=1).total_steps == 3
    assert DrawRelayGame(_make_players(5), seed=1).total_steps == 5
    assert DrawRelayGame(_make_players(8), seed=1).total_steps == 5

    # Controlled 3-human match: prompt (step 0) -> draw (step 1) -> guess (step 2) -> cinema -> finished
    g = DrawRelayGame(_make_players(3, human_count=3), seed=77)
    assert g.phase == "prompt"
    assert g.total_steps == 3

    p1_secret = "绝密题目一_火山企鹅"
    p2_secret = "绝密题目二_滑板橘猫"
    p3_secret = "绝密题目三_太空奶茶"

    # Step 0: Prompt
    g.submit_prompt("p1", p1_secret)
    # Duplicate submission blocked
    with pytest.raises(ValueError):
        g.submit_prompt("p1", "重复提交")
    # Before step advances, nobody can see chains or other prompts
    s2_prompt = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec_prompt = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert s2_prompt["chains"] == []
    assert p1_secret not in json.dumps(s2_prompt, ensure_ascii=False)
    assert spec_prompt["my_task"] is None
    assert spec_prompt["chains"] == []

    g.submit_prompt("p2", p2_secret)
    g.submit_prompt("p3", p3_secret)
    assert g.phase == "draw"
    assert g.step_index == 1

    # Step 1 (Draw): STRICT per-viewer task isolation!
    # Seat idx s receives chain (s - 1) % 3:
    # p1 (idx 0) -> chain 2 (p3_secret), p2 (idx 1) -> chain 0 (p1_secret), p3 (idx 2) -> chain 1 (p2_secret)
    snap1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    snap2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    snap3 = g.snapshot(viewer_number=3, viewer_is_player=True)
    spec_draw = g.snapshot(viewer_number=None, viewer_is_player=False)

    assert snap1["chains"] == []
    assert snap1["my_task"]["input_text"] == p3_secret
    assert p1_secret not in json.dumps(snap1, ensure_ascii=False)
    assert p2_secret not in json.dumps(snap1, ensure_ascii=False)

    assert snap2["my_task"]["input_text"] == p1_secret
    assert p2_secret not in json.dumps(snap2, ensure_ascii=False)
    assert p3_secret not in json.dumps(snap2, ensure_ascii=False)

    assert snap3["my_task"]["input_text"] == p2_secret
    assert p1_secret not in json.dumps(snap3, ensure_ascii=False)
    assert p3_secret not in json.dumps(snap3, ensure_ascii=False)

    assert spec_draw["my_task"] is None
    assert spec_draw["chains"] == []
    spec_blob = json.dumps(spec_draw, ensure_ascii=False)
    assert p1_secret not in spec_blob
    assert p2_secret not in spec_blob
    assert p3_secret not in spec_blob

    g.submit_drawing("p1", _sample_strokes("#ef4444"))
    g.submit_drawing("p2", _sample_strokes("#10b981"))
    g.submit_drawing("p3", _sample_strokes("#3b82f6"))
    assert g.phase == "guess"
    assert g.step_index == 2

    # Step 2 (Guess): Each viewer receives ONLY their assigned strokes, ZERO text prompts!
    g_snap1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    assert g_snap1["chains"] == []
    assert g_snap1["my_task"]["kind"] == "guess"
    assert g_snap1["my_task"]["input_text"] is None
    assert len(g_snap1["my_task"]["input_strokes"]) == 2
    g_blob1 = json.dumps(g_snap1, ensure_ascii=False)
    assert p1_secret not in g_blob1
    assert p2_secret not in g_blob1
    assert p3_secret not in g_blob1

    # Cannot finish cinema before entering cinema
    with pytest.raises(ValueError):
        g.finish_cinema("p1")

    g.submit_guess("p1", "一只在海边喝奶茶的橘猫")
    g.submit_guess("p2", "发光宇宙飞船")
    g.submit_guess("p3", "火山上跳舞的企鹅")

    # Cinema phase begins and reveals all 3 chains!
    assert g.phase == "cinema"
    assert g.finished is False
    c_snap = g.snapshot(viewer_number=1, viewer_is_player=True)
    assert c_snap["my_task"] is None
    assert len(c_snap["chains"]) == 3
    assert all(len(ch["entries"]) == 3 for ch in c_snap["chains"])

    # Cinema navigation: next / prev / select
    assert g.cinema_chain_index == 0 and g.cinema_step_index == 0
    g.cinema_next("p1")
    assert (g.cinema_chain_index, g.cinema_step_index) == (0, 1)
    g.cinema_next("p1")
    assert (g.cinema_chain_index, g.cinema_step_index) == (0, 2)
    g.cinema_next("p1")
    assert (g.cinema_chain_index, g.cinema_step_index) == (1, 0)
    g.cinema_prev("p2")
    assert (g.cinema_chain_index, g.cinema_step_index) == (0, 2)
    g.cinema_select("p3", chain_index=2, step_index=1)
    assert (g.cinema_chain_index, g.cinema_step_index) == (2, 1)
    with pytest.raises(ValueError):
        g.cinema_select("p1", chain_index=9, step_index=0)

    # finish_cinema crowns team victory for ALL human participants!
    g.finish_cinema("p1")
    assert g.finished is True
    assert g.phase == "finished"
    assert g.winner == "team"
    assert g.winning_visitor_numbers() == [1, 2, 3]
    for vn in (1, 2, 3):
        assert g.human_won(vn) is True


def test_draw_relay_ai_auto_fill_completes_3p_to_8p() -> None:
    for count in (3, 5, 8):
        g = DrawRelayGame(_make_players(count, human_count=0), seed=600 + count)
        for _ in range(10):
            if g.phase == "cinema":
                break
            g.fill_ai_step()
        assert g.phase == "cinema"
        assert len(g.chains) == count
        assert all(len(ch.entries) == g.total_steps for ch in g.chains)
        g.finish_cinema(g.seats[0].seat_id)
        assert g.finished is True
        assert g.winner == "team"
