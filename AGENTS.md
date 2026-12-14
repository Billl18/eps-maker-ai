# Vector Generator Engine (`SVG + EPS`)

This repository is a **pure, universal Twin Vector (`.svg` + `EPSF-3.0 .eps`) Engine** normalizing artboards to **4K `pt` & `300 PPI` previews**, with optional technical skills in **`Skill/`**.

> **User Prompt Always Wins**:
> No personal Drive folders, schedules, or delivery constraints are hardcoded here. All guides in **`Skill/`** are optional technical references.

## 1. Setup & CLI Commands
1. Run `bash scripts/setup.sh` once to install dependencies (`reportlab`, `pymupdf`, `fonttools`, `pillow`, `numpy`).
2. Avoid inline `python3 -c` or chained (`&&`/`;`) shell commands:
   - Python DSL job: `python3 scripts/run_vector.py work/vector_job.py`
   - Clean `.svg` input: `python3 scripts/run_eps.py work/artwork.svg --out-dir output/<slug> --slug <slug>`
   - Optional comparison: `scripts/make_comparison.py`.

## 2. Optional Technical Skills (`Skill/`)
- `Skill/vector_architecture/SKILL.md` — `VectorScene`, `PathBuilder` / `.smooth`, `split_vessel`, `ellipse_chord_x` / `front_arc_band`, `cel_palette`, `photo_placeholder`, `text_outline`, and pure-vector validator rules.
- `Skill/pattern_and_isometric/SKILL.md` — `SeamlessTile` (`2×2` proof & auto boolean cut), `IsoScene`, `radial_repeat`, `mirror_x`/`mirror_y`, & template structures.
