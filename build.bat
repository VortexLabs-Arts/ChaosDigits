@echo off
pip install customtkinter pyinstaller
pyinstaller --noconsole --onefile --collect-data customtkinter --icon assets\icon.ico --add-data "assets\icon.ico;assets" --name ChaosDigits main.py
echo.
echo Termine : dist\ChaosDigits.exe
pause
