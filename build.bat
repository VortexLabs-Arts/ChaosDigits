@echo off
REM Construit ChaosDigits.exe (dans le dossier dist\)
pip install customtkinter pyinstaller
pyinstaller --noconsole --onefile --collect-data customtkinter --name ChaosDigits main.py
echo.
echo Termine : dist\ChaosDigits.exe
pause
