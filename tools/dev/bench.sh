# bench.sh NAME [boot args]: one muted race; profiles the sound and drawing threads at the same time, then sound and speed figures
N=$1; shift; mkdir -p "build/sv/$N"; cp -r build/sv/all/. "build/sv/$N/"
( sh tools/race.sh "$N" 130 --set PAD_NO_KEYBOARD=1 --set PS3_GAMEDATA_ROOT=I:/Recomps/MotorStorm/build/sv/$N --set AUDIO_RATE=1 --set PERF=1 --shot 128 "$@" > "build/$N.txt" 2>&1 ) & sleep 114
P=$(powershell -NoProfile -c "(Get-Process MotorStorm | Sort-Object StartTime | Select-Object -Last 1).Id" | tr -d '\r'); D='I:\Recomps\MotorStorm\build\port'
if [ -n "$NOPROF" ]; then wait; else tools/dev/prof.exe $P "$D" "spu job" 7 "build/$N.ip" > "build/$N.p1" & tools/dev/prof.exe $P "$D" "-" 5 > "build/$N.p2" & wait; fi
[ -n "$NOPROF" ] || { sed -n 1,${TOP:-14}p "build/$N.p1"; sed -n 1,${TOP:-14}p "build/$N.p2"; }
grep -aE "\[audio-rate" "build/runs/$N/log.txt" | tail -9 | sed 's/.*silent/silent/' | cut -c1-90; grep -a "\[PERF\]" "build/runs/$N/log.txt" | tail -9 | cut -c8-13 | tr '\n' ' '; echo
grep -aciE "device removed|DXGI_ERROR|index buffer full" "build/runs/$N/log.txt"; grep -aE "plan-check" "build/runs/$N/log.txt" | tail -1
