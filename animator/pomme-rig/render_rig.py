"""Pomme 2.5D rig test — 5s, 30fps, PIL/numpy.
Motions: breathing, beat bob (161.5 BPM), hair mesh-sway (row-shift warp,
phase-lagged), blink (eye-band squash on merged head layer), mouth
(envelope-driven patch stretch on merged head layer), camera push-in with
per-layer parallax. Audio: Lucky Bon Bon chorus 46.28-51.28s.
"""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LDIR = '/home/hatch/workspace/lucky-bon-bon/rig/layers'
WORK = '/home/hatch/workspace/lucky-bon-bon/rig/work'
W = H = 704
FPS, DUR = 30, 5.0
NFRAMES = int(FPS * DUR)
BPM = 161.5
TB = 60.0 / BPM  # beat period

# back -> front, with parallax depth (0 = far, 1 = near)
STACK = [
    ('back hair', 0.00), ('legwear', 0.35), ('bottomwear', 0.45),
    ('neck', 0.50), ('topwear', 0.55), ('handwear', 0.60),
    ('head', 0.70), ('front hair', 0.85), ('objects', 1.00),
]
layers = {}
for name, depth in STACK:
    im = Image.open(f'{LDIR}/{name}.png').convert('RGBA')
    arr = np.array(im)
    if arr[..., 3].max() > 0:
        layers[name] = (im, depth)

# character anchor from padded source alpha
src = np.array(Image.open(f'{WORK}/src_img.png').convert('RGBA'))
ys, xs = np.where(src[..., 3] > 15)
AX, AY = (xs.min() + xs.max()) / 2.0, float(ys.max())  # feet-centre anchor
CHAR_H = ys.max() - ys.min()
print(f'anchor=({AX:.0f},{AY:.0f}) char_h={CHAR_H}')

env = np.array(json.load(open(f'{WORK}/envelope.json')))  # 150 values 0..1

EYE_BAND = (300, 164, 406, 205)     # x0,y0,x1,y1 on head layer (704 space)
EYE_CY = 187.0
MOUTH_BOX = (336, 199, 376, 220)    # x0,y0,x1,y1
MOUTH_C = (356.0, 209.5)
BLINKS = [(1.30, 0.13), (3.70, 0.13)]  # (start, duration) seconds


def blink_amount(t):
    a = 0.0
    for t0, dur in BLINKS:
        if t0 <= t <= t0 + dur:
            a = max(a, np.sin(np.pi * (t - t0) / dur) ** 2)
    return a


def row_warp(im, t, amp, phase, freq=0.9):
    """Horizontal travelling-sine warp, amplitude grows toward hair tips."""
    arr = np.array(im).astype(np.float32)
    h, w = arr.shape[:2]
    yy = np.arange(h, dtype=np.float32)
    weight = (yy / h) ** 1.5
    dx = amp * np.sin(2 * np.pi * freq * t + 3.0 * (yy / h) + phase) * weight
    xs = np.arange(w, dtype=np.float32)
    out = np.empty_like(arr)
    for c in range(4):
        ch = arr[..., c]
        # per-row linear interpolation along x
        srcx = xs[None, :] - dx[:, None]
        x0 = np.floor(srcx).astype(np.int32)
        frac = (srcx - x0)[..., None]
        x0c = np.clip(x0, 0, w - 2)
        row_idx = np.arange(h)[:, None]
        v0 = ch[row_idx, x0c]
        v1 = ch[row_idx, x0c + 1]
        out[..., c] = v0 * (1 - frac[..., 0]) + v1 * frac[..., 0]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def _vremap(arr, cy, halfwin, k):
    """Vertical remap: srcy = cy + (y-cy)*(1 - k*win(y)); k>0 stretches,
    k<0 squashes content around cy, seamless (no pasting)."""
    h = arr.shape[0]
    yy = np.arange(h, dtype=np.float32)
    win = np.clip(1.0 - np.abs(yy - cy) / halfwin, 0, 1)
    win = win * win * (3 - 2 * win)
    srcy = cy + (yy - cy) * (1.0 - k * win)
    y0 = np.floor(srcy).astype(np.int32)
    frac = (srcy - y0)[:, None, None]
    y0c = np.clip(y0, 0, h - 2)
    return arr[y0c] * (1 - frac) + arr[y0c + 1] * frac


def edit_head(im, t, env_v):
    arr = np.array(im).astype(np.float32)
    # mouth: stretch open with vocal envelope (seamless remap)
    if env_v > 0.03:
        arr = _vremap(arr, MOUTH_C[1], 15.0, 0.55 * env_v)
    # blink: squash rows toward the eye line (negative k = squash)
    ba = blink_amount(t)
    if ba > 0.01:
        arr = _vremap(arr, EYE_CY, 26.0, -1.35 * ba)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def affine_about(im, sx, sy, tx, ty):
    """Scale about anchor (AX, AY) then translate, in 704 space."""
    # PIL AFFINE maps output -> input: x_in = a*x + b*y + c
    a, d = 1.0 / sx, 1.0 / sy
    c = AX - (AX + tx) / sx
    f = AY - (AY + ty) / sy
    return im.transform((W, H), Image.AFFINE, (a, 0, c, 0, d, f),
                        resample=Image.BILINEAR)


def make_bg(t):
    # soft vertical gradient, deep plum -> blush, plus two drifting glows
    grad = np.zeros((1080, 1920, 3), np.float32)
    top = np.array([43, 30, 54], np.float32)
    bot = np.array([122, 74, 96], np.float32)
    for i in range(1080):
        grad[i, :, :] = top + (bot - top) * (i / 1079)
    bg = Image.fromarray(grad.astype(np.uint8)).convert('RGBA')
    glow = Image.new('RGBA', (480, 270), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for k, (gx, gy, col) in enumerate([
            (120 + 40 * np.sin(t * 0.4), 70, (255, 170, 200, 90)),
            (350 + 40 * np.cos(t * 0.3), 180, (170, 220, 255, 70))]):
        gd.ellipse([gx - 60, gy - 60, gx + 60, gy + 60], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(40)).resize((1920, 1080))
    return Image.alpha_composite(bg, glow)


OUT_W, OUT_H = 1920, 1080
TARGET_H = 1010.0
K = TARGET_H / CHAR_H  # 704-space -> screen scale

frames_dir = f'{WORK}/frames'
import os
os.makedirs(frames_dir, exist_ok=True)

for fi in range(NFRAMES):
    t = fi / FPS
    env_v = float(env[fi])
    # group motion
    breath = 1.0 + 0.007 * np.sin(2 * np.pi * 0.25 * t)
    phase = (t % TB) / TB
    bob = -5.0 * (np.sin(np.pi * phase) ** 2)  # px in 704 space
    zoom = 1.0 + 0.07 * (t / DUR) ** 1.2       # camera push-in
    char = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for name, depth in STACK:
        if name not in layers:
            continue
        im = layers[name][0]
        if name == 'back hair':
            im = row_warp(im, t, amp=7.0, phase=-0.9)
        elif name == 'front hair':
            im = row_warp(im, t, amp=4.0, phase=0.0)
        elif name == 'head':
            im = edit_head(im, t, env_v)
        pz = 1.0 + (zoom - 1.0) * (0.72 + 0.5 * depth)   # parallax zoom
        ptx = (depth - 0.5) * 10.0 * (t / DUR)           # parallax drift
        sx = pz
        sy = pz * breath
        ty = bob * (0.85 + 0.3 * depth)
        char = Image.alpha_composite(char, affine_about(im, sx, sy, ptx, ty))
    # place character on screen
    cw = int(W * K * 1.0)
    char_big = char.resize((int(W * K), int(H * K)), Image.BILINEAR)
    frame = make_bg(t)
    px = int(OUT_W / 2 - AX * K)
    py = int(1052 - AY * K)
    frame.alpha_composite(char_big, (px, py))
    frame.convert('RGB').save(f'{frames_dir}/f{fi:03d}.png')
    if fi % 30 == 0:
        print(f'frame {fi} done')

print('frames complete')
