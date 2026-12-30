# 3D Pet Desktop Companion Pro (Windows)
# 8 3D Pets (5 Cats + Shiba + Panda + Capybara), Scroll Roll, Shake Dizzy, Alt+Shift+C Hotkey, Focus Mode, Petting Hearts, 4 Toys!
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$dataDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installDataDir = Join-Path (Join-Path $env:LOCALAPPDATA "CuteCatCursor") "data"
New-Item -ItemType Directory -Path $installDataDir -Force | Out-Null

foreach ($f in @(
    "cat3d-black.png","cat3d-siamese.png","cat3d-white.png","cat3d-orange.png","cat3d-gray.png",
    "cat3d-shiba.png","cat3d-panda.png","cat3d-capybara.png",
    "dot-arrow.cur","toy-laser.cur","toy-fish.cur","toy-yarn.cur",
    "apply-dot-cursor.ps1","restore-default-cursor.ps1","BlackCatCompanion.ps1"
)) {
    $srcF = Join-Path $dataDir $f
    $dstF = Join-Path $installDataDir $f
    if ((Test-Path $srcF) -and ($srcF -ne $dstF)) {
        Copy-Item -Path $srcF -Destination $dstF -Force -ErrorAction SilentlyContinue
    }
}

$assetDir = if (Test-Path (Join-Path $dataDir "cat3d-black.png")) { $dataDir } else { $installDataDir }
if (-not (Test-Path (Join-Path $assetDir "cat3d-black.png"))) {
    [System.Windows.Forms.MessageBox]::Show("Không tìm thấy dữ liệu pet 3D (cat3d-black.png)!", "Cute Pet 3D")
    exit 1
}

$pidFile = Join-Path $env:TEMP "cute-blackcat-companion.pid"
if (Test-Path $pidFile) {
    $oldPid = (Get-Content $pidFile -ErrorAction SilentlyContinue).Trim()
    if ($oldPid -and $oldPid -ne $PID.ToString()) {
        Stop-Process -Id $oldPid -Force -ErrorAction SilentlyContinue
    }
}
[System.IO.File]::WriteAllText($pidFile, $PID.ToString())

Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

public class Cat3DCompanionPro : Form {
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int x, y; public POINT(int x, int y) { this.x = x; this.y = y; } }
    [StructLayout(LayoutKind.Sequential)] public struct SIZE { public int cx, cy; public SIZE(int cx, int cy) { this.cx = cx; this.cy = cy; } }
    [StructLayout(LayoutKind.Sequential, Pack = 1)] public struct BLENDFUNCTION { public byte BlendOp, BlendFlags, SourceConstantAlpha, AlphaFormat; }

    private delegate IntPtr LowLevelMouseProc(int nCode, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll", SetLastError = true)] private static extern IntPtr SetWindowsHookEx(int idHook, LowLevelMouseProc lpfn, IntPtr hMod, uint dwThreadId);
    [DllImport("user32.dll", SetLastError = true)] private static extern bool UnhookWindowsHookEx(IntPtr hhk);
    [DllImport("user32.dll", SetLastError = true)] private static extern IntPtr CallNextHookEx(IntPtr hhk, int nCode, IntPtr wParam, IntPtr lParam);
    [DllImport("kernel32.dll", CharSet = CharSet.Auto)] private static extern IntPtr GetModuleHandle(string lpModuleName);

    [DllImport("user32.dll", SetLastError = true)] private static extern bool RegisterHotKey(IntPtr hWnd, int id, uint fsModifiers, uint vk);
    [DllImport("user32.dll", SetLastError = true)] private static extern bool UnregisterHotKey(IntPtr hWnd, int id);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool UpdateLayeredWindow(IntPtr hwnd, IntPtr hdcDst, ref POINT pptDst, ref SIZE psize, IntPtr hdcSrc, ref POINT pprSrc, int crKey, ref BLENDFUNCTION pblend, int dwFlags);
    [DllImport("user32.dll", SetLastError = true)] private static extern IntPtr GetDC(IntPtr hWnd);
    [DllImport("user32.dll", SetLastError = true)] private static extern int ReleaseDC(IntPtr hWnd, IntPtr hDC);
    [DllImport("gdi32.dll", SetLastError = true)] private static extern IntPtr CreateCompatibleDC(IntPtr hDC);
    [DllImport("gdi32.dll", SetLastError = true)] private static extern bool DeleteDC(IntPtr hdc);
    [DllImport("gdi32.dll", SetLastError = true)] private static extern IntPtr SelectObject(IntPtr hDC, IntPtr hObject);
    [DllImport("gdi32.dll", SetLastError = true)] private static extern bool DeleteObject(IntPtr hObject);
    [DllImport("user32.dll")] private static extern short GetAsyncKeyState(int vKey);
    [DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll", SetLastError = true)] private static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll", SetLastError = true)] private static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
    [DllImport("user32.dll")] private static extern bool SetProcessDPIAware();
    [DllImport("winmm.dll")] private static extern uint timeBeginPeriod(uint uPeriod);
    [DllImport("winmm.dll")] private static extern uint timeEndPeriod(uint uPeriod);

    public static void EnableCrispDpi() {
        try { SetProcessDPIAware(); } catch {}
    }

    private class HeartParticle { public float x, y, vx, vy, life, maxLife, scale, phase; }
    private enum VfxKind { Spark, Dust, Ripple, SwipeArc, Emote, SleepZ }
    private class VfxParticle {
        public VfxKind kind;
        public float x, y, vx, vy, life, maxLife, size, sizeEnd, angle, phase;
        public Color color, color2;
        public string text;
        public int style; // 0=star, 1=droplet, 2=puff
    }

    private const int CELL = 128;
    private const int HEADROOM = 44;
    private const int PAD = 28;
    private const int PAD_B = 18;
    private const int HOTKEY_ID = 9001;
    private const int WH_MOUSE_LL = 14;
    private const int WM_MOUSEWHEEL = 0x020A;
    private const int WM_HOTKEY = 0x0312;

    private string assetDir, installDataDir;
    private string skinPrefFile, sizePrefFile, toyPrefFile, vfxPrefFile, startupVbsPath;
    private string currentSkin = "black";
    private string currentToy = "dot";
    private bool vfxEnabled = true;
    private Bitmap atlas;
    private int displaySize = 108;
    private bool focusMode = false;
    private Timer timer;
    private NotifyIcon tray;

    private LowLevelMouseProc mouseProc;
    private IntPtr mouseHook = IntPtr.Zero;
    private volatile int pendingScrollTicks = 0;

    private Dictionary<string, ToolStripMenuItem> skinItems = new Dictionary<string, ToolStripMenuItem>();
    private ToolStripMenuItem miAutostart, miFocus, miVfx;
    private ToolStripMenuItem miSz48, miSz64, miSz84, miSz108, miSz140;
    private ToolStripMenuItem miToyDot, miToyLaser, miToyFish, miToyYarn, miToyDefault;

    private float catX, catY, catYaw = 45.0f;
    private float velX = 0.0f, velY = 0.0f;
    private float circleChaseEnergy = 0.0f;
    private float bankAngle = 0.0f, targetBankAngle = 0.0f;
    private float squashVal = 0.0f, squashVel = 0.0f;
    private bool hiResTimer = false;
    private Stopwatch frameWatch = new Stopwatch();
    private Bitmap frameBuf = null;
    private Graphics frameGfx = null;
    private int frameBufSize = 0;
    private int lastRow = -1, lastCol = -1, lastSz = -1, lastTiltQ = 999, lastSquashQ = 999;
    private int lastWinLeft = int.MinValue, lastWinTop = int.MinValue;
    private float animFrame = 0.0f, idleSec = 0.0f;
    private float pounceProgress = 0.0f, pounceCooldown = 0.0f;
    private float swatProgress = 0.0f;
    private bool queuedSwat = false;
    private float actionProgress = 0.0f;
    private float rollTimer = 0.0f;
    private float dizzyTimer = 0.0f;
    private float pounceDirX = 1.0f, pounceDirY = 0.0f;
    private bool wasLeftDown = false, wasRightDown = false;
    private float lastClickAge = 9.0f;
    private int clickCombo = 0;
    private float dustCooldown = 0.0f, sleepZCooldown = 0.0f;

    // Shake detector (rapid horizontal reversals!)
    private int lastShakeDir = 0;
    private int shakeReversals = 0;
    private float shakeWindow = 0.0f;

    // Petting & FX
    private float petEnergy = 0.0f, petCooldown = 0.0f, fxClock = 0.0f;
    private List<HeartParticle> hearts = new List<HeartParticle>();
    private List<VfxParticle> vfx = new List<VfxParticle>();
    private Random rng = new Random();
    private float idleActionTimer = 10.0f;
    private float roamTargetX = 0.0f, roamTargetY = 0.0f;
    private Point lastCursorPos;

    private enum CatState { Walk, Pounce, Sit, Loaf, Swat, Roam, Stretch, Groom, ScrollRoll, Dizzy, GoSleepCorner, CornerSleep }
    private CatState state = CatState.Sit;

    public Cat3DCompanionPro(string assetDir, string installDataDir) {
        this.assetDir = assetDir;
        this.installDataDir = installDataDir;
        string prefDir = Path.GetDirectoryName(installDataDir);
        this.skinPrefFile = Path.Combine(prefDir, "skin.txt");
        this.sizePrefFile = Path.Combine(prefDir, "size.txt");
        this.toyPrefFile  = Path.Combine(prefDir, "toy.txt");
        this.vfxPrefFile  = Path.Combine(prefDir, "vfx.txt");
        this.startupVbsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "CuteCat3DCompanion.vbs");

        string[] validSkins = { "black","siamese","orange","white","gray","shiba","panda","capybara" };
        if (File.Exists(skinPrefFile)) {
            string s = File.ReadAllText(skinPrefFile).Trim().ToLower();
            if (Array.IndexOf(validSkins, s) >= 0) currentSkin = s;
        }
        if (File.Exists(sizePrefFile)) {
            int savedSz;
            if (int.TryParse(File.ReadAllText(sizePrefFile).Trim(), out savedSz) && (savedSz == 48 || savedSz == 64 || savedSz == 84 || savedSz == 108 || savedSz == 140)) {
                displaySize = savedSz;
            }
        }
        if (File.Exists(toyPrefFile)) {
            string t = File.ReadAllText(toyPrefFile).Trim().ToLower();
            if (t == "dot" || t == "laser" || t == "fish" || t == "yarn" || t == "default") currentToy = t;
        }
        if (File.Exists(vfxPrefFile)) {
            vfxEnabled = (File.ReadAllText(vfxPrefFile).Trim() != "0");
        }

        LoadSkin(currentSkin);
        ApplyToyCursor(currentToy, false);

        this.FormBorderStyle = FormBorderStyle.None;
        this.ShowInTaskbar = false;
        this.TopMost = true;
        this.StartPosition = FormStartPosition.Manual;
        this.Size = new Size(displaySize + PAD * 2, displaySize + HEADROOM + PAD_B);

        Point p = Cursor.Position;
        lastCursorPos = p;
        catX = p.X - 36;
        catY = p.Y + 6;
        idleActionTimer = 9.0f + (float)rng.NextDouble() * 7.0f;

        BuildTrayMenu();

        // Install lightweight global mouse wheel hook for Scroll Roll reaction!
        mouseProc = MouseHookCallback;
        using (Process curProcess = Process.GetCurrentProcess())
        using (ProcessModule curModule = curProcess.MainModule) {
            mouseHook = SetWindowsHookEx(WH_MOUSE_LL, mouseProc, GetModuleHandle(curModule.ModuleName), 0);
        }

        try { timeBeginPeriod(1); hiResTimer = true; } catch {}

        timer = new Timer();
        timer.Interval = 15; // True rock-solid 60 FPS with 1ms Windows multimedia timer!
        timer.Tick += OnTick;
        frameWatch.Start();
        timer.Start();
    }

    protected override void OnHandleCreated(EventArgs e) {
        base.OnHandleCreated(e);
        // Global hotkey: Alt + Shift + C (MOD_ALT=1 | MOD_SHIFT=4, VK_C=0x43) to toggle Focus Mode!
        RegisterHotKey(this.Handle, HOTKEY_ID, 0x0001 | 0x0004, 0x43);
    }

    protected override void WndProc(ref Message m) {
        if (m.Msg == WM_HOTKEY && m.WParam.ToInt32() == HOTKEY_ID) {
            ToggleFocusMode();
        }
        base.WndProc(ref m);
    }

    private IntPtr MouseHookCallback(int nCode, IntPtr wParam, IntPtr lParam) {
        if (nCode >= 0 && wParam.ToInt32() == WM_MOUSEWHEEL) {
            pendingScrollTicks++;
        }
        return CallNextHookEx(mouseHook, nCode, wParam, lParam);
    }

    private void LoadSkin(string skin) {
        string path = Path.Combine(assetDir, "cat3d-" + skin + ".png");
        if (!File.Exists(path)) path = Path.Combine(assetDir, "cat3d-black.png");
        Bitmap next = new Bitmap(path);
        Bitmap prev = this.atlas;
        this.atlas = next;
        this.currentSkin = skin;
        this.lastRow = -1;
        if (prev != null) prev.Dispose();
        try { File.WriteAllText(skinPrefFile, skin); } catch {}
        UpdateSkinChecks();
    }

    private void ApplyToyCursor(string toy, bool savePref) {
        if (savePref) {
            currentToy = toy;
            try { File.WriteAllText(toyPrefFile, toy); } catch {}
        }
        try {
            using (RegistryKey key = Registry.CurrentUser.OpenSubKey(@"Control Panel\Cursors", true)) {
                if (key != null) {
                    if (toy == "default") {
                        string winCur = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows), "Cursors");
                        key.SetValue("Arrow", Path.Combine(winCur, "aero_arrow.cur"));
                        key.SetValue("Hand",  Path.Combine(winCur, "aero_link.cur"));
                    } else {
                        string fname = "dot-arrow.cur";
                        if (toy == "laser") fname = "toy-laser.cur";
                        else if (toy == "fish") fname = "toy-fish.cur";
                        else if (toy == "yarn") fname = "toy-yarn.cur";
                        string curPath = Path.Combine(installDataDir, fname);
                        if (!File.Exists(curPath)) curPath = Path.Combine(assetDir, fname);
                        if (File.Exists(curPath)) {
                            key.SetValue("Arrow", curPath);
                            key.SetValue("Hand",  curPath);
                        }
                    }
                }
            }
            SystemParametersInfo(0x0057, 0, IntPtr.Zero, 0x02);
        } catch {}
        UpdateToyChecks();
    }

    private void ToggleFocusMode() {
        focusMode = !focusMode;
        if (miFocus != null) miFocus.Checked = focusMode;
        if (focusMode) {
            ApplyToyCursor("default", false);
            state = CatState.GoSleepCorner;
            animFrame = 0.0f;
        } else {
            ApplyToyCursor(currentToy, false);
            state = CatState.Sit;
            idleSec = 0.0f;
            idleActionTimer = 10.0f;
            SpawnHearts(2);
        }
    }

    private void SetCatSize(int sz) {
        displaySize = sz;
        try { File.WriteAllText(sizePrefFile, sz.ToString()); } catch {}
        UpdateSizeChecks();
    }

    private void UpdateSkinChecks() {
        foreach (var kv in skinItems) kv.Value.Checked = (kv.Key == currentSkin);
    }

    private void UpdateSizeChecks() {
        if (miSz48 == null) return;
        miSz48.Checked = (displaySize == 48); miSz64.Checked = (displaySize == 64);
        miSz84.Checked = (displaySize == 84); miSz108.Checked = (displaySize == 108); miSz140.Checked = (displaySize == 140);
    }

    private void UpdateToyChecks() {
        if (miToyDot == null) return;
        miToyDot.Checked = (currentToy == "dot"); miToyLaser.Checked = (currentToy == "laser");
        miToyFish.Checked = (currentToy == "fish"); miToyYarn.Checked = (currentToy == "yarn");
        miToyDefault.Checked = (currentToy == "default");
    }

    private void ToggleVfx() {
        vfxEnabled = !vfxEnabled;
        if (miVfx != null) miVfx.Checked = vfxEnabled;
        if (!vfxEnabled) vfx.Clear();
        lastRow = -1;
        try { File.WriteAllText(vfxPrefFile, vfxEnabled ? "1" : "0"); } catch {}
    }

    private void ToggleAutostart() {
        try {
            if (File.Exists(startupVbsPath)) {
                File.Delete(startupVbsPath);
                miAutostart.Checked = false;
            } else {
                string targetPs1 = Path.Combine(installDataDir, "BlackCatCompanion.ps1");
                string vbs = "Set sh = CreateObject(\"WScript.Shell\")\r\n" +
                             "sh.Run \"powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"\"" + targetPs1 + "\"\"\", 0, False\r\n";
                File.WriteAllText(startupVbsPath, vbs);
                miAutostart.Checked = true;
            }
        } catch {}
    }

    private void BuildTrayMenu() {
        tray = new NotifyIcon();
        tray.Icon = BuildTrayIcon();
        tray.Text = "Pet 3D Chạy Theo Chuột (Alt+Shift+C để tạm dừng)";
        tray.Visible = true;

        ContextMenuStrip menu = new ContextMenuStrip();

        miFocus = new ToolStripMenuItem("Chế độ Tập trung — Ra góc ngủ (Alt+Shift+C)", null, (s, e) => ToggleFocusMode());
        menu.Items.Add(miFocus);
        menu.Items.Add(new ToolStripSeparator());

        ToolStripMenuItem skinMenu = new ToolStripMenuItem("Đổi thú cưng 3D (8 mẫu)");
        string[,] petDefs = {
            {"black",    "Mèo Đen (Mắt vàng)"},
            {"siamese",  "Mèo Xiêm (Mắt xanh băng)"},
            {"orange",   "Mèo Cam Mướp (Mắt mật ong)"},
            {"white",    "Mèo Tam Thể Kem (Mắt hổ phách)"},
            {"gray",     "Mèo Xám Anh (Mắt vàng đồng)"},
            {"shiba",    "Cún Shiba Inu"},
            {"panda",    "Gấu Trúc Panda"},
            {"capybara", "Capybara đội quả quýt"}
        };
        for (int i = 0; i < petDefs.GetLength(0); i++) {
            string id = petDefs[i, 0];
            string label = petDefs[i, 1];
            if (i == 5) skinMenu.DropDownItems.Add(new ToolStripSeparator());
            var item = new ToolStripMenuItem(label, null, (s, e) => LoadSkin(id));
            skinItems[id] = item;
            skinMenu.DropDownItems.Add(item);
        }
        menu.Items.Add(skinMenu);
        UpdateSkinChecks();

        ToolStripMenuItem toyMenu = new ToolStripMenuItem("Đổi đồ chơi con trỏ");
        miToyDot     = new ToolStripMenuItem("Chấm Đen tối giản", null, (s, e) => { focusMode = false; miFocus.Checked = false; ApplyToyCursor("dot", true); });
        miToyLaser   = new ToolStripMenuItem("Chấm Laser Đỏ", null, (s, e) => { focusMode = false; miFocus.Checked = false; ApplyToyCursor("laser", true); });
        miToyFish    = new ToolStripMenuItem("Con Cá Nhỏ", null, (s, e) => { focusMode = false; miFocus.Checked = false; ApplyToyCursor("fish", true); });
        miToyYarn    = new ToolStripMenuItem("Cuộn Len Hồng", null, (s, e) => { focusMode = false; miFocus.Checked = false; ApplyToyCursor("yarn", true); });
        miToyDefault = new ToolStripMenuItem("Mũi tên Windows bình thường", null, (s, e) => ApplyToyCursor("default", true));
        toyMenu.DropDownItems.AddRange(new ToolStripItem[] { miToyDot, miToyLaser, miToyFish, miToyYarn, new ToolStripSeparator(), miToyDefault });
        menu.Items.Add(toyMenu);
        UpdateToyChecks();

        ToolStripMenuItem sizeMenu = new ToolStripMenuItem("Kích thước bé pet");
        miSz48  = new ToolStripMenuItem("Siêu nhỏ (48px)", null, (s, e) => SetCatSize(48));
        miSz64  = new ToolStripMenuItem("Nhỏ (64px)", null, (s, e) => SetCatSize(64));
        miSz84  = new ToolStripMenuItem("Vừa (84px)", null, (s, e) => SetCatSize(84));
        miSz108 = new ToolStripMenuItem("To (108px - Mặc định)", null, (s, e) => SetCatSize(108));
        miSz140 = new ToolStripMenuItem("Khổng lồ (140px)", null, (s, e) => SetCatSize(140));
        sizeMenu.DropDownItems.AddRange(new ToolStripItem[] { miSz48, miSz64, miSz84, miSz108, miSz140 });
        menu.Items.Add(sizeMenu);
        UpdateSizeChecks();

        miVfx = new ToolStripMenuItem("Hiệu ứng tương tác (VFX)", null, (s, e) => ToggleVfx());
        miVfx.Checked = vfxEnabled;
        menu.Items.Add(miVfx);

        miAutostart = new ToolStripMenuItem("Tự khởi động cùng Windows", null, (s, e) => ToggleAutostart());
        miAutostart.Checked = File.Exists(startupVbsPath);
        menu.Items.Add(miAutostart);

        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Tắt Pet 3D (giữ con trỏ hiện tại)", null, (s, e) => { this.Close(); });
        menu.Items.Add("Tắt Pet & Về chuột mặc định Windows", null, (s, e) => {
            try {
                string restoreScript = Path.Combine(assetDir, "restore-default-cursor.ps1");
                if (File.Exists(restoreScript)) {
                    var psi = new ProcessStartInfo("powershell", "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"" + restoreScript + "\"");
                    psi.CreateNoWindow = true; psi.UseShellExecute = false;
                    Process.Start(psi);
                }
            } catch {}
            this.Close();
        });

        tray.ContextMenuStrip = menu;
    }

    private Icon BuildTrayIcon() {
        using (Bitmap bmp = new Bitmap(32, 32, PixelFormat.Format32bppArgb))
        using (Graphics g = Graphics.FromImage(bmp)) {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using (SolidBrush blk = new SolidBrush(Color.FromArgb(20, 20, 26)))
            using (SolidBrush gold = new SolidBrush(Color.FromArgb(245, 192, 40))) {
                g.FillPolygon(blk, new Point[] { new Point(6, 15), new Point(7, 2), new Point(15, 10) });
                g.FillPolygon(blk, new Point[] { new Point(26, 15), new Point(25, 2), new Point(17, 10) });
                g.FillEllipse(blk, 5, 8, 22, 20);
                g.FillEllipse(gold, 9, 14, 5, 5);
                g.FillEllipse(gold, 18, 14, 5, 5);
                g.FillEllipse(blk, 10.5f, 15.5f, 2.5f, 2.5f);
                g.FillEllipse(blk, 19.5f, 15.5f, 2.5f, 2.5f);
            }
            return Icon.FromHandle(bmp.GetHicon());
        }
    }

    protected override CreateParams CreateParams {
        get {
            CreateParams cp = base.CreateParams;
            cp.ExStyle |= 0x80000 | 0x20 | 0x80 | 0x8 | 0x08000000;
            return cp;
        }
    }

    protected override bool ShowWithoutActivation { get { return true; } }

    protected override void OnFormClosed(FormClosedEventArgs e) {
        if (timer != null) timer.Stop();
        if (hiResTimer) { try { timeEndPeriod(1); } catch {} hiResTimer = false; }
        if (mouseHook != IntPtr.Zero) { UnhookWindowsHookEx(mouseHook); mouseHook = IntPtr.Zero; }
        UnregisterHotKey(this.Handle, HOTKEY_ID);
        if (tray != null) { tray.Visible = false; tray.Dispose(); }
        if (frameGfx != null) { frameGfx.Dispose(); frameGfx = null; }
        if (frameBuf != null) { frameBuf.Dispose(); frameBuf = null; }
        if (atlas != null) atlas.Dispose();
        base.OnFormClosed(e);
    }

    private float AngleDiff(float a, float b) { return ((b - a + 540.0f) % 360.0f) - 180.0f; }
    private float SmoothTurn(float current, float target, float factor, float maxDegPerTick) {
        float diff = AngleDiff(current, target);
        float step = diff * factor;
        if (step > maxDegPerTick) step = maxDegPerTick;
        else if (step < -maxDegPerTick) step = -maxDegPerTick;
        return ((current + step) % 360.0f + 360.0f) % 360.0f;
    }

    private void FacePoint(float dx, float dy, bool fast) {
        if (Math.Abs(dx) < 0.01f && Math.Abs(dy) < 0.01f) return;
        float tYaw = (float)(Math.Atan2(dy, -dx) * 180.0 / Math.PI);
        if (tYaw < 0) tYaw += 360.0f;
        float prevYaw = catYaw;
        // Graceful 3D rotational inertia: ~215 deg/sec normal, ~360 deg/sec on click swat!
        catYaw = fast ? SmoothTurn(catYaw, tYaw, 0.28f, 7.5f) : SmoothTurn(catYaw, tYaw, 0.11f, 3.6f);
        float dYaw = AngleDiff(prevYaw, catYaw);
        if (state == CatState.Walk || state == CatState.Roam || state == CatState.GoSleepCorner) {
            targetBankAngle = Math.Max(-4.5f, Math.Min(4.5f, -dYaw * 1.15f));
        }
    }

    private void TriggerBounce(float impulse) {
        squashVel = impulse;
    }

    private void AddVfx(VfxParticle p) {
        if (!vfxEnabled) return;
        if (vfx.Count >= 56) vfx.RemoveAt(0);
        vfx.Add(p);
    }

    private void SpawnClickVfx(float dx, float dy, bool isCombo) {
        if (!vfxEnabled) return;
        float dist = Math.Max(1.0f, (float)Math.Sqrt(dx * dx + dy * dy));
        float ux = dx / dist, uy = dy / dist;
        float maxReach = displaySize * 0.42f + PAD * 0.55f;
        float reach = Math.Min(maxReach, Math.Max(displaySize * 0.24f, dist * 0.72f));
        float ix = ux * reach;
        float iy = uy * reach;
        float dirDeg = (float)(Math.Atan2(uy, ux) * 180.0 / Math.PI);

        // Toy-themed color palette
        Color cMain = Color.FromArgb(255, 224, 96);
        Color cSub  = Color.FromArgb(255, 250, 220);
        int sparkStyle = 0; // 4-point star
        if (currentToy == "laser") {
            cMain = Color.FromArgb(255, 72, 92);
            cSub  = Color.FromArgb(255, 178, 190);
        } else if (currentToy == "fish") {
            cMain = Color.FromArgb(82, 206, 245);
            cSub  = Color.FromArgb(215, 246, 255);
            sparkStyle = 1; // water droplet
        } else if (currentToy == "yarn") {
            cMain = Color.FromArgb(255, 138, 186);
            cSub  = Color.FromArgb(255, 232, 168);
            sparkStyle = 2; // soft yarn puff
        }

        // 1. Expanding impact ripple ring
        AddVfx(new VfxParticle {
            kind = VfxKind.Ripple, x = ix, y = iy,
            life = 0, maxLife = isCombo ? 0.42f : 0.32f,
            size = 5.0f, sizeEnd = isCombo ? 30.0f : 22.0f,
            color = cMain, color2 = cSub
        });

        // 2. Curved luminous paw-swipe arc
        AddVfx(new VfxParticle {
            kind = VfxKind.SwipeArc, x = ix * 0.78f, y = iy * 0.78f,
            life = 0, maxLife = 0.24f,
            size = displaySize * (isCombo ? 0.28f : 0.22f), angle = dirDeg,
            color = cSub, color2 = cMain
        });

        // 3. Burst of themed sparkles / droplets / yarn puffs
        int count = isCombo ? 9 : 5;
        for (int i = 0; i < count; i++) {
            double a = (i * (Math.PI * 2.0 / count)) + rng.NextDouble() * 0.55;
            float spd = (isCombo ? 62.0f : 44.0f) + (float)rng.NextDouble() * 38.0f;
            AddVfx(new VfxParticle {
                kind = VfxKind.Spark, x = ix, y = iy,
                vx = (float)Math.Cos(a) * spd, vy = (float)Math.Sin(a) * spd - 10.0f,
                life = 0, maxLife = (isCombo ? 0.48f : 0.36f) + (float)rng.NextDouble() * 0.14f,
                size = (isCombo ? 6.8f : 5.2f) + (float)rng.NextDouble() * 2.2f,
                angle = (float)(rng.NextDouble() * 90.0),
                color = (i % 2 == 0) ? cMain : cSub,
                color2 = Color.White,
                style = sparkStyle
            });
        }
    }

    private void SpawnDust(int count, float dirX, float dirY, bool landing) {
        if (!vfxEnabled) return;
        float footY = displaySize * 0.22f;
        for (int i = 0; i < count; i++) {
            float spread = (float)(rng.NextDouble() * 24.0 - 12.0);
            float vx = landing ? (float)(rng.NextDouble() * 58.0 - 29.0) : (-dirX * (22.0f + (float)rng.NextDouble() * 20.0f) + spread);
            float vy = landing ? (-10.0f - (float)rng.NextDouble() * 14.0f) : (-dirY * 14.0f - 8.0f - (float)rng.NextDouble() * 10.0f);
            AddVfx(new VfxParticle {
                kind = VfxKind.Dust,
                x = spread * 0.7f - dirX * (landing ? 0.0f : displaySize * 0.18f),
                y = footY + (float)(rng.NextDouble() * 6.0 - 3.0),
                vx = vx, vy = vy,
                life = 0, maxLife = (landing ? 0.44f : 0.36f) + (float)rng.NextDouble() * 0.14f,
                size = landing ? 6.0f : 4.5f, sizeEnd = landing ? 13.0f : 10.0f,
                color = Color.FromArgb(235, 238, 246)
            });
        }
        if (landing) {
            AddVfx(new VfxParticle {
                kind = VfxKind.Ripple, x = 0.0f, y = footY,
                life = 0, maxLife = 0.34f,
                size = 8.0f, sizeEnd = displaySize * 0.34f,
                color = Color.FromArgb(220, 226, 240), color2 = Color.White
            });
        }
    }

    private void SpawnEmote(string sym, Color fill, Color rim) {
        if (!vfxEnabled) return;
        // Replace existing emote of same symbol so it stays clean
        for (int i = vfx.Count - 1; i >= 0; i--) {
            if (vfx[i].kind == VfxKind.Emote) vfx.RemoveAt(i);
        }
        AddVfx(new VfxParticle {
            kind = VfxKind.Emote,
            x = (sym == "♪") ? 14.0f : 0.0f,
            y = -displaySize * 0.42f,
            vx = (sym == "♪") ? 8.0f : 0.0f,
            vy = (sym == "♪") ? -18.0f : -10.0f,
            life = 0, maxLife = 0.92f,
            size = 14.5f,
            color = fill, color2 = rim, text = sym
        });
    }

    private void SpawnSleepZ() {
        if (!vfxEnabled) return;
        bool big = (rng.NextDouble() > 0.45);
        AddVfx(new VfxParticle {
            kind = VfxKind.SleepZ,
            x = displaySize * 0.14f + (float)(rng.NextDouble() * 8.0),
            y = -displaySize * 0.24f,
            vx = 6.0f, vy = -16.0f - (float)(rng.NextDouble() * 6.0),
            life = 0, maxLife = 1.65f,
            size = big ? 12.0f : 9.5f,
            phase = (float)(rng.NextDouble() * Math.PI * 2.0),
            color = Color.FromArgb(132, 148, 208),
            text = big ? "Z" : "z"
        });
    }

    private void SpawnHearts(int count) {
        TriggerBounce(-1.25f);
        for (int i = 0; i < count; i++) {
            hearts.Add(new HeartParticle {
                x = (float)(rng.NextDouble() * 34.0 - 17.0),
                y = (float)(rng.NextDouble() * 8.0),
                vx = (float)(rng.NextDouble() * 14.0 - 7.0),
                vy = -26.0f - (float)(rng.NextDouble() * 14.0),
                life = 0.0f, maxLife = 0.95f + (float)(rng.NextDouble() * 0.35f),
                scale = 0.85f + (float)(rng.NextDouble() * 0.45f),
                phase = (float)(rng.NextDouble() * Math.PI * 2.0)
            });
        }
        if (vfxEnabled && count >= 3) {
            SpawnEmote("♪", Color.FromArgb(255, 118, 162), Color.White);
            for (int i = 0; i < 3; i++) {
                double a = rng.NextDouble() * Math.PI * 2.0;
                AddVfx(new VfxParticle {
                    kind = VfxKind.Spark,
                    x = (float)(rng.NextDouble() * 30.0 - 15.0),
                    y = -displaySize * 0.28f + (float)(rng.NextDouble() * 12.0 - 6.0),
                    vx = (float)Math.Cos(a) * 18.0f, vy = -18.0f - (float)rng.NextDouble() * 12.0f,
                    life = 0, maxLife = 0.55f, size = 4.8f,
                    color = Color.FromArgb(255, 224, 112), color2 = Color.White, style = 0
                });
            }
        }
    }

    private void StartPounce(float dx, float dy, float dist) {
        state = CatState.Pounce;
        idleSec = 0.0f;
        pounceProgress = 0.0f;
        pounceCooldown = 1.4f;
        pounceDirX = dx / Math.Max(1.0f, dist);
        pounceDirY = dy / Math.Max(1.0f, dist);
        SpawnDust(3, pounceDirX, pounceDirY, false);
        if (dist > 180.0f) SpawnEmote("!", Color.FromArgb(255, 196, 48), Color.FromArgb(145, 76, 12));
    }

    private void OnTick(object sender, EventArgs e) {
        float dt = (float)frameWatch.Elapsed.TotalSeconds;
        frameWatch.Restart();
        if (dt < 0.004f) dt = 0.004f;
        if (dt > 0.050f) dt = 0.050f;
        if (pounceCooldown > 0) pounceCooldown = Math.Max(0, pounceCooldown - dt);
        if (petCooldown > 0) petCooldown = Math.Max(0, petCooldown - dt);
        if (dustCooldown > 0) dustCooldown = Math.Max(0, dustCooldown - dt);
        if (sleepZCooldown > 0) sleepZCooldown = Math.Max(0, sleepZCooldown - dt);
        lastClickAge = Math.Min(9.0f, lastClickAge + dt);
        if (lastClickAge > 0.72f) clickCombo = 0;
        fxClock += dt;
        targetBankAngle = 0.0f;

        // Damped spring for cute squash & stretch micro-bounce
        if (Math.Abs(squashVal) > 0.0008f || Math.Abs(squashVel) > 0.008f) {
            squashVel += (-150.0f * squashVal - 14.0f * squashVel) * dt;
            squashVal = Math.Max(-0.095f, Math.Min(0.095f, squashVal + squashVel * dt));
        } else {
            squashVal = 0.0f; squashVel = 0.0f;
        }

        for (int i = hearts.Count - 1; i >= 0; i--) {
            var h = hearts[i];
            h.life += dt;
            h.x += (h.vx + (float)Math.Sin(h.life * 6.0f + h.phase) * 10.0f) * dt;
            h.y += h.vy * dt;
            if (h.life >= h.maxLife) hearts.RemoveAt(i);
        }

        for (int i = vfx.Count - 1; i >= 0; i--) {
            var p = vfx[i];
            p.life += dt;
            if (p.kind == VfxKind.Spark) {
                float drag = (float)Math.Exp(-dt * 4.5f);
                p.vx *= drag; p.vy = p.vy * drag + 28.0f * dt;
                p.x += p.vx * dt; p.y += p.vy * dt;
                p.angle += 140.0f * dt;
            } else if (p.kind == VfxKind.Dust) {
                float drag = (float)Math.Exp(-dt * 5.0f);
                p.vx *= drag; p.vy *= drag;
                p.x += p.vx * dt; p.y += p.vy * dt;
            } else if (p.kind == VfxKind.SleepZ) {
                p.x += (p.vx + (float)Math.Sin(p.life * 3.6f + p.phase) * 9.0f) * dt;
                p.y += p.vy * dt;
            } else if (p.kind == VfxKind.Emote) {
                p.x += p.vx * dt; p.y += p.vy * dt;
                p.vy *= (float)Math.Exp(-dt * 3.5f);
            }
            if (p.life >= p.maxLife) vfx.RemoveAt(i);
        }

        Point target = Cursor.Position;
        float moveDx = target.X - lastCursorPos.X;
        float moveDy = target.Y - lastCursorPos.Y;
        float cursorMoved = (float)Math.Sqrt(moveDx * moveDx + moveDy * moveDy);
        lastCursorPos = target;

        float dx = target.X - catX;
        float dy = target.Y - catY;
        float dist = (float)Math.Sqrt(dx * dx + dy * dy);

        // Petting detection
        if (dist < displaySize * 0.46f && cursorMoved > 2.2f && cursorMoved < 45.0f) {
            petEnergy += cursorMoved;
            if (petEnergy >= 46.0f && petCooldown <= 0.0f) {
                petEnergy = 0.0f; petCooldown = 0.55f;
                SpawnHearts(3);
            }
        } else {
            petEnergy = Math.Max(0.0f, petEnergy - dt * 45.0f);
        }

        // Focus Mode: sleep in bottom-right corner above Taskbar!
        if (focusMode) {
            pendingScrollTicks = 0;
            Rectangle wa = Screen.PrimaryScreen.WorkingArea;
            float sleepX = wa.Right - displaySize * 0.58f;
            float sleepY = wa.Bottom - displaySize * 0.24f;
            float sdx = sleepX - catX, sdy = sleepY - catY;
            float sdist = (float)Math.Sqrt(sdx * sdx + sdy * sdy);
            if (state == CatState.GoSleepCorner) {
                if (sdist <= 8.0f) {
                    catX = sleepX; catY = sleepY; catYaw = 60.0f;
                    state = CatState.CornerSleep; animFrame = 0.0f;
                } else {
                    FacePoint(sdx, sdy, false);
                    float sp = Math.Min(360.0f, Math.Max(140.0f, sdist * 2.8f));
                    float blend = 1.0f - (float)Math.Exp(-dt * 8.5f);
                    velX += ((sdx / sdist) * sp - velX) * blend;
                    velY += ((sdy / sdist) * sp - velY) * blend;
                    catX += velX * dt; catY += velY * dt;
                    float curSp = (float)Math.Sqrt(velX * velX + velY * velY);
                    animFrame = (animFrame + dt * (6.5f + curSp * 0.024f)) % 8.0f;
                }
            } else {
                velX = 0.0f; velY = 0.0f;
                state = CatState.CornerSleep;
                animFrame = (animFrame + dt * 3.2f) % 8.0f;
                if (sleepZCooldown <= 0.0f) { SpawnSleepZ(); sleepZCooldown = 0.92f; }
            }
            bankAngle += (targetBankAngle - bankAngle) * (1.0f - (float)Math.Exp(-dt * 10.0f));
            RenderFromAtlas();
            return;
        }

        // 1. Shake mouse rapidly -> Dizzy tumble!
        if (shakeWindow > 0) {
            shakeWindow -= dt;
            if (shakeWindow <= 0) { shakeReversals = 0; lastShakeDir = 0; }
        }
        if (Math.Abs(moveDx) > 22.0f) {
            int dir = moveDx > 0 ? 1 : -1;
            if (lastShakeDir != 0 && dir != lastShakeDir) {
                shakeReversals++;
                shakeWindow = 0.55f;
                if (shakeReversals >= 4 && state != CatState.Dizzy) {
                    state = CatState.Dizzy;
                    dizzyTimer = 2.1f;
                    animFrame = 0.0f;
                    shakeReversals = 0;
                    lastShakeDir = 0;
                }
            } else if (lastShakeDir == 0) {
                shakeWindow = 0.55f;
            }
            lastShakeDir = dir;
        }

        // 2. Scroll wheel -> Cute somersault Roll!
        if (pendingScrollTicks > 0) {
            pendingScrollTicks = 0;
            if (state != CatState.Dizzy) {
                state = CatState.ScrollRoll;
                rollTimer = 0.65f;
            }
        }

        const float START_WALK_DIST = 42.0f;
        const float STOP_WALK_DIST  = 22.0f;

        // Track active cursor motion around the cat so circling the mouse makes it get up & follow!
        if (dist > STOP_WALK_DIST + 2.0f && cursorMoved > 1.8f) {
            circleChaseEnergy = Math.Min(60.0f, circleChaseEnergy + cursorMoved);
        } else {
            circleChaseEnergy = Math.Max(0.0f, circleChaseEnergy - dt * 55.0f);
        }

        bool leftDown = (GetAsyncKeyState(0x01) & 0x8000) != 0;
        if (leftDown && !wasLeftDown && state != CatState.Dizzy) {
            idleSec = 0.0f;
            idleActionTimer = 10.0f + (float)rng.NextDouble() * 8.0f;
            bool isDouble = (lastClickAge < 0.36f);
            clickCombo = (lastClickAge < 0.68f) ? (clickCombo + 1) : 1;
            lastClickAge = 0.0f;
            bool isSpecial = isDouble || (clickCombo >= 3);
            if (clickCombo >= 3) clickCombo = 0;

            if (state == CatState.Swat) {
                queuedSwat = true;
                SpawnClickVfx(dx, dy, isSpecial);
                if (isSpecial) { TriggerBounce(-1.35f); SpawnHearts(2); }
            } else if (dist <= 95.0f) {
                FacePoint(dx, dy, true);
                TriggerBounce(isSpecial ? 1.45f : 1.05f);
                SpawnClickVfx(dx, dy, isSpecial);
                if (isSpecial) SpawnHearts(2);
                state = CatState.Swat; swatProgress = 0.0f; queuedSwat = false;
            } else if (pounceCooldown <= 0 && state != CatState.Pounce) {
                TriggerBounce(1.20f);
                StartPounce(dx, dy, dist);
            }
        }
        wasLeftDown = leftDown;

        // Right-click near pet -> cute curious head-tilt & '?' emote!
        bool rightDown = (GetAsyncKeyState(0x02) & 0x8000) != 0;
        if (rightDown && !wasRightDown && state != CatState.Dizzy && dist <= 145.0f) {
            FacePoint(dx, dy, false);
            bankAngle = (dx >= 0.0f) ? 8.5f : -8.5f;
            TriggerBounce(0.78f);
            SpawnEmote("?", Color.FromArgb(92, 184, 255), Color.FromArgb(26, 78, 138));
        }
        wasRightDown = rightDown;

        if ((state == CatState.Roam || state == CatState.Stretch || state == CatState.Groom) && (dist > START_WALK_DIST + 16.0f || cursorMoved > 16.0f)) {
            state = dist > START_WALK_DIST ? CatState.Walk : CatState.Sit;
            idleActionTimer = 10.0f + (float)rng.NextDouble() * 8.0f;
        }

        if (state == CatState.Dizzy) {
            dizzyTimer -= dt;
            animFrame = (animFrame + dt * 12.0f) % 8.0f;
            if (dizzyTimer <= 0.0f) { state = CatState.Sit; idleSec = 0.0f; }
        } else if (state == CatState.ScrollRoll) {
            rollTimer -= dt;
            animFrame = (animFrame + dt * 18.0f) % 8.0f;
            if (rollTimer <= 0.0f) { TriggerBounce(-1.15f); state = dist > START_WALK_DIST ? CatState.Walk : CatState.Sit; animFrame = 0.0f; }
        } else if (state == CatState.Swat) {
            swatProgress += dt * 3.3f;
            if (swatProgress >= 1.0f) {
                if (queuedSwat && dist <= 105.0f) {
                    queuedSwat = false; FacePoint(dx, dy, true); TriggerBounce(0.95f); swatProgress = 0.0f;
                } else {
                    queuedSwat = false; state = dist > START_WALK_DIST ? CatState.Walk : CatState.Sit; animFrame = 0.0f;
                }
            }
        } else if (state == CatState.Pounce) {
            FacePoint(pounceDirX, pounceDirY, false);
            pounceProgress += dt * 2.6f;
            float leapSpeed = (float)Math.Sin(Math.Min(1.0f, pounceProgress) * Math.PI) * 460.0f;
            if (dist > STOP_WALK_DIST) {
                velX = pounceDirX * leapSpeed; velY = pounceDirY * leapSpeed;
                catX += velX * dt; catY += velY * dt;
            } else {
                velX *= 0.8f; velY *= 0.8f;
            }
            if (pounceProgress >= 1.0f) { TriggerBounce(-1.45f); SpawnDust(4, pounceDirX, pounceDirY, true); state = dist > STOP_WALK_DIST + 8.0f ? CatState.Walk : CatState.Sit; animFrame = 0.0f; }
        } else if (state == CatState.Stretch) {
            velX = 0.0f; velY = 0.0f;
            actionProgress += dt * 0.65f;
            if (actionProgress >= 1.0f) { state = CatState.Sit; idleSec = 0.0f; idleActionTimer = 10.0f + (float)rng.NextDouble() * 9.0f; }
        } else if (state == CatState.Groom) {
            velX = 0.0f; velY = 0.0f;
            actionProgress += dt * 0.48f;
            if (actionProgress >= 1.0f) { state = CatState.Sit; idleSec = 0.0f; idleActionTimer = 10.0f + (float)rng.NextDouble() * 9.0f; }
        } else if (state == CatState.Roam) {
            float rdx = roamTargetX - catX, rdy = roamTargetY - catY;
            float rdist = (float)Math.Sqrt(rdx * rdx + rdy * rdy);
            if (rdist <= 6.0f) {
                velX = 0.0f; velY = 0.0f;
                state = CatState.Sit; idleSec = 0.0f; idleActionTimer = 11.0f + (float)rng.NextDouble() * 9.0f; animFrame = 0.0f;
            } else {
                FacePoint(rdx, rdy, false);
                float rspeed = Math.Min(155.0f, Math.Max(70.0f, rdist * 1.9f));
                float blend = 1.0f - (float)Math.Exp(-dt * 7.5f);
                velX += ((rdx / rdist) * rspeed - velX) * blend;
                velY += ((rdy / rdist) * rspeed - velY) * blend;
                catX += velX * dt; catY += velY * dt;
                float curSp = (float)Math.Sqrt(velX * velX + velY * velY);
                animFrame = (animFrame + dt * (5.5f + curSp * 0.024f)) % 8.0f;
            }
        } else if (state == CatState.Walk) {
            if (dist <= STOP_WALK_DIST && circleChaseEnergy < 18.0f) {
                state = CatState.Sit; idleSec = 0.0f; animFrame = 0.0f;
            } else if (dist > 4.0f) {
                FacePoint(dx, dy, false);
                // Silky damped velocity in px/sec: gentle trot up close, smooth run when far!
                float targetSpeed = Math.Min(360.0f, Math.Max(105.0f, (dist - STOP_WALK_DIST) * 3.1f));
                if (dist <= STOP_WALK_DIST) targetSpeed = 85.0f;
                float blend = 1.0f - (float)Math.Exp(-dt * 8.5f);
                velX += ((dx / dist) * targetSpeed - velX) * blend;
                velY += ((dy / dist) * targetSpeed - velY) * blend;
                catX += velX * dt; catY += velY * dt;
                float curSp = (float)Math.Sqrt(velX * velX + velY * velY);
                animFrame = (animFrame + dt * (6.2f + curSp * 0.023f)) % 8.0f;
                if ((curSp > 195.0f || Math.Abs(bankAngle) > 2.6f) && dustCooldown <= 0.0f) {
                    SpawnDust(1, dx / dist, dy / dist, false);
                    dustCooldown = 0.14f;
                }
            }
        } else {
            // Smoothly damp any leftover velocity when sitting/loafing
            float damp = (float)Math.Exp(-dt * 12.0f);
            velX *= damp; velY *= damp;
            catX += velX * dt; catY += velY * dt;

            bool shouldChase = (dist > START_WALK_DIST) || (dist > STOP_WALK_DIST + 4.0f && circleChaseEnergy >= 20.0f);
            if (shouldChase) {
                if (dist > 220.0f && pounceCooldown <= 0) StartPounce(dx, dy, dist);
                else { state = CatState.Walk; idleSec = 0.0f; idleActionTimer = 10.0f + (float)rng.NextDouble() * 8.0f; }
            } else {
                if (dist > 10.0f) {
                    float tYaw = (float)(Math.Atan2(dy, -dx) * 180.0 / Math.PI);
                    if (tYaw < 0) tYaw += 360.0f;
                    if (Math.Abs(AngleDiff(catYaw, tYaw)) > 10.0f) catYaw = SmoothTurn(catYaw, tYaw, 0.09f, 2.6f);
                }
                if (cursorMoved > 3.0f) { idleSec = 0.0f; if (state == CatState.Loaf) state = CatState.Sit; }
                else { idleSec += dt; idleActionTimer -= dt; }

                if (idleActionTimer <= 0.0f && cursorMoved <= 2.0f) {
                    double roll = rng.NextDouble(); actionProgress = 0.0f;
                    if (roll < 0.35) state = CatState.Stretch;
                    else if (roll < 0.65) state = CatState.Groom;
                    else {
                        double a = rng.NextDouble() * Math.PI * 2.0;
                        float rad = 38.0f + (float)rng.NextDouble() * 34.0f;
                        roamTargetX = target.X + (float)Math.Cos(a) * rad;
                        roamTargetY = target.Y + (float)Math.Sin(a) * rad;
                        state = CatState.Roam; animFrame = 0.0f;
                    }
                } else if (idleSec > 7.0f) {
                    if (state != CatState.Loaf) { state = CatState.Loaf; animFrame = 0.0f; }
                    animFrame = (animFrame + dt * 3.6f) % 8.0f;
                    if (idleSec > 10.5f && sleepZCooldown <= 0.0f) { SpawnSleepZ(); sleepZCooldown = 1.15f; }
                } else {
                    if (state != CatState.Sit) { state = CatState.Sit; animFrame = 0.0f; }
                    animFrame = (animFrame + dt * 6.8f) % 8.0f;
                }
            }
        }

        bankAngle += (targetBankAngle - bankAngle) * (1.0f - (float)Math.Exp(-dt * 10.0f));
        if (Math.Abs(bankAngle) < 0.05f && Math.Abs(targetBankAngle) < 0.05f) bankAngle = 0.0f;

        RenderFromAtlas();
    }

    private void DrawHeart(Graphics g, float cx, float cy, float size, int alpha) {
        if (alpha <= 2) return;
        using (GraphicsPath gp = new GraphicsPath()) {
            float r = size * 0.5f;
            gp.AddBezier(cx, cy + r * 0.9f, cx - r * 1.4f, cy + r * 0.1f, cx - r * 1.1f, cy - r * 1.1f, cx, cy - r * 0.35f);
            gp.AddBezier(cx, cy - r * 0.35f, cx + r * 1.1f, cy - r * 1.1f, cx + r * 1.4f, cy + r * 0.1f, cx, cy + r * 0.9f);
            using (SolidBrush br = new SolidBrush(Color.FromArgb(alpha, 255, 118, 158)))
            using (Pen rim = new Pen(Color.FromArgb(Math.Min(255, alpha), 255, 255, 255), 1.4f)) {
                g.FillPath(br, gp); g.DrawPath(rim, gp);
            }
        }
    }

    private void DrawStar(Graphics g, float cx, float cy, float r) {
        DrawSparkStar(g, cx, cy, r, 0.0f, Color.FromArgb(245, 255, 214, 62), Color.FromArgb(200, 140, 86, 12));
    }

    private void DrawSparkStar(Graphics g, float cx, float cy, float r, float deg, Color fill, Color rim) {
        PointF[] pts = new PointF[8];
        double rad0 = deg * Math.PI / 180.0;
        for (int i = 0; i < 8; i++) {
            float rad = (i % 2 == 0) ? r : r * 0.36f;
            double a = rad0 + i * Math.PI / 4.0;
            pts[i] = new PointF(cx + (float)Math.Cos(a) * rad, cy + (float)Math.Sin(a) * rad);
        }
        using (SolidBrush br = new SolidBrush(fill))
        using (Pen p = new Pen(rim, 1.0f)) {
            g.FillPolygon(br, pts); g.DrawPolygon(p, pts);
        }
    }

    private void DrawVfxLayer(Graphics g, float cx0, float cy0, bool behindPet) {
        foreach (var p in vfx) {
            bool isBehind = (p.kind == VfxKind.Dust || (p.kind == VfxKind.Ripple && p.y > 0.0f));
            if (isBehind != behindPet) continue;
            float t = Math.Min(1.0f, p.life / p.maxLife);
            float easeOut = 1.0f - (1.0f - t) * (1.0f - t);
            float px = cx0 + p.x, py = cy0 + p.y;

            if (p.kind == VfxKind.Dust) {
                int a = (int)(130 * (1.0f - t) * (1.0f - t));
                if (a <= 2) continue;
                float r = p.size + (p.sizeEnd - p.size) * easeOut;
                using (SolidBrush br = new SolidBrush(Color.FromArgb(a, p.color.R, p.color.G, p.color.B))) {
                    g.FillEllipse(br, px - r, py - r, r * 2.0f, r * 2.0f);
                }
            } else if (p.kind == VfxKind.Ripple) {
                int a = (int)(205 * (1.0f - t) * (1.0f - t));
                if (a <= 2) continue;
                float r = p.size + (p.sizeEnd - p.size) * easeOut;
                float w = Math.Max(1.0f, 2.6f * (1.0f - t));
                using (Pen pen = new Pen(Color.FromArgb(a, p.color.R, p.color.G, p.color.B), w)) {
                    g.DrawEllipse(pen, px - r, py - r, r * 2.0f, r * 2.0f);
                }
            } else if (p.kind == VfxKind.SwipeArc) {
                int a = (int)(230 * (1.0f - t));
                if (a <= 2) continue;
                float r = p.size;
                using (Pen pen = new Pen(Color.FromArgb(a, p.color2.R, p.color2.G, p.color2.B), Math.Max(1.2f, 3.8f * (1.0f - t)))) {
                    pen.StartCap = LineCap.Round; pen.EndCap = LineCap.Round;
                    g.DrawArc(pen, px - r, py - r, r * 2.0f, r * 2.0f, p.angle - 48.0f + t * 22.0f, 96.0f * (1.0f - t * 0.35f));
                }
                using (Pen penIn = new Pen(Color.FromArgb(a, p.color.R, p.color.G, p.color.B), Math.Max(0.9f, 1.8f * (1.0f - t)))) {
                    penIn.StartCap = LineCap.Round; penIn.EndCap = LineCap.Round;
                    g.DrawArc(penIn, px - r, py - r, r * 2.0f, r * 2.0f, p.angle - 42.0f + t * 22.0f, 84.0f * (1.0f - t * 0.35f));
                }
            } else if (p.kind == VfxKind.Spark) {
                int a = (int)(245 * (1.0f - t * t));
                if (a <= 2) continue;
                float r = p.size * (1.0f - t * 0.45f);
                if (p.style == 0) {
                    DrawSparkStar(g, px, py, r, p.angle, Color.FromArgb(a, p.color.R, p.color.G, p.color.B), Color.FromArgb(Math.Min(255, a), p.color2.R, p.color2.G, p.color2.B));
                } else if (p.style == 1) {
                    using (SolidBrush br = new SolidBrush(Color.FromArgb(a, p.color.R, p.color.G, p.color.B)))
                    using (Pen pen = new Pen(Color.FromArgb(a, 255, 255, 255), 1.0f)) {
                        g.FillEllipse(br, px - r * 0.65f, py - r * 0.85f, r * 1.3f, r * 1.7f);
                        g.DrawEllipse(pen, px - r * 0.65f, py - r * 0.85f, r * 1.3f, r * 1.7f);
                    }
                } else {
                    using (SolidBrush br = new SolidBrush(Color.FromArgb(a, p.color.R, p.color.G, p.color.B))) {
                        g.FillEllipse(br, px - r * 0.75f, py - r * 0.75f, r * 1.5f, r * 1.5f);
                    }
                }
            } else if (p.kind == VfxKind.Emote) {
                float pop = (t < 0.18f) ? (0.4f + (t / 0.18f) * 0.78f) : (t < 0.30f ? 1.18f - ((t - 0.18f) / 0.12f) * 0.18f : 1.0f);
                int a = (t > 0.68f) ? (int)(245 * (1.0f - (t - 0.68f) / 0.32f)) : 245;
                if (a <= 2) continue;
                float fsz = Math.Max(8.0f, p.size * pop);
                using (Font f = new Font("Segoe UI", fsz, FontStyle.Bold))
                using (SolidBrush shadow = new SolidBrush(Color.FromArgb(Math.Min(255, a), p.color2.R, p.color2.G, p.color2.B)))
                using (SolidBrush fg = new SolidBrush(Color.FromArgb(Math.Min(255, a), p.color.R, p.color.G, p.color.B))) {
                    SizeF ms = g.MeasureString(p.text, f);
                    float tx = px - ms.Width * 0.5f, ty = py - ms.Height * 0.5f;
                    g.DrawString(p.text, f, shadow, tx + 1.2f, ty + 1.2f);
                    g.DrawString(p.text, f, fg, tx, ty);
                }
            } else if (p.kind == VfxKind.SleepZ) {
                int a = (t < 0.2f) ? (int)(210 * (t / 0.2f)) : (int)(210 * (1.0f - (t - 0.2f) / 0.8f));
                if (a <= 2) continue;
                float fsz = p.size * (0.78f + t * 0.42f);
                using (Font f = new Font("Segoe UI", fsz, FontStyle.Bold))
                using (SolidBrush zb = new SolidBrush(Color.FromArgb(Math.Max(0, Math.Min(255, a)), p.color.R, p.color.G, p.color.B))) {
                    g.DrawString(p.text, f, zb, px, py);
                }
            }
        }
    }

    private void RenderFromAtlas() {
        int dir16 = ((int)Math.Round(catYaw / 22.5f)) % 16; if (dir16 < 0) dir16 += 16;
        int dir8  = ((int)Math.Round(catYaw / 45.0f)) % 8;  if (dir8 < 0) dir8 += 8;

        int row = 0, col = 0;
        if (state == CatState.Walk || state == CatState.Roam || state == CatState.GoSleepCorner) {
            row = dir16; col = ((int)animFrame) % 8;
        } else if (state == CatState.Pounce) {
            row = 16 + dir16; col = Math.Min(7, Math.Max(0, (int)(pounceProgress * 8.0f)));
        } else if (state == CatState.Sit) {
            row = 32 + dir16; col = ((int)animFrame) % 8;
        } else if (state == CatState.Loaf || state == CatState.CornerSleep) {
            row = 48 + dir8; col = ((int)animFrame) % 8;
        } else if (state == CatState.Swat) {
            row = 56 + dir16; col = Math.Min(7, Math.Max(0, (int)(swatProgress * 8.0f)));
        } else if (state == CatState.Stretch) {
            row = 72 + dir8; col = Math.Min(7, Math.Max(0, (int)(actionProgress * 8.0f)));
        } else if (state == CatState.Groom) {
            row = 80 + dir8; col = ((int)(actionProgress * 16.0f)) % 8;
        } else if (state == CatState.ScrollRoll) {
            row = 88 + dir8; col = ((int)animFrame) % 8;
        } else { // Dizzy
            row = 96 + dir8; col = ((int)animFrame) % 8;
        }

        int sz = displaySize;
        int winLeft = (int)Math.Round(catX - sz * 0.5f) - PAD;
        int winTop  = (int)Math.Round(catY - sz * 0.62f) - HEADROOM;
        int tiltQ   = (int)Math.Round(bankAngle * 4.0f);
        int squashQ = (int)Math.Round(squashVal * 200.0f);
        bool hasFx  = (hearts.Count > 0) || (vfx.Count > 0) || (state == CatState.Dizzy) || (state == CatState.ScrollRoll);

        // Zero-redraw fast path: if sprite frame & transform didn't change and no FX active, just reposition window!
        if (!hasFx && row == lastRow && col == lastCol && sz == lastSz && tiltQ == lastTiltQ && squashQ == lastSquashQ && IsWindowVisible(this.Handle)) {
            if (winLeft != lastWinLeft || winTop != lastWinTop) {
                SetWindowPos(this.Handle, new IntPtr(-1), winLeft, winTop, 0, 0, 0x0001 | 0x0010);
                lastWinLeft = winLeft; lastWinTop = winTop;
            }
            return;
        }

        int bmpW = sz + PAD * 2, bmpH = sz + HEADROOM + PAD_B;
        if (frameBuf == null || frameBufSize != sz) {
            if (frameGfx != null) frameGfx.Dispose();
            if (frameBuf != null) frameBuf.Dispose();
            frameBuf = new Bitmap(bmpW, bmpH, PixelFormat.Format32bppPArgb);
            frameGfx = Graphics.FromImage(frameBuf);
            frameGfx.InterpolationMode = InterpolationMode.HighQualityBicubic;
            frameGfx.SmoothingMode = SmoothingMode.AntiAlias;
            frameGfx.PixelOffsetMode = PixelOffsetMode.HighQuality;
            frameBufSize = sz;
        }
        Graphics g = frameGfx;
        g.Clear(Color.Transparent);

        float cx0 = PAD + sz * 0.5f;
        float cy0 = HEADROOM + sz * 0.62f;

        // 1. Background VFX (dust puffs & ground landing ripples behind the pet)
        if (vfx.Count > 0) DrawVfxLayer(g, cx0, cy0, true);

        // 2. Subtle ScrollRoll wind swirl around pet
        if (vfxEnabled && state == CatState.ScrollRoll) {
            float sr = sz * 0.34f;
            float sa = (fxClock * 540.0f) % 360.0f;
            using (Pen sw = new Pen(Color.FromArgb(135, 220, 232, 255), 2.2f)) {
                sw.StartCap = LineCap.Round; sw.EndCap = LineCap.Round;
                g.DrawArc(sw, cx0 - sr, HEADROOM + sz * 0.55f - sr, sr * 2.0f, sr * 2.0f, sa, 95.0f);
                g.DrawArc(sw, cx0 - sr, HEADROOM + sz * 0.55f - sr, sr * 2.0f, sr * 2.0f, sa + 180.0f, 80.0f);
            }
        }

        // 3. Apply subtle banking lean into curves & squash-stretch bounce anchored at paws!
        if (tiltQ != 0 || squashQ != 0) {
            var saved = g.Save();
            float pivotX = PAD + sz * 0.5f;
            float pivotY = HEADROOM + sz * 0.86f;
            g.TranslateTransform(pivotX, pivotY);
            if (tiltQ != 0) g.RotateTransform(bankAngle);
            if (squashQ != 0) g.ScaleTransform(1.0f - squashVal, 1.0f + squashVal);
            g.TranslateTransform(-pivotX, -pivotY);
            g.DrawImage(atlas, new Rectangle(PAD, HEADROOM, sz, sz), new Rectangle(col * CELL, row * CELL, CELL, CELL), GraphicsUnit.Pixel);
            g.Restore(saved);
        } else {
            g.DrawImage(atlas, new Rectangle(PAD, HEADROOM, sz, sz), new Rectangle(col * CELL, row * CELL, CELL, CELL), GraphicsUnit.Pixel);
        }

        // 4. Foreground VFX (click sparkles, swipe arcs, ripples, emotes, Zzz)
        if (vfx.Count > 0) DrawVfxLayer(g, cx0, cy0, false);

        // 5. Orbiting golden dizzy stars above head when shaken!
        if (state == CatState.Dizzy) {
            for (int s = 0; s < 3; s++) {
                double a = fxClock * 6.5 + s * (Math.PI * 2.0 / 3.0);
                float sx = PAD + sz * 0.5f + (float)Math.Cos(a) * (sz * 0.24f);
                float sy = HEADROOM + sz * 0.18f + (float)Math.Sin(a) * 7.0f;
                DrawStar(g, sx, sy, 7.5f);
            }
        }

        // 6. Floating pink petting hearts
        foreach (var h in hearts) {
            float t = h.life / h.maxLife;
            int alpha = (int)(245 * (1.0f - t * t));
            DrawHeart(g, PAD + sz * 0.5f + h.x, HEADROOM + sz * 0.22f + h.y, 13.0f * h.scale, Math.Max(0, Math.Min(255, alpha)));
        }

        PushLayeredBitmap(frameBuf, winLeft, winTop);
        lastRow = row; lastCol = col; lastSz = sz; lastTiltQ = tiltQ; lastSquashQ = squashQ;
        lastWinLeft = winLeft; lastWinTop = winTop;
    }

    private void PushLayeredBitmap(Bitmap bitmap, int left, int top) {
        IntPtr screenDc = GetDC(IntPtr.Zero);
        IntPtr memDc = CreateCompatibleDC(screenDc);
        IntPtr hBitmap = IntPtr.Zero, oldBitmap = IntPtr.Zero;
        try {
            hBitmap = bitmap.GetHbitmap(Color.FromArgb(0));
            oldBitmap = SelectObject(memDc, hBitmap);
            SIZE size = new SIZE(bitmap.Width, bitmap.Height);
            POINT pointSource = new POINT(0, 0);
            POINT topPos = new POINT(left, top);
            BLENDFUNCTION blend = new BLENDFUNCTION { BlendOp = 0, BlendFlags = 0, SourceConstantAlpha = 255, AlphaFormat = 1 };
            UpdateLayeredWindow(this.Handle, screenDc, ref topPos, ref size, memDc, ref pointSource, 0, ref blend, 2);
            if (!IsWindowVisible(this.Handle)) {
                ShowWindow(this.Handle, 8);
                SetWindowPos(this.Handle, new IntPtr(-1), left, top, bitmap.Width, bitmap.Height, 0x0010 | 0x0040);
            }
        } finally {
            ReleaseDC(IntPtr.Zero, screenDc);
            if (hBitmap != IntPtr.Zero) { SelectObject(memDc, oldBitmap); DeleteObject(hBitmap); }
            DeleteDC(memDc);
        }
    }
}
"@

[Cat3DCompanionPro]::EnableCrispDpi()
$form = New-Object Cat3DCompanionPro($assetDir, $installDataDir)
[System.Windows.Forms.Application]::Run($form)
