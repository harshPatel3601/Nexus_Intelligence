@echo off
title NexusAgent - GenAI Multi-Agent Studio
echo ===================================================================
echo     Starting NexusAgent - GenAI Multi-Agent Research Studio
echo ===================================================================
echo.
echo Server running at: http://127.0.0.1:8000
echo Open this URL in your web browser!
echo.
echo Press Ctrl+C in this terminal window to stop the server.
echo ===================================================================
echo.

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" app.py
) else (
    python app.py
)

pause
