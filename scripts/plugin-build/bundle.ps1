<#
Builds the plugin for every AutoCAD / Civil 3D release installed here and packs the autoloader bundle with its installer:
  build\release\Civil3DMcp.bundle and build\release\civil3d-plugin-<version>.zip
and the ArcGIS Pro add-in (arcgis.ps1), and writes the SHA256 of both into scripts\installer\Urban-Cad-Setup.cmd,
which goes to the release beside them.
#>
param([string[]]$Years = @('2026', '2027'))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$out = "$root\build\release"
$bundle = "$out\Civil3DMcp.bundle"
if (Test-Path $bundle) { Remove-Item $bundle -Recurse -Force }
New-Item -ItemType Directory -Force $bundle | Out-Null
foreach ($year in $Years) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\build.ps1" -Year $year -OutDir "$bundle\Contents\$year"
    if ($LASTEXITCODE) { throw "The $year plugin did not build." }
}
Copy-Item "$root\civil3d-plugin\Bundle\PackageContents.xml" $bundle
Copy-Item "$root\LICENSE", "$root\NOTICE" $bundle
Copy-Item "$root\third_party\licenses" "$bundle\licenses" -Recurse
Copy-Item "$PSScriptRoot\install.ps1" $out -Force
$version = ([xml](Get-Content "$bundle\PackageContents.xml" -Raw)).ApplicationPackage.AppVersion
$zip = "$out\civil3d-plugin-$version.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $bundle, "$out\install.ps1" -DestinationPath $zip
$hash = (Get-FileHash $zip).Hash
$setup = "$root\scripts\installer\Urban-Cad-Setup.cmd"
& powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\arcgis.ps1" -Year $Years[0]
if ($LASTEXITCODE) { throw 'The ArcGIS Pro add-in did not build.' }
$arcgis = (Get-FileHash "$out\arcgis-addin-$version.esriAddinX").Hash.ToLower()
$text = [IO.File]::ReadAllText($setup) -replace "(?m)^(\`$ArcGISSha = ')[0-9a-f]{64}", "`${1}$arcgis"
$text = $text -replace "(?m)^(\`$PluginSha = ')[0-9a-f]{64}", "`${1}$($hash.ToLower())" -replace "`r?`n", "`r`n"  # cmd needs CRLF
[IO.File]::WriteAllText($setup, $text, (New-Object Text.UTF8Encoding $false))
"$zip  SHA256 $hash"
