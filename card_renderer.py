from __future__ import annotations

import io
import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont

    _PIL_AVAILABLE = True
except ImportError:  # pragma: no cover - optional runtime fallback
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]
    _PIL_AVAILABLE = False

# ---------------------------------------------------------------------------
# Visual Palette — Starlight Observatory (Pure RGB pre-composited for Pillow)
# ---------------------------------------------------------------------------
RGB = tuple[int, int, int]


def _mix(base: RGB, overlay: RGB, alpha: float) -> RGB:
    """Alpha-blend an RGB overlay over an opaque RGB base color."""
    a = max(0.0, min(1.0, float(alpha)))
    inv = 1.0 - a
    return (
        int(round(base[0] * inv + overlay[0] * a)),
        int(round(base[1] * inv + overlay[1] * a)),
        int(round(base[2] * inv + overlay[2] * a)),
    )


BG_TOP: RGB = (5, 9, 22)
BG_BOTTOM: RGB = (10, 17, 38)
CARD_BG: RGB = (12, 19, 38)
CARD_ALT_BG: RGB = (17, 26, 51)
ROW_ALT_BG: RGB = _mix(CARD_BG, (255, 240, 200), 0.032)
CARD_BORDER: RGB = _mix(CARD_BG, (207, 169, 98), 0.38)
GRID_LINE: RGB = _mix(BG_TOP, (207, 169, 98), 0.06)
GOLD: RGB = (232, 194, 118)
GOLD_SOFT: RGB = _mix(CARD_BG, GOLD, 0.16)
JADE: RGB = (116, 174, 242)
JADE_SOFT: RGB = _mix(CARD_BG, JADE, 0.16)
CYAN: RGB = (138, 194, 252)
ROSE: RGB = (224, 102, 86)
VIOLET: RGB = (188, 162, 248)
AMBER: RGB = (242, 166, 86)
TEXT_PRIMARY: RGB = (242, 235, 220)
TEXT_SECONDARY: RGB = (184, 192, 214)
TEXT_MUTED: RGB = (122, 132, 162)
DANGER: RGB = (238, 118, 102)
DANGER_SOFT: RGB = _mix(CARD_BG, ROSE, 0.18)
NEUTRAL_PILL_BG: RGB = _mix(CARD_BG, (255, 242, 210), 0.065)

# Exact 31 (left, 4 sections) + 31 (right, 4 sections) balanced bento layout across all 62 games
MENU_SECTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "board",
        "column": 0,
        "title": "经典棋类",
        "subtitle": "多档棋力 · 终局复盘",
        "accent": GOLD,
        "games": (
            ("chess", "国际象棋", "8×8 星穹西洋棋 · 易位升变"),
            ("go", "迷你围棋", "9×9 / 13×13 手谈 · 提子计目"),
            ("hive", "昆虫棋", "六角蜂巢包围战 · 五虫技能"),
            ("gomoku", "五子棋", "15×15 榧木手谈 · 连珠成势"),
            ("xiangqi", "中国象棋", "Pikafish 引擎 · 楚河汉界"),
            ("tictactoe", "井字棋", "3×3 极速对弈 · 机锋瞬决"),
            ("othello", "黑白棋", "8×8 绒面翻转 · 反客为主"),
            ("connect4", "四子棋", "6×7 重力落子 · 四子连线"),
            ("ludo", "飞行棋", "高分航站 · 掷六起飞撞机"),
        ),
    },
    {
        "id": "party_v10",
        "column": 0,
        "title": "多人社交 & 综艺跑团",
        "subtitle": "1-9人同房 · AI 补位",
        "accent": ROSE,
        "games": (
            ("werewolf", "月影狼人杀", "6/9人暗夜推理 · 狼队密聊"),
            ("avalon", "阿瓦隆", "5-8人零淘汰 · 圣杯与刺杀"),
            ("undercover", "谁是卧底", "128组词库 · 白板/自定义词"),
            ("draw_relay", "灵魂画手传声筒", "同步画猜接龙 · 演变影院"),
            ("wavelength", "星盘波长", "64组光谱 · 灵媒调频默契猜"),
            ("micro_mystery", "迷你搜证推理", "6大原创密室 · 搜证盘问指凶"),
            ("starlight_court", "星穹荒诞法庭", "24组荒诞案情 · 辩论投票裁决"),
            ("mini_trpg", "10回合微跑团", "4部微剧本 · D20 检定共闯关"),
        ),
    },
    {
        "id": "coop",
        "column": 0,
        "title": "协作共斗 & 肉鸽爬塔",
        "subtitle": "默契共斗 · 肉鸽构筑",
        "accent": JADE,
        "games": (
            ("hanabi", "烟花协奏", "盲牌线索 · 燃放五色花火"),
            ("bomb_defusal", "双人拆弹", "面板操盘 · 手册精准核验"),
            ("boss_raid", "秘境共斗", "三层首领 · 羁绊合击破阵"),
            ("coop_minesweeper", "协力扫雷", "声呐扫描 · 共享护盾清场"),
            ("codenames_duet", "双人代号", "双面密钥 · 词海暗号联结"),
            ("the_mind", "心灵感应", "无声同频 · 升序直觉出牌"),
            ("spire_climb", "星穹爬塔", "3层星图构筑 · 遗物首领肉鸽"),
        ),
    },
    {
        "id": "tabletop_v13",
        "column": 0,
        "title": "经济谈判 & 版图策略",
        "subtitle": "2-5人同桌 · 交易经营",
        "accent": AMBER,
        "games": (
            ("splendor", "璀璨宝石", "宝石引擎构建 · 贵族加冕"),
            ("love_letter", "星穹密信", "8种宫廷身份 · 极简推理"),
            ("da_vinci_code", "达芬奇密码", "黑白升序推理 · 连猜破译"),
            ("starlight_auction", "星穹拍卖行", "四大拍卖制 · 暗标流派估价"),
            ("mini_monopoly", "迷你星际大富翁", "24格星港 · 买地建塔自由交易"),
            ("starlight_settlers", "星海拓荒", "19格星域 · 采矿交易8分建城"),
            ("carcassonne", "星界卡卡颂", "36块星图瓦片 · 米宝圈地计分"),
        ),
    },
    {
        "id": "card_mahjong",
        "column": 1,
        "title": "经典牌局 & 麻将",
        "subtitle": "2-8人牌桌 · 智能补位",
        "accent": ROSE,
        "games": (
            ("doudizhu", "斗地主", "3人叫分抢地主 · 炸弹春天"),
            ("mahjong", "星穹麻将", "2-4人立直麻将 · 吃碰杠胡番"),
            ("texas_holdem", "星曜德州扑克", "娱乐筹码 · 边池与牌型高亮"),
            ("uno", "霓虹UNO", "108张牌 · +2/+4 叠爆反转"),
            ("exploding_kittens", "超新星炸弹猫", "拆除预知甩锅 · 步步惊心"),
            ("blackjack", "二十一点", "皇家牌桌 · 1-6人同台对庄"),
        ),
    },
    {
        "id": "showstopper",
        "column": 1,
        "title": "星穹视觉 & 音律街机",
        "subtitle": "0 Token 炫光音律",
        "accent": CYAN,
        "games": (
            ("laser_chess", "星镜折射", "8×10 光学镜阵 · 激光奇袭"),
            ("azul", "琉璃花窗", "工坊选砖 · 5×5 彩窗镶嵌"),
            ("chain_reaction", "量子链爆", "临界充能 · 多米诺清屏"),
            ("tsuro", "星河航道", "贝塞尔星轨 · 航道诱敌"),
            ("peggle", "星辉弹珠", "物理弹射 · 0.1°狙击狂热"),
            ("game_2048", "星穹2048", "双屏对决 · 冰霜陨石冻结敌盘"),
            ("planet_merge", "行星大合成", "2D物理碰撞 · 合成超新星对决"),
            ("starlight_echo", "星盘回响", "8键星穹竖琴 · 轮替记忆协奏"),
            ("starlight_rhythm", "星轨节拍", "4轨星穹音游 · 0ms本地打歌"),
        ),
    },
    {
        "id": "strategy",
        "column": 1,
        "title": "战棋追凶 & 心理博弈",
        "subtitle": "战棋隐身 · 概率博弈",
        "accent": VIOLET,
        "games": (
            ("auto_battler", "星穹迷你自走棋", "12星灵5羁绊 · 升星布阵回放"),
            ("starlight_chase", "星海追凶", "隐身星盗12轮 · 交通网零剧透"),
            ("blokus", "星界拼砖", "21块多格砖 · 角对角抢占领地"),
            ("liars_dice", "大话骰", "摇盅叫点 · 1点万能/斋局"),
            ("battleship", "海战棋", "8×8 双雷达 · 舰队追击"),
            ("pig_dice", "贪心骰子", "3D 实心骰 · 搏高分防爆"),
            ("fate_roulette", "命运轮盘", "战术弹巢 · 五种道具对决"),
            ("liars_bar", "骗子酒馆", "暗牌出击 · 翻牌抓包转轮"),
            ("old_maid", "抽鬼牌", "扇形暗抽 · 心理诱导捉鬼"),
        ),
    },
    {
        "id": "deduction_diy",
        "column": 1,
        "title": "推理连词 & DIY",
        "subtitle": "联想解谜 · 自由工坊",
        "accent": AMBER,
        "games": (
            ("word_connections", "星穹连词", "32组4×4中文联想 · 四阶分组"),
            ("mastermind", "珠玑妙算", "6色密码 · 单人破译/互破"),
            ("turtle_soup", "海龟汤", "迷雾卷宗 · 双向出题/多人"),
            ("twenty_questions", "20 问", "默契猜心 · 72题库/双向"),
            ("draw_guess", "你画我猜", "灵魂画板 · 视觉模型猜词"),
            ("custom_board", "自定义冒险棋", "28格互动 · 模板与 DIY"),
            ("truth_or_dare", "真心话大冒险", "健康分级 · 群聊安全限档"),
        ),
    },
)

# Dedicated full-width section for chat-native interactive games (no WebUI room, no recap)
CHAT_GAME_MENU_SECTION: dict[str, Any] = {
    "id": "chat_games",
    "title": "纯对话日常互动",
    "subtitle": "聊天直玩 · 不进房间 · 不记复盘",
    "accent": AMBER,
    "games": (
        ("surprise_box", "双向惊喜盲盒", "盲选拆箱 / 暗箱塞盒 · /盲盒"),
        ("taboo_trap", "禁词地雷", "暗箱互相埋雷引爆 · /game 禁词"),
        ("coupon_pouch", "心动扭蛋券包", "保底抽券随时核销 · /game 扭蛋"),
        ("daily_fortune", "每日奇遇签", "每日锁签 / 双人合签 · /运势"),
        ("telepathy_sync", "心灵感应盲答", "先锁后开真默契 · /game 默契"),
        ("fate_dice", "命运骰与剧情卡", "真随机检定 + 剧情卡 · /game 命运骰"),
        ("secret_capsule", "暗号惊喜胶囊", "暗号 / 定时悄悄话 · /game 胶囊"),
    ),
    "footer_tip": (
        "管理台自定义",
        "自定义盒池 / 词条 / 券 / 签 / 题 / 剧情卡，可设仅指定私聊生效",
    ),
}

_FONT_CACHE: dict[tuple[str, int], Any] = {}
_RESOLVED_FONTS: tuple[str, str] | None = None
_FONTS_PROBED = False


def _discover_cjk_fonts() -> tuple[str, str] | None:
    """Locate regular and bold CJK TrueType/OpenType fonts across Windows/Linux/macOS."""
    global _RESOLVED_FONTS, _FONTS_PROBED
    if _FONTS_PROBED:
        return _RESOLVED_FONTS
    _FONTS_PROBED = True

    regular_candidates = (
        # Windows
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
        r"C:\Windows\Fonts\Deng.ttf",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        # Linux (Debian / Ubuntu / Alpine / Arch / Fedora)
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/wqy-microhei/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        # macOS
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    )
    bold_candidates = (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\Dengb.ttf",
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
        r"C:\Windows\Fonts\simhei.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    )

    regular = next((p for p in regular_candidates if os.path.isfile(p)), "")
    bold = next((p for p in bold_candidates if os.path.isfile(p)), "")
    if not regular and not bold:
        # Deep scan common Linux font dirs as final fallback
        for root_dir in ("/usr/share/fonts", "/usr/local/share/fonts"):
            if not os.path.isdir(root_dir):
                continue
            for dirpath, _dirs, files in os.walk(root_dir):
                for fname in files:
                    low = fname.lower()
                    if low.endswith((".ttf", ".ttc", ".otf")) and any(
                        tok in low
                        for tok in (
                            "notosanscjk",
                            "notosanssc",
                            "sourcehansans",
                            "wqy",
                            "pingfang",
                            "simhei",
                            "msyh",
                            "cjk",
                        )
                    ):
                        full = os.path.join(dirpath, fname)
                        if "bold" in low and not bold:
                            bold = full
                        elif not regular:
                            regular = full
                if regular and bold:
                    break
    if not regular and bold:
        regular = bold
    if not bold and regular:
        bold = regular
    _RESOLVED_FONTS = (regular, bold) if regular else None
    return _RESOLVED_FONTS


def _font(size: int, *, bold: bool = False) -> Any:
    if not _PIL_AVAILABLE or ImageFont is None:
        return None
    pair = _discover_cjk_fonts()
    if pair is None:
        return None
    path = pair[1] if bold else pair[0]
    key = (path, int(size))
    cached = _FONT_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        loaded = ImageFont.truetype(path, int(size))
    except OSError:
        return None
    _FONT_CACHE[key] = loaded
    return loaded


def _text_width(draw: Any, text: str, font: Any) -> float:
    if not text:
        return 0.0
    bbox = draw.textbbox((0, 0), text, font=font)
    return float(bbox[2] - bbox[0])


def _truncate(draw: Any, text: str, font: Any, max_width: float) -> str:
    clean = str(text or "").strip()
    if not clean or _text_width(draw, clean, font) <= max_width:
        return clean
    ell = "…"
    lo, hi = 0, len(clean)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if _text_width(draw, clean[:mid] + ell, font) <= max_width:
            lo = mid
        else:
            hi = mid - 1
    return (clean[:lo] + ell) if lo > 0 else ell


def _build_backdrop(width: int, height: int) -> Any:
    """Create a Starlight Observatory vertical gradient RGB canvas with soft radial glows."""
    base = Image.new("RGBA", (width, height), BG_TOP + (255,))
    draw = ImageDraw.Draw(base)
    # Vertical gradient via coarse horizontal bands (very fast in Pillow)
    steps = max(1, height // 4)
    for idx in range(steps + 1):
        t = idx / steps
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        y0 = idx * 4
        draw.rectangle((0, y0, width, min(height, y0 + 4)), fill=(r, g, b, 255))

    # Subtle ambient radial glow orbs (composited one-by-one so concentric rings glow cleanly)
    for cx, cy, rad, col, max_alpha in (
        (int(width * 0.10), 36, 300, JADE, 30),
        (int(width * 0.90), 72, 280, GOLD, 24),
        (int(width * 0.50), height - 30, 340, CYAN, 18),
    ):
        glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        rings = 14
        for i in range(rings, 0, -1):
            frac = i / rings
            alpha = int(max_alpha * ((1.0 - frac * 0.85) ** 1.8))
            if alpha <= 0:
                continue
            rr = int(rad * frac)
            gd.ellipse(
                (cx - rr, cy - rr, cx + rr, cy + rr),
                fill=(col[0], col[1], col[2], alpha),
            )
        base = Image.alpha_composite(base, glow)

    rgb = base.convert("RGB")

    # Subtle structural hairline grid directly on opaque RGB canvas
    gd = ImageDraw.Draw(rgb)
    for x in range(48, width, 48):
        gd.line((x, 0, x, height), fill=GRID_LINE, width=1)
    for y in range(48, height, 48):
        gd.line((0, y, width, y), fill=GRID_LINE, width=1)
    return rgb


def _paste_logo(
    canvas: Any,
    logo_path: Path | None,
    x: int,
    y: int,
    size: int,
) -> None:
    """Paste the plugin logo inside a rounded-square gold-trimmed emblem."""
    draw = ImageDraw.Draw(canvas)
    radius = max(10, int(size * 0.24))
    border_col = _mix(CARD_BG, GOLD, 0.82)
    if logo_path is not None and logo_path.is_file():
        try:
            with Image.open(logo_path) as raw:
                icon = raw.convert("RGB").resize(
                    (size, size), Image.Resampling.LANCZOS
                )
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                (0, 0, size - 1, size - 1), radius=radius, fill=255
            )
            canvas.paste(icon, (x, y), mask)
            draw.rounded_rectangle(
                (x, y, x + size - 1, y + size - 1),
                radius=radius,
                outline=border_col,
                width=2,
            )
            return
        except Exception:
            pass
    # Fallback geometric jade crest if logo file unavailable
    draw.rounded_rectangle(
        (x, y, x + size - 1, y + size - 1),
        radius=radius,
        fill=(14, 42, 36),
        outline=border_col,
        width=2,
    )
    cx, cy = x + size // 2, y + size // 2
    r = int(size * 0.30)
    draw.polygon(
        [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)],
        fill=JADE,
        outline=GOLD,
    )


def _draw_pill(
    draw: Any,
    x: int,
    y: int,
    text: str,
    font: Any,
    *,
    fill: RGB,
    outline: RGB,
    text_color: RGB,
    pad_x: int = 12,
    pad_y: int = 5,
) -> int:
    tw = _text_width(draw, text, font)
    bbox = draw.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]
    w = int(tw + pad_x * 2)
    h = int(th + pad_y * 2 + 2)
    draw.rounded_rectangle(
        (x, y, x + w, y + h), radius=h // 2, fill=fill, outline=outline, width=1
    )
    draw.text((x + pad_x, y + pad_y - bbox[1] + 1), text, font=font, fill=text_color)
    return w


def render_game_menu_card(
    *,
    enabled_games: Mapping[str, bool],
    group_count: int,
    group_limit: int,
    group_enabled: bool,
    private_count: int,
    private_limit: int,
    private_enabled: bool,
    version: str = "",
    logo_path: Path | None = None,
    enabled_chat_games: Mapping[str, bool] | None = None,
) -> bytes | None:
    """Render a high-DPI categorized PNG poster of all 62 room games + 7 chat-native games."""
    if not _PIL_AVAILABLE or Image is None:
        return None
    f_title = _font(28, bold=True)
    f_sub = _font(14)
    f_sec = _font(18, bold=True)
    f_sec_sub = _font(12)
    f_game = _font(15, bold=True)
    f_desc = _font(13)
    f_pill = _font(13, bold=True)
    f_foot = _font(13)
    if not all((f_title, f_sub, f_sec, f_sec_sub, f_game, f_desc, f_pill, f_foot)):
        return None

    width = 1160
    pad_x = 32
    col_gap = 20
    col_w = (width - pad_x * 2 - col_gap) // 2

    header_h = 124
    sec_head_h = 42
    row_h = 34
    sec_pad_b = 12
    sec_gap = 14
    footer_h = 74

    col_heights = [0, 0]
    for sec in MENU_SECTIONS:
        c = int(sec["column"])
        h = sec_head_h + len(sec["games"]) * row_h + sec_pad_b
        col_heights[c] += h + sec_gap
    room_grid_h = max(col_heights) - sec_gap

    chat_games = CHAT_GAME_MENU_SECTION["games"]
    chat_rows = max(1, (len(chat_games) + 1) // 2)
    chat_box_h = sec_head_h + chat_rows * row_h + sec_pad_b

    height = header_h + 6 + room_grid_h + sec_gap + chat_box_h + sec_gap + footer_h + 14

    img = _build_backdrop(width, height)
    draw = ImageDraw.Draw(img)

    # Header card
    draw.rounded_rectangle(
        (pad_x, 22, width - pad_x, header_h - 6),
        radius=18,
        fill=CARD_BG,
        outline=_mix(CARD_BG, GOLD, 0.50),
        width=1,
    )
    _paste_logo(img, logo_path, pad_x + 18, 36, 68)

    enabled_total = sum(
        1
        for sec in MENU_SECTIONS
        for g_key, _label, _desc in sec["games"]
        if enabled_games.get(g_key, True)
    )
    total_games = sum(len(sec["games"]) for sec in MENU_SECTIONS)
    chat_status_map = enabled_chat_games or {}
    chat_enabled_total = sum(
        1
        for g_key, _label, _desc in chat_games
        if chat_status_map.get(g_key, True)
    )
    chat_total = len(chat_games)

    title_x = pad_x + 102
    draw.text((title_x, 38), "星光游戏伴侣 · 全景游戏菜单", font=f_title, fill=TEXT_PRIMARY)
    ver_tag = f"v{version}  ·  " if version else ""
    draw.text(
        (title_x, 76),
        (
            f"{ver_tag}已开放 {enabled_total}/{total_games} 款房间游戏"
            f" · {chat_enabled_total}/{chat_total} 款纯对话互动"
            "  ·  直接告诉 Bot「我想玩 XXX」即可开玩"
        ),
        font=f_sub,
        fill=TEXT_SECONDARY,
    )

    # Top-right capacity pills
    def _cap_text(label: str, cur: int, lim: int, ok: bool) -> tuple[str, bool]:
        cap = "不限" if lim == 0 else str(lim)
        suffix = "" if ok else "·已关"
        return f"{label} {cur}/{cap}{suffix}", ok

    g_txt, g_ok = _cap_text("群聊", group_count, group_limit, group_enabled)
    p_txt, p_ok = _cap_text("私聊", private_count, private_limit, private_enabled)
    p_w = int(_text_width(draw, p_txt, f_pill) + 24)
    g_w = int(_text_width(draw, g_txt, f_pill) + 24)
    right_edge = width - pad_x - 18
    _draw_pill(
        draw,
        right_edge - p_w,
        42,
        p_txt,
        f_pill,
        fill=JADE_SOFT if p_ok else DANGER_SOFT,
        outline=_mix(CARD_BG, JADE if p_ok else ROSE, 0.60),
        text_color=JADE if p_ok else DANGER,
    )
    _draw_pill(
        draw,
        right_edge - p_w - g_w - 10,
        42,
        g_txt,
        f_pill,
        fill=GOLD_SOFT if g_ok else DANGER_SOFT,
        outline=_mix(CARD_BG, GOLD if g_ok else ROSE, 0.60),
        text_color=GOLD if g_ok else DANGER,
    )

    # Category cards in 2 balanced columns
    col_y = [header_h + 6, header_h + 6]
    for sec in MENU_SECTIONS:
        c = int(sec["column"])
        x0 = pad_x + c * (col_w + col_gap)
        y0 = col_y[c]
        accent: RGB = sec["accent"]
        games = sec["games"]
        card_h = sec_head_h + len(games) * row_h + sec_pad_b

        draw.rounded_rectangle(
            (x0, y0, x0 + col_w, y0 + card_h),
            radius=16,
            fill=CARD_BG,
            outline=_mix(CARD_BG, accent, 0.44),
            width=1,
        )
        # Left accent bar on header
        draw.rounded_rectangle(
            (x0 + 14, y0 + 12, x0 + 19, y0 + 34),
            radius=3,
            fill=accent,
        )
        draw.text((x0 + 28, y0 + 11), sec["title"], font=f_sec, fill=TEXT_PRIMARY)

        # Category count & subtitle right-aligned
        sub_txt = f"{len(games)}款 · {sec['subtitle']}"
        sub_w = _text_width(draw, sub_txt, f_sec_sub)
        draw.text(
            (x0 + col_w - 16 - sub_w, y0 + 16),
            sub_txt,
            font=f_sec_sub,
            fill=accent,
        )
        draw.line(
            (x0 + 14, y0 + sec_head_h - 2, x0 + col_w - 14, y0 + sec_head_h - 2),
            fill=_mix(CARD_BG, accent, 0.24),
            width=1,
        )

        # Game rows
        for idx, (g_key, g_label, g_desc) in enumerate(games):
            ry = y0 + sec_head_h + idx * row_h
            is_on = bool(enabled_games.get(g_key, True))
            if idx % 2 == 1:
                draw.rounded_rectangle(
                    (x0 + 10, ry + 2, x0 + col_w - 10, ry + row_h - 2),
                    radius=8,
                    fill=ROW_ALT_BG,
                )
            dot_col = accent if is_on else TEXT_MUTED
            draw.ellipse(
                (x0 + 20, ry + 13, x0 + 28, ry + 21),
                fill=dot_col,
            )
            name_x = x0 + 36
            name_col = TEXT_PRIMARY if is_on else TEXT_MUTED
            draw.text((name_x, ry + 7), g_label, font=f_game, fill=name_col)

            desc_x = x0 + 172
            right_limit = x0 + col_w - 18
            if not is_on:
                tag_w = _draw_pill(
                    draw,
                    right_limit - 46,
                    ry + 5,
                    "已关",
                    f_sec_sub,
                    fill=DANGER_SOFT,
                    outline=_mix(CARD_BG, ROSE, 0.60),
                    text_color=DANGER,
                    pad_x=8,
                    pad_y=3,
                )
                right_limit -= tag_w + 8
            clipped_desc = _truncate(draw, g_desc, f_desc, max(60, right_limit - desc_x))
            draw.text(
                (desc_x, ry + 9),
                clipped_desc,
                font=f_desc,
                fill=TEXT_SECONDARY if is_on else TEXT_MUTED,
            )

        col_y[c] = y0 + card_h + sec_gap

    # Dedicated full-width box for chat-native interactive games (separate from room games)
    chat_y0 = max(col_y)
    chat_x0 = pad_x
    chat_x1 = width - pad_x
    chat_accent: RGB = CHAT_GAME_MENU_SECTION["accent"]
    chat_bg = _mix(CARD_BG, chat_accent, 0.045)
    draw.rounded_rectangle(
        (chat_x0, chat_y0, chat_x1, chat_y0 + chat_box_h),
        radius=16,
        fill=chat_bg,
        outline=_mix(CARD_BG, chat_accent, 0.56),
        width=1,
    )
    draw.rounded_rectangle(
        (chat_x0 + 14, chat_y0 + 12, chat_x0 + 19, chat_y0 + 34),
        radius=3,
        fill=chat_accent,
    )
    draw.text(
        (chat_x0 + 28, chat_y0 + 11),
        CHAT_GAME_MENU_SECTION["title"],
        font=f_sec,
        fill=TEXT_PRIMARY,
    )
    chat_sub_prefix = (
        f"{chat_total}款"
        if chat_enabled_total == chat_total
        else f"已开 {chat_enabled_total}/{chat_total} 款"
    )
    chat_sub_txt = f"{chat_sub_prefix} · {CHAT_GAME_MENU_SECTION['subtitle']}"
    chat_sub_w = _text_width(draw, chat_sub_txt, f_sec_sub)
    draw.text(
        (chat_x1 - 16 - chat_sub_w, chat_y0 + 16),
        chat_sub_txt,
        font=f_sec_sub,
        fill=chat_accent,
    )
    draw.line(
        (chat_x0 + 14, chat_y0 + sec_head_h - 2, chat_x1 - 14, chat_y0 + sec_head_h - 2),
        fill=_mix(CARD_BG, chat_accent, 0.28),
        width=1,
    )

    inner_pad = 12
    inner_gap = 18
    inner_col_w = (chat_x1 - chat_x0 - inner_pad * 2 - inner_gap) // 2
    mid_div_x = chat_x0 + inner_pad + inner_col_w + inner_gap // 2
    draw.line(
        (
            mid_div_x,
            chat_y0 + sec_head_h + 6,
            mid_div_x,
            chat_y0 + chat_box_h - sec_pad_b - 2,
        ),
        fill=_mix(CARD_BG, chat_accent, 0.16),
        width=1,
    )

    for idx, (g_key, g_label, g_desc) in enumerate(chat_games):
        sub_col = 0 if idx < chat_rows else 1
        row_idx = idx if sub_col == 0 else idx - chat_rows
        cx = chat_x0 + inner_pad + sub_col * (inner_col_w + inner_gap)
        ry = chat_y0 + sec_head_h + row_idx * row_h
        is_on = bool(chat_status_map.get(g_key, True))
        if row_idx % 2 == 1:
            draw.rounded_rectangle(
                (cx, ry + 2, cx + inner_col_w, ry + row_h - 2),
                radius=8,
                fill=ROW_ALT_BG,
            )
        dot_col = chat_accent if is_on else TEXT_MUTED
        draw.ellipse((cx + 10, ry + 13, cx + 18, ry + 21), fill=dot_col)
        draw.text(
            (cx + 26, ry + 7),
            g_label,
            font=f_game,
            fill=TEXT_PRIMARY if is_on else TEXT_MUTED,
        )
        desc_x = cx + 158
        right_limit = cx + inner_col_w - 10
        if not is_on:
            tag_w = _draw_pill(
                draw,
                right_limit - 46,
                ry + 5,
                "已关",
                f_sec_sub,
                fill=DANGER_SOFT,
                outline=_mix(CARD_BG, ROSE, 0.60),
                text_color=DANGER,
                pad_x=8,
                pad_y=3,
            )
            right_limit -= tag_w + 8
        clipped_desc = _truncate(draw, g_desc, f_desc, max(60, right_limit - desc_x))
        draw.text(
            (desc_x, ry + 9),
            clipped_desc,
            font=f_desc,
            fill=TEXT_SECONDARY if is_on else TEXT_MUTED,
        )

    # Fill the bottom-right slot with a clean custom-scoping workshop tip when item count is odd
    if len(chat_games) < chat_rows * 2 and CHAT_GAME_MENU_SECTION.get("footer_tip"):
        tip_badge, tip_text = CHAT_GAME_MENU_SECTION["footer_tip"]
        cx = chat_x0 + inner_pad + (inner_col_w + inner_gap)
        ry = chat_y0 + sec_head_h + (chat_rows - 1) * row_h
        draw.rounded_rectangle(
            (cx, ry + 2, cx + inner_col_w, ry + row_h - 2),
            radius=8,
            fill=_mix(CARD_BG, GOLD, 0.075),
            outline=_mix(CARD_BG, GOLD, 0.24),
            width=1,
        )
        badge_w = _draw_pill(
            draw,
            cx + 8,
            ry + 5,
            tip_badge,
            f_sec_sub,
            fill=GOLD_SOFT,
            outline=_mix(CARD_BG, GOLD, 0.50),
            text_color=GOLD,
            pad_x=8,
            pad_y=3,
        )
        tip_x = cx + 8 + badge_w + 10
        clipped_tip = _truncate(
            draw, tip_text, f_desc, max(60, cx + inner_col_w - 10 - tip_x)
        )
        draw.text((tip_x, ry + 9), clipped_tip, font=f_desc, fill=TEXT_SECONDARY)

    # Footer command bar
    fy = height - footer_h - 14
    draw.rounded_rectangle(
        (pad_x, fy, width - pad_x, fy + footer_h),
        radius=14,
        fill=CARD_ALT_BG,
        outline=CARD_BORDER,
        width=1,
    )
    draw.text(
        (pad_x + 18, fy + 14),
        "常用指令速查",
        font=f_pill,
        fill=GOLD,
    )
    cmds = (
        "/game 房间  查看运行中房间与玩家",
        "/game 切换 <游戏>  原地切游",
        "/game 战绩  个人战绩与 67 成就",
        "/game 菜单 文字  纯文本版",
    )
    draw.text(
        (pad_x + 18, fy + 40),
        "    ·    ".join(cmds),
        font=f_foot,
        fill=TEXT_SECONDARY,
    )

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def _status_style(status: str) -> tuple[str, tuple[int, int, int]]:
    mapping: dict[str, tuple[str, tuple[int, int, int]]] = {
        "waiting": ("等待入座", AMBER),
        "setup": ("大厅准备中", GOLD),
        "active": ("对局进行中", JADE),
        "finished": ("本局已结束", CYAN),
        "rematch_pending": ("申请再战中", VIOLET),
        "paused": ("已暂停", TEXT_SECONDARY),
    }
    return mapping.get(status, (status or "运行中", TEXT_SECONDARY))


def _format_age(seconds: float) -> str:
    sec = max(0, int(seconds))
    if sec < 60:
        return f"{sec}秒前活跃"
    if sec < 3600:
        return f"{sec // 60}分钟前活跃"
    return f"{sec // 3600}小时前活跃"


def render_rooms_status_card(
    *,
    rooms_data: Sequence[Mapping[str, Any]],
    scope_label: str,
    group_count: int,
    group_limit: int,
    group_enabled: bool,
    private_count: int,
    private_limit: int,
    private_enabled: bool,
    version: str = "",
    logo_path: Path | None = None,
) -> bytes | None:
    """Render a live visual dashboard PNG of running game rooms & participants."""
    if not _PIL_AVAILABLE or Image is None:
        return None
    f_title = _font(26, bold=True)
    f_sub = _font(14)
    f_kpi_label = _font(12)
    f_kpi_val = _font(21, bold=True)
    f_room_title = _font(19, bold=True)
    f_meta = _font(13)
    f_pill = _font(13, bold=True)
    f_chip = _font(13)
    f_foot = _font(13)
    if not all(
        (f_title, f_sub, f_kpi_label, f_kpi_val, f_room_title, f_meta, f_pill, f_chip, f_foot)
    ):
        return None

    width = 980
    pad_x = 30
    inner_w = width - pad_x * 2

    # Pre-layout visitor chips per room to compute exact vertical height
    tmp_img = Image.new("RGB", (10, 10))
    tmp_draw = ImageDraw.Draw(tmp_img)

    room_layouts: list[tuple[Mapping[str, Any], list[list[dict[str, Any]]], int]] = []
    max_chip_row_w = inner_w - 36
    for r in rooms_data:
        visitors = list(r.get("visitors") or ())
        rows: list[list[dict[str, Any]]] = []
        cur_row: list[dict[str, Any]] = []
        cur_x = 0
        for v in visitors:
            name = str(v.get("label") or f"{v.get('number', '?')}号")
            is_player = bool(v.get("is_player"))
            online = bool(v.get("online"))
            departed = bool(v.get("departed"))
            role_suffix = " · 玩家" if is_player else " · 观众"
            state_suffix = " (已离线)" if departed else (" (离线)" if not online else "")
            prefix = "★ " if is_player else ""
            chip_text = f"{prefix}{name}{role_suffix}{state_suffix}"
            chip_w = int(_text_width(tmp_draw, chip_text, f_chip) + 22)
            if cur_row and cur_x + chip_w > max_chip_row_w:
                rows.append(cur_row)
                cur_row = []
                cur_x = 0
            cur_row.append(
                {
                    "text": chip_text,
                    "w": chip_w,
                    "is_player": is_player,
                    "online": online,
                    "departed": departed,
                }
            )
            cur_x += chip_w + 8
        if cur_row:
            rows.append(cur_row)
        chip_rows_count = max(1, len(rows))
        card_h = 92 + chip_rows_count * 34 + 14
        room_layouts.append((r, rows, card_h))

    header_h = 114
    kpi_h = 78
    empty_h = 150
    footer_h = 54
    rooms_total_h = (
        sum(h + 14 for _r, _rows, h in room_layouts) - 14
        if room_layouts
        else empty_h
    )
    height = header_h + kpi_h + 24 + rooms_total_h + footer_h + 34

    img = _build_backdrop(width, height)
    draw = ImageDraw.Draw(img)

    # Header card
    draw.rounded_rectangle(
        (pad_x, 20, width - pad_x, header_h - 4),
        radius=18,
        fill=CARD_BG,
        outline=_mix(CARD_BG, JADE, 0.52),
        width=1,
    )
    _paste_logo(img, logo_path, pad_x + 16, 33, 62)

    draw.text((pad_x + 94, 34), "星光游戏伴侣 · 运行房间实况", font=f_title, fill=TEXT_PRIMARY)
    ver_str = f"v{version}  ·  " if version else ""
    draw.text(
        (pad_x + 94, 69),
        f"{ver_str}实时成员与席位状态（严格隐藏私密手牌与身份，零剧透）",
        font=f_sub,
        fill=TEXT_SECONDARY,
    )
    scope_w = int(_text_width(draw, scope_label, f_pill) + 24)
    _draw_pill(
        draw,
        width - pad_x - 16 - scope_w,
        40,
        scope_label,
        f_pill,
        fill=GOLD_SOFT,
        outline=_mix(CARD_BG, GOLD, 0.65),
        text_color=GOLD,
    )

    # KPI bar (4 cards)
    kpi_y = header_h + 8
    kpi_gap = 12
    kpi_w = (inner_w - kpi_gap * 3) // 4
    total_players = sum(int(r.get("player_count") or 0) for r in rooms_data)
    total_visitors = sum(len(r.get("visitors") or ()) for r in rooms_data)
    kpis = (
        (
            "群聊房间容量",
            f"{group_count} / {'不限' if group_limit == 0 else group_limit}",
            "开放中" if group_enabled else "已关闭",
            GOLD if group_enabled else ROSE,
        ),
        (
            "私聊房间容量",
            f"{private_count} / {'不限' if private_limit == 0 else private_limit}",
            "开放中" if private_enabled else "已关闭",
            JADE if private_enabled else ROSE,
        ),
        (
            "当前可见房间",
            f"{len(rooms_data)} 间",
            scope_label,
            CYAN,
        ),
        (
            "房内在线成员",
            f"{total_visitors} 人",
            f"其中玩家席 {total_players} 人",
            VIOLET,
        ),
    )
    for idx, (k_label, k_val, k_sub, k_col) in enumerate(kpis):
        kx = pad_x + idx * (kpi_w + kpi_gap)
        draw.rounded_rectangle(
            (kx, kpi_y, kx + kpi_w, kpi_y + kpi_h),
            radius=13,
            fill=CARD_BG,
            outline=_mix(CARD_BG, k_col, 0.42),
            width=1,
        )
        draw.text((kx + 14, kpi_y + 10), k_label, font=f_kpi_label, fill=TEXT_MUTED)
        draw.text((kx + 14, kpi_y + 27), k_val, font=f_kpi_val, fill=k_col)
        sub_w = _text_width(draw, k_sub, f_kpi_label)
        draw.text(
            (kx + kpi_w - 12 - sub_w, kpi_y + 55),
            k_sub,
            font=f_kpi_label,
            fill=TEXT_SECONDARY,
        )

    # Room Cards or Empty State
    cur_y = kpi_y + kpi_h + 16
    if not room_layouts:
        draw.rounded_rectangle(
            (pad_x, cur_y, width - pad_x, cur_y + empty_h),
            radius=16,
            fill=CARD_BG,
            outline=CARD_BORDER,
            width=1,
        )
        empty_title = "当前暂无运行中的游戏房间"
        et_w = _text_width(draw, empty_title, f_room_title)
        draw.text(
            ((width - et_w) / 2, cur_y + 44),
            empty_title,
            font=f_room_title,
            fill=TEXT_PRIMARY,
        )
        empty_sub = "直接告诉 Bot「我想玩狼人杀 / 五子棋 / 星辉弹珠」即可立刻创建房间！"
        es_w = _text_width(draw, empty_sub, f_sub)
        draw.text(
            ((width - es_w) / 2, cur_y + 82),
            empty_sub,
            font=f_sub,
            fill=TEXT_SECONDARY,
        )
        cur_y += empty_h + 14
    else:
        for r, chip_rows, card_h in room_layouts:
            status_label, status_col = _status_style(str(r.get("status") or ""))
            draw.rounded_rectangle(
                (pad_x, cur_y, width - pad_x, cur_y + card_h),
                radius=16,
                fill=CARD_BG,
                outline=_mix(CARD_BG, status_col, 0.48),
                width=1,
            )
            # Left vertical status bar
            draw.rounded_rectangle(
                (pad_x + 12, cur_y + 14, pad_x + 17, cur_y + card_h - 14),
                radius=3,
                fill=status_col,
            )

            # Row 1: Game title + pills
            tx = pad_x + 28
            game_label = str(r.get("game_label") or r.get("game_type") or "游戏")
            draw.text((tx, cur_y + 14), game_label, font=f_room_title, fill=TEXT_PRIMARY)
            title_w = int(_text_width(draw, game_label, f_room_title))

            px = tx + title_w + 12
            px += (
                _draw_pill(
                    draw,
                    px,
                    cur_y + 13,
                    status_label,
                    f_pill,
                    fill=_mix(CARD_BG, status_col, 0.17),
                    outline=_mix(CARD_BG, status_col, 0.62),
                    text_color=status_col,
                    pad_x=10,
                    pad_y=4,
                )
                + 8
            )
            src_txt = (
                "管理台房"
                if r.get("admin_room")
                else ("群聊房" if r.get("source") == "group" else "私聊房")
            )
            px += (
                _draw_pill(
                    draw,
                    px,
                    cur_y + 13,
                    src_txt,
                    f_pill,
                    fill=NEUTRAL_PILL_BG,
                    outline=CARD_BORDER,
                    text_color=TEXT_SECONDARY,
                    pad_x=10,
                    pad_y=4,
                )
                + 8
            )
            rid_txt = f"#{r.get('room_id', '')}"
            _draw_pill(
                draw,
                px,
                cur_y + 13,
                rid_txt,
                f_pill,
                fill=GOLD_SOFT,
                outline=_mix(CARD_BG, GOLD, 0.58),
                text_color=GOLD,
                pad_x=10,
                pad_y=4,
            )

            # Right-aligned activity age
            age_txt = _format_age(float(r.get("idle_seconds") or 0))
            age_w = _text_width(draw, age_txt, f_meta)
            draw.text(
                (width - pad_x - 18 - age_w, cur_y + 18),
                age_txt,
                font=f_meta,
                fill=TEXT_MUTED,
            )

            # Row 2: Seat capacity + score summary
            cap = int(r.get("capacity") or 1)
            p_cnt = int(r.get("player_count") or 0)
            score_txt = str(r.get("score_summary") or "尚未完赛")
            creator_txt = str(r.get("creator_label") or "")
            meta_parts = [
                f"玩家席 {p_cnt}/{cap}" if cap > 0 else f"玩家席 {p_cnt}",
                f"战绩：{score_txt}",
            ]
            if creator_txt:
                meta_parts.append(f"房主：{creator_txt}")
            if r.get("player_offline"):
                meta_parts.append("[提醒] 原玩家已离线（群友可接管）")
            meta_line = _truncate(
                draw, "  ·  ".join(meta_parts), f_meta, inner_w - 48
            )
            draw.text((tx, cur_y + 48), meta_line, font=f_meta, fill=TEXT_SECONDARY)

            # Divider
            draw.line(
                (tx, cur_y + 74, width - pad_x - 18, cur_y + 74),
                fill=_mix(CARD_BG, (148, 198, 178), 0.16),
                width=1,
            )

            # Row 3+: Participant chips
            cy = cur_y + 84
            if not chip_rows:
                draw.text(
                    (tx, cy + 4),
                    "暂无浏览器访客进入房间",
                    font=f_meta,
                    fill=TEXT_MUTED,
                )
            else:
                for row_chips in chip_rows:
                    cx = tx
                    for chip in row_chips:
                        if chip["is_player"] and chip["departed"]:
                            c_fill = DANGER_SOFT
                            c_out = _mix(CARD_BG, ROSE, 0.65)
                            c_txt = DANGER
                        elif chip["is_player"]:
                            c_fill = JADE_SOFT if chip["online"] else GOLD_SOFT
                            c_out = _mix(
                                CARD_BG, JADE if chip["online"] else GOLD, 0.65
                            )
                            c_txt = JADE if chip["online"] else GOLD
                        else:
                            c_fill = NEUTRAL_PILL_BG
                            c_out = CARD_BORDER
                            c_txt = TEXT_SECONDARY if chip["online"] else TEXT_MUTED
                        _draw_pill(
                            draw,
                            cx,
                            cy,
                            chip["text"],
                            f_chip,
                            fill=c_fill,
                            outline=c_out,
                            text_color=c_txt,
                            pad_x=11,
                            pad_y=5,
                        )
                        cx += chip["w"] + 8
                    cy += 34

            cur_y += card_h + 14

    # Footer bar
    fy = height - footer_h - 14
    draw.rounded_rectangle(
        (pad_x, fy, width - pad_x, fy + footer_h),
        radius=12,
        fill=CARD_ALT_BG,
        outline=CARD_BORDER,
        width=1,
    )
    draw.text(
        (pad_x + 18, fy + 18),
        "提示：/game 菜单 查看全部 62 款内置游戏  ·  /game 切换 <游戏> 原地换游  ·  /game 房间 文字 查看文本版",
        font=f_foot,
        fill=TEXT_SECONDARY,
    )

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()
