from __future__ import annotations

import json
import math
from collections import Counter
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20_SPECS_BY_TYPE,
    V20DuelProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.match3_duel import (
    GEM_TYPES,
    GRID_SIZE,
    MAX_HP,
    MAX_SHIELD,
    Match3DuelGame,
    _find_match_groups,
    find_valid_swaps,
)
from astrbot_plugin_game_companion.games_v20.memory_duel import (
    BASE_PAIR_POINTS,
    BOT_RECALL_PROB,
    SHUFFLE_NEBULA_COUNT,
    STAR_SIGHT_COUNT,
    STREAK_BONUS_POINTS,
    TOTAL_CARDS,
    TOTAL_PAIRS,
    MemoryDuelGame,
)
from astrbot_plugin_game_companion.games_v20.neon_snake import (
    GOLDEN_BOOST_TICKS,
    GOLDEN_STARFRUIT_SCORE,
    GRID_HEIGHT,
    GRID_WIDTH,
    INITIAL_LENGTH,
    STARFRUIT_SCORE,
    TARGET_ROUND_WINS,
    NeonSnakeGame,
)
from astrbot_plugin_game_companion.games_v20.starlight_zuma import (
    CLEAR_BONUS_SCORE,
    ORB_COLORS_ALL,
    VORTEX_POS,
    StarlightZumaGame,
    simulate_zuma_insert,
    track_point,
)

# ======================================================================
# 0. Shared V20 Duel Protocol & Registry Compliance
# ======================================================================


@pytest.mark.parametrize(
    ("game_type", "cls"),
    [
        ("match3_duel", Match3DuelGame),
        ("neon_snake", NeonSnakeGame),
        ("starlight_zuma", StarlightZumaGame),
        ("memory_duel", MemoryDuelGame),
    ],
)
def test_v20_arcade2_contract_and_resign(game_type: str, cls: type[Any]) -> None:
    loaded = load_v20_game_class(game_type)
    assert loaded is cls

    spec = V20_SPECS_BY_TYPE[game_type]
    assert cls.GAME_TYPE == spec.game_type == game_type
    assert cls.GAME_KIND == spec.kind == "duel"
    assert cls.TITLE_ZH == spec.title_zh
    assert cls.MIN_PLAYERS == spec.min_players == 1
    assert cls.MAX_PLAYERS == spec.max_players == 2
    assert cls.DEFAULT_PLAYERS == spec.default_players == 2
    assert cls.SUPPORTS_SOLO == spec.supports_solo
    assert cls.SUPPORTS_COOP == spec.supports_coop is False

    game = cls(difficulty="困难", mode="duel", seed=2026)
    assert isinstance(game, V20DuelProtocol)
    assert game.difficulty == "hard"
    assert game.mode == "duel"
    assert game.phase == "playing"
    assert game.finished is False
    assert game.winner is None
    assert game.winner_ids == []
    assert game.move_count == 0
    assert isinstance(game.status_text, str) and len(game.status_text) > 0
    assert isinstance(game.events, list) and len(game.events) >= 1

    snap = game.to_dict("human")
    summary = game.get_result_summary()
    json.dumps(snap, ensure_ascii=False)
    json.dumps(summary, ensure_ascii=False)
    assert snap["game_type"] == game_type
    assert summary["game_type"] == game_type

    # Resign cleanly finishes match and updates winner_ids
    res = game.apply_action("human", {"action": "resign"})
    assert res["ok"] is True
    assert game.finished is True
    assert game.phase == "finished"
    assert game.winner == "bot"
    assert game.winner_ids == ["bot"]
    assert game.is_bot_turn() is False
    assert game.bot_step() is None

    # Bot resign sets human winner
    game2 = cls(difficulty="easy", mode="duel", seed=2027)
    res2 = game2.apply_action("bot", {"action": "resign"})
    assert res2["ok"] is True
    assert game2.winner == "human"
    assert game2.winner_ids == ["human"]


# ======================================================================
# 1. Match3DuelGame (星穹三消对战)
# ======================================================================


def test_match3_initial_board_valid_and_invalid_swaps() -> None:
    for seed in (11, 22, 33, 44):
        game = Match3DuelGame(difficulty="normal", seed=seed)
        assert len(game.board) == GRID_SIZE
        assert all(len(row) == GRID_SIZE for row in game.board)
        assert _find_match_groups(game.board) == []
        assert len(find_valid_swaps(game.board)) >= 1

    game = Match3DuelGame(difficulty="normal", seed=101)
    # Invalid coordinates / non-adjacent / bool / out of bounds
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "swap", "r1": 0, "c1": 0, "r2": 1, "c2": 1})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "swap", "r1": -1, "c1": 0, "r2": 0, "c2": 0})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "swap", "r1": True, "c1": 0, "r2": 0, "c2": 1})
    with pytest.raises(ValueError):
        game.apply_action("bot", {"action": "swap", "r1": 0, "c1": 0, "r2": 0, "c2": 1})

    # Find an adjacent swap that does NOT match and verify board is not mutated
    valid_set = {
        (min((r1, c1), (r2, c2)), max((r1, c1), (r2, c2)))
        for r1, c1, r2, c2 in find_valid_swaps(game.board)
    }
    before = [list(row) for row in game.board]
    found_non_match = False
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE - 1):
            pair = ((r, c), (r, c + 1))
            if pair not in valid_set:
                with pytest.raises(ValueError):
                    game.apply_action("human", {"action": "swap", "r1": r, "c1": c, "r2": r, "c2": c + 1})
                found_non_match = True
                break
        if found_non_match:
            break
    assert found_non_match
    assert game.board == before


def test_match3_4match_extra_turn_cascade_and_deadlock_reshuffle() -> None:
    game = Match3DuelGame(difficulty="normal", seed=505)
    # Craft an 8x8 deterministic board with ZERO pre-existing matches,
    # where swapping (7, 2) <-> (6, 2) forms a 4-match of crimson along row 7
    # AND drops emerald gems from above to form a cascade match!
    pattern = [
        ["azure", "gold", "violet", "azure", "gold", "violet", "azure", "gold"],
        ["gold", "violet", "azure", "gold", "violet", "azure", "gold", "violet"],
        ["violet", "azure", "gold", "violet", "azure", "gold", "violet", "azure"],
        ["azure", "gold", "violet", "azure", "gold", "violet", "azure", "gold"],
        ["gold", "violet", "azure", "gold", "violet", "azure", "gold", "violet"],
        ["violet", "azure", "emerald", "violet", "azure", "gold", "violet", "azure"],
        ["emerald", "emerald", "crimson", "azure", "gold", "violet", "azure", "gold"],
        ["crimson", "crimson", "emerald", "crimson", "crimson", "gold", "violet", "azure"],
    ]
    assert _find_match_groups(pattern) == []
    game.board = [list(row) for row in pattern]

    res = game.apply_action("human", {"action": "swap", "from": [7, 2], "to": [6, 2]})
    assert res["ok"] is True
    assert res["extra_turn"] is True
    assert game.turn == "human"  # 4-match (actually 5-match!) grants EXTRA TURN!
    assert len(res["cascade_steps"]) >= 2  # initial crimson 5-match + emerald cascade!
    assert res["cascade_steps"][0]["multiplier"] == 1.0
    assert res["cascade_steps"][1]["multiplier"] == 1.25
    assert game.players["bot"]["hp"] < MAX_HP
    assert game.players["human"]["extra_turns"] == 1

    # Verify deadlock auto-reshuffle when board has zero valid moves
    # Repeating diagonal 5-cycle guarantees zero 3-matches and zero valid swaps!
    deadlocked = [
        [GEM_TYPES[(r * 2 + c) % 5] for c in range(GRID_SIZE)]
        for r in range(GRID_SIZE)
    ]
    assert _find_match_groups(deadlocked) == []
    assert find_valid_swaps(deadlocked) == []
    game.board = deadlocked
    steps: list[dict[str, Any]] = []
    reshuffled = game._ensure_playable_or_reshuffle(steps)
    assert reshuffled is True
    assert game.reshuffle_count == 1
    assert steps[-1]["kind"] == "reshuffle"
    assert len(find_valid_swaps(game.board)) >= 1


def test_match3_all_three_skills_and_bot_full_match() -> None:
    game = Match3DuelGame(difficulty="hard", seed=888)
    # Insufficient mana rejected
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "skill", "skill": "nova_blast"})

    # Setup mana + damaged states to test all 3 active skills
    game.players["human"]["hp"] = 70
    game.players["human"]["shield"] = 5
    game.players["human"]["mana"] = 100
    game.players["bot"]["shield"] = 20

    # 1. aegis_pulse (35 mana: +18 shield, +12 hp, does NOT end turn)
    res_aegis = game.apply_action("human", {"action": "skill", "skill": "aegis_pulse"})
    assert res_aegis["ok"] is True
    assert game.players["human"]["mana"] == 65
    assert game.players["human"]["shield"] == 23
    assert game.players["human"]["hp"] == 82
    assert game.turn == "human"

    # Cannot cast same skill twice before swapping
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "skill", "skill": "aegis_pulse"})

    # 2. nova_blast (40 mana: 24 piercing damage bypassing bot's 20 shield!)
    res_nova = game.apply_action("human", {"action": "skill", "skill": "nova_blast"})
    assert res_nova["ok"] is True
    assert game.players["human"]["mana"] == 25
    assert game.players["bot"]["shield"] == 20  # piercing ignores shield!
    assert game.players["bot"]["hp"] == MAX_HP - 24
    assert game.turn == "human"

    # 3. star_beam (55 mana: clears entire row + col = 15 gems & collects effects!)
    game.players["human"]["mana"] = 60
    bot_hp_before = game.players["bot"]["hp"]
    bot_sh_before = game.players["bot"]["shield"]
    res_beam = game.apply_action("human", {"action": "skill", "skill": "star_beam", "row": 3, "col": 4})
    assert res_beam["ok"] is True
    assert res_beam["cascade_steps"][0]["kind"] == "skill_clear"
    assert len(res_beam["cascade_steps"][0]["matched_cells"]) == 15
    assert res_beam["totals"]["gems_cleared"] >= 15
    assert game.turn == "human"
    assert (
        game.players["bot"]["hp"] <= bot_hp_before
        or game.players["bot"]["shield"] <= bot_sh_before
    )

    # Bot prioritizes instant lethal nova_blast over swapping
    g_kill = Match3DuelGame(difficulty="hard", seed=889)
    g_kill.turn = "bot"
    g_kill.players["bot"]["mana"] = 45
    g_kill.players["human"]["hp"] = 20
    g_kill.players["human"]["shield"] = 30
    kill_res = g_kill.bot_step("hard")
    assert kill_res is not None
    assert kill_res["action"] == "skill"
    assert kill_res["skill"] == "nova_blast"
    assert g_kill.finished is True
    assert g_kill.winner == "bot"

    # Full simulated games across all difficulties finish cleanly with zero infinite loops
    for diff in ("easy", "normal", "hard"):
        sim = Match3DuelGame(difficulty=diff, seed=1200 + len(diff))
        guard = 0
        while not sim.finished and guard < 400:
            guard += 1
            if sim.is_bot_turn():
                assert sim.bot_step() is not None
            else:
                swaps = find_valid_swaps(sim.board)
                assert swaps
                r1, c1, r2, c2 = swaps[0]
                sim.apply_action("human", {"action": "swap", "r1": r1, "c1": c1, "r2": r2, "c2": c2})
        assert sim.finished is True
        assert sim.winner in ("human", "bot", "draw")
        assert sim.players["human"]["hp"] >= 0 and sim.players["bot"]["hp"] >= 0
        assert sim.players["human"]["shield"] <= MAX_SHIELD


# ======================================================================
# 2. NeonSnakeGame (光轮贪吃蛇)
# ======================================================================


def test_neon_snake_initial_fruit_growth_boost_and_direction_rules() -> None:
    game = NeonSnakeGame(difficulty="normal", seed=303)
    snap = game.to_dict("human")
    assert snap["grid_width"] == GRID_WIDTH == 20
    assert snap["grid_height"] == GRID_HEIGHT == 16
    assert snap["snakes"]["human"]["length"] == INITIAL_LENGTH == 4
    assert snap["snakes"]["bot"]["length"] == INITIAL_LENGTH == 4
    assert len(snap["fruits"]) >= 1

    # Invalid direction rejected
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "step", "dir": "Z"})

    # 180-degree self-reversal is safely ignored (human moves R, input L keeps R)
    head0 = game.snakes["human"]["body"][0]
    step1 = game.apply_action("human", {"action": "step", "dir": "L"})
    assert step1["ok"] is True
    assert step1["human_dir"] == "R"
    assert game.snakes["human"]["body"][0] == (head0[0] + 1, head0[1])

    # Place a normal starfruit right in front of human -> +1 length & +10 score
    hx, hy = game.snakes["human"]["body"][0]
    game.fruits = [{"x": hx + 1, "y": hy, "kind": "starfruit", "score": STARFRUIT_SCORE}]
    len_before = len(game.snakes["human"]["body"])
    step2 = game.apply_action("human", {"action": "step", "dir": "R"})
    assert len(game.snakes["human"]["body"]) == len_before + 1
    assert game.snakes["human"]["round_score"] == STARFRUIT_SCORE
    assert any(e["kind"] == "starfruit" and e["actor"] == "human" for e in step2["eaten"])

    # Place a Golden Starfruit right in front of human -> +1 length, +25 score, speed boost!
    hx, hy = game.snakes["human"]["body"][0]
    game.fruits = [
        {"x": hx + 1, "y": hy, "kind": "golden_starfruit", "score": GOLDEN_STARFRUIT_SCORE}
    ]
    step3 = game.apply_action("human", {"action": "step", "dir": "R"})
    assert len(game.snakes["human"]["body"]) == len_before + 2
    assert game.snakes["human"]["round_score"] == STARFRUIT_SCORE + GOLDEN_STARFRUIT_SCORE
    assert game.snakes["human"]["boost_ticks"] == GOLDEN_BOOST_TICKS
    assert any(e["kind"] == "golden_starfruit" for e in step3["eaten"])


def test_neon_snake_collisions_vacating_tail_and_best_of_5() -> None:
    # 1. Wall collision
    g_wall = NeonSnakeGame(difficulty="normal", seed=401)
    g_wall.snakes["human"]["body"] = [(0, 2), (1, 2), (2, 2), (3, 2)]
    g_wall.snakes["human"]["dir"] = "L"
    g_wall.snakes["bot"]["body"] = [(15, 10), (16, 10), (17, 10), (18, 10)]
    g_wall.snakes["bot"]["dir"] = "L"
    res = g_wall.apply_action("human", {"action": "step", "dir": "L"})
    assert res["round_ended"] is True
    assert res["round_result"]["winner"] == "bot"
    assert res["round_result"]["human_death"] == "wall"
    assert g_wall.phase == "round_over"
    assert g_wall.round_wins["bot"] == 1
    assert g_wall.round_number == 1

    # Invalid step / round_result during round_over must NOT advance round_number or mutate phase
    with pytest.raises(ValueError):
        g_wall.apply_action("human", {"action": "step", "dir": "INVALID"})
    assert g_wall.phase == "round_over"
    assert g_wall.round_number == 1

    with pytest.raises(ValueError):
        g_wall.apply_action("human", {"action": "round_result", "round_winner": "nobody"})
    assert g_wall.phase == "round_over"
    assert g_wall.round_number == 1

    # next_round transitions cleanly to Round 2
    nr = g_wall.apply_action("human", {"action": "next_round"})
    assert nr["round_number"] == 2
    assert g_wall.phase == "playing"

    # 2. Self collision vs vacating tail rule
    g_tail = NeonSnakeGame(difficulty="normal", seed=402)
    # 2x2 closed square: moving onto own tail (5, 5) while NOT growing MUST succeed!
    g_tail.snakes["human"]["body"] = [(5, 6), (6, 6), (6, 5), (5, 5)]
    g_tail.snakes["human"]["dir"] = "L"
    g_tail.snakes["human"]["pending_growth"] = 0
    g_tail.fruits = [{"x": 10, "y": 10, "kind": "starfruit", "score": STARFRUIT_SCORE}]
    res_safe = g_tail.apply_action("human", {"action": "step", "dir": "U"})
    assert res_safe["round_ended"] is False
    assert g_tail.snakes["human"]["body"][0] == (5, 5)

    # Self collision when hitting non-tail segment
    g_self = NeonSnakeGame(difficulty="normal", seed=403)
    g_self.snakes["human"]["body"] = [(5, 6), (6, 6), (6, 5), (5, 5), (4, 5)]
    g_self.snakes["human"]["dir"] = "L"
    res_self = g_self.apply_action("human", {"action": "step", "dir": "U"})
    assert res_self["round_ended"] is True
    assert res_self["round_result"]["human_death"] == "self"
    assert res_self["round_result"]["winner"] == "bot"

    # 3. Opponent body collision
    g_opp = NeonSnakeGame(difficulty="normal", seed=404)
    g_opp.snakes["human"]["body"] = [(9, 8), (8, 8), (7, 8), (6, 8)]
    g_opp.snakes["human"]["dir"] = "R"
    g_opp.snakes["bot"]["body"] = [(10, 6), (10, 7), (10, 8), (10, 9), (10, 10)]
    g_opp.snakes["bot"]["dir"] = "U"
    res_opp = g_opp.apply_action("human", {"action": "step", "dir": "R"})
    assert res_opp["round_ended"] is True
    assert res_opp["round_result"]["human_death"] == "opponent_body"
    assert res_opp["round_result"]["winner"] == "bot"

    # 4. Head-on simultaneous collision -> Draw round
    g_head = NeonSnakeGame(difficulty="normal", seed=405)
    # Include extra trailing segment (5, 8) so BOTH (11, 7) and (11, 9) are solid non-vacating segments
    g_head.snakes["human"]["body"] = [(9, 8), (8, 8), (7, 8), (11, 7), (11, 9), (5, 8)]
    g_head.snakes["human"]["dir"] = "R"
    g_head.snakes["bot"]["body"] = [(11, 8), (12, 8), (13, 8), (14, 8)]
    g_head.snakes["bot"]["dir"] = "L"
    res_head = g_head.apply_action("human", {"action": "step", "dir": "R"})
    assert res_head["round_ended"] is True
    assert res_head["round_result"]["winner"] == "draw"
    assert res_head["round_result"]["human_death"] == "head_on"
    assert res_head["round_result"]["bot_death"] == "head_on"
    assert g_head.round_draws == 1

    # 4b. Head-swap cross collision -> Draw round
    g_swap = NeonSnakeGame(difficulty="normal", seed=408)
    g_swap.snakes["human"]["body"] = [(9, 8), (8, 8), (10, 7), (10, 9), (5, 8)]
    g_swap.snakes["human"]["dir"] = "R"
    g_swap.snakes["bot"]["body"] = [(10, 8), (11, 8), (12, 8), (13, 8)]
    g_swap.snakes["bot"]["dir"] = "L"
    res_swap = g_swap.apply_action("human", {"action": "step", "dir": "R"})
    assert res_swap["round_ended"] is True
    assert res_swap["round_result"]["winner"] == "draw"
    assert res_swap["round_result"]["human_death"] == "head_on"
    assert res_swap["round_result"]["bot_death"] == "head_on"

    # 5. Best-of-5 first to 3 via batch_steps & validated round_result (anti-tamper clamp!)
    g_bo5 = NeonSnakeGame(difficulty="normal", seed=406)
    batch = g_bo5.apply_action("human", {"action": "batch_steps", "dirs": ["R", "R", "D", "D"]})
    assert batch["ok"] is True
    assert batch["steps_count"] >= 1

    r1 = g_bo5.apply_action(
        "human",
        {"action": "round_result", "round_winner": "human", "human_score": 999_999, "bot_score": 30},
    )
    assert r1["round_result"]["human_score"] == 1500  # anti-tamper clamped!
    assert g_bo5.finished is False
    g_bo5.apply_action("human", {"action": "finish_round", "round_winner": "bot", "bot_score": 40})
    g_bo5.apply_action("human", {"action": "finish_round", "round_winner": "human", "human_score": 60})
    assert g_bo5.finished is False
    g_bo5.apply_action("human", {"action": "finish_round", "round_winner": "human", "human_score": 80})
    assert g_bo5.finished is True
    assert g_bo5.winner == "human"
    assert g_bo5.winner_ids == ["human"]
    assert g_bo5.round_wins["human"] == TARGET_ROUND_WINS


def test_neon_snake_voronoi_ai_avoids_dead_end_trap() -> None:
    game = NeonSnakeGame(difficulty="hard", seed=407)
    # Build a 2-cell dead-end pocket to the LEFT of bot head (3, 1),
    # while DOWN leads to the entire open arena!
    # Bot body length 6: pocket at (2, 1), (1, 1), (0, 1) has only 3 cells < length 6.
    # Wall off row 2 at x=0,1,2 and row 0 at x=0,1,2 using human's trail.
    game.snakes["bot"]["body"] = [(3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (8, 1)]
    game.snakes["bot"]["dir"] = "L"
    game.snakes["human"]["body"] = [
        (3, 0), (2, 0), (1, 0), (0, 0),
        (0, 2), (1, 2), (2, 2),
        (10, 12),
    ]
    game.snakes["human"]["dir"] = "D"
    # Even put a tempting golden starfruit inside the tiny trap!
    game.fruits = [{"x": 1, "y": 1, "kind": "golden_starfruit", "score": GOLDEN_STARFRUIT_SCORE}]
    chosen = game.choose_bot_direction("hard")
    assert chosen == "D"  # Flood-fill Voronoi AI refuses the lethal trap!

    # Full multi-round server-tick simulation terminates cleanly without infinite loops
    sim = NeonSnakeGame(difficulty="normal", seed=409)
    guard = 0
    while not sim.finished and guard < 600:
        guard += 1
        # Human steers straight right toward wall to exercise auto-advance across rounds
        sim.apply_action("human", {"action": "step", "dir": "R"})
    assert sim.finished is True
    assert sim.winner in ("human", "bot", "draw")
    assert len(sim.round_history) >= TARGET_ROUND_WINS


# ======================================================================
# 3. StarlightZumaGame (星轨祖玛)
# ======================================================================


def test_zuma_bezier_spiral_magnetic_rollback_and_angle_shoot() -> None:
    # Verify parametric Bézier spiral curve stays strictly inside [0, 1] x [0, 1]
    pts = [track_point(i / 20) for i in range(21)]
    for x, y in pts:
        assert 0.0 <= x <= 1.0
        assert 0.0 <= y <= 1.0
    assert pts[-1] == VORTEX_POS

    # Deterministic 3-stage magnetic rollback sandwich:
    # [ruby, ruby, sapphire, sapphire, emerald, emerald, sapphire, ruby]
    # Insert "emerald" at index 5 -> pops 3 emeralds (combo 1) ->
    # exposed [sapphire, sapphire] + [sapphire] snap -> pops 3 sapphires (combo 2, magnetic!) ->
    # exposed [ruby, ruby] + [ruby] snap -> pops 3 rubies (combo 3, magnetic!) -> CLEARS ALL!
    chain = [
        {"id": 1, "color": "ruby"},
        {"id": 2, "color": "ruby"},
        {"id": 3, "color": "sapphire"},
        {"id": 4, "color": "sapphire"},
        {"id": 5, "color": "emerald"},
        {"id": 6, "color": "emerald"},
        {"id": 7, "color": "sapphire"},
        {"id": 8, "color": "ruby"},
    ]
    sim = simulate_zuma_insert(chain, 0.72, "emerald", 5, orb_id=99)
    assert sim["max_combo"] == 3
    assert len(sim["combo_steps"]) == 3
    assert sim["combo_steps"][0]["magnetic_pull"] is False
    assert sim["combo_steps"][1]["magnetic_pull"] is True
    assert sim["combo_steps"][2]["magnetic_pull"] is True
    assert sim["removed_count"] == 9
    assert sim["cleared_all"] is True
    assert sim["total_rollback_t"] > 0.0
    assert sim["surge_sent_t"] > 0.0
    assert sim["score_gain"] > CLEAR_BONUS_SCORE

    # Non-clearing 2-stage magnetic rollback pushes head_t backward AND sends surge to bot!
    game = StarlightZumaGame(difficulty="normal", mode="duel", seed=601)
    game.tracks["human"]["chain"] = [
        {"id": 1, "color": "amber"},
        {"id": 2, "color": "ruby"},
        {"id": 3, "color": "ruby"},
        {"id": 4, "color": "sapphire"},
        {"id": 5, "color": "sapphire"},
        {"id": 6, "color": "ruby"},
        {"id": 7, "color": "emerald"},
    ]
    game.tracks["human"]["head_t"] = 0.78
    game.tracks["human"]["current_orb"] = "sapphire"
    game.tracks["human"]["next_orb"] = "amber"

    # swap_orb does not end turn or spend a shot
    sw = game.apply_action("human", {"action": "swap_orb"})
    assert sw["current_orb"] == "amber"
    assert sw["next_orb"] == "sapphire"
    assert game.turn == "human"
    game.apply_action("human", {"action": "swap_orb"})  # swap back to sapphire

    shot = game.apply_action(
        "human", {"action": "shoot", "target_index": 3, "insert_side": "after"}
    )
    assert shot["max_combo"] == 2
    assert shot["combo_steps"][1]["magnetic_pull"] is True
    assert game.tracks["human"]["head_t"] < 0.78  # pushed backward!
    assert game.tracks["bot"]["pending_surge_t"] > 0.0  # surge sent to opponent!
    assert game.is_bot_turn() is True

    # Bot AI takes turn & angle shot works on human's next turn
    bot_res = game.bot_step()
    assert bot_res is not None and bot_res["ok"] is True
    assert game.turn == "human"

    ang_res = game.apply_action("human", {"action": "shoot", "angle": 0.45})
    assert ang_res["ok"] is True
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "shoot", "angle": math.nan})


def test_zuma_solo_clear_vortex_breach_and_full_duel() -> None:
    # Solo mode clear victory
    solo_win = StarlightZumaGame(difficulty="easy", mode="solo", seed=602)
    assert solo_win.is_bot_turn() is False
    assert solo_win.to_dict("human")["tracks"]["bot"] is None
    solo_win.tracks["human"]["chain"] = [
        {"id": 1, "color": "ruby"},
        {"id": 2, "color": "ruby"},
    ]
    solo_win.tracks["human"]["head_t"] = 0.50
    solo_win.tracks["human"]["current_orb"] = "ruby"
    res = solo_win.apply_action(
        "human", {"action": "shoot", "target_index": 0, "insert_side": "after"}
    )
    assert res["cleared_all"] is True
    assert solo_win.finished is True
    assert solo_win.winner == "human"
    assert solo_win.winner_ids == ["human"]

    # Solo mode vortex breach loss
    solo_loss = StarlightZumaGame(difficulty="hard", mode="solo", seed=603)
    solo_loss.tracks["human"]["chain"] = [
        {"id": 1, "color": "ruby"},
        {"id": 2, "color": "sapphire"},
    ]
    solo_loss.tracks["human"]["head_t"] = 0.98
    solo_loss.tracks["human"]["current_orb"] = "emerald"
    res_loss = solo_loss.apply_action(
        "human", {"action": "shoot", "target_index": 0, "insert_side": "before"}
    )
    assert res_loss["breached"] is True
    assert solo_loss.finished is True
    assert solo_loss.winner == "bot"

    # Bot AI discovers swap_orb + magnetic rollback combo on hard difficulty
    g_ai = StarlightZumaGame(difficulty="hard", mode="duel", seed=604)
    g_ai.turn = "bot"
    g_ai.tracks["bot"]["chain"] = [
        {"id": 1, "color": "amber"},
        {"id": 2, "color": "ruby"},
        {"id": 3, "color": "ruby"},
        {"id": 4, "color": "sapphire"},
        {"id": 5, "color": "sapphire"},
        {"id": 6, "color": "ruby"},
        {"id": 7, "color": "emerald"},
    ]
    g_ai.tracks["bot"]["head_t"] = 0.60
    g_ai.tracks["bot"]["current_orb"] = "emerald"
    g_ai.tracks["bot"]["next_orb"] = "sapphire"  # swapping unlocks ×2 rollback combo!
    bot_move = g_ai.bot_step("hard")
    assert bot_move is not None
    assert bot_move["bot_swapped_orb"] is True
    assert bot_move["max_combo"] == 2

    # Full duel simulation across all difficulties finishes cleanly within max_shots
    for diff in ("easy", "normal", "hard"):
        duel = StarlightZumaGame(difficulty=diff, mode="duel", seed=610 + len(diff))
        assert set(duel.palette).issubset(set(ORB_COLORS_ALL))
        guard = 0
        while not duel.finished and guard < 100:
            guard += 1
            if duel.is_bot_turn():
                assert duel.bot_step() is not None
            else:
                duel.apply_action(
                    "human", {"action": "shoot", "target_index": 0, "insert_side": "after"}
                )
        assert duel.finished is True
        assert duel.winner in ("human", "bot", "draw")


# ======================================================================
# 4. MemoryDuelGame (技能记忆翻牌)
# ======================================================================


def test_memory_duel_strict_zero_leak_and_star_sight_isolation() -> None:
    game = MemoryDuelGame(difficulty="normal", seed=701)
    assert len(game._deck) == TOTAL_CARDS == 36
    counts = Counter(game._deck)
    assert len(counts) == TOTAL_PAIRS == 18
    assert all(c == 2 for c in counts.values())

    # Initial snapshot leaks ZERO face-down card symbols
    for viewer in ("human", "bot", "spectator"):
        snap = game.to_dict(viewer)
        assert all(card["symbol"] is None for card in snap["cards"])
        assert snap["peeked_cards"] == []
        assert "bot_memory" not in json.dumps(snap)

    # Human casts star_sight -> ONLY viewer="human" sees the 3 peeked symbols!
    peek_res = game.apply_action("human", {"action": "skill", "skill": "star_sight"})
    assert peek_res["ok"] is True
    assert len(peek_res["peeked_cards"]) == STAR_SIGHT_COUNT == 3

    snap_h = game.to_dict("human")
    snap_b = game.to_dict("bot")
    snap_s = game.to_dict("spectator")
    snap_empty = game.to_dict("")

    peeked_set = {item["index"] for item in snap_h["peeked_cards"]}
    assert len(peeked_set) == 3
    for card in snap_h["cards"]:
        if card["index"] in peeked_set:
            assert card["peeked"] is True
            assert card["symbol"] == game._deck[card["index"]]
        else:
            assert card["peeked"] is False
            assert card["symbol"] is None

    # Bot, spectator, AND empty viewer_id "" see ZERO peeked cards or symbols!
    for other_snap in (snap_b, snap_s, snap_empty):
        assert other_snap["peeked_cards"] == []
        assert all(card["symbol"] is None for card in other_snap["cards"])

    # Flip 1 card -> ONLY that card + human's 3 peeks are visible to human; 32+ cards remain None
    unpeeked = next(i for i in range(TOTAL_CARDS) if i not in peeked_set)
    f1 = game.apply_action("human", {"action": "flip", "index": unpeeked})
    assert f1["flip_number"] == 1
    assert f1["resolved"] is False
    snap_after_f1 = game.to_dict("bot")
    revealed_to_bot = [c["index"] for c in snap_after_f1["cards"] if c["symbol"] is not None]
    assert revealed_to_bot == [unpeeked]

    # Flipping same card twice rejected
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "flip", "index": unpeeked})

    # Bot casts star_sight -> human sees ZERO peeked symbols!
    other_mismatch = next(
        i for i in range(TOTAL_CARDS) if i != unpeeked and game._deck[i] != game._deck[unpeeked]
    )
    game.apply_action("human", {"action": "flip", "index": other_mismatch})
    assert game.is_bot_turn() is True

    bot_peek = game.apply_action("bot", {"action": "skill", "skill": "star_sight"})
    assert bot_peek["peeked_cards"] == []  # zero leak in return payload!
    snap_h_during_bot = game.to_dict("human")
    assert snap_h_during_bot["peeked_cards"] == []
    assert all(card["symbol"] is None for card in snap_h_during_bot["cards"])


def test_memory_duel_match_streak_double_star_and_shuffle_nebula_memory_wipe() -> None:
    game = MemoryDuelGame(difficulty="hard", seed=702)
    # Group indices by symbol
    by_sym: dict[str, list[int]] = {}
    for idx, sym in enumerate(game._deck):
        by_sym.setdefault(sym, []).append(idx)
    pairs = list(by_sym.values())

    # 1. First match: +1 pair, +BASE_PAIR_POINTS, streak=1, extra turn!
    a1, a2 = pairs[0]
    game.apply_action("human", {"action": "flip", "index": a1})
    m1 = game.apply_action("human", {"action": "flip", "index": a2})
    assert m1["matched"] is True
    assert m1["extra_turn"] is True
    assert m1["streak"] == 1
    assert m1["streak_bonus"] == 0
    assert m1["points_gained"] == BASE_PAIR_POINTS
    assert game.turn == "human"
    assert game.players["human"]["pairs"] == 1

    # 2. Second consecutive match with double_star active: (BASE + STREAK_BONUS) * 2!
    game.apply_action("human", {"action": "skill", "skill": "double_star"})
    # Using double_star a second time fails
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "skill", "skill": "double_star"})

    b1, b2 = pairs[1]
    game.apply_action("human", {"action": "flip", "index": b1})
    m2 = game.apply_action("human", {"action": "flip", "index": b2})
    assert m2["matched"] is True
    assert m2["streak"] == 2
    assert m2["streak_bonus"] == STREAK_BONUS_POINTS
    assert m2["double_applied"] is True
    assert m2["points_gained"] == (BASE_PAIR_POINTS + STREAK_BONUS_POINTS) * 2
    assert game.turn == "human"

    # 3. Populate Bot memory across several unmatched cards, then run shuffle_nebula!
    unmatched_indices = [i for i in range(TOTAL_CARDS) if game.matched_by[i] is None]
    for idx in unmatched_indices:
        game._bot_observe(idx, game._deck[idx])
    assert len(game._bot_memory) == len(unmatched_indices)

    deck_before = list(game._deck)
    shuf = game.apply_action("human", {"action": "skill", "skill": "shuffle_nebula"})
    assert shuf["ok"] is True
    shuffled_indices = shuf["shuffled_indices"]
    assert len(shuffled_indices) == SHUFFLE_NEBULA_COUNT == 6
    # Preserves exact multiset of symbols
    assert Counter(game._deck) == Counter(deck_before)
    # Bot STRICTLY forgets every single card affected by shuffle_nebula!
    for idx in shuffled_indices:
        assert idx not in game._bot_memory
    # Cannot use shuffle_nebula while a card is face-up or twice
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "skill", "skill": "shuffle_nebula"})

    # 4. Mismatch resets streak, records last_mismatch, and switches turn to bot
    c1 = next(i for i in range(TOTAL_CARDS) if game.matched_by[i] is None)
    c2 = next(
        i
        for i in range(TOTAL_CARDS)
        if game.matched_by[i] is None and i != c1 and game._deck[i] != game._deck[c1]
    )
    game.apply_action("human", {"action": "flip", "index": c1})
    mis = game.apply_action("human", {"action": "flip", "index": c2})
    assert mis["matched"] is False
    assert mis["extra_turn"] is False
    assert game.players["human"]["streak"] == 0
    assert game.face_up_indices == []
    assert game.last_mismatch is not None
    assert {c["index"] for c in game.last_mismatch["cards"]} == {c1, c2}
    assert game.is_bot_turn() is True


def test_memory_duel_realistic_bot_memory_decay_and_full_games() -> None:
    # Verify calibrated recall probabilities: easy (~45%) < normal (~78%) < hard (~97%)
    assert BOT_RECALL_PROB == {"easy": 0.45, "normal": 0.78, "hard": 0.97}
    rates: dict[str, float] = {}
    trials = 600
    for diff in ("easy", "normal", "hard"):
        g = MemoryDuelGame(difficulty=diff, seed=750)
        for idx in range(10):
            g._bot_observe(idx, g._deck[idx])
        hits = 0
        for _ in range(trials):
            recalled = g._bot_recall_map(diff)
            hits += len(recalled)
        rates[diff] = hits / (trials * 10)

    assert 0.35 <= rates["easy"] <= 0.55
    assert 0.68 <= rates["normal"] <= 0.88
    assert 0.92 <= rates["hard"] <= 1.00
    assert rates["easy"] < rates["normal"] < rates["hard"]

    # Verify age decay reduces recall probability over elapsed moves
    g_decay = MemoryDuelGame(difficulty="normal", seed=751)
    g_decay._bot_observe(0, g_decay._deck[0])
    p_fresh = g_decay._bot_recall_prob_for_entry(g_decay._bot_memory[0], "normal")
    g_decay.move_count += 30
    p_old = g_decay._bot_recall_prob_for_entry(g_decay._bot_memory[0], "normal")
    assert p_old < p_fresh

    # Full simulated matches across all difficulties finish all 18 pairs cleanly!
    for diff in ("easy", "normal", "hard"):
        sim = MemoryDuelGame(difficulty=diff, seed=760 + len(diff))
        guard = 0
        while not sim.finished and guard < 400:
            guard += 1
            if sim.is_bot_turn():
                res = sim.bot_step()
                assert res is not None and res["ok"] is True
            else:
                unmatched = [i for i in range(TOTAL_CARDS) if sim.matched_by[i] is None]
                assert len(unmatched) >= 2
                # Simple deterministic human strategy: flip first two unmatched cards
                sim.apply_action("human", {"action": "flip", "index": unmatched[0]})
                sim.apply_action("human", {"action": "flip", "index": unmatched[1]})
        assert sim.finished is True
        assert sim.winner in ("human", "bot", "draw")
        assert sim.players["human"]["pairs"] + sim.players["bot"]["pairs"] == TOTAL_PAIRS
        # Once finished, to_dict may reveal all cards cleanly
        final_snap = sim.to_dict("human")
        assert all(card["symbol"] is not None for card in final_snap["cards"])
