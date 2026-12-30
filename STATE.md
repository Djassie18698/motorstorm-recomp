# State, 30 December 2026

The game boots, runs its menus and races. A driven race (throttle held by a script) shows the right picture at
1280x720, 40 fps on the development PC, and the race clock keeps real time.

Works: menus, save data, bike screen, loading screen, race with 15 vehicles, sunlight and shadows, dust, motion blur,
auto exposure, HUD, crash camera. No Direct3D error in the last runs.

Not done or not checked:
- Films play, through Windows' own MPEG-2 decoder (libs/codec/vdec_mf.c).
- Sound: the three MultiStream plugins run interpreted. Output has not been judged by ear.
- Races 1 and 2 (tickets 1 and 2) were driven to the finish by tools/autodrive.py; results, Retry, Continue, the save after a win and
  the unlocked second ticket work. Tickets 3 to 21 are untried.
- 30 fps logic: the retail time-step patches are not in yet: 0x13030 (0 to 1), 0x13034 (2 to 1),
  0x400400 and 0x40044C.
- Dynamic resolution is switched off by reporting no GPU time (PS3RECOMP_GCM_REPORT_BUSY_SCALE=0, set in
  port/main.cpp). With it on, a shrunken picture is not scaled back up.
- F11 / Alt+Enter full screen, F1 About (links recomp.fyi), data/settings.ini with the keys, the same settings in RecompLauncher.

## Build and run

- Disc: BCUS-98137 v01.00, in game/disc. EBOOT.elf SHA-256
  8e0abf4f611752f74f0f726f77f25e7bfef043c964451b96cffe5cf2089f3886.
- Toolkit: ps3recomp e85647a3 plus patches/ (`git am patches/*.patch`).
- `tools/lift.py` translates into generated/ (never published), `tools\build.bat 14` builds the port.
- `sh tools/race.sh NAME 185 --shot 160` drives the menus into the first race and saves pictures in build/runs/NAME.
  `DRIVE="118:0x0200:80"` in front holds the throttle.
- Debugging: RSX_CAP=frame:count:stride with RSX_CAP_DIR writes every render target and a list of the draws,
  FP_DUMP and VP_DUMP write the shaders, PERF=1 prints timing, RSX_SHADOW_LIT=1 switches shadows off.

## Race starts with a black picture, about one in eight (fixed in 0.2.0)

Two causes together. The toolkit skips the graphics queue's semaphore waits unless GCM_SEMA_ACQUIRE=1, so the queue ran past
commands that SPU jobs had not written yet. And the game gives the graphics chip 4 s for a frame, then resets it: the first race
frame compiles its shaders and takes longer. tools/lift.py changes that limit (PATCHES) before it translates.

## The download

`python release/make_release.py VERSION` packs it: MotorStorm.exe (release/launcher.c), release/setup.py, the translator, the
runtime library built with llvm-mingw, and a cut-down llvm-mingw and Python. The setup makes the game from the player's own copy.
The runtime library comes from build/mingw: CMake with clang from llvm-mingw and -D_WIN32_WINNT=0x0A00 (only its link step
fails, on the Direct3D libraries, which setup.py adds).

## What the picture needed

- Fragment constants belong to the draw, not to the pipeline.
- H and R registers are one storage: the motion vector is left in H0.xy and unpacked from R0.x.
- Depth: 0xB0 textures compare; a pass with depth off must not take a depth surface (90 reflection faces a frame did).
- The PPU reads the 64x64 exposure surface back (RSX_LAND_TARGETS=02A30480).
- Tests: 42 of 42 toolkit CTests, 123 of 123 shader checks. The Python tests were not rerun after the last changes.

## Test driver

`sh tools/autodrive.sh NAME SECS` drives the first race by following the other vehicles. LAPS=1 starts on the last lap,
KEYS="14:4000,16:4000" presses buttons after the finish (seconds:mask). Guest addresses it uses, from the race object M:
- records of 0xC0 bytes per vehicle at M+0x5170: +4 place, +8 and +0xC laps, +0x80 position; M+0x60A0 is the player's number.
- laps in the race: *(0x10138098)+0xC4. Laps count crossings, and the grid is behind the line: the race ends when laps > total.
- 0x159460 handles a crossing; the menu after the race is state 0x688 of the screen object, and hides after 150 idle updates (0x4659A8).
