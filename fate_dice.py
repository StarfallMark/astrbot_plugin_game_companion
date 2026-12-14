"""Chat-native Fate Dice & Story Twist Event Cards game.

Lives directly in everyday QQ / WeChat chat without WebUI rooms or match recaps:
- Safe, true-random dice roller supporting coin flips (``coin``/``硬币``),
  4-way fate oracle dice (``fate``/``命运``), and standard ``NdM[+/-K]`` TTRPG rolls
  with automatic critical success / fumble detection.
- 24 built-in story twist/event cards across 4 genres plus custom event cards with
  strict private-chat visibility scoping (``private_targets``) and anti-repeat draws.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import random
import re
import secrets
import threading
import time
from typing import Any, Mapping

from .chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

_DEFAULT_STORAGE_FILENAME = "fate_dice.json"
_EVENT_ID_RE = re.compile(r"^[a-z0-9_-]{2,40}$")
_DICE_EXPR_RE = re.compile(r"^(\d*)[dD](\d+)(?:([+-])(\d+))?$")

_MAX_CUSTOM_EVENTS = 120
_MAX_HISTORY_PER_CONV = 20
_MAX_RECENT_EVENTS = 16
_MAX_TRACKED_CONVERSATIONS = 200

EVENT_GENRES: dict[str, str] = {
    "daily": "日常偶发",
    "sweet": "心动小插曲",
    "chaos": "沙雕神展开",
    "adventure": "奇遇事件",
}

_GENRE_ALIASES: dict[str, str] = {
    "daily": "daily",
    "日常": "daily",
    "日常偶发": "daily",
    "偶发": "daily",
    "生活": "daily",
    "sweet": "sweet",
    "心动": "sweet",
    "甜蜜": "sweet",
    "心动小插曲": "sweet",
    "浪漫": "sweet",
    "chaos": "chaos",
    "沙雕": "chaos",
    "整活": "chaos",
    "神展开": "chaos",
    "沙雕神展开": "chaos",
    "搞笑": "chaos",
    "adventure": "adventure",
    "奇遇": "adventure",
    "冒险": "adventure",
    "奇遇事件": "adventure",
    "探索": "adventure",
}

_FATE_FACES: tuple[dict[str, str], ...] = (
    {
        "outcome": "大吉",
        "crit": "crit_success",
        "crit_label": "大吉",
        "flavor": "顺风顺水，连命运都在向你们偏心眨眼！",
    },
    {
        "outcome": "顺遂",
        "crit": "none",
        "crit_label": "",
        "flavor": "平顺安稳，按现在的节奏推进就刚刚好。",
    },
    {
        "outcome": "转折",
        "crit": "twist",
        "crit_label": "剧情转折",
        "flavor": "意料之外的小插曲正在靠近，故事迎来新分支！",
    },
    {
        "outcome": "波折",
        "crit": "fumble",
        "crit_label": "小波折",
        "flavor": "有点啼笑皆非的小状况，正好看看你们怎么见招拆招！",
    },
)


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _normalize_genre(raw: Any, *, allow_empty: bool = False) -> str:
    text = _clean(raw, 32).lower()
    if not text or text in {"random", "随机", "任意", "随便", "all", "全部"}:
        return "" if allow_empty else "daily"
    mapped = _GENRE_ALIASES.get(text)
    if mapped:
        return mapped
    for alias, genre in _GENRE_ALIASES.items():
        if alias in text:
            return genre
    if allow_empty:
        valid = "、".join(f"{k}({v})" for k, v in EVENT_GENRES.items())
        raise ValueError(f"未知的剧情卡类型「{raw}」；可选类型：{valid}")
    return "daily"


BUILTIN_FATE_EVENTS: tuple[dict[str, Any], ...] = (
    # daily (6)
    {
        "id": "daily_stray_cat",
        "genre": "daily",
        "title": "巷口碰瓷小橘猫",
        "scene": "刚走到拐角，一只圆滚滚的橘猫精准躺倒在你鞋尖前面，还理直气壮地亮出了毛茸茸的肚皮。",
        "hook": "现在立刻做决定：蹲下撸猫耽误十分钟，还是硬着心肠绕道走？",
    },
    {
        "id": "daily_vending_bonus",
        "genre": "daily",
        "title": "自动贩卖机吐双份",
        "scene": "投币买了一罐热玉米浓汤，机器咔哒响了两声，额外多滚出来一罐撕掉标签的神秘饮料。",
        "hook": "另一罐直接分给对面，还是两个人都先摇一摇猜里面到底是什么？",
    },
    {
        "id": "daily_sunshower",
        "genre": "daily",
        "title": "五分钟发光太阳雨",
        "scene": "晴空万里的下午忽然飘起一阵发着光的太阳雨，行人都默契地躲进了同一片屋檐下。",
        "hook": "趁这五分钟躲雨的空档，聊聊此刻最想顺手干一件什么轻松小事？",
    },
    {
        "id": "daily_old_ticket",
        "genre": "daily",
        "title": "外套口袋里的神秘旧票根",
        "scene": "翻外套口袋时摸出一张边角微卷的旧票根，背面潦草写着一行小字：『下次一定』。",
        "hook": "即兴编一个离谱又合理的回忆：这张票根到底是哪次出门留下的？",
    },
    {
        "id": "daily_corner_song",
        "genre": "daily",
        "title": "街角小店循环的宝藏老歌",
        "scene": "路过一家快打烊的杂货店，里面刚好放起一首你藏在歌单最底下很久的冷门神曲。",
        "hook": "假装现在就在这家店里点歌，推荐一首最贴合此刻心情的旋律。",
    },
    {
        "id": "daily_elevator_pause",
        "genre": "daily",
        "title": "电梯镜面里的微妙三秒",
        "scene": "电梯慢慢停在六楼，两个人同时伸手去按关门键，指尖差一厘米撞在一起，轿厢里忽然安静了三秒。",
        "hook": "用来打破这三秒沉默的第一句话，你会怎么自然开口？",
    },
    # sweet (6)
    {
        "id": "sweet_shared_earphone",
        "genre": "sweet",
        "title": "只剩二十分钟电量的共享耳机",
        "scene": "晚风微凉的回家路上，你递过去一只蓝牙耳机，屏幕温柔提示两只加起来还能听二十分钟。",
        "hook": "这最后二十分钟的专属歌单，挑哪一首歌当压轴曲？",
    },
    {
        "id": "sweet_last_cocoa",
        "genre": "sweet",
        "title": "便利店暖柜的最后一杯",
        "scene": "暖柜里只剩最后一罐热可可，刚准备让步，对面已经先一步塞进你掌心，说自己本来就更想喝冰饮。",
        "hook": "直接戳穿对方口是心非的小心思，还是顺水推舟收下并回赠一个小约定？",
    },
    {
        "id": "sweet_orange_sunset",
        "genre": "sweet",
        "title": "落在肩头的橘子汽水晚霞",
        "scene": "傍晚六点半的站台，整片天空忽然被晚霞染成透亮的橘粉色，把两个人的影子拉得很长。",
        "hook": "用一句看似漫不经心的话，把这一刻偷偷记进彼此的备忘录里。",
    },
    {
        "id": "sweet_folded_note",
        "genre": "sweet",
        "title": "夹在书页里的星星便签",
        "scene": "借来的小说翻到中段，滑出一张折成小星星的便利贴，展开后只写了半句没落款的悄悄话。",
        "hook": "由你来把这半句没写完的悄悄话补全后半句吧！",
    },
    {
        "id": "sweet_tilted_umbrella",
        "genre": "sweet",
        "title": "悄悄偏斜的半边伞",
        "scene": "雨势突然变大，共撑一把略小的折伞走到路口，才发现对方靠外那侧肩膀早就淋湿了一角。",
        "hook": "此刻第一反应：默不作声把伞往回推，还是先轻声吐槽再凑近半步？",
    },
    {
        "id": "sweet_midnight_street",
        "genre": "sweet",
        "title": "灯火安静的午夜长街",
        "scene": "散步走得太慢，街灯一排排亮着，整条小路安静得仿佛只剩下你们两个人的脚步声和笑声。",
        "hook": "趁着夜色加成，问对方一个白天平时不太好意思出口的小问题。",
    },
    # chaos (6)
    {
        "id": "chaos_pigeon_glitch",
        "genre": "chaos",
        "title": "路边鸽子突然卡 Bug",
        "scene": "停在路牌上的三只鸽子同时盯着你们看了十秒，然后齐刷刷原地逆时针转了三圈，宛如世界服务器掉帧。",
        "hook": "严肃推理一下：这到底是地球例行维护前兆，还是你们触发了隐藏搞笑副本？",
    },
    {
        "id": "chaos_mystery_briefcase",
        "genre": "chaos",
        "title": "脚边多出一只绝密手提箱",
        "scene": "低头发现脚边不知何时多了只贴着『非紧急勿开』封条的银色手提箱，轻晃一下传出塑料鸭子的嘎嘎声。",
        "hook": "扔个骰子决定：原地开箱验货，还是假装王牌特工拎着它找暗号接头？",
    },
    {
        "id": "chaos_chuuni_title",
        "genre": "chaos",
        "title": "头顶凭空浮现金色中二称号",
        "scene": "一道不明来源的聚光灯打在头顶，半空中蹦出一行闪亮大字：『今日摸鱼界首席大魔王』。",
        "hook": "接下来三句聊天必须一本正经地维持这个离谱称号的架子，谁先笑场算输！",
    },
    {
        "id": "chaos_tsundere_curse",
        "genre": "chaos",
        "title": "十分钟反话汽水诅咒",
        "scene": "喝完一罐来历不明的薄荷汽水后奇怪规则生效了：每次想夸对方，话到嘴边都会先拐个弯调侃一句。",
        "hook": "立刻示范第一句听起来像吐槽、细品全是夸奖的傲娇发言！",
    },
    {
        "id": "chaos_goose_toll",
        "genre": "chaos",
        "title": "气场两米八的大鹅收过路费",
        "scene": "公园拱桥正中央昂首挺胸站着一只大白鹅，锐利眼神死死锁住了你刚买的零食袋。",
        "hook": "交出一块小面包求和、靠嘴炮讲道理劝退，还是派对面先上去试探火力？",
    },
    {
        "id": "chaos_rewind_15s",
        "genre": "chaos",
        "title": "时间莫名回档了十五秒",
        "scene": "墙上的挂钟倒退了十五秒，杯子里的涟漪逆流回中心，而且只有你们俩还保留着刚才的记忆。",
        "hook": "手握十五秒先知剧本，你们打算趁机改写刚才的哪一个小举动？",
    },
    # adventure (6)
    {
        "id": "adventure_rain_market",
        "genre": "adventure",
        "title": "只在雨夜亮灯的旧物夜市",
        "scene": "平时空无一人的巷尾亮起一盏暖黄煤油灯，圆框眼镜摊主摆出三件标价『用一段回忆交换』的奇物。",
        "hook": "你会拿出哪一段小回忆，换走摊上最吸引你的神秘道具？",
    },
    {
        "id": "adventure_star_bottle",
        "genre": "adventure",
        "title": "退潮沙滩上的星图漂流瓶",
        "scene": "浅浪退去后沙地上闪着微光，是一只蓝蜡封口的玻璃瓶，里面卷着画满未知航线的羊皮星图。",
        "hook": "立刻组成双人探险队破译星图：谁当船长、谁当首席导航员？",
    },
    {
        "id": "adventure_bookshelf_door",
        "genre": "adventure",
        "title": "旧书店书架后的微光暗门",
        "scene": "刚抽出书架上唯一一本没有书名的深蓝精装书，整排木架发出清脆机括声，滑开了一条发光走廊。",
        "hook": "先投一枚检定骰探测吉凶，再决定两个人怎么迈出第一步！",
    },
    {
        "id": "adventure_starlight_train",
        "genre": "adventure",
        "title": "零点零一分的星轨临时专列",
        "scene": "末班车早已开走，站台广播却温柔响起：『开往云端观星台的星轨专列即将发车，凭此刻好心情免票登车。』",
        "hook": "抢到靠窗双人座后，猜猜列车第一站会停在怎样的奇妙风景里？",
    },
    {
        "id": "adventure_brass_compass",
        "genre": "adventure",
        "title": "不肯指北的古铜罗盘",
        "scene": "跳蚤市场淘来的旧罗盘忽然在掌心轻轻震动，指针甩开北方，坚定地指向街尾一扇从未见过的木门。",
        "hook": "跟着罗盘推开那扇门，映入眼帘的第一样东西会是什么？",
    },
    {
        "id": "adventure_color_meteor",
        "genre": "adventure",
        "title": "三秒限定的青金色流星雨",
        "scene": "抬头瞬间，三颗拖着青金色尾迹的流星划过夜空，仿佛专门留给还没睡的两个人来许愿。",
        "hook": "来不及打草稿了，脱口而出一个今天就能一起兑现的小愿望！",
    },
)


class FateDiceGame(BaseChatGame):
    """Chat-native dice roller (coin / fate / NdM±K) & story twist event deck."""

    descriptor = ChatGameDescriptor(
        game_id="fate_dice",
        name="命运骰与剧情卡",
        tagline="扔一枚硬币、命运骰或 NdM 检定，顺手抽一张剧情转折卡",
        description=(
            "纯聊天轻量骰子与随机事件卡引擎：支持硬币、命运四象骰与标准 NdM±K 检定，"
            "自带大成功/大失败判定与防重复剧情事件卡，适合日常抛硬币做决定或随时展开跑团小剧场；"
            "支持私聊专属自定义剧情卡。"
        ),
        category="story_dice",
        icon="dices",
        tool_name="game_companion_chat_game",
        commands=("/game 命运骰", "/game 剧情卡"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        d100_crit_max: int = 5,
        d100_fumble_min: int = 96,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.d100_crit_max = max(1, min(int(d100_crit_max), 20))
        self.d100_fumble_min = max(80, min(int(d100_fumble_min), 100))

        self._builtin_events: list[dict[str, Any]] = [
            {**deepcopy(item), "builtin": True, "enabled": True, "private_targets": []}
            for item in BUILTIN_FATE_EVENTS
        ]
        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in self._builtin_events
        }
        self._custom_events: dict[str, dict[str, Any]] = {}
        self._recent_events: dict[str, list[str]] = {}
        self._history: dict[str, list[dict[str, Any]]] = {}
        self._stats: dict[str, int] = {
            "total_rolls": 0,
            "crit_successes": 0,
            "fumbles": 0,
            "events_drawn": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "d100_crit_max" in settings:
                try:
                    self.d100_crit_max = max(1, min(int(settings["d100_crit_max"]), 20))
                except (TypeError, ValueError):
                    pass
            if "d100_fumble_min" in settings:
                try:
                    self.d100_fumble_min = max(80, min(int(settings["d100_fumble_min"]), 100))
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Event card catalog & custom CRUD
    # ------------------------------------------------------------------

    def visible_events(
        self,
        conv: ChatConversation | None,
        *,
        genre: str = "",
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        norm_genre = _normalize_genre(genre, allow_empty=True)
        with self._lock:
            out: list[dict[str, Any]] = []
            for card in self._builtin_events:
                if norm_genre and card["genre"] != norm_genre:
                    continue
                out.append(deepcopy(card))
            for card in self._custom_events.values():
                if not include_disabled and card.get("enabled", True) is False:
                    continue
                if norm_genre and card["genre"] != norm_genre:
                    continue
                if not is_target_visible(card.get("private_targets"), conv):
                    continue
                out.append(deepcopy(card))
            return out

    def save_custom_event(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义剧情卡必须是 JSON 对象。")
        raw_id = str(raw.get("id") or "").strip().lower()
        if raw_id:
            if not _EVENT_ID_RE.fullmatch(raw_id):
                raise ValueError("事件卡 ID 仅支持 2-40 位小写字母、数字、下划线或短横线。")
            eid = raw_id
        else:
            eid = f"fe_{secrets.token_hex(4)}"

        genre = _normalize_genre(raw.get("genre") or "daily", allow_empty=False)
        title = _clean(raw.get("title"), 48)
        if not title:
            raise ValueError("剧情卡标题（title）不能为空。")
        scene = _clean(raw.get("scene"), 260)
        if len(scene) < 2:
            raise ValueError("剧情卡场景描述（scene）至少需要 2 个字。")
        hook = _clean(raw.get("hook"), 180)
        private_targets = normalize_private_targets(raw.get("private_targets"))
        enabled = raw.get("enabled", True) is not False

        with self._lock:
            if eid in self._builtin_by_id:
                raise ValueError(f"事件卡 ID「{eid}」与内置剧情卡冲突，请更换。")
            if eid not in self._custom_events and len(self._custom_events) >= _MAX_CUSTOM_EVENTS:
                raise ValueError(f"自定义剧情卡数量已达上限（{_MAX_CUSTOM_EVENTS} 张）。")
            record = {
                "id": eid,
                "genre": genre,
                "title": title,
                "scene": scene,
                "hook": hook,
                "private_targets": private_targets,
                "enabled": enabled,
                "builtin": False,
            }
            self._custom_events[eid] = record
            self._save_locked()
            return deepcopy(record)

    def delete_custom_event(self, event_id: str) -> bool:
        eid = str(event_id or "").strip()
        with self._lock:
            if eid not in self._custom_events:
                raise ValueError(f"找不到自定义剧情卡：{eid}")
            del self._custom_events[eid]
            self._save_locked()
            return True

    def list_genres(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        visible = self.visible_events(conv, include_disabled=False)
        counts = {k: 0 for k in EVENT_GENRES}
        for card in visible:
            g = card.get("genre", "")
            if g in counts:
                counts[g] += 1
        return [
            {"id": k, "label": v, "count": counts[k]}
            for k, v in EVENT_GENRES.items()
        ]

    # ------------------------------------------------------------------
    # Dice rolling & Event drawing
    # ------------------------------------------------------------------

    def _roll_expression(self, expr: str) -> dict[str, Any]:
        cleaned = _clean(expr or "1d20", 40)
        compact = (
            cleaned.replace("＋", "+")
            .replace("－", "-")
            .replace(" ", "")
            .lower()
        )
        if not compact:
            compact = "1d20"

        if compact in {"coin", "硬币", "抛硬币", "翻硬币", "flip"}:
            val = self._rng.randint(1, 2)
            face = "正面" if val == 1 else "反面"
            return {
                "kind": "coin",
                "expr": "coin",
                "raw_expr": cleaned,
                "rolls": [val],
                "subtotal": val,
                "modifier": 0,
                "total": val,
                "face": face,
                "outcome": face,
                "crit": "none",
                "crit_label": "",
            }

        if compact in {"fate", "命运", "命运骰", "吉凶", "oracle"}:
            idx = self._rng.randrange(len(_FATE_FACES))
            face = _FATE_FACES[idx]
            return {
                "kind": "fate",
                "expr": "fate",
                "raw_expr": cleaned,
                "rolls": [idx + 1],
                "subtotal": idx + 1,
                "modifier": 0,
                "total": idx + 1,
                "face": face["outcome"],
                "outcome": face["outcome"],
                "flavor": face["flavor"],
                "crit": face["crit"],
                "crit_label": face["crit_label"],
            }

        m = _DICE_EXPR_RE.fullmatch(compact)
        if not m:
            raise ValueError(
                f"不支持的骰子表达式「{expr}」；支持 coin/硬币、fate/命运 或 NdM±K（例如 1d20、2d6+3、1d100）。"
            )
        raw_count = int(m.group(1)) if m.group(1) else 1
        raw_sides = int(m.group(2))
        raw_mod = 0
        if m.group(3) and m.group(4):
            val = int(m.group(4))
            raw_mod = val if m.group(3) == "+" else -val

        count = max(1, min(raw_count, 20))
        sides = max(2, min(raw_sides, 1000))
        modifier = max(-1000, min(raw_mod, 1000))

        rolls = [self._rng.randint(1, sides) for _ in range(count)]
        subtotal = sum(rolls)
        total = subtotal + modifier

        crit = "none"
        crit_label = ""
        if count == 1 and sides == 20:
            if rolls[0] == 20:
                crit, crit_label = "crit_success", "大成功"
            elif rolls[0] == 1:
                crit, crit_label = "fumble", "大失败"
        elif count == 1 and sides == 100:
            if rolls[0] <= self.d100_crit_max:
                crit, crit_label = "crit_success", "大成功"
            elif rolls[0] >= self.d100_fumble_min:
                crit, crit_label = "fumble", "大失败"
        elif count == 1 and sides >= 6:
            if rolls[0] == sides:
                crit, crit_label = "crit_success", "满值大成功"
            elif rolls[0] == 1:
                crit, crit_label = "fumble", "最低值大失败"
        elif count > 1:
            if all(r == sides for r in rolls):
                crit, crit_label = "crit_success", "全满大成功"
            elif all(r == 1 for r in rolls):
                crit, crit_label = "fumble", "全一大失败"

        mod_part = f"+{modifier}" if modifier > 0 else (str(modifier) if modifier < 0 else "")
        norm_expr = f"{count}d{sides}{mod_part}"
        outcome = f"{total}（{crit_label}）" if crit_label else str(total)
        return {
            "kind": "dice",
            "expr": norm_expr,
            "raw_expr": cleaned,
            "count": count,
            "sides": sides,
            "rolls": rolls,
            "subtotal": subtotal,
            "modifier": modifier,
            "total": total,
            "outcome": outcome,
            "crit": crit,
            "crit_label": crit_label,
        }

    def _draw_event_locked(
        self, conv: ChatConversation, *, genre: str = ""
    ) -> dict[str, Any]:
        candidates = self.visible_events(conv, genre=genre, include_disabled=False)
        if not candidates:
            raise ValueError("该类型下当前没有可用的剧情事件卡。")
        conv_key = conv.canonical_key
        recent = self._recent_events.get(conv_key, [])
        candidate_ids = {card["id"] for card in candidates}
        relevant_recent = [eid for eid in recent if eid in candidate_ids]
        # Keep recent avoidance window strictly smaller than candidate pool when possible
        window = min(_MAX_RECENT_EVENTS, max(0, len(candidates) - 1))
        avoid = set(relevant_recent[-window:]) if window > 0 else set()
        fresh = [card for card in candidates if card["id"] not in avoid]
        pool = fresh if fresh else candidates
        picked = self._rng.choice(pool)

        hist = self._recent_events.setdefault(conv_key, [])
        hist.append(picked["id"])
        if len(hist) > _MAX_RECENT_EVENTS:
            del hist[:-_MAX_RECENT_EVENTS]

        self._stats["events_drawn"] += 1
        return {
            "id": picked["id"],
            "genre": picked["genre"],
            "genre_label": EVENT_GENRES.get(picked["genre"], picked["genre"]),
            "title": picked["title"],
            "scene": picked["scene"],
            "hook": picked.get("hook", ""),
            "builtin": bool(picked.get("builtin", True)),
        }

    def _append_history_locked(
        self, conv: ChatConversation, entry: dict[str, Any]
    ) -> None:
        conv_key = conv.canonical_key
        hist = self._history.setdefault(conv_key, [])
        hist.append(entry)
        if len(hist) > _MAX_HISTORY_PER_CONV:
            del hist[:-_MAX_HISTORY_PER_CONV]
        if len(self._history) > _MAX_TRACKED_CONVERSATIONS:
            ordered = sorted(
                self._history.items(),
                key=lambda kv: float((kv[1][-1] if kv[1] else {}).get("created_at", 0.0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._history = dict(ordered)

    def roll(
        self,
        conv: ChatConversation,
        expr: str = "1d20",
        reason: str = "",
        with_event: bool = False,
        genre: str = "",
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Roll coin / fate / NdM[+/-K] dice, optionally paired with an anti-repeat event card."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        ts = float(time.time() if now is None else now)
        cleaned_reason = _clean(reason, 120)

        with self._lock:
            rolled = self._roll_expression(expr)
            event_card = self._draw_event_locked(conv, genre=genre) if with_event else None

            self._stats["total_rolls"] += 1
            if rolled["crit"] == "crit_success":
                self._stats["crit_successes"] += 1
            elif rolled["crit"] == "fumble":
                self._stats["fumbles"] += 1

            roll_id = f"dice-{secrets.token_hex(4)}"
            log_entry = {
                "roll_id": roll_id,
                "conversation_key": conv.canonical_key,
                "conversation_label": conv.display_label,
                "kind": rolled["kind"],
                "expr": rolled["expr"],
                "rolls": rolled["rolls"],
                "modifier": rolled["modifier"],
                "total": rolled["total"],
                "outcome": rolled["outcome"],
                "crit": rolled["crit"],
                "crit_label": rolled["crit_label"],
                "reason": cleaned_reason,
                "event_title": event_card["title"] if event_card else "",
                "created_at": round(ts, 3),
            }
            self._append_history_locked(conv, log_entry)
            self._save_locked()

            if event_card is not None:
                hint = (
                    "请用生动自然的聊天口吻揭晓骰子结果与刚抽出的剧情转折卡，"
                    "如果出现大成功或大失败记得重点渲染戏剧效果，最后自然顺着 hook 把剧情抛给对方接续！"
                )
            else:
                hint = (
                    "请用你的日常人设自然播报本次投骰结果；如果触发大成功/大失败或命运转折，"
                    "可以顺势发挥一点轻松的小剧场吐槽或即时反应，不要生硬念 JSON 字段名。"
                )
            return {
                "roll_id": roll_id,
                **rolled,
                "reason": cleaned_reason,
                "event": event_card,
                "created_at": round(ts, 3),
                "narration_hint": hint,
            }

    def draw_event(
        self,
        conv: ChatConversation,
        genre: str = "",
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Draw one anti-repeat visible twist/event card for the conversation."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        ts = float(time.time() if now is None else now)

        with self._lock:
            card = self._draw_event_locked(conv, genre=genre)
            log_entry = {
                "roll_id": f"evt-{secrets.token_hex(4)}",
                "conversation_key": conv.canonical_key,
                "conversation_label": conv.display_label,
                "kind": "event",
                "expr": f"event:{card['genre']}",
                "rolls": [],
                "modifier": 0,
                "total": 0,
                "outcome": card["title"],
                "crit": "none",
                "crit_label": "",
                "reason": card["genre_label"],
                "event_title": card["title"],
                "created_at": round(ts, 3),
            }
            self._append_history_locked(conv, log_entry)
            self._save_locked()
            return {
                **card,
                "created_at": round(ts, 3),
                "narration_hint": (
                    "用你平时的聊天人设自然演活这张突袭剧情卡的场景，再用 hook 顺手抛给对方做选择或接戏，"
                    "不要照念字段名。"
                ),
            }

    def get_history(self, conv: ChatConversation, *, limit: int = 20) -> list[dict[str, Any]]:
        cap = max(1, min(int(limit), _MAX_HISTORY_PER_CONV))
        with self._lock:
            items = list(self._history.get(conv.canonical_key, ()))
            items.reverse()
            return deepcopy(items[:cap])

    # ------------------------------------------------------------------
    # Unified LLM tool & Admin UI handlers
    # ------------------------------------------------------------------

    def handle_tool_action(
        self, conv: ChatConversation, action: str, params: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "roll").strip().lower()
        if act == "roll":
            return self.roll(
                conv,
                expr=str(params.get("expr") or "1d20"),
                reason=str(params.get("reason") or ""),
                with_event=bool(params.get("with_event", False)),
                genre=str(params.get("genre") or ""),
            )
        if act == "event":
            return self.draw_event(conv, genre=str(params.get("genre") or ""))
        if act == "roll_event":
            return self.roll(
                conv,
                expr=str(params.get("expr") or "1d20"),
                reason=str(params.get("reason") or ""),
                with_event=True,
                genre=str(params.get("genre") or ""),
            )
        if act == "genres":
            return {"genres": self.list_genres(conv)}
        if act == "history":
            try:
                limit = int(params.get("limit") or 10)
            except (TypeError, ValueError):
                limit = 10
            return {"history": self.get_history(conv, limit=limit)}
        raise ValueError(
            f"不支持的命运骰操作：{action}（支持 roll/event/roll_event/genres/history）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "save_custom_event":
            raw = payload.get("event") if isinstance(payload.get("event"), Mapping) else payload
            saved = self.save_custom_event(raw)
            return {"message": f"自定义剧情卡「{saved['title']}」已保存", "event": saved}
        if act == "delete_custom_event":
            eid = str(payload.get("event_id") or payload.get("id") or "").strip()
            self.delete_custom_event(eid)
            return {"message": f"已删除自定义剧情卡 {eid}"}
        raise ValueError(f"不支持的命运骰管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                **self._stats,
                "builtin_events": len(self._builtin_events),
                "custom_events": len(self._custom_events),
                "total_events": len(self._builtin_events) + len(self._custom_events),
            }

    def admin_detail(self) -> dict[str, Any]:
        with self._lock:
            recent_rolls: list[dict[str, Any]] = []
            for entries in self._history.values():
                recent_rolls.extend(entries)
            recent_rolls.sort(
                key=lambda item: float(item.get("created_at", 0.0)), reverse=True
            )
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "d100_crit_max": self.d100_crit_max,
                    "d100_fumble_min": self.d100_fumble_min,
                },
                "genres": [{"id": k, "label": v} for k, v in EVENT_GENRES.items()],
                "builtin_events": deepcopy(self._builtin_events),
                "custom_events": [deepcopy(c) for c in self._custom_events.values()],
                "recent_rolls": deepcopy(recent_rolls[:30]),
                "stats": self.summary_stats(),
            }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_events"), dict):
            for eid, item in raw["custom_events"].items():
                if not isinstance(item, dict):
                    continue
                try:
                    norm_id = str(item.get("id") or eid).strip().lower()
                    if not _EVENT_ID_RE.fullmatch(norm_id) or norm_id in self._builtin_by_id:
                        continue
                    title = _clean(item.get("title"), 48)
                    scene = _clean(item.get("scene"), 260)
                    if not title or len(scene) < 2:
                        continue
                    self._custom_events[norm_id] = {
                        "id": norm_id,
                        "genre": _normalize_genre(item.get("genre") or "daily"),
                        "title": title,
                        "scene": scene,
                        "hook": _clean(item.get("hook"), 180),
                        "private_targets": normalize_private_targets(item.get("private_targets")),
                        "enabled": item.get("enabled", True) is not False,
                        "builtin": False,
                    }
                except Exception:
                    continue
        if isinstance(raw.get("recent_events"), dict):
            for key, items in raw["recent_events"].items():
                if isinstance(items, list):
                    self._recent_events[str(key)] = [
                        str(x) for x in items[-_MAX_RECENT_EVENTS:] if isinstance(x, str)
                    ]
        if isinstance(raw.get("history"), dict):
            for key, items in raw["history"].items():
                if isinstance(items, list):
                    self._history[str(key)] = [
                        dict(x) for x in items[-_MAX_HISTORY_PER_CONV:] if isinstance(x, dict)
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
                    "custom_events": self._custom_events,
                    "recent_events": self._recent_events,
                    "history": self._history,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
