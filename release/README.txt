MotorStorm for Windows, v@VERSION@ (early test version)

The first MotorStorm (PlayStation 3, 2006) as a Windows program. Nothing of the game is in this download: your own copy of the
disc is turned into the PC version on your own PC. It needs the USA release, serial BCUS-98137, version 1.00. Other versions do not
work yet.

YOU NEED
  1. Your disc copy: a decrypted .iso, or the folder with PS3_GAME in it.
  2. EBOOT.elf, the decrypted program from that disc. RPCS3 (rpcs3.net) makes it: Utilities, Decrypt PS3 Binaries, then choose
     EBOOT.BIN from PS3_GAME\USRDIR. EBOOT.elf appears beside it.
  Windows 10 or 11 (64-bit), a graphics card with Direct3D 12, about 18 GB of free space, and for the setup 3 GB of free memory.
  The game itself uses about 1.5 GB.

SET UP
  With RecompLauncher: pick both, press Set Up, then Play.
  Without it: unpack this folder somewhere you can write, select both, and drop them on MotorStorm.exe together.
  Building uses the whole processor for @MINUTES@. After that, MotorStorm.exe starts the game.
  After an update the game is built again by itself the first time you start it. Your disc copy and saves stay.

WHAT WORKS AND WHAT DOES NOT
  Works: menus, films, saving, the first two races from start to finish, the results, and going on to the next ticket after a win.
  All eight tracks were raced on. The menu after a race hides itself after five seconds: the first press only brings it back.
  Not tried yet: most of the later tickets. Expect faults there.
  Speed: races are made for 30 frames a second. The PC it was made on (Ryzen 7 9800X3D, 16 threads) holds that on The Mudpool, a
  crowded track, also when limited to 6 threads and also when the graphics card saves power; versions before 0.5.3 went down to 20
  to 28 then. Limited to 4 threads the slowest five seconds there run at 27 to 29. That is still a fast processor: a thread of an
  older one does less work, so expect less there.
  A processor with AVX2 and FMA (most since 2013) is best: without them the game is slower and the sound may have gaps.

CONTROLS AND SETTINGS
  An Xbox controller works as it is. Keyboard: arrows steer, 2 gas, 1 brake, Z cross, X circle, A square, S triangle, Q and W L1
  and R1, Enter Start, Tab Select.
  F11 or Alt+Enter: full screen. Esc leaves full screen; in a window it closes the game. F1: about.
  data\settings.ini has the settings, each with its choices: full screen, window size, shadows, motion blur, antialiasing,
  anisotropic filtering, render scale, two cheats, the keys. Open it with Notepad, save, and start the game again. It appears after
  the first start, and a newer version adds its new settings at the end.
  Cheats (off at first): endless_boost=1, your boost never overheats; no_damage=1, hits and explosions do not wreck you. Your
  opponents stay as they are.
  In RecompLauncher they are on the game's page.

Saves and logs are in the folder "data". When you report a fault, add data\logs\motorstorm.log.
It says how fast the game ran, whether pictures were lost, and what is in the PC (processor, memory, graphics card, Windows), not your
name.

SOURCE AND LICENSES
  https://github.com/Djassie18698/motorstorm-recomp
  Built with ps3recomp by sp00nznet and others (MIT), changed as in the folder "patches" of that page. The folder licenses names the
  other parts: the ATRAC3plus decoder (LGPL 2.1, its source is in tools\ps3recomp\third_party), llvm-mingw and Python.
  Find more PC versions of console games at https://recomp.fyi/

  A fan project, not made or approved by Sony Interactive Entertainment or Evolution Studios.
