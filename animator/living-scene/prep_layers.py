#!/usr/bin/env python3
"""Layer prep for the Living Scene POV1 proof.
Splits the keyed girl into body / hair-front / hair-back, finds the eyes,
and writes preview sheets so a human can judge the masks."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import json, os

W = os.path.dirname(os.path.abspath(__file__))
girl = Image.open(f'{W}/girl_rgba.png').convert('RGBA')
A = np.asarray(girl).astype(np.float32)
rgb, alpha = A[..., :3], A[..., 3] / 255.0
H, Wd = alpha.shape
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
solid = alpha > 0.55

# ---- hair candidate: pink family (B >= G-8, R high) within the silhouette
pinkish = solid & (R > 165) & (B >= G - 10) & (R >= B - 25)
lab, n = ndi.label(pinkish)
head_zone = np.zeros_like(pinkish); head_zone[:720, :] = True
keep = set()
for i in range(1, n + 1):
    m = lab == i
    if m.sum() > 400 and (m & head_zone).sum() > 200:
        keep.add(i)
hair = np.isin(lab, list(keep)) if keep else pinkish.copy()
# mint tips of the tails: minty pixels in the tail columns, low in the frame,
# kept only if they touch (dilated) hair
minty = solid & (G > 195) & (B > 165) & (R < 215) & (G >= R + 18)
tailzone = np.zeros_like(minty); tailzone[1250:, :360] = True; tailzone[1250:, 720:] = True
tips = minty & tailzone & ndi.binary_dilation(hair, iterations=6)
hair |= tips
# region-grow into the pale cream / gradient parts of the tails (near-white
# lit surfaces the pink predicate missed): pastel, not dress-mint, not skin.
pastel = solid & (np.minimum(np.minimum(R, G), B) > 140) & ~((G - R) > 28) \
    & ~(((R - G) > 22) & ((G - B) > 6))
labg, ng = ndi.label(pastel)
seed = ndi.binary_dilation(hair, iterations=3)
grown = np.zeros_like(hair)
for i in range(1, ng + 1):
    m = labg == i
    if m.sum() > 300 and (m & seed).any():
        grown |= m
# territory: above the skirt line anywhere + the two tail corridors + the
# bottom curl band (keeps the growth out of the skirt / bow / arms)
terr = np.zeros_like(hair); terr[:1000, :] = True
terr[:, :250] = True; terr[:, 720:] = True
terr[1560:, :580] = True; terr[1500:, 560:] = True
hair |= grown & terr
core = hair.copy()
# ---- cel-region pass: anime line art (dark pixels) partitions the silhouette
# into painted regions; accept whole regions that touch the colour-based core,
# then chain-accept adjacent hair-coloured regions (the outlined curl tips).
barrier = solid & (np.minimum(np.minimum(R, G), B) < 95)
reg, nr = ndi.label(solid & ~barrier)
print('cel regions:', nr)
def region_mean(i):
    m = reg == i
    return rgb[m].mean(axis=0), int(m.sum())
cents = ndi.center_of_mass(solid & ~barrier, reg, range(1, nr + 1))
def torso_blocked(i):
    cy, cx = cents[i - 1]
    return 330 < cx < 730 and cy > 620          # central torso / skirt block
acc = set()
seedr = ndi.binary_dilation(core, iterations=2)
for i in range(1, nr + 1):
    m = reg == i
    if m.sum() > 200 and (m & seedr).any() and not torso_blocked(i):
        acc.add(i)
for _ in range(3):
    cur = np.isin(reg, list(acc)) if acc else np.zeros_like(core)
    near = ndi.binary_dilation(cur, iterations=10)
    new = set()
    for i in range(1, nr + 1):
        if i in acc or torso_blocked(i):
            continue
        m = reg == i
        if m.sum() < 200 or not (m & near).any():
            continue
        (mr, mg, mb), _ = region_mean(i)
        cy, cx = cents[i - 1]
        pinkfam = mr > 150 and mb >= mg - 25 and mr >= mb - 30
        mintfam = mg >= mr + 10 and (cx < 330 or cx > 720 or cy > 1480)  # tail tips only
        skinmean = 18 <= (mr - mg) <= 55 and 4 <= (mg - mb) <= 40 and mr > 220
        if (pinkfam or mintfam) and not skinmean:
            new.add(i)
    if not new:
        break
    acc |= new
hair |= np.isin(reg, list(acc))
# skin never belongs to hair (face merged with the bangs' cel region)
skinmask = solid & (R > 200) & ((R - G) > 14) & ((R - G) < 60) & ((G - B) > 2) & ((G - B) < 45)
hair &= ~skinmask
# strand line-art inside hair regions belongs to the hair
hair |= barrier & (ndi.binary_dilation(hair, iterations=3) & ndi.binary_erosion(hair, iterations=3))
hair &= solid
# cleanup: drop specks, fill small holes, slight close
hair = ndi.binary_closing(hair, iterations=2)
lab2, n2 = ndi.label(hair)
if n2:
    sizes = ndi.sum(np.ones_like(lab2), lab2, range(1, n2 + 1))
    hair = np.isin(lab2, [i + 1 for i, s in enumerate(sizes) if s > 3000])
hair &= solid

# ---- eyes: vivid magenta-pink clusters in the face zone
face = np.zeros_like(solid); face[430:640, 260:700] = True
eyeish = solid & face & (R > 170) & (G < 150) & (B > 120) & (R - G > 60)
lab3, n3 = ndi.label(eyeish)
eyes = []
for i in range(1, n3 + 1):
    m = lab3 == i
    if m.sum() > 250:
        ys, xs = np.nonzero(m)
        eyes.append([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), int(m.sum())])
eyes.sort(key=lambda e: e[0])
print('eyes:', eyes)
print('hair px:', int(hair.sum()), 'of solid', int(solid.sum()))

# ---- split front/back hair at the chin line (source y of chin ~ 700)
ys, xs = np.nonzero(solid)
bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
print('girl bbox:', bbox)
chin_y = 705
hair_front = hair.copy(); hair_front[chin_y:, :] = False
hair_back = hair.copy(); hair_back[:chin_y, :] = False

def save_layer(mask, name):
    out = A.copy()
    keep_a = mask
    out[..., 3] = np.where(keep_a, A[..., 3], 0)
    # where this layer is transparent, bleed colour is irrelevant; where the
    # sibling layer owns the pixel we must zero alpha only (done above)
    Image.fromarray(out.astype(np.uint8), 'RGBA').save(f'{W}/{name}')

body_mask = solid & ~hair
save_layer(body_mask, 'girl_body.png')
save_layer(hair_front, 'girl_hair_front.png')
save_layer(hair_back, 'girl_hair_back.png')
# body keeps the *soft* alpha only where it owns the pixel; hair owns its own.
# For soft edges, store masks for the renderer to rebuild alphas from A.
np.save(f'{W}/mask_hair.npy', hair)
np.save(f'{W}/mask_hair_front.npy', hair_front)
np.save(f'{W}/mask_body.npy', body_mask)
json.dump({'bbox': bbox, 'eyes': eyes, 'chin_y': chin_y, 'size': [Wd, H]},
          open(f'{W}/girl_meta.json', 'w'), indent=1)

# ---- preview: checker composite with hair tinted blue, body tinted red
prev = np.zeros((H, Wd, 3), np.float32) + 40
prev[body_mask] = [200, 90, 90]
prev[hair_front] = [90, 200, 255]
prev[hair_back] = [40, 90, 200]
Image.fromarray(prev.astype(np.uint8)).resize((560, 1120)).save(f'{W}/mask_preview.png')
print('saved layers + preview')
