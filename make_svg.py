"""Generate a dimensioned 2-D drawing (SVG) of the sofa + sofa-back shelf.

Panels:  A = side section (墙 / 架 / 沙发 三明治),  B = front elevation,
         C = plan view.   Run: python3 make_svg.py
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "params.json")))
WALL_GAP = P["wall"]["gap"]
S, SH = P["sofa"], P["shelf"]

y_rear = WALL_GAP + SH["depth"]
y_front = y_rear + S["D"]
seat_rear_y = y_front - S["seat_depth"]
z_seat = S["seat_h"]
z_total = S["total_h"]
cush_t = S["cushion_t"]
lean = math.atan((seat_rear_y - cush_t - y_rear) / S["back_h"])
top_front_y = seat_rear_y - S["back_h"] * math.tan(lean)
x_out, x_in = S["W"] / 2, S["inner_len"] / 2
LH, LS, LI = S["leg_h"], S["leg_size"], S["leg_inset"]
TV = P["tv_box"]
INSTALLED = set(SH.get("storage_levels", [0, 1, 2, 3]))
FOOT_END = 0.03 + SH["foot_len"]
COLLIDE = LH < SH["foot_h"] + 0.004

FONT = "'Noto Sans CJK SC','Source Han Sans SC','Microsoft YaHei',sans-serif"
parts = []          # svg fragments
defs = []

def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def line(x1, y1, x2, y2, stroke="#222", w=1.2, dash=None, op=1):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{stroke}" stroke-width="{w}" opacity="{op}"{d}/>')

def rect(x, y, w, h, fill="none", stroke="#222", sw=1.2, op=1, rx=0, dash=None, extra=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d} {extra}/>')

def poly(pts, fill="none", stroke="#222", sw=1.2, op=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    parts.append(f'<polygon points="{p}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" '
                 f'stroke-width="{sw}"{d}/>')

def path(d, fill="none", stroke="#222", sw=1.2, op=1, dash=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<path d="{d}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" '
                 f'stroke-width="{sw}"{ds}/>')

def text(x, y, s, size=15, anchor="middle", color="#111", weight="400", rot=None):
    t = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ""
    parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
                 f'text-anchor="{anchor}" fill="{color}" font-weight="{weight}"{t}>{esc(s)}</text>')

def tick(x, y, ang=45, r=4):
    a = math.radians(ang)
    line(x - r * math.cos(a), y - r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), "#555", 1.0)

def hdim(x1, x2, y, label, size=14, off=-6, color="#1b4f8a"):
    """horizontal dimension line at pixel y between pixel x1..x2"""
    line(x1, y, x2, y, color, 1.0)
    for x in (x1, x2):
        line(x, y - 5, x, y + 5, color, 1.0)
    text((x1 + x2) / 2, y + off, label, size, color=color, weight="600")

def vdim(y1, y2, x, label, size=14, off=6, anchor="start", color="#1b4f8a"):
    line(x, y1, x, y2, color, 1.0)
    for y in (y1, y2):
        line(x - 5, y, x + 5, y, color, 1.0)
    text(x + off, (y1 + y2) / 2 + size * 0.35, label, size, anchor=anchor, color=color, weight="600")

def mm(v):
    return f"{v*1000:.0f}"

# ======================================================================= panel A
def panel_A(ox, oy, s):
    """side section. ox = wall face px, oy = floor line px. y -> right, z -> up."""
    X = lambda y: ox + y * s
    Y = lambda z: oy - z * s

    text(ox + 0.62 * s, oy - 1.66 * s, "A · 侧剖（墙 / 架 / 沙发 三明治）", 17, weight="700", color="#111")

    # wall + floor
    rect(X(-0.055), Y(1.62), 0.055 * s, 1.62 * s, fill="#d8d8d4", stroke="#9a9a94", sw=1.0)
    text(X(-0.085), Y(0.75), "墙", 15, rot=-90, color="#555")
    rect(X(0), Y(0), 1.30 * s, 12, fill="#b9ab95", stroke="#8c806c", sw=1.0)
    text(X(0.62), oy + 26, "地面", 12, color="#666")

    # ---- sofa
    fab, fabe = "#cfc8bb", "#8a8172"
    base_pts = [(X(y_rear), Y(LH)), (X(y_front), Y(LH)), (X(y_front), Y(S["base_h"])),
                (X(seat_rear_y), Y(S["base_h"])), (X(seat_rear_y), Y(z_seat)), (X(y_rear), Y(z_seat))]
    poly(base_pts, fill=fab, stroke=fabe, sw=1.2)
    for ly in (y_rear + LI, y_front - LI - LS):
        rect(X(ly), Y(LH), LS * s, LH * s, fill=fab, stroke=fabe, sw=1.2, rx=3)
    text(X(y_rear + LI + LS + 0.02), Y(LH / 2) + 4, f"腿高 {mm(LH)}（假设）", 11, anchor="start", color="#7a7266")
    # seat cushion
    rect(X(seat_rear_y) + 1, Y(z_seat), (y_front - seat_rear_y) * s - 2, (z_seat - S["base_h"]) * s - 1,
         fill="#dbd4c7", stroke=fabe, sw=1.2, rx=0.04 * s)
    # back frame wedge
    poly([(X(y_rear), Y(z_seat)), (X(seat_rear_y - cush_t), Y(z_seat)), (X(y_rear), Y(z_total))],
         fill="#c2bbad", stroke=fabe, sw=1.0)
    # leaning back cushion
    poly([(X(seat_rear_y), Y(z_seat)), (X(seat_rear_y - cush_t), Y(z_seat)),
          (X(y_rear), Y(z_total)), (X(top_front_y), Y(z_total))],
         fill="#ddd6c9", stroke="#6f6759", sw=1.4, op=0.95)
    cx, cy = X(seat_rear_y - cush_t / 2 - 0.03), Y(z_seat + 0.16)
    line(cx, cy, X(0.82), Y(0.655), "#6f6759", 1.0)
    text(X(0.84), Y(0.67), "活动靠背枕（软，可拆）", 12, anchor="start", color="#4a4339")

    # ---- shelf (metal + boards)
    wood, steel = "#3d2a19", "#1c1c1f"
    # TV carton stored standing behind the sofa (behind the boards zone)
    tb_y0, tb_y1 = TV["y_inset"], TV["y_inset"] + TV["t"]
    tb_z0, tb_z1 = SH["foot_h"] + 0.02, SH["foot_h"] + 0.02 + TV["h"]
    rect(X(0.03), Y(tb_z0), (tb_y1 - 0.03) * s, 0.02 * s, fill=wood, stroke=wood, sw=1)   # 垫板
    rect(X(tb_y0), Y(tb_z1), (tb_y1 - tb_y0) * s, (tb_z1 - tb_z0) * s,
         fill="#c9ae82", stroke="#8a6d3f", sw=1.3, op=0.85, dash="6 4")
    text(X((tb_y0 + tb_y1) / 2), Y((tb_z0 + tb_z1) / 2), f"电视箱 {mm(TV['w'])}×{mm(TV['t'])}×{mm(TV['h'])}（竖放）",
         12, color="#5d4520", rot=-90, weight="600")

    # foot: 250mm forward, passes UNDER the sofa base (sofa stands on legs)
    foot_x0 = 0.03
    fl_y = FOOT_END
    rect(X(foot_x0), Y(SH["foot_h"]), (fl_y - foot_x0) * s, SH["foot_h"] * s, fill=steel, stroke=steel, sw=1)
    if COLLIDE:
        rect(X(y_rear), Y(SH["foot_h"]), (fl_y - y_rear) * s, SH["foot_h"] * s,
             fill="#d0342c", stroke="#d0342c", sw=1)
    # upright
    rect(X(0.02), Y(SH["upright_h"]), 0.03 * s, (SH["upright_h"] - SH["foot_h"]) * s, fill=steel, stroke=steel, sw=1)
    # boards + brackets
    for zi, zt in enumerate(SH["board_top_z"]):
        if zi in INSTALLED:
            rect(X(WALL_GAP), Y(zt), SH["depth"] * s, SH["board_t"] * s, fill=wood, stroke=wood, sw=1)
            z_arm = zt - SH["board_t"]
            rect(X(0.05), Y(z_arm), SH["bracket_len"] * s, SH["bracket_th"] * s, fill=steel, stroke=steel, sw=1)
            rect(X(0.05), Y(z_arm), 0.004 * s, SH["bracket_plate_h"] * s, fill=steel, stroke=steel, sw=1)
            text(X(0.30), Y(zt) + 5, f"层板顶面 {mm(zt)}", 12, anchor="start", color="#6b4a2a")
        else:
            rect(X(WALL_GAP), Y(zt), SH["depth"] * s, SH["board_t"] * s, fill="none",
                 stroke="#b08a5f", sw=1.2, dash="6 4")
            text(X(0.30), Y(zt) + 5, f"层板顶面 {mm(zt)}（放箱子时不装）", 12, anchor="start", color="#a0805c")

    # ---- annotations (mm)
    # wall gap
    # board depth / total depth
    hdim(X(WALL_GAP), X(y_rear), Y(1.42), f"板深 {mm(SH['depth'])}", 13)
    hdim(X(0), X(y_rear), Y(1.52), f"架占深 {mm(y_rear)}（含 {mm(WALL_GAP)} 墙缝）", 13)
    # shelf height
    vdim(Y(0), Y(SH["upright_h"]), X(1.18), f"立柱 {mm(SH['upright_h'])}", 13, off=8)
    # visible zone above the sofa back
    vdim(Y(z_total), Y(SH["board_top_z"][-1]), X(1.27), f"露出 {mm(SH['board_top_z'][-1]-z_total)}", 12, off=8)
    # sofa heights
    vdim(Y(0), Y(z_seat), X(-0.10), f"坐高 {mm(z_seat)}", 12, off=-8, anchor="end")
    vdim(Y(0), Y(S["arm_h"]), X(-0.21), f"扶手 {mm(S['arm_h'])}", 12, off=-8, anchor="end")
    vdim(Y(0), Y(z_total), X(-0.32), f"靠背顶 {mm(z_total)}", 12, off=-8, anchor="end")
    # depths on floor
    hdim(X(seat_rear_y), X(y_front), oy + 42, f"坐深 {mm(S['seat_depth'])}")
    hdim(X(y_rear), X(y_front), oy + 72, f"沙发外深 {mm(S['D'])}")
    hdim(X(0), X(y_front), oy + 102, f"总占深 {mm(y_front)}")
    # lean angle
    text(X(0.74), Y(z_seat + 0.03), f"靠背倾角≈{math.degrees(lean):.1f}°（由尺寸反推）", 11, anchor="start", color="#7a4a1e")
    # foot callout
    ax, ay = X((y_rear + fl_y) / 2), Y(SH["foot_h"] / 2)
    if COLLIDE:
        line(ax, ay, X(0.58), Y(0.33), "#d0342c", 1.1)
        text(X(0.60), Y(0.35), f"底脚伸到 {mm(fl_y)} > 沙发前沿 {mm(y_rear)} → 撞底座", 12,
             anchor="start", color="#d0342c", weight="600")
    else:
        line(ax, ay, X(0.58), Y(0.33), "#1b6b3a", 1.1)
        text(X(0.60), Y(0.35), f"底脚伸到 {mm(fl_y)} → 从沙发底下穿过（腿高 {mm(LH)} 够）", 12,
             anchor="start", color="#1b6b3a", weight="600")
        text(X(0.60), Y(0.28), f"需确认：沙发后腿位置 > {mm(fl_y)}、腿高 ≥ {mm(SH['foot_h']+0.01)}", 11,
             anchor="start", color="#1b6b3a")
    # usable depth in front of the uprights
    yy = Y(0.97)
    line(X(0.05), yy, X(y_rear), yy, "#1b4f8a", 1.0)
    for x_ in (X(0.05), X(y_rear)):
        line(x_, yy - 5, x_, yy + 5, "#1b4f8a", 1.0)
    text(X(0.27), yy - 6, f"立柱前净深 {mm(y_rear-0.05)}（箱厚 {mm(TV['t'])}）", 12, anchor="start", color="#1b4f8a", weight="600")
    # box top vs 1.07 board
    text(X(0.42), Y(tb_z1) - 14, f"箱顶 {mm(tb_z1)} < 靠背 {mm(z_total)} → 正好藏住", 11, anchor="start", color="#5d4520")

# ======================================================================= panel B
def panel_B(ox, oy, s):
    """front elevation (viewer in front of sofa). x -> right, z -> up."""
    X = lambda x: ox + x * s
    Y = lambda z: oy - z * s
    text(ox, oy - 1.72 * s, "B · 正立面（站在沙发前看）", 17, weight="700", color="#111")

    # wall shadow backdrop
    rect(X(-1.20), Y(1.50), 2.40 * s, 1.50 * s, fill="#f1f1ee", stroke="none", sw=0)
    line(X(-1.20), Y(0), X(1.20), Y(0), "#8c806c", 3)

    # shelf (behind sofa)
    for zi, zt in enumerate(SH["board_top_z"]):
        if zi in INSTALLED:
            rect(X(-SH["board_len"] / 2), Y(zt), SH["board_len"] * s, SH["board_t"] * s,
                 fill="#3d2a19", stroke="#3d2a19", sw=1)
        else:
            rect(X(-SH["board_len"] / 2), Y(zt), SH["board_len"] * s, SH["board_t"] * s,
                 fill="none", stroke="#b08a5f", sw=1.1, dash="8 5")
    for c in SH["upright_centers_x"]:
        rect(X(c - SH["upright_w"] / 2), Y(SH["upright_h"]), SH["upright_w"] * s,
             (SH["upright_h"] - SH["foot_h"]) * s, fill="#1c1c1f", stroke="#1c1c1f", sw=1)

    # sofa silhouette (translucent so hidden shelf shows through faintly)
    rect(X(-x_out), Y(z_total), S["W"] * s, z_total * s, fill="#ffffff", stroke="none", sw=0, op=0.62)
    # armrests
    for sx in (-1, 1):
        ax0 = sx * x_out if sx < 0 else x_in
        rect(X(ax0), Y(S["arm_h"]), S["arm_w"] * s, S["arm_h"] * s, fill="#cfc8bb", stroke="#8a8172", sw=1.1, op=0.55, rx=6)
    # back cushions (2)
    for cx0, cx1 in ((-x_in, -0.01), (0.01, x_in)):
        rect(X(cx0), Y(z_total), (cx1 - cx0) * s, (z_total - z_seat) * s, fill="#ddd6c9", stroke="#8a8172", sw=1.1, op=0.55, rx=8)
    # seat
    rect(X(-x_in), Y(z_seat), S["inner_len"] * s, (z_seat - S["base_h"]) * s, fill="#dbd4c7", stroke="#8a8172", sw=1.1, op=0.55, rx=8)
    rect(X(-x_in), Y(S["base_h"]), S["inner_len"] * s, S["base_h"] * s, fill="#cfc8bb", stroke="#8a8172", sw=1.1, op=0.55)
    # legs (front pair) + TV carton (dashed)
    for lx in (-(x_out - LI - LS), x_out - LI - LS):
        rect(X(lx), Y(LH), LS * s, LH * s, fill="#cfc8bb", stroke="#8a8172", sw=1.1, op=0.8, rx=2)
    rect(X(-TV["w"] / 2), Y(SH["foot_h"] + 0.02 + TV["h"]), TV["w"] * s, TV["h"] * s,
         fill="none", stroke="#a17b3c", sw=1.3, dash="7 5")
    text(X(0), Y(SH["foot_h"] + 0.02 + TV["h"] / 2), f"电视箱 {mm(TV['w'])}×{mm(TV['h'])}（竖放，虚拟）", 13,
         color="#8a6a30", weight="600")

    # visible zone marker band
    rect(X(-SH["board_len"] / 2), Y(SH["board_top_z"][-1]), SH["board_len"] * s,
         (SH["board_top_z"][-1] - z_total) * s, fill="none", stroke="#2f8f4e", sw=1.3, dash="6 4")
    text(X(0), Y((z_total + SH["board_top_z"][-1]) / 2) + 5, f"露出 {mm(SH['board_top_z'][-1]-z_total)} → 2 层展示",
         13, color="#2f8f4e", weight="600")

    # dims
    hdim(X(-x_out), X(x_out), Y(z_total) - 18, f"沙发外长 {mm(S['W'])}")
    hdim(X(-SH["board_len"] / 2), X(SH["board_len"] / 2), Y(SH["board_top_z"][-1]) - 22,
         f"架宽 {mm(SH['board_len'])}")
    hdim(X(-x_in), X(x_in), oy + 44, f"内长 {mm(S['inner_len'])}")
    hdim(X(-x_out), X(-x_in), oy + 44, f"{mm(S['arm_w'])}", 11)
    hdim(X(x_in), X(x_out), oy + 44, f"{mm(S['arm_w'])}", 11)
    for c in SH["upright_centers_x"]:
        text(X(c), oy + 68, f"{c*1000:.0f}", 11, color="#555")
    text(X(-0.98), oy + 68, "立柱x:", 11, anchor="start", color="#555")

    vdim(Y(0), Y(z_total), X(x_out) + 26, f"{mm(z_total)}", 12, anchor="start")
    vdim(Y(0), Y(SH["board_top_z"][-1]), X(x_out) + 66, f"{mm(SH['board_top_z'][-1])}", 12, anchor="start")
    for zi, zt in enumerate(SH["board_top_z"]):
        line(X(-SH["board_len"] / 2) - 14, Y(zt), X(-SH["board_len"] / 2) - 4, Y(zt), "#6b4a2a", 1)
        text(X(-SH["board_len"] / 2) - 18, Y(zt) + 4, f"{mm(zt)}", 11, anchor="end", color="#6b4a2a")
    # clear gap
    z_gap = SH["board_top_z"][2] - SH["board_top_z"][1]
    vdim(Y(SH["board_top_z"][1]), Y(SH["board_top_z"][2]), X(-0.66), f"层距 {mm(z_gap)}", 12, anchor="start")

# ======================================================================= panel C
def panel_C(ox, oy, s):
    """plan view. wall line at top (oy). x -> right, y -> down (into room)."""
    X = lambda x: ox + x * s
    Y = lambda y: oy + y * s
    text(ox, oy - 0.26 * s, "C · 平面（俯视）", 17, weight="700", color="#111")
    # wall + floor
    rect(X(-1.20), oy - 0.055 * s, 2.40 * s, 0.055 * s, fill="#d8d8d4", stroke="#9a9a94", sw=1.0)
    text(X(0), oy - 0.09 * s, "墙", 13, color="#555")

    # original sofa position (dashed, no fill) + leader
    rect(X(-x_out), Y(0), S["W"] * s, S["D"] * s, fill="none", stroke="#c0504d", sw=1.2, dash="7 5")
    line(X(x_out - 0.10), Y(S["D"]), X(x_out + 0.10), Y(S["D"] + 0.06), "#c0504d", 1.0)
    text(X(x_out + 0.12), Y(S["D"] + 0.045), f"原位置：贴墙（前移 {mm(y_rear)}）", 12, anchor="start", color="#c0504d")

    # base feet bars (from y=30 to FOOT_END, pass under the sofa)
    for c in SH["upright_centers_x"]:
        rect(X(c - 0.03), Y(0.03), 0.06 * s, (FOOT_END - 0.03) * s, fill="#1c1c1f", stroke="none", sw=0, op=0.75)
    # shelf footprint
    rect(X(-SH["board_len"] / 2), Y(WALL_GAP), SH["board_len"] * s, SH["depth"] * s,
         fill="#3d2a19", stroke="#3d2a19", sw=1, op=0.85)
    for c in SH["upright_centers_x"]:
        rect(X(c - 0.025), Y(0.02), 0.05 * s, 0.03 * s, fill="#111", stroke="none", sw=0)
    text(X(0), Y(WALL_GAP + SH["depth"] / 2) + 5, f"展示架 {mm(SH['board_len'])}×{mm(SH['depth'])}", 13, color="#fff", weight="600")

    # sofa at new position
    rect(X(-x_out), Y(y_rear), S["W"] * s, S["D"] * s, fill="#cfc8bb", stroke="#8a8172", sw=1.4, op=0.38)
    text(X(0), Y(y_rear + 0.42), f"沙发 {mm(S['W'])}×{mm(S['D'])}", 14, color="#4a4339", weight="600")
    for sx in (-1, 1):
        ax0 = -x_out if sx < 0 else x_in
        rect(X(ax0), Y(y_rear), S["arm_w"] * s, S["D"] * s, fill="#b9b2a4", stroke="#8a8172", sw=1.0, op=0.8)
    # TV carton footprint + sofa legs
    rect(X(-TV["w"] / 2), Y(TV["y_inset"]), TV["w"] * s, TV["t"] * s,
         fill="#c9ae82", stroke="#8a6d3f", sw=1.2, op=0.9, dash="6 4")
    text(X(0), Y(TV["y_inset"] + TV["t"] / 2) + 5, f"电视箱 {mm(TV['w'])}×{mm(TV['t'])}", 12,
         color="#4a3a1c", weight="600")
    for lx in (-(x_out - LI - LS), x_out - LI - LS):
        for ly in (y_rear + LI, y_front - LI - LS):
            rect(X(lx), Y(ly), LS * s, LS * s, fill="#6f6759", stroke="none", sw=0)
    # forward shift arrow
    line(X(x_out + 0.06), Y(0), X(x_out + 0.06), Y(y_rear), "#1b4f8a", 1.6)
    line(X(x_out + 0.06), Y(y_rear), X(x_out + 0.03), Y(y_rear) - 8, "#1b4f8a", 1.6)
    line(X(x_out + 0.06), Y(y_rear), X(x_out + 0.09), Y(y_rear) - 8, "#1b4f8a", 1.6)
    text(X(x_out + 0.085), Y(y_rear / 2), f"沙发前移 {mm(y_rear)}", 13, anchor="start", color="#1b4f8a", weight="600")

    hdim(X(0), X(y_rear), Y(y_front) + 46, f"架占 {mm(y_rear)}")
    hdim(X(y_rear), X(y_front), Y(y_front) + 78, f"沙发 {mm(S['D'])}")
    hdim(X(0), X(y_front), Y(y_front) + 110, f"总占深 {mm(y_front)}")
    hdim(X(-x_out), X(x_out), Y(0) - 30, f"沙发长 {mm(S['W'])}")
    hdim(X(-SH["board_len"] / 2), X(SH["board_len"] / 2), Y(0) - 62, f"架宽 {mm(SH['board_len'])}")
    text(X(0), Y(y_front) + 150,
         f"注：底脚伸到 {mm(FOOT_END)}（虚线/黑条），沙发底座离地 {mm(LH)} → 从沙发底下穿过；需避开沙发后腿（腿位 {mm(y_rear+LI)}~）",
         12, color="#1b6b3a")

# ======================================================================= assemble
W, H = 2220, 1720
parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
panel_A(340, 1340, 560)
panel_B(1640, 760, 400)
panel_C(1640, 1070, 360)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       + "\n".join(parts) + "\n</svg>\n")
out = os.path.join(HERE, "out", "drawing.svg")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w").write(svg)
print("wrote", out, len(svg), "bytes")
