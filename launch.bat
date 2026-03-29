@echo off
echo.
echo  ====================================================
echo   SHARED SUCCESS DISCOVERY STATION
echo  ====================================================
echo.

:: Install dependencies if needed
pip install -r requirements.txt --quiet

echo  Launching app at http://localhost:8501
echo  Press Ctrl+C to stop.
echo.

streamlit run streamlit_app.py --server.port 8501 --server.headless false
pause
