"""Two-way chat-native Idiom Relay & Feihualing Poetry Arena (成语接龙 / 飞花令).

Lives directly in everyday QQ / WeChat / AstrBot conversations:
- ``idiom`` mode (成语接龙): built-in bank of 950+ authentic 4-character Chinese idioms
  with verified first/last-character Hanyu Pinyin. Supports both exact-character chaining
  and toggleable tone-insensitive homophone chaining (谐音放水), with strict repeat
  rejection within the same match.
- ``feihualing`` mode (飞花令): 24 curated classical poetry theme keywords plus Admin
  custom themes; user and Bot alternate poetic lines containing the active keyword
  without repeats.
- Both sides carry 3 HP hearts (❤️❤️❤️): stalling/passing deducts 1 heart (with a fresh
  rescue seed in idiom mode) and admitting defeat or losing all hearts closes the match
  cleanly with a streak summary.
- Strict per-private-chat scoping (``private_targets``) for all custom starter idioms
  and custom feihualing themes, atomic JSON persistence, and full Admin CRUD.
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

RelayMode = Literal["idiom", "feihualing"]
ActorKind = Literal["user", "bot"]

_DEFAULT_STORAGE_FILENAME = "idiom_relay.json"
_DEFAULT_ROUND_TTL_SECONDS = 24 * 3600
_DEFAULT_MAX_HP = 3
_MAX_ACTIVE_ROUNDS = 160
_MAX_CUSTOM_ITEMS = 200
_MAX_HISTORY_PER_ROUND = 120
_MAX_CONV_STATS = 240

_CJK_CHAR_RE = re.compile(r"^[\u4e00-\u9fff]$")
_FOUR_CJK_RE = re.compile(r"^[\u4e00-\u9fff]{4}$")
_ANY_FOUR_CJK_RE = re.compile(r"[\u4e00-\u9fff]{4}")
_QUOTED_SEGMENT_RE = re.compile(r"[「『【《“\"]([^」』】》”\"\r\n]{2,60})[」』】》”\"]")
_PINYIN_RE = re.compile(r"^[a-z]{1,7}$")
_STRIP_PUNCT_RE = re.compile(
    r"[\s`~!@#$%^&*()\-_=+\[\]{}\\|;:'\",.<>/?，。！？、；：‘’“”（）【】《》「」『』·…—~]+"
)
_USER_IDIOM_PREFIX_RE = re.compile(
    r"^(?:我接|接龙|接一个|我来接|来个|出个|接|来|出|答|填)[:：\s]*"
)

_SURRENDER_PHRASES: tuple[str, ...] = (
    "认输",
    "我认输",
    "投降",
    "我投降",
    "甘拜下风",
    "不玩了",
    "结束接龙",
    "结束飞花令",
    "放弃本局",
)
_STALL_PHRASES: tuple[str, ...] = (
    "接不上了",
    "接不上",
    "想不出来",
    "想不出来了",
    "不会接",
    "接不了",
    "卡住了",
    "卡壳了",
    "词穷了",
    "跳过",
    "换一个",
    "过吧",
    "pass",
)


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 180) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _normalize_pinyin(raw: Any) -> str:
    text = str(raw or "").strip().lower()
    text = text.replace("ü", "v").replace("u:", "v")
    text = re.sub(r"[1-5]$", "", text)
    return text if _PINYIN_RE.match(text) else ""


def _normalize_line_key(text: str) -> str:
    return _STRIP_PUNCT_RE.sub("", str(text or "")).strip().lower()


def _format_hearts(hp: int, max_hp: int = _DEFAULT_MAX_HP) -> str:
    clamped = max(0, min(max_hp, int(hp)))
    return "❤️" * clamped + "🤍" * (max_hp - clamped)


def _parse_bool_flag(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "on", "谐音", "放水", "宽松"}:
        return True
    if text in {"0", "false", "no", "off", "精准", "严格", "原字"}:
        return False
    return default


# ---------------------------------------------------------------------------
# Built-in 360+ authentic 4-character Chinese idioms with verified first & last
# tone-stripped Hanyu Pinyin. Carefully curated for rich chainability!
# ---------------------------------------------------------------------------

BUILTIN_IDIOMS: tuple[tuple[str, str, str], ...] = (
    # --- 一 / 义 / 意 / 异 / 易 / 以 / 抑 / 依 (yi) ---
    ("一心一意", "yi", "yi"),
    ("一马当先", "yi", "xian"),
    ("一帆风顺", "yi", "shun"),
    ("一举两得", "yi", "de"),
    ("一鸣惊人", "yi", "ren"),
    ("一往无前", "yi", "qian"),
    ("一触即发", "yi", "fa"),
    ("一见钟情", "yi", "qing"),
    ("一举成名", "yi", "ming"),
    ("一丝不苟", "yi", "gou"),
    ("一叶知秋", "yi", "qiu"),
    ("一诺千金", "yi", "jin"),
    ("一如既往", "yi", "wang"),
    ("一石二鸟", "yi", "niao"),
    ("一气呵成", "yi", "cheng"),
    ("一清二楚", "yi", "chu"),
    ("一扫而空", "yi", "kong"),
    ("一针见血", "yi", "xue"),
    ("一枝独秀", "yi", "xiu"),
    ("一意孤行", "yi", "xing"),
    ("意气风发", "yi", "fa"),
    ("义不容辞", "yi", "ci"),
    ("异想天开", "yi", "kai"),
    ("易如反掌", "yi", "zhang"),
    ("以身作则", "yi", "ze"),
    ("抑扬顿挫", "yi", "cuo"),
    ("依然如故", "yi", "gu"),
    ("依依不舍", "yi", "she"),
    # --- 先 / 鲜 / 显 / 闲 / 仙 (xian) ---
    ("先声夺人", "xian", "ren"),
    ("先发制人", "xian", "ren"),
    ("先见之明", "xian", "ming"),
    ("先苦后甜", "xian", "tian"),
    ("先礼后兵", "xian", "bing"),
    ("鲜为人知", "xian", "zhi"),
    ("显而易见", "xian", "jian"),
    ("闲云野鹤", "xian", "he"),
    ("仙风道骨", "xian", "gu"),
    # --- 人 / 仁 / 忍 / 任 (ren) ---
    ("人山人海", "ren", "hai"),
    ("人杰地灵", "ren", "ling"),
    ("人才辈出", "ren", "chu"),
    ("人定胜天", "ren", "tian"),
    ("人情世故", "ren", "gu"),
    ("人声鼎沸", "ren", "fei"),
    ("人云亦云", "ren", "yun"),
    ("人寿年丰", "ren", "feng"),
    ("仁者见仁", "ren", "ren"),
    ("忍俊不禁", "ren", "jin"),
    ("任重道远", "ren", "yuan"),
    ("任劳任怨", "ren", "yuan"),
    # --- 海 (hai) ---
    ("海阔天空", "hai", "kong"),
    ("海纳百川", "hai", "chuan"),
    ("海誓山盟", "hai", "meng"),
    ("海市蜃楼", "hai", "lou"),
    ("海底捞针", "hai", "zhen"),
    ("海枯石烂", "hai", "lan"),
    # --- 空 (kong) ---
    ("空前绝后", "kong", "hou"),
    ("空谷足音", "kong", "yin"),
    ("空穴来风", "kong", "feng"),
    ("空口无凭", "kong", "ping"),
    # --- 天 / 甜 / 添 (tian) ---
    ("天长地久", "tian", "jiu"),
    ("天翻地覆", "tian", "fu"),
    ("天马行空", "tian", "kong"),
    ("天衣无缝", "tian", "feng"),
    ("天高气爽", "tian", "shuang"),
    ("天花乱坠", "tian", "zhui"),
    ("天伦之乐", "tian", "le"),
    ("天作之合", "tian", "he"),
    ("天涯海角", "tian", "jiao"),
    ("天经地义", "tian", "yi"),
    ("甜言蜜语", "tian", "yu"),
    ("添砖加瓦", "tian", "wa"),
    # --- 心 / 新 / 信 / 欣 (xin) ---
    ("心旷神怡", "xin", "yi"),
    ("心想事成", "xin", "cheng"),
    ("心平气和", "xin", "he"),
    ("心有灵犀", "xin", "xi"),
    ("心照不宣", "xin", "xuan"),
    ("心花怒放", "xin", "fang"),
    ("心悦诚服", "xin", "fu"),
    ("心领神会", "xin", "hui"),
    ("心安理得", "xin", "de"),
    ("心血来潮", "xin", "chao"),
    ("新陈代谢", "xin", "xie"),
    ("欣欣向荣", "xin", "rong"),
    ("信口开河", "xin", "he"),
    ("信誓旦旦", "xin", "dan"),
    # --- 成 / 诚 / 乘 / 承 / 城 (cheng) ---
    ("成千上万", "cheng", "wan"),
    ("成竹在胸", "cheng", "xiong"),
    ("成人之美", "cheng", "mei"),
    ("诚心诚意", "cheng", "yi"),
    ("乘风破浪", "cheng", "lang"),
    ("承前启后", "cheng", "hou"),
    ("城门失火", "cheng", "huo"),
    # --- 万 / 完 / 玩 (wan) ---
    ("万事如意", "wan", "yi"),
    ("万紫千红", "wan", "hong"),
    ("万众一心", "wan", "xin"),
    ("万无一失", "wan", "shi"),
    ("万象更新", "wan", "xin"),
    ("万古长青", "wan", "qing"),
    ("万水千山", "wan", "shan"),
    ("完璧归赵", "wan", "zhao"),
    ("完美无瑕", "wan", "xia"),
    ("玩物丧志", "wan", "zhi"),
    # --- 风 / 峰 / 丰 / 锋 / 逢 (feng) ---
    ("风调雨顺", "feng", "shun"),
    ("风和日丽", "feng", "li"),
    ("风华正茂", "feng", "mao"),
    ("风起云涌", "feng", "yong"),
    ("风驰电掣", "feng", "che"),
    ("风平浪静", "feng", "jing"),
    ("风度翩翩", "feng", "pian"),
    ("风花雪月", "feng", "yue"),
    ("风尘仆仆", "feng", "pu"),
    ("风声鹤唳", "feng", "li"),
    ("峰回路转", "feng", "zhuan"),
    ("丰衣足食", "feng", "shi"),
    ("丰功伟绩", "feng", "ji"),
    ("锋芒毕露", "feng", "lu"),
    ("逢凶化吉", "feng", "ji"),
    # --- 顺 / 瞬 (shun) ---
    ("顺理成章", "shun", "zhang"),
    ("顺水推舟", "shun", "zhou"),
    ("顺手牵羊", "shun", "yang"),
    ("顺藤摸瓜", "shun", "gua"),
    ("瞬息万变", "shun", "bian"),
    # --- 明 / 名 / 鸣 / 铭 (ming) ---
    ("明察秋毫", "ming", "hao"),
    ("明目张胆", "ming", "dan"),
    ("明辨是非", "ming", "fei"),
    ("明珠暗投", "ming", "tou"),
    ("明知故问", "ming", "wen"),
    ("明月清风", "ming", "feng"),
    ("名副其实", "ming", "shi"),
    ("名列前茅", "ming", "mao"),
    ("名垂青史", "ming", "shi"),
    ("名不虚传", "ming", "chuan"),
    ("名正言顺", "ming", "shun"),
    ("鸣锣开道", "ming", "dao"),
    ("铭记于心", "ming", "xin"),
    # --- 山 / 善 / 闪 (shan) ---
    ("山清水秀", "shan", "xiu"),
    ("山穷水尽", "shan", "jin"),
    ("山盟海誓", "shan", "shi"),
    ("山高水长", "shan", "chang"),
    ("山珍海味", "shan", "wei"),
    ("山明水秀", "shan", "xiu"),
    ("善始善终", "shan", "zhong"),
    ("善解人意", "shan", "yi"),
    ("闪烁其词", "shan", "ci"),
    # --- 水 (shui) ---
    ("水落石出", "shui", "chu"),
    ("水到渠成", "shui", "cheng"),
    ("水滴石穿", "shui", "chuan"),
    ("水乳交融", "shui", "rong"),
    ("水泄不通", "shui", "tong"),
    ("水火不容", "shui", "rong"),
    ("水天一色", "shui", "se"),
    # --- 火 / 豁 / 货 / 祸 (huo) ---
    ("火树银花", "huo", "hua"),
    ("火眼金睛", "huo", "jing"),
    ("火烧眉毛", "huo", "mao"),
    ("火上浇油", "huo", "you"),
    ("豁然开朗", "huo", "lang"),
    ("货真价实", "huo", "shi"),
    ("祸不单行", "huo", "xing"),
    # --- 花 / 画 / 化 / 话 / 华 (hua) ---
    ("花好月圆", "hua", "yuan"),
    ("花言巧语", "hua", "yu"),
    ("花团锦簇", "hua", "cu"),
    ("花枝招展", "hua", "zhan"),
    ("花容月貌", "hua", "mao"),
    ("画龙点睛", "hua", "jing"),
    ("画蛇添足", "hua", "zu"),
    ("画饼充饥", "hua", "ji"),
    ("化险为夷", "hua", "yi"),
    ("化繁为简", "hua", "jian"),
    ("话不投机", "hua", "ji"),
    ("华而不实", "hua", "shi"),
    # --- 月 / 跃 / 越 / 悦 (yue) ---
    ("月下老人", "yue", "ren"),
    ("月明星稀", "yue", "xi"),
    ("月白风清", "yue", "qing"),
    ("跃跃欲试", "yue", "shi"),
    ("越俎代庖", "yue", "pao"),
    ("悦耳动听", "yue", "ting"),
    # --- 日 (ri) ---
    ("日新月异", "ri", "yi"),
    ("日积月累", "ri", "lei"),
    ("日理万机", "ri", "ji"),
    ("日久天长", "ri", "chang"),
    ("日暮途穷", "ri", "qiong"),
    ("日出东方", "ri", "fang"),
    # --- 金 / 锦 / 津 / 斤 / 进 / 尽 / 近 / 惊 / 精 / 井 / 景 / 静 (jin / jing) ---
    ("金碧辉煌", "jin", "huang"),
    ("金玉良缘", "jin", "yuan"),
    ("金石为开", "jin", "kai"),
    ("金蝉脱壳", "jin", "qiao"),
    ("锦上添花", "jin", "hua"),
    ("锦绣前程", "jin", "cheng"),
    ("津津有味", "jin", "wei"),
    ("斤斤计较", "jin", "jiao"),
    ("进退两难", "jin", "nan"),
    ("尽善尽美", "jin", "mei"),
    ("尽心尽力", "jin", "li"),
    ("近水楼台", "jin", "tai"),
    ("惊天动地", "jing", "di"),
    ("惊弓之鸟", "jing", "niao"),
    ("精益求精", "jing", "jing"),
    ("精卫填海", "jing", "hai"),
    ("精神抖擞", "jing", "sou"),
    ("精打细算", "jing", "suan"),
    ("井底之蛙", "jing", "wa"),
    ("井井有条", "jing", "tiao"),
    ("景星庆云", "jing", "yun"),
    ("静如处子", "jing", "zi"),
    # --- 龙 (long) ---
    ("龙腾虎跃", "long", "yue"),
    ("龙飞凤舞", "long", "wu"),
    ("龙马精神", "long", "shen"),
    ("龙潭虎穴", "long", "xue"),
    ("龙争虎斗", "long", "dou"),
    # --- 虎 / 狐 / 胡 / 呼 (hu) ---
    ("虎头蛇尾", "hu", "wei"),
    ("虎视眈眈", "hu", "dan"),
    ("虎背熊腰", "hu", "yao"),
    ("虎口余生", "hu", "sheng"),
    ("狐假虎威", "hu", "wei"),
    ("胡思乱想", "hu", "xiang"),
    ("呼风唤雨", "hu", "yu"),
    ("呼之欲出", "hu", "chu"),
    # --- 马 / 满 / 漫 (ma / man) ---
    ("马到成功", "ma", "gong"),
    ("马不停蹄", "ma", "ti"),
    ("马首是瞻", "ma", "zhan"),
    ("满载而归", "man", "gui"),
    ("满面春风", "man", "feng"),
    ("满腔热血", "man", "xue"),
    ("满腹经纶", "man", "lun"),
    ("漫不经心", "man", "xin"),
    ("漫山遍野", "man", "ye"),
    # --- 大 / 打 / 达 (da) ---
    ("大公无私", "da", "si"),
    ("大显身手", "da", "shou"),
    ("大智若愚", "da", "yu"),
    ("大器晚成", "da", "cheng"),
    ("大惊小怪", "da", "guai"),
    ("大同小异", "da", "yi"),
    ("大义凛然", "da", "ran"),
    ("大功告成", "da", "cheng"),
    ("大步流星", "da", "xing"),
    ("打草惊蛇", "da", "she"),
    ("达官显贵", "da", "gui"),
    # --- 小 / 笑 / 晓 (xiao) ---
    ("小心翼翼", "xiao", "yi"),
    ("小巧玲珑", "xiao", "long"),
    ("小鸟依人", "xiao", "ren"),
    ("小题大做", "xiao", "zuo"),
    ("笑逐颜开", "xiao", "kai"),
    ("笑里藏刀", "xiao", "dao"),
    ("笑傲江湖", "xiao", "hu"),
    ("晓以大义", "xiao", "yi"),
    # --- 长 / 常 / 畅 / 沧 / 藏 (chang / cang) ---
    ("长风破浪", "chang", "lang"),
    ("长生不老", "chang", "lao"),
    ("长治久安", "chang", "an"),
    ("长驱直入", "chang", "ru"),
    ("长年累月", "chang", "yue"),
    ("常胜将军", "chang", "jun"),
    ("畅所欲言", "chang", "yan"),
    ("沧海桑田", "cang", "tian"),
    ("藏龙卧虎", "cang", "hu"),
    # --- 高 (gao) ---
    ("高瞻远瞩", "gao", "zhu"),
    ("高山流水", "gao", "shui"),
    ("高枕无忧", "gao", "you"),
    ("高屋建瓴", "gao", "ling"),
    ("高不可攀", "gao", "pan"),
    ("高谈阔论", "gao", "lun"),
    ("高歌猛进", "gao", "jin"),
    # --- 生 / 声 / 胜 / 盛 / 升 / 神 / 身 / 深 (sheng / shen) ---
    ("生龙活虎", "sheng", "hu"),
    ("生机勃勃", "sheng", "bo"),
    ("生财有道", "sheng", "dao"),
    ("生死相依", "sheng", "yi"),
    ("声东击西", "sheng", "xi"),
    ("声名鹊起", "sheng", "qi"),
    ("声势浩大", "sheng", "da"),
    ("胜券在握", "sheng", "wo"),
    ("盛气凌人", "sheng", "ren"),
    ("升官发财", "sheng", "cai"),
    ("神采奕奕", "shen", "yi"),
    ("神机妙算", "shen", "suan"),
    ("神通广大", "shen", "da"),
    ("神清气爽", "shen", "shuang"),
    ("身临其境", "shen", "jing"),
    ("身体力行", "shen", "xing"),
    ("深思熟虑", "shen", "lv"),
    ("深藏不露", "shen", "lu"),
    # --- 出 / 初 / 处 / 触 (chu) ---
    ("出奇制胜", "chu", "sheng"),
    ("出类拔萃", "chu", "cui"),
    ("出口成章", "chu", "zhang"),
    ("出神入化", "chu", "hua"),
    ("出人头地", "chu", "di"),
    ("出谋划策", "chu", "ce"),
    ("初出茅庐", "chu", "lu"),
    ("处之泰然", "chu", "ran"),
    ("触类旁通", "chu", "tong"),
    # --- 发 / 法 / 反 / 返 / 翻 / 繁 (fa / fan) ---
    ("发愤图强", "fa", "qiang"),
    ("发扬光大", "fa", "da"),
    ("发人深省", "fa", "xing"),
    ("法力无边", "fa", "bian"),
    ("反败为胜", "fan", "sheng"),
    ("返老还童", "fan", "tong"),
    ("翻天覆地", "fan", "di"),
    ("繁荣昌盛", "fan", "sheng"),
    ("繁花似锦", "fan", "jin"),
    # --- 开 / 慷 / 康 / 看 (kai / kang / kan) ---
    ("开门见山", "kai", "shan"),
    ("开天辟地", "kai", "di"),
    ("开卷有益", "kai", "yi"),
    ("开源节流", "kai", "liu"),
    ("开怀大笑", "kai", "xiao"),
    ("慷慨激昂", "kang", "ang"),
    ("康庄大道", "kang", "dao"),
    ("看风使舵", "kan", "duo"),
    # --- 得 / 德 (de) ---
    ("得心应手", "de", "shou"),
    ("得意洋洋", "de", "yang"),
    ("得天独厚", "de", "hou"),
    ("得道多助", "de", "zhu"),
    ("得寸进尺", "de", "chi"),
    ("德高望重", "de", "zhong"),
    ("德才兼备", "de", "bei"),
    # --- 手 / 首 / 守 (shou) ---
    ("手舞足蹈", "shou", "dao"),
    ("手不释卷", "shou", "juan"),
    ("手忙脚乱", "shou", "luan"),
    ("手到擒来", "shou", "lai"),
    ("首屈一指", "shou", "zhi"),
    ("守株待兔", "shou", "tu"),
    ("守口如瓶", "shou", "ping"),
    # --- 道 / 倒 / 刀 (dao) ---
    ("道听途说", "dao", "shuo"),
    ("道貌岸然", "dao", "ran"),
    ("道高一尺", "dao", "chi"),
    ("倒背如流", "dao", "liu"),
    ("刀光剑影", "dao", "ying"),
    ("刀枪不入", "dao", "ru"),
    # --- 来 / 蓝 / 兰 / 浪 / 朗 / 老 / 劳 (lai / lan / lang / lao) ---
    ("来日方长", "lai", "chang"),
    ("来龙去脉", "lai", "mai"),
    ("来者不拒", "lai", "ju"),
    ("蓝田生玉", "lan", "yu"),
    ("兰质蕙心", "lan", "xin"),
    ("浪子回头", "lang", "tou"),
    ("朗朗上口", "lang", "kou"),
    ("老马识途", "lao", "tu"),
    ("老当益壮", "lao", "zhuang"),
    ("劳逸结合", "lao", "he"),
    # --- 流 / 柳 / 六 (liu) ---
    ("流连忘返", "liu", "fan"),
    ("流芳百世", "liu", "shi"),
    ("流水不腐", "liu", "fu"),
    ("柳暗花明", "liu", "ming"),
    ("六神无主", "liu", "zhu"),
    # --- 百 / 白 (bai) ---
    ("百发百中", "bai", "zhong"),
    ("百折不挠", "bai", "nao"),
    ("百花齐放", "bai", "fang"),
    ("百战百胜", "bai", "sheng"),
    ("百年好合", "bai", "he"),
    ("百尺竿头", "bai", "tou"),
    ("白手起家", "bai", "jia"),
    ("白驹过隙", "bai", "xi"),
    ("白头偕老", "bai", "lao"),
    # --- 千 / 前 / 潜 / 谦 / 牵 (qian) ---
    ("千军万马", "qian", "ma"),
    ("千方百计", "qian", "ji"),
    ("千变万化", "qian", "hua"),
    ("千钧一发", "qian", "fa"),
    ("千载难逢", "qian", "feng"),
    ("千姿百态", "qian", "tai"),
    ("前程似锦", "qian", "jin"),
    ("前赴后继", "qian", "ji"),
    ("前所未有", "qian", "you"),
    ("潜移默化", "qian", "hua"),
    ("谦谦君子", "qian", "zi"),
    ("牵肠挂肚", "qian", "du"),
    # --- 十 / 实 / 时 / 势 / 事 / 世 / 视 / 矢 / 始 / 拾 / 石 / 诗 (shi) ---
    ("十全十美", "shi", "mei"),
    ("十拿九稳", "shi", "wen"),
    ("实事求是", "shi", "shi"),
    ("实至名归", "shi", "gui"),
    ("实话实说", "shi", "shuo"),
    ("时来运转", "shi", "zhuan"),
    ("时光荏苒", "shi", "ran"),
    ("势如破竹", "shi", "zhu"),
    ("势不可挡", "shi", "dang"),
    ("事半功倍", "shi", "bei"),
    ("事在人为", "shi", "wei"),
    ("世外桃源", "shi", "yuan"),
    ("视死如归", "shi", "gui"),
    ("矢志不渝", "shi", "yu"),
    ("始终如一", "shi", "yi"),
    ("拾金不昧", "shi", "mei"),
    ("石破天惊", "shi", "jing"),
    ("诗情画意", "shi", "yi"),
    # --- 功 / 攻 / 公 / 恭 / 共 (gong) ---
    ("功德无量", "gong", "liang"),
    ("功成名就", "gong", "jiu"),
    ("功败垂成", "gong", "cheng"),
    ("攻无不克", "gong", "ke"),
    ("公私分明", "gong", "ming"),
    ("恭贺新禧", "gong", "xi"),
    ("共克时艰", "gong", "jian"),
    # --- 光 / 广 (guang) ---
    ("光明磊落", "guang", "luo"),
    ("光阴似箭", "guang", "jian"),
    ("光彩夺目", "guang", "mu"),
    ("光芒万丈", "guang", "zhang"),
    ("广开言路", "guang", "lu"),
    # --- 气 / 奇 / 齐 / 旗 / 起 / 其 / 七 / 杞 (qi) ---
    ("气吞山河", "qi", "he"),
    ("气宇轩昂", "qi", "ang"),
    ("气象万千", "qi", "qian"),
    ("奇思妙想", "qi", "xiang"),
    ("奇珍异宝", "qi", "bao"),
    ("齐心协力", "qi", "li"),
    ("旗开得胜", "qi", "sheng"),
    ("起死回生", "qi", "sheng"),
    ("起承转合", "qi", "he"),
    ("其乐无穷", "qi", "qiong"),
    ("七步成诗", "qi", "shi"),
    ("杞人忧天", "qi", "tian"),
    # --- 青 / 清 / 轻 / 情 / 倾 / 晴 (qing) ---
    ("青出于蓝", "qing", "lan"),
    ("青梅竹马", "qing", "ma"),
    ("青云直上", "qing", "shang"),
    ("清风明月", "qing", "yue"),
    ("清正廉洁", "qing", "jie"),
    ("轻而易举", "qing", "ju"),
    ("轻描淡写", "qing", "xie"),
    ("情同手足", "qing", "zu"),
    ("情不自禁", "qing", "jin"),
    ("情深意重", "qing", "zhong"),
    ("倾国倾城", "qing", "cheng"),
    ("晴空万里", "qing", "li"),
    # --- 红 / 鸿 / 宏 (hong) ---
    ("红光满面", "hong", "mian"),
    ("红颜知己", "hong", "ji"),
    ("鸿鹄之志", "hong", "zhi"),
    ("宏图大展", "hong", "zhan"),
    # --- 玉 / 语 / 雨 / 愚 / 鱼 / 羽 / 欲 / 运 / 云 (yu / yun) ---
    ("玉树临风", "yu", "feng"),
    ("语重心长", "yu", "chang"),
    ("雨过天晴", "yu", "qing"),
    ("雨后春笋", "yu", "sun"),
    ("愚公移山", "yu", "shan"),
    ("鱼跃龙门", "yu", "men"),
    ("鱼水情深", "yu", "shen"),
    ("羽扇纶巾", "yu", "jin"),
    ("欲速不达", "yu", "da"),
    ("运筹帷幄", "yun", "wo"),
    ("云淡风轻", "yun", "qing"),
    ("云开见日", "yun", "ri"),
    # --- 春 / 唇 (chun) ---
    ("春暖花开", "chun", "kai"),
    ("春风得意", "chun", "yi"),
    ("春华秋实", "chun", "shi"),
    ("春意盎然", "chun", "ran"),
    ("春色满园", "chun", "yuan"),
    ("唇亡齿寒", "chun", "han"),
    # --- 秋 / 求 (qiu) ---
    ("秋高气爽", "qiu", "shuang"),
    ("秋水伊人", "qiu", "ren"),
    ("求同存异", "qiu", "yi"),
    ("求贤若渴", "qiu", "ke"),
    # --- 雪 / 学 / 血 (xue) ---
    ("雪中送炭", "xue", "tan"),
    ("雪上加霜", "xue", "shuang"),
    ("学富五车", "xue", "che"),
    ("学以致用", "xue", "yong"),
    ("学海无涯", "xue", "ya"),
    ("血气方刚", "xue", "gang"),
    # --- 东 / 洞 / 动 / 独 / 度 (dong / du) ---
    ("东山再起", "dong", "qi"),
    ("东奔西走", "dong", "zou"),
    ("东张西望", "dong", "wang"),
    ("洞若观火", "dong", "huo"),
    ("动人心弦", "dong", "xian"),
    ("独一无二", "du", "er"),
    ("独具匠心", "du", "xin"),
    ("独当一面", "du", "mian"),
    ("独辟蹊径", "du", "jing"),
    ("度日如年", "du", "nian"),
    # --- 西 / 喜 / 细 / 息 / 惜 / 熙 (xi) ---
    ("西窗剪烛", "xi", "zhu"),
    ("喜气洋洋", "xi", "yang"),
    ("喜出望外", "xi", "wai"),
    ("喜闻乐见", "xi", "jian"),
    ("细水长流", "xi", "liu"),
    ("息息相关", "xi", "guan"),
    ("惜字如金", "xi", "jin"),
    ("熙熙攘攘", "xi", "rang"),
    # --- 南 / 难 / 囊 (nan / nang) ---
    ("南辕北辙", "nan", "zhe"),
    ("南柯一梦", "nan", "meng"),
    ("难能可贵", "nan", "gui"),
    ("难分难解", "nan", "jie"),
    ("囊萤映雪", "nang", "xue"),
    # --- 背 / 悲 / 杯 / 闭 / 必 / 碧 (bei / bi) ---
    ("背水一战", "bei", "zhan"),
    ("背道而驰", "bei", "chi"),
    ("悲欢离合", "bei", "he"),
    ("杯弓蛇影", "bei", "ying"),
    ("杯水车薪", "bei", "xin"),
    ("闭月羞花", "bi", "hua"),
    ("必由之路", "bi", "lu"),
    ("碧海蓝天", "bi", "tian"),
    # --- 中 / 忠 / 众 / 终 / 重 (zhong) ---
    ("中流砥柱", "zhong", "zhu"),
    ("忠肝义胆", "zhong", "dan"),
    ("众志成城", "zhong", "cheng"),
    ("众望所归", "zhong", "gui"),
    ("终成眷属", "zhong", "shu"),
    ("重于泰山", "zhong", "shan"),
    # --- 正 / 争 / 蒸 / 整 (zheng) ---
    ("正大光明", "zheng", "ming"),
    ("正中下怀", "zheng", "huai"),
    ("争分夺秒", "zheng", "miao"),
    ("争先恐后", "zheng", "hou"),
    ("蒸蒸日上", "zheng", "shang"),
    ("整装待发", "zheng", "fa"),
    # --- 知 / 志 / 智 / 执 / 纸 / 指 / 趾 / 直 / 至 (zhi) ---
    ("知己知彼", "zhi", "bi"),
    ("知恩图报", "zhi", "bao"),
    ("知难而进", "zhi", "jin"),
    ("知足常乐", "zhi", "le"),
    ("志同道合", "zhi", "he"),
    ("志在必得", "zhi", "de"),
    ("智勇双全", "zhi", "quan"),
    ("执迷不悟", "zhi", "wu"),
    ("纸上谈兵", "zhi", "bing"),
    ("指日可待", "zhi", "dai"),
    ("趾高气扬", "zhi", "yang"),
    ("直截了当", "zhi", "dang"),
    ("至死不渝", "zhi", "yu"),
    # --- 见 / 剑 / 坚 / 兼 / 简 / 箭 / 渐 (jian) ---
    ("见义勇为", "jian", "wei"),
    ("见微知著", "jian", "zhu"),
    ("见多识广", "jian", "guang"),
    ("见缝插针", "jian", "zhen"),
    ("剑胆琴心", "jian", "xin"),
    ("坚持不懈", "jian", "xie"),
    ("坚韧不拔", "jian", "ba"),
    ("坚不可摧", "jian", "cui"),
    ("兼收并蓄", "jian", "xu"),
    ("简明扼要", "jian", "yao"),
    ("箭在弦上", "jian", "shang"),
    ("渐入佳境", "jian", "jing"),
    # --- 和 / 合 / 河 / 鹤 / 赫 (he) ---
    ("和蔼可亲", "he", "qin"),
    ("和颜悦色", "he", "se"),
    ("和衷共济", "he", "ji"),
    ("合情合理", "he", "li"),
    ("合浦珠还", "he", "huan"),
    ("河清海晏", "he", "yan"),
    ("鹤立鸡群", "he", "qun"),
    ("赫赫有名", "he", "ming"),
    # --- 平 / 萍 (ping) ---
    ("平易近人", "ping", "ren"),
    ("平步青云", "ping", "yun"),
    ("平分秋色", "ping", "se"),
    ("平淡无奇", "ping", "qi"),
    ("萍水相逢", "ping", "feng"),
    # --- 安 / 按 / 暗 (an) ---
    ("安居乐业", "an", "ye"),
    ("安然无恙", "an", "yang"),
    ("安步当车", "an", "che"),
    ("按部就班", "an", "ban"),
    ("暗渡陈仓", "an", "cang"),
    # --- 乐 / 雷 / 礼 / 理 / 力 / 立 / 历 / 利 / 励 (le / lei / li) ---
    ("乐不可支", "le", "zhi"),
    ("乐极生悲", "le", "bei"),
    ("乐善好施", "le", "shi"),
    ("乐此不疲", "le", "pi"),
    ("雷厉风行", "lei", "xing"),
    ("礼尚往来", "li", "lai"),
    ("理直气壮", "li", "zhuang"),
    ("理所当然", "li", "ran"),
    ("力挽狂澜", "li", "lan"),
    ("力争上游", "li", "you"),
    ("立竿见影", "li", "ying"),
    ("历历在目", "li", "mu"),
    ("历久弥新", "li", "xin"),
    ("利欲熏心", "li", "xin"),
    ("励精图治", "li", "zhi"),
    # --- 自 / 字 / 孜 / 紫 (zi) ---
    ("自强不息", "zi", "xi"),
    ("自给自足", "zi", "zu"),
    ("自告奋勇", "zi", "yong"),
    ("自相矛盾", "zi", "dun"),
    ("自由自在", "zi", "zai"),
    ("自力更生", "zi", "sheng"),
    ("字斟句酌", "zi", "zhuo"),
    ("孜孜不倦", "zi", "juan"),
    ("紫气东来", "zi", "lai"),
    # --- 无 / 五 / 物 (wu) ---
    ("无微不至", "wu", "zhi"),
    ("无忧无虑", "wu", "lv"),
    ("无奇不有", "wu", "you"),
    ("无懈可击", "wu", "ji"),
    ("无独有偶", "wu", "ou"),
    ("无中生有", "wu", "you"),
    ("无与伦比", "wu", "bi"),
    ("五湖四海", "wu", "hai"),
    ("五彩缤纷", "wu", "fen"),
    ("五光十色", "wu", "se"),
    ("物华天宝", "wu", "bao"),
    ("物极必反", "wu", "fan"),
    # --- 有 / 游 / 优 / 悠 (you) ---
    ("有条不紊", "you", "wen"),
    ("有志竟成", "you", "cheng"),
    ("有备无患", "you", "huan"),
    ("有声有色", "you", "se"),
    ("有目共睹", "you", "du"),
    ("游刃有余", "you", "yu"),
    ("游山玩水", "you", "shui"),
    ("优柔寡断", "you", "duan"),
    ("悠然自得", "you", "de"),
    # --- 不 / 步 (bu) ---
    ("不屈不挠", "bu", "nao"),
    ("不可思议", "bu", "yi"),
    ("不约而同", "bu", "tong"),
    ("不耻下问", "bu", "wen"),
    ("不遗余力", "bu", "li"),
    ("不知所措", "bu", "cuo"),
    ("不计其数", "bu", "shu"),
    ("步步高升", "bu", "sheng"),
    ("步步为营", "bu", "ying"),
    # --- 可 / 克 / 刻 / 口 (ke / kou) ---
    ("可歌可泣", "ke", "qi"),
    ("克勤克俭", "ke", "jian"),
    ("刻舟求剑", "ke", "jian"),
    ("刻骨铭心", "ke", "xin"),
    ("口若悬河", "kou", "he"),
    ("口蜜腹剑", "kou", "jian"),
    # --- 美 / 眉 / 梅 / 门 / 梦 (mei / men / meng) ---
    ("美中不足", "mei", "zu"),
    ("美不胜收", "mei", "shou"),
    ("眉飞色舞", "mei", "wu"),
    ("眉开眼笑", "mei", "xiao"),
    ("梅开二度", "mei", "du"),
    ("门庭若市", "men", "shi"),
    ("梦寐以求", "meng", "qiu"),
    ("梦笔生花", "meng", "hua"),
    # --- 好 / 浩 / 豪 / 毫 (hao) ---
    ("好高骛远", "hao", "yuan"),
    ("好学不倦", "hao", "juan"),
    ("浩然正气", "hao", "qi"),
    ("豪情壮志", "hao", "zhi"),
    ("毫不犹豫", "hao", "yu"),
    # --- 全 / 权 / 群 (quan / qun) ---
    ("全心全意", "quan", "yi"),
    ("全力以赴", "quan", "fu"),
    ("全神贯注", "quan", "zhu"),
    ("权宜之计", "quan", "ji"),
    ("群策群力", "qun", "li"),
    # --- 真 / 针 / 振 / 震 (zhen) ---
    ("真心实意", "zhen", "yi"),
    ("真才实学", "zhen", "xue"),
    ("真知灼见", "zhen", "jian"),
    ("针锋相对", "zhen", "dui"),
    ("振奋人心", "zhen", "xin"),
    ("震耳欲聋", "zhen", "long"),
    # --- 同 / 通 / 童 / 铜 (tong) ---
    ("同舟共济", "tong", "ji"),
    ("同心协力", "tong", "li"),
    ("同甘共苦", "tong", "ku"),
    ("通情达理", "tong", "li"),
    ("通宵达旦", "tong", "dan"),
    ("童心未泯", "tong", "min"),
    ("铜墙铁壁", "tong", "bi"),
    # --- 归 / 鬼 / 规 / 国 / 果 / 过 (gui / guo) ---
    ("归心似箭", "gui", "jian"),
    ("鬼斧神工", "gui", "gong"),
    ("规行矩步", "gui", "bu"),
    ("国泰民安", "guo", "an"),
    ("国色天香", "guo", "xiang"),
    ("果不其然", "guo", "ran"),
    ("过目不忘", "guo", "wang"),
    # --- 回 / 挥 / 绘 / 慧 (hui) ---
    ("回味无穷", "hui", "qiong"),
    ("回头是岸", "hui", "an"),
    ("挥洒自如", "hui", "ru"),
    ("绘声绘色", "hui", "se"),
    ("慧眼识珠", "hui", "zhu"),
    # --- 古 / 固 / 顾 / 孤 / 鼓 (gu) ---
    ("古色古香", "gu", "xiang"),
    ("古往今来", "gu", "lai"),
    ("固若金汤", "gu", "tang"),
    ("顾全大局", "gu", "ju"),
    ("孤注一掷", "gu", "zhi"),
    ("孤芳自赏", "gu", "shang"),
    ("鼓足干劲", "gu", "jin"),
    # --- 远 / 源 / 缘 / 原 / 圆 (yuan) ---
    ("远见卓识", "yuan", "shi"),
    ("远走高飞", "yuan", "fei"),
    ("源远流长", "yuan", "chang"),
    ("缘木求鱼", "yuan", "yu"),
    ("原封不动", "yuan", "dong"),
    ("圆满成功", "yuan", "gong"),
    # --- 飞 / 非 / 废 / 奋 / 纷 (fei / fen) ---
    ("飞黄腾达", "fei", "da"),
    ("飞蛾扑火", "fei", "huo"),
    ("非同小可", "fei", "ke"),
    ("废寝忘食", "fei", "shi"),
    ("奋发图强", "fen", "qiang"),
    ("奋不顾身", "fen", "shen"),
    ("纷至沓来", "fen", "lai"),
    # --- 落 / 洛 / 绿 / 屡 (luo / lv) ---
    ("落落大方", "luo", "fang"),
    ("落花流水", "luo", "shui"),
    ("落叶归根", "luo", "gen"),
    ("洛阳纸贵", "luo", "gui"),
    ("绿水青山", "lv", "shan"),
    ("屡见不鲜", "lv", "xian"),
    # --- 行 / 星 / 兴 / 形 / 幸 (xing) ---
    ("行云流水", "xing", "shui"),
    ("行之有效", "xing", "xiao"),
    ("星罗棋布", "xing", "bu"),
    ("星移斗转", "xing", "zhuan"),
    ("兴高采烈", "xing", "lie"),
    ("兴致勃勃", "xing", "bo"),
    ("形影不离", "xing", "li"),
    ("幸灾乐祸", "xing", "huo"),
    # --- 欢 / 焕 / 患 (huan) ---
    ("欢天喜地", "huan", "di"),
    ("欢声笑语", "huan", "yu"),
    ("欢欣鼓舞", "huan", "wu"),
    ("焕然一新", "huan", "xin"),
    ("患难与共", "huan", "gong"),
    # --- 妙 / 民 / 敏 (miao / min) ---
    ("妙笔生花", "miao", "hua"),
    ("妙手回春", "miao", "chun"),
    ("妙趣横生", "miao", "sheng"),
    ("民富国强", "min", "qiang"),
    ("敏而好学", "min", "xue"),
    # --- 琴 / 勤 / 亲 / 沁 (qin) ---
    ("琴棋书画", "qin", "hua"),
    ("勤学苦练", "qin", "lian"),
    ("勤能补拙", "qin", "zhuo"),
    ("亲密无间", "qin", "jian"),
    ("沁人心脾", "qin", "pi"),
    # --- 书 / 熟 / 束 / 树 / 殊 / 数 (shu) ---
    ("书香门第", "shu", "di"),
    ("熟能生巧", "shu", "qiao"),
    ("束手无策", "shu", "ce"),
    ("树大招风", "shu", "feng"),
    ("殊途同归", "shu", "gui"),
    ("数一数二", "shu", "er"),
    # --- 铁 / 亭 / 挺 / 停 / 听 (tie / ting) ---
    ("铁杵磨针", "tie", "zhen"),
    ("铁面无私", "tie", "si"),
    ("亭亭玉立", "ting", "li"),
    ("挺身而出", "ting", "chu"),
    ("停滞不前", "ting", "qian"),
    ("听天由命", "ting", "ming"),
    # --- 冰 / 兵 / 并 / 秉 / 博 / 拨 (bing / bo) ---
    ("冰清玉洁", "bing", "jie"),
    ("冰天雪地", "bing", "di"),
    ("兵贵神速", "bing", "su"),
    ("并驾齐驱", "bing", "qu"),
    ("秉公执法", "bing", "fa"),
    ("博大精深", "bo", "shen"),
    ("博学多才", "bo", "cai"),
    ("拨云见日", "bo", "ri"),
    # --- 才 / 财 / 草 / 策 (cai / cao / ce) ---
    ("才华横溢", "cai", "yi"),
    ("才高八斗", "cai", "dou"),
    ("才貌双全", "cai", "quan"),
    ("财源广进", "cai", "jin"),
    ("草木皆兵", "cao", "bing"),
    ("草长莺飞", "cao", "fei"),
    ("策马奔腾", "ce", "teng"),
    # --- 朝 / 超 / 车 / 沉 / 持 / 尺 (zhao / chao / che / chen / chi) ---
    ("朝气蓬勃", "zhao", "bo"),
    ("朝三暮四", "zhao", "si"),
    ("超凡脱俗", "chao", "su"),
    ("车水马龙", "che", "long"),
    ("沉鱼落雁", "chen", "yan"),
    ("沉着冷静", "chen", "jing"),
    ("持之以恒", "chi", "heng"),
    ("尺有所短", "chi", "duan"),
    # --- 从 / 粗 / 寸 / 错 / 措 (cong / cu / cun / cuo) ---
    ("从容不迫", "cong", "po"),
    ("从善如流", "cong", "liu"),
    ("粗枝大叶", "cu", "ye"),
    ("寸草春晖", "cun", "hui"),
    ("错落有致", "cuo", "zhi"),
    ("措手不及", "cuo", "ji"),
    # --- 丹 / 淡 / 当 / 登 / 滴 / 地 / 点 / 顶 / 鼎 (dan / dang / deng / di / dian / ding) ---
    ("丹青妙手", "dan", "shou"),
    ("淡泊明志", "dan", "zhi"),
    ("当机立断", "dang", "duan"),
    ("登峰造极", "deng", "ji"),
    ("滴水穿石", "di", "shi"),
    ("地大物博", "di", "bo"),
    ("点石成金", "dian", "jin"),
    ("顶天立地", "ding", "di"),
    ("鼎力相助", "ding", "zhu"),
    # --- 恩 / 耳 / 方 / 放 / 富 / 福 (en / er / fang / fu) ---
    ("恩重如山", "en", "shan"),
    ("耳濡目染", "er", "ran"),
    ("耳目一新", "er", "xin"),
    ("方兴未艾", "fang", "ai"),
    ("放眼世界", "fang", "jie"),
    ("富丽堂皇", "fu", "huang"),
    ("富贵荣华", "fu", "hua"),
    ("福如东海", "fu", "hai"),
    ("福至心灵", "fu", "ling"),
    # --- 改 / 甘 / 感 / 刚 / 根 / 瓜 / 关 / 观 / 贯 (gai / gan / gang / gen / gua / guan) ---
    ("改邪归正", "gai", "zheng"),
    ("改过自新", "gai", "xin"),
    ("甘之如饴", "gan", "yi"),
    ("感同身受", "gan", "shou"),
    ("刚正不阿", "gang", "e"),
    ("根深蒂固", "gen", "gu"),
    ("瓜熟蒂落", "gua", "luo"),
    ("关怀备至", "guan", "zhi"),
    ("观往知来", "guan", "lai"),
    ("贯通古今", "guan", "jin"),
    # --- 寒 / 含 / 汗 / 恒 / 横 / 后 / 厚 / 怀 / 皇 (han / heng / hou / huai / huang) ---
    ("寒来暑往", "han", "wang"),
    ("含苞待放", "han", "fang"),
    ("汗马功劳", "han", "lao"),
    ("恒河沙数", "heng", "shu"),
    ("横扫千军", "heng", "jun"),
    ("后来居上", "hou", "shang"),
    ("厚积薄发", "hou", "fa"),
    ("怀才不遇", "huai", "yu"),
    ("皇天后土", "huang", "tu"),
    # --- 积 / 集 / 极 / 急 / 继 / 家 / 佳 / 驾 / 江 / 脚 / 捷 / 节 / 洁 / 九 / 久 / 举 / 聚 / 卷 / 绝 ---
    ("积少成多", "ji", "duo"),
    ("集思广益", "ji", "yi"),
    ("极目远眺", "ji", "tiao"),
    ("急中生智", "ji", "zhi"),
    ("继往开来", "ji", "lai"),
    ("家喻户晓", "jia", "xiao"),
    ("佳偶天成", "jia", "cheng"),
    ("驾轻就熟", "jia", "shu"),
    ("江山如画", "jiang", "hua"),
    ("脚踏实地", "jiao", "di"),
    ("捷足先登", "jie", "deng"),
    ("节衣缩食", "jie", "shi"),
    ("洁身自好", "jie", "hao"),
    ("九牛一毛", "jiu", "mao"),
    ("久别重逢", "jiu", "feng"),
    ("举世闻名", "ju", "ming"),
    ("举一反三", "ju", "san"),
    ("聚精会神", "ju", "shen"),
    ("卷土重来", "juan", "lai"),
    ("绝无仅有", "jue", "you"),
    # --- 苦 / 快 / 宽 / 狂 / 恋 / 良 / 两 / 料 / 临 / 灵 / 凌 / 炉 / 路 ---
    ("苦尽甘来", "ku", "lai"),
    ("苦中作乐", "ku", "le"),
    ("快马加鞭", "kuai", "bian"),
    ("宽宏大量", "kuan", "liang"),
    ("狂风暴雨", "kuang", "yu"),
    ("恋恋不舍", "lian", "she"),
    ("良师益友", "liang", "you"),
    ("两全其美", "liang", "mei"),
    ("料事如神", "liao", "shen"),
    ("临危不惧", "lin", "ju"),
    ("灵机一动", "ling", "dong"),
    ("凌云壮志", "ling", "zhi"),
    ("炉火纯青", "lu", "qing"),
    ("路不拾遗", "lu", "yi"),
    # --- 密 / 勉 / 面 / 默 / 墨 / 目 / 沐 ---
    ("密不可分", "mi", "fen"),
    ("勉为其难", "mian", "nan"),
    ("面面俱到", "mian", "dao"),
    ("面红耳赤", "mian", "chi"),
    ("默默无闻", "mo", "wen"),
    ("墨守成规", "mo", "gui"),
    ("目不转睛", "mu", "jing"),
    ("沐浴春风", "mu", "feng"),
    # --- 耐 / 宁 / 浓 / 怒 / 鸟 / 念 ---
    ("耐人寻味", "nai", "wei"),
    ("宁静致远", "ning", "yuan"),
    ("浓墨重彩", "nong", "cai"),
    ("怒发冲冠", "nu", "guan"),
    ("鸟语花香", "niao", "xiang"),
    ("念念不忘", "nian", "wang"),
    # --- 抛 / 鹏 / 披 / 匹 / 破 / 扑 ---
    ("抛砖引玉", "pao", "yu"),
    ("鹏程万里", "peng", "li"),
    ("披荆斩棘", "pi", "ji"),
    ("匹夫有责", "pi", "ze"),
    ("破釜沉舟", "po", "zhou"),
    ("破镜重圆", "po", "yuan"),
    ("扑朔迷离", "pu", "li"),
    # --- 曲 / 取 / 去 / 燃 / 热 / 荣 / 容 / 如 / 入 / 瑞 / 若 ---
    ("曲径通幽", "qu", "you"),
    ("取长补短", "qu", "duan"),
    ("去伪存真", "qu", "zhen"),
    ("燃眉之急", "ran", "ji"),
    ("热火朝天", "re", "tian"),
    ("热情洋溢", "re", "yi"),
    ("荣华富贵", "rong", "gui"),
    ("容光焕发", "rong", "fa"),
    ("如鱼得水", "ru", "shui"),
    ("如虎添翼", "ru", "yi"),
    ("如愿以偿", "ru", "chang"),
    ("如沐春风", "ru", "feng"),
    ("入木三分", "ru", "fen"),
    ("瑞雪丰年", "rui", "nian"),
    ("若无其事", "ruo", "shi"),
    # --- 三 / 塞 / 舍 / 设 / 双 / 思 / 四 / 似 / 随 / 岁 / 谈 / 叹 / 桃 / 推 / 脱 ---
    ("三心二意", "san", "yi"),
    ("三思而行", "san", "xing"),
    ("三顾茅庐", "san", "lu"),
    ("塞翁失马", "sai", "ma"),
    ("舍己为人", "she", "ren"),
    ("设身处地", "she", "di"),
    ("双喜临门", "shuang", "men"),
    ("双管齐下", "shuang", "xia"),
    ("思前想后", "si", "hou"),
    ("四海为家", "si", "jia"),
    ("四面八方", "si", "fang"),
    ("似曾相识", "si", "shi"),
    ("随遇而安", "sui", "an"),
    ("随波逐流", "sui", "liu"),
    ("岁月如梭", "sui", "suo"),
    ("谈笑风生", "tan", "sheng"),
    ("叹为观止", "tan", "zhi"),
    ("桃李满门", "tao", "men"),
    ("推陈出新", "tui", "xin"),
    ("脱颖而出", "tuo", "chu"),
    # --- 望 / 忘 / 威 / 微 / 唯 / 温 / 文 / 闻 / 稳 / 卧 / 相 / 香 / 想 / 项 / 胸 / 虚 / 悬 / 寻 / 循 ---
    ("望梅止渴", "wang", "ke"),
    ("望眼欲穿", "wang", "chuan"),
    ("忘恩负义", "wang", "yi"),
    ("威风凛凛", "wei", "lin"),
    ("微不足道", "wei", "dao"),
    ("唯我独尊", "wei", "zun"),
    ("温故知新", "wen", "xin"),
    ("温柔敦厚", "wen", "hou"),
    ("文思泉涌", "wen", "yong"),
    ("闻鸡起舞", "wen", "wu"),
    ("稳操胜券", "wen", "quan"),
    ("卧薪尝胆", "wo", "dan"),
    ("相得益彰", "xiang", "zhang"),
    ("相辅相成", "xiang", "cheng"),
    ("相敬如宾", "xiang", "bin"),
    ("相濡以沫", "xiang", "mo"),
    ("香车宝马", "xiang", "ma"),
    ("想入非非", "xiang", "fei"),
    ("胸有成竹", "xiong", "zhu"),
    ("虚怀若谷", "xu", "gu"),
    ("悬梁刺股", "xuan", "gu"),
    ("寻根究底", "xun", "di"),
    ("循序渐进", "xun", "jin"),
    # --- 言 / 严 / 眼 / 扬 / 阳 / 养 / 遥 / 夜 / 叶 / 饮 / 引 / 迎 / 英 / 勇 / 永 / 展 / 斩 / 招 / 照 / 珠 / 竹 / 专 / 壮 / 追 / 卓 / 坐 / 左 ---
    ("言行一致", "yan", "zhi"),
    ("言简意赅", "yan", "gai"),
    ("严于律己", "yan", "ji"),
    ("眼花缭乱", "yan", "luan"),
    ("眼疾手快", "yan", "kuai"),
    ("扬眉吐气", "yang", "qi"),
    ("阳春白雪", "yang", "xue"),
    ("养精蓄锐", "yang", "rui"),
    ("遥遥领先", "yao", "xian"),
    ("夜以继日", "ye", "ri"),
    ("叶公好龙", "ye", "long"),
    ("饮水思源", "yin", "yuan"),
    ("引人入胜", "yin", "sheng"),
    ("迎刃而解", "ying", "jie"),
    ("英姿飒爽", "ying", "shuang"),
    ("勇往直前", "yong", "qian"),
    ("永垂不朽", "yong", "xiu"),
    ("展翅高飞", "zhan", "fei"),
    ("斩钉截铁", "zhan", "tie"),
    ("招财进宝", "zhao", "bao"),
    ("照本宣科", "zhao", "ke"),
    ("珠联璧合", "zhu", "he"),
    ("竹报平安", "zhu", "an"),
    ("专心致志", "zhuan", "zhi"),
    ("壮志凌云", "zhuang", "yun"),
    ("追本溯源", "zhui", "yuan"),
    ("卓尔不群", "zhuo", "qun"),
    ("坐井观天", "zuo", "tian"),
    ("左右逢源", "zuo", "yuan"),
    ("左顾右盼", "zuo", "pan"),
    # --- 补充高频连击过渡词 (Extra chain bridges) ---
    ("语出惊人", "yu", "ren"),
    ("鱼目混珠", "yu", "zhu"),
    ("画地为牢", "hua", "lao"),
    ("风卷残云", "feng", "yun"),
    ("云蒸霞蔚", "yun", "wei"),
    ("蔚为大观", "wei", "guan"),
    ("观者如堵", "guan", "du"),
    ("独善其身", "du", "shen"),
    ("深情厚谊", "shen", "yi"),
    ("意犹未尽", "yi", "jin"),
    ("尽职尽责", "jin", "ze"),
    ("责无旁贷", "ze", "dai"),
    ("代代相传", "dai", "chuan"),
    ("川流不息", "chuan", "xi"),
    ("息事宁人", "xi", "ren"),
    ("人各有志", "ren", "zhi"),
    ("志存高远", "zhi", "yuan"),
    ("远水近火", "yuan", "huo"),
    ("火中取栗", "huo", "li"),
    ("力不从心", "li", "xin"),
    ("心心相印", "xin", "yin"),
    ("音容笑貌", "yin", "mao"),
    ("貌合神离", "mao", "li"),
    ("离乡背井", "li", "jing"),
    ("井然有序", "jing", "xu"),
    ("栩栩如生", "xu", "sheng"),
    ("生生不息", "sheng", "xi"),
    ("喜笑颜开", "xi", "kai"),
    ("开诚布公", "kai", "gong"),
    ("公而忘私", "gong", "si"),
    ("丝丝入扣", "si", "kou"),
    ("口口相传", "kou", "chuan"),
    ("穿针引线", "chuan", "xian"),
    ("现身说法", "xian", "fa"),
    ("发号施令", "fa", "ling"),
    ("令人发指", "ling", "zhi"),
    ("指手画脚", "zhi", "jiao"),
    ("教学相长", "jiao", "zhang"),
    ("张灯结彩", "zhang", "cai"),
    ("彩云易散", "cai", "san"),
    ("散兵游勇", "san", "yong"),
    ("勇冠三军", "yong", "jun"),
    ("君子之交", "jun", "jiao"),
    ("交口称赞", "jiao", "zan"),
    ("赞不绝口", "zan", "kou"),
    ("口是心非", "kou", "fei"),
    ("飞沙走石", "fei", "shi"),
    ("石沉大海", "shi", "hai"),
    ("海晏河清", "hai", "qing"),
    ("清规戒律", "qing", "lv"),
    ("履险如夷", "lv", "yi"),
)

# Supplemental common CJK characters for homophone checks on user-supplied idioms
# outside the built-in bank (each value is a tuple of valid tone-stripped pinyins).
_EXTRA_CHAR_PINYINS: dict[str, tuple[str, ...]] = {
    "爱": ("ai",),
    "傲": ("ao",),
    "八": ("ba",),
    "拔": ("ba",),
    "霸": ("ba",),
    "班": ("ban",),
    "半": ("ban",),
    "邦": ("bang",),
    "包": ("bao",),
    "宝": ("bao",),
    "抱": ("bao",),
    "报": ("bao",),
    "暴": ("bao",),
    "本": ("ben",),
    "奔": ("ben",),
    "比": ("bi",),
    "笔": ("bi",),
    "边": ("bian",),
    "变": ("bian",),
    "表": ("biao",),
    "别": ("bie",),
    "宾": ("bin",),
    "波": ("bo",),
    "捕": ("bu",),
    "藏": ("cang", "zang"),
    "查": ("cha",),
    "差": ("cha", "chai", "ci"),
    "茶": ("cha",),
    "察": ("cha",),
    "长": ("chang", "zhang"),
    "尝": ("chang",),
    "场": ("chang",),
    "唱": ("chang",),
    "朝": ("zhao", "chao"),
    "尘": ("chen",),
    "称": ("cheng", "chen"),
    "吃": ("chi",),
    "池": ("chi",),
    "赤": ("chi",),
    "冲": ("chong",),
    "重": ("zhong", "chong"),
    "愁": ("chou",),
    "丑": ("chou",),
    "传": ("chuan", "zhuan"),
    "船": ("chuan",),
    "窗": ("chuang",),
    "创": ("chuang",),
    "吹": ("chui",),
    "垂": ("chui",),
    "纯": ("chun",),
    "词": ("ci",),
    "辞": ("ci",),
    "此": ("ci",),
    "次": ("ci",),
    "聪": ("cong",),
    "存": ("cun",),
    "答": ("da",),
    "带": ("dai",),
    "待": ("dai",),
    "单": ("dan", "shan"),
    "胆": ("dan",),
    "弹": ("dan", "tan"),
    "党": ("dang",),
    "挡": ("dang",),
    "到": ("dao",),
    "灯": ("deng",),
    "等": ("deng",),
    "低": ("di",),
    "敌": ("di",),
    "底": ("di",),
    "帝": ("di",),
    "第": ("di",),
    "电": ("dian",),
    "颠": ("dian",),
    "调": ("tiao", "diao"),
    "掉": ("diao",),
    "冬": ("dong",),
    "懂": ("dong",),
    "斗": ("dou",),
    "读": ("du",),
    "端": ("duan",),
    "短": ("duan",),
    "断": ("duan",),
    "对": ("dui",),
    "多": ("duo",),
    "夺": ("duo",),
    "恶": ("e", "wu"),
    "而": ("er",),
    "儿": ("er",),
    "二": ("er",),
    "凡": ("fan",),
    "防": ("fang",),
    "访": ("fang",),
    "分": ("fen",),
    "粉": ("fen",),
    "封": ("feng",),
    "凤": ("feng",),
    "佛": ("fo", "fu"),
    "夫": ("fu",),
    "扶": ("fu",),
    "服": ("fu",),
    "浮": ("fu",),
    "负": ("fu",),
    "复": ("fu",),
    "覆": ("fu",),
    "干": ("gan",),
    "赶": ("gan",),
    "敢": ("gan",),
    "钢": ("gang",),
    "歌": ("ge",),
    "格": ("ge",),
    "各": ("ge",),
    "更": ("geng",),
    "弓": ("gong",),
    "宫": ("gong",),
    "狗": ("gou",),
    "谷": ("gu",),
    "骨": ("gu",),
    "故": ("gu",),
    "挂": ("gua",),
    "怪": ("guai",),
    "官": ("guan",),
    "冠": ("guan",),
    "管": ("guan",),
    "贵": ("gui",),
    "滚": ("gun",),
    "害": ("hai",),
    "汉": ("han",),
    "行": ("xing", "hang"),
    "毫": ("hao",),
    "号": ("hao",),
    "黑": ("hei",),
    "恨": ("hen",),
    "红": ("hong",),
    "洪": ("hong",),
    "猴": ("hou",),
    "乎": ("hu",),
    "湖": ("hu",),
    "护": ("hu",),
    "坏": ("huai",),
    "环": ("huan",),
    "换": ("huan",),
    "幻": ("huan",),
    "荒": ("huang",),
    "黄": ("huang",),
    "慌": ("huang",),
    "灰": ("hui",),
    "会": ("hui", "kuai"),
    "婚": ("hun",),
    "魂": ("hun",),
    "混": ("hun",),
    "活": ("huo",),
    "机": ("ji",),
    "鸡": ("ji",),
    "击": ("ji",),
    "及": ("ji",),
    "吉": ("ji",),
    "即": ("ji",),
    "计": ("ji",),
    "记": ("ji",),
    "济": ("ji",),
    "加": ("jia",),
    "假": ("jia",),
    "价": ("jia",),
    "尖": ("jian",),
    "间": ("jian",),
    "艰": ("jian",),
    "减": ("jian",),
    "剪": ("jian",),
    "将": ("jiang",),
    "降": ("jiang", "xiang"),
    "交": ("jiao",),
    "骄": ("jiao",),
    "娇": ("jiao",),
    "角": ("jiao", "jue"),
    "狡": ("jiao",),
    "教": ("jiao",),
    "皆": ("jie",),
    "接": ("jie",),
    "街": ("jie",),
    "结": ("jie",),
    "解": ("jie", "xie"),
    "界": ("jie",),
    "借": ("jie",),
    "今": ("jin",),
    "紧": ("jin",),
    "禁": ("jin",),
    "经": ("jing",),
    "京": ("jing",),
    "敬": ("jing",),
    "镜": ("jing",),
    "酒": ("jiu",),
    "救": ("jiu",),
    "旧": ("jiu",),
    "就": ("jiu",),
    "居": ("ju",),
    "局": ("ju",),
    "巨": ("ju",),
    "句": ("ju",),
    "拒": ("ju",),
    "具": ("ju",),
    "决": ("jue",),
    "觉": ("jue", "jiao"),
    "军": ("jun",),
    "俊": ("jun",),
    "壳": ("qiao", "ke"),
    "客": ("ke",),
    "课": ("ke",),
    "肯": ("ken",),
    "恐": ("kong",),
    "控": ("kong",),
    "哭": ("ku",),
    "枯": ("ku",),
    "夸": ("kua",),
    "跨": ("kua",),
    "块": ("kuai",),
    "困": ("kun",),
    "阔": ("kuo",),
    "拉": ("la",),
    "懒": ("lan",),
    "狼": ("lang",),
    "乐": ("le", "yue"),
    "类": ("lei",),
    "累": ("lei",),
    "冷": ("leng",),
    "梨": ("li",),
    "里": ("li",),
    "丽": ("li",),
    "连": ("lian",),
    "联": ("lian",),
    "廉": ("lian",),
    "脸": ("lian",),
    "练": ("lian",),
    "凉": ("liang",),
    "亮": ("liang",),
    "量": ("liang",),
    "聊": ("liao",),
    "了": ("liao", "le"),
    "烈": ("lie",),
    "林": ("lin",),
    "邻": ("lin",),
    "令": ("ling",),
    "另": ("ling",),
    "留": ("liu",),
    "楼": ("lou",),
    "漏": ("lou",),
    "露": ("lu", "lou"),
    "鹿": ("lu",),
    "录": ("lu",),
    "陆": ("lu",),
    "乱": ("luan",),
    "略": ("lve",),
    "论": ("lun",),
    "罗": ("luo",),
    "旅": ("lv",),
    "律": ("lv",),
    "率": ("lv", "shuai"),
    "麻": ("ma",),
    "买": ("mai",),
    "卖": ("mai",),
    "迈": ("mai",),
    "慢": ("man",),
    "忙": ("mang",),
    "盲": ("mang",),
    "猫": ("mao",),
    "毛": ("mao",),
    "矛": ("mao",),
    "冒": ("mao",),
    "每": ("mei",),
    "迷": ("mi",),
    "谜": ("mi",),
    "蜜": ("mi",),
    "免": ("mian",),
    "苗": ("miao",),
    "灭": ("mie",),
    "命": ("ming",),
    "摸": ("mo",),
    "模": ("mo", "mu"),
    "魔": ("mo",),
    "末": ("mo",),
    "莫": ("mo",),
    "谋": ("mou",),
    "母": ("mu",),
    "木": ("mu",),
    "暮": ("mu",),
    "拿": ("na",),
    "男": ("nan",),
    "脑": ("nao",),
    "闹": ("nao",),
    "内": ("nei",),
    "能": ("neng",),
    "泥": ("ni",),
    "逆": ("ni",),
    "年": ("nian",),
    "牛": ("niu",),
    "扭": ("niu",),
    "农": ("nong",),
    "弄": ("nong",),
    "奴": ("nu",),
    "努": ("nu",),
    "女": ("nv",),
    "暖": ("nuan",),
    "偶": ("ou",),
    "爬": ("pa",),
    "怕": ("pa",),
    "拍": ("pai",),
    "排": ("pai",),
    "盘": ("pan",),
    "判": ("pan",),
    "盼": ("pan",),
    "旁": ("pang",),
    "跑": ("pao",),
    "陪": ("pei",),
    "配": ("pei",),
    "佩": ("pei",),
    "喷": ("pen",),
    "盆": ("pen",),
    "朋": ("peng",),
    "碰": ("peng",),
    "皮": ("pi",),
    "疲": ("pi",),
    "脾": ("pi",),
    "偏": ("pian",),
    "片": ("pian",),
    "飘": ("piao",),
    "拼": ("pin",),
    "贫": ("pin",),
    "品": ("pin",),
    "凭": ("ping",),
    "评": ("ping",),
    "瓶": ("ping",),
    "迫": ("po",),
    "普": ("pu",),
    "铺": ("pu",),
    "妻": ("qi",),
    "期": ("qi",),
    "欺": ("qi",),
    "棋": ("qi",),
    "弃": ("qi",),
    "器": ("qi",),
    "恰": ("qia",),
    "浅": ("qian",),
    "欠": ("qian",),
    "枪": ("qiang",),
    "强": ("qiang",),
    "墙": ("qiang",),
    "敲": ("qiao",),
    "巧": ("qiao",),
    "桥": ("qiao",),
    "切": ("qie",),
    "且": ("qie",),
    "窃": ("qie",),
    "侵": ("qin",),
    "穷": ("qiong",),
    "丘": ("qiu",),
    "球": ("qiu",),
    "区": ("qu",),
    "驱": ("qu",),
    "屈": ("qu",),
    "趣": ("qu",),
    "圈": ("quan",),
    "泉": ("quan",),
    "劝": ("quan",),
    "缺": ("que",),
    "却": ("que",),
    "确": ("que",),
    "鹊": ("que",),
    "染": ("ran",),
    "让": ("rang",),
    "饶": ("rao",),
    "绕": ("rao",),
    "惹": ("re",),
    "认": ("ren",),
    "扔": ("reng",),
    "仍": ("reng",),
    "融": ("rong",),
    "柔": ("rou",),
    "肉": ("rou",),
    "乳": ("ru",),
    "辱": ("ru",),
    "软": ("ruan",),
    "锐": ("rui",),
    "润": ("run",),
    "弱": ("ruo",),
    "撒": ("sa",),
    "洒": ("sa",),
    "赛": ("sai",),
    "桑": ("sang",),
    "丧": ("sang",),
    "扫": ("sao",),
    "色": ("se",),
    "森": ("sen",),
    "杀": ("sha",),
    "沙": ("sha",),
    "傻": ("sha",),
    "筛": ("shai",),
    "晒": ("shai",),
    "衫": ("shan",),
    "删": ("shan",),
    "伤": ("shang",),
    "商": ("shang",),
    "赏": ("shang",),
    "上": ("shang",),
    "尚": ("shang",),
    "烧": ("shao",),
    "少": ("shao",),
    "哨": ("shao",),
    "舌": ("she",),
    "蛇": ("she",),
    "射": ("she",),
    "涉": ("she",),
    "伸": ("shen",),
    "审": ("shen",),
    "慎": ("shen",),
    "渗": ("shen",),
    "省": ("xing", "sheng"),
    "圣": ("sheng",),
    "剩": ("sheng",),
    "失": ("shi",),
    "师": ("shi",),
    "施": ("shi",),
    "湿": ("shi",),
    "食": ("shi",),
    "识": ("shi",),
    "史": ("shi",),
    "使": ("shi",),
    "士": ("shi",),
    "市": ("shi",),
    "式": ("shi",),
    "示": ("shi",),
    "试": ("shi",),
    "适": ("shi",),
    "室": ("shi",),
    "释": ("shi",),
    "收": ("shou",),
    "寿": ("shou",),
    "受": ("shou",),
    "兽": ("shou",),
    "瘦": ("shou",),
    "疏": ("shu",),
    "舒": ("shu",),
    "输": ("shu",),
    "暑": ("shu",),
    "鼠": ("shu",),
    "属": ("shu",),
    "术": ("shu",),
    "述": ("shu",),
    "衰": ("shuai",),
    "摔": ("shuai",),
    "甩": ("shuai",),
    "帅": ("shuai",),
    "霜": ("shuang",),
    "爽": ("shuang",),
    "谁": ("shui",),
    "睡": ("shui",),
    "税": ("shui",),
    "说": ("shuo",),
    "私": ("si",),
    "死": ("si",),
    "寺": ("si",),
    "松": ("song",),
    "送": ("song",),
    "颂": ("song",),
    "搜": ("sou",),
    "苏": ("su",),
    "俗": ("su",),
    "诉": ("su",),
    "肃": ("su",),
    "素": ("su",),
    "速": ("su",),
    "宿": ("su", "xiu"),
    "酸": ("suan",),
    "算": ("suan",),
    "虽": ("sui",),
    "碎": ("sui",),
    "损": ("sun",),
    "笋": ("sun",),
    "缩": ("suo",),
    "所": ("suo",),
    "锁": ("suo",),
    "他": ("ta",),
    "踏": ("ta",),
    "台": ("tai",),
    "抬": ("tai",),
    "太": ("tai",),
    "泰": ("tai",),
    "态": ("tai",),
    "贪": ("tan",),
    "坦": ("tan",),
    "炭": ("tan",),
    "探": ("tan",),
    "汤": ("tang",),
    "堂": ("tang",),
    "躺": ("tang",),
    "涛": ("tao",),
    "逃": ("tao",),
    "陶": ("tao",),
    "淘": ("tao",),
    "讨": ("tao",),
    "套": ("tao",),
    "特": ("te",),
    "疼": ("teng",),
    "腾": ("teng",),
    "梯": ("ti",),
    "提": ("ti",),
    "题": ("ti",),
    "体": ("ti",),
    "替": ("ti",),
    "田": ("tian",),
    "挑": ("tiao",),
    "条": ("tiao",),
    "跳": ("tiao",),
    "贴": ("tie",),
    "厅": ("ting",),
    "庭": ("ting",),
    "痛": ("tong",),
    "偷": ("tou",),
    "头": ("tou",),
    "投": ("tou",),
    "透": ("tou",),
    "突": ("tu",),
    "图": ("tu",),
    "徒": ("tu",),
    "涂": ("tu",),
    "途": ("tu",),
    "土": ("tu",),
    "吐": ("tu",),
    "兔": ("tu",),
    "团": ("tuan",),
    "退": ("tui",),
    "吞": ("tun",),
    "托": ("tuo",),
    "拖": ("tuo",),
    "妥": ("tuo",),
    "挖": ("wa",),
    "蛙": ("wa",),
    "瓦": ("wa",),
    "歪": ("wai",),
    "外": ("wai",),
    "弯": ("wan",),
    "湾": ("wan",),
    "晚": ("wan",),
    "碗": ("wan",),
    "挽": ("wan",),
    "汪": ("wang",),
    "亡": ("wang",),
    "王": ("wang",),
    "网": ("wang",),
    "往": ("wang",),
    "旺": ("wang",),
    "危": ("wei",),
    "为": ("wei",),
    "围": ("wei",),
    "违": ("wei",),
    "维": ("wei",),
    "伟": ("wei",),
    "伪": ("wei",),
    "尾": ("wei",),
    "委": ("wei",),
    "卫": ("wei",),
    "未": ("wei",),
    "位": ("wei",),
    "味": ("wei",),
    "畏": ("wei",),
    "胃": ("wei",),
    "慰": ("wei",),
    "问": ("wen",),
    "纹": ("wen",),
    "翁": ("weng",),
    "我": ("wo",),
    "握": ("wo",),
    "乌": ("wu",),
    "污": ("wu",),
    "屋": ("wu",),
    "吴": ("wu",),
    "午": ("wu",),
    "武": ("wu",),
    "舞": ("wu",),
    "务": ("wu",),
    "悟": ("wu",),
    "雾": ("wu",),
    "误": ("wu",),
    "夕": ("xi",),
    "吸": ("xi",),
    "希": ("xi",),
    "昔": ("xi",),
    "溪": ("xi",),
    "稀": ("xi",),
    "习": ("xi",),
    "席": ("xi",),
    "袭": ("xi",),
    "洗": ("xi",),
    "戏": ("xi",),
    "系": ("xi", "ji"),
    "隙": ("xi",),
    "下": ("xia",),
    "吓": ("xia", "he"),
    "夏": ("xia",),
    "狭": ("xia",),
    "霞": ("xia",),
    "闲": ("xian",),
    "弦": ("xian",),
    "贤": ("xian",),
    "咸": ("xian",),
    "嫌": ("xian",),
    "险": ("xian",),
    "现": ("xian",),
    "限": ("xian",),
    "线": ("xian",),
    "献": ("xian",),
    "乡": ("xiang",),
    "详": ("xiang",),
    "祥": ("xiang",),
    "享": ("xiang",),
    "响": ("xiang",),
    "向": ("xiang",),
    "巷": ("xiang",),
    "象": ("xiang",),
    "像": ("xiang",),
    "消": ("xiao",),
    "宵": ("xiao",),
    "销": ("xiao",),
    "肖": ("xiao",),
    "效": ("xiao",),
    "孝": ("xiao",),
    "校": ("xiao", "jiao"),
    "些": ("xie",),
    "歇": ("xie",),
    "协": ("xie",),
    "邪": ("xie",),
    "斜": ("xie",),
    "谐": ("xie",),
    "携": ("xie",),
    "写": ("xie",),
    "泄": ("xie",),
    "卸": ("xie",),
    "谢": ("xie",),
    "懈": ("xie",),
    "辛": ("xin",),
    "薪": ("xin",),
    "星": ("xing",),
    "醒": ("xing",),
    "兴": ("xing",),
    "刑": ("xing",),
    "型": ("xing",),
    "性": ("xing",),
    "姓": ("xing",),
    "凶": ("xiong",),
    "兄": ("xiong",),
    "雄": ("xiong",),
    "熊": ("xiong",),
    "休": ("xiu",),
    "修": ("xiu",),
    "羞": ("xiu",),
    "朽": ("xiu",),
    "秀": ("xiu",),
    "绣": ("xiu",),
    "袖": ("xiu",),
    "须": ("xu",),
    "需": ("xu",),
    "徐": ("xu",),
    "许": ("xu",),
    "序": ("xu",),
    "叙": ("xu",),
    "蓄": ("xu",),
    "续": ("xu",),
    "宣": ("xuan",),
    "轩": ("xuan",),
    "旋": ("xuan",),
    "选": ("xuan",),
    "炫": ("xuan",),
    "削": ("xue", "xiao"),
    "穴": ("xue",),
    "寻": ("xun",),
    "巡": ("xun",),
    "询": ("xun",),
    "训": ("xun",),
    "讯": ("xun",),
    "迅": ("xun",),
    "压": ("ya",),
    "鸦": ("ya",),
    "鸭": ("ya",),
    "牙": ("ya",),
    "芽": ("ya",),
    "崖": ("ya",),
    "涯": ("ya",),
    "哑": ("ya",),
    "雅": ("ya",),
    "亚": ("ya",),
    "烟": ("yan",),
    "淹": ("yan",),
    "延": ("yan",),
    "沿": ("yan",),
    "炎": ("yan",),
    "研": ("yan",),
    "盐": ("yan",),
    "颜": ("yan",),
    "掩": ("yan",),
    "演": ("yan",),
    "厌": ("yan",),
    "宴": ("yan",),
    "艳": ("yan",),
    "验": ("yan",),
    "雁": ("yan",),
    "燕": ("yan",),
    "央": ("yang",),
    "殃": ("yang",),
    "秧": ("yang",),
    "羊": ("yang",),
    "洋": ("yang",),
    "仰": ("yang",),
    "样": ("yang",),
    "妖": ("yao",),
    "腰": ("yao",),
    "邀": ("yao",),
    "摇": ("yao",),
    "咬": ("yao",),
    "药": ("yao",),
    "要": ("yao",),
    "耀": ("yao",),
    "爷": ("ye",),
    "野": ("ye",),
    "业": ("ye",),
    "页": ("ye",),
    "液": ("ye",),
    "衣": ("yi",),
    "医": ("yi",),
    "宜": ("yi",),
    "移": ("yi",),
    "遗": ("yi",),
    "疑": ("yi",),
    "仪": ("yi",),
    "已": ("yi",),
    "乙": ("yi",),
    "蚁": ("yi",),
    "倚": ("yi",),
    "艺": ("yi",),
    "忆": ("yi",),
    "议": ("yi",),
    "亦": ("yi",),
    "役": ("yi",),
    "译": ("yi",),
    "疫": ("yi",),
    "益": ("yi",),
    "逸": ("yi",),
    "毅": ("yi",),
    "翼": ("yi",),
    "因": ("yin",),
    "阴": ("yin",),
    "音": ("yin",),
    "姻": ("yin",),
    "银": ("yin",),
    "隐": ("yin",),
    "印": ("yin",),
    "应": ("ying",),
    "鹰": ("ying",),
    "盈": ("ying",),
    "营": ("ying",),
    "萤": ("ying",),
    "赢": ("ying",),
    "影": ("ying",),
    "映": ("ying",),
    "硬": ("ying",),
    "拥": ("yong",),
    "庸": ("yong",),
    "咏": ("yong",),
    "泳": ("yong",),
    "涌": ("yong",),
    "用": ("yong",),
    "忧": ("you",),
    "幽": ("you",),
    "尤": ("you",),
    "由": ("you",),
    "邮": ("you",),
    "犹": ("you",),
    "油": ("you",),
    "友": ("you",),
    "又": ("you",),
    "右": ("you",),
    "幼": ("you",),
    "诱": ("you",),
    "于": ("yu",),
    "余": ("yu",),
    "娱": ("yu",),
    "渔": ("yu",),
    "愉": ("yu",),
    "与": ("yu",),
    "宇": ("yu",),
    "予": ("yu",),
    "域": ("yu",),
    "育": ("yu",),
    "浴": ("yu",),
    "预": ("yu",),
    "御": ("yu",),
    "愈": ("yu",),
    "遇": ("yu",),
    "喻": ("yu",),
    "誉": ("yu",),
    "冤": ("yuan",),
    "元": ("yuan",),
    "园": ("yuan",),
    "员": ("yuan",),
    "圆": ("yuan",),
    "援": ("yuan",),
    "怨": ("yuan",),
    "院": ("yuan",),
    "愿": ("yuan",),
    "约": ("yue",),
    "阅": ("yue",),
    "匀": ("yun",),
    "允": ("yun",),
    "陨": ("yun",),
    "蕴": ("yun",),
    "杂": ("za",),
    "灾": ("zai",),
    "栽": ("zai",),
    "宰": ("zai",),
    "载": ("zai",),
    "再": ("zai",),
    "在": ("zai",),
    "赞": ("zan",),
    "暂": ("zan",),
    "脏": ("zang",),
    "葬": ("zang",),
    "遭": ("zao",),
    "糟": ("zao",),
    "早": ("zao",),
    "枣": ("zao",),
    "澡": ("zao",),
    "躁": ("zao",),
    "造": ("zao",),
    "责": ("ze",),
    "择": ("ze",),
    "泽": ("ze",),
    "贼": ("zei",),
    "怎": ("zen",),
    "增": ("zeng",),
    "赠": ("zeng",),
    "扎": ("zha",),
    "诈": ("zha",),
    "摘": ("zhai",),
    "窄": ("zhai",),
    "债": ("zhai",),
    "沾": ("zhan",),
    "占": ("zhan",),
    "战": ("zhan",),
    "站": ("zhan",),
    "张": ("zhang",),
    "章": ("zhang",),
    "掌": ("zhang",),
    "涨": ("zhang",),
    "丈": ("zhang",),
    "仗": ("zhang",),
    "帐": ("zhang",),
    "障": ("zhang",),
    "找": ("zhao",),
    "沼": ("zhao",),
    "召": ("zhao",),
    "兆": ("zhao",),
    "赵": ("zhao",),
    "遮": ("zhe",),
    "折": ("zhe", "she"),
    "哲": ("zhe",),
    "者": ("zhe",),
    "这": ("zhe",),
    "珍": ("zhen",),
    "侦": ("zhen",),
    "枕": ("zhen",),
    "阵": ("zhen",),
    "镇": ("zhen",),
    "征": ("zheng",),
    "挣": ("zheng",),
    "睁": ("zheng",),
    "政": ("zheng",),
    "证": ("zheng",),
    "郑": ("zheng",),
    "之": ("zhi",),
    "支": ("zhi",),
    "只": ("zhi",),
    "织": ("zhi",),
    "枝": ("zhi",),
    "芝": ("zhi",),
    "值": ("zhi",),
    "职": ("zhi",),
    "植": ("zhi",),
    "止": ("zhi",),
    "旨": ("zhi",),
    "制": ("zhi",),
    "质": ("zhi",),
    "治": ("zhi",),
    "致": ("zhi",),
    "置": ("zhi",),
    "掷": ("zhi",),
    "钟": ("zhong",),
    "衷": ("zhong",),
    "种": ("zhong",),
    "肿": ("zhong",),
    "仲": ("zhong",),
    "舟": ("zhou",),
    "周": ("zhou",),
    "州": ("zhou",),
    "洲": ("zhou",),
    "昼": ("zhou",),
    "骤": ("zhou",),
    "朱": ("zhu",),
    "诸": ("zhu",),
    "猪": ("zhu",),
    "逐": ("zhu",),
    "烛": ("zhu",),
    "主": ("zhu",),
    "煮": ("zhu",),
    "嘱": ("zhu",),
    "助": ("zhu",),
    "住": ("zhu",),
    "注": ("zhu",),
    "驻": ("zhu",),
    "柱": ("zhu",),
    "祝": ("zhu",),
    "著": ("zhu",),
    "筑": ("zhu",),
    "铸": ("zhu",),
    "抓": ("zhua",),
    "爪": ("zhao", "zhua"),
    "砖": ("zhuan",),
    "转": ("zhuan",),
    "赚": ("zhuan",),
    "妆": ("zhuang",),
    "庄": ("zhuang",),
    "装": ("zhuang",),
    "撞": ("zhuang",),
    "状": ("zhuang",),
    "坠": ("zhui",),
    "准": ("zhun",),
    "捉": ("zhuo",),
    "桌": ("zhuo",),
    "拙": ("zhuo",),
    "灼": ("zhuo",),
    "浊": ("zhuo",),
    "着": ("zhao", "zhuo"),
    "资": ("zi",),
    "姿": ("zi",),
    "滋": ("zi",),
    "子": ("zi",),
    "仔": ("zi", "zai"),
    "宗": ("zong",),
    "综": ("zong",),
    "踪": ("zong",),
    "总": ("zong",),
    "纵": ("zong",),
    "走": ("zou",),
    "奏": ("zou",),
    "租": ("zu",),
    "足": ("zu",),
    "卒": ("zu",),
    "族": ("zu",),
    "阻": ("zu",),
    "组": ("zu",),
    "祖": ("zu",),
    "钻": ("zuan",),
    "嘴": ("zui",),
    "最": ("zui",),
    "罪": ("zui",),
    "醉": ("zui",),
    "尊": ("zun",),
    "遵": ("zun",),
    "作": ("zuo",),
    "座": ("zuo",),
    "做": ("zuo",),
}


def _build_char_pinyin_map() -> dict[str, tuple[str, ...]]:
    merged: dict[str, list[str]] = {}
    for ch, pys in _EXTRA_CHAR_PINYINS.items():
        merged[ch] = list(dict.fromkeys(pys))
    for idiom, first_py, last_py in BUILTIN_IDIOMS:
        for ch, py in ((idiom[0], first_py), (idiom[-1], last_py)):
            bucket = merged.setdefault(ch, [])
            if py not in bucket:
                bucket.append(py)
    return {ch: tuple(pys) for ch, pys in merged.items()}


CHAR_PINYIN_MAP: dict[str, tuple[str, ...]] = _build_char_pinyin_map()
BUILTIN_IDIOM_BY_TEXT: dict[str, tuple[str, str]] = {
    idiom: (first_py, last_py) for idiom, first_py, last_py in BUILTIN_IDIOMS
}

# ---------------------------------------------------------------------------
# Built-in 24 classical Feihualing themes (every sample line strictly contains
# its exact keyword!)
# ---------------------------------------------------------------------------

BUILTIN_FEIHUALING_THEMES: tuple[dict[str, Any], ...] = (
    {
        "id": "fh_yue",
        "kind": "theme",
        "keyword": "月",
        "title": "明月清辉",
        "description": "古今咏月名句不胜枚举，温润如水。",
        "sample_lines": [
            "举头望明月，低头思故乡。",
            "海上生明月，天涯共此时。",
            "明月几时有，把酒问青天。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_hua",
        "kind": "theme",
        "keyword": "花",
        "title": "落花芳菲",
        "description": "满纸花香，最经典的风雅飞花令。",
        "sample_lines": [
            "夜来风雨声，花落知多少。",
            "人面不知何处去，桃花依旧笑春风。",
            "忽如一夜春风来，千树万树梨花开。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_xing",
        "kind": "theme",
        "keyword": "星",
        "title": "星河烂漫",
        "description": "星辰大海与满船清梦，浪漫值拉满。",
        "sample_lines": [
            "醉后不知天在水，满船清梦压星河。",
            "危楼高百尺，手可摘星辰。",
            "昨夜星辰昨夜风，画楼西畔桂堂东。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_feng",
        "kind": "theme",
        "keyword": "风",
        "title": "清风徐来",
        "description": "春风秋风长风晚风，气韵最灵动。",
        "sample_lines": [
            "不知细叶谁裁出，二月春风似剪刀。",
            "长风破浪会有时，直挂云帆济沧海。",
            "随风潜入夜，润物细无声。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_xue",
        "kind": "theme",
        "keyword": "雪",
        "title": "飞雪琼枝",
        "description": "清冽孤绝又自带浪漫滤镜的雪之令。",
        "sample_lines": [
            "孤舟蓑笠翁，独钓寒江雪。",
            "窗含西岭千秋雪，门泊东吴万里船。",
            "柴门闻犬吠，风雪夜归人。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_ye",
        "kind": "theme",
        "keyword": "夜",
        "title": "夜色温柔",
        "description": "适合深夜闲聊对句的静谧诗意令。",
        "sample_lines": [
            "随风潜入夜，润物细无声。",
            "姑苏城外寒山寺，夜半钟声到客船。",
            "夜来风雨声，花落知多少。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_meng",
        "kind": "theme",
        "keyword": "梦",
        "title": "浮生一梦",
        "description": "如梦似幻，缠绵又奇谲的梦境诗句。",
        "sample_lines": [
            "醉后不知天在水，满船清梦压星河。",
            "庄生晓梦迷蝴蝶，望帝春心托杜鹃。",
            "铁马冰河入梦来。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_xin",
        "kind": "theme",
        "keyword": "心",
        "title": "心有灵犀",
        "description": "直抒胸臆、深情细腻的心字令。",
        "sample_lines": [
            "身无彩凤双飞翼，心有灵犀一点通。",
            "洛阳亲友如相问，一片冰心在玉壶。",
            "愿得一心人，白头不相离。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_guang",
        "kind": "theme",
        "keyword": "光",
        "title": "流光溢彩",
        "description": "春光月光浮光流光，明亮通透。",
        "sample_lines": [
            "床前明月光，疑是地上霜。",
            "浮光跃金，静影沉璧。",
            "等闲识得东风面，万紫千红总是春光。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_hai",
        "kind": "theme",
        "keyword": "海",
        "title": "沧海横流",
        "description": "胸怀天地、壮阔辽远的海字令。",
        "sample_lines": [
            "海上生明月，天涯共此时。",
            "曾经沧海难为水，除却巫山不是云。",
            "海内存知己，天涯若比邻。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_chun",
        "kind": "theme",
        "keyword": "春",
        "title": "春风得意",
        "description": "生机盎然、明媚温柔的春字令。",
        "sample_lines": [
            "春眠不觉晓，处处闻啼鸟。",
            "好雨知时节，当春乃发生。",
            "春风又绿江南岸，明月何时照我还。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_jiu",
        "kind": "theme",
        "keyword": "酒",
        "title": "把酒言欢",
        "description": "豪情与微醺并存，诗仙最爱的一令。",
        "sample_lines": [
            "劝君更尽一杯酒，西出阳关无故人。",
            "明月几时有，把酒问青天。",
            "晚来天欲雪，能饮一杯无，且共樽前酒。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_shan",
        "kind": "theme",
        "keyword": "山",
        "title": "青山如画",
        "description": "雄奇与淡远兼具的山水诗卷。",
        "sample_lines": [
            "会当凌绝顶，一览众山小。",
            "空山新雨后，天气晚来秋。",
            "两岸猿声啼不住，轻舟已过万重山。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_shui",
        "kind": "theme",
        "keyword": "水",
        "title": "流水知音",
        "description": "灵动婉转，从春水到秋水皆成绝唱。",
        "sample_lines": [
            "问君能有几多愁，恰似一江春水向东流。",
            "行到水穷处，坐看云起时。",
            "桃花潭水深千尺，不及汪伦送我情。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_yun",
        "kind": "theme",
        "keyword": "云",
        "title": "行云流水",
        "description": "飘逸自在，自带仙气与松弛感。",
        "sample_lines": [
            "行到水穷处，坐看云起时。",
            "只在此山中，云深不知处。",
            "众鸟高飞尽，孤云独去闲。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_yu",
        "kind": "theme",
        "keyword": "雨",
        "title": "烟雨江南",
        "description": "细雨骤雨夜雨春雨，氛围感一绝。",
        "sample_lines": [
            "空山新雨后，天气晚来秋。",
            "清明时节雨纷纷，路上行人欲断魂。",
            "君问归期未有期，巴山夜雨涨秋池。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_qiu",
        "kind": "theme",
        "keyword": "秋",
        "title": "秋意阑珊",
        "description": "既有清朗高远，也有思念绵长。",
        "sample_lines": [
            "自古逢秋悲寂寥，我言秋日胜春朝。",
            "空山新雨后，天气晚来秋。",
            "银烛秋光冷画屏，轻罗小扇扑流萤。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_deng",
        "kind": "theme",
        "keyword": "灯",
        "title": "灯火阑珊",
        "description": "万家灯火与孤灯夜读，温暖治愈。",
        "sample_lines": [
            "众里寻他千百度，蓦然回首，那人却在，灯火阑珊处。",
            "醉里挑灯看剑，梦回吹角连营。",
            "有约不来过夜半，闲敲棋子落灯花。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_jiang",
        "kind": "theme",
        "keyword": "江",
        "title": "大江东去",
        "description": "豪迈奔涌或江南温柔，气象万千。",
        "sample_lines": [
            "大江东去，浪淘尽，千古风流人物。",
            "日出江花红胜火，春来江水绿如蓝。",
            "春江潮水连海平，海上明月共潮生。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_hong",
        "kind": "theme",
        "keyword": "红",
        "title": "红豆相思",
        "description": "一抹亮色点染古今诗词名篇。",
        "sample_lines": [
            "红豆生南国，春来发几枝。",
            "日出江花红胜火，春来江水绿如蓝。",
            "接天莲叶无穷碧，映日荷花别样红。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_liu",
        "kind": "theme",
        "keyword": "柳",
        "title": "杨柳依依",
        "description": "折柳送别与春堤拂绿，雅致悠长。",
        "sample_lines": [
            "昔我往矣，杨柳依依。",
            "渭城朝雨浥轻尘，客舍青青柳色新。",
            "山重水复疑无路，柳暗花明又一村。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_yan",
        "kind": "theme",
        "keyword": "燕",
        "title": "旧时王谢",
        "description": "春燕归来，轻巧灵动又有岁月感。",
        "sample_lines": [
            "无可奈何花落去，似曾相识燕归来。",
            "旧时王谢堂前燕，飞入寻常百姓家。",
            "几处早莺争暖树，谁家新燕啄春泥。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_jian",
        "kind": "theme",
        "keyword": "剑",
        "title": "剑气如虹",
        "description": "少年意气与江湖侠客专属飞花令。",
        "sample_lines": [
            "十年磨一剑，霜刃未曾试。",
            "醉里挑灯看剑，梦回吹角连营。",
            "停杯投箸不能食，拔剑四顾心茫然。",
        ],
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "fh_cha",
        "kind": "theme",
        "keyword": "茶",
        "title": "一盏清茶",
        "description": "松风煮茶、闲话人间，雅致舒心。",
        "sample_lines": [
            "寒夜客来茶当酒，竹炉汤沸火初红。",
            "休对故人思故国，且将新火试新茶。",
            "被酒莫惊春睡重，赌书消得泼茶香。",
        ],
        "builtin": True,
        "enabled": True,
    },
)


class IdiomRelayGame(BaseChatGame):
    """Chat-native Idiom Relay & Feihualing Poetry Arena with 3-HP duel & private scoping."""

    descriptor = ChatGameDescriptor(
        game_id="idiom_relay",
        name="成语接龙·飞花令",
        tagline="四字成语精准/谐音接龙与古诗词飞花令双模擂台，3血拉锯拼连击",
        description=(
            "纯聊天双向成语接龙与飞花令擂台。内置 950+ 精准拼音四字成语库与 24 个古典飞花令主题，"
            "支持精准字/谐音放水切换、双方 3 颗心血量拉锯、重复词句拦截、自然聊天自动记分，"
            "以及支持私聊定向可见的自定义起手成语与飞花令词包。"
        ),
        category="word_relay",
        icon="scroll",
        tool_name="game_companion_chat_game",
        commands=("/game 接龙", "/game 成语接龙", "/game 飞花令"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        default_homophone: bool = False,
        round_ttl_seconds: int = _DEFAULT_ROUND_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.default_homophone = bool(default_homophone)
        self.round_ttl_seconds = max(300, int(round_ttl_seconds))

        self._builtin_theme_ids: set[str] = {t["id"] for t in BUILTIN_FEIHUALING_THEMES}
        # Unified custom items dict: id -> custom idiom or custom theme
        self._custom_items: dict[str, dict[str, Any]] = {}
        self._rounds: dict[str, dict[str, Any]] = {}
        self._conv_stats: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_matches": 0,
            "idiom_matches": 0,
            "feihualing_matches": 0,
            "total_entries": 0,
            "total_stalls": 0,
            "user_wins": 0,
            "bot_wins": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "default_homophone" in settings:
                self.default_homophone = bool(settings["default_homophone"])
            if "round_ttl_seconds" in settings:
                try:
                    self.round_ttl_seconds = max(300, int(settings["round_ttl_seconds"]))
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Pinyin lookup helpers
    # ------------------------------------------------------------------

    def get_char_pinyins(self, ch: str) -> tuple[str, ...]:
        """Return all known tone-stripped Hanyu Pinyin readings for a single CJK char."""
        if not ch or len(ch) != 1:
            return ()
        return CHAR_PINYIN_MAP.get(ch, ())

    def get_idiom_pinyins(
        self, idiom: str, conv: ChatConversation | None = None
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Return ``(first_char_pinyins, last_char_pinyins)`` for a 4-char idiom."""
        clean = str(idiom or "").strip()
        if len(clean) != 4:
            return (), ()
        # 1. Exact built-in idiom takes priority (context-accurate for polyphones)
        builtin = BUILTIN_IDIOM_BY_TEXT.get(clean)
        if builtin is not None:
            return (builtin[0],), (builtin[1],)
        # 2. Visible custom idiom if present
        with self._lock:
            for item in self._custom_items.values():
                if (
                    item.get("kind") == "idiom"
                    and item.get("enabled", True) is not False
                    and item.get("idiom") == clean
                    and is_target_visible(item.get("private_targets"), conv)
                ):
                    fp = _normalize_pinyin(item.get("first_pinyin"))
                    lp = _normalize_pinyin(item.get("last_pinyin"))
                    f_tuple = (fp,) if fp else self.get_char_pinyins(clean[0])
                    l_tuple = (lp,) if lp else self.get_char_pinyins(clean[-1])
                    return f_tuple, l_tuple
        # 3. General character-level fallback
        return self.get_char_pinyins(clean[0]), self.get_char_pinyins(clean[-1])

    def _primary_pinyin(self, ch: str, explicit: str = "") -> str:
        norm = _normalize_pinyin(explicit)
        if norm:
            return norm
        pys = self.get_char_pinyins(ch)
        return pys[0] if pys else ""

    # ------------------------------------------------------------------
    # Admin custom item CRUD & strict private_targets visibility
    # ------------------------------------------------------------------

    def _validate_custom_item(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义词库项必须是对象。")  # noqa: TRY004
        raw_kind = str(raw.get("kind") or raw.get("item_type") or "").strip().lower()
        if not raw_kind:
            if raw.get("keyword") or raw.get("theme"):
                raw_kind = "theme"
            else:
                raw_kind = "idiom"
        if raw_kind not in {"idiom", "theme"}:
            raise ValueError(f"不支持的自定义类型：{raw_kind}（仅支持 idiom / theme）")

        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        raw_id = _clean(raw.get("id") or raw.get("item_id"), 48)

        if raw_kind == "idiom":
            idiom = _STRIP_PUNCT_RE.sub("", str(raw.get("idiom") or raw.get("word") or "")).strip()
            if not _FOUR_CJK_RE.match(idiom):
                raise ValueError("自定义成语必须是 4 个纯中文汉字。")
            if len(set(idiom)) == 1:
                raise ValueError("自定义成语不能由四个完全相同的字组成。")
            first_py = _normalize_pinyin(raw.get("first_pinyin"))
            last_py = _normalize_pinyin(raw.get("last_pinyin"))
            if not first_py:
                first_py = self._primary_pinyin(idiom[0])
            if not last_py:
                last_py = self._primary_pinyin(idiom[-1])
            item_id = raw_id or f"ci_{secrets.token_hex(4)}"
            category = _clean(raw.get("category"), 24) or "custom"
            return {
                "id": item_id,
                "kind": "idiom",
                "idiom": idiom,
                "first_pinyin": first_py,
                "last_pinyin": last_py,
                "category": category,
                "private_targets": private_targets,
                "enabled": enabled,
                "builtin": False,
            }

        # kind == "theme"
        keyword = _clean(raw.get("keyword") or raw.get("theme"), 8)
        if not keyword:
            raise ValueError("自定义飞花令关键字不能为空（1-8 个字符）。")
        title = _clean(raw.get("title"), 32) or f"「{keyword}」字飞花令"
        description = _clean(raw.get("description"), 120) or f"围绕关键字「{keyword}」轮流对句。"
        raw_samples = raw.get("sample_lines")
        sample_lines: list[str] = []
        if isinstance(raw_samples, str):
            parts = [s.strip() for s in re.split(r"[\r\n|｜]+", raw_samples) if s.strip()]
        elif isinstance(raw_samples, (list, tuple)):
            parts = [str(s or "").strip() for s in raw_samples if str(s or "").strip()]
        else:
            parts = []
        for line in parts[:8]:
            clean_line = _clean(line, 120)
            if clean_line and keyword.lower() in clean_line.lower():
                sample_lines.append(clean_line)
        item_id = raw_id or f"ct_{secrets.token_hex(4)}"
        if item_id in self._builtin_theme_ids:
            raise ValueError(f"自定义主题 ID「{item_id}」与内置飞花令主题冲突，请更换 ID。")
        return {
            "id": item_id,
            "kind": "theme",
            "keyword": keyword,
            "title": title,
            "description": description,
            "sample_lines": sample_lines,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_item(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Create or update a custom starter idiom or feihualing theme with ``private_targets``."""
        item = self._validate_custom_item(payload)
        iid = item["id"]
        with self._lock:
            if iid not in self._custom_items and len(self._custom_items) >= _MAX_CUSTOM_ITEMS:
                raise ValueError(f"自定义成语/主题数量已达上限（{_MAX_CUSTOM_ITEMS} 条）。")
            self._custom_items[iid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_item(self, item_id: str) -> bool:
        """Delete a custom starter idiom or feihualing theme by ID."""
        iid = str(item_id or "").strip()
        with self._lock:
            if iid not in self._custom_items:
                raise ValueError(f"找不到自定义词条：{iid}")
            del self._custom_items[iid]
            self._save_locked()
            return True

    def _visible_custom_idioms_locked(
        self, conv: ChatConversation | None
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in self._custom_items.values():
            if item.get("kind") != "idiom":
                continue
            if item.get("enabled", True) is False:
                continue
            if not is_target_visible(item.get("private_targets"), conv):
                continue
            out.append(deepcopy(item))
        return out

    def visible_idioms(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        """Return all starter idioms visible in ``conv`` (built-in + visible custom items)."""
        with self._lock:
            out: list[dict[str, Any]] = [
                {
                    "id": f"bi_{idx:03d}",
                    "kind": "idiom",
                    "idiom": text,
                    "first_pinyin": fp,
                    "last_pinyin": lp,
                    "category": "builtin",
                    "private_targets": [],
                    "enabled": True,
                    "builtin": True,
                }
                for idx, (text, fp, lp) in enumerate(BUILTIN_IDIOMS, start=1)
            ]
            out.extend(self._visible_custom_idioms_locked(conv))
            return out

    def visible_themes(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        """Return all Feihualing themes visible in ``conv`` (built-in + visible custom themes)."""
        with self._lock:
            out: list[dict[str, Any]] = []
            for theme in BUILTIN_FEIHUALING_THEMES:
                copied = deepcopy(theme)
                copied["private_targets"] = []
                out.append(copied)
            for item in self._custom_items.values():
                if item.get("kind") != "theme":
                    continue
                if item.get("enabled", True) is False:
                    continue
                if not is_target_visible(item.get("private_targets"), conv):
                    continue
                out.append(deepcopy(item))
            return out

    # ------------------------------------------------------------------
    # Chain matching & suggestions
    # ------------------------------------------------------------------

    def _pick_seed_idiom_locked(
        self,
        conv: ChatConversation,
        *,
        exclude: set[str] | None = None,
        prefer_custom: bool = False,
    ) -> tuple[str, str, str]:
        excluded = exclude or set()
        visible = self.visible_idioms(conv)
        first_chars = {entry["idiom"][0] for entry in visible if entry["idiom"] not in excluded}
        first_pinyins = {
            entry["first_pinyin"]
            for entry in visible
            if entry["idiom"] not in excluded and entry.get("first_pinyin")
        }
        custom_candidates = [
            e for e in visible if not e["builtin"] and e["idiom"] not in excluded
        ]
        if prefer_custom and custom_candidates:
            chosen = self._rng.choice(custom_candidates)
            return chosen["idiom"], chosen["first_pinyin"], chosen["last_pinyin"]

        chainable = [
            e
            for e in visible
            if e["idiom"] not in excluded
            and (e["idiom"][-1] in first_chars or e.get("last_pinyin") in first_pinyins)
        ]
        pool = chainable or [e for e in visible if e["idiom"] not in excluded] or visible
        chosen = self._rng.choice(pool)
        return chosen["idiom"], chosen["first_pinyin"], chosen["last_pinyin"]

    def suggest_next_idioms(
        self, conv: ChatConversation, *, limit: int = 5
    ) -> list[str]:
        """Return up to ``limit`` valid next idioms from the visible pool for active idiom round."""
        with self._lock:
            rd = self._rounds.get(conv.canonical_key)
            if rd is None or rd.get("status") != "active" or rd.get("mode") != "idiom":
                return []
            req_char = str(rd.get("required_char") or "")
            req_py = str(rd.get("required_pinyin") or "")
            homophone = bool(rd.get("homophone"))
            used = set(rd.get("used_items") or ())
            exact_hits: list[str] = []
            homo_hits: list[str] = []
            for entry in self.visible_idioms(conv):
                text = entry["idiom"]
                if text in used:
                    continue
                if text[0] == req_char:
                    exact_hits.append(text)
                elif homophone and req_py and entry.get("first_pinyin") == req_py:
                    homo_hits.append(text)
            self._rng.shuffle(exact_hits)
            self._rng.shuffle(homo_hits)
            combined = exact_hits + homo_hits
            return combined[: max(1, min(limit, 20))]

    def _check_idiom_chain(
        self,
        candidate: str,
        *,
        required_char: str,
        required_pinyin: str,
        homophone: bool,
        conv: ChatConversation,
    ) -> tuple[bool, str, str, str]:
        """Return ``(ok, matched_by, first_py, last_py)`` for a candidate 4-char idiom."""
        first_pys, last_pys = self.get_idiom_pinyins(candidate, conv)
        first_py = first_pys[0] if first_pys else ""
        last_py = last_pys[0] if last_pys else ""

        if candidate[0] == required_char:
            return True, "exact", first_py, last_py

        if homophone:
            req_pys: set[str] = set()
            if required_pinyin:
                req_pys.add(required_pinyin)
            req_pys.update(self.get_char_pinyins(required_char))
            if req_pys and set(first_pys) & req_pys:
                matched_py = next(iter(set(first_pys) & req_pys))
                return True, "homophone", matched_py, last_py

        return False, "", first_py, last_py

    # ------------------------------------------------------------------
    # Core game flow
    # ------------------------------------------------------------------

    def start_round(
        self,
        conv: ChatConversation,
        *,
        mode: str = "idiom",
        homophone: bool | None = None,
        starter: str = "",
        theme: str = "",
        max_hp: int = _DEFAULT_MAX_HP,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a new Idiom Relay or Feihualing match in ``conv``."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)

        norm_mode_raw = str(mode or "idiom").strip().lower()
        if norm_mode_raw in {"idiom", "chengyu", "成语", "成语接龙", "接龙"}:
            norm_mode: RelayMode = "idiom"
        elif norm_mode_raw in {"feihualing", "fhl", "poem", "poetry", "飞花令", "诗词"}:
            norm_mode = "feihualing"
        else:
            raise ValueError(
                f"不支持的模式：{mode}（支持 idiom / feihualing）"
            )

        ts = float(time.time() if now is None else now)
        clamped_hp = max(1, min(5, int(max_hp)))
        use_homophone = (
            self.default_homophone if homophone is None else _parse_bool_flag(homophone, False)
        )

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_id = f"ir-{secrets.token_hex(4)}"

            if norm_mode == "idiom":
                starter_raw = _clean(starter, 48)
                seed_idiom = ""
                seed_fp = ""
                seed_lp = ""
                if starter_raw:
                    # First check if starter_raw matches a custom item ID
                    if starter_raw in self._custom_items:
                        citem = self._custom_items[starter_raw]
                        if (
                            citem.get("kind") != "idiom"
                            or citem.get("enabled", True) is False
                            or not is_target_visible(citem.get("private_targets"), conv)
                        ):
                            raise ValueError(f"找不到可用的自定义起手成语：{starter_raw}")
                        seed_idiom = citem["idiom"]
                        seed_fp = citem.get("first_pinyin") or self._primary_pinyin(seed_idiom[0])
                        seed_lp = citem.get("last_pinyin") or self._primary_pinyin(seed_idiom[-1])
                    else:
                        stripped = _STRIP_PUNCT_RE.sub("", starter_raw)
                        if not _FOUR_CJK_RE.match(stripped) or len(set(stripped)) == 1:
                            raise ValueError("起手成语必须是有效的 4 字中文成语。")
                        # Check if stripped matches an invisible custom-only idiom? No,
                        # user explicitly typed a 4-char idiom text; resolve its pinyin cleanly.
                        seed_idiom = stripped
                        fps, lps = self.get_idiom_pinyins(seed_idiom, conv)
                        seed_fp = fps[0] if fps else ""
                        seed_lp = lps[0] if lps else ""
                else:
                    seed_idiom, seed_fp, seed_lp = self._pick_seed_idiom_locked(conv)

                round_data: dict[str, Any] = {
                    "round_id": round_id,
                    "conversation_key": conv_key,
                    "conversation_label": conv.display_label,
                    "mode": "idiom",
                    "homophone": use_homophone,
                    "status": "active",
                    "turn": "user",
                    "max_hp": clamped_hp,
                    "hp": {"user": clamped_hp, "bot": clamped_hp},
                    "streak": 0,
                    "best_streak_in_round": 0,
                    "theme_id": "",
                    "theme_keyword": "",
                    "theme_title": "",
                    "current_idiom": seed_idiom,
                    "required_char": seed_idiom[-1],
                    "required_pinyin": seed_lp,
                    "used_items": [seed_idiom],
                    "history": [
                        {
                            "step": 1,
                            "actor": "system",
                            "actor_name": "擂台起手",
                            "text": seed_idiom,
                            "first_pinyin": seed_fp,
                            "last_pinyin": seed_lp,
                            "matched_by": "seed",
                            "created_at": round(ts, 3),
                        }
                    ],
                    "winner": "",
                    "finish_reason": "",
                    "created_at": round(ts, 3),
                    "updated_at": round(ts, 3),
                    "expires_at": round(ts + self.round_ttl_seconds, 3),
                    "finished_at": 0.0,
                }
                self._stats["idiom_matches"] += 1
            else:
                visible_themes = self.visible_themes(conv)
                if not visible_themes:
                    raise ValueError("当前会话没有可用的飞花令主题。")
                theme_query = _clean(theme, 48)
                chosen_theme: dict[str, Any] | None = None
                if theme_query:
                    for item in visible_themes:
                        if theme_query in {item["id"], item["keyword"], item["title"]}:
                            chosen_theme = item
                            break
                    if chosen_theme is None:
                        for item in visible_themes:
                            if theme_query in item["title"]:
                                chosen_theme = item
                                break
                    if chosen_theme is None:
                        raise ValueError(
                            f"找不到可用的飞花令主题「{theme_query}」（请从当前会话可见主题中选择）。"
                        )
                else:
                    chosen_theme = self._rng.choice(visible_themes)

                round_data = {
                    "round_id": round_id,
                    "conversation_key": conv_key,
                    "conversation_label": conv.display_label,
                    "mode": "feihualing",
                    "homophone": False,
                    "status": "active",
                    "turn": "user",
                    "max_hp": clamped_hp,
                    "hp": {"user": clamped_hp, "bot": clamped_hp},
                    "streak": 0,
                    "best_streak_in_round": 0,
                    "theme_id": chosen_theme["id"],
                    "theme_keyword": chosen_theme["keyword"],
                    "theme_title": chosen_theme["title"],
                    "theme_sample_lines": list(chosen_theme.get("sample_lines") or []),
                    "current_idiom": "",
                    "required_char": "",
                    "required_pinyin": "",
                    "used_items": [],
                    "history": [],
                    "winner": "",
                    "finish_reason": "",
                    "created_at": round(ts, 3),
                    "updated_at": round(ts, 3),
                    "expires_at": round(ts + self.round_ttl_seconds, 3),
                    "finished_at": 0.0,
                }
                self._stats["feihualing_matches"] += 1

            self._rounds[conv_key] = round_data
            self._stats["total_matches"] += 1
            cstats = self._get_or_create_conv_stats_locked(conv)
            cstats["total_matches"] = int(cstats.get("total_matches", 0)) + 1
            if norm_mode == "idiom":
                cstats["idiom_matches"] = int(cstats.get("idiom_matches", 0)) + 1
            else:
                cstats["feihualing_matches"] = int(cstats.get("feihualing_matches", 0)) + 1
            cstats["updated_at"] = round(ts, 3)

            self._enforce_caps_locked()
            self._save_locked()
            return self._round_response(round_data, event="started")

    def set_homophone(
        self, conv: ChatConversation, enabled: bool | None = None
    ) -> dict[str, Any]:
        """Toggle or explicitly set homophone (谐音放水) mode on the active idiom match."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        with self._lock:
            rd = self._rounds.get(conv.canonical_key)
            if rd is None or rd.get("status") != "active":
                raise ValueError("当前会话没有进行中的成语接龙对局。")
            if rd.get("mode") != "idiom":
                raise ValueError("谐音放水模式仅适用于成语接龙，飞花令不适用。")
            new_val = (not bool(rd.get("homophone"))) if enabled is None else bool(enabled)
            rd["homophone"] = new_val
            rd["updated_at"] = round(time.time(), 3)
            self._save_locked()
            mode_label = "谐音放水模式（同音即可接）" if new_val else "精准原字模式（必须同字）"
            return {
                "ok": True,
                "homophone": new_val,
                "message": f"已切换为【{mode_label}】！当前需接「{rd['required_char']}」"
                + (f"（{rd['required_pinyin']}）" if new_val and rd.get("required_pinyin") else "")
                + "。",
                "round": deepcopy(rd),
            }

    def submit_entry(
        self,
        conv: ChatConversation,
        text: str,
        *,
        actor: str = "user",
        actor_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Submit an idiom or feihualing poem line for the active round."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_actor: ActorKind = "bot" if str(actor or "").strip().lower() == "bot" else "user"
        raw_text = _clean(text, 160)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            rd = self._rounds.get(conv_key)
            if rd is None or rd.get("status") != "active":
                raise ValueError("当前会话没有进行中的成语接龙或飞花令对局，先开一局吧！")

            display_actor = (
                _clean(actor_name, 32)
                or ("Bot" if norm_actor == "bot" else (conv.sender_name or "你"))
            )
            mode = rd["mode"]

            if mode == "idiom":
                candidate = _STRIP_PUNCT_RE.sub("", _USER_IDIOM_PREFIX_RE.sub("", raw_text))
                if not _FOUR_CJK_RE.match(candidate) or len(set(candidate)) == 1:
                    return {
                        "ok": False,
                        "accepted": False,
                        "error_code": "invalid_idiom",
                        "message": f"「{raw_text}」不是有效的四字成语哦，请发一个四字中文成语！",
                        "round": deepcopy(rd),
                    }
                if candidate in rd["used_items"]:
                    return {
                        "ok": False,
                        "accepted": False,
                        "error_code": "repeat",
                        "message": f"「{candidate}」本局已经用过啦，不许重复出招哦！",
                        "round": deepcopy(rd),
                    }

                req_char = str(rd.get("required_char") or "")
                req_py = str(rd.get("required_pinyin") or "")
                homophone = bool(rd.get("homophone"))
                ok, matched_by, first_py, last_py = self._check_idiom_chain(
                    candidate,
                    required_char=req_char,
                    required_pinyin=req_py,
                    homophone=homophone,
                    conv=conv,
                )
                if not ok:
                    if homophone and req_py:
                        hint = f"「{req_char}」字或同音字（{req_py}）"
                    else:
                        hint = f"「{req_char}」字"
                    return {
                        "ok": False,
                        "accepted": False,
                        "error_code": "mismatch",
                        "message": f"「{candidate}」接不上「{rd['current_idiom']}」哦！需要以{hint}开头。",
                        "round": deepcopy(rd),
                    }

                rd["current_idiom"] = candidate
                rd["required_char"] = candidate[-1]
                rd["required_pinyin"] = last_py
                rd["used_items"].append(candidate)
                rd["streak"] = int(rd.get("streak", 0)) + 1
                rd["best_streak_in_round"] = max(
                    int(rd.get("best_streak_in_round", 0)), rd["streak"]
                )
                rd["turn"] = "bot" if norm_actor == "user" else "user"
                rd["updated_at"] = round(ts, 3)
                rd["expires_at"] = round(ts + self.round_ttl_seconds, 3)
                entry_rec = {
                    "step": len(rd["history"]) + 1,
                    "actor": norm_actor,
                    "actor_name": display_actor,
                    "text": candidate,
                    "first_pinyin": first_py,
                    "last_pinyin": last_py,
                    "matched_by": matched_by,
                    "created_at": round(ts, 3),
                }
                rd["history"].append(entry_rec)
                if len(rd["history"]) > _MAX_HISTORY_PER_ROUND:
                    del rd["history"][:-_MAX_HISTORY_PER_ROUND]

                self._stats["total_entries"] += 1
                cstats = self._get_or_create_conv_stats_locked(conv)
                cstats["total_entries"] = int(cstats.get("total_entries", 0)) + 1
                cstats["best_streak"] = max(
                    int(cstats.get("best_streak", 0)), rd["streak"]
                )
                cstats["updated_at"] = round(ts, 3)
                self._save_locked()

                match_badge = "谐音妙接" if matched_by == "homophone" else "精准接龙"
                next_hint = (
                    f"「{rd['required_char']}」（{rd['required_pinyin']}）"
                    if rd["homophone"] and rd["required_pinyin"]
                    else f"「{rd['required_char']}」"
                )
                summary = (
                    f"✅ {display_actor} {match_badge}：【{candidate}】！"
                    f"（连击 {rd['streak']} 🔥｜下一棒请接 {next_hint}）"
                )
                res = self._round_response(rd, event="accepted")
                res.update(
                    {
                        "ok": True,
                        "accepted": True,
                        "matched_by": matched_by,
                        "entry": entry_rec,
                        "summary": summary,
                    }
                )
                return res

            # mode == "feihualing"
            keyword = str(rd.get("theme_keyword") or "")
            norm_key = _normalize_line_key(raw_text)
            min_len = max(len(keyword) + 2, 4)
            if not raw_text or len(norm_key) < min_len:
                return {
                    "ok": False,
                    "accepted": False,
                    "error_code": "too_short",
                    "message": f"飞花令需要一句完整诗句或文艺短句（至少 {min_len} 字且包含「{keyword}」字）哦！",
                    "round": deepcopy(rd),
                }
            if keyword.lower() not in raw_text.lower():
                return {
                    "ok": False,
                    "accepted": False,
                    "error_code": "missing_keyword",
                    "message": f"这句里没有包含本局飞花令关键字「{keyword}」哦，换一句吧！",
                    "round": deepcopy(rd),
                }
            if norm_key in rd["used_items"]:
                return {
                    "ok": False,
                    "accepted": False,
                    "error_code": "repeat",
                    "message": "这句诗本局已经对过啦，不能重复用同一句哦！",
                    "round": deepcopy(rd),
                }

            rd["used_items"].append(norm_key)
            rd["streak"] = int(rd.get("streak", 0)) + 1
            rd["best_streak_in_round"] = max(
                int(rd.get("best_streak_in_round", 0)), rd["streak"]
            )
            rd["turn"] = "bot" if norm_actor == "user" else "user"
            rd["updated_at"] = round(ts, 3)
            rd["expires_at"] = round(ts + self.round_ttl_seconds, 3)
            entry_rec = {
                "step": len(rd["history"]) + 1,
                "actor": norm_actor,
                "actor_name": display_actor,
                "text": raw_text,
                "first_pinyin": "",
                "last_pinyin": "",
                "matched_by": "keyword",
                "created_at": round(ts, 3),
            }
            rd["history"].append(entry_rec)
            if len(rd["history"]) > _MAX_HISTORY_PER_ROUND:
                del rd["history"][:-_MAX_HISTORY_PER_ROUND]

            self._stats["total_entries"] += 1
            cstats = self._get_or_create_conv_stats_locked(conv)
            cstats["total_entries"] = int(cstats.get("total_entries", 0)) + 1
            cstats["best_streak"] = max(int(cstats.get("best_streak", 0)), rd["streak"])
            cstats["updated_at"] = round(ts, 3)
            self._save_locked()

            summary = (
                f"🌸 {display_actor} 对出「{keyword}」字令：{raw_text}"
                f"（连击 {rd['streak']} 🔥）"
            )
            res = self._round_response(rd, event="accepted")
            res.update(
                {
                    "ok": True,
                    "accepted": True,
                    "matched_by": "keyword",
                    "entry": entry_rec,
                    "summary": summary,
                }
            )
            return res

    def stall_turn(
        self,
        conv: ChatConversation,
        *,
        actor: str = "user",
        actor_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Deduct 1 HP heart when a side stalls; draw a rescue seed or end match at 0 HP."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_actor: ActorKind = "bot" if str(actor or "").strip().lower() == "bot" else "user"
        other_actor: ActorKind = "user" if norm_actor == "bot" else "bot"
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            rd = self._rounds.get(conv_key)
            if rd is None or rd.get("status") != "active":
                raise ValueError("当前会话没有进行中的对局。")

            display_actor = (
                _clean(actor_name, 32)
                or ("Bot" if norm_actor == "bot" else (conv.sender_name or "你"))
            )
            rd["hp"][norm_actor] = max(0, int(rd["hp"].get(norm_actor, 0)) - 1)
            rd["streak"] = 0
            rd["updated_at"] = round(ts, 3)
            self._stats["total_stalls"] += 1
            remaining_hp = rd["hp"][norm_actor]

            if remaining_hp <= 0:
                return self._finish_round_locked(
                    conv,
                    rd,
                    winner=other_actor,
                    reason="hp_depleted",
                    loser_label=display_actor,
                    ts=ts,
                )

            rescue_idiom = ""
            if rd["mode"] == "idiom":
                seed_idiom, seed_fp, seed_lp = self._pick_seed_idiom_locked(
                    conv, exclude=set(rd.get("used_items") or ())
                )
                rescue_idiom = seed_idiom
                rd["current_idiom"] = seed_idiom
                rd["required_char"] = seed_idiom[-1]
                rd["required_pinyin"] = seed_lp
                if seed_idiom not in rd["used_items"]:
                    rd["used_items"].append(seed_idiom)
                rd["history"].append(
                    {
                        "step": len(rd["history"]) + 1,
                        "actor": "system",
                        "actor_name": "续命新题",
                        "text": seed_idiom,
                        "first_pinyin": seed_fp,
                        "last_pinyin": seed_lp,
                        "matched_by": "rescue",
                        "created_at": round(ts, 3),
                    }
                )
            rd["turn"] = other_actor
            self._save_locked()

            hearts_str = _format_hearts(remaining_hp, rd["max_hp"])
            if rescue_idiom:
                summary = (
                    f"💔 {display_actor} 卡壳扣 1 颗心（剩余 {hearts_str}）！"
                    f"擂台换上新起手成语【{rescue_idiom}】，请接「{rd['required_char']}」字！"
                )
            else:
                summary = (
                    f"💔 {display_actor} 这一轮「{rd['theme_keyword']}」字令卡壳扣 1 颗心"
                    f"（剩余 {hearts_str}）！轮到对方继续出句！"
                )
            res = self._round_response(rd, event="stalled")
            res.update(
                {
                    "ok": True,
                    "actor": norm_actor,
                    "remaining_hp": remaining_hp,
                    "rescue_idiom": rescue_idiom,
                    "finished": False,
                    "summary": summary,
                }
            )
            return res

    def surrender(
        self,
        conv: ChatConversation,
        *,
        actor: str = "user",
        actor_name: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Cleanly end the active round when a side admits defeat."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_actor: ActorKind = "bot" if str(actor or "").strip().lower() == "bot" else "user"
        other_actor: ActorKind = "user" if norm_actor == "bot" else "bot"
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            rd = self._rounds.get(conv_key)
            if rd is None or rd.get("status") != "active":
                raise ValueError("当前会话没有进行中的对局。")
            display_actor = (
                _clean(actor_name, 32)
                or ("Bot" if norm_actor == "bot" else (conv.sender_name or "你"))
            )
            return self._finish_round_locked(
                conv,
                rd,
                winner=other_actor,
                reason="surrender",
                loser_label=display_actor,
                ts=ts,
            )

    def _finish_round_locked(
        self,
        conv: ChatConversation,
        rd: dict[str, Any],
        *,
        winner: ActorKind,
        reason: str,
        loser_label: str,
        ts: float,
    ) -> dict[str, Any]:
        rd["status"] = "finished"
        rd["winner"] = winner
        rd["finish_reason"] = reason
        rd["finished_at"] = round(ts, 3)
        rd["updated_at"] = round(ts, 3)

        cstats = self._get_or_create_conv_stats_locked(conv)
        if winner == "user":
            self._stats["user_wins"] += 1
            cstats["user_wins"] = int(cstats.get("user_wins", 0)) + 1
        else:
            self._stats["bot_wins"] += 1
            cstats["bot_wins"] = int(cstats.get("bot_wins", 0)) + 1
        cstats["updated_at"] = round(ts, 3)
        self._save_locked()

        winner_label = "Bot" if winner == "bot" else (conv.sender_name or "你")
        mode_name = "成语接龙" if rd["mode"] == "idiom" else f"「{rd['theme_keyword']}」字飞花令"
        played_entries = [h["text"] for h in rd["history"] if h["actor"] in {"user", "bot"}]
        best_streak = int(rd.get("best_streak_in_round", 0))
        reason_line = (
            f"{loser_label} 血量归零惜败"
            if reason == "hp_depleted"
            else f"{loser_label} 爽快认输收官"
        )
        highlight = " → ".join(played_entries[-5:]) if played_entries else "暂无有效接招"
        summary = (
            f"🏆 {mode_name}擂台收官！{reason_line}，本局由【{winner_label}】胜出！\n"
            f"🔥 最高连击：{best_streak} 棒 ｜ 累计有效回合：{len(played_entries)} 回合\n"
            f"❤️ 最终血量：你 {_format_hearts(rd['hp']['user'], rd['max_hp'])} ｜ "
            f"Bot {_format_hearts(rd['hp']['bot'], rd['max_hp'])}\n"
            f"✨ 精彩收尾：{highlight}"
        )
        res = self._round_response(rd, event="finished")
        res.update(
            {
                "ok": True,
                "finished": True,
                "winner": winner,
                "finish_reason": reason,
                "best_streak": best_streak,
                "total_played": len(played_entries),
                "summary": summary,
            }
        )
        return res

    def cancel_round(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            existing = self._rounds.pop(conv_key, None)
            if existing is None:
                return {"cancelled": False, "message": "当前会话没有进行中的成语接龙/飞花令对局。"}
            self._save_locked()
            return {
                "cancelled": True,
                "round_id": str(existing.get("round_id") or ""),
                "message": "已取消当前成语接龙/飞花令对局。",
            }

    def has_active_round(self, conv_or_key: ChatConversation | str) -> bool:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            rd = self._rounds.get(conv_key)
            if rd is None or rd.get("status") != "active":
                return False
            return float(rd.get("expires_at", 0.0)) > time.time()

    def status(self, conv: ChatConversation, *, now: float | None = None) -> dict[str, Any]:
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            rd = self._rounds.get(conv_key)
            cstats = deepcopy(
                self._conv_stats.get(
                    conv_key,
                    {
                        "conversation_key": conv_key,
                        "total_matches": 0,
                        "idiom_matches": 0,
                        "feihualing_matches": 0,
                        "user_wins": 0,
                        "bot_wins": 0,
                        "best_streak": 0,
                        "total_entries": 0,
                    },
                )
            )
            return {
                "enabled": self.enabled,
                "has_active_round": bool(rd is not None and rd.get("status") == "active"),
                "active_round": deepcopy(rd) if rd is not None else None,
                "conversation_stats": cstats,
                "visible_idiom_count": len(self.visible_idioms(conv)),
                "visible_theme_count": len(self.visible_themes(conv)),
            }

    # ------------------------------------------------------------------
    # LLM Context Hint & Natural Chat Hooks
    # ------------------------------------------------------------------

    def build_context_hint(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> str:
        """Build a concise, spoiler-safe prompt hint for the active idiom/feihualing duel."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return ""
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            rd = self._rounds.get(conv.canonical_key)
            if rd is None or rd.get("status") != "active":
                return ""

            user_hp = _format_hearts(rd["hp"]["user"], rd["max_hp"])
            bot_hp = _format_hearts(rd["hp"]["bot"], rd["max_hp"])
            turn_note = "现在轮到你出招" if rd.get("turn") == "bot" else "等待对方先接招"
            recent_used = [h["text"] for h in rd["history"][-20:]]
            used_preview = "、".join(recent_used) if recent_used else "暂无"

            if rd["mode"] == "idiom":
                mode_str = "成语接龙（谐音放水模式）" if rd.get("homophone") else "成语接龙（精准原字模式）"
                req_char = rd.get("required_char", "")
                req_py = rd.get("required_pinyin", "")
                req_desc = (
                    f"必须以「{req_char}」字或同音字（{req_py}）开头"
                    if rd.get("homophone") and req_py
                    else f"必须严格以「{req_char}」字开头"
                )
                return "\n".join(
                    [
                        "<game_companion_active_idiom_relay>",
                        f"【系统状态·{mode_str}进行中】当前成语：「{rd['current_idiom']}」，{req_desc}。",
                        f"回合进度：{turn_note}｜当前连击：{rd['streak']}｜血量：对方 {user_hp} / 你 {bot_hp}",
                        f"已用成语（严禁重复）：{used_preview}",
                        (
                            "玩法提示：你可以直接调用 game_companion_chat_game(game=\"idiom_relay\", action=\"submit\", text=\"四字成语\")，"
                            "或在聊天回复中自然给出带「」的四字成语（系统会自动记分）。"
                            "如果连击很高或想制造趣味反差，你也可以偶尔俏皮装作卡壳、喊「接不上了」扣一颗心或调用 action=\"stall\" 逗对方开心！"
                        ),
                        "</game_companion_active_idiom_relay>",
                    ]
                )

            kw = rd.get("theme_keyword", "")
            title = rd.get("theme_title", "")
            return "\n".join(
                [
                    "<game_companion_active_idiom_relay>",
                    f"【系统状态·飞花令进行中】本局关键字：「{kw}」（主题：{title}），每句必须包含「{kw}」字且不可重复。",
                    f"回合进度：{turn_note}｜当前连击：{rd['streak']}｜血量：对方 {user_hp} / 你 {bot_hp}",
                    f"本局已对诗句（严禁重复）：{used_preview}",
                    (
                        "玩法提示：你可以调用 game_companion_chat_game(game=\"idiom_relay\", action=\"submit\", text=\"你的诗句\")，"
                        "或直接在回复中用「」自然吟出一句含关键字的诗句（系统会自动记分）。"
                        "如果你想俏皮放水逗对方，也可以偶尔假装词穷喊「接不上了」扣一颗心或调用 action=\"stall\"！"
                    ),
                    "</game_companion_active_idiom_relay>",
                ]
            )

    def _detect_surrender_or_stall(self, text: str) -> Literal["surrender", "stall", ""]:
        norm = _STRIP_PUNCT_RE.sub("", str(text or "")).lower()
        if not norm or len(norm) > 24:
            return ""
        for phrase in _SURRENDER_PHRASES:
            if norm == phrase or (len(norm) <= 10 and phrase in norm):
                return "surrender"
        for phrase in _STALL_PHRASES:
            if norm == phrase or (len(norm) <= 10 and phrase in norm):
                return "stall"
        return ""

    def on_user_message(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> dict[str, Any] | None:
        """Passively handle a user's natural chat reply during an active idiom/feihualing duel."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return None
        raw = str(text or "").strip()
        if not raw or raw[0] in {"/", "／", "!", "！"}:
            return None
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            rd = self._rounds.get(conv.canonical_key)
            if rd is None or rd.get("status") != "active":
                return None
            mode = rd["mode"]
            keyword = str(rd.get("theme_keyword") or "")

        signal = self._detect_surrender_or_stall(raw)
        if signal == "surrender":
            res = self.surrender(conv, actor="user", now=ts)
            res["handled"] = True
            return res
        if signal == "stall":
            res = self.stall_turn(conv, actor="user", now=ts)
            res["handled"] = True
            return res

        if mode == "idiom":
            explicit_prefix = bool(_USER_IDIOM_PREFIX_RE.match(raw))
            stripped = _STRIP_PUNCT_RE.sub("", _USER_IDIOM_PREFIX_RE.sub("", raw))
            if _FOUR_CJK_RE.match(stripped) and len(set(stripped)) > 1:
                res = self.submit_entry(conv, stripped, actor="user", now=ts)
                res["handled"] = True
                return res
            if explicit_prefix:
                match = _ANY_FOUR_CJK_RE.search(stripped)
                if match:
                    res = self.submit_entry(conv, match.group(0), actor="user", now=ts)
                    res["handled"] = True
                    return res
            # Check quoted 4-char idiom in short messages
            if len(raw) <= 20:
                for seg in _QUOTED_SEGMENT_RE.findall(raw):
                    clean_seg = _STRIP_PUNCT_RE.sub("", seg)
                    if _FOUR_CJK_RE.match(clean_seg) and len(set(clean_seg)) > 1:
                        res = self.submit_entry(conv, clean_seg, actor="user", now=ts)
                        res["handled"] = True
                        return res
            return None

        # mode == "feihualing"
        # Accept natural poetry lines containing keyword (ignore short meta questions)
        min_len = max(len(keyword) + 2, 4)
        if (
            keyword
            and keyword.lower() in raw.lower()
            and len(_normalize_line_key(raw)) >= min_len
        ):
            # Prefer quoted poem line if user wrapped a full valid line in quotes
            quoted = [
                q.strip()
                for q in _QUOTED_SEGMENT_RE.findall(raw)
                if keyword.lower() in q.lower() and len(_normalize_line_key(q)) >= min_len
            ]
            chosen_line = quoted[0] if quoted else raw
            res = self.submit_entry(conv, chosen_line, actor="user", now=ts)
            res["handled"] = True
            return res
        return None

    def on_bot_reply(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> dict[str, Any] | None:
        """Auto-track Bot's natural idiom / poem line (or playful stall) when it's Bot's turn."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return None
        raw = str(text or "").strip()
        if not raw:
            return None
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            rd = self._rounds.get(conv.canonical_key)
            if rd is None or rd.get("status") != "active":
                return None
            # Only auto-track when Bot hasn't already submitted via tool this turn
            if rd.get("turn") != "bot":
                return None
            mode = rd["mode"]
            req_char = str(rd.get("required_char") or "")
            req_py = str(rd.get("required_pinyin") or "")
            homophone = bool(rd.get("homophone"))
            used = set(rd.get("used_items") or ())
            keyword = str(rd.get("theme_keyword") or "")

        if mode == "idiom":
            candidates: list[str] = []
            # 1. Quoted 4-char idioms first (highest precision)
            for seg in _QUOTED_SEGMENT_RE.findall(raw):
                clean_seg = _STRIP_PUNCT_RE.sub("", seg)
                if _FOUR_CJK_RE.match(clean_seg) and clean_seg not in candidates:
                    candidates.append(clean_seg)
            # 2. Standalone 4-char segments split by punctuation/whitespace
            for part in re.split(r"[\s，。！？、；：,\.!?\r\n]+", raw):
                clean_part = _STRIP_PUNCT_RE.sub("", part)
                if _FOUR_CJK_RE.match(clean_part) and clean_part not in candidates:
                    candidates.append(clean_part)
            # 3. Any known built-in/visible custom idiom mentioned inside Bot's sentence
            for entry in self.visible_idioms(conv):
                known_text = entry["idiom"]
                if known_text in raw and known_text not in candidates:
                    candidates.append(known_text)

            for cand in candidates:
                if cand in used or len(set(cand)) == 1:
                    continue
                ok, _, _, _ = self._check_idiom_chain(
                    cand,
                    required_char=req_char,
                    required_pinyin=req_py,
                    homophone=homophone,
                    conv=conv,
                )
                if ok:
                    res = self.submit_entry(conv, cand, actor="bot", now=ts)
                    res["handled"] = True
                    return res

            # If Bot didn't produce a valid idiom and explicitly admitted defeat/stalling
            if any(p in raw for p in ("认输", "我投降", "甘拜下风")):
                res = self.surrender(conv, actor="bot", now=ts)
                res["handled"] = True
                return res
            if any(p in raw for p in ("接不上了", "接不上", "想不出来", "卡壳了", "词穷了")):
                res = self.stall_turn(conv, actor="bot", now=ts)
                res["handled"] = True
                return res
            return None

        # mode == "feihualing"
        min_len = max(len(keyword) + 2, 4)
        line_candidates: list[str] = []
        for seg in _QUOTED_SEGMENT_RE.findall(raw):
            if keyword.lower() in seg.lower():
                line_candidates.append(seg.strip())
        for seg in re.split(r"[\r\n]+", raw):
            seg_clean = seg.strip()
            if keyword.lower() in seg_clean.lower() and seg_clean not in line_candidates:
                line_candidates.append(seg_clean)
        for line in line_candidates:
            nk = _normalize_line_key(line)
            if len(nk) >= min_len and nk not in used:
                res = self.submit_entry(conv, line, actor="bot", now=ts)
                res["handled"] = True
                return res
        if any(p in raw for p in ("认输", "我投降", "甘拜下风")):
            res = self.surrender(conv, actor="bot", now=ts)
            res["handled"] = True
            return res
        if any(p in raw for p in ("接不上了", "对不出来", "想不出来", "卡壳了", "词穷了")):
            res = self.stall_turn(conv, actor="bot", now=ts)
            res["handled"] = True
            return res
        return None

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
                "event": res.get("event") or ("accepted" if res.get("accepted") else "rejected"),
                "ok": bool(res.get("ok")),
                "summary": str(res.get("summary") or res.get("message") or ""),
                "data": res,
            }
        ]

    # ------------------------------------------------------------------
    # Command & Tool dispatch
    # ------------------------------------------------------------------

    def handle_command(
        self, conv: ChatConversation, args: str = "", *, now: float | None = None
    ) -> str:
        """Handle chat slash commands like ``/game 接龙 [谐音|飞花令|认输|卡壳|状态|成语]``."""
        try:
            return self._dispatch_command(conv, args, now=now)
        except (ValueError, PermissionError) as exc:
            return f"⚠️ {exc}"

    def _dispatch_command(
        self, conv: ChatConversation, args: str = "", *, now: float | None = None
    ) -> str:
        raw = _clean(args, 120)
        tokens = raw.split() if raw else []
        head = tokens[0].lower() if tokens else ""

        if head in {"状态", "status", "进度"}:
            st = self.status(conv, now=now)
            rd = st.get("active_round")
            if not st.get("has_active_round") or not isinstance(rd, dict):
                return "当前没有进行中的成语接龙或飞花令。发 `/game 接龙` 或 `/game 飞花令` 开一局吧！"
            return self.format_round_text(rd)

        if head in {"取消", "cancel", "关闭"}:
            return self.cancel_round(conv)["message"]

        if head in {"认输", "投降", "surrender"}:
            return str(self.surrender(conv, actor="user", now=now)["summary"])

        if head in {"接不上", "接不上了", "卡壳", "跳过", "换题", "stall", "pass"}:
            return str(self.stall_turn(conv, actor="user", now=now)["summary"])

        if head in {"谐音", "放水", "精准", "严格", "homophone"}:
            want_homo = head in {"谐音", "放水", "homophone"}
            if self.has_active_round(conv):
                if head == "homophone":
                    res = self.set_homophone(conv, None)
                else:
                    res = self.set_homophone(conv, want_homo)
                return str(res["message"])
            res = self.start_round(conv, mode="idiom", homophone=want_homo, now=now)
            return self.format_round_text(res["round"])

        if head in {"飞花令", "feihualing", "fhl"}:
            theme_arg = " ".join(tokens[1:]).strip()
            res = self.start_round(conv, mode="feihualing", theme=theme_arg, now=now)
            return self.format_round_text(res["round"])

        if head in {"提示", "hint", "思路"}:
            suggestions = self.suggest_next_idioms(conv, limit=3)
            if suggestions:
                return f"💡 灵感提示：可以试试 {' / '.join(suggestions)}！"
            return "当前没有可提示的成语接龙回合哦。"

        if head in {"开始", "start", "新局", ""}:
            rest = " ".join(tokens[1:]).strip()
            homophone_flag: bool | None = None
            starter_val = ""
            if rest in {"谐音", "放水"}:
                homophone_flag = True
            elif rest in {"精准", "严格"}:
                homophone_flag = False
            elif rest:
                starter_val = rest
            res = self.start_round(
                conv, mode="idiom", homophone=homophone_flag, starter=starter_val, now=now
            )
            return self.format_round_text(res["round"])

        # If a round is active, treat argument as an entry submission; otherwise start with starter!
        if self.has_active_round(conv):
            res = self.submit_entry(conv, raw, actor="user", now=now)
            return str(res.get("summary") or res.get("message") or "")
        res = self.start_round(conv, mode="idiom", starter=raw, now=now)
        return self.format_round_text(res["round"])

    @staticmethod
    def format_round_text(rd: Mapping[str, Any]) -> str:
        user_hp = _format_hearts(int(rd["hp"]["user"]), int(rd.get("max_hp", 3)))
        bot_hp = _format_hearts(int(rd["hp"]["bot"]), int(rd.get("max_hp", 3)))
        if rd.get("mode") == "idiom":
            rule_tag = "谐音放水" if rd.get("homophone") else "精准原字"
            req = rd.get("required_char", "")
            req_py = rd.get("required_pinyin", "")
            req_str = f"「{req}」（同音 {req_py} 也可）" if rd.get("homophone") and req_py else f"「{req}」"
            return "\n".join(
                [
                    f"🏮 成语接龙擂台（{rule_tag}）",
                    f"• 当前成语：【{rd.get('current_idiom', '')}】 → 请接 {req_str}",
                    f"• 连击：{rd.get('streak', 0)} 🔥 ｜ 血量：你 {user_hp} / Bot {bot_hp}",
                    "• 直接发四字成语即可接龙；喊「接不上了」扣 1 颗心换新题，喊「认输」结算本局！",
                ]
            )
        kw = rd.get("theme_keyword", "")
        title = rd.get("theme_title", "")
        samples = rd.get("theme_sample_lines") or []
        sample_hint = f"\n• 示例：{samples[0]}" if samples else ""
        return (
            f"🌸 飞花令擂台 · 「{kw}」字令（{title}）\n"
            f"• 规则：轮流发一句含「{kw}」字的诗词或文艺短句，不可重复！\n"
            f"• 连击：{rd.get('streak', 0)} 🔥 ｜ 血量：你 {user_hp} / Bot {bot_hp}"
            f"{sample_hint}\n"
            "• 喊「接不上了」扣 1 颗心换对方出句，喊「认输」结算本局！"
        )

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "status").strip().lower()
        if act in {"start", "new", "open"}:
            homophone = params.get("homophone")
            return self.start_round(
                conv,
                mode=str(params.get("mode") or "idiom"),
                homophone=None if homophone is None else _parse_bool_flag(homophone, False),
                starter=str(params.get("starter") or params.get("seed") or ""),
                theme=str(params.get("theme") or params.get("keyword") or ""),
                max_hp=int(params.get("max_hp") or _DEFAULT_MAX_HP),
            )
        if act in {"submit", "play", "reply", "answer"}:
            return self.submit_entry(
                conv,
                str(params.get("text") or params.get("idiom") or params.get("line") or ""),
                actor=str(params.get("actor") or "bot"),
                actor_name=str(params.get("actor_name") or ""),
            )
        if act in {"stall", "pass", "skip"}:
            return self.stall_turn(
                conv,
                actor=str(params.get("actor") or "bot"),
                actor_name=str(params.get("actor_name") or ""),
            )
        if act in {"surrender", "give_up", "forfeit"}:
            return self.surrender(
                conv,
                actor=str(params.get("actor") or "bot"),
                actor_name=str(params.get("actor_name") or ""),
            )
        if act in {"toggle_homophone", "homophone", "set_homophone"}:
            raw_flag = params.get("enabled") if "enabled" in params else params.get("homophone")
            enabled = None if raw_flag is None else _parse_bool_flag(raw_flag, False)
            return self.set_homophone(conv, enabled)
        if act in {"suggest", "hint"}:
            limit = int(params.get("limit") or 5)
            return {"suggestions": self.suggest_next_idioms(conv, limit=limit)}
        if act in {"themes", "list_themes", "list_packs"}:
            return {
                "themes": self.visible_themes(conv),
                "visible_idiom_count": len(self.visible_idioms(conv)),
            }
        if act in {"cancel", "stop"}:
            return self.cancel_round(conv)
        if act == "status":
            return self.status(conv)
        raise ValueError(
            f"不支持的成语接龙/飞花令操作：{action}"
            "（支持 start / submit / stall / surrender / toggle_homophone / suggest / themes / cancel / status）"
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

    def reset_conversation(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        """Clear active match and stats for one conversation."""
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        if not conv_key:
            raise ValueError("请提供有效的会话键（conversation_key）。")
        with self._lock:
            had_round = self._rounds.pop(conv_key, None) is not None
            had_stats = self._conv_stats.pop(conv_key, None) is not None
            self._save_locked()
            return {
                "reset": True,
                "conversation_key": conv_key,
                "cleared_round": had_round,
                "cleared_stats": had_stats,
                "message": f"已重置会话 {conv_key} 的成语接龙/飞花令状态。",
            }

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = sum(
                1 for r in self._rounds.values() if r.get("status") == "active"
            )
            custom_idioms = sum(
                1 for i in self._custom_items.values() if i.get("kind") == "idiom"
            )
            custom_themes = sum(
                1 for i in self._custom_items.values() if i.get("kind") == "theme"
            )
            return {
                **self._stats,
                "active_rounds": active_rounds,
                "builtin_idioms": len(BUILTIN_IDIOMS),
                "builtin_themes": len(BUILTIN_FEIHUALING_THEMES),
                "custom_idioms": custom_idioms,
                "custom_themes": custom_themes,
                "custom_items": len(self._custom_items),
            }

    def get_admin_overview(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = [
                {
                    "round_id": r["round_id"],
                    "conversation_key": r["conversation_key"],
                    "conversation_label": r.get("conversation_label", r["conversation_key"]),
                    "mode": r["mode"],
                    "homophone": bool(r.get("homophone")),
                    "status": r["status"],
                    "turn": r.get("turn", "user"),
                    "hp": deepcopy(r.get("hp", {})),
                    "streak": int(r.get("streak", 0)),
                    "current_idiom": r.get("current_idiom", ""),
                    "required_char": r.get("required_char", ""),
                    "theme_keyword": r.get("theme_keyword", ""),
                    "winner": r.get("winner", ""),
                    "updated_at": r.get("updated_at", 0.0),
                }
                for r in sorted(
                    self._rounds.values(),
                    key=lambda item: float(item.get("updated_at", 0.0)),
                    reverse=True,
                )
            ]
            custom_items = [deepcopy(item) for item in self._custom_items.values()]
            return {
                "game_id": self.descriptor.game_id,
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "default_homophone": self.default_homophone,
                },
                "stats": self.summary_stats(),
                "builtin_idiom_count": len(BUILTIN_IDIOMS),
                "builtin_themes": [
                    {**deepcopy(t), "private_targets": []} for t in BUILTIN_FEIHUALING_THEMES
                ],
                "custom_items": custom_items,
                "custom_idioms": [i for i in custom_items if i.get("kind") == "idiom"],
                "custom_themes": [i for i in custom_items if i.get("kind") == "theme"],
                "active_rounds": active_rounds,
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.get_admin_overview()

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act in {"overview", "get_overview", "get_admin_overview"}:
            return self.get_admin_overview()
        if act in {"save_custom_item", "save_custom_idiom", "save_custom_theme"}:
            raw_item = dict(payload.get("item") or payload)
            if act == "save_custom_idiom":
                raw_item["kind"] = "idiom"
            elif act == "save_custom_theme":
                raw_item["kind"] = "theme"
            item = self.save_custom_item(raw_item)
            label = item.get("idiom") or item.get("title") or item["id"]
            return {"message": f"自定义词条「{label}」已保存", "item": item}
        if act in {"delete_custom_item", "delete_custom_idiom", "delete_custom_theme"}:
            iid = str(payload.get("id") or payload.get("item_id") or "").strip()
            self.delete_custom_item(iid)
            return {"message": f"已删除自定义词条 {iid}"}
        if act in {"reset_conversation", "cancel_round"}:
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                conv = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                )
                key = conv.canonical_key
            if act == "cancel_round":
                return self.cancel_round(key)
            return self.reset_conversation(key)
        raise ValueError(f"不支持的成语接龙/飞花令管理操作：{action}")

    # ------------------------------------------------------------------
    # Internal helpers & atomic persistence
    # ------------------------------------------------------------------

    def _round_response(
        self, rd: Mapping[str, Any], *, event: str
    ) -> dict[str, Any]:
        if rd["mode"] == "idiom":
            rule_desc = (
                f"谐音放水模式，需接「{rd['required_char']}」或同音字（{rd['required_pinyin']}）"
                if rd.get("homophone") and rd.get("required_pinyin")
                else f"精准原字模式，需接「{rd['required_char']}」字"
            )
            hint = f"当前成语「{rd['current_idiom']}」（{rule_desc}），用轻快有趣的口吻接龙互动吧！"
        else:
            hint = (
                f"飞花令「{rd['theme_keyword']}」字令（{rd['theme_title']}），"
                "轮流吟一句含关键字的诗词或文艺短句，别重复哦！"
            )
        return {
            "ok": True,
            "event": event,
            "mode": rd["mode"],
            "round": deepcopy(rd),
            "narration_hint": hint,
        }

    def _get_or_create_conv_stats_locked(self, conv: ChatConversation) -> dict[str, Any]:
        key = conv.canonical_key
        st = self._conv_stats.get(key)
        if st is None:
            st = {
                "conversation_key": key,
                "conversation_label": conv.display_label,
                "total_matches": 0,
                "idiom_matches": 0,
                "feihualing_matches": 0,
                "user_wins": 0,
                "bot_wins": 0,
                "best_streak": 0,
                "total_entries": 0,
                "updated_at": round(time.time(), 3),
            }
            self._conv_stats[key] = st
        else:
            st["conversation_label"] = conv.display_label
        return st

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, rd in self._rounds.items()
            if rd.get("status") == "active" and float(rd.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._rounds[key]

    def _enforce_caps_locked(self) -> None:
        if len(self._rounds) > _MAX_ACTIVE_ROUNDS:
            ordered = sorted(
                self._rounds.items(),
                key=lambda kv: float(kv[1].get("updated_at", 0.0)),
                reverse=True,
            )[:_MAX_ACTIVE_ROUNDS]
            self._rounds = dict(ordered)
        if len(self._conv_stats) > _MAX_CONV_STATS:
            ordered_stats = sorted(
                self._conv_stats.items(),
                key=lambda kv: float(kv[1].get("updated_at", 0.0)),
                reverse=True,
            )[:_MAX_CONV_STATS]
            self._conv_stats = dict(ordered_stats)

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
        if isinstance(raw.get("rounds"), dict):
            now = time.time()
            for key, rd in raw["rounds"].items():
                if not isinstance(rd, dict):
                    continue
                if rd.get("status") == "active" and float(rd.get("expires_at", 0.0)) <= now:
                    continue
                self._rounds[str(key)] = rd
        if isinstance(raw.get("conv_stats"), dict):
            for key, st in raw["conv_stats"].items():
                if isinstance(st, dict):
                    self._conv_stats[str(key)] = dict(st)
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
                    "rounds": self._rounds,
                    "conv_stats": self._conv_stats,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
