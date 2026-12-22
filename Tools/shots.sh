#!/bin/bash
[ -f "$(dirname "$0")/../Saved/UG/STOP" ] && { echo "skipped $*"; exit 0; }
# usage: shots.sh <bot script>...   runs each and prints the result lines
cd "$(dirname "$0")/.."; ROOT=$(pwd -W)
for s in "$@"; do rm -f Saved/UG/$s/*.png Saved/UG/$s/*.mp4 Saved/UG/$s/log.csv; powershell -File Tools/ue.ps1 game -A $ROOT/Tools/bot/$s.txt -Map Garden >/dev/null 2>&1; echo "== $s"; grep "bot: \(ok\|MISS\|RES\|perf\|goto\)\|Failed to compile\|Unhandled\|Ensure cond\|Callstack.*Underglass" Saved/UG/run.log | cut -c31-190|tail -${TAILN:-12}; done
