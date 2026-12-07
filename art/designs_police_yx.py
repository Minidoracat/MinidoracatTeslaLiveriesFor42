"""第二批：police_yx 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Model Y 左視圖：前門 x 660–1090、後門 1090–1490、門 y 306–596；門把前門 x 990–1070 y 352–369、後門 x 1359–1437 y 329–349；
兩輪之間約 x 650–1370（後輪拱 x 1400 處車身下緣只到 y 455）。
Model X 左視圖：前門 x 670–1080、鷗翼後門 1100–1545、門 y 330–595；門把 x 1016–1182 y 335–375（跨前門後緣到後門前緣）；
兩輪之間約 x 650–1370。
"""
import math

from PIL import Image, ImageDraw

from common import GOLD, INK, WHITE, badge, blank, box, checker, font, hexrgb, polygon, rect, sides, text

NAVY = hexrgb("#1d2d5a")


def _fonts():
    return font("bahnschrift.ttf", 220, "Bold"), font("bahnschrift.ttf", 220, "Bold SemiCondensed")


# ---------------------------------------------------------------- P3 Model Y 黑白警車（Muldraugh Police）
# 同 P1：黑車身、前後門整片白、門上 POLICE，金色自畫星徽
def police_bw_modely(car):
    bold, semi = _fonts()

    def side(img, X):
        rect(img, box(X, 660, 300, 1490, 620), WHITE)
        text(img, "POLICE", bold, (X(1015), 432), INK, height=120)      # 字頂在前門把下方，字尾停在後輪拱前
        text(img, "MULDRAUGH", semi, (X(1015), 548), INK, height=66)    # 48 px 在 512 預覽糊成一團
        badge(img, (X(1610), 340), 56, GOLD, GOLD)                       # 後葉子板（黑底）

    v = sides(car, side)
    v["top"] = blank(car, "top")
    text(v["top"], "POLICE", bold, (512, 440), WHITE, height=110, angle=180)
    text(v["top"], "MULDRAUGH", semi, (512, 290), WHITE, height=84, angle=180)
    v["front"] = blank(car, "front")
    text(v["front"], "POLICE", bold, (512, 372), WHITE, height=60)
    v["rear"] = blank(car, "rear")
    text(v["rear"], "POLICE", bold, (490, 410), WHITE, height=70)
    return v


# ---------------------------------------------------------------- P8 Model Y 白橘機場保全（Airport Security）
# 照瑞士 St. Gallen 警車：白車身、腰線下一道寬橘帶（前葉子板往上接引擎蓋的橘色 U 形）、後段改橘白斜紋，
# 兩輪之間的車側下緣一列橘白斜紋，中段白底黑字
ORANGE = hexrgb("#f26a10")


def _slant(img, X, x0, y0, x1, y1, period, w, lean, fill):
    """在左視圖座標的框 (x0, y0)–(x1, y1) 裡畫橘白斜紋：每 period px 一條寬 w 的平行四邊形，上緣比下緣往後 lean px。"""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for x in range(x0 - lean - period, x1 + period, period):
        polygon(layer, [(X(x), y1), (X(x + w), y1), (X(x + w + lean), y0), (X(x + lean), y0)], fill)
    a, _, b, _ = box(X, x0, 0, x1, 0)
    img.alpha_composite(layer.crop((a, y0, b, y1)), (a, y0))


def airport_modely(car):
    bold, semi = _fonts()

    def side(img, X):
        # 腰帶：前葉子板接引擎蓋，下緣在前門前緣往下彎到輪拱高度（真車的弧），門把落在橘帶裡（不可塗，切一塊無妨）；
        # 上緣在 x 715–810 壓低，讓開後照鏡（真車是白的）
        polygon(img, [(X(x), y) for x, y in ((200, 250), (715, 300), (715, 318), (810, 318), (810, 290), (1330, 290),
                                             (1330, 378), (800, 378), (740, 425), (690, 430), (620, 400), (450, 392),
                                             (250, 420))], ORANGE)
        _slant(img, X, 1330, 290, 1500, 378, 52, 32, 24, ORANGE)               # 後門後段：密的斜紋
        _slant(img, X, 1500, 290, 1800, 385, 96, 62, 24, ORANGE)               # 後葉子板：寬的斜紋
        _slant(img, X, 650, 532, 1372, 600, 92, 60, 40, ORANGE)                # 兩輪之間下緣
        text(img, "SECURITY", semi, (X(1017), 455), INK, height=140, stretch=0.97)  # 字頂在門把下方、兩輪拱之間

    v = sides(car, side)
    v["top"] = t = blank(car, "top")
    rect(t, (100, 120, 924, 270), ORANGE)                                     # 引擎蓋前緣
    for x0, x1 in ((60, 290), (734, 964)):                                    # 兩側往後接到 A 柱（U 形）
        rect(t, (x0, 120, x1, 590), ORANGE)
    for x0, x1 in ((60, 185), (839, 964)):                                    # 從上方看得到的腰線：跟側面橘帶同色，smooth 混合才不洗白
        for y0, y1 in ((590, 665), (810, 1300)):                              # 跳過後照鏡（y 670–800，真車是白的）
            rect(t, (x0, y0, x1, y1), ORANGE)
    text(t, "SECURITY", semi, (512, 370), INK, height=80, angle=180)         # 寬度留在白色區（x 290–734）
    text(t, "AIRPORT", semi, (512, 480), INK, height=56, angle=180)
    v["front"] = f = blank(car, "front")
    rect(f, (150, 330, 874, 405), ORANGE)                                     # 車鼻：引擎蓋 U 形的底
    _slant(f, lambda x: x, 150, 455, 874, 490, 44, 26, 14, ORANGE)            # 保險桿上的細斜紋
    rect(f, (150, 500, 874, 560), ORANGE)                                     # 下保險桿
    v["rear"] = r = blank(car, "rear")
    text(r, "SECURITY", bold, (470, 410), INK, height=56)                     # 避開 x 666–709 不可塗的小方塊
    return v


# ---------------------------------------------------------------- P11 Model Y 白底三色條（Sheriff Deputy）
STRIPES = (hexrgb("#1f3f8f"), hexrgb("#f4c20d"), hexrgb("#c8202f"))


def sheriff_stripes_modely(car):
    bold, semi = _fonts()

    def side(img, X):
        y = 486
        for c, h in zip(STRIPES, (40, 28, 28)):                          # 每條 ≥24 px，縮到 512 才不糊成一條
            rect(img, box(X, 600, y, 1420, y + h - 1), c)                # 只在兩輪之間（再往前後會畫到轉角）
            y += h
        text(img, "SHERIFF", bold, (X(1015), 425), NAVY, height=100)
        badge(img, (X(1610), 340), 56, GOLD, GOLD)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    text(v["top"], "SHERIFF", bold, (512, 440), NAVY, height=100, angle=180)
    text(v["top"], "MEADE COUNTY", semi, (512, 295), NAVY, height=70, angle=180)
    v["front"] = blank(car, "front")
    text(v["front"], "SHERIFF", bold, (512, 372), NAVY, height=56)
    v["rear"] = blank(car, "rear")
    text(v["rear"], "SHERIFF", bold, (470, 410), NAVY, height=64)       # 避開 x 666–709 不可塗的小方塊
    return v


# ---------------------------------------------------------------- P12 Model X 藍白格（State Police Checker）
# 照澳洲 Victoria 警車：寶藍車身、黃色細線，引擎蓋一大片藍白棋格（黃框、中間徽章），車側下緣一列藍白格，黃字
BLUE = "#1d3fae"                                                            # 車身底色（LIVERIES 的 base 用同一個）
CHECK_BLUE = hexrgb("#122d86")                                              # 棋格的藍比車身深一階，不然藍格和車身連成一片、只剩白塊
YELLOW = hexrgb("#f3e012")


def _checker_poly(img, pts, sq, a, b):
    """在多邊形 pts 裡鋪 sq px 的棋格：從框頂開始，中線落在一格正中（左右對稱）。"""
    y0 = min(y for _, y in pts)
    x0 = sum(x for x, _ in pts) / len(pts) - sq / 2
    x0 -= sq * math.ceil(x0 / sq)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    checker(layer, x0, img.width, y0, sq=sq, rows=(img.height - y0) // sq + 1, a=a, b=b)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    img.paste(layer, (0, 0), mask)


def police_checker_modelx(car):
    bold, semi = _fonts()

    def side(img, X):
        rect(img, box(X, 330, 346, 1790, 370), YELLOW)                       # 肩線 24 px（14 px 縮到 512 斷成虛線）；門把處不可塗，自然斷開
        text(img, "POLICE", bold, (X(1010), 450), YELLOW, height=132)       # 字頂在門把（y ≤375）下方
        rect(img, box(X, 640, 524, 1390, 534), YELLOW)                       # 棋格上緣的黃線，只在兩輪之間
        x0, _, x1, _ = box(X, 640, 0, 1390, 0)
        checker(img, x0, x1, 540, sq=60, rows=1, a=CHECK_BLUE, b=WHITE)     # 一列 60 px 大格；被輪拱截斷，不進轉角

    v = sides(car, side)
    v["top"] = t = blank(car, "top")
    d = ImageDraw.Draw(t)
    d.rectangle((200, 140, 888, 530), fill=INK)                               # 照真車：棋格外圍的引擎蓋是黑的
    panel = [(424, 150), (664, 150), (854, 525), (234, 525)]                  # 引擎蓋中央的梯形，前窄後寬
    d.polygon(panel, outline=YELLOW, width=48)
    _checker_poly(t, [(443, 180), (645, 180), (807, 500), (281, 500)], 64, CHECK_BLUE, WHITE)  # 內縮約 30 px 露出黃框
    badge(t, (544, 370), 78, WHITE, WHITE)
    v["front"] = f = blank(car, "front")
    text(f, "POLICE", bold, (544, 505), YELLOW, height=74)                    # 照真車：保險桿上的黃字
    for x0 in (200, 768):                                                     # 照真車：保險桿下角兩列藍白格（霧燈 y 500–530 下方）
        checker(f, x0, x0 + 80, 534, sq=40, rows=2, a=CHECK_BLUE, b=WHITE)  # 3 格寬 120 px；32 px 縮到 512 糊成一團
    v["rear"] = r = blank(car, "rear")
    text(r, "STATE POLICE", semi, (544, 470), YELLOW, height=74)            # 字身 433–507，避開 y 416–427 不可塗的條
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "ModelY_PoliceBlackWhite": dict(car="model_y", id="PoliceBlackWhite", name="Muldraugh Police",
                                    base="#1c1d1f", finish="gloss", blend="smooth", lightbar=True, pushbar=True,
                                    draw=police_bw_modely),
    "ModelY_PoliceWhiteOrange": dict(car="model_y", id="PoliceWhiteOrange", name="Airport Security",
                                     base="white", finish="gloss", blend="smooth", lightbar=True,
                                     draw=airport_modely),
    "ModelY_PoliceStripes": dict(car="model_y", id="PoliceStripes", name="Sheriff Deputy",
                                 base="white", finish="gloss", blend="smooth", lightbar=True, pushbar=True,
                                 draw=sheriff_stripes_modely),
    "ModelX_PoliceChecker": dict(car="model_x", id="PoliceChecker", name="State Police Checker",
                                 base=BLUE, finish="gloss", blend="smooth", lightbar=True,
                                 draw=police_checker_modelx),
}
