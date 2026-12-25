@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   LATOEL NEXUS - Build Windows Installer
echo ============================================

set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [ERROR] Python .venv tidak ditemukan di %PY%
    pause
    exit /b 1
)

echo.
echo [1/2] Membangun aplikasi dengan PyInstaller...
"%PY%" -m PyInstaller latoel_nexus.spec --noconfirm --clean
if errorlevel 1 (
    echo.
    echo [ERROR] Build PyInstaller gagal.
    echo Jika PyInstaller belum ada di .venv ini, jalankan:
    echo   .\.venv\Scripts\python.exe -m pip install pyinstaller
    pause
    exit /b 1
)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%I"
)
if not defined ISCC (
    echo.
    echo [INFO] Lokasi ISCC.exe Inno Setup 6 tidak ditemukan otomatis.
    echo Pastikan Inno Setup 6 terpasang lalu tambahkan foldernya ke PATH atau jalankan ISCC.exe installer.iss
    pause
    exit /b 1
)

echo.
echo [2/2] Mengemas installer dengan Inno Setup 6...
echo   ISCC: %ISCC%
"%ISCC%" installer.iss
if errorlevel 1 (
    echo [ERROR] Build Inno Setup gagal.
    pause
    exit /b 1
)

echo.
echo [SELESAI] Installer siap di:
echo   dist\installer\LatoelNexusSetup.exe
pause
