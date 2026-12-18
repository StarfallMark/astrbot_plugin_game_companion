"""Two-way chat-native Emoji Charades game (Emoji 猜词大作战).

Lives directly in everyday QQ / WeChat / AstrBot conversations without WebUI rooms
or match recaps:
- Curated built-in bank of 66 clever Emoji puzzles across 6 categories
  (``电影``, ``动漫``, ``成语``, ``美食``, ``日常梗``, ``歌曲``) plus Admin custom
  puzzles strictly scoped by ``private_targets``.
- Bidirectional play:
  * ``bot_hosts``: Bot/System draws a puzzle and displays ONLY the Emoji chain +
    category; the user guesses naturally in chat or via command/tool (up to 5 tries
    with optional 1-click hint). Answers and aliases match case- and punctuation-
    insensitively.
  * ``user_hosts``: User submits a custom Emoji puzzle + secret answer for Bot to
    guess; the secret answer and aliases are sealed on the backend and NEVER leaked
    into ``build_context_hint`` or bot-facing views while the round is active.
- Tracks per-conversation win streaks, best streaks, and scores with atomic JSON
  persistence and full Admin CRUD.
"""

from __future__ import annotations

import contextlib
import random
import re
import secrets
import threading
import time
from collections.abc import Mapping, Sequence
from copy import deepcopy
from pathlib import Path
from typing import Any, Literal

from ..chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

RoundMode = Literal["bot_hosts", "user_hosts"]
ViewerKind = Literal["bot", "user", "admin"]

_DEFAULT_STORAGE_FILENAME = "emoji_charades.json"
_DEFAULT_MAX_TRIES = 5
_MIN_TRIES = 1
_MAX_TRIES = 10
_DEFAULT_ROUND_TTL_SECONDS = 24 * 3600
_MAX_CUSTOM_PUZZLES = 200
_MAX_TRACKED_CONVERSATIONS = 200
_MAX_RECENT_PUZZLES = 32
_MAX_HISTORY_PER_CONV = 20

_NORM_STRIP_RE = re.compile(
    r"[\s`~!@#$%^&*()\-_=+\[\]{}\\|;:'\",.<>/?，。！？、；：‘’“”（）【】《》·…—～]+"
)
_ALIAS_SPLIT_RE = re.compile(r"[,，;；|｜/\r\n]+")
_GUESS_PREFIX_RE = re.compile(
    r"^(?:我猜(?:是|一下|一猜)?|猜(?:一下|一猜|是)?|答案(?:是|为)?|是不是|难道是|应该是|会不会是)\s*[:：]?\s*(.+?)\s*[?？!！。~～]*$"
)
_BOT_QUOTED_GUESS_RE = re.compile(r"[「『《\"“]([^「『《\"”」』》]{1,24})[」』》\"”]")

_HINT_PHRASES: frozenset[str] = frozenset(
    {
        "提示",
        "给个提示",
        "求提示",
        "来个提示",
        "要提示",
        "给提示",
        "一点提示",
        "hint",
    }
)
_GIVE_UP_PHRASES: frozenset[str] = frozenset(
    {
        "放弃",
        "认输",
        "投降",
        "猜不出",
        "猜不出来",
        "猜不到",
        "不会",
        "不知道答案",
        "看答案",
        "揭晓答案",
        "公布答案",
        "giveup",
        "give up",
    }
)
_CHAT_FILLER_WORDS: frozenset[str] = frozenset(
    {
        "哈哈",
        "哈哈哈",
        "哈哈哈哈",
        "hhh",
        "hhhh",
        "嗯",
        "嗯嗯",
        "好",
        "好的",
        "好吧",
        "行",
        "可以",
        "谢谢",
        "太难了",
        "好难",
        "好难啊",
        "有点难",
        "笑死",
        "哇",
        "哦",
        "哦哦",
        "啊",
        "哎",
        "诶",
        "？",
        "?",
        "...",
        "……",
    }
)

PUZZLE_CATEGORIES: tuple[str, ...] = (
    "电影",
    "动漫",
    "成语",
    "美食",
    "日常梗",
    "歌曲",
)

_CATEGORY_ALIASES: dict[str, str] = {
    "电影": "电影",
    "movie": "电影",
    "movies": "电影",
    "film": "电影",
    "影视": "电影",
    "动漫": "动漫",
    "动画": "动漫",
    "番剧": "动漫",
    "anime": "动漫",
    "成语": "成语",
    "idiom": "成语",
    "idioms": "成语",
    "俗语": "成语",
    "美食": "美食",
    "食物": "美食",
    "吃的": "美食",
    "food": "美食",
    "菜": "美食",
    "日常梗": "日常梗",
    "日常": "日常梗",
    "梗": "日常梗",
    "网络梗": "日常梗",
    "meme": "日常梗",
    "daily": "日常梗",
    "歌曲": "歌曲",
    "音乐": "歌曲",
    "歌": "歌曲",
    "song": "歌曲",
    "music": "歌曲",
    "自定义": "自定义",
    "custom": "自定义",
}


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _normalize_match_text(text: Any) -> str:
    return _NORM_STRIP_RE.sub("", str(text or "").strip().lower())


def _normalize_aliases(raw: Any, answer: str = "") -> list[str]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, str):
        parts: Sequence[Any] = _ALIAS_SPLIT_RE.split(raw)
    elif isinstance(raw, (list, tuple, set)):
        parts = list(raw)
    else:
        raise TypeError("别名（aliases）必须是字符串或字符串列表。")
    ans_norm = _normalize_match_text(answer)
    out: list[str] = []
    seen: set[str] = set()
    for entry in parts:
        cleaned = _clean(entry, 48)
        if not cleaned:
            continue
        norm = _normalize_match_text(cleaned)
        if not norm or norm == ans_norm or norm in seen:
            continue
        seen.add(norm)
        out.append(cleaned)
        if len(out) >= 12:
            break
    return out


def _normalize_category(raw: Any, *, allow_empty: bool = False) -> str:
    text = _clean(raw, 24)
    if not text or text.lower() in {"all", "any", "random", "随机", "全部", "任意"}:
        return "" if allow_empty else "自定义"
    mapped = _CATEGORY_ALIASES.get(text.lower()) or _CATEGORY_ALIASES.get(text)
    if mapped:
        return mapped
    return text


def _conv_key_from_arg(conv_or_key: ChatConversation | str) -> str:
    if isinstance(conv_or_key, ChatConversation):
        return conv_or_key.canonical_key
    return str(conv_or_key or "").strip()


BUILTIN_EMOJI_PUZZLES: tuple[dict[str, Any], ...] = (
    # -------------------- 电影 (11) --------------------
    {
        "id": "ec_movie_01",
        "category": "电影",
        "emojis": "🚢🧊💑🎻💔",
        "answer": "泰坦尼克号",
        "aliases": ["Titanic", "铁达尼号"],
        "hint": "1997年经典爱情灾难片，豪华邮轮在北大西洋撞上冰山",
    },
    {
        "id": "ec_movie_02",
        "category": "电影",
        "emojis": "🦁👑🌅🐗🐒",
        "answer": "狮子王",
        "aliases": ["The Lion King"],
        "hint": "迪士尼经典动画大片，非洲荣耀石与成长的小辛巴",
    },
    {
        "id": "ec_movie_03",
        "category": "电影",
        "emojis": "🤡🦇🌃🃏🚗",
        "answer": "蝙蝠侠",
        "aliases": ["Batman", "黑暗骑士", "蝙蝠侠黑暗骑士"],
        "hint": "哥谭市的暗夜守护者与他的紫色西装宿敌",
    },
    {
        "id": "ec_movie_04",
        "category": "电影",
        "emojis": "🕷️🕸️🏙️📸🧑",
        "answer": "蜘蛛侠",
        "aliases": ["Spider-Man", "Spiderman", "蜘蛛人"],
        "hint": "纽约高中生超级英雄，能力越大责任越大",
    },
    {
        "id": "ec_movie_05",
        "category": "电影",
        "emojis": "🦖🦕🏝️🚙⚡",
        "answer": "侏罗纪公园",
        "aliases": ["Jurassic Park", "侏罗纪世界"],
        "hint": "史前恐龙在海岛主题乐园复活引发的科幻冒险",
    },
    {
        "id": "ec_movie_06",
        "category": "电影",
        "emojis": "🎈🏠👴👦🐶",
        "answer": "飞屋环游记",
        "aliases": ["Up"],
        "hint": "皮克斯治愈动画，老爷爷用万千彩色气球带着木屋飞向瀑布",
    },
    {
        "id": "ec_movie_07",
        "category": "电影",
        "emojis": "🌍🚀❄️🔥🇨🇳",
        "answer": "流浪地球",
        "aliases": ["The Wandering Earth"],
        "hint": "中国硬核科幻，人类给行星装上行星发动机踏上漫长远航",
    },
    {
        "id": "ec_movie_08",
        "category": "电影",
        "emojis": "🧙‍♂️⚡🦉🚂🏰",
        "answer": "哈利波特",
        "aliases": ["Harry Potter", "哈利·波特"],
        "hint": "额头带有闪电伤疤的少年坐上九又四分之三站台蒸汽列车去学魔法",
    },
    {
        "id": "ec_movie_09",
        "category": "电影",
        "emojis": "🐼🥋🥟🍜🐯",
        "answer": "功夫熊猫",
        "aliases": ["Kung Fu Panda"],
        "hint": "爱吃面条包子的圆滚滚神龙大侠拜师学武",
    },
    {
        "id": "ec_movie_10",
        "category": "电影",
        "emojis": "🌀🛌🏙️⏳🎯",
        "answer": "盗梦空间",
        "aliases": ["Inception"],
        "hint": "诺兰烧脑科幻，靠一枚旋转陀螺分辨多层梦境与现实",
    },
    {
        "id": "ec_movie_11",
        "category": "电影",
        "emojis": "🤖🌱🚀🗑️❤️",
        "answer": "机器人总动员",
        "aliases": ["WALL-E", "瓦力", "机器人瓦力"],
        "hint": "皮克斯经典，荒芜废土里默默清理垃圾的小铁盒发现珍贵绿芽",
    },
    # -------------------- 动漫 (11) --------------------
    {
        "id": "ec_anime_01",
        "category": "动漫",
        "emojis": "🏴‍☠️👒⛵🍖🗺️",
        "answer": "海贼王",
        "aliases": ["航海王", "One Piece"],
        "hint": "戴草帽的橡胶少年出海寻找大秘宝，集结伙伴闯荡伟大航路",
    },
    {
        "id": "ec_anime_02",
        "category": "动漫",
        "emojis": "🍜🦊🍥🥷🍃",
        "answer": "火影忍者",
        "aliases": ["Naruto", "火影"],
        "hint": "木叶村爱吃一乐拉面的金发少年，体内封印着九尾妖狐",
    },
    {
        "id": "ec_anime_03",
        "category": "动漫",
        "emojis": "👓🎀🕵️‍♂️💊⚽",
        "answer": "名侦探柯南",
        "aliases": ["柯南", "Detective Conan"],
        "hint": "真相只有一个！高中生服下神秘药丸变小，靠领结变声破案",
    },
    {
        "id": "ec_anime_04",
        "category": "动漫",
        "emojis": "🐱🔔🚪🚁🍰",
        "answer": "哆啦A梦",
        "aliases": ["机器猫", "Doraemon", "小叮当"],
        "hint": "来自22世纪的蓝色猫型机器人，四次元口袋里有任意门和竹蜻蜓",
    },
    {
        "id": "ec_anime_05",
        "category": "动漫",
        "emojis": "⚡🐭🔴🧢🎒",
        "answer": "宝可梦",
        "aliases": ["精灵宝可梦", "神奇宝贝", "宠物小精灵", "Pokemon", "皮卡丘"],
        "hint": "真新镇少年带着会十万伏特的黄色电鼠和红白球踏上大师之路",
    },
    {
        "id": "ec_anime_06",
        "category": "动漫",
        "emojis": "🐉🟠7️⃣🥋☁️",
        "answer": "七龙珠",
        "aliases": ["龙珠", "Dragon Ball"],
        "hint": "鸟山明经典热血漫，集齐七颗橙色宝珠即可召唤神龙实现愿望",
    },
    {
        "id": "ec_anime_07",
        "category": "动漫",
        "emojis": "🛁🐷🐉👻🚂",
        "answer": "千与千寻",
        "aliases": ["Spirited Away"],
        "hint": "宫崎骏经典，少女误入神灵汤屋打工，搭水上电车救回变猪的父母",
    },
    {
        "id": "ec_anime_08",
        "category": "动漫",
        "emojis": "☄️🎀⛩️📱🔄",
        "answer": "你的名字",
        "aliases": ["Your Name", "君の名は"],
        "hint": "新海诚动画，彗星划破夜空，城乡少年少女在睡梦中奇妙互换身体",
    },
    {
        "id": "ec_anime_09",
        "category": "动漫",
        "emojis": "⚔️🧱🧣🦅🔥",
        "answer": "进击的巨人",
        "aliases": ["Attack on Titan", "巨人"],
        "hint": "高墙之内的人类身着自由之翼披风，使用立体机动装置抗争命运",
    },
    {
        "id": "ec_anime_10",
        "category": "动漫",
        "emojis": "🏀🔴🐵👟🏆",
        "answer": "灌篮高手",
        "aliases": ["Slam Dunk"],
        "hint": "红发不良少年加入湘北高中篮球队，喊出称霸全国的青春宣言",
    },
    {
        "id": "ec_anime_11",
        "category": "动漫",
        "emojis": "🌊⚔️👹🎋📦",
        "answer": "鬼灭之刃",
        "aliases": ["Demon Slayer", "鬼灭"],
        "hint": "背着装有咬竹筒妹妹木箱的少年挥舞日轮刀踏上斩鬼之旅",
    },
    # -------------------- 成语 (11) --------------------
    {
        "id": "ec_idiom_01",
        "category": "成语",
        "emojis": "🎨🐍➕🦶",
        "answer": "画蛇添足",
        "aliases": [],
        "hint": "四字成语，比喻多此一举反而弄巧成拙",
    },
    {
        "id": "ec_idiom_02",
        "category": "成语",
        "emojis": "🐔✈️🐶🦘",
        "answer": "鸡飞狗跳",
        "aliases": [],
        "hint": "四字成语，形容场面被搅得惊慌喧闹、乱成一团",
    },
    {
        "id": "ec_idiom_03",
        "category": "成语",
        "emojis": "🙈🐘✋👂",
        "answer": "盲人摸象",
        "aliases": [],
        "hint": "四字成语，比喻只看到事物局部就以偏概全",
    },
    {
        "id": "ec_idiom_04",
        "category": "成语",
        "emojis": "🐇🌳💤🍀",
        "answer": "守株待兔",
        "aliases": [],
        "hint": "四字成语，坐等猎物再次撞树，比喻死守经验不知变通",
    },
    {
        "id": "ec_idiom_05",
        "category": "成语",
        "emojis": "🐸🕳️👀☁️",
        "answer": "井底之蛙",
        "aliases": ["坐井观天"],
        "hint": "四字成语，比喻眼界狭小、见识短浅",
    },
    {
        "id": "ec_idiom_06",
        "category": "成语",
        "emojis": "🦊🐯👑🌲",
        "answer": "狐假虎威",
        "aliases": [],
        "hint": "四字成语，借着百兽之王的威风在森林里吓唬其他动物",
    },
    {
        "id": "ec_idiom_07",
        "category": "成语",
        "emojis": "🐎🐎🐯🐯",
        "answer": "马马虎虎",
        "aliases": [],
        "hint": "AABB式四字成语，形容做事随随便便、不太认真",
    },
    {
        "id": "ec_idiom_08",
        "category": "成语",
        "emojis": "💧⬇️🪨🕳️",
        "answer": "水滴石穿",
        "aliases": ["滴水穿石"],
        "hint": "四字成语，比喻只要持之以恒，微小力量也能穿透坚硬障碍",
    },
    {
        "id": "ec_idiom_09",
        "category": "成语",
        "emojis": "🎯🦅🏹2️⃣",
        "answer": "一箭双雕",
        "aliases": ["一石二鸟"],
        "hint": "四字成语，一次射击同时收获两只猛禽，比喻一举两得",
    },
    {
        "id": "ec_idiom_10",
        "category": "成语",
        "emojis": "❄️➕🪨🔥",
        "answer": "雪中送炭",
        "aliases": [],
        "hint": "四字成语，在冰天雪地里送来取暖燃料，比喻急难时及时相助",
    },
    {
        "id": "ec_idiom_11",
        "category": "成语",
        "emojis": "🎨🐉👀✨",
        "answer": "画龙点睛",
        "aliases": [],
        "hint": "四字成语，补上关键一笔让整幅作品瞬间传神鲜活",
    },
    # -------------------- 美食 (11) --------------------
    {
        "id": "ec_food_01",
        "category": "美食",
        "emojis": "🌶️🍲🥩🥬🥢",
        "answer": "麻辣火锅",
        "aliases": ["火锅", "四川火锅", "重庆火锅"],
        "hint": "秋冬聚餐人气之王，滚烫红油里涮毛肚牛肉和时蔬",
    },
    {
        "id": "ec_food_02",
        "category": "美食",
        "emojis": "🧋🟤🧊🥤😋",
        "answer": "珍珠奶茶",
        "aliases": ["奶茶", "波霸奶茶"],
        "hint": "街头人气甜饮，杯底铺满 Q 弹黑糖小圆子",
    },
    {
        "id": "ec_food_03",
        "category": "美食",
        "emojis": "🍅🍳🍚🥢",
        "answer": "番茄炒蛋",
        "aliases": ["西红柿炒鸡蛋", "西红柿炒蛋", "番茄炒鸡蛋"],
        "hint": "国民第一入门家常菜，酸甜红黄配色超级下饭",
    },
    {
        "id": "ec_food_04",
        "category": "美食",
        "emojis": "🦆🔥🥞🥒🥢",
        "answer": "北京烤鸭",
        "aliases": ["烤鸭"],
        "hint": "北方名菜，酥脆片肉蘸甜面酱配黄瓜丝卷荷叶饼",
    },
    {
        "id": "ec_food_05",
        "category": "美食",
        "emojis": "🦞🌶️🍺🧤🔥",
        "answer": "麻辣小龙虾",
        "aliases": ["小龙虾", "十三香小龙虾", "蒜蓉小龙虾"],
        "hint": "夏夜宵夜顶流，戴着透明手套剥红壳配冰爽啤酒",
    },
    {
        "id": "ec_food_06",
        "category": "美食",
        "emojis": "🍡🍓🍬🥢❄️",
        "answer": "冰糖葫芦",
        "aliases": ["糖葫芦"],
        "hint": "冬日街头传统酸甜小食，竹签串起果子裹着晶亮脆壳",
    },
    {
        "id": "ec_food_07",
        "category": "美食",
        "emojis": "🍜🌶️🐌🥢👃",
        "answer": "螺蛳粉",
        "aliases": ["柳州螺蛳粉"],
        "hint": "广西人气嗦粉神器，闻着上头吃着真香，酸笋最具辨识度",
    },
    {
        "id": "ec_food_08",
        "category": "美食",
        "emojis": "🥟🎋🍃🍚🐉",
        "answer": "粽子",
        "aliases": ["肉粽", "甜粽", "端午粽子"],
        "hint": "端午节传统节令美食，清香箬叶包裹糯米，常有甜咸之争",
    },
    {
        "id": "ec_food_09",
        "category": "美食",
        "emojis": "🐟🍣🥢🍵🇯🇵",
        "answer": "寿司",
        "aliases": ["三文鱼寿司", "日料寿司"],
        "hint": "经典日式料理，酸甜醋饭捏团配上鲜嫩刺身",
    },
    {
        "id": "ec_food_10",
        "category": "美食",
        "emojis": "🍕🧀🍅🔥🇮🇹",
        "answer": "披萨",
        "aliases": ["比萨", "Pizza", "意式披萨"],
        "hint": "意大利风味美食，烤炉出炉后芝士能拉出长长的丝",
    },
    {
        "id": "ec_food_11",
        "category": "美食",
        "emojis": "🍖🍢🔥🌶️🍺",
        "answer": "羊肉串",
        "aliases": ["烧烤", "烤串", "撸串"],
        "hint": "夜宵摊炭火滋滋冒油、撒满孜然与辣椒面的经典竹签美味",
    },
    # -------------------- 日常梗 (11) --------------------
    {
        "id": "ec_meme_01",
        "category": "日常梗",
        "emojis": "💼💻🐟👀😎",
        "answer": "上班摸鱼",
        "aliases": ["摸鱼", "带薪摸鱼"],
        "hint": "打工人职场生存绝技，表面敲键盘实则悄悄偷闲",
    },
    {
        "id": "ec_meme_02",
        "category": "日常梗",
        "emojis": "🌙📱👀🐼☀️",
        "answer": "熬夜修仙",
        "aliases": ["熬夜", "通宵", "熊猫眼"],
        "hint": "凌晨两点还在精神抖擞刷手机，白天顶着黑眼圈",
    },
    {
        "id": "ec_meme_03",
        "category": "日常梗",
        "emojis": "🛋️🛌📱😌🔋",
        "answer": "周末躺平",
        "aliases": ["躺平", "宅家躺平", "摆烂"],
        "hint": "难得放假只想陷进柔软床铺玩手机充能，一步也不想出门",
    },
    {
        "id": "ec_meme_04",
        "category": "日常梗",
        "emojis": "🍉👀🪑🍿💬",
        "answer": "吃瓜群众",
        "aliases": ["吃瓜", "前排吃瓜"],
        "hint": "搬好小板凳静静围观热闹八卦但不亲自下场",
    },
    {
        "id": "ec_meme_05",
        "category": "日常梗",
        "emojis": "😭💸🛍️📦🚫",
        "answer": "剁手党",
        "aliases": ["买买买", "吃土", "网购剁手"],
        "hint": "大促狂下单收了一屋子快递后对着余额流泪",
    },
    {
        "id": "ec_meme_06",
        "category": "日常梗",
        "emojis": "🌧️🐸😭🐶💔",
        "answer": "孤寡青蛙",
        "aliases": ["单身狗", "七夕青蛙", "孤寡"],
        "hint": "节日限定魔性语音祝福梗，绿色两栖动物在线连环叫声",
    },
    {
        "id": "ec_meme_07",
        "category": "日常梗",
        "emojis": "💪🏋️‍♀️➡️🍰🧋😭",
        "answer": "减肥失败",
        "aliases": ["明天再减肥", "减肥", "管不住嘴"],
        "hint": "刚立下运动 Flag，转身就被奶茶小蛋糕彻底攻陷",
    },
    {
        "id": "ec_meme_08",
        "category": "日常梗",
        "emojis": "⏰🔊😴👋🔄",
        "answer": "赖床",
        "aliases": ["再睡五分钟", "按掉闹钟", "起床困难户"],
        "hint": "清晨铃声响了一轮又一轮，总忍不住伸手关掉继续闭眼",
    },
    {
        "id": "ec_meme_09",
        "category": "日常梗",
        "emojis": "🧊☕💻😵‍💫⚡",
        "answer": "早八续命",
        "aliases": ["冰美式续命", "早八", "打工人咖啡"],
        "hint": "清早困倦开工或赶课，全靠一杯苦咖啡强行开机",
    },
    {
        "id": "ec_meme_10",
        "category": "日常梗",
        "emojis": "🧠❓😵‍💫📝💯",
        "answer": "临时抱佛脚",
        "aliases": ["考前突击", "考前复习", "极限复习"],
        "hint": "平时不急不慌，考前一晚对着满页笔记疯狂极限背诵",
    },
    {
        "id": "ec_meme_11",
        "category": "日常梗",
        "emojis": "🐱⌨️💥💻😱",
        "answer": "猫踩键盘",
        "aliases": ["主子踩键盘", "乱码"],
        "hint": "居家写文档时毛孩子突然大步跨过按键打出神秘代码",
    },
    # -------------------- 歌曲 (11) --------------------
    {
        "id": "ec_song_01",
        "category": "歌曲",
        "emojis": "☀️🌸🌧️🎸🏫",
        "answer": "晴天",
        "aliases": ["周杰伦晴天"],
        "hint": "周杰伦经典校园情歌，刮风这天我试过握着你手",
    },
    {
        "id": "ec_song_02",
        "category": "歌曲",
        "emojis": "🌙💬❤️🎤🎶",
        "answer": "月亮代表我的心",
        "aliases": [],
        "hint": "邓丽君传唱度极高的经典抒情老歌，你问我爱你有多深",
    },
    {
        "id": "ec_song_03",
        "category": "歌曲",
        "emojis": "🎈💌🇫🇷☕❤️",
        "answer": "告白气球",
        "aliases": ["周杰伦告白气球"],
        "hint": "塞纳河畔左岸的咖啡，周杰伦浪漫轻快甜歌",
    },
    {
        "id": "ec_song_04",
        "category": "歌曲",
        "emojis": "🍚🌾🦗🏡🌅",
        "answer": "稻香",
        "aliases": ["周杰伦稻香"],
        "hint": "还记得你说家是唯一的城堡，伴着夏夜虫鸣与田野的治愈金曲",
    },
    {
        "id": "ec_song_05",
        "category": "歌曲",
        "emojis": "❄️🏰👸🎤🧊",
        "answer": "随它吧",
        "aliases": ["Let It Go", "冰雪奇缘"],
        "hint": "迪士尼冰雪公主在雪山筑起冰晶城堡时放声高唱的主题曲",
    },
    {
        "id": "ec_song_06",
        "category": "歌曲",
        "emojis": "🌟✨🌃👀🎵",
        "answer": "夜空中最亮的星",
        "aliases": [],
        "hint": "逃跑计划代表作，迷茫时祈祷拥有一颗透明的心灵",
    },
    {
        "id": "ec_song_07",
        "category": "歌曲",
        "emojis": "🌊🐟😴🌅🎹",
        "answer": "大鱼",
        "aliases": ["周深大鱼"],
        "hint": "周深空灵吟唱的国漫主题曲，海浪无声将夜幕深深淹没",
    },
    {
        "id": "ec_song_08",
        "category": "歌曲",
        "emojis": "🚲🏫🍃💛🎶",
        "answer": "七里香",
        "aliases": ["周杰伦七里香"],
        "hint": "窗外的麻雀在电线杆上多嘴，夏日初恋氛围代表作",
    },
    {
        "id": "ec_song_09",
        "category": "歌曲",
        "emojis": "🐉🏯💨🥁🔥",
        "answer": "孤勇者",
        "aliases": ["陈奕迅孤勇者"],
        "hint": "爱你孤身走暗巷，燃遍全网的英雄战歌",
    },
    {
        "id": "ec_song_10",
        "category": "歌曲",
        "emojis": "🏺🎨🖌️🌧️🎵",
        "answer": "青花瓷",
        "aliases": ["周杰伦青花瓷"],
        "hint": "天青色等烟雨而我在等你，中国风巅峰代表作",
    },
    {
        "id": "ec_song_11",
        "category": "歌曲",
        "emojis": "🌈☀️☔✨🎤",
        "answer": "小幸运",
        "aliases": ["田馥甄小幸运"],
        "hint": "青春校园电影主题曲，歌颂最想留住的美好邂逅",
    },
)


class EmojiCharadesGame(BaseChatGame):
    """Two-way chat-native Emoji Charades engine with strict spoiler isolation."""

    descriptor = ChatGameDescriptor(
        game_id="emoji_charades",
        name="Emoji 猜词大作战",
        tagline="用脑洞 Emoji 互相出题猜词，支持系统抽题与反向出题考 Bot",
        description=(
            "纯聊天双向 Emoji 猜词玩法：内置 66 道覆盖电影、动漫、成语、美食、日常梗、"
            "歌曲的精选 Emoji 谜题，也支持玩家随时自定义 Emoji 题反考 Bot（答案严格暗箱封存，"
            "绝不向 Bot 剧透），并支持私聊专属题库、连胜记录与积分榜。"
        ),
        category="word_guess",
        icon="smile",
        tool_name="game_companion_chat_game",
        commands=("/game emoji", "/game 猜词", "/game emoji出题"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        max_tries: int = _DEFAULT_MAX_TRIES,
        round_ttl_seconds: int = _DEFAULT_ROUND_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.max_tries = max(_MIN_TRIES, min(int(max_tries), _MAX_TRIES))
        self.round_ttl_seconds = max(300, int(round_ttl_seconds))

        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: {
                **deepcopy(item),
                "builtin": True,
                "enabled": True,
                "private_targets": [],
            }
            for item in BUILTIN_EMOJI_PUZZLES
        }
        self._custom_puzzles: dict[str, dict[str, Any]] = {}
        self._rounds: dict[str, dict[str, Any]] = {}
        self._recent_puzzles: dict[str, list[str]] = {}
        self._conv_stats: dict[str, dict[str, Any]] = {}
        self._history: dict[str, list[dict[str, Any]]] = {}
        self._stats: dict[str, int] = {
            "total_rounds": 0,
            "bot_host_rounds": 0,
            "user_host_rounds": 0,
            "total_wins": 0,
            "user_wins": 0,
            "bot_wins": 0,
            "total_losses": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "max_tries" in settings:
                try:
                    self.max_tries = max(
                        _MIN_TRIES, min(int(settings["max_tries"]), _MAX_TRIES)
                    )
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Custom Puzzle CRUD & private_targets scoping
    # ------------------------------------------------------------------

    def _validate_custom_puzzle(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise TypeError("自定义 Emoji 题目必须是对象。")
        emojis = _clean(raw.get("emojis"), 64)
        if not emojis:
            raise ValueError("Emoji 谜面（emojis）不能为空。")
        answer = _clean(raw.get("answer"), 48)
        if not answer or not _normalize_match_text(answer):
            raise ValueError("谜底答案（answer）不能为空。")
        category = _normalize_category(raw.get("category") or "自定义")
        aliases = _normalize_aliases(raw.get("aliases"), answer=answer)
        hint = _clean(raw.get("hint"), 120)
        raw_id = _clean(raw.get("id") or raw.get("puzzle_id") or raw.get("item_id"), 48)
        puzzle_id = raw_id or f"ec_custom_{secrets.token_hex(4)}"
        if puzzle_id in self._builtin_by_id:
            raise ValueError(f"自定义题目 ID「{puzzle_id}」与内置题库冲突，请换一个 ID。")
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        now_ts = round(time.time(), 3)
        return {
            "id": puzzle_id,
            "category": category,
            "emojis": emojis,
            "answer": answer,
            "aliases": aliases,
            "hint": hint,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
            "updated_at": now_ts,
        }

    def save_custom_item(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Create or update a custom Emoji puzzle with optional ``private_targets``."""
        item = self._validate_custom_puzzle(payload)
        pid = item["id"]
        with self._lock:
            if (
                pid not in self._custom_puzzles
                and len(self._custom_puzzles) >= _MAX_CUSTOM_PUZZLES
            ):
                raise ValueError(f"自定义 Emoji 题目数量已达上限（{_MAX_CUSTOM_PUZZLES} 道）。")
            prev = self._custom_puzzles.get(pid)
            item["created_at"] = (
                float(prev.get("created_at", item["updated_at"]))
                if isinstance(prev, Mapping)
                else item["updated_at"]
            )
            self._custom_puzzles[pid] = item
            self._save_locked()
            return deepcopy(item)

    save_custom_puzzle = save_custom_item

    def delete_custom_item(self, item_id: str) -> bool:
        """Delete a custom Emoji puzzle by ID."""
        pid = str(item_id or "").strip()
        with self._lock:
            if pid not in self._custom_puzzles:
                raise ValueError(f"找不到自定义 Emoji 题目：{pid}")
            del self._custom_puzzles[pid]
            self._save_locked()
            return True

    delete_custom_puzzle = delete_custom_item

    def _visible_puzzles_locked(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
    ) -> list[dict[str, Any]]:
        norm_cat = _normalize_category(category, allow_empty=True)
        out: list[dict[str, Any]] = []
        for entry in self._builtin_by_id.values():
            if norm_cat and entry["category"] != norm_cat:
                continue
            out.append(deepcopy(entry))
        for entry in self._custom_puzzles.values():
            if entry.get("enabled", True) is False:
                continue
            if not is_target_visible(entry.get("private_targets"), conv):
                continue
            if norm_cat and str(entry.get("category") or "") != norm_cat:
                continue
            out.append(deepcopy(entry))
        return out

    def list_puzzles(
        self,
        conv: ChatConversation | None = None,
        *,
        category: str = "",
    ) -> list[dict[str, Any]]:
        """Return enabled puzzles visible to ``conv`` (strictly enforcing ``private_targets``)."""
        with self._lock:
            return self._visible_puzzles_locked(conv, category=category)

    def list_categories(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        """Return category counts visible to ``conv`` (never leaks private-scoped puzzles)."""
        with self._lock:
            visible = self._visible_puzzles_locked(conv)
            counts: dict[str, int] = {}
            for item in visible:
                cat = str(item.get("category") or "自定义")
                counts[cat] = counts.get(cat, 0) + 1
            ordered_cats = list(PUZZLE_CATEGORIES) + [
                c for c in counts if c not in PUZZLE_CATEGORIES
            ]
            return [
                {"category": cat, "count": counts[cat]}
                for cat in ordered_cats
                if counts.get(cat, 0) > 0
            ]

    # ------------------------------------------------------------------
    # Round lifecycle (bot_hosts & user_hosts)
    # ------------------------------------------------------------------

    def _get_or_create_conv_stats_locked(
        self, conv: ChatConversation, *, ts: float
    ) -> dict[str, Any]:
        key = conv.canonical_key
        st = self._conv_stats.get(key)
        if st is None:
            st = {
                "conversation_key": key,
                "conversation_label": conv.display_label,
                "rounds_played": 0,
                "user_wins": 0,
                "bot_wins": 0,
                "user_streak": 0,
                "best_user_streak": 0,
                "bot_streak": 0,
                "best_bot_streak": 0,
                "score": 0,
                "user_score": 0,
                "bot_score": 0,
                "updated_at": round(ts, 3),
            }
            self._conv_stats[key] = st
        else:
            st["conversation_label"] = conv.display_label
            st["updated_at"] = round(ts, 3)
        return st

    def _is_match(self, guess: str, round_data: Mapping[str, Any]) -> bool:
        norm_guess = _normalize_match_text(guess)
        if not norm_guess:
            return False
        candidates = [str(round_data.get("answer") or "")] + [
            str(a) for a in (round_data.get("aliases") or ())
        ]
        for cand in candidates:
            if _normalize_match_text(cand) == norm_guess:
                return True
        return False

    def _contains_answer_in_text(self, text: str, round_data: Mapping[str, Any]) -> str:
        """Check if a natural-language message explicitly contains the answer/alias."""
        raw_low = str(text or "").strip().lower()
        norm_text = _normalize_match_text(raw_low)
        if not norm_text:
            return ""
        candidates = [str(round_data.get("answer") or "")] + [
            str(a) for a in (round_data.get("aliases") or ())
        ]
        for cand in candidates:
            norm_cand = _normalize_match_text(cand)
            if not norm_cand:
                continue
            if norm_text == norm_cand:
                return cand
            if norm_cand.isascii():
                # Guard against false positives like "super" matching alias "Up".
                if len(norm_cand) >= 2:
                    raw_cand = str(cand or "").strip().lower()
                    if re.search(rf"(?<![a-z0-9]){re.escape(raw_cand)}(?![a-z0-9])", raw_low):
                        return cand
                    if re.search(rf"(?<![a-z0-9]){re.escape(norm_cand)}(?![a-z0-9])", raw_low):
                        return cand
            elif len(norm_cand) >= 2 and norm_cand in norm_text:
                return cand
        return ""

    def _round_view(
        self,
        round_data: Mapping[str, Any],
        *,
        viewer: ViewerKind = "bot",
    ) -> dict[str, Any]:
        status = str(round_data.get("status") or "active")
        max_tries = int(round_data.get("max_tries", self.max_tries))
        tries_used = int(round_data.get("tries_used", 0))
        hint_revealed = bool(round_data.get("hint_revealed", False))
        base: dict[str, Any] = {
            "round_id": str(round_data["round_id"]),
            "conversation_key": str(round_data["conversation_key"]),
            "mode": str(round_data["mode"]),
            "host_role": str(round_data["host_role"]),
            "guesser_role": str(round_data["guesser_role"]),
            "puzzle_id": str(round_data.get("puzzle_id") or ""),
            "category": str(round_data.get("category") or "自定义"),
            "emojis": str(round_data.get("emojis") or ""),
            "status": status,
            "max_tries": max_tries,
            "tries_used": tries_used,
            "tries_left": max(0, max_tries - tries_used),
            "hint_revealed": hint_revealed,
            "hint_available": not hint_revealed and status == "active",
            "guesses": deepcopy(list(round_data.get("guesses") or ())),
            "created_by": str(round_data.get("created_by") or ""),
            "created_at": float(round_data.get("created_at", 0.0)),
        }
        if hint_revealed or status != "active" or viewer == "admin":
            base["hint"] = str(round_data.get("hint") or "")
        if status != "active" or viewer == "admin":
            base["answer"] = str(round_data.get("answer") or "")
            base["aliases"] = list(round_data.get("aliases") or ())
            base["finished_at"] = float(round_data.get("finished_at", 0.0))
        else:
            # STRICT SPOILER ISOLATION: never expose answer/aliases while active.
            base["answer_sealed"] = True
        return base

    def start_round(
        self,
        conv: ChatConversation,
        *,
        category: str = "",
        puzzle_id: str = "",
        max_tries: int | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a ``bot_hosts`` Emoji Charades round (user guesses from Emojis)."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        ts = float(time.time() if now is None else now)
        tries_cap = (
            max(_MIN_TRIES, min(int(max_tries), _MAX_TRIES))
            if max_tries is not None
            else self.max_tries
        )
        req_pid = _clean(puzzle_id, 48)
        conv_key = conv.canonical_key

        with self._lock:
            self._prune_expired_locked(ts)
            visible = self._visible_puzzles_locked(conv, category="" if req_pid else category)
            if req_pid:
                chosen = next((p for p in visible if p["id"] == req_pid), None)
                if chosen is None:
                    raise ValueError(f"找不到题目「{req_pid}」，或当前会话无权访问该私聊限定题。")
            else:
                if not visible:
                    raise ValueError(
                        f"分类「{category}」下当前没有可用的 Emoji 题目。"
                        if category
                        else "当前会话没有可用的 Emoji 题库。"
                    )
                recent = set(self._recent_puzzles.get(conv_key, ()))
                fresh = [p for p in visible if p["id"] not in recent]
                pool = fresh or visible
                chosen = self._rng.choice(pool)

            rec_list = self._recent_puzzles.setdefault(conv_key, [])
            rec_list.append(chosen["id"])
            if len(rec_list) > _MAX_RECENT_PUZZLES:
                del rec_list[:-_MAX_RECENT_PUZZLES]

            round_data: dict[str, Any] = {
                "round_id": f"ec-{secrets.token_hex(4)}",
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "mode": "bot_hosts",
                "host_role": "bot",
                "guesser_role": "user",
                "puzzle_id": chosen["id"],
                "category": chosen["category"],
                "emojis": chosen["emojis"],
                "answer": chosen["answer"],
                "aliases": list(chosen.get("aliases") or ()),
                "hint": str(chosen.get("hint") or ""),
                "hint_revealed": False,
                "max_tries": tries_cap,
                "tries_used": 0,
                "guesses": [],
                "status": "active",
                "created_by": "Bot",
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.round_ttl_seconds, 3),
                "finished_at": 0.0,
            }
            self._rounds[conv_key] = round_data
            self._stats["total_rounds"] += 1
            self._stats["bot_host_rounds"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            view = self._round_view(round_data, viewer="bot")
            view["narration_hint"] = (
                f"新一轮 Emoji 猜词大作战开始！分类：【{view['category']}】，"
                f"谜面：{view['emojis']}（共 {tries_cap} 次机会）。"
                "请用轻松俏皮的口吻把 Emoji 谜面和分类抛给对方，邀请对方直接猜答案，绝不要剧透！"
            )
            return view

    def create_user_puzzle(
        self,
        conv: ChatConversation,
        emojis: str,
        answer: str,
        *,
        category: str = "自定义",
        aliases: Any = None,
        hint: str = "",
        max_tries: int | None = None,
        author_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a ``user_hosts`` round where the user gives Emoji + secret answer for Bot to guess."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        clean_emojis = _clean(emojis, 64)
        if not clean_emojis:
            raise ValueError("请提供 Emoji 谜面（emojis）！")
        clean_answer = _clean(answer, 48)
        if not clean_answer or not _normalize_match_text(clean_answer):
            raise ValueError("请提供谜底答案（answer），系统会替你严密保密！")
        clean_category = _normalize_category(category or "自定义")
        norm_aliases = _normalize_aliases(aliases, answer=clean_answer)
        clean_hint = _clean(hint, 120)
        ts = float(time.time() if now is None else now)
        tries_cap = (
            max(_MIN_TRIES, min(int(max_tries), _MAX_TRIES))
            if max_tries is not None
            else self.max_tries
        )
        creator = _clean(author_name or conv.sender_name, 40) or "玩家"
        conv_key = conv.canonical_key

        with self._lock:
            self._prune_expired_locked(ts)
            round_data: dict[str, Any] = {
                "round_id": f"ec-{secrets.token_hex(4)}",
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "mode": "user_hosts",
                "host_role": "user",
                "guesser_role": "bot",
                "puzzle_id": f"user_{secrets.token_hex(3)}",
                "category": clean_category,
                "emojis": clean_emojis,
                "answer": clean_answer,
                "aliases": norm_aliases,
                "hint": clean_hint,
                "hint_revealed": False,
                "max_tries": tries_cap,
                "tries_used": 0,
                "guesses": [],
                "status": "active",
                "created_by": creator,
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.round_ttl_seconds, 3),
                "finished_at": 0.0,
            }
            self._rounds[conv_key] = round_data
            self._stats["total_rounds"] += 1
            self._stats["user_host_rounds"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            view = self._round_view(round_data, viewer="bot")
            view["narration_hint"] = (
                f"对方反考你一道 Emoji 谜题！分类：【{view['category']}】，谜面：{view['emojis']}。"
                f"答案已在后台暗箱加密封存，你有 {tries_cap} 次机会，快根据 Emoji 认真推理猜猜看吧！"
            )
            return view

    def _finish_round_locked(
        self,
        conv: ChatConversation,
        round_data: dict[str, Any],
        *,
        won: bool,
        ts: float,
    ) -> dict[str, Any]:
        conv_key = conv.canonical_key
        round_data["status"] = "won" if won else "lost"
        round_data["finished_at"] = round(ts, 3)

        cstats = self._get_or_create_conv_stats_locked(conv, ts=ts)
        cstats["rounds_played"] = int(cstats.get("rounds_played", 0)) + 1
        guesser = str(round_data.get("guesser_role") or "user")
        tries_left = max(
            0, int(round_data["max_tries"]) - int(round_data["tries_used"])
        )
        points_earned = 0
        if won:
            points_earned = 10 + tries_left * 2 + (0 if round_data.get("hint_revealed") else 3)
            self._stats["total_wins"] += 1
            cstats["score"] = int(cstats.get("score", 0)) + points_earned
            if guesser == "bot":
                self._stats["bot_wins"] += 1
                cstats["bot_wins"] = int(cstats.get("bot_wins", 0)) + 1
                cstats["bot_streak"] = int(cstats.get("bot_streak", 0)) + 1
                cstats["best_bot_streak"] = max(
                    int(cstats.get("best_bot_streak", 0)), cstats["bot_streak"]
                )
                cstats["bot_score"] = int(cstats.get("bot_score", 0)) + points_earned
            else:
                self._stats["user_wins"] += 1
                cstats["user_wins"] = int(cstats.get("user_wins", 0)) + 1
                cstats["user_streak"] = int(cstats.get("user_streak", 0)) + 1
                cstats["best_user_streak"] = max(
                    int(cstats.get("best_user_streak", 0)), cstats["user_streak"]
                )
                cstats["user_score"] = int(cstats.get("user_score", 0)) + points_earned
        else:
            self._stats["total_losses"] += 1
            if guesser == "bot":
                cstats["bot_streak"] = 0
            else:
                cstats["user_streak"] = 0

        hist_entry = {
            "round_id": round_data["round_id"],
            "mode": round_data["mode"],
            "category": round_data["category"],
            "emojis": round_data["emojis"],
            "answer": round_data["answer"],
            "status": round_data["status"],
            "tries_used": int(round_data["tries_used"]),
            "max_tries": int(round_data["max_tries"]),
            "points_earned": points_earned,
            "finished_at": round_data["finished_at"],
        }
        hist = self._history.setdefault(conv_key, [])
        hist.append(hist_entry)
        if len(hist) > _MAX_HISTORY_PER_CONV:
            del hist[:-_MAX_HISTORY_PER_CONV]
        return {
            "points_earned": points_earned,
            "scoreboard": deepcopy(cstats),
        }

    def submit_guess(
        self,
        conv: ChatConversation,
        guess: str,
        *,
        actor: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Submit a guess against the conversation's active Emoji Charades round."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        clean_guess = _clean(guess, 64)
        if not clean_guess:
            raise ValueError("请输入你想猜的答案。")
        ts = float(time.time() if now is None else now)
        conv_key = conv.canonical_key

        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                raise ValueError("当前会话没有进行中的 Emoji 猜词，发 /game emoji 开启新一局吧！")

            norm_actor = str(actor or "").strip().lower()
            if norm_actor not in {"user", "bot"}:
                norm_actor = str(round_data.get("guesser_role") or "user")

            matched = self._is_match(clean_guess, round_data)
            round_data["tries_used"] = int(round_data.get("tries_used", 0)) + 1
            round_data.setdefault("guesses", []).append(
                {
                    "guess": clean_guess,
                    "actor": norm_actor,
                    "correct": matched,
                    "at": round(ts, 3),
                }
            )

            if matched:
                finish_meta = self._finish_round_locked(conv, round_data, won=True, ts=ts)
                self._save_locked()
                view = self._round_view(round_data, viewer="bot")
                guesser_label = "你（Bot）" if round_data["guesser_role"] == "bot" else "对方"
                streak_key = (
                    "bot_streak" if round_data["guesser_role"] == "bot" else "user_streak"
                )
                streak_val = finish_meta["scoreboard"][streak_key]
                return {
                    "correct": True,
                    "finished": True,
                    "guess": clean_guess,
                    "points_earned": finish_meta["points_earned"],
                    "streak": streak_val,
                    "scoreboard": finish_meta["scoreboard"],
                    "round": view,
                    "narration_hint": (
                        f"太棒了！{guesser_label}第 {round_data['tries_used']} 次就猜中了谜底「{round_data['answer']}」！"
                        f"本局获得 +{finish_meta['points_earned']} 分，当前连胜 {streak_val} 局！"
                    ),
                }

            tries_left = max(
                0, int(round_data["max_tries"]) - int(round_data["tries_used"])
            )
            if tries_left <= 0:
                finish_meta = self._finish_round_locked(conv, round_data, won=False, ts=ts)
                self._save_locked()
                view = self._round_view(round_data, viewer="bot")
                return {
                    "correct": False,
                    "finished": True,
                    "guess": clean_guess,
                    "points_earned": 0,
                    "streak": 0,
                    "scoreboard": finish_meta["scoreboard"],
                    "round": view,
                    "narration_hint": (
                        f"可惜次数用完啦！这道题（{round_data['emojis']}）的谜底其实是「{round_data['answer']}」！"
                        "请用轻松逗趣的口吻揭晓谜底并调侃一下，顺便问要不要再来一题。"
                    ),
                }

            self._save_locked()
            view = self._round_view(round_data, viewer="bot")
            return {
                "correct": False,
                "finished": False,
                "guess": clean_guess,
                "tries_left": tries_left,
                "round": view,
                "narration_hint": (
                    f"猜「{clean_guess}」不对哦，还剩 {tries_left} 次机会！"
                    + (
                        "可以继续猜，或者要一个提示。"
                        if not round_data.get("hint_revealed")
                        else "继续开动脑筋再猜一次吧！"
                    )
                ),
            }

    def request_hint(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> dict[str, Any]:
        """Reveal the one-click hint for the active Emoji Charades round (never leaks answer)."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        ts = float(time.time() if now is None else now)
        conv_key = conv.canonical_key

        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                raise ValueError("当前会话没有进行中的 Emoji 猜词。")

            hint_text = str(round_data.get("hint") or "").strip()
            if not hint_text:
                ans_len = len(_normalize_match_text(round_data.get("answer") or ""))
                hint_text = f"分类是【{round_data['category']}】，谜底大约 {ans_len} 个字/字符哦！"
                round_data["hint"] = hint_text
            round_data["hint_revealed"] = True
            self._save_locked()

            view = self._round_view(round_data, viewer="bot")
            return {
                "hint": hint_text,
                "round": view,
                "narration_hint": f"已解锁锦囊提示：{hint_text}（绝不要直接说出谜底）。",
            }

    def give_up(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> dict[str, Any]:
        """Give up on the active round and reveal the answer."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        ts = float(time.time() if now is None else now)
        conv_key = conv.canonical_key

        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                raise ValueError("当前会话没有进行中的 Emoji 猜词。")
            finish_meta = self._finish_round_locked(conv, round_data, won=False, ts=ts)
            self._save_locked()
            view = self._round_view(round_data, viewer="bot")
            return {
                "revealed": True,
                "answer": round_data["answer"],
                "aliases": list(round_data.get("aliases") or ()),
                "scoreboard": finish_meta["scoreboard"],
                "round": view,
                "narration_hint": (
                    f"谜底揭晓：{round_data['emojis']} 对应的答案是「{round_data['answer']}」！"
                    "用俏皮安慰的语气公布答案，并欢迎随时再来一轮。"
                ),
            }

    def get_status(
        self,
        conv: ChatConversation,
        *,
        viewer: ViewerKind = "bot",
        now: float | None = None,
    ) -> dict[str, Any]:
        norm_viewer: ViewerKind = (
            viewer if viewer in {"bot", "user", "admin"} else "bot"
        )
        ts = float(time.time() if now is None else now)
        conv_key = conv.canonical_key
        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv_key)
            cstats = deepcopy(
                self._conv_stats.get(
                    conv_key,
                    {
                        "conversation_key": conv_key,
                        "conversation_label": conv.display_label,
                        "rounds_played": 0,
                        "user_wins": 0,
                        "bot_wins": 0,
                        "user_streak": 0,
                        "best_user_streak": 0,
                        "bot_streak": 0,
                        "best_bot_streak": 0,
                        "score": 0,
                        "user_score": 0,
                        "bot_score": 0,
                    },
                )
            )
            return {
                "enabled": self.enabled,
                "viewer": norm_viewer,
                "active_round": (
                    self._round_view(round_data, viewer=norm_viewer)
                    if round_data is not None and round_data.get("status") == "active"
                    else None
                ),
                "last_round": (
                    self._round_view(round_data, viewer=norm_viewer)
                    if round_data is not None and round_data.get("status") != "active"
                    else None
                ),
                "scoreboard": cstats,
                "categories": self.list_categories(conv),
            }

    status = get_status

    def get_scoreboard(self, conv: ChatConversation) -> dict[str, Any]:
        return self.get_status(conv)["scoreboard"]

    # ------------------------------------------------------------------
    # Spoiler-free LLM context hint & passive chat hooks
    # ------------------------------------------------------------------

    def build_context_hint(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> str:
        """Build a strictly spoiler-free context hint for the LLM.

        CRITICAL INVARIANT: NEVER includes the secret ``answer`` or ``aliases``
        while a round is active (in EITHER ``user_hosts`` OR ``bot_hosts`` mode).
        """
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return ""
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv.canonical_key)
            if round_data is None or round_data.get("status") != "active":
                return ""
            tries_left = max(
                0, int(round_data["max_tries"]) - int(round_data["tries_used"])
            )
            past_guesses = [
                str(g.get("guess") or "")
                for g in (round_data.get("guesses") or ())
                if g.get("guess")
            ]
            guess_note = (
                f"已猜过：{'、'.join(past_guesses[-5:])}"
                if past_guesses
                else "尚未提交猜测"
            )
            hint_note = (
                f"；已解锁提示：{round_data['hint']}"
                if round_data.get("hint_revealed") and round_data.get("hint")
                else "；提示尚未解锁"
            )
            if round_data["mode"] == "user_hosts":
                return (
                    f"[Emoji猜词进行中·玩家反考Bot] 分类：{round_data['category']}｜"
                    f"谜面：{round_data['emojis']}｜剩余机会：{tries_left}/{round_data['max_tries']}｜"
                    f"{guess_note}{hint_note}。"
                    "谜底已暗箱封存，请仅凭 Emoji 谜面认真推理作答（可调用猜词工具或直接在回复中说出你的猜测）。"
                )
            return (
                f"[Emoji猜词进行中·玩家猜词] 分类：{round_data['category']}｜"
                f"谜面：{round_data['emojis']}｜剩余机会：{tries_left}/{round_data['max_tries']}｜"
                f"{guess_note}{hint_note}。"
                "请用轻松互动口吻鼓励对方继续猜，系统会自动判定答案，若对方需要提示可帮其解锁提示。"
            )

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Passively evaluate natural-language guesses, hints, or give-ups during active rounds."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []
        raw_text = str(text or "").strip()
        if not raw_text or raw_text.startswith(("/", "!", "／", "！")):
            return []

        norm_speaker = "bot" if str(speaker or "").strip().lower() == "bot" else "user"
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv.canonical_key)
            if round_data is None or round_data.get("status") != "active":
                return []
            mode = str(round_data.get("mode") or "bot_hosts")

            if mode == "bot_hosts":
                if norm_speaker != "user":
                    return []
                compact = raw_text.strip("。！!？?~～ ")
                compact_low = compact.lower()
                if compact_low in _HINT_PHRASES:
                    res = self.request_hint(conv, now=ts)
                    return [
                        {
                            "game_id": "emoji_charades",
                            "event": "hint",
                            "hint": res["hint"],
                            "summary": f"💡 提示：{res['hint']}",
                            "narration_hint": res["narration_hint"],
                        }
                    ]
                if compact_low in _GIVE_UP_PHRASES:
                    res = self.give_up(conv, now=ts)
                    return [
                        {
                            "game_id": "emoji_charades",
                            "event": "give_up",
                            "answer": res["answer"],
                            "summary": f"🎭 谜底揭晓：{res['answer']}",
                            "narration_hint": res["narration_hint"],
                        }
                    ]

                candidate = ""
                m = _GUESS_PREFIX_RE.match(raw_text)
                if m:
                    candidate = _clean(m.group(1), 48)
                elif self._contains_answer_in_text(raw_text, round_data) and len(raw_text) <= 40:
                    candidate = self._contains_answer_in_text(raw_text, round_data)
                elif (
                    len(compact) <= 16
                    and compact_low not in _CHAT_FILLER_WORDS
                    and _normalize_match_text(compact)
                ):
                    candidate = compact

                if not candidate:
                    return []

                res = self.submit_guess(conv, candidate, actor="user", now=ts)
                return [
                    {
                        "game_id": "emoji_charades",
                        "event": "won" if res["correct"] else ("lost" if res["finished"] else "wrong_guess"),
                        **res,
                        "summary": self.format_guess_text(res),
                    }
                ]

            # mode == "user_hosts": Bot is guessing; User may ask to reveal/give up.
            if norm_speaker == "user":
                compact_low = raw_text.strip("。！!？?~～ ").lower()
                if compact_low in _GIVE_UP_PHRASES:
                    res = self.give_up(conv, now=ts)
                    return [
                        {
                            "game_id": "emoji_charades",
                            "event": "give_up",
                            "answer": res["answer"],
                            "summary": f"🎭 出题方揭晓谜底：{res['answer']}",
                            "narration_hint": res["narration_hint"],
                        }
                    ]
                return []

            # norm_speaker == "bot" in user_hosts mode
            matched_answer = self._contains_answer_in_text(raw_text, round_data)
            candidate_bot = matched_answer
            if not candidate_bot:
                m = _GUESS_PREFIX_RE.match(raw_text)
                if m:
                    candidate_bot = _clean(m.group(1), 48)
                else:
                    qm = _BOT_QUOTED_GUESS_RE.search(raw_text)
                    if qm and any(
                        kw in raw_text for kw in ("猜", "是不是", "难道", "答案", "应该")
                    ):
                        candidate_bot = _clean(qm.group(1), 48)
            if not candidate_bot:
                return []

            res = self.submit_guess(conv, candidate_bot, actor="bot", now=ts)
            return [
                {
                    "game_id": "emoji_charades",
                    "event": "won" if res["correct"] else ("lost" if res["finished"] else "wrong_guess"),
                    **res,
                    "summary": self.format_guess_text(res),
                }
            ]

    def on_user_message(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> list[dict[str, Any]]:
        return self.inspect_message(conv, "user", text, now=now)

    def on_bot_reply(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> list[dict[str, Any]]:
        return self.inspect_message(conv, "bot", text, now=now)

    # ------------------------------------------------------------------
    # Plain-text formatters & Chat Command parser
    # ------------------------------------------------------------------

    @staticmethod
    def format_round_text(view: Mapping[str, Any]) -> str:
        if view.get("mode") == "user_hosts":
            return (
                f"🧩 Emoji 反考挑战已就位！【{view.get('category', '自定义')}】\n"
                f"谜面：{view.get('emojis', '')}\n"
                f"谜底已暗箱加密，Bot 有 {view.get('tries_left', 5)} 次机会来猜！"
            )
        return (
            f"🧩 Emoji 猜词大作战！【{view.get('category', '随机')}】\n"
            f"谜面：{view.get('emojis', '')}\n"
            f"共 {view.get('tries_left', 5)} 次机会，直接发答案即可猜词；发「提示」解锁锦囊，发「放弃」揭晓谜底。"
        )

    @staticmethod
    def format_guess_text(res: Mapping[str, Any]) -> str:
        rd = res.get("round") or {}
        if res.get("correct"):
            return (
                f"🎉 猜中啦！答案就是【{rd.get('answer', '')}】"
                f"（第 {rd.get('tries_used', 1)} 次命中，+{res.get('points_earned', 0)} 分，连胜 {res.get('streak', 1)} 局）！"
            )
        if res.get("finished"):
            return f"💥 机会用光啦！谜底其实是【{rd.get('answer', '')}】～发 /game emoji 再来一局！"
        return (
            f"❌ 「{res.get('guess', '')}」不对哦，还剩 {res.get('tries_left', 0)} 次机会！"
            "（发「提示」可查看锦囊）"
        )

    @staticmethod
    def _parse_user_host_args(rest: str) -> dict[str, Any]:
        text = str(rest or "").strip()
        if not text:
            raise ValueError(
                "用法：/game emoji 出题 <Emoji谜面> 答案 <谜底> [提示 <提示>] [别名 <a,b>] [分类 <分类>]"
            )
        # Format 1: pipe-separated "🐱🐟💤 | 猫吃鱼睡觉 | 可选提示"
        if "|" in text or "｜" in text:
            parts = [p.strip() for p in re.split(r"[|｜]+", text) if p.strip()]
            if len(parts) < 2:
                raise ValueError("出题格式至少需要「Emoji谜面 | 谜底答案」。")
            return {
                "emojis": parts[0],
                "answer": parts[1],
                "hint": parts[2] if len(parts) >= 3 else "",
                "category": parts[3] if len(parts) >= 4 else "自定义",
            }
        # Format 2: labeled tokens "... 答案 ... [提示 ...] [别名 ...] [分类 ...]"
        m = re.search(r"(?:(?:^|\s)答案\s*[:：]?\s*|答案\s*[:：]\s*)", text)
        if m:
            emojis = text[: m.start()].strip()
            tail = text[m.end() :].strip()
            tokens = re.split(r"\s+(提示|别名|分类)\s*[:：]?\s*", tail)
            answer = tokens[0].strip()
            meta: dict[str, Any] = {
                "emojis": emojis,
                "answer": answer,
                "hint": "",
                "aliases": [],
                "category": "自定义",
            }
            idx = 1
            while idx + 1 < len(tokens):
                label, val = tokens[idx], tokens[idx + 1].strip()
                if label == "提示":
                    meta["hint"] = val
                elif label == "别名":
                    meta["aliases"] = val
                elif label == "分类":
                    meta["category"] = val
                idx += 2
            return meta
        # Format 3: whitespace split "<emojis> <answer>"
        ws_parts = text.split(None, 1)
        if len(ws_parts) == 2:
            return {"emojis": ws_parts[0], "answer": ws_parts[1]}
        raise ValueError(
            "请同时提供 Emoji 谜面和答案，例如：/game emoji 出题 🐱🐟💤 答案 猫吃鱼睡觉"
        )

    def handle_command(
        self,
        conv: ChatConversation,
        args: str = "",
        *,
        now: float | None = None,
    ) -> str:
        """Handle ``/game emoji ...`` chat commands cleanly."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            return err
        text = str(args or "").strip()
        try:
            if not text:
                view = self.start_round(conv, now=now)
                return self.format_round_text(view)

            parts = text.split(None, 1)
            head = parts[0].strip().lower()
            rest = parts[1].strip() if len(parts) > 1 else ""

            if head in {"帮助", "help", "?"}:
                return (
                    "🧩 Emoji 猜词大作战用法：\n"
                    "• /game emoji [分类] — 系统出题（电影/动漫/成语/美食/日常梗/歌曲）\n"
                    "• /game emoji 猜 <答案> — 猜当前谜题（或直接在聊天里发答案）\n"
                    "• /game emoji 提示 — 解锁 1 条锦囊提示\n"
                    "• /game emoji 放弃 — 结束本局并揭晓谜底\n"
                    "• /game emoji 出题 <Emoji> 答案 <谜底> [提示 <提示>] — 反向出题考 Bot\n"
                    "• /game emoji 战绩 — 查看本会话连胜与积分"
                )
            if head in {"出题", "反考", "host", "create"}:
                if not rest:
                    view = self.start_round(conv, now=now)
                    return self.format_round_text(view)
                parsed = self._parse_user_host_args(rest)
                view = self.create_user_puzzle(
                    conv,
                    emojis=parsed["emojis"],
                    answer=parsed["answer"],
                    category=parsed.get("category", "自定义"),
                    aliases=parsed.get("aliases"),
                    hint=parsed.get("hint", ""),
                    now=now,
                )
                return self.format_round_text(view)
            if head in {"开始", "开局", "随机", "再来一题", "start", "draw"}:
                view = self.start_round(conv, category=rest, now=now)
                return self.format_round_text(view)
            if head in {"猜", "guess"}:
                res = self.submit_guess(conv, rest, now=now)
                return self.format_guess_text(res)
            if head in {"提示", "hint"}:
                res = self.request_hint(conv, now=now)
                return f"💡 锦囊提示：{res['hint']}"
            if head in {"放弃", "认输", "揭晓", "看答案", "giveup"}:
                res = self.give_up(conv, now=now)
                return f"🎭 谜底揭晓：【{res['answer']}】！"
            if head in {"状态", "status"}:
                st = self.get_status(conv, viewer="user", now=now)
                if st["active_round"]:
                    return self.format_round_text(st["active_round"])
                sb = st["scoreboard"]
                return (
                    f"🧩 当前没有进行中的 Emoji 猜词。历史战绩：共 {sb['rounds_played']} 局，"
                    f"积分 {sb['score']}，玩家连胜 {sb['user_streak']}（最高 {sb['best_user_streak']}）。"
                )
            if head in {"战绩", "积分", "排行", "stats", "scoreboard"}:
                sb = self.get_scoreboard(conv)
                return (
                    f"🏆 Emoji 猜词战绩：总局数 {sb['rounds_played']}｜总积分 {sb['score']}\n"
                    f"• 玩家猜中 {sb['user_wins']} 次（连胜 {sb['user_streak']} / 最高 {sb['best_user_streak']}）\n"
                    f"• Bot 猜中 {sb['bot_wins']} 次（连胜 {sb['bot_streak']} / 最高 {sb['best_bot_streak']}）"
                )
            if head in {"分类", "题库", "categories"}:
                cats = self.list_categories(conv)
                summary = "、".join(f"{c['category']}({c['count']}题)" for c in cats)
                return f"📚 当前可用 Emoji 题库分类：{summary}"

            # If head itself is a valid category, start a round in that category!
            if head in _CATEGORY_ALIASES or parts[0].strip() in _CATEGORY_ALIASES:
                view = self.start_round(conv, category=parts[0].strip(), now=now)
                return self.format_round_text(view)

            # Otherwise, if a round is active, treat the whole text as a guess; else start!
            if self.get_status(conv, viewer="user", now=now)["active_round"] is not None:
                res = self.submit_guess(conv, text, now=now)
                return self.format_guess_text(res)
            view = self.start_round(conv, category=text, now=now)
            return self.format_round_text(view)
        except ValueError as exc:
            return f"⚠️ {exc}"

    # ------------------------------------------------------------------
    # LLM Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "status").strip().lower()
        if act in {"start", "draw", "new", "开局", "抽题"}:
            raw_tries = params.get("max_tries")
            try:
                tries_val = int(raw_tries) if raw_tries not in (None, "") else None
            except (TypeError, ValueError):
                tries_val = None
            return self.start_round(
                conv,
                category=str(params.get("category") or ""),
                puzzle_id=str(params.get("puzzle_id") or ""),
                max_tries=tries_val,
            )
        if act in {"user_host", "host", "create_puzzle", "出题", "反考"}:
            raw_tries = params.get("max_tries")
            try:
                tries_val = int(raw_tries) if raw_tries not in (None, "") else None
            except (TypeError, ValueError):
                tries_val = None
            return self.create_user_puzzle(
                conv,
                emojis=str(params.get("emojis") or ""),
                answer=str(params.get("answer") or ""),
                category=str(params.get("category") or "自定义"),
                aliases=params.get("aliases"),
                hint=str(params.get("hint") or ""),
                max_tries=tries_val,
                author_name=str(params.get("author_name") or ""),
            )
        if act in {"guess", "answer", "猜"}:
            guess_text = str(
                params.get("guess")
                or params.get("text")
                or params.get("answer")
                or ""
            )
            return self.submit_guess(
                conv,
                guess_text,
                actor=str(params.get("actor") or ""),
            )
        if act in {"hint", "提示"}:
            return self.request_hint(conv)
        if act in {"give_up", "giveup", "reveal", "放弃", "揭晓"}:
            return self.give_up(conv)
        if act in {"status", "状态"}:
            return self.get_status(conv, viewer="bot")
        if act in {"stats", "scoreboard", "战绩"}:
            return {"scoreboard": self.get_scoreboard(conv)}
        if act in {"categories", "list_packs", "题库"}:
            cats = self.list_categories(conv)
            return {
                "categories": cats,
                "total_puzzles": sum(c["count"] for c in cats),
            }
        raise ValueError(
            f"不支持的 Emoji 猜词操作：{action}（支持 start / user_host / guess / hint / give_up / status / stats / categories）"
        )

    handle_tool = handle_tool_action

    def reset_conversation(
        self, conv_key: ChatConversation | str
    ) -> dict[str, Any]:
        """Clear active round, recent puzzle history, and scoreboard for one conversation."""
        key = _conv_key_from_arg(conv_key)
        if not key:
            raise ValueError("重置会话需要提供有效的 conversation_key。")
        with self._lock:
            had_round = self._rounds.pop(key, None) is not None
            had_stats = self._conv_stats.pop(key, None) is not None
            self._recent_puzzles.pop(key, None)
            self._history.pop(key, None)
            self._save_locked()
            return {
                "reset": True,
                "conversation_key": key,
                "cleared_round": had_round,
                "cleared_stats": had_stats,
                "message": f"已重置会话 {key} 的 Emoji 猜词进度与战绩。",
            }

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_count = sum(
                1 for r in self._rounds.values() if r.get("status") == "active"
            )
            return {
                **self._stats,
                "active_rounds": active_count,
                "builtin_puzzles": len(self._builtin_by_id),
                "custom_puzzles": len(self._custom_puzzles),
                "tracked_conversations": len(self._conv_stats),
            }

    def get_admin_overview(self) -> dict[str, Any]:
        """Full Admin dashboard snapshot including builtin/custom puzzles and live rounds."""
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = [
                self._round_view(r, viewer="admin")
                for r in sorted(
                    self._rounds.values(),
                    key=lambda item: float(item.get("created_at", 0.0)),
                    reverse=True,
                )
            ]
            conversations = sorted(
                (deepcopy(s) for s in self._conv_stats.values()),
                key=lambda item: float(item.get("updated_at", 0.0)),
                reverse=True,
            )
            custom_list = [deepcopy(p) for p in self._custom_puzzles.values()]
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "max_tries": self.max_tries,
                },
                "stats": self.summary_stats(),
                "categories": list(PUZZLE_CATEGORIES),
                "builtin_puzzles": [deepcopy(p) for p in self._builtin_by_id.values()],
                "custom_puzzles": custom_list,
                "custom_items": deepcopy(custom_list),
                "active_rounds": active_rounds,
                "conversations": conversations,
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.get_admin_overview()

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act in {"save_custom_item", "save_custom_puzzle"}:
            raw = payload.get("item") or payload.get("puzzle") or payload
            item = self.save_custom_item(raw)
            return {
                "message": f"自定义 Emoji 题目「{item['emojis']}」已保存",
                "item": item,
                "puzzle": item,
            }
        if act in {"delete_custom_item", "delete_custom_puzzle"}:
            pid = str(
                payload.get("id")
                or payload.get("item_id")
                or payload.get("puzzle_id")
                or ""
            ).strip()
            self.delete_custom_item(pid)
            return {"message": f"已删除自定义 Emoji 题目 {pid}", "deleted": True}
        if act == "reset_conversation":
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                conv = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                )
                key = conv.canonical_key
            return self.reset_conversation(key)
        if act == "cancel_round":
            key = str(payload.get("conversation_key") or "").strip()
            with self._lock:
                removed = self._rounds.pop(key, None) is not None
                if removed:
                    self._save_locked()
            return {
                "cancelled": removed,
                "message": "已取消该会话的 Emoji 猜词回合" if removed else "未找到进行中的回合",
            }
        raise ValueError(f"不支持的 Emoji 猜词管理操作：{action}")

    # ------------------------------------------------------------------
    # Persistence & caps
    # ------------------------------------------------------------------

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, rd in self._rounds.items()
            if rd.get("status") == "active" and float(rd.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._rounds[key]

    def _enforce_caps_locked(self) -> None:
        if len(self._rounds) > _MAX_TRACKED_CONVERSATIONS:
            ordered = sorted(
                self._rounds.items(),
                key=lambda kv: float(kv[1].get("created_at", 0.0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._rounds = dict(ordered)
        if len(self._conv_stats) > _MAX_TRACKED_CONVERSATIONS:
            ordered_s = sorted(
                self._conv_stats.items(),
                key=lambda kv: float(kv[1].get("updated_at", 0.0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._conv_stats = dict(ordered_s)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_puzzles"), dict):
            for pid, entry in raw["custom_puzzles"].items():
                if not isinstance(entry, Mapping):
                    continue
                with contextlib.suppress(ValueError, TypeError):
                    norm = self._validate_custom_puzzle({**entry, "id": pid})
                    if "created_at" in entry:
                        norm["created_at"] = float(entry["created_at"])
                    self._custom_puzzles[norm["id"]] = norm
        if isinstance(raw.get("rounds"), dict):
            now = time.time()
            for key, rd in raw["rounds"].items():
                if not isinstance(rd, dict) or not rd.get("round_id"):
                    continue
                if rd.get("status") == "active" and float(rd.get("expires_at", 0.0)) <= now:
                    continue
                self._rounds[str(key)] = dict(rd)
        if isinstance(raw.get("recent_puzzles"), dict):
            for key, vals in raw["recent_puzzles"].items():
                if isinstance(vals, list):
                    self._recent_puzzles[str(key)] = [
                        str(v) for v in vals[-_MAX_RECENT_PUZZLES:] if isinstance(v, str)
                    ]
        if isinstance(raw.get("conv_stats"), dict):
            for key, st in raw["conv_stats"].items():
                if isinstance(st, dict):
                    self._conv_stats[str(key)] = dict(st)
        if isinstance(raw.get("history"), dict):
            for key, hist in raw["history"].items():
                if isinstance(hist, list):
                    self._history[str(key)] = [
                        dict(x) for x in hist[-_MAX_HISTORY_PER_CONV:] if isinstance(x, dict)
                    ]
        if isinstance(raw.get("stats"), dict):
            for k in self._stats:
                try:
                    self._stats[k] = max(0, int(raw["stats"].get(k, self._stats[k])))
                except (TypeError, ValueError):
                    pass

    def _save_locked(self) -> None:
        try:
            write_json_atomic(
                self.storage_path,
                {
                    "schema": 1,
                    "custom_puzzles": self._custom_puzzles,
                    "rounds": self._rounds,
                    "recent_puzzles": self._recent_puzzles,
                    "conv_stats": self._conv_stats,
                    "history": self._history,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
