#!/usr/bin/env python3
"""Assemble Komik Jaga Malam Episode 1 panels: captions, speech bubble, SFX, end card, cover."""
import glob, os, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.expanduser("~/workspace/komik-jaga-malam")
STAGE = os.path.join(BASE, "staging")
OUT = os.path.join(BASE, "assets", "ep1")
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
    """Dark translucent caption box across the top."""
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

def bubble(img, text, fnt_size=40):
    """One wide speech bubble at top with a tail pointing down-right (Bu Ratna)."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fnt = font(FB, fnt_size)
    lines = wrap(d, text, fnt, W - 2 * (40 + 34))
    lh = int(fnt_size * 1.38)
    box_h = len(lines) * lh + 44
    x0, y0, x1, y1 = 40, 30, W - 40, 30 + box_h
    # tail: triangle from bottom edge toward her mouth (right-center of panel)
    d.polygon([(x1 - 300, y1 - 2), (x1 - 190, y1 - 2), (x1 - 235, y1 + 95)],
              fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=(255, 255, 255, 255),
                        outline=(20, 20, 20, 255), width=4)
    y = y0 + 22
    for ln in lines:
        d.text((x0 + 34, y), ln, font=fnt, fill=(15, 15, 15, 255))
        y += lh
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
    f = sorted(glob.glob(os.path.join(STAGE, f"media-generation-panel{n:02d}-*.webp")))[0]
    im = Image.open(f).convert("RGB")
    h = round(im.size[1] * W / im.size[0])
    return im.resize((W, h), Image.LANCZOS)

CAPTIONS = {
    1: "Sudah sebelas tahun kamar nomor tujuh terkunci.",
    2: "Namaku Dimas. Penjaga malam Kos Melati, Bekasi. Ini malam pertamaku.",
    3: "Tugasku sederhana: memastikan gerbang terkunci, dan mencatat semua kejadian malam di buku jaga.",
    4: "Malam pertama, Bu Ratna, pemilik kos, memberiku tiga aturan.",
    6: "Gajinya dua kali lipat. Katanya, penjaga di kos ini tidak pernah bertahan lama. Waktu itu kupikir... itu cuma soal sepi.",
    7: "Jam 02.47 dini hari. Aku mendengarnya.",
    9: "Koridor lantai dua gelap. Lampu di depan kamar itu berkedip sekali... lalu padam.",
    10: "Persis seperti ada orang di dalam... yang meminta dibukakan.",
    11: "Kubuka buku jaga untuk mencatatnya. Dan tanganku berhenti.",
    12: "Halaman terakhir sudah terisi. Tanggalnya... malam ini. Dan di bawahnya tertulis NAMAKU — dengan tulisan tangan yang bukan tulisanku.",
}
RULES = ("Dengar baik-baik. Satu: jangan pernah membuka Kamar Tujuh. "
         "Dua: jangan menjawab suara apa pun dari lantai dua setelah tengah malam. "
         "Tiga: apa pun yang terjadi — CATAT. Jangan bertanya.")

for n in range(1, 13):
    im = load_panel(n)
    if n in CAPTIONS:
        im = caption(im, CAPTIONS[n])
    if n == 5:
        im = bubble(im, RULES)
    if n == 8:
        im = sfx(im, "TOK... TOK... TOK...")
        im = caption(im, "Tiga ketukan pelan... dari balik pintu Kamar Tujuh.",
                     y_top=im.size[1] - 210)
    im.convert("RGB").save(os.path.join(OUT, f"panel{n:02d}.jpg"), quality=82)
    print("panel", n, im.size)

# --- end card (panel 13) ---
card = Image.new("RGB", (W, 1180), (8, 8, 14))
d = ImageDraw.Draw(card)
def centered(text, fnt, y, fill):
    d.text(((W - d.textlength(text, font=fnt)) / 2, y), text, font=fnt, fill=fill)
centered("— EPISODE 1 SELESAI —", font(FB, 52), 330, (201, 162, 39))
centered("“Ketukan Pertama”", font(FB, 64), 440, (245, 242, 235))
centered("Bersambung ke Episode 2...", font(FR, 44), 590, (200, 200, 210))
centered("KOMIK JAGA MALAM", font(FB, 38), 1010, (140, 140, 150))
card.save(os.path.join(OUT, "panel13.jpg"), quality=85)
print("end card done")

# --- cover (from panel 8 art, before overlays) ---
cov = load_panel(8)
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
t3 = "Episode 1 — Ketukan Pertama"
fnt3 = font(FB, 50)
d.text(((W - d.textlength(t3, font=fnt3)) / 2, 1330), t3, font=fnt3,
       fill=(245, 242, 235), stroke_width=2, stroke_fill=(0, 0, 0))
cov.save(os.path.join(BASE, "assets", "cover.jpg"), quality=85)
print("cover done")

# --- launcher icon: square crop of cover center ---
icon = cov.crop((140, 330, 940, 1130)).resize((432, 432), Image.LANCZOS)
icon.save(os.path.join(BASE, "app/src/main/res/drawable/ic_launcher.png"))
print("icon done")
