from __future__ import annotations

import math
import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty

FakeArtistPhase = Literal["drawing", "voting", "fake_guess", "finished"]
FakeArtistRole = Literal["real", "fake"]
FakeArtistWinner = Literal["real", "fake"]

MIN_PLAYERS = 3
MAX_PLAYERS = 6
DEFAULT_PLAYERS = 4
DEFAULT_DRAW_ROUNDS = 2
MIN_DRAW_ROUNDS = 1
MAX_DRAW_ROUNDS = 3

MIN_POINTS_PER_STROKE = 2
MAX_POINTS_PER_STROKE = 240
MIN_STROKE_LENGTH = 0.005
MIN_STROKE_WIDTH = 1.0
MAX_STROKE_WIDTH = 16.0
DEFAULT_STROKE_WIDTH = 4.0
MAX_EVENTS = 80
MAX_GUESS_CHARS = 32

PLAYER_INK_COLORS: tuple[tuple[str, str], ...] = (
    ("#e11d48", "绯红"),
    ("#2563eb", "钴蓝"),
    ("#059669", "翠绿"),
    ("#d97706", "琥珀"),
    ("#7c3aed", "星紫"),
    ("#0891b2", "青碧"),
)

CATEGORIES: tuple[str, ...] = (
    "动物",
    "食物",
    "交通",
    "星际",
    "日常",
    "自然",
    "奇幻",
    "建筑",
)

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_NORM_WORD_RE = re.compile(r"[\s\W_]+")


def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _sanitize_text(raw: Any, *, max_len: int = 32) -> str:
    text = _CTRL_RE.sub("", str(raw or ""))
    text = " ".join(text.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())
    return text[:max_len]


def _norm_word(text: str) -> str:
    return _NORM_WORD_RE.sub("", str(text or "").strip().lower())


# ======================================================================
# Procedural Normalized Vector Stroke Builders ([0.04, 0.96] canvas space)
# ======================================================================

Point = tuple[float, float]
Stroke = tuple[Point, ...]


def _pt(x: float, y: float) -> Point:
    return (round(_clamp(x, 0.04, 0.96), 3), round(_clamp(y, 0.04, 0.96), 3))


def _line(x0: float, y0: float, x1: float, y1: float, steps: int = 6) -> Stroke:
    n = max(2, steps)
    return tuple(
        _pt(x0 + (x1 - x0) * (i / (n - 1)), y0 + (y1 - y0) * (i / (n - 1)))
        for i in range(n)
    )


def _poly(*pts: tuple[float, float]) -> Stroke:
    return tuple(_pt(x, y) for x, y in pts)


def _rect(x: float, y: float, w: float, h: float) -> Stroke:
    return _poly((x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y))


def _arc(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    start_deg: float,
    end_deg: float,
    steps: int = 12,
    rot_deg: float = 0.0,
) -> Stroke:
    n = max(3, steps)
    rad_rot = math.radians(rot_deg)
    cos_r = math.cos(rad_rot)
    sin_r = math.sin(rad_rot)
    out: list[Point] = []
    for i in range(n):
        ang = math.radians(start_deg + (end_deg - start_deg) * (i / (n - 1)))
        lx = rx * math.cos(ang)
        ly = ry * math.sin(ang)
        gx = cx + lx * cos_r - ly * sin_r
        gy = cy + lx * sin_r + ly * cos_r
        out.append(_pt(gx, gy))
    return tuple(out)


def _ellipse(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    steps: int = 16,
    rot_deg: float = 0.0,
) -> Stroke:
    return _arc(cx, cy, rx, ry, 0.0, 360.0, steps=steps, rot_deg=rot_deg)


def _bezier(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    steps: int = 10,
) -> Stroke:
    n = max(3, steps)
    out: list[Point] = []
    for i in range(n):
        t = i / (n - 1)
        u = 1.0 - t
        x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
        out.append(_pt(x, y))
    return tuple(out)


def _cubic(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    steps: int = 12,
) -> Stroke:
    n = max(4, steps)
    out: list[Point] = []
    for i in range(n):
        t = i / (n - 1)
        u = 1.0 - t
        x = (
            u**3 * p0[0]
            + 3 * u**2 * t * p1[0]
            + 3 * u * t**2 * p2[0]
            + t**3 * p3[0]
        )
        y = (
            u**3 * p0[1]
            + 3 * u**2 * t * p1[1]
            + 3 * u * t**2 * p2[1]
            + t**3 * p3[1]
        )
        out.append(_pt(x, y))
    return tuple(out)


def _wave(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    amp: float,
    cycles: float = 2.0,
    steps: int = 14,
) -> Stroke:
    n = max(4, steps)
    dx = x1 - x0
    dy = y1 - y0
    length = math.hypot(dx, dy) or 1.0
    nx = -dy / length
    ny = dx / length
    out: list[Point] = []
    for i in range(n):
        t = i / (n - 1)
        offset = math.sin(t * cycles * 2.0 * math.pi) * amp
        out.append(_pt(x0 + dx * t + nx * offset, y0 + dy * t + ny * offset))
    return tuple(out)


def _star(
    cx: float,
    cy: float,
    r_outer: float,
    r_inner: float,
    points: int = 5,
    start_deg: float = -90.0,
) -> Stroke:
    out: list[Point] = []
    total = points * 2
    for i in range(total + 1):
        r = r_outer if i % 2 == 0 else r_inner
        ang = math.radians(start_deg + i * (360.0 / total))
        out.append(_pt(cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return tuple(out)


def _spiral(
    cx: float,
    cy: float,
    r_start: float,
    r_end: float,
    turns: float = 2.0,
    steps: int = 20,
) -> Stroke:
    n = max(6, steps)
    out: list[Point] = []
    for i in range(n):
        t = i / (n - 1)
        r = r_start + (r_end - r_start) * t
        ang = t * turns * 2.0 * math.pi
        out.append(_pt(cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return tuple(out)


@dataclass(frozen=True, slots=True)
class PromptEntry:
    """One drawable Fake Artist prompt with 5-8 clean normalized vector stroke guides."""

    prompt_id: str
    category: str
    word: str
    stroke_guides: tuple[Stroke, ...]


# ======================================================================
# 88 Curated Drawable Prompts across 8 Categories (11 per Category)
# Each prompt provides 5-8 recognizable procedural vector stroke guides.
# ======================================================================


def _build_prompt_library() -> tuple[PromptEntry, ...]:
    raw: list[tuple[str, str, tuple[Stroke, ...]]] = [
        # ---------------- 1. 动物 (11) ----------------
        (
            "动物",
            "长颈鹿",
            (
                _poly((0.36, 0.56), (0.39, 0.22), (0.45, 0.22), (0.46, 0.54)),  # long neck
                _ellipse(0.41, 0.19, 0.08, 0.05),  # head
                _poly((0.37, 0.14), (0.36, 0.09), (0.43, 0.14), (0.45, 0.09)),  # horns
                _ellipse(0.57, 0.59, 0.18, 0.10),  # body
                _poly((0.44, 0.67), (0.42, 0.90), (0.48, 0.68), (0.49, 0.90)),  # front legs
                _poly((0.66, 0.68), (0.65, 0.90), (0.72, 0.66), (0.74, 0.90)),  # back legs
                _bezier((0.75, 0.58), (0.83, 0.62), (0.82, 0.72)),  # tail
            ),
        ),
        (
            "动物",
            "企鹅",
            (
                _ellipse(0.50, 0.56, 0.21, 0.30),  # outer body
                _ellipse(0.50, 0.60, 0.13, 0.21),  # white belly
                _ellipse(0.50, 0.27, 0.14, 0.12),  # head
                _poly((0.46, 0.29), (0.50, 0.35), (0.54, 0.29), (0.46, 0.29)),  # beak
                _bezier((0.30, 0.44), (0.18, 0.56), (0.27, 0.68)),  # left flipper
                _bezier((0.70, 0.44), (0.82, 0.56), (0.73, 0.68)),  # right flipper
                _poly((0.38, 0.86), (0.46, 0.86), (0.54, 0.86), (0.62, 0.86)),  # feet
            ),
        ),
        (
            "动物",
            "章鱼",
            (
                _arc(0.50, 0.36, 0.22, 0.22, 165, 375),  # dome head
                _ellipse(0.42, 0.36, 0.04, 0.04),  # left eye
                _ellipse(0.58, 0.36, 0.04, 0.04),  # right eye
                _wave(0.32, 0.50, 0.14, 0.82, 0.05, cycles=1.5),  # tentacle 1
                _wave(0.43, 0.54, 0.34, 0.88, 0.04, cycles=1.5),  # tentacle 2
                _wave(0.57, 0.54, 0.66, 0.88, 0.04, cycles=1.5),  # tentacle 3
                _wave(0.68, 0.50, 0.86, 0.82, 0.05, cycles=1.5),  # tentacle 4
            ),
        ),
        (
            "动物",
            "蝴蝶",
            (
                _ellipse(0.50, 0.52, 0.035, 0.22),  # body
                _bezier((0.49, 0.30), (0.42, 0.16), (0.37, 0.15)),  # left antenna
                _bezier((0.51, 0.30), (0.58, 0.16), (0.63, 0.15)),  # right antenna
                _cubic((0.47, 0.44), (0.20, 0.16), (0.12, 0.46), (0.46, 0.55)),  # upper-left wing
                _cubic((0.53, 0.44), (0.80, 0.16), (0.88, 0.46), (0.54, 0.55)),  # upper-right wing
                _cubic((0.46, 0.56), (0.18, 0.62), (0.26, 0.86), (0.48, 0.70)),  # lower-left wing
                _cubic((0.54, 0.56), (0.82, 0.62), (0.74, 0.86), (0.52, 0.70)),  # lower-right wing
            ),
        ),
        (
            "动物",
            "乌龟",
            (
                _arc(0.48, 0.62, 0.26, 0.22, 180, 360),  # shell dome
                _line(0.22, 0.62, 0.74, 0.62),  # shell base
                _poly((0.36, 0.44), (0.48, 0.52), (0.60, 0.44)),  # shell pattern
                _ellipse(0.81, 0.54, 0.09, 0.06),  # head
                _poly((0.30, 0.62), (0.28, 0.77), (0.37, 0.77), (0.39, 0.62)),  # rear leg
                _poly((0.60, 0.62), (0.60, 0.77), (0.69, 0.77), (0.68, 0.62)),  # front leg
                _poly((0.22, 0.61), (0.13, 0.66), (0.21, 0.66)),  # tail
            ),
        ),
        (
            "动物",
            "鲸鱼",
            (
                _cubic((0.16, 0.60), (0.20, 0.28), (0.64, 0.30), (0.74, 0.58)),  # arched back
                _bezier((0.16, 0.60), (0.42, 0.74), (0.74, 0.58)),  # belly
                _poly((0.74, 0.58), (0.86, 0.44), (0.82, 0.58), (0.89, 0.68), (0.74, 0.60)),  # tail fluke
                _bezier((0.38, 0.34), (0.34, 0.16), (0.24, 0.18)),  # water spout left
                _bezier((0.40, 0.34), (0.44, 0.16), (0.54, 0.18)),  # water spout right
                _wave(0.10, 0.78, 0.90, 0.78, 0.03, cycles=3.0),  # ocean wave
            ),
        ),
        (
            "动物",
            "孔雀",
            (
                _arc(0.50, 0.60, 0.38, 0.36, 185, 355),  # tail fan arc
                _poly((0.50, 0.62), (0.22, 0.36), (0.50, 0.62), (0.50, 0.24), (0.50, 0.62), (0.78, 0.36)),  # feather rays
                _ellipse(0.32, 0.36, 0.04, 0.05),  # left feather eye
                _ellipse(0.50, 0.30, 0.04, 0.05),  # center feather eye
                _ellipse(0.68, 0.36, 0.04, 0.05),  # right feather eye
                _ellipse(0.50, 0.66, 0.09, 0.14),  # peacock body
                _bezier((0.50, 0.54), (0.50, 0.40), (0.54, 0.38)),  # neck & head
            ),
        ),
        (
            "动物",
            "刺猬",
            (
                _arc(0.54, 0.62, 0.28, 0.22, 180, 360),  # spiny dome
                _poly((0.28, 0.56), (0.24, 0.46), (0.36, 0.48), (0.39, 0.36), (0.48, 0.42), (0.56, 0.34), (0.62, 0.42), (0.72, 0.38), (0.76, 0.52)),  # spines zigzag
                _poly((0.28, 0.62), (0.14, 0.66), (0.28, 0.72)),  # pointed snout
                _line(0.28, 0.72, 0.80, 0.72),  # underside
                _ellipse(0.24, 0.64, 0.02, 0.02),  # eye
                _poly((0.38, 0.72), (0.38, 0.80), (0.64, 0.72), (0.64, 0.80)),  # paws
            ),
        ),
        (
            "动物",
            "猫头鹰",
            (
                _ellipse(0.50, 0.56, 0.22, 0.28),  # round body
                _poly((0.32, 0.34), (0.28, 0.20), (0.42, 0.30), (0.58, 0.30), (0.72, 0.20), (0.68, 0.34)),  # ear tufts
                _ellipse(0.41, 0.44, 0.08, 0.08),  # left big eye
                _ellipse(0.59, 0.44, 0.08, 0.08),  # right big eye
                _poly((0.47, 0.50), (0.50, 0.57), (0.53, 0.50), (0.47, 0.50)),  # beak
                _arc(0.32, 0.62, 0.08, 0.14, 90, 270),  # left wing
                _line(0.18, 0.84, 0.82, 0.84),  # tree branch
            ),
        ),
        (
            "动物",
            "螃蟹",
            (
                _ellipse(0.50, 0.58, 0.24, 0.15),  # crab shell
                _poly((0.34, 0.46), (0.22, 0.32), (0.16, 0.22), (0.24, 0.26), (0.28, 0.18), (0.32, 0.34)),  # left claw
                _poly((0.66, 0.46), (0.78, 0.32), (0.84, 0.22), (0.76, 0.26), (0.72, 0.18), (0.68, 0.34)),  # right claw
                _poly((0.42, 0.44), (0.40, 0.35), (0.58, 0.44), (0.60, 0.35)),  # eye stalks
                _poly((0.28, 0.60), (0.14, 0.66), (0.12, 0.78)),  # left leg
                _poly((0.72, 0.60), (0.86, 0.66), (0.88, 0.78)),  # right leg
            ),
        ),
        (
            "动物",
            "蜗牛",
            (
                _spiral(0.56, 0.50, 0.02, 0.22, turns=2.3, steps=24),  # spiral shell
                _bezier((0.18, 0.74), (0.48, 0.78), (0.82, 0.72)),  # flat foot
                _bezier((0.18, 0.74), (0.20, 0.54), (0.34, 0.56)),  # head rise
                _line(0.22, 0.56, 0.16, 0.40),  # antenna 1
                _line(0.28, 0.56, 0.26, 0.39),  # antenna 2
                _ellipse(0.56, 0.50, 0.22, 0.22),  # outer shell ring
            ),
        ),
        # ---------------- 2. 食物 (11) ----------------
        (
            "食物",
            "西瓜",
            (
                _arc(0.50, 0.44, 0.36, 0.34, 0, 180),  # outer rind
                _arc(0.50, 0.44, 0.31, 0.29, 0, 180),  # inner rind
                _line(0.14, 0.44, 0.86, 0.44),  # cut top edge
                _line(0.36, 0.54, 0.34, 0.60),  # seed 1
                _line(0.50, 0.58, 0.50, 0.65),  # seed 2
                _line(0.64, 0.54, 0.66, 0.60),  # seed 3
            ),
        ),
        (
            "食物",
            "珍珠奶茶",
            (
                _poly((0.30, 0.32), (0.36, 0.86), (0.64, 0.86), (0.70, 0.32)),  # cup body
                _ellipse(0.50, 0.32, 0.21, 0.05),  # cup lid
                _poly((0.52, 0.32), (0.58, 0.10), (0.64, 0.11), (0.57, 0.32)),  # wide boba straw
                _wave(0.33, 0.50, 0.67, 0.50, 0.02, cycles=2.0),  # tea level
                _ellipse(0.42, 0.78, 0.035, 0.035),  # pearl 1
                _ellipse(0.51, 0.80, 0.035, 0.035),  # pearl 2
                _ellipse(0.59, 0.77, 0.035, 0.035),  # pearl 3
            ),
        ),
        (
            "食物",
            "披萨",
            (
                _poly((0.50, 0.14), (0.20, 0.78), (0.80, 0.78), (0.50, 0.14)),  # triangular slice
                _arc(0.50, 0.72, 0.31, 0.10, 0, 180),  # curved crust
                _ellipse(0.46, 0.46, 0.055, 0.055),  # pepperoni 1
                _ellipse(0.58, 0.58, 0.055, 0.055),  # pepperoni 2
                _ellipse(0.38, 0.65, 0.055, 0.055),  # pepperoni 3
                _wave(0.34, 0.40, 0.62, 0.44, 0.02, cycles=2.0),  # melted cheese
            ),
        ),
        (
            "食物",
            "冰激凌",
            (
                _poly((0.32, 0.46), (0.50, 0.90), (0.68, 0.46)),  # waffle cone
                _line(0.38, 0.56, 0.58, 0.70),  # waffle cross 1
                _line(0.62, 0.56, 0.42, 0.70),  # waffle cross 2
                _arc(0.50, 0.44, 0.20, 0.16, 175, 365),  # bottom scoop
                _arc(0.50, 0.28, 0.15, 0.13, 170, 370),  # top scoop
                _ellipse(0.50, 0.14, 0.04, 0.04),  # cherry on top
            ),
        ),
        (
            "食物",
            "汉堡",
            (
                _arc(0.50, 0.42, 0.32, 0.22, 180, 360),  # top bun dome
                _line(0.18, 0.42, 0.82, 0.42),  # top bun flat base
                _wave(0.16, 0.50, 0.84, 0.50, 0.03, cycles=4.0),  # lettuce leaf
                _rect(0.20, 0.56, 0.60, 0.10),  # patty
                _poly((0.24, 0.54), (0.44, 0.64), (0.66, 0.54)),  # melted cheese corner
                _arc(0.50, 0.68, 0.30, 0.12, 0, 180),  # bottom bun
            ),
        ),
        (
            "食物",
            "寿司",
            (
                _ellipse(0.50, 0.52, 0.30, 0.16),  # rice roll oval
                _rect(0.42, 0.36, 0.16, 0.32),  # nori seaweed wrap
                _arc(0.50, 0.46, 0.28, 0.11, 180, 360),  # salmon topping
                _line(0.26, 0.42, 0.40, 0.47),  # fish stripe 1
                _line(0.60, 0.42, 0.74, 0.47),  # fish stripe 2
                _line(0.14, 0.78, 0.86, 0.74),  # chopstick
            ),
        ),
        (
            "食物",
            "生日蛋糕",
            (
                _rect(0.22, 0.52, 0.56, 0.30),  # cake base
                _wave(0.22, 0.60, 0.78, 0.60, 0.03, cycles=3.5),  # cream drip
                _rect(0.32, 0.34, 0.36, 0.18),  # upper tier
                _line(0.42, 0.34, 0.42, 0.20),  # candle 1
                _line(0.50, 0.34, 0.50, 0.18),  # candle 2
                _line(0.58, 0.34, 0.58, 0.20),  # candle 3
                _ellipse(0.50, 0.13, 0.03, 0.05),  # center flame
            ),
        ),
        (
            "食物",
            "甜甜圈",
            (
                _ellipse(0.50, 0.50, 0.34, 0.34),  # outer ring
                _ellipse(0.50, 0.50, 0.12, 0.12),  # center hole
                _arc(0.50, 0.50, 0.25, 0.25, 195, 345),  # top icing arc
                _wave(0.22, 0.54, 0.78, 0.54, 0.04, cycles=3.0),  # icing drip
                _line(0.36, 0.30, 0.42, 0.34),  # sprinkle 1
                _line(0.58, 0.28, 0.64, 0.34),  # sprinkle 2
            ),
        ),
        (
            "食物",
            "菠萝",
            (
                _ellipse(0.50, 0.62, 0.22, 0.26),  # pineapple oval body
                _poly((0.50, 0.36), (0.36, 0.16), (0.46, 0.28), (0.50, 0.10), (0.54, 0.28), (0.64, 0.16), (0.50, 0.36)),  # crown leaves
                _line(0.34, 0.48, 0.66, 0.74),  # diagonal hatch 1
                _line(0.34, 0.74, 0.66, 0.48),  # diagonal hatch 2
                _line(0.30, 0.62, 0.56, 0.84),  # diagonal hatch 3
                _line(0.44, 0.40, 0.70, 0.62),  # diagonal hatch 4
            ),
        ),
        (
            "食物",
            "饺子",
            (
                _arc(0.50, 0.62, 0.34, 0.26, 180, 360),  # dumpling dome
                _bezier((0.16, 0.62), (0.50, 0.72), (0.84, 0.62)),  # curved base
                _wave(0.18, 0.56, 0.82, 0.56, 0.03, cycles=4.5),  # crimped pleats
                _line(0.38, 0.42, 0.42, 0.52),  # fold line 1
                _line(0.50, 0.38, 0.50, 0.50),  # fold line 2
                _line(0.62, 0.42, 0.58, 0.52),  # fold line 3
            ),
        ),
        (
            "食物",
            "拉面",
            (
                _arc(0.50, 0.52, 0.34, 0.30, 0, 180),  # ramen bowl
                _line(0.16, 0.52, 0.84, 0.52),  # bowl rim
                _rect(0.36, 0.82, 0.28, 0.06),  # bowl foot
                _wave(0.24, 0.46, 0.76, 0.46, 0.04, cycles=4.0),  # noodles
                _line(0.44, 0.20, 0.82, 0.32),  # chopstick 1
                _line(0.46, 0.28, 0.84, 0.38),  # chopstick 2
                _spiral(0.34, 0.44, 0.01, 0.06, turns=1.6, steps=12),  # narutomaki swirl
            ),
        ),
        # ---------------- 3. 交通 (11) ----------------
        (
            "交通",
            "帆船",
            (
                _poly((0.16, 0.66), (0.84, 0.66), (0.72, 0.82), (0.28, 0.82), (0.16, 0.66)),  # hull
                _line(0.50, 0.66, 0.50, 0.16),  # mast
                _poly((0.50, 0.18), (0.78, 0.58), (0.50, 0.58)),  # main sail
                _poly((0.46, 0.24), (0.24, 0.58), (0.46, 0.58)),  # jib sail
                _poly((0.50, 0.16), (0.62, 0.20), (0.50, 0.24)),  # pennant flag
                _wave(0.10, 0.86, 0.90, 0.86, 0.025, cycles=3.0),  # waves
            ),
        ),
        (
            "交通",
            "热气球",
            (
                _ellipse(0.50, 0.38, 0.26, 0.28),  # balloon envelope
                _bezier((0.50, 0.10), (0.36, 0.38), (0.44, 0.66)),  # left rib
                _bezier((0.50, 0.10), (0.64, 0.38), (0.56, 0.66)),  # right rib
                _line(0.42, 0.64, 0.44, 0.76),  # rope left
                _line(0.58, 0.64, 0.56, 0.76),  # rope right
                _rect(0.42, 0.76, 0.16, 0.12),  # wicker basket
            ),
        ),
        (
            "交通",
            "自行车",
            (
                _ellipse(0.26, 0.66, 0.16, 0.16),  # rear wheel
                _ellipse(0.74, 0.66, 0.16, 0.16),  # front wheel
                _poly((0.26, 0.66), (0.46, 0.44), (0.68, 0.44), (0.48, 0.66), (0.26, 0.66)),  # frame diamond
                _line(0.68, 0.44, 0.74, 0.66),  # front fork
                _poly((0.64, 0.34), (0.74, 0.34), (0.68, 0.44)),  # handlebars
                _line(0.40, 0.38, 0.50, 0.38),  # saddle
            ),
        ),
        (
            "交通",
            "潜艇",
            (
                _ellipse(0.50, 0.60, 0.34, 0.15),  # hull
                _poly((0.40, 0.45), (0.42, 0.32), (0.58, 0.32), (0.60, 0.45)),  # conning tower
                _poly((0.50, 0.32), (0.50, 0.18), (0.58, 0.18)),  # periscope
                _ellipse(0.36, 0.60, 0.05, 0.05),  # porthole 1
                _ellipse(0.50, 0.60, 0.05, 0.05),  # porthole 2
                _ellipse(0.64, 0.60, 0.05, 0.05),  # porthole 3
                _poly((0.84, 0.52), (0.90, 0.60), (0.84, 0.68)),  # propeller tail
            ),
        ),
        (
            "交通",
            "蒸汽火车",
            (
                _rect(0.20, 0.44, 0.40, 0.24),  # boiler
                _rect(0.58, 0.28, 0.24, 0.40),  # cab
                _poly((0.26, 0.44), (0.24, 0.26), (0.36, 0.26), (0.34, 0.44)),  # smokestack
                _ellipse(0.32, 0.74, 0.09, 0.09),  # wheel 1
                _ellipse(0.54, 0.74, 0.09, 0.09),  # wheel 2
                _ellipse(0.74, 0.74, 0.09, 0.09),  # wheel 3
                _arc(0.24, 0.18, 0.08, 0.06, 150, 380),  # steam puff
            ),
        ),
        (
            "交通",
            "直升机",
            (
                _ellipse(0.42, 0.54, 0.20, 0.14),  # cockpit cabin
                _line(0.62, 0.54, 0.88, 0.50),  # tail boom
                _line(0.88, 0.42, 0.88, 0.58),  # tail rotor
                _line(0.42, 0.40, 0.42, 0.28),  # rotor mast
                _line(0.14, 0.28, 0.72, 0.28),  # main rotor blade
                _poly((0.26, 0.76), (0.60, 0.76), (0.36, 0.68), (0.50, 0.68)),  # landing skids
            ),
        ),
        (
            "交通",
            "纸飞机",
            (
                _poly((0.14, 0.52), (0.86, 0.20), (0.48, 0.76), (0.14, 0.52)),  # main paper wings
                _line(0.86, 0.20, 0.38, 0.64),  # center crease
                _poly((0.38, 0.64), (0.42, 0.78), (0.52, 0.68)),  # underside keel
                _line(0.86, 0.20, 0.58, 0.56),  # inner fold
                _bezier((0.12, 0.78), (0.24, 0.72), (0.32, 0.76)),  # flight trail
            ),
        ),
        (
            "交通",
            "滑板",
            (
                _bezier((0.12, 0.48), (0.50, 0.58), (0.88, 0.48)),  # deck top curve
                _bezier((0.14, 0.56), (0.50, 0.64), (0.86, 0.56)),  # deck bottom edge
                _ellipse(0.30, 0.70, 0.07, 0.07),  # left wheel
                _ellipse(0.70, 0.70, 0.07, 0.07),  # right wheel
                _line(0.30, 0.60, 0.30, 0.64),  # left truck
                _line(0.70, 0.60, 0.70, 0.64),  # right truck
            ),
        ),
        (
            "交通",
            "消防车",
            (
                _rect(0.16, 0.44, 0.54, 0.28),  # truck body
                _poly((0.70, 0.44), (0.84, 0.52), (0.84, 0.72), (0.70, 0.72)),  # cab front
                _line(0.20, 0.42, 0.64, 0.22),  # ladder rail 1
                _line(0.24, 0.46, 0.68, 0.26),  # ladder rail 2
                _ellipse(0.30, 0.74, 0.08, 0.08),  # rear wheel
                _ellipse(0.72, 0.74, 0.08, 0.08),  # front wheel
            ),
        ),
        (
            "交通",
            "缆车",
            (
                _line(0.08, 0.24, 0.92, 0.16),  # overhead cable
                _line(0.50, 0.20, 0.50, 0.38),  # hanger arm
                _rect(0.26, 0.38, 0.48, 0.36),  # cabin box
                _rect(0.32, 0.44, 0.15, 0.14),  # left window
                _rect(0.53, 0.44, 0.15, 0.14),  # right window
                _line(0.26, 0.64, 0.74, 0.64),  # cabin stripe
            ),
        ),
        (
            "交通",
            "摩托车",
            (
                _ellipse(0.24, 0.68, 0.14, 0.14),  # rear wheel
                _ellipse(0.76, 0.68, 0.14, 0.14),  # front wheel
                _poly((0.24, 0.68), (0.38, 0.46), (0.64, 0.42), (0.76, 0.68)),  # chassis
                _bezier((0.32, 0.46), (0.50, 0.38), (0.64, 0.44)),  # fuel tank & seat
                _line(0.62, 0.34, 0.72, 0.36),  # handlebar
                _line(0.14, 0.68, 0.34, 0.64),  # exhaust pipe
            ),
        ),
        # ---------------- 4. 星际 (11) ----------------
        (
            "星际",
            "火箭",
            (
                _bezier((0.50, 0.10), (0.34, 0.34), (0.36, 0.68)),  # left fuselage
                _bezier((0.50, 0.10), (0.66, 0.34), (0.64, 0.68)),  # right fuselage
                _line(0.36, 0.68, 0.64, 0.68),  # nozzle base
                _poly((0.36, 0.54), (0.22, 0.74), (0.36, 0.68)),  # left fin
                _poly((0.64, 0.54), (0.78, 0.74), (0.64, 0.68)),  # right fin
                _ellipse(0.50, 0.40, 0.08, 0.08),  # porthole window
                _poly((0.40, 0.70), (0.50, 0.90), (0.60, 0.70)),  # exhaust flame
            ),
        ),
        (
            "星际",
            "飞碟",
            (
                _arc(0.50, 0.44, 0.18, 0.16, 180, 360),  # glass dome
                _ellipse(0.50, 0.48, 0.38, 0.12),  # saucer disc
                _ellipse(0.32, 0.48, 0.03, 0.03),  # light 1
                _ellipse(0.50, 0.52, 0.03, 0.03),  # light 2
                _ellipse(0.68, 0.48, 0.03, 0.03),  # light 3
                _poly((0.36, 0.60), (0.24, 0.88), (0.76, 0.88), (0.64, 0.60)),  # tractor beam
            ),
        ),
        (
            "星际",
            "土星",
            (
                _arc(0.50, 0.50, 0.21, 0.21, 160, 380),  # upper planet
                _arc(0.50, 0.50, 0.21, 0.21, -20, 200),  # lower planet
                _ellipse(0.50, 0.50, 0.42, 0.12, steps=22, rot_deg=-18),  # outer ring
                _ellipse(0.50, 0.50, 0.33, 0.08, steps=20, rot_deg=-18),  # inner ring
                _bezier((0.32, 0.44), (0.50, 0.40), (0.68, 0.44)),  # cloud band
                _star(0.82, 0.20, 0.06, 0.025, points=4),  # star gleam
            ),
        ),
        (
            "星际",
            "宇航员",
            (
                _ellipse(0.50, 0.28, 0.16, 0.16),  # helmet
                _ellipse(0.50, 0.28, 0.11, 0.08),  # visor
                _rect(0.36, 0.44, 0.28, 0.28),  # space suit torso
                _poly((0.36, 0.48), (0.20, 0.60), (0.24, 0.64)),  # left arm
                _poly((0.64, 0.48), (0.80, 0.38), (0.82, 0.44)),  # waving right arm
                _poly((0.42, 0.72), (0.38, 0.90), (0.58, 0.72), (0.62, 0.90)),  # legs
            ),
        ),
        (
            "星际",
            "望远镜",
            (
                _poly((0.20, 0.44), (0.76, 0.20), (0.82, 0.32), (0.24, 0.54), (0.20, 0.44)),  # optical tube
                _line(0.50, 0.44, 0.50, 0.86),  # tripod center
                _line(0.50, 0.44, 0.28, 0.88),  # tripod left
                _line(0.50, 0.44, 0.72, 0.88),  # tripod right
                _ellipse(0.79, 0.26, 0.04, 0.07, rot_deg=-22),  # objective lens
                _star(0.88, 0.14, 0.05, 0.02, points=4),  # distant star
            ),
        ),
        (
            "星际",
            "卫星",
            (
                _rect(0.42, 0.40, 0.16, 0.20),  # core bus
                _rect(0.10, 0.42, 0.28, 0.16),  # left solar wing
                _rect(0.62, 0.42, 0.28, 0.16),  # right solar wing
                _line(0.24, 0.42, 0.24, 0.58),  # solar cell divider L
                _line(0.76, 0.42, 0.76, 0.58),  # solar cell divider R
                _arc(0.50, 0.70, 0.12, 0.08, 190, 350),  # dish antenna
            ),
        ),
        (
            "星际",
            "流星",
            (
                _star(0.72, 0.30, 0.14, 0.06, points=5),  # bright head star
                _bezier((0.60, 0.36), (0.38, 0.52), (0.14, 0.74)),  # main comet tail
                _bezier((0.64, 0.42), (0.44, 0.60), (0.24, 0.82)),  # lower tail
                _bezier((0.58, 0.28), (0.34, 0.44), (0.16, 0.60)),  # upper tail
                _star(0.30, 0.26, 0.05, 0.02, points=4),  # background star
            ),
        ),
        (
            "星际",
            "弯月",
            (
                _arc(0.52, 0.50, 0.30, 0.32, 42, 318),  # outer crescent curve
                _arc(0.62, 0.48, 0.24, 0.26, 65, 295),  # inner crescent curve
                _star(0.68, 0.36, 0.07, 0.03, points=5),  # hanging star 1
                _star(0.76, 0.58, 0.05, 0.02, points=4),  # star 2
                _line(0.68, 0.24, 0.68, 0.30),  # star thread
            ),
        ),
        (
            "星际",
            "黑洞",
            (
                _ellipse(0.50, 0.50, 0.16, 0.16),  # event horizon
                _ellipse(0.50, 0.50, 0.40, 0.12, steps=22, rot_deg=-12),  # accretion disk outer
                _arc(0.50, 0.46, 0.26, 0.22, 180, 360),  # gravitational lens top
                _arc(0.50, 0.54, 0.24, 0.20, 0, 180),  # gravitational lens bottom
                _spiral(0.50, 0.50, 0.18, 0.36, turns=1.2, steps=18),  # swirl
            ),
        ),
        (
            "星际",
            "空间站",
            (
                _line(0.14, 0.50, 0.86, 0.50),  # central truss
                _rect(0.42, 0.34, 0.16, 0.32),  # core habitat
                _rect(0.16, 0.24, 0.14, 0.52),  # left solar array
                _rect(0.70, 0.24, 0.14, 0.52),  # right solar array
                _ellipse(0.50, 0.24, 0.07, 0.07),  # docking node
                _line(0.50, 0.66, 0.50, 0.80),  # lower module
            ),
        ),
        (
            "星际",
            "星座罗盘",
            (
                _ellipse(0.50, 0.50, 0.34, 0.34),  # outer brass ring
                _ellipse(0.50, 0.50, 0.26, 0.26),  # inner dial
                _star(0.50, 0.50, 0.28, 0.07, points=4),  # 4-point compass rose
                _line(0.32, 0.32, 0.68, 0.68),  # diagonal needle 1
                _line(0.68, 0.32, 0.32, 0.68),  # diagonal needle 2
            ),
        ),
        # ---------------- 5. 日常 (11) ----------------
        (
            "日常",
            "雨伞",
            (
                _arc(0.50, 0.50, 0.36, 0.30, 180, 360),  # canopy dome
                _wave(0.14, 0.50, 0.86, 0.50, 0.035, cycles=3.0),  # scalloped hem
                _line(0.50, 0.16, 0.50, 0.82),  # central shaft
                _arc(0.56, 0.82, 0.06, 0.06, 0, 180),  # J-hook handle
                _bezier((0.50, 0.20), (0.36, 0.34), (0.32, 0.50)),  # rib left
                _bezier((0.50, 0.20), (0.64, 0.34), (0.68, 0.50)),  # rib right
            ),
        ),
        (
            "日常",
            "眼镜",
            (
                _ellipse(0.30, 0.54, 0.16, 0.14),  # left lens
                _ellipse(0.70, 0.54, 0.16, 0.14),  # right lens
                _arc(0.50, 0.52, 0.06, 0.05, 180, 360),  # nose bridge
                _poly((0.14, 0.50), (0.24, 0.34), (0.34, 0.34)),  # left temple
                _poly((0.86, 0.50), (0.76, 0.34), (0.66, 0.34)),  # right temple
            ),
        ),
        (
            "日常",
            "咖啡杯",
            (
                _poly((0.24, 0.38), (0.28, 0.78), (0.66, 0.78), (0.70, 0.38)),  # mug body
                _ellipse(0.47, 0.38, 0.23, 0.05),  # rim
                _arc(0.70, 0.56, 0.11, 0.11, -85, 95),  # handle
                _wave(0.38, 0.28, 0.38, 0.12, 0.025, cycles=1.5),  # steam 1
                _wave(0.54, 0.28, 0.54, 0.12, 0.025, cycles=1.5),  # steam 2
                _line(0.18, 0.82, 0.76, 0.82),  # saucer
            ),
        ),
        (
            "日常",
            "闹钟",
            (
                _ellipse(0.50, 0.54, 0.26, 0.26),  # clock face
                _arc(0.28, 0.28, 0.11, 0.09, 140, 340, rot_deg=-25),  # left bell
                _arc(0.72, 0.28, 0.11, 0.09, 200, 400, rot_deg=25),  # right bell
                _poly((0.50, 0.36), (0.50, 0.54), (0.64, 0.58)),  # clock hands
                _line(0.32, 0.78, 0.26, 0.88),  # left foot
                _line(0.68, 0.78, 0.74, 0.88),  # right foot
            ),
        ),
        (
            "日常",
            "台灯",
            (
                _poly((0.32, 0.20), (0.68, 0.20), (0.78, 0.48), (0.22, 0.48), (0.32, 0.20)),  # lampshade
                _line(0.50, 0.48, 0.50, 0.82),  # stem
                _ellipse(0.50, 0.84, 0.20, 0.05),  # weighted base
                _line(0.62, 0.48, 0.62, 0.60),  # pull chain
                _line(0.34, 0.56, 0.26, 0.68),  # light ray L
                _line(0.66, 0.56, 0.74, 0.68),  # light ray R
            ),
        ),
        (
            "日常",
            "耳机",
            (
                _arc(0.50, 0.52, 0.30, 0.34, 180, 360),  # headband outer
                _arc(0.50, 0.52, 0.24, 0.28, 180, 360),  # headband inner
                _ellipse(0.22, 0.64, 0.08, 0.15),  # left earcup
                _ellipse(0.78, 0.64, 0.08, 0.15),  # right earcup
                _bezier((0.22, 0.79), (0.34, 0.90), (0.52, 0.86)),  # cord
            ),
        ),
        (
            "日常",
            "相机",
            (
                _rect(0.16, 0.34, 0.68, 0.44),  # camera body
                _poly((0.34, 0.34), (0.40, 0.22), (0.60, 0.22), (0.66, 0.34)),  # prism top
                _ellipse(0.50, 0.56, 0.15, 0.15),  # outer lens
                _ellipse(0.50, 0.56, 0.08, 0.08),  # inner lens
                _rect(0.22, 0.28, 0.08, 0.06),  # shutter button
                _rect(0.68, 0.40, 0.10, 0.07),  # flash
            ),
        ),
        (
            "日常",
            "吉他",
            (
                _ellipse(0.50, 0.72, 0.22, 0.16),  # lower bout
                _ellipse(0.50, 0.54, 0.16, 0.12),  # upper bout
                _rect(0.46, 0.16, 0.08, 0.30),  # neck fretboard
                _ellipse(0.50, 0.60, 0.06, 0.06),  # soundhole
                _rect(0.43, 0.08, 0.14, 0.09),  # headstock
                _line(0.42, 0.74, 0.58, 0.74),  # bridge
            ),
        ),
        (
            "日常",
            "牙刷",
            (
                _line(0.14, 0.74, 0.74, 0.26),  # handle top
                _line(0.18, 0.80, 0.78, 0.32),  # handle bottom
                _rect(0.64, 0.16, 0.18, 0.12),  # bristle block
                _line(0.68, 0.16, 0.68, 0.28),  # bristle 1
                _line(0.74, 0.16, 0.74, 0.28),  # bristle 2
                _wave(0.62, 0.14, 0.84, 0.14, 0.03, cycles=2.0),  # toothpaste swirl
            ),
        ),
        (
            "日常",
            "沙漏",
            (
                _line(0.24, 0.14, 0.76, 0.14),  # top cap
                _line(0.24, 0.86, 0.76, 0.86),  # bottom cap
                _poly((0.28, 0.14), (0.50, 0.50), (0.28, 0.86)),  # left glass waist
                _poly((0.72, 0.14), (0.50, 0.50), (0.72, 0.86)),  # right glass waist
                _poly((0.36, 0.84), (0.50, 0.66), (0.64, 0.84)),  # sand pile
                _line(0.50, 0.44, 0.50, 0.66),  # falling sand stream
            ),
        ),
        (
            "日常",
            "钥匙",
            (
                _ellipse(0.30, 0.50, 0.16, 0.16),  # key bow outer
                _ellipse(0.30, 0.50, 0.07, 0.07),  # key bow hole
                _line(0.46, 0.50, 0.86, 0.50),  # key shaft
                _poly((0.68, 0.50), (0.68, 0.64), (0.75, 0.64), (0.75, 0.50)),  # tooth 1
                _poly((0.79, 0.50), (0.79, 0.68), (0.86, 0.68), (0.86, 0.50)),  # tooth 2
            ),
        ),
        # ---------------- 6. 自然 (11) ----------------
        (
            "自然",
            "火山",
            (
                _poly((0.12, 0.84), (0.40, 0.36), (0.60, 0.36), (0.88, 0.84)),  # cone slopes
                _ellipse(0.50, 0.36, 0.10, 0.03),  # crater rim
                _wave(0.44, 0.38, 0.40, 0.62, 0.03, cycles=1.5),  # lava stream L
                _wave(0.56, 0.38, 0.64, 0.64, 0.03, cycles=1.5),  # lava stream R
                _arc(0.46, 0.20, 0.14, 0.10, 150, 380),  # ash plume L
                _arc(0.58, 0.18, 0.12, 0.09, 170, 390),  # ash plume R
            ),
        ),
        (
            "自然",
            "彩虹",
            (
                _arc(0.50, 0.72, 0.38, 0.38, 180, 360),  # outer band
                _arc(0.50, 0.72, 0.31, 0.31, 180, 360),  # middle band
                _arc(0.50, 0.72, 0.24, 0.24, 180, 360),  # inner band
                _ellipse(0.18, 0.74, 0.12, 0.08),  # left cloud
                _ellipse(0.82, 0.74, 0.12, 0.08),  # right cloud
            ),
        ),
        (
            "自然",
            "仙人掌",
            (
                _poly((0.42, 0.84), (0.42, 0.20), (0.58, 0.20), (0.58, 0.84)),  # main trunk
                _arc(0.50, 0.20, 0.08, 0.06, 180, 360),  # rounded top
                _poly((0.42, 0.56), (0.24, 0.56), (0.24, 0.34), (0.34, 0.34), (0.34, 0.48), (0.42, 0.48)),  # left arm
                _poly((0.58, 0.48), (0.76, 0.48), (0.76, 0.28), (0.66, 0.28), (0.66, 0.40), (0.58, 0.40)),  # right arm
                _line(0.50, 0.24, 0.50, 0.78),  # vertical ridge
                _line(0.24, 0.84, 0.76, 0.84),  # desert sand
            ),
        ),
        (
            "自然",
            "向日葵",
            (
                _ellipse(0.50, 0.38, 0.14, 0.14),  # seed center
                _star(0.50, 0.38, 0.28, 0.15, points=10),  # golden petals
                _line(0.50, 0.54, 0.50, 0.90),  # tall stem
                _bezier((0.50, 0.74), (0.30, 0.66), (0.28, 0.78)),  # left leaf
                _bezier((0.50, 0.68), (0.70, 0.60), (0.72, 0.72)),  # right leaf
            ),
        ),
        (
            "自然",
            "蘑菇",
            (
                _arc(0.50, 0.50, 0.34, 0.28, 180, 360),  # cap dome
                _bezier((0.16, 0.50), (0.50, 0.56), (0.84, 0.50)),  # cap rim
                _poly((0.40, 0.54), (0.36, 0.84), (0.64, 0.84), (0.60, 0.54)),  # stalk
                _ellipse(0.36, 0.36, 0.05, 0.05),  # spot 1
                _ellipse(0.54, 0.30, 0.06, 0.06),  # spot 2
                _ellipse(0.66, 0.40, 0.04, 0.04),  # spot 3
            ),
        ),
        (
            "自然",
            "圣诞树",
            (
                _poly((0.50, 0.16), (0.32, 0.40), (0.68, 0.40), (0.50, 0.16)),  # top bough
                _poly((0.50, 0.32), (0.24, 0.58), (0.76, 0.58), (0.50, 0.32)),  # mid bough
                _poly((0.50, 0.50), (0.16, 0.76), (0.84, 0.76), (0.50, 0.50)),  # base bough
                _rect(0.44, 0.76, 0.12, 0.14),  # trunk
                _star(0.50, 0.12, 0.07, 0.03, points=5),  # top star
                _wave(0.30, 0.56, 0.70, 0.66, 0.02, cycles=2.0),  # garland
            ),
        ),
        (
            "自然",
            "瀑布",
            (
                _poly((0.10, 0.28), (0.34, 0.28), (0.32, 0.78)),  # left cliff
                _poly((0.90, 0.28), (0.66, 0.28), (0.68, 0.78)),  # right cliff
                _wave(0.40, 0.28, 0.40, 0.78, 0.02, cycles=2.5),  # water stream 1
                _wave(0.50, 0.28, 0.50, 0.78, 0.02, cycles=2.5),  # water stream 2
                _wave(0.60, 0.28, 0.60, 0.78, 0.02, cycles=2.5),  # water stream 3
                _wave(0.14, 0.82, 0.86, 0.82, 0.03, cycles=3.5),  # splash pool
            ),
        ),
        (
            "自然",
            "闪电",
            (
                _arc(0.50, 0.28, 0.28, 0.14, 175, 365),  # storm cloud top
                _line(0.22, 0.30, 0.78, 0.30),  # cloud flat base
                _poly((0.52, 0.30), (0.36, 0.56), (0.52, 0.56), (0.40, 0.88), (0.68, 0.48), (0.52, 0.48), (0.62, 0.30)),  # lightning bolt
                _line(0.24, 0.42, 0.20, 0.54),  # raindrop 1
                _line(0.76, 0.42, 0.72, 0.54),  # raindrop 2
            ),
        ),
        (
            "自然",
            "荷花",
            (
                _bezier((0.50, 0.22), (0.38, 0.44), (0.50, 0.66)),  # center petal L
                _bezier((0.50, 0.22), (0.62, 0.44), (0.50, 0.66)),  # center petal R
                _bezier((0.46, 0.66), (0.24, 0.52), (0.24, 0.34)),  # left petal
                _bezier((0.54, 0.66), (0.76, 0.52), (0.76, 0.34)),  # right petal
                _ellipse(0.50, 0.74, 0.36, 0.10),  # lotus pad
                _line(0.50, 0.74, 0.82, 0.70),  # pad notch
            ),
        ),
        (
            "自然",
            "枫叶",
            (
                _poly((0.50, 0.14), (0.42, 0.36), (0.22, 0.30), (0.34, 0.50), (0.16, 0.56), (0.38, 0.68), (0.50, 0.70)),  # left silhouette
                _poly((0.50, 0.14), (0.58, 0.36), (0.78, 0.30), (0.66, 0.50), (0.84, 0.56), (0.62, 0.68), (0.50, 0.70)),  # right silhouette
                _line(0.50, 0.22, 0.50, 0.88),  # center vein & stem
                _line(0.50, 0.56, 0.28, 0.38),  # left vein
                _line(0.50, 0.56, 0.72, 0.38),  # right vein
            ),
        ),
        (
            "自然",
            "冰山",
            (
                _poly((0.18, 0.54), (0.36, 0.24), (0.48, 0.36), (0.62, 0.18), (0.82, 0.54)),  # visible peak
                _line(0.08, 0.54, 0.92, 0.54),  # waterline
                _poly((0.18, 0.54), (0.30, 0.84), (0.52, 0.90), (0.74, 0.80), (0.82, 0.54)),  # submerged mass
                _line(0.48, 0.36, 0.44, 0.54),  # facet ridge
                _line(0.62, 0.18, 0.58, 0.54),  # peak facet
            ),
        ),
        # ---------------- 7. 奇幻 (11) ----------------
        (
            "奇幻",
            "魔法帽",
            (
                _ellipse(0.50, 0.74, 0.38, 0.10),  # wide brim
                _poly((0.26, 0.70), (0.46, 0.14), (0.64, 0.24), (0.58, 0.36), (0.74, 0.70)),  # crooked cone
                _bezier((0.28, 0.64), (0.50, 0.70), (0.72, 0.64)),  # hat band
                _star(0.48, 0.46, 0.06, 0.025, points=5),  # magic star
                _arc(0.58, 0.54, 0.05, 0.05, 40, 310),  # tiny moon emblem
            ),
        ),
        (
            "奇幻",
            "独角兽",
            (
                _bezier((0.36, 0.82), (0.36, 0.48), (0.48, 0.32)),  # arched neck
                _poly((0.48, 0.32), (0.72, 0.42), (0.68, 0.52), (0.50, 0.52)),  # snout & jaw
                _poly((0.50, 0.30), (0.68, 0.10), (0.56, 0.34)),  # spiral horn
                _wave(0.38, 0.32, 0.26, 0.74, 0.04, cycles=2.5),  # flowing mane
                _ellipse(0.58, 0.40, 0.025, 0.025),  # eye
                _star(0.76, 0.16, 0.05, 0.02, points=4),  # sparkle
            ),
        ),
        (
            "奇幻",
            "皇冠",
            (
                _poly((0.18, 0.74), (0.14, 0.34), (0.34, 0.52), (0.50, 0.22), (0.66, 0.52), (0.86, 0.34), (0.82, 0.74), (0.18, 0.74)),  # crown peaks
                _line(0.18, 0.64, 0.82, 0.64),  # lower band
                _ellipse(0.50, 0.52, 0.05, 0.06),  # center jewel
                _ellipse(0.32, 0.68, 0.035, 0.035),  # left gem
                _ellipse(0.68, 0.68, 0.035, 0.035),  # right gem
            ),
        ),
        (
            "奇幻",
            "宝剑",
            (
                _poly((0.50, 0.10), (0.44, 0.22), (0.44, 0.64), (0.56, 0.64), (0.56, 0.22), (0.50, 0.10)),  # blade
                _line(0.50, 0.14, 0.50, 0.64),  # fuller ridge
                _rect(0.28, 0.64, 0.44, 0.06),  # crossguard
                _rect(0.46, 0.70, 0.08, 0.16),  # grip
                _ellipse(0.50, 0.88, 0.06, 0.05),  # pommel
            ),
        ),
        (
            "奇幻",
            "幽灵",
            (
                _arc(0.50, 0.42, 0.24, 0.26, 180, 360),  # ghost head
                _line(0.26, 0.42, 0.24, 0.82),  # left sheet
                _line(0.74, 0.42, 0.76, 0.82),  # right sheet
                _wave(0.24, 0.82, 0.76, 0.82, 0.04, cycles=3.0),  # wavy hem
                _ellipse(0.42, 0.42, 0.04, 0.05),  # left eye
                _ellipse(0.58, 0.42, 0.04, 0.05),  # right eye
                _ellipse(0.50, 0.54, 0.05, 0.06),  # boo mouth
            ),
        ),
        (
            "奇幻",
            "魔法药水",
            (
                _ellipse(0.50, 0.66, 0.24, 0.22),  # round flask
                _rect(0.42, 0.26, 0.16, 0.18),  # flask neck
                _rect(0.44, 0.16, 0.12, 0.10),  # cork stopper
                _wave(0.28, 0.66, 0.72, 0.66, 0.03, cycles=2.0),  # potion liquid
                _ellipse(0.44, 0.58, 0.03, 0.03),  # bubble 1
                _ellipse(0.56, 0.52, 0.025, 0.025),  # bubble 2
            ),
        ),
        (
            "奇幻",
            "飞龙",
            (
                _cubic((0.18, 0.70), (0.34, 0.44), (0.56, 0.76), (0.76, 0.46)),  # serpentine body
                _poly((0.76, 0.46), (0.88, 0.42), (0.82, 0.54), (0.72, 0.52)),  # dragon head
                _poly((0.46, 0.56), (0.30, 0.18), (0.56, 0.30), (0.56, 0.54)),  # left bat wing
                _poly((0.54, 0.52), (0.68, 0.16), (0.74, 0.34), (0.60, 0.52)),  # right bat wing
                _wave(0.86, 0.48, 0.94, 0.34, 0.03, cycles=1.5),  # fire breath
            ),
        ),
        (
            "奇幻",
            "宝箱",
            (
                _rect(0.20, 0.48, 0.60, 0.34),  # chest base
                _arc(0.50, 0.48, 0.30, 0.22, 180, 360),  # vaulted lid
                _line(0.34, 0.28, 0.34, 0.82),  # left iron band
                _line(0.66, 0.28, 0.66, 0.82),  # right iron band
                _rect(0.45, 0.44, 0.10, 0.14),  # central lock plate
                _star(0.50, 0.18, 0.05, 0.02, points=4),  # treasure glint
            ),
        ),
        (
            "奇幻",
            "魔法棒",
            (
                _line(0.18, 0.84, 0.64, 0.38),  # wand rod
                _star(0.72, 0.28, 0.15, 0.06, points=5),  # big tip star
                _star(0.42, 0.24, 0.05, 0.02, points=4),  # sparkle 1
                _star(0.84, 0.52, 0.05, 0.02, points=4),  # sparkle 2
                _bezier((0.48, 0.42), (0.64, 0.60), (0.80, 0.46)),  # magic ribbon
            ),
        ),
        (
            "奇幻",
            "精灵翅膀",
            (
                _cubic((0.48, 0.46), (0.12, 0.12), (0.08, 0.54), (0.48, 0.56)),  # upper left wing
                _cubic((0.52, 0.46), (0.88, 0.12), (0.92, 0.54), (0.52, 0.56)),  # upper right wing
                _cubic((0.48, 0.56), (0.20, 0.64), (0.24, 0.88), (0.48, 0.68)),  # lower left wing
                _cubic((0.52, 0.56), (0.80, 0.64), (0.76, 0.88), (0.52, 0.68)),  # lower right wing
                _line(0.48, 0.50, 0.22, 0.34),  # left wing vein
                _line(0.52, 0.50, 0.78, 0.34),  # right wing vein
            ),
        ),
        (
            "奇幻",
            "水晶球",
            (
                _ellipse(0.50, 0.44, 0.26, 0.26),  # crystal sphere
                _poly((0.30, 0.68), (0.70, 0.68), (0.76, 0.84), (0.24, 0.84), (0.30, 0.68)),  # ornate pedestal
                _arc(0.44, 0.36, 0.12, 0.12, 190, 265),  # glass highlight
                _star(0.54, 0.44, 0.07, 0.03, points=4),  # inner vision star
                _wave(0.32, 0.52, 0.68, 0.50, 0.03, cycles=2.0),  # mystic mist
            ),
        ),
        # ---------------- 8. 建筑 (11) ----------------
        (
            "建筑",
            "灯塔",
            (
                _poly((0.40, 0.34), (0.34, 0.84), (0.66, 0.84), (0.60, 0.34)),  # tapered tower
                _rect(0.40, 0.22, 0.20, 0.12),  # lantern room
                _poly((0.36, 0.22), (0.50, 0.10), (0.64, 0.22)),  # dome roof
                _line(0.37, 0.52, 0.63, 0.52),  # red stripe 1
                _line(0.35, 0.68, 0.65, 0.68),  # red stripe 2
                _poly((0.60, 0.26), (0.90, 0.16), (0.90, 0.36), (0.60, 0.30)),  # light beam
                _wave(0.10, 0.86, 0.90, 0.86, 0.025, cycles=3.0),  # sea waves
            ),
        ),
        (
            "建筑",
            "城堡",
            (
                _rect(0.28, 0.44, 0.44, 0.40),  # keep wall
                _rect(0.16, 0.32, 0.14, 0.52),  # left tower
                _rect(0.70, 0.32, 0.14, 0.52),  # right tower
                _poly((0.14, 0.32), (0.23, 0.16), (0.32, 0.32)),  # left spire
                _poly((0.68, 0.32), (0.77, 0.16), (0.86, 0.32)),  # right spire
                _arc(0.50, 0.84, 0.10, 0.16, 180, 360),  # arched gate
                _poly((0.50, 0.44), (0.50, 0.22), (0.62, 0.27), (0.50, 0.32)),  # central flag
            ),
        ),
        (
            "建筑",
            "金字塔",
            (
                _poly((0.14, 0.80), (0.50, 0.20), (0.86, 0.80), (0.14, 0.80)),  # main pyramid
                _line(0.50, 0.20, 0.64, 0.80),  # 3D shadow edge
                _line(0.28, 0.58, 0.72, 0.58),  # stone course 1
                _line(0.20, 0.70, 0.80, 0.70),  # stone course 2
                _ellipse(0.78, 0.24, 0.08, 0.08),  # desert sun
            ),
        ),
        (
            "建筑",
            "摩天轮",
            (
                _ellipse(0.50, 0.44, 0.30, 0.30),  # wheel rim
                _ellipse(0.50, 0.44, 0.06, 0.06),  # hub
                _line(0.50, 0.14, 0.50, 0.74),  # vertical spoke
                _line(0.20, 0.44, 0.80, 0.44),  # horizontal spoke
                _line(0.29, 0.23, 0.71, 0.65),  # diagonal spoke
                _poly((0.30, 0.88), (0.50, 0.44), (0.70, 0.88)),  # A-frame legs
            ),
        ),
        (
            "建筑",
            "风车",
            (
                _poly((0.38, 0.38), (0.30, 0.86), (0.70, 0.86), (0.62, 0.38)),  # windmill tower
                _arc(0.50, 0.38, 0.12, 0.10, 180, 360),  # dome cap
                _poly((0.50, 0.38), (0.20, 0.16), (0.26, 0.12), (0.50, 0.38)),  # blade TL
                _poly((0.50, 0.38), (0.80, 0.16), (0.84, 0.22), (0.50, 0.38)),  # blade TR
                _poly((0.50, 0.38), (0.20, 0.60), (0.16, 0.54), (0.50, 0.38)),  # blade BL
                _poly((0.50, 0.38), (0.80, 0.60), (0.74, 0.64), (0.50, 0.38)),  # blade BR
                _arc(0.50, 0.86, 0.07, 0.12, 180, 360),  # door
            ),
        ),
        (
            "建筑",
            "拱桥",
            (
                _bezier((0.10, 0.60), (0.50, 0.30), (0.90, 0.60)),  # upper deck curve
                _arc(0.50, 0.72, 0.26, 0.20, 180, 360),  # main arch
                _line(0.10, 0.72, 0.24, 0.72),  # left pier base
                _line(0.76, 0.72, 0.90, 0.72),  # right pier base
                _line(0.32, 0.49, 0.32, 0.58),  # rail post L
                _line(0.68, 0.49, 0.68, 0.58),  # rail post R
                _wave(0.10, 0.82, 0.90, 0.82, 0.025, cycles=3.5),  # river water
            ),
        ),
        (
            "建筑",
            "帐篷",
            (
                _poly((0.14, 0.80), (0.50, 0.22), (0.86, 0.80), (0.14, 0.80)),  # tent triangle
                _poly((0.40, 0.80), (0.50, 0.50), (0.60, 0.80)),  # entrance flap
                _line(0.46, 0.16, 0.54, 0.26),  # crossed pole 1
                _line(0.54, 0.16, 0.46, 0.26),  # crossed pole 2
                _line(0.08, 0.80, 0.92, 0.80),  # ground line
            ),
        ),
        (
            "建筑",
            "冰屋",
            (
                _arc(0.50, 0.76, 0.34, 0.34, 180, 360),  # snow dome
                _line(0.16, 0.76, 0.84, 0.76),  # snow floor
                _arc(0.50, 0.76, 0.11, 0.15, 180, 360),  # entrance tunnel
                _bezier((0.20, 0.62), (0.50, 0.56), (0.80, 0.62)),  # ice block row 1
                _bezier((0.28, 0.49), (0.50, 0.45), (0.72, 0.49)),  # ice block row 2
            ),
        ),
        (
            "建筑",
            "钟楼",
            (
                _rect(0.34, 0.30, 0.32, 0.58),  # tall tower shaft
                _poly((0.30, 0.30), (0.50, 0.10), (0.70, 0.30)),  # pointed roof
                _ellipse(0.50, 0.46, 0.11, 0.11),  # clock dial
                _poly((0.50, 0.39), (0.50, 0.46), (0.56, 0.49)),  # clock hands
                _rect(0.42, 0.68, 0.16, 0.20),  # tall window
            ),
        ),
        (
            "建筑",
            "东方宝塔",
            (
                _poly((0.20, 0.72), (0.34, 0.62), (0.66, 0.62), (0.80, 0.72)),  # roof tier 1
                _poly((0.26, 0.52), (0.38, 0.44), (0.62, 0.44), (0.74, 0.52)),  # roof tier 2
                _poly((0.34, 0.34), (0.50, 0.22), (0.66, 0.34)),  # roof tier 3
                _rect(0.32, 0.72, 0.36, 0.14),  # base story
                _rect(0.38, 0.52, 0.24, 0.10),  # mid story
                _line(0.50, 0.10, 0.50, 0.22),  # finial spire
            ),
        ),
        (
            "建筑",
            "树屋",
            (
                _poly((0.40, 0.88), (0.44, 0.52), (0.56, 0.52), (0.60, 0.88)),  # sturdy trunk
                _arc(0.50, 0.36, 0.34, 0.24, 155, 385),  # tree canopy
                _rect(0.34, 0.34, 0.32, 0.20),  # wooden cabin
                _poly((0.30, 0.34), (0.50, 0.20), (0.70, 0.34)),  # cabin roof
                _line(0.46, 0.54, 0.46, 0.86),  # rope ladder L
                _line(0.54, 0.54, 0.54, 0.86),  # rope ladder R
            ),
        ),
    ]

    entries: list[PromptEntry] = []
    for idx, (category, word, guides) in enumerate(raw, start=1):
        entries.append(
            PromptEntry(
                prompt_id=f"fa_{idx:02d}",
                category=category,
                word=word,
                stroke_guides=guides,
            )
        )
    return tuple(entries)


PROMPT_LIBRARY: tuple[PromptEntry, ...] = _build_prompt_library()
PROMPTS_BY_ID: dict[str, PromptEntry] = {p.prompt_id: p for p in PROMPT_LIBRARY}
PROMPTS_BY_CATEGORY: dict[str, tuple[PromptEntry, ...]] = {
    cat: tuple(p for p in PROMPT_LIBRARY if p.category == cat) for cat in CATEGORIES
}


# ======================================================================
# Stroke Validation & Geometric Similarity Utilities
# ======================================================================


def validate_stroke_points(raw_points: Any) -> list[list[float]]:
    """Strictly validate one continuous stroke with normalized [0..1] coords & max points."""
    if not isinstance(raw_points, list):
        raise ValueError("笔画坐标 points 必须是点数组 [[x, y], ...]")  # noqa: TRY004
    if len(raw_points) < MIN_POINTS_PER_STROKE:
        raise ValueError(f"单笔至少需要包含 {MIN_POINTS_PER_STROKE} 个坐标点")
    if len(raw_points) > MAX_POINTS_PER_STROKE:
        raise ValueError(f"单笔坐标点数量不能超过 {MAX_POINTS_PER_STROKE} 个")

    cleaned: list[list[float]] = []
    for idx, pt in enumerate(raw_points):
        if not isinstance(pt, (list, tuple)) or len(pt) != 2:
            raise ValueError(f"第 {idx + 1} 个坐标点格式无效，应为 [x, y]")
        rx, ry = pt[0], pt[1]
        if not _is_finite_number(rx) or not _is_finite_number(ry):
            raise ValueError(f"第 {idx + 1} 个坐标点包含非法数值")
        x = float(rx)
        y = float(ry)
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise ValueError("笔画坐标必须在归一化范围 [0, 1] 内")
        cleaned.append([round(x, 4), round(y, 4)])

    total_len = 0.0
    for i in range(1, len(cleaned)):
        total_len += math.hypot(
            cleaned[i][0] - cleaned[i - 1][0],
            cleaned[i][1] - cleaned[i - 1][1],
        )
    if total_len < MIN_STROKE_LENGTH:
        raise ValueError("笔画过短，请画出一条清晰可见的线条")

    return cleaned


def _stroke_centroid_and_len(points: Sequence[Sequence[float]]) -> tuple[float, float, float]:
    n = len(points)
    if n == 0:
        return (0.5, 0.5, 0.0)
    cx = sum(float(p[0]) for p in points) / n
    cy = sum(float(p[1]) for p in points) / n
    length = 0.0
    for i in range(1, n):
        length += math.hypot(
            float(points[i][0]) - float(points[i - 1][0]),
            float(points[i][1]) - float(points[i - 1][1]),
        )
    return (cx, cy, length)


def _stroke_distance_to_guide(
    drawn: Sequence[Sequence[float]],
    guide: Sequence[Sequence[float]],
) -> float:
    """Symmetric average nearest-point distance between a drawn stroke and a guide polyline."""
    if not drawn or not guide:
        return 1.0

    # Sample at most 16 points from each stroke for fast O(1) comparison
    def _sample(pts: Sequence[Sequence[float]], k: int = 12) -> list[tuple[float, float]]:
        if len(pts) <= k:
            return [(float(p[0]), float(p[1])) for p in pts]
        step = (len(pts) - 1) / (k - 1)
        return [
            (float(pts[round(i * step)][0]), float(pts[round(i * step)][1]))
            for i in range(k)
        ]

    a = _sample(drawn)
    b = _sample(guide)
    d_ab = sum(min(math.hypot(px - qx, py - qy) for qx, qy in b) for px, py in a) / len(a)
    d_ba = sum(min(math.hypot(qx - px, qy - py) for px, py in a) for qx, qy in b) / len(b)
    return 0.5 * (d_ab + d_ba)


# ======================================================================
# Player Model & Parsing
# ======================================================================


@dataclass(slots=True)
class FakeArtistPlayer:
    id: str
    name: str
    is_ai: bool
    seat: int
    color: str
    color_name: str
    persona: str = ""


def _parse_players(players: Sequence[Mapping[str, Any]]) -> list[FakeArtistPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")  # noqa: TRY004
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"伪装画家需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

    parsed: list[FakeArtistPlayer] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据格式无效")  # noqa: TRY004

        is_ai = bool(raw.get("is_ai", False))
        explicit_id = str(
            raw.get("id") or raw.get("player_id") or raw.get("seat_id") or ""
        ).strip()
        if explicit_id:
            pid = explicit_id
        else:
            visitor_num = raw.get("visitor_number")
            if not is_ai and is_strict_int(visitor_num):
                pid = f"h_{int(visitor_num)}"
            else:
                pid = f"ai_{idx + 1}" if is_ai else f"p_{idx + 1}"

        if pid in seen_ids:
            raise ValueError(f"玩家 ID 重复：{pid}")
        seen_ids.add(pid)

        raw_seat = raw.get("seat")
        seat_idx = int(raw_seat) if is_strict_int(raw_seat) else idx
        name = _sanitize_text(raw.get("name") or pid, max_len=24) or pid
        persona = _sanitize_text(raw.get("persona") or "", max_len=40)
        color_hex, color_name = PLAYER_INK_COLORS[idx % len(PLAYER_INK_COLORS)]
        parsed.append(
            FakeArtistPlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                seat=seat_idx,
                color=color_hex,
                color_name=color_name,
                persona=persona,
            )
        )
    return parsed


# ======================================================================
# FakeArtistGame (V20 Multi Contract)
# ======================================================================


class FakeArtistGame:
    """Server-authoritative 3-6 player *A Fake Artist Goes to New York* (伪装画家).

    Strict privacy invariants:
    - Before ``phase == "finished"``, ``fake_artist_id`` is ALWAYS ``None`` in
      ``to_dict(viewer_id)`` and every player's public ``role`` is ``None``.
    - Before ``phase == "finished"``, ``secret_word`` is ONLY visible to Real Artists;
      it is strictly ``None`` for the Fake Artist and for spectators.
    - During ``"voting"``, individual vote choices remain secret (only ``has_voted``
      is public and ``my_vote`` is private to ``viewer_id``).
    - Events and status messages NEVER leak ``secret_word`` or ``fake_artist_id``
      until ``phase == "finished"``.
    """

    GAME_TYPE: str = "fake_artist"
    GAME_KIND: str = "multi"
    TITLE_ZH: str = "伪装画家"
    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_PLAYERS: int = DEFAULT_PLAYERS
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: str = normalize_difficulty(difficulty)
        self.mode: str = str(kwargs.get("mode") or "multi").strip() or "multi"
        self._rng: random.Random = random.Random(seed)

        draw_rounds_raw = kwargs.get("draw_rounds", DEFAULT_DRAW_ROUNDS)
        if not is_strict_int(draw_rounds_raw) or not (
            MIN_DRAW_ROUNDS <= int(draw_rounds_raw) <= MAX_DRAW_ROUNDS
        ):
            raise ValueError(
                f"draw_rounds 必须在 {MIN_DRAW_ROUNDS} 到 {MAX_DRAW_ROUNDS} 之间"
            )
        self.draw_rounds: int = int(draw_rounds_raw)

        self._players: list[FakeArtistPlayer] = _parse_players(players)
        self._player_map: dict[str, FakeArtistPlayer] = {p.id: p for p in self._players}

        # Select prompt deterministically if prompt_id / category given
        prompt_id = kwargs.get("prompt_id")
        category = kwargs.get("category")
        if prompt_id is not None and str(prompt_id).strip():
            spec = PROMPTS_BY_ID.get(str(prompt_id).strip())
            if spec is None:
                raise ValueError(f"未知的画题编号：{prompt_id}")
            self._prompt: PromptEntry = spec
        elif category is not None and str(category).strip():
            cat_key = str(category).strip()
            pool = PROMPTS_BY_CATEGORY.get(cat_key)
            if not pool:
                raise ValueError(f"未知的画题分类：{category}")
            self._prompt = self._rng.choice(pool)
        else:
            self._prompt = self._rng.choice(PROMPT_LIBRARY)

        # Assign 1 Fake Artist
        explicit_fake = kwargs.get("fake_artist_id")
        if explicit_fake is not None and str(explicit_fake).strip():
            fid = str(explicit_fake).strip()
            if fid not in self._player_map:
                raise ValueError(f"指定的伪装画家不存在：{fid}")
            self._fake_artist_id: str = fid
        else:
            self._fake_artist_id = self._rng.choice(self._players).id

        # Build 4-option multiple choice for potential fake_guess phase (same category!)
        same_cat_others = [
            p.word
            for p in PROMPTS_BY_CATEGORY[self._prompt.category]
            if p.word != self._prompt.word
        ]
        distractors = self._rng.sample(same_cat_others, k=min(3, len(same_cat_others)))
        options = [self._prompt.word, *distractors]
        self._rng.shuffle(options)
        self._guess_options: list[str] = options

        # Fair randomized starting seat kept consistent across both drawing rounds
        start_offset = self._rng.randrange(len(self._players))
        self._turn_order: list[str] = [
            self._players[(start_offset + i) % len(self._players)].id
            for i in range(len(self._players))
        ]

        self.phase: FakeArtistPhase = "drawing"
        self.finished: bool = False
        self.winner: FakeArtistWinner | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self._seq: int = 0

        self.draw_round: int = 1
        self._turn_index: int = 0
        self._strokes: list[dict[str, Any]] = []
        self._used_guide_indices: set[int] = set()
        self._votes: dict[str, str] = {}
        self._vote_counts: dict[str, int] = {}
        self._accused_player_id: str | None = None
        self._fake_guess: str | None = None
        self._guess_correct: bool | None = None

        first_drawer = self._player_map[self._turn_order[0]]
        self.status_text: str = (
            f"画布已就绪！本题分类「{self._prompt.category}」，共 {self.draw_rounds} 轮作画，"
            f"请 {first_drawer.name} 落笔第 1 笔！"
        )
        self._push_event(
            kind="game_start",
            text=self.status_text,
            category=self._prompt.category,
            draw_rounds=self.draw_rounds,
        )

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _push_event(self, *, kind: str, text: str, **extra: Any) -> dict[str, Any]:
        self._seq += 1
        ev: dict[str, Any] = {
            "seq": self._seq,
            "phase": self.phase,
            "kind": kind,
            "text": text,
            **extra,
        }
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(ev)

    def _get_player(self, pid: str) -> FakeArtistPlayer:
        key = str(pid or "").strip()
        player = self._player_map.get(key)
        if player is None:
            raise ValueError(f"未知的玩家：{pid}")
        return player

    def _current_drawer_id(self) -> str | None:
        if self.phase != "drawing" or self.finished:
            return None
        return self._turn_order[self._turn_index]

    # ------------------------------------------------------------------
    # Mandatory V20 Multi Contract Methods
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "drawing":
            return self._current_drawer_id()
        if self.phase == "voting":
            pending = [p for p in self._players if p.id not in self._votes]
            human = next((p for p in pending if not p.is_ai), None)
            if human is not None:
                return human.id
            return pending[0].id if pending else None
        if self.phase == "fake_guess":
            return self._fake_artist_id
        return None

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        if self.phase == "drawing":
            cur = self._current_drawer_id()
            if cur is not None and self._player_map[cur].is_ai:
                return [cur]
            return []
        if self.phase == "voting":
            return [p.id for p in self._players if p.is_ai and p.id not in self._votes]
        if self.phase == "fake_guess":
            if self._player_map[self._fake_artist_id].is_ai:
                return [self._fake_artist_id]
            return []
        return []

    def takeover_player_as_ai(self, player_id: str) -> bool:
        key = str(player_id or "").strip()
        player = self._player_map.get(key)
        if player is None:
            return False
        if not player.is_ai:
            player.is_ai = True
            self._push_event(
                kind="ai_takeover",
                text=f"{player.name} 已由星灵 AI 接管继续作画。",
                player_id=player.id,
            )
        return True

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("本局伪装画家已经结束")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004

        player = self._get_player(actor_id)
        action = str(payload.get("action") or "").strip().lower()

        if action == "draw_stroke":
            return self._action_draw_stroke(player, payload)
        if action == "vote":
            return self._action_vote(player, payload)
        if action == "guess_word":
            return self._action_guess_word(player, payload)

        raise ValueError(f"不支持的操作类型：{action}")

    def _action_draw_stroke(
        self, player: FakeArtistPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "drawing":
            raise ValueError("当前不在作画阶段")
        expected = self._current_drawer_id()
        if player.id != expected:
            expected_name = self._player_map[expected].name if expected else ""
            raise ValueError(f"当前轮到 {expected_name} 落笔，请稍候")

        points = validate_stroke_points(payload.get("points"))
        width_raw = payload.get("width", DEFAULT_STROKE_WIDTH)
        if not _is_finite_number(width_raw):
            raise ValueError("笔触宽度 width 必须是有效数字")
        width = round(_clamp(float(width_raw), MIN_STROKE_WIDTH, MAX_STROKE_WIDTH), 1)

        stroke_id = len(self._strokes) + 1
        stroke_record = {
            "stroke_id": stroke_id,
            "player_id": player.id,
            "player_name": player.name,
            "round": self.draw_round,
            "color": player.color,
            "color_name": player.color_name,
            "width": width,
            "points": points,
        }
        self._strokes.append(stroke_record)
        self.move_count += 1

        # Advance turn / round
        self._turn_index += 1
        if self._turn_index >= len(self._turn_order):
            self._turn_index = 0
            if self.draw_round < self.draw_rounds:
                self.draw_round += 1
                next_p = self._player_map[self._turn_order[0]]
                self.status_text = (
                    f"{player.name} 完成了第 {self.draw_round - 1} 轮最后一笔！"
                    f"进入第 {self.draw_round}/{self.draw_rounds} 轮，请 {next_p.name} 落笔。"
                )
                ev = self._push_event(
                    kind="stroke_drawn",
                    text=self.status_text,
                    player_id=player.id,
                    stroke_id=stroke_id,
                    draw_round=self.draw_round,
                )
            else:
                self.phase = "voting"
                self.status_text = (
                    f"全员 {self.draw_rounds} 轮共 {len(self._strokes)} 笔全部完成！"
                    "请仔细观察画作，秘密投票指认你心中的伪装画家！"
                )
                ev = self._push_event(
                    kind="voting_open",
                    text=self.status_text,
                    player_id=player.id,
                    stroke_id=stroke_id,
                )
        else:
            next_p = self._player_map[self._turn_order[self._turn_index]]
            self.status_text = (
                f"{player.name}（{player.color_name}）落下了第 {stroke_id} 笔，"
                f"下一位请 {next_p.name} 作画。"
            )
            ev = self._push_event(
                kind="stroke_drawn",
                text=self.status_text,
                player_id=player.id,
                stroke_id=stroke_id,
                draw_round=self.draw_round,
            )

        return {
            "ok": True,
            "action": "draw_stroke",
            "stroke_id": stroke_id,
            "phase": self.phase,
            "event": ev,
        }

    def _action_vote(
        self, player: FakeArtistPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "voting":
            raise ValueError("当前不在秘密投票阶段")
        if player.id in self._votes:
            raise ValueError("你已经完成投票，无法重复投票")

        raw_target = str(
            payload.get("target_id") or payload.get("target_player_id") or ""
        ).strip()
        if not raw_target:
            raise ValueError("投票必须指定嫌疑人 target_id")
        target = self._get_player(raw_target)
        if target.id == player.id:
            raise ValueError("不能把怀疑票投给自己")

        self._votes[player.id] = target.id
        self.move_count += 1

        remaining = len(self._players) - len(self._votes)
        if remaining > 0:
            # STRICT PRIVACY: never mention target in event or status!
            self.status_text = f"{player.name} 已投出秘密怀疑票（还差 {remaining} 人）。"
            ev = self._push_event(
                kind="vote_cast",
                text=self.status_text,
                player_id=player.id,
                remaining=remaining,
            )
            return {
                "ok": True,
                "action": "vote",
                "phase": self.phase,
                "remaining": remaining,
                "event": ev,
            }

        return self._resolve_voting()

    def _resolve_voting(self) -> dict[str, Any]:
        counts: dict[str, int] = {p.id: 0 for p in self._players}
        for target_id in self._votes.values():
            counts[target_id] = counts.get(target_id, 0) + 1
        self._vote_counts = counts

        max_votes = max(counts.values(), default=0)
        top_ids = [p.id for p in self._players if counts[p.id] == max_votes]

        # Strict plurality on the Fake Artist -> caught! Enters dramatic fake_guess phase!
        if len(top_ids) == 1 and top_ids[0] == self._fake_artist_id:
            accused = self._player_map[self._fake_artist_id]
            self._accused_player_id = accused.id
            self.phase = "fake_guess"
            # Note: Do NOT expose secret_word or call out fake_artist_id key in event
            self.status_text = (
                f"票选揭晓！{accused.name} 以最高 {max_votes} 票被全场指认！"
                f"现在进入终极反猜环节：{accused.name} 拥有唯一一次猜出「{self._prompt.category}」秘密画题的翻盘机会！"
            )
            ev = self._push_event(
                kind="fake_caught",
                text=self.status_text,
                accused_player_id=accused.id,
                max_votes=max_votes,
            )
            return {
                "ok": True,
                "action": "vote",
                "phase": self.phase,
                "accused_player_id": accused.id,
                "event": ev,
            }

        # Fake escaped (either someone else got plurality, or vote tied!)
        fake_player = self._player_map[self._fake_artist_id]
        self._accused_player_id = top_ids[0] if len(top_ids) == 1 else None
        self.phase = "finished"
        self.finished = True
        self.winner = "fake"
        self.winner_ids = [self._fake_artist_id]

        if len(top_ids) > 1:
            tied_names = "、".join(self._player_map[pid].name for pid in top_ids)
            reason = f"投票陷入平票僵局（{tied_names} 各得 {max_votes} 票），未能锁定真凶！"
        else:
            wrong_player = self._player_map[top_ids[0]]
            reason = f"大家误将 {wrong_player.name}（{max_votes} 票）当成了替罪羊！"

        self.status_text = (
            f"{reason} 真正的伪装画家是 {fake_player.name}，成功浑水摸鱼获胜！"
            f"（秘密画题：{self._prompt.category} · 「{self._prompt.word}」）"
        )
        ev = self._push_event(
            kind="game_finished",
            text=self.status_text,
            winner="fake",
            winner_ids=list(self.winner_ids),
            fake_artist_id=self._fake_artist_id,
            secret_word=self._prompt.word,
        )
        return {
            "ok": True,
            "action": "vote",
            "phase": self.phase,
            "finished": True,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "event": ev,
        }

    def _action_guess_word(
        self, player: FakeArtistPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "fake_guess":
            raise ValueError("当前不在伪装画家终极反猜阶段")
        if player.id != self._fake_artist_id:
            raise ValueError("只有被指认的伪装画家可以进行终极反猜")

        raw_guess = _sanitize_text(
            payload.get("word") if payload.get("word") is not None else payload.get("guess"),
            max_len=MAX_GUESS_CHARS,
        )
        if not raw_guess:
            raise ValueError("请输入或选择一个猜测的画题词语")

        self.move_count += 1
        self._fake_guess = raw_guess
        is_correct = _norm_word(raw_guess) == _norm_word(self._prompt.word)
        self._guess_correct = is_correct
        self.phase = "finished"
        self.finished = True

        if is_correct:
            self.winner = "fake"
            self.winner_ids = [self._fake_artist_id]
            self.status_text = (
                f"惊天逆转！伪装画家 {player.name} 精准反猜出秘密画题「{self._prompt.word}」，"
                "绝地翻盘独享胜利！"
            )
        else:
            self.winner = "real"
            self.winner_ids = [
                p.id for p in self._players if p.id != self._fake_artist_id
            ]
            self.status_text = (
                f"真画家阵营大获全胜！伪装画家 {player.name} 猜测「{raw_guess}」未能命中，"
                f"正确画题是「{self._prompt.word}」！"
            )

        ev = self._push_event(
            kind="game_finished",
            text=self.status_text,
            winner=self.winner,
            winner_ids=list(self.winner_ids),
            fake_artist_id=self._fake_artist_id,
            fake_guess=raw_guess,
            guess_correct=is_correct,
            secret_word=self._prompt.word,
        )
        return {
            "ok": True,
            "action": "guess_word",
            "phase": self.phase,
            "finished": True,
            "guess_correct": is_correct,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "event": ev,
        }

    # ------------------------------------------------------------------
    # Smart 0-Token AI Artists & Detectives
    # ------------------------------------------------------------------

    def _ai_generate_real_stroke(self) -> list[list[float]]:
        guides = self._prompt.stroke_guides
        available = [i for i in range(len(guides)) if i not in self._used_guide_indices]
        if not available:
            idx = self._rng.randrange(len(guides))
        else:
            # Prefer early structural strokes in round 1, remaining details in round 2
            if self.draw_round == 1:
                idx = available[0] if self._rng.random() < 0.7 else self._rng.choice(available)
            else:
                idx = self._rng.choice(available)
        self._used_guide_indices.add(idx)

        guide = guides[idx]
        # Subtle organic hand tremor scaled by difficulty (harder AI draws cleaner or trickier)
        jitter = {"easy": 0.018, "normal": 0.012, "hard": 0.008}[self.difficulty]
        dx = self._rng.uniform(-jitter, jitter)
        dy = self._rng.uniform(-jitter, jitter)

        points: list[list[float]] = []
        for px, py in guide:
            jx = _clamp(px + dx + self._rng.uniform(-jitter * 0.45, jitter * 0.45), 0.04, 0.96)
            jy = _clamp(py + dy + self._rng.uniform(-jitter * 0.45, jitter * 0.45), 0.04, 0.96)
            points.append([round(jx, 4), round(jy, 4)])
        return points

    def _ai_generate_fake_stroke(self) -> list[list[float]]:
        """Improvise a plausible decoy stroke WITHOUT peeking at secret_word or stroke_guides."""
        spread = {"easy": 0.14, "normal": 0.09, "hard": 0.05}[self.difficulty]
        if not self._strokes:
            # Drawing blind on an empty canvas -> neutral curved arch near center
            cx = self._rng.uniform(0.42, 0.58)
            cy = self._rng.uniform(0.42, 0.58)
            rx = self._rng.uniform(0.14, 0.24)
            ry = self._rng.uniform(0.10, 0.18)
            start = self._rng.uniform(160.0, 210.0)
            stroke = _arc(cx, cy, rx, ry, start, start + self._rng.uniform(110.0, 170.0), steps=10)
            return [[round(x, 4), round(y, 4)] for x, y in stroke]

        # Inspect existing ink bounding box & pick a real stroke anchor to blend near
        all_pts = [pt for st in self._strokes for pt in st["points"]]
        min_x = min(p[0] for p in all_pts)
        max_x = max(p[0] for p in all_pts)
        min_y = min(p[1] for p in all_pts)
        max_y = max(p[1] for p in all_pts)
        cx = 0.5 * (min_x + max_x)
        cy = 0.5 * (min_y + max_y)
        span_x = max(0.12, max_x - min_x)
        span_y = max(0.12, max_y - min_y)

        # Anchor near an existing endpoint + draw a plausible connecting arc/curve
        anchor_stroke = self._rng.choice(self._strokes)["points"]
        anchor = anchor_stroke[0] if self._rng.random() < 0.5 else anchor_stroke[-1]
        p0 = (
            _clamp(anchor[0] + self._rng.uniform(-spread, spread), 0.08, 0.92),
            _clamp(anchor[1] + self._rng.uniform(-spread, spread), 0.08, 0.92),
        )
        p2 = (
            _clamp(cx + self._rng.uniform(-span_x * 0.55, span_x * 0.55), 0.08, 0.92),
            _clamp(cy + self._rng.uniform(-span_y * 0.55, span_y * 0.55), 0.08, 0.92),
        )
        if math.hypot(p2[0] - p0[0], p2[1] - p0[1]) < 0.08:
            dx_inward = 0.16 if p0[0] < 0.5 else -0.16
            dy_inward = 0.12 if p0[1] < 0.5 else -0.12
            p2 = (
                _clamp(p0[0] + dx_inward, 0.08, 0.92),
                _clamp(p0[1] + dy_inward * self._rng.uniform(0.35, 1.0), 0.08, 0.92),
            )
        p1 = (
            _clamp(0.5 * (p0[0] + p2[0]) + self._rng.uniform(-0.10, 0.10), 0.08, 0.92),
            _clamp(0.5 * (p0[1] + p2[1]) + self._rng.uniform(-0.10, 0.10), 0.08, 0.92),
        )
        stroke = _bezier(p0, p1, p2, steps=10)
        return [[round(x, 4), round(y, 4)] for x, y in stroke]

    def _ai_choose_vote(self, ai_id: str) -> str:
        candidates = [p.id for p in self._players if p.id != ai_id]
        if ai_id == self._fake_artist_id:
            # Fake artist frames a plausible scapegoat
            return self._rng.choice(candidates)

        # Real artist evaluates how well each player's strokes fit the true prompt's guides
        noise_scale = {"easy": 0.20, "normal": 0.10, "hard": 0.04}[self.difficulty]
        guides = self._prompt.stroke_guides

        def suspicion(pid: str) -> float:
            p_strokes = [st["points"] for st in self._strokes if st["player_id"] == pid]
            if not p_strokes:
                return 0.5
            avg_dist = sum(
                min(_stroke_distance_to_guide(pts, g) for g in guides)
                for pts in p_strokes
            ) / len(p_strokes)
            return avg_dist + self._rng.uniform(0.0, noise_scale)

        return max(candidates, key=suspicion)

    def _ai_choose_fake_guess(self) -> str:
        """Compare other players' canvas strokes against the 4 same-category candidate words."""
        other_strokes = [
            st["points"]
            for st in self._strokes
            if st["player_id"] != self._fake_artist_id
        ]
        if not other_strokes:
            return self._rng.choice(self._guess_options)

        noise_scale = {"easy": 0.25, "normal": 0.12, "hard": 0.05}[self.difficulty]
        cat_lookup = {p.word: p for p in PROMPTS_BY_CATEGORY[self._prompt.category]}

        def fit_error(word: str) -> float:
            entry = cat_lookup.get(word)
            if entry is None:
                return 1.0
            err = sum(
                min(_stroke_distance_to_guide(pts, g) for g in entry.stroke_guides)
                for pts in other_strokes
            ) / len(other_strokes)
            return err + self._rng.uniform(0.0, noise_scale)

        return min(self._guess_options, key=fit_error)

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        pending = self.pending_ai_ids()
        if not pending:
            return None

        if ai_id is not None:
            target_id = str(ai_id).strip()
            if target_id not in pending:
                return None
        else:
            target_id = pending[0]

        if self.phase == "drawing":
            pts = (
                self._ai_generate_fake_stroke()
                if target_id == self._fake_artist_id
                else self._ai_generate_real_stroke()
            )
            return self.apply_action(
                target_id,
                {"action": "draw_stroke", "points": pts, "width": DEFAULT_STROKE_WIDTH},
            )

        if self.phase == "voting":
            suspect_id = self._ai_choose_vote(target_id)
            return self.apply_action(target_id, {"action": "vote", "target_id": suspect_id})

        if self.phase == "fake_guess":
            guess_word = self._ai_choose_fake_guess()
            return self.apply_action(
                target_id, {"action": "guess_word", "word": guess_word}
            )

        return None

    # ------------------------------------------------------------------
    # Zero-Leak Per-Viewer Snapshot & Result Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        vid = str(viewer_id or "").strip()
        viewer = self._player_map.get(vid)
        revealed = self.finished and self.phase == "finished"
        votes_revealed = self.phase in ("fake_guess", "finished")

        my_role: FakeArtistRole | None = None
        if viewer is not None:
            my_role = "fake" if viewer.id == self._fake_artist_id else "real"

        # STRICT ZERO-LEAK: secret_word hidden from Fake Artist and spectators until finished!
        visible_secret_word: str | None = None
        if revealed or (viewer is not None and viewer.id != self._fake_artist_id):
            visible_secret_word = self._prompt.word

        # STRICT ZERO-LEAK: fake_artist_id hidden from EVERYONE until finished!
        visible_fake_artist_id: str | None = self._fake_artist_id if revealed else None

        current_pid = self.current_turn_player_id()
        if viewer is None or self.finished:
            can_act = False
        elif self.phase == "drawing":
            can_act = viewer.id == self._current_drawer_id()
        elif self.phase == "voting":
            can_act = viewer.id not in self._votes
        elif self.phase == "fake_guess":
            can_act = viewer.id == self._fake_artist_id
        else:
            can_act = False

        strokes_by_player: dict[str, int] = {p.id: 0 for p in self._players}
        for st in self._strokes:
            strokes_by_player[st["player_id"]] = strokes_by_player.get(st["player_id"], 0) + 1

        players_view: list[dict[str, Any]] = []
        for p in self._players:
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "seat": p.seat,
                    "color": p.color,
                    "color_name": p.color_name,
                    "persona": p.persona,
                    "strokes_drawn": strokes_by_player.get(p.id, 0),
                    "has_voted": p.id in self._votes,
                    "votes_received": self._vote_counts.get(p.id, 0) if votes_revealed else None,
                    "voted_for": self._votes.get(p.id) if votes_revealed else None,
                    "role": (
                        ("fake" if p.id == self._fake_artist_id else "real")
                        if revealed
                        else None
                    ),
                    "is_current_turn": (not self.finished and p.id == current_pid),
                    "is_winner": (revealed and p.id in self.winner_ids),
                }
            )

        legal_actions: list[str] = []
        if can_act:
            if self.phase == "drawing":
                legal_actions = ["draw_stroke"]
            elif self.phase == "voting":
                legal_actions = ["vote"]
            elif self.phase == "fake_guess":
                legal_actions = ["guess_word"]

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "viewer_id": vid,
            "my_role": my_role,
            "can_act": can_act,
            "legal_actions": legal_actions,
            "current_turn_player_id": current_pid,
            "pending_ai_ids": self.pending_ai_ids(),
            "category": self._prompt.category,
            "secret_word": visible_secret_word,
            "fake_artist_id": visible_fake_artist_id,
            "accused_player_id": self._accused_player_id if votes_revealed else None,
            "draw_round": self.draw_round,
            "draw_rounds": self.draw_rounds,
            "total_strokes_target": len(self._players) * self.draw_rounds,
            "turn_order": list(self._turn_order),
            "strokes": [
                {
                    "stroke_id": st["stroke_id"],
                    "player_id": st["player_id"],
                    "player_name": st["player_name"],
                    "round": st["round"],
                    "color": st["color"],
                    "color_name": st["color_name"],
                    "width": st["width"],
                    "points": [list(pt) for pt in st["points"]],
                }
                for st in self._strokes
            ],
            "players": players_view,
            "my_vote": self._votes.get(vid) if viewer is not None else None,
            "vote_progress": {
                "voted": len(self._votes),
                "total": len(self._players),
            },
            "vote_counts": dict(self._vote_counts) if votes_revealed else None,
            "guess_options": (
                list(self._guess_options) if self.phase in ("fake_guess", "finished") else None
            ),
            "fake_guess": self._fake_guess if revealed else None,
            "guess_correct": self._guess_correct if revealed else None,
            "reference_strokes": (
                [[[pt[0], pt[1]] for pt in stroke] for stroke in self._prompt.stroke_guides]
                if revealed
                else None
            ),
            "max_points_per_stroke": MAX_POINTS_PER_STROKE,
            "events": [dict(ev) for ev in self.events[-20:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        fake_player = self._player_map[self._fake_artist_id]
        winner_names = [self._player_map[pid].name for pid in self.winner_ids if pid in self._player_map]
        if not self.finished:
            return {
                "winner": None,
                "winner_ids": [],
                "score_text": f"对局进行中（{self.phase}，已落笔 {len(self._strokes)} 笔）",
                "highlights": [f"当前分类：{self._prompt.category}"],
                "move_count": self.move_count,
            }

        if self.winner == "fake":
            if self._guess_correct:
                score_text = f"伪装画家 {fake_player.name} 反猜「{self._prompt.word}」成功，绝地翻盘！"
            else:
                score_text = f"伪装画家 {fake_player.name} 成功隐匿逃脱，独享胜利！"
        else:
            score_text = f"真画家阵营（{'、'.join(winner_names)}）联手识破伪装画家获胜！"

        highlights = [
            f"画题：{self._prompt.category} · 「{self._prompt.word}」",
            f"伪装画家：{fake_player.name}（{fake_player.color_name}）",
            f"全场共完成 {len(self._strokes)} 笔共同创作",
        ]
        if self._fake_guess is not None:
            highlights.append(
                f"终极反猜：「{self._fake_guess}」（{'命中' if self._guess_correct else '未中'}）"
            )

        return {
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "score_text": score_text,
            "highlights": highlights,
            "move_count": self.move_count,
            "category": self._prompt.category,
            "secret_word": self._prompt.word,
            "fake_artist_id": self._fake_artist_id,
        }
