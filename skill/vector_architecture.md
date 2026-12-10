# Arsitektur Vektor Murni, Bézier Presisi, & Standar Microstock Anti-Reject

Skill ini mengatur standar teknis pembuatan karya `.eps` (`EPSF-3.0`) kelas komersial (Shutterstock, Adobe Stock, Freepik, Vecteezy) menggunakan engine Python `EPS-Maker` agar hemat token tanpa mengorbankan keluwesan lekukan Bézier sedikit pun.

## 1. ATURAN UTAMA BÉZIER: PRESISI PENUH (DILARANG OVER-SIMPLIFY!)
AI **dilarang keras** mengganti kurva organik dengan poligon patah bersegmen lurus (`polygon(...)`). Gunakan sistem kurva Bézier native engine (`C`/`S`/`Q`/`T`/`A`/`Z`):

### A. `PathBuilder` (Kontrol Penuh Cubic Bézier & Arcs)
Setiap perintah menulis koordinat floating-point langsung ke operator `curveto` PostScript:
```python
from engine import PathBuilder, cel_palette

pb = PathBuilder()
pb.M(320, 620)
pb.C(240, 500, 260, 320, 410, 250)   # Cubic Bezier dengan 2 control handle
pb.S(590, 210, 640, 360)             # Smooth reflected Cubic Bezier
pb.A(140, 90, 0, False, True, 520, 610)  # Exact SVG elliptical arc -> auto-cubic!
pb.Z()
```
- **Mendukung `.Q(qx, qy, x, y)`** (auto-konversi ke Cubic tanpa kehilangan kelengkungan).
- **Mendukung `.d("M ... C ... S ... A ... Z")`** bila ingin menempelkan potongan path SVG kompleks secara langsung.

### B. `smooth_bezier_spline` dengan Anchor Sudut Tajam (`"corner"` Cusp)
Untuk siluet baju, rambut, kelopak bunga, daun, gelombang fluida, asap, pita, atau lipatan kain dalam ~4 baris Python saja (hemat puluhan tag `<path>` XML):
```python
pts = [
    (500, 180, "corner"),  # Ujung runcing tajam (cusp!)
    (610, 310),            # Titik mulus (smooth tangent otomatis)
    (585, 510),
    (500, 620, "corner"),  # Pangkal tajam
    (415, 510),
    (390, 310),
]
layer.smooth(pts, closed=True, tension=0.35, fill=pal["base"])
```
- Gunakan `(x, y)` untuk lengkungan mengalir mulus berkesinambungan.
- Gunakan `(x, y, "corner")` pada pucuk daun, dagu, lipatan lipstik/kerah, siku lipatan pita, atau ujung kelopak agar lekukan tetap tajam presisi!

### C. Opsi Import `.svg` Bersih
Jika ingin mengonversi desain `.svg` murni ke `.eps`, cukup jalankan:
`python3 scripts/run_eps.py work/artwork.svg --out-dir output/<slug> --slug <slug>`
Parser (`parse_svg_string`) menjaga penuh kurva `C/S/Q/T/A/Z`, `transform`, dan gradien, serta otomatis memblokir elemen ilegal (`<image>`, `opacity < 1`, `<filter>`, `<text>`).

---

## 2. STRUKTUR 5 LAYER SEMANTIK & OVERLAPPING ANTI-GAP (5–15px TUCKING)
2. `Layer_0_Background` — Latar solid atau gradient opaque ukuran penuh kanvas + elemen atmosfer luas (`z=0`).
3. `Layer_1_Back_Accents` — Aura cahaya solid, blob dekoratif, dedaunan belakang, awan/ornamen latar.
4. `Layer_2_Ambient_Shadows` — Bayangan kontak (*contact shadow*) di bawah kaki/alas objek dengan bentuk elips/polygon warna gelap hangat/dingin yang serasi (**tetap Solid Hex opaque, BUKAN alpha/rgba!**).
5. `Layer_3_Main_Subject` — Subjek hero utama (`60–75%` area kanvas), bagian belakang dulu baru bagian depan.
6. `Layer_4_Foreground_Details` — Kilau (*specular highlight*), partikel vektor, garis kontur/rim luar, elemen bingkai depan, atau badge teks ber-outline.

### Grouping Per Kesatuan Objek (`VectorGroup` & `Motif`)
- Setiap kesatuan objek (mis. `Car`, `Vas_Bunga`, `Karakter_Utama`, `Server_Rack`, `Badge_Label`) **WAJIB** dibungkus ke dalam grup bernama memakai `with layer.group("Nama_Objek") as g:` atau `Motif("Nama_Objek")` (yang otomatis tersimpan sebagai `VectorGroup` saat ditempatkan dengan `add_motif`).
- `IsoScene.box(..., name="...")` juga otomatis membungkus ke-3 sisi kotak isometriknya ke satu `VectorGroup` bernama, dan shape yang memiliki `fill` + `stroke` diekspor menjadi **1 path tunggal** di PostScript (bukan 2 path terpisah).

### Ukuran Kanvas Default: Wajib 4K (`pt`) & Thumbnail `300 PPI`
- Gunakan `VectorScene.from_ratio("16:9")` / `"1:1"` / `"9:16"` / `"4:3"` / `"3:2"` / `"4:5"` (atau default `VectorScene()` = `3840 × 3840 pt`).
- Jika mendesain di koordinat bersih seperti `1000 × 1000` atau `1600 × 900`, `export_eps_and_preview()` **otomatis meng-upscale vektor tanpa kehilangan detail** (`ensure_4k_pt`) agar artboard `.eps` akhir selalu beresolusi **4K dengan satuan `pt`** (sisi panjang `3840 pt`: misalnya `3840×3840 pt`, `3840×2160 pt`, `2160×3840 pt`, `3840×2560 pt`) dan `_preview.png` selalu dirender **4K (`3840 px` sisi panjang) @ `300 PPI` (bukan DPI)**!

### Aturan Overlap / Tucking 5–15px & Outline Bersih
- **Anti Celah Garis Rambut (*Zero Hairline Gap*)**: Bagian sambungan seperti leher masuk ke kerah baju, tangkai bunga masuk ke dalam pot/vas, tangan masuk ke lengan baju, atau kelopak di belakang kepala bunga **WAJIB disisipkan masuk (tuck) sedalam `5–15 px` di bawah layer penutupnya**! Jangan meletakkan dua path saling bersentuhan tepi persis (*butt-joint*) karena zoom `400%` akan menampilkan celah tipis.
- **Outer Ink Outline Aman Cel-Shading**: Jika desain bergaya *flat vector + ink line*, gambar dahulu siluet fill + shading (lewat `clip_area`), lalu tambahkan path penutup di atasnya dengan `fill=None, stroke=pal["outline"], stroke_width=3.5` agar garis tepi tidak terpotong setengah oleh layer bayangan dalam!

---

## 3. CEL-SHADING 3-TONE SOLID & GRADIENT EPS NATIVE (`shfill`)
### A. Palet Perseptual `cel_palette(base_hex)`
Jangan menggelapkan warna cukup dengan menggeser slider hitam (menghasilkan abu-abu kotor). Panggil:
```python
pal = cel_palette("#E11D48")
# -> pal["light"], pal["base"], pal["shade1"], pal["shade2"], pal["outline"]
```
- **Light Source Lock**: Kunci arah cahaya konsisten dari **Kiri-Atas (`top-left`)**. Semua `light` rim berada di tepi kiri-atas; `shade1` & `shade2` di kanan-bawah; dan *contact shadow* jatuh sedikit ke kanan-bawah.
- Gunakan `layer.clip_area(silhouette_segs, fn=lambda c: ...)` untuk memotong bayangan `shade1`/`shade2` dan pantulan `light` secara rapi persis di dalam siluet subjek tanpa bocor keluar!

### B. Gradien Vektor Native (Zero Rasterization)
Untuk gaya modern editorial/botanical/abstract fluid yang memakai gradien halus, gunakan `linear_gradient` atau `radial_gradient` dengan warna 100% solid opaque `#RRGGBB`:
```python
grad = linear_gradient(0, 0, 1000, 1000, [(0.0, "#FDE68A"), (0.55, "#F97316"), (1.0, "#9A3412")])
glow = radial_gradient(500, 480, 260, [(0.0, "#FFFBEB"), (1.0, "#F59E0B")], fx=440, fy=420)
```
Di file `.eps`, engine mengekspor native PostScript `shfill` (Type 2 & Type 3 Shading) — 100% vektor murni tanpa efek transparan!

---

## 4. LARANGAN KETAT ANTI-REJECT MICROSTOCK (AUTOMATED GUARD)
Validator `export_eps_and_preview()` otomatis **MENGHENTIKAN & MENOLAK** build jika mendeteksi:
1. **Bitmap / Raster (`<image>`)**: Dilarang total! 100% harus vektor.
2. **Semi-Transparansi / Alpha (`opacity < 1`, `rgba`, `hsla`, `blend-mode`)**: Dilarang total di `EPS-10` karena memecah path jadi kotak raster (*flattening artifacts*). Selalu simulasikan transparansi dengan tint warna solid harmonis (aturan komposisi 60-30-10).
3. **Efek Filter Raster (`feGaussianBlur`, `drop-shadow`)**: Dilarang total! Simulasikan pendaran dengan lingkaran konsentris gradien warna background atau cel-shading berlapis.
4. **Font Mentah (`<text>`)**: Dilarang total! Jika desain membutuhkan tipografi (label/badge/kutipan), **WAJIB** konversi jadi path Bézier murni memakai font OFL yang sudah tersedia di repo (`fonts/Fredoka-Bold.ttf` atau `fonts/Nunito-Bold.ttf`):
   ```python
   fg.text_outline("BOTANICAL", "fonts/Fredoka-Bold.ttf", 500, 820, size=56, fill="#1E293B", align="center")
   ```
5. **AI-Slop Terlalu Sederhana**: Engine menolak desain jika jumlah path kurang dari `12` (`strict_min_shapes=12`). Untuk hasil komersial yang layak jual, targetkan **25–150+ path kaya detail** (menggunakan pengulangan `Motif`, lipatan Bézier sekunder, cel-shading, serta partikel aksen rapi).
6. **Margin & Skala Kanvas**: Untuk ilustrasi tunggal (non-pattern), pastikan subjek hero mengisi **60–75%** kanvas dan beri margin aman **5–8%** (`50–80 px` pada kanvas `1000×1000`) dari semua tepi.
