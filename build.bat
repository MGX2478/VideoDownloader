@echo off
setlocal
cd /d "%~dp0"
set ROOT=%~dp0
set PY=%ROOT%_runtime\py310\python.exe
if not exist "%PY%" (
    echo [ERROR] Python runtime not found: %PY%
    exit /b 1
)
echo [1/2] Generating assets...
"%PY%" tools\make_assets.py
echo [2/2] Building VideoDownloader.exe with PyInstaller...
"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed ^
    --name VideoDownloader ^
    --icon "%ROOT%icon\icon.ico" ^
    --add-data "%ROOT%icon\icon.ico;icon" ^
    --add-data "%ROOT%src\resources;resources" ^
    --add-data "%ROOT%ffmpeg\ffmpeg.upx.exe;ffmpeg" ^
    --add-data "%ROOT%src\vendor\Lib\bili_api\utils\data;vendor\Lib\bili_api\utils\data" ^
    --add-data "%ROOT%LICENSE;." ^
    --add-data "%ROOT%CHANGELOG.md;." ^
    --collect-all yt_dlp ^
    --collect-all certifi ^
    --collect-all curl_cffi ^
    --collect-all you_get ^
    --hidden-import PySide6.QtSvg ^
    --hidden-import win32crypt ^
    --distpath "%ROOT%dist" --workpath "%ROOT%build_pyi" --specpath "%ROOT%build_pyi" ^
    "%ROOT%src\main.py"
if errorlevel 1 (
    echo [ERROR] PyInstaller failed.
    exit /b 1
)
echo Done: %ROOT%dist\VideoDownloader\VideoDownloader.exe
