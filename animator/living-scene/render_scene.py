#!/usr/bin/env python3
"""Living Scene POV1 renderer — closed-form in t, 30fps, 450 frames (15s).
Layers: BG plate (+cloud drift, river sparkle, glitter band) -> girl group
(contact shadow, hair-back warp, body warp [hem flutter + blink], hair-front
warp; breathing + wind sway + camera) -> FG grass warp -> petals/motes.
Wind energy couples to the chorus downbeat grid (161.5 BPM)."""
import numpy as np, cv2, json, os, time
from PIL import Image, ImageDraw

W = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(W), 'scene_frames')
os.makedirs(OUT, exist_ok=True)
FW, FH, FPS, DUR = 1920, 1080, 30, 15.0
cfg = json.load(open(f'{W}/scene_cfg.json'))
SEAT = np.array(cfg['seat'], np.float32)
EYES = cfg['eyes_frame']

bg0 = np.load(f'{W}/a_bg.npy')
strip = np.load(f'{W}/a_cloud_strip.npy')
feather = np.load(f'{W}/a_cloud_feather.npy')
river = np.load(f'{W}/a_river.npy')
body0 = np.load(f'{W}/a_body.npy'); hairF0 = np.load(f'{W}/a_hairF.npy'); hairB0 = np.load(f'{W}/a_hairB.npy')
hairw = np.load(f'{W}/a_hairw.npy'); haird = np.load(f'{W}/a_haird.npy'); hemw = np.load(f'{W}/a_hemw.npy')
fg0 = np.load(f'{W}/a_fg.npy'); fgw = np.load(f'{W}/a_fgw.npy')
shadow = np.load(f'{W}/a_shadow.npy')

Y, X = np.mgrid[0:FH, 0:FW].astype(np.float32)
Yf, Xf = Y, X

# ------------------------------------------------------------ wind model
DOWN = [-0.096 + 1.4862 * k for k in range(11)]          # chorus downbeats, window-rel
def gust(t):
    return sum(np.exp(-((t - d) / 0.60) ** 2) for d in DOWN)
def slow(t):
    return 0.5 + 0.5 * np.sin(2 * np.pi * t / 7.5 - 0.6)
def wind(t):
    return 0.45 + 0.35 * slow(t) + 0.55 * gust(t)
def inoutsine(p):
    return 0.5 - 0.5 * np.cos(np.pi * p)

# ------------------------------------------------------------ sparkles / particles (seeded)
rng = np.random.default_rng(1206)
rys, rxs = np.nonzero(river > 0.5)
idx = rng.integers(0, len(rxs), 240)
SP = np.stack([rxs[idx], rys[idx]], 1).astype(np.float32)
SP_PH = rng.uniform(0, 6.28, 240); SP_SP = rng.uniform(1.2, 3.4, 240); SP_SZ = rng.uniform(2.0, 4.6, 240)
PET = []
for i in range(42):
    PET.append([rng.uniform(0, FW), rng.uniform(0, FH), rng.uniform(0, 6.28), rng.uniform(0, 6.28),
                rng.uniform(0.6, 1.25), rng.uniform(150, 205)])
MOTE = []
for i in range(26):
    MOTE.append([rng.uniform(0, FW), rng.uniform(0, FH), rng.uniform(0, 6.28), rng.uniform(0.5, 1.0)])

def over(dst, src):
    a = src[..., 3:4] / 255.0
    return src[..., :3] * a + dst * (1 - a)

def over_rgba(dst, src):
    a = src[..., 3:4] / 255.0
    rgb = src[..., :3] * a + dst[..., :3] * (1 - a)
    al = src[..., 3:4] + dst[..., 3:4] * (1 - a)
    return np.concatenate([rgb, al], -1)

def warp_rgba(img, mapx, mapy):
    rgb = cv2.remap(img[..., :3], mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = cv2.remap(img[..., 3], mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return np.concatenate([rgb, a[..., None]], -1)

def cam_warp(img, scale, cx, cy, dx=0.0, dy=0.0, is_rgba=True):
    M = np.array([[scale, 0, cx - scale * cx + dx], [0, scale, cy - scale * cy + dy]], np.float32)
    if is_rgba:
        rgb = cv2.warpAffine(img[..., :3], M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = cv2.warpAffine(img[..., 3], M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return np.concatenate([rgb, a[..., None]], -1)
    return cv2.warpAffine(img, M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

def blink_k(t):
    k = 0.0
    for t0 in (3.30, 9.70):
        u = (t - t0) / 0.24
        if 0 <= u <= 1:
            k = max(k, np.sin(np.pi * u) ** 2)
    return k

t_start = time.time()
for f in range(int(FPS * DUR)):
    t = f / FPS
    wnd = wind(t); prog = 0.5 - 0.5 * np.cos(2 * np.pi * t / DUR)

    # ---------------- BG: clouds, glitter, sparkles
    bg = bg0.copy()
    dxc = 26 * np.sin(2 * np.pi * t / 15.0 * 2 + 0.5)
    strip_pad = np.pad(strip, ((0, 0), (40, 40), (0, 0)), mode='edge')
    M = np.array([[1, 0, dxc - 40], [0, 1, 0]], np.float32)
    strip_m = cv2.warpAffine(strip_pad, M, (FW, 616), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    fa = (feather[:616] * 0.85)[..., None]
    bg[:616] = strip_m * fa + bg[:616] * (1 - fa)
    bx = -300 + (t / DUR) * (FW + 600)
    band = np.exp(-((X - bx) / 250.0) ** 2) * river * (0.055 + 0.045 * np.sin(2 * np.pi * t / 3.75))
    bg = bg + band[..., None] * np.array([255, 240, 200], np.float32) * (1 - bg / 255.0)
    ov = Image.new('RGBA', (FW, FH), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    gamp = 0.45 + 0.55 * min(gust(t), 1.2)
    for i in range(240):
        a = (max(np.sin(t * SP_SP[i] + SP_PH[i]), 0) ** 6) * gamp
        if a < 0.06: continue
        x = SP[i, 0] + 24 * np.sin(2 * np.pi * t / 7.5 + SP_PH[i]) + 3 * np.sin(2 * np.pi * t / 5.0 + SP_PH[i]); y = SP[i, 1]
        s = SP_SZ[i] * (0.7 + 0.6 * a)
        col = (255, 248, 224, int(200 * a))
        dr.line([x - s, y, x + s, y], fill=col, width=2); dr.line([x, y - s * 0.7, x, y + s * 0.7], fill=col, width=2)
    bg = over(bg, np.asarray(ov).astype(np.float32))
    bg = cam_warp(np.concatenate([bg, np.full((FH, FW, 1), 255, np.float32)], -1), 1 + 0.045 * prog, 0.60 * FW, 0.52 * FH)[..., :3]

    # ---------------- girl group
    ph = 2 * np.pi * (haird * 1.7) - 2 * np.pi * t / 1.875 + 0.8 * np.sin(2 * np.pi * t / 7.5)
    hdx = 17.0 * wnd * hairw * np.sin(ph); hdy = 5.0 * wnd * hairw * np.sin(ph - 0.9)
    hmapx = (Xf - hdx).astype(np.float32); hmapy = (Yf - hdy).astype(np.float32)
    hairB = warp_rgba(hairB0, hmapx, hmapy)
    hairF = warp_rgba(hairF0, hmapx, hmapy)
    bdx = 5.5 * wnd * hemw * np.sin(2 * np.pi * t / 1.875 - Yf * 0.008 + 1.2)
    bdy = 2.0 * wnd * hemw * np.sin(2 * np.pi * t / 1.875 - Yf * 0.008)
    bmapx = (Xf - bdx).astype(np.float32); bmapy = (Yf - bdy).astype(np.float32)
    k = blink_k(t)
    if k > 0.01:
        fac = 1 - 0.70 * k
        for (x0, y0, x1, y1) in EYES:
            cy = (y0 + y1) / 2.0
            sub = slice(y0, y1), slice(x0, x1)
            yy, xx = Yf[sub], Xf[sub]
            wy = np.clip(1 - np.abs(yy - cy) / ((y1 - y0) / 2), 0, 1)
            wx = np.clip(1 - np.abs(xx - (x0 + x1) / 2) / ((x1 - x0) / 2), 0, 1)
            w2 = (wy * wx) ** 0.7
            target = cy + (yy - cy) / fac          # sample farther out -> content squashes to centre
            bmapy[sub] = bmapy[sub] * (1 - w2) + target * w2
    body = warp_rgba(body0, bmapx, bmapy)
    grp = np.zeros((FH, FW, 4), np.float32)
    sx, sy = int(SEAT[0]) - 180, int(SEAT[1]) + 4
    grp[sy:sy + 64, sx:sx + 360] = shadow
    grp = over_rgba(grp, hairB); grp = over_rgba(grp, body); grp = over_rgba(grp, hairF)
    sb = 1 + 0.0055 * np.sin(2 * np.pi * t / 3.75)
    th = 0.006 * np.sin(2 * np.pi * t / 7.5 + 0.8)
    sc = sb * (1 + 0.065 * prog)
    M = np.array([[sc * np.cos(th), -sc * np.sin(th), 0], [sc * np.sin(th), sc * np.cos(th), 0]], np.float32)
    M[:, 2] = SEAT - M[:, :2] @ SEAT + np.array([0, -6 * prog], np.float32)
    grp_rgb = cv2.warpAffine(grp[..., :3], M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    grp_a = cv2.warpAffine(grp[..., 3], M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    frame = grp_rgb * (grp_a / 255.0)[..., None] + bg * (1 - grp_a / 255.0)[..., None]

    # ---------------- FG grass
    gph = 2 * np.pi * Xf / 720 - 2 * np.pi * t / 2.5 + fgw * 1.3
    fdx = 13.0 * wnd * fgw * np.sin(gph); fdy = 3.0 * wnd * fgw * np.sin(gph + 1.0)
    fg = warp_rgba(fg0, (Xf - fdx).astype(np.float32), (Yf - fdy).astype(np.float32))
    fg = cam_warp(fg, 1 + 0.09 * prog, 0.5 * FW, FH, dx=-10 * prog)
    frame = over(frame, fg)

    # ---------------- petals + motes
    ov = Image.new('RGBA', (FW, FH), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    for (x0, y0, p1, p2, scp, hue) in PET:
        x = x0 + (120 + 40 * wnd) * np.sin(2 * np.pi * t / 15.0 + p1) + 18 * np.sin(2 * np.pi * t / 3.75 + p2)
        y = y0 + 55 * np.sin(2 * np.pi * t / 7.5 + p2) + 14 * np.sin(2 * np.pi * t / 2.5 + p1)
        rx, ry = 11 * scp, 6 * scp
        dr.ellipse([x - rx, y - ry, x + rx, y + ry], fill=(255, int(hue), 226, 110))
    for (x0, y0, p1, alp) in MOTE:
        x = x0 + 70 * np.sin(2 * np.pi * t / 15.0 + p1) + 10 * np.sin(2 * np.pi * t / 3.75 + p1)
        y = y0 + 34 * np.sin(2 * np.pi * t / 7.5 + p1) + 8 * np.cos(2 * np.pi * t / 5.0 + p1)
        dr.ellipse([x - 2.6, y - 2.6, x + 2.6, y + 2.6], fill=(255, 250, 230, int(120 * alp)))
    frame = over(frame, np.asarray(ov).astype(np.float32))

    Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).save(f'{OUT}/f_{f:04d}.jpg', quality=88)
    if f % 60 == 0:
        print(f'frame {f}  t={t:.2f}  wind={wnd:.2f}  elapsed={time.time() - t_start:.0f}s', flush=True)
print(f'done {time.time() - t_start:.0f}s')
