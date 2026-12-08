"""第四批的兩台 Semi。

S5 Fleet Red：Tesla 自己車隊的紅色 Semi（2017 發表、2020 起跑 Fremont 與內華達之間的那批）。整台亮紅，下緣本來就是
深灰（不可塗）；車鼻的 T 字不畫（主 MOD 的 Semi 沒有，縮到 512 也只剩幾個 texel）。
S1 食品配送：照 Frito-Lay 2022 年的 Semi（Modesto）：車頭上半紅、往車鼻漸成黃色，導流罩正面與車廂後緣直寫品牌字；
拖車紅底黃字。品牌照選型頁的對應表換成原版的 Spiffo's，字自己畫（Segoe Print Bold），不用真實商標、不拷貝原版貼圖。
"""
import numpy as np
from PIL import Image

from common import blank, font, hexrgb, sides, text

FLEET_RED = "#b3121e"
SNACK_RED, SNACK_YELLOW = hexrgb("#d62a1c"), hexrgb("#ffc72c")
LOGO, LOGO_EDGE = hexrgb("#ffd84a"), hexrgb("#6e0d0a")


def _gradient(car, view, t_of):
    """整張視圖照 t（0 黃、1 紅）漸層；t_of(x, y) 收 numpy 座標陣列（左視圖的 x：右視圖會先翻成左視圖的座標）"""
    img = blank(car, view)
    h, w = img.height, img.width
    y, x = np.mgrid[0:h, 0:w].astype(float)
    if view == "right":
        x = w - x
    t = np.clip(t_of(x, y), 0, 1)[..., None]
    t = t * t * (3 - 2 * t)                       # smoothstep：中段橘色短一點，兩頭的黃與紅比較飽
    rgb = np.array(SNACK_YELLOW[:3]) * (1 - t) + np.array(SNACK_RED[:3]) * t
    return Image.fromarray(np.dstack([rgb, np.full((h, w, 1), 255)]).astype(np.uint8), "RGBA")


def _logo(img, center, *, height=None, width=None, angle=0):
    text(img, "Spiffo's", font("segoeprb.ttf", 220), center, LOGO, height=height, width=width,
         stroke=10, stroke_fill=LOGO_EDGE, angle=angle)


# 左視圖（車頭在左）：車鼻與前葉子板黃，往車廂後上方漸成紅（真車的車廂後緣與導流罩頂幾乎全紅）
def _side_t(x, y):
    return (x - 330) / 760 * 0.95 + (840 - y) / 700 * 0.75 - 0.1


def food_delivery_semi(car):
    v = {}
    for view in ("left", "right"):
        img = _gradient(car, view, _side_t)
        X = (lambda x, w=img.width: w - x) if view == "right" else (lambda x: x)
        _logo(img, (X(912), 655), width=440, angle=90)    # 車門後那片（左視圖 x 789–1035），由下往上讀
        v[view] = img
    v["front"] = _gradient(car, "front", lambda x, y: (560 - y) / 380)
    _logo(v["front"], (448, 300), width=440)               # 導流罩正面、擋風玻璃上方
    v["top"] = _gradient(car, "top", lambda x, y: 0.45 + (y - 117) / 1056 * 0.6)
    v["rear"] = _gradient(car, "rear", lambda x, y: np.ones_like(x))
    return v


def food_delivery_trailer(car):
    def side(img, X):
        _logo(img, (X(1035), 236), height=150)
        text(img, "FOOD  DELIVERY", font("bahnschrift.ttf", 220, "Bold"), (X(1035), 338), LOGO, height=34)
    v = sides(car, side)
    v["rear"] = blank(car, "rear")
    _logo(v["rear"], (256, 250), width=210)                # 尾門
    v.update({name: blank(car, name) for name in ("top", "front")})
    return v


def fleet_red_semi(car):
    v = sides(car, lambda img, X: None)
    v.update({name: blank(car, name) for name in ("top", "front", "rear")})
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "Semi_FleetRed": dict(car="semi", id="FleetRed", name="Fleet Red",
                          base=FLEET_RED, finish="gloss", blend="smooth", draw=fleet_red_semi),
    "Semi_FoodDelivery": dict(car="semi", id="FoodDelivery", name="Spiffo's",
                              base="#d62a1c", finish="gloss", blend="smooth", draw=food_delivery_semi),
    "SemiTrailer_FoodDelivery": dict(car="semi_trailer", id="FoodDelivery", name="Spiffo's",
                                     base="#d62a1c", finish="soft", blend="smooth", draw=food_delivery_trailer),
}
