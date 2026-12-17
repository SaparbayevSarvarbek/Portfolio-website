"""Compose 1280x800 portfolio showcase cards from real Play Store assets.
Each card = brand gradient + two phone screenshots (rounded, shadowed, tilted) + app icon badge.
Run with: python -I scripts/compose_cards.py
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageColor

SRC = os.environ.get("SRC", "/tmp/playfetch")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

W, H = 1280, 800

# per-app: (gradient top-left, gradient bottom-right)
APPS = {
    "joytop":    ("#0f766e", "#042f2e"),
    "forrent":   ("#1d4ed8", "#0b1736"),
    "karatefit": ("#b91c1c", "#2a0606"),
    "mabc2":     ("#7c3aed", "#1e1035"),
}


def gradient(c1, c2):
    top = ImageColor.getrgb(c1)
    bot = ImageColor.getrgb(c2)
    base = Image.new("RGB", (W, H))
    px = base.load()
    for y in range(H):
        for x in range(0, W):
            t = (x / W * 0.5 + y / H * 0.5)
            r = int(top[0] + (bot[0] - top[0]) * t)
            g = int(top[1] + (bot[1] - top[1]) * t)
            b = int(top[2] + (bot[2] - top[2]) * t)
            px[x, y] = (r, g, b)
    return base.convert("RGBA")


def rounded(im, radius, border=4, border_col=(255, 255, 255, 60)):
    im = im.convert("RGBA")
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
    im.putalpha(mask)
    if border:
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([border // 2, border // 2, w - 1 - border // 2, h - 1 - border // 2],
                            radius, outline=border_col, width=border)
    return im


def shadow(size, radius, blur=36, alpha=150):
    w, h = size
    pad = blur * 2
    sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad, pad + w, pad + h], radius, fill=(0, 0, 0, alpha))
    return sh.filter(ImageFilter.GaussianBlur(blur)), pad


def phone(path, target_h):
    im = Image.open(path).convert("RGB")
    ratio = target_h / im.height
    im = im.resize((int(im.width * ratio), target_h), Image.LANCZOS)
    return rounded(im, 46)


def paste_tilted(canvas, img, angle, center):
    sh, pad = shadow(img.size, 46)
    shr = sh.rotate(angle, expand=True, resample=Image.BICUBIC)
    imr = img.rotate(angle, expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(shr, (center[0] - shr.width // 2, center[1] - shr.height // 2 + 16))
    canvas.alpha_composite(imr, (center[0] - imr.width // 2, center[1] - imr.height // 2))


for key, (c1, c2) in APPS.items():
    canvas = gradient(c1, c2)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W * 0.45, -H * 0.4, W * 1.25, H * 0.8], fill=(255, 255, 255, 34))
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))

    ph = H - 150
    p1 = phone(os.path.join(SRC, f"shot-{key}-1.png"), ph)
    p2 = phone(os.path.join(SRC, f"shot-{key}-2.png"), int(ph * 0.92))

    paste_tilted(canvas, p2, -7, (W // 2 + 210, H // 2 + 6))
    paste_tilted(canvas, p1, 6, (W // 2 - 150, H // 2))

    icon = Image.open(os.path.join(SRC, f"icon-{key}.png")).convert("RGBA").resize((168, 168), Image.LANCZOS)
    icon = rounded(icon, 40, border=3, border_col=(255, 255, 255, 120))
    ish, ipad = shadow(icon.size, 40, blur=28, alpha=130)
    canvas.alpha_composite(ish, (64 - ipad, 86 - ipad))
    canvas.alpha_composite(icon, (64, 74))

    out = os.path.join(OUT, f"card-{key}.png")
    canvas.convert("RGB").save(out, "PNG", optimize=True)
    print("saved", out, canvas.size)
