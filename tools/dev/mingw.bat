@echo off
set "PATH=I:\Claude Projects\Diablo\NSD3 Windows Port\toolchain\llvm-mingw-20261117-ucrt-x86_64\bin;I:\Claude Projects\_SDKs\VSBuildTools2022\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;I:\Claude Projects\_SDKs\VSBuildTools2022\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
cmake -G Ninja -S I:\Recomps\MotorStorm\port -B I:\Recomps\MotorStorm\build\mingw -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_FLAGS=-D_WIN32_WINNT=0x0A00 -DCMAKE_CXX_FLAGS=-D_WIN32_WINNT=0x0A00 "-DPS3RECOMP_DIR=I:\Claude Projects\_SDKs\Recomp tools\ps3recomp" -DRECOMP_DIR=I:\Recomps\MotorStorm\generated\ppu -DSPU_DIR=I:\Recomps\MotorStorm\generated\spu || exit /b 1
cmake --build I:\Recomps\MotorStorm\build\mingw --parallel 14 -- -k 0
