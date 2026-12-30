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


def make_pose(state, t, pet="black"):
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
        "roll_angle": 0.0,
        "dizzy": False,
        "dizzy_t": t,
    }

    if state == "walk":
        s1 = math.sin(ang)
        s2 = math.sin(ang + math.pi)
        c1 = max(0.0, math.cos(ang))
        c2 = max(0.0, math.cos(ang + math.pi))
        bounce = abs(s1) * 0.045
        pose["body_a"] = np.array([0.0, 0.36 + bounce, -0.30], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.42 + bounce, 0.22], dtype=np.float32)
        pose["body_ra"] = 0.25 if pet not in ("panda", "capybara") else 0.30
        pose["body_rb"] = 0.23 if pet not in ("panda", "capybara") else 0.27
        pose["head_pos"] = np.array([0.0, 0.68 + bounce * 0.85, 0.36], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.13, 0.32 + bounce, 0.19]), np.array([0.14, 0.07 + c1 * 0.09, 0.20 + s1 * 0.16]), 0.095, 0.068),
            (np.array([-0.13, 0.32 + bounce, 0.19]), np.array([-0.14, 0.07 + c2 * 0.09, 0.20 + s2 * 0.16]), 0.095, 0.068),
            (np.array([0.14, 0.31 + bounce, -0.24]), np.array([0.15, 0.07 + c2 * 0.09, -0.26 + s2 * 0.16]), 0.105, 0.068),
            (np.array([-0.14, 0.31 + bounce, -0.24]), np.array([-0.15, 0.07 + c1 * 0.09, -0.26 + s1 * 0.16]), 0.105, 0.068),
        ]
        sway1 = math.sin(ang) * 0.22
        sway2 = math.sin(ang - 0.75) * 0.36
        sway3 = math.sin(ang - 1.35) * 0.44
        if pet == "shiba":
            # Cute curled Shiba tail wagging happily over back!
            pose["tail"] = [
                (np.array([0.0, 0.46 + bounce, -0.44]), np.array([sway1 * 0.55, 0.72 + bounce, -0.52]), 0.085, 0.072),
                (np.array([sway1 * 0.55, 0.72 + bounce, -0.52]), np.array([sway2 * 0.85, 0.78 + bounce, -0.28]), 0.072, 0.055),
            ]
        elif pet in ("panda", "capybara"):
            # Cute tiny nub tail (panda) / almost none (capybara)
            if pet == "panda":
                pose["tail"] = [(np.array([0.0, 0.34 + bounce, -0.54]), np.array([sway1 * 0.20, 0.36 + bounce, -0.60]), 0.085, 0.075)]
        else:
            pose["tail"] = [
                (np.array([0.0, 0.44 + bounce, -0.46]), np.array([sway1 * 0.45, 0.68 + bounce, -0.60]), 0.068, 0.052),
                (np.array([sway1 * 0.45, 0.68 + bounce, -0.60]), np.array([sway2 * 0.90, 0.96 + bounce, -0.56]), 0.052, 0.038),
                (np.array([sway2 * 0.90, 0.96 + bounce, -0.56]), np.array([sway3 * 1.10, 1.14 + bounce, -0.45]), 0.038, 0.022),
            ]
    elif state == "pounce":
        arc = math.sin(t * math.pi)
        stretch = arc * 0.22
        lift = arc * 0.26
        pose["body_a"] = np.array([0.0, 0.34 + lift * 0.75, -0.34 - stretch * 0.5], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.42 + lift, 0.24 + stretch * 0.5], dtype=np.float32)
        pose["body_ra"] = 0.23 if pet not in ("panda", "capybara") else 0.28
        pose["body_rb"] = 0.22 if pet not in ("panda", "capybara") else 0.26
        pose["head_pos"] = np.array([0.0, 0.64 + lift, 0.40 + stretch * 0.6], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.12, 0.34 + lift, 0.22 + stretch * 0.4]), np.array([0.11, 0.14 + lift * 0.5, 0.48 + stretch * 1.2]), 0.09, 0.062),
            (np.array([-0.12, 0.34 + lift, 0.22 + stretch * 0.4]), np.array([-0.11, 0.14 + lift * 0.5, 0.44 + stretch * 1.1]), 0.09, 0.062),
            (np.array([0.13, 0.30 + lift * 0.7, -0.28 - stretch * 0.4]), np.array([0.14, 0.12 + lift * 0.4, -0.56 - stretch * 0.9]), 0.10, 0.062),
            (np.array([-0.13, 0.30 + lift * 0.7, -0.28 - stretch * 0.4]), np.array([-0.14, 0.12 + lift * 0.4, -0.56 - stretch * 0.9]), 0.10, 0.062),
        ]
        if pet not in ("panda", "capybara"):
            pose["tail"] = [
                (np.array([0.0, 0.42 + lift * 0.7, -0.46 - stretch * 0.5]), np.array([0.0, 0.66 + lift * 0.8, -0.74 - stretch * 0.5]), 0.065, 0.044),
                (np.array([0.0, 0.66 + lift * 0.8, -0.74 - stretch * 0.5]), np.array([0.0, 0.92 + lift * 0.8, -0.96 - stretch * 0.5]), 0.044, 0.022),
            ]
    elif state == "sit":
        breath = math.sin(ang) * 0.015
        sway1 = math.sin(ang) * 0.25
        sway2 = math.sin(ang - 0.85) * 0.45
        # Keep eyes attentive & calm while sitting (no rapid blink every tail-wag cycle!)
        pose["blink"] = 0.0
        pose["body_a"] = np.array([0.0, 0.25, -0.08], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.56 + breath, 0.04], dtype=np.float32)
        pose["body_ra"] = 0.30 if pet not in ("panda", "capybara") else 0.34
        pose["body_rb"] = 0.21 if pet not in ("panda", "capybara") else 0.26
        pose["head_pos"] = np.array([0.0, 0.84 + breath, 0.12], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.11, 0.44, 0.14]), np.array([0.10, 0.07, 0.22]), 0.085, 0.065),
            (np.array([-0.11, 0.44, 0.14]), np.array([-0.10, 0.07, 0.22]), 0.085, 0.065),
            (np.array([0.20, 0.20, -0.06]), np.array([0.21, 0.07, 0.08]), 0.12, 0.075),
            (np.array([-0.20, 0.20, -0.06]), np.array([-0.21, 0.07, 0.08]), 0.12, 0.075),
        ]
        if pet == "shiba":
            pose["tail"] = [
                (np.array([0.0, 0.20, -0.34]), np.array([sway1 * 0.55, 0.44, -0.44]), 0.082, 0.068),
                (np.array([sway1 * 0.55, 0.44, -0.44]), np.array([sway2 * 0.72, 0.52, -0.26]), 0.068, 0.052),
            ]
        elif pet == "panda":
            pose["tail"] = [(np.array([0.0, 0.16, -0.38]), np.array([sway1 * 0.18, 0.18, -0.44]), 0.085, 0.075)]
        elif pet != "capybara":
            # Expressive curved-up tail with lively S-wave wagging!
            pose["tail"] = [
                (np.array([0.0, 0.14, -0.28]), np.array([sway1 * 0.55, 0.30, -0.58]), 0.066, 0.048),
                (np.array([sway1 * 0.55, 0.30, -0.58]), np.array([sway2 * 0.95, 0.56 + abs(sway1) * 0.18, -0.72]), 0.048, 0.025),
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
        pose["body_ra"] = 0.29 if pet not in ("panda", "capybara") else 0.33
        pose["body_rb"] = 0.22 if pet not in ("panda", "capybara") else 0.26
        pose["head_pos"] = np.array([0.0, 0.80 - lean * 0.4, 0.18 + lean * 1.1], dtype=np.float32)
        pose["legs"] = [
            (np.array([0.12, 0.44, 0.16 + lean]), np.array([paw_x, paw_y, paw_z]), 0.09, 0.068),
            (np.array([-0.12, 0.44, 0.14]), np.array([-0.13, 0.07, 0.22]), 0.088, 0.066),
            (np.array([0.20, 0.20, -0.08]), np.array([0.21, 0.07, 0.06]), 0.12, 0.075),
            (np.array([-0.20, 0.20, -0.08]), np.array([-0.21, 0.07, 0.06]), 0.12, 0.075),
        ]
        if pet not in ("panda", "capybara"):
            flick = math.sin(t * math.pi) * 0.24
            pose["tail"] = [
                (np.array([0.0, 0.18, -0.32]), np.array([flick * 0.5, 0.42 + flick * 0.5, -0.56]), 0.065, 0.044),
                (np.array([flick * 0.5, 0.42 + flick * 0.5, -0.56]), np.array([flick * 1.1, 0.70 + flick * 0.6, -0.62]), 0.044, 0.022),
            ]
    elif state == "loaf":
        breath = math.sin(ang) * 0.018
        # Gentle slow sleepy blink curve across 8 frames
        pose["sleep_eye"] = 0.35 + 0.50 * (0.5 - 0.5 * math.cos(ang))
        pose["body_a"] = np.array([0.0, 0.24 + breath * 0.5, -0.14], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.26 + breath * 0.5, 0.16], dtype=np.float32)
        pose["body_ra"] = 0.34
        pose["body_rb"] = 0.30
        pose["head_pos"] = np.array([0.0, 0.36 + breath, 0.30], dtype=np.float32)
        pose["ear_tilt"] = 0.10
        if pet not in ("panda", "capybara"):
            tip_wag = math.sin(ang) * 0.14
            pose["tail"] = [
                (np.array([0.16, 0.10, -0.32]), np.array([0.36 + tip_wag * 0.3, 0.09, -0.22]), 0.065, 0.042),
                (np.array([0.36 + tip_wag * 0.3, 0.09, -0.22]), np.array([0.44 + tip_wag, 0.11 + abs(tip_wag) * 0.25, -0.02 + tip_wag * 0.4]), 0.042, 0.024),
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
        if pet not in ("panda", "capybara"):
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
        if pet not in ("panda", "capybara"):
            g_wag = math.sin(ang) * 0.18
            pose["tail"] = [
                (np.array([0.0, 0.12, -0.28]), np.array([0.12 + g_wag * 0.4, 0.22, -0.58]), 0.065, 0.044),
                (np.array([0.12 + g_wag * 0.4, 0.22, -0.58]), np.array([0.26 + g_wag, 0.38, -0.76]), 0.044, 0.022),
            ]
    elif state == "roll":
        # Curled into an adorable ball & somersaulting forward when scrolling!
        pose["roll_angle"] = ang
        pose["blink"] = 0.7
        pose["body_a"] = np.array([0.0, 0.36, -0.10], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.38, 0.12], dtype=np.float32)
        pose["body_ra"] = 0.32
        pose["body_rb"] = 0.29
        pose["head_pos"] = np.array([0.0, 0.46, 0.24], dtype=np.float32)
        pose["ear_tilt"] = 0.12
    elif state == "dizzy":
        # Tumbled upside-down on its back with 4 paws wiggling in the air when mouse is shaken!
        w1 = math.sin(ang * 2.0) * 0.10
        w2 = math.cos(ang * 2.0) * 0.10
        pose["dizzy"] = True
        pose["body_a"] = np.array([0.0, 0.22, -0.24], dtype=np.float32)
        pose["body_b"] = np.array([0.0, 0.24, 0.22], dtype=np.float32)
        pose["body_ra"] = 0.25
        pose["body_rb"] = 0.23
        pose["head_pos"] = np.array([math.sin(ang) * 0.05, 0.32, 0.42], dtype=np.float32)
        pose["ear_tilt"] = 0.18
        # 4 little paws sticking UP in the air wiggling!
        pose["legs"] = [
            (np.array([0.14, 0.28, 0.18]), np.array([0.24 + w1, 0.56, 0.20 + w2]), 0.088, 0.062),
            (np.array([-0.14, 0.28, 0.18]), np.array([-0.24 - w2, 0.56, 0.20 - w1]), 0.088, 0.062),
            (np.array([0.15, 0.26, -0.20]), np.array([0.26 - w1, 0.54, -0.22 + w2]), 0.095, 0.062),
            (np.array([-0.15, 0.26, -0.20]), np.array([-0.26 + w2, 0.54, -0.22 - w1]), 0.095, 0.062),
        ]
        if pet not in ("panda", "capybara"):
            pose["tail"] = [
                (np.array([0.0, 0.16, -0.42]), np.array([w1 * 1.4, 0.22, -0.68]), 0.062, 0.036),
            ]
    return pose


def eval_scene(p, pose, pet="black"):
    # Apply forward somersault rotation around X-axis for Scroll Roll!
    if pose["roll_angle"] != 0.0:
        center = np.array([0.0, 0.38, 0.04], dtype=np.float32)
        q = p - center
        ca, sa = math.cos(pose["roll_angle"]), math.sin(pose["roll_angle"])
        qy = q[..., 1] * ca - q[..., 2] * sa
        qz = q[..., 1] * sa + q[..., 2] * ca
        p = np.stack([q[..., 0], qy, qz], axis=-1) + center

    d_fur = sd_round_cone(p, pose["body_a"], pose["body_b"], pose["body_ra"], pose["body_rb"])
    for a, b, r1, r2 in pose["legs"]:
        d_fur = smin(d_fur, sd_round_cone(p, a.astype(np.float32), b.astype(np.float32), r1, r2), k=0.07)
    for a, b, r1, r2 in pose["tail"]:
        d_fur = smin(d_fur, sd_round_cone(p, a.astype(np.float32), b.astype(np.float32), r1, r2), k=0.05)

    hp = pose["head_pos"]
    if pet == "capybara":
        # Cute blocky-rounded Capybara head + long chill snout + tiny round ears + orange tangerine on top!
        d_head = sd_ellipsoid(p, hp, np.array([0.30, 0.27, 0.36], dtype=np.float32))
        d_head = smin(d_head, sd_ellipsoid(p, hp + np.array([0.0, -0.04, 0.26], dtype=np.float32), np.array([0.21, 0.18, 0.22], dtype=np.float32)), k=0.08)
        for side in (-1.0, 1.0):
            d_head = smin(d_head, sd_sphere(p, hp + np.array([side * 0.22, 0.24, -0.08], dtype=np.float32), 0.085), k=0.04)
        # Signature tangerine orange + tiny green leaf on top of Capybara's head!
        d_orange = sd_ellipsoid(p, hp + np.array([0.0, 0.36, 0.02], dtype=np.float32), np.array([0.13, 0.11, 0.13], dtype=np.float32))
        d_fur = smin(d_fur, d_head, k=0.085)
        d_fur = np.minimum(d_fur, d_orange)
    elif pet == "panda":
        # Chubby round Panda head + cute big round teddy ears + subtle 3D nose button!
        d_head = sd_ellipsoid(p, hp, np.array([0.36, 0.31, 0.32], dtype=np.float32))
        d_head = smin(d_head, sd_sphere(p, hp + np.array([0.0, -0.06, 0.22], dtype=np.float32), 0.16), k=0.08)
        d_head = smin(d_head, sd_sphere(p, hp + np.array([0.0, -0.06, 0.35], dtype=np.float32), 0.042), k=0.025)
        for side in (-1.0, 1.0):
            d_head = smin(d_head, sd_sphere(p, hp + np.array([side * 0.26, 0.27, -0.02], dtype=np.float32), 0.135), k=0.04)
        d_fur = smin(d_fur, d_head, k=0.085)
    else:
        # Cat or Shiba Inu head + tall pointed triangular ears + cute 3D nose button!
        d_head = sd_ellipsoid(p, hp, np.array([0.34, 0.29, 0.31], dtype=np.float32))
        snout_z = 0.26 if pet == "shiba" else 0.22
        nose_z = 0.39 if pet == "shiba" else 0.34
        d_head = smin(d_head, sd_sphere(p, hp + np.array([0.0, -0.06, snout_z], dtype=np.float32), 0.155), k=0.08)
        d_head = smin(d_head, sd_sphere(p, hp + np.array([0.0, -0.055, nose_z], dtype=np.float32), 0.036), k=0.022)
        et = pose["ear_tilt"]
        for side in (-1.0, 1.0):
            e_base = hp + np.array([side * 0.16, 0.14, 0.0], dtype=np.float32)
            e_tip = hp + np.array([side * 0.24, 0.53 - et * 0.4, -0.04 - et], dtype=np.float32)
            d_head = smin(d_head, sd_round_cone(p, e_base, e_tip, 0.152, 0.024), k=0.07)
        d_fur = smin(d_fur, d_head, k=0.085)

    # Eyes
    eye_y_scale = max(0.08, 1.0 - max(pose["blink"], pose["sleep_eye"]) * 0.90)
    if pet == "capybara":
        # Chill half-closed cute dark eyes on the sides of the snout
        eye_rad = np.array([0.065, 0.042 * eye_y_scale, 0.065], dtype=np.float32)
        e_l = hp + np.array([0.21, 0.05, 0.16], dtype=np.float32)
        e_r = hp + np.array([-0.21, 0.05, 0.16], dtype=np.float32)
    else:
        eye_rad = np.array([0.110, 0.110 * eye_y_scale, 0.072], dtype=np.float32)
        e_l = hp + np.array([0.132, 0.01, 0.228], dtype=np.float32)
        e_r = hp + np.array([-0.132, 0.01, 0.228], dtype=np.float32)
    d_eyes = np.minimum(sd_ellipsoid(p, e_l, eye_rad), sd_ellipsoid(p, e_r, eye_rad))

    return np.minimum(d_fur, d_eyes), d_fur, d_eyes


def compute_albedo_3d(skin_name, p, pose):
    hp = pose["head_pos"]
    rel_h = p - hp
    px, py, pz = p[..., 0], p[..., 1], p[..., 2]
    hx, hy, hz = rel_h[..., 0], rel_h[..., 1], rel_h[..., 2]

    in_ear_y = smoothstep(0.18, 0.28, hy) * (1.0 - smoothstep(0.42, 0.50, hy))
    in_ear_x = smoothstep(0.10, 0.15, np.abs(hx)) * (1.0 - smoothstep(0.24, 0.30, np.abs(hx)))
    inner_ear = in_ear_y * in_ear_x * smoothstep(0.01, 0.06, hz)

    nose_d = np.sqrt(hx * hx + (hy + 0.055) ** 2 + (hz - 0.34) ** 2)
    nose_mask = 1.0 - smoothstep(0.032, 0.052, nose_d)
    paw_socks = 1.0 - smoothstep(0.12, 0.19, py)

    chest_d = np.sqrt((px / 0.18) ** 2 + ((py - 0.38) / 0.24) ** 2 + ((pz - 0.24) / 0.18) ** 2)
    chest_bib = 1.0 - smoothstep(0.75, 1.10, chest_d)
    muzzle_d = np.sqrt((hx / 0.15) ** 2 + ((hy + 0.09) / 0.11) ** 2 + ((hz - 0.27) / 0.14) ** 2)
    muzzle_mask = 1.0 - smoothstep(0.75, 1.15, muzzle_d)

    tail_z = float(pose["body_a"][2]) - 0.18
    in_tail = smoothstep(tail_z + 0.06, tail_z - 0.14, pz)
    in_ears = smoothstep(0.14, 0.28, hy) * smoothstep(0.08, 0.16, np.abs(hx))

    shape = p.shape[:-1] + (3,)

    if skin_name == "black":
        alb = np.broadcast_to(np.array([22.0, 22.0, 28.0], dtype=np.float32), shape).copy()
        return alb, (238.0, 178.0, 28.0), (74.0, 48.0, 14.0)

    elif skin_name == "siamese":
        ivory = np.array([242.0, 232.0, 214.0], dtype=np.float32)
        toasted = np.array([216.0, 198.0, 174.0], dtype=np.float32)
        seal = np.array([62.0, 44.0, 36.0], dtype=np.float32)
        alb = np.broadcast_to(ivory, shape).copy()
        back_toast = smoothstep(0.35, 0.58, py) * (1.0 - smoothstep(0.0, 0.22, hy))
        alb = mix3(alb, toasted, back_toast * 0.55)
        mask_d = np.sqrt((hx / 0.24) ** 2 + ((hy + 0.03) / 0.19) ** 2 + ((hz - 0.24) / 0.20) ** 2)
        face_mask = 1.0 - smoothstep(0.62, 1.18, mask_d)
        point_mask = np.clip(np.maximum.reduce([face_mask, in_ears * 0.95, paw_socks * 0.92, in_tail * 0.92]), 0.0, 1.0)
        alb = mix3(alb, seal, point_mask)
        alb = mix3(alb, np.array([42.0, 28.0, 24.0], dtype=np.float32), nose_mask * 0.85)
        return alb, (108.0, 206.0, 255.0), (36.0, 96.0, 152.0)

    elif skin_name == "orange":
        ginger = np.array([236.0, 142.0, 56.0], dtype=np.float32)
        stripe_col = np.array([186.0, 88.0, 26.0], dtype=np.float32)
        cream = np.array([252.0, 245.0, 234.0], dtype=np.float32)
        pink = np.array([245.0, 168.0, 180.0], dtype=np.float32)
        alb = np.broadcast_to(ginger, shape).copy()
        body_stripes = smoothstep(0.45, 0.85, np.sin(pz * 20.0 + np.abs(px) * 4.0)) * smoothstep(0.28, 0.48, py)
        tail_rings = smoothstep(0.35, 0.80, np.sin(pz * 26.0 + py * 14.0)) * in_tail
        forehead_m = smoothstep(0.45, 0.85, np.cos(hx * 28.0)) * smoothstep(0.08, 0.22, hy) * smoothstep(0.05, 0.20, hz)
        stripes = np.clip(np.maximum.reduce([body_stripes * 0.65, tail_rings * 0.85, forehead_m * 0.55]), 0.0, 1.0)
        alb = mix3(alb, stripe_col, stripes)
        alb = mix3(alb, cream, np.clip(np.maximum.reduce([chest_bib, muzzle_mask, paw_socks]), 0.0, 1.0))
        alb = mix3(alb, pink, inner_ear * 0.82)
        alb = mix3(alb, np.array([242.0, 132.0, 148.0], dtype=np.float32), nose_mask)
        return alb, (236.0, 170.0, 42.0), (84.0, 48.0, 14.0)

    elif skin_name == "white":
        milk = np.array([248.0, 243.0, 236.0], dtype=np.float32)
        peach = np.array([234.0, 152.0, 82.0], dtype=np.float32)
        mocha = np.array([82.0, 62.0, 56.0], dtype=np.float32)
        pink = np.array([250.0, 174.0, 188.0], dtype=np.float32)
        alb = np.broadcast_to(milk, shape).copy()
        p1 = 1.0 - smoothstep(0.18, 0.28, np.sqrt((hx - 0.16) ** 2 + (hy - 0.24) ** 2 + (hz - 0.02) ** 2))
        p2 = 1.0 - smoothstep(0.16, 0.26, np.sqrt((hx + 0.18) ** 2 + (hy - 0.26) ** 2 + (hz + 0.02) ** 2))
        p3 = 1.0 - smoothstep(0.20, 0.30, np.sqrt((px + 0.14) ** 2 + (py - 0.42) ** 2 + (pz + 0.18) ** 2))
        p4 = 1.0 - smoothstep(0.16, 0.26, np.sqrt((px - 0.12) ** 2 + (py - 0.36) ** 2 + (pz + 0.26) ** 2))
        alb = mix3(alb, peach, np.clip(np.maximum(p1, p4), 0.0, 1.0))
        alb = mix3(alb, mocha, np.clip(np.maximum(p2, p3), 0.0, 1.0))
        alb = mix3(alb, peach, in_tail * 0.75)
        alb = mix3(alb, pink, inner_ear * 0.85)
        alb = mix3(alb, np.array([244.0, 136.0, 156.0], dtype=np.float32), nose_mask)
        return alb, (228.0, 166.0, 54.0), (82.0, 50.0, 16.0)

    elif skin_name == "gray":
        silver = np.array([144.0, 154.0, 172.0], dtype=np.float32)
        dark_slate = np.array([98.0, 108.0, 126.0], dtype=np.float32)
        snow = np.array([246.0, 246.0, 250.0], dtype=np.float32)
        pink = np.array([232.0, 166.0, 178.0], dtype=np.float32)
        alb = np.broadcast_to(silver, shape).copy()
        alb = mix3(alb, dark_slate, np.clip(np.maximum(in_ears * 0.55, in_tail * 0.65), 0.0, 1.0))
        alb = mix3(alb, snow, np.clip(np.maximum.reduce([chest_bib, muzzle_mask * 0.92, paw_socks]), 0.0, 1.0))
        alb = mix3(alb, pink, inner_ear * 0.75)
        alb = mix3(alb, np.array([224.0, 138.0, 152.0], dtype=np.float32), nose_mask)
        return alb, (242.0, 162.0, 44.0), (98.0, 56.0, 16.0)

    elif skin_name == "shiba":
        # Adorable Shiba Inu: warm golden-tan back + big creamy-white cheeks/muzzle/chest/paws + little white eyebrow dots + dark nose!
        tan = np.array([224.0, 148.0, 72.0], dtype=np.float32)
        cream = np.array([252.0, 246.0, 234.0], dtype=np.float32)
        cheeks = 1.0 - smoothstep(0.68, 1.08, np.sqrt((hx / 0.28) ** 2 + ((hy + 0.12) / 0.16) ** 2 + ((hz - 0.20) / 0.22) ** 2))
        brows = 1.0 - smoothstep(0.035, 0.060, np.sqrt((np.abs(hx) - 0.11) ** 2 + (hy - 0.15) ** 2 + (hz - 0.24) ** 2))
        alb = np.broadcast_to(tan, shape).copy()
        alb = mix3(alb, cream, np.clip(np.maximum.reduce([cheeks, chest_bib, paw_socks, brows * 0.95]), 0.0, 1.0))
        alb = mix3(alb, np.array([244.0, 180.0, 178.0], dtype=np.float32), inner_ear * 0.75)
        shiba_nose = 1.0 - smoothstep(0.042, 0.065, np.sqrt(hx * hx + (hy + 0.055) ** 2 + (hz - 0.39) ** 2))
        alb = mix3(alb, np.array([32.0, 26.0, 28.0], dtype=np.float32), shiba_nose)
        return alb, (124.0, 78.0, 42.0), (42.0, 26.0, 16.0)

    elif skin_name == "panda":
        # Chubby Giant Panda: snowy white round belly + SOLID velvety black round ears, cute oval eye patches, black arms/shoulders/legs & black nose!
        snow = np.array([250.0, 250.0, 252.0], dtype=np.float32)
        blk = np.array([24.0, 24.0, 30.0], dtype=np.float32)
        alb = np.broadcast_to(snow, shape).copy()
        # Solid jet-black round ears (radius covers full 0.135 ear sphere!)
        ear_blk = 1.0 - smoothstep(0.155, 0.195, np.minimum(
            np.sqrt((hx - 0.26) ** 2 + (hy - 0.27) ** 2 + (hz + 0.02) ** 2),
            np.sqrt((hx + 0.26) ** 2 + (hy - 0.27) ** 2 + (hz + 0.02) ** 2),
        ))
        # Cute angled oval panda eye patches
        eye_patch = 1.0 - smoothstep(0.125, 0.165, np.minimum(
            np.sqrt(((hx - 0.145) / 1.05) ** 2 + ((hy + 0.01) / 1.25) ** 2 + (hz - 0.23) ** 2),
            np.sqrt(((hx + 0.145) / 1.05) ** 2 + ((hy + 0.01) / 1.25) ** 2 + (hz - 0.23) ** 2),
        ))
        # Keep front belly snowy white; color outer arms/legs & upper shoulder saddle black!
        belly_white = (1.0 - smoothstep(0.10, 0.18, np.abs(px))) * smoothstep(0.14, 0.24, py) * (1.0 - smoothstep(0.46, 0.56, py)) * smoothstep(0.02, 0.14, pz)
        legs_and_arms = smoothstep(0.11, 0.18, np.abs(px)) * (1.0 - smoothstep(0.50, 0.60, py))
        lower_feet = 1.0 - smoothstep(0.12, 0.19, py)
        upper_saddle = smoothstep(0.44, 0.54, py) * (1.0 - smoothstep(0.58, 0.66, py)) * (1.0 - smoothstep(0.10, 0.20, hy + 0.25))
        body_blk = np.clip(np.maximum.reduce([legs_and_arms, lower_feet, upper_saddle]) * (1.0 - belly_white), 0.0, 1.0)
        panda_nose = 1.0 - smoothstep(0.042, 0.064, np.sqrt(hx * hx + (hy + 0.06) ** 2 + (hz - 0.35) ** 2))
        alb = mix3(alb, blk, np.clip(np.maximum.reduce([ear_blk, eye_patch, body_blk, panda_nose]), 0.0, 1.0))
        return alb, (108.0, 74.0, 44.0), (24.0, 20.0, 24.0)

    else:  # "capybara" -> Warm cocoa-brown Capybara with bright orange tangerine on its head!
        cocoa = np.array([152.0, 108.0, 76.0], dtype=np.float32)
        dark_snout = np.array([98.0, 68.0, 48.0], dtype=np.float32)
        tangerine = np.array([248.0, 142.0, 32.0], dtype=np.float32)
        leaf = np.array([76.0, 168.0, 68.0], dtype=np.float32)
        alb = np.broadcast_to(cocoa, shape).copy()
        snout_m = 1.0 - smoothstep(0.16, 0.26, np.sqrt((hx / 1.1) ** 2 + (hy + 0.04) ** 2 + (hz - 0.36) ** 2))
        alb = mix3(alb, dark_snout, np.clip(np.maximum(snout_m * 0.65, paw_socks * 0.45), 0.0, 1.0))
        # Bright orange tangerine sitting on top of head!
        on_orange = 1.0 - smoothstep(0.11, 0.14, np.sqrt((hx / 1.05) ** 2 + ((hy - 0.36) / 0.90) ** 2 + (hz - 0.02) ** 2))
        on_leaf = 1.0 - smoothstep(0.045, 0.065, np.sqrt((hx - 0.04) ** 2 + (hy - 0.47) ** 2 + (hz - 0.02) ** 2))
        alb = mix3(alb, tangerine, on_orange)
        alb = mix3(alb, leaf, on_leaf)
        return alb, (48.0, 34.0, 26.0), (24.0, 18.0, 16.0)


def render_frame(skin_name, state, t, yaw_deg, res=144, out_size=128):
    pose = make_pose(state, t, pet=skin_name)

    # True 3D Perspective Camera at 24 deg elevation for authentic depth & foreshortening!
    elev = math.radians(24.0)
    cam_az = math.radians(90.0 - yaw_deg)
    cam_dir = np.array([
        math.sin(cam_az) * math.cos(elev),
        math.sin(elev),
        math.cos(cam_az) * math.cos(elev),
    ], dtype=np.float32)
    target = np.array([0.0, 0.44, 0.02], dtype=np.float32)
    cam_dist = 3.55
    ro_center = target + cam_dir * cam_dist

    forward = -cam_dir
    right = np.cross(forward, np.array([0.0, 1.0, 0.0], dtype=np.float32))
    right /= (np.linalg.norm(right) + 1e-8)
    up = np.cross(right, forward)

    coords = np.linspace(-1.0, 1.0, res, dtype=np.float32)
    gx, gy = np.meshgrid(coords, -coords)
    # Perspective rays diverging from camera origin (focal = 2.85 -> rich 3D depth without fish-eye distortion!)
    focal = 2.85
    rd = forward[None, None, :] * focal + gx[..., None] * right + gy[..., None] * up
    rd /= (np.linalg.norm(rd, axis=-1, keepdims=True) + 1e-8)
    ro = np.broadcast_to(ro_center, rd.shape).copy()

    t_ray = np.full((res, res), 1.5, dtype=np.float32)
    hit = np.zeros((res, res), dtype=bool)
    escaped = np.zeros((res, res), dtype=bool)
    for _ in range(26):
        active = (~hit) & (~escaped)
        if not np.any(active):
            break
        p_act = ro[active] + rd[active] * t_ray[active, None]
        d_tot, _, _ = eval_scene(p_act, pose, pet=skin_name)
        new_hit = d_tot < 0.004
        new_t = t_ray[active] + np.maximum(d_tot, 0.004)
        new_esc = (~new_hit) & (new_t > 5.8)
        hit_idx = np.flatnonzero(active)
        hit.ravel()[hit_idx[new_hit]] = True
        escaped.ravel()[hit_idx[new_esc]] = True
        t_ray.ravel()[hit_idx[~new_hit]] = new_t[~new_hit]

    p_hit = ro + rd * t_ray[..., None]
    _, d_fur, d_eyes = eval_scene(p_hit, pose, pet=skin_name)
    is_eye = hit & (d_eyes <= d_fur + 0.003)

    eps = 0.004
    n = np.zeros_like(p_hit)
    ao = np.ones((res, res), dtype=np.float32)
    if np.any(hit):
        ph = p_hit[hit]
        dx = eval_scene(ph + np.array([eps, 0, 0], dtype=np.float32), pose, pet=skin_name)[0] - eval_scene(ph - np.array([eps, 0, 0], dtype=np.float32), pose, pet=skin_name)[0]
        dy = eval_scene(ph + np.array([0, eps, 0], dtype=np.float32), pose, pet=skin_name)[0] - eval_scene(ph - np.array([0, eps, 0], dtype=np.float32), pose, pet=skin_name)[0]
        dz = eval_scene(ph + np.array([0, 0, eps], dtype=np.float32), pose, pet=skin_name)[0] - eval_scene(ph - np.array([0, 0, eps], dtype=np.float32), pose, pet=skin_name)[0]
        nv = np.stack([dx, dy, dz], axis=-1)
        nv /= (np.linalg.norm(nv, axis=-1, keepdims=True) + 1e-8)
        n[hit] = nv

        # 3-tap 3D Ambient Occlusion (lush soft shadows under chin, ears, belly & legs!)
        occ = np.zeros(ph.shape[0], dtype=np.float32)
        for step_d, weight in ((0.045, 0.45), (0.11, 0.35), (0.22, 0.20)):
            d_ao = eval_scene(ph + nv * step_d, pose, pet=skin_name)[0]
            occ += np.clip((step_d - d_ao) / step_d, 0.0, 1.0) * weight
        ao[hit] = np.clip(1.0 - occ * 0.72, 0.32, 1.0)

    l_key = (-forward * 0.50 + up * 0.74 - right * 0.44)
    l_key /= np.linalg.norm(l_key)
    l_fill = (-forward * 0.28 + up * 0.30 + right * 0.90)
    l_fill /= np.linalg.norm(l_fill)
    view_dir = -rd

    ndotl = np.clip(np.sum(n * l_key, axis=-1), 0.0, 1.0)
    ndotf = np.clip(np.sum(n * l_fill, axis=-1), 0.0, 1.0)
    # Soft wrap-diffuse + warm bounce light + plush velvet sheen for toy-like 3D fur!
    wrap_key = np.clip((np.sum(n * l_key, axis=-1) + 0.22) / 1.22, 0.0, 1.0)
    bounce_l = np.clip(-n[..., 1], 0.0, 1.0) * 0.16
    fresnel = np.power(np.clip(1.0 - np.sum(n * view_dir, axis=-1), 0.0, 1.0), 2.3)
    velvet = np.power(np.clip(1.0 - np.sum(n * view_dir, axis=-1), 0.0, 1.0), 1.6) * (0.35 + 0.65 * wrap_key)
    half_v = l_key + view_dir
    half_v /= (np.linalg.norm(half_v, axis=-1, keepdims=True) + 1e-8)
    spec = np.power(np.clip(np.sum(n * half_v, axis=-1), 0.0, 1.0), 26.0)
    eye_spec = np.power(np.clip(np.sum(n * half_v, axis=-1), 0.0, 1.0), 42.0)

    alb, iris_rgb, iris_rim_rgb = compute_albedo_3d(skin_name, p_hit, pose)

    if skin_name == "black":
        # Plush 3D jet-black velvet with AO crevice depth + warm bounce + velvety rim!
        fur_rgb = np.stack([
            (7.0 + wrap_key * 25.0 + ndotf * 10.0 + bounce_l * 24.0) * ao + fresnel * 34.0 + velvet * 10.0 + spec * 14.0,
            (7.0 + wrap_key * 26.0 + ndotf * 11.0 + bounce_l * 22.0) * ao + fresnel * 36.0 + velvet * 11.0 + spec * 14.0,
            (10.0 + wrap_key * 32.0 + ndotf * 15.0 + bounce_l * 20.0) * ao + fresnel * 44.0 + velvet * 14.0 + spec * 18.0,
        ], axis=-1)
    else:
        shade = (0.46 + wrap_key * 0.48 + ndotf * 0.14 + bounce_l) * ao
        rim_term = (-fresnel * 0.14 + velvet * 0.04) if skin_name in ("white", "siamese", "panda") else (fresnel * 0.10 + velvet * 0.08)
        fur_rgb = alb * (shade + rim_term)[..., None] + (spec * 13.0)[..., None]

    hp = pose["head_pos"]
    e_l = hp + np.array([0.132, 0.01, 0.228], dtype=np.float32)
    e_r = hp + np.array([-0.132, 0.01, 0.228], dtype=np.float32)
    dl = p_hit - e_l
    dr = p_hit - e_r
    de = np.where((np.sum(dl * dl, axis=-1) < np.sum(dr * dr, axis=-1))[..., None], dl, dr)
    eye_r2 = np.sqrt((de[..., 0] / 0.110) ** 2 + (de[..., 1] / 0.110) ** 2)
    eye_v = np.clip((de[..., 1] / 0.110) * 0.5 + 0.5, 0.0, 1.0)

    # Pixar-style glossy gradient iris: brow shadow on top + luminous lower crescent + twin catchlights!
    in_pupil = eye_r2 < 0.56
    in_rim = eye_r2 > 0.86
    sp1 = ((de[..., 0] + 0.034) / 0.031) ** 2 + ((de[..., 1] - 0.036) / 0.031) ** 2
    sp2 = ((de[..., 0] - 0.032) / 0.016) ** 2 + ((de[..., 1] + 0.034) / 0.016) ** 2
    in_sparkle = (sp1 < 1.0) | (sp2 < 1.0)

    brow_shade = 0.62 + 0.38 * (1.0 - smoothstep(0.45, 0.96, eye_v))
    lower_glow = smoothstep(0.55, 0.08, eye_v) * smoothstep(0.46, 0.84, eye_r2) * 0.36
    iris_r = np.where(in_rim, iris_rim_rgb[0], iris_rgb[0] * (brow_shade + lower_glow) + ndotl * 14.0 + eye_spec * 48.0)
    iris_g = np.where(in_rim, iris_rim_rgb[1], iris_rgb[1] * (brow_shade + lower_glow) + ndotl * 14.0 + eye_spec * 48.0)
    iris_b = np.where(in_rim, iris_rim_rgb[2], iris_rgb[2] * (brow_shade + lower_glow) + ndotl * 10.0 + eye_spec * 44.0)

    eye_r = np.where(in_sparkle, 255.0, np.where(in_pupil, 16.0 + eye_spec * 40.0, iris_r))
    eye_g = np.where(in_sparkle, 255.0, np.where(in_pupil, 15.0 + eye_spec * 40.0, iris_g))
    eye_b = np.where(in_sparkle, 255.0, np.where(in_pupil, 22.0 + eye_spec * 45.0, iris_b))

    col_r = np.where(is_eye, eye_r, fur_rgb[..., 0])
    col_g = np.where(is_eye, eye_g, fur_rgb[..., 1])
    col_b = np.where(is_eye, eye_b, fur_rgb[..., 2])

    # Grounded dual-layer contact shadow (tight paw contact + soft ambient ground shadow)
    t_floor = -ro[..., 1] / (rd[..., 1] - 1e-8)
    p_floor = ro + rd * t_floor[..., None]
    p_sh_near = p_floor.copy()
    p_sh_near[..., 1] = 0.08
    p_sh_soft = p_floor.copy()
    p_sh_soft[..., 1] = 0.24
    d_sh_near, _, _ = eval_scene(p_sh_near, pose, pet=skin_name)
    d_sh_soft, _, _ = eval_scene(p_sh_soft, pose, pet=skin_name)
    sh_near = np.clip((0.16 - d_sh_near) / 0.24, 0.0, 1.0)
    sh_soft = np.clip((0.30 - d_sh_soft) / 0.44, 0.0, 1.0)
    sh_alpha = (sh_near * sh_near) * 0.24 + (sh_soft * sh_soft) * 0.20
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
    FRAME_SZ = 128
    RENDER_MAIN = 180
    RENDER_SEC = 160
    # 16 ultra-smooth 360-deg directions (every 22.5 deg!) x FULL 8 frames/cycle on all states!
    yaws16 = [i * 22.5 for i in range(16)]
    yaws8  = [i * 45.0 for i in range(8)]
    # Total 104 rows x 8 cols = 832 frames/pet:
    #   0..15: walk (16x8)
    #  16..31: pounce (16x8)
    #  32..47: sit (16x8)
    #  48..55: loaf (8x8)
    #  56..71: swat (16x8)
    #  72..79: stretch (8x8)
    #  80..87: groom (8x8)
    #  88..95: roll (8x8)
    #  96..103: dizzy (8x8)
    atlas = Image.new("RGBA", (8 * FRAME_SZ, 104 * FRAME_SZ), (0, 0, 0, 0))
    jobs = []
    for r, yaw in enumerate(yaws16):
        for c in range(8): jobs.append((skin_name, "walk", c / 8.0, yaw, RENDER_MAIN, FRAME_SZ, r, c))
    for r, yaw in enumerate(yaws16):
        for c in range(8): jobs.append((skin_name, "pounce", (c + 0.5) / 8.0, yaw, RENDER_MAIN, FRAME_SZ, 16 + r, c))
    for r, yaw in enumerate(yaws16):
        for c in range(8): jobs.append((skin_name, "sit", c / 8.0, yaw, RENDER_MAIN, FRAME_SZ, 32 + r, c))
    for r, yaw in enumerate(yaws8):
        for c in range(8): jobs.append((skin_name, "loaf", c / 8.0, yaw, RENDER_SEC, FRAME_SZ, 48 + r, c))
    for r, yaw in enumerate(yaws16):
        for c in range(8): jobs.append((skin_name, "swat", (c + 0.5) / 8.0, yaw, RENDER_MAIN, FRAME_SZ, 56 + r, c))
    for r, yaw in enumerate(yaws8):
        for c in range(8): jobs.append((skin_name, "stretch", (c + 0.5) / 8.0, yaw, RENDER_SEC, FRAME_SZ, 72 + r, c))
    for r, yaw in enumerate(yaws8):
        for c in range(8): jobs.append((skin_name, "groom", c / 8.0, yaw, RENDER_SEC, FRAME_SZ, 80 + r, c))
    for r, yaw in enumerate(yaws8):
        for c in range(8): jobs.append((skin_name, "roll", c / 8.0, yaw, RENDER_SEC, FRAME_SZ, 88 + r, c))
    for r, yaw in enumerate(yaws8):
        for c in range(8): jobs.append((skin_name, "dizzy", c / 8.0, yaw, RENDER_SEC, FRAME_SZ, 96 + r, c))

    for r, c, f in ex.map(_job, jobs, chunksize=8):
        atlas.paste(f, (c * FRAME_SZ, r * FRAME_SZ))
    atlas.save(out_path, optimize=True)
    print(f"Saved {os.path.basename(out_path)} ({len(jobs)} frames @ 128px, 180px AA + Pixar Eyes + 8-col) in {time.time() - t0:.1f}s", flush=True)


def render_preview():
    # High-res 5-cat preview
    audit5 = Image.new("RGBA", (920, 440), (246, 246, 248, 255))
    ad5 = ImageDraw.Draw(audit5)
    ad5.rectangle([0, 0, 920, 220], fill=(246, 246, 248, 255))
    ad5.rectangle([0, 220, 920, 440], fill=(32, 34, 42, 255))
    for i, (sk, label) in enumerate([
        ("black", "Black"), ("siamese", "Siamese"), ("orange", "Ginger Tabby"),
        ("white", "Calico Cream"), ("gray", "British Silver"),
    ]):
        x0 = 20 + i * 178
        audit5.alpha_composite(render_frame(sk, "sit",  0.1,  125, res=220, out_size=148), (x0, 24))
        ad5.text((x0 + 28, 184), label, fill=(40, 40, 48, 255))
        audit5.alpha_composite(render_frame(sk, "walk", 0.25, 135, res=220, out_size=148), (x0, 244))
    audit5.save(os.path.join(OUT_DIR, "audit-5skins-v2.png"))

    # High-res new pets + Scroll/Dizzy preview
    audit = Image.new("RGBA", (960, 440), (246, 246, 248, 255))
    ad = ImageDraw.Draw(audit)
    ad.rectangle([0, 0, 960, 220], fill=(246, 246, 248, 255))
    ad.rectangle([0, 220, 960, 440], fill=(32, 34, 42, 255))
    samples = [
        ("Shiba Inu",    render_frame("shiba",    "sit",   0.1,  125, res=220, out_size=142)),
        ("Panda",        render_frame("panda",    "sit",   0.1,  125, res=220, out_size=142)),
        ("Capybara",     render_frame("capybara", "sit",   0.1,  125, res=220, out_size=142)),
        ("Scroll Roll",  render_frame("black",    "roll",  0.35, 135, res=220, out_size=142)),
        ("Shake Dizzy!", render_frame("black",    "dizzy", 0.25, 120, res=220, out_size=142)),
    ]
    for i, (label, img) in enumerate(samples):
        x0 = 24 + i * 186
        audit.alpha_composite(img, (x0, 26))
        ad.text((x0 + 32, 182), label, fill=(40, 40, 48, 255))
        audit.alpha_composite(img, (x0, 248))
    audit.save(os.path.join(OUT_DIR, "audit-newpets.png"))
    print("Saved ultra-smooth high-res previews!", flush=True)


def main():
    if "--preview" in sys.argv:
        render_preview()
        return
    t_all = time.time()
    render_preview()
    with ProcessPoolExecutor() as ex:
        for skin in ("black", "siamese", "orange", "white", "gray", "shiba", "panda", "capybara"):
            build_skin_atlas(skin, os.path.join(OUT_DIR, f"cat3d-{skin}.png"), ex)
    print(f"All 8 pets done in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
