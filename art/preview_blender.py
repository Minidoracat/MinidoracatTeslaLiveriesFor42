"""在 Blender 裡把烘好的貼圖套到主 MOD 的車身，拍四個 3/4 角度（只給人看）。

blender -b --factory-startup --python art/preview_blender.py -- <car> <skin.png> <out_dir> [extra.json]
工作目錄要是主 repo（借用它 temp/livery-packs/render_all_previews.py 的場景、材質、車輪函式）。
extra.json：{"parts": [[fbx, 調色盤 png], ...], "stow": ["SoftTop"]}。parts 是車身座標的零件（model offset 0），
stow 列的車門照它開門片段的第一格擺（軟頂收起）；有 stow 就改開分件的 skf_doors.blend。
semi_trailer 沒有 skf 整車檔：車身與雙胎用主 repo scripts/blender/semi_trailer/build.py 的 body()、wheel() 建。
"""
import json
import math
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


if car == "semi_trailer":
    trailer()
    shoot()
    sys.exit(0)
cfg = runpy.run_path(os.path.join(ns["CARS_DIR"], f"{car}.py"))["CAR"]
tmp_dir = os.path.join(ns["REPO"], "temp", cfg["TMP"])
name = cfg["NAME"]
stow = extra.get("stow", [])
bpy.ops.wm.open_mainfile(filepath=os.path.join(tmp_dir, "skf_whole.blend"))
if stow:
    # 整車檔的 UV0 才是最終排版（分件檔的車身是排版前的），收起來的門從分件檔借：先挖掉整車上它關著時的面，
    # 再把分件的那扇門擺到開門片段第一格。一個骨架同時只放一段動作：一次只收一扇
    import bmesh
    from mathutils.bvhtree import BVHTree
    if len(stow) > 1:
        sys.exit("stow 一次只收一扇")
    part = stow[0]
    with bpy.data.libraries.load(os.path.join(tmp_dir, "skf_doors.blend")) as (src, dst):
        dst.objects = ["VehicleSkeleton", part]
        dst.actions = [part + "_closing"]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    arm = bpy.data.objects["VehicleSkeleton"]
    arm.matrix_world = Matrix.Rotation(math.pi / 2, 4, "X")   # armor.Car 同一套：骨架轉到車身座標
    (arm.animation_data or arm.animation_data_create()).action = None
    bpy.context.view_layer.update()
    door = bpy.data.objects[part]
    e = door.evaluated_get(bpy.context.evaluated_depsgraph_get())
    dm = e.to_mesh()
    tree = BVHTree.FromPolygons([door.matrix_world @ v.co for v in dm.vertices], [p.vertices[:] for p in dm.polygons])
    e.to_mesh_clear()
    body = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    cut = [f for f in bm.faces if tree.find_nearest(body.matrix_world @ f.calc_center_median(), 0.004)[0] is not None]
    bmesh.ops.delete(bm, geom=cut, context="FACES")
    bm.to_mesh(body.data)
    bm.free()
    print("STOW", part, "cut", len(cut), "of door", len(door.data.polygons))
    arm.animation_data.action = bpy.data.actions[part + "_closing"]
    bpy.context.scene.frame_set(int(arm.animation_data.action.frame_range[0]))

m_paint = ns["make_cycles_mat"]("paint", img=bpy.data.images.load(os.path.abspath(skin)), roughness=0.3,
                                metallic=0.15 if car == "cybertruck" else 0.05)
m_glass = ns["make_cycles_mat"]("glass", base_color=(0.04, 0.07, 0.10), roughness=0.06, alpha=0.62)
m_cabs = [ns["make_cycles_mat"](f"cab_{i}", base_color=tuple((c / 255.0) ** 2.2 for c in rgb), roughness=0.65)
          for i, rgb in enumerate(ns["CAB"])]


def paint(o):
    """UV1 的 u 分區：> 1.5 玻璃、< -1 車內色格，其餘烘好的貼圖"""
    me = o.data
    if "UV0" in me.uv_layers:               # 分件檔的車身預設拿 UV1 算圖：兩個都要指到 UV0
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


def load_part(fbx, png):
    """pzveh.export_fbx 寫的靜態 FBX（Blender (x, y, z) 寫成 (x, z, -y)）讀回車身座標，第一層 UV 貼調色盤"""
    from io_scene_fbx import parse_fbx
    kids = lambda e, n: [c for c in e.elems if c.id == n.encode()]   # noqa: E731
    mat = ns["make_cycles_mat"]("part_" + os.path.basename(png), img=bpy.data.images.load(os.path.abspath(png)), roughness=0.45)
    for g in kids(kids(parse_fbx.parse(fbx)[0], "Objects")[0], "Geometry"):
        V = np.array(kids(g, "Vertices")[0].props[0]).reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]
        pvi = np.array(kids(g, "PolygonVertexIndex")[0].props[0])
        T = np.where(pvi < 0, -pvi - 1, pvi).reshape(-1, 3)
        uv = kids(g, "LayerElementUV")[0]
        uvs = np.array(kids(uv, "UV")[0].props[0]).reshape(-1, 2)[np.array(kids(uv, "UVIndex")[0].props[0])]
        me = bpy.data.meshes.new(os.path.basename(fbx))
        me.from_pydata(V.tolist(), [], T.tolist())
        me.uv_layers.new(name="UV0").data.foreach_set("uv", uvs.ravel())
        me.materials.append(mat)
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)


for fbx, png in extra.get("parts", []):
    load_part(fbx, png)

block_p = os.path.join(tmp_dir, "geometry_block.txt")
if not os.path.isfile(block_p):
    block_p = os.path.join(ns["MEDIA"], "scripts", "vehicles", f"{name}.txt")
ns["add_wheels_from_block"](block_p, name, float(cfg["WHEEL_LIFT"]))
shoot()
