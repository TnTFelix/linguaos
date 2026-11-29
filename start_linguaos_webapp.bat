@echo off
chcp 65001 >nul
title LinguaOS Web App & API Launcher

echo ========================================================
echo   Dang khoi dong LinguaOS Web App + API Server...
echo ========================================================

set "ROOT_DIR=%~dp0"
set "API_DIR=%ROOT_DIR%apps\api"
set "PYTHON_EXE=%API_DIR%\.venv\Scripts\python.exe"
set "UVICORN_EXE=%API_DIR%\.venv\Scripts\uvicorn.exe"

if not exist "%UVICORN_EXE%" (
    echo [!] Khong tim thay moi truong .venv tai %API_DIR%
    echo     Dang mo truc tiep file giao dien tinh linguaos_webapp.html...
    start "" "%ROOT_DIR%linguaos_webapp.html"
    exit /b 0
)

REM Kiem tra neu cong 8000 chua chay thi bat server nen
powershell -NoProfile -Command "try { $c = New-Object Net.Sockets.TcpClient('127.0.0.1', 8000); $c.Close(); exit 0 } catch { exit 1 }"
if %ERRORLEVEL% NEQ 0 (
    echo [*] Dang bat FastAPI Server tai http://127.0.0.1:8000 ...
    start "LinguaOS API Server" /min "%UVICORN_EXE%" app.main:app --app-dir "%API_DIR%" --host 127.0.0.1 --port 8000
    timeout /t 2 /nobreak >nul
) else (
    echo [*] FastAPI Server da dang chay san tren cong 8000.
)

echo [*] Dang mo LinguaOS Web App tren trinh duyet...
start "" "http://127.0.0.1:8000/app"
exit /b 0
