# Pola Seamless, Isometric 3D Z-Sort, & Komposisi Simetri Vektor

Gunakan modul khusus di `engine` (`SeamlessTile`, `IsoScene`, `radial_repeat`, `mirror_x`, `mirror_y`) untuk membangun desain berulang kompleks dengan hanya 40–80 baris Python — jauh lebih hemat token ketimbang menulis ratusan elemen XML manual.

---

## 1. SEAMLESS SURFACE PATTERN (`SeamlessTile`)
Pola berulang tanpa sambungan adalah salah satu produk Microstock terlaris (tekstil, *wallpaper*, *wrapping paper*, kemasan).

### A. Prinsip 3 Skala Motif & Komponen `Motif`
Rancang motif di sekitar titik pusat lokal `(0, 0)` memakai `Motif()` dengan kurva Bézier kaya & cel-shading berlapis:
1. **Hero Motifs (Besar)**: Subjek utama paling detail (bunga utama, satwa, ikon besar). Tempatkan merata dengan `place_half_drop` atau `place_brick` atau penempatan manual di `tile.main_layer`.
2. **Secondary Motifs (Sedang)**: Daun pendamping, kuncup, cabang lengkung untuk menghubungkan ruang kosong antar hero motif.
3. **Filler Accents (Kecil)**: Titik biji, kelopak mini, bintang kecil, sulur halus di `tile.filler_layer` agar ritme negatif/positif terasa seimbang.

### B. Penempatan Toroidal 9-Arah Otomatis
```python
from engine import VectorScene, Motif, SeamlessTile, export_eps_and_preview

scene = VectorScene(1000, 1000, name="Botanical_Seamless", is_pattern=True)
tile = SeamlessTile(scene, bg_color="#FDF8F2")

tile.place_half_drop(tile.main_layer, hero_motif, cols=2, rows=2, scale=0.95, jitter_rot=14, seed=7)
tile.place_brick(tile.back_layer, leaf_motif, cols=4, rows=3, scale=0.82, jitter_rot=20, seed=12)
tile.place(tile.filler_layer, berry_motif, 0, 0, scale=0.9)       # Tepat di ke-4 sudut!
tile.place(tile.filler_layer, berry_motif, 500, 0, scale=0.85)    # Tepat membelah tepi atas-bawah!
```
- Jangan takut meletakkan motif tepat menabrak tepi (`x=0`, `x=1000`, `y=0`, `y=1000`) atau sudut `(0, 0)`! `tile.place(...)` otomatis menggandakan motif secara toroidal ke sisi seberang sehingga sambungan menyatu `100%` dan ter-clip bersih tepat di batas kanvas (`0..W`, `0..H`).

### C. ATURAN WAJIB ANTI-SEAM GELOMBANG LATAR (*PERIODIC EDGE RULE*)
> [!WARNING]
> **Kesalahan Paling Sering pada Seamless Pattern:** menggambar gelombang/garis horizontal atau vertikal langsung di `tile.back_layer` dengan titik awal kiri berbeda tinggi/kemiringan dari titik akhir kanan (contoh: mulai `y=215` di kiri, berakhir `y=285` di kanan). Saat di-tile `2×2`, akan muncul **garis potong (*visible seam cut*)**!

**Cara Benar untuk Gelombang / Garis Kontinu Latar:**
1. Nilai `y(0)` dan `y(W)` **WAJIB IDENTIK** (sama persis!) beserta turunan sudut tangen masuk & keluarnya (`slope_left == slope_right`), contoh kurva periodik 2 siklus penuh dari `x=0` ke `x=W`:
   ```python
   # 100% periodik pada x=0 dan x=1000 (keduanya start/end di y=220 dengan slope horizontal)
   bg.path("M 0,220 C 125,180 125,180 250,220 S 375,260 500,220 S 625,180 750,220 S 875,260 1000,220",
           fill=None, stroke="#EADBC8", stroke_width=8)
   ```
2. **ATAU** jadikan elemen aksen belakang sebagai `Motif` berpusat di `(0,0)` dan letakkan via `tile.place(...)`.

### D. Wajib Generate & Cek Visual `tiled_proof.png`
Setiap job pattern **WAJIB** mengisi `tiled_proof_path=f"work/{SLUG}_tiled_proof.png"` di `export_eps_and_preview(...)`:
```python
export_eps_and_preview(scene, out_dir=OUT_DIR, slug=SLUG, tiled_proof_path=f"work/{SLUG}_tiled_proof.png")
```
Buka & inspeksi langsung `work/<slug>_tiled_proof.png` (grid `2×2`): pastikan **ZERO garis patahan vertikal/horizontal** dan tidak ada motif bertabrakan aneh di garis sambungan! Jangan simpan `tiled_proof` ke dalam `output/<slug>/` karena folder deliverables hanya boleh berisi tepat `1 .eps` + `1 _preview.png`.

---

## 2. ISOMETRIC 3D VECTOR (`IsoScene`) + KURVA BÉZIER
Untuk ilustrasi *Fintech, Cloud Server, Data Dashboard, Logistic, E-Commerce, Smart Home*:

```python
from engine import VectorScene, IsoScene, PathBuilder, cel_palette

scene = VectorScene(1000, 1000, name="Iso_Analytics")
iso = IsoScene(scene, origin_x=500, origin_y=360, unit_px=42.0)

# Base plinth & server blocks (otomatis di-sort dari belakang ke depan via Painter's Z-sort!)
iso.box(-3.2, -2.2, 0.0, 6.4, 4.4, 0.45, "#CBD5E1", outline="#334155")
iso.box(-1.8, -1.2, 0.45, 2.2, 2.2, 2.4, "#2563EB", outline="#0F172A")
iso.box(0.8, 0.2, 0.45, 1.6, 1.4, 1.5, "#10B981", outline="#0F172A")
main_lyr = iso.flush("Layer_3_Main_Subject")
```
- `IsoScene.box` otomatis mewarnai sisi atas (`light`), sisi depan-kiri (`base`), sisi depan-kanan (`shade1`), lalu mengurutkan kedalaman secara benar agar objek depan tidak tertimpa objek belakang.
- **Gabungkan dengan Proyeksi Titik & Bézier Mulus (`iso.pt(x, y, z)`)**: Untuk kabel lengkung yang mengalir dari blok server ke kartu melayang, grafik gelombang 3D, atau elips koin/silinder pada bidang atas, hitung koordinat 2D layarnya dengan `p1 = iso.pt(x1, y1, z1)`, `p2 = iso.pt(x2, y2, z2)` lalu gambar dengan `PathBuilder` (`main_lyr.smooth(...)` atau `.C(...)`) — dan letakkan bayangan jatuh (*drop platform shadow*) di `Layer_2_Ambient_Shadows` dengan koordinat `z=0`!

---

## 3. SIMETRI RADIAL & CERMIN (`radial_repeat`, `mirror_x`, `mirror_y`)
Jangan pernah mengulang koordinat kelopak mandala, jeruji roda gigi, sinar matahari, serpihan salju, atau lencana secara manual! Bangun **1 motif detail dengan lekukan Bézier penuh**, lalu gandakan secara presisi:
```python
from engine import radial_repeat, mirror_x

radial_repeat(layer, lotus_petal_motif, cx=500, cy=500, count=12, radius=140, start_deg=0, scale=1.0)
mirror_x(layer, floral_wing_motif, axis_x=500, y=500, scale=1.0)
```
- `radial_repeat` memutar dan memposisikan `N` salinan identik tepat sekeliling `(cx, cy)`.
- `mirror_x` dan `mirror_y` mencerminkan objek persis simetris kanan-kiri atau atas-bawah — ideal untuk emblem heraldik, kupu-kupu, sayap logo, dan gerbang arsitektur klasik.
