Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $env:TEMP "cute-cat-click-effect.pid"
$catPidFile = Join-Path $env:TEMP "cute-blackcat-companion.pid"

function Is-ProcRunning($file) {
    if (Test-Path $file) {
        $p = (Get-Content $file -ErrorAction SilentlyContinue).Trim()
        if ($p -and (Get-Process -Id $p -ErrorAction SilentlyContinue)) { return $true }
    }
    return $false
}

function Stop-ProcFile($file) {
    if (Test-Path $file) {
        $p = (Get-Content $file -ErrorAction SilentlyContinue).Trim()
        if ($p) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }
        Remove-Item $file -Force -ErrorAction SilentlyContinue
    }
}

function Set-CursorSize([int]$sizePx) {
    Set-ItemProperty -Path "HKCU:\Control Panel\Cursors" -Name "CursorBaseSize" -Value $sizePx -Type DWord
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class SizeRefresher {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}
"@ -ErrorAction SilentlyContinue
    [SizeRefresher]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 0x02) | Out-Null
}

$form = New-Object System.Windows.Forms.Form
$form.Text = "Quản Lý Con Trỏ Mèo Cute"
$form.Size = New-Object System.Drawing.Size(405, 505)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.BackColor = [System.Drawing.Color]::FromArgb(252, 247, 250)
$form.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)

$title = New-Object System.Windows.Forms.Label
$title.Text = "BỘ CON TRỎ MÈO CUTE"
$title.Font = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$title.ForeColor = [System.Drawing.Color]::FromArgb(74, 48, 58)
$title.AutoSize = $false
$title.Size = New-Object System.Drawing.Size(375, 30)
$title.Location = New-Object System.Drawing.Point(10, 12)
$title.TextAlign = "MiddleCenter"
$form.Controls.Add($title)

$status = New-Object System.Windows.Forms.Label
$status.Text = "Chọn kiểu con trỏ hoặc bé mèo chạy theo chuột:"
$status.ForeColor = [System.Drawing.Color]::FromArgb(115, 92, 102)
$status.Size = New-Object System.Drawing.Size(370, 24)
$status.Location = New-Object System.Drawing.Point(12, 44)
$status.TextAlign = "MiddleCenter"
$form.Controls.Add($status)

function Make-Btn($text, $y, $bgR, $bgG, $bgB, $fgWhite=$false) {
    $b = New-Object System.Windows.Forms.Button
    $b.Text = $text
    $b.Location = New-Object System.Drawing.Point(26, $y)
    $b.Size = New-Object System.Drawing.Size(338, 38)
    $b.FlatStyle = "Flat"
    $b.FlatAppearance.BorderColor = [System.Drawing.Color]::FromArgb(228, 185, 200)
    $b.BackColor = [System.Drawing.Color]::FromArgb($bgR, $bgG, $bgB)
    $b.ForeColor = if ($fgWhite) { [System.Drawing.Color]::White } else { [System.Drawing.Color]::FromArgb(55, 40, 48) }
    $b.Font = New-Object System.Drawing.Font("Segoe UI", 9.5, [System.Drawing.FontStyle]::Bold)
    $b.Cursor = [System.Windows.Forms.Cursors]::Hand
    $form.Controls.Add($b)
    return $b
}

# Featured Threads-style chasing black cat companion!
$btnCompanion = Make-Btn "" 76 34 32 44 $true
$btnCompanion.Text = if (Is-ProcRunning $catPidFile) { "Mèo Đen Chạy Theo Chuột (Threads): ĐANG BẬT" } else { "Mèo Đen Chạy Theo Chuột (Threads): ĐANG TẮT" }
$btnCompanion.Add_Click({
    if (Is-ProcRunning $catPidFile) {
        Stop-ProcFile $catPidFile
        $btnCompanion.Text = "Mèo Đen Chạy Theo Chuột (Threads): ĐANG TẮT"
        $status.Text = "Đã tắt bé mèo đen chạy theo chuột."
    } else {
        $script = Join-Path $dir "BlackCatCompanion.ps1"
        Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`"" -WindowStyle Hidden
        $btnCompanion.Text = "Mèo Đen Chạy Theo Chuột (Threads): ĐANG BẬT"
        $status.Text = "Bé mèo đen đã xuất hiện! Thử di chuột khắp màn hình xem nha."
    }
})

$btnDot   = Make-Btn "Con trỏ Chấm Đen tối giản (đi kèm Mèo Threads)" 122 246 244 250 $false
$btnBlack = Make-Btn "Con trỏ Mèo Đen Động (Full 15 trạng thái)" 168 68 58 78 $true
$btnWhite = Make-Btn "Con trỏ Mèo Trắng Cute (Tĩnh)" 214 255 224 234 $false
$btnReset = Make-Btn "Khôi phục mặc định Windows (Tắt tất cả)" 260 238 238 242 $false

$btnDot.Add_Click({
    & (Join-Path $dir "apply-dot-cursor.ps1")
    $status.Text = "Đã đổi con trỏ sang Chấm Đen tối giản giống clip Threads!"
})
$btnBlack.Add_Click({
    & (Join-Path $dir "apply-blackcat-ani.ps1")
    $status.Text = "Đã bật bộ con trỏ Mèo Đen Động (Full 15 trạng thái)!"
})
$btnWhite.Add_Click({
    & (Join-Path $dir "apply-cat-cursor.ps1")
    $status.Text = "Đã bật bộ con trỏ Mèo Trắng Cute!"
})
$btnReset.Add_Click({
    Stop-ProcFile $pidFile
    Stop-ProcFile $catPidFile
    & (Join-Path $dir "restore-default-cursor.ps1")
    $btnClickFx.Text = "Hiệu ứng Click Dấu Chân Mèo: ĐANG TẮT"
    $btnCompanion.Text = "Mèo Đen Chạy Theo Chuột (Threads): ĐANG TẮT"
    $status.Text = "Đã khôi phục mặc định Windows và tắt mọi hiệu ứng!"
})

# Size selector row
$lblSize = New-Object System.Windows.Forms.Label
$lblSize.Text = "Kích thước con trỏ:"
$lblSize.Location = New-Object System.Drawing.Point(26, 312)
$lblSize.Size = New-Object System.Drawing.Size(150, 22)
$form.Controls.Add($lblSize)

$sizes = @(
    @{ Label="Nhỏ (32)"; Val=32; X=26 },
    @{ Label="Vừa (48)"; Val=48; X=142 },
    @{ Label="To (64)";  Val=64; X=258 }
)
foreach ($s in $sizes) {
    $sb = New-Object System.Windows.Forms.Button
    $sb.Text = $s.Label
    $sb.Tag = $s.Val
    $sb.Location = New-Object System.Drawing.Point($s.X, 338)
    $sb.Size = New-Object System.Drawing.Size(106, 34)
    $sb.FlatStyle = "Flat"
    $sb.BackColor = [System.Drawing.Color]::White
    $sb.FlatAppearance.BorderColor = [System.Drawing.Color]::FromArgb(225, 180, 195)
    $sb.Add_Click({
        param($sender, $e)
        Set-CursorSize $sender.Tag
        $status.Text = "Đã đổi kích thước con trỏ thành $($sender.Tag)px!"
    })
    $form.Controls.Add($sb)
}

# Click paw effect toggle
$btnClickFx = Make-Btn "" 386 255 240 245 $false
$btnClickFx.Text = if (Is-ProcRunning $pidFile) { "Hiệu ứng Click Dấu Chân Mèo: ĐANG BẬT" } else { "Hiệu ứng Click Dấu Chân Mèo: ĐANG TẮT" }
$btnClickFx.Add_Click({
    if (Is-ProcRunning $pidFile) {
        Stop-ProcFile $pidFile
        $btnClickFx.Text = "Hiệu ứng Click Dấu Chân Mèo: ĐANG TẮT"
        $status.Text = "Đã tắt hiệu ứng click dấu chân mèo."
    } else {
        $fxScript = Join-Path $dir "click-paw-effect.ps1"
        Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$fxScript`"" -WindowStyle Hidden
        $btnClickFx.Text = "Hiệu ứng Click Dấu Chân Mèo: ĐANG BẬT"
        $status.Text = "Đã bật hiệu ứng click dấu chân mèo!"
    }
})

[void]$form.ShowDialog()
