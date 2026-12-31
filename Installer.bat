@echo off
cd /d "%~dp0"
where py >nul 2>nul && py -3.12 -c "" >nul 2>nul && (py -3.12 -X utf8 installer.py %* & goto fin)
where python3.12 >nul 2>nul && python3.12 -c "" >nul 2>nul && (python3.12 -X utf8 installer.py %* & goto fin)
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>nul && (python -X utf8 installer.py %* & goto fin)
echo Python 3.12 introuvable / not found.
echo Prendre / Get : Windows installer (64-bit)
echo https://www.python.org/downloads/release/python-31210/
:fin
echo.
pause
