"""Shared orthographic view definitions for rendering and annotation.

Camera bases are explicit so Blender rendering and SVG projection cannot drift.
All world coordinates are metres; image coordinates are pixels.
"""
import math
from typing import Any

VIEWS: dict[str, dict[str, Any]] = {
    "side": {
        "camera": (5.0, 0.62, 0.74),
        "forward": (-1.0, 0.0, 0.0),
        "right": (0.0, 1.0, 0.0),
        "up": (0.0, 0.0, 1.0),
        "ortho_scale": 1.66,
        "res": (1500, 1500),
    },
    "front": {
        "camera": (0.0, 6.0, 0.70),
        "forward": (0.0, -1.0, 0.0),
        "right": (1.0, 0.0, 0.0),
        "up": (0.0, 0.0, 1.0),
        "ortho_scale": 2.60,
        "res": (1800, 1150),
    },
    "top": {
        "camera": (0.0, 0.62, 6.0),
        "forward": (0.0, 0.0, -1.0),
        "right": (1.0, 0.0, 0.0),
        "up": (0.0, -1.0, 0.0),
        "ortho_scale": 2.60,
        "res": (1800, 1000),
    },
    "board": {
        "camera": (0.0, 0.13, 3.0),
        "forward": (0.0, 0.0, -1.0),
        "right": (1.0, 0.0, 0.0),
        "up": (0.0, -1.0, 0.0),
        "ortho_scale": 2.30,
        "res": (1800, 420),
    },
    "notch": {
        "camera": (-0.30, 0.055, 2.0),
        "forward": (0.0, 0.0, -1.0),
        "right": (1.0, 0.0, 0.0),
        "up": (0.0, -1.0, 0.0),
        "ortho_scale": 0.16,
        "res": (900, 700),
    },
}


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def project(view_name: str, point: tuple[float, float, float]) -> tuple[float, float, float]:
    """Project a world point to native image pixels for an orthographic view."""
    v = VIEWS[view_name]
    c = v["camera"]
    q = [point[i] - c[i] for i in range(3)]
    x_cam = _dot(q, v["right"])
    y_cam = _dot(q, v["up"])
    width, height = v["res"]
    px_per_m = width / v["ortho_scale"]
    u = width / 2 + x_cam * px_per_m
    vertical_span = v["ortho_scale"] * height / width
    px_per_m_v = height / vertical_span
    v_px = height / 2 - y_cam * px_per_m_v
    return u, v_px, px_per_m


def px_per_m(view_name: str) -> float:
    return VIEWS[view_name]["res"][0] / VIEWS[view_name]["ortho_scale"]
