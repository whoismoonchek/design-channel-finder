@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Channel Finder

set PY=python
where py >nul 2>nul && set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Python is not installed.
  echo Get it at https://www.python.org/downloads/ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)

%PY% -c "import customtkinter, openpyxl, tzdata" >nul 2>nul
if errorlevel 1 (
  echo First start: installing what the app needs. This takes about a minute.
  %PY% -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 (
    echo Could not install it. Check the internet connection and run this file again.
    pause
    exit /b 1
  )
)

%PY% channel_finder.py
if errorlevel 1 pause
