#!/bin/sh
# autodrive.sh NAME SECS [boot args]: drives the first race. LAPS=1 starts on the last lap, KEYS="14:4000,16:4000" presses after the finish
cd "$(dirname "$0")/.." || exit 1
n=$1; s=$2; shift 2; pad="I:/Recomps/MotorStorm/build/pad_$n.txt"; rm -f "$pad"
( sh tools/race.sh "$n" "$s" --set "PAD_LIVE=$pad" --set PAD_NO_KEYBOARD=1 "$@" > "build/$n.txt" 2>&1 ) &
sleep 4; p=$(powershell -NoProfile -c "(Get-Process MotorStorm | Sort-Object StartTime | Select-Object -Last 1).Id"); echo "pid $p"
sleep 125; .venv/Scripts/python.exe tools/autodrive.py "$p" "$pad" "build/drive_$n.txt" $((s-135))
wait; tail -2 "build/$n.txt"
