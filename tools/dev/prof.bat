@echo off
cd /d "%~dp0"
clang-cl /nologo /O2 /W0 prof.c /Fe:prof.exe dbghelp.lib winmm.lib user32.lib
