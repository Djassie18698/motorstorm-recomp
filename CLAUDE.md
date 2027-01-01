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

The toolkit is a separate checkout, on the development PC `I:\Claude Projects\_SDKs\Recomp tools\ps3recomp-30`, branch `motorstorm-30`:
ps3recomp at e85647a3 plus `patches/`. Commit a change there first, then, inside that folder, export all patches (the branch has
merges in it, so plain `git format-patch` does not give patches that apply):

    sh I:/Recomps/MotorStorm/tools/dev/export_patches.sh motorstorm-30 I:/Recomps/MotorStorm/patches "<another worktree>"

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

## Next, in this order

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
