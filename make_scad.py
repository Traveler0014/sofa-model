"""Generate the editable OpenSCAD board model from params.json via spec.py."""
import os
import spec as SP

HERE = os.path.dirname(os.path.abspath(__file__))
SH = SP.SHELF


def f(v):
    return f"{v * 1000:.3f}".rstrip("0").rstrip(".")


notch_x = ", ".join(f(x) for x in SP.NOTCH_X)
qty = len(SH["board_top_z"])
text = f'''// 沙发背后展示架 · 层板参数化模型（由 make_scad.py 生成）
// 单位：mm。修改 params.json 后运行 make_scad.py 重新生成。
// 当前为 {qty} 块同件 U 型开口层板，板底带 M4 螺钉导孔。

$fn = 64;

board_length    = {f(SP.BOARD_LEN)};
board_depth     = {f(SP.BOARD_DEPTH)};
board_thickness = {f(SP.BOARD_T)};
edge_radius     = {f(SP.EDGE_RADIUS)};

notch_width     = {f(SP.NOTCH_W)};
notch_depth     = {f(SP.NOTCH_DEPTH)};
notch_corner_r  = {f(SH["notch_corner_r"])};
notch_centers_x = [{notch_x}];

pilot_diameter  = {f(SP.FIXING["pilot_diameter"])};
pilot_depth     = {f(SP.FIXING["pilot_depth"])};
screw_y         = {f(SP.FIXING["y_from_rear"])};

part = "board"; // board / assembly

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

module board() {{
    difference() {{
        rounded_box(board_length, board_depth, board_thickness, edge_radius);
        // Rear-open U notch: rear rounded corners fall outside the board.
        for (x = notch_centers_x) {{
            translate([x - notch_width/2, -notch_corner_r, -1])
                linear_extrude(board_thickness + 2)
                    rounded_rect_2d(notch_width, notch_depth + notch_corner_r, notch_corner_r);
        }}
        // Bottom pilot holes for bracket screws.
        for (x = notch_centers_x) {{
            translate([x, screw_y, -1])
                cylinder(h = pilot_depth + 1, d = pilot_diameter);
        }}
    }}
}}

if (part == "board") {{
    board();
}} else if (part == "assembly") {{
    translate([0, 0,   0]) board();
    translate([0, 0, -40]) board();
    translate([0, 0, -80]) board();
}}
'''
out = os.path.join(HERE, "shelf_boards.scad")
open(out, "w").write(text)
print("wrote", out, len(text), "bytes")
