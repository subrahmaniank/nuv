@echo off
setlocal
set "NV_DIR=%~dp0.."
python "%NV_DIR%\src\nv\__main__.py" %*
endlocal
