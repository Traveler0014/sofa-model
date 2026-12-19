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
SW = SP.SLOT_W * 1000
SD = SP.SLOT_D * 1000
SCY = SP.SLOT_CENTER_Y * 1000
SR = SH["slot_corner_r"] * 1000
SLOT_X = [x * 1000 for x in SP.SLOT_X]
LEVELS = [z * 1000 for z in SH["board_top_z"]]
QTY = len(LEVELS)
REAR_MARGIN = SP.SLOT_REAR_MARGIN * 1000
BRACKET_END = SP.BRACKET_END_Y * 1000
FRONT_MARGIN = SP.BOARD_FRONT_MARGIN * 1000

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


def board_plan(x, y, scale):
    w, d = L * scale, D * scale
    text(x + w / 2, y - 42, f"A · 开槽层板（全部 {QTY} 块同件）", 22, weight="700")
    text(x + w / 2, y - 14, f"数量 {QTY} · {L:.0f} × {D:.0f} × {T:.0f}mm", 16, color="#555")
    rect(x, y, w, d, fill=WOOD, stroke=WOOD_DARK, sw=2)
    text(x + 12, y + 24, "后边（贴墙）", 13, anchor="start", color="#fff", weight="600")
    text(x + w - 12, y + d - 12, "前边", 13, anchor="end", color="#fff", weight="600")
    for sx in SLOT_X:
        rx = x + (sx - SW / 2) * scale
        ry = y + (SCY - SD / 2) * scale
        rect(rx, ry, SW * scale, SD * scale, fill="#fff", stroke=STEEL, sw=1.4, rx=SR * scale)
    hdim(x, x + w, y + d + 40, f"{L:.0f}")
    vdim(y, y + d, x - 42, f"{D:.0f}")


parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(80, 62, "沙发背后展示架 · 层板加工图", 30, anchor="start", weight="700")
text(80, 96, f"单位：mm · 实木拼板（松木/杉木）· 板厚 {T:.0f}mm · 外棱 R{ER:.0f} · 槽口贯通", 17, anchor="start", color="#555")

scale = 0.72
x0, y0 = 150, 230
board_plan(x0, y0, scale)

# Chain dimensions to slot centres
chain_y = y0 - 70
points = [0] + SLOT_X + [L]
prev = x0
for a, b in zip(points[:-1], points[1:]):
    cur = x0 + b * scale
    hdim(prev, cur, chain_y, f"{b - a:.0f}")
    prev = cur

# Slot detail callout
sx = SLOT_X[len(SLOT_X) // 2]
cx = x0 + sx * scale
cy = y0 + SCY * scale
line(cx, cy, cx + 120, y0 + D * scale + 92, STEEL, 1.2)
text(cx + 128, y0 + D * scale + 98,
     f"槽口 {SW:.0f} × {SD:.0f} 通槽 R{SR:.0f}；槽中心距后边 {SCY:.0f}",
     15, anchor="start", color=STEEL, weight="600")

# Slot detail panel
text(150, 590, "B · 槽口与后余量局部放大", 22, anchor="start", weight="700")
dx, dy, ds = 170, 650, 3.0
rect(dx, dy, 420, D * ds, fill=WOOD, stroke=WOOD_DARK, sw=2)
slot_x = dx + 120
slot_y = dy + (SCY - SD / 2) * ds
rect(slot_x, slot_y, SW * ds, SD * ds, fill="#fff", stroke=STEEL, sw=2, rx=SR * ds)
text(dx + 12, dy + 24, "后边", 13, anchor="start", color="#fff", weight="600")
hdim(dx, slot_x, dy - 28, f"后余量 {REAR_MARGIN:.1f}")
hdim(slot_x, slot_x + SW * ds, dy + D * ds + 35, f"{SW:.0f}")
vdim(slot_y, slot_y + SD * ds, slot_x + SW * ds + 35, f"{SD:.0f}")
text(dx + 470, dy + 70, f"槽心距后边 {SCY:.0f}", 16, anchor="start", color=STEEL, weight="600")
text(dx + 470, dy + 105, f"托臂端距后边 {BRACKET_END:.0f}", 16, anchor="start", color=STEEL)
text(dx + 470, dy + 140, f"板前余量 {FRONT_MARGIN:.0f}", 16, anchor="start", color=STEEL)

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
slot_x_text = " / ".join(f"{x:.0f}" for x in SLOT_X)
notes = [
    f"1. 木材：实木拼板，松木/杉木，厚度 {T:.0f}mm；表面砂光。",
    f"2. 槽口 {SW:.0f}×{SD:.0f}mm，贯通，内角 R{SR:.0f}。",
    f"3. 槽中心 x：{slot_x_text}mm，从板左边量起。",
    f"4. 所有外棱 R{ER:.0f}；槽口去毛刺，避免磕碰伤人。",
    "5. 公差：总长/总宽 ±1mm；槽位 ±0.5mm。",
    f"6. 全部 {QTY} 块板同件；顶层板也开槽，套住立柱上端。",
    "7. 安装时先找平立柱→装托→从柱顶套板→逐层落到托臂。",
]
for i, note in enumerate(notes):
    text(nx, ny + 38 + i * 30, note, 16, anchor="start", color="#333")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       + "\n".join(parts) + "\n</svg>\n")
out = os.path.join(HERE, "out", "board_shop_drawing.svg")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w").write(svg)
print("wrote", out, len(svg), "bytes")
