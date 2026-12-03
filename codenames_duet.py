from __future__ import annotations

import re
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

CardRole = Literal["agent", "assassin", "bystander"]
PublicCardRole = Literal["agent", "assassin", "bystander", "hidden"]
TurnRole = Literal["human_guess", "bot_guess"]
DuetPhase = Literal["playing", "finished"]

BOARD_COUNT = 16
AGENTS_TOTAL = 8
SHARED_AGENTS = 2
SIDE_ONLY_AGENTS = 3
SIDE_AGENTS_TOTAL = SHARED_AGENTS + SIDE_ONLY_AGENTS
ASSASSIN_TOTAL = 1
SIDE_ASSASSINS = 1
BYSTANDER_TOTAL = BOARD_COUNT - AGENTS_TOTAL - 2 * SIDE_ASSASSINS


@dataclass(frozen=True, slots=True)
class DuetWordEntry:
    """One curated Chinese word card with lightweight semantic tags."""

    word: str
    tags: tuple[str, ...]


# ---------------------------------------------------------------------------
# Curated 216-word Chinese Semantic Bank (18 themes x 12 unique words)
# Zero LLM tokens needed to deal a rich, evocative 4x4 board!
# ---------------------------------------------------------------------------
WORD_BANK: tuple[DuetWordEntry, ...] = (
    # 1. 海洋与水 (12)
    DuetWordEntry("海豚", ("海洋", "动物", "微笑")),
    DuetWordEntry("灯塔", ("海洋", "建筑", "光影")),
    DuetWordEntry("珊瑚", ("海洋", "自然", "色彩")),
    DuetWordEntry("潜水艇", ("海洋", "交通", "科技")),
    DuetWordEntry("浪花", ("海洋", "自然", "夏天")),
    DuetWordEntry("贝壳", ("海洋", "自然", "收藏")),
    DuetWordEntry("潮汐", ("海洋", "自然", "时间")),
    DuetWordEntry("港口", ("海洋", "建筑", "旅行")),
    DuetWordEntry("帆船", ("海洋", "交通", "风")),
    DuetWordEntry("水母", ("海洋", "动物", "光影")),
    DuetWordEntry("鲸鱼", ("海洋", "动物", "庞大")),
    DuetWordEntry("海鸥", ("海洋", "动物", "天空")),
    # 2. 星空与宇宙 (12)
    DuetWordEntry("银河", ("宇宙", "夜晚", "光影")),
    DuetWordEntry("流星", ("宇宙", "夜晚", "许愿")),
    DuetWordEntry("望远镜", ("宇宙", "物品", "观察")),
    DuetWordEntry("宇航员", ("宇宙", "职业", "冒险")),
    DuetWordEntry("极光", ("宇宙", "自然", "光影")),
    DuetWordEntry("月球", ("宇宙", "夜晚", "圆")),
    DuetWordEntry("黑洞", ("宇宙", "科学", "神秘")),
    DuetWordEntry("火箭", ("宇宙", "交通", "火焰")),
    DuetWordEntry("卫星", ("宇宙", "科技", "天空")),
    DuetWordEntry("星云", ("宇宙", "色彩", "梦幻")),
    DuetWordEntry("日食", ("宇宙", "自然", "光影")),
    DuetWordEntry("陨石", ("宇宙", "自然", "岩石")),
    # 3. 自然与季节 (12)
    DuetWordEntry("樱花", ("自然", "春天", "花")),
    DuetWordEntry("落叶", ("自然", "秋天", "风")),
    DuetWordEntry("雪人", ("自然", "冬天", "童趣")),
    DuetWordEntry("彩虹", ("自然", "天空", "色彩")),
    DuetWordEntry("萤火虫", ("自然", "夜晚", "光影")),
    DuetWordEntry("向日葵", ("自然", "夏天", "花")),
    DuetWordEntry("枫叶", ("自然", "秋天", "红色")),
    DuetWordEntry("晨雾", ("自然", "清晨", "梦境")),
    DuetWordEntry("竹林", ("自然", "植物", "清幽")),
    DuetWordEntry("瀑布", ("自然", "水流", "山谷")),
    DuetWordEntry("温泉", ("自然", "冬天", "温暖")),
    DuetWordEntry("火山", ("自然", "火焰", "岩石")),
    # 4. 动物伙伴 (12)
    DuetWordEntry("大熊猫", ("动物", "可爱", "黑白")),
    DuetWordEntry("企鹅", ("动物", "冬天", "黑白")),
    DuetWordEntry("猫头鹰", ("动物", "夜晚", "森林")),
    DuetWordEntry("松鼠", ("动物", "森林", "秋天")),
    DuetWordEntry("狐狸", ("动物", "森林", "机智")),
    DuetWordEntry("刺猬", ("动物", "森林", "尖刺")),
    DuetWordEntry("蝴蝶", ("动物", "春天", "色彩")),
    DuetWordEntry("蜜蜂", ("动物", "花", "甜蜜")),
    DuetWordEntry("天鹅", ("动物", "优雅", "水流")),
    DuetWordEntry("长颈鹿", ("动物", "草原", "高大")),
    DuetWordEntry("树懒", ("动物", "森林", "悠闲")),
    DuetWordEntry("柴犬", ("动物", "可爱", "温暖")),
    # 5. 美食与茶饮 (12)
    DuetWordEntry("火锅", ("美食", "温暖", "聚会")),
    DuetWordEntry("珍珠奶茶", ("美食", "饮品", "甜蜜")),
    DuetWordEntry("咖啡", ("美食", "饮品", "清晨")),
    DuetWordEntry("饺子", ("美食", "节日", "团圆")),
    DuetWordEntry("冰淇淋", ("美食", "夏天", "甜蜜")),
    DuetWordEntry("抹茶", ("美食", "饮品", "绿色")),
    DuetWordEntry("寿司", ("美食", "海洋", "精致")),
    DuetWordEntry("披萨", ("美食", "聚会", "圆")),
    DuetWordEntry("拉面", ("美食", "温暖", "面食")),
    DuetWordEntry("巧克力", ("美食", "甜蜜", "礼物")),
    DuetWordEntry("月饼", ("美食", "节日", "圆")),
    DuetWordEntry("糖葫芦", ("美食", "冬天", "红色")),
    # 6. 艺术与音乐 (12)
    DuetWordEntry("钢琴", ("音乐", "艺术", "黑白")),
    DuetWordEntry("吉他", ("音乐", "艺术", "木质")),
    DuetWordEntry("交响乐", ("音乐", "艺术", "舞台")),
    DuetWordEntry("水彩", ("艺术", "色彩", "绘画")),
    DuetWordEntry("雕塑", ("艺术", "手工", "岩石")),
    DuetWordEntry("京剧", ("艺术", "传统", "舞台")),
    DuetWordEntry("皮影戏", ("艺术", "传统", "光影")),
    DuetWordEntry("折纸", ("艺术", "手工", "纸张")),
    DuetWordEntry("毛笔", ("艺术", "传统", "书写")),
    DuetWordEntry("油画", ("艺术", "色彩", "绘画")),
    DuetWordEntry("黑胶", ("音乐", "复古", "圆")),
    DuetWordEntry("芭蕾", ("艺术", "舞台", "优雅")),
    # 7. 建筑与场所 (12)
    DuetWordEntry("图书馆", ("建筑", "阅读", "宁静")),
    DuetWordEntry("摩天轮", ("建筑", "浪漫", "圆")),
    DuetWordEntry("咖啡馆", ("建筑", "饮品", "悠闲")),
    DuetWordEntry("天文台", ("建筑", "宇宙", "观察")),
    DuetWordEntry("游乐园", ("建筑", "童趣", "快乐")),
    DuetWordEntry("水族馆", ("建筑", "海洋", "梦幻")),
    DuetWordEntry("书店", ("建筑", "阅读", "纸张")),
    DuetWordEntry("便利店", ("建筑", "夜晚", "生活")),
    DuetWordEntry("电影院", ("建筑", "光影", "故事")),
    DuetWordEntry("城堡", ("建筑", "童话", "古老")),
    DuetWordEntry("长城", ("建筑", "传统", "山谷")),
    DuetWordEntry("夜市", ("建筑", "夜晚", "美食")),
    # 8. 旅行与交通 (12)
    DuetWordEntry("列车", ("交通", "旅行", "时间")),
    DuetWordEntry("热气球", ("交通", "天空", "浪漫")),
    DuetWordEntry("护照", ("旅行", "纸张", "冒险")),
    DuetWordEntry("行李箱", ("旅行", "物品", "出发")),
    DuetWordEntry("明信片", ("旅行", "纸张", "回忆")),
    DuetWordEntry("指南针", ("旅行", "冒险", "方向")),
    DuetWordEntry("风筝", ("天空", "风", "春天")),
    DuetWordEntry("帐篷", ("旅行", "户外", "夜晚")),
    DuetWordEntry("单车", ("交通", "风", "青春")),
    DuetWordEntry("邮轮", ("交通", "海洋", "旅行")),
    DuetWordEntry("缆车", ("交通", "山谷", "天空")),
    DuetWordEntry("地图", ("旅行", "方向", "纸张")),
    # 9. 日常物件 (12)
    DuetWordEntry("雨伞", ("物品", "雨天", "保护")),
    DuetWordEntry("耳机", ("物品", "音乐", "科技")),
    DuetWordEntry("闹钟", ("物品", "清晨", "时间")),
    DuetWordEntry("台灯", ("物品", "光影", "夜晚")),
    DuetWordEntry("相机", ("物品", "光影", "回忆")),
    DuetWordEntry("沙漏", ("物品", "时间", "玻璃")),
    DuetWordEntry("钥匙", ("物品", "秘密", "开启")),
    DuetWordEntry("怀表", ("物品", "时间", "复古")),
    DuetWordEntry("邮票", ("物品", "收藏", "纸张")),
    DuetWordEntry("蜡烛", ("物品", "火焰", "浪漫")),
    DuetWordEntry("镜子", ("物品", "光影", "玻璃")),
    DuetWordEntry("风铃", ("物品", "风", "声音")),
    # 10. 奇幻与童话 (12)
    DuetWordEntry("魔法帽", ("奇幻", "神秘", "舞台")),
    DuetWordEntry("独角兽", ("奇幻", "动物", "梦幻")),
    DuetWordEntry("飞毯", ("奇幻", "天空", "旅行")),
    DuetWordEntry("水晶球", ("奇幻", "神秘", "玻璃")),
    DuetWordEntry("藏宝图", ("奇幻", "冒险", "秘密")),
    DuetWordEntry("精灵", ("奇幻", "森林", "梦幻")),
    DuetWordEntry("龙卷风", ("自然", "风", "风暴")),
    DuetWordEntry("迷宫", ("奇幻", "冒险", "方向")),
    DuetWordEntry("时光机", ("奇幻", "时间", "科技")),
    DuetWordEntry("漂流瓶", ("海洋", "秘密", "浪漫")),
    DuetWordEntry("孔明灯", ("传统", "夜晚", "许愿")),
    DuetWordEntry("稻草人", ("童话", "秋天", "田野")),
    # 11. 校园与成长 (12)
    DuetWordEntry("黑板", ("校园", "书写", "青春")),
    DuetWordEntry("书包", ("校园", "物品", "出发")),
    DuetWordEntry("毕业照", ("校园", "回忆", "青春")),
    DuetWordEntry("纸飞机", ("校园", "天空", "纸张")),
    DuetWordEntry("日记本", ("校园", "书写", "秘密")),
    DuetWordEntry("课间操", ("校园", "青春", "运动")),
    DuetWordEntry("铅笔盒", ("校园", "物品", "书写")),
    DuetWordEntry("秋千", ("童趣", "风", "青春")),
    DuetWordEntry("奖状", ("校园", "荣誉", "纸张")),
    DuetWordEntry("操场", ("校园", "运动", "奔跑")),
    DuetWordEntry("实验室", ("校园", "科学", "观察")),
    DuetWordEntry("校服", ("校园", "青春", "回忆")),
    # 12. 科技与未来 (12)
    DuetWordEntry("机器人", ("科技", "未来", "智慧")),
    DuetWordEntry("全息图", ("科技", "光影", "未来")),
    DuetWordEntry("芯片", ("科技", "精密", "智慧")),
    DuetWordEntry("量子", ("科技", "科学", "神秘")),
    DuetWordEntry("无人机", ("科技", "天空", "观察")),
    DuetWordEntry("代码", ("科技", "书写", "智慧")),
    DuetWordEntry("显卡", ("科技", "光影", "精密")),
    DuetWordEntry("激光", ("科技", "光影", "能量")),
    DuetWordEntry("磁场", ("科学", "方向", "能量")),
    DuetWordEntry("电路", ("科技", "能量", "精密")),
    DuetWordEntry("信号塔", ("科技", "建筑", "通信")),
    DuetWordEntry("飞船", ("科技", "宇宙", "交通")),
    # 13. 运动与竞技 (12)
    DuetWordEntry("围棋", ("运动", "传统", "黑白")),
    DuetWordEntry("马拉松", ("运动", "奔跑", "坚持")),
    DuetWordEntry("滑雪", ("运动", "冬天", "速度")),
    DuetWordEntry("冲浪", ("运动", "海洋", "夏天")),
    DuetWordEntry("射箭", ("运动", "方向", "精准")),
    DuetWordEntry("击剑", ("运动", "优雅", "速度")),
    DuetWordEntry("滑板", ("运动", "青春", "速度")),
    DuetWordEntry("羽毛球", ("运动", "天空", "轻盈")),
    DuetWordEntry("跳伞", ("运动", "天空", "冒险")),
    DuetWordEntry("攀岩", ("运动", "山谷", "冒险")),
    DuetWordEntry("象棋", ("运动", "传统", "策略")),
    DuetWordEntry("接力棒", ("运动", "协作", "奔跑")),
    # 14. 节日与烟火 (12)
    DuetWordEntry("烟花", ("节日", "夜晚", "光影")),
    DuetWordEntry("灯笼", ("节日", "传统", "红色")),
    DuetWordEntry("春联", ("节日", "传统", "红色")),
    DuetWordEntry("粽子", ("节日", "美食", "绿色")),
    DuetWordEntry("圣诞树", ("节日", "冬天", "绿色")),
    DuetWordEntry("鞭炮", ("节日", "声音", "红色")),
    DuetWordEntry("庙会", ("节日", "传统", "热闹")),
    DuetWordEntry("花灯", ("节日", "光影", "浪漫")),
    DuetWordEntry("团圆", ("节日", "温暖", "幸福")),
    DuetWordEntry("许愿树", ("节日", "许愿", "植物")),
    DuetWordEntry("香囊", ("节日", "传统", "香气")),
    DuetWordEntry("倒计时", ("节日", "时间", "期待")),
    # 15. 职业与角色 (12)
    DuetWordEntry("侦探", ("职业", "秘密", "智慧")),
    DuetWordEntry("魔术师", ("职业", "舞台", "神秘")),
    DuetWordEntry("厨师", ("职业", "美食", "火焰")),
    DuetWordEntry("摄影师", ("职业", "光影", "回忆")),
    DuetWordEntry("园丁", ("职业", "花", "植物")),
    DuetWordEntry("船长", ("职业", "海洋", "方向")),
    DuetWordEntry("调酒师", ("职业", "饮品", "夜晚")),
    DuetWordEntry("画家", ("职业", "艺术", "色彩")),
    DuetWordEntry("医生", ("职业", "保护", "温暖")),
    DuetWordEntry("消防员", ("职业", "火焰", "保护")),
    DuetWordEntry("诗人", ("职业", "文字", "浪漫")),
    DuetWordEntry("铁匠", ("职业", "火焰", "手工")),
    # 16. 书影与传说 (12)
    DuetWordEntry("西游记", ("故事", "传统", "冒险")),
    DuetWordEntry("桃花源", ("故事", "自然", "宁静")),
    DuetWordEntry("武侠", ("故事", "传统", "江湖")),
    DuetWordEntry("悬疑", ("故事", "秘密", "推理")),
    DuetWordEntry("科幻", ("故事", "未来", "宇宙")),
    DuetWordEntry("童话", ("故事", "童趣", "梦幻")),
    DuetWordEntry("侦探小说", ("故事", "推理", "阅读")),
    DuetWordEntry("喜剧", ("故事", "快乐", "舞台")),
    DuetWordEntry("话剧", ("故事", "舞台", "艺术")),
    DuetWordEntry("纪录片", ("故事", "观察", "真实")),
    DuetWordEntry("神话", ("故事", "古老", "奇幻")),
    DuetWordEntry("诗集", ("故事", "文字", "纸张")),
    # 17. 情绪与氛围 (12)
    DuetWordEntry("晚风", ("氛围", "风", "浪漫")),
    DuetWordEntry("清晨", ("氛围", "时间", "光影")),
    DuetWordEntry("霓虹", ("氛围", "夜晚", "色彩")),
    DuetWordEntry("暖阳", ("氛围", "温暖", "光影")),
    DuetWordEntry("微雨", ("氛围", "雨天", "宁静")),
    DuetWordEntry("黄昏", ("氛围", "时间", "浪漫")),
    DuetWordEntry("午夜", ("氛围", "夜晚", "神秘")),
    DuetWordEntry("回声", ("氛围", "声音", "山谷")),
    DuetWordEntry("剪影", ("氛围", "光影", "艺术")),
    DuetWordEntry("微光", ("氛围", "光影", "希望")),
    DuetWordEntry("宁静", ("氛围", "阅读", "悠闲")),
    DuetWordEntry("花火", ("氛围", "夏天", "光影")),
    # 18. 手工与生活 (12)
    DuetWordEntry("烘焙", ("手工", "美食", "温暖")),
    DuetWordEntry("陶艺", ("手工", "艺术", "旋转")),
    DuetWordEntry("拼图", ("手工", "策略", "专注")),
    DuetWordEntry("刺绣", ("手工", "传统", "精致")),
    DuetWordEntry("盆栽", ("生活", "植物", "绿色")),
    DuetWordEntry("插花", ("手工", "花", "优雅")),
    DuetWordEntry("露营", ("生活", "户外", "夜晚")),
    DuetWordEntry("观星", ("生活", "宇宙", "夜晚")),
    DuetWordEntry("手账", ("手工", "纸张", "回忆")),
    DuetWordEntry("木雕", ("手工", "木质", "艺术")),
    DuetWordEntry("风车", ("童趣", "风", "旋转")),
    DuetWordEntry("积木", ("童趣", "手工", "建筑")),
)

WORD_TAGS_MAP: dict[str, tuple[str, ...]] = {
    entry.word: entry.tags for entry in WORD_BANK
}

_CLEAN_CLUE_RE = re.compile(r"[\s\W_]+")


def _norm_word(text: str) -> str:
    return _CLEAN_CLUE_RE.sub("", str(text or "").strip().lower())


def clean_clue_word(value: Any) -> str:
    cleaned = " ".join(str(value or "").strip().split())
    cleaned = cleaned.strip("，。！？、；：,.!?;:\"'“”‘’()（）[]【】")
    if not cleaned:
        raise ValueError("暗号词不能为空")
    if len(cleaned) > 16:
        raise ValueError("暗号词不能超过 16 个字符")
    if " " in cleaned:
        cleaned = cleaned.split()[0]
    return cleaned


@dataclass(slots=True)
class DuetCard:
    """One board word card carrying an authentic double-sided Codenames Duet keycard.

    - ``human_key_role`` is Human's spymaster side (guides Human's clues for Bot;
      Bot's guesses are evaluated against ``human_key_role``).
    - ``bot_key_role`` is Bot's spymaster side (guides Bot's clues for Human;
      Human's guesses are evaluated against ``bot_key_role``; strictly server-only
      until the match finishes!).
    - Bystander misses on one side set ``missed_by_human`` / ``missed_by_bot``
      while keeping ``revealed = False`` so a card that is still an agent on the
      other side's keycard never soft-locks.
    """

    index: int
    word: str
    human_key_role: CardRole
    bot_key_role: CardRole
    tags: tuple[str, ...]
    revealed: bool = False
    revealed_by: Literal["", "human", "bot"] = ""
    revealed_role: Literal["", "agent", "assassin"] = ""
    missed_by_human: bool = False
    missed_by_bot: bool = False

    @property
    def is_team_agent(self) -> bool:
        return self.human_key_role == "agent" or self.bot_key_role == "agent"

    @property
    def role(self) -> CardRole:
        """Combined team role (used for revealed stamps & post-game reveal)."""
        if self.revealed_role:
            return self.revealed_role
        if self.is_team_agent:
            return "agent"
        if self.human_key_role == "assassin" or self.bot_key_role == "assassin":
            return "assassin"
        return "bystander"


@dataclass(slots=True)
class CodenamesDuetGame:
    """Co-op 1v1 Codenames Duet with authentic double-sided asymmetric keycards."""

    difficulty: Difficulty = "normal"
    max_turns: int = 9
    first_role: TurnRole = "human_guess"
    auto_opening_clue: bool = True
    cards: list[DuetCard] = field(default_factory=list)
    phase: DuetPhase = "playing"
    turn_role: TurnRole = "human_guess"
    turns_left: int = 9
    agents_found: int = 0
    agents_total: int = AGENTS_TOTAL
    guesses_remaining: int = 0
    guesses_made_this_turn: int = 0
    active_clue: dict[str, Any] | None = None
    used_clues: list[str] = field(default_factory=list)
    coop_won: bool = False
    winner: str = ""
    event_seq: int = 0
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.max_turns = max(6, min(int(self.max_turns), 15))
        self.turns_left = self.max_turns
        self.turn_role = (
            "bot_guess" if self.first_role == "bot_guess" else "human_guess"
        )
        if not self.cards:
            self._deal_board()
        else:
            self.agents_total = sum(1 for c in self.cards if c.is_team_agent)
        if self.turn_role == "human_guess" and self.auto_opening_clue:
            clue, count = self.deterministic_bot_clue()
            self.set_bot_clue(clue, count, source="deterministic")

    @property
    def finished(self) -> bool:
        return self.phase == "finished"

    @property
    def draw(self) -> bool:
        return False

    @property
    def human_key_agents_total(self) -> int:
        return sum(1 for c in self.cards if c.human_key_role == "agent")

    @property
    def human_key_agents_found(self) -> int:
        return sum(1 for c in self.cards if c.revealed and c.human_key_role == "agent")

    @property
    def human_key_agents_remaining(self) -> int:
        return max(0, self.human_key_agents_total - self.human_key_agents_found)

    @property
    def bot_key_agents_total(self) -> int:
        return sum(1 for c in self.cards if c.bot_key_role == "agent")

    @property
    def bot_key_agents_found(self) -> int:
        return sum(1 for c in self.cards if c.revealed and c.bot_key_role == "agent")

    @property
    def bot_key_agents_remaining(self) -> int:
        return max(0, self.bot_key_agents_total - self.bot_key_agents_found)

    def _deal_board(self) -> None:
        pool = list(WORD_BANK)
        rng = secrets.SystemRandom()
        chosen = rng.sample(pool, BOARD_COUNT)
        # Authentic double-sided keycard distribution on 4x4 (16 cards):
        # - 2 shared agents (agent on BOTH keys)
        # - 3 human-key-only agents (Bot must find via Human's clues)
        # - 3 bot-key-only agents (Human must find via Bot's clues; NEVER shown on human_key!)
        # - 1 human-key assassin (bystander on bot_key; fatal if Bot guesses)
        # - 1 bot-key assassin (bystander on human_key; fatal if Human guesses)
        # - 6 pure bystanders
        # Union = 8 unique team agents; each side holds 5 agents + 1 assassin.
        role_pairs: list[tuple[CardRole, CardRole]] = (
            [("agent", "agent")] * SHARED_AGENTS
            + [("agent", "bystander")] * SIDE_ONLY_AGENTS
            + [("bystander", "agent")] * SIDE_ONLY_AGENTS
            + [("assassin", "bystander")] * SIDE_ASSASSINS
            + [("bystander", "assassin")] * SIDE_ASSASSINS
            + [("bystander", "bystander")] * BYSTANDER_TOTAL
        )
        rng.shuffle(role_pairs)
        self.cards = [
            DuetCard(
                index=idx,
                word=entry.word,
                human_key_role=human_role,
                bot_key_role=bot_role,
                tags=entry.tags,
            )
            for idx, (entry, (human_role, bot_role)) in enumerate(
                zip(chosen, role_pairs)
            )
        ]
        self.agents_total = sum(1 for c in self.cards if c.is_team_agent)

    def unrevealed_public_words(
        self, *, for_actor: Literal["", "human", "bot"] = "bot"
    ) -> dict[int, str]:
        """Return ONLY eligible unrevealed card indices and words (zero role leakage!).

        Defaults to ``for_actor="bot"`` so Bot guessers never re-pick cards that Bot
        already confirmed as bystanders (``missed_by_bot``).
        """
        result: dict[int, str] = {}
        for card in self.cards:
            if card.revealed:
                continue
            if for_actor == "bot" and card.missed_by_bot:
                continue
            if for_actor == "human" and card.missed_by_human:
                continue
            result[card.index] = card.word
        return result

    def bot_clue_targets(self) -> dict[str, list[str]]:
        """Return remaining ``bot_key_role`` buckets strictly for Bot's spymaster clue generation."""
        return {
            "agents": [
                c.word
                for c in self.cards
                if not c.revealed and c.bot_key_role == "agent"
            ],
            "assassin": [
                c.word
                for c in self.cards
                if not c.revealed and c.bot_key_role == "assassin"
            ],
            "bystanders": [
                c.word
                for c in self.cards
                if not c.revealed
                and not c.missed_by_human
                and c.bot_key_role == "bystander"
            ],
        }

    def is_legal_clue(self, clue: str) -> bool:
        """Check clue does not duplicate or contain any unrevealed board word."""
        norm_clue = _norm_word(clue)
        if not norm_clue:
            return False
        for card in self.cards:
            if card.revealed:
                continue
            norm_card = _norm_word(card.word)
            if not norm_card:
                continue
            if norm_clue == norm_card or norm_card in norm_clue or norm_clue in norm_card:
                return False
        return True

    def deterministic_bot_clue(self) -> tuple[str, int]:
        """Zero-LLM semantic tag clue generator using strictly ``bot_key_role``."""
        unrevealed_agents = [
            c for c in self.cards if not c.revealed and c.bot_key_role == "agent"
        ]
        if not unrevealed_agents:
            return "终点", 1

        assassin_tags = {
            tag
            for c in self.cards
            if not c.revealed and c.bot_key_role == "assassin"
            for tag in c.tags
        }
        bystander_tags: dict[str, int] = {}
        for c in self.cards:
            if not c.revealed and not c.missed_by_human and c.bot_key_role == "bystander":
                for tag in c.tags:
                    bystander_tags[tag] = bystander_tags.get(tag, 0) + 1

        agent_tag_counts: dict[str, int] = {}
        for c in unrevealed_agents:
            for tag in c.tags:
                agent_tag_counts[tag] = agent_tag_counts.get(tag, 0) + 1

        used_norm = {_norm_word(item) for item in self.used_clues}
        best_tag = ""
        best_count = 1
        best_score = -999.0

        for tag, count in agent_tag_counts.items():
            if not self.is_legal_clue(tag):
                continue
            if _norm_word(tag) in used_norm:
                continue
            score = count * 3.0 - bystander_tags.get(tag, 0) * 1.4
            if tag in assassin_tags:
                score -= 10.0
            if score > best_score:
                best_score = score
                best_tag = tag
                best_count = min(count, 3)

        if not best_tag:
            for card in unrevealed_agents:
                for tag in card.tags:
                    if self.is_legal_clue(tag):
                        return tag, 1
            return "线索", 1

        return best_tag, max(1, min(best_count, len(unrevealed_agents)))

    def set_bot_clue(
        self,
        clue: str,
        count: int,
        *,
        source: str = "bot",
    ) -> dict[str, Any]:
        """Set or refine Bot's clue at the start of a human_guess turn."""
        if self.finished:
            raise ValueError("本局双人代号已经结束")
        if self.turn_role != "human_guess":
            raise ValueError("当前不是 Bot 出暗号、玩家猜词的回合")
        if self.guesses_made_this_turn > 0:
            raise ValueError("本回合已经开始猜词，无法修改暗号")

        cleaned = clean_clue_word(clue)
        if not self.is_legal_clue(cleaned):
            cleaned, count = self.deterministic_bot_clue()

        remaining_agents = max(1, self.bot_key_agents_remaining)
        clamped_count = max(1, min(int(count), remaining_agents))

        self.active_clue = {
            "word": cleaned,
            "count": clamped_count,
            "giver": "bot",
            "source": source,
        }
        # Classic Codenames +1 bonus guess allowance.
        self.guesses_remaining = clamped_count + 1
        if cleaned not in self.used_clues:
            self.used_clues.append(cleaned)
        return dict(self.active_clue)

    def guess_card(self, index: int) -> dict[str, Any]:
        """Human flips one card during a human_guess turn (evaluated against ``bot_key_role``)."""
        if self.finished:
            raise ValueError("本局双人代号已经结束")
        if self.turn_role != "human_guess":
            raise ValueError("当前轮到你给出暗号，请先提交暗号")
        if self.active_clue is None:
            raise ValueError("请等待 Bot 给出本轮暗号")
        return self._flip_card(index, actor="human")

    def end_turn(self) -> dict[str, Any]:
        """Human voluntarily ends the current guessing turn to play safely."""
        if self.finished:
            raise ValueError("本局双人代号已经结束")
        if self.turn_role != "human_guess":
            raise ValueError("当前不在玩家猜词阶段")
        return self._advance_turn(reason="manual_stop", actor="human")

    def give_clue(self, clue: str, count: int) -> dict[str, Any]:
        """Human spymaster submits a clue + count for Bot during a bot_guess turn."""
        if self.finished:
            raise ValueError("本局双人代号已经结束")
        if self.turn_role != "bot_guess":
            raise ValueError("当前轮到你根据 Bot 的暗号猜词")
        if self.active_clue is not None:
            raise ValueError("本回合暗号已经提交，请等待 Bot 猜词")

        cleaned = clean_clue_word(clue)
        if not self.is_legal_clue(cleaned):
            raise ValueError("暗号词不能与场上未翻开的词完全相同或互相包含")

        try:
            parsed_count = int(count)
        except (TypeError, ValueError) as exc:
            raise ValueError("提示词数必须是整数") from exc
        remaining_agents = max(1, self.human_key_agents_remaining)
        if not (1 <= parsed_count <= remaining_agents):
            raise ValueError(
                f"提示词数必须在 1 到 {remaining_agents} 之间（你的密钥卡还剩 {remaining_agents} 名特工）"
            )

        self.active_clue = {
            "word": cleaned,
            "count": parsed_count,
            "giver": "human",
        }
        self.guesses_remaining = parsed_count
        self.guesses_made_this_turn = 0
        if cleaned not in self.used_clues:
            self.used_clues.append(cleaned)

        self.event_seq += 1
        event: dict[str, Any] = {
            "seq": self.event_seq,
            "type": "clue",
            "actor": "human",
            "clue": cleaned,
            "count": parsed_count,
            "turn_role": self.turn_role,
            "turns_left": self.turns_left,
            "finished": False,
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)
        return dict(event)

    def apply_bot_guess(self, index: int) -> dict[str, Any]:
        """Bot flips one card during a bot_guess turn (evaluated against ``human_key_role``)."""
        if self.finished:
            raise ValueError("本局双人代号已经结束")
        if self.turn_role != "bot_guess":
            raise ValueError("当前不是 Bot 猜词回合")
        if self.active_clue is None:
            raise ValueError("尚未收到玩家暗号")
        return self._flip_card(index, actor="bot")

    def finish_bot_turn(self) -> dict[str, Any]:
        """Conclude Bot's guessing turn early (e.g. cautious stop on low confidence)."""
        if self.finished:
            return dict(self.last_event or {})
        if self.turn_role != "bot_guess":
            return dict(self.last_event or {})
        return self._advance_turn(reason="bot_stop", actor="bot")

    def resign_human(self) -> None:
        if self.finished:
            raise ValueError("本局双人代号已经结束")
        self.phase = "finished"
        self.coop_won = False
        self.winner = "failed"
        self.event_seq += 1
        event: dict[str, Any] = {
            "seq": self.event_seq,
            "type": "resign",
            "actor": "human",
            "finished": True,
            "coop_won": False,
            "winner": "failed",
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)

    def snapshot(self, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return strictly privacy-safe dual-keycard snapshot.

        Privacy invariants:
        - ``bot_key_role`` is STRICTLY ``"hidden"`` for every viewer (player AND
          spectator) while the game is active; revealed ONLY when ``finished=True``.
        - ``human_key_role`` is visible ONLY to the active bound player (or when
          finished) — NEVER to spectators!
        - ``key_role`` shows ``human_key_role`` on ``bot_guess`` turns (and on
          finish), and remains ``"hidden"`` on unrevealed cards during ``human_guess``
          (while ``human_key_role`` enables optional player key-card peeking).
        - ``role`` is ``"hidden"`` for every unrevealed card while active.
        """
        show_human_key = self.finished or viewer_is_player
        reveal_keymap = self.finished or (
            viewer_is_player and self.turn_role == "bot_guess"
        )
        cards_out: list[dict[str, Any]] = []
        for card in self.cards:
            public_role: PublicCardRole = (
                card.role if (card.revealed or self.finished) else "hidden"
            )
            human_key_out: PublicCardRole = (
                card.human_key_role if show_human_key else "hidden"
            )
            bot_key_out: PublicCardRole = (
                card.bot_key_role if self.finished else "hidden"
            )
            key_role: PublicCardRole = (
                card.human_key_role
                if reveal_keymap
                else (public_role if card.revealed else "hidden")
            )
            cards_out.append(
                {
                    "index": card.index,
                    "word": card.word,
                    "revealed": card.revealed,
                    "revealed_by": card.revealed_by,
                    "role": public_role,
                    "key_role": key_role,
                    "human_key_role": human_key_out,
                    "bot_key_role": bot_key_out,
                    "missed_by_human": card.missed_by_human,
                    "missed_by_bot": card.missed_by_bot,
                }
            )
        return {
            "kind": "codenames_duet",
            "dual_keycard": True,
            "phase": self.phase,
            "turn_role": self.turn_role,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "turns_left": self.turns_left,
            "max_turns": self.max_turns,
            "agents_found": self.agents_found,
            "agents_total": self.agents_total,
            "human_key_agents_found": self.human_key_agents_found,
            "human_key_agents_total": self.human_key_agents_total,
            "bot_key_agents_found": self.bot_key_agents_found,
            "bot_key_agents_total": self.bot_key_agents_total,
            "shared_agents_total": SHARED_AGENTS,
            "guesses_remaining": self.guesses_remaining,
            "active_clue": dict(self.active_clue) if self.active_clue else None,
            "cards": cards_out,
            "event_seq": self.event_seq,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-60:]],
        }

    public_snapshot = snapshot

    def _flip_card(self, index: int, *, actor: Literal["human", "bot"]) -> dict[str, Any]:
        try:
            idx = int(index)
        except (TypeError, ValueError) as exc:
            raise ValueError("词卡编号必须是整数") from exc
        if not (0 <= idx < len(self.cards)):
            raise ValueError(f"词卡编号必须在 0 到 {len(self.cards) - 1} 之间")
        card = self.cards[idx]
        if card.revealed:
            raise ValueError("这张词卡已经翻开了")
        if actor == "human" and card.missed_by_human:
            raise ValueError("这张词卡已确认不是对方密钥中的特工，无需重复点选")
        if actor == "bot" and card.missed_by_bot:
            raise ValueError("搭档已经排查过这张词卡")

        # Asymmetric dual-keycard resolution:
        # Human guesses against Bot's keycard; Bot guesses against Human's keycard.
        effective_role: CardRole = (
            card.bot_key_role if actor == "human" else card.human_key_role
        )
        self.guesses_made_this_turn += 1
        turn_ended = False
        end_reason = "limit_reached"

        if effective_role == "agent":
            card.revealed = True
            card.revealed_by = actor
            card.revealed_role = "agent"
            self.agents_found += 1
            self.guesses_remaining = max(0, self.guesses_remaining - 1)
            if self.agents_found >= self.agents_total:
                self.phase = "finished"
                self.coop_won = True
                self.winner = "team"
                self.guesses_remaining = 0
                turn_ended = True
            elif (actor == "human" and self.bot_key_agents_remaining <= 0) or (
                actor == "bot" and self.human_key_agents_remaining <= 0
            ):
                self.guesses_remaining = 0
                turn_ended = True
                end_reason = "side_cleared"
            elif self.guesses_remaining <= 0:
                turn_ended = True
                end_reason = "limit_reached"
        elif effective_role == "assassin":
            card.revealed = True
            card.revealed_by = actor
            card.revealed_role = "assassin"
            self.phase = "finished"
            self.coop_won = False
            self.winner = "failed"
            self.guesses_remaining = 0
            turn_ended = True
        else:
            # Bystander on the active side's keycard: keep card.revealed = False so
            # it can STILL be found if it is an agent on the OTHER side's keycard!
            if actor == "human":
                card.missed_by_human = True
            else:
                card.missed_by_bot = True
            self.guesses_remaining = 0
            turn_ended = True
            end_reason = "bystander"

        self.event_seq += 1
        event: dict[str, Any] = {
            "seq": self.event_seq,
            "type": "guess",
            "actor": actor,
            "index": card.index,
            "word": card.word,
            "role": effective_role,
            "agents_found": self.agents_found,
            "agents_total": self.agents_total,
            "human_key_agents_found": self.human_key_agents_found,
            "human_key_agents_total": self.human_key_agents_total,
            "bot_key_agents_found": self.bot_key_agents_found,
            "bot_key_agents_total": self.bot_key_agents_total,
            "missed_by_human": card.missed_by_human,
            "missed_by_bot": card.missed_by_bot,
            "turn_ended": turn_ended,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)

        if turn_ended and not self.finished:
            self._advance_turn(
                reason=end_reason,
                actor=actor,
                record_event=False,
            )
            event["next_turn_role"] = self.turn_role
            event["turns_left"] = self.turns_left
            event["finished"] = self.finished
            event["coop_won"] = self.coop_won
            event["winner"] = self.winner
            self.last_event = dict(event)
            if self.history:
                self.history[-1] = dict(event)
        else:
            event["next_turn_role"] = self.turn_role
            event["turns_left"] = self.turns_left

        return dict(event)

    def _advance_turn(
        self,
        *,
        reason: str,
        actor: Literal["human", "bot"],
        record_event: bool = True,
    ) -> dict[str, Any]:
        self.turns_left = max(0, self.turns_left - 1)
        self.active_clue = None
        self.guesses_remaining = 0
        self.guesses_made_this_turn = 0

        if self.turns_left <= 0 and self.agents_found < self.agents_total:
            self.phase = "finished"
            self.coop_won = False
            self.winner = "failed"
        else:
            desired: TurnRole = (
                "bot_guess" if self.turn_role == "human_guess" else "human_guess"
            )
            # Authentic Codenames Duet rule: if one keycard's 5 agents are all found,
            # automatically stay on the side that still has unfound agents!
            if (
                desired == "bot_guess"
                and self.human_key_agents_remaining <= 0
                and self.bot_key_agents_remaining > 0
            ):
                desired = "human_guess"
            elif (
                desired == "human_guess"
                and self.bot_key_agents_remaining <= 0
                and self.human_key_agents_remaining > 0
            ):
                desired = "bot_guess"

            self.turn_role = desired
            if self.turn_role == "human_guess" and self.auto_opening_clue:
                clue, count = self.deterministic_bot_clue()
                self.set_bot_clue(clue, count, source="deterministic")

        if record_event:
            self.event_seq += 1
        event: dict[str, Any] = {
            "seq": self.event_seq,
            "type": "turn_end",
            "actor": actor,
            "reason": reason,
            "next_turn_role": self.turn_role,
            "turns_left": self.turns_left,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "at": time.time(),
        }
        if record_event:
            self.last_event = event
            self._append_history(event)
        return dict(event)

    def _append_history(self, event: dict[str, Any]) -> None:
        self.history.append(dict(event))
        del self.history[:-80]
