import math
import os
import struct
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def image_to_cur_dib(img_rgba):
    w, h = img_rgba.size
    pixels = img_rgba.load()
    xor_bytes = bytearray()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a == 0:
                r = g = b = 0
            xor_bytes.extend((b, g, r, a))
    row_bytes = ((w + 31) // 32) * 4
    and_bytes = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray(row_bytes)
        for x in range(w):
            _, _, _, a = pixels[x, y]
            if a < 16:
                row[x // 8] |= (0x80 >> (x % 8))
        and_bytes.extend(row)
    bih = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(xor_bytes) + len(and_bytes), 0, 0, 0, 0)
    return bih + bytes(xor_bytes) + bytes(and_bytes)


def save_cur(img, hs_norm, out_path, sizes=(32, 48, 64)):
    entries, blobs = [], []
    for sz in sizes:
        r = img.resize((sz, sz), Image.Resampling.LANCZOS)
        hx = max(0, min(sz - 1, int(round(hs_norm[0] * sz))))
        hy = max(0, min(sz - 1, int(round(hs_norm[1] * sz))))
        dib = image_to_cur_dib(r)
        entries.append((sz, sz, hx, hy, len(dib)))
        blobs.append(dib)
    header = struct.pack("<HHH", 0, 2, len(sizes))
    offset = 6 + 16 * len(sizes)
    dir_b = bytearray()
    for w, h, hx, hy, length in entries:
        dir_b.extend(struct.pack("<BBBBHHII", w if w < 256 else 0, h if h < 256 else 0, 0, 0, hx, hy, length, offset))
        offset += length
    with open(out_path, "wb") as f:
        f.write(header + bytes(dir_b) + b"".join(blobs))


def add_outline(img, radius=10, color=(48, 38, 46, 255)):
    alpha = img.split()[3]
    exp = alpha.filter(ImageFilter.MaxFilter(radius * 2 + 1)).filter(ImageFilter.GaussianBlur(1.0))
    lut = [0 if i < 60 else (255 if i > 180 else int((i - 60) * 255 / 120)) for i in range(256)]
    exp = exp.point(lut)
    layer = Image.new("RGBA", img.size, (color[0], color[1], color[2], 0))
    layer.putalpha(exp)
    return Image.alpha_composite(layer, img)


def make_laser(S=256):
    # Glowing red laser pointer dot!
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = S // 2, S // 2
    gd.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(255, 36, 56, 175))
    glow = glow.filter(ImageFilter.GaussianBlur(18))

    core = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core)
    cd.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(255, 42, 62, 255))
    cd.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(255, 228, 232, 255))
    return Image.alpha_composite(glow, core), (0.5, 0.5)


def make_fish(S=256):
    # Cute little pastel blue fish angled toward top-left!
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx, cy = S // 2, S // 2
    # Tail fin on right
    d.polygon([(cx + 38, cy), (cx + 96, cy - 42), (cx + 88, cy), (cx + 96, cy + 42)], fill=(120, 198, 245, 255))
    # Fish body oval
    d.ellipse([cx - 78, cy - 46, cx + 56, cy + 46], fill=(142, 212, 252, 255))
    # Soft white belly highlight
    d.ellipse([cx - 56, cy + 4, cx + 36, cy + 38], fill=(224, 244, 255, 255))
    # Top fin
    d.polygon([(cx - 18, cy - 42), (cx + 12, cy - 66), (cx + 28, cy - 38)], fill=(102, 182, 238, 255))
    # Cute eye & gill
    d.ellipse([cx - 54, cy - 18, cx - 32, cy + 4], fill=(38, 34, 48, 255))
    d.ellipse([cx - 48, cy - 14, cx - 40, cy - 6], fill=(255, 255, 255, 255))
    d.arc([cx - 24, cy - 18, cx - 4, cy + 18], start=110, end=250, fill=(78, 152, 210, 255), width=6)

    outlined = add_outline(base, radius=10, color=(46, 56, 74, 255))
    rot = outlined.rotate(-36, resample=Image.Resampling.BICUBIC, expand=False)
    return rot, (0.24, 0.24)


def make_yarn(S=256):
    # Cute pastel pink yarn ball with crisscross yarn threads & trailing string!
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx, cy = S // 2 - 8, S // 2 - 8
    r = 68
    # Trailing yarn tail
    d.arc([cx + 18, cy + 28, cx + 106, cy + 106], start=10, end=165, fill=(236, 118, 158, 255), width=12)
    # Main pink yarn sphere
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 162, 192, 255))
    # Yarn texture arcs
    for off in (-28, 0, 28):
        d.arc([cx - r + off, cy - r, cx + r + off, cy + r], start=210, end=340, fill=(224, 102, 144, 255), width=8)
        d.arc([cx - r, cy - r + off, cx + r, cy + r + off], start=20, end=155, fill=(255, 206, 222, 255), width=7)

    outlined = add_outline(base, radius=9, color=(74, 46, 58, 255))
    return outlined, (0.46, 0.46)


def main():
    for fname, (img, hs) in [
        ("toy-laser.cur", make_laser()),
        ("toy-fish.cur", make_fish()),
        ("toy-yarn.cur", make_yarn()),
    ]:
        out = os.path.join(OUT_DIR, fname)
        save_cur(img, hs, out)
        print("Generated", out)


if __name__ == "__main__":
    main()
