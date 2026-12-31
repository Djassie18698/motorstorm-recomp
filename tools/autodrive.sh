#!/bin/sh
# autodrive.sh NAME SECS [boot args]: drives the first race. LAPS=1 starts on the last lap, KEYS="14:4000,16:4000" presses after the finish
cd "$(dirname "$0")/.." || exit 1
n=$1; s=$2; shift 2; pad="I:/Recomps/MotorStorm/build/pad_$n.txt"; rm -f "$pad"; T0=$(date +%s)
( sh tools/race.sh "$n" "$s" --set "PAD_LIVE=$pad" --set PAD_NO_KEYBOARD=1 --set PAD_NO_CONTROLLER=1 "$@" > "build/$n.txt" 2>&1 ) &
# a newly built program can take more than 4 s to appear (virus scanner): wait for a game that started after this script did, 40 s at most
p=$(powershell -NoProfile -c "\$t=[DateTimeOffset]::FromUnixTimeSeconds($T0).LocalDateTime.AddSeconds(-1); foreach (\$i in 1..80) { \$g=Get-Process MotorStorm -ErrorAction SilentlyContinue | Where-Object { \$_.StartTime -gt \$t } | Sort-Object StartTime | Select-Object -Last 1; if (\$g) { \$g.Id; break }; Start-Sleep -Milliseconds 500 }" | tr -d "\r"); echo "pid $p"
[ -n "$p" ] || { echo "AUTODRIVE FAILED: the game did not appear"; wait; exit 1; }
sleep 84; .venv/Scripts/python.exe tools/autodrive.py "$p" "$pad" "build/drive_$n.txt" $((s-90))
wait; tail -2 "build/$n.txt"
