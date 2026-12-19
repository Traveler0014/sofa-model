"""Build annotated SVGs from Blender-rendered PNGs and shared projections.

No model geometry is drawn here. Shapes come from PNG renders; this script only
adds dimensions/leaders using spec.py values and views.py projections.
"""
import base64
import math
import os
import spec as SP
import views as VW

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FONT = "'Noto Sans CJK SC','Source Han Sans SC','Microsoft YaHei',sans-serif"
BLUE = "#1b4f8a"
GREEN = "#2f7d4a"
DARK = "#111"


def data_uri(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def text(parts, x, y, s, size=16, anchor="middle", color=DARK, weight="400"):
    parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
                 f'text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{s}</text>')


def line(parts, x1, y1, x2, y2, color=BLUE, w=1.2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{color}" stroke-width="{w}"{d}/>')


def mapper(view_name, placement):
    x0, y0, scale = placement

    def m(point):
        u, v, _ = VW.project(view_name, point)
        return x0 + u * scale, y0 + v * scale
    return m


def hdim(parts, p1, p2, label, offset=-10, color=BLUE):
    x1, y1 = p1
    x2, y2 = p2
    y = min(y1, y2) + offset
    line(parts, x1, y, x2, y, color, 1.1)
    for x in (x1, x2):
        line(parts, x, y - 6, x, y + 6, color, 1.1)
    text(parts, (x1 + x2) / 2, y - 8, label, 15, color=color, weight="600")


def vdim(parts, p1, p2, label, offset=12, color=BLUE):
    x1, y1 = p1
    x2, y2 = p2
    x = max(x1, x2) + offset
    line(parts, x, y1, x, y2, color, 1.1)
    for y in (y1, y2):
        line(parts, x - 6, y, x + 6, y, color, 1.1)
    text(parts, x + 8, (y1 + y2) / 2 + 5, label, 15, anchor="start", color=color, weight="600")


def leader(parts, p, label, dx=40, dy=-30, color=DARK):
    x, y = p
    line(parts, x, y, x + dx, y + dy, color, 1.1)
    text(parts, x + dx + 6, y + dy, label, 14, anchor="start", color=color, weight="600")


def image(parts, name, x, y, w, h):
    parts.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{data_uri(os.path.join(OUT, name))}"/>')


def render_image(parts, view_name, png_name, placement):
    x, y, scale = placement
    rw, rh = VW.VIEWS[view_name]["res"]
    image(parts, png_name, x, y, rw * scale, rh * scale)


def mm(v):
    return f"{v*1000:.0f}"


def projection_self_check():
    checks = [
        ("board", (-SP.BOARD_LEN/2, 0, 0), (SP.BOARD_LEN/2, 0, 0), SP.BOARD_LEN),
        ("front", (-SP.BOARD_LEN/2, 0, 0), (SP.BOARD_LEN/2, 0, 0), SP.BOARD_LEN),
        ("side", (0, 0, 0), (0, 0, SP.UPRIGHT_TOP_Z), SP.UPRIGHT_TOP_Z),
        ("notch", (-SP.NOTCH_W/2, 0, 0), (SP.NOTCH_W/2, 0, 0), SP.NOTCH_W),
    ]
    for view, a, b, distance in checks:
        u1, v1, ppm = VW.project(view, a)
        u2, v2, _ = VW.project(view, b)
        px = math.hypot(u2 - u1, v2 - v1)
        assert abs(px - distance * ppm) < 1e-6, (view, px, distance * ppm)
    print("projection self-check passed:", [(v, round(VW.px_per_m(v), 3)) for v in VW.VIEWS])


projection_self_check()


# ============================================================ assembly drawing
W, H = 2000, 1400
p = [f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
text(p, 50, 58, "沙发背后展示架 · 模型渲染三视图", 30, anchor="start", weight="700")
text(p, 50, 92, "形状来自 Blender 模型渲染；标注来自 spec.py + views.py 同一投影", 17, anchor="start", color="#555")

# A side
side_pos = (30, 135, 0.43)
render_image(p, "side", "section.png", side_pos)
text(p, 70, 120, "A · 侧剖（沿 −X）", 20, anchor="start", weight="700")
ms = mapper("side", side_pos)
hdim(p, ms((0, SP.WALL_GAP, 1.45)), ms((0, SP.Y_REAR, 1.45)), f"板深 {mm(SP.BOARD_DEPTH)}")
hdim(p, ms((0, 0, 1.52)), ms((0, SP.Y_REAR, 1.52)), f"架占深 {mm(SP.Y_REAR)}")
hdim(p, ms((0, 0, -0.02)), ms((0, SP.Y_FRONT, -0.02)), f"总占深 {mm(SP.Y_FRONT)}", offset=55)
vdim(p, ms((0, 0, 0)), ms((0, 0, SP.UPRIGHT_TOP_Z)), f"立柱总高 {mm(SP.UPRIGHT_TOP_Z)}", offset=22)
vdim(p, ms((0, 0, 0)), ms((0, 0, SP.Z_TOTAL)), f"靠背顶 {mm(SP.Z_TOTAL)}", offset=-58)
if SP.FOOT_Y1 > SP.Y_REAR:
    leader(p, ms((0, SP.FOOT_Y1, SP.SHELF["foot_h"])),
           f"固定脚端 {mm(SP.FOOT_Y1)}，伸入沙发下 {mm(SP.FOOT_Y1-SP.Y_REAR)}", dx=70, dy=15, color=GREEN)
else:
    leader(p, ms((0, SP.FOOT_Y1, SP.SHELF["foot_h"])),
           f"脚端 {mm(SP.FOOT_Y1)} < 沙发后平面 {mm(SP.Y_REAR)}", dx=70, dy=40, color=GREEN)
leader(p, ms((0, SP.Y_FRONT, SP.BASE_SKIRT_Z)),
       f"裙边离地 {mm(SP.BASE_SKIRT_Z)}", dx=80, dy=-15, color=GREEN)

# B front
front_pos = (720, 135, 0.60)
render_image(p, "front", "front_ghost.png", front_pos)
text(p, 750, 120, "B · 正立面（沿 −Y，沙发半透明）", 20, anchor="start", weight="700")
mf = mapper("front", front_pos)
hdim(p, mf((-SP.BOARD_LEN/2, 0, 1.45)), mf((SP.BOARD_LEN/2, 0, 1.45)), f"架宽 {mm(SP.BOARD_LEN)}")
hdim(p, mf((-SP.X_OUT, 0, 0.95)), mf((SP.X_OUT, 0, 0.95)), f"沙发外长 {mm(SP.SOFA['W'])}", offset=30)
for c in SP.CENTERS:
    u, v, _ = VW.project("front", (c, 0, 0))
    text(p, front_pos[0] + u * front_pos[2], front_pos[1] + v * front_pos[2] + 22,
         f"{c*1000:.0f}", 13, color="#555")
for z in SP.SHELF["board_top_z"]:
    u, v, _ = VW.project("front", (-SP.BOARD_LEN/2, 0, z))
    text(p, front_pos[0] + u * front_pos[2] - 12, front_pos[1] + v * front_pos[2] + 5,
         f"{z*1000:.0f}", 13, anchor="end", color="#6b4a2a")
vdim(p, mf((SP.X_OUT, 0, SP.Z_TOTAL)), mf((SP.X_OUT, 0, SP.UPRIGHT_TOP_Z)),
    f"露出 {mm(SP.UPRIGHT_TOP_Z-SP.Z_TOTAL)}", offset=55, color=GREEN)

# C top
top_pos = (720, 880, 0.46)
render_image(p, "top", "top_ghost.png", top_pos)
text(p, 750, 865, "C · 平面（俯视）", 20, anchor="start", weight="700")
mt = mapper("top", top_pos)
hdim(p, mt((-SP.BOARD_LEN/2, SP.WALL_GAP, 0)), mt((SP.BOARD_LEN/2, SP.WALL_GAP, 0)),
    f"架宽 {mm(SP.BOARD_LEN)}", offset=-18)
vdim(p, mt((SP.BOARD_LEN/2, SP.WALL_GAP, 0)), mt((SP.BOARD_LEN/2, SP.Y_REAR, 0)),
    f"架深 {mm(SP.BOARD_DEPTH)}", offset=28)
hdim(p, mt((0, 0, 0)), mt((0, SP.Y_FRONT, 0)), f"总占深 {mm(SP.Y_FRONT)}", offset=28)
leader(p, mt((SP.CENTERS[-1], SP.FOOT_Y1, 0)), f"脚端 {mm(SP.FOOT_Y1)}", dx=55, dy=28, color=GREEN)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       + "\n".join(p) + "\n</svg>\n")
open(os.path.join(OUT, "drawing.svg"), "w").write(svg)
print("wrote", os.path.join(OUT, "drawing.svg"), len(svg), "bytes")


# ============================================================ board shop drawing
W, H = 2000, 1050
p = [f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
text(p, 50, 58, "沙发背后展示架 · 层板模型加工图", 30, anchor="start", weight="700")
text(p, 50, 92, f"实木拼板 · {mm(SP.BOARD_LEN)}×{mm(SP.BOARD_DEPTH)}×{mm(SP.BOARD_T)}mm · 全部 {len(SP.SHELF['board_top_z'])} 块同件",
     17, anchor="start", color="#555")

# D board plan
board_pos = (40, 155, 0.95)
render_image(p, "board", "board_plan.png", board_pos)
text(p, 60, 135, "D · 层板平面（模型俯视）", 20, anchor="start", weight="700")
mb = mapper("board", board_pos)
hdim(p, mb((-SP.BOARD_LEN/2, SP.BOARD_Y0, 0)), mb((SP.BOARD_LEN/2, SP.BOARD_Y0, 0)),
    f"{mm(SP.BOARD_LEN)}", offset=28)
vdim(p, mb((SP.BOARD_LEN/2, SP.BOARD_Y0, 0)), mb((SP.BOARD_LEN/2, SP.BOARD_Y1, 0)),
    f"{mm(SP.BOARD_DEPTH)}", offset=28)
points = [0] + SP.NOTCH_X + [SP.BOARD_LEN]
prev = mb((-SP.BOARD_LEN/2, SP.BOARD_Y0, 0))
for a, b in zip(points[:-1], points[1:]):
    cur = mb((-SP.BOARD_LEN/2 + b, SP.BOARD_Y0, 0))
    hdim(p, prev, cur, f"{(b-a)*1000:.0f}", offset=-18)
    prev = cur
leader(p, mb((SP.NOTCH_X[1] - SP.BOARD_LEN/2, SP.SCREW_Y, 0)),
       f"板底导孔 Ø{SP.FIXING['pilot_diameter']*1000:.0f}×{SP.FIXING['pilot_depth']*1000:.0f}",
       dx=60, dy=55)

# E notch detail
notch_pos = (40, 670, 0.75)
render_image(p, "notch", "notch_detail.png", notch_pos)
text(p, 60, 650, "E · U 型缺口局部（模型俯视）", 20, anchor="start", weight="700")
mn = mapper("notch", notch_pos)
nx = SP.NOTCH_X[1] - SP.BOARD_LEN/2
x0, x1 = nx - SP.NOTCH_W/2, nx + SP.NOTCH_W/2
y0, y1 = SP.BOARD_Y0, SP.BOARD_Y0 + SP.NOTCH_DEPTH
hdim(p, mn((x0, y0, 0)), mn((x1, y0, 0)), f"宽 {mm(SP.NOTCH_W)}", offset=-22)
vdim(p, mn((x1, y0, 0)), mn((x1, y1, 0)), f"缺深 {mm(SP.NOTCH_DEPTH)}", offset=35)
leader(p, mn((x1 - SP.SHELF["notch_corner_r"], y1 - SP.SHELF["notch_corner_r"], 0)),
       f"前内角 R{SP.SHELF['notch_corner_r']*1000:.0f}", dx=70, dy=-35)
leader(p, mn((nx, y0, 0)), "后边开口", dx=-110, dy=-35, color=GREEN)

# Notes
nx0, ny0 = 820, 690
text(p, nx0, ny0, "加工与安装说明", 22, anchor="start", weight="700")
notes = [
    f"1. 木材：实木拼板，松木/杉木，表面砂光。",
    f"2. U 型缺口 {mm(SP.NOTCH_W)}×{mm(SP.NOTCH_DEPTH)}，朝后开口，前内角 R{SP.SHELF['notch_corner_r']*1000:.0f}。",
    f"3. 缺口中心 x：" + " / ".join(f"{x*1000:.0f}" for x in SP.NOTCH_X) + "mm。",
    f"4. 所有外棱 R{SP.EDGE_RADIUS*1000:.0f}；缺口去毛刺。",
    f"5. 板底预钻 Ø{SP.FIXING['pilot_diameter']*1000:.0f} 导孔，深 {SP.FIXING['pilot_depth']*1000:.0f}。",
    f"6. 每板 {len(SP.CENTERS)} 托、{len(SP.CENTERS)} 颗 M4 木螺钉，从托臂下往上拧。",
    "7. 先装托→板从前方水平套入→靠墙落正→拧螺钉。",
    "8. 螺钉长度按实物托臂厚+15mm，约 M4×20~25。",
]
for i, note in enumerate(notes):
    text(p, nx0, ny0 + 38 + i * 30, note, 16, anchor="start", color="#333")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       + "\n".join(p) + "\n</svg>\n")
open(os.path.join(OUT, "board_shop_drawing.svg"), "w").write(svg)
print("wrote", os.path.join(OUT, "board_shop_drawing.svg"), len(svg), "bytes")
