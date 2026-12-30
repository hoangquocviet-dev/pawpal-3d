$ErrorActionPreference = "Stop"
$srcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installDir = Join-Path $env:LOCALAPPDATA "CuteCatCursor"
$regPath = "HKCU:\Control Panel\Cursors"
$schemesPath = "HKCU:\Control Panel\Cursors\Schemes"

New-Item -ItemType Directory -Path $installDir -Force | Out-Null

$files = @(
    "blackcat-arrow.ani", "blackcat-hand.ani", "blackcat-ibeam.ani", "blackcat-wait.ani",
    "blackcat-help.cur", "blackcat-no.cur", "blackcat-cross.cur", "blackcat-move.cur",
    "blackcat-ns.cur", "blackcat-we.cur", "blackcat-nwse.cur", "blackcat-nesw.cur",
    "blackcat-up.cur", "blackcat-pen.cur"
)
foreach ($f in $files) {
    $src = Join-Path $srcDir $f
    if (-not (Test-Path $src)) { throw "Khong tim thay file: $src" }
    Copy-Item -Path $src -Destination (Join-Path $installDir $f) -Force
}

$p = { param($name) Join-Path $installDir $name }
$cursors = @{
    "Arrow"       = & $p "blackcat-arrow.ani"
    "Help"        = & $p "blackcat-help.cur"
    "AppStarting" = & $p "blackcat-wait.ani"
    "Wait"        = & $p "blackcat-wait.ani"
    "Crosshair"   = & $p "blackcat-cross.cur"
    "IBeam"       = & $p "blackcat-ibeam.ani"
    "NWPen"       = & $p "blackcat-pen.cur"
    "No"          = & $p "blackcat-no.cur"
    "SizeNS"      = & $p "blackcat-ns.cur"
    "SizeWE"      = & $p "blackcat-we.cur"
    "SizeNWSE"    = & $p "blackcat-nwse.cur"
    "SizeNESW"    = & $p "blackcat-nesw.cur"
    "SizeAll"     = & $p "blackcat-move.cur"
    "UpArrow"     = & $p "blackcat-up.cur"
    "Hand"        = & $p "blackcat-hand.ani"
}

foreach ($entry in $cursors.GetEnumerator()) {
    Set-ItemProperty -Path $regPath -Name $entry.Key -Value $entry.Value
}
Set-ItemProperty -Path $regPath -Name "(default)" -Value "Cute Black Cat Animated"

# Register in Windows Mouse Properties -> Pointers -> Schemes!
if (-not (Test-Path $schemesPath)) { New-Item -Path $schemesPath -Force | Out-Null }
$schemeOrder = @("Arrow","Help","AppStarting","Wait","Crosshair","IBeam","NWPen","No","SizeNS","SizeWE","SizeNWSE","SizeNESW","SizeAll","UpArrow","Hand")
$schemeStr = ($schemeOrder | ForEach-Object { $cursors[$_] }) -join ","
Set-ItemProperty -Path $schemesPath -Name "Cute Black Cat Animated" -Value $schemeStr

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CursorRefreshFull {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}
"@
[CursorRefreshFull]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 0x02) | Out-Null
Write-Host "Da ap dung tron bo 15 con tro MEO DEN DONG thanh cong!" -ForegroundColor Green
