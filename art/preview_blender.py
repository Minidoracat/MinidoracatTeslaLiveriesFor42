"""在 Blender 裡把烘好的貼圖套到主 MOD 的車身，拍四個 3/4 角度（只給人看）。

blender -b --factory-startup --python art/preview_blender.py -- <car> <skin.png> <out_dir>
工作目錄要是主 repo（借用它 temp/livery-packs/render_all_previews.py 的場景、材質、車輪函式）。
"""
import os
import runpy
import sys

import bpy
import numpy as np
from mathutils import Vector

car, skin, out_dir = sys.argv[sys.argv.index("--") + 1:][:3]
ns = runpy.run_path(os.path.join("temp", "livery-packs", "render_all_previews.py"))
cfg = runpy.run_path(os.path.join(ns["CARS_DIR"], f"{car}.py"))["CAR"]
tmp_dir = os.path.join(ns["REPO"], "temp", cfg["TMP"])
name = cfg["NAME"]
bpy.ops.wm.open_mainfile(filepath=os.path.join(tmp_dir, "skf_whole.blend"))
ob = bpy.data.objects[name]

m_paint = ns["make_cycles_mat"]("paint", img=bpy.data.images.load(os.path.abspath(skin)), roughness=0.3,
                                metallic=0.15 if car == "cybertruck" else 0.05)
m_glass = ns["make_cycles_mat"]("glass", base_color=(0.04, 0.07, 0.10), roughness=0.06, alpha=0.62)
m_cabs = [ns["make_cycles_mat"](f"cab_{i}", base_color=tuple((c / 255.0) ** 2.2 for c in rgb), roughness=0.65)
          for i, rgb in enumerate(ns["CAB"])]
me = ob.data
if "UV0" in me.uv_layers:
    me.uv_layers.active = me.uv_layers["UV0"]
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

block_p = os.path.join(tmp_dir, "geometry_block.txt")
if not os.path.isfile(block_p):
    block_p = os.path.join(ns["MEDIA"], "scripts", "vehicles", f"{name}.txt")
ns["add_wheels_from_block"](block_p, name, float(cfg["WHEEL_LIFT"]))
ns["setup_studio_scene"](w=960, h=600)
bpy.context.scene.cycles.samples = 16

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam


def frame(direction, padding=0.06):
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


os.makedirs(out_dir, exist_ok=True)
for tag, d in [("a", (-0.78, 0.68, 0.44)), ("b", (0.78, 0.68, 0.44)), ("c", (0.78, -0.68, 0.44)), ("d", (-0.78, -0.68, 0.44))]:
    frame(d)
    bpy.context.scene.render.filepath = os.path.join(os.path.abspath(out_dir), f"pv_{tag}.png")
    bpy.ops.render.render(write_still=True)
print("PREVIEW DONE", car)
