#!/usr/bin/env python3
"""
PREVENTIS — générateur de clips de prévention (format vertical premium).

Rend, à partir des photos du dossier assets/img, de courtes vidéos verticales
720x1280 (H.264 + audio d'ambiance discret) utilisées dans la section
"Prévention en 6 secondes" du site.

Usage:
    python scripts/make_videos.py            # rend tous les clips
    python scripts/make_videos.py casque      # rend un seul clip
"""
from __future__ import annotations

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "assets", "img")
FONTS = os.path.join(ROOT, "assets", "fonts")
OUT = os.path.join(ROOT, "assets", "videos")
POSTER = os.path.join(ROOT, "assets", "img", "posters")

W, H = 720, 1280
FPS = 24
DUR = 6.0

NAVY = (7, 11, 20)
AMBER = (246, 170, 60)
ORANGE = (255, 106, 44)
WHITE = (255, 255, 255)


def F(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONTS, name), size)


CLIPS = [
    {
        "slug": "casque",
        "img": "casque.jpg",
        "num": "01",
        "risk": "CHUTE D'OBJET",
        "title": ["LE CASQUE,", "PAS UNE OPTION."],
        "sub": "Protège ta tête. À chaque instant, sur chaque poste.",
        "accent": AMBER,
    },
    {
        "slug": "harnais",
        "img": "harnais.jpg",
        "num": "02",
        "risk": "TRAVAIL EN HAUTEUR",
        "title": ["100 %", "ACROCHÉ."],
        "sub": "Point d'ancrage, longe, harnais : au-delà de 3 m, zéro exception.",
        "accent": ORANGE,
    },
    {
        "slug": "silice",
        "img": "silice.jpg",
        "num": "03",
        "risk": "POUSSIÈRES DE SILICE",
        "title": ["MASQUE FFP3", "+ ARROSAGE."],
        "sub": "La silice ne se voit pas. Elle reste, elle, dans tes poumons.",
        "accent": AMBER,
    },
    {
        "slug": "engins",
        "img": "engins.jpg",
        "num": "04",
        "risk": "CIRCULATION D'ENGINS",
        "title": ["VOIR ET", "ÊTRE VU."],
        "sub": "Cheminement balisé, contact visuel, jamais derrière l'engin.",
        "accent": ORANGE,
    },
    {
        "slug": "electricite",
        "img": "electricite.jpg",
        "num": "05",
        "risk": "RISQUE ÉLECTRIQUE",
        "title": ["CONSIGNER", "AVANT TOUT."],
        "sub": "Séparer, condamner, vérifier : la règle des 3 temps, sans raccourci.",
        "accent": AMBER,
    },
    {
        "slug": "manutention",
        "img": "manutention.jpg",
        "num": "06",
        "risk": "MANUTENTION MANUELLE",
        "title": ["TON DOS", "N'EST PAS UN OUTIL."],
        "sub": "Aides mécaniques d'abord, geste juste ensuite, charge près du corps.",
        "accent": ORANGE,
    },
]


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def ease_out(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1 - (1 - p) ** 3


def ease_in_out(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 3 * p * p - 2 * p * p * p


def seg(t: float, a: float, b: float) -> float:
    """Progression normalisée de t dans [a, b]."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return max(0.0, min(1.0, (t - a) / (b - a)))


def track(img: Image.Image, px: float) -> Image.Image:
    """Espacement des lettres (tracking) manuel."""
    out = Image.new("RGBA", (img.width + int(px * 12), img.height), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    return out


def text_tracked(draw: ImageDraw.ImageDraw, xy, txt, font, fill, tracking=0):
    x, y = xy
    for ch in txt:
        draw.text((x, y), ch, font=font, fill=fill)
        w = draw.textlength(ch, font=font)
        x += w + tracking
    return x


def cover(im: Image.Image, box_w: int, box_h: int, zoom: float, anchor=(0.5, 0.42)) -> Image.Image:
    iw, ih = im.size
    scale = max(box_w / iw, box_h / ih) * zoom
    nw, nh = int(iw * scale + 0.5), int(ih * scale + 0.5)
    r = im.resize((nw, nh), Image.LANCZOS)
    x = int((nw - box_w) * anchor[0])
    y = int((nh - box_h) * anchor[1])
    return r.crop((x, y, x + box_w, y + box_h))


def grade(arr: np.ndarray, warmth: float = 1.0) -> np.ndarray:
    """Étalonnage cinéma : contraste, ombres bleutées, hautes lumières chaudes."""
    x = arr.astype(np.float32) / 255.0
    # contraste en S
    x = np.clip((x - 0.5) * 1.12 + 0.5, 0, 1)
    lum = x @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    shadow = np.clip(1.0 - lum * 2.0, 0, 1)[..., None]
    high = np.clip(lum * 1.6 - 0.35, 0, 1)[..., None]
    x = x + shadow * np.array([-0.012, 0.006, 0.030], dtype=np.float32) * 1.6
    x = x + high * np.array([0.035, 0.014, -0.020], dtype=np.float32) * warmth
    # saturation douce
    x = lum[..., None] + (x - lum[..., None]) * 1.06
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)


def scrim(w: int, h: int, start: float, strength: int = 250) -> Image.Image:
    """Dégradé vertical navy (bas de l'image)."""
    g = Image.new("L", (1, h))
    px = g.load()
    for y in range(h):
        p = seg(y / h, start, 1.0) ** 1.35
        px[0, y] = int(strength * p)
    g = g.resize((w, h))
    layer = Image.new("RGBA", (w, h), NAVY + (255,))
    layer.putalpha(g)
    return layer


def vignette(w: int, h: int, power: float = 1.6, strength: int = 150) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2, h / 2
    d = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / math.sqrt(2)
    a = np.clip(d, 0, 1) ** power * strength
    mask = Image.fromarray(a.astype(np.uint8), "L")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    layer.putalpha(mask)
    return layer


def sheen(w: int, h: int, t: float) -> Image.Image:
    """Balayage lumineux diagonal (premium)."""
    p = seg(t, 0.35, 1.85)
    if p <= 0 or p >= 1:
        return None
    band = int(w * 0.45)
    x0 = int(-band + (w + band * 2) * ease_in_out(p))
    grad = Image.new("L", (band * 2, 1))
    gp = grad.load()
    for x in range(band * 2):
        v = math.sin(math.pi * x / (band * 2))
        gp[x, 0] = int(38 * v * math.sin(math.pi * p))
    grad = grad.resize((band * 2, int(h * 1.6)))
    layer = Image.new("RGBA", (band * 2, int(h * 1.6)), (255, 246, 230, 255))
    layer.putalpha(grad)
    layer = layer.rotate(18, expand=True, resample=Image.BICUBIC)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas.paste(layer, (x0, -int(h * 0.2)), layer)
    return canvas


def logo_mark(size: int, color=WHITE) -> Image.Image:
    """Petit pictogramme : bouclier oblique + point ambre."""
    s = size * 3
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, s - 6, s - 6), radius=int(s * 0.26), outline=color + (255,), width=max(2, s // 18))
    d.line((s * 0.30, s * 0.52, s * 0.45, s * 0.68, s * 0.71, s * 0.33), fill=AMBER + (255,), width=max(3, s // 9), joint="curve")
    return im.resize((size, size), Image.LANCZOS)


# --------------------------------------------------------------------------- #
#  Image de fond pré-traitée (une seule fois par clip)
# --------------------------------------------------------------------------- #
def prep_background(path: str) -> Image.Image:
    im = Image.open(path).convert("RGB")
    # base large, ratio 3:2, pour permettre le recadrage 720x660 sans perte
    im = cover(im, 1280, 853, 1.0)
    arr = np.asarray(im)
    im = Image.fromarray(grade(arr))
    return im


# --------------------------------------------------------------------------- #
#  Composition d'une frame
# --------------------------------------------------------------------------- #
PANEL_TOP, PANEL_H = 132, 660
PANEL_BOT = PANEL_TOP + PANEL_H


def wrapped(draw, txt, font, max_w):
    words, lines, cur = txt.split(), [], ""
    for wd in words:
        test = (cur + " " + wd).strip()
        if draw.textlength(test, font=font) > max_w and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def frame(clip, bg: Image.Image, overlay: dict, t: float, n: int) -> Image.Image:
    p = t / DUR

    # 1. fond : la même photo, très floue et assombrie (aucune zone vide)
    blur = bg.resize((W // 5, int(bg.height * (W / bg.width) / 5)), Image.LANCZOS)
    blur = blur.filter(ImageFilter.GaussianBlur(8)).resize((W, H + 160), Image.BICUBIC)
    canvas = Image.new("RGBA", (W, H), NAVY + (255,))
    canvas.paste(blur.convert("RGB"), (0, -80))
    canvas = Image.alpha_composite(canvas, Image.new("RGBA", (W, H), NAVY + (150,)))

    # 2. panneau photo (Ken Burns lent)
    zoom = 1.05 + 0.12 * ease_out(p)
    pw, ph = W, PANEL_H
    pim = bg.resize((int(bg.width * zoom), int(bg.height * zoom)), Image.LANCZOS)
    x = int((pim.width - pw) * (0.5 + 0.05 * (p - 0.5)))
    y = int((pim.height - ph) * (0.5 + 0.12 * (ease_out(p) - 0.5)))
    panel = pim.crop((x, y, x + pw, y + ph)).convert("RGBA")

    # voile bas du panneau pour asseoir la typographie
    ps = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    psd = ImageDraw.Draw(ps)
    psd.rectangle((0, int(ph * 0.55), pw, ph), fill=NAVY + (110,))
    ps = ps.filter(ImageFilter.GaussianBlur(30))
    panel = Image.alpha_composite(panel, ps)
    panel = Image.alpha_composite(panel, vignette(pw, ph, 1.3, 120))
    sw = sheen(pw, ph, t)
    if sw is not None:
        panel = Image.alpha_composite(panel, sw)

    canvas.paste(panel.convert("RGB"), (0, PANEL_TOP), panel)

    d = ImageDraw.Draw(canvas)

    # 3. filet accent + repères du panneau
    acc = clip["accent"]
    d.rectangle((0, PANEL_BOT, W, PANEL_BOT + 3), fill=acc + (255,))
    grow = ease_out(seg(t, 0.0, 0.9))
    d.rectangle((0, PANEL_BOT, int(W * grow), PANEL_BOT + 3), fill=(255, 255, 255, 120))
    # coins "cadre" animés
    ca = ease_out(seg(t, 0.15, 0.75))
    L = int(26 * ca)
    if L > 3:
        for (cx, cy, sx, sy) in ((28, PANEL_TOP + 28, 1, 1), (W - 28, PANEL_TOP + 28, -1, 1),
                                 (28, PANEL_BOT - 28, 1, -1), (W - 28, PANEL_BOT - 28, -1, -1)):
            d.line((cx, cy, cx + L * sx, cy), fill=(255, 255, 255, int(150 * ca)), width=2)
            d.line((cx, cy, cx, cy + L * sy), fill=(255, 255, 255, int(150 * ca)), width=2)

    out_alpha = 1 - seg(t, DUR - 0.26, DUR) if t > DUR - 0.26 else 1.0
    oa = out_alpha

    # 4. en-tête
    ha = seg(t, 0.05, 0.55)
    if ha > 0:
        a = int(235 * ha)
        mk = logo_mark(30)
        canvas.paste(mk, (48, 52), mk)
        text_tracked(d, (90, 58), "PREVENTIS", F("Sora-Bold.ttf", 22), WHITE + (a,), tracking=2.4)
        f_num = F("Inter-Medium.ttf", 17)
        lbl = f"{clip['num']} / 06"
        lw = d.textlength(lbl, font=f_num) + 1.6 * len(lbl)
        text_tracked(d, (W - 48 - lw - 8, 61), lbl, f_num, (255, 255, 255, int(a * 0.66)), tracking=1.6)

    # 5. pastille "6 s" sur le panneau
    pa = seg(t, 0.55, 0.95)
    if pa > 0:
        e = ease_out(pa)
        f_p = F("Inter-SemiBold.ttf", 16)
        label = "6 SECONDES"
        tw = d.textlength(label, font=f_p) + 2.2 * len(label)
        bw_ = int((tw + 46) * e)
        bx, by = W - 28 - bw_, PANEL_BOT - 66
        d.rounded_rectangle((bx, by, bx + bw_, by + 34), radius=17, fill=(10, 14, 24, int(180 * e)), outline=acc + (int(220 * e),), width=2)
        text_tracked(d, (bx + 23, by + 9), label, f_p, (255, 255, 255, int(230 * e)), tracking=2.2)

    # 6. eyebrow
    left = 48
    ea = seg(t, 0.20, 0.70)
    if ea > 0:
        e = ease_out(ea)
        y = PANEL_BOT + 40 + (1 - e) * 14
        d.rectangle((left, y + 13, left + int(54 * e), y + 17), fill=acc + (int(255 * oa),))
        text_tracked(d, (left + 70, y), clip["risk"], F("Inter-SemiBold.ttf", 19),
                     (255, 255, 255, int(230 * e * oa)), tracking=2.6)

    # 7. titre
    f_t = F("BebasNeue.ttf", 92)
    ty = PANEL_BOT + 84
    for i, line in enumerate(clip["title"]):
        ta = seg(t, 0.32 + i * 0.13, 0.82 + i * 0.13)
        yy = ty + i * 82
        if ta > 0:
            e = ease_out(ta)
            oy = yy + (1 - e) * 40
            d.text((left + 2, oy + 5), line, font=f_t, fill=(0, 0, 0, int(120 * e * oa)))
            d.text((left, oy), line, font=f_t, fill=(255, 255, 255, int(255 * e * oa)))

    # 8. sous-titre
    sa = seg(t, 0.78, 1.30)
    if sa > 0:
        e = ease_out(sa)
        f_s = F("Inter-Regular.ttf", 24)
        yy = ty + len(clip["title"]) * 82 + 14 + (1 - e) * 18
        for ln in wrapped(d, clip["sub"], f_s, W - left * 2)[:2]:
            d.text((left, yy), ln, font=f_s, fill=(226, 233, 244, int(210 * e * oa)))
            yy += 33

    # 9. pied
    ga = seg(t, 1.05, 1.70)
    if ga > 0:
        e = ease_out(ga)
        f_g = F("Inter-SemiBold.ttf", 16)
        text_tracked(d, (left, 1150), "RÉFLEXE PRÉVENTION — CHANTIER", f_g,
                     (255, 255, 255, int(120 * e * oa)), tracking=2.4)
        text_tracked(d, (left, 1186), "WWW.PREVENTIS.BTP", f_g,
                     (255, 255, 255, int(70 * e * oa)), tracking=2.4)

    # 10. barre de progression
    d.rectangle((0, H - 4, W, H), fill=(255, 255, 255, 26))
    d.rectangle((0, H - 4, int(W * min(1.0, t / DUR)), H), fill=acc + (220,))

    return canvas.convert("RGB")


# --------------------------------------------------------------------------- #
#  Rendu d'un clip
# --------------------------------------------------------------------------- #
def render(clip, ffmpeg: str, audio: bool = True):
    src = os.path.join(IMG, clip["img"])
    bg = prep_background(src)
    overlay = {}

    out_path = os.path.join(OUT, f"{clip['slug']}.mp4")
    poster_path = os.path.join(POSTER, f"{clip['slug']}.jpg")

    wav = os.path.join(OUT, f".{clip['slug']}.wav")
    if audio:
        # nappe grave + souffle filtré : ambiance discrète
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", f"sine=frequency=58:duration={DUR}",
                "-f", "lavfi", "-i", f"sine=frequency=116:duration={DUR}",
                "-f", "lavfi", "-i", f"anoisesrc=duration={DUR}:color=pink:amplitude=0.5",
                "-filter_complex",
                "[0:a]volume=0.30[a0];"
                "[1:a]volume=0.10,tremolo=f=0.7:d=0.6[a1];"
                "[2:a]lowpass=f=900,highpass=f=120,volume=0.05,aformat=channel_layouts=stereo[a2];"
                "[a0][a1][a2]amix=inputs=3:normalize=0,afade=t=in:st=0:d=0.5,"
                f"afade=t=out:st={DUR - 0.7}:d=0.7,alimiter=limit=0.6[out]",
                "-map", "[out]", "-ar", "44100", "-ac", "2", wav,
            ],
            check=True,
        )

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    ]
    if audio:
        cmd += ["-i", wav]
    cmd += [
        "-c:v", "libx264", "-preset", "slow", "-crf", "23",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0",
        "-g", "48", "-movflags", "+faststart",
    ]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "96k", "-shortest"]
    cmd += ["-t", str(DUR), out_path]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        t = i / FPS
        fr = frame(clip, bg, overlay, t, n)
        if i == int(n * 0.62):
            os.makedirs(POSTER, exist_ok=True)
            fr.save(poster_path, quality=88, optimize=True, progressive=True)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit(f"ffmpeg a échoué pour {clip['slug']}")
    if audio and os.path.exists(wav):
        os.remove(wav)
    print(f"  ✓ {os.path.relpath(out_path, ROOT)}  (+ poster)")


def main():
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(POSTER, exist_ok=True)
    only = sys.argv[1:] or None
    for clip in CLIPS:
        if only and clip["slug"] not in only:
            continue
        print(f"→ {clip['slug']}")
        render(clip, ffmpeg)


if __name__ == "__main__":
    main()
