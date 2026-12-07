"""第二批：police_model3 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Model 3 的門在貼圖上最小（前門約 115×75 texel，遊戲預設再縮到 512），側面只放一個字，橫跨前後門撐滿門高；
左視圖座標：前門 x 680–1100、後門 1100–1440（後門下緣在 x≈1390 碰到後輪拱），門把 y 325–345 不可塗，
所以字頂放在 y≈345 以下、字尾停在 x≈1385 以前；門檻（rocker）y 540–580。
"""
from PIL import ImageDraw

from common import GOLD, WHITE, blank, box, font, hexrgb, polygon, rect, sides, text

NAVY = hexrgb("#13285e")
BLUE = hexrgb("#1f49a8")


def _bold():
    return font("bahnschrift.ttf", 220, "Bold")


def _semi():
    return font("bahnschrift.ttf", 220, "Bold SemiCondensed")


def _cond():
    return font("bahnschrift.ttf", 220, "Bold Condensed")


def _fit(fnt, s, height, width):
    """字高 height，但字寬不超過 width（長字就縮小，不壓扁）。"""
    b = fnt.getbbox(s)
    return min(height, width * (b[3] - b[1]) / (b[2] - b[0]))


def _ends(car, hood, front, rear, ink):
    """引擎蓋（轉 180° 從車頭前方讀）、車頭、車尾的字；rear 是兩行（上行在後車廂蓋、下行在後保桿）。"""
    cond = _cond()
    v = {name: blank(car, name) for name in ("top", "front", "rear")}
    if hood:
        text(v["top"], hood, cond, (480, 380), ink, width=560, angle=180)
    text(v["front"], front, cond, (480, 460), ink, height=_fit(cond, front, 80, 320))
    top_line, low_line = rear
    text(v["rear"], top_line, cond, (455, 362), ink, height=_fit(cond, top_line, 62, 300))   # 車牌燈孔在 x 607–651
    text(v["rear"], low_line, cond, (480, 442), ink, height=_fit(cond, low_line, 72, 380))
    return v


def _bezier(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def _blocks(img, x0, x1, y0, w, h, rows, a, b):
    """Battenburg 那種大方塊（寬 w、高 h，兩色交錯）。"""
    for r in range(rows):
        for i in range(int((x1 - x0) // w)):
            x = x0 + i * w
            rect(img, (x, y0 + r * h, x + w - 1, y0 + (r + 1) * h - 1), a if (i + r) % 2 == 0 else b)


# ---------------------------------------------------------------- P2 State Trooper（照 Berea 警局：深炭灰、藍色大弧線、紅細線、白字）
RED = hexrgb("#c8202c")


def _kst(img, center, r, angle=0):
    """自畫的 KST 圓徽：藏青外圈、金線、白底、藏青 KST 字（不是任何真實機關徽章）。"""
    cx, cy = center
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=NAVY)
    d.ellipse((cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86), fill=GOLD)
    d.ellipse((cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78), fill=WHITE)
    text(img, "KST", _bold(), (cx, cy), NAVY, width=r * 1.25, angle=angle)


def state_trooper_model3(car):
    def side(img, X):
        # 藍弧線：從前輪上方起，上緣貼腰線，下緣往後上掃、越往後越窄；紅細線沿著下緣（輪拱處不可塗，自然切掉）
        top = [(1440, 284), (480, 306)]
        polygon(img, [(X(x), y) for x, y in _bezier((480, 538), (880, 390), (1440, 340)) + top], RED)
        polygon(img, [(X(x), y) for x, y in _bezier((480, 520), (880, 372), (1440, 322)) + top], BLUE)
        text(img, "TROOPER", _semi(), (X(1045), 413), WHITE, height=132)
        _kst(img, (X(1548), 336), 42)                          # 後葉子板的小圓徽

    v = sides(car, side)
    v.update(_ends(car, None, "TROOPER", ("STATE", "TROOPER"), WHITE))
    _kst(v["top"], (480, 380), 175, angle=180)
    return v


# ---------------------------------------------------------------- P7 West Point Police（白底藍條）
def white_blue_model3(car):
    def side(img, X):
        text(img, "POLICE", _bold(), (X(1045), 418), BLUE, height=142)
        rect(img, box(X, 664, 504, 1386, 548), NAVY)

    v = sides(car, side)
    v.update(_ends(car, "POLICE", "POLICE", ("WEST POINT", "POLICE"), BLUE))
    return v


# ---------------------------------------------------------------- P9 State Police Hi-Vis（螢光黃、藍黃 Battenburg）
HIVIS = "#d9e21f"
BATT_BLUE = hexrgb("#1b3d9c")


def hivis_model3(car):
    def side(img, X):
        text(img, "POLICE", _bold(), (X(1040), 396), BATT_BLUE, height=102)
        x0, _, x1, _ = box(X, 664, 0, 1384, 0)
        _blocks(img, x0, x1, 454, 80, 52, 2, BATT_BLUE, hexrgb(HIVIS))   # 半 Battenburg：兩列大方塊，縮到 512 仍是方塊

    v = sides(car, side)
    v.update(_ends(car, "POLICE", "POLICE", ("STATE", "POLICE"), BATT_BLUE))
    return v


# ---------------------------------------------------------------- P10 Louisville County Police（照泰國警察：銀灰、門中段兩排黃藍大方格、盾徽、藍 POLICE）
CHECK_YELLOW = hexrgb("#f2c419")


def _shield(img, center, h):
    """自畫的盾徽：金邊、上半藏青下半暗紅、白星（不是任何真實機關徽章）。"""
    cx, cy = center
    w = h * 0.8

    def shape(s):
        hw, hh = w * s / 2, h * s / 2
        return [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh * 0.2),
                (cx, cy + hh), (cx - hw, cy + hh * 0.2)]

    polygon(img, shape(1.0), GOLD)
    polygon(img, shape(0.84), hexrgb("#8e1b24"))
    rect(img, (cx - w * 0.42, cy - h * 0.42, cx + w * 0.42, cy - h * 0.06), NAVY)
    text(img, "★", font("seguisym.ttf", 200), (cx, cy - h * 0.24), WHITE, height=h * 0.3)


def silver_checker_model3(car):
    def side(img, X):
        # 方格帶在門中段（門把 y 325–345 不可塗，正好落在帶子上緣），方格 48 px 寬、44 px 高，縮到 512 仍是方格
        x0, _, x1, _ = box(X, 664, 0, 1384, 0)
        _blocks(img, x0, x1, 330, 48, 44, 2, CHECK_YELLOW, BATT_BLUE)
        _shield(img, (X(772), 418), 150)                       # 前門前段，壓在方格帶上（真車的徽章位置）
        text(img, "POLICE", _semi(), (X(1125), 479), BATT_BLUE, height=110)

    v = sides(car, side)
    v.update(_ends(car, "POLICE", "POLICE", ("LOUISVILLE", "COUNTY"), NAVY))
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "Model3_PoliceStateTrooper": dict(car="model_3", id="PoliceStateTrooper", name="State Trooper",
                                      base="#2a2c30", finish="gloss", blend="smooth", lightbar=False,
                                      draw=state_trooper_model3),
    "Model3_PoliceWhiteBlue": dict(car="model_3", id="PoliceWhiteBlue", name="West Point Police",
                                   base="white", finish="gloss", blend="smooth", lightbar=True,
                                   draw=white_blue_model3),
    "Model3_PoliceHiVis": dict(car="model_3", id="PoliceHiVis", name="State Police Hi-Vis",
                               base=HIVIS, finish="gloss", blend="smooth", lightbar=True, draw=hivis_model3),
    "Model3_PoliceSilverChecker": dict(car="model_3", id="PoliceSilverChecker", name="Louisville County Police",
                                       base="#7f858c", finish="gloss", blend="smooth", lightbar=True,
                                       draw=silver_checker_model3),
}
