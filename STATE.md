# State, 1 January 2027

The game boots, runs its menus and races. A driven race (throttle held by a script) shows the right picture at
1280x720, and the race clock keeps real time. Races are locked to 30 fps and keep that nearly all the time on the development PC
(Ryzen 7 9800X3D, 16 threads), also when it is limited to 6 threads. A real smaller PC is not tested. Figures under "Speed".

Works: menus, save data, bike screen, loading screen, race with 15 vehicles, sunlight and shadows, dust, motion blur,
auto exposure, HUD, crash camera. No Direct3D error in the last runs.

Not done or not checked:
- Films play, through Windows' own MPEG-2 decoder (libs/codec/vdec_mf.c).
- Sound: in a race some sound blocks are still empty (it was about 50%). The share changes a lot from run to run: 1 to 3% in one,
  5 to 16% in others, 19 to 40% in the worst. A limiter keeps the 8-channel mix from clipping in stereo (patch 0022). Nobody has judged it by ear.
- Races 1 and 2 (tickets 1 and 2) were driven to the finish by tools/autodrive.py; results, Retry, Continue, the save after a win and
  the unlocked second ticket work. Tickets 7, 10, 14, 18 and 21 were driven too, and with them all eight tracks: no device error, no
  crash. Some of those runs reached the results. The other tickets are untried, and so is driving a big rig.
- Smoke and dust are volume (3D) textures, drawn right since patch 0024.
- Fog and mist are drawn since patch 0025: FOGC.y is the fog factor, not the coordinate.
- Tickets 18 and 21 are very dark, most likely by design: 18 race 3 and 21 race 0 are night races (the disc has 3dsky_coyote_night and
  3dsky_dustdevil_night), 18 race 0 is a storm whose own settings are dim (sun 0.3 instead of 1.5, auto exposure 0). Not compared with
  a real PS3. Its missing fog was a fault and is fixed.
- Ticket 14 race 0 once showed a grey picture with a black vehicle. It did not come back in later runs; cause unknown.
- Ticket 14 race 3 once gave one nearly black picture with a teal band (build/runs/spd14/shot_162.png, brightness 24). Not reproduced:
  six more races, three with and three without patches 0026 and 0027, 56 pictures each from 0:00 to 0:25, were never darker than 51 and
  52. Cause not found (a camera inside the green truck, or a rare fault); nothing points at the two patches. Script: build/tools/dark.sh.
- The game's clock (0x605A14; fields 0x10 rate 60, 0x14 scale, 0x18 n, 0x1C compensation): every picture is n/60 s. 0x605BAC sets n: the
  menus 1 (0x4ECA90), the race 2 (0x4EE720). scripts/globalparams.lua has FrameRateMode("30Hz Lock"); the program compares that with
  "Compensation" only (0x3DE544). SWITCHES in tools/lift.py makes both switchable: MS_FPS60=1, MS_COMPENSATE=1.
- Dynamic resolution is switched off by reporting no GPU time (PS3RECOMP_GCM_REPORT_BUSY_SCALE=0, set in
  port/main.cpp). With it on, a shrunken picture is not scaled back up.
- Tests never make sound: tools/boot.py sets PS3_MUTE=1. The mixer still runs, so the sound figures stay valid.
- F11 / Alt+Enter full screen, F1 About (links recomp.fyi), data/settings.ini with the keys, the same settings in RecompLauncher.

## Build and run

- Disc: BCUS-98137 v01.00, in game/disc. EBOOT.elf SHA-256
  8e0abf4f611752f74f0f726f77f25e7bfef043c964451b96cffe5cf2089f3886.
- Toolkit: ps3recomp e85647a3 plus patches/ (`git am --keep-cr patches/*.patch`).
- `tools/lift.py` translates into generated/ (never published), `tools\build.bat 14` builds the port.
- `sh tools/race.sh NAME 185 --shot 160` drives the menus into the first race and saves pictures in build/runs/NAME.
  `DRIVE="118:0x0200:80"` in front holds the throttle.
- Debugging: RSX_CAP=frame:count:stride with RSX_CAP_DIR writes every render target and a list of the draws,
  FP_DUMP and VP_DUMP write the shaders, PERF=1 prints timing, RSX_SHADOW_LIT=1 switches shadows off.

## Speed and sound

- The game's mixer makes two blocks a round and has 10.7 ms for it. A round that takes longer leaves empty blocks: gaps.
- Its three sound plugins are loaded while the game runs, have no translated code and go through the interpreter
  (runtime/spu/spu_interp.c). That now keeps decoded instructions and runs its step inside the loop.
- The SPU code is built with AVX2 (`SPU_AVX2`, on by default in port/CMakeLists.txt), with -ffp-contract=off so results do not
  change. release/setup.py does the same on a PC that has AVX2, and builds without it elsewhere; there the sound is slower and
  has not been measured. A finished install moved to a PC without AVX2 has to be built again: delete game/ready.txt.
- The drawing thread was the limit for the picture. Constants of a draw now go to CPU-cached memory and are shared by draws that do
  not change them, and what is the same for all vertices of a draw is worked out once.
- Per draw (patches 0026 and 0027): shader programs are read once and hashed 8 bytes a step, vertices are decoded with SSE, and
  texture views are made once and copied. Crowded start line of the first race, 8 readings each, mean: 20.4 fps before, 22.7 fps after.
  The drawing thread now waits for the game about a fifth of the time; most of the rest is `rsx_fetch16` and `upload_vp_ix`.
- Measuring: one race at a time, on an otherwise idle PC, from about 105 s after the start (the race) on.
  `sh tools/race.sh NAME 130 --set PERF=1 --set AUDIO_RATE=1` prints frames per second and the share of empty blocks ("silent").
  Loading screens count as silent. A sampling profiler on the sound thread makes gaps of its own: never read both from one run.
- Checks: VTX_PLAN_CHECK=1 compares every vertex with the old way, SPU_DISPATCH_CACHE=shadow every function lookup.

## Speed on 31 December (version 0.5.0)

- The first race of every track as a very first start (empty shader cache, list of the first two tracks), normal 30 fps lock, test driver,
  frames per second over 20 pictures. Start = the first 300 pictures. Other programs used 3 to 6 cores, at Coyote Rage 10.

  | Track | start, mean / lowest | later, mean / lowest |
  |---|---|---|
  | The Grizzly | 29.8 / 28.9 | 30.0 / 28.5 |
  | Coyote Rage | 29.1 / 23.5 | 29.9 / 24.5 |
  | Rain God Mesa | 29.5 / 24.4 | 29.8 / 21.1 |
  | The Mudpool | 30.0 / 29.9 | 29.5 / 16.6 |
  | Rockhopper | 29.7 / 27.8 | 29.8 / 20.0 |
  | Dust Devil | 29.4 / 24.0 | 29.8 / 20.7 |
  | The Tenderizer | 29.7 / 26.0 | 29.9 / 26.0 |
  | Sidewinder Gulch | 29.1 / 21.4 | race too short to say |

  The list now has the pipelines of all eight (173); the other races of a track can still need a few new ones. With it, on a quieter PC:
  Coyote Rage 29.9 / 28.5 and 30.0 / 29.9, Rain God Mesa 30.0 / 29.9 and 29.9 / 22.2, no reading under 28 because of new effects. What
  is left are single waits for the game of up to half a second, cause not looked into.
- The 0.5.0 zip itself: setup 184 s on 16 threads, first and second start of The Grizzly 29.8 to 30.0 fps per 5 s, no lost sound; it starts
  with a damaged list and without one. The graphics driver keeps its own cache here, so a first start on another PC can still stutter.
- Not tried with 0.5.0: sound by ear, an AMD or Intel graphics card, a PC without AVX2, setup from an .iso, RecompLauncher.
- The Mudpool (15 vehicles, the heaviest), frames per second in the first 40 s / later: 22.1 / 28.9 in the morning, 29.9 / 30.0 with a
  filled shader cache now. Lost sound there: up to 33% before, 0% now.
- What made it faster: x86-64-v3 and one address check instead of up to six in the PPU code (PPU_MM_FLAT); guest registers in C
  locals (`--reg-locals`); SPU floats truncated by the processor (SPU_FLOAT_RZ, needs AVX2 and FMA; the log says "on"); a pool of SPU
  threads; SPU_MFC_LOOKUP_CACHE=1; the main thread sleeps until a flip is done instead of polling.
- First start of a track: shaders, pipelines, texture heaps and upload buffers are made in the menus and the loading screen, from
  shaders/list.txt: checksums, lengths and drawing states, nothing of the game. RSX_SHADER_LIST_OUT=file records such a list,
  tools/check_shader_list.py checks and joins them. Pictures over 35 ms because of drawing or loading: first race 24 -> 1, The
  Mudpool 45 -> 0. Later starts read data/shaders.
- 6 threads (affinity 0x555 on the development PC), The Mudpool: 16.5 / 19.2 -> 26.3 / 27.9 fps. That test still had two vertex helpers
  that a real 6-thread PC does not get (fixed since, not raced again), so expect less there.
- Merged chunks and register locals for the SPU code gave no gain and are not used.
- Two runs of the same program differ by up to 6 fps without the lock. Compare only races with about the same load from other programs.

## Speed on fewer processor threads (version 0.5.1)

SPU threads that spin on a cache line nobody writes now give their core away (runtime/spu/spu_line_spin.h; SPU_LINE_SPIN=0 turns it off).
Havok's helpers wait for each other that way; on a small processor they held the cores the thread with the work needed. 15 vehicles,
this PC limited to so many threads (each faster than one of an older PC), one race each; first 40 s / rest, off -> on. **Development
build (clang-cl), not what a player gets:**

| Race | fps | sound missing | Havok wait a picture | longest |
|---|---|---|---|---|
| The Mudpool, 6 threads | 26.7 / 27.5 -> 29.4 / 30.0 | 3.0-4.6% -> 0% | 16.0 -> 5.5 ms | 262 -> 35 ms |
| Rain God Mesa, 6 threads | 27.5 / 28.4 -> 29.7 / 30.0 | 1.7-5.3% -> 0% | 12.7 -> 5.1 ms | 169 -> 25 ms |
| The Mudpool, 4 threads | 1.5 / 1.1 -> 23.6 / 26.9 | 65-73% -> 0-0.1% | 794 -> 19.1 ms | 1693 -> 96 ms |

An earlier Mudpool pair on 6 threads gave the same (27.4 / 28.4 -> 29.7 / 29.9). 16 threads: no difference, 58.2 / 58.9 fps without the
frame lock. Not tried: a real PC with 4 or 6 threads.

**A player's build (llvm-mingw) was worse than ours up to 0.5.0.** Its lock for shared SPU lines (runtime/spu/spu_coherency.c) was a bare
spin without pause, yield or sleep, because the careful one stood behind `_MSC_VER`; its volatile accesses did not keep others in order
(now `-fms-volatile`, in the library and in release/setup.py); an SPU's halt unwound the host stack. All fixed in 0.5.1, as is a
stwcx. that could be lost under an SPU's first PUTLLC (both builds). Figures for players come from the package from now on, with
the package's compiler. The package with only the spin change, The Grizzly, 6 threads, three races each: 25.2, 26.9, 27.4 fps without
it, 29.3, 29.6, 29.4 with it; 2.0 to 3.8% of the sound was still missing, and at low priority it froze for 1.9 and 2.4 s.

**The released 0.5.1 zip** (toolkit 41b7678f, project b60e299), The Grizzly, from 1:55 on, normal 30 fps lock:

| Threads, priority | fps | longest picture | sound missing |
|---|---|---|---|
| 6, normal (3 races) | 29.98, 29.97, 29.92 | 48, 46, 89 ms | 0% |
| 6, low (2 races) | 29.95, 29.97 | 53, 48 ms | 0% |
| 4, normal (2 races) | 29.55, 29.40 | 80, 76 ms | 0% |
| 4, normal, only the spin change | 22.56 | 316 ms | 20.7% |

While a race loads one picture takes about 145 ms, on 16 threads too. The fixes were tested together: which one removed the freezes is not
known. Limits: one track, and this PC tied to fewer threads. A player's i5-8400 (6 threads) with 0.5.0 had 15 to 20 fps in the first
seconds of a race, clearly less than this PC on 6 threads, so 30 there is not a given.

## Stretched shapes on crowded start lines (fixed in 0.4.0)

The index buffer of a frame was full (2,097,152; Dust Devil needs up to 2.4 million). Draws then took a path that cannot carry
strips across batches. VP_MAX_INDICES is now 1 << 23, and the log says "index buffer full" if it ever happens again.

## Version 0.5.5, 2 January

Picture settings and two cheats, all off at first (see "Settings for players"). With all of them off it draws as 0.5.4 did.

- **Cheats** are run-time switches in the translated code (`tools/lift.py`, `--insn-patches` with `"when": "r31+0x12C"`: only the player's vehicle).
  Driven on The Grizzly: endless boost kept the heat at 0.00 (without it 2.00 and an explosion); no damage kept the condition at 100 through 53 hits, and
  nothing wrecked us in 91 hits with boost overheating. Opponents still wrecked.
- **Antialiasing** was wrong in a race at first though the test passed. Three causes, all in the test now: a pass that writes only depth names the depth surface as its colour
  target; a pass names its colour address as depth without using it, and from then on the motion surface at 0x01F90000 was taken for depth; the picture a title
  writes into its display buffer itself was copied in the wrong size (graphics device lost below 100 %).
- **Render scale** 200: the scene is drawn on its side, 1440x2560, and the shared depth buffer was only 2048 high: the right fifth stayed black.

- **No damage does not hold a motorbike up**: it can still tip over, and the game still puts a stuck or lying vehicle back on the track (2 to 4 times in 100 s with our
  driver, with the cheat on or off). That is another rule of the game than the wreck.

The released package beside the one of 0.5.4, in turns, two starts each; first half minute of the race:

| Package | Track | Threads | fps | Longest picture | Memory at most |
|---|---|---|---|---|---|
| 0.5.4 | Rockhopper | 6 | 29.8 to 30.0 | 35, 36 ms | 1413, 1414 MB |
| 0.5.5 | Rockhopper | 6 | 29.8 to 30.0 | 35, 36 ms | 1434, 1417 MB |
| 0.5.4 | Mudpool | 6 | 29.8 to 30.0 | 36, 36 ms | 1454, 1453 MB |
| 0.5.5 | Mudpool | 6 | 30.0 | 38, 37 ms | 1480, 1462 MB |
| 0.5.5 | 8 tracks | 16 | 29.8 to 30.0 | 34 to 38 ms | 1500 MB |
| 0.5.5, antialiasing 2 | Mudpool | 6 | 30.0 | 36 ms | 1480 MB |
| 0.5.5, 50 %, no shadows, no blur | Mudpool | 6 | 29.8 to 30.0 | 39 ms | 1316 MB |
| 0.5.5, antialiasing 2, 200 %, 16x | Rockhopper | 16 | 30.0 | 36 ms | 1484 MB |

No equal, lost or unshown picture in any of them; 21 million vertices read both ways without a difference. Two races in a row (Grizzly, then the
next one, 6 threads, 450 s): 29.4 to 30.0 fps in both, longest picture 106 ms in the first and 145 ms at the start of the second, 1496 MB at most.
Both cheats set in data/settings.ini of the released package: motorbike and truck, 113 hits, condition 100 and never wrecked; boosting a quarter of the time, heat 0.00.
Not tested: a real older PC, AMD or Intel graphics, the menus looked at with every setting.

## Version 0.5.4, 1 January

Two changes in the toolkit (motorstorm-30-walk ed75f7c9 and motorstorm-30-vbchunk 08199f7c, merged as 9ed8216e); nothing in the game's own code.

| Change | Switch | As before |
|---|---|---|
| A picture's vertices go into pieces of 32 MB that are made when needed, not 512 MB at once | RSX_VERTEX_ROOM | 0 |
| Vertices are read 16 at a time; registers, constants and microcode of the command stream in blocks | VTX_BATCH, RSX_METHOD_TABLE | 0 |

The released package beside the one of 0.5.3, in turns, 6 threads, two starts each, first half minute of the race:

| | 0.5.3 | 0.5.4 |
|---|---|---|
| Peak memory, Rockhopper | 1,553 and 1,549 MB | 1,426 and 1,404 MB |
| Peak memory, The Mudpool | 1,591 and 1,588 MB | 1,393 and 1,379 MB |
| Drawing thread, processor time a picture, 3,500 draws and more | 23.6, 24.1, 24.0, 24.2 ms | 21.3, 21.0, 20.2, 20.7 ms |

- All eight tracks with 16 threads: 29.8 to 30.0 fps per 5 s, longest picture 45 ms at most, no lost draws. VTX_PLAN_CHECK=1: more than 20 million vertices, 0 different. Update over 0.5.3 with the saves kept.
- 0x087A0001 in a [status] line ("not shown") is DXGI_STATUS_OCCLUDED: something covered the window or the screen was off. It came up with 0.5.3 and 0.5.4 and is no fault of the game.
- test_status_line shown1 has only 10 ms to spare and can fail on one late picture (918 of 920 ms, 618 of 620): run it again alone before looking for a fault. Its limits need more room.
- Slowest 5 s with 6 threads, four undisturbed starts each: 0.5.3 29.0, 0.5.4 28.8 fps. Left out: h_m4b, h_m3c, h_m4d, h_r4c. Other programs (a cargo build in the last three) used up to 12 of
  the 16 threads; 0.5.3 went down to 10.2 fps and 0.5.4 to 12.6. The Mudpool once more on a quiet PC with 0.5.4 (h_m4c): 30.0 fps, longest picture 42 ms.
- Two races in a row in one session, 6 threads: 29.8 to 30.0 fps in every 5 s of both, longest picture in a race 39 ms, peak memory 1,475 MB. The same start
  while another program was being compiled went down to 1 fps twice for 20 s in race 2, with the game on 0.6 to 0.8 of a core instead of 2.8. PASS in
  races.py does not look at the speed: read the [status] lines.
- Not tested: as listed under 0.5.3.

## Version 0.5.3, 1 January

0.5.2 was packed and tested but not put online. 0.5.3 has everything of it (next section) and three changes, each with a switch back:

| Change | In release/launcher.c | As before |
|---|---|---|
| What the draws use is kept in the PC's own memory (CPU-cached upload buffers) | RSX_UPLOAD_MEM=2 | 0 |
| The sound threads really sleep their waits of 150 us and more | PS3_USLEEP_WAIT_US=150 | 0 |
| A draw that samples its own target reads a copy of it: mud on the screen | on by itself | RSX_SELF_COPY=0 |

- **Upload memory.** With Resizable BAR the driver puts upload heaps in the card's own memory. While the card saved power (P8, P5) the drawing
  thread then took much longer; why is not known. The Mudpool, card left alone, lowest 5 seconds of each start: with 0 26.8 and 27.8 fps (16
  threads), 22.8 and 26.6 (6 threads); with 2 29.8 or more in 6 of 6. RSX_UPLOAD_MEM=3 keeps only vertices, indices and constants in the PC's
  memory: as fast, 130 to 240 MB less, but it had single long pictures 2 did not have. Cost of 2: about 1,600 MB of the PC's memory in use
  instead of 800, and 400 MB of the card's instead of 1,200. A card without Resizable BAR is untested.
- **Short sleeps.** The Mudpool, two starts each, on / off, above 3,000 draws: 6 threads 30 / 30 fps and 98 / 122 ms of processor time a
  picture; 4 threads 29.6 and 28.8 / 26.7 and 27.0 fps, 102 / 132 ms. Gaps in the sound the same. The first package with it stood still in
  the menu, without sound: the timer was kept in `__declspec(thread)`, which MinGW clang ignores with only a warning, so all threads shared
  one. Write `_Thread_local`. The library build and the player's build now stop at an unknown attribute; for that setup.py compiles with
  `-Wno-everything -Werror=unknown-attributes`, because `-w` silences the error too.
- **Mud.** RSX_TEST_STAMP=2AE1080:90 puts test patches on the screen every 90 pictures (in a picture drawn in parts only now and then, because
  the count goes up with every part).
- The package: one start on each of the eight tracks at 29.4 to 30.0 fps per 5 s, nothing lost; 17 starts on The Mudpool and Rockhopper in which
  no picture stood still; update over 0.5.1 and 0.5.2 with the saves kept. Single long pictures are left: 163 ms once on 4 threads, 124 ms
  once on Coyote Rage, cause open (perhaps the test driver, which rewrites its control file 40 times a second).
- Not tested: sound by ear, full screen, a real controller, a race to the finish, AMD and Intel cards in a race (the toolkit's pixel tests pass on
  AMD graphics), a PC without AVX2, a really old PC.

## The picture stood still while the game went on (fixed in 0.5.2)

A picture had room for 4096 draws. What came after them was dropped without a word: first the instruments, then the draw that
puts the finished picture on the screen, and without that one nothing new was shown. The game went on, so the log kept saying 30 fps.
The Mudpool reached that limit most (28 of 57 measured races, up to 10 s in one go), Rockhopper in 2 of 5; the other tracks stayed
under it, Rain God Mesa only just (4060). Proved with the released 0.5.1: 43 pictures not shown and 8,426 draws lost in one race, at 30.0 fps.

There is room for 16384 draws now, and a picture that fills any of its tables is drawn in parts, so its end is never lost
(make_room in rsx_d3d12_backend.c; RSX_MAX_DRAWS=700 forces parts for a test). The [status] line now ends with "draws lost ..." or
"not shown ..., longest ... ms" when that happens, and a device that is gone is named with its error code.

Measured with the package 0.5.2-test1 beside 0.5.1 (with only the counter added), the first half minute of each race:

| Race | 0.5.1: pictures stood still in | 0.5.2-test1 | fps of both |
|---|---|---|---|
| The Mudpool, 16 threads | 0 of 2 starts | 0 of 5 | 30 |
| The Mudpool, 6 threads | 2 of 2 (81 and 108 not shown) | 0 of 2 | 30 |
| The Mudpool, 4 threads | 3 of 6 (46 to 97) | 0 of 7 | 0.5.1 24 to 29, new 23 to 30 |
| Rockhopper, 16 and 6 threads | 2 of 2 (97 and 92) | 0 of 2 | 30 |

Ten of the 16 new starts went over 4096 draws by the window title, up to 4602. On 4 threads the new one is not slower at the same number
of draws: above 3000 draws a picture 27.2 fps before and 27.1 after (4 starts each), 16.5 and 16.7 ms of the drawing thread. Crowded pictures
take longer there because everything in them is drawn now (4000 draws and more: 23 to 25 fps). Memory is the same within the spread.

**Slower while the PC is in use.** All starts in that table ran while the screen of the development PC was locked. While the PC was in use, the
busiest seconds on The Mudpool went down to about 25 frames a second with 16 threads and about 20 with 6; while nobody used it they stayed
at 30. Version 0.5.1 did the same. On our PC this happens when the graphics card goes into its power saving state; fixed in 0.5.3, see above.
Measured with PERF=1 on 16 threads, two starts each, in turns: card left alone (P8 and P5, memory at 405 to 810 MHz) the drawing thread's walk took
16.7 to 21.2 ms a picture at 3,000 to 4,000 draws, lowest 5 seconds 27.2 fps; card kept awake by a small copy program (P3, 7001 MHz) 9.9 to 11.8 ms
and 29.8 fps. Nobody logged the card's state in the older starts. With Resizable BAR the driver puts upload heaps in the card's own memory.

The log itself stopped at 1.8 MB, [status] lines included. Since 0.5.2 those lines, a failed Present and a crash have a reserve of
their own (release/log.h); tools/dev/logtest.py tests that. Below 2 MB in all, which is what RecompLauncher sends.

## Race starts with a black picture, about one in eight (fixed in 0.2.0)

Two causes together. The toolkit skips the graphics queue's semaphore waits unless GCM_SEMA_ACQUIRE=1, so the queue ran past
commands that SPU jobs had not written yet. And the game gives the graphics chip 4 s for a frame, then resets it: the first race
frame compiles its shaders and takes longer. tools/lift.py changes that limit (PATCHES) before it translates.

## Settings for players

`data\settings.ini`, read by the launcher (`release/settings.h`), which sets one environment variable for each; the same names and
values are in `recomplauncher.json`. `tools/dev/settingstest.py` checks both against each other. Left out on purpose:

- **60 fps** (MS_FPS60). The game then works out twice as many pictures, and the processor is what holds slow PCs up: even 16
  threads of the PC it was made on reach only about 58 on The Mudpool. Its clock moves 1/60 s a picture, so below 60 the race runs
  in slow motion unless MS_COMPENSATE=1. Physics, opponents, cameras and effects were never checked with the shorter step.
- **Vsync off** (D3D12_VSYNC). With the lock at 30 it wins nothing and the picture can tear.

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
- Tests: 57 of 57 toolkit CTests; 187 of 192 Python tests (the other five failed before too: three need `cc`, test_ppu_ctr64 wants its own
  Visual Studio environment, test_spu_program_pipeline fails on the starting commit as well). About 40 of them skip on Windows.

## Test driver

`sh tools/autodrive.sh NAME SECS` drives the first race by following the other vehicles. LAPS=1 starts on the last lap,
KEYS="14:4000,16:4000" presses buttons after the finish (seconds:mask). Guest addresses it uses, from the race object M:
- records of 0xC0 bytes per vehicle at M+0x5170: +4 place, +8 and +0xC laps, +0x80 position; M+0x60A0 is the player's number.
- laps in the race: *(0x10138098)+0xC4. Laps count crossings, and the grid is behind the line: the race ends when laps > total.
- 0x159460 handles a crossing; the menu after the race is state 0x688 of the screen object, and hides after 150 idle updates (0x4659A8).
