$ErrorActionPreference = "Stop"

# 1. Stop any running Black Cat Companion & Click Paw Effect cleanly!
foreach ($pf in @("cute-blackcat-companion.pid", "cute-cat-click-effect.pid")) {
    $full = Join-Path $env:TEMP $pf
    if (Test-Path $full) {
        $p = (Get-Content $full -ErrorAction SilentlyContinue).Trim()
        if ($p) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }
        Remove-Item $full -Force -ErrorAction SilentlyContinue
    }
}
# Fallback: kill any stray powershell process running BlackCatCompanion or click-paw-effect
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'BlackCatCompanion\.ps1|click-paw-effect\.ps1' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

# 2. Restore all 15 Windows Default cursors
$regPath = "HKCU:\Control Panel\Cursors"
$w = Join-Path $env:SystemRoot "Cursors"

$defaults = @{
    "Arrow"       = Join-Path $w "aero_arrow.cur"
    "Help"        = Join-Path $w "aero_helpsel.cur"
    "AppStarting" = Join-Path $w "aero_working.ani"
    "Wait"        = Join-Path $w "aero_busy.ani"
    "Crosshair"   = ""
    "IBeam"       = ""
    "NWPen"       = Join-Path $w "aero_pen.cur"
    "No"          = Join-Path $w "aero_unavail.cur"
    "SizeNS"      = Join-Path $w "aero_ns.cur"
    "SizeWE"      = Join-Path $w "aero_ew.cur"
    "SizeNWSE"    = Join-Path $w "aero_nwse.cur"
    "SizeNESW"    = Join-Path $w "aero_nesw.cur"
    "SizeAll"     = Join-Path $w "aero_move.cur"
    "UpArrow"     = Join-Path $w "aero_up.cur"
    "Hand"        = Join-Path $w "aero_link.cur"
}

foreach ($entry in $defaults.GetEnumerator()) {
    Set-ItemProperty -Path $regPath -Name $entry.Key -Value $entry.Value
}
Set-ItemProperty -Path $regPath -Name "(default)" -Value "Windows Default"
Set-ItemProperty -Path $regPath -Name "CursorBaseSize" -Value 32 -Type DWord

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CursorRefreshDefault {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}
"@ -ErrorAction SilentlyContinue
[CursorRefreshDefault]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 0x02) | Out-Null
