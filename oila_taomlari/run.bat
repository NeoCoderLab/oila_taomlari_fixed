@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env
if not exist .venv\Scripts\python.exe py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py seed_saas --demo
if "%PORT%"=="" set PORT=8000
python manage.py runserver 127.0.0.1:%PORT%
