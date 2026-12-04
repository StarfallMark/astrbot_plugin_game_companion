from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from typing import Any, Literal

RelayPhase = Literal["prompt", "draw", "guess", "cinema", "finished"]
RelayStepKind = Literal["prompt", "draw", "guess"]

MIN_PLAYERS = 3
MAX_PLAYERS = 8
CANVAS_WIDTH = 520.0
CANVAS_HEIGHT = 360.0
MAX_STROKES = 140
MAX_POINTS_PER_STROKE = 240
MAX_EVENTS = 80

_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_SAFE_NAMED_COLORS: frozenset[str] = frozenset(
    {
        "black",
        "white",
        "red",
        "orange",
        "yellow",
        "green",
        "blue",
        "purple",
        "pink",
        "brown",
        "gray",
        "grey",
        "cyan",
        "magenta",
        "gold",
        "navy",
        "teal",
        "lime",
    }
)

# 88 curated vivid, hilarious, drawable Chinese prompts
CURATED_PROMPTS: tuple[str, ...] = (
    "戴墨镜骑滑板的橘猫",
    "在火山口吃火锅的企鹅",
    "举着光剑切西瓜的宇航员",
    "被UFO吸走的珍珠奶茶",
    "弹电吉他开演唱会的小幽灵",
    "骑着扫帚送外卖的小女巫",
    "戴皇冠弹钢琴的青蛙王子",
    "背着火箭去上学的小熊",
    "在彩虹上喝奶茶的羊驼",
    "举着雨伞晒太阳的柴犬",
    "戴厨师帽烤蛋糕的胖仓鼠",
    "穿着西装开跑车的鸭子",
    "抱着大西瓜冲浪的柯基",
    "踩着滑板追蝴蝶的刺猬",
    "在月球上放风筝的机器人",
    "给恐龙过生日的魔法师",
    "坐热气球环游世界的鲸鱼",
    "在城堡顶打瞌睡的喷火龙",
    "用星星钓月亮的太空猫",
    "开潜水艇去买菜的外星人",
    "长出翅膀逃跑的草莓蛋糕",
    "戴着墨镜的巨型冰西瓜",
    "在沙漠撑太阳伞的仙人掌",
    "抱着抱枕看电影的白云",
    "在火山旁吃冰淇淋的雪人",
    "弹吉他的微笑太阳公公",
    "挂在彩虹秋千上的月亮船",
    "戴皇冠骑鱼飞行的猫咪",
    "用雨伞当降落伞的企鹅",
    "开着消防车浇花的机器人",
    "举着爱心气球的害羞幽灵",
    "戴墨镜跳街舞的大章鱼",
    "在树屋里喝奶茶的小狐狸",
    "踩在云朵上钓鱼的宇航员",
    "顶着生日蛋糕赛跑的柴犬",
    "拿光剑烤棉花糖的太空熊",
    "骑着大鱼上班的小鸭子",
    "在星星海里冲浪的小企鹅",
    "戴着皇冠吃西瓜的小恐龙",
    "背着花束求婚的铁皮机器人",
    "在城堡门口摆摊卖奶茶的龙",
    "被彩虹套圈套住的UFO",
    "打着彩虹伞散步的小幽灵",
    "用吉他给太阳伴奏的猫咪",
    "戴着墨镜开赛车的青蛙",
    "抱着大树晒太阳的熊猫",
    "在月球表面种花的宇航员",
    "顶着星星皇冠跳舞的鲸鱼",
    "骑滑板送生日蛋糕的柴犬",
    "把火山当暖炉烤手的企鹅",
    "举着超大爱心飞行的火箭",
    "戴墨镜品尝珍珠奶茶的鱼",
    "在花丛中弹吉他的小女巫",
    "坐着西瓜船出海的橘猫",
    "给机器人戴皇冠的小青蛙",
    "在雨伞底下开派对的星星",
    "背着吉他去火星的太空狗",
    "举着光剑守护蛋糕的幽灵",
    "在彩虹桥上飙车的企鹅",
    "抱着月亮打盹的小猫咪",
    "顶着小花发芽的快乐机器人",
    "开着热气球送奶茶的小熊",
    "戴墨镜在海边卖西瓜的鸭子",
    "用星星装饰城堡的小女巫",
    "骑着火箭追流星的柴犬",
    "在雪人头上搭鸟窝的小鸟",
    "给大树撑彩虹伞的宇航员",
    "捧着爱心奶茶表白的青蛙",
    "在UFO甲板上晒日光浴的猫",
    "踩着滑板穿越火山的恐龙",
    "戴皇冠举着光剑的勇敢企鹅",
    "在云端开咖啡馆的小幽灵",
    "抱着吉他泡温泉的橘猫",
    "用西瓜皮当头盔的机器人",
    "在城堡塔楼放烟花的鸭子",
    "骑着扫帚追彩虹的柴犬",
    "背着太阳去露营的小鲸鱼",
    "戴着墨镜切生日蛋糕的熊",
    "举着花朵当话筒唱歌的鱼",
    "在月亮上吃珍珠奶茶火锅",
    "开着胡萝卜跑车的兔子",
    "顶着爱心光环飞奔的柯基",
    "拿雨伞钓起大西瓜的幽灵",
    "在树下给机器人讲故事的猫",
    "戴皇冠踩滑板冲向火箭的狗",
    "把星星装进奶茶杯的宇航员",
    "在海浪上弹电吉他的喷火龙",
    "抱着大眼睛云朵飞行的企鹅",
)

# Comedic telephone-game drift table: (source_keyword, [visual_cousin_replacements])
_COMEDIC_DRIFT_MAP: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("橘猫", ("小老虎", "胖狐狸", "眯眼小狮子", "圆滚滚橘子精")),
    ("猫", ("小老虎", "神秘小狐狸", "长胡子小狗", "圆耳小熊")),
    ("柴犬", ("笑脸小狐狸", "卷尾巴小狼", "开心小柯基")),
    ("柯基", ("短腿小狐狸", "圆屁股小熊", "快乐柴犬")),
    ("狗", ("小狼崽", "大耳朵狐狸", "乖巧小熊")),
    ("企鹅", ("穿燕尾服的鸭子", "胖嘟嘟雪人", "不会飞的小海鸥")),
    ("鸭子", ("大嘴鹅", "小企鹅", "圆滚滚小鸡")),
    ("鱼", ("小鲸鱼", "潜水艇", "会游泳的大香蕉")),
    ("鲸鱼", ("大蓝鱼", "巨型潜水艇", "飘在海上的蓝云朵")),
    ("宇航员", ("戴玻璃罩的潜水员", "白色大白机器人", "圆头外星人")),
    ("机器人", ("方头冰箱精", "电视机超人", "铁皮宇航员")),
    ("幽灵", ("飘在空中的白床单", "会飞的大汤圆", "微笑水母")),
    ("女巫", ("尖帽魔法师", "戴礼帽的稻草人", "骑拖把的厨师")),
    ("恐龙", ("绿色小喷火龙", "大尾巴蜥蜴", "哥斯拉宝宝")),
    ("青蛙", ("大眼外星人", "绿色小恐龙", "开心荷叶精")),
    ("墨镜", ("酷炫防风镜", "神秘黑眼罩", "两块黑巧克力")),
    ("皇冠", ("金色叉子帽", "发光小山峰", "三根大薯条")),
    ("滑板", ("带轮子的面包", "迷你飞毯", "四轮冲浪板")),
    ("光剑", ("荧光棒", "发光大葱", "激光擀面杖")),
    ("西瓜", ("红绿大飞盘", "笑脸小船", "带黑籽的彩虹切片")),
    ("奶茶", ("冒泡泡的魔法药水", "插吸管的垃圾桶", "大杯布丁")),
    ("火锅", ("冒烟的巫婆大锅", "沸腾的洗澡盆", "火山温泉")),
    ("蛋糕", ("冒火苗的大帽子", "三层小城堡", "插蜡烛的汉堡")),
    ("火箭", ("喷火的大铅笔", "飞天胡萝卜", "大号烟花筒")),
    ("UFO", ("发光大草帽", "飞天大盘子", "飘浮汉堡包")),
    ("火山", ("冒烟的大布丁", "着火的金字塔", "发怒的三角形")),
    ("城堡", ("大号蛋糕", "积木皇宫", "方头机器人基地")),
    ("雨伞", ("彩色大蘑菇", "倒扣的大碗", "降落伞")),
    ("吉他", ("大号球拍", "发光平底锅", "带弦的胡萝卜")),
    ("汽车", ("带轮子的吐司", "铁皮甲虫", "飞驰的小房子")),
    ("太阳", ("发光大煎蛋", "金色大向日葵", "爆炸刺猬头")),
    ("月亮", ("金色大香蕉", "发光牛角包", "微笑小船")),
    ("彩虹", ("彩色拱桥", "巨型软糖弯道", "五彩WiFi信号")),
)

_FALLBACK_COLOR_GUESSES: dict[str, tuple[str, ...]] = {
    "warm": (
        "热辣火山口上的神秘小家伙",
        "闪闪发光的太阳派对现场",
        "穿着橙色披风的快乐冒险家",
    ),
    "cool": (
        "深海蓝波里的奇幻漂流记",
        "星夜月光下的神秘外星访客",
        "在冰雪世界滑雪的小勇士",
    ),
    "nature": (
        "森林草地里正在野餐的小精灵",
        "绿意盎然的神奇植物大冒险",
        "顶着大西瓜奔跑的快乐萌物",
    ),
    "neutral": (
        "灵魂画手笔下的抽象派神作",
        "戴着墨镜思考人生的火柴人",
        "正在施展神秘魔法的小家伙",
    ),
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _sanitize_color(raw: Any) -> str:
    if isinstance(raw, str):
        text = raw.strip()
        if _HEX_COLOR_RE.match(text) or text.lower() in _SAFE_NAMED_COLORS:
            return text
    return "#1e293b"


def _downsample_points(
    points: list[list[float]], limit: int
) -> list[list[float]]:
    if len(points) <= limit:
        return points
    if limit <= 1:
        return [points[0]]
    step = (len(points) - 1) / (limit - 1)
    sampled = [points[round(i * step)] for i in range(limit - 1)]
    sampled.append(points[-1])
    return sampled


def sanitize_strokes(raw_strokes: Any) -> list[dict[str, Any]]:
    """Validate, normalize (0..1 or pixel coords -> 520x360), and bound drawing strokes."""
    if not isinstance(raw_strokes, list) or not raw_strokes:
        raise ValueError("画布还是空的，请至少画出一笔再提交")

    parsed_raw: list[tuple[str, float, list[tuple[float, float]]]] = []
    all_normalized = True
    has_positive_coord = False

    for stroke in raw_strokes[:MAX_STROKES]:
        if not isinstance(stroke, dict):
            continue
        pts_raw = stroke.get("points")
        if not isinstance(pts_raw, list) or not pts_raw:
            continue
        color = _sanitize_color(stroke.get("color"))
        width_raw = stroke.get("width", 4.0)
        try:
            width = float(width_raw)
        except (TypeError, ValueError):
            width = 4.0
        if not math.isfinite(width):
            width = 4.0
        width = round(_clamp(width, 1.0, 28.0), 1)

        coords: list[tuple[float, float]] = []
        for pt in pts_raw:
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                x_raw, y_raw = pt[0], pt[1]
            elif isinstance(pt, dict) and "x" in pt and "y" in pt:
                x_raw, y_raw = pt["x"], pt["y"]
            else:
                continue
            try:
                x_val = float(x_raw)
                y_val = float(y_raw)
            except (TypeError, ValueError):
                continue
            if not (math.isfinite(x_val) and math.isfinite(y_val)):
                continue
            if x_val > 1.0 or y_val > 1.0 or x_val < 0.0 or y_val < 0.0:
                all_normalized = False
            if x_val > 0.0 or y_val > 0.0:
                has_positive_coord = True
            coords.append((x_val, y_val))

        if coords:
            parsed_raw.append((color, width, coords))

    if not parsed_raw:
        raise ValueError("画布还是空的，请至少画出一笔再提交")

    use_normalized = all_normalized and has_positive_coord
    cleaned: list[dict[str, Any]] = []
    for color, width, coords in parsed_raw:
        pts: list[list[float]] = []
        for x_val, y_val in coords:
            if use_normalized:
                x_px = x_val * CANVAS_WIDTH
                y_px = y_val * CANVAS_HEIGHT
            else:
                x_px = x_val
                y_px = y_val
            pts.append(
                [
                    round(_clamp(x_px, 0.0, CANVAS_WIDTH), 1),
                    round(_clamp(y_px, 0.0, CANVAS_HEIGHT), 1),
                ]
            )
        pts = _downsample_points(pts, MAX_POINTS_PER_STROKE)
        if len(pts) == 1:
            # Make single-point taps visible as tiny dot strokes
            x0, y0 = pts[0]
            pts.append([round(_clamp(x0 + 0.5, 0.0, CANVAS_WIDTH), 1), y0])
        cleaned.append({"color": color, "width": width, "points": pts})

    return cleaned


# ------------------------------------------------------------------
# Procedural Hand-Drawn Doodle Generator (520x360)
# ------------------------------------------------------------------


def _mk_stroke(
    points: list[tuple[float, float]],
    color: str,
    width: float,
    rng: random.Random,
    *,
    wobble: float = 1.6,
) -> dict[str, Any]:
    out: list[list[float]] = []
    for x, y in points:
        wx = x + rng.uniform(-wobble, wobble)
        wy = y + rng.uniform(-wobble, wobble)
        out.append(
            [
                round(_clamp(wx, 2.0, CANVAS_WIDTH - 2.0), 1),
                round(_clamp(wy, 2.0, CANVAS_HEIGHT - 2.0), 1),
            ]
        )
    return {"color": color, "width": round(width, 1), "points": out}


def _line_pts(
    x0: float, y0: float, x1: float, y1: float, steps: int = 8
) -> list[tuple[float, float]]:
    return [
        (x0 + (x1 - x0) * (i / steps), y0 + (y1 - y0) * (i / steps))
        for i in range(steps + 1)
    ]


def _ellipse_pts(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    *,
    start: float = 0.0,
    end: float = math.tau,
    steps: int = 24,
) -> list[tuple[float, float]]:
    return [
        (
            cx + rx * math.cos(start + (end - start) * (i / steps)),
            cy + ry * math.sin(start + (end - start) * (i / steps)),
        )
        for i in range(steps + 1)
    ]


def _poly_pts(
    vertices: list[tuple[float, float]], closed: bool = True
) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    count = len(vertices)
    pairs = count if closed else count - 1
    for i in range(pairs):
        a = vertices[i]
        b = vertices[(i + 1) % count]
        seg = _line_pts(a[0], a[1], b[0], b[1], steps=4)
        pts.extend(seg if i == 0 else seg[1:])
    return pts


def _star_pts(
    cx: float, cy: float, r_outer: float, r_inner: float, spikes: int = 5
) -> list[tuple[float, float]]:
    verts: list[tuple[float, float]] = []
    for i in range(spikes * 2):
        angle = -math.pi / 2 + i * (math.pi / spikes)
        r = r_outer if i % 2 == 0 else r_inner
        verts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return _poly_pts(verts, closed=True)


def _draw_sun(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    cx, cy = 448.0, 62.0
    strokes.append(_mk_stroke(_ellipse_pts(cx, cy, 26, 26), "#f59e0b", 4.5, rng))
    for i in range(8):
        ang = i * (math.tau / 8)
        strokes.append(
            _mk_stroke(
                _line_pts(
                    cx + 33 * math.cos(ang),
                    cy + 33 * math.sin(ang),
                    cx + 46 * math.cos(ang),
                    cy + 46 * math.sin(ang),
                    steps=4,
                ),
                "#fbbf24",
                3.5,
                rng,
            )
        )
    # Cute smile on sun
    strokes.append(
        _mk_stroke(
            _ellipse_pts(cx, cy + 2, 10, 8, start=0.2, end=math.pi - 0.2, steps=10),
            "#b45309",
            2.5,
            rng,
            wobble=0.8,
        )
    )


def _draw_moon(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    cx, cy = 445.0, 68.0
    outer = _ellipse_pts(cx, cy, 30, 30, start=0.5, end=math.tau - 0.7, steps=18)
    inner = _ellipse_pts(
        cx + 12, cy - 4, 24, 24, start=math.tau - 0.9, end=0.7, steps=14
    )
    strokes.append(_mk_stroke(outer + inner, "#facc15", 4.5, rng))


def _draw_stars(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    spots = [(70.0, 58.0, 16.0), (138.0, 40.0, 11.0), (452.0, 118.0, 14.0)]
    for x, y, r in spots:
        strokes.append(_mk_stroke(_star_pts(x, y, r, r * 0.45), "#fbbf24", 3.2, rng))


def _draw_rainbow(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    colors = ("#ef4444", "#f59e0b", "#10b981", "#3b82f6")
    for idx, col in enumerate(colors):
        r = 195.0 - idx * 14.0
        strokes.append(
            _mk_stroke(
                _ellipse_pts(260.0, 295.0, r, r * 0.72, start=math.pi, end=math.tau, steps=26),
                col,
                6.0,
                rng,
                wobble=1.8,
            )
        )


def _draw_volcano(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    cone = _poly_pts(
        [(52.0, 328.0), (130.0, 148.0), (178.0, 148.0), (242.0, 328.0)], closed=False
    )
    strokes.append(_mk_stroke(cone, "#78350f", 5.5, rng))
    # Lava streams & eruption puffs
    strokes.append(
        _mk_stroke(
            [(134.0, 152.0), (146.0, 185.0), (156.0, 165.0), (172.0, 194.0)],
            "#ef4444",
            5.0,
            rng,
        )
    )
    for dx, dy in [(-18.0, -34.0), (6.0, -52.0), (28.0, -30.0)]:
        strokes.append(
            _mk_stroke(
                _ellipse_pts(154.0 + dx, 140.0 + dy, 16, 12, steps=14),
                "#f97316",
                4.0,
                rng,
            )
        )


def _draw_castle(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    base = _poly_pts(
        [(54.0, 315.0), (54.0, 190.0), (174.0, 190.0), (174.0, 315.0)], closed=True
    )
    strokes.append(_mk_stroke(base, "#6366f1", 4.5, rng))
    for tx in (54.0, 114.0, 152.0):
        roof = _poly_pts(
            [(tx, 190.0), (tx + 14.0, 145.0), (tx + 28.0, 190.0)], closed=True
        )
        strokes.append(_mk_stroke(roof, "#ec4899", 4.0, rng))
    gate = _ellipse_pts(114.0, 315.0, 22, 34, start=math.pi, end=math.tau, steps=14)
    strokes.append(_mk_stroke(gate, "#312e81", 4.0, rng))


def _draw_tree(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    strokes.append(_mk_stroke(_line_pts(92.0, 326.0, 92.0, 215.0), "#92400e", 10.0, rng))
    for cx, cy, r in [(92.0, 175.0, 40.0), (65.0, 198.0, 28.0), (118.0, 198.0, 28.0)]:
        strokes.append(_mk_stroke(_ellipse_pts(cx, cy, r, r * 0.85, steps=18), "#16a34a", 5.0, rng))


def _draw_flower(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    cx, cy = 425.0, 220.0
    strokes.append(_mk_stroke(_line_pts(cx, cy + 20, cx, 325.0), "#16a34a", 4.5, rng))
    for i in range(5):
        ang = i * (math.tau / 5)
        strokes.append(
            _mk_stroke(
                _ellipse_pts(cx + 22 * math.cos(ang), cy + 22 * math.sin(ang), 14, 14, steps=14),
                "#ec4899",
                3.8,
                rng,
            )
        )
    strokes.append(_mk_stroke(_ellipse_pts(cx, cy, 12, 12, steps=14), "#facc15", 5.0, rng))


def _draw_waves(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    for row_y in (306.0, 328.0):
        pts = [
            (25.0 + i * 24.0, row_y + (9.0 if i % 2 == 0 else -9.0))
            for i in range(20)
        ]
        strokes.append(_mk_stroke(pts, "#0ea5e9", 4.5, rng, wobble=1.2))


def _draw_cat(strokes: list[dict[str, Any]], rng: random.Random, *, orange: bool = True) -> None:
    col = "#f97316" if orange else "#475569"
    # Body & head
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 250.0, 44, 52), col, 5.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 162.0, 48, 42), col, 5.0, rng))
    # Pointy ears
    strokes.append(
        _mk_stroke(_poly_pts([(220.0, 136.0), (224.0, 96.0), (248.0, 124.0)]), col, 4.5, rng)
    )
    strokes.append(
        _mk_stroke(_poly_pts([(300.0, 136.0), (296.0, 96.0), (272.0, 124.0)]), col, 4.5, rng)
    )
    # Eyes, nose, whiskers
    strokes.append(_mk_stroke(_ellipse_pts(244.0, 158.0, 4, 5, steps=10), "#0f172a", 4.0, rng, wobble=0.6))
    strokes.append(_mk_stroke(_ellipse_pts(276.0, 158.0, 4, 5, steps=10), "#0f172a", 4.0, rng, wobble=0.6))
    strokes.append(_mk_stroke(_poly_pts([(255.0, 170.0), (265.0, 170.0), (260.0, 176.0)]), "#ec4899", 3.5, rng, wobble=0.6))
    for side in (-1, 1):
        for dy in (-5.0, 5.0):
            strokes.append(
                _mk_stroke(
                    _line_pts(260.0 + side * 26, 172.0 + dy, 260.0 + side * 66, 168.0 + dy * 1.8, steps=5),
                    "#334155",
                    2.6,
                    rng,
                )
            )
    # Curly tail
    strokes.append(
        _mk_stroke(
            [(304.0, 268.0), (344.0, 254.0), (358.0, 224.0), (344.0, 200.0)],
            col,
            5.5,
            rng,
        )
    )


def _draw_dog(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    col = "#d97706"
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 252.0, 50, 44), col, 5.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 164.0, 46, 42), col, 5.0, rng))
    # Floppy ears
    strokes.append(_mk_stroke(_ellipse_pts(210.0, 164.0, 15, 32), "#92400e", 4.5, rng))
    strokes.append(_mk_stroke(_ellipse_pts(310.0, 164.0, 15, 32), "#92400e", 4.5, rng))
    # Eyes, snout & happy tongue
    strokes.append(_mk_stroke(_ellipse_pts(245.0, 154.0, 4, 4, steps=8), "#0f172a", 4.0, rng, wobble=0.5))
    strokes.append(_mk_stroke(_ellipse_pts(275.0, 154.0, 4, 4, steps=8), "#0f172a", 4.0, rng, wobble=0.5))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 172.0, 8, 6, steps=10), "#0f172a", 4.5, rng, wobble=0.6))
    strokes.append(
        _mk_stroke(
            _ellipse_pts(260.0, 186.0, 7, 10, start=0.0, end=math.pi, steps=10),
            "#f43f5e",
            4.0,
            rng,
            wobble=0.7,
        )
    )
    # Wagging tail
    strokes.append(_mk_stroke([(310.0, 245.0), (344.0, 224.0), (350.0, 202.0)], col, 5.0, rng))


def _draw_penguin(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    # Plump black body + white belly
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 214.0, 56, 78), "#1e293b", 6.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 228.0, 36, 54), "#94a3b8", 3.5, rng))
    # Flippers
    strokes.append(_mk_stroke(_ellipse_pts(198.0, 216.0, 16, 36), "#1e293b", 4.5, rng))
    strokes.append(_mk_stroke(_ellipse_pts(322.0, 216.0, 16, 36), "#1e293b", 4.5, rng))
    # Eyes & orange beak
    strokes.append(_mk_stroke(_ellipse_pts(244.0, 166.0, 5, 5, steps=10), "#0f172a", 4.0, rng, wobble=0.5))
    strokes.append(_mk_stroke(_ellipse_pts(276.0, 166.0, 5, 5, steps=10), "#0f172a", 4.0, rng, wobble=0.5))
    strokes.append(
        _mk_stroke(_poly_pts([(248.0, 182.0), (272.0, 182.0), (260.0, 198.0)]), "#f97316", 4.5, rng)
    )
    # Feet
    strokes.append(_mk_stroke(_ellipse_pts(238.0, 294.0, 16, 8, steps=12), "#f97316", 4.5, rng))
    strokes.append(_mk_stroke(_ellipse_pts(282.0, 294.0, 16, 8, steps=12), "#f97316", 4.5, rng))


def _draw_fish(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    strokes.append(_mk_stroke(_ellipse_pts(245.0, 200.0, 74, 46), "#0ea5e9", 5.0, rng))
    strokes.append(
        _mk_stroke(_poly_pts([(315.0, 200.0), (366.0, 158.0), (366.0, 242.0)]), "#0284c7", 5.0, rng)
    )
    strokes.append(_mk_stroke(_ellipse_pts(206.0, 190.0, 7, 7, steps=10), "#0f172a", 4.0, rng, wobble=0.5))
    for bx, by, br in [(152.0, 164.0, 8.0), (134.0, 134.0, 11.0), (156.0, 108.0, 6.0)]:
        strokes.append(_mk_stroke(_ellipse_pts(bx, by, br, br, steps=12), "#38bdf8", 3.0, rng))


def _draw_rocket(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    body = _poly_pts(
        [(260.0, 72.0), (298.0, 142.0), (298.0, 248.0), (222.0, 248.0), (222.0, 142.0)],
        closed=True,
    )
    strokes.append(_mk_stroke(body, "#3b82f6", 5.0, rng))
    # Window & fins
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 168.0, 18, 18, steps=16), "#38bdf8", 4.5, rng))
    strokes.append(_mk_stroke(_poly_pts([(222.0, 210.0), (186.0, 266.0), (222.0, 248.0)]), "#ef4444", 4.5, rng))
    strokes.append(_mk_stroke(_poly_pts([(298.0, 210.0), (334.0, 266.0), (298.0, 248.0)]), "#ef4444", 4.5, rng))
    # Exhaust flame
    strokes.append(
        _mk_stroke(
            _poly_pts([(236.0, 252.0), (260.0, 318.0), (284.0, 252.0)], closed=False),
            "#f97316",
            6.0,
            rng,
        )
    )


def _draw_ufo(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    # Dome + saucer
    strokes.append(
        _mk_stroke(_ellipse_pts(260.0, 128.0, 48, 34, start=math.pi, end=math.tau, steps=18), "#38bdf8", 4.5, rng)
    )
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 134.0, 92, 24, steps=24), "#6366f1", 5.0, rng))
    # Tractor beam
    strokes.append(_mk_stroke(_line_pts(222.0, 158.0, 174.0, 312.0), "#a855f7", 3.5, rng))
    strokes.append(_mk_stroke(_line_pts(298.0, 158.0, 346.0, 312.0), "#a855f7", 3.5, rng))


def _draw_astronaut(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    # Helmet & visor
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 146.0, 46, 44), "#475569", 5.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 148.0, 30, 22), "#0ea5e9", 4.5, rng))
    # Spacesuit torso & limbs
    torso = _poly_pts([(224.0, 194.0), (296.0, 194.0), (290.0, 272.0), (230.0, 272.0)])
    strokes.append(_mk_stroke(torso, "#64748b", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(224.0, 210.0, 182.0, 236.0), "#64748b", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(296.0, 210.0, 340.0, 188.0), "#64748b", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(242.0, 272.0, 234.0, 316.0), "#64748b", 5.5, rng))
    strokes.append(_mk_stroke(_line_pts(278.0, 272.0, 286.0, 316.0), "#64748b", 5.5, rng))


def _draw_ghost(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    arch = _ellipse_pts(260.0, 175.0, 56, 66, start=math.pi, end=math.tau, steps=20)
    skirt = [
        (316.0, 175.0),
        (316.0, 275.0),
        (296.0, 255.0),
        (278.0, 278.0),
        (260.0, 255.0),
        (242.0, 278.0),
        (224.0, 255.0),
        (204.0, 275.0),
        (204.0, 175.0),
    ]
    strokes.append(_mk_stroke(arch + skirt, "#8b5cf6", 5.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(242.0, 172.0, 7, 10, steps=12), "#1e1b4b", 4.5, rng, wobble=0.6))
    strokes.append(_mk_stroke(_ellipse_pts(278.0, 172.0, 7, 10, steps=12), "#1e1b4b", 4.5, rng, wobble=0.6))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 202.0, 10, 13, steps=12), "#ec4899", 4.0, rng, wobble=0.7))


def _draw_robot(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    # Antenna
    strokes.append(_mk_stroke(_line_pts(260.0, 92.0, 260.0, 122.0), "#64748b", 4.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 84.0, 8, 8, steps=10), "#ef4444", 4.5, rng))
    # Box head & body
    head = _poly_pts([(216.0, 122.0), (304.0, 122.0), (304.0, 188.0), (216.0, 188.0)])
    body = _poly_pts([(212.0, 196.0), (308.0, 196.0), (308.0, 282.0), (212.0, 282.0)])
    strokes.append(_mk_stroke(head, "#3b82f6", 5.0, rng))
    strokes.append(_mk_stroke(body, "#2563eb", 5.0, rng))
    # Glowing eyes & grill mouth
    strokes.append(_mk_stroke(_ellipse_pts(240.0, 150.0, 8, 8, steps=10), "#facc15", 4.5, rng))
    strokes.append(_mk_stroke(_ellipse_pts(280.0, 150.0, 8, 8, steps=10), "#facc15", 4.5, rng))
    strokes.append(_mk_stroke(_line_pts(238.0, 172.0, 282.0, 172.0), "#0f172a", 3.5, rng))
    # Arms & legs
    strokes.append(_mk_stroke(_line_pts(212.0, 214.0, 174.0, 240.0), "#64748b", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(308.0, 214.0, 346.0, 240.0), "#64748b", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(238.0, 282.0, 238.0, 322.0), "#64748b", 5.5, rng))
    strokes.append(_mk_stroke(_line_pts(282.0, 282.0, 282.0, 322.0), "#64748b", 5.5, rng))


def _draw_car(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    chassis = _poly_pts(
        [
            (142.0, 256.0),
            (154.0, 206.0),
            (204.0, 200.0),
            (226.0, 158.0),
            (306.0, 158.0),
            (334.0, 202.0),
            (382.0, 212.0),
            (386.0, 256.0),
        ]
    )
    strokes.append(_mk_stroke(chassis, "#ef4444", 5.5, rng))
    strokes.append(_mk_stroke(_ellipse_pts(202.0, 266.0, 24, 24), "#1e293b", 6.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(332.0, 266.0, 24, 24), "#1e293b", 6.0, rng))


def _draw_watermelon(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    cx, cy = 374.0, 246.0
    rind = _ellipse_pts(cx, cy, 62, 52, start=0.0, end=math.pi, steps=20)
    strokes.append(_mk_stroke(rind, "#16a34a", 7.0, rng))
    flesh = _ellipse_pts(cx, cy, 52, 42, start=0.0, end=math.pi, steps=18)
    strokes.append(_mk_stroke([(cx - 52, cy)] + flesh + [(cx + 52, cy)], "#ef4444", 5.0, rng))
    for sx, sy in [(cx - 22, cy + 16), (cx, cy + 24), (cx + 22, cy + 16)]:
        strokes.append(_mk_stroke(_ellipse_pts(sx, sy, 3, 5, steps=8), "#0f172a", 3.5, rng, wobble=0.4))


def _draw_milk_tea(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    cup = _poly_pts([(218.0, 178.0), (302.0, 178.0), (288.0, 298.0), (232.0, 298.0)])
    strokes.append(_mk_stroke(cup, "#d97706", 5.0, rng))
    # Lid & straw
    strokes.append(_mk_stroke(_line_pts(210.0, 178.0, 310.0, 178.0), "#92400e", 6.0, rng))
    strokes.append(_mk_stroke(_line_pts(266.0, 178.0, 286.0, 108.0), "#ec4899", 7.0, rng))
    # Tapioca pearls
    for px, py in [(245.0, 282.0), (260.0, 286.0), (274.0, 281.0), (252.0, 268.0), (268.0, 268.0)]:
        strokes.append(_mk_stroke(_ellipse_pts(px, py, 5, 5, steps=8), "#1e293b", 4.5, rng, wobble=0.5))


def _draw_cake(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    base = _poly_pts([(336.0, 232.0), (444.0, 232.0), (444.0, 298.0), (336.0, 298.0)])
    strokes.append(_mk_stroke(base, "#f472b6", 5.0, rng))
    # Candles & flames
    for cx in (364.0, 390.0, 416.0):
        strokes.append(_mk_stroke(_line_pts(cx, 232.0, cx, 198.0), "#38bdf8", 4.5, rng))
        strokes.append(_mk_stroke(_ellipse_pts(cx, 188.0, 5, 8, steps=10), "#f59e0b", 4.0, rng, wobble=0.5))


def _draw_sunglasses(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    left = _poly_pts([(226.0, 148.0), (254.0, 148.0), (252.0, 166.0), (228.0, 166.0)])
    right = _poly_pts([(266.0, 148.0), (294.0, 148.0), (292.0, 166.0), (268.0, 166.0)])
    strokes.append(_mk_stroke(left, "#0f172a", 5.5, rng, wobble=0.8))
    strokes.append(_mk_stroke(right, "#0f172a", 5.5, rng, wobble=0.8))
    strokes.append(_mk_stroke(_line_pts(254.0, 154.0, 266.0, 154.0, steps=3), "#0f172a", 4.0, rng, wobble=0.5))


def _draw_crown(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    pts = _poly_pts(
        [
            (226.0, 112.0),
            (222.0, 74.0),
            (244.0, 94.0),
            (260.0, 66.0),
            (276.0, 94.0),
            (298.0, 74.0),
            (294.0, 112.0),
        ]
    )
    strokes.append(_mk_stroke(pts, "#eab308", 5.0, rng))


def _draw_umbrella(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    canopy = _ellipse_pts(354.0, 134.0, 62, 42, start=math.pi, end=math.tau, steps=18)
    strokes.append(_mk_stroke(canopy + [(292.0, 134.0)], "#ec4899", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(354.0, 134.0, 354.0, 224.0), "#334155", 4.0, rng))
    hook = _ellipse_pts(344.0, 224.0, 10, 10, start=0.0, end=math.pi, steps=10)
    strokes.append(_mk_stroke(hook, "#334155", 4.0, rng))


def _draw_skateboard(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    strokes.append(_mk_stroke([(176.0, 306.0), (200.0, 314.0), (320.0, 314.0), (344.0, 306.0)], "#10b981", 6.5, rng))
    strokes.append(_mk_stroke(_ellipse_pts(218.0, 326.0, 10, 10, steps=12), "#1e293b", 5.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(302.0, 326.0, 10, 10, steps=12), "#1e293b", 5.0, rng))


def _draw_lightsaber(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    strokes.append(_mk_stroke(_line_pts(326.0, 206.0, 344.0, 184.0, steps=4), "#475569", 7.0, rng))
    strokes.append(_mk_stroke(_line_pts(344.0, 184.0, 424.0, 88.0, steps=10), "#22d3ee", 7.5, rng))


def _draw_guitar(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    strokes.append(_mk_stroke(_ellipse_pts(350.0, 232.0, 28, 34, steps=16), "#e11d48", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(364.0, 204.0, 422.0, 132.0, steps=8), "#92400e", 6.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(350.0, 232.0, 8, 8, steps=10), "#0f172a", 3.5, rng))


def _draw_heart(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    pts: list[tuple[float, float]] = []
    for i in range(29):
        t = i * (math.tau / 28)
        x = 16.0 * (math.sin(t) ** 3)
        y = -(
            13.0 * math.cos(t)
            - 5.0 * math.cos(2 * t)
            - 2.0 * math.cos(3 * t)
            - math.cos(4 * t)
        )
        pts.append((398.0 + x * 2.2, 140.0 + y * 2.2))
    strokes.append(_mk_stroke(pts, "#f43f5e", 5.0, rng))


def _draw_eyes(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    for cx in (225.0, 295.0):
        strokes.append(_mk_stroke(_ellipse_pts(cx, 175.0, 28, 36, steps=18), "#1e293b", 4.5, rng))
        strokes.append(_mk_stroke(_ellipse_pts(cx + 5, 178.0, 12, 14, steps=12), "#0ea5e9", 6.0, rng))


def _draw_fallback_character(strokes: list[dict[str, Any]], rng: random.Random) -> None:
    # Expressive hand-drawn cute stick figure waving cheerfully
    strokes.append(_mk_stroke(_ellipse_pts(260.0, 132.0, 34, 34), "#3b82f6", 5.0, rng))
    strokes.append(_mk_stroke(_ellipse_pts(248.0, 126.0, 4, 4, steps=8), "#0f172a", 4.0, rng, wobble=0.5))
    strokes.append(_mk_stroke(_ellipse_pts(272.0, 126.0, 4, 4, steps=8), "#0f172a", 4.0, rng, wobble=0.5))
    strokes.append(
        _mk_stroke(
            _ellipse_pts(260.0, 136.0, 14, 10, start=0.2, end=math.pi - 0.2, steps=10),
            "#ef4444",
            3.5,
            rng,
        )
    )
    strokes.append(_mk_stroke(_line_pts(260.0, 166.0, 260.0, 256.0), "#3b82f6", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(260.0, 194.0, 206.0, 172.0), "#3b82f6", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(260.0, 194.0, 318.0, 162.0), "#3b82f6", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(260.0, 256.0, 224.0, 314.0), "#3b82f6", 5.0, rng))
    strokes.append(_mk_stroke(_line_pts(260.0, 256.0, 296.0, 314.0), "#3b82f6", 5.0, rng))
    _draw_stars(strokes, rng)


def generate_ai_doodle(
    prompt_text: str, rng: random.Random | None = None
) -> list[dict[str, Any]]:
    """Generate a recognizable multi-color hand-drawn doodle in 520x360 coordinates."""
    local_rng = rng if rng is not None else random.Random()
    text = str(prompt_text or "")
    strokes: list[dict[str, Any]] = []

    # 1. Background / Scenery layer
    if any(k in text for k in ("彩虹",)):
        _draw_rainbow(strokes, local_rng)
    if any(k in text for k in ("太阳", "日光", "晒太阳")):
        _draw_sun(strokes, local_rng)
    if any(k in text for k in ("月",)):
        _draw_moon(strokes, local_rng)
    if any(k in text for k in ("星", "太空", "宇宙", "流星")):
        _draw_stars(strokes, local_rng)
    if "火山" in text:
        _draw_volcano(strokes, local_rng)
    if "城堡" in text:
        _draw_castle(strokes, local_rng)
    if any(k in text for k in ("树", "仙人掌", "森林")):
        _draw_tree(strokes, local_rng)
    if any(k in text for k in ("花",)):
        _draw_flower(strokes, local_rng)
    if any(k in text for k in ("海", "冲浪", "潜水")):
        _draw_waves(strokes, local_rng)

    # 2. Primary Subject layer (choose the strongest matching centerpiece)
    drew_subject = False
    if any(k in text for k in ("猫", "虎", "狮", "狐狸")):
        _draw_cat(strokes, local_rng, orange=("橘" in text or "虎" in text or "狐" in text))
        drew_subject = True
    elif any(k in text for k in ("狗", "柴犬", "柯基", "熊", "羊驼", "仓鼠", "兔")):
        _draw_dog(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("企鹅", "鸭", "青蛙", "雪人", "鸟")):
        _draw_penguin(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("鱼", "鲸", "章鱼")):
        _draw_fish(strokes, local_rng)
        drew_subject = True
    elif "火箭" in text:
        _draw_rocket(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("UFO", "ufo", "飞碟")):
        _draw_ufo(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("宇航员", "外星人", "魔法师")):
        _draw_astronaut(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("幽灵", "女巫", "云")):
        _draw_ghost(strokes, local_rng)
        drew_subject = True
    elif "机器人" in text:
        _draw_robot(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("汽车", "跑车", "赛车", "公交", "消防车")):
        _draw_car(strokes, local_rng)
        drew_subject = True
    elif any(k in text for k in ("奶茶", "火锅", "冰淇淋")):
        _draw_milk_tea(strokes, local_rng)
        drew_subject = True
    elif "眼睛" in text:
        _draw_eyes(strokes, local_rng)
        drew_subject = True

    # 3. Prop / Accessory layer
    if "墨镜" in text:
        _draw_sunglasses(strokes, local_rng)
    if "皇冠" in text:
        _draw_crown(strokes, local_rng)
    if "伞" in text:
        _draw_umbrella(strokes, local_rng)
    if any(k in text for k in ("滑板", "飙车")):
        _draw_skateboard(strokes, local_rng)
    if "光剑" in text:
        _draw_lightsaber(strokes, local_rng)
    if any(k in text for k in ("吉他", "钢琴")):
        _draw_guitar(strokes, local_rng)
    if "西瓜" in text:
        _draw_watermelon(strokes, local_rng)
        drew_subject = True
    if "蛋糕" in text:
        _draw_cake(strokes, local_rng)
        drew_subject = True
    if any(k in text for k in ("心", "爱")):
        _draw_heart(strokes, local_rng)
        drew_subject = True

    if not drew_subject:
        _draw_fallback_character(strokes, local_rng)

    return strokes[:MAX_STROKES]


def _classify_palette(strokes: list[dict[str, Any]]) -> str:
    warm = 0
    cool = 0
    nature = 0
    for st in strokes:
        col = str(st.get("color", "")).lower()
        if any(k in col for k in ("#ef", "#f9", "#f5", "#fb", "#fa", "#ea", "#e1", "#f4", "red", "orange", "yellow")):
            warm += 1
        elif any(k in col for k in ("#3b", "#0e", "#02", "#38", "#63", "#8b", "#a8", "#25", "#22", "blue", "purple", "cyan")):
            cool += 1
        elif any(k in col for k in ("#16", "#10", "green", "lime", "teal")):
            nature += 1
    if warm >= cool and warm >= nature and warm > 0:
        return "warm"
    if cool >= warm and cool >= nature and cool > 0:
        return "cool"
    if nature > 0:
        return "nature"
    return "neutral"


def generate_ai_guess(
    strokes: list[dict[str, Any]],
    *,
    source_hint: str = "",
    rng: random.Random | None = None,
) -> str:
    """Inspect strokes + apply ~50% playful comedic telephone-game drift."""
    local_rng = rng if rng is not None else random.Random()
    hint = source_hint.strip()

    if hint:
        # ~50% chance to inject hilarious visual telephone-game drift
        if local_rng.random() < 0.55:
            drifted = hint
            replacements_done = 0
            candidates = list(_COMEDIC_DRIFT_MAP)
            local_rng.shuffle(candidates)
            for keyword, cousins in candidates:
                if keyword in drifted:
                    drifted = drifted.replace(keyword, local_rng.choice(cousins), 1)
                    replacements_done += 1
                    if replacements_done >= 1 and local_rng.random() < 0.65:
                        break
            if replacements_done > 0 and drifted != hint:
                return drifted[:40]
            # Subtle comedic suffix/prefix riff if no table keyword matched
            prefixes = ("疑似", "酷炫版", "超萌", "认真营业的", "神秘")
            return f"{local_rng.choice(prefixes)}{hint}"[:40]

        # Otherwise accurate-ish guess with slight phrasing remix
        if len(strokes) <= 3:
            return f"极简风的{hint}"[:40]
        return hint[:40]

    # Pure visual fallback when no prior text hint exists
    palette = _classify_palette(strokes)
    return local_rng.choice(_FALLBACK_COLOR_GUESSES[palette])


# ------------------------------------------------------------------
# Core Relay Data Structures
# ------------------------------------------------------------------


@dataclass(slots=True)
class RelaySeat:
    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    last_action: str = ""


@dataclass(slots=True)
class RelayEntry:
    step_index: int
    kind: RelayStepKind
    author_seat_id: str
    author_name: str
    text: str = ""
    strokes: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "kind": self.kind,
            "author_seat_id": self.author_seat_id,
            "author_name": self.author_name,
            "text": self.text,
            "strokes": self.strokes,
        }


@dataclass(slots=True)
class RelayChain:
    chain_index: int
    owner_seat_id: str
    owner_name: str
    entries: list[RelayEntry] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "chain_index": self.chain_index,
            "owner_seat_id": self.owner_seat_id,
            "owner_name": self.owner_name,
            "entries": [entry.as_dict() for entry in self.entries],
        }


def _parse_seats(players: list[dict[str, Any]]) -> list[RelaySeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"灵魂画手传声筒需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[RelaySeat] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(players):
        if not isinstance(raw, dict) or not str(raw.get("seat_id") or "").strip():
            raise ValueError(f"第 {index + 1} 位玩家缺少有效的 seat_id")
        seat_id = str(raw.get("seat_id") or "").strip()
        if seat_id in seen_ids:
            raise ValueError(f"座位编号重复：{seat_id}")
        seen_ids.add(seat_id)
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"座位 {seat_id} 的 visitor_number 无效")
        name = str(raw.get("name") or seat_id).strip() or seat_id
        is_ai = bool(raw.get("is_ai", False))
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            RelaySeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class DrawRelayGame:
    """Server-authoritative 3–8 player 《灵魂画手传声筒》 (Gartic Phone) engine.

    Privacy invariants:
    - During ``prompt``, ``draw``, and ``guess`` phases, ``chains`` is NEVER exposed.
    - Each player sees ONLY ``my_task`` (the single previous entry of their currently
      assigned chain); spectators (``viewer_number=None``) receive ``my_task=None``.
    - Full chains are revealed ONLY once ``phase`` enters ``cinema`` or ``finished``.
    """

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        total_steps: int = 0,
        seed: int | None = None,
    ) -> None:
        self.seats: list[RelaySeat] = _parse_seats(players)
        self._seat_map: dict[str, RelaySeat] = {s.seat_id: s for s in self.seats}
        self._seat_index_map: dict[str, int] = {
            s.seat_id: idx for idx, s in enumerate(self.seats)
        }
        self._rng: random.Random = random.Random(seed)

        n = len(self.seats)
        if total_steps == 0:
            # Clamp min(n, 5) to odd number 3 or 5 so chains always end on a Guess
            self.total_steps: int = 5 if min(n, 5) >= 5 else 3
        else:
            if (
                not _is_strict_int(total_steps)
                or total_steps < 3
                or total_steps > 9
                or total_steps % 2 == 0
            ):
                raise ValueError("接力总步数必须是 3 到 9 之间的奇数（或 0 自动决定）")
            self.total_steps = int(total_steps)

        self.chains: list[RelayChain] = [
            RelayChain(
                chain_index=idx,
                owner_seat_id=seat.seat_id,
                owner_name=seat.name,
            )
            for idx, seat in enumerate(self.seats)
        ]

        self.step_index: int = 0
        self.phase: RelayPhase = "prompt"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""

        self._step_submissions: dict[str, RelayEntry] = {}
        self._used_prompts: set[str] = set()

        self.cinema_chain_index: int = 0
        self.cinema_step_index: int = 0

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        self.summary: str = (
            f"第 1/{self.total_steps} 步：请所有玩家写下一句脑洞出题词！"
        )
        self._record_event(
            {
                "kind": "step_start",
                "step_index": 0,
                "step_kind": "prompt",
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Shared Contract Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def step_kind_for(step_index: int) -> RelayStepKind:
        if step_index == 0:
            return "prompt"
        return "draw" if step_index % 2 == 1 else "guess"

    @property
    def step_kind(self) -> str:
        if self.phase in {"cinema", "finished"}:
            return self.phase
        return self.step_kind_for(self.step_index)

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished:
            return []
        return [
            s.visitor_number
            for s in self.seats
            if s.visitor_number is not None
        ]

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished:
            return False
        if visitor_number is not None:
            if not _is_strict_int(visitor_number):
                return False
            return int(visitor_number) in self.winning_visitor_numbers()
        return True

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> RelaySeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> RelaySeat | None:
        if viewer_number is None or not _is_strict_int(viewer_number):
            return None
        num = int(viewer_number)
        for seat in self.seats:
            if seat.visitor_number == num:
                return seat
        return None

    def _chain_index_for_seat(self, seat_id: str, step_index: int) -> int:
        n = len(self.seats)
        seat_idx = self._seat_index_map[seat_id]
        # Chain c goes to seat (c + k) % n  <=>  seat s receives chain (s - k) % n
        return (seat_idx - step_index) % n

    def _emit_fx(self, kind: str, **payload: Any) -> dict[str, Any]:
        self._fx_seq += 1
        fx: dict[str, Any] = {"id": self._fx_seq, "kind": kind, **payload}
        self.last_fx = fx
        return fx

    def _record_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self.seq += 1
        entry = {"seq": self.seq, **event}
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(entry)

    def _commit_submission(self, seat: RelaySeat, entry: RelayEntry) -> dict[str, Any]:
        chain_idx = self._chain_index_for_seat(seat.seat_id, self.step_index)
        self.chains[chain_idx].entries.append(entry)
        self._step_submissions[seat.seat_id] = entry

        action_labels = {
            "prompt": "已提交出题词",
            "draw": "已交卷灵魂画作",
            "guess": "已提交猜词",
        }
        seat.last_action = action_labels[entry.kind]

        submitted_count = len(self._step_submissions)
        total_seats = len(self.seats)
        event = self._record_event(
            {
                "kind": "submit",
                "step_index": self.step_index,
                "step_kind": entry.kind,
                "seat_id": seat.seat_id,
                "name": seat.name,
                "submitted_count": submitted_count,
                "total_seats": total_seats,
                "text": f"{seat.name} {seat.last_action}（{submitted_count}/{total_seats}）",
            }
        )
        self._emit_fx(
            "relay_submit",
            seat_id=seat.seat_id,
            name=seat.name,
            step_kind=entry.kind,
            submitted_count=submitted_count,
            total_seats=total_seats,
        )

        # Advance step automatically once ALL seats have submitted
        if submitted_count >= total_seats:
            self._advance_step()
        else:
            remaining = total_seats - submitted_count
            self.summary = (
                f"第 {self.step_index + 1}/{self.total_steps} 步"
                f"（{self._step_label_zh(entry.kind)}）：已提交 {submitted_count}/{total_seats}，"
                f"等待其余 {remaining} 位玩家"
            )
        return event

    @staticmethod
    def _step_label_zh(kind: str) -> str:
        return {
            "prompt": "脑洞出题",
            "draw": "灵魂作画",
            "guess": "看图猜词",
            "cinema": "画廊放映",
            "finished": "放映结束",
        }.get(kind, kind)

    def _advance_step(self) -> None:
        self._step_submissions.clear()
        for s in self.seats:
            s.last_action = ""

        if self.step_index + 1 >= self.total_steps:
            self.phase = "cinema"
            self.cinema_chain_index = 0
            self.cinema_step_index = 0
            self.summary = "全员交卷完成！灵魂画廊正式开映，一起欣赏魔性进化史！"
            self._emit_fx(
                "relay_cinema_start",
                total_chains=len(self.chains),
                total_steps=self.total_steps,
            )
            self._record_event(
                {
                    "kind": "cinema_start",
                    "total_chains": len(self.chains),
                    "total_steps": self.total_steps,
                    "text": self.summary,
                }
            )
            return

        self.step_index += 1
        self.round = self.step_index + 1
        next_kind = self.step_kind_for(self.step_index)
        self.phase = next_kind
        step_desc = (
            "根据上家题目尽情画出灵魂草图！"
            if next_kind == "draw"
            else "仔细观察上家画作，猜猜TA画了什么！"
        )
        self.summary = (
            f"第 {self.step_index + 1}/{self.total_steps} 步"
            f"（{self._step_label_zh(next_kind)}）：{step_desc}"
        )
        self._emit_fx(
            "relay_step_advance",
            step_index=self.step_index,
            step_kind=next_kind,
            total_steps=self.total_steps,
        )
        self._record_event(
            {
                "kind": "step_start",
                "step_index": self.step_index,
                "step_kind": next_kind,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Player Relay Actions
    # ------------------------------------------------------------------

    def submit_prompt(self, seat_id: str, text: str) -> dict[str, Any]:
        """Submit the opening prompt (2–40 chars) during step 0."""
        if self.finished:
            raise ValueError("本局灵魂画手传声筒已经结束")
        if self.phase != "prompt":
            raise ValueError("当前不是出题阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id in self._step_submissions:
            raise ValueError("你已经提交过本步出题词")

        clean = " ".join(str(text or "").strip().split())
        if not (2 <= len(clean) <= 40):
            raise ValueError("出题词长度必须在 2 到 40 个字之间")

        entry = RelayEntry(
            step_index=self.step_index,
            kind="prompt",
            author_seat_id=seat.seat_id,
            author_name=seat.name,
            text=clean,
        )
        return self._commit_submission(seat, entry)

    def submit_drawing(
        self, seat_id: str, strokes: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Submit sanitized drawing strokes during a draw step."""
        if self.finished:
            raise ValueError("本局灵魂画手传声筒已经结束")
        if self.phase != "draw":
            raise ValueError("当前不是作画阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id in self._step_submissions:
            raise ValueError("你已经提交过本步画作")

        clean_strokes = sanitize_strokes(strokes)
        entry = RelayEntry(
            step_index=self.step_index,
            kind="draw",
            author_seat_id=seat.seat_id,
            author_name=seat.name,
            strokes=clean_strokes,
        )
        return self._commit_submission(seat, entry)

    def submit_guess(self, seat_id: str, text: str) -> dict[str, Any]:
        """Submit a guess (1–40 chars) during a guess step."""
        if self.finished:
            raise ValueError("本局灵魂画手传声筒已经结束")
        if self.phase != "guess":
            raise ValueError("当前不是猜词阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id in self._step_submissions:
            raise ValueError("你已经提交过本步猜词")

        clean = " ".join(str(text or "").strip().split())
        if not (1 <= len(clean) <= 40):
            raise ValueError("猜词长度必须在 1 到 40 个字之间")

        entry = RelayEntry(
            step_index=self.step_index,
            kind="guess",
            author_seat_id=seat.seat_id,
            author_name=seat.name,
            text=clean,
        )
        return self._commit_submission(seat, entry)

    # ------------------------------------------------------------------
    # AI Fill-In (0-Token)
    # ------------------------------------------------------------------

    def _pick_ai_prompt(self) -> str:
        available = [p for p in CURATED_PROMPTS if p not in self._used_prompts]
        pool = available if available else list(CURATED_PROMPTS)
        chosen = self._rng.choice(pool)
        self._used_prompts.add(chosen)
        return chosen

    def fill_ai_step(self) -> list[dict[str, Any]]:
        """Auto-submit all pending AI seats for the current step (advancing if complete)."""
        if self.finished or self.phase not in {"prompt", "draw", "guess"}:
            return []
        current_step = self.step_index
        current_phase = self.phase
        events: list[dict[str, Any]] = []

        pending_ai = [
            seat
            for seat in self.seats
            if seat.is_ai and seat.seat_id not in self._step_submissions
        ]
        for seat in pending_ai:
            # Stop if previous submission already advanced the step
            if self.step_index != current_step or self.phase != current_phase:
                break
            chain_idx = self._chain_index_for_seat(seat.seat_id, current_step)
            chain = self.chains[chain_idx]
            if current_phase == "prompt":
                prompt_text = self._pick_ai_prompt()
                events.append(self.submit_prompt(seat.seat_id, prompt_text))
            elif current_phase == "draw":
                prev_text = chain.entries[-1].text if chain.entries else ""
                strokes = generate_ai_doodle(prev_text, rng=self._rng)
                events.append(self.submit_drawing(seat.seat_id, strokes))
            elif current_phase == "guess":
                prev_strokes = chain.entries[-1].strokes if chain.entries else []
                # Find nearest preceding text prompt on this chain for comedic telephone riffing
                prior_text = ""
                for prev in reversed(chain.entries[:-1]):
                    if prev.text:
                        prior_text = prev.text
                        break
                guess_text = generate_ai_guess(
                    prev_strokes, source_hint=prior_text, rng=self._rng
                )
                events.append(self.submit_guess(seat.seat_id, guess_text))
        return events

    def step_ai(self) -> dict[str, Any] | None:
        """Convenience wrapper that fills pending AI seats for the active step."""
        results = self.fill_ai_step()
        return results[-1] if results else None

    # ------------------------------------------------------------------
    # Evolution Cinema Playback Controls
    # ------------------------------------------------------------------

    def _require_cinema(self, seat_id: str) -> RelaySeat:
        seat = self._get_seat(seat_id)
        if self.phase not in {"cinema", "finished"}:
            raise ValueError("画廊放映尚未开始，请先完成接力创作")
        return seat

    def cinema_next(self, seat_id: str) -> dict[str, Any]:
        """Advance cinema playback by one frame (step or next chain)."""
        seat = self._require_cinema(seat_id)
        at_end = False
        if self.cinema_step_index + 1 < self.total_steps:
            self.cinema_step_index += 1
        elif self.cinema_chain_index + 1 < len(self.chains):
            self.cinema_chain_index += 1
            self.cinema_step_index = 0
        else:
            at_end = True

        chain = self.chains[self.cinema_chain_index]
        self.summary = (
            f"画廊放映：{chain.owner_name} 的脑洞链（第 {self.cinema_chain_index + 1}/{len(self.chains)} 条，"
            f"第 {self.cinema_step_index + 1}/{self.total_steps} 帧）"
        )
        self._emit_fx(
            "relay_cinema_frame",
            seat_id=seat.seat_id,
            chain_index=self.cinema_chain_index,
            step_index=self.cinema_step_index,
            at_end=at_end,
        )
        return self._record_event(
            {
                "kind": "cinema_nav",
                "action": "next",
                "seat_id": seat.seat_id,
                "chain_index": self.cinema_chain_index,
                "step_index": self.cinema_step_index,
                "at_end": at_end,
                "text": self.summary,
            }
        )

    def cinema_prev(self, seat_id: str) -> dict[str, Any]:
        """Rewind cinema playback by one frame."""
        seat = self._require_cinema(seat_id)
        if self.cinema_step_index > 0:
            self.cinema_step_index -= 1
        elif self.cinema_chain_index > 0:
            self.cinema_chain_index -= 1
            self.cinema_step_index = self.total_steps - 1

        chain = self.chains[self.cinema_chain_index]
        self.summary = (
            f"画廊放映：{chain.owner_name} 的脑洞链（第 {self.cinema_chain_index + 1}/{len(self.chains)} 条，"
            f"第 {self.cinema_step_index + 1}/{self.total_steps} 帧）"
        )
        self._emit_fx(
            "relay_cinema_frame",
            seat_id=seat.seat_id,
            chain_index=self.cinema_chain_index,
            step_index=self.cinema_step_index,
        )
        return self._record_event(
            {
                "kind": "cinema_nav",
                "action": "prev",
                "seat_id": seat.seat_id,
                "chain_index": self.cinema_chain_index,
                "step_index": self.cinema_step_index,
                "text": self.summary,
            }
        )

    def cinema_select(
        self, seat_id: str, chain_index: int, step_index: int = 0
    ) -> dict[str, Any]:
        """Jump cinema playback directly to a specific chain and frame."""
        seat = self._require_cinema(seat_id)
        if not _is_strict_int(chain_index) or not (0 <= chain_index < len(self.chains)):
            raise ValueError("画廊作品链序号超出范围")
        if not _is_strict_int(step_index) or not (0 <= step_index < self.total_steps):
            raise ValueError("画廊帧序号超出范围")

        self.cinema_chain_index = int(chain_index)
        self.cinema_step_index = int(step_index)
        chain = self.chains[self.cinema_chain_index]
        self.summary = (
            f"画廊放映：{chain.owner_name} 的脑洞链（第 {self.cinema_chain_index + 1}/{len(self.chains)} 条，"
            f"第 {self.cinema_step_index + 1}/{self.total_steps} 帧）"
        )
        self._emit_fx(
            "relay_cinema_frame",
            seat_id=seat.seat_id,
            chain_index=self.cinema_chain_index,
            step_index=self.cinema_step_index,
        )
        return self._record_event(
            {
                "kind": "cinema_nav",
                "action": "select",
                "seat_id": seat.seat_id,
                "chain_index": self.cinema_chain_index,
                "step_index": self.cinema_step_index,
                "text": self.summary,
            }
        )

    def finish_cinema(self, seat_id: str) -> dict[str, Any]:
        """Conclude the cinema gallery and mark the co-op party match finished."""
        seat = self._get_seat(seat_id)
        if self.finished:
            raise ValueError("灵魂画廊已经放映完毕")
        if self.phase != "cinema":
            raise ValueError("尚未进入画廊放映阶段，无法结束放映")

        self.finished = True
        self.phase = "finished"
        self.winner = "team"
        self.winner_label = "灵魂画廊放映完毕 · 全员神作！"
        self.summary = self.winner_label
        self._emit_fx(
            "relay_finish",
            seat_id=seat.seat_id,
            total_chains=len(self.chains),
            total_steps=self.total_steps,
        )
        return self._record_event(
            {
                "kind": "finish",
                "seat_id": seat.seat_id,
                "winner": self.winner,
                "text": self.winner_label,
            }
        )

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def _build_viewer_task(self, viewer_seat: RelaySeat | None) -> dict[str, Any] | None:
        if viewer_seat is None or self.phase not in {"prompt", "draw", "guess"}:
            return None
        chain_idx = self._chain_index_for_seat(viewer_seat.seat_id, self.step_index)
        chain = self.chains[chain_idx]
        submitted = viewer_seat.seat_id in self._step_submissions
        kind = self.step_kind_for(self.step_index)

        input_text: str | None = None
        input_strokes: list[dict[str, Any]] | None = None
        if kind == "draw" and self.step_index > 0:
            prev_entry = chain.entries[self.step_index - 1]
            input_text = prev_entry.text
        elif kind == "guess" and self.step_index > 0:
            prev_entry = chain.entries[self.step_index - 1]
            input_strokes = [
                {
                    "color": st["color"],
                    "width": st["width"],
                    "points": [list(pt) for pt in st["points"]],
                }
                for st in prev_entry.strokes
            ]

        return {
            "chain_index": chain_idx,
            "kind": kind,
            "input_text": input_text,
            "input_strokes": input_strokes,
            "submitted": submitted,
        }

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with zero cross-chain leakage."""
        _ = viewer_is_player
        viewer_seat = self._resolve_viewer_seat(viewer_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        submitted_ids = list(self._step_submissions.keys())

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "submitted": seat.seat_id in self._step_submissions,
                    "last_action": seat.last_action,
                }
            )

        in_cinema_or_done = self.phase in {"cinema", "finished"}
        chains_view = (
            [chain.as_dict() for chain in self.chains] if in_cinema_or_done else []
        )

        return {
            "game_type": "draw_relay",
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "seats": seats_view,
            "events": [dict(ev) for ev in self.events[-30:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "canvas_width": int(CANVAS_WIDTH),
            "canvas_height": int(CANVAS_HEIGHT),
            "step_index": self.step_index,
            "total_steps": self.total_steps,
            "step_kind": self.step_kind,
            "submitted_seat_ids": submitted_ids,
            "my_submitted": bool(
                viewer_seat_id is not None and viewer_seat_id in self._step_submissions
            ),
            "my_task": self._build_viewer_task(viewer_seat),
            "cinema_chain_index": self.cinema_chain_index,
            "cinema_step_index": self.cinema_step_index,
            "chains": chains_view,
        }
