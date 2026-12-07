"""第二批：police_yx 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Model Y 左視圖：前門 x 660–1090、後門 1090–1490、門 y 306–596；門把前門 x 990–1070 y 352–369、後門 x 1359–1437 y 329–349；
兩輪之間約 x 650–1370（後輪拱 x 1400 處車身下緣只到 y 455）。
Model X 左視圖：前門 x 670–1080、鷗翼後門 1100–1545、門 y 330–595；門把 x 1016–1182 y 335–375（跨前門後緣到後門前緣）；
兩輪之間約 x 650–1370。
"""
from common import GOLD, INK, WHITE, badge, blank, box, checker, font, hexrgb, rect, sides, text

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
ORANGE = hexrgb("#f26a10")


def airport_modely(car):
    bold, semi = _fonts()

    def side(img, X):
        rect(img, box(X, 600, 490, 1420, 590), ORANGE)                   # 只在兩輪之間（再往前後會畫到轉角）
        text(img, "SECURITY", bold, (X(1015), 432), NAVY, height=106)
        text(img, "AIRPORT", bold, (X(1015), 540), NAVY, height=64)      # 白字在橘底上縮到 512 對比不夠
        text(img, "LAA", bold, (X(1660), 342), NAVY, height=84)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    text(v["top"], "SECURITY", bold, (512, 440), NAVY, height=96, angle=180)
    text(v["top"], "AIRPORT", semi, (512, 290), NAVY, height=84, angle=180)
    v["front"] = blank(car, "front")
    text(v["front"], "SECURITY", bold, (512, 372), NAVY, height=52)
    v["rear"] = blank(car, "rear")
    text(v["rear"], "SECURITY", bold, (490, 410), NAVY, height=56)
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
BLUE = hexrgb("#1c3f94")


def police_checker_modelx(car):
    bold, semi = _fonts()

    def side(img, X):
        x0, _, x1, _ = box(X, 620, 0, 1420, 0)
        checker(img, x0, x1, 500, sq=48, rows=2, a=BLUE, b=WHITE)       # 方格 48 px，兩列；被輪拱截斷，不進轉角
        text(img, "POLICE", bold, (X(1010), 438), BLUE, height=108)     # 字頂在門把（y ≤375）下方

    v = sides(car, side)
    v["top"] = blank(car, "top")
    text(v["top"], "POLICE", bold, (544, 440), BLUE, height=110, angle=180)
    text(v["top"], "STATE POLICE", semi, (544, 300), BLUE, height=76, angle=180)
    v["front"] = blank(car, "front")
    text(v["front"], "POLICE", bold, (544, 362), BLUE, height=52)
    v["rear"] = blank(car, "rear")
    text(v["rear"], "STATE POLICE", semi, (544, 470), BLUE, height=64)
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "ModelY_PoliceBlackWhite": dict(car="model_y", id="PoliceBlackWhite", name="Muldraugh Police",
                                    base="#1c1d1f", finish="gloss", blend="smooth", lightbar=True,
                                    draw=police_bw_modely),
    "ModelY_PoliceWhiteOrange": dict(car="model_y", id="PoliceWhiteOrange", name="Airport Security",
                                     base="white", finish="gloss", blend="smooth", lightbar=True,
                                     draw=airport_modely),
    "ModelY_PoliceStripes": dict(car="model_y", id="PoliceStripes", name="Sheriff Deputy",
                                 base="white", finish="gloss", blend="smooth", lightbar=True,
                                 draw=sheriff_stripes_modely),
    "ModelX_PoliceChecker": dict(car="model_x", id="PoliceChecker", name="State Police Checker",
                                 base="white", finish="gloss", blend="smooth", lightbar=True,
                                 draw=police_checker_modelx),
}
