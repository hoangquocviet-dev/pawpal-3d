import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def smin(a, b, k=0.08):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix3(c1, c2, f):
    f = f[..., None]
    return c1 * (1.0 - f) + c2 * f


def sd_sphere(p, c, r):
    d = p - c
    return np.sqrt(np.sum(d * d, axis=-1)) - r


def sd_ellipsoid(p, c, rad):
    q = (p - c) / rad
    k0 = np.sqrt(np.sum(q * q, axis=-1))
    k1 = np.sqrt(np.sum((q / rad) ** 2, axis=-1)) + 1e-8
    return k0 * (k0 - 1.0) / k1


def sd_round_cone(p, a, b, r1, r2):
    ba = b - a
    l2 = float(np.dot(ba, ba))
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / (l2 + 1e-8)

    pa = p - a
    y = np.sum(pa * ba, axis=-1)
    z = y - l2
    x_vec = pa * l2 - ba * y[..., None]
    x2 = np.sum(x_vec * x_vec, axis=-1)
    y2 = y * y * l2
    z2 = z * z * l2

    k = np.sign(rr) * rr * rr * x2
    cond1 = (np.sign(z) * a2 * z2) > k
    cond2 = (np.sign(y) * a2 * y2) < k

    res1 = np.sqrt(np.maximum(x2 + z2, 0.0)) * il2 - r2
    res2 = np.sqrt(np.maximum(x2 + y2, 0.0)) * il2 - r1
    res3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0.0)) + y * rr) * il2 - r1
    return np.where(cond1, res1, np.where(cond2, res2, res3))


def make_pose(state, t):
    ang = t * 2.0 * math.pi
    pose = {
        "blink": 0.0,
        "head_pos": np.array([0.0, 0.66, 0.34], dtype=np.float32),
        "ear_tilt": 0.0,
        "body_a": np.array([0.0, 0.38, -0.32], dtype=np.float32),
        "body_b": np.array([0.0, 0.44, 0.22], dtype=np.float32),
        "body_ra": 0.24,
        "body_rb": 0.22,
        "legs": [],
        "tail": [],
        "sleep_eye": 0.0,
    }

    if state == "walk":
        s1 = math.sin(ang)
        s2 = math.sin(ang + math.pi)
        c1 = max(0.0, math.cos(ang))
        c2 = max(0.0, math.cos(ang + math.pi))
        bounce = abs(s1) * 0.045
        pose["body_a"] = np.array([0.0, 0.36 + bounce, -0.30], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.42 + bounce, 0.22], dtype=np.float32)
        pose["body_ra"] = 0.25
        pose["body_rb"] = 0.23
        pose["head_pos"] = np.array([0.0, 0.68 + bounce * 0.85, 0.36], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.13, 0.32 + bounce, 0.19]), np.array([0.14, 0.07 + c1 * 0.09, 0.20 + s1 * 0.16]), 0.095, 0.068),
            (np.array([-0.13, 0.32 + bounce, 0.19]), np.array([-0.14, 0.07 + c2 * 0.09, 0.20 + s2 * 0.16]), 0.095, 0.068),
            (np.array([0.14, 0.31 + bounce, -0.24]), np.array([0.15, 0.07 + c2 * 0.09, -0.26 + s2 * 0.16]), 0.105, 0.068),
            (np.array([-0.14, 0.31 + bounce, -0.24]), np.array([-0.15, 0.07 + c1 * 0.09, -0.26 + s1 * 0.16]), 0.105, 0.068),
        ]
        sway = math.sin(ang) * 0.10
        pose["tail"] = [
            (np.array([0.0, 0.44 + bounce, -0.46]), np.array([sway * 0.3, 0.66 + bounce, -0.60]), 0.068, 0.052),
            (np.array([sway * 0.3, 0.66 + bounce, -0.60]), np.array([sway * 0.85, 0.94 + bounce, -0.56]), 0.052, 0.038),
            (np.array([sway * 0.85, 0.94 + bounce, -0.56]), np.array([sway * 1.15, 1.12 + bounce, -0.46]), 0.038, 0.022),
        ]
    elif state == "pounce":
        arc = math.sin(t * math.pi)
        stretch = arc * 0.22
        lift = arc * 0.26
        pose["body_a"] = np.array([0.0, 0.34 + lift * 0.75, -0.34 - stretch * 0.5], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.42 + lift, 0.24 + stretch * 0.5], dtype=np.float32)
        pose["body_ra"] = 0.23
        pose["body_rb"] = 0.22
        pose["head_pos"] = np.array([0.0, 0.64 + lift, 0.40 + stretch * 0.6], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.12, 0.34 + lift, 0.22 + stretch * 0.4]), np.array([0.11, 0.14 + lift * 0.5, 0.48 + stretch * 1.2]), 0.09, 0.062),
            (np.array([-0.12, 0.34 + lift, 0.22 + stretch * 0.4]), np.array([-0.11, 0.14 + lift * 0.5, 0.44 + stretch * 1.1]), 0.09, 0.062),
            (np.array([0.13, 0.30 + lift * 0.7, -0.28 - stretch * 0.4]), np.array([0.14, 0.12 + lift * 0.4, -0.56 - stretch * 0.9]), 0.10, 0.062),
            (np.array([-0.13, 0.30 + lift * 0.7, -0.28 - stretch * 0.4]), np.array([-0.14, 0.12 + lift * 0.4, -0.56 - stretch * 0.9]), 0.10, 0.062),
        ]
        pose["tail"] = [
            (np.array([0.0, 0.42 + lift * 0.7, -0.46 - stretch * 0.5]), np.array([0.0, 0.66 + lift * 0.8, -0.74 - stretch * 0.5]), 0.065, 0.044),
            (np.array([0.0, 0.66 + lift * 0.8, -0.74 - stretch * 0.5]), np.array([0.0, 0.92 + lift * 0.8, -0.96 - stretch * 0.5]), 0.044, 0.022),
        ]
    elif state == "sit":
        breath = math.sin(ang) * 0.015
        sway = math.sin(ang) * 0.12
        pose["blink"] = 1.0 if 0.78 <= t <= 0.92 else 0.0
        pose["body_a"] = np.array([0.0, 0.25, -0.08], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.56 + breath, 0.04], dtype=np.float32)
        pose["body_ra"] = 0.30
        pose["body_rb"] = 0.21
        pose["head_pos"] = np.array([0.0, 0.84 + breath, 0.12], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.11, 0.44, 0.14]), np.array([0.10, 0.07, 0.22]), 0.085, 0.065),
            (np.array([-0.11, 0.44, 0.14]), np.array([-0.10, 0.07, 0.22]), 0.085, 0.065),
            (np.array([0.20, 0.20, -0.06]), np.array([0.21, 0.07, 0.08]), 0.12, 0.075),
            (np.array([-0.20, 0.20, -0.06]), np.array([-0.21, 0.07, 0.08]), 0.12, 0.075),
        ]
        pose["tail"] = [
            (np.array([0.0, 0.09, -0.28]), np.array([sway * 0.5, 0.07, -0.62]), 0.065, 0.044),
            (np.array([sway * 0.5, 0.07, -0.62]), np.array([sway * 1.35, 0.07, -0.94]), 0.044, 0.022),
        ]
    elif state == "swat":
        if t < 0.32:
            u = t / 0.32
            paw_y, paw_z, paw_x, lean = 0.08 + u * 0.44, 0.22 + u * 0.14, 0.11 + u * 0.12, -0.04 * u
        elif t < 0.68:
            u = (t - 0.32) / 0.36
            paw_y, paw_z, paw_x = 0.52 - u * 0.42, 0.36 + math.sin(u * math.pi * 0.85) * 0.34, 0.23 - u * 0.24
            lean = 0.12 * math.sin(u * math.pi)
        else:
            u = (t - 0.68) / 0.32
            paw_y, paw_z, paw_x, lean = 0.10 - u * 0.03, 0.42 * (1.0 - u) + 0.22 * u, -0.01 * (1.0 - u) + 0.10 * u, 0.0
        pose["body_a"] = np.array([0.0, 0.26, -0.10 + lean * 0.4], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.55 - lean * 0.3, 0.08 + lean], dtype=np.float32)
        pose["body_ra"] = 0.29
        pose["body_rb"] = 0.22
        pose["head_pos"] = np.array([0.0, 0.80 - lean * 0.4, 0.18 + lean * 1.1], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.12, 0.44, 0.16 + lean]), np.array([paw_x, paw_y, paw_z]), 0.09, 0.068),
            (np.array([-0.12, 0.44, 0.14]), np.array([-0.13, 0.07, 0.22]), 0.088, 0.066),
            (np.array([0.20, 0.20, -0.08]), np.array([0.21, 0.07, 0.06]), 0.12, 0.075),
            (np.array([-0.20, 0.20, -0.08]), np.array([-0.21, 0.07, 0.06]), 0.12, 0.075),
        ]
        flick = math.sin(t * math.pi) * 0.24
        pose["tail"] = [
            (np.array([0.0, 0.18, -0.32]), np.array([flick * 0.5, 0.42 + flick * 0.5, -0.56]), 0.065, 0.044),
            (np.array([flick * 0.5, 0.42 + flick * 0.5, -0.56]), np.array([flick * 1.1, 0.70 + flick * 0.6, -0.62]), 0.044, 0.022),
        ]
    elif state == "loaf":
        breath = math.sin(ang) * 0.018
        pose["sleep_eye"] = 0.25 if t < 0.5 else 0.78
        pose["body_a"] = np.array([0.0, 0.24 + breath * 0.5, -0.14], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.26 + breath * 0.5, 0.16], dtype=np.float32)
        pose["body_ra"] = 0.34
        pose["body_rb"] = 0.30
        pose["head_pos"] = np.array([0.0, 0.36 + breath, 0.30], dtype=np.float32)
        pose["ear_tilt"] = 0.10
        pose["tail"] = [
            (np.array([0.16, 0.10, -0.32]), np.array([0.36, 0.08, -0.22]), 0.065, 0.042),
            (np.array([0.36, 0.08, -0.22]), np.array([0.44, 0.08, -0.02]), 0.042, 0.024),
        ]
    elif state == "stretch":
        s = math.sin(t * math.pi)
        pose["blink"] = 0.85 if 0.25 < t < 0.75 else 0.0
        pose["body_a"] = np.array([0.0, 0.36 + s * 0.24, -0.32 - s * 0.06], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.42 - s * 0.22, 0.22 + s * 0.18], dtype=np.float32)
        pose["body_ra"] = 0.25
        pose["body_rb"] = 0.21
        pose["head_pos"] = np.array([0.0, 0.66 - s * 0.34, 0.36 + s * 0.18], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.12, 0.30 - s * 0.14, 0.22 + s * 0.12]), np.array([0.11, 0.07, 0.32 + s * 0.42]), 0.088, 0.062),
            (np.array([-0.12, 0.30 - s * 0.14, 0.22 + s * 0.12]), np.array([-0.11, 0.07, 0.32 + s * 0.42]), 0.088, 0.062),
            (np.array([0.14, 0.34 + s * 0.22, -0.28]), np.array([0.14, 0.07, -0.34]), 0.105, 0.068),
            (np.array([-0.14, 0.34 + s * 0.22, -0.28]), np.array([-0.14, 0.07, -0.34]), 0.105, 0.068),
        ]
        pose["tail"] = [
            (np.array([0.0, 0.42 + s * 0.26, -0.44]), np.array([0.0, 0.72 + s * 0.28, -0.58]), 0.064, 0.044),
            (np.array([0.0, 0.72 + s * 0.28, -0.58]), np.array([0.0, 1.02 + s * 0.24, -0.44]), 0.044, 0.022),
        ]
    elif state == "groom":
        rub = (math.sin(ang * 2.0) + 1.0) * 0.5
        pose["blink"] = 0.88
        pose["body_a"] = np.array([0.0, 0.25, -0.08], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.56, 0.04], dtype=np.float32)
        pose["body_ra"] = 0.30
        pose["body_rb"] = 0.21
        pose["head_pos"] = np.array([0.05 * rub, 0.80 - 0.04 * rub, 0.15], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.14, 0.48, 0.14]), np.array([0.22 - rub * 0.10, 0.68 + rub * 0.16, 0.30]), 0.088, 0.068),
            (np.array([-0.12, 0.44, 0.14]), np.array([-0.11, 0.07, 0.22]), 0.085, 0.065),
            (np.array([0.20, 0.20, -0.06]), np.array([0.21, 0.07, 0.08]), 0.12, 0.075),
            (np.array([-0.20, 0.20, -0.06]), np.array([-0.21, 0.07, 0.08]), 0.12, 0.075),
        ]
        pose["tail"] = [
            (np.array([0.0, 0.09, -0.28]), np.array([0.12, 0.07, -0.60]), 0.065, 0.044),
            (np.array([0.12, 0.07, -0.60]), np.array([0.26, 0.07, -0.82]), 0.044, 0.022),
        ]
    return pose


def eval_scene(p, pose):
    d_fur = sd_round_cone(p, pose["body_a"], pose["body_b"], pose["body_ra"], pose["body_rb"])
    for a, b, r1, r2 in pose["legs"]:
        d_fur = smin(d_fur, sd_round_cone(p, a.astype(np.float32), b.astype(np.float32), r1, r2), k=0.07)
    for a, b, r1, r2 in pose["tail"]:
        d_fur = smin(d_fur, sd_round_cone(p, a.astype(np.float32), b.astype(np.float32), r1, r2), k=0.05)

    hp = pose["head_pos"]
    d_head = sd_ellipsoid(p, hp, np.array([0.34, 0.29, 0.31], dtype=np.float32))
    d_head = smin(d_head, sd_sphere(p, hp + np.array([0.0, -0.06, 0.22], dtype=np.float32), 0.15), k=0.08)

    et = pose["ear_tilt"]
    for side in (-1.0, 1.0):
        e_base = hp + np.array([side * 0.16, 0.14, 0.0], dtype=np.float32)
        e_tip = hp + np.array([side * 0.24, 0.53 - et * 0.4, -0.04 - et], dtype=np.float32)
        d_head = smin(d_head, sd_round_cone(p, e_base, e_tip, 0.152, 0.024), k=0.07)

    d_fur = smin(d_fur, d_head, k=0.085)

    eye_y_scale = max(0.08, 1.0 - max(pose["blink"], pose["sleep_eye"]) * 0.90)
    eye_rad = np.array([0.110, 0.110 * eye_y_scale, 0.072], dtype=np.float32)
    e_l = hp + np.array([0.132, 0.01, 0.228], dtype=np.float32)
    e_r = hp + np.array([-0.132, 0.01, 0.228], dtype=np.float32)
    d_eyes = np.minimum(sd_ellipsoid(p, e_l, eye_rad), sd_ellipsoid(p, e_r, eye_rad))

    return np.minimum(d_fur, d_eyes), d_fur, d_eyes


def compute_albedo_3d(skin_name, p, pose):
    """
    True 3D procedural coat patterning in local cat space!
    Produces realistic creamy chests, white socks, tabby stripes, Siamese points, calico patches & pink ears/nose!
    Returns: (albedo_rgb (..., 3) in [0..255], iris_rgb (3,), iris_rim_rgb (3,))
    """
    hp = pose["head_pos"]
    rel_h = p - hp  # local head coordinates: +Z forward, +Y up, +/-X sides
    px, py, pz = p[..., 0], p[..., 1], p[..., 2]
    hx, hy, hz = rel_h[..., 0], rel_h[..., 1], rel_h[..., 2]

    # Common anatomical masks in 3D!
    # 1. Inner pink ears (front-facing upper ear interior)
    in_ear_y = smoothstep(0.18, 0.28, hy) * (1.0 - smoothstep(0.42, 0.50, hy))
    in_ear_x = smoothstep(0.10, 0.15, np.abs(hx)) * (1.0 - smoothstep(0.24, 0.30, np.abs(hx)))
    in_ear_front = smoothstep(0.01, 0.06, hz)
    inner_ear = in_ear_y * in_ear_x * in_ear_front

    # 2. Tiny cute nose at front of snout
    nose_d = np.sqrt(hx * hx + (hy + 0.055) ** 2 + (hz - 0.34) ** 2)
    nose_mask = 1.0 - smoothstep(0.032, 0.052, nose_d)

    # 3. White socks (lower paws near ground y < 0.17)
    paw_socks = 1.0 - smoothstep(0.12, 0.19, py)

    # 4. White chest bib & muzzle
    chest_d = np.sqrt((px / 0.18) ** 2 + ((py - 0.38) / 0.24) ** 2 + ((pz - 0.24) / 0.18) ** 2)
    chest_bib = 1.0 - smoothstep(0.75, 1.10, chest_d)
    muzzle_d = np.sqrt((hx / 0.15) ** 2 + ((hy + 0.09) / 0.11) ** 2 + ((hz - 0.27) / 0.14) ** 2)
    muzzle_mask = 1.0 - smoothstep(0.75, 1.15, muzzle_d)

    # 5. Tail region (behind body_a.z - 0.18)
    tail_z = float(pose["body_a"][2]) - 0.18
    in_tail = smoothstep(tail_z + 0.06, tail_z - 0.14, pz)

    # 6. Ears region (for Siamese dark points!)
    in_ears = smoothstep(0.14, 0.28, hy) * smoothstep(0.08, 0.16, np.abs(hx))

    shape = p.shape[:-1] + (3,)

    if skin_name == "black":
        # Iconic viral Threads matte-black kitten with amber-gold eyes!
        alb = np.broadcast_to(np.array([22.0, 22.0, 28.0], dtype=np.float32), shape).copy()
        return alb, (238.0, 178.0, 28.0), (74.0, 48.0, 14.0)

    elif skin_name == "siamese":
        # Luxury 3D Siamese: Warm creamy-ivory body + smooth velvety chocolate-seal mask, ears, paws & tail + ice-blue eyes!
        ivory = np.array([242.0, 232.0, 214.0], dtype=np.float32)
        toasted = np.array([216.0, 198.0, 174.0], dtype=np.float32)
        seal = np.array([62.0, 44.0, 36.0], dtype=np.float32)

        alb = np.broadcast_to(ivory, shape).copy()
        # Subtle warm toasted shading along upper back
        back_toast = smoothstep(0.35, 0.58, py) * (1.0 - smoothstep(0.0, 0.22, hy))
        alb = mix3(alb, toasted, back_toast * 0.55)
        # Signature Siamese chocolate face mask (centered around snout & eyes!)
        mask_d = np.sqrt((hx / 0.24) ** 2 + ((hy + 0.03) / 0.19) ** 2 + ((hz - 0.24) / 0.20) ** 2)
        face_mask = 1.0 - smoothstep(0.62, 1.18, mask_d)
        # Dark seal points on ears, paws, tail & face mask!
        point_mask = np.clip(np.maximum.reduce([face_mask, in_ears * 0.95, paw_socks * 0.92, in_tail * 0.92]), 0.0, 1.0)
        alb = mix3(alb, seal, point_mask)
        # Soft dark-cocoa nose
        alb = mix3(alb, np.array([42.0, 28.0, 24.0], dtype=np.float32), nose_mask * 0.85)
        return alb, (108.0, 206.0, 255.0), (36.0, 96.0, 152.0)

    elif skin_name == "orange":
        # Classic adorable Ginger Tabby: warm honey-orange + cinnamon tabby stripes + creamy white chest/muzzle/socks + pink ears/nose!
        ginger = np.array([236.0, 142.0, 56.0], dtype=np.float32)
        stripe_col = np.array([186.0, 88.0, 26.0], dtype=np.float32)
        cream = np.array([252.0, 245.0, 234.0], dtype=np.float32)
        pink = np.array([245.0, 168.0, 180.0], dtype=np.float32)

        alb = np.broadcast_to(ginger, shape).copy()
        # Cute 3D tabby stripes along back, forehead & ringed tail!
        body_stripes = smoothstep(0.45, 0.85, np.sin(pz * 20.0 + np.abs(px) * 4.0)) * smoothstep(0.28, 0.48, py)
        tail_rings = smoothstep(0.35, 0.80, np.sin(pz * 26.0 + py * 14.0)) * in_tail
        forehead_m = smoothstep(0.45, 0.85, np.cos(hx * 28.0)) * smoothstep(0.08, 0.22, hy) * smoothstep(0.05, 0.20, hz)
        stripes = np.clip(np.maximum.reduce([body_stripes * 0.65, tail_rings * 0.85, forehead_m * 0.55]), 0.0, 1.0)
        alb = mix3(alb, stripe_col, stripes)

        # Creamy white muzzle, chest bib & 4 little white socks!
        white_areas = np.clip(np.maximum.reduce([chest_bib, muzzle_mask, paw_socks]), 0.0, 1.0)
        alb = mix3(alb, cream, white_areas)
        # Soft pink inner ears & cute pink nose!
        alb = mix3(alb, pink, inner_ear * 0.82)
        alb = mix3(alb, np.array([242.0, 132.0, 148.0], dtype=np.float32), nose_mask)
        # Warm honey-amber kitten eyes (natural & super cute instead of neon green!)
        return alb, (236.0, 170.0, 42.0), (84.0, 48.0, 14.0)

    elif skin_name == "white":
        # Japanese Calico-Cream Kitten: warm milky-white + cute caramel-peach & soft mocha patches + pink ears/nose + sapphire eyes!
        milk = np.array([248.0, 243.0, 236.0], dtype=np.float32)
        peach = np.array([234.0, 152.0, 82.0], dtype=np.float32)
        mocha = np.array([82.0, 62.0, 56.0], dtype=np.float32)
        pink = np.array([250.0, 174.0, 188.0], dtype=np.float32)

        alb = np.broadcast_to(milk, shape).copy()
        # Cute asymmetric calico patches: caramel patch over right ear/forehead, mocha patch over left ear & rump!
        p1 = 1.0 - smoothstep(0.18, 0.28, np.sqrt((hx - 0.16) ** 2 + (hy - 0.24) ** 2 + (hz - 0.02) ** 2))
        p2 = 1.0 - smoothstep(0.16, 0.26, np.sqrt((hx + 0.18) ** 2 + (hy - 0.26) ** 2 + (hz + 0.02) ** 2))
        p3 = 1.0 - smoothstep(0.20, 0.30, np.sqrt((px + 0.14) ** 2 + (py - 0.42) ** 2 + (pz + 0.18) ** 2))
        p4 = 1.0 - smoothstep(0.16, 0.26, np.sqrt((px - 0.12) ** 2 + (py - 0.36) ** 2 + (pz + 0.26) ** 2))
        alb = mix3(alb, peach, np.clip(np.maximum(p1, p4), 0.0, 1.0))
        alb = mix3(alb, mocha, np.clip(np.maximum(p2, p3), 0.0, 1.0))
        # Cute caramel-mocha tail tip!
        alb = mix3(alb, peach, in_tail * 0.75)
        # Soft pastel pink inner ears & nose!
        alb = mix3(alb, pink, inner_ear * 0.85)
        alb = mix3(alb, np.array([244.0, 136.0, 156.0], dtype=np.float32), nose_mask)
        # Soft warm golden-hazel eyes (super sweet & natural for Calico!)
        return alb, (228.0, 166.0, 54.0), (82.0, 50.0, 16.0)

    else:  # "gray" -> Plush British Shorthair Silver-Blue + White Chest, Muzzle & Socks + Copper Eyes!
        silver = np.array([144.0, 154.0, 172.0], dtype=np.float32)
        dark_slate = np.array([98.0, 108.0, 126.0], dtype=np.float32)
        snow = np.array([246.0, 246.0, 250.0], dtype=np.float32)
        pink = np.array([232.0, 166.0, 178.0], dtype=np.float32)

        alb = np.broadcast_to(silver, shape).copy()
        # Subtle darker plush shading on ear tips & tail tip
        alb = mix3(alb, dark_slate, np.clip(np.maximum(in_ears * 0.55, in_tail * 0.65), 0.0, 1.0))
        # Crisp white tuxedo chest bib, cute muzzle cheeks & 4 white mittens!
        white_areas = np.clip(np.maximum.reduce([chest_bib, muzzle_mask * 0.92, paw_socks]), 0.0, 1.0)
        alb = mix3(alb, snow, white_areas)
        alb = mix3(alb, pink, inner_ear * 0.75)
        alb = mix3(alb, np.array([224.0, 138.0, 152.0], dtype=np.float32), nose_mask)
        return alb, (242.0, 162.0, 44.0), (98.0, 56.0, 16.0)


def render_frame(skin_name, state, t, yaw_deg, res=104, out_size=84):
    pose = make_pose(state, t)

    elev = math.radians(24.0)
    cam_az = math.radians(90.0 - yaw_deg)
    cam_dir = np.array([
        math.sin(cam_az) * math.cos(elev),
        math.sin(elev),
        math.cos(cam_az) * math.cos(elev),
    ], dtype=np.float32)
    target = np.array([0.0, 0.44, 0.02], dtype=np.float32)
    ro_center = target + cam_dir * 4.2

    forward = -cam_dir
    right = np.cross(forward, np.array([0.0, 1.0, 0.0], dtype=np.float32))
    right /= (np.linalg.norm(right) + 1e-8)
    up = np.cross(right, forward)

    coords = np.linspace(-1.0, 1.0, res, dtype=np.float32)
    gx, gy = np.meshgrid(coords, -coords)
    ro = ro_center[None, None, :] + (gx[..., None] * right + gy[..., None] * up) * 1.18
    rd = np.broadcast_to(forward, ro.shape).copy()

    t_ray = np.full((res, res), 2.1, dtype=np.float32)
    hit = np.zeros((res, res), dtype=bool)
    escaped = np.zeros((res, res), dtype=bool)
    for _ in range(24):
        active = (~hit) & (~escaped)
        if not np.any(active):
            break
        p_act = ro[active] + rd[active] * t_ray[active, None]
        d_tot, _, _ = eval_scene(p_act, pose)
        new_hit = d_tot < 0.005
        new_t = t_ray[active] + np.maximum(d_tot, 0.005)
        new_esc = (~new_hit) & (new_t > 6.2)
        hit_idx = np.flatnonzero(active)
        hit.ravel()[hit_idx[new_hit]] = True
        escaped.ravel()[hit_idx[new_esc]] = True
        t_ray.ravel()[hit_idx[~new_hit]] = new_t[~new_hit]

    p_hit = ro + rd * t_ray[..., None]
    _, d_fur, d_eyes = eval_scene(p_hit, pose)
    is_eye = hit & (d_eyes <= d_fur + 0.003)

    eps = 0.006
    n = np.zeros_like(p_hit)
    if np.any(hit):
        ph = p_hit[hit]
        dx = eval_scene(ph + np.array([eps, 0, 0], dtype=np.float32), pose)[0] - eval_scene(ph - np.array([eps, 0, 0], dtype=np.float32), pose)[0]
        dy = eval_scene(ph + np.array([0, eps, 0], dtype=np.float32), pose)[0] - eval_scene(ph - np.array([0, eps, 0], dtype=np.float32), pose)[0]
        dz = eval_scene(ph + np.array([0, 0, eps], dtype=np.float32), pose)[0] - eval_scene(ph - np.array([0, 0, eps], dtype=np.float32), pose)[0]
        nv = np.stack([dx, dy, dz], axis=-1)
        nv /= (np.linalg.norm(nv, axis=-1, keepdims=True) + 1e-8)
        n[hit] = nv

    # Studio soft-box 3D lighting (makes light & patterned fur look plush like a Pixar/Nomad vinyl toy!)
    l_key = (-forward * 0.55 + up * 0.72 - right * 0.42)
    l_key /= np.linalg.norm(l_key)
    l_fill = (-forward * 0.3 + up * 0.35 + right * 0.85)
    l_fill /= np.linalg.norm(l_fill)
    view_dir = -forward

    ndotl = np.clip(np.sum(n * l_key, axis=-1), 0.0, 1.0)
    ndotf = np.clip(np.sum(n * l_fill, axis=-1), 0.0, 1.0)
    fresnel = np.power(np.clip(1.0 - np.sum(n * view_dir, axis=-1), 0.0, 1.0), 2.6)
    half_v = l_key + view_dir
    half_v /= np.linalg.norm(half_v)
    spec = np.power(np.clip(np.sum(n * half_v, axis=-1), 0.0, 1.0), 26.0)

    alb, iris_rgb, iris_rim_rgb = compute_albedo_3d(skin_name, p_hit, pose)

    if skin_name == "black":
        # Preserve exact beloved velvety black shading
        fur_rgb = np.stack([
            8.0 + ndotl * 24.0 + ndotf * 9.0 + fresnel * 34.0 + spec * 12.0,
            8.0 + ndotl * 25.0 + ndotf * 10.0 + fresnel * 36.0 + spec * 12.0,
            11.0 + ndotl * 31.0 + ndotf * 14.0 + fresnel * 44.0 + spec * 16.0,
        ], axis=-1)
    else:
        # Soft plush hemisphere + key/fill shading + gentle warm ambient + subtle rim depth!
        shade = 0.54 + ndotl * 0.42 + ndotf * 0.14
        # Slight cool-shadow / warm-highlight tint + delicate soft contour darkening on very bright coats so white pops on white!
        rim_term = (-fresnel * 0.18) if skin_name in ("white", "siamese") else (fresnel * 0.10)
        fur_rgb = alb * (shade + rim_term)[..., None] + (spec * 14.0)[..., None]

    # Eye shading
    hp = pose["head_pos"]
    e_l = hp + np.array([0.132, 0.01, 0.228], dtype=np.float32)
    e_r = hp + np.array([-0.132, 0.01, 0.228], dtype=np.float32)
    dl = p_hit - e_l
    dr = p_hit - e_r
    de = np.where((np.sum(dl * dl, axis=-1) < np.sum(dr * dr, axis=-1))[..., None], dl, dr)
    eye_r2 = np.sqrt((de[..., 0] / 0.110) ** 2 + (de[..., 1] / 0.110) ** 2)

    in_pupil = eye_r2 < 0.60
    in_rim = eye_r2 > 0.87
    # Main crisp top-left sparkle + tiny secondary bottom-right sparkle for soulful kitten eyes!
    sp1 = ((de[..., 0] + 0.032) / 0.029) ** 2 + ((de[..., 1] - 0.036) / 0.029) ** 2
    sp2 = ((de[..., 0] - 0.030) / 0.015) ** 2 + ((de[..., 1] + 0.032) / 0.015) ** 2
    in_sparkle = (sp1 < 1.0) | (sp2 < 1.0)

    iris_r = np.where(in_rim, iris_rim_rgb[0], iris_rgb[0] + ndotl * 18.0)
    iris_g = np.where(in_rim, iris_rim_rgb[1], iris_rgb[1] + ndotl * 18.0)
    iris_b = np.where(in_rim, iris_rim_rgb[2], iris_rgb[2] + ndotl * 12.0)

    eye_r = np.where(in_sparkle, 255.0, np.where(in_pupil, 18.0, iris_r))
    eye_g = np.where(in_sparkle, 255.0, np.where(in_pupil, 16.0, iris_g))
    eye_b = np.where(in_sparkle, 255.0, np.where(in_pupil, 22.0, iris_b))

    col_r = np.where(is_eye, eye_r, fur_rgb[..., 0])
    col_g = np.where(is_eye, eye_g, fur_rgb[..., 1])
    col_b = np.where(is_eye, eye_b, fur_rgb[..., 2])

    t_floor = -ro[..., 1] / (rd[..., 1] - 1e-8)
    p_floor = ro + rd * t_floor[..., None]
    p_sh = p_floor.copy()
    p_sh[..., 1] = 0.22
    d_sh, _, _ = eval_scene(p_sh, pose)
    sh_alpha = np.clip((0.28 - d_sh) / 0.42, 0.0, 1.0)
    sh_alpha = (sh_alpha * sh_alpha) * 0.34
    sh_mask = (~hit) & (t_floor > 0) & (sh_alpha > 0.01)

    rgba = np.zeros((res, res, 4), dtype=np.uint8)
    rgba[sh_mask, 0] = 28
    rgba[sh_mask, 1] = 30
    rgba[sh_mask, 2] = 38
    rgba[sh_mask, 3] = np.clip(sh_alpha[sh_mask] * 255.0, 0, 255).astype(np.uint8)
    rgba[hit, 0] = np.clip(col_r[hit], 0, 255).astype(np.uint8)
    rgba[hit, 1] = np.clip(col_g[hit], 0, 255).astype(np.uint8)
    rgba[hit, 2] = np.clip(col_b[hit], 0, 255).astype(np.uint8)
    rgba[hit, 3] = 255

    img = Image.fromarray(rgba, mode="RGBA")
    if out_size != res:
        img = img.resize((out_size, out_size), Image.Resampling.LANCZOS)
    return img


def _job(args):
    skin, state, t, yaw, res, out_sz, r, c = args
    return r, c, render_frame(skin, state, t, yaw, res=res, out_size=out_sz)


def build_skin_atlas(skin_name, out_path, ex):
    t0 = time.time()
    FRAME_SZ = 84
    yaws12 = [i * 30 for i in range(12)]
    yaws6 = [i * 60 for i in range(6)]
    atlas = Image.new("RGBA", (8 * FRAME_SZ, 66 * FRAME_SZ), (0, 0, 0, 0))
    jobs = []
    for r, yaw in enumerate(yaws12):
        for c in range(8): jobs.append((skin_name, "walk", c / 8.0, yaw, 104, FRAME_SZ, r, c))
    for r, yaw in enumerate(yaws12):
        for c in range(6): jobs.append((skin_name, "pounce", (c + 0.5) / 6.0, yaw, 104, FRAME_SZ, 12 + r, c))
    for r, yaw in enumerate(yaws12):
        for c in range(6): jobs.append((skin_name, "sit", c / 6.0, yaw, 104, FRAME_SZ, 24 + r, c))
    for r, yaw in enumerate(yaws6):
        for c in range(4): jobs.append((skin_name, "loaf", c / 4.0, yaw, 104, FRAME_SZ, 36 + r, c))
    for r, yaw in enumerate(yaws12):
        for c in range(6): jobs.append((skin_name, "swat", (c + 0.5) / 6.0, yaw, 104, FRAME_SZ, 42 + r, c))
    for r, yaw in enumerate(yaws6):
        for c in range(6): jobs.append((skin_name, "stretch", (c + 0.5) / 6.0, yaw, 104, FRAME_SZ, 54 + r, c))
    for r, yaw in enumerate(yaws6):
        for c in range(6): jobs.append((skin_name, "groom", c / 6.0, yaw, 104, FRAME_SZ, 60 + r, c))

    for r, c, f in ex.map(_job, jobs, chunksize=8):
        atlas.paste(f, (c * FRAME_SZ, r * FRAME_SZ))
    atlas.save(out_path, optimize=True)
    print(f"Saved {os.path.basename(out_path)} in {time.time() - t0:.1f}s", flush=True)


def render_preview():
    audit = Image.new("RGBA", (920, 440), (246, 246, 248, 255))
    ad = ImageDraw.Draw(audit)
    ad.rectangle([0, 0, 920, 220], fill=(246, 246, 248, 255))
    ad.rectangle([0, 220, 920, 440], fill=(32, 34, 42, 255))

    skins = [
        ("black",   "Black (Gold)"),
        ("siamese", "Siamese (Ice Blue)"),
        ("orange",  "Ginger Tabby"),
        ("white",   "Calico Cream"),
        ("gray",    "British Silver"),
    ]
    for i, (sk, label) in enumerate(skins):
        x0 = 20 + i * 178
        f_sit  = render_frame(sk, "sit",  0.1,  125, res=144, out_size=148)
        f_walk = render_frame(sk, "walk", 0.25, 135, res=144, out_size=148)
        audit.alpha_composite(f_sit,  (x0, 24))
        ad.text((x0 + 24, 184), label, fill=(40, 40, 48, 255))
        audit.alpha_composite(f_walk, (x0, 244))
        ad.text((x0 + 36, 404), "Walk 3/4", fill=(220, 222, 232, 255))

    out = os.path.join(OUT_DIR, "audit-5skins-v2.png")
    audit.save(out)
    print("Saved preview:", out, flush=True)


def main():
    if "--preview" in sys.argv:
        render_preview()
        return
    t_all = time.time()
    render_preview()
    with ProcessPoolExecutor() as ex:
        # Render the 4 upgraded/new skins (black is already perfect, re-render all 5 for 100% consistency)
        for skin in ("black", "siamese", "orange", "white", "gray"):
            build_skin_atlas(skin, os.path.join(OUT_DIR, f"cat3d-{skin}.png"), ex)
    print(f"All 5 upgraded skins done in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
