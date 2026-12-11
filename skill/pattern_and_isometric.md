# Panduan Kategori Mesin (`CutoutObject`, `SeamlessPattern`, `FeedIG`), Isometrik, & Simetri

Catatan: Aturan **2 Kategori Fokus** berikut berlaku khusus saat **`AUTO MESIN`** (ketika folder `01_Wajib_Mirip` & `02_Referensi_Gaya` kosong). Jika ada gambar referensi di `01_Wajib_Mirip` atau `02_Referensi_Gaya`, **ikuti referensi tersebut secara fleksibel**.

---

## 1. KATEGORI AUTO #1: `CutoutObject` (Objek / Ilustrasi Siap Cutout ~50%)
- **Tujuan Komersial:** Aset vektor objek tunggal atau komposit utuh siap potong / tempel (kuliner, alat kopi, perlengkapan studio, gadget meja, tanaman pot, ikon editorial 3D isometrik) bergaya **Lineless Cel-Shaded Flat Vector** tanpa outline komik.
- **Rasio:** `1:1` (`3840x3840 pt`) atau `4:3`.
- **Aturan Wajib Cutout:**
  - Latar belakang wajib **polos putih bersih `#FFFFFF`** (`Layer_0_Background`), **bebas pemandangan latar belakang ramai**, dan **bebas bayangan blur meluas** ke kanvas.
  - Setiap komponen utama diisolasi dalam `VectorGroup` bernama (`Mangkok`, `Isi_Mie`, `Sendok`, `Topping_Daun`) agar mudah di-cutout atau diwarnai ulang per bagian di `.svg` & `.eps`.
  - Margin aman **6–10%** di ke-4 sisi (`object occupies ~68–80%`).

---

## 2. KATEGORI AUTO #2A: `SeamlessPattern` (`FullDesign`, ~25%)
Pola berulang tanpa sambungan (`1:1`, `3840x3840 pt`) memakai **`SeamlessTile`**:
```python
from engine import VectorScene, Motif, SeamlessTile, export_eps_and_preview

scene = VectorScene(1000, 1000, name="Tropical_Lineless_Pattern", is_pattern=True)
tile = SeamlessTile(scene, bg_color="#FDF8F2")
tile.place_half_drop(tile.main_layer, hero_motif, cols=2, rows=2, scale=0.95, jitter_rot=14, seed=7)
tile.place_brick(tile.back_layer, leaf_motif, cols=4, rows=3, scale=0.82, jitter_rot=20, seed=12)
```
- Bangun **3 skala motif lineless** (Hero, Secondary, Filler Accents) berpusat di `(0, 0)` dengan `cel_palette` solid tanpa outline komik.
- **Aturan Wajib Anti-Seam Kurva Latar:** Jika membuat gelombang horizontal/vertikal di `tile.back_layer`, pastikan `y(0) == y(W)` serta kemiringan tangen kiri & kanan persis identik (`slope_left == slope_right`).
- **Potong Tepi Kanvas Otomatis (Tanpa Clipping Mask!)**: `export_eps_and_preview` otomatis memotong (*boolean vector cut*) seluruh objek yang melebihi batas kanvas `[0, 0, W, H]` pada rasio apa pun (`1:1`, `4:5`, `16:9`, dll.), jadi bebas *ghost bounding box* & bebas layer `Clipping Mask` saat dibuka di Affinity/Illustrator.
- **Wajib Inspeksi Visual `2×2` Proof:** `export_eps_and_preview(..., tiled_proof_path=f"work/{SLUG}_tiled_proof.png")` — periksa visual sambungan `2×2` di `work/` hingga **nol garis potong**, jangan ikut sertakan file proof ke folder `output/<slug>/`.

---

## 3. KATEGORI AUTO #2B: `FeedIG` (`FullDesign` IG Photo Placeholder Template, ~25%)
Template siap pakai untuk Feed Instagram (**`4:5`** misalnya koordinat desain `1080×1350` -> otomatis 4K `3072×3840 pt`, atau **`1:1`** `1080×1080` -> `3840×3840 pt`) di mana pembeli **tinggal memasukkan gambar/foto** ke dalam slot frame.
- **Struktur Layer Template IG Feed:**
  1. `Layer_0_Background`: Palet flat/gradient harmonis + bingkai luar estetis.
  2. `Layer_1_Back_Accents`: Bentuk gelombang fluida lineless, blok kartu, pita aksen sudut.
  3. `Layer_3_Main_Subject`: Slot tempat foto utama menggunakan **`main.photo_placeholder(...)`**:
     - Berisi grid **kotak-kotak catur (*checkerboard*)** rapi ter-clip di dalam `VectorGroup("Photo_Placeholder_Frame")`.
     - **JIKA jelas terlihat (area foto besar/terbuka):** Biarkan **kotak catur saja (`obscured=False`)** — bersih dan langsung dipahami!
     - **JIKA letaknya tertutup sebagian / kurang jelas karena elemen dekoratif lain:** Set **`obscured=True`** agar muncul sub-grup terpisah `Placeholder_Text_Guide` dengan teks outline singkat (`"PLACE IMAGE"`), sehingga mudah dimatikan pembeli setelah menaruh foto.
  4. `Layer_4_Foreground_Details`: Elemen dekoratif mengambang (`VectorGroup` ikon, stiker flat lineless, tombol pill/badge minimal `text_outline` `1–3` kata promo opsional).

---

## 4. ISOMETRIC (`IsoScene`) & SIMETRI (`radial_repeat`, `mirror_x`, `mirror_y`)
- **`IsoScene`:** Tetap tersedia untuk objek cutout isometrik maupun referensi Drive (`01_Wajib_Mirip` / `02_Referensi_Gaya`). Gunakan warna solid sisi atas (`light`), depan-kiri (`base`), depan-kanan (`shade1`), Z-sort otomatis via `iso.flush(...)`, dan opsional tanpa dark stroke (`outline=None`) untuk tampilan *clean lineless 3D*.
- **`radial_repeat` / `mirror_x` / `mirror_y`:** Wajib dipakai untuk kelopak bunga, mandala, ornamen piring, atau komposisi simetris agar hemat token & presisi.
