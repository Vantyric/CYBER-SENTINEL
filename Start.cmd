@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="--install" goto install
if not exist ".venv\Scripts\python.exe" goto install
if exist "frontend\dist\index.html" goto run
:install
where uv >nul 2>nul || goto prerequisites
where node >nul 2>nul || goto prerequisites
where npm >nul 2>nul || goto prerequisites
node -e "if(process.versions.node.split('.')[0] !== '24') process.exit(1)" || goto prerequisites
uv sync --python 3.13 --frozen || exit /b 1
pushd frontend
call npm ci || exit /b 1
call npm run build || exit /b 1
popd
if "%~1"=="--install" exit /b 0
:run
".venv\Scripts\python.exe" -X utf8 -m scripts.workspace %*
exit /b %errorlevel%
:prerequisites
echo Install uv and Node.js 24 with npm. See docs\DEPLOYMENT-GUIDE.md
exit /b 1
