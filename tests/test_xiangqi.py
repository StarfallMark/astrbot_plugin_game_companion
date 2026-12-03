from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import sys
from pathlib import Path

import py7zr
import pytest

from astrbot_plugin_game_companion.pikafish import PikafishService
from astrbot_plugin_game_companion.room_manager import RoomManager
from astrbot_plugin_game_companion.xiangqi import RED, XiangqiGame


class FakePikafish:
    def __init__(self) -> None:
        self.ready = False

    async def ensure_ready(self) -> None:
        self.ready = True

    async def legal_moves(self, moves: list[str]) -> list[str]:
        positions = {
            (): ["a3a4", "b0c2"],
            ("a3a4",): ["a6a5"],
            ("a3a4", "a6a5"): ["b0c2"],
            ("b0c2",): [],
        }
        return positions.get(tuple(moves), [])

    async def choose_move(self, moves: list[str], _difficulty: str) -> str:
        assert moves == ["a3a4"]
        return "a6a5"


class FailingBotPikafish(FakePikafish):
    async def choose_move(self, moves: list[str], _difficulty: str) -> str:
        raise RuntimeError("引擎测试退出")


def test_xiangqi_coordinates_round_trip() -> None:
    assert XiangqiGame.coordinates_to_iccs(6, 0, 5, 0) == "a3a4"
    assert XiangqiGame.iccs_to_coordinates("b0c2") == [9, 1, 7, 2]

    with pytest.raises(ValueError, match="超出棋盘"):
        XiangqiGame.coordinates_to_iccs(10, 0, 5, 0)


@pytest.mark.asyncio
async def test_xiangqi_uses_engine_legal_moves_and_undoes_a_round() -> None:
    engine = FakePikafish()
    game = await XiangqiGame.create(engine, human_side=RED, difficulty="normal")

    await game.place_human(engine, 6, 0, 5, 0)
    await game.place_bot(engine)

    assert game.moves == ["a3a4", "a6a5"]
    assert game.board()[5][0] == "P"
    assert game.board()[4][0] == "p"
    assert await game.undo_round(engine) == 2
    assert game.moves == []
    assert game.halfmove_clock == 0
    assert game.turn == RED


@pytest.mark.asyncio
async def test_no_legal_reply_finishes_xiangqi_game() -> None:
    engine = FakePikafish()
    game = await XiangqiGame.create(engine, human_side=RED, difficulty="normal")

    await game.place_human(engine, 9, 1, 7, 2)

    assert game.finished
    assert game.winner == RED


@pytest.mark.asyncio
async def test_switch_game_preserves_room_link_seat_and_independent_scores() -> None:
    engine = FakePikafish()
    manager = RoomManager(xiangqi_engine=engine)  # type: ignore[arg-type]
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    visitor = await manager.join(room)
    await manager.claim_and_start(room, visitor.token, "human_black")
    room.completed_games = 2
    room.human_wins = 1
    original = (room.room_id, room.access_token, room.player_token, visitor.number)

    with pytest.raises(ValueError, match="明确放弃"):
        await manager.switch_game(room, "xiangqi")

    assert await manager.switch_game(room, "xiangqi", force=True)
    assert (room.room_id, room.access_token, room.player_token, visitor.number) == original
    assert room.status == "setup"
    assert room.game is None
    assert room.completed_games == 0
    assert room.scores["gomoku"].completed == 2
    assert room.scores["gomoku"].human_wins == 1
    assert engine.ready


@pytest.mark.asyncio
async def test_pikafish_fake_uci_process(tmp_path: Path) -> None:
    fake_script = """import sys
for raw in sys.stdin:
    command = raw.strip()
    if command == "uci":
        print("id name Pikafish Fake")
        print("uciok")
    elif command == "isready":
        print("readyok")
    elif command == "go perft 1":
        print("a3a4: 1")
        print("b0c2: 1")
        print("Nodes searched: 2")
    elif command.startswith("go "):
        print("info depth 3 multipv 1 score cp 10 pv a3a4")
        print("bestmove a3a4")
    elif command == "quit":
        break
    sys.stdout.flush()
"""
    if os.name == "nt":
        script_path = tmp_path / "pikafish_fake.py"
        script_path.write_text(fake_script, encoding="utf-8")
        engine = tmp_path / "pikafish-fake.cmd"
        engine.write_text(
            f'@echo off\r\n"{sys.executable}" "{script_path}" %*\r\n',
            encoding="utf-8",
        )
    else:
        engine = tmp_path / "pikafish-fake"
        engine.write_text(f"#!{sys.executable}\n{fake_script}", encoding="utf-8")
        engine.chmod(0o755)
    (tmp_path / "pikafish.nnue").write_bytes(b"fake network")
    service = PikafishService(data_dir=tmp_path / "data", configured_path=str(engine))

    try:
        assert await service.legal_moves([]) == ["a3a4", "b0c2"]
        assert await service.choose_move([], "hard") == "a3a4"
        assert service.status()["version"] == "Pikafish Fake"
    finally:
        await service.close()

    assert not service.running


@pytest.mark.asyncio
async def test_xiangqi_engine_failure_pauses_game_after_human_move() -> None:
    engine = FailingBotPikafish()
    manager = RoomManager(xiangqi_engine=engine)  # type: ignore[arg-type]
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="xiangqi",
        difficulty="normal",
    )
    visitor = await manager.join(room)
    await manager.claim_and_start(room, visitor.token, "human_red")

    with pytest.raises(RuntimeError, match="引擎测试退出"):
        await manager.player_move(
            room,
            visitor.token,
            from_row=6,
            from_column=0,
            to_row=5,
            to_column=0,
        )

    assert room.status == "paused"
    assert room.game is not None
    assert room.game.moves == ["a3a4"]
    assert "象棋引擎暂时不可用" in str(room.messages[-1]["content"])


def _mock_platform(
    monkeypatch: pytest.MonkeyPatch,
    system_name: str,
    machine_name: str,
    cpu_flags: set[str] | None = None,
) -> None:
    monkeypatch.setattr(platform, "system", lambda: system_name)
    monkeypatch.setattr(platform, "machine", lambda: machine_name)
    if cpu_flags is not None:
        monkeypatch.setattr(PikafishService, "_cpu_flags", staticmethod(lambda: set(cpu_flags)))


def test_pikafish_select_universal_2026_archive_across_platforms(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = PikafishService(data_dir=tmp_path / "data")
    universal_entries = [
        "Copying.txt",
        "NNUE-License.md",
        "pikafish.nnue",
        "Pikafish-Android-arm64-universal",
        "Pikafish-Linux-x86-64-universal",
        "Pikafish-MacOS-universal",
        "Pikafish-Windows-x86-64-universal.exe",
        "README.md",
        "Wiki/Pikafish-FAQ.md",
        "AUTHORS",
    ]

    # Windows x86_64
    _mock_platform(monkeypatch, "Windows", "AMD64")
    binary, nnue, docs = service._select_archive_members(universal_entries)
    assert binary == "Pikafish-Windows-x86-64-universal.exe"
    assert nnue == "pikafish.nnue"
    assert [target for _src, target in docs] == ["Copying.txt", "NNUE-License.md", "AUTHORS"]
    assert service._platform_label() == "Windows x86_64 (universal)"
    assert service._archive_binary_member() == "Pikafish-Windows-x86-64-universal.exe"

    # Linux x86_64 with AVX2
    _mock_platform(monkeypatch, "Linux", "x86_64", {"avx2", "sse4_1", "popcnt"})
    binary, nnue, _docs = service._select_archive_members(universal_entries)
    assert binary == "Pikafish-Linux-x86-64-universal"
    assert nnue == "pikafish.nnue"
    assert service._platform_label() == "Linux x86_64 (universal)"

    # Linux x86_64 without AVX2 still picks universal binary cleanly
    _mock_platform(monkeypatch, "Linux", "x86_64", {"sse4_1", "popcnt"})
    binary, _nnue, _docs = service._select_archive_members(universal_entries)
    assert binary == "Pikafish-Linux-x86-64-universal"

    # macOS Apple Silicon (arm64) & Intel (x86_64) both pick universal binary
    for arch in ("arm64", "x86_64"):
        _mock_platform(monkeypatch, "Darwin", arch)
        binary, _nnue, _docs = service._select_archive_members(universal_entries)
        assert binary == "Pikafish-MacOS-universal"
        assert service._platform_label() == "macOS universal"

    # Linux arm64 must NEVER accidentally pick Pikafish-Android-arm64-universal
    _mock_platform(monkeypatch, "Linux", "aarch64")
    assert service._platform_label() == "Linux arm64 (universal)"
    with pytest.raises(RuntimeError, match="Linux arm64"):
        service._select_archive_members(universal_entries)

    # Linux arm64 succeeds when a real Linux arm64 binary is present
    binary, _nnue, _docs = service._select_archive_members(
        [*universal_entries, "Pikafish-Linux-arm64-universal"]
    )
    assert binary == "Pikafish-Linux-arm64-universal"

    # Unsupported platform fails fast with clear message
    _mock_platform(monkeypatch, "FreeBSD", "mips")
    assert service._platform_label() == "FreeBSD mips"
    with pytest.raises(RuntimeError, match="当前平台暂无 Pikafish 自动安装包"):
        service._select_archive_members(universal_entries)


def test_pikafish_select_legacy_subfolder_archive_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = PikafishService(data_dir=tmp_path / "data")
    legacy_entries = [
        "Linux/pikafish-avx2",
        "Linux/pikafish-sse41-popcnt",
        "Windows/pikafish-avx2.exe",
        "Windows/pikafish-sse41-popcnt.exe",
        "MacOS/pikafish-apple-silicon",
        "MacOS/pikafish-avx2",
        "pikafish.nnue",
        "Copying.txt",
    ]

    _mock_platform(monkeypatch, "Linux", "x86_64", {"avx2", "sse4_1"})
    binary, nnue, _docs = service._select_archive_members(legacy_entries)
    assert binary == "Linux/pikafish-avx2"
    assert nnue == "pikafish.nnue"

    # Without AVX2, Linux must pick sse41-popcnt and NEVER avx2
    _mock_platform(monkeypatch, "Linux", "x86_64", {"sse4_1", "popcnt"})
    binary, _nnue, _docs = service._select_archive_members(legacy_entries)
    assert binary == "Linux/pikafish-sse41-popcnt"

    _mock_platform(monkeypatch, "Windows", "AMD64")
    binary, _nnue, _docs = service._select_archive_members(legacy_entries)
    assert binary == "Windows/pikafish-avx2.exe"

    _mock_platform(monkeypatch, "Darwin", "arm64")
    binary, _nnue, _docs = service._select_archive_members(legacy_entries)
    assert binary == "MacOS/pikafish-apple-silicon"

    _mock_platform(monkeypatch, "Darwin", "x86_64")
    binary, _nnue, _docs = service._select_archive_members(legacy_entries)
    assert binary == "MacOS/pikafish-avx2"

    # Cross-OS mismatch guard: Linux must never pick MacOS/pikafish-avx2
    _mock_platform(monkeypatch, "Linux", "x86_64", {"avx2"})
    with pytest.raises(RuntimeError, match="缺少当前平台"):
        service._select_archive_members(["MacOS/pikafish-avx2", "pikafish.nnue"])


def test_pikafish_select_nested_case_variant_renamed_nnue_and_security(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = PikafishService(data_dir=tmp_path / "data")
    _mock_platform(monkeypatch, "Windows", "AMD64")

    # Nested release folder + lowercase filename + renamed single .nnue + lowercase docs
    nested_entries = [
        "Pikafish.2026-09-06/pikafish-windows-x86-64-universal.exe",
        "Pikafish.2026-09-06/pikafish-20260906.nnue",
        "Pikafish.2026-09-06/copying.txt",
        "Pikafish.2026-09-06/Wiki/Pikafish-FAQ.md",
    ]
    binary, nnue, docs = service._select_archive_members(nested_entries)
    assert binary == "Pikafish.2026-09-06/pikafish-windows-x86-64-universal.exe"
    assert nnue == "Pikafish.2026-09-06/pikafish-20260906.nnue"
    assert docs == [("Pikafish.2026-09-06/copying.txt", "Copying.txt")]

    # Resilient Tier-3 pattern fallback for future upstream renames (never picks Wiki/*.md)
    renamed_entries = [
        "Wiki/Pikafish-FAQ.md",
        "Pikafish-Win64-universal-v2.exe",
        "pikafish.nnue",
    ]
    binary, nnue, _docs = service._select_archive_members(renamed_entries)
    assert binary == "Pikafish-Win64-universal-v2.exe"
    assert nnue == "pikafish.nnue"

    # Path traversal and absolute paths are strictly rejected
    unsafe_entries = [
        "../Pikafish-Windows-x86-64-universal.exe",
        "/Pikafish-Windows-x86-64-universal.exe",
        r"C:\Pikafish-Windows-x86-64-universal.exe",
        "foo/../../pikafish.nnue",
    ]
    for entry in unsafe_entries:
        assert not PikafishService._is_safe_archive_member(entry)
    with pytest.raises(RuntimeError, match="缺少当前平台"):
        service._select_archive_members(unsafe_entries)

    # Missing NNUE reports clear error
    with pytest.raises(RuntimeError, match="pikafish\\.nnue"):
        service._select_archive_members(["Pikafish-Windows-x86-64-universal.exe"])


@pytest.mark.asyncio
async def test_pikafish_install_latest_end_to_end_universal_and_nested_7z(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Build two real .7z archives: universal 2026+ root layout & nested folder layout
    payload_bin = b"MZ" + b"X" * 1024
    payload_nnue = b"NNUE" + b"0" * 2048

    def _build_archive(archive_path: Path, files: dict[str, bytes]) -> str:
        src_dir = tmp_path / f"src_{archive_path.stem}"
        src_dir.mkdir(parents=True, exist_ok=True)
        with py7zr.SevenZipFile(archive_path, mode="w") as archive:
            for rel_name, content in files.items():
                file_path = src_dir / rel_name
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_bytes(content)
                archive.write(file_path, arcname=rel_name)
        return hashlib.sha256(archive_path.read_bytes()).hexdigest()

    service = PikafishService(data_dir=tmp_path / "data")
    current_bin = service._archive_binary_member()

    archive_universal = tmp_path / "Pikafish.2026-09-06.7z"
    sha_universal = _build_archive(
        archive_universal,
        {
            current_bin: payload_bin,
            "pikafish.nnue": payload_nnue,
            "Copying.txt": b"GPL-3.0",
            "NNUE-License.md": b"NNUE License",
            "AUTHORS": b"Pikafish Authors",
            "Wiki/Pikafish-FAQ.md": b"# FAQ",
        },
    )

    started_binaries: list[Path] = []

    async def _fake_start(binary: Path) -> None:
        assert binary.is_file()
        assert (binary.parent / "pikafish.nnue").is_file()
        started_binaries.append(binary)
        service.version = "Pikafish 2026-09-06"

    async def _fake_latest_release() -> dict[str, object]:
        return {
            "tag_name": "Pikafish-2026-09-06",
            "assets": [
                {
                    "name": "Pikafish.2026-09-06.7z",
                    "browser_download_url": "https://example.invalid/Pikafish.2026-09-06.7z",
                    "digest": f"sha256:{sha_universal}",
                }
            ],
        }

    async def _fake_download(_url: str, target: Path) -> None:
        shutil.copy2(archive_universal, target)

    monkeypatch.setattr(service, "_start", _fake_start)
    monkeypatch.setattr(service, "_latest_release", _fake_latest_release)
    monkeypatch.setattr(service, "_download", _fake_download)

    status = await service.install_latest()
    assert status["available"] is True
    assert status["managed"] is True
    assert status["version"] == "Pikafish 2026-09-06"
    assert status["platform"] == service._platform_label()
    assert len(started_binaries) == 1

    install_meta = json.loads((service.install_root / "install.json").read_text(encoding="utf-8"))
    assert install_meta["member"] == current_bin
    assert install_meta["nnue_member"] == "pikafish.nnue"
    assert (service.install_root / "Copying.txt").read_bytes() == b"GPL-3.0"
    assert (service.install_root / "NNUE-License.md").read_bytes() == b"NNUE License"
    assert (service.install_root / "AUTHORS").read_bytes() == b"Pikafish Authors"
    assert (service.install_root / "pikafish.nnue").read_bytes() == payload_nnue

    # Reinstall from a nested release directory with a renamed .nnue file (atomic replace!)
    archive_nested = tmp_path / "Pikafish.2027-01-01.7z"
    nested_bin = f"Pikafish-2027/{current_bin.lower()}"
    nested_nnue = "Pikafish-2027/pikafish-2027.nnue"
    sha_nested = _build_archive(
        archive_nested,
        {
            nested_bin: payload_bin + b"V2",
            nested_nnue: payload_nnue + b"V2",
            "Pikafish-2027/Copying.txt": b"GPL-3.0-V2",
        },
    )

    async def _fake_latest_release_v2() -> dict[str, object]:
        return {
            "tag_name": "Pikafish-2027-01-01",
            "assets": [
                {
                    "name": "Pikafish.2027-01-01.7z",
                    "browser_download_url": "https://example.invalid/Pikafish.2027-01-01.7z",
                    "digest": f"sha256:{sha_nested}",
                }
            ],
        }

    async def _fake_download_v2(_url: str, target: Path) -> None:
        shutil.copy2(archive_nested, target)

    monkeypatch.setattr(service, "_latest_release", _fake_latest_release_v2)
    monkeypatch.setattr(service, "_download", _fake_download_v2)

    status_v2 = await service.install_latest()
    assert status_v2["available"] is True
    assert (service.install_root / "pikafish.nnue").read_bytes() == payload_nnue + b"V2"
    assert (service.install_root / "Copying.txt").read_bytes() == b"GPL-3.0-V2"
    install_meta_v2 = json.loads(
        (service.install_root / "install.json").read_text(encoding="utf-8")
    )
    assert install_meta_v2["member"] == nested_bin
    assert install_meta_v2["nnue_member"] == nested_nnue
