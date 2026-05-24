@echo off
title CyberShield AI — Backend (MySQL)
color 0B
echo ================================================
echo   CyberShield AI v1.0 — Backend Starter (MySQL)
echo ================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from https://python.org
    pause
    exit /b 1
)

REM Install dependencies
echo [1/4] Installing dependencies...
pip install fastapi "uvicorn[standard]" scikit-learn pandas joblib reportlab pydantic PyMySQL -q
echo.

REM Remind user to configure MySQL
echo [2/4] IMPORTANT: Before continuing, make sure you have:
echo   1. MySQL running on localhost:3306
echo   2. Created the database:   CREATE DATABASE cybershield;
echo   3. Created the user:       CREATE USER 'cs_user'@'localhost' IDENTIFIED BY 'your_password';
echo   4. Granted privileges:     GRANT ALL ON cybershield.* TO 'cs_user'@'localhost';
echo   5. Updated DB_CONFIG in backend.py and train_model.py with your real credentials
echo.
pause

REM Train models if .pkl files missing
if not exist model_lr.pkl (
    echo [3/4] Training ML models (first time only — needs dataset.csv)...
    echo       Download dataset from:
    echo       https://www.kaggle.com/datasets/andrewmvd/cyberbullying-classification
    echo.
    python train_model.py
) else (
    echo [3/4] Models already trained. Skipping.
)
echo.

REM Start backend
echo [4/4] Starting backend on http://localhost:5000
echo.
echo  Open index.html in your browser.
echo  Then set USE_MOCK = false in app.js to use real ML.
echo.
echo  Press Ctrl+C to stop the server.
echo ================================================
echo.
uvicorn backend:app --reload --port 5000
pause
