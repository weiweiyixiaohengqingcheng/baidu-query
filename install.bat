@echo off
chcp 65001 >nul
echo ================================================
echo          百度搜索工具 - 一键安装
echo ================================================
echo.

echo 1. 安装 Python 依赖...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo 依赖安装失败！请检查网络连接和Python环境。
    pause
    exit /b 1
)

echo.
echo 2. 安装 Playwright 浏览器...
playwright install chromium
if %errorlevel% neq 0 (
    echo 浏览器安装失败！请手动执行: playwright install chromium
    pause
    exit /b 1
)

echo.
echo ================================================
echo             安装完成！
echo ================================================
echo.
echo 使用方式：
echo   命令行搜索: python search_scraper.py --cli
echo   启动API服务: python search_scraper.py
echo.
echo API接口: http://localhost:8000/search
echo API文档: http://localhost:8000/docs
echo.
pause