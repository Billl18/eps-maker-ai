#!/usr/bin/env python3
"""
Clean single-line CLI runner for EPS Maker AI (prevents inline python3 -c confirmation dialogs!):
  python3 scripts/run_eps.py work/eps_job.py
  python3 scripts/run_eps.py work/artwork.svg --out-dir output/my_vec --slug my_vec
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine import export_eps_and_preview, parse_svg_string  # noqa: E402


def verify_with_ghostscript_if_present(eps_path: Path) -> None:
    gs_bin = shutil.which("gs") or shutil.which("gswin64c")
    if not gs_bin:
        return
    res = subprocess.run(
        [gs_bin, "-q", "-dBATCH", "-dNOPAUSE", "-dSAFER", "-sDEVICE=nullpage", str(eps_path)],
        capture_output=True, text=True
    )
    if res.returncode != 0:
        raise RuntimeError(f"Ghostscript rejected EPS syntax: {res.stderr or res.stdout}")
    print(f"[ok] Ghostscript verified clean EPS: {eps_path.name}")


def verify_deliverables_dir(eps_path: Path) -> None:
    folder = eps_path.parent
    files = [p.name for p in sorted(folder.iterdir()) if p.is_file() and not p.name.startswith(".")]
    dirs = [p.name for p in sorted(folder.iterdir()) if p.is_dir()]
    eps_files = [f for f in files if f.lower().endswith(".eps")]
    svg_files = [f for f in files if f.lower().endswith(".svg")]
    jpg_files = [f for f in files if f.lower().endswith(".jpg")]
    if (
        dirs
        or len(eps_files) != 1
        or len(svg_files) != 1
        or len(jpg_files) != 1
        or len(files) != 3
        or len({Path(eps_files[0]).stem, Path(svg_files[0]).stem, Path(jpg_files[0]).stem}) != 1
    ):
        raise RuntimeError(
            f"Folder output wajib berisi TEPAT 3 file bernama sama (.svg + .eps + .jpg) tanpa subfolder, "
            f"ditemukan files={files}, dirs={dirs}"
        )
    from PIL import Image
    jpg_p = folder / jpg_files[0]
    with Image.open(jpg_p) as jim:
        jw, jh = jim.size
        jmode = jim.mode
    if jmode != "RGB" or min(jw, jh) < 2000 or max(jw, jh) > 10000 or (jw * jh) < 4_000_000:
        raise RuntimeError(
            f"Preview JPG tidak memenuhi syarat Magnific (RGB, 2000-10000px, >=4MP): {jw}x{jh} ({jmode})"
        )
    print(f"[ok] Deliverables Magnific-ready (3 file bernama sama: .svg + .eps + .jpg {jw}x{jh}): {files}")


def run_py_job(job_path: Path, args_out: str | None, args_slug: str | None) -> int:
    spec = importlib.util.spec_from_file_location("eps_job", str(job_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load job script: {job_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Support either self-contained `build()`/`main()` OR exporting a module-level `scene`
    if hasattr(mod, "build") and callable(mod.build):
        res = mod.build()
        if isinstance(res, tuple) and res and Path(str(res[0])).suffix.lower() == ".eps":
            eps_p = Path(str(res[0]))
            verify_with_ghostscript_if_present(eps_p)
            verify_deliverables_dir(eps_p)
        return 0
    if hasattr(mod, "scene"):
        sc = mod.scene
        slug = args_slug or getattr(mod, "SLUG", sc.name).lower().replace(" ", "_")
        out_dir = Path(args_out or getattr(mod, "OUT_DIR", f"output/{slug}"))
        eps_p, _ = export_eps_and_preview(sc, out_dir=out_dir, slug=slug)
        verify_with_ghostscript_if_present(eps_p)
        verify_deliverables_dir(eps_p)
        return 0
    if hasattr(mod, "main") and callable(mod.main):
        mod.main()
        return 0
    raise RuntimeError(f"{job_path} executed cleanly; define `scene` or `build()` if expecting automatic export.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute VectorScene Python job or clean SVG -> Pure EPS (4K pt + 300 PPI).")
    parser.add_argument("input", help="Path to work/eps_job.py OR clean .svg file")
    parser.add_argument("--out-dir", default=None, help="Output folder (for .svg or scene module)")
    parser.add_argument("--slug", default=None, help="Output slug (default derived from input)")
    args = parser.parse_args()

    inp = Path(args.input)
    if not inp.is_file():
        print(f"[error] Input file not found: {inp}", file=sys.stderr)
        return 1

    if inp.suffix.lower() == ".svg":
        slug = (args.slug or inp.stem).strip().lower().replace(" ", "_")
        out_dir = Path(args.out_dir or f"output/{slug}")
        scene = parse_svg_string(inp.read_text(encoding="utf-8-sig"))
        scene.name = slug
        eps_p, _ = export_eps_and_preview(scene, out_dir=out_dir, slug=slug)
        verify_with_ghostscript_if_present(eps_p)
        verify_deliverables_dir(eps_p)
        return 0

    return run_py_job(inp, args.out_dir, args.slug)


if __name__ == "__main__":
    raise SystemExit(main())
