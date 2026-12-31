using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

internal static class PawPalLauncher {
    private const string PayloadResource = "PawPal3D.payload.zip";
    private const string StampResource = "PawPal3D.payload.stamp";

    [STAThread]
    private static int Main(string[] args) {
        try {
            string mode = "companion";
            bool extractOnly = false;
            foreach (string raw in args) {
                string arg = (raw ?? string.Empty).Trim().ToLowerInvariant();
                if (arg == "--manager") mode = "manager";
                else if (arg == "--restore") mode = "restore";
                else if (arg == "--extract-only") extractOnly = true;
            }

            string runtimeDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "PawPal3D",
                "runtime"
            );
            EnsureExtracted(runtimeDir);

            if (extractOnly) {
                return 0;
            }

            string scriptName = mode == "manager"
                ? "Quan-Ly-Con-Tro-Meo.ps1"
                : mode == "restore"
                    ? "restore-default-cursor.ps1"
                    : "BlackCatCompanion.ps1";

            string scriptPath = Path.Combine(runtimeDir, "data", scriptName);
            if (!File.Exists(scriptPath)) {
                MessageBox.Show(
                    "Không tìm thấy tệp khởi chạy: " + scriptPath,
                    "PawPal 3D",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return 1;
            }

            var psi = new ProcessStartInfo {
                FileName = "powershell.exe",
                Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"" + scriptPath + "\"",
                WorkingDirectory = runtimeDir,
                UseShellExecute = false,
                CreateNoWindow = true,
            };
            Process.Start(psi);
            return 0;
        } catch (Exception ex) {
            MessageBox.Show(
                "Không thể khởi chạy PawPal 3D:\n" + ex.Message,
                "PawPal 3D",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
            return 1;
        }
    }

    private static void EnsureExtracted(string runtimeDir) {
        Assembly asm = Assembly.GetExecutingAssembly();
        string expectedStamp = ReadResourceString(asm, StampResource).Trim();
        string stampFile = Path.Combine(runtimeDir, "version.stamp");
        string companionFile = Path.Combine(runtimeDir, "data", "BlackCatCompanion.ps1");

        if (File.Exists(stampFile) && File.Exists(companionFile)) {
            string existing = File.ReadAllText(stampFile, Encoding.UTF8).Trim();
            if (!string.IsNullOrEmpty(expectedStamp) && existing == expectedStamp) {
                return;
            }
        }

        string tempDir = runtimeDir + ".tmp." + Process.GetCurrentProcess().Id;
        if (Directory.Exists(tempDir)) {
            Directory.Delete(tempDir, true);
        }
        Directory.CreateDirectory(tempDir);

        using (Stream resStream = asm.GetManifestResourceStream(PayloadResource)) {
            if (resStream == null) {
                throw new InvalidOperationException("Thiếu dữ liệu nhúng PawPal 3D.");
            }
            using (var archive = new ZipArchive(resStream, ZipArchiveMode.Read)) {
                archive.ExtractToDirectory(tempDir);
            }
        }

        File.WriteAllText(Path.Combine(tempDir, "version.stamp"), expectedStamp, Encoding.UTF8);

        if (Directory.Exists(runtimeDir)) {
            try {
                Directory.Delete(runtimeDir, true);
            } catch {
                // If an old companion process is locking files, copy updated files in place
                CopyTreeOverwrite(tempDir, runtimeDir);
                Directory.Delete(tempDir, true);
                return;
            }
        }
        Directory.CreateDirectory(Path.GetDirectoryName(runtimeDir));
        Directory.Move(tempDir, runtimeDir);
    }

    private static void CopyTreeOverwrite(string srcDir, string dstDir) {
        Directory.CreateDirectory(dstDir);
        foreach (string file in Directory.GetFiles(srcDir)) {
            string target = Path.Combine(dstDir, Path.GetFileName(file));
            try { File.Copy(file, target, true); } catch { }
        }
        foreach (string dir in Directory.GetDirectories(srcDir)) {
            CopyTreeOverwrite(dir, Path.Combine(dstDir, Path.GetFileName(dir)));
        }
    }

    private static string ReadResourceString(Assembly asm, string name) {
        using (Stream s = asm.GetManifestResourceStream(name)) {
            if (s == null) return string.Empty;
            using (var reader = new StreamReader(s, Encoding.UTF8)) {
                return reader.ReadToEnd();
            }
        }
    }
}
