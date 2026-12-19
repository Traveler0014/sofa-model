// 沙发背后展示架 · 层板参数化模型（由 make_scad.py 生成）
// 单位：mm。修改 params.json 后运行 make_scad.py 重新生成。
// 当前为 3 块同件 U 型开口层板，板底带 M4 螺钉导孔。

$fn = 64;

board_length    = 2100;
board_depth     = 220;
board_thickness = 25;
edge_radius     = 3;

notch_width     = 32;
notch_depth     = 66;
notch_corner_r  = 3;
notch_centers_x = [100, 750, 1350, 2000];

pilot_diameter  = 3;
pilot_depth     = 15;
screw_y         = 120;

part = "board"; // board / assembly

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

module board() {
    difference() {
        rounded_box(board_length, board_depth, board_thickness, edge_radius);
        // Rear-open U notch: rear rounded corners fall outside the board.
        for (x = notch_centers_x) {
            translate([x - notch_width/2, -notch_corner_r, -1])
                linear_extrude(board_thickness + 2)
                    rounded_rect_2d(notch_width, notch_depth + notch_corner_r, notch_corner_r);
        }
        // Bottom pilot holes for bracket screws.
        for (x = notch_centers_x) {
            translate([x, screw_y, -1])
                cylinder(h = pilot_depth + 1, d = pilot_diameter);
        }
    }
}

if (part == "board") {
    board();
} else if (part == "assembly") {
    translate([0, 0,   0]) board();
    translate([0, 0, -40]) board();
    translate([0, 0, -80]) board();
}
