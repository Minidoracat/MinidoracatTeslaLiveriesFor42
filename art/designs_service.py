"""第二批：service 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Model S（左視圖 2048×704）：前門 x 700–1095、後門 x 1100–約 1390（後緣斜，門檻處約 1300）、門 y 約 285–535；
門把前門 x 984–1059 y 317–331、後門 x 1359–1433 y 297–310；top 1024×2048 引擎蓋 y 140–560、x 約 240–800。
Model X（左視圖 2048×768）：前門 x 668–1080、y 345–585；鷗翼門 x 1090–1370、y 300–590；
門把一條橫跨兩門 x 1019–1176 y 349–361；top 1088×2048 引擎蓋 y 150–530、中心 x 544。
Model Y 門把：前門 x 992–1068 y 353–366、後門 x 1361–1434 y 330–346；top 引擎蓋 y 180–560。
"""
import math

from PIL import Image, ImageDraw

from common import WHITE, blank, box, font, hexrgb, rect, sides, text


def _layer(img, size, center, draw, angle=0):
    """在 size×size 的透明圖層上畫 draw(layer, d)，轉 angle 度後貼到 img 的 center。"""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw(layer, ImageDraw.Draw(layer))
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC)
    img.alpha_composite(layer, (round(center[0] - size / 2), round(center[1] - size / 2)))


# ---------------------------------------------------------------- C4 Model S Mobile Mechanics
# 照 Tesla 官方行動維修車：白車身、後門前段一條深紅直條；前門的 MM 取自原版 Mobile Mechanics 廂型車的字標顏色
MM_OLIVE = hexrgb("#2c2b12")
SERVICE_RED = hexrgb("#b01e24")   # 官方行動維修車後門直條的深紅
# M 的外框（單位方塊，y 向下），四筆粗畫
_M = [(0, 1), (0, 0), (0.25, 0), (0.5, 0.42), (0.75, 0), (1, 0), (1, 1), (0.77, 1), (0.77, 0.42),
      (0.58, 0.74), (0.42, 0.74), (0.23, 0.42), (0.23, 1)]


def _mm(d, x0, y0, h, fill, slant=0.28):
    """自畫的斜體 MM 字標：左上角 (x0, y0)、字高 h；寬約 2.1 h。"""
    w, gap = 0.95 * h, 0.12 * h
    for k in range(2):
        ox = x0 + k * (w + gap)
        d.polygon([(ox + px * w + (1 - py) * slant * h, y0 + py * h) for px, py in _M], fill=fill)


def _mm_at(img, center, h, fill):
    width = (2 * 0.95 + 0.12 + 0.28) * h
    size = int(width + 20)
    _layer(img, size, center, lambda l, d: _mm(d, (size - width) / 2, (size - h) / 2, h, fill))


def mobile_mechanics_models(car):
    def side(img, X):
        _mm_at(img, (X(895), 420), 160, MM_OLIVE)                       # 前門：門把下方整個門高
        # 後門：照官方行動維修車，門的前段一整條紅色直條（車窗下緣到門檻，後段留白）；
        # 真車條裡是公司標誌，這裡換成白色大扳手（形狀在 Model S 的低貼圖密度下也讀得出來）
        rect(img, box(X, 1118, 285, 1318, 535), SERVICE_RED)
        _wrench(img, (X(1218), 400), 190, WHITE, angle=-90)             # 開口朝上；比條窄一半，讓紅色當主體（照真車）

    v = sides(car, side)
    # 引擎蓋、車頭、車尾照真車維持白色（真車只有側面有標示）
    for view in ("top", "front", "rear"):
        v[view] = blank(car, view)
    return v


def _wrench(img, center, length, fill, angle=45):
    """自畫的開口扳手：橫放畫好後轉 angle 度；頭部的開口與尾端的孔挖透明。"""
    def draw(_, d):
        c = length / 2 + 10
        y0, y1 = c - 0.15 * length, c + 0.15 * length                    # 握柄要粗，縮到 512 才不糊掉
        d.rectangle((c - 0.3 * length, y0, c + 0.3 * length, y1), fill=fill)           # 握柄
        hx, hr = c - 0.3 * length, 0.25 * length                                        # 開口那頭
        d.ellipse((hx - hr, c - hr, hx + hr, c + hr), fill=fill)
        d.rectangle((hx - hr - 2, c - 0.09 * length, hx - 0.04 * length, c + 0.09 * length), fill=(0, 0, 0, 0))
        tx, tr = c + 0.32 * length, 0.16 * length                                          # 尾端的環
        d.ellipse((tx - tr, c - tr, tx + tr, c + tr), fill=fill)
        d.ellipse((tx - tr * 0.45, c - tr * 0.45, tx + tr * 0.45, c + tr * 0.45), fill=(0, 0, 0, 0))
    _layer(img, int(length + 20), center, draw, angle)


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
    semi = font("bahnschrift.ttf", 220, "Bold SemiCondensed")

    def side(img, X):
        _cloud_logo(img, (X(830), 468), 105)                            # 前門：門把下方
        # 後門：門把（y 330–346）和後輪拱（x 1430 以後 y 420 以下）都不可塗，字夾在兩者之間
        # 白字在淺藍底上實機幾乎看不見（2026-12-07 tliv-b2-lookB），改深藍；28 px 的副標讀不出來，拿掉
        text(img, "SKY BLUE", semi, (X(1274), 383), hexrgb("#0e2f55"), height=70)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    _cloud_logo(v["top"], (512, 390), 140)
    v["front"] = blank(car, "front")
    _cloud_logo(v["front"], (512, 512), 34)
    rear = v["rear"] = blank(car, "rear")
    _cloud_logo(rear, (512, 400), 56)
    return v


# ---------------------------------------------------------------- S4 Model X 太空人接送車
NAVY = hexrgb("#16264a")
ORBIT = hexrgb("#d8b75c")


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
                                     outline=ORBIT, width=max(8, round(0.13 * r)))   # 縮到 512 也要看得出環
        layer.alpha_composite(ring.rotate(24, resample=Image.BICUBIC))
        _star(d, c + 0.34 * r, c - 0.42 * r, 0.34 * r, WHITE)
        for sx, sy in ((-0.45, -0.48), (0.48, 0.38)):
            _star(d, c + sx * r, c + sy * r, 0.11 * r, WHITE)
    _layer(img, int(2 * r + 8), center, draw)


def crew_transport_modelx(car):
    # 照真車（太空人接送車）：白車身、沒有條紋與大字，只在前門下半放一個圓徽
    def side(img, X):
        # 前門下半偏後（照真車）；圓在 x 1016 處只到 y≈436，碰不到門把（x 1016+、y 335–375）
        _mission_patch(img, (X(905), 476), 118)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    _mission_patch(v["top"], (544, 380), 80)                            # 引擎蓋小徽（圓徽轉不轉都一樣讀）
    v["front"] = blank(car, "front")
    rear = v["rear"] = blank(car, "rear")
    _mission_patch(rear, (544, 474), 44)                                # 尾門小徽：避開 y 416–427 的不可塗條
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
