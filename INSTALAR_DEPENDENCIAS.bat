@echo off
cd /d "%~dp0"
echo Instalando dependencias CNBTV Campeonatos...
where py >nul 2>nul
if %errorlevel%==0 (
  py -m pip install -r requirements.txt
) else (
  python -m pip install -r requirements.txt
)
if errorlevel 1 (
  echo Erro ao instalar. Verifique sua instalacao Python e internet.
) else (
  echo Concluido. Abra app.py no IDLE e pressione F5.
)
pause
