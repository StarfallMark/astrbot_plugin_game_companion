from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Literal

WavelengthPhase = Literal["clue", "dial", "reveal", "finished"]
SideBet = Literal["left", "right", ""]

MIN_PLAYERS = 2
MAX_PLAYERS = 6
DEFAULT_TARGET_PLAYERS = 2
DEFAULT_TARGET_SCORE = 10
DEFAULT_MAX_ROUNDS = 6
MAX_EVENTS = 80

TARGET_MIN = 12
TARGET_MAX = 88

# Scoring radii (fit strictly within [0, 100] for any target_center in 12..88)
BULLSEYE_RADIUS = 3  # 4 points
INNER_RADIUS = 7  # 3 points
OUTER_RADIUS = 12  # 2 points


@dataclass(frozen=True, slots=True)
class SpectrumCard:
    """One opposite-concept spectrum card with 5 calibrated Chinese clue bands."""

    id: str
    left: str
    right: str
    # 5 bands ordered from left to right:
    # 0: 12..26, 1: 27..42, 2: 43..57, 3: 58..73, 4: 74..88
    bands: tuple[tuple[str, ...], ...]

    def as_public_dict(self) -> dict[str, str]:
        return {"left": self.left, "right": self.right}


# 64 rich curated Chinese opposite-concept spectrum cards
SPECTRUM_CARDS: tuple[SpectrumCard, ...] = (
    SpectrumCard(
        "wl_01", "极冷", "极热",
        (("南极暴风雪", "液氮冰窖"), ("加满冰块的美式", "秋末清晨的霜"), ("室温白开水", "初春微风"), ("刚出笼的小笼包", "温泉泡池"), ("正午撒哈拉沙漠", "沸腾的火山熔岩")),
    ),
    SpectrumCard(
        "wl_02", "绝对静音", "震耳欲聋",
        (("真空宇宙", "凌晨三点的图书馆"), ("翻动书页声", "细雨落窗台"), ("咖啡馆背景音乐", "轻声交谈"), ("早高峰地铁进站", "体育场欢呼"), ("火箭发射现场", "摇滚音乐节前排")),
    ),
    SpectrumCard(
        "wl_03", "极其便宜", "天价奢侈",
        (("一粒回形针", "街边塑料袋"), ("一瓶矿泉水", "早餐包子"), ("一顿双人火锅", "普通蓝牙耳机"), ("旗舰智能手机", "名牌手工腕表"), ("私人喷气式飞机", "太空轨道空间站")),
    ),
    SpectrumCard(
        "wl_04", "软绵绵", "坚硬无比",
        (("现打棉花糖", "刚蒸好的舒芙蕾"), ("记忆棉枕头", "成熟牛油果"), ("橡胶橡皮擦", "厚实牛皮笔记本"), ("实木书桌", "花岗岩台阶"), ("天然金刚石", "钛合金装甲板")),
    ),
    SpectrumCard(
        "wl_05", "蜗牛龟速", "光速疾驰",
        (("冰川移动", "树懒打哈欠"), ("晚饭后散步", "老式脚踏三轮车"), ("城市公交车", "普通电动单车"), ("复兴号高铁", "F1 赛车直道"), ("太阳光束", "超音速流星")),
    ),
    SpectrumCard(
        "wl_06", "纯真可爱", "令人毛骨悚然",
        (("打滚的奶猫", "胖嘟嘟小仓鼠"), ("毛绒泰迪熊", "微笑的卡通太阳"), ("街头戴面具的默剧演员", "眼神深邃的黑猫"), ("半夜自动响起的老座钟", "荒废游乐园的摩天轮"), ("午夜空走廊的脚步声", "无灯古宅里的苍白人偶")),
    ),
    SpectrumCard(
        "wl_07", "极其无聊", "肾上腺素飙升",
        (("盯着白墙发呆", "抄写空白表格"), ("排队等叫号", "看冗长免责声明"), ("周末逛家居卖场", "拼五百片拼图"), ("密室逃脱倒计时", "过山车俯冲瞬间"), ("高空无伞翼装飞行", "世界杯点球大战绝杀")),
    ),
    SpectrumCard(
        "wl_08", "远古化石", "赛博未来",
        (("三叶虫化石", "石器时代壁画"), ("竹简古籍", "青铜编钟"), ("老式胶片相机", "千禧年翻盖手机"), ("全息投影舞台", "自动驾驶飞车"), ("戴森球恒星工程", "星际曲速跃迁引擎")),
    ),
    SpectrumCard(
        "wl_09", "一尘不染", "凌乱不堪",
        (("半导体无尘车间", "刚拆封的手术台"), ("五星级酒店客房", "极简主义样板间"), ("周末打扫过的书桌", "日常营业的小书店"), ("赶稿通宵后的电脑桌", "搬家打包中的客厅"), ("台风过境的露天仓库", "百年未清扫的地下阁楼")),
    ),
    SpectrumCard(
        "wl_10", "清淡寡味", "重口爆辣",
        (("蒸馏纯净水", "白水煮鸡胸肉"), ("清炖豆腐汤", "微甜小米粥"), ("番茄鸡蛋拌面", "蒜蓉清炒时蔬"), ("红油麻辣烫", "藤椒沸腾鱼"), ("重庆九宫格特辣老火锅", "死神辣椒浓缩酱")),
    ),
    SpectrumCard(
        "wl_11", "微如尘埃", "庞如星辰",
        (("空气中的花粉", "一颗细沙"), ("芝麻粒", "衬衫纽扣"), ("一个篮球", "家用双门冰箱"), ("十层写字楼", "远洋万吨邮轮"), ("木星气态巨行星", "银河系悬臂")),
    ),
    SpectrumCard(
        "wl_12", "人人皆知", "极度小众",
        (("太阳东升西落", "大熊猫爱吃竹子"), ("西游记孙悟空", "周杰伦青花瓷"), ("围棋定式打劫", "复古胶片冲洗"), ("拜占庭古币断代", "冰岛极地苔藓分类学"), ("十六世纪威尼斯密码手稿", "深海热泉古菌代谢谱")),
    ),
    SpectrumCard(
        "wl_13", "轻松上手", "地狱级难度",
        (("呼吸与眨眼", "按开关开灯"), ("煮一碗速食泡面", "骑共享单车"), ("学会弹一首简单吉他曲", "考取小型汽车驾照"), ("独自组装机械手表", "同声传译联合国辩论"), ("徒手攀登无保护绝壁", "独立证明黎曼猜想")),
    ),
    SpectrumCard(
        "wl_14", "完全虚构", "百分百真实",
        (("独角兽驾着彩虹马车", "会说话的魔法扫帚"), ("武侠轻功水上漂", "外星人秘密基地"), ("历史演义里的草船借箭", "都市深夜传闻"), ("昨晚窗外下过小雨", "手机电量正在下降"), ("地球绕着太阳公转", "水在标准大气压下零度结冰")),
    ),
    SpectrumCard(
        "wl_15", "极度安全", "命悬一线",
        (("盖着棉被睡午觉", "在草坪上晒太阳"), ("在公园塑胶跑道慢跑", "戴护具学滑冰"), ("雨天走青苔石阶", "深夜独自走陌生小巷"), ("风暴中驾驶小帆船", "在火山口边缘采样"), ("徒手拆除倒计时三秒的炸弹", "失压舱外漂浮太空")),
    ),
    SpectrumCard(
        "wl_16", "极其干燥", "湿漉漉",
        (("风干百年的木乃伊", "烈日晒透的饼干"), ("北方冬日暖气房", "刚烤好的吐司边"), ("春秋晴朗的公园", "微润的清晨草叶"), ("梅雨季挂满水珠的玻璃", "刚洗完没拧干的毛巾"), ("暴雨倾盆的瀑布正下方", "海底深处珊瑚礁")),
    ),
    SpectrumCard(
        "wl_17", "绝不外借", "随便拿去用",
        (("私人日记密码本", "贴身牙刷"), ("存满照片的主力手机", "收藏级限量手办"), ("常读的平装小说", "随身充电宝"), ("办公桌上的圆珠笔", "客厅里的雨伞"), ("餐桌上的免费纸巾", "景区门口的宣传折页")),
    ),
    SpectrumCard(
        "wl_18", "悲伤催泪", "爆笑喜剧",
        (("生离死别的站台告别", "忠犬在雪中苦等主人"), ("雨夜独自回家的背影", "毕业照泛黄的回忆"), ("平淡记录日常的散文", "带着微笑的怀旧老电影"), ("脱口秀开放麦段子", "谐音梗冷笑话合集"), ("全员乌龙的荒诞喜剧巅峰", "相声名段全场笑到拍桌")),
    ),
    SpectrumCard(
        "wl_19", "极度健康", "热量炸弹",
        (("清蒸西兰花配白水", "羽衣甘蓝无糖汁"), ("全麦三明治配水煮蛋", "清淡杂粮粥"), ("家常番茄牛肉面", "微糖鲜果酸奶杯"), ("芝士培根双层汉堡", "满杯珍珠奶盖奶茶"), ("油炸裹糖芝士瀑布甜甜圈", "宵夜三层奶油炸鸡全家桶")),
    ),
    SpectrumCard(
        "wl_20", "轻如鸿毛", "重如泰山",
        (("飘落的蒲公英绒毛", "一根鸟羽"), ("一张明信片", "空易拉罐"), ("一瓶一升装牛奶", "装满书的双肩包"), ("实木双人沙发", "家用小轿车"), ("满载货物的万吨货轮", "喜马拉雅花岗岩峰峦")),
    ),
    SpectrumCard(
        "wl_21", "一闪而过", "天荒地老",
        (("夏夜划过的流星", "相机快门咔嚓一声"), ("红绿灯倒数三秒", "煮开一壶水的时间"), ("一场两小时的电影", "一个悠闲的周末下午"), ("大学四年青春岁月", "古树生长百年年轮"), ("大陆板块漂移纪元", "宇宙恒星演化亿万年")),
    ),
    SpectrumCard(
        "wl_22", "绝对私密", "公开透明",
        (("银行卡支付密码", "心底藏了十年的暗恋"), ("个人体检详细报告", "手机相册隐藏夹"), ("朋友圈仅三天可见的动态", "工位上的便签纸"), ("个人微博公开主页", "公司大厅值班表"), ("广场LED大屏实时公告", "全球直播的奥运会开幕式")),
    ),
    SpectrumCard(
        "wl_23", "极度圆滑", "棱角分明",
        (("抛光玻璃弹珠", "水滴表面张力"), ("鹅卵石", "饱满的汤圆"), ("带圆角的智能手机", "削过边的木头积木"), ("标准六面体魔方", "折纸千纸鹤"), ("精密钻石切面", "锋利的水晶多面体棱镜")),
    ),
    SpectrumCard(
        "wl_24", "彻头彻尾的坏习惯", "模范好习惯",
        (("通宵熬夜刷手机到天亮", "从不刷牙直接睡"), ("拖延到截止前一分钟", "吃零食不看配料表"), ("偶尔赖床十分钟", "边听播客边整理房间"), ("每天喝足八杯温水", "睡前阅读半小时纸质书"), ("早睡早起坚持晨跑十年", "凡事提前规划且日日复盘")),
    ),
    SpectrumCard(
        "wl_25", "臭气熏天", "芬芳扑鼻",
        (("烈日暴晒的垃圾中转站", "发霉变质的臭鸡蛋"), ("放了三天的运动袜", "浓烈螺蛳粉酸笋汤"), ("刚印刷出来的报纸油墨", "雨后潮湿的水泥地"), ("清晨现磨拿铁咖啡香", "刚洗完阳光晒干的被子"), ("盛开满园的雨后茉莉花", "顶级天然玫瑰精油")),
    ),
    SpectrumCard(
        "wl_26", "漆黑伸手不见五指", "刺眼炫目",
        (("深海万米无光带", "拉严窗帘的无灯地下室"), ("月光微弱的乡间小路", "影院散场前的走廊灯"), ("阴天午后的书房", "温暖的台灯阅读光"), ("盛夏正午的白沙滩", "舞台聚光灯直射"), ("正午直视烈日", "电焊瞬间爆闪弧光")),
    ),
    SpectrumCard(
        "wl_27", "极度理智", "全凭冲动",
        (("按数学公式推导的证明", "精算师做的风险模型"), ("货比三家后再下单", "列清单去超市采购"), ("看心情决定今晚吃什么", "路过甜品店顺手买个蛋糕"), ("深夜打折一口气清空购物车", "临时买机票说走就走"), ("连攻略都不看直接裸辞环球旅行", "一时上头豪掷全部积蓄")),
    ),
    SpectrumCard(
        "wl_28", "绝对必需品", "纯属智商税摆设",
        (("空气与干净饮用水", "冬夜里的保暖衣物"), ("日常通勤的鞋子", "照明电灯"), ("桌面香薰蜡烛", "造型别致的马克杯"), ("只用过一次的酸奶机", "花里胡哨的香蕉切片器"), ("号称改运的塑料量子挂坠", "镀金防辐射贴纸")),
    ),
    SpectrumCard(
        "wl_29", "极度悲观", "盲目乐观",
        (("出门带伞还担心天塌下来", "刚开学就觉得必挂科"), ("总先做好最坏打算", "雨天觉得衣服肯定晾不干"), ("顺其自然走一步看一步", "觉得明天大概是个好天气"), ("买张彩票就开始挑海景房", "零复习觉得考场能超常发挥"), ("坚信明天就会中头奖实现财富自由", "觉得宇宙万物都在暗中偏爱自己")),
    ),
    SpectrumCard(
        "wl_30", "纯粹工作", "纯粹玩乐",
        (("通宵核对年度财务报表", "在工位写周报与KPI复盘"), ("参加跨部门项目例会", "整理客户需求文档"), ("公司团建兼职头脑风暴", "带着笔记本在海边远程办公"), ("和老友约桌游喝奶茶", "周末窝在沙发打通关RPG"), ("全员欢呼的游乐园通票狂欢日", "无忧无虑的夏夜露营篝火派对")),
    ),
    SpectrumCard(
        "wl_31", "极其古老的传说", "昨天的热搜梗",
        (("盘古开天辟地", "女娲补天神话"), ("三国赤壁之战", "唐诗三百首名句"), ("童年暑假必播的经典老剧", "千禧年QQ空间火星文"), ("今年爆火的短视频BGM", "流行一整季的网红奶茶"), ("半小时前刚冲上榜一的新热搜", "今早全网刷屏的魔性表情包")),
    ),
    SpectrumCard(
        "wl_32", "孤僻独行侠", "社交恐怖分子",
        (("独居雪山木屋十年的隐士", "戴降噪耳机缩在角落不说话"), ("喜欢独自看电影吃饭", "聚会时安静微笑倾听"), ("和熟人聊得来、对生人客气", "能自然接话的普通上班族"), ("团建主动暖场组织游戏", "电梯里也能和陌生人聊成朋友"), ("三分钟加遍全车厢微信的社牛", "刚进场就能带全场大合唱的麦霸")),
    ),
    SpectrumCard(
        "wl_33", "极其粗糙", "丝滑细腻",
        (("建筑工地粗砾砂纸", "风化龟裂的干树皮"), ("粗麻编织袋", "未打磨的毛坯砖墙"), ("普通牛皮纸封面", "纯棉牛仔裤布料"), ("陶瓷釉面茶杯", "顶级缎面真丝睡衣"), ("婴儿刚洗完澡的脸颊", "高刷新率微弧玻璃触感")),
    ),
    SpectrumCard(
        "wl_34", "完全不可预测", "精准如钟表",
        (("彩票双色球开奖号码", "下个月的蝴蝶效应天气"), ("猫主子下一秒想不想让你摸", "早高峰哪条路突然堵车"), ("朋友约饭会不会迟到五分钟", "快递大概明天下午送到"), ("高铁正点发车时刻表", "每周一早上准时响起的闹钟"), ("原子钟震荡频率", "日食与潮汐的天文历法")),
    ),
    SpectrumCard(
        "wl_35", "极度甜腻", "苦到怀疑人生",
        (("纯蜂蜜浇炼乳糖浆", "高糖马卡龙夹焦糖"), ("全糖珍珠烤奶茶", "熟透的红富士苹果"), ("微甜气泡苏打水", "淡奶拿铁咖啡"), ("百分之八十五黑巧克力", "不加糖的冰美式"), ("纯苦瓜生榨原汁", "中药黄连浓煎汤")),
    ),
    SpectrumCard(
        "wl_36", "纯天然野生", "全人工合成",
        (("原始热带雨林古树", "喜马拉雅冰川融水"), ("散养山林走地鸡", "手工采摘的野蜂蜜"), ("城市公园人工湖绿地", "温室大棚栽培草莓"), ("不锈钢保温杯", "工厂注塑拼接积木"), ("实验室合成高分子塑料", "完全由代码生成的虚拟世界")),
    ),
    SpectrumCard(
        "wl_37", "低调隐形", "高调炸街",
        (("穿灰色卫衣融入早高峰人群", "会议室角落静音的听众"), ("素雅米白帆布包", "没有商标的纯色T恤"), ("设计精致的学院风外套", "带小徽章的限量球鞋"), ("亮橙色敞篷跑车", "红毯上的闪耀亮片礼服"), ("全身霓虹灯牌自带音响出场", "烟花齐放的巨星巡演空降")),
    ),
    SpectrumCard(
        "wl_38", "纸上谈兵", "硬核实战",
        (("闭门造车的空想PPT", "从未下厨却点评米其林"), ("看完教程觉得自己学会了", "在模拟器里练过两局"), ("跟着菜谱第一次做可乐鸡翅", "周末去球场打一场友谊赛"), ("一线急诊科资深主治医师", "十年老木匠徒手做榫卯"), ("登顶珠峰的职业高山向导", "航天员完成出舱机械臂维修")),
    ),
    SpectrumCard(
        "wl_39", "极易破碎", "坚不可摧",
        (("肥皂泡泡", "风中将散的蒲公英"), ("薄胎高脚红酒杯", "刚煮好的溏心蛋"), ("普通陶瓷饭碗", "硬壳行李箱"), ("铸铁炖锅", "老式诺基亚直板手机"), ("银行金库厚钢防爆门", "花岗岩山体地下掩体")),
    ),
    SpectrumCard(
        "wl_40", "极度节俭", "挥金如土",
        (("塑料袋洗净晾干反复用十次", "牙膏挤到扁平还要剪开刮"), ("出门自带水杯绝不买瓶装水", "每笔账都记在省钱表格里"), ("按需消费偶尔犒劳自己", "打折季挑几件实用冬装"), ("看中限量手办直接全套抱走", "周末飞去邻国只为吃顿拉面"), ("包下整座海岛放烟花庆生", "拍卖会连举牌不看价格")),
    ),
    SpectrumCard(
        "wl_41", "完全没用的超能力", "逆天顶级神力",
        (("让指甲长快零点一毫米", "精准知道昨晚蚊子飞去哪了"), ("永远不会把吐司烤焦", "一秒叠好刚晒干的袜子"), ("能听懂小区流浪猫聊天", "过目不忘背诵所有菜单"), ("自由瞬移到地球任意角落", "用意念操控风雷与水流"), ("随意暂停并倒流整个宇宙时间", "言出法随改写物理法则")),
    ),
    SpectrumCard(
        "wl_42", "极度尴尬", "帅气拉风",
        (("大庭广众踩空楼梯平地摔", "错把陌生人背影拍肩喊妈"), ("发言忘词冷场十秒", "发错微信群撤回失败"), ("平常走路步履稳健", "在聚会上自然接住话题"), ("单手精准接住飞来的篮球", "聚光灯下流畅独奏电吉他"), ("绝境最后一秒压哨三分绝杀", "披风猎猎从直升机索降登场")),
    ),
    SpectrumCard(
        "wl_43", "早起鸟世界", "深夜猫头鹰主场",
        (("清晨五点的早市豆浆摊", "公园太极拳晨练队"), ("七点半的早班地铁", "刚开门的社区面包房"), ("下午两点的咖啡馆", "傍晚夕阳下的操场"), ("晚上十点的夜市烧烤摊", "午夜首映场电影院"), ("凌晨三点的通宵游戏厅", "四点钟独自亮的写字楼顶灯")),
    ),
    SpectrumCard(
        "wl_44", "极度抽象", "写实具象",
        (("康定斯基的几何色块狂想", "无歌词的先锋电子噪音"), ("写意水墨泼彩山水", "象征派朦胧短诗"), ("日式清新插画绘本", "建筑手绘透视草图"), ("古典油画人物肖像", "纪录片纪实长镜头"), ("八K微距高清证件照", "一比一工业精密测绘图")),
    ),
    SpectrumCard(
        "wl_45", "绝对反派", "纯粹正派英雄",
        (("企图毁灭星球的灭世魔王", "背后捅刀的阴险叛徒"), ("贪婪刻薄的守财奴反派", "总爱设陷阱的坏巫师"), ("亦正亦邪的江湖赏金猎人", "爱捉弄人的顽皮怪盗"), ("关键时刻挺身而出的普通邻居", "嫉恶如仇的侠义剑客"), ("舍己为人守护苍生的光明圣骑士", "一生奉献公益的平民英雄")),
    ),
    SpectrumCard(
        "wl_46", "极度短暂的流行", "永恒经典",
        (("三天就过气的挑战短视频", "只火了一周的猎奇饮品"), ("某年夏天的网红打卡墙", "季度限定联名款拖鞋"), ("口碑不错的十年热门剧", "人手一双的经典小白鞋"), ("贝多芬命运交响曲", "莎士比亚四大悲剧"), ("唐诗宋词传世名篇", "莫扎特与蒙娜丽莎的微笑")),
    ),
    SpectrumCard(
        "wl_47", "极度紧凑忙碌", "彻底躺平放空",
        (("双十一零点的客服与物流仓", "急诊手术室抢救时刻"), ("期末考试前夜连夜复习", "早高峰连轴转开五个会"), ("按部就班的普通工作日", "周末上午慢悠悠买菜做饭"), ("午后阳台喝茶看云飘", "温泉旅馆泡完澡发呆"), ("海岛吊床听海浪睡到自然醒", "断网一周纯发呆看星空")),
    ),
    SpectrumCard(
        "wl_48", "极致简约", "繁复华丽",
        (("纯白墙面挂一颗黑点", "一页白纸只写一个字"), ("无印风格原木小方桌", "纯黑极简金属名片盒"), ("温馨简约的北欧小客厅", "经典格子纹羊绒围巾"), ("巴洛克风格雕花吊灯", "满绣金丝凤凰的中式嫁衣"), ("凡尔赛宫镜厅全景穹顶", "镶满千颗宝石的皇家权杖")),
    ),
    SpectrumCard(
        "wl_49", "绝佳约会地点", "灾难约会地点",
        (("星光洒满湖面的屋顶观景餐厅", "樱花飘落的浪漫海滨栈道"), ("氛围温馨的小众独立书店", "灯光柔和的爵士乐清吧"), ("热闹的商场美食广场", "普通连锁电影院"), ("排两小时队的闷热游乐场", "信号全无的蚊子密林"), ("喧闹刺耳的装修建材市场", "气氛凝重的医院急诊大厅")),
    ),
    SpectrumCard(
        "wl_50", "纯运气看脸", "纯实力说话",
        (("抛硬币猜正反面", "盲盒抽隐藏款手办"), ("石头剪刀布一局定胜负", "麻将起手摸天胡"), ("德州扑克短局博弈", "斗地主看手牌再算牌"), ("网球五盘三胜制决赛", "钢琴国际大赛现场演奏"), ("国际象棋慢棋巅峰对决", "奥林匹克百米短跑决赛")),
    ),
    SpectrumCard(
        "wl_51", "完全不耐饿", "顶饱一整天",
        (("一口空气气泡水", "两片薄荷润喉糖"), ("一根黄瓜配几颗圣女果", "一小碗清汤蛋花"), ("一份标准日式拉面", "两个肉包加一杯豆浆"), ("满满一大碗红烧牛肉盖饭", "厚切牛排配土豆泥意面"), ("连吃三轮的烤肉自助盛宴", "超大份硬核碳水双拼肘子饭")),
    ),
    SpectrumCard(
        "wl_52", "极其脆弱易怒", "情绪稳如泰山",
        (("一点火星就炸的火药桶", "游戏输一局就摔键盘"), ("堵车两分钟就开始按喇叭", "被插队立刻脸色铁青"), ("平时温和但碰底线会反驳", "深呼吸三秒化解小烦恼"), ("面对突发故障冷静排查的老工程师", "暴雨延误仍淡定看书的旅人"), ("泰山崩于前而色不变的禅修大师", "历经风雨始终从容的航天总指挥")),
    ),
    SpectrumCard(
        "wl_53", "最怕被父母看到", "最想拿去炫耀",
        (("深夜浏览器历史记录", "藏在床底的零分考卷"), ("满屏外卖订单和熬夜记录", "冲动买的一堆吃灰盲盒"), ("普普通通的日常朋友圈", "中规中矩的工作笔记本"), ("自己亲手做出的一桌好菜", "跑完人生第一个半程马拉松"), ("名校录取通知书与一等奖杯", "登报表彰的杰出成就奖章")),
    ),
    SpectrumCard(
        "wl_54", "极度科技感", "原始手工艺",
        (("空间站机械臂与量子芯片", "脑机接口全息控制台"), ("旗舰折叠屏人工智能终端", "激光雷达扫地机器人"), ("机械按键复古蓝牙键盘", "手摇磨豆的摩卡咖啡壶"), ("手工拉坯烧制的粗陶茶碗", "外婆一针一线纳的千层底布鞋"), ("纯手工竹编斗笠", "钻木取火与结绳记事")),
    ),
    SpectrumCard(
        "wl_55", "极其容易上瘾", "碰一次就想放弃",
        (("刷到停不下来的短视频瀑布", "再来一回合的策略神作"), ("嗑起来停不了嘴的焦糖瓜子", "连追十集的悬疑热播剧"), ("每天来一杯的拿铁咖啡", "偶尔玩两局的休闲消消乐"), ("枯燥繁琐的手动贴发票", "五公里逆风长跑拉练"), ("生嚼无糖纯黑苦瓜片", "通宵手抄一万遍拉丁词典")),
    ),
    SpectrumCard(
        "wl_56", "极度浪漫", "极度务实",
        (("在极光下用吉他弹唱写给你的歌", "跨越千里只为送一束雨后玫瑰"), ("手写一封盖着火漆印的情书", "山顶搭帐篷一起等流星雨"), ("纪念日准备一顿烛光晚餐", "记住对方随口提过的小喜好"), ("冬天直接送两条加厚秋裤", "结婚礼物送一台双门大冰箱"), ("约会全程计算性价比并开具发票", "只谈房贷利率与理财年化")),
    ),
    SpectrumCard(
        "wl_57", "童年最爱", "长大后才懂的快乐",
        (("小卖部五毛钱的跳跳糖", "暑假守在电视前看动画片"), ("游乐园旋转木马和棉花糖", "集齐整套零食附赠卡片"), ("热气腾腾的街头烤红薯", "和朋友逛街喝一杯冰柠檬茶"), ("独自逛超市挑新鲜食材做饭", "雨夜泡脚喝一壶热普洱"), ("周末无人打扰地睡满十小时", "把家里收纳得整整齐齐看存款增长")),
    ),
    SpectrumCard(
        "wl_58", "极其小巧便携", "完全搬不动",
        (("一枚微型存储卡", "口袋里的蓝牙耳机盒"), ("轻薄折叠雨伞", "平装口袋书"), ("十四寸轻薄笔记本电脑", "登机用二十寸拉杆箱"), ("双开门立式大冰箱", "实木三角大钢琴"), ("整栋钢筋水泥写字楼", "屹立千年的埃及胡夫金字塔")),
    ),
    SpectrumCard(
        "wl_59", "完全靠直觉", "完全靠严谨推理",
        (("闭着眼睛盲选一个选项", "一见钟情说不清理由"), ("逛街凭第一眼感觉挑衣服", "做梦醒来觉得今天要走运"), ("买西瓜拍两下听声音判断", "下棋兼顾棋感与计算"), ("律师逐条比对合同漏洞", "侦探根据不在场证明排疑"), ("数学家写完十页严密证明", "法医用DNA光谱锁定唯一真凶")),
    ),
    SpectrumCard(
        "wl_60", "最不适合当宠物", "终极梦中情宠",
        (("成年野生霸王龙", "深海十米大王乌贼"), ("暴躁的野生非洲雄狮", "剧毒眼镜王蛇"), ("爱拆家的精力旺盛哈士奇", "高冷但好养的小乌龟"), ("温顺粘人的金毛巡回犬", "软萌爱蹭人的英短蓝猫"), ("不掉毛会卖萌还懂人话的星穹灵猫", "听话治愈且永远健康的布偶猫")),
    ),
    SpectrumCard(
        "wl_61", "极度烧脑", "完全放空大脑",
        (("多重反转的时间循环硬核科幻", "九宫格进阶数独与桥牌大赛"), ("经典推理剧本杀凶案还原", "学习一门全新编程语言"), ("轻度解谜休闲益智游戏", "边听音乐边拼千片拼图"), ("躺着看美食探店慢综艺", "在沙滩上看海浪一起一伏"), ("看着洗衣机滚筒转圈发呆", "闭眼听白噪音放空入睡")),
    ),
    SpectrumCard(
        "wl_62", "最糟糕的礼物", "满分惊喜礼物",
        (("过期的半包受潮苏打饼干", "印着公司logo的塑料扇子"), ("一本厚重的成功学二手旧书", "尺码小两号的土味毛衣"), ("通用商场购物卡", "包装精美的护手霜礼盒"), ("对方念叨半年却舍不得买的耳机", "亲手制作记录点滴的回忆相册"), ("圆梦级双人极光旅行全包机票", "恰好戳中心坎的定制梦想大礼")),
    ),
    SpectrumCard(
        "wl_63", "绝对不能迟到", "迟到一小时也无所谓",
        (("国际航班登机关闭前", "高考开考铃声响起"), ("自己的婚礼入场仪式", "重要终面一对一面试"), ("和朋友约好的电影开场", "公司例行部门周会"), ("周末下午自由流动的艺术展", "全天开放的公园野餐聚会"), ("没有固定开场的海边发呆约会", "自己定下的今天随便逛逛计划")),
    ),
    SpectrumCard(
        "wl_64", "一文不值的废话", "醍醐灌顶的金句",
        (("听君一席话如听一席话", "今天下雨所以地上湿了"), ("多喝热水注意休息", "早睡早起身体好"), ("凡事留一线日后好相见", "实践是检验真理的标准"), ("种一棵树最好的时间是十年前，其次是现在", "未经审视的人生不值得过"), ("仰望星空的同时亦要脚踏实地", "真正重要的东西用眼睛是看不见的")),
    ),
)

assert len(SPECTRUM_CARDS) == 64


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(slots=True)
class WavelengthSeat:
    """One seated player (human or AI) in a Wavelength match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    score: int = 0
    submitted: bool = False
    last_action: str = ""


def _parse_seats(players: list[dict[str, Any]]) -> list[WavelengthSeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星盘波长需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[WavelengthSeat] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(players):
        if not isinstance(raw, dict) or not str(raw.get("seat_id") or "").strip():
            raise ValueError(f"第 {index + 1} 位玩家缺少有效的 seat_id")
        seat_id = str(raw.get("seat_id") or "").strip()
        if seat_id in seen_ids:
            raise ValueError(f"座位编号重复：{seat_id}")
        seen_ids.add(seat_id)
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"座位 {seat_id} 的 visitor_number 无效")
        name = str(raw.get("name") or seat_id).strip() or seat_id
        is_ai = bool(raw.get("is_ai", False))
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            WavelengthSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class WavelengthGame:
    """Server-authoritative 2–6 player 《星盘波长》 (Wavelength) engine.

    Privacy invariants:
    - ``target_center`` (12..88) is visible ONLY to the rotating Psychic during
      ``"clue"`` and ``"dial"`` phases, and strictly ``None`` for all non-psychic
      players and spectators until ``"reveal"`` or ``"finished"``.
    - ``events``, ``summary``, and ``last_fx`` NEVER contain ``target_center``
      before ``"reveal"``.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        seed: int | None = None,
        target_score: int = DEFAULT_TARGET_SCORE,
        max_rounds: int = DEFAULT_MAX_ROUNDS,
        **options: Any,
    ) -> None:
        _ = options
        if not _is_strict_int(target_score) or not (4 <= target_score <= 40):
            raise ValueError("target_score 必须在 4 到 40 之间")
        if not _is_strict_int(max_rounds) or not (2 <= max_rounds <= 12):
            raise ValueError("max_rounds 必须在 2 到 12 之间")

        self.game_type: str = "wavelength"
        self.seats: list[WavelengthSeat] = _parse_seats(players)
        self._seat_map: dict[str, WavelengthSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        self.target_score: int = int(target_score)
        self.max_rounds: int = int(max_rounds)

        self.phase: WavelengthPhase = "clue"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""

        self._deck: list[SpectrumCard] = list(SPECTRUM_CARDS)
        self._rng.shuffle(self._deck)

        self._psychic_index: int = 0
        self._current_card: SpectrumCard = self._draw_card()
        self._target_center: int = self._rng.randint(TARGET_MIN, TARGET_MAX)

        self.clue: str = ""
        self.dial_pos: int = 50
        self.dial_locked_by: str | None = None
        self.side_bet: SideBet = ""
        self.last_round_points: int = 0
        self.total_coop_score: int = 0

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        psychic = self.seats[self._psychic_index]
        self.summary: str = (
            f"第 1/{self.max_rounds} 轮：光谱「{self._current_card.left} ↔ "
            f"{self._current_card.right}」，等待灵媒 {psychic.name} 给出提示词"
        )
        self._record_event(
            {
                "kind": "round_start",
                "round": self.round,
                "psychic_seat_id": psychic.seat_id,
                "spectrum": self._current_card.as_public_dict(),
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Properties & Contract Helpers
    # ------------------------------------------------------------------

    @property
    def psychic_seat_id(self) -> str:
        return self.seats[self._psychic_index].seat_id

    @property
    def current_seat_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "clue":
            return self.psychic_seat_id
        if self.phase == "dial":
            guesser = self._active_guesser_seat()
            return guesser.seat_id if guesser is not None else None
        if self.phase == "reveal":
            # Prefer a human seat so AI won't skip the reveal animation prematurely
            human = next((s for s in self.seats if not s.is_ai), None)
            if human is not None:
                return human.seat_id
            return self.seats[0].seat_id
        return None

    def did_seat_win(self, seat_id: str) -> bool:
        return bool(
            self.finished and self.winner == "team" and seat_id in self._seat_map
        )

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished or self.winner != "team":
            return []
        return [
            s.visitor_number for s in self.seats if s.visitor_number is not None
        ]

    def human_won(self, visitor_number: int | None = None) -> bool:
        winners = self.winning_visitor_numbers()
        if visitor_number is not None:
            if not _is_strict_int(visitor_number):
                return False
            return int(visitor_number) in winners
        return bool(winners)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _draw_card(self) -> SpectrumCard:
        if not self._deck:
            self._deck = list(SPECTRUM_CARDS)
            self._rng.shuffle(self._deck)
        return self._deck.pop()

    def _get_seat(self, seat_id: str) -> WavelengthSeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> WavelengthSeat | None:
        if viewer_number is None or not _is_strict_int(viewer_number):
            return None
        num = int(viewer_number)
        for seat in self.seats:
            if seat.visitor_number == num:
                return seat
        return None

    def _active_guesser_seat(self) -> WavelengthSeat | None:
        n = len(self.seats)
        non_psychics = [
            self.seats[(self._psychic_index + offset) % n]
            for offset in range(1, n)
        ]
        # Prefer human guessers over AI guessers so humans can interactively steer the dial
        for seat in non_psychics:
            if not seat.is_ai:
                return seat
        return non_psychics[0] if non_psychics else None

    def _emit_fx(self, kind: str, **payload: Any) -> dict[str, Any]:
        self._fx_seq += 1
        fx: dict[str, Any] = {"id": self._fx_seq, "kind": kind, **payload}
        self.last_fx = fx
        return fx

    def _record_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self.seq += 1
        entry = {"seq": self.seq, **event}
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(entry)

    @staticmethod
    def score_distance(distance: int) -> tuple[int, str]:
        if distance <= BULLSEYE_RADIUS:
            return 4, "红心正中（4 分）"
        if distance <= INNER_RADIUS:
            return 3, "内圈共鸣（3 分）"
        if distance <= OUTER_RADIUS:
            return 2, "外圈命中（2 分）"
        return 0, "偏离波段（0 分）"

    @staticmethod
    def _band_index_for(center: int) -> int:
        if center <= 26:
            return 0
        if center <= 42:
            return 1
        if center <= 57:
            return 2
        if center <= 73:
            return 3
        return 4

    # ------------------------------------------------------------------
    # External Clue Injection & Optional LLM Prompt Helper
    # ------------------------------------------------------------------

    def build_llm_clue_prompt(self) -> dict[str, str]:
        """Build a prompt pair so an optional external LLM can author a Psychic clue."""
        card = self._current_card
        system = (
            "你正在参与合作派对游戏《星盘波长（Wavelength）》，担任本轮灵媒。"
            "请根据给定的两极光谱与秘密目标刻度（0代表最左端，100代表最右端），"
            "给出一个凝练、有趣、具象的中文提示词（2到14字），引导队友把指针拨到目标刻度。"
            "严格禁止在提示词中直接说出任何数字、百分比、左右位置或直接照抄光谱端点词。"
            "只输出提示词本身，不要附加任何解释或引号。"
        )
        user = (
            f"光谱左端（0）：{card.left}\n"
            f"光谱右端（100）：{card.right}\n"
            f"秘密目标刻度：{self._target_center}/100\n"
            "请给出一个绝妙的中文提示词："
        )
        return {"system": system, "user": user}

    def inject_clue(
        self, clue: str, *, seat_id: str | None = None
    ) -> dict[str, Any]:
        """Convenience wrapper for injecting an externally generated Psychic clue."""
        target_seat = seat_id or self.psychic_seat_id
        return self.apply_seat_action(
            target_seat, {"action": "give_clue", "clue": clue}
        )

    # ------------------------------------------------------------------
    # Unified Action Dispatcher
    # ------------------------------------------------------------------

    def apply_seat_action(self, seat_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Execute one validated player action for ``seat_id``."""
        if self.finished:
            raise ValueError("本局星盘波长已经结束")
        if not isinstance(payload, dict):
            raise ValueError("操作参数必须是字典")
        action = str(payload.get("action") or "").strip()
        if not action:
            raise ValueError("缺少 action 字段")

        if action == "give_clue":
            clue = str(payload.get("clue") or "").strip()
            return self._action_give_clue(seat_id, clue)

        if action == "set_dial":
            pos_raw = payload.get("position")
            if isinstance(pos_raw, bool) or not isinstance(pos_raw, (int, float)):
                raise ValueError("星盘刻度 position 必须是 0 到 100 之间的数值")
            pos = int(round(pos_raw))
            lock = bool(payload.get("lock", False))
            side_bet = str(payload.get("side_bet") or "").strip()
            return self._action_set_dial(seat_id, pos, lock=lock, side_bet=side_bet)

        if action == "next_round":
            return self._action_next_round(seat_id)

        raise ValueError(f"不支持的操作类型：{action}")

    # ------------------------------------------------------------------
    # Action Implementations
    # ------------------------------------------------------------------

    def _action_give_clue(self, seat_id: str, clue: str) -> dict[str, Any]:
        if self.phase != "clue":
            raise ValueError("当前不在灵媒出题阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.psychic_seat_id:
            raise ValueError("只有本轮灵媒才能给出提示词")
        cleaned = " ".join(clue.split())
        if not cleaned:
            raise ValueError("提示词不能为空")
        if len(cleaned) > 40:
            raise ValueError("提示词长度不能超过 40 个字")

        self.clue = cleaned
        seat.submitted = True
        seat.last_action = f"给出提示「{cleaned}」"
        self.phase = "dial"
        guesser = self._active_guesser_seat()
        guesser_name = guesser.name if guesser else "队友"
        self.summary = (
            f"灵媒 {seat.name} 给出提示「{cleaned}」！请 {guesser_name} 校准星盘指针并锁定"
        )
        self._emit_fx(
            "wl_clue",
            seat_id=seat.seat_id,
            name=seat.name,
            clue=cleaned,
        )
        return self._record_event(
            {
                "kind": "clue",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "clue": cleaned,
                "text": self.summary,
            }
        )

    def _action_set_dial(
        self,
        seat_id: str,
        position: int,
        *,
        lock: bool,
        side_bet: str = "",
    ) -> dict[str, Any]:
        if self.phase != "dial":
            raise ValueError("当前不在拨盘猜波长阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id == self.psychic_seat_id:
            raise ValueError("灵媒知晓秘密刻度，不能参与拨盘")
        if not (0 <= position <= 100):
            raise ValueError("星盘刻度必须在 0 到 100 之间")
        if side_bet not in ("", "left", "right"):
            raise ValueError("side_bet 只能为 left、right 或空字符串")

        self.dial_pos = position
        if side_bet:
            self.side_bet = side_bet  # type: ignore[assignment]

        if not lock:
            seat.last_action = f"微调星盘至 {position}"
            self.summary = (
                f"{seat.name} 将星盘指针微调至刻度 {position}（尚未锁定）"
            )
            return self._record_event(
                {
                    "kind": "dial_adjust",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "dial_pos": position,
                    "text": self.summary,
                }
            )

        # Lock dial & reveal hidden target!
        self.dial_locked_by = seat.seat_id
        seat.submitted = True
        distance = abs(position - self._target_center)
        points, band_label = self.score_distance(distance)
        self.last_round_points = points
        self.total_coop_score += points

        psychic = self.seats[self._psychic_index]
        psychic.score += points
        seat.score += points
        seat.last_action = f"锁定刻度 {position}（+{points} 分）"

        self.phase = "reveal"
        self.summary = (
            f"{seat.name} 锁定刻度 {position}！目标揭晓为 {self._target_center}，"
            f"{band_label}（团队总分 {self.total_coop_score}/{self.target_score}）"
        )
        self._emit_fx(
            "wl_reveal",
            seat_id=seat.seat_id,
            name=seat.name,
            dial_pos=position,
            target_center=self._target_center,
            points=points,
            band_label=band_label,
            total_coop_score=self.total_coop_score,
        )
        return self._record_event(
            {
                "kind": "reveal",
                "round": self.round,
                "seat_id": seat.seat_id,
                "name": seat.name,
                "dial_pos": position,
                "target_center": self._target_center,
                "points": points,
                "total_coop_score": self.total_coop_score,
                "text": self.summary,
            }
        )

    def _action_next_round(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "reveal":
            raise ValueError("当前不在揭晓阶段，无法进入下一轮")
        seat = self._get_seat(seat_id)

        # Check victory / completion conditions
        if self.total_coop_score >= self.target_score:
            self.finished = True
            self.phase = "finished"
            self.winner = "team"
            self.winner_label = (
                f"星盘完美共鸣！团队在第 {self.round} 轮达成 "
                f"{self.total_coop_score}/{self.target_score} 分！"
            )
            self.summary = self.winner_label
            self._emit_fx(
                "wl_win",
                total_coop_score=self.total_coop_score,
                target_score=self.target_score,
            )
            return self._record_event(
                {
                    "kind": "finish",
                    "won": True,
                    "total_coop_score": self.total_coop_score,
                    "text": self.winner_label,
                }
            )

        if self.round >= self.max_rounds:
            self.finished = True
            self.phase = "finished"
            self.winner = "miss"
            self.winner_label = (
                f"全部 {self.max_rounds} 轮结束，团队最终获得 "
                f"{self.total_coop_score}/{self.target_score} 分，距离共鸣仅差一步！"
            )
            self.summary = self.winner_label
            self._emit_fx(
                "wl_lose",
                total_coop_score=self.total_coop_score,
                target_score=self.target_score,
            )
            return self._record_event(
                {
                    "kind": "finish",
                    "won": False,
                    "total_coop_score": self.total_coop_score,
                    "text": self.winner_label,
                }
            )

        # Advance to next round & rotate Psychic
        self.round += 1
        self._psychic_index = (self._psychic_index + 1) % len(self.seats)
        self._current_card = self._draw_card()
        self._target_center = self._rng.randint(TARGET_MIN, TARGET_MAX)
        self.clue = ""
        self.dial_pos = 50
        self.dial_locked_by = None
        self.side_bet = ""
        self.last_round_points = 0
        for s in self.seats:
            s.submitted = False
        self.phase = "clue"

        psychic = self.seats[self._psychic_index]
        seat.last_action = "开启下一轮"
        self.summary = (
            f"第 {self.round}/{self.max_rounds} 轮：光谱「{self._current_card.left} ↔ "
            f"{self._current_card.right}」，轮到灵媒 {psychic.name} 给出提示词"
        )
        self._emit_fx(
            "wl_next_round",
            round=self.round,
            psychic_seat_id=psychic.seat_id,
        )
        return self._record_event(
            {
                "kind": "round_start",
                "round": self.round,
                "psychic_seat_id": psychic.seat_id,
                "spectrum": self._current_card.as_public_dict(),
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Curated 0-Token Bot Psychic & Smart Dial Guesser
    # ------------------------------------------------------------------

    def _ai_generate_clue(self) -> str:
        band_idx = self._band_index_for(self._target_center)
        options = self._current_card.bands[band_idx]
        return self._rng.choice(options)

    def _ai_estimate_dial(self) -> int:
        clue = self.clue
        card = self._current_card
        # 1. If clue matches one of the curated band clues, use that band's anchor + natural jitter
        band_anchors = (19, 35, 50, 65, 81)
        for idx, band_clues in enumerate(card.bands):
            if clue in band_clues:
                jitter = int(round(self._rng.gauss(0.0, 5.5)))
                return max(4, min(96, band_anchors[idx] + jitter))

        # 2. Check direct left/right endpoint hint
        if card.left and card.left in clue and card.right not in clue:
            return max(4, min(96, 18 + self._rng.randint(-8, 8)))
        if card.right and card.right in clue and card.left not in clue:
            return max(4, min(96, 82 + self._rng.randint(-8, 8)))

        # 3. Free-form human clue: simulate realistic intuitive guesser spread
        sigma = 8.5 if len(clue) >= 2 else 15.0
        guess = int(round(self._target_center + self._rng.gauss(0.0, sigma)))
        return max(4, min(96, guess))

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart 0-Token AI action if an AI seat should act, else None."""
        if self.finished:
            return None

        if self.phase == "clue":
            psychic = self.seats[self._psychic_index]
            if not psychic.is_ai:
                return None
            clue = self._ai_generate_clue()
            return self.apply_seat_action(
                psychic.seat_id, {"action": "give_clue", "clue": clue}
            )

        if self.phase == "dial":
            guesser = self._active_guesser_seat()
            if guesser is None or not guesser.is_ai:
                return None
            pos = self._ai_estimate_dial()
            return self.apply_seat_action(
                guesser.seat_id, {"action": "set_dial", "position": pos, "lock": True}
            )

        if self.phase == "reveal":
            # Only auto-advance reveal when ALL seats are AI (never skip human reveal!)
            if all(s.is_ai for s in self.seats):
                return self.apply_seat_action(
                    self.seats[0].seat_id, {"action": "next_round"}
                )
            return None

        return None

    # ------------------------------------------------------------------
    # Zero-Leakage Per-Viewer Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with strict target_center privacy."""
        _ = viewer_is_player
        viewer_seat = self._resolve_viewer_seat(viewer_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id
        psychic_id = self.psychic_seat_id

        # STRICT ISOLATION: target_center is visible ONLY to Psychic during clue/dial,
        # or to everyone once revealed / finished. Spectators NEVER see it before reveal!
        reveal_target = self.phase in ("reveal", "finished") or (
            viewer_seat_id is not None and viewer_seat_id == psychic_id
        )
        visible_target: int | None = self._target_center if reveal_target else None

        if viewer_seat is None or self.finished:
            can_act = False
        elif self.phase == "clue":
            can_act = viewer_seat.seat_id == psychic_id
        elif self.phase == "dial":
            can_act = viewer_seat.seat_id != psychic_id
        elif self.phase == "reveal":
            can_act = True
        else:
            can_act = False

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                    "last_action": seat.last_action,
                    "score": seat.score,
                    "is_psychic": seat.seat_id == psychic_id,
                    "submitted": seat.submitted,
                }
            )

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "current_seat_id": active_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "events": [dict(ev) for ev in self.events[-30:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "target_score": self.target_score,
            "max_rounds": self.max_rounds,
            "psychic_seat_id": psychic_id,
            "spectrum": self._current_card.as_public_dict(),
            "clue": self.clue,
            "target_center": visible_target,
            "dial_pos": self.dial_pos,
            "dial_locked_by": self.dial_locked_by,
            "side_bet": self.side_bet,
            "last_round_points": self.last_round_points,
            "total_coop_score": self.total_coop_score,
        }
