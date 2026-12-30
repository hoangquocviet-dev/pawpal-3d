# Lightweight click-through cute pink cat paw burst on every left click!
# Stop cleanly via Task Manager or the Cute Cat Cursor Manager GUI.
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$pidFile = Join-Path $env:TEMP "cute-cat-click-effect.pid"
[System.IO.File]::WriteAllText($pidFile, $PID.ToString())

Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;
using System.Windows.Forms;

public class PawBurstForm : Form {
    [DllImport("user32.dll")]
    private static extern short GetAsyncKeyState(int vKey);

    private Timer pollTimer;
    private Timer animTimer;
    private bool wasDown = false;
    private float progress = 1.1f;
    private Point burstCenter;

    public PawBurstForm() {
        this.FormBorderStyle = FormBorderStyle.None;
        this.ShowInTaskbar = false;
        this.TopMost = true;
        this.StartPosition = FormStartPosition.Manual;
        this.Size = new Size(72, 72);
        this.BackColor = Color.Lime;
        this.TransparencyKey = Color.Lime;
        this.DoubleBuffered = true;
        this.Opacity = 0.0;

        pollTimer = new Timer();
        pollTimer.Interval = 25;
        pollTimer.Tick += PollClick;
        pollTimer.Start();

        animTimer = new Timer();
        animTimer.Interval = 20;
        animTimer.Tick += AnimateStep;
    }

    protected override CreateParams CreateParams {
        get {
            CreateParams cp = base.CreateParams;
            // WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            cp.ExStyle |= 0x80000 | 0x20 | 0x80 | 0x08000000;
            return cp;
        }
    }

    protected override bool ShowWithoutActivation { get { return true; } }

    private void PollClick(object sender, EventArgs e) {
        bool isDown = (GetAsyncKeyState(0x01) & 0x8000) != 0;
        if (isDown && !wasDown) {
            burstCenter = Cursor.Position;
            this.Location = new Point(burstCenter.X - 36, burstCenter.Y - 36);
            progress = 0.0f;
            this.Opacity = 0.92;
            if (!this.Visible) this.Show();
            animTimer.Start();
            this.Invalidate();
        }
        wasDown = isDown;
    }

    private void AnimateStep(object sender, EventArgs e) {
        progress += 0.09f;
        if (progress >= 1.0f) {
            animTimer.Stop();
            this.Opacity = 0.0;
            this.Hide();
            return;
        }
        this.Location = new Point(burstCenter.X - 36, burstCenter.Y - 36 - (int)(progress * 18));
        this.Opacity = Math.Max(0.0, 0.92 * (1.0 - progress));
        this.Invalidate();
    }

    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        if (progress >= 1.0f) return;
        Graphics g = e.Graphics;
        g.SmoothingMode = SmoothingMode.AntiAlias;

        float scale = 0.65f + progress * 0.45f;
        g.TranslateTransform(36, 36);
        g.ScaleTransform(scale, scale);

        using (SolidBrush outline = new SolidBrush(Color.FromArgb(62, 42, 54)))
        using (SolidBrush pink = new SolidBrush(Color.FromArgb(255, 148, 182)))
        using (SolidBrush white = new SolidBrush(Color.White)) {
            // Soft outer halo for main paw pad
            g.FillEllipse(white, -13, -4, 26, 20);
            g.FillEllipse(pink, -11, -2, 22, 16);
            // 4 tiny pink toe beans
            int[,] toes = { {-14, -10}, {-5, -16}, {5, -16}, {14, -10} };
            for (int i = 0; i < 4; i++) {
                int tx = toes[i, 0], ty = toes[i, 1];
                g.FillEllipse(white, tx - 5, ty - 6, 10, 12);
                g.FillEllipse(pink, tx - 4, ty - 5, 8, 10);
            }
        }
    }
}
"@

$form = New-Object PawBurstForm
[System.Windows.Forms.Application]::Run($form)
