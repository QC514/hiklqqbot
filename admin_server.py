"""Web 管理后台服务。

提供一个独立的 FastAPI 应用，与 WebSocket / Webhook 客户端并发运行在同一个
asyncio 事件循环里：

    GET  /admin/*       → 前端 SPA 静态文件 (admin/dist)
    /admin/api/*        → 管理 API (见 admin_api.py)

鉴权采用无状态签名 token（标准库 hmac + hashlib + base64，无需额外依赖）：

    token = base64url(payload) + "." + base64url(hmac_sha256(secret, payload))
    payload = {"u": username, "iat": 签发时间, "exp": 过期时间}

首次启动若 ADMIN_PASSWORD 未配置，所有 /admin/api/* 都返回 503，防止裸奔上线。
"""

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
import time
from typing import Optional

import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.staticfiles import StaticFiles

from config import (
    ADMIN_DIST_DIR,
    ADMIN_ENABLED,
    ADMIN_HOST,
    ADMIN_PASSWORD,
    ADMIN_PORT,
    ADMIN_TOKEN_SECRET,
    ADMIN_TOKEN_TTL,
    ADMIN_USERNAME,
    BOT_APPSECRET,
)

logger = logging.getLogger("admin_server")


# ---------------------------------------------------------------------------
# 工具函数：base64url 编解码（无填充）
# ---------------------------------------------------------------------------

def _b64url_encode(raw: bytes) -> str:
    """字节数组 → URL 安全 base64 字符串（去掉 = 填充）。"""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    """URL 安全 base64 字符串 → 字节数组（自动补齐填充）。"""
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


# ---------------------------------------------------------------------------
# 鉴权：签发 / 校验无状态 token
# ---------------------------------------------------------------------------

def _get_token_secret() -> bytes:
    """获取 token 签名密钥。优先用 ADMIN_TOKEN_SECRET，留空时用 BOT_APPSECRET 派生。"""
    secret = ADMIN_TOKEN_SECRET or BOT_APPSECRET or "hikl-qqbot-admin-fallback-secret"
    return secret.encode("utf-8")


def _create_token(username: str) -> str:
    """为指定用户签发 token。"""
    now = int(time.time())
    payload = {
        "u": username,
        "iat": now,
        "exp": now + ADMIN_TOKEN_TTL,
    }
    payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = _b64url_encode(payload_json)
    signature = hmac.new(_get_token_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64url_encode(signature)}"


def _verify_token(token: str) -> Optional[dict]:
    """校验 token。成功返回 payload dict，失败返回 None。"""
    try:
        payload_b64, signature_b64 = token.split(".", 1)
    except ValueError:
        return None

    expected_signature = hmac.new(
        _get_token_secret(), payload_b64.encode("ascii"), hashlib.sha256
    ).digest()

    try:
        provided_signature = _b64url_decode(signature_b64)
    except Exception:
        return None

    # 常量时间比较，避免计时攻击
    if not hmac.compare_digest(expected_signature, provided_signature):
        return None

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict):
        return None

    # 检查过期时间
    exp = payload.get("exp")
    if not isinstance(exp, (int, float)) or int(time.time()) >= int(exp):
        return None

    return payload


def is_admin_configured() -> bool:
    """管理后台是否已完成必要配置（ADMIN_PASSWORD 非空）。"""
    return bool(ADMIN_PASSWORD)


async def verify_admin_token(request: Request) -> dict:
    """FastAPI 依赖：校验管理后台 token。

    支持两种传递方式：
        Authorization: Bearer <token>
        X-Admin-Token: <token>
    """
    # 未配置密码时直接拒绝，防止裸奔上线
    if not is_admin_configured():
        raise _api_error(503, "管理后台未配置登录密码，请在 .env 中设置 ADMIN_PASSWORD")

    token = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    if not token:
        token = request.headers.get("X-Admin-Token", "").strip()

    if not token:
        raise _api_error(401, "未提供认证 token")

    payload = _verify_token(token)
    if payload is None:
        raise _api_error(401, "token 无效或已过期")

    return payload


def login(username: str, password: str) -> Optional[str]:
    """校验用户名密码，成功返回 token，失败返回 None。"""
    if not is_admin_configured():
        return None
    # hmac.compare_digest 做常量时间比较，抵御计时侧信道
    user_ok = hmac.compare_digest(username.encode("utf-8"), ADMIN_USERNAME.encode("utf-8"))
    pass_ok = hmac.compare_digest(password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8"))
    if not (user_ok and pass_ok):
        return None
    return _create_token(username)


# ---------------------------------------------------------------------------
# 统一响应与异常
# ---------------------------------------------------------------------------

def _api_error(status_code: int, message: str):
    """构造一个返回统一错误结构的 HTTPException 等价响应。"""
    return _JSONResponse({"code": status_code, "data": None, "msg": message}, status_code=status_code)


class _JSONResponse(JSONResponse):
    """让 JSONResponse 支持中文（ensure_ascii=False），并保持统一结构。"""

    def render(self, content) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")


def ok(data=None, msg: str = "success"):
    """统一成功响应。"""
    return _JSONResponse({"code": 0, "data": data, "msg": msg})


def fail(msg: str, code: int = 1, status_code: int = 400):
    """统一失败响应。"""
    return _JSONResponse({"code": code, "data": None, "msg": msg}, status_code=status_code)


# ---------------------------------------------------------------------------
# FastAPI 应用
# ---------------------------------------------------------------------------

def create_app() -> FastAPI:
    """创建管理后台 FastAPI 应用并挂载路由与静态文件。"""
    # 关闭默认文档，避免暴露接口结构
    app = FastAPI(title="HiklQQBot Admin", docs_url=None, redoc_url=None, openapi_url=None)

    # 挂载 API 路由（admin_api 内部用 APIRouter(prefix="/admin/api") 定义）
    from admin_api import router as admin_router  # 延迟导入，避免循环依赖

    app.include_router(admin_router)

    # 全局异常处理：把未捕获异常转成统一结构
    @app.exception_handler(Exception)
    async def _global_exception_handler(request: Request, exc: Exception):
        logger.error(f"管理后台处理请求异常: {request.url.path} - {exc}", exc_info=True)
        return fail(f"服务器内部错误: {exc}", code=500, status_code=500)

    # 健康检查（无需鉴权，供部署探活）
    @app.get("/admin/api/health")
    async def _health():
        return ok({"status": "ok", "configured": is_admin_configured()})

    # 挂载前端静态文件（SPA）。前端使用 hash 路由，无需后端 fallback。
    dist_dir = os.path.abspath(ADMIN_DIST_DIR)
    if os.path.isdir(dist_dir):
        app.mount("/admin", StaticFiles(directory=dist_dir, html=True), name="admin-dist")
    else:
        logger.warning(
            f"前端构建产物目录不存在: {dist_dir}。"
            "请先执行 admin/build.sh 或 admin/build.bat 构建前端，否则后台页面无法访问。"
        )

        # 即便没有前端产物，也提供一个根路径提示，方便排查
        @app.get("/admin")
        async def _admin_no_dist():
            return fail(
                f"前端构建产物目录不存在: {dist_dir}，请先构建前端。",
                code=503,
                status_code=503,
            )

    return app


app = create_app()


# ---------------------------------------------------------------------------
# 启动入口（供 main.py 并发调用）
# ---------------------------------------------------------------------------

async def start_admin_server():
    """以嵌入式协程方式启动管理后台服务。

    使用 uvicorn.Server(uvicorn.Config(...)).serve() 而不是 uvicorn.run()，
    这样服务运行在当前事件循环里，不创建新线程/进程。
    """
    if not ADMIN_ENABLED:
        logger.info("管理后台已禁用 (ADMIN_ENABLED=false)，跳过启动")
        return

    if not is_admin_configured():
        logger.warning(
            "⚠️ 管理后台未配置 ADMIN_PASSWORD，所有 /admin/api/* 将返回 503。"
            "请在 .env 中设置 ADMIN_PASSWORD 后重启。"
        )

    config = uvicorn.Config(
        app,
        host=ADMIN_HOST,
        port=ADMIN_PORT,
        log_level="warning",
        # 关闭 uvicorn 自带的访问日志，避免刷屏；框架日志由 logging.ini 统一管理
        access_log=False,
    )
    server = uvicorn.Server(config)

    logger.info(f"管理后台服务启动中: http://{ADMIN_HOST}:{ADMIN_PORT}/admin")
    try:
        await server.serve()
    except asyncio.CancelledError:
        logger.info("管理后台服务收到停止信号")
        raise
    except Exception as e:
        logger.error(f"管理后台服务异常: {e}", exc_info=True)
        raise
