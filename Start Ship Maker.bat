@echo off
rem Double-click this to start Ship Maker. It finds Python for you, or takes you to the page to get it.
cd /d "%~dp0"
if not exist ship_maker.py echo Ship Maker is still inside the zip. Right-click the zip, choose Extract All, then open the new folder and try again.
if not exist ship_maker.py pause
if not exist ship_maker.py exit /b 1
py -3 -c "import tkinter" >nul 2>nul && start "" pyw -3 ship_maker.py && exit /b 0
python -c "import tkinter" >nul 2>nul && start "" pythonw ship_maker.py && exit /b 0
echo Ship Maker needs Python, which is free, and this computer doesn't have it yet.
echo.
echo 1. A web page will open. Press the big download button, open the file and follow it.
echo    If there is a box that says "Add python.exe to PATH", tick it.
echo 2. Then double-click Start Ship Maker again.
echo.
pause
start "" https://www.python.org/downloads/windows/
