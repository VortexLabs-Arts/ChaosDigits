@echo off
pip install -r requirements-build.txt
pyinstaller --noconsole --onefile --collect-data customtkinter --icon assets\icon.ico --add-data "assets\icon.ico;assets" ^
  --exclude-module http.server --exclude-module socketserver --exclude-module webbrowser --exclude-module xmlrpc ^
  --exclude-module unittest --exclude-module pydoc --exclude-module doctest --exclude-module pdb ^
  --exclude-module _hashlib --exclude-module lib2to3 --exclude-module setuptools --exclude-module pip ^
  --exclude-module test --exclude-module PIL --exclude-module numpy --exclude-module ssl --exclude-module _ssl --exclude-module readline ^
  --hidden-import shintmikuji.chaos --hidden-import shintmikuji.sensors_common --hidden-import shintmikuji.sensors_windows --hidden-import shintmikuji.sensors_linux ^
  --name ShintMikuji main.py
echo.
echo Termine : dist\ShintMikuji.exe
pause
