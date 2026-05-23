@echo off
:: Build the Windows executable for OrdersHelper.
:: Run from any directory — the script resolves the project root automatically.
setlocal enabledelayedexpansion

set "ROOT_DIR=%~dp0.."
pushd "%ROOT_DIR%"

echo ==^> Activating virtual environment...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Could not activate virtual environment at .venv\Scripts\activate.bat
    exit /b 1
)

echo ==^> Installing production dependencies...
pip install -r requirements.txt

echo ==^> Building Windows executable...
pyinstaller build\orders_helper.spec ^
    --distpath dist\windows ^
    --workpath build\work\windows ^
    --noconfirm

echo.
echo Build complete.
echo Executable folder: %CD%\dist\windows\OrdersHelper\

popd
