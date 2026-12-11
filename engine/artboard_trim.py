"""
Exact Cubic Bezier Boolean Artboard Cut (`skia-pathops`):
Trims all filled and stroked vector shapes extending beyond `[0, 0, W, H]` directly along the
canvas boundary instead of wrapping overflowing paths inside a `<clipPath>` / Clipping Mask.
Shapes already strictly inside `[0, 0, W, H]` are preserved untouched.
"""

from __future__ import annotations

import copy
import pathops

from .svg_path import Seg, segs_bounds
from .vector_dsl import ClipGroup, VectorGroup, VectorScene, VectorShape


def _clamp(val: float, lo: float, hi: float) -> float:
    if val < lo:
        return lo
    if val > hi:
        return hi
    return val


def _segs_to_pathops(segs: list[Seg], fill_rule: str = "nonzero", auto_close: bool = False) -> pathops.Path:
    p = pathops.Path()
    p.fillType = pathops.FillType.EVEN_ODD if fill_rule == "evenodd" else pathops.FillType.WINDING
    in_sub = False
    for op, vals in segs:
        if op == "M":
            if in_sub and auto_close:
                p.close()
            p.moveTo(float(vals[0]), float(vals[1]))
            in_sub = True
        elif op == "L":
            p.lineTo(float(vals[0]), float(vals[1]))
        elif op == "C":
            p.cubicTo(
                float(vals[0]), float(vals[1]),
                float(vals[2]), float(vals[3]),
                float(vals[4]), float(vals[5]),
            )
        elif op == "Z":
            if in_sub:
                p.close()
                in_sub = False
    if in_sub and auto_close:
        p.close()
    return p


def _pathops_to_segs(p: pathops.Path, w: float, h: float) -> list[Seg]:
    segs: list[Seg] = []
    cur = (0.0, 0.0)
    sub_segs: list[Seg] = []
    has_draw = False

    def flush_sub() -> None:
        nonlocal sub_segs, has_draw
        if has_draw and len(sub_segs) >= 2:
            segs.extend(sub_segs)
        sub_segs = []
        has_draw = False

    for verb, pts in p.segments:
        if verb == "moveTo":
            flush_sub()
            x = _clamp(float(pts[0][0]), 0.0, w)
            y = _clamp(float(pts[0][1]), 0.0, h)
            cur = (x, y)
            sub_segs = [("M", cur)]
        elif verb == "lineTo":
            x = _clamp(float(pts[0][0]), 0.0, w)
            y = _clamp(float(pts[0][1]), 0.0, h)
            if abs(x - cur[0]) > 1e-4 or abs(y - cur[1]) > 1e-4:
                sub_segs.append(("L", (x, y)))
                has_draw = True
                cur = (x, y)
        elif verb == "qCurveTo":
            qx = _clamp(float(pts[0][0]), 0.0, w)
            qy = _clamp(float(pts[0][1]), 0.0, h)
            ex = _clamp(float(pts[1][0]), 0.0, w)
            ey = _clamp(float(pts[1][1]), 0.0, h)
            c1x = cur[0] + (2.0 / 3.0) * (qx - cur[0])
            c1y = cur[1] + (2.0 / 3.0) * (qy - cur[1])
            c2x = ex + (2.0 / 3.0) * (qx - ex)
            c2y = ey + (2.0 / 3.0) * (qy - ey)
            sub_segs.append(("C", (c1x, c1y, c2x, c2y, ex, ey)))
            has_draw = True
            cur = (ex, ey)
        elif verb == "curveTo":
            c1x = _clamp(float(pts[0][0]), 0.0, w)
            c1y = _clamp(float(pts[0][1]), 0.0, h)
            c2x = _clamp(float(pts[1][0]), 0.0, w)
            c2y = _clamp(float(pts[1][1]), 0.0, h)
            ex = _clamp(float(pts[2][0]), 0.0, w)
            ey = _clamp(float(pts[2][1]), 0.0, h)
            sub_segs.append(("C", (c1x, c1y, c2x, c2y, ex, ey)))
            has_draw = True
            cur = (ex, ey)
        elif verb == "closePath":
            if has_draw:
                sub_segs.append(("Z", ()))
            flush_sub()

    flush_sub()
    return segs


def _artboard_rect(w: float, h: float) -> pathops.Path:
    rect = pathops.Path()
    rect.moveTo(0.0, 0.0)
    rect.lineTo(w, 0.0)
    rect.lineTo(w, h)
    rect.lineTo(0.0, h)
    rect.close()
    return rect


def _trim_shape(shape: VectorShape, w: float, h: float, rect_path: pathops.Path) -> list[VectorShape]:
    if not shape.segs:
        return []
    minx, miny, maxx, maxy = segs_bounds(shape.segs)
    has_stroke = shape.stroke is not None and str(shape.stroke).lower() != "none" and shape.stroke_width > 0
    pad = (shape.stroke_width * 0.55) if has_stroke else 0.0

    # Fast path 1: completely inside artboard -> preserve exact original geometry & stroke
    if minx >= -1e-4 + pad and miny >= -1e-4 + pad and maxx <= w + 1e-4 - pad and maxy <= h + 1e-4 - pad:
        return [shape]

    # Fast path 2: completely outside artboard -> drop cleanly
    if maxx < -pad or minx > w + pad or maxy < -pad or miny > h + pad:
        return []

    out: list[VectorShape] = []
    has_fill = shape.fill is not None and str(shape.fill).lower() != "none"

    if has_fill:
        fp = _segs_to_pathops(shape.segs, shape.fill_rule, auto_close=True)
        clipped = pathops.Path()
        pathops.intersection([fp], [rect_path], clipped.getPen())
        segs_out = _pathops_to_segs(clipped, w, h)
        if segs_out:
            out.append(
                VectorShape(
                    segs=segs_out,
                    fill=copy.deepcopy(shape.fill),
                    stroke=None,
                    fill_rule="nonzero",
                    name=shape.name,
                )
            )

    if has_stroke:
        cap_map = {
            "butt": pathops.LineCap.BUTT_CAP,
            "round": pathops.LineCap.ROUND_CAP,
            "square": pathops.LineCap.SQUARE_CAP,
        }
        join_map = {
            "miter": pathops.LineJoin.MITER_JOIN,
            "round": pathops.LineJoin.ROUND_JOIN,
            "bevel": pathops.LineJoin.BEVEL_JOIN,
        }
        sp = _segs_to_pathops(shape.segs, "nonzero", auto_close=False)
        dashes = [float(d) for d in shape.dasharray] if shape.dasharray else None
        sp.stroke(
            float(shape.stroke_width),
            cap_map.get(shape.linecap, pathops.LineCap.ROUND_CAP),
            join_map.get(shape.linejoin, pathops.LineJoin.ROUND_JOIN),
            4.0,
            dash_array=dashes,
        )
        sp.convertConicsToQuads(0.25)
        clipped_st = pathops.Path()
        pathops.intersection([sp], [rect_path], clipped_st.getPen())
        st_segs = _pathops_to_segs(clipped_st, w, h)
        if st_segs:
            st_name = f"{shape.name}_Stroke" if (has_fill and shape.name) else shape.name
            out.append(
                VectorShape(
                    segs=st_segs,
                    fill=shape.stroke,
                    stroke=None,
                    fill_rule="nonzero",
                    name=st_name,
                )
            )

    return out


def _trim_clip_segs(clip_segs: list[Seg], fill_rule: str, w: float, h: float, rect_path: pathops.Path) -> tuple[list[Seg], str] | None:
    if not clip_segs:
        return None
    minx, miny, maxx, maxy = segs_bounds(clip_segs)
    if minx >= -1e-4 and miny >= -1e-4 and maxx <= w + 1e-4 and maxy <= h + 1e-4:
        return clip_segs, fill_rule
    if maxx < 0.0 or minx > w or maxy < 0.0 or miny > h:
        return None
    cp = _segs_to_pathops(clip_segs, fill_rule, auto_close=True)
    clipped = pathops.Path()
    pathops.intersection([cp], [rect_path], clipped.getPen())
    segs_out = _pathops_to_segs(clipped, w, h)
    if not segs_out:
        return None
    return segs_out, "nonzero"


def _trim_items(items: list, w: float, h: float, rect_path: pathops.Path) -> list:
    trimmed: list = []
    for it in items:
        if isinstance(it, VectorGroup):
            new_subs = _trim_items(it.items, w, h, rect_path)
            if new_subs:
                it.items = new_subs
                trimmed.append(it)
        elif isinstance(it, ClipGroup):
            clip_res = _trim_clip_segs(it.clip_segs, it.fill_rule, w, h, rect_path)
            if not clip_res:
                continue
            new_subs = _trim_items(it.items, w, h, rect_path)
            if new_subs:
                it.clip_segs, it.fill_rule = clip_res
                it.items = new_subs
                trimmed.append(it)
        elif isinstance(it, VectorShape):
            trimmed.extend(_trim_shape(it, w, h, rect_path))
    return trimmed


def trim_scene_to_artboard(scene: VectorScene) -> VectorScene:
    """Boolean-cut every shape extending past [0..scene.width, 0..scene.height]."""
    w, h = float(scene.width), float(scene.height)
    rect_path = _artboard_rect(w, h)
    for lyr in scene.ordered_layers():
        if lyr.items:
            lyr.items = _trim_items(lyr.items, w, h, rect_path)
    return scene
