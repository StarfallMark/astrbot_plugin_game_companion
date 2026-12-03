from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.battleship import (
    BOARD_SIZE,
    CELL_EMPTY,
    CELL_HIT,
    CELL_MISS,
    CELL_SHIP,
    CELL_SUNK,
    TOTAL_SHIP_CELLS,
    BattleshipGame,
    ShipPlacement,
)


def _deterministic_fleet() -> list[ShipPlacement]:
    return [
        ShipPlacement("carrier", "航母", 4, 0, 0, "h"),
        ShipPlacement("cruiser", "巡洋舰", 3, 2, 0, "h"),
        ShipPlacement("destroyer", "驱逐舰", 3, 4, 0, "h"),
        ShipPlacement("submarine", "潜艇", 2, 6, 0, "h"),
    ]


def test_initial_setup_generates_valid_8x8_fleets_for_both_sides() -> None:
    game = BattleshipGame()

    assert game.phase == "setup"
    assert game.turn == "human"
    assert game.winner is None
    assert game.draw is False
    assert game.finished is False
    assert len(game.human_ships) == 4
    assert len(game.bot_ships) == 4

    human_cells = {cell for ship in game.human_ships for cell in ship.cells}
    bot_cells = {cell for ship in game.bot_ships for cell in ship.cells}
    assert len(human_cells) == TOTAL_SHIP_CELLS == 12
    assert len(bot_cells) == TOTAL_SHIP_CELLS == 12
    assert all(0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE for r, c in human_cells | bot_cells)


def test_setup_placement_validation_randomize_and_confirm() -> None:
    game = BattleshipGame(human_ships=_deterministic_fleet())

    # Out-of-bounds placement rejected
    with pytest.raises(ValueError, match="超出"):
        game.place_human_ship("carrier", 0, 6, "h")
    with pytest.raises(ValueError, match="超出"):
        game.place_human_ship("cruiser", 6, 0, "v")

    # Overlap with cruiser at (2,0..2) rejected
    with pytest.raises(ValueError, match="重叠"):
        game.place_human_ship("carrier", 2, 1, "v")

    # Invalid ship id or orientation rejected
    with pytest.raises(ValueError, match="未知"):
        game.place_human_ship("battleship", 0, 0, "h")
    with pytest.raises(ValueError, match="方向"):
        game.place_human_ship("carrier", 0, 0, "diagonal")

    # Valid relocation succeeds
    moved = game.place_human_ship("carrier", 0, 7, "v")
    assert moved["cells"] == [[0, 7], [1, 7], [2, 7], [3, 7]]

    # Randomize works during setup
    ships = game.randomize_human_fleet(seed=123)
    assert len(ships) == 4

    # Cannot fire before confirm_setup
    with pytest.raises(ValueError, match="布阵"):
        game.fire("human", 0, 0)

    game.confirm_setup()
    assert game.phase == "playing"

    # Cannot randomize or move ships once playing
    with pytest.raises(ValueError, match="开战后"):
        game.randomize_human_fleet()
    with pytest.raises(ValueError, match="开战后"):
        game.place_human_ship("submarine", 7, 6, "h")


def test_combat_hit_miss_sink_and_victory() -> None:
    game = BattleshipGame(
        human_ships=_deterministic_fleet(),
        bot_ships=_deterministic_fleet(),
    )
    game.confirm_setup()

    # Miss on (7, 7)
    miss_ev = game.fire("human", 7, 7)
    assert miss_ev["hit"] is False
    assert miss_ev["miss"] is True
    assert miss_ev["sunk_ship"] is None
    assert miss_ev["finished"] is False
    assert game.turn == "bot"

    # Duplicate shot rejected on next turn
    game.fire("bot", 7, 7)
    with pytest.raises(ValueError, match="已经开火"):
        game.fire("human", 7, 7)

    # Sink bot's submarine at (6,0) and (6,1)
    hit1 = game.fire("human", 6, 0)
    assert hit1["hit"] is True
    assert hit1["sunk_ship"] is None
    game.fire("bot", 7, 6)

    hit2 = game.fire("human", 6, 1)
    assert hit2["hit"] is True
    assert hit2["sunk_ship"] is not None
    assert hit2["sunk_ship"]["ship_id"] == "submarine"
    assert game.enemy_ships_remaining == 3

    # Sink all remaining bot ships -> human wins!
    remaining_targets = [
        (0, 0), (0, 1), (0, 2), (0, 3),
        (2, 0), (2, 1), (2, 2),
        (4, 0), (4, 1), (4, 2),
    ]
    bot_miss_coords = [
        (r, c)
        for r in range(BOARD_SIZE)
        for c in range(BOARD_SIZE)
        if (r, c) not in {cell for s in game.human_ships for cell in s.cells}
        and (r, c) not in game.bot_shots
    ]
    last_event = None
    for idx, (tr, tc) in enumerate(remaining_targets):
        if game.turn == "bot":
            br, bc = bot_miss_coords[idx]
            game.fire("bot", br, bc)
        last_event = game.fire("human", tr, tc)

    assert last_event is not None
    assert last_event["finished"] is True
    assert last_event["winner"] == "human"
    assert game.finished is True
    assert game.winner == "human"
    assert game.enemy_ships_remaining == 0


def test_privacy_invariants_for_player_and_spectator() -> None:
    game = BattleshipGame(
        human_ships=_deterministic_fleet(),
        bot_ships=_deterministic_fleet(),
    )
    game.confirm_setup()

    # Fire one hit on bot carrier (0,0) and one miss (7,7)
    game.fire("human", 0, 0)
    game.fire("bot", 7, 7)
    game.fire("human", 7, 7)
    game.fire("bot", 0, 0)

    # Active player snapshot: sees own ships (CELL_SHIP), NEVER sees unhit enemy ships
    player_snap = game.snapshot(viewer_is_player=True)
    assert len(player_snap["human_ships"]) == 4
    assert player_snap["human_board"][0][1] == CELL_SHIP
    assert player_snap["human_board"][0][0] == CELL_HIT
    assert player_snap["human_board"][7][7] == CELL_MISS
    # Enemy board MUST have zero CELL_SHIP (1) and NO enemy_ships list while unfinished!
    assert "enemy_ships" not in player_snap
    assert all(
        cell != CELL_SHIP
        for row in player_snap["enemy_board"]
        for cell in row
    )
    assert player_snap["enemy_board"][0][0] == CELL_HIT
    assert player_snap["enemy_board"][7][7] == CELL_MISS
    assert player_snap["enemy_board"][0][1] == CELL_EMPTY
    assert game.public_snapshot(viewer_is_player=True) == player_snap

    # Spectator snapshot: sees NEITHER side's unhit ships while unfinished!
    spec_snap = game.snapshot(viewer_is_player=False)
    assert "enemy_ships" not in spec_snap
    assert spec_snap["human_ships"] == []
    assert all(
        cell != CELL_SHIP
        for row in spec_snap["human_board"]
        for cell in row
    )
    assert all(
        cell != CELL_SHIP
        for row in spec_snap["enemy_board"]
        for cell in row
    )
    assert spec_snap["human_board"][0][0] == CELL_HIT
    assert spec_snap["human_board"][7][7] == CELL_MISS

    # Sink bot submarine -> cells turn to CELL_SUNK (4) and ship enters enemy_ships_sunk
    game.fire("human", 6, 0)
    game.fire("bot", 7, 6)
    game.fire("human", 6, 1)
    mid_snap = game.snapshot(viewer_is_player=True)
    assert mid_snap["enemy_board"][6][0] == CELL_SUNK
    assert mid_snap["enemy_board"][6][1] == CELL_SUNK
    assert [s["ship_id"] for s in mid_snap["enemy_ships_sunk"]] == ["submarine"]
    assert all(cell != CELL_SHIP for row in mid_snap["enemy_board"] for cell in row)

    # On game finish (via resign): enemy unhit ships ARE revealed as CELL_SHIP (1) and enemy_ships list!
    game.resign_human()
    end_snap = game.snapshot(viewer_is_player=False)
    assert end_snap["finished"] is True
    assert end_snap["enemy_board"][0][1] == CELL_SHIP
    assert end_snap["human_board"][0][1] == CELL_SHIP
    assert len(end_snap["human_ships"]) == 4
    assert len(end_snap["enemy_ships"]) == 4
    assert {s["ship_id"] for s in end_snap["enemy_ships"]} == {
        "carrier",
        "cruiser",
        "destroyer",
        "submarine",
    }


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_produces_unique_legal_shots_and_targets_hits(
    difficulty: str,
) -> None:
    game = BattleshipGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        human_ships=_deterministic_fleet(),
        bot_ships=_deterministic_fleet(),
    )
    game.confirm_setup()

    # Give Bot two aligned horizontal hits on carrier at (0, 1) and (0, 2)
    game.fire("human", 7, 7)
    game.fire("bot", 0, 1)
    game.fire("human", 7, 6)
    game.fire("bot", 0, 2)
    game.fire("human", 7, 5)

    shot = game.choose_bot_shot(seed=11)
    assert 0 <= shot[0] < BOARD_SIZE and 0 <= shot[1] < BOARD_SIZE
    assert shot not in game.bot_shots
    if difficulty in {"normal", "hard"}:
        # Must lock onto the horizontal carrier endpoints (0, 0) or (0, 3)!
        assert shot in {(0, 0), (0, 3)}


def test_hard_bot_completes_full_game_efficiently_without_cheating() -> None:
    game = BattleshipGame(
        difficulty="hard",
        human_ships=_deterministic_fleet(),
        bot_ships=_deterministic_fleet(),
    )
    game.confirm_setup()

    # Human always fires misses while Bot hunts the full 12-cell fleet
    bot_ship_cells = {cell for s in game.bot_ships for cell in s.cells}
    human_misses = [
        (r, c)
        for r in range(BOARD_SIZE)
        for c in range(BOARD_SIZE)
        if (r, c) not in bot_ship_cells
    ]
    miss_idx = 0
    while not game.finished:
        if game.turn == "human":
            r, c = human_misses[miss_idx]
            miss_idx += 1
            game.fire("human", r, c)
        else:
            r, c = game.choose_bot_shot(seed=100 + len(game.bot_shots))
            game.fire("bot", r, c)

    assert game.winner == "bot"
    # Heatmap + parity on 8x8 should finish well below all 64 cells
    assert len(game.bot_shots) <= 50


def test_bot_ai_never_peeks_at_unhit_human_ships() -> None:
    # Two games with identical bot_shots (zero hits so far) but completely different
    # unhit human ship layouts MUST choose the exact same shot under identical seed & parity.
    fleet_a = _deterministic_fleet()
    fleet_b = [
        ShipPlacement("carrier", "航母", 4, 0, 7, "v"),
        ShipPlacement("cruiser", "巡洋舰", 3, 0, 5, "v"),
        ShipPlacement("destroyer", "驱逐舰", 3, 4, 7, "v"),
        ShipPlacement("submarine", "潜艇", 2, 6, 4, "h"),
    ]
    game_a = BattleshipGame(difficulty="hard", human_ships=fleet_a, _hunt_parity=0)
    game_b = BattleshipGame(difficulty="hard", human_ships=fleet_b, _hunt_parity=0)
    game_a.confirm_setup()
    game_b.confirm_setup()

    # Fire one miss each
    game_a.fire("human", 0, 0)
    game_b.fire("human", 0, 0)
    shot_a = game_a.choose_bot_shot(seed=999)
    shot_b = game_b.choose_bot_shot(seed=999)
    assert shot_a == shot_b
