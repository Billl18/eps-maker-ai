# Vector Generator Engine (`SVG + EPS + JPG` — Standar Magnific)

Repository ini adalah **Mesin Pembuat 3 File Kembar Vektor `.svg` + `.eps` (`EPSF-3.0`, RGB) + `.jpg` (`sRGB`, `2,000–10,000 px`, `1.5–80 MB`, `300 PPI`)** berstandar **Magnific / Microstock** beserta kumpulan **Skill Teknis (`Skill/`)**.

> **Prinsip Fleksibilitas (`User Prompt Always Wins`)**:
> Repo ini bersifat universal tanpa aturan Google Drive, mode otomatis terjadwal, atau pengiriman pribadi. Semua panduan di **`Skill/`** bersifat opsional dan selalu mengikuti instruksi prompt pengguna.

---

## 1. Setup & Perintah CLI Utama
1. Jalankan sekali untuk memasang dependensi (`reportlab`, `pymupdf`, `fonttools`, `pillow`, `numpy`):
   ```bash
   bash scripts/setup.sh
   ```
2. Hindari inline `python3 -c`, `bash -c`, atau command chaining (`&&` / `;`). Jalankan melalui skrip statis:
   - Dari skrip DSL Python (`VectorScene`):
     ```bash
     python3 scripts/run_vector.py work/vector_job.py
     ```
   - Dari file `.svg` bersih langsung:
     ```bash
     python3 scripts/run_eps.py work/artwork.svg --out-dir output/<slug> --slug <slug>
     ```
   - Opsional gambar perbandingan: `scripts/make_comparison.py`.

---

## 2. Skill Teknis Opsional (`Skill/`)
- **`Skill/vector_architecture/SKILL.md`** — Arsitektur Bézier (`PathBuilder`, `.smooth`), grouping `VectorGroup`, `split_vessel` (`Back->Inside->Front`), `ellipse_chord_x` / `front_arc_band` seam coupling, `cel_palette`, `photo_placeholder`, `text_outline`, & aturan validasi vektor murni (tanpa `<image>`/alpha/blur/raw `<text>`).
- **`Skill/pattern_and_isometric/SKILL.md`** — Pembuatan `SeamlessTile` tanpa sambungan (`2×2` proof + auto boolean canvas cut), template `FeedIG`, & konstruksi isometrik/simetri (`IsoScene`, `radial_repeat`, `mirror_x`/`mirror_y`).
