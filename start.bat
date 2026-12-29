@echo off
title Vermoegens-Tracker
cd /d "%~dp0"

rem Laeuft die App schon? (Gegenstelle 0.0.0.0:0 = lauscht, unabhaengig von der Windows-Sprache) Dann nur den Browser oeffnen.
netstat -ano | findstr /r /c:":8000  *0\.0\.0\.0:0 " >nul
if %errorlevel%==0 (
  if defined VT_HANDY goto laeuftschon
  start "" http://localhost:8000
  exit /b 0
)

if not exist backend\.venv\Scripts\python.exe (
  echo Erster Start: Python-Umgebung wird eingerichtet ...
  python -m venv backend\.venv || goto fehler
  backend\.venv\Scripts\python -m pip install -q -r backend\requirements.txt || goto fehler
)

if not exist frontend\node_modules (
  echo Erster Start: Oberflaeche wird eingerichtet ...
  pushd frontend
  call npm install --silent || (popd & goto fehler)
  popd
)

echo Oberflaeche wird gebaut ...
pushd frontend
call npm run build --silent >nul 2>&1 || (popd & goto fehler)
popd

rem Sicherung: eine Kopie der Datenbank pro Tag, die letzten 30 bleiben
if exist data\vermoegen.db powershell -NoProfile -Command "New-Item -ItemType Directory -Force data\backup | Out-Null; Copy-Item data\vermoegen.db ('data\backup\vermoegen-' + (Get-Date -Format yyyy-MM-dd) + '.db') -Force; Get-ChildItem data\backup\vermoegen-*.db | Sort-Object Name -Descending | Select-Object -Skip 30 | Remove-Item"

echo.
echo Vermoegens-Tracker laeuft auf http://localhost:8000
if defined VT_HANDY (
  echo.
  pushd backend
  .venv\Scripts\python -m app.access || (popd & goto fehler)
  popd
  echo.
  echo Fragt Windows nach der Firewall: nur "Private Netzwerke" erlauben.
)
echo Dieses Fenster offen lassen. Zum Beenden schliessen.
echo.
if not defined VT_NO_BROWSER start "" /min cmd /c "timeout /t 2 >nul & start http://localhost:8000"
cd backend
set VT_HOST=127.0.0.1
if defined VT_HANDY set VT_HOST=0.0.0.0
.venv\Scripts\python -m uvicorn app.main:app --host %VT_HOST% --port 8000 --log-level warning
exit /b 0

:laeuftschon
echo Die App laeuft schon. Bitte erst das andere Fenster schliessen, dann handy.bat neu starten.
pause
exit /b 1

:fehler
echo.
echo Start fehlgeschlagen. Sind Python 3.12 und Node.js installiert?
pause
exit /b 1
