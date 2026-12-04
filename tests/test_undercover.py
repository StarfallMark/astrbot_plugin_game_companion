from __future__ import annotations

import asyncio
import json

import pytest
from astrbot_plugin_game_companion.party_ai import (
    generate_undercover_speeches,
    sanitize_undercover_speech,
)
from astrbot_plugin_game_companion.undercover import (
    WORD_BANK,
    UndercoverGame,
    contains_secret_word,
)


def _make_players(count: int, *, human_count: int = 8) -> list[dict[str, object]]:
    players: list[dict[str, object]] = []
    for i in range(1, count + 1):
        is_ai = i > human_count
        players.append(
            {
                "seat_id": f"p{i}" if not is_ai else f"ai_{i}",
                "visitor_number": None if is_ai else i,
                "name": f"玩家{i}" if not is_ai else f"AI{i}",
                "is_ai": is_ai,
                "persona": "机智幽默" if is_ai else "",
            }
        )
    return players


def test_undercover_word_bank_size_uniqueness_and_zero_hint_leaks() -> None:
    assert len(WORD_BANK) >= 128
    seen_pairs: set[frozenset[str]] = set()
    for entry in WORD_BANK:
        assert entry.civilian and entry.undercover
        assert entry.civilian != entry.undercover
        pair_key = frozenset({entry.civilian, entry.undercover})
        assert pair_key not in seen_pairs, f"Duplicate pair: {entry.civilian}/{entry.undercover}"
        seen_pairs.add(pair_key)

        all_hints = entry.shared_hints + entry.civilian_hints + entry.undercover_hints
        assert len(all_hints) >= 6
        for hint in all_hints:
            assert not contains_secret_word(entry.civilian, hint), (
                f"Hint leaks civilian word '{entry.civilian}': {hint}"
            )
            assert not contains_secret_word(entry.undercover, hint), (
                f"Hint leaks undercover word '{entry.undercover}': {hint}"
            )


def test_undercover_player_counts_custom_words_and_secret_word_rejection() -> None:
    with pytest.raises(ValueError):
        UndercoverGame(_make_players(2), seed=1)
    with pytest.raises(ValueError):
        UndercoverGame(_make_players(9), seed=1)

    for count in range(3, 9):
        g = UndercoverGame(_make_players(count, human_count=count), auto_step_ai=False, seed=10 + count)
        expected_uc = 1 if count <= 5 else 2
        assert sum(1 for s in g.seats if s.role == "undercover") == expected_uc
        assert sum(1 for s in g.seats if s.role == "civilian") == count - expected_uc

    # Custom word validation
    with pytest.raises(ValueError):
        UndercoverGame(_make_players(4), custom_civilian_word="火锅", custom_undercover_word="", seed=1)
    with pytest.raises(ValueError):
        UndercoverGame(_make_players(4), custom_civilian_word="星辰", custom_undercover_word="星辰", seed=1)

    gc = UndercoverGame(
        _make_players(4, human_count=4),
        custom_civilian_word="星际战舰",
        custom_undercover_word="太空飞船",
        auto_step_ai=False,
        seed=5,
    )
    assert gc.resolved_category == "custom"
    assert gc.civilian_word == "星际战舰"
    assert gc.undercover_word == "太空飞船"

    civ = next(s for s in gc.seats if s.role == "civilian")
    # Exact secret word (raw and punctuation-obfuscated) MUST be rejected!
    with pytest.raises(ValueError, match="不能直接包含自己的词语"):
        gc.speak(civ.seat_id, "这其实就是一艘星际战舰")
    with pytest.raises(ValueError, match="不能直接包含自己的词语"):
        gc.speak(civ.seat_id, "我觉得是 星·际·战·舰 啦")

    # Safe clue succeeds
    res = gc.speak(civ.seat_id, "它能在浩瀚宇宙中航行并配备重火力")
    assert res["ok"] is True


def test_undercover_blank_role_win_condition_and_vote_tie_handling() -> None:
    g = UndercoverGame(
        _make_players(4, human_count=4),
        category="food",
        include_blank=True,
        auto_step_ai=False,
        seed=19,
    )
    blank = next(s for s in g.seats if s.role == "blank")
    uc = next(s for s in g.seats if s.role == "undercover")
    civs = [s for s in g.seats if s.role == "civilian"]
    assert len(civs) == 2

    # Blank sees empty word & is_blank=True
    b_snap = g.snapshot(viewer_number=blank.visitor_number, viewer_is_player=True)
    assert b_snap["my_intel"]["is_blank"] is True
    assert b_snap["my_intel"]["my_word"] == ""
    assert b_snap["my_intel"]["my_role"] == "blank"

    # Round 1: all speak -> vote -> engineered 2-2 TIE!
    for idx, seat in enumerate(g.seats):
        g.speak(seat.seat_id, f"第1轮线索描述编号{idx}")
    assert g.phase == "vote"

    g.vote(civs[0].seat_id, uc.seat_id)
    g.vote(civs[1].seat_id, uc.seat_id)
    g.vote(uc.seat_id, civs[0].seat_id)
    g.vote(blank.seat_id, civs[0].seat_id)

    # Tie: nobody eliminated, advances to Round 2 speak!
    assert all(s.alive for s in g.seats)
    assert g.round == 2
    assert g.phase == "speak"
    assert g.last_fx is not None and g.last_fx["kind"] == "vote_tie"

    # Round 2: eliminate the undercover first!
    for idx, seat in enumerate(g.seats):
        g.speak(seat.seat_id, f"第2轮线索描述编号{idx}")
    assert g.phase == "vote"
    g.vote(civs[0].seat_id, uc.seat_id)
    g.vote(civs[1].seat_id, uc.seat_id)
    g.vote(blank.seat_id, uc.seat_id)
    g.vote(uc.seat_id, civs[0].seat_id)

    assert uc.alive is False
    assert g.finished is False  # Blank is still alive among 3 players!
    assert g.round == 3

    # Round 3: eliminate one civilian -> final 2 (1 civilian + 1 blank, 0 undercover) -> BLANK WINS!
    for idx, seat in enumerate([s for s in g.seats if s.alive]):
        g.speak(seat.seat_id, f"第3轮线索描述编号{idx}")
    g.vote(civs[1].seat_id, civs[0].seat_id)
    g.vote(blank.seat_id, civs[0].seat_id)
    g.vote(civs[0].seat_id, blank.seat_id)

    assert g.finished is True
    assert g.winner == "blank"
    assert g.human_won(blank.visitor_number) is True
    assert g.human_won(civs[1].visitor_number) is False
    assert g.winning_visitor_numbers() == [blank.visitor_number]
    # Words revealed once finished
    done_snap = g.snapshot()
    assert done_snap["civilian_word"] == g.civilian_word
    assert done_snap["undercover_word"] == g.undercover_word


def test_undercover_per_viewer_and_spectator_word_isolation() -> None:
    g = UndercoverGame(
        _make_players(4, human_count=4),
        custom_civilian_word="秘境凤凰",
        custom_undercover_word="火焰孔雀",
        auto_step_ai=False,
        seed=27,
    )
    civ = next(s for s in g.seats if s.role == "civilian")
    uc = next(s for s in g.seats if s.role == "undercover")

    civ_snap = g.snapshot(viewer_number=civ.visitor_number, viewer_is_player=True)
    assert civ_snap["my_intel"]["my_word"] == "秘境凤凰"
    assert civ_snap["my_intel"]["my_role"] == "hidden"
    assert "火焰孔雀" not in json.dumps(civ_snap, ensure_ascii=False)
    assert civ_snap["civilian_word"] is None
    assert civ_snap["undercover_word"] is None

    uc_snap = g.snapshot(viewer_number=uc.visitor_number, viewer_is_player=True)
    assert uc_snap["my_intel"]["my_word"] == "火焰孔雀"
    assert uc_snap["my_intel"]["my_role"] == "hidden"
    assert "秘境凤凰" not in json.dumps(uc_snap, ensure_ascii=False)

    spec_snap = g.snapshot(viewer_number=None, viewer_is_player=False)
    spec_blob = json.dumps(spec_snap, ensure_ascii=False)
    assert spec_snap["my_intel"] == {}
    assert "秘境凤凰" not in spec_blob
    assert "火焰孔雀" not in spec_blob
    assert all(s["role"] == "hidden" and s["word"] is None for s in spec_snap["seats"])


@pytest.mark.asyncio
async def test_undercover_party_ai_batched_llm_no_word_leak_and_rule_fallback() -> None:
    g = UndercoverGame(
        _make_players(5, human_count=1),
        category="food",
        include_blank=True,
        auto_step_ai=True,
        seed=44,
    )
    pending = g.pending_ai_speeches()
    assert len(pending) == 4
    worded_ai = next(item for item in pending if not item["is_blank"])
    other_ai = next(item for item in pending if item["seat_id"] != worded_ai["seat_id"])

    # 1. Batched LLM mock with deliberate word leak + role leak -> sanitizer replaces with safe fallback!
    calls = 0

    async def fake_llm(system_prompt: str, user_prompt: str) -> str:
        nonlocal calls
        calls += 1
        assert "JSON" in system_prompt
        out = {}
        for item in pending:
            sid = item["seat_id"]
            if sid == worded_ai["seat_id"]:
                out[sid] = f"这其实就是一杯好喝的{item['my_word']}啊"  # deliberate secret leak!
            elif sid == other_ai["seat_id"]:
                out[sid] = "我是白板，我其实没有拿到词语"  # deliberate meta leak!
            else:
                out[sid] = "平时出门逛街经常能在街边看到这个东西。"
        return json.dumps(out, ensure_ascii=False)

    speeches = await generate_undercover_speeches(g, mode="llm", llm_call=fake_llm, timeout=5.5)
    assert calls == 1
    assert set(speeches.keys()) == {item["seat_id"] for item in pending}
    assert not contains_secret_word(worded_ai["my_word"], speeches[worded_ai["seat_id"]])
    assert "我是白板" not in speeches[other_ai["seat_id"]]

    # Direct sanitizer checks
    assert sanitize_undercover_speech("我觉得是奶茶没错", own_word="奶茶") == ""
    assert sanitize_undercover_speech("我是卧底别投我", own_word="咖啡") == ""
    assert sanitize_undercover_speech("冷热都能点，下午犯困很爱喝", own_word="咖啡") != ""

    # 2. Timeout fallback
    async def slow_llm(_s: str, _u: str) -> str:
        await asyncio.sleep(0.5)
        return "{}"

    fb = await generate_undercover_speeches(g, mode="llm", llm_call=slow_llm, timeout=0.05)
    assert set(fb.keys()) == {item["seat_id"] for item in pending}
    for item in pending:
        if item["my_word"]:
            assert not contains_secret_word(item["my_word"], fb[item["seat_id"]])

    # 3. 0-Token rule mode never invokes LLM
    called = False

    async def should_not_call(_s: str, _u: str) -> str:
        nonlocal called
        called = True
        return "{}"

    rule_out = await generate_undercover_speeches(g, mode="rule", llm_call=should_not_call)
    assert called is False
    for item in pending:
        txt = rule_out[item["seat_id"]]
        assert len(txt) >= 6
        if item["my_word"]:
            assert not contains_secret_word(item["my_word"], txt)

    # Even if a leaked string is directly passed to engine.apply_ai_speeches, engine guards it too!
    forced_leak = {worded_ai["seat_id"]: f"直接说出{worded_ai['my_word']}"}
    applied = g.apply_ai_speeches(forced_leak)
    assert len(applied) == 1
    assert not contains_secret_word(worded_ai["my_word"], applied[0]["text"])


def test_undercover_all_ai_auto_play_completes() -> None:
    for count in (3, 5, 8):
        g = UndercoverGame(
            _make_players(count, human_count=0),
            include_blank=(count >= 5),
            auto_step_ai=True,
            seed=300 + count,
        )
        for _ in range(40):
            if g.finished:
                break
            g.step_ai()
        assert g.finished is True
        assert g.winner in {"civilians", "undercover", "blank"}
