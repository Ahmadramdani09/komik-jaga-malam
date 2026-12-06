#!/usr/bin/env python3
"""Assemble Komik Jaga Malam Episode 2 panels: captions, speech bubbles, SFX, end card, cover.
Modeled on assemble.py (Episode 1). Does NOT touch the launcher icon."""
import glob, os, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.expanduser("~/workspace/komik-jaga-malam")
STAGE = os.path.join(BASE, "staging")
OUT = os.path.join(BASE, "assets", "ep2")
os.makedirs(OUT, exist_ok=True)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
W = 1080

def font(path, size):
    return ImageFont.truetype(path, size)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    return lines

def caption(img, text, y_top=34):
    """Dark translucent caption box across the top (or bottom when y_top is large)."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fnt = font(FB, 43)
    lines = wrap(d, text, fnt, W - 2 * (36 + 30))
    lh = 58
    box_h = len(lines) * lh + 40
    d.rounded_rectangle([36, y_top, W - 36, y_top + box_h], radius=18,
                        fill=(5, 5, 10, 196), outline=(201, 162, 39, 160), width=2)
    y = y_top + 20
    for ln in lines:
        d.text((66, y), ln, font=fnt, fill=(245, 242, 235, 255))
        y += lh
    return Image.alpha_composite(img.convert("RGBA"), ov)

def bubble(img, text, fnt_size=40, tail="right"):
    """One wide speech bubble at top. tail: 'right' (default) or 'left'."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fnt = font(FB, fnt_size)
    lines = wrap(d, text, fnt, W - 2 * (40 + 34))
    lh = int(fnt_size * 1.38)
    box_h = len(lines) * lh + 44
    x0, y0, x1, y1 = 40, 30, W - 40, 30 + box_h
    if tail == "left":
        # tail points down-left toward the old tenant
        d.polygon([(x0 + 190, y1 - 2), (x0 + 300, y1 - 2), (x0 + 245, y1 + 95)],
                  fill=(255, 255, 255, 255))
    else:
        d.polygon([(x1 - 300, y1 - 2), (x1 - 190, y1 - 2), (x1 - 235, y1 + 95)],
                  fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=(255, 255, 255, 255),
                        outline=(20, 20, 20, 255), width=4)
    y = y0 + 22
    for ln in lines:
        d.text((x0 + 34, y), ln, font=fnt, fill=(15, 15, 15, 255))
        y += lh
    return Image.alpha_composite(img.convert("RGBA"), ov)

def bubble_small(img, text, x0=40, y0=30, fnt_size=46, tail_dx=340):
    """Compact speech bubble sized to the text, top-left, tail pointing down-right."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fnt = font(FB, fnt_size)
    tw = d.textlength(text, font=fnt)
    x1 = x0 + int(tw) + 68
    y1 = y0 + int(fnt_size * 1.38) + 44
    d.polygon([(x0 + tail_dx - 55, y1 - 2), (x0 + tail_dx + 55, y1 - 2),
               (x0 + tail_dx, y1 + 95)], fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=(255, 255, 255, 255),
                        outline=(20, 20, 20, 255), width=4)
    d.text((x0 + 34, y0 + 22), text, font=fnt, fill=(15, 15, 15, 255))
    return Image.alpha_composite(img.convert("RGBA"), ov)

def sfx(img, text):
    """Big SFX text across the upper-middle area."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fnt = font(FB, 104)
    tw = d.textlength(text, font=fnt)
    x = (W - tw) / 2
    y = img.size[1] * 0.16
    d.text((x, y), text, font=fnt, fill=(255, 235, 200, 255),
           stroke_width=7, stroke_fill=(0, 0, 0, 255))
    return Image.alpha_composite(img.convert("RGBA"), ov)

def load_panel(n):
    f = sorted(glob.glob(os.path.join(STAGE, f"media-generation-ep2-panel{n:02d}-*.webp")))[0]
    im = Image.open(f).convert("RGB")
    h = round(im.size[1] * W / im.size[0])
    return im.resize((W, h), Image.LANCZOS)

CAPTIONS = {
    1: "Aturan kedua Bu Ratna: jangan jawab suara apa pun dari lantai dua.",
    2: "Malam kedua, suara itu memanggil namaku. Pelan. Jelas. Dari arah kamar tujuh.",
    3: "Siang tadi aku bertanya ke penghuni lama. Semua menghindar.",
    5: "Malam ini aku tidak naik. Aku duduk di pos, menatap layar CCTV.",
    6: "Tapi di pantulan kacanya, lampu depan kamar tujuh berkedip. Setiap kali aku berkedip. Persis setiap kali.",
    7: "Jam dua lewat empat puluh tujuh menit. Suara itu memanggil lagi. Kali ini lebih dekat.",
    8: "Aku mengambil senter. Tanganku gemetar. Tapi kakiku tetap naik, satu anak tangga demi satu anak tangga.",
    9: "Pintu kamar tujuh tepat di depanku. Gemboknya dingin.",
    10: "Aku menunduk, mengintip dari lubang kunci. Gelap. Hanya gelap. Lalu... gelap itu berkedip balik.",
    11: "Aku mundur sampai punggungku menabrak dinding.",
    12: "Dari dalam kamar, terdengar suara kursi digeser. Pelan. Berhenti persis di balik pintu. Seperti ada yang baru saja duduk. Menghadapku.",
}

for n in range(1, 13):
    im = load_panel(n)
    if n in CAPTIONS:
        if n == 7:
            # clock fills the top of panel 7: caption goes to the bottom
            im = caption(im, CAPTIONS[n], y_top=im.size[1] - 210)
        else:
            im = caption(im, CAPTIONS[n])
    if n == 4:
        im = bubble(im, "Penghuni lantai dua tidak pernah bertahan lebih dari tiga bulan.",
                    tail="left")
    if n == 6:
        im = sfx(im, "KEDIP... KEDIP...")
    if n == 7:
        im = bubble_small(im, "Dimas...", tail_dx=340)
    if n == 12:
        im = sfx(im, "SREET...")
    im.convert("RGB").save(os.path.join(OUT, f"panel{n:02d}.jpg"), quality=82)
    print("panel", n, im.size)

# --- end card (panel 13) ---
card = Image.new("RGB", (W, 1180), (8, 8, 14))
d = ImageDraw.Draw(card)
def centered(text, fnt, y, fill):
    d.text(((W - d.textlength(text, font=fnt)) / 2, y), text, font=fnt, fill=fill)
centered("— EPISODE 2 SELESAI —", font(FB, 52), 330, (201, 162, 39))
centered("“Jangan Menjawab”", font(FB, 64), 440, (245, 242, 235))
centered("Bersambung ke Episode 3...", font(FR, 44), 590, (200, 200, 210))
centered("KOMIK JAGA MALAM", font(FB, 38), 1010, (140, 140, 150))
card.save(os.path.join(OUT, "panel13.jpg"), quality=85)
print("end card done")

# --- series cover (from panel 10 art, before overlays) — NO episode line ---
cov = load_panel(10)
cov = cov.crop((0, 0, W, 1500)).resize((W, 1500))
grad = Image.new("L", (1, 1500))
for y in range(1500):
    a = int(215 * max(0.0, 1 - y / 620)) if y < 620 else 0
    b = int(190 * max(0.0, (y - 1050) / 450)) if y > 1050 else 0
    grad.putpixel((0, y), max(a, b))
black = Image.new("RGB", (W, 1500), (0, 0, 0))
cov = Image.composite(black, cov, grad.resize((W, 1500)))
d = ImageDraw.Draw(cov)
t = "JAGA MALAM"
fnt = font(FB, 128)
d.text(((W - d.textlength(t, font=fnt)) / 2, 92), t, font=fnt,
       fill=(238, 232, 220), stroke_width=3, stroke_fill=(0, 0, 0))
t2 = "K O M I K"
fnt2 = font(FB, 62)
d.text(((W - d.textlength(t2, font=fnt2)) / 2, 252), t2, font=fnt2, fill=(201, 162, 39))
cov.save(os.path.join(BASE, "assets", "cover.jpg"), quality=85)
print("cover done (no episode line; launcher icon untouched)")
