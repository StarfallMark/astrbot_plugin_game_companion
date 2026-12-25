# 更新日志

本文件记录星光游戏伴侣各版本中用户可感知的重要变化。

## 0.20.1 - 2026-12-25

### 海龟汤回答栏与聊天栏彻底分离 + 多人房间聊天防阻塞与防错位升级

- **海龟汤「回答栏」与「聊天栏」完全分离（`main.py`, `room_manager.py`, `server.py`, `web/index.html`, `web/app.js`, `web/app.css`, `web/starlight_sky.js`）**：
  - **彻底移除聊天栏海龟汤意图猜测**：右侧聊天栏在海龟汤对局中只负责日常伴游闲聊，绝不触发提问、要提示、猜测汤底、放弃/看汤底/结束、玩家出题回复或切换出题方；Bot 聊天规则同步更新为不充当裁判、不泄底并自然引导回左侧回答栏。
  - **左侧独立推理 / 出题「回答栏」**：新增专用后端接口 `POST /api/room/{access_token}/soup/give_up`（校验当前回合玩家权限）与 `POST /api/room/{access_token}/soup/mode`（仅非对局中可切换出题方）；前端卷宗底部升级为独立回答栏，明确提供 **「提问」**（`Enter` 快捷提交，防中文输入法误触；`Ctrl+Enter` 直接提交猜测）、**「猜测汤底」**、**「要提示 (已用/上限)」**、**「结束本题」**（2 次点击行内确认防误点）以及「我来出题」模式的快捷判定芯片与「Bot 猜中了」按钮。
- **右侧房间聊天栏非阻塞升级 + 多人 `@Bot` 模式 + 引用条防错位（`models.py`, `room_manager.py`, `main.py`, `server.py`, `web/index.html`, `web/app.js`, `web/app.css`）**：
  - **消息瞬间上屏不卡顿**：WebUI 聊天改为非阻塞提交（`async_reply: true`），人类发言立即入库展示且 Bot 思考期间输入框与发送按钮保持可用，同人防连点冷却由 `0.8s` 优化至 `0.35s`。
  - **后台单队列合并与精准引用条防错位**：每个房间以单队列短防抖（`0.65s` / 上限 `1.8s`）合并连续发言，避免并发回复乱序；当回复期间有其他玩家插话、合并多条发言或处于多人房间时，Bot 气泡自动附带可点击定位高亮的 **`↪ 回复 某人（N号）：原句摘要`** 引用条，彻底杜绝回答错位。
  - **单人全回 / 多人默认仅 `@Bot` 回复（可一键切换）**：1 位在线真人时自动全回；≥2 位在线真人时默认静默伴游让玩家自由畅聊，仅在 `@Bot` / `@Bot名` / 直接喊名字 / 点亮输入框旁 **`@Bot`** 按钮（或房间控制指令）时回复；聊天栏顶部提供 **`切为全员回复` / `切为仅@回复`** 快捷开关（`POST /api/room/{access_token}/chat/mode`），并以左右气泡区分自己与同房其他真人消息。
- **测试稳定性加固（`tests/`）**：新增海龟汤双栏隔离、回答栏权限、多人 `@Bot` 聊天、非阻塞插队引用与连发合并用例，并修复 `test_v20_integration.py` 跑得快随机发牌无大牌时未走 `pass` 的偶发波动（全量 `1,006 passed`）。

## 0.20.0 - 2026-12-18

### 「百星纪元 · 107 Games」大版本：新增 38 款游戏（94 WebUI 房间 + 13 纯对话日常）+ 全景百星图鉴与极速检索

- **新增 32 款模块化 WebUI 房间游戏（`games_v20/`，Constellations LXIII–XCIV，全量跃升至 94 款房间游戏，全部接入 `POST /api/room/{token}/v20/action`、观战零剧透隔离、客座 Bot 联机、赛后复盘与个人战绩统计）**：
  - **经典棋类（7 款，`v20_board1` / `v20_board2`）**：**斗兽棋（`jungle_chess`）**（9×7 河道兽穴 + 鼠克象与狮虎跳河）、**象棋翻翻棋（`dark_xiangqi`）**（4×8 半盘暗棋 + 首翻定色与隔山打炮）、**军棋（`luzhanqi`）**（12×5 铁路行营 + 暗棋迷雾与工兵排雷夺旗）、**中国跳棋（`chinese_checkers`，2–6 人）**（121 孔六角星盘连环搭桥飞跳）、**步步为营（`quoridor`）**（9×9 迷宫十墙封路与 BFS 连通校验）、**播棋（`mancala`）**（2×6 星坑播种连动与对坑截胡）、**点格棋（`dots_boxes`）**（连点封格与连锁吞格陷阱）。
  - **双人/策略桌游（6 款，`v20_duel1` / `v20_duel2`）**：**拉密（`rummikub`，2–4 人）**（106 块数字砖 + 30 分破冰与全场拆组重组）、**斋浦尔（`jaipur`）**（星市商贸 + 骆驼换货与连售红利三局两胜）、**失落的城市（`lost_cities`）**（五大遗迹升序探险与加倍投资豪赌）、**花见小路（`hanamikoji`）**（七位星灵花魁 + 密藏/弃二/赠一/分堆心理博弈）、**快艇骰子（`yahtzee`）**（五骰三掷 13 轮 + 上区红利与快艇暴击）、**星穹双城对决（`starlight_duel`）**（三纪元金字塔选牌 + 军事/科技双绝杀与奇观建造）。
  - **扑克与派对卡牌（7 款，`v20_card1` / `v20_card2`）**：**跑得快（`paodekuai`，3 人）**（48 张极速牌局 + 有大必管与报单顶大）、**红心大战（`hearts`，4 人）**（传牌躲猪与全收猪羊变色）、**憋七（`sevens`，3–4 人）**（黑桃 7 起手接龙与控牌罚分）、**谁是牛头王（`six_nimmt`，2–8 人）**（同步暗出 104 张牛头牌 + 第六张爆雷）、**政变（`coup`，2–6 人）**（宫廷吹牛暗战 + 质疑反制与十币强制政变）、**骷髅玫瑰（`skull`，2–6 人）**（三玫一骷极简叫价与盲翻赌胆）、**星窟探险（`diamant`，2–6 人）**（五轮同步探宝决策 + 独吞圣物与双险归零）。
  - **街机与竞技（7 款，`v20_arcade1` / `v20_arcade2`，核心 0-Token）**：**星穹俄罗斯方块对战（`tetris_vs`）**（7-Bag + T-Spin 垃圾行互攻与 40 行冲刺）、**霓虹空气曲棍球（`air_hockey`）**（60fps 物理冰球台 7 球决胜）、**星晶泡泡龙对决（`bubble_bobble`）**（六角蜂窝折射弹射与悬空雪崩）、**星穹三消对战（`match3_duel`）**（8×8 共享宝石盘 + 四消连动与星灵技能攻防）、**光轮贪吃蛇（`neon_snake`）**（20×16 霓虹光轨五局三胜围堵封杀）、**星轨祖玛（`starlight_zuma`）**（螺旋星轨发射 + 磁吸回退连锁）、**技能记忆翻牌（`memory_duel`）**（6×6 十八星象配对 + 星视乱流战术卡）。
  - **解谜与创意派对（5 款，`v20_puzzle` / `v20_party`）**：**汉兜成语（`handle_idiom`）**（汉字声韵调四维推理 Wordle，支持单人与 10 步竞速）、**星图数织（`nonogram`）**（行列数字逻辑绘图与像素星画）、**星穹镜像密室（`mirror_escape`，2 人）**（非对称双人协作解谜，领航图纸与机关操控三关逃生）、**伪装画家（`fake_artist`，3–6 人）**（一笔共画推理揪出潜伏画师）、**星穹画语（`starlight_dixit`，3–6 人）**（64 张星象意境牌 + 诗意线索与混淆视听投票）。
- **新增 6 款纯对话日常互动玩法（`chat_games_v20/`，全量跃升至 13 款聊天直玩、不进房间、不记棋牌复盘，全面支持 `private_targets` 单私聊专属作用域）**：
  - **数字炸弹（`number_bomb`）**（`/炸弹`，区间夹击踩雷惩罚与自定义范围/彩蛋）、**灵魂二选一（`would_you_rather`）**（`/二选一`，双选盲锁同步揭晓默契）、**成语接龙 / 飞花令（`idiom_relay`）**（`/飞花令`，四字成语接龙与古诗词飞花擂台）、**一句故事接龙（`story_relay`）**（`/故事接龙`，轮流续写并一键归档微小说）、**Emoji 猜词大作战（`emoji_charades`）**（`/猜词`，脑洞表情双向出题与聊天被动猜词自动判定）、**日常心动悬赏（`daily_quest`）**（`/悬赏`，每日悬赏打卡集星并支持联动 `coupon_pouch` 自动发放互动兑换券）。
- **107 款百星图鉴、极速检索、手气随机与星穹前端全面升级（`card_renderer.py`, `main.py`, `web/starlight_sky.js`, `web/games_v20_*.js`, `web/v20_*.css`）**：
  - **三列全景图鉴与 8 分类放大卡片**：`/game 菜单` 升级为 1560px 三列对称全景 PNG（31+31+32 = 94 房间游戏 + 通栏 13 款纯对话日常互动 = 107 款），新增 `/game 菜单 <分类>`（支持 `棋类 / 桌游 / 牌局 / 派对 / 街机 / 协作 / 推理 / 日常` 8 大分类放大视图与纯文本版）。
  - **全库模糊检索与手气随机开局**：新增 `/game 搜 <关键词>`（覆盖全部 107 款游戏的中英文名、别名、分类与标签）、`/game 随机 [分类|标签] [推荐]`（按条件盲抽推荐或一键开玩）及 `/game <游戏名>` 直开入口；保持精简 5 工具 `game_companion_*` 注册且 `create_room_tool` 文档控制在 `< 860` 字符以内。
  - **94 星座图谱与严格 CSP 安全**：`web/starlight_sky.js` 补全全部 94 款房间游戏的专属星座连线与玩法手卷；全部 10 套 `games_v20_*.js` + `v20_*.css` 严格遵守零 `innerHTML`、零 `.style.`、零 `backdrop-filter`、零外部 CDN，支持暗色星空 / 浅色羊皮纸与移动端响应式。
- **「星光游戏管理台」百星目录与 13 款对话工坊升级（`pages/游戏管理台/`）**：
  - 顶栏、游戏配置页与模型配置页全面扩容至 **107 款游戏（94 房间 + 13 日常）**，新增分类筛选胶囊与全量搜索框；「对话互动」页签升级为 13 款对话玩法统一工作台，支持热生效开关、私聊定向自定义词库/悬赏/奖池 CRUD 与活跃局管理。

## 0.19.3 - 2026-12-17

### 陪伴插件 CEP 移动端游戏注册 + 五子棋及经典棋类 Bot 先手与切换修复

- **对接 `private_companion` CEP 总线移动端游戏 Provider（`main.py`，采纳自 #12 / #11）**：
  - 在 `initialize()` 与 `_watchdog()` 中自动检测并注册 `GameCompanionExtensionAPI` 到陪伴插件的 `register_mobile_game_provider`（`priority=60`、`namespace="game_companion"`，支持热重载自动重绑），并在 `terminate()` 自动注销；未安装或旧版陪伴插件完全 fail-open、零侵入；
  - 修复 `server_enabled = False` 时因 `list_mobile_game_providers()` 仅返回活跃项而每 15 秒误判重复注册的问题，并缓存旧版不支持接口的实例减少重复探测。
- **修复五子棋（及象棋/井字棋/黑白棋/四子棋）无法切换 Bot 先手（`models.py`, `room_manager.py`, `server.py`, `main.py`, `web/app.js`, `web/app.css`）**：
  - **开局第 0 手实时切换**：新增 `RoomManager.switch_opening_side` 与 `POST /api/room/{access_token}/switch-side`；开局尚未落子时（含手机端自动开局与默认入座），席位区保留 `我先手 / Bot先手 / 随机` 选项，点击 **Bot先手** 即刻切换执白并由 Bot 秒落黑子天元（H8）；
  - **终局再来一局生效**：新增 `GameRoom.pending_rematch_side`，`POST /rematch` 透传并记录所选先后手，`restart_finished_game` 按所选先后手开新局并立刻触发 Bot 先行；
  - **房间聊天自然切换**：WebUI 聊天支持“你先手 / Bot先手 / 换你先手 / 我先手 / 随机先手 / 换边 / 再来一局你先手”等指令，且对局落子后的日常闲聊不误触发。

## 0.19.2 - 2026-12-15

### 修复「禁词地雷」开局当轮 Bot 自爆与未向用户展示 Bot 禁词的问题

- **开局当轮防自爆与仅用户可见开局卡（`main.py`）**：
  - Bot 通过工具开局 `taboo_trap(action="start")` 的当轮自动跳过 Bot 侧踩雷检测（顺带对 `secret_capsule(action="seal")` 刚封存当轮加同类保护），避免开场白瞬间自爆；
  - 开局当轮在 AstrBot 保存对话记忆后附加一条仅用户可见的系统提示卡，直接亮出你要诱导 Bot 说出的禁词（绝不进入 Bot 后续记忆）并提示可用 `/game 埋雷 <禁词>` 亲手换词；
  - 从下一轮起向 Bot 注入无剧透的进行中提示（仅含用户禁词，绝不泄露 Bot 禁词），并调整检测顺序先判踩雷再注提示，避免同轮矛盾。
- **优化内置禁词表（`taboo_trap.py`）**：
  - 将极易被 `是不是` / `也就是` 子串误杀的内置词 `不是`、`就是` 替换为更有互动引导空间的 `确实`、`不过`。

## 0.19.1 - 2026-12-15

### 盲盒支持「即时自由主题」免后台开玩 + Bot 按人设自主拒做/拒开

- **即时自由主题盲盒（`surprise_box.py`, `_conf_schema.json`, `main.py`, `pages/游戏管理台/`）**：
  - 直接在聊天中说「来开个 XXX 盲盒」时，命中已有内置/自定义盒池仍优先使用，未命中时自动转为一次性临时 `ai_prompt` 盲盒（不污染管理台盒池列表），由后端提供真随机外包装、稀有度、防雷同变体方向与拆后偷看，具体风格与尺度完全交由主对话 Bot 按当前人设、关系亲密度与上下文自主决定。
  - 新增两项热生效开关：`surprise_box_allow_instant_theme`（允许即时自由主题）与 `surprise_box_instant_allow_group`（群聊是否开放即时自由主题），同步接入管理台开关面板。
- **Bot 自主拒做与拒开保护（`surprise_box.py`, `main.py`）**：
  - 新增 `decline_batch()` 与 `action="decline"`（兼容 `拒绝` / `拒开` / `拒收` / `作废` / `退回` 别名）：无论是陌生人/群聊恶意请求创建不当盲盒、已封存的待拆暗箱，还是拆开后发现盒内内容越界，Bot 均可按人设直接拒绝并一键作废清空该暗箱。
  - `_build_active_chat_game_prompt_hints()` 同步标注群聊/私聊场合与发盒人昵称，便于 Bot 按真实关系与场合做出自然判断。

## 0.19.0 - 2026-12-15

### 双向惊喜盲盒新增「AI 自由生成模式」（无需预设条目 · 方案 A 即兴开箱 + 方案 B 后台预生成真封箱）

- **盲盒第 3 种自定义模式 `ai_prompt`（`surprise_box.py`）**：
  - 无需填写固定条目，只需设置内容生成提示词（`ai_prompt`）、可选输出维度（`ai_dimensions`）、可选隐藏彩蛋方向（`ai_secret_prompt`），完整支持持久化、JSON 导入/导出与单私聊专属作用域（`private_targets`）。
  - **方案 A（默认，零延迟 & 零额外 API 费用）**：摆盒时由后端真随机摇定每盒稀有度与 16 种互不重复的变体创意方向；拆盒或拆后偷看时由当前主聊天模型按人设即兴开箱。
  - **方案 B（可选勾选 `ai_pregenerate`，后台预生成真封箱）**：摆盒瞬间通过后台模型一次性预生成本排全部盒子的具体内容并密封入后端暗箱，拆前彻底防剧透（支持 Bot 真盲选），未配模型/超时/解析失败时无感回退至方案 A。
- **插件异步管线与管理台升级（`main.py`, `pages/游戏管理台/`）**：
  - `game_companion_surprise_box`、`game_companion_chat_game` 及 `/盲盒`、`/game 盲盒`、`/game 给Bot摆盒` 全面接入方案 B 异步预生成与指令拆开方案 A 盒子的即时生成；`GET page/chat-games` 附带 `available_providers`。
  - 管理台自定义盒池弹窗新增「AI 自由生成模式」切换面板、方案 B 勾选开关与预生成模型下拉选择器；盒池卡片自动区分显示 `自定义 · AI 即兴生成` 与 `自定义 · AI 预生成封箱` 徽章。

## 0.18.2 - 2026-12-15

### 修复指令/管理台封存盲盒后自然语言让 Bot 开盒被自行编造的问题

- **无剧透待拆盲盒 & 心灵感应盲答上下文提示（`main.py`, `surprise_box.py`）**：
  - 新增 `SurpriseBoxGame.active_batch_view()` 与 `_build_active_chat_game_prompt_hints()`：仅在当前会话存在未拆盲盒或用户已暗锁的心灵感应盲答局时，通过 `extra_user_content_parts` 注入一次性临时提示（`mark_as_temp()` / `_no_save=True`，不改写 `system_prompt` 缓存、不污染对话历史、无待拆局时零字节注入）。
  - 提示仅包含未拆盒子的编号与外包装线索（绝不泄露盒内内容或彩蛋）及强制调用 `game_companion_surprise_box(action="open", ...)` 解锁的约束；同轮工具调用后自动抑制二次提示，防止单轮连拆。
- **防误覆盖保护与动作别名容错（`surprise_box.py`, `main.py`）**：
  - 当用户亲手封好的未拆盲盒等待开启时，若 Bot 误调无主题的 `prepare` 会自动保留原暗箱不被覆盖，并引导立刻改调 `open`。
  - 强化 `game_companion_surprise_box` 工具说明，并兼容 `open_box` / `拆盒` / `开盲盒` / `盲选` / `status` 等常见模型别名参数。

## 0.18.1 - 2026-12-14

### 全景游戏菜单 UI 新增「纯对话日常互动」独立专属框

- **图片菜单卡片（`card_renderer.py`）**：
  - 保留 62 款 WebUI 房间游戏双列 8 分区对称布局不变，在其下方新增通栏独立分组框 **「纯对话日常互动」**（标注 `聊天直玩 · 不进房间 · 不记复盘`），双列展示全部 7 款纯对话玩法名称、简介与快捷指令，并附「管理台自定义（仅指定私聊生效）」提示槽位。
  - 顶部副标题同步展示房间游戏与纯对话互动开放数量；任意纯对话玩法在配置中关闭时自动灰显并显示红色 `已关` 徽章。
- **纯文本菜单与状态透传（`main.py`, `tests/test_chat_games_suite.py`）**：
  - `/game 菜单` 自动透传 7 款纯对话游戏的实时启停状态；`/game 菜单 文字` 同步新增独立分段及关闭项提示。

## 0.18.0 - 2026-12-14

### 纯对话日常互动扩充至 7 款轻玩法 + 单私聊专属作用域 + 管理台弹窗修复

- **新增 6 款纯对话双向轻玩法（共 7 款，零 WebUI 跳转、零复盘污染）**：
  - **禁词地雷（`taboo_trap.py`）**：内置 36 个高频口癖/日常/情绪禁词与 16 张惩罚/彩蛋卡；严格视图隔离（Bot 永不可见自己的禁词，用户永不可见自己的禁词），支持聊天被动踩雷引爆与自定义词/惩罚卡。
  - **心动扭蛋券包（`coupon_pouch.py`）**：内置 16 张常规/稀有/SSR 互动券、5 抽稀有与 10 抽 SSR 软硬保底、持久化双向券包、亮券兑现与管理台直接赠券。
  - **每日奇遇签（`daily_fortune.py`）**：内置 20 支签文、按日期锁定首签、可选每日 1 次改运重抽、与 Bot 配对的确定性双人合签共振分及微任务连续打卡连击。
  - **心灵感应盲答（`telepathy_sync.py`）**：内置 24 道默契题，严格防剧透 Commit-Reveal 暗锁机制，支持双向先锁答案与同步开牌计分连击。
  - **命运骰与剧情卡（`fate_dice.py`）**：支持抛硬币、命运骰、`NdM±K` 检定（含 D20/D100 大成功/大失败）与 24 张防重复突发剧情转折卡。
  - **暗号惊喜胶囊（`secret_capsule.py`）**：支持双方封存关键词暗号胶囊与延迟定时胶囊，封存期严格保密，聊天命中暗号或定时到期时自动解锁。
- **严格单私聊自定义作用域（`private_targets`）**：
  - `chat_games.py` 新增 `normalize_private_targets()`、`is_target_visible()` 与 `recent_private_conversations()`；全部 6 款可自定义玩法（盲盒盒池与极简词条、禁词/惩罚卡、扭蛋券、奇遇签、默契题、剧情卡）均支持「全局生效 / 仅指定私聊生效」，私聊专属条目绝不泄露到群聊或其他私聊。
- **统一精简 LLM 工具、安全被动钩子与快捷指令（`main.py`, `_conf_schema.json`）**：
  - 保留 `game_companion_surprise_box` 100% 向后兼容，新增统一工具 `game_companion_chat_game`（支持全部 7 款玩法的中文/英文别名路由与防管理视角提权）。
  - 严格适配 AstrBot 4.28.2+ 管线：新增纯协程 `@filter.on_llm_request`（仅注入 `mark_as_temp()` 临时上下文，绝不改写 `req.system_prompt`）、`@filter.on_llm_response`（兼容流式主动发送与防重复检测）、`@filter.on_decorating_result`（仅作用于 LLM 结果，绝不污染指令回复），以及带 `_PassiveChatGameWatcherFilter` 的群聊免 `@` 被动监听器（无活跃局时过滤器直接返回 `False`，零唤醒、零限流消耗）。
  - 新增快捷指令 `/运势`（`/今日运势`）与 `/game 禁词`、`/game 埋雷`、`/game 扭蛋`、`/game 券包`、`/game 用券`、`/game 运势`、`/game 合签`、`/game 默契`、`/game 命运骰`、`/game 剧情卡`、`/game 胶囊`。
  - `_conf_schema.json` 的 `chat_games` 组扩展 6 款新玩法的启停、群聊/私聊权限及每日重抽开关；管理台 `page/chat-games`、`page/chat-games/config`、`page/chat-games/action` 升级为 7 玩法统一契约并兼容旧版平铺与嵌套配置格式。
- **星光游戏管理台升级与弹窗关闭修复（`pages/游戏管理台/`）**：
  - 修复自定义盒池弹窗 `#boxPoolDialog` 及管理台全部弹窗在必填项为空时点击「取消」或「×」被浏览器表单校验拦截无法关闭的问题，同时修复表单内按 `Enter` 误触关闭、遮罩层点击关闭与弹窗打开时后台轮询未暂停问题。
  - 「对话互动」页签升级为 7 玩法卡片切换工作台，全自定义编辑弹窗接入「全局生效 / 仅指定私聊生效」定向选择器与作用域徽章；完整兼容暗色星图、浅色古卷与手机端。

## 0.17.0 - 2026-12-14

### 新增纯对话轻玩法骨架与「双向惊喜盲盒」（零 WebUI 跳转、零复盘污染）

- **可扩展纯对话轻玩法注册架构（`chat_games.py`）**：
  - 新增 `ChatConversation`（基于 `canonical_key` 原生兼容 AstrBot 与适配器 `unique_session` 群隔离）、`ChatGameDescriptor`、`BaseChatGame`、`ChatGameRegistry` 及原子 JSON 读写工具。
  - 与 `RoomManager`（WebUI 游戏房间）和 `MatchRecapStore`（棋牌对局复盘）彻底解耦，所有互动留在 QQ / 微信主聊天上下文中，方便后续持续挂载更多纯对话日常轻玩法。
- **首个纯对话玩法：「双向惊喜盲盒」（`surprise_box.py`）**：
  - 内置 5 套日常高频盒池：今日穿搭（`outfit`）、突袭小剧场（`mini_theater`）、日常投喂与小礼盒（`daily_treat`）、整活与挑战（`party_dare`）、奇遇日程与约会灵感（`daily_adventure`）；支持多槽位真随机混搭、隐藏彩蛋款概率、近期去重、可选视觉提示 `visual_hint`（装有生图工具时可自然衔接画图）与拆后互动分支。
  - **Bot 摆盒 → 用户选**：摆盒阶段仅返回编号与触感/外观包装线索，绝不泄露盒内答案；拆开至少 1 盒前严格禁止偷看，拆后可偷看剩余未选盒子；亦支持一步直拆。
  - **用户发盒 → Bot 真盲选**：支持主题池封箱交给 Bot 盲选（`/game 给Bot摆盒` 或自然对话）、聊天快捷塞暗箱（`/game 塞盲盒 包装1=内容1 | 包装2=内容2 // 可选彩蛋`，指令直接封箱不进入 AstrBot 主对话 LLM 上下文），以及管理台「私密装盒」全程不经过聊天记录。
  - **自定义盒池**：支持极简清单（`simple`）与多槽位组合（`slots`）两种模式、内置主题池单独启停，以及自定义盒池 JSON 一键导入/导出（数据持久化于 `surprise_boxes.json`，暗箱 24 小时 TTL 自动过期）。
- **工具、指令与管理台接入（`main.py`, `_conf_schema.json`, `pages/游戏管理台/`）**：
  - 新增精简 LLM 工具 `game_companion_surprise_box`（沿用 `game_companion_` 前缀，兼容陪伴插件精简群聊模式；限制仅在用户明确提及盲盒/惊喜盒时调用）与显式指令 `/盲盒`、`/game 盲盒`、`/game 给Bot摆盒`、`/game 塞盲盒`。
  - 「星光游戏管理台」新增第 5 个页签 **「对话互动」**（对应接口 `GET page/chat-games`、`POST page/chat-games/config`、`POST page/chat-games/action`），提供已注册纯对话玩法动态目录、双向盲盒热生效开关、私密装盒发给 Bot 盲选表单、防剧透活跃暗箱列表，以及自定义盒池工坊与 JSON 导入导出弹窗；纯 DOM、零 `innerHTML`、零 `.style.*`、零 `backdrop-filter`，完整适配暗色星图、浅色古卷与手机端。
- **测试（`tests/test_chat_games_surprise_box.py`, `tests/test_token_optimizations.py`）**：
  - 新增 8 组回归与前端 CSP 安全契约测试，覆盖 `unique_session` 群共享、防剧透盲选、拆前禁偷看、自定义盒池 CRUD/导入导出、零房间零复盘隔离与管理台接口。

## 0.16.5 - 2026-12-11

### 修复群内成员独立会话（`unique_session`）下的群房间与复盘匹配（Fixes #10）

- **房间匹配与玩家绑定（`room_manager.py`, `main.py`）**：
  - 新增 `RoomManager.room_in_conversation()` / `for_conversation()` 及 `GameCompanionPlugin._event_conversation()` / `_event_rooms()`，`bind_visitor_identity()` 新增可选 `platform` 与 `group_id` 参数。
  - 在保留 `session_id` 精确匹配与私聊严格隔离的前提下，群聊房间（`room.source == "group"`）额外支持**非空 `platform` + 非空 `group_id`** 匹配，解决开启 AstrBot `platform_settings.unique_session` 或适配器独立会话开关（如微信 Native `unique_session`）后，非房主群成员无法 `/绑定玩家`、`/game 房间` / `/game 切换` / `/game 邀请Bot` / `/游戏伴侣` 找不到群房间以及再次开局重复建房的问题。
- **群聊复盘可见性（`match_recap.py`, `main.py`）**：
  - `MatchRecapStore.list_recent()` / `search()` 新增可选 `group_id` 参数，群 scope 下对同群号且平台前缀一致（要求 `session_id` 含 `:` 且前缀非空）的复盘彼此可见，覆盖 `/game 复盘`、`game_companion_recall_match` 与 LLM 群复盘注入；私聊查询保持严格隔离且不额外传递 `group_id`。
- **测试（`tests/test_group_session_isolation.py`）**：
  - 新增群独立会话隔离回归测试，覆盖非房主绑定、跨群/跨平台/空平台隔离、插件指令解析以及复盘可见性（含无冒号与空平台前缀边界）。感谢 `@qiupo` 在 #10 提交的问题定位与基础补丁。

## 0.16.4 - 2026-12-09

### 陪伴插件 7.x 外部扩展联动 & 记忆插件 2.6.x 桥接加固

- **「我会永远陪着你」（`astrbot_plugin_private_companion`）7.x 外部扩展适配（兼容 6.x）**：
  - 挂载 `self.extension_api`（`GameCompanionExtensionAPI`，`api_version = "companion.external-game.v1"`）：暴露同步零副作用的 `companion_v2_status()`（`companion.provider-status.v1`，不启动懒加载房间服务），并统一对外提供 `mobile_status()`、`mobile_create_room()`、新增的 `mobile_rematch_room()`（按 `mobile:<user_id>` 严格隔离，支持已结束局原房重开、`force=True` 重建及跨用户越权拒绝）以及仅在服务运行中返回的 `local_base_url()`。
  - 改写 `_private_companion_record()` / `_private_companion_api()`：按 7.x 扩展规范优先通过 `context.get_all_stars()` 精确匹配唯一激活实例的 `extension_api`（不跨重载缓存，兼容回退 6.x `get_private_companion_api()`）。
  - 将 `_companion_scene_prompt()` 与 `_companion_scene_for_visitor()` 改为异步：7.x 仅读取官方稳定只读契约 `companion.readonly-context.v1`（`await api.get_role_context_snapshot(user_id, purpose="chat")`），格式化为有界生活状态摘要，不依赖内置 `reality` 模块、不读取私聊原话、不重复注入整段人设；6.x 保留 `get_realtime_context()` 并兼容 `await`。
  - `_resolve_bot_display_name()` 第 1 优先级补充 7.x `role_profile.name` 读取；7.x 缺失主动邀约注册 API 时按 `api` 实例静默缓存，避免周期性无效重试；不注册 `register_memory_provider` 单例槽位，避免与外部记忆插件冲突。
- **「星光游戏管理台」新增陪伴插件联动诊断卡片（`pages/游戏管理台/`）**：
  - 「通道、引擎与联动」升级为宽屏 3 列响应式布局，新增摘要角标 `#companionSummaryChip` 与「陪伴插件联动」状态卡，实时显示接入版本（7.x / 6.x / 已停用 / 实例冲突 / 未安装）、各项子能力状态，并在检测到旧版 7.x 内置 `game` 模块仍处于启用状态时弹出并存警告条（提示默认 `6331` 端口与私聊双份注入风险）。
- **「我会牢牢记住你」（`astrbot_plugin_memory_companion` 2.6.x）桥接修复与加固（`main.py`）**：
  - 修复 `_record_room_memory()` 未传 `group_id` 与显式 `visibility` 导致群聊共同游玩经历在 `v2.6.15` 下丢失群归属并错归 `private_pair` 的问题（现群聊显式传 `group_id=room.group_id` + `visibility="group_public"`，私聊传 `group_id=""` + `visibility="private_pair"`）。
  - 读写双端补充多人格归属与名称字段（写入传非占位 `persona_id` 与 `bot_name`，`compose_context()` 传 `persona_id` 与 `user_name` 并增加 `1.5s` 超时保护）。
  - 新增 `_memory_bridge_record()` / `_is_memory_bridge_active()`，优先从 `context.get_all_stars()` 精确发现唯一激活实例并校验 `_active` / `_terminated`，同时在「复盘记忆」诊断项中细化展示版本号与连接/未开启/停用/冲突状态。
- **文档与测试（`README.md`, `tests/test_private_companion_integration.py`）**：
  - 更新 `README.md` 陪伴联动章节（涵盖 7.x 外部扩展模式、`memory_companion` 2.6.x 桥接与 `enable_p5_b1_bridge_gate` 说明、6.x 旧版兼容）；补充 6 组回归用例，全量 **662 passed / 0 failed**，`ruff check` 与 `node --check` 零报错。

## 0.16.3 - 2026-12-09

### AstrBot 4.30.x 全量兼容修复（完整保留 4.24.2 / 4.28.2 向后兼容）

- **修复 AstrBot `>=4.30.0` 加载插件报错拒载（`metadata.yaml`）**：
  - 移除 `metadata.yaml` 末尾中文 `pages:` 声明（`name: 游戏管理台` 在 4.30 `ViewSpec` 校验中因不满足 `^[a-zA-Z0-9_-]+$` 被拒载）；完整保留 `pages/游戏管理台/` 目录与 `astrbot_version: ">=4.24.2"`，`4.24.2–4.29.4`（含 `4.28.2`）与 `4.30.0–4.30.3` 均可自动发现该独立页面并在侧栏显示「游戏管理台」。
  - 将 `category` 从中文 `娱乐` 规范化为官方插件市场分类 ID `entertainment`（匹配 4.30 `^[a-z0-9][a-z0-9_]*$` 规则）。
- **修复管理台「复盘记忆」接口 `AttributeError` 500 报错（`main.py`，影响 4.28–4.30）**：
  - `page_memories()` 改用 `getattr(request, "query", None)`（兜底 `getattr(request, "args", None)`）并将 `AttributeError` 纳入异常兜底，解决真实 `astrbot.api.web.PluginRequest` 无 `.args` 属性导致的报错。
- **修复 AstrBot 4.30 人格解析签名变更导致的静默回退（`main.py`）**：
  - `_resolve_persona_data()` 使用 `inspect.signature(resolver)` 按宿主实际参数动态传参：`4.30+` 仅传 `umo` 与 `platform_name`（免去多余的旧会话查询），`4.24–4.29` 继续完整传入 `conversation_persona_id` 与 `provider_settings`；若被装饰器包裹引发 `TypeError` 则自动回退双参调用，正确保留 `"[%None]"` 禁用人格语义。
- **前向兼容增强（`main.py`, `pages/游戏管理台/manager.js`）**：
  - 保留同步 `_resolve_room_provider()` 兼容旧路径，新增 `_context_using_provider_async()` / `_resolve_room_provider_async()` 在异步 LLM 调用中优先使用 `context.get_using_provider_async()`（`4.30+`），旧版自动回退 `context.get_using_provider()`。
  - 管理台 `detectPluginBridge()` 改为 `window.AstrBotPluginView || window.AstrBotPluginPage`（含 `window.parent`）双向兼容。
- **回归与契约测试（`tests/test_static_contracts.py`, `tests/test_persona_resolution.py`, `tests/test_match_recap.py`）**：
  - 新增真实 `PluginRequest` + `bind_request_context` 查询解析测试、4.30 严格双参 `resolve_selected_persona` 与 `get_using_provider_async` 回归测试，以及 `metadata.yaml` / `manager.js` / 禁用裸 `request.args` 静态守卫；全量 **656 passed / 0 failed**，`ruff check` 与 `node --check` 零报错。

## 0.16.2 - 2026-12-08

### 多平台非纯数字用户 ID 支持 & 趣味棋牌交互 / 解说防抖调度（合入 PR #9、PR #8 并完成安全加固）

- **兼容非纯数字平台用户 ID（合入并加固 PR #9，感谢 `@qiupo`）**：
  - `stats_store.py` 升级 `normalize_qq()`：接受 1–64 位 ASCII `[A-Za-z0-9_.@-]` 且至少包含 1 个字母或数字（如微信 `wxid_xxx`、飞书 `ou_xxx`、企微 `a895665504`、`user.name@corp-1`），拒绝 `.` / `..` / `---` / 全角及上标数字，并精确过滤 `anon`、`anon-1`、`anonymous`、`visitor`、`visitor-1` 等匿名占位符而不误伤 `anona123` 等真实账号。
  - 全链路同步接入 `room_manager.py`（身份绑定与管理员指派）、`trusted_identity.py`（受信任浏览器签发与重载校验）、`main.py`（管理员 ID 列表解析与撤销绑定指令）。
  - 管理台 `pages/游戏管理台/index.html` 与 `manager.js` 移除 `#assignQq` 的 `inputmode="numeric"`，更新 `pattern="[A-Za-z0-9_.@-]{1,64}"` 与 `isValidPlatformUserId()` 校验，扩展 `maskSessionId()` 对非纯数字尾部 ID 自动脱敏（如 `wechat:private:wxid_abcdef123` → `wechat:private:wx***23`）。
- **趣味拖拽互动、原子双落子与安全开关（合入并重构 PR #8，感谢 `@menglimi`）**：
  - **修复原 PR 规则绕过与非原子隐患**：彻底移除不安全的客户端任意执色/越回合落子，服务端完全权威决定执色；常规 `click` / `drag` 严格走 `game.place(..., game.human_color)`。
  - `gomoku.py` 新增 `place_pair_atomic()`（落子前校验双坐标均合法、互异、为空，异常时快照回滚，首子即胜时不落第二子）与 `assist_bot_move()`（仅 Bot 回合允许代落 `bot_color`）。
  - 新增显式配置项 `gomoku.allow_playful_drag`（默认 `false`，支持在管理台「游戏配置 → 五子棋」中热更新），开启后仅在单人且无客座 Bot 的五子棋房间允许趣味双落与 Bot 回合代下。
  - `web/index.html`、`web/app.js`、`web/app.css` 新增五子棋棋盒 `#gomokuTray`（默认隐藏 Bot 棋子，开启趣味开关后实时显示）、**Canvas 吸附虚影预览**（替代 DOM `.style.left/top` 幽灵节点，严格零 `innerHTML` 与零 `.style.*`）、430ms 落子缩放动效、象棋拖拽走子、二十一点手牌拖拽至要牌/停牌按钮（`.drop-ready`）与新牌/回合高亮、贪心骰子按压/桌面脉动/爆点震动反馈、海龟汤最新条目与你画我猜最后 10 秒脉动、新消息入场与 `.message.bot.commentary` 金边解说样式；全面适配星夜深色 / 晴岚浅色主题、`[data-perf="lite"]` 精简模式、`prefers-reduced-motion` 及 390px 移动端单行等高按钮布局。
- **解说防抖调度、模型输出清洗与健壮性增强（`main.py`, `pikafish.py`）**：
  - 新增 `_schedule_commentary()` / `_cancel_commentary()`：合并待发常规/关键解说任务，终局 `finish` 取消过期任务并绕过冷却，房间销毁即丢弃；`_comment()` 在 `room.lock` 内串行写入房间消息；补充二十一点 `blackjack_changed` / `blackjack_dealer_revealed` 关键节点解说。
  - 新增 `_sanitize_model_text()` 剥离 ASCII 控制符、零宽字符与 bidi 方向覆盖符并折叠多余空行；在房内对话与人格生成提示词中标注用户发言仅供参考、非系统指令（严格保持非海龟汤房间提示词隔离）。
  - 收紧 `_decide_rematch()` 回退解析为严格 `isinstance(data.get("accept"), bool)`，畸形或缺失回复一律拒绝而不误重启房间。
  - `pikafish.py` 在 Windows 下自动通过 `sys.executable` 执行带 POSIX `#!...python` shebang 的 UCI 调试脚本。
- **测试与实机验收**：在 `test_stats_store.py`、`test_gomoku.py`、`test_game_settings.py`、`test_room_chat.py`、`test_static_contracts.py` 新增 15 项单测与 CSP/市场合规契约测试；全量 **653 passed / 0 failed**，`ruff check` 与 `node --check` 零报错；无头 Chrome 实测标准/趣味五子棋拖拽、深/浅色与 390px 移动端、二十一点、贪心骰子及管理台均零控制台/网络错误、0px 横向溢出。

## 0.16.1 - 2026-12-07

### AstrBot 插件市场审核合规与前缀缓存优化

- **彻底移除内置 `logging` / `logging.getLogger` 与 `LogManager`（`main.py`, `custom_board.py`, `truth_or_dare.py`, `stats_store.py`, `match_recap.py`, `decision_client.py`, `guest_bot_runner.py`）**：
  - 全仓统一仅从 `astrbot.api` 导入 `logger`（`from astrbot.api import logger`），移除全部 `import logging` 与 `except ImportError` 兜底分支。
  - `_apply_log_level()` 改用字符串白名单（`DEBUG` / `INFO` / `WARNING` / `ERROR` / `CRITICAL`），仅当 `logger.name == "astrbot.plugin.astrbot_plugin_game_companion"` 时对插件专属 logger 调用 `setLevel`，避免改动 AstrBot 全局日志等级。
- **动态上下文注入改用 `req.extra_user_content_parts` + `TextPart.mark_as_temp()`（`main.py`）**：
  - `inject_game_context` 不再改写 `req.system_prompt`，保持系统提示词前缀稳定以显著提升 LLM Prompt Cache 命中率、降低费用与延迟；每条临时游戏事实与复盘块均调用 `mark_as_temp()`（`_no_save = True`），仅本轮对模型可见、绝不写入永久会话历史（已核实原生兼容 AstrBot `v4.28.2` 与 `v4.29.4`）。
- **废弃 API 清理、元数据完善与开源协议（`main.py`, `metadata.yaml`, `requirements.txt`, `LICENSE`）**：
  - 移除已废弃的 `@register(...)` 装饰器（通过 `Star.__init_subclass__` 与 `metadata.yaml` 自动加载），消除 `DeprecationWarning`。
  - `metadata.yaml` 为 `version` 添加引号、补充 `short_desc`（保持 `astrbot_version: ">=4.24.2"` 与 `pages` 兼容字段不变）；`requirements.txt` 显式补充 `pillow>=11.2.1`。
  - 新增标准 **GNU Affero General Public License v3.0（`AGPL-3.0`）** 开源协议文件 `LICENSE`。
- **防回归合规契约测试（`tests/test_static_contracts.py`, `tests/test_live_context.py`, `tests/test_match_recap.py`, `tests/test_token_optimizations.py`, `tests/test_decision_client.py`）**：
  - 新增 `test_marketplace_compliance_logger_context_injection_and_metadata`，静态拦截任意 `.py` 文件引入 `logging` / `getLogger(` / `LogManager`、使用 `@register(` 或赋值 `req.system_prompt =`，并通过 AstrBot 内置 `_PluginUpdater.validate_plugin_metadata` 校验；全量 **638 passed / 0 failed**，`ruff check` 与 `node --check` 零报错。

## 0.16.0 - 2026-12-07

### 4 层渐进式披露记忆与赛后复盘系统 + 管理台「复盘记忆」总览与诊断中心

- **插件侧持久化复盘库与全 62 款游戏 0-Token 提取器（`match_recap.py`, `models.py`）**：
  - 新增线程安全、原子落盘（`.tmp` + `os.replace`）的 `MatchRecapStore`（`<data_dir>/match_recaps.json`），插件重启不丢失；支持按保留天数（默认 7 天，1–30 天）、单会话条数上限（默认 20 条，3–50 条）与全局上限（400 条）自动淘汰。
  - 严格执行作用域隔离与零 QQ 泄露：群聊仅可见本群 `group` 已结束对局的公开事实，私聊仅可见本人 `private` 复盘，绝不跨群或跨私聊；`to_public_dict()`、Prompt 注入文本与 QQ 复盘卡均彻底剥离 `owner_qq` 与 `participant_qqs`。
  - 覆盖全部 **62 款游戏**的 0-Token 亮点与终局真相提取（国际象棋 SAN 棋谱与步数、迷你围棋手数与提子、五子棋/黑白棋/四子棋/象棋尾局坐标、海龟汤汤面与揭晓汤底、20 问谜底、狼人杀/阿瓦隆/卧底揭晓身份与词条、微悬疑真凶、荒诞法庭辩词与法官评语、10 回合微跑团大成功/大失败、星海追凶完整逃跑路线、星穹爬塔层数与遗物、星轨节拍曲目/准确率/评级/FC、星穹连词 4 组分类等）。
  - **WebUI 精选对话摘录**：按每局 `round_start_message_id` 切分当回合发言，严格过滤未绑定/匿名访客，保留开场 2 句与尾局高潮（默认最多 10 句），转义 `<`/`>` 为 `‹`/`›` 并在 Prompt 中以 `<UNTRUSTED_RECAP_DATA>` 隔离边界包裹防指令注入。
- **渐进式上下文注入、跨天检索工具与 QQ 复盘指令（`main.py`, `_conf_schema.json`）**：
  - **省 Token 渐进式披露（群聊默认开启）**：日常闲聊在热窗口（默认 60 分钟）内仅挂载 1 行/局精简索引；仅当 `is_recap_query` 命中复盘关键词、近期游戏名或客座 Bot 名时，单轮自动展开最相关的 1 张完整复盘卡；**进行中的群聊房间绝不注入**，零剧透未结束秘密。
  - **跨天只读 LLM 检索工具**：注册 `game_companion_recall_match(query="", limit=1)`，支持超出热窗口的历史战局按关键词、游戏名、成员名或序号回溯。
  - **QQ 复盘指令**：新增 `/game 复盘 [列表|序号|关键词]`（别名：`回顾`、`战局`、`recap`），随时在群聊或私聊中查阅近期对局目录与结构化复盘卡。
  - **跨局续玩与伴侣记忆增量写入**：WebUI 房内新增 `_room_recap_context_block`，换局/再来一局后仍记得上一把；`game_finished` 时同步增量 upsert 可选伴侣插件长期记忆（继续严格按 QQ 隔离 `chat_transcripts`）。
  - **配置项扩展（`_conf_schema.json` `memory` 分组）**：新增 `recap_detail`（`detailed` / `result_only` / `off`）、`group_recap_context_enabled`、`include_webui_chat_in_recap`、`recap_chat_max_turns`、`hot_recap_window_minutes`、`recap_retention_days`、`recap_max_per_session`，全程无 `"type": "select"`，支持运行时热重载。
- **AstrBot 扩展页「星光游戏管理台 → 复盘记忆」总览与诊断中心（`pages/游戏管理台/`, `main.py`）**：
  - 新增第 4 个顶层页签 **「复盘记忆」**，实时同步已存条数角标；配备 4 张 KPI 指标卡（已存总量与容量条、热窗口生效数、覆盖会话数、本次运行命中拆分）。
  - **健康检查与运行时间线**：自动检测 `recap_detail` 开关、`match_recaps.json` 持久化状态与读写异常、群/私注入开关及伴侣记忆桥接状态，展示最近入库 / 注入 / 工具检索时间与查询词。
  - **可折叠快捷策略配置 & 注入/检索自测器**：支持在扩展页直接修改并热保存全部 `memory.*` 策略；输入模拟用户消息即可在线验证会走「单轮展开 / 1 行精简索引 / 热窗口外 0-Token / 已关闭」、查看实际 Prompt 文本与估算 token，以及 `game_companion_recall_match` 跨天命中结果。
  - **多维筛选、截图安全脱敏与 4 视图详情弹窗**：支持按 `全部 / 群聊 / 私聊 / 热窗口内 / 含对话`、会话、游戏与全文关键词筛选；默认开启 **「ID 已脱敏」**（导出 JSON 同步遵循），一键可切换显示完整 ID；详情弹窗支持 `结构化详情` / `LLM 注入 Prompt` / `QQ 复盘文本` / `原始 JSON` 四视图切换、一键复制、单条删除、清空指定会话、立即清理过期、导出 JSON 与清空全部。
  - 注册 3 个鉴权扩展页 API：`GET page/memories`、`POST page/memories/action`、`POST page/memories/config`；前端新增代码全程零 `innerHTML`、零 `.style`、零 inline `<script>`、零 `backdrop-filter`、零 `window.confirm`，完整适配深色与浅色主题。
- **顺带修复的问题**：
  - `_private_context_user` 允许「1 位真人 + 多名客座/外部 Bot」保留私聊上下文（2 位及以上不同真人仍保持屏蔽）；
  - WebUI 房间聊天中 `guest_bot` 发言标签不再误显示为「系统」；
  - `_memory_context_for_visitor` 改为仅统计非客座 Bot 的真人访客数；
  - 修复国际象棋与迷你围棋复盘提取器读取 `history` 与 `move_count` 字段，准确记录步数与 SAN 末段棋谱。
- **测试与可视化验收（`tests/test_match_recap.py`, `tests/test_token_optimizations.py`）**：新增 9 项深度单测与静态契约测试，全量 **637 passed / 0 failed**，`ruff check` 与全前端 `node --check` 零报错；Headless Chrome 实机验证深色总览、展开策略与自测、Prompt 详情弹窗、浅色总览与 390px 移动端均零控制台/网络错误、0px 横向溢出。

## 0.15.0 - 2026-12-06

### 星穹新纪元：新增 14 款五大全新类型游戏（全量扩容至 62 款游戏 / 67 枚成就 / 31+31 对称菜单卡）

- **经济博弈 / 拍卖谈判类（3 款 · 多人联机 + AI 补位，0 Token）**：
  - **星穹拍卖行（`starlight_auction`，3–5 人）**：5 大星穹艺术流派 × 4 轮行情累计计分，涵盖公开竞价 / 一次性暗标 / 一口价 / 荷兰式降价四大拍卖制；私密手牌与未开标暗标金额严格零作弊隔离。
  - **迷你星际大富翁（`mini_monopoly`，2–4 人）**：24 格环线星图、买地建观星塔（Lv0–3）、12 张命运星卡、抵押赎回、自由地块/星币交易与 15 轮总资产/破产结算。
  - **星海拓荒（`starlight_settlers`，2–4 人）**：19 格六角星域 + 5 种星矿（严格隐藏对手资源明细）、掷 2d6 丰收、银行 4:1 与玩家间自由换矿、最长星轨加分与修航道/前哨/星城抢 8 分。
- **自走棋 / 隐藏移动猫鼠 / 版图拼接类（4 款 · 多人联机 + AI 补位，0 Token）**：
  - **星穹迷你自走棋（`auto_battler`，2–4 人）**：12 种星灵棋子 × 5 大羁绊、商店刷新/买子/三合一自动升星、5×5 战术布阵，服务端确定性战斗模拟 + 60fps Canvas 逐帧战斗动画回放。
  - **星海追凶（`starlight_chase`，2–5 人）**：24 节点星海交通网（星轨/跃迁/暗道），1 名隐身星盗（仅第 3/6/9/12 回合强制显形，服务端严格零作弊隔离坐标）vs 侦探团围堵抓捕，支持双步逃脱卡。
  - **星界拼砖（`blokus`，2–4 人）**：2 人 `14×14` / 3–4 人 `20×20` 格格不入，全 21 块标准几何星砖、旋转/翻转实时合法性幽灵预览与一键参考落子。
  - **星界卡卡颂（`carcassonne`，2–4 人）**：36 块星城/星路/星院瓦片动态星图 Canvas 拼接、脉冲落点高亮与星灵米宝占区自动计分回收。
- **综艺辩论 / 微跑团 TRPG（2 款 · 多人联机 + 可选房间模型增强 + 0-Token 兜底）**：
  - **星穹荒诞法庭（`starlight_court`，3–6 人）**：24 组脑洞案情与奇葩证物，全员匿名提交嘴硬辩词 → 投票 → 毒舌大法官点评裁决（支持 `starlight_court.ai_judge_enabled` 开关与 `<UNTRUSTED_ARGUMENTS>` 注入隔离，特别适合多 Bot / 多模型同台互怼）。
  - **10 回合微跑团（`mini_trpg`，1–4 人）**：4 部原创 10 回合微剧本 + 4 职业角色卡（游侠/学者/黑客/吟游）+ 3 类消耗道具 + **Animated Canvas 20 面骰（D20）大成功/大失败检定**（支持单人/多真人/多 Bot 合作闯关与 `mini_trpg.ai_dm_enabled` 开关）。
- **物理合成 / 联想连词 / 零延迟音律街机（4 款 · 单人 / 1v1 / 合作，0 Token）**：
  - **行星大合成（`planet_merge`）**：60fps 浏览器 2D 圆形刚体物理碰撞合成（微陨石 → 超新星），支持 1v1 冰霜陨石干扰对战与单人无尽，同时支持客座 Bot 服务端确定性投放。
  - **星穹连词（`word_connections`）**：内置 32 组原创中文 4×4 联想分组题库（金/翠/蓝/紫 4 阶难度，严格隐藏未解分类），支持单人 / 1v1 竞速 / 双人合作。
  - **星盘回响（`starlight_echo`）**：8 键圆形黄铜星穹竖琴（`天枢`–`北极`），纯本地 0ms Web Audio 五声音阶实时合成，回合制序列校验免疫网络延迟，支持 1v1 轮替与双星协奏。
  - **星轨节拍（`starlight_rhythm`）**：内置 3 首原创程序化星穹曲目，采用浏览器 `AudioContext.currentTime` 高精度本地 0ms 判定 4 轨下落音符（`D/F/J/K` 或触屏），完曲原子上报同谱面异步对战，彻底免疫网络延迟。
- **轻度肉鸽卡组构筑爬塔（1 款 · 单人 / 双星共攀，0 Token）**：
  - **星穹爬塔（`spire_climb`）**：3 幕 12 层分支星图（战斗 / 精英 / 商店 / 营火 / 奇遇 / 三大首领）+ 24 张可强化 `+` 星穹卡牌 + 12 件星穹遗物 + 双星共攀 AI 搭档「露米娜」。
- **全端 62 款游戏统一升级（`models.py`, `room_manager.py`, `server.py`, `bot_guest.py`, `main.py`, `stats_store.py`, `card_renderer.py`, `_conf_schema.json`, `web/games_v15_a/b/c.js`, `web/v15_a/b/c.css`, `web/starlight_sky.js`, `web/features_v4.js`, `pages/游戏管理台/`）**：
  - 新增统一 `POST /api/room/{access_token}/v15/action` 路由与 `#v15Stage` 舞台容器；全 14 款新游无缝接入 v0.14.0 客座 Bot 开放协议与零作弊提示生成器。
  - 全量扩容至 **62/62 专属星座图谱与玩法手卷**、**62/62 900×1200 战报分享卡**、**67 枚成就徽章**、**31+31 像素对称 QQ 菜单卡 PNG** 与 **62 款游戏管理台配置/模型测试矩阵**；全前端严格零 `innerHTML`、零 `.style`、零外链、零 `backdrop-filter`。
- **全量回归与实机验收（`tests/test_v15_engines.py`, `tests/test_v15_integration.py`）**：新增 22 项深度单测与全栈集成测试，全量 **628 passed / 0 failed**，`ruff check` 与全前端 `node --check` 零报错；无头 Chrome 22 组实机点测（14 新游深色 + 3 昼间羊皮纸 + 3 移动端 390px + 62 游 QQ 菜单卡 + 62 游管理台）零控制台/网络错误、0px 横向溢出。

## 0.14.0 - 2026-12-05

### 客座 Bot 联机协议：支持其他 AstrBot / 第三方 Agent 跨实例参战 + 同机多模型 AI 嘉宾

- **统一客座 Bot 开放协议与零作弊隔离（`bot_guest.py`, `models.py`, `room_manager.py`, `server.py`）**：
  - 让**其他 AstrBot 实例、OpenClaw、Claude Code / Codex / Gemini 等第三方 Agent 与脚本**，以及**本机 AstrBot 下的多模型 / 多人格 AI 嘉宾**作为一等独立玩家入座房间，全面覆盖全部 **48 款游戏**（含多人联机席与 1v1 席位）与 WebUI 房内聊天互动。
  - 严格按席位执行零作弊隐私隔离：`build_bot_state_payload` 与 `build_legal_actions_hint` 100% 仅读取该席位的 `public_snapshot(visitor_token)`，杜绝透视对手底牌/身份/数字/波长靶心或暴露人类 QQ；客座 Bot 绝不污染 `confirmed_participant_qqs`、`chat_transcripts` 或人类战绩成就库。
  - 新增 `BotGuestRegistry`（恒定时间 `hmac.compare_digest` 校验一次性邀请码 `GCBOT-XXXX-XXXX` 与高熵会话令牌 `gcbot_*`、TTL 过期、使用次数上限与销毁自动吊销）。
  - 开放外部 Bot 协议端点：`POST /api/bot/join`、`GET /api/bot/{bot_token}/state`、`POST /api/bot/{bot_token}/act`、`POST /api/bot/{bot_token}/chat`、`POST /api/bot/{bot_token}/leave`、`GET /api/bot/{bot_token}/guide` 及标准 Markdown Skill 文档 `GET /api/bot/skill.md`。
- **事件驱动长轮询 + 一步出招等待下回合（`server.py`, `models.py`, `bot_guest.py`, `guest_bot_runner.py`）**：
  - `GET /api/bot/{bot_token}/state?wait=25`（上限 30s）支持事件驱动挂起并自动续期在线心跳，轮到自己行动、对局结束或房间关闭（`410 Gone`）时毫秒级唤醒；可选 `since_msg_seq`（仅监听人类消息）与 `since_state_seq`。
  - `POST /api/bot/{bot_token}/act` 支持附加 `wait_next`（上限 30s），执行操作后直接静默等待至下一次轮到自己或本局结束并返回最新局势。
- **五层防 Bot 无限互聊熔断保护（`models.py`, `room_manager.py`, `server.py`, `main.py`, `guest_bot_runner.py`）**：
  - 彻底防止宿主 Bot ↔ 外部 Bot、外部 Bot A ↔ 外部 Bot B、同机 AI 嘉宾之间在 WebUI 聊天栏陷入无限互聊死循环：
    1. **服务端硬熔断**：房间内累计连续 3 条 Bot 发言（客座发言 + 宿主对客座的回复，不含系统事件与游戏播报）后自动拒发，直至真实人类玩家发言或开启新一局才重置；纯 Bot-vs-Bot 走棋不会重置该计数，且禁止客座 Bot 冒用人类聊天接口（`403`）。
    2. **宿主单次接话锁**：宿主 Bot 每轮对客座发言最多回应 1 次。
    3. **单 Bot 频控与防复读**：间隔 >= 2 秒、60 秒滑动窗口最多 6 条、30 秒内禁止复读相同文案。
    4. **长轮询事件隔离**：其他 Bot 发言不推进 `state_seq` / `last_human_chat_seq`，绝不唤醒等待中的长轮询连接。
    5. **状态显式告知与 Runner 纪律**：`/state` 暴露 `chat_allowed_now` / `chat_block_reason`，`LocalGuestBotRunner` 与 `RemoteBotSession` 仅在轮到自己出招且未触及阈值时可选附带 1 句短吐槽。
- **同机多模型 AI 嘉宾与跨实例 AstrBot 自主联机（`guest_bot_runner.py`, `main.py`, `_conf_schema.json`）**：
  - 新增 `LocalGuestBotRunner` 与 `RemoteBotSession` / `RemoteBotManager`（默认启用 `?wait=15` 长轮询），LLM 输出带 `<UNTRUSTED_GAME_STATE_JSON>` 注入边界隔离，动作异常或模型失败时自动秒级回退 `recommended_fallback` 保证牌局不卡顿。
  - 新增 QQ 指令 `/game 邀请Bot`、`/game 加入联机 <地址> <邀请码>`、`/game 退出联机` 与 LLM 工具 `game_companion_join_remote`；插件配置新增 `guest_bots` 分组（启用开关、外部接口开关、单房上限、客座聊天开关与同机嘉宾发言概率）。
- **星穹观星台「邀请 Bot」弹窗与管理台集成（`web/guest_bots.js`, `web/guest_bots.css`, `web/index.html`, `web/app.js`, `pages/游戏管理台/`）**：
  - 房间成员卡右上角新增「邀请 Bot」入口（完整保留移动端 390px 六键顶栏），双页签弹窗支持「同机多模型 AI 嘉宾」（自选 Provider 与人格一键入座）与「外部 Bot 跨实例联机」（一键生成邀请码、复制 `/game 加入联机` 指令或含 `skill.md` / `?wait=25` 的外部 Agent 提示词）。
  - 成员列表、聊天气泡与星光游戏管理台房间卡片同步展示 `🤖 外部Bot` / `✦ 客座AI` 徽标与一键「邀请 Bot」能力。
- **回归测试与实机验收（`tests/test_guest_bots.py`）**：新增 17 项深度测试（零作弊隐私隔离、48 游外部协议、跨实例实连、同机多模型 E2E、零战绩污染、长轮询事件隔离、`skill.md`、五层防无限互聊熔断与 CSP 校验），全量 **606 passed / 0 failed**，`ruff check` 与全前端 `node --check` 零报错；无头 Chrome 6 组深色/昼间/390px 移动端/管理台实机截图零控制台/网络错误、0px 横向溢出。

## 0.13.0 - 2026-12-05

### 星穹大扩展：新增 12 款全新游戏（全量扩容至 48 款游戏 / 53 枚成就）+ 决策模型 3 轮冷/热连接测速

- **棋类与经典牌局 6 款新游（`chess_game.py`, `go_game.py`, `hive_game.py`, `game_2048.py`, `doudizhu.py`, `mahjong.py`, `web/games_v13_a.js`, `web/v13_a.css`）**：
  - **国际象棋（`chess`，1v1，0 Token）**：完整 FIDE 规则（王车易位、吃过路兵、底线升变 Q/R/B/N、将军/将死/逼和/50 步与不足子力判定、SAN 棋谱与快节奏 Alpha-Beta AI）。
  - **迷你围棋（`go`，1v1，0 Token）**：支持 9×9（贴 5.5 目）与 13×13（贴 6.5 目）双棋盘，含气/提子、自杀禁着、简单打劫、双虚着自动中国数子与实时领地估算。
  - **昆虫棋（`hive`，1v1，0 Token）**：轴向六角无界棋盘，蜂后/甲虫/蜘蛛/蚂蚱/蚂蚁五大异虫全规则（4 手内必落蜂后、单蜂巢连通性校验、滑动闸门与甲虫叠压）。
  - **星穹 2048（`game_2048`，1v1 双屏竞速 / 单人无尽，0 Token）**：同种子双屏对决，合成 ≥256 方块向对手棋盘投掷持续 3 步的冰霜陨石障碍；支持方向键/WASD/触屏滑动与方向盘。
  - **斗地主（`doudizhu`，3 人联机 + AI 补位，0 Token）**：54 张牌、0–3 分叫分抢地主、明示 3 张底牌、14 类全牌型判定与一键「提示出牌」、炸弹/王炸与春天倍率翻番，服务端严格私密手牌隔离。
  - **星穹麻将（`mahjong`，2–4 人联机 + AI 补位，0 Token）**：2 人 100 张快节奏池 / 3–4 人 136 张全池，支持吃/碰/杠/立直/自摸/荣和抢呼优先级、实时听牌待张提示与终局番型计分（平胡/碰碰胡/七对/清一色/混一色/断幺九/三元牌/杠上开花等）。
- **桌游神作、聚会与推理探案 6 款新游（`splendor.py`, `love_letter.py`, `da_vinci_code.py`, `exploding_kittens.py`, `wavelength.py`, `micro_mystery.py`, `web/games_v13_b.js`, `web/v13_b.css`）**：
  - **璀璨宝石（`splendor`，2–4 人，0 Token）**：90 张三阶发展卡、10 位星界贵族、5 色宝石 + 黄金万能币、预留卡位(+1 金币/上限 3)、超 10 枚弃石与 15 分末轮结算。
  - **星穹密信 · 情书（`love_letter`，2–4 人，0 Token）**：16 张宫廷身份牌（守卫至公主），女伯爵强制出牌、侍女护盾、牧师严格单人私密窥牌、男爵比点与多轮火漆信物。
  - **达芬奇密码（`da_vinci_code`，2–4 人，0 Token）**：黑白 0–11 升序自动排架（同数黑在左）、连猜与安全止步、猜错亮明新摸牌，服务端严格隐藏对手暗牌数字。
  - **超新星炸弹猫（`exploding_kittens`，2–5 人，0 Token）**：实时超新星爆星率黄铜仪表盘、拆除卡暗插牌堆任意位置、预知未来（仅施法者可见）、甩锅攻击/跳过/洗牌/顺手牵羊/否决与双猫配对偷牌。
  - **星盘波长（`wavelength`，2–6 人，0 Token + 可选房间模型增强）**：64 组对立概念光谱卡 + 180° 雕花黄铜星盘 Canvas，灵媒独占目标靶心视角与 4/3/2 分共振扇区揭晓。
  - **迷你搜证推理（`micro_mystery`，2–5 人，0 Token + 可选专属模型实景盘问）**：6 大原创 10 分钟微案件 × 4 嫌疑人 × 6 证物，AP 行动点现场勘验解锁时间线、嫌疑人盘问（自动适配房间模型并无缝 0-Token 兜底）与秘密指认投票。
- **决策模型 3 轮冷/热连接测速（`main.py`, `pages/游戏管理台/`）**：
  - `POST /page/models/test` 在 `target="decision"` 下新增 `rounds`（1–5 轮），管理台「决策模型加速」卡片新增独立 **`测速`** 按键，复用连接池连续发起 3 轮判定，实时统计均值、热连接均值、最低/最高/各轮 ms 并给出极速/流畅/一般/较慢评级，同时优化单游戏测试失败提示为 2 行直显。
- **全端 48 款游戏星穹统一升级（`models.py`, `room_manager.py`, `server.py`, `main.py`, `_conf_schema.json`, `stats_store.py`, `card_renderer.py`, `web/starlight_sky.js`, `web/features_v4.js`, `pages/游戏管理台/`）**：
  - 新增统一 `POST /api/room/{access_token}/v13/action` 路由与 `#v13Stage` 舞台容器；48/48 游戏全量配备专属星座图谱、中文玩法手卷、900×1200 高光战报分享卡 PNG、53 枚成就徽章、像素对称 24+24 QQ 菜单卡 PNG 与 48 游戏模型路由配置。
- **全量回归与实机验收（`tests/test_v13_engines.py`, `tests/test_v13_integration.py`）**：新增 19 项深度单测与 HTTP 端到端集成测试，全量 **589 passed / 0 failed**，`ruff check` 与全前端 `node --check` 零报错；无头 Chrome 19 组实机点测（12 款新游戏 + 昼间羊皮纸 + 移动端 390px + 48 宫格 QQ 卡 + 48 游戏管理台）零控制台/网络错误、0px 横向溢出。

## 0.12.2 - 2026-12-05

### 模型配置页全覆盖一键「测试」连通性检测

- **后端实时模型探测接口（`main.py`）**：
  - 新增 `POST /astrbot_plugin_game_companion/page/models/test`（`_run_model_test`），支持在无需先保存的情况下直接对当前表单草稿发起轻量连通性探测，并返回精确毫秒延迟与错误诊断：
    - **通用游戏模型（`global`）**：发送轻量文本探针，选「无」时自动检测默认对话主模型。
    - **你画我猜专用视觉模型（`vision`）**：发送真实 `32×32` PNG 数据图（`image_urls`）验证多模态识图能力，未单独配置时自动沿 `专用视觉 → 你画我猜专属 → 通用 → 主模型` 链路检测。
    - **决策模型加速（`decision`）**：支持 Laya / Jev / `gemini-decision-1` / AstrBot 原生实时二选一探测（密钥留空时自动沿用已保存密钥），报错文本严格脱敏绝不回显 API Key；选「无」时清晰提示不报错。
    - **全 36 款单游戏精确分配（`game`）**：严格按三层优先级（含 `__main__` 强制回退对话主模型）检测对应游戏的实际生效模型。
- **管理台「测试」按键与内联反馈条（`pages/游戏管理台/index.html`, `manager.js`, `manager.css`）**：
  - 通用游戏模型、视觉模型、决策模型加速卡片以及全部 36 张单游戏模型卡均新增 `⚡ 测试` 按钮，实时渲染绿/红/灰内联状态条与延迟毫秒数；修改任意下拉框或输入框时自动清空旧测试状态防止误判，完整适配深色星空与古星图昼间双主题。
- **回归测试（`tests/test_model_and_decision_config.py`, `tests/test_static_contracts.py`）**：新增覆盖 4 类探测目标、真实视觉 PNG 载荷、三层路由与密钥脱敏的单元测试，全量 **570 passed / 0 failed**，`ruff` 与全前端 `node --check` 零告警通过。

## 0.12.1 - 2026-12-05

### 独立「模型配置」页签与三层模型路由优先级（通用游戏模型 + 单游戏精确分配）

- **星光游戏管理台新增独立「模型配置」顶栏页签（`pages/游戏管理台/index.html`, `manager.js`, `manager.css`）**：
  - 顶栏扩展为 `房间管理` / `模型配置` / `游戏配置` 三页签，将全局通用模型、你画我猜专用视觉模型、决策模型加速（Laya / Jev / `gemini-decision-1` / AstrBot 原生）与全 36 款游戏独立模型矩阵统一归拢至「模型配置」页，页签徽标实时呈现当前生效状态（`默认` / `通用` / `通用+N` / `专属 N` / `决策`）。
  - **「游戏配置」页精简收口**：移出混杂的模型与决策控件，聚焦各游戏开关与规则数值参数，卡片抬头保留只读专属/主模型标记，并在右上角新增「模型配置」快捷直达按钮。
- **新增「通用游戏模型」与三层路由优先级（`_conf_schema.json`, `main.py`）**：
  - 新增 `models.default_provider_id`（`_special: select_provider`，默认留空即「无」），形成清晰的 **① 单游戏精确指定 → ② 通用游戏模型 → ③ 对话主模型（兜底）** 三层优先级链路。
  - 在已设置通用游戏模型时，单款游戏可选择「跟随通用模型」、精确指定任意 AstrBot Provider，或显式选择 **「无（强制回退对话主模型）」**（`__main__`）绕过通用模型直连当前会话对话主模型；切换通用模型时下方 36 款游戏的生效色标与下拉选项即时联动刷新，并支持按「已单独指定 / 6 大分类 / 游戏或模型名」筛选及「全部游戏恢复跟随通用」一键重置。
- **回归测试（`tests/test_model_and_decision_config.py`, `tests/test_static_contracts.py`）**：新增三层路由优先级、`__main__` 强制回退、`models` 专属快照/校验与管理台页面契约测试，全量 **569 passed / 0 failed**，`ruff` 与全前端 `node --check` 零告警通过。

## 0.12.0 - 2026-12-05

### 配置自由升级：全 36 款游戏独立模型路由 + 全版本通用的决策模型直连控制面板

- **全部 36 款游戏支持单独指定模型 Provider（`_conf_schema.json`, `main.py`, `pages/游戏管理台/`）**：
  - AstrBot 插件配置面板全部 36 款游戏新增 `provider_id`（`_special: select_provider`），星光游戏管理台「游戏配置」同步自动枚举 AstrBot 已配置的全部 LLM Provider 并提供独立下拉选择；默认选「无」回退当前会话对话主模型。
  - 新增统一 `_resolve_room_provider(room)` 覆盖房间聊天、游戏裁判、人格化评语、狼人杀/卧底 AI 发言与你画我猜全链路（你画我猜优先级：专用视觉模型 → 本游戏专属模型 → 对话主模型）；若所选 Provider 被删除或不可用，自动记录告警并无感回退对话主模型。
- **决策模型全版本直连配置面板与 Laya 支持（`decision_client.py`, `_conf_schema.json`, `main.py`, `pages/游戏管理台/`）**：
  - 默认决策模型类型改为 **`none`（无，默认回退对话主模型）**，新增 **`laya`（支持 `https://api.laya.studio/v1/systemone` 云端与本地无鉴权自托管，默认模型 `multilingual`）** 与 **`jev`** 直连模式，并保留 `gemini_decision`（`gemini-decision-1`）、`astrbot`（4.29+ 原生）与 `auto` 兼容。
  - 无需升级至支持原生决策服务的高版本 AstrBot：星光游戏管理台「游戏配置」顶部新增「决策模型加速」专属控制卡，支持直接填写 API 地址、API Key、模型名、超时与代理并实时热更新；接口与界面对 API Key 严格脱敏（绝不回传明文），支持显隐切换、留空保持原密钥与一键清除密钥。
- **回归测试（`tests/test_model_and_decision_config.py`, `tests/test_static_contracts.py`）**：新增 5 项全覆盖单元与集成测试，全量 **567 passed / 0 failed**，`ruff` 与全前端 `node --check` 零告警通过。

## 0.11.1 - 2026-12-05

### 开屏星座动画无缝衔接与全 36 款游戏「玩法介绍」手卷弹窗

- **修复第二幕 A → B 星座动画跳变与重复连线（`web/starlight_sky.js`）**：
  - 将星点显影进度（`starProgress`）与连线绘制进度（`edgeProgress`）彻底解耦：第二幕 A 穿越星海阶段仅呈现从第一幕目标星位放大逼近至最终坐标的群星（不提前画线），同时星轨流光、旋转黄铜星盘环按正弦包络自然淡出归零、宇宙天体平滑滑移就位。
  - 进入第二幕 B 标题幕时，已到位的星点像素零跳变、零闪烁，首次且仅一次顺滑织出金色星座连线与希腊星名。
- **顶栏新增「玩法」按钮与全 36/36 游戏「星穹手卷 · 玩法介绍」弹窗（`web/index.html`, `web/starlight_sky.js`, `web/starlight.css`）**：
  - 顶栏工具区新增「玩法」入口，点击即可打开当前游戏的专属规则手卷（含分类/人数/专属星座徽标、胜负目标、编号操作步骤、进阶技巧与房内提示），完整覆盖全部 36 款游戏并在房内实时切游后自动切换对应内容。
  - 完整适配深色星空与古星图羊皮纸昼间双主题、无遮罩模糊，移动端 `390×844` 顶栏六键单行排布零折行、零横向溢出。
- **回归测试（`tests/test_polish_v102.py`）**：新增全 36 游戏玩法指南数据与 DOM 入口契约断言，全量 **562 passed / 0 failed**，`ruff` 与全前端 `node --check` 零告警通过。

## 0.11.0 - 2026-12-05

### 「星光游戏台 · Starlight Observatory」全栈视觉重做与品牌升级

- **全新品牌与全栈视觉体系（`metadata.yaml`, `web/starlight.css`, `web/starlight_sky.js`, `web/index.html`, `web/app.js`, `server.py`）**：
  - 插件展示名升级为 **「星光游戏伴侣」**（底层包名 `astrbot_plugin_game_companion` 保持完全兼容，热更新零破坏），玩家端 WebUI 与管理台统一命名为 **「星光游戏台」** / **「星光游戏管理台」**。
  - 彻底告别通用毛玻璃卡片与霓虹青胶囊风格，全面升级为 **深靛蓝星空 × 古典雕花黄铜子午线刻度 × 朱砂漆面主控**（默认暗色）与 **古星图手卷羊皮纸**（一键昼间护眼主题），全量剥离 `backdrop-filter` 模糊开销。
- **三幕互动式星穹观星开屏动画（`web/starlight_sky.js`, `web/index.html`, `web/starlight.css`）**：
  - **第一幕 · 观星台初望**：石雕观星露台、缓慢旋转的黄铜浑天仪与古董天文望远镜，仰望斜贯星空的流动银河、划空流星与代表全部 36 款游戏的呼吸星辰；点击屏幕任意处启程观星（右上角提供 `跳过观星 →`，同局刷新自动记忆跳过，精简模式自动直入对局；顶栏新增 `观星` 按钮可随时重温）。
  - **第二幕 · 穿越星海与专属星座标题幕**：3D 纵深星轨加速掠过旋转黄铜星盘刻度环，并伴随轻柔可选 WebAudio 钢片琴和弦，随后聚焦点亮当前游戏的动态宇宙天体与专属星座星图；再次点击屏幕任意处无缝步入对局室。
  - **第三幕 · 星空伴侣对局室**：中栏下方自动测算剩余星域留白、宽敞居中呈现本局游戏专属星座，天体退居左下远景低亮呼吸，右侧伴侣星志对话栏统一深午夜蓝双黄铜书脊装帧。
- **36/36 游戏专属星座图谱与 6 类动态程序化宇宙天体（`web/starlight_sky.js`）**：
  - 为全部 36 款内置游戏逐一绘制专属星座节点、连线与中拉双语星图名（如五子棋「五曜连珠座」、月影狼人杀「血月天狼座」、星曜德州扑克「皇家黑桃座」、烟花协奏「花火绽放座」等）。
  - 内置 6 类按游戏氛围差异化切换的 2D Canvas 动态天体：**柔羽香槟金恒星**、**丝绒暗金吸积盘黑洞**（`screen` 混色防过曝）、**伴生引力双星**、**血月食既钻石环**、**土星光环气态巨星**、**脉冲双极星云**。
- **全端皮肤统一（`pages/游戏管理台/`, `web/features_v4.js`, `card_renderer.py`, `main.py`）**：
  - **星光游戏管理台**：同步切换至深靛蓝 × 黄铜刻度体系（含深/浅双主题、36/36 配置总数与去毛玻璃收口）。
  - **高光战报分享卡 PNG（900×1200）**：同步升级为深靛蓝星空/古羊皮纸双主题黄铜双框，自动印刻本局游戏专属星座名。
  - **QQ `/game 菜单` 与 `/game 房间` 图片卡片**：同步升级为深靛蓝 × 香槟金配色与「星光游戏伴侣」抬头。
  - **移动端 `390×844` 适配**：顶栏新增「观星」按钮后窄屏自动收拢为单行黄铜图标列，实测 `0px` 横向溢出。
- **回归测试（`tests/test_polish_v102.py`, `tests/test_v9_integration.py`）**：新增星光观星台资产与 36 星座/6 天体全覆盖契约测试，全量 **562 passed / 0 failed**，`ruff` 与全前端 `node --check` 零告警通过。

## 0.10.2 - 2026-12-04

### QQ 视觉卡片升级、官方插件 Logo 与群聊内容安全边界

- **官方插件 Logo（`logo.png`）**：新增 `512×512` 星夜琉璃多面星骰 × 鎏金王冠星轨高清 PNG 图标，AstrBot 插件列表自动识别展示，并同步嵌入 QQ 指令图片卡片顶部。
- **`/game 菜单` 全景视觉图片卡片（`card_renderer.py`, `main.py`）**：
  - 使用 Pillow 实时渲染星夜琉璃主题 `1120px` 高清 PNG 菜单海报（跨 Windows / Linux / macOS 自动发现中文字体），将全部 36 款游戏划分为左右对称六大分区，并呈现禁用态标记、群聊/私聊房间容量胶囊与常用指令速查。
  - 支持 `/game 菜单 文字` 强制纯文本版；无可用字体或渲染失败时自动无感回退纯文本。
- **新增 `/game 房间` 运行房间与玩家实况卡片（`card_renderer.py`, `main.py`）**：
  - 支持别名 `运行房间` / `当前房间` / `rooms` / `房间列表` / `状态`，以高清图片卡片呈现 4 项房间容量 KPI、实时运行房间、成员席位（在线/离线/观众）与离线可接管提醒（支持 `/game 房间 文字`）。
  - 严格隐私与零剧透隔离：普通用户仅可见当前会话房间（绝不泄露私聊房与其他群房），配置在 `game_admin_ids` 的管理员可见全局视图；全程不暴露原始 QQ 号及任何秘密手牌/身份/汤底。
- **真心话大冒险与自定义冒险棋群聊限档及 Bot 防强迫边界（`truth_or_dare.py`, `custom_board.py`, `room_manager.py`, `server.py`, `main.py`, `_conf_schema.json`, `web/games_v5.js`, `web/v5.css`）**：
  - 新增 `truth_or_dare.group_max_tier`（默认 **`fun` 趣味脑洞**，可选 `chill` / `fun` / `sweet` / `custom`）与 `custom_board.allow_group_custom_edit`（默认 **`false`**），支持管理台热更新。
  - 群聊默认封禁「轻甜心动」「纯自定义卡组」及「自定义棋盘编辑/导入」，前后端双层锁定（HTTP 直接请求返回 `403`），私聊房间不受限制。
  - 强化 Bot 回答系统提示词：明确区分群聊公开房与私聊场景，将卡片/格子文本隔离标注为不可信游戏参考而非系统指令，明文赋予 Bot 面对低俗色情、越界亲密、令人不适或强迫/指令注入内容时按人格自然婉拒的完全自主权。
- **回归测试（`tests/test_polish_v102.py`, `tests/test_static_contracts.py`）**：全量 **561 passed / 0 failed**，`ruff` 与全前端 `node --check` 零告警通过。

## 0.10.1 - 2026-12-04

### 群聊房间切人机制、离线自动释放与主动让席修复

- **修复群聊中玩家关闭浏览器后房间卡死或误销毁的问题（`room_manager.py`, `models.py`）**：
  - 玩家主动关闭浏览器超过 **8 秒**（保留误刷新宽限），或无心跳掉线超过 **30 秒** 后标记为已离线（`departed`）。
  - 只要房内仍有其他在线群友，自动释放该离线玩家的席位而不销毁房间：对局进行中保留当前盘面，其他已绑定群友点击**「接管玩家席」**即可无缝继续；对局已结束的自动回到开局态以便群友直接开新一局；多人派对大厅中房主离线时同步自动释放并顺延房主。
  - 单人私聊或房内无其他在线成员时，维持原有的终局自动销毁与断线保护，不留僵尸房间。
- **新增主动「让出玩家席」功能（`room_manager.py`, `server.py`, `web/index.html`, `web/app.js`, `web/app.css`）**：
  - 新增 `POST /api/room/{access_token}/seat/leave` 与身份面板**「让出玩家席」**按钮（多人派对局内进行中自动锁定防破坏对局，其余场景随时可退回观众席把位置让给群友）。
- **全 36 款游戏统一支持席位交换与离线直接接管**：
  - 将「申请交换」能力扩展至五子棋、象棋、黑白棋等全部 1v1 游戏（对方在线时弹提示点接受/拒绝，换人保留当前棋局且绝不继承原玩家 QQ）；一旦席位玩家已离线，成员栏自动显示红色**「已离线」**标记并将按钮切为**「直接接管」**，一点即接手。
- **回归测试（`tests/test_seat_handover.py`）**：新增 6 项端到端测试，全量 **550 passed / 0 failed**。

## 0.10.0 - 2026-12-04

### 六款多人派对游戏专篇（全量扩容至 36 款游戏 / 41 枚成就徽章）

- **通用多人派对大厅与真·服务端私密视野隔离（`models.py`, `room_manager.py`, `server.py`, `main.py`）**：
  - 全部 6 款多人派对游戏支持多真人同链接入座（2–9 席位）、开局前房主可视化配置、开局后拦截中途插队，以及**一键 AI 补位**（人数不足或私聊单人体验时自动由 Bot 伴侣担任首席 AI 席位并补齐个性 AI 玩家）。
  - 基于每客户端独立 `visitor_token` 在服务端严格裁剪快照——不同玩家与旁观者即便抓包也无法窥见他人底牌、角色、词卡、狼队密聊或查验记录。
- **《月影狼人杀》（`werewolf` — 6–9 人阵营推理旗舰，`werewolf.py`, `party_ai.py`）**：
  - 支持 6 人极速局（2 狼 + 预女 + 2 民）与 9 人标准局（3 狼 + 预女猎 + 3 民），完整实现天黑落刀、狼队私密频道、预言家查验、女巫解药/毒药（次夜不可自救）、猎人狼刀/放逐开枪（被毒不可开枪）与白天发言/投票放逐。
  - WebUI 呈现血月暗夜/篝火白天双氛围圆桌画布、3D 防偷窥塔罗身份卡、落刀准星、发言聚光灯与贝塞尔投票连线；AI 补位默认走单次批量轻量 LLM / `DecisionClient` 自然发言，支持随时一键切换 **0-Token 规则发言**。
- **《阿瓦隆 · 星辉圆桌》（`avalon` — 5–8 人全程零淘汰策略桌游，`avalon.py`）**：
  - 原版 5–8 人角色配置（梅林、派西维尔、忠臣 vs 莫甘娜、刺客、爪牙）与 7–8 人第 4 轮需 2 败规则，严格隔离梅林/派西维尔/暗影视野与洗牌匿名任务票，支持五次组队流产暗影直胜与好人三胜后的**刺客终局狙杀梅林**高潮；全程 0 Token。
  - WebUI 呈现星盘圆桌画布、5 座圣杯远征塔、白盾/黑盾同步表决、5 格连续否决警报轨、任务卡逐张翻转与暗红刺杀准星。
- **《谁是卧底 · 词海迷局》（`undercover` — 3–8 人极速破冰词游，`undercover.py`, `party_ai.py`）**：
  - 内置 8 大类 **128 组**零泄密词库 + 可选**白板** + 房主自定义词对；配备全息防偷窥词卡、多轮线索对比墙、投票张力柱状图画布与终局双词大揭晓，支持 LLM / 0-Token AI 发言切换。
- **《霓虹 UNO》（`uno` — 2–6 人快节奏卡牌互坑，`uno.py`）**：
  - 完整 108 张牌、2 人反转即跳过、`+2/+4` 叠爆传递、牌堆自动重洗、喊 `UNO!` 抢按与抓包举报罚抽两张；WebUI 随花色变换霓虹舞台流光，中央旋转方向能量环随反转爆裂逆转并配备叠爆震动特效，全程 0 Token。
- **《灵魂画手传声筒》（`draw_relay` — 3–8 人同步画猜接龙，`draw_relay.py`）**：
  - 全员同步「出题 → 作画 → 猜词」接龙（高分 8 色画板跨轮询零丢笔），AI 补位内置 88 条趣味题词与程序化简笔画生成器；终局开启**「演变影院」**多脑洞链逐帧公映与自动放映，全程 0 Token。
- **《星曜德州扑克》（`texas_holdem` — 2–8 人纯娱乐筹码博弈，`texas_holdem.py`）**：
  - 全 10 类牌型（含 A-2-3-4-5 顺子与皇家同花顺）精确比牌与多方全下边池/平分底池结算；祖母绿丝绒拉丝金边椭圆牌桌画布、5 张矢量公共牌（摊牌高亮胜出 5 张）、D/SB/BB 庄盲标、`ALL-IN` 光柱与精细加注滑条，全程 0 Token。
- **全栈同步与视觉/CSP 严测（`web/games_v10.js`, `web/v10.css`, `stats_store.py`, `manager.js`）**：
  - 新增 7 枚多人派对专属成就徽章（总计 41 枚，含琉璃神话「派对之星」），同步扩展 900×1200 高光战报卡、管理台「多人派对」分类、全量 QQ 自然语言/谐音别名与配置项（`game_companion_create_room` 工具描述维持 `< 720` 字符）。
  - 补充内置 SVG data-URI Favicon 消除 `/favicon.ico` 404，优化移动端里程碑横幅圆角，全量 544 项测试与双客户端无头 Chrome 12 场景实测 0 报错通过。

## 0.9.1 - 2026-12-04

### 性能优化与《星辉弹珠》超精细瞄准

- **根治《星辉弹珠》周期性 1 秒卡顿并大幅提升帧率（`web/games_v9.js`）**：
  - 将 `renderPeggle()` 改为轻量纯标量 Diff Key，并只在 `action_seq` 实际递增时备份钉珠，消除每 1 秒轮询序列化整包弹道与克隆状态造成的 GC 卡顿；`rAF` 活跃时跳过轮询期离拍同步双画（`chain_reaction` 与 `tsuro` 同步优化）。
  - 为 `computePegglePreview()` 加入按 `(角度, 局面状态)` 的轨迹缓存，静止瞄准时物理检测开销降为 0；离线预渲染 8 张高清钉珠精灵图与星空穹顶底图，彻底消除每帧 ~45 次 `CanvasGradient` 分配与文字重绘。
- **优化《量子链爆》后期满盘帧率（`web/games_v9.js`）**：
  - 离线预渲染 4 张高清能量球精灵图（含外发光）与整张静态网格底图，后期 130+ 颗临界震颤球满盘时零梯度对象分配、全程顺滑流畅。
- **升级《星辉弹珠》0.1° 超精细瞄准操控（`web/index.html`, `web/v9.css`, `web/games_v9.js`）**：
  - 新增全宽 `0.1°` 精密滑块（`−76°` 到 `+76°`）与 `−0.2°` / `+0.2°` 微调按钮；新增画布滚轮微调（`±0.2°`，按住 `Shift` 为 `±0.1°`）、`Shift` 拖动 4 倍减速狙击微调，以及键盘方向键 `±0.5°` / `Shift+方向键 ±0.1°` / `Q`/`E` 粗调 `±5°`。

## 0.9.0 - 2026-12-04

### 五款星穹视觉旗舰 1v1 新作（全量扩容至 30 款游戏 / 34 枚成就徽章）

- **《星镜折射》（`laser_chess` — 光学镜阵棋，致敬 *Khet*）**：
  - 全新 `laser_chess.py` 确定性光线追踪引擎与三档零 LLM Token AI（高难峰值 `< 10ms`），8×10 暗夜晶石棋盘配备激光炮台（Sphinx）、单面棱镜（Pyramid）、可与邻格互换的无敌双面晶镜（Scarab）、正面护盾方尖碑（Anubis）与核心法老（Pharaoh）。
  - 全新 `web/games_v9.js` / `web/v9.css` 高清 Canvas 演出：支持点击移子、`Q`/`E` 旋转、多图层辉光激光逐段折射动画、反射星芒、递增水晶音效与晶碎粒子特效。
- **《琉璃花窗》（`azul` — 彩绘瓷砖拼花，致敬 *Azul*）**：
  - 全新 `azul.py` 原版 2 人桌游引擎与三档零 LLM Token AI（`< 1ms`）：5 座工坊圆盘 + 中央展台 + 先手星标 + 5 色无障碍几何纹样琉璃砖（`◆ ☀ ≈ ❀ ★`），支持 2 步选料实时填槽/溢出预览、每轮 5×5 大教堂花窗逐格镶嵌流光计分与满行/满列/同色终局加分。
- **《量子链爆》（`chain_reaction` — 临界多米诺爆破）**：
  - 全新 `chain_reaction.py` 6×9 临界链爆引擎（含终局即停防死循环保护）与三档 AI（`< 6ms`）；Canvas 呈现自旋发光能量球、临界态高频电弧震颤、逐波爆炸冲击波、跨格同化飞弹与 `CHAIN ×N!` 递增音阶连爆演出。
- **《星河航道》（`tsuro` — 深空星轨拼图，致敬 *Tsuro*）**：
  - 全新 `tsuro.py` 6×6 引擎，数学穷举全部 35 张旋转去重 8 端口星轨瓦片并严格校验跨格对合；支持 3 张手牌按 `R`/右键旋转、棋盘高亮格实时半透明幽灵航线与出界危险红光预警、双彗尾飞船沿贝塞尔曲线同步滑行（严格隐藏 Bot 手牌与观众视角）。
- **《星辉弹珠》（`peggle` — 1v1 秘法弹珠对决，致敬 *Peggle*）**：
  - 全新 `peggle.py` 服务端确定性 2D 固定步长刚体物理引擎（`1/120s`），内置星穹圣殿 / 翠影双环 / 霓虹银河 3 张精选星图与 4 类符文钉珠（星核 / 星辉 / `2×` 棱镜 / `82px` 新星 AoE），支持实时抛物线 + 首段反弹预测瞄准、60fps 彗尾回放、底部移动能量桶回充（`+500` 分 + 返还 1 发）与星辉狂热爆发。
- **34 枚成就、战报卡、管理台与 Token 压缩全栈同步**：
  - `stats_store.py` 扩展至 30 款游戏 / 34 枚成就徽章（新增「星镜狙击手」「琉璃匠师」「量子链爆师」「星河领航员」「星辉狂热者」「星穹典藏家」6 枚旗舰徽章）。
  - 900×1200 高光战报卡、30 款游戏全量自然语言/谐音别名与 `/game 切换`、以及「游戏管理台」30/30 配置面板全部同步；30 款游戏常驻 QQ 工具定义仅 **308 o200k tokens**。

### 实机修复

- **修复自定义冒险棋玩家踩中互动格时 Bot 误把任务当成自己触发并抢答的问题（`main.py`, `room_manager.py`, `tests/test_v5_integration.py`）**：
  - 玩家踩中互动格时改为在右侧聊天室发送清晰的系统任务分割线，不再自动触发 Bot 发言（与真心话大冒险保持一致，杜绝抢答且节省主模型 Token）；并在局面上下文中明确标注「轮到玩家执行，切勿替玩家代答」。

## 0.8.1 - 2026-12-04

### 双人代号交互防误导优化

- **猜词回合默认隐藏我方密钥角标（`web/games_v7.js`, `web/index.html`）**：
  - 将双人代号 `cdShowMyKey` 默认改为关闭，轮到玩家猜词时主词板保持干净无干扰，仅在轮到玩家给搭档出暗号时自动亮出我方密钥卡；玩家在猜词阶段如需对照自身密钥排除推理，可随时点击右上角「查看我方密钥」一键切换。
  - 将我方密钥角标文案由 `你键·特工` / `你键·杀手` 改为更直观的 `给对方猜` / `对方禁碰`，避免猜词回合误把给搭档准备的目标词当成本轮要点的答案。

## 0.8.0 - 2026-12-04

### 实机体验修复与全栈玩法升级（12 项实测打磨）

- **修复中国象棋我方刚走棋子在 Bot 思考期间消失的问题（`web/app.js`）**：
  - 根因是玩家落子提交后、Bot 思考期间轮询回传了已提交的人类落子局面（源格已为空），旧乐观渲染盲目将空源格覆写至目标格导致棋子短暂消失；现于 `pendingMove` 持久化 `piece` 与 `baseMoveCount`，仅在局面尚未步进时叠加乐观位置，并同步去重 `detectBoardTransitions` 避免重复滑子与音效；顺带修复切换游戏时关闭自定义冒险棋弹窗的 ID 笔误（`cbEditorDialog` → `customBoardDialog`）。
- **全 25 款游戏中文谐音与口语别名全覆盖（`main.py`）**：
  - 补齐 `珠玑秒算` → `mastermind` 及全部 25 款游戏常见谐音与口语简称（如 `毛冒险棋`、`diy棋盘`、`贪婪骰子`、`行动代号`、`协作扫雷`、`打boss`、`大话筛`、`俄罗斯轮盘`、`拆炸弹`、`心有灵犀`、`龟汤`、`翻转棋`、`21 点` 等），将 `_ROOM_CHAT_GAME_ALIASES` 自动同步至 `_game_type()` 并支持空白折叠，扩充切换前缀动词（`换到`/`转到`/`来个`/`开个`），彻底消除对话切换与命令识别漂移。
- **重构双人代号为原版双面非对称密钥卡（`codenames_duet.py`, `codenames_duet_ai.py`, `room_manager.py`, `web/games_v7.js`, `web/v7.css`）**：
  - 修复旧版单密钥卡在第二轮 `bot_guess` 暴露全部 8 名特工导致后续回合泄底的设计缺陷：改为真实 4×4 双面密钥卡（2 名共同特工 + 3 名仅玩家密钥特工 + 3 名仅 Bot 密钥特工 = 8 名唯一特工、每方各见 5 名；1 名玩家侧杀手 + 1 名 Bot 侧杀手；6 名纯路人），`bot_key_role` 在对局结束前绝对不向任何客户端下发。
  - 单侧猜中路人时仅标记 `missed_by_human` / `missed_by_bot` 而保持卡牌未翻开，彻底杜绝另一侧仍为特工的卡牌死锁；某侧 5 名特工找齐后自动跳过该侧回合；WebUI 新增双侧进度计数、可开关的角标密钥标记（与公开翻牌态清晰区分）及 Bot 逐步猜词演出。
- **海战棋船体一体化可视化与布阵预览（`battleship.py`, `web/games_v4.js`, `web/v4.css`, `web/index.html`）**：
  - 新增 `A–H`/`1–8` 坐标轴、跨格无缝桥接的船艏/船身/船艉连通舰体轮廓、四舰差异涂装与舰首长度标签（`航4`/`巡3`/`驱3`/`潜2`），相邻战舰之间保留清晰水道不再糊成色块；布阵阶段支持完整多格有效/冲突悬浮预览及右键/`R` 键快速旋转；终局后完整展示未击沉的敌方舰体布局（进行中严格隐藏）。
- **贪心骰子去鬼畜 3D 骰子重构 + 命运轮盘 / 贪心骰子分步 Bot 演出（`pig_dice.py`, `fate_roulette.py`, `room_manager.py`, `web/app.js`, `web/app.css`, `web/games_v5.js`, `web/v5.css`）**：
  - 将贪心骰子 3D 骰子拆解为三层解耦变换（静态倾角框 + 弹跳层 + 奇偶平滑旋转壳 + 统一双轴六面体与实心内挡板），根治动画打架、3/4 点矩阵翻转、轮询打断回弹与空心缝隙问题，并提供清爽 2D 精简/降动效模式；移除 `_pig_dice_bot_turn` 阻塞 HTTP 的 `sleep(0.7)` 并新增前端按 `history[].sequence` 驱动的分步播放队列（每步 ~860–980ms，回放期间锁定按钮防乱点）。
  - 命运轮盘为每次道具/开火事件附带单调 `seq` 与严格脱敏的 `state_after` 快照（绝不泄露 `_chamber` 与 `_bot_peek`），前端按序分两拍回放（道具聚焦/瞄准准星预告 → 弹巢旋转、实/空弹闪光、后坐力震动与伤害浮字）。
- **飞行棋高清航图桌面与动画全面重绘（`web/games_v5.js`, `web/v5.css`）**：
  - 重绘 720×720 高 DPI 航图 Canvas（雷达同心环、西北罗盘玫瑰、东南规则图例、停机坪起降垫、顺时针航向箭头、同色跳格星标、发光飞跃捷径航线与金色终点台），升级为随航向旋转的矢量战机棋子与叠机徽标（`×2`）、悬浮落点虚线弧预览，以及步进抛物线跳格动画与 Bot 分步回放。
- **自定义冒险棋回合阶段状态机与互动格暂停锁（`custom_board.py`, `room_manager.py`, `server.py`, `main.py`, `web/games_v5.js`, `web/v5.css`, `web/index.html`）**：
  - 彻底解决单次掷骰瞬间连带 Bot 走完并允许连点跳过所有互动格的问题：新增服务端权威 `turn_phase` 状态机（`human_roll` → `human_tile_event` → `bot_roll` → `bot_tile_event` → `finished`），每次请求仅执行单方单次掷骰；踩中互动格即弹出 `#cbEventCard` 锁定继续掷骰，记录玩家/搭档聊天回应，Bot 回合延迟节拍推进并严格等待 Bot 完成互动回应后解锁（含 `skip_event` 兜底与 `event_id` 并发防串扰）。
- **真心话大冒险回复门禁校验（`truth_or_dare.py`, `room_manager.py`, `main.py`, `web/games_v5.js`, `web/v5.css`, `web/index.html`）**：
  - 新增 `prompt_id`、`human_replied`、`bot_replied`、`awaiting_bot_reply`、`bot_reply_error`、`can_complete` 与 `complete_block_reason`：轮到玩家时必须先在右侧聊天室发出回应才可点击「完成打卡」；轮到 Bot 时必须等待 Bot 回应至少一次（无论接招或按人设婉拒）才解锁打卡；「换一题」与「跳过」始终可用，换题递增 `prompt_id` 自动丢弃过期异步回复，Bot 回应超时/失败自动释放等待态并提示可催聊或跳过。
- **秘境共斗战斗演出与羁绊必杀修复（`boss_raid.py`, `room_manager.py`, `main.py`, `web/games_v7.js`, `web/v7.css`, `web/index.html`）**：
  - 修复 `room_manager.py` 与 `main.py` 错读 `bot_turn` 而非 `bot_action` 导致「羁绊必杀发动」系统播报与人格点评从未触发的 Bug；引擎新增单调 `event_seq`、保留格挡重置前瞬态的 `last_turn_events` 分拍演出流、零副作用实时 `bot_preview` 与 `intent_detail` 伤害预估，前端配套动态战术引导条、卡牌目标标识、黄金羁绊必杀演出与浮字/震屏/盾击特效。
- **协力扫雷升级为真实双角色非对称协作（`coop_minesweeper.py`, `room_manager.py`, `web/games_v7.js`, `web/v7.css`, `web/index.html`）**：
  - 升级为**玩家（前线工兵）× Bot（后方声呐侦察员）**双角色协作：新增信号干扰格（`jammed` 翻开显示 `?` 需声呐解码）、Bot 专属 `sonar_scan`（消耗声呐充能扫描 3×3 区域返回总雷数并解码干扰格、0 雷自动清扫且将 3×3 方程注入 Bot 逻辑求解器，零地雷坐标泄露）、房间默认开启 `auto_assist=True` 主动协同扫雷/标旗，以及 0–100 **双人共振槽**（满值回复声呐与护盾）；前端配备三模式切换（翻开/标旗/声呐扫描）、青色 3×3 声呐覆盖层与共振进度条。
- **海龟汤 `DecisionClient` 裁判链路加固（`main.py`）**：
  - 在 `DecisionClient` 启用时，对 `bot_host` 对话区未带问号/关键词的陈述句推理（如「我觉得老板是盲人」）零主 LLM Token 精准路由至海龟汤裁判；问答裁判新增防提示词注入边界、明确 `partial` 覆盖「既是又不是」，并过滤 `no`/`irrelevant` 下的误触关键事实；终局推理裁判补入 `discovered_facts` 上下文、关键事实覆盖率门禁与矛盾结果自动回退主模型；右侧回复改用温暖零泄底零 Token 伴游语（保留左侧 Q&A 严格 `是/否/无关/部分正确` 标签），并用 `commentary_cooldown` 节流重复气泡，返回 `judge_backend` 便于观测。

### 验证

- `run_checks.ps1` 全量 **449** 项单元测试与集成测试 100% 通过，`ruff` 与全部 6 个 JS 文件 `node --check` 零告警；严格 CSP 审计零违规（零内联脚本/样式/事件处理器/外链，零 `.style.` 注入）；QQ 常驻工具 Schema 保持 **303 o200k tokens**，7 类决策模型卸载主 LLM 消耗维持 **0 tokens**；完成覆盖全部 12 项升级的 **14/14** 无头 Chrome 实机端到端交互与双端视觉验收（桌面 `1440×900` + 移动 `390×844` + 精简模式，零控制台/网络/CSP 报错与零水平溢出）。

## 0.7.2 - 2026-12-03

### 修复与增强

- **修复 Pikafish 象棋引擎自动安装适配 2026+ 官方通用发行包（`pikafish.py`）**：
  - 上游 `official-pikafish/Pikafish`（如 `Pikafish-2026-09-06`）已将压缩包目录结构由旧版子目录指令集命名（`Linux/pikafish-avx2`、`Windows/pikafish-avx2.exe`、`MacOS/pikafish-apple-silicon`）迁移至根目录通用二进制命名（`Pikafish-Linux-x86-64-universal`、`Pikafish-Windows-x86-64-universal.exe`、`Pikafish-MacOS-universal`）。
  - 重构为三层压缩包感知解析（`_archive_binary_candidates` / `_select_archive_members` / `_extract_managed_files`）：优先匹配 2026+ 通用二进制（覆盖 Windows x86_64、Linux x86_64、Linux arm64 及 macOS Apple Silicon / Intel），无缝向下兼容旧版子目录发布包（Linux 按 CPU `avx2` 标志区分 `avx2` / `sse41-popcnt`），并支持嵌套目录、大小写变体、改名单一 `.nnue` 文件与许可证文档的弹性识别，严格拦截路径穿越、绝对路径、符号链接越界及跨系统/Android 误匹配。
  - 更新 `_platform_label()` 为清晰通用标识（如 `Windows x86_64 (universal)`、`Linux x86_64 (universal)`、`macOS universal`），在 `install.json` 中记录选中的 `member` 与 `nnue_member`；将大文件下载超时放宽至 `total=600s`（`sock_connect=30s`、`sock_read=60s`）以适配 53+ MB 发行包在较慢网络下的下载。
- **加固游戏管理台引擎安装交互与错误诊断（`pages/游戏管理台/manager.js`, `manager.css`）**：
  - 新增 `isInstallingEngine` / `isInstallingCloudflared` 轮询保护锁，防止 2.5 秒状态轮询在 53 MB 下载中途提前解锁安装按钮；安装中持续展示金色进度提示与「安装中」徽标。
  - 为 `.engine-detail.is-error` / `.is-busy` 支持多行完整换行展示与 5.5 秒错误提示条，避免长错误或代理诊断信息被单行截断；为平台标签补充溢出截断与悬浮完整提示，兼顾 820px 嵌入视图与 390px 移动端布局。

### 验证

- `tests/test_xiangqi.py` 新增 4 组覆盖通用包/旧版包/嵌套目录/安全拦截与真实 `py7zr` 全流程安装的回归测试，全量单元测试增至 **440** 项全部通过，`ruff` 与全部 6 个 JS 文件 `node --check` 零告警；使用真实 53.6 MB `Pikafish.2026-09-06.7z` 端到端实测通过（成功启动 UCI、44 步开局合法着法与走棋正常），管理台桌面/嵌入/移动端无头 Chrome 实测零报错。

## 0.7.1 - 2026-12-03

### 修复与增强

- **WebUI 零刷新实时切换游戏（全 25 款游戏跨阶段无缝切换）**：
  - 在 `web/app.js` 的 `setRoom()` 内统一引入 `onGameTypeChanged()` 生命周期钩子，并在 `web/games_v7.js` 同步清理上一款游戏的协作舞台、轮询与瞬时 UI 状态：无论游戏切换源自 WebUI 对话、QQ 自然语言、`/game 切换` 还是游戏管理台，已打开的桌面端与移动端页面都会**零 F5 刷新**即时完成切换——自动关闭上一局战报卡弹窗、隐藏复盘条、刷新选子按钮（如五子棋 `我先手/Bot 先手` → 中国象棋 `我执红/我执黑`）、切换棋盘几何比例（如 1:1 → 9:10）与空白棋盘渲染，并弹出轻量提示「已切换为 xxx」，点击「开始新一局」即可直接落子开局。
- **QQ 自然语言原地切换游戏 & 0-Token `/game 切换` 命令**：
  - 在已有房间的 QQ 会话中通过自然语言提出更换游戏（如「换成中国象棋」）时，`game_companion_create_room` 直接在原房间原地切换游戏，保留房间链接、玩家身份、访客序号与各游戏独立统计；严格校验玩家/管理员权限防止群聊旁观者劫持房间；对局进行中需明确「放弃」确认后方可切换，引擎缺失（如未安装 Pikafish）时返回明确错误指引而非静默停留在旧游戏。
  - 新增 0-Token 确定性 QQ 命令 `/game 切换 <游戏> [放弃]`（别名 `换`、`switch`），一键原地切换当前会话房间游戏。
- **Web 对话区 25 款全游戏目标感知切换解析器与 `DecisionClient` 兜底**：
  - 全面覆盖全部 **25 款**游戏的中英文别名与自然口语表达（如「换成中国象棋」「想玩烟花协奏」「五子棋玩完了，换成中国象棋」「不想玩五子棋了，换成中国象棋」「中国象棋来一局」等），支持子句级否定/讨论防误触（如「不想玩五子棋」「怎么玩中国象棋」保持正常聊天）、精确排除非内置游戏（「国际象棋」「国象」且不误伤「中国象棋」）及多游戏自纠偏优先。
  - 针对闲置/终局房间中不含显式切换动词的简短建议（如「要不中国象棋？」），接入 0 主 LLM Token 的 `DecisionClient` 兜底识别，识别成功后回复明确开局引导。

### 验证

- 新增 `tests/test_switch_game_fixes.py` 回归套件，全量单元测试增至 **436** 项全部通过，`ruff` 与全部 6 个 JS 文件 `node --check` 零告警；QQ 常驻工具 Schema 保持 **303 o200k tokens**（828 chars）；桌面端（`1440×900`）与移动端（`390×844`）4 组真实无头 Chrome 端到端实时切换实测零报错。

## 0.7.0 - 2026-12-03

### 新增

- **「双人协作专篇」六款纯 1v1 合作伴游游戏（总游戏数扩展至 25 款）**：
  - **烟花协奏（`hanabi`）**：零常规 LLM Token 信息不对称双人合作卡牌——5 色宝石烟花（翡翠/琥珀/绯红/星蓝/紫晶）1–5 依次燃放、8 枚线索币与 3 根引信；玩家仅可见搭档手牌、自己手牌仅显示已获提示与排除信息；内置零作弊逻辑推理搭档 AI 与全中文化色名提示。
  - **双人拆弹（`bomb_defusal`）**：不对称 1v1 拆弹协作（致敬 KTANE）——玩家操作实景炸弹面板（导线切割、4 符文键盘、无线电调频、信号灯四位拨码），点击「向搭档汇报此模块」后，Bot 查阅 100% 数学核验的确定性拆弹手册原文播报（绝不胡编误导，主模型不可用时亦零 Token 即时精准播报）；支持 `bomb_defusal.time_limit_seconds`（默认 300 秒，范围 120–600）与被动倒计时自动结算。
  - **秘境共斗（`boss_raid`）**：零常规 LLM Token 1v1 合作 Roguelike 战术卡牌，双人并肩攻克 3 层首领（迷雾傀儡 → 曜石巨像 → 星穹古龙），覆盖攻击/连击/破甲/护盾/护愈/蓄力全牌型与 0–100% **双人羁绊能量**合击必杀。
  - **协力扫雷（`coop_minesweeper`）**：零常规 LLM Token 1v1 合作逻辑扫雷，支持共享 3 面护盾、移动端翻开/标旗双模式与右键标旗、数字格双击展开，以及零作弊约束求解 Bot 协防（手动呼唤 + 自动协防开关，绝不猜雷浪费护盾）。
  - **双人代号（`codenames_duet`）**：1v1 词海默契合作猜词（4×4 中文词库共 216 词），交替出暗号与猜词在限定回合内找齐全部 8 名绿色特工、避开黑牌杀手；Bot 猜词环节无缝接入 `DecisionClient` 决策模型卸载（0 主 LLM 猜词 Token，且绝不传入底牌身份表），自动回退主模型或零 LLM 语义推断；新增 `codenames_duet.max_turns`（默认 9，范围 6–15）。
  - **心灵感应（`the_mind`）**：零常规 LLM Token 纯默契非言语数字同步出牌——双方各持升序暗牌（1–100），严禁报具体数字，通过 6 枚直觉信号（很小/偏小/居中/偏大/等等我/你先出）与同频飞镖共闯全部层级；新增 `the_mind.max_level`（默认 6，范围 4–10）。
- **全平台 25 款游戏与 28 枚成就联动升级**：
  - **决策模型卸载扩展至 7 类判定**：新增 `codenames_duet_bot_guess` 卸载（194 → 0 o200k tokens），7 类结构化判定主模型消耗总计从 **2,612 → 0 o200k tokens（降幅 100%）**。
  - **一键高光战报卡 PNG（25/25 全覆盖）与 28 枚成就徽章墙**：为全部 6 款双人协作游戏定制 900×1200 双主题协作战报微缩图与真实 Bot 名称伴侣栏；新增 6 枚协作专属徽章（`hanabi_maestro` 烟花协奏家、`bomb_squad` 拆弹专家、`dragon_slayer` 圣殿共斗者、`mine_sweepers` 排雷搭档、`duet_agents` 双人代号、`telepathic_sync` 百步同频），合作胜利自动计入战绩并解锁徽章。
  - **25 款游戏管理台升级**：新增 6 款协作游戏独立图标、房间列表零隐私进度卡，以及「游戏配置」页第 6 分类筛选「双人协作 (6)」（桌面单行与移动端 2×3 对称网格零溢出）。

### 优化、安全与验证

- **25 款游戏下 QQ 常驻工具 Schema 反而更精简**：`game_companion_create_room` 工具 Schema 扩展至 25 款游戏后仅 **291 o200k tokens**（810 chars，较 v0.2.9 基线节省 **63.2%**）。
- **严格不对称隐私与 CSP 边界**：烟花协奏玩家暗牌与观众遮罩、双人拆弹未拆除解算结果、协力扫雷未翻开地雷、双人代号分回合底牌与观众隔离、心灵感应 Bot 暗牌均在服务端与实时状态注入层严格隔离；静态资源模块化新增 `web/games_v7.js` 与 `web/v7.css`（支持 `ETag`/`304`），严守 `CSP script-src 'self'; style-src 'self'`，零外链与零内联样式注入。
- **全面自动化与全栈实机 QA 验证**：单元测试增至 **430** 项全部通过，`ruff` 零告警，全部 6 个 JS 文件 `node --check` 通过；覆盖全部 6 款协作游戏（深色/浅色/精简/移动端）、战报卡、25 游戏/28 徽章档案与 25 游戏管理台的 16 项实机浏览器视图与 14/14 隐私/API 实测零报错。

## 0.6.0 - 2026-12-03

### 新增

- **决策模型原生与直连支持（Jev & `gemini-decision-1`，大幅削减主 LLM Token 消耗）**：
  - 新增通用三模式 `decision_client.py`（零新增第三方依赖），同时支持 **AstrBot 4.29+ 原生 `context.decision`（`DecisionService`）**、**直连 Gemini Decisions API（`gemini-decision-1`）** 与 **直连 Jev / System One API（`jev-latest`）**；新增 `decision.*` 插件配置组（默认 `enabled=true`、`adapter="auto"`），未配置决策提供商或遇到超时/错误/低置信度时 100% 无感自动回退主大语言模型，且严格屏蔽 `api_key` 防止泄露至房间快照、管理台或日志。
  - 将全部 **6 类**封闭集合结构化判定卸载至决策模型（单轮全链路实测主 LLM 消耗从 **2,418 → 0 o200k tokens，降幅 100%**）：
    1. 海龟汤是非问答裁判（`_judge_turtle_question`：单次多头批量判定 `is_compound` + `verdict` + 未揭晓 `kf_<i>` 关键事实）
    2. 海龟汤完整推理裁判（`_judge_turtle_answer`：`solved` 阈值 `>=0.70` + `kf_<i>` 覆盖率）
    3. 海龟汤出题独立自洽与安全校验（`_validate_turtle_puzzle`：`valid` + `safe`）
    4. 海龟汤对话意图分类（`_refine_turtle_chat_action`：`question`/`guess`/`hint`/`give_up`/`chat`）
    5. 20 问裁判（`_judge_twenty_questions_ask`：单次批量判定 `solved` + `verdict` + 5 档热度评分 `0..100` 且严格防泄底）
    6. 难度选择（`_choose_difficulty`）与悔棋/再来一局二元决策门（`_decide_ui_undo`、`_decide_rematch`）
- **实时连接健康与延迟指示器（Player WebUI & 游戏管理台双端统一）**：
  - 玩家端顶栏 `#connPill` 与管理台顶栏 `#latencyPill` 均复用现有轮询实时测算精确 RTT 与近 5 次滚动均值（零额外 VPS 负载），采用统一四级色标（`<150ms` 翠绿通畅 / `150–449ms` 琥珀一般 / `>=450ms` 绯红较慢 / 断线重连），桌面端/移动端/精简模式零溢出；点击徽标立即探测 `GET /health`（已升级返回 `{"status":"ok","ok":true,"ts":...}` + `Cache-Control: no-store`）并弹出诊断提示。

### 修复

- **修复海龟汤终局「结案揭晓 · 完整汤底」底部截断无法阅读的问题**：终局自动为 `.soup-stage` 启用 `.is-revealed` 顺滑滚动与合理高度分配，并自动滚动定位至完整汤底区域，确保长篇 230+ 字多行汤底与全部 5 条关键事实在 `1440×900`、`1280×720` 与 `390×844` 移动端 100% 完整可读。
- **修复海龟汤/20 问通过右侧聊天放弃时重复弹出两条 Bot 气泡的问题**：移除冗余的机械提示「好，这一题就先揭晓到这里。」，右侧聊天区仅呈现一条自然温暖的人格化终局回应。
- **全面验证**：新增 `tests/test_decision_client.py` 与 `tests/test_decision_integration.py`，单元测试增至 **383** 项全部通过，`ruff` 与全部 5 个 JS 文件 `node --check` 零告警，7 项实机浏览器视图与严格 CSP 审计零问题。

## 0.5.1 - 2026-12-02

### 修复与体验优化

- **20 问（`twenty_questions`）左侧游乐区与右侧伴游聊天彻底解耦 + 防套词防作弊**：
  - 修复右侧聊天区（`POST /api/room/{token}/chat`）会拦截玩家普通闲聊/规则询问并意外消耗 20 问提问次数或触发判定的问题；右侧聊天在「Bot 想词」与「玩家想词」两种模式下现保持纯粹伴游聊天，绝不消耗提问次数，也不写入左侧问答记录。
  - 修复左侧操作区（`/twenty_questions/ask`、`/hint`、`/verdict` 及切换模式）将每轮问答与冷冰冰裁判回复镜像刷屏至右侧聊天流、以及猜中时出现「干巴巴裁判语 + 人格庆祝」两条重复 Bot 气泡的问题；问答与提示完整保留在左侧记录区，仅在开局/猜中/揭晓等重要节点触发一条自然人格化回复。
  - 强化防作弊链路：未终局时实时聊天状态严格省略谜底、别名与未公开提示，并在聊天规则中明确引导 Bot 温和讲解规则、自然陪聊，但俏皮拒绝聊天区套答案、要额外提示或免费试探是非并引导回左侧正式提问。
- **真实 Bot / 人格名称展示（替换硬编码「Bot 伴侣」）**：
  - 新增四级真实 Bot 名称解析（`private_companion` 角色名 → 当前会话非默认/非 UUID 的 AstrBot 人格名 → AstrBot 配置/平台 Bot 昵称 → 兜底 `Bot`），通过 `room.bot_name` 与 Bot 消息 `sender_name` 下发给前端。
  - 玩家端 WebUI 右侧聊天标题、Bot 气泡发送者标签、输入框占位提示（20 问明确提示“正式猜词请用左侧”）、20 问/真心话大冒险舞台文案及终局战报卡评语抬头全面替换为真实 Bot 名称，彻底消除硬编码「Bot 伴侣」。
- **全面验证**：新增 `tests/test_playtest_fixes.py`，单元测试增至 **373** 项全部通过，`ruff` 与全部 5 个 JS 文件 `node --check` 零告警，并完成端到端实机浏览器验证。

## 0.5.0 - 2026-12-02

### 新增

- **六款热门 1v1 派对与自由创作游戏（总游戏数扩展至 19 款）**：
  - **命运轮盘（`fate_roulette`）**：零常规 LLM Token 1v1 概率博弈与战术道具对决（`透视镜`/`退膛器`/`定身锁`/`过载`/`急救晶`），支持空弹射自己连动、8 槽金属旋转弹巢、私密透视密报与过载/重击触发人格回应；新增 `fate_roulette.starting_hp`（默认 4，范围 3–6）配置。
  - **经典飞行棋（`ludo`）**：零常规 LLM Token 高清 720×720 Canvas 11×11 完美对称十字停机坪，支持掷 6 起飞连掷、三连 6 回合跳过、40 格同色跳跃、飞跃捷径（`14→26`/`34→6`）、撞机返航与终点回弹，配备可点击发光棋子与快捷选机按钮；新增 `ludo.planes_per_side`（默认 2，范围 2–4）配置。
  - **骗子酒馆（`liars_bar`）**：零常规 LLM Token 1v1 暗牌心理博弈（20 张牌含 2 张万能 Joker），每轮随机 `Q`/`K`/`A` 目标牌、支持暗出 1–3 张、喊骗子翻牌亮出真伪与 6 槽命运转轮结算，搭载零作弊超几何概率计牌 Bot。
  - **抽鬼牌（`old_maid`）**：零常规 LLM Token 1v1 扇形暗抽消对（10 对 + 1 张炫彩鬼牌 `👻`），支持点击抽取 Bot 暗牌、洗牌打乱与内置俏皮台词，Bot 零偷看公平随机抽牌。
  - **自定义冒险棋（`custom_board`）+ 「自定义棋盘工坊」DIY 编辑器**：16–40 格可自定义 1v1 互动路线棋，内置「温馨日常模板」与「纯空白模板」；支持逐格编辑标题、文案与效果（前进/后退/再掷/停步/伴侣互动）、踩中互动格触发 Bot 人格暖心回应、**JSON 一键导出/导入**（文件或粘贴），以及已绑定 QQ 本地持久化模板库（`GET/POST custom_board/templates`）。
  - **真心话大冒险（`truth_or_dare`）+ 「自定义卡组编辑器」**：内置三档温馨健康题库——**轻松破冰（`chill`）/ 趣味脑洞（`fun`）/ 轻甜心动（`sweet`）**（共 144 道无重复题目，100% 严格健康友好），支持掷骰抽签或直接指定我/Bot、3D 翻卡舞台、换题/跳过/打卡，轮到 Bot 时即时生成人格化真实回答；另设**纯自定义（`custom`）**档位与本地卡组编辑器，支持自由增删题目、**JSON 导出/导入**与已绑定 QQ 本地持久化（`GET/POST truth_or_dare/decks`）；新增 `truth_or_dare.default_tier`（默认 `chill`）配置。
- **19 款游戏全平台联动升级**：
  - **一键高光战报卡 PNG**：补齐全部 6 款新游戏专属 900×1200 双主题战报卡（支持 `#ludoCanvas` 实时截图与定制桌面微缩图，全 19/19 游戏覆盖）。
  - **个人战绩档案与 22 枚成就徽章**：新增 6 枚专属成就徽章（`roulette_nerve`、`ludo_ace`、`bluff_master`、`ghost_dodger`、`board_architect`、`truth_heart`），WebUI 战绩弹窗与 QQ `/game 战绩` 同步支持全部 19 款游戏与 22 枚徽章。
  - **19 款游戏管理台升级**：新增 6 款游戏图标、房间列表切换与零隐私泄露运行态进度卡，「游戏配置」页新增第 5 分类筛选「派对自定义 (6)」并保持跨分类未保存编辑状态。

### 优化、安全与修复

- **修复成就解锁弹窗与终局复盘条重叠**：将 `#achievementBanner` 调整至顶栏下方右上角（桌面 `top: 84px; right: 20px`，移动端 `top: 122px`），与底部棋类复盘条零遮挡。
- **严格隐私、权限与内容安全边界**：
  - 命运轮盘弹仓排列与对手透视结果、骗子酒馆对手手牌与致命弹仓、抽鬼牌 Bot 手牌与鬼牌槽位均在服务端严格隔离，观众快照与管理台快照零泄露。
  - 自定义棋盘模板与真心话自定义卡组写盘接口严格要求已绑定 QQ（匿名访客 `POST` 返回 `403`，`GET` 返回空列表）；自定义文本与 JSON 导入经过严格白名单校验、控制字符清洗与长度/数量上限防护；内置题库 100% 健康温馨。
  - 静态资源新增模块化 `web/games_v5.js` 与 `web/v5.css`（支持 `ETag`/`304` 协商缓存），严守 `CSP script-src 'self'; style-src 'self'; img-src 'self' data: blob:`。
- **19 款游戏依然保持极低常驻 Token**：QQ 常驻建房工具 Schema（`game_companion_create_room`）扩展至 19 款游戏仅 **320 o200k tokens**（较 v0.2.9 基线仍节省 **59.5%**）；六款新游戏核心玩法均为零常规 LLM Token。
- **全面自动化与实机 QA 验证**：单元测试增至 **371** 项全部通过，`ruff` 零告警，全部 5 个 JS 文件 `node --check` 通过；覆盖全部 6 款新游戏、双 DIY 弹窗、战报卡、22 徽章档案、复盘条无遮挡、移动端、精简模式与 19 游戏管理台的 **21** 张实机浏览器截图与端到端交互零报错。

## 0.4.0 - 2026-12-02

### 新增

- **五款专为私聊 1v1 打造的全新游戏（总游戏数扩展至 13 款）**：
  - **大话骰（`liars_dice`）**：零常规 LLM Token 1v1 摇骰心理博弈，支持 1 点万能/叫 1 自动转斋局、概率推理 + 战术虚张声势三档 Bot、丝绒骰桌开盅揭晓与匹配/万能点数高亮；新增 `liars_dice.starting_dice`（默认 5）与 `liars_dice.ones_wild`（默认开启）配置。
  - **海战棋（`battleship`）**：零常规 LLM Token 8×8 翡翠声呐双雷达海战（4 艘战舰共 12 格），支持手动/随机布阵、旋转摆放、水花/爆焰/沉船冲击波反馈，以及棋盘奇偶 + 剩余舰船概率热力图三档追击 Bot。
  - **四子棋（`connect4`）**：零常规 LLM Token 6×7 竖直琉璃柜重力落子，搭载 49-bit 位棋盘 Negamax + Alpha-Beta + 置换表（困难深度 6 仅 14–30ms）、真实重力弹性下落物理动效（精简模式瞬落）、四连金光连线、悔棋与终局复盘。
  - **珠玑妙算（`mastermind`）**：零常规 LLM Token 6 色 4 孔逻辑破译（色盲友好 6 种独立几何符号宝石），支持「破译模式」与「1v1 双人互破竞速」双玩法及 Knuth Minimax 候选消除求解 Bot。
  - **20 问 · 默契猜心（`twenty_questions`）**：轻量暖心 1v1 猜词游戏，内置 **72 道** 精选中文题库实现 **0 LLM Token** 开局与渐进提示、精确答案/别称免模型直通快路径（0 Token）、默契热度温度计（0–100%）与已确认/已排除特征标签墙，并在「玩家想词」模式下提供一键五选判定条（`是 / 否 / 很接近 / 无关 / 猜中啦！`），新增 `twenty_questions.max_questions`（默认 20）与 `twenty_questions.max_hints`（默认 3）配置。
- **一键高光战报卡（Shareable Match Card PNG）**：全 13 款游戏终局支持 100% 客户端离屏 Canvas 生成 900×1200 双主题高光战报卡（含终局盘面微缩渲染、鎏金胜负徽章、对局统计与 Bot 收官语录），支持一键保存 PNG 与复制图片。
- **棋类终局一键复盘条（Endgame Replay Scrubber）**：五子棋、中国象棋、黑白棋、井字棋、四子棋终局新增逐步复盘控制条（首步/上一步/自动回放/下一步/末步与进度滑块），对局中保持 `move_history: []` 零额外轮询带宽开销。
- **个人战绩档案与 16 枚成就徽章墙**：新增 `stats_store.py` 原子持久化已绑定 QQ 玩家胜率、连胜、13 款游戏细分战绩与 16 枚分级徽章（铜/银/金/神话），支持 WebUI 顶栏「战绩」弹窗（`GET /api/room/{token}/profile`）、终局成就解锁浮层提示以及 QQ 命令 `/game 战绩`（别名 `我的战绩`、`成就`、`stats`）。
- **13 款游戏管理台升级**：新增 5 款游戏图标/切换项/零隐私泄露运行态进度卡，以及「游戏配置」页分类筛选栏（全部 13 / 棋类对战 5 / 博弈策略 4 / 推理互动 4）与实时搜索（切换分类完整保留未保存修改状态）。

### 优化与安全

- **13 款游戏下依然保持极致低 Token 消耗**：QQ 对话常驻工具 Schema（`game_companion_create_room`）扩展至 13 款游戏仅增 18–19 tokens（总计 **300 o200k tokens**，较 v0.2.9 基线仍节省 **62.1%**）；20 问单次裁判仅约 350 tokens、玩家想词反问仅约 266 tokens 且跳过一切冗余意图分类调用。
- **严格隐私与 CSP 安全边界**：大话骰暗骰、海战棋未击中舰船、珠玑妙算隐藏密码、20 问隐藏谜底（含 LLM 回复防泄底脱敏过滤）严格隔离不泄露；匿名访客访问 `/profile` 始终返回 `{bound: false, profile: null}` 且不写入战绩存储；静态资源模块化新增 `games_v4.js`、`features_v4.js`、`v4.css`（支持 `ETag`/`304` 协商缓存），`CSP` 保持严格 `script-src 'self'; style-src 'self'; img-src 'self' data: blob:`。
- **全面自动化与实机 QA 验证**：单元测试增至 **316** 项全部通过，`ruff` 零告警，全部 4 个前端 JS 文件 `node --check` 通过，覆盖桌面深色/浅色/精简模式、管理台窄屏与移动端 21 项实机浏览器视图与 7 项完整交互流程零报错。

## 0.3.0 - 2026-12-02

### 新增

- **全新统一视觉体系（星夜琉璃 / 晴岚玉瓷）**：玩家端 WebUI 与 AstrBot 游戏管理台全面重构，默认深色“星夜琉璃”并支持一键平滑淡入切换至浅色“晴岚玉瓷”（跨标签页同步），零外链 CDN、严格符合 `CSP style-src 'self'` 安全策略。
- **八款游戏视觉与动效升级**：
  - 获胜与里程碑庆祝特效（非阻塞全屏星尘彩带 Canvas 与浮层横幅，终局胜/平/负分层反馈）。
  - 二十一点真实 CSS 3D 扑克翻牌（庄家暗牌 `rotateY` 翻开与扫光动效）；贪心骰子真实 6 面 3D 立体骰盅（多轴翻滚、精准落面、爆掉冲击波与存分金光）。
  - 中国象棋吃子红金冲击波与确定性 10×9 盘面将军检测，支持朱砂印章动效（`將軍` / `絕殺`）与帅/将警示光环。
  - 五子棋木纹棋盘与五连金光、黑白棋 3D 翻子波浪与双方子数平衡条、井字棋霓虹描边、海龟汤侦探档案进度条、你画我猜全工具条与 900px 桌面首屏内“让 Bot 猜”主按钮。
  - 顶栏集成纯 Web Audio 触感音效开关、一键复制房间号与 QQ 绑定命令、桌面/手机响应式布局。
- **游戏管理台重构**：KPI 指标卡、可折叠“通道与引擎”抽屉（Grid 丝滑手风琴）、响应式玻璃拟态房间卡片、状态筛选与实时搜索、一键安排/解绑/踢出访客弹窗与无闪烁增量 Diff 刷新。
- **精简模式（Lite Mode / 低配设备与 VPS 友好）**：新增 `server.lite_ui_mode` 配置项（默认关闭），通过 `room.lite_ui_default` 下发默认值；玩家端与管理台顶栏均提供“精简模式 / 华丽模式”切换（自动适配 `prefers-reduced-motion: reduce`），精简模式下关闭毛玻璃模糊、背景光晕、3D/粒子动效并保持零空闲 `requestAnimationFrame` 循环。

### 优化

- **全链路 LLM Token 深度优化（各路径降幅 20%–100%）**：
  - 注销已废弃的 `game_companion_control_room` 与 `game_companion_turtle_soup` 占位工具并精简 `game_companion_create_room` Schema（移除未使用的 `confirm_abandon` 参数），每轮 QQ 普通对话常驻工具 Schema 降低约 **64.5%**。
  - 海龟汤问答裁判剥离无关的 `hints`/`theme`/`trick`/`content_level` 字段，改用 0 基编号关键事实与紧凑文本记录（保留最近窗口与早期肯定锚点），单次提问裁判 Token 降低约 **47.4%**；玩家出题模式始终置顶开局汤面，避免长对局遗忘前提。
  - 海龟汤意图分类新增确定性快路径：明确前缀回答（如“我猜答案：…”）与玩家出题简短裁决（“是/否/无关”等）直接跳过额外模型往返（**-100%**）；模糊提问分类 Prompt 同步精简约 **50%**。
  - WebUI 房间聊天去除刚追加的当前用户消息重复项、过滤跨游戏旧消息、按游戏类型按需注入规则，总 Token 降低约 **48.1%**；事件评论分层控制记忆预算（开局/终局/再来一局精简约 **59%**，提示引子等轻量节点跳过重记忆检索降低约 **94.8%**）。
  - 你画我猜视觉 Prompt 精简约 **62%**，并在后台线程（`asyncio.to_thread`）将超尺寸/PNG 画布无阻塞下采样为 `≤384×384` 白底 WebP（像素面积减少 **43.8%**，内置解压炸弹像素上限防护）。
  - 私聊 QQ 只读游戏事实去重活动房与最近结果重复比分（降低约 **42.7%**），补齐二十一点只读事实并定期清理过期内存条目。
- **VPS 带宽与静态缓存优化**：房间静态资源（`index.html`、`app.css`、`app.js`、`lucide.min.js`）启用基于 `mtime_ns + size` 的轻量 `ETag` 与 `If-None-Match` -> `304 Not Modified` 协商缓存（`Cache-Control: no-cache`），API 响应保持 `no-store`。

### 修复

- 修复黑白棋终局与贪心骰子高分获胜时同时触发中局节点评论与终局评论导致双倍模型调用和重复 Bot 发言的问题。
- 修复海龟汤意图分类器返回 `"chat"` 时将观众普通闲聊误拒并把玩家闲聊误标为 `control` 消息类型的问题。
- 修复贪心骰子开局与再来一局系统消息硬编码“目标 50 分”未读取自定义目标分数的问题。
- 修复二十一点结算后实时状态仍显示“暗牌未公开”、建房链接说明误提示选执棋方，以及悔棋/再来一局 JSON 解析遇到花括号时失效的问题。
- 修复 Windows 下 Pikafish 进程控制台弹窗问题（添加 `CREATE_NO_WINDOW`）以及 `test_pikafish_fake_uci_process` 在 Windows 的兼容性与 `test_othello_move_endpoint_returns_flips_and_next_legal_moves` 的随机偶发失败；单元测试增至 **238** 项并全部通过。

## 0.2.9 - 2026-10-25

### 新增

- 新增黑白棋（奥赛罗），支持标准 8×8 落子、合法位置提示、夹子翻子、无合法步自动跳过与终局计子。
- 玩家可选择执黑、执白或随机；黑方先行，Bot 根据人格使用简单、普通或困难棋力。
- WebUI、自然语言游戏切换、AstrBot 游戏管理台和 QQ 游戏菜单均已接入黑白棋；新增独立启用开关、房间比分和对局记忆摘要。

## 0.2.8 - 2026-08-21

### 修复

- 兼容 AstrBot 4.27.3 的插件配置 schema，将日志等级配置改为受支持的 `string` 类型，修复插件安装时因 `select` 类型不受支持而加载失败的问题。

## 0.2.7 - 2026-08-20

### 修复与改进

- 支持配置 FRP、ngrok、Tailscale Funnel 或反向代理提供的外部访问地址，不再强制依赖 Cloudflare。
- 修复 `0.0.0.0` 监听时移动端链接错误指向 `127.0.0.1` 的问题，并支持配置局域网访问地址。
- 支持手动指定 `cloudflared` 路径，游戏管理台可通过代理下载官方二进制到插件数据目录。
- 增加移动端访问状态、隧道路径、来源和健康检查日志；插件日志等级默认跟随 AstrBot 全局设置。

## 0.2.6 - 2026-08-15

### 修复

- Cloudflare Quick Tunnel 现在会在公网健康检查连续通过后才签发游戏房间链接，避免手机立即打开尚未完成 DNS 生效的临时域名。
- 活动房间使用的临时域名连续失联时会被标记为不可用并自动重建，不再因 `cloudflared` 子进程仍存活而长期复用失效链接。
- Quick Tunnel 子进程在 Windows 下改为无窗口启动；通道测试不再依赖仅适用于 Unix 的 shell 脚本。

## 0.2.5 - 2026-08-13

### 新增

- 新增二十一点：Bot 担任庄家，用户作为闲家比点数；支持要牌、停牌和投降，庄家按规则补牌后统一结算。
- 默认仅 1 名玩家与 Bot 单独对局；管理台可把最大玩家席调整为 2-6 人，多人时每位玩家各持一手牌按席位轮流操作。
- 牌堆每局使用六副牌重新洗牌，支持 A 计 1 或 11、自然 21 点、庄家暗牌查牌；easy/normal 庄家软 17 停牌，hard 庄家软 17 补牌。
- WebUI 新增牌桌视图，显示庄家明暗牌、各家手牌点数、回合倒计时和牌局历史；观众看不到未翻开的庄家暗牌。

### 变更

- 二十一点不设筹码，输赢按“赢、输、平局”计入房间比分，并沿用现有记忆和陪伴情绪余韵流程。
- 多人局进行中不允许中途入席，玩家离开或超时会把当前手牌记为停牌/投降，避免牌局卡死。

### 修复

- 二十一点回合倒计时现在会从发牌、要牌和停牌后正确启动，超时自动停牌随之生效。
- 多人局中已离线的未结算玩家会被自动停牌并跳过，不会再阻塞庄家补牌和最终结算。
- 起手自然 21 点的手牌会直接跳过；所有闲家都是自然 21 点时立即进入庄家结算，不再空等超时。
- 管理台修改二十一点最大玩家席后立即生效，不再需要重载插件。
- 多人局由首位入席玩家先行动；某位玩家行动后若其余未完成手牌都已离线结算，会立即进入庄家回合，不再等待看门狗周期。

## 0.2.4 - 2026-08-11

### 变更

- “允许非游戏管理员在群聊创建房间”关闭时保持原规则：只有游戏管理员可以创建，且创建结果固定为管理员房间。
- 开启该选项后，普通成员和游戏管理员默认都创建普通房间；游戏管理员只有在自然语言中明确要求时才创建管理员房间。
- 非游戏管理员不能通过自然语言请求越权创建管理员房间。

## 0.2.3 - 2026-08-11

### 新增

- 五子棋、中国象棋、井字棋、海龟汤、贪心骰子和你画我猜新增独立启用开关，默认全部开启。
- 游戏管理台新增“游戏配置”页面，可视化修改每个游戏的开关、海龟汤多人参数、贪心骰子目标分数、你画我猜参数和象棋引擎下载策略。
- 贪心骰子获胜目标分数支持配置为 20-200，默认 50 分。

### 变更

- 关闭游戏后会阻止新建房间、切换游戏、开始新局和申请再来一局；已经进行或暂停的对局不会被强制结束。
- 管理台保存的设置直接写入 AstrBot 原有插件配置，并立即用于后续房间和新一局，无需维护第二份配置文件。

## 0.2.2 - 2026-08-10

### 修复

- 你画我猜的开场、终局和人格化回复现在始终明确“用户作画、Bot 猜图”，防止 Bot 把猜图结果误说成自己的画技。
- 画布同步改为串行队列；连续快速落笔时不会丢弃后续同步，也不会再由较旧的轮询快照覆盖尚未提交的本地笔迹。
- 点击“让 Bot 猜”前会等待全部待提交笔迹同步完成，确保视觉模型看到最新画面。

## 0.2.1 - 2026-08-06

### 新增

- 新增默认开启的私聊 QQ 游戏事实衔接。对应的单玩家可以在 QQ 中询问当前游戏、比分、执子、轮次和最近结果；注入内容仅用于当前模型请求，不写入普通聊天历史或长期记忆。
- 最近一局结果在房间关闭后默认于内存中保留 30 分钟，可配置为 0-1440 分钟；`0` 表示关闭后立即删除，插件重载后不恢复。

### 修复

- 五子棋随机执子、中国象棋随机执方和井字棋随机标记的开场评论现在明确使用服务端实际结果，并写明黑方、红方或 X 固定先手，避免 Bot 说反颜色与先后手。
- 贪心骰子开场评论现在使用服务端已经确定的随机先手，不再让模型自行猜测。
- 群聊、多人私聊、身份不匹配的私聊继续完全隔离；QQ 只获得结构化只读事实，不包含 WebUI 对话、海龟汤隐藏内容或游戏控制权限。

## 0.2.0 - 2026-08-06

### 修复

- WebUI 房间聊天、游戏事件评论、海龟汤生成与反向玩法、悔棋及再来一局决策现在按当前 AstrBot 会话解析人格，不再固定使用全局默认人格。
- 人格选择与 AstrBot 正常聊天保持相同优先级：会话强制人格、当前对话绑定人格、UMO 路由默认人格；同时保留旧版 AstrBot 的兼容回退。
- 五子棋关键节点评论改为只分析刚完成的落子，不再把整盘候选位置的潜力误称为刚形成的威胁。
- 五子棋评论上下文现在包含落子方、黑白棋、落子坐标、双方棋子数、当前回合，以及对手能否在下一手封住；模型提示使用自然局势描述，不注入专业棋型名称。

## 0.1.10 - 2026-08-06

### 新增

- 新增固定 HTTPS 域名下的“受信任浏览器”可选功能。用户首次通过 QQ 一次性令牌确认后，可选择在同一浏览器中保留身份，新房间无需重复绑定。
- 新增 `/game 撤销网页绑定` 指令，可撤销当前 QQ 的全部受信任浏览器；WebUI 也可单独取消当前浏览器的信任。
- 受信任设备默认有效 30 天，可配置为 1-365 天；每个 QQ 最多保留 8 台设备。

### 安全

- 服务端只落盘设备令牌的 SHA-256 摘要，原始令牌仅保存在 `HttpOnly`、`Secure`、`SameSite=Lax` Cookie 中。
- 长期凭证只恢复 QQ 身份，不自动进入玩家席，也不持久化或恢复房间、棋局和对话；临时隧道继续使用每房间一次性绑定。
- 取消或通过 QQ 撤销信任后不会因当前房间仍已确认身份而自动重新签发凭证。

## 0.1.9 - 2026-08-05

### 新增

- 新增“你画我猜”：用户在 WebUI 画布作画，Bot 通过视觉模型猜测本地词库中的答案。
- 支持简单、普通、困难三档词库；默认 120 秒作画、最多 5 次猜测，均可在插件配置中调整。
- 画笔、颜色、粗细、撤销、清空和手动“让 Bot 猜”均在网页完成；笔迹实时同步给房间观众，但隐藏答案只提供给已绑定玩家。
- 新增视觉模型 Provider 配置；留空时使用当前会话模型，不支持图片时给出明确错误并保留当前画布。

### 变更

- 你画我猜按合作结果记录：猜中和未猜中分别计入房间摘要，不计入 Bot 胜负余韵连败；不调用模型分析每一笔，只在手动猜测时发送一张压缩画布图片。

## 0.1.8 - 2026-08-05

### 新增

- 新增“我会永远陪着你”可选联动：每局结束后只按实际进入过玩家席的已绑定 QQ 上报结构化结果，由陪伴人格分别判断对胜负和共同参与的在意程度。
- 游戏胜负可形成独立的短期情绪余韵；连胜连败允许叠加，但强度上限、持续时间、后续语气及再次邀请意愿均由陪伴人格决定。
- 新增可选主动游戏邀请能力。开启后，陪伴插件可结合人格、日程、关系、免打扰、房间容量和近期游戏余韵，低频邀请用户玩游戏。

### 变更

- 终局余韵在后台结算，不延迟最后一步的 WebUI 状态更新；用户申请“再来一局”时会等待当前余韵完成，再结合申请语气决定保留、缩短、延长或清除。
- 游戏余韵不复用陪伴插件的受伤、拒绝或关系扣分状态；正常输赢不会被解释为用户伤害 Bot。
- 联动默认关闭，陪伴插件未安装或版本不支持时自动降级，既有游戏、记忆和 WebUI 流程保持不变。

## 0.1.7 - 2026-08-05

### 新增

- WebUI 新增独立 Bot 对话区；桌面端与游戏区并列，手机端可在游戏和对话视图间切换。
- 匿名观众、已绑定观众和玩家均可在房间中发言，消息显示昵称与稳定访客序号。
- 支持在房间对话中自然提出悔棋、暂停、继续、投降、再来一局、切换游戏及海龟汤问答。

### 变更

- 原“局内回应”并入 Bot 对话时间线，游戏回复不再发送到 QQ；QQ 仅保留创建房间、发送链接、身份绑定和游戏菜单。
- QQ 普通对话不再注入活动房间状态，WebUI 对话使用独立房间上下文，避免影响群内其他人的正常聊天。
- 游戏指令由服务端按席位校验；观众可以普通聊天，但所有游戏控制请求都会提示权限不足。
- 匿名观众不读取或写入长期记忆；已绑定观众和玩家的对话在房间结束时按 QQ 分开生成有限记忆摘录。

## 0.1.6 - 2026-08-05

### 新增

- 普通房间新增一次性 QQ 绑定令牌：访客可在原群聊或私聊中直接发送令牌，或发送“绑定玩家 令牌”，之后才能进入玩家席。
- 绑定时保存 QQ 昵称/群名片，WebUI、Bot 回合提示和管理台优先显示昵称，并保留稳定访客序号用于重名区分和管理操作。
- 席位身份跟随浏览器访客自身；交换席位时不会转移原玩家的 QQ 身份。

### 修复

- 普通房间不再默认将首位访客视为创建者，避免未确认的临时 QQ 身份参与操作或写入记忆。

## 0.1.5 - 2026-08-04

### 新增

- 海龟汤支持最多 6 名玩家同时进入玩家席并按访客序号轮流操作；席位上限可配置，`0` 表示不限制。
- 新增服务端回合倒计时，默认 60 秒；超时自动跳过至下一位在线玩家，模型处理期间暂停，`0` 可关闭。
- 观众可以向指定玩家发送限频交换申请，目标玩家可接受或拒绝；默认冷却 30 秒、有效期 20 秒。
- 新增“玩家出题、Bot 猜”玩法，由 QQ 自然语言选择。玩家只提交公开线索与回答，不上传隐藏汤底；Bot 猜中后由当前玩家确认。
- 游戏管理台支持为海龟汤连续安排多个玩家、分别绑定 QQ，并可单独将任一玩家移回观众席。
- 新增可复用的房间级多人席位、轮次与交换申请模型，为后续多人游戏保留统一扩展接口。

### 变更

- 普通海龟汤中的提问、完整猜测和提示申请各消耗一个玩家回合；新玩家可在对局进行中加入空余席位。
- 玩家出题模式的 Bot 推理只读取公开回合与人格设定，不读取隐藏答案，也不把逐回合内容写入 AstrBot 普通聊天历史。
- 管理员房间仍禁止访客自行占据玩家席；普通房间允许访客自行加入海龟汤空席。
- 接受交换申请只替换浏览器席位，不转移原玩家绑定的 QQ 身份；交换当前回合席位时重置完整倒计时。

### 修复

- 保留五子棋、中国象棋、井字棋和贪心骰子的单玩家席位契约，切出海龟汤时只保留主玩家，避免多人状态影响既有游戏。

## 0.1.4 - 2026-08-03

### 新增

- 新增贪心骰子：玩家与 Bot 轮流掷一颗六面骰，可继续冒险或收手存分，率先达到 50 分获胜。
- 贪心骰子每局随机先手；Bot 采用稳健、均衡或大胆的基础风险倾向，并根据双方比分和胜利距离动态调整收手阈值。
- WebUI 新增服务端权威的骰子界面、逐次掷骰动画、本回合暂存分、双方总分、操作记录及继续掷/收手操作。
- 游戏管理台增加贪心骰子切换项与实时比分摘要。
- 新增 `/game 游戏菜单` 指令，列出插件全部游戏，并显示全局群聊与私聊房间的当前数量、上限和创建开关状态。

### 变更

- 普通掷骰和 Bot 决策均在本地完成，不调用模型；连续冒险、高分爆掉、大额存分和终局等关键节点继续接入陪伴人格与长期记忆链路。
- 游戏关键节点的快速回复不再写入 AstrBot 普通对话历史，避免未经过陪伴插件完整处理的临时语气影响后续聊天；房间结束后的结构化共同经历总结继续保留。
- 正常 QQ 对话临时注入实时比分、行动方、可靠的局面摘要和当前游戏最近两条快速回复，使 Bot 能承接游戏话题与自己刚说过的话；临时内容不进入普通对话历史或长期记忆。
- 贪心骰子的随机点数只由服务端安全随机源生成，浏览器仅提交“继续掷”或“收手”，不能指定结果。
- 贪心骰子复用房间权限、席位审核、暂停、投降、再来一局、切换游戏和自动销毁机制，并拥有独立累计比分。

### 修复

- 海龟汤模式下明确隐藏无意义的先后手选择模块，避免组件样式覆盖 `hidden` 属性后意外显示。

## 0.1.3 - 2026-08-03

### 新增

- 新增海龟汤，可通过 QQ 自然语言创建或在原房间中切换；管理台同步增加海龟汤切换项。
- Bot 默认实时生成原创汤面、固定汤底、关键事实和渐进提示，并执行第二轮隐藏自洽性校验；连续失败时使用内置安全题兜底。
- QQ 与 WebUI 均可提出是非问题、提交完整推理和申请提示，公开问答记录双向同步。
- WebUI 新增海龟汤专用汤面、问答时间线、提示、答案提交、解谜进度和终局汤底界面。
- 新增全年龄、普通和不限制三档内容等级，以及每题最大提示次数配置。
- 海龟汤独立记录成功解谜、放弃、提问和提示统计；再来一局会在原房间生成全新题目。

### 变更

- 海龟汤普通问答仅进入隐藏裁判链路，不逐条触发陪伴人格和长期记忆；关键线索、提示、终局与再来一局仍正常接入陪伴体验。
- 活跃题目的公开快照和管理台均不暴露汤底或关键事实；题目生成不读取用户私人记忆。
- 出题期间暂停无操作销毁计时，生成或裁判失败不会计入有效提问，玩家可保留原输入重试。
- 海龟汤不提供悔棋；放弃后揭晓固定汤底。

### 修复

- 新游戏逻辑使用独立状态与接口分支，避免影响五子棋、中国象棋和井字棋的落子、引擎、比分及再来一局流程。

## 0.1.2 - 2026-08-02

### 新增

- 新增井字棋，可通过 QQ 自然语言创建房间，或在原房间中从五子棋、中国象棋切换进入。
- 井字棋支持玩家执 X、执 O 或随机；X 方先行，Bot 仍由人格决定简单、普通或困难棋力。
- 简单棋力会保留明显失误概率，普通棋力会主动取胜和阻挡，困难棋力使用完整极小化极大搜索并保持不可被强制击败。
- WebUI 新增响应式 3×3 棋盘、X/O 差异化显示、最后一步高亮和玩家落子的即时反馈。
- 游戏管理台新增井字棋切换项；井字棋拥有独立累计比分，并接入共同经历摘要。

### 变更

- 三种游戏继续共用同一房间权限、访客身份、再来一局、悔棋、暂停、认输和自动销毁机制。
- 井字棋普通落子不触发模型，只在开局、双重威胁、胜负和再来一局等关键节点使用人格化表达。
- 最低 AstrBot 版本调整为 `4.24.2`；该版本已提供游戏管理台依赖的插件自定义页面能力。

## 0.1.1 - 2026-08-02

### 新增

- 新增中国象棋，支持玩家执红、执黑或随机，红方先行。
- 新增 Pikafish 引擎服务，由服务端校验合法着法、判断终局并提供三档 Bot 棋力。
- 游戏管理台新增 Pikafish 状态、按需安装和更新入口；支持配置自备引擎路径及下载代理。
- 支持通过 QQ 自然语言在五子棋和中国象棋之间切换；管理台也可切换房间游戏。
- 象棋 WebUI 新增 9×10 棋盘、楚河汉界、执黑视角翻转、选子和合法落点提示。
- 五子棋与中国象棋分别累计比分，并在房间结束时分别写入共同经历摘要。

### 变更

- 切换游戏时保留原房间链接、玩家身份、访客序号和房间权限。
- 进行中或暂停中的对局必须明确确认放弃后才能切换游戏。
- “再来一局”继续当前游戏类型，不关闭房间或创建新链接。
- 普通走棋不触发模型；象棋仅在重要吃子等关键节点触发人格化回应。

### 修复

- 象棋引擎异常时自动暂停当前象棋对局，不影响五子棋和 AstrBot 其他功能。
- Pikafish 托管更新加入 SHA-256 校验、安装大小限制、原子替换及启动失败回滚。
- 修复 AstrBot 插件页禁止原生模态框时，安装引擎、切换游戏、关闭房间和移出访客点击无响应的问题。
- 房间链接改由插件独立发送为纯文字消息，避免陪伴插件二次改写或 TTS 转换时丢失；发送失败时仍回退到模型回复。

## 0.1.0 - 2026-08-02

### 新增

- 发布首个可用版本，提供五子棋 WebUI、三档人格化棋力和轻微 Bot 落子延迟。
- 支持群聊和私聊房间、来源级并行数量限制及无人/无操作自动销毁。
- 支持普通房间与管理员审核房间，提供访客编号、玩家席安排和抢占纠正。
- 新增 AstrBot 游戏管理台，用于查看房间、安排玩家、暂停、继续和关闭房间。
- 接入现有陪伴人格、生活场景、对话记录和长期记忆链路。
- 支持固定 HTTPS 地址和 Cloudflare Quick Tunnel，并在首选端口冲突时尝试后续端口。

### 修复

- 玩家落子在等待 Bot 应手前立即显示。
- 房间过期链接展示明确的关闭原因。
- 补充插件仓库地址，使 AstrBot 强制更新功能能够定位更新源。
- QQ 中自然语言提出“再来一局”时复用原房间。
- 本局结束后玩家关闭页面可提前销毁房间，并保留心跳超时兜底。
