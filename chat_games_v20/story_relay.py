"""Two-way chat-native One-Sentence Story Relay (一句故事接龙).

Lives directly in everyday QQ / WeChat / AstrBot conversations:
- 6 curated genres (悬疑探案 / 甜宠日常 / 沙雕离谱 / 克苏鲁低语 / 星际漫游 / 古风奇谈)
  backed by 36 atmospheric opening hooks, plus Admin custom genres & opening prompts
  strictly scoped via ``private_targets``.
- Configurable target sentence count (default 8; supports 4..24). User and Bot alternate
  contributing 1 sentence each via natural chat messages, slash commands, or tool calls.
- Tracks turn count, unique contributors, and full narrative lines; during the final
  2 turns, ``build_context_hint`` actively nudges Bot toward a twist & satisfying climax.
- On completion, automatically formats and archives the complete 「怪诞小故事全文」
  (with title, genre badge, contributor credits, and full narrative) per conversation
  with a built-in replay/history viewer and atomic JSON persistence.
"""

from __future__ import annotations

import random
import re
import secrets
import threading
import time
from collections.abc import Mapping
from contextlib import suppress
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

SpeakerKind = Literal["user", "bot"]

_DEFAULT_STORAGE_FILENAME = "story_relay.json"
_DEFAULT_TARGET_LENGTH = 8
_MIN_TARGET_LENGTH = 4
_MAX_TARGET_LENGTH = 24
_DEFAULT_STORY_TTL_SECONDS = 48 * 3600
_MAX_ACTIVE_STORIES = 160
_MAX_ARCHIVES_PER_CONV = 30
_MAX_ARCHIVE_CONVS = 200
_MAX_CUSTOM_ITEMS = 160

_BOT_LINE_PREFIX_RE = re.compile(
    r"^(?:我来接|我接|下一句|续写|接龙|故事接龙|第\s*\d+\s*句)[:：\s]*"
)
_USER_STORY_PREFIX_RE = re.compile(
    r"^(?:续写|我接|我来接|下一句|接龙)[:：\s]+"
)
_EFFECTIVE_STRIP_RE = re.compile(
    r"[\s`~!@#$%^&*()\-_=+\[\]{}\\|;:'\",.<>/?，。！？、；：‘’“”（）【】《》「」『』·…—~]+"
)
_LAUGHTER_OR_FILLER_RE = re.compile(r"^[哈嘿嘻呵呜啊喔哦嗯呐哇呀嘛啦呢吧噢h236]+$", re.IGNORECASE)
_TRIVIAL_BACKCHANNELS: frozenset[str] = frozenset(
    {
        "好的",
        "好呀",
        "好哒",
        "好哦",
        "可以",
        "收到",
        "明白",
        "知道了",
        "没问题",
        "笑死了",
        "笑死我了",
        "哈哈哈哈",
        "真好玩",
        "有意思",
        "太离谱了",
        "太棒了",
        "真不错",
        "确实",
        "真的吗",
        "真的假的",
        "继续",
        "加油",
        "厉害",
        "牛啊",
        "草",
        "笑死",
        "ok",
        "okay",
        "okk",
        "okkk",
        "yes",
        "yeah",
        "lol",
        "lmao",
        "hh",
        "hhh",
        "hhhh",
    }
)
_CANCEL_PHRASES: frozenset[str] = frozenset(
    {"取消故事", "放弃故事", "不写了", "取消接龙", "放弃接龙"}
)
_FINISH_PHRASES: frozenset[str] = frozenset(
    {"结束故事", "故事完结", "提前收尾", "现在收尾", "完结归档"}
)


def _is_trivial_backchannel(text: str) -> bool:
    """Return True for short filler/ack/laughter chat that shouldn't hijack an active story."""
    effective = _EFFECTIVE_STRIP_RE.sub("", str(text or "")).strip()
    if len(effective) < 4:
        return True
    low = effective.lower()
    if low in _TRIVIAL_BACKCHANNELS:
        return True
    if len(set(low)) <= 1:
        return True
    if _LAUGHTER_OR_FILLER_RE.fullmatch(low):
        return True
    return bool(re.fullmatch(r"[0-9a-zA-Z]+", low) and len(low) < 8)


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 240) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _clamp_target_length(raw: Any, default: int = _DEFAULT_TARGET_LENGTH) -> int:
    if raw is None or raw == "":
        return default
    try:
        val = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"故事目标句数必须是整数（{_MIN_TARGET_LENGTH}-{_MAX_TARGET_LENGTH} 句）。"
        ) from exc
    return max(_MIN_TARGET_LENGTH, min(_MAX_TARGET_LENGTH, val))


def _ensure_terminal_punct(sentence: str) -> str:
    text = sentence.strip()
    if not text:
        return ""
    if text[-1] in {"。", "！", "？", "…", "”", "」", "』", "!", "?", ".", "~", "～"}:
        return text
    return text + "。"


# ---------------------------------------------------------------------------
# Curated 6 Genres & 36 Atmospheric Opening Lines
# ---------------------------------------------------------------------------

BUILTIN_GENRES: tuple[dict[str, Any], ...] = (
    {
        "key": "mystery",
        "name": "悬疑探案",
        "badge": "🔍 悬疑探案",
        "description": "雨夜、密室、反常细节与层层反转的微推理剧场。",
        "aliases": ("mystery", "悬疑", "探案", "推理", "侦探", "密室"),
    },
    {
        "key": "sweet",
        "name": "甜宠日常",
        "badge": "🍬 甜宠日常",
        "description": "带着微甜晚风、便利店暖光与心动小意外的治愈小剧场。",
        "aliases": ("sweet", "甜宠", "日常", "恋爱", "治愈", "心动"),
    },
    {
        "key": "comedy",
        "name": "沙雕离谱",
        "badge": "🤪 沙雕离谱",
        "description": "脑洞彻底放飞、逻辑原地起飞的爆笑神展开。",
        "aliases": ("comedy", "沙雕", "离谱", "搞笑", "整活", "喜剧", "抽象"),
    },
    {
        "key": "cthulhu",
        "name": "克苏鲁低语",
        "badge": "🐙 克苏鲁低语",
        "description": "雾港、旧书页、不可名状的回响与理智边缘的奇诡微光。",
        "aliases": ("cthulhu", "克苏鲁", "低语", "诡异", "跑团", "不可名状", "怪谈"),
    },
    {
        "key": "scifi",
        "name": "星际漫游",
        "badge": "🚀 星际漫游",
        "description": "跃迁航线、失眠飞船 AI、外星便利店与宇宙浪漫奇遇。",
        "aliases": ("scifi", "星际", "漫游", "科幻", "宇宙", "太空", "赛博"),
    },
    {
        "key": "ancient",
        "name": "古风奇谈",
        "badge": "🏮 古风奇谈",
        "description": "灯笼雨巷、长安狐客、竹林剑影与志怪风雅异闻。",
        "aliases": ("ancient", "古风", "奇谈", "志怪", "江湖", "仙侠", "武侠"),
    },
)

_GENRE_BY_NAME: dict[str, dict[str, Any]] = {g["name"]: g for g in BUILTIN_GENRES}
_GENRE_ALIAS_MAP: dict[str, str] = {}
for _g in BUILTIN_GENRES:
    _GENRE_ALIAS_MAP[_g["name"].lower()] = _g["name"]
    _GENRE_ALIAS_MAP[_g["key"].lower()] = _g["name"]
    for _al in _g["aliases"]:
        _GENRE_ALIAS_MAP[_al.lower()] = _g["name"]

BUILTIN_STORY_OPENERS: tuple[dict[str, Any], ...] = (
    # --- 悬疑探案 (6) ---
    {
        "id": "sr_mys_01",
        "genre": "悬疑探案",
        "title_seed": "第七声钟响的密室",
        "opening": "午夜零点零七分，老钟楼响起了绝不可能存在的第七声钟鸣，而唯一握着塔楼钥匙的馆长却在反锁的书房里凭空消失了。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_mys_02",
        "genre": "悬疑探案",
        "title_seed": "雨夜末班车的匿名信",
        "opening": "暴雨冲刷着末班电车的玻璃，我刚在靠窗空位坐下，就发现扶手下塞着一张写着我全名和「千万别在下一站回头」的湿润便签。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_mys_03",
        "genre": "悬疑探案",
        "title_seed": "茶杯边缘的半枚指纹",
        "opening": "庄园晚宴刚熄灯三秒，展示柜里的蓝宝石不翼而飞，可当灯光重新亮起时，每个人面前的红茶杯竟然都被悄无声息地换过了一轮。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_mys_04",
        "genre": "悬疑探案",
        "title_seed": "停在昨天的监控录像",
        "opening": "便利店新来的夜班店员翻看监控回放时脊背发凉——画面里每个推门进来的顾客，影子都比本人慢了整整两拍。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_mys_05",
        "genre": "悬疑探案",
        "title_seed": "404号房的回声",
        "opening": "这栋复古公寓明明只有三层楼，可我的手机外卖订单定位却倔强地显示：骑手正在四楼 404 室门口敲门。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_mys_06",
        "genre": "悬疑探案",
        "title_seed": "旧相册里多出的人",
        "opening": "整理阁楼遗物时，我翻出十年前全家在海边拍的合影，却惊恐地发现后排角落里站着一个微笑着、穿着我今天同款外套的陌生人。",
        "builtin": True,
        "enabled": True,
    },
    # --- 甜宠日常 (6) ---
    {
        "id": "sr_swt_01",
        "genre": "甜宠日常",
        "title_seed": "便利店最后一个饭团",
        "opening": "下着细雨的傍晚，我们在街角暖黄灯光的便利店货架前同时伸出手，指尖轻轻碰在今天最后一个烤鸡肉饭团上。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_swt_02",
        "genre": "甜宠日常",
        "title_seed": "错拿的草莓牛奶",
        "opening": "早高峰的地铁晃了一下，我手忙脚乱接住滚落的橘子糖，抬头却看见暗恋已久的邻居正举着贴有我名字便签的草莓牛奶对我笑。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_swt_03",
        "genre": "甜宠日常",
        "title_seed": "阳台躲雨的胖橘猫",
        "opening": "一场突如其来的阵雨把一只戴着小铃铛的胖橘猫困在了我家阳台，而半小时后按响门铃来找猫的人，竟然抱着两杯刚买的热拿铁。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_swt_04",
        "genre": "甜宠日常",
        "title_seed": "共听一副耳机的晚风",
        "opening": "夏夜天台的晚风吹散了白天的疲惫，有人忽然把右耳那只还带着体温的无线耳机轻轻塞进我耳朵里，歌单刚好切到我最爱的副歌。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_swt_05",
        "genre": "甜宠日常",
        "title_seed": "外卖备注里的藏头诗",
        "opening": "连续第七天收到同一家甜品店多送的一块焦糖布丁后，我终于注意到外卖小票备注栏的第一个字连起来竟然是一句悄悄话。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_swt_06",
        "genre": "甜宠日常",
        "title_seed": "旧书夹页的樱花书签",
        "opening": "在旧书店淘到一本绝版散文集，刚翻开第 52 页就掉出一枚压干的樱花书签，背面清秀地写着「如果捡到它，请来二楼窗边喝杯茶」。",
        "builtin": True,
        "enabled": True,
    },
    # --- 沙雕离谱 (6) ---
    {
        "id": "sr_com_01",
        "genre": "沙雕离谱",
        "title_seed": "突然开口谈加薪的电饭煲",
        "opening": "周一清晨我刚按下煮饭键，家里的智能电饭煲突然咳嗽两声，用极其播音腔的声音宣布：除非给它配一只纯金内胆，否则今天只煮夹生饭。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_com_02",
        "genre": "沙雕离谱",
        "title_seed": "小区大鹅的江湖盟主大会",
        "opening": "我只是下楼拿个快递，却误打误撞闯进了小区池塘边三百只大鹅的秘密誓师大会，领头那只戴墨镜的胖鹅当场用翅膀指着我嘎了一声。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_com_03",
        "genre": "沙雕离谱",
        "title_seed": "奶茶杯底的修仙录取通知书",
        "opening": "喝完最后一口全糖去冰波霸奶茶，我咬到一颗怎么也嚼不烂的珍珠，吐出来擦干一看，上面竟用小篆刻着「恭喜考入霍格沃茨东方修仙分院」。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_com_04",
        "genre": "沙雕离谱",
        "title_seed": "帮外星人赶早高峰地铁",
        "opening": "一个浑身发绿光、头顶长着两根 Wi-Fi 天线的外星霸主在早高峰地铁口拦住我，焦急地问怎么才能在八点半前不迟到打卡。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_com_05",
        "genre": "沙雕离谱",
        "title_seed": "猫主子偷偷开了直播带货",
        "opening": "提前下班推开家门，我赫然撞见我家那只平时装傻的三花猫正架着环形补光灯，对着十万在线观众用爪子狂按「家人们上小鱼干链接」。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_com_06",
        "genre": "沙雕离谱",
        "title_seed": "穿越成反派的专属厨子",
        "opening": "一觉醒来我穿越进了魔教总坛，还没来得及亮出系统金手指，大魔头就端着一只空碗拍桌怒吼：「今天的番茄炒蛋为什么又放了糖！」",
        "builtin": True,
        "enabled": True,
    },
    # --- 克苏鲁低语 (6) ---
    {
        "id": "sr_cth_01",
        "genre": "克苏鲁低语",
        "title_seed": "雾港灯塔下的十三级台阶",
        "opening": "大雾吞没了阿卡姆海岸线的第七天，灯塔守夜人在退潮后的礁石下数出了十三级浸满荧光海藻的古老石阶，而地图上那里本应是深渊。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_cth_02",
        "genre": "克苏鲁低语",
        "title_seed": "倒着生长的旧书页",
        "opening": "旧书摊老板临终前塞给我一本没有封面的羊皮笔记，每当我合上书再翻开，里面的字迹就会多出几行用我自己的笔迹写下的梦话。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_cth_03",
        "genre": "克苏鲁低语",
        "title_seed": "雨滴敲出的非欧几何",
        "opening": "阁楼天窗外的暴雨下得古怪至极——每一滴砸在玻璃上的雨水都拒绝往下滑落，反而缓缓爬行着拼出一只缓缓睁开的几何瞳孔。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_cth_04",
        "genre": "克苏鲁低语",
        "title_seed": "深海电台的午夜广播",
        "opening": "老式短波收音机在停电后忽然自行亮起微弱绿光，电流杂音深处传来潮水般的吟诵，精准报出了三分钟后将要敲响我家房门的人数。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_cth_05",
        "genre": "克苏鲁低语",
        "title_seed": "博物馆里会呼吸的青铜像",
        "opening": "午夜闭馆清点展品时，我发现那尊从南太平洋打捞上来的章鱼头青铜像玻璃罩内壁，不知何时凝结出了一圈温热的白雾。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_cth_06",
        "genre": "克苏鲁低语",
        "title_seed": "地图上多出来的小镇",
        "opening": "长途列车因浓雾临时停靠在一座时刻表上查无此名的临海小镇，月台上所有戴礼帽的旅客都齐刷刷转过头，朝车窗里的我露出了鳃状的微笑。",
        "builtin": True,
        "enabled": True,
    },
    # --- 星际漫游 (6) ---
    {
        "id": "sr_sci_01",
        "genre": "星际漫游",
        "title_seed": "失眠飞船AI的偏航决定",
        "opening": "距离抵达半人马座空间站还有三百光年，负责驾驶的飞船 AI 却在凌晨三点悄悄关掉了休眠舱警报，说它在星云裂缝里看见了一家亮着霓虹灯的拉面馆。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_sci_02",
        "genre": "星际漫游",
        "title_seed": "土星环上的漂流瓶",
        "opening": "我在土星环外缘打捞太空垃圾时，机械臂夹起了一只用地球九十年代玻璃汽水瓶封存的发光纸条，碳十四检测显示它来自五十年后的未来。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_sci_03",
        "genre": "星际漫游",
        "title_seed": "银河快递员的活体包裹",
        "opening": "作为银河系最不挑活的星际快递员，我签收了一个标明「严禁在恒星附近摇晃」的恒温箱，结果刚起飞它就在副驾驶座上打了个震碎舷窗的喷嚏。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_sci_04",
        "genre": "星际漫游",
        "title_seed": "黑洞视界边的二手拍卖会",
        "opening": "在距离黑洞视界仅差一步之遥的流浪空间站里，一位披着星尘斗篷的商贩正用一罐地球早已灭绝的桂花蜜，换取整艘战舰的跃迁引擎。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_sci_05",
        "genre": "星际漫游",
        "title_seed": "火星温室的第一朵向日葵",
        "opening": "火星三号生态穹顶连续经历了四十天沙尘暴，可就在氧气警报即将拉响的那一刻，实验田角落里那株向日葵突然转过花盘，对准了地底深处。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_sci_06",
        "genre": "星际漫游",
        "title_seed": "来自仙女座的错发短信",
        "opening": "深空监听阵列截获了人类历史上第一条高强度外星文明信号，科学家们耗时三个月破译完星际编码后，屏幕上只跳出六个字：「在吗，拼个奶茶？」",
        "builtin": True,
        "enabled": True,
    },
    # --- 古风奇谈 (6) ---
    {
        "id": "sr_anc_01",
        "genre": "古风奇谈",
        "title_seed": "长安雨巷的借伞狐客",
        "opening": "上元夜大雨倾盆，朱雀大街灯火尽熄，唯独巷尾那间白日里并不存在的青瓦茶肆亮着一盏红灯笼，柜台后的白衣公子正摇着折扇等我来还三百年前借走的一把油纸伞。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_anc_02",
        "genre": "古风奇谈",
        "title_seed": "青竹林里的无名剑谱",
        "opening": "我在深山古寺避雨时随手扶正了一尊落灰的石狐像，石座下竟咔哒一声弹出一卷散发着桂花酒香的残破剑谱，扉页上赫然写着我的生辰八字。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_anc_03",
        "genre": "古风奇谈",
        "title_seed": "画屏中走出的提灯美人",
        "opening": "新买回来的前朝仕女屏风在三更天轻轻晃动，画中原本低眉抚琴的绿衣女子忽然抬眼冲我眨了眨眸子，伸手递出了一枚尚带暖意的玉佩。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_anc_04",
        "genre": "古风奇谈",
        "title_seed": "秦淮夜渡的纸船客栈",
        "opening": "秦淮河起雾那晚，我误登了一艘船身绘满金鲤的画舫，船家收的既不是碎银也不是铜钱，而是每位登船客最舍不得忘却的一段旧日记忆。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_anc_05",
        "genre": "古风奇谈",
        "title_seed": "山神庙前的半壶桃花酿",
        "opening": "寒夜借宿破败山神庙，我刚把温好的半壶桃花酿放在神案上敬酒，梁上便飘落一片带雪的红衣衣角，轻笑道：「这酒酿得不错，分我一半如何？」",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "sr_anc_06",
        "genre": "古风奇谈",
        "title_seed": "落榜书生与会写诗的乌鸦",
        "opening": "落榜归乡途中我囊中羞涩，却在古驿道边救下一只翅膀受伤的玄羽乌鸦，谁料它喝完一碗清水后竟叼起我的毛笔，在墙上题出了一首惊动京城的绝句。",
        "builtin": True,
        "enabled": True,
    },
)


class StoryRelayGame(BaseChatGame):
    """Chat-native One-Sentence Story Relay with climax hints & full story archive."""

    descriptor = ChatGameDescriptor(
        game_id="story_relay",
        name="一句故事接龙",
        tagline="一人一句轮流续写怪诞微小说，最后两句冲刺神反转并归档全文",
        description=(
            "纯聊天一人一句共创故事接龙。内置 6 大热门题材与 36 个高氛围感开篇钩子，"
            "支持自定义句数、自然聊天轮流接力、最后 2 句自动触发高潮反转提示，"
            "完结后自动装订归档「怪诞小故事全文」并支持历史回顾，同时支持私聊定向自定义题材与开篇。"
        ),
        category="creative_story",
        icon="book-open",
        tool_name="game_companion_chat_game",
        commands=("/game 故事", "/game 故事接龙", "/game 一句故事"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        default_target_length: int = _DEFAULT_TARGET_LENGTH,
        story_ttl_seconds: int = _DEFAULT_STORY_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.default_target_length = _clamp_target_length(
            default_target_length, _DEFAULT_TARGET_LENGTH
        )
        self.story_ttl_seconds = max(600, int(story_ttl_seconds))

        self._builtin_opener_ids: set[str] = {item["id"] for item in BUILTIN_STORY_OPENERS}
        self._custom_items: dict[str, dict[str, Any]] = {}
        self._active_stories: dict[str, dict[str, Any]] = {}
        # conv_key -> list[archived_story_dict] (newest last or newest first — we keep newest first!)
        self._archives: dict[str, list[dict[str, Any]]] = {}
        self._stats: dict[str, int] = {
            "total_started": 0,
            "total_completed": 0,
            "total_sentences": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "default_target_length" in settings:
                try:
                    self.default_target_length = _clamp_target_length(
                        settings["default_target_length"], self.default_target_length
                    )
                except ValueError:
                    pass
            if "story_ttl_seconds" in settings:
                try:
                    self.story_ttl_seconds = max(600, int(settings["story_ttl_seconds"]))
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Admin custom genre / opener CRUD & strict private_targets visibility
    # ------------------------------------------------------------------

    def _validate_custom_item(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义故事开篇/题材必须是对象。")  # noqa: TRY004
        genre_raw = _clean(raw.get("genre") or raw.get("category"), 24)
        if not genre_raw:
            raise ValueError("题材名称（genre）不能为空（1-24 字）。")
        # Map built-in alias to canonical built-in name if it matches one
        canonical_genre = _GENRE_ALIAS_MAP.get(genre_raw.lower(), genre_raw)
        opening = _clean(raw.get("opening") or raw.get("prompt") or raw.get("text"), 240)
        if len(opening) < 4:
            raise ValueError("开篇句子（opening）至少需要 4 个字符。")
        title_seed = _clean(raw.get("title_seed") or raw.get("title"), 32) or f"{canonical_genre}奇闻"
        default_badge = (
            _GENRE_BY_NAME[canonical_genre]["badge"]
            if canonical_genre in _GENRE_BY_NAME
            else f"✨ {canonical_genre}"
        )
        badge = _clean(raw.get("badge"), 28) or default_badge
        description = _clean(raw.get("description"), 120)
        raw_id = _clean(raw.get("id") or raw.get("item_id"), 48)
        item_id = raw_id or f"sr_custom_{secrets.token_hex(4)}"
        if item_id in self._builtin_opener_ids:
            raise ValueError(f"自定义开篇 ID「{item_id}」与内置开篇冲突，请更换 ID。")
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        return {
            "id": item_id,
            "genre": canonical_genre,
            "badge": badge,
            "title_seed": title_seed,
            "opening": opening,
            "description": description,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_item(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Create or update a custom story genre/opener scoped by ``private_targets``."""
        item = self._validate_custom_item(payload)
        iid = item["id"]
        with self._lock:
            if iid not in self._custom_items and len(self._custom_items) >= _MAX_CUSTOM_ITEMS:
                raise ValueError(f"自定义故事开篇数量已达上限（{_MAX_CUSTOM_ITEMS} 条）。")
            self._custom_items[iid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_item(self, item_id: str) -> bool:
        iid = str(item_id or "").strip()
        with self._lock:
            if iid not in self._custom_items:
                raise ValueError(f"找不到自定义故事开篇：{iid}")
            del self._custom_items[iid]
            self._save_locked()
            return True

    def visible_openers(
        self, conv: ChatConversation | None = None, *, genre: str = ""
    ) -> list[dict[str, Any]]:
        """Return all story openers visible in ``conv`` (built-in + visible custom items)."""
        genre_query = _clean(genre, 32)
        mapped_genre = _GENRE_ALIAS_MAP.get(genre_query.lower(), genre_query) if genre_query else ""
        with self._lock:
            out: list[dict[str, Any]] = []
            for entry in BUILTIN_STORY_OPENERS:
                if mapped_genre and entry["genre"] != mapped_genre:
                    continue
                copied = deepcopy(entry)
                copied["badge"] = _GENRE_BY_NAME[entry["genre"]]["badge"]
                copied["private_targets"] = []
                out.append(copied)
            for item in self._custom_items.values():
                if item.get("enabled", True) is False:
                    continue
                if not is_target_visible(item.get("private_targets"), conv):
                    continue
                if mapped_genre and item["genre"] != mapped_genre:
                    continue
                out.append(deepcopy(item))
            return out

    def visible_genres(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        """Return all genres visible in ``conv`` (6 built-in + visible custom genres)."""
        openers = self.visible_openers(conv)
        counts: dict[str, int] = {}
        custom_meta: dict[str, dict[str, Any]] = {}
        for op in openers:
            g = op["genre"]
            counts[g] = counts.get(g, 0) + 1
            if g not in _GENRE_BY_NAME and g not in custom_meta:
                custom_meta[g] = {
                    "key": g,
                    "name": g,
                    "badge": op.get("badge") or f"✨ {g}",
                    "description": op.get("description") or f"自定义故事题材「{g}」。",
                    "builtin": False,
                }
        genres: list[dict[str, Any]] = []
        for g in BUILTIN_GENRES:
            genres.append(
                {
                    "key": g["key"],
                    "name": g["name"],
                    "badge": g["badge"],
                    "description": g["description"],
                    "opener_count": counts.get(g["name"], 0),
                    "builtin": True,
                }
            )
        for gname, meta in custom_meta.items():
            genres.append(
                {
                    **meta,
                    "opener_count": counts.get(gname, 0),
                }
            )
        return genres

    # ------------------------------------------------------------------
    # Core story lifecycle
    # ------------------------------------------------------------------

    def start_story(
        self,
        conv: ChatConversation,
        *,
        genre: str = "",
        opener_id: str = "",
        custom_opening: str = "",
        title: str = "",
        target_length: int | None = None,
        starter: str = "system",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a new One-Sentence Story Relay in ``conv``."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        ts = float(time.time() if now is None else now)
        tlen = _clamp_target_length(target_length, self.default_target_length)
        req_opener_id = _clean(opener_id, 48)
        req_genre = _clean(genre, 32)
        req_custom_opening = _clean(custom_opening, 240)
        req_title = _clean(title, 40)

        with self._lock:
            self._prune_expired_locked(ts)
            all_visible = self.visible_openers(conv)
            chosen_opener: dict[str, Any] | None = None

            if req_opener_id:
                for op in all_visible:
                    if op["id"] == req_opener_id:
                        chosen_opener = op
                        break
                if chosen_opener is None:
                    raise ValueError(f"找不到当前会话可用的开篇 ID：{req_opener_id}")
            elif req_custom_opening:
                if len(req_custom_opening) < 4:
                    raise ValueError("自定义故事开头至少需要 4 个字符。")
                resolved_genre = "悬疑探案"
                resolved_badge = _GENRE_BY_NAME[resolved_genre]["badge"]
                if req_genre:
                    mapped = _GENRE_ALIAS_MAP.get(req_genre.lower(), req_genre)
                    visible_genre_names = {g["name"] for g in self.visible_genres(conv)}
                    if mapped in visible_genre_names:
                        resolved_genre = mapped
                        resolved_badge = (
                            _GENRE_BY_NAME[mapped]["badge"]
                            if mapped in _GENRE_BY_NAME
                            else next(
                                (g["badge"] for g in self.visible_genres(conv) if g["name"] == mapped),
                                f"✨ {mapped}",
                            )
                        )
                    else:
                        # Prevent probing hidden private custom genre names
                        hidden_custom_genres = {
                            item["genre"]
                            for item in self._custom_items.values()
                            if not is_target_visible(item.get("private_targets"), conv)
                        }
                        if mapped in hidden_custom_genres:
                            raise ValueError(f"当前会话没有可用的故事题材「{req_genre}」。")
                        resolved_genre = mapped
                        resolved_badge = f"✨ {mapped}"
                chosen_opener = {
                    "id": "adhoc",
                    "genre": resolved_genre,
                    "badge": resolved_badge,
                    "title_seed": req_title or f"{resolved_genre}奇遇",
                    "opening": req_custom_opening,
                }
            else:
                if req_genre:
                    mapped = _GENRE_ALIAS_MAP.get(req_genre.lower(), req_genre)
                    pool = [op for op in all_visible if op["genre"] == mapped]
                    if not pool:
                        # Try substring match ONLY across visible genres
                        pool = [op for op in all_visible if req_genre in op["genre"]]
                    if not pool:
                        avail = " / ".join(g["name"] for g in self.visible_genres(conv))
                        raise ValueError(
                            f"当前会话找不到故事题材「{req_genre}」（可选：{avail}）。"
                        )
                    chosen_opener = self._rng.choice(pool)
                else:
                    if not all_visible:
                        raise ValueError("当前会话没有可用的故事开篇池。")
                    chosen_opener = self._rng.choice(all_visible)

            norm_starter = str(starter or "system").strip().lower()
            if norm_starter == "user":
                opening_speaker = "user"
                opening_author = conv.sender_name or "旅人"
                opening_author_id = conv.sender_id or "user"
                expected_speaker: SpeakerKind = "bot"
                contributors = [opening_author]
            elif norm_starter == "bot":
                opening_speaker = "bot"
                opening_author = "Bot"
                opening_author_id = "bot"
                expected_speaker = "user"
                contributors = ["Bot"]
            else:
                opening_speaker = "system"
                opening_author = "开篇旁白"
                opening_author_id = "system"
                expected_speaker = "user"
                contributors = []

            conv_key = conv.canonical_key
            story_id = f"story-{secrets.token_hex(4)}"
            opening_text = _ensure_terminal_punct(chosen_opener["opening"])
            story: dict[str, Any] = {
                "story_id": story_id,
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "genre": chosen_opener["genre"],
                "genre_badge": chosen_opener.get("badge") or f"✨ {chosen_opener['genre']}",
                "opener_id": chosen_opener["id"],
                "title": req_title,
                "title_seed": chosen_opener.get("title_seed") or f"{chosen_opener['genre']}怪谈",
                "target_length": tlen,
                "status": "active",
                "expected_speaker": expected_speaker,
                "contributors": contributors,
                "lines": [
                    {
                        "turn": 1,
                        "speaker": opening_speaker,
                        "author_name": opening_author,
                        "author_id": opening_author_id,
                        "text": opening_text,
                        "created_at": round(ts, 3),
                    }
                ],
                "created_at": round(ts, 3),
                "updated_at": round(ts, 3),
                "expires_at": round(ts + self.story_ttl_seconds, 3),
                "completed_at": 0.0,
            }
            self._active_stories[conv_key] = story
            self._stats["total_started"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            remaining = max(0, tlen - 1)
            return {
                "ok": True,
                "event": "started",
                "story": deepcopy(story),
                "turn_count": 1,
                "target_length": tlen,
                "remaining": remaining,
                "is_climax_phase": 1 <= remaining <= 2,
                "summary": self.format_active_story_text(story),
                "narration_hint": (
                    f"已开启【{story['genre_badge']}】一句故事接龙（共 {tlen} 句，第 1 句已起笔），"
                    "请用生动有趣的一句话陪对方把故事推进下去！"
                ),
            }

    def add_sentence(
        self,
        conv: ChatConversation,
        text: str,
        *,
        speaker: str = "user",
        author_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Append one narrative sentence to the active story; auto-archive on target length."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_speaker: SpeakerKind = "bot" if str(speaker or "").strip().lower() == "bot" else "user"
        cleaned = _clean(text, 240)
        if len(cleaned) < 2:
            return {
                "ok": False,
                "accepted": False,
                "error_code": "too_short",
                "message": "故事接龙的每一句至少需要 2 个字哦，再多写一点画面感吧！",
            }
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            story = self._active_stories.get(conv_key)
            if story is None or story.get("status") != "active":
                raise ValueError("当前会话没有进行中的故事接龙，发 `/game 故事` 开一篇吧！")

            formatted_line = _ensure_terminal_punct(cleaned)
            lines = story["lines"]
            if lines and lines[-1]["text"] == formatted_line:
                return {
                    "ok": False,
                    "accepted": False,
                    "error_code": "duplicate_line",
                    "message": "这一句和上一句完全一样啦，换个新推进吧！",
                    "story": deepcopy(story),
                }

            display_author = (
                _clean(author_name, 32)
                or ("Bot" if norm_speaker == "bot" else (conv.sender_name or "旅人"))
            )
            turn_num = len(lines) + 1
            entry = {
                "turn": turn_num,
                "speaker": norm_speaker,
                "author_name": display_author,
                "author_id": "bot" if norm_speaker == "bot" else (conv.sender_id or "user"),
                "text": formatted_line,
                "created_at": round(ts, 3),
            }
            lines.append(entry)
            if display_author not in story["contributors"]:
                story["contributors"].append(display_author)

            target_length = int(story["target_length"])
            remaining = max(0, target_length - turn_num)
            story["expected_speaker"] = "bot" if norm_speaker == "user" else "user"
            story["updated_at"] = round(ts, 3)
            story["expires_at"] = round(ts + self.story_ttl_seconds, 3)
            self._stats["total_sentences"] += 1

            if turn_num >= target_length:
                return self._complete_and_archive_locked(conv, story, ts=ts)

            self._save_locked()
            climax_note = ""
            if remaining == 2:
                climax_note = "（⚡ 倒数第 2 句！准备制造神反转或高潮冲突！）"
            elif remaining == 1:
                climax_note = "（🎬 仅剩最后 1 句！准备大结局精彩收束！）"

            summary = (
                f"✍️ 第 {turn_num}/{target_length} 句（{display_author}）：{formatted_line}"
                + (f"\n{climax_note}" if climax_note else f"（还剩 {remaining} 句）")
            )
            return {
                "ok": True,
                "accepted": True,
                "completed": False,
                "event": "sentence_added",
                "entry": deepcopy(entry),
                "turn_count": turn_num,
                "target_length": target_length,
                "remaining": remaining,
                "is_climax_phase": 1 <= remaining <= 2,
                "story": deepcopy(story),
                "summary": summary,
                "narration_hint": (
                    f"现在是第 {turn_num}/{target_length} 句，还剩 {remaining} 句。"
                    + (
                        "已经进入最后两句高潮收束阶段，请制造惊艳反转或圆满大结局！"
                        if remaining <= 2
                        else "请紧扣上文自然续写精彩的一句话！"
                    )
                ),
            }

    def finish_story(
        self,
        conv: ChatConversation,
        *,
        title: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Manually finish and archive the active story early (requires >= 2 lines)."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            story = self._active_stories.get(conv.canonical_key)
            if story is None or story.get("status") != "active":
                raise ValueError("当前会话没有进行中的故事接龙。")
            if len(story.get("lines") or []) < 2:
                raise ValueError("目前只有开篇 1 句，至少续写 1 句后再完结归档吧！")
            if title:
                story["title"] = _clean(title, 40)
            return self._complete_and_archive_locked(conv, story, ts=ts)

    def _complete_and_archive_locked(
        self,
        conv: ChatConversation,
        story: dict[str, Any],
        *,
        ts: float,
    ) -> dict[str, Any]:
        conv_key = conv.canonical_key
        story["status"] = "completed"
        story["completed_at"] = round(ts, 3)
        story["updated_at"] = round(ts, 3)
        if not str(story.get("title") or "").strip():
            story["title"] = self._generate_title(story)

        full_narrative = "".join(line["text"] for line in story["lines"])
        formatted_story = self.format_completed_story_text(story)

        archive_record: dict[str, Any] = {
            "story_id": story["story_id"],
            "conversation_key": conv_key,
            "conversation_label": story.get("conversation_label", conv.display_label),
            "title": story["title"],
            "genre": story["genre"],
            "genre_badge": story["genre_badge"],
            "turn_count": len(story["lines"]),
            "target_length": int(story["target_length"]),
            "contributors": list(story["contributors"]),
            "lines": deepcopy(story["lines"]),
            "full_narrative": full_narrative,
            "formatted_story": formatted_story,
            "created_at": story["created_at"],
            "completed_at": story["completed_at"],
        }

        bucket = self._archives.setdefault(conv_key, [])
        bucket.insert(0, archive_record)
        if len(bucket) > _MAX_ARCHIVES_PER_CONV:
            del bucket[_MAX_ARCHIVES_PER_CONV:]

        self._active_stories.pop(conv_key, None)
        self._stats["total_completed"] += 1
        self._enforce_caps_locked()
        self._save_locked()

        return {
            "ok": True,
            "accepted": True,
            "completed": True,
            "event": "completed",
            "turn_count": archive_record["turn_count"],
            "target_length": archive_record["target_length"],
            "remaining": 0,
            "is_climax_phase": False,
            "archive": deepcopy(archive_record),
            "formatted_story": formatted_story,
            "summary": formatted_story,
            "narration_hint": (
                f"故事《{archive_record['title']}》圆满完结并已归档！请用你的人设夸夸这篇刚出炉的怪诞小故事，"
                "自然聊一聊里面最戳人的反转或笑点吧！"
            ),
        }

    @staticmethod
    def _generate_title(story: Mapping[str, Any]) -> str:
        seed = str(story.get("title_seed") or "").strip()
        if seed:
            return seed
        genre = str(story.get("genre") or "怪诞故事")
        return f"{genre} · 即兴怪诞物语"

    def cancel_story(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            existing = self._active_stories.pop(conv_key, None)
            if existing is None:
                return {"cancelled": False, "message": "当前会话没有进行中的故事接龙。"}
            self._save_locked()
            return {
                "cancelled": True,
                "story_id": str(existing.get("story_id") or ""),
                "message": "已取消本篇进行中的故事接龙（历史归档不受影响）。",
            }

    def has_active_round(self, conv_or_key: ChatConversation | str) -> bool:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            st = self._active_stories.get(conv_key)
            if st is None or st.get("status") != "active":
                return False
            return float(st.get("expires_at", 0.0)) > time.time()

    def status(self, conv: ChatConversation, *, now: float | None = None) -> dict[str, Any]:
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            story = self._active_stories.get(conv_key)
            archives = self._archives.get(conv_key) or []
            active_info = None
            if story is not None and story.get("status") == "active":
                turn_count = len(story["lines"])
                remaining = max(0, int(story["target_length"]) - turn_count)
                active_info = {
                    **deepcopy(story),
                    "turn_count": turn_count,
                    "remaining": remaining,
                    "is_climax_phase": 1 <= remaining <= 2,
                }
            return {
                "enabled": self.enabled,
                "has_active_story": active_info is not None,
                "active_story": active_info,
                "archive_count": len(archives),
                "visible_genre_count": len(self.visible_genres(conv)),
                "visible_opener_count": len(self.visible_openers(conv)),
            }

    # ------------------------------------------------------------------
    # Archive / History Replay Viewer
    # ------------------------------------------------------------------

    def list_archives(
        self, conv: ChatConversation, *, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Return archived completed stories strictly for ``conv`` (newest first)."""
        with self._lock:
            bucket = self._archives.get(conv.canonical_key) or []
            cap = max(1, min(limit, _MAX_ARCHIVES_PER_CONV))
            return [
                {
                    "index": idx,
                    "story_id": item["story_id"],
                    "title": item["title"],
                    "genre": item["genre"],
                    "genre_badge": item["genre_badge"],
                    "turn_count": item["turn_count"],
                    "contributors": list(item.get("contributors") or []),
                    "completed_at": item.get("completed_at", 0.0),
                    "preview": str(item.get("full_narrative") or "")[:60],
                }
                for idx, item in enumerate(bucket[:cap], start=1)
            ]

    def get_archive(
        self, conv: ChatConversation, story_ref: str | int = 1
    ) -> dict[str, Any]:
        """Fetch one archived story for ``conv`` by 1-based index or ``story_id``."""
        with self._lock:
            bucket = self._archives.get(conv.canonical_key) or []
            if not bucket:
                raise ValueError("当前会话还没有已完结归档的小故事，先一起写一篇吧！")
            if isinstance(story_ref, int):
                if 1 <= story_ref <= len(bucket):
                    return deepcopy(bucket[story_ref - 1])
                raise ValueError(f"归档编号超出范围（当前共有 {len(bucket)} 篇）。")
            ref_str = str(story_ref or "1").strip()
            if ref_str.isdigit():
                idx = int(ref_str)
                if 1 <= idx <= len(bucket):
                    return deepcopy(bucket[idx - 1])
                raise ValueError(f"归档编号超出范围（当前共有 {len(bucket)} 篇）。")
            for item in bucket:
                if item["story_id"] == ref_str:
                    return deepcopy(item)
            raise ValueError(f"当前会话中找不到编号为「{ref_str}」的归档故事。")

    # ------------------------------------------------------------------
    # LLM Context Hint & Natural Chat Hooks
    # ------------------------------------------------------------------

    def build_context_hint(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> str:
        """Build a coherent, climax-aware prompt hint for the active story relay."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return ""
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            story = self._active_stories.get(conv.canonical_key)
            if story is None or story.get("status") != "active":
                return ""

            lines = story["lines"]
            turn_count = len(lines)
            target_length = int(story["target_length"])
            remaining = max(0, target_length - turn_count)
            turn_note = (
                "现在轮到你续写下一句"
                if story.get("expected_speaker") == "bot"
                else "等待对方续写下一句"
            )
            story_block = "\n".join(
                f"{ln['turn']}. [{ln['author_name']}] {ln['text']}" for ln in lines
            )
            if remaining == 1:
                pacing_hint = (
                    "【🎬 最后 1 句·大结局高潮收束！】这是整篇故事的收官之句，"
                    "请用一个意想不到又严丝合缝的反转、点题金句或温暖/离谱余韵为全篇画上漂亮句号！"
                )
            elif remaining == 2:
                pacing_hint = (
                    "【⚡ 倒数第 2 句·高潮反转蓄力！】距离完结只剩最后 2 句，"
                    "请立刻抛出关键反转、揭晓伏笔或把戏剧张力拉满，方便下一句完成完美大结局！"
                )
            else:
                pacing_hint = (
                    "请紧贴当前题材氛围与前文细节，用生动有画面感的一句话自然推进剧情（严禁一次写完多段抢戏）。"
                )

            return "\n".join(
                [
                    "<game_companion_active_story_relay>",
                    f"【系统状态·一句故事接龙进行中】题材：{story['genre_badge']}｜进度：第 {turn_count}/{target_length} 句（还剩 {remaining} 句）｜{turn_note}",
                    f"当前共创进度：\n{story_block}",
                    pacing_hint,
                    (
                        "操作方式：你可以调用 game_companion_chat_game(game=\"story_relay\", action=\"add\", text=\"你续写的一句话\")，"
                        "或直接在回复中自然续写一句话（系统会自动录入并统计进度）。"
                    ),
                    "</game_companion_active_story_relay>",
                ]
            )

    def on_user_message(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> dict[str, Any] | None:
        """Passively record the user's natural chat sentence during an active story relay."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return None
        raw = str(text or "").strip()
        if not raw or raw[0] in {"/", "／", "!", "！"}:
            return None
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            story = self._active_stories.get(conv.canonical_key)
            if story is None or story.get("status") != "active":
                return None
            line_count = len(story.get("lines") or [])

        compact = _clean(raw, 240)
        if compact in _CANCEL_PHRASES:
            res = self.cancel_story(conv)
            res["handled"] = True
            res["event"] = "cancelled"
            res["summary"] = res["message"]
            return res
        if compact in _FINISH_PHRASES:
            if line_count >= 2:
                res = self.finish_story(conv, now=ts)
                res["handled"] = True
                return res
            res = self.cancel_story(conv)
            res["handled"] = True
            res["event"] = "cancelled"
            res["summary"] = res["message"]
            return res

        if _USER_STORY_PREFIX_RE.match(compact):
            body = _USER_STORY_PREFIX_RE.sub("", compact).strip()
            if len(_EFFECTIVE_STRIP_RE.sub("", body)) < 2:
                return None
            res = self.add_sentence(conv, body, speaker="user", now=ts)
            res["handled"] = True
            return res

        if _is_trivial_backchannel(compact):
            return None
        res = self.add_sentence(conv, compact, speaker="user", now=ts)
        res["handled"] = True
        return res

    def on_bot_reply(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> dict[str, Any] | None:
        """Auto-track Bot's natural 1-sentence continuation when it is Bot's turn."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return None
        raw = str(text or "").strip()
        if not raw:
            return None
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            story = self._active_stories.get(conv.canonical_key)
            if story is None or story.get("status") != "active":
                return None
            # Only auto-track when Bot hasn't already submitted via tool this turn
            if story.get("expected_speaker") != "bot":
                return None

        # Extract the cleanest narrative line from Bot's reply
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        chosen = ""
        for ln in lines:
            if ln.startswith(("📖", "🏷️", "✍️", "——")):
                continue
            stripped = _BOT_LINE_PREFIX_RE.sub("", ln).strip()
            if len(stripped) >= 4:
                chosen = stripped
                break
        if not chosen:
            chosen = _BOT_LINE_PREFIX_RE.sub("", _clean(raw, 240)).strip()
        if len(chosen) < 2:
            return None

        res = self.add_sentence(conv, chosen, speaker="bot", now=ts)
        res["handled"] = True
        return res

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        norm_speaker = str(speaker or "").strip().lower()
        if norm_speaker == "user":
            res = self.on_user_message(conv, text, now=now)
        elif norm_speaker == "bot":
            res = self.on_bot_reply(conv, text, now=now)
        else:
            return []
        if not res:
            return []
        return [
            {
                "game_id": self.descriptor.game_id,
                "event": str(res.get("event") or "updated"),
                "ok": bool(res.get("ok", True)),
                "completed": bool(res.get("completed")),
                "summary": str(res.get("summary") or res.get("message") or ""),
                "data": res,
            }
        ]

    # ------------------------------------------------------------------
    # Plain-text formatters
    # ------------------------------------------------------------------

    @staticmethod
    def format_active_story_text(story: Mapping[str, Any]) -> str:
        lines = story.get("lines") or []
        tlen = int(story.get("target_length", _DEFAULT_TARGET_LENGTH))
        turn_count = len(lines)
        remaining = max(0, tlen - turn_count)
        body = "\n".join(
            f"{ln['turn']}. {ln['text']}（{ln['author_name']}）" for ln in lines
        )
        return "\n".join(
            [
                f"📖 一句故事接龙 · {story.get('genre_badge', story.get('genre', ''))}",
                f"• 进度：第 {turn_count}/{tlen} 句（还剩 {remaining} 句）",
                body,
                "• 直接发送下一句话即可接龙！发「结束故事」可提前完结归档。",
            ]
        )

    @staticmethod
    def format_completed_story_text(story: Mapping[str, Any]) -> str:
        title = str(story.get("title") or "即兴怪诞物语")
        badge = str(story.get("genre_badge") or story.get("genre") or "✨ 怪诞奇谈")
        lines = story.get("lines") or []
        contributors = list(story.get("contributors") or [])
        contrib_str = " × ".join(contributors) if contributors else "匿名共创者"
        narrative = "".join(str(ln.get("text") or "") for ln in lines)
        return "\n".join(
            [
                f"📖【怪诞小故事全文】《{title}》",
                f"🏷️ 题材：{badge} ｜ ✍️ 共创：{contrib_str} ｜ 共 {len(lines)} 句",
                "————————————",
                narrative,
                "————————————",
                f"🗂️ 已永久归档（编号：{story.get('story_id', '')}）｜发 `/game 故事 回顾` 可随时重温！",
            ]
        )

    @staticmethod
    def format_archive_list_text(archives: list[Mapping[str, Any]]) -> str:
        if not archives:
            return "🗂️ 当前会话还没有已归档的怪诞小故事，发 `/game 故事` 写第一篇吧！"
        lines = ["🗂️ 本会话「怪诞小故事」归档书架："]
        for item in archives:
            lines.append(
                f"{item['index']}. 《{item['title']}》[{item['genre_badge']}]（{item['turn_count']}句 · {item['story_id']}）"
            )
        lines.append("发 `/game 故事 回顾 1` 查看最新一篇全文！")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Command & Tool dispatch
    # ------------------------------------------------------------------

    def handle_command(
        self, conv: ChatConversation, args: str = "", *, now: float | None = None
    ) -> str:
        """Handle slash commands like ``/game 故事 [题材] [句数] | 归档 | 回顾 | 完结 | 取消``."""
        try:
            return self._dispatch_command(conv, args, now=now)
        except (ValueError, PermissionError) as exc:
            return f"⚠️ {exc}"

    def _dispatch_command(
        self, conv: ChatConversation, args: str = "", *, now: float | None = None
    ) -> str:
        raw = _clean(args, 240)
        tokens = raw.split() if raw else []
        head = tokens[0].lower() if tokens else ""

        if head in {"题材", "列表", "genres", "list"}:
            genres = self.visible_genres(conv)
            desc = "\n".join(
                f"• {g['badge']}（{g['opener_count']} 个开篇）— {g['description']}"
                for g in genres
            )
            return f"📚 当前可选故事题材：\n{desc}\n发送 `/game 故事 <题材名> [句数]` 开写！"

        if head in {"状态", "status", "进度"}:
            st = self.status(conv, now=now)
            if not st["has_active_story"] or not st["active_story"]:
                return (
                    f"当前没有进行中的故事接龙（已有 {st['archive_count']} 篇归档）。"
                    "发 `/game 故事` 开启新篇章！"
                )
            return self.format_active_story_text(st["active_story"])

        if head in {"归档", "历史", "书架", "archive", "archives", "history"}:
            return self.format_archive_list_text(self.list_archives(conv))

        if head in {"回顾", "重温", "查看", "replay", "view"}:
            ref = tokens[1] if len(tokens) >= 2 else "1"
            arc = self.get_archive(conv, ref)
            return str(arc.get("formatted_story") or self.format_completed_story_text(arc))

        if head in {"完结", "收尾", "finish", "end"}:
            title_arg = " ".join(tokens[1:]).strip()
            res = self.finish_story(conv, title=title_arg, now=now)
            return str(res["summary"])

        if head in {"取消", "cancel", "放弃"}:
            return str(self.cancel_story(conv)["message"])

        if head in {"续写", "接", "add", "continue"}:
            body = " ".join(tokens[1:]).strip()
            res = self.add_sentence(conv, body, speaker="user", now=now)
            return str(res.get("summary") or res.get("message") or "")

        if head in {"开始", "start", "新故事", ""}:
            rest = tokens[1:] if head else []
            genre_arg = ""
            tlen_arg: int | None = None
            for tok in rest:
                if tok.isdigit():
                    tlen_arg = int(tok)
                elif not genre_arg:
                    genre_arg = tok
            res = self.start_story(conv, genre=genre_arg, target_length=tlen_arg, now=now)
            return str(res["summary"])

        # Check if head matches a visible genre or digit length -> start a new story
        visible_names = {g["name"] for g in self.visible_genres(conv)}
        mapped_head = _GENRE_ALIAS_MAP.get(head, tokens[0])
        if mapped_head in visible_names or tokens[0].isdigit():
            genre_arg = "" if tokens[0].isdigit() else mapped_head
            tlen_arg = int(tokens[0]) if tokens[0].isdigit() else None
            if len(tokens) >= 2 and tokens[1].isdigit() and tlen_arg is None:
                tlen_arg = int(tokens[1])
            res = self.start_story(conv, genre=genre_arg, target_length=tlen_arg, now=now)
            return str(res["summary"])

        # If a story is active, treat raw text as a sentence contribution
        if self.has_active_round(conv):
            res = self.add_sentence(conv, raw, speaker="user", now=now)
            return str(res.get("summary") or res.get("message") or "")

        # Otherwise treat raw text as a custom opening sentence!
        res = self.start_story(conv, custom_opening=raw, starter="user", now=now)
        return str(res["summary"])

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "status").strip().lower()
        if act in {"start", "new", "open"}:
            return self.start_story(
                conv,
                genre=str(params.get("genre") or ""),
                opener_id=str(params.get("opener_id") or ""),
                custom_opening=str(params.get("custom_opening") or params.get("opening") or ""),
                title=str(params.get("title") or ""),
                target_length=params.get("target_length"),
                starter=str(params.get("starter") or "system"),
            )
        if act in {"add", "contribute", "continue", "submit", "append"}:
            return self.add_sentence(
                conv,
                str(params.get("text") or params.get("sentence") or ""),
                speaker=str(params.get("speaker") or params.get("actor") or "bot"),
                author_name=str(params.get("author_name") or ""),
            )
        if act in {"finish", "complete", "end"}:
            return self.finish_story(conv, title=str(params.get("title") or ""))
        if act in {"cancel", "stop"}:
            return self.cancel_story(conv)
        if act == "status":
            return self.status(conv)
        if act in {"genres", "list_genres", "list_packs"}:
            return {
                "genres": self.visible_genres(conv),
                "opener_count": len(self.visible_openers(conv)),
            }
        if act in {"history", "archives", "list_archives"}:
            limit = int(params.get("limit") or 10)
            return {"archives": self.list_archives(conv, limit=limit)}
        if act in {"replay", "get_archive", "view"}:
            ref = params.get("story_id") or params.get("index") or 1
            return self.get_archive(conv, ref)
        raise ValueError(
            f"不支持的故事接龙操作：{action}"
            "（支持 start / add / finish / cancel / status / genres / history / replay）"
        )

    def handle_tool(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.handle_tool_action(conv, action, params or {})

    # ------------------------------------------------------------------
    # Admin CRUD & overview
    # ------------------------------------------------------------------

    def reset_conversation(
        self, conv_or_key: ChatConversation | str, *, include_archive: bool = True
    ) -> dict[str, Any]:
        """Reset active story (and optionally archives) for one conversation."""
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        if not conv_key:
            raise ValueError("请提供有效的会话键（conversation_key）。")
        with self._lock:
            had_active = self._active_stories.pop(conv_key, None) is not None
            cleared_archives = 0
            if include_archive:
                old_list = self._archives.pop(conv_key, None)
                cleared_archives = len(old_list) if isinstance(old_list, list) else 0
            self._save_locked()
            return {
                "reset": True,
                "conversation_key": conv_key,
                "cleared_active": had_active,
                "cleared_archives": cleared_archives,
                "message": f"已重置会话 {conv_key} 的故事接龙状态。",
            }

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            archived_total = sum(len(v) for v in self._archives.values())
            return {
                **self._stats,
                "active_stories": len(self._active_stories),
                "archived_stories": archived_total,
                "builtin_genres": len(BUILTIN_GENRES),
                "builtin_openers": len(BUILTIN_STORY_OPENERS),
                "custom_items": len(self._custom_items),
            }

    def get_admin_overview(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_stories = [
                {
                    "story_id": st["story_id"],
                    "conversation_key": st["conversation_key"],
                    "conversation_label": st.get("conversation_label", st["conversation_key"]),
                    "genre": st["genre"],
                    "genre_badge": st["genre_badge"],
                    "turn_count": len(st.get("lines") or []),
                    "target_length": int(st.get("target_length", _DEFAULT_TARGET_LENGTH)),
                    "expected_speaker": st.get("expected_speaker", "user"),
                    "contributors": list(st.get("contributors") or []),
                    "updated_at": st.get("updated_at", 0.0),
                }
                for st in sorted(
                    self._active_stories.values(),
                    key=lambda item: float(item.get("updated_at", 0.0)),
                    reverse=True,
                )
            ]
            recent_archives: list[dict[str, Any]] = []
            for bucket in self._archives.values():
                for arc in bucket[:5]:
                    recent_archives.append(
                        {
                            "story_id": arc["story_id"],
                            "conversation_key": arc["conversation_key"],
                            "conversation_label": arc.get("conversation_label", arc["conversation_key"]),
                            "title": arc["title"],
                            "genre": arc["genre"],
                            "genre_badge": arc["genre_badge"],
                            "turn_count": arc["turn_count"],
                            "contributors": list(arc.get("contributors") or []),
                            "completed_at": arc.get("completed_at", 0.0),
                        }
                    )
            recent_archives.sort(
                key=lambda item: float(item.get("completed_at", 0.0)), reverse=True
            )
            return {
                "game_id": self.descriptor.game_id,
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "default_target_length": self.default_target_length,
                },
                "stats": self.summary_stats(),
                "builtin_genres": [deepcopy(g) for g in BUILTIN_GENRES],
                "builtin_openers": [
                    {**deepcopy(o), "private_targets": []} for o in BUILTIN_STORY_OPENERS
                ],
                "custom_items": [deepcopy(item) for item in self._custom_items.values()],
                "active_stories": active_stories,
                "recent_archives": recent_archives[:40],
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.get_admin_overview()

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act in {"overview", "get_overview", "get_admin_overview"}:
            return self.get_admin_overview()
        if act in {"save_custom_item", "save_custom_opener", "save_custom_genre"}:
            item = self.save_custom_item(payload.get("item") or payload)
            return {
                "message": f"自定义故事开篇（{item['genre']}）已保存",
                "item": item,
            }
        if act in {"delete_custom_item", "delete_custom_opener"}:
            iid = str(payload.get("id") or payload.get("item_id") or "").strip()
            self.delete_custom_item(iid)
            return {"message": f"已删除自定义故事开篇 {iid}"}
        if act in {"reset_conversation", "cancel_story"}:
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                conv = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                )
                key = conv.canonical_key
            if act == "cancel_story":
                return self.cancel_story(key)
            include_archive = payload.get("include_archive", True) is not False
            return self.reset_conversation(key, include_archive=include_archive)
        raise ValueError(f"不支持的故事接龙管理操作：{action}")

    # ------------------------------------------------------------------
    # Persistence & pruning
    # ------------------------------------------------------------------

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, st in self._active_stories.items()
            if float(st.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._active_stories[key]

    def _enforce_caps_locked(self) -> None:
        if len(self._active_stories) > _MAX_ACTIVE_STORIES:
            ordered = sorted(
                self._active_stories.items(),
                key=lambda kv: float(kv[1].get("updated_at", 0.0)),
                reverse=True,
            )[:_MAX_ACTIVE_STORIES]
            self._active_stories = dict(ordered)
        if len(self._archives) > _MAX_ARCHIVE_CONVS:
            ordered_arc = sorted(
                self._archives.items(),
                key=lambda kv: float(kv[1][0].get("completed_at", 0.0)) if kv[1] else 0.0,
                reverse=True,
            )[:_MAX_ARCHIVE_CONVS]
            self._archives = dict(ordered_arc)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_items"), dict):
            for iid, entry in raw["custom_items"].items():
                if not isinstance(entry, Mapping):
                    continue
                with suppress(TypeError, ValueError):
                    norm = self._validate_custom_item({**entry, "id": iid})
                    self._custom_items[norm["id"]] = norm
        if isinstance(raw.get("active_stories"), dict):
            now = time.time()
            for key, st in raw["active_stories"].items():
                if isinstance(st, dict) and float(st.get("expires_at", 0.0)) > now:
                    self._active_stories[str(key)] = st
        if isinstance(raw.get("archives"), dict):
            for key, items in raw["archives"].items():
                if isinstance(items, list):
                    self._archives[str(key)] = [
                        dict(a) for a in items[:_MAX_ARCHIVES_PER_CONV] if isinstance(a, dict)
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
                    "custom_items": self._custom_items,
                    "active_stories": self._active_stories,
                    "archives": self._archives,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
