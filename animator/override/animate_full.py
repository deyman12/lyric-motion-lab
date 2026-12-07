"""Animate all 13 plates into the full-song background sequence (4155 frames).

Generalisation of the proof's animate_scenes.py: a segment list (image,
song-time span, camera, hair zones, eye boxes, blink schedule) is rendered
with the same closed-form machinery — red-mask hair sway with root->tip lag,
blink remap, breathing, fg/bg parallax, sparkle motes + petals, warm wash,
gust envelope swelling on the song's 204 BPM downbeats (full grid).

Chorus 1 (44.94-59.94) is NOT re-rendered: the approved proof's frames are
copied 1:1 (engine frame k <-> proof frame k-1348). The blush continuation
(59.90-60.55) is rendered with the proof's own blush config and its local
time origin (44.94) so it is continuous with the proof's last frames.

Usage: python3 animate_full.py [f0 f1]   (frame range, default all)
Output: project/assets/animfull/f_%04d.jpg, frame n = song time n/30.
"""
import json
import math
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = "/home/hatch/workspace/override"
W, H = 1920, 1080
FPS = 30
NFRAMES = 4155
OUT = f"{ROOT}/project/assets/animfull"
os.makedirs(OUT, exist_ok=True)

audio = json.load(open(f"{ROOT}/project/analysis/audio.json"))
DOWNBEATS_ALL = audio["downbeats"]


def gust_full(ts):
    g = 0.38 + 0.18 * math.sin(2 * math.pi * ts / 7.3)
    for db in DOWNBEATS_ALL:
        d = ts - db
        if abs(d) < 1.2:
            g += 0.85 * math.exp(-(d * d) / (2 * 0.24**2))
    return min(g, 1.25)


DB_PROOF = [d for d in DOWNBEATS_ALL if 44.94 - 0.6 <= d <= 44.94 + 15.6 + 1.0]


def gust_proof(ts):
    g = 0.38 + 0.18 * math.sin(2 * math.pi * (ts - 44.94) / 7.3)
    for db in DB_PROOF:
        d = ts - db
        g += 0.85 * math.exp(-(d * d) / (2 * 0.24**2))
    return min(g, 1.25)


# ------------------------------------------------------------------ configs
PANEL_CFG = dict(
    hair_zones=[
        ((720, 5, 850, 520), 15, 500, 0.9),
        ((1040, 5, 1200, 520), 15, 500, 0.9),
        ((820, 5, 1060, 430), 10, 420, 0.4),
    ],
    eyes=[], blinks=[],
    cam=dict(z0=1.03, z1=1.12, x0=0, x1=6, y0=2, y1=-6),
)

CFG = {
    "loosehair": dict(
        hair_zones=[
            ((330, 20, 760, 700), 30, 690, 0.8),
            ((1080, 20, 1470, 720), 30, 710, 0.8),
            ((700, 10, 1150, 560), 20, 550, 0.35),
            ((690, 540, 870, 1075), 550, 1065, 0.9),
            ((950, 540, 1220, 1075), 550, 1065, 0.9),
        ],
        eyes=[((725, 420, 885, 545), 0.85), ((1045, 440, 1245, 570), 0.85)],
        blinks=[2.2, 5.8, 9.4],
        cam=dict(z0=1.00, z1=1.07, x0=0, x1=10, y0=0, y1=-5),
    ),
    "wink": dict(
        hair_zones=[
            ((610, 220, 810, 650), 240, 620, 1.0),
            ((1110, 140, 1310, 545), 160, 530, 1.0),
            ((790, 120, 1140, 420), 130, 420, 0.4),
        ],
        eyes=[((875, 370, 980, 430), 0.55)],
        blinks=[1.8, 5.2, 8.9, 12.6, 16.1],
        cam=dict(z0=1.01, z1=1.08, x0=-8, x1=8, y0=0, y1=-5),
    ),
    "bunnymaid": dict(
        hair_zones=[
            ((605, 145, 815, 565), 160, 550, 1.0),
            ((1105, 125, 1325, 525), 140, 510, 1.0),
            ((790, 60, 1130, 360), 70, 350, 0.4),
        ],
        eyes=[((795, 368, 905, 425), 0.45), ((970, 362, 1090, 420), 0.45)],
        blinks=[1.5, 4.6, 7.5],
        cam=dict(z0=1.00, z1=1.06, x0=0, x1=-6, y0=0, y1=-6),
    ),
    "laugh": dict(
        hair_zones=[
            ((395, 205, 645, 795), 220, 780, 1.0),
            ((1175, 225, 1545, 875), 240, 860, 1.0),
            ((620, 140, 1200, 540), 150, 530, 0.4),
        ],
        eyes=[], blinks=[],
        cam=dict(z0=1.02, z1=1.10, x0=0, x1=8, y0=0, y1=-6),
    ),
    "chef": dict(
        hair_zones=[
            ((585, 225, 765, 535), 240, 520, 0.9),
            ((915, 235, 1095, 535), 250, 520, 0.9),
            ((740, 210, 940, 360), 220, 350, 0.35),
            ((1185, 365, 1305, 555), 375, 545, 0.8),
            ((1425, 345, 1535, 565), 355, 555, 0.8),
            ((1290, 330, 1440, 480), 340, 470, 0.3),
        ],
        eyes=[], blinks=[],
        cam=dict(z0=1.01, z1=1.05, x0=-14, x1=14, y0=0, y1=-3),
    ),
    "flustered": dict(
        hair_zones=[
            ((585, 85, 815, 525), 100, 510, 1.0),
            ((1085, 65, 1335, 520), 80, 510, 1.0),
            ((790, 55, 1120, 330), 60, 330, 0.4),
        ],
        eyes=[((795, 315, 925, 400), 0.85), ((960, 310, 1095, 395), 0.85)],
        blinks=[1.6, 4.9, 8.0],
        cam=dict(z0=1.01, z1=1.09, x0=6, x1=-6, y0=0, y1=-6),
    ),
    "bunnywaitress": dict(
        hair_zones=[
            ((835, 120, 975, 305), 130, 300, 0.8),
            ((1010, 180, 1155, 315), 190, 310, 0.9),
            ((880, 105, 1080, 230), 110, 225, 0.35),
        ],
        eyes=[], blinks=[],
        cam=dict(z0=1.00, z1=1.045, x0=0, x1=5, y0=2, y1=-4),
    ),
    "trio": dict(
        hair_zones=[
            ((50, 225, 335, 725), 240, 710, 1.0),
            ((300, 140, 760, 560), 150, 550, 0.35),
            ((720, 60, 1210, 640), 70, 630, 0.35),
            ((1130, 150, 1560, 700), 160, 690, 0.35),
            ((1585, 285, 1835, 735), 300, 720, 1.0),
        ],
        eyes=[
            ((400, 505, 525, 605), 0.7, [3.4, 7.8]),
            ((600, 505, 695, 595), 0.7, [3.4, 7.8]),
            ((785, 420, 885, 510), 0.8, [2.0, 6.3]),
            ((980, 415, 1095, 505), 0.8, [2.0, 6.3]),
            ((1175, 510, 1265, 595), 0.7, [1.2, 5.1]),
            ((1355, 500, 1485, 600), 0.7, [1.2, 5.1]),
        ],
        blinks=[],
        cam=dict(z0=1.01, z1=1.07, x0=10, x1=-10, y0=0, y1=-4),
    ),
    # proof configs, reused verbatim for the blush continuation
    "blush": dict(
        hair_zones=[
            ((530, 230, 810, 800), 250, 780, 1.0),
            ((1130, 230, 1420, 800), 250, 780, 1.0),
            ((700, 0, 1250, 520), 10, 520, 0.40),
        ],
        eyes=[((855, 505, 1025, 600), 0.85), ((1115, 505, 1295, 600), 0.85)],
        blinks=[1.70, 4.10],
        cam=dict(z0=1.03, z1=1.095, x0=0, x1=-8, y0=4, y1=-10),
    ),
}
for p in ("poutfit1", "poutfit2", "poutfit3", "poutfit4",
          "pcostume1", "pcostume2", "pcostume3", "pcostume4"):
    CFG[p] = PANEL_CFG

# (name, t0, t1, fade_in, gust_mode)  gust_mode: 'full' | 'proof'
SEGMENTS = [
    ("loosehair",     0.00,  12.94, 0.0, "full"),
    ("wink",         12.94,  31.28, 0.4, "full"),
    ("bunnymaid",    31.28,  40.29, 0.4, "full"),
    ("laugh",        40.29,  44.94, 0.4, "full"),   # hard cut out at 44.94 (proof)
    ("blush",        59.90,  60.55, 0.0, "proof"),  # continuation under chef fade
    ("chef",         60.15,  68.38, 0.4, "full"),
    ("poutfit1",     68.38,  73.53, 0.4, "full"),
    ("poutfit2",     73.53,  77.94, 0.4, "full"),
    ("poutfit3",     77.94,  82.94, 0.4, "full"),
    ("poutfit4",     82.94,  89.41, 0.4, "full"),
    ("flustered",    89.41,  98.82, 0.4, "full"),
    ("pcostume1",    98.82, 101.91, 0.4, "full"),
    ("pcostume2",   101.91, 103.68, 0.4, "full"),
    ("pcostume3",   103.68, 106.18, 0.4, "full"),
    ("pcostume4",   106.18, 108.60, 0.4, "full"),
    ("bunnywaitress", 108.60, 117.82, 0.4, "full"),
    ("trio",        117.82, 126.91, 0.4, "full"),
    ("laugh",       126.91, 138.50, 0.4, "full"),
]
FADE_OUT = 0.4  # a segment keeps rendering (weight 1) this long past t1 while the next fades in


def hair_maps(cfg, fg_rgb, bbox):
    x0, y0, x1, y1 = bbox
    crop = fg_rgb[y0:y1, x0:x1]
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = (((hh <= 12) | (hh >= 168)) & (ss >= 58) & (vv >= 42)).astype(np.uint8)
    red = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8), iterations=2)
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
    def __init__(self, name, cfg, span, origin, gust_mode):
        self.name, self.cfg = name, cfg
        self.span, self.origin, self.gust_mode = span, origin, gust_mode
        self.bg = cv2.cvtColor(cv2.imread(f"{ROOT}/plates/bg_{name}.png"), cv2.COLOR_BGR2RGB)
        fg = Image.open(f"{ROOT}/plates/fg_{name}.png")
        self.fg_rgba = np.asarray(fg)
        alpha = self.fg_rgba[..., 3]
        ys, xs = np.where(alpha > 10)
        self.bbox = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        x0, y0, x1, y1 = self.bbox
        self.crop = self.fg_rgba[y0:y1, x0:x1].copy()
        self.weight, self.lag = hair_maps(cfg, self.fg_rgba[..., :3], self.bbox)
        ch, cw = self.crop.shape[:2]
        gx, gy = np.meshgrid(np.arange(cw, dtype=np.float32), np.arange(ch, dtype=np.float32))
        self.gx, self.gy = gx, gy
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([x0 + 14, y0 + 18, x1 + 14, y1 + 18], fill=(30, 10, 20, 130))
        self.shadow = np.asarray(sh.filter(ImageFilter.GaussianBlur(18)))

    def gust(self, ts):
        return gust_proof(ts) if self.gust_mode == "proof" else gust_full(ts)

    def render(self, ts):
        cfg = self.cfg
        tl = ts - self.origin
        g = self.gust(ts)
        ph = 2 * math.pi * tl / 3.7
        amp = (4.5 + 8.0 * g)
        dx = (amp * self.weight * np.sin(ph - self.lag)).astype(np.float32)
        dy = (0.35 * amp * self.weight * np.sin(ph - self.lag - 0.9)).astype(np.float32)
        warped = cv2.remap(self.crop, self.gx - dx, self.gy - dy,
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        x0, y0, x1, y1 = self.bbox
        for eye in cfg["eyes"]:
            (ex0, ey0, ex1, ey1), bamp = eye[0], eye[1]
            bl = eye[2] if len(eye) > 2 else cfg["blinks"]
            k = blink_k(tl, bl, bamp)
            if k >= 0.999:
                continue
            bx0, by0, bx1, by1 = ex0 - x0, ey0 - y0, ex1 - x0, ey1 - y0
            sub = warped[by0:by1, bx0:bx1]
            sh_, sw_ = sub.shape[:2]
            cy = sh_ / 2.0
            rows = np.arange(sh_, dtype=np.float32)
            src_y = cy + (rows - cy) / max(k, 0.18)
            soft = np.sin(np.pi * (rows + 0.5) / sh_) ** 0.7
            src_y = rows + (src_y - rows) * soft
            mx = np.tile(np.arange(sw_, dtype=np.float32), (sh_, 1))
            my = np.tile(src_y[:, None], (1, sw_)).astype(np.float32)
            warped[by0:by1, bx0:bx1] = cv2.remap(sub, mx, my, cv2.INTER_LINEAR,
                                                 borderMode=cv2.BORDER_REPLICATE)
        s0, s1 = self.span
        u = min(1.0, max(0.0, (tl - s0) / (s1 - s0)))
        ue = u * u * (3 - 2 * u)
        cam = cfg["cam"]
        zoom = cam["z0"] + (cam["z1"] - cam["z0"]) * ue
        tx = cam["x0"] + (cam["x1"] - cam["x0"]) * ue
        ty = cam["y0"] + (cam["y1"] - cam["y0"]) * ue
        breath = 1.0 + 0.0045 * math.sin(2 * math.pi * tl / 3.1)
        bob = 1.1 * math.sin(2 * math.pi * tl / 3.1 - 0.4)
        sf = zoom * breath
        zb = 1.0 + (zoom - 1.0) * 0.5
        mb = np.float32([[zb, 0, W / 2 * (1 - zb) + tx * 0.35], [0, zb, H / 2 * (1 - zb) + ty * 0.35]])
        frame = cv2.warpAffine(self.bg, mb, (W, H), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)
        frame = Image.fromarray(frame).convert("RGBA")
        sh = Image.fromarray(self.shadow).transform(
            (W, H), Image.AFFINE, (1, 0, -(tx * 0.5), 0, 1, -(ty * 0.5 + bob * 0.5)))
        frame.alpha_composite(sh)
        ch, cw = warped.shape[:2]
        nw, nh = max(1, round(cw * sf)), max(1, round(ch * sf))
        fg_big = Image.fromarray(warped).resize((nw, nh), Image.LANCZOS)
        cx, cy = W / 2, H / 2
        px = round(cx + sf * (x0 - cx) + tx)
        py = round(cy + sf * (y0 - cy) + ty + bob)
        frame.alpha_composite(fg_big, (px, py))
        return frame.convert("RGB")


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
        y = (y0p + 22 * tl * 0.35 + 26 * math.sin(tl * 0.8 + ph)) % (H + 60) - 30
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
    wash_a = 0.05 + 0.028 * math.sin(2 * math.pi * tl / 5.7) + 0.030 * g
    grad = np.linspace(1.0, 0.25, W, dtype=np.float32)[None, :, None]
    warm = np.zeros((H, W, 3), np.float32)
    warm[..., 0], warm[..., 1], warm[..., 2] = 255, 240, 214
    arr = np.asarray(img).astype(np.float32)
    arr = arr + warm * grad * (wash_a * 0.55)
    arr = np.clip(arr * (1.0 + 0.018 * g), 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def seg_weight(seg, ts):
    name, t0, t1, fade_in, gm = seg
    if ts < t0 or ts > t1 + FADE_OUT:
        return 0.0
    w = 1.0
    if fade_in > 0 and ts < t0 + fade_in:
        u = (ts - t0) / fade_in
        w = u * u * (3 - 2 * u)
    return w


def main():
    f0 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    f1 = int(sys.argv[2]) if len(sys.argv) > 2 else NFRAMES
    # instantiate only the scenes this range needs
    scenes = {}
    for name, t0, t1, fade_in, gm in SEGMENTS:
        a, b = int(t0 * FPS) - 2, int((t1 + FADE_OUT) * FPS) + 2
        if b < f0 or a >= f1:
            continue
        if name == "blush":
            scenes[(name, t0)] = Scene(name, CFG[name], (10.0, 15.0), 44.94, gm)
        else:
            scenes[(name, t0)] = Scene(name, CFG[name], (0.0, t1 - t0), t0, gm)
    seg_by_key = {(s[0], s[1]): s for s in SEGMENTS}
    for n in range(f0, f1):
        out = f"{OUT}/f_{n:04d}.jpg"
        if os.path.exists(out):
            continue
        ts = n / FPS
        if 1348 <= n <= 1797:  # approved proof frames, copied 1:1
            shutil.copyfile(f"{ROOT}/project/assets/anim/f_{n-1348:04d}.jpg", out)
            continue
        acc, wsum = None, 0.0
        for key, sc in scenes.items():
            w = seg_weight(seg_by_key[key], ts)
            if w <= 0:
                continue
            fr = sc.render(ts)
            a = np.asarray(fr).astype(np.float32) * w
            acc = a if acc is None else acc + a
            wsum += w
        assert acc is not None, f"no segment covers frame {n} (t={ts})"
        acc /= max(wsum, 1e-6)
        img = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8))
        img = draw_life(img, ts, gust_full(ts))
        img.save(out, quality=90)
        if n % 120 == 0:
            print(f"frame {n}/{NFRAMES}", flush=True)
    print(f"range {f0}..{f1} done", flush=True)


if __name__ == "__main__":
    main()
