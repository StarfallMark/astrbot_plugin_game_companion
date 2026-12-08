from __future__ import annotations

import asyncio
import hashlib
import json
import os
import platform
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import aiohttp

MOVE_PATTERN = re.compile(r"^[a-i][0-9][a-i][0-9]$")
PERFT_PATTERN = re.compile(r"^([a-i][0-9][a-i][0-9]):\s+\d+$")
PV_PATTERN = re.compile(r"\bmultipv\s+(\d+)\b.*\bpv\s+([a-i][0-9][a-i][0-9])\b")
BESTMOVE_PATTERN = re.compile(r"^bestmove\s+([a-i][0-9][a-i][0-9]|\(none\))")

PIKAFISH_REPOSITORY = "official-pikafish/Pikafish"
PIKAFISH_RELEASE_API = (
    f"https://api.github.com/repos/{PIKAFISH_REPOSITORY}/releases/latest"
)
OPTIONAL_DOC_NAMES: tuple[str, ...] = ("Copying.txt", "NNUE-License.md", "AUTHORS")
_NON_BINARY_SUFFIXES: tuple[str, ...] = (
    ".nnue",
    ".txt",
    ".md",
    ".rst",
    ".json",
    ".yaml",
    ".yml",
    ".7z",
    ".zip",
    ".tar",
    ".gz",
    ".sha256",
    ".sig",
    ".asc",
    ".png",
    ".jpg",
    ".jpeg",
    ".svg",
    ".pdf",
    ".html",
    ".css",
    ".js",
    ".py",
    ".sh",
    ".bat",
    ".cmd",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
)


class PikafishService:
    """Install and run one serialized Pikafish UCI process for all rooms."""

    def __init__(
        self,
        *,
        data_dir: Path,
        configured_path: str = "",
        download_proxy: str = "",
        allow_download: bool = True,
        auto_download: bool = False,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.install_root = self.data_dir / "pikafish"
        self.configured_path = str(configured_path or "").strip()
        self.download_proxy = str(download_proxy or "").strip()
        self.allow_download = bool(allow_download)
        self.auto_download = bool(auto_download)
        self.error = ""
        self.version = ""
        self._process: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task | None = None
        self._lines: asyncio.Queue[str | None] = asyncio.Queue()
        self._lifecycle_lock = asyncio.Lock()
        self._command_lock = asyncio.Lock()
        self._install_lock = asyncio.Lock()

    @property
    def running(self) -> bool:
        return bool(self._process and self._process.returncode is None)

    def binary_path(self) -> Path | None:
        if self.configured_path:
            configured = Path(self.configured_path).expanduser()
            if configured.is_file():
                return configured.resolve()
        metadata = self._install_metadata()
        candidate = self.install_root / str(metadata.get("binary") or "")
        return candidate.resolve() if candidate.is_file() else None

    def status(self) -> dict[str, object]:
        binary = self.binary_path()
        metadata = self._install_metadata()
        network = binary.parent / "pikafish.nnue" if binary else None
        available = bool(binary and network and network.is_file())
        status_error = self.error
        if binary and not available and not status_error:
            status_error = f"缺少神经网络文件：{network}"
        return {
            "available": available,
            "running": self.running,
            "version": self.version or str(metadata.get("version") or ""),
            "path": str(binary) if binary else "",
            "managed": bool(binary and self.install_root in binary.parents),
            "configured": bool(binary and self.configured_path),
            "allow_download": self.allow_download,
            "auto_download": self.auto_download,
            "platform": self._platform_label(),
            "error": status_error,
        }

    async def ensure_ready(self) -> None:
        if self.running:
            return
        if self.binary_path() is None and self.auto_download:
            await self.install_latest()
        binary = self.binary_path()
        if binary is None:
            raise RuntimeError(
                "象棋引擎尚未安装，请在游戏管理台安装 Pikafish，或在插件配置中填写引擎路径"
            )
        async with self._lifecycle_lock:
            if self.running:
                return
            try:
                await self._start(binary)
            except Exception as exc:
                self.error = str(exc)
                raise

    async def close(self) -> None:
        async with self._lifecycle_lock:
            await self._stop_process()

    async def legal_moves(self, moves: list[str]) -> list[str]:
        await self.ensure_ready()
        self._validate_history(moves)
        try:
            async with self._command_lock:
                await self._position(moves)
                lines = await self._run_until("go perft 1", "Nodes searched:", timeout=8)
        except Exception as exc:
            self.error = str(exc)
            await self.close()
            raise
        legal = [
            match.group(1)
            for line in lines
            if (match := PERFT_PATTERN.match(line))
        ]
        return legal

    async def choose_move(self, moves: list[str], difficulty: str) -> str:
        await self.ensure_ready()
        self._validate_history(moves)
        normalized = difficulty if difficulty in {"easy", "normal", "hard"} else "normal"
        multipv = {"easy": 8, "normal": 3, "hard": 1}[normalized]
        command = {
            "easy": "go depth 3",
            "normal": "go movetime 280",
            "hard": "go movetime 900",
        }[normalized]
        try:
            async with self._command_lock:
                await self._write(f"setoption name MultiPV value {multipv}")
                await self._position(moves)
                lines = await self._run_until(command, "bestmove ", timeout=8)
        except Exception as exc:
            self.error = str(exc)
            await self.close()
            raise
        candidates: dict[int, str] = {}
        bestmove = ""
        for line in lines:
            if match := PV_PATTERN.search(line):
                candidates[int(match.group(1))] = match.group(2)
            if match := BESTMOVE_PATTERN.match(line):
                bestmove = "" if match.group(1) == "(none)" else match.group(1)
        ordered = [candidates[index] for index in sorted(candidates)]
        if bestmove and bestmove not in ordered:
            ordered.insert(0, bestmove)
        if not ordered:
            raise RuntimeError("Pikafish 没有返回可用着法")
        if normalized == "hard":
            return ordered[0]
        if normalized == "normal":
            pool = ordered[:3]
            weights = [0.68, 0.23, 0.09][: len(pool)]
            return random.choices(pool, weights=weights, k=1)[0]
        pool = ordered[2:8] or ordered
        return random.choice(pool)

    async def install_latest(self) -> dict[str, object]:
        if not self.allow_download:
            raise PermissionError("插件配置已禁止从管理台下载象棋引擎")
        if self.configured_path and Path(self.configured_path).expanduser().is_file():
            raise ValueError(
                "当前使用插件配置中指定的 Pikafish；请先清空引擎路径再安装托管版本"
            )
        async with self._install_lock:
            release = await self._latest_release()
            version = str(release.get("tag_name") or "").strip()
            assets = release.get("assets")
            seven_z_assets = (
                [
                    item
                    for item in assets
                    if isinstance(item, dict)
                    and str(item.get("name") or "").lower().endswith(".7z")
                ]
                if isinstance(assets, list)
                else []
            )
            asset = next(
                (
                    item
                    for item in seven_z_assets
                    if str(item.get("name") or "").lower().startswith("pikafish")
                ),
                seven_z_assets[0] if seven_z_assets else None,
            )
            if not version or not asset:
                raise RuntimeError("Pikafish 最新发行信息不完整")
            url = str(asset.get("browser_download_url") or "")
            digest = str(asset.get("digest") or "")
            if not url or not digest.startswith("sha256:"):
                raise RuntimeError("Pikafish 发行资产缺少下载地址或 SHA-256 摘要")
            # Fail fast on unsupported OS/arch before downloading the 50+ MB archive.
            self._archive_binary_candidates()
            self.install_root.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(
                prefix="pikafish-install-", dir=self.install_root.parent
            ) as temporary:
                temporary_root = Path(temporary)
                archive_path = temporary_root / "pikafish.7z"
                await self._download(url, archive_path)
                actual = await asyncio.to_thread(self._sha256, archive_path)
                expected = digest.removeprefix("sha256:").lower()
                if actual != expected:
                    raise RuntimeError("Pikafish 下载文件校验失败，已拒绝安装")
                extracted = temporary_root / "archive"
                binary_member, nnue_member, doc_members = await asyncio.to_thread(
                    self._extract_managed_files,
                    archive_path,
                    extracted,
                )
                staging = temporary_root / "managed"
                staging.mkdir()
                binary_name = "pikafish.exe" if os.name == "nt" else "pikafish"
                binary_source = self._resolve_extracted_path(extracted, binary_member)
                nnue_source = self._resolve_extracted_path(extracted, nnue_member)
                shutil.copy2(binary_source, staging / binary_name)
                shutil.copy2(nnue_source, staging / "pikafish.nnue")
                for doc_member, doc_target in doc_members:
                    doc_source = self._resolve_extracted_path(extracted, doc_member)
                    shutil.copy2(doc_source, staging / doc_target)
                if os.name != "nt":
                    (staging / binary_name).chmod(
                        (staging / binary_name).stat().st_mode | stat.S_IXUSR
                    )
                metadata = {
                    "version": version,
                    "binary": binary_name,
                    "member": binary_member,
                    "nnue_member": nnue_member,
                    "sha256": actual,
                    "asset": str(asset.get("name") or ""),
                    "source": url,
                }
                (staging / "install.json").write_text(
                    json.dumps(metadata, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                async with self._command_lock:
                    await self.close()
                    backup = self.install_root.with_name("pikafish.previous")
                    if backup.exists():
                        shutil.rmtree(backup)
                    had_previous = self.install_root.exists()
                    if had_previous:
                        self.install_root.rename(backup)
                    try:
                        staging.rename(self.install_root)
                    except Exception:
                        if (
                            had_previous
                            and backup.exists()
                            and not self.install_root.exists()
                        ):
                            backup.rename(self.install_root)
                        raise
                    try:
                        self.error = ""
                        self.version = version
                        await self.ensure_ready()
                    except Exception as exc:
                        await self.close()
                        if self.install_root.exists():
                            shutil.rmtree(self.install_root)
                        if backup.exists():
                            backup.rename(self.install_root)
                        self.version = ""
                        self.error = str(exc)
                        raise
                    else:
                        if backup.exists():
                            shutil.rmtree(backup)
            return self.status()

    async def _start(self, binary: Path) -> None:
        network = binary.parent / "pikafish.nnue"
        if not network.is_file():
            raise RuntimeError(f"Pikafish 神经网络文件不存在：{network}")
        self.error = ""
        self._lines = asyncio.Queue()
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        command = [str(binary)]
        # On Windows, run POSIX-style Python UCI fixture scripts via active interpreter
        # while leaving compiled Pikafish engine binaries untouched.
        if os.name == "nt":
            try:
                header = binary.read_bytes()[:128]
            except OSError:
                header = b""
            if header.startswith(b"#!") and b"python" in header.lower():
                command = [sys.executable, str(binary)]
        try:
            self._process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(binary.parent),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                creationflags=creationflags,
            )
        except OSError as exc:
            raise RuntimeError(f"无法启动 Pikafish：{exc}") from exc
        self._reader_task = asyncio.create_task(self._read_output())
        try:
            lines = await self._run_until("uci", "uciok", timeout=8)
            identity = next((line for line in lines if line.startswith("id name ")), "")
            parsed_identity = identity.removeprefix("id name ").strip()
            if parsed_identity:
                self.version = parsed_identity
            await self._write("setoption name Threads value 1")
            await self._write("setoption name Hash value 64")
            await self._run_until("isready", "readyok", timeout=8)
        except Exception:
            await self._stop_process()
            raise

    async def _stop_process(self) -> None:
        process, reader = self._process, self._reader_task
        self._process = None
        self._reader_task = None
        if process is not None and process.returncode is None:
            try:
                if process.stdin is not None:
                    process.stdin.write(b"quit\n")
                    await process.stdin.drain()
                await asyncio.wait_for(process.wait(), timeout=3)
            except (BrokenPipeError, ConnectionError, asyncio.TimeoutError):
                if process.returncode is None:
                    process.kill()
                    await process.wait()
        if reader is not None and not reader.done():
            reader.cancel()
            await asyncio.gather(reader, return_exceptions=True)

    async def _position(self, moves: list[str]) -> None:
        suffix = f" moves {' '.join(moves)}" if moves else ""
        await self._write(f"position startpos{suffix}")

    async def _run_until(
        self, command: str, terminator: str, *, timeout: float
    ) -> list[str]:
        await self._write(command)
        lines: list[str] = []
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise RuntimeError(f"Pikafish 命令超时：{command}")
            line = await asyncio.wait_for(self._lines.get(), timeout=remaining)
            if line is None:
                raise RuntimeError(self.error or "Pikafish 进程已退出")
            lines.append(line)
            if line.startswith(terminator) or line == terminator:
                return lines

    async def _write(self, command: str) -> None:
        process = self._process
        if process is None or process.returncode is not None or process.stdin is None:
            raise RuntimeError(self.error or "Pikafish 尚未运行")
        process.stdin.write((command + "\n").encode("ascii"))
        await process.stdin.drain()

    async def _read_output(self) -> None:
        process = self._process
        if process is None or process.stdout is None:
            return
        try:
            while raw := await process.stdout.readline():
                await self._lines.put(raw.decode("utf-8", errors="replace").strip())
            await process.wait()
            if self._process is process:
                self.error = f"Pikafish 已退出（代码 {process.returncode}）"
                await self._lines.put(None)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.error = f"读取 Pikafish 输出失败：{exc}"
            await self._lines.put(None)

    async def _latest_release(self) -> dict[str, Any]:
        timeout = aiohttp.ClientTimeout(total=30)
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "AstrBot-GameCompanion",
        }
        proxy = self._effective_proxy()
        try:
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(PIKAFISH_RELEASE_API, proxy=proxy) as response:
                    if response.status != 200:
                        raise RuntimeError(
                            f"读取 Pikafish 发行信息失败：HTTP {response.status}"
                        )
                    payload = await response.json()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
            raise RuntimeError(f"读取 Pikafish 发行信息失败：{exc}") from exc
        if not isinstance(payload, dict):
            raise RuntimeError("Pikafish 发行信息格式无效")
        return payload

    async def _download(self, url: str, target: Path) -> None:
        timeout = aiohttp.ClientTimeout(total=600, sock_connect=30, sock_read=60)
        proxy = self._effective_proxy()
        headers = {"User-Agent": "AstrBot-GameCompanion"}
        size = 0
        try:
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(url, proxy=proxy, allow_redirects=True) as response:
                    if response.status != 200:
                        raise RuntimeError(f"下载 Pikafish 失败：HTTP {response.status}")
                    with target.open("wb") as stream:
                        async for chunk in response.content.iter_chunked(1024 * 1024):
                            size += len(chunk)
                            if size > 160 * 1024 * 1024:
                                raise RuntimeError("Pikafish 下载文件超过安全大小限制")
                            stream.write(chunk)
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise RuntimeError(f"下载 Pikafish 失败：{exc}") from exc
        if size < 1024 * 1024:
            raise RuntimeError("Pikafish 下载文件异常过小")

    @staticmethod
    def _platform_key() -> tuple[str, str]:
        return platform.system().lower(), platform.machine().lower()

    def _archive_binary_candidates(self) -> tuple[str, ...]:
        """Return ordered binary member candidates (universal 2026+ first, legacy fallback second)."""
        system, machine = self._platform_key()
        if system == "linux" and machine in {"x86_64", "amd64"}:
            flags = self._cpu_flags()
            if "avx2" in flags:
                return (
                    "Pikafish-Linux-x86-64-universal",
                    "Linux/pikafish-avx2",
                    "Linux/pikafish-sse41-popcnt",
                    "Linux/pikafish-x86-64",
                )
            return (
                "Pikafish-Linux-x86-64-universal",
                "Linux/pikafish-sse41-popcnt",
                "Linux/pikafish-x86-64",
            )
        if system == "linux" and machine in {"arm64", "aarch64"}:
            return (
                "Pikafish-Linux-arm64-universal",
                "Pikafish-Linux-aarch64-universal",
                "Pikafish-Linux-armv8-universal",
                "Linux/pikafish-armv8",
                "Linux/pikafish-arm64",
            )
        if system == "windows" and machine in {"x86_64", "amd64"}:
            return (
                "Pikafish-Windows-x86-64-universal.exe",
                "Windows/pikafish-avx2.exe",
                "Windows/pikafish-sse41-popcnt.exe",
                "Windows/pikafish-x86-64.exe",
            )
        if system == "darwin" and machine in {"arm64", "aarch64"}:
            return (
                "Pikafish-MacOS-universal",
                "MacOS/pikafish-apple-silicon",
            )
        if system == "darwin" and machine in {"x86_64", "amd64"}:
            return (
                "Pikafish-MacOS-universal",
                "MacOS/pikafish-avx2",
                "MacOS/pikafish-sse41-popcnt",
                "MacOS/pikafish-x86-64",
            )
        raise RuntimeError(
            f"当前平台暂无 Pikafish 自动安装包：{platform.system()} {platform.machine()}"
        )

    def _archive_binary_member(self) -> str:
        """Return the highest-priority archive binary member for the current platform."""
        return self._archive_binary_candidates()[0]

    def _platform_label(self) -> str:
        system, machine = self._platform_key()
        if system == "windows" and machine in {"x86_64", "amd64"}:
            return "Windows x86_64 (universal)"
        if system == "linux" and machine in {"x86_64", "amd64"}:
            return "Linux x86_64 (universal)"
        if system == "linux" and machine in {"arm64", "aarch64"}:
            return "Linux arm64 (universal)"
        if system == "darwin" and machine in {"arm64", "aarch64", "x86_64", "amd64"}:
            return "macOS universal"
        return f"{platform.system()} {platform.machine()}"

    @staticmethod
    def _is_safe_archive_member(name: str) -> bool:
        raw = str(name or "")
        if not raw or "\x00" in raw or raw.endswith(("/", "\\")):
            return False
        normalized = raw.replace("\\", "/")
        if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
            return False
        parts = normalized.split("/")
        return all(part not in {"", ".", ".."} for part in parts)

    @staticmethod
    def _has_conflicting_os_token(norm_lower: str, system: str) -> bool:
        os_tokens: dict[str, tuple[str, ...]] = {
            "linux": ("windows", "win64", "win32", "macos", "darwin", "osx", "android"),
            "windows": ("linux", "macos", "darwin", "osx", "android"),
            "darwin": ("linux", "windows", "win64", "win32", "android"),
        }
        return any(token in norm_lower for token in os_tokens.get(system, ()))

    def _match_binary_fallback(
        self,
        safe_entries: list[tuple[str, str, str, str, int]],
        system: str,
        machine: str,
    ) -> str | None:
        has_avx2 = "avx2" in self._cpu_flags() if system == "linux" else True
        scored: list[tuple[int, int, str, str]] = []
        for raw, _norm, norm_lower, base_lower, depth in safe_entries:
            first_dir = norm_lower.split("/", 1)[0] if "/" in norm_lower else ""
            if first_dir in {"wiki", "docs", "doc"}:
                continue
            if "pikafish" not in base_lower:
                continue
            if any(base_lower.endswith(suffix) for suffix in _NON_BINARY_SUFFIXES):
                continue
            if self._has_conflicting_os_token(norm_lower, system):
                continue

            if system == "windows" and machine in {"x86_64", "amd64"}:
                if not base_lower.endswith(".exe"):
                    continue
                if any(
                    tok in norm_lower
                    for tok in (
                        "arm64",
                        "aarch64",
                        "armv8",
                        "armv7",
                        "apple-silicon",
                        "i386",
                        "i686",
                        "32bit",
                        "x86-32",
                    )
                ):
                    continue
                score = 0
                if "universal" in base_lower:
                    score += 30
                if "win" in norm_lower:
                    score += 10
                if any(t in norm_lower for t in ("x86-64", "x86_64", "x64", "amd64")):
                    score += 10
                if "avx2" in base_lower:
                    score += 6
                elif "sse41" in base_lower:
                    score += 4
                scored.append((score, -depth, norm_lower, raw))
            elif system == "linux" and machine in {"x86_64", "amd64"}:
                if base_lower.endswith(".exe") or "linux" not in norm_lower:
                    continue
                if any(
                    tok in norm_lower
                    for tok in (
                        "arm64",
                        "aarch64",
                        "armv8",
                        "armv7",
                        "apple-silicon",
                        "i386",
                        "i686",
                        "32bit",
                        "x86-32",
                    )
                ):
                    continue
                if not has_avx2 and any(
                    tok in base_lower for tok in ("avx2", "avx512", "bmi2", "vnni")
                ):
                    continue
                score = 0
                if "universal" in base_lower:
                    score += 30
                if any(t in norm_lower for t in ("x86-64", "x86_64", "x64", "amd64")):
                    score += 10
                if "avx2" in base_lower and has_avx2:
                    score += 6
                elif "sse41" in base_lower:
                    score += 4
                scored.append((score, -depth, norm_lower, raw))
            elif system == "linux" and machine in {"arm64", "aarch64"}:
                if base_lower.endswith(".exe") or "linux" not in norm_lower:
                    continue
                if not any(tok in norm_lower for tok in ("arm64", "aarch64", "armv8")):
                    continue
                if any(tok in norm_lower for tok in ("x86", "amd64", "avx", "sse")):
                    continue
                score = 30 if "universal" in base_lower else 10
                scored.append((score, -depth, norm_lower, raw))
            elif system == "darwin" and machine in {"arm64", "aarch64", "x86_64", "amd64"}:
                if base_lower.endswith(".exe"):
                    continue
                if not any(
                    tok in norm_lower for tok in ("macos", "darwin", "osx", "apple-silicon")
                ):
                    continue
                if machine in {"arm64", "aarch64"} and any(
                    tok in norm_lower for tok in ("x86", "amd64", "avx", "sse")
                ):
                    continue
                if machine in {"x86_64", "amd64"} and any(
                    tok in norm_lower for tok in ("apple-silicon", "arm64", "aarch64", "armv8")
                ):
                    continue
                score = 30 if "universal" in base_lower else 10
                scored.append((score, -depth, norm_lower, raw))

        if not scored:
            return None
        scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
        return scored[0][3]

    def _select_archive_members(
        self, names: list[str]
    ) -> tuple[str, str, list[tuple[str, str]]]:
        """Resolve (binary_member, nnue_member, [(doc_member, target_name)]) from archive entries."""
        candidates = self._archive_binary_candidates()
        system, machine = self._platform_key()

        safe_entries: list[tuple[str, str, str, str, int]] = []
        for raw in names:
            if not self._is_safe_archive_member(raw):
                continue
            norm = raw.replace("\\", "/")
            norm_lower = norm.lower()
            base_lower = norm_lower.rsplit("/", 1)[-1]
            depth = norm.count("/")
            safe_entries.append((raw, norm, norm_lower, base_lower, depth))

        # 1) Select platform binary: exact path -> case-insensitive path -> nested basename -> pattern fallback
        binary_member: str | None = None
        for candidate in candidates:
            for raw, norm, _norm_lower, _base_lower, _depth in safe_entries:
                if norm == candidate:
                    binary_member = raw
                    break
            if binary_member is not None:
                break
            cand_lower = candidate.lower()
            for raw, _norm, norm_lower, _base_lower, _depth in safe_entries:
                if norm_lower == cand_lower:
                    binary_member = raw
                    break
            if binary_member is not None:
                break

        if binary_member is None:
            for candidate in candidates:
                cand_lower = candidate.lower()
                cand_base = cand_lower.rsplit("/", 1)[-1]
                cand_dir = cand_lower.rsplit("/", 1)[0] if "/" in cand_lower else ""
                nested_matches = [
                    (depth, norm_lower, raw)
                    for raw, _norm, norm_lower, base_lower, depth in safe_entries
                    if base_lower == cand_base
                    and (
                        not cand_dir
                        or f"/{cand_dir}/" in f"/{norm_lower}"
                        or not self._has_conflicting_os_token(norm_lower, system)
                    )
                ]
                if nested_matches:
                    nested_matches.sort(key=lambda item: (item[0], item[1]))
                    binary_member = nested_matches[0][2]
                    break

        if binary_member is None:
            binary_member = self._match_binary_fallback(safe_entries, system, machine)

        if binary_member is None:
            preferred = " / ".join(candidates[:3])
            raise RuntimeError(
                f"Pikafish 安装包缺少当前平台（{self._platform_label()}）的可用引擎文件（期望 {preferred}）"
            )

        # 2) Select NNUE network file: root pikafish.nnue -> nested pikafish.nnue -> unique *.nnue
        nnue_member: str | None = None
        exact_nnue = [
            (depth, norm_lower, raw)
            for raw, _norm, norm_lower, base_lower, depth in safe_entries
            if base_lower == "pikafish.nnue"
        ]
        if exact_nnue:
            exact_nnue.sort(key=lambda item: (item[0], item[1]))
            nnue_member = exact_nnue[0][2]
        else:
            all_nnue = [
                (depth, norm_lower, raw, base_lower)
                for raw, _norm, norm_lower, base_lower, depth in safe_entries
                if base_lower.endswith(".nnue")
            ]
            if len(all_nnue) == 1:
                nnue_member = all_nnue[0][2]
            elif len(all_nnue) > 1:
                named_nnue = [item for item in all_nnue if "pikafish" in item[3]]
                if len(named_nnue) == 1:
                    nnue_member = named_nnue[0][2]

        if nnue_member is None:
            raise RuntimeError("Pikafish 安装包缺少必要文件：pikafish.nnue")

        # 3) Select optional license/attribution docs
        doc_members: list[tuple[str, str]] = []
        for doc_name in OPTIONAL_DOC_NAMES:
            doc_lower = doc_name.lower()
            matches = [
                (depth, norm_lower, raw)
                for raw, _norm, norm_lower, base_lower, depth in safe_entries
                if base_lower == doc_lower
            ]
            if matches:
                matches.sort(key=lambda item: (item[0], item[1]))
                doc_members.append((matches[0][2], doc_name))

        return binary_member, nnue_member, doc_members

    @staticmethod
    def _resolve_extracted_path(target: Path, member: str) -> Path:
        normalized = str(member or "").replace("\\", "/")
        parts = [part for part in normalized.split("/") if part]
        candidate = target.joinpath(*parts)
        if candidate.is_symlink():
            raise RuntimeError(f"Pikafish 安装包包含不安全的符号链接：{member}")
        resolved_target = target.resolve()
        resolved_candidate = candidate.resolve()
        if not resolved_candidate.is_relative_to(resolved_target):
            raise RuntimeError(f"Pikafish 安装包包含越界路径：{member}")
        if not resolved_candidate.is_file():
            raise RuntimeError(f"Pikafish 安装包解压后缺少文件：{member}")
        return resolved_candidate

    def _extract_managed_files(
        self, archive_path: Path, target: Path
    ) -> tuple[str, str, list[tuple[str, str]]]:
        try:
            import py7zr
        except ImportError as exc:
            raise RuntimeError("缺少 py7zr，无法解压 Pikafish 安装包") from exc
        target.mkdir(parents=True, exist_ok=True)
        with py7zr.SevenZipFile(archive_path, mode="r") as archive:
            entries = archive.list()
            file_names = [item.filename for item in entries if not item.is_directory]
            binary_member, nnue_member, doc_members = self._select_archive_members(
                file_names
            )
            wanted = [
                binary_member,
                nnue_member,
                *(doc_member for doc_member, _target_name in doc_members),
            ]
            archive.extract(path=target, targets=wanted)
        return binary_member, nnue_member, doc_members

    def _install_metadata(self) -> dict[str, Any]:
        path = self.install_root / "install.json"
        if not path.is_file():
            return {}
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return payload if isinstance(payload, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _effective_proxy(self) -> str | None:
        return (
            self.download_proxy
            or os.environ.get("HTTPS_PROXY")
            or os.environ.get("https_proxy")
            or os.environ.get("HTTP_PROXY")
            or os.environ.get("http_proxy")
            or None
        )

    @staticmethod
    def _cpu_flags() -> set[str]:
        try:
            content = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return set()
        for line in content.splitlines():
            if line.lower().startswith("flags") and ":" in line:
                return set(line.split(":", 1)[1].strip().lower().split())
        return set()

    @staticmethod
    def _validate_history(moves: list[str]) -> None:
        if any(not MOVE_PATTERN.fullmatch(move) for move in moves):
            raise ValueError("象棋着法历史包含无效 ICCS 坐标")

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _extract_archive(
        archive_path: Path, target: Path, members: list[str]
    ) -> None:
        try:
            import py7zr
        except ImportError as exc:
            raise RuntimeError("缺少 py7zr，无法解压 Pikafish 安装包") from exc
        target.mkdir(parents=True, exist_ok=True)
        with py7zr.SevenZipFile(archive_path, mode="r") as archive:
            names = set(archive.getnames())
            missing = [member for member in members[:2] if member not in names]
            if missing:
                raise RuntimeError("Pikafish 安装包缺少必要文件：" + "、".join(missing))
            archive.extract(path=target, targets=[member for member in members if member in names])
