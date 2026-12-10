# Arsitektur Vector Generator (`SVG + EPS`), Gaya Lineless Cel-Shaded, & Standar Microstock

Skill ini mengatur standar teknis pembuatan karya vektor komersial kembar **`.svg` + `.eps` (`EPSF-3.0`)** sekaligus dari satu sumber (`VectorScene` atau `.svg` terstruktur) agar hemat token, mudah diedit grupnya di Affinity/Illustrator/Canva, dan lolos QA microstock.

---

## 1. GAYA VISUAL UTAMA: LINELESS CEL-SHADED FLAT VECTOR *(TANPA OUTLINE KOMIK!)*
Untuk produksi otomatis **`AUTO MESIN`** (kecuali gambar referensi di `01_Wajib_Mirip` / `02_Referensi_Gaya` memang bergaya outline):
- **Tanpa Outline Tegas (`stroke=None` secara default):** Jangan membungkus komponen dengan garis pinggir gelap ala buku komik! Bentuk dan pemisahan antar-komponen dibangun dari **kontras warna bidang solid**, tumpukan *shape* yang bersih, **2–3 tone *cel-shading* tegas**, serta **highlight & micro-detail vektor tajam** (biji wijen, taburan, pantulan kilau, lipatan daun, serpihan es).
- **Sudut Pandang Rapi & Ramah Cutout:** Utamakan *Top-Down Flat-Lay* atau *3/4 Isometric* dengan komposisi objek utuh berdiri sendiri tanpa latar buram melebar ke pinggir kanvas.

---

## 2. BÉZIER PRESISI PENUH (`PathBuilder`, `.smooth`, SVG `d`)
AI **dilarang keras** mengganti lengkungan organik dengan poligon patah bersegmen lurus. Gunakan sistem kurva Bézier native engine (`C`/`S`/`Q`/`T`/`A`/`Z`):

```python
from engine import PathBuilder, cel_palette

pb = PathBuilder()
pb.M(320, 620)
pb.C(240, 500, 260, 320, 410, 250)
pb.S(590, 210, 640, 360)
pb.A(140, 90, 0, False, True, 520, 610)
pb.Z()
```
- **`.smooth(points, closed=True, tension=0.35)`** dengan `(x, y, "corner")` pada pucuk daun, potongan kue, lipatan pita, atau ujung kelopak menjaga ketajaman sudut sekaligus lekukan mengalir.
- **Input SVG Murni:** Jika membuat `.svg` langsung (`work/artwork.svg`), jalankan:
  `python3 scripts/run_eps.py work/artwork.svg --out-dir output/<slug> --slug <slug>`
  Mesin otomatis menjaga hirarki `<g id="...">` dan mengekspor `.svg` bersih + `.eps` 4K `pt` + `_preview.png` `3840 px @ 300 PPI`.

---

## 3. STRUKTUR LAYER, GROUPING `<g>`, OVERLAP `5–15px`, & UKURAN 4K
1. **5 Layer Semantik:**
   - `Layer_0_Background` — Latar solid `#FFFFFF` (untuk `CutoutObject`) atau latar pola / template (`FullDesign`).
   - `Layer_1_Back_Accents` — Aura bentuk solid, daun/ornamen latar belakang.
   - `Layer_2_Ambient_Shadows` — Hanya bila komposisi membutuhkan bayangan kontak solid bersih (di `CutoutObject`, jaga siluet luar tetap tajam & mudah di-cutout tanpa bayangan kabur!).
   - `Layer_3_Main_Subject` — Objek/desain utama (`60–75%` area kanvas).
   - `Layer_4_Foreground_Details` — Kilau (*specular highlight*), taburan kecil, frame placeholder IG, atau `text_outline`.
2. **Grouping Ketat Per Kesatuan Objek (`VectorGroup` & `Motif`):**
   - Bungkus tiap kesatuan objek dengan `with layer.group("Nama_Objek") as g:` atau `Motif("Nama_Objek")` — nama ini otomatis muncul sebagai `<g id="Nama_Objek">` di file **`.svg`** maupun layer `%AI9_DataStream` di **`.eps`**.
3. **Standar Resolusi Kembar (`4K pt` & `300 PPI`):**
   - Gunakan `VectorScene.from_ratio("1:1")` / `"4:5"` / `"16:9"`. Engine menormalisasi artboard `.svg` & `.eps` ke **4K dalam satuan `pt`** (sisi terpanjang **`3840 pt`**) serta merender `<slug>_preview.png` (`3840 px @ 300 PPI`).
4. **Anti-Gap Tucking `5–15px`:**
   - Bagian sambungan (tangkai masuk buah/pot, kuah di dalam bibir mangkok, isian roti lapis) **WAJIB menyelip `5–15 px`** di bawah penutupnya agar tidak muncul celah hairline saat zoom `400%`.

---

## 4. CEL-SHADING SOLID & PHOTO PLACEHOLDER CHECKERBOARD (`FeedIG`)
### A. Palet Perseptual `cel_palette(base_hex)`
```python
pal = cel_palette("#E11D48")
# pal["light"], pal["base"], pal["shade1"], pal["shade2"] -> gunakan tanpa stroke outline untuk gaya lineless!
```
- Kunci cahaya konsisten dari **Kiri-Atas (`top-left`)**, gunakan `layer.clip_area(siluet, ...)` untuk memotong bayangan blok `shade1`/`shade2` & highlight `light` secara rapi persis di dalam bentuk objek!

### B. Helper Kotak Catur `FeedIG` (`photo_placeholder`)
Untuk kategori **`FeedIG`** (`4:5` atau `1:1`), gunakan helper bawaan untuk slot tempat user menaruh foto:
```python
main.photo_placeholder(110, 140, 780, 620, rx=32, obscured=False)
```
- Secara otomatis membangun `VectorGroup("Photo_Placeholder_Frame")` berisi kotak-kotak catur **abu-putih (`#E2E8F0` / `#FFFFFF`)** yang ter-clip rapi.
- **`obscured=False` (Default):** Bila kotak catur terbuka lebar dan langsung jelas terbaca sebagai slot foto $\rightarrow$ **cukup kotak catur saja tanpa teks!**
- **`obscured=True`:** Aktifkan **HANYA jika** kotak catur tertutup sebagian oleh pita/wave/dekorasi sehingga area foto kurang kentara $\rightarrow$ otomatis membuat sub-grup terpisah `Placeholder_Text_Guide` berisi badge + teks ter-outline `"PLACE IMAGE"` agar pembeli tetap paham & mudah mematikannya.

---

## 5. LARANGAN ANTI-REJECT MICROSTOCK (SVG + EPS DUAL GUARD)
Validator menolak build jika menemukan:
1. Bitmap/raster (`<image>`), alpha (`opacity < 1`, `rgba`, `hsla`, `blend-mode`), atau filter blur (`feGaussianBlur`, `drop-shadow`).
2. Teks font sistem mentah (`<text>`) — wajib konversi kurva memakai `text_outline(..., "fonts/Fredoka-Bold.ttf" | "fonts/Nunito-Bold.ttf", ...)`.
3. Jumlah primitive terlalu sedikit (`< 12` shapes) — untuk hasil komersial kaya detail targetkan **25–150+ bentuk Bézier**.
