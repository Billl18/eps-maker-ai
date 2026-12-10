# Workflow Otonom Drive, Prioritas Referensi, Jadwal Mingguan, & Pengiriman Langsung

Aturan eksekusi harian *EPS Maker AI* di Mode "Tugas" Gemini Web App (hemat token, tanpa popup perintah berisiko, 4K `pt` + `300 PPI`, & **tanpa `.zip`**).

---

## 0. LARANGAN PERINTAH ANTI-POPUP (WAJIB DIPATUHI!)
Agar tugas otonom berjalan mulus tanpa memicu dialog konfirmasi keamanan *(flagged as potentially unsafe)* di container Linux:
- **DILARANG** menjalankan `python3 -c "..."` atau one-liner Python inline!
- **DILARANG** membuat perintah bash multi-baris atau chaining operator (`&&`, `;`, `||`) serta menyusun script ad-hoc tambahan (`work/fix.py`, dll.).
- **WAJIB** menulis 1 file job Python bersih `work/eps_job.py` (atau `work/artwork.svg`), lalu mengeksekusi **1 perintah statis sederhana**:
  - `python3 scripts/run_eps.py work/eps_job.py` (otomatis export 4K `pt` + thumbnail `300 PPI` + Ghostscript check + validasi tepat 2 file di `output/<slug>/`).

---

## 1. AUTO-CREATE FOLDER GOOGLE DRIVE (TANPA DUPLIKAT)
Setiap run **WAJIB** mengecek terlebih dahulu struktur folder di Google Drive sebelum membuat folder apa pun (jika sudah ada, langsung pakai — **jangan membuat folder duplikat**!):
- Folder Induk: **`EPS Maker AI`**
  - Subfolder 1: **`Referensi EPS`** *(input gambar inspirasi manual dari user)*
  - Subfolder 2: **`Konsep EPS`** *(input file teks `.txt` antrean konsep)*
  - Subfolder 3: **`Hasil EPS`** *(berisi folder tanggal WIB `<Hari>, DD-MM-YYYY`)*
  - Subfolder 4: **`Sudah Dieksekusi`** *(arsip gambar referensi & file konsep `.txt` yang telah diproduksi)*

---

## 2. LOGIKA PRIORITAS INPUT (WAJIB BERURUTAN 1 -> 2A -> 2B)

```text
Cek "Referensi EPS" (Ada gambar?)
 ├── ADA  ──▶ Ambil 1 gambar PALING LAMA (FIFO) ──▶ Mode Referensi (60-75% inspirasi gaya) ──▶ Build EPS (4K pt + 300 PPI PNG) ──▶ Upload langsung ke Folder Tanggal
 └── KOSONG ──▶ Cek "Konsep EPS" (Ada file .txt?)
                 ├── ADA  ──▶ Ambil 1 .txt PALING LAMA (FIFO) ──▶ Build EPS (4K pt + 300 PPI PNG) ──▶ Upload langsung ke Folder Tanggal
                 └── KOSONG (Keduanya kosong!) ──▶ MODE KONSEP SAJA:
                                                     • Cek riwayat file di "Sudah Dieksekusi" (anti-duplikat)
                                                     • Buat 5 file konsep .txt baru di "Konsep EPS" (sesuai jadwal hari WIB)
                                                     • STOP! Jangan render .eps pada run ini.
```

### Aturan Detail Setiap Cabang:
1. **Cabang A — `Referensi EPS` Terisi (Prioritas #1)**:
   - Unduh **1 gambar paling lama (FIFO)**.
   - Inspeksi gambar secara mendalam: gaya ilustrasi (flat cel-shading / editorial gradient / ornamental / pattern / isometric), karakter lekukan Bézier, ritme komposisi, & nuansa warna.
   - Rancang desain vektor **baru & orisinal**: pertahankan ~**60–75%** cita rasa gaya/mood/struktur visual referensi, dan ganti **~25–40%** berupa objek/subjek utama baru, variasi pose/komposisi, serta aksen palet segar agar aman copyright & bebas kemiripan kembar.
2. **Cabang B — `Konsep EPS` Terisi (FIFO `.txt`)**:
   - Unduh **1 file `.txt` paling lama (FIFO)** dari `Konsep EPS`, ikuti arahan subjek, palet, gaya, & teknik Bézier di dalamnya ke dalam `work/eps_job.py`.
3. **Cabang C — Keduanya Kosong (`Mode Konsep Saja`)**:
   - Cek daftar nama file di **`Sudah Dieksekusi`** dan **`Hasil EPS`** terbaru agar topik **tidak pernah mengulang konsep yang sama**.
   - Sesuaikan dengan **Jadwal Mingguan Hari WIB (`UTC+7`)**, lalu ciptakan **5 file `.txt` konsep siap-eksekusi** di **`Konsep EPS`** (`01_<slug>.txt` s/d `05_<slug>.txt`).
   - Struktur isi wajib di dalam setiap `.txt` konsep:
     - `Kategori & Gaya:` (mis. Botanical Seamless Pattern / Isometric Cloud Fintech / Flat Editorial Lifestyle)
     - `Judul Komersial & Slug:` (`<slug>`)
     - `Mode Engine & Rasio:` (`VectorScene.from_ratio(...)` / `SeamlessTile` / `IsoScene`, wajib ekspor 4K `pt` + thumbnail `300 PPI`)
     - `Komposisi & Layering:` Rincian `Layer_0` hingga `Layer_4`, titik tucking `5–15px`, porsi hero `60–75%`
     - `Detail Lekukan Bezier:` Panduan lengkungan organik (`PathBuilder.smooth` / `"corner"` cusp / `radial_repeat`)
     - `Palet Warna Hex Solid:` minimal 5–7 kode `#RRGGBB` harmonis (60-30-10 rule)
   - **Berhenti di sini setelah 5 `.txt` selesai diunggah ke `Konsep EPS`** dan laporkan ringkasannya ke user (tanpa membuat `.eps`).

---

## 3. JADWAL ROTASI HARIAN MICROSTOCK (WIB `UTC+7`)

| Hari (WIB) | Fokus Tema & Kategori High-Demand | Engine & Teknik Utama |
| :--- | :--- | :--- |
| **Senin** | **Botanical, Floral & Boho Surface Patterns** *(tekstil, wallpaper, kemasan)* | `SeamlessTile` + `PathBuilder.smooth` + `(x, y, "corner")` cusp + `place_half_drop` |
| **Selasa** | **Isometric Tech, Fintech, AI Server & Smart Logistics** | `IsoScene` Z-sort + kurva Bézier penghubung `iso.pt()` + `cel_palette` 3-tone |
| **Rabu** | **Flat Character Lifestyle, Remote Work, Education & Health** | `VectorScene.from_ratio(...)` + anatomi Bézier luwes + tucking `5–15px` + `clip_area` |
| **Kamis** | **Eco Sustainability, Green Energy, Outdoor & Nature Landscape** | `VectorScene.from_ratio(...)` + `linear_gradient`/`radial_gradient` (`shfill`) |
| **Jumat** | **Ornamental Mandala, Islamic Geometric, Cultural & Wellness Badges** | `radial_repeat` + `mirror_x` + opsional label `text_outline` (font OFL di `fonts/`) |
| **Sabtu** | **Food, Coffee, Beverage, Cafe Badges & Culinary Icons / Stickers** | `VectorScene` / icon grid + kontur ink bersih + *specular shine* Bézier tajam |
| **Minggu** | **Abstract Fluid Waves, Luxury Minimalist Cards & Monogram Backdrops** | `PathBuilder` kurva S mengalir + gradien multi-stop + opsi `SeamlessTile` gelombang |

---

## 4. BUILD, WAJIB QA VISUAL, & PENGIRIMAN LANGSUNG (TANPA `.zip`!)

1. **Tulis `work/eps_job.py`**:
   Gunakan `VectorScene.from_ratio("<rasio>")` (atau koordinat bersih mana pun; engine otomatis mengekspor `.eps` ke **4K dalam satuan `pt`** — sisi terpanjang `3840 pt`, misalnya `3840×3840 pt`, `3840×2160 pt`, `2160×3840 pt`, dsb. — serta merender thumbnail `.png` **4K @ `300 PPI`**). Definisikan `SLUG = "<slug>"`, `OUT_DIR = f"output/{SLUG}"`, serta `build()` (atau variabel `scene`) memanggil `export_eps_and_preview(scene, out_dir=OUT_DIR, slug=SLUG, tiled_proof_path=...)`.
2. **Jalankan Builder**:
   ```
   python3 scripts/run_eps.py work/eps_job.py
   ```
3. **WAJIB INSPEKSI VISUAL** *(dilarang dilewati!)*:
   - Buka & periksa `output/<slug>/<slug>_preview.png` secara visual.
   - Jika pattern seamless, wajib periksa juga `work/<slug>_tiled_proof.png` (`2×2` grid).
   - **Checklist Visual**: Apakah semua lekukan Bézier luwes/rapi (tidak gepeng/patah)? Apakah ada celah *gap* pada sambungan objek? Apakah cel-shading konsisten dari kiri-atas? Jika pattern, apakah keempat sambungan kanvas menyatu tanpa garis potong sama sekali? Perbaiki kode & build ulang bila ada cacat sekecil apa pun!
4. **Siapkan Info Listing Microstock**:
   Tulis judul komersial (~70–140 karakter), deskripsi singkat, dan **35–45 keyword relevan** di `work/listing_info.txt` (dan sertakan ringkasannya di chat). **Jangan menaruh `.txt` ke dalam `output/<slug>/`!**
5. **Upload Langsung ke Folder Tanggal WIB (TIDAK USAH DI-ZIP & TANPA SUBFOLDER!)**:
   - Hitung tanggal hari ini dalam WIB (`UTC+7`) dengan format **`<Hari>, DD-MM-YYYY`** (contoh: `Kamis, 10-12-2026`).
   - Di dalam `EPS Maker AI / Hasil EPS/`, cek/buat folder tanggal **`<Hari>, DD-MM-YYYY`** (jangan duplikat).
   - **DILARANG meng-ZIP dan DILARANG membuat subfolder ekstra (`<slug>/`, `File Asli/`, `Thumbnail/`)!** Unggah **langsung** tepat **2 file saja** ke dalam `Hasil EPS / <Hari>, DD-MM-YYYY /`:
     1. `output/<slug>/<slug>.eps` *(1 file master `.eps` 4K `pt`)*
     2. `output/<slug>/<slug>_preview.png` *(1 thumbnail `.png` 4K `300 PPI`)*
   - Pindahkan file referensi gambar (dari `Referensi EPS`) atau file konsep `.txt` (dari `Konsep EPS`) yang sudah dipakai ke folder **`Sudah Dieksekusi`**.
   - **WAJIB kirimkan `<slug>.eps` dan `<slug>_preview.png` langsung di chat** ke user beserta info listing singkat!
