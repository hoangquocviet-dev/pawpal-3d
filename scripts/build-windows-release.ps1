param(
    [string]$Version = "2.0.0",
    [string]$OutDir = ""
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = Join-Path $repoRoot "dist"
}

$buildDir = Join-Path $repoRoot "build\win-release"
if (Test-Path $buildDir) { Remove-Item $buildDir -Recurse -Force }
New-Item -ItemType Directory -Path $buildDir -Force | Out-Null
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null

# 1. Stage clean Windows distribution folder (no Python/dev/macOS sources)
$stageDir = Join-Path $buildDir "PawPal3D-Windows"
New-Item -ItemType Directory -Path $stageDir -Force | Out-Null

foreach ($item in @(
    "Bat-Meo-Chay-Theo-Chuot.vbs",
    "Quan-Ly-Con-Tro-Meo.vbs",
    "Khoi-Phuc-Mac-Dinh.vbs",
    "HUONG-DAN.txt",
    "LICENSE"
)) {
    Copy-Item (Join-Path $repoRoot $item) (Join-Path $stageDir $item) -Force
}
Copy-Item (Join-Path $repoRoot "data") (Join-Path $stageDir "data") -Recurse -Force

# 2. Build embedded payload.zip and deterministic stamp for single-file PawPal3D-Windows.exe
$payloadZip = Join-Path $buildDir "payload.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($stageDir, $payloadZip, [System.IO.Compression.CompressionLevel]::Optimal, $false)

$hash = (Get-FileHash $payloadZip -Algorithm SHA256).Hash
$stampFile = Join-Path $buildDir "payload.stamp"
[System.IO.File]::WriteAllText($stampFile, "$Version-$hash", [System.Text.Encoding]::UTF8)

# 3. Compile standalone single-file .NET Framework 4.x launcher using built-in csc.exe
$csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) {
    $csc = Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe"
}
if (-not (Test-Path $csc)) {
    throw "Microsoft .NET Framework csc.exe compiler not found."
}

$exeOut = Join-Path $OutDir "PawPal3D-Windows.exe"
$iconPath = Join-Path $repoRoot "assets\pawpal.ico"
$launcherCs = Join-Path $repoRoot "src\PawPalLauncher.cs"

$cscArgs = @(
    "/nologo",
    "/target:winexe",
    "/optimize+",
    "/platform:anycpu",
    "/out:$exeOut",
    "/reference:System.Windows.Forms.dll",
    "/reference:System.IO.Compression.dll",
    "/reference:System.IO.Compression.FileSystem.dll",
    "/resource:$payloadZip,PawPal3D.payload.zip",
    "/resource:$stampFile,PawPal3D.payload.stamp"
)
if (Test-Path $iconPath) {
    $cscArgs += "/win32icon:$iconPath"
}
$cscArgs += $launcherCs

& $csc @cscArgs
if ($LASTEXITCODE -ne 0) {
    throw "csc.exe failed with exit code $LASTEXITCODE"
}

# 4. Also create clean portable PawPal3D-Windows.zip (.vbs launchers + data/)
$zipOut = Join-Path $OutDir "PawPal3D-Windows.zip"
if (Test-Path $zipOut) { Remove-Item $zipOut -Force }
[System.IO.Compression.ZipFile]::CreateFromDirectory($stageDir, $zipOut, [System.IO.Compression.CompressionLevel]::Optimal, $true)

Write-Host "Built single-file EXE: $exeOut ($([math]::Round((Get-Item $exeOut).Length / 1MB, 2)) MB)"
Write-Host "Built portable ZIP:    $zipOut ($([math]::Round((Get-Item $zipOut).Length / 1MB, 2)) MB)"
