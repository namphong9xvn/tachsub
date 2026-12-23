@echo off
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not exist "%PY%" winget install -e --id Python.Python.3.11 --scope user --accept-package-agreements --accept-source-agreements
if not exist "%PY%" for /f "delims=" %%i in ('py -3.11 -c "import sys;print(sys.executable)"') do set "PY=%%i"
"%PY%" -m venv .venv || goto loi
set "V=.venv\Scripts\python.exe"
%V% -m pip install -r requirements.txt || goto loi
%V% -m tests.test_core || goto loi
%V% -m PyInstaller --noconfirm --windowed --name DialogueProcessor --collect-all pyannote --collect-all lightning_fabric --collect-all speechbrain --collect-all asteroid_filterbanks --collect-all imageio_ffmpeg main.py || goto loi
winget install -e --id JRSoftware.InnoSetup --accept-package-agreements --accept-source-agreements
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
"%ISCC%" installer.iss || goto loi
echo XONG. Bo cai nam trong thu muc output.
explorer output
pause
exit /b 0
:loi
echo CO LOI. Hay chup man hinh cua so nay va gui lai.
pause
exit /b 1
