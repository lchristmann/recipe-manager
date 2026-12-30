#!/usr/bin/env python3
"""
Generates the demo's original, flat-style dish illustrations, recipe cards and avatars into ./images/.
Everything is drawn from scratch (CC0) - no photographs, nothing copyrighted.

    python3 database/demo/generate-images.py        # needs Pillow

Output is committed, so this only has to run when you want to change the artwork.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
W, H, S = 1200, 900, 2  # final size, supersampling factor
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


class Canvas:
    def __init__(self, bg1, bg2, w=W, h=H):
        self.w, self.h = w * S, h * S
        small = Image.new("RGB", (48, 48))
        px = small.load()
        c1, c2 = hexc(bg1), hexc(bg2)
        for y in range(48):
            for x in range(48):
                t = x / 48 * 0.4 + y / 48 * 0.6
                px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        base = small.resize((self.w, self.h), Image.BILINEAR)
        self.img = base.convert("RGBA")

    def layer(self):
        return Image.new("RGBA", self.img.size, (0, 0, 0, 0))

    def shadow(self, bbox, shape="ellipse", blur=22, off=(0, 18), alpha=70):
        l = self.layer()
        d = ImageDraw.Draw(l)
        b = [bbox[0] + off[0] * S, bbox[1] + off[1] * S, bbox[2] + off[0] * S, bbox[3] + off[1] * S]
        (d.ellipse if shape == "ellipse" else d.rounded_rectangle)(b, fill=(0, 0, 0, alpha))
        self.img = Image.alpha_composite(self.img, l.filter(ImageFilter.GaussianBlur(blur * S)))

    def draw(self):
        return ImageDraw.Draw(self.img)

    def save(self, path):
        out = self.img.convert("RGB").resize((self.w // S, self.h // S), Image.LANCZOS)
        out.save(path, "JPEG", quality=88, optimize=True)


def P(v):  # logical px -> supersampled px
    return int(v * S)


def disc(cv, cx, cy, r, col, shadow=True, ring=None):
    if shadow:
        cv.shadow((P(cx - r), P(cy - r), P(cx + r), P(cy + r)))
    d = cv.draw()
    d.ellipse((P(cx - r), P(cy - r), P(cx + r), P(cy + r)), fill=col)
    if ring:
        d.ellipse((P(cx - r * ring), P(cy - r * ring), P(cx + r * ring), P(cy + r * ring)), fill=shade(col, 0.96))


def blob(cv, cx, cy, rx, ry, col, rng=None, outline=None):
    d = cv.draw()
    d.ellipse((P(cx - rx), P(cy - ry), P(cx + rx), P(cy + ry)), fill=col, outline=outline, width=P(2) if outline else 0)


def scatter(cv, rng, cx, cy, radius, n, fn):
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        r = radius * math.sqrt(rng.uniform(0, 1))
        fn(cx + math.cos(a) * r, cy + math.sin(a) * r)


def leaf(cv, x, y, size, col, angle):
    d = cv.draw()
    pts = []
    for t in range(0, 21):
        u = t / 20
        w = math.sin(u * math.pi) * size * 0.45
        pts.append((u * size, -w))
    for t in range(20, -1, -1):
        u = t / 20
        w = math.sin(u * math.pi) * size * 0.45
        pts.append((u * size, w))
    ca, sa = math.cos(angle), math.sin(angle)
    d.polygon([(P(x + px * ca - py * sa), P(y + px * sa + py * ca)) for px, py in pts], fill=col)


def slice_lemon(cv, x, y, r):
    disc(cv, x, y, r, hexc("#F6D84A"), shadow=False)
    disc(cv, x, y, r * 0.86, hexc("#FBEA8E"), shadow=False)
    d = cv.draw()
    for i in range(8):
        a = i * math.tau / 8
        d.line((P(x), P(y), P(x + math.cos(a) * r * 0.82), P(y + math.sin(a) * r * 0.82)), fill=hexc("#F6D84A"), width=P(3))


# ---------------------------------------------------------------- scene builders
def plate(cv, cx=600, cy=450, r=330, col="#FFFFFF"):
    disc(cv, cx, cy, r, hexc(col))
    disc(cv, cx, cy, r * 0.78, hexc(col), shadow=False, ring=0.97)


def bowl(cv, rng, content, garnish=None, topping=None, cx=600, cy=450, r=310, rim="#F4F1EC"):
    disc(cv, cx, cy, r, hexc(rim))
    disc(cv, cx, cy, r * 0.86, shade(hexc(rim), 0.93), shadow=False)
    disc(cv, cx, cy, r * 0.8, hexc(content), shadow=False)
    if topping:
        col, n, size = topping
        scatter(cv, rng, cx, cy, r * 0.7, n, lambda x, y: blob(cv, x, y, size * rng.uniform(.7, 1.2), size * rng.uniform(.6, 1.1), hexc(col)))
    if garnish:
        for i in range(5):
            leaf(cv, cx + rng.uniform(-80, 60), cy + rng.uniform(-70, 60), 70, hexc(garnish), rng.uniform(0, math.tau))


def make_scene(slug, rng):
    s = {
        # slug: (bg1, bg2)
        "pancakes": ("#FBE7C6", "#F3C98B"), "shakshuka": ("#EAD9C4", "#D9B99A"), "tomato-soup": ("#E9F1E1", "#CFE3C0"),
        "chicken-curry": ("#FBEFC8", "#F2D58A"), "risotto": ("#EFE9DD", "#D7CBB2"), "lemon-salmon": ("#DDEBF0", "#B9D4DE"),
        "cookies": ("#EBD9C4", "#D2B48C"), "flourless-cake": ("#F2E2E6", "#DDBFC8"), "kaiserschmarrn": ("#E6EDF4", "#C9D8E8"),
        "linsensuppe": ("#EBE4D4", "#CDBF9D"), "kaesespaetzle": ("#F3E6C9", "#E0C58D"), "kartoffelsalat": ("#E5EFE0", "#C3D9B7"),
        "schnitzel": ("#F0E5D5", "#DBC5A5"), "apfelkuchen": ("#F4E3D3", "#E4C09B"), "zopf": ("#EFE3CF", "#DCC49C"),
        "overnight-oats": ("#E9E5F2", "#CFC5E6"), "scrambled-eggs": ("#E3EFE6", "#BFDCC8"), "greek-salad": ("#DFEFF5", "#B8D8E6"),
        "chickpea-curry": ("#F7E6C9", "#EBC48A"), "nice-cream": ("#F8E4EC", "#EFC3D4"), "banana-bread": ("#F2E6D3", "#DDC6A0"),
        "zimtschnecken": ("#F3E1D6", "#E2B9A0"), "brownies": ("#E7DDD6", "#C5B3A6"), "makronen": ("#F5EDE0", "#E3D2B4"),
    }[slug]
    cv = Canvas(*s)
    # wooden-ish table stripe for depth
    d = cv.draw()
    d.rectangle((0, P(H * 0.82), cv.w, cv.h), fill=shade(hexc(s[1]), 0.93))
    cx, cy = 600, 440

    if slug == "pancakes":
        plate(cv, cx, cy)
        for i in range(4):
            y = cy + 40 - i * 46
            cv.shadow((P(cx - 215), P(y - 55), P(cx + 215), P(y + 55)), blur=10, off=(0, 8), alpha=60)
            blob(cv, cx, y, 215, 62, hexc("#C98A3E"))
            blob(cv, cx, y - 6, 205, 54, hexc("#EDB566"))
        blob(cv, cx, cy - 142, 60, 28, hexc("#FFF0A8"))
        blob(cv, cx + 2, cy - 150, 44, 18, hexc("#FFE46B"))
        for dx in (-130, -60, 70, 140):
            blob(cv, cx + dx, cy - 70, 22, 70, hexc("#8E4A12"))
        scatter(cv, rng, cx, cy - 150, 140, 7, lambda x, y: disc(cv, x, y, 18, hexc("#6B2E8F"), shadow=False))
    elif slug == "shakshuka":
        disc(cv, cx, cy, 340, hexc("#2F2F33"))
        disc(cv, cx, cy, 300, hexc("#C8381F"), shadow=False)
        scatter(cv, rng, cx, cy, 250, 28, lambda x, y: blob(cv, x, y, rng.uniform(10, 24), rng.uniform(8, 18), hexc(rng.choice(["#A82A14", "#E1522E", "#8E2410"]))))
        for ex, ey in [(-110, -70), (100, -80), (-90, 90), (110, 80)]:
            blob(cv, cx + ex, cy + ey, 70, 62, hexc("#FFFFFF"))
            disc(cv, cx + ex, cy + ey, 30, hexc("#F5B617"), shadow=False)
        for _ in range(9):
            leaf(cv, cx + rng.uniform(-200, 180), cy + rng.uniform(-190, 170), 46, hexc("#5C9A3E"), rng.uniform(0, math.tau))
    elif slug in ("tomato-soup", "linsensuppe", "chicken-curry", "chickpea-curry"):
        c = {"tomato-soup": "#D8472A", "linsensuppe": "#B4803C", "chicken-curry": "#E9A526", "chickpea-curry": "#D98A2B"}[slug]
        top = {"tomato-soup": None, "linsensuppe": ("#E07B2B", 16, 20), "chicken-curry": ("#F4D9A0", 12, 30), "chickpea-curry": ("#E9C97E", 26, 22)}[slug]
        bowl(cv, rng, c, garnish="#4F8F3A" if slug in ("tomato-soup", "chicken-curry") else None, topping=top)
        if slug == "tomato-soup":
            d = cv.draw()
            d.arc((P(cx - 80), P(cy - 60), P(cx + 80), P(cy + 40)), 0, 360, fill=hexc("#FFF3E2"), width=P(14))
    elif slug == "risotto":
        plate(cv, cx, cy)
        blob(cv, cx, cy, 235, 190, hexc("#F1E3B8"))
        scatter(cv, rng, cx, cy, 190, 90, lambda x, y: blob(cv, x, y, 12, 5, hexc("#FFF6D6")))
        scatter(cv, rng, cx, cy, 170, 14, lambda x, y: blob(cv, x, y, rng.uniform(22, 36), rng.uniform(16, 24), hexc("#8A6B4A")))
        for _ in range(6):
            leaf(cv, cx + rng.uniform(-110, 80), cy + rng.uniform(-90, 70), 52, hexc("#4F8F3A"), rng.uniform(0, math.tau))
    elif slug == "lemon-salmon":
        plate(cv, cx, cy)
        cv.shadow((P(cx - 210), P(cy - 90), P(cx + 60), P(cy + 120)), shape="rounded", blur=8, off=(0, 8), alpha=60)
        d = cv.draw()
        d.rounded_rectangle((P(cx - 210), P(cy - 100), P(cx + 60), P(cy + 110)), radius=P(70), fill=hexc("#F2866A"))
        for i in range(5):
            d.arc((P(cx - 200 + i * 10), P(cy - 80 + i * 36), P(cx + 50 - i * 5), P(cy - 20 + i * 36)), 200, 340, fill=hexc("#FBC0AC"), width=P(8))
        scatter(cv, rng, cx + 140, cy + 20, 100, 9, lambda x, y: blob(cv, x, y, rng.uniform(34, 46), rng.uniform(26, 34), hexc(rng.choice(["#E5BC6C", "#D8A24C"]))))
        slice_lemon(cv, cx - 60, cy - 120, 52)
        slice_lemon(cv, cx + 10, cy + 70, 46)
        for _ in range(8):
            leaf(cv, cx + rng.uniform(-170, 20), cy + rng.uniform(-60, 80), 40, hexc("#5C9A3E"), rng.uniform(0, math.tau))
    elif slug == "cookies":
        for x, y, r in [(470, 340, 130), (700, 380, 140), (560, 570, 135), (790, 590, 120)]:
            disc(cv, x, y, r, hexc("#C98B4A"))
            disc(cv, x, y, r * .86, hexc("#DDA562"), shadow=False)
            scatter(cv, rng, x, y, r * .75, 7, lambda a, b: blob(cv, a, b, rng.uniform(16, 24), rng.uniform(13, 20), hexc("#4A2A18")))
    elif slug in ("flourless-cake", "apfelkuchen", "brownies", "banana-bread", "zimtschnecken", "makronen"):
        if slug == "flourless-cake":
            disc(cv, cx, cy, 300, hexc("#3B2118"))
            disc(cv, cx, cy, 262, hexc("#4B2A1E"), shadow=False)
            for i in range(20):
                a = i * math.tau / 20
                d = cv.draw()
                d.line((P(cx), P(cy), P(cx + math.cos(a) * 250), P(cy + math.sin(a) * 250)), fill=hexc("#5A3526"), width=P(2))
            for _ in range(14):
                x, y = cx + rng.uniform(-140, 140), cy + rng.uniform(-140, 140)
                disc(cv, x, y, 24, hexc("#C2224A"), shadow=False)
            scatter(cv, rng, cx, cy, 200, 60, lambda x, y: blob(cv, x, y, 4, 4, hexc("#F5E9DC")))
        elif slug == "apfelkuchen":
            disc(cv, cx, cy, 310, hexc("#B97B3C"))
            disc(cv, cx, cy, 275, hexc("#D9A25E"), shadow=False)
            scatter(cv, rng, cx, cy, 260, 160, lambda x, y: blob(cv, x, y, rng.uniform(8, 16), rng.uniform(7, 13), hexc(rng.choice(["#BB7F3F", "#E8BE80", "#C9924E"]))))
            scatter(cv, rng, cx, cy, 250, 150, lambda x, y: blob(cv, x, y, 3, 3, hexc("#FFFDF4")))
        elif slug == "brownies":
            for i, (x, y) in enumerate([(430, 330), (640, 330), (430, 540), (640, 540), (850, 430)]):
                cv.shadow((P(x - 95), P(y - 95), P(x + 95), P(y + 95)), shape="rounded", blur=10, off=(0, 10), alpha=70)
                cv.draw().rounded_rectangle((P(x - 100), P(y - 100), P(x + 100), P(y + 100)), radius=P(14), fill=hexc("#3A2118"))
                cv.draw().rounded_rectangle((P(x - 86), P(y - 86), P(x + 86), P(y + 86)), radius=P(10), fill=hexc("#4D2B1D"))
                scatter(cv, rng, x, y, 70, 5, lambda a, b: blob(cv, a, b, 9, 7, hexc("#6B4130")))
        elif slug == "banana-bread":
            cv.shadow((P(260), P(300), P(940), P(660)), shape="rounded", blur=16, off=(0, 20), alpha=80)
            d = cv.draw()
            d.rounded_rectangle((P(260), P(330), P(940), P(650)), radius=P(40), fill=hexc("#8F5A2A"))
            d.pieslice((P(240), P(230), P(960), P(520)), 180, 360, fill=hexc("#B67A3A"))
            d.line((P(300), P(380), P(900), P(380)), fill=hexc("#8F5A2A"), width=P(10))
            scatter(cv, rng, 600, 340, 220, 10, lambda x, y: blob(cv, x, y, 22, 14, hexc("#7C4A20")))
            for i in range(3):
                blob(cv, 360 + i * 200, 590, 70, 28, hexc("#F7E3A0"))
        elif slug == "zimtschnecken":
            for x, y in [(430, 330), (700, 330), (430, 590), (700, 590), (565, 460)]:
                disc(cv, x, y, 115, hexc("#CF9255"))
                disc(cv, x, y, 98, hexc("#E4B070"), shadow=False)
                for k in range(0, 360 * 3, 14):
                    a, rr = math.radians(k), k / (360 * 3) * 84
                    disc(cv, x + math.cos(a) * rr, y + math.sin(a) * rr, 7, hexc("#7A3E1A"), shadow=False)
                d = cv.draw()
                d.arc((P(x - 90), P(y - 90), P(x + 90), P(y + 90)), 30, 250, fill=hexc("#FFF6EA"), width=P(10))
        else:  # makronen
            plate(cv, cx, cy, 340)
            for _ in range(24):
                a, rr = rng.uniform(0, math.tau), 250 * math.sqrt(rng.uniform(0, 1))
                x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
                disc(cv, x, y, 44, hexc("#D9A864"), shadow=True)
                disc(cv, x - 6, y - 8, 32, hexc("#EDC985"), shadow=False)
    elif slug == "kaiserschmarrn":
        plate(cv, cx, cy)
        for _ in range(30):
            a, rr = rng.uniform(0, math.tau), 230 * math.sqrt(rng.uniform(0, 1))
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            w, h = rng.uniform(46, 78), rng.uniform(36, 56)
            cv.draw().rounded_rectangle((P(x - w / 2), P(y - h / 2), P(x + w / 2), P(y + h / 2)), radius=P(14), fill=hexc(rng.choice(["#D79A44", "#E6B15C", "#C98630"])))
        scatter(cv, rng, cx, cy, 250, 350, lambda x, y: blob(cv, x, y, 4, 4, hexc("#FFFFFF")))
        for _ in range(7):
            disc(cv, cx + rng.uniform(-200, 200), cy + rng.uniform(-170, 170), rng.uniform(10, 16), hexc("#7B2D4F"), shadow=False)
    elif slug == "kaesespaetzle":
        plate(cv, cx, cy)
        scatter(cv, rng, cx, cy, 220, 90, lambda x, y: blob(cv, x, y, rng.uniform(26, 40), rng.uniform(10, 16), hexc(rng.choice(["#E9CE8F", "#E0BF78", "#F0D9A1"]))))
        scatter(cv, rng, cx, cy, 200, 26, lambda x, y: blob(cv, x, y, rng.uniform(30, 48), rng.uniform(14, 20), hexc("#F7C94B")))
        scatter(cv, rng, cx, cy, 200, 30, lambda x, y: blob(cv, x, y, rng.uniform(14, 24), rng.uniform(6, 10), hexc("#8B5420")))
        for _ in range(12):
            d = cv.draw()
            x, y = cx + rng.uniform(-170, 170), cy + rng.uniform(-150, 150)
            d.line((P(x), P(y), P(x + 30), P(y + rng.uniform(-10, 10))), fill=hexc("#4E9A3A"), width=P(5))
    elif slug == "kartoffelsalat":
        bowl(cv, rng, "#F2E3B2", garnish=None, topping=None)
        scatter(cv, rng, cx, cy, 200, 38, lambda x, y: blob(cv, x, y, rng.uniform(38, 54), rng.uniform(30, 40), hexc(rng.choice(["#EFD98C", "#E8CD76", "#F5E3A6"])), outline=hexc("#D9BE6A")))
        for _ in range(26):
            d = cv.draw()
            x, y = cx + rng.uniform(-200, 200), cy + rng.uniform(-170, 170)
            d.line((P(x), P(y), P(x + 26), P(y - 16)), fill=hexc("#4E9A3A"), width=P(6))
    elif slug == "schnitzel":
        plate(cv, cx, cy)
        cv.shadow((P(cx - 260), P(cy - 150), P(cx + 260), P(cy + 150)), blur=10, off=(0, 10), alpha=70)
        pts = []
        for t in range(0, 360, 6):
            a = math.radians(t)
            rr = 1 + 0.07 * math.sin(a * 5) + 0.05 * math.sin(a * 3)
            pts.append((P(cx - 20 + math.cos(a) * 260 * rr), P(cy + math.sin(a) * 150 * rr)))
        cv.draw().polygon(pts, fill=hexc("#D79A3F"))
        scatter(cv, rng, cx - 20, cy, 200, 70, lambda x, y: blob(cv, x, y, rng.uniform(14, 30), rng.uniform(10, 20), hexc(rng.choice(["#E8B866", "#C98A2E", "#EBC47C"]))))
        slice_lemon(cv, cx + 190, cy + 130, 58)
        for _ in range(5):
            leaf(cv, cx - 40 + rng.uniform(-60, 120), cy - 150 + rng.uniform(-10, 10), 46, hexc("#4F8F3A"), rng.uniform(0, math.tau))
    elif slug == "zopf":
        cv.shadow((P(230), P(380), P(980), P(500)), shape="rounded", blur=18, off=(0, 40), alpha=70)
        for k in range(8):
            x = 270 + k * 95
            ys = 420 + (35 if k % 2 == 0 else -35)
            blob(cv, x, ys, 120, 62, hexc("#C98A38"))
            blob(cv, x, ys - 8, 108, 50, hexc("#E3A850"))
        for k in range(8):
            x = 270 + k * 95
            ys = 420 + (-35 if k % 2 == 0 else 35)
            blob(cv, x + 45, ys, 120, 62, hexc("#C98A38"))
            blob(cv, x + 45, ys - 8, 108, 50, hexc("#E3A850"))
        for _ in range(70):
            blob(cv, rng.uniform(290, 900), rng.uniform(395, 445), 5, 3, hexc("#FFF8E6"))
    elif slug == "overnight-oats":
        cv.shadow((P(430), P(190), P(770), P(740)), shape="rounded", blur=14, off=(0, 20), alpha=70)
        d = cv.draw()
        d.rounded_rectangle((P(430), P(200), P(770), P(730)), radius=P(40), fill=hexc("#F6F3FA"))
        d.rounded_rectangle((P(446), P(250), P(754), P(716)), radius=P(30), fill=hexc("#EADFC9"))
        d.rounded_rectangle((P(446), P(440), P(754), P(716)), radius=P(30), fill=hexc("#B03A6F"))
        d.rectangle((P(446), P(440), P(754), P(560)), fill=hexc("#B03A6F"))
        d.rounded_rectangle((P(446), P(250), P(754), P(450)), radius=P(30), fill=hexc("#EFE3CC"))
        scatter(cv, rng, 600, 600, 130, 18, lambda x, y: disc(cv, x, y, 18, hexc("#6B2E8F"), shadow=False))
        scatter(cv, rng, 600, 330, 120, 14, lambda x, y: blob(cv, x, y, 14, 7, hexc("#D3BC8E")))
        d.rounded_rectangle((P(420), P(180), P(780), P(222)), radius=P(14), fill=hexc("#C9C2D6"))
        for x, y in [(520, 480), (680, 510), (600, 440)]:
            disc(cv, x, y, 24, hexc("#7A2250"), shadow=False)
    elif slug == "scrambled-eggs":
        plate(cv, cx, cy)
        scatter(cv, rng, cx, cy, 190, 22, lambda x, y: blob(cv, x, y, rng.uniform(46, 78), rng.uniform(32, 52), hexc(rng.choice(["#FADC4F", "#F7CF34", "#FCE675"]))))
        for _ in range(40):
            d = cv.draw()
            x, y = cx + rng.uniform(-200, 200), cy + rng.uniform(-170, 170)
            d.line((P(x), P(y), P(x + 20), P(y - 14)), fill=hexc("#3F8E34"), width=P(5))
    elif slug == "greek-salad":
        bowl(cv, rng, "#F3EEE6")
        scatter(cv, rng, cx, cy, 210, 15, lambda x, y: cv.draw().rounded_rectangle((P(x - 34), P(y - 34), P(x + 34), P(y + 34)), radius=P(10), fill=hexc("#D9402A")))
        scatter(cv, rng, cx, cy, 210, 13, lambda x, y: disc(cv, x, y, 30, hexc("#9CCB6E"), shadow=False, ring=0.65))
        scatter(cv, rng, cx, cy, 200, 9, lambda x, y: cv.draw().rounded_rectangle((P(x - 28), P(y - 28), P(x + 28), P(y + 28)), radius=P(6), fill=hexc("#FFFFFF")))
        scatter(cv, rng, cx, cy, 200, 8, lambda x, y: disc(cv, x, y, 18, hexc("#3A2A3E"), shadow=False, ring=0.4))
        scatter(cv, rng, cx, cy, 200, 8, lambda x, y: blob(cv, x, y, 34, 7, hexc("#B35BA0")))
    elif slug == "nice-cream":
        cv.shadow((P(500), P(790), P(700), P(830)), blur=10, off=(0, 10), alpha=60)
        d = cv.draw()
        d.polygon([(P(480), P(520)), (P(720), P(520)), (P(600), P(820))], fill=hexc("#D9A25A"))
        for i in range(6):
            d.line((P(490 + i * 36), P(520), P(600), P(820)), fill=hexc("#B97F3C"), width=P(4))
        disc(cv, 600, 440, 150, hexc("#F6DAE3"))
        disc(cv, 600, 300, 130, hexc("#F3C5D4"))
        disc(cv, 600, 190, 80, hexc("#EEB0C4"))
        scatter(cv, rng, 600, 330, 130, 12, lambda x, y: disc(cv, x, y, 8, hexc("#5C3A2A"), shadow=False))
        disc(cv, 600, 108, 24, hexc("#C2224A"), shadow=False)
    return cv


def recipe_card(slug, title, col):
    cv = Canvas("#E4DCCD", "#CFC3AE", 900, 1200)
    cv.shadow((P(80), P(80), P(820), P(1120)), shape="rounded", blur=18, off=(6, 16), alpha=80)
    d = cv.draw()
    d.rounded_rectangle((P(80), P(80), P(820), P(1120)), radius=P(18), fill=hexc("#FFFDF6"))
    d.rectangle((P(80), P(80), P(820), P(190)), fill=hexc(col))
    f = ImageFont.truetype(BOLD, P(44))
    d.text((P(450), P(135)), title, font=f, fill=hexc("#FFFFFF"), anchor="mm")
    small = ImageFont.truetype(SANS, P(26))
    rng = random.Random(slug)
    y = 250
    d.text((P(130), P(y)), "INGREDIENTS · ZUTATEN", font=small, fill=hexc("#8A7F6B"))
    y += 60
    for _ in range(7):
        d.ellipse((P(130), P(y + 8), P(146), P(y + 24)), fill=hexc(col))
        d.line((P(170), P(y + 16), P(170 + rng.randint(260, 520)), P(y + 16)), fill=hexc("#CFC8B6"), width=P(8))
        y += 54
    y += 30
    d.text((P(130), P(y)), "METHOD · ZUBEREITUNG", font=small, fill=hexc("#8A7F6B"))
    y += 60
    for i in range(5):
        d.text((P(130), P(y)), f"{i + 1}.", font=small, fill=hexc(col))
        for j in range(2):
            d.line((P(185), P(y + 16 + j * 26), P(185 + rng.randint(380, 560)), P(y + 16 + j * 26)), fill=hexc("#D8D1C0"), width=P(7))
        y += 84
    return cv


def avatar(name, letter, col):
    cv = Canvas(col, shade(hexc(col), 0.8) and "#%02x%02x%02x" % shade(hexc(col), 0.8), 512, 512)
    d = cv.draw()
    f = ImageFont.truetype(BOLD, P(250))
    d.text((P(256), P(270)), letter, font=f, fill=(255, 255, 255), anchor="mm")
    return cv


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    slugs = ["pancakes", "shakshuka", "tomato-soup", "chicken-curry", "risotto", "lemon-salmon", "cookies", "flourless-cake",
             "kaiserschmarrn", "linsensuppe", "kaesespaetzle", "kartoffelsalat", "schnitzel", "apfelkuchen", "zopf", "overnight-oats",
             "scrambled-eggs", "greek-salad", "chickpea-curry", "nice-cream", "banana-bread", "zimtschnecken", "brownies", "makronen"]
    for slug in slugs:
        make_scene(slug, random.Random(slug)).save(os.path.join(OUT, f"{slug}.jpg"))
        print("scene", slug)
    recipe_card("cookies", "Chocolate Chip Cookies", "#B5733A").save(os.path.join(OUT, "cookies-card.jpg"))
    recipe_card("zopf", "Sonntagszopf", "#C48A3A").save(os.path.join(OUT, "zopf-card.jpg"))
    for n, l, c in [("demo", "D", "#4C8DF6"), ("lena", "L", "#E0699A"), ("jonas", "J", "#3FA37C"), ("mia", "M", "#E69A3A")]:
        avatar(n, l, c).save(os.path.join(OUT, f"avatar-{n}.jpg"))
