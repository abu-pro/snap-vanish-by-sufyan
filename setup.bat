@echo off
echo ============================================
echo   Snap Vanish by Sufyan - Setup
echo   Zaroori cheezein lag rahi hain, sabr karo...
echo ============================================
py -3.12 --version >nul 2>nul
if %errorlevel%==0 (
  py -3.12 -m pip install --upgrade pip
  py -3.12 -m pip install -r requirements.txt
) else (
  echo NOTE: Python 3.12 nahi mila. Agar mediapipe fail ho to
  echo python.org se Python 3.12 install karke setup dobara chalana.
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt
)
echo.
echo Setup mukammal! Ab START-Snap-Vanish.bat chalao.
pause
