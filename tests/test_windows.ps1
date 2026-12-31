$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$dataDir = Join-Path $repoRoot "data"

Write-Host "=== Running PawPal 3D Windows Native Tests ==="

# 1. PowerShell AST syntax check for all scripts in data/
$psFiles = Get-ChildItem "$dataDir\*.ps1"
foreach ($ps in $psFiles) {
    $errs = $null
    [System.Management.Automation.Language.Parser]::ParseFile($ps.FullName, [ref]$null, [ref]$errs) | Out-Null
    if ($errs.Count -gt 0) {
        throw "PowerShell syntax error in $($ps.Name): $($errs[0].Message)"
    }
}
Write-Host "[PASS] PowerShell AST syntax check ($($psFiles.Count) scripts)"

# 2. UTF-8 BOM check on Vietnamese GUI scripts (required for PowerShell 5.1 diacritics!)
foreach ($name in @("BlackCatCompanion.ps1", "Quan-Ly-Con-Tro-Meo.ps1")) {
    $bytes = [System.IO.File]::ReadAllBytes((Join-Path $dataDir $name))
    if ($bytes.Length -lt 3 -or $bytes[0] -ne 0xEF -or $bytes[1] -ne 0xBB -or $bytes[2] -ne 0xBF) {
        throw "$name is missing UTF-8 BOM (Vietnamese text will break on Windows PowerShell 5.1)"
    }
}
Write-Host "[PASS] UTF-8 BOM encoding check for Vietnamese UI scripts"

# 3. Real Win32 LoadImageW verification for EVERY .cur and .ani cursor file
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class Win32CursorValidator {
    [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern IntPtr LoadImage(IntPtr hInst, string lpszName, uint uType, int cxDesired, int cyDesired, uint fuLoad);
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool DestroyCursor(IntPtr hCursor);
}
"@
$curFiles = Get-ChildItem $dataDir -File | Where-Object { $_.Extension -in @('.cur', '.ani') }
foreach ($cf in $curFiles) {
    $h = [Win32CursorValidator]::LoadImage([IntPtr]::Zero, $cf.FullName, 2, 0, 0, 0x10)
    $err = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
    if ($h -eq [IntPtr]::Zero) {
        throw "Win32 LoadImage failed for $($cf.Name) (err=$err)"
    }
    [Win32CursorValidator]::DestroyCursor($h) | Out-Null
}
Write-Host "[PASS] Win32 LoadImageW verified all $($curFiles.Count) .cur/.ani cursor files"

# 4. Compile & smoke-test Cat3DCompanionPro C# class (without leaving process running or changing registry)
$companionPath = Join-Path $dataDir "BlackCatCompanion.ps1"
$code = (Get-Content $companionPath -Raw) -replace '\$MyInvocation\.MyCommand\.Path', "'$companionPath'"
$code = $code -replace 'ApplyToyCursor\(currentToy, false\);', '// skipped in test'
$code = $code -replace '\[System\.Windows\.Forms\.Application\]::Run\(\$form\)', '$form.Show(); Start-Sleep -Milliseconds 120; [System.Windows.Forms.Application]::DoEvents(); if (-not $form.Visible) { throw "Form did not become visible" }; $form.Close()'
Invoke-Expression $code
Write-Host "[PASS] Cat3DCompanionPro C# compilation & live render smoke test"

# 5. Validate PawPalLauncher.cs compiles cleanly via .NET Framework csc.exe
$launcherCs = Join-Path $repoRoot "src\PawPalLauncher.cs"
if (Test-Path $launcherCs) {
    $csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
    if (-not (Test-Path $csc)) { $csc = Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe" }
    $tmpExe = Join-Path $env:TEMP "pawpal_launcher_test.exe"
    & $csc /nologo /target:winexe /out:$tmpExe /reference:System.Windows.Forms.dll /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll $launcherCs
    if ($LASTEXITCODE -ne 0) { throw "PawPalLauncher.cs compilation failed" }
    Remove-Item $tmpExe -Force -ErrorAction SilentlyContinue
    Write-Host "[PASS] PawPalLauncher.cs csc.exe compilation check"
}

Write-Host "=== ALL WINDOWS NATIVE TESTS PASSED ===" -ForegroundColor Green
