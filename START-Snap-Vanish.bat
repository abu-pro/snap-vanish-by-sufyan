@echo off
title Snap Vanish by Sufyan
py -3.12 --version >nul 2>nul
if %errorlevel%==0 (
  py -3.12 snap_vanish.py
) else (
  python snap_vanish.py
)
pause
