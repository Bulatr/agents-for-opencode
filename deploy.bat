@echo off
REM ============================================
REM Auto Deploy Script for Multi-Agent System
REM ============================================

setlocal enabledelayedexpansion

REM Цвета для Windows
set RESET=
set RED=[91m
set GREEN=[92m
set YELLOW=[93m
set BLUE=[94m

echo.
echo ========================================
echo  Multi-Agent System Deploy Script
echo ========================================
echo.

REM Проверка Node.js
echo %BLUE%[1/5] Checking Node.js...%RESET%
node --version >nul 2>&1
if errorlevel 1 (
    echo %RED%Node.js not found. Please install from nodejs.org%RESET%
    exit /b 1
)
node --version | findstr "v18 v20 v22" >nul
if errorlevel 1 (
    echo %YELLOW%Warning: Node.js 18+ recommended%RESET%
)
echo %GREEN%OK%RESET%

REM Проверка Python
echo %BLUE%[2/5] Checking Python...%RESET%
python --version >nul 2>&1
if errorlevel 1 (
    echo %RED%Python not found. Please install from python.org%RESET%
    exit /b 1
)
python --version
echo %GREEN%OK%RESET%

REM Создание виртуального окружения
echo %BLUE%[3/5] Setting up Python venv...%RESET%
if not exist venv (
    python -m venv venv
    if errorlevel 1 (
        echo %RED%Failed to create venv%RESET%
        exit /b 1
    )
)
echo %GREEN%venv created%RESET%

REM Установка зависимостей
echo %BLUE%[4/5] Installing Python packages...%RESET%
call venv\Scripts\pip.bat install --upgrade pip >nul 2>&1
echo %GREEN%pip upgraded%RESET%

REM Проверка chromadb
python -c "import chromadb" 2>nul
if errorlevel 1 (
    echo Installing chromadb...
    call venv\Scripts\pip.bat install chromadb >nul 2>&1
)
echo %GREEN%Dependencies installed%RESET%

REM Проверка LM Studio
echo %BLUE%[5/5] Checking LM Studio...%RESET%
echo %YELLOW%Please ensure LM Studio server is running on port 1234%RESET%
echo.
echo To start LM Studio:
echo   1. Open LM Studio
echo   2. Select model (qwen3.6-35b-a3b)
echo   3. Click "Start Server"
echo.

REM Создание .env если нет
if not exist .env (
    echo %YELLOW%Creating .env file...%RESET%
    copy nul .env >nul
    echo LM_STUDIO_BASE_URL=http://192.168.0.110:1234/v1 >> .env
    echo AUTO_AGENT_LM_STUDIO_API_KEY=sk-lm-your-token >> .env
    echo Please edit .env and add your API key
)
echo %GREEN%.env created%RESET%

echo.
echo ========================================
echo  Deployment Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Edit .env with your LM Studio API key
echo   2. Start LM Studio and load a model
echo   3. Run: opencode
echo.

pause