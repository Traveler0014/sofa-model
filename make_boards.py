"""Generate factory shop drawing for the wooden shelf boards.

Run: python3 make_boards.py
Output: out/board_shop_drawing.svg
"""
import os
import spec as SP

HERE = os.path.dirname(os.path.abspath(__file__))
SH = SP.SHELF

L = SP.BOARD_LEN * 1000
D = SP.BOARD_DEPTH * 1000
T = SP.BOARD_T * 1000
ER = SP.EDGE_RADIUS * 1000
NW = SP.NOTCH_W * 1000
ND = SP.NOTCH_DEPTH * 1000
NR = SH["notch_corner_r"] * 1000
NOTCH_X = [x * 1000 for x in SP.NOTCH_X]
LEVELS = [z * 1000 for z in SH["board_top_z"]]
QTY = len(LEVELS)
FRONT_MARGIN = SP.NOTCH_FRONT_MARGIN * 1000
PILOT_D = SP.FIXING["pilot_diameter"] * 1000
PILOT_DEPTH = SP.FIXING["pilot_depth"] * 1000
SCREW_Y = SP.FIXING["y_from_rear"] * 1000

W, H = 1800, 1200
parts = []
FONT = "'Noto Sans CJK SC','Source Han Sans SC','Microsoft YaHei',sans-serif"
WOOD = "#b9895a"
WOOD_DARK = "#6d4728"
STEEL = "#202428"
BLUE = "#1b4f8a"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def line(x1, y1, x2, y2, stroke="#222", w=1.2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{stroke}" stroke-width="{w}"{d}/>')


def rect(x, y, w, h, fill="none", stroke="#222", sw=1.2, rx=0, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def path(d, fill="none", stroke="#222", sw=1.2, dash=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{ds}/>')


def text(x, y, s, size=16, anchor="middle", color="#111", weight="400"):
    parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
                 f'text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{esc(s)}</text>')


def hdim(x1, x2, y, label, color=BLUE, off=-8):
    line(x1, y, x2, y, color, 1.0)
    for x in (x1, x2):
        line(x, y - 6, x, y + 6, color, 1.0)
    text((x1 + x2) / 2, y + off, label, 15, color=color, weight="600")


def vdim(y1, y2, x, label, color=BLUE, off=8):
    line(x, y1, x, y2, color, 1.0)
    for y in (y1, y2):
        line(x - 6, y, x + 6, y, color, 1.0)
    text(x + off, (y1 + y2) / 2 + 5, label, 15, anchor="start", color=color, weight="600")


def notch_path(x, y, w, d, r):
    # Open at the rear (y); only the two front corners are rounded.
    return (f"M {x:.1f},{y:.1f} L {x+w:.1f},{y:.1f} "
            f"L {x+w:.1f},{y+d-r:.1f} Q {x+w:.1f},{y+d:.1f} {x+w-r:.1f},{y+d:.1f} "
            f"L {x+r:.1f},{y+d:.1f} Q {x:.1f},{y+d:.1f} {x:.1f},{y+d-r:.1f} Z")


def board_plan(x, y, scale):
    w, d = L * scale, D * scale
    text(x + w / 2, y - 42, f"A · U 型开口层板（全部 {QTY} 块同件）", 22, weight="700")
    text(x + w / 2, y - 14, f"数量 {QTY} · {L:.0f} × {D:.0f} × {T:.0f}mm", 16, color="#555")
    rect(x, y, w, d, fill=WOOD, stroke=WOOD_DARK, sw=2)
    text(x + 12, y + 24, "后边（贴墙，缺口朝此边开口）", 13, anchor="start", color="#fff", weight="600")
    text(x + w - 12, y + d - 12, "前边", 13, anchor="end", color="#fff", weight="600")
    for sx in NOTCH_X:
        nx = x + (sx - NW / 2) * scale
        path(notch_path(nx, y, NW * scale, ND * scale, NR * scale), fill="#fff", stroke=STEEL, sw=1.4)
        # Pilot hole shown hidden on the bottom face.
        px = x + sx * scale
        py = y + SCREW_Y * scale
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{PILOT_D*scale/2:.1f}" fill="none" stroke="#fff" stroke-width="1.2" stroke-dasharray="3 2"/>')
    hdim(x, x + w, y + d + 40, f"{L:.0f}")
    vdim(y, y + d, x - 42, f"{D:.0f}")


parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(80, 62, "沙发背后展示架 · 层板加工图", 30, anchor="start", weight="700")
text(80, 96, f"单位：mm · 实木拼板（松木/杉木）· 板厚 {T:.0f}mm · 外棱 R{ER:.0f} · U 型缺口朝后", 17, anchor="start", color="#555")

scale = 0.72
x0, y0 = 150, 230
board_plan(x0, y0, scale)

# Chain dimensions to notch centres
chain_y = y0 - 70
points = [0] + NOTCH_X + [L]
prev = x0
for a, b in zip(points[:-1], points[1:]):
    cur = x0 + b * scale
    hdim(prev, cur, chain_y, f"{b - a:.0f}")
    prev = cur

# Notch detail callout
sx = NOTCH_X[len(NOTCH_X) // 2]
cx = x0 + sx * scale
cy = y0 + ND * scale / 2
line(cx, cy, cx + 120, y0 + D * scale + 92, STEEL, 1.2)
text(cx + 128, y0 + D * scale + 98,
     f"U 型缺口 {NW:.0f}×{ND:.0f}，前内角 R{NR:.0f}；板底导孔 Ø{PILOT_D:.0f}×{PILOT_DEPTH:.0f}",
     15, anchor="start", color=STEEL, weight="600")

# Notch detail panel
text(150, 590, "B · U 型缺口局部放大", 22, anchor="start", weight="700")
dx, dy, ds = 170, 650, 3.0
rect(dx, dy, 420, D * ds, fill=WOOD, stroke=WOOD_DARK, sw=2)
nx = dx + 120
path(notch_path(nx, dy, NW * ds, ND * ds, NR * ds), fill="#fff", stroke=STEEL, sw=2)
text(dx + 12, dy + 24, "后边", 13, anchor="start", color="#fff", weight="600")
hdim(dx, nx, dy - 28, "开口朝后")
hdim(nx, nx + NW * ds, dy + D * ds + 35, f"{NW:.0f}")
vdim(dy, dy + ND * ds, nx + NW * ds + 35, f"缺深 {ND:.0f}")
text(dx + 470, dy + 70, f"前内角 R{NR:.0f}", 16, anchor="start", color=STEEL, weight="600")
text(dx + 470, dy + 105, f"缺口前壁余 {FRONT_MARGIN:.0f}", 16, anchor="start", color=STEEL)
text(dx + 470, dy + 140, f"导孔 Ø{PILOT_D:.0f}×{PILOT_DEPTH:.0f}", 16, anchor="start", color=STEEL)
text(dx + 470, dy + 175, f"导孔中心距后边 {SCREW_Y:.0f}", 16, anchor="start", color=STEEL)

# Side section / thickness and levels
text(150, 900, "C · 板厚与安装标高", 22, anchor="start", weight="700")
base_x, base_y = 160, 1130
sx = 0.16
for i, z in enumerate(LEVELS):
    yy = base_y - z * sx
    rect(base_x, yy - T * sx, L * sx, T * sx, fill=WOOD, stroke=WOOD_DARK, sw=1.5)
    text(base_x + L * sx + 18, yy + 4, f"{z:.0f}", 15, anchor="start", color=WOOD_DARK, weight="600")
line(base_x, base_y, base_x + L * sx, base_y, "#888", 1.0)
vdim(base_y - LEVELS[-1] * sx, base_y, base_x - 35, f"{LEVELS[-1]:.0f}")
text(base_x + L * sx / 2, base_y + 30, f"板厚 {T:.0f}mm；全部 {QTY} 块同件", 16, color="#555")

# Notes block
nx, ny = 1050, 850
text(nx, ny, "加工与安装说明", 22, anchor="start", weight="700")
notch_x_text = " / ".join(f"{x:.0f}" for x in NOTCH_X)
notes = [
    f"1. 实木拼板，松木/杉木，{L:.0f}×{D:.0f}×{T:.0f}mm，表面砂光。",
    f"2. U 型缺口 {NW:.0f}×{ND:.0f}，朝后边开口，前内角 R{NR:.0f}。",
    f"3. 缺口中心 x：{notch_x_text}mm，从板左边量起。",
    f"4. 所有外棱 R{ER:.0f}；缺口去毛刺，避免磕碰。",
    f"5. 板底预钻 Ø{PILOT_D:.0f} 导孔，深 {PILOT_DEPTH:.0f}，位置同缺口中心。",
    "6. 每块板每个托臂 1 颗 M4 木螺钉，从托臂下方往上拧。",
    "7. 先装托→板从前方水平套入→靠墙落正→拧螺钉固定。",
    "8. 螺钉长度按实物托臂厚+15mm 锚固，约 M4×20~25。",
]
for i, note in enumerate(notes):
    text(nx, ny + 34 + i * 28, note, 15, anchor="start", color="#333")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       + "\n".join(parts) + "\n</svg>\n")
out = os.path.join(HERE, "out", "board_shop_drawing.svg")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w").write(svg)
print("wrote", out, len(svg), "bytes")
