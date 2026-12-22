# Makes a helper's own copy of the project: lane.ps1 <name>. Big shared folders are linked, not copied.
param([Parameter(Mandatory)][string]$Name)
if(-not $env:UG_LANES){$env:UG_LANES=(Join-Path (Split-Path $PSScriptRoot) '_lanes')}
$R=Split-Path $PSScriptRoot;$D="$env:UG_LANES\$Name"
if(-not (Test-Path $D)){git -C $R worktree add -q -b "lane/$Name" $D}
foreach($s in 'Content\Mesh','Content\Tex','Content\Audio','Art\Textures'){if(-not (Test-Path "$D\$s")){New-Item -ItemType Junction -Path "$D\$s" -Target "$R\$s" | Out-Null}}
