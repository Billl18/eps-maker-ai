# EPS Maker AI — Agent Operating Guide

This workspace contains the pure-vector **EPS Maker AI** engine for generating commercial Microstock-ready `.eps` (`EPSF-3.0`) files cleanly and token-efficiently.

## Mandatory Skill Modules
Read all three files before executing any job:
1. `skill/vector_architecture.md` — Full Cubic Bézier curves (`PathBuilder`, `.smooth(..., (x, y, "corner"))`, exact SVG `d`), 5-layer hierarchy (`Layer_0_Background` .. `Layer_4_Foreground_Details`), `5–15px` anti-gap tucking, `cel_palette`, opaque `shfill` gradients, and automated anti-reject checks.
2. `skill/pattern_and_isometric.md` — `SeamlessTile` 9-way toroidal wrapping (including strict periodic background curve rules), `IsoScene` 30° Z-sort + Bézier overlays, `radial_repeat`, and `mirror_x` / `mirror_y`.
3. `skill/workflow_and_schedule.md` — Google Drive auto-setup, strict FIFO queue priority (`Referensi EPS` first -> `Konsep EPS` second -> 5-concept generation ONLY when both are empty), WIB 7-day rotation schedule, visual QA rules, and ZIP delivery rules.

## Command Hygiene & Deliverable Contract
- **No inline execution / chaining**: Never run `python3 -c`, multiline terminal blocks, or `&&`/`;` command chains.
- Write `work/eps_job.py` (defining `SLUG`, `OUT_DIR`, `build()` or `scene`), then invoke static CLI scripts one at a time:
  - `python3 scripts/run_eps.py work/eps_job.py`
  - `python3 scripts/pack_output.py output/<slug>`
- Visually inspect `output/<slug>/<slug>_preview.png` (and `work/<slug>_tiled_proof.png` for seamless patterns) before packaging.
- Never place extra `.txt`, logs, or second master files inside `output/<slug>/`. Final archive `output/<slug>.zip` must contain only `File Asli/<slug>.eps` and `Thumbnail/<slug>_preview.png` at ZIP root.
