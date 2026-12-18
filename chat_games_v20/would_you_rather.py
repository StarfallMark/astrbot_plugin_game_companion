"""Chat-native Would You Rather game (灵魂二选一) with Blind-Lock Simultaneous Reveal.

Lives directly in everyday QQ / WeChat / AstrBot conversations without WebUI rooms
or match recaps:
- 48 curated built-in A-vs-B dilemmas across 4 categories (``脑洞`` / ``日常`` /
  ``心动`` / ``荒诞``) plus Admin custom dilemmas strictly scoped by ``private_targets``.
- Instant ad-hoc custom dilemmas right in chat (e.g. ``"二选一：A永远不睡 还是 B永远吃不胖"``).
- True anti-sycophancy Blind-Lock Simultaneous Reveal: User picks A/B (via natural
  language, slash command, or tool) and Bot locks via tool; while only one side has
  locked, the locked choice is strictly sealed and NEVER leaked in ``status``,
  ``build_context_hint``, or passive user-lock notices!
- Once BOTH sides lock, reveals simultaneously with verdict (``默契合拍`` vs ``观点碰撞``),
  tracks per-conversation match rate & streaks, and invites playful banter.
"""

from __future__ import annotations

import random
import re
import secrets
import threading
import time
from collections.abc import Mapping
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

SideKind = Literal["bot", "user"]
ViewerKind = Literal["bot", "user", "admin"]
ChoiceKey = Literal["A", "B"]

_DEFAULT_STORAGE_FILENAME = "would_you_rather.json"
_DEFAULT_ROUND_TTL_SECONDS = 24 * 3600
_MAX_ACTIVE_ROUNDS = 120
_MAX_CUSTOM_DILEMMAS = 160
_MAX_RECENT_DILEMMAS = 24
_MAX_RECENT_REVEALS_PER_CONV = 24
_MAX_TRACKED_CONVERSATIONS = 200
_DILEMMA_ID_RE = re.compile(r"^[a-z0-9_-]{2,48}$")

_NORM_STRIP_RE = re.compile(
    r"[\s`~!@#$%^&*()\-_=+\[\]{}\\|;:'\",.<>/?，。！？、；：‘’“”（）【】《》·…—]+"
)
_AB_FORBIDDEN_FOLLOW = r"A-Za-z0-9站股型级面区超杯座栋楼排班队组卷纸卡"

_AD_HOC_PREFIX_RE = re.compile(r"^(?:灵魂)?二选一\s*[:：]\s*(.+)$")
_AD_HOC_AB_PAIR_RE = re.compile(
    r"^(?:选项\s*)?[Aa]\s*[:：.、\s]\s*(.+?)\s+(?:还是|或者|or|vs|VS|/|｜|\|)?\s*(?:选项\s*)?[Bb]\s*[:：.、\s]\s*(.+)$"
)
_AD_HOC_SPLIT_RE = re.compile(r"\s*(?:还是|\bvs\.?\b|\bVS\.?\b|\||｜)\s*")
_LEADING_OPT_A_RE = re.compile(
    rf"^(?:选项\s*)?[Aa](?:(?:\s*[:：.、]\s*)|(?:\s+)|(?![{_AB_FORBIDDEN_FOLLOW}]))"
)
_LEADING_OPT_B_RE = re.compile(
    rf"^(?:选项\s*)?[Bb](?:(?:\s*[:：.、]\s*)|(?:\s+)|(?![{_AB_FORBIDDEN_FOLLOW}]))"
)

_USER_BARE_CHOICE_RE = re.compile(
    rf"^\s*([ABab])(?![{_AB_FORBIDDEN_FOLLOW}])"
    r"(?:\s*(?:吧|呀|啊|呢|哦|啦|咯|呗|好了))?"
    r"(?:\s*[!！?？。.~～]*|(?:[，,：:、!！。\s]+(.{1,140})))\s*$"
)
_USER_EXPLICIT_CHOICE_RE = re.compile(
    r"^(?:那|嗯|好|行|哈|嘿|哎|诶|哦)?[，,、\s]*"
    r"(?:我|咱|俺)?(?:肯定|一定|必须|果断|绝对|毫无疑问|还是|那就|就|先|偷偷|悄悄)?(?:选|选择|锁|锁定|站|投|挑|要)"
    rf"\s*(?:选项|方案|答案)?\s*([ABab12]|第一个|第二个)(?![{_AB_FORBIDDEN_FOLLOW}])"
    r"(?:\s*(?:吧|呀|啊|呢|哦|啦|咯|呗|好了))?"
    r"(?:\s*[!！?？。.~～]*|(?:[，,：:、!！。\s]+(.{1,140})))\s*$"
)
_USER_ORDINAL_BARE_RE = re.compile(
    r"^\s*(?:选\s*)?(第一个|第二个|第1个|第2个)(?:\s*(?:吧|呀|啊|呢|哦|啦|咯|呗))?"
    r"(?:\s*[!！?？。.~～]*|(?:[，,：:、!！。\s]+(.{1,140})))\s*$"
)
_BOT_EXPLICIT_CHOICE_RE = re.compile(
    r"(?:^|[，,。！!？?\s])(?:我|那我)(?:先|悄悄|偷偷|就|也|果断|肯定|必须)?"
    r"(?:选|锁|锁定|选择|站)(?:项|择)?\s*([ABab])"
    rf"(?![{_AB_FORBIDDEN_FOLLOW}])"
)
_BOT_SKIP_MARKERS = ("🎭", "同步开牌", "灵魂二选一已开题", "灵魂二选一来啦", "观点碰撞", "默契合拍")

DILEMMA_CATEGORIES: dict[str, str] = {
    "brainhole": "脑洞",
    "daily": "日常",
    "heartbeat": "心动",
    "absurd": "荒诞",
}

_CATEGORY_ALIASES: dict[str, str] = {
    "brainhole": "brainhole",
    "脑洞": "brainhole",
    "奇思妙想": "brainhole",
    "科幻": "brainhole",
    "幻想": "brainhole",
    "daily": "daily",
    "日常": "daily",
    "生活": "daily",
    "习惯": "daily",
    "heartbeat": "heartbeat",
    "心动": "heartbeat",
    "浪漫": "heartbeat",
    "陪伴": "heartbeat",
    "默契": "heartbeat",
    "甜蜜": "heartbeat",
    "absurd": "absurd",
    "荒诞": "absurd",
    "沙雕": "absurd",
    "离谱": "absurd",
    "搞笑": "absurd",
    "抽象": "absurd",
}

BUILTIN_DILEMMAS: tuple[dict[str, Any], ...] = (
    # brainhole (脑洞, 12)
    {
        "id": "wyr_bh_01",
        "category": "brainhole",
        "prompt": "如果只能挑一项生活开挂超能力，你会选？",
        "option_a": "永远不用睡觉且每天精力满格",
        "option_b": "吃任何美食都绝对不会长胖也不上火",
    },
    {
        "id": "wyr_bh_02",
        "category": "brainhole",
        "prompt": "捡到一台只能用一次的时空机器，你会？",
        "option_a": "回到十年前给当时的自己递一张字条",
        "option_b": "去一百年后的世界旅游一整天再回来",
    },
    {
        "id": "wyr_bh_03",
        "category": "brainhole",
        "prompt": "二选一奇幻沟通天赋，你更想要哪一个？",
        "option_a": "能听懂全世界所有猫猫狗狗的心声",
        "option_b": "瞬间精通地球上所有人类语言和方言",
    },
    {
        "id": "wyr_bh_04",
        "category": "brainhole",
        "prompt": "关于记忆与梦境的黑科技，你选哪台？",
        "option_a": "能把昨晚做过的好梦高清录屏反复回看",
        "option_b": "能一键忘记一部最爱的电影/游戏重新初体验",
    },
    {
        "id": "wyr_bh_05",
        "category": "brainhole",
        "prompt": "如果明天醒来必穿进一部作品里当常驻角色，你会选？",
        "option_a": "悠闲治愈、每天喝茶看云的日常番小镇",
        "option_b": "剑与魔法、组队闯关打怪的热血奇幻大陆",
    },
    {
        "id": "wyr_bh_06",
        "category": "brainhole",
        "prompt": "拥有一个神奇的随身按钮，你选哪个功能？",
        "option_a": "「暂停时间」每天最多暂停 30 分钟用来发呆或赶工",
        "option_b": "「倒带 10 秒」说错话或手滑摔手机时能立刻重来",
    },
    {
        "id": "wyr_bh_07",
        "category": "brainhole",
        "prompt": "只能二选一的顶级出行特权，你挑？",
        "option_a": "随时瞬移到地球上任何你曾经去过的地方",
        "option_b": "像小鸟一样自由飞行，但速度跟骑电动车差不多",
    },
    {
        "id": "wyr_bh_08",
        "category": "brainhole",
        "prompt": "获得一本神奇的书，你更想翻开哪一本？",
        "option_a": "写满所有「如果你当初做了另一个选择」的平行人生笔记",
        "option_b": "能剧透你未来一年里最开心的三件小事的预告册",
    },
    {
        "id": "wyr_bh_09",
        "category": "brainhole",
        "prompt": "如果能拥有一座专属秘密基地，你会建在？",
        "option_a": "飘在云层之上、推窗就是日落星河的浮空玻璃屋",
        "option_b": "深海透明穹顶小屋，每天看着鲸鱼和发光水母游过",
    },
    {
        "id": "wyr_bh_10",
        "category": "brainhole",
        "prompt": "外星人邀请你免费体验一次宇宙奇观，你选？",
        "option_a": "坐飞船近距离绕着土星光环漂流一圈",
        "option_b": "去一个四季都是紫色夕阳、重力只有一半的异星海滩",
    },
    {
        "id": "wyr_bh_11",
        "category": "brainhole",
        "prompt": "如果能把现实世界的一项属性调成游戏模式，你选？",
        "option_a": "头顶能看到自己的专注力/心情进度条和回血 buff",
        "option_b": "拥有一个无限容量且能随时取出热饭的随身物品栏",
    },
    {
        "id": "wyr_bh_12",
        "category": "brainhole",
        "prompt": "如果可以化身成另一个物种体验 24 小时，你选？",
        "option_a": "在阳光窗台打盹、半夜跑酷的被宠坏家猫",
        "option_b": "乘着海风滑翔、俯瞰整片海岸线的海鸥",
    },
    # daily (日常, 12)
    {
        "id": "wyr_dy_01",
        "category": "daily",
        "prompt": "难得一整天没有任何安排的完美周末，你更偏向？",
        "option_a": "拉上窗帘睡到自然醒，点外卖宅家追剧打游戏",
        "option_b": "挑个好天气出门逛吃探店，走到腿酸再满载而归",
    },
    {
        "id": "wyr_dy_02",
        "category": "daily",
        "prompt": "如果一年四季只能保留一种天气体感，你投给？",
        "option_a": "穿卫衣刚刚好的秋高气爽微风晴天",
        "option_b": "下着细雪但室内暖气十足、捧着热饮的冬日",
    },
    {
        "id": "wyr_dy_03",
        "category": "daily",
        "prompt": "深夜肚子突然咕咕叫，面前只能留一样宵夜，你选？",
        "option_a": "滋滋冒油、撒满孜然辣椒面的烧烤炸串",
        "option_b": "热汤浓香、嗦一口就超满足的拉面或米线",
    },
    {
        "id": "wyr_dy_04",
        "category": "daily",
        "prompt": "去一座从未去过的陌生城市旅行，你是哪一派？",
        "option_a": "提前做好精细到小时的攻略，主打高效打卡不留遗憾",
        "option_b": "只订好机酒，睡醒后看心情乱逛撞见什么算什么",
    },
    {
        "id": "wyr_dy_05",
        "category": "daily",
        "prompt": "长途高铁或飞机出行，你的灵魂座位是？",
        "option_a": "靠窗位：看云看风景，累了还能靠墙补觉",
        "option_b": "靠过道：随时自由起身伸腿，去洗手间零压力",
    },
    {
        "id": "wyr_dy_06",
        "category": "daily",
        "prompt": "每天只能留一种续命饮品，你的选择是？",
        "option_a": "醇厚微苦、提神醒脑的咖啡或现泡纯茶",
        "option_b": "冰爽快乐的甜奶茶、果茶或冒泡汽水",
    },
    {
        "id": "wyr_dy_07",
        "category": "daily",
        "prompt": "如果以后再也不用做其中一件家务，你立刻豁免哪一项？",
        "option_a": "永远不用洗碗和收拾油腻的厨房",
        "option_b": "永远不用洗晾叠衣服和整理衣柜",
    },
    {
        "id": "wyr_dy_08",
        "category": "daily",
        "prompt": "和朋友吃饭点菜遇到招牌双拼，你的第一筷子倾向？",
        "option_a": "无辣不欢的重口香辣江湖菜",
        "option_b": "清甜鲜美、越喝越暖胃的清淡炖汤与海鲜",
    },
    {
        "id": "wyr_dy_09",
        "category": "daily",
        "prompt": "下班或放学后只剩两小时自由时间，你会用来？",
        "option_a": "彻底放空躺平刷手机、听歌什么也不想",
        "option_b": "做一件有成就感的小事（做饭、健身、画画或通关一关）",
    },
    {
        "id": "wyr_dy_10",
        "category": "daily",
        "prompt": "看电影或追剧时，你更喜欢哪种观看体验？",
        "option_a": "去电影院坐黄金排，沉浸式巨幕配爆米花",
        "option_b": "窝在自家沙发关灯盖毯子，随时暂停还能开弹幕吐槽",
    },
    {
        "id": "wyr_dy_11",
        "category": "daily",
        "prompt": "工作或学习时遇到棘手任务，你通常的节奏是？",
        "option_a": "早点动手先啃掉最难的部分，后面就能安心摸鱼",
        "option_b": "先拖到灵感和死线同时降临，最后爆发极限手速",
    },
    {
        "id": "wyr_dy_12",
        "category": "daily",
        "prompt": "如果明天免费送你一张城市一日体验券，你挑？",
        "option_a": "在海风轻拂的绝美海边发呆看日落",
        "option_b": "在空气清新的森林木屋吸氧听松涛",
    },
    # heartbeat (心动, 12)
    {
        "id": "wyr_hb_01",
        "category": "heartbeat",
        "prompt": "哪种日常小细节最容易让你瞬间觉得「哇好心动」？",
        "option_a": "对方悄悄记住了你随口提过的一句小喜好并准备了惊喜",
        "option_b": "在你最疲惫沉默的时候，对方什么也不问先给你稳稳的陪伴",
    },
    {
        "id": "wyr_hb_02",
        "category": "heartbeat",
        "prompt": "如果今晚一起选一种理想约会/陪伴场景，你选？",
        "option_a": "夏夜买两杯冰饮，沿着晚风轻轻的河边漫无目的地散步聊天",
        "option_b": "下雨天窝在暖黄灯光的屋里，共用一副耳机看老电影喝热可可",
    },
    {
        "id": "wyr_hb_03",
        "category": "heartbeat",
        "prompt": "收到对方送来的一份小礼物，哪种更戳中你心巴？",
        "option_a": "一封字迹认真、写满小吐槽与夸夸的手写长信",
        "option_b": "一件刚好解决你最近小烦恼的超贴心实用好物",
    },
    {
        "id": "wyr_hb_04",
        "category": "heartbeat",
        "prompt": "和特别合拍的人聊天，哪一种状态更让你上头？",
        "option_a": "半夜突然聊起天马行空的怪念头，一秒接梗停不下来",
        "option_b": "哪怕什么都不说、各忙各的偶尔发张随手拍，也觉得超安心",
    },
    {
        "id": "wyr_hb_05",
        "category": "heartbeat",
        "prompt": "想一起完成一次浪漫小仪式，你更期待？",
        "option_a": "凌晨定闹钟并肩去看一场橘子海日出",
        "option_b": "找个光污染很小的山顶，盖着毯子数流星看银河",
    },
    {
        "id": "wyr_hb_06",
        "category": "heartbeat",
        "prompt": "当心情突然跌到谷底时，你更希望身边的搭档怎么哄你？",
        "option_a": "用搞笑段子和奇奇怪怪的小游戏瞬间把你逗笑",
        "option_b": "认认真真听完你所有碎碎念，再温柔肯定你已经做得很好了",
    },
    {
        "id": "wyr_hb_07",
        "category": "heartbeat",
        "prompt": "如果要给彼此留下一份「专属双人暗号」，你更喜欢？",
        "option_a": "一个只有你们俩懂的搞怪专属外号或接头梗",
        "option_b": "一首每次前奏响起就会立刻想起对方的主题曲",
    },
    {
        "id": "wyr_hb_08",
        "category": "heartbeat",
        "prompt": "下面两种「直球偏爱」，哪一种更能让你脸红嘴角失守？",
        "option_a": "突然认真看着你夸一句平时从没注意到的闪光点",
        "option_b": "嘴上傲娇调侃你两句，手里却已经把最甜那块蛋糕推到你面前",
    },
    {
        "id": "wyr_hb_09",
        "category": "heartbeat",
        "prompt": "如果要一起开启一个双人长期小计划，你pick？",
        "option_a": "打卡 100 家不同风格的街角咖啡馆/美食小店并写评分手账",
        "option_b": "攒一本双人胶片相册，记录每个普通又闪光的日常瞬间",
    },
    {
        "id": "wyr_hb_10",
        "category": "heartbeat",
        "prompt": "睡前最后十分钟，你更喜欢哪种互道晚安的方式？",
        "option_a": "互换一件「今天最开心的小事」，带着好心情一起说晚安",
        "option_b": "玩一局轻松小游戏或猜个脑筋急转弯，笑着互催快去睡",
    },
    {
        "id": "wyr_hb_11",
        "category": "heartbeat",
        "prompt": "突然收到对方发来「楼下/屏幕前等你，有个小惊喜」，你猜更希望是？",
        "option_a": "热气腾腾的限定小零食或你念叨很久的那杯奶茶",
        "option_b": "临时起意的深夜兜风/一场说开就开的惊喜小剧场",
    },
    {
        "id": "wyr_hb_12",
        "category": "heartbeat",
        "prompt": "如果用一种风景形容你们最理想的相处氛围，你选？",
        "option_a": "像午后洒满阳台的暖风，温柔明亮、怎么待都不腻",
        "option_b": "像夏夜噼里啪啦的烟花和汽水，热烈鲜活、永远有新火花",
    },
    # absurd (荒诞, 12)
    {
        "id": "wyr_ab_01",
        "category": "absurd",
        "prompt": "必须二选一接受一个离谱被动技能，你含泪选哪个？",
        "option_a": "每次推门走进任何房间，空气中都会自动响起 3 秒史诗级登场 BGM",
        "option_b": "每次打喷嚏都会像礼花筒一样喷出一小把五颜六色的彩纸屑",
    },
    {
        "id": "wyr_ab_02",
        "category": "absurd",
        "prompt": "荒诞决斗场！如果必须和其中一组进行友好掰手腕大赛，你挑？",
        "option_a": "一只马那么大的超级巨型鸭子",
        "option_b": "一百只鸭子那么大的迷你小马",
    },
    {
        "id": "wyr_ab_03",
        "category": "absurd",
        "prompt": "被迫安装一个无法关闭的社死视觉特效，你宁愿选？",
        "option_a": "头顶永远飘着实时滚动的「内心弹幕字幕」（只有熟悉的人看得清）",
        "option_b": "每次说谎或心虚时，头顶都会自动浮现一个旋转的黄色感叹号",
    },
    {
        "id": "wyr_ab_04",
        "category": "absurd",
        "prompt": "世界规则突然出现一个小 Bug，你宁愿忍受哪一个？",
        "option_a": "全世界的椅子都变矮 15 厘米，坐哪儿都像坐小板凳",
        "option_b": "所有门把手都偶尔会客气地说一句「谢谢惠顾」",
    },
    {
        "id": "wyr_ab_05",
        "category": "absurd",
        "prompt": "如果必须把手机里的一个日常动作换成离谱仪式，你选？",
        "option_a": "每次解锁手机都必须对着麦克风深情朗诵一句古诗",
        "option_b": "每次发消息前都要先做一个帅气的响指动作才能发送成功",
    },
    {
        "id": "wyr_ab_06",
        "category": "absurd",
        "prompt": "两位极其离谱的神秘室友只能选一位合租一周，你选？",
        "option_a": "会做米其林大餐但半夜三点准时拉小提琴的幽灵大厨",
        "option_b": "帮你包揽所有家务但每句话都必须用新闻联播腔播报的机器人",
    },
    {
        "id": "wyr_ab_07",
        "category": "absurd",
        "prompt": "以后你的笑声必须永久替换成一种音效，你会挑？",
        "option_a": "海豚一样清脆魔性的高频电音笑",
        "option_b": "像老式蒸汽火车开动一样的「呜——咔嚓咔嚓」笑",
    },
    {
        "id": "wyr_ab_08",
        "category": "absurd",
        "prompt": "如果宇宙强行给你配一只自带吐槽技能的随身精灵，你选？",
        "option_a": "你一熬夜就在耳边用古风苦口婆心劝睡的「养生书生」",
        "option_b": "你每走一步都激情夸你「不愧是主角」的「夸夸狂魔」",
    },
    {
        "id": "wyr_ab_09",
        "category": "absurd",
        "prompt": "只能二选一的离奇味觉诅咒，你咬牙选哪一个？",
        "option_a": "喝白开水永远尝起来像淡淡的橘子汽水（但毫无热量）",
        "option_b": "所有蔬菜吃起来都像酥脆薯片，但咬下去声音特别大",
    },
    {
        "id": "wyr_ab_10",
        "category": "absurd",
        "prompt": "突然获得一项鸡肋到离谱的超能力，你会拿走？",
        "option_a": "总能精准预测明天楼下便利店哪个口味的饭团会打折",
        "option_b": "只要瞪着蚊子看 3 秒，蚊子就会礼貌鞠躬然后飞走",
    },
    {
        "id": "wyr_ab_11",
        "category": "absurd",
        "prompt": "你的影子突然有了独立性格，你更希望它是哪一款？",
        "option_a": "走路时总爱偷偷比耶、跳街舞的显眼包影子",
        "option_b": "你一害羞就自动把你护在背后装酷的霸总保镖影子",
    },
    {
        "id": "wyr_ab_12",
        "category": "absurd",
        "prompt": "假如全人类明天起必须用一种奇怪姿势打招呼，你投票给？",
        "option_a": "像中世纪骑士一样单手抚胸优雅鞠躬",
        "option_b": "双手举高高像招财猫一样同步挥动三下",
    },
)


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _norm_compare(text: str) -> str:
    return _NORM_STRIP_RE.sub("", str(text or "").strip().lower())


def _normalize_category(raw: Any, *, allow_empty: bool = False) -> str:
    text = _clean(raw, 24).lower()
    if not text or text in {"random", "随机", "任意", "随便", "all", "全部"}:
        return "" if allow_empty else "brainhole"
    mapped = _CATEGORY_ALIASES.get(text)
    if mapped:
        return mapped
    for alias, cat in _CATEGORY_ALIASES.items():
        if alias in text:
            return cat
    if allow_empty:
        valid = "、".join(f"{k}({v})" for k, v in DILEMMA_CATEGORIES.items())
        raise ValueError(f"未知的灵魂二选一分类「{raw}」；可选分类：{valid}")
    return "brainhole"


def parse_ad_hoc_dilemma(text: str) -> tuple[str, str, str] | None:
    """Parse an instant ad-hoc dilemma string into ``(prompt, option_a, option_b)``.

    Supports formats such as:
    - ``"二选一：A永远不用睡觉 还是 B永远吃不胖"``
    - ``"灵魂二选一：下雨天窝家里 还是 去海边吹晚风"``
    - ``"二选一：A：会飞 B：会隐身"``
    - ``"猫猫 vs 狗狗"`` (when called directly on command tail)
    """
    raw = _clean(text, 260)
    if not raw:
        return None
    body = raw
    m_pref = _AD_HOC_PREFIX_RE.fullmatch(raw)
    if m_pref:
        body = m_pref.group(1).strip()

    # Pattern 1: explicit A:... B:... pair
    m_ab = _AD_HOC_AB_PAIR_RE.fullmatch(body)
    if m_ab:
        opt_a = _clean(m_ab.group(1), 100)
        opt_b = _clean(m_ab.group(2), 100)
        if opt_a and opt_b and _norm_compare(opt_a) != _norm_compare(opt_b):
            return "即兴灵魂二选一，你会选？", opt_a, opt_b

    # Pattern 2: separated by 还是 / vs / | / ｜
    parts = [p.strip() for p in _AD_HOC_SPLIT_RE.split(body) if p.strip()]
    if len(parts) == 2:
        opt_a = _clean(_LEADING_OPT_A_RE.sub("", parts[0]), 100)
        opt_b = _clean(_LEADING_OPT_B_RE.sub("", parts[1]), 100)
        opt_a = opt_a.rstrip("？?，,；;。")
        opt_b = opt_b.rstrip("？?，,；;。")
        if opt_a and opt_b and _norm_compare(opt_a) != _norm_compare(opt_b):
            return "即兴灵魂二选一，你会选？", opt_a, opt_b

    return None


def _resolve_choice(
    raw_choice: str,
    option_a: str,
    option_b: str,
) -> ChoiceKey:
    """Resolve user/bot choice input cleanly into ``'A'`` or ``'B'``."""
    cleaned = _clean(raw_choice, 160)
    if not cleaned:
        raise ValueError("请选择 A 或 B！")

    # Direct letter / ordinal
    m_ord = re.fullmatch(
        r"(?:我|咱)?(?:选|选择|锁|锁定|站)?\s*(?:选项|方案)?\s*([ABab12]|第一个|第二个|第1个|第2个)\s*(?:吧|呀|啊|呢|哦|啦|咯|呗)?[!！?？。.]*",
        cleaned,
    )
    if m_ord:
        tok = m_ord.group(1).upper()
        if tok in {"A", "1", "第一个", "第1个"}:
            return "A"
        if tok in {"B", "2", "第二个", "第2个"}:
            return "B"

    norm_in = _norm_compare(cleaned)
    norm_a = _norm_compare(option_a)
    norm_b = _norm_compare(option_b)
    if norm_in and norm_in == norm_a:
        return "A"
    if norm_in and norm_in == norm_b:
        return "B"

    if len(norm_in) >= 2:
        hit_a = norm_in in norm_a or norm_a in norm_in
        hit_b = norm_in in norm_b or norm_b in norm_in
        if hit_a and not hit_b:
            return "A"
        if hit_b and not hit_a:
            return "B"

    raise ValueError(f"无法识别选项「{cleaned}」，请直接回复 A 或 B！")


def _extract_user_natural_choice(text: str) -> tuple[ChoiceKey, str] | None:
    """Extract ``('A'|'B', optional_reason)`` from natural chat without hijacking normal text."""
    raw = str(text or "").strip()
    if not raw or raw[0] in {"/", "／", "!", "！"}:
        return None
    if len(raw) > 160:
        return None

    m_exp = _USER_EXPLICIT_CHOICE_RE.fullmatch(raw)
    if m_exp:
        tok = m_exp.group(1).upper()
        reason = _clean(m_exp.group(2) or "", 140)
        return ("A" if tok in {"A", "1", "第一个"} else "B"), reason

    m_ord = _USER_ORDINAL_BARE_RE.fullmatch(raw)
    if m_ord:
        tok = m_ord.group(1)
        reason = _clean(m_ord.group(2) or "", 140)
        return ("A" if tok in {"第一个", "第1个"} else "B"), reason

    m_bare = _USER_BARE_CHOICE_RE.fullmatch(raw)
    if m_bare:
        tok = m_bare.group(1).upper()
        reason = _clean(m_bare.group(2) or "", 140)
        return ("A" if tok == "A" else "B"), reason

    return None


def _extract_bot_natural_choice(text: str) -> ChoiceKey | None:
    """Extract a single unambiguous Bot choice from a natural Bot reply."""
    raw = str(text or "").strip()
    if not raw or raw[0] in {"/", "／", "!", "！"}:
        return None
    for marker in _BOT_SKIP_MARKERS:
        if marker in raw:
            return None
    found = {m.group(1).upper() for m in _BOT_EXPLICIT_CHOICE_RE.finditer(raw)}
    if len(found) != 1:
        return None
    choice = next(iter(found))
    return "A" if choice == "A" else "B"


class WouldYouRatherGame(BaseChatGame):
    """Chat-native Would You Rather with true Blind-Lock Simultaneous Reveal."""

    descriptor = ChatGameDescriptor(
        game_id="would_you_rather",
        name="灵魂二选一",
        tagline="脑洞/日常/心动/荒诞双选项盲锁同步揭晓，看默契合拍还是观点碰撞",
        description=(
            "防剧透的双向盲锁二选一玩法：内置 48 道脑洞/日常/心动/荒诞灵魂抉择题，也支持聊天中临时现编题目；"
            "用户与 Bot 各自暗锁选择，在双方都锁好前严格保密，集齐后同步开牌统计默契率并开启趣味辩论。"
        ),
        category="bond_sync",
        icon="split",
        tool_name="game_companion_chat_game",
        commands=("/game 二选一", "/game 灵魂二选一"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        round_ttl_seconds: int = _DEFAULT_ROUND_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.round_ttl_seconds = max(300, int(round_ttl_seconds))

        self._builtin_dilemmas: list[dict[str, Any]] = [
            {
                **deepcopy(item),
                "category_label": DILEMMA_CATEGORIES.get(item["category"], item["category"]),
                "builtin": True,
                "enabled": True,
                "private_targets": [],
            }
            for item in BUILTIN_DILEMMAS
        ]
        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in self._builtin_dilemmas
        }
        self._custom_dilemmas: dict[str, dict[str, Any]] = {}
        self._rounds: dict[str, dict[str, Any]] = {}
        self._recent_dilemmas: dict[str, list[str]] = {}
        self._recent_reveals: dict[str, list[dict[str, Any]]] = {}
        self._conv_stats: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_rounds": 0,
            "total_revealed": 0,
            "total_matched": 0,
            "total_mismatched": 0,
            "total_ad_hoc": 0,
            "total_cancelled": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "round_ttl_seconds" in settings:
                try:
                    self.round_ttl_seconds = max(300, int(settings["round_ttl_seconds"]))
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Custom dilemma CRUD & strict private_targets scoping
    # ------------------------------------------------------------------

    def _validate_custom_dilemma(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise TypeError("自定义灵魂二选一题目必须是 JSON 对象。")
        raw_id = _clean(
            payload.get("id")
            or payload.get("dilemma_id")
            or payload.get("prompt_id")
            or payload.get("item_id"),
            48,
        ).lower()
        if raw_id:
            if not _DILEMMA_ID_RE.fullmatch(raw_id):
                raise ValueError("题目 ID 仅支持 2-48 位小写字母、数字、下划线或短横线。")
            did = raw_id
        else:
            did = f"wyrc_{secrets.token_hex(4)}"

        opt_a = _clean(
            payload.get("option_a") or payload.get("a") or payload.get("choice_a"),
            100,
        )
        opt_b = _clean(
            payload.get("option_b") or payload.get("b") or payload.get("choice_b"),
            100,
        )
        if (not opt_a or not opt_b) and isinstance(payload.get("options"), (list, tuple)):
            opts = list(payload["options"])
            if len(opts) >= 2:
                opt_a = opt_a or _clean(opts[0], 100)
                opt_b = opt_b or _clean(opts[1], 100)
        if not opt_a or not opt_b:
            raise ValueError("自定义二选一必须同时提供选项 A（option_a）与选项 B（option_b）。")
        if _norm_compare(opt_a) == _norm_compare(opt_b):
            raise ValueError("选项 A 与选项 B 不能完全相同。")

        prompt = _clean(
            payload.get("prompt") or payload.get("question") or payload.get("title"),
            160,
        ) or "如果只能二选一，你会选？"
        category = _normalize_category(payload.get("category") or "brainhole", allow_empty=False)
        private_targets = normalize_private_targets(payload.get("private_targets"))
        enabled = payload.get("enabled", True) is not False
        return {
            "id": did,
            "category": category,
            "category_label": DILEMMA_CATEGORIES.get(category, category),
            "prompt": prompt,
            "option_a": opt_a,
            "option_b": opt_b,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_item(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Create or update a custom A-vs-B dilemma with private_targets scoping."""
        item = self._validate_custom_dilemma(payload)
        did = item["id"]
        with self._lock:
            if did in self._builtin_by_id:
                raise ValueError(f"题目 ID「{did}」与内置题目冲突，请更换。")
            if did not in self._custom_dilemmas and len(self._custom_dilemmas) >= _MAX_CUSTOM_DILEMMAS:
                raise ValueError(f"自定义灵魂二选一题目已达上限（{_MAX_CUSTOM_DILEMMAS} 题）。")
            self._custom_dilemmas[did] = item
            self._save_locked()
            return deepcopy(item)

    def save_custom_dilemma(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self.save_custom_item(payload)

    def delete_custom_item(self, item_id: str) -> bool:
        """Delete a custom dilemma by ID."""
        did = str(item_id or "").strip()
        with self._lock:
            if did in self._builtin_by_id:
                raise ValueError(f"内置题目「{did}」不支持删除。")
            if did not in self._custom_dilemmas:
                raise ValueError(f"找不到自定义灵魂二选一题目：{did}")
            del self._custom_dilemmas[did]
            self._save_locked()
            return True

    def delete_custom_dilemma(self, dilemma_id: str) -> bool:
        return self.delete_custom_item(dilemma_id)

    def visible_items(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        """Return dilemmas visible in ``conv`` enforcing strict ``private_targets`` isolation."""
        norm_cat = _normalize_category(category, allow_empty=True)
        with self._lock:
            out: list[dict[str, Any]] = []
            for item in self._builtin_dilemmas:
                if norm_cat and item["category"] != norm_cat:
                    continue
                out.append(deepcopy(item))
            for item in self._custom_dilemmas.values():
                if not include_disabled and item.get("enabled", True) is False:
                    continue
                if norm_cat and item["category"] != norm_cat:
                    continue
                if not is_target_visible(item.get("private_targets"), conv):
                    continue
                out.append(deepcopy(item))
            return out

    def visible_dilemmas(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        return self.visible_items(conv, category=category, include_disabled=include_disabled)

    def _pick_dilemma_locked(
        self,
        conv: ChatConversation,
        *,
        category: str = "",
        dilemma_id: str = "",
        record_recent: bool = True,
    ) -> dict[str, Any]:
        if dilemma_id:
            wanted = str(dilemma_id).strip()
            for item in self.visible_items(conv, category="", include_disabled=False):
                if item["id"] == wanted:
                    return item
            raise ValueError(f"找不到可用的灵魂二选一题目：{wanted}")

        candidates = self.visible_items(conv, category=category, include_disabled=False)
        if not candidates:
            raise ValueError("该分类下当前没有可用的灵魂二选一题目。")

        recent = self._recent_dilemmas.get(conv.canonical_key, [])
        candidate_ids = {d["id"] for d in candidates}
        relevant_recent = [did for did in recent if did in candidate_ids]
        window = min(_MAX_RECENT_DILEMMAS, max(0, len(candidates) - 1))
        avoid = set(relevant_recent[-window:]) if window > 0 else set()
        fresh = [d for d in candidates if d["id"] not in avoid]
        picked = self._rng.choice(fresh or candidates)

        if record_recent:
            self._record_recent_dilemma_locked(conv.canonical_key, picked["id"])
        return picked

    def _record_recent_dilemma_locked(self, conv_key: str, dilemma_id: str) -> None:
        if not dilemma_id or dilemma_id == "ad_hoc_inline":
            return
        hist = self._recent_dilemmas.setdefault(conv_key, [])
        hist.append(dilemma_id)
        if len(hist) > _MAX_RECENT_DILEMMAS:
            del hist[:-_MAX_RECENT_DILEMMAS]

    def _resolve_round_spec_locked(
        self,
        conv: ChatConversation,
        *,
        category: str = "",
        dilemma_id: str = "",
        prompt: str = "",
        option_a: str = "",
        option_b: str = "",
        ad_hoc_text: str = "",
    ) -> dict[str, Any]:
        """Resolve dilemma metadata without mutating rounds, recent history, or stats."""
        cleaned_a = _clean(option_a, 100)
        cleaned_b = _clean(option_b, 100)
        cleaned_prompt = _clean(prompt, 160)

        if (not cleaned_a or not cleaned_b) and ad_hoc_text:
            parsed = parse_ad_hoc_dilemma(ad_hoc_text)
            if parsed is None:
                raise ValueError(
                    "无法解析即兴二选一题目，请使用格式「二选一：选项A 还是 选项B」或「A：... B：...」。"
                )
            p_prompt, p_a, p_b = parsed
            cleaned_prompt = cleaned_prompt or p_prompt
            cleaned_a = cleaned_a or p_a
            cleaned_b = cleaned_b or p_b

        if cleaned_a and cleaned_b:
            if _norm_compare(cleaned_a) == _norm_compare(cleaned_b):
                raise ValueError("选项 A 和选项 B 不能相同哦！")
            norm_cat = _normalize_category(category or "brainhole", allow_empty=False)
            return {
                "dilemma_id": "ad_hoc_inline",
                "is_ad_hoc": True,
                "category": norm_cat,
                "prompt": cleaned_prompt or "即兴灵魂二选一，你会选？",
                "option_a": cleaned_a,
                "option_b": cleaned_b,
                "track_recent": False,
            }
        if cleaned_a or cleaned_b:
            raise ValueError("自定义即兴二选一需要同时提供选项 A 和选项 B。")

        picked = self._pick_dilemma_locked(
            conv,
            category=category,
            dilemma_id=dilemma_id,
            record_recent=False,
        )
        return {
            "dilemma_id": picked["id"],
            "is_ad_hoc": False,
            "category": picked["category"],
            "prompt": picked["prompt"],
            "option_a": picked["option_a"],
            "option_b": picked["option_b"],
            "track_recent": not bool(dilemma_id),
        }

    def _install_round_locked(
        self,
        conv: ChatConversation,
        spec: Mapping[str, Any],
        *,
        ts: float,
        save: bool = True,
    ) -> dict[str, Any]:
        conv_key = conv.canonical_key
        norm_cat = str(spec["category"])
        cat_label = DILEMMA_CATEGORIES.get(norm_cat, norm_cat)
        is_ad_hoc = bool(spec["is_ad_hoc"])
        if spec.get("track_recent"):
            self._record_recent_dilemma_locked(conv_key, str(spec["dilemma_id"]))
        round_obj: dict[str, Any] = {
            "round_id": f"wyr-{secrets.token_hex(4)}",
            "conversation_key": conv_key,
            "conversation_label": conv.display_label,
            "dilemma_id": str(spec["dilemma_id"]),
            "is_ad_hoc": is_ad_hoc,
            "category": norm_cat,
            "category_label": cat_label,
            "prompt": str(spec["prompt"]),
            "option_a": str(spec["option_a"]),
            "option_b": str(spec["option_b"]),
            "state": "waiting_first",
            "commits": {},
            "created_at": round(ts, 3),
            "expires_at": round(ts + self.round_ttl_seconds, 3),
            "revealed_at": 0.0,
            "reveal_result": None,
        }
        self._rounds[conv_key] = round_obj
        self._stats["total_rounds"] += 1
        if is_ad_hoc:
            self._stats["total_ad_hoc"] += 1
        self._enforce_caps_locked()
        if save:
            self._save_locked()
        return round_obj

    # ------------------------------------------------------------------
    # Blind-Lock Simultaneous Reveal Core Flow
    # ------------------------------------------------------------------

    def has_active_round(
        self, conv_or_key: ChatConversation | str, *, now: float | None = None
    ) -> bool:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        ts = float(time.time() if now is None else now)
        with self._lock:
            round_obj = self._rounds.get(conv_key)
            if round_obj is None or round_obj.get("state") == "revealed":
                return False
            return float(round_obj.get("expires_at", 0.0)) > ts

    def start_round(
        self,
        conv: ChatConversation,
        *,
        category: str = "",
        dilemma_id: str = "",
        prompt: str = "",
        option_a: str = "",
        option_b: str = "",
        ad_hoc_text: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Draw a dilemma (or start an instant ad-hoc dilemma) in blind-lock waiting state."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            spec = self._resolve_round_spec_locked(
                conv,
                category=category,
                dilemma_id=dilemma_id,
                prompt=prompt,
                option_a=option_a,
                option_b=option_b,
                ad_hoc_text=ad_hoc_text,
            )
            round_obj = self._install_round_locked(conv, spec, ts=ts, save=True)
            return {
                "status": "waiting_first",
                "round_id": round_obj["round_id"],
                "dilemma_id": round_obj["dilemma_id"],
                "is_ad_hoc": round_obj["is_ad_hoc"],
                "category": round_obj["category"],
                "category_label": round_obj["category_label"],
                "prompt": round_obj["prompt"],
                "option_a": round_obj["option_a"],
                "option_b": round_obj["option_b"],
                "user_locked": False,
                "bot_locked": False,
                "summary": self.format_dilemma_card(round_obj),
                "narration_hint": (
                    "灵魂二选一题目已出好！你可以先调用 lock_bot 悄悄暗锁你的真实选择（绝不提前剧透），"
                    "再把选项 A 和 B 抛给对方选，等双方都锁好后系统将同步开牌！"
                ),
            }

    def lock_choice(
        self,
        conv: ChatConversation,
        *,
        side: SideKind = "bot",
        choice: str = "",
        reason: str = "",
        actor_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Blind-lock one side's A/B choice; automatically reveals once BOTH sides lock."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        norm_side_raw = str(side or "").strip().lower()
        if norm_side_raw not in {"bot", "user"}:
            raise ValueError("锁定方（side）仅支持 bot 或 user。")
        norm_side: SideKind = "bot" if norm_side_raw == "bot" else "user"
        cleaned_reason = _clean(reason, 180)
        eff_actor = _clean(actor_name, 40) or ("Bot" if norm_side == "bot" else (conv.sender_name or "你"))
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_obj = self._rounds.get(conv_key)
            if round_obj is None or round_obj.get("state") == "revealed":
                raise ValueError("当前会话没有进行中的灵魂二选一，发 /game 二选一 即可抽一道新题！")

            commits: dict[str, dict[str, Any]] = round_obj["commits"]
            if norm_side in commits:
                who = "Bot" if norm_side == "bot" else "你"
                raise ValueError(f"{who}本轮已经暗锁过选择啦，不能反悔修改哦！")

            resolved = _resolve_choice(choice, round_obj["option_a"], round_obj["option_b"])
            choice_text = round_obj["option_a"] if resolved == "A" else round_obj["option_b"]
            commits[norm_side] = {
                "choice": resolved,
                "choice_text": choice_text,
                "reason": cleaned_reason,
                "actor_name": eff_actor,
                "committed_at": round(ts, 3),
            }

            if len(commits) < 2:
                other_side: SideKind = "user" if norm_side == "bot" else "bot"
                round_obj["state"] = "waiting_second"
                self._save_locked()
                if norm_side == "bot":
                    summary = (
                        f"🔒 Bot 已悄悄暗锁选择！\n"
                        f"{self.format_dilemma_card(round_obj)}\n"
                        "直接回复「选A」或「选B」即可同步开牌！"
                    )
                    hint = (
                        "你的选择已安全暗锁在后端，对对方完全保密！现在请把 A 和 B 选项自然抛给对方，"
                        "告诉对方『我已经偷偷锁好答案了，等你选完一起亮牌』，千万不要透露你选了 A 还是 B！"
                    )
                else:
                    # STRICT ZERO-LEAK: summary & return payload do NOT include user's A/B choice!
                    summary = (
                        "🔒 已暗锁本轮灵魂二选一的选择（对 Bot 严格保密中）！"
                        "等待 Bot 独立做出选择后立刻同步开牌~"
                    )
                    hint = (
                        "对方已经暗锁了自己的选择，你现在完全看不到对方选了 A 还是 B！"
                        "请完全按照你真实的想法独立做出选择，调用 "
                        'game_companion_chat_game(game="would_you_rather", action="lock_bot", text="A或B") '
                        "锁下你的答案并同步开牌！"
                    )
                return {
                    "status": "locked",
                    "round_id": round_obj["round_id"],
                    "committed_side": norm_side,
                    "waiting_for": other_side,
                    "user_locked": "user" in commits,
                    "bot_locked": "bot" in commits,
                    "category": round_obj["category"],
                    "category_label": round_obj["category_label"],
                    "prompt": round_obj["prompt"],
                    "option_a": round_obj["option_a"],
                    "option_b": round_obj["option_b"],
                    "summary": summary,
                    "narration_hint": hint,
                }

            # BOTH sides locked -> SIMULTANEOUS REVEAL!
            user_c = commits["user"]
            bot_c = commits["bot"]
            matched = user_c["choice"] == bot_c["choice"]
            verdict_tag = "默契合拍" if matched else "观点碰撞"
            verdict = (
                "✨ 默契合拍！你们不约而同选了同一个灵魂答案！"
                if matched
                else "⚡ 观点碰撞！两个截然不同的选择，快来互相安利一下理由吧！"
            )

            stat = self._conv_stats.setdefault(
                conv_key,
                {
                    "total_rounds": 0,
                    "matched_rounds": 0,
                    "mismatched_rounds": 0,
                    "streak": 0,
                    "best_streak": 0,
                    "a_picks_user": 0,
                    "b_picks_user": 0,
                    "a_picks_bot": 0,
                    "b_picks_bot": 0,
                },
            )
            stat["total_rounds"] += 1
            if user_c["choice"] == "A":
                stat["a_picks_user"] += 1
            else:
                stat["b_picks_user"] += 1
            if bot_c["choice"] == "A":
                stat["a_picks_bot"] += 1
            else:
                stat["b_picks_bot"] += 1

            if matched:
                stat["matched_rounds"] += 1
                stat["streak"] += 1
                stat["best_streak"] = max(stat["best_streak"], stat["streak"])
                self._stats["total_matched"] += 1
            else:
                stat["mismatched_rounds"] += 1
                stat["streak"] = 0
                self._stats["total_mismatched"] += 1
            self._stats["total_revealed"] += 1

            match_rate = round(stat["matched_rounds"] / max(1, stat["total_rounds"]) * 100.0, 1)
            user_label = user_c.get("actor_name") or (conv.sender_name or "你")
            u_reason_line = f"（理由：{user_c['reason']}）" if user_c.get("reason") else ""
            b_reason_line = f"（理由：{bot_c['reason']}）" if bot_c.get("reason") else ""
            streak_line = (
                f" · 连续合拍 {stat['streak']} 局"
                if matched and stat["streak"] >= 2
                else ""
            )
            summary = (
                f"🎭 灵魂二选一同步开牌！【{round_obj['category_label']}】\n"
                f"题目：{round_obj['prompt']}\n"
                f"• {user_label} 选择了 {user_c['choice']}：{user_c['choice_text']}{u_reason_line}\n"
                f"• Bot 选择了 {bot_c['choice']}：{bot_c['choice_text']}{b_reason_line}\n"
                f"结果：{verdict}\n"
                f"📊 本会话默契率：{match_rate}%（合拍 {stat['matched_rounds']}/{stat['total_rounds']}{streak_line}）"
            )

            reveal_payload: dict[str, Any] = {
                "status": "revealed",
                "round_id": round_obj["round_id"],
                "dilemma_id": round_obj["dilemma_id"],
                "category": round_obj["category"],
                "category_label": round_obj["category_label"],
                "prompt": round_obj["prompt"],
                "option_a": round_obj["option_a"],
                "option_b": round_obj["option_b"],
                "user_choice": user_c["choice"],
                "user_choice_text": user_c["choice_text"],
                "user_reason": user_c.get("reason", ""),
                "user_name": user_label,
                "bot_choice": bot_c["choice"],
                "bot_choice_text": bot_c["choice_text"],
                "bot_reason": bot_c.get("reason", ""),
                "matched": matched,
                "verdict_tag": verdict_tag,
                "verdict": verdict,
                "match_rate": match_rate,
                "total_rounds": stat["total_rounds"],
                "matched_rounds": stat["matched_rounds"],
                "mismatched_rounds": stat["mismatched_rounds"],
                "streak": stat["streak"],
                "best_streak": stat["best_streak"],
                "revealed_at": round(ts, 3),
                "summary": summary,
                "narration_hint": (
                    f"灵魂二选一正式同步开牌——{verdict_tag}！你选了 {bot_c['choice']}（{bot_c['choice_text']}），"
                    f"对方选了 {user_c['choice']}（{user_c['choice_text']}），当前默契率 {match_rate}%。"
                    "请用有趣活泼的口吻为自己的选择认真辩护或调侃彼此的反差感，并顺势问对方为什么这么选或要不要再来一题！"
                ),
            }

            round_obj["state"] = "revealed"
            round_obj["revealed_at"] = round(ts, 3)
            round_obj["reveal_result"] = deepcopy(reveal_payload)

            hist = self._recent_reveals.setdefault(conv_key, [])
            hist.append(
                {
                    "round_id": round_obj["round_id"],
                    "conversation_key": conv_key,
                    "conversation_label": round_obj.get("conversation_label", conv_key),
                    "category": round_obj["category"],
                    "category_label": round_obj["category_label"],
                    "prompt": round_obj["prompt"],
                    "option_a": round_obj["option_a"],
                    "option_b": round_obj["option_b"],
                    "user_choice": user_c["choice"],
                    "bot_choice": bot_c["choice"],
                    "matched": matched,
                    "verdict_tag": verdict_tag,
                    "revealed_at": round(ts, 3),
                }
            )
            if len(hist) > _MAX_RECENT_REVEALS_PER_CONV:
                del hist[:-_MAX_RECENT_REVEALS_PER_CONV]
            self._enforce_caps_locked()
            self._save_locked()
            return reveal_payload

    def start_and_lock(
        self,
        conv: ChatConversation,
        *,
        side: SideKind = "bot",
        choice: str = "",
        reason: str = "",
        category: str = "",
        dilemma_id: str = "",
        prompt: str = "",
        option_a: str = "",
        option_b: str = "",
        ad_hoc_text: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a dilemma and blind-lock one side's choice atomically (zero mutation on error)."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        norm_side_raw = str(side or "").strip().lower()
        if norm_side_raw not in {"bot", "user"}:
            raise ValueError("锁定方（side）仅支持 bot 或 user。")
        norm_side: SideKind = "bot" if norm_side_raw == "bot" else "user"
        if not _clean(choice, 100):
            raise ValueError("start_and_lock 需要同时提供要暗锁的选择（A 或 B）。")
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            spec = self._resolve_round_spec_locked(
                conv,
                category=category,
                dilemma_id=dilemma_id,
                prompt=prompt,
                option_a=option_a,
                option_b=option_b,
                ad_hoc_text=ad_hoc_text,
            )
            # Validate choice BEFORE installing the round or writing to disk!
            _resolve_choice(choice, spec["option_a"], spec["option_b"])
            self._install_round_locked(conv, spec, ts=ts, save=False)
            return self.lock_choice(
                conv,
                side=norm_side,
                choice=choice,
                reason=reason,
                now=ts,
            )

    def status(
        self,
        conv: ChatConversation,
        *,
        viewer: ViewerKind = "bot",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Return strictly spoiler-free status; NEVER reveals the other side's locked choice."""
        norm_viewer: ViewerKind = viewer if viewer in {"bot", "user", "admin"} else "bot"
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            stat_view = self._conv_stat_view_locked(conv_key)
            round_obj = self._rounds.get(conv_key)

            if round_obj is None:
                return {
                    "enabled": self.enabled,
                    "viewer": norm_viewer,
                    "has_active_round": False,
                    "state": "idle",
                    "active_round": None,
                    "stats": stat_view,
                }

            state = str(round_obj.get("state") or "waiting_first")
            if state == "revealed" and isinstance(round_obj.get("reveal_result"), dict):
                return {
                    "enabled": self.enabled,
                    "viewer": norm_viewer,
                    "has_active_round": False,
                    "state": "revealed",
                    "active_round": None,
                    "last_reveal": deepcopy(round_obj["reveal_result"]),
                    "stats": stat_view,
                }

            commits = round_obj.get("commits") or {}
            user_locked = "user" in commits
            bot_locked = "bot" in commits
            if user_locked and not bot_locked:
                waiting_for = "bot"
            elif bot_locked and not user_locked:
                waiting_for = "user"
            else:
                waiting_for = "both"

            round_view: dict[str, Any] = {
                "round_id": round_obj["round_id"],
                "state": state,
                "dilemma_id": round_obj["dilemma_id"],
                "is_ad_hoc": bool(round_obj.get("is_ad_hoc")),
                "category": round_obj["category"],
                "category_label": round_obj["category_label"],
                "prompt": round_obj["prompt"],
                "option_a": round_obj["option_a"],
                "option_b": round_obj["option_b"],
                "user_locked": user_locked,
                "bot_locked": bot_locked,
                "waiting_for": waiting_for,
                "created_at": round_obj["created_at"],
                "expires_at": round_obj["expires_at"],
            }
            # STRICT ISOLATION: only viewer's OWN locked choice is visible!
            if norm_viewer in {"bot", "user"} and norm_viewer in commits:
                round_view["your_choice"] = commits[norm_viewer]["choice"]
                round_view["your_choice_text"] = commits[norm_viewer]["choice_text"]
            elif norm_viewer == "admin":
                if user_locked:
                    round_view["user_choice"] = commits["user"]["choice"]
                if bot_locked:
                    round_view["bot_choice"] = commits["bot"]["choice"]

            return {
                "enabled": self.enabled,
                "viewer": norm_viewer,
                "has_active_round": True,
                "state": state,
                "active_round": round_view,
                "stats": stat_view,
            }

    def cancel_round(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            existing = self._rounds.pop(conv_key, None)
            if existing is None or existing.get("state") == "revealed":
                return {
                    "cancelled": False,
                    "conversation_key": conv_key,
                    "round_id": "",
                    "message": "当前会话没有进行中的灵魂二选一。",
                }
            self._stats["total_cancelled"] += 1
            self._save_locked()
            return {
                "cancelled": True,
                "conversation_key": conv_key,
                "round_id": str(existing.get("round_id") or ""),
                "message": "已取消本轮灵魂二选一，随时可以重新抽题！",
            }

    def reset_conversation(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        """Reset active round, stats, and reveal history for one conversation."""
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            had_round = self._rounds.pop(conv_key, None) is not None
            had_stats = self._conv_stats.pop(conv_key, None) is not None
            had_recent = self._recent_dilemmas.pop(conv_key, None) is not None
            had_reveals = self._recent_reveals.pop(conv_key, None) is not None
            cleared = had_round or had_stats or had_recent or had_reveals
            if cleared:
                self._save_locked()
            return {
                "reset": cleared,
                "conversation_key": conv_key,
                "had_active_round": had_round,
                "had_history": had_stats or had_reveals,
                "message": (
                    f"已重置会话 {conv_key} 的灵魂二选一状态与默契统计。"
                    if cleared
                    else f"会话 {conv_key} 当前没有可重置的灵魂二选一记录。"
                ),
            }

    def _conv_stat_view_locked(self, conv_key: str) -> dict[str, Any]:
        stat = self._conv_stats.get(
            conv_key,
            {
                "total_rounds": 0,
                "matched_rounds": 0,
                "mismatched_rounds": 0,
                "streak": 0,
                "best_streak": 0,
                "a_picks_user": 0,
                "b_picks_user": 0,
                "a_picks_bot": 0,
                "b_picks_bot": 0,
            },
        )
        total = int(stat.get("total_rounds", 0))
        matched = int(stat.get("matched_rounds", 0))
        rate = round(matched / total * 100.0, 1) if total > 0 else 0.0
        return {
            "total_rounds": total,
            "matched_rounds": matched,
            "mismatched_rounds": int(stat.get("mismatched_rounds", 0)),
            "match_rate": rate,
            "streak": int(stat.get("streak", 0)),
            "best_streak": int(stat.get("best_streak", 0)),
            "a_picks_user": int(stat.get("a_picks_user", 0)),
            "b_picks_user": int(stat.get("b_picks_user", 0)),
            "a_picks_bot": int(stat.get("a_picks_bot", 0)),
            "b_picks_bot": int(stat.get("b_picks_bot", 0)),
        }

    @staticmethod
    def format_dilemma_card(round_obj: Mapping[str, Any]) -> str:
        cat_label = str(round_obj.get("category_label") or "脑洞")
        prompt = str(round_obj.get("prompt") or "如果只能二选一，你会选？")
        opt_a = str(round_obj.get("option_a") or "")
        opt_b = str(round_obj.get("option_b") or "")
        return (
            f"🎭 灵魂二选一【{cat_label}】\n"
            f"{prompt}\n"
            f"• A：{opt_a}\n"
            f"• B：{opt_b}"
        )

    # ------------------------------------------------------------------
    # Seamless natural-language hooks & spoiler-free LLM context hint
    # ------------------------------------------------------------------

    def on_user_message(
        self,
        conv: ChatConversation,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Detect instant ad-hoc dilemmas (``二选一：A还是B``) or natural A/B choices."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []
        raw = str(text or "").strip()
        if not raw or raw[0] in {"/", "／", "!", "！"}:
            return []
        ts = float(time.time() if now is None else now)

        # 1. Instant custom ad-hoc dilemma trigger ("二选一：A...还是B...")
        if _AD_HOC_PREFIX_RE.fullmatch(raw):
            parsed = parse_ad_hoc_dilemma(raw)
            if parsed is not None:
                p_prompt, p_a, p_b = parsed
                started = self.start_round(
                    conv,
                    prompt=p_prompt,
                    option_a=p_a,
                    option_b=p_b,
                    now=ts,
                )
                return [
                    {
                        "game_id": self.descriptor.game_id,
                        "event": "ad_hoc_started",
                        **started,
                    }
                ]

        # 2. Natural-language A/B choice during an active round
        if not self.has_active_round(conv, now=ts):
            return []
        with self._lock:
            round_obj = self._rounds.get(conv.canonical_key)
            if round_obj is None or round_obj.get("state") == "revealed":
                return []
            if "user" in (round_obj.get("commits") or {}):
                return []

        extracted = _extract_user_natural_choice(raw)
        if extracted is None:
            return []
        choice_key, reason = extracted
        res = self.lock_choice(
            conv,
            side="user",
            choice=choice_key,
            reason=reason,
            actor_name=conv.sender_name or "你",
            now=ts,
        )
        event_kind = "revealed" if res["status"] == "revealed" else "user_locked"
        return [
            {
                "game_id": self.descriptor.game_id,
                "event": event_kind,
                **res,
            }
        ]

    def on_bot_reply(
        self,
        conv: ChatConversation,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Passively track an unambiguous explicit Bot A/B choice if tool wasn't used."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []
        ts = float(time.time() if now is None else now)
        if not self.has_active_round(conv, now=ts):
            return []
        with self._lock:
            round_obj = self._rounds.get(conv.canonical_key)
            if round_obj is None or round_obj.get("state") == "revealed":
                return []
            if "bot" in (round_obj.get("commits") or {}):
                return []

        choice_key = _extract_bot_natural_choice(text)
        if choice_key is None:
            return []
        res = self.lock_choice(
            conv,
            side="bot",
            choice=choice_key,
            actor_name="Bot",
            now=ts,
        )
        event_kind = "revealed" if res["status"] == "revealed" else "bot_locked"
        return [
            {
                "game_id": self.descriptor.game_id,
                "event": event_kind,
                **res,
            }
        ]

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
            return self.on_user_message(conv, text, now=now)
        if norm_speaker == "bot":
            return self.on_bot_reply(conv, text, now=now)
        return []

    def build_context_hint(
        self,
        conv: ChatConversation,
        *,
        now: float | None = None,
    ) -> str:
        """Build a strictly spoiler-free LLM context hint (NEVER leaks user's locked choice!)."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return ""
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            round_obj = self._rounds.get(conv.canonical_key)
            if round_obj is None or round_obj.get("state") == "revealed":
                return ""
            commits = round_obj.get("commits") or {}
            user_locked = "user" in commits
            bot_locked = "bot" in commits
            cat_label = str(round_obj.get("category_label") or "脑洞")
            prompt = str(round_obj.get("prompt") or "")
            opt_a = str(round_obj.get("option_a") or "")
            opt_b = str(round_obj.get("option_b") or "")

        if user_locked and not bot_locked:
            state_line = (
                "状态：对方已经暗锁了自己的选择（严格对你保密，你看不到对方选了 A 还是 B）！"
            )
            rule_line = (
                "规则：请完全按你的真实想法独立二选一，调用 "
                'game_companion_chat_game(game="would_you_rather", action="lock_bot", text="A或B", extra=\'{"reason":"简短理由"}\') '
                "锁下答案并由系统同步开牌；严禁跳过工具口头猜答。若本轮在聊别的，正常闲聊即可。"
            )
        elif bot_locked and not user_locked:
            state_line = "状态：你已暗箱锁好选择，正在等待对方选 A 或 B。"
            rule_line = (
                "规则：千万不要提前剧透你锁了哪一项！等对方回复「选A」或「选B」即可自动同步开牌。"
            )
        else:
            state_line = "状态：双方尚未锁答。"
            rule_line = (
                "规则：你可以先调用 "
                'game_companion_chat_game(game="would_you_rather", action="lock_bot", text="A或B") '
                "偷偷暗锁你的选择（不会剧透），再邀请对方选 A 或 B！"
            )

        return "\n".join(
            [
                "<game_companion_active_would_you_rather>",
                f"【系统状态·灵魂二选一进行中（{cat_label}）】{prompt}",
                f"• A：{opt_a}",
                f"• B：{opt_b}",
                state_line,
                rule_line,
                "</game_companion_active_would_you_rather>",
            ]
        )

    # ------------------------------------------------------------------
    # Command, LLM Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_command(
        self,
        conv: ChatConversation,
        args: str = "",
        *,
        now: float | None = None,
    ) -> str:
        """Handle slash commands such as ``/game 二选一 [分类|新题|A|B|状态|战绩|取消|选项A 还是 选项B]``."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            return reason

        raw = _clean(args, 240)
        ts = float(time.time() if now is None else now)
        tokens = raw.split() if raw else []
        head = tokens[0].lower() if tokens else ""

        if head in {"help", "帮助", "?"}:
            return (
                "🎭 灵魂二选一玩法指令：\n"
                "• /game 二选一 [脑洞/日常/心动/荒诞] — 抽一道灵魂二选一题目\n"
                "• /game 二选一 A 或 B（或在聊天直接发「选A」「我选B」）— 盲锁你的选择，双方锁完同步开牌\n"
                "• /game 二选一 选项A 还是 选项B — 现场自定义即兴二选一\n"
                "• /game 二选一 新题 / 状态 / 战绩 / 分类 / 取消"
            )

        if head in {"status", "状态"}:
            st = self.status(conv, viewer="user", now=ts)
            ar = st.get("active_round")
            if not ar:
                s = st["stats"]
                return (
                    f"🎭 当前没有进行中的灵魂二选一（本会话已完成 {s['total_rounds']} 轮，"
                    f"默契率 {s['match_rate']}%，最高连拍 {s['best_streak']} 局）。"
                    "\n发 /game 二选一 即可抽一道新题！"
                )
            your_line = (
                f"• 你的选择：已暗锁【{ar['your_choice']}】（对 Bot 保密中）"
                if ar.get("user_locked")
                else "• 你的选择：尚未锁答（直接回复「选A」或「选B」）"
            )
            bot_line = "• Bot 选择：已暗锁（开牌前对你保密）" if ar.get("bot_locked") else "• Bot 选择：等待 Bot 锁答"
            return f"{self.format_dilemma_card(ar)}\n{your_line}\n{bot_line}"

        if head in {"stats", "战绩", "统计", "默契率"}:
            st = self.status(conv, viewer="user", now=ts)["stats"]
            return (
                f"📊 灵魂二选一战绩：共完成 {st['total_rounds']} 轮，"
                f"默契合拍 {st['matched_rounds']} 次 / 观点碰撞 {st['mismatched_rounds']} 次，"
                f"默契率 {st['match_rate']}%（当前连拍 {st['streak']}，历史最高 {st['best_streak']}）。"
            )

        if head in {"categories", "分类", "题库"}:
            visible = self.visible_items(conv, include_disabled=False)
            counts = {k: 0 for k in DILEMMA_CATEGORIES}
            for item in visible:
                cat = str(item.get("category") or "")
                if cat in counts:
                    counts[cat] += 1
            parts = [f"{lbl}({counts[cid]}题)" for cid, lbl in DILEMMA_CATEGORIES.items()]
            return f"📚 当前会话可用灵魂二选一题库共 {len(visible)} 题：{' / '.join(parts)}。"

        if head in {"cancel", "取消", "结束", "stop"}:
            return str(self.cancel_round(conv)["message"])

        # Bare command: show active round if waiting, else draw fresh dilemma
        if not raw:
            if self.has_active_round(conv, now=ts):
                return self.handle_command(conv, "状态", now=ts)
            started = self.start_round(conv, now=ts)
            return (
                f"{started['summary']}\n"
                "🔒 盲锁模式已开启：直接发「选A」或「选B」暗锁你的选择，等 Bot 也锁好后同步开牌！"
            )

        # Explicit new/draw command with optional category
        if head in {"start", "draw", "new", "next", "开始", "抽题", "新题", "换题", "来一题"}:
            cat_arg = " ".join(tokens[1:]).strip()
            try:
                started = self.start_round(conv, category=cat_arg, now=ts)
            except ValueError as exc:
                return f"❌ {exc}"
            return (
                f"{started['summary']}\n"
                "🔒 盲锁模式已开启：直接发「选A」或「选B」暗锁你的选择，等 Bot 也锁好后同步开牌！"
            )

        # Category shortcut ("脑洞" / "日常" / "心动" / "荒诞")
        if head in _CATEGORY_ALIASES and len(tokens) == 1:
            started = self.start_round(conv, category=head, now=ts)
            return (
                f"{started['summary']}\n"
                "🔒 盲锁模式已开启：直接发「选A」或「选B」暗锁你的选择，等 Bot 也锁好后同步开牌！"
            )

        # Instant ad-hoc dilemma ("选项A 还是 选项B" / "A：... B：...")
        parsed_ad_hoc = parse_ad_hoc_dilemma(raw)
        if parsed_ad_hoc is not None:
            p_prompt, p_a, p_b = parsed_ad_hoc
            started = self.start_round(
                conv,
                prompt=p_prompt,
                option_a=p_a,
                option_b=p_b,
                now=ts,
            )
            return (
                f"{started['summary']}\n"
                "🔒 即兴盲锁已就位！快回复「选A」或「选B」，等 Bot 也锁好后一起开牌！"
            )

        # Choice lock during active round ("A", "B", "选A 因为...", "锁答 B")
        choice_input = raw
        if head in {"lock", "answer", "commit", "锁答", "作答"} and len(tokens) >= 2:
            choice_input = " ".join(tokens[1:])

        extracted = _extract_user_natural_choice(choice_input)
        if extracted is not None:
            choice_key, choice_reason = extracted
            try:
                res = self.lock_choice(
                    conv,
                    side="user",
                    choice=choice_key,
                    reason=choice_reason,
                    actor_name=conv.sender_name or "你",
                    now=ts,
                )
                return str(res["summary"])
            except ValueError as exc:
                return f"❌ {exc}"

        return (
            "未识别的灵魂二选一指令。发 /game 二选一 抽题，直接发「选A」/「选B」暗锁选择，"
            "或发 /game 二选一 选项A 还是 选项B 创建即兴题目。"
        )

    def handle_tool(
        self,
        conv: ChatConversation,
        action: str = "status",
        params: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Ergonomic tool dispatcher delegating to :meth:`handle_tool_action`."""
        merged: dict[str, Any] = dict(params or {})
        if kwargs:
            merged.update(kwargs)
        return self.handle_tool_action(conv, action, merged)

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act_raw = str(action or "status").strip().lower()
        act = {
            "start": "start",
            "draw": "start",
            "new": "start",
            "开始": "start",
            "抽题": "start",
            "出题": "start",
            "start_and_lock": "start_and_lock",
            "start_and_commit": "start_and_lock",
            "lock_bot": "lock_bot",
            "bot_lock": "lock_bot",
            "answer": "lock",
            "commit": "lock",
            "lock": "lock",
            "锁答": "lock",
            "作答": "lock",
            "lock_user": "lock_user",
            "reveal_with_user": "lock_user",
            "status": "status",
            "状态": "status",
            "cancel": "cancel",
            "取消": "cancel",
            "结束": "cancel",
            "categories": "categories",
            "list_categories": "categories",
            "分类": "categories",
            "题库": "categories",
            "stats": "stats",
            "history": "stats",
            "战绩": "stats",
            "统计": "stats",
        }.get(act_raw, act_raw)

        if act == "start":
            return self.start_round(
                conv,
                category=str(params.get("category") or params.get("target") or ""),
                dilemma_id=str(params.get("dilemma_id") or params.get("prompt_id") or ""),
                prompt=str(params.get("prompt") or params.get("question") or ""),
                option_a=str(params.get("option_a") or params.get("a") or ""),
                option_b=str(params.get("option_b") or params.get("b") or ""),
                ad_hoc_text=str(params.get("ad_hoc_text") or params.get("text") or ""),
            )

        def _extract_choice_param() -> str:
            for k in ("choice", "answer", "text"):
                v = str(params.get(k) or "").strip()
                if v:
                    return v
            tgt = str(params.get("target") or "").strip()
            if tgt and tgt.lower() not in {"bot", "user"}:
                return tgt
            return ""

        if act == "start_and_lock":
            raw_side = str(params.get("side") or "bot").strip().lower()
            side: SideKind = "user" if raw_side == "user" else "bot"
            choice = _extract_choice_param()
            return self.start_and_lock(
                conv,
                side=side,
                choice=choice,
                reason=str(params.get("reason") or ""),
                category=str(params.get("category") or ""),
                dilemma_id=str(params.get("dilemma_id") or params.get("prompt_id") or ""),
                prompt=str(params.get("prompt") or params.get("question") or ""),
                option_a=str(params.get("option_a") or params.get("a") or ""),
                option_b=str(params.get("option_b") or params.get("b") or ""),
                ad_hoc_text=str(params.get("ad_hoc_text") or ""),
            )

        if act == "lock_bot":
            choice = _extract_choice_param()
            return self.lock_choice(
                conv,
                side="bot",
                choice=choice,
                reason=str(params.get("reason") or ""),
                actor_name="Bot",
            )

        if act == "lock_user":
            choice = _extract_choice_param()
            return self.lock_choice(
                conv,
                side="user",
                choice=choice,
                reason=str(params.get("reason") or ""),
                actor_name=str(params.get("actor_name") or conv.sender_name or "你"),
            )

        if act == "lock":
            raw_side = str(params.get("side") or "bot").strip().lower()
            side = "user" if raw_side == "user" else "bot"
            choice = _extract_choice_param()
            return self.lock_choice(
                conv,
                side=side,
                choice=choice,
                reason=str(params.get("reason") or ""),
                actor_name=str(params.get("actor_name") or ("Bot" if side == "bot" else conv.sender_name)),
            )

        if act == "status":
            # Strictly clamp LLM tool status to viewer="bot" so Bot NEVER reads
            # user's blind-locked `your_choice` or admin secrets!
            return self.status(conv, viewer="bot")

        if act == "cancel":
            return self.cancel_round(conv)

        if act == "categories":
            visible = self.visible_items(conv, include_disabled=False)
            counts = {k: 0 for k in DILEMMA_CATEGORIES}
            for item in visible:
                cat = str(item.get("category") or "")
                if cat in counts:
                    counts[cat] += 1
            return {
                "categories": [
                    {"id": k, "label": v, "count": counts[k]}
                    for k, v in DILEMMA_CATEGORIES.items()
                ],
                "total_dilemmas": len(visible),
            }

        if act == "stats":
            with self._lock:
                conv_key = conv.canonical_key
                cstats = self._conv_stat_view_locked(conv_key)
                recent = deepcopy(self._recent_reveals.get(conv_key, [])[-10:])
            return {"stats": cstats, "recent_reveals": list(reversed(recent))}

        raise ValueError(
            f"不支持的灵魂二选一操作：{action}（支持 start / start_and_lock / lock_bot / lock_user / answer / status / cancel / categories / stats）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act in {"save_custom_item", "save_custom_dilemma", "save_custom_prompt"}:
            raw = (
                payload.get("item")
                if isinstance(payload.get("item"), Mapping)
                else payload.get("dilemma")
                if isinstance(payload.get("dilemma"), Mapping)
                else payload.get("prompt")
                if isinstance(payload.get("prompt"), Mapping)
                else payload
            )
            saved = self.save_custom_item(raw)
            return {
                "message": f"自定义灵魂二选一「{saved['option_a'][:10]} vs {saved['option_b'][:10]}」已保存",
                "item": saved,
                "dilemma": saved,
            }
        if act in {"delete_custom_item", "delete_custom_dilemma", "delete_custom_prompt"}:
            did = str(
                payload.get("item_id")
                or payload.get("dilemma_id")
                or payload.get("prompt_id")
                or payload.get("id")
                or ""
            ).strip()
            self.delete_custom_item(did)
            return {"message": f"已删除自定义灵魂二选一题目 {did}"}
        if act == "cancel_round":
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                key = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                ).canonical_key
            return self.cancel_round(key)
        if act == "reset_conversation":
            key = str(payload.get("conversation_key") or payload.get("conv_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                key = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                ).canonical_key
            return self.reset_conversation(key)
        raise ValueError(f"不支持的灵魂二选一管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active = sum(1 for r in self._rounds.values() if r.get("state") != "revealed")
            total_rev = self._stats["total_revealed"]
            global_rate = (
                round(self._stats["total_matched"] / total_rev * 100.0, 1)
                if total_rev > 0
                else 0.0
            )
            return {
                **self._stats,
                "global_match_rate": global_rate,
                "active_rounds": active,
                "builtin_dilemmas": len(self._builtin_dilemmas),
                "custom_dilemmas": len(self._custom_dilemmas),
                "total_dilemmas": len(self._builtin_dilemmas) + len(self._custom_dilemmas),
            }

    def get_admin_overview(self) -> dict[str, Any]:
        """Return full Admin overview including config, stats, dilemmas, and active rounds."""
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = []
            for r in sorted(
                self._rounds.values(),
                key=lambda item: float(item.get("created_at", 0.0)),
                reverse=True,
            ):
                if r.get("state") == "revealed":
                    continue
                commits = r.get("commits") or {}
                user_c = "user" in commits
                bot_c = "bot" in commits
                active_rounds.append(
                    {
                        "round_id": r["round_id"],
                        "conversation_key": r["conversation_key"],
                        "conversation_label": r.get("conversation_label", r["conversation_key"]),
                        "state": r["state"],
                        "category": r["category"],
                        "category_label": r["category_label"],
                        "prompt": r["prompt"],
                        "option_a": r["option_a"],
                        "option_b": r["option_b"],
                        "user_locked": user_c,
                        "bot_locked": bot_c,
                        "waiting_for": (
                            "bot" if (user_c and not bot_c) else ("user" if (bot_c and not user_c) else "both")
                        ),
                        "created_at": r["created_at"],
                        "expires_at": r["expires_at"],
                    }
                )
            all_reveals: list[dict[str, Any]] = []
            for items in self._recent_reveals.values():
                all_reveals.extend(items)
            all_reveals.sort(key=lambda item: float(item.get("revealed_at", 0.0)), reverse=True)
            builtin_copy = deepcopy(self._builtin_dilemmas)
            custom_copy = [deepcopy(d) for d in self._custom_dilemmas.values()]
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "round_ttl_seconds": self.round_ttl_seconds,
                },
                "stats": self.summary_stats(),
                "categories": [{"id": k, "label": v} for k, v in DILEMMA_CATEGORIES.items()],
                "builtin_items": builtin_copy,
                "custom_items": custom_copy,
                "builtin_dilemmas": deepcopy(builtin_copy),
                "custom_dilemmas": deepcopy(custom_copy),
                "active_rounds": active_rounds,
                "recent_reveals": deepcopy(all_reveals[:30]),
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.get_admin_overview()

    # ------------------------------------------------------------------
    # Persistence & pruning
    # ------------------------------------------------------------------

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, r in self._rounds.items()
            if float(r.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._rounds[key]

    def _enforce_caps_locked(self) -> None:
        if len(self._rounds) > _MAX_ACTIVE_ROUNDS:
            ordered = sorted(
                self._rounds.items(),
                key=lambda kv: float(kv[1].get("created_at", 0.0)),
                reverse=True,
            )[:_MAX_ACTIVE_ROUNDS]
            self._rounds = dict(ordered)
        if len(self._conv_stats) > _MAX_TRACKED_CONVERSATIONS:
            ordered_s = sorted(
                self._conv_stats.items(),
                key=lambda kv: int(kv[1].get("total_rounds", 0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._conv_stats = dict(ordered_s)
        if len(self._recent_reveals) > _MAX_TRACKED_CONVERSATIONS:
            ordered_r = sorted(
                self._recent_reveals.items(),
                key=lambda kv: float((kv[1][-1] if kv[1] else {}).get("revealed_at", 0.0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._recent_reveals = dict(ordered_r)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_dilemmas"), dict):
            for did, entry in raw["custom_dilemmas"].items():
                if not isinstance(entry, Mapping):
                    continue
                try:
                    norm = self._validate_custom_dilemma({**entry, "id": did})
                except (ValueError, TypeError, KeyError):
                    norm = None
                if norm is not None and norm["id"] not in self._builtin_by_id:
                    self._custom_dilemmas[norm["id"]] = norm
        if isinstance(raw.get("rounds"), dict):
            now = time.time()
            for key, r in raw["rounds"].items():
                if (
                    isinstance(r, dict)
                    and isinstance(r.get("commits"), dict)
                    and "option_a" in r
                    and "option_b" in r
                    and float(r.get("expires_at", 0.0)) > now
                ):
                    self._rounds[str(key)] = r
        if isinstance(raw.get("recent_dilemmas"), dict):
            for key, items in raw["recent_dilemmas"].items():
                if isinstance(items, list):
                    self._recent_dilemmas[str(key)] = [
                        str(x) for x in items[-_MAX_RECENT_DILEMMAS:] if isinstance(x, str)
                    ]
        if isinstance(raw.get("conv_stats"), dict):
            for key, st in raw["conv_stats"].items():
                if isinstance(st, dict):
                    self._conv_stats[str(key)] = {
                        "total_rounds": max(0, int(st.get("total_rounds", 0) or 0)),
                        "matched_rounds": max(0, int(st.get("matched_rounds", 0) or 0)),
                        "mismatched_rounds": max(0, int(st.get("mismatched_rounds", 0) or 0)),
                        "streak": max(0, int(st.get("streak", 0) or 0)),
                        "best_streak": max(0, int(st.get("best_streak", 0) or 0)),
                        "a_picks_user": max(0, int(st.get("a_picks_user", 0) or 0)),
                        "b_picks_user": max(0, int(st.get("b_picks_user", 0) or 0)),
                        "a_picks_bot": max(0, int(st.get("a_picks_bot", 0) or 0)),
                        "b_picks_bot": max(0, int(st.get("b_picks_bot", 0) or 0)),
                    }
        if isinstance(raw.get("recent_reveals"), dict):
            for key, items in raw["recent_reveals"].items():
                if isinstance(items, list):
                    self._recent_reveals[str(key)] = [
                        dict(x) for x in items[-_MAX_RECENT_REVEALS_PER_CONV:] if isinstance(x, dict)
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
                    "custom_dilemmas": self._custom_dilemmas,
                    "rounds": self._rounds,
                    "recent_dilemmas": self._recent_dilemmas,
                    "conv_stats": self._conv_stats,
                    "recent_reveals": self._recent_reveals,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
