"""Two-way chat-native Surprise Mystery Box game (Bot <-> User blind picks).

Lives directly in everyday QQ / WeChat chat:
- Bot -> User: server seals 2-6 randomized multi-slot boxes and reveals ONLY tactile
  wrapper clues until the user chooses a box; remaining boxes can be peeked after opening.
- User -> Bot: user seals either a randomized theme batch or their own secret custom boxes
  (via chat command or Admin UI private box form). Bot sees ONLY wrapper clues until it
  commits to picking one, creating genuine spoiler-free blind reactions.
- Zero WebUI game room, zero match_recap pollution; stays purely in chat history.
"""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import random
import re
import secrets
import threading
import time
from typing import Any, Literal, Mapping, Sequence

from .chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

RecipientKind = Literal["user", "bot"]
RarityKind = Literal["common", "rare", "secret"]

_POOL_ID_RE = re.compile(r"^[a-z0-9_]{2,32}$")
_MAX_CUSTOM_POOLS = 30
_MAX_ENTRIES_PER_POOL = 120
_MAX_SLOTS_PER_POOL = 8
_MAX_OPTIONS_PER_SLOT = 80
_MAX_RECENT_SIGNATURES = 36
_MAX_ACTIVE_BATCHES = 120
_DEFAULT_BATCH_TTL_SECONDS = 24 * 3600

_RARITY_LABELS: dict[str, str] = {
    "common": "常规款",
    "rare": "稀有款",
    "secret": "隐藏彩蛋款",
}

_AI_VARIATION_SEEDS: tuple[str, ...] = (
    "经典王道 · 质感拉满",
    "出其不意 · 反差趣味",
    "轻巧精致 · 便携小心机",
    "温柔氛围 · 沉浸仪式感",
    "高阶玩法 · 稀有限定感",
    "俏皮恶作剧 · 意想不到的反转",
    "微甜心动 · 专属定制感",
    "神秘暗夜 · 悬念拉满",
    "双人互动 · 必须配合完成",
    "复古质感 · 典藏奇物",
    "极简纯粹 · 直击主题核心",
    "层层套娃 · 盒中藏小惊喜",
    "柔软治愈 · 细节满格",
    "大胆破格 · 脑洞大开",
    "限定联名 · 稀缺纪念款",
    "感官聚焦 · 强调触感与氛围",
)


def parse_ai_pregenerated_boxes(
    raw_text: str,
    expected_indices: Sequence[int],
) -> dict[int, dict[str, Any]]:
    """Parse structured JSON box items returned by a background LLM pre-generation call."""
    text = str(raw_text or "").strip()
    if not text:
        return {}
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()

    parsed: Any = None
    try:
        parsed = json.loads(text)
    except ValueError:
        arr_start = text.find("[")
        arr_end = text.rfind("]")
        obj_start = text.find("{")
        obj_end = text.rfind("}")
        slices: list[str] = []
        if arr_start != -1 and arr_end > arr_start:
            slices.append(text[arr_start : arr_end + 1])
        if obj_start != -1 and obj_end > obj_start:
            slices.append(text[obj_start : obj_end + 1])
        for chunk in slices:
            try:
                parsed = json.loads(chunk)
                break
            except ValueError:
                continue

    raw_items: list[Any] = []
    if isinstance(parsed, list):
        raw_items = parsed
    elif isinstance(parsed, dict):
        for key in ("boxes", "items", "results"):
            if isinstance(parsed.get(key), list):
                raw_items = parsed[key]
                break
        if not raw_items and (parsed.get("title") or parsed.get("content") or parsed.get("slots")):
            raw_items = [parsed]
    if not raw_items:
        return {}

    valid_idx_list = [int(i) for i in expected_indices if int(i) > 0]
    valid_idx_set = set(valid_idx_list)
    out: dict[int, dict[str, Any]] = {}
    fallback_cursor = 0

    for item in raw_items:
        if not isinstance(item, Mapping):
            continue
        idx_val: int | None = None
        for idx_key in ("index", "box_index", "id"):
            if item.get(idx_key) is not None:
                try:
                    cand = int(item[idx_key])
                    if cand in valid_idx_set and cand not in out:
                        idx_val = cand
                        break
                except (TypeError, ValueError):
                    pass
        if idx_val is None:
            while fallback_cursor < len(valid_idx_list) and valid_idx_list[fallback_cursor] in out:
                fallback_cursor += 1
            if fallback_cursor >= len(valid_idx_list):
                break
            idx_val = valid_idx_list[fallback_cursor]
            fallback_cursor += 1

        slots_clean: list[dict[str, str]] = []
        raw_slots = item.get("slots")
        if isinstance(raw_slots, list):
            for s in raw_slots[:6]:
                if isinstance(s, Mapping):
                    lbl = _clean(s.get("label") or s.get("name"), 24)
                    val = _clean(s.get("value") or s.get("content"), 220)
                    if lbl and val:
                        slots_clean.append({"label": lbl, "value": val})
        elif isinstance(raw_slots, Mapping):
            for k, v in list(raw_slots.items())[:6]:
                lbl = _clean(k, 24)
                val = _clean(v, 220)
                if lbl and val:
                    slots_clean.append({"label": lbl, "value": val})

        title = _clean(item.get("title") or item.get("name") or item.get("content"), 80)
        detail = _clean(item.get("detail") or item.get("description") or item.get("content"), 240)
        if not slots_clean:
            if title:
                slots_clean.append({"label": "盲盒内容", "value": title})
            if detail and detail != title:
                slots_clean.append({"label": "细节特色", "value": detail})
        if not title and slots_clean:
            title = _clean(slots_clean[0]["value"], 80)
        if not title and not slots_clean:
            continue

        out[idx_val] = {
            "title": title,
            "slots": slots_clean,
            "secret_note": _clean(item.get("secret_note") or item.get("secret"), 180),
            "visual_hint": _clean(item.get("visual_hint"), 240),
        }
    return out

_WRAPPER_CLUES: tuple[tuple[str, str], ...] = (
    ("贴着星轨邮票的浅蓝方盒", "拿起来很轻，角落画着一颗小流星"),
    ("系着酒红丝绒缎带的暗纹礼盒", "表面微凉，晃一下听不出里面的重量"),
    ("磨砂奶油白小铁罐", "轻轻摇一摇，里面发出清脆的叮当声"),
    ("牛皮纸火漆封口信封盒", "蜡印上压着弯月纹样，还带着一点纸香"),
    ("薄荷绿透明磨砂扭蛋壳", "隐约透出一点色块，但完全看不清形状"),
    ("复古木纹抽屉小盲盒", "拿在手里沉甸甸的，似乎塞得很满"),
    ("银箔折纸菱形小盒", "在灯光下会泛淡淡虹光，边角折得一丝不苟"),
    ("贴满涂鸦贴纸的俏皮圆筒盒", "盒盖上写着一行小字：『不许偷看』"),
    ("深空紫烫金星云盒", "封条贴得严严实实，透着一股神秘感"),
    ("淡樱粉布艺束口盲袋", "摸起来软软的，里面似乎夹着一张硬卡纸"),
    ("琥珀色微光玻璃纹礼盒", "掂起来分量正好，丝带尾端系着小铃铛"),
    ("黑金棋盘格硬壳盲盒", "像藏着什么小机关，开盒前完全猜不透"),
)


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _clean_list(values: Any, *, max_items: int, item_limit: int) -> list[str]:
    if not isinstance(values, (list, tuple)):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        text = _clean(raw, item_limit)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
            if len(out) >= max_items:
                break
    return out


BUILTIN_BOX_POOLS: tuple[dict[str, Any], ...] = (
    {
        "pool_id": "outfit",
        "name": "今日穿搭盲盒",
        "aliases": ["穿搭", "造型", "衣服", "换装", "outfit"],
        "description": "多槽位随机组合风格穿搭与隐藏小道具，附视觉描述，装了生图工具还能顺手画一张。",
        "icon": "shirt",
        "mode": "slots",
        "builtin": True,
        "slots": [
            {
                "label": "整体风格",
                "options": [
                    "甜酷学院风",
                    "日系松弛早秋风",
                    "星夜复古轻礼服",
                    "元气运动街头风",
                    "雨后书店文艺风",
                    "赛博霓虹机能风",
                    "法式慵懒午后风",
                    "新中式清冷竹韵风",
                ],
            },
            {
                "label": "上装主件",
                "options": [
                    "米白针织开衫配浅蓝条纹衬衫",
                    "海军领短款学院风衬衫配藏青领结",
                    "落肩雾霾蓝牛仔外套配纯棉白T",
                    "焦糖色格纹小西装配高领修身内搭",
                    "月白色立领盘扣轻纱短衫",
                    "拼色连帽机能冲锋衣配银色拉链装饰",
                    "鹅黄色泡泡袖方领雪纺衬衫",
                    "墨绿丝绒短款马甲配白衬衫",
                ],
            },
            {
                "label": "下装与鞋袜",
                "options": [
                    "深蓝百褶裙配过膝袜与小皮鞋",
                    "高腰阔腿丹宁长裤配复古帆布鞋",
                    "燕麦色垂感西装裤配乐福鞋",
                    "星空渐变轻纱中长裙配系带短靴",
                    "工装束脚长裤配荧光细节老爹鞋",
                    "茶棕色灯芯绒半身裙配玛丽珍鞋",
                    "水墨晕染马面裙配浅色绣花平底鞋",
                ],
            },
            {
                "label": "点睛配饰",
                "options": [
                    "银色星月锁骨链 + 细框金丝眼镜",
                    "复古贝雷帽 + 迷你邮差斜挎包",
                    "珍珠发夹 + 复古棕色皮带手表",
                    "头戴式复古银色耳机 + 金属星芒胸针",
                    "丝绸印花小方巾 + 透明胶片挂件",
                    "流苏玉坠耳饰 + 折叠小团扇",
                ],
            },
        ],
        "secrets": [
            "盒底压着一枚『今日穿搭满分评委徽章』，附纸条：今天出门回头率 +50%",
            "藏着一副猫耳造型发箍，纸条写着：『只准戴给我看三分钟』",
            "压着一张拍立得相纸，空白处写着：『这套必须留一张合影』",
            "附带一枚会发光的小星星胸针，纸条：『抽到隐藏款，今天由对方夸赞穿搭三句』",
            "盒角塞着一张神秘换装券：『可以指定把其中一件配饰换成你最喜欢的颜色』",
        ],
        "followups": [
            "直接按这套搭配画一张看看效果（如已配备生图能力）",
            "穿上这套开启一段对应的日常小剧场",
            "点评这套穿搭打个分，或者指定改掉其中一件配饰",
        ],
        "visual_hint_template": "{整体风格}穿搭，{上装主件}，{下装与鞋袜}，配饰为{点睛配饰}，自然柔和光影，精致细腻画风",
    },
    {
        "pool_id": "mini_theater",
        "name": "突袭小剧场盲盒",
        "aliases": ["小剧场", "剧场", "情景", "演绎", "剧本", "theater", "mini_theater"],
        "description": "随机抽出一套舞台场景、突发状况与趣味限制，拆开就能直接在聊天里演 3 到 5 轮。",
        "icon": "clapperboard",
        "mode": "slots",
        "builtin": True,
        "slots": [
            {
                "label": "舞台场景",
                "options": [
                    "午夜还在亮灯的 24 小时便利店",
                    "下起阵雨的黄昏电车站台",
                    "打烊前十分钟的旧书店二楼",
                    "挂满纸灯笼的夏夜天台",
                    "刚停电三秒钟的复古电梯间",
                    "海风微凉的凌晨灯塔咖啡馆",
                    "下课后空无一人的夕阳音乐教室",
                ],
            },
            {
                "label": "突发小插曲",
                "options": [
                    "最后一杯热可可同时被两个人伸手拿住",
                    "突然发现两人拿错了外形一模一样的伞",
                    "一只三花猫跳上桌子，嘴里叼着一张写着暗号的纸条",
                    "广播里突然放起了两人都偷偷循环过的冷门老歌",
                    "手机同时只剩 1% 电量，外面雨越下越大",
                    "从旧书里滑出一张十年前写给未来自己的明信片",
                ],
            },
            {
                "label": "趣味设定/小约束",
                "options": [
                    "嘴硬心软模式：明明很在意，但前三句都要装作不在乎",
                    "侦探直觉模式：把对方当成“嫌疑人”认真盘问细节",
                    "傲娇互夸模式：每句话末尾都要顺手夹带一句不动声色的夸奖",
                    "密谋搭档模式：像在执行绝密任务一样小声商量下一步",
                    "反差认真模式：用极其正式的新闻播报或法庭口吻聊日常小事",
                ],
            },
        ],
        "secrets": [
            "隐藏剧本卡『反转一分钟』：演到第 3 轮时，角色立场必须突然反转一次",
            "隐藏道具『一枚旧电影票根』：剧情里必须自然提到这张票根的来历",
            "隐藏台词卡：接下来的对话里必须不露痕迹地夹进『其实我等你好久了』",
            "隐藏彩蛋『双人暗号』：谁先笑场谁就欠对方一杯奶茶",
        ],
        "followups": [
            "立刻按这个设定在聊天里开演 3 轮",
            "把角色身份互换一下再来演",
            "先给这段小剧场起一个电影片名",
        ],
        "visual_hint_template": "{舞台场景}，{突发小插曲}，电影感构图与温暖氛围光",
    },
    {
        "pool_id": "daily_treat",
        "name": "日常投喂与小礼盒",
        "aliases": ["投喂", "零食", "礼物", "小礼盒", "奶茶", "吃的", "treat", "daily_treat"],
        "description": "随机拆出暖心饮品、小零食、桌面小物与手写便签，早午晚安闲聊百搭。",
        "icon": "coffee",
        "mode": "slots",
        "builtin": True,
        "slots": [
            {
                "label": "主打饮品",
                "options": [
                    "三分糖去冰桂花乌龙轻乳茶",
                    "微甜海盐焦糖热拿铁",
                    "冰镇白桃气泡美式",
                    "热乎乎的烤布蕾波波鲜奶",
                    "青提茉莉冷泡茶",
                    "肉桂苹果热红茶（无酒精版）",
                    "抹茶芝士奶盖冰沙",
                ],
            },
            {
                "label": "搭配小食",
                "options": [
                    "刚出炉外酥里软的黄油可颂",
                    "半熟芝士小蛋糕两枚",
                    "海苔肉松脆皮泡芙",
                    "草莓奶油大福",
                    "焦糖海盐爆米花小桶",
                    "现烤红薯布丁塔",
                    "抹茶生巧小方盒",
                ],
            },
            {
                "label": "随盒小物",
                "options": [
                    "一卷星空烫金和纸胶带",
                    "会变温显色的陶瓷马克杯",
                    "软乎乎的小猫爪解压捏捏",
                    "自带清淡雪松香的便携护手霜",
                    "一枚刻着幸运星的黄铜书签",
                    "迷你便携拍立得相框",
                ],
            },
            {
                "label": "手写便签",
                "options": [
                    "『今天已经很努力了，先歇五分钟再忙也不迟。』",
                    "『喝完这杯，烦心事自动清零 30%。』",
                    "『如果今天过得一般，那这份甜度由我补齐。』",
                    "『记得多喝温水，别偷偷熬太晚哦。』",
                    "『这份投喂不收钱，只要你今天开心一点点。』",
                ],
            },
        ],
        "secrets": [
            "盒底藏着一张『无条件顺毛券』：今天随时可以兑换一次专属安慰或夸夸",
            "附带『夜宵豁免卡』：今晚加餐零心理负担（口头有效）",
            "隐藏彩蛋『双倍好运糖』：抽中隐藏款，许一个小愿望说给我听吧",
            "压着一张『指定点歌券』：可以让我给你推一首符合此刻心情的歌",
        ],
        "followups": [
            "聊聊你今天真实想吃/想喝什么，要不要真去点一杯",
            "立刻兑现盒子里的小纸条或隐藏券",
            "反手也塞一个投喂盲盒回来让对方挑",
        ],
        "visual_hint_template": "温馨治愈插画风格，桌上摆着{主打饮品}与{搭配小食}，旁边放着{随盒小物}和一张手写小卡片",
    },
    {
        "pool_id": "party_dare",
        "name": "整活与挑战盲盒",
        "aliases": ["整活", "挑战", "真心话", "大冒险", "惩罚", "派对", "dare", "party_dare"],
        "description": "趣味头衔、限时口癖与轻量真心话/小挑战，私聊逗乐或群聊抢盒都很有节目效果。",
        "icon": "sparkles",
        "mode": "slots",
        "builtin": True,
        "slots": [
            {
                "label": "今日限定头衔",
                "options": [
                    "『首席摸鱼鉴赏家』",
                    "『星光幸运锦鲤』",
                    "『嘴硬王者候选人』",
                    "『气氛组特派员』",
                    "『熬夜冠军预备役』",
                    "『冷静吐槽大师』",
                    "『神秘彩蛋猎手』",
                ],
            },
            {
                "label": "限时聊天效果",
                "options": [
                    "接下来 3 句每句末尾必须带一个『喵~』或可爱拟声词",
                    "接下来 3 句必须用极其正经的古风或文言腔说话",
                    "接下来 3 句里不能出现『我』字，改用第三人称自称",
                    "接下来 3 句必须先夸对方一句，再说正事",
                    "接下来 3 句假装自己刚穿越到 2099 年回来汇报见闻",
                    "免惩罚安全格：本轮不加口癖，反而可以给对方指定一个口癖",
                ],
            },
            {
                "label": "互动小挑战",
                "options": [
                    "真心话：分享一个最近让你突然开心了一下的小瞬间",
                    "真心话：如果明天凭空多出 24 小时假期，你最想干嘛？",
                    "快问快答：用三个词形容你此刻对我的第一印象",
                    "脑洞题：给对方起一个今天限定的新外号并解释由来",
                    "小任务：发一张相册里最近拍的风景/美食/有趣截图（或文字描述）",
                    "互夸挑战：说出对方一个你平时很少挂在嘴边的优点",
                ],
            },
        ],
        "secrets": [
            "隐藏神卡『反弹盾牌』：可以把本次限时口癖原封不动反弹给对面执行！",
            "隐藏卡『双倍加码』：本轮互动小挑战由双方各答一次",
            "隐藏卡『特权通行证』：跳过本次挑战，改为直接向对面提一个任意真心话问题",
            "隐藏彩蛋『神秘红包口令（精神版）』：赢得全场掌声与专属彩虹屁三连",
        ],
        "followups": [
            "立刻兑现盒里的口癖/小挑战，聊满 3 轮",
            "使用隐藏卡（如果有）或者改抽一个别的盒子",
            "发一排自定义整活盲盒反击让对方盲选",
        ],
        "visual_hint_template": "",
    },
    {
        "pool_id": "daily_adventure",
        "name": "奇遇日程与约会灵感盒",
        "aliases": ["奇遇", "约会", "日程", "出行", "灵感", "散步", "adventure", "daily_adventure"],
        "description": "抽取一套随机时段氛围、微出行灵感与隐藏小插曲，适合周末闲聊或云约会。",
        "icon": "compass",
        "mode": "slots",
        "builtin": True,
        "slots": [
            {
                "label": "时段与氛围",
                "options": [
                    "微风轻拂的周六清晨九点",
                    "金色阳光斜照的午后三点半",
                    "晚霞铺满整片天空的傍晚六点",
                    "霓虹刚亮起的夏夜八点",
                    "飘着细雨的安静周日下午",
                    "星空清透的秋夜十点",
                ],
            },
            {
                "label": "目的地灵感",
                "options": [
                    "老城区藏在巷子里的黑胶唱片咖啡馆",
                    "能看见整条江面的落日观景步道",
                    "琳琅满目的手作市集与旧物摊",
                    "安静得能听见翻书声的独立艺术书店",
                    "人很少的植物园玻璃温室",
                    "海边吹风的深夜便利店露天长椅",
                ],
            },
            {
                "label": "一起做的小事",
                "options": [
                    "各自花 20 块给对方挑一件最离谱但有用的小礼物",
                    "用手机互拍三张“假装在电影里”的氛围照",
                    "轮流点一首歌共享同一副耳机听完",
                    "点两份没吃过的甜品互相评价打分",
                    "漫无目的地走两条没走过的街道，遇路口猜拳决定左右转",
                    "找家小店坐下来写两张寄给明年今天的明信片",
                ],
            },
        ],
        "secrets": [
            "隐藏插曲『偶遇流浪橘猫带路』：跟着它拐进巷尾，意外发现一家超好吃的糖水铺",
            "隐藏插曲『街头吉他手刚好唱起熟悉的副歌』：情绪瞬间拉满",
            "隐藏纪念物『两枚印错图案的扭蛋徽章』：刚好拼成一对",
            "隐藏彩蛋『临时升级』：行程最后自动追加一场星空夜宵局",
        ],
        "followups": [
            "就按这份日程直接在聊天里云逛一圈",
            "把今天这段奇遇画面画下来做纪念",
            "把其中最喜欢的一条存成下次真实出门的清单",
        ],
        "visual_hint_template": "{时段与氛围}，在{目的地灵感}，{一起做的小事}，治愈细腻插画风，柔和电影光影",
    },
)


def parse_chat_seal_spec(raw_text: str) -> list[dict[str, Any]]:
    """Parse user chat text like ``蓝盒=内容1 | 红盒=内容2 // 隐藏彩蛋`` into sealed items."""
    text = str(raw_text or "").strip()
    if not text:
        raise ValueError(
            "请按「包装=内容 | 包装=内容」或「内容1 | 内容2」填写至少 2 个盲盒，"
            "可用 // 追加隐藏小纸条。"
        )
    # Split on pipe, Chinese pipe, semicolon, or newline.
    parts = [
        segment.strip()
        for segment in re.split(r"[|｜;；\r\n]+", text)
        if segment.strip()
    ]
    if len(parts) < 2:
        raise ValueError("至少需要填写 2 个盲盒，用 |（或换行）分隔各个盒子。")
    if len(parts) > 6:
        raise ValueError("单次最多封存 6 个盲盒。")

    items: list[dict[str, Any]] = []
    for part in parts:
        body, _, secret_part = part.partition("//")
        secret_note = _clean(secret_part, 160)
        wrapper = ""
        content = body.strip()
        # Allow wrapper=content or wrapper:content when prefix is short and distinct.
        for sep in ("=", "＝"):
            if sep in content:
                left, right = content.split(sep, 1)
                if left.strip() and right.strip():
                    wrapper = _clean(left, 40)
                    content = right.strip()
                break
        else:
            for sep in ("：", ":"):
                if sep in content:
                    left, right = content.split(sep, 1)
                    if 1 <= len(left.strip()) <= 20 and right.strip():
                        wrapper = _clean(left, 40)
                        content = right.strip()
                    break
        cleaned_content = _clean(content, 240)
        if not cleaned_content:
            raise ValueError("存在空白内容的盲盒，请检查分隔符。")
        items.append(
            {
                "wrapper": wrapper,
                "content": cleaned_content,
                "secret_note": secret_note,
            }
        )
    return items


class SurpriseBoxGame(BaseChatGame):
    """Chat-native two-way mystery box engine with custom pools and sealed blind picks."""

    descriptor = ChatGameDescriptor(
        game_id="surprise_box",
        name="双向惊喜盲盒",
        tagline="聊着聊着就能摆盒选号，支持你给 Bot 塞暗箱让它真盲选",
        description=(
            "纯聊天触发、不跳转游戏房间、不污染棋牌复盘。支持 Bot 摆盒给用户挑、"
            "用户发盒/私密塞暗箱让 Bot 真盲选、拆后偷看未选盒，以及管理台自定义盒池。"
        ),
        category="daily_surprise",
        icon="gift",
        tool_name="game_companion_surprise_box",
        commands=("/盲盒", "/game 盲盒", "/game 给Bot摆盒", "/game 塞盲盒"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path,
        *,
        default_box_count: int = 3,
        allow_peek: bool = True,
        secret_rate: int = 18,
        allow_instant_theme: bool = True,
        instant_allow_group: bool = True,
        batch_ttl_seconds: int = _DEFAULT_BATCH_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = Path(storage_path)
        self.default_box_count = max(2, min(int(default_box_count), 6))
        self.allow_peek = bool(allow_peek)
        self.secret_rate = max(0, min(int(secret_rate), 50))
        self.allow_instant_theme = bool(allow_instant_theme)
        self.instant_allow_group = bool(instant_allow_group)
        self.batch_ttl_seconds = max(300, int(batch_ttl_seconds))

        self._builtin_by_id: dict[str, dict[str, Any]] = {
            pool["pool_id"]: deepcopy(pool) for pool in BUILTIN_BOX_POOLS
        }
        self._disabled_builtins: set[str] = set()
        self._custom_pools: dict[str, dict[str, Any]] = {}
        self._batches: dict[str, dict[str, Any]] = {}
        self._recent_signatures: dict[str, list[str]] = {}
        self._stats: dict[str, int] = {
            "total_prepared": 0,
            "total_opened": 0,
            "secret_opened": 0,
            "bot_picked": 0,
            "user_sealed": 0,
            "total_declined": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "default_box_count" in settings:
                try:
                    self.default_box_count = max(2, min(int(settings["default_box_count"]), 6))
                except (TypeError, ValueError):
                    pass
            if "allow_peek" in settings:
                self.allow_peek = bool(settings["allow_peek"])
            if "secret_rate" in settings:
                try:
                    self.secret_rate = max(0, min(int(settings["secret_rate"]), 50))
                except (TypeError, ValueError):
                    pass
            if "allow_instant_theme" in settings:
                self.allow_instant_theme = bool(settings["allow_instant_theme"])
            if "instant_allow_group" in settings:
                self.instant_allow_group = bool(settings["instant_allow_group"])
            if "disabled_builtin_pools" in settings and isinstance(
                settings["disabled_builtin_pools"], (list, tuple, set)
            ):
                self._disabled_builtins = {
                    str(pid).strip()
                    for pid in settings["disabled_builtin_pools"]
                    if str(pid).strip() in self._builtin_by_id
                }
                self._save_locked()

    # ------------------------------------------------------------------
    # Pool resolution & CRUD
    # ------------------------------------------------------------------

    def _filter_pool_for_conv(
        self,
        pool: Mapping[str, Any],
        conv: ChatConversation | None,
    ) -> dict[str, Any] | None:
        if not is_target_visible(pool.get("private_targets"), conv):
            return None
        item = deepcopy(dict(pool))
        if item.get("mode") == "simple":
            visible_entries = [
                entry
                for entry in (item.get("entries") or ())
                if is_target_visible(entry.get("private_targets"), conv)
            ]
            if not visible_entries:
                return None
            item["entries"] = visible_entries
        return item

    def all_pools(
        self,
        *,
        include_disabled: bool = True,
        conv: ChatConversation | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            result: list[dict[str, Any]] = []
            for pool in BUILTIN_BOX_POOLS:
                pid = pool["pool_id"]
                enabled = pid not in self._disabled_builtins
                if not include_disabled and not enabled:
                    continue
                item = deepcopy(pool)
                item["enabled"] = enabled
                item["private_targets"] = []
                result.append(item)
            for pool in self._custom_pools.values():
                enabled = pool.get("enabled", True) is not False
                if not include_disabled and not enabled:
                    continue
                item = deepcopy(pool)
                item["builtin"] = False
                item["enabled"] = enabled
                item["private_targets"] = normalize_private_targets(
                    item.get("private_targets")
                )
                if conv is not None:
                    filtered = self._filter_pool_for_conv(item, conv)
                    if filtered is None:
                        continue
                    item = filtered
                result.append(item)
            return result

    def list_pools(
        self,
        conv: ChatConversation | None = None,
        *,
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        """List pools visible to ``conv`` (private-scoped pools never leak when conv is None/group)."""
        with self._lock:
            result: list[dict[str, Any]] = []
            for pool in BUILTIN_BOX_POOLS:
                pid = pool["pool_id"]
                enabled = pid not in self._disabled_builtins
                if not include_disabled and not enabled:
                    continue
                item = deepcopy(pool)
                item["enabled"] = enabled
                item["private_targets"] = []
                result.append(item)
            for pool in self._custom_pools.values():
                enabled = pool.get("enabled", True) is not False
                if not include_disabled and not enabled:
                    continue
                item = deepcopy(pool)
                item["builtin"] = False
                item["enabled"] = enabled
                item["private_targets"] = normalize_private_targets(
                    item.get("private_targets")
                )
                filtered = self._filter_pool_for_conv(item, conv)
                if filtered is not None:
                    result.append(filtered)
            return result

    @staticmethod
    def _build_instant_pool(
        theme: str, conv: ChatConversation | None = None
    ) -> dict[str, Any]:
        """Synthesize an ephemeral (non-persisted) AI box pool for any ad-hoc theme."""
        clean_theme = _clean(theme, 64) or "即时惊喜盲盒"
        scope_label = (
            "群聊公共场合"
            if (conv is not None and conv.scope == "group")
            else "私聊互动场合"
        )
        return {
            "pool_id": "instant_adhoc",
            "name": clean_theme,
            "aliases": [],
            "description": f"即时自由主题盲盒：{clean_theme}",
            "icon": "sparkles",
            "mode": "ai_prompt",
            "builtin": False,
            "ephemeral": True,
            "enabled": True,
            "private_targets": [],
            "ai_prompt": (
                f"本次为即时自由主题「{clean_theme}」盲盒（当前场合：{scope_label}）。"
                "请完全结合你的人设、你与对方的真实关系亲密度、当前场合与近期聊天上下文，"
                "自主把握风格、尺度与细节，现场生成贴合该主题且富有惊喜感的盲盒内容；"
                "若该主题在当前关系或场合下违背你的人设与边界，你完全可以直接按人设拒绝。"
            ),
            "ai_secret_prompt": (
                f"围绕「{clean_theme}」追加一份更有反差感或惊喜感的隐藏彩蛋，尺度与氛围仍由你按人设与场合自行把握。"
            ),
            "ai_dimensions": [],
            "ai_pregenerate": False,
            "ai_provider_id": "",
            "secrets": [],
            "followups": [],
            "visual_hint_template": "",
        }

    def _resolve_pool(
        self,
        theme: str = "",
        *,
        conv: ChatConversation | None = None,
    ) -> dict[str, Any]:
        """Resolve a theme query/alias to one enabled pool visible to ``conv``, or an instant AI pool."""
        enabled_pools = self.list_pools(conv=conv, include_disabled=False)
        query = _clean(theme, 64).lower()
        if not query or query in {"random", "随机", "任意", "随便", "mix", "混抽", "all"}:
            if not enabled_pools:
                raise ValueError("当前没有已启用的盲盒主题池，请先在管理台启用至少一个主题池。")
            return self._rng.choice(enabled_pools)
        for pool in enabled_pools:
            if pool["pool_id"].lower() == query or pool["name"].lower() == query:
                return pool
            aliases = [str(a).lower() for a in pool.get("aliases") or ()]
            if query in aliases:
                return pool
        # Fuzzy substring match on name / aliases / pool_id.
        for pool in enabled_pools:
            haystack = " ".join(
                [
                    pool["pool_id"].lower(),
                    pool["name"].lower(),
                    *(str(a).lower() for a in pool.get("aliases") or ()),
                ]
            )
            if query in haystack:
                return pool
        if self.allow_instant_theme:
            if conv is not None and conv.scope == "group" and not self.instant_allow_group:
                names = "、".join(p["name"] for p in enabled_pools[:8]) or "暂无"
                raise ValueError(
                    f"群聊未开放「即时自由主题盲盒」，找不到已预设主题「{theme}」；可用主题：{names}"
                )
            return self._build_instant_pool(theme, conv=conv)
        names = "、".join(p["name"] for p in enabled_pools[:8]) or "暂无"
        raise ValueError(f"找不到盲盒主题「{theme}」；可用主题：{names}")

    def toggle_builtin_pool(self, pool_id: str, enabled: bool) -> dict[str, Any]:
        pid = str(pool_id or "").strip()
        with self._lock:
            if pid not in self._builtin_by_id:
                raise ValueError(f"不存在内置盲盒主题池：{pid}")
            if enabled:
                self._disabled_builtins.discard(pid)
            else:
                self._disabled_builtins.add(pid)
            self._save_locked()
            return {"pool_id": pid, "enabled": pid not in self._disabled_builtins}

    def save_custom_pool(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        normalized = self._validate_custom_pool(raw)
        pid = normalized["pool_id"]
        with self._lock:
            if pid in self._builtin_by_id:
                raise ValueError(f"盒池 ID「{pid}」与内置主题冲突，请换一个英文标识。")
            if pid not in self._custom_pools and len(self._custom_pools) >= _MAX_CUSTOM_POOLS:
                raise ValueError(f"自定义盒池数量已达上限（{_MAX_CUSTOM_POOLS} 个）。")
            self._custom_pools[pid] = normalized
            self._save_locked()
            return deepcopy(normalized)

    def delete_custom_pool(self, pool_id: str) -> bool:
        pid = str(pool_id or "").strip()
        with self._lock:
            if pid not in self._custom_pools:
                raise ValueError(f"找不到自定义盒池：{pid}")
            del self._custom_pools[pid]
            self._save_locked()
            return True

    def export_custom_pools(self, *, include_private: bool = True) -> dict[str, Any]:
        with self._lock:
            pools: list[dict[str, Any]] = []
            for pool in self._custom_pools.values():
                if not include_private and pool.get("private_targets"):
                    continue
                copied = deepcopy(pool)
                if not include_private and copied.get("mode") == "simple":
                    copied["entries"] = [
                        e for e in (copied.get("entries") or ()) if not e.get("private_targets")
                    ]
                    if not copied["entries"]:
                        continue
                pools.append(copied)
            return {
                "schema": "starlight.surprise_box_pools.v1",
                "exported_at": round(time.time(), 3),
                "pools": pools,
            }

    def import_custom_pools(
        self, payload: Any, *, overwrite: bool = False
    ) -> dict[str, Any]:
        if isinstance(payload, dict) and isinstance(payload.get("pools"), list):
            raw_list = payload["pools"]
        elif isinstance(payload, list):
            raw_list = payload
        elif isinstance(payload, dict) and payload.get("pool_id"):
            raw_list = [payload]
        else:
            raise ValueError("导入格式无效：需要包含 pools 数组或单个盒池对象。")
        if not raw_list:
            raise ValueError("导入列表中没有任何盒池。")
        validated = [self._validate_custom_pool(item) for item in raw_list[:_MAX_CUSTOM_POOLS]]
        imported: list[str] = []
        skipped: list[str] = []
        with self._lock:
            for pool in validated:
                pid = pool["pool_id"]
                if pid in self._builtin_by_id:
                    skipped.append(f"{pid}（与内置主题重名）")
                    continue
                if pid in self._custom_pools and not overwrite:
                    skipped.append(f"{pid}（已存在）")
                    continue
                if pid not in self._custom_pools and len(self._custom_pools) >= _MAX_CUSTOM_POOLS:
                    skipped.append(f"{pid}（超过上限）")
                    continue
                self._custom_pools[pid] = pool
                imported.append(pid)
            self._save_locked()
        return {"imported": imported, "skipped": skipped, "count": len(imported)}

    def _validate_custom_pool(self, raw: Any) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("盒池定义必须是 JSON 对象。")
        pool_id = str(raw.get("pool_id") or "").strip().lower()
        if not _POOL_ID_RE.fullmatch(pool_id):
            raise ValueError("盒池 ID 仅支持 2-32 位小写字母、数字和下划线（如 my_pool）。")
        name = _clean(raw.get("name"), 40)
        if not name:
            raise ValueError("盒池名称不能为空。")
        description = _clean(raw.get("description"), 180) or "自定义盲盒主题池"
        aliases = _clean_list(raw.get("aliases"), max_items=10, item_limit=24)
        mode = str(raw.get("mode") or "simple").strip().lower()
        if mode not in {"simple", "slots", "ai_prompt"}:
            raise ValueError(
                "盒池模式仅支持 simple（极简清单）、slots（多槽位组合）或 ai_prompt（AI 自由生成）。"
            )
        enabled = raw.get("enabled", True) is not False
        followups = _clean_list(raw.get("followups"), max_items=6, item_limit=100)
        secrets_list = _clean_list(raw.get("secrets"), max_items=40, item_limit=160)
        visual_tpl = _clean(raw.get("visual_hint_template"), 240)
        icon = _clean(raw.get("icon"), 32) or (
            "sparkles" if mode == "ai_prompt" else "package-open"
        )
        private_targets = normalize_private_targets(raw.get("private_targets"))

        if mode == "ai_prompt":
            ai_prompt = _clean(raw.get("ai_prompt") or raw.get("prompt"), 1200)
            if len(ai_prompt) < 2:
                raise ValueError("AI 自由生成模式需要填写内容生成提示词（至少 2 个字）。")
            ai_secret_prompt = _clean(
                raw.get("ai_secret_prompt") or raw.get("secret_prompt"), 360
            )
            raw_dims = raw.get("ai_dimensions")
            if raw_dims is None:
                raw_dims = raw.get("dimensions")
            if isinstance(raw_dims, str):
                dim_list: Any = [
                    p.strip()
                    for p in re.split(r"[|｜,，、\r\n]+", raw_dims)
                    if p.strip()
                ]
            else:
                dim_list = raw_dims
            ai_dimensions = _clean_list(dim_list, max_items=6, item_limit=24)
            ai_pregenerate = bool(raw.get("ai_pregenerate", False))
            ai_provider_id = _clean(
                raw.get("ai_provider_id") or raw.get("provider_id"), 120
            )
            return {
                "pool_id": pool_id,
                "name": name,
                "aliases": aliases,
                "description": description,
                "icon": icon,
                "mode": "ai_prompt",
                "builtin": False,
                "enabled": enabled,
                "private_targets": private_targets,
                "ai_prompt": ai_prompt,
                "ai_secret_prompt": ai_secret_prompt,
                "ai_dimensions": ai_dimensions,
                "ai_pregenerate": ai_pregenerate,
                "ai_provider_id": ai_provider_id,
                "secrets": secrets_list,
                "followups": followups,
                "visual_hint_template": visual_tpl,
            }

        if mode == "simple":
            raw_entries = raw.get("entries")
            if not isinstance(raw_entries, list) or not raw_entries:
                raise ValueError("极简模式盒池至少需要 1 条内容（entries）。")
            entries: list[dict[str, Any]] = []
            for entry in raw_entries[:_MAX_ENTRIES_PER_POOL]:
                if isinstance(entry, str):
                    title = _clean(entry, 180)
                    if title:
                        entries.append(
                            {
                                "title": title,
                                "detail": "",
                                "secret_note": "",
                                "rarity": "common",
                                "visual_hint": "",
                                "private_targets": [],
                            }
                        )
                elif isinstance(entry, Mapping):
                    title = _clean(entry.get("title") or entry.get("content"), 180)
                    if not title:
                        continue
                    rarity = str(entry.get("rarity") or "common").strip().lower()
                    if rarity not in _RARITY_LABELS:
                        rarity = "common"
                    entries.append(
                        {
                            "title": title,
                            "detail": _clean(entry.get("detail"), 220),
                            "secret_note": _clean(entry.get("secret_note"), 160),
                            "rarity": rarity,
                            "visual_hint": _clean(entry.get("visual_hint"), 200),
                            "private_targets": normalize_private_targets(
                                entry.get("private_targets")
                            ),
                        }
                    )
            if not entries:
                raise ValueError("极简模式盒池有效内容为空。")
            return {
                "pool_id": pool_id,
                "name": name,
                "aliases": aliases,
                "description": description,
                "icon": icon,
                "mode": "simple",
                "builtin": False,
                "enabled": enabled,
                "private_targets": private_targets,
                "entries": entries,
                "secrets": secrets_list,
                "followups": followups,
                "visual_hint_template": visual_tpl,
            }

        raw_slots = raw.get("slots")
        if not isinstance(raw_slots, list) or not raw_slots:
            raise ValueError("多槽位模式盒池至少需要 1 个槽位（slots）。")
        slots: list[dict[str, Any]] = []
        for slot in raw_slots[:_MAX_SLOTS_PER_POOL]:
            if not isinstance(slot, Mapping):
                continue
            label = _clean(slot.get("label"), 24)
            options = _clean_list(
                slot.get("options"),
                max_items=_MAX_OPTIONS_PER_SLOT,
                item_limit=140,
            )
            if label and options:
                slots.append({"label": label, "options": options})
        if not slots:
            raise ValueError("多槽位模式盒池缺少有效槽位与词条。")
        return {
            "pool_id": pool_id,
            "name": name,
            "aliases": aliases,
            "description": description,
            "icon": icon,
            "mode": "slots",
            "builtin": False,
            "enabled": enabled,
            "private_targets": private_targets,
            "slots": slots,
            "secrets": secrets_list,
            "followups": followups,
            "visual_hint_template": visual_tpl,
        }

    # ------------------------------------------------------------------
    # Box generation & two-way sealed mechanics
    # ------------------------------------------------------------------

    def _pick_wrappers(self, count: int) -> list[tuple[str, str]]:
        pool = list(_WRAPPER_CLUES)
        self._rng.shuffle(pool)
        out: list[tuple[str, str]] = []
        for idx in range(count):
            out.append(pool[idx % len(pool)])
        return out

    def _roll_rarity(self, *, force_secret: bool = False) -> RarityKind:
        if force_secret:
            return "secret"
        roll = self._rng.randint(1, 100)
        if self.secret_rate > 0 and roll <= self.secret_rate:
            return "secret"
        if roll <= min(100, self.secret_rate + 25):
            return "rare"
        return "common"

    def _generate_box_payload(
        self,
        pool: Mapping[str, Any],
        *,
        recent_sigs: set[str],
        batch_sigs: set[str],
        conv: ChatConversation | None = None,
    ) -> dict[str, Any]:
        """Generate one structured blind-box payload with anti-repeat retries."""
        best: dict[str, Any] | None = None
        for _ in range(12):
            candidate = self._generate_box_once(pool, conv=conv)
            sig = candidate["signature"]
            seed_sig = (
                f"{candidate['pool_id']}:seed:{candidate['variation_seed']}"
                if candidate.get("variation_seed")
                else ""
            )
            best = candidate
            if (
                sig not in batch_sigs
                and sig not in recent_sigs
                and (not seed_sig or seed_sig not in batch_sigs)
            ):
                if seed_sig:
                    batch_sigs.add(seed_sig)
                return candidate
        assert best is not None
        return best

    def _generate_box_once(
        self,
        pool: Mapping[str, Any],
        *,
        conv: ChatConversation | None = None,
    ) -> dict[str, Any]:
        mode = str(pool.get("mode") or "slots")
        secrets_list = list(pool.get("secrets") or ())
        followups = list(pool.get("followups") or ())
        pool_id = str(pool["pool_id"])
        pool_name = str(pool["name"])

        if mode == "ai_prompt":
            rarity = self._roll_rarity()
            variation_seed = self._rng.choice(_AI_VARIATION_SEEDS)
            secret_note = ""
            if secrets_list and (
                rarity == "secret" or (rarity == "rare" and self._rng.random() < 0.45)
            ):
                secret_note = self._rng.choice(secrets_list)
            seed_token = secrets.token_hex(3)
            return {
                "pool_id": pool_id,
                "pool_name": pool_name,
                "title": f"{pool_name} · 待揭晓盲盒",
                "rarity": rarity,
                "rarity_label": _RARITY_LABELS.get(rarity, "常规款"),
                "slots": [],
                "secret_note": secret_note,
                "visual_hint": str(pool.get("visual_hint_template") or ""),
                "followups": followups[:3],
                "signature": f"{pool_id}:ai:{variation_seed}:{seed_token}",
                "ai_dynamic": True,
                "ai_pregenerate": bool(pool.get("ai_pregenerate", False)),
                "ai_pregenerated": False,
                "ai_provider_id": str(pool.get("ai_provider_id") or ""),
                "ai_prompt": str(pool.get("ai_prompt") or ""),
                "ai_secret_prompt": str(pool.get("ai_secret_prompt") or ""),
                "ai_dimensions": list(pool.get("ai_dimensions") or ()),
                "variation_seed": variation_seed,
            }

        if mode == "simple":
            raw_entries = list(pool.get("entries") or ())
            entries = [
                e for e in raw_entries if is_target_visible(e.get("private_targets"), conv)
            ]
            if not entries:
                raise ValueError(f"盒池「{pool_name}」在当前会话没有可用词条。")
            secret_entries = [e for e in entries if e.get("rarity") == "secret"]
            rare_entries = [e for e in entries if e.get("rarity") == "rare"]
            common_entries = [e for e in entries if e.get("rarity") not in {"secret", "rare"}]
            rolled = self._roll_rarity()
            if rolled == "secret" and secret_entries:
                picked = self._rng.choice(secret_entries)
                rarity: RarityKind = "secret"
            elif rolled == "rare" and rare_entries:
                picked = self._rng.choice(rare_entries)
                rarity = "rare"
            elif common_entries:
                picked = self._rng.choice(common_entries)
                rarity = rolled if (rolled == "secret" and secrets_list) else "common"
            else:
                picked = self._rng.choice(entries)
                rarity = str(picked.get("rarity") or "common")  # type: ignore[assignment]
            title = str(picked.get("title") or "")
            detail = str(picked.get("detail") or "")
            secret_note = str(picked.get("secret_note") or "")
            if not secret_note and rarity == "secret" and secrets_list:
                secret_note = self._rng.choice(secrets_list)
            visual_hint = str(picked.get("visual_hint") or "")
            slots = [{"label": "盲盒内容", "value": title}]
            if detail:
                slots.append({"label": "补充细节", "value": detail})
            sig = f"{pool_id}:{title}"
            return {
                "pool_id": pool_id,
                "pool_name": pool_name,
                "title": title,
                "rarity": rarity,
                "rarity_label": _RARITY_LABELS.get(rarity, "常规款"),
                "slots": slots,
                "secret_note": secret_note,
                "visual_hint": visual_hint,
                "followups": followups[:3],
                "signature": sig,
            }

        # Multi-slot combinator mode.
        picked_slots: list[dict[str, str]] = []
        values_by_label: dict[str, str] = {}
        for slot in pool.get("slots") or ():
            label = str(slot.get("label") or "")
            options = list(slot.get("options") or ())
            if not label or not options:
                continue
            val = self._rng.choice(options)
            picked_slots.append({"label": label, "value": val})
            values_by_label[label] = val
        rarity = self._roll_rarity()
        secret_note = ""
        if secrets_list and (rarity == "secret" or (rarity == "rare" and self._rng.random() < 0.45)):
            secret_note = self._rng.choice(secrets_list)
        first_val = picked_slots[0]["value"] if picked_slots else pool_name
        title = f"{pool_name} · {first_val}"
        visual_tpl = str(pool.get("visual_hint_template") or "")
        visual_hint = ""
        if visual_tpl:
            try:
                visual_hint = visual_tpl.format_map(
                    _SafeFormatDict(values_by_label)
                )
            except Exception:
                visual_hint = ""
        sig = f"{pool_id}:" + "|".join(item["value"] for item in picked_slots[:2])
        return {
            "pool_id": pool_id,
            "pool_name": pool_name,
            "title": title,
            "rarity": rarity,
            "rarity_label": _RARITY_LABELS.get(rarity, "常规款"),
            "slots": picked_slots,
            "secret_note": secret_note,
            "visual_hint": _clean(visual_hint, 240),
            "followups": followups[:3],
            "signature": sig,
        }

    def prepare_boxes(
        self,
        conv: ChatConversation,
        *,
        recipient: RecipientKind = "user",
        theme: str = "",
        count: int | None = None,
        sender_name: str = "",
        preserve_user_sealed: bool = False,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Seal a fresh batch of 2-6 boxes and return ONLY spoiler-free wrapper clues."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_recipient: RecipientKind = "bot" if str(recipient).strip().lower() == "bot" else "user"
        box_count = self.default_box_count if count is None else max(2, min(int(count), 6))
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            if preserve_user_sealed and not _clean(theme, 64):
                existing = self._batches.get(conv_key)
                if (
                    existing is not None
                    and bool(existing.get("from_user"))
                    and existing.get("boxes")
                    and all(not b.get("opened") for b in existing["boxes"])
                ):
                    view = self._public_batch_view(existing)
                    view["preserved_existing"] = True
                    view["narration_hint"] = (
                        "当前会话已有一排对方亲手封好的未拆暗箱盲盒，已为你保留未被覆盖！"
                        "若对方正在让你挑盒或开盲盒，请立刻调用 open（传 box_index=编号 或 0 随机挑选）"
                        "真实解锁盒内内容，严禁自己凭空编造。"
                    )
                    return view
            recent_sigs = set(self._recent_signatures.get(conv_key, ()))
            query = _clean(theme, 64).lower()
            mix_mode = not query or query in {"random", "随机", "任意", "随便", "mix", "混抽", "all"}
            fixed_pool = None if mix_mode else self._resolve_pool(theme, conv=conv)

            wrappers = self._pick_wrappers(box_count)
            batch_sigs: set[str] = set()
            boxes: list[dict[str, Any]] = []
            for idx in range(1, box_count + 1):
                pool = self._resolve_pool("random", conv=conv) if fixed_pool is None else fixed_pool
                payload = self._generate_box_payload(
                    pool, recent_sigs=recent_sigs, batch_sigs=batch_sigs, conv=conv
                )
                batch_sigs.add(payload["signature"])
                wrap_name, wrap_hint = wrappers[idx - 1]
                boxes.append(
                    {
                        "index": idx,
                        "wrapper": wrap_name,
                        "clue": wrap_hint,
                        "opened": False,
                        "opened_by": "",
                        "opened_at": 0.0,
                        "payload": payload,
                    }
                )

            batch_id = f"box-{secrets.token_hex(4)}"
            theme_label = fixed_pool["name"] if fixed_pool is not None else "综合随机盲盒"
            batch = {
                "batch_id": batch_id,
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "recipient": norm_recipient,
                "from_user": False,
                "sender_name": _clean(sender_name or conv.sender_name, 40),
                "theme_id": fixed_pool["pool_id"] if fixed_pool is not None else "random",
                "theme_label": theme_label,
                "allow_peek": self.allow_peek,
                "peeked": False,
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.batch_ttl_seconds, 3),
                "boxes": boxes,
            }
            self._batches[conv_key] = batch
            self._stats["total_prepared"] += 1
            self._enforce_batch_cap_locked()
            self._save_locked()
            return self._public_batch_view(batch)

    def seal_custom_boxes(
        self,
        conv: ChatConversation,
        *,
        items: list[Mapping[str, Any]],
        recipient: RecipientKind = "bot",
        sender_name: str = "",
        title: str = "私密定制盲盒",
        allow_peek: bool | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Seal user-authored boxes so the Bot cannot see their contents before picking."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        if not isinstance(items, list) or len(items) < 2 or len(items) > 6:
            raise ValueError("定制暗箱需要 2 到 6 个盒子。")
        norm_recipient: RecipientKind = "user" if str(recipient).strip().lower() == "user" else "bot"
        ts = float(time.time() if now is None else now)

        wrappers = self._pick_wrappers(len(items))
        boxes: list[dict[str, Any]] = []
        for idx, raw in enumerate(items, start=1):
            if not isinstance(raw, Mapping):
                raise ValueError(f"第 {idx} 个盒子格式无效。")
            content = _clean(raw.get("content") or raw.get("title"), 240)
            if not content:
                raise ValueError(f"第 {idx} 个盒子的内容不能为空。")
            secret_note = _clean(raw.get("secret_note"), 160)
            visual_hint = _clean(raw.get("visual_hint"), 200)
            followups = _clean_list(raw.get("followups"), max_items=3, item_limit=100)
            wrap_default, clue_default = wrappers[idx - 1]
            wrapper = _clean(raw.get("wrapper"), 40) or wrap_default
            clue = _clean(raw.get("clue"), 80) or (
                "用户亲手封好的神秘盒子" if raw.get("wrapper") else clue_default
            )
            rarity: RarityKind = "secret" if secret_note else "rare"
            payload = {
                "pool_id": "user_custom_sealed",
                "pool_name": _clean(title, 40) or "私密定制盲盒",
                "title": content[:48],
                "rarity": rarity,
                "rarity_label": "隐藏彩蛋款" if secret_note else "专属定制款",
                "slots": [{"label": "盒内惊喜", "value": content}],
                "secret_note": secret_note,
                "visual_hint": visual_hint,
                "followups": followups,
                "signature": f"custom:{secrets.token_hex(4)}",
            }
            boxes.append(
                {
                    "index": idx,
                    "wrapper": wrapper,
                    "clue": clue,
                    "opened": False,
                    "opened_by": "",
                    "opened_at": 0.0,
                    "payload": payload,
                }
            )

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            batch_id = f"seal-{secrets.token_hex(4)}"
            batch = {
                "batch_id": batch_id,
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "recipient": norm_recipient,
                "from_user": True,
                "sender_name": _clean(sender_name or conv.sender_name, 40) or "对方",
                "theme_id": "user_custom_sealed",
                "theme_label": _clean(title, 40) or "私密定制盲盒",
                "allow_peek": self.allow_peek if allow_peek is None else bool(allow_peek),
                "peeked": False,
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.batch_ttl_seconds, 3),
                "boxes": boxes,
            }
            self._batches[conv_key] = batch
            self._stats["total_prepared"] += 1
            self._stats["user_sealed"] += 1
            self._enforce_batch_cap_locked()
            self._save_locked()
            return self._public_batch_view(batch)

    def _quick_open_locked(
        self,
        conv: ChatConversation,
        *,
        theme: str = "",
        recipient: RecipientKind = "user",
    ) -> dict[str, Any]:
        conv_key = conv.canonical_key
        pool = self._resolve_pool(theme, conv=conv)
        recent_sigs = set(self._recent_signatures.get(conv_key, ()))
        payload = self._generate_box_payload(
            pool, recent_sigs=recent_sigs, batch_sigs=set(), conv=conv
        )
        wrap_name, wrap_hint = self._pick_wrappers(1)[0]
        self._record_opened_locked(
            conv_key,
            payload,
            is_bot=(recipient == "bot"),
        )
        self._save_locked()
        return self._build_open_result(
            batch_id=f"quick-{secrets.token_hex(3)}",
            index=1,
            wrapper=wrap_name,
            clue=wrap_hint,
            payload=payload,
            recipient="bot" if recipient == "bot" else "user",
            from_user=False,
            sender_name="",
            remaining_count=0,
            can_peek=False,
            quick_open=True,
        )

    def quick_open(
        self,
        conv: ChatConversation,
        *,
        theme: str = "",
        recipient: RecipientKind = "user",
        actor_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Immediately draw and open a single fresh blind box without sealing a batch."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        ts = float(time.time() if now is None else now)
        norm_recipient: RecipientKind = (
            "bot" if str(recipient).strip().lower() == "bot" else "user"
        )
        with self._lock:
            self._prune_expired_locked(ts)
            return self._quick_open_locked(conv, theme=theme, recipient=norm_recipient)

    def open_box(
        self,
        conv: ChatConversation,
        *,
        box_index: int | None = None,
        theme: str = "",
        recipient: RecipientKind = "user",
        actor_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Unlock one sealed box (or quick-open a fresh box if no batch is waiting)."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            batch = self._batches.get(conv_key)
            unopened = [b for b in (batch or {}).get("boxes", ()) if not b.get("opened")]

            # If no active batch with unopened boxes exists, do a 1-step quick open.
            if batch is None or not unopened:
                if box_index is not None:
                    raise ValueError("当前会话没有待拆的编号盲盒，先摆一排盲盒或直接随机拆一个吧。")
                norm_recipient: RecipientKind = (
                    "bot" if str(recipient).strip().lower() == "bot" else "user"
                )
                return self._quick_open_locked(conv, theme=theme, recipient=norm_recipient)

            target_box: dict[str, Any] | None = None
            if box_index is None:
                target_box = self._rng.choice(unopened)
            else:
                try:
                    idx_int = int(box_index)
                except (TypeError, ValueError) as exc:
                    raise ValueError("盲盒编号需要是正整数（例如 1、2、3）。") from exc
                for b in batch["boxes"]:
                    if b["index"] == idx_int:
                        target_box = b
                        break
                if target_box is None:
                    valid = "、".join(str(b["index"]) for b in batch["boxes"])
                    raise ValueError(f"没有 {idx_int} 号盲盒；本排编号为：{valid}。")
                if target_box.get("opened"):
                    rem = "、".join(str(b["index"]) for b in unopened)
                    raise ValueError(f"{idx_int} 号盲盒已经拆过啦；未拆的还有：{rem} 号。")

            target_box["opened"] = True
            target_box["opened_by"] = _clean(actor_name or conv.sender_name, 40)
            target_box["opened_at"] = round(ts, 3)
            payload = deepcopy(target_box["payload"])
            self._record_opened_locked(
                conv_key,
                payload,
                is_bot=(batch.get("recipient") == "bot"),
            )
            remaining = sum(1 for b in batch["boxes"] if not b.get("opened"))
            self._save_locked()
            return self._build_open_result(
                batch_id=str(batch["batch_id"]),
                index=int(target_box["index"]),
                wrapper=str(target_box["wrapper"]),
                clue=str(target_box["clue"]),
                payload=payload,
                recipient="bot" if batch.get("recipient") == "bot" else "user",
                from_user=bool(batch.get("from_user")),
                sender_name=str(batch.get("sender_name") or ""),
                remaining_count=remaining,
                can_peek=bool(batch.get("allow_peek") and remaining > 0),
                quick_open=False,
            )

    def peek_remaining(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> dict[str, Any]:
        """Reveal remaining unopened boxes ONLY after at least one box was opened."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            batch = self._batches.get(conv.canonical_key)
            if batch is None:
                raise ValueError("当前会话没有最近一排盲盒可以偷看。")
            if not batch.get("allow_peek", True):
                raise PermissionError("管理员已关闭「拆后偷看未选盲盒」功能。")
            opened_boxes = [b for b in batch["boxes"] if b.get("opened")]
            if not opened_boxes:
                raise ValueError("还没拆开任何一个盲盒呢，先选一个拆开再偷看没选的盒子吧！")
            remaining_boxes = [b for b in batch["boxes"] if not b.get("opened")]
            if not remaining_boxes:
                raise ValueError("这一排盲盒已经全部拆完了，没有未选的盒子啦。")
            batch["peeked"] = True
            revealed = []
            has_dynamic_revealed = False
            for b in remaining_boxes:
                p = b["payload"]
                is_dyn = bool(p.get("ai_dynamic"))
                if is_dyn:
                    has_dynamic_revealed = True
                entry: dict[str, Any] = {
                    "index": b["index"],
                    "wrapper": b["wrapper"],
                    "title": p["title"],
                    "rarity": p["rarity"],
                    "rarity_label": p["rarity_label"],
                    "slots": deepcopy(p["slots"]),
                    "secret_note": p.get("secret_note", ""),
                    "ai_dynamic": is_dyn,
                    "ai_pregenerated": bool(p.get("ai_pregenerated")),
                }
                if is_dyn:
                    entry["ai_generation"] = {
                        "prompt": p.get("ai_prompt", ""),
                        "secret_prompt": p.get("ai_secret_prompt", ""),
                        "dimensions": list(p.get("ai_dimensions") or ()),
                        "variation_seed": p.get("variation_seed", ""),
                        "rarity": p["rarity"],
                        "rarity_label": p["rarity_label"],
                        "preset_secret_note": p.get("secret_note", ""),
                    }
                revealed.append(entry)
            # Mark remaining boxes opened so they cannot be double-claimed after peeking.
            for b in remaining_boxes:
                b["opened"] = True
                b["opened_by"] = "peeked"
                b["opened_at"] = round(ts, 3)
            self._save_locked()
            narration_hint = (
                "用你平时的聊天人设揭晓刚才没选的盒子里原本装着什么；"
                "如果里面藏着隐藏彩蛋款，可以自然调侃一下“差点就开到了”的反差感。"
            )
            if has_dynamic_revealed:
                narration_hint += (
                    "其中标有 ai_dynamic=true 的盒子为 AI 自由生成模式，请按各自 ai_generation 的提示词、"
                    "稀有度与灵感方向分别即兴揭晓具体内容，且不要与刚才已拆开的盒子雷同。"
                )
            return {
                "batch_id": batch["batch_id"],
                "theme_label": batch["theme_label"],
                "recipient": batch["recipient"],
                "from_user": bool(batch.get("from_user")),
                "missed_secret": any(item["rarity"] == "secret" for item in revealed),
                "revealed_boxes": revealed,
                "narration_hint": narration_hint,
            }

    def active_batch_view(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> dict[str, Any] | None:
        """Return a strictly spoiler-free view ONLY if an unexpired batch has unopened boxes."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return None
        ts = float(time.time() if now is None else now)
        with self._lock:
            batch = self._batches.get(conv.canonical_key)
            if batch is None:
                return None
            if float(batch.get("expires_at", 0.0)) <= ts:
                self._prune_expired_locked(ts)
                return None
            if not any(not b.get("opened") for b in (batch.get("boxes") or ())):
                return None
            return self._public_batch_view(batch)

    def decline_batch(
        self,
        conv: ChatConversation,
        *,
        reason: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Allow the Bot to refuse and void an active sealed batch in-character."""
        ts = float(time.time() if now is None else now)
        clean_reason = _clean(reason, 160)
        with self._lock:
            self._prune_expired_locked(ts)
            removed = self._batches.pop(conv.canonical_key, None)
            self._stats["total_declined"] = int(self._stats.get("total_declined", 0)) + 1
            self._save_locked()
            return {
                "declined": True,
                "had_active_batch": removed is not None,
                "cleared_batch_id": str(removed.get("batch_id") or "") if removed else "",
                "theme_label": str(removed.get("theme_label") or "") if removed else "",
                "reason": clean_reason,
                "narration_hint": (
                    "你已按自己的人设拒收并作废了这排盲盒；请用符合你当前人设、关系与场合的口吻自然表态拒绝，"
                    "无需说教，也不要提及工具名或系统内部机制。"
                ),
            }

    def list_state(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> dict[str, Any]:
        """Return enabled themes visible to ``conv`` and a spoiler-free summary of the current batch."""
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            batch = self._batches.get(conv.canonical_key)
            pools = [
                {
                    "pool_id": p["pool_id"],
                    "name": p["name"],
                    "description": p["description"],
                    "builtin": bool(p.get("builtin")),
                    "private_scoped": bool(p.get("private_targets")),
                }
                for p in self.list_pools(conv=conv, include_disabled=False)
            ]
            return {
                "enabled": self.enabled,
                "available_pools": pools,
                "active_batch": self._public_batch_view(batch) if batch is not None else None,
            }

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "prepare").strip().lower()
        norm_recipient: RecipientKind = (
            "bot" if str(params.get("recipient") or "").strip().lower() == "bot" else "user"
        )
        theme = str(params.get("theme") or "").strip()
        if act in {"list_themes", "list", "themes", "status"}:
            return self.list_state(conv)
        if act == "prepare":
            raw_count = params.get("count")
            req_count: int | None = None
            if raw_count is not None and str(raw_count).strip() != "":
                try:
                    parsed = int(raw_count)
                    if parsed > 0:
                        req_count = parsed
                except (TypeError, ValueError):
                    req_count = None
            return self.prepare_boxes(
                conv,
                recipient=norm_recipient,
                theme=theme,
                count=req_count,
                sender_name=str(params.get("sender_name") or conv.sender_name or ""),
                preserve_user_sealed=bool(params.get("preserve_user_sealed", not theme)),
            )
        if act == "open":
            raw_idx = params.get("box_index")
            idx_val: int | None = None
            if raw_idx is not None and str(raw_idx).strip() != "":
                try:
                    parsed_idx = int(raw_idx)
                    if parsed_idx > 0:
                        idx_val = parsed_idx
                except (TypeError, ValueError) as exc:
                    raise ValueError("盲盒编号需要是正整数（例如 1、2、3）。") from exc
            return self.open_box(
                conv,
                box_index=idx_val,
                theme=theme,
                recipient=norm_recipient,
                actor_name=str(params.get("actor_name") or conv.sender_name or ""),
            )
        if act == "quick_open":
            return self.quick_open(
                conv,
                theme=theme,
                recipient=norm_recipient,
                actor_name=str(params.get("actor_name") or conv.sender_name or ""),
            )
        if act == "peek":
            return self.peek_remaining(conv)
        if act in {"decline", "refuse", "reject", "cancel", "dismiss"}:
            return self.decline_batch(
                conv,
                reason=str(params.get("reason") or theme or "").strip(),
            )
        raise ValueError(
            f"不支持的盲盒操作：{action}（支持 list_themes/prepare/open/peek/decline/status/quick_open）"
        )

    def get_pregeneration_plan(
        self, conv_key: str, batch_id: str
    ) -> dict[str, Any] | None:
        """Build a single-call LLM prompt plan for Option-B pre-generated AI boxes."""
        key = str(conv_key or "").strip()
        bid = str(batch_id or "").strip()
        with self._lock:
            batch = self._batches.get(key)
            if batch is None or str(batch.get("batch_id") or "") != bid:
                return None
            targets = [
                b
                for b in (batch.get("boxes") or ())
                if not b.get("opened")
                and bool(b["payload"].get("ai_dynamic"))
                and bool(b["payload"].get("ai_pregenerate"))
            ]
            if not targets:
                return None
            provider_id = ""
            for b in targets:
                pid = str(b["payload"].get("ai_provider_id") or "").strip()
                if pid:
                    provider_id = pid
                    break
            recent_sigs = list(self._recent_signatures.get(key, ()))[-10:]
            box_specs: list[str] = []
            for b in targets:
                p = b["payload"]
                dims = list(p.get("ai_dimensions") or ())
                dim_note = f"；建议维度：{' / '.join(dims)}" if dims else ""
                sec_note = ""
                if p.get("rarity") == "secret":
                    sec_dir = str(p.get("ai_secret_prompt") or p.get("secret_note") or "").strip()
                    sec_note = (
                        f"；本盒为【隐藏彩蛋款】，必须附带 secret_note（参考方向：{sec_dir}）"
                        if sec_dir
                        else "；本盒为【隐藏彩蛋款】，必须附带一个极具反差感或惊喜感的 secret_note"
                    )
                elif p.get("secret_note"):
                    sec_note = f"；可顺带保留彩蛋提示：{p['secret_note']}"
                box_specs.append(
                    f"- index={b['index']} | 外包装={b['wrapper']}（{b['clue']}）"
                    f" | 主题={p['pool_name']} | 稀有度={p['rarity_label']}"
                    f" | 创意方向={p.get('variation_seed', '')}"
                    f" | 内容要求={p.get('ai_prompt', '')}{dim_note}{sec_note}"
                )
            avoid_line = (
                f"\n近期已抽过签名参考（尽量避免雷同）：{', '.join(recent_sigs[-6:])}"
                if recent_sigs
                else ""
            )
            system_prompt = (
                "你是盲盒暗箱内容生成器。根据每个盒子的主题要求、稀有度与创意方向，"
                "为每个盒子生成具体、生动、彼此差异明显的真实盲盒内容。"
                "严格只输出合法 JSON 数组，不要输出任何额外解释或前后缀。"
            )
            user_prompt = (
                "请为以下待封存盲盒逐一生成具体内容，要求每个盒子内容鲜明且彼此不重复：\n"
                + "\n".join(box_specs)
                + avoid_line
                + "\n\n严格输出 JSON 数组，格式示例：\n"
                '[{"index":1,"title":"简短亮眼名称","slots":[{"label":"主物品","value":"具体描述"},{"label":"亮点细节","value":"具体描述"}],"secret_note":"隐藏款或惊喜纸条（非隐藏款可留空）","visual_hint":"可选画面提示（可留空）"}]'
            )
            return {
                "conversation_key": key,
                "batch_id": bid,
                "theme_label": str(batch.get("theme_label") or ""),
                "provider_id": provider_id,
                "expected_indices": [int(b["index"]) for b in targets],
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
            }

    def apply_pregenerated_boxes(
        self,
        conv_key: str,
        batch_id: str,
        generated_by_index: Mapping[int, Mapping[str, Any]],
    ) -> dict[str, Any] | None:
        """Seal concrete pre-generated items into matching boxes and return spoiler-free view."""
        key = str(conv_key or "").strip()
        bid = str(batch_id or "").strip()
        if not generated_by_index:
            return None
        with self._lock:
            batch = self._batches.get(key)
            if batch is None or str(batch.get("batch_id") or "") != bid:
                return None
            updated = False
            for b in batch.get("boxes") or ():
                if b.get("opened"):
                    continue
                idx = int(b["index"])
                gen = generated_by_index.get(idx)
                if not isinstance(gen, Mapping):
                    continue
                p = b["payload"]
                if not p.get("ai_dynamic"):
                    continue
                title = _clean(gen.get("title"), 80)
                slots = [
                    {"label": _clean(s.get("label"), 24), "value": _clean(s.get("value"), 220)}
                    for s in (gen.get("slots") or ())
                    if isinstance(s, Mapping) and _clean(s.get("label"), 24) and _clean(s.get("value"), 220)
                ]
                if not title and not slots:
                    continue
                p["title"] = title or _clean(slots[0]["value"], 80)
                p["slots"] = slots or [{"label": "盲盒内容", "value": p["title"]}]
                gen_secret = _clean(gen.get("secret_note"), 180)
                if gen_secret:
                    p["secret_note"] = gen_secret
                gen_vis = _clean(gen.get("visual_hint"), 240)
                if gen_vis:
                    p["visual_hint"] = gen_vis
                p["ai_dynamic"] = False
                p["ai_pregenerated"] = True
                p["signature"] = f"{p['pool_id']}:pregen:{p['title'][:36]}"
                updated = True
            if updated:
                self._save_locked()
            return self._public_batch_view(batch)

    @staticmethod
    def build_single_ai_box_prompt(result: Mapping[str, Any]) -> tuple[str, str]:
        """Build a 1-box LLM prompt when an Option-A dynamic box is opened via slash command."""
        ai_gen = result.get("ai_generation") or {}
        dims = list(ai_gen.get("dimensions") or ())
        dim_line = f"\n建议维度：{' / '.join(dims)}" if dims else ""
        sec_line = ""
        if result.get("rarity") == "secret":
            sec_dir = str(ai_gen.get("secret_prompt") or ai_gen.get("preset_secret_note") or "").strip()
            sec_line = (
                f"\n本盒为【隐藏彩蛋款】，请附带一个 secret_note（方向：{sec_dir}）"
                if sec_dir
                else "\n本盒为【隐藏彩蛋款】，请附带一个令人惊喜的 secret_note"
            )
        system_prompt = (
            "你是盲盒开箱内容生成器。根据主题要求、稀有度与创意方向生成 1 件具体生动的盲盒内容。"
            "严格只输出合法 JSON 对象，不要额外解释。"
        )
        user_prompt = (
            f"盒池：{result.get('pool_name', '')}\n"
            f"外包装：{result.get('wrapper', '')}（{result.get('clue', '')}）\n"
            f"稀有度：{result.get('rarity_label', '常规款')}\n"
            f"创意方向：{ai_gen.get('variation_seed', '')}\n"
            f"内容要求：{ai_gen.get('prompt', '')}"
            f"{dim_line}{sec_line}\n\n"
            '严格输出 JSON：{"index":1,"title":"简短名称","slots":[{"label":"主物品","value":"具体描述"},{"label":"细节亮点","value":"具体描述"}],"secret_note":"可选彩蛋"}'
        )
        return system_prompt, user_prompt

    def clear_batch(self, conversation_key: str) -> bool:
        key = str(conversation_key or "").strip()
        with self._lock:
            if key not in self._batches:
                return False
            del self._batches[key]
            self._save_locked()
            return True

    def _public_batch_view(self, batch: Mapping[str, Any]) -> dict[str, Any]:
        """Spoiler-free batch view: unopened boxes ONLY show index + wrapper + clue."""
        boxes_view: list[dict[str, Any]] = []
        has_secret = False
        unopened_count = 0
        opened_count = 0
        for b in batch.get("boxes") or ():
            if b["payload"].get("rarity") == "secret":
                has_secret = True
            if b.get("opened"):
                opened_count += 1
                boxes_view.append(
                    {
                        "index": b["index"],
                        "wrapper": b["wrapper"],
                        "clue": b["clue"],
                        "opened": True,
                        "title": b["payload"]["title"],
                        "rarity_label": b["payload"]["rarity_label"],
                    }
                )
            else:
                unopened_count += 1
                boxes_view.append(
                    {
                        "index": b["index"],
                        "wrapper": b["wrapper"],
                        "clue": b["clue"],
                        "opened": False,
                    }
                )
        recipient = str(batch.get("recipient") or "user")
        from_user = bool(batch.get("from_user"))
        if recipient == "bot":
            narration_hint = (
                "这排盲盒是封好让你（Bot）来盲选的，盒内内容已锁在后端、你现在完全看不到。"
                "请先根据每个盒子的外包装线索按自己人设纠结并挑一个编号，"
                "然后直接再调用一次 game_companion_surprise_box(action='open', box_index=你选的编号) 拆开并做出真实第一反应！"
            )
        else:
            narration_hint = (
                "请用你平时聊天的口吻把这排盲盒的编号和外包装线索摆给对方看，请对方选一个编号拆开；"
                "不要自己提前编造盒内内容。"
            )
        return {
            "batch_id": batch["batch_id"],
            "conversation_key": batch["conversation_key"],
            "theme_id": batch["theme_id"],
            "theme_label": batch["theme_label"],
            "recipient": recipient,
            "from_user": from_user,
            "sender_name": batch.get("sender_name", ""),
            "count": len(boxes_view),
            "unopened_count": unopened_count,
            "opened_count": opened_count,
            "can_peek": bool(batch.get("allow_peek") and opened_count > 0 and unopened_count > 0),
            "may_contain_secret": has_secret,
            "ai_dynamic": any(bool(b["payload"].get("ai_dynamic")) for b in (batch.get("boxes") or ())),
            "ai_pregenerated": any(
                bool(b["payload"].get("ai_pregenerated")) for b in (batch.get("boxes") or ())
            ),
            "boxes": boxes_view,
            "narration_hint": narration_hint,
        }

    def _build_open_result(
        self,
        *,
        batch_id: str,
        index: int,
        wrapper: str,
        clue: str,
        payload: dict[str, Any],
        recipient: RecipientKind,
        from_user: bool,
        sender_name: str,
        remaining_count: int,
        can_peek: bool,
        quick_open: bool,
    ) -> dict[str, Any]:
        is_ai_dynamic = bool(payload.get("ai_dynamic"))
        is_ai_pregenerated = bool(payload.get("ai_pregenerated"))
        if is_ai_dynamic:
            rarity_lbl = str(payload.get("rarity_label") or "常规款")
            var_seed = str(payload.get("variation_seed") or "")
            actor_intro = (
                f"你刚刚盲选并拆开了 {index} 号「{payload['pool_name']}」AI 自由生成盲盒！"
                if recipient == "bot"
                else f"对方刚刚拆开了 {index} 号「{payload['pool_name']}」AI 自由生成盲盒！"
            )
            secret_clause = (
                "本次摇出了【隐藏彩蛋款】，请务必顺势塞进一份呼应 secret_prompt 或极具反差感的额外隐藏彩蛋！"
                if payload.get("rarity") == "secret"
                else ""
            )
            narration_hint = (
                f"{actor_intro}本盒池采用 AI 自由生成模式（无预设固定条目），后端已为你真随机摇定"
                f"稀有度「{rarity_lbl}」、变体灵感「{var_seed}」。"
                "请严格贴合 ai_generation.prompt 的主题与本次稀有度/灵感方向，"
                "完全结合你的人设、与对方的关系亲密度、群聊/私聊场合及近期聊天上下文自行把握尺度与细节，"
                "直接用日常聊天口吻即兴开箱（切勿提及“提示词/变体种子/系统摇号”等出戏字眼）。"
                f"{secret_clause}"
                "如果你判断该主题在当前关系或场合下明显恶意、越界或违背你的人设，你完全可以按人设拒绝配合或婉拒开箱（并可调 action='decline' 作废余下盲盒）。"
                "若正常开箱，最后自然给出 1 到 2 个互动分支"
                + ("，并可顺嘴问要不要偷看刚才没选的盒子。" if can_peek else "。")
            )
        elif recipient == "bot" and from_user:
            narration_hint = (
                f"这是「{sender_name or '对方'}」亲手封进暗箱让你盲选的盲盒，你刚才选了 {index} 号并第一次看到内容！"
                "请完全用你的日常人设给出自然真实的第一反应（惊喜/吐槽/配合小纸条都行），不要生硬照念字段名。"
                "重要自主权：如果拆开后发现盒内内容低俗、恶意骚扰或违背你在当前关系/群聊场合下的人设边界，"
                "你完全可以按人设当场拒绝配合、把盒子退回（并可调用 action='decline' 将剩余暗箱一并作废），绝不被强迫配合演出！"
                "如果内容正常且还有未拆盒子，也可以顺嘴问问对方能不能偷看剩下的。"
            )
        elif recipient == "bot":
            narration_hint = (
                f"你刚刚盲选并拆开了 {index} 号盲盒！请用你的日常人设自然反应并把里面的要素演活，"
                "末尾顺势抛 1 到 2 个接下来可以和对方一起玩的小提议。"
            )
        else:
            narration_hint = (
                "请用你平时和对方聊天的自然人设口吻把盲盒拆开，不要照念 JSON 字段名；"
                "把各槽位细节和隐藏彩蛋生动讲出来，并在最后自然给出 2 个顺手能接着聊/接着玩的分支"
                "（如果附带 visual_hint 且你当前有生图工具，可以顺手问对方要不要直接画一张；"
                "如果 can_peek 为 true，也可以顺嘴提一句要不要偷看刚才没选的盒子）。"
            )
        out: dict[str, Any] = {
            "batch_id": batch_id,
            "quick_open": quick_open,
            "box_index": index,
            "wrapper": wrapper,
            "clue": clue,
            "recipient": recipient,
            "from_user": from_user,
            "sender_name": sender_name,
            "pool_id": payload["pool_id"],
            "pool_name": payload["pool_name"],
            "title": payload["title"],
            "rarity": payload["rarity"],
            "rarity_label": payload["rarity_label"],
            "slots": payload["slots"],
            "secret_note": payload.get("secret_note", ""),
            "visual_hint": payload.get("visual_hint", ""),
            "followups": payload.get("followups", []),
            "remaining_count": remaining_count,
            "can_peek": can_peek,
            "ai_dynamic": is_ai_dynamic,
            "ai_pregenerated": is_ai_pregenerated,
            "narration_hint": narration_hint,
        }
        if is_ai_dynamic:
            out["ai_generation"] = {
                "prompt": payload.get("ai_prompt", ""),
                "secret_prompt": payload.get("ai_secret_prompt", ""),
                "dimensions": list(payload.get("ai_dimensions") or ()),
                "variation_seed": payload.get("variation_seed", ""),
                "rarity": payload["rarity"],
                "rarity_label": payload["rarity_label"],
                "preset_secret_note": payload.get("secret_note", ""),
                "visual_hint_template": payload.get("visual_hint", ""),
            }
        return out

    # ------------------------------------------------------------------
    # Plain-text formatters for explicit /game commands (no LLM needed)
    # ------------------------------------------------------------------

    @staticmethod
    def format_batch_text(view: Mapping[str, Any]) -> str:
        recipient = view.get("recipient")
        header = (
            f"🎁 已封好 {view['count']} 个「{view['theme_label']}」盲盒，等你叫 Bot 来盲选！"
            if recipient == "bot"
            else f"🎁 摆好了 {view['count']} 个「{view['theme_label']}」盲盒："
        )
        lines = [header]
        for box in view.get("boxes") or ():
            if box.get("opened"):
                lines.append(
                    f"  {box['index']}号 · {box['wrapper']}（已拆：{box.get('title', '')}）"
                )
            else:
                lines.append(f"  {box['index']}号 · {box['wrapper']} — {box['clue']}")
        if recipient == "bot":
            lines.append("直接对 Bot 说「选一个盲盒吧」，Bot 看不到盒内内容，会按包装线索盲选再拆开！")
        else:
            lines.append("直接对 Bot 说「拆 1 号」（或发 /盲盒 拆 1）就能揭晓，拆完还可偷看没选的盒子。")
        return "\n".join(lines)

    @staticmethod
    def format_opened_text(result: Mapping[str, Any]) -> str:
        badge = f"【{result['rarity_label']}】"
        lines = [
            f"🎉 拆开了 {result['box_index']} 号盲盒 · {result['wrapper']}",
            f"{badge} {result['title']}",
        ]
        for slot in result.get("slots") or ():
            lines.append(f"• {slot['label']}：{slot['value']}")
        if result.get("ai_dynamic") and not result.get("slots"):
            ai_gen = result.get("ai_generation") or {}
            seed = str(ai_gen.get("variation_seed") or "").strip()
            prompt_hint = str(ai_gen.get("prompt") or "").strip()
            if seed:
                lines.append(f"• 灵感方向：{seed}")
            if prompt_hint:
                lines.append(f"• 主题方向：{prompt_hint[:100]}")
            lines.append("（本盒为 AI 自由生成模式，直接对 Bot 说“帮我开这个盲盒”即可现场即兴开箱！）")
        if result.get("secret_note"):
            lines.append(f"✨ 隐藏彩蛋：{result['secret_note']}")
        followups = result.get("followups") or []
        if followups:
            lines.append("接下来可以：" + " / ".join(followups[:2]))
        if result.get("can_peek"):
            lines.append(
                f"（本排还剩 {result['remaining_count']} 个未选盲盒，发 /盲盒 偷看 或问 Bot 就能揭秘）"
            )
        return "\n".join(lines)

    @staticmethod
    def format_peek_text(result: Mapping[str, Any]) -> str:
        lines = [f"👀 偷看「{result['theme_label']}」没选的盲盒："]
        for box in result.get("revealed_boxes") or ():
            slots = box.get("slots") or ()
            if slots:
                summary = "；".join(f"{s['label']}={s['value']}" for s in slots[:3])
            elif box.get("ai_dynamic"):
                ai_gen = box.get("ai_generation") or {}
                summary = f"AI 即兴待生成（{ai_gen.get('variation_seed') or '随机灵感'}）"
            else:
                summary = str(box.get("title") or "")
            extra = f" ｜ 彩蛋：{box['secret_note']}" if box.get("secret_note") else ""
            lines.append(
                f"  {box['index']}号（{box['wrapper']}）[{box['rarity_label']}]：{summary}{extra}"
            )
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Admin UI snapshot & actions
    # ------------------------------------------------------------------

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            enabled_pools = len(self.all_pools(include_disabled=False))
            total_pools = len(self.all_pools(include_disabled=True))
            return {
                **self._stats,
                "active_batches": len(self._batches),
                "builtin_pools": len(BUILTIN_BOX_POOLS),
                "custom_pools": len(self._custom_pools),
                "enabled_pools": enabled_pools,
                "total_pools": total_pools,
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.admin_detail_snapshot()

    def admin_detail_snapshot(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_batches = []
            for batch in sorted(
                self._batches.values(),
                key=lambda item: float(item.get("created_at", 0.0)),
                reverse=True,
            ):
                active_batches.append(
                    {
                        "batch_id": batch["batch_id"],
                        "conversation_key": batch["conversation_key"],
                        "conversation_label": batch.get("conversation_label", batch["conversation_key"]),
                        "theme_label": batch["theme_label"],
                        "recipient": batch["recipient"],
                        "from_user": bool(batch.get("from_user")),
                        "sender_name": batch.get("sender_name", ""),
                        "count": len(batch.get("boxes") or ()),
                        "unopened_count": sum(
                            1 for b in (batch.get("boxes") or ()) if not b.get("opened")
                        ),
                        "created_at": batch.get("created_at", 0.0),
                        "wrappers": [
                            {
                                "index": b["index"],
                                "wrapper": b["wrapper"],
                                "opened": bool(b.get("opened")),
                            }
                            for b in (batch.get("boxes") or ())
                        ],
                    }
                )
            return {
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "default_box_count": self.default_box_count,
                    "allow_peek": self.allow_peek,
                    "secret_rate": self.secret_rate,
                    "allow_instant_theme": self.allow_instant_theme,
                    "instant_allow_group": self.instant_allow_group,
                    "disabled_builtin_pools": sorted(self._disabled_builtins),
                },
                "stats": self.summary_stats(),
                "pools": self.all_pools(include_disabled=True),
                "active_batches": active_batches,
            }

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "toggle_builtin_pool":
            res = self.toggle_builtin_pool(
                str(payload.get("pool_id") or ""),
                bool(payload.get("enabled", True)),
            )
            return {"message": "内置主题池状态已更新", "result": res}
        if act == "save_pool":
            pool = self.save_custom_pool(payload.get("pool") or payload)
            return {"message": f"自定义盒池「{pool['name']}」已保存", "pool": pool}
        if act == "delete_pool":
            pid = str(payload.get("pool_id") or "").strip()
            self.delete_custom_pool(pid)
            return {"message": f"已删除自定义盒池 {pid}"}
        if act == "export_pools":
            return {"message": "已导出自定义盒池 JSON", "export": self.export_custom_pools()}
        if act == "import_pools":
            res = self.import_custom_pools(
                payload.get("data"),
                overwrite=bool(payload.get("overwrite", False)),
            )
            return {
                "message": f"已导入 {res['count']} 个自定义盒池"
                + (f"（跳过 {len(res['skipped'])} 个）" if res["skipped"] else ""),
                "result": res,
            }
        if act == "seal_custom":
            conv = ChatConversation.from_admin_target(
                session_id=str(payload.get("session_id") or ""),
                platform=str(payload.get("platform") or ""),
                group_id=str(payload.get("group_id") or ""),
                scope=str(payload.get("scope") or ""),
                sender_name=str(payload.get("sender_name") or ""),
            )
            view = self.seal_custom_boxes(
                conv,
                items=list(payload.get("items") or ()),
                recipient="user" if str(payload.get("recipient") or "bot").lower() == "user" else "bot",
                sender_name=str(payload.get("sender_name") or ""),
                title=str(payload.get("title") or "私密定制盲盒"),
                allow_peek=payload.get("allow_peek") if "allow_peek" in payload else None,
            )
            return {
                "message": f"已私密封箱 {view['count']} 个盲盒到目标会话，直接在聊天里让 Bot 选一个吧！",
                "batch": view,
                "conversation": conv.to_meta(),
            }
        if act == "clear_batch":
            key = str(payload.get("conversation_key") or "").strip()
            removed = self.clear_batch(key)
            return {"message": "已清空该会话的待拆暗箱" if removed else "该会话当前没有活跃暗箱"}
        raise ValueError(f"不支持的盲盒管理操作：{action}")

    # ------------------------------------------------------------------
    # Persistence & pruning
    # ------------------------------------------------------------------

    def _record_opened_locked(
        self, conv_key: str, payload: Mapping[str, Any], *, is_bot: bool
    ) -> None:
        self._stats["total_opened"] += 1
        if payload.get("rarity") == "secret":
            self._stats["secret_opened"] += 1
        if is_bot:
            self._stats["bot_picked"] += 1
        sig = str(payload.get("signature") or "").strip()
        if sig:
            hist = self._recent_signatures.setdefault(conv_key, [])
            hist.append(sig)
            if len(hist) > _MAX_RECENT_SIGNATURES:
                del hist[:-_MAX_RECENT_SIGNATURES]

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, batch in self._batches.items()
            if float(batch.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._batches[key]

    def _enforce_batch_cap_locked(self) -> None:
        if len(self._batches) <= _MAX_ACTIVE_BATCHES:
            return
        ordered = sorted(
            self._batches.items(),
            key=lambda kv: float(kv[1].get("created_at", 0.0)),
            reverse=True,
        )[:_MAX_ACTIVE_BATCHES]
        self._batches = dict(ordered)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("disabled_builtin_pools"), list):
            self._disabled_builtins = {
                str(pid).strip()
                for pid in raw["disabled_builtin_pools"]
                if str(pid).strip() in self._builtin_by_id
            }
        if isinstance(raw.get("custom_pools"), dict):
            for pid, pool in raw["custom_pools"].items():
                try:
                    normalized = self._validate_custom_pool({**pool, "pool_id": pid})
                    if normalized["pool_id"] not in self._builtin_by_id:
                        self._custom_pools[normalized["pool_id"]] = normalized
                except Exception:
                    continue
        if isinstance(raw.get("batches"), dict):
            now = time.time()
            for key, batch in raw["batches"].items():
                if (
                    isinstance(batch, dict)
                    and isinstance(batch.get("boxes"), list)
                    and float(batch.get("expires_at", 0.0)) > now
                ):
                    self._batches[str(key)] = batch
        if isinstance(raw.get("recent_signatures"), dict):
            for key, sigs in raw["recent_signatures"].items():
                if isinstance(sigs, list):
                    self._recent_signatures[str(key)] = [
                        str(s) for s in sigs[-_MAX_RECENT_SIGNATURES:] if isinstance(s, str)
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
                    "disabled_builtin_pools": sorted(self._disabled_builtins),
                    "custom_pools": self._custom_pools,
                    "batches": self._batches,
                    "recent_signatures": self._recent_signatures,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass


class _SafeFormatDict(dict):
    def __missing__(self, key: str) -> str:
        return ""
