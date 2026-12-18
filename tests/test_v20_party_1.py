from __future__ import annotations

import json
import re
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20MultiProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.fake_artist import (
    CATEGORIES,
    MAX_POINTS_PER_STROKE,
    PROMPT_LIBRARY,
    PROMPTS_BY_CATEGORY,
    FakeArtistGame,
    validate_stroke_points,
)
from astrbot_plugin_game_companion.games_v20.starlight_dixit import (
    DIXIT_CARDS_BY_ID,
    DIXIT_DECK,
    HAND_SIZE,
    MOTIF_KINDS,
    SKY_MOODS,
    StarlightDixitGame,
    score_clue_card_affinity,
)

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _make_players(
    count: int = 4,
    *,
    humans: int = 1,
) -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    for i in range(count):
        is_ai = i >= humans
        players.append(
            {
                "id": f"p{i + 1}",
                "name": f"画师{i + 1}" if not is_ai else f"星灵AI{i + 1}",
                "is_ai": is_ai,
                "seat": i,
            }
        )
    return players


def _sample_stroke(offset: float = 0.0) -> list[list[float]]:
    x0 = round(0.18 + offset * 0.05, 4)
    x1 = round(0.50 + offset * 0.03, 4)
    x2 = round(0.76 - offset * 0.02, 4)
    return [[x0, 0.30], [x1, 0.55], [x2, 0.42]]


def _complete_fake_artist_drawing(game: FakeArtistGame) -> None:
    """Advance FakeArtistGame cleanly through all drawing turns until voting."""
    step_idx = 0
    while game.phase == "drawing":
        cur = game.current_turn_player_id()
        assert cur is not None
        res = game.apply_action(
            cur,
            {"action": "draw_stroke", "points": _sample_stroke(step_idx % 5)},
        )
        assert res["ok"] is True
        step_idx += 1
        assert step_idx <= 30


# ======================================================================
# 1. V20 Registry Loader & Mandatory Contract Checks
# ======================================================================


def test_v20_registry_loads_both_party_engines_and_matches_protocol() -> None:
    assert load_v20_game_class("fake_artist") is FakeArtistGame
    assert load_v20_game_class("starlight_dixit") is StarlightDixitGame

    players = _make_players(4, humans=1)
    fa = FakeArtistGame(players=players, difficulty="困难", seed=11)
    dx = StarlightDixitGame(players=players, difficulty="简单", seed=22)

    assert isinstance(fa, V20MultiProtocol)
    assert isinstance(dx, V20MultiProtocol)

    assert fa.GAME_TYPE == "fake_artist"
    assert fa.GAME_KIND == "multi"
    assert (fa.MIN_PLAYERS, fa.MAX_PLAYERS, fa.DEFAULT_PLAYERS) == (3, 6, 4)
    assert fa.SUPPORTS_SOLO is False and fa.SUPPORTS_COOP is False
    assert fa.difficulty == "hard"

    assert dx.GAME_TYPE == "starlight_dixit"
    assert dx.GAME_KIND == "multi"
    assert (dx.MIN_PLAYERS, dx.MAX_PLAYERS, dx.DEFAULT_PLAYERS) == (3, 6, 4)
    assert dx.SUPPORTS_SOLO is False and dx.SUPPORTS_COOP is False
    assert dx.difficulty == "easy"

    # Also supports legacy V15-style player dicts (seat_id / visitor_number)
    legacy_players = [
        {"seat_id": "h_1", "visitor_number": 1, "name": "访客1", "is_ai": False},
        {"seat_id": "ai_1", "visitor_number": None, "name": "星澜", "is_ai": True},
        {"seat_id": "ai_2", "visitor_number": None, "name": "星眠", "is_ai": True},
    ]
    fa_legacy = FakeArtistGame(legacy_players, seed=33)
    dx_legacy = StarlightDixitGame(legacy_players, seed=44)
    assert len(fa_legacy.to_dict("h_1")["players"]) == 3
    assert len(dx_legacy.to_dict("h_1")["players"]) == 3

    # Player count bounds strictly enforced
    for cls in (FakeArtistGame, StarlightDixitGame):
        with pytest.raises(ValueError):
            cls(players=_make_players(2))
        with pytest.raises(ValueError):
            cls(players=_make_players(7))
        with pytest.raises(ValueError):
            cls(players=[{"id": "dup", "name": "A"}, {"id": "dup", "name": "B"}, {"id": "c", "name": "C"}])


# ======================================================================
# 2. FakeArtistGame: 88 Vector Prompts Library & Stroke Validation
# ======================================================================


def test_fake_artist_prompt_library_80_plus_across_8_categories_valid_guides() -> None:
    assert len(CATEGORIES) == 8
    assert len(PROMPT_LIBRARY) >= 80
    assert len(PROMPT_LIBRARY) == 88

    seen_ids: set[str] = set()
    seen_words: set[str] = set()
    for cat in CATEGORIES:
        entries = PROMPTS_BY_CATEGORY[cat]
        assert len(entries) >= 10, f"Category {cat} has too few prompts"

    for entry in PROMPT_LIBRARY:
        assert entry.prompt_id not in seen_ids
        assert entry.word not in seen_words
        seen_ids.add(entry.prompt_id)
        seen_words.add(entry.word)
        assert entry.category in CATEGORIES
        assert 5 <= len(entry.stroke_guides) <= 8, (
            f"Prompt {entry.word} has {len(entry.stroke_guides)} stroke guides"
        )
        for stroke in entry.stroke_guides:
            # Convert tuples to lists and pass through the exact same validator!
            pts_list = [[pt[0], pt[1]] for pt in stroke]
            validated = validate_stroke_points(pts_list)
            assert len(validated) >= 2
            for x, y in validated:
                assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0


def test_fake_artist_stroke_validation_rejects_bad_coords_and_max_points() -> None:
    # Valid stroke
    ok = validate_stroke_points([[0.1, 0.2], [0.4, 0.5], [0.8, 0.7]])
    assert len(ok) == 3

    # Non-list / empty / single point
    for bad in (None, "stroke", [], [[0.5, 0.5]]):
        with pytest.raises(ValueError):
            validate_stroke_points(bad)

    # Exceeds MAX_POINTS_PER_STROKE
    too_many = [
        [round(i / (MAX_POINTS_PER_STROKE + 1), 4), 0.5]
        for i in range(MAX_POINTS_PER_STROKE + 1)
    ]
    with pytest.raises(ValueError):
        validate_stroke_points(too_many)

    # Out-of-bounds coordinates (must be strictly normalized [0..1])
    for bad_pts in (
        [[-0.01, 0.5], [0.5, 0.5]],
        [[0.2, 0.5], [1.01, 0.5]],
        [[0.2, -0.2], [0.5, 0.5]],
        [[0.2, 0.5], [0.5, 1.5]],
        [[float("nan"), 0.5], [0.5, 0.5]],
        [[float("inf"), 0.5], [0.5, 0.5]],
        [[True, 0.5], [0.5, 0.5]],
        [[0.5], [0.6, 0.6]],
        [[0.5, 0.5], [0.5, 0.5]],  # zero length
    ):
        with pytest.raises(ValueError):
            validate_stroke_points(bad_pts)

    # Engine-level enforcement: wrong turn, bad width, server-assigned ink color
    game = FakeArtistGame(
        players=_make_players(4, humans=4),
        prompt_id="fa_01",
        fake_artist_id="p4",
        seed=101,
    )
    cur = game.current_turn_player_id()
    assert cur is not None
    other = next(p["id"] for p in _make_players(4) if p["id"] != cur)
    with pytest.raises(ValueError):
        game.apply_action(other, {"action": "draw_stroke", "points": _sample_stroke()})
    with pytest.raises(ValueError):
        game.apply_action(
            cur,
            {"action": "draw_stroke", "points": _sample_stroke(), "width": True},
        )

    res = game.apply_action(
        cur,
        {
            "action": "draw_stroke",
            "points": _sample_stroke(),
            "color": "#000000",  # spoofed color must be ignored!
        },
    )
    assert res["ok"] is True
    snap = game.to_dict(cur)
    player_color = next(p["color"] for p in snap["players"] if p["id"] == cur)
    assert snap["strokes"][0]["color"] == player_color


# ======================================================================
# 3. FakeArtistGame: Strict Zero-Leak Isolation & All 3 Win Outcomes
# ======================================================================


def test_fake_artist_strict_zero_leak_across_all_phases() -> None:
    game = FakeArtistGame(
        players=_make_players(4, humans=4),
        prompt_id="fa_01",  # 动物 · 长颈鹿
        fake_artist_id="p4",
        seed=202,
    )
    secret_word = "长颈鹿"

    # Phase 1: drawing — verify zero leak for Fake, Real, and Spectator
    fake_snap = game.to_dict("p4")
    real_snap = game.to_dict("p1")
    spec_snap = game.to_dict("")

    assert fake_snap["category"] == "动物"
    assert fake_snap["my_role"] == "fake"
    assert fake_snap["secret_word"] is None
    assert fake_snap["fake_artist_id"] is None
    assert fake_snap["guess_options"] is None
    assert all(p["role"] is None for p in fake_snap["players"])
    assert secret_word not in json.dumps(fake_snap, ensure_ascii=False)

    assert real_snap["category"] == "动物"
    assert real_snap["my_role"] == "real"
    assert real_snap["secret_word"] == secret_word
    assert real_snap["fake_artist_id"] is None
    assert real_snap["guess_options"] is None
    assert all(p["role"] is None for p in real_snap["players"])

    assert spec_snap["category"] == "动物"
    assert spec_snap["my_role"] is None
    assert spec_snap["secret_word"] is None
    assert spec_snap["fake_artist_id"] is None
    assert all(p["role"] is None for p in spec_snap["players"])
    assert secret_word not in json.dumps(spec_snap, ensure_ascii=False)

    # Complete all 8 drawing strokes (2 full rounds x 4 players)
    _complete_fake_artist_drawing(game)
    assert game.phase == "voting"
    assert len(game.to_dict("p1")["strokes"]) == 8

    # Phase 2: voting — votes are secret, self-vote & double-vote blocked
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "vote", "target_id": "p1"})

    game.apply_action("p1", {"action": "vote", "target_id": "p4"})
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "vote", "target_id": "p2"})

    mid_vote_snap = game.to_dict("p2")
    assert mid_vote_snap["my_vote"] is None
    assert mid_vote_snap["vote_counts"] is None
    assert all(p["voted_for"] is None for p in mid_vote_snap["players"])
    assert mid_vote_snap["fake_artist_id"] is None
    assert secret_word not in json.dumps(game.to_dict("p4"), ensure_ascii=False)

    # Catch p4 by plurality -> transitions to fake_guess!
    game.apply_action("p2", {"action": "vote", "target_id": "p4"})
    game.apply_action("p3", {"action": "vote", "target_id": "p4"})
    game.apply_action("p4", {"action": "vote", "target_id": "p1"})
    assert game.phase == "fake_guess"
    assert game.finished is False

    # Phase 3: fake_guess — secret_word STILL hidden from Fake & spectator,
    # fake_artist_id & roles STILL hidden from EVERYONE until finished!
    for vid in ("p1", "p4", ""):
        s = game.to_dict(vid)
        assert s["fake_artist_id"] is None
        assert all(p["role"] is None for p in s["players"])
        assert s["guess_options"] is not None and len(s["guess_options"]) == 4
        assert secret_word in s["guess_options"]
    assert game.to_dict("p4")["secret_word"] is None
    assert game.to_dict("")["secret_word"] is None
    assert game.to_dict("p1")["secret_word"] == secret_word

    # Non-fake cannot guess
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "guess_word", "word": secret_word})

    # Fake misses -> Real Artists win!
    wrong_word = next(w for w in game.to_dict("p4")["guess_options"] if w != secret_word)
    res = game.apply_action("p4", {"action": "guess_word", "word": wrong_word})
    assert res["finished"] is True
    assert res["guess_correct"] is False
    assert game.phase == "finished"
    assert game.finished is True
    assert game.winner == "real"
    assert set(game.winner_ids) == {"p1", "p2", "p3"}

    # Phase 4: finished — full reveal & summary
    final_snap = game.to_dict("p4")
    assert final_snap["secret_word"] == secret_word
    assert final_snap["fake_artist_id"] == "p4"
    assert final_snap["fake_guess"] == wrong_word
    assert final_snap["guess_correct"] is False
    assert final_snap["reference_strokes"] is not None
    assert next(p["role"] for p in final_snap["players"] if p["id"] == "p4") == "fake"
    assert next(p["role"] for p in final_snap["players"] if p["id"] == "p1") == "real"
    json.dumps(final_snap, ensure_ascii=False)

    summary = game.get_result_summary()
    assert summary["winner"] == "real"
    assert summary["secret_word"] == secret_word
    assert summary["fake_artist_id"] == "p4"
    assert summary["move_count"] == game.move_count


def test_fake_artist_fake_wins_by_nailing_guess_or_escaping_vote() -> None:
    # Outcome A: Fake caught, nails free-text guess with punctuation/spaces -> Fake wins!
    g_steal = FakeArtistGame(
        players=_make_players(3, humans=3),
        prompt_id="fa_02",  # 动物 · 企鹅
        fake_artist_id="p3",
        seed=303,
    )
    _complete_fake_artist_drawing(g_steal)
    g_steal.apply_action("p1", {"action": "vote", "target_id": "p3"})
    g_steal.apply_action("p2", {"action": "vote", "target_id": "p3"})
    g_steal.apply_action("p3", {"action": "vote", "target_id": "p1"})
    assert g_steal.phase == "fake_guess"

    res = g_steal.apply_action("p3", {"action": "guess_word", "word": " 企鹅！ "})
    assert res["guess_correct"] is True
    assert g_steal.finished is True
    assert g_steal.winner == "fake"
    assert g_steal.winner_ids == ["p3"]

    # Outcome B: Real artist wrongly accused -> Fake wins immediately (no fake_guess)
    g_wrong = FakeArtistGame(
        players=_make_players(4, humans=4),
        prompt_id="fa_12",
        fake_artist_id="p4",
        seed=304,
    )
    _complete_fake_artist_drawing(g_wrong)
    g_wrong.apply_action("p1", {"action": "vote", "target_id": "p2"})
    g_wrong.apply_action("p2", {"action": "vote", "target_id": "p1"})
    g_wrong.apply_action("p3", {"action": "vote", "target_id": "p2"})
    g_wrong.apply_action("p4", {"action": "vote", "target_id": "p2"})
    assert g_wrong.phase == "finished"
    assert g_wrong.finished is True
    assert g_wrong.winner == "fake"
    assert g_wrong.winner_ids == ["p4"]

    # Outcome C: 2-2 tie vote -> Fake escapes and wins immediately!
    g_tie = FakeArtistGame(
        players=_make_players(4, humans=4),
        prompt_id="fa_25",
        fake_artist_id="p4",
        seed=305,
    )
    _complete_fake_artist_drawing(g_tie)
    g_tie.apply_action("p1", {"action": "vote", "target_id": "p4"})
    g_tie.apply_action("p2", {"action": "vote", "target_id": "p4"})
    g_tie.apply_action("p3", {"action": "vote", "target_id": "p1"})
    g_tie.apply_action("p4", {"action": "vote", "target_id": "p1"})
    assert g_tie.phase == "finished"
    assert g_tie.finished is True
    assert g_tie.winner == "fake"
    assert g_tie.winner_ids == ["p4"]


def test_fake_artist_full_ai_simulation_and_takeover() -> None:
    for n_players, diff, seed in ((3, "easy", 1), (4, "normal", 2), (5, "hard", 3), (6, "hard", 4)):
        game = FakeArtistGame(
            players=_make_players(n_players, humans=0),
            difficulty=diff,
            seed=seed,
        )
        steps = 0
        while not game.finished:
            ev = game.ai_step()
            assert ev is not None and ev["ok"] is True
            steps += 1
            assert steps <= 40, "FakeArtist AI loop exceeded safety bound"
            json.dumps(game.to_dict("p1"), ensure_ascii=False)
        assert game.winner in {"real", "fake"}
        assert len(game.winner_ids) >= 1
        assert game.ai_step() is None

    # Takeover test: human drops mid-game -> AI seamlessly takes over and finishes
    mixed = FakeArtistGame(players=_make_players(4, humans=1), seed=999)
    assert mixed.takeover_player_as_ai("unknown_id") is False
    # Explicit ai_step(ai_id=...) returns None for non-pending / human player
    assert mixed.ai_step(ai_id="p1") is None
    assert mixed.takeover_player_as_ai("p1") is True
    first_pending = mixed.pending_ai_ids()[0]
    targeted = mixed.ai_step(ai_id=first_pending)
    assert targeted is not None and targeted["ok"] is True
    steps = 1
    while not mixed.finished:
        ev = mixed.ai_step()
        assert ev is not None
        steps += 1
        assert steps <= 40
    assert mixed.finished is True


def test_fake_artist_ai_fake_stroke_corner_regression() -> None:
    """Corner human strokes must NEVER clamp AI fake strokes to zero length."""
    corner_strokes = (
        [[0.04, 0.04], [0.05, 0.04]],
        [[0.0, 0.0], [0.01, 0.0]],
        [[0.99, 0.01], [0.98, 0.01]],
        [[0.01, 0.99], [0.02, 0.99]],
        [[0.96, 0.96], [0.95, 0.96]],
    )
    for corner in corner_strokes:
        for seed in range(100):
            game = FakeArtistGame(
                players=_make_players(3, humans=1),
                prompt_id="fa_01",
                fake_artist_id="p2",
                seed=seed,
            )
            # Force p1 (human) first, then p2 (AI fake) second
            game._turn_order = ["p1", "p2", "p3"]
            game._turn_index = 0
            game.apply_action("p1", {"action": "draw_stroke", "points": corner})
            res = game.ai_step(ai_id="p2")
            assert res is not None and res["ok"] is True
            fake_pts = game.to_dict("p1")["strokes"][-1]["points"]
            validated = validate_stroke_points(fake_pts)
            assert len(validated) >= 2


# ======================================================================
# 4. StarlightDixitGame: 64 Art Cards Deck & Affinity Scoring
# ======================================================================


def test_starlight_dixit_64_cards_art_spec_invariants() -> None:
    assert len(DIXIT_DECK) == 64
    assert len(DIXIT_CARDS_BY_ID) == 64

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    used_motifs: set[str] = set()

    for card in DIXIT_DECK:
        assert card.id not in seen_ids
        assert card.title not in seen_titles
        seen_ids.add(card.id)
        seen_titles.add(card.title)

        assert len(card.palette) == 3
        for hex_color in card.palette:
            assert _HEX_RE.match(hex_color), f"Invalid hex {hex_color} in {card.id}"
        assert card.sky_mood in SKY_MOODS
        assert 2 <= len(card.motifs) <= 4
        for m in card.motifs:
            assert m["kind"] in MOTIF_KINDS
            used_motifs.add(m["kind"])
            assert 0.10 <= float(m["x"]) <= 0.90
            assert 0.10 <= float(m["y"]) <= 0.90
            assert 0.40 <= float(m["scale"]) <= 1.40
            assert _HEX_RE.match(m["tint"])
        assert len(card.tags) >= 5
        assert len(card.poetic_clues) == 3
        assert len(set(card.poetic_clues)) == 3
        for clue in card.poetic_clues:
            assert 4 <= len(clue) <= 40
            assert card.title not in clue, f"Clue should not literally expose title: {card.id}"

    # Verify all required iconic Starlight motifs appear in the deck
    required_motifs = {
        "crescent_moon",
        "hourglass",
        "paper_boat",
        "lighthouse",
        "floating_whale",
        "shattered_mirror",
        "clockwork_bird",
        "stairway_to_stars",
        "lantern_tree",
        "crystal_key",
        "cat_on_comet",
        "music_box",
    }
    assert required_motifs.issubset(used_motifs)

    # Semantic affinity ranks a card higher for its own poetic clue than an unrelated card
    boat_card = DIXIT_CARDS_BY_ID["dixit_01"]  # 星河纸船
    watch_card = DIXIT_CARDS_BY_ID["dixit_18"]  # 怀表逆时
    assert score_clue_card_affinity(boat_card, boat_card.poetic_clues[0]) > score_clue_card_affinity(
        watch_card, boat_card.poetic_clues[0]
    )


# ======================================================================
# 5. StarlightDixitGame: Exact Official Dixit Scoring Edge Cases
# ======================================================================


def _play_dixit_round_to_voting(
    game: StarlightDixitGame,
    *,
    clue: str = "星河下的温柔梦境",
) -> dict[str, str]:
    """Have storyteller + all non-storytellers submit their first hand card."""
    st_id = game.to_dict("p1")["storyteller_id"]
    submitted: dict[str, str] = {}

    st_card = game.to_dict(st_id)["my_hand"][0]["id"]
    res = game.apply_action(
        st_id, {"action": "submit_story", "card_id": st_card, "clue": clue}
    )
    assert res["ok"] is True
    submitted[st_id] = st_card
    assert game.phase == "decoy_pick"

    for p in game.to_dict(st_id)["players"]:
        pid = p["id"]
        if pid == st_id:
            continue
        cid = game.to_dict(pid)["my_hand"][0]["id"]
        r = game.apply_action(pid, {"action": "submit_decoy", "card_id": cid})
        assert r["ok"] is True
        submitted[pid] = cid

    assert game.phase == "voting"
    return submitted


def test_starlight_dixit_scoring_all_correct() -> None:
    game = StarlightDixitGame(
        players=_make_players(4, humans=4),
        target_score=20,
        max_rounds=6,
        seed=501,
    )
    submitted = _play_dixit_round_to_voting(game)
    st_card = submitted["p1"]

    # ALL non-storytellers (p2, p3, p4) guess p1's card -> ST 0, others +2!
    game.apply_action("p2", {"action": "vote_card", "card_id": st_card})
    game.apply_action("p3", {"action": "vote_card", "card_id": st_card})
    res = game.apply_action("p4", {"action": "vote_card", "card_id": st_card})
    assert res["outcome"] == "all_correct"
    assert game.phase == "round_result"

    scores = {p["id"]: p["score"] for p in game.to_dict("p1")["players"]}
    assert scores == {"p1": 0, "p2": 2, "p3": 2, "p4": 2}
    # All hands replenished back to 6 cards!
    for pid in ("p1", "p2", "p3", "p4"):
        assert len(game.to_dict(pid)["my_hand"]) == HAND_SIZE


def test_starlight_dixit_scoring_none_correct_with_decoy_bonuses() -> None:
    game = StarlightDixitGame(
        players=_make_players(4, humans=4),
        target_score=20,
        max_rounds=6,
        seed=502,
    )
    submitted = _play_dixit_round_to_voting(game)

    # NONE guess p1's card:
    # p2 votes p3's decoy; p3 votes p2's decoy; p4 votes p3's decoy
    # Official Dixit: ST=0, every other player +2 base + decoy bonus (+1 per lured vote)!
    game.apply_action("p2", {"action": "vote_card", "card_id": submitted["p3"]})
    game.apply_action("p3", {"action": "vote_card", "card_id": submitted["p2"]})
    res = game.apply_action("p4", {"action": "vote_card", "card_id": submitted["p3"]})
    assert res["outcome"] == "none_correct"
    assert game.phase == "round_result"

    scores = {p["id"]: p["score"] for p in game.to_dict("p1")["players"]}
    assert scores == {
        "p1": 0,      # storyteller gets 0
        "p2": 2 + 1,  # +2 base + 1 vote from p3
        "p3": 2 + 2,  # +2 base + 2 votes from p2 & p4
        "p4": 2 + 0,  # +2 base + 0 votes
    }


def test_starlight_dixit_scoring_partial_correct_with_decoy_bonuses() -> None:
    game = StarlightDixitGame(
        players=_make_players(4, humans=4),
        target_score=20,
        max_rounds=6,
        seed=503,
    )
    submitted = _play_dixit_round_to_voting(game)

    # PARTIAL guess:
    # p2 guesses ST (p1) -> +3 correct
    # p3 votes p2's decoy -> 0 base, gives p2 +1 decoy bonus
    # p4 votes p2's decoy -> 0 base, gives p2 +1 decoy bonus
    game.apply_action("p2", {"action": "vote_card", "card_id": submitted["p1"]})
    game.apply_action("p3", {"action": "vote_card", "card_id": submitted["p2"]})
    res = game.apply_action("p4", {"action": "vote_card", "card_id": submitted["p2"]})
    assert res["outcome"] == "partial_correct"

    scores = {p["id"]: p["score"] for p in game.to_dict("p1")["players"]}
    assert scores == {
        "p1": 3,      # storyteller +3
        "p2": 3 + 2,  # +3 correct guess + 2 lured votes!
        "p3": 0,
        "p4": 0,
    }

    # Verify next_round rotates Storyteller to p2
    nxt = game.apply_action("p1", {"action": "next_round"})
    assert nxt["ok"] is True
    assert game.round == 2
    assert game.phase == "storyteller_pick"
    assert game.to_dict("p1")["storyteller_id"] == "p2"


# ======================================================================
# 6. StarlightDixitGame: Strict Zero-Leak, Validation & Target/Round Endings
# ======================================================================


def test_starlight_dixit_strict_zero_leak_and_illegal_action_guards() -> None:
    game = StarlightDixitGame(
        players=_make_players(4, humans=4),
        target_score=20,
        max_rounds=6,
        seed=601,
    )

    # Hands are strictly isolated per viewer
    hands = {pid: {c["id"] for c in game.to_dict(pid)["my_hand"]} for pid in ("p1", "p2", "p3", "p4")}
    for pid in ("p1", "p2", "p3", "p4"):
        assert len(hands[pid]) == HAND_SIZE
        snap_str = json.dumps(game.to_dict(pid), ensure_ascii=False)
        for other_id, other_hand in hands.items():
            if other_id != pid:
                assert hands[pid].isdisjoint(other_hand)
                for cid in other_hand:
                    assert cid not in snap_str
    # Spectator sees zero hand cards
    assert game.to_dict("")["my_hand"] == []

    # Validation guards in storyteller_pick
    with pytest.raises(ValueError):
        game.apply_action("p2", {"action": "submit_story", "card_id": next(iter(hands["p2"])), "clue": "越权"})
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "submit_story", "card_id": next(iter(hands["p2"])), "clue": "不是手牌"})
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "submit_story", "card_id": next(iter(hands["p1"])), "clue": "   "})

    # Submit story -> decoy_pick zero-leak (no table cards visible yet!)
    st_card = next(iter(hands["p1"]))
    game.apply_action("p1", {"action": "submit_story", "card_id": st_card, "clue": "月光落在旧信封上"})
    assert game.phase == "decoy_pick"
    for vid in ("p2", "p3", "p4", ""):
        s = game.to_dict(vid)
        assert s["table_cards"] == []
        assert s["storyteller_card_id"] is None
        assert st_card not in json.dumps(s, ensure_ascii=False)

    # Storyteller cannot submit decoy
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "submit_decoy", "card_id": game.to_dict("p1")["my_hand"][0]["id"]})

    decoy_cards = {}
    for pid in ("p2", "p3", "p4"):
        cid = game.to_dict(pid)["my_hand"][0]["id"]
        decoy_cards[pid] = cid
        game.apply_action(pid, {"action": "submit_decoy", "card_id": cid})

    assert game.phase == "voting"

    # STRICT ZERO-LEAK during voting: card owners, storyteller card, and voters hidden!
    for vid in ("p1", "p2", "p3", "p4", ""):
        snap = game.to_dict(vid)
        assert snap["storyteller_card_id"] is None
        assert len(snap["table_cards"]) == 4
        mine_count = 0
        for tc in snap["table_cards"]:
            assert tc["owner_id"] is None
            assert tc["owner_name"] is None
            assert tc["is_storyteller_card"] is None
            assert tc["voters"] is None
            assert tc["vote_count"] is None
            if tc["is_mine"]:
                mine_count += 1
        assert mine_count == (0 if vid == "" else 1)

    # Storyteller cannot vote; non-storytellers CANNOT vote for their own card!
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "vote_card", "card_id": decoy_cards["p2"]})
    with pytest.raises(ValueError):
        game.apply_action("p2", {"action": "vote_card", "card_id": decoy_cards["p2"]})

    # Cast valid votes -> reveal!
    game.apply_action("p2", {"action": "vote_card", "card_id": st_card})
    with pytest.raises(ValueError):
        game.apply_action("p2", {"action": "vote_card", "card_id": decoy_cards["p3"]})
    game.apply_action("p3", {"action": "vote_card", "card_id": decoy_cards["p4"]})
    game.apply_action("p4", {"action": "vote_card", "card_id": st_card})

    assert game.phase == "round_result"
    rev = game.to_dict("p2")
    assert rev["storyteller_card_id"] == st_card
    assert sum(1 for tc in rev["table_cards"] if tc["is_storyteller_card"]) == 1
    assert all(tc["owner_id"] is not None for tc in rev["table_cards"])
    # Even during round_result, other players' NEW hands stay hidden!
    other_hand_p3 = {c["id"] for c in game.to_dict("p3")["my_hand"]}
    rev_str = json.dumps(rev, ensure_ascii=False)
    for cid in other_hand_p3:
        assert cid not in rev_str


def test_starlight_dixit_target_score_finish_and_draw_tie() -> None:
    # Target score = 6 -> ends early in 2 rounds instead of waiting for max_rounds=6!
    game = StarlightDixitGame(
        players=_make_players(4, humans=4),
        target_score=6,
        max_rounds=6,
        seed=701,
    )
    sub1 = _play_dixit_round_to_voting(game, clue="第一轮星语")
    # p2 guesses right (+3) and lures p3 & p4 (+2) -> p2 hits 5 pts
    game.apply_action("p2", {"action": "vote_card", "card_id": sub1["p1"]})
    game.apply_action("p3", {"action": "vote_card", "card_id": sub1["p2"]})
    game.apply_action("p4", {"action": "vote_card", "card_id": sub1["p2"]})
    assert game.finished is False
    game.apply_action("p1", {"action": "next_round"})

    # Round 2 (storyteller p2): partial guess where p1 guesses right (+3 -> 6)
    # while p3 & p4 trade decoy votes -> p2 gets +3 -> 8 pts >= 6 -> solo win for p2!
    sub2 = _play_dixit_round_to_voting(game, clue="第二轮星语")
    game.apply_action("p1", {"action": "vote_card", "card_id": sub2["p2"]})
    game.apply_action("p3", {"action": "vote_card", "card_id": sub2["p4"]})
    game.apply_action("p4", {"action": "vote_card", "card_id": sub2["p3"]})
    assert game.finished is True
    assert game.phase == "finished"
    assert game.round == 2
    assert game.winner == "p2"
    assert game.winner_ids == ["p2"]
    scores2 = {p["id"]: p["score"] for p in game.to_dict("p1")["players"]}
    assert scores2 == {"p1": 6, "p2": 8, "p3": 1, "p4": 1}

    # Draw tie test: 1-round game where all guess right -> p2, p3, p4 all tie at 2 pts!
    tie_game = StarlightDixitGame(
        players=_make_players(4, humans=4),
        target_score=20,
        max_rounds=1,
        seed=702,
    )
    sub = _play_dixit_round_to_voting(tie_game, clue="太明显啦")
    tie_game.apply_action("p2", {"action": "vote_card", "card_id": sub["p1"]})
    tie_game.apply_action("p3", {"action": "vote_card", "card_id": sub["p1"]})
    tie_game.apply_action("p4", {"action": "vote_card", "card_id": sub["p1"]})
    assert tie_game.finished is True
    assert tie_game.winner == "draw"
    assert set(tie_game.winner_ids) == {"p2", "p3", "p4"}


def test_starlight_dixit_full_ai_multi_round_deck_reshuffle_and_takeover() -> None:
    # 1. Full AI simulations across 3, 4, 5, 6 players & all difficulties
    for n_players, diff, seed in ((3, "easy", 11), (4, "normal", 22), (5, "hard", 33), (6, "hard", 44)):
        game = StarlightDixitGame(
            players=_make_players(n_players, humans=0),
            difficulty=diff,
            target_score=20,
            max_rounds=6,
            seed=seed,
        )
        steps = 0
        while not game.finished:
            ev = game.ai_step()
            assert ev is not None and ev["ok"] is True
            steps += 1
            assert steps <= 200, "Dixit AI loop exceeded safety bound"
        assert game.winner is not None
        assert len(game.winner_ids) >= 1
        assert game.ai_step() is None
        summary = game.get_result_summary()
        assert summary["winner"] == game.winner
        json.dumps(game.to_dict("p1"), ensure_ascii=False)
        json.dumps(summary, ensure_ascii=False)

    # 2. 6-player 12-round endurance test -> proves discard reshuffle & 64-card conservation!
    endurance = StarlightDixitGame(
        players=_make_players(6, humans=0),
        target_score=50,
        max_rounds=12,
        seed=888,
    )
    steps = 0
    while not endurance.finished:
        ev = endurance.ai_step()
        assert ev is not None
        steps += 1
        assert steps <= 350
        # Card conservation check at every single step
        all_cards = (
            [cid for p in endurance._players for cid in p.hand]
            + list(endurance._table_card_ids if endurance.phase == "voting" else [])
            + (
                list(endurance._submissions.values())
                if endurance.phase == "decoy_pick"
                else []
            )
            + list(endurance._draw_pile)
            + list(endurance._discard_pile)
        )
        assert len(all_cards) == 64
        assert len(set(all_cards)) == 64
    assert endurance.finished is True

    # 3. Human+AI pauses at round_result so human reads reveal; takeover resumes smoothly!
    mixed = StarlightDixitGame(
        players=_make_players(4, humans=1),
        target_score=20,
        max_rounds=3,
        seed=909,
    )
    # Round 1: p1 (human) is storyteller
    assert mixed.ai_step(ai_id="p1") is None
    st_cid = mixed.to_dict("p1")["my_hand"][0]["id"]
    mixed.apply_action("p1", {"action": "submit_story", "card_id": st_cid, "clue": "星光与海浪"})
    # Targeted ai_step(ai_id="p4") acts specifically for p4 during simultaneous decoy_pick!
    assert "p4" in mixed.pending_ai_ids()
    p4_step = mixed.ai_step(ai_id="p4")
    assert p4_step is not None and p4_step["ok"] is True
    assert "p4" not in mixed.pending_ai_ids()
    # Remaining AI players submit decoys and vote automatically via ai_step
    for _ in range(10):
        if mixed.ai_step() is None:
            break
    assert mixed.phase == "round_result"
    # Paused waiting for human to click next_round!
    assert mixed.pending_ai_ids() == []
    assert mixed.ai_step() is None

    # Human leaves -> AI takeover immediately unblocks round_result and completes match!
    assert mixed.takeover_player_as_ai("p1") is True
    assert mixed.pending_ai_ids() == ["p1"]
    steps = 0
    while not mixed.finished:
        assert mixed.ai_step() is not None
        steps += 1
        assert steps <= 120
    assert mixed.finished is True
