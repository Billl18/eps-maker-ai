"""
High-Level Token-Saving Vector DSL -> Microstock-Safe Pure Vector Scenes:
- Full Bezier (`PathBuilder`, exact SVG `d`, Catmull-Rom smooth curves with corner cusps)
- Clean Semantic Layering (`Layer_0_Background` .. `Layer_4_Foreground_Details`)
- Multi-tone solid Cel-Shading palette helper + Opaque Linear/Radial Gradient definitions
- Toroidal Seamless Pattern Engine (3-scale motifs, brick/half-drop/tossed wraparound, auto tile proof)
- Isometric 3D Projection + Z-sort Engine (`iso_box`, `iso_cylinder`, `iso_prism`)
- Radial Symmetry, Mirroring, Icon Grids, & Outlined Text via fontTools
- Microstock Validator (blocks 0-raster, 0-transparency, 0-raw-fonts, 0-lazy-minimalism)
"""

from __future__ import annotations

import copy
import math
import random
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from fontTools.ttLib import TTFont

from .svg_path import (
    Seg,
    mat_apply,
    mat_identity,
    mat_mul,
    mat_rotate,
    mat_scale,
    mat_translate,
    parse_svg_path_d,
    parse_svg_transform,
    segs_bounds,
    smooth_bezier_spline,
    transform_segs,
)


def hex_to_rgb01(h: str) -> tuple[float, float, float]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"Only 6-digit solid opaque hex colors (#RRGGBB) allowed for microstock EPS, got: #{h}")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def validate_solid_hex(col: str | dict | None) -> None:
    if col is None or isinstance(col, dict):
        return
    s = str(col).strip().lower()
    if s in ("none", ""):
        return
    if s == "transparent" or s.startswith(("rgba", "hsla")):
        raise ValueError(f"Semi-transparency/alpha color forbidden in EPS10: {col}")
    hex_to_rgb01(s)


def _shift_hex(hex_str: str, l_delta: float, s_mult: float = 1.0, hue_shift_deg: float = 0.0) -> str:
    """Compute perceptual 3-tone solid cel-shading colors shifted cleanly in hue & lightness."""
    import colorsys

    r, g, b = hex_to_rgb01(hex_str)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    h = (h + hue_shift_deg / 360.0) % 1.0
    l = max(0.04, min(0.97, l + l_delta))
    s = max(0.0, min(1.0, s * s_mult))
    nr, ng, nb = colorsys.hls_to_rgb(h, l, s)
    return f"#{int(round(nr * 255)):02X}{int(round(ng * 255)):02X}{int(round(nb * 255)):02X}"


def cel_palette(base_hex: str) -> dict[str, str]:
    """Generate cohesive 3-tone solid cel-shading palette (base, shade1, shade2, light, outline)."""
    return {
        "base": base_hex.upper(),
        "shade1": _shift_hex(base_hex, -0.11, s_mult=1.08, hue_shift_deg=6.0),
        "shade2": _shift_hex(base_hex, -0.22, s_mult=1.15, hue_shift_deg=12.0),
        "light": _shift_hex(base_hex, +0.13, s_mult=0.92, hue_shift_deg=-5.0),
        "outline": _shift_hex(base_hex, -0.34, s_mult=0.95, hue_shift_deg=10.0),
    }


def linear_gradient(x0: float, y0: float, x1: float, y1: float, stops: list[tuple[float, str]]) -> dict:
    for _, col in stops:
        validate_solid_hex(col)
    return {"type": "linear", "x0": float(x0), "y0": float(y0), "x1": float(x1), "y1": float(y1), "stops": [(float(t), c) for t, c in stops]}


def radial_gradient(cx: float, cy: float, r: float, stops: list[tuple[float, str]], fx: float | None = None, fy: float | None = None) -> dict:
    for _, col in stops:
        validate_solid_hex(col)
    return {
        "type": "radial",
        "cx": float(cx), "cy": float(cy), "r": float(r),
        "fx": float(cx if fx is None else fx),
        "fy": float(cy if fy is None else fy),
        "stops": [(float(t), c) for t, c in stops],
    }


class PathBuilder:
    """Fluent exact Cubic Bezier path builder preserving curves without polygon simplification."""

    def __init__(self):
        self.segs: list[Seg] = []
        self._cur = (0.0, 0.0)
        self._last_ctrl: tuple[float, float] | None = None
        self._last_q: tuple[float, float] | None = None

    def M(self, x: float, y: float) -> "PathBuilder":
        self.segs.append(("M", (float(x), float(y))))
        self._cur = (float(x), float(y))
        self._last_ctrl = None; self._last_q = None
        return self

    def L(self, x: float, y: float) -> "PathBuilder":
        self.segs.append(("L", (float(x), float(y))))
        self._cur = (float(x), float(y))
        self._last_ctrl = None; self._last_q = None
        return self

    def H(self, x: float) -> "PathBuilder":
        return self.L(float(x), self._cur[1])

    def V(self, y: float) -> "PathBuilder":
        return self.L(self._cur[0], float(y))

    def C(self, x1: float, y1: float, x2: float, y2: float, x: float, y: float) -> "PathBuilder":
        self.segs.append(("C", (float(x1), float(y1), float(x2), float(y2), float(x), float(y))))
        self._cur = (float(x), float(y))
        self._last_ctrl = (float(x2), float(y2))
        self._last_q = None
        return self

    def S(self, x2: float, y2: float, x: float, y: float) -> "PathBuilder":
        cx, cy = self._cur
        if self._last_ctrl is not None:
            x1, y1 = 2 * cx - self._last_ctrl[0], 2 * cy - self._last_ctrl[1]
        else:
            x1, y1 = cx, cy
        return self.C(x1, y1, x2, y2, x, y)

    def Q(self, qx: float, qy: float, x: float, y: float) -> "PathBuilder":
        cx, cy = self._cur
        c1x = cx + (2.0 / 3.0) * (float(qx) - cx)
        c1y = cy + (2.0 / 3.0) * (float(qy) - cy)
        c2x = float(x) + (2.0 / 3.0) * (float(qx) - float(x))
        c2y = float(y) + (2.0 / 3.0) * (float(qy) - float(y))
        self.segs.append(("C", (c1x, c1y, c2x, c2y, float(x), float(y))))
        self._cur = (float(x), float(y))
        self._last_q = (float(qx), float(qy))
        self._last_ctrl = None
        return self

    def A(self, rx: float, ry: float, rot: float, large_arc: int, sweep: int, x: float, y: float) -> "PathBuilder":
        from .svg_path import _svg_arc_to_cubic
        for cub in _svg_arc_to_cubic(self._cur[0], self._cur[1], rx, ry, rot, large_arc, sweep, x, y):
            self.segs.append(("C", cub))
        self._cur = (float(x), float(y))
        self._last_ctrl = None; self._last_q = None
        return self

    def Z(self) -> "PathBuilder":
        self.segs.append(("Z", ()))
        return self

    def smooth(self, points: Iterable, closed: bool = True, tension: float = 0.34) -> "PathBuilder":
        self.segs.extend(smooth_bezier_spline(points, closed=closed, tension=tension))
        return self

    def d(self, svg_d: str) -> "PathBuilder":
        self.segs.extend(parse_svg_path_d(svg_d))
        return self

    def build(self) -> list[Seg]:
        return list(self.segs)


def _rect_segs(x: float, y: float, w: float, h: float, rx: float = 0.0, ry: float | None = None) -> list[Seg]:
    if ry is None:
        ry = rx
    rx = min(max(0.0, float(rx)), w / 2.0)
    ry = min(max(0.0, float(ry)), h / 2.0)
    if rx < 1e-4 or ry < 1e-4:
        return [("M", (x, y)), ("L", (x + w, y)), ("L", (x + w, y + h)), ("L", (x, y + h)), ("Z", ())]
    k = 0.552284749831
    kx, ky = rx * k, ry * k
    return [
        ("M", (x + rx, y)),
        ("L", (x + w - rx, y)),
        ("C", (x + w - rx + kx, y, x + w, y + ry - ky, x + w, y + ry)),
        ("L", (x + w, y + h - ry)),
        ("C", (x + w, y + h - ry + ky, x + w - rx + kx, y + h, x + w - rx, y + h)),
        ("L", (x + rx, y + h)),
        ("C", (x + rx - kx, y + h, x, y + h - ry + ky, x, y + h - ry)),
        ("L", (x, y + ry)),
        ("C", (x, y + ry - ky, x + rx - kx, y, x + rx, y)),
        ("Z", ()),
    ]


def _ellipse_segs(cx: float, cy: float, rx: float, ry: float) -> list[Seg]:
    k = 0.552284749831
    kx, ky = rx * k, ry * k
    return [
        ("M", (cx, cy - ry)),
        ("C", (cx + kx, cy - ry, cx + rx, cy - ky, cx + rx, cy)),
        ("C", (cx + rx, cy + ky, cx + kx, cy + ry, cx, cy + ry)),
        ("C", (cx - kx, cy + ry, cx - rx, cy + ky, cx - rx, cy)),
        ("C", (cx - rx, cy - ky, cx - kx, cy - ry, cx, cy - ry)),
        ("Z", ()),
    ]


def _poly_segs(pts: Iterable[tuple[float, float]], closed: bool = True) -> list[Seg]:
    pl = [(float(p[0]), float(p[1])) for p in pts]
    if not pl:
        return []
    out: list[Seg] = [("M", pl[0])]
    for p in pl[1:]:
        out.append(("L", p))
    if closed:
        out.append(("Z", ()))
    return out


@dataclass
class VectorShape:
    segs: list[Seg]
    fill: str | dict | None = None
    stroke: str | None = None
    stroke_width: float = 2.0
    linecap: str = "round"
    linejoin: str = "round"
    dasharray: list[float] | None = None
    fill_rule: str = "nonzero"  # nonzero | evenodd
    name: str = ""

    def clone_transformed(self, m: tuple[float, float, float, float, float, float]) -> "VectorShape":
        new_fill = copy.deepcopy(self.fill)
        if isinstance(new_fill, dict):
            if new_fill["type"] == "linear":
                x0, y0 = mat_apply(m, new_fill["x0"], new_fill["y0"])
                x1, y1 = mat_apply(m, new_fill["x1"], new_fill["y1"])
                new_fill["x0"], new_fill["y0"], new_fill["x1"], new_fill["y1"] = x0, y0, x1, y1
            elif new_fill["type"] == "radial":
                cx, cy = mat_apply(m, new_fill["cx"], new_fill["cy"])
                fx, fy = mat_apply(m, new_fill["fx"], new_fill["fy"])
                sx = math.hypot(m[0], m[1])
                new_fill["cx"], new_fill["cy"], new_fill["fx"], new_fill["fy"] = cx, cy, fx, fy
                new_fill["r"] = new_fill["r"] * sx
        return VectorShape(
            segs=transform_segs(self.segs, m),
            fill=new_fill,
            stroke=self.stroke,
            stroke_width=self.stroke_width,
            linecap=self.linecap,
            linejoin=self.linejoin,
            dasharray=list(self.dasharray) if self.dasharray else None,
            fill_rule=self.fill_rule,
            name=self.name,
        )


@dataclass
class ClipGroup:
    clip_segs: list[Seg]
    items: list = field(default_factory=list)
    fill_rule: str = "nonzero"
    name: str = ""

    def clone_transformed(self, m: tuple[float, float, float, float, float, float]) -> "ClipGroup":
        return ClipGroup(
            clip_segs=transform_segs(self.clip_segs, m),
            items=[it.clone_transformed(m) for it in self.items],
            fill_rule=self.fill_rule,
            name=self.name,
        )


@dataclass
class VectorGroup:
    """Logical named group bundling related shapes/subgroups as one cohesive vector object."""
    name: str = "Group"
    items: list = field(default_factory=list)

    def clone_transformed(self, m: tuple[float, float, float, float, float, float]) -> "VectorGroup":
        return VectorGroup(
            name=self.name,
            items=[it.clone_transformed(m) for it in self.items],
        )


class VectorContainer:
    """Base drawing surface implemented by Layers, Reusable Motif Definitions, and ClipGroups."""

    def __init__(self, name: str = "Group"):
        self.name = name
        self.items: list = []

    def add_shape(self, shape: VectorShape) -> VectorShape:
        validate_solid_hex(shape.fill)
        validate_solid_hex(shape.stroke)
        self.items.append(shape)
        return shape

    def rect(self, x: float, y: float, w: float, h: float, rx: float = 0.0, ry: float | None = None, **kw) -> VectorShape:
        return self.add_shape(VectorShape(_rect_segs(x, y, w, h, rx, ry), **kw))

    def circle(self, cx: float, cy: float, r: float, **kw) -> VectorShape:
        return self.add_shape(VectorShape(_ellipse_segs(cx, cy, r, r), **kw))

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, **kw) -> VectorShape:
        return self.add_shape(VectorShape(_ellipse_segs(cx, cy, rx, ry), **kw))

    def polygon(self, pts: Iterable[tuple[float, float]], **kw) -> VectorShape:
        return self.add_shape(VectorShape(_poly_segs(pts, closed=True), **kw))

    def polyline(self, pts: Iterable[tuple[float, float]], **kw) -> VectorShape:
        return self.add_shape(VectorShape(_poly_segs(pts, closed=False), **kw))

    def line(self, x1: float, y1: float, x2: float, y2: float, **kw) -> VectorShape:
        return self.add_shape(VectorShape([("M", (float(x1), float(y1))), ("L", (float(x2), float(y2)))], **kw))

    def path(self, d_or_builder: str | PathBuilder | list[Seg], **kw) -> VectorShape:
        if isinstance(d_or_builder, str):
            segs = parse_svg_path_d(d_or_builder)
        elif isinstance(d_or_builder, PathBuilder):
            segs = d_or_builder.build()
        else:
            segs = list(d_or_builder)
        return self.add_shape(VectorShape(segs, **kw))

    def smooth(self, points: Iterable, closed: bool = True, tension: float = 0.34, **kw) -> VectorShape:
        return self.add_shape(VectorShape(smooth_bezier_spline(points, closed=closed, tension=tension), **kw))

    def star(self, cx: float, cy: float, r_outer: float, r_inner: float, n_points: int = 5, rot_deg: float = -90.0, **kw) -> VectorShape:
        pts = []
        for i in range(n_points * 2):
            r = r_outer if i % 2 == 0 else r_inner
            a = math.radians(rot_deg + i * (180.0 / n_points))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return self.polygon(pts, **kw)

    def clip_area(self, clip_d_or_segs: str | PathBuilder | list[Seg] | VectorShape, fn: Callable[["VectorContainer"], None] | None = None, name: str = "Clip"):
        if isinstance(clip_d_or_segs, VectorShape):
            c_segs = clip_d_or_segs.segs
        elif isinstance(clip_d_or_segs, str):
            c_segs = parse_svg_path_d(clip_d_or_segs)
        elif isinstance(clip_d_or_segs, PathBuilder):
            c_segs = clip_d_or_segs.build()
        else:
            c_segs = list(clip_d_or_segs)
        sub = _ClipCtx(c_segs, name=name)
        if fn is not None:
            fn(sub)
        self.items.append(sub.group)
        return sub.group

    def group(self, name: str = "Group", fn: Callable[["VectorContainer"], None] | None = None) -> "_GroupCtx":
        """Create a named VectorGroup (works as `with layer.group('Name') as g:` or callback `fn=`)."""
        ctx = _GroupCtx(name=name)
        self.items.append(ctx.group_obj)
        if fn is not None:
            fn(ctx)
        return ctx

    def split_vessel(self, name: str = "Vessel") -> tuple["_GroupCtx", "_GroupCtx", "_GroupCtx"]:
        """Create a 3-layer containment stack `(back, inside, front)` inside one named VectorGroup.

        Guarantees painter's Z-order `Back -> Inside -> Front` regardless of code draw order,
        so vessel contents always sit inside the opening (in front of medium/back rim, behind front lip).
        """
        with self.group(name) as vessel:
            back = vessel.group(f"{name}_Back")
            inside = vessel.group(f"{name}_Inside")
            front = vessel.group(f"{name}_Front")
        return back, inside, front

    def add_motif(
        self,
        motif: "Motif",
        x: float = 0.0,
        y: float = 0.0,
        scale: float = 1.0,
        rot_deg: float = 0.0,
        flip_x: bool = False,
        flip_y: bool = False,
        name: str | None = None,
        grouped: bool = True,
    ):
        m = mat_translate(x, y)
        if rot_deg != 0.0:
            m = mat_mul(m, mat_rotate(rot_deg))
        sx = -scale if flip_x else scale
        sy = -scale if flip_y else scale
        if sx != 1.0 or sy != 1.0:
            m = mat_mul(m, mat_scale(sx, sy))
        transformed = [it.clone_transformed(m) for it in motif.items]
        if grouped and transformed:
            grp = VectorGroup(name=name or motif.name, items=transformed)
            self.items.append(grp)
            return grp
        self.items.extend(transformed)
        return transformed

    def text_outline(self, text: str, font_path: str | Path, x: float, y: float, size: float, fill: str = "#1E293B", align: str = "left", **kw) -> VectorShape:
        """Convert text string using fontTools TTF into pure vector Bezier outline compound path."""
        from .svg_path import _svg_arc_to_cubic  # noqa

        fp = Path(font_path)
        if not fp.is_file():
            fp = Path(__file__).resolve().parent.parent / font_path
        tt = TTFont(str(fp))
        cmap = tt.getBestCmap() or {}
        hmtx = tt["hmtx"]
        gset = tt.getGlyphSet()
        upem = float(tt["head"].unitsPerEm)
        sc = size / upem

        total_w = sum((hmtx[cmap[ord(c)]][0] * sc) if ord(c) in cmap else (size * 0.45) for c in text)
        pen_x = float(x)
        if align == "center":
            pen_x -= total_w / 2.0
        elif align == "right":
            pen_x -= total_w

        all_segs: list[Seg] = []

        class _Pen:
            def __init__(self, ox: float, oy: float):
                self.ox = ox; self.oy = oy
                self.cur = (0.0, 0.0)

            def _pt(self, pt):
                return (self.ox + pt[0] * sc, self.oy - pt[1] * sc)

            def moveTo(self, pt):
                p = self._pt(pt)
                all_segs.append(("M", p))
                self.cur = p

            def lineTo(self, pt):
                p = self._pt(pt)
                all_segs.append(("L", p))
                self.cur = p

            def qCurveTo(self, *pts):
                tpts = [self._pt(pt) if pt is not None else None for pt in pts]
                if not tpts:
                    return
                def q2c(p0, q, p2):
                    c1 = (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1]))
                    c2 = (p2[0] + 2 / 3 * (q[0] - p2[0]), p2[1] + 2 / 3 * (q[1] - p2[1]))
                    all_segs.append(("C", (*c1, *c2, *p2)))
                if tpts[-1] is None:
                    offs = tpts[:-1]
                    if not offs:
                        return
                    cur = ((offs[-1][0] + offs[0][0]) / 2.0, (offs[-1][1] + offs[0][1]) / 2.0)
                    all_segs.append(("M", cur))
                    for i, q in enumerate(offs):
                        nxt = offs[(i + 1) % len(offs)]
                        on = ((q[0] + nxt[0]) / 2.0, (q[1] + nxt[1]) / 2.0)
                        q2c(cur, q, on)
                        cur = on
                    all_segs.append(("Z", ()))
                    self.cur = cur
                    return
                on_end = tpts[-1]
                offs = tpts[:-1]
                for i, q in enumerate(offs):
                    if i == len(offs) - 1:
                        q2c(self.cur, q, on_end)
                        self.cur = on_end
                    else:
                        nq = offs[i + 1]
                        mid = ((q[0] + nq[0]) / 2.0, (q[1] + nq[1]) / 2.0)
                        q2c(self.cur, q, mid)
                        self.cur = mid

            def curveTo(self, *pts):
                if len(pts) == 3:
                    p1, p2, p3 = self._pt(pts[0]), self._pt(pts[1]), self._pt(pts[2])
                    all_segs.append(("C", (*p1, *p2, *p3)))
                    self.cur = p3

            def closePath(self):
                all_segs.append(("Z", ()))

            def endPath(self):
                pass

        for ch in text:
            gname = cmap.get(ord(ch))
            if gname is None or gname not in gset:
                pen_x += size * 0.45
                continue
            if ch != " ":
                gset[gname].draw(_Pen(pen_x, float(y)))
            pen_x += hmtx[gname][0] * sc

        kw.setdefault("fill_rule", "evenodd")
        return self.add_shape(VectorShape(all_segs, fill=fill, **kw))

    def photo_placeholder(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        rx: float = 0.0,
        cell_size: float | None = None,
        light_hex: str = "#FFFFFF",
        dark_hex: str = "#E2E8F0",
        name: str = "Photo_Placeholder_Frame",
        border_stroke: str | None = None,
        border_width: float = 4.0,
        obscured: bool = False,
        label_text: str = "PLACE IMAGE",
        font_path: str | Path = "fonts/Nunito-Bold.ttf",
    ) -> VectorGroup:
        """Build a clean vector checkerboard photo placeholder (IG Feed / template input area)."""
        validate_solid_hex(light_hex)
        validate_solid_hex(dark_hex)
        if border_stroke is not None:
            validate_solid_hex(border_stroke)

        w = float(w)
        h = float(h)
        x = float(x)
        y = float(y)
        cell = float(cell_size) if cell_size else max(24.0, min(w, h) / 12.0)

        with self.group(name) as pg:
            clip_segs = _rect_segs(x, y, w, h, rx, rx)

            def _fill_grid(c: "VectorContainer"):
                c.rect(x, y, w, h, fill=light_hex, name="Checker_Base")
                cols = max(1, int(math.ceil(w / cell)))
                rows = max(1, int(math.ceil(h / cell)))
                for row in range(rows):
                    cy = y + row * cell
                    ch = min(cell, (y + h) - cy)
                    if ch <= 0.01:
                        continue
                    for col in range(cols):
                        if (row + col) % 2 == 1:
                            cx = x + col * cell
                            cw = min(cell, (x + w) - cx)
                            if cw > 0.01:
                                c.rect(cx, cy, cw, ch, fill=dark_hex)

            pg.clip_area(clip_segs, fn=_fill_grid, name="Photo_Slot_Checkerboard")
            if border_stroke and border_width > 0:
                pg.rect(x, y, w, h, rx=rx, fill=None, stroke=border_stroke, stroke_width=border_width, name="Photo_Slot_Border")

            # Add readable outlined guide text ONLY when overlapping decorations might obscure slot clarity
            if obscured and label_text.strip():
                with pg.group("Placeholder_Text_Guide") as tg:
                    badge_w = min(w * 0.72, max(cell * 5.0, len(label_text) * cell * 0.62 + cell * 1.4))
                    badge_h = max(cell * 1.4, min(h * 0.22, cell * 2.1))
                    bx = x + (w - badge_w) / 2.0
                    by = y + (h - badge_h) / 2.0
                    tg.rect(bx, by, badge_w, badge_h, rx=badge_h * 0.5, fill="#1E293B", name="Guide_Pill")
                    font_size = badge_h * 0.44
                    tg.text_outline(
                        label_text.strip(),
                        font_path,
                        x + w / 2.0,
                        y + h / 2.0 + font_size * 0.34,
                        size=font_size,
                        fill="#FFFFFF",
                        align="center",
                        name="Guide_Label",
                    )
        return pg.group_obj


class _ClipCtx(VectorContainer):
    def __init__(self, clip_segs: list[Seg], name: str = "Clip"):
        super().__init__(name)
        self.group = ClipGroup(clip_segs=clip_segs, name=name)
        self.items = self.group.items

    def add_shape(self, shape: VectorShape) -> VectorShape:
        validate_solid_hex(shape.fill)
        validate_solid_hex(shape.stroke)
        self.group.items.append(shape)
        return shape


class _GroupCtx(VectorContainer):
    def __init__(self, name: str = "Group"):
        super().__init__(name)
        self.group_obj = VectorGroup(name=name)
        self.items = self.group_obj.items

    def __enter__(self) -> "_GroupCtx":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class Motif(VectorContainer):
    """Reusable vector component centered around local origin (0, 0)."""


def canvas_4k_pt(ratio: str | tuple[float, float] = "1:1", long_edge_pt: float = 3840.0) -> tuple[float, float]:
    """Compute exact 4K artboard dimensions in PostScript points (pt) for any aspect ratio (e.g. '1:1', '16:9', '9:16', '4:5')."""
    if isinstance(ratio, str):
        parts = ratio.strip().replace("/", ":").replace("x", ":").split(":")
        if len(parts) != 2:
            raise ValueError(f"Invalid aspect ratio '{ratio}', expected format like '16:9', '1:1', or '4:5'.")
        rw, rh = float(parts[0]), float(parts[1])
    else:
        rw, rh = float(ratio[0]), float(ratio[1])
    if rw <= 0 or rh <= 0:
        raise ValueError(f"Aspect ratio components must be positive, got: {ratio}")
    if rw >= rh:
        return (float(round(long_edge_pt)), float(round(long_edge_pt * (rh / rw))))
    return (float(round(long_edge_pt * (rw / rh))), float(round(long_edge_pt)))


class VectorScene:
    """Root Artboard containing ordered semantic layers (Layer_0_Background .. Layer_4_Foreground_Details)."""

    def __init__(self, width: float = 3840.0, height: float = 3840.0, name: str = "VectorArtwork", is_pattern: bool = False):
        self.width = float(width)
        self.height = float(height)
        self.name = name
        self.is_pattern = is_pattern
        self.layers: dict[str, VectorContainer] = {}

    @classmethod
    def from_ratio(
        cls,
        ratio: str | tuple[float, float] = "1:1",
        name: str = "VectorArtwork",
        is_pattern: bool = False,
        long_edge_pt: float = 3840.0,
    ) -> "VectorScene":
        """Create a VectorScene sized to 4K points (pt) matching the requested aspect ratio."""
        w, h = canvas_4k_pt(ratio, long_edge_pt=long_edge_pt)
        return cls(width=w, height=h, name=name, is_pattern=is_pattern)

    def scale_uniform(self, factor: float) -> None:
        """Losslessly scale all coordinates, Bezier handles, clip masks, gradients, strokes, and dashes uniformly."""
        if abs(factor - 1.0) < 1e-6:
            return
        m = mat_scale(factor, factor)

        def rescale_items(items: list) -> list:
            out = []
            for it in items:
                if isinstance(it, VectorShape):
                    cloned = it.clone_transformed(m)
                    cloned.stroke_width = it.stroke_width * factor
                    if it.dasharray:
                        cloned.dasharray = [d * factor for d in it.dasharray]
                    out.append(cloned)
                elif isinstance(it, (ClipGroup, VectorGroup)):
                    cls_t = ClipGroup if isinstance(it, ClipGroup) else VectorGroup
                    if isinstance(it, ClipGroup):
                        out.append(ClipGroup(
                            clip_segs=transform_segs(it.clip_segs, m),
                            items=rescale_items(it.items),
                            fill_rule=it.fill_rule,
                            name=it.name,
                        ))
                    else:
                        out.append(VectorGroup(name=it.name, items=rescale_items(it.items)))
            return out

        self.width *= factor
        self.height *= factor
        for lyr in self.layers.values():
            lyr.items = rescale_items(lyr.items)

    def ensure_4k_pt(self, target_long_edge_pt: float = 3840.0) -> float:
        """Ensure exported EPS artboard long edge is always 4K in points (pt), preserving aspect ratio."""
        cur_long = max(self.width, self.height)
        if cur_long <= 0:
            return 1.0
        if cur_long < target_long_edge_pt - 1e-3:
            factor = target_long_edge_pt / cur_long
            self.scale_uniform(factor)
            self.width = float(round(self.width))
            self.height = float(round(self.height))
            return factor
        return 1.0

    def layer(self, layer_name: str) -> VectorContainer:
        if layer_name not in self.layers:
            self.layers[layer_name] = VectorContainer(layer_name)
        return self.layers[layer_name]

    def ordered_layers(self) -> list[VectorContainer]:
        return list(self.layers.values())

    def count_primitives(self) -> tuple[int, int]:
        """Return (total_shapes, total_bezier_curveto_ops)."""
        shapes = 0
        curves = 0

        def walk(items):
            nonlocal shapes, curves
            for it in items:
                if isinstance(it, VectorShape):
                    shapes += 1
                    curves += sum(1 for op, _ in it.segs if op == "C")
                elif isinstance(it, (ClipGroup, VectorGroup)):
                    walk(it.items)

        for lyr in self.layers.values():
            walk(lyr.items)
        return shapes, curves

    def validate(self, strict_min_shapes: int = 12) -> None:
        shapes, curves = self.count_primitives()
        if shapes < strict_min_shapes:
            raise ValueError(
                f"Microstock anti-slop guard: only {shapes} vector paths generated (need >= {strict_min_shapes} rich paths/details)!"
            )


def ellipse_chord_x(cx: float, cy: float, rx: float, ry: float, y: float) -> tuple[float, float, float]:
    """Return `(x_left, x_right, half_width)` where horizontal plane `y` intersects ellipse `(cx, cy, rx, ry)`."""
    if rx <= 0 or ry <= 0:
        return (float(cx), float(cx), 0.0)
    dy = min(1.0, abs(float(y) - float(cy)) / float(ry))
    dx = float(rx) * math.sqrt(max(0.0, 1.0 - dy * dy))
    return (float(cx) - dx, float(cx) + dx, dx)


def front_arc_band(
    cx: float,
    cy: float,
    rx_top: float,
    ry_curve: float,
    band_h: float,
    rx_bot: float | None = None,
    top_ry_curve: float | None = None,
) -> list[Seg]:
    """Closed front-perspective curved band/crescent hugging an elliptical rim or dome seam."""
    k = 0.552284749831
    rt = float(rx_top)
    rb = rt if rx_bot is None else float(rx_bot)
    ry_b = float(ry_curve) * (rb / rt if abs(rt) > 1e-9 else 1.0)
    ry_t = float(ry_curve) if top_ry_curve is None else float(top_ry_curve)
    h = float(band_h)
    yb = float(cy) + h

    kx_b, ky_b = rb * k, ry_b * k
    kx_t, ky_t = rt * k, ry_t * k

    segs: list[Seg] = [("M", (float(cx) - rt, float(cy)))]
    if abs(h) > 1e-6 or abs(rb - rt) > 1e-6:
        segs.append(("L", (float(cx) - rb, yb)))
    segs.extend([
        ("C", (float(cx) - rb, yb + ky_b, float(cx) - kx_b, yb + ry_b, float(cx), yb + ry_b)),
        ("C", (float(cx) + kx_b, yb + ry_b, float(cx) + rb, yb + ky_b, float(cx) + rb, yb)),
    ])
    if abs(h) > 1e-6 or abs(rb - rt) > 1e-6:
        segs.append(("L", (float(cx) + rt, float(cy))))
    segs.extend([
        ("C", (float(cx) + rt, float(cy) + ky_t, float(cx) + kx_t, float(cy) + ry_t, float(cx), float(cy) + ry_t)),
        ("C", (float(cx) - kx_t, float(cy) + ry_t, float(cx) - rt, float(cy) + ky_t, float(cx) - rt, float(cy))),
        ("Z", ()),
    ])
    return segs


def radial_repeat(target: VectorContainer, motif: Motif, cx: float, cy: float, count: int, radius: float = 0.0, start_deg: float = 0.0, scale: float = 1.0):
    """Place N exact radially rotated instances around (cx, cy) cleanly without duplicate manual path coordinates."""
    for i in range(count):
        ang = start_deg + i * (360.0 / count)
        rad = math.radians(ang)
        px = cx + radius * math.cos(rad)
        py = cy + radius * math.sin(rad)
        target.add_motif(motif, x=px, y=py, scale=scale, rot_deg=ang)


def mirror_x(target: VectorContainer, motif: Motif, axis_x: float, y: float = 0.0, scale: float = 1.0):
    target.add_motif(motif, x=axis_x, y=y, scale=scale, flip_x=False)
    target.add_motif(motif, x=axis_x, y=y, scale=scale, flip_x=True)


def mirror_y(target: VectorContainer, motif: Motif, x: float, axis_y: float, scale: float = 1.0):
    target.add_motif(motif, x=x, y=axis_y, scale=scale, flip_y=False)
    target.add_motif(motif, x=x, y=axis_y, scale=scale, flip_y=True)


class SeamlessTile:
    """
    Automatic 9-way Toroidal Seamless Wrap-Around Engine on Artboard (W x H).
    Places motifs cleanly across edges & 4 corners and clips output to exact tile boundaries.
    """

    def __init__(self, scene: VectorScene, bg_color: str = "#FFFDF7"):
        self.scene = scene
        self.w = scene.width
        self.h = scene.height
        scene.is_pattern = True
        bg = scene.layer("Layer_0_Background")
        bg.rect(0, 0, self.w, self.h, fill=bg_color)
        self.back_layer = scene.layer("Layer_1_Back_Accents")
        self.shadow_layer = scene.layer("Layer_2_Ambient_Shadows")
        self.main_layer = scene.layer("Layer_3_Main_Motifs")
        self.filler_layer = scene.layer("Layer_4_Foreground_Fillers")
        self._placements: list[tuple[VectorContainer, Motif, float, float, float, float, bool]] = []

    def place(self, layer: VectorContainer, motif: Motif, x: float, y: float, scale: float = 1.0, rot_deg: float = 0.0, flip_x: bool = False):
        """Place motif at (x, y) AND auto-wrap across all toroidal edges/corners (+-W, +-H)."""
        wrapped = False
        for dx in (-self.w, 0.0, self.w):
            for dy in (-self.h, 0.0, self.h):
                nx, ny = x + dx, y + dy
                # Include center tile and any neighbor within generous motif radius margin of [0..W, 0..H]
                if -self.w * 0.45 <= nx <= self.w * 1.45 and -self.h * 0.45 <= ny <= self.h * 1.45:
                    layer.add_motif(motif, x=nx, y=ny, scale=scale, rot_deg=rot_deg, flip_x=flip_x)
                    wrapped = True
        if not wrapped:
            layer.add_motif(motif, x=x, y=y, scale=scale, rot_deg=rot_deg, flip_x=flip_x)

    def place_half_drop(self, layer: VectorContainer, motif: Motif, cols: int, rows: int, scale: float = 1.0, jitter_rot: float = 0.0, seed: int = 1):
        rng = random.Random(seed)
        step_x = self.w / cols
        step_y = self.h / rows
        for c in range(cols):
            for r in range(rows):
                px = c * step_x + step_x * 0.5
                py = (r * step_y + (step_y * 0.5 if c % 2 == 1 else 0.0)) % self.h
                rot = rng.uniform(-jitter_rot, jitter_rot) if jitter_rot else 0.0
                self.place(layer, motif, px, py, scale=scale, rot_deg=rot)

    def place_brick(self, layer: VectorContainer, motif: Motif, cols: int, rows: int, scale: float = 1.0, jitter_rot: float = 0.0, seed: int = 2):
        rng = random.Random(seed)
        step_x = self.w / cols
        step_y = self.h / rows
        for r in range(rows):
            for c in range(cols):
                px = (c * step_x + (step_x * 0.5 if r % 2 == 1 else 0.0)) % self.w
                py = r * step_y + step_y * 0.5
                rot = rng.uniform(-jitter_rot, jitter_rot) if jitter_rot else 0.0
                self.place(layer, motif, px, py, scale=scale, rot_deg=rot)


class IsoScene:
    """Isometric 30-deg Vector Projection & Z-sort Helper outputting clean opaque EPS paths."""

    def __init__(self, scene: VectorScene, origin_x: float, origin_y: float, unit_px: float = 40.0):
        self.scene = scene
        self.ox = float(origin_x)
        self.oy = float(origin_y)
        self.u = float(unit_px)
        self.items: list[tuple[float, Callable[[VectorContainer], None]]] = []

    def pt(self, x: float, y: float, z: float) -> tuple[float, float]:
        # Standard 30-deg isometric: X goes down-right, Y goes down-left, Z goes up
        cos30 = 0.866025403784
        sin30 = 0.5
        sx = self.ox + (x - y) * cos30 * self.u
        sy = self.oy + (x + y) * sin30 * self.u - z * self.u
        return (sx, sy)

    def box(self, x: float, y: float, z: float, w: float, d: float, h: float, base_hex: str, outline: str | None = None, stroke_width: float = 2.0, name: str | None = None):
        pal = cel_palette(base_hex)
        top_c = pal["light"]
        left_c = pal["base"]
        right_c = pal["shade1"]
        depth = (x + w * 0.5) + (y + d * 0.5) + (z + h * 0.5) * 0.01
        box_idx = len(self.items) + 1
        grp_name = name or f"IsoBox_{box_idx}"

        def draw(layer: VectorContainer):
            p001 = self.pt(x, y, z + h)
            p101 = self.pt(x + w, y, z + h)
            p111 = self.pt(x + w, y + d, z + h)
            p011 = self.pt(x, y + d, z + h)
            p100 = self.pt(x + w, y, z)
            p110 = self.pt(x + w, y + d, z)
            p010 = self.pt(x, y + d, z)
            kw = {"stroke": outline, "stroke_width": stroke_width} if outline else {}
            with layer.group(grp_name) as g:
                g.polygon([p011, p111, p110, p010], fill=left_c, **kw)
                g.polygon([p111, p101, p100, p110], fill=right_c, **kw)
                g.polygon([p001, p101, p111, p011], fill=top_c, **kw)

        self.items.append((depth, draw))

    def flush(self, layer_name: str = "Layer_3_Main_Subject") -> VectorContainer:
        lyr = self.scene.layer(layer_name)
        for _, fn in sorted(self.items, key=lambda it: it[0]):
            fn(lyr)
        return lyr


def parse_svg_string(svg_text: str) -> VectorScene:
    """
    Parse clean vector SVG string/file into VectorScene (preserving exact Bezier curves & hierarchy).
    Rejects forbidden microstock elements (<image>, opacity < 1, filter, blend mode, raw <text>).
    """
    root = ET.fromstring(svg_text)
    vb = root.get("viewBox")
    if vb:
        parts = [float(p) for p in vb.replace(",", " ").split()]
        w, h = parts[2], parts[3]
    else:
        w = float(re.sub(r"[^\d.]", "", root.get("width", "1000") or "1000"))
        h = float(re.sub(r"[^\d.]", "", root.get("height", "1000") or "1000"))

    scene = VectorScene(w, h)
    defs_map: dict[str, ET.Element] = {}
    clip_map: dict[str, list[Seg]] = {}

    def strip_ns(tag: str) -> str:
        return tag.split("}", 1)[-1]

    # Collect <defs>
    for el in root.iter():
        t = strip_ns(el.tag)
        el_id = el.get("id")
        if t == "image":
            raise ValueError("Microstock reject rule: embedded raster <image> is strictly forbidden inside EPS vector artwork!")
        if t in ("text", "tspan", "textPath"):
            raise ValueError("Microstock reject rule: unoutlined <text> found in SVG! Use engine text_outline() instead.")
        if el.get("filter") or el.get("mix-blend-mode"):
            raise ValueError("Microstock reject rule: SVG filter/blend-mode rasterizes EPS output!")
        for op_attr in ("opacity", "fill-opacity", "stroke-opacity"):
            if op_attr in el.attrib and float(el.attrib[op_attr]) < 0.999:
                raise ValueError(f"Microstock reject rule: {op_attr}={el.attrib[op_attr]} (< 1) causes EPS10 rejection!")
        if el_id:
            if t == "clipPath":
                segs_c: list[Seg] = []
                for ch in el:
                    segs_c.extend(_elem_to_segs(ch, strip_ns))
                clip_map[el_id] = segs_c
            else:
                defs_map[el_id] = el

    def _resolve_paint(val: str | None) -> str | dict | None:
        if not val or val == "none":
            return None
        val = val.strip()
        if val.startswith("url(#"):
            gid = val[5:-1]
            gel = defs_map.get(gid)
            if gel is None:
                raise ValueError(f"Unknown SVG paint ref: {val}")
            gt = strip_ns(gel.tag)
            stops = []
            for st in gel:
                if strip_ns(st.tag) == "stop":
                    off_s = st.get("offset", "0").strip()
                    t_val = float(off_s[:-1]) / 100.0 if off_s.endswith("%") else float(off_s)
                    col = st.get("stop-color", "#000000")
                    if float(st.get("stop-opacity", "1")) < 0.999:
                        raise ValueError("Gradient stop-opacity < 1 forbidden in EPS!")
                    stops.append((t_val, col))
            if gt == "linearGradient":
                def parse_coord(k, default, dim):
                    s = gel.get(k, default).strip()
                    return (float(s[:-1]) / 100.0 * dim) if s.endswith("%") else float(s)
                return linear_gradient(
                    parse_coord("x1", "0%", w), parse_coord("y1", "0%", h),
                    parse_coord("x2", "100%", w), parse_coord("y2", "0%", h), stops
                )
            elif gt == "radialGradient":
                def parse_c(k, default, dim):
                    s = gel.get(k, default).strip()
                    return (float(s[:-1]) / 100.0 * dim) if s.endswith("%") else float(s)
                return radial_gradient(parse_c("cx", "50%", w), parse_c("cy", "50%", h), parse_c("r", "50%", max(w, h)), stops)
        validate_solid_hex(val)
        return val

    def walk(el: ET.Element, target: VectorContainer, ctm: tuple[float, ...], inh: dict):
        t = strip_ns(el.tag)
        if t in ("defs", "clipPath", "mask", "title", "desc", "metadata"):
            return
        local_m = parse_svg_transform(el.get("transform"))
        cur_m = mat_mul(ctm, local_m)
        cur_style = dict(inh)
        for k in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill-rule"):
            if k in el.attrib:
                cur_style[k] = el.attrib[k]

        clip_attr = el.get("clip-path")
        has_valid_clip = bool(clip_attr and clip_attr.startswith("url(#") and clip_attr[5:-1] in clip_map)

        def make_clip_dst(base_target, cid_name: str, g_name: str):
            clip_grp = base_target.clip_area(transform_segs(clip_map[cid_name], cur_m), name=g_name or cid_name)
            w_ctx = VectorContainer(clip_grp.name)
            w_ctx.items = clip_grp.items
            return w_ctx

        if t == "g":
            gid = el.get("id") or "Layer"
            if target is root_dummy:
                base_layer = scene.layer(gid)
                layer_dst = make_clip_dst(base_layer, clip_attr[5:-1], gid) if has_valid_clip else base_layer
            else:
                if has_valid_clip:
                    layer_dst = make_clip_dst(target, clip_attr[5:-1], gid)
                else:
                    layer_dst = target.group(gid)
            for ch in el:
                walk(ch, layer_dst, cur_m, cur_style)
            return

        dst = make_clip_dst(target, clip_attr[5:-1], el.get("id") or clip_attr[5:-1]) if has_valid_clip else target
        if t == "use":
            href = el.get("href") or el.get("{http://www.w3.org/1999/xlink}href") or ""
            uid = href.lstrip("#")
            ref = defs_map.get(uid)
            if ref is not None:
                ux = float(el.get("x", 0))
                uy = float(el.get("y", 0))
                um = mat_mul(cur_m, mat_translate(ux, uy)) if (ux or uy) else cur_m
                walk(ref, dst, um, cur_style)
        elif t in ("path", "rect", "circle", "ellipse", "polygon", "polyline", "line"):
            segs = _elem_to_segs(el, strip_ns)
            if segs:
                fill_v = _resolve_paint(cur_style.get("fill", "#000000"))
                stroke_v = _resolve_paint(cur_style.get("stroke", "none"))
                sw = float(cur_style.get("stroke-width", 2.0))
                fr = cur_style.get("fill-rule", "nonzero")
                dst.add_shape(VectorShape(
                    segs=transform_segs(segs, cur_m),
                    fill=fill_v, stroke=stroke_v, stroke_width=sw,
                    linecap=cur_style.get("stroke-linecap", "round"),
                    linejoin=cur_style.get("stroke-linejoin", "round"),
                    fill_rule=fr,
                    name=el.get("id", ""),
                ))

    root_dummy = scene.layer("Layer_Default")
    for ch in root:
        walk(ch, root_dummy, mat_identity(), {})
    # Prune empty placeholder default layer if unused
    if not scene.layers["Layer_Default"].items:
        del scene.layers["Layer_Default"]
    return scene


def _elem_to_segs(el: ET.Element, strip_ns) -> list[Seg]:
    t = strip_ns(el.tag)
    if t == "path":
        return parse_svg_path_d(el.get("d", ""))
    if t == "rect":
        return _rect_segs(
            float(el.get("x", 0)), float(el.get("y", 0)),
            float(el.get("width", 0)), float(el.get("height", 0)),
            float(el.get("rx", 0)), float(el.get("ry", el.get("rx", 0))),
        )
    if t == "circle":
        return _ellipse_segs(float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("r", 0)), float(el.get("r", 0)))
    if t == "ellipse":
        return _ellipse_segs(float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("rx", 0)), float(el.get("ry", 0)))
    if t in ("polygon", "polyline"):
        nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)", el.get("points", ""))]
        pts = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
        return _poly_segs(pts, closed=(t == "polygon"))
    if t == "line":
        return [("M", (float(el.get("x1", 0)), float(el.get("y1", 0)))), ("L", (float(el.get("x2", 0)), float(el.get("y2", 0))))]
    return []
