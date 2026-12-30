# State, 30 December 2026

- Step 1 done: VS 2022 Build Tools (Clang 19.1.5, CMake 3.31, Ninja, Windows SDK) in
  I:\Claude Projects\_SDKs\VSBuildTools2022. Start tools through tools\env.bat, e.g. `tools\env.bat cmake ...`.
  ps3recomp 4e8f3ca8 (branch motorstorm) builds in 21 s. The toolkit's CI uses Clang 22; ours is 19.
  Tests: 21 of 21 C tests, 118 of 119 Python tests. test_milestone needs the path to vcvars64.bat given by hand,
  test_error_bases needs GCC (msys64), test_spu_event_producers does not compile with MinGW GCC.
- Step 0 done: docs/SURVEY.md, verdict yes. Disc chosen: BCUS-98137 v01.00, in game/disc (never published).
- Step 2 partly done: program hashes noted and equal to the PS5 port's. Archive cache_ps3.dat not checked yet.
- Next: step 3, translate. Read the Windows port (MIT) first. The PS5 port's scripts are GPL-3.0: using them
  would make this project GPL-3.0. The PS5 port uses ps3recomp e85647a3, newer than our 4e8f3ca8.
- recomp.fyi: public repository made, .recomp.json at its root.
- Earlier ports of this game exist, one of them on Windows. See PLAN.md.
