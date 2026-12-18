from __future__ import annotations

import random
import secrets
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

Difficulty = Literal["easy", "normal", "hard"]
HandleMode = Literal["duel", "solo"]
MatchState = Literal["exact", "present", "absent"]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})

MAX_GUESSES = 10
MAX_HINTS = 2
MAX_EVENTS = 60

VALID_INITIALS: frozenset[str] = frozenset(
    {
        "",
        "b", "p", "m", "f",
        "d", "t", "n", "l",
        "g", "k", "h",
        "j", "q", "x",
        "zh", "ch", "sh", "r",
        "z", "c", "s",
    }
)

VALID_FINALS: frozenset[str] = frozenset(
    {
        "a", "o", "e", "i", "u", "ü",
        "ai", "ei", "ui", "ao", "ou", "iu", "ie", "üe", "er",
        "an", "en", "in", "un", "ün",
        "ang", "eng", "ing", "ong",
        "ia", "iao", "ian", "iang", "iong",
        "ua", "uo", "uai", "uan", "uang", "ueng",
        "üan",
    }
)

_TONE_MARKS: dict[str, tuple[str, str, str, str]] = {
    "a": ("ā", "á", "ǎ", "à"),
    "o": ("ō", "ó", "ǒ", "ò"),
    "e": ("ē", "é", "ě", "è"),
    "i": ("ī", "í", "ǐ", "ì"),
    "u": ("ū", "ú", "ǔ", "ù"),
    "ü": ("ǖ", "ǘ", "ǚ", "ǜ"),
}

_ZERO_INITIAL_Y_MAP: dict[str, str] = {
    "yi": "i",
    "yin": "in",
    "ying": "ing",
    "yu": "ü",
    "yue": "üe",
    "yuan": "üan",
    "yun": "ün",
    "you": "iu",
    "ya": "ia",
    "ye": "ie",
    "yao": "iao",
    "yan": "ian",
    "yang": "iang",
    "yong": "iong",
}

_ZERO_INITIAL_W_MAP: dict[str, str] = {
    "wu": "u",
    "wei": "ui",
    "wen": "un",
    "wa": "ua",
    "wo": "uo",
    "wai": "uai",
    "wan": "uan",
    "wang": "uang",
    "weng": "ueng",
}

_TWO_LETTER_INITIALS: tuple[str, ...] = ("zh", "ch", "sh")
_ONE_LETTER_INITIALS: frozenset[str] = frozenset(
    {"b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x", "r", "z", "c", "s"}
)


def _is_cjk_char(ch: str) -> bool:
    return len(ch) == 1 and "\u4e00" <= ch <= "\u9fff"


def _format_display_pinyin(base: str, tone: int) -> str:
    """Apply standard Mandarin tone diacritics to a base pinyin syllable."""
    text = base.replace("v", "ü")
    idx = -1
    if "a" in text:
        idx = text.index("a")
    elif "e" in text:
        idx = text.index("e")
    elif "ou" in text:
        idx = text.index("o")
    else:
        for i in range(len(text) - 1, -1, -1):
            if text[i] in _TONE_MARKS:
                idx = i
                break
    if idx < 0:
        return text
    vowel = text[idx]
    marked = _TONE_MARKS[vowel][tone - 1]
    return text[:idx] + marked + text[idx + 1 :]


def parse_pinyin_syllable(raw: str) -> tuple[str, str, int, str]:
    """Parse tone-numbered pinyin (e.g. ``yi1``, ``shun4``, ``lv4``) into
    ``(initial, final, tone, display_pinyin)`` using standard Handle phonology.

    Zero-initial syllables (including orthographic ``y`` and ``w`` forms) use
    ``initial == ""`` (e.g. ``yi1`` -> ``("", "i", 1, "yī")``).
    """
    token = raw.strip().lower()
    if len(token) < 2 or token[-1] not in "1234":
        raise ValueError(f"Invalid pinyin syllable with tone: {raw!r}")
    tone = int(token[-1])
    base = token[:-1]
    display = _format_display_pinyin(base, tone)

    if base in _ZERO_INITIAL_Y_MAP:
        initial, final = "", _ZERO_INITIAL_Y_MAP[base]
    elif base in _ZERO_INITIAL_W_MAP:
        initial, final = "", _ZERO_INITIAL_W_MAP[base]
    elif base[:2] in _TWO_LETTER_INITIALS:
        initial, final = base[:2], base[2:]
    elif base[0] in _ONE_LETTER_INITIALS:
        initial, final = base[0], base[1:]
        if initial in ("j", "q", "x") and final.startswith("u"):
            final = "ü" + final[1:]
        elif "v" in final:
            final = final.replace("v", "ü")
    else:
        initial, final = "", base.replace("v", "ü")

    if initial not in VALID_INITIALS or final not in VALID_FINALS:
        raise ValueError(f"Unrecognized pinyin decomposition for {raw!r}: ({initial!r}, {final!r})")
    return initial, final, tone, display


@dataclass(frozen=True, slots=True)
class CharPhonetic:
    """Exact phonetic metadata for one Chinese character in an idiom."""

    char: str
    initial: str
    final: str
    tone: int
    pinyin: str

    def as_tuple(self) -> tuple[str, str, str, int]:
        return (self.char, self.initial, self.final, self.tone)

    def to_dict(self) -> dict[str, Any]:
        return {
            "char": self.char,
            "initial": self.initial,
            "final": self.final,
            "tone": self.tone,
            "pinyin": self.pinyin,
        }


@dataclass(frozen=True, slots=True)
class IdiomEntry:
    """One verified 4-character Chinese idiom with full 4-slot phonetic data."""

    idiom: str
    chars: tuple[CharPhonetic, CharPhonetic, CharPhonetic, CharPhonetic]
    meaning: str

    def to_reveal_dict(self) -> dict[str, Any]:
        return {
            "idiom": self.idiom,
            "meaning": self.meaning,
            "chars": [c.to_dict() for c in self.chars],
        }


# ======================================================================
# 240 Curated, Well-Known Chinese 4-Character Idioms (Lexical Base Tones)
# Note: Dictionary base tones are used for 一 (yi1) and 不 (bu4), matching
# standard Handle (汉兜) & 《现代汉语词典》 conventions.
# ======================================================================

_RAW_IDIOM_BANK: tuple[tuple[str, str, str], ...] = (
    # --- 1..30: 顺遂、志向与气象 ---
    ("一帆风顺", "yi1 fan1 feng1 shun4", "船挂满帆顺风行驶，比喻非常顺利，没有任何阻碍"),
    ("万事如意", "wan4 shi4 ru2 yi4", "一切事情都符合心意，十分顺遂"),
    ("心想事成", "xin1 xiang3 shi4 cheng2", "心里想的事情都能如愿实现"),
    ("鹏程万里", "peng2 cheng2 wan4 li3", "大鹏展翅飞行万里，比喻前程远大"),
    ("步步高升", "bu4 bu4 gao1 sheng1", "职位、学业或境况不断向上提升"),
    ("马到成功", "ma3 dao4 cheng2 gong1", "战马一到便告捷，形容事情迅速顺利成功"),
    ("旗开得胜", "qi2 kai1 de2 sheng4", "战旗刚展开就取得胜利，比喻一开始就获得成功"),
    ("蒸蒸日上", "zheng1 zheng1 ri4 shang4", "形容事业或生活一天天向上发展，日益兴旺"),
    ("欣欣向荣", "xin1 xin1 xiang4 rong2", "草木茂盛生长，比喻事业蓬勃发展、兴盛繁荣"),
    ("前程似锦", "qian2 cheng2 si4 jin3", "前途像锦绣一样绚丽美好"),
    ("大展宏图", "da4 zhan3 hong2 tu2", "放手施展宏伟的计划与抱负"),
    ("乘风破浪", "cheng2 feng1 po4 lang4", "趁着顺风冲破巨浪，比喻不畏艰险勇往直前"),
    ("长风破浪", "chang2 feng1 po4 lang4", "乘长风破万里浪，比喻志向远大、勇于进取"),
    ("勇往直前", "yong3 wang3 zhi2 qian2", "勇敢地一直向前进，不退缩"),
    ("披荆斩棘", "pi1 jing1 zhan3 ji2", "劈开丛生荆棘，比喻在前进道路上清除障碍克服困难"),
    ("力争上游", "li4 zheng1 shang4 you2", "努力奋斗，争取达到先进或领先的位置"),
    ("再接再厉", "zai4 jie1 zai4 li4", "一次又一次地继续努力，毫不松懈"),
    ("精益求精", "jing1 yi4 qiu2 jing1", "已经很好了还要追求更加完美"),
    ("百尺竿头", "bai3 chi3 gan1 tou2", "比喻道行、造诣虽深，仍须继续努力更进一步"),
    ("厚积薄发", "hou4 ji1 bo2 fa1", "长期充分积累而后从容施展才华"),
    ("水到渠成", "shui3 dao4 qu2 cheng2", "水流到的地方自然成渠，比喻条件成熟事情自然成功"),
    ("瓜熟蒂落", "gua1 shu2 di4 luo4", "瓜熟了瓜蒂自然脱落，比喻时机一到事情自然水到渠成"),
    ("功德圆满", "gong1 de2 yuan2 man3", "积德行善或大事办得十全十美"),
    ("名列前茅", "ming2 lie4 qian2 mao2", "成绩或名次排在最前面"),
    ("出类拔萃", "chu1 lei4 ba2 cui4", "品行与才能远超同类，格外突出"),
    ("脱颖而出", "tuo1 ying3 er2 chu1", "锥尖透过布袋显露出来，比喻才能全部显现出来"),
    ("鹤立鸡群", "he4 li4 ji1 qun2", "白鹤站在鸡群中，比喻仪表或才能出众"),
    ("独占鳌头", "du2 zhan4 ao2 tou2", "居于首位或获得第一名"),
    ("风华正茂", "feng1 hua2 zheng4 mao4", "风采才华正处于最茂盛的年华"),
    ("朝气蓬勃", "zhao1 qi4 peng2 bo2", "充满青春活力与积极向上的气象"),

    # --- 31..60: 山水、四时与自然 ---
    ("春暖花开", "chun1 nuan3 hua1 kai1", "春天气候温暖，百花盛开"),
    ("鸟语花香", "niao3 yu3 hua1 xiang1", "鸟儿鸣唱，花朵芬芳，形容春天生机勃勃的美景"),
    ("山清水秀", "shan1 qing1 shui3 xiu4", "山色青翠、水流清澈，形容风景优美"),
    ("绿水青山", "lv4 shui3 qing1 shan1", "碧绿的江水与青翠的山峦，泛指秀美自然环境"),
    ("湖光山色", "hu2 guang1 shan1 se4", "湖面波光与山峦景色交相辉映"),
    ("风和日丽", "feng1 he2 ri4 li4", "微风柔和，阳光明媚，形容天气晴好"),
    ("晴空万里", "qing2 kong1 wan4 li3", "万里长空晴朗无云"),
    ("碧空如洗", "bi4 kong1 ru2 xi3", "蓝天明净得像被水洗过一样"),
    ("繁星点点", "fan2 xing1 dian3 dian3", "夜空中无数星星闪烁微光"),
    ("月明星稀", "yue4 ming2 xing1 xi1", "月亮明亮时四周星星显得稀疏"),
    ("皓月当空", "hao4 yue4 dang1 kong1", "皎洁明亮的月亮高悬在夜空之中"),
    ("风花雪月", "feng1 hua1 xue3 yue4", "原指四季自然景物，也泛指诗情画意或浪漫情调"),
    ("冰天雪地", "bing1 tian1 xue3 di4", "满眼冰雪，形容天气极为寒冷"),
    ("银装素裹", "yin2 zhuang1 su4 guo3", "大雪覆盖大地，万物洁白如披银装"),
    ("秋高气爽", "qiu1 gao1 qi4 shuang3", "秋天晴朗高远，气候凉爽宜人"),
    ("层林尽染", "ceng2 lin2 jin4 ran3", "山间重重叠叠的树林在深秋全被染成红黄色"),
    ("硕果累累", "shuo4 guo3 lei2 lei2", "秋天大果实成串垂挂，也比喻成就丰硕"),
    ("百花齐放", "bai3 hua1 qi2 fang4", "各种花卉同时开放，比喻艺术和思想繁荣多样"),
    ("万紫千红", "wan4 zi3 qian1 hong2", "形容百花争艳、色彩缤纷的春景"),
    ("柳暗花明", "liu3 an4 hua1 ming2", "绿柳成荫繁花似锦，比喻困境中突然出现转机"),
    ("波澜壮阔", "bo1 lan2 zhuang4 kuo4", "原形容水面辽阔波涛雄壮，也比喻声势浩大"),
    ("惊涛骇浪", "jing1 tao1 hai4 lang4", "凶猛骇人的大风浪，比喻险恶环境或严峻考验"),
    ("风平浪静", "feng1 ping2 lang4 jing4", "没有风浪，水面平静，比喻平安无事"),
    ("电闪雷鸣", "dian4 shan3 lei2 ming2", "闪电划破夜空、雷声轰鸣，形容雷雨剧烈"),
    ("倾盆大雨", "qing1 pen2 da4 yu3", "雨水像从盆里倒下来一样猛烈"),
    ("和风细雨", "he2 feng1 xi4 yu3", "温和的风与细密的雨，也比喻态度温和委婉"),
    ("云淡风轻", "yun2 dan4 feng1 qing1", "微风轻拂云朵淡薄，形容天气舒朗或心境豁达"),
    ("行云流水", "xing2 yun2 liu2 shui3", "像飘浮的云和流动的水，形容诗文书画自然流畅"),
    ("高山流水", "gao1 shan1 liu2 shui3", "比喻知音难觅，也形容乐曲高妙动听"),
    ("世外桃源", "shi4 wai4 tao2 yuan2", "与世隔绝、安宁美好的理想境地"),

    # --- 61..90: 勤学、智慧与修养 ---
    ("学富五车", "xue2 fu4 wu3 che1", "形容读书极多、学识渊博"),
    ("博学多才", "bo2 xue2 duo1 cai2", "学识广博，多才多艺"),
    ("才高八斗", "cai2 gao1 ba1 dou3", "形容人的文才极高"),
    ("满腹经纶", "man3 fu4 jing1 lun2", "形容人极有学问与治国理政的才干"),
    ("融会贯通", "rong2 hui4 guan4 tong1", "把各方面知识道理融合起来透彻理解"),
    ("举一反三", "ju3 yi1 fan3 san1", "从一件事情类推知道许多同类事情"),
    ("触类旁通", "chu4 lei4 pang2 tong1", "掌握某一事物规律后能推知同类其他事物"),
    ("温故知新", "wen1 gu4 zhi1 xin1", "温习旧知识从而获得新的理解与体会"),
    ("学以致用", "xue2 yi3 zhi4 yong4", "为了实际应用而学习，把所学知识付诸实践"),
    ("集思广益", "ji2 si1 guang3 yi4", "广泛吸收众人意见以获得更大益处"),
    ("实事求是", "shi2 shi4 qiu2 shi4", "从客观实际出发探求事物真相与规律"),
    ("脚踏实地", "jiao3 ta4 shi2 di4", "做事踏实认真，一步一个脚印"),
    ("循序渐进", "xun2 xu4 jian4 jin4", "按照一定次序逐步深入提高"),
    ("持之以恒", "chi2 zhi1 yi3 heng2", "长久而有恒心地坚持下去"),
    ("锲而不舍", "qie4 er2 bu4 she3", "不停地雕刻，比喻坚持不懈、有恒心"),
    ("水滴石穿", "shui3 di1 shi2 chuan1", "水珠不断滴落能穿透石头，比喻坚持终能成功"),
    ("愚公移山", "yu2 gong1 yi2 shan1", "比喻只要有恒心毅力，再艰巨的任务也能完成"),
    ("废寝忘食", "fei4 qin3 wang4 shi2", "顾不上睡觉也忘了吃饭，形容极其专心努力"),
    ("专心致志", "zhuan1 xin1 zhi4 zhi4", "把心思全放在一件事上，聚精会神"),
    ("全神贯注", "quan2 shen2 guan4 zhu4", "全部精神高度集中"),
    ("聚精会神", "ju4 jing1 hui4 shen2", "集中全部精神与注意力"),
    ("一丝不苟", "yi1 si1 bu4 gou3", "连最细微的地方也不马虎，形容办事极为认真"),
    ("精雕细琢", "jing1 diao1 xi4 zhuo2", "精心细致地雕刻打磨，比喻做事极尽用心"),
    ("炉火纯青", "lu2 huo3 chun2 qing1", "比喻学问、技术或功夫达到纯熟完美的境地"),
    ("游刃有余", "you2 ren4 you3 yu2", "形容技艺娴熟、经验丰富，解决问题轻松自如"),
    ("得心应手", "de2 xin1 ying4 shou3", "心里怎么想手里就能怎么做，形容技艺纯熟"),
    ("运筹帷幄", "yun4 chou2 wei2 wo4", "在军帐中谋划策略，比喻善于统筹全局"),
    ("深谋远虑", "shen1 mou2 yuan3 lv4", "计划周密且眼光长远"),
    ("高瞻远瞩", "gao1 zhan1 yuan3 zhu3", "站得高看得远，形容目光远大"),
    ("洞若观火", "dong4 ruo4 guan1 huo3", "像看火光一样清楚，形容洞察透彻"),

    # --- 91..120: 寓言、历史与典故 ---
    ("画龙点睛", "hua4 long2 dian3 jing1", "在关键处点明要旨使全文或作品顿时生动传神"),
    ("画蛇添足", "hua4 she2 tian1 zu2", "画好蛇再添上脚，比喻多此一举反而不合适"),
    ("守株待兔", "shou3 zhu1 dai4 tu4", "守在树桩旁等兔子撞来，比喻死守侥幸不知变通"),
    ("刻舟求剑", "ke4 zhou1 qiu2 jian4", "在船舷刻记号找落水宝剑，比喻拘泥成法不知变通"),
    ("掩耳盗铃", "yan3 er3 dao4 ling2", "捂住自己耳朵偷铃铛，比喻自己欺骗自己"),
    ("亡羊补牢", "wang2 yang2 bu3 lao2", "丢了羊再修补羊圈，比喻出了错及时补救还不晚"),
    ("塞翁失马", "sai4 weng1 shi1 ma3", "比喻一时失利或祸患未必不是好事的开端"),
    ("狐假虎威", "hu2 jia3 hu3 wei1", "狐狸借老虎威势吓唬百兽，比喻仗势欺人"),
    ("井底之蛙", "jing3 di3 zhi1 wa1", "井底青蛙只能看见井口大天，比喻见识狭隘"),
    ("对牛弹琴", "dui4 niu2 tan2 qin2", "对不懂道理的人讲深奥道理，也比喻白费口舌"),
    ("叶公好龙", "ye4 gong1 hao4 long2", "口头上喜欢某事物，真面对时却害怕"),
    ("滥竽充数", "lan4 yu2 chong1 shu4", "不会吹竽混在乐队里充数，比喻无真才实学冒充内行"),
    ("自相矛盾", "zi4 xiang1 mao2 dun4", "言行前后抵触，不能自圆其说"),
    ("杞人忧天", "qi3 ren2 you1 tian1", "担心天会塌下来，比喻毫无必要的忧虑"),
    ("杯弓蛇影", "bei1 gong1 she2 ying3", "把酒杯中弓影误当成蛇，比喻疑神疑鬼自相惊扰"),
    ("拔苗助长", "ba2 miao2 zhu4 zhang3", "把秧苗拔高盼其快长，比喻违反规律急于求成"),
    ("南辕北辙", "nan2 yuan2 bei3 zhe2", "想往南走却驾车向北，比喻行动与目的正好相反"),
    ("买椟还珠", "mai3 du2 huan2 zhu1", "买了锦盒却把明珠还给卖家，比喻取舍不当舍本逐末"),
    ("盲人摸象", "mang2 ren2 mo1 xiang4", "以局部特征代替整体，比喻看问题以偏概全"),
    ("精卫填海", "jing1 wei4 tian2 hai3", "精卫鸟衔木石填东海，比喻意志坚决不畏艰难"),
    ("夸父逐日", "kua1 fu4 zhu2 ri4", "夸父追赶太阳，比喻决心宏大不屈不挠"),
    ("卧薪尝胆", "wo4 xin1 chang2 dan3", "刻苦自励、发愤图强以雪前耻"),
    ("破釜沉舟", "po4 fu3 chen2 zhou1", "砸锅沉船断绝退路，表示下定决心一决胜负"),
    ("背水一战", "bei4 shui3 yi1 zhan4", "背靠大河决战，比喻处于绝境唯有拼死争胜"),
    ("草船借箭", "cao3 chuan2 jie4 jian4", "凭借智谋巧借敌方资源化险为夷"),
    ("三顾茅庐", "san1 gu4 mao2 lu2", "刘备三次拜访诸葛亮，比喻真心诚意延请贤才"),
    ("完璧归赵", "wan2 bi4 gui1 zhao4", "把和氏璧完好带回赵国，比喻原物完整归还"),
    ("负荆请罪", "fu4 jing1 qing3 zui4", "背着荆条上门认错，表示诚恳赔礼道歉"),
    ("纸上谈兵", "zhi3 shang4 tan2 bing1", "只在纸面空谈兵法，比喻脱离实际空发议论"),
    ("指鹿为马", "zhi3 lu4 wei2 ma3", "故意把鹿说成马，比喻颠倒黑白混淆是非"),

    # --- 121..150: 情谊、品格与处世 ---
    ("雪中送炭", "xue3 zhong1 song4 tan4", "大雪天送去取暖木炭，比喻在他人最困难时及时相助"),
    ("锦上添花", "jin3 shang4 tian1 hua1", "在锦缎上再绣花，比喻好上加好美上添美"),
    ("患难与共", "huan4 nan4 yu3 gong4", "共同承受艰难困苦，形容情谊深厚"),
    ("同舟共济", "tong2 zhou1 gong4 ji4", "同乘一船共渡险河，比喻团结一心共克时艰"),
    ("志同道合", "zhi4 tong2 dao4 he2", "志向相同、道路一致，彼此十分投契"),
    ("心有灵犀", "xin1 you3 ling2 xi1", "彼此心意相通，无需多言就能默契领会"),
    ("惺惺相惜", "xing1 xing1 xiang1 xi1", "才华志趣相投的人彼此欣赏爱惜"),
    ("情同手足", "qing2 tong2 shou3 zu2", "情谊如同亲兄弟一般深厚"),
    ("肝胆相照", "gan1 dan3 xiang1 zhao4", "彼此以真心相待，坦诚无私"),
    ("海誓山盟", "hai3 shi4 shan1 meng2", "指山海为誓，形容爱情或誓言坚定不移"),
    ("白头偕老", "bai2 tou2 xie2 lao3", "夫妻恩爱相伴直到白发苍苍"),
    ("相濡以沫", "xiang1 ru2 yi3 mo4", "困境中彼此用微薄力量互相扶持"),
    ("相得益彰", "xiang1 de2 yi4 zhang1", "两者互相配合使各自优点更加显明"),
    ("推心置腹", "tui1 xin1 zhi4 fu4", "把赤诚之心交给对方，形容待人极其真诚"),
    ("诚心诚意", "cheng2 xin1 cheng2 yi4", "形容心意十分真诚恳切"),
    ("光明磊落", "guang1 ming2 lei3 luo4", "胸怀坦荡正大，行为光明无私"),
    ("顶天立地", "ding3 tian1 li4 di4", "头顶青天脚踏大地，形容气概雄伟堂堂正正"),
    ("德高望重", "de2 gao1 wang4 zhong4", "品德高尚、声望崇高，深受众人敬重"),
    ("平易近人", "ping2 yi4 jin4 ren2", "态度温和谦逊，容易让人亲近"),
    ("宽宏大量", "kuan1 hong2 da4 liang4", "心胸宽广、气度宏大，能包容他人"),
    ("虚怀若谷", "xu1 huai2 ruo4 gu3", "胸怀像山谷一样深广，形容极其谦虚"),
    ("谦谦君子", "qian1 qian1 jun1 zi3", "谦虚有礼、品行端正的君子"),
    ("礼尚往来", "li3 shang4 wang3 lai2", "礼节讲究有来有往，互相尊重"),
    ("知恩图报", "zhi1 en1 tu2 bao4", "铭记别人的恩惠并设法回报"),
    ("饮水思源", "yin3 shui3 si1 yuan2", "喝水时想起水源，比喻不忘本源与恩情"),
    ("冰清玉洁", "bing1 qing1 yu4 jie2", "像冰一样清澈、玉一样洁白，形容品行高洁"),
    ("两袖清风", "liang3 xiu4 qing1 feng1", "形容做官清廉，不贪不占"),
    ("刚正不阿", "gang1 zheng4 bu4 e1", "刚强正直，绝不阿谀奉承"),
    ("舍己为人", "she3 ji3 wei4 ren2", "宁可牺牲个人利益也要成全帮助别人"),
    ("大公无私", "da4 gong1 wu2 si1", "一心为公，毫无私心"),

    # --- 151..180: 心境、神态与表达 ---
    ("喜笑颜开", "xi3 xiao4 yan2 kai1", "心里高兴，脸上笑开了花"),
    ("眉开眼笑", "mei2 kai1 yan3 xiao4", "眉头舒展眼含笑意，形容十分开心"),
    ("兴高采烈", "xing4 gao1 cai3 lie4", "兴致高昂、神采飞扬"),
    ("欢天喜地", "huan1 tian1 xi3 di4", "形容极其高兴欢乐的场面或心情"),
    ("心旷神怡", "xin1 kuang4 shen2 yi2", "心境开阔，精神舒畅愉悦"),
    ("怡然自得", "yi2 ran2 zi4 de2", "安适愉快、悠然满足的样子"),
    ("泰然自若", "tai4 ran2 zi4 ruo4", "遇到紧急或重大情况仍镇定沉着如常"),
    ("从容不迫", "cong2 rong2 bu4 po4", "遇事镇静舒缓、不慌不忙"),
    ("处变不惊", "chu3 bian4 bu4 jing1", "面对突发变故保持镇定不惊慌"),
    ("淡定自若", "dan4 ding4 zi4 ruo4", "神情镇静从容，不慌乱"),
    ("心平气和", "xin1 ping2 qi4 he2", "心情平静、态度温和，不急躁"),
    ("神采奕奕", "shen2 cai3 yi4 yi4", "形容精力充沛、容光焕发"),
    ("精神抖擞", "jing1 shen2 dou3 sou3", "形容精神振奋饱满"),
    ("容光焕发", "rong2 guang1 huan4 fa1", "脸上焕发光彩，形容健康充满活力"),
    ("炯炯有神", "jiong3 jiong3 you3 shen2", "形容眼睛明亮有神采"),
    ("栩栩如生", "xu3 xu3 ru2 sheng1", "形容艺术形象逼真生动宛如活物"),
    ("惟妙惟肖", "wei2 miao4 wei2 xiao4", "描写或模仿得极其逼真传神"),
    ("妙笔生花", "miao4 bi3 sheng1 hua1", "比喻杰出绝妙的写作才能"),
    ("出口成章", "chu1 kou3 cheng2 zhang1", "话一出口就成美妙文章，形容文思敏捷"),
    ("口若悬河", "kou3 ruo4 xuan2 he2", "说话像瀑布倾泻般滔滔不绝"),
    ("娓娓道来", "wei3 wei3 dao4 lai2", "温和从容、生动动听地连续讲述"),
    ("语重心长", "yu3 zhong4 xin1 chang2", "话语恳切深刻，充满深切关怀"),
    ("一针见血", "yi1 zhen1 jian4 xue4", "比喻评论尖锐简练，一下子点中要害"),
    ("言简意赅", "yan2 jian3 yi4 gai1", "言语简练而意思完备深刻"),
    ("字字珠玑", "zi4 zi4 zhu1 ji1", "每个字都像珍珠般珍贵，形容诗文精妙"),
    ("引人入胜", "yin3 ren2 ru4 sheng4", "景色或文艺作品迷人，使人沉醉其中"),
    ("回味无穷", "hui2 wei4 wu2 qiong2", "事后反复体会仍觉意味深长"),
    ("拍案叫绝", "pai1 an4 jiao4 jue2", "拍着桌子连声称赞绝妙"),
    ("叹为观止", "tan4 wei2 guan1 zhi3", "赞美所见事物美好至极无以复加"),
    ("豁然开朗", "huo4 ran2 kai1 lang3", "由狭窄幽暗骤然变得开阔明亮，也指思路顿悟"),

    # --- 181..210: 机缘、谋略与变化 ---
    ("峰回路转", "feng1 hui2 lu4 zhuan3", "山势回环道路转折，比喻困境迎来新转机"),
    ("绝处逢生", "jue2 chu4 feng2 sheng1", "在毫无生路的绝境中意外找到出路"),
    ("转危为安", "zhuan3 wei1 wei2 an1", "由危险境地转化为安全局面"),
    ("化险为夷", "hua4 xian3 wei2 yi2", "把险境化解为平安顺遂"),
    ("迎刃而解", "ying2 ren4 er2 jie3", "关键问题解决后其余问题随之顺利解决"),
    ("水落石出", "shui3 luo4 shi2 chu1", "水位下降石头显露，比喻事情真相彻底大白"),
    ("真相大白", "zhen1 xiang4 da4 bai2", "事实真相全部清楚地显露出来"),
    ("一目了然", "yi1 mu4 liao3 ran2", "看一眼就完全清楚明白"),
    ("一举两得", "yi1 ju3 liang3 de2", "做一件事同时获得两方面收获"),
    ("一箭双雕", "yi1 jian4 shuang1 diao1", "一箭射落两只雕，比喻一举达成两个目标"),
    ("事半功倍", "shi4 ban4 gong1 bei4", "花一半力气却取得双倍成效"),
    ("如鱼得水", "ru2 yu2 de2 shui3", "像鱼回到水里，比喻得到合拍的环境或知己"),
    ("如虎添翼", "ru2 hu3 tian1 yi4", "像老虎长出翅膀，比喻强者再添助力更加强大"),
    ("锦囊妙计", "jin3 nang2 miao4 ji4", "比喻事先准备好的绝妙计策"),
    ("奇思妙想", "qi2 si1 miao4 xiang3", "新奇巧妙的构思与想法"),
    ("别出心裁", "bie2 chu1 xin1 cai2", "构思设计独具一格，与众不同"),
    ("独具匠心", "du2 ju4 jiang4 xin1", "在艺术或工艺上具有独特巧妙的心思"),
    ("巧夺天工", "qiao3 duo2 tian1 gong1", "人工精巧胜过天然造化"),
    ("推陈出新", "tui1 chen2 chu1 xin1", "去除陈旧糟粕，创造崭新事物"),
    ("日新月异", "ri4 xin1 yue4 yi4", "每天每月都有新变化，形容发展极为迅速"),
    ("千变万化", "qian1 bian4 wan4 hua4", "形容变化极多、难以尽数"),
    ("瞬息万变", "shun4 xi1 wan4 bian4", "极短时间内发生无数变化"),
    ("沧海桑田", "cang1 hai3 sang1 tian2", "大海变桑田，比喻世事变迁巨大"),
    ("物换星移", "wu4 huan4 xing1 yi2", "景物更替星辰移位，形容时光流逝世事变迁"),
    ("卷土重来", "juan3 tu3 chong2 lai2", "失败后重整旗鼓再次崛起"),
    ("东山再起", "dong1 shan1 zai4 qi3", "隐退或失势之后重新出山振作"),
    ("未雨绸缪", "wei4 yu3 chou2 mou2", "趁天未下雨先修补房屋，比喻提前做好准备"),
    ("防微杜渐", "fang2 wei1 du4 jian4", "在错误或隐患初露苗头时就及时制止"),
    ("居安思危", "ju1 an1 si1 wei1", "身处安稳环境时仍不忘警惕潜在危险"),
    ("审时度势", "shen3 shi2 duo2 shi4", "仔细观察分析时局与发展趋势"),

    # --- 211..240: 日常高频、数字与生活 ---
    ("一心一意", "yi1 xin1 yi1 yi4", "心思专一，毫无二心"),
    ("三心二意", "san1 xin1 er4 yi4", "意志不坚定，犹豫不定不专心"),
    ("四面八方", "si4 mian4 ba1 fang1", "泛指周围各个方向与各地"),
    ("五湖四海", "wu3 hu2 si4 hai3", "泛指全国各地或四面八方"),
    ("五颜六色", "wu3 yan2 liu4 se4", "形容色彩繁多缤纷"),
    ("五光十色", "wu3 guang1 shi2 se4", "形容色泽鲜艳绚丽、花样繁多"),
    ("七嘴八舌", "qi1 zui3 ba1 she2", "形容许多人争着说话、议论纷纷"),
    ("七上八下", "qi1 shang4 ba1 xia4", "形容心里慌乱忐忑不安"),
    ("九牛一毛", "jiu3 niu2 yi1 mao2", "九头牛身上的一根毛，比喻极其微不足道"),
    ("十全十美", "shi2 quan2 shi2 mei3", "各方面都非常完美，毫无缺陷"),
    ("百发百中", "bai3 fa1 bai3 zhong4", "每次射击都命中目标，也比喻料事极准"),
    ("千方百计", "qian1 fang1 bai3 ji4", "想尽一切办法与计谋"),
    ("千载难逢", "qian1 zai3 nan2 feng2", "一千年也难遇到一次，形容机会极为宝贵"),
    ("万众一心", "wan4 zhong4 yi1 xin1", "千万人团结成一条心"),
    ("数一数二", "shu3 yi1 shu3 er4", "不算第一也算第二，形容极为出众"),
    ("独一无二", "du2 yi1 wu2 er4", "没有相同的或可相比的，世间唯一"),
    ("举世闻名", "ju3 shi4 wen2 ming2", "全世界都知道其名声"),
    ("家喻户晓", "jia1 yu4 hu4 xiao3", "家家户户都知道，形容流传极广"),
    ("人山人海", "ren2 shan1 ren2 hai3", "形容人群聚集极多，声势浩大"),
    ("车水马龙", "che1 shui3 ma3 long2", "车像流水马像游龙，形容街市繁华热闹"),
    ("张灯结彩", "zhang1 deng1 jie2 cai3", "挂起花灯系上彩绸，形容节庆喜气洋洋"),
    ("载歌载舞", "zai4 ge1 zai4 wu3", "边唱歌边跳舞，形容欢庆尽兴"),
    ("津津有味", "jin1 jin1 you3 wei4", "形容吃得很有滋味或听看极有兴趣"),
    ("乐此不疲", "le4 ci3 bu4 pi2", "特别喜爱某事而不知疲倦"),
    ("爱不释手", "ai4 bu4 shi4 shou3", "喜爱得舍不得放手"),
    ("流连忘返", "liu2 lian2 wang4 fan3", "沉醉美景或乐事中舍不得离去"),
    ("如梦初醒", "ru2 meng4 chu1 xing3", "好像刚从梦中醒来，比喻猛然醒悟"),
    ("恍然大悟", "huang3 ran2 da4 wu4", "一下子彻底明白过来"),
    ("茅塞顿开", "mao2 se4 dun4 kai1", "原本闭塞的思路忽然畅通开窍"),
    ("天伦之乐", "tian1 lun2 zhi1 le4", "家人团聚相处的温暖快乐"),
)


def _build_idiom_dictionary() -> tuple[tuple[IdiomEntry, ...], dict[str, IdiomEntry]]:
    entries: list[IdiomEntry] = []
    by_text: dict[str, IdiomEntry] = {}
    for idiom, py_str, meaning in _RAW_IDIOM_BANK:
        if len(idiom) != 4 or not all(_is_cjk_char(ch) for ch in idiom):
            raise ValueError(f"Invalid idiom text: {idiom!r}")
        if idiom in by_text:
            raise ValueError(f"Duplicate idiom in bank: {idiom!r}")
        parts = py_str.split()
        if len(parts) != 4:
            raise ValueError(f"Idiom {idiom!r} must have 4 pinyin syllables, got {parts!r}")
        chars: list[CharPhonetic] = []
        for ch, raw_py in zip(idiom, parts):
            ini, fin, tone, disp = parse_pinyin_syllable(raw_py)
            chars.append(CharPhonetic(char=ch, initial=ini, final=fin, tone=tone, pinyin=disp))
        entry = IdiomEntry(
            idiom=idiom,
            chars=(chars[0], chars[1], chars[2], chars[3]),
            meaning=meaning,
        )
        entries.append(entry)
        by_text[idiom] = entry
    return tuple(entries), by_text


IDIOM_BANK: tuple[IdiomEntry, ...]
IDIOM_MAP: dict[str, IdiomEntry]
IDIOM_BANK, IDIOM_MAP = _build_idiom_dictionary()


# Extra common single-character pinyin fallback table so players can also type
# valid 4-CJK-char idioms beyond the curated 240-idiom core bank.
_EXTRA_CHAR_PINYIN: dict[str, str] = {
    "二": "er4", "六": "liu4", "零": "ling2", "亿": "yi4", "双": "shuang1",
    "东": "dong1", "西": "xi1", "中": "zhong1", "左": "zuo3", "右": "you4",
    "上": "shang4", "下": "xia4", "内": "nei4", "外": "wai4", "里": "li3",
    "天": "tian1", "地": "di4", "日": "ri4", "月": "yue4", "星": "xing1",
    "辰": "chen2", "阳": "yang2", "光": "guang1", "明": "ming2", "暗": "an4",
    "云": "yun2", "雾": "wu4", "霜": "shuang1", "露": "lu4", "虹": "hong2",
    "霞": "xia2", "夏": "xia4", "冬": "dong1", "年": "nian2", "岁": "sui4",
    "时": "shi2", "分": "fen1", "秒": "miao3", "早": "zao3", "晚": "wan3",
    "夜": "ye4", "昼": "zhou4", "今": "jin1", "古": "gu3", "昔": "xi1",
    "红": "hong2", "橙": "cheng2", "黄": "huang2", "青": "qing1", "蓝": "lan2",
    "黑": "hei1", "灰": "hui1", "金": "jin1", "铜": "tong2", "铁": "tie3",
    "木": "mu4", "火": "huo3", "河": "he2", "江": "jiang1", "溪": "xi1",
    "泉": "quan2", "池": "chi2", "塘": "tang2", "川": "chuan1", "谷": "gu3",
    "崖": "ya2", "岭": "ling3", "岛": "dao3", "岸": "an4", "滩": "tan1",
    "树": "shu4", "枝": "zhi1", "叶": "ye4", "根": "gen1", "芽": "ya2",
    "果": "guo3", "苗": "miao2", "禾": "he2", "稻": "dao4", "麦": "mai4",
    "竹": "zhu2", "梅": "mei2", "兰": "lan2", "菊": "ju2", "松": "song1",
    "柏": "bai3", "荷": "he2", "莲": "lian2", "桂": "gui4", "樱": "ying1",
    "猫": "mao1", "狗": "gou3", "犬": "quan3", "猪": "zhu1", "鸡": "ji1",
    "鸭": "ya1", "鹅": "e2", "燕": "yan4", "鹰": "ying1", "凤": "feng4",
    "凰": "huang2", "狼": "lang2", "熊": "xiong2", "狮": "shi1", "猴": "hou2",
    "猿": "yuan2", "龟": "gui1", "蝉": "chan2", "蜂": "feng1", "蝶": "die2",
    "蚁": "yi3", "虫": "chong2", "虾": "xia1", "蟹": "xie4", "鲸": "jing1",
    "头": "tou2", "发": "fa4", "眼": "yan3", "耳": "er3", "鼻": "bi2",
    "嘴": "zui3", "牙": "ya2", "齿": "chi3", "颈": "jing3", "肩": "jian1",
    "胸": "xiong1", "腰": "yao1", "背": "bei4", "臂": "bi4", "掌": "zhang3",
    "指": "zhi3", "腿": "tui3", "膝": "xi1", "骨": "gu3", "肉": "rou4",
    "皮": "pi2", "毛": "mao2", "泪": "lei4", "汗": "han4", "气": "qi4",
    "父": "fu4", "母": "mu3", "兄": "xiong1", "弟": "di4", "姐": "jie3",
    "妹": "mei4", "子": "zi3", "女": "nv3", "男": "nan2", "老": "lao3",
    "少": "shao4", "幼": "you4", "友": "you3", "朋": "peng2", "师": "shi1",
    "徒": "tu2", "宾": "bin1", "客": "ke4", "主": "zhu3", "王": "wang2",
    "皇": "huang2", "帝": "di4", "将": "jiang4", "兵": "bing1", "士": "shi4",
    "农": "nong2", "工": "gong1", "商": "shang1", "医": "yi1", "仙": "xian1",
    "神": "shen2", "鬼": "gui3", "魔": "mo2", "佛": "fo2", "圣": "sheng4",
    "贤": "xian2", "豪": "hao2", "杰": "jie2", "英": "ying1", "雄": "xiong2",
    "看": "kan4", "见": "jian4", "听": "ting1", "闻": "wen2", "说": "shuo1",
    "讲": "jiang3", "谈": "tan2", "论": "lun4", "问": "wen4", "答": "da2",
    "读": "du2", "写": "xie3", "书": "shu1", "诗": "shi1", "词": "ci2",
    "歌": "ge1", "曲": "qu3", "舞": "wu3", "唱": "chang4", "奏": "zou4",
    "琴": "qin2", "棋": "qi2", "印": "yin4", "茶": "cha2", "酒": "jiu3",
    "饭": "fan4", "菜": "cai4", "汤": "tang1", "甜": "tian2", "苦": "ku3",
    "酸": "suan1", "辣": "la4", "咸": "xian2", "香": "xiang1", "臭": "chou4",
    "走": "zou3", "跑": "pao3", "跳": "tiao4", "飞": "fei1", "游": "you2",
    "爬": "pa2", "站": "zhan4", "坐": "zuo4", "躺": "tang3", "睡": "shui4",
    "醒": "xing3", "梦": "meng4", "笑": "xiao4", "哭": "ku1", "怒": "nu4",
    "哀": "ai1", "乐": "le4", "喜": "xi3", "悲": "bei1", "愁": "chou2",
    "惊": "jing1", "怕": "pa4", "恐": "kong3", "慌": "huang1", "忙": "mang2",
    "闲": "xian2", "静": "jing4", "动": "dong4", "快": "kuai4", "慢": "man4",
    "急": "ji2", "缓": "huan3", "轻": "qing1", "重": "zhong4", "长": "chang2",
    "短": "duan3", "高": "gao1", "低": "di1", "远": "yuan3", "近": "jin4",
    "深": "shen1", "浅": "qian3", "宽": "kuan1", "窄": "zhai3", "厚": "hou4",
    "薄": "bao2", "粗": "cu1", "细": "xi4", "大": "da4", "小": "xiao3",
    "多": "duo1", "强": "qiang2", "弱": "ruo4", "胜": "sheng4", "败": "bai4",
    "真": "zhen1", "假": "jia3", "善": "shan4", "恶": "e4", "美": "mei3",
    "丑": "chou3", "好": "hao3", "坏": "huai4", "新": "xin1", "旧": "jiu4",
    "正": "zheng4", "邪": "xie2", "直": "zhi2", "弯": "wan1", "圆": "yuan2",
    "方": "fang1", "尖": "jian1", "平": "ping2", "稳": "wen3", "乱": "luan4",
    "治": "zhi4", "安": "an1", "危": "wei1", "生": "sheng1", "死": "si3",
    "存": "cun2", "亡": "wang2", "兴": "xing1", "衰": "shuai1", "荣": "rong2",
    "枯": "ku1", "盛": "sheng4", "虚": "xu1", "实": "shi2", "空": "kong1",
    "满": "man3", "盈": "ying2", "缺": "que1", "全": "quan2", "半": "ban4",
    "整": "zheng3", "碎": "sui4", "合": "he2", "离": "li2", "聚": "ju4",
    "散": "san4", "来": "lai2", "去": "qu4", "进": "jin4", "退": "tui4",
    "升": "sheng1", "降": "jiang4", "起": "qi3", "落": "luo4", "开": "kai1",
    "关": "guan1", "闭": "bi4", "启": "qi3", "始": "shi3", "终": "zhong1",
    "首": "shou3", "尾": "wei3", "先": "xian1", "后": "hou4", "前": "qian2",
    "门": "men2", "窗": "chuang1", "屋": "wu1", "房": "fang2", "院": "yuan4",
    "楼": "lou2", "阁": "ge2", "亭": "ting2", "台": "tai2", "桥": "qiao2",
    "路": "lu4", "街": "jie1", "道": "dao4", "城": "cheng2", "乡": "xiang1",
    "村": "cun1", "镇": "zhen4", "国": "guo2", "家": "jia1", "邦": "bang1",
    "舟": "zhou1", "船": "chuan2", "车": "che1", "轿": "jiao4", "帆": "fan1",
    "灯": "deng1", "烛": "zhu2", "镜": "jing4", "钟": "zhong1", "鼓": "gu3",
    "刀": "dao1", "枪": "qiang1", "剑": "jian4", "戟": "ji3", "弓": "gong1",
    "箭": "jian4", "盾": "dun4", "甲": "jia3", "袍": "pao2", "衣": "yi1",
    "衫": "shan1", "帽": "mao4", "鞋": "xie2", "带": "dai4", "丝": "si1",
    "绸": "chou2", "锦": "jin3", "绣": "xiu4", "布": "bu4", "纸": "zhi3",
    "笔": "bi3", "墨": "mo4", "砚": "yan4", "盘": "pan2", "碗": "wan3",
    "杯": "bei1", "壶": "hu2", "瓶": "ping2", "盒": "he2", "箱": "xiang1",
    "囊": "nang2", "袋": "dai4", "锁": "suo3", "钥": "yao4", "匙": "chi2",
    "珠": "zhu1", "宝": "bao3", "玉": "yu4", "翠": "cui4", "琥": "hu3",
    "珀": "po4", "钻": "zuan4", "石": "shi2", "沙": "sha1", "尘": "chen2",
    "土": "tu3", "泥": "ni2", "冰": "bing1", "雪": "xue3", "雨": "yu3",
    "雷": "lei2", "电": "dian4", "风": "feng1", "烟": "yan1", "炭": "tan4",
    "油": "you2", "盐": "yan2", "米": "mi3", "豆": "dou4", "粥": "zhou1",
    "面": "mian4", "饼": "bing3", "糕": "gao1", "糖": "tang2", "蜜": "mi4",
    "想": "xiang3", "思": "si1", "念": "nian4", "忆": "yi4", "忘": "wang4",
    "记": "ji4", "知": "zhi1", "懂": "dong3", "悟": "wu4", "觉": "jue2",
    "信": "xin4", "疑": "yi2", "猜": "cai1", "测": "ce4", "算": "suan4",
    "计": "ji4", "谋": "mou2", "策": "ce4", "略": "lve4", "智": "zhi4",
    "慧": "hui4", "巧": "qiao3", "拙": "zhuo1", "愚": "yu2", "笨": "ben4",
    "勤": "qin2", "懒": "lan3", "俭": "jian3", "奢": "she1", "富": "fu4",
    "贫": "pin2", "穷": "qiong2", "贵": "gui4", "贱": "jian4", "辱": "ru3",
    "福": "fu2", "祸": "huo4", "吉": "ji2", "凶": "xiong1", "祥": "xiang2",
    "瑞": "rui4", "庆": "qing4", "贺": "he4", "祝": "zhu4", "愿": "yuan4",
    "望": "wang4", "盼": "pan4", "期": "qi1", "待": "dai4", "寻": "xun2",
    "找": "zhao3", "觅": "mi4", "求": "qiu2", "索": "suo3", "取": "qu3",
    "舍": "she3", "得": "de2", "失": "shi1", "赢": "ying2", "输": "shu1",
    "成": "cheng2", "就": "jiu4", "立": "li4", "建": "jian4", "造": "zao4",
    "创": "chuang4", "修": "xiu1", "补": "bu3", "改": "gai3", "变": "bian4",
    "化": "hua4", "转": "zhuan3", "移": "yi2", "换": "huan4", "替": "ti4",
    "代": "dai4", "承": "cheng2", "继": "ji4", "续": "xu4", "传": "chuan2",
    "递": "di4", "送": "song4", "迎": "ying2", "接": "jie1", "连": "lian2",
    "断": "duan4", "破": "po4", "裂": "lie4", "燃": "ran2", "烧": "shao1",
    "照": "zhao4", "耀": "yao4", "闪": "shan3", "烁": "shuo4", "映": "ying4",
    "辉": "hui1", "煌": "huang2", "灿": "can4", "烂": "lan4", "炫": "xuan4",
    "丽": "li4", "雅": "ya3", "致": "zhi4", "优": "you1", "良": "liang2",
    "佳": "jia1", "妙": "miao4", "绝": "jue2", "奇": "qi2", "特": "te4",
    "异": "yi4", "凡": "fan2", "庸": "yong1", "俗": "su2", "常": "chang2",
    "恒": "heng2", "久": "jiu3", "永": "yong3", "暂": "zan4", "瞬": "shun4",
    "刹": "cha4", "须": "xu1", "臾": "yu2", "打": "da3", "拍": "pai1",
    "敲": "qiao1", "击": "ji1", "推": "tui1", "拉": "la1", "拔": "ba2",
    "提": "ti2", "举": "ju3", "抱": "bao4", "握": "wo4", "抓": "zhua1",
    "拿": "na2", "放": "fang4", "置": "zhi4", "摆": "bai3", "挂": "gua4",
    "悬": "xuan2", "垂": "chui2", "抛": "pao1", "扔": "reng1", "投": "tou2",
    "射": "she4", "追": "zhui1", "赶": "gan3", "逃": "tao2", "避": "bi4",
    "躲": "duo3", "藏": "cang2", "隐": "yin3", "现": "xian4", "显": "xian3",
    "展": "zhan3", "收": "shou1", "敛": "lian3", "纵": "zong4", "控": "kong4",
    "制": "zhi4", "驾": "jia4", "驭": "yu4", "乘": "cheng2", "骑": "qi2",
    "载": "zai4", "运": "yun4", "搬": "ban1", "扛": "kang2", "挑": "tiao1",
    "担": "dan1", "负": "fu4", "我": "wo3", "你": "ni3", "他": "ta1",
    "她": "ta1", "它": "ta1", "谁": "shei2", "何": "he2", "哪": "na3",
    "怎": "zen3", "的": "di4", "之": "zhi1", "乎": "hu1", "者": "zhe3",
    "也": "ye3", "而": "er2", "且": "qie3", "但": "dan4", "却": "que4",
    "虽": "sui1", "然": "ran2", "若": "ruo4", "如": "ru2", "似": "si4",
    "犹": "you2", "以": "yi3", "于": "yu2", "与": "yu3", "和": "he2",
    "同": "tong2", "共": "gong4", "并": "bing4", "皆": "jie1", "俱": "ju4",
    "均": "jun1", "都": "dou1", "尽": "jin4", "极": "ji2", "最": "zui4",
    "更": "geng4", "愈": "yu4", "越": "yue4", "渐": "jian4", "颇": "po1",
    "甚": "shen4", "太": "tai4", "很": "hen3", "微": "wei1", "稍": "shao1",
    "仅": "jin3", "只": "zhi3", "唯": "wei2", "独": "du2", "每": "mei3",
    "各": "ge4", "诸": "zhu1", "众": "zhong4", "群": "qun2", "无": "wu2",
    "非": "fei1", "未": "wei4", "莫": "mo4", "勿": "wu4", "毋": "wu2",
    "休": "xiu1", "别": "bie2", "可": "ke3", "能": "neng2", "会": "hui4",
    "要": "yao4", "应": "ying1", "当": "dang1", "必": "bi4", "定": "ding4",
    "肯": "ken3", "敢": "gan3", "欣": "xin1", "慰": "wei4", "悠": "you1",
}


def _build_char_pinyin_table() -> dict[str, CharPhonetic]:
    table: dict[str, CharPhonetic] = {}
    # Populate from curated idioms first so idiom-canonical readings take precedence
    for entry in IDIOM_BANK:
        for cp in entry.chars:
            table.setdefault(cp.char, cp)
    for ch, raw_py in _EXTRA_CHAR_PINYIN.items():
        if ch not in table:
            ini, fin, tone, disp = parse_pinyin_syllable(raw_py)
            table[ch] = CharPhonetic(char=ch, initial=ini, final=fin, tone=tone, pinyin=disp)
    return table


CHAR_PINYIN_TABLE: dict[str, CharPhonetic] = _build_char_pinyin_table()


def _score_multiset_dimension(
    guess_vals: tuple[Any, Any, Any, Any],
    target_vals: tuple[Any, Any, Any, Any],
) -> tuple[MatchState, MatchState, MatchState, MatchState]:
    """Standard two-pass Wordle/Handle multiset evaluation for 4 slots."""
    result: list[MatchState] = ["absent", "absent", "absent", "absent"]
    remaining: Counter[Any] = Counter()
    for i in range(4):
        if guess_vals[i] == target_vals[i]:
            result[i] = "exact"
        else:
            remaining[target_vals[i]] += 1
    for i in range(4):
        if result[i] != "exact":
            val = guess_vals[i]
            if remaining[val] > 0:
                result[i] = "present"
                remaining[val] -= 1
    return (result[0], result[1], result[2], result[3])


def evaluate_handle_guess(
    guess_chars: tuple[CharPhonetic, CharPhonetic, CharPhonetic, CharPhonetic],
    target_chars: tuple[CharPhonetic, CharPhonetic, CharPhonetic, CharPhonetic],
) -> tuple[dict[str, Any], ...]:
    """Compute exact 4-dimensional Handle feedback for a 4-character guess.

    Returns a tuple of 4 dicts, each containing:
    ``char``, ``pinyin``, ``initial``, ``final``, ``tone``,
    ``char_state``, ``initial_state``, ``final_state``, ``tone_state``.
    """
    char_states = _score_multiset_dimension(
        (guess_chars[0].char, guess_chars[1].char, guess_chars[2].char, guess_chars[3].char),
        (target_chars[0].char, target_chars[1].char, target_chars[2].char, target_chars[3].char),
    )
    init_states = _score_multiset_dimension(
        (guess_chars[0].initial, guess_chars[1].initial, guess_chars[2].initial, guess_chars[3].initial),
        (target_chars[0].initial, target_chars[1].initial, target_chars[2].initial, target_chars[3].initial),
    )
    final_states = _score_multiset_dimension(
        (guess_chars[0].final, guess_chars[1].final, guess_chars[2].final, guess_chars[3].final),
        (target_chars[0].final, target_chars[1].final, target_chars[2].final, target_chars[3].final),
    )
    tone_states = _score_multiset_dimension(
        (guess_chars[0].tone, guess_chars[1].tone, guess_chars[2].tone, guess_chars[3].tone),
        (target_chars[0].tone, target_chars[1].tone, target_chars[2].tone, target_chars[3].tone),
    )

    slots: list[dict[str, Any]] = []
    for i in range(4):
        g = guess_chars[i]
        slots.append(
            {
                "char": g.char,
                "pinyin": g.pinyin,
                "initial": g.initial,
                "final": g.final,
                "tone": g.tone,
                "char_state": char_states[i],
                "initial_state": init_states[i],
                "final_state": final_states[i],
                "tone_state": tone_states[i],
            }
        )
    return tuple(slots)


def _feedback_signature(
    guess_chars: tuple[CharPhonetic, CharPhonetic, CharPhonetic, CharPhonetic],
    target_chars: tuple[CharPhonetic, CharPhonetic, CharPhonetic, CharPhonetic],
) -> tuple[
    tuple[MatchState, MatchState, MatchState, MatchState],
    tuple[MatchState, MatchState, MatchState, MatchState],
    tuple[MatchState, MatchState, MatchState, MatchState],
    tuple[MatchState, MatchState, MatchState, MatchState],
]:
    return (
        _score_multiset_dimension(
            (guess_chars[0].char, guess_chars[1].char, guess_chars[2].char, guess_chars[3].char),
            (target_chars[0].char, target_chars[1].char, target_chars[2].char, target_chars[3].char),
        ),
        _score_multiset_dimension(
            (guess_chars[0].initial, guess_chars[1].initial, guess_chars[2].initial, guess_chars[3].initial),
            (target_chars[0].initial, target_chars[1].initial, target_chars[2].initial, target_chars[3].initial),
        ),
        _score_multiset_dimension(
            (guess_chars[0].final, guess_chars[1].final, guess_chars[2].final, guess_chars[3].final),
            (target_chars[0].final, target_chars[1].final, target_chars[2].final, target_chars[3].final),
        ),
        _score_multiset_dimension(
            (guess_chars[0].tone, guess_chars[1].tone, guess_chars[2].tone, guess_chars[3].tone),
            (target_chars[0].tone, target_chars[1].tone, target_chars[2].tone, target_chars[3].tone),
        ),
    )


def resolve_guess_phonetics(
    idiom_text: str,
) -> tuple[tuple[CharPhonetic, CharPhonetic, CharPhonetic, CharPhonetic], bool]:
    """Resolve a 4-CJK-char string into exact 4-slot phonetics.

    Returns ``(chars_tuple, in_dictionary)``. Raises ``ValueError`` if not
    4 CJK characters or if any character outside the curated idiom bank lacks
    phonetic metadata.
    """
    cleaned = str(idiom_text or "").strip()
    if len(cleaned) != 4 or not all(_is_cjk_char(ch) for ch in cleaned):
        raise ValueError("请输入恰好 4 个汉字组成的成语")
    entry = IDIOM_MAP.get(cleaned)
    if entry is not None:
        return entry.chars, True
    resolved: list[CharPhonetic] = []
    unknown: list[str] = []
    for ch in cleaned:
        cp = CHAR_PINYIN_TABLE.get(ch)
        if cp is None:
            unknown.append(ch)
        else:
            resolved.append(cp)
    if unknown:
        sample = "、".join(e.idiom for e in IDIOM_BANK[:4])
        raise ValueError(
            f"词库暂未收录汉字「{''.join(unknown)}」的注音，请尝试常见四字成语（如：{sample}）"
        )
    return (resolved[0], resolved[1], resolved[2], resolved[3]), False


# High-information-entropy opening idioms (diverse initials, finals, tones)
_STRONG_OPENERS: tuple[str, ...] = (
    "山清水秀",
    "春暖花开",
    "风和日丽",
    "柳暗花明",
    "一帆风顺",
    "画龙点睛",
    "水落石出",
    "雪中送炭",
)


class HandleIdiomGame:
    """Authoritative Chinese Wordle / Handle (汉兜) game engine.

    Supports:
    - ``mode="duel"``: Human & Bot race on the same secret 4-character idiom
      (up to 10 guesses each). Bot uses a genuine 4D constraint-filtering
      solver scaled by difficulty and NEVER peeks at the secret target!
    - ``mode="solo"``: Classic 10-guess puzzle with smart hint reveals.

    Strict zero-leak invariant:
    - ``to_dict()`` NEVER leaks ``target_idiom``, ``target_meaning``,
      unrevealed target characters, or Bot's actual guessed characters while
      ``not self.finished``.
    """

    GAME_TYPE: str = "handle_idiom"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "汉兜成语"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = True
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        target_idiom: str | None = None,
        max_guesses: int = MAX_GUESSES,
        **kwargs: Any,
    ) -> None:
        del kwargs
        norm_diff = str(difficulty or "normal").strip().lower()
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError(f"difficulty 必须是 easy / normal / hard，收到: {difficulty!r}")
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode not in VALID_MODES:
            raise ValueError(f"mode 必须是 duel / solo，收到: {mode!r}")
        if not isinstance(max_guesses, int) or isinstance(max_guesses, bool) or not (1 <= max_guesses <= 20):
            raise ValueError("max_guesses 必须是 1 到 20 之间的整数")

        self.game_type: str = self.GAME_TYPE
        self.difficulty: str = norm_diff
        self.mode: str = norm_mode
        self.max_guesses: int = max_guesses
        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str = ""
        self.winner_ids: list[str] = []
        self.turn: str = "human"
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self._seq: int = 0

        self._seed: int = int(seed) if seed is not None else secrets.randbits(32)
        self._rng = random.Random(self._seed)
        self._bot_rng = random.Random(self._seed ^ 0x5A3C91E7)

        if target_idiom is not None:
            entry = IDIOM_MAP.get(str(target_idiom).strip())
            if entry is None:
                raise ValueError(f"target_idiom 不在内置成语词库中: {target_idiom!r}")
            self._target: IdiomEntry = entry
        else:
            self._target = self._rng.choice(IDIOM_BANK)

        # Human state
        self._human_guesses: list[dict[str, Any]] = []
        self._human_guessed_set: set[str] = set()
        self.hints_left: int = MAX_HINTS
        self.max_hints: int = MAX_HINTS
        self._revealed_hints: list[dict[str, Any]] = []

        # Bot constraint-solver state (duel mode)
        self._bot_guesses: list[dict[str, Any]] = []
        self._bot_guessed_set: set[str] = set()
        self._bot_candidates: list[IdiomEntry] = list(IDIOM_BANK)

        mode_label = "双人竞速" if self.mode == "duel" else "单人解谜"
        self.status_text: str = (
            f"汉兜·{mode_label}开始！你有 {self.max_guesses} 次机会猜出神秘四字成语（可点提示 {self.hints_left} 次）。"
        )
        self._push_event("start", "system", self.status_text)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _push_event(self, kind: str, actor: str, text: str, **extra: Any) -> dict[str, Any]:
        self._seq += 1
        ev: dict[str, Any] = {
            "seq": self._seq,
            "kind": kind,
            "actor": actor,
            "text": text,
        }
        ev.update(extra)
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            self.events = self.events[-MAX_EVENTS:]
        return ev

    def _finish(self, winner: str, status_text: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        if winner == "human":
            self.winner_ids = ["human"]
        elif winner == "bot":
            self.winner_ids = ["bot"]
        else:
            self.winner_ids = []
        self.status_text = status_text
        self._push_event("finish", winner or "system", status_text, winner=winner)

    def _best_exact_positions(self, guesses: list[dict[str, Any]]) -> set[int]:
        exact: set[int] = set()
        for g in guesses:
            for idx, slot in enumerate(g["slots"]):
                if slot["char_state"] == "exact":
                    exact.add(idx)
        return exact

    # ------------------------------------------------------------------
    # Public V20 Duel Contract
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return (not self.finished) and self.mode == "duel" and self.turn == "bot"

    def apply_action(self, actor_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("payload 必须是 JSON 对象")  # noqa: TRY004
        actor = str(actor_id or "").strip().lower()
        if actor not in ("human", "bot"):
            raise ValueError(f"无效的行动者 actor_id: {actor_id!r}")

        action = str(payload.get("action") or "").strip().lower()
        if not action:
            raise ValueError("缺少 action 字段")

        if self.finished:
            raise ValueError("本局汉兜已结束")

        if action == "resign":
            if actor == "human":
                self._finish(
                    "bot",
                    f"你选择认输，本局神秘成语为「{self._target.idiom}」（{self._target.meaning}）。",
                )
            else:
                self._finish(
                    "human",
                    f"星穹对手认输，你赢得本局！神秘成语为「{self._target.idiom}」。",
                )
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": self.finished,
                "winner": self.winner,
            }

        if actor != "human":
            raise ValueError("请通过 bot_step() 执行星穹对手回合")
        if self.mode == "duel" and self.turn != "human":
            raise ValueError("当前是星穹对手的思考回合，请稍候")

        if action == "use_hint":
            return self._action_use_hint()
        if action == "guess":
            return self._action_human_guess(str(payload.get("idiom") or ""))
        raise ValueError(f"不支持的操作: {action!r}")

    def _action_use_hint(self) -> dict[str, Any]:
        if self.hints_left <= 0:
            raise ValueError("本局提示次数已用完")

        exact_pos = self._best_exact_positions(self._human_guesses)
        hinted_char_pos = {
            h["position"] for h in self._revealed_hints if h["kind"] == "char"
        }
        hinted_pinyin_pos = {
            h["position"] for h in self._revealed_hints if h["kind"] == "pinyin"
        }

        hint_num = self.max_hints - self.hints_left + 1
        if hint_num == 1:
            # First hint: reveal full phonetic info (pinyin, initial, final, tone) of 1 unsolved slot
            candidates = [i for i in range(4) if i not in exact_pos and i not in hinted_pinyin_pos]
            pos = candidates[0] if candidates else 0
            cp = self._target.chars[pos]
            hint_obj: dict[str, Any] = {
                "hint_index": hint_num,
                "kind": "pinyin",
                "position": pos,
                "pinyin": cp.pinyin,
                "initial": cp.initial,
                "final": cp.final,
                "tone": cp.tone,
                "text": f"第 {pos + 1} 字读音为「{cp.pinyin}」（声母 {cp.initial or '零声母'} · 韵母 {cp.final} · {cp.tone}声）",
            }
        else:
            # Second hint: reveal the exact character + pinyin of 1 unsolved slot (distinct from first if possible)
            candidates = [
                i
                for i in range(4)
                if i not in exact_pos and i not in hinted_char_pos and i not in hinted_pinyin_pos
            ]
            if not candidates:
                candidates = [i for i in range(4) if i not in exact_pos and i not in hinted_char_pos]
            pos = candidates[0] if candidates else 0
            cp = self._target.chars[pos]
            hint_obj = {
                "hint_index": hint_num,
                "kind": "char",
                "position": pos,
                "char": cp.char,
                "pinyin": cp.pinyin,
                "initial": cp.initial,
                "final": cp.final,
                "tone": cp.tone,
                "text": f"第 {pos + 1} 字为「{cp.char}」（{cp.pinyin}）",
            }

        self.hints_left -= 1
        self._revealed_hints.append(hint_obj)
        self.status_text = f"星图提示：{hint_obj['text']}（剩余提示 {self.hints_left} 次）"
        self._push_event("hint", "human", self.status_text, hint=dict(hint_obj))
        return {
            "ok": True,
            "action": "use_hint",
            "hint": dict(hint_obj),
            "hints_left": self.hints_left,
            "finished": self.finished,
        }

    def _action_human_guess(self, raw_idiom: str) -> dict[str, Any]:
        idiom = raw_idiom.strip()
        if idiom in self._human_guessed_set:
            raise ValueError(f"你已经猜过「{idiom}」了，请换一个四字成语")

        guess_chars, in_dict = resolve_guess_phonetics(idiom)
        slots = evaluate_handle_guess(guess_chars, self._target.chars)
        is_exact = idiom == self._target.idiom

        self._human_guessed_set.add(idiom)
        self.move_count += 1
        record: dict[str, Any] = {
            "attempt": len(self._human_guesses) + 1,
            "idiom": idiom,
            "in_dictionary": in_dict,
            "solved": is_exact,
            "slots": list(slots),
        }
        self._human_guesses.append(record)

        if is_exact:
            self._finish(
                "human",
                f"妙哉！你在第 {record['attempt']} 次猜中神秘成语「{self._target.idiom}」（{self._target.meaning}）！",
            )
            return {
                "ok": True,
                "action": "guess",
                "actor": "human",
                "guess": dict(record, slots=[dict(s) for s in slots]),
                "solved": True,
                "finished": True,
                "winner": self.winner,
            }

        exact_chars = sum(1 for s in slots if s["char_state"] == "exact")
        exact_tones = sum(1 for s in slots if s["tone_state"] == "exact")

        if self.mode == "solo":
            if len(self._human_guesses) >= self.max_guesses:
                self._finish(
                    "bot",
                    f"机会已用尽！本局神秘成语为「{self._target.idiom}」（{self._target.meaning}）。",
                )
            else:
                left = self.max_guesses - len(self._human_guesses)
                self.status_text = (
                    f"第 {record['attempt']} 次「{idiom}」命中 {exact_chars} 字、{exact_tones} 声调，还剩 {left} 次机会。"
                )
                self._push_event("guess", "human", self.status_text, attempt=record["attempt"])
        else:
            # Duel mode: hand turn over to Bot so Bot takes its matching turn
            self.turn = "bot"
            self.status_text = (
                f"你猜了「{idiom}」（命中 {exact_chars} 字），轮到星穹对手推理！"
            )
            self._push_event("guess", "human", self.status_text, attempt=record["attempt"])

        return {
            "ok": True,
            "action": "guess",
            "actor": "human",
            "guess": dict(record, slots=[dict(s) for s in slots]),
            "solved": False,
            "finished": self.finished,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Bot Constraint-Filtering Solver (NEVER peeks at self._target!)
    # ------------------------------------------------------------------

    def _choose_bot_guess(self) -> IdiomEntry:
        """Select Bot's next idiom strictly from its filtered candidate space."""
        pool = [e for e in self._bot_candidates if e.idiom not in self._bot_guessed_set]
        if not pool:
            # Defensive fallback if soft filtering ever emptied the list
            pool = [e for e in IDIOM_BANK if e.idiom not in self._bot_guessed_set]
        if not pool:
            return IDIOM_BANK[0]

        attempt_idx = len(self._bot_guesses)
        if attempt_idx == 0:
            if self.difficulty == "hard":
                openers = [IDIOM_MAP[w] for w in _STRONG_OPENERS if w in IDIOM_MAP]
                return self._bot_rng.choice(openers)
            return self._bot_rng.choice(pool)

        if len(pool) <= 2:
            return pool[0]

        if self.difficulty == "hard":
            # Information-gain partition scoring over candidate pool
            sample_targets = pool if len(pool) <= 45 else self._bot_rng.sample(pool, 45)
            probe_pool = pool if len(pool) <= 28 else self._bot_rng.sample(pool, 28)
            best_entry = probe_pool[0]
            best_score = -1.0
            for cand in probe_pool:
                buckets: Counter[Any] = Counter()
                for t in sample_targets:
                    buckets[_feedback_signature(cand.chars, t.chars)] += 1
                # Maximize distinct partitions and minimize worst-case bucket size
                distinct = len(buckets)
                worst = max(buckets.values())
                score = distinct * 10.0 - worst
                if score > best_score:
                    best_score = score
                    best_entry = cand
            return best_entry

        if self.difficulty == "normal":
            # Pick from strictly filtered pool (slight exploration jitter on turn 2)
            return self._bot_rng.choice(pool)

        # Easy: pick from softer-filtered candidate pool
        return self._bot_rng.choice(pool)

    def _filter_bot_candidates(
        self,
        guess_entry: IdiomEntry,
        observed_sig: tuple[Any, Any, Any, Any],
    ) -> None:
        """Filter Bot's candidate list based purely on observed 4D feedback."""
        if self.difficulty == "hard":
            # Full exact 4D constraint elimination
            self._bot_candidates = [
                cand
                for cand in self._bot_candidates
                if cand.idiom != guess_entry.idiom
                and _feedback_signature(guess_entry.chars, cand.chars) == observed_sig
            ]
        elif self.difficulty == "normal":
            # Exact char + initial + tone constraints, plus ~75% final constraints
            strict_final = self._bot_rng.random() < 0.78
            kept: list[IdiomEntry] = []
            for cand in self._bot_candidates:
                if cand.idiom == guess_entry.idiom:
                    continue
                sig = _feedback_signature(guess_entry.chars, cand.chars)
                if sig[0] != observed_sig[0] or sig[3] != observed_sig[3]:
                    continue
                if sig[1] != observed_sig[1]:
                    continue
                if strict_final and sig[2] != observed_sig[2]:
                    continue
                kept.append(cand)
            self._bot_candidates = kept
        else:
            # Easy: filters strictly on char_state + tone_state, and keeps partial phonetic candidates
            kept = []
            for cand in self._bot_candidates:
                if cand.idiom == guess_entry.idiom:
                    continue
                sig = _feedback_signature(guess_entry.chars, cand.chars)
                if sig[0] != observed_sig[0]:
                    continue
                if sig[3] != observed_sig[3] and self._bot_rng.random() < 0.65:
                    continue
                if sig[1] != observed_sig[1] and self._bot_rng.random() < 0.45:
                    continue
                kept.append(cand)
            self._bot_candidates = kept

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None

        guess_entry = self._choose_bot_guess()
        slots = evaluate_handle_guess(guess_entry.chars, self._target.chars)
        observed_sig = _feedback_signature(guess_entry.chars, self._target.chars)
        is_exact = guess_entry.idiom == self._target.idiom

        self._bot_guessed_set.add(guess_entry.idiom)
        self.move_count += 1
        record: dict[str, Any] = {
            "attempt": len(self._bot_guesses) + 1,
            "idiom": guess_entry.idiom,
            "solved": is_exact,
            "slots": list(slots),
        }
        self._bot_guesses.append(record)
        self._filter_bot_candidates(guess_entry, observed_sig)

        exact_chars = sum(1 for s in slots if s["char_state"] == "exact")
        exact_tones = sum(1 for s in slots if s["tone_state"] == "exact")

        if is_exact:
            self._finish(
                "bot",
                f"星穹对手在第 {record['attempt']} 次率先破解神秘成语「{self._target.idiom}」（{self._target.meaning}）！",
            )
            return {
                "ok": True,
                "action": "guess",
                "actor": "bot",
                "attempt": record["attempt"],
                "solved": True,
                "exact_chars": 4,
                "finished": True,
                "winner": self.winner,
            }

        if (
            len(self._human_guesses) >= self.max_guesses
            and len(self._bot_guesses) >= self.max_guesses
        ):
            self._finish(
                "draw",
                f"双方 {self.max_guesses} 次推理均未揭开谜底，本局平局！神秘成语为「{self._target.idiom}」（{self._target.meaning}）。",
            )
            return {
                "ok": True,
                "action": "guess",
                "actor": "bot",
                "attempt": record["attempt"],
                "solved": False,
                "exact_chars": exact_chars,
                "finished": True,
                "winner": self.winner,
            }

        self.turn = "human"
        left = self.max_guesses - len(self._human_guesses)
        self.status_text = (
            f"星穹对手第 {record['attempt']} 次推理命中 {exact_chars} 字、{exact_tones} 声调，轮到你（剩余 {left} 次）！"
        )
        self._push_event(
            "bot_guess",
            "bot",
            self.status_text,
            attempt=record["attempt"],
            exact_chars=exact_chars,
        )
        return {
            "ok": True,
            "action": "guess",
            "actor": "bot",
            "attempt": record["attempt"],
            "solved": False,
            "exact_chars": exact_chars,
            "exact_tones": exact_tones,
            "finished": False,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Serialization & Summary (STRICT ZERO-LEAK BEFORE FINISHED)
    # ------------------------------------------------------------------

    def _public_bot_guesses(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for g in self._bot_guesses:
            if self.finished:
                out.append(
                    {
                        "attempt": g["attempt"],
                        "idiom": g["idiom"],
                        "solved": g["solved"],
                        "slots": [dict(s) for s in g["slots"]],
                    }
                )
            else:
                # Hide Bot's actual characters & pinyin while ongoing to prevent any clue leak!
                out.append(
                    {
                        "attempt": g["attempt"],
                        "solved": g["solved"],
                        "slots": [
                            {
                                "char_state": s["char_state"],
                                "initial_state": s["initial_state"],
                                "final_state": s["final_state"],
                                "tone_state": s["tone_state"],
                            }
                            for s in g["slots"]
                        ],
                    }
                )
        return out

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        data: dict[str, Any] = {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "move_count": self.move_count,
            "max_guesses": self.max_guesses,
            "guesses_used": len(self._human_guesses),
            "guesses_left": max(0, self.max_guesses - len(self._human_guesses)),
            "human_guesses": [
                {
                    "attempt": g["attempt"],
                    "idiom": g["idiom"],
                    "in_dictionary": g["in_dictionary"],
                    "solved": g["solved"],
                    "slots": [dict(s) for s in g["slots"]],
                }
                for g in self._human_guesses
            ],
            "bot_guesses": self._public_bot_guesses(),
            "bot_guesses_used": len(self._bot_guesses),
            "hints_left": self.hints_left,
            "max_hints": self.max_hints,
            "revealed_hints": [dict(h) for h in self._revealed_hints],
            "dictionary_size": len(IDIOM_BANK),
            "status_text": self.status_text,
            "events": [dict(e) for e in self.events[-20:]],
        }
        if self.finished:
            data["target"] = self._target.to_reveal_dict()
        else:
            data["target"] = None
        return data

    def get_result_summary(self) -> dict[str, Any]:
        summary: dict[str, Any] = {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "human_guesses_used": len(self._human_guesses),
            "bot_guesses_used": len(self._bot_guesses),
            "hints_used": self.max_hints - self.hints_left,
            "summary_text": self.status_text,
        }
        if self.finished:
            summary["target_idiom"] = self._target.idiom
            summary["target_meaning"] = self._target.meaning
        return summary
