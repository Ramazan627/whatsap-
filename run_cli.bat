@echo off
setlocal

rem Настройка окружения для запуска CLI
set "PYTHONPATH=%cd%"
set "GREEN_API_ID_INSTANCE=1105314911"
set "GREEN_API_API_TOKEN=06cc38adec1647459fbc03940c3eb7da3d13060c5ca34260ae"
set "GREEN_API_BASE_URL=https://1105.api.green-api.com"

rem Если переданы аргументы, пробрасываем их в CLI, иначе запустим интерактивно
if "%~1"=="" (
  py -3 scripts\cli.py
) else (
  py -3 scripts\cli.py %*
)

echo.
echo Готово. Нажмите любую клавишу, чтобы закрыть окно...
pause >nul
endlocal


