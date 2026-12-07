"""第二批：cybertruck 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Cybertruck 左視圖可塗範圍（量自模板）：前後門 x 560–1340、y 300–585 整片；車斗側 x 1340–1940 只有 y 約 200–365
（後輪拱在 x 1400–1750 底下）；front 視圖上帶 y 311–387、下帶 y 412–494（x 330–690）；rear 尾門 x 212–811、y 309–474。
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from common import GOLD, INK, VIEWS, WHITE, badge, blank, box, font, hexrgb, polygon, rect, sides, text

BOLD = ("bahnschrift.ttf", 220, "Bold")
COND = ("bahnschrift.ttf", 220, "Bold SemiCondensed")


def _star(img, center, r, ring, inner, star):
    """自畫的七角星徽，內圈顏色可換（common.badge 內圈固定黑）。"""
    cx, cy = center
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ring)
    d.ellipse((cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82), fill=inner)
    pts = [(cx + math.cos(-math.pi / 2 + k * math.pi / 7) * r * (0.72 if k % 2 == 0 else 0.36),
            cy + math.sin(-math.pi / 2 + k * math.pi / 7) * r * (0.72 if k % 2 == 0 else 0.36)) for k in range(14)]
    d.polygon(pts, fill=star)


def _views(car, side, top=None, front=None, rear=None):
    v = sides(car, side)
    for name, fn in (("top", top), ("front", front), ("rear", rear)):
        v[name] = blank(car, name)
        if fn:
            fn(v[name])
    return v


# ---------------------------------------------------------------- P4 深灰暗字警車（Louisville Police Stealth）
# 真車的 ghost graphics 是比車身亮一點的灰字；512 預覽要讀得出來，字比底色亮約 70 階。
GHOST = hexrgb("#8a9096")


def police_stealth(car):
    bold, cond = font(*BOLD), font(*COND)

    def side(img, X):
        text(img, "POLICE", bold, (X(950), 392), GHOST, height=136)
        text(img, "CITY OF LOUISVILLE", cond, (X(950), 528), GHOST, height=66)   # 50 px 在 512 預覽糊掉，66 才讀得出
        rect(img, box(X, 1360, 300, 1720, 326), GHOST)          # 車斗側一條暗線，停在後輪拱前上方，不碰車尾轉角
        _star(img, (X(1820), 395), 58, GHOST, hexrgb("#2b2e32"), GHOST)

    return _views(
        car, side,
        top=lambda im: text(im, "POLICE", bold, (512, 215), GHOST, height=96, angle=180),
        front=lambda im: text(im, "POLICE", bold, (512, 452), GHOST, height=64),
        rear=lambda im: text(im, "POLICE", bold, (480, 392), GHOST, height=104),
    )


# ---------------------------------------------------------------- P5 深紅金條警長車（Meade County Sheriff）
def police_red_gold(car):
    bold, cond = font(*BOLD), font(*COND)

    def side(img, X):
        rect(img, box(X, 560, 548, 1340, 578), GOLD)            # 門檻上方一道金條，只在前後門
        rect(img, box(X, 1380, 336, 1740, 360), GOLD)           # 車斗側金條，在後輪拱上方收住
        text(img, "SHERIFF", bold, (X(950), 420), GOLD, height=140)
        text(img, "MEADE COUNTY", cond, (X(1590), 296), GOLD, height=54)   # 車斗側上緣往車尾斜降，字放低一點才不被切
        badge(img, (X(1830), 400), 58, GOLD, GOLD)

    def rear(im):
        rect(im, (212, 448, 811, 474), GOLD)
        text(im, "SHERIFF", bold, (465, 380), GOLD, height=96)   # 尾門 x≈770 有保留徽章，字往左收

    return _views(
        car, side,
        top=lambda im: text(im, "SHERIFF", bold, (512, 215), GOLD, height=90, angle=180),
        front=lambda im: text(im, "SHERIFF", bold, (512, 452), GOLD, height=62),
        rear=rear,
    )


# ---------------------------------------------------------------- P6 白綠警長車（Bulletin County Sheriff）
GREEN6 = hexrgb("#0f5a3a")


def police_white_green(car):
    bold, cond = font(*BOLD), font(*COND)

    def side(img, X):
        # 車斗側整片深綠，前緣斜切（從門後緣起，不壓到門上的字）；綠色一路到車尾，所以 rear、top 的車斗也塗綠，轉角才接得起來
        polygon(img, [(X(1330), 600), (X(1470), 150), (X(2048), 150), (X(2048), 600)], GREEN6)
        text(img, "SHERIFF", bold, (X(950), 392), GREEN6, height=136)
        text(img, "BULLETIN COUNTY", cond, (X(950), 528), GREEN6, height=66)
        _star(img, (X(1640), 292), 60, WHITE, GREEN6, WHITE)

    def top(im):
        rect(im, (0, 1340, im.width, im.height), GREEN6)
        text(im, "SHERIFF", bold, (512, 215), GREEN6, height=90, angle=180)

    def rear(im):
        rect(im, (0, 0, im.width, im.height), GREEN6)
        text(im, "SHERIFF", bold, (465, 392), WHITE, height=96)

    return _views(car, side, top=top,
                  front=lambda im: text(im, "SHERIFF", bold, (512, 452), GREEN6, height=62), rear=rear)


# ---------------------------------------------------------------- M3 軍綠黑分區＋模板漆編號（Recon Green）
# 主 MOD 的 Tactical Green 是 (68,80,62) 偏灰暗綠；這款用偏黃、較亮的橄欖綠，下半部黑，再加沙色模板漆字。
BLACK3 = hexrgb("#151617")
SAND = hexrgb("#c9b98a")


def _stencil(img, s, fnt, center, fill, height, angle=0):
    """模板漆字：每個有封閉字洞的字從中間切一道縫（stencil 的橋）。"""
    pad = height
    tmp = Image.new("RGBA", (int(height * len(s) * 1.2) + pad * 2, height * 3), (0, 0, 0, 0))
    x0, y0, x1, y1 = text(tmp, s, fnt, (tmp.width // 2, tmp.height // 2), fill, height=height)
    bb = fnt.getbbox(s)
    k = height / (bb[3] - bb[1])
    gap = max(8, round(height * 0.07))
    d = ImageDraw.Draw(tmp)
    for i, ch in enumerate(s):
        if ch not in "0468ABDOPQR9":
            continue
        cb = fnt.getbbox(ch)
        cx = x0 + (2 - bb[0] + fnt.getlength(s[:i]) + (cb[0] + cb[2]) / 2) * k
        d.rectangle((cx - gap / 2, y0, cx + gap / 2, y1), fill=(0, 0, 0, 0))
    if angle:
        tmp = tmp.rotate(angle, resample=Image.BICUBIC)
    img.alpha_composite(tmp, (round(center[0] - tmp.width / 2), round(center[1] - tmp.height / 2)))


def recon_green(car):
    bold = font(*BOLD)

    def side(img, X):
        # 下半部黑：前後門與車斗都從 y 470 往下黑，前端停在前輪拱後、後端停在 x 1900 前，不碰車頭車尾轉角
        rect(img, box(X, 560, 470, 1900, 600), BLACK3)
        rect(img, box(X, 1340, 365, 1900, 600), BLACK3)         # 車斗側後輪拱以下黑
        _stencil(img, "R-07", bold, (X(950), 385), SAND, 150)

    def top(im):
        rect(im, (200, 90, 824, 335), BLACK3)                    # 引擎蓋黑
        _stencil(im, "R-07", bold, (512, 212), SAND, 120, angle=180)

    def rear(im):
        rect(im, (0, 420, im.width, im.height), BLACK3)
        _stencil(im, "R-07", bold, (470, 365), BLACK3, 90)

    return _views(car, side, top=top,
                  front=lambda im: rect(im, (0, 405, im.width, im.height), BLACK3), rear=rear)


# ---------------------------------------------------------------- 程序紋理共用：值雜訊
def _noise(rng, w, h, cell, octaves=4):
    """fBm 值雜訊，0–1，cell 是最粗一層的格距（像素，各視圖同一比例）。"""
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(4, cell // (2 ** o))
        g = rng.random((h // c + 3, w // c + 3)).astype(np.float32)
        big = Image.fromarray(g, "F").resize(((w // c + 3) * c, (h // c + 3) * c), Image.BICUBIC)
        acc += amp * np.asarray(big)[c:c + h, c:c + w]
        tot += amp
        amp *= 0.5
    acc /= tot
    return (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)


def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- M4 不鏽鋼鏽蝕做舊（Rust Wrap）
RUST = [np.array(c, np.float32) for c in ((176, 96, 40), (138, 66, 28), (82, 42, 20))]


def _rust_view(w, h, seed, vertical):
    rng = np.random.default_rng(seed)
    n = _noise(rng, w, h, 180, 5)
    tone = _noise(rng, w, h, 60, 3)
    fine = _noise(rng, w, h, 28, 2)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    bias = 0.16 * yy - 0.07 if vertical else np.full((h, 1), -0.04, np.float32)   # 側面、前後越往下越鏽
    m = n + bias + (fine - 0.5) * 0.12                                           # 細雜訊讓鏽斑邊緣破碎
    core = _smooth(0.53, 0.57, m) * (0.70 + 0.30 * tone)                         # 鏽斑本體，濃淡不均
    halo = _smooth(0.44, 0.53, m) * 0.30                                         # 外圍淡淡的鏽水漬
    pits = ((fine > 0.78) & (m > 0.42)) * 0.85                                   # 鏽斑附近的小點蝕
    a = np.maximum(np.maximum(core, halo), pits).astype(np.float32)
    t = np.clip((tone - 0.2) / 0.6, 0, 1)[..., None]
    col = RUST[0] * (1 - t) + RUST[1] * t
    deep = _smooth(0.62, 0.70, m)[..., None]                                     # 鏽最重的核心偏深褐
    col = col * (1 - deep) + RUST[2] * deep
    if vertical:   # 流痕：從鏽斑下緣往下拖、越往下越細越淡
        r = random.Random(seed)
        ys, xs = np.nonzero(core > 0.6)
        for _ in range(int(w * h / 30000) if len(xs) else 0):
            i = r.randrange(len(xs))
            x, y = int(xs[i]), int(ys[i])
            while y < h - 1 and core[y, x] > 0.5:
                y += 1
            sw, ln = r.uniform(6, 14), r.randint(80, 260)
            for j in range(min(ln, h - y)):
                f = j / ln
                hw = max(1, round(sw * (1 - 0.6 * f)))
                sl = (y + j, slice(max(0, x - hw), min(w, x + hw)))
                fa = 0.65 * (1 - f)
                col[sl] = np.where((a[sl] < fa)[:, None], RUST[1], col[sl])   # 流痕比原本的鏽濃的地方換流痕色
                a[sl] = np.maximum(a[sl], fa)
    rgba = np.dstack([col, a[..., None] * 255]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def rust_wrap(car):
    v = {}
    for i, name in enumerate(VIEWS):
        b = blank(car, name)
        v[name] = _rust_view(b.width, b.height, 4204 + i, name != "top")
    return v


# ---------------------------------------------------------------- S6 黑白塗鴉迷彩（Graffiti Camo）
GREYS = [hexrgb("#c4c7ca"), hexrgb("#8d9196"), hexrgb("#5b5f64")]


def _curve(r, w, h, n):
    """隨機平滑曲線：在隨機控制點之間做 Catmull-Rom 內插。"""
    x, y = r.uniform(0, w), r.uniform(0, h)
    ang = r.uniform(0, 6.283)
    ctrl = []
    for _ in range(n):
        ctrl.append((x, y))
        ang += r.uniform(-1.6, 1.6)
        step = r.uniform(90, 220)
        x, y = x + math.cos(ang) * step, y + math.sin(ang) * step
    pts = []
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)]
        for t in np.linspace(0, 1, 10, endpoint=False):
            t2, t3 = t * t, t * t * t
            pts.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    pts.append(ctrl[-1])
    return pts


def _stroke(d, pts, width, fill):
    d.line(pts, fill=fill, width=width, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse((p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2), fill=fill)


def _graffiti_view(w, h, seed):
    r = random.Random(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = w * h / (2048 * 768)                                   # 各視圖照面積撒，密度一致
    # 筆畫都放粗：512 預覽下 2048 原圖約縮 4 倍，30 px 以下的線會糊成灰
    for _ in range(round(10 * k)):                              # 灰色大塊
        cx, cy, s = r.uniform(0, w), r.uniform(0, h), r.uniform(120, 240)
        a0 = r.uniform(0, 6.283)
        pts = [(cx + math.cos(a0 + j * 6.283 / 5 + r.uniform(-0.4, 0.4)) * s * r.uniform(0.5, 1.2),
                cy + math.sin(a0 + j * 6.283 / 5 + r.uniform(-0.4, 0.4)) * s * r.uniform(0.5, 1.0)) for j in range(5)]
        d.polygon(pts, fill=r.choice(GREYS))
    for _ in range(round(8 * k)):                               # 空心粗線（黑邊白芯，像噴漆泡泡字的筆畫）
        pts = _curve(r, w, h, r.randint(3, 6))
        wd = r.randint(70, 96)
        _stroke(d, pts, wd, INK)
        _stroke(d, pts, wd - 40, WHITE)
    for _ in range(round(12 * k)):                              # 實心黑、深灰線
        pts = _curve(r, w, h, r.randint(3, 7))
        _stroke(d, pts, r.randint(34, 54), INK if r.random() < 0.7 else GREYS[2])
    for _ in range(round(8 * k)):                               # 鋸齒線
        x, y = r.uniform(0, w), r.uniform(0, h)
        ang = r.uniform(0, 6.283)
        pts = [(x, y)]
        for j in range(r.randint(4, 7)):
            seg = r.uniform(70, 120)
            turn = ang + (0.9 if j % 2 else -0.9)
            x, y = x + math.cos(turn) * seg, y + math.sin(turn) * seg
            pts.append((x, y))
        d.line(pts, fill=INK, width=r.randint(34, 44), joint="curve")
    for _ in range(round(24 * k)):                              # 噴點
        x, y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(16, 30)
        d.ellipse((x - s, y - s, x + s, y + s), fill=INK)
    return img


def graffiti_camo(car):
    v = {}
    for i, name in enumerate(VIEWS):
        b = blank(car, name)
        v[name] = _graffiti_view(b.width, b.height, 6306 + i)
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "Cybertruck_PoliceStealth": dict(car="cybertruck", id="PoliceStealth", name="Louisville Police Stealth",
                                     base="#2b2e32", finish="matte", blend="smooth", lightbar=True,
                                     draw=police_stealth),
    "Cybertruck_PoliceRedGold": dict(car="cybertruck", id="PoliceRedGold", name="Meade County Sheriff",
                                     base="#6a0f18", finish="gloss", blend="smooth", lightbar=True,
                                     draw=police_red_gold),
    "Cybertruck_PoliceWhiteGreen": dict(car="cybertruck", id="PoliceWhiteGreen", name="Bulletin County Sheriff",
                                        base="white", finish="gloss", blend="smooth", lightbar=False,
                                        draw=police_white_green),
    "Cybertruck_ReconGreen": dict(car="cybertruck", id="ReconGreen", name="Recon Green",
                                  base="#6b7840", finish="matte", blend="smooth", lightbar=False, draw=recon_green),
    "Cybertruck_RustWrap": dict(car="cybertruck", id="RustWrap", name="Rust Wrap",
                                base="stainless", finish="matte", blend="hard", lightbar=False, draw=rust_wrap),
    "Cybertruck_GraffitiCamo": dict(car="cybertruck", id="GraffitiCamo", name="Graffiti Camo",
                                    base="white", finish="matte", blend="hard", lightbar=False, draw=graffiti_camo),
}
