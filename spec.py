"""Single source of derived geometry for the sofa-back shelf.

All linear values are metres. Import this module instead of re-deriving
coordinates in Blender, SVG, SCAD or validation scripts.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "params.json")))
WALL = P["wall"]
SOFA = P["sofa"]
SHELF = P["shelf"]
FIXING = P["fixing"]
PRODUCT = P["product"]


def mm(v):
    return v * 1000.0


# Wall / floor datum
WALL_GAP = max(WALL["gap"], WALL["skirting_thickness"] + WALL["skirting_clearance"])
Y_REAR = WALL_GAP + SHELF["depth"]
Y_FRONT = Y_REAR + SOFA["D"]
SEAT_REAR_Y = Y_FRONT - SOFA["seat_depth"]
Z_SEAT = SOFA["seat_h"]
Z_TOTAL = SOFA["total_h"]
CUSHION_T = SOFA["cushion_t"]
LEAN = math.atan((SEAT_REAR_Y - CUSHION_T - Y_REAR) / SOFA["back_h"])
TOP_FRONT_Y = SEAT_REAR_Y - SOFA["back_h"] * math.tan(LEAN)
X_OUT = SOFA["W"] / 2
X_IN = SOFA["inner_len"] / 2

# Upright and board interface
UPRIGHT_BACK_OFFSET = SHELF["upright_back_offset"]
UPRIGHT_TOP_Z = SHELF["upright_top_z"]
UPRIGHT_LEN = UPRIGHT_TOP_Z - SHELF["foot_h"]
UPRIGHT_Y0 = WALL_GAP + UPRIGHT_BACK_OFFSET
UPRIGHT_Y1 = UPRIGHT_Y0 + SHELF["upright_t"]
BOARD_Y0 = WALL_GAP
BOARD_Y1 = Y_REAR
BOARD_LEN = SHELF["board_len"]
BOARD_DEPTH = SHELF["depth"]
BOARD_T = SHELF["board_t"]
EDGE_RADIUS = SHELF["edge_radius"]

NOTCH_W = SHELF["upright_w"] + SHELF["notch_clearance"]
NOTCH_DEPTH = UPRIGHT_BACK_OFFSET + SHELF["upright_t"] + SHELF["notch_depth_clearance"]
NOTCH_REAR_MARGIN = 0.0
NOTCH_FRONT_MARGIN = BOARD_DEPTH - NOTCH_DEPTH
NOTCH_X = [BOARD_LEN / 2 + c for c in SHELF["upright_centers_x"]]

BRACKET_END_Y = UPRIGHT_BACK_OFFSET + SHELF["upright_t"] + SHELF["bracket_len"]
BOARD_FRONT_MARGIN = BOARD_DEPTH - BRACKET_END_Y
FRONT_CLEAR_DEPTH = Y_REAR - UPRIGHT_Y1

# Support geometry
CENTERS = list(SHELF["upright_centers_x"])
SUPPORT_CENTER_SPAN = max(CENTERS[i + 1] - CENTERS[i] for i in range(len(CENTERS) - 1))
CLEAR_SPAN = SUPPORT_CENTER_SPAN - SHELF["upright_w"]
END_OVERHANG_CENTER = BOARD_LEN / 2 - abs(CENTERS[-1])
END_OVERHANG_BEYOND_FACE = END_OVERHANG_CENTER - SHELF["upright_w"] / 2

# Foot geometry and estimated sofa rear-leg positions
FOOT_Y0 = UPRIGHT_Y0 - 0.01
FOOT_Y1 = FOOT_Y0 + SHELF["foot_len"]
FOOT_HALF_W = SHELF["foot_w"] / 2
FOOT_TO_SOFA_REAR = Y_REAR - FOOT_Y1
LEG_POSITIONS_X = list(SOFA["leg_positions_x"])
LEG_TOP_W = SOFA["leg_top_w"]
LEG_BOTTOM_W = SOFA["leg_bottom_w"]
BASE_SKIRT_Z = SOFA["base_skirt_z"]
HOLE_PITCH = SHELF["hole_pitch"]


def board_interval(i):
    z = SHELF["board_top_z"][i]
    return z - BOARD_T, z


def bracket_plate_bottom(i):
    return SHELF["board_top_z"][i] - BOARD_T - SHELF["bracket_plate_h"]


def outlet_interval():
    # Conservative vertical envelope: outlet half-height plus plug-body clearance.
    # The board back is only ~20mm from the wall, so any z-overlap is a conflict.
    o = WALL["outlet"]
    return o["z"] - o["h"] / 2 - o["plug_vertical_clearance"], o["z"] + o["h"] / 2 + o["plug_vertical_clearance"]


def leg_width_at_z(z):
    """Linear taper width at height z (metres)."""
    f = max(0.0, min(1.0, z / SOFA["leg_h"]))
    return LEG_BOTTOM_W + (LEG_TOP_W - LEG_BOTTOM_W) * f


def foot_leg_clearances():
    """Long-foot clearance using leg width at the top of the foot."""
    half_leg = leg_width_at_z(SHELF["foot_h"]) / 2
    out = []
    for c in CENTERS:
        for lx in LEG_POSITIONS_X:
            out.append(abs(c - lx) - FOOT_HALF_W - half_leg)
    return out


# Screw / pilot-hole geometry
SCREW_X = list(CENTERS)
SCREW_Y = BOARD_Y0 + FIXING["y_from_rear"]
SCREW_TO_NOTCH_FRONT = SCREW_Y - (BOARD_Y0 + NOTCH_DEPTH)
SCREW_TO_BRACKET_FRONT = (UPRIGHT_Y1 + SHELF["bracket_len"]) - SCREW_Y
SCREW_TO_BOARD_FRONT = BOARD_Y1 - SCREW_Y
SCREW_TO_BOARD_REAR = SCREW_Y - BOARD_Y0
BRACKET_ARM_WIDTH = SHELF["upright_w"] - 0.008
SCREW_EDGE_MARGIN_X = (BRACKET_ARM_WIDTH - FIXING["screw_diameter"]) / 2


def shelf_load_estimate(payload_per_board_kg=20.0, wood_density=500.0):
    board_mass = BOARD_LEN * BOARD_DEPTH * BOARD_T * wood_density
    total_mass = len(SHELF["board_top_z"]) * (payload_per_board_kg + board_mass)
    return board_mass, total_mass


def board_deflection(payload_per_board_kg=20.0, span=None, E=9e9):
    if span is None:
        span = SUPPORT_CENTER_SPAN
    q = payload_per_board_kg / BOARD_LEN * 9.81
    I = BOARD_DEPTH * BOARD_T**3 / 12
    delta = 5 * q * span**4 / (384 * E * I)
    moment = q * span**2 / 8
    stress = moment * (BOARD_T / 2) / I
    return delta, stress
