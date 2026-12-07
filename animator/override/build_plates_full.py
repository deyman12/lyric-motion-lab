"""Build uniform 1920x1080 plates for all 13 images + 8 panel sub-plates.

Same method as the proof's build_plates.py: foreground = full artwork,
un-cropped/un-stretched, fitted by height over an extended canvas made from
the same image (cover-upscale, Gaussian blur 60, brightness 0.86, colour 1.05)
with a soft drop shadow. Panel strips are additionally split into 4 equal
quarter crops, each run through the same plate builder.
Outputs plates/plate_<name>.png, plates/bg_<name>.png, plates/fg_<name>.png.
"""
import os

import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

W, H = 1920, 1080
ROOT = "/home/hatch/workspace/override"
SRC = {
    "cheek": "teto_cheek.jpg", "cook": "teto_cook.jpg", "blush": "teto_blush.jpg",
    "wink": "teto_wink.jpg", "trio": "teto_trio.jpg", "chef": "teto_chef.jpg",
    "flustered": "teto_flustered.jpg", "bunnymaid": "teto_bunnymaid.jpg",
    "loosehair": "teto_loosehair.png", "bunnywaitress": "teto_bunnywaitress.png",
    "laugh": "teto_laugh.jpg",
    "panels_costume": "teto_panels_costume.jpg", "panels_outfit": "teto_panels_outfit.jpg",
}


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im2 = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im2.width - w) // 2
    y = (im2.height - h) // 2
    return im2.crop((x, y, x + w, y + h))


def build(name, src):
    src = src.convert("RGB")
    bg = cover(src, W, H).filter(ImageFilter.GaussianBlur(60))
    bg = ImageEnhance.Brightness(bg).enhance(0.86)
    bg = ImageEnhance.Color(bg).enhance(1.05)
    bg.save(f"{ROOT}/plates/bg_{name}.png")
    fh = H - 24
    s = fh / src.height
    fw = round(src.width * s)
    fg_img = src.resize((fw, fh), Image.LANCZOS)
    fx = (W - fw) // 2
    fy = (H - fh) // 2
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (fw, fh), (30, 10, 20, 130))
    shadow.paste(sh, (fx + 14, fy + 18))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    plate = bg.convert("RGBA")
    plate.alpha_composite(shadow)
    plate.alpha_composite(fg_img.convert("RGBA"), (fx, fy))
    plate.convert("RGB").save(f"{ROOT}/plates/plate_{name}.png")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.alpha_composite(fg_img.convert("RGBA"), (fx, fy))
    layer.save(f"{ROOT}/plates/fg_{name}.png")
    # verify
    chk = Image.open(f"{ROOT}/plates/plate_{name}.png")
    assert chk.size == (W, H), (name, chk.size)
    print(name, "src", src.size, "-> fg", (fw, fh), "at", (fx, fy), "OK 1920x1080")


for name, fn in SRC.items():
    build(name, Image.open(f"{ROOT}/src/{fn}"))

# panel sub-plates: equal quarter crops of each strip
for strip in ("panels_costume", "panels_outfit"):
    im = Image.open(f"{ROOT}/src/{SRC[strip]}").convert("RGB")
    pw = im.width // 4
    short = strip.replace("panels_", "p")
    for i in range(4):
        crop = im.crop((i * pw, 0, (i + 1) * pw if i < 3 else im.width, im.height))
        build(f"{short}{i+1}", crop)
print("done")
