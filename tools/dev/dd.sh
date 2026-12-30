#!/bin/sh
# dd.sh NAME [boot args]: Dust Devil's start line, two pictures
cd /i/Recomps/MotorStorm || exit 1
n=$1; shift; mkdir -p "build/sv/$n"; cp -r build/sv/all/. "build/sv/$n/"
SCRIPT="16:0x4000,28:0x4000,38:0x0008,48:0x4000,57:0x0020,59:0x0020,61:0x0020,63:0x0020,65:0x0020,67:0x0020,72:0x4000,79:0x4000,91:0x4000,101:0x4000,111:0x4000" sh tools/race.sh "$n" "${SECS:-118}" --set PAD_NO_KEYBOARD=1 --set "PS3_GAMEDATA_ROOT=I:/Recomps/MotorStorm/build/sv/$n" --shot 109 --shot 113 "$@" > "build/$n.txt" 2>&1
