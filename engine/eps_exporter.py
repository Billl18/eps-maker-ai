"""
Pure Vector EPS (EPSF-3.0) Exporter & Vector-Twin PNG Preview Renderer:
- Preserves exact floating-point Cubic Bezier curves (`curveto`) cleanly with ZERO polygon flattening.
- Supports solid opaque colors (#RRGGBB), even-odd compound cutouts (`eofill`), vector clipping (`clip`),
  round/butt/square caps & joins, dashed strokes, and multi-stop Linear/Radial Gradients (`shfill`).
- Renders exact high-resolution PNG previews via ReportLab vector twin + PyMuPDF (plus 2x2 tiled seam proof for patterns).
"""

from __future__ import annotations

import base64
import math
import re
import zlib
from xml.sax.saxutils import escape as _xml_escape
import xml.etree.ElementTree as ET
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from .artboard_trim import trim_scene_to_artboard
from .vector_dsl import ClipGroup, VectorGroup, VectorScene, VectorShape, hex_to_rgb01


def _ps_float(v: float) -> str:
    return f"{v:.3f}"


def _emit_ps_path(segs: list, h: float, lines: list[str]) -> None:
    lines.append("np")
    for op, vals in segs:
        if op == "M":
            lines.append(f"{_ps_float(vals[0])} {_ps_float(h - vals[1])} m")
        elif op == "L":
            lines.append(f"{_ps_float(vals[0])} {_ps_float(h - vals[1])} l")
        elif op == "C":
            x1, y1, x2, y2, x3, y3 = vals
            lines.append(
                f"{_ps_float(x1)} {_ps_float(h - y1)} "
                f"{_ps_float(x2)} {_ps_float(h - y2)} "
                f"{_ps_float(x3)} {_ps_float(h - y3)} c"
            )
        elif op == "Z":
            lines.append("cp")


def _ps_gradient_function(stops: list[tuple[float, str]]) -> str:
    """Build PostScript Type 2 (single stop pair) or Type 3 stitching function for arbitrary gradient stops."""
    st = sorted(stops, key=lambda it: it[0])
    if len(st) < 2:
        st = [(0.0, st[0][1]), (1.0, st[0][1])]

    def f2_dict(c0_hex: str, c1_hex: str) -> str:
        r0, g0, b0 = hex_to_rgb01(c0_hex)
        r1, g1, b1 = hex_to_rgb01(c1_hex)
        return (
            f"<< /FunctionType 2 /Domain [0 1] "
            f"/C0 [{r0:.4f} {g0:.4f} {b0:.4f}] "
            f"/C1 [{r1:.4f} {g1:.4f} {b1:.4f}] /N 1 >>"
        )

    if len(st) == 2 and abs(st[0][0]) < 1e-4 and abs(st[1][0] - 1.0) < 1e-4:
        return f2_dict(st[0][1], st[1][1])

    # Multi-stop stitching (clamp ends cleanly if needed)
    if st[0][0] > 0.0:
        st.insert(0, (0.0, st[0][1]))
    if st[-1][0] < 1.0:
        st.append((1.0, st[-1][1]))

    funcs = []
    bounds = []
    encodes = []
    for i in range(len(st) - 1):
        t0, c0 = st[i]
        t1, c1 = st[i + 1]
        if t1 <= t0:
            t1 = t0 + 1e-4
        funcs.append(f2_dict(c0, c1))
        if i > 0:
            bounds.append(f"{t0:.4f}")
        encodes.append("0 1")

    return (
        f"<< /FunctionType 3 /Domain [0 1] "
        f"/Functions [{' '.join(funcs)}] "
        f"/Bounds [{' '.join(bounds)}] "
        f"/Encode [{' '.join(encodes)}] >>"
    )


def _emit_ps_gradient_fill(grad: dict, h: float, lines: list[str]) -> None:
    fn_dict = _ps_gradient_function(grad["stops"])
    if grad["type"] == "linear":
        x0, y0 = _ps_float(grad["x0"]), _ps_float(h - grad["y0"])
        x1, y1 = _ps_float(grad["x1"]), _ps_float(h - grad["y1"])
        lines.append(
            f"<< /ShadingType 2 /ColorSpace /DeviceRGB /Coords [{x0} {y0} {x1} {y1}] "
            f"/Extend [true true] /Function {fn_dict} >> shfill"
        )
    elif grad["type"] == "radial":
        fx, fy = _ps_float(grad["fx"]), _ps_float(h - grad["fy"])
        cx, cy = _ps_float(grad["cx"]), _ps_float(h - grad["cy"])
        r = _ps_float(grad["r"])
        lines.append(
            f"<< /ShadingType 3 /ColorSpace /DeviceRGB /Coords [{fx} {fy} 0.000 {cx} {cy} {r}] "
            f"/Extend [true true] /Function {fn_dict} >> shfill"
        )


def _emit_ps_item(it, h: float, lines: list[str]) -> None:
    if isinstance(it, VectorGroup):
        lines.append(f"gs % === BeginGroup: {it.name} ===")
        for sub in it.items:
            _emit_ps_item(sub, h, lines)
        lines.append(f"gr % === EndGroup: {it.name} ===")
        return

    if isinstance(it, ClipGroup):
        lines.append(f"gs % ClipGroup: {it.name}")
        _emit_ps_path(it.clip_segs, h, lines)
        lines.append("eoclip np" if it.fill_rule == "evenodd" else "clip np")
        for sub in it.items:
            _emit_ps_item(sub, h, lines)
        lines.append("gr")
        return

    assert isinstance(it, VectorShape)
    if not it.segs:
        return

    cap_map = {"butt": 0, "round": 1, "square": 2}
    join_map = {"miter": 0, "round": 1, "bevel": 2}
    has_stroke = it.stroke is not None and it.stroke_width > 0

    # Keep solid fill + stroke as ONE single PostScript path so editors don't split them into 2 loose objects
    if isinstance(it.fill, str) and has_stroke:
        lines.append("gs")
        _emit_ps_path(it.segs, h, lines)
        r, g, b = hex_to_rgb01(it.fill)
        lines.append(f"gs {r:.4f} {g:.4f} {b:.4f} setrgbcolor " + ("ef" if it.fill_rule == "evenodd" else "f") + " gr")
        sr, sg, sb = hex_to_rgb01(it.stroke)
        lines.append(f"{sr:.4f} {sg:.4f} {sb:.4f} setrgbcolor")
        lines.append(f"{_ps_float(it.stroke_width)} setlinewidth")
        lines.append(f"{cap_map.get(it.linecap, 1)} setlinecap")
        lines.append(f"{join_map.get(it.linejoin, 1)} setlinejoin")
        if it.dasharray:
            arr = " ".join(_ps_float(v) for v in it.dasharray)
            lines.append(f"[{arr}] 0 setdash")
        lines.append("s")
        lines.append("gr")
        return

    if it.fill is not None:
        lines.append("gs")
        _emit_ps_path(it.segs, h, lines)
        if isinstance(it.fill, dict):
            lines.append("eoclip np" if it.fill_rule == "evenodd" else "clip np")
            _emit_ps_gradient_fill(it.fill, h, lines)
        else:
            r, g, b = hex_to_rgb01(it.fill)
            lines.append(f"{r:.4f} {g:.4f} {b:.4f} setrgbcolor")
            lines.append("ef" if it.fill_rule == "evenodd" else "f")
        lines.append("gr")

    if has_stroke:
        r, g, b = hex_to_rgb01(it.stroke)
        lines.append("gs")
        lines.append(f"{r:.4f} {g:.4f} {b:.4f} setrgbcolor")
        lines.append(f"{_ps_float(it.stroke_width)} setlinewidth")
        lines.append(f"{cap_map.get(it.linecap, 1)} setlinecap")
        lines.append(f"{join_map.get(it.linejoin, 1)} setlinejoin")
        if it.dasharray:
            arr = " ".join(_ps_float(v) for v in it.dasharray)
            lines.append(f"[{arr}] 0 setdash")
        _emit_ps_path(it.segs, h, lines)
        lines.append("s")
        lines.append("gr")


def _segs_to_svg_d(segs: list) -> str:
    parts: list[str] = []
    for op, vals in segs:
        if op == "M":
            parts.append(f"M {vals[0]:.3f} {vals[1]:.3f}")
        elif op == "L":
            parts.append(f"L {vals[0]:.3f} {vals[1]:.3f}")
        elif op == "C":
            x1, y1, x2, y2, x3, y3 = vals
            parts.append(f"C {x1:.3f} {y1:.3f} {x2:.3f} {y2:.3f} {x3:.3f} {y3:.3f}")
        elif op == "Z":
            parts.append("Z")
    return " ".join(parts)


def write_svg(scene: VectorScene, svg_path: Path) -> Path:
    """Export lossless 4K pt SVG with named <g> hierarchy, pure Cubic Bezier paths, and clipPaths."""
    w, h = scene.width, scene.height
    used_ids: set[str] = set()

    def unique_id(raw: str, fallback: str = "Item") -> str:
        base = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(raw or fallback)).strip("_.-") or fallback
        if not re.match(r"^[A-Za-z_]", base):
            base = f"G_{base}"
        cand = base
        idx = 2
        while cand in used_ids:
            cand = f"{base}_{idx}"
            idx += 1
        used_ids.add(cand)
        return cand

    grad_ids: dict[int, str] = {}
    grad_defs: list[str] = []
    clip_ids: dict[int, str] = {}
    clip_defs: list[str] = []

    def collect_defs(it) -> None:
        if isinstance(it, VectorGroup):
            for sub in it.items:
                collect_defs(sub)
        elif isinstance(it, ClipGroup):
            ck = id(it)
            if ck not in clip_ids:
                cid = unique_id(it.name or "Clip", "Clip")
                clip_ids[ck] = cid
                cd = _segs_to_svg_d(it.clip_segs)
                rule_attr = ' clip-rule="evenodd"' if it.fill_rule == "evenodd" else ""
                clip_defs.append(f'    <clipPath id="{cid}"><path d="{cd}"{rule_attr}/></clipPath>')
            for sub in it.items:
                collect_defs(sub)
        elif isinstance(it, VectorShape) and isinstance(it.fill, dict):
            gk = id(it.fill)
            if gk not in grad_ids:
                gid = unique_id(f"Grad_{len(grad_ids) + 1}", "Grad")
                grad_ids[gk] = gid
                stops_xml = "".join(
                    f'<stop offset="{t * 100.0:.2f}%" stop-color="{_xml_escape(col.upper())}"/>'
                    for t, col in sorted(it.fill["stops"], key=lambda s: s[0])
                )
                if it.fill["type"] == "linear":
                    grad_defs.append(
                        f'    <linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
                        f'x1="{it.fill["x0"]:.3f}" y1="{it.fill["y0"]:.3f}" '
                        f'x2="{it.fill["x1"]:.3f}" y2="{it.fill["y1"]:.3f}">{stops_xml}</linearGradient>'
                    )
                else:
                    grad_defs.append(
                        f'    <radialGradient id="{gid}" gradientUnits="userSpaceOnUse" '
                        f'cx="{it.fill["cx"]:.3f}" cy="{it.fill["cy"]:.3f}" r="{it.fill["r"]:.3f}" '
                        f'fx="{it.fill["fx"]:.3f}" fy="{it.fill["fy"]:.3f}">{stops_xml}</radialGradient>'
                    )

    for lyr in scene.ordered_layers():
        if not lyr.items:
            continue
        for it in lyr.items:
            collect_defs(it)

    is_pat_group = bool(scene.is_pattern)

    def emit_item(it, indent: str, out_lines: list[str]) -> None:
        if isinstance(it, VectorGroup):
            gid = unique_id(it.name or "Group", "Group")
            out_lines.append(f'{indent}<g id="{_xml_escape(gid)}">')
            for sub in it.items:
                emit_item(sub, indent + "  ", out_lines)
            out_lines.append(f"{indent}</g>")
            return

        if isinstance(it, ClipGroup):
            cid = clip_ids[id(it)]
            gid = unique_id(it.name or "ClipGroup", "ClipGroup")
            out_lines.append(f'{indent}<g id="{_xml_escape(gid)}" clip-path="url(#{cid})">')
            for sub in it.items:
                emit_item(sub, indent + "  ", out_lines)
            out_lines.append(f"{indent}</g>")
            return

        assert isinstance(it, VectorShape)
        if not it.segs:
            return
        d_str = _segs_to_svg_d(it.segs)
        attrs: list[str] = []
        if it.name:
            attrs.append(f'id="{_xml_escape(unique_id(it.name, "Path"))}"')
        attrs.append(f'd="{d_str}"')
        if it.fill is None:
            attrs.append('fill="none"')
        elif isinstance(it.fill, dict):
            attrs.append(f'fill="url(#{grad_ids[id(it.fill)]})"')
        else:
            attrs.append(f'fill="{_xml_escape(str(it.fill).upper())}"')
        if it.fill_rule == "evenodd" and it.fill is not None:
            attrs.append('fill-rule="evenodd"')

        if it.stroke is not None and it.stroke_width > 0:
            attrs.append(f'stroke="{_xml_escape(str(it.stroke).upper())}"')
            attrs.append(f'stroke-width="{it.stroke_width:.3f}"')
            if it.linecap:
                attrs.append(f'stroke-linecap="{_xml_escape(it.linecap)}"')
            if it.linejoin:
                attrs.append(f'stroke-linejoin="{_xml_escape(it.linejoin)}"')
            if it.dasharray:
                dash_str = " ".join(f"{v:.3f}" for v in it.dasharray)
                attrs.append(f'stroke-dasharray="{dash_str}"')
        else:
            attrs.append('stroke="none"')

        out_lines.append(f'{indent}<path {" ".join(attrs)}/>')

    svg_lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.3f} {h:.3f}" width="{int(round(w))}pt" height="{int(round(h))}pt">',
    ]
    if grad_defs or clip_defs:
        svg_lines.append("  <defs>")
        svg_lines.extend(grad_defs)
        svg_lines.extend(clip_defs)
        svg_lines.append("  </defs>")

    base_indent = "    " if is_pat_group else "  "
    if is_pat_group:
        svg_lines.append('  <g id="Pattern_Tile">')

    for lyr in scene.ordered_layers():
        if not lyr.items:
            continue
        lid = unique_id(lyr.name or "Layer", "Layer")
        svg_lines.append(f'{base_indent}<g id="{_xml_escape(lid)}">')
        for it in lyr.items:
            emit_item(it, base_indent + "  ", svg_lines)
        svg_lines.append(f"{base_indent}</g>")

    if is_pat_group:
        svg_lines.append("  </g>")
    svg_lines.append("</svg>")

    svg_text = "\n".join(svg_lines) + "\n"
    ET.fromstring(svg_text)
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(svg_text, encoding="utf-8")
    return svg_path


def write_eps(scene: VectorScene, eps_path: Path) -> Path:
    w, h = scene.width, scene.height
    wi, hi = int(math.ceil(w)), int(math.ceil(h))
    lines = [
        "%!PS-Adobe-3.1 EPSF-3.0",
        f"%%BoundingBox: 0 0 {wi} {hi}",
        f"%%HiResBoundingBox: 0.000 0.000 {_ps_float(w)} {_ps_float(h)}",
        f"%%CropBox: 0 0 {wi} {hi}",
        "%%LanguageLevel: 2",
        "%%DocumentData: Clean7Bit",
        f"%%Title: {scene.name}",
        "%%Creator: Vector-Generator-AI Pure Vector Engine",
        "%AI9_PrintingDataBegin",
        "% DocumentUnits: pt",
        "% TargetResolution: 300 PPI",
        f"% ArtboardSizePt: {wi} x {hi} pt",
        "%%EndComments",
        "%%BeginProlog",
        "/np {newpath} bind def",
        "/m {moveto} bind def",
        "/l {lineto} bind def",
        "/c {curveto} bind def",
        "/cp {closepath} bind def",
        "/f {fill} bind def",
        "/ef {eofill} bind def",
        "/s {stroke} bind def",
        "/gs {gsave} bind def",
        "/gr {grestore} bind def",
        "%%EndProlog",
    ]

    for lyr in scene.ordered_layers():
        if not lyr.items:
            continue
        lines.append(f"gs % === Layer: {lyr.name} ===")
        for it in lyr.items:
            _emit_ps_item(it, h, lines)
        lines.append("gr")

    lines.extend(["showpage", "%%EOF", "%AI9_PrintingDataEnd"])
    lines.extend(_build_ai9_private_block(scene))
    eps_path.parent.mkdir(parents=True, exist_ok=True)
    eps_path.write_text("\n".join(lines) + "\n", encoding="ascii", errors="strict")
    return eps_path


def _ps_str(s: str) -> str:
    s_ascii = str(s or "Group").encode("ascii", "replace").decode("ascii")
    return "(" + s_ascii.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"


def _xml_uid(s: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(s or "Item")).strip("_")
    return cleaned or "Item"


def _rgb_to_cmyk(r: float, g: float, b: float) -> tuple[float, float, float, float]:
    k = 1.0 - max(r, g, b)
    if k >= 0.9999:
        return (0.0, 0.0, 0.0, 1.0)
    c = (1.0 - r - k) / (1.0 - k)
    m = (1.0 - g - k) / (1.0 - k)
    y = (1.0 - b - k) / (1.0 - k)
    return (max(0.0, min(1.0, c)), max(0.0, min(1.0, m)), max(0.0, min(1.0, y)), max(0.0, min(1.0, k)))


def _split_subpaths(segs: list) -> list[tuple[list, bool]]:
    subpaths: list[tuple[list, bool]] = []
    cur: list = []
    closed = False
    for op, vals in segs:
        if op == "M":
            if cur:
                subpaths.append((cur, closed))
            cur = [("M", vals)]
            closed = False
        elif op == "Z":
            closed = True
        else:
            cur.append((op, vals))
    if cur:
        subpaths.append((cur, closed))
    return subpaths


def _emit_ai_path_ops(segs: list, h: float, lines: list[str]) -> None:
    for op, vals in segs:
        if op == "M":
            lines.append(f"{_ps_float(vals[0])} {_ps_float(h - vals[1])} m")
        elif op == "L":
            lines.append(f"{_ps_float(vals[0])} {_ps_float(h - vals[1])} L")
        elif op == "C":
            x1, y1, x2, y2, x3, y3 = vals
            lines.append(
                f"{_ps_float(x1)} {_ps_float(h - y1)} "
                f"{_ps_float(x2)} {_ps_float(h - y2)} "
                f"{_ps_float(x3)} {_ps_float(h - y3)} C"
            )


def _sample_gradient_lut(stops: list[tuple[float, str]]) -> list[str]:
    st = sorted(stops, key=lambda s: s[0])
    if len(st) < 2:
        st = [(0.0, st[0][1]), (1.0, st[0][1])]
    n_samples = 128
    chans: list[list[int]] = [[] for _ in range(7)]  # C M Y K R G B
    for i in range(n_samples):
        u = i / float(n_samples - 1)
        if u <= st[0][0]:
            r, g, b = hex_to_rgb01(st[0][1])
        elif u >= st[-1][0]:
            r, g, b = hex_to_rgb01(st[-1][1])
        else:
            r, g, b = hex_to_rgb01(st[-1][1])
            for j in range(len(st) - 1):
                t0, h0 = st[j]
                t1, h1 = st[j + 1]
                if t0 <= u <= t1:
                    frac = 0.0 if t1 <= t0 else (u - t0) / (t1 - t0)
                    r0, g0, b0 = hex_to_rgb01(h0)
                    r1, g1, b1 = hex_to_rgb01(h1)
                    r = r0 + (r1 - r0) * frac
                    g = g0 + (g1 - g0) * frac
                    b = b0 + (b1 - b0) * frac
                    break
        c, m, y, k = _rgb_to_cmyk(r, g, b)
        for ci, val in enumerate((c, m, y, k, r, g, b)):
            chans[ci].append(int(round(max(0.0, min(1.0, val)) * 255)))
    return [bytes(ch).hex().upper() for ch in chans]


def _collect_ai_gradients(scene: VectorScene) -> tuple[dict[int, str], list[str]]:
    grad_names: dict[int, str] = {}
    grad_defs: list[str] = []

    def visit(it):
        if isinstance(it, (VectorGroup, ClipGroup)):
            for sub in it.items:
                visit(sub)
        elif isinstance(it, VectorShape) and isinstance(it.fill, dict):
            key = id(it.fill)
            if key in grad_names:
                return
            gname = f"EPSGrad_{len(grad_names) + 1}"
            grad_names[key] = gname
            gtype = 0 if it.fill["type"] == "linear" else 1
            st = sorted(it.fill["stops"], key=lambda s: s[0], reverse=True)
            grad_defs.append(f"%AI5_BeginGradient: ({gname})")
            grad_defs.append(f"({gname}) {gtype} {len(st)} Bd")
            grad_defs.append("[")
            for hx in _sample_gradient_lut(it.fill["stops"]):
                grad_defs.append("<")
                grad_defs.append(hx)
                grad_defs.append(">")
            grad_defs.append("4 %_Br")
            grad_defs.append("[")
            for t_val, col_hex in st:
                r, g, b = hex_to_rgb01(col_hex)
                c, m, y, k = _rgb_to_cmyk(r, g, b)
                grad_defs.append(
                    f"{c:.4f} {m:.4f} {y:.4f} {k:.4f} {r:.4f} {g:.4f} {b:.4f} 2 1 6 50 {t_val * 100.0:.3f} %_BS"
                )
            grad_defs.append("BD")
            grad_defs.append("%AI5_EndGradient")

    for lyr in scene.ordered_layers():
        for it in lyr.items:
            visit(it)
    return grad_names, grad_defs


def _emit_ai_item(it, h: float, lines: list[str], grad_names: dict[int, str], uid_counts: dict[str, int]) -> None:
    def unique_uid(raw_name: str) -> str:
        base = _xml_uid(raw_name)
        cnt = uid_counts.get(base, 0) + 1
        uid_counts[base] = cnt
        return base if cnt == 1 else f"{base}_{cnt}"

    if isinstance(it, VectorGroup):
        lines.append("0 Ae")
        lines.append("u")
        for sub in it.items:
            _emit_ai_item(sub, h, lines, grad_names, uid_counts)
        lines.append("U")
        uid = unique_uid(it.name or "Group")
        lines.append("%_/ArtDictionary :")
        lines.append(f"%_/XMLUID : {_ps_str(uid)} ; (AI10_ArtUID) ,")
        lines.append("%_;")
        lines.append("%_")
        lines.append("9 () XW")
        return

    if isinstance(it, ClipGroup):
        lines.append("0 Ae")
        lines.append("u")
        lines.append("q")
        for subp, _ in _split_subpaths(it.clip_segs):
            _emit_ai_path_ops(subp, h, lines)
            lines.append("h")
        lines.append("W*" if it.fill_rule == "evenodd" else "W")
        lines.append("n")
        for sub in it.items:
            _emit_ai_item(sub, h, lines, grad_names, uid_counts)
        lines.append("Q")
        lines.append("U")
        lines.append("9 () XW")
        return

    assert isinstance(it, VectorShape)
    if not it.segs:
        return
    subpaths = _split_subpaths(it.segs)
    if not subpaths:
        return

    cap_map = {"butt": 0, "round": 1, "square": 2}
    join_map = {"miter": 0, "round": 1, "bevel": 2}
    has_fill = it.fill is not None
    has_stroke = it.stroke is not None and it.stroke_width > 0
    is_grad = isinstance(it.fill, dict)

    def emit_style_lines() -> None:
        lines.append("1 Ap")
        if has_fill and not is_grad:
            r, g, b = hex_to_rgb01(it.fill)
            c, m, y, k = _rgb_to_cmyk(r, g, b)
            lines.append("0 O")
            lines.append(f"{c:.4f} {m:.4f} {y:.4f} {k:.4f} {r:.4f} {g:.4f} {b:.4f} Xa")
        if has_stroke:
            sr, sg, sb = hex_to_rgb01(it.stroke)
            sc, sm, sy, sk = _rgb_to_cmyk(sr, sg, sb)
            lines.append("0 R")
            lines.append(f"{sc:.4f} {sm:.4f} {sy:.4f} {sk:.4f} {sr:.4f} {sg:.4f} {sb:.4f} XA")
            dash = " ".join(_ps_float(v) for v in it.dasharray) if it.dasharray else ""
            lines.append(
                f"{cap_map.get(it.linecap, 1)} J {join_map.get(it.linejoin, 1)} j "
                f"{_ps_float(it.stroke_width)} w 10 M [{dash}]0 d"
            )
        lines.append("1 XR" if it.fill_rule == "evenodd" else "0 XR")

    def paint_op(closed: bool) -> str:
        if has_fill and has_stroke and not is_grad:
            return "b" if closed else "B"
        if has_fill:
            return "f" if closed else "F"
        return "s" if closed else "S"

    if len(subpaths) > 1:
        lines.append("0 Ae")
        lines.append("*u")
        emit_style_lines()
        for sp, closed in subpaths:
            _emit_ai_path_ops(sp, h, lines)
            lines.append(paint_op(closed))
        lines.append("*U")
    else:
        sp, closed = subpaths[0]
        if is_grad:
            gname = grad_names[id(it.fill)]
            if it.fill["type"] == "linear":
                x0, y0 = it.fill["x0"], h - it.fill["y0"]
                x1, y1 = it.fill["x1"], h - it.fill["y1"]
                ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
                glen = max(1.0, math.hypot(x1 - x0, y1 - y0))
                ox, oy = x0, y0
            else:
                ox, oy = it.fill["fx"], h - it.fill["fy"]
                ang = 0.0
                glen = max(1.0, it.fill["r"])
            lines.append("Bb")
            lines.append(f"1 ({gname}) {_ps_float(ox)} {_ps_float(oy)} {ang:.3f} {glen:.3f} 1 0 0 1 0 0 1 Bg")
            _emit_ai_path_ops(sp, h, lines)
            lines.append("f" if closed else "F")
            lines.append("0 BB")
            if has_stroke:
                emit_style_lines()
                _emit_ai_path_ops(sp, h, lines)
                lines.append("s" if closed else "S")
        else:
            emit_style_lines()
            _emit_ai_path_ops(sp, h, lines)
            lines.append(paint_op(closed))

    if it.name:
        uid = unique_uid(it.name)
        lines.append("%_/ArtDictionary :")
        lines.append(f"%_/XMLUID : {_ps_str(uid)} ; (AI10_ArtUID) ,")
        lines.append("%_;")
        lines.append("%_")


def _build_ai9_private_block(scene: VectorScene) -> list[str]:
    """Emit standard zlib+ASCII85 %AI9_DataStream so Affinity, VectorCraft, & Illustrator read named Layers & Groups."""
    w, h = scene.width, scene.height
    wi, hi = int(math.ceil(w)), int(math.ceil(h))
    non_empty_layers = [lyr for lyr in scene.ordered_layers() if lyr.items]
    grad_names, grad_defs = _collect_ai_gradients(scene)
    uid_counts: dict[str, int] = {}

    ai: list[str] = [
        f"%%BoundingBox: 0 0 {wi} {hi}",
        f"%%HiResBoundingBox: 0.000 0.000 {_ps_float(w)} {_ps_float(h)}",
        "%%DocumentProcessColors: Cyan Magenta Yellow Black",
        "%AI5_FileFormat 13.0",
        "%AI3_ColorUsage: Color",
        "%AI7_ImageSettings: 0",
        "%AI5_ArtSize: 14400 14400",
        "%AI5_RulerUnits: 6",
        "%AI9_ColorModel: 1",
        "%AI5_ArtFlags: 0 0 0 1 0 0 1 0 0",
        "%AI5_TargetResolution: 300",
        f"%AI5_NumLayers: {len(non_empty_layers)}",
        "%%EndComments",
        "%%BeginProlog",
        "%%EndProlog",
        "%%BeginSetup",
    ]
    ai.extend(grad_defs)
    ai.append("%%EndSetup")

    layer_rgb_tags = [(79, 128, 255), (255, 79, 79), (79, 255, 79), (255, 159, 67), (168, 85, 247)]
    for idx, lyr in enumerate(non_empty_layers):
        tr, tg, tb = layer_rgb_tags[idx % len(layer_rgb_tags)]
        ai.extend([
            "%AI5_BeginLayer",
            f"1 1 1 1 0 0 1 1 {tr} {tg} {tb} 0 50 0 Lb",
            f"{_ps_str(lyr.name)} Ln",
            "0 AE",
            "%_/ArtDictionary :",
            f"%_/XMLUID : {_ps_str(_xml_uid(lyr.name))} ; (AI10_ArtUID) ,",
            "%_;",
            "%_",
        ])
        for it in lyr.items:
            _emit_ai_item(it, h, ai, grad_names, uid_counts)
        ai.extend(["LB", "%AI5_EndLayer--"])

    ai.extend(["%%PageTrailer", "gsave annotatepage grestore showpage", "%%Trailer", "%%EOF"])

    compressed = zlib.compress(("\r\n".join(ai) + "\r\n").encode("ascii", "replace"), level=6)
    a85 = base64.a85encode(compressed, adobe=False).decode("ascii")
    wrapped_a85 = ["%" + a85[i:i + 100] for i in range(0, len(a85), 100)]
    if wrapped_a85:
        wrapped_a85[-1] += "~>"
    else:
        wrapped_a85.append("%~>")

    out = [
        "userdict /AI9_read_buffer 256 string put",
        "userdict begin",
        "/ai9_skip_data",
        "{",
        "\tmark",
        "\t{",
        "\t\tcurrentfile AI9_read_buffer { readline } stopped",
        "\t\t{}",
        "\t\t{",
        "\t\t\tnot { exit } if",
        "\t\t\t(%AI9_PrivateDataEnd) eq { exit } if",
        "\t\t} ifelse",
        "\t} loop",
        "\tcleartomark",
        "} def",
        "end",
        "userdict /ai9_skip_data get exec",
        "%AI9_PrivateDataBegin",
        "%!PS-Adobe-3.0 EPSF-3.0",
        "%%Creator: Adobe Illustrator(R) 17.0",
        "%%AI8_CreatorVersion: 22.0.1",
        f"%%Title: {_ps_str(scene.name + '.eps')}",
        "%%Canvassize: 16383",
        "%AI9_DataStream",
    ]
    out.extend(wrapped_a85)
    out.append("%AI9_PrivateDataEnd")
    return out


def _emit_rl_path(c: canvas.Canvas, segs: list, h: float):
    p = c.beginPath()
    for op, vals in segs:
        if op == "M":
            p.moveTo(vals[0], h - vals[1])
        elif op == "L":
            p.lineTo(vals[0], h - vals[1])
        elif op == "C":
            x1, y1, x2, y2, x3, y3 = vals
            p.curveTo(x1, h - y1, x2, h - y2, x3, h - y3)
        elif op == "Z":
            p.close()
    return p


def _emit_rl_item(c: canvas.Canvas, it, h: float) -> None:
    if isinstance(it, VectorGroup):
        c.saveState()
        for sub in it.items:
            _emit_rl_item(c, sub, h)
        c.restoreState()
        return

    if isinstance(it, ClipGroup):
        c.saveState()
        p = _emit_rl_path(c, it.clip_segs, h)
        c.clipPath(p, stroke=0, fill=0, fillMode=0 if it.fill_rule == "evenodd" else 1)
        for sub in it.items:
            _emit_rl_item(c, sub, h)
        c.restoreState()
        return

    assert isinstance(it, VectorShape)
    if not it.segs:
        return
    p = _emit_rl_path(c, it.segs, h)

    if it.fill is not None:
        c.saveState()
        if isinstance(it.fill, dict):
            c.clipPath(p, stroke=0, fill=0, fillMode=0 if it.fill_rule == "evenodd" else 1)
            st = sorted(it.fill["stops"], key=lambda s: s[0])
            rl_cols = [colors.HexColor(col) for _, col in st]
            rl_pos = [t for t, _ in st]
            if it.fill["type"] == "linear":
                c.linearGradient(
                    it.fill["x0"], h - it.fill["y0"],
                    it.fill["x1"], h - it.fill["y1"],
                    rl_cols, rl_pos, extend=True
                )
            elif it.fill["type"] == "radial":
                c.radialGradient(
                    it.fill["cx"], h - it.fill["cy"],
                    it.fill["r"],
                    rl_cols, rl_pos, extend=True
                )
        else:
            c.setFillColor(colors.HexColor(it.fill))
            c.drawPath(p, stroke=0, fill=1, fillMode=0 if it.fill_rule == "evenodd" else 1)
        c.restoreState()

    if it.stroke is not None and it.stroke_width > 0:
        cap_map = {"butt": 0, "round": 1, "square": 2}
        join_map = {"miter": 0, "round": 1, "bevel": 2}
        c.saveState()
        c.setStrokeColor(colors.HexColor(it.stroke))
        c.setLineWidth(it.stroke_width)
        c.setLineCap(cap_map.get(it.linecap, 1))
        c.setLineJoin(join_map.get(it.linejoin, 1))
        if it.dasharray:
            c.setDash(it.dasharray, 0)
        c.drawPath(p, stroke=1, fill=0)
        c.restoreState()


def _srgb_icc_bytes() -> bytes | None:
    try:
        from PIL import ImageCms
        return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    except Exception:
        return None


def _compute_magnific_scale(w: float, h: float, target_long: float = 4000.0) -> float:
    scale = max(target_long / max(w, h), 2048.0 / max(1.0, min(w, h)))
    max_side_cap = 9800.0 / max(w, h)
    max_mp_cap = math.sqrt(95_000_000.0 / max(1.0, w * h))
    return min(scale, max_side_cap, max_mp_cap)


def render_preview_jpg(
    scene: VectorScene,
    preview_jpg: Path,
    tiled_proof_png: Path | None = None,
    target_px: float = 4000.0,
    ppi: int = 300,
    min_bytes: int = 1_572_864,
) -> Path:
    """Render exact geometric PDF vector twin into Magnific-compliant sRGB JPEG (2000-10000px, >= 1.5MB, 300 PPI)."""
    w, h = scene.width, scene.height
    tmp_pdf = preview_jpg.with_suffix(".twin.pdf")
    tmp_pdf.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(tmp_pdf), pagesize=(w, h))
    c.saveState()
    clip_box = c.beginPath()
    clip_box.rect(0, 0, w, h)
    c.clipPath(clip_box, stroke=0, fill=0)

    for lyr in scene.ordered_layers():
        for it in lyr.items:
            _emit_rl_item(c, it, h)

    c.restoreState()
    c.showPage()
    c.save()

    icc = _srgb_icc_bytes()
    doc = fitz.open(str(tmp_pdf))
    base_scale = _compute_magnific_scale(w, h, target_px)
    first_img = None

    for mult, qual in ((1.0, 98), (1.35, 100), (1.75, 100), (2.25, 100)):
        scale = min(base_scale * mult, 9800.0 / max(w, h), math.sqrt(95_000_000.0 / max(1.0, w * h)))
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        if first_img is None:
            first_img = img
        save_kw = {"format": "JPEG", "quality": qual, "subsampling": 0, "dpi": (ppi, ppi)}
        if icc:
            save_kw["icc_profile"] = icc
        img.save(preview_jpg, **save_kw)
        if preview_jpg.stat().st_size >= min_bytes:
            break

    doc.close()
    tmp_pdf.unlink(missing_ok=True)

    if scene.is_pattern and tiled_proof_png is not None and first_img is not None:
        tile = first_img.resize((900, int(round(900 * first_img.height / max(1, first_img.width)))), Image.Resampling.LANCZOS)
        tw, th = tile.size
        proof = Image.new("RGB", (tw * 2, th * 2))
        proof.paste(tile, (0, 0))
        proof.paste(tile, (tw, 0))
        proof.paste(tile, (0, th))
        proof.paste(tile, (tw, th))
        tiled_proof_png.parent.mkdir(parents=True, exist_ok=True)
        proof.save(tiled_proof_png, "PNG", dpi=(ppi, ppi))
        print(f"[ok] 2x2 seamless tile proof written: {tiled_proof_png}")

    return preview_jpg


def render_preview_png(
    scene: VectorScene,
    preview_png: Path,
    tiled_proof_png: Path | None = None,
    target_px: float = 3840.0,
    ppi: int = 300,
) -> Path:
    """Backward-compatible wrapper: if given .jpg writes Magnific JPEG; if .png writes crisp PNG."""
    if preview_png.suffix.lower() in (".jpg", ".jpeg"):
        return render_preview_jpg(scene, preview_png, tiled_proof_png=tiled_proof_png, target_px=target_px, ppi=ppi)
    jpg_tmp = preview_png.with_suffix(".tmp_prev.jpg")
    render_preview_jpg(scene, jpg_tmp, tiled_proof_png=tiled_proof_png, target_px=target_px, ppi=ppi)
    with Image.open(jpg_tmp) as im:
        im.save(preview_png, "PNG", dpi=(ppi, ppi))
    jpg_tmp.unlink(missing_ok=True)
    return preview_png


def export_eps_and_preview(
    scene: VectorScene,
    out_dir: str | Path,
    slug: str | None = None,
    tiled_proof_path: str | Path | None = None,
    strict_min_shapes: int = 12,
    enforce_4k_pt: bool = True,
) -> tuple[Path, Path]:
    """Validate Magnific-compatible pure vector compliance, export twin .svg + .eps + .jpg preview (same stem)."""
    scene.validate(strict_min_shapes=strict_min_shapes)
    if enforce_4k_pt:
        scene.ensure_4k_pt(3840.0)
    trim_scene_to_artboard(scene)
    shapes, curves = scene.count_primitives()

    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    name_slug = (slug or scene.name).strip().lower().replace(" ", "_")

    svg_file = write_svg(scene, out_p / f"{name_slug}.svg")
    eps_file = write_eps(scene, out_p / f"{name_slug}.eps")
    prev_file = out_p / f"{name_slug}.jpg"
    proof_p = Path(tiled_proof_path) if tiled_proof_path else (out_p.parent / f"{name_slug}_tiled_proof.png" if scene.is_pattern else None)
    render_preview_jpg(scene, prev_file, tiled_proof_png=proof_p, target_px=4000.0, ppi=300)

    eps_bytes = eps_file.stat().st_size
    jpg_bytes = prev_file.stat().st_size
    with Image.open(prev_file) as im:
        pw, ph = im.size
        dpi_info = im.info.get("dpi", (300, 300))
        thumb_copy = im.copy()
        thumb_copy.thumbnail((800, 800), Image.Resampling.LANCZOS)
        mesin_thumb = out_p.parent / f"{name_slug}_mesin_thumb.png"
        thumb_copy.save(mesin_thumb, "PNG", optimize=True)

    if eps_bytes < 524_288:
        print(
            f"[warn] EPS size {eps_bytes / 1024:.1f} KB < 0.5 MB Magnific minimum! "
            f"Perkaya detail vektor / gabung jadi pack set agar >= 0.5 MB."
        )
    if jpg_bytes < 1_572_864:
        print(
            f"[warn] JPG preview size {jpg_bytes / 1024 / 1024:.2f} MB < 1.5 MB Magnific minimum!"
        )

    print(
        f"[ok] Exported 3 files: {svg_file.name} ({svg_file.stat().st_size}B), "
        f"{eps_file.name} ({eps_bytes / 1024:.1f}KB), {prev_file.name} ({jpg_bytes / 1024 / 1024:.2f}MB) | "
        f"artboard={int(round(scene.width))}x{int(round(scene.height))}pt | "
        f"preview={pw}x{ph}px @ {int(round(dpi_info[0]))} PPI | "
        f"shapes={shapes} | cubic_beziers={curves}"
    )
    return eps_file, prev_file


export_vector_and_preview = export_eps_and_preview
