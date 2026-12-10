# Workflow Otonom Drive, Prioritas Referensi, Jadwal Mingguan, & Standar ZIP

Aturan eksekusi harian *EPS Maker AI* di Mode "Tugas" Gemini Web App (hemat token, tanpa popup perintah berisiko, & 100% siap jual).

---

## 0. LARANGAN PERINTAH ANTI-POPUP (WAJIB DIPATUHI!)
Agar tugas otonom berjalan mulus tanpa memicu dialog konfirmasi keamanan *(flagged as potentially unsafe)* di container Linux:
- **DILARANG** menjalankan `python3 -c "..."` atau one-liner Python inline!
- **DILARANG** membuat perintah bash multi-baris atau chaining operator (`&&`, `;`, `||`) serta menyusun script ad-hoc tambahan (`work/fix.py`, `work/pack_custom.py`).
- **WAJIB** menulis 1 file job Python bersih `work/eps_job.py` (atau `work/artwork.svg`), lalu mengeksekusi **persis 1 perintah statis per panggilan tool**:
  1. `python3 scripts/run_eps.py work/eps_job.py`
  2. `python3 scripts/pack_output.py output/<slug>`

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
 ├── ADA  ──▶ Ambil 1 gambar PALING LAMA (FIFO) ──▶ Mode Referensi (60-75% inspirasi gaya) ──▶ Build EPS + ZIP ──▶ Arsip gambar ke "Sudah Dieksekusi"
 └── KOSONG ──▶ Cek "Konsep EPS" (Ada file .txt?)
                 ├── ADA  ──▶ Ambil 1 .txt PALING LAMA (FIFO) ──▶ Build EPS + ZIP ──▶ Arsip .txt ke "Sudah Dieksekusi"
                 └── KOSONG (Keduanya kosong!) ──▶ MODE KONSEP SAJA:
                                                     • Cek riwayat file di "Sudah Dieksekusi" (anti-duplikat)
                                                     • Buat 5 file konsep .txt baru di "Konsep EPS" (sesuai jadwal hari WIB)
                                                     • STOP! Jangan render .eps / .zip pada run ini.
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
     - `Mode Engine:` (`SeamlessTile` / `IsoScene` / `VectorScene` + solid cel-shading atau `shfill` gradient)
     - `Komposisi & Layering:` Rincian `Layer_0` hingga `Layer_4`, titik tucking `5–15px`, porsi hero `60–75%`
     - `Detail Lekukan Bezier:` Panduan lengkungan organik (`PathBuilder.smooth` / `"corner"` cusp / `radial_repeat`)
     - `Palet Warna Hex Solid:` minimal 5–7 kode `#RRGGBB` harmonis (60-30-10 rule)
   - **Berhenti di sini setelah 5 `.txt` selesai diunggah ke `Konsep EPS`** dan laporkan ringkasannya ke user.

---

## 3. JADWAL ROTASI HARIAN MICROSTOCK (WIB `UTC+7`)

| Hari (WIB) | Fokus Tema & Kategori High-Demand | Engine & Teknik Utama |
| :--- | :--- | :--- |
| **Senin** | **Botanical, Floral & Boho Surface Patterns** *(tekstil, wallpaper, kemasan)* | `SeamlessTile` + `PathBuilder.smooth` + `(x, y, "corner")` cusp + `place_half_drop` |
| **Selasa** | **Isometric Tech, Fintech, AI Server & Smart Logistics** | `IsoScene` Z-sort + kurva Bézier penghubung `iso.pt()` + `cel_palette` 3-tone |
| **Rabu** | **Flat Character Lifestyle, Remote Work, Education & Health** | `VectorScene` + anatomi Bézier luwes + tucking `5–15px` + `clip_area` cel-shading |
| **Kamis** | **Eco Sustainability, Green Energy, Outdoor & Nature Landscape** | `VectorScene` + `linear_gradient`/`radial_gradient` (`shfill`) + kedalaman atmosfer |
| **Jumat** | **Ornamental Mandala, Islamic Geometric, Cultural & Wellness Badges** | `radial_repeat` + `mirror_x` + opsional label `text_outline` (font OFL di `fonts/`) |
| **Sabtu** | **Food, Coffee, Beverage, Cafe Badges & Culinary Icons / Stickers** | `VectorScene` / icon grid + kontur ink bersih + *specular shine* Bézier tajam |
| **Minggu** | **Abstract Fluid Waves, Luxury Minimalist Cards & Monogram Backdrops** | `PathBuilder` kurva S mengalir + gradien multi-stop + opsi `SeamlessTile` gelombang |

---

## 4. BUILD, WAJIB QA VISUAL, PACKING `.zip`, & PENGIRIMAN

1. **Tulis `work/eps_job.py`**:
   Definisikan `SLUG = "<slug>"`, `OUT_DIR = f"output/{SLUG}"`, serta `build()` (atau variabel `scene`) yang memanggil `export_eps_and_preview(scene, out_dir=OUT_DIR, slug=SLUG, tiled_proof_path=...)`.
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
5. **Kemas ke `.zip` Standar Ketat**:
   ```
   python3 scripts/pack_output.py output/<slug>
   ```
   Verifikasi log output memastikan `output/<slug>.zip` langsung di root berisi:
   - `File Asli/<slug>.eps` (**tepat 1 file `.eps` saja!**)
   - `Thumbnail/<slug>_preview.png`
6. **Upload ke Folder Tanggal WIB & Arsipkan**:
   - Cek tanggal hari ini dalam WIB (`UTC+7`) dengan format **`<Hari>, DD-MM-YYYY`** (contoh: `Kamis, 10-12-2026`).
   - Di dalam `EPS Maker AI / Hasil EPS/`, cari folder tanggal tersebut — buat jika belum ada (tanpa duplikat) — lalu unggah **`output/<slug>.zip`** ke dalamnya.
   - Pindahkan file referensi gambar (dari `Referensi EPS`) atau file konsep `.txt` (dari `Konsep EPS`) yang sudah dipakai ke folder **`Sudah Dieksekusi`**.
   - **WAJIB kirimkan `<slug>.zip` langsung di chat** ke user!
