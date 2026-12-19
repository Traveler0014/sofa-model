"""Rebuild every deliverable from params.json.

Run: python3 build_all.py
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
import spec as SP

HERE = Path(SP.HERE)
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
PY = sys.executable


def run(args, **kwargs):
    print("+", " ".join(str(a) for a in args))
    subprocess.run([str(a) for a in args], check=True, **kwargs)


# Remove obsolete TV-storage outputs from earlier design iterations.
for name in (
    "model_storage.glb", "iso_storage.png", "iso_storage_side.png",
    "front_storage_ghost.png", "section_storage.png", "board_top.stl",
):
    p = OUT / name
    if p.exists():
        p.unlink()

run([PY, HERE / "make_scad.py"])
run([PY, HERE / "make_svg.py"])
run([PY, HERE / "make_boards.py"])
blender = shutil.which("blender")
if not blender:
    raise SystemExit("blender not found in PATH")
run([blender, "-b", "--python", HERE / "build_blender.py"])

chromium = shutil.which("chromium")
if not chromium:
    raise SystemExit("chromium not found in PATH")


def svg_to_pdf(svg_name, pdf_name):
    svg_uri = (OUT / svg_name).resolve().as_uri()
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A3 landscape; margin: 8mm; }}
html, body {{ margin: 0; padding: 0; }}
img {{ display:block; width:404mm; height:281mm; object-fit:contain; margin:0 auto; }}
</style></head><body><img src="{svg_uri}"></body></html>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(html)
        html_path = f.name
    try:
        run([chromium, "--headless", "--no-sandbox", "--disable-gpu",
             "--allow-file-access-from-files", "--no-pdf-header-footer",
             f"--print-to-pdf={OUT / pdf_name}", html_path])
    finally:
        os.unlink(html_path)


svg_to_pdf("drawing.svg", "drawing.pdf")
svg_to_pdf("board_shop_drawing.svg", "board_shop_drawing.pdf")

slot_x = " / ".join(f"{x*1000:.0f}" for x in SP.SLOT_X)
readme = f"""沙发背后展示架 · 层板加工文件

单位：mm

板件：
- board_slotted.stl：全部 {len(SP.SHELF['board_top_z'])} 块同件，{SP.BOARD_LEN*1000:.0f}×{SP.BOARD_DEPTH*1000:.0f}×{SP.BOARD_T*1000:.0f}mm。
- 槽口 {SP.SLOT_W*1000:.1f}×{SP.SLOT_D*1000:.1f}mm 通槽，内角 R{SP.SHELF['slot_corner_r']*1000:.0f}。
- 槽中心 x：{slot_x}mm，从板左边量起。
- 槽中心距板后边：{SP.SLOT_CENTER_Y*1000:.1f}mm。
- 所有外棱 R{SP.EDGE_RADIUS*1000:.0f}；总长/总宽 ±1mm；槽位 ±0.5mm。

参数化源文件：
- shelf_boards.scad：OpenSCAD 参数化模型，由 params.json 自动生成。
- 修改 params.json 后运行 python3 build_all.py 可重出全部交付物。

其他：
- board_shop_drawing.pdf：A3 横向加工图。
- drawing.pdf：整架三视图。
- params.json：完整参数，供追溯。

注意：STL 已按毫米导出；坐标原点在板左下角（后边为 y=0）。
"""
(OUT / "factory_readme.txt").write_text(readme)

package = OUT / "shelf_boards_factory_package.zip"
files = [
    HERE / "shelf_boards.scad", HERE / "params.json",
    OUT / "board_slotted.stl", OUT / "shelf_boards_assembly.stl",
    OUT / "board_shop_drawing.pdf", OUT / "board_shop_drawing.svg",
    OUT / "factory_readme.txt",
]
with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, arcname=p.name)

run([PY, HERE / "validate.py"])
print("BUILD COMPLETE")
