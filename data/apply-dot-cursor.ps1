$ErrorActionPreference = "Stop"
$srcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installDir = Join-Path $env:LOCALAPPDATA "CuteCatCursor"
$regPath = "HKCU:\Control Panel\Cursors"

New-Item -ItemType Directory -Path $installDir -Force | Out-Null
$src = Join-Path $srcDir "dot-arrow.cur"
$dst = Join-Path $installDir "dot-arrow.cur"
Copy-Item -Path $src -Destination $dst -Force

Set-ItemProperty -Path $regPath -Name "Arrow" -Value $dst
Set-ItemProperty -Path $regPath -Name "Hand" -Value $dst
Set-ItemProperty -Path $regPath -Name "(default)" -Value "Minimal Black Dot (Threads Cat)"

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class DotCursorRefresh {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}
"@ -ErrorAction SilentlyContinue
[DotCursorRefresh]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 0x02) | Out-Null
