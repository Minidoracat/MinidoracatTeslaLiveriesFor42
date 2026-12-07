"""外觀原圖的共用工具：讀主 MOD 資料包的線稿模板、畫字、輸出五張正交視圖。

視圖尺寸與方向照資料包 meta.json：left 是車頭在左、right 是車頭在右、top 是車頭朝上、
front 是車的右側在畫面左、rear 是車的左側在畫面左。透明像素在烘貼圖時填 --base 的底色。
"""
import json
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

MAIN_REPO = pathlib.Path("D:/github/MinidoracatTeslaFor42")
PACKS = MAIN_REPO / "temp" / "livery-packs"
VIEWS = ("left", "right", "top", "front", "rear")
FONTS = pathlib.Path("C:/Windows/Fonts")

# 模板的顏色分類（主 MOD export_pack.py 畫的）
PAINT_RGB = (220, 226, 232)
GLASS_RGB = (139, 180, 214)


def meta(car):
    return json.loads((PACKS / car / "meta.json").read_text(encoding="utf-8"))


def template(car, view):
    return Image.open(PACKS / car / f"template_{view}.png").convert("RGBA")


def paint_mask(car, view):
    """模板上可塗的車身像素（布林陣列）。"""
    t = np.asarray(template(car, view))
    return np.all(t[..., :3] == PAINT_RGB, axis=-1)


def font(name, size, variation=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if variation:
        f.set_variation_by_name(variation)
    return f


def blank(car, view):
    v = next(v for v in meta(car)["views"] if v["name"] == view)
    return Image.new("RGBA", (v["width"], v["height"]), (0, 0, 0, 0))


def hexrgb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def text(img, s, fnt, center, fill, *, height=None, width=None, stretch=1.0, stroke=0, stroke_fill=None, angle=0):
    """把字畫在 center，字身（不含上下留白）高 height 或寬 width；stretch 是橫向倍率。回傳字的外框。"""
    box = fnt.getbbox(s, stroke_width=stroke)
    w, h = box[2] - box[0], box[3] - box[1]
    layer = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((2 - box[0], 2 - box[1]), s, font=fnt, fill=fill,
                               stroke_width=stroke, stroke_fill=stroke_fill)
    sx = sy = 1.0
    if height:
        sy = height / h
        sx = sy
    if width:
        sx = width / w
        if not height:
            sy = sx
    sx *= stretch
    layer = layer.resize((max(1, round(layer.width * sx)), max(1, round(layer.height * sy))), Image.LANCZOS)
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    x, y = round(center[0] - layer.width / 2), round(center[1] - layer.height / 2)
    img.alpha_composite(layer, (x, y))
    return (x, y, x + layer.width, y + layer.height)


def polygon(img, pts, fill):
    ImageDraw.Draw(img).polygon([tuple(p) for p in pts], fill=fill)


def rect(img, box, fill):
    ImageDraw.Draw(img).rectangle(box, fill=fill)


def save_views(views, out_dir):
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, im in views.items():
        im.save(out_dir / f"{name}.png")
    return out_dir


def overlay(car, views, scale=0.5):
    """原圖疊在線稿上的對照圖（只給人看，不送進烘焙）。"""
    tiles = []
    for name in VIEWS:
        t = template(car, name)
        bg = Image.new("RGBA", t.size, (255, 255, 255, 255))
        bg.alpha_composite(t)
        bg.alpha_composite(views[name])
        lines = np.asarray(t)
        dark = (lines[..., 3] == 255) & (lines[..., :3].max(axis=-1) < 40)
        a = np.asarray(bg).copy()
        a[dark] = (255, 0, 255, 255)
        tiles.append(Image.fromarray(a).convert("RGB").resize((int(t.width * scale), int(t.height * scale))))
    left, right, top, front, rear = tiles
    w = left.width + top.width
    h = max(left.height + right.height + front.height, top.height)
    s = Image.new("RGB", (w, h), (255, 255, 255))
    s.paste(left, (0, 0))
    s.paste(right, (0, left.height))
    s.paste(front, (0, left.height + right.height))
    s.paste(rear, (front.width, left.height + right.height))
    s.paste(top, (left.width, 0))
    return s


# ---------------------------------------------------------------- 各款共用的顏色與畫法
INK = hexrgb("#17181a")
WHITE = hexrgb("#f1f1ee")
GOLD = hexrgb("#d2ab5f")


def sides(car, draw_side):
    """左右兩張側視圖：draw_side(img, X) 用左視圖的 x 座標畫，X() 換成這張圖的 x（右視圖左右對調，字照樣正著寫）。"""
    out = {}
    for v in ("left", "right"):
        img = blank(car, v)
        w = img.width
        draw_side(img, (lambda x, w=w: w - x) if v == "right" else (lambda x: x))
        out[v] = img
    return out


def box(X, x0, y0, x1, y1):
    a, b = sorted((X(x0), X(x1)))
    return (a, y0, b, y1)


def badge(img, center, r, ring, star):
    """自畫的七角星警徽（不用真實機關徽章）。"""
    cx, cy = center
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ring)
    d.ellipse((cx - r * 0.84, cy - r * 0.84, cx + r * 0.84, cy + r * 0.84), fill=INK)
    pts = []
    for k in range(14):
        a = -math.pi / 2 + k * math.pi / 7
        rr = r * (0.74 if k % 2 == 0 else 0.36)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=star)


def checker(img, x0, x1, y0, sq=16, rows=2, a=INK, b=WHITE):
    for r in range(rows):
        for i in range(int((x1 - x0) // sq) + 1):
            x = x0 + i * sq
            rect(img, (x, y0 + r * sq, x + sq - 1, y0 + (r + 1) * sq - 1), a if (i + r) % 2 == 0 else b)
