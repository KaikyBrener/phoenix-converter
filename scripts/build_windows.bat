@echo off
rem Atalho para scripts\build_windows.ps1 (pode ser executado com duplo clique).
rem Argumentos opcionais sao repassados, ex.: build_windows.bat -SampleDav C:\video.dav
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_windows.ps1" %*
echo.
pause
