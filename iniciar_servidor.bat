@echo off
chcp 65001 >nul
echo ============================================
echo  Ferreteria Keilita - Servidor
echo ============================================
echo.
echo Buscando direccion IP de este equipo...
echo.
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do (
    set IP=%%a
    goto :show_ip
)
:show_ip
echo  Direccion IP local: %IP%
echo.
echo El servidor estara disponible en:
echo   Este equipo  ->  http://localhost:8000
echo   Red local    ->  http://%IP: =%:8000
echo   Documentacion -> http://localhost:8000/docs
echo.
echo Configurar el app Android con la IP de red local.
echo Para detener el servidor presione Ctrl+C
echo.
echo ============================================
echo.
uvicorn main:app --host 0.0.0.0 --port 8000
echo.
pause
