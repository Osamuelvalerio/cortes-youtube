@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv311\Scripts\python.exe"
set "PYTHONUTF8=1"
if not exist "%PY%" (
  py -3.11 -m venv .venv311 || goto erro
)
if not exist .venv311\instalado-v3 (
  "%PY%" -m pip install -r deps.txt || goto erro
  "%PY%" -m pip install --no-deps mediapipe==0.10.21 || goto erro
  "%PY%" -c "import rostos, faster_whisper, piper_tts" || goto erro
  echo ok>.venv311\instalado-v3
)
if "%~1"=="" (
 "%PY%" -u allcuts.py
) else (
 "%PY%" -u allcuts.py "%~1"
)
if errorlevel 1 goto erro
pause
exit /b 0
:erro
echo Falha. Confira acima a mensagem e verifique Python 3.11 x64 e FFmpeg.
pause
exit /b 1
