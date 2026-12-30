@echo off
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
if not exist .env copy .env.example .env
if not exist models\price_model.joblib .venv\Scripts\python scripts\train.py
echo Server: http://localhost:8000
.venv\Scripts\python -m uvicorn reprice.api:app --port 8000
