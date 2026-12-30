# MotorStorm (2006) for PC: plan

Route: ps3recomp on Windows with D3D12, starting from its v0.18.0 commit 4e8f3ca8 (the base of the
Linux Pacific Rift port). Bring fixes over from the two MIT sequel ports one at a time, when the game
hits that fault. The playbook supplies the order, the tests and the search lists.
The playbook's own kit is the fallback: GPL-3.0, one released game, SDK support proven on a 2012 game.

| Step | Work | Done when |
|---|---|---|
| 0 | Survey the program (commands below) | one page: SDK age, imports without a handler, SPU programs, how SPU work starts, how time is counted, yes or no |
| 1 | Compiler: Clang + Windows SDK, CMake, Ninja | ps3recomp builds and its own tests pass |
| 2 | Note edition, version, SHA-256 of the program; check all archives | list of files with hashes, no damaged block |
| 3 | Translate PPU, then SPU programs | nothing unsupported, everything compiles |
| 4 | First start, no picture; answer missing calls in the order they come | runs for minutes, nothing unknown |
| 5 | Scripted pad, hidden runs, frame dumps, dump of a standing game | one command reaches a race and ends by itself |
| 6 | Picture on D3D12, compared with RPCS3 | menus and a whole race look right |
| 7 | Every track, vehicle class, win, lose, save, load | list with "played" beside each |
| 8 | Speed at 30 fps, then 60 fps with the time step corrected | race clock matches a stopwatch at both |
| 9 | Resolution, wide screen, controllers, wheel, launcher and setup | installs from an empty folder; the launcher and the in-game About page link to https://recomp.fyi/ |

## Step 0 commands (game/EBOOT.elf = the decrypted program)

TOOLS = I:\Claude Projects\_SDKs\Recomp tools

    ps3recomp\tools\ppu_loader.py EBOOT.elf -o analysis
    ps3recomp\tools\elf_parser.py EBOOT.elf --all
    ps3recomp\tools\extract_spu_images.py EBOOT.elf --output analysis\spu
    ps3-porting-playbook\kit\tools\scan\scan_eboot.py EBOOT.elf
    ps3-porting-playbook\kit\tools\scan\spu_programs.py EBOOT.elf analysis\spu_kit
    ps3-porting-playbook\kit\tools\scan\raw_spu.py EBOOT.elf

## What is known, and from where

- Evolution's technical director: 15 to 20 % of the SPUs used, no SPU vertex or lighting work.
  SPU jobs: visibility, hierarchies, billboards, particles, vehicle dynamics, suspension,
  MultiStream audio, video decoding. Havok physics. (Beyond3D)
- Pacific Rift paces itself with a GCM semaphore; treating it as a no-op ran races 2.05x too fast,
  and its simulation step is a fixed 1/30 s. Check both here early. (Pacific Rift NOTES.md)

## Earlier ports of this same game (found 30 December 2026)

- robbe1912/motorstorm-mv-recomp: **Windows**, MIT, very active, no release. BCUS98137 launch data with a
  named debug program. Its README: races draw, about 25 FPS while riding, no full steered race shown yet.
- JohnsGoated/motorstorm-ps5-recomp: PS5, GPL-3.0, 60 FPS races. Retail BCUS98137 v01.00.
- nossramo/motorstorm-ps3 and Pepe424/motorstorm-macos-apple-silicon: macOS, playable, BCES00006 v03.10,
  no licence seen at the top level: read, copy nothing.
So this is not the first PC recomp. What is still open: the first public, playable Windows release.
Addresses differ between BCUS98137 v01.00 and BCES00006 v03.10. Choose one before step 3.

## Risks

1. SDK from 2006: older forms of system calls and SPURS. The ports above already met them: read their patches first.
2. Addresses and hooks from the sequels do not carry over. Only toolkit fixes and the method do.
3. Another project may release on Windows first.
