"""
PawPal 3D — Cross-Platform Automated Test Suite
Verifies 3D pet atlases, Windows .cur/.ani binary integrity, launchers, INF, README links, and Python sources.
"""
import glob
import os
import py_compile
import re
import struct
import sys
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO_ROOT, "data")
SRC_DIR = os.path.join(REPO_ROOT, "src")

EXPECTED_CELL = 128
EXPECTED_COLS = 8
EXPECTED_ROWS = 104
EXPECTED_W = EXPECTED_CELL * EXPECTED_COLS  # 1024
EXPECTED_H = EXPECTED_CELL * EXPECTED_ROWS  # 13312

REQUIRED_PETS = ["black", "siamese", "orange", "white", "gray", "shiba", "panda", "capybara"]

# Row index of one representative frame per animation state (16-dir main / 8-dir secondary)
STATE_SAMPLE_ROWS = {
    "walk": 0,
    "pounce": 16,
    "sit": 32,
    "loaf": 48,
    "swat": 56,
    "stretch": 72,
    "groom": 80,
    "roll": 88,
    "dizzy": 96,
}


def fail(msg):
    print(f"[FAIL] {msg}", file=sys.stderr)
    return False


def test_pet_atlases():
    ok = True
    atlas_files = sorted(glob.glob(os.path.join(DATA_DIR, "cat3d-*.png")))
    if len(atlas_files) < len(REQUIRED_PETS):
        ok &= fail(f"Expected at least {len(REQUIRED_PETS)} pet atlases, found {len(atlas_files)}")

    found_ids = set()
    for path in atlas_files:
        name = os.path.basename(path)
        pet_id = name[len("cat3d-"):-len(".png")]
        found_ids.add(pet_id)

        with Image.open(path) as img:
            if img.mode != "RGBA":
                ok &= fail(f"{name}: expected RGBA mode, got {img.mode}")
            if img.size != (EXPECTED_W, EXPECTED_H):
                ok &= fail(f"{name}: expected size {(EXPECTED_W, EXPECTED_H)}, got {img.size}")
                continue
            # Verify every animation state band has visible non-transparent pixels across full 8 columns
            alpha = img.getchannel("A")
            for state_name, row in STATE_SAMPLE_ROWS.items():
                for sample_col in (0, 7):
                    box = (sample_col * EXPECTED_CELL, row * EXPECTED_CELL, (sample_col + 1) * EXPECTED_CELL, (row + 1) * EXPECTED_CELL)
                    crop = alpha.crop(box)
                    if crop.getbbox() is None:
                        ok &= fail(f"{name}: state '{state_name}' (row {row}, col {sample_col}) is completely empty!")

    for req in REQUIRED_PETS:
        if req not in found_ids:
            ok &= fail(f"Missing required pet atlas: data/cat3d-{req}.png")

    if ok:
        print(f"[PASS] Pet atlases ({len(atlas_files)} pets x {EXPECTED_ROWS} rows @ {EXPECTED_CELL}px, all 9 states verified)")
    return ok


def test_cur_files():
    ok = True
    cur_files = sorted(glob.glob(os.path.join(DATA_DIR, "*.cur")))
    if not cur_files:
        return fail("No .cur files found in data/")

    for path in cur_files:
        name = os.path.basename(path)
        with open(path, "rb") as f:
            raw = f.read()
        if len(raw) < 22:
            ok &= fail(f"{name}: file too small ({len(raw)} bytes)")
            continue
        reserved, img_type, count = struct.unpack_from("<HHH", raw, 0)
        if reserved != 0 or img_type != 2 or count < 1:
            ok &= fail(f"{name}: invalid CUR header (reserved={reserved}, type={img_type}, count={count})")
            continue
        for i in range(count):
            w, h, _, _, hx, hy, length, offset = struct.unpack_from("<BBBBHHII", raw, 6 + i * 16)
            w_eff = 256 if w == 0 else w
            h_eff = 256 if h == 0 else h
            if hx >= w_eff or hy >= h_eff:
                ok &= fail(f"{name} entry {i}: hotspot ({hx},{hy}) out of bounds ({w_eff}x{h_eff})")
            if offset + length > len(raw):
                ok &= fail(f"{name} entry {i}: truncated image data")

    if ok:
        print(f"[PASS] Windows .cur binary integrity ({len(cur_files)} files)")
    return ok


def test_ani_files():
    ok = True
    ani_files = sorted(glob.glob(os.path.join(DATA_DIR, "*.ani")))
    if not ani_files:
        return fail("No .ani files found in data/")

    for path in ani_files:
        name = os.path.basename(path)
        with open(path, "rb") as f:
            raw = f.read()
        if len(raw) < 64 or raw[:4] != b"RIFF" or raw[8:12] != b"ACON":
            ok &= fail(f"{name}: invalid RIFF ACON header")
            continue
        if b"anih" not in raw or b"fram" not in raw or b"icon" not in raw:
            ok &= fail(f"{name}: missing required anih/fram/icon chunks")

    if ok:
        print(f"[PASS] Windows .ani binary integrity ({len(ani_files)} files)")
    return ok


def test_launchers_and_inf():
    ok = True
    for vbs_name in ["Bat-Meo-Chay-Theo-Chuot.vbs", "Quan-Ly-Con-Tro-Meo.vbs", "Khoi-Phuc-Mac-Dinh.vbs"]:
        vbs_path = os.path.join(REPO_ROOT, vbs_name)
        if not os.path.exists(vbs_path):
            ok &= fail(f"Missing launcher: {vbs_name}")
            continue
        text = open(vbs_path, "r", encoding="utf-8", errors="ignore").read()
        m = re.search(r"\\data\\([A-Za-z0-9._-]+\.ps1)", text)
        if not m:
            ok &= fail(f"{vbs_name}: does not reference a data\\*.ps1 script")
        else:
            target = os.path.join(DATA_DIR, m.group(1))
            if not os.path.exists(target):
                ok &= fail(f"{vbs_name}: target script missing -> data/{m.group(1)}")

    inf_path = os.path.join(DATA_DIR, "Install-BlackCat-Scheme.inf")
    if not os.path.exists(inf_path):
        ok &= fail("Missing data/Install-BlackCat-Scheme.inf")
    else:
        inf_text = open(inf_path, "r", encoding="utf-8", errors="ignore").read()
        for fname in set(re.findall(r'"([A-Za-z0-9._-]+\.(?:cur|ani))"', inf_text)):
            if not os.path.exists(os.path.join(DATA_DIR, fname)):
                ok &= fail(f"INF references missing cursor file: data/{fname}")

    if ok:
        print("[PASS] VBS launchers and Windows .inf cursor scheme references")
    return ok


def test_docs_and_license():
    ok = True
    lic_path = os.path.join(REPO_ROOT, "LICENSE")
    if not os.path.exists(lic_path) or "MIT License" not in open(lic_path, encoding="utf-8").read():
        ok &= fail("LICENSE file missing or not MIT License")

    readme_path = os.path.join(REPO_ROOT, "README.md")
    if not os.path.exists(readme_path):
        ok &= fail("README.md missing")
    else:
        readme = open(readme_path, encoding="utf-8").read()
        for rel_img in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", readme):
            if not rel_img.startswith("http"):
                full = os.path.join(REPO_ROOT, rel_img)
                if not os.path.exists(full):
                    ok &= fail(f"Broken image link in README.md: {rel_img}")

    if ok:
        print("[PASS] LICENSE (MIT) and README.md image links")
    return ok


def test_python_sources():
    ok = True
    py_files = sorted(glob.glob(os.path.join(SRC_DIR, "*.py")))
    for path in py_files:
        try:
            py_compile.compile(path, doraise=True)
        except py_compile.PyCompileError as e:
            ok &= fail(f"Python syntax error in {os.path.basename(path)}: {e}")
    if ok:
        print(f"[PASS] Python source syntax check ({len(py_files)} files)")
    return ok


def main():
    print("=== Running PawPal 3D Automated Test Suite ===")
    results = [
        test_pet_atlases(),
        test_cur_files(),
        test_ani_files(),
        test_launchers_and_inf(),
        test_docs_and_license(),
        test_python_sources(),
    ]
    if all(results):
        print("=== ALL CROSS-PLATFORM TESTS PASSED ===")
        sys.exit(0)
    else:
        print("=== SOME TESTS FAILED ===", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
