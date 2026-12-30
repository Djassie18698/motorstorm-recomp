@echo off
rem Opens the compiler environment for this project, then runs what follows: env.bat cmake ...
set "PATH=C:\Program Files (x86)\Microsoft Visual Studio\Installer;%PATH%"
call "I:\Claude Projects\_SDKs\VSBuildTools2022\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
set "PATH=I:\Claude Projects\_SDKs\VSBuildTools2022\VC\Tools\Llvm\x64\bin;I:\Recomps\MotorStorm\.venv\Scripts;%PATH%"
%*
