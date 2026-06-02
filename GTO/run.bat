@echo off
chcp 65001 >nul
echo ================================================
echo    GTO策略推荐器 - GTO Advisor
echo ================================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到Python，请先安装Python 3.7或更高版本
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [信息] 正在启动GTO策略推荐器...
echo.

REM 运行程序
python "%~dp0main.py"

if %errorlevel% neq 0 (
    echo.
    echo [错误] 程序运行出错
    pause
)
