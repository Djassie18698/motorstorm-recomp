@echo off
call "%~dp0env.bat"
if not exist "%~dp0..\build\tools" mkdir "%~dp0..\build\tools"
cl /nologo /O2 /Fo"%~dp0..\build\tools\\" /Fe"%~dp0..\build\tools\stacks.exe" "%~dp0stacks.c" dbghelp.lib
