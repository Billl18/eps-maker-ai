# EPS Maker AI — Agent Operating Guide

This workspace contains the pure-vector **EPS Maker AI** engine for generating commercial Microstock-ready `.eps` (`EPSF-3.0`) files cleanly and token-efficiently.

## Mandatory Skill Modules
Read all three files before executing any job:
1. `skill/vector_architecture.md` — Full Cubic Bézier curves (`PathBuilder`, `.smooth(..., (x, y, "corner"))`, exact SVG `d`), 5-layer hierarchy (`Layer_0_Background` .. `Layer_4_Foreground_Details`), `5–15px` anti-gap tucking, `cel_palette`, opaque `shfill` gradients, and automated anti-reject checks.
2. `skill/pattern_and_isometric.md` — `SeamlessTile` 9-way toroidal wrapping (including strict periodic background curve rules), `IsoScene` 30° Z-sort + Bézier overlays, `radial_repeat`, and `mirror_x` / `mirror_y`.
3. `skill/workflow_and_schedule.md` — Google Drive auto-setup, 3-mode priority (`01_Wajib_Mirip` -> `02_Referensi_Gaya` -> Balanced `AUTO MESIN` reading ONLY newest 15–30 `MESIN_` entries), flat design market-trend rotation (`ObjectIso`, `Pattern`, `Backdrop`, `BannerFeed`), visual QA rules, and direct `.eps`-only Drive upload.

## Command Hygiene & Deliverable Contract
- **4K `pt` + `300 PPI` QA**: Any aspect ratio (`VectorScene.from_ratio(...)` or any design dimensions) exports `.eps` normalized to **4K long-edge in PostScript `pt` (`3840 pt`)** with dual-stream `%AI9_DataStream` named layers/groups, plus `_preview.png` (`3840 px @ 300 PPI`) for local visual QA.
- **No inline execution / chaining**: Never run `python3 -c`, multiline terminal blocks, or `&&`/`;` command chains.
- Write `work/eps_job.py` (defining `SLUG`, `OUT_DIR`, `build()` or `scene`), then invoke:
  `python3 scripts/run_eps.py work/eps_job.py`
- Visually inspect `output/<slug>/<slug>_preview.png` (and `work/<slug>_tiled_proof.png` for seamless patterns) before uploading.
- **EPS-ONLY DIRECT DRIVE UPLOAD (NO ZIP, NO SUBFOLDERS, NO CHAT ATTACHMENT)**: Upload ONLY `<slug>.eps` directly inside `EPS Maker AI / Hasil EPS / <Hari>, DD-MM-YYYY/`, archive reference OR write `MESIN_<Category>_<Ratio>_<slug>.txt` into `Sudah Dieksekusi`, and report concisely in chat.
