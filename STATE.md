# State, 30 December 2026

- Step 1 done: VS 2022 Build Tools (Clang 19.1.5, CMake 3.31, Ninja, Windows SDK) in
  I:\Claude Projects\_SDKs\VSBuildTools2022. Start tools through tools\env.bat, e.g. `tools\env.bat cmake ...`.
  ps3recomp 4e8f3ca8 (branch motorstorm) builds in 21 s. The toolkit's CI uses Clang 22; ours is 19.
  Tests: 21 of 21 C tests, 118 of 119 Python tests. test_milestone needs the path to vcvars64.bat given by hand,
  test_error_bases needs GCC (msys64), test_spu_event_producers does not compile with MinGW GCC.
- Step 0 waits for the game. tools\survey.py is ready and tried on two RPCS3 test programs.
- To decide: disc. BCUS98137 v01.00 (Windows and PS5 ports) or BCES00006 v03.10 (macOS ports).
- recomp.fyi: .recomp.json is written and valid; it counts once this folder is a public repository.
- Earlier ports of this game exist, one of them on Windows. See PLAN.md.
