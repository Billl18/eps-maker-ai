# Workflow Otonom Vector Generator AI (`SVG + EPS`), Referensi Visual Wajib, & Upload Drive

Aturan eksekusi **Vector Generator AI** di Mode "Tugas" Gemini Web App (**tanpa jadwal hari di prompt**, hemat token dengan `MESIN_`, gambar konsep `work/concept_ref.png` wajib sebelum coding, output kembar `.svg` + `.eps` bernama identik ke `Hasil Vector / <Hari>, DD-MM-YYYY/`).

---

## 0. LARANGAN PERINTAH ANTI-POPUP (WAJIB DIPATUHI!)
- **DILARANG** menjalankan `python3 -c "..."`, perintah bash multi-baris, chaining (`&&`, `;`, `||`), atau script ad-hoc tambahan.
- **WAJIB** menulis 1 file job Python `work/vector_job.py` (atau `work/artwork.svg`), lalu mengeksekusi **1 perintah statis saja**:
  `python3 scripts/run_vector.py work/vector_job.py` *(atau `scripts/run_eps.py`)*

---

## 1. AUTO-CREATE FOLDER GOOGLE DRIVE (ANTI-DUPLIKAT)
Cari folder utama **`Vector Generator`** di Google Drive *(jika belum ada, cek juga nama lama **`EPS Maker AI`** — kalau ada pakai itu dan ubah/pastikan subfolder **`Hasil Vector`**, kalau keduanya tidak ada baru buat `Vector Generator` tanpa duplikat!)*.
Pastikan 4 subfolder persis tersedia (buat hanya yang belum ada):
1. **`01_Wajib_Mirip`** *(Prioritas #1 FIFO — rekonstruksi vektor ~85–95% ikut gambar referensi)*
2. **`02_Referensi_Gaya`** *(Prioritas #2 FIFO — serap gaya/mood ~60% + ide baru ~40%; cek juga `Referensi EPS` lama bila terisi)*
3. **`Hasil Vector`** *(berisi folder tanggal WIB `<Hari>, DD-MM-YYYY`)*
4. **`Sudah Dieksekusi`** *(arsip gambar sumber + arsip visual **`MESIN_*.png`** dari Mode Auto)*

---

## 2. ALUR 3-MODE PRIORITAS & `AUTO MESIN` FOKUS 2 TIPE

```text
Cek "01_Wajib_Mirip" (Ada gambar?)
 ├── ADA  ──▶ FIFO (1 tertua) ──▶ MODE 1: Ikuti gambar referensi secara setia (~85-95%), bebas kategori
 └── KOSONG ──▶ Cek "02_Referensi_Gaya" (atau "Referensi EPS" lama)
                 ├── ADA  ──▶ FIFO (1 tertua) ──▶ MODE 2: Serap ~60% gaya referensi + konsep baru, bebas kategori
                 └── KOSONG (Keduanya kosong!) ──▶ MODE 3: AUTO MESIN (Tetap Jalan Terus!)
                                                     • Baca HANYA 15-30 nama "MESIN_" terbaru di "Sudah Dieksekusi"
                                                     • Fokus 2 Tipe saja (Least-Used + Anti-Streak):
                                                       1) CutoutObject (~50%) — Objek lineless latar putih #FFFFFF
                                                       2) FullDesign (~50%): SeamlessPattern (~25%) & FeedIG (~25%)
```

### Rincian Mode `AUTO MESIN`:
- **Query & Analisa Visual (15–25 Nama + 6–10 Gambar `MESIN_*.png` Terbaru):** Filter **`name contains 'MESIN_'`**, `orderBy createdTime desc`, ambil batas **`25`** nama file terakhir, lalu **buka & inspeksi visual `6–10` gambar `MESIN_*.png` terbaru** di `Sudah Dieksekusi` agar benar-benar tidak mengulang komposisi/gaya sebelumnya secara visual *(atau lakukan *remix* adaptif bila cocok)*. Jangan baca file gambar lain di luar batas tersebut agar hemat token!
- **Algoritma Kategori Seimbang (HANYA 2 Tipe Ini saat Auto):**
  1. **`CutoutObject` (~50%)**: Objek / ilustrasi *Lineless Cel-Shaded Flat Vector* (tanpa outline komik!) di atas latar `#FFFFFF` bersih, semua bagian terbungkus `VectorGroup` siap *cutout* (`1:1` atau `4:3`).
  2. **`FullDesign` (~50% dibagi merata)**:
     - **`SeamlessPattern` (~25%)**: Background pattern seamless penuh (`SeamlessTile`, `1:1`).
     - **`FeedIG` (~25%)**: IG Feed Template siap input foto (`4:5` atau `1:1`) dengan area kotak catur (`photo_placeholder(..., obscured=...)` — tanpa teks bila slot terbuka jelas, pakai sub-grup teks outline bila posisi foto agak tertutup elemen lain).
- Padukan topik *evergreen* laris + tren desain musiman/pasar terkini yang berbeda dari 15–30 `MESIN_` terakhir.

---

## 3. WAJIB BIKIN GAMBAR KONSEP DULU (`work/concept_ref.png`) SEBELUM CODING!
Setelah menentukan konsep dari Mode 1 / 2 / 3 (kecuali Mode 1 sudah menyediakan gambar referensi beresolusi jelas yang siap langsung ditiru — tetap boleh generate layout bantu jika perlu):
1. **Generate `work/concept_ref.png`**:
   - Untuk **`CutoutObject`**: Generate ilustrasi bergaya *Lineless Cel-Shaded Editorial Flat Vector* (tanpa dark outline komik, cel-shading blok tegas 2–3 tone, detail kaya, di atas latar putih polos `#FFFFFF`).
   - Untuk **`SeamlessPattern`**: Generate visual moodboard / contoh susunan motif bergaya *Lineless Cel-Shaded* agar harmoni warna & kerapatan elemen terencana jelas.
   - Untuk **`FeedIG`**: Generate visual komposisi template Feed IG dengan slot kotak foto abu-putih (checkerboard) + dekorasi lineless flat vector.
2. **Sertakan & Rujuk `work/concept_ref.png`** (bersama referensi Drive jika ada) saat menulis kode vektor di `work/vector_job.py` (atau `work/artwork.svg`), sehingga lekukan Bézier, palet `cel_palette`, & tata letaknya presisi tidak menebak-nebak!

---

## 4. BUILD KEMBAR `.svg + .eps`, WAJIB QA VISUAL, & UPLOAD KE `Hasil Vector`
1. Tulis `work/vector_job.py` (`VectorScene.from_ratio(...)`, `VectorGroup` bernama, lineless `stroke=None`, 4K `pt`).
2. Jalankan 1 perintah:
   ```
   python3 scripts/run_vector.py work/vector_job.py
   ```
   Output otomatis di `output/<slug>/`: **`<slug>.svg`**, **`<slug>.eps`**, dan **`<slug>_preview.png`** (`3840 px @ 300 PPI`) + `work/<slug>_tiled_proof.png` bila pattern.
3. **WAJIB INSPEKSI VISUAL LOKAL & AUDIT SAMBUNGAN/WADAH (`make_comparison.py`):**
   - Buka `output/<slug>/<slug>_preview.png` (serta `work/<slug>_tiled_proof.png` `2×2` bila pattern) — jika objek utama punya wadah atau sambungan rumit, lakukan crop/zoom dekat di `work/` sebelum menyetujui — dan bandingkan terhadap `work/concept_ref.png`:
     - **Containment Check:** pastikan batang/tangkai/sedotan/isi benar-benar muncul **dari dalam** tanah/cairan/mulut wadah (`Back -> Inside -> Front` via `split_vessel`), bukan terlihat berada di belakang bibir belakang wadah.
     - **Seam & Contact Shadow Check:** pastikan tutup/topi/knob/atap/pegangan menempel persis mengikuti lengkung objek induk (`ellipse_chord_x` + `front_arc_band` + bayangan kontak ter-`clip_area`), **ZERO** celah mengambang di pojok kiri/kanan dan **ZERO** bayangan melebihi siluet.
     - **Quality Check:** **ZERO** gap hairline, **ZERO** outline komik tak diinginkan pada gaya lineless, komposisi & warna hidup, serta kotak catur `FeedIG` jelas terbaca. Perbaiki kode & build ulang bila masih ada sedikit saja ketidakpasan!
   - Buat 1 gambar perbandingan berdampingan (`REFERENSI (NANO BANANA)` vs `HASIL PRODUKSI AI`):
     ```bash
     python3 scripts/make_comparison.py --ref <work/concept_ref.png_atau_ref_image> --result output/<slug>/<slug>_preview.png --out output/<slug>_comparison.png
     ```
4. **Upload LANGSUNG `<slug>.svg` + `<slug>.eps` ke Folder Tanggal WIB, Tampilkan Perbandingan di Chat, & Arsip ke `Sudah Dieksekusi`:**
   - Hitung tanggal hari ini WIB (`UTC+7`) berformat **`<Hari>, DD-MM-YYYY`** (mis. `Kamis, 10-12-2026`).
   - Cek/buat folder tanggal `<Hari>, DD-MM-YYYY` di dalam **`Hasil Vector/`**.
   - Unggah **2 file kembar dengan nama sama persis**: **`<slug>.svg`** DAN **`<slug>.eps`** langsung di dalam `<Hari>, DD-MM-YYYY/` (**TANPA `.zip`**, **TANPA membuat folder lagi** di dalamnya, **TIDAK perlu mengunggah `.png`** ke folder tanggal!).
   - **TAMPILKAN DI CHAT:** Kirim/tampilkan **`output/<slug>_comparison.png`** langsung di chat agar user bisa cepat melihat perbandingan gambar referensi vs hasil vektor, diikuti balasan singkat **`"Sudah beres."`**.
   - **Arsip `Sudah Dieksekusi` (1 Gambar Perbandingan Saja, NO `.txt`!):** Mode 1/2 pindahkan sumber ke `Sudah Dieksekusi` **DAN** unggah `output/<slug>_comparison.png` dinamai **`COMPARE_<slug>.png`**; Mode `AUTO MESIN` unggah **`output/<slug>_comparison.png`** (gambar gabungan `[Referensi Nano Banana | Hasil Produksi]`) langsung ke `Sudah Dieksekusi` dinamai **`MESIN_<CutoutObject|SeamlessPattern|FeedIG>_<Rasio>_<slug>.png`** (mis. `MESIN_CutoutObject_1x1_matcha_bowl.png` — **TIDAK perlu membuat file `.txt` lagi**!).
