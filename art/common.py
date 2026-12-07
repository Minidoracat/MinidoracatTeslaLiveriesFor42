"""外觀原圖的共用工具：讀主 MOD 資料包的線稿模板、畫字、輸出五張正交視圖。

視圖尺寸與方向照資料包 meta.json：left 是車頭在左、right 是車頭在右、top 是車頭朝上、
front 是車的右側在畫面左、rear 是車的左側在畫面左。透明像素在烘貼圖時填 --base 的底色。
"""
import json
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
