#!/bin/sh
set -e
python3 -m pip install customtkinter pyinstaller
python3 -m PyInstaller --noconsole --onefile --collect-data customtkinter --add-data "assets/icon.ico:assets" \
  --exclude-module http.server --exclude-module socketserver --exclude-module webbrowser --exclude-module xmlrpc \
  --exclude-module unittest --exclude-module pydoc --exclude-module doctest --exclude-module pdb \
  --exclude-module _hashlib --exclude-module lib2to3 --exclude-module setuptools --exclude-module pip \
  --exclude-module test --exclude-module PIL --exclude-module numpy --exclude-module ssl --exclude-module _ssl --exclude-module readline \
  --hidden-import chaosdigits.chaos --hidden-import chaosdigits.sensors_common --hidden-import chaosdigits.sensors_windows --hidden-import chaosdigits.sensors_linux \
  --name ChaosDigits-linux main.py
echo "Termine : dist/ChaosDigits-linux"
