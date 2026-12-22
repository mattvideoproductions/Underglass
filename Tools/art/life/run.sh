# usage: run.sh script.py [args]   (headless Blender, short output)
"${BLENDER:-blender}" -b --factory-startup -t 8 -P "${UG_ROOT:-$PWD}/Tools/art/life/$1" -- "${@:2}" 2>&1 | grep -E "BUILT|ATLAS|built|Error|Trace|line |RENDERED|SHEET|CHECK|Exception"
