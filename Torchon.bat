@echo off
cd /d "%~dp0appli"
if not exist "lib\.torchon" (
  echo Lance d'abord Installer.bat / Run Installer.bat first.
  pause
  exit /b 1
)
where py >nul 2>nul && py -3.12 -c "" >nul 2>nul && (start "" pyw -3.12 fenetre.pyw & exit /b)
where pythonw3.12 >nul 2>nul && (start "" pythonw3.12 fenetre.pyw & exit /b)
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>nul && (start "" pythonw fenetre.pyw & exit /b)
echo Python 3.12 introuvable / not found.
pause
