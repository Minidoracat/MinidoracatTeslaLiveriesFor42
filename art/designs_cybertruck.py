"""第二批：cybertruck 這組的外觀原圖（畫法同 designs.py；共用工具在 common.py）。

Cybertruck 左視圖可塗範圍（量自模板）：前後門 x 560–1340、y 300–585 整片；車斗側 x 1340–1940 只有 y 約 200–365
（後輪拱在 x 1400–1750 底下）；front 視圖上帶 y 311–387、下帶 y 412–494（x 330–690）；rear 尾門 x 212–811、y 309–474。
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from common import GOLD, INK, VIEWS, blank, box, font, hexrgb, polygon, rect, sides, text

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


# ---------------------------------------------------------------- P5 紅車身金徽警長車（Meade County Sheriff）
# 真車（卡達）只有尾門一個金徽和一行小字，車側沒有大字；使用者選「只留徽章」，網址那行小字不畫。
RED5 = hexrgb("#b01e28")


def police_red_gold(car):
    def side(img, X):
        _star(img, (X(765), 442), 100, GOLD, RED5, GOLD)        # 前門中央一個中等金徽，側面才不是素紅

    return _views(car, side, rear=lambda im: _star(im, (480, 395), 74, GOLD, RED5, GOLD))   # 尾門 x≈770 有保留徽章，金徽往左放


# ---------------------------------------------------------------- P6 白綠警長車（Bulletin County Sheriff）
# 真車（杜拜）是白車身，門上一道從前門往後門彎下再上揚的綠色新月弧，外側兩排點線，字放在弧的碗裡。
GREEN6 = hexrgb("#0f5a3a")


def _parabola(x0, x1, ytop, ybot, x):
    u = (x - (x0 + x1) / 2) / ((x1 - x0) / 2)
    return ybot - (ybot - ytop) * u * u


def _dots(img, X, x0, x1, ytop, ybot, r, gap, fill):
    """沿拋物線等弧長撒圓點（點太小縮到 512 會不見，r 至少 9）。"""
    d = ImageDraw.Draw(img)
    xs = np.linspace(x0, x1, 600)
    ys = _parabola(x0, x1, ytop, ybot, xs)
    s = np.concatenate(([0], np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))))
    for t in np.arange(gap / 2, s[-1], gap):
        x, y = X(float(np.interp(t, s, xs))), float(np.interp(t, s, ys))
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def police_white_green(car):
    bold, cond = font(*BOLD), font(*COND)

    def side(img, X):
        xs = np.linspace(580, 1330, 120)
        top = _parabola(580, 1330, 320, 505, xs)
        low = top + 26 * (1 - ((xs - 955) / 375) ** 2)       # 中間粗、兩端尖的新月
        polygon(img, [(X(x), y) for x, y in zip(xs, top)] + [(X(x), y) for x, y in zip(xs[::-1], low[::-1])], GREEN6)
        # 兩排點線拉開 30 px、點距 40：再密縮到 512 就糊成一條粗帶
        _dots(img, X, 572, 1338, 312, 548, 10, 40, GREEN6)
        _dots(img, X, 562, 1340, 302, 578, 10, 40, GREEN6)
        # 全寬 SHERIFF 約 650 px 會壓到弧的兩端，橫向收到 0.8 才整個坐進碗裡
        text(img, "SHERIFF", bold, (X(955), 362), GREEN6, height=116, stretch=0.8)
        text(img, "BULLETIN COUNTY", cond, (X(1600), 292), GREEN6, height=56)

    return _views(car, side,
                  top=lambda im: text(im, "SHERIFF", bold, (512, 215), GREEN6, height=90, angle=180),
                  front=lambda im: text(im, "SHERIFF", bold, (512, 452), GREEN6, height=62),
                  rear=lambda im: text(im, "SHERIFF", bold, (465, 392), GREEN6, height=96))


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


# ---------------------------------------------------------------- S6 深炭灰車身＋螢光綠噴漆塗鴉（Graffiti Camo）
# 真車是深色不鏽鋼車身，兩側一大片螢光綠、黑邊的噴漆字；字形自己畫（抽象筆畫，不照抄真車的字）。
NEON = hexrgb("#a8e63a")
GLYPHS = [                                                     # 單位框 0–1（y 往下）裡的折線，稍微超框才像手噴
    [[(0.9, 0.12), (0.3, 0.0), (0.0, 0.55), (0.35, 1.0), (1.0, 0.85)]],
    [[(0.0, 0.0), (0.5, 0.5), (1.0, -0.1)], [(0.5, 0.5), (0.35, 1.1)]],
    [[(0.1, -0.05), (0.15, 1.0)], [(0.1, 0.0), (0.85, 0.2), (0.2, 0.5), (0.95, 0.78), (0.15, 1.0)]],
    [[(0.1, 1.05), (0.1, 0.0), (0.85, 0.18), (0.2, 0.5), (1.0, 1.0)]],
    [[(0.0, 0.0), (0.12, 1.0), (0.85, 0.95), (1.0, -0.05)]],
    [[(0.1, -0.1), (0.15, 1.1)], [(0.95, 0.0), (0.2, 0.55), (1.0, 1.0)]],
    [[(0.0, 1.0), (0.5, -0.1), (1.0, 1.0)], [(0.15, 0.6), (0.9, 0.55)]],
    [[(-0.05, 0.05), (1.0, 0.0), (0.0, 1.0), (1.05, 0.95)]],
    [[(0.0, 1.0), (0.15, 0.0), (0.5, 0.6), (0.85, 0.0), (1.0, 1.0)]],
]


def _stroke(d, pts, width, fill):
    d.line(pts, fill=fill, width=width, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse((p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2), fill=fill)


def _tag(img, r, slots, sweep=None, drips=True, width=36):
    """一排塗鴉字：slots 是 (cx, top, bottom, 字寬)；先畫全部黑邊再畫綠芯，筆畫交疊處才連成一片。
    線寬 36 是下限：縮到 512 約 9 px，再細就糊成灰。"""
    lines = []
    # 同一排字形不重複：重複會拼出 ZAZA 這種讀得出來的字
    for (cx, top, bot, w), glyph in zip(slots, r.sample(GLYPHS, len(slots))):
        for pl in glyph:
            pts = []
            for u, v in pl:
                u, v = u + r.uniform(-0.1, 0.1), v + r.uniform(-0.1, 0.1)
                pts.append((cx + (u - 0.5 + (0.5 - v) * 0.25) * w, top + v * (bot - top)))   # 往前斜，像手噴
            lines.append((pts, width))
            low = max(pts, key=lambda p: p[1])
            if drips and r.random() < 0.45:
                lines.append(([low, (low[0] + r.uniform(-3, 3), low[1] + r.uniform(30, 70))], width // 2 + 2))
    if sweep:
        lines.append((sweep, width))
    d = ImageDraw.Draw(img)
    for pts, wd in lines:
        _stroke(d, pts, wd + 26, INK)                          # 黑邊每側 13 px，縮到 512 才還看得到一圈
    for pts, wd in lines:
        _stroke(d, pts, wd, NEON)


def graffiti_camo(car):
    def side(img, X):
        r = random.Random(6312)                                # 種子挑過：各排不拼成英文字或俚語（6306 的車斗側是 ZAZA）
        # 門上 5 個大字＋門檻上一道長掃；車斗側只有後輪拱上方 y 200–365 可塗，4 個矮字且不滴，免得滴進輪拱
        _tag(img, r, [(X(cx), 335, 540, 165) for cx in (650, 800, 950, 1100, 1250)],
             sweep=[(X(x), y) for x, y in ((600, 568), (780, 548), (1000, 560), (1220, 538), (1340, 470))])
        _tag(img, r, [(X(cx), 222, 345, 135) for cx in (1420, 1560, 1700, 1830)], drips=False)

    def top(im):
        _tag(im, random.Random(6319), [(cx, 140, 285, 140) for cx in (360, 510, 660)], width=30)

    def rear(im):
        _tag(im, random.Random(6313), [(cx, 330, 450, 110) for cx in (310, 430, 550, 670)], drips=False, width=30)

    return _views(car, side, top=top, rear=rear)


# ---------------------------------------------------------------- M2 消光黑戰術巡邏車（Tactical Patrol）
# 照 UP.FIT 的 Cybertruck 展示車：消光黑車身，不鏽鋼窗下飾條露出亮灰，前後門一個斜體灰色大字標（廠牌字換成自繪的
# TACTICAL 與六角徽），門檻上方一排紅藍短條（真車是側裙 LED，這裡畫在漆上、不會亮）。車頭沒有推桿（兩張真車照片都沒有）。
BLACK2 = hexrgb("#1c1e21")
STEEL = hexrgb("#9aa0a6")
RED2, BLUE2 = hexrgb("#d0242c"), hexrgb("#2457d6")


def _italic(img, s, fnt, center, fill, height, slant=0.22):
    """斜體字：先正著畫在透明圖層，再以字的中線為軸往右上錯切（Bahnschrift 沒有斜體）。"""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    text(layer, s, fnt, center, fill, height=height)
    layer = layer.transform(img.size, Image.AFFINE, (1, slant, -slant * center[1], 0, 1, 0), resample=Image.BICUBIC)
    img.alpha_composite(layer)


def _hex_badge(img, center, r, fill, cut):
    """自畫的六角徽：外框六角形，中間一個朝上的 V 形箭頭（cut 是挖空的顏色＝車身色）。"""
    cx, cy = center
    hexagon = lambda k: [(cx + math.cos(math.pi / 6 + i * math.pi / 3) * r * k, cy + math.sin(math.pi / 6 + i * math.pi / 3) * r * k)
                         for i in range(6)]
    polygon(img, hexagon(1.0), fill)
    polygon(img, hexagon(0.8), cut)
    w = r * 0.5
    polygon(img, [(cx - w, cy + r * 0.32), (cx, cy - r * 0.38), (cx + w, cy + r * 0.32), (cx + w * 0.55, cy + r * 0.32),
                  (cx, cy - r * 0.06), (cx - w * 0.55, cy + r * 0.32)], fill)


def tactical_patrol(car):
    bold = font(*BOLD)

    def side(img, X):
        rect(img, box(X, 560, 300, 1340, 314), STEEL)            # 窗下的不鏽鋼飾條
        _hex_badge(img, (X(630), 418), 60, STEEL, BLACK2)
        _italic(img, "TACTICAL", bold, (X(1030), 420), STEEL, 105)
        text(img, "RAPID RESPONSE", font(*COND), (X(960), 512), STEEL, height=48)
        for i, x in enumerate(range(600, 1300, 100)):          # 門檻上方的紅藍短條
            rect(img, box(X, x, 566, x + 78, 580), RED2 if i % 2 else BLUE2)

    return _views(car, side,
                  rear=lambda im: _italic(im, "TACTICAL", bold, (470, 392), STEEL, 84))   # 尾門 x≈770 有保留徽章


# ---------------------------------------------------------------- M5 沙色越野改裝（Desert Overland）
# 照 UP INVINCIBLE 改裝車：亮面沙色車身，前車廂蓋（含車頭燈條上方那一帶）槍灰；鋼製前保桿用主 MOD 的推桿，
# 擋風玻璃上緣的白色 LED 燈條是外觀包自帶的零件（不在貼圖上）。
GUNMETAL = hexrgb("#4a4d50")


def desert_overland(car):
    return _views(car, lambda img, X: None,
                  top=lambda im: rect(im, (0, 0, im.width, 330), GUNMETAL),       # 引擎蓋 y 90–330
                  front=lambda im: rect(im, (0, 0, im.width, 400), GUNMETAL))    # 車頭燈條以上（上帶 y 311–387）


# ---------------------------------------------------------------- M6 外掛裝甲（Armor Plated）
# 照參考圖 temp/ref-batch4/M_sting.jpg：做舊砂灰不鏽鋼車身（無鏽色）、銅橄欖色引擎蓋覆板＋前緣三顆琥珀燈、
# 前葉子板與車斗側橄欖角板；銅橄欖色與 3D 零件 parts.py RGB["olive"] 共用同一組 (118, 112, 86)。
OLIVE6 = (118, 112, 86, 255)
OLIVE6_DARK = (64, 60, 44, 255)
OLIVE6_HI = (142, 135, 104, 220)
SEAM6 = (44, 42, 38, 185)
AMBER6 = (245, 138, 12, 255)
AMBER6_CORE = (255, 202, 52, 255)
WEATHER6 = [np.array(c, np.float32) for c in ((134, 127, 115), (94, 88, 78), (58, 54, 48))]


def _weathered_view(w, h, seed, vertical):
    """做舊暖砂灰不鏽鋼質感（借 rust_wrap 的 fBm＋流痕結構，改為細膩高頻砂灰磨損與垂直刷紋，無大塊黑雲斑、無鏽色）。"""
    rng = np.random.default_rng(seed)
    broad = _noise(rng, w, h, 220, 4)
    mid = _noise(rng, w, h, 72, 4)
    fine = _noise(rng, w, h, 22, 3)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lower = np.clip((yy - 0.50) / 0.50, 0, 1) * 0.26 if vertical else np.full((h, 1), 0.10, np.float32)
    m = 0.40 * broad + 0.38 * mid + 0.22 * fine + lower * 0.42
    base_wear = _smooth(0.30, 0.78, m) * 0.36
    grain = _smooth(0.54, 0.84, mid * 0.6 + fine * 0.4) * 0.22
    speck = ((fine > 0.78) & (mid > 0.45)) * 0.26
    a = np.clip(base_wear + grain * 0.65 + speck * 0.55 + lower * 0.42, 0, 0.56).astype(np.float32)
    t = np.clip((mid - 0.20) / 0.65, 0, 1)[..., None]
    col = WEATHER6[0] * (1 - t) + WEATHER6[1] * t
    deep = _smooth(0.64, 0.86, m)[..., None] * 0.65
    col = col * (1 - deep) + WEATHER6[2] * deep
    if vertical:
        r = random.Random(seed)
        col_n = rng.normal(0.0, 1.0, (1, w // 2)).astype(np.float32)
        col_n = np.asarray(Image.fromarray(col_n, "F").resize((w, 1), Image.BICUBIC))
        streak_a = np.clip(np.abs(col_n) * 0.085, 0, 0.15)
        a = np.clip(a + streak_a, 0, 0.62)
        ys, xs = np.nonzero(m > 0.58)
        for _ in range(int(w * h / 24000) if len(xs) else 0):
            i = r.randrange(len(xs))
            x, y = int(xs[i]), int(ys[i])
            sw, ln = r.uniform(2.5, 6.5), r.randint(50, 180)
            for j in range(min(ln, h - y)):
                f = j / ln
                hw = max(1, round(sw * (1 - 0.5 * f)))
                sl = (y + j, slice(max(0, x - hw), min(w, x + hw)))
                fa = 0.26 * (1 - f)
                col[sl] = np.where((a[sl] < fa)[:, None], WEATHER6[1], col[sl])
                a[sl] = np.maximum(a[sl], fa)
    rgba = np.dstack([col, a[..., None] * 255]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def _olive_plate(img, pts, hatch=True, border=6):
    """在圖上畫一片帶細斜紋與深色接縫邊框的銅橄欖色角狀裝甲板。"""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([tuple(p) for p in pts], fill=255)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
    x1, y1 = min(w, int(max(xs)) + 3), min(h, int(max(ys)) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    patch = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    patch[..., :4] = OLIVE6
    if hatch:
        yy, xx = np.mgrid[y0:y1, x0:x1]
        diag = ((xx + yy) % 14) < 3
        patch[diag, :3] = np.clip(patch[diag, :3].astype(int) - 14, 0, 255).astype(np.uint8)
        hi = ((xx + yy) % 14) == 7
        patch[hi, :3] = np.clip(patch[hi, :3].astype(int) + 10, 0, 255).astype(np.uint8)
    m = np.asarray(mask)[y0:y1, x0:x1]
    patch[..., 3] = np.where(m > 0, 255, 0)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(Image.fromarray(patch, "RGBA"), (x0, y0))
    d = ImageDraw.Draw(layer)
    closed = [tuple(p) for p in pts] + [tuple(pts[0])]
    d.line(closed, fill=OLIVE6_DARK, width=border, joint="curve")
    # 上緣細高光線，強化金屬板件的折邊厚度感
    if len(pts) >= 2:
        d.line([tuple(pts[0]), tuple(pts[1])], fill=OLIVE6_HI, width=max(2, border // 2))
    img.alpha_composite(layer)


def _amber_lamp(img, cx, cy, w, h):
    """引擎蓋前緣的一顆扁長琥珀標誌燈（深黑外框＋濃橘琥珀三格燈芯，縮到 512 仍清晰耀眼）。"""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.rectangle((x0 - 5, y0 - 4, x1 + 5, y1 + 4), fill=INK)
    d.rectangle((x0, y0, x1, y1), fill=AMBER6)
    gap = max(2, round(w * 0.08))
    cw = (w - gap * 4) / 3
    for k in range(3):
        kx = x0 + gap + k * (cw + gap)
        d.rectangle((kx, y0 + 2, kx + cw, y1 - 2), fill=AMBER6_CORE)


def armor_plated_cybertruck(car):
    v = {}
    for i, name in enumerate(VIEWS):
        b = blank(car, name)
        v[name] = _weathered_view(b.width, b.height, 4206 + i, name != "top")

    # 左右側視圖：緊湊俐落的前葉子板與車斗側銅橄欖角板，保留大面積做舊砂灰不鏽鋼車身
    for name in ("left", "right"):
        img = v[name]
        w = img.width
        X = (lambda x, w=w: w - x) if name == "right" else (lambda x: x)
        # 前葉子板斜角橄欖板：順著車頭斜肩包在前輪拱上方與後三角，與 3D 前輪拱板緊密銜接
        _olive_plate(img, [(X(198), 354), (X(495), 278), (X(556), 314), (X(550), 445),
                           (X(482), 392), (X(265), 392), (X(198), 408)], border=6)
        # 車斗側銅橄欖角板：前緣貼齊後門縫、上緣貼齊車斗頂斜脊、下緣包覆後輪拱上緣（下方留出大片砂灰不鏽鋼車斗）
        _olive_plate(img, [(X(1356), 198), (X(1920), 274), (X(1920), 322), (X(1742), 305),
                           (X(1702), 362), (X(1424), 362), (X(1356), 392)], border=6)
        # 門檻暗做舊邊帶與細微門縫線
        d = ImageDraw.Draw(img)
        d.rectangle(box(X, 560, 552, 1340, 588), fill=(54, 51, 46, 155))
        d.line([(X(950), 300), (X(950), 584)], fill=SEAM6, width=4)

    # 俯視圖（top）：銅橄欖引擎蓋覆板＋後緣梯形黑通氣槽＋前緣三顆扁長濃琥珀燈
    top = v["top"]
    _olive_plate(top, [(204, 92), (820, 92), (820, 336), (204, 336)], hatch=True, border=7)
    polygon(top, [(288, 290), (736, 290), (722, 308), (302, 308)], INK)   # 引擎蓋後方通氣槽（照參考圖）
    for cx in (392, 512, 632):
        _amber_lamp(top, cx, 105, 44, 14)

    # 前視圖（front）：上帶（引擎蓋前緣 y 308–390）整帶銅橄欖覆板＋緊貼日行燈上方的三顆濃琥珀燈
    front = v["front"]
    _olive_plate(front, [(204, 308), (820, 308), (820, 392), (204, 392)], hatch=True, border=6)
    for cx in (392, 512, 632):
        _amber_lamp(front, cx, 373, 44, 13)
    # 下帶（日行燈下方兩側窄角點綴，中央大面積保持做舊砂灰前臉）
    _olive_plate(front, [(204, 412), (272, 412), (254, 496), (204, 496)], hatch=False, border=5)
    _olive_plate(front, [(752, 412), (820, 412), (820, 496), (770, 496)], hatch=False, border=5)

    # 後視圖（rear）：尾門上下細裝甲防擦條（保留中間大片砂灰尾門與右側 Cerberus 徽章）
    rear = v["rear"]
    _olive_plate(rear, [(204, 308), (820, 308), (820, 334), (204, 334)], hatch=False, border=5)
    _olive_plate(rear, [(204, 464), (820, 464), (820, 488), (204, 488)], hatch=False, border=5)
    return v


# ---------------------------------------------------------------- 登記表（鍵與 id 發布後永不改）
LIVERIES = {
    "Cybertruck_PoliceStealth": dict(car="cybertruck", id="PoliceStealth", name="Louisville Police Stealth",
                                     base="#2b2e32", finish="matte", blend="smooth", lightbar=True,
                                     draw=police_stealth),
    "Cybertruck_PoliceRedGold": dict(car="cybertruck", id="PoliceRedGold", name="Meade County Sheriff",
                                     base="#b01e28", finish="gloss", blend="smooth", lightbar=True,
                                     draw=police_red_gold),
    "Cybertruck_PoliceWhiteGreen": dict(car="cybertruck", id="PoliceWhiteGreen", name="Bulletin County Sheriff",
                                        base="white", finish="gloss", blend="smooth", lightbar=False,
                                        draw=police_white_green),
    "Cybertruck_ReconGreen": dict(car="cybertruck", id="ReconGreen", name="Recon Green",
                                  base="#6b7840", finish="matte", blend="smooth", lightbar=False, draw=recon_green),
    "Cybertruck_RustWrap": dict(car="cybertruck", id="RustWrap", name="Rust Wrap",
                                base="stainless", finish="matte", blend="hard", lightbar=False, draw=rust_wrap),
    "Cybertruck_GraffitiCamo": dict(car="cybertruck", id="GraffitiCamo", name="Graffiti Camo",
                                    base="#45494d", finish="matte", blend="hard", lightbar=False, draw=graffiti_camo),
    "Cybertruck_PoliceTactical": dict(car="cybertruck", id="PoliceTactical", name="Tactical Patrol",
                                      base="#1c1e21", finish="matte", blend="smooth", lightbar=True,
                                      draw=tactical_patrol),
    "Cybertruck_DesertOverland": dict(car="cybertruck", id="DesertOverland", name="Desert Overland",
                                      base="#c6a66b", finish="gloss", blend="smooth", pushbar=True,
                                      parts=["Cybertruck_LedBar"], draw=desert_overland),
    "Cybertruck_ArmorPlated": dict(car="cybertruck", id="ArmorPlated", name="Armor Plated",
                                   base="#958c7e", finish="matte", blend="hard",
                                   parts=["Cybertruck_BullBar", "Cybertruck_Plating"], draw=armor_plated_cybertruck),
}
