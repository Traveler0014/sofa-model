// 沙发背后展示架 · 层板参数化模型（由 make_scad.py 生成）
// 单位：mm。修改 params.json 后运行 make_scad.py 重新生成。
// 当前为 3 块同件开槽层板。

$fn = 64;

board_length    = 2100;
board_depth     = 220;
board_thickness = 25;
edge_radius     = 3;

slot_width      = 32;
slot_depth      = 52;
slot_corner_r   = 3;
slot_center_y   = 40;
slot_centers_x  = [200, 1050, 1900];

part = "slotted"; // slotted / assembly

module rounded_box(L, D, T, R) {
    translate([R, R, R])
        minkowski() {
            cube([L - 2*R, D - 2*R, T - 2*R]);
            sphere(R);
        };
}

module rounded_rect_2d(w, d, r) {
    offset(r)
        square([w - 2*r, d - 2*r]);
}

module slotted_board() {
    difference() {
        rounded_box(board_length, board_depth, board_thickness, edge_radius);
        for (x = slot_centers_x) {
            translate([x - slot_width/2, slot_center_y - slot_depth/2, -1])
                linear_extrude(board_thickness + 2)
                    rounded_rect_2d(slot_width, slot_depth, slot_corner_r);
        }
    }
}

if (part == "slotted") {
    slotted_board();
} else if (part == "assembly") {
    translate([0, 0,   0]) slotted_board();
    translate([0, 0, -40]) slotted_board();
    translate([0, 0, -80]) slotted_board();
}
