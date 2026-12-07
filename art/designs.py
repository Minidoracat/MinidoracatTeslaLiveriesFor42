"""官方外觀包每一款的原圖：每款一個函式，回傳五張視圖（RGBA，透明處填底色）。

座標都是資料包模板的像素（見 common.py 的方向說明）。字高照知識庫：門上主字 ≥64 px，最好佔門板一半以上。
"""
import math
import random

from PIL import ImageDraw

from common import VIEWS, blank, font, hexrgb, polygon, rect, text


# ---------------------------------------------------------------- M1 都市迷彩
CAMO = [hexrgb(c) for c in ("#dcded8", "#a3ac9e", "#6e786c", "#353a36", "#1b1d1c")]


def _shards(img, seed, colors, cell=150, size=(70, 210)):
    """有角的多邊形色塊鋪滿整張圖（量產前原型車那種灰綠黑白碎塊）。"""
    rnd = random.Random(seed)
    w, h = img.size
    rect(img, (0, 0, w, h), colors[0])
    for layer in range(3):
        for gy in range(-1, h // cell + 2):
            for gx in range(-1, w // cell + 2):
                cx = (gx + rnd.random()) * cell
                cy = (gy + rnd.random()) * cell
                n = rnd.choice((3, 4, 4, 5))
                r = rnd.uniform(*size) * (1.0 - 0.18 * layer)
                ang0 = rnd.uniform(0, 6.283)
                stretch = rnd.uniform(1.0, 2.2)
                pts = []
                for k in range(n):
                    a = ang0 + k * 6.283 / n + rnd.uniform(-0.45, 0.45)
                    rr = r * rnd.uniform(0.55, 1.0)
                    x, y = math.cos(a) * rr * stretch, math.sin(a) * rr
                    rot = ang0 * 0.5
                    pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
                polygon(img, pts, rnd.choice(colors[1:]) if rnd.random() < 0.8 else colors[0])


def urban_camo(car):
    views = {}
    for i, v in enumerate(VIEWS):
        img = blank(car, v)
        _shards(img, 1206 + i, CAMO)
        views[v] = img
    return views


# ---------------------------------------------------------------- 共用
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


# ---------------------------------------------------------------- P1 Cybertruck 黑白警車（Louisville Police）
def police_bw_cybertruck(car):
    bold = font("bahnschrift.ttf", 220, "Bold")
    cond = font("bahnschrift.ttf", 220, "Bold SemiCondensed")

    def side(img, X):
        rect(img, box(X, 572, 286, 1290, 600), WHITE)            # 前後門整片白，其他是黑底
        text(img, "POLICE", bold, (X(931), 446), INK, height=150)   # 門板高約 300 px，字佔一半（預設貼圖尺寸下才讀得出來）
        text(img, "LOUISVILLE", cond, (X(1630), 304), WHITE, height=64)
        badge(img, (X(1372), 450), 66, GOLD, GOLD)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    text(v["top"], "POLICE", bold, (512, 222), WHITE, height=96, angle=180)   # 引擎蓋的字從車頭前方讀
    v["front"] = blank(car, "front")
    text(v["front"], "POLICE", bold, (512, 452), WHITE, height=64)
    v["rear"] = blank(car, "rear")
    text(v["rear"], "POLICE", bold, (490, 398), WHITE, height=104)
    return v


# ---------------------------------------------------------------- C1 Model 3 黃色計程車
# Model 3 的 UV 給車門、引擎蓋的面積小（前門在 2048 貼圖上約 115×75 texel），遊戲預設又把車輛貼圖縮到 512，
# 字在遊戲裡只剩十幾個 texel 高：字要撐滿門板的高度、只放一個字，格紋改成後門的大方格（小格子縮到 512 會糊成灰條）。
def taxi_model3(car):
    bold = font("bahnschrift.ttf", 220, "Bold")
    cond = font("bahnschrift.ttf", 220, "Bold Condensed")

    def side(img, X):
        # 門把（前門約 x 990–1060、後門約 1370–1430，y 325–340）不在可塗範圍：字頂放在門把下方，撐到門檻；
        # 寬字體的字洞比窄字大，縮到 512 糊了還看得出 A
        text(img, "TAXI", bold, (X(885), 429), INK, height=168)
        x0, _, x1, _ = box(X, 1125, 0, 1365, 0)
        checker(img, x0, x1, 378, sq=48, rows=3)

    v = sides(car, side)
    v["top"] = blank(car, "top")
    text(v["top"], "TAXI", cond, (480, 373), INK, height=290, angle=180)
    v["front"] = blank(car, "front")
    text(v["front"], "TAXI", cond, (480, 470), INK, height=90)
    v["rear"] = blank(car, "rear")
    text(v["rear"], "TAXI", cond, (480, 440), INK, height=110)
    return v


# ---------------------------------------------------------------- C5 Model Y Robotaxi
def robotaxi_modely(car):
    script = font("segoeprb.ttf", 220)

    def side(img, X):
        text(img, "Robotaxi", script, (X(872), 438), GOLD, width=420, stroke=6, stroke_fill=GOLD)

    v = sides(car, side)
    for name in ("top", "front", "rear"):
        v[name] = blank(car, name)
    return v


# ---------------------------------------------------------------- 登記表
# id 是車輛 ID 的款名（MinidoracatTeslaLiveriesFor42_<Car>_<id>），發布後永不改。
LIVERIES = {
    "Cybertruck_UrbanCamo": dict(car="cybertruck", id="UrbanCamo", name="Urban Camo",
                                 base="white", finish="matte", blend="hard", lightbar=False, draw=urban_camo),
    "Cybertruck_PoliceBlackWhite": dict(car="cybertruck", id="PoliceBlackWhite", name="Louisville Police",
                                        base="#1c1d1f", finish="gloss", blend="smooth", lightbar=True,
                                        draw=police_bw_cybertruck),
    "Model3_Taxi": dict(car="model_3", id="Taxi", name="Taxi",
                        base="#f4b50f", finish="gloss", blend="smooth", lightbar=False, draw=taxi_model3),
    "ModelY_Robotaxi": dict(car="model_y", id="Robotaxi", name="Robotaxi",
                            base="#a3121d", finish="gloss", blend="smooth", lightbar=False, draw=robotaxi_modely),
}
