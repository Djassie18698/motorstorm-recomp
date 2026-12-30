cd /i/Recomps/MotorStorm || exit 1
for pair in "0 1" "2 3"; do for r in $pair; do sh tools/dev/tk.sh "tk$1_$r" "$1" "$r" "$2" > "build/tk$1_$r.out" 2>&1 & sleep 10; done; wait; done
