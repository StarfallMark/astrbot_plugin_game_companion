from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from typing import Any, Literal

WordMode = Literal["duel", "solo", "coop"]
WordDifficulty = Literal["easy", "normal", "hard"]
WordTurn = Literal["human", "bot"]
WordWinner = Literal["human", "bot", "draw"] | None

VALID_MODES: frozenset[str] = frozenset({"duel", "solo", "coop"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

MAX_MISTAKES = 4
MAX_HINTS = 2

TIER_META: tuple[dict[str, str], ...] = (
    {"tier": "0", "label": "金", "name": "简单", "color": "#eab308"},
    {"tier": "1", "label": "翠", "name": "中等", "color": "#10b981"},
    {"tier": "2", "label": "蓝", "name": "进阶", "color": "#3b82f6"},
    {"tier": "3", "label": "紫", "name": "刁钻", "color": "#a855f7"},
)

TIER_LABELS: tuple[str, ...] = ("金", "翠", "蓝", "紫")
TIER_SCORES: tuple[int, ...] = (100, 150, 200, 250)


def _group(
    tier: int, title: str, hint: str, words: tuple[str, str, str, str]
) -> dict[str, Any]:
    return {
        "tier": tier,
        "tier_label": TIER_LABELS[tier],
        "title": title,
        "hint": hint,
        "words": words,
    }


PUZZLE_BANK: tuple[dict[str, Any], ...] = (
    {
        "id": "wc_01",
        "theme": "星夜万象",
        "groups": (
            _group(0, "太阳系巨行星", "位于小行星带之外的四颗巨大行星", ("木星", "土星", "天王星", "海王星")),
            _group(1, "星象观测仪器", "古今用来观测天体方位与运行的器具", ("望远镜", "星盘", "浑天仪", "圭表")),
            _group(2, "中国古代四象", "分别镇守东西南北四方的星宿神兽", ("青龙", "白虎", "朱雀", "玄武")),
            _group(3, "首字暗藏古雅颜色", "第一个字分别对应红、青、白、黑", ("丹心", "苍穹", "素描", "玄机")),
        ),
    },
    {
        "id": "wc_02",
        "theme": "舌尖中华",
        "groups": (
            _group(0, "常见中式主食", "日常餐桌上最基础的碳水主食", ("馒头", "饺子", "面条", "米饭")),
            _group(1, "经典火锅蘸料", "调配火锅油碟或麻酱碗的常客", ("麻酱", "蒜泥", "香油", "蚝油")),
            _group(2, "中国知名茗茶", "四大广受欢迎的传统名茶品类", ("龙井", "碧螺春", "铁观音", "普洱")),
            _group(3, "含食物却非真吃的俗语", "听起来像在做饭或进食的日常比喻", ("吃醋", "画饼", "炒鱿鱼", "背黑锅")),
        ),
    },
    {
        "id": "wc_03",
        "theme": "诗词雅韵",
        "groups": (
            _group(0, "花中四君子", "中国传统水墨画常绘的四种高洁植物", ("梅花", "兰花", "翠竹", "秋菊")),
            _group(1, "文房四宝名产", "古人书画必备的四种顶级产地名品", ("湖笔", "徽墨", "宣纸", "端砚")),
            _group(2, "中国传统古乐器", "古风雅集与宫廷礼乐中常见的乐器", ("古琴", "琵琶", "长笛", "编钟")),
            _group(3, "出自《诗经》的名句", "三千年前流传至今的四字诗经名篇", ("桃之夭夭", "关关雎鸠", "蒹葭苍苍", "执子之手")),
        ),
    },
    {
        "id": "wc_04",
        "theme": "赛博纪元",
        "groups": (
            _group(0, "主流编程语言", "开发者日常敲代码的四种现代语言", ("Python", "Java", "Rust", "Go")),
            _group(1, "电脑核心硬件", "装机时不可或缺的四大机箱内部配件", ("显卡", "主板", "内存", "硬盘")),
            _group(2, "常见网络协议", "支撑互联网通信与远程连接的标准协议", ("HTTP", "TCP", "DNS", "SSH")),
            _group(3, "既是动物又是科技术语", "借用动物名字命名的计算机与创投热词", ("爬虫", "木马", "鼠标", "独角兽")),
        ),
    },
    {
        "id": "wc_05",
        "theme": "节气时光",
        "groups": (
            _group(0, "春季节气", "二十四节气中属于春天的四个节点", ("立春", "惊蛰", "清明", "谷雨")),
            _group(1, "传统节日美食", "元宵、端午、中秋、重阳对应的应景吃食", ("汤圆", "粽子", "月饼", "重阳糕")),
            _group(2, "古代计量时间表达", "古装剧和古籍里常见的时间长度说法", ("时辰", "一炷香", "一盏茶", "须臾")),
            _group(3, "形容光阴的雅致词汇", "诗词中常用来指代流逝岁月的词", ("韶华", "白驹", "寸阴", "流年")),
        ),
    },
    {
        "id": "wc_06",
        "theme": "桌游风云",
        "groups": (
            _group(0, "经典对弈棋类", "双人黑白或红黑博弈的传统桌面棋", ("围棋", "象棋", "五子棋", "国际象棋")),
            _group(1, "扑克牌四种花色", "标准 52 张扑克牌的四个图案分类", ("黑桃", "红心", "梅花", "方块")),
            _group(2, "国际象棋核心棋子", "棋盘上拥有独特走法的四个西洋棋子", ("国王", "皇后", "骑士", "主教")),
            _group(3, "常借用到职场的牌桌词", "原本来自棋牌对局却常用于形容局势", ("将军", "洗牌", "摊牌", "出局")),
        ),
    },
    {
        "id": "wc_07",
        "theme": "山河地理",
        "groups": (
            _group(0, "中华五岳名山", "东南西北中五岳中的四座名山", ("泰山", "华山", "衡山", "恒山")),
            _group(1, "世界著名大河", "流经各大洲的标志性长河", ("长江", "尼罗河", "亚马逊河", "多瑙河")),
            _group(2, "中国知名古城", "保留传统街巷风貌的四座历史古城", ("丽江", "平遥", "凤凰", "徽州")),
            _group(3, "名称含方位的省份", "名字里带有东西南北中某一方向的省级区划", ("河南", "山东", "江西", "陕西")),
        ),
    },
    {
        "id": "wc_08",
        "theme": "奇幻冒险",
        "groups": (
            _group(0, "RPG 经典小队职业", "奇幻冒险团中攻守辅齐全的四大基础职业", ("战士", "法师", "游侠", "牧师")),
            _group(1, "地牢探险随身道具", "冒险者背包里常备的探索与补给物品", ("药水", "火把", "罗盘", "卷轴")),
            _group(2, "奇幻神话生物", "西方与东方奇幻故事中的传奇幻兽", ("巨龙", "独角兽", "狮鹫", "神凰")),
            _group(3, "跑团与战棋规则术语", "掷骰结算战斗与行动时常见的机制名词", ("检定", "先攻", "暴击", "豁免")),
        ),
    },
    {
        "id": "wc_09",
        "theme": "乐理星河",
        "groups": (
            _group(0, "常见弦乐器", "通过拨弦或拉弦发声的四件乐器", ("小提琴", "大提琴", "竖琴", "吉他")),
            _group(1, "乐谱演奏记号", "指示乐曲强弱、停顿与速度的音乐术语", ("渐强", "休止", "连奏", "慢板")),
            _group(2, "主流音乐流派", "四种风格截然不同的经典音乐类型", ("爵士", "摇滚", "民谣", "古典")),
            _group(3, "含数字的乐理词汇", "名称里藏着具体数字的记谱与节奏词", ("五线谱", "四重奏", "八度音", "三连音")),
        ),
    },
    {
        "id": "wc_10",
        "theme": "影视剧场",
        "groups": (
            _group(0, "常见电影题材", "购票平台最常见的四种影片分类", ("科幻", "悬疑", "喜剧", "纪录片")),
            _group(1, "影视剧组核心岗位", "从写剧本到成片不可或缺的四大幕后角色", ("导演", "编剧", "摄影", "剪辑")),
            _group(2, "国际著名电影大奖", "世界各大顶级电影节的最高荣誉奖杯", ("金棕榈", "金狮奖", "金熊奖", "金像奖")),
            _group(3, "影视圈出圈行话", "原本属于拍戏术语却融入日常聊天的词", ("跑龙套", "杀青", "穿帮", "大结局")),
        ),
    },
    {
        "id": "wc_11",
        "theme": "科学探秘",
        "groups": (
            _group(0, "常见金属单质", "生活中耳熟能详的四种金属名称", ("黄金", "白银", "水银", "纯铜")),
            _group(1, "实验室基础仪器", "理化实验桌上最常用的四件器皿工具", ("烧杯", "试管", "显微镜", "天平")),
            _group(2, "大气光学奇观", "光线折射、反射或太阳风造就的自然奇景", ("彩虹", "海市蜃楼", "日食", "极光")),
            _group(3, "以科学家命名的电学单位", "纪念四位电学先驱的国际标准物理单位", ("伏特", "安培", "欧姆", "库仑")),
        ),
    },
    {
        "id": "wc_12",
        "theme": "动物星球",
        "groups": (
            _group(0, "海洋哺乳动物", "生活在海里却用肺呼吸的温血动物", ("蓝鲸", "海豚", "海豹", "海象")),
            _group(1, "有冬眠习性的动物", "寒冷季节会降低代谢进入休眠的动物", ("刺猬", "青蛙", "黑熊", "松鼠")),
            _group(2, "自然界伪装大师", "擅长变色或拟态融入环境的神奇生物", ("变色龙", "枯叶蝶", "章鱼", "雪兔")),
            _group(3, "名字带「鱼」却非鱼类", "中文名里含鱼字但分类上不属于鱼纲", ("鲸鱼", "墨鱼", "鳄鱼", "娃娃鱼")),
        ),
    },
    {
        "id": "wc_13",
        "theme": "咖啡与茶室",
        "groups": (
            _group(0, "经典意式咖啡", "咖啡馆菜单上最常点的四款浓缩基底饮品", ("拿铁", "美式", "卡布奇诺", "摩卡")),
            _group(1, "下午茶人气甜点", "搭配咖啡与红茶的西式烘焙点心", ("提拉米苏", "可颂", "马卡龙", "泡芙")),
            _group(2, "奶茶常见小料", "点奶茶时最容易额外加购的咀嚼配料", ("珍珠", "椰果", "芋圆", "布丁")),
            _group(3, "咖啡冲煮与工艺词", "精品咖啡制作过程中常见的技法与形态", ("手冲", "冷萃", "拉花", "挂耳")),
        ),
    },
    {
        "id": "wc_14",
        "theme": "三国风云",
        "groups": (
            _group(0, "蜀汉五虎上将", "刘备麾下威震天下的四位猛将", ("关羽", "张飞", "赵云", "黄忠")),
            _group(1, "三国著名古战场", "左右天下大势的四场决定性战役地名", ("赤壁", "官渡", "夷陵", "定军山")),
            _group(2, "三国传奇名马与神兵", "演义中英雄专属的坐骑与兵器", ("赤兔", "青龙偃月刀", "丈八蛇矛", "方天画戟")),
            _group(3, "出自三国的经典典故", "家喻户晓且源自三国故事的成语或谋略", ("三顾茅庐", "空城计", "草船借箭", "乐不思蜀")),
        ),
    },
    {
        "id": "wc_15",
        "theme": "建筑奇观",
        "groups": (
            _group(0, "北京皇家古建筑", "明清时期皇室居所、祭祀与园林名胜", ("故宫", "天坛", "颐和园", "圆明园")),
            _group(1, "世界著名地标建筑", "代表四大国家的标志性名胜建筑", ("埃菲尔铁塔", "金字塔", "泰姬陵", "自由女神像")),
            _group(2, "中式传统建筑构件", "体现东方木构智慧的四个建筑部件与工艺", ("斗拱", "飞檐", "榫卯", "照壁")),
            _group(3, "文化名桥与传说之桥", "历史遗迹或神话故事里著名的四座桥", ("断桥", "卢沟桥", "赵州桥", "鹊桥")),
        ),
    },
    {
        "id": "wc_16",
        "theme": "色彩美学",
        "groups": (
            _group(0, "中国传统红色系", "古画与丝绸中常见的四种东方雅红", ("朱红", "胭脂", "绯红", "丹砂")),
            _group(1, "中国传统蓝绿色系", "陶瓷与山水画里经典的青蓝翠色", ("靛蓝", "天青", "黛色", "翠微")),
            _group(2, "常见绘画艺术形式", "美术创作中四种不同媒介与画风", ("工笔", "写意", "水彩", "版画")),
            _group(3, "包含颜色字的成语", "字面中分别藏着红、黄、蓝、白的成语", ("脸红耳赤", "黄粱一梦", "青出于蓝", "白驹过隙")),
        ),
    },
    {
        "id": "wc_17",
        "theme": "运动竞技",
        "groups": (
            _group(0, "隔网对抗球类运动", "球场中间设有球网的四大竞技项目", ("羽毛球", "乒乓球", "排球", "网球")),
            _group(1, "冬季冰雪运动", "冬奥会冰面与雪道上的经典比赛项目", ("花样滑冰", "冰壶", "滑雪", "冰球")),
            _group(2, "经典田赛与跨栏项目", "田径场上比拼弹跳、投掷与节奏的项目", ("跳高", "铅球", "跨栏", "标枪")),
            _group(3, "跨界流行的体育比喻", "源自赛场却常用来形容生活事件的词", ("乌龙球", "压哨", "黑马", "接力棒")),
        ),
    },
    {
        "id": "wc_18",
        "theme": "宇宙航行",
        "groups": (
            _group(0, "中国航天浪漫代号", "取自中华神话的探月、探火与载人工程名", ("嫦娥", "天问", "神舟", "祝融")),
            _group(1, "宇宙极端天体", "演化末期或高能活跃的神秘深空天体", ("黑洞", "白矮星", "脉冲星", "类星体")),
            _group(2, "航天器核心结构", "火箭与飞船发射、供能及返航的关键部件", ("推进器", "太阳能板", "返回舱", "整流罩")),
            _group(3, "享誉世界的科幻名作", "四部在星际史诗领域极具影响力的作品", ("三体", "沙丘", "基地", "流浪地球")),
        ),
    },
    {
        "id": "wc_19",
        "theme": "四季花木",
        "groups": (
            _group(0, "春日踏青赏花主角", "每年三四月刷屏朋友圈的四大春花", ("樱花", "桃花", "油菜花", "玉兰")),
            _group(1, "家居好养网红绿植", "阳台与书桌上最受欢迎的室内观叶植物", ("仙人掌", "绿萝", "龟背竹", "虎皮兰")),
            _group(2, "天然芳香草本植物", "常用于泡茶、精油或西餐调味的香草", ("薰衣草", "迷迭香", "薄荷", "洋甘菊")),
            _group(3, "名字里带动物的植物", "花草名中分别藏着牛、鸡、虎、猫", ("牵牛花", "鸡冠花", "虎耳草", "猫尾草")),
        ),
    },
    {
        "id": "wc_20",
        "theme": "侦探迷局",
        "groups": (
            _group(0, "探案随身工具", "侦探勘察现场时常用的经典随身物件", ("放大镜", "指纹粉", "笔记本", "手电筒")),
            _group(1, "悬疑推理核心要素", "侦破案件时必须厘清的关键线索概念", ("密室", "不在场证明", "动机", "目击者")),
            _group(2, "著名虚拟名侦探", "活跃在小说与影视中的四位破案高手", ("福尔摩斯", "波洛", "柯南", "狄仁杰")),
            _group(3, "推理迷圈内黑话", "资深推理读者讨论诡计结构时的专业术语", ("叙诡", "暴风雪山庄", "本格", "红鲱鱼")),
        ),
    },
    {
        "id": "wc_21",
        "theme": "校园青春",
        "groups": (
            _group(0, "文具盒常见好物", "课桌上陪伴刷题与画图的四件小文具", ("橡皮", "圆规", "荧光笔", "修正带")),
            _group(1, "校园地标场所", "学生时代每天都会穿梭的四大校园区域", ("图书馆", "操场", "食堂", "实验室")),
            _group(2, "中学综合学科", "课表上的四门自然科学与人文课程", ("物理", "地理", "历史", "生物")),
            _group(3, "集体青春校园记忆", "听到广播或铃声就能瞬间勾起回忆的词", ("拖堂", "黑板报", "眼保健操", "课间操")),
        ),
    },
    {
        "id": "wc_22",
        "theme": "非遗匠心",
        "groups": (
            _group(0, "中国四大名绣", "江苏、湖南、广东、四川极具代表性的刺绣", ("苏绣", "湘绣", "粤绣", "蜀绣")),
            _group(1, "中国传统陶瓷名窑", "以瓷器烧制技艺享誉海内外的著名窑口", ("景德镇", "钧窑", "汝窑", "德化窑")),
            _group(2, "传统地方戏曲剧种", "唱念做打各具韵味的四大戏曲流派", ("京剧", "昆曲", "越剧", "黄梅戏")),
            _group(3, "民间传统非遗手艺", "庙会与市集里常见的手工艺术绝活", ("剪纸", "皮影", "糖画", "扎染")),
        ),
    },
    {
        "id": "wc_23",
        "theme": "都市通勤",
        "groups": (
            _group(0, "城市公共交通工具", "串联起都市日常通勤的四种公共载具", ("地铁", "公交", "轻轨", "轮渡")),
            _group(1, "市政道路交通设施", "保障路口通行秩序的常见基础设施", ("红绿灯", "斑马线", "立交桥", "安全岛")),
            _group(2, "短途出行随身与共享物", "最后一公里通勤常用的装备与补能工具", ("滑板车", "单车", "头盔", "充电宝")),
            _group(3, "地图导航高频提示词", "早晚高峰开车听导航最常出现的路况词", ("掉头", "并线", "限行", "拥堵")),
        ),
    },
    {
        "id": "wc_24",
        "theme": "甜咸江湖",
        "groups": (
            _group(0, "经典川湘下饭名菜", "以麻辣鲜香著称的四道人气热菜", ("麻婆豆腐", "宫保鸡丁", "剁椒鱼头", "水煮鱼")),
            _group(1, "广式早茶四大天王", "茶楼推车上几乎每桌必点的粤式点心", ("虾饺", "叉烧包", "肠粉", "凤爪")),
            _group(2, "国民人气街头小吃", "夜市与校门口香味扑鼻的四款经典小吃", ("煎饼果子", "臭豆腐", "烤冷面", "糖葫芦")),
            _group(3, "中餐经典烹饪技法", "决定菜肴锅气与口感的四种用火做法", ("爆炒", "慢炖", "清蒸", "干煸")),
        ),
    },
    {
        "id": "wc_25",
        "theme": "神话传说",
        "groups": (
            _group(0, "中华上古神话故事", "展现先民宏大想象力的四个远古传说", ("盘古开天", "女娲补天", "精卫填海", "夸父逐日")),
            _group(1, "希腊奥林匹斯神祇", "古希腊神话中掌管雷电、智慧、太阳与海洋的神", ("宙斯", "雅典娜", "阿波罗", "波塞冬")),
            _group(2, "北欧神话经典意象", "九界传说中最具辨识度的神圣器物与场所", ("世界树", "雷神之锤", "英灵殿", "彩虹桥")),
            _group(3, "《西游记》知名法宝", "取经路上神通广大的四件传奇器物", ("金箍棒", "芭蕉扇", "紫金葫芦", "紧箍咒")),
        ),
    },
    {
        "id": "wc_26",
        "theme": "居家好物",
        "groups": (
            _group(0, "现代厨房小家电", "提升做饭幸福感的四款常用台面电器", ("空气炸锅", "电饭煲", "破壁机", "微波炉")),
            _group(1, "卧室助眠床品好物", "营造舒适睡眠环境的四件卧室物件", ("乳胶枕", "四件套", "香薰灯", "遮光帘")),
            _group(2, "家务清洁除潮电器", "解放双手的四款居家打理好帮手", ("扫地机", "吸尘器", "挂烫机", "除湿机")),
            _group(3, "常见家居装饰材质", "选购家具摆件时常标注的表面工艺与材料", ("实木", "藤编", "磨砂", "亚克力")),
        ),
    },
    {
        "id": "wc_27",
        "theme": "文字游戏",
        "groups": (
            _group(0, "中文标点符号", "写作排版中表达停顿、强调与引用的符号", ("破折号", "省略号", "书名号", "感叹号")),
            _group(1, "语文常见修辞手法", "让文章更生动形象的四种写作技巧", ("比喻", "排比", "夸张", "拟人")),
            _group(2, "中国传统书法字体", "汉字演变史上的四种经典书体风格", ("篆书", "隶书", "楷书", "行书")),
            _group(3, "ABB 式叠字形容词", "后两字重叠、画面感十足的汉语形容词", ("亮晶晶", "毛茸茸", "沉甸甸", "慢悠悠")),
        ),
    },
    {
        "id": "wc_28",
        "theme": "天气万千",
        "groups": (
            _group(0, "常见大气降水形态", "不同温度与对流条件下从天空降落的水分", ("细雨", "暴雨", "冰雹", "大雪")),
            _group(1, "强对流与灾害天气", "常触发气象预警信号的四种极端天气", ("台风", "寒潮", "沙尘暴", "龙卷风")),
            _group(2, "天气预报专业指标", "气象台播报体感与出行条件的核心数值", ("湿度", "气压", "风力", "能见度")),
            _group(3, "借气象作比喻的成语", "词面藏着晴、风、云、雨却多用于形容人事", ("晴天霹雳", "春风得意", "云淡风轻", "雨后春笋")),
        ),
    },
    {
        "id": "wc_29",
        "theme": "财经日常",
        "groups": (
            _group(0, "日常消费支付方式", "结账买单时最常见的四种付款渠道", ("扫码", "刷卡", "现金", "转账")),
            _group(1, "基础金融理财概念", "新闻里频繁出现的四个宏观与理财术语", ("利率", "通胀", "汇率", "本金")),
            _group(2, "电商大促常见玩法", "购物节页面上最吸引眼球的四种优惠形式", ("满减", "秒杀", "拼团", "预售")),
            _group(3, "金融市场动物隐喻", "财经圈用来形容行情与风险的动物比喻词", ("牛市", "熊市", "黑天鹅", "灰犀牛")),
        ),
    },
    {
        "id": "wc_30",
        "theme": "旅行笔记",
        "groups": (
            _group(0, "机场乘机标准流程", "到达航站楼后登机前必经的四个环节", ("值机", "安检", "登机", "托运")),
            _group(1, "户外露营必备装备", "扎营过夜时不可或缺的四件轻户外器材", ("帐篷", "睡袋", "营地灯", "折叠椅")),
            _group(2, "旅行常见住宿类型", "规划行程时常预订的四类旅宿形态", ("民宿", "青旅", "度假村", "精品酒店")),
            _group(3, "世界人气海岛胜地", "以蔚蓝海岸著称的四大海外度假海岛", ("巴厘岛", "马尔代夫", "济州岛", "圣托里尼")),
        ),
    },
    {
        "id": "wc_31",
        "theme": "书海拾贝",
        "groups": (
            _group(0, "中国古典四大名著", "明清白话长篇小说的四座巅峰之作", ("红楼梦", "西游记", "水浒传", "三国演义")),
            _group(1, "纸质书籍装帧结构", "翻开一本精装书前后能看到的四个部分", ("扉页", "目录", "序言", "跋文")),
            _group(2, "常见非小说文学体裁", "书店里与长篇小说并列的四种经典文体", ("散文", "寓言", "传记", "杂文")),
            _group(3, "经典安徒生与格林童话", "伴随无数人长大的四个著名童话篇名", ("卖火柴的小女孩", "海的女儿", "丑小鸭", "灰姑娘")),
        ),
    },
    {
        "id": "wc_32",
        "theme": "星空观测站",
        "groups": (
            _group(0, "黄道十二星座", "占星与天文学中广为人知的四个星座名", ("白羊座", "金牛座", "天蝎座", "水瓶座")),
            _group(1, "月球盈亏月相阶段", "农历一个月中月亮阴晴圆缺的四个形态", ("新月", "上弦月", "满月", "残月")),
            _group(2, "夜空著名恒星", "晴朗星夜里最具辨识度的四颗明星", ("天狼星", "织女星", "北极星", "参宿四")),
            _group(3, "兼具天文与浪漫意味的词", "既是物理天文学名词又常被写进情书", ("引力", "轨道", "光年", "共振")),
        ),
    },
)

PUZZLES_BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in PUZZLE_BANK}


def _copy_group(g: Mapping[str, Any], *, solved_by: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "tier": int(g["tier"]),
        "tier_label": str(g["tier_label"]),
        "title": str(g["title"]),
        "hint": str(g["hint"]),
        "words": list(g["words"]),
    }
    if solved_by is not None:
        out["solved_by"] = solved_by
    return out


class WordConnectionsGame:
    """星穹连词 (4×4 Chinese Word Connections) Duel / Solo / Co-op Engine."""

    game_type: str = "word_connections"

    def __init__(
        self,
        mode: str = "duel",
        difficulty: str = "normal",
        puzzle_id: str | None = None,
        *,
        seed: int | None = None,
    ) -> None:
        norm_mode = mode.strip().lower() if isinstance(mode, str) else "duel"
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 duel、solo 或 coop")
        norm_diff = difficulty.strip().lower() if isinstance(difficulty, str) else "normal"
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        self.mode: WordMode = norm_mode  # type: ignore[assignment]
        self.difficulty: WordDifficulty = norm_diff  # type: ignore[assignment]
        self.seed: int = (
            int(seed) & 0x7FFFFFFF
            if isinstance(seed, int) and not isinstance(seed, bool)
            else secrets.randbits(31)
        )
        self._rng = random.Random(self.seed)
        self._bot_rng = random.Random(self.seed ^ 0x6B8B4567)

        if puzzle_id is not None:
            pid = str(puzzle_id).strip()
            if pid not in PUZZLES_BY_ID:
                raise ValueError(f"未找到指定星穹连词题库：{pid}")
            puzzle = PUZZLES_BY_ID[pid]
        else:
            puzzle = self._rng.choice(PUZZLE_BANK)

        self.puzzle_id: str = str(puzzle["id"])
        self.puzzle_theme: str = str(puzzle["theme"])
        self._groups: tuple[dict[str, Any], ...] = tuple(puzzle["groups"])

        all_words: list[str] = []
        for g in self._groups:
            all_words.extend(g["words"])
        self._rng.shuffle(all_words)

        self.remaining_words: list[str] = all_words
        self.solved_groups: list[dict[str, Any]] = []
        self._solved_tiers: set[int] = set()
        self.mistakes_left: int = MAX_MISTAKES
        self.max_mistakes: int = MAX_MISTAKES
        self.hints_left: int = MAX_HINTS
        self.max_hints: int = MAX_HINTS
        self.revealed_hints: list[dict[str, Any]] = []
        self._tried_guesses: set[frozenset[str]] = set()

        self.human_score: int = 0
        self.bot_score: int = 0
        self.human_busted: bool = False

        # Duel mode separate Bot tracker (keeps puzzle answers strictly private!)
        self.bot_solved_tiers: list[int] = []
        self.bot_mistakes_left: int = MAX_MISTAKES
        self.bot_busted: bool = False

        self.turn: WordTurn = "human"
        self.finished: bool = False
        self.winner: WordWinner = None
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        if self.mode == "duel":
            self.status_text: str = (
                f"星穹连词 1v1 竞速开局（主题：{self.puzzle_theme}）："
                "从 16 个词中找出 4 组隐藏关联，抢先解出全部 4 组获胜！"
            )
        elif self.mode == "coop":
            self.status_text = (
                f"星穹连词双人协作开局（主题：{self.puzzle_theme}）："
                "你与星穹搭档轮流提交分组，共享 4 次容错，合力解出全部 4 组！"
            )
        else:
            self.status_text = (
                f"星穹连词单人挑战开局（主题：{self.puzzle_theme}）："
                "将 16 个词分为 4 组，共有 4 次容错与 2 次提示机会。"
            )
        self._record_event(self.status_text)

    @property
    def summary(self) -> str:
        return self.status_text

    def summary_text(self) -> str:
        return self.status_text

    def _record_event(self, text: str) -> None:
        self.seq += 1
        self.events.append({"seq": self.seq, "text": text})
        if len(self.events) > 40:
            del self.events[:-40]

    def _unsolved_groups(self) -> list[dict[str, Any]]:
        return [g for g in self._groups if int(g["tier"]) not in self._solved_tiers]

    def _finalize_duel(self, reason: str, *, forced_winner: WordWinner = None) -> None:
        self.finished = True
        h_cnt = len(self._solved_tiers)
        b_cnt = len(self.bot_solved_tiers)
        if forced_winner is not None:
            self.winner = forced_winner
        elif h_cnt > b_cnt:
            self.winner = "human"
        elif b_cnt > h_cnt:
            self.winner = "bot"
        elif self.human_score > self.bot_score:
            self.winner = "human"
        elif self.bot_score > self.human_score:
            self.winner = "bot"
        else:
            self.winner = "draw"

        if self.winner == "human":
            verdict = "你赢得星穹连词对决！"
        elif self.winner == "bot":
            verdict = "星穹对手赢得对决！"
        else:
            verdict = "双方打成平手！"

        self.status_text = (
            f"{reason} 结算：你解出 {h_cnt}/4 组（{self.human_score} 分）"
            f" vs 对手解出 {b_cnt}/4 组（{self.bot_score} 分），{verdict}"
        )
        self.last_fx = {
            "type": "duel_finish",
            "winner": self.winner,
            "human_solved": h_cnt,
            "bot_solved": b_cnt,
        }
        self._record_event(self.status_text)

    def _apply_submit(self, data: Mapping[str, Any]) -> dict[str, Any]:
        if self.turn != "human":
            raise ValueError("现在还没有轮到你提交分组")
        raw_words = data.get("words")
        if not isinstance(raw_words, list) or len(raw_words) != 4:
            raise ValueError("每次必须精确选择 4 个词语")

        words: list[str] = []
        for item in raw_words:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("词语格式无效")
            words.append(item.strip())

        word_set = frozenset(words)
        if len(word_set) != 4:
            raise ValueError("选择的 4 个词语不能重复")

        remaining_set = set(self.remaining_words)
        if not word_set.issubset(remaining_set):
            raise ValueError("所选词语必须在当前未解出的词板内")

        if word_set in self._tried_guesses:
            raise ValueError("这组词语已经猜过了，换个组合试试")

        self.move_count += 1
        matched_group: dict[str, Any] | None = None
        for g in self._unsolved_groups():
            if word_set == frozenset(g["words"]):
                matched_group = g
                break

        if matched_group is not None:
            tier = int(matched_group["tier"])
            self._solved_tiers.add(tier)
            solved_entry = _copy_group(matched_group, solved_by="human")
            self.solved_groups.append(solved_entry)
            self.remaining_words = [
                w for w in self.remaining_words if w not in word_set
            ]
            gain = TIER_SCORES[tier]
            self.human_score += gain

            if len(self._solved_tiers) == 4:
                if self.mode == "duel":
                    self._finalize_duel(
                        f"你率先解出全部 4 组（最终组：{matched_group['title']}）！",
                        forced_winner="human",
                    )
                else:
                    self.finished = True
                    self.winner = "human"
                    label = "双人协作通关！" if self.mode == "coop" else "单人全解通关！"
                    self.status_text = (
                        f"解出【{matched_group['tier_label']}·{matched_group['title']}】"
                        f"（+{gain} 分），{label}"
                    )
                    self.last_fx = {
                        "type": "victory",
                        "actor": "human",
                        "group": solved_entry,
                    }
                    self._record_event(self.status_text)
            else:
                if self.mode == "duel" and not self.bot_busted:
                    self.turn = "bot"
                elif self.mode == "coop":
                    self.turn = "bot"
                self.status_text = (
                    f"正确！解出【{matched_group['tier_label']}·{matched_group['title']}】"
                    f"（+{gain} 分，已解 {len(self._solved_tiers)}/4 组）。"
                )
                self.last_fx = {
                    "type": "solve",
                    "actor": "human",
                    "group": solved_entry,
                }
                self._record_event(self.status_text)

            return {
                "ok": True,
                "action": "submit",
                "correct": True,
                "one_away": False,
                "group": solved_entry,
                "mistakes_left": self.mistakes_left,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        # Wrong guess
        self._tried_guesses.add(word_set)
        one_away = any(
            len(word_set & frozenset(g["words"])) == 3 for g in self._unsolved_groups()
        )
        self.mistakes_left = max(0, self.mistakes_left - 1)

        if self.mistakes_left == 0:
            self.human_busted = True
            if self.mode == "duel":
                if self.bot_busted:
                    self._finalize_duel("双方容错均已耗尽。")
                else:
                    self.turn = "bot"
                    self.status_text = (
                        "你的容错已耗尽！等待星穹对手完成最终结算……"
                    )
                    self.last_fx = {
                        "type": "miss",
                        "actor": "human",
                        "one_away": one_away,
                        "busted": True,
                    }
                    self._record_event(self.status_text)
            else:
                self.finished = True
                self.winner = "bot"
                self.status_text = "4 次容错已耗尽，本局星穹连词挑战失败，揭晓全部答案！"
                self.last_fx = {
                    "type": "defeat",
                    "actor": "human",
                    "one_away": one_away,
                }
                self._record_event(self.status_text)
        else:
            if self.mode == "duel" and not self.bot_busted:
                self.turn = "bot"
            elif self.mode == "coop":
                self.turn = "bot"
            hint_msg = "非常接近！其中有 3 个词属于同一组！" if one_away else "这 4 个词不属于同一组。"
            self.status_text = f"{hint_msg} 剩余容错 {self.mistakes_left} 次。"
            self.last_fx = {
                "type": "one_away" if one_away else "miss",
                "actor": "human",
                "one_away": one_away,
            }
            self._record_event(self.status_text)

        return {
            "ok": True,
            "action": "submit",
            "correct": False,
            "one_away": one_away,
            "group": None,
            "mistakes_left": self.mistakes_left,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def _apply_hint(self) -> dict[str, Any]:
        if self.turn != "human":
            raise ValueError("现在还没有轮到你使用提示")
        if self.hints_left <= 0:
            raise ValueError("本局提示次数已用完")
        unsolved = self._unsolved_groups()
        if not unsolved:
            raise ValueError("所有分组均已解出")

        hinted_tiers = {int(h["tier"]) for h in self.revealed_hints}
        target = next((g for g in unsolved if int(g["tier"]) not in hinted_tiers), unsolved[0])
        tier = int(target["tier"])
        sample_words = list(target["words"][:2])
        hint_entry = {
            "tier": tier,
            "tier_label": str(target["tier_label"]),
            "title": str(target["title"]),
            "hint": str(target["hint"]),
            "sample_words": sample_words,
        }
        self.hints_left -= 1
        self.revealed_hints.append(hint_entry)
        self.status_text = (
            f"星穹提示（剩余 {self.hints_left} 次）：【{hint_entry['tier_label']}·"
            f"{hint_entry['title']}】—— {hint_entry['hint']}（参考词：{'、'.join(sample_words)}）"
        )
        self.last_fx = {"type": "hint", "hint": dict(hint_entry)}
        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "hint",
            "hint": dict(hint_entry),
            "hints_left": self.hints_left,
            "seq": self.seq,
        }

    def _apply_shuffle(self) -> dict[str, Any]:
        if len(self.remaining_words) > 1:
            prev = list(self.remaining_words)
            for _ in range(5):
                self._rng.shuffle(self.remaining_words)
                if self.remaining_words != prev:
                    break
        self.status_text = "已重新打乱未解出的词语排列顺序。"
        self.last_fx = {"type": "shuffle"}
        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "shuffle",
            "remaining_words": list(self.remaining_words),
            "seq": self.seq,
        }

    def apply_action(
        self, action: str, payload: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已经结束")
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip().lower()

        if act == "resign":
            return self.resign("human")
        if act == "submit":
            return self._apply_submit(data)
        if act == "hint":
            return self._apply_hint()
        if act == "shuffle":
            return self._apply_shuffle()

        raise ValueError(f"不支持的星穹连词操作：{act}")

    def apply_human_action(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("无效的操作请求")
        return self.apply_action(str(payload.get("action", "")), payload)

    def _duel_bot_single_guess(self, level: str) -> dict[str, Any]:
        unsolved_tiers = [
            int(g["tier"])
            for g in self._groups
            if int(g["tier"]) not in self.bot_solved_tiers
        ]
        if not unsolved_tiers:
            return {"correct": False, "tier": None}
        target_tier = unsolved_tiers[0]

        base_prob = {"easy": 0.44, "normal": 0.62, "hard": 0.80}[level]
        prob = max(0.20, min(0.92, base_prob - target_tier * 0.06))
        self.move_count += 1
        if self._bot_rng.random() < prob:
            self.bot_solved_tiers.append(target_tier)
            self.bot_score += TIER_SCORES[target_tier]
            return {"correct": True, "tier": target_tier}

        self.bot_mistakes_left = max(0, self.bot_mistakes_left - 1)
        if self.bot_mistakes_left == 0:
            self.bot_busted = True
        return {"correct": False, "tier": None}

    def step_bot(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if self.finished or self.turn != "bot" or self.mode == "solo":
            return None
        level = self.difficulty if difficulty is None else str(difficulty).strip().lower()
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        if self.mode == "duel":
            if self.bot_busted:
                if self.human_busted:
                    self._finalize_duel("双方均已耗尽容错。")
                else:
                    self.turn = "human"
                return {
                    "ok": True,
                    "actor": "bot",
                    "stopped": True,
                    "finished": self.finished,
                    "winner": self.winner,
                    "seq": self.seq,
                }

            step = self._duel_bot_single_guess(level)
            if len(self.bot_solved_tiers) == 4:
                self._finalize_duel("星穹对手率先解出全部 4 组！", forced_winner="bot")
            elif self.human_busted:
                # Human already busted: finish Bot's remaining attempts cleanly
                guard = 0
                while (
                    not self.bot_busted
                    and len(self.bot_solved_tiers) < 4
                    and len(self.bot_solved_tiers) <= len(self._solved_tiers)
                    and guard < 12
                ):
                    guard += 1
                    step = self._duel_bot_single_guess(level)
                if len(self.bot_solved_tiers) == 4:
                    self._finalize_duel("你在前耗尽容错，星穹对手完成全解！", forced_winner="bot")
                else:
                    self._finalize_duel("对决结算完成。")
            else:
                self.turn = "human"
                if step["correct"]:
                    t = int(step["tier"])
                    self.status_text = (
                        f"星穹对手解出了【{TIER_LABELS[t]}阶】分组"
                        f"（进度 {len(self.bot_solved_tiers)}/4），轮到你提交！"
                    )
                    fx_type = "bot_solve"
                elif self.bot_busted:
                    self.status_text = (
                        "星穹对手容错已耗尽停赛！你可以安心继续冲刺剩余分组。"
                    )
                    fx_type = "bot_busted"
                else:
                    self.status_text = (
                        f"星穹对手猜错一次（剩余容错 {self.bot_mistakes_left} 次），轮到你提交！"
                    )
                    fx_type = "bot_miss"
                self.last_fx = {
                    "type": fx_type,
                    "actor": "bot",
                    "correct": step["correct"],
                    "tier": step["tier"],
                }
                self._record_event(self.status_text)

            return {
                "ok": True,
                "action": "submit",
                "actor": "bot",
                "correct": step["correct"],
                "bot_solved_count": len(self.bot_solved_tiers),
                "bot_mistakes_left": self.bot_mistakes_left,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        # Coop mode: Bot plays smartly on the SAME shared board
        unsolved = self._unsolved_groups()
        if not unsolved:
            self.finished = True
            self.winner = "human"
            return None

        target = unsolved[0]
        tier = int(target["tier"])
        coop_prob = {"easy": 0.66, "normal": 0.78, "hard": 0.88}[level]
        self.move_count += 1

        if self._bot_rng.random() < coop_prob or self.mistakes_left == 1:
            # Bot solves cleanly (and protects team on last mistake!)
            word_set = frozenset(target["words"])
            self._solved_tiers.add(tier)
            solved_entry = _copy_group(target, solved_by="bot")
            self.solved_groups.append(solved_entry)
            self.remaining_words = [
                w for w in self.remaining_words if w not in word_set
            ]
            gain = TIER_SCORES[tier]
            self.bot_score += gain
            if len(self._solved_tiers) == 4:
                self.finished = True
                self.winner = "human"
                self.status_text = (
                    f"星穹搭档锁定最后一组【{target['tier_label']}·{target['title']}】，"
                    "双人协作完美通关！"
                )
                self.last_fx = {"type": "victory", "actor": "bot", "group": solved_entry}
            else:
                self.turn = "human"
                self.status_text = (
                    f"星穹搭档解出【{target['tier_label']}·{target['title']}】"
                    f"（已解 {len(self._solved_tiers)}/4 组），轮到你接力！"
                )
                self.last_fx = {"type": "bot_solve", "actor": "bot", "group": solved_entry}
            self._record_event(self.status_text)
            return {
                "ok": True,
                "action": "submit",
                "actor": "bot",
                "correct": True,
                "group": solved_entry,
                "mistakes_left": self.mistakes_left,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        # Realistic one-away miss in coop (gives useful signal to human!)
        self.mistakes_left = max(0, self.mistakes_left - 1)
        three_right = list(target["words"][:3])
        distractors = [w for w in self.remaining_words if w not in target["words"]]
        guess_words = three_right + ([self._bot_rng.choice(distractors)] if distractors else [])
        if len(guess_words) == 4:
            self._tried_guesses.add(frozenset(guess_words))
        self.turn = "human"
        self.status_text = (
            f"星穹搭档尝试组合「{'、'.join(guess_words)}」差一词命中！"
            f"（剩余容错 {self.mistakes_left} 次）轮到你来修正。"
        )
        self.last_fx = {
            "type": "bot_one_away",
            "actor": "bot",
            "words": guess_words,
            "one_away": True,
        }
        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "submit",
            "actor": "bot",
            "correct": False,
            "one_away": True,
            "mistakes_left": self.mistakes_left,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def resign(self, side: str = "human") -> dict[str, Any]:
        if self.finished:
            return {
                "ok": True,
                "action": "resign",
                "finished": True,
                "winner": self.winner,
                "seq": self.seq,
            }
        norm_side = str(side or "human").strip().lower()
        if norm_side not in ("human", "bot"):
            raise ValueError("认输方必须是 human 或 bot")
        self.finished = True
        if norm_side == "human":
            self.winner = "bot"
            self.status_text = "你选择认输，揭晓本局星穹连词全部答案。"
        else:
            self.winner = "human"
            self.status_text = "星穹对手认输，你赢得本局星穹连词！"
        self.last_fx = {"type": "resign", "actor": norm_side}
        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "resign",
            "actor": norm_side,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def public_snapshot(
        self,
        viewer_role: str = "human",
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool | None = None,
    ) -> dict[str, Any]:
        # Strictly NEVER leak unsolved group titles or word-to-group answers
        # until solved or finished (for both human and spectator!).
        del viewer_role, viewer_number, viewer_is_player
        solution_groups = (
            [_copy_group(g) for g in self._groups] if self.finished else []
        )
        bot_solved_summary = [
            {"tier": t, "tier_label": TIER_LABELS[t]}
            for t in self.bot_solved_tiers
        ]
        return {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
            "move_count": self.move_count,
            "seq": self.seq,
            "status_text": self.status_text,
            "summary": self.status_text,
            "events": [dict(ev) for ev in self.events[-16:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "puzzle_id": self.puzzle_id,
            "puzzle_theme": self.puzzle_theme,
            "puzzle_count": len(PUZZLE_BANK),
            "remaining_words": list(self.remaining_words),
            "solved_groups": [dict(g, words=list(g["words"])) for g in self.solved_groups],
            "solution_groups": solution_groups,
            "mistakes_left": self.mistakes_left,
            "max_mistakes": self.max_mistakes,
            "hints_left": self.hints_left,
            "max_hints": self.max_hints,
            "revealed_hints": [
                dict(h, sample_words=list(h["sample_words"]))
                for h in self.revealed_hints
            ],
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "human_busted": self.human_busted,
            "bot_solved_groups": bot_solved_summary,
            "bot_solved_count": len(self.bot_solved_tiers),
            "bot_mistakes_left": self.bot_mistakes_left,
            "bot_busted": self.bot_busted,
            "tier_meta": [dict(t) for t in TIER_META],
        }
