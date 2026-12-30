<#
Builds the ArcGIS Pro add-in with no .NET SDK, Visual Studio or ArcGIS Pro: the compiler inside AutoCAD, and Esri's
reference assemblies of ArcGIS Pro 3.3, the oldest release it supports (a newer Pro takes an add-in made for an older one).
  build\release\arcgis-addin-<version>.esriAddinX
#>
param([string]$Year = '2026', [string]$RefRoot = "$env:USERPROFILE\.nuget\packages")
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$EsriVersion = '3.3.0.52636'
$EsriSha = '66E6DC99D0D5D1AD4A8D5087EB0055BDC2F04A6B8AAF9958D10835B6E6C65FA3'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$work = "$root\build\compiler"
$esri = "$RefRoot\esri.arcgispro.extensions30\$EsriVersion"
if (-not (Test-Path "$esri\ref")) {
    New-Item -ItemType Directory -Force $esri, $work | Out-Null
    $package = "$work\esri.zip"
    Invoke-WebRequest "https://api.nuget.org/v3-flatcontainer/esri.arcgispro.extensions30/$EsriVersion/esri.arcgispro.extensions30.$EsriVersion.nupkg" -OutFile $package
    if ((Get-FileHash $package).Hash -ne $EsriSha) { throw "The reference package from nuget.org is not the expected one." }
    Expand-Archive $package $esri -Force
}
# The compiler driver is made by the Civil 3D plugin's build.
if (-not (Test-Path "$work\Compile.dll")) { & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\build.ps1" -Year $Year | Out-Null }
function Refs([string]$name) {
    $v = Get-ChildItem "$RefRoot\$name" -Directory | Where-Object Name -like '8.0.*' | Sort-Object { [version]$_.Name } | Select-Object -Last 1
    Get-ChildItem "$($v.FullName)\ref\net8.0" -Filter *.dll
}
$names = @{}  # the first of a name wins: WindowsBase is a stub in the runtime's own set
$refs = @(Refs 'microsoft.windowsdesktop.app.ref') + @(Refs 'microsoft.netcore.app.ref') + @(Get-ChildItem "$esri\ref\net8.0-windows7.0" -Filter *.dll) |
    Where-Object { -not $names[$_.Name] -and ($names[$_.Name] = $true) }
$stage = "$root\build\arcgis"
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force "$stage\Install", "$root\build\release" | Out-Null
Copy-Item "$root\arcgis-addin\Config.daml" $stage
Copy-Item "$root\arcgis-addin\Install\*" "$stage\Install"
$lines = @("acad=$env:ProgramFiles\Autodesk\AutoCAD $Year", "root=$root", "out=$stage\Install\UrbanCadArcGIS.dll") +
    ($refs | ForEach-Object { "ref=$($_.FullName)" }) + (Get-ChildItem "$root\arcgis-addin" -Filter *.cs | ForEach-Object { "src=$($_.FullName)" })
[IO.File]::WriteAllLines("$work\arcgis.txt", $lines)
& dotnet "$work\Compile.dll" "$work\arcgis.txt"
if ($LASTEXITCODE) { throw 'The ArcGIS Pro add-in did not build.' }
$version = ([xml](Get-Content "$stage\Config.daml" -Raw)).ArcGIS.AddInInfo.version
$out = "$root\build\release\arcgis-addin-$version.esriAddinX"
if (Test-Path $out) { Remove-Item $out }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::Open($out, 'Create')
foreach ($file in Get-ChildItem $stage -Recurse -File) {
    # ArcGIS Pro looks the parts up with forward slashes.
    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, $file.FullName.Substring($stage.Length + 1).Replace('\', '/'))
}
$zip.Dispose()
"$out  SHA256 $((Get-FileHash $out).Hash)"
