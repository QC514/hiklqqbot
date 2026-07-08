@echo off
chcp 65001 >nul
REM HiklQQBot 管理后台前端构建脚本 (Windows)
REM 在仓库根目录执行：admin\build.bat

echo ========================================
echo  构建 HiklQQBot 管理后台前端
echo ========================================

cd /d "%~dp0frontend"

if not exist node_modules (
    echo [1/2] 安装依赖...
    call npm install
    if errorlevel 1 (
        echo 依赖安装失败
        exit /b 1
    )
)

echo [2/2] 构建产物到 admin\dist ...
call npm run build
if errorlevel 1 (
    echo 构建失败
    exit /b 1
)

echo.
echo 构建成功！产物位于 admin\dist，可直接访问 http://host:8081/admin
