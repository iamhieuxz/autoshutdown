@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   Building Auto Shutdown + Installer...
echo ============================================
echo.

python make_icon.py || exit /b 1

echo.
echo [1/2] Building app executable...
python -m PyInstaller --noconfirm --onefile --windowed --icon=icon.ico --name="AutoShutdown" --clean --hidden-import=port_cleaner --hidden-import=power_guard --hidden-import=wake_scheduler AutoShutdown.py || exit /b 1

echo.
echo [2/2] Building installer...
python -m PyInstaller --noconfirm --onefile --windowed --icon=icon.ico --name="AutoShutdownSetup" --clean --paths . --add-data "dist\AutoShutdown.exe;." --add-data "icon.ico;." --add-data "installer\icon64.png;." installer\AutoShutdownSetup.py || exit /b 1

echo.
echo ============================================
echo   Done!
echo   App:       dist\AutoShutdown.exe
echo   Installer: dist\AutoShutdownSetup.exe
echo ============================================
endlocal
