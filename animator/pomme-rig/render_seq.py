"""Pomme rig SEQUENCE renderer for the full-song MV.

Generalises render_dance.py (the 15 s proof) from one hardcoded window to a
plan-driven, per-shot sprite renderer. For each shot in the plan it renders
transparent PNG frames of the layered See-through rig (704x704 char canvas,
scaled per shot) into <out>/<shot id>/f_####.png (local frame index, 30 fps).
The engine (patched scenes.js drawChar `seq` support + timeline wrapper)
plays them back as the character layer; backgrounds, lyrics, fx, shadow and
post stay in the engine.

Motion model = the proof's, with all choreography as functions of ABSOLUTE
song time driven by plan tracks:
  energy_keys / raise_keys / wave_keys : smooth key tracks (t, value)
  dips   : [t0, t1, depth, tiltDeg] sad-line windows (energy dip + arm droop
           + head tilt), smoothstepped edges (0.25 s)
  jumps  : [t0, t1, heightPx704] airborne windows, anticipation crouch is
           added automatically before t0 and landing squash after t1
  twirls : [t0, t1] full 2.5D spins (sx = cos)
  pumps  : automatic, on every BO mora onset from lyrics_full.json
  mouth  : full-song RMS envelope, gated to lyric-line spans (lyrics_full)
  blinks : seeded musical blinks, suppressed inside jumps/twirls

Usage:
  python3 render_seq.py --plan plan.json [--shots s02,s03] [--check s02:100,250]
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image

BASE = '/home/hatch/workspace/lucky-bon-bon'
LDIR = f'{BASE}/rig/layers'
FPS = 30
W = H = 704

# ---------- rig constants (measured from rig/work/src_img.png) ----------
STACK = [
    ('back hair', 0.00), ('legwear', 0.35), ('bottomwear', 0.45),
    ('neck', 0.50), ('topwear', 0.55), ('handwear', 0.60),
    ('head', 0.70), ('front hair', 0.85), ('objects', 1.00),
]
AX, AY, CHAR_H = 351.5, 673.0, 643.0
ARM_PIVOT = (354.0, 246.0)
WAIST_PIVOT = (344.0, 332.0)
NECK_PIVOT = (356.0, 226.0)
EYE_CY = 187.0
MOUTH_C = (356.0, 209.5)
ARM_SIGN = -1.0
RAISE_MAX = 10.0
PUMP_AMP = 6.0
STEP_AMP = 26.0

layers = {}
for name, depth in STACK:
    im = Image.open(f'{LDIR}/{name}.png').convert('RGBA')
    if np.array(im)[..., 3].max() > 0:
        layers[name] = (im, depth)


# ---------- helpers (from render_dance.py, proven) ----------
def _smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def _keytrack(t, keys, default=0.0):
    if not keys:
        return default
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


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


def affine_about(im, sx, sy, tx, ty):
    a, d = 1.0 / sx, 1.0 / sy
    c = AX - (AX + tx) / sx
    f = AY - (AY + ty) / sy
    return im.transform((W, H), Image.AFFINE, (a, 0, c, 0, d, f),
                        resample=Image.BILINEAR)


def morae(text):
    """Split a Japanese word into morae (small kana attach to the previous)."""
    small = 'ぁぃぅぇぉゃゅょゎァィゥェォャュョヮ'
    out = []
    for ch in text:
        if ch in small and out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


class Choreo:
    def __init__(self, plan):
        audio = json.load(open(plan['audio_json']))
        self.beats = np.array(audio['beats'])
        self.env = np.array(json.load(open(plan['envelope'])))
        lyr = json.load(open(plan['lyrics']))
        self.lines = [(l['start'], l['end']) for l in lyr]
        # BO onsets: chars when present (MMS), else mora-split word timings
        ons = []
        for l in lyr:
            if l.get('chars'):
                ons += [c['start'] for c in l['chars'] if c['c'] in ('ボ', 'ぼ')]
            for w in l.get('words', []):
                if 'ボ' in w['w'] or 'ぼ' in w['w']:
                    ms = morae(w['w'])
                    for i, m in enumerate(ms):
                        if m.startswith(('ボ', 'ぼ')):
                            ons.append(w['start'] + (w['end'] - w['start']) * i / max(len(ms), 1))
        self.bo_onsets = sorted(set(round(x, 3) for x in ons))
        tr = plan.get('tracks', {})
        self.energy_keys = tr.get('energy_keys', [])
        self.raise_keys = tr.get('raise_keys', [])
        self.wave_keys = tr.get('wave_keys', [])
        self.dips = tr.get('dips', [])
        self.jumps = tr.get('jumps', [])
        self.twirls = tr.get('twirls', [])
        # blinks: seeded, every 2.3-4.3 s, suppressed in jumps/twirls
        rng = np.random.default_rng(1206)
        bl, t = [], 1.4
        while t < 201.0:
            if not any(a - 0.25 <= t <= b + 0.25 for a, b, *_ in self.jumps + self.twirls):
                bl.append(round(t, 2))
            t += float(rng.uniform(2.3, 4.3))
        self.blinks = bl

    # ----- timing -----
    def beats_float(self, t):
        return float(np.interp(t, self.beats, np.arange(len(self.beats))))

    def beat_phase(self, t):
        bf = self.beats_float(t)
        k = int(np.floor(bf))
        return bf - k, k

    # ----- tracks -----
    def dip_at(self, t):
        """(energy multiplier, droop 0..1, tilt deg) from dip windows."""
        m, droop, tilt = 1.0, 0.0, 0.0
        for d in self.dips:
            t0, t1, depth, tdeg = d[0], d[1], d[2], d[3] if len(d) > 3 else 2.5
            w = _smooth(t0 - 0.25, t0 + 0.25, t) - _smooth(t1 - 0.25, t1 + 0.25, t)
            m *= 1.0 - depth * w
            droop = max(droop, w)
            tilt += tdeg * w
        return m, droop, tilt

    def energy(self, t):
        m, _, _ = self.dip_at(t)
        return _keytrack(t, self.energy_keys, 1.0) * m

    def pump(self, t):
        p = 0.0
        for t0 in self.bo_onsets:
            d = t - t0
            if -0.03 <= d <= 0.45:
                p = max(p, np.exp(-max(d, 0.0) / 0.13) * (1.0 if d >= 0 else 1 + d / 0.03))
        return p

    def arm_angle(self, t):
        wave = _keytrack(t, self.wave_keys, 2.0) * np.sin(np.pi * self.beats_float(t))
        _, droop, _ = self.dip_at(t)
        raw = ARM_SIGN * (_keytrack(t, self.raise_keys, 0.15) * RAISE_MAX
                          + wave + PUMP_AMP * self.pump(t) * self.energy(t))
        raw += 9.0 * droop  # CCW droop on top (proof convention)
        return 16.0 * np.tanh(raw / 16.0)

    def step_x(self, t):
        bf = self.beats_float(t)
        bar = int(np.floor(bf / 4.0))
        frac = (bf % 4.0) / 4.0
        d = 1.0 if bar % 2 == 0 else -1.0
        return d * STEP_AMP * np.sin(np.pi * frac) * self.energy(t)

    def jump_win(self, t):
        for j in self.jumps:
            if j[0] <= t <= j[1]:
                return j
        return None

    def jump_y(self, t):
        j = self.jump_win(t)
        if j:
            u = (t - j[0]) / (j[1] - j[0])
            return -j[2] * np.sin(np.pi * u)
        return 0.0

    def jump_env(self, t):
        j = self.jump_win(t)
        return abs(self.jump_y(t)) / j[2] if j else 0.0

    def crouch(self, t):
        """Anticipation crouch before each jump + landing squash after."""
        sq = 0.0
        for j in self.jumps:
            if j[0] - 0.19 <= t <= j[0]:
                sq += 0.050 * _smooth(j[0] - 0.19, j[0], t)
            if j[1] <= t <= j[1] + 0.30:
                sq += 0.070 * np.exp(-(t - j[1]) / 0.10)
        return sq

    def twirl_p(self, t):
        for a, b in self.twirls:
            if a <= t <= b:
                return (t - a) / (b - a)
        return None

    def squash(self, t):
        phase, k = self.beat_phase(t)
        amp = 0.050 if k % 4 == 0 else 0.034
        sq = amp * np.cos(2 * np.pi * phase) * self.energy(t)
        p = self.twirl_p(t)
        if p is not None:
            sq *= 1.0 - 0.7 * np.sin(np.pi * p)
        return sq + self.crouch(t)

    def bounce_y(self, t):
        phase, k = self.beat_phase(t)
        b = 8.0 if k % 4 == 0 else 5.0
        y = -b * (np.sin(np.pi * phase) ** 2) * self.energy(t)
        for j in self.jumps:
            if j[0] - 0.19 <= t <= j[0]:
                y += 5.0 * _smooth(j[0] - 0.19, j[0], t)
        return y

    def blink_amount(self, t):
        a = 0.0
        for t0 in self.blinks:
            if t0 <= t <= t0 + 0.13:
                a = max(a, np.sin(np.pi * (t - t0) / 0.13) ** 2)
        return a

    def mouth_env(self, t):
        """RMS envelope gated to lyric line spans (she only sings on lines)."""
        fi = int(round(t * FPS))
        if fi < 0 or fi >= len(self.env):
            return 0.0
        for s, e in self.lines:
            if s - 0.06 <= t <= e + 0.10:
                return float(self.env[fi])
        return 0.0

    def edit_head(self, im, t):
        arr = np.array(im).astype(np.float32)
        ev = self.mouth_env(t)
        m = float(np.clip((ev - 0.55) / 0.45, 0, 1)) ** 1.2
        if m > 0.03:
            arr = _vremap(arr, MOUTH_C[1], 15.0, 0.55 * m)
        ba = self.blink_amount(t)
        if ba > 0.01:
            arr = _vremap(arr, EYE_CY, 26.0, -1.35 * ba)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    # ----- frame -----
    def render_char(self, t, push_p):
        """Composite the rig at absolute time t. push_p = shot progress 0..1
        for the gentle internal push-in (parallax zoom)."""
        p = self.twirl_p(t)
        spin_sx = float(np.cos(2 * np.pi * p)) if p is not None else 1.0
        if abs(spin_sx) < 0.05:
            spin_sx = 0.05 if spin_sx >= 0 else -0.05
        twirl_env = float(np.sin(np.pi * p)) if p is not None else 0.0
        breath = 1.0 + 0.007 * np.sin(2 * np.pi * 0.25 * t)
        sq = self.squash(t)
        zoom = 1.0 + 0.05 * push_p
        aa = self.arm_angle(t)
        _, _, dip_tilt = self.dip_at(t)
        head_tilt = 1.8 * np.clip(self.step_x(t) / STEP_AMP, -1, 1) + dip_tilt
        head_tilt *= 1.0 - twirl_env
        skirt_ang = float(np.clip((self.step_x(t - 0.09) - self.step_x(t)) * 0.30,
                                  -3.0, 3.0))
        flare = {'back hair': 1.0 + 0.10 * twirl_env,
                 'bottomwear': 1.0 + 0.12 * twirl_env}
        hair_amp = {'back hair': 7.0 * (1.0 + 1.3 * twirl_env),
                    'front hair': 4.0 * (1.0 + 0.8 * twirl_env)}
        lag = {'back hair': 0.07, 'front hair': 0.05, 'bottomwear': 0.09}
        je = self.jump_env(t)
        char = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for name, depth in STACK:
            if name not in layers:
                continue
            im = layers[name][0]
            if name in hair_amp:
                im = row_warp(im, t, amp=hair_amp[name],
                              phase=-0.9 if name == 'back hair' else 0.0)
            if name == 'head':
                im = self.edit_head(im, t)
            if name in ('head', 'front hair'):
                im = im.rotate(head_tilt, resample=Image.BILINEAR, center=NECK_PIVOT)
            elif name == 'back hair':
                im = im.rotate(head_tilt * 0.5, resample=Image.BILINEAR, center=NECK_PIVOT)
            if name in ('handwear', 'objects'):
                im = im.rotate(aa, resample=Image.BILINEAR, center=ARM_PIVOT)
            if name == 'bottomwear':
                im = im.rotate(skirt_ang, resample=Image.BILINEAR, center=WAIST_PIVOT)
            pz = 1.0 + (zoom - 1.0) * (0.72 + 0.5 * depth)
            lg = lag.get(name, 0.0)
            sx_t = self.step_x(t + 0.055) if name == 'legwear' else self.step_x(t - lg)
            jy_t = self.jump_y(t - lg)
            ptx = (depth - 0.5) * 10.0 * push_p \
                + sx_t * (1 - je) * (1.0 - 0.85 * twirl_env)
            pty = self.bounce_y(t) * (0.85 + 0.3 * depth) + jy_t
            sx = pz * spin_sx * (1.0 + 0.6 * sq) * flare.get(name, 1.0)
            sy = pz * breath * (1.0 - sq)
            char = Image.alpha_composite(char, affine_about(im, sx, sy, ptx, pty))
        return char


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--shots', default='')
    ap.add_argument('--check', default='', help='shotid:frame,frame,...')
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    ch = Choreo(plan)
    print('BO onsets:', len(ch.bo_onsets), 'blinks:', len(ch.blinks))
    shots = {s['id']: s for s in plan['shots']}

    if a.check:
        sid, frames = a.check.split(':')
        s = shots[sid]
        outdir = os.path.join(a.out, '_check')
        os.makedirs(outdir, exist_ok=True)
        K = s['hVis'] / CHAR_H
        size = int(round(W * K))
        f0 = int(round(s['t0'] * FPS))
        for lf in [int(x) for x in frames.split(',')]:
            t = s['t0'] + lf / FPS
            p = (t - s['t0']) / max(s['t1'] - s['t0'], 1e-6)
            char = ch.render_char(t, p)
            char.resize((size, size), Image.BILINEAR).save(
                f'{outdir}/{sid}_f{lf:04d}.png')
            print('check', sid, lf, 't=%.2f' % t, flush=True)
        return

    want = [x for x in a.shots.split(',') if x] or [s['id'] for s in plan['shots']]
    for sid in want:
        s = shots[sid]
        outdir = os.path.join(a.out, sid)
        os.makedirs(outdir, exist_ok=True)
        K = s['hVis'] / CHAR_H
        size = int(round(W * K))
        f0 = int(round(s['t0'] * FPS))
        f1 = int(round(s['t1'] * FPS))
        for lf in range(f1 - f0):
            t = s['t0'] + lf / FPS
            p = lf / max(f1 - f0 - 1, 1)
            char = ch.render_char(t, p)
            char.resize((size, size), Image.BILINEAR).save(
                f'{outdir}/f_{lf:04d}.png')
            if lf % 90 == 0:
                print(sid, 'frame', lf, '/', f1 - f0, flush=True)
        print(sid, 'done', f1 - f0, 'frames', flush=True)


if __name__ == '__main__':
    main()
