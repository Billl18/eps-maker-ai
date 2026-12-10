# EPS Maker AI — Agent Operating Guide

This workspace contains the pure-vector **EPS Maker AI** engine for generating commercial Microstock-ready `.eps` (`EPSF-3.0`) files cleanly and token-efficiently.

## Mandatory Skill Modules
Read all three files before executing any job:
1. `skill/vector_architecture.md` — Full Cubic Bézier curves (`PathBuilder`, `.smooth(..., (x, y, "corner"))`, exact SVG `d`), 5-layer hierarchy (`Layer_0_Background` .. `Layer_4_Foreground_Details`), `5–15px` anti-gap tucking, `cel_palette`, opaque `shfill` gradients, and automated anti-reject checks.
2. `skill/pattern_and_isometric.md` — `SeamlessTile` 9-way toroidal wrapping (including strict periodic background curve rules), `IsoScene` 30° Z-sort + Bézier overlays, `radial_repeat`, and `mirror_x` / `mirror_y`.
3. `skill/workflow_and_schedule.md` — Google Drive auto-setup, strict FIFO queue priority (`Referensi EPS` first -> `Konsep EPS` second -> 5-concept generation ONLY when both are empty), WIB 7-day rotation schedule, visual QA rules, and direct **no-ZIP** upload (`1 .eps` + `1 _preview.png`).

## Command Hygiene & Deliverable Contract
- **4K `pt` + `300 PPI` Default**: Any aspect ratio (`VectorScene.from_ratio(...)` or any design dimensions) exports `.eps` automatically normalized to **4K long-edge in PostScript `pt` (`3840 pt`)** and `_preview.png` at **4K (`3840 px` long-edge) @ `300 PPI`**.
- **No inline execution / chaining**: Never run `python3 -c`, multiline terminal blocks, or `&&`/`;` command chains.
- Write `work/eps_job.py` (defining `SLUG`, `OUT_DIR`, `build()` or `scene`), then invoke:
  `python3 scripts/run_eps.py work/eps_job.py`
- Visually inspect `output/<slug>/<slug>_preview.png` (and `work/<slug>_tiled_proof.png` for seamless patterns) before uploading.
- **NO ZIP & NO extra subfolder**: Keep strictly only `<slug>.eps` and `<slug>_preview.png` in `output/<slug>/`. Upload those 2 files directly inside Google Drive `EPS Maker AI / Hasil EPS / <Hari>, DD-MM-YYYY/` (and send both in chat).
