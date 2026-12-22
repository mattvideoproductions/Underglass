#!/bin/bash
# go.sh [m] <script>...: build, optionally rebuild materials, run scripts first in the queue, tile pictures to ${UG_SCRATCH:-./_scratch}/<script>.jpg
cd "$(dirname "$0")/.."; m=; [ "$1" = m ] && m=1 && shift; export UGPRI=1
B=$(powershell -File Tools/ue.ps1 build 2>&1 | grep -E "error|Result" | sort -u | head -${ERRS:-14}); echo "$B"; [[ "$B" == *Succeeded* ]] || { echo GO-DONE; exit 1; }
[ -n "$m" ] && powershell -File Tools/ue.ps1 py Tools/ue_materials.py 2>&1 | grep -E "error X|LINK|Traceback|OUT "
for s in "$@"; do TAILN=${TAILN:-14} bash Tools/shots.sh $s; grep "goo worst" Saved/UG/run.log | tail -1 | cut -c31-; ls Saved/UG/$s/*.png >/dev/null 2>&1 && ${PYTHON:-python} ${UG_SCRATCH:-./_scratch}/tile.py Saved/UG/$s ${UG_SCRATCH:-./_scratch}/$s.jpg; done; echo GO-DONE
