# HiklQQBot Web 管理后台

一个开箱即用的 Web 管理后台，让运维在浏览器里完成原本只能在 QQ 聊天里做的全部管理动作，并把统计、群/用户档案可视化成仪表盘。

## 特性

- 仪表盘：总量统计、消息趋势、最活跃群/用户、热门命令
- 统计分析：按日/周/月趋势、时段详情、命令排行
- 群组 / 用户管理：列表分页、详情、成员关系、用户名历史（ID 走展示 ID，不暴露 openid）
- 管理员维护、维护模式开关
- 黑名单管理（用户/群组、永久/临时、批量清空）
- 插件管理（分类树、重载）
- 消息测试台（文本/Markdown/被动消息）
- 菜单配置（`menu_config.json` / `menu_intro.json` 在线编辑 + 重载）
- 系统信息（配置只读快照、绑定机器人 openid、数据库健康检查）

## 快速开始

### 1. 配置

在 `.env` 中设置（**必须**配置密码，否则后台拒绝所有 API）：

```env
ADMIN_ENABLED=true
ADMIN_HOST=0.0.0.0
ADMIN_PORT=8081          # 避开 8080 (webhook/server)
ADMIN_USERNAME=admin
ADMIN_PASSWORD=你的强密码
ADMIN_TOKEN_SECRET=      # 可选，留空时用 BOT_APPSECRET 派生
ADMIN_TOKEN_TTL=43200    # token 有效期（秒），默认 12 小时
```

### 2. 部署（产物已入库，无需 node）

```bash
pip install -r requirements.txt   # 含 fastapi/uvicorn/aiofiles
python main.py
```

浏览器访问 `http://<服务器IP>:8081/admin`，用配置的用户名密码登录。

### 3. 重新构建前端（仅当修改了 `admin/frontend/` 源码）

```bash
# Windows
admin\build.bat
# Linux/macOS
bash admin/build.sh
```

构建产物输出到 `admin/dist/`，已纳入版本库，部署端无需 node。

## 架构

```
进程内单 asyncio loop
├── ws_client.connect()   (或 webhook_server.start())   ← 已有
└── admin_server.serve()  (uvicorn 嵌入式协程)           ← 新增
        ├── GET  /admin/*       → 静态 SPA (admin/dist)
        └── /admin/api/*        → 管理 API (调用现有 manager 单例)
```

- 后端：[admin_server.py](../admin_server.py)（FastAPI app + 鉴权 + 启动）、[admin_api.py](../admin_api.py)（全部 API 路由）
- 前端源码：[frontend/](frontend/)（Vue3 + Element Plus + Vite + ECharts）
- 构建产物：[dist/](dist/)（入库）

鉴权采用无状态签名 token（`hmac_sha256 + base64url`，无需额外依赖）。所有面向浏览器的实体 ID 走**展示 ID**（`U123456`/`G123456`），与现有 stats 插件一致，不暴露真实 openid。

## 安全说明

- 未配置 `ADMIN_PASSWORD` 时所有 `/admin/api/*` 返回 503，防止裸奔上线
- 密码 / token 校验使用常量时间比较（`hmac.compare_digest`），抵御计时侧信道
- token 可通过 `Authorization: Bearer <token>` 或 `X-Admin-Token` 传递
- 系统信息接口不回传任何密钥 / 密码
- 默认监听 `0.0.0.0`，生产环境请配合反向代理 + HTTPS + 防火墙使用
