---
name: eps-vector-architecture
description: >-
  Optional technical skill for constructing clean 4K-pt dual SVG+EPS vectors in
  VectorScene using cubic Beziers, split_vessel containment, seam coupling,
  solid cel-shading, photo_placeholder frames, and pure-vector validation.
---

# Skill Arsitektur Vektor (`SVG + EPS`), Z-Order Wadah, & Standar Teknis

> **Catatan Opsional**: Skill ini memandu teknik konstruksi vektor yang rapi, bebas celah sambungan, dan lolos validasi SVG+EPS murni. Pilihan gaya (*lineless* atau bergaris *outline*), jenis karya, serta lokasi pengiriman mengikuti prompt pengguna.

## 1. Gaya Visual (*Lineless Cel-Shaded* Default vs Referensi)
- Bila prompt meminta *Lineless Cel-Shaded Flat Vector*: bangun pemisahan komponen tanpa outline komik (`stroke=None`), memakai kontras warna bidang solid `cel_palette(base_hex)` (2–3 tone bayangan + highlight via `layer.clip_area(...)`) serta micro-detail tajam.
- Bila referensi atau prompt meminta garis *outline*: gunakan stroke seragam yang rapi dan terkelompok di dalam `VectorGroup`.

---

## 2. Bézier Presisi (`PathBuilder`, `.smooth`, & Input `.svg`)
Hindari poligon patah bersegmen lurus untuk lengkungan organik; gunakan kurva Bézier native (`C`/`S`/`Q`/`T`/`A`/`Z`) atau `.smooth(points, closed=True, tension=0.35)` dengan `(x, y, "corner")` pada pucuk/sudut tajam.
- Jika sumbernya file `.svg` jadi (`work/artwork.svg`), jalankan:
  `python3 scripts/run_eps.py work/artwork.svg --out-dir output/<slug> --slug <slug>`

---

## 3. 5 Layer Semantik, Grouping `<g>`, & Konstruksi Sambungan Anti-Bug
1. **5 Layer Semantik**: `Layer_0_Background`, `Layer_1_Back_Accents`, `Layer_2_Ambient_Shadows` *(opsional; pada objek cutout jaga siluet luar tetap bersih tanpa bayangan blur)*, `Layer_3_Main_Subject`, `Layer_4_Foreground_Details`.
2. **Grouping Ketat**: Bungkus setiap kesatuan objek ke `with layer.group("Nama_Objek") as g:` atau `Motif("Nama_Objek")` agar menjadi `<g id="...">` di SVG & layer terstruktur di EPS.
3. **Tucking `5–15 px`**: Selipkan pangkal sambungan (`5–15 px`) di bawah penutupnya agar tidak muncul celah tipis saat zoom 400%.
4. **3-Split Z-Order untuk Wadah/Kontainer (`split_vessel`)**:
   Untuk pot tanaman, vas, mangkok, cangkir, keranjang, atau kotak terbuka, wajib gunakan `back, inside, front = layer.split_vessel("Nama_Wadah")`:
   - `back` $\rightarrow$ bibir belakang & media isi (tanah, kuah, air).
   - `inside` $\rightarrow$ isi di dalam wadah (batang, sedotan, sendok, topping) menancap ke media di `back`.
   - `front` $\rightarrow$ sabit bibir depan (`front_arc_band(...)`) & dinding depan wadah sehingga pangkal isi terbingkai di dalam wadah!
5. **Geometric Seam Coupling (`ellipse_chord_x` & `front_arc_band`)**:
   Untuk tutup di atas bola kaca/toples/topi/menara, hitung lebar eksak memakai `xL, xR, dx = ellipse_chord_x(cx, cy, rx, ry, y_seam)` + `front_arc_band`, lalu clip bayangan kontak tutup di dalam siluet induk (`layer.clip_area(host_silhouette, ...)`).

---

## 4. Photo Placeholder (`photo_placeholder`), Standar Magnific, & Validator Vektor Murni
- Gunakan `main.photo_placeholder(x, y, w, h, rx=32, obscured=False)` untuk template frame foto kotak catur abu-putih (`obscured=True` hanya bila posisi kotak foto tertutup sebagian dekorasi sehingga butuh sub-grup `Placeholder_Text_Guide`).
- **Standar Kualitas Magnific (Aman juga untuk Adobe Stock & Shutterstock)**:
  1. **Output 3 File Kembar Bernama Sama (`output/<slug>/`)**: `<slug>.svg`, `<slug>.eps` (`RGB`, `0.5 MB – 80 MB`), dan `<slug>.jpg` (`sRGB`, `2,000–10,000 px`, `4–100 MP`, `1.5 MB – 80 MB`, `300 PPI`).
  2. **DILARANG menaruh foto/bitmap** di dalam EPS/SVG (`<image>`, raster hidden, atau hasil *live trace* pada ilustrasi flat/geometris).
  3. **Grup & Penamaan Bahasa Inggris**: Setiap elemen terkelompok rapi dalam `VectorGroup` dengan nama deskriptif Bahasa Inggris; bebas objek tercecer di luar artboard.
  4. **Anti-Aset Terlalu Sederhana**: Ikon/elemen tunggal sederhana wajib dikemas menjadi **set/pack bertema** agar bernilai jual tinggi sekaligus memenuhi ukuran minimum EPS `>= 0.5 MB`.
  5. **Hak Cipta & Font**: 100% bebas merek/logo/perangkat ikonik (gunakan model generik terbaru, tanpa frame Polaroid/produk berhak cipta); gunakan hanya font komersial gratis di `fonts/`.
- **Syarat Lolos Validator Vektor (`run_vector.py`)**:
  1. Nol bitmap (`<image>`), nol transparansi (`opacity < 1`, `rgba`, `hsla`, `blend-mode`), & nol filter blur (`feGaussianBlur`, `drop-shadow`).
  2. Nol `<text>` font sistem mentah — konversi ke kurva via `text_outline(..., "fonts/...", ...)`.
  3. Kekayaan bentuk memadai (target `35–180+` bentuk Bézier agar siluet & ukuran EPS solid).
- Setelah `python3 scripts/run_vector.py work/vector_job.py`, wajib inspeksi visual `output/<slug>/<slug>.jpg` untuk memastikan sambungan wadah (`Containment`), tutup (`Seam`), dan komposisi presisi.
