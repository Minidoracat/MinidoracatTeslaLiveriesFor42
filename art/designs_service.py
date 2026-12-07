"""第二批：service 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Model S（左視圖 2048×704）：前門 x 700–1095、後門 x 1100–約 1390（後緣斜，門檻處約 1300）、門 y 約 285–535；
門把前門 x 984–1059 y 317–331、後門 x 1359–1433 y 297–310；top 1024×2048 引擎蓋 y 140–560、x 約 240–800。
Model X（左視圖 2048×768）：前門 x 668–1080、y 345–585；鷗翼門 x 1090–1370、y 300–590；
門把一條橫跨兩門 x 1019–1176 y 349–361；top 1088×2048 引擎蓋 y 150–530、中心 x 544。
Model Y 門把：前門 x 992–1068 y 353–366、後門 x 1361–1434 y 330–346；top 引擎蓋 y 180–560。
"""
import math

from PIL import Image, ImageDraw

from common import INK, WHITE, blank, box, font, hexrgb, polygon, rect, sides, text


def _layer(img, size, center, draw, angle=0):
    """在 size×size 的透明圖層上畫 draw(layer, d)，轉 angle 度後貼到 img 的 center。"""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw(layer, ImageDraw.Draw(layer))
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC)
    img.alpha_composite(layer, (round(center[0] - size / 2), round(center[1] - size / 2)))


# ---------------------------------------------------------------- C4 Model S Mobile Mechanics
# 原版 Mobile Mechanics 廂型車：黃綠車身、深橄欖色斜體 MM、TEL: 555-4415、車尾紅白斜紋（取自原版貼圖的顏色）
MM_GREEN = hexrgb("#b4b44a")
MM_OLIVE = hexrgb("#2c2b12")
MM_RED = hexrgb("#e2280c")
# M 的外框（單位方塊，y 向下），四筆粗畫
_M = [(0, 1), (0, 0), (0.25, 0), (0.5, 0.42), (0.75, 0), (1, 0), (1, 1), (0.77, 1), (0.77, 0.42),
      (0.58, 0.74), (0.42, 0.74), (0.23, 0.42), (0.23, 1)]


def _mm(d, x0, y0, h, fill, slant=0.28):
    """自畫的斜體 MM 字標：左上角 (x0, y0)、字高 h；寬約 2.1 h。"""
    w, gap = 0.95 * h, 0.12 * h
    for k in range(2):
        ox = x0 + k * (w + gap)
        d.polygon([(ox + px * w + (1 - py) * slant * h, y0 + py * h) for px, py in _M], fill=fill)


def _mm_at(img, center, h, fill, angle=0):
    width = (2 * 0.95 + 0.12 + 0.28) * h
    size = int(width + 20)
    _layer(img, size, center, lambda l, d: _mm(d, (size - width) / 2, (size - h) / 2, h, fill), angle)


def _hazard(img, x0, y0, x1, y1, band=40):
    """紅白 45° 斜紋（原版車尾那種）。"""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((x0, y0, x1, y1), fill=WHITE)
    h = y1 - y0
    for k, x in enumerate(range(x0 - h, x1 + h, band)):
        if k % 2 == 0:
            d.polygon([(x, y1), (x + band, y1), (x + band + h, y0), (x + h, y0)], fill=MM_RED)
    clip = Image.new("L", img.size, 0)
    ImageDraw.Draw(clip).rectangle((x0, y0, x1, y1), fill=255)
    img.paste(layer, (0, 0), clip)


def mobile_mechanics_models(car):
    cond = font("bahnschrift.ttf", 220, "Bold Condensed")
    semi = font("bahnschrift.ttf", 220, "Bold SemiCondensed")

    def side(img, X):
        rect(img, box(X, 600, 532, 1400, 580), MM_GREEN)                 # 門檻黃綠條（兩輪之間）
        _mm_at(img, (X(895), 438), 160, MM_OLIVE)                       # 前門：門把下方整個門高
        text(img, "MOBILE", cond, (X(1235), 372), MM_OLIVE, height=60)
        text(img, "MECHANICS", cond, (X(1225), 446), MM_OLIVE, height=60)
        text(img, "TEL: 555-4415", semi, (X(1205), 505), MM_OLIVE, height=34)

    v = sides(car, side)
    top = v["top"] = blank(car, "top")
    _mm_at(top, (512, 430), 170, MM_OLIVE, angle=180)                  # 引擎蓋的字從車頭前方讀
    text(top, "MOBILE MECHANICS", cond, (512, 255), MM_OLIVE, height=48, angle=180)
    v["front"] = blank(car, "front")
    _mm_at(v["front"], (512, 455), 48, MM_OLIVE)
    rear = v["rear"] = blank(car, "rear")
    text(rear, "TEL: 555-4415", semi, (512, 372), MM_OLIVE, height=34)
    _hazard(rear, 150, 398, 874, 476)
    return v


# ---------------------------------------------------------------- C6 Model Y 天藍叫車
SKY = "#5fb6e6"


def _cloud_logo(img, center, r, angle=0):
    """自畫的簡單標誌：白圈裡一朵白雲（左右對稱，轉不轉都一樣讀）。"""
    def draw(_, d):
        c = r + 4
        d.ellipse((c - r, c - r, c + r, c + r), fill=WHITE)
        rr = r * 0.82
        d.ellipse((c - rr, c - rr, c + rr, c + rr), fill=hexrgb(SKY))
        for cx, cy, s in ((-0.32, 0.12, 0.26), (0.32, 0.12, 0.26), (0, -0.08, 0.36)):
            d.ellipse((c + (cx - s) * r, c + (cy - s) * r, c + (cx + s) * r, c + (cy + s) * r), fill=WHITE)
        d.rounded_rectangle((c - 0.58 * r, c + 0.02 * r, c + 0.58 * r, c + 0.38 * r), radius=0.18 * r, fill=WHITE)
    _layer(img, 2 * r + 8, center, draw, angle)


def sky_blue_ride_modely(car):
    bold = font("bahnschrift.ttf", 220, "Bold")
    semi = font("bahnschrift.ttf", 220, "Bold SemiCondensed")

    def side(img, X):
        _cloud_logo(img, (X(830), 468), 105)                            # 前門：門把下方
        text(img, "SKY BLUE", bold, (X(1265), 445), WHITE, height=72)   # 後門
        text(img, "ELECTRIC RIDES", semi, (X(1265), 512), WHITE, height=30)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    _cloud_logo(v["top"], (512, 390), 140)
    v["front"] = blank(car, "front")
    _cloud_logo(v["front"], (512, 512), 34)
    rear = v["rear"] = blank(car, "rear")
    _cloud_logo(rear, (512, 395), 44)
    return v


# ---------------------------------------------------------------- S4 Model X 太空人接送車
NAVY = hexrgb("#16264a")
ORBIT = hexrgb("#d8b75c")
CREW_RED = hexrgb("#c0282d")


def _star(d, cx, cy, r, fill, inner=0.42):
    d.polygon([(cx + math.cos(-math.pi / 2 + k * math.pi / 5) * r * (1 if k % 2 == 0 else inner),
                cy + math.sin(-math.pi / 2 + k * math.pi / 5) * r * (1 if k % 2 == 0 else inner)) for k in range(10)],
              fill=fill)


def _mission_patch(img, center, r):
    """自畫任務徽：藏青圓底白框、斜的金色軌道環、白星與一顆藍行星（不用任何真實機關的標誌）。"""
    def draw(layer, d):
        c = layer.width / 2
        d.ellipse((c - r, c - r, c + r, c + r), fill=WHITE)
        d.ellipse((c - 0.88 * r, c - 0.88 * r, c + 0.88 * r, c + 0.88 * r), fill=NAVY)
        d.ellipse((c - 0.62 * r, c - 0.22 * r, c - 0.08 * r, c + 0.32 * r), fill=hexrgb("#4f8fd6"))   # 行星
        ring = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((c - 0.8 * r, c - 0.3 * r, c + 0.8 * r, c + 0.3 * r),
                                     outline=ORBIT, width=max(6, round(0.09 * r)))
        layer.alpha_composite(ring.rotate(24, resample=Image.BICUBIC))
        _star(d, c + 0.34 * r, c - 0.4 * r, 0.3 * r, WHITE)
        for sx, sy in ((-0.45, -0.5), (0.5, 0.35), (-0.15, 0.6)):
            _star(d, c + sx * r, c + sy * r, 0.07 * r, WHITE)
    _layer(img, int(2 * r + 8), center, draw)


def crew_transport_modelx(car):
    bold = font("bahnschrift.ttf", 220, "Bold")
    semi = font("bahnschrift.ttf", 220, "Bold SemiCondensed")

    def side(img, X):
        rect(img, box(X, 640, 560, 1380, 590), NAVY)                    # 門檻藏青條＋紅細條（兩輪之間）
        rect(img, box(X, 640, 534, 1380, 558), CREW_RED)
        text(img, "CREW", bold, (X(870), 450), NAVY, height=118)        # 前門：門把下方
        text(img, "TRANSPORT", semi, (X(870), 512), NAVY, height=34)
        _mission_patch(img, (X(1232), 455), 92)                         # 鷗翼門：門把下方

    v = sides(car, side)
    top = v["top"] = blank(car, "top")
    _mission_patch(top, (544, 420), 120)
    text(top, "CREW", bold, (544, 240), NAVY, height=80, angle=180)
    v["front"] = blank(car, "front")
    rear = v["rear"] = blank(car, "rear")
    text(rear, "CREW", bold, (544, 450), NAVY, height=80)
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "ModelS_MobileMechanics": dict(car="model_s", id="MobileMechanics", name="Mobile Mechanics",
                                   base="white", finish="gloss", blend="smooth", lightbar=False,
                                   draw=mobile_mechanics_models),
    "ModelY_SkyBlueRide": dict(car="model_y", id="SkyBlueRide", name="Sky Blue Ride",
                               base=SKY, finish="gloss", blend="smooth", lightbar=False, draw=sky_blue_ride_modely),
    "ModelX_CrewTransport": dict(car="model_x", id="CrewTransport", name="Crew Transport",
                                 base="white", finish="gloss", blend="smooth", lightbar=False,
                                 draw=crew_transport_modelx),
}
