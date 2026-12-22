#!/bin/bash
# The verbs gate: fresh build, real key input, telemetry scored, video and contact sheet for a look.
cd ${UG_ROOT:-$PWD} && powershell -File Tools/ue.ps1 build || exit 1
rm -rf Saved/UG/verbs; timeout 560 powershell -File Tools/ue.ps1 game -A ${UG_ROOT:-$PWD}/Tools/bot/verbs.txt | grep "LogUG\|error" | grep -v mark | cut -c1-200
ffmpeg -y -loglevel error -i Saved/UG/verbs/verbs.mp4 -vf "fps=1.33,scale=480:-1,tile=6x8" -frames:v 1 Saved/UG/verbs/sheet.jpg; python Tools/verbs_check.py
