from __future__ import annotations

import json
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20_SPECS_BY_TYPE,
    V20DuelProtocol,
    V20MultiProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.handle_idiom import (
    CHAR_PINYIN_TABLE,
    IDIOM_BANK,
    IDIOM_MAP,
    VALID_FINALS,
    VALID_INITIALS,
    HandleIdiomGame,
    evaluate_handle_guess,
    parse_pinyin_syllable,
    resolve_guess_phonetics,
)
from astrbot_plugin_game_companion.games_v20.mirror_escape import (
    CRYSTAL_WATTAGE_MAP,
    MAX_MISTAKES,
    MirrorEscapeGame,
)
from astrbot_plugin_game_companion.games_v20.nonogram import (
    NONOGRAM_PUZZLES,
    PUZZLES_BY_DIFFICULTY,
    NonogramGame,
    compute_grid_clues,
    deduce_line_forced_cells,
)


def _dump_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)


# ======================================================================
# 0. V20 Protocol & Registry Contracts
# ======================================================================


def test_v20_puzzle_engines_protocol_and_registry_compliance() -> None:
    cls_handle = load_v20_game_class("handle_idiom")
    cls_nono = load_v20_game_class("nonogram")
    cls_mirror = load_v20_game_class("mirror_escape")

    assert cls_handle is HandleIdiomGame
    assert cls_nono is NonogramGame
    assert cls_mirror is MirrorEscapeGame

    h = HandleIdiomGame(difficulty="normal", mode="duel", seed=11)
    n = NonogramGame(difficulty="normal", mode="duel", seed=22)
    m = MirrorEscapeGame(
        players=[
            {"id": "nav", "name": "领航员小星", "is_ai": False},
            {"id": "op", "name": "操作员星灵", "is_ai": True},
        ],
        difficulty="normal",
        seed=33,
    )

    assert isinstance(h, V20DuelProtocol)
    assert isinstance(n, V20DuelProtocol)
    assert isinstance(m, V20MultiProtocol)

    for gtype, cls in (
        ("handle_idiom", HandleIdiomGame),
        ("nonogram", NonogramGame),
        ("mirror_escape", MirrorEscapeGame),
    ):
        spec = V20_SPECS_BY_TYPE[gtype]
        assert cls.GAME_TYPE == spec.game_type
        assert cls.GAME_KIND == spec.kind
        assert cls.TITLE_ZH == spec.title_zh
        assert cls.MIN_PLAYERS == spec.min_players
        assert cls.MAX_PLAYERS == spec.max_players
        assert cls.DEFAULT_PLAYERS == spec.default_players
        assert cls.SUPPORTS_SOLO == spec.supports_solo
        assert cls.SUPPORTS_COOP == spec.supports_coop

    # All snapshots and summaries must be JSON serializable
    for obj in (
        h.to_dict("human"),
        h.get_result_summary(),
        n.to_dict("human"),
        n.get_result_summary(),
        m.to_dict("nav"),
        m.to_dict("op"),
        m.to_dict(""),
        m.get_result_summary(),
    ):
        _dump_json(obj)


# ======================================================================
# 1. HandleIdiomGame (汉字 Wordle / 汉兜)
# ======================================================================


def test_handle_idiom_dictionary_integrity_and_pinyin_accuracy() -> None:
    assert len(IDIOM_BANK) >= 220
    assert len(IDIOM_MAP) == len(IDIOM_BANK)
    assert len(CHAR_PINYIN_TABLE) >= 800

    for entry in IDIOM_BANK:
        assert len(entry.idiom) == 4
        assert len(entry.chars) == 4
        assert entry.meaning
        for cp in entry.chars:
            assert cp.initial in VALID_INITIALS
            assert cp.final in VALID_FINALS
            assert cp.tone in (1, 2, 3, 4)
            assert cp.pinyin

    # Spot-check 20+ tricky & polyphonic Chinese idioms for exact Mandarin phonology
    expected_samples: dict[str, list[tuple[str, str, str, int]]] = {
        "一帆风顺": [("一", "", "i", 1), ("帆", "f", "an", 1), ("风", "f", "eng", 1), ("顺", "sh", "un", 4)],
        "绿水青山": [("绿", "l", "ü", 4), ("水", "sh", "ui", 3), ("青", "q", "ing", 1), ("山", "sh", "an", 1)],
        "硕果累累": [("硕", "sh", "uo", 4), ("果", "g", "uo", 3), ("累", "l", "ei", 2), ("累", "l", "ei", 2)],
        "刚正不阿": [("刚", "g", "ang", 1), ("正", "zh", "eng", 4), ("不", "b", "u", 4), ("阿", "", "e", 1)],
        "审时度势": [("审", "sh", "en", 3), ("时", "sh", "i", 2), ("度", "d", "uo", 2), ("势", "sh", "i", 4)],
        "塞翁失马": [("塞", "s", "ai", 4), ("翁", "", "ueng", 1), ("失", "sh", "i", 1), ("马", "m", "a", 3)],
        "茅塞顿开": [("茅", "m", "ao", 2), ("塞", "s", "e", 4), ("顿", "d", "un", 4), ("开", "k", "ai", 1)],
        "卷土重来": [("卷", "j", "üan", 3), ("土", "t", "u", 3), ("重", "ch", "ong", 2), ("来", "l", "ai", 2)],
        "德高望重": [("德", "d", "e", 2), ("高", "g", "ao", 1), ("望", "", "uang", 4), ("重", "zh", "ong", 4)],
        "百发百中": [("百", "b", "ai", 3), ("发", "f", "a", 1), ("百", "b", "ai", 3), ("中", "zh", "ong", 4)],
        "雪中送炭": [("雪", "x", "üe", 3), ("中", "zh", "ong", 1), ("送", "s", "ong", 4), ("炭", "t", "an", 4)],
        "舍己为人": [("舍", "sh", "e", 3), ("己", "j", "i", 3), ("为", "", "ui", 4), ("人", "r", "en", 2)],
        "指鹿为马": [("指", "zh", "i", 3), ("鹿", "l", "u", 4), ("为", "", "ui", 2), ("马", "m", "a", 3)],
        "千载难逢": [("千", "q", "ian", 1), ("载", "z", "ai", 3), ("难", "n", "an", 2), ("逢", "f", "eng", 2)],
        "载歌载舞": [("载", "z", "ai", 4), ("歌", "g", "e", 1), ("载", "z", "ai", 4), ("舞", "", "u", 3)],
        "拔苗助长": [("拔", "b", "a", 2), ("苗", "m", "iao", 2), ("助", "zh", "u", 4), ("长", "zh", "ang", 3)],
        "长风破浪": [("长", "ch", "ang", 2), ("风", "f", "eng", 1), ("破", "p", "o", 4), ("浪", "l", "ang", 4)],
        "惟妙惟肖": [("惟", "", "ui", 2), ("妙", "m", "iao", 4), ("惟", "", "ui", 2), ("肖", "x", "iao", 4)],
        "未雨绸缪": [("未", "", "ui", 4), ("雨", "", "ü", 3), ("绸", "ch", "ou", 2), ("缪", "m", "ou", 2)],
        "锲而不舍": [("锲", "q", "ie", 4), ("而", "", "er", 2), ("不", "b", "u", 4), ("舍", "sh", "e", 3)],
        "数一数二": [("数", "sh", "u", 3), ("一", "", "i", 1), ("数", "sh", "u", 3), ("二", "", "er", 4)],
        "滥竽充数": [("滥", "l", "an", 4), ("竽", "", "ü", 2), ("充", "ch", "ong", 1), ("数", "sh", "u", 4)],
    }
    for idiom, expected in expected_samples.items():
        actual = [c.as_tuple() for c in IDIOM_MAP[idiom].chars]
        assert actual == expected, f"Mismatch for {idiom}: {actual} != {expected}"

    # Verify display tone marks
    assert parse_pinyin_syllable("shui3")[3] == "shuǐ"
    assert parse_pinyin_syllable("liu2")[3] == "liú"
    assert parse_pinyin_syllable("lv4")[3] == "lǜ"
    assert parse_pinyin_syllable("yi1")[3] == "yī"


def test_handle_idiom_4d_multiset_feedback_and_custom_cjk_guess() -> None:
    target = IDIOM_MAP["一帆风顺"].chars  # ("",i,1), (f,an,1), (f,eng,1), (sh,un,4)

    # 1. Exact match -> all 4 dimensions exact on all 4 slots
    exact_fb = evaluate_handle_guess(target, target)
    for slot in exact_fb:
        assert slot["char_state"] == "exact"
        assert slot["initial_state"] == "exact"
        assert slot["final_state"] == "exact"
        assert slot["tone_state"] == "exact"

    # 2. Duplicate multiset capping: 一心一意 ("",i,1), (x,in,1), ("",i,1), ("",i,4)
    # Target has ONLY ONE '一', ONE '', ONE 'i'; tones [1,1,1,4] match all 4!
    dup_guess = IDIOM_MAP["一心一意"].chars
    fb_dup = evaluate_handle_guess(dup_guess, target)
    assert [s["char_state"] for s in fb_dup] == ["exact", "absent", "absent", "absent"]
    assert [s["initial_state"] for s in fb_dup] == ["exact", "absent", "absent", "absent"]
    assert [s["final_state"] for s in fb_dup] == ["exact", "absent", "absent", "absent"]
    assert [s["tone_state"] for s in fb_dup] == ["exact", "exact", "exact", "exact"]

    # 3. Cross-position present vs multiset cap on tone & initial:
    # 顺风顺水: (sh,un,4), (f,eng,1), (sh,un,4), (sh,ui,3) vs 一帆风顺 ("",i,1), (f,an,1), (f,eng,1), (sh,un,4)
    # Using custom non-dictionary 4-CJK guess via CHAR_PINYIN_TABLE!
    custom_chars, in_dict = resolve_guess_phonetics("顺风顺水")
    assert in_dict is False
    fb_custom = evaluate_handle_guess(custom_chars, target)
    # Chars: target has 顺 at pos3, 风 at pos2. Guess has 顺(0), 风(1), 顺(2), 水(3).
    # None exact; remaining target={一:1,帆:1,风:1,顺:1}.
    # Pos 0 顺 -> present (rem 顺=0); Pos 1 风 -> present; Pos 2 顺 -> absent (capped!); Pos 3 水 -> absent!
    assert [s["char_state"] for s in fb_custom] == ["present", "present", "absent", "absent"]
    # Initials: target=["",f,f,sh], guess=[sh,f,sh,sh].
    # Pass 1 exacts: pos 1 f==f AND pos 3 sh==sh! Remaining target initials={"":1, f:1} (0 sh left!).
    # Pass 2: pos 0 sh -> absent (exact at pos 3 consumed the only sh!), pos 2 sh -> absent!
    assert [s["initial_state"] for s in fb_custom] == ["absent", "exact", "absent", "exact"]
    # Finals: target=[i,an,eng,un], guess=[un,eng,un,ui].
    # None exact; rem={i:1,an:1,eng:1,un:1}.
    # Pos 0 un -> present (rem un=0); Pos 1 eng -> present; Pos 2 un -> absent; Pos 3 ui -> absent!
    assert [s["final_state"] for s in fb_custom] == ["present", "present", "absent", "absent"]
    # Tones: target=[1,1,1,4], guess=[4,1,4,3].
    # Pos 1 1==1 exact; rem={1:2, 4:1}.
    # Pos 0 4 -> present (rem 4=0); Pos 2 4 -> absent; Pos 3 3 -> absent!
    assert [s["tone_state"] for s in fb_custom] == ["present", "exact", "absent", "absent"]

    # 4. Cross-position present + multiset cap on initial_state specifically:
    # 顺风顺耳: initials=[sh, f, sh, ""] vs target=["", f, f, sh]
    # Pos 1 f==f exact; rem={"":1, f:1, sh:1} -> pos 0 sh=present, pos 2 sh=absent, pos 3 ""=present!
    custom2, in_dict2 = resolve_guess_phonetics("顺风顺耳")
    assert in_dict2 is False
    fb_custom2 = evaluate_handle_guess(custom2, target)
    assert [s["initial_state"] for s in fb_custom2] == ["present", "exact", "absent", "present"]


def test_handle_idiom_solo_hints_zero_leak_and_validation() -> None:
    with pytest.raises(ValueError):
        HandleIdiomGame(difficulty="insane")
    with pytest.raises(ValueError):
        HandleIdiomGame(mode="coop")

    game = HandleIdiomGame(mode="solo", difficulty="normal", target_idiom="画龙点睛", seed=7)
    assert game.is_bot_turn() is False
    assert game.bot_step() is None

    # STRICT ZERO-LEAK before finished
    snap0 = game.to_dict("human")
    assert snap0["target"] is None
    assert "画龙点睛" not in _dump_json(snap0)
    assert "画龙点睛" not in _dump_json(game.get_result_summary())

    # Invalid inputs rejected cleanly
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "guess", "idiom": "只有三"})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "guess", "idiom": "ABCD"})

    # Guess wrong idiom + duplicate rejection
    r1 = game.apply_action("human", {"action": "guess", "idiom": "春暖花开"})
    assert r1["ok"] is True and r1["solved"] is False
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "guess", "idiom": "春暖花开"})

    # 2 smart hints (Hint 1 = pinyin only, Hint 2 = char + pinyin), 3rd rejected
    h1 = game.apply_action("human", {"action": "use_hint"})
    assert h1["hint"]["kind"] == "pinyin"
    assert "char" not in h1["hint"]
    assert game.hints_left == 1

    h2 = game.apply_action("human", {"action": "use_hint"})
    assert h2["hint"]["kind"] == "char"
    assert game.hints_left == 0
    assert "画龙点睛" not in _dump_json(game.to_dict("human"))

    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "use_hint"})

    # Solve!
    win = game.apply_action("human", {"action": "guess", "idiom": "画龙点睛"})
    assert win["solved"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.winner_ids == ["human"]
    snap_end = game.to_dict("human")
    assert snap_end["target"]["idiom"] == "画龙点睛"
    assert game.get_result_summary()["target_idiom"] == "画龙点睛"


def test_handle_idiom_duel_bot_constraint_solver_and_zero_leak() -> None:
    # Test Bot constraint solver across all 3 difficulties: never loops, never leaks!
    wrong_guesses = [
        "春暖花开", "山清水秀", "风和日丽", "鸟语花香", "晴空万里",
        "冰天雪地", "秋高气爽", "百花齐放", "柳暗花明", "云淡风轻",
    ]
    for diff in ("easy", "normal", "hard"):
        game = HandleIdiomGame(mode="duel", difficulty=diff, target_idiom="鹏程万里", seed=101)
        idx = 0
        steps = 0
        while not game.finished and steps < 25:
            steps += 1
            if game.is_bot_turn():
                b_res = game.bot_step()
                assert b_res is not None and b_res["ok"] is True
                if not game.finished:
                    # STRICT ZERO-LEAK: Bot's actual idiom chars & target must stay hidden!
                    snap = game.to_dict("human")
                    assert snap["target"] is None
                    assert "鹏程万里" not in _dump_json(snap)
                    for bg in snap["bot_guesses"]:
                        assert "idiom" not in bg
                        for sl in bg["slots"]:
                            assert "char" not in sl and "pinyin" not in sl
            else:
                game.apply_action("human", {"action": "guess", "idiom": wrong_guesses[idx]})
                idx += 1

        assert game.finished is True
        assert game.winner in ("bot", "draw")
        # On hard difficulty, the 4D constraint solver solves reliably within 10 guesses!
        if diff == "hard":
            assert game.winner == "bot"
            assert len(game._bot_guesses) <= 7
        # Once finished, bot_guesses idioms and target are cleanly revealed
        final_snap = game.to_dict("human")
        assert final_snap["target"]["idiom"] == "鹏程万里"
        assert all("idiom" in bg for bg in final_snap["bot_guesses"])

    # Resign check
    g_resign = HandleIdiomGame(mode="duel", difficulty="normal", seed=5)
    g_resign.apply_action("human", {"action": "resign"})
    assert g_resign.finished is True and g_resign.winner == "bot"


# ======================================================================
# 2. NonogramGame (星图数织)
# ======================================================================


def test_nonogram_all_27_puzzles_clues_exact_and_non_empty() -> None:
    assert len(NONOGRAM_PUZZLES) >= 24
    assert len(NONOGRAM_PUZZLES) == 27
    assert len(PUZZLES_BY_DIFFICULTY["easy"]) == 9
    assert len(PUZZLES_BY_DIFFICULTY["normal"]) == 9
    assert len(PUZZLES_BY_DIFFICULTY["hard"]) == 9

    seen_ids: set[str] = set()
    for p in NONOGRAM_PUZZLES:
        assert p.puzzle_id not in seen_ids
        seen_ids.add(p.puzzle_id)
        expected_sz = {"easy": 5, "normal": 8, "hard": 10}[p.difficulty]
        assert p.size == expected_sz
        assert len(p.grid) == expected_sz
        assert all(len(row) == expected_sz for row in p.grid)

        row_clues, col_clues = compute_grid_clues(p.grid)
        assert [list(c) for c in p.row_clues] == row_clues
        assert [list(c) for c in p.col_clues] == col_clues
        assert all(c != [0] for c in row_clues)
        assert all(c != [0] for c in col_clues)
        assert p.total_filled == sum(sum(r) for r in p.grid)

    # Logical line solver sanity check
    ff, fe = deduce_line_forced_cells([4], [0, 0, 0, 0, 0])
    assert ff == [1, 2, 3] and fe == []
    ff2, fe2 = deduce_line_forced_cells([2], [2, 0, 0, 2, 2])
    assert ff2 == [1, 2] and fe2 == []
    ff3, fe3 = deduce_line_forced_cells([1], [0, 1, 0, 0, 0])
    assert ff3 == [] and fe3 == [0, 2, 3, 4]


def test_nonogram_solo_batch_hint_zero_leak_and_completion() -> None:
    with pytest.raises(ValueError):
        NonogramGame(difficulty="extreme")
    with pytest.raises(ValueError):
        NonogramGame(mode="battle_royale")

    game = NonogramGame(difficulty="easy", mode="solo", puzzle_id="heart_5", seed=12)
    assert game.size == 5
    assert game.is_bot_turn() is False

    # STRICT ZERO-LEAK before finished (including masking puzzle_id motif!)
    snap0 = game.to_dict("human")
    assert snap0["solution"] is None
    assert snap0["puzzle_id"] is None
    assert snap0["puzzle_title"] == "神秘星图"
    assert "heart_5" not in _dump_json(snap0)
    assert "心形星云" not in _dump_json(snap0)
    assert "heart_5" not in _dump_json(game.get_result_summary())
    assert "心形星云" not in _dump_json(game.get_result_summary())

    # Reject bool coords and invalid state
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "set_cell", "row": True, "col": 0, "state": 1})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "set_cell", "row": 0, "col": 5, "state": 1})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "set_cell", "row": 0, "col": 0, "state": 3})

    # Hint reveals 1 true filled cell
    h_res = game.apply_action("human", {"action": "use_hint"})
    assert h_res["ok"] is True
    assert h_res["state"] == 1
    assert game._puzzle.grid[h_res["row"]][h_res["col"]] == 1
    assert game.hints_left == 2

    # Clear board works cleanly
    game.apply_action("human", {"action": "set_cell", "row": 0, "col": 0, "state": 2})
    clr = game.apply_action("human", {"action": "clear_board"})
    assert clr["changed"] >= 1

    # Complete puzzle via batch_cells (drag-painting!)
    sol = game._puzzle.grid
    cells = [
        {"row": r, "col": c, "state": 1 if sol[r][c] == 1 else 2}
        for r in range(game.size)
        for c in range(game.size)
    ]
    res = game.apply_action("human", {"action": "batch_cells", "cells": cells})
    assert res["solved"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.winner_ids == ["human"]

    snap_end = game.to_dict("human")
    assert all(snap_end["row_satisfied"])
    assert all(snap_end["col_satisfied"])
    assert snap_end["puzzle_id"] == "heart_5"
    assert snap_end["puzzle_title"] == "心形星云"
    assert snap_end["solution"] == [list(r) for r in sol]


def test_nonogram_duel_and_coop_bot_logical_solving() -> None:
    # 1. Duel mode: Bot solves logically on its own board without leaking bot_board
    duel = NonogramGame(difficulty="easy", mode="duel", puzzle_id="hourglass_5", seed=55)
    assert duel.size == 5
    turns = 0
    while not duel.finished and turns < 60:
        turns += 1
        # Human toggles corner (0,0) back and forth while Bot races ahead logically
        state = 2 if turns % 2 == 1 else 0
        duel.apply_action("human", {"action": "set_cell", "row": 0, "col": 0, "state": state})
        if duel.is_bot_turn():
            b = duel.bot_step()
            assert b is not None and b["ok"] is True
            if not duel.finished:
                snap = duel.to_dict("human")
                assert snap["solution"] is None
                assert "bot_board" not in snap
                assert "bot_progress_pct" in snap
    assert duel.finished is True
    assert duel.winner == "bot"
    assert duel.to_dict("human")["solution"] is not None
    assert "bot_board" in duel.to_dict("human")

    # 2. Coop mode: Human & Bot collaborate on shared 8x8 board to completion
    coop = NonogramGame(difficulty="normal", mode="coop", puzzle_id="rocket_8", seed=77)
    assert coop.size == 8
    sol = coop._puzzle.grid
    true_cells = [(r, c) for r in range(8) for c in range(8) if sol[r][c] == 1]
    step_guard = 0
    for r, c in true_cells:
        if coop.finished:
            break
        step_guard += 1
        if coop._board[r][c] != 1:
            coop.apply_action("human", {"action": "set_cell", "row": r, "col": c, "state": 1})
            if coop.is_bot_turn():
                coop.bot_step()
    assert coop.finished is True
    assert coop.coop_won is True
    assert coop.winner == "team"
    assert coop.winner_ids == ["human", "bot"]
    assert step_guard < len(true_cells)  # Bot actually helped fill cells!


# ======================================================================
# 3. MirrorEscapeGame (星穹镜像密室)
# ======================================================================


def _decode_chamber_1_from_views(nav_bp: dict[str, Any], op_panel: dict[str, Any]) -> list[str]:
    """Pure rule-based decoding using ONLY Navigator Blueprint + Operator Panel."""
    row = next(
        r for r in nav_bp["zodiac_cipher_table"] if r["zodiac_id"] == op_panel["zodiac_id"]
    )
    shift = (op_panel["star_magnitude"] - 1) % 4
    base = row["base_runes"]
    shifted = base[shift:] + base[:shift]
    if op_panel["dial_orientation"] == "counterclockwise":
        return list(reversed(shifted))
    return list(shifted)


def _decode_chamber_2_from_views(nav_bp: dict[str, Any], op_panel: dict[str, Any]) -> list[bool]:
    """Pure rule-based decoding using ONLY Navigator Blueprint + Operator Panel."""
    sch = next(
        s for s in nav_bp["schematics"] if s["circuit_code"] == op_panel["circuit_code"]
    )
    req = set(
        sch["on_colors_single"] if op_panel["relay_mode"] == "single" else sch["on_colors_dual"]
    )
    switches = [sw["crystal"] in req for sw in op_panel["switches"]]
    if switches[0] == switches[5]:
        switches[2] = not switches[2]
    return switches


def _decode_chamber_3_from_views(nav_bp: dict[str, Any], op_panel: dict[str, Any]) -> list[int]:
    """Pure binary-basis torque decoding using ONLY Navigator Blueprint + Operator Panel."""
    seal = next(
        s for s in nav_bp["seal_blueprints"] if s["seal_id"] == op_panel["seal_id"]
    )
    t_list = seal["target_torques_list"]
    needed_masses = [t_list[0] // 1, t_list[1] // 2, t_list[2] // 3]
    orb_masses = [item["mass"] for item in nav_bp["orb_mass_table"]]

    # Unique solution via binary basis {1, 2, 4, 8}
    orb_rings = [-1, -1, -1, -1]
    for ring_idx, target_m in enumerate(needed_masses):
        for orb_idx, m in enumerate(orb_masses):
            if target_m & m:
                orb_rings[orb_idx] = ring_idx
    assert all(r in (0, 1, 2) for r in orb_rings)
    return orb_rings


def test_mirror_escape_strict_asymmetry_across_all_3_chambers_and_manual_solve() -> None:
    with pytest.raises(ValueError):
        MirrorEscapeGame(players=[{"id": "p1", "name": "OnlyOne", "is_ai": False}])
    with pytest.raises(ValueError):
        MirrorEscapeGame(
            players=[
                {"id": "p1", "name": "A", "is_ai": False},
                {"id": "p2", "name": "B", "is_ai": False},
            ],
            difficulty="mythic",
        )

    game = MirrorEscapeGame(
        players=[
            {"id": "alice", "name": "领航员爱丽丝", "is_ai": False},
            {"id": "bob", "name": "操作员鲍勃", "is_ai": False},
        ],
        difficulty="normal",
        seed=2026,
    )
    assert game.pending_ai_ids() == []

    # ---- Chamber 1 Asymmetry & Solve ----
    assert game.phase == "chamber_1"
    nav1 = game.to_dict("alice")
    op1 = game.to_dict("bob")
    spec1 = game.to_dict("")

    assert nav1["my_role"] == "navigator"
    assert nav1["blueprint"] is not None and nav1["control_panel"] is None
    assert op1["my_role"] == "operator"
    assert op1["control_panel"] is not None and op1["blueprint"] is None
    assert spec1["my_role"] == "spectator"
    assert spec1["blueprint"] is None and spec1["control_panel"] is None

    # Navigator NEVER sees active star_magnitude / dial_orientation / input_slots / solution
    nav1_str = _dump_json(nav1)
    assert "star_magnitude" not in nav1_str
    assert "dial_orientation" not in nav1_str
    assert "input_slots" not in nav1_str
    assert nav1["solution_recap"] == []

    # Operator NEVER sees zodiac_cipher_table / base_runes / solution
    op1_str = _dump_json(op1)
    assert "zodiac_cipher_table" not in op1_str
    assert "base_runes" not in op1_str
    assert op1["solution_recap"] == []

    # Strict role enforcement
    with pytest.raises(ValueError):
        game.apply_action("alice", {"action": "press_rune", "rune": "★"})
    with pytest.raises(ValueError):
        game.apply_action("bob", {"action": "send_directive", "runes": ["★", "☉", "☽", "✦"]})

    # Decode Chamber 1 strictly from separated views & press runes
    sol1 = _decode_chamber_1_from_views(nav1["blueprint"], op1["control_panel"])
    for r in sol1:
        game.apply_action("bob", {"action": "press_rune", "rune": r})
    res1 = game.apply_action("bob", {"action": "submit_chamber"})
    assert res1["unlocked"] is True
    assert game.phase == "chamber_2"

    # ---- Chamber 2 Asymmetry & Solve ----
    nav2 = game.to_dict("alice")
    op2 = game.to_dict("bob")
    assert nav2["blueprint"] is not None and nav2["control_panel"] is None
    assert op2["control_panel"] is not None and op2["blueprint"] is None

    nav2_str = _dump_json(nav2)
    assert "relay_mode" not in nav2_str
    assert "current_flux" not in nav2_str
    assert "switch_crystals" not in nav2_str

    op2_str = _dump_json(op2)
    assert "schematics" not in op2_str
    assert "on_colors_single" not in op2_str
    assert "target_flux" not in op2_str
    assert "override_rule" not in op2_str

    sol2 = _decode_chamber_2_from_views(nav2["blueprint"], op2["control_panel"])
    for idx, should_on in enumerate(sol2):
        if should_on:
            tog = game.apply_action("bob", {"action": "toggle_switch", "index": idx})
            assert tog["on"] is True
    # Verify live flux matches crystal wattage sum
    expected_flux = sum(
        CRYSTAL_WATTAGE_MAP[op2["control_panel"]["switches"][i]["crystal"]]
        for i in range(6)
        if sol2[i]
    )
    assert game.to_dict("bob")["control_panel"]["current_flux"] == expected_flux
    res2 = game.apply_action("bob", {"action": "submit_chamber"})
    assert res2["unlocked"] is True
    assert game.phase == "chamber_3"

    # ---- Chamber 3 Asymmetry & Solve ----
    nav3 = game.to_dict("alice")
    op3 = game.to_dict("bob")
    assert nav3["blueprint"] is not None and nav3["control_panel"] is None
    assert op3["control_panel"] is not None and op3["blueprint"] is None

    nav3_str = _dump_json(nav3)
    assert "orb_rings" not in nav3_str
    assert "placed_count" not in nav3_str

    op3_str = _dump_json(op3)
    assert "orb_mass_table" not in op3_str
    assert "seal_blueprints" not in op3_str
    assert "target_torques" not in op3_str
    for orb in op3["control_panel"]["orbs"]:
        assert "mass" not in orb

    sol3 = _decode_chamber_3_from_views(nav3["blueprint"], op3["control_panel"])
    for orb_idx, ring in enumerate(sol3):
        game.apply_action("bob", {"action": "place_orb", "orb_index": orb_idx, "ring": ring})
    res3 = game.apply_action("bob", {"action": "submit_chamber"})
    assert res3["unlocked"] is True
    assert res3["finished"] is True
    assert game.finished is True
    assert game.coop_won is True
    assert game.winner == "team"
    assert game.winner_ids == ["alice", "bob"]
    assert game.chambers_cleared == 3
    assert len(game.to_dict("alice")["solution_recap"]) == 3


def test_mirror_escape_full_solve_with_ai_partner_both_roles_and_takeover() -> None:
    # Pairing A: Human Navigator + AI Operator (AI Operator reports -> Human decodes & directs -> AI submits)
    g_hnav = MirrorEscapeGame(
        players=[
            {"id": "human_nav", "name": "领航员玩家", "is_ai": False},
            {"id": "ai_op", "name": "机关星灵AI", "is_ai": True},
        ],
        difficulty="normal",
        seed=888,
    )
    for chamber_idx in range(3):
        assert g_hnav.pending_ai_ids() == ["ai_op"]
        rep = g_hnav.ai_step()
        assert rep is not None and rep["action"] == "ai_report"
        assert g_hnav.pending_ai_ids() == []

        # Human Navigator NEVER sees control_panel in to_dict
        nav_snap = g_hnav.to_dict("human_nav")
        assert nav_snap["control_panel"] is None
        assert nav_snap["blueprint"] is not None
        assert len(nav_snap["comms_log"]) >= 1

        # Send exact verified directive decoded from chamber rules
        sol = g_hnav._chambers[chamber_idx]["solution"]
        if chamber_idx == 0:
            g_hnav.apply_action("human_nav", {"action": "send_directive", "runes": list(sol["runes"])})
        elif chamber_idx == 1:
            g_hnav.apply_action("human_nav", {"action": "send_directive", "switches": list(sol["switches"])})
        else:
            g_hnav.apply_action("human_nav", {"action": "send_directive", "orb_rings": list(sol["orb_rings"])})

        assert g_hnav.pending_ai_ids() == ["ai_op"]
        exec_res = g_hnav.ai_step()
        assert exec_res is not None and exec_res["unlocked"] is True

    assert g_hnav.finished is True
    assert g_hnav.coop_won is True
    assert g_hnav.winner == "team"

    # Pairing B: AI Navigator + Human Operator (with hard-mode request_clue & takeover finish!)
    g_hop = MirrorEscapeGame(
        players=[
            {"id": "ai_nav", "name": "星图领航AI", "is_ai": True},
            {"id": "human_op", "name": "操作员玩家", "is_ai": False},
        ],
        difficulty="hard",
        seed=999,
    )
    # Before ai_step, Human Operator has zero blueprint & empty comms
    op_snap0 = g_hop.to_dict("human_op")
    assert op_snap0["blueprint"] is None and op_snap0["comms_log"] == []
    assert g_hop.pending_ai_ids() == ["ai_nav"]

    # AI Navigator briefs on hard mode, then Human Operator requests a direct clue
    clue1 = g_hop.ai_step()
    assert clue1 is not None and clue1["action"] == "ai_clue"
    assert g_hop.pending_ai_ids() == []

    g_hop.apply_action("human_op", {"action": "request_clue"})
    assert g_hop.pending_ai_ids() == ["ai_nav"]
    clue2 = g_hop.ai_step()
    assert clue2 is not None and "精准解码" in clue2["comms"]["message"]

    # Now take over human_op as AI and verify full 3-chamber auto-escape with ZERO infinite loops!
    assert g_hop.takeover_player_as_ai("human_op") is True
    assert g_hop.takeover_player_as_ai("nonexistent") is False

    guard = 0
    while not g_hop.finished and guard < 20:
        guard += 1
        step = g_hop.ai_step()
        assert step is not None
    assert g_hop.finished is True
    assert g_hop.coop_won is True
    assert g_hop.winner == "team"
    assert guard <= 12


def test_mirror_escape_5_mistakes_collapse() -> None:
    game = MirrorEscapeGame(
        players=[
            {"id": "nav", "name": "领航员", "is_ai": False},
            {"id": "op", "name": "操作员", "is_ai": False},
        ],
        difficulty="normal",
        seed=42,
    )
    sol = game._chambers[0]["solution"]["runes"]
    wrong_runes = list(reversed(sol))
    if wrong_runes == sol:
        wrong_runes = [sol[1], sol[0], sol[2], sol[3]]

    for i in range(1, MAX_MISTAKES + 1):
        res = game.apply_action("op", {"action": "submit_chamber", "runes": wrong_runes})
        assert res["unlocked"] is False
        assert game.mistakes == i
        if i < MAX_MISTAKES:
            assert game.finished is False
            assert res["stability"] == MAX_MISTAKES - i
        else:
            assert game.finished is True
            assert game.coop_won is False
            assert game.winner == "failed"
            assert game.winner_ids == []


def test_multi_seed_stress_and_resign_paths() -> None:
    # 1. HandleIdiomGame solo 10-guess defeat path
    solo_loss = HandleIdiomGame(mode="solo", target_idiom="一帆风顺", max_guesses=3, seed=1)
    for w in ("春暖花开", "山清水秀", "风和日丽"):
        solo_loss.apply_action("human", {"action": "guess", "idiom": w})
    assert solo_loss.finished is True
    assert solo_loss.winner == "bot"
    assert solo_loss.to_dict("human")["target"]["idiom"] == "一帆风顺"

    # 2. Nonogram 10x10 hard duel bot solve finishes cleanly with zero infinite loops
    hard_nono = NonogramGame(difficulty="hard", mode="duel", puzzle_id="hourglass_10", seed=77)
    assert hard_nono.size == 10
    guard = 0
    while not hard_nono.finished and guard < 120:
        guard += 1
        st = 2 if guard % 2 == 1 else 0
        hard_nono.apply_action("human", {"action": "set_cell", "row": 0, "col": 0, "state": st})
        if hard_nono.is_bot_turn():
            hard_nono.bot_step()
    assert hard_nono.finished is True
    assert hard_nono.winner == "bot"

    # 3. MirrorEscapeGame 12-seed separated-view decoding & resign test
    for seed in range(1, 13):
        g = MirrorEscapeGame(
            players=[
                {"id": "n", "name": "领航", "is_ai": False},
                {"id": "o", "name": "操作", "is_ai": False},
            ],
            difficulty="normal",
            seed=seed,
        )
        # Chamber 1
        s1 = _decode_chamber_1_from_views(g.to_dict("n")["blueprint"], g.to_dict("o")["control_panel"])
        assert g.apply_action("o", {"action": "submit_chamber", "runes": s1})["unlocked"] is True
        # Chamber 2
        s2 = _decode_chamber_2_from_views(g.to_dict("n")["blueprint"], g.to_dict("o")["control_panel"])
        assert g.apply_action("o", {"action": "submit_chamber", "switches": s2})["unlocked"] is True
        # Chamber 3
        s3 = _decode_chamber_3_from_views(g.to_dict("n")["blueprint"], g.to_dict("o")["control_panel"])
        r3 = g.apply_action("o", {"action": "submit_chamber", "orb_rings": s3})
        assert r3["unlocked"] is True and g.finished is True and g.coop_won is True

    # Resign in MirrorEscapeGame
    g_abort = MirrorEscapeGame(
        players=[
            {"id": "n", "name": "领航", "is_ai": False},
            {"id": "o", "name": "操作", "is_ai": True},
        ],
        seed=5,
    )
    g_abort.apply_action("n", {"action": "resign"})
    assert g_abort.finished is True and g_abort.coop_won is False and g_abort.winner == "failed"

