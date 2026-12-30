# Step 0: survey of BCUS-98137 v01.00 (30 December 2026)

Made with tools/survey.py. EBOOT.BIN SHA-256 c468f959..., decrypted EBOOT.elf 8e0abf4f..., the same program
the PS5 port (JohnsGoated) uses.

| | MotorStorm | Twisted Metal 2012, from the playbook |
|---|---|---|
| PPU instruction words | 3,300,698 | 3,275,160 |
| Functions found | 25,409 | at least 30,250 |
| Imports | 206 in 15 libraries | 450 in 33 libraries |
| SPU programs | 2 whole ones, 2 policy modules, 10 job modules | 42 |

- Middleware: Havok, Sony MultiStream sound, SPURS. Films are MPEG-2 (.m2v) through libvdec.
- The kernel is called directly at 797 places, 79 different calls, which fits an early SDK.
- 29 imports have no handler that the survey could find in ps3recomp. 23 of them are PSN and network
  (sceNp 12, sys_net 11). The other six: cellL10n 3, and one each in cellAudio, cellGcmSys, cellMic.
  The count reads the toolkit's sources, so a handler registered in an unusual way can be reported by mistake.
- Not answered yet: how the game counts time, and draws per frame. Both need the running game.

Verdict: yes, a good candidate. About as much code as Twisted Metal, but half the imports and fewer SPU programs.

Risks: SPU job modules without their own header must be found and seeded by hand; calls from the early SDK;
the sound plugins lie packed inside the game's archive.
