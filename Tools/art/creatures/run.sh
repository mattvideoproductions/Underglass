# usage: run.sh script.py [args]  (headless Blender, short output)
"${BLENDER:-blender}" -b --factory-startup -t 8 -P "${UG_ROOT:-$PWD}/Tools/art/creatures/$1" -- "${@:2}" 2>&1 | grep -E "BUILT|ATLAS|built|Error|Trace|line |BUILD|RENDERED|CURL|plate|head|tail|EXT|PIVOT|Exception"
