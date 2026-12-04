from __future__ import annotations

import json
from collections import Counter

import pytest
from astrbot_plugin_game_companion.avalon import AVALON_CONFIGS, AvalonGame


def _make_players(count: int, *, human_count: int = 8) -> list[dict[str, object]]:
    players: list[dict[str, object]] = []
    for i in range(1, count + 1):
        is_ai = i > human_count
        players.append(
            {
                "seat_id": f"p{i}" if not is_ai else f"ai_{i}",
                "visitor_number": None if is_ai else i,
                "name": f"骑士{i}" if not is_ai else f"AI骑士{i}",
                "is_ai": is_ai,
                "persona": "沉稳推理" if is_ai else "",
            }
        )
    return players


def _seat_by_role(game: AvalonGame, role: str):
    return next(s for s in game.seats if s.role == role)


def test_avalon_5p_to_8p_scaling_and_validation() -> None:
    with pytest.raises(ValueError):
        AvalonGame(_make_players(4), seed=1)
    with pytest.raises(ValueError):
        AvalonGame(_make_players(9), seed=1)

    for count, cfg in AVALON_CONFIGS.items():
        g = AvalonGame(_make_players(count, human_count=count), auto_step_ai=False, seed=10 + count)
        assert Counter(s.role for s in g.seats) == Counter(cfg["roles"])
        assert g.quest_sizes == cfg["quest_sizes"]
        assert g.fails_required == cfg["fails_required"]
        if count in {7, 8}:
            assert g.fails_required[3] == 2  # Quest 4 requires 2 fails!
        else:
            assert g.fails_required[3] == 1


def test_avalon_authentic_vision_and_spectator_zero_leak() -> None:
    g = AvalonGame(_make_players(7, human_count=7), auto_step_ai=False, seed=42)
    merlin = _seat_by_role(g, "merlin")
    percival = _seat_by_role(g, "percival")
    morgana = _seat_by_role(g, "morgana")
    assassin = _seat_by_role(g, "assassin")
    minion = _seat_by_role(g, "minion")
    loyal = _seat_by_role(g, "loyal")

    evil_ids = {morgana.seat_id, assassin.seat_id, minion.seat_id}

    # Merlin sees ALL Evil tagged "evil"
    m_snap = g.snapshot(viewer_number=merlin.visitor_number, viewer_is_player=True)
    m_vision = m_snap["my_intel"]["vision"]
    assert {v["seat_id"] for v in m_vision} == evil_ids
    assert all(v["tag"] == "evil" for v in m_vision)
    # Other seats still hidden in seats[]
    for s in m_snap["seats"]:
        assert s["role"] == ("merlin" if s["seat_id"] == merlin.seat_id else "hidden")

    # Percival sees ONLY Merlin & Morgana tagged "mystic", sorted strictly by seat_number
    p_snap = g.snapshot(viewer_number=percival.visitor_number, viewer_is_player=True)
    p_vision = p_snap["my_intel"]["vision"]
    assert {v["seat_id"] for v in p_vision} == {merlin.seat_id, morgana.seat_id}
    assert all(v["tag"] == "mystic" for v in p_vision)
    assert [v["seat_number"] for v in p_vision] == sorted(v["seat_number"] for v in p_vision)

    # Evil sees ONLY other Evil allies (not self, not Good)
    a_snap = g.snapshot(viewer_number=assassin.visitor_number, viewer_is_player=True)
    a_vision = a_snap["my_intel"]["vision"]
    assert {v["seat_id"] for v in a_vision} == {morgana.seat_id, minion.seat_id}
    assert all(v["tag"] == "evil_ally" for v in a_vision)

    # Loyal sees empty vision
    l_snap = g.snapshot(viewer_number=loyal.visitor_number, viewer_is_player=True)
    assert l_snap["my_intel"]["vision"] == []

    # Spectator sees ZERO roles, empty my_intel, no assassin_seat_id before assassinate
    spec_snap = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert spec_snap["viewer_seat_id"] is None
    assert spec_snap["my_intel"] == {}
    assert spec_snap["assassin_seat_id"] is None
    assert all(s["role"] == "hidden" and s["faction"] == "hidden" for s in spec_snap["seats"])


def test_avalon_quest4_two_fail_rule_shuffled_ballots_and_good_forced_success() -> None:
    g = AvalonGame(_make_players(7, human_count=7), auto_step_ai=False, seed=99)
    good_seats = [s for s in g.seats if s.faction == "good"]
    evil_seats = [s for s in g.seats if s.faction == "evil"]

    def run_quest(team_ids: list[str], fail_seat_ids: set[str]) -> dict[str, object]:
        leader = g.leader_seat
        g.propose_team(leader.seat_id, team_ids)
        assert g.phase == "team_vote"
        for s in g.seats:
            g.vote_team(s.seat_id, True)
        assert g.phase == "quest"
        for sid in team_ids:
            g.quest_vote(sid, success=(sid not in fail_seat_ids))
        return g.quest_history[-1]

    # Quest 1 (size 2, req 1): Good tries to fail -> MUST raise ValueError!
    leader = g.leader_seat
    q1_team = [good_seats[0].seat_id, evil_seats[0].seat_id]
    g.propose_team(leader.seat_id, q1_team)
    for s in g.seats:
        g.vote_team(s.seat_id, True)
    with pytest.raises(ValueError, match="只能投成功票"):
        g.quest_vote(good_seats[0].seat_id, False)

    # Complete Quest 1 with 1 fail -> Evil wins Q1
    g.quest_vote(good_seats[0].seat_id, True)
    g.quest_vote(evil_seats[0].seat_id, False)
    assert g.quest_history[-1]["outcome"] == "evil"
    assert g.evil_wins == 1

    # Quest 2 (size 3): 0 fails -> Good wins Q2
    run_quest([good_seats[0].seat_id, good_seats[1].seat_id, good_seats[2].seat_id], set())
    assert g.good_wins == 1

    # Quest 3 (size 3): 1 fail -> Evil wins Q3 (now 1-2)
    run_quest([good_seats[0].seat_id, good_seats[1].seat_id, evil_seats[0].seat_id], {evil_seats[0].seat_id})
    assert g.evil_wins == 2
    assert g.round == 4
    assert g.current_quest_size == 4
    assert g.current_required_fails == 2

    # Quest 4 (7p: size 4, req 2 fails!): ONLY 1 fail -> Quest 4 MUST PASS for Good!
    q4 = run_quest(
        [good_seats[0].seat_id, good_seats[1].seat_id, evil_seats[0].seat_id, evil_seats[1].seat_id],
        {evil_seats[0].seat_id},
    )
    assert q4["fail_count"] == 1
    assert q4["success_count"] == 3
    assert q4["outcome"] == "good"
    assert g.good_wins == 2
    assert g.finished is False
    # Ballots list is anonymous (only booleans, never seat_ids)
    assert sorted(q4["ballots"]) == [False, True, True, True]
    assert "seat_id" not in json.dumps(q4["ballots"])

    # Verify on an 8p game that 2 fails on Quest 4 DOES fail!
    g8b = AvalonGame(_make_players(8, human_count=8), auto_step_ai=False, seed=89)
    g8b_good = [s for s in g8b.seats if s.faction == "good"]
    g8b_evil = [s for s in g8b.seats if s.faction == "evil"]
    for rnd, fail_cnt in ((1, 0), (2, 1), (3, 0)):
        sz = g8b.current_quest_size
        team = [s.seat_id for s in g8b_evil[:fail_cnt]] + [s.seat_id for s in g8b_good[: sz - fail_cnt]]
        g8b.propose_team(g8b.leader_seat_id, team)
        for s in g8b.seats:
            g8b.vote_team(s.seat_id, True)
        for idx, sid in enumerate(team):
            g8b.quest_vote(sid, success=(idx >= fail_cnt))
    assert g8b.round == 4
    assert g8b.current_required_fails == 2
    q4_team = [g8b_evil[0].seat_id, g8b_evil[1].seat_id, g8b_good[0].seat_id, g8b_good[1].seat_id, g8b_good[2].seat_id]
    g8b.propose_team(g8b.leader_seat_id, q4_team)
    for s in g8b.seats:
        g8b.vote_team(s.seat_id, True)
    for idx, sid in enumerate(q4_team):
        g8b.quest_vote(sid, success=(idx >= 2))
    assert g8b.quest_history[-1]["fail_count"] == 2
    assert g8b.quest_history[-1]["outcome"] == "evil"

    # Verify ballot shuffling across multiple seeds (False is not stuck at index 0)
    false_positions: set[int] = set()
    for seed in range(1, 20):
        gs = AvalonGame(_make_players(5, human_count=5), auto_step_ai=False, seed=seed)
        ev = next(s for s in gs.seats if s.faction == "evil")
        gd = next(s for s in gs.seats if s.faction == "good")
        gs.propose_team(gs.leader_seat_id, [ev.seat_id, gd.seat_id])
        for s in gs.seats:
            gs.vote_team(s.seat_id, True)
        gs.quest_vote(ev.seat_id, False)
        gs.quest_vote(gd.seat_id, True)
        false_positions.add(gs.quest_history[0]["ballots"].index(False))
    assert false_positions == {0, 1}


def test_avalon_five_rejects_instant_evil_win() -> None:
    g = AvalonGame(_make_players(5, human_count=5), auto_step_ai=False, seed=17)
    for attempt in range(1, 6):
        leader = g.leader_seat
        team = [s.seat_id for s in g.seats[: g.current_quest_size]]
        g.propose_team(leader.seat_id, team)
        for s in g.seats:
            g.vote_team(s.seat_id, False)
        assert g.reject_track == attempt
        if attempt < 5:
            assert g.finished is False
            assert g.phase == "propose"
    assert g.finished is True
    assert g.winner == "evil"
    assert g.last_fx is not None and g.last_fx["kind"] == "evil_reject_win"


@pytest.mark.parametrize("hit_merlin", [True, False])
def test_avalon_three_good_quests_triggers_assassination_hit_vs_miss(hit_merlin: bool) -> None:
    g = AvalonGame(_make_players(5, human_count=5), auto_step_ai=False, seed=33)
    merlin = _seat_by_role(g, "merlin")
    loyal = _seat_by_role(g, "loyal")
    assassin = _seat_by_role(g, "assassin")
    morgana = _seat_by_role(g, "morgana")
    good_seats = [s for s in g.seats if s.faction == "good"]

    for _ in range(3):
        team = [s.seat_id for s in good_seats[: g.current_quest_size]]
        g.propose_team(g.leader_seat_id, team)
        for s in g.seats:
            g.vote_team(s.seat_id, True)
        for sid in team:
            g.quest_vote(sid, True)

    assert g.good_wins == 3
    assert g.phase == "assassinate"
    assert g.finished is False
    assert g.snapshot()["assassin_seat_id"] == assassin.seat_id

    # Non-assassin cannot assassinate; assassin cannot target Evil
    with pytest.raises(ValueError, match="只有刺客"):
        g.assassinate(morgana.seat_id, merlin.seat_id)
    with pytest.raises(ValueError, match="正义阵营"):
        g.assassinate(assassin.seat_id, morgana.seat_id)

    target = merlin if hit_merlin else loyal
    res = g.assassinate(assassin.seat_id, target.seat_id)
    assert g.finished is True
    assert res["hit_merlin"] is hit_merlin
    if hit_merlin:
        assert g.winner == "evil"
        assert g.human_won(assassin.visitor_number) is True
        assert g.human_won(merlin.visitor_number) is False
        assert g.last_fx is not None and g.last_fx["kind"] == "assassinate_hit"
    else:
        assert g.winner == "good"
        assert g.human_won(merlin.visitor_number) is True
        assert g.human_won(assassin.visitor_number) is False
        assert g.last_fx is not None and g.last_fx["kind"] == "assassinate_miss"


def test_avalon_ai_full_auto_play_all_player_counts() -> None:
    for count in (5, 6, 7, 8):
        g = AvalonGame(_make_players(count, human_count=0), auto_step_ai=False, seed=200 + count)
        for _ in range(120):
            if g.finished:
                break
            g.step_ai()
        assert g.finished is True
        assert g.winner in {"good", "evil"}
