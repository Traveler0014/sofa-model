"""Engineering and manufacturing checks for the sofa-back shelf."""
import math
import os
import struct
import sys
import zipfile
import spec as SP

errors = []
warnings = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def warn(cond, msg):
    if not cond:
        warnings.append(msg)


# Schema / units
check(SP.P.get("_units") == "meters", "params.json _units must be meters")
for key in ("leg_positions_x", "leg_top_w", "leg_bottom_w", "base_skirt_z"):
    check(key in SP.SOFA, f"missing sofa.{key}")
for key in ("depth", "board_len", "board_t", "upright_w", "upright_t",
            "upright_back_offset", "upright_top_z", "bracket_len",
            "notch_clearance", "notch_depth_clearance", "notch_corner_r", "edge_radius", "foot_len", "foot_w", "foot_h"):
    check(key in SP.SHELF, f"missing shelf.{key}")

# Datum and U-notch interfaces
check(SP.NOTCH_REAR_MARGIN == 0.0, "U notch must open through the rear edge")
check(SP.NOTCH_DEPTH > SP.UPRIGHT_BACK_OFFSET + SP.SHELF["upright_t"],
      "U notch depth must clear the upright")
check(abs((SP.NOTCH_DEPTH - SP.UPRIGHT_BACK_OFFSET - SP.SHELF["upright_t"]) - SP.SHELF["notch_depth_clearance"]) < 1e-9,
      "U notch depth does not match clearance")
check(SP.NOTCH_FRONT_MARGIN >= SP.SHELF["bracket_len"],
      f"notch front margin {SP.NOTCH_FRONT_MARGIN*1000:.1f}mm does not cover bracket")
check(SP.NOTCH_W > SP.SHELF["upright_w"], "notch width must clear upright")
check(SP.SHELF["notch_corner_r"] < SP.NOTCH_W / 2, "notch corner radius too large")
check(SP.SHELF["notch_corner_r"] <= SP.SHELF["notch_clearance"] + 0.001,
      "notch corner radius exceeds practical clearance")
check(SP.UPRIGHT_LEN > 0, "upright_top_z must be above foot_h")

# Bracket / foot interference
for i, z in enumerate(SP.SHELF["board_top_z"]):
    bottom = SP.bracket_plate_bottom(i)
    check(bottom >= SP.SHELF["foot_h"] + 0.002,
          f"board {i} bracket plate bottom {bottom*1000:.1f}mm interferes with foot")

# Top board engagement
bottom_top, top_top = SP.board_interval(len(SP.SHELF["board_top_z"]) - 1)
engagement = SP.UPRIGHT_TOP_Z - bottom_top
check(0.0 < engagement <= SP.BOARD_T + 1e-9,
      f"top board engagement {engagement*1000:.1f}mm invalid")

# Screw / pilot-hole geometry
check(SP.SCREW_EDGE_MARGIN_X >= 0.005,
      f"screw x edge margin {SP.SCREW_EDGE_MARGIN_X*1000:.1f}mm < 5mm")
check(SP.SCREW_TO_NOTCH_FRONT >= 0.010,
      f"screw to notch front {SP.SCREW_TO_NOTCH_FRONT*1000:.1f}mm < 10mm")
check(SP.SCREW_TO_BRACKET_FRONT >= 0.010,
      f"screw to bracket front {SP.SCREW_TO_BRACKET_FRONT*1000:.1f}mm < 10mm")
check(SP.SCREW_TO_BOARD_FRONT >= SP.FIXING["edge_margin"], "screw too close to board front")
check(SP.SCREW_TO_BOARD_REAR >= SP.FIXING["edge_margin"], "screw too close to board rear")
check(SP.SCREW_Y > SP.BOARD_Y0 + SP.NOTCH_DEPTH, "screw falls in notch cavity")
check(SP.FIXING["pilot_depth"] <= SP.BOARD_T - 0.002, "pilot hole too deep")

# Outlet / board conflict (estimated outlet position)
o0, o1 = SP.outlet_interval()
ox0 = SP.WALL["outlet"]["x"] - SP.WALL["outlet"]["w"] / 2
ox1 = SP.WALL["outlet"]["x"] + SP.WALL["outlet"]["w"] / 2
for i in range(len(SP.SHELF["board_top_z"])):
    b0, b1 = SP.board_interval(i)
    overlaps_x = ox1 >= -SP.BOARD_LEN / 2 and ox0 <= SP.BOARD_LEN / 2
    overlaps_z = not (b1 < o0 or b0 > o1)
    check(not (overlaps_x and overlaps_z),
          f"board {i} vertical range conflicts with estimated outlet/plug zone")
warn(SP.WALL["outlet"].get("confirmed", False),
     "wall outlet position is not confirmed; current value is a photo estimate")

# Foot / sofa interference: short foot must stop before the sofa rear plane.
check(SP.SHELF["foot_len"] >= 0.15, "foot shorter than 150mm stability minimum")
if SP.FOOT_Y1 <= SP.Y_REAR - 0.010:
    pass
else:
    # Long-foot fallback: use the narrow floor contact width of each measured leg column.
    for c in SP.CENTERS:
        for lx in SP.LEG_POSITIONS_X:
            dx = abs(c - lx) - SP.FOOT_HALF_W - SP.LEG_BOTTOM_W / 2
            check(dx >= 0.010,
                  f"long foot at x={c*1000:.0f} overlaps leg column x={lx*1000:.0f}")
check(SP.BASE_SKIRT_Z - SP.SHELF["foot_h"] >= 0.015,
      f"skirt/foot vertical clearance {(SP.BASE_SKIRT_Z-SP.SHELF['foot_h'])*1000:.1f}mm < 15mm")

# Structural checks
d20, s20 = SP.board_deflection(20.0)
d30, s30 = SP.board_deflection(30.0)
check(d20 <= 0.0005, f"20kg/board deflection {d20*1000:.2f}mm > 0.50mm")
check(d30 <= 0.00075, f"30kg/board deflection {d30*1000:.2f}mm > 0.75mm")
check(s30 <= 5e6, f"30kg/board bending stress {s30/1e6:.2f}MPa > 5MPa")


def stl_stats(path):
    data = open(path, "rb").read()
    if len(data) < 84:
        raise ValueError(f"{path}: too short")
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise ValueError(f"{path}: bad triangle count")
    edges = {}
    mn = [float("inf")] * 3
    mx = [float("-inf")] * 3
    degenerate = 0
    for i in range(n):
        vals = struct.unpack("<12fH", data[84 + 50*i:134 + 50*i])
        vs = [vals[3:6], vals[6:9], vals[9:12]]
        qs = [tuple(round(c, 4) for c in v) for v in vs]
        if len(set(qs)) < 3:
            degenerate += 1
        for v in vs:
            for k in range(3):
                mn[k] = min(mn[k], v[k])
                mx[k] = max(mx[k], v[k])
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = tuple(sorted((qs[a], qs[b])))
            edges[e] = edges.get(e, 0) + 1
    bad = [e for e, c in edges.items() if c != 2]
    return n, degenerate, bad, [mx[i] - mn[i] for i in range(3)]


stl_path = os.path.join(SP.HERE, "out", "board_slotted.stl")
if os.path.exists(stl_path):
    n, degenerate, bad, size = stl_stats(stl_path)
    check(degenerate == 0, f"STL has {degenerate} degenerate triangles")
    check(not bad, f"STL is non-manifold: {len(bad)} edges not shared by exactly 2 triangles")
    check(abs(size[0] - SP.BOARD_LEN * 1000) < 0.02, f"STL length {size[0]:.3f}mm")
    check(abs(size[1] - SP.BOARD_DEPTH * 1000) < 0.02, f"STL depth {size[1]:.3f}mm")
    check(abs(size[2] - SP.BOARD_T * 1000) < 0.02, f"STL thickness {size[2]:.3f}mm")
else:
    errors.append("missing out/board_slotted.stl")

assembly_path = os.path.join(SP.HERE, "out", "shelf_boards_assembly.stl")
if os.path.exists(assembly_path):
    n, degenerate, bad, size = stl_stats(assembly_path)
    check(degenerate == 0, f"assembly STL has {degenerate} degenerate triangles")
    check(not bad, f"assembly STL is non-manifold: {len(bad)} bad edges")
else:
    errors.append("missing out/shelf_boards_assembly.stl")

# Package / PDF presence
for name in ("board_shop_drawing.pdf", "shelf_boards_factory_package.zip"):
    check(os.path.exists(os.path.join(SP.HERE, "out", name)), f"missing out/{name}")

print(f"wall gap effective: {SP.WALL_GAP*1000:.1f}mm")
print(f"U notch: {SP.NOTCH_W*1000:.1f} x {SP.NOTCH_DEPTH*1000:.1f}mm, rear-open, front margin {SP.NOTCH_FRONT_MARGIN*1000:.1f}mm")
print(f"screw: x margin {SP.SCREW_EDGE_MARGIN_X*1000:.1f}mm, notch-front {SP.SCREW_TO_NOTCH_FRONT*1000:.1f}mm, bracket-front {SP.SCREW_TO_BRACKET_FRONT*1000:.1f}mm")
print(f"support centre span: {SP.SUPPORT_CENTER_SPAN*1000:.1f}mm; clear span: {SP.CLEAR_SPAN*1000:.1f}mm")
print(f"foot end: {SP.FOOT_Y1*1000:.1f}mm; sofa rear: {SP.Y_REAR*1000:.1f}mm; skirt/foot gap: {(SP.BASE_SKIRT_Z-SP.SHELF['foot_h'])*1000:.1f}mm")
print(f"deflection @20kg: {d20*1000:.3f}mm; @30kg: {d30*1000:.3f}mm")
for w in warnings:
    print("WARN:", w)
if errors:
    for e in errors:
        print("FAIL:", e)
    sys.exit(1)
print("ALL CHECKS PASSED")
