#!/bin/sh
# tk.sh NAME TICKET RACE(0-3) SECS: that race of the all-open save, driven, last lap from 40 s on
# EXTRA="--set PERF=1": more arguments for tools/boot.py
cd /i/Recomps/MotorStorm || exit 1
S="16:0x4000,28:0x4000,38:0x0008,48:0x4000"; t=57; i=1
while [ $i -lt $2 ]; do S="$S,$t:0x0020"; t=$((t+2)); i=$((i+1)); done
t=$((t+3)); S="$S,$t:0x4000"; t=$((t+7))
case $3 in 1|3) S="$S,$t:0x0020"; t=$((t+3));; esac
case $3 in 2|3) S="$S,$t:0x0040"; t=$((t+3));; esac
A="--shot $((t-1))"; S="$S,$t:0x4000,$((t+12)):0x4000,$((t+22)):0x4000,$((t+32)):0x4000,$((t+40)):0x4000"
v=$((t+11)); while [ $v -lt $(($4-8)) ]; do A="$A --shot $v"; v=$((v+13)); done
rm -rf "build/sv/$1"; mkdir -p "build/sv/$1"; cp -r build/sv/all/. "build/sv/$1/"
export SCRIPT="$S"; LAPS=1 KEYS="$(seq -s, 14 2 60 | tr -d '\r' | sed 's/,/:4000,/g'):4000" sh tools/autodrive.sh "$1" "$4" --set "PS3_GAMEDATA_ROOT=I:/Recomps/MotorStorm/build/sv/$1" $EXTRA $A
