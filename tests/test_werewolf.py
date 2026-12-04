from __future__ import annotations

import asyncio
import json
from collections import Counter
from types import SimpleNamespace

import pytest
from astrbot_plugin_game_companion.party_ai import (
    generate_werewolf_speeches,
    sanitize_werewolf_speech,
)
from astrbot_plugin_game_companion.werewolf import WerewolfGame


def _make_players(count: int, *, human_count: int = 6) -> list[dict[str, object]]:
    players: list[dict[str, object]] = []
    for i in range(1, count + 1):
        is_ai = i > human_count
        players.append(
            {
                "seat_id": f"p{i}" if not is_ai else f"ai_{i}",
                "visitor_number": None if is_ai else i,
                "name": f"玩家{i}" if not is_ai else f"星伴{i}",
                "is_ai": is_ai,
                "persona": "冷静观察" if is_ai else "",
            }
        )
    return players


def _seat_by_role(game: WerewolfGame, role: str):
    return next(s for s in game.seats if s.role == role)


def _seats_by_role(game: WerewolfGame, role: str):
    return [s for s in game.seats if s.role == role]


def test_werewolf_presets_role_counts_and_validation() -> None:
    with pytest.raises(ValueError):
        WerewolfGame(_make_players(5), seed=1)
    with pytest.raises(ValueError):
        WerewolfGame(_make_players(10), seed=1)

    g6 = WerewolfGame(_make_players(6), preset="6p_fast", auto_step_ai=False, seed=42)
    assert g6.preset == "6p_fast"
    assert Counter(s.role for s in g6.seats) == {
        "werewolf": 2,
        "seer": 1,
        "witch": 1,
        "villager": 2,
    }

    g9 = WerewolfGame(_make_players(9), preset="9p_std", auto_step_ai=False, seed=42)
    assert g9.preset == "9p_std"
    assert Counter(s.role for s in g9.seats) == {
        "werewolf": 3,
        "seer": 1,
        "witch": 1,
        "hunter": 1,
        "villager": 3,
    }
    assert g9.phase == "night_act"
    assert g9.round == 1


def test_werewolf_full_lifecycle_night_dawn_speak_vote_hunter_and_finish() -> None:
    # 9p all-human controlled game so we can test every single phase transition explicitly
    g = WerewolfGame(_make_players(9, human_count=9), preset="9p_std", auto_step_ai=False, seed=7)
    wolves = _seats_by_role(g, "werewolf")
    seer = _seat_by_role(g, "seer")
    witch = _seat_by_role(g, "witch")
    hunter = _seat_by_role(g, "hunter")
    villagers = _seats_by_role(g, "villager")

    assert g.phase == "night_act"

    # Wolf chat works during night_act, non-wolves cannot wolf_chat
    chat_msg = g.wolf_chat(wolves[0].seat_id, "今晚集火刀猎人试探")
    assert chat_msg["text"] == "今晚集火刀猎人试探"
    with pytest.raises(ValueError):
        g.wolf_chat(seer.seat_id, "偷听")

    # Wolves cannot target fellow wolf
    with pytest.raises(ValueError):
        g.night_kill(wolves[0].seat_id, wolves[1].seat_id)

    # All 3 wolves target hunter; seer checks wolf[0]
    for w in wolves:
        g.night_kill(w.seat_id, hunter.seat_id)
    assert g.phase == "night_act"  # still waiting on seer

    # Seer cannot check self
    with pytest.raises(ValueError):
        g.seer_check(seer.seat_id, seer.seat_id)
    check_res = g.seer_check(seer.seat_id, wolves[0].seat_id)
    assert check_res["check"]["result"] == "wolves"
    assert g.phase == "night_witch"

    # Witch sees hunter as tonight's victim and chooses to pass
    w_snap = g.snapshot(viewer_number=witch.visitor_number, viewer_is_player=True)
    assert w_snap["my_intel"]["tonight_victim_seat_id"] == hunter.seat_id
    g.witch_action(witch.seat_id, "pass")

    # Hunter was wolf-killed -> MUST enter hunter_shoot phase!
    assert g.phase == "hunter_shoot"
    assert g.snapshot()["pending_hunter_seat_id"] == hunter.seat_id
    assert hunter.alive is False
    assert hunter.death_cause == "wolf"

    # Non-hunter cannot shoot
    with pytest.raises(ValueError):
        g.hunter_shoot(villagers[0].seat_id, wolves[0].seat_id)

    # Hunter shoots wolf[0] -> transitions to day_speak!
    shoot_res = g.hunter_shoot(hunter.seat_id, wolves[0].seat_id)
    assert shoot_res["action"] == "hunter_shoot"
    assert wolves[0].alive is False
    assert wolves[0].death_cause == "hunter"
    assert g.phase == "day_speak"

    # Day speak: living players speak & mark ready_vote -> transitions to day_vote
    g.speak(seer.seat_id, f"我是预言家，昨晚验了{wolves[0].seat_number}号是狼人！")
    living_humans = [s for s in g.seats if s.alive]
    for s in living_humans[:-1]:
        r = g.ready_vote(s.seat_id)
        assert r["transitioned"] is False
    r_last = g.ready_vote(living_humans[-1].seat_id)
    assert r_last["transitioned"] is True
    assert g.phase == "day_vote"

    # Self-vote rejected
    with pytest.raises(ValueError):
        g.vote(seer.seat_id, seer.seat_id)

    # Exile wolf[1] by majority vote
    target_wolf = wolves[1]
    for s in [seat for seat in g.seats if seat.alive]:
        vote_target = villagers[0].seat_id if s.seat_id == target_wolf.seat_id else target_wolf.seat_id
        g.vote(s.seat_id, vote_target)
    assert target_wolf.alive is False
    assert g.phase == "night_act"
    assert g.round == 2

    # Night 2: last wolf kills villager[0], seer checks wolf[2], witch poisons wolf[2] -> Good wins!
    last_wolf = wolves[2]
    g.night_kill(last_wolf.seat_id, villagers[0].seat_id)
    g.seer_check(seer.seat_id, last_wolf.seat_id)
    assert g.phase == "night_witch"
    g.witch_action(witch.seat_id, "poison", target_seat_id=last_wolf.seat_id)

    assert g.finished is True
    assert g.phase == "finished"
    assert g.winner == "good"
    assert g.human_won(seer.visitor_number) is True
    assert g.human_won(last_wolf.visitor_number) is False
    assert seer.visitor_number in g.winning_visitor_numbers()
    assert last_wolf.visitor_number not in g.winning_visitor_numbers()
    # Reveal log only present once finished
    final_snap = g.snapshot()
    assert "reveal_log" in final_snap
    assert all(s["role"] != "hidden" for s in final_snap["seats"])


def test_werewolf_hunter_exile_shoots_and_returns_to_night() -> None:
    g = WerewolfGame(_make_players(9, human_count=9), preset="9p_std", auto_step_ai=False, seed=13)
    wolves = _seats_by_role(g, "werewolf")
    seer = _seat_by_role(g, "seer")
    witch = _seat_by_role(g, "witch")
    hunter = _seat_by_role(g, "hunter")
    villagers = _seats_by_role(g, "villager")

    # Night 1: wolf targets villager[0], witch saves -> peaceful dawn -> day_speak -> day_vote
    for w in wolves:
        g.night_kill(w.seat_id, villagers[0].seat_id)
    g.seer_check(seer.seat_id, wolves[0].seat_id)
    g.witch_action(witch.seat_id, "save")
    assert g.phase == "day_speak"

    # Exile Hunter during Day 1 vote -> enters hunter_shoot!
    g.advance_to_vote(seer.seat_id)
    for s in g.seats:
        target = wolves[0].seat_id if s.seat_id == hunter.seat_id else hunter.seat_id
        g.vote(s.seat_id, target)
    assert g.phase == "hunter_shoot"
    assert hunter.alive is False
    assert hunter.death_cause == "exile"

    # Hunter shoots wolf[0] -> transitions cleanly to Night 2!
    g.hunter_shoot(hunter.seat_id, wolves[0].seat_id)
    assert wolves[0].alive is False
    assert g.phase == "night_act"
    assert g.round == 2


def test_werewolf_hunter_poison_cannot_shoot_and_witch_night2_no_self_save() -> None:
    # Case 1: Hunter poisoned by witch CANNOT trigger hunter_shoot (even if also wolf-killed!)
    g = WerewolfGame(_make_players(9, human_count=9), preset="9p_std", auto_step_ai=False, seed=11)
    wolves = _seats_by_role(g, "werewolf")
    seer = _seat_by_role(g, "seer")
    witch = _seat_by_role(g, "witch")
    hunter = _seat_by_role(g, "hunter")
    villagers = _seats_by_role(g, "villager")

    for w in wolves:
        g.night_kill(w.seat_id, hunter.seat_id)
    g.seer_check(seer.seat_id, villagers[0].seat_id)
    assert g.phase == "night_witch"

    # Witch poisons the hunter -> poison overrides wolf cause, hunter does NOT shoot!
    g.witch_action(witch.seat_id, "poison", target_seat_id=hunter.seat_id)
    assert hunter.alive is False
    assert hunter.death_cause == "poison"
    assert g.phase == "day_speak"  # skipped hunter_shoot!

    # Case 2: Night 1 witch self-save allowed when witch_night1_self_save=True,
    #         Night 2 witch self-save strictly forbidden!
    g2 = WerewolfGame(
        _make_players(6, human_count=6),
        preset="6p_fast",
        witch_night1_self_save=True,
        auto_step_ai=False,
        seed=21,
    )
    w2 = _seats_by_role(g2, "werewolf")
    seer2 = _seat_by_role(g2, "seer")
    witch2 = _seat_by_role(g2, "witch")
    v2 = _seats_by_role(g2, "villager")

    # Night 1: wolves target witch, witch CAN self-save when night1_self_save=True
    for w in w2:
        g2.night_kill(w.seat_id, witch2.seat_id)
    g2.seer_check(seer2.seat_id, v2[0].seat_id)
    assert g2.phase == "night_witch"
    snap_w_n1 = g2.snapshot(viewer_number=witch2.visitor_number, viewer_is_player=True)
    assert snap_w_n1["my_intel"]["can_save"] is True
    # Pass on Night 1 instead? Wait: if witch passes on Night 1 while targeted, witch dies!
    # So test Night 1 self-save on g2 first:
    g2.witch_action(witch2.seat_id, "save")
    assert witch2.alive is True
    assert g2.phase == "day_speak"
    assert g2.snapshot()["dawn_report"]["peaceful"] is True

    # Now test Night 2 no self-save on a fresh game where witch saves her antidote on Night 1
    g3 = WerewolfGame(
        _make_players(6, human_count=6),
        preset="6p_fast",
        witch_night1_self_save=True,
        auto_step_ai=False,
        seed=23,
    )
    w3 = _seats_by_role(g3, "werewolf")
    seer3 = _seat_by_role(g3, "seer")
    witch3 = _seat_by_role(g3, "witch")
    v3 = _seats_by_role(g3, "villager")

    # Night 1: wolves kill villager[0], witch passes (keeps antidote!)
    for w in w3:
        g3.night_kill(w.seat_id, v3[0].seat_id)
    g3.seer_check(seer3.seat_id, v3[1].seat_id)
    g3.witch_action(witch3.seat_id, "pass")
    assert g3.phase == "day_speak"
    # Day 1 tie vote -> Night 2
    g3.advance_to_vote(seer3.seat_id)
    for s in [seat for seat in g3.seats if seat.alive]:
        g3.vote(s.seat_id, "abstain")
    assert g3.phase == "night_act"
    assert g3.round == 2

    # Night 2: wolves target witch -> witch MUST NOT be allowed to self-save!
    for w in w3:
        g3.night_kill(w.seat_id, witch3.seat_id)
    g3.seer_check(seer3.seat_id, w3[0].seat_id)
    assert g3.phase == "night_witch"
    snap_w_n2 = g3.snapshot(viewer_number=witch3.visitor_number, viewer_is_player=True)
    assert snap_w_n2["my_intel"]["can_save"] is False
    assert "witch_save" not in snap_w_n2["my_intel"]["available_actions"]
    with pytest.raises(ValueError, match="第 2 夜起女巫无法使用解药自救"):
        g3.witch_action(witch3.seat_id, "save")


def test_werewolf_strict_per_viewer_and_spectator_zero_leak() -> None:
    g = WerewolfGame(_make_players(9, human_count=9), preset="9p_std", auto_step_ai=False, seed=31)
    wolves = _seats_by_role(g, "werewolf")
    seer = _seat_by_role(g, "seer")
    witch = _seat_by_role(g, "witch")
    villager = _seats_by_role(g, "villager")[0]

    secret_wolf_text = "绝密暗号_月亮弯弯刀5号"
    g.wolf_chat(wolves[0].seat_id, secret_wolf_text)
    for w in wolves:
        g.night_kill(w.seat_id, villager.seat_id)

    # During night_act: wolf sees wolf_chat & wolf teammates, NEVER sees seer/witch roles
    wolf_snap = g.snapshot(viewer_number=wolves[0].visitor_number, viewer_is_player=True)
    assert any(m["text"] == secret_wolf_text for m in wolf_snap["my_intel"]["wolf_chat"])
    for s in wolf_snap["seats"]:
        if s["seat_id"] in {w.seat_id for w in wolves}:
            assert s["role"] == "werewolf"
        else:
            assert s["role"] == "hidden"

    # Seer checks wolf[0] -> transitions to night_witch
    g.seer_check(seer.seat_id, wolves[0].seat_id)
    assert g.phase == "night_witch"

    # Seer sees own check, NEVER sees wolf_chat or witch victim or other roles
    seer_snap = g.snapshot(viewer_number=seer.visitor_number, viewer_is_player=True)
    seer_blob = json.dumps(seer_snap, ensure_ascii=False)
    assert secret_wolf_text not in seer_blob
    assert "tonight_victim_seat_id" not in seer_blob
    assert "reveal_log" not in seer_snap
    assert len(seer_snap["my_intel"]["seer_checks"]) == 1
    assert seer_snap["my_intel"]["seer_checks"][0]["target_seat_id"] == wolves[0].seat_id
    for s in seer_snap["seats"]:
        if s["seat_id"] == seer.seat_id:
            assert s["role"] == "seer"
        else:
            assert s["role"] == "hidden"

    # Witch sees tonight_victim_seat_id, NEVER sees wolf_chat or seer_checks
    witch_snap = g.snapshot(viewer_number=witch.visitor_number, viewer_is_player=True)
    witch_blob = json.dumps(witch_snap, ensure_ascii=False)
    assert secret_wolf_text not in witch_blob
    assert "seer_checks" not in witch_blob
    assert witch_snap["my_intel"]["tonight_victim_seat_id"] == villager.seat_id

    # Villager sees ZERO secret intel
    vil_snap = g.snapshot(viewer_number=villager.visitor_number, viewer_is_player=True)
    vil_blob = json.dumps(vil_snap, ensure_ascii=False)
    assert secret_wolf_text not in vil_blob
    assert "seer_checks" not in vil_blob
    assert "tonight_victim_seat_id" not in vil_blob
    assert "wolf_chat" not in vil_blob

    # Spectator (viewer_number=None) sees ZERO roles and ZERO secret intel!
    spec_snap = g.snapshot(viewer_number=None, viewer_is_player=False)
    spec_blob = json.dumps(spec_snap, ensure_ascii=False)
    assert spec_snap["viewer_seat_id"] is None
    assert spec_snap["my_intel"] == {}
    assert all(s["role"] == "hidden" and s["faction"] == "hidden" for s in spec_snap["seats"])
    assert secret_wolf_text not in spec_blob
    assert "seer_checks" not in spec_blob
    assert "tonight_victim_seat_id" not in spec_blob
    assert "reveal_log" not in spec_snap


@pytest.mark.asyncio
async def test_werewolf_party_ai_batched_llm_timeout_sanitization_and_rule_mode() -> None:
    # 1 human + 5 AI so day_speak has living AI seats waiting to speak
    g = WerewolfGame(_make_players(6, human_count=1), preset="6p_fast", auto_step_ai=True, seed=55)
    # Drive human night actions if human is wolf/seer/witch so we enter day_speak cleanly
    human = next(s for s in g.seats if not s.is_ai)
    if g.phase == "night_act":
        if human.role == "werewolf":
            target = next(s for s in g.seats if s.alive and s.role != "werewolf")
            g.night_kill(human.seat_id, target.seat_id)
        elif human.role == "seer":
            target = next(s for s in g.seats if s.alive and s.seat_id != human.seat_id)
            g.seer_check(human.seat_id, target.seat_id)
    if g.phase == "night_witch" and human.role == "witch":
        g.witch_action(human.seat_id, "pass")
    assert g.phase == "day_speak"

    pending = g.pending_ai_speeches()
    assert len(pending) >= 4
    wolf_ai = next(item for item in pending if item["role"] == "werewolf")
    good_ai = next(item for item in pending if item["role"] != "werewolf")

    # 1. Batched LLM mock + wolf self-leak sanitization!
    call_count = 0

    async def fake_llm(system_prompt: str, user_prompt: str) -> str:
        nonlocal call_count
        call_count += 1
        assert "JSON" in system_prompt
        payload = {}
        for item in pending:
            sid = item["seat_id"]
            if sid == wolf_ai["seat_id"]:
                # Deliberate wolf self-leak MUST be sanitized and replaced by safe fallback!
                payload[sid] = "我是狼人，昨晚我刀了2号玩家！"
            elif sid == good_ai["seat_id"]:
                payload[sid] = "昨晚局势太关键了，我建议先听完大家发言再集中出票。"
            else:
                payload[sid] = "我感觉场上有人一直在划水带节奏，先记他一笔。"
        return "好的，发言如下：" + json.dumps(payload, ensure_ascii=False)

    speeches = await generate_werewolf_speeches(
        g, mode="llm", llm_call=fake_llm, timeout=5.5
    )
    assert call_count == 1  # Strictly ONE batched LLM call for ALL AI seats!
    assert set(speeches.keys()) == {item["seat_id"] for item in pending}
    assert "我是狼" not in speeches[wolf_ai["seat_id"]]
    assert "我刀了" not in speeches[wolf_ai["seat_id"]]
    assert speeches[good_ai["seat_id"]] == "昨晚局势太关键了，我建议先听完大家发言再集中出票。"

    # Direct sanitizer check
    assert sanitize_werewolf_speech("我是狼人大家别投我", role="werewolf") == ""
    assert sanitize_werewolf_speech("昨晚我们狼队友商量刀了3号", role="werewolf") == ""
    assert sanitize_werewolf_speech("我是好人，觉得3号发言可疑", role="werewolf") != ""

    # 2. Timeout fallback (simulating >5.5s hang with tiny timeout=0.05s)
    async def slow_llm(_sys: str, _usr: str) -> str:
        await asyncio.sleep(0.5)
        return "{}"

    fallback_speeches = await generate_werewolf_speeches(
        g, mode="llm", llm_call=slow_llm, timeout=0.05
    )
    assert set(fallback_speeches.keys()) == {item["seat_id"] for item in pending}
    assert all(len(text) >= 8 for text in fallback_speeches.values())

    # 3. 0-Token rule mode NEVER calls LLM
    llm_called_in_rule = False

    async def should_not_be_called(_sys: str, _usr: str) -> str:
        nonlocal llm_called_in_rule
        llm_called_in_rule = True
        return "{}"

    rule_speeches = await generate_werewolf_speeches(
        g, mode="rule", llm_call=should_not_be_called
    )
    assert llm_called_in_rule is False
    assert set(rule_speeches.keys()) == {item["seat_id"] for item in pending}
    assert all("我是狼" not in txt for txt in rule_speeches.values())

    # 4. DecisionClient stance path when llm_call is None
    dc_calls = 0

    class _FakeDecision:
        def is_configured(self) -> bool:
            return True

        async def choose(self, _inst: str, _opts: dict[str, str], *, state=None):
            nonlocal dc_calls
            dc_calls += 1
            return SimpleNamespace(value="cautious")

    dc_speeches = await generate_werewolf_speeches(
        g, mode="llm", decision_client=_FakeDecision(), llm_call=None
    )
    assert dc_calls == 1
    assert set(dc_speeches.keys()) == {item["seat_id"] for item in pending}

    # Applying speeches populates day_speak cleanly
    added = g.apply_ai_speeches(rule_speeches)
    assert len(added) == len(pending)
    assert g.pending_ai_speeches() == []


def test_werewolf_all_ai_simulation_completes_cleanly() -> None:
    for count, preset in ((6, "6p_fast"), (9, "9p_std")):
        g = WerewolfGame(_make_players(count, human_count=0), preset=preset, auto_step_ai=False, seed=100 + count)
        for _ in range(80):
            if g.finished:
                break
            g.step_ai()
        assert g.finished is True
        assert g.winner in {"good", "wolves"}
