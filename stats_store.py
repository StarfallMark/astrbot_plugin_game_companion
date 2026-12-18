from __future__ import annotations

import json
import os
import re
import secrets
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from astrbot.api import logger

from .games_v20.base import V20_GAME_SPECS

MatchOutcome = Literal["win", "loss", "draw"]
BadgeTier = Literal["bronze", "silver", "gold", "mythic"]

ALL_GAME_TYPES: tuple[str, ...] = (
    "gomoku",
    "xiangqi",
    "tictactoe",
    "othello",
    "connect4",
    "liars_dice",
    "battleship",
    "mastermind",
    "pig_dice",
    "blackjack",
    "turtle_soup",
    "twenty_questions",
    "draw_guess",
    "fate_roulette",
    "ludo",
    "liars_bar",
    "old_maid",
    "custom_board",
    "truth_or_dare",
    "hanabi",
    "bomb_defusal",
    "boss_raid",
    "coop_minesweeper",
    "codenames_duet",
    "the_mind",
    "laser_chess",
    "azul",
    "chain_reaction",
    "tsuro",
    "peggle",
    "werewolf",
    "avalon",
    "undercover",
    "uno",
    "draw_relay",
    "texas_holdem",
    "chess",
    "go",
    "hive",
    "game_2048",
    "doudizhu",
    "mahjong",
    "splendor",
    "love_letter",
    "da_vinci_code",
    "exploding_kittens",
    "wavelength",
    "micro_mystery",
    "planet_merge",
    "word_connections",
    "starlight_echo",
    "starlight_rhythm",
    "spire_climb",
    "starlight_auction",
    "mini_monopoly",
    "starlight_settlers",
    "auto_battler",
    "starlight_chase",
    "blokus",
    "carcassonne",
    "starlight_court",
    "mini_trpg",
    *(spec.game_type for spec in V20_GAME_SPECS),
)

SHOWSTOPPER_GAME_TYPES: tuple[str, ...] = (
    "laser_chess",
    "azul",
    "chain_reaction",
    "tsuro",
    "peggle",
)

PARTY_V10_GAME_TYPES: tuple[str, ...] = (
    "werewolf",
    "avalon",
    "undercover",
    "uno",
    "draw_relay",
    "texas_holdem",
)

V13_GAME_TYPES: tuple[str, ...] = (
    "chess",
    "go",
    "hive",
    "game_2048",
    "doudizhu",
    "mahjong",
    "splendor",
    "love_letter",
    "da_vinci_code",
    "exploding_kittens",
    "wavelength",
    "micro_mystery",
)

V15_GAME_TYPES: tuple[str, ...] = (
    "planet_merge",
    "word_connections",
    "starlight_echo",
    "starlight_rhythm",
    "spire_climb",
    "starlight_auction",
    "mini_monopoly",
    "starlight_settlers",
    "auto_battler",
    "starlight_chase",
    "blokus",
    "carcassonne",
    "starlight_court",
    "mini_trpg",
)

V20_GAME_TYPES: tuple[str, ...] = tuple(spec.game_type for spec in V20_GAME_SPECS)

GAME_LABELS: dict[str, str] = {
    "gomoku": "五子棋",
    "xiangqi": "中国象棋",
    "tictactoe": "井字棋",
    "othello": "黑白棋",
    "connect4": "四子棋",
    "liars_dice": "大话骰",
    "battleship": "海战棋",
    "mastermind": "珠玑妙算",
    "pig_dice": "贪心骰子",
    "blackjack": "二十一点",
    "turtle_soup": "海龟汤",
    "twenty_questions": "20问",
    "draw_guess": "你画我猜",
    "fate_roulette": "命运轮盘",
    "ludo": "飞行棋",
    "liars_bar": "骗子酒馆",
    "old_maid": "抽鬼牌",
    "custom_board": "自定义冒险棋",
    "truth_or_dare": "真心话大冒险",
    "hanabi": "烟花协奏",
    "bomb_defusal": "双人拆弹",
    "boss_raid": "秘境共斗",
    "coop_minesweeper": "协力扫雷",
    "codenames_duet": "双人代号",
    "the_mind": "心灵感应",
    "laser_chess": "星镜折射",
    "azul": "琉璃花窗",
    "chain_reaction": "量子链爆",
    "tsuro": "星河航道",
    "peggle": "星辉弹珠",
    "werewolf": "月影狼人杀",
    "avalon": "阿瓦隆",
    "undercover": "谁是卧底",
    "uno": "霓虹UNO",
    "draw_relay": "灵魂画手传声筒",
    "texas_holdem": "星曜德州扑克",
    "chess": "国际象棋",
    "go": "迷你围棋",
    "hive": "昆虫棋",
    "game_2048": "星穹2048",
    "doudizhu": "斗地主",
    "mahjong": "星穹麻将",
    "splendor": "璀璨宝石",
    "love_letter": "星穹密信",
    "da_vinci_code": "达芬奇密码",
    "exploding_kittens": "超新星炸弹猫",
    "wavelength": "星盘波长",
    "micro_mystery": "迷你搜证推理",
    "planet_merge": "行星大合成",
    "word_connections": "星穹连词",
    "starlight_echo": "星盘回响",
    "starlight_rhythm": "星轨节拍",
    "spire_climb": "星穹爬塔",
    "starlight_auction": "星穹拍卖行",
    "mini_monopoly": "迷你星际大富翁",
    "starlight_settlers": "星海拓荒",
    "auto_battler": "星穹迷你自走棋",
    "starlight_chase": "星海追凶",
    "blokus": "星界拼砖",
    "carcassonne": "星界卡卡颂",
    "starlight_court": "星穹荒诞法庭",
    "mini_trpg": "10回合微跑团",
    **{spec.game_type: spec.title_zh for spec in V20_GAME_SPECS},
}

_VALID_OUTCOMES = frozenset({"win", "loss", "draw"})


@dataclass(frozen=True, slots=True)
class BadgeDefinition:
    """One achievement badge definition with a bundled Lucide icon name."""

    id: str
    name: str
    desc: str
    icon: str
    tier: BadgeTier
    check: Callable[[dict[str, Any], set[str]], bool]


def _game_wins(record: dict[str, Any], game_type: str) -> int:
    per_game = record.get("per_game")
    if not isinstance(per_game, dict):
        return 0
    entry = per_game.get(game_type)
    if not isinstance(entry, dict):
        return 0
    return int(entry.get("wins") or 0)


def _game_played(record: dict[str, Any], game_type: str) -> int:
    per_game = record.get("per_game")
    if not isinstance(per_game, dict):
        return 0
    entry = per_game.get(game_type)
    if not isinstance(entry, dict):
        return 0
    return int(entry.get("played") or 0)


def _distinct_games(record: dict[str, Any]) -> int:
    per_game = record.get("per_game")
    if not isinstance(per_game, dict):
        return 0
    return sum(
        1
        for game_type in ALL_GAME_TYPES
        if isinstance(per_game.get(game_type), dict)
        and int(per_game[game_type].get("played") or 0) > 0
    )


BADGE_DEFINITIONS: tuple[BadgeDefinition, ...] = (
    # Universal milestones (6)
    BadgeDefinition(
        id="first_win",
        name="初露锋芒",
        desc="首次在任意对局中战胜 Bot",
        icon="trophy",
        tier="bronze",
        check=lambda rec, _flags: int(rec.get("total_wins") or 0) >= 1,
    ),
    BadgeDefinition(
        id="streak_3",
        name="三连胜",
        desc="达成连续 3 局胜利",
        icon="flame",
        tier="silver",
        check=lambda rec, _flags: int(rec.get("best_win_streak") or 0) >= 3,
    ),
    BadgeDefinition(
        id="streak_5",
        name="五连霸",
        desc="达成连续 5 局胜利",
        icon="crown",
        tier="gold",
        check=lambda rec, _flags: int(rec.get("best_win_streak") or 0) >= 5,
    ),
    BadgeDefinition(
        id="veteran_20",
        name="常客伴游",
        desc="累计完成 20 局伴游对局",
        icon="award",
        tier="silver",
        check=lambda rec, _flags: int(rec.get("total_games") or 0) >= 20,
    ),
    BadgeDefinition(
        id="polymath_5",
        name="全能玩家",
        desc="体验至少 5 种不同游戏",
        icon="compass",
        tier="gold",
        check=lambda rec, _flags: _distinct_games(rec) >= 5,
    ),
    BadgeDefinition(
        id="grandmaster_10",
        name="全游制霸",
        desc="体验至少 10 种不同游戏",
        icon="sparkles",
        tier="mythic",
        check=lambda rec, _flags: _distinct_games(rec) >= 10,
    ),
    # Signature per-game badges (10)
    BadgeDefinition(
        id="gomoku_master",
        name="五子连珠",
        desc="在五子棋中赢得胜利",
        icon="circle-dot",
        tier="bronze",
        check=lambda rec, _flags: _game_wins(rec, "gomoku") >= 1,
    ),
    BadgeDefinition(
        id="xiangqi_general",
        name="楚河绝杀",
        desc="在中国象棋中战胜 Bot",
        icon="swords",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "xiangqi") >= 1,
    ),
    BadgeDefinition(
        id="othello_flip",
        name="反客为主",
        desc="在黑白棋中赢得胜利",
        icon="contrast",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "othello") >= 1,
    ),
    BadgeDefinition(
        id="connect4_drop",
        name="四连重力",
        desc="在四子棋中四子连线获胜",
        icon="grid-2x2",
        tier="bronze",
        check=lambda rec, _flags: _game_wins(rec, "connect4") >= 1,
    ),
    BadgeDefinition(
        id="liars_bluff",
        name="识破虚实",
        desc="在大话骰中赢得胜利",
        icon="dices",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "liars_dice") >= 1,
    ),
    BadgeDefinition(
        id="battleship_admiral",
        name="深海统帅",
        desc="在海战棋中击沉敌方全舰队",
        icon="anchor",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "battleship") >= 1,
    ),
    BadgeDefinition(
        id="mastermind_cracker",
        name="密码破译者",
        desc="在珠玑妙算中成功破译密码",
        icon="key-round",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "mastermind") >= 1,
    ),
    BadgeDefinition(
        id="blackjack_21",
        name="皇家黑杰克",
        desc="在二十一点中获胜或拿到天生黑杰克",
        icon="spade",
        tier="gold",
        check=lambda rec, flags: (
            _game_wins(rec, "blackjack") >= 1
            or bool(flags & {"blackjack_21", "natural_blackjack", "blackjack_win"})
        ),
    ),
    BadgeDefinition(
        id="detective_soup",
        name="迷雾神探",
        desc="成功还原一道海龟汤汤底",
        icon="search",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "turtle_soup") >= 1,
    ),
    BadgeDefinition(
        id="telepathy_20q",
        name="心有灵犀",
        desc="在 20 问中成功猜中心事或守住谜底",
        icon="heart-handshake",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "twenty_questions") >= 1,
    ),
    # v0.5.0 signature per-game badges (6)
    BadgeDefinition(
        id="fate_survivor",
        name="命运主宰",
        desc="在命运轮盘中赢得对决",
        icon="crosshair",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "fate_roulette") >= 1,
    ),
    BadgeDefinition(
        id="ludo_ace",
        name="王牌机长",
        desc="在飞行棋中率先全机抵达终点",
        icon="plane",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "ludo") >= 1,
    ),
    BadgeDefinition(
        id="liars_bar_shark",
        name="酒馆赌王",
        desc="在骗子酒馆中赢得对决",
        icon="wine",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "liars_bar") >= 1,
    ),
    BadgeDefinition(
        id="ghost_dodger",
        name="捉鬼大师",
        desc="在抽鬼牌中成功脱手获胜",
        icon="ghost",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "old_maid") >= 1,
    ),
    BadgeDefinition(
        id="custom_architect",
        name="规则造物主",
        desc="完成一局自定义冒险棋",
        icon="blocks",
        tier="silver",
        check=lambda rec, _flags: _game_played(rec, "custom_board") >= 1,
    ),
    BadgeDefinition(
        id="truth_heart",
        name="真心相印",
        desc="完成一局真心话大冒险",
        icon="heart",
        tier="gold",
        check=lambda rec, _flags: _game_played(rec, "truth_or_dare") >= 1,
    ),
    # v0.7.0 co-op signature badges (6)
    BadgeDefinition(
        id="hanabi_maestro",
        name="烟花协奏家",
        desc="在烟花协奏中成功协作完赛",
        icon="sparkle",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "hanabi") >= 1,
    ),
    BadgeDefinition(
        id="bomb_squad",
        name="拆弹专家",
        desc="在双人拆弹中成功拆除全部机关",
        icon="bomb",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "bomb_defusal") >= 1,
    ),
    BadgeDefinition(
        id="dragon_slayer",
        name="圣殿共斗者",
        desc="在秘境共斗中携手击败三层 Boss",
        icon="shield",
        tier="mythic",
        check=lambda rec, _flags: _game_wins(rec, "boss_raid") >= 1,
    ),
    BadgeDefinition(
        id="mine_sweepers",
        name="排雷搭档",
        desc="在协力扫雷中共同清空雷区",
        icon="flag",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "coop_minesweeper") >= 1,
    ),
    BadgeDefinition(
        id="duet_agents",
        name="双人代号",
        desc="在词海默契中找齐全部特工词",
        icon="fingerprint",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "codenames_duet") >= 1,
    ),
    BadgeDefinition(
        id="telepathic_sync",
        name="百步同频",
        desc="在心灵感应中通关全部层级",
        icon="radio",
        tier="mythic",
        check=lambda rec, _flags: _game_wins(rec, "the_mind") >= 1,
    ),
    # v0.9.0 Showstopper visual flagship badges (6)
    BadgeDefinition(
        id="laser_sniper",
        name="星镜狙击手",
        desc="在《星镜折射》中借助至少 3 次镜面折射击败对手核心",
        icon="zap",
        tier="gold",
        check=lambda _rec, flags: "laser_sniper" in flags,
    ),
    BadgeDefinition(
        id="stained_glass_master",
        name="琉璃匠师",
        desc="在《琉璃花窗》中获胜或单局完成至少 1 整行/整列满彩花窗",
        icon="gem",
        tier="gold",
        check=lambda rec, flags: (
            _game_wins(rec, "azul") >= 1 or "stained_glass_master" in flags
        ),
    ),
    BadgeDefinition(
        id="quantum_cascade",
        name="量子链爆师",
        desc="在《量子链爆》中单步引发 ≥ 6 次连锁引爆并获胜",
        icon="atom",
        tier="gold",
        check=lambda _rec, flags: "quantum_cascade" in flags,
    ),
    BadgeDefinition(
        id="starlight_navigator",
        name="星河领航员",
        desc="在《星河航道》中获胜或单局航行 ≥ 12 格星轨",
        icon="orbit",
        tier="silver",
        check=lambda rec, flags: (
            _game_wins(rec, "tsuro") >= 1 or "starlight_navigator" in flags
        ),
    ),
    BadgeDefinition(
        id="prism_fever",
        name="星辉狂热者",
        desc="在《星辉弹珠》中触发星辉狂热或单发连击 ≥ 8 颗符文钉珠并获胜",
        icon="star",
        tier="gold",
        check=lambda _rec, flags: "prism_fever" in flags,
    ),
    BadgeDefinition(
        id="showstopper_collector",
        name="星穹典藏家",
        desc="全部 5 款星穹视觉旗舰游戏均至少获胜 1 局",
        icon="stars",
        tier="mythic",
        check=lambda rec, _flags: all(
            _game_wins(rec, game_type) >= 1 for game_type in SHOWSTOPPER_GAME_TYPES
        ),
    ),
    # v0.10.0 Multiplayer party badges (7)
    BadgeDefinition(
        id="werewolf_hunter",
        name="月影猎手",
        desc="在月影狼人杀中获得阵营胜利",
        icon="moon",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "werewolf") >= 1,
    ),
    BadgeDefinition(
        id="avalon_knight",
        name="圆桌圣骑",
        desc="在阿瓦隆中赢得圣杯或完成终局刺杀",
        icon="shield",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "avalon") >= 1,
    ),
    BadgeDefinition(
        id="undercover_ace",
        name="千面卧底",
        desc="在谁是卧底中赢得胜利",
        icon="eye-off",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "undercover") >= 1,
    ),
    BadgeDefinition(
        id="uno_champion",
        name="霓虹牌王",
        desc="在霓虹UNO中率先出完手牌获胜",
        icon="flame",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "uno") >= 1,
    ),
    BadgeDefinition(
        id="draw_relay_artist",
        name="灵魂画师",
        desc="完成一局灵魂画手传声筒演变影院",
        icon="brush",
        tier="bronze",
        check=lambda rec, _flags: _game_wins(rec, "draw_relay") >= 1,
    ),
    BadgeDefinition(
        id="texas_shark",
        name="星曜牌神",
        desc="在星曜德州扑克中赢下牌局",
        icon="spade",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "texas_holdem") >= 1,
    ),
    BadgeDefinition(
        id="party_host",
        name="派对之星",
        desc="体验全部 6 款多人派对游戏",
        icon="users",
        tier="mythic",
        check=lambda rec, _flags: all(
            _game_played(rec, g) >= 1 for g in PARTY_V10_GAME_TYPES
        ),
    ),
    # v0.13.0 Classic Strategy & Tabletop Expansion badges (12)
    BadgeDefinition(
        id="chess_grandmaster",
        name="星穹棋王",
        desc="在国际象棋中击败对手获胜",
        icon="crown",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "chess") >= 1,
    ),
    BadgeDefinition(
        id="go_sage",
        name="手谈国手",
        desc="在迷你围棋中收官胜出",
        icon="circle-dot",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "go") >= 1,
    ),
    BadgeDefinition(
        id="hive_monarch",
        name="蜂巢之主",
        desc="在昆虫棋中围困敌方蜂后获胜",
        icon="hexagon",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "hive") >= 1,
    ),
    BadgeDefinition(
        id="star_2048_master",
        name="天体合成师",
        desc="在星穹2048中赢得对决或达成天体里程碑",
        icon="grid-2x2",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "game_2048") >= 1,
    ),
    BadgeDefinition(
        id="doudizhu_tycoon",
        name="牌桌地主",
        desc="在斗地主中赢得牌局胜利",
        icon="spade",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "doudizhu") >= 1,
    ),
    BadgeDefinition(
        id="mahjong_yakuman",
        name="雀圣荣和",
        desc="在星穹麻将中胡牌胜出",
        icon="sparkles",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "mahjong") >= 1,
    ),
    BadgeDefinition(
        id="splendor_patron",
        name="宝石大亨",
        desc="在璀璨宝石中夺得声望冠军",
        icon="gem",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "splendor") >= 1,
    ),
    BadgeDefinition(
        id="love_letter_envoy",
        name="密信使者",
        desc="在星穹密信中集齐信物获胜",
        icon="mail",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "love_letter") >= 1,
    ),
    BadgeDefinition(
        id="davinci_cryptographer",
        name="密码学家",
        desc="在达芬奇密码中破译对手全部数字牌",
        icon="key-round",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "da_vinci_code") >= 1,
    ),
    BadgeDefinition(
        id="kitten_defuser",
        name="拆猫达人",
        desc="在超新星炸弹猫中存活至最后夺冠",
        icon="bomb",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "exploding_kittens") >= 1,
    ),
    BadgeDefinition(
        id="wavelength_sync",
        name="波长共鸣",
        desc="在星盘波长中携手达成目标默契分",
        icon="radio",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "wavelength") >= 1,
    ),
    BadgeDefinition(
        id="mystery_sleuth",
        name="星穹名侦探",
        desc="在迷你搜证推理中成功指认真凶",
        icon="search",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "micro_mystery") >= 1,
    ),
    # v0.15.0 Arcade, Roguelike, Economy, Tactics & Party Expansion badges (14)
    BadgeDefinition(
        id="planet_supernova",
        name="超新星缔造者",
        desc="在行星大合成中赢得胜利",
        icon="orbit",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "planet_merge") >= 1,
    ),
    BadgeDefinition(
        id="word_weaver",
        name="星穹织词师",
        desc="在星穹连词中成功破解全部联想分组",
        icon="link-2",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "word_connections") >= 1,
    ),
    BadgeDefinition(
        id="echo_maestro",
        name="星盘乐师",
        desc="在星盘回响中奏响完美星穹旋律获胜",
        icon="music",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "starlight_echo") >= 1,
    ),
    BadgeDefinition(
        id="rhythm_virtuoso",
        name="星轨节拍王",
        desc="在星轨节拍中以高超准度赢得打歌对决",
        icon="disc-3",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "starlight_rhythm") >= 1,
    ),
    BadgeDefinition(
        id="spire_conqueror",
        name="尖塔征服者",
        desc="在星穹爬塔中登顶三层星图击败终局首领",
        icon="mountain",
        tier="mythic",
        check=lambda rec, _flags: _game_wins(rec, "spire_climb") >= 1,
    ),
    BadgeDefinition(
        id="auction_tycoon",
        name="星穹收藏巨擘",
        desc="在星穹拍卖行中运筹帷幄夺得财富冠军",
        icon="gavel",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "starlight_auction") >= 1,
    ),
    BadgeDefinition(
        id="monopoly_baron",
        name="星港大亨",
        desc="在迷你星际大富翁中问鼎星海首富",
        icon="landmark",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "mini_monopoly") >= 1,
    ),
    BadgeDefinition(
        id="settlers_pioneer",
        name="星海拓荒先驱",
        desc="在星海拓荒中率先建城夺得 8 点拓荒分",
        icon="compass",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "starlight_settlers") >= 1,
    ),
    BadgeDefinition(
        id="autobattler_tactician",
        name="星灵弈术大师",
        desc="在星穹迷你自走棋中组建羁绊阵容吃鸡夺冠",
        icon="swords",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "auto_battler") >= 1,
    ),
    BadgeDefinition(
        id="chase_mastermind",
        name="星海追凶智将",
        desc="在星海追凶中成功捉拿星盗或完美逃逸",
        icon="footprints",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "starlight_chase") >= 1,
    ),
    BadgeDefinition(
        id="blokus_architect",
        name="星界拼砖大师",
        desc="在星界拼砖中以精妙布局赢得最高占格分",
        icon="blocks",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "blokus") >= 1,
    ),
    BadgeDefinition(
        id="carcassonne_lord",
        name="星界领主",
        desc="在星界卡卡颂中营建星城星路夺得最高分",
        icon="castle",
        tier="gold",
        check=lambda rec, _flags: _game_wins(rec, "carcassonne") >= 1,
    ),
    BadgeDefinition(
        id="court_orator",
        name="荒诞大辩手",
        desc="在星穹荒诞法庭中凭奇思妙辩赢得全场胜诉",
        icon="scale",
        tier="silver",
        check=lambda rec, _flags: _game_wins(rec, "starlight_court") >= 1,
    ),
    BadgeDefinition(
        id="trpg_legend",
        name="微团传奇冒险家",
        desc="在 10 回合微跑团中成功通关剧本冒险",
        icon="scroll-text",
        tier="mythic",
        check=lambda rec, _flags: _game_wins(rec, "mini_trpg") >= 1,
    ),
)

_BADGE_IDS = frozenset(item.id for item in BADGE_DEFINITIONS)


_USER_ID_RE = re.compile(r"[A-Za-z0-9_.@\-]{1,64}")
_USER_ID_ALNUM_RE = re.compile(r"[A-Za-z0-9]")
_ANONYMOUS_ID_RE = re.compile(r"^(?:anonymous|anon|visitor)(?:$|[-_0-9])", re.IGNORECASE)


def normalize_qq(qq: Any) -> str:
    """Return a validated platform user ID (QQ, WeChat, etc.), or empty string if anonymous/invalid."""
    normalized = str(qq or "").strip()
    if not normalized or not normalized.isascii():
        return ""
    if not _USER_ID_RE.fullmatch(normalized):
        return ""
    # Reject pure punctuation such as ".", "..", "---"
    if not _USER_ID_ALNUM_RE.search(normalized):
        return ""
    # Reject anonymous guest placeholder tokens without blocking real handles like "anona123"
    if _ANONYMOUS_ID_RE.match(normalized):
        return ""
    return normalized


def _normalize_flags(
    special_flags: Iterable[str] | Mapping[str, Any] | None,
) -> set[str]:
    if special_flags is None:
        return set()
    if isinstance(special_flags, Mapping):
        return {
            str(key).strip().lower()
            for key, value in special_flags.items()
            if value and str(key).strip()
        }
    if isinstance(special_flags, str):
        cleaned = special_flags.strip().lower()
        return {cleaned} if cleaned else set()
    return {
        str(item).strip().lower()
        for item in special_flags
        if str(item or "").strip()
    }


def _extract_meta_flags(
    game_type: str,
    outcome: str,
    meta: Mapping[str, Any] | None,
) -> set[str]:
    """Translate optional structured per-match ``meta`` metrics into achievement flags."""
    if not isinstance(meta, Mapping):
        return set()
    derived: set[str] = set()
    if (
        game_type == "laser_chess"
        and outcome == "win"
        and _safe_int(meta.get("laser_kill_bounces")) >= 3
    ):
        derived.add("laser_sniper")
    if (
        game_type == "azul"
        and _safe_int(meta.get("azul_completed_lines")) >= 1
    ):
        derived.add("stained_glass_master")
    if (
        game_type == "chain_reaction"
        and outcome == "win"
        and _safe_int(meta.get("chain_max_cascade")) >= 6
    ):
        derived.add("quantum_cascade")
    if (
        game_type == "tsuro"
        and _safe_int(meta.get("tsuro_distance")) >= 12
    ):
        derived.add("starlight_navigator")
    if (
        game_type == "peggle"
        and outcome == "win"
        and (
            bool(meta.get("peggle_fever"))
            or _safe_int(meta.get("peggle_max_combo")) >= 8
        )
    ):
        derived.add("prism_fever")
    return derived


def _empty_game_stats() -> dict[str, Any]:
    return {
        "played": 0,
        "wins": 0,
        "losses": 0,
        "draws": 0,
        "current_streak": 0,
        "best_streak": 0,
        "last_result": "",
        "last_played_at": 0.0,
    }


def _empty_player_record(display_name: str = "") -> dict[str, Any]:
    return {
        "display_name": str(display_name or "").strip()[:40],
        "total_games": 0,
        "total_wins": 0,
        "total_losses": 0,
        "total_draws": 0,
        "current_win_streak": 0,
        "best_win_streak": 0,
        "last_played_at": 0.0,
        "per_game": {},
        "badges": {},
    }


class PlayerStatsStore:
    """Atomic, VPS-friendly JSON store for bound-QQ career stats and achievements."""

    VERSION = 1
    DEFAULT_FILENAME = "player_stats.json"

    def __init__(self, path: Path | str, *, max_players: int = 2000) -> None:
        raw_path = Path(path)
        self.path = (
            raw_path
            if raw_path.suffix.lower() == ".json"
            else raw_path / self.DEFAULT_FILENAME
        )
        self.max_players = max(50, int(max_players))
        self._lock = threading.RLock()
        self._players: dict[str, dict[str, Any]] = self._load()

    @property
    def player_count(self) -> int:
        with self._lock:
            return len(self._players)

    def record_match(
        self,
        qq: Any,
        display_name: str,
        game_type: str,
        outcome: str,
        *,
        special_flags: Iterable[str] | Mapping[str, Any] | None = None,
        meta: Mapping[str, Any] | None = None,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Record one completed match for a bound QQ and return newly unlocked badges.

        Anonymous or non-digit QQ identifiers are strictly ignored as a no-op.
        """
        normalized_qq = normalize_qq(qq)
        if not normalized_qq:
            return []

        normalized_game = str(game_type or "").strip().lower()
        if normalized_game not in GAME_LABELS:
            raise ValueError(f"不支持的游戏类型：{game_type}")

        normalized_outcome = str(outcome or "").strip().lower()
        if normalized_outcome not in _VALID_OUTCOMES:
            raise ValueError(f"无效的对局结果：{outcome}")

        current = time.time() if now is None else float(now)
        cleaned_name = str(display_name or "").strip()[:40]
        flags = _normalize_flags(special_flags)
        flags |= _extract_meta_flags(normalized_game, normalized_outcome, meta)

        with self._lock:
            record = self._players.get(normalized_qq)
            if record is None:
                record = _empty_player_record(cleaned_name)
                self._players[normalized_qq] = record
            elif cleaned_name:
                record["display_name"] = cleaned_name

            record["total_games"] = int(record.get("total_games") or 0) + 1
            record["last_played_at"] = current
            if normalized_outcome == "win":
                record["total_wins"] = int(record.get("total_wins") or 0) + 1
                record["current_win_streak"] = (
                    int(record.get("current_win_streak") or 0) + 1
                )
                record["best_win_streak"] = max(
                    int(record.get("best_win_streak") or 0),
                    record["current_win_streak"],
                )
            elif normalized_outcome == "loss":
                record["total_losses"] = int(record.get("total_losses") or 0) + 1
                record["current_win_streak"] = 0
            else:
                record["total_draws"] = int(record.get("total_draws") or 0) + 1
                record["current_win_streak"] = 0

            per_game = record.setdefault("per_game", {})
            game_entry = per_game.get(normalized_game)
            if not isinstance(game_entry, dict):
                game_entry = _empty_game_stats()
                per_game[normalized_game] = game_entry

            game_entry["played"] = int(game_entry.get("played") or 0) + 1
            game_entry["last_result"] = normalized_outcome
            game_entry["last_played_at"] = current
            if normalized_outcome == "win":
                game_entry["wins"] = int(game_entry.get("wins") or 0) + 1
                game_entry["current_streak"] = (
                    int(game_entry.get("current_streak") or 0) + 1
                )
                game_entry["best_streak"] = max(
                    int(game_entry.get("best_streak") or 0),
                    game_entry["current_streak"],
                )
            elif normalized_outcome == "loss":
                game_entry["losses"] = int(game_entry.get("losses") or 0) + 1
                game_entry["current_streak"] = 0
            else:
                game_entry["draws"] = int(game_entry.get("draws") or 0) + 1
                game_entry["current_streak"] = 0

            unlocked_map = record.setdefault("badges", {})
            newly_unlocked: list[dict[str, Any]] = []
            for badge in BADGE_DEFINITIONS:
                if badge.id in unlocked_map:
                    continue
                if badge.check(record, flags):
                    unlocked_map[badge.id] = current
                    newly_unlocked.append(
                        {
                            "id": badge.id,
                            "name": badge.name,
                            "desc": badge.desc,
                            "icon": badge.icon,
                            "tier": badge.tier,
                            "unlocked": True,
                            "unlocked_at": current,
                        }
                    )

            self._evict_overflow()
            self._save()
            return newly_unlocked

    def record_result(
        self,
        qq: Any,
        display_name: str,
        game_type: str,
        outcome: str,
        *,
        special_flags: Iterable[str] | Mapping[str, Any] | None = None,
        meta: Mapping[str, Any] | None = None,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Alias for ``record_match(...)`` accepting optional structured ``meta``."""
        return self.record_match(
            qq,
            display_name,
            game_type,
            outcome,
            special_flags=special_flags,
            meta=meta,
            now=now,
        )

    def get_profile(self, qq: Any, *, display_name: str = "") -> dict[str, Any]:
        """Return a JSON-ready career profile without exposing raw QQ numbers."""
        normalized_qq = normalize_qq(qq)
        if not normalized_qq:
            return self._build_profile(_empty_player_record(), bound=False)

        with self._lock:
            record = self._players.get(normalized_qq)
            if record is None:
                return self._build_profile(
                    _empty_player_record(display_name),
                    bound=True,
                )
            return self._build_profile(
                record,
                bound=True,
                fallback_name=display_name,
            )

    def format_qq_summary(self, qq: Any, *, display_name: str = "") -> str:
        """Render a concise plain-text Chinese career summary for `/game 战绩`."""
        normalized_qq = normalize_qq(qq)
        if not normalized_qq:
            return "暂未识别到已绑定的 QQ 身份，无法查询个人战绩。"

        profile = self.get_profile(normalized_qq, display_name=display_name)
        name = profile["display_name"] or str(display_name or "").strip() or "玩家"
        total_games = int(profile["total_games"])
        total_badges = int(profile["total_badge_count"])
        unlocked_count = int(profile["unlocked_badge_count"])

        if total_games <= 0:
            return (
                f"🎮 个人游戏档案（{name}）\n"
                "还没有记录到已完成的对局呢，快和 Bot 开一局新游戏吧！\n"
                f"🏅 成就进度：0 / {total_badges}"
            )

        lines: list[str] = [
            f"🎮 个人游戏档案（{name}）",
            (
                f"总计：{total_games} 局｜"
                f"{profile['total_wins']} 胜 {profile['total_losses']} 负 {profile['total_draws']} 平｜"
                f"胜率 {profile['win_rate']:.1f}%"
            ),
            (
                f"连胜：当前 {profile['current_win_streak']} 连胜｜"
                f"最高 {profile['best_win_streak']} 连胜｜"
                f"已玩 {profile['distinct_games_played']} / {len(ALL_GAME_TYPES)} 种游戏"
            ),
        ]

        played_games = sorted(
            (
                entry
                for entry in profile["per_game"].values()
                if int(entry["played"]) > 0
            ),
            key=lambda item: (int(item["played"]), int(item["wins"])),
            reverse=True,
        )
        if played_games:
            lines.append("常玩战绩：")
            for entry in played_games[:5]:
                detail = f"{entry['wins']} 胜 {entry['losses']} 负"
                if int(entry["draws"]) > 0:
                    detail += f" {entry['draws']} 平"
                lines.append(
                    f"· {entry['label']}：{entry['played']} 局（{detail}）"
                )

        unlocked_names = [
            str(item["name"])
            for item in profile["badges"]
            if item["unlocked"]
        ]
        if unlocked_names:
            preview = "、".join(unlocked_names[:8])
            suffix = (
                f" 等 {len(unlocked_names)} 枚"
                if len(unlocked_names) > 8
                else ""
            )
            lines.append(
                f"🏅 成就徽章（{unlocked_count} / {total_badges}）：{preview}{suffix}"
            )
        else:
            lines.append(f"🏅 成就徽章：0 / {total_badges}（继续加油解锁第一枚！）")

        return "\n".join(lines)

    def _build_profile(
        self,
        record: dict[str, Any],
        *,
        bound: bool,
        fallback_name: str = "",
    ) -> dict[str, Any]:
        total_games = int(record.get("total_games") or 0)
        total_wins = int(record.get("total_wins") or 0)
        total_losses = int(record.get("total_losses") or 0)
        total_draws = int(record.get("total_draws") or 0)
        win_rate = (
            min(100.0, max(0.0, round((total_wins / total_games) * 100.0, 1)))
            if total_games > 0
            else 0.0
        )

        raw_per_game = record.get("per_game")
        per_game_map = raw_per_game if isinstance(raw_per_game, dict) else {}
        per_game_out: dict[str, dict[str, Any]] = {}
        distinct_played = 0
        for game_type in ALL_GAME_TYPES:
            src = per_game_map.get(game_type)
            entry = src if isinstance(src, dict) else {}
            played = int(entry.get("played") or 0)
            if played > 0:
                distinct_played += 1
            per_game_out[game_type] = {
                "game_type": game_type,
                "label": GAME_LABELS[game_type],
                "played": played,
                "wins": int(entry.get("wins") or 0),
                "losses": int(entry.get("losses") or 0),
                "draws": int(entry.get("draws") or 0),
                "best_streak": int(entry.get("best_streak") or 0),
                "last_result": str(entry.get("last_result") or ""),
                "last_played_at": float(entry.get("last_played_at") or 0.0),
            }

        raw_badges = record.get("badges")
        unlocked_map = raw_badges if isinstance(raw_badges, dict) else {}
        badges_out: list[dict[str, Any]] = []
        unlocked_count = 0
        for badge in BADGE_DEFINITIONS:
            is_unlocked = badge.id in unlocked_map
            if is_unlocked:
                unlocked_count += 1
            badges_out.append(
                {
                    "id": badge.id,
                    "name": badge.name,
                    "desc": badge.desc,
                    "icon": badge.icon,
                    "tier": badge.tier,
                    "unlocked": is_unlocked,
                    "unlocked_at": (
                        float(unlocked_map[badge.id]) if is_unlocked else 0.0
                    ),
                }
            )

        name = str(record.get("display_name") or "").strip() or str(
            fallback_name or ""
        ).strip()[:40]
        return {
            "bound": bound,
            "display_name": name,
            "total_games": total_games,
            "total_wins": total_wins,
            "total_losses": total_losses,
            "total_draws": total_draws,
            "win_rate": win_rate,
            "current_win_streak": int(record.get("current_win_streak") or 0),
            "best_win_streak": int(record.get("best_win_streak") or 0),
            "distinct_games_played": distinct_played,
            "last_played_at": float(record.get("last_played_at") or 0.0),
            "per_game": per_game_out,
            "badges": badges_out,
            "unlocked_badge_count": unlocked_count,
            "total_badge_count": len(BADGE_DEFINITIONS),
        }

    def _evict_overflow(self) -> None:
        if len(self._players) <= self.max_players:
            return
        ordered = sorted(
            self._players.items(),
            key=lambda item: float(item[1].get("last_played_at") or 0.0),
            reverse=True,
        )
        for key, _value in ordered[self.max_players :]:
            self._players.pop(key, None)

    def _load(self) -> dict[str, dict[str, Any]]:
        if not self.path.is_file():
            return {}
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            raw_players = (
                payload.get("players", {}) if isinstance(payload, dict) else {}
            )
            if not isinstance(raw_players, dict):
                raise ValueError("players 字段不是对象")
            sanitized: dict[str, dict[str, Any]] = {}
            for raw_qq, raw_rec in raw_players.items():
                qq = normalize_qq(raw_qq)
                if not qq or not isinstance(raw_rec, dict):
                    continue
                sanitized[qq] = self._sanitize_record(raw_rec)
            return sanitized
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("[GameCompanion] 读取个人战绩数据失败，已回退空档案: %s", exc)
            return {}

    def _sanitize_record(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        record = _empty_player_record(str(raw.get("display_name") or ""))
        record["total_wins"] = max(0, _safe_int(raw.get("total_wins")))
        record["total_losses"] = max(0, _safe_int(raw.get("total_losses")))
        record["total_draws"] = max(0, _safe_int(raw.get("total_draws")))
        record["total_games"] = max(
            max(0, _safe_int(raw.get("total_games"))),
            record["total_wins"] + record["total_losses"] + record["total_draws"],
        )
        record["current_win_streak"] = max(0, _safe_int(raw.get("current_win_streak")))
        record["best_win_streak"] = max(
            record["current_win_streak"],
            max(0, _safe_int(raw.get("best_win_streak"))),
        )
        record["last_played_at"] = max(0.0, _safe_float(raw.get("last_played_at")))

        raw_per_game = raw.get("per_game")
        if isinstance(raw_per_game, dict):
            per_game: dict[str, dict[str, Any]] = {}
            for game_type, raw_game in raw_per_game.items():
                if game_type not in GAME_LABELS or not isinstance(raw_game, dict):
                    continue
                entry = _empty_game_stats()
                entry["wins"] = max(0, _safe_int(raw_game.get("wins")))
                entry["losses"] = max(0, _safe_int(raw_game.get("losses")))
                entry["draws"] = max(0, _safe_int(raw_game.get("draws")))
                entry["played"] = max(
                    max(0, _safe_int(raw_game.get("played"))),
                    entry["wins"] + entry["losses"] + entry["draws"],
                )
                entry["current_streak"] = max(
                    0, _safe_int(raw_game.get("current_streak"))
                )
                entry["best_streak"] = max(
                    entry["current_streak"],
                    max(0, _safe_int(raw_game.get("best_streak"))),
                )
                last_result = str(raw_game.get("last_result") or "").strip().lower()
                entry["last_result"] = (
                    last_result if last_result in _VALID_OUTCOMES else ""
                )
                entry["last_played_at"] = max(
                    0.0, _safe_float(raw_game.get("last_played_at"))
                )
                per_game[game_type] = entry
            record["per_game"] = per_game

        raw_badges = raw.get("badges")
        if isinstance(raw_badges, dict):
            badges: dict[str, float] = {}
            for badge_id, unlocked_at in raw_badges.items():
                if badge_id in _BADGE_IDS:
                    badges[str(badge_id)] = max(0.0, _safe_float(unlocked_at))
            record["badges"] = badges

        return record

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(
            f".{self.path.name}.{secrets.token_hex(4)}.tmp"
        )
        payload = {
            "version": self.VERSION,
            "players": self._players,
        }
        try:
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            os.replace(temporary, self.path)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def _safe_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _safe_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
