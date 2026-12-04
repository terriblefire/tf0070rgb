#!/usr/bin/env python3
"""Render a top-side picture of an EAGLE board straight from the .brd XML.

Draws the solder mask, the top copper visible through the mask, the pads and
holes, the silkscreen (layer 21) and simple models of the fitted parts.
Inner layers and the bottom side are not drawn.

Usage: render_board.py <board.brd> <out.png> [px_per_mm]
Needs Pillow.
"""
import math
import re
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BRD, OUT = sys.argv[1], sys.argv[2]
S = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0   # pixels per mm
SS = 2                                                   # supersampling

MASK = (22, 92, 52)
MASK_CU = (40, 128, 70)            # copper under mask
SUBSTRATE = (190, 170, 110)
PAD = (214, 178, 92)               # ENIG-ish
PAD_EDGE = (170, 132, 60)
SILK = (240, 240, 236)
HOLE = (18, 18, 18)
BG = (255, 255, 255)

root = ET.parse(BRD).getroot()
pkgs = {p.get("name"): p for p in root.iter("package")}

# board outline (layer 20)
xs, ys = [], []
for w in root.find(".//plain").findall("wire"):
    if w.get("layer") == "20":
        xs += [float(w.get("x1")), float(w.get("x2"))]
        ys += [float(w.get("y1")), float(w.get("y2"))]
BX0, BX1, BY0, BY1 = min(xs), max(xs), min(ys), max(ys)
M = 2.0                                                  # margin, mm
K = S * SS
W = int((BX1 - BX0 + 2 * M) * K)
H = int((BY1 - BY0 + 2 * M) * K)


def T(x, y):
    return ((x - BX0 + M) * K, (BY1 + M - y) * K)


def font(size_mm, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    try:
        return ImageFont.truetype(name, max(6, int(size_mm * K)))
    except OSError:
        return ImageFont.load_default()


def xform(el):
    """element -> function(px, py) giving board coordinates, plus rotation in degrees."""
    x0, y0 = float(el.get("x")), float(el.get("y"))
    rot = el.get("rot", "R0")
    mirror = rot.startswith("M")
    ang = float(re.sub(r"[^0-9.]", "", rot) or 0)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def f(px, py):
        if mirror:
            px = -px
        return x0 + px * c - py * s, y0 + px * s + py * c
    return f, ang


def rect_poly(f, cx, cy, dx, dy, rot=0.0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for ux, uy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, py = ux * dx / 2, uy * dy / 2
        pts.append(f(cx + px * c - py * s, cy + px * s + py * c))
    return [T(*p) for p in pts]


def seg(d, x1, y1, x2, y2, w, col):
    d.line([T(x1, y1), T(x2, y2)], fill=col, width=max(1, int(w * K)))
    r = w / 2
    for x, y in ((x1, y1), (x2, y2)):
        X, Y = T(x, y)
        d.ellipse([X - r * K, Y - r * K, X + r * K, Y + r * K], fill=col)


def disk(d, x, y, r, col):
    X, Y = T(x, y)
    d.ellipse([X - r * K, Y - r * K, X + r * K, Y + r * K], fill=col)


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

# board edge (bare substrate shows as a thin rim) and solder mask
d.rectangle([*T(BX0, BY1), *T(BX1, BY0)], fill=SUBSTRATE)
inset = 0.12
d.rectangle([*T(BX0 + inset, BY1 - inset), *T(BX1 - inset, BY0 + inset)], fill=MASK)

# top copper seen through the mask: tracks and via rings
for sig in root.iter("signal"):
    for w in sig.findall("wire"):
        if w.get("layer") == "1":
            seg(d, float(w.get("x1")), float(w.get("y1")), float(w.get("x2")), float(w.get("y2")),
                float(w.get("width")), MASK_CU)
    for v in sig.findall("via"):
        disk(d, float(v.get("x")), float(v.get("y")), float(v.get("diameter") or 0.6) / 2, MASK_CU)
# vias are tented: only the drill shows, darkened
for sig in root.iter("signal"):
    for v in sig.findall("via"):
        disk(d, float(v.get("x")), float(v.get("y")), float(v.get("drill")) / 2, (12, 50, 28))

# pads
for el in root.iter("element"):
    f, ang = xform(el)
    for p in pkgs[el.get("package")]:
        if p.tag == "smd" and p.get("layer") == "1":
            prot = float(re.sub(r"[^0-9.]", "", p.get("rot", "R0")) or 0)
            poly = rect_poly(f, float(p.get("x")), float(p.get("y")), float(p.get("dx")), float(p.get("dy")), prot)
            d.polygon(poly, fill=PAD, outline=PAD_EDGE)
        elif p.tag == "pad":
            x, y = f(float(p.get("x")), float(p.get("y")))
            dia = float(p.get("diameter") or 1.25)
            if p.get("shape") == "square":
                d.polygon(rect_poly(f, float(p.get("x")), float(p.get("y")), dia, dia), fill=PAD, outline=PAD_EDGE)
            else:
                disk(d, x, y, dia / 2, PAD)
            disk(d, x, y, float(p.get("drill")) / 2, HOLE)

# silkscreen: package layer 21 + board plain layer 21
def silk_items(items, f):
    for ch in items:
        if ch.get("layer") != "21":
            continue
        w = float(ch.get("width") or 0.127)
        if ch.tag == "wire":
            x1, y1 = f(float(ch.get("x1")), float(ch.get("y1")))
            x2, y2 = f(float(ch.get("x2")), float(ch.get("y2")))
            seg(d, x1, y1, x2, y2, max(w, 0.15), SILK)
        elif ch.tag == "circle":
            x, y = f(float(ch.get("x")), float(ch.get("y")))
            r = float(ch.get("radius"))
            X, Y = T(x, y)
            d.ellipse([X - r * K, Y - r * K, X + r * K, Y + r * K], outline=SILK, width=max(1, int(max(w, 0.15) * K)))
        elif ch.tag == "text" and ch.text and not ch.text.startswith(">"):
            x, y = f(float(ch.get("x")), float(ch.get("y")))
            fnt = font(float(ch.get("size")) * 1.1, bold=True)
            if "\n" in ch.text:      # multi-line: EAGLE centres the block on (x, y)
                bb = d.multiline_textbbox((0, 0), ch.text, font=fnt, align="center", spacing=int(0.25 * K))
                X, Y = T(x, y)
                if ch.get("align") == "center":
                    X, Y = X - bb[2] / 2, Y - bb[3] / 2
                d.multiline_text((X, Y), ch.text, fill=SILK, font=fnt, align="center", spacing=int(0.25 * K))
            else:
                anchor = {"bottom-right": "rb", "bottom-center": "mb", "top-center": "mt",
                          "center": "mm"}.get(ch.get("align"), "lb")
                d.text(T(x, y), ch.text, fill=SILK, font=fnt, anchor=anchor)

for el in root.iter("element"):
    f, _ = xform(el)
    silk_items(pkgs[el.get("package")], f)
silk_items(root.find(".//plain"), lambda x, y: (x, y))

# parts
BODY = {   # package: (body dx, dy, colour, lead style)
    "SOIC-14": (8.65, 3.9, (30, 30, 32), "gull"),
    "SOIC-20W": (12.8, 7.5, (30, 30, 32), "gull"),
    "SOT-23": (2.9, 1.3, (34, 34, 36), "gull"),
    "R0402": (1.0, 0.5, (28, 28, 28), "chip"),
    "C0402": (1.0, 0.5, (176, 140, 96), "chip"),
    "C0805": (2.0, 1.25, (176, 140, 96), "chip"),
}
LEAD = (200, 200, 205)
shadow = Image.new("L", (W, H), 0)
sd = ImageDraw.Draw(shadow)
for el in root.iter("element"):
    pk = el.get("package")
    if pk in BODY:
        f, ang = xform(el)
        bx, by = BODY[pk][:2]
        sd.polygon(rect_poly(lambda x, y: f(x + 0.12, y - 0.12), 0, 0, bx, by), fill=150)
shadow = shadow.filter(ImageFilter.GaussianBlur(0.25 * K))
img.paste((0, 0, 0), (0, 0), shadow.point(lambda v: int(v * 0.55)))
d = ImageDraw.Draw(img)

for el in root.iter("element"):
    pk = el.get("package")
    if pk not in BODY:
        continue
    f, ang = xform(el)
    bx, by, col, style = BODY[pk]
    if style == "gull":
        # leads from the body edge onto each pad
        for p in pkgs[pk]:
            if p.tag != "smd":
                continue
            px, py = float(p.get("x")), float(p.get("y"))
            ly = (abs(py) + by / 2) / 2
            ldy = abs(py) - by / 2 + float(p.get("dy")) * 0.35
            d.polygon(rect_poly(f, px, math.copysign(ly + 0.1, py), min(0.45, float(p.get("dx")) * 0.7), ldy), fill=LEAD)
        d.polygon(rect_poly(f, 0, 0, bx, by), fill=col)
        # pin-1 dimple
        p1 = next(p for p in pkgs[pk] if p.tag == "smd" and p.get("name") == "1")
        if pk != "SOT-23":
            x, y = f(float(p1.get("x")) + 0.3, -by / 2 + 0.55)
            disk(d, x, y, 0.28, (55, 55, 58))
        val = el.get("value", "")
        size = 0.9 if pk.startswith("SOIC") else 0.45
        cx, cy = f(0, 0)
        fnt = font(size, bold=True)
        tw = d.textbbox((0, 0), val, font=fnt)
        tile = Image.new("RGBA", (tw[2] + 4, tw[3] + 4), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((2, 2), val, fill=(170, 170, 170, 255), font=fnt)
        tile = tile.rotate(ang, expand=True)
        X, Y = T(cx, cy)
        img.paste(tile, (int(X - tile.width / 2), int(Y - tile.height / 2)), tile)
        d = ImageDraw.Draw(img)
    else:
        # chip part: tinned end caps + body
        d.polygon(rect_poly(f, 0, 0, bx, by), fill=col)
        cap = bx * 0.22
        for sx in (-1, 1):
            d.polygon(rect_poly(f, sx * (bx / 2 - cap / 2), 0, cap, by), fill=LEAD)

img = img.resize((W // SS, H // SS), Image.LANCZOS)
img.save(OUT)
print("wrote %s (%dx%d, %.1f x %.1f mm board)" % (OUT, img.width, img.height, BX1 - BX0, BY1 - BY0))
