# Vector Generator AI (`SVG + EPS`) — `eps-maker-ai`

Mesin vektor otomatis berfokus produksi file kembar **`.svg` + `.eps` (`EPSF-3.0`) murni 4K `pt`** untuk **Google Gemini Web App ("Tugas" Mode)** dan **Ubuntu Linux**.

## Fitur Utama
- **Output Kembar Identik (`.svg` + `.eps`)**: Satu sumber kode (`VectorScene` atau `.svg` bersih) otomatis menghasilkan **`<slug>.svg`** (nama grup `<g id="...">` utuh siap Affinity/Illustrator/Inkscape/Figma/Canva) dan **`<slug>.eps`** (`EPSF-3.0` + `%AI9_DataStream` lolos Ghostscript), beserta `<slug>_preview.png` (`3840 px @ 300 PPI`) untuk QA visual.
- **Gaya Bawaan *Lineless Cel-Shaded Vector***: Desain datar *borderless* tanpa garis komik kaku — mengandalkan harmoni kontras bidang, cel-shading solid 2–3 tone, highlight tajam, dan micro-detail Bézier.
- **Prioritas Fleksibel + Fokus `AUTO MESIN` (2 Tipe)**:
  - `01_Wajib_Mirip` & `02_Referensi_Gaya`: Mengikuti gambar referensi apa adanya.
  - `AUTO MESIN`: Membaca 15–30 `MESIN_` terbaru & menyeimbangkan **`CutoutObject`** (isolasi di atas `#FFFFFF` siap cutout) dan **`FullDesign`** (`SeamlessPattern` `1:1` + `FeedIG` `4:5`/`1:1` dengan slot kotak catur `photo_placeholder`).
- **Gambar Referensi Visual Sebelum Coding**: Wajib generate `work/concept_ref.png` terlebih dahulu untuk mengunci gaya/komposisi sebelum menulis skrip vektor.
- **Upload Langsung Tanpa ZIP**: Mengunggah pasangan `<slug>.svg` dan `<slug>.eps` bernama sama langsung ke Google Drive `Vector Generator / Hasil Vector / <Hari>, DD-MM-YYYY/`.

## Struktur Folder
- `engine/` (`svg_path.py`, `vector_dsl.py`, `eps_exporter.py` dengan `write_svg` + `write_eps`)
- `scripts/` (`setup.sh`, `run_vector.py`, `run_eps.py`)
- `skill/` (`vector_architecture.md`, `pattern_and_isometric.md`, `workflow_and_schedule.md`)
- `fonts/` (`Fredoka-Bold.ttf`, `Nunito-Bold.ttf`)

## Cara Menjalankan
```bash
bash scripts/setup.sh
python3 scripts/run_vector.py work/vector_job.py
```
Atau konversi `.svg` langsung ke pasangan `.svg` 4K `pt` + `.eps`:
```bash
python3 scripts/run_vector.py work/artwork.svg --out-dir output/my_design --slug my_design
```
