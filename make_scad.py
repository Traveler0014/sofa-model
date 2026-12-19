"""Generate the editable OpenSCAD board model from params.json via spec.py."""
import os
import spec as SP

HERE = os.path.dirname(os.path.abspath(__file__))
SH = SP.SHELF


def f(v):
    return f"{v * 1000:.3f}".rstrip("0").rstrip(".")


slot_x = ", ".join(f(x) for x in SP.SLOT_X)
qty = len(SH["board_top_z"])
text = f'''// 沙发背后展示架 · 层板参数化模型（由 make_scad.py 生成）
// 单位：mm。修改 params.json 后运行 make_scad.py 重新生成。
// 当前为 {qty} 块同件开槽层板。

$fn = 64;

board_length    = {f(SP.BOARD_LEN)};
board_depth     = {f(SP.BOARD_DEPTH)};
board_thickness = {f(SP.BOARD_T)};
edge_radius     = {f(SP.EDGE_RADIUS)};

slot_width      = {f(SP.SLOT_W)};
slot_depth      = {f(SP.SLOT_D)};
slot_corner_r   = {f(SH["slot_corner_r"])};
slot_center_y   = {f(SP.SLOT_CENTER_Y)};
slot_centers_x  = [{slot_x}];

part = "slotted"; // slotted / assembly

module rounded_box(L, D, T, R) {{
    translate([R, R, R])
        minkowski() {{
            cube([L - 2*R, D - 2*R, T - 2*R]);
            sphere(R);
        }};
}}

module rounded_rect_2d(w, d, r) {{
    offset(r)
        square([w - 2*r, d - 2*r]);
}}

module slotted_board() {{
    difference() {{
        rounded_box(board_length, board_depth, board_thickness, edge_radius);
        for (x = slot_centers_x) {{
            translate([x - slot_width/2, slot_center_y - slot_depth/2, -1])
                linear_extrude(board_thickness + 2)
                    rounded_rect_2d(slot_width, slot_depth, slot_corner_r);
        }}
    }}
}}

if (part == "slotted") {{
    slotted_board();
}} else if (part == "assembly") {{
    translate([0, 0,   0]) slotted_board();
    translate([0, 0, -40]) slotted_board();
    translate([0, 0, -80]) slotted_board();
}}
'''
out = os.path.join(HERE, "shelf_boards.scad")
open(out, "w").write(text)
print("wrote", out, len(text), "bytes")
