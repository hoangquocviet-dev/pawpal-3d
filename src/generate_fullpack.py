import math
import os
import struct
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Palette: Fluffy Black Cat with Cream-White Sticker Rim, Pink & Amber Gold Accents
FUR_BLACK = (36, 34, 44, 255)
FUR_HIGHLIGHT = (66, 62, 82, 255)
FUR_DARK = (20, 18, 26, 255)
RIM_WHITE = (255, 252, 248, 255)
RIM_OUTER = (52, 46, 62, 255)
PINK_PAD = (255, 150, 182, 255)
PINK_LIGHT = (255, 206, 222, 255)
PINK_DARK = (228, 102, 144, 255)
EYE_GOLD = (255, 212, 74, 255)       # Sparkling amber-gold cat eyes when peeking back!
EYE_PUPIL = (34, 24, 30, 255)
BLUSH = (255, 145, 175, 190)
RED_NO = (242, 92, 118, 255)


def cubic_bezier(p0, p1, p2, p3, steps=36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def quad_bezier(p0, p1, p2, steps=28):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
        y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def add_outline(img, radius=14, color=RIM_WHITE):
    alpha = img.split()[3]
    size = radius * 2 + 1
    expanded = alpha.filter(ImageFilter.MaxFilter(size))
    expanded = expanded.filter(ImageFilter.GaussianBlur(1.2))
    lut = [0 if i < 60 else (255 if i > 180 else int((i - 60) * 255 / 120)) for i in range(256)]
    expanded = expanded.point(lut)
    layer = Image.new("RGBA", img.size, (color[0], color[1], color[2], 0))
    layer.putalpha(expanded)
    return Image.alpha_composite(layer, img)


def add_sticker_rim(img, inner_r=14, outer_r=7):
    with_white = add_outline(img, radius=inner_r, color=RIM_WHITE)
    return add_outline(with_white, radius=outer_r, color=RIM_OUTER)


def draw_thick_curve(draw, pts, width, color):
    draw.line(pts, fill=color, width=width, joint="curve")
    r = width / 2.0
    for p in (pts[0], pts[-1]):
        draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color)


def draw_sparkle(draw, cx, cy, r, color):
    pts = [
        (cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
        (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
        (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
        (cx - r, cy), (cx - r * 0.28, cy - r * 0.28),
    ]
    draw.polygon(pts, fill=color)


def draw_blackcat_arrow_v2(frame_idx, total_frames=20, S=512):
    """
    Upgraded 20-frame Animated Black Cat (Back View):
    - Frames 0..12: Playfully bats up-left with alternating paws (vờn 2 tay!) + swishing tail.
    - Frames 13..18: Cute brief over-the-shoulder glance back revealing sparkling gold eyes!
    - Frame 19: Smooth return to loop.
    """
    phase = frame_idx / float(total_frames)
    ang = phase * 2.0 * math.pi
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    # Peek-back intensity (smooth bell curve around frames 14..17)
    peek = 0.0
    if 13 <= frame_idx <= 18:
        t_peek = (frame_idx - 13) / 5.0
        peek = math.sin(t_peek * math.pi)

    wiggle_x = math.sin(ang * 2.0) * 7.0
    bob_y = math.sin(ang * 4.0) * 4.5

    # Alternating playful paw swatting!
    # Left paw swats strongly toward top-left sparkle
    lpaw_reach = (math.sin(ang * 3.0 - 0.3) + 1.0) * 0.5 * (1.0 - 0.55 * peek)
    lpaw_x = 122 - lpaw_reach * 48
    lpaw_y = 148 - lpaw_reach * 58

    # Right paw alternates upward playfully too!
    rpaw_reach = (math.sin(ang * 3.0 + math.pi - 0.3) + 1.0) * 0.5 * (1.0 - 0.6 * peek)
    rpaw_x = 342 + rpaw_reach * 26
    rpaw_y = 216 - rpaw_reach * 42

    bx = 278 + wiggle_x * 0.5
    by = 348 + bob_y * 0.6
    hx = 232 + wiggle_x + peek * 12.0
    hy = 214 + bob_y

    # 1. Left swatting paw
    draw_thick_curve(d, quad_bezier((bx - 65, by - 55), (hx - 95, hy - 15), (lpaw_x + 14, lpaw_y + 18)), 52, FUR_BLACK)
    d.ellipse([lpaw_x - 28, lpaw_y - 24, lpaw_x + 30, lpaw_y + 28], fill=FUR_BLACK)
    d.ellipse([lpaw_x - 14, lpaw_y - 10, lpaw_x + 6, lpaw_y + 8], fill=PINK_PAD)

    # 2. Right alternating paw
    draw_thick_curve(d, quad_bezier((bx + 62, by - 45), (bx + 96, by - 95), (rpaw_x, rpaw_y)), 44, FUR_BLACK)
    d.ellipse([rpaw_x - 22, rpaw_y - 22, rpaw_x + 22, rpaw_y + 22], fill=FUR_BLACK)
    if rpaw_reach > 0.45:
        d.ellipse([rpaw_x - 8, rpaw_y - 8, rpaw_x + 8, rpaw_y + 6], fill=PINK_PAD)

    # 3. Plump sitting body (back view)
    body_pts = (
        cubic_bezier((bx - 115, by + 25), (bx - 122, by - 80), (bx - 68, by - 122), (bx, by - 120))
        + cubic_bezier((bx, by - 120), (bx + 68, by - 122), (bx + 124, by - 75), (bx + 118, by + 25))
        + cubic_bezier((bx + 118, by + 25), (bx + 115, by + 108), (bx + 58, by + 116), (bx, by + 116))
        + cubic_bezier((bx, by + 116), (bx - 58, by + 116), (bx - 112, by + 108), (bx - 115, by + 25))
    )
    d.polygon(body_pts, fill=FUR_BLACK)
    d.ellipse([bx - 72, by - 76, bx - 10, by - 22], fill=FUR_HIGHLIGHT)
    d.ellipse([bx - 96, by + 78, bx - 38, by + 118], fill=FUR_DARK)
    d.ellipse([bx + 38, by + 78, bx + 96, by + 118], fill=FUR_DARK)

    # 4. Pink collar + tiny gold bell
    draw_thick_curve(d, quad_bezier((hx - 62, hy + 68), (hx + 12, hy + 96), (hx + 80, hy + 68)), 22, PINK_PAD)
    d.polygon([(hx + 8, hy + 82), (hx - 16, hy + 66), (hx - 18, hy + 100)], fill=PINK_DARK)
    d.polygon([(hx + 8, hy + 82), (hx + 32, hy + 66), (hx + 34, hy + 100)], fill=PINK_DARK)
    d.ellipse([hx - 3, hy + 72, hx + 19, hy + 94], fill=EYE_GOLD)

    # 5. Head & twitching ears
    ear_twitch = math.sin(ang * 3.0 + 0.8) * 10.0
    d.polygon([(hx - 82, hy - 18), (hx - 104 - ear_twitch * 0.5, hy - 122 + ear_twitch * 0.4), (hx - 18, hy - 74)], fill=FUR_BLACK)
    d.polygon([(hx + 18, hy - 74), (hx + 98 + ear_twitch * 0.7, hy - 124 - ear_twitch * 0.4), (hx + 84, hy - 18)], fill=FUR_BLACK)
    d.ellipse([hx - 98, hy - 86, hx + 98, hy + 82], fill=FUR_BLACK)

    if peek > 0.35:
        # Adorable over-the-shoulder glance back! Sparkling golden eyes + tiny rosy cheek!
        ex1, ex2 = hx + 8, hx + 60
        ey = hy + 6
        er = int(18 * min(1.0, peek * 1.25))
        for ex in (ex1, ex2):
            d.ellipse([ex - er, ey - er - 2, ex + er, ey + er + 2], fill=EYE_GOLD)
            pr = max(4, int(er * 0.55))
            d.ellipse([ex - pr, ey - pr, ex + pr, ey + pr], fill=EYE_PUPIL)
            # White sparkle dot
            sr = max(3, int(er * 0.32))
            d.ellipse([ex - pr - 2, ey - pr - 2, ex - pr + sr * 2 - 2, ey - pr + sr * 2 - 2], fill=RIM_WHITE)
        # Tiny pink nose & blush
        d.ellipse([hx + 30, ey + 18, hx + 42, ey + 26], fill=PINK_PAD)
        blush_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        bd = ImageDraw.Draw(blush_layer)
        bd.ellipse([hx - 10, ey + 16, hx + 20, ey + 34], fill=BLUSH)
        bd.ellipse([hx + 56, ey + 16, hx + 84, ey + 34], fill=BLUSH)
        base = Image.alpha_composite(base, blush_layer)
        d = ImageDraw.Draw(base)
    else:
        d.ellipse([hx - 62, hy - 68, hx + 18, hy - 18], fill=FUR_HIGHLIGHT)

    # Whiskers peeking past cheeks
    for side in (-1, 1):
        d.line([(hx + side * 86, hy + 12), (hx + side * 122, hy + 4)], fill=FUR_BLACK, width=9)
        d.line([(hx + side * 84, hy + 34), (hx + side * 120, hy + 38)], fill=FUR_BLACK, width=9)

    # 6. Long expressive swishing tail
    tail_sway = math.sin(ang * 2.0) * 70.0
    tail_curl = math.cos(ang * 2.0) * 24.0
    tail_pts = cubic_bezier(
        (bx + 18, by + 82),
        (bx + 125 + tail_sway * 0.25, by + 95),
        (bx + 158 + tail_sway * 0.65, by - 5 + tail_curl),
        (bx + 118 + tail_sway, by - 95 + tail_curl * 0.6),
    )
    draw_thick_curve(d, tail_pts, 40, FUR_BLACK)

    # 7. Playful pink sparkle at top-left pointer hotspot
    tx = 46 + math.sin(ang * 3.0) * 4.0
    ty = 46 + math.cos(ang * 3.0) * 4.0
    sp_r = 25 + lpaw_reach * 9
    draw_sparkle(d, tx, ty, sp_r, PINK_PAD)
    draw_sparkle(d, tx, ty, sp_r * 0.45, RIM_WHITE)

    final = add_sticker_rim(base, inner_r=15, outer_r=7)
    return final, (46 / S, 46 / S)


def draw_stretching_cat(angle_deg, S=512):
    """Cute black cat stretching long for Resize (NS, WE, NWSE, NESW) cursors!"""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    cx, cy = S // 2, S // 2
    # Horizontal stretching black cat body (then rotated to angle_deg!)
    # Left outstretched paws (pointing left)
    d.rounded_rectangle([cx - 195, cy - 22, cx - 105, cy + 22], radius=20, fill=FUR_BLACK)
    d.ellipse([cx - 195, cy - 12, cx - 168, cy + 12], fill=PINK_PAD)
    # Right outstretched paws/tail (pointing right)
    d.rounded_rectangle([cx + 105, cy - 22, cx + 195, cy + 22], radius=20, fill=FUR_BLACK)
    d.ellipse([cx + 168, cy - 12, cx + 195, cy + 12], fill=PINK_PAD)

    # Long sleek stretched cat torso
    d.rounded_rectangle([cx - 135, cy - 44, cx + 135, cy + 44], radius=42, fill=FUR_BLACK)
    # Pink collar band in the middle-left
    d.rounded_rectangle([cx - 64, cy - 44, cx - 44, cy + 44], radius=8, fill=PINK_PAD)

    # Cute little ears on left-center head bump
    d.polygon([(cx - 115, cy - 30), (cx - 128, cy - 84), (cx - 78, cy - 42)], fill=FUR_BLACK)
    d.polygon([(cx - 80, cy - 34), (cx - 70, cy - 82), (cx - 42, cy - 38)], fill=FUR_BLACK)

    # Small pink arrow tips on both ends so resize direction is crystal clear!
    d.polygon([(cx - 224, cy), (cx - 186, cy - 30), (cx - 186, cy + 30)], fill=PINK_PAD)
    d.polygon([(cx + 224, cy), (cx + 186, cy - 30), (cx + 186, cy + 30)], fill=PINK_PAD)

    outlined = add_sticker_rim(base, inner_r=13, outer_r=6)
    if angle_deg != 0:
        outlined = outlined.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=False)
    return outlined, (0.5, 0.5)


def draw_cat_move(S=512):
    """4 pink cat paw prints pointing N/S/E/W for SizeAll (Move) cursor!"""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx, cy = S // 2, S // 2

    # Central dark fluffy hub + 4 directional arms
    d.rounded_rectangle([cx - 30, cy - 160, cx + 30, cy + 160], radius=26, fill=FUR_BLACK)
    d.rounded_rectangle([cx - 160, cy - 30, cx + 160, cy + 30], radius=26, fill=FUR_BLACK)
    d.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=FUR_BLACK)
    # Center pink paw pad
    d.ellipse([cx - 30, cy - 26, cx + 30, cy + 30], fill=PINK_PAD)

    # 4 pink directional arrow heads
    d.polygon([(cx, cy - 208), (cx - 42, cy - 150), (cx + 42, cy - 150)], fill=PINK_PAD)
    d.polygon([(cx, cy + 208), (cx - 42, cy + 150), (cx + 42, cy + 150)], fill=PINK_PAD)
    d.polygon([(cx - 208, cy), (cx - 150, cy - 42), (cx - 150, cy + 42)], fill=PINK_PAD)
    d.polygon([(cx + 208, cy), (cx + 150, cy - 42), (cx + 150, cy + 42)], fill=PINK_PAD)

    return add_sticker_rim(base, inner_r=13, outer_r=6), (0.5, 0.5)


def draw_cat_no(S=512):
    """Grumpy/puffed black cat silhouette with pink-red prohibition circle for 'No' cursor!"""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx, cy = S // 2, S // 2

    # Black cat head silhouette in center
    d.polygon([(cx - 90, cy - 30), (cx - 108, cy - 140), (cx - 24, cy - 86)], fill=FUR_BLACK)
    d.polygon([(cx + 24, cy - 86), (cx + 108, cy - 140), (cx + 90, cy - 30)], fill=FUR_BLACK)
    d.ellipse([cx - 108, cy - 94, cx + 108, cy + 94], fill=FUR_BLACK)

    # Grumpy gold eyes (><)
    d.line([(cx - 64, cy - 22), (cx - 26, cy), (cx - 64, cy + 22)], fill=EYE_GOLD, width=14, joint="curve")
    d.line([(cx + 64, cy - 22), (cx + 26, cy), (cx + 64, cy + 22)], fill=EYE_GOLD, width=14, joint="curve")

    # Red-pink prohibition ring + slash
    r = 165
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED_NO, width=28)
    d.line([(cx - 115, cy - 115), (cx + 115, cy + 115)], fill=RED_NO, width=26)

    return add_sticker_rim(base, inner_r=13, outer_r=6), (0.5, 0.5)


def draw_cat_help(S=512):
    """Cute black cat head + pink question mark for Help cursor!"""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)

    # Mini black cat head top-left (pointing with left ear)
    hx, hy = 155, 190
    d.polygon([(hx - 78, hy - 20), (hx - 96, hy - 128), (hx - 16, hy - 74)], fill=FUR_BLACK)
    d.polygon([(hx + 16, hy - 74), (hx + 88, hy - 122), (hx + 76, hy - 20)], fill=FUR_BLACK)
    d.ellipse([hx - 92, hy - 80, hx + 92, hy + 78], fill=FUR_BLACK)
    # Curious gold eyes
    d.ellipse([hx - 48, hy - 18, hx - 18, hy + 14], fill=EYE_GOLD)
    d.ellipse([hx + 18, hy - 18, hx + 48, hy + 14], fill=EYE_GOLD)
    d.ellipse([hx - 40, hy - 10, hx - 26, hy + 6], fill=EYE_PUPIL)
    d.ellipse([hx + 26, hy - 10, hx + 40, hy + 6], fill=EYE_PUPIL)

    # Bold cute pink '?' on lower-right
    qx, qy = 345, 290
    q_arc = cubic_bezier((qx - 52, qy - 58), (qx - 52, qy - 130), (qx + 62, qy - 130), (qx + 56, qy - 54)) + quad_bezier((qx + 56, qy - 54), (qx + 52, qy - 10), (qx, qy + 16))
    draw_thick_curve(d, q_arc, 34, PINK_PAD)
    d.ellipse([qx - 20, qy + 48, qx + 20, qy + 88], fill=PINK_PAD)

    return add_sticker_rim(base, inner_r=14, outer_r=7), (60 / S, 64 / S)


def draw_cat_crosshair(S=512):
    """Precision thin crosshair with tiny cute black cat center dot!"""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx, cy = S // 2, S // 2

    # Crisp thin arms with center gap
    d.rounded_rectangle([cx - 10, 48, cx + 10, cy - 42], radius=8, fill=FUR_BLACK)
    d.rounded_rectangle([cx - 10, cy + 42, cx + 10, S - 48], radius=8, fill=FUR_BLACK)
    d.rounded_rectangle([48, cy - 10, cx - 42, cy + 10], radius=8, fill=FUR_BLACK)
    d.rounded_rectangle([cx + 42, cy - 10, S - 48, cy + 10], radius=8, fill=FUR_BLACK)
    # Center pink dot
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=PINK_PAD)

    return add_sticker_rim(base, inner_r=10, outer_r=5), (0.5, 0.5)


def draw_cat_uparrow(S=512):
    """Cute upward black cat arrow with pink inner ear accent."""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx = S // 2
    d.polygon([(cx, 54), (cx - 118, 224), (cx + 118, 224)], fill=FUR_BLACK)
    d.rounded_rectangle([cx - 46, 204, cx + 46, 444], radius=28, fill=FUR_BLACK)
    d.polygon([(cx, 108), (cx - 56, 198), (cx + 56, 198)], fill=PINK_PAD)
    return add_sticker_rim(base, inner_r=14, outer_r=7), (0.5, 54 / S)


def draw_cat_pen(S=512):
    """Cute pastel pink pen with tiny black cat ear topper for NWPen."""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    # Angled pen pointing top-left
    draw_thick_curve(d, [(100, 100), (370, 370)], 64, PINK_PAD)
    # Nib tip at top-left
    d.polygon([(52, 52), (132, 82), (82, 132)], fill=FUR_BLACK)
    # Mini black cat head cap at bottom-right
    cx, cy = 385, 385
    d.polygon([(cx - 40, cy - 16), (cx - 52, cy - 76), (cx - 6, cy - 42)], fill=FUR_BLACK)
    d.polygon([(cx + 6, cy - 42), (cx + 52, cy - 76), (cx + 40, cy - 16)], fill=FUR_BLACK)
    d.ellipse([cx - 52, cy - 46, cx + 52, cy + 48], fill=FUR_BLACK)
    return add_sticker_rim(base, inner_r=13, outer_r=6), (52 / S, 52 / S)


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

    bih = struct.pack(
        "<IiiHHIIiiII",
        40, w, h * 2, 1, 32, 0,
        len(xor_bytes) + len(and_bytes),
        0, 0, 0, 0
    )
    return bih + bytes(xor_bytes) + bytes(and_bytes)


def build_cur_bytes(img_512, hotspot_norm, sizes=(32, 48, 64)):
    entries = []
    blobs = []
    for sz in sizes:
        resized = img_512.resize((sz, sz), Image.Resampling.LANCZOS)
        hx = max(0, min(sz - 1, int(round(hotspot_norm[0] * sz))))
        hy = max(0, min(sz - 1, int(round(hotspot_norm[1] * sz))))
        dib = image_to_cur_dib(resized)
        entries.append((sz, sz, hx, hy, len(dib)))
        blobs.append(dib)

    header = struct.pack("<HHH", 0, 2, len(sizes))
    offset = 6 + 16 * len(sizes)
    dir_bytes = bytearray()
    for w, h, hx, hy, length in entries:
        dir_bytes.extend(struct.pack(
            "<BBBBHHII",
            w if w < 256 else 0,
            h if h < 256 else 0,
            0, 0, hx, hy, length, offset
        ))
        offset += length

    return header + bytes(dir_bytes) + b"".join(blobs)


def save_cur(img_512, hs, out_path):
    with open(out_path, "wb") as f:
        f.write(build_cur_bytes(img_512, hs))


def save_ani(frames_cur_bytes, out_path, disp_rate_jiffies=6):
    n = len(frames_cur_bytes)
    anih_data = struct.pack("<9I", 36, n, n, 0, 0, 0, 0, disp_rate_jiffies, 1)
    anih_chunk = b"anih" + struct.pack("<I", len(anih_data)) + anih_data

    fram_body = bytearray(b"fram")
    for cur_b in frames_cur_bytes:
        fram_body.extend(b"icon")
        fram_body.extend(struct.pack("<I", len(cur_b)))
        fram_body.extend(cur_b)
        if len(cur_b) % 2 == 1:
            fram_body.append(0)

    list_chunk = b"LIST" + struct.pack("<I", len(fram_body)) + bytes(fram_body)
    riff_body = b"ACON" + anih_chunk + list_chunk
    riff = b"RIFF" + struct.pack("<I", len(riff_body)) + riff_body

    with open(out_path, "wb") as f:
        f.write(riff)


def build_full_preview(arrow_samples, extra_samples, out_path):
    W, H = 980, 560
    sheet = Image.new("RGBA", (W, H), (246, 244, 248, 255))
    d = ImageDraw.Draw(sheet)
    d.rectangle([0, 0, W, 230], fill=(246, 244, 248, 255))
    d.rectangle([0, 230, W, 560], fill=(30, 32, 42, 255))

    d.text((16, 8), "Black Cat Arrow v2 (20 frames: 2-paw swat + over-the-shoulder gold-eye peek!):", fill=(50, 40, 50, 255))
    for i, (label, img) in enumerate(arrow_samples):
        thumb = img.resize((138, 138), Image.Resampling.LANCZOS)
        x0 = 20 + i * 158
        sheet.alpha_composite(thumb, (x0, 36))
        d.text((x0 + 36, 184), label, fill=(60, 50, 60, 255))

    d.text((16, 242), "Full Pack Extra Cursors (Resize Stretching Cat, Move, No, Help, Crosshair, Up, Pen):", fill=(235, 235, 245, 255))
    for i, (label, img) in enumerate(extra_samples):
        row = i // 5
        col = i % 5
        cx = 98 + col * 192
        cy = 276 + row * 136
        thumb = img.resize((96, 96), Image.Resampling.LANCZOS)
        sheet.alpha_composite(thumb, (cx - 48, cy))
        d.text((cx - 42, cy + 102), label, fill=(220, 220, 232, 255))

    sheet.save(out_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Upgraded 20-frame Arrow (.ani)
    arrow_imgs = [draw_blackcat_arrow_v2(i, 20) for i in range(20)]
    arrow_curs = [build_cur_bytes(img, hs) for img, hs in arrow_imgs]
    save_ani(arrow_curs, os.path.join(OUT_DIR, "blackcat-arrow.ani"), disp_rate_jiffies=5)
    print("Generated upgraded blackcat-arrow.ani (20 frames, 2-paw swat + gold-eye peek)")

    # 2. Full pack static cursors (matching black cat + pink sticker style!)
    extras = [
        ("blackcat-we.cur", "SizeWE", draw_stretching_cat(0)),
        ("blackcat-ns.cur", "SizeNS", draw_stretching_cat(90)),
        ("blackcat-nwse.cur", "SizeNWSE", draw_stretching_cat(-45)),
        ("blackcat-nesw.cur", "SizeNESW", draw_stretching_cat(45)),
        ("blackcat-move.cur", "SizeAll", draw_cat_move()),
        ("blackcat-no.cur", "No", draw_cat_no()),
        ("blackcat-help.cur", "Help", draw_cat_help()),
        ("blackcat-cross.cur", "Crosshair", draw_cat_crosshair()),
        ("blackcat-up.cur", "UpArrow", draw_cat_uparrow()),
        ("blackcat-pen.cur", "NWPen", draw_cat_pen()),
    ]
    for fname, label, (img, hs) in extras:
        save_cur(img, hs, os.path.join(OUT_DIR, fname))
        print(f"Generated {fname}")

    build_full_preview(
        [
            ("Swat L", arrow_imgs[2][0]),
            ("Swat R", arrow_imgs[6][0]),
            ("Swat L2", arrow_imgs[10][0]),
            ("Peek 1", arrow_imgs[14][0]),
            ("Peek Gold!", arrow_imgs[15][0]),
            ("Return", arrow_imgs[18][0]),
        ],
        [(label, img) for _, label, (img, _) in extras],
        os.path.join(OUT_DIR, "preview-fullpack.png"),
    )
    print("Generated preview-fullpack.png")


if __name__ == "__main__":
    main()
