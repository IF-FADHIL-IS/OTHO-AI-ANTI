# AUDIT PEMULIHAN KONTEKS — OHTO AI LIVE2D ANTIGRAVITY

**Tanggal Audit:** 2026-12-23  
**Workspace:** `C:\Users\LENOVO X13\Downloads\OHTO_AI_LIVE2D_ANTIGRAVITY`  
**Mode:** Audit & Pemulihan Konteks (Read-Only — tidak ada kode produksi, layer, PSD, rig, keyform, atau aset karakter yang diubah)  
**Revisi Aktif:** `v3.1` (`round4_restored_r2_anatomy_with_v3_rotation_and_scale_fix`)

---

## 1. Kondisi Proyek Saat Ini

### 1.1 Ringkasan Teknis & Status Ekspor Native
| Komponen | Nilai Terverifikasi | Sumber |
|---|---|---|
| Canvas Master | `832 × 1248 px`, RGBA 8-bit | [layer_manifest.json](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/layer_manifest.json) |
| Layer & Keyform Manifest | **67** valid (**51** layer utama + **16** keyform di `keyforms/`) | `validate_project.py` & `layer_manifest.json` |
| PNG di `02_layers_png/` root | 53 file (51 layer manifest + 2 flat ref tas `Accessory_Bag_Body_Flat_Ref.png`, `Accessory_Bag_Strap_Flat_Ref.png`) | Disk inspection |
| Aset direferensikan `index.html` | **60** asset (`LAYER_NAMES`) | [index.html](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/08_live2d_rig/index.html) |
| Parameter Live2D | **22** parameter (`ParamAngleX` ±90°, `ParamAngleY` ±25°, `ParamAngleZ` ±20°, dll.) | [rig_config.json](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/08_live2d_rig/rig_config.json) |
| Mapping VTube Studio | **13** binding | `rig_config.json` |
| Master PSD | Valid, PSD v1, 8-bit RGBA PackBits RLE, **95** layer/group entries, **2.173.574 bytes** (~2,07 MiB / 2,17 MB) | [OHTO_AI_MASTER_LIVE2D.psd](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd) |
| Status Tas / Tali | Default **OFF** (`bag_default_visible: false`, `bag_removed_in_final: true`, `bag: false`); arsip aset lama tetap disimpan | Manifest, rig config, `index.html` |
| `moc3_exported` | **`false`** | `rig_config.json` (`native_cubism_status`) |
| `cmo3_exported` | **`false`** | `rig_config.json` (`native_cubism_status`) |
| `vtube_studio_verified` | **`false`** | `rig_config.json` (`native_cubism_status`) |

> **Status Kejujuran Kompatibilitas:** Model **belum siap** digunakan langsung di VTube Studio/OBS sebagai file native Live2D (`.moc3` / `.model3.json` / `.physics3.json` / `.exp3.json` belum ada). Paket saat ini adalah **rig interaktif Web/Canvas 2.5D + PSD berlapis tervalidasi** sebagai blueprint impor ke Live2D Cubism Editor.

### 1.2 Hasil Validasi Otomatis Terakhir
Eksekusi read-only `python -B tools/validate_project.py` (exit code **0**, `[PASS]`):
- `[CHECK 1]` Protected PNG SHA-256 identity: **36 checked** — seluruhnya cocok byte-for-byte terhadap `backup_round3_pre_head_ear_fix`.
- `[CHECK 2]` Manifest PNGs validated: **67 layers+keyforms** (832×1248 RGBA, alpha tidak kosong).
- `[CHECK 3]` PSD structural validation: `valid=True`, `layers=95`, `bytes=2173574`.
- `[CHECK 4]` `rig_config.json` validated: `22 params`, `13 VTS mappings`, flag `moc3_exported: false` jujur, semua keyform tersedia.
- `[CHECK 5]` `index.html` validated: `60 referenced assets`, default `bag: false`, checkbox `bagToggle` tidak tercentang.
- `[CHECK 6]` `Head_Eye_Left_Lashes` & `Head_Eye_Right_Lashes`: **0 leaked iris pixels** di zona tengah/lengkung bawah.
- **Error:** 0 | **Warning:** 0 | **Test gagal:** 0.

> **Keterbatasan Skrip Validasi:** `validate_project.py` tidak memeriksa artefak visual (celah rambut, smudge pipi, gerigi profil rambut, halo putih di tepi leher), tidak memeriksa keselarasan pivot mulut terhadap centroid PNG aktual, tidak memeriksa sinkronisasi isi dokumentasi (`README_DOKUMENTASI_FINAL.md`, `ASSET_MAP.md`, `<title>` HTML), dan tidak memverifikasi ekspor Cubism/VTube Studio.

### 1.3 Status Penyimpanan Perubahan Terakhir
Urutan timestamp membuktikan perubahan terakhir dari akun sebelumnya **sudah tersimpan lengkap dan konsisten secara kronologis** (seluruhnya tanggal `2026-12-23`):
1. `16:36:45` — `tools/rebuild_head_ears_and_rig.py`
2. `16:37:09` — `tools/validate_project.py`
3. `16:37:10` — `tools/capture_qa_screenshots.py`
4. `16:37:35` — `deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd`, `reconstructed_face_keyforms_qa.png`, `preview_fullbody_FINAL.png`, `preview_head_closeup.png`
5. `16:37:36` — `deliverables/layer_manifest.json`
6. `16:37:43` — `deliverables/08_live2d_rig/rig_config.json`
7. `16:39:55` — `deliverables/08_live2d_rig/index.html` (memuat perbaikan `projectHead3D`, flat bypass, `Upper Body` zoom, dan `nearEarX: 19.5`)
8. `16:40:05`–`16:40:15` — 31 screenshot QA utama (`SHOTS`)
9. `16:40:15`–`16:40:17` — 5 sheet QA gabungan terbaru v3.1
10. `16:41:12` — `deliverables/README_DOKUMENTASI_FINAL.md` (header diperbarui ke `v3.1`, namun sebagian isi Bagian 4 masih teks lama)

---

## 2. Daftar File Penting yang Ditemukan

### 2.1 Dokumentasi & Referensi
| File | Ukuran | LastWriteTime | Catatan |
|---|---:|---|---|
| [README_DOKUMENTASI_FINAL.md](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/README_DOKUMENTASI_FINAL.md) | 7.678 B | 16:41:12 | Header v3.1/95 entries; Bagian 4 masih memuat teks lama (12 screenshot, 51 layer, ±30° max) |
| [ASSET_MAP.md](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/ASSET_MAP.md) | 5.356 B | 14:01:45 | Belum diperbarui sejak ronde awal (masih menulis 77 entries PSD) |
| [00_ORIGINAL_OHTO_AI_REFERENCE.webp](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp) | 139.838 B | 13:32:12 | **Source of Truth** identitas (1211×1299 RGB) |
| `Paket_Lengkap_Referensi_Ohto_Ai/01`–`05_*.png` | 2,18–2,38 MB | 13:32:12 | Konsep AI tambahan (bukan acuan resmi) |
| [Ohto Ai Live2D Character Sheet.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/Paket_Lengkap_Referensi_Ohto_Ai/06_ADDITIONAL_PRODUCTION_SHEETS/Ohto%20Ai%20Live2D%20Character%20Sheet.png) | 2.150.157 B | 13:57:07 | Lembar produksi tambahan (terverifikasi ada) |
| [README_PAKET_REFERENSI_OHTO_AI.txt](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/Paket_Lengkap_Referensi_Ohto_Ai/README_PAKET_REFERENSI_OHTO_AI.txt) | 2.614 B | 13:32:12 | Pedoman prioritas sumber & target QA |
| [ADDENDUM_REFERENSI_KONSEP.txt](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/Paket_Lengkap_Referensi_Ohto_Ai/ADDENDUM_REFERENSI_KONSEP.txt) | 892 B | 13:32:12 | Peringatan agar tidak menyalin otomatis panel AI concept |

### 2.2 Pipeline, Rig & Output Utama
| File | Ukuran | LastWriteTime | Peran |
|---|---:|---|---|
| [index.html](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/08_live2d_rig/index.html) | 60.009 B | 16:39:55 | Viewer & renderer rig Web/Canvas 2.5D v3.1 (memuat `projectHead3D`) |
| [rig_config.json](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/08_live2d_rig/rig_config.json) | 12.290 B | 16:37:43 | 22 parameter, pivot, hierarki deformer, physics, 13 VTS mapping |
| [layer_manifest.json](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/layer_manifest.json) | 28.389 B | 16:37:36 | Manifest 51 layer + 16 keyform + kontur wajah + validasi PSD |
| [OHTO_AI_MASTER_LIVE2D.psd](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd) | 2.173.574 B | 16:37:35 | Master PSD 95 entries (tas disembunyikan default) |
| [rebuild_head_ears_and_rig.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/rebuild_head_ears_and_rig.py) | 63.538 B | 16:36:45 | Generator kepala, telinga, mata zero-leak, profil, PSD & manifest |
| [capture_qa_screenshots.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/capture_qa_screenshots.py) | 17.113 B | 16:37:10 | Capture otomatis headless Chrome CDP (31 shots + 5 sheets) |
| [validate_project.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/validate_project.py) | 5.963 B | 16:37:09 | Suite validasi otomatis 6 cek |
| [reconstruct_face_and_keyforms.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/reconstruct_face_and_keyforms.py) | 50.943 B | 15:11:06 | Skrip generasi R2 (referensi historis) |
| [decompose_ohto_ai.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/decompose_ohto_ai.py) | 57.582 B | 13:59:07 | Dekomposisi awal full-body & occlusion |
| [build_construction_sheets.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/build_construction_sheets.py) | 20.327 B | 13:59:08 | Pembuat lembar konstruksi karakter & motion |
| [psd_writer.py](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/tools/psd_writer.py) | 14.120 B | 13:49:01 | Writer & validator struktur PSD v1 RLE |
| [reconstructed_face_keyforms_qa.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/03_hidden_artwork_qa/reconstructed_face_keyforms_qa.png) | 127.594 B | 16:37:35 | Sheet inspeksi telinga, bulu mata zero-leak, kontur wajah & profil |

### 2.3 Folder Backup & File Lainnya
| Folder / File | Jumlah File | Keterangan |
|---|---:|---|
| `backup_round1_deliverables/` | 80 | Backup ronde 1 |
| `backup_round2_pre_face_recon/` | 98 | Backup sebelum rekonstruksi wajah R2 |
| `backup_round3_pre_head_ear_fix/` | 134 | Backup **R2 Approved** (acuan anatomi wajah yang dipulihkan) |
| `backup_round4_pre_anatomy_restore/` | 147 | Backup **V3.0** (sebelum pemulihan anatomi & fix `projectHead3D`) |
| `agy` (root) | 1 (0 B) | File kosong sisa (`14:41:38`); tidak disentuh/dihapus |

---

## 3. Status Ketiga Screenshot QA Utama & Kelengkapan 31 Screenshot

### 3.1 Tiga Screenshot QA Utama
| File | Status | Ukuran | Timestamp | Versi Render |
|---|---|---:|---|---|
| [QA_ANATOMY_RESTORE_COMPARISON.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/QA_ANATOMY_RESTORE_COMPARISON.png) | **DITEMUKAN** | 376.930 B | 2026-12-23 16:40:15 | `v3.1` (R2 vs V3.0 vs V3.1, Close-Up + Full-Body 3x) |
| [QA_MULTISCALE_SHEET.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/QA_MULTISCALE_SHEET.png) | **DITEMUKAN** | 369.662 B | 2026-12-23 16:40:15 | `v3.1` (Close-Up / Upper-Body / Full-Body) |
| [QA_LIVE_RIG_CONTACT_SHEET.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/QA_LIVE_RIG_CONTACT_SHEET.png) | **DITEMUKAN** | 878.652 B | 2026-12-23 16:40:16 | `v3.1` (9 arah + 2 profil + mesh; judul internal masih tertulis `ROUND 3`) |

### 3.2 Status Pembuatan 31 Screenshot QA
- **SELESAI 31/31 (0 file hilang).** Seluruh 31 target pada daftar `SHOTS` di `tools/capture_qa_screenshots.py` berhasil dibuat antara **`2026-12-23 16:40:05`** hingga **`16:40:15`**, setelah perubahan terakhir `index.html` (`16:39:55`), dan seluruhnya menampilkan HUD `OHTO AI — LIVE2D RIG v3.1`.
- Total file PNG di `deliverables/09_qa_screenshots/`: **39 file** = **31** shot utama terbaru + **5** sheet gabungan terbaru (`QA_ANATOMY_RESTORE_COMPARISON.png`, `QA_MULTISCALE_SHEET.png`, `QA_LIVE_RIG_CONTACT_SHEET.png`, `QA_EXPRESSIONS_LIPSYNC_SHEET.png`, `QA_INTERMEDIATE_YAW_SWEEP.png`) + **3** file historis dari iterasi sebelumnya:
  - `QA_BEFORE_AFTER_REF00_COMPARISON.png` (`16:10:06`, masih membandingkan `v3.0`)
  - `qa_01_live_rig_full_bag_on.png` (`15:22:17`, arsip R2)
  - `qa_02_live_rig_full_bag_off.png` (`15:22:18`, arsip R2)

---

## 4. Hasil Pemeriksaan Fungsi `projectHead3D`

Lokasi: [index.html](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/08_live2d_rig/index.html#L330-L344)

### 4.1 Perubahan Kode (`backup_round4` V3.0 vs Current V3.1)
```diff
- // Subtle perspective foreshortening factor
- const f = 310 / (310 - z2);
+ // Normalize perspective by rest depth z0 so at (yaw=0, pitch=0) output === exact (x0, y0) with ZERO radial explosion!
+ const f = (310 - z0) / (310 - z2);
```
Perubahan pendukung lain di `index.html` v3.1 (berdasarkan diff penuh vs `backup_round4`):
- Landmark `PIVOTS` dikembalikan ke nilai R2 (`eyeL: [385.0, 210.5]`, `eyeR: [450.0, 210.5]`, `mouth: [417.5, 254.0]`, `nose: [417.8, 232.0]`, `earL/R y: 229.0`).
- Kontur `FACE_FRONT` dan `FACE_3Q_L/R` dikembalikan ke oval-V R2, `lineWidth` kontur `1.55` -> `1.48`.
- Jalur bypass flat (`isFlat` / `isRestNeutral`) ditambahkan pada `drawCylindricalPart`, `drawHairArcWarp`, dan `drawCurvedEye` agar render pada yaw/pitch ≈ 0 tajam tanpa artefak pemotongan strip.
- `ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";` dan tombol zoom `Upper Body`.
- `nearEarX` pada 3/4 diturunkan sedikit dari `20.5` -> `19.5`.

### 4.2 Verifikasi Numerik `projectHead3D` pada `(yaw=0, pitch=0)`
Dengan pusat bola `PIVOTS.sphere = (417.5, 208.0)` dan landmark V3.1:

| Fitur | Base `(x0, y0, z0)` | Rumus Lama (`310/(310-z2)`) | Delta Lama | Rumus Baru (`(310-z0)/(310-z2)`) | Delta Baru |
|---|---|---|---|---|---|
| `EyeL` (Amber) | `(385.0, 210.5, 44.0)` | `(379.62, 210.91)` | `(-5.38, +0.41)` | `(385.00, 210.50)` | `(0.00, 0.00)` |
| `EyeR` (Blue) | `(450.0, 210.5, 44.0)` | `(455.38, 210.91)` | `(+5.38, +0.41)` | `(450.00, 210.50)` | `(0.00, 0.00)` |
| **Jarak Mata** | **`65.00 px`** | **`75.75 px`** | **`+10.75 px`** | **`65.00 px`** | **`0.00 px`** |
| `Nose` | `(417.8, 232.0, 56.0)` | `(417.87, 237.29)` | `(+0.07, +5.29)` | `(417.80, 232.00)` | `(0.00, 0.00)` |
| `Mouth` | `(417.5, 254.0, 48.0)` | `(417.50, 262.43)` | `(0.00, +8.43)` | `(417.50, 254.00)` | `(0.00, 0.00)` |
| `HairClip` | `(378.0, 179.0, 32.0)` | `(373.45, 175.66)` | `(-4.55, -3.34)` | `(378.00, 179.00)` | `(0.00, 0.00)` |
| `Blush` | `(417.5, 236.0, 48.0)` | `(417.50, 241.13)` | `(0.00, +5.13)` | `(417.50, 236.00)` | `(0.00, 0.00)` |

*(Pembanding: pada koordinat aktual V3.0 di `backup_round4` yakni `eyeL=386.5, eyeR=448.5, mouth=257.0`, rumus lama menghasilkan `EyeDist = 72.26 px` (`+10.26 px` dari basis 62.0 px) dan `Mouth y = 265.98 px` (`+8.98 px`).)*

### 4.3 Verifikasi Numerik Sweep Sudut Rotasi (Rumus Baru V3.1)
| Sudut `(yaw, pitch)` | `EyeL dx,dy` | `EyeR dx,dy` | `Nose dx,dy` | `Mouth dx,dy` | Rentang `z2` | Rentang `f` |
|---|---|---|---|---|---|---|
| `(0°, 0°)` | `0.00, 0.00` | `0.00, 0.00` | `0.00, 0.00` | `0.00, 0.00` | `32.0–56.0` | `1.000` |
| `(+20°, 0°)` | `+7.81, +0.05` | `+6.32, -0.06` | `+9.84, -0.09` | `+8.04, -0.12` | `37.6–55.1` | `0.976–1.022` |
| `(+40°, 0°)` | `+16.81, +0.08` | `+10.97, -0.13` | `+19.17, -0.33` | `+15.74, -0.47` | `30.0–52.6` | `0.950–1.041` |
| `(-40°, 0°)` | `-10.97, -0.13` | `-16.81, +0.08` | `-19.23, -0.32` | `-15.74, -0.47` | `17.7–52.6` | `0.950–1.033` |
| `(+65°, 0°)` | `+29.12, +0.10` | `+14.36, -0.21` | `+29.41, -0.84` | `+24.38, -1.20` | `19.2–54.6` | `0.915–1.059` |
| `(+90°, 0°)` | `+41.69, +0.10` | `+15.14, -0.30` | `+37.48, -1.52` | `+31.47, -2.21` | `7.4–54.0` | `0.879–1.070` |
| `(0°, +25°)` | `+0.17, -13.66` | `-0.17, -13.66` | `+0.01, -18.38` | `0.00, -15.71` | `21.5–60.7` | `0.964–1.047` |
| `(0°, -25°)` | `+0.35, +13.30` | `-0.35, +13.30` | `-0.01, +14.59` | `0.00, +9.10` | `31.4–45.8` | `0.941–1.027` |
| `(+35°, +20°)` | `+14.28, -11.25` | `+9.64, -10.63` | `+18.48, -14.64` | `+17.36, -12.43` | `31.2–57.2` | `0.954–1.029` |
| `(+35°, -20°)` | `+13.98, +11.17` | `+9.10, +10.20` | `+14.16, +11.75` | `+9.67, +7.54` | `30.1–49.9` | `0.948–1.060` |

**Kesimpulan `projectHead3D`:** Perbaikan normalisasi `(310 - z0) / (310 - z2)` **benar secara matematis**, menghilangkan ledakan radial pada `yaw=0, pitch=0` menjadi `0.00 px`, serta tetap aman tanpa singularitas pada seluruh sudut rotasi hingga ±90° dan diagonal. Catatan desain: caller menggunakan pengali `yawDeg` yang berbeda (`0.82` mata/hidung, `0.78` mulut, `0.75` jepit/blush, `0.85` mesh debug) sebelum kembali dikalikan `0.62` di dalam fungsi.

---

## 5. Perbandingan Anatomi Wajah: R2 Approved vs V3.0 vs V3.1 Restored

### 5.1 Pengukuran Piksel Langsung pada Render Close-Up (`qa_front_closeup_light.png`, dikonversi ke kanvas 832×1248)
| Metrik | R2 Approved (`backup_round3`) | V3.0 (`backup_round4`) | V3.1 Restored (Saat Ini) | Evaluasi |
|---|---:|---:|---:|---|
| Pusat pupil gelap `EyeL` (x, y) | `(386.68, 210.28)` | `(384.04, 210.33)` | `(385.48, 210.24)` | Dekat R2 |
| Pusat pupil gelap `EyeR` (x, y) | `(448.38, 210.30)` | `(452.55, 210.47)` | `(449.27, 210.25)` | Dekat R2 |
| Jarak pusat pupil gelap | **`61.70 px`** | **`68.51 px`** | **`63.79 px`** | Turun -4,72 px dari V3.0; masih +2,09 px dari render R2* |
| Jarak centroid amber/biru ROI | `64.71 px` | `73.70 px` | `66.70 px` | Turun -7,00 px dari V3.0; masih +1,99 px dari render R2* |
| Gap dalam antara dua mata | `28.1 px` | `35.6 px` | `29.3 px` | Hampir pulih (+1,2 px dari R2) |
| Lebar `EyeL` / `EyeR` ter-render | `31.6` / `34.4 px` | `28.1` / `30.4 px` | `31.0` / `33.9 px` | Pulih hampir persis ke R2 |
| Hidung (x, y) | `(417.50, 231.54)` | `(417.82, 236.48)` | `(417.50, 231.25)` | **Pulih** (V3.0 sempat turun ~4,9 px) |
| Mulut (x, y) | `(417.32, 257.21)` | `(417.42, 266.33)` | `(417.21, 257.21)` | **Pulih persis** (V3.0 sempat turun ~9,1 px) |
| Jepit rambut hijau (x, y) | `(378.21, 181.63)` | `(373.58, 178.37)` | `(378.22, 181.67)` | **Pulih persis** |
| Ujung dagu `chinY` | `279.77` | `280.91` | `279.77` | **Pulih persis** |
| Lebar wajah `Head_Face_Base.png` (y210/y232/y254) | `105 / 97 / 83 px` | `109 / 103 / 87 px` | `105 / 97 / 83 px` | **Identik R2** |
| Lebar skin tampak di render (y365/y410/y448 scr) | `32.2 / 89.6 / 71.2 px` | `39.0 / 94.2 / 75.8 px` | `35.0 / 89.6 / 71.2 px` | Pipi & rahang identik R2; zona mata +2,8 px lebih terbuka |

*\*Mengapa jarak mata render V3.1 ~2,0 px lebih lebar daripada render R2 padahal PNG-nya hampir sama?*  
Pada `backup_round3` (R2), `drawCurvedEye` selalu memakai proyeksi silindris `417.5 ± 63.0 * sin(0.52)` = `386.20` dan `448.80` (**jarak `62.61 px`**), sehingga di R2 kedua mata sedikit ditarik ke dalam bahkan pada `yaw=0`. Di V3.1, `isRestNeutral` merender PNG apa adanya pada posisi asli (`Head_Eye_Left_Iris` c=`384.98`, `Head_Eye_Right_Iris` c=`448.87`, jarak PNG `63.89 px`). Rasio `eye_to_chin / eye_dist` di `layer_manifest.json` V3.1 adalah `1.069`, sangat dekat dengan estimasi dari `work/ref00_face_closeup.png` (`~1.066`).

### 5.2 Perbandingan Close-Up vs Upper-Body vs Full-Body
Berdasarkan inspeksi visual langsung pada [QA_ANATOMY_RESTORE_COMPARISON.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/QA_ANATOMY_RESTORE_COMPARISON.png), [QA_MULTISCALE_SHEET.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/QA_MULTISCALE_SHEET.png), [qa_front_closeup_light.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_front_closeup_light.png), dan [qa_01_live_rig_full_final.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_01_live_rig_full_final.png):
- **Close-Up (`head`):** Regresi anatomi V3.0 (mata terlalu lebar, mulut turun terlalu dekat dagu, jepit bergeser ke kiri-atas, pipi terlalu lebar) sudah hilang pada V3.1. Mata heterokromia tajam, mulut tersenyum simetris, hidung di posisi tepat, kontur dagu/rahang V-oval halus.
- **Upper-Body (`upper`):** Proporsi wajah menyatu natural dengan leher dan hoodie kuning; jepit hijau, mata, dan bunga matahari bersih tanpa bekas tali tas.
- **Full-Body (`full`, 3x Head Zoom):** Jauh lebih tajam dan mirip R2 dibanding V3.0. Proporsi kepala-terhadap-tubuh seimbang, tidak ada artefak pemotongan strip pada mata/rambut saat pose netral.
- **Perbedaan visual minor pada sudut depan:** Pada `qa_front_closeup_light.png` tampak tepi luar rambut kiri-viewer di samping pipi memiliki bayangan vertikal tipis yang sedikit kontras; terlihat pula serpihan putih tipis di area bawah leher (`Body_Neck_Base`) terutama pada latar gelap.

---

## 6. Bagian yang Sudah Benar dan Wajib Dipertahankan

1. **Dagu dan jawline V-oval (`FACE_FRONT`, `FACE_3Q_*`, `Head_Face_Base.png`)** — sudah kembali halus dan presisi (`chinY = 279.77`, lebar y210/y232/y254 = `105/97/83 px`). Jangan diubah hanya untuk menyesuaikan pipi.
2. **Seluruh 8 layer mulut (`Head_Mouth_*.png`)** — terverifikasi byte-for-byte identik (SHA-256 cocok) terhadap R2; bentuk dan ekspresi lip-sync `A/I/U/E/O`, `Closed`, `Happy`, `Sad` bersih pada [QA_EXPRESSIONS_LIPSYNC_SHEET.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/QA_EXPRESSIONS_LIPSYNC_SHEET.png).
3. **Leher ke bawah (36 layer terproteksi SHA-256)** — hoodie kuning bunga matahari tanpa bekas tali tas, tali hitam V, lengan, tangan, celana pendek biru-putih, paha, betis, kaus kaki bergaris, dan sepatu.
4. **Identitas karakter & kiralitas Ref 00** — warna rambut navy `#151D48`–`#171C3D` + highlight kobalt, heterokromia **amber (kiri viewer / kanan karakter)** & **biru (kanan viewer / kiri karakter)**, jepit segitiga hijau berongga tetap di sisi yang benar (terlihat pada Front, 3/4, dan Profil Kanan `+90°`; tersembunyi pada Profil Kiri `-90°`).
5. **Bulu mata zero-leak** — `0` piksel iris bocor di zona tengah/bawah `Head_Eye_Left_Lashes` & `Head_Eye_Right_Lashes`.
6. **Transisi solid pada ±65°** — tidak ada ghosting/double-eye transparan seperti iterasi awal; mata profil (`Head_Eye_Profile_Left_Blue` & `Head_Eye_Profile_Right_Amber`) memakai kiralitas warna yang benar.
7. **Struktur master PSD 95 entries** (tas disembunyikan default), **4 folder backup utuh**, serta **status jujur `moc3/cmo3/vtube_studio_verified: false`**.

---

## 7. Masalah yang Masih Ditemukan

### Prioritas Tinggi (Artefak Visual pada Rotasi Kepala)
1. **Smudge/tepi rambut & bayangan keras vertikal di sisi pipi/dahi saat 3/4, yaw ±20°, dan pitch up (`+25°`)**  
   - Terlihat jelas pada: [qa_04_head_yaw_left.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_04_head_yaw_left.png), [qa_05_head_yaw_right.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_05_head_yaw_right.png), [qa_06_head_pitch_up.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_06_head_pitch_up.png), [qa_sweep_neg20.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_sweep_neg20.png), [qa_sweep_pos20.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_sweep_pos20.png).  
   - Penyebab teknis: pergeseran rambut samping `partL`/`partR` (`±11.5 px`) membuka tepi ter-feather dari `Head_Hair_Front_Center` & `Head_Hair_Back_Inner_Shadow`, dan pada Pitch Up `fhY = -7.5` vs `hairBackShiftY = +9.5` menarik poni ke atas sekaligus menurunkan bayangan belakang.
2. **Siluet rambut profil bergerigi (sawtooth) & potongan bawah rambut rata di yaw ±65° / ±90°**  
   - Terlihat jelas pada: [qa_profile_left.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_profile_left.png), [qa_profile_right.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_profile_right.png), [qa_sweep_neg65.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_sweep_neg65.png), [qa_sweep_pos65.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_sweep_pos65.png), serta asset asalnya di [reconstructed_face_keyforms_qa.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/03_hidden_artwork_qa/reconstructed_face_keyforms_qa.png).  
   - Dibandingkan `00_ORIGINAL_OHTO_AI_REFERENCE.webp` (Side View), bagian belakang rambut `Head_Hair_Profile_*_Back` tampak lebih kaku/bergerigi dan tampak celah potongan hitam tipis di atas kerah hoodie.
3. **Penempatan & integrasi telinga pada 3/4, diagonal, dan profil**  
   - Terlihat pada: `qa_04_head_yaw_left.png`, `qa_05_head_yaw_right.png`, [qa_dir_up_left.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_dir_up_left.png), [qa_dir_dn_right.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_dir_dn_right.png), `qa_profile_left.png`, `qa_profile_right.png`.  
   - Telinga dekat (`Head_Ear_Hidden_Profile_*`) terbuka tanpa helaian rambut samping (*side-burn lock*) yang menutup pangkalnya, dan terlihat agak besar/terekspos di sudut 3/4 dan profil.
4. **Celah kulit kecil di pangkal ahoge saat Pitch Down (`-25°`)**  
   - Terlihat pada: [qa_07_head_pitch_down.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_07_head_pitch_down.png) — terdeteksi **19 piksel** warna krem/kulit (`meanRGB [225.1, 192.6, 175.3]`, bbox stage `(334,232)-(341,235)`) menyembul di atas poni saat `Head_Hair_Front_Center` turun (`+9.2 px`).

### Prioritas Sedang (Teknis Rig, Pivot & Aset)
5. **Mismatch titik pivot mulut & centroid PNG aktual:**  
   - `PIVOTS.mouth` tercatat `[417.5, 254.0]` di `index.html`, `rig_config.json`, dan `layer_manifest.json`, sedangkan centroid aktual `Head_Mouth_Closed.png` adalah **`(417.00, 257.03)`** (**3,03 px lebih rendah**), `Head_Mouth_A = (416.83, 257.45)`, `Head_Mouth_Happy = (417.00, 260.64)`, dan `Head_Mouth_U = (412.88, 254.46)` (geser kiri ~4,1 px relatif terhadap `Closed`).
6. **Pengali `yawDeg` tidak seragam pada pemanggilan `projectHead3D`:** mata/hidung `0.82`, mulut `0.78`, jepit/blush `0.75`, mesh debug `0.85` (semua kembali dikali `0.62` di dalam fungsi).
7. **Halo/piksel putih tipis pada tepi `Body_Neck_Base.png` (57 piksel `RGB>215, A>50`, y=268..311) & `Head_Hair_Side_Right.png` (8 piksel)** — terlihat halus di latar gelap dan saat profil. *(Keduanya layer terproteksi SHA-256 — jangan diubah tanpa backup dan izin eksplisit.)*
8. **Keputusan artistik jarak mata V3.1 (`63.79 px` pupil / `66.70 px` ROI) vs R2 (`61.70 px` pupil / `64.71 px` ROI)** — selisih ~2 px murni karena R2 menerapkan tarikan silindris `sin(0.52)` di yaw 0 sementara V3.1 menampilkan PNG apa adanya.
9. **Overlay label pivot saling bertumpuk** pada [qa_03_live_rig_pivots_mesh.png](file:///C:/Users/LENOVO%20X13/Downloads/OHTO_AI_LIVE2D_ANTIGRAVITY/deliverables/09_qa_screenshots/qa_03_live_rig_pivots_mesh.png) (`EyeL (Amber)` menutupi sebagian `EyeR (Blue)`).
10. **Belum ada ekspor native Live2D Cubism / verifikasi VTube Studio** (`.cmo3`, `.moc3`, `.model3.json`, `.physics3.json`, `.exp3.json`).

### Prioritas Rendah (Dokumentasi & Kebersihan Metadata)
11. `index.html` `<title>` masih tertulis `(v3.0)` sementara HUD `v3.1`.
12. `layer_manifest.json` mencatat `face_width_eye_line: 102.0`, `cheek: 96.0`, `mouth: 87.0` padahal lebar aktual `Head_Face_Base.png` adalah `105 / 97 / 83 px`.
13. `README_DOKUMENTASI_FINAL.md` Bagian 4 masih berisi catatan lama (`12 live screenshots + 3×3 contact sheet`, `51 aligned RGBA layers`, batas yaw `±30° max`).
14. `ASSET_MAP.md` masih mencatat `77 entries` (belum diperbarui ke 95 entries / 16 keyforms / v3.1 / status tas dihapus).
15. Judul sheet `QA_LIVE_RIG_CONTACT_SHEET.png` dan `QA_INTERMEDIATE_YAW_SWEEP.png` masih tertulis `ROUND 3`; karakter em-dash `—` di judul `reconstructed_face_keyforms_qa.png` muncul sebagai kotak kosong (`[]`) karena font default Pillow.
16. File QA historis bercampur di `09_qa_screenshots/` (`QA_BEFORE_AFTER_REF00_COMPARISON.png`, `qa_01_live_rig_full_bag_on.png`, `qa_02_live_rig_full_bag_off.png`) dan file kosong 0-byte `agy` di root.

---

## 8. Daftar Perubahan yang Benar-Benar Diperlukan

*(Belum dieksekusi — menunggu persetujuan pengguna.)*

1. **Perbaikan transisi & celah rambut depan/samping pada yaw ±20°–40°, pitch up `+25°`, dan pitch down `-25°`** (di `index.html` / `Head_Hair_Inner_Cap_Hidden` tanpa mengubah dagu/rahang/mulut):
   - Tutup celah kulit 19 px di pangkal ahoge saat pitch down (`-25°`) dengan memperluas sedikit overlap crown/inner cap atau membatasi pergeseran turun `Head_Hair_Front_Center`.
   - Haluskan/kurangi `partL`/`partR` (`±11.5 px`) dan perbaiki koordinasi `Head_Hair_Back_Inner_Shadow` agar tidak memunculkan tepi vertikal buram/smudge di pipi/dahi pada yaw ±20°–40° dan pitch up `+25°`.
2. **Perhalus aset rambut profil (`Head_Hair_Profile_Left/Right_Back` dan `Front`) & integrasi telinga**:
   - Haluskan lekukan belakang rambut profil agar mendekati kurva natural Ref 00 (hilangkan tepi sawtooth & potongan bawah rata).
   - Sesuaikan ukuran/offset telinga dekat (`Head_Ear_Hidden_Profile_*`) dan beri layer/overlap *hair strand* di depan pangkal telinga agar tidak tampak terisolasi.
3. **Selaraskan `PIVOTS.mouth`** (`254.0` -> `257.0` agar cocok dengan `Head_Mouth_Closed.png` centroid `257.03`) dan selaraskan/verifikasi `Head_Mouth_U.png` (posisi x `412.88` vs `417.00`) hanya bila disetujui (karena `Head_Mouth_*` berstatus terproteksi).
4. **Rapikan pengali `yawDeg` di caller `projectHead3D`** (opsional, untuk konsistensi gerak mata/hidung/mulut/jepit) serta posisi label di `drawPivotMarker` untuk debug overlay.
5. **Konfirmasi keputusan user atas jarak mata** (pertahankan V3.1 `63.79 px` yang cocok PNG & Ref 00 `1.069`, atau tarik sedikit -1 sampai -2 px ke gaya R2 `61.70–62.60 px`).
6. **Pembersihan halo putih tipis `Body_Neck_Base.png` (57 px) & `Head_Hair_Side_Right.png` (8 px)** (opsional, hanya jika diizinkan memodifikasi layer terproteksi dengan backup baru).
7. **Sinkronisasi dokumentasi & metadata** (`README_DOKUMENTASI_FINAL.md`, `ASSET_MAP.md`, `index.html` `<title>`, `layer_manifest.json` `face_width_*`, judul ASCII di `capture_qa_screenshots.py` & `rebuild_head_ears_and_rig.py`, serta arsipkan 3 PNG QA lama ke subfolder terpisah jika disetujui — tanpa menghapus).
8. **Tahap native Live2D Cubism (lingkungan dengan Live2D Cubism Editor):** impor `OHTO_AI_MASTER_LIVE2D.psd`, bangun warp/rotation deformer sesuai `rig_config.json`, ekspor `.cmo3`, `.moc3`, `.model3.json`, `.physics3.json`, `.exp3.json`, lalu uji aktual di **VTube Studio** & **OBS**.

---

## 9. Risiko Jika Perubahan Dilakukan

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Mengubah `partL`/`partR` atau `Head_Hair_Profile_*` | Telinga kembali tertutup penuh di 3/4 atau muncul celah baru pada transisi ±56°–62° | Uji sweep `-90, -65, -40, -20, 0, +20, +40, +65, +90` + diagonal lewat `capture_qa_screenshots.py` setelah setiap perubahan |
| Mengubah layer terproteksi (`Body_Neck_Base.png`, `Head_Hair_*`, `Head_Mouth_*`) | Cek SHA-256 pada `validate_project.py` gagal | Buat `backup_round5_*` terlebih dahulu, minta izin eksplisit pengguna sebelum menyentuh layer terproteksi, dan hanya ubah baseline hash jika perubahan disetujui |
| Menggeser `PIVOTS.mouth` atau `projectHead3D` | Posisi mulut pada sudut yaw/pitch berubah tipis atau tidak simetris dengan lip-sync vowel lain | Kunci posisi `(yaw=0, pitch=0)` tetap delta `0.00 px`, lalu periksa ulang 8 bentuk mulut di close-up & 3/4 |
| Menarik jarak mata mendekati R2 | Risiko mempersempit tatapan atau merusak proporsi Ref 00 `1.069` | Gunakan perbandingan A/B side-by-side (`R2` vs `V3.1`) sebelum mengubah |
| Ekspektasi berlebih terhadap rig Web/Canvas | Mengira rig siap pakai di VTube Studio sebelum ekspor `.moc3` | Pertahankan flag jujur `false` sampai file native `.cmo3`/`.moc3` benar-benar diekspor dan diuji di VTube Studio |

---

## 10. Tahapan Pengerjaan Berikutnya (Menunggu Persetujuan)

1. **Tahap 1 — Konfirmasi Keputusan Pengguna:**
   - Pilihan jarak mata: pertahankan V3.1 (`~63.8 px` pupil) atau dekatkan sedikit ke R2 (`~61.7–62.6 px`).
   - Izin apakah boleh membersihkan halo putih tipis di `Body_Neck_Base.png` & menggeser `Head_Mouth_U.png` (karena termasuk layer terproteksi SHA-256).
   - Konfirmasi apakah perbaikan saat ini difokuskan ke **Web/Canvas Rig + Master PSD** dulu sebelum impor ke **Live2D Cubism Editor**.
2. **Tahap 2 — Backup Ronde 5 (`backup_round5_pre_hair_ear_polish`):** salin snapshot `deliverables/` dan `tools/` tanpa menghapus backup 1–4.
3. **Tahap 3 — Perbaikan Terarah Visual Rotasi Kepala:**
   - Tutup celah kulit pangkal ahoge (Pitch Down `-25°`).
   - Hilangkan smudge tepi rambut di pipi/dahi (3/4, yaw ±20°, Pitch Up `+25°`).
   - Perhalus siluet `Head_Hair_Profile_*` & integrasi telinga (3/4, diagonal, profil ±65°/±90°).
   - Selaraskan `PIVOTS.mouth` & rapikan debug overlay label.
   - *(Tanpa mengubah dagu/rahang V-oval, bentuk mulut, atau tubuh dari leher ke bawah.)*
4. **Tahap 4 — Sinkronisasi Dokumentasi, Re-Validasi & QA Render Penuh:** jalankan `validate_project.py` dan render ulang 31 screenshot + perbandingan sebelum/sesudah (close-up, upper-body, full-body, sweep yaw, diagonal, ekspresi & lip-sync).
5. **Tahap 5 — Rigging & Ekspor Native Live2D Cubism:** impor PSD tervalidasi ke Live2D Cubism Editor, setup deformer/physics/keyforms, ekspor `.cmo3` & `.moc3`, lalu verifikasi langsung di **VTube Studio** dan **OBS**.

---

*Laporan audit selesai. Tidak ada kode produksi, layer, PSD, rig, keyform, atau aset karakter yang diubah. Menunggu arahan dan persetujuan pengguna untuk tahap berikutnya.*
