"""Two-way chat-native Interactive Coupon Gacha & Pouch game (心动扭蛋券包).

Lives directly in everyday QQ / WeChat chat:
- Both User and Bot can pull playful interactive coupons via true random gacha
  with per-conversation soft pity (rare/SSR guaranteed every 5 draws, SSR pity at 10).
- Pulled or gifted coupons persist in each conversation's pouch under ``user`` or
  ``bot`` holder and can be redeemed anytime in normal chat with clear fulfillment hints.
- Custom coupons support strict private-chat scoping via ``private_targets``.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import random
import secrets
import threading
import time
from typing import Any, Literal, Mapping

from .chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

HolderKind = Literal["user", "bot"]
CouponRarity = Literal["common", "rare", "ssr"]

_MAX_CUSTOM_COUPONS = 100
_MAX_POUCHES = 160
_MAX_ITEMS_PER_POUCH = 100
_MAX_REDEEMED_HISTORY = 30
_RARE_PITY_THRESHOLD = 5
_SSR_PITY_THRESHOLD = 10

_RARITY_LABELS: dict[str, str] = {
    "common": "常规券",
    "rare": "稀有券",
    "ssr": "SSR 金券",
}

_RARITY_WEIGHTS: dict[str, int] = {
    "common": 62,
    "rare": 28,
    "ssr": 10,
}


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


BUILTIN_COUPONS: tuple[dict[str, Any], ...] = (
    # common (8)
    {
        "id": "cpn_nickname_10m",
        "name": "10分钟限定称呼券",
        "description": "指定一个可爱、霸气或搞笑的限定称呼，接下来 10 分钟（或 5 轮对话）对方必须乖乖按这个称呼聊天。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_praise_triple",
        "name": "花式夸夸三连券",
        "description": "兑现后立刻收获三条绝不重样、走心又不尬的专属花式夸奖！",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_night_story",
        "name": "深夜点歌/故事券",
        "description": "随时召唤对方推荐一首贴合此刻心情的歌，或即兴讲一段 100 字以内的暖心/奇幻小故事。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_rainbow_crit",
        "name": "彩虹屁暴击券",
        "description": "不管刚才在聊什么，亮出此券立刻触发一段高浓度、高情绪价值的专属彩虹屁暴击。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_comfort_pat",
        "name": "无条件顺毛安慰券",
        "description": "累了、烦了或者单纯想被哄时随时亮出，立刻获得温柔顺毛、打气和情绪补给。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_cute_suffix",
        "name": "限定口癖体验券",
        "description": "给对方指定一个无害可爱的句尾口癖（如「喵~」「咕」「desu」），持续 3 轮对话。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_truth_card",
        "name": "真心话直球券",
        "description": "可以向对方提出一个轻松友善的真心话问题，对方必须认真走心作答，不准敷衍糊弄。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_meal_decider",
        "name": "今日吃喝拍板券",
        "description": "犯选择困难症时亮出此券，由对方全权拍板一套今日饮品/加餐推荐并给足仪式感理由。",
        "rarity": "common",
        "builtin": True,
        "enabled": True,
    },
    # rare (5)
    {
        "id": "cpn_mini_theater",
        "name": "今晚小剧场钦定券",
        "description": "由持券人钦定舞台场景和角色设定，立刻和对方在聊天里开演 3 到 5 轮专属小剧场！",
        "rarity": "rare",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_coquetry_shield",
        "name": "免罪撒娇金牌",
        "description": "偶尔说错话、小偷懒或嘴硬傲娇时直接亮出金牌，立刻免罪过关并附赠温柔摸头一次。",
        "rarity": "rare",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_reverse_boss",
        "name": "反客为主指挥券",
        "description": "本轮由持券人当总导演，对方必须配合完成一个轻松有趣的聊天小企划或主题互动。",
        "rarity": "rare",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_custom_letter",
        "name": "专属早晚安定制券",
        "description": "兑换一段结合近期聊天回忆的独家定制早安或晚安小作文，字字专属不套模板。",
        "rarity": "rare",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_debate_win",
        "name": "斗嘴自动获胜券",
        "description": "闲聊抬杠或辩论时亮出此券，对方必须立刻举白旗服软并夸一句「还是你有道理」。",
        "rarity": "rare",
        "builtin": True,
        "enabled": True,
    },
    # ssr (3)
    {
        "id": "cpn_mystery_wish",
        "name": "神秘愿望实现券",
        "description": "【SSR】在轻松友善的聊天互动范围内，向对方许下一个专属小愿望，对方全力配合实现！",
        "rarity": "ssr",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_vip_day",
        "name": "今日头号偏爱通行证",
        "description": "【SSR】今天一整天解锁头号偏爱 Buff：聊天优先顺着你、双倍夸夸与专属彩蛋呼应。",
        "rarity": "ssr",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "cpn_golden_encore",
        "name": "双倍心动复刻金券",
        "description": "【SSR】可将任意一张心仪的常规/稀有互动券升级为豪华加长版，立刻加倍兑现一次！",
        "rarity": "ssr",
        "builtin": True,
        "enabled": True,
    },
)


class CouponPouchGame(BaseChatGame):
    """Chat-native two-way gacha coupon pouch with pity counter and private scoping."""

    descriptor = ChatGameDescriptor(
        game_id="coupon_pouch",
        name="心动扭蛋券包",
        tagline="扭蛋抽趣味互动券存进券包，随时亮券兑现专属互动权益",
        description=(
            "支持用户与 Bot 双向抽扭蛋券、互相赠券与随时亮券兑现。"
            "内置 5 抽保底稀有 / 10 抽保底 SSR 软保底机制，支持自定义专属私聊限定券。"
        ),
        category="reward_gacha",
        icon="ticket",
        tool_name="game_companion_chat_game",
        commands=("/game 扭蛋", "/game 券包", "/game 用券"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(self, storage_path: Path) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        path = Path(storage_path)
        self.storage_path = path / "coupon_pouch.json" if path.is_dir() else path

        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: deepcopy(item) for item in BUILTIN_COUPONS
        }
        self._custom_coupons: dict[str, dict[str, Any]] = {}
        self._pouches: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_draws": 0,
            "ssr_draws": 0,
            "rare_draws": 0,
            "total_redeemed": 0,
            "total_granted": 0,
        }
        self._load()

    # ------------------------------------------------------------------
    # Custom coupon CRUD & catalog visibility
    # ------------------------------------------------------------------

    def _validate_custom_coupon(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义互动券定义必须是对象。")
        name = _clean(raw.get("name"), 40)
        if not name:
            raise ValueError("互动券名称不能为空（1-40 字）。")
        description = _clean(raw.get("description"), 200) or "自定义专属互动权益券"
        rarity = str(raw.get("rarity") or "common").strip().lower()
        if rarity not in _RARITY_LABELS:
            raise ValueError("稀有度仅支持 common / rare / ssr。")
        raw_id = _clean(raw.get("id") or raw.get("coupon_id"), 48)
        coupon_id = raw_id or f"cc_{secrets.token_hex(4)}"
        if coupon_id in self._builtin_by_id:
            raise ValueError(f"自定义券 ID「{coupon_id}」与内置券冲突，请换一个 ID。")
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        return {
            "id": coupon_id,
            "name": name,
            "description": description,
            "rarity": rarity,
            "rarity_label": _RARITY_LABELS[rarity],
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_coupon(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        item = self._validate_custom_coupon(raw)
        cid = item["id"]
        with self._lock:
            if cid not in self._custom_coupons and len(self._custom_coupons) >= _MAX_CUSTOM_COUPONS:
                raise ValueError(f"自定义互动券数量已达上限（{_MAX_CUSTOM_COUPONS} 张）。")
            self._custom_coupons[cid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_coupon(self, coupon_id: str) -> bool:
        cid = str(coupon_id or "").strip()
        with self._lock:
            if cid not in self._custom_coupons:
                raise ValueError(f"找不到自定义互动券：{cid}")
            del self._custom_coupons[cid]
            self._save_locked()
            return True

    def catalog(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        """Return enabled coupons visible to ``conv`` (private-scoped coupons never leak)."""
        with self._lock:
            out: list[dict[str, Any]] = []
            for item in BUILTIN_COUPONS:
                copied = deepcopy(item)
                copied["rarity_label"] = _RARITY_LABELS[copied["rarity"]]
                copied["private_targets"] = []
                out.append(copied)
            for item in self._custom_coupons.values():
                if item.get("enabled", True) is False:
                    continue
                if not is_target_visible(item.get("private_targets"), conv):
                    continue
                copied = deepcopy(item)
                copied["rarity_label"] = _RARITY_LABELS.get(copied["rarity"], "常规券")
                out.append(copied)
            return out

    # ------------------------------------------------------------------
    # Pouch helpers & gacha mechanics
    # ------------------------------------------------------------------

    def _get_or_create_pouch_locked(self, conv: ChatConversation) -> dict[str, Any]:
        conv_key = conv.canonical_key
        pouch = self._pouches.get(conv_key)
        if pouch is None:
            pouch = {
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "pity_rare": 0,
                "pity_ssr": 0,
                "total_draws": 0,
                "items": [],
                "redeemed": [],
                "updated_at": round(time.time(), 3),
            }
            self._pouches[conv_key] = pouch
        else:
            pouch["conversation_label"] = conv.display_label
        return pouch

    def _roll_one_coupon_locked(
        self,
        pouch: dict[str, Any],
        visible: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], bool]:
        """Roll one coupon using rarity weights + soft/hard pity. Returns (coupon, triggered_pity)."""
        by_rarity: dict[str, list[dict[str, Any]]] = {"common": [], "rare": [], "ssr": []}
        for c in visible:
            by_rarity.setdefault(str(c.get("rarity") or "common"), []).append(c)

        pity_rare = int(pouch.get("pity_rare", 0))
        pity_ssr = int(pouch.get("pity_ssr", 0))
        triggered_pity = False

        # Hard SSR pity at 10th draw without SSR; rare/SSR guarantee every 5th draw.
        if pity_ssr + 1 >= _SSR_PITY_THRESHOLD and by_rarity["ssr"]:
            chosen_rarity = "ssr"
            triggered_pity = True
        elif pity_rare + 1 >= _RARE_PITY_THRESHOLD and (by_rarity["rare"] or by_rarity["ssr"]):
            # Guarantee at least rare; still allow natural SSR upgrade.
            ssr_chance = _RARITY_WEIGHTS["ssr"] + max(0, pity_ssr - 5) * 10
            if by_rarity["ssr"] and self._rng.randint(1, 100) <= min(85, ssr_chance):
                chosen_rarity = "ssr"
            elif by_rarity["rare"]:
                chosen_rarity = "rare"
            else:
                chosen_rarity = "ssr"
            triggered_pity = True
        else:
            # Soft SSR pity ramp starting from draw 8 (pity_ssr >= 7).
            ssr_bonus = max(0, pity_ssr - 6) * 15
            w_ssr = (_RARITY_WEIGHTS["ssr"] + ssr_bonus) if by_rarity["ssr"] else 0
            w_rare = _RARITY_WEIGHTS["rare"] if by_rarity["rare"] else 0
            w_common = _RARITY_WEIGHTS["common"] if by_rarity["common"] else 0
            total = w_ssr + w_rare + w_common
            if total <= 0:
                chosen_rarity = "common"
            else:
                roll = self._rng.randint(1, total)
                if roll <= w_ssr:
                    chosen_rarity = "ssr"
                elif roll <= w_ssr + w_rare:
                    chosen_rarity = "rare"
                else:
                    chosen_rarity = "common"

        bucket = by_rarity.get(chosen_rarity) or visible
        picked = self._rng.choice(bucket)
        actual_rarity = str(picked.get("rarity") or "common")

        if actual_rarity == "ssr":
            pouch["pity_ssr"] = 0
            pouch["pity_rare"] = 0
            self._stats["ssr_draws"] += 1
        elif actual_rarity == "rare":
            pouch["pity_rare"] = 0
            pouch["pity_ssr"] = pity_ssr + 1
            self._stats["rare_draws"] += 1
        else:
            pouch["pity_rare"] = pity_rare + 1
            pouch["pity_ssr"] = pity_ssr + 1

        pouch["total_draws"] = int(pouch.get("total_draws", 0)) + 1
        self._stats["total_draws"] += 1
        return picked, triggered_pity

    def draw(
        self,
        conv: ChatConversation,
        *,
        holder: str = "user",
        count: int = 1,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Draw 1-5 random gacha coupons and store them in the conversation pouch."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_holder: HolderKind = "bot" if str(holder or "").strip().lower() == "bot" else "user"
        try:
            draw_count = max(1, min(int(count), 5))
        except (TypeError, ValueError):
            draw_count = 1
        ts = float(time.time() if now is None else now)

        with self._lock:
            visible = self.catalog(conv)
            if not visible:
                raise ValueError("当前会话没有可用的扭蛋券池。")
            pouch = self._get_or_create_pouch_locked(conv)
            drawn_items: list[dict[str, Any]] = []
            for _ in range(draw_count):
                picked, triggered_pity = self._roll_one_coupon_locked(pouch, visible)
                rarity = str(picked.get("rarity") or "common")
                entry = {
                    "coupon_uid": f"cpn-{secrets.token_hex(4)}",
                    "coupon_id": str(picked["id"]),
                    "name": str(picked["name"]),
                    "rarity": rarity,
                    "rarity_label": _RARITY_LABELS.get(rarity, "常规券"),
                    "description": str(picked["description"]),
                    "holder": norm_holder,
                    "obtained_at": round(ts, 3),
                    "source": "gacha",
                    "pity_triggered": triggered_pity,
                }
                pouch["items"].append(entry)
                drawn_items.append(deepcopy(entry))

            if len(pouch["items"]) > _MAX_ITEMS_PER_POUCH:
                del pouch["items"][:-_MAX_ITEMS_PER_POUCH]
            pouch["updated_at"] = round(ts, 3)
            self._enforce_pouch_cap_locked()
            self._save_locked()

            has_ssr = any(i["rarity"] == "ssr" for i in drawn_items)
            holder_text = "Bot 自己" if norm_holder == "bot" else "对方"
            narration_hint = (
                f"刚刚为{holder_text}扭出了 {draw_count} 张互动券"
                + ("（出金 SSR 啦！）" if has_ssr else "")
                + "！请用日常人设口吻生动播报抽到的券名与效果，顺手提一句已经存进券包，随时可以说「用某某券」来兑现。"
            )
            return {
                "holder": norm_holder,
                "count": draw_count,
                "drawn": drawn_items,
                "has_ssr": has_ssr,
                "pity_rare": int(pouch["pity_rare"]),
                "pity_ssr": int(pouch["pity_ssr"]),
                "ssr_pity_remaining": max(0, _SSR_PITY_THRESHOLD - int(pouch["pity_ssr"])),
                "pouch_count": len(pouch["items"]),
                "narration_hint": narration_hint,
            }

    def list_pouch(
        self,
        conv: ChatConversation,
        *,
        holder: str = "all",
    ) -> dict[str, Any]:
        """List unredeemed coupons and recent redemptions for ``conv``."""
        norm_holder = str(holder or "all").strip().lower()
        if norm_holder not in {"all", "user", "bot"}:
            norm_holder = "all"
        with self._lock:
            pouch = self._pouches.get(conv.canonical_key)
            if pouch is None:
                return {
                    "enabled": self.enabled,
                    "holder": norm_holder,
                    "items": [],
                    "total_count": 0,
                    "user_count": 0,
                    "bot_count": 0,
                    "pity_rare": 0,
                    "pity_ssr": 0,
                    "ssr_pity_remaining": _SSR_PITY_THRESHOLD,
                    "recent_redeemed": [],
                }
            all_items = list(pouch.get("items") or ())
            filtered = [
                deepcopy(item)
                for item in all_items
                if norm_holder == "all" or item.get("holder") == norm_holder
            ]
            recent_redeemed = [
                deepcopy(r)
                for r in list(pouch.get("redeemed") or ())[-10:]
                if norm_holder == "all" or r.get("holder") == norm_holder
            ]
            recent_redeemed.reverse()
            return {
                "enabled": self.enabled,
                "holder": norm_holder,
                "items": filtered,
                "total_count": len(filtered),
                "user_count": sum(1 for i in all_items if i.get("holder") == "user"),
                "bot_count": sum(1 for i in all_items if i.get("holder") == "bot"),
                "pity_rare": int(pouch.get("pity_rare", 0)),
                "pity_ssr": int(pouch.get("pity_ssr", 0)),
                "ssr_pity_remaining": max(
                    0, _SSR_PITY_THRESHOLD - int(pouch.get("pity_ssr", 0))
                ),
                "recent_redeemed": recent_redeemed,
            }

    def redeem(
        self,
        conv: ChatConversation,
        query: str,
        *,
        holder: str = "user",
        note: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Redeem a coupon by UID or partial name from ``holder``'s pouch."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        q = _clean(query, 80).lower()
        if not q:
            raise ValueError("请告诉我要兑现哪一张券（券名关键词或券编号）。")
        norm_holder: HolderKind = "bot" if str(holder or "").strip().lower() == "bot" else "user"
        clean_note = _clean(note, 160)
        ts = float(time.time() if now is None else now)

        with self._lock:
            pouch = self._pouches.get(conv.canonical_key)
            items = list(pouch.get("items") or ()) if pouch is not None else []
            holder_indices = [
                idx for idx, item in enumerate(items) if item.get("holder") == norm_holder
            ]
            if not holder_indices:
                side_label = "Bot" if norm_holder == "bot" else "你"
                raise ValueError(f"{side_label}的券包目前是空的，先抽几发扭蛋吧！")

            matched_idx: int | None = None
            # 1. Exact coupon_uid match
            for idx in holder_indices:
                if str(items[idx].get("coupon_uid") or "").lower() == q:
                    matched_idx = idx
                    break
            # 2. Exact name or coupon_id match
            if matched_idx is None:
                for idx in holder_indices:
                    it = items[idx]
                    if str(it.get("name") or "").lower() == q or str(it.get("coupon_id") or "").lower() == q:
                        matched_idx = idx
                        break
            # 3. Substring match on name or uid
            if matched_idx is None:
                for idx in holder_indices:
                    it = items[idx]
                    if q in str(it.get("name") or "").lower() or q in str(it.get("coupon_uid") or "").lower():
                        matched_idx = idx
                        break

            if matched_idx is None:
                avail = "、".join(
                    dict.fromkeys(str(items[i].get("name") or "") for i in holder_indices)
                )
                raise ValueError(f"券包里找不到匹配「{query}」的券；当前可用：{avail}")

            assert pouch is not None
            consumed = pouch["items"].pop(matched_idx)
            record = {
                **deepcopy(consumed),
                "redeemed_at": round(ts, 3),
                "note": clean_note,
            }
            redeemed_log = pouch.setdefault("redeemed", [])
            redeemed_log.append(record)
            if len(redeemed_log) > _MAX_REDEEMED_HISTORY:
                del redeemed_log[:-_MAX_REDEEMED_HISTORY]
            pouch["updated_at"] = round(ts, 3)
            self._stats["total_redeemed"] += 1
            self._save_locked()

            remaining_for_holder = sum(
                1 for i in pouch["items"] if i.get("holder") == norm_holder
            )
            if norm_holder == "bot":
                narration_hint = (
                    f"你（Bot）刚刚亮出了自己券包里的「{record['name']}」（{record['description']}）！"
                    "请用你的日常人设自然得意地宣布使用这张券，并引导对方配合兑现。"
                )
            else:
                extra = f"（对方附言：{clean_note}）" if clean_note else ""
                narration_hint = (
                    f"对方刚刚兑现了「{record['name']}」{extra}！券面效果：{record['description']}。"
                    "请立刻用你平时的聊天人设认真、热情地兑现这张券的效果，不要敷衍跳过！"
                )
            return {
                "redeemed": record,
                "remaining_count": remaining_for_holder,
                "narration_hint": narration_hint,
            }

    def grant(
        self,
        conv: ChatConversation,
        coupon_id_or_name: str,
        *,
        holder: str = "user",
        custom_desc: str = "",
        rarity: str = "rare",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Directly gift a catalog or custom ad-hoc coupon into ``holder``'s pouch."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        q = _clean(coupon_id_or_name, 64)
        if not q:
            raise ValueError("请填写要赠送的互动券 ID 或名称。")
        norm_holder: HolderKind = "bot" if str(holder or "").strip().lower() == "bot" else "user"
        norm_rarity = str(rarity or "rare").strip().lower()
        if norm_rarity not in _RARITY_LABELS:
            norm_rarity = "rare"
        ts = float(time.time() if now is None else now)

        with self._lock:
            matched: dict[str, Any] | None = None
            q_low = q.lower()
            for pool in (list(BUILTIN_COUPONS), list(self._custom_coupons.values())):
                for item in pool:
                    if str(item["id"]).lower() == q_low or str(item["name"]).lower() == q_low:
                        matched = item
                        break
                if matched is not None:
                    break

            if matched is not None:
                coupon_id = str(matched["id"])
                name = str(matched["name"])
                eff_rarity = str(matched.get("rarity") or norm_rarity)
                desc = _clean(custom_desc, 200) or str(matched["description"])
            else:
                coupon_id = f"gift_{secrets.token_hex(3)}"
                name = q[:40]
                eff_rarity = norm_rarity
                desc = _clean(custom_desc, 200) or "专属赠礼互动券，随时可亮出兑现！"

            pouch = self._get_or_create_pouch_locked(conv)
            entry = {
                "coupon_uid": f"cpn-{secrets.token_hex(4)}",
                "coupon_id": coupon_id,
                "name": name,
                "rarity": eff_rarity,
                "rarity_label": _RARITY_LABELS.get(eff_rarity, "稀有券"),
                "description": desc,
                "holder": norm_holder,
                "obtained_at": round(ts, 3),
                "source": "grant",
                "pity_triggered": False,
            }
            pouch["items"].append(entry)
            if len(pouch["items"]) > _MAX_ITEMS_PER_POUCH:
                del pouch["items"][:-_MAX_ITEMS_PER_POUCH]
            pouch["updated_at"] = round(ts, 3)
            self._stats["total_granted"] += 1
            self._enforce_pouch_cap_locked()
            self._save_locked()
            return {
                "granted": deepcopy(entry),
                "holder": norm_holder,
                "pouch_count": len(pouch["items"]),
            }

    def remove_pouch_item(self, conversation_key: str, coupon_uid: str) -> bool:
        key = str(conversation_key or "").strip()
        uid = str(coupon_uid or "").strip()
        with self._lock:
            pouch = self._pouches.get(key)
            if pouch is None:
                return False
            before = len(pouch.get("items") or ())
            pouch["items"] = [
                i for i in (pouch.get("items") or ()) if str(i.get("coupon_uid") or "") != uid
            ]
            if len(pouch["items"]) == before:
                return False
            self._save_locked()
            return True

    # ------------------------------------------------------------------
    # Plain-text formatters for commands
    # ------------------------------------------------------------------

    @staticmethod
    def format_draw_text(result: Mapping[str, Any]) -> str:
        holder_label = "Bot" if result.get("holder") == "bot" else "你"
        lines = [f"🎟️ 为{holder_label}扭出 {result['count']} 张心动互动券："]
        for item in result.get("drawn") or ():
            tag = f"【{item.get('rarity_label', '常规券')}】"
            lines.append(f"  • {tag} {item['name']}（{item['coupon_uid']}）— {item['description']}")
        lines.append(
            f"已存入券包（距离 SSR 保底还差 {result.get('ssr_pity_remaining', 0)} 抽）。"
            "发 /game 券包 查看，或直接对 Bot 说「用某某券」兑现！"
        )
        return "\n".join(lines)

    @staticmethod
    def format_pouch_text(result: Mapping[str, Any]) -> str:
        items = result.get("items") or []
        if not items:
            return "🎟️ 当前券包空空如也，发 /game 扭蛋 抽几张心动互动券吧！"
        lines = [f"🎟️ 当前券包共有 {len(items)} 张未兑现互动券："]
        for item in items[:15]:
            side = "Bot持有" if item.get("holder") == "bot" else "你持有"
            lines.append(
                f"  • [{side}][{item.get('rarity_label', '常规券')}] {item['name']}（{item['coupon_uid']}）"
            )
        if len(items) > 15:
            lines.append(f"  ……还有 {len(items) - 15} 张未显示")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "pouch").strip().lower()
        if act == "draw":
            raw_count = params.get("count", 1)
            try:
                req_count = int(raw_count) if raw_count not in (None, "") else 1
            except (TypeError, ValueError):
                req_count = 1
            return self.draw(
                conv,
                holder=str(params.get("holder") or "user"),
                count=req_count,
            )
        if act == "pouch":
            return self.list_pouch(conv, holder=str(params.get("holder") or "all"))
        if act == "redeem":
            query = str(
                params.get("query")
                or params.get("coupon_uid")
                or params.get("name")
                or ""
            )
            return self.redeem(
                conv,
                query,
                holder=str(params.get("holder") or "user"),
                note=str(params.get("note") or ""),
            )
        if act == "catalog":
            coupons = self.catalog(conv)
            return {"coupons": coupons, "total": len(coupons)}
        raise ValueError(
            f"不支持的心动扭蛋券包操作：{action}（支持 draw / pouch / redeem / catalog）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "save_custom_coupon":
            item = self.save_custom_coupon(payload.get("coupon") or payload.get("item") or payload)
            return {"message": f"自定义互动券「{item['name']}」已保存", "coupon": item}
        if act == "delete_custom_coupon":
            cid = str(payload.get("id") or payload.get("coupon_id") or "").strip()
            self.delete_custom_coupon(cid)
            return {"message": f"已删除自定义互动券 {cid}"}
        if act == "grant_coupon":
            conv = ChatConversation.from_admin_target(
                session_id=str(payload.get("session_id") or ""),
                platform=str(payload.get("platform") or ""),
                group_id=str(payload.get("group_id") or ""),
                scope=str(payload.get("scope") or ""),
                sender_name=str(payload.get("sender_name") or ""),
            )
            res = self.grant(
                conv,
                str(
                    payload.get("coupon_id_or_name")
                    or payload.get("coupon_id")
                    or payload.get("name")
                    or ""
                ),
                holder=str(payload.get("holder") or "user"),
                custom_desc=str(payload.get("custom_desc") or payload.get("description") or ""),
                rarity=str(payload.get("rarity") or "rare"),
            )
            return {
                "message": f"已赠出「{res['granted']['name']}」到目标会话券包！",
                "result": res,
                "conversation": conv.to_meta(),
            }
        if act == "remove_pouch_item":
            key = str(payload.get("conversation_key") or "").strip()
            uid = str(payload.get("coupon_uid") or "").strip()
            removed = self.remove_pouch_item(key, uid)
            return {
                "message": "已移除该券包道具" if removed else "未找到对应的券包道具",
                "removed": removed,
            }
        raise ValueError(f"不支持的心动扭蛋券包管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            active_items = sum(len(p.get("items") or ()) for p in self._pouches.values())
            return {
                **self._stats,
                "active_pouches": len(self._pouches),
                "unredeemed_items": active_items,
                "builtin_coupons": len(BUILTIN_COUPONS),
                "custom_coupons": len(self._custom_coupons),
            }

    def admin_detail(self) -> dict[str, Any]:
        with self._lock:
            pouches = [
                {
                    "conversation_key": p["conversation_key"],
                    "conversation_label": p.get("conversation_label", p["conversation_key"]),
                    "pity_rare": int(p.get("pity_rare", 0)),
                    "pity_ssr": int(p.get("pity_ssr", 0)),
                    "total_draws": int(p.get("total_draws", 0)),
                    "items": deepcopy(p.get("items") or []),
                    "recent_redeemed": deepcopy(list(p.get("redeemed") or [])[-10:]),
                    "updated_at": p.get("updated_at", 0.0),
                }
                for p in sorted(
                    self._pouches.values(),
                    key=lambda item: float(item.get("updated_at", 0.0)),
                    reverse=True,
                )
            ]
            return {
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                },
                "stats": self.summary_stats(),
                "rarities": [
                    {"id": k, "label": v} for k, v in _RARITY_LABELS.items()
                ],
                "builtin_coupons": [
                    {
                        **deepcopy(c),
                        "rarity_label": _RARITY_LABELS[c["rarity"]],
                        "private_targets": [],
                    }
                    for c in BUILTIN_COUPONS
                ],
                "custom_coupons": [deepcopy(c) for c in self._custom_coupons.values()],
                "pouches": pouches,
            }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _enforce_pouch_cap_locked(self) -> None:
        if len(self._pouches) <= _MAX_POUCHES:
            return
        ordered = sorted(
            self._pouches.items(),
            key=lambda kv: float(kv[1].get("updated_at", 0.0)),
            reverse=True,
        )[:_MAX_POUCHES]
        self._pouches = dict(ordered)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_coupons"), dict):
            for cid, entry in raw["custom_coupons"].items():
                if not isinstance(entry, Mapping):
                    continue
                try:
                    norm = self._validate_custom_coupon({**entry, "id": cid})
                    self._custom_coupons[norm["id"]] = norm
                except Exception:
                    continue
        if isinstance(raw.get("pouches"), dict):
            for key, pouch in raw["pouches"].items():
                if isinstance(pouch, dict) and isinstance(pouch.get("items"), list):
                    self._pouches[str(key)] = pouch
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
                    "custom_coupons": self._custom_coupons,
                    "pouches": self._pouches,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
