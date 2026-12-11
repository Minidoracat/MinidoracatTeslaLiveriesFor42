"""外觀包自帶的零件模型（Blender 無頭，一次一個）。

    B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
    "$B" -b --factory-startup --python scripts/blender/parts.py -- ledbar      # 或 aero、starman、bullbar、plating

- ledbar：M5 Cybertruck 沙色越野的車頂 LED 燈條：外殼與支架 model MinidoracatTeslaLiveriesFor42_Cybertruck_LedBar，
  LED 燈面拆成 _Cybertruck_LedBar_Lamp（主 MOD 的車輛 shader，跟頭燈一起亮）；檢查照整支量
- aero：S7 Model S Pikes Peak 的尾翼與前鏟（_ModelS_Aero）
- starman：S3 Roadster 駕駛座的太空衣假人（_Roadster_Starman），照主 MOD 這台車的駕駛坐姿
- bullbar：M6 Cybertruck 外掛裝甲的重型前保桿（網孔格柵、兩側裝甲翼、梯形上框、托架，_Cybertruck_BullBar），
  兩顆方燈與上框燈條拆成 _Cybertruck_BullBar_Lamp（跟頭燈一起亮）；裝主 MOD 外側防護件時藏起，對 Armor 互穿只記數
- plating：M6 Cybertruck 外掛裝甲的四片銅橄欖角狀輪拱板（_Cybertruck_Plating），車斗後段門型架與兩支鞭狀天線拆成
  _Cybertruck_Plating_Rack（裝主 MOD 車斗架 RoofRackBed 時藏起，對它互穿只記數）；與主 MOD 的 Armor、RoofRack、
  RoofRackDeck 及 bullbar 皆不互穿，輪拱板對 RoofRackBed 也不互穿

網格在主 MOD 車身網格的座標（+Y 車頭、+Z 上、−X 駕駛側，1 單位 = 1 格），零件 model 不寫 offset、model 腳本
scale 0.5495，同主 MOD 推桿（主 repo scripts/blender/skf/pushbar.py）。車身、車門動畫、輪胎與坐姿借主 repo（環境變數
TESLA_REPO，預設同層的 MinidoracatTeslaFor42）的 pzveh、armor、seat_anim、xanim，只讀不寫；調色盤
MinidoracatTeslaLiveriesFor42_Parts.png 是外觀包自己的，所有模型共用（新色只能加在 RGB 最後）。
檢查結果寫 temp/parts/<part>_check.json。通過才寫 MOD 的 FBX（幾何與色格沒變就不覆寫）；不過就只寫
temp/parts/<名稱>.fbx 給人看，exit 1。
"""
import json, math, os, re, sys

PACK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAIN = os.path.abspath(os.environ.get("TESLA_REPO", os.path.join(PACK, "..", "MinidoracatTeslaFor42")))
CARS = {"ledbar": "cybertruck", "aero": "model_s", "starman": "roadster",
        "bullbar": "cybertruck", "plating": "cybertruck"}
PART = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [""])[0]
if PART not in CARS:
    raise SystemExit(f"parts.py -- <{'|'.join(CARS)}>")
os.environ["CAR"] = CARS[PART]
sys.path[:0] = [os.path.join(MAIN, "scripts", "blender", "common"), os.path.join(MAIN, "scripts", "blender", "skf")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
import pzveh as pv  # noqa: E402
import armor as am  # noqa: E402

PREFIX = "MinidoracatTeslaLiveriesFor42"
MEDIA = os.path.join(PACK, "MOD", PREFIX, "Contents", "mods", PREFIX, "42", "media")
OUT = os.path.join(PACK, "temp", "parts")
LOW_Z = -0.20                     # Roadster 腳踏空間與椅墊底下（starman_check）
# 假人坐著本來就壓進這幾格（握方向盤、坐椅子、膝蓋碰儀表下緣）：記互穿的三角形對數並設上限（32321b4 的姿勢實測），
# 改姿勢變多就擋下來，重看俯視截圖有沒有穿出儀表、中控上表面再調上限
CABIN_CAP = {"seat": 355, "dash": 207, "console": 147, "wheel": 169}
TEX, TEX_PX, CELL_PX = PREFIX + "_Parts", 64, 16
# 主 MOD 車輛 shader（MinidoracatTesla_vehicle）的燈面：UV1 填 cell 17，跟頭燈一起亮白光
# （主 repo docs/livery/README_ZH.md「跟大燈一起亮的燈面」；主 MOD 有 MinidoracatTeslaAPI.SHADER_API 才認得）
LAMP_UV1 = (-81.5, 0.5)
# 色格：順序就是在貼圖上的位置，改順序要三個模型一起重建
RGB = {"black": (20, 20, 22),     # 尾翼、前鏟、燈條外殼
       "mount": (36, 37, 40),     # 支架
       "red": (176, 24, 30),      # S7 側板、前鏟前緣
       "lens": (238, 238, 230),   # LED 燈面：拆到 _Lamp 模型後只剩檢查用（色格留著，後面的格才不會移位）
       "suit": (226, 226, 222),   # 太空衣、頭盔
       "trim": (52, 54, 58),      # 太空衣深色片、手套
       "visor": (8, 8, 10),       # 面罩
       "sole": (150, 152, 156),   # 靴子、頸環、鞭狀天線
       "olive": (118, 112, 86),   # M6 銅橄欖色角狀輪拱板（與貼圖覆板同 RGB）
       "armor": (96, 92, 84)}     # M6 裝甲前保桿、門型架暖深槍灰鋼板


# ---- 調色盤、網格、匯出 ----
def cell_uv(cell):
    k, per = list(RGB).index(cell), TEX_PX // CELL_PX
    return (k % per + 0.5) * CELL_PX / TEX_PX, 1 - (k // per + 0.5) * CELL_PX / TEX_PX


def texture():
    img = np.zeros((TEX_PX, TEX_PX, 4))
    img[..., 3] = 1.0
    img[..., :3] = np.array(RGB["black"]) / 255       # 濾波超出色格邊時讀到黑
    for c, rgb in RGB.items():
        u, v = cell_uv(c)
        x, y, h = int(u * TEX_PX), int(v * TEX_PX), CELL_PX // 2
        img[y - h:y + h, x - h:x + h, :3] = np.array(rgb) / 255
    path = os.path.join(MEDIA, "textures", "Vehicles", TEX + ".png")
    if os.path.isfile(path):
        old = bpy.data.images.load(path)
        if tuple(old.size) == (TEX_PX, TEX_PX) and np.allclose(
                np.array(old.pixels[:]).reshape(TEX_PX, TEX_PX, 4), img, atol=0.6 / 255):
            return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pv.save_png(img, path, TEX)
    print("PARTS wrote", path)


def solid(kit, V, T, cell, tag="piece"):
    """一個封閉的面組：有號體積是負的就翻面，法線一律朝外（遊戲的車輛 shader 剔除背面）"""
    V, T = np.asarray(V, float), np.asarray(T, int)
    vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    kit.add(V, T[:, ::-1] if vol < 0 else T, cell, tag)


def prism(kit, poly, axis, a, b, cell, tag="piece"):
    """平面多邊形 poly（另兩軸的座標，從頂點平均點看是星形）沿 axis（0 x、1 y、2 z）從 a 擠到 b"""
    poly = np.asarray(poly, float)
    n = len(poly)
    other = [i for i in range(3) if i != axis]
    ring = np.vstack([poly, poly.mean(0)])
    V = np.zeros((2 * (n + 1), 3))
    for k, s in enumerate((a, b)):
        V[k * (n + 1):(k + 1) * (n + 1), other] = ring
        V[k * (n + 1):(k + 1) * (n + 1), axis] = s
    c0, c1 = n, 2 * n + 1
    T = [(c0, (i + 1) % n, i) for i in range(n)] + [(c1, n + 1 + i, n + 1 + (i + 1) % n) for i in range(n)]
    T += [t for i in range(n) for j in [(i + 1) % n] for t in ((i, j, n + 1 + j), (i, n + 1 + j, n + 1 + i))]
    solid(kit, V, T, cell, tag)


def ellipsoid(kit, c, axes, cell, n=12, m=8):
    """以 c 為中心、半軸 axes（三個互相垂直的向量，第三個是極軸）的橢球"""
    c, A = np.asarray(c, float), np.asarray(axes, float)
    V = [c + A[2]] + [c + math.sin(t) * (math.cos(p) * A[0] + math.sin(p) * A[1]) + math.cos(t) * A[2]
                      for t in np.linspace(0, math.pi, m + 1)[1:-1] for p in np.linspace(0, 2 * math.pi, n, endpoint=False)] + [c - A[2]]
    top, bot = 0, len(V) - 1
    ring = lambda r, j: 1 + r * n + j % n       # noqa: E731
    T = [(top, ring(0, j), ring(0, j + 1)) for j in range(n)]
    T += [t for r in range(m - 2) for j in range(n) for t in ((ring(r, j), ring(r + 1, j), ring(r + 1, j + 1)),
                                                              (ring(r, j), ring(r + 1, j + 1), ring(r, j + 1)))]
    T += [(bot, ring(m - 2, j + 1), ring(m - 2, j)) for j in range(n)]
    solid(kit, V, T, cell)


def frame(d):
    """d 方向的單位向量，加兩個和它垂直的單位向量"""
    d = np.asarray(d, float) / np.linalg.norm(d)
    a = np.cross(d, (1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0))
    a /= np.linalg.norm(a)
    return d, a, np.cross(d, a)


def mesh(kit, name, keep=None, lamp=False):
    """keep：只留這些三角形（布林遮罩，None 全留）。lamp：主 MOD 車輛 shader 的燈面，UV0 不讀但要在、UV1 一律 cell 17，
    網格只能有這兩層 UV（遊戲照順序讀前兩層）"""
    V, T, C = np.concatenate(kit.V), np.concatenate(kit.T), np.array(kit.cell)
    if keep is not None:
        used, inv = np.unique(T[keep], return_inverse=True)
        V, T, C = V[used], inv.reshape(-1, 3), C[keep]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], T.tolist())
    uv = np.repeat(np.array([cell_uv(c) for c in C]), 3, axis=0).ravel()
    uv0, uv1 = (np.full_like(uv, 0.5), np.tile(LAMP_UV1, 3 * len(T))) if lamp else (uv, uv)
    for layer, u in (("UV0", uv0), ("UV1", uv1)):   # vehiclewheel 讀第二層；只有一層時貼圖會亂、不報錯
        me.uv_layers.new(name=layer).data.foreach_set("uv", u)
    me.polygons.foreach_set("use_smooth", np.zeros(len(T), bool))
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(ob, name, out_dir):
    out = os.path.join(out_dir, name + ".fbx")
    tmp = os.path.join(OUT, name + ".tmp.fbx")
    pv.export_fbx(ob, tmp)
    new = pv.read_fbx(tmp)[0]
    if os.path.isfile(out) and all(np.array_equal(a, b) for a, b in zip(new, pv.read_fbx(out)[0])):
        os.remove(tmp)                     # 幾何和色格都沒變：留著舊檔（每次匯出的位元組不同）
        print("PARTS", name, "unchanged", out)
    else:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        os.replace(tmp, out)
        print("PARTS", name, "wrote", out)


# ---- 檢查 ----
def against(kit, label, meshes, res, bad, min_gap=0.008, fail=True):
    """kit 和別的網格（同一個車身座標）：互穿的三角形數、最近距離；meshes：[(頂點, 三角形)]。fail=False 時只記數不計失敗"""
    V, T = np.concatenate(kit.V), np.concatenate(kit.T)
    abvh = BVHTree.FromPolygons(V.tolist(), T.tolist())
    samp = np.concatenate([V[T].mean(1), V])
    pairs, gap, at = 0, 0.3, None
    for v, t in meshes:
        b = BVHTree.FromPolygons(np.asarray(v).tolist(), np.asarray(t).tolist())
        pairs += len(abvh.overlap(b))
        for p in samp:
            hit = b.find_nearest(Vector(p), gap)
            if hit[0] is not None and hit[3] < gap:
                gap, at = hit[3], p.round(3).tolist()
    res[label] = {"overlaps": pairs, "gap": round(gap, 4), "at": at, **({} if fail else {"counted_only": True})}
    if fail and (pairs or gap < min_gap):
        bad.append(label)


def sub(kit, keep):
    """kit 裡 keep（布林遮罩）那些三角形，當成另一個 kit（給 against 量）"""
    T = np.concatenate(kit.T)[keep]
    used, inv = np.unique(T, return_inverse=True)
    part = am.Kit()
    part.V, part.T = [np.concatenate(kit.V)[used]], [inv.reshape(-1, 3)]
    return part


def upgrades(kit, names, res, bad, allow=(), label="upgrade "):
    """主 MOD 的升級件（玩家可以裝在同一台車上的 FBX，車身座標）；allow 裡的只記數不算失敗"""
    for nm in names:
        path = os.path.join(pv.VEH_DIR, f"{pv.NAME}_{nm}.fbx")
        if not os.path.isfile(path):
            raise SystemExit(f"{path}: 主 MOD 沒有這個升級件")
        against(kit, label + nm, [(v, t) for v, t, _ in pv.read_fbx(path)], res, bad, fail=nm not in allow)


# ---- M5 車頂 LED 燈條 ----
def ledbar(kit, car):
    """車頂稜線前緣、擋風玻璃上方一支橫向燈條（照 m5 真車照片），兩支支架立在車頂。
    主 MOD 量過的警示燈架範圍：x ±0.46、y 0.34–0.54、z 0.631–0.727（主 repo livery.md 警示燈一節）。"""
    hw, yc, d, h = 0.40, 0.43, 0.07, 0.065
    foot = [(x, y) for x in np.linspace(-hw, hw, 9) for y in np.linspace(yc - d / 2, yc + d / 2, 4)]
    zr = max(z for x, y in foot for z in [car.roof(x, y)] if z is not None)
    zb = zr + 0.03
    zc = zb + h / 2
    prism(kit, [(yc - d / 2, zb), (yc + d / 2, zb), (yc + d / 2, zb + h), (yc - d / 2, zb + h)], 0, -hw, hw, "black")
    n, gap = 12, 0.008
    seg = (2 * hw - 0.03 - gap * (n - 1)) / n
    yf = yc + d / 2
    for k in range(n):                     # LED 一格一格，中間留黑縫
        x0 = -hw + 0.015 + k * (seg + gap)
        prism(kit, [(yf - 0.002, zc - 0.021), (yf + 0.004, zc - 0.021), (yf + 0.004, zc + 0.021), (yf - 0.002, zc + 0.021)],
              0, x0, x0 + seg, "lens")
    yb = 0.405                             # 支架立在稜線上（往前就是下斜的擋風玻璃）
    for x in (-hw + 0.07, hw - 0.07):      # 支架：車頂到燈條底，腳墊高度取腳墊範圍內最高的車頂
        z0 = max(car.roof(x + dx, yb + dy) for dx in (-0.03, 0, 0.03) for dy in (-0.02, 0, 0.02)) + am.STANDOFF
        prism(kit, [(x - 0.012, yb - 0.012), (x + 0.012, yb - 0.012), (x + 0.012, yb + 0.012), (x - 0.012, yb + 0.012)],
              2, z0, zb + 0.004, "mount", "mount")
        prism(kit, [(x - 0.03, yb - 0.02), (x + 0.03, yb - 0.02), (x + 0.03, yb + 0.02), (x - 0.03, yb + 0.02)],
              2, z0, z0 + 0.008, "mount", "mount")


# ---- S7 尾翼與前鏟 ----
def aero(kit, car):
    """照 Pikes Peak 真車照片：車尾高處一片大尾翼（黑）配紅色側板，車頭保桿底一片前鏟（黑、紅色前緣）。"""
    # 尾翼：翼片前緣 y0、z0，弦長 0.20、後緣往上翹，兩端紅色側板；兩支鵝頸支柱從後保桿下段往後上方接到翼片。
    # 尾門掀起時最後緣掃到 y -2.188（z 0.3–0.6）、-2.107（z 0），|x| ≤ 0.563：翼片與支柱都在它後面。
    # 支柱在 |x| 0.26：車牌（±0.18）和尾燈（|x| ≥ 0.349）之間，從八個方向看都不擋。
    y0, z0, xs = -2.205, 0.62, 0.70
    foil = [(0.0, 0.0), (0.05, -0.008), (0.12, 0.0), (0.20, 0.035), (0.20, 0.045), (0.12, 0.03), (0.05, 0.026), (0.012, 0.016)]
    prism(kit, [(y0 - b, z0 + n) for b, n in foil], 0, -xs + 0.004, xs - 0.004, "black")
    prism(kit, [(y0 - 0.06, z0 + 0.06), (y0 - 0.20, z0 + 0.10), (y0 - 0.20, z0 + 0.11), (y0 - 0.06, z0 + 0.072)],
          0, -xs + 0.004, xs - 0.004, "black")       # 上層小翼
    for s in (1, -1):
        prism(kit, [(y0 + 0.03, z0 - 0.07), (y0 - 0.25, z0 - 0.05), (y0 - 0.27, z0 + 0.13), (y0 + 0.01, z0 + 0.09)],
              0, s * xs - 0.006, s * xs + 0.006, "red")
    for x in (-0.26, 0.26):                # 車牌斜看（135°／225°）的視線在 y -2.14 左右穿過這裡：支柱立在它後面
        yb = car.front(x, -0.28, -0.21, -1)
        if yb is None:
            raise SystemExit(f"aero: 支柱腳 x {x:.2f} 量不到後保桿")
        path = [(x, -yb - am.STANDOFF, -0.245), (x, -2.25, -0.245), (x, -2.30, -0.10), (x, -2.31, 0.30), (x, -2.30, z0 + 0.02)]
        kit.sweep(path, am.rect(-0.03, 0.03, -0.006, 0.006), cell="mount", tag="mount", up=(1, 0, 0), smooth=False)
    # 前鏟：保桿底下一片平板，前緣在保桿最前緣再往前 0.07，紅色前緣
    xs_f = np.linspace(-0.70, 0.70, 15)
    zf = -0.42
    front = [car.front(x, zf - 0.08, zf + 0.12, 1) for x in xs_f]
    if any(f is None for f in front):
        raise SystemExit("aero: 前鏟的範圍有一段量不到保桿")
    under = min(h[2] for x in xs_f for y in np.linspace(1.86, max(front), 6)
                for h in [car.hit((x, y, -4), (0, 0, 1))] if h is not None)
    zt = under - 0.012
    plate = [(xs_f[0], 1.86)] + [(x, f + 0.07) for x, f in zip(xs_f, front)] + [(xs_f[-1], 1.86)]
    prism(kit, plate, 2, zt - 0.014, zt, "black")
    lip = [(x, f + 0.065, zt - 0.007) for x, f in zip(xs_f, front)]
    kit.sweep(lip, am.rect(-0.007, 0.007, -0.0095, 0.0095), cell="red", smooth=False)
    for x, f in ((xs_f[0], front[0]), (xs_f[-1], front[-1])):   # 兩端小擋板
        prism(kit, [(1.88, zt - 0.014), (f + 0.07, zt - 0.014), (f + 0.07, zt + 0.03), (1.88, zt + 0.01)], 0,
              x - 0.005, x + 0.005, "black")
    for x in (-0.45, 0.0, 0.45):           # 吊架到保桿底
        y = 1.93
        h = car.hit((x, y, -4), (0, 0, 1))
        prism(kit, [(x - 0.01, y - 0.015), (x + 0.01, y - 0.015), (x + 0.01, y + 0.015), (x - 0.01, y + 0.015)],
              2, zt - 0.002, h[2] - am.STANDOFF, "mount", "mount")


# ---- S3 太空衣假人 ----
def starman(kit):
    """主 MOD 這台車駕駛座的坐姿（seat_anim 的 Roadster 駕駛片段；骨架位置與身體粗細量原版 MaleBody），換成太空衣：
    白色衣服、深色手套與肩片、灰靴、頭盔加黑色面罩。只取骨架位置與粗細，不帶原版網格。"""
    import seat_anim
    import vanilla
    from xanim import pose, read_anim, read_x, skin
    clip = seat_anim.idle_clips("Roadster")[0]
    anim = read_anim(seat_anim.source(clip))
    G = seat_anim.posed(anim[0], pose(anim), clip)
    t = open(os.path.join(pv.MEDIA, "scripts", "vehicles", pv.NAME + ".txt"), encoding="utf-8").read()
    seat = np.array(re.search(r"passenger FrontLeft\s*\{.*?position inside\s*\{\s*offset\s*=\s*([-\d. ]+),", t, re.S)[1]
                    .split(), float)
    scale = float(re.search(r"model\s*\{[^}]*?scale\s*=\s*([\d.]+)", t, re.S)[1])

    def place(P):                           # 主 repo seat_head.py place()：.X 模型座標 → 車身網格座標
        sx, sy, sz = seat * scale
        return np.c_[-sx - 1.5 * P[:, 0], sz - 1.5 * P[:, 2], sy + 1.5 * P[:, 1]]

    J = {b: place(np.array([G[b][3, :3]]))[0] for b in G}
    V, sw, _ = read_x(f"{vanilla.PZ}/models_X/Skinned/MaleBody.x")
    P = place(skin(V, sw, G))
    wmax, main = np.zeros(len(V)), np.full(len(V), "", object)
    for bone, (idx, w, _) in sw.items():
        up = w > wmax[idx]
        wmax[idx[up]], main[idx[up]] = w[up], bone

    def radius(bone, a, b, q=75, pad=1.12):
        """bone 的身體頂點到 a→b 線段的距離（百分位）× pad：衣服比身體鼓"""
        pts = P[main == bone]
        d = b - a
        tt = np.clip((pts - a) @ d / (d @ d), 0, 1)
        return float(np.percentile(np.linalg.norm(pts - (a + tt[:, None] * d), axis=1), q)) * pad

    def limb(a, b, r0, r1, cell="suit", n=10):
        """a 到 b 的圓錐管，兩端各一顆球補關節"""
        _, e1, e2 = frame(b - a)
        ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        Vt = [a + r0 * (c * e1 + s * e2) for c, s in ring] + [b + r1 * (c * e1 + s * e2) for c, s in ring] + [a, b]
        T = [(2 * n, (k + 1) % n, k) for k in range(n)] + [(2 * n + 1, n + k, n + (k + 1) % n) for k in range(n)]
        T += [t for k in range(n) for j in [(k + 1) % n] for t in ((k, j, n + j), (k, n + j, n + k))]
        solid(kit, Vt, T, cell)
        for c, r in ((a, r0), (b, r1)):
            ellipsoid(kit, c, np.eye(3) * r, cell, n=8, m=6)

    j = lambda b: J["Bip01_" + b]           # noqa: E731
    lat = np.array((1.0, 0, 0))
    # 軀幹：骨盆→腰→胸→頸三段橢球，橢圓截面（左右寬、前後薄）
    spine = [j("Pelvis"), j("Spine"), j("Spine1"), j("Neck")]
    for a, b, bone, w, pd in ((spine[0], spine[1], "Pelvis", 0.92, 0.9), (spine[1], spine[2], "Spine", 0.98, 1.08),
                              (spine[2], spine[3], "Spine1", 1.0, 1.08)):     # 臀部不加厚：底下就是車身地板
        d, _, _ = frame(b - a)
        dep = np.cross(d, lat)
        pts = P[main == "Bip01_" + bone]
        rl = float(np.percentile(np.abs((pts - a) @ lat), 92)) * 1.08 * w
        rd = float(np.percentile(np.abs((pts - a) @ dep), 85)) * pd
        ellipsoid(kit, (a + b) / 2, [lat * rl, dep * rd, d * (np.linalg.norm(b - a) / 2 + 0.6 * rd)], "suit", n=14, m=8)
    # 頭盔：頭部頂點的中心，半徑取頭寬再加三成；面罩是往前挪的一顆扁橢球，露出頭盔前面的一片
    head = P[main == "Bip01_Head"]
    hc = (head.min(0) + head.max(0)) / 2
    hr = float((head.max(0) - head.min(0))[0]) / 2 * 1.32
    up_ = j("HeadNub") - j("Head")
    up_ /= np.linalg.norm(up_)
    fwd = np.cross(lat, up_)               # 臉朝 +Y（車頭）、和頭的上方向垂直
    fwd *= np.sign(fwd[1])
    side = np.cross(up_, fwd)
    ellipsoid(kit, hc, [side * hr, fwd * hr, up_ * hr * 1.04], "suit", n=16, m=10)
    ellipsoid(kit, hc + fwd * hr * 0.30 - up_ * hr * 0.05, [side * hr * 0.80, fwd * hr * 0.76, up_ * hr * 0.58], "visor",
              n=16, m=10)
    ellipsoid(kit, j("Neck") + (hc - j("Neck")) * 0.15, np.eye(3) * hr * 0.62, "sole", n=12, m=6)   # 頸環
    # 四肢
    for s in "LR":
        cl, sh, el, wr = j(f"{s}_Clavicle"), j(f"{s}_UpperArm"), j(f"{s}_Forearm"), j(f"{s}_Hand")
        tip = (j(f"{s}_Finger1Nub") + j(f"{s}_Finger0Nub")) / 2
        r_up, r_fo = radius(f"Bip01_{s}_UpperArm", sh, el), radius(f"Bip01_{s}_Forearm", el, wr)
        limb(cl, sh, radius(f"Bip01_{s}_Clavicle", cl, sh), r_up)
        limb(sh, el, r_up, r_fo * 1.02)
        ellipsoid(kit, sh, np.eye(3) * r_up * 1.12, "trim", n=10, m=6)   # 肩片
        limb(el, wr, r_fo, r_fo * 0.85)
        r_ha = radius(f"Bip01_{s}_Hand", wr, tip)
        limb(wr, tip, r_ha * 0.95, r_ha * 0.8, "trim")
        hip, kn, an, toe = j(f"{s}_Thigh"), j(f"{s}_Calf"), j(f"{s}_Foot"), j(f"{s}_Toe0Nub")
        r_ca = radius(f"Bip01_{s}_Calf", kn, an)
        limb(hip, kn, radius(f"Bip01_{s}_Thigh", hip, kn), r_ca * 1.05)
        limb(kn, an, r_ca, r_ca * 0.9)
        # 靴子：腳的頂點在「腳尖方向、左右、上下」三軸上的外框，做一顆貼著外框的橢球（沿骨頭的圓管會往兩側撐出去）
        f_ = toe - an
        f_[2] = 0
        f_ /= np.linalg.norm(f_)
        u_ = np.cross(f_, lat) * -1
        foot = P[main == f"Bip01_{s}_Foot"]
        loc = foot @ np.c_[f_, lat, u_]
        lo, hi = loc.min(0), loc.max(0)
        ctr = np.c_[f_, lat, u_] @ ((lo + hi) / 2)
        hx = (hi - lo) / 2 * np.array((0.97, 0.95, 0.92))   # 腳底貼地板：靴子不比腳大
        # 往後挪 0.038：原版腳尖頂進腳踏空間前壁（starman_check 的 footwell walls，挪完離前壁約 0.016）
        ctr = ctr - f_ * 0.038 + u_ * 0.012
        ellipsoid(kit, ctr, [lat * hx[1], u_ * hx[2], f_ * hx[0]], "sole", n=10, m=8)


def starman_check(kit, car, res, bad):
    """假人坐在椅子上、手握方向盤：車內的地板、椅子、儀表、中控、方向盤不算；車殼、玻璃、車頂襯、每扇門
    （含軟頂收合動畫）每一幀都不能碰"""
    allow = [pv.CABIN_CELLS.index(c) for c in ("floor", "seat", "base", "dash", "console", "wheel", "screen_back", "screen",
                                                "bed_rim", "silver")]   # bed_rim、silver：方向盤的金屬件（steering.py）
    ob = car.body
    me = ob.data
    me.calc_loop_triangles()
    loops = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("loops", loops)
    u1 = np.empty(len(me.loops) * 2)
    me.uv_layers["UV1"].data.foreach_get("uv", u1)
    u = u1[0::2][loops].reshape(-1, 3).mean(1)
    cell = np.where(u <= pv.CABIN_UV1_U + 0.5, np.rint(pv.CABIN_UV1_U - u).astype(int), -1)
    v, t = car.world(ob)
    shell = t[~np.isin(cell, allow)]
    # z -0.20 以下是腳踏空間與椅墊底下：主 MOD 的原版坐姿腳底、臀部本來就壓進這裡的地板，
    # 地板只有從車底才看得到。這區的地板只記數量；前壁、側壁（朝向水平的面）和其他車殼一樣不能碰。
    # 不碰也擋不住從輪拱看進來：主 MOD Roadster 的前輪拱沒有朝外的內襯，腳踏空間的壁只有朝車內一面，
    # 從左前輪拱看得到腳（實機 tliv-b3c-look、tliv-b3c-sm；玩家自己坐著也一樣），等主 MOD 補內襯
    low = v[shell].mean(1)[:, 2] < LOW_Z
    against(kit, "body shell", [(v, shell[~low])], res, bad, min_gap=0.004)
    lowt = shell[low]
    n = np.cross(v[lowt[:, 1]] - v[lowt[:, 0]], v[lowt[:, 2]] - v[lowt[:, 0]])
    wall = np.abs(n[:, 2]) < 0.95 * np.linalg.norm(n, axis=1)   # 只有近水平（傾斜不到約 18°）的才算地板
    against(kit, "footwell walls", [(v, lowt[wall])], res, bad, min_gap=0.004)
    V, T = np.concatenate(kit.V), np.concatenate(kit.T)
    kb = BVHTree.FromPolygons(V.tolist(), T.tolist())
    pairs = kb.overlap(BVHTree.FromPolygons(v.tolist(), lowt[~wall].tolist()))
    res["footwell floor (below z %.2f, counted only)" % LOW_Z] = {
        "overlaps": len(pairs), "kit_top_z": round(max((float(V[T[i]][:, 2].max()) for i, _ in pairs), default=LOW_Z), 3)}
    for c, cap in CABIN_CAP.items():
        n_c = len(kb.overlap(BVHTree.FromPolygons(v.tolist(), t[cell == pv.CABIN_CELLS.index(c)].tolist())))
        res["cabin " + c] = {"overlaps": n_c, "cap": cap}
        if n_c > cap:
            bad.append("cabin " + c)
    against(kit, "glass", [car.world(bpy.data.objects[pv.NAME + "_Glass"])], res, bad, min_gap=0.004)
    if res["footwell floor (below z %.2f, counted only)" % LOW_Z]["kit_top_z"] > LOW_Z + 0.03:
        bad.append("footwell floor")        # 壓進下方的只能是靴底、臀底，不能是高處的部位往下穿
    for part in pv.DOORS:
        against(kit, part + " (every frame)", [(fv, ft) for _, fv, ft in car.poses(part)], res, bad, min_gap=0.004)


def loft(kit, rings, cell, tag="piece", cap0=True, cap1=True):
    """把一串相同頂點數的平面截圈 rings（[ring0, ring1, ...]）依序連成封閉多面體，法線自動朝外。"""
    R = np.asarray(rings, float)
    m, n, _ = R.shape
    V = list(R.reshape(-1, 3))
    T = [t for i in range(m - 1) for j in range(n)
         for j2 in [(j + 1) % n]
         for t in ((i * n + j, (i + 1) * n + j, i * n + j2),
                   (i * n + j2, (i + 1) * n + j, (i + 1) * n + j2))]
    if cap0:
        c0 = len(V)
        V.append(R[0].mean(0))
        T += [(c0, (j + 1) % n, j) for j in range(n)]
    if cap1:
        c1 = len(V)
        V.append(R[-1].mean(0))
        T += [(c1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n) for j in range(n)]
    solid(kit, V, T, cell, tag)


def _frustum(kit, a, b, r0, r1, cell, tag="piece", n=10):
    """a 到 b 的實心圓錐台（兩端封蓋）。"""
    _, e1, e2 = frame(np.asarray(b) - np.asarray(a))
    ang = [2 * math.pi * k / n for k in range(n)]
    ring0 = [np.asarray(a) + r0 * (math.cos(t) * e1 + math.sin(t) * e2) for t in ang]
    ring1 = [np.asarray(b) + r1 * (math.cos(t) * e1 + math.sin(t) * e2) for t in ang]
    loft(kit, [ring0, ring1], cell, tag)


# ---- M6 外掛裝甲前保桿（bullbar） ----
def bullbar(kit, car, geo):
    """M6 重型裝甲前保桿：下保桿折角橫樑＋中央網孔格柵＋兩側厚重裝甲翼＋兩顆方燈＋梯形上框＋上框燈條＋托架。
    從前車牌（|x|<0.18、離地 0.39–0.52）下方與兩側繞過，翼頂壓在原廠下頭燈（0.546）之下，
    梯形上框穿過車牌與下頭燈的 45° 視線走廊、頂緣壓在前行李廂蓋（0.779）與日行燈（0.787）之下。"""
    Z = lambda zg: zg - geo["zmid"]         # noqa: E731

    def nose_y(x):
        """車頭折線前表面基準 y（貼合 Cybertruck 楔形車頭、往前突出約 13 cm，營造重型裝甲厚重感）"""
        ax = abs(x)
        return float(np.interp(ax, [0.0, 0.37, 0.58, 0.800], [2.482, 2.472, 2.418, 2.318]))

    def clear_y(x0, x1, zg0, zg1, margin=0.015):
        """在 x0..x1、離地 zg0..zg1 範圍內量原車最凸的 y，加 margin 當保桿背面安全線"""
        ys = [f for x in np.linspace(x0, x1, 9)
              for f in [car.front(x, Z(zg0) - 0.012, Z(zg1) + 0.012, 1)] if f is not None]
        return (max(ys) if ys else 2.15) + margin

    # 1. 下保桿主體橫樑（離地 0.215–0.382，整片在車牌下緣 0.39 之下，帶厚重底護板斜面與上沿突唇）
    xs_lo = [-0.800, -0.58, -0.37, 0.37, 0.58, 0.800]
    yb_bot_seg = [clear_y(min(a, b) - 0.01, max(a, b) + 0.01, 0.21, 0.34, 0.018) for a, b in zip(xs_lo[:-1], xs_lo[1:])]
    yb_top_seg = [clear_y(min(a, b) - 0.01, max(a, b) + 0.01, 0.29, 0.39, 0.018) for a, b in zip(xs_lo[:-1], xs_lo[1:])]
    rings_lo = []
    for i, x in enumerate(xs_lo):
        yf = nose_y(x)
        yb_b = max(yb_bot_seg[max(0, i - 1)], yb_bot_seg[min(len(yb_bot_seg) - 1, i)])
        yb_t = max(yb_top_seg[max(0, i - 1)], yb_top_seg[min(len(yb_top_seg) - 1, i)])
        yb_b = max(yb_b, yb_bot_seg[max(0, len(xs_lo) - 2 - i)], yb_bot_seg[min(len(yb_bot_seg) - 1, len(xs_lo) - 1 - i)])
        yb_t = max(yb_t, yb_top_seg[max(0, len(xs_lo) - 2 - i)], yb_top_seg[min(len(yb_top_seg) - 1, len(xs_lo) - 1 - i)])
        z_bot = Z(0.212 if abs(x) <= 0.58 else 0.246)
        z_ch = Z(0.260 if abs(x) <= 0.58 else 0.284)
        z_top = Z(0.382)
        rings_lo.append([
            (x, yb_b, z_bot),
            (x, yf - 0.032, z_bot),
            (x, yf, z_ch),
            (x, yf, z_top),
            (x, yb_t, z_top),
        ])
    loft(kit, rings_lo, "armor")
    # 下保桿底緣深灰防撞底護板＋中央上緣水平裝甲突唇（呼應參考圖厚重階梯層次）
    rings_skid = []
    for x in (-0.55, -0.37, 0.37, 0.55):
        yf = nose_y(x)
        rings_skid.append([
            (x, yf - 0.088, Z(0.204)),
            (x, yf - 0.026, Z(0.214)),
            (x, yf + 0.008, Z(0.256)),
            (x, yf - 0.062, Z(0.256)),
        ])
    loft(kit, rings_skid, "mount")
    prism(kit, [(2.470, Z(0.368)), (2.504, Z(0.368)), (2.504, Z(0.382)), (2.470, Z(0.382))], 0, -0.385, 0.385, "mount")

    # 2. 中央網孔格柵（|x| <= 0.355, 離地 0.254–0.372）：深黑暗底板＋厚外框＋橫豎細條拼出 4x10 方孔網格
    gx, gz0, gz1 = 0.355, Z(0.254), Z(0.372)
    gy0, gy1 = 2.478, 2.502
    prism(kit, [(gy0, gz0), (gy0 + 0.008, gz0), (gy0 + 0.008, gz1), (gy0, gz1)], 0, -gx, gx, "black")
    fw = 0.014
    prism(kit, [(gy0, gz0), (gy1, gz0), (gy1, gz0 + fw), (gy0, gz0 + fw)], 0, -gx - fw, gx + fw, "armor")
    prism(kit, [(gy0, gz1 - fw), (gy1, gz1 - fw), (gy1, gz1), (gy0, gz1)], 0, -gx - fw, gx + fw, "armor")
    for s in (-1, 1):
        prism(kit, [(gy0, gz0), (gy1, gz0), (gy1, gz1), (gy0, gz1)], 0, s * gx - (0 if s > 0 else fw),
              s * gx + (fw if s > 0 else 0), "armor")
    for zc in np.linspace(gz0 + fw + 0.018, gz1 - fw - 0.018, 3):
        prism(kit, [(gy0 + 0.006, zc - 0.0038), (gy1 - 0.003, zc - 0.0038),
                    (gy1 - 0.003, zc + 0.0038), (gy0 + 0.006, zc + 0.0038)], 0, -gx, gx, "armor")
    for xc in np.linspace(-gx + 0.062, gx - 0.062, 9):
        prism(kit, [(gy0 + 0.006, gz0 + fw), (gy1 - 0.002, gz0 + fw),
                    (gy1 - 0.002, gz1 - fw), (gy0 + 0.006, gz1 - fw)], 0, xc - 0.0042, xc + 0.0042, "armor")

    # 3. 兩側厚重裝甲翼（離地 0.376–0.526，避開前車牌 45° 視線 |x|>=0.445，頂緣壓在原廠下頭燈 0.546 之下）
    wing_yb = [
        clear_y(0.43, 0.59, 0.37, 0.53, 0.016),
        clear_y(0.57, 0.81, 0.37, 0.53, 0.016),
    ]
    for s in (-1, 1):
        xs_w = [s * v for v in (0.445, 0.58, 0.805)]
        if s < 0:
            xs_w = xs_w[::-1]
        rings_w = []
        for x in xs_w:
            ax = abs(x)
            yf = float(np.interp(ax, [0.445, 0.58, 0.805], [2.444, 2.408, 2.302]))
            yb = float(np.interp(ax, [0.445, 0.58, 0.805], [max(2.335, wing_yb[0]), max(2.290, wing_yb[0]), max(2.222, wing_yb[1])]))
            rings_w.append([
                (x, yb, Z(0.376)),
                (x, yf, Z(0.376)),
                (x, yf + 0.018, Z(0.492)),
                (x, yf + 0.018, Z(0.526)),
                (x, yb, Z(0.526)),
            ])
        loft(kit, rings_w, "armor")
        # 翼肩上沿厚防撞護沿（外凸如參考圖的橫向裝甲肩）
        rings_cap = []
        for x in xs_w:
            ax = abs(x)
            yf = float(np.interp(ax, [0.445, 0.58, 0.805], [2.444, 2.408, 2.302]))
            rings_cap.append([
                (x, yf - 0.012, Z(0.494)),
                (x, yf + 0.032, Z(0.494)),
                (x, yf + 0.032, Z(0.524)),
                (x, yf - 0.012, Z(0.524)),
            ])
        loft(kit, rings_cap, "mount")

        # 4. 兩顆矩形方燈（嵌在左右裝甲翼前方 |x| 0.48–0.665, 離地 0.398–0.474）
        lx0, lx1 = sorted((s * 0.48, s * 0.665))
        ly_f = lambda x: float(np.interp(abs(x), [0.445, 0.58, 0.805], [2.444, 2.408, 2.302])) + 0.012  # noqa: E731
        lz0, lz1 = Z(0.398), Z(0.474)
        rings_hs = [[(x, ly_f(x) - 0.020, lz0), (x, ly_f(x) + 0.014, lz0),
                     (x, ly_f(x) + 0.014, lz1), (x, ly_f(x) - 0.020, lz1)] for x in (lx0, lx1)]
        loft(kit, rings_hs, "black")
        n_pod, gap_p = 4, 0.006
        pw = (lx1 - lx0 - 0.018 - gap_p * (n_pod - 1)) / n_pod
        for k in range(n_pod):
            px0 = lx0 + 0.009 + k * (pw + gap_p)
            px1 = px0 + pw
            rings_ln = [[(x, ly_f(x) + 0.012, lz0 + 0.011), (x, ly_f(x) + 0.018, lz0 + 0.011),
                         (x, ly_f(x) + 0.018, lz1 - 0.011), (x, ly_f(x) + 0.012, lz1 - 0.011)] for x in (px0, px1)]
            loft(kit, rings_ln, "lens")

    # 5. 梯形上框（Bull bar hoop）＋上框 LED 燈條：斜切折角寬鋼板梯形框（照參考圖厚實折角比例）
    hy_b, hy_f = 2.358, 2.416
    z_base, z_mid, z_top, z_in = Z(0.376), Z(0.555), Z(0.754), Z(0.678)
    for s in (-1, 1):
        col_r = [
            [(s * 0.362, hy_b, z_base), (s * 0.418, hy_b, z_base), (s * 0.418, hy_f, z_base), (s * 0.362, hy_f, z_base)],
            [(s * 0.354, hy_b, z_mid), (s * 0.408, hy_b, z_mid), (s * 0.408, hy_f, z_mid), (s * 0.354, hy_f, z_mid)],
            [(s * 0.258, hy_b, z_top), (s * 0.324, hy_b, z_top), (s * 0.324, hy_f, z_top), (s * 0.258, hy_f, z_top)],
        ]
        loft(kit, col_r, "armor")
        # 斜柱底部與裝甲翼之間的連接加強塊
        prism(kit, [(hy_b + 0.005, Z(0.376)), (hy_f, Z(0.376)), (hy_f, Z(0.520)), (hy_b + 0.005, Z(0.520))],
              0, min(s * 0.408, s * 0.452), max(s * 0.408, s * 0.452), "armor")
    prism(kit, [(hy_b, z_in), (hy_f, z_in), (hy_f, z_top), (hy_b, z_top)], 0, -0.324, 0.324, "armor")
    # 頂樑上緣薄深灰加強蓋片
    prism(kit, [(hy_b + 0.004, z_top - 0.002), (hy_f - 0.004, z_top - 0.002),
                (hy_f - 0.004, z_top + 0.006), (hy_b + 0.004, z_top + 0.006)], 0, -0.305, 0.305, "mount")
    bhw = 0.215
    bzc = (z_in + z_top) / 2
    prism(kit, [(hy_f - 0.008, bzc - 0.018), (hy_f + 0.006, bzc - 0.018),
                (hy_f + 0.006, bzc + 0.018), (hy_f - 0.008, bzc + 0.018)], 0, -bhw, bhw, "black")
    n_top, gap_t = 8, 0.006
    seg_t = (2 * bhw - 0.018 - gap_t * (n_top - 1)) / n_top
    for k in range(n_top):
        x0 = -bhw + 0.009 + k * (seg_t + gap_t)
        prism(kit, [(hy_f + 0.004, bzc - 0.011), (hy_f + 0.010, bzc - 0.011),
                    (hy_f + 0.010, bzc + 0.011), (hy_f + 0.004, bzc + 0.011)], 0, x0, x0 + seg_t, "lens")

    # 6. 托架（mount）：底盤托架（兩支主樑往後接到車頭下方）＋ 翼背托架（兩支接到原車下保桿前緣）
    for x in (-0.34, 0.34):
        yb = 2.16
        foot = [car.hit((x + dx, yb + dy, -4), (0, 0, 1)) for dx in (-0.015, 0, 0.015) for dy in (-0.015, 0, 0.015)]
        if any(h is None for h in foot):
            raise SystemExit(f"bullbar: 托架 x={x} y={yb} 量不到車頭底面")
        top = min(h[2] for h in foot) - am.STANDOFF
        zm = Z(0.250)
        kit.sweep([(x, 2.38, zm), (x, yb, zm), (x, yb, top)],
                  am.rect(-0.016, 0.016, -0.012, 0.012), cell="mount", tag="mount", smooth=False)
    for x in (-0.62, 0.62):
        zm = Z(0.45)
        face = max(car.front(x + dx, zm - 0.016, zm + 0.016, 1) for dx in (-0.016, 0, 0.016))
        kit.sweep([(x, 2.34, zm), (x, face + am.STANDOFF, zm)],
                  am.rect(-0.014, 0.014, -0.014, 0.014), cell="mount", tag="mount", smooth=False)


# ---- M6 外掛裝甲輪拱板、車斗門型架與天線（plating） ----
def plating(kit, car, geo):
    """M6 四片銅橄欖色角狀輪拱板、車斗後段門型架、兩支鞭狀天線（半徑 >= 0.012）。
    輪拱板避開前後輪全轉向／全行程包絡、Armor 門檻管、車門開合動畫與左後充電口（離地 0.917，
    左後輪拱於充電口處切出存取缺口至離地 0.858）；門型架與天線避開 RoofRack／RoofRackDeck、TrunkTonneau 與 TrunkDoor，
    從 kit.rack 那個三角形起是門型架與天線（model Rack，裝車斗架 RoofRackBed 時藏起：兩者佔同一塊空間）。"""
    Z = lambda zg: zg - geo["zmid"]         # noqa: E731

    def arch_plate(side_sign, inner_yz, outer_yz, x_out_lo, x_out_hi, x_in_floor=0.774,
                   mount_segs=(0, 2, 4), seg_x_floor=None):
        """在單側建立一片折角梯形裝甲輪拱板（沿 inner_yz -> outer_yz 兩圈角點建實心板）。
        每段獨立對覆蓋的四邊形內面做 7x6 射線掃描，確保內面離原車 >= 0.012；斜切外表面呈現厚重裝甲折角感。"""
        n_seg = len(inner_yz) - 1
        s = side_sign
        for i in range(n_seg):
            (y0i, z0i), (y1i, z1i) = inner_yz[i], inner_yz[i + 1]
            (y0o, z0o), (y1o, z1o) = outer_yz[i], outer_yz[i + 1]
            ys_all = (y0i, y1i, y0o, y1o)
            zs_all = (z0i, z1i, z0o, z1o)
            floor_i = (seg_x_floor or {}).get(i, x_in_floor)
            bx_in = floor_i
            bx_out = floor_i
            for u in np.linspace(-0.08, 1.08, 7):
                yi, zi = y0i + u * (y1i - y0i), z0i + u * (z1i - z0i)
                yo, zo = y0o + u * (y1o - y0o), z0o + u * (z1o - z0o)
                for v in np.linspace(-0.08, 1.08, 7):
                    yq, zq = yi + v * (yo - yi), zi + v * (zo - zi)
                    h = car.hit((4 * s, yq, zq), (-s, 0, 0))
                    if h is not None and abs(h[0]) > 0.60:
                        if v <= 0.65:
                            bx_in = max(bx_in, abs(h[0]))
                        if v >= 0.25:
                            bx_out = max(bx_out, abs(h[0]))
            xi_in = max(floor_i, bx_in + 0.015)
            xi_hi = max(floor_i, bx_out + 0.015)
            xo0 = max(x_out_lo, xi_in + 0.042)
            xo1 = max(x_out_hi, xi_hi + 0.022)
            r0 = [(s * xi_in, y0i, z0i), (s * xo0, y0i, z0i), (s * xo1, y0o, z0o), (s * xi_hi, y0o, z0o)]
            r1 = [(s * xi_in, y1i, z1i), (s * xo0, y1i, z1i), (s * xo1, y1o, z1o), (s * xi_hi, y1o, z1o)]
            loft(kit, [r0, r1], "olive")
            if i in mount_segs:
                ym, zm = sum(ys_all) / 4, sum(zs_all) / 4
                hits = [abs(h[0]) for dy in (-0.016, 0, 0.016) for dz in (-0.012, 0, 0.012)
                        for h in [car.hit((4 * s, ym + dy, zm + dz), (-s, 0, 0))] if h is not None and abs(h[0]) > 0.70]
                if hits:
                    xa = max(hits) + am.STANDOFF
                    xb = min(xi_in, xi_hi) + 0.010
                    if xb > xa + 0.002:
                        prism(kit, [(ym - 0.014, zm - 0.010), (ym + 0.014, zm - 0.010),
                                    (ym + 0.014, zm + 0.010), (ym - 0.014, zm + 0.010)],
                              0, min(s * xa, s * xb), max(s * xa, s * xb), "mount", "mount")

    # 1. 前輪拱板（左右對稱）：避開前輪全轉向全行程包絡（y 1.244..2.000, zg_max 0.832）、前門門縫 y=1.10；
    #    前腿收在離地 0.715 以上（照參考圖前短後長的角狀造型），讓原廠下頭燈最外側角在 135°／225° 的 30° 仰角視線從下方通過。
    f_in = [(1.215, Z(0.40)), (1.238, Z(0.68)), (1.365, Z(0.860)),
            (1.880, Z(0.860)), (1.965, Z(0.715))]
    f_out = [(1.135, Z(0.38)), (1.165, Z(0.72)), (1.315, Z(0.945)),
             (1.908, Z(0.932)), (2.020, Z(0.715))]
    for s in (-1, 1):
        arch_plate(s, f_in, f_out, x_out_lo=0.902, x_out_hi=0.845, mount_segs=(0, 2, 3))

    # 2. 後輪拱板：前後斜腿緊貼原車身、外唇厚重，後腿底緣收在離地 0.43 貼齊原車後輪拱折線不露空隙，
    #    頂段高度 >= 0.858 避開後輪上彈最高點（0.832 + 0.020 = 0.852），頂緣包覆到離地 0.932 蓋住原車黑輪拱（0.890）；
    #    左後輪拱（s=-1）在充電口（y=-1.398, zg=0.917）處開出工整梯形斜切存取缺口（上緣壓在 0.858，完全不擋充電口八方向視線）。
    r_in_full = [(-1.782, Z(0.39)), (-1.758, Z(0.68)), (-1.620, Z(0.858)),
                 (-1.140, Z(0.858)), (-1.005, Z(0.68)), (-0.985, Z(0.38))]
    r_out_full = [(-1.862, Z(0.38)), (-1.828, Z(0.72)), (-1.660, Z(0.932)),
                  (-1.100, Z(0.932)), (-0.935, Z(0.72)), (-0.905, Z(0.36))]
    arch_plate(1, r_in_full, r_out_full, x_out_lo=0.905, x_out_hi=0.845, mount_segs=(0, 1, 3, 4))
    # 左後輪拱（斜切充電口存取槽 y -1.495..-1.300）：前後段包覆到 0.932，槽口 45° 斜切收邊、下方以低肩外唇連成一體
    r_in_L1 = [(-1.782, Z(0.39)), (-1.758, Z(0.68)), (-1.620, Z(0.858)), (-1.495, Z(0.858))]
    r_out_L1 = [(-1.862, Z(0.38)), (-1.828, Z(0.72)), (-1.660, Z(0.932)), (-1.535, Z(0.932))]
    arch_plate(-1, r_in_L1, r_out_L1, x_out_lo=0.905, x_out_hi=0.845, mount_segs=(0, 1))
    r_in_L2 = [(-1.300, Z(0.858)), (-1.140, Z(0.858)), (-1.005, Z(0.68)), (-0.985, Z(0.38))]
    r_out_L2 = [(-1.260, Z(0.932)), (-1.100, Z(0.932)), (-0.935, Z(0.72)), (-0.905, Z(0.36))]
    arch_plate(-1, r_in_L2, r_out_L2, x_out_lo=0.905, x_out_hi=0.845, mount_segs=(1, 2))
    arch_plate(-1, [(-1.505, Z(0.818)), (-1.290, Z(0.818))], [(-1.505, Z(0.858)), (-1.290, Z(0.858))],
               x_out_lo=0.905, x_out_hi=0.892, x_in_floor=0.874, mount_segs=())

    kit.rack = len(kit.cell)               # 之後的三角形（門型架、天線）進 model Rack
    # 3. 車斗後段門型架（y -2.08..-1.48，避開 RoofRackDeck y>=-0.61、TrunkTonneau |x|<=0.650 / z<=0.461、TrunkDoor y<=-2.174）
    def rail_z(x, y):
        h = car.hit((x, y, 4), (0, 0, -1))
        if h is None:
            raise SystemExit(f"plating: 車斗頂脊 ({x:.3f}, {y:.3f}) 量不到車身")
        return h[2]

    rx = 0.700
    y_fr, y_bk = -1.48, -2.08
    z_fr = max(rail_z(rx, y_fr), rail_z(-rx, y_fr))
    z_bk = max(rail_z(rx, y_bk), rail_z(-rx, y_bk))
    for s in (-1, 1):
        x = s * rx
        p_lo0, p_lo1 = (x, y_fr, z_fr + 0.042), (x, y_bk, z_bk + 0.042)
        p_hi0, p_hi1 = (x, y_fr - 0.03, z_fr + 0.134), (x, y_bk + 0.02, z_bk + 0.124)
        kit.sweep([p_lo0, p_lo1], am.rect(-0.020, 0.020, -0.017, 0.017), cell="armor", smooth=False)
        kit.sweep([p_hi0, p_hi1], am.rect(-0.015, 0.015, -0.015, 0.015), cell="armor", smooth=False)
        # 側架內嵌銅橄欖色戰術側護板條（呼應輪拱與參考圖車尾 MOLLE 架質感）
        for t0, t1 in ((0.08, 0.45), (0.55, 0.90)):
            ya0, ya1 = y_fr + t0 * (y_bk - y_fr), y_fr + t1 * (y_bk - y_fr)
            zlo0 = (z_fr + 0.058) + t0 * (z_bk - z_fr)
            zlo1 = (z_fr + 0.058) + t1 * (z_bk - z_fr)
            zhi0 = (z_fr + 0.118) + t0 * (z_bk + 0.108 - (z_fr + 0.118))
            zhi1 = (z_fr + 0.118) + t1 * (z_bk + 0.108 - (z_fr + 0.118))
            prism(kit, [(ya0, zlo0), (ya1, zlo1), (ya1, zhi1), (ya0, zhi0)], 0, x - 0.008, x + 0.008, "olive")
        for t in (0.04, 0.50, 0.96):
            ya = y_fr + t * (y_bk - y_fr)
            za0 = (z_fr + 0.042) + t * (z_bk - z_fr)
            za1 = (z_fr + 0.134) + t * (z_bk + 0.124 - (z_fr + 0.134))
            kit.sweep([(x, ya, za0), (x, ya, za1)], am.rect(-0.014, 0.014, -0.014, 0.014),
                      cell="mount", up=(0, 1, 0), smooth=False)
        for yf_p in (y_fr - 0.03, y_bk + 0.04):
            z_surf = max(rail_z(x + dx, yf_p + dy) for dx in (-0.012, 0, 0.012) for dy in (-0.015, 0, 0.015))
            t = (yf_p - y_fr) / (y_bk - y_fr)
            z_bar = (z_fr + 0.042) + t * (z_bk - z_fr)
            kit.sweep([(x, yf_p, z_surf + am.STANDOFF), (x, yf_p, z_bar)],
                      am.rect(-0.016, 0.016, -0.020, 0.020), cell="mount", tag="mount", up=(0, 1, 0), smooth=False)

    # 門型主拱架（在 y = -1.54 跨過貨斗上方，橫樑 z = +0.560 遠高於 TrunkTonneau 頂 0.461）
    y_arch = -1.54
    z_a0 = z_fr + 0.120
    z_a1 = 0.560
    arch_pts = [(-rx, y_arch, z_a0), (-0.57, y_arch, z_a1), (0.57, y_arch, z_a1), (rx, y_arch, z_a0)]
    kit.sweep(arch_pts, am.rect(-0.022, 0.022, -0.020, 0.020), cell="armor", up=(0, 1, 0), smooth=False)
    for s in (-1, 1):
        kit.sweep([(s * 0.60, y_arch, z_a1 - 0.02), (s * rx, y_bk + 0.05, z_bk + 0.120)],
                  am.rect(-0.016, 0.016, -0.016, 0.016), cell="armor", smooth=False)

    # 4. 兩支鞭狀天線（半徑底 0.017 -> 頂 0.014 >= 0.012，高聳伸出車頂之上）
    y_ant = -2.02
    z_ant0 = z_bk + 0.120
    for s in (-1, 1):
        xa = s * rx
        # 彈簧底座（mount）
        _frustum(kit, (xa, y_ant, z_ant0 - 0.005), (xa, y_ant, z_ant0 + 0.068), 0.023, 0.020, "mount", n=10)
        # 天線桿身（sole 淺灰金屬，半徑全程 >= 0.014，遊戲裡清晰可見）
        _frustum(kit, (xa, y_ant, z_ant0 + 0.062), (xa, y_ant, 1.08), 0.017, 0.014, "sole", n=10)
        # 頂端圓帽（black）
        ellipsoid(kit, (xa, y_ant, 1.086), np.eye(3) * 0.018, "black", n=8, m=6)


def main():
    os.makedirs(OUT, exist_ok=True)
    texture()
    car = am.Car()
    kit = am.Kit()
    names = {"ledbar": "Cybertruck_LedBar", "aero": "ModelS_Aero", "starman": "Roadster_Starman",
             "bullbar": "Cybertruck_BullBar", "plating": "Cybertruck_Plating"}
    name = PREFIX + "_" + names[PART]
    res, bad = {}, []
    if PART == "starman":
        starman(kit)
        ob = mesh(kit, name)
        starman_check(kit, car, res, bad)
        upgrades(kit, ("Armor",), res, bad)
    else:
        geo = json.load(open(os.path.join(pv.TMP, "geometry.json")))
        builders = {"ledbar": lambda k, c: ledbar(k, c), "aero": lambda k, c: aero(k, c),
                    "bullbar": lambda k, c: bullbar(k, c, geo), "plating": lambda k, c: plating(k, c, geo)}
        builders[PART](kit, car)
        ob = mesh(kit, name)
        r, b = am.check(car, ob, kit, geo["zmid"], geo["centre_y"], geo)   # 主 MOD 推桿的同一套
        res.update(r)
        # 尾翼是真車就有的：斜後方（135°／225°）看，翼片擋掉一點對角的尾燈、支柱擋掉一點對側的車牌。
        # 這兩項給上限（尾燈每個方向 ≤ 2%、車牌 ≤ 25%），其他照推桿的規則一點都不能擋
        soft = {"rear lamps": 0.02, "rear plate": 0.25} if PART == "aero" else {}
        for k in b:
            if k in soft and max(r[k]["hidden_by_view_deg"].values()) <= soft[k]:
                res.setdefault("accepted", {})[k] = soft[k]
            else:
                bad.append(k)
        if PART == "ledbar":
            upgrades(kit, ("Armor", "PushBar", "RoofRack", "RoofRackDeck", "RoofRackBed"), res, bad)
        elif PART == "aero":
            upgrades(kit, ("Armor",), res, bad)
        elif PART == "bullbar":
            # 裝外側防護件（Armor）時保桿會藏起：對 Armor 只記數不算失敗；對三款車頂架與 plating 必須不互穿
            upgrades(kit, ("Armor", "RoofRack", "RoofRackDeck", "RoofRackBed"), res, bad, allow=("Armor",))
            other = am.Kit()
            plating(other, car, geo)
            against(kit, "part plating", [(np.concatenate(other.V), np.concatenate(other.T))], res, bad)
        elif PART == "plating":
            upgrades(kit, ("Armor", "RoofRack", "RoofRackDeck"), res, bad)
            rack = np.arange(len(kit.cell)) >= kit.rack
            # 車斗架和門型架佔同一塊空間，裝上時 model Rack 藏起（Parts.lua Init.Plating）：輪拱板要過、Rack 只記數
            upgrades(sub(kit, ~rack), ("RoofRackBed",), res, bad, label="plates vs upgrade ")
            upgrades(sub(kit, rack), ("RoofRackBed",), res, bad, allow=("RoofRackBed",), label="rack vs upgrade ")
            other = am.Kit()
            bullbar(other, car, geo)
            against(kit, "part bullbar", [(np.concatenate(other.V), np.concatenate(other.T))], res, bad)
    V = np.concatenate(kit.V)
    res = {"part": PART, "pass": not bad, "fails": bad, "tris": len(ob.data.polygons),
           "bbox": [V.min(0).round(4).tolist(), V.max(0).round(4).tolist()], **res}
    json.dump(res, open(os.path.join(OUT, PART + "_check.json"), "w"), indent=1)
    print("PARTS", PART, json.dumps(res))
    dest = OUT if bad else os.path.join(MEDIA, "models_X", "vehicles")
    if PART in ("ledbar", "bullbar"):      # 燈面拆成第二個 model（外殼在燈面後面留著面，燈面凸出 4 mm）
        bpy.data.objects.remove(ob)
        lens = np.array(kit.cell) == "lens"
        export(mesh(kit, name, keep=~lens), name, dest)
        export(mesh(kit, name + "_Lamp", keep=lens, lamp=True), name + "_Lamp", dest)
    elif PART == "plating":                # 門型架與天線拆成 model Rack（讓位車斗架）
        bpy.data.objects.remove(ob)
        rack = np.arange(len(kit.cell)) >= kit.rack
        export(mesh(kit, name, keep=~rack), name, dest)
        export(mesh(kit, name + "_Rack", keep=rack), name + "_Rack", dest)
    else:
        export(ob, name, dest)
    if bad:
        raise SystemExit(f"{name}: 檢查不過 {bad}（temp/parts/{PART}_check.json）")


if __name__ == "__main__":
    main()
