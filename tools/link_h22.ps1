# Optional junctions for scenes using $HIP/<folder>, in every folder of h22/ that holds scenes. Public scenes use $HIP/../../<folder>.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$folders = Get-ChildItem (Join-Path $root "h22") -Recurse -Filter *.hip | ForEach-Object { $_.DirectoryName } | Sort-Object -Unique
foreach ($name in "otls", "usd", "cache", "buildings", "galleries", "fixtures", "rules", "publish", "textures", "assets", "renders", "geo", "maps") {
    $target = Join-Path $root $name
    if (-not (Test-Path $target)) { New-Item -ItemType Directory -Path $target | Out-Null }
    foreach ($dir in $folders) {
        $link = Join-Path $dir $name
        if (-not (Test-Path $link)) {
            New-Item -ItemType Junction -Path $link -Target $target | Out-Null
            Write-Host "linked $($dir.Substring($root.Length + 1))/$name -> $name"
        }
    }
}
