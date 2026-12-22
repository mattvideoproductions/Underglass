#!/bin/bash
# round.sh "<ue_all words>" <script>...: build, rebuild assets/world, run scripts, tile. Ends GO-DONE
cd "$(dirname "$0")/.."; export UGPRI=1 UG_ALL="$1"; shift
B=$(powershell -File Tools/ue.ps1 build 2>&1 | grep -E "error|Result" | sort -u | head -14); echo "$B"; [[ "$B" == *Succeeded* ]] || { echo GO-DONE; exit 1; }
if [ -n "$UG_ALL" ]; then powershell -File Tools/ue.ps1 py Tools/ue_all.py >Saved/UG/all.txt 2>&1; grep -E "ALL |MISSING|Traceback|error X" Saved/UG/pyb.log | cut -c31-200 | sort | uniq -c | head -12; fi
for s in "$@"; do TAILN=${TAILN:-14} bash Tools/shots.sh $s; mkdir -p Saved/UG/logs; cp Saved/UG/run.log Saved/UG/logs/$s.log; ls Saved/UG/$s/*.png >/dev/null 2>&1 && ${PYTHON:-python} ${UG_SCRATCH:-./_scratch}/tile.py Saved/UG/$s ${UG_SCRATCH:-./_scratch}/$s.jpg; done; echo GO-DONE
