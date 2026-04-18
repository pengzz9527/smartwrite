@echo off
chcp 65001 >nul
title 智能写作辅助工具

echo.
echo  ╔══════════════════════════════════════╗
echo  ║     ✍️  智能写作辅助工具  启动中...   ║
echo  ╚══════════════════════════════════════╝
echo.

REM 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 未找到 Python，请先安装 Python 3.9+
    echo    下载地址: https://www.python.org/downloads/
    echo    安装时务必勾选 "Add Python to PATH"
    pause
    exit /b 1
)

REM 创建虚拟环境（如果不存在）
if not exist "venv" (
    echo 📦 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
echo 📦 安装/更新依赖...
pip install -q -r requirements.txt

REM 检查 .env 文件
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if "%%a"=="DEEPSEEK_API_KEY" (
            if not "%%b"=="" (
                set DEEPSEEK_API_KEY=%%b
            )
        )
    )
)

if "%DEEPSEEK_API_KEY%"=="" (
    echo.
    echo  ⚠️  未检测到 DEEPSEEK_API_KEY
    echo     可在启动后的侧边栏中输入
    echo     或复制 .env.example 为 .env 并填入 Key
    echo.
)

echo 🌐 启动 Streamlit...
echo    浏览器将自动打开 http://localhost:8501
echo.

streamlit run app.py --server.port 8501

pause
