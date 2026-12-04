from __future__ import annotations

import math
import time
from collections import Counter

import pytest

from astrbot_plugin_game_companion.peggle import (
    BUCKET_BONUS_POINTS,
    BUCKET_Y,
    CONSTELLATION_IDS,
    CONSTELLATION_LAYOUTS,
    CONSTELLATION_NAMES,
    HEIGHT,
    INITIAL_SHOTS,
    MAX_BUCKET_REFUNDS,
    NOVA_RADIUS,
    WIDTH,
    PeggleGame,
    PegglePeg,
    bucket_x,
    combo_multiplier,
    fever_multiplier,
)


def test_all_three_constellations_geometry_counts_and_clearances() -> None:
    assert len(CONSTELLATION_IDS) == 3
    assert set(CONSTELLATION_NAMES) == set(CONSTELLATION_IDS)

    for board_id in CONSTELLATION_IDS:
        layout = CONSTELLATION_LAYOUTS[board_id]
        assert len(layout) == 44, f"{board_id} should have 44 pegs"
        counts = Counter(kind for _x, _y, kind in layout)
        assert counts["core"] == 18
        assert counts["star"] == 22
        assert counts["prism"] == 2
        assert counts["nova"] == 2

        # Every peg strictly within safe arena bounds & non-overlapping with full ball clearance
        for i, (x1, y1, kind1) in enumerate(layout):
            assert 44.0 <= x1 <= WIDTH - 44.0
            assert 146.0 <= y1 <= HEIGHT - 108.0
            for j in range(i + 1, len(layout)):
                x2, y2, _ = layout[j]
                dist = math.hypot(x1 - x2, y1 - y2)
                # 2*R_PEG + 2*R_BALL = 43.0px; enforce >= 46.0px so ball never wedges between pegs
                assert dist >= 46.0, (
                    f"{board_id} pegs {i} and {j} too close: {dist:.1f}px"
                )
            if kind1 == "nova":
                splashable = sum(
                    1
                    for j, (x2, y2, _) in enumerate(layout)
                    if i != j and math.hypot(x1 - x2, y1 - y2) <= NOVA_RADIUS
                )
                assert splashable >= 3, f"{board_id} nova {i} has too few neighbors"


def test_multipliers_and_bucket_oscillation_formulas() -> None:
    assert combo_multiplier(1) == 1
    assert combo_multiplier(3) == 1
    assert combo_multiplier(4) == 2
    assert combo_multiplier(7) == 2
    assert combo_multiplier(8) == 3
    assert combo_multiplier(12) == 4

    assert fever_multiplier(18) == 1
    assert fever_multiplier(9) == 1
    assert fever_multiplier(8) == 2
    assert fever_multiplier(4) == 2
    assert fever_multiplier(3) == 3
    assert fever_multiplier(2) == 3
    assert fever_multiplier(1) == 5
    assert fever_multiplier(0) == 5

    # Bucket stays strictly inside arena walls at all phases/times
    for step in range(100):
        t = step * 0.1
        bx = bucket_x(t, 0.7)
        assert 56.0 < bx < WIDTH - 56.0


def test_deterministic_shot_simulation_and_compact_animation_payload() -> None:
    g1 = PeggleGame(board_id="star_sanctuary", seed=77, bucket_phase=0.45)
    g2 = PeggleGame(board_id="star_sanctuary", seed=77, bucket_phase=0.45)

    ev1 = g1.fire("human", -18.5)
    ev2 = g2.fire("human", -18.5)

    assert ev1["ball_path"] == ev2["ball_path"]
    assert ev1["hit_events"] == ev2["hit_events"]
    assert ev1["shot_score"] == ev2["shot_score"]
    assert ev1["bucket_caught"] == ev2["bucket_caught"]
    assert ev1["bucket_end_phase"] == ev2["bucket_end_phase"]
    assert ev1["cleared_peg_ids"] == ev2["cleared_peg_ids"]

    # Path compactness & monotonic time
    path = ev1["ball_path"]
    assert 4 <= len(path) <= 160
    times = [pt[2] for pt in path]
    assert times == sorted(times)
    assert times[0] == 0.0

    # Struck pegs were removed AFTER the shot completed
    alive_ids = {p.id for p in g1.pegs if p.alive}
    assert not (alive_ids & set(ev1["cleared_peg_ids"]))
    assert len(alive_ids) == 44 - len(ev1["cleared_peg_ids"])
    assert g1.human_shots == INITIAL_SHOTS - (0 if ev1["shot_refunded"] else 1)

    for hit in ev1["hit_events"]:
        assert set(hit.keys()) >= {
            "peg_id",
            "kind",
            "x",
            "y",
            "t",
            "combo",
            "points",
            "total_shot_score",
            "nova_splash_ids",
        }


def test_prism_multiplier_nova_splash_and_last_core_fever_finale() -> None:
    # Craft a clean vertical shot at 0° hitting: Prism (y=190) -> Nova (y=290) with 2 nearby pegs,
    # including the sole remaining Core peg at (345, 290) within radius 82px!
    game = PeggleGame(board_id="star_sanctuary", seed=1, bucket_phase=0.0)
    game.pegs = [
        PegglePeg(id=0, x=300.0, y=190.0, kind="prism", alive=True),
        PegglePeg(id=1, x=300.0, y=290.0, kind="nova", alive=True),
        PegglePeg(id=2, x=345.0, y=290.0, kind="core", alive=True),
        PegglePeg(id=3, x=255.0, y=290.0, kind="star", alive=True),
    ]

    ev = game.fire("human", 0.0)
    # Prism hits first -> ball bounces back up/down, or hits Prism cleanly; verify Prism hit + scoring
    assert 0 in ev["cleared_peg_ids"]
    assert ev["hit_events"][0]["kind"] == "prism"
    # With only 1 core remaining at start, fever_multiplier is 5x -> Prism base 300 * 1 * 1 * 5 = 1500
    assert ev["hit_events"][0]["points"] == 1500

    # Verify Prism 2x multiplier doubles a SUBSEQUENT peg hit in the same shot!
    g_prism = PeggleGame(board_id="star_sanctuary", seed=3, bucket_phase=0.0)
    # 9 core pegs parked far away so fever_multiplier == 1x (clean math!)
    far_cores = [
        PegglePeg(id=10 + i, x=520.0, y=500.0 + i * 2.0, kind="core", alive=True)
        for i in range(9)
    ]
    # Ball fired at +4.0° glances right side of Prism at (285, 200), bouncing right into Star at (332, 240)!
    g_prism.pegs = [
        PegglePeg(id=0, x=300.0, y=180.0, kind="prism", alive=True),
        PegglePeg(id=1, x=330.0, y=220.0, kind="star", alive=True),
        *far_cores,
    ]
    # Find an angle that hits Prism (id=0) FIRST and Star (id=1) SECOND
    hit_pair_ev = None
    for deg_x10 in range(10, 120):
        probe = PeggleGame(board_id="star_sanctuary", seed=3, bucket_phase=0.0)
        probe.pegs = [
            PegglePeg(id=p.id, x=p.x, y=p.y, kind=p.kind, alive=True)
            for p in g_prism.pegs
        ]
        ev_p = probe.fire("human", deg_x10 / 10.0)
        ids = [h["peg_id"] for h in ev_p["hit_events"]]
        if ids[:2] == [0, 1]:
            hit_pair_ev = ev_p
            break
    assert hit_pair_ev is not None
    # Hit 1 (Prism): 300 * combo_mult(1)=1 * prism_mult=1 * fever(9)=1 => 300, then prism_mult becomes 2!
    assert hit_pair_ev["hit_events"][0]["points"] == 300
    # Hit 2 (Star): 100 * combo_mult(2)=1 * prism_mult=2 * fever(9)=1 => 200!
    assert hit_pair_ev["hit_events"][1]["points"] == 200

    # Direct Nova shockwave test: straight shot onto Nova clears both adjacent pegs within 82px
    g_nova = PeggleGame(board_id="star_sanctuary", seed=2, bucket_phase=0.0)
    g_nova.pegs = [
        PegglePeg(id=0, x=300.0, y=220.0, kind="nova", alive=True),
        PegglePeg(id=1, x=355.0, y=220.0, kind="core", alive=True),
        PegglePeg(id=2, x=245.0, y=220.0, kind="star", alive=True),
        PegglePeg(id=3, x=520.0, y=520.0, kind="star", alive=True),  # far outside 82px
    ]
    ev_n = g_nova.fire("human", 0.0)
    assert ev_n["hit_events"][0]["peg_id"] == 0
    assert set(ev_n["hit_events"][0]["nova_splash_ids"]) == {1, 2}
    assert 3 not in ev_n["cleared_peg_ids"]
    # Clearing the last Core peg triggers immediate Starlight Fever Finale & wins match!
    assert ev_n["fever_triggered"] is True
    assert g_nova.human_fever_triggered is True
    assert g_nova.cores_remaining == 0
    assert g_nova.finished is True
    assert g_nova.end_reason == "all_cores_cleared"
    assert g_nova.winner == "human"


def test_bucket_catch_awards_bonus_and_caps_shot_refunds_at_three() -> None:
    # Empty board straight-down shot (0°) lands directly at x=300 on BUCKET_Y.
    # Find the exact starting bucket_phase so bucket_x(flight_time, phase) == 300.0!
    probe = PeggleGame(board_id="star_sanctuary", seed=1, bucket_phase=0.0)
    probe.pegs = [PegglePeg(id=0, x=520.0, y=520.0, kind="core", alive=True)]
    sim = probe._simulate_shot(0.0, record_path=False)
    # Solve 1.35 * flight_time + phase = 0 (mod 2*pi) -> sin(...) == 0 -> bx == 300.0!
    catch_phase = (-1.35 * sim["flight_time"]) % (2.0 * math.pi)

    game = PeggleGame(board_id="star_sanctuary", seed=1, bucket_phase=catch_phase)
    game.pegs = [PegglePeg(id=0, x=520.0, y=520.0, kind="core", alive=True)]
    game.bot_shots = 0  # Let human fire 4 consecutive times to verify refund cap!

    refunds_seen = 0
    for shot_idx in range(4):
        game.bucket_phase = catch_phase
        shots_before = game.human_shots
        score_before = game.human_score
        ev = game.fire("human", 0.0)
        assert ev["bucket_caught"] is True
        assert ev["bucket_bonus"] == BUCKET_BONUS_POINTS
        assert game.human_score == score_before + BUCKET_BONUS_POINTS
        if shot_idx < MAX_BUCKET_REFUNDS:
            assert ev["shot_refunded"] is True
            assert game.human_shots == shots_before  # -1 + 1 refund
            refunds_seen += 1
        else:
            assert ev["shot_refunded"] is False
            assert game.human_shots == shots_before - 1

    assert refunds_seen == MAX_BUCKET_REFUNDS == 3
    assert game.human_bucket_catches == 4
    assert game.human_bucket_refunds == 3


def test_anti_stuck_guard_prevents_dead_vertical_balance_or_infinite_trap() -> None:
    # Dead-center vertical drop directly onto top of peg at x=300.0
    game = PeggleGame(board_id="star_sanctuary", seed=5, bucket_phase=1.2)
    game.pegs = [
        PegglePeg(id=0, x=300.0, y=240.0, kind="core", alive=True),
        PegglePeg(id=1, x=282.0, y=280.0, kind="star", alive=True),
        PegglePeg(id=2, x=318.0, y=280.0, kind="star", alive=True),
        PegglePeg(id=3, x=300.0, y=300.0, kind="star", alive=True),
    ]
    t0 = time.perf_counter()
    ev = game.fire("human", 0.0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 50.0
    assert 0 in ev["cleared_peg_ids"]
    assert ev["ball_path"][-1][1] >= BUCKET_Y or ev["flight_time"] > 0.0


def test_angle_validation_resign_and_last_turn_events_batching() -> None:
    game = PeggleGame(board_id="jade_rings", seed=99)
    for bad in (-76.5, 76.5, float("nan"), float("inf"), True, "abc"):
        with pytest.raises(ValueError):
            game.fire("human", bad)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="轮到"):
        game.fire("bot", 0.0)

    ev_h = game.fire("human", -22.0)
    assert ev_h["seq"] == 1
    assert game.turn == "bot"

    bot_angle = game.choose_bot_angle("normal", seed=99)
    assert -76.0 <= bot_angle <= 76.0
    ev_b = game.fire("bot", bot_angle)
    assert ev_b["seq"] == 2

    snap = game.snapshot()
    assert snap["kind"] == "peggle"
    assert snap["board_id"] == "jade_rings"
    assert snap["board_name"] == "翠影双环"
    assert len(snap["last_turn_events"]) == 2
    assert [e["actor"] for e in snap["last_turn_events"]] == ["human", "bot"]
    assert all("ball_path" in e and "hit_events" in e and "state_after" in e for e in snap["last_turn_events"])
    # Rolling history stays compact (no giant ball_path)
    assert all("ball_path" not in h for h in snap["history"])

    res = game.resign_human()
    assert res["winner"] == "bot"
    assert game.finished is True

    # Chinese board aliases, invalid board_id rejection, and preview_aim guide line
    cn_game = PeggleGame(board_id="霓虹银河", seed=12)
    assert cn_game.board_id == "neon_galaxy"
    assert cn_game.board_name == "霓虹银河"
    guide = cn_game.preview_aim(-35.0)
    assert len(guide) >= 3
    with pytest.raises(ValueError, match="未知星辉棋盘"):
        PeggleGame(board_id="unknown_constellation")


@pytest.mark.parametrize("board_id", CONSTELLATION_IDS)
def test_hard_bot_latency_budget_and_full_1v1_match_completion(board_id: str) -> None:
    game = PeggleGame(
        difficulty="hard",
        board_id=board_id,
        first_actor="bot",
        seed=42,
    )
    t0 = time.perf_counter()
    action = game.choose_bot_action("hard", seed=42)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 90.0, f"Hard bot on {board_id} took {elapsed_ms:.1f}ms (>90ms)"
    assert -76.0 <= action["angle_deg"] <= 76.0

    # Play out a full 1v1 match to completion on each board
    sim = PeggleGame(difficulty="normal", board_id=board_id, seed=77)
    shots = 0
    while not sim.finished and shots < 30:
        shots += 1
        if sim.turn == "human":
            ang = (-60.0 + (shots * 19.0) % 120.0)
            sim.fire("human", ang)
        else:
            b_ang = sim.choose_bot_angle("easy", seed=shots)
            sim.fire("bot", b_ang)

    assert sim.finished is True
    assert sim.winner in {"human", "bot", "draw"}
    assert sim.end_reason in {"all_cores_cleared", "board_cleared", "shots_exhausted"}
