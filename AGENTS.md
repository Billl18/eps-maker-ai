# Vector Generator AI (`SVG + EPS`) — Agent Operating Guide

This workspace powers **Vector Generator AI** for producing matching commercial **`.svg` + `.eps` (`EPSF-3.0`)** microstock vector pairs (`4K pt` artboard, pure Cubic Bezier paths, zero raster/alpha/blur/unoutlined fonts).

## Mandatory Skill Modules
Read all three before running a job:
1. `skill/vector_architecture.md` — Default **Lineless Cel-Shaded Vector** aesthetic (`stroke=None`), `PathBuilder`, `.smooth(..., (x, y, "corner"))`, named `<g>` groups (`VectorGroup`), `5–15px` anti-gap tucking, `photo_placeholder(...)` checkerboard slots for IG Feeds, & microstock guards.
2. `skill/pattern_and_isometric.md` — Rules for `AUTO MESIN` categories (`CutoutObject` on `#FFFFFF` vs `FullDesign`: `SeamlessPattern` + `FeedIG`), plus `SeamlessTile`, `IsoScene`, `radial_repeat`, and `mirror_x`.
3. `skill/workflow_and_schedule.md` — Drive workflow (`Vector Generator` / fallback `EPS Maker AI` -> `01_Wajib_Mirip`, `02_Referensi_Gaya`, `Hasil Vector/<Hari>, DD-MM-YYYY`, `Sudah Dieksekusi`), inspect `6–10` newest `MESIN_*.png` visually, mandatory `work/concept_ref.png` generation + re-analysis BEFORE coding, twin `.svg` + `.eps` upload (NO ZIP), AND 1-frame side-by-side comparison PNG (`scripts/make_comparison.py`) shown in chat & archived to `Sudah Dieksekusi` (NO `.txt`).

## Command & Deliverable Rules
- Never run inline `python3 -c`, multiline shell chains, `&&`, or `;`.
- Write `work/vector_job.py` and run `python3 scripts/run_vector.py work/vector_job.py` (or pass a `.svg` file directly).
- Inspect `output/<slug>/<slug>_preview.png` (and `work/<slug>_tiled_proof.png` for patterns) against `work/concept_ref.png` before uploading.
- Build side-by-side comparison PNG via `python3 scripts/make_comparison.py --ref <work/concept_ref.png_or_ref_image> --result output/<slug>/<slug>_preview.png --out output/<slug>_comparison.png`.
- Upload ONLY twin **`<slug>.svg` + `<slug>.eps`** (identical filename stems, zero ZIP, zero subfolders) to `Hasil Vector / <Hari>, DD-MM-YYYY/`, archive `output/<slug>_comparison.png` as `MESIN_<...>.png` (or move source + `COMPARE_<slug>.png`) to `Sudah Dieksekusi`, **display `output/<slug>_comparison.png` directly in chat**, and keep chat reply ultra-short (`"Sudah beres."`).
