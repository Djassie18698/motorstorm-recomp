# MotorStorm for PC (static recompilation)

<a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

A native Windows version of the first MotorStorm (PS3, 2006), in development. This is an **early test version**: the menus work
and all eight tracks can be raced, with faults. [STATE.md](STATE.md) has the details.

## How to play

1. Get the zip from [Releases](https://github.com/Djassie18698/motorstorm-recomp/releases) and unpack it, or use RecompLauncher.
2. Have your own disc copy of the USA release, BCUS-98137 version 1.00: a decrypted `.iso`, or the folder with `PS3_GAME`.
3. Make `EBOOT.elf` from it with [RPCS3](https://rpcs3.net): Utilities, Decrypt PS3 Binaries, and choose `EBOOT.BIN`.
   You also need Windows 10 or 11 (64-bit), a Direct3D 12 graphics card and about 18 GB of free space. A processor with AVX2 and
   FMA (most since 2013) is best: without them the game is slower and the sound may have gaps.
4. Drop both on `MotorStorm.exe` together. It builds the game on your PC, in minutes. After that, `MotorStorm.exe` starts the game.

No game files, firmware, keys or translated game code are in this repository or in the download. Your PC makes the game's code from
your own copy.

## Building the download

`port/` is the program around the translated code, `patches/` go on ps3recomp e85647a3 (`git am --keep-cr`), `release/` has the start-up
program, the setup script and `make_release.py`, which packs the zip.

Listed on [recomp.fyi](https://recomp.fyi/game/motorstorm-ps3), the board of game recomp projects.
Built with [ps3recomp](https://github.com/sp00nznet/ps3recomp) (MIT, see `port/LICENSE-ps3recomp`); our changes to it are in `patches/`.

Another Windows port of this game came first: [motorstorm-mv-recomp](https://github.com/robbe1912/motorstorm-mv-recomp)
by robbe1912 (MIT). The polygon offset handling here follows theirs.

Not affiliated with Sony Interactive Entertainment or Evolution Studios.
