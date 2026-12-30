import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# 4 3D Cat Skins: (fur_base_rgb, fur_diff_rgb, fur_rim_rgb, iris_rgb, rim_iris_rgb, ear_tint_rgb)
SKINS = {
    "black": {
        "base": (8.0, 8.0, 11.0),
        "diff": (24.0, 25.0, 31.0),
        "fill": (9.0, 10.0, 14.0),
        "rim":  (34.0, 36.0, 44.0),
        "spec": (12.0, 12.0, 16.0),
        "iris": (236.0, 176.0, 28.0),   # Amber gold
        "iris_rim": (74.0, 48.0, 14.0),
    },
    "white": {
        "base": (196.0, 198.0, 206.0),
        "diff": (52.0, 52.0, 50.0),
        "fill": (18.0, 20.0, 26.0),
        "rim":  (28.0, 30.0, 36.0),
        "spec": (18.0, 18.0, 20.0),
        "iris": (78.0, 178.0, 245.0),   # Sky sapphire blue
        "iris_rim": (28.0, 82.0, 138.0),
    },
    "orange": {
        "base": (188.0, 98.0, 32.0),
        "diff": (66.0, 54.0, 28.0),
        "fill": (24.0, 18.0, 10.0),
        "rim":  (42.0, 28.0, 16.0),
        "spec": (18.0, 14.0, 10.0),
        "iris": (92.0, 198.0, 96.0),    # Emerald green
        "iris_rim": (34.0, 92.0, 40.0),
    },
    "gray": {
        "base": (78.0, 84.0, 96.0),
        "diff": (56.0, 60.0, 70.0),
        "fill": (20.0, 22.0, 28.0),
        "rim":  (36.0, 40.0, 48.0),
        "spec": (16.0, 18.0, 22.0),
        "iris": (235.0, 152.0, 42.0),   # British Shorthair copper gold
        "iris_rim": (96.0, 54.0, 16.0),
    },
}


def smin(a, b, k=0.08):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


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
        # Adorable classic cat bow stretch! Chest drops low forward, rump & tail arch high!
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
        # Sitting upright washing face with one paw! (cute rhythmic rub!)
        rub = (math.sin(ang * 2.0) + 1.0) * 0.5
        pose["blink"] = 0.88  # happy squinted eyes while washing face!
        pose["body_a"] = np.array([0.0, 0.25, -0.08], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.56, 0.04], dtype=np.float32)
        pose["body_ra"] = 0.30
        pose["body_rb"] = 0.21
        pose["head_pos"] = np.array([0.05 * rub, 0.80 - 0.04 * rub, 0.15], dtype=np.float32)
        pose["legs"] = [
            # Left paw lifted up to cheek washing face!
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


def render_frame(skin_name, state, t, yaw_deg, res=104, out_size=84):
    skin = SKINS[skin_name]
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

    l_key = (-forward * 0.55 + up * 0.72 - right * 0.42)
    l_key /= np.linalg.norm(l_key)
    l_fill = (-forward * 0.3 + up * 0.35 + right * 0.85)
    l_fill /= np.linalg.norm(l_fill)
    view_dir = -forward

    ndotl = np.clip(np.sum(n * l_key, axis=-1), 0.0, 1.0)
    ndotf = np.clip(np.sum(n * l_fill, axis=-1), 0.0, 1.0)
    fresnel = np.power(np.clip(1.0 - np.sum(n * view_dir, axis=-1), 0.0, 1.0), 2.8)
    half_v = l_key + view_dir
    half_v /= np.linalg.norm(half_v)
    spec = np.power(np.clip(np.sum(n * half_v, axis=-1), 0.0, 1.0), 28.0)

    # For white cat, gently darken silhouette rim slightly so it stays readable on white backgrounds too!
    rim_sign = -0.9 if skin_name == "white" else 1.0
    fur_r = skin["base"][0] + ndotl * skin["diff"][0] + ndotf * skin["fill"][0] + rim_sign * fresnel * skin["rim"][0] + spec * skin["spec"][0]
    fur_g = skin["base"][1] + ndotl * skin["diff"][1] + ndotf * skin["fill"][1] + rim_sign * fresnel * skin["rim"][1] + spec * skin["spec"][1]
    fur_b = skin["base"][2] + ndotl * skin["diff"][2] + ndotf * skin["fill"][2] + rim_sign * fresnel * skin["rim"][2] + spec * skin["spec"][2]

    # Subtle cute tabby stripe modulation for orange cat!
    if skin_name == "orange":
        stripe = 0.88 + 0.12 * np.sin(p_hit[..., 2] * 16.0 + p_hit[..., 1] * 6.0)
        fur_r *= stripe
        fur_g *= stripe
        fur_b *= stripe

    hp = pose["head_pos"]
    e_l = hp + np.array([0.132, 0.01, 0.228], dtype=np.float32)
    e_r = hp + np.array([-0.132, 0.01, 0.228], dtype=np.float32)
    dl = p_hit - e_l
    dr = p_hit - e_r
    de = np.where((np.sum(dl * dl, axis=-1) < np.sum(dr * dr, axis=-1))[..., None], dl, dr)
    eye_r2 = np.sqrt((de[..., 0] / 0.110) ** 2 + (de[..., 1] / 0.110) ** 2)

    in_pupil = eye_r2 < 0.55
    in_rim = eye_r2 > 0.90
    sp_dx = (de[..., 0] + 0.032) / 0.028
    sp_dy = (de[..., 1] - 0.036) / 0.028
    in_sparkle = (sp_dx * sp_dx + sp_dy * sp_dy) < 1.0

    iris_r = np.where(in_rim, skin["iris_rim"][0], skin["iris"][0] + ndotl * 20.0)
    iris_g = np.where(in_rim, skin["iris_rim"][1], skin["iris"][1] + ndotl * 22.0)
    iris_b = np.where(in_rim, skin["iris_rim"][2], skin["iris"][2] + ndotl * 14.0)

    eye_col_r = np.where(in_sparkle, 255.0, np.where(in_pupil, 18.0, iris_r))
    eye_col_g = np.where(in_sparkle, 255.0, np.where(in_pupil, 16.0, iris_g))
    eye_col_b = np.where(in_sparkle, 255.0, np.where(in_pupil, 22.0, iris_b))

    col_r = np.where(is_eye, eye_col_r, fur_r)
    col_g = np.where(is_eye, eye_col_g, fur_g)
    col_b = np.where(is_eye, eye_col_b, fur_b)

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
    # Rows:
    #  0..11: walk (12x8)
    # 12..23: pounce (12x6)
    # 24..35: sit (12x6)
    # 36..41: loaf (6x4)
    # 42..53: swat (12x6)
    # 54..59: stretch (6x6)
    # 60..65: groom (6x6)
    rows = 66
    atlas = Image.new("RGBA", (8 * FRAME_SZ, rows * FRAME_SZ), (0, 0, 0, 0))
    jobs = []
    for r, yaw in enumerate(yaws12):
        for c in range(8):
            jobs.append((skin_name, "walk", c / 8.0, yaw, 104, FRAME_SZ, r, c))
    for r, yaw in enumerate(yaws12):
        for c in range(6):
            jobs.append((skin_name, "pounce", (c + 0.5) / 6.0, yaw, 104, FRAME_SZ, 12 + r, c))
    for r, yaw in enumerate(yaws12):
        for c in range(6):
            jobs.append((skin_name, "sit", c / 6.0, yaw, 104, FRAME_SZ, 24 + r, c))
    for r, yaw in enumerate(yaws6):
        for c in range(4):
            jobs.append((skin_name, "loaf", c / 4.0, yaw, 104, FRAME_SZ, 36 + r, c))
    for r, yaw in enumerate(yaws12):
        for c in range(6):
            jobs.append((skin_name, "swat", (c + 0.5) / 6.0, yaw, 104, FRAME_SZ, 42 + r, c))
    for r, yaw in enumerate(yaws6):
        for c in range(6):
            jobs.append((skin_name, "stretch", (c + 0.5) / 6.0, yaw, 104, FRAME_SZ, 54 + r, c))
    for r, yaw in enumerate(yaws6):
        for c in range(6):
            jobs.append((skin_name, "groom", c / 6.0, yaw, 104, FRAME_SZ, 60 + r, c))

    for r, c, f in ex.map(_job, jobs, chunksize=8):
        atlas.paste(f, (c * FRAME_SZ, r * FRAME_SZ))

    atlas.save(out_path, optimize=True)
    print(f"Saved {os.path.basename(out_path)} ({len(jobs)} frames) in {time.time() - t0:.1f}s", flush=True)


def main():
    t_all = time.time()
    with ProcessPoolExecutor() as ex:
        for skin in ("black", "white", "orange", "gray"):
            build_skin_atlas(skin, os.path.join(OUT_DIR, f"cat3d-{skin}.png"), ex)

    # Visual audit sheet for all 4 skins + Stretch & Groom poses!
    audit = Image.new("RGBA", (960, 420), (246, 246, 248, 255))
    ad = ImageDraw.Draw(audit)
    ad.rectangle([0, 0, 960, 210], fill=(246, 246, 248, 255))
    ad.rectangle([0, 210, 960, 420], fill=(32, 34, 42, 255))

    top_samples = [
        ("Black (Gold)",  render_frame("black",  "sit",     0.1, 135, res=136, out_size=130)),
        ("White (Blue)",  render_frame("white",  "sit",     0.1, 135, res=136, out_size=130)),
        ("Orange (Green)",render_frame("orange", "sit",     0.1, 135, res=136, out_size=130)),
        ("Gray (Copper)", render_frame("gray",   "sit",     0.1, 135, res=136, out_size=130)),
        ("Stretch Pose!", render_frame("black",  "stretch", 0.5, 135, res=136, out_size=130)),
        ("Groom Pose!",   render_frame("orange", "groom",   0.25, 120, res=136, out_size=130)),
    ]
    for i, (label, img) in enumerate(top_samples):
        x0 = 18 + i * 156
        audit.alpha_composite(img, (x0, 34))
        ad.text((x0 + 18, 174), label, fill=(40, 40, 48, 255))
        audit.alpha_composite(img, (x0, 238))

    audit_path = os.path.join(OUT_DIR, "audit-4skins.png")
    audit.save(audit_path)
    print(f"All 4 skins + audit sheet done in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
