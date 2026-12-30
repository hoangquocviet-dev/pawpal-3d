import math
import os
import struct
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Color palette - Kawaii Cream/White Cat with Soft Pastel Pink & Warm Brown Outline
OUTLINE = (74, 48, 38, 255)        # #4A3026 - warm dark chocolate brown (pops on light & dark)
FUR = (255, 252, 247, 255)         # #FFFCF7 - creamy white fur
FUR_SHADOW = (242, 229, 217, 255)  # #F2E5D9 - soft warm shadow
PINK_INNER = (255, 178, 196, 255)  # #FFB2C4 - soft pastel pink
PINK_PAD = (255, 152, 178, 255)    # #FF98B2 - toe bean pink
PINK_DARK = (232, 114, 146, 255)   # #E87292 - accent pink
BLUSH = (255, 168, 190, 175)       # soft translucent rosy cheeks
EYE = (58, 36, 28, 255)            # #3A241C - deep warm dark eyes
WHITE = (255, 255, 255, 255)
MARKING = (243, 198, 160, 255)     # #F3C6A0 - cute peach/caramel kitten forehead stripes
GOLD = (255, 214, 112, 255)        # #FFD670 - little bell/accent


def cubic_bezier(p0, p1, p2, p3, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def quad_bezier(p0, p1, p2, steps=30):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
        y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def add_outline(img, radius=14, color=OUTLINE):
    """Add a smooth crisp outline around an RGBA image's alpha silhouette."""
    alpha = img.split()[3]
    # Expand alpha smoothly via MaxFilter
    size = radius * 2 + 1
    expanded = alpha.filter(ImageFilter.MaxFilter(size))
    # Slight smooth for crisp anti-aliased edge
    expanded = expanded.filter(ImageFilter.GaussianBlur(1.2))
    # Tighten alpha curve so edge is crisp yet anti-aliased
    lut = [0 if i < 60 else (255 if i > 180 else int((i - 60) * 255 / 120)) for i in range(256)]
    expanded = expanded.point(lut)

    outline_layer = Image.new("RGBA", img.size, (color[0], color[1], color[2], 0))
    outline_layer.putalpha(expanded)
    return Image.alpha_composite(outline_layer, img)


def draw_cat_arrow(S=512):
    """
    Cute chubby white cat head cursor.
    Left ear tip points cleanly to the top-left corner as the click pointer!
    """
    # Draw upright on a centered canvas, then rotate slightly so left ear points to top-left
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    cx, cy = S * 0.52, S * 0.58

    # 1. Left Ear (slightly elongated & pointy-cute to serve as pointer tip!)
    left_ear = (
        quad_bezier((cx - 128, cy - 35), (cx - 148, cy - 175), (cx - 118, cy - 210))
        + quad_bezier((cx - 118, cy - 210), (cx - 95, cy - 222), (cx - 72, cy - 190))
        + quad_bezier((cx - 72, cy - 190), (cx - 42, cy - 150), (cx - 25, cy - 105))
    )
    d.polygon(left_ear, fill=FUR)

    # 2. Right Ear
    right_ear = (
        quad_bezier((cx + 25, cy - 105), (cx + 55, cy - 165), (cx + 95, cy - 192))
        + quad_bezier((cx + 95, cy - 192), (cx + 120, cy - 202), (cx + 128, cy - 172))
        + quad_bezier((cx + 128, cy - 172), (cx + 145, cy - 110), (cx + 128, cy - 35))
    )
    d.polygon(right_ear, fill=FUR)

    # 3. Chubby rounded cat head (wider at cheeks, soft dome on top)
    head_pts = (
        cubic_bezier((cx - 148, cy + 10), (cx - 152, cy - 95), (cx - 80, cy - 125), (cx, cy - 125))
        + cubic_bezier((cx, cy - 125), (cx + 80, cy - 125), (cx + 152, cy - 95), (cx + 148, cy + 10))
        + cubic_bezier((cx + 148, cy + 10), (cx + 150, cy + 108), (cx + 82, cy + 132), (cx, cy + 132))
        + cubic_bezier((cx, cy + 132), (cx - 82, cy + 132), (cx - 150, cy + 108), (cx - 148, cy + 10))
    )
    d.polygon(head_pts, fill=FUR)

    # Soft warm shadow along bottom-right cheek (clipped to head)
    shadow_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_layer)
    sd.ellipse([cx - 135, cy + 55, cx + 165, cy + 155], fill=FUR_SHADOW)
    mask = base.split()[3]
    shadow_clipped = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow_clipped.paste(shadow_layer, (0, 0), mask)
    base = Image.alpha_composite(base, shadow_clipped)
    d = ImageDraw.Draw(base)

    # Inner pink ears
    left_inner = (
        quad_bezier((cx - 108, cy - 68), (cx - 122, cy - 152), (cx - 104, cy - 178))
        + quad_bezier((cx - 104, cy - 178), (cx - 90, cy - 184), (cx - 76, cy - 160))
        + quad_bezier((cx - 76, cy - 160), (cx - 56, cy - 128), (cx - 52, cy - 92))
    )
    d.polygon(left_inner, fill=PINK_INNER)

    right_inner = (
        quad_bezier((cx + 52, cy - 92), (cx + 72, cy - 138), (cx + 96, cy - 158))
        + quad_bezier((cx + 96, cy - 158), (cx + 110, cy - 162), (cx + 112, cy - 142))
        + quad_bezier((cx + 112, cy - 142), (cx + 120, cy - 98), (cx + 106, cy - 68))
    )
    d.polygon(right_inner, fill=PINK_INNER)

    # Cute peach/caramel tabby forehead markings (3 soft stripes)
    d.rounded_rectangle([cx - 10, cy - 122, cx + 10, cy - 72], radius=10, fill=MARKING)
    d.rounded_rectangle([cx - 38, cy - 115, cx - 20, cy - 78], radius=9, fill=MARKING)
    d.rounded_rectangle([cx + 20, cy - 115, cx + 38, cy - 78], radius=9, fill=MARKING)

    # Rosy pastel blush cheeks
    blush_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush_layer)
    bd.ellipse([cx - 118, cy + 28, cx - 60, cy + 62], fill=BLUSH)
    bd.ellipse([cx + 60, cy + 28, cx + 118, cy + 62], fill=BLUSH)
    base = Image.alpha_composite(base, blush_layer)
    d = ImageDraw.Draw(base)

    # Big sparkling kawaii eyes
    for ex in (cx - 58, cx + 58):
        ey = cy + 6
        r_x, r_y = 24, 28
        d.ellipse([ex - r_x, ey - r_y, ex + r_x, ey + r_y], fill=EYE)
        # Main big sparkle
        d.ellipse([ex - 13, ey - 17, ex + 3, ey - 1], fill=WHITE)
        # Tiny secondary sparkle
        d.ellipse([ex + 4, ey + 5, ex + 13, ey + 14], fill=WHITE)

    # Cute tiny pink triangle nose (rounded)
    nose_pts = [(cx - 12, cy + 28), (cx + 12, cy + 28), (cx, cy + 40)]
    d.polygon(nose_pts, fill=PINK_DARK)
    d.ellipse([cx - 12, cy + 25, cx + 12, cy + 34], fill=PINK_DARK)

    # Cute 'w' cat mouth
    w_left = quad_bezier((cx - 28, cy + 48), (cx - 14, cy + 68), (cx, cy + 46))
    w_right = quad_bezier((cx, cy + 46), (cx + 14, cy + 68), (cx + 28, cy + 48))
    d.line(w_left, fill=OUTLINE, width=9, joint="curve")
    d.line(w_right, fill=OUTLINE, width=9, joint="curve")
    # Rounded endcaps for mouth
    for pt in [w_left[0], w_right[-1], (cx, cy + 46)]:
        d.ellipse([pt[0] - 4.5, pt[1] - 4.5, pt[0] + 4.5, pt[1] + 4.5], fill=OUTLINE)

    # Add crisp warm-brown outline around the whole cat
    outlined = add_outline(base, radius=15, color=OUTLINE)

    # Draw delicate cute whiskers cleanly after outline so cheeks stay smooth
    od = ImageDraw.Draw(outlined)
    whiskers = [
        ((cx - 122, cy + 16), (cx - 156, cy + 10)),
        ((cx - 122, cy + 40), (cx - 154, cy + 45)),
        ((cx + 122, cy + 16), (cx + 156, cy + 10)),
        ((cx + 122, cy + 40), (cx + 154, cy + 45)),
    ]
    for p1, p2 in whiskers:
        od.line([p1, p2], fill=OUTLINE, width=8)
        for p in (p1, p2):
            od.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=OUTLINE)

    # Rotate slightly counter-clockwise (16 deg) so left ear points directly toward top-left
    rotated = outlined.rotate(16, resample=Image.Resampling.BICUBIC, expand=False)

    # Crop tight and place neatly near top-left corner so hotspot is at the ear tip!
    bbox = rotated.getbbox()
    cropped = rotated.crop(bbox)
    cw, ch = cropped.size
    scale = min((S * 0.84) / cw, (S * 0.84) / ch)
    nw, nh = int(cw * scale), int(ch * scale)
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # Place close to top-left (padding ~16px on 512 canvas -> ~1-2px on 48px)
    ox, oy = 18, 14
    canvas.paste(resized, (ox, oy), resized)

    # Find exact topmost-leftmost non-transparent pixel around the left ear tip for accurate hotspot!
    # Scan top 25% of image to find the tip of the left ear
    alpha = canvas.split()[3]
    best_score = 1e9
    hx, hy = 40, 20
    for y in range(0, int(S * 0.30)):
        for x in range(0, int(S * 0.45)):
            if alpha.getpixel((x, y)) > 180:
                score = x + y * 1.4
                if score < best_score:
                    best_score = score
                    hx, hy = x, y

    return canvas, (hx / S, hy / S)


def draw_cat_hand(S=512):
    """
    Adorable fluffy white cat paw with pink toe beans for link-select (Hand) cursor!
    Top-left toe bean reaches up-left cleanly to the hotspot.
    """
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    cx, cy = S * 0.52, S * 0.58

    # Paw arm/wrist extending slightly down-right
    d.rounded_rectangle([cx - 75, cy + 50, cx + 75, cy + 175], radius=65, fill=FUR)

    # Main fluffy palm
    d.ellipse([cx - 125, cy - 55, cx + 125, cy + 135], fill=FUR)

    # 4 chubby rounded toes (with left-middle toe slightly taller to act like a pointing finger!)
    toes = [
        (cx - 102, cy - 42, 44, 52),   # far left toe
        (cx - 38, cy - 110, 48, 62),   # pointing toe (tallest!)
        (cx + 38, cy - 92, 46, 56),    # right-mid toe
        (cx + 102, cy - 38, 44, 50),   # far right toe
    ]
    for tx, ty, rx, ry in toes:
        d.ellipse([tx - rx, ty - ry, tx + rx, ty + ry], fill=FUR)

    # Soft warm shadow along bottom-right of paw
    shadow_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_layer)
    sd.ellipse([cx - 60, cy + 65, cx + 145, cy + 200], fill=FUR_SHADOW)
    mask = base.split()[3]
    shadow_clipped = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow_clipped.paste(shadow_layer, (0, 0), mask)
    base = Image.alpha_composite(base, shadow_clipped)
    d = ImageDraw.Draw(base)

    # Main heart/bean pink paw pad in the center
    d.ellipse([cx - 66, cy + 8, cx + 66, cy + 102], fill=PINK_PAD)
    d.ellipse([cx - 42, cy - 16, cx + 42, cy + 64], fill=PINK_PAD)
    # Tiny glossy highlight on main pad
    d.ellipse([cx - 32, cy + 4, cx - 10, cy + 20], fill=(255, 215, 226, 220))

    # Pink toe beans inside each toe
    for tx, ty, rx, ry in toes:
        brx, bry = rx * 0.56, ry * 0.56
        d.ellipse([tx - brx, ty - bry + 4, tx + brx, ty + bry + 4], fill=PINK_PAD)
        # Cute glossy highlight
        d.ellipse([tx - brx * 0.45, ty - bry * 0.35, tx + brx * 0.05, ty + bry * 0.05],
                  fill=(255, 220, 230, 220))

    outlined = add_outline(base, radius=15, color=OUTLINE)

    # Tilt slightly left so the pointing toe reaches toward top-left
    rotated = outlined.rotate(18, resample=Image.Resampling.BICUBIC, expand=False)
    bbox = rotated.getbbox()
    cropped = rotated.crop(bbox)
    cw, ch = cropped.size
    scale = min((S * 0.84) / cw, (S * 0.84) / ch)
    nw, nh = int(cw * scale), int(ch * scale)
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ox, oy = 32, 18
    canvas.paste(resized, (ox, oy), resized)

    # Find exact tip of the pointing toe (topmost pixel)
    alpha = canvas.split()[3]
    hx, hy = S // 3, 24
    found = False
    for y in range(0, int(S * 0.35)):
        xs = [x for x in range(0, S) if alpha.getpixel((x, y)) > 180]
        if xs:
            hx = (min(xs) + max(xs)) // 2
            hy = y
            found = True
            break

    return canvas, (hx / S, hy / S)


def draw_cat_ibeam(S=512):
    """
    Clean pastel pink & warm brown I-beam text cursor with tiny cute cat ears on top!
    Keeps a crisp thin center stem so text selection stays accurate.
    """
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    cx = S // 2
    # Vertical bar
    d.rounded_rectangle([cx - 16, 118, cx + 16, S - 72], radius=14, fill=PINK_PAD)
    # Top & bottom serifs
    d.rounded_rectangle([cx - 72, 108, cx + 72, 140], radius=14, fill=PINK_PAD)
    d.rounded_rectangle([cx - 72, S - 92, cx + 72, S - 60], radius=14, fill=PINK_PAD)

    # Cute mini cat head perched on top serif!
    hcy = 88
    # Mini ears
    d.polygon([(cx - 46, hcy - 10), (cx - 52, hcy - 62), (cx - 12, hcy - 34)], fill=FUR)
    d.polygon([(cx + 46, hcy - 10), (cx + 52, hcy - 62), (cx + 12, hcy - 34)], fill=FUR)
    # Mini head oval
    d.ellipse([cx - 54, hcy - 42, cx + 54, hcy + 34], fill=FUR)
    # Inner pink ears
    d.polygon([(cx - 38, hcy - 18), (cx - 42, hcy - 46), (cx - 20, hcy - 30)], fill=PINK_INNER)
    d.polygon([(cx + 38, hcy - 18), (cx + 42, hcy - 46), (cx + 20, hcy - 30)], fill=PINK_INNER)
    # Cute dot eyes & tiny nose
    d.ellipse([cx - 26, hcy - 10, cx - 12, hcy + 6], fill=EYE)
    d.ellipse([cx + 12, hcy - 10, cx + 26, hcy + 6], fill=EYE)
    d.ellipse([cx - 5, hcy + 4, cx + 5, hcy + 12], fill=PINK_DARK)

    outlined = add_outline(base, radius=13, color=OUTLINE)
    return outlined, (0.5, 0.54)


def draw_cat_wait(S=512):
    """
    Cute sleeping curled-up white kitten with pink yarn/collar for Wait / Busy cursor!
    """
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    cx, cy = S * 0.50, S * 0.56

    # Curled-up fluffy body (soft oval)
    d.ellipse([cx - 165, cy - 85, cx + 165, cy + 135], fill=FUR)

    # Curled tail wrapping around front-bottom
    tail_pts = (
        cubic_bezier((cx + 130, cy + 75), (cx + 80, cy + 150), (cx - 60, cy + 155), (cx - 110, cy + 95))
    )
    d.line(tail_pts, fill=FUR_SHADOW, width=42, joint="curve")
    d.ellipse([cx - 130, cy + 74, cx - 88, cy + 116], fill=FUR_SHADOW)

    # Sleeping cat head tucked gently on the left-center
    hx, hy = cx - 42, cy - 28
    # Ears
    d.polygon([(hx - 82, hy - 18), (hx - 95, hy - 118), (hx - 22, hy - 68)], fill=FUR)
    d.polygon([(hx + 22, hy - 68), (hx + 95, hy - 118), (hx + 82, hy - 18)], fill=FUR)
    # Head
    d.ellipse([hx - 102, hy - 78, hx + 102, hy + 82], fill=FUR)
    # Inner pink ears
    d.polygon([(hx - 68, hy - 28), (hx - 76, hy - 90), (hx - 34, hy - 58)], fill=PINK_INNER)
    d.polygon([(hx + 34, hy - 58), (hx + 76, hy - 90), (hx + 68, hy - 28)], fill=PINK_INNER)

    # Soft peach markings on sleeping back & forehead
    d.ellipse([cx + 45, cy - 68, cx + 125, cy - 12], fill=MARKING)
    d.rounded_rectangle([hx - 8, hy - 76, hx + 8, hy - 42], radius=8, fill=MARKING)

    # Rosy cheeks
    blush_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush_layer)
    bd.ellipse([hx - 82, hy + 18, hx - 38, hy + 44], fill=BLUSH)
    bd.ellipse([hx + 38, hy + 18, hx + 82, hy + 44], fill=BLUSH)
    base = Image.alpha_composite(base, blush_layer)
    d = ImageDraw.Draw(base)

    # Peaceful closed sleeping eyes ('u' arcs)
    left_eye = quad_bezier((hx - 62, hy + 2), (hx - 40, hy + 28), (hx - 18, hy + 2))
    right_eye = quad_bezier((hx + 18, hy + 2), (hx + 40, hy + 28), (hx + 62, hy + 2))
    d.line(left_eye, fill=OUTLINE, width=10, joint="curve")
    d.line(right_eye, fill=OUTLINE, width=10, joint="curve")

    # Tiny happy smile & pink nose
    d.ellipse([hx - 8, hy + 20, hx + 8, hy + 30], fill=PINK_DARK)
    smile = quad_bezier((hx - 16, hy + 36), (hx, hy + 52), (hx + 16, hy + 36))
    d.line(smile, fill=OUTLINE, width=8, joint="curve")

    # Cute floating pastel pink 'Z's in top-right!
    def draw_z(x0, y0, size, width):
        pts = [(x0, y0), (x0 + size, y0), (x0, y0 + size), (x0 + size, y0 + size)]
        d.line(pts, fill=PINK_DARK, width=width, joint="curve")

    draw_z(cx + 85, cy - 165, 42, 12)
    draw_z(cx + 138, cy - 210, 52, 14)

    outlined = add_outline(base, radius=14, color=OUTLINE)
    return outlined, (0.5, 0.5)


def image_to_cur_dib(img_rgba):
    """Convert an RGBA PIL Image to 32-bit BGRA DIB bytes (BITMAPINFOHEADER + XOR + AND mask)."""
    w, h = img_rgba.size
    pixels = img_rgba.load()

    # XOR mask: bottom-up 32-bit BGRA
    xor_bytes = bytearray()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a == 0:
                r = g = b = 0
            xor_bytes.extend((b, g, r, a))

    # AND mask: bottom-up 1-bit, padded to 4-byte boundary per row
    row_bytes = ((w + 31) // 32) * 4
    and_bytes = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray(row_bytes)
        for x in range(w):
            _, _, _, a = pixels[x, y]
            if a < 16:  # transparent bit = 1
                row[x // 8] |= (0x80 >> (x % 8))
        and_bytes.extend(row)

    # BITMAPINFOHEADER (40 bytes)
    bih = struct.pack(
        "<IiiHHIIiiII",
        40,                       # biSize
        w,                        # biWidth
        h * 2,                    # biHeight (XOR + AND)
        1,                        # biPlanes
        32,                       # biBitCount
        0,                        # biCompression (BI_RGB)
        len(xor_bytes) + len(and_bytes),  # biSizeImage
        0, 0, 0, 0                # pels/colors
    )
    return bih + bytes(xor_bytes) + bytes(and_bytes)


def save_cur(img_512, hotspot_norm, out_path, sizes=(32, 48, 64)):
    """Save a multi-resolution Windows .cur file with exact scaled hotspots."""
    entries = []
    blobs = []

    for sz in sizes:
        resized = img_512.resize((sz, sz), Image.Resampling.LANCZOS)
        hx = max(0, min(sz - 1, int(round(hotspot_norm[0] * sz))))
        hy = max(0, min(sz - 1, int(round(hotspot_norm[1] * sz))))
        dib = image_to_cur_dib(resized)
        entries.append((sz, sz, hx, hy, len(dib)))
        blobs.append(dib)

    # Header: reserved=0, type=2 (CUR), count=len(sizes)
    header = struct.pack("<HHH", 0, 2, len(sizes))
    offset = 6 + 16 * len(sizes)
    dir_bytes = bytearray()
    for w, h, hx, hy, length in entries:
        dir_bytes.extend(struct.pack(
            "<BBBBHHII",
            w if w < 256 else 0,
            h if h < 256 else 0,
            0,  # color count
            0,  # reserved
            hx,
            hy,
            length,
            offset,
        ))
        offset += length

    with open(out_path, "wb") as f:
        f.write(header)
        f.write(dir_bytes)
        for blob in blobs:
            f.write(blob)


def build_preview(items, out_path):
    """Create a preview sheet on both light and dark backgrounds with hotspot crosshairs."""
    W, H = 960, 460
    sheet = Image.new("RGBA", (W, H), (248, 245, 250, 255))
    d = ImageDraw.Draw(sheet)

    # Top half: Light background; Bottom half: Dark background
    d.rectangle([0, 0, W, H // 2], fill=(246, 244, 248, 255))
    d.rectangle([0, H // 2, W, H], fill=(32, 34, 42, 255))

    col_w = W // len(items)
    for idx, (label, img_512, hs) in enumerate(items):
        cx = idx * col_w + col_w // 2

        # Zoomed 140x140 preview on light bg
        big = img_512.resize((140, 140), Image.Resampling.LANCZOS)
        bx, by = cx - 70, 32
        sheet.alpha_composite(big, (bx, by))
        # Red dot showing hotspot on light preview
        hx = bx + int(hs[0] * 140)
        hy = by + int(hs[1] * 140)
        d.ellipse([hx - 4, hy - 4, hx + 4, hy + 4], fill=(255, 50, 80, 255), outline=(255, 255, 255, 255))

        # Actual-size 48x48 and 32x32 on dark bg
        p48 = img_512.resize((48, 48), Image.Resampling.LANCZOS)
        p32 = img_512.resize((32, 32), Image.Resampling.LANCZOS)
        sheet.alpha_composite(big, (cx - 70, H // 2 + 24))
        sheet.alpha_composite(p48, (cx - 56, H - 62))
        sheet.alpha_composite(p32, (cx + 18, H - 54))

        d.text((cx - 48, 8), label, fill=(60, 45, 45, 255))

    sheet.save(out_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    designs = [
        ("Arrow (cat-arrow.cur)", "cat-arrow.cur", draw_cat_arrow()),
        ("Hand (cat-hand.cur)", "cat-hand.cur", draw_cat_hand()),
        ("IBeam (cat-ibeam.cur)", "cat-ibeam.cur", draw_cat_ibeam()),
        ("Wait (cat-wait.cur)", "cat-wait.cur", draw_cat_wait()),
    ]

    preview_items = []
    for label, filename, (img, hs) in designs:
        out_path = os.path.join(OUT_DIR, filename)
        save_cur(img, hs, out_path)
        print(f"Generated {out_path} (hotspot={hs[0]:.3f}, {hs[1]:.3f})")
        preview_items.append((label, img, hs))

    preview_path = os.path.join(OUT_DIR, "preview.png")
    build_preview(preview_items, preview_path)
    print(f"Generated preview: {preview_path}")


if __name__ == "__main__":
    main()
