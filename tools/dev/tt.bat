@echo off
set SRC=I:\Claude Projects\_SDKs\Recomp tools\ps3recomp
cmake -G Ninja -S "%SRC%" -B I:\Recomps\MotorStorm\build\tktests -DPS3RECOMP_BUILD_TESTS=ON -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl
if errorlevel 1 exit /b 1
ninja -C I:\Recomps\MotorStorm\build\tktests -k 0 -j 14
cd /d I:\Recomps\MotorStorm\build\tktests
ctest --timeout 120 -j 6
