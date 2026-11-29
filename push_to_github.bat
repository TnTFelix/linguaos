@echo off
chcp 65001 >nul
title LinguaOS — Day code len GitHub (1-Click Push)

set "ROOT_DIR=%~dp0"
set "GIT_DIR=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Git.MinGit_Microsoft.Winget.Source_8wekyb3d8bbwe\cmd"
set "GH_DIR=C:\Program Files\GitHub CLI"
set "PATH=%GIT_DIR%;%GH_DIR%;%PATH%"

cd /d "%ROOT_DIR%"

echo ========================================================
echo   LinguaOS — Tu dong dong goi va day len GitHub
echo   Repo: https://github.com/TnTFelix/linguaos
echo ========================================================
echo.

git status --short
echo.

set /p COMMIT_MSG="Nhap ghi chu cap nhat (Bam Enter de dung ghi chu mac dinh): "
if "%COMMIT_MSG%"=="" (
    set "COMMIT_MSG=chore: update LinguaOS source (%DATE% %TIME%)"
)

git add -A
git diff --cached --quiet
if %ERRORLEVEL% EQU 0 (
    echo [*] Khong co thay doi moi nao can commit. Dang kiem tra dong bo voi GitHub...
) else (
    git commit -m "%COMMIT_MSG%"
)

echo [*] Dang day len nhanh main tren GitHub...
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [OK] Da day code len GitHub thanh cong!
    echo      Xem tai: https://github.com/TnTFelix/linguaos
) else (
    echo.
    echo [!] Co loi khi day len GitHub. Hay kiem tra ket noi mang hoac dang nhap gh auth login.
)

echo.
pause
