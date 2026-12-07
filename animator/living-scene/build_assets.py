#!/usr/bin/env python3
"""Build full-frame (1920x1080) layer canvases + weight/mask maps for the
Living Scene POV1 renderer, and a t=0 composite still for assessment."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import json, os

W = os.path.dirname(os.path.abspath(__file__))
LIV = os.path.dirname(W)
FW, FH = 1920, 1080

# ---------------------------------------------------------------- plate
plate = Image.open(f'{W}/plate.webp').convert('RGB')          # 1920x1280
plate_big = plate.resize((2112, 1408), Image.LANCZOS)
bg = np.asarray(plate_big)[150:150 + FH, 96:96 + FW].astype(np.float32)
np.save(f'{W}/a_bg.npy', bg)
# cloud strip: plate rows 0..560 -> 2112x616, feathered at the bottom
strip = np.asarray(plate_big.resize((2112, 1408), Image.LANCZOS))[:616, 96:96 + FW].astype(np.float32)
feather = np.ones((616, 1), np.float32)
feather[430:] = np.linspace(1, 0, 616 - 430)[:, None] ** 1.5
np.save(f'{W}/a_cloud_strip.npy', strip)
np.save(f'{W}/a_cloud_feather.npy', feather)

# river mask from the BG canvas colours (blue-dominant water band)
R, G, B = bg[..., 0], bg[..., 1], bg[..., 2]
water = (B > R + 12) & (G > R + 2) & (B > 90)
water[:440] = False; water[1010:] = False; water[:, 1760:] = False
water = ndi.binary_closing(water, iterations=3)
water = ndi.binary_opening(water, iterations=2)
lab, n = ndi.label(water)
if n:
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    keep = [i + 1 for i, s in enumerate(sizes) if s > 4000]
    water = np.isin(lab, keep)
np.save(f'{W}/a_river.npy', water.astype(np.float32))
print('river px:', int(water.sum()))

# ---------------------------------------------------------------- girl layers
meta = json.load(open(f'{W}/girl_meta.json'))
GS = 0.40                                   # girl scale on frame
OX, OY = 1290, 175                          # paste offset of the scaled source
def to_frame(img_rgba):
    from PIL import ImageFilter, ImageEnhance
    pim = Image.fromarray(img_rgba)
    pim = ImageEnhance.Color(pim).enhance(1.05)
    arr = np.asarray(pim).astype(np.float32)
    arr[..., 0] *= 1.03; arr[..., 1] *= 1.00; arr[..., 2] *= 0.95
    pim = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.55))
    im = pim.resize((int(1120 * GS), int(2240 * GS)), Image.LANCZOS)
    canvas = np.zeros((FH, FW, 4), np.float32)
    canvas[OY:OY + im.height, OX:OX + im.width] = np.asarray(im).astype(np.float32)
    return canvas
def to_frame_f(mask_img):
    im = Image.fromarray((mask_img * 255).astype(np.uint8)).resize((int(1120 * GS), int(2240 * GS)), Image.LANCZOS)
    canvas = np.zeros((FH, FW), np.float32)
    canvas[OY:OY + im.height, OX:OX + im.width] = np.asarray(im).astype(np.float32) / 255.0
    return canvas

girlA = np.asarray(Image.open(f'{W}/girl_rgba.png').convert('RGBA')).astype(np.float32)
hair = np.load(f'{W}/mask_hair.npy'); hairF = np.load(f'{W}/mask_hair_front.npy')
body = np.load(f'{W}/mask_body.npy')
def layer_from(mask):
    out = girlA.copy(); out[..., 3] = np.where(mask, girlA[..., 3], 0)
    return out.astype(np.uint8)
np.save(f'{W}/a_body.npy', to_frame(layer_from(body)))
np.save(f'{W}/a_hairF.npy', to_frame(layer_from(hairF)))
np.save(f'{W}/a_hairB.npy', to_frame(layer_from(hair & ~hairF)))

# hair hang weight (girl space): per-column root->tip phase + mobility ramp
hgt, wdt = hair.shape
d = np.zeros_like(hair, dtype=np.float32)
for x in range(wdt):
    ys = np.nonzero(hair[:, x])[0]
    if len(ys) > 8:
        d[ys, x] = (ys - ys.min()) / max(ys.max() - ys.min(), 1)
mob = np.clip((np.arange(hgt)[:, None] - 705) / 295.0, 0, 1) * 0.7 + 0.3
hairw = (hair * mob * (0.30 + 0.70 * d)).astype(np.float32)
np.save(f'{W}/a_hairw.npy', to_frame_f(hairw))
np.save(f'{W}/a_haird.npy', to_frame_f((hair * d).astype(np.float32)))
# hem flutter weight (girl space): skirt hem + bow ribbons band
yy = np.arange(hgt)[:, None] * np.ones((1, wdt), np.float32)
hem = body & (yy > 1120) & (yy < 1580)
hemw = (hem * np.clip((yy - 1120) / 260, 0, 1) * np.clip((1620 - yy) / 160, 0, 1)).astype(np.float32)
np.save(f'{W}/a_hemw.npy', to_frame_f(hemw))

# ---------------------------------------------------------------- FG grass
fgA = np.asarray(Image.open(f'{W}/fg_rgba.png').convert('RGBA')).astype(np.float32)
fgim = Image.fromarray(fgA.astype(np.uint8)).resize((2112, 705), Image.LANCZOS)
fgc = np.zeros((FH, FW, 4), np.float32)
fgc[FH - 705 + 420:FH + 420 - 705 + 705, :] = 0  # placeholder (computed below)
fgc = np.zeros((FH, FW, 4), np.float32)
arr = np.asarray(fgim).astype(np.float32)
y0 = FH - 285                                     # bottom 285 px of frame show grass
fgc[y0:FH] = arr[705 - 285:705, 96:96 + FW]
np.save(f'{W}/a_fg.npy', fgc)
# grass height weight: 0 at the strip's visible base (frame bottom) -> 1 at tips
gw = np.zeros((FH, FW), np.float32)
ys, xs = np.nonzero(fgc[..., 3] > 40)
if len(ys):
    top = ys.min()
    gw[fgc[..., 3] > 40] = np.clip((FH - np.nonzero(fgc[..., 3] > 40)[0]) / max(FH - top, 1), 0, 1) ** 1.2
np.save(f'{W}/a_fgw.npy', gw)

# contact shadow sprite (drawn in the girl group under everything)
sh = Image.new('RGBA', (360, 64), (0, 0, 0, 0))
from PIL import ImageDraw, ImageFilter
dr = ImageDraw.Draw(sh); dr.ellipse([10, 8, 350, 56], fill=(26, 44, 40, 150))
sh = sh.filter(ImageFilter.GaussianBlur(9))
np.save(f'{W}/a_shadow.npy', np.asarray(sh).astype(np.float32))

_eyes_src = [[275, 425, 400, 580], [540, 420, 710, 580]]
cfg = {'girl_scale': GS, 'girl_offset': [OX, OY],
       'seat': [int(OX + 560 * GS), int(OY + 1470 * GS)],
       'eyes_frame': [[int(OX + e[0] * GS), int(OY + e[1] * GS), int(OX + e[2] * GS), int(OY + e[3] * GS)] for e in _eyes_src]}
json.dump(cfg, open(f'{W}/scene_cfg.json', 'w'), indent=1)

# ---------------------------------------------------------------- t=0 still
def over(dst, src):
    a = src[..., 3:4] / 255.0
    return src[..., :3] * a + dst * (1 - a)
still = bg.copy()
# paste shadow at seat
sx, sy = int(OX + 560 * GS) - 180, int(OY + 1470 * GS) + 4
reg = still[sy:sy + 64, sx:sx + 360]
sa = np.asarray(sh)[..., 3:4] / 255.0
still[sy:sy + 64, sx:sx + 360] = np.asarray(sh)[..., :3] * sa + reg * (1 - sa)
for name in ['a_hairB', 'a_body', 'a_hairF']:
    still = over(still, np.load(f'{W}/{name}.npy'))
still = over(still, fgc)
Image.fromarray(np.clip(still, 0, 255).astype(np.uint8)).save(f'{LIV}/still_pov1.jpg', quality=92)
print('assets built; still saved')
