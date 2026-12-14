# Vector Generator Engine (`SVG + EPS`)

Mesin penghasil aset vektor **`.svg` + `.eps` (`EPSF-3.0` + `%AI9_DataStream`)** beresolusi **4K `pt` (`3840 pt`) & preview `300 PPI`** dari skrip Python (`VectorScene`) maupun input `.svg` murni.

## Fitur Utama
- **Dual Export Otomatis**: Satu sumber kode langsung menghasilkan `<slug>.svg` (grup `<g>` rapi), `<slug>.eps`, dan `<slug>_preview.png`.
- **Precision Geometry Engine**: `PathBuilder`, `.smooth(..., (x, y, "corner"))`, `split_vessel` (`Back->Inside->Front`), `ellipse_chord_x`, `front_arc_band`, `SeamlessTile` (dengan auto boolean canvas cut bebas clipping mask), `IsoScene`, `photo_placeholder`, & `text_outline`.
- **Skill Opsional (`Skill/`)**: `vector_architecture` dan `pattern_and_isometric`.

## Cara Pakai Cepat
```bash
bash scripts/setup.sh
python3 scripts/run_vector.py work/vector_job.py
```
