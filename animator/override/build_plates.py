"""Build 3 uniform 1920x1080 plates from Andi's portrait/square artworks.

Method (per plate): canvas = the same image upscaled to cover 1920x1080,
heavily blurred and slightly darkened (the 'extended canvas'); foreground =
the full artwork, un-cropped and un-stretched, fitted by height, centred,
with a soft drop shadow so the join reads as a framed illustration.
Outputs plates/plate_<name>.png (backdrop+fg composited) plus the layers
separately: plates/bg_<name>.png (blurred backdrop only) and
plates/fg_<name>.png (foreground art on its placement, RGBA with the rest
transparent) so the animator can parallax fg vs bg.
"""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance

W, H = 1920, 1080
NAMES = ["cheek", "cook", "blush"]
SRC = {"cheek": "teto_cheek.jpg", "cook": "teto_cook.jpg", "blush": "teto_blush.jpg"}


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im2 = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im2.width - w) // 2
    y = (im2.height - h) // 2
    return im2.crop((x, y, x + w, y + h))


for name in NAMES:
    src = Image.open(f"/home/hatch/workspace/override/src/{SRC[name]}").convert("RGB")
    # --- backdrop: cover-fill, blur, darken, slight saturation lift
    bg = cover(src, W, H).filter(ImageFilter.GaussianBlur(60))
    bg = ImageEnhance.Brightness(bg).enhance(0.86)
    bg = ImageEnhance.Color(bg).enhance(1.05)
    bg.save(f"/home/hatch/workspace/override/plates/bg_{name}.png")
    # --- foreground: fit by height with a small margin, keep aspect
    fh = H - 24
    s = fh / src.height
    fw = round(src.width * s)
    fg_img = src.resize((fw, fh), Image.LANCZOS)
    fx = (W - fw) // 2
    fy = (H - fh) // 2
    # soft shadow plate
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (fw, fh), (30, 10, 20, 130))
    shadow.paste(sh, (fx + 14, fy + 18))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    plate = bg.convert("RGBA")
    plate.alpha_composite(shadow)
    plate.alpha_composite(fg_img.convert("RGBA"), (fx, fy))
    plate.convert("RGB").save(f"/home/hatch/workspace/override/plates/plate_{name}.png")
    # fg layer alone (RGBA, transparent elsewhere)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.alpha_composite(fg_img.convert("RGBA"), (fx, fy))
    layer.save(f"/home/hatch/workspace/override/plates/fg_{name}.png")
    print(name, "src", src.size, "-> fg", (fw, fh), "at", (fx, fy), "plate", plate.size)
print("done")
