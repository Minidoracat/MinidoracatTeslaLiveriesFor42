# -*- coding: utf-8 -*-
"""外觀包專屬的靜態檢查：scripts/verify_mod.py 第 19 項會呼叫；單獨跑 `python scripts/verify_local.py`。

每台外觀車照引擎的讀法展開（主 repo scripts/vehicle_parts.py --extra），和它的原車比：零件一樣（id、順序、每個欄位），
後面依序接共用配件（警示燈、推桿、計程車頂燈），再接本包自帶的 TeslaLivery* 零件；座位、區域、輪子、物理、掛點一樣。
範本用主 repo 工作樹的（要有外觀包自帶零件的版本）；主 repo 不在就 SKIP。
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(os.path.dirname(REPO), "MinidoracatTeslaFor42")
TOOL = os.path.join(MAIN, "scripts", "vehicle_parts.py")
VEH = os.path.join(REPO, "MOD", "MinidoracatTeslaLiveriesFor42", "Contents", "mods", "MinidoracatTeslaLiveriesFor42", "42",
                   "media", "scripts", "vehicles")
TITLE = "外觀車展開後＝原車零件＋共用配件＋自帶零件（主 repo vehicle_parts.py --extra）"

if not os.path.isfile(TOOL):
    print(f"  SKIP  {TITLE}：找不到 {TOOL}")
    sys.exit(0)
# --against HEAD：主 repo 自己的工作樹對 HEAD 的差異不是本包的事，只看 extra 那幾行
p = subprocess.run([sys.executable, TOOL, "--against", "HEAD", "--extra", VEH], cwd=MAIN, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
lines = [l for l in (p.stdout + p.stderr).splitlines() if l.startswith("  extra")]
cars = [l for l in lines if l.startswith("  extra ") and not l.startswith("  extra: ")]
bad = [l for l in lines if "DIFFERENT" in l or ", DIFF " in l or "not found" in l] + ([] if cars else ["沒有展開出任何一台車"])
for l in lines:
    print("    " + l.strip())
if p.returncode and not bad and not cars:
    bad.append((p.stdout + p.stderr).strip().splitlines()[-1:] or [f"結束碼 {p.returncode}"])
print(f"  {'FAIL' if bad else 'PASS'}  {TITLE}：{len(cars)} 台" + (f"，{len(bad)} 台不符" if bad else ""))
sys.exit(1 if bad else 0)
