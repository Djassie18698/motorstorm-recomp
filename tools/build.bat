@echo off
rem Step 4: compile and link. Needs generated\ from tools\lift.py. Usage: tools\build.bat [jobs]
setlocal
set "ROOT=%~dp0.."
if not defined RECOMP_TOOLS set "RECOMP_TOOLS=I:\Claude Projects\_SDKs\Recomp tools"
set "J=%~1"
if "%J%"=="" set "J=12"
if not exist "%ROOT%\build\port\build.ninja" call "%~dp0env.bat" cmake -S "%ROOT%\port" -B "%ROOT%\build\port" -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl "-DPS3RECOMP_DIR=%RECOMP_TOOLS%\ps3recomp" "-DRECOMP_DIR=%ROOT%\generated\ppu" "-DSPU_DIR=%ROOT%\generated\spu" || exit /b 1
call "%~dp0env.bat" cmake --build "%ROOT%\build\port" --parallel %J%
