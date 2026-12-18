@echo off
chcp 65001 >nul
rem 【サンプル】完成物を実行するバッチ（Windows）。実際の運用コマンドに置き換える。
cd /d "%~dp0\.."
uv run python -m mypkg
pause
