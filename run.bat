@echo off
cd /d %~dp0
start "Ollama" /min ollama serve
if not exist venv python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
python app.py
pause
