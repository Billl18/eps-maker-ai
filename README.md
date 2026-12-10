# EPS Maker AI — Pure-Vector Commercial `.eps` Generator

A lightweight, token-saving Python vector engine and autonomous workflow built for **Google Gemini Web App ("Tugas" Mode)** and **Ubuntu Linux** containers. It outputs strict Microstock-ready **`EPSF-3.0` pure PostScript vectors** with full Cubic Bézier fidelity, multi-tone cel-shading, opaque PostScript `shfill` gradients, toroidal seamless patterns, and Z-sorted 30° isometric scenes.

## Why Use This Engine Instead of Raw SVG Strings?
- **Saves Tokens Dramatically**: Generate 100–500+ rich vector paths using compact `Motif` classes, `SeamlessTile` 9-way wrapping, `IsoScene` Z-sorting, and `radial_repeat` symmetry (~40–80 lines of Python instead of hundreds of verbose SVG tags).
- **Full Cubic Bézier Precision (Zero Over-Simplification)**: Native `PathBuilder` (`M`, `L`, `C`, `S`, `Q`, `A`, `Z`) plus Catmull-Rom smooth splines supporting `(x, y, "corner")` crisp cusps.
- **Automated Microstock Anti-Reject Checks**: Blocks `<image>` raster bitmaps, `opacity < 1` / `rgba` transparency traps, Gaussian blur filters, raw unoutlined `<text>` tags, and low-detail `< 12` primitive AI-slop.
- **4K `pt` & `300 PPI` Default Standard**: Any aspect ratio (`VectorScene.from_ratio("16:9")`, `"1:1"`, `"9:16"`, `"4:5"`, etc. or custom units) automatically exports to a pure-vector **4K (`3840 pt` long-edge)** dual-stream EPS (`EPSF-3.0` + `%AI9_DataStream` named Layers & `VectorGroup` hierarchy) and renders a local **4K (`3840 px` long-edge) @ `300 PPI`** PNG preview for visual QA.
- **Direct `.eps` Drive Upload (No ZIP, No Extra Subfolders)**: Builds cleanly into `output/<slug>/` (`<slug>.eps` + `<slug>_preview.png` for QA), then uploads only `<slug>.eps` directly into `EPS Maker AI / Hasil EPS / <Hari>, DD-MM-YYYY/`.

## Repository Structure
- `engine/`
  - `svg_path.py`: Precision SVG path parser (`M/L/H/V/C/S/Q/T/A/Z`), 2D affine transforms on Bezier control handles, and `smooth_bezier_spline` with corner cusps.
  - `vector_dsl.py`: `VectorScene`, `Motif`, `PathBuilder`, `SeamlessTile`, `IsoScene`, `cel_palette`, `linear_gradient`, `radial_gradient`, `radial_repeat`, `mirror_x`/`mirror_y`, `text_outline` (`fontTools`), and `parse_svg_string`.
  - `eps_exporter.py`: Native `EPSF-3.0` emitter (`curveto`, `eofill`, `clip`, PostScript Type 2/3 `shfill`) + vector-twin PNG & `2x2` tiled proof generator.
- `scripts/`
  - `setup.sh`: PEP-668 safe dependency installer (`reportlab`, `pymupdf`, `fonttools`, `pillow`, `numpy`).
  - `run_eps.py`: Single-command runner for `work/eps_job.py` or clean `.svg -> .eps` conversion + Ghostscript & 2-file deliverable verification.
- `fonts/`: Bundled offline OFL fonts (`Fredoka-Bold.ttf`, `Nunito-Bold.ttf`) for pure-vector `text_outline` badges/typography.
- `skill/`: Modular rules for Bézier craft, seamless patterns, isometric illustrations, Drive automation, and WIB scheduling.

## Quick Setup & Run
```bash
bash scripts/setup.sh
python3 scripts/run_eps.py work/eps_job.py
```

### Converting a Clean SVG Directly
```bash
python3 scripts/run_eps.py work/artwork.svg --out-dir output/my_design --slug my_design
```

## Example: Detailed Bézier Leaf & Flower Motif + Toroidal Pattern
```python
from engine import VectorScene, Motif, PathBuilder, SeamlessTile, cel_palette, export_eps_and_preview

SLUG = "botanical_blossom"
OUT_DIR = f"output/{SLUG}"

def build():
    scene = VectorScene(1000, 1000, name=SLUG, is_pattern=True)
    tile = SeamlessTile(scene, bg_color="#FDF8F2")

    pal = cel_palette("#E11D48")
    flower = Motif("Blossom")
    petal = PathBuilder().smooth([
        (0, 0, "corner"), (42, -55), (26, -135), (0, -160, "corner"), (-26, -135), (-42, -55)
    ], closed=True, tension=0.35).build()

    for i in range(6):
        rot = i * 60
        m = Motif("Petal")
        m.path(petal, fill=pal["base"], stroke=pal["outline"], stroke_width=2.5)
        flower.add_motif(m, rot_deg=rot)
    flower.circle(0, 0, 26, fill="#F59E0B", stroke=pal["outline"], stroke_width=2.5)

    tile.place_half_drop(tile.main_layer, flower, cols=2, rows=2, scale=0.9, jitter_rot=12, seed=5)
    return export_eps_and_preview(scene, out_dir=OUT_DIR, slug=SLUG, tiled_proof_path=f"work/{SLUG}_tiled_proof.png")
```
