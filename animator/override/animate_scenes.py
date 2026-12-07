"""Animate the 3 Teto plates into 450 frames (15 s @ 30 fps) for the Override proof.

Per scene (closed-form in t, numpy/cv2 remap — same machinery family as the
Lucky Bon Bon living-scene renderer):
  * hair/drill sway: red-mask mesh warp, amplitude weighted root->tip,
    phase lag along the hair length, gust envelope swelling on the song's
    downbeats (bar grid from analysis/audio.json).
  * blink: vertical remap squeeze inside hand-set eye boxes.
  * breathing: subtle fg scale/bob.
  * camera: slow push/pan, fg moves more than the blurred bg (parallax).
  * plate life: warm light wash breathing + downbeat pulse, drifting
    sparkle motes and a few soft petals.
Scenes crossfade over 0.4 s (weights in local time). Output JPEG sequence to
project/assets/anim/f_%04d.jpg, frame n = song time 44.94 + n/30.
"""
import json
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = "/home/hatch/workspace/override"
W, H = 1920, 1080
FPS = 30
NFRAMES = 450
W0 = 44.94  # window start (song seconds)
OUT = f"{ROOT}/project/assets/anim"
os.makedirs(OUT, exist_ok=True)

audio = json.load(open(f"{ROOT}/project/analysis/audio.json"))
DOWNBEATS = [d for d in audio["downbeats"] if W0 - 0.6 <= d <= W0 + 15.6]


def gust(ts):
    """Wind envelope at song time ts: slow base + swells on downbeats."""
    g = 0.38 + 0.18 * math.sin(2 * math.pi * (ts - W0) / 7.3)
    for db in DOWNBEATS:
        d = ts - db
        g += 0.85 * math.exp(-(d * d) / (2 * 0.24**2))
    return min(g, 1.25)


# ---------------------------------------------------------------- scene config
# boxes are plate coords (x0, y0, x1, y1). hair zones: (box, root_y, tip_y, max_w)
SCENES = {
    "cheek": {
        "span": (0.0, 5.0),
        "hair_zones": [
            ((330, 200, 620, 720), 210, 700, 1.0),    # left drill
            ((1290, 200, 1600, 720), 210, 700, 1.0),  # right drill
            ((560, 0, 1480, 560), 10, 560, 0.40),     # top hair mass
        ],
        "eyes": [((605, 515, 795, 615), 0.50), ((1065, 515, 1265, 615), 0.50)],
        "blinks": [1.30, 3.90],
        "cam": dict(z0=1.00, z1=1.065, x0=0, x1=16, y0=0, y1=-6),
    },
    "cook": {
        "span": (5.0, 10.0),
        "hair_zones": [
            ((600, 330, 840, 990), 340, 970, 0.9),    # left drill mass
            ((1150, 170, 1440, 990), 190, 960, 1.0),  # right drill + tail
            ((640, 0, 1300, 470), 10, 470, 0.40),     # top hair mass
        ],
        "eyes": [((815, 390, 945, 470), 0.80), ((1025, 390, 1165, 470), 0.80)],
        "blinks": [0.80, 2.60, 4.40],
        "cam": dict(z0=1.02, z1=1.075, x0=-16, x1=12, y0=0, y1=-4),
    },
    "blush": {
        "span": (10.0, 15.0),
        "hair_zones": [
            ((530, 230, 810, 800), 250, 780, 1.0),    # left drill
            ((1130, 230, 1420, 800), 250, 780, 1.0),  # right drill
            ((700, 0, 1250, 520), 10, 520, 0.40),     # top hair mass
        ],
        "eyes": [((855, 505, 1025, 600), 0.85), ((1115, 505, 1295, 600), 0.85)],
        "blinks": [1.70, 4.10],
        "cam": dict(z0=1.03, z1=1.095, x0=0, x1=-8, y0=4, y1=-10),
    },
}


def hair_maps(name, cfg, fg_rgb, bbox):
    """Return (weight, lag) float32 maps over the fg crop."""
    x0, y0, x1, y1 = bbox
    crop = fg_rgb[y0:y1, x0:x1]
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = (((hh <= 12) | (hh >= 168)) & (ss >= 58) & (vv >= 42)).astype(np.uint8)
    red = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8), iterations=2)
    # keep only components touching a hair zone
    n, lab = cv2.connectedComponents(red)
    keep = np.zeros(n, bool)
    ch, cw = red.shape
    for (bx0, by0, bx1, by1), *_ in cfg["hair_zones"]:
        zx0, zy0 = max(0, bx0 - x0), max(0, by0 - y0)
        zx1, zy1 = min(cw, bx1 - x0), min(ch, by1 - y0)
        ids = np.unique(lab[zy0:zy1, zx0:zx1])
        keep[ids] = True
    keep[0] = False
    mask = keep[lab].astype(np.float32)
    # weight + lag: max over zones of vertical root->tip gradient
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    weight = np.zeros_like(mask)
    lag = np.zeros_like(mask)
    for (bx0, by0, bx1, by1), ry, ty, mw in cfg["hair_zones"]:
        zone = ((xx >= bx0 - x0) & (xx <= bx1 - x0) & (yy >= by0 - y0) & (yy <= by1 - y0)).astype(np.float32)
        grad = np.clip((yy - (ry - y0)) / max(1.0, (ty - ry)), 0, 1)
        w = zone * grad * mw
        lag = np.where(w > weight, (yy - (ry - y0)) * 0.006, lag)
        weight = np.maximum(weight, w)
    weight *= mask
    weight = cv2.GaussianBlur(weight, (0, 0), 2.0)
    lag = cv2.GaussianBlur(lag * (weight > 0), (0, 0), 2.0)
    return weight, lag


def blink_k(tl, blinks, amp):
    k = 1.0
    for b in blinks:
        u = (tl - b) / 0.16
        if 0.0 <= u <= 1.0:
            k = min(k, 1.0 - amp * math.sin(math.pi * u))
    return k


class Scene:
    def __init__(self, name, cfg):
        self.name, self.cfg = name, cfg
        self.bg = cv2.cvtColor(cv2.imread(f"{ROOT}/plates/bg_{name}.png"), cv2.COLOR_BGR2RGB)
        fg = Image.open(f"{ROOT}/plates/fg_{name}.png")  # RGBA full plate
        self.fg_rgba = np.asarray(fg)
        alpha = self.fg_rgba[..., 3]
        ys, xs = np.where(alpha > 10)
        self.bbox = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        x0, y0, x1, y1 = self.bbox
        self.crop = self.fg_rgba[y0:y1, x0:x1].copy()
        self.weight, self.lag = hair_maps(name, cfg, self.fg_rgba[..., :3], self.bbox)
        ch, cw = self.crop.shape[:2]
        gx, gy = np.meshgrid(np.arange(cw, dtype=np.float32), np.arange(ch, dtype=np.float32))
        self.gx, self.gy = gx, gy
        # soft shadow layer (plate-size), same recipe as build_plates
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([x0 + 14, y0 + 18, x1 + 14, y1 + 18], fill=(30, 10, 20, 130))
        self.shadow = np.asarray(sh.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(18)))

    def render(self, tl, ts):
        cfg = self.cfg
        g = gust(ts)
        # ---- hair sway remap on the fg crop
        ph = 2 * math.pi * tl / 3.7
        amp = (4.5 + 8.0 * g)
        dx = (amp * self.weight * np.sin(ph - self.lag)).astype(np.float32)
        dy = (0.35 * amp * self.weight * np.sin(ph - self.lag - 0.9)).astype(np.float32)
        warped = cv2.remap(self.crop, self.gx - dx, self.gy - dy,
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # ---- blink (remap squeeze inside eye boxes)
        x0, y0, x1, y1 = self.bbox
        for (ex0, ey0, ex1, ey1), bamp in cfg["eyes"]:
            k = blink_k(tl, cfg["blinks"], bamp)
            if k >= 0.999:
                continue
            bx0, by0, bx1, by1 = ex0 - x0, ey0 - y0, ex1 - x0, ey1 - y0
            sub = warped[by0:by1, bx0:bx1]
            sh_, sw_ = sub.shape[:2]
            cy = sh_ / 2.0
            rows = np.arange(sh_, dtype=np.float32)
            src_y = cy + (rows - cy) / max(k, 0.18)
            soft = np.sin(np.pi * (rows + 0.5) / sh_) ** 0.7  # feather top/bottom
            src_y = rows + (src_y - rows) * soft
            mx = np.tile(np.arange(sw_, dtype=np.float32), (sh_, 1))
            my = np.tile(src_y[:, None], (1, sw_)).astype(np.float32)
            warped[by0:by1, bx0:bx1] = cv2.remap(sub, mx, my, cv2.INTER_LINEAR,
                                                 borderMode=cv2.BORDER_REPLICATE)
        # ---- breathing + camera on fg, parallax on bg
        s0, s1 = cfg["span"]
        u = min(1.0, max(0.0, (tl - s0) / (s1 - s0)))
        ue = u * u * (3 - 2 * u)
        cam = cfg["cam"]
        zoom = cam["z0"] + (cam["z1"] - cam["z0"]) * ue
        tx = cam["x0"] + (cam["x1"] - cam["x0"]) * ue
        ty = cam["y0"] + (cam["y1"] - cam["y0"]) * ue
        breath = 1.0 + 0.0045 * math.sin(2 * math.pi * tl / 3.1)
        bob = 1.1 * math.sin(2 * math.pi * tl / 3.1 - 0.4)
        sf = zoom * breath
        # bg: gentler zoom, 0.35x translation
        zb = 1.0 + (zoom - 1.0) * 0.5
        mb = np.float32([[zb, 0, W / 2 * (1 - zb) + tx * 0.35], [0, zb, H / 2 * (1 - zb) + ty * 0.35]])
        frame = cv2.warpAffine(self.bg, mb, (W, H), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)
        frame = Image.fromarray(frame).convert("RGBA")
        # shadow at half the fg translation
        sh = Image.fromarray(self.shadow).transform(
            (W, H), Image.AFFINE, (1, 0, -(tx * 0.5), 0, 1, -(ty * 0.5 + bob * 0.5)))
        frame.alpha_composite(sh)
        # fg crop scaled by sf about plate centre, then pasted
        ch, cw = warped.shape[:2]
        nw, nh = max(1, round(cw * sf)), max(1, round(ch * sf))
        fg_big = Image.fromarray(warped).resize((nw, nh), Image.LANCZOS)
        cx, cy = W / 2, H / 2
        px = round(cx + sf * (x0 - cx) + tx)
        py = round(cy + sf * (y0 - cy) + ty + bob)
        frame.alpha_composite(fg_big, (px, py))
        return frame.convert("RGB"), g


# ---------------------------------------------------------------- particles
rng = np.random.default_rng(1206)
MOTES = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(14, 42),
          rng.uniform(0, 6.28), rng.uniform(2.5, 5.5), rng.uniform(0.2, 0.6)) for _ in range(46)]
PETALS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(26, 60),
           rng.uniform(0, 6.28), rng.uniform(9, 15)) for _ in range(10)]


def draw_life(img, tl, g):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x0p, y0p, sp, ph, sz, al in MOTES:
        x = (x0p + sp * tl * (0.7 + 0.5 * g)) % (W + 60) - 30
        y = y0p + 16 * math.sin(tl * 0.55 + ph)
        tw = 0.5 + 0.5 * math.sin(tl * 2.1 + ph * 3.0)
        a = int(255 * al * (0.35 + 0.65 * tw))
        r = sz * 0.16
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 246, 220, a))
    for x0p, y0p, sp, ph, sz in PETALS:
        x = (x0p + sp * tl * (0.8 + 0.4 * g)) % (W + 120) - 60
        y = y0p + sp * 0.55 * tl % (H + 80) - 40 if False else (y0p + 22 * tl * 0.35 + 26 * math.sin(tl * 0.8 + ph)) % (H + 60) - 30
        rot = tl * 0.9 + ph
        rx, ry = sz * 0.5, sz * 0.30
        pts = []
        for sgn in (1, -1):
            for i in range(9):
                a_ = sgn * math.pi * i / 8
                pts.append((x + rx * math.cos(a_ + rot) * math.cos(rot) - ry * math.sin(a_ + rot) * math.sin(rot),
                            y + rx * math.cos(a_ + rot) * math.sin(rot) + ry * math.sin(a_ + rot) * math.cos(rot)))
        d.polygon(pts, fill=(255, 183, 213, 120))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    # warm light wash (breathing) + downbeat brightness pulse
    wash_a = 0.05 + 0.028 * math.sin(2 * math.pi * tl / 5.7) + 0.030 * g
    grad = np.linspace(1.0, 0.25, W, dtype=np.float32)[None, :, None]
    warm = np.zeros((H, W, 3), np.float32)
    warm[..., 0], warm[..., 1], warm[..., 2] = 255, 240, 214
    arr = np.asarray(img).astype(np.float32)
    arr = arr + warm * grad * (wash_a * 0.55)
    arr = np.clip(arr * (1.0 + 0.018 * g), 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def scene_weight(name, tl):
    s0, s1 = SCENES[name]["span"]
    fade = 0.4
    w = 1.0
    if tl < s0 - fade / 2 or tl > s1 + fade / 2:
        return 0.0
    if tl < s0 + fade / 2 and s0 > 0:
        u = (tl - (s0 - fade / 2)) / fade
        w = u * u * (3 - 2 * u)
    if tl > s1 - fade / 2 and s1 < 15.0:
        u = 1.0 - (tl - (s1 - fade / 2)) / fade
        w = min(w, u * u * (3 - 2 * u))
    return w


def main():
    scenes = {n: Scene(n, c) for n, c in SCENES.items()}
    for n in range(NFRAMES):
        tl = n / FPS
        ts = W0 + tl
        acc = None
        wsum = 0.0
        for name, sc in scenes.items():
            w = scene_weight(name, tl)
            if w <= 0:
                continue
            fr, g = sc.render(tl, ts)
            a = np.asarray(fr).astype(np.float32) * w
            acc = a if acc is None else acc + a
            wsum += w
        acc /= max(wsum, 1e-6)
        img = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8))
        img = draw_life(img, tl, gust(ts))
        img.save(f"{OUT}/f_{n:04d}.jpg", quality=90)
        if n % 60 == 0:
            print(f"frame {n}/{NFRAMES}", flush=True)
    print("done")


if __name__ == "__main__":
    main()
