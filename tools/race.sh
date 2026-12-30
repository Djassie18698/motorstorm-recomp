#!/bin/sh
# Drive the menus into the first race: race.sh <name> <seconds> [boot.py arguments]
# DRIVE="124:0x0200:60" adds presses to the script (here: hold R2, the throttle, for a minute)
cd "$(dirname "$0")/.." || exit 1
n=$1; s=$2; shift 2
.venv/Scripts/python.exe tools/boot.py --name "$n" --seconds "$s" --tail 0 \
  --set "PAD_SCRIPT=${SCRIPT:-16:0x4000,28:0x4000,38:0x0008,48:0x4000,58:0x4000,68:0x4000,78:0x4000,90:0x4000,100:0x4000,110:0x4000}${DRIVE:+,$DRIVE}" "$@"
.venv/Scripts/python.exe tools/sheet.py "$n" | tail -1
echo "device errors: $(grep -ac 887A "build/runs/$n/log.txt")"
