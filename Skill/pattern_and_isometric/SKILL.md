---
name: eps-pattern-and-isometric
description: >-
  Optional technical skill for creating seamless vector patterns (SeamlessTile),
  cutout object compositions, Instagram photo-placeholder feeds, and isometric
  vector scenes (IsoScene) in EPS-Maker.
---

# Skill Pattern Seamless, Cutout, Template Feed, & Isometrik

> **Catatan Opsional**: Panduan teknis khusus untuk pola berulang tanpa sambungan, aset cutout bersih, template frame foto, dan ilustrasi isometrik.

## 1. Aset `CutoutObject`
- Latar belakang polos putih bersih `#FFFFFF` (`Layer_0_Background`), bebas bayangan blur meluas ke pinggir kanvas.
- Setiap bagian utama dikelompokkan dalam `VectorGroup` terpisah agar mudah di-cutout atau diedit warnanya.
- Safe margin `6%–10%` di keempat sisi (`~68–80%` okupansi kanvas), rasio `1:1` atau `4:3`.

---

## 2. `SeamlessPattern` Tanpa Sambungan (`SeamlessTile`)
```python
from engine import VectorScene, Motif, SeamlessTile, export_eps_and_preview

scene = VectorScene(1000, 1000, name="Tropical_Pattern", is_pattern=True)
tile = SeamlessTile(scene, bg_color="#FDF8F2")
tile.place_half_drop(tile.main_layer, hero_motif, cols=2, rows=2, scale=0.95, jitter_rot=14, seed=7)
tile.place_brick(tile.back_layer, leaf_motif, cols=4, rows=3, scale=0.82, jitter_rot=20, seed=12)
```
- Gunakan 3 skala motif (Hero, Secondary, Filler) berpusat di `(0, 0)`.
- **Anti-Seam Gelombang Latar**: pastikan `y(0) == y(W)` dan kemiringan tangen tepi kiri-kanan sama (`slope_left == slope_right`).
- **Auto Boolean Canvas Cut**: `export_eps_and_preview` otomatis memotong vektor keluar batas kanvas tanpa `Clipping Mask` (bebas *ghost bounding box*).
- Selalu render & inspeksi visual proof `2×2` (`tiled_proof_path="work/<slug>_tiled_proof.png"`) hingga 0 garis sambungan sebelum menghapus file sementara di `work/`.

---

## 3. Template `FeedIG` (`4:5` / `1:1`)
- Gunakan koordinat proporsional (`VectorScene.from_ratio("4:5")` $\rightarrow$ `3072×3840 pt`) dengan `Layer_0_Background`, `Layer_1_Back_Accents`, `Layer_3_Main_Subject` (`main.photo_placeholder(...)`), dan `Layer_4_Foreground_Details` (`text_outline`).

---

## 4. Isometrik (`IsoScene`) & Simetri (`radial_repeat`, `mirror_x`, `mirror_y`)
- Pakai `IsoScene` untuk objek 3D isometrik dengan warna atas (`light`), depan-kiri (`base`), depan-kanan (`shade1`), Z-sort otomatis via `iso.flush(...)`.
- Pakai `radial_repeat`, `mirror_x`, & `mirror_y` untuk mandala, kelopak bunga, atau komposisi simetris presisi.
