"""畫原圖、用主 MOD 的 bake.js 烘貼圖、選擇性拍 Blender 預覽或寫進外觀包。

uv run --with pillow --with numpy art/build.py Cybertruck_UrbanCamo [--preview] [--mod]
產物在 temp/art/<key>/：views/*.png（五張原圖）、overlay.jpg（原圖疊線稿）、skin.png（烘好的貼圖）、pv_*.png（預覽）。
--mod 才寫進 MOD/ 樹（車輛腳本、Liveries.lua、貼圖），平常只烘到 temp/。
"""
import argparse
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import MAIN_REPO, PACKS, overlay, save_views  # noqa: E402
from designs import LIVERIES  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = REPO / "MOD/MinidoracatTeslaLiveriesFor42/Contents/mods/MinidoracatTeslaLiveriesFor42"
MOD_ID = "MinidoracatTeslaLiveriesFor42"
BLENDER = "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"


def bake(key, spec, out_dir, to_mod):
    views = spec["draw"](spec["car"])
    vdir = save_views(views, out_dir / "views")
    overlay(spec["car"], views).save(out_dir / "overlay.jpg", quality=85)
    cmd = ["bun", "scripts/livery/bake.js", "--car", spec["car"], "--pack", str(PACKS / spec["car"]),
           "--base", spec["base"], "--finish", spec["finish"], "--blend", spec["blend"]]
    for v in views:
        cmd += [f"--{v}", str(vdir / f"{v}.png")]
    if to_mod:
        cmd += ["--mod", str(MOD_DIR), "--mod-id", MOD_ID, "--id", spec["id"], "--name", spec["name"]]
        for key in ("lightbar", "pushbar", "taxi_sign"):  # 主 MOD 0.17.0 起的共用配件；範本行的順序由 bake.js 決定
            if spec.get(key):                             # lightbar 可寫 "red"／"blue"（燈罩兩側同色），True 是紅藍
                cmd += ["--" + key.replace("_", "-")] + ([spec[key]] if isinstance(spec[key], str) else [])
        for p in spec.get("parts", []):                     # 外觀包自帶零件：<車>_<名> → <MOD>_<名>_<車>/part/TeslaLivery<名>
            car, name = p.split("_", 1)
            cmd += ["--part", f"{MOD_ID}_{name}_{car}/part/TeslaLivery{name}"]
    else:
        cmd += ["--out", str(out_dir / "skin.png")]
    r = subprocess.run(cmd, cwd=MAIN_REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout.strip())
    if r.returncode:
        sys.exit(f"bake.js 失敗（{key}）：{r.stderr.strip()}")


def preview(spec, out_dir):
    import json
    from PIL import Image
    # 遊戲預設把車輛貼圖縮到 512（Core.java:3072-3087，maxVehicleTextureSize 預設 2）：預覽用 512 才看得出字在遊戲裡糊不糊
    Image.open(out_dir / "skin.png").resize((512, 512), Image.BOX).save(out_dir / "skin512.png")
    # 零件：主 MOD 的推桿、外觀包自帶的（spec["parts"] 列 models_X/vehicles 底下的短名）；stow：要收起來拍的車門（S3 軟頂）
    main_media = MAIN_REPO / "MOD/MinidoracatTeslaFor42/Contents/mods/MinidoracatTeslaFor42/42/media"
    vehicle = json.loads((PACKS / spec["car"] / "meta.json").read_text(encoding="utf-8"))["vehicle"]
    parts = [[str(main_media / f"models_X/vehicles/{vehicle}_PushBar.fbx"),
              str(main_media / "textures/Vehicles/MinidoracatTesla_Armor.png")]] if spec.get("pushbar") else []
    for p in spec.get("parts", []):        # 零件的第二個 model（M6 門型架 _Rack）也拍：預覽照沒裝車斗架的樣子
        for s in ("", "_Rack"):
            f = MOD_DIR / f"42/media/models_X/vehicles/{MOD_ID}_{p}{s}.fbx"
            if s == "" or f.is_file():
                parts.append([str(f), str(MOD_DIR / f"42/media/textures/Vehicles/{MOD_ID}_Parts.png")])
    (out_dir / "extra.json").write_text(json.dumps({"parts": parts, "stow": spec.get("stow", [])}), encoding="utf-8")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(REPO / "art/preview_blender.py"), "--",
                        spec["car"], str(out_dir / "skin512.png"), str(out_dir), str(out_dir / "extra.json")],
                       cwd=MAIN_REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "PREVIEW DONE" not in r.stdout:
        sys.exit(f"Blender 預覽失敗：{r.stdout[-2000:]}{r.stderr[-2000:]}")
    tiles = [Image.open(out_dir / f"pv_{t}.png").convert("RGB") for t in "abcd"]
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * 2, h * 2))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 2) * w, (i // 2) * h))
    sheet.save(out_dir / "preview.jpg", quality=88)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="+", help="LIVERIES 的鍵（例 Cybertruck_UrbanCamo）；all＝全部")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--mod", action="store_true")
    a = ap.parse_args()
    keys = list(LIVERIES) if a.keys == ["all"] else a.keys
    for key in keys:
        spec = LIVERIES[key]
        out_dir = REPO / "temp/art" / key
        out_dir.mkdir(parents=True, exist_ok=True)
        bake(key, spec, out_dir, False)
        if a.preview:
            preview(spec, out_dir)
        if a.mod:
            bake(key, spec, out_dir, True)
        print("OK", key, out_dir)


if __name__ == "__main__":
    main()
