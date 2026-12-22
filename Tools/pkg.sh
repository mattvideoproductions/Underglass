#!/bin/bash
# pkg.sh <WxH> <script>...: runs bot scripts in the packaged game
cd "$(dirname "$0")/.."; export UGPRI=1; R=$1; shift; S=${UG_BUILD:-./_build}/Windows/Underglass/Saved/UG
for s in "$@"; do powershell -File Tools/ue.ps1 pkg -A ${UG_ROOT:-$PWD}/Tools/bot/$s.txt -W ${R%x*} -H ${R#*x} > /dev/null 2>&1; echo "== pkg $s $R"; grep -E "bot: (ok|MISS|RES|perf)|Error:|Fatal|Failed to (load|find)" Saved/UG/pkg.log | cut -c31-200 | sort -s -k3 | uniq -c | sort -rn | head -${TAILN:-60} ; ls $S/$s/*.png >/dev/null 2>&1 && ${PYTHON:-python} ${UG_SCRATCH:-./_scratch}/tile.py $S/$s ${UG_SCRATCH:-./_scratch}/pkg_$s.jpg; done; echo PKG-DONE
