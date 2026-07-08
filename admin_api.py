"""Web 管理后台 API 路由。

所有端点统一前缀 `/admin/api`，返回统一结构：
    {"code": 0, "data": ..., "msg": "success"}   成功
    {"code": <非0>, "data": null, "msg": "..."}  失败

除登录、健康检查外，所有端点都受 `verify_admin_token` 保护。

实现上不引入新逻辑，只把现有 manager 单例（stats_manager / auth_manager /
blacklist_manager / plugin_manager / framework_db）的能力映射成 HTTP 接口。
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from admin_server import fail, login, ok, verify_admin_token, is_admin_configured
from auth_manager import auth_manager
from blacklist_manager import blacklist_manager
from config import (
    ADMIN_PASSWORD,
    ADMIN_PORT,
    ADMIN_TOKEN_TTL,
    ADMIN_USERNAME,
    BOT_APPID,
    COMM_MODE,
    ENABLE_BLACKLIST,
    FULL_MESSAGE_MODE,
    HELP_PAGE_SIZE,
    HELP_SHOW_BUTTONS,
    STATS_MAX_MONTHS,
)
from framework_db import framework_db
from message import MessageSender
from plugins.plugin_manager import plugin_manager
from stats_manager import stats_manager

logger = logging.getLogger("admin_api")

router = APIRouter(prefix="/admin/api")


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str = Field(..., description="登录用户名")
    password: str = Field(..., description="登录密码")


class AddAdminRequest(BaseModel):
    user_id: str = Field(..., description="要添加为管理员的用户 openid（真实 ID）")


class RemoveAdminRequest(BaseModel):
    user_id: str = Field(..., description="要移除的管理员用户 openid")


class SetMaintenanceRequest(BaseModel):
    enabled: bool = Field(..., description="是否启用维护模式")


class BlacklistAddRequest(BaseModel):
    target_id: str = Field(..., description="要拉黑的真实 ID（用户 openid 或群 openid）")
    target_type: str = Field("user", description="user 或 group")
    reason: str = Field("", description="拉黑原因")
    expires_in: Optional[int] = Field(
        None, description="过期秒数；不填为永久。前端可传 3600/86400/604800/2592000"
    )


class BlacklistRemoveRequest(BaseModel):
    target_id: str = Field(..., description="要移除的真实 ID")


class BlacklistClearRequest(BaseModel):
    target_type: Optional[str] = Field(
        None, description="只清空某类型 (user/group)；不填清空全部"
    )


class MessagingSendRequest(BaseModel):
    target_type: str = Field("group", description="group 或 private")
    target_id: str = Field(..., description="真实群 openid 或用户 openid")
    msg_type: int = Field(0, description="0=文本, 2=markdown, 7=富媒体")
    content: str = Field("", description="文本内容（msg_type=0 时必填）")
    markdown: Optional[Dict[str, Any]] = Field(None, description="markdown 对象（msg_type=2）")
    keyboard: Optional[Dict[str, Any]] = Field(None, description="按钮键盘对象")
    msg_id: Optional[str] = Field(None, description="被动消息：要回复的消息 ID（群聊）")
    event_id: Optional[str] = Field(None, description="被动消息：前置事件 ID（私聊）")


class MenuConfigUpdateRequest(BaseModel):
    config: Dict[str, Any] = Field(..., description="完整的 menu_config.json 内容")


class MenuIntroUpdateRequest(BaseModel):
    intro: Dict[str, Any] = Field(..., description="完整的 menu_intro.json 内容")


class SetBotOpenidRequest(BaseModel):
    bot_openid: str = Field(..., description="机器人自身的 openid")


# ---------------------------------------------------------------------------
# 登录
# ---------------------------------------------------------------------------

@router.post("/login")
async def api_login(req: LoginRequest):
    """用户名密码登录，成功返回签名 token。"""
    if not is_admin_configured():
        return fail("管理后台未配置登录密码，请在 .env 中设置 ADMIN_PASSWORD", code=503, status_code=503)

    token = login(req.username, req.password)
    if not token:
        logger.warning(f"管理后台登录失败: username={req.username}")
        return fail("用户名或密码错误", code=401, status_code=401)

    logger.info(f"管理后台登录成功: username={req.username}")
    return ok({
        "token": token,
        "username": req.username,
        "expires_in": ADMIN_TOKEN_TTL,
    })


@router.get("/auth/info")
async def auth_info(_: dict = Depends(verify_admin_token)):
    """返回当前登录态信息（前端用于校验 token 是否仍有效）。"""
    return ok({
        "username": ADMIN_USERNAME,
        "expires_in": ADMIN_TOKEN_TTL,
    })


# ---------------------------------------------------------------------------
# 概览 / 仪表盘
# ---------------------------------------------------------------------------

def _load_display_id_maps() -> tuple[Dict[str, str], Dict[str, str]]:
    """一次性把 display_id_mappings 表读进内存字典，避免列表页 N 次查询。

    返回 (user_real→display, group_real→display)。
    """
    user_map: Dict[str, str] = {}
    group_map: Dict[str, str] = {}
    for row in framework_db.fetchall(
        "SELECT id_type, real_id, display_id FROM display_id_mappings"
    ):
        real_id = str(row["real_id"])
        display_id = str(row["display_id"])
        if str(row["id_type"]) == "users":
            user_map[real_id] = display_id
        else:
            group_map[real_id] = display_id
    return user_map, group_map


@router.get("/overview")
async def overview(_: dict = Depends(verify_admin_token)):
    """仪表盘概览：总量统计 + 群/用户计数 + 最活跃群/用户 Top5。"""
    usage = stats_manager.get_usage_stats()

    all_groups = stats_manager.get_all_groups()
    all_users = stats_manager.get_all_users()

    user_map, group_map = _load_display_id_maps()

    # 最活跃群组 Top5（转成展示 ID + 消息数）
    top_groups = [
        {"display_id": group_map.get(gid, gid), "real_id": gid, "messages": cnt}
        for gid, cnt in stats_manager.get_most_active_groups(5)
    ]
    top_users = [
        {"display_id": user_map.get(uid, uid), "real_id": uid, "messages": cnt}
        for uid, cnt in stats_manager.get_most_active_users(5)
    ]

    # 命令排行 Top8
    commands = usage.get("commands", {})
    top_commands = sorted(commands.items(), key=lambda x: x[1], reverse=True)[:8]
    top_commands_list = [
        {"command": cmd, "count": cnt} for cmd, cnt in top_commands
    ]

    return ok({
        "total_messages": usage.get("total_messages", 0),
        "command_messages": usage.get("command_messages", 0),
        "other_messages": usage.get("other_messages", 0),
        "group_count": len(all_groups),
        "user_count": len(all_users),
        "command_count": len(commands),
        "top_groups": top_groups,
        "top_users": top_users,
        "top_commands": top_commands_list,
    })


# ---------------------------------------------------------------------------
# 统计
# ---------------------------------------------------------------------------

@router.get("/stats/trend")
async def stats_trend(
    period: str = Query("daily", description="daily / weekly / monthly"),
    limit: int = Query(90, ge=1, le=400, description="返回最近多少个时段"),
    _: dict = Depends(verify_admin_token),
):
    """时间序列趋势：直接查 time_usage 表，按 period_key 倒序取最近 limit 个。"""
    if period not in ("daily", "weekly", "monthly"):
        return fail("period 只能是 daily/weekly/monthly", code=400)

    rows = framework_db.fetchall(
        """
        SELECT period_key, total_messages, command_messages, other_messages
        FROM time_usage
        WHERE period_type = ?
        ORDER BY period_key DESC
        LIMIT ?
        """,
        (period, limit),
    )
    # 倒序翻成正序（旧→新），便于前端折线图绘制
    points = [
        {
            "key": str(row["period_key"]),
            "total": int(row["total_messages"]),
            "command": int(row["command_messages"]),
            "other": int(row["other_messages"]),
        }
        for row in reversed(rows)
    ]
    return ok({"period": period, "points": points})


@router.get("/stats/period")
async def stats_period(
    period: str = Query(..., description="daily / weekly / monthly"),
    key: str = Query(..., description="时段键，如 2026-07-08 / 2026-W28 / 2026-07"),
    _: dict = Depends(verify_admin_token),
):
    """某一时段的统计详情（总量 + 命令分布 + 实体分布）。"""
    if period not in ("daily", "weekly", "monthly"):
        return fail("period 只能是 daily/weekly/monthly", code=400)

    bucket = stats_manager._get_period_stats(period, key)

    user_map, group_map = _load_display_id_maps()

    def _entity_list(counter: Dict[str, int], real_to_display: Dict[str, str], limit: int = 20):
        items = sorted(counter.items(), key=lambda x: x[1], reverse=True)[:limit]
        return [
            {"display_id": real_to_display.get(rid, rid), "real_id": rid, "messages": cnt}
            for rid, cnt in items
        ]

    return ok({
        "period": period,
        "key": key,
        "total": bucket.get("total", 0),
        "command_messages": bucket.get("command_messages", 0),
        "other_messages": bucket.get("other_messages", 0),
        "commands": bucket.get("commands", {}),
        "top_groups": _entity_list(bucket.get("groups", {}), group_map),
        "top_users": _entity_list(bucket.get("users", {}), user_map),
    })


@router.get("/stats/commands")
async def stats_commands(_: dict = Depends(verify_admin_token)):
    """命令使用排行（全量）。"""
    commands = stats_manager.get_command_stats()
    items = sorted(commands.items(), key=lambda x: x[1], reverse=True)
    return ok([
        {"command": cmd, "count": cnt} for cmd, cnt in items
    ])


# ---------------------------------------------------------------------------
# 群组
# ---------------------------------------------------------------------------

@router.get("/groups")
async def list_groups(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    keyword: str = Query("", description="按展示 ID 模糊搜索"),
    _: dict = Depends(verify_admin_token),
):
    """群组列表（分页，ID 走展示 ID）。"""
    all_groups = stats_manager.get_all_groups()  # Dict[real_id, dict]
    _, group_map = _load_display_id_maps()

    rows: List[Dict[str, Any]] = []
    for real_id, info in all_groups.items():
        display_id = group_map.get(real_id, real_id)
        if keyword and keyword.lower() not in display_id.lower():
            continue
        rows.append({
            "display_id": display_id,
            "real_id": real_id,
            "join_time": info.get("join_time"),
            "last_active": info.get("last_active"),
            "member_count": len(info.get("members", [])),
            "can_send_proactive_msg": info.get("can_send_proactive_msg", True),
        })

    # 按最近活跃倒序
    rows.sort(key=lambda x: x.get("last_active", 0), reverse=True)

    total = len(rows)
    start = (page - 1) * page_size
    end = start + page_size
    return ok({
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": rows[start:end],
    })


@router.get("/groups/{display_id}")
async def group_detail(display_id: str, _: dict = Depends(verify_admin_token)):
    """群详情：基本信息 + 成员列表（成员也转展示 ID）。"""
    real_id, id_type = stats_manager.get_real_id(display_id)
    if not real_id or id_type != "groups":
        return fail(f"找不到展示 ID 为 {display_id} 的群组", code=404, status_code=404)

    group = stats_manager.get_group(real_id)
    if not group:
        return fail("群组记录已不存在", code=404, status_code=404)

    user_map, _ = _load_display_id_maps()
    members = [
        {"display_id": user_map.get(uid, uid), "real_id": uid}
        for uid in group.get("members", [])
    ]

    # 该群的活跃度
    entity_row = framework_db.fetchone(
        """
        SELECT total_messages, command_messages, other_messages
        FROM entity_usage WHERE entity_type = 'group' AND entity_id = ?
        """,
        (real_id,),
    )

    return ok({
        "display_id": display_id,
        "real_id": real_id,
        "join_time": group.get("join_time"),
        "last_active": group.get("last_active"),
        "added_by": group.get("added_by"),
        "can_send_proactive_msg": group.get("can_send_proactive_msg", True),
        "members": members,
        "member_count": len(members),
        "usage": {
            "total_messages": int(entity_row["total_messages"]) if entity_row else 0,
            "command_messages": int(entity_row["command_messages"]) if entity_row else 0,
            "other_messages": int(entity_row["other_messages"]) if entity_row else 0,
        },
    })


# ---------------------------------------------------------------------------
# 用户
# ---------------------------------------------------------------------------

@router.get("/users")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    keyword: str = Query("", description="按展示 ID 或用户名模糊搜索"),
    _: dict = Depends(verify_admin_token),
):
    """用户列表（分页）。"""
    all_users = stats_manager.get_all_users()
    user_map, _ = _load_display_id_maps()

    rows: List[Dict[str, Any]] = []
    for real_id, info in all_users.items():
        display_id = user_map.get(real_id, real_id)
        username = info.get("username", "") or ""
        if keyword:
            hay = (display_id + " " + username).lower()
            if keyword.lower() not in hay:
                continue
        rows.append({
            "display_id": display_id,
            "real_id": real_id,
            "username": username,
            "avatar": info.get("avatar"),
            "first_seen": info.get("first_seen"),
            "last_active": info.get("last_active"),
            "is_friend": info.get("is_friend", True),
            "can_send_proactive_msg": info.get("can_send_proactive_msg", True),
            "group_count": len(info.get("groups", [])),
        })

    rows.sort(key=lambda x: x.get("last_active", 0), reverse=True)

    total = len(rows)
    start = (page - 1) * page_size
    end = start + page_size
    return ok({
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": rows[start:end],
    })


@router.get("/users/{display_id}")
async def user_detail(display_id: str, _: dict = Depends(verify_admin_token)):
    """用户详情：基本信息 + 所在群 + 用户名历史 + 活跃度。"""
    real_id, id_type = stats_manager.get_real_id(display_id)
    if not real_id or id_type != "users":
        return fail(f"找不到展示 ID 为 {display_id} 的用户", code=404, status_code=404)

    user = stats_manager.get_user(real_id)
    if not user:
        return fail("用户记录已不存在", code=404, status_code=404)

    _, group_map = _load_display_id_maps()
    groups = [
        {"display_id": group_map.get(gid, gid), "real_id": gid}
        for gid in user.get("groups", [])
    ]

    username_history = stats_manager.get_username_history(real_id)
    history = [
        {
            "name": h.get("name"),
            "first_seen": h.get("first_seen"),
            "last_active": h.get("last_active"),
        }
        for h in username_history
    ]

    entity_row = framework_db.fetchone(
        """
        SELECT total_messages, command_messages, other_messages
        FROM entity_usage WHERE entity_type = 'user' AND entity_id = ?
        """,
        (real_id,),
    )

    return ok({
        "display_id": display_id,
        "real_id": real_id,
        "username": user.get("username"),
        "avatar": user.get("avatar"),
        "first_seen": user.get("first_seen"),
        "last_active": user.get("last_active"),
        "is_friend": user.get("is_friend", True),
        "can_send_proactive_msg": user.get("can_send_proactive_msg", True),
        "groups": groups,
        "group_count": len(groups),
        "username_history": history,
        "usage": {
            "total_messages": int(entity_row["total_messages"]) if entity_row else 0,
            "command_messages": int(entity_row["command_messages"]) if entity_row else 0,
            "other_messages": int(entity_row["other_messages"]) if entity_row else 0,
        },
    })


# ---------------------------------------------------------------------------
# 管理员
# ---------------------------------------------------------------------------

@router.get("/admins")
async def list_admins(_: dict = Depends(verify_admin_token)):
    """管理员列表。"""
    return ok({"items": auth_manager.get_admins(), "count": len(auth_manager.get_admins())})


@router.post("/admins")
async def add_admin(req: AddAdminRequest, _: dict = Depends(verify_admin_token)):
    """添加管理员（参数为真实 openid）。"""
    user_id = req.user_id.strip()
    if not user_id:
        return fail("user_id 不能为空", code=400)
    # 同时把用户记录补进 stats_users（若不存在），便于在用户页看到
    try:
        stats_manager.add_user(user_id)
    except Exception as e:
        logger.warning(f"补充用户记录失败（不影响加管理员）: {e}")
    if auth_manager.add_admin(user_id):
        logger.info(f"管理后台添加管理员: {user_id}")
        return ok({"user_id": user_id}, msg="已添加管理员")
    return fail("该用户已是管理员或添加失败", code=400)


@router.delete("/admins")
async def remove_admin(req: RemoveAdminRequest, _: dict = Depends(verify_admin_token)):
    """移除管理员。"""
    user_id = req.user_id.strip()
    if not user_id:
        return fail("user_id 不能为空", code=400)
    if auth_manager.remove_admin(user_id):
        logger.info(f"管理后台移除管理员: {user_id}")
        return ok({"user_id": user_id}, msg="已移除管理员")
    return fail("该用户不是管理员或移除失败", code=400)


# ---------------------------------------------------------------------------
# 维护模式
# ---------------------------------------------------------------------------

@router.get("/maintenance")
async def maintenance_status(_: dict = Depends(verify_admin_token)):
    """获取维护模式状态。"""
    return ok({"enabled": auth_manager.is_maintenance_mode()})


@router.post("/maintenance")
async def set_maintenance(req: SetMaintenanceRequest, _: dict = Depends(verify_admin_token)):
    """开启 / 关闭维护模式。"""
    auth_manager.set_maintenance_mode(req.enabled)
    logger.info(f"管理后台设置维护模式: {req.enabled}")
    return ok({"enabled": req.enabled}, msg=f"维护模式已{'启用' if req.enabled else '关闭'}")


# ---------------------------------------------------------------------------
# 黑名单
# ---------------------------------------------------------------------------

@router.get("/blacklist")
async def blacklist_list(
    target_type: str = Query("user", description="user 或 group"),
    _: dict = Depends(verify_admin_token),
):
    """黑名单列表（按类型）。"""
    if target_type == "user":
        entries = blacklist_manager.list_users()
    elif target_type == "group":
        entries = blacklist_manager.list_groups()
    else:
        return fail("target_type 只能是 user 或 group", code=400)

    user_map, group_map = _load_display_id_maps()
    real_to_display = user_map if target_type == "user" else group_map

    items = []
    for entry in entries:
        d = entry.to_dict()
        d["display_id"] = real_to_display.get(entry.id, entry.id)
        items.append(d)
    return ok({"target_type": target_type, "items": items, "count": len(items)})


@router.get("/blacklist/stats")
async def blacklist_stats(_: dict = Depends(verify_admin_token)):
    """黑名单统计。"""
    return ok(blacklist_manager.get_stats())


@router.get("/blacklist/entry")
async def blacklist_entry(
    target_id: str = Query(..., description="真实 ID"),
    _: dict = Depends(verify_admin_token),
):
    """查询单个黑名单条目。"""
    entry = blacklist_manager.get_entry(target_id.strip())
    if not entry:
        return fail("该 ID 不在黑名单中", code=404, status_code=404)
    user_map, group_map = _load_display_id_maps()
    real_to_display = user_map if entry.type.value == "user" else group_map
    d = entry.to_dict()
    d["display_id"] = real_to_display.get(entry.id, entry.id)
    return ok(d)


@router.post("/blacklist")
async def blacklist_add(req: BlacklistAddRequest, _: dict = Depends(verify_admin_token)):
    """添加黑名单条目。"""
    target_id = req.target_id.strip()
    if not target_id:
        return fail("target_id 不能为空", code=400)
    if req.target_type not in ("user", "group"):
        return fail("target_type 只能是 user 或 group", code=400)

    expires_at = None
    if req.expires_in is not None and req.expires_in > 0:
        expires_at = (datetime.now() + timedelta(seconds=req.expires_in)).isoformat()

    added_by = "admin-web"
    if req.target_type == "user":
        ok_flag = blacklist_manager.add_user(target_id, req.reason, added_by, expires_at)
    else:
        ok_flag = blacklist_manager.add_group(target_id, req.reason, added_by, expires_at)

    if ok_flag:
        logger.info(f"管理后台拉黑 {req.target_type} {target_id}, 原因={req.reason}")
        return ok({"target_id": target_id, "expires_at": expires_at}, msg="已加入黑名单")
    return fail("该 ID 已在黑名单中", code=400)


@router.delete("/blacklist")
async def blacklist_remove(req: BlacklistRemoveRequest, _: dict = Depends(verify_admin_token)):
    """移除黑名单条目。"""
    target_id = req.target_id.strip()
    if not target_id:
        return fail("target_id 不能为空", code=400)
    entry = blacklist_manager.get_entry(target_id)
    if not entry:
        return fail("该 ID 不在黑名单中", code=404, status_code=404)

    if entry.type.value == "user":
        removed = blacklist_manager.remove_user(target_id)
    else:
        removed = blacklist_manager.remove_group(target_id)

    if removed:
        logger.info(f"管理后台移除黑名单 {target_id}")
        return ok({"target_id": target_id}, msg="已移出黑名单")
    return fail("移除失败", code=400)


@router.post("/blacklist/clear")
async def blacklist_clear(req: BlacklistClearRequest, _: dict = Depends(verify_admin_token)):
    """清空黑名单。"""
    if req.target_type:
        # 按类型清空：用 list + remove 逐条删（manager 未提供按类型批量清空）
        if req.target_type == "user":
            entries = blacklist_manager.list_users()
        elif req.target_type == "group":
            entries = blacklist_manager.list_groups()
        else:
            return fail("target_type 只能是 user 或 group", code=400)
        count = 0
        for entry in entries:
            if entry.type.value == "user":
                if blacklist_manager.remove_user(entry.id):
                    count += 1
            else:
                if blacklist_manager.remove_group(entry.id):
                    count += 1
        logger.info(f"管理后台按类型清空黑名单 {req.target_type}: {count} 条")
        return ok({"cleared": count}, msg=f"已清空 {count} 条")
    else:
        count = blacklist_manager.clear_all()
        logger.info(f"管理后台清空全部黑名单: {count} 条")
        return ok({"cleared": count}, msg=f"已清空 {count} 条")


# ---------------------------------------------------------------------------
# 插件
# ---------------------------------------------------------------------------

def _plugin_to_dict(plugin) -> Dict[str, Any]:
    """把 BasePlugin 实例序列化成前端可用的 dict。"""
    return {
        "name": plugin.__class__.__name__,
        "commands": list(getattr(plugin, "commands", []) or []),
        "command": getattr(plugin, "command", ""),
        "display_name": getattr(plugin, "get_display_name", lambda: getattr(plugin, "command", ""))(),
        "description": getattr(plugin, "description", ""),
        "is_builtin": bool(getattr(plugin, "is_builtin", False)),
        "hidden": bool(getattr(plugin, "hidden", False)),
        "category": getattr(plugin, "category", "其他"),
    }


def _category_tree_to_dict(tree: Dict) -> Dict[str, Any]:
    """把 build_category_tree 的嵌套结构转成可 JSON 序列化的结构。

    输入: {分类名: {"_self": [plugin...], "_children": {子分类: {...}}}}
    输出: {分类名: {"plugins": [...], "children": {子分类: {...}}}}
    """
    result: Dict[str, Any] = {}
    for name, node in tree.items():
        result[name] = {
            "plugins": [_plugin_to_dict(p) for p in node.get("_self", [])],
            "children": _category_tree_to_dict(node.get("_children", {})),
        }
    return result


@router.get("/plugins")
async def list_plugins(
    show_hidden: bool = Query(False, description="是否包含隐藏插件"),
    _: dict = Depends(verify_admin_token),
):
    """插件列表 + 分类树。"""
    plugins = plugin_manager.get_all_plugins()
    items = [_plugin_to_dict(p) for p in plugins if show_hidden or not getattr(p, "hidden", False)]
    tree = plugin_manager.build_category_tree(show_hidden=show_hidden)
    return ok({
        "items": items,
        "count": len(items),
        "category_tree": _category_tree_to_dict(tree),
    })


@router.post("/plugins/reload")
async def reload_plugins(_: dict = Depends(verify_admin_token)):
    """重载所有插件。"""
    try:
        # 在线程池里执行，避免阻塞事件循环（插件加载含磁盘 IO）
        await asyncio.to_thread(plugin_manager.load_plugins, "plugins")
        count = len(plugin_manager.get_all_plugins())
        logger.info(f"管理后台重载插件完成，共 {count} 个")
        return ok({"count": count}, msg=f"已重载 {count} 个插件")
    except Exception as e:
        logger.error(f"管理后台重载插件失败: {e}", exc_info=True)
        return fail(f"重载失败: {e}", code=500, status_code=500)


# ---------------------------------------------------------------------------
# 消息测试台
# ---------------------------------------------------------------------------

@router.post("/messaging/send")
async def messaging_send(req: MessagingSendRequest, _: dict = Depends(verify_admin_token)):
    """发送测试消息到指定群或私聊。

    requests.post 是同步阻塞调用，用 asyncio.to_thread 包装避免卡住事件循环。
    """
    target_id = req.target_id.strip()
    if not target_id:
        return fail("target_id 不能为空", code=400)

    try:
        if req.target_type == "group":
            # 群聊：send_group_message 只接受 (openid, msg_type, content)，
            # markdown/keyboard 等需塞进 message_content dict
            content: Any = req.content
            if req.msg_type == 2 and req.markdown:
                content = {
                    "content": req.content,
                    "msg_type": 2,
                    "markdown": req.markdown,
                }
                if req.keyboard:
                    content["keyboard"] = req.keyboard
            elif req.keyboard:
                content = {
                    "content": req.content,
                    "msg_type": req.msg_type,
                    "keyboard": req.keyboard,
                }
            if req.msg_id:
                # 被动消息：走 reply_message 路径
                result = await asyncio.to_thread(
                    MessageSender.reply_group_message,
                    target_id, req.msg_id, req.msg_type, content,
                )
            else:
                result = await asyncio.to_thread(
                    MessageSender.send_group_message,
                    target_id, req.msg_type, content,
                )
        elif req.target_type == "private":
            result = await asyncio.to_thread(
                MessageSender.send_private_message,
                target_id,
                req.content,
                req.msg_type,
                req.markdown,
                req.keyboard,
                None,  # ark
                None,  # media
                req.event_id,
            )
        else:
            return fail("target_type 只能是 group 或 private", code=400)

        logger.info(f"管理后台发送测试消息: type={req.target_type}, target={target_id}")
        return ok({"response": result}, msg="发送成功")
    except Exception as e:
        logger.error(f"管理后台发送测试消息失败: {e}", exc_info=True)
        return fail(f"发送失败: {e}", code=500, status_code=500)


# ---------------------------------------------------------------------------
# 菜单配置
# ---------------------------------------------------------------------------

def _menu_config_path() -> str:
    """menu_config.json 的绝对路径（与 plugin_manager 保持一致）。"""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "menu_config.json",
    )


def _menu_intro_path() -> str:
    """menu_intro.json 的绝对路径。"""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "menu_intro.json",
    )


@router.get("/menu/config")
async def menu_config_get(_: dict = Depends(verify_admin_token)):
    """读取 menu_config.json 原文。"""
    path = _menu_config_path()
    if not os.path.exists(path):
        return ok({"config": {}, "exists": False})
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return ok({"config": data, "exists": True})
    except Exception as e:
        return fail(f"读取失败: {e}", code=500, status_code=500)


@router.put("/menu/config")
async def menu_config_put(req: MenuConfigUpdateRequest, _: dict = Depends(verify_admin_token)):
    """保存 menu_config.json 并重载插件以生效。"""
    path = _menu_config_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(req.config, f, ensure_ascii=False, indent=2)
        await asyncio.to_thread(plugin_manager.load_plugins, "plugins")
        logger.info("管理后台保存 menu_config.json 并重载插件")
        return ok(msg="已保存并重载")
    except Exception as e:
        return fail(f"保存失败: {e}", code=500, status_code=500)


@router.get("/menu/intro")
async def menu_intro_get(_: dict = Depends(verify_admin_token)):
    """读取 menu_intro.json 原文。"""
    path = _menu_intro_path()
    if not os.path.exists(path):
        return ok({"intro": {}, "exists": False})
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return ok({"intro": data, "exists": True})
    except Exception as e:
        return fail(f"读取失败: {e}", code=500, status_code=500)


@router.put("/menu/intro")
async def menu_intro_put(req: MenuIntroUpdateRequest, _: dict = Depends(verify_admin_token)):
    """保存 menu_intro.json 并重载插件以生效。"""
    path = _menu_intro_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(req.intro, f, ensure_ascii=False, indent=2)
        await asyncio.to_thread(plugin_manager.load_plugins, "plugins")
        logger.info("管理后台保存 menu_intro.json 并重载插件")
        return ok(msg="已保存并重载")
    except Exception as e:
        return fail(f"保存失败: {e}", code=500, status_code=500)


# ---------------------------------------------------------------------------
# 系统
# ---------------------------------------------------------------------------

@router.get("/system")
async def system_info(_: dict = Depends(verify_admin_token)):
    """系统配置只读快照 + 机器人 openid。"""
    bot_openid = framework_db.meta_get("bot_openid")
    bot_openid_bound_by = framework_db.meta_get("bot_openid_bound_by")

    # 黑名单 / 管理员计数
    admin_count = len(auth_manager.get_admins())
    blacklist_stats = blacklist_manager.get_stats()
    maintenance = auth_manager.is_maintenance_mode()

    return ok({
        "config": {
            "BOT_APPID": BOT_APPID,
            "COMM_MODE": COMM_MODE,
            "FULL_MESSAGE_MODE": FULL_MESSAGE_MODE,
            "ENABLE_BLACKLIST": ENABLE_BLACKLIST,
            "STATS_MAX_MONTHS": STATS_MAX_MONTHS,
            "HELP_SHOW_BUTTONS": HELP_SHOW_BUTTONS,
            "HELP_PAGE_SIZE": HELP_PAGE_SIZE,
            "ADMIN_PORT": ADMIN_PORT,
            "ADMIN_USERNAME": ADMIN_USERNAME,
            # 不回传任何密钥/密码
        },
        "bot_openid": bot_openid,
        "bot_openid_bound_by": bot_openid_bound_by,
        "maintenance_mode": maintenance,
        "admin_count": admin_count,
        "blacklist_stats": blacklist_stats,
        "server_time": time.time(),
    })


@router.put("/system/bot-openid")
async def set_bot_openid(req: SetBotOpenidRequest, _: dict = Depends(verify_admin_token)):
    """绑定 / 更新机器人自身 openid。"""
    bot_openid = req.bot_openid.strip()
    if not bot_openid:
        return fail("bot_openid 不能为空", code=400)
    framework_db.meta_set("bot_openid", bot_openid)
    framework_db.meta_set("bot_openid_bound_by", "admin-web")
    logger.info(f"管理后台绑定机器人 openid: {bot_openid}")
    return ok({"bot_openid": bot_openid}, msg="已绑定机器人 openid")


@router.get("/system/health")
async def system_health(_: dict = Depends(verify_admin_token)):
    """系统健康检查：DB 可达性 + 关键表行数。"""
    try:
        usage_row = framework_db.fetchone(
            "SELECT total_messages FROM usage_summary WHERE id = 1"
        )
        group_count_row = framework_db.fetchone("SELECT COUNT(*) AS c FROM stats_groups")
        user_count_row = framework_db.fetchone("SELECT COUNT(*) AS c FROM stats_users")
        return ok({
            "db_ok": True,
            "total_messages": int(usage_row["total_messages"]) if usage_row else 0,
            "group_count": int(group_count_row["c"]) if group_count_row else 0,
            "user_count": int(user_count_row["c"]) if user_count_row else 0,
        })
    except Exception as e:
        return fail(f"数据库异常: {e}", code=500, status_code=500)
