# Optional junctions for scenes using $HIP/<folder>. Public scenes use $HIP/../<folder>.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
foreach ($name in "otls", "usd", "cache", "buildings", "galleries", "fixtures", "rules", "publish", "textures", "assets", "renders", "geo", "maps") {
    $target = Join-Path $root $name
    $link = Join-Path (Join-Path $root "h22") $name
    if (-not (Test-Path $target)) { New-Item -ItemType Directory -Path $target | Out-Null }
    if (-not (Test-Path $link)) {
        New-Item -ItemType Junction -Path $link -Target $target | Out-Null
        Write-Host "linked h22/$name -> $name"
    }
}
