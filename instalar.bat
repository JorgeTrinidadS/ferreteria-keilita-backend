@echo off
chcp 65001 >nul
echo ============================================
echo  Ferreteria Keilita - Instalacion
echo ============================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python no esta instalado.
    echo.
    echo Por favor descargue e instale Python 3.11 desde:
    echo https://www.python.org/downloads/
    echo.
    echo IMPORTANTE: Durante la instalacion marque la casilla
    echo "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo Python encontrado. Instalando dependencias...
echo.
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo ERROR: No se pudieron instalar las dependencias.
    echo Verifique su conexion a internet e intente de nuevo.
    pause
    exit /b 1
)

echo.
echo Inicializando base de datos...
python inicializar_bd.py
if %errorlevel% neq 0 (
    echo.
    echo ERROR: No se pudo inicializar la base de datos.
    pause
    exit /b 1
)

echo.
echo ============================================
echo  Instalacion completada exitosamente!
echo ============================================
echo.
echo Para iniciar el servidor ejecute:
echo    iniciar_servidor.bat
echo.
pause
