@echo off
chcp 65001 >nul
cls

echo ================================================
echo    GTO策略推荐器 - 正在启动...
echo ================================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到Python
    echo.
    echo 请先安装Python:
    echo 1. 访问: https://www.python.org/downloads/
    echo 2. 下载并安装Python 3.7或更高版本
    echo 3. 安装时务必勾选 "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo [信息] Python已安装
echo.

REM 检查主程序文件是否存在
if exist "poker_gto_fixed.py" (
    echo [信息] 找到主程序: poker_gto_fixed.py
    echo [信息] 正在启动程序...
    echo.
    python poker_gto_fixed.py
) else if exist "poker_gto.py" (
    echo [信息] 找到主程序: poker_gto.py
    echo [信息] 正在启动程序...
    echo.
    python poker_gto.py
) else if exist "gto_advisor.py" (
    echo [信息] 找到主程序: gto_advisor.py
    echo [信息] 正在启动程序...
    echo.
    python gto_advisor.py
) else (
    echo [错误] 找不到主程序文件!
    echo.
    echo 请确保以下文件之一存在:
    echo   - poker_gto_fixed.py
    echo   - poker_gto.py
    echo   - gto_advisor.py
    echo.
    pause
    exit /b 1
)

if %errorlevel% neq 0 (
    echo.
    echo [错误] 程序运行出错
    echo.
    pause
)
