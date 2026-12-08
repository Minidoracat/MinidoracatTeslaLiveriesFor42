"""在 Blender 裡把烘好的貼圖套到主 MOD 的車身，拍四個 3/4 角度（只給人看）。

blender -b --factory-startup --python art/preview_blender.py -- <car> <skin.png> <out_dir> [extra.json]
工作目錄要是主 repo（借用它 temp/livery-packs/render_all_previews.py 的場景、材質、車輪函式）。
extra.json：{"parts": [[fbx, 調色盤 png], ...], "stow": ["SoftTop"]}。parts 是車身座標的零件（model offset 0），
stow 列的車門不畫（收起來）。車身、車門、玻璃讀主 MOD 出貨的 FBX（貼圖版面一定是遊戲裡那一版）。
semi_trailer 沒有 skf 整車檔：車身與雙胎用主 repo scripts/blender/semi_trailer/build.py 的 body()、wheel() 建。
"""
import json
import os
import runpy
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
car, skin, out_dir = argv[:3]
extra = json.loads(open(argv[3], encoding="utf-8").read()) if len(argv) > 3 else {}
ns = runpy.run_path(os.path.join("temp", "livery-packs", "render_all_previews.py"))


def frame(cam, direction, padding=0.06):
    d = Vector(direction).normalized()
    cam.location = d * 25.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    inv = np.array(cam.matrix_world.inverted())
    pts = []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        m = o.evaluated_get(dg).data
        co = np.empty(len(m.vertices) * 3, dtype=np.float32)
        m.vertices.foreach_get("co", co)
        t = inv @ np.array(o.matrix_world)
        pts.append(co.reshape(-1, 3) @ t[:3, :3].T + t[:3, 3])
    p = np.concatenate(pts)
    lo, hi = p[:, :2].min(0), p[:, :2].max(0)
    sc = bpy.context.scene
    w, h = sc.render.resolution_x, sc.render.resolution_y
    margin = int(min(w, h) * padding)
    s = min((w - 2 * margin) / max(hi[0] - lo[0], 1e-4), (h - 2 * margin) / max(hi[1] - lo[1], 1e-4))
    cam.data.ortho_scale = w / s
    cam.location = cam.matrix_world @ Vector(((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, 0.0))


def shoot():
    """場景裡的車身、零件、輪子都擺好之後：攝影棚燈光，四個 3/4 角度"""
    ns["setup_studio_scene"](w=960, h=600)
    bpy.context.scene.cycles.samples = 16
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    os.makedirs(out_dir, exist_ok=True)
    for tag, d in [("a", (-0.78, 0.68, 0.44)), ("b", (0.78, 0.68, 0.44)), ("c", (0.78, -0.68, 0.44)), ("d", (-0.78, -0.68, 0.44))]:
        frame(cam, d)
        bpy.context.scene.render.filepath = os.path.join(os.path.abspath(out_dir), f"pv_{tag}.png")
        bpy.ops.render.render(write_still=True)
    print("PREVIEW DONE", car)


def trailer():
    """主 repo render_all_previews.py render_semi_trailer() 的做法：只執行 build.py 開始建檔之前的定義"""
    import re
    import types
    path = os.path.join(ns["REPO"], "scripts", "blender", "semi_trailer", "build.py")
    src = open(path, encoding="utf-8").read()
    mod = types.ModuleType("st_defs")
    mod.__file__ = path
    exec(compile(src[:src.find("\nbpy.ops.wm.read_factory_settings(")], path, "exec"), mod.__dict__)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob = mod.body()
    ob.data.materials.clear()
    ob.data.materials.append(ns["make_cycles_mat"]("paint", img=bpy.data.images.load(os.path.abspath(skin)), roughness=0.4))
    ob.data.uv_layers.active = ob.data.uv_layers["UV0"]
    ob.data.uv_layers["UV0"].active_render = True
    wheel = mod.wheel()
    tex = os.path.join(ns["TEX_DIR"], mod.NAME + "_wheel.png")
    wheel.data.materials.clear()
    wheel.data.materials.append(ns["make_cycles_mat"](
        "wheel", base_color=(0.12, 0.12, 0.13), img=bpy.data.images.load(tex) if os.path.isfile(tex) else None, roughness=0.55))
    txt = open(os.path.join(ns["MEDIA"], "scripts", "vehicles", mod.NAME + ".txt"), encoding="utf-8", errors="replace").read()
    wheel.hide_render = True
    for ox, oy, oz in re.findall(r"wheel\s+\w+\s*\{[^}]*?offset\s*=\s*(\S+)\s+(\S+)\s+(\S+),", txt, re.S):
        c = wheel.copy()
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = Matrix.Translation((-float(ox) * ns["S"], float(oz) * ns["S"], float(oy) * ns["S"]))
        c.hide_render = False


def kids(e, n):
    return [c for c in e.elems if c.id == n.encode()]


def load_fbx(path, skip=()):
    """pzveh.export_fbx 寫的 FBX（Blender (x, y, z) 寫成 (x, z, -y)）讀回車身座標，每個 Geometry 一個物件；
    UV 層照順序叫 UV0、UV1，法線照 FBX 的（車身才不會一面一面的）"""
    from io_scene_fbx import parse_fbx
    out = []
    for g in kids(kids(parse_fbx.parse(path)[0], "Objects")[0], "Geometry"):
        gname = g.props[1].split(b"\x00")[0].decode(errors="replace")
        if gname in skip:
            continue
        V = np.array(kids(g, "Vertices")[0].props[0]).reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]
        pvi = np.array(kids(g, "PolygonVertexIndex")[0].props[0])
        T = T0 = np.where(pvi < 0, -pvi - 1, pvi).reshape(-1, 3)
        uvs = [np.array(kids(uv, "UV")[0].props[0]).reshape(-1, 2)[np.array(kids(uv, "UVIndex")[0].props[0])]
               for uv in kids(g, "LayerElementUV")]
        if len(uvs) > 1:
            # 車身的內殼（UV1 u < -1 的車內色格）和外殼重合、方向相反：遊戲剔除背面看不到它，光線追蹤卻隨機挑重合的一面，
            # 外殼變成一塊塊黑斑。內殼各面自己一組點，往車內（它正面的方向）退 1.5 mm
            cab = uvs[1][0::3, 0] < -1.0
            P = V[T[cab]]
            n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            T = T0.copy()
            T[cab] = len(V) + np.arange(len(P) * 3).reshape(-1, 3)
            V = np.concatenate([V, (P + 0.0015 * n[:, None]).reshape(-1, 3)])
        me = bpy.data.meshes.new(gname)
        me.from_pydata(V.tolist(), [], T.tolist())
        for i, uv in enumerate(uvs):
            me.uv_layers.new(name=f"UV{i}").data.foreach_set("uv", uv.ravel())
        nl = kids(g, "LayerElementNormal")
        if nl:
            n = np.array(kids(nl[0], "Normals")[0].props[0]).reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]
            ni = kids(nl[0], "NormalsIndex")
            n = n[np.array(ni[0].props[0])] if ni else n
            if kids(nl[0], "MappingInformationType")[0].props[0] == b"ByVertice":   # 主 MOD 的推桿這類零件
                n = n[T0.ravel()]
            me.normals_split_custom_set(n.tolist())
        o = bpy.data.objects.new(gname, me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return out


if car == "semi_trailer":
    trailer()
    shoot()
    sys.exit(0)
cfg = runpy.run_path(os.path.join(ns["CARS_DIR"], f"{car}.py"))["CAR"]
tmp_dir = os.path.join(ns["REPO"], "temp", cfg["TMP"])
name = cfg["NAME"]
# 主 repo 的 temp/skf_*/skf_whole.blend 是建置中間檔，主 MOD 重排貼圖版面（uv 2，2026-12-08）時沒跟著更新，
# 拿它拍會把新貼圖貼成碎塊；出貨的 FBX 才是遊戲裡那一版
bpy.ops.wm.read_factory_settings(use_empty=True)
load_fbx(os.path.join(ns["VEH_DIR"], f"{name}.fbx"))
# shortcut: 收起的車門（S3 軟頂）整片不畫：FBX 只有關著的形狀，收起的姿勢在開門動畫裡；要拍收起的軟頂再改用 Blender 的 FBX 匯入器套動畫
load_fbx(os.path.join(ns["VEH_DIR"], f"{name}_Doors.fbx"), skip=extra.get("stow", []))
load_fbx(os.path.join(ns["VEH_DIR"], f"{name}_Glass.fbx"))

m_paint = ns["make_cycles_mat"]("paint", img=bpy.data.images.load(os.path.abspath(skin)), roughness=0.3,
                                metallic=0.15 if car == "cybertruck" else 0.05)
m_glass = ns["make_cycles_mat"]("glass", base_color=(0.04, 0.07, 0.10), roughness=0.06, alpha=0.62)
m_cabs = [ns["make_cycles_mat"](f"cab_{i}", base_color=tuple((c / 255.0) ** 2.2 for c in rgb), roughness=0.65)
          for i, rgb in enumerate(ns["CAB"])]


def cull_backfaces(mat):
    """遊戲會剔除背面，Cycles 不會：車身內殼（車內色格）的背面貼在外殼後面，不剔就從外面透出來成黑斑"""
    nt = mat.node_tree
    out = nt.nodes["Material Output"]
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(out.inputs["Surface"].links[0].from_socket, mix.inputs[1])
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[2])
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


for m in [m_paint] + m_cabs:
    cull_backfaces(m)


def paint(o):
    """UV1 的 u 分區：> 1.5 玻璃、< -1 車內色格，其餘烘好的貼圖"""
    me = o.data
    me.uv_layers.active = me.uv_layers["UV0"]
    me.uv_layers["UV0"].active_render = True
    u1 = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers["UV1"].data.foreach_get("uv", u1)
    ls = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get("loop_start", ls)
    fu = u1[0::2][ls]
    idx = np.where(fu > 1.5, 1, np.where(fu < -1.0, 2 + np.clip((-fu - 2.0).astype(int), 0, len(ns["CAB"]) - 1), 0))
    me.materials.clear()
    for mat in [m_paint, m_glass] + m_cabs:
        me.materials.append(mat)
    me.polygons.foreach_set("material_index", idx)


for o in list(bpy.data.objects):
    if o.type == "MESH":
        if o.name.endswith("_Glass"):
            o.data.materials.clear()
            o.data.materials.append(m_glass)
        else:
            paint(o)


for part_fbx, png in extra.get("parts", []):
    mat = ns["make_cycles_mat"]("part_" + os.path.basename(png), img=bpy.data.images.load(os.path.abspath(png)), roughness=0.45)
    for o in load_fbx(part_fbx):
        o.data.materials.append(mat)

block_p = os.path.join(tmp_dir, "geometry_block.txt")
if not os.path.isfile(block_p):
    block_p = os.path.join(ns["MEDIA"], "scripts", "vehicles", f"{name}.txt")
ns["add_wheels_from_block"](block_p, name, float(cfg["WHEEL_LIFT"]))
shoot()
