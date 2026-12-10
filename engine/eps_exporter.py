"""
Pure Vector EPS (EPSF-3.0) Exporter & Vector-Twin PNG Preview Renderer:
- Preserves exact floating-point Cubic Bezier curves (`curveto`) cleanly with ZERO polygon flattening.
- Supports solid opaque colors (#RRGGBB), even-odd compound cutouts (`eofill`), vector clipping (`clip`),
  round/butt/square caps & joins, dashed strokes, and multi-stop Linear/Radial Gradients (`shfill`).
- Renders exact high-resolution PNG previews via ReportLab vector twin + PyMuPDF (plus 2x2 tiled seam proof for patterns).
"""

from __future__ import annotations

import math
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
from reportlab.lib import colors
from reportlab.pdfgen import canvas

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


def write_eps(scene: VectorScene, eps_path: Path) -> Path:
    w, h = scene.width, scene.height
    wi, hi = int(math.ceil(w)), int(math.ceil(h))
    lines = [
        "%!PS-Adobe-3.0 EPSF-3.0",
        f"%%BoundingBox: 0 0 {wi} {hi}",
        f"%%HiResBoundingBox: 0.000 0.000 {_ps_float(w)} {_ps_float(h)}",
        "%%LanguageLevel: 2",
        "%%DocumentData: Clean7Bit",
        f"%%Title: {scene.name}",
        "%%Creator: EPS-Maker-AI Pure Vector Engine",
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
        "gs",
        # Clip cleanly to artboard boundary [0..W, 0..H]
        f"np 0 0 m {_ps_float(w)} 0 l {_ps_float(w)} {_ps_float(h)} l 0 {_ps_float(h)} l cp clip np",
    ]

    for lyr in scene.ordered_layers():
        if not lyr.items:
            continue
        lines.append(f"gs % === Layer: {lyr.name} ===")
        for it in lyr.items:
            _emit_ps_item(it, h, lines)
        lines.append("gr")

    lines.extend(["gr", "showpage", "%%EOF"])
    eps_path.parent.mkdir(parents=True, exist_ok=True)
    eps_path.write_text("\n".join(lines) + "\n", encoding="ascii", errors="strict")
    return eps_path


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


def render_preview_png(
    scene: VectorScene,
    preview_png: Path,
    tiled_proof_png: Path | None = None,
    target_px: float = 3840.0,
    ppi: int = 300,
) -> Path:
    """Render exact geometric PDF vector twin via ReportLab -> PyMuPDF into crisp 4K 300-PPI PNG preview."""
    w, h = scene.width, scene.height
    tmp_pdf = preview_png.with_suffix(".twin.pdf")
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

    doc = fitz.open(str(tmp_pdf))
    # Guarantee 4K pixel resolution (long edge = 3840px) tagged at 300 PPI
    scale = target_px / max(w, h)
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img.save(preview_png, "PNG", dpi=(ppi, ppi))
    doc.close()
    tmp_pdf.unlink(missing_ok=True)

    if scene.is_pattern and tiled_proof_png is not None:
        tile = img.resize((900, int(round(900 * img.height / max(1, img.width)))), Image.Resampling.LANCZOS)
        tw, th = tile.size
        proof = Image.new("RGB", (tw * 2, th * 2))
        proof.paste(tile, (0, 0))
        proof.paste(tile, (tw, 0))
        proof.paste(tile, (0, th))
        proof.paste(tile, (tw, th))
        tiled_proof_png.parent.mkdir(parents=True, exist_ok=True)
        proof.save(tiled_proof_png, "PNG", dpi=(ppi, ppi))
        print(f"[ok] 2x2 seamless tile proof written: {tiled_proof_png}")

    return preview_png


def export_eps_and_preview(
    scene: VectorScene,
    out_dir: str | Path,
    slug: str | None = None,
    tiled_proof_path: str | Path | None = None,
    strict_min_shapes: int = 12,
    enforce_4k_pt: bool = True,
) -> tuple[Path, Path]:
    """Validate microstock compliance, enforce 4K pt + 300 PPI standard, export .eps and PNG thumbnail."""
    scene.validate(strict_min_shapes=strict_min_shapes)
    if enforce_4k_pt:
        scene.ensure_4k_pt(3840.0)
    shapes, curves = scene.count_primitives()

    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    name_slug = (slug or scene.name).strip().lower().replace(" ", "_")

    eps_file = write_eps(scene, out_p / f"{name_slug}.eps")
    prev_file = out_p / f"{name_slug}_preview.png"
    proof_p = Path(tiled_proof_path) if tiled_proof_path else (out_p.parent / f"{name_slug}_tiled_proof.png" if scene.is_pattern else None)
    render_preview_png(scene, prev_file, tiled_proof_png=proof_p, target_px=3840.0, ppi=300)

    with Image.open(prev_file) as im:
        pw, ph = im.size
        dpi_info = im.info.get("dpi", (300, 300))

    print(
        f"[ok] Exported EPS: {eps_file} ({eps_file.stat().st_size} bytes) | "
        f"artboard={int(round(scene.width))}x{int(round(scene.height))}pt | "
        f"preview={pw}x{ph}px @ {int(round(dpi_info[0]))} PPI | "
        f"shapes={shapes} | cubic_beziers={curves}"
    )
    return eps_file, prev_file
