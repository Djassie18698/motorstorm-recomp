# MotorStorm (PS3, 2006) as a PC game: read this first

A static recompilation: the game's PS3 program is translated to C/C++ and built as a Windows program on top of the
ps3recomp toolkit. Read `STATE.md` next: what works, what does not, how to build, test and measure, and why each fix was made.
`PLAN.md` is the original plan, `README.md` is for players.

Repository: https://github.com/Djassie18698/motorstorm-recomp. Latest release: v0.5.3 (January 2027). 0.5.2 was packed and tested but not put online; 0.5.3 has
everything of it.

## Rules

- **Tests make no sound and stay off the screen.** The owner heard a test game run in the background once and does not want that
  again. `tools/boot.py` and `tools/dev/playtest.py` set PS3_MUTE=1; keep that in every new way to start the game.
- **Never publish anything of the game**: no disc files, EBOOT, firmware, keys, or code in `generated/`. `.gitignore` ignores
  everything except a list. The download holds only our own code; the player's PC builds the game from the player's own copy.
- Do not touch the player's saves: `play/` is the owner's playable copy. Copy `play/data/saves` before a test there, and put it back.
- Test games read every plugged-in Xbox controller, also in the background, and make it rumble: set PAD_NO_CONTROLLER=1
  (tools/autodrive.sh does). A game that runs from `play/` is the owner playing: never close it, and run no race beside it.
- Run one game at a time, and only close games you started. Before measuring, check that the PC is idle (`tools/dev/busy.ps1`).
- Report what was measured and what was not. Sound can only be measured by an AI; the owner has to judge it by ear.
- The game mentions https://recomp.fyi/ (F1, About) so people can find it. Keep that.
- Explain things to the owner in plain language.

## Where things are

| | |
|---|---|
| `port/` | our program around the translated game (CMake) |
| `tools/` | `lift.py` translates, `build.bat` builds, `race.sh` / `boot.py` start tests |
| `tools/dev/` | measuring and debugging tools, below |
| `patches/` | our changes to the toolkit, in order |
| `release/` | launcher, the setup that runs on the player's PC, `make_release.py` |
| `generated/`, `build/`, `game/`, `play/` | not in git: translated code, builds and runs, the disc, the playable copy |

The toolkit is a separate checkout, on the development PC in `I:\Claude Projects\_SDKs\Recomp tools`. Version 0.5.3 is the folder
`ps3recomp-30-053`, branch `motorstorm-30-053-selfread`, 2e06d2f0 (`ps3recomp-30`, branch `motorstorm-30`, is still 0.5.1):
ps3recomp at e85647a3 plus `patches/`. Commit a change there first, then, inside that folder, export all patches (the branch has
merges in it, so plain `git format-patch` does not give patches that apply):

    sh I:/Recomps/MotorStorm/tools/dev/export_patches.sh motorstorm-30-053-selfread I:/Recomps/MotorStorm/patches "<another worktree>"

On another PC: clone this repository and https://github.com/sp00nznet/ps3recomp, check out e85647a3, `git am --keep-cr patches/*.patch`, set
`RECOMP_TOOLS` to the folder that holds `ps3recomp`, and put the owner's own disc files in `game/disc`. Visual Studio Build Tools
with clang-cl, CMake, Ninja, ffmpeg and a Python environment in `.venv` are needed too; paths are in `tools/env.bat`.

## Working

    tools\build.bat 14                       build the development version (build/port/MotorStorm.exe)
    sh tools/race.sh NAME 130 --shot 125     drive the menus into the first race, picture in build/runs/NAME
    sh tools/dev/tk.sh NAME TICKET RACE SECS another ticket (needs a save with all tickets in build/sv/all)
    NOPROF=1 sh tools/dev/bench.sh NAME      frame rate and missing sound in a race
    sh tools/dev/bench.sh NAME               the same with a profile of the sound and drawing threads (this slows the sound)
    tools\dev\ttv.bat                        the toolkit's 61 tests
    python tools\dev\logtest.py              the launcher's log: what it keeps when it gets full (in the environment of tools\env.bat)

Several scripts in `tools/dev` have this PC's paths in them (`I:\Recomps\MotorStorm`, the toolchains): change those on another PC.
Build the profiler once: `tools\env.bat tools\dev\prof.bat`. The race starts about 105 s after the game does. Useful settings: PERF=1,
AUDIO_RATE=1, AUDIO_WAV=file, SPU_INTERP_STATS=5, VTX_PLAN_CHECK=1, SPU_DISPATCH_CACHE=shadow, RSX_VOLUME_TEX=0, AUDIO_CLIP=1.

Release: `tools\dev\mingw.bat` (its last link step fails, that is expected), `release/make_release.py X.Y.Z` (its environment
variables are at the top of the file), `tools/dev/schema.py`, set up from the unpacked zip, unzip over `play/`, `tools/dev/playtest.py play NAME 142 60,122,138`, look at the
pictures, then `gh release create`.

## Where things stand (1 January 2027, 22:30)

v0.5.3 is online and in `play/`. The next version has not been started; other sessions may still be working on their own branches. The owner wanted to stop here and look at where
we stand first, and has not said yet whether the memory saving goes into the next version: ask. These branches are only on this PC
(toolkit worktrees `ps3recomp-30-<name>`, all on top of 2e06d2f0):

| Branch | What | State |
|---|---|---|
| `motorstorm-30-vbchunk`, 08199f7c | a picture's vertices in pieces of 32 MB instead of 512 MB at once (RSX_VERTEX_ROOM=0: as before) | done and tested alone, not in a release |
| `motorstorm-30-walk`, ed75f7c9 | cheaper reading of RSX commands and vertices | another session's; check that it is final |
| `motorstorm-30-settings`, 70fd5679, and the same name in this repository, 51e0db4 | picture settings for the player | another session's; not merged |
| `motorstorm-30-vbroom`, 78202c32 | buffers that grow | do not merge: it used more memory, not less |

Merge order: walk, then vbchunk, then settings. Then make the package and test that exact zip.

vbchunk in 16 races, mean peak memory with pieces / before: The Mudpool 1,474 / 1,614 MB, with 6 threads 1,382 / 1,585, Rockhopper 1,452 / 1,593,
Dust Devil 1,390 / 1,600. Same speed (29.4 to 30 fps) in 14 of them. The second Rockhopper pair dropped to 20 (pieces) and 24 fps (before) while
other programs used 6 cores; that is the likely cause, not proven. Repeat that pair on a quiet PC.

Lessons for testing:

- A result counts only for the program that was tested: give every toolkit its own build folder, stop when a build fails, and look at the time
  stamp of the test program. Once 0.5.3 was reported as tested while the tests of 0.5.2 had run. `build/s30/installer/present/mg_tests.sh
  <toolkit folder>` does this with the package's compiler (61 C tests and 10 sync tests).
- Compare two versions in turns, and once more in reverse order. One start each says little.
- On this PC all builds and races go through `build/s30/lk.sh COMMAND`, one at a time. It waits while the owner plays or while Windows has less
  than 8 GB left to promise; `python build/wait_first.py --look` says why. Many open Claude sessions use up that memory. Do not get around the wait.
- Never change a shell script or the toolkit's source while it is running or being compiled.

## Next, in this order

0. Ask the owner about the next version (above), and to play one whole race with sound and a real controller: nobody has judged that for 0.5.3.

1. **Older processors with 4 or 6 threads** (i5-8400, i5-9600K, Ryzen 5 5600): 0.5.3 keeps 30 with 6 threads of the development PC and
   27 to 29 with 4, but a real one is slower for each thread. Ask players for the log of 0.5.3. Next gains, on toolkit branches, not raced yet: cheaper calls
   in the PPU code, careful waits for the other short locks, a native particle routine, a profile-guided build. Measure only builds made
   with the package's compiler (llvm-mingw), and test with affinity 0x555 and 0x55.
2. **Toolkit commit eba74648** (branch `motorstorm-dark`, not merged): each vehicle's rendered reflection cube is read as a cube. Ran
   without errors in tickets 14, 18 and 21, but no difference was seen.
3. **60 fps as an option.** MS_FPS60=1 takes the 30 fps lock off (STATE.md, the game's clock). The Mudpool then runs at about 40 fps at
   the start and 50 later.
4. Sound: the mixer's effects are translated now (tools/discfiles.py takes them from the disc's archive), gaps in the race went from
   20-34% to 0.6-5%. Nobody has listened to it.
5. Test inside RecompLauncher, a PC without AVX2, AMD and Intel graphics cards, big rigs, and the tickets not driven yet.
