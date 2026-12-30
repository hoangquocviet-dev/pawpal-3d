import os
import struct
from PIL import Image, ImageDraw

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

def main():
    # Sleek tiny black dot cursor (just like the viral Threads video!) with subtle white halo
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2
    d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(255, 255, 255, 230))
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(24, 24, 30, 255))

    sizes = (32, 48, 64)
    entries, blobs = [], []
    for sz in sizes:
        r = img.resize((sz, sz), Image.Resampling.LANCZOS)
        dib = image_to_cur_dib(r)
        entries.append((sz, sz, sz // 2, sz // 2, len(dib)))
        blobs.append(dib)
    header = struct.pack("<HHH", 0, 2, len(sizes))
    offset = 6 + 16 * len(sizes)
    dir_b = bytearray()
    for w, h, hx, hy, length in entries:
        dir_b.extend(struct.pack("<BBBBHHII", w, h, 0, 0, hx, hy, length, offset))
        offset += length
    out = os.path.join(OUT_DIR, "dot-arrow.cur")
    with open(out, "wb") as f:
        f.write(header + bytes(dir_b) + b"".join(blobs))
    print("Generated", out)

if __name__ == "__main__":
    main()
