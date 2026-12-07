"""Pomme DANCE proof — 15s, 30fps, PIL/numpy. Extends render_rig.py.

Window: Lucky Bon Bon source 46.28-61.28s (Chorus 1). All accents are
grounded in measured data: the onset-snapped librosa beat grid
(docs/analysis_librosa.json, downbeat anchor = beat nearest 46.184 abs,
every 4th beat from there) and MMS per-mora lyric timings
(build/lyrics.json, pilot-relative minus 4.54s).

Choreography (dance-time t, seconds):
  bounce   weighted beat bounce; squash on landing, stretch on rise
  steps    lateral travel, direction alternates per bar; legwear leads
           by 55ms, bottomwear (skirt) lags by 90ms + sway rotation
  arms     handwear+objects rotate about shoulder pivot (354,246):
           raise sweep on GENKI (0.04-0.78), beat wave, +6deg pumps on
           every BO mora onset, arms drop for the sad line (6.11-8.92)
  jump     anticipation crouch 8.82, airborne 9.007-9.773 (the L4
           BO-BON! downbeat), landing squash + hair/skirt lag overshoot
  twirl    one full 2.5D spin over two beats, 10.539-11.282, into
           SUTEKI NA MAHOU (11.05); hair + skirt flare while spinning
  plus the test rig's breathing, remap blink (6x), envelope mouth,
  phase-lagged hair sway, parallax camera push-in, ground shadow,
  wand-tip sparkles on BO pumps and a sparkle ring during the twirl.

Usage: python3 render_dance.py [--check 74,282,327]
Env: ARM_SIGN=+1/-1 flips arm rotation direction (default -1: negative
PIL angle = clockwise = raises the viewer-left wand arm; verified
geometrically and by check frames).
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = '/home/hatch/workspace/lucky-bon-bon'
LDIR = f'{BASE}/rig/layers'
WORK = f'{BASE}/rig/work'
W = H = 704
FPS, DUR = 30, 15.0
NFRAMES = int(FPS * DUR)
WIN0 = 46.28

# ---------- timing data ----------
lib = json.load(open(f'{BASE}/docs/analysis_librosa.json'))
_beats_abs = lib['beats']
_i0 = int(np.argmin([abs(b - 46.184) for b in _beats_abs]))
BEATS = np.array([b - WIN0 for b in _beats_abs[_i0:] if b - WIN0 <= DUR + 0.5])

lyr = json.load(open(f'{BASE}/build/lyrics.json'))
BO_ONSETS = sorted({round(c['start'] - 4.54, 3)
                    for ln in lyr for c in ln.get('chars', [])
                    if c['c'] == 'ボ' and 0.0 <= c['start'] - 4.54 <= DUR})
print('BO onsets (dance t):', BO_ONSETS)

env = np.array(json.load(open(f'{WORK}/envelope_dance.json')))  # 450 vals


def beats_float(t):
    return float(np.interp(t, BEATS, np.arange(len(BEATS))))


def beat_phase(t):
    bf = beats_float(t)
    k = int(np.floor(bf))
    return bf - k, k


# ---------- choreography curves ----------
def _smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def _keytrack(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def energy(t):
    """Section energy: sad line (6.11-8.92) dips, finale lifts."""
    e = 1.0
    e *= 1.0 - 0.55 * (_smooth(5.9, 6.4, t) - _smooth(8.7, 9.1, t))
    e *= 1.0 + 0.15 * _smooth(11.9, 12.4, t)
    return e


RAISE_KEYS = [(0.0, 0.15), (0.78, 1.0), (3.09, 1.0), (3.70, 0.85),
              (6.08, 0.80), (6.70, 0.15), (8.82, 0.15), (9.05, 1.20),
              (9.80, 1.0), (10.50, 0.95), (11.30, 1.0), (15.0, 1.05)]
WAVE_KEYS = [(0.0, 2.0), (1.0, 3.0), (3.12, 3.0), (4.38, 5.0),
             (5.17, 5.0), (6.08, 3.0), (6.60, 1.0), (8.90, 1.0),
             (9.80, 4.0), (15.0, 4.0)]
RAISE_MAX = 10.0
PUMP_AMP = 6.0
ARM_SIGN = float(os.environ.get('ARM_SIGN', '-1'))


def pump(t):
    p = 0.0
    for t0 in BO_ONSETS:
        d = t - t0
        if -0.03 <= d <= 0.45:
            p = max(p, np.exp(-max(d, 0.0) / 0.13)
                    * (1.0 if d >= 0 else 1 + d / 0.03))
    return p


def arm_angle(t):
    """Degrees in PIL rotate convention (CCW positive)."""
    wave = _keytrack(t, WAVE_KEYS) * np.sin(np.pi * beats_float(t))
    raw = ARM_SIGN * (_keytrack(t, RAISE_KEYS) * RAISE_MAX + wave
                      + PUMP_AMP * pump(t))
    # sad line: the base pose's arm is baked raised, so "arms down" needs
    # an explicit droop in the lowering (CCW) direction on top of R->0.15
    droop = 9.0 * (_smooth(6.3, 6.8, t) - _smooth(8.6, 8.95, t))
    return 16.0 * np.tanh((raw + droop) / 16.0)  # soft cap: shoulders stay on


STEP_AMP = 26.0


def step_x(t):
    bf = beats_float(t)
    bar = int(np.floor(bf / 4.0))
    frac = (bf % 4.0) / 4.0
    d = 1.0 if bar % 2 == 0 else -1.0
    return d * STEP_AMP * np.sin(np.pi * frac) * energy(t)


JUMP_T0, JUMP_T1 = 9.007, 9.773


def jump_y(t):
    if JUMP_T0 <= t <= JUMP_T1:
        u = (t - JUMP_T0) / (JUMP_T1 - JUMP_T0)
        return -36.0 * np.sin(np.pi * u)
    return 0.0


def jump_env(t):
    return abs(jump_y(t)) / 36.0


TWIRL_T0, TWIRL_T1 = 10.539, 11.282


def twirl_p(t):
    if TWIRL_T0 <= t <= TWIRL_T1:
        return (t - TWIRL_T0) / (TWIRL_T1 - TWIRL_T0)
    return None


def squash(t):
    phase, k = beat_phase(t)
    amp = 0.050 if k % 4 == 0 else 0.034
    sq = amp * np.cos(2 * np.pi * phase) * energy(t)
    p = twirl_p(t)
    if p is not None:
        sq *= 1.0 - 0.7 * np.sin(np.pi * p)
    if 8.82 <= t <= JUMP_T0:
        sq += 0.050 * _smooth(8.82, JUMP_T0, t)
    if JUMP_T1 <= t <= JUMP_T1 + 0.30:
        sq += 0.070 * np.exp(-(t - JUMP_T1) / 0.10)
    return sq


def bounce_y(t):
    phase, k = beat_phase(t)
    b = 8.0 if k % 4 == 0 else 5.0
    y = -b * (np.sin(np.pi * phase) ** 2) * energy(t)
    if 8.82 <= t <= JUMP_T0:
        y += 5.0 * _smooth(8.82, JUMP_T0, t)
    return y


# ---------- layers ----------
STACK = [
    ('back hair', 0.00), ('legwear', 0.35), ('bottomwear', 0.45),
    ('neck', 0.50), ('topwear', 0.55), ('handwear', 0.60),
    ('head', 0.70), ('front hair', 0.85), ('objects', 1.00),
]
layers = {}
for name, depth in STACK:
    im = Image.open(f'{LDIR}/{name}.png').convert('RGBA')
    if np.array(im)[..., 3].max() > 0:
        layers[name] = (im, depth)

src = np.array(Image.open(f'{WORK}/src_img.png').convert('RGBA'))
ys, xs = np.where(src[..., 3] > 15)
AX, AY = (xs.min() + xs.max()) / 2.0, float(ys.max())
CHAR_H = ys.max() - ys.min()
ARM_PIVOT = (354.0, 246.0)
WAIST_PIVOT = (344.0, 332.0)
NECK_PIVOT = (356.0, 226.0)
WAND_TIP = (214.0, 55.0)

EYE_CY = 187.0
MOUTH_C = (356.0, 209.5)
BLINKS = [1.85, 4.55, 7.15, 10.05, 12.95, 14.30]


def blink_amount(t):
    a = 0.0
    for t0 in BLINKS:
        if t0 <= t <= t0 + 0.13:
            a = max(a, np.sin(np.pi * (t - t0) / 0.13) ** 2)
    return a


def row_warp(im, t, amp, phase, freq=0.9):
    arr = np.array(im).astype(np.float32)
    h, w = arr.shape[:2]
    yy = np.arange(h, dtype=np.float32)
    weight = (yy / h) ** 1.5
    dx = amp * np.sin(2 * np.pi * freq * t + 3.0 * (yy / h) + phase) * weight
    xsx = np.arange(w, dtype=np.float32)
    out = np.empty_like(arr)
    for c in range(4):
        ch = arr[..., c]
        srcx = xsx[None, :] - dx[:, None]
        x0 = np.floor(srcx).astype(np.int32)
        frac = (srcx - x0)[..., None]
        x0c = np.clip(x0, 0, w - 2)
        row_idx = np.arange(h)[:, None]
        v0 = ch[row_idx, x0c]
        v1 = ch[row_idx, x0c + 1]
        out[..., c] = v0 * (1 - frac[..., 0]) + v1 * frac[..., 0]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def _vremap(arr, cy, halfwin, k):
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
    m = float(np.clip((env_v - 0.55) / 0.45, 0, 1)) ** 1.2
    if m > 0.03:
        arr = _vremap(arr, MOUTH_C[1], 15.0, 0.55 * m)
    ba = blink_amount(t)
    if ba > 0.01:
        arr = _vremap(arr, EYE_CY, 26.0, -1.35 * ba)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def affine_about(im, sx, sy, tx, ty):
    a, d = 1.0 / sx, 1.0 / sy
    c = AX - (AX + tx) / sx
    f = AY - (AY + ty) / sy
    return im.transform((W, H), Image.AFFINE, (a, 0, c, 0, d, f),
                        resample=Image.BILINEAR)


OUT_W, OUT_H = 1920, 1080
TARGET_H = 1010.0
K = TARGET_H / CHAR_H
PX = OUT_W / 2 - AX * K
PY = 1066 - AY * K
GROUND_Y = 1066


def make_bg(t):
    grad = np.zeros((1080, 1920, 3), np.float32)
    top = np.array([43, 30, 54], np.float32)
    bot = np.array([122, 74, 96], np.float32)
    for i in range(1080):
        grad[i, :, :] = top + (bot - top) * (i / 1079)
    bg = Image.fromarray(grad.astype(np.uint8)).convert('RGBA')
    glow = Image.new('RGBA', (480, 270), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for gx, gy, col in [
            (120 + 40 * np.sin(t * 0.4), 70, (255, 170, 200, 90)),
            (350 + 40 * np.cos(t * 0.3), 180, (170, 220, 255, 70))]:
        gd.ellipse([gx - 60, gy - 60, gx + 60, gy + 60], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(40)).resize((1920, 1080))
    return Image.alpha_composite(bg, glow)


def draw_star(draw, cx, cy, r, alpha, color=(255, 226, 150)):
    pts = []
    for i in range(8):
        ang = np.pi / 2 + i * np.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * np.cos(ang), cy - rr * np.sin(ang)))
    draw.polygon(pts, fill=color + (int(alpha),))


def render_frame(fi):
    t = fi / FPS
    env_v = float(env[fi])
    p = twirl_p(t)
    spin_sx = float(np.cos(2 * np.pi * p)) if p is not None else 1.0
    if abs(spin_sx) < 0.05:
        spin_sx = 0.05 if spin_sx >= 0 else -0.05
    twirl_env = float(np.sin(np.pi * p)) if p is not None else 0.0
    breath = 1.0 + 0.007 * np.sin(2 * np.pi * 0.25 * t)
    sq = squash(t)
    zoom = 1.0 + 0.05 * (t / DUR) ** 1.2
    aa = arm_angle(t)
    head_tilt = 1.8 * np.clip(step_x(t) / STEP_AMP, -1, 1)
    if 6.11 <= t <= 8.92:
        head_tilt += 2.5
    head_tilt *= 1.0 - twirl_env
    skirt_ang = float(np.clip((step_x(t - 0.09) - step_x(t)) * 0.30,
                              -3.0, 3.0))
    flare = {'back hair': 1.0 + 0.10 * twirl_env,
             'bottomwear': 1.0 + 0.12 * twirl_env}
    hair_amp = {'back hair': 7.0 * (1.0 + 1.3 * twirl_env),
                'front hair': 4.0 * (1.0 + 0.8 * twirl_env)}
    lag = {'back hair': 0.07, 'front hair': 0.05, 'bottomwear': 0.09}
    obj_tf = None
    char = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for name, depth in STACK:
        if name not in layers:
            continue
        im = layers[name][0]
        if name in hair_amp:
            im = row_warp(im, t, amp=hair_amp[name],
                          phase=-0.9 if name == 'back hair' else 0.0)
        if name == 'head':
            im = edit_head(im, t, env_v)
        if name in ('head', 'front hair'):
            im = im.rotate(head_tilt, resample=Image.BILINEAR,
                           center=NECK_PIVOT)
        elif name == 'back hair':
            im = im.rotate(head_tilt * 0.5, resample=Image.BILINEAR,
                           center=NECK_PIVOT)
        if name in ('handwear', 'objects'):
            im = im.rotate(aa, resample=Image.BILINEAR, center=ARM_PIVOT)
        if name == 'bottomwear':
            im = im.rotate(skirt_ang, resample=Image.BILINEAR,
                           center=WAIST_PIVOT)
        pz = 1.0 + (zoom - 1.0) * (0.72 + 0.5 * depth)
        lg = lag.get(name, 0.0)
        sx_t = step_x(t + 0.055) if name == 'legwear' else step_x(t - lg)
        jy_t = jump_y(t - lg)
        ptx = (depth - 0.5) * 10.0 * (t / DUR) \
            + sx_t * (1 - jump_env(t)) * (1.0 - 0.85 * twirl_env)
        pty = bounce_y(t) * (0.85 + 0.3 * depth) + jy_t
        sx = pz * spin_sx * (1.0 + 0.6 * sq) * flare.get(name, 1.0)
        sy = pz * breath * (1.0 - sq)
        if name == 'objects':
            obj_tf = (sx, sy, ptx, pty, aa)
        char = Image.alpha_composite(char, affine_about(im, sx, sy, ptx, pty))
    char_big = char.resize((int(W * K), int(H * K)), Image.BILINEAR)
    frame = make_bg(t)
    jf = jump_env(t)
    sh = Image.new('RGBA', (OUT_W, OUT_H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sw = 360 * (1 - 0.30 * jf)
    cx = OUT_W / 2 + step_x(t) * K
    sd.ellipse([cx - sw / 2, GROUND_Y - 16, cx + sw / 2, GROUND_Y + 16],
               fill=(20, 8, 24, int(110 * (1 - 0.45 * jf))))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    frame = Image.alpha_composite(frame, sh)
    frame.alpha_composite(char_big, (int(PX), int(PY)))
    ov = Image.new('RGBA', (OUT_W, OUT_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if obj_tf is not None:
        sx, sy, ptx, pty, ang = obj_tf
        th = np.radians(ang)
        dx, dy = WAND_TIP[0] - ARM_PIVOT[0], WAND_TIP[1] - ARM_PIVOT[1]
        rx = ARM_PIVOT[0] + dx * np.cos(th) + dy * np.sin(th)
        ry = ARM_PIVOT[1] - dx * np.sin(th) + dy * np.cos(th)
        x1 = sx * (rx - AX) + AX + ptx
        y1 = sy * (ry - AY) + AY + pty
        tip = (x1 * K + PX, y1 * K + PY)
        for t0 in BO_ONSETS:
            age = t - t0
            if 0 <= age <= 0.30:
                a = np.sin(np.pi * age / 0.30) * 220
                for k in range(3):
                    ang2 = age * 3 + k * 2.1
                    rr = 14 + 46 * (age / 0.30)
                    draw_star(od, tip[0] + rr * np.cos(ang2),
                              tip[1] + rr * np.sin(ang2) * 0.7,
                              7 + 9 * (age / 0.30), a)
    if p is not None:
        ccx, ccy = OUT_W / 2 + step_x(t) * K, 470
        for k in range(6):
            ang2 = 2 * np.pi * p + k * np.pi / 3
            draw_star(od, ccx + 235 * np.cos(ang2),
                      ccy + 235 * np.sin(ang2), 13, twirl_env * 190)
    frame = Image.alpha_composite(frame, ov)
    return frame.convert('RGB')


def main():
    args = sys.argv[1:]
    if args and args[0] == '--check':
        outdir = f'{WORK}/dance_check'
        os.makedirs(outdir, exist_ok=True)
        for fi in [int(x) for x in args[1].split(',')]:
            render_frame(fi).save(
                f'{outdir}/c{fi:03d}_{ARM_SIGN:+.0f}.png')
            print(f'check frame {fi} (t={fi/FPS:.2f}) '
                  f'arm={arm_angle(fi/FPS):.1f} sign={ARM_SIGN:+.0f}',
                  flush=True)
        return
    outdir = f'{WORK}/dance_frames'
    os.makedirs(outdir, exist_ok=True)
    for fi in range(NFRAMES):
        render_frame(fi).save(f'{outdir}/f{fi:03d}.png')
        if fi % 45 == 0:
            print(f'frame {fi} done', flush=True)
    print('frames complete')


if __name__ == '__main__':
    main()
