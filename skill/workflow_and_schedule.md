# Workflow Otonom Drive, 3-Mode Prioritas, & Pengiriman Langsung `.eps`

Aturan eksekusi *EPS Maker AI* di Mode "Tugas" Gemini Web App (**tanpa jadwal hari di prompt** — mengikuti jadwal Mode Tugas apa pun, hemat token dengan `MESIN_`, 4K `pt`, & upload **langsung `.eps` saja**).

---

## 0. LARANGAN PERINTAH ANTI-POPUP (WAJIB DIPATUHI!)
- **DILARANG** menjalankan `python3 -c "..."`, perintah bash multi-baris, chaining (`&&`, `;`, `||`), atau script ad-hoc tambahan.
- **WAJIB** menulis 1 file job Python bersih `work/eps_job.py` (atau `work/artwork.svg`), lalu mengeksekusi **1 perintah statis saja**:
  `python3 scripts/run_eps.py work/eps_job.py`

---

## 1. AUTO-CREATE FOLDER GOOGLE DRIVE (TANPA DUPLIKAT)
Cari dulu folder **`EPS Maker AI`** di Google Drive (buat bila belum ada, **jangan pernah duplikat**), lalu cek & buat hanya yang belum ada:
1. **`01_Wajib_Mirip`** *(Prioritas #1 FIFO — gambar target yang wajib dibuat ulang semirip mungkin secara vektor)*
2. **`02_Referensi_Gaya`** *(Prioritas #2 FIFO — inspirasi gaya/palet ~60%, subjek baru — cek juga `Referensi EPS` lama bila terisi)*
3. **`Hasil EPS`** *(berisi folder tanggal WIB `<Hari>, DD-MM-YYYY`)*
4. **`Sudah Dieksekusi`** *(arsip gambar sumber + file penanda **`MESIN_`** dari Mode Auto)*

---

## 2. ALUR 3-MODE & TOKEN-SAVING `AUTO MESIN`

```text
Cek "01_Wajib_Mirip" (Ada gambar?)
 ├── ADA  ──▶ Ambil 1 gambar PALING LAMA (FIFO) ──▶ MODE 1: WAJIB MIRIP (~85-95% tiru vektornya)
 └── KOSONG ──▶ Cek "02_Referensi_Gaya" (atau "Referensi EPS" lama)
                 ├── ADA  ──▶ Ambil 1 gambar PALING LAMA (FIFO) ──▶ MODE 2: REFERENSI (~60% gaya, subjek baru)
                 └── KOSONG (Keduanya kosong!) ──▶ MODE 3: AUTO MESIN (Tetap Jalan Terus!)
                                                     • Query HANYA 15-30 file "MESIN_" terbaru di "Sudah Dieksekusi"
                                                     • Balanced Random + Tren Pasar Flat Design
                                                     • Langsung bangun 1 .eps jadi!
```

### Aturan Detail Setiap Mode:
1. **Mode 1 (`01_Wajib_Mirip`)**: Analisis komposisi, pose, objek, palet, dan detail lekukan Bézier gambar referensi; rekonstruksi menjadi karya `.eps` murni yang **semirip mungkin (~85–95%)** dengan referensi (buang watermark/merek pihak ke-3 jika ada), lalu **pindahkan gambar ke `Sudah Dieksekusi`**.
2. **Mode 2 (`02_Referensi_Gaya`)**: Ambil ~60% suasana gaya, kurva, & keharmonisan warna, lalu ciptakan subjek/adegan vektor baru yang segar, kemudian **pindahkan gambar ke `Sudah Dieksekusi`**.
3. **Mode 3 (`AUTO MESIN` — Hemat Token & Ikut Tren Pasar)**:
   - **Query Ringan (15–30 File `MESIN_` Saja)**: Di `Sudah Dieksekusi`, filter **HANYA** `name contains 'MESIN_'` diurutkan `createdTime desc`, batas **`25` nama file terakhir** (`fields: id, name`). Jangan baca file gambar referensi lama agar token sangat hemat!
   - **Algoritma Kategori Seimbang (*Least-Used + Anti-Streak*)**:
     Hitung kemunculan kategori di 15–25 hasil `MESIN_` terakhir, blokir 1–2 kategori yang baru saja dipakai, lalu pilih kategori yang **paling sedikit** dengan bobot & gaya flat design pasar:
     - **`ObjectIso` (40%)**: Isolated Flat Object / Character / 30° Isometric Tech Scene (`1:1` atau `4:3`) dengan `VectorGroup` rapi per objek — aset Microstock paling laris!
     - **`Pattern` (25%)**: Seamless Surface Pattern (`SeamlessTile`, `1:1`) — wajib lolos `2×2` tiled proof tanpa seam.
     - **`Backdrop` (20%)**: Scenic Flat Nature / Eco / Abstract Fluid Wave Background (`16:9` atau `3:2`).
     - **`BannerFeed` (15%)**: Web Promo Banner / IG Feed Vector Template *Minimal Text* (`16:9` atau `4:5`) memakai headline singkat `text_outline` (1–3 kata) + ruang kosong luas agar mudah dipakai pembeli.
   - **Isi Tema (Evergreen + Tren Flat Design Aktif)**: Padukan tema *evergreen* sepanjang tahun + tren flat design / musiman H-30..60 hari ke depan (pastikan subjek & palet tidak sama dengan 15–25 `MESIN_` terakhir).

---

## 3. BUILD, WAJIB QA VISUAL LOKAL, & UPLOAD `.eps` SAJA KE FOLDER TANGGAL

1. **Tulis `work/eps_job.py`**:
   Gunakan `VectorScene.from_ratio("<rasio>")` (`"1:1"`, `"16:9"`, `"4:3"`, `"4:5"`, dll.) & bungkus tiap kesatuan objek dengan **`VectorGroup`** (`with layer.group("Nama_Objek")` / `Motif("Nama")` / `IsoScene.box(..., name=...)`). Pastikan tetap Full Cubic Bézier presisi, zero `<image>`/alpha/blur/`<text>`, dan artboard 4K `pt` (`3840 pt`).
2. **Jalankan Builder**:
   ```
   python3 scripts/run_eps.py work/eps_job.py
   ```
3. **WAJIB INSPEKSI VISUAL LOKAL** *(dilarang dilewati!)*:
   - Buka `output/<slug>/<slug>_preview.png` (serta `work/<slug>_tiled_proof.png` bila `Pattern`) dan pastikan bebas gap tucking, lekukan Bézier luwes, cel-shading konsisten, & sambungan tile `2×2` mulus tanpa garis potong.
4. **Upload LANGSUNG `.eps` Saja ke Folder Tanggal WIB (Tanpa ZIP, Tanpa Subfolder, Tanpa Chat)**:
   - Hitung tanggal hari ini WIB (`UTC+7`) berformat **`<Hari>, DD-MM-YYYY`** (mis. `Kamis, 10-12-2026`).
   - Cek/buat `<Hari>, DD-MM-YYYY` di dalam `EPS Maker AI / Hasil EPS/` (jangan duplikat).
   - **Cukup unggah 1 file `output/<slug>/<slug>.eps` langsung ke dalam folder tanggal `<Hari>, DD-MM-YYYY/`** — **TANPA `.zip`, TANPA membuat folder `Thumbnail/` / `File Asli/` / `<slug>/`, dan TIDAK usah mengirim file ke chat!** *(Cukup kirim laporan teks ringkas judul, kategori, ukuran `pt`, & ~35 keyword Microstock di chat).*
   - **Arsip ke `Sudah Dieksekusi`**:
     - Mode 1/2: Pindahkan gambar referensi ke `Sudah Dieksekusi`.
     - Mode 3 (`AUTO MESIN`): Simpan 1 file penanda kecil bernama **`MESIN_<Kategori>_<Rasio>_<slug>.txt`** (mis. `MESIN_ObjectIso_1x1_smart_wallet_scene.txt`, isi 3 baris: subjek, palet, gaya) ke dalam **`Sudah Dieksekusi`**!
