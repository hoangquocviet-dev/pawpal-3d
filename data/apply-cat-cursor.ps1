$ErrorActionPreference = "Stop"
$srcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installDir = Join-Path $env:LOCALAPPDATA "CuteCatCursor"
$regPath = "HKCU:\Control Panel\Cursors"

New-Item -ItemType Directory -Path $installDir -Force | Out-Null

$files = @("cat-arrow.cur", "cat-hand.cur", "cat-ibeam.cur", "cat-wait.cur")
foreach ($f in $files) {
    $src = Join-Path $srcDir $f
    if (-not (Test-Path $src)) {
        throw "Khong tim thay file con tro: $src"
    }
    Copy-Item -Path $src -Destination (Join-Path $installDir $f) -Force
}

$cursors = @{
    "Arrow"       = Join-Path $installDir "cat-arrow.cur"
    "Hand"        = Join-Path $installDir "cat-hand.cur"
    "IBeam"       = Join-Path $installDir "cat-ibeam.cur"
    "Wait"        = Join-Path $installDir "cat-wait.cur"
    "AppStarting" = Join-Path $installDir "cat-wait.cur"
}

foreach ($entry in $cursors.GetEnumerator()) {
    Set-ItemProperty -Path $regPath -Name $entry.Key -Value $entry.Value
}
Set-ItemProperty -Path $regPath -Name "(default)" -Value "Cute Cat"

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CursorRefresh {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}
"@

$ok = [CursorRefresh]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 0x02)
if ($ok) {
    Write-Host "Da cai va ap dung bo con tro meo cute thanh cong!" -ForegroundColor Green
} else {
    Write-Warning "Da cap nhat Registry nhung khong the reload tu dong. Hay thu mo Mouse Settings."
}
