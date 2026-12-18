from __future__ import annotations

import contextlib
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
        round(base[0] * inv + overlay[0] * a),
        round(base[1] * inv + overlay[1] * a),
        round(base[2] * inv + overlay[2] * a),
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
EMERALD: RGB = (106, 214, 164)
TEXT_PRIMARY: RGB = (242, 235, 220)
TEXT_SECONDARY: RGB = (184, 192, 214)
TEXT_MUTED: RGB = (122, 132, 162)
DANGER: RGB = (238, 118, 102)
DANGER_SOFT: RGB = _mix(CARD_BG, ROSE, 0.18)
NEUTRAL_PILL_BG: RGB = _mix(CARD_BG, (255, 242, 210), 0.065)

# ---------------------------------------------------------------------------
# 107-Game Starlight Atlas Registry
# Exact 31 (col 0) + 31 (col 1) + 32 (col 2) = 94 WebUI Room Games
# + 13 Chat-Native Interactive Games = 107 Games Total
# ---------------------------------------------------------------------------
MENU_SECTIONS: tuple[dict[str, Any], ...] = (
    # ==================== Column 0 (3 sections · 31 games) ====================
    {
        "id": "board",
        "category": "棋类",
        "column": 0,
        "title": "经典棋类",
        "subtitle": "传统对弈 · 抽象博弈",
        "accent": GOLD,
        "games": (
            ("chess", "国际象棋", "8×8 星穹西洋棋 · 易位升变"),
            ("go", "迷你围棋", "9/13路手谈 · 提子计目"),
            ("hive", "昆虫棋", "六角蜂巢包围 · 五虫技能"),
            ("gomoku", "五子棋", "15×15 榧木手谈 · 连珠成势"),
            ("xiangqi", "中国象棋", "Pikafish引擎 · 楚河汉界"),
            ("tictactoe", "井字棋", "3×3 极速对弈 · 机锋瞬决"),
            ("othello", "黑白棋", "8×8 绒面翻转 · 反客为主"),
            ("connect4", "四子棋", "6×7 重力落子 · 四子连线"),
            ("ludo", "飞行棋", "高分航站 · 掷六起飞撞机"),
            ("jungle_chess", "斗兽棋", "9×7 河道兽穴 · 狮虎跳河"),
            ("dark_xiangqi", "象棋翻翻棋", "4×8 半盘暗棋 · 隔山打炮"),
            ("luzhanqi", "军棋", "12×5 铁路行营 · 工兵夺旗"),
            ("chinese_checkers", "中国跳棋", "2-6人星盘 · 连环搭桥飞跳"),
            ("quoridor", "步步为营", "9×9 迷宫筑墙 · 十墙封路"),
            ("mancala", "播棋", "2×6 星坑播种 · 连动截胡"),
            ("dots_boxes", "点格棋", "连点封格 · 连锁吞格陷阱"),
        ),
    },
    {
        "id": "card_mahjong",
        "category": "牌局",
        "column": 0,
        "title": "经典牌局 & 麻将",
        "subtitle": "2-8人牌桌 · 智能补位",
        "accent": ROSE,
        "games": (
            ("doudizhu", "斗地主", "3人叫分抢地主 · 炸弹春天"),
            ("mahjong", "星穹麻将", "2-4人立直麻将 · 吃碰杠胡"),
            ("texas_holdem", "星曜德州扑克", "娱乐筹码 · 边池牌型高亮"),
            ("uno", "霓虹UNO", "108张牌 · +2/+4叠爆反转"),
            ("exploding_kittens", "超新星炸弹猫", "拆除预知甩锅 · 步步惊心"),
            ("blackjack", "二十一点", "皇家牌桌 · 1-6人同台对庄"),
            ("paodekuai", "跑得快", "3人48张极速 · 有大必管"),
            ("hearts", "红心大战", "4人传牌躲猪 · 全收猪羊变"),
            ("sevens", "憋七", "黑桃7起手接龙 · 控牌罚分"),
            ("old_maid", "抽鬼牌", "扇形暗抽配对 · 心理捉鬼"),
        ),
    },
    {
        "id": "bluff",
        "category": "推理",
        "column": 0,
        "title": "心理博弈 & 骰弈",
        "subtitle": "概率决胜 · 胆识对决",
        "accent": VIOLET,
        "games": (
            ("liars_dice", "大话骰", "摇盅叫点 · 1点万能/斋局"),
            ("battleship", "海战棋", "8×8 双雷达 · 舰队热力追击"),
            ("pig_dice", "贪心骰子", "3D实心骰 · 搏高分防爆"),
            ("fate_roulette", "命运轮盘", "战术弹巢 · 五种道具对决"),
            ("liars_bar", "骗子酒馆", "暗牌出击 · 翻牌抓包转轮"),
        ),
    },
    # ==================== Column 1 (3 sections · 31 games) ====================
    {
        "id": "tabletop",
        "category": "桌游",
        "column": 1,
        "title": "策略桌游 & 经济版图",
        "subtitle": "双人德策 · 版图经营",
        "accent": AMBER,
        "games": (
            ("rummikub", "拉密", "106数字砖 · 破冰拆组重组"),
            ("jaipur", "斋浦尔", "星市商贸 · 骆驼连售三局"),
            ("lost_cities", "失落的城市", "五大遗迹 · 升序投资豪赌"),
            ("hanamikoji", "花见小路", "七星灵花魁 · 密藏分堆战"),
            ("yahtzee", "快艇骰子", "五骰三掷13轮 · 快艇暴击"),
            ("starlight_duel", "星穹双城对决", "三纪元金字塔 · 军事科技杀"),
            ("splendor", "璀璨宝石", "宝石引擎构建 · 贵族加冕"),
            ("starlight_auction", "星穹拍卖行", "四大拍卖制 · 暗标估价"),
            ("mini_monopoly", "迷你星际大富翁", "24格星港 · 买地建塔交易"),
            ("starlight_settlers", "星海拓荒", "19格星域 · 采矿交易建城"),
            ("carcassonne", "星界卡卡颂", "36块星图瓦片 · 米宝圈地"),
            ("azul", "琉璃花窗", "工坊选砖 · 5×5彩窗镶嵌"),
            ("tsuro", "星河航道", "贝塞尔星轨 · 航道诱敌"),
            ("blokus", "星界拼砖", "21多格砖 · 角对角抢领地"),
            ("auto_battler", "星穹迷你自走棋", "12星灵5羁绊 · 升星回放"),
        ),
    },
    {
        "id": "coop",
        "category": "协作",
        "column": 1,
        "title": "协作共斗 & 肉鸽爬塔",
        "subtitle": "默契共斗 · 肉鸽构筑",
        "accent": EMERALD,
        "games": (
            ("hanabi", "烟花协奏", "盲牌线索 · 燃放五色花火"),
            ("bomb_defusal", "双人拆弹", "面板操盘 · 手册精准核验"),
            ("boss_raid", "秘境共斗", "三层首领 · 羁绊合击破阵"),
            ("coop_minesweeper", "协力扫雷", "声呐扫描 · 共享护盾清场"),
            ("codenames_duet", "双人代号", "双面密钥 · 词海暗号联结"),
            ("the_mind", "心灵感应", "无声同频 · 升序直觉出牌"),
            ("spire_climb", "星穹爬塔", "3层星图构筑 · 遗物肉鸽"),
            ("mirror_escape", "星穹镜像密室", "领航蓝图 · 非对称三关逃生"),
            ("custom_board", "自定义冒险棋", "28格互动 · 模板与DIY工坊"),
        ),
    },
    {
        "id": "puzzle",
        "category": "推理",
        "column": 1,
        "title": "文字解谜 & 联想破译",
        "subtitle": "成语逻辑 · 脑洞问答",
        "accent": JADE,
        "games": (
            ("handle_idiom", "汉兜成语", "声韵调四维 · 汉字Wordle"),
            ("nonogram", "星图数织", "行列数字推理 · 像素星画"),
            ("word_connections", "星穹连词", "32组4×4联想 · 四阶分组"),
            ("mastermind", "珠玑妙算", "6色密码 · 单人破译/互破"),
            ("turtle_soup", "海龟汤", "迷雾卷宗 · 双向出题/多人"),
            ("twenty_questions", "20 问", "默契猜心 · 72题库双向"),
            ("draw_guess", "你画我猜", "灵魂画板 · 视觉模型猜词"),
        ),
    },
    # ==================== Column 2 (3 sections · 32 games) ====================
    {
        "id": "arcade",
        "category": "街机",
        "column": 2,
        "title": "星穹街机 & 音律物理",
        "subtitle": "0-Token 炫光街机",
        "accent": CYAN,
        "games": (
            ("tetris_vs", "星穹俄罗斯方块", "7-Bag垃圾行对轰 · 40行冲刺"),
            ("air_hockey", "霓虹空气曲棍球", "60fps物理冰台 · 7球决胜"),
            ("bubble_bobble", "星晶泡泡龙对决", "六角折射弹射 · 悬空雪崩"),
            ("match3_duel", "星穹三消对战", "8×8共享宝石 · 技能攻防"),
            ("neon_snake", "光轮贪吃蛇", "20×16霓虹光轨 · 围堵封杀"),
            ("starlight_zuma", "星轨祖玛", "螺旋星轨发射 · 磁吸连锁"),
            ("memory_duel", "技能记忆翻牌", "6×6星象配对 · 战术技能卡"),
            ("laser_chess", "星镜折射", "8×10光学镜阵 · 激光奇袭"),
            ("chain_reaction", "量子链爆", "临界充能 · 多米诺清屏"),
            ("peggle", "星辉弹珠", "物理弹射 · 0.1°狙击狂热"),
            ("game_2048", "星穹2048", "双屏对决 · 冰霜陨石冻结"),
            ("planet_merge", "行星大合成", "2D物理碰撞 · 合成超新星"),
            ("starlight_echo", "星盘回响", "8键星穹竖琴 · 记忆协奏"),
            ("starlight_rhythm", "星轨节拍", "4轨星穹音游 · 0ms打歌"),
        ),
    },
    {
        "id": "party",
        "category": "派对",
        "column": 2,
        "title": "多人派对 & 综艺跑团",
        "subtitle": "2-9人同房 · AI 补位",
        "accent": ROSE,
        "games": (
            ("werewolf", "月影狼人杀", "6/9人暗夜推理 · 狼队密聊"),
            ("avalon", "阿瓦隆", "5-8人零淘汰 · 圣杯与刺杀"),
            ("undercover", "谁是卧底", "128组词库 · 白板/自定义"),
            ("draw_relay", "灵魂画手传声筒", "同步画猜接龙 · 演变影院"),
            ("wavelength", "星盘波长", "64组光谱 · 灵媒调频猜"),
            ("starlight_court", "星穹荒诞法庭", "24荒诞案情 · 辩论裁决"),
            ("mini_trpg", "10回合微跑团", "4部微剧本 · D20检定闯关"),
            ("six_nimmt", "谁是牛头王", "2-8人暗出 · 第六张爆雷"),
            ("coup", "政变", "2-6人宫廷吹牛 · 质疑政变"),
            ("skull", "骷髅玫瑰", "2-6人叫价 · 三玫一骷赌胆"),
            ("diamant", "星窟探险", "2-6人探宝 · 独吞圣物防险"),
            ("fake_artist", "伪装画家", "3-6人一笔共画 · 揪潜伏者"),
            ("starlight_dixit", "星穹画语", "64星象画牌 · 诗意混淆投"),
            ("truth_or_dare", "真心话大冒险", "健康分级 · 群聊安全限档"),
        ),
    },
    {
        "id": "mystery",
        "category": "推理",
        "column": 2,
        "title": "侦探追凶 & 暗牌推理",
        "subtitle": "搜证破译 · 零剧透隐身",
        "accent": GOLD,
        "games": (
            ("micro_mystery", "迷你搜证推理", "6原创密室 · 搜证盘问指凶"),
            ("starlight_chase", "星海追凶", "隐身星盗12轮 · 交通网追捕"),
            ("love_letter", "星穹密信", "8种宫廷身份 · 极简推理"),
            ("da_vinci_code", "达芬奇密码", "黑白升序推理 · 连猜破译"),
        ),
    },
)

# Dedicated full-width section for all 13 chat-native interactive games (no WebUI room, no recap)
CHAT_GAME_MENU_SECTION: dict[str, Any] = {
    "id": "chat_games",
    "category": "日常",
    "title": "纯对话日常互动",
    "subtitle": "聊天直玩 · 不进房间 · 不记复盘 · 支持私聊定制",
    "accent": AMBER,
    "games": (
        ("surprise_box", "双向惊喜盲盒", "盲选拆箱 / 暗箱塞盒 · /盲盒"),
        ("taboo_trap", "禁词地雷", "暗箱互相埋雷引爆 · /game 禁词"),
        ("coupon_pouch", "心动扭蛋券包", "保底抽券随时核销 · /game 扭蛋"),
        ("daily_fortune", "每日奇遇签", "每日锁签 / 双人合签 · /运势"),
        ("telepathy_sync", "心灵感应盲答", "先锁后开真默契 · /game 默契"),
        ("fate_dice", "命运骰与剧情卡", "真随机检定 + 剧情卡 · /game 命运骰"),
        ("secret_capsule", "暗号惊喜胶囊", "暗号 / 定时悄悄话 · /game 胶囊"),
        ("number_bomb", "数字炸弹", "区间夹击踩雷惩罚 · /炸弹"),
        ("would_you_rather", "灵魂二选一", "双选盲锁同步揭晓 · /二选一"),
        ("idiom_relay", "成语接龙·飞花令", "四字成语 / 诗词擂台 · /飞花令"),
        ("story_relay", "一句故事接龙", "轮流续写归档微小说 · /故事接龙"),
        ("emoji_charades", "Emoji 猜词", "脑洞表情双向出题 · /猜词"),
        ("daily_quest", "日常心动悬赏", "每日悬赏集星换礼 · /悬赏"),
    ),
    "footer_tip": (
        "管理台自定义",
        "自定义词库 / 任务 / 奖池，支持仅指定私聊生效",
    ),
}

# Canonical 8 top-level categories for `/game 菜单 <分类>` & zoomed category cards
MENU_CATEGORIES: tuple[dict[str, Any], ...] = (
    {
        "key": "棋类",
        "title": "经典棋类",
        "subtitle": "传统棋艺 · 暗棋侦察 · 抽象策略",
        "accent": GOLD,
        "section_ids": ("board",),
        "is_chat": False,
        "aliases": ("棋类", "棋", "棋盘", "经典棋类", "board", "chess"),
    },
    {
        "key": "桌游",
        "title": "策略桌游 & 经济版图",
        "subtitle": "双人德策 · 数字拼接 · 资源谈判",
        "accent": AMBER,
        "section_ids": ("tabletop",),
        "is_chat": False,
        "aliases": (
            "桌游",
            "策略桌游",
            "双人桌游",
            "德策",
            "经济",
            "版图",
            "tabletop",
            "duel_tabletop",
            "boardgame",
        ),
    },
    {
        "key": "牌局",
        "title": "经典牌局 & 麻将",
        "subtitle": "扑克麻将 · 2-8人同桌 · 智能 AI 补位",
        "accent": ROSE,
        "section_ids": ("card_mahjong",),
        "is_chat": False,
        "aliases": (
            "牌局",
            "牌",
            "扑克",
            "麻将",
            "卡牌",
            "经典牌局",
            "card",
            "cards",
            "card_mahjong",
            "poker",
            "mahjong",
        ),
    },
    {
        "key": "派对",
        "title": "多人派对 & 综艺跑团",
        "subtitle": "社交破冰 · 涂鸦脑洞 · 吹牛叫价 · 跑团辩论",
        "accent": ROSE,
        "section_ids": ("party",),
        "is_chat": False,
        "aliases": (
            "派对",
            "聚会",
            "社交",
            "综艺",
            "跑团",
            "多人派对",
            "party",
            "social",
            "card_party",
        ),
    },
    {
        "key": "街机",
        "title": "星穹街机 & 音律物理",
        "subtitle": "0-Token 实时竞技 · 消除弹射 · 节奏音游",
        "accent": CYAN,
        "section_ids": ("arcade",),
        "is_chat": False,
        "aliases": (
            "街机",
            "视觉",
            "音律",
            "音游",
            "物理",
            "消除",
            "竞技",
            "实时",
            "arcade",
            "action",
            "rhythm",
        ),
    },
    {
        "key": "协作",
        "title": "协作共斗 & 肉鸽爬塔",
        "subtitle": "双人默契 · 非对称密室 · 肉鸽卡牌 · 自由DIY",
        "accent": EMERALD,
        "section_ids": ("coop",),
        "is_chat": False,
        "aliases": (
            "协作",
            "合作",
            "共斗",
            "肉鸽",
            "爬塔",
            "密室",
            "双人协作",
            "coop",
            "co-op",
            "roguelike",
        ),
    },
    {
        "key": "推理",
        "title": "推理解谜 & 心理博弈",
        "subtitle": "文字成语 · 逻辑数织 · 密室追凶 · 概率博弈",
        "accent": VIOLET,
        "section_ids": ("puzzle", "mystery", "bluff"),
        "is_chat": False,
        "aliases": (
            "推理",
            "解谜",
            "谜题",
            "文字",
            "侦探",
            "博弈",
            "心理博弈",
            "骰弈",
            "deduction",
            "puzzle",
            "puzzle_party",
            "mystery",
            "bluff",
        ),
    },
    {
        "key": "日常",
        "title": "纯对话日常互动",
        "subtitle": "13 款聊天直玩 · 不进房间 · 不记复盘 · 融入日常",
        "accent": AMBER,
        "section_ids": ("chat_games",),
        "is_chat": True,
        "aliases": (
            "日常",
            "纯对话",
            "对话",
            "对话游戏",
            "聊天",
            "互动",
            "日常互动",
            "盲盒",
            "chat",
            "chat_games",
            "daily",
        ),
    },
)

_MENU_CATEGORY_MAP: dict[str, dict[str, Any]] = {
    alias.strip().lower(): cat
    for cat in MENU_CATEGORIES
    for alias in (cat["key"], cat["title"], *cat["aliases"])
    if alias and alias.strip()
}

_SECTIONS_BY_ID: dict[str, dict[str, Any]] = {sec["id"]: sec for sec in MENU_SECTIONS}


def resolve_menu_category(raw: str | None) -> str | None:
    """Resolve a user-supplied category string/alias to one of the 8 canonical keys."""
    key = str(raw or "").strip().lower()
    if not key:
        return None
    direct = _MENU_CATEGORY_MAP.get(key)
    if direct is not None:
        return str(direct["key"])
    for alias, cat in _MENU_CATEGORY_MAP.items():
        if len(alias) >= 2 and (alias in key or key in alias):
            return str(cat["key"])
    return None


def get_menu_category_spec(raw: str | None) -> dict[str, Any] | None:
    """Return the full ``MENU_CATEGORIES`` dict entry for ``raw`` (or ``None``)."""
    canonical = resolve_menu_category(raw)
    if canonical is None:
        return None
    for cat in MENU_CATEGORIES:
        if cat["key"] == canonical:
            return cat
    return None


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
    steps = max(1, height // 4)
    for idx in range(steps + 1):
        t = idx / steps
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        y0 = idx * 4
        draw.rectangle((0, y0, width, min(height, y0 + 4)), fill=(r, g, b, 255))

    for cx, cy, rad, col, max_alpha in (
        (int(width * 0.10), 40, 340, JADE, 30),
        (int(width * 0.90), 80, 320, GOLD, 24),
        (int(width * 0.50), height - 40, 380, CYAN, 18),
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
        with contextlib.suppress(OSError, ValueError):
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


def _draw_game_row(
    draw: Any,
    *,
    x0: int,
    y0: int,
    width: int,
    row_h: int,
    idx: int,
    label: str,
    desc: str,
    accent: RGB,
    is_on: bool,
    f_game: Any,
    f_desc: Any,
    f_badge: Any,
    min_desc_offset: int,
    dot_inset: int = 16,
    pad_right: int = 14,
) -> None:
    """Draw one cleanly aligned game row with guaranteed zero label/desc overlap."""
    if idx % 2 == 1:
        draw.rounded_rectangle(
            (x0 + 8, y0 + 2, x0 + width - 8, y0 + row_h - 2),
            radius=7,
            fill=ROW_ALT_BG,
        )
    dot_col = accent if is_on else TEXT_MUTED
    dot_r = 3
    dot_cy = y0 + row_h // 2
    draw.ellipse(
        (x0 + dot_inset, dot_cy - dot_r, x0 + dot_inset + dot_r * 2, dot_cy + dot_r),
        fill=dot_col,
    )
    name_x = x0 + dot_inset + 14
    name_col = TEXT_PRIMARY if is_on else TEXT_MUTED
    g_bbox = draw.textbbox((0, 0), label, font=f_game)
    g_h = g_bbox[3] - g_bbox[1]
    name_y = y0 + (row_h - g_h) // 2 - g_bbox[1]
    draw.text((name_x, name_y), label, font=f_game, fill=name_col)

    name_w = int(_text_width(draw, label, f_game))
    desc_x = max(x0 + min_desc_offset, name_x + name_w + 10)
    right_limit = x0 + width - pad_right
    if not is_on:
        tag_w = int(_text_width(draw, "已关", f_badge) + 14)
        _draw_pill(
            draw,
            right_limit - tag_w,
            y0 + max(3, (row_h - 20) // 2),
            "已关",
            f_badge,
            fill=DANGER_SOFT,
            outline=_mix(CARD_BG, ROSE, 0.60),
            text_color=DANGER,
            pad_x=7,
            pad_y=2,
        )
        right_limit -= tag_w + 8

    avail_desc = max(48, right_limit - desc_x)
    clipped_desc = _truncate(draw, desc, f_desc, avail_desc)
    d_bbox = draw.textbbox((0, 0), clipped_desc or "A", font=f_desc)
    d_h = d_bbox[3] - d_bbox[1]
    desc_y = y0 + (row_h - d_h) // 2 - d_bbox[1]
    draw.text(
        (desc_x, desc_y),
        clipped_desc,
        font=f_desc,
        fill=TEXT_SECONDARY if is_on else TEXT_MUTED,
    )


def _render_category_zoom_card(
    cat_spec: dict[str, Any],
    *,
    enabled_games: Mapping[str, bool],
    enabled_chat_games: Mapping[str, bool] | None,
    group_count: int,
    group_limit: int,
    group_enabled: bool,
    private_count: int,
    private_limit: int,
    private_enabled: bool,
    version: str,
    logo_path: Path | None,
) -> bytes | None:
    """Render a spacious, high-legibility zoomed single-category Starlight card."""
    f_title = _font(27, bold=True)
    f_sub = _font(14)
    f_sec = _font(18, bold=True)
    f_sec_sub = _font(12)
    f_game = _font(15, bold=True)
    f_desc = _font(13)
    f_pill = _font(13, bold=True)
    f_foot = _font(13)
    if not all((f_title, f_sub, f_sec, f_sec_sub, f_game, f_desc, f_pill, f_foot)):
        return None

    is_chat = bool(cat_spec.get("is_chat"))
    accent: RGB = cat_spec["accent"]
    chat_status_map = enabled_chat_games or {}

    sections_to_draw: list[dict[str, Any]] = []
    if is_chat:
        sections_to_draw.append(CHAT_GAME_MENU_SECTION)
    else:
        for sid in cat_spec["section_ids"]:
            sec = _SECTIONS_BY_ID.get(sid)
            if sec is not None:
                sections_to_draw.append(sec)

    total_in_cat = sum(len(s["games"]) for s in sections_to_draw)
    enabled_in_cat = sum(
        1
        for s in sections_to_draw
        for gk, _lbl, _dsc in s["games"]
        if (chat_status_map.get(gk, True) if is_chat else enabled_games.get(gk, True))
    )

    width = 1120
    pad_x = 30
    inner_w = width - pad_x * 2
    header_h = 122
    sec_head_h = 44
    row_h = 40
    sec_pad_b = 14
    sec_gap = 14
    footer_h = 78

    # Compute exact card heights (2-column interior for sections with >= 6 games)
    section_heights: list[tuple[dict[str, Any], int, int]] = []
    for sec in sections_to_draw:
        count = len(sec["games"])
        cols = 2 if count >= 6 else 1
        rows = (count + cols - 1) // cols
        card_h = sec_head_h + rows * row_h + sec_pad_b
        section_heights.append((sec, cols, card_h))

    body_h = sum(h + sec_gap for _s, _c, h in section_heights) - sec_gap
    height = header_h + 10 + body_h + sec_gap + footer_h + 16

    img = _build_backdrop(width, height)
    draw = ImageDraw.Draw(img)

    # Header card
    draw.rounded_rectangle(
        (pad_x, 20, width - pad_x, header_h - 4),
        radius=18,
        fill=CARD_BG,
        outline=_mix(CARD_BG, accent, 0.58),
        width=1,
    )
    _paste_logo(img, logo_path, pad_x + 18, 34, 68)

    title_x = pad_x + 102
    cat_key = str(cat_spec["key"])
    title_str = f"星光游戏伴侣 · {cat_spec['title']}"
    draw.text((title_x, 34), title_str, font=f_title, fill=TEXT_PRIMARY)

    ver_tag = f"v{version}  ·  " if version else ""
    kind_label = "纯对话日常玩法" if is_chat else "房间游戏"
    sub_str = (
        f"{ver_tag}分类【{cat_key}】已开放 {enabled_in_cat}/{total_in_cat} 款{kind_label}"
        f"  ·  {cat_spec['subtitle']}"
    )
    draw.text(
        (title_x, 73),
        _truncate(draw, sub_str, f_sub, inner_w - 130),
        font=f_sub,
        fill=TEXT_SECONDARY,
    )

    # Top-right pills: Category count pill + room capacity pills
    right_edge = width - pad_x - 18
    cat_pill_txt = f"{cat_key} · {total_in_cat} 款"
    cat_pill_w = int(_text_width(draw, cat_pill_txt, f_pill) + 24)
    _draw_pill(
        draw,
        right_edge - cat_pill_w,
        36,
        cat_pill_txt,
        f_pill,
        fill=_mix(CARD_BG, accent, 0.18),
        outline=_mix(CARD_BG, accent, 0.65),
        text_color=accent,
    )
    if not is_chat:
        g_cap = "不限" if group_limit == 0 else str(group_limit)
        p_cap = "不限" if private_limit == 0 else str(private_limit)
        cap_txt = f"群 {group_count}/{g_cap} · 私 {private_count}/{p_cap}"
        cap_ok = group_enabled or private_enabled
        cap_w = int(_text_width(draw, cap_txt, f_pill) + 24)
        _draw_pill(
            draw,
            right_edge - cat_pill_w - cap_w - 10,
            36,
            cap_txt,
            f_pill,
            fill=GOLD_SOFT if cap_ok else DANGER_SOFT,
            outline=_mix(CARD_BG, GOLD if cap_ok else ROSE, 0.58),
            text_color=GOLD if cap_ok else DANGER,
        )

    # Section cards
    cur_y = header_h + 10
    for sec, cols, card_h in section_heights:
        s_accent: RGB = sec["accent"]
        games = sec["games"]
        draw.rounded_rectangle(
            (pad_x, cur_y, width - pad_x, cur_y + card_h),
            radius=16,
            fill=_mix(CARD_BG, s_accent, 0.03) if is_chat else CARD_BG,
            outline=_mix(CARD_BG, s_accent, 0.50),
            width=1,
        )
        draw.rounded_rectangle(
            (pad_x + 14, cur_y + 12, pad_x + 19, cur_y + 34),
            radius=3,
            fill=s_accent,
        )
        draw.text((pad_x + 28, cur_y + 11), sec["title"], font=f_sec, fill=TEXT_PRIMARY)
        s_sub = f"{len(games)}款 · {sec['subtitle']}"
        s_sub_w = _text_width(draw, s_sub, f_sec_sub)
        draw.text(
            (width - pad_x - 16 - s_sub_w, cur_y + 16),
            s_sub,
            font=f_sec_sub,
            fill=s_accent,
        )
        draw.line(
            (pad_x + 14, cur_y + sec_head_h - 2, width - pad_x - 14, cur_y + sec_head_h - 2),
            fill=_mix(CARD_BG, s_accent, 0.26),
            width=1,
        )

        if cols == 2:
            rows = (len(games) + 1) // 2
            col_gap = 16
            sub_w = (inner_w - 16 - col_gap) // 2
            mid_x = pad_x + 8 + sub_w + col_gap // 2
            draw.line(
                (mid_x, cur_y + sec_head_h + 6, mid_x, cur_y + card_h - sec_pad_b),
                fill=_mix(CARD_BG, s_accent, 0.16),
                width=1,
            )
            for idx, (gk, g_lbl, g_dsc) in enumerate(games):
                c_idx = 0 if idx < rows else 1
                r_idx = idx if c_idx == 0 else idx - rows
                rx = pad_x + 8 + c_idx * (sub_w + col_gap)
                ry = cur_y + sec_head_h + r_idx * row_h
                is_on = bool(
                    chat_status_map.get(gk, True)
                    if is_chat
                    else enabled_games.get(gk, True)
                )
                _draw_game_row(
                    draw,
                    x0=rx,
                    y0=ry,
                    width=sub_w,
                    row_h=row_h,
                    idx=r_idx,
                    label=g_lbl,
                    desc=g_dsc,
                    accent=s_accent,
                    is_on=is_on,
                    f_game=f_game,
                    f_desc=f_desc,
                    f_badge=f_sec_sub,
                    min_desc_offset=162,
                    dot_inset=12,
                    pad_right=10,
                )
            # Fill odd bottom-right slot for chat_games tip
            if is_chat and len(games) < rows * 2 and sec.get("footer_tip"):
                tip_badge, tip_text = sec["footer_tip"]
                rx = pad_x + 8 + (sub_w + col_gap)
                ry = cur_y + sec_head_h + (rows - 1) * row_h
                draw.rounded_rectangle(
                    (rx + 6, ry + 4, rx + sub_w - 6, ry + row_h - 4),
                    radius=8,
                    fill=_mix(CARD_BG, GOLD, 0.08),
                    outline=_mix(CARD_BG, GOLD, 0.28),
                    width=1,
                )
                bw = _draw_pill(
                    draw,
                    rx + 12,
                    ry + 8,
                    tip_badge,
                    f_sec_sub,
                    fill=GOLD_SOFT,
                    outline=_mix(CARD_BG, GOLD, 0.55),
                    text_color=GOLD,
                    pad_x=8,
                    pad_y=3,
                )
                tx = rx + 12 + bw + 8
                draw.text(
                    (tx, ry + 12),
                    _truncate(draw, tip_text, f_desc, max(60, rx + sub_w - 14 - tx)),
                    font=f_desc,
                    fill=TEXT_SECONDARY,
                )
        else:
            for idx, (gk, g_lbl, g_dsc) in enumerate(games):
                ry = cur_y + sec_head_h + idx * row_h
                is_on = bool(
                    chat_status_map.get(gk, True)
                    if is_chat
                    else enabled_games.get(gk, True)
                )
                _draw_game_row(
                    draw,
                    x0=pad_x + 6,
                    y0=ry,
                    width=inner_w - 12,
                    row_h=row_h,
                    idx=idx,
                    label=g_lbl,
                    desc=g_dsc,
                    accent=s_accent,
                    is_on=is_on,
                    f_game=f_game,
                    f_desc=f_desc,
                    f_badge=f_sec_sub,
                    min_desc_offset=190,
                    dot_inset=16,
                    pad_right=16,
                )

        cur_y += card_h + sec_gap

    # Footer bar with discovery & category switcher
    fy = height - footer_h - 14
    draw.rounded_rectangle(
        (pad_x, fy, width - pad_x, fy + footer_h),
        radius=14,
        fill=CARD_ALT_BG,
        outline=CARD_BORDER,
        width=1,
    )
    draw.text(
        (pad_x + 18, fy + 13),
        f"快速启动：/game <游戏名>  ·  /game 随机 {cat_key}  ·  /game 搜 <关键词>  ·  /game 菜单 查看全 107 款图鉴",
        font=f_pill,
        fill=GOLD,
    )
    cats_bar = "全部分类（/game 菜单 <分类>）：" + "  ·  ".join(
        f"[{c['key']}]" if c["key"] == cat_key else str(c["key"])
        for c in MENU_CATEGORIES
    )
    draw.text(
        (pad_x + 18, fy + 43),
        _truncate(draw, cats_bar, f_foot, inner_w - 36),
        font=f_foot,
        fill=TEXT_SECONDARY,
    )

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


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
    category: str | None = None,
) -> bytes | None:
    """Render either a zoomed category card or the full 107-Game 3-column Starlight Atlas PNG."""
    if not _PIL_AVAILABLE or Image is None:
        return None

    # Zoomed single-category card mode when a valid category filter is provided
    if category:
        cat_spec = get_menu_category_spec(category)
        if cat_spec is not None:
            return _render_category_zoom_card(
                cat_spec,
                enabled_games=enabled_games,
                enabled_chat_games=enabled_chat_games,
                group_count=group_count,
                group_limit=group_limit,
                group_enabled=group_enabled,
                private_count=private_count,
                private_limit=private_limit,
                private_enabled=private_enabled,
                version=version,
                logo_path=logo_path,
            )

    f_title = _font(28, bold=True)
    f_sub = _font(14)
    f_sec = _font(17, bold=True)
    f_sec_sub = _font(12)
    f_game = _font(14, bold=True)
    f_desc = _font(12)
    f_pill = _font(13, bold=True)
    f_foot = _font(13)
    if not all((f_title, f_sub, f_sec, f_sec_sub, f_game, f_desc, f_pill, f_foot)):
        return None

    # 3-Column Starlight Atlas geometry (1560px wide -> ~1:1 balanced aspect ratio!)
    width = 1560
    pad_x = 32
    col_gap = 18
    num_cols = 3
    col_w = (width - pad_x * 2 - col_gap * (num_cols - 1)) // num_cols

    header_h = 124
    sec_head_h = 38
    row_h = 30
    sec_pad_b = 10
    sec_gap = 12
    footer_h = 78

    col_heights = [0, 0, 0]
    for sec in MENU_SECTIONS:
        c = int(sec["column"])
        h = sec_head_h + len(sec["games"]) * row_h + sec_pad_b
        col_heights[c] += h + sec_gap
    room_grid_h = max(col_heights) - sec_gap

    chat_games = CHAT_GAME_MENU_SECTION["games"]
    chat_cols = 3
    chat_rows = (len(chat_games) + chat_cols - 1) // chat_cols  # 13 games -> 5 rows (5+5+3)
    chat_box_h = sec_head_h + chat_rows * row_h + sec_pad_b

    height = header_h + 10 + room_grid_h + sec_gap + chat_box_h + sec_gap + footer_h + 16

    img = _build_backdrop(width, height)
    draw = ImageDraw.Draw(img)

    # Header card
    draw.rounded_rectangle(
        (pad_x, 20, width - pad_x, header_h - 4),
        radius=18,
        fill=CARD_BG,
        outline=_mix(CARD_BG, GOLD, 0.54),
        width=1,
    )
    _paste_logo(img, logo_path, pad_x + 18, 34, 68)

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
    grand_total = total_games + chat_total

    title_x = pad_x + 102
    draw.text(
        (title_x, 34),
        "星光游戏伴侣 · 百星纪元全景图鉴",
        font=f_title,
        fill=TEXT_PRIMARY,
    )
    ver_tag = f"v{version}  ·  " if version else ""
    draw.text(
        (title_x, 74),
        (
            f"{ver_tag}已开放 {enabled_total}/{total_games} 款房间游戏"
            f" · {chat_enabled_total}/{chat_total} 款纯对话互动"
            "  ·  直接告诉 Bot「我想玩 XXX」或发 /game <游戏名> 即可开玩"
        ),
        font=f_sub,
        fill=TEXT_SECONDARY,
    )

    # Top-right pills: Atlas total badge + capacity badges
    def _cap_text(label: str, cur: int, lim: int, ok: bool) -> tuple[str, bool]:
        cap = "不限" if lim == 0 else str(lim)
        suffix = "" if ok else "·已关"
        return f"{label} {cur}/{cap}{suffix}", ok

    atlas_txt = f"{grand_total} 款游戏 · {total_games} 房间 + {chat_total} 日常"
    g_txt, g_ok = _cap_text("群聊", group_count, group_limit, group_enabled)
    p_txt, p_ok = _cap_text("私聊", private_count, private_limit, private_enabled)
    atlas_w = int(_text_width(draw, atlas_txt, f_pill) + 24)
    g_w = int(_text_width(draw, g_txt, f_pill) + 24)
    p_w = int(_text_width(draw, p_txt, f_pill) + 24)
    right_edge = width - pad_x - 18

    _draw_pill(
        draw,
        right_edge - p_w,
        36,
        p_txt,
        f_pill,
        fill=JADE_SOFT if p_ok else DANGER_SOFT,
        outline=_mix(CARD_BG, JADE if p_ok else ROSE, 0.60),
        text_color=JADE if p_ok else DANGER,
    )
    _draw_pill(
        draw,
        right_edge - p_w - g_w - 10,
        36,
        g_txt,
        f_pill,
        fill=GOLD_SOFT if g_ok else DANGER_SOFT,
        outline=_mix(CARD_BG, GOLD if g_ok else ROSE, 0.60),
        text_color=GOLD if g_ok else DANGER,
    )
    _draw_pill(
        draw,
        right_edge - p_w - g_w - atlas_w - 20,
        36,
        atlas_txt,
        f_pill,
        fill=_mix(CARD_BG, CYAN, 0.16),
        outline=_mix(CARD_BG, CYAN, 0.62),
        text_color=CYAN,
    )

    # 3 balanced columns of category cards (31 + 31 + 32 = 94 WebUI room games)
    col_y = [header_h + 10, header_h + 10, header_h + 10]
    for sec in MENU_SECTIONS:
        c = int(sec["column"])
        x0 = pad_x + c * (col_w + col_gap)
        y0 = col_y[c]
        accent: RGB = sec["accent"]
        games = sec["games"]
        card_h = sec_head_h + len(games) * row_h + sec_pad_b

        draw.rounded_rectangle(
            (x0, y0, x0 + col_w, y0 + card_h),
            radius=15,
            fill=CARD_BG,
            outline=_mix(CARD_BG, accent, 0.44),
            width=1,
        )
        draw.rounded_rectangle(
            (x0 + 13, y0 + 10, x0 + 18, y0 + 30),
            radius=3,
            fill=accent,
        )
        draw.text((x0 + 26, y0 + 9), sec["title"], font=f_sec, fill=TEXT_PRIMARY)

        title_end = x0 + 26 + int(_text_width(draw, sec["title"], f_sec))
        sub_txt = f"{len(games)}款 · {sec['subtitle']}"
        max_sub_w = max(80, (x0 + col_w - 14) - (title_end + 10))
        clipped_sub = _truncate(draw, sub_txt, f_sec_sub, max_sub_w)
        sub_w = _text_width(draw, clipped_sub, f_sec_sub)
        draw.text(
            (x0 + col_w - 14 - sub_w, y0 + 13),
            clipped_sub,
            font=f_sec_sub,
            fill=accent,
        )
        draw.line(
            (x0 + 13, y0 + sec_head_h - 2, x0 + col_w - 13, y0 + sec_head_h - 2),
            fill=_mix(CARD_BG, accent, 0.24),
            width=1,
        )

        for idx, (g_key, g_label, g_desc) in enumerate(games):
            ry = y0 + sec_head_h + idx * row_h
            is_on = bool(enabled_games.get(g_key, True))
            _draw_game_row(
                draw,
                x0=x0,
                y0=ry,
                width=col_w,
                row_h=row_h,
                idx=idx,
                label=g_label,
                desc=g_desc,
                accent=accent,
                is_on=is_on,
                f_game=f_game,
                f_desc=f_desc,
                f_badge=f_sec_sub,
                min_desc_offset=162,
                dot_inset=16,
                pad_right=14,
            )

        col_y[c] = y0 + card_h + sec_gap

    # Dedicated full-width 3-column box for all 13 chat-native interactive games
    chat_y0 = max(col_y)
    chat_x0 = pad_x
    chat_x1 = width - pad_x
    chat_accent: RGB = CHAT_GAME_MENU_SECTION["accent"]
    chat_bg = _mix(CARD_BG, chat_accent, 0.045)
    draw.rounded_rectangle(
        (chat_x0, chat_y0, chat_x1, chat_y0 + chat_box_h),
        radius=15,
        fill=chat_bg,
        outline=_mix(CARD_BG, chat_accent, 0.56),
        width=1,
    )
    draw.rounded_rectangle(
        (chat_x0 + 13, chat_y0 + 10, chat_x0 + 18, chat_y0 + 30),
        radius=3,
        fill=chat_accent,
    )
    draw.text(
        (chat_x0 + 26, chat_y0 + 9),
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
        (chat_x1 - 16 - chat_sub_w, chat_y0 + 13),
        chat_sub_txt,
        font=f_sec_sub,
        fill=chat_accent,
    )
    draw.line(
        (chat_x0 + 13, chat_y0 + sec_head_h - 2, chat_x1 - 13, chat_y0 + sec_head_h - 2),
        fill=_mix(CARD_BG, chat_accent, 0.28),
        width=1,
    )

    inner_pad = 12
    inner_gap = 18
    inner_col_w = (chat_x1 - chat_x0 - inner_pad * 2 - inner_gap * (chat_cols - 1)) // chat_cols
    for div_idx in range(1, chat_cols):
        div_x = chat_x0 + inner_pad + div_idx * inner_col_w + (div_idx - 1) * inner_gap + inner_gap // 2
        draw.line(
            (
                div_x,
                chat_y0 + sec_head_h + 6,
                div_x,
                chat_y0 + chat_box_h - sec_pad_b - 2,
            ),
            fill=_mix(CARD_BG, chat_accent, 0.16),
            width=1,
        )

    for idx, (g_key, g_label, g_desc) in enumerate(chat_games):
        sub_col = idx // chat_rows
        row_idx = idx % chat_rows
        cx = chat_x0 + inner_pad + sub_col * (inner_col_w + inner_gap)
        ry = chat_y0 + sec_head_h + row_idx * row_h
        is_on = bool(chat_status_map.get(g_key, True))
        _draw_game_row(
            draw,
            x0=cx,
            y0=ry,
            width=inner_col_w,
            row_h=row_h,
            idx=row_idx,
            label=g_label,
            desc=g_desc,
            accent=chat_accent,
            is_on=is_on,
            f_game=f_game,
            f_desc=f_desc,
            f_badge=f_sec_sub,
            min_desc_offset=148,
            dot_inset=10,
            pad_right=10,
        )

    # Fill the remaining 2 slots at bottom-right of Col 2 (rows 3..4) with a clean workshop tip box
    remaining_rows = chat_rows * chat_cols - len(chat_games)
    if remaining_rows >= 1 and CHAT_GAME_MENU_SECTION.get("footer_tip"):
        tip_badge, tip_text = CHAT_GAME_MENU_SECTION["footer_tip"]
        start_row = chat_rows - remaining_rows
        cx = chat_x0 + inner_pad + (chat_cols - 1) * (inner_col_w + inner_gap)
        ry0 = chat_y0 + sec_head_h + start_row * row_h + 3
        ry1 = chat_y0 + sec_head_h + chat_rows * row_h - 3
        draw.rounded_rectangle(
            (cx + 6, ry0, cx + inner_col_w - 6, ry1),
            radius=10,
            fill=_mix(CARD_BG, GOLD, 0.075),
            outline=_mix(CARD_BG, GOLD, 0.28),
            width=1,
        )
        bw = _draw_pill(
            draw,
            cx + 14,
            ry0 + 7,
            tip_badge,
            f_sec_sub,
            fill=GOLD_SOFT,
            outline=_mix(CARD_BG, GOLD, 0.52),
            text_color=GOLD,
            pad_x=8,
            pad_y=2,
        )
        draw.text(
            (cx + 14 + bw + 10, ry0 + 10),
            "零房间直玩 · 可设仅指定私聊生效",
            font=f_sec_sub,
            fill=GOLD,
        )
        if remaining_rows >= 2:
            draw.text(
                (cx + 14, ry0 + 33),
                _truncate(draw, tip_text, f_desc, inner_col_w - 28),
                font=f_desc,
                fill=TEXT_SECONDARY,
            )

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
        (pad_x + 18, fy + 13),
        "百星目录探索与快捷指令",
        font=f_pill,
        fill=GOLD,
    )
    quick_tips = (
        "/game 搜 <关键词>  全 107 款模糊检索",
        "/game 随机 [分类]  手气不错随机推荐/开房",
        "/game 菜单 <分类>  放大单类图鉴（棋类/桌游/牌局/派对/街机/协作/推理/日常）",
    )
    draw.text(
        (pad_x + 186, fy + 14),
        "   ·   ".join(quick_tips),
        font=f_foot,
        fill=TEXT_PRIMARY,
    )
    cmds = (
        "/game <游戏名>  快速开房",
        "/game 房间  查看运行中房间与玩家",
        "/game 切换 <游戏>  原地切游",
        "/game 战绩  个人战绩与成就",
        "/game 菜单 文字  纯文本目录",
    )
    draw.text(
        (pad_x + 18, fy + 44),
        "     ·     ".join(cmds),
        font=f_foot,
        fill=TEXT_SECONDARY,
    )

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


# Public alias matching v0.20 menu API naming
render_menu_card = render_game_menu_card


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
        empty_sub = "直接告诉 Bot「我想玩狼人杀 / 斗兽棋 / 俄罗斯方块」或发 /game 随机 即可开房！"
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
            draw.rounded_rectangle(
                (pad_x + 12, cur_y + 14, pad_x + 17, cur_y + card_h - 14),
                radius=3,
                fill=status_col,
            )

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

            age_txt = _format_age(float(r.get("idle_seconds") or 0))
            age_w = _text_width(draw, age_txt, f_meta)
            draw.text(
                (width - pad_x - 18 - age_w, cur_y + 18),
                age_txt,
                font=f_meta,
                fill=TEXT_MUTED,
            )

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

            draw.line(
                (tx, cur_y + 74, width - pad_x - 18, cur_y + 74),
                fill=_mix(CARD_BG, (148, 198, 178), 0.16),
                width=1,
            )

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
        "提示：/game 菜单 查看全 107 款图鉴 · /game 搜 <词> 检索 · /game 随机 推荐 · /game 切换 <游戏>",
        font=f_foot,
        fill=TEXT_SECONDARY,
    )

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()
