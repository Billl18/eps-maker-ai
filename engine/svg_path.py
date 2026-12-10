"""
Exact Lossless Cubic-Bezier Geometry Core:
- Full SVG path parser (M/m, L/l, H/h, V/v, C/c, S/s, Q/q, T/t, A/a, Z/z) with exact SVG Arc->Cubic math
- Catmull-Rom smooth cubic spline builder supporting sharp corners/cusps (leaf tips, petals, folds)
- Full 2D affine matrix transforms preserving cubic Bezier control handles cleanly (NO polygon flattening!)
"""

from __future__ import annotations

import math
import re
from typing import Iterable

# Matches numbers, command letters, and handles compressed tokens cleanly
_TOKEN_RE = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")

Seg = tuple[str, tuple[float, ...]]


def mat_identity() -> tuple[float, float, float, float, float, float]:
    return (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mat_mul(m1: tuple[float, ...], m2: tuple[float, ...]) -> tuple[float, float, float, float, float, float]:
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def mat_translate(tx: float, ty: float) -> tuple[float, float, float, float, float, float]:
    return (1.0, 0.0, 0.0, 1.0, float(tx), float(ty))


def mat_scale(sx: float, sy: float | None = None, cx: float = 0.0, cy: float = 0.0) -> tuple[float, float, float, float, float, float]:
    if sy is None:
        sy = sx
    m = (float(sx), 0.0, 0.0, float(sy), 0.0, 0.0)
    if cx != 0.0 or cy != 0.0:
        return mat_mul(mat_translate(cx, cy), mat_mul(m, mat_translate(-cx, -cy)))
    return m


def mat_rotate(deg: float, cx: float = 0.0, cy: float = 0.0) -> tuple[float, float, float, float, float, float]:
    rad = math.radians(deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    m = (cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)
    if cx != 0.0 or cy != 0.0:
        return mat_mul(mat_translate(cx, cy), mat_mul(m, mat_translate(-cx, -cy)))
    return m


def mat_apply(m: tuple[float, float, float, float, float, float], x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


def parse_svg_transform(spec: str | None) -> tuple[float, float, float, float, float, float]:
    if not spec:
        return mat_identity()
    m = mat_identity()
    for match in re.finditer(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)", spec):
        fn = match.group(1)
        nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", match.group(2))]
        if fn == "matrix" and len(nums) == 6:
            step = tuple(nums)
        elif fn == "translate":
            tx = nums[0] if len(nums) >= 1 else 0.0
            ty = nums[1] if len(nums) >= 2 else 0.0
            step = mat_translate(tx, ty)
        elif fn == "scale":
            sx = nums[0] if len(nums) >= 1 else 1.0
            sy = nums[1] if len(nums) >= 2 else sx
            step = mat_scale(sx, sy)
        elif fn == "rotate" and len(nums) >= 1:
            ang = nums[0]
            cx = nums[1] if len(nums) >= 3 else 0.0
            cy = nums[2] if len(nums) >= 3 else 0.0
            step = mat_rotate(ang, cx, cy)
        elif fn == "skewX" and len(nums) >= 1:
            step = (1.0, 0.0, math.tan(math.radians(nums[0])), 1.0, 0.0, 0.0)
        elif fn == "skewY" and len(nums) >= 1:
            step = (1.0, math.tan(math.radians(nums[0])), 0.0, 1.0, 0.0, 0.0)
        else:
            step = mat_identity()
        m = mat_mul(m, step)
    return m


def _svg_arc_to_cubic(
    x0: float,
    y0: float,
    rx: float,
    ry: float,
    x_axis_rot_deg: float,
    large_arc: int,
    sweep: int,
    x: float,
    y: float,
) -> list[tuple[float, float, float, float, float, float]]:
    """Exact W3C SVG F.6.5/F.6.6 elliptical arc to multi-segment cubic Bezier curves."""
    if abs(x - x0) < 1e-9 and abs(y - y0) < 1e-9:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-9 or ry < 1e-9:
        return [(x0, y0, x, y, x, y)]

    phi = math.radians(x_axis_rot_deg % 360.0)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx2, dy2 = (x0 - x) / 2.0, (y0 - y) / 2.0
    x1p = cos_p * dx2 + sin_p * dy2
    y1p = -sin_p * dx2 + cos_p * dy2

    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s

    rx2, ry2 = rx ** 2, ry ** 2
    x1p2, y1p2 = x1p ** 2, y1p ** 2
    denom = rx2 * y1p2 + ry2 * x1p2
    if denom < 1e-12:
        return [(x0, y0, x, y, x, y)]

    num = max(0.0, rx2 * ry2 - denom)
    coef = math.sqrt(num / denom)
    if bool(large_arc) == bool(sweep):
        coef = -coef
    cxp = coef * ((rx * y1p) / ry)
    cyp = coef * (-(ry * x1p) / rx)

    cx = cos_p * cxp - sin_p * cyp + (x0 + x) / 2.0
    cy = sin_p * cxp + cos_p * cyp + (y0 + y) / 2.0

    def vec_angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        mag = math.hypot(ux, uy) * math.hypot(vx, vy)
        ratio = max(-1.0, min(1.0, dot / max(1e-12, mag)))
        ang = math.acos(ratio)
        if ux * vy - uy * vx < 0:
            ang = -ang
        return ang

    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    theta1 = vec_angle(1.0, 0.0, ux, uy)
    dtheta = vec_angle(ux, uy, vx, vy)
    if not sweep and dtheta > 0:
        dtheta -= 2.0 * math.pi
    elif sweep and dtheta < 0:
        dtheta += 2.0 * math.pi

    n_segs = max(1, int(math.ceil(abs(dtheta) / (math.pi / 2.0))))
    delta = dtheta / n_segs
    alpha = (4.0 / 3.0) * math.tan(delta / 4.0)

    out = []
    for k in range(n_segs):
        t0 = theta1 + k * delta
        t1 = t0 + delta
        c0, s0 = math.cos(t0), math.sin(t0)
        c1, s1 = math.cos(t1), math.sin(t1)

        ep1x = c0 - alpha * s0
        ep1y = s0 + alpha * c0
        ep2x = c1 + alpha * s1
        ep2y = s1 - alpha * c1
        epx, epy = c1, s1

        def map_pt(px: float, py: float) -> tuple[float, float]:
            sx, sy = px * rx, py * ry
            return (cos_p * sx - sin_p * sy + cx, sin_p * sx + cos_p * sy + cy)

        c1x, c1y = map_pt(ep1x, ep1y)
        c2x, c2y = map_pt(ep2x, ep2y)
        ex, ey = map_pt(epx, epy)
        out.append((c1x, c1y, c2x, c2y, ex, ey))
    return out


def parse_svg_path_d(d: str) -> list[Seg]:
    """Parse any SVG path `d` string into lossless M/L/C/Z segments."""
    raw_tokens = _TOKEN_RE.findall(d)
    segs: list[Seg] = []
    idx = 0
    cmd = ""
    cx = cy = 0.0
    sx = sy = 0.0
    last_ctrl: tuple[float, float] | None = None
    last_q_ctrl: tuple[float, float] | None = None

    def is_cmd(tok: str) -> bool:
        return len(tok) == 1 and tok.isalpha()

    def take_float() -> float:
        nonlocal idx
        val = float(raw_tokens[idx])
        idx += 1
        return val

    def take_flag() -> int:
        nonlocal idx
        tok = raw_tokens[idx]
        # Handle compressed SVG arc flags like "0120" -> consume single bit if concatenated
        if tok.isdigit() and len(tok) > 1:
            raw_tokens[idx] = tok[1:]
            return int(tok[0])
        idx += 1
        return 1 if float(tok) != 0.0 else 0

    while idx < len(raw_tokens):
        if is_cmd(raw_tokens[idx]):
            cmd = raw_tokens[idx]
            idx += 1
            if cmd in ("Z", "z"):
                segs.append(("Z", ()))
                cx, cy = sx, sy
                last_ctrl = None
                last_q_ctrl = None
                continue
        elif not cmd:
            raise ValueError(f"Invalid SVG path start: {d[:40]}")

        rel = cmd.islower()
        ucmd = cmd.upper()

        if ucmd == "M":
            x, y = take_float(), take_float()
            if rel:
                x += cx; y += cy
            segs.append(("M", (x, y)))
            cx, cy = x, y
            sx, sy = x, y
            cmd = "l" if rel else "L"
            last_ctrl = None; last_q_ctrl = None
        elif ucmd == "L":
            x, y = take_float(), take_float()
            if rel:
                x += cx; y += cy
            segs.append(("L", (x, y)))
            cx, cy = x, y
            last_ctrl = None; last_q_ctrl = None
        elif ucmd == "H":
            x = take_float()
            if rel:
                x += cx
            segs.append(("L", (x, cy)))
            cx = x
            last_ctrl = None; last_q_ctrl = None
        elif ucmd == "V":
            y = take_float()
            if rel:
                y += cy
            segs.append(("L", (cx, y)))
            cy = y
            last_ctrl = None; last_q_ctrl = None
        elif ucmd == "C":
            x1, y1, x2, y2, x, y = (take_float() for _ in range(6))
            if rel:
                x1 += cx; y1 += cy; x2 += cx; y2 += cy; x += cx; y += cy
            segs.append(("C", (x1, y1, x2, y2, x, y)))
            last_ctrl = (x2, y2)
            last_q_ctrl = None
            cx, cy = x, y
        elif ucmd == "S":
            x2, y2, x, y = (take_float() for _ in range(4))
            if rel:
                x2 += cx; y2 += cy; x += cx; y += cy
            if last_ctrl is not None:
                x1, y1 = 2 * cx - last_ctrl[0], 2 * cy - last_ctrl[1]
            else:
                x1, y1 = cx, cy
            segs.append(("C", (x1, y1, x2, y2, x, y)))
            last_ctrl = (x2, y2)
            last_q_ctrl = None
            cx, cy = x, y
        elif ucmd == "Q":
            qx, qy, x, y = (take_float() for _ in range(4))
            if rel:
                qx += cx; qy += cy; x += cx; y += cy
            c1x = cx + (2.0 / 3.0) * (qx - cx)
            c1y = cy + (2.0 / 3.0) * (qy - cy)
            c2x = x + (2.0 / 3.0) * (qx - x)
            c2y = y + (2.0 / 3.0) * (qy - y)
            segs.append(("C", (c1x, c1y, c2x, c2y, x, y)))
            last_q_ctrl = (qx, qy)
            last_ctrl = None
            cx, cy = x, y
        elif ucmd == "T":
            x, y = take_float(), take_float()
            if rel:
                x += cx; y += cy
            if last_q_ctrl is not None:
                qx, qy = 2 * cx - last_q_ctrl[0], 2 * cy - last_q_ctrl[1]
            else:
                qx, qy = cx, cy
            c1x = cx + (2.0 / 3.0) * (qx - cx)
            c1y = cy + (2.0 / 3.0) * (qy - cy)
            c2x = x + (2.0 / 3.0) * (qx - x)
            c2y = y + (2.0 / 3.0) * (qy - y)
            segs.append(("C", (c1x, c1y, c2x, c2y, x, y)))
            last_q_ctrl = (qx, qy)
            last_ctrl = None
            cx, cy = x, y
        elif ucmd == "A":
            rx = take_float()
            ry = take_float()
            rot = take_float()
            large = take_flag()
            sweep = take_flag()
            x = take_float()
            y = take_float()
            if rel:
                x += cx; y += cy
            for cub in _svg_arc_to_cubic(cx, cy, rx, ry, rot, large, sweep, x, y):
                segs.append(("C", cub))
            cx, cy = x, y
            last_ctrl = None; last_q_ctrl = None
        else:
            raise ValueError(f"Unsupported SVG path command: {cmd}")
    return segs


def transform_segs(segs: list[Seg], m: tuple[float, float, float, float, float, float]) -> list[Seg]:
    """Transform M/L/C/Z segments through affine matrix `m` preserving exact Bezier handles."""
    out: list[Seg] = []
    for op, vals in segs:
        if op in ("M", "L"):
            x, y = mat_apply(m, vals[0], vals[1])
            out.append((op, (x, y)))
        elif op == "C":
            x1, y1 = mat_apply(m, vals[0], vals[1])
            x2, y2 = mat_apply(m, vals[2], vals[3])
            x3, y3 = mat_apply(m, vals[4], vals[5])
            out.append(("C", (x1, y1, x2, y2, x3, y3)))
        elif op == "Z":
            out.append(("Z", ()))
    return out


def smooth_bezier_spline(
    points: Iterable[tuple[float, float] | tuple[float, float, str]],
    closed: bool = True,
    tension: float = 0.32,
) -> list[Seg]:
    """
    Build fluid G1 Cubic Bezier curves through points with optional sharp corner cusps.
    Pass point as `(x, y)` for smooth curve, or `(x, y, "corner")` for pointed cusp (e.g. leaf tip!).
    """
    pts: list[tuple[float, float, bool]] = []
    for item in points:
        if len(item) >= 3 and str(item[2]).lower() in ("corner", "sharp", "cusp"):
            pts.append((float(item[0]), float(item[1]), True))
        else:
            pts.append((float(item[0]), float(item[1]), False))

    n = len(pts)
    if n < 2:
        return []
    if n == 2:
        segs: list[Seg] = [("M", (pts[0][0], pts[0][1])), ("L", (pts[1][0], pts[1][1]))]
        if closed:
            segs.append(("Z", ()))
        return segs

    # Compute outgoing and incoming handle offsets at each vertex
    out_h: list[tuple[float, float]] = [(0.0, 0.0)] * n
    in_h: list[tuple[float, float]] = [(0.0, 0.0)] * n

    for i in range(n):
        xi, yi, is_corner = pts[i]
        if not closed and (i == 0 or i == n - 1):
            continue
        prev_idx = (i - 1) % n
        next_idx = (i + 1) % n
        xp, yp, _ = pts[prev_idx]
        xn, yn, _ = pts[next_idx]

        if is_corner:
            # Corner cusp handles aim cleanly along adjacent chords with tension for crisp petal/leaf swoops
            in_h[i] = ((xp - xi) * tension * 0.45, (yp - yi) * tension * 0.45)
            out_h[i] = ((xn - xi) * tension * 0.45, (yn - yi) * tension * 0.45)
        else:
            tx = xn - xp
            ty = yn - yp
            d_in = math.hypot(xi - xp, yi - yp)
            d_out = math.hypot(xn - xi, yn - yi)
            d_span = max(1e-6, math.hypot(tx, ty))
            ux, uy = tx / d_span, ty / d_span
            in_h[i] = (-ux * d_in * tension, -uy * d_in * tension)
            out_h[i] = (ux * d_out * tension, uy * d_out * tension)

    # Set endpoints on open splines to pull naturally toward neighbor tangent
    if not closed:
        out_h[0] = ((pts[1][0] - pts[0][0]) * tension * 0.4, (pts[1][1] - pts[0][1]) * tension * 0.4)
        in_h[n - 1] = ((pts[n - 2][0] - pts[n - 1][0]) * tension * 0.4, (pts[n - 2][1] - pts[n - 1][1]) * tension * 0.4)

    segs = [("M", (pts[0][0], pts[0][1]))]
    limit = n if closed else (n - 1)
    for i in range(limit):
        j = (i + 1) % n
        x0, y0, _ = pts[i]
        x3, y3, _ = pts[j]
        c1x, c1y = x0 + out_h[i][0], y0 + out_h[i][1]
        c2x, c2y = x3 + in_h[j][0], y3 + in_h[j][1]
        segs.append(("C", (c1x, c1y, c2x, c2y, x3, y3)))

    if closed:
        segs.append(("Z", ()))
    return segs


def segs_bounds(segs: list[Seg]) -> tuple[float, float, float, float] | None:
    xs, ys = [], []
    for op, vals in segs:
        if op in ("M", "L"):
            xs.append(vals[0]); ys.append(vals[1])
        elif op == "C":
            xs.extend((vals[0], vals[2], vals[4]))
            ys.extend((vals[1], vals[3], vals[5]))
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))
