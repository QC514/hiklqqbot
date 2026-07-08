#!/usr/bin/env bash
# HiklQQBot 管理后台前端构建脚本 (Linux/macOS)
# 在仓库根目录执行：bash admin/build.sh
set -e

cd "$(dirname "$0")/frontend"

if [ ! -d node_modules ]; then
    echo "[1/2] 安装依赖..."
    npm install
fi

echo "[2/2] 构建产物到 admin/dist ..."
npm run build

echo ""
echo "构建成功！产物位于 admin/dist，可直接访问 http://host:8081/admin"
