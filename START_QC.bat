@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"
echo [1/2] Dang cap nhat du lieu giao dien QC V3...
python scripts\build_qc_dashboard.py
echo [2/2] Khoi dong may chu QC tai http://127.0.0.1:8765/local/qc_review_v3.html
start "" "http://127.0.0.1:8765/local/qc_review_v3.html"
python scripts\qc_server.py --port 8765
pause
