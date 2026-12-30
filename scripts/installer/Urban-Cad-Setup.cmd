<# :
@echo off
setlocal
set "SETUP_FILE=%~f0"
set "SETUP_MODE=gui"
set "SETUP_STYLE=Hidden"
set "PSModulePath="
if /i "%~1"=="/quiet" set "SETUP_MODE=quiet"
if /i "%~1"=="/quiet" set "SETUP_STYLE=Normal"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle %SETUP_STYLE% -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:SETUP_FILE, [Text.Encoding]::UTF8)))"
exit /b %errorlevel%
#>
# Urban CAD-GIS MCP: the whole installation in one file. An assistant runs it with /quiet (text only, exit code
# 0 done, 1 not complete, 2 a program must be closed first); a double click opens a window with one button.
# The lines above are a batch file that hands this same file to Windows PowerShell 5.1; the rest is PowerShell. They
# empty PSModulePath, because the one PowerShell 7 passes on hides some of the commands of 5.1.
# It needs no administrator rights, no Git and no uv. It writes to:
#   %USERPROFILE%\.urban-cad-mcp                    its own uv, the server, the log
#   %APPDATA%\Autodesk\ApplicationPlugins           the Civil 3D plugin (through the plugin's own install.ps1)
#   the user's extensions of every Blender from 4.2 (through Blender's own command)
#   Documents\ArcGIS\AddIns\ArcGISPro             the ArcGIS Pro add-in, for release 3.3 or later
#   the MCP settings of Claude Desktop, Codex and Claude Code: one entry each, after a backup copy
# SETUP_MODE=library only defines the functions (the window's worker and the tests use that).

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Version = '0.1.1'
$PluginSha = '627c0a2c339c02f1167e146097d1830c1b20f0c70693dbe5b9dcd064de7fbc14'  # bundle.ps1 writes it
$ArcGISSha = 'bab10e77caacd60d1ce0c356755fe9514b205da3c50c2b5ae35b9576490ca7c3'  # and this
$UvVersion = '0.13.13'
$UvSha = 'b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a'

$Repo = 'https://github.com/nasr95/Urban-CAD-GIS-MCP'
$PluginUrl = "$Repo/releases/download/v$Version/civil3d-plugin-$Version.zip"
$ArcGISUrl = "$Repo/releases/download/v$Version/arcgis-addin-$Version.esriAddinX"
$UvUrl = "https://github.com/astral-sh/uv/releases/download/$UvVersion/uv-x86_64-pc-windows-msvc.zip"
$Package = "urban-cad-gis-mcp[com,pdf,office,gis] @ $Repo/archive/refs/tags/v$Version.zip"
$Entry = 'urban-cad-gis'
$OldEntry = 'urban-cad-civil3d'  # its name up to 0.0.9: moved to the new one, or both would run

# Outside AppData: Store apps such as Claude Desktop see a private copy of that. One folder per version, so an update
# never touches the files of a server that is running.
$Root = Join-Path $env:USERPROFILE '.urban-cad-mcp'
$Uv = "$Root\uv\uv.exe"
$ServerHome = "$Root\$Version"
$ServerExe = "$ServerHome\bin\autocad-mcp.exe"
$LogFile = "$Root\setup.log"
$Utf8 = New-Object Text.UTF8Encoding $false

$StepNames = @('تجهيز المتطلبات', 'تنزيل الأداة وفحصها', 'إضافة Civil 3D', 'إضافة Blender', 'إضافة ArcGIS Pro', 'الربط ببرنامج الذكاء الاصطناعي')

function Write-Log([string]$text) {
    New-Item -ItemType Directory -Force $Root | Out-Null
    [IO.File]::AppendAllText($LogFile, "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $text`r`n", $Utf8)
}

function ConvertTo-Argument([string]$value) {
    if ($value -and $value -notmatch '[\s"]') { return $value }
    '"' + (($value -replace '(\\*)"', '$1$1\"') -replace '(\\+)$', '$1$1') + '"'
}

function Invoke-Native([string]$exe, [string[]]$arguments, [int]$minutes = 20) {
    # Runs a program without a window, logs what it prints, and returns its exit code and output.
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $exe
    $info.Arguments = ($arguments | ForEach-Object { ConvertTo-Argument $_ }) -join ' '
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.StandardOutputEncoding = $Utf8
    $info.StandardErrorEncoding = $Utf8
    $info.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'  # or Python stops at a path with an Arabic user name
    Write-Log "> $exe $($info.Arguments)"
    $process = [Diagnostics.Process]::Start($info)
    $process.StandardInput.Close()
    $out = $process.StandardOutput.ReadToEndAsync()
    $err = $process.StandardError.ReadToEndAsync()
    if (-not $process.WaitForExit($minutes * 60000)) {
        $process.Kill()
        throw 'العملية أخذت وقتًا أطول من اللازم. تأكد من الإنترنت وجرّب مرة ثانية.'
    }
    Write-Log "$($out.Result)$($err.Result)exit $($process.ExitCode)"
    @{ Code = $process.ExitCode; Out = $out.Result; Err = $err.Result }
}

function Get-VerifiedFile([string]$url, [string]$sha, [string]$path) {
    # Downloads a file and refuses it unless its SHA256 is the one written in this installer.
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    foreach ($attempt in 1..3) {
        try {
            $client = New-Object Net.WebClient
            if ($client.Proxy) { $client.Proxy.Credentials = [Net.CredentialCache]::DefaultCredentials }
            $client.DownloadFile($url, $path)
            break
        } catch {
            Write-Log "download $attempt of $url failed: $_"
            if ($attempt -eq 3) { throw 'التنزيل لم يكتمل. تأكد من الإنترنت وجرّب مرة ثانية.' }
            Start-Sleep -Seconds 2
        }
    }
    $actual = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($path))) -replace '-'
    if ($actual -ne $sha) {
        Remove-Item $path -Force
        Write-Log "SHA256 of $url is $actual, expected $sha"
        throw 'الملف الذي نزل غير مطابق للأصل، فلم يُستخدم. جرّب مرة ثانية.'
    }
}

function Expand-Fresh([string]$zip, [string]$folder) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    if (Test-Path -LiteralPath $folder) { Remove-Item -LiteralPath $folder -Recurse -Force }
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, $folder)
}

function Install-Uv {
    if ((Test-Path $Uv) -and (Invoke-Native $Uv @('--version')).Out -like "uv $UvVersion *") { return 'جاهزة من قبل' }
    $zip = "$Root\download\uv.zip"
    Get-VerifiedFile $UvUrl $UvSha $zip
    Expand-Fresh $zip "$Root\uv"
    Remove-Item $zip -Force
    'تم'
}

function Test-Server([string]$exe, [int]$seconds = 90) {
    # Starts the server the way an assistant does and waits for its answer. The doctor alone never loads the server.
    $info = New-Object Diagnostics.ProcessStartInfo $exe
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.EnvironmentVariables['DISCOVERY_MODE'] = 'search'
    $process = [Diagnostics.Process]::Start($info)
    try {
        $err = $process.StandardError.ReadToEndAsync()
        $process.StandardInput.WriteLine('{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"setup","version":"1"}}}')
        $process.StandardInput.Flush()
        $answer = $process.StandardOutput.ReadLineAsync()
        $answered = $answer.Wait($seconds * 1000) -and $answer.Result -like '*"serverInfo"*'
        $process.StandardInput.Close()
        if (-not $process.WaitForExit(10000)) { $process.Kill() }
        if (-not $answered) { Write-Log "the server did not answer: $($err.Result)" }
        $answered
    } finally {
        if (-not $process.HasExited) { $process.Kill() }
    }
}

function Install-Server {
    if ((Test-Path $ServerExe) -and (Test-Server $ServerExe)) { return "جاهزة من قبل، الإصدار $Version" }
    $env:UV_TOOL_DIR = "$ServerHome\tools"
    $env:UV_TOOL_BIN_DIR = "$ServerHome\bin"
    $env:UV_PYTHON_INSTALL_DIR = "$Root\python"
    $env:UV_HTTP_TIMEOUT = '120'
    $run = Invoke-Native $Uv @('tool', 'install', '--force', '--python', '3.13', $Package)
    if ($run.Code -ne 0) { throw 'تنزيل الأداة لم يكتمل. تأكد من الإنترنت وجرّب مرة ثانية.' }
    $report = (Invoke-Native $ServerExe @('doctor', '--json')).Out | ConvertFrom-Json
    $package = $report.checks | Where-Object id -eq 'package'
    if ($report.version -ne $Version -or $package.status -ne 'ok') { throw 'الأداة نزلت لكن فحصها لم ينجح.' }
    if (-not (Test-Server $ServerExe)) { throw 'الأداة نزلت لكنها لم تشتغل. أرسل لنا ملف التفاصيل.' }
    "تم، الإصدار $Version"
}

function Get-CadProducts {
    # The AutoCAD family on this machine: name and release year.
    Get-ChildItem 'HKLM:\SOFTWARE\Autodesk\AutoCAD' -ErrorAction SilentlyContinue |
        Get-ChildItem -ErrorAction SilentlyContinue | Where-Object PSChildName -like 'ACAD-*:*' |
        ForEach-Object { (Get-ItemProperty $_.PSPath).ProductName } |
        Where-Object { $_ -match '\b(20\d\d)\b' } |
        ForEach-Object { [pscustomobject]@{ Name = $_; Year = [int][regex]::Match($_, '\b20\d\d\b').Value } }
}

function Get-PluginYears { @(Get-CadProducts | Where-Object { $_.Name -like '*Civil 3D*' -and $_.Year -in 2026, 2027 } | ForEach-Object Year | Sort-Object -Unique) }

function Install-Plugin {
    $years = Get-PluginYears
    if (-not $years) {
        $names = @(Get-CadProducts | ForEach-Object Name)
        if (-not $names) { return '!لم نجد AutoCAD أو Civil 3D على الجهاز. الأداة ستعمل على ملفات DXF فقط' }
        return "-غير مطلوبة لبرنامجك ($($names[0])). الأدوات الأساسية تعمل بدونها"
    }
    $zip = "$Root\download\civil3d-plugin.zip"
    Get-VerifiedFile $PluginUrl $PluginSha $zip
    Expand-Fresh $zip "$Root\download\plugin"
    $powershell = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $run = Invoke-Native $powershell @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$Root\download\plugin\install.ps1")
    $installed = Test-Path "$env:APPDATA\Autodesk\ApplicationPlugins\Civil3DMcp.bundle\PackageContents.xml"
    if ($run.Code -ne 0 -or -not $installed) { throw 'الإضافة لم تُركّب. أغلق Civil 3D وجرّب مرة ثانية.' }
    Remove-Item -LiteralPath "$Root\download" -Recurse -Force
    "تم، لإصدار $($years -join ' و')"
}

function Get-Blenders {
    # Every Blender on this machine from 4.2, the first release the add-on works in: path and version.
    $folders = @("$env:ProgramFiles\Blender Foundation\*", "${env:ProgramFiles(x86)}\Steam\steamapps\common\Blender")
    $folders += Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
        Where-Object { $_.DisplayName -like 'Blender*' -and $_.InstallLocation } | ForEach-Object { $_.InstallLocation.TrimEnd('\') }
    Get-Item ($folders | ForEach-Object { "$_\blender.exe" }) -ErrorAction SilentlyContinue | Sort-Object FullName -Unique |
        ForEach-Object { [pscustomobject]@{ Path = $_.FullName; Version = [version]('{0}.{1}' -f $_.VersionInfo.FileMajorPart, $_.VersionInfo.FileMinorPart) } } |
        Where-Object { $_.Version -ge [version]'4.2' }
}

function Install-BlenderAddon {
    $blenders = @(Get-Blenders)
    if (-not $blenders) { return '-لم نجد Blender 4.2 أو أحدث، والأداة تعمل بدونه' }
    $run = Invoke-Native "$ServerHome\bin\urban-cad-gis-mcp.exe" @('blender-addon', '--out', "$Root\download") 2
    $zip = Get-Item "$Root\download\blender-addon-*.zip" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
    if ($run.Code -ne 0 -or -not $zip) { throw 'ملف إضافة Blender لم يتجهز.' }
    foreach ($blender in $blenders) {
        $run = Invoke-Native $blender.Path @('--background', '--command', 'extension', 'install-file', '--repo', 'user_default', '--enable', $zip) 5
        if ($run.Code -ne 0 -or $run.Out -notlike '*Installed "urban_cad_civil_link"*') { throw "الإضافة لم تُركّب في Blender $($blender.Version)." }
    }
    Remove-Item -LiteralPath "$Root\download" -Recurse -Force
    "تم، لإصدار $(($blenders | ForEach-Object Version) -join ' و')"
}

function Get-ArcGISPro {
    # The release of ArcGIS Pro on this machine, for everyone or for this user only.
    foreach ($key in 'HKLM:\SOFTWARE\ESRI\ArcGISPro', 'HKCU:\SOFTWARE\ESRI\ArcGISPro') {
        $found = (Get-ItemProperty $key -ErrorAction SilentlyContinue).Version
        if ($found -match '^\d+\.\d+') { return [version]$Matches[0] }
    }
}

function Get-AddinFolder { Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'ArcGIS\AddIns\ArcGISPro\{7D6A0C52-3E1B-4F0C-9B7B-5A2C1E8F4D10}' }

function Install-ArcGISAddin {
    $release = Get-ArcGISPro
    if (-not $release) { return '-لم نجد ArcGIS Pro، والأداة تعمل بدونه' }
    if ($release -lt [version]'3.3') { return "-إصدار ArcGIS Pro لديك $release، والإضافة تحتاج 3.3 أو أحدث" }
    $file = "$Root\download\UrbanCadArcGIS.esriAddinX"
    Get-VerifiedFile $ArcGISUrl $ArcGISSha $file
    $folder = Get-AddinFolder
    try {
        New-Item -ItemType Directory -Force $folder | Out-Null
        Copy-Item -LiteralPath $file $folder -Force
    } catch {
        Write-Log "the ArcGIS Pro add-in was not copied: $_"
        throw 'لم نستطع الكتابة في مجلد المستندات. ربما تمنعها حماية المجلدات في Windows Security.'
    }
    Remove-Item -LiteralPath "$Root\download" -Recurse -Force
    $open = if (Get-Process ArcGISPro -ErrorAction SilentlyContinue) { '. أغلق ArcGIS Pro وافتحه لتظهر' } else { '' }
    "تم، لإصدار $release$open"
}

function Save-Settings([string]$path, [string]$text) {
    # Keeps a backup of the old file, and swaps the new one in whole.
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    [IO.File]::WriteAllText("$path.urban-cad.tmp", $text, $Utf8)
    if (Test-Path -LiteralPath $path) {
        Copy-Item -LiteralPath $path "$path.urban-cad-$(Get-Date -Format 'yyyyMMdd-HHmmss').bak"
    }
    Move-Item -LiteralPath "$path.urban-cad.tmp" $path -Force
}

function Set-JsonEntry([string]$path) {
    # Claude Desktop: adds or renews our entry in mcpServers and leaves the rest as it is.
    $settings = New-Object PSObject
    if ((Test-Path -LiteralPath $path) -and [IO.File]::ReadAllText($path).Trim()) {
        $settings = [IO.File]::ReadAllText($path) | ConvertFrom-Json
        if ($settings -isnot [Management.Automation.PSCustomObject]) { throw "ملف الإعدادات غير مفهوم: $path" }
    }
    if (-not $settings.mcpServers) { $settings | Add-Member mcpServers (New-Object PSObject) -Force }
    $values = [ordered]@{ DISCOVERY_MODE = 'search' }
    foreach ($name in $OldEntry, $Entry) {
        $old = $settings.mcpServers.$name
        if ($old.env) { $old.env.PSObject.Properties | ForEach-Object { $values[$_.Name] = $_.Value } }
    }
    $settings.mcpServers.PSObject.Properties.Remove($OldEntry)
    $settings.mcpServers | Add-Member $Entry ([pscustomobject]@{ command = $ServerExe; args = @(); env = [pscustomobject]$values }) -Force
    Save-Settings $path ($settings | ConvertTo-Json -Depth 100)
}

function Set-TomlEntry([string]$path) {
    # Codex: replaces our own tables (or adds them at the end) and leaves every other line as it is.
    $text = ''
    if (Test-Path -LiteralPath $path) { $text = [IO.File]::ReadAllText($path) }
    if ($text -match '(?m)^\s*mcp_servers\s*=') { throw "أضف الأداة يدويًا إلى: $path" }
    $name = "(?:$([regex]::Escape($Entry))|$([regex]::Escape($OldEntry)))"
    $kept = New-Object Collections.Generic.List[string]
    $ours = New-Object Collections.Generic.List[string]
    $inside = $false
    foreach ($line in ($text -split "`r?`n")) {
        if ($line -match '^\s*\[') { $inside = $line -match "^\s*\[\s*mcp_servers\s*\.\s*[`"']?$name[`"']?\s*[\].]" }
        if ($inside) { $ours.Add($line) } else { $kept.Add($line) }
    }
    $values = 'DISCOVERY_MODE = "search"'
    if (($ours -join "`n") -match 'CAD_VERSION["'']?\s*=\s*["''](\d{4})["'']') { $values += ", CAD_VERSION = `"$($Matches[1])`"" }
    $command = $ServerExe.Replace('\', '\\')
    $block = "[mcp_servers.$Entry]", "command = `"$command`"", 'args = []', "env = { $values }", 'startup_timeout_sec = 120', ''
    $before = ($kept -join "`n").TrimEnd()
    if ($before) { $before += "`n`n" }
    Save-Settings $path ($before + ($block -join "`n"))
}

function Get-DesktopSettings {
    # The Store version of Claude Desktop keeps a private copy of its settings, which wins over the usual file.
    $usual = "$env:APPDATA\Claude\claude_desktop_config.json"
    $store = @(Get-ChildItem "$env:LOCALAPPDATA\Packages" -Directory -Filter 'Claude_*' -ErrorAction SilentlyContinue)
    if ($store -or (Test-Path (Split-Path $usual))) { $usual }
    $store | ForEach-Object { "$($_.FullName)\LocalCache\Roaming\Claude\claude_desktop_config.json" } | Where-Object { Test-Path $_ }
}

function Get-CodexSettings {
    $folder = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$env:USERPROFILE\.codex" }
    $store = Get-ChildItem "$env:LOCALAPPDATA\Packages" -Directory -Filter 'OpenAI.Codex_*' -ErrorAction SilentlyContinue
    if ($store -or (Test-Path $folder)) { "$folder\config.toml" }
}

function Get-ClaudeCode {
    $native = "$env:USERPROFILE\.local\bin\claude.exe"
    if (Test-Path $native) { return $native }
    Get-Command claude.exe, claude.cmd -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
}

function Add-ClaudeCode([string]$claude) {
    $plugins = "$env:USERPROFILE\.claude\plugins\installed_plugins.json"
    if ((Test-Path $plugins) -and [IO.File]::ReadAllText($plugins) -match 'urban-cad-(gis|civil3d)-mcp@') { return }
    $values = @('-e', 'DISCOVERY_MODE=search')
    try {
        $all = ([IO.File]::ReadAllText("$env:USERPROFILE\.claude.json") | ConvertFrom-Json).mcpServers
        $old = if ($all.$Entry) { $all.$Entry } else { $all.$OldEntry }
        if ($old.env.CAD_VERSION) { $values += '-e', "CAD_VERSION=$($old.env.CAD_VERSION)" }
    } catch { Write-Log "the old Claude Code entry was not read: $_" }
    foreach ($name in $Entry, $OldEntry) { [void](Invoke-Native $claude @('mcp', 'remove', $name, '-s', 'user') 2) }
    $run = Invoke-Native $claude (@('mcp', 'add', $Entry, '-s', 'user') + $values + @('--', $ServerExe)) 2
    if ($run.Code -ne 0) { throw 'أمر الربط لم ينجح' }
}

function Connect-Assistants {
    $done = @()
    $failed = @()
    $targets = @(Get-DesktopSettings | ForEach-Object { @{ Name = 'Claude Desktop'; Path = $_; Do = { param($p) Set-JsonEntry $p } } })
    $targets += @(Get-CodexSettings | ForEach-Object { @{ Name = 'Codex'; Path = $_; Do = { param($p) Set-TomlEntry $p } } })
    $targets += @(Get-ClaudeCode | Where-Object { $_ } | ForEach-Object { @{ Name = 'Claude Code'; Path = $_; Do = { param($p) Add-ClaudeCode $p } } })
    foreach ($target in $targets) {
        try {
            & $target.Do $target.Path
            Write-Log "connected $($target.Name): $($target.Path)"
            $done += $target.Name
        } catch {
            Write-Log "$($target.Name) was not connected ($($target.Path)): $_"
            $failed += $target.Name
        }
    }
    $done = @($done | Where-Object { $_ -notin $failed } | Select-Object -Unique)
    $failed = @($failed | Select-Object -Unique)
    if (-not $targets) { return '!لم نجد Claude أو Codex. ركّب واحدًا منهما وافتحه مرة، ثم شغّل هذا الملف مرة ثانية' }
    if ($failed) { return "!لم يكتمل الربط مع: $($failed -join '، '). وتم مع: $(if ($done) { $done -join '، ' } else { 'لا شيء' })" }
    "تم مع: $($done -join '، ')"
}

function Get-Blockers {
    # What must be closed first. The installer never closes a program itself.
    if ((Get-Process acad -ErrorAction SilentlyContinue) -and (Get-PluginYears)) { 'AutoCAD / Civil 3D' }
    if ((Get-Process blender -ErrorAction SilentlyContinue) -and (Get-Blenders)) { 'Blender' }
}

function Test-Redirected {
    # True when Windows sends what this process writes in AppData to a Store app's private copy, where Civil 3D and
    # Blender do not look. That is how it is when Claude Desktop starts us.
    $name = "urban-cad-probe-$([guid]::NewGuid().ToString('N'))"
    New-Item -ItemType File "$env:APPDATA\$name" | Out-Null
    try { Test-Path "$env:LOCALAPPDATA\Packages\*\LocalCache\Roaming\$name" } finally { Remove-Item "$env:APPDATA\$name" -Force }
}

function Open-Outside([string]$file) { & "$env:SystemRoot\explorer.exe" $file }

function Start-Outside([int]$minutes = 50) {
    # Runs this same file again through Explorer, as a double click would, and passes on what it prints.
    # Each run has a folder of its own, so two at once do not read each other's answer.
    $run = "$Root\run\$([guid]::NewGuid().ToString('N'))"
    New-Item -ItemType Directory -Force $run | Out-Null
    [IO.File]::WriteAllBytes("$run\Urban-Cad-Setup.cmd", [IO.File]::ReadAllBytes($env:SETUP_FILE))
    $lines = '@echo off', 'title Urban Cad setup', 'echo Installing, this window closes by itself...', 'set "SETUP_OUTSIDE=1"',
        'call "%~dp0Urban-Cad-Setup.cmd" /quiet > "%~dp0result.txt" 2>&1', '>"%~dp0result.code" echo %errorlevel%', 'exit'
    [IO.File]::WriteAllText("$run\run.cmd", ($lines -join "`r`n") + "`r`n", [Text.Encoding]::ASCII)
    Open-Outside "$run\run.cmd"
    $limit = (Get-Date).AddMinutes($minutes)
    while (-not (Test-Path "$run\result.code")) {
        if ((Get-Date) -gt $limit) { return @{ Code = 1; Text = "لم يبدأ التركيب أو لم ينته. افتح هذا الملف بضغطتين: $run\run.cmd" } }
        Start-Sleep -Milliseconds 500
    }
    Start-Sleep -Milliseconds 300
    @{ Code = [int][IO.File]::ReadAllText("$run\result.code").Trim(); Text = [IO.File]::ReadAllText("$run\result.txt").Trim() }
    Remove-Item -LiteralPath $run -Recurse -Force -ErrorAction SilentlyContinue
}

function Wait-Turn($state, [int]$minutes = 40) {
    # One installation at a time: two would take each other's files. Windows frees the lock if its owner is closed.
    New-Item -ItemType Directory -Force $Root | Out-Null
    $limit = (Get-Date).AddMinutes($minutes)
    while ($true) {
        try { return [IO.File]::Open("$Root\setup.lock", 'OpenOrCreate', 'ReadWrite', 'None') } catch [IO.IOException] {
            if ((Get-Date) -gt $limit) { throw 'تركيب آخر ما زال يعمل. انتظر حتى ينتهي ثم جرّب مرة ثانية.' }
            $state.Steps[0] = @{ Status = 'run'; Text = 'تركيب آخر يعمل الآن، ننتظر حتى ينتهي...' }
            Start-Sleep -Milliseconds 500
        }
    }
}

function Invoke-Setup($state) {
    try { $turn = Wait-Turn $state } catch {
        $state.Steps[0] = @{ Status = 'fail'; Text = [string]$_.Exception.Message }
        $state.Result = 'fail'
        $state.Done = $true
        return
    }
    try { Invoke-Steps $state } finally { $turn.Dispose() }
}

function Invoke-Steps($state) {
    # Runs the steps. $state.Steps[i] = @{ Status; Text }; Status: wait, run, ok, skip, warn, fail.
    Write-Log "setup $Version started"
    $actions = { Install-Uv }, { Install-Server }, { Install-Plugin }, { Install-BlenderAddon }, { Install-ArcGISAddin }, { Connect-Assistants }
    $ready = $true
    for ($i = 0; $i -lt $StepNames.Count; $i++) {
        if (-not $ready) { $state.Steps[$i] = @{ Status = 'skip'; Text = 'لم تبدأ' }; continue }
        $state.Steps[$i] = @{ Status = 'run'; Text = 'جارٍ العمل...' }
        try {
            $text = [string](& $actions[$i] | Select-Object -Last 1)
            $status = switch ($text[0]) { '!' { 'warn' } '-' { 'skip' } default { 'ok' } }
            $state.Steps[$i] = @{ Status = $status; Text = $text.TrimStart('!', '-') }
        } catch {
            Write-Log "step $($i + 1) failed: $_ $($_.ScriptStackTrace)"
            $state.Steps[$i] = @{ Status = 'fail'; Text = [string]$_.Exception.Message }
            if ($i -lt 2) { $ready = $false }
        }
        Write-Log "step $($i + 1): $($state.Steps[$i].Status) $($state.Steps[$i].Text)"
    }
    $all = @($state.Steps | ForEach-Object { $_.Status })
    $state.Result = if ($all -contains 'fail') { 'fail' } elseif ($all -contains 'warn') { 'warn' } else { 'ok' }
    $state.Done = $true
}

function New-State {
    $steps = 1..$StepNames.Count | ForEach-Object { @{ Status = 'wait'; Text = '' } }
    [hashtable]::Synchronized(@{ Steps = [object[]]$steps; Done = $false; Result = '' })
}

function Get-FinalText([string]$result) {
    switch ($result) {
        'ok' { "تم التركيب بنجاح.`n1. أغلق Claude أو Codex تمامًا (من جنب الساعة أيضًا) وافتحه من جديد.`n2. افتح رسمًا تجريبيًا في البرنامج.`n3. اكتب للمساعد: اعرض ملخص الرسم المفتوح" }
        'warn' { 'التركيب ناقص خطوة. اقرأ السطر المكتوب بجانب علامة التعجب، ثم شغّل الملف مرة ثانية.' }
        default { "التركيب لم يكتمل. اقرأ السطر المكتوب بجانب علامة الخطأ وجرّب مرة ثانية.`nلو تكررت المشكلة أرسل لنا ملف التفاصيل." }
    }
}

function Show-Window {
    Add-Type -AssemblyName System.Windows.Forms, System.Drawing
    [Windows.Forms.Application]::EnableVisualStyles()
    $rtl = [Windows.Forms.MessageBoxOptions]'RtlReading, RightAlign'
    $title = 'تركيب Urban CAD-GIS MCP'
    $marks = @{ wait = '○'; run = '◌'; ok = '✔'; skip = '–'; warn = '!'; fail = '✖' }
    $colors = @{ wait = 'Gray'; run = 'RoyalBlue'; ok = 'ForestGreen'; skip = 'DimGray'; warn = 'DarkOrange'; fail = 'Firebrick' }

    $form = New-Object Windows.Forms.Form -Property @{
        Text = $title; RightToLeft = 'Yes'; RightToLeftLayout = $true; StartPosition = 'CenterScreen'
        FormBorderStyle = 'FixedSingle'; MaximizeBox = $false; BackColor = 'White'
        AutoScaleMode = 'Dpi'; Font = New-Object Drawing.Font 'Segoe UI', 10
    }
    $form.ClientSize = New-Object Drawing.Size 620, 562
    function Add-Label($text, $x, $y, $w, $h, $size = 10, $style = 'Regular') {
        $label = New-Object Windows.Forms.Label -Property @{
            Text = $text; Location = New-Object Drawing.Point $x, $y; Size = New-Object Drawing.Size $w, $h
            Font = New-Object Drawing.Font 'Segoe UI', $size, ([Drawing.FontStyle]$style); UseMnemonic = $false
        }
        $form.Controls.Add($label)
        $label
    }
    [void](Add-Label 'أداة الأوتوكاد والسيفيل وبلندر وArcGIS للذكاء الاصطناعي' 24 18 572 32 14 'Bold')
    [void](Add-Label "اضغط «ابدأ التركيب» وانتظر. يحتاج إنترنت، وقد يأخذ عدة دقائق. الإصدار $Version" 24 54 572 24)
    $icons = @(); $texts = @()
    for ($i = 0; $i -lt $StepNames.Count; $i++) {
        $y = 92 + $i * 52
        $icons += Add-Label $marks.wait 24 $y 34 34 15 'Bold'
        [void](Add-Label $StepNames[$i] 62 $y 534 22 10.5 'Bold')
        $texts += Add-Label '' 62 ($y + 22) 534 24 9
    }
    $bar = New-Object Windows.Forms.ProgressBar -Property @{ Location = New-Object Drawing.Point 24, 396; Size = New-Object Drawing.Size 572, 8; Style = 'Blocks'; MarqueeAnimationSpeed = 25 }
    $form.Controls.Add($bar)
    $final = Add-Label '' 24 412 572 92 10
    $start = New-Object Windows.Forms.Button -Property @{ Text = 'ابدأ التركيب'; Location = New-Object Drawing.Point 24, 510; Size = New-Object Drawing.Size 170, 38 }
    $details = New-Object Windows.Forms.Button -Property @{ Text = 'ملف التفاصيل'; Location = New-Object Drawing.Point 204, 510; Size = New-Object Drawing.Size 130, 38; Visible = $false }
    $form.Controls.AddRange(@($start, $details))
    $form.AcceptButton = $start
    $ui = @{ State = $null; Shell = $null }

    $timer = New-Object Windows.Forms.Timer -Property @{ Interval = 200 }
    $timer.Add_Tick({
        for ($i = 0; $i -lt $StepNames.Count; $i++) {
            $step = $ui.State.Steps[$i]
            $icons[$i].Text = $marks[$step.Status]
            $icons[$i].ForeColor = $colors[$step.Status]
            $texts[$i].Text = $step.Text
        }
        if ($ui.State.Done -or $ui.Shell.InvocationStateInfo.State -in 'Failed', 'Completed') {
            $timer.Stop()
            $ui.Shell.Dispose()
            $ui.Shell = $null
            $result = if ($ui.State.Done) { $ui.State.Result } else { 'fail' }
            $bar.Style = 'Blocks'
            $bar.Value = if ($result -eq 'ok') { 100 } else { 0 }
            $final.Text = Get-FinalText $result
            $final.ForeColor = $colors[$result]
            $details.Visible = $true
            $start.Text = if ($result -eq 'ok') { 'إغلاق' } else { 'جرّب مرة ثانية' }
            $start.Enabled = $true
        }
    })
    $start.Add_Click({
        if ($ui.State -and $ui.State.Result -eq 'ok') { $form.Close(); return }
        while ($blockers = @(Get-Blockers)) {
            $text = "احفظ عملك وأغلق هذه البرامج، ثم اضغط «إعادة المحاولة»:`n`n" + ($blockers -join "`n")
            if ([Windows.Forms.MessageBox]::Show($form, $text, $title, 'RetryCancel', 'Information', 'Button1', $rtl) -ne 'Retry') { return }
        }
        $start.Enabled = $false
        $final.Text = ''
        $bar.Style = 'Marquee'
        $ui.State = New-State
        $ui.Shell = [PowerShell]::Create()
        [void]$ui.Shell.AddScript('param($file, $state) $env:SETUP_MODE = "library"; . ([scriptblock]::Create([IO.File]::ReadAllText($file, [Text.Encoding]::UTF8))); Invoke-Setup $state')
        [void]$ui.Shell.AddArgument($env:SETUP_FILE).AddArgument($ui.State)
        [void]$ui.Shell.BeginInvoke()
        $timer.Start()
    })
    $details.Add_Click({ Start-Process notepad.exe "`"$LogFile`"" })
    $form.Add_FormClosing({
        if ($ui.Shell) {
            $_.Cancel = $true
            [void][Windows.Forms.MessageBox]::Show($form, 'التركيب ما زال يعمل. انتظر حتى ينتهي.', $title, 'OK', 'Information', 'Button1', $rtl)
        }
    })
    [void]$form.ShowDialog()
    if ($ui.State -and $ui.State.Result -eq 'ok') { 0 } else { 1 }
}

if ($env:SETUP_MODE -eq 'quiet') {
    [Console]::OutputEncoding = $Utf8
    if (Test-Redirected) {
        if ($env:SETUP_OUTSIDE) { "افتح هذا الملف بضغطتين بنفسك: $env:SETUP_FILE"; exit 1 }
        $run = Start-Outside
        $run.Text
        exit $run.Code
    }
    $blockers = @(Get-Blockers)
    if ($blockers) { "أغلق أولًا: $($blockers -join '، ')"; exit 2 }
    $state = New-State
    Invoke-Setup $state
    for ($i = 0; $i -lt $StepNames.Count; $i++) { "[$($state.Steps[$i].Status)] $($StepNames[$i]): $($state.Steps[$i].Text)" }
    Get-FinalText $state.Result
    "أمر الخادم لأي مساعد آخر: $ServerExe"
    "التفاصيل: $LogFile"
    exit $(if ($state.Result -eq 'ok') { 0 } else { 1 })
}
if ($env:SETUP_MODE -eq 'gui') { exit (Show-Window) }
