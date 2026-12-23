# RECOVERY_STATUS_ROUND7.md

Tanggal Audit: 2026-12-23
Proyek: `OHTO_AI_LIVE2D_ANTIGRAVITY` (ANTI)
Mode Tahap 1: **READ-ONLY** (tidak ada file produksi yang diubah pada tahap ini)

## Ringkasan Status

| Komponen / Tahap | Status | Keterangan |
| --- | --- | --- |
| Backup `backup_round7_pre_hair_sync_and_tracking` | PASS | Utuh, timestamp `2026-12-23 20:36:42`, tidak tertimpa/terhapus. Seluruh backup Round 1–7 tersedia. |
| Integritas 34 Protected Layers & Validasi Proyek | PASS | `python tools/validate_project.py` PASS 7/7 cek (34 untouched vs R3, 2 authorized halo-fix valid, 67 manifest PNG valid, PSD 95 layer valid, `rig_config.json` valid, `index.html` 60 asset valid, lash leak 0, mouth pivot `[417.0, 257.0]` sinkron). |
| Akses `scratch/hair_yaw_audit/` | INCOMPLETE | Tidak ada di dalam root workspace ANTI. Path berada di folder brain sesi sebelumnya (`74d2d021-9ff8-4381-8c4b-37fd98e07f3a\scratch\hair_yaw_audit`) yang ditolak aksesnya (`Access is denied`) oleh sandbox saat ini. |
| Edit Sinkronisasi Rambut di `index.html` | NEEDS_FIX / NOT_VERIFIED | Edit sinkronisasi rambut (physics velocity-driven, unified gain `Head_Hair_Back_Left/Right`, `frontHairShiftX`, `clipShiftX`, ahoge crown anchor) sudah diterapkan di `index.html`, namun tangkapan layar QA saat ini (`20:40:20–28`) diambil **sebelum** edit lanjutan `index.html` (`20:48:03`). Uji transisi dinamis 0.1/0.25/0.5/1.0s & stop belum terverifikasi ulang. |
| 31 Screenshot QA & Contact Sheet (`09_qa_screenshots/`) | INCOMPLETE | **31 file `qa_*.png`** dan **5 contact sheet `QA_*.png`** tersedia dan diperbarui pada `20:40:20–28` (setelah backup Round 7 `20:36:42`). Namun seluruh tangkapan tersebut diambil **sebelum** clamp ±45° dan integrasi webcam `20:48:03` (masih menampilkan profil `-90°`, `-65°`, `+65°`, `+90°`). |
| Batas HeadYaw 3/4 (`-45°..+45°`) | NOT_VERIFIED | Sudah diterapkan di `deliverables/08_live2d_rig/index.html` (`20:48:03`): slider `min="-45" max="45"`, tombol `-45°/3/4 L (-30°)/Front/3/4 R (+30°)/+45°`, `clamp(val, -45, 45)` di `bindSlider`, `[data-dir]`, mouse drag, URL query, `__OHTO_SET_STATE__`, `renderFrame`, dan `__OHTO_TRACKING_HOST__`. Aset profil lama tetap dipertahankan. Belum di-QA visual/runtime setelah edit `20:48:03`. |
| Audit Read-Only OPEN (`OPEN_TRACKING_READONLY_AUDIT.md`) | NOT_STARTED | Belum ada file laporan audit OPEN di workspace. |
| Integrasi Tracking (`face_tracker.js` + `mediapipe/`) | NOT_VERIFIED | `deliverables/08_live2d_rig/face_tracker.js` (485 baris, `20:46:59`), folder `mediapipe/` (bundle, wasm, `face_landmarker.task`), UI kamera, dan bridge `__OHTO_TRACKING_HOST__`/`__OHTO_TRACKER__` sudah terpasang di `index.html` (`20:48:03`). Belum diaudit terhadap OPEN dan belum diuji runtime. |
| QA Webcam End-to-End | NOT_STARTED | Belum dilakukan uji runtime maupun webcam fisik. |
| Laporan Akhir (`FINAL_REPORT_ROUND7.md`) | NOT_STARTED | Belum dibuat. |

## Detail Perbandingan vs `backup_round7_pre_hair_sync_and_tracking`

Pemeriksaan hash SHA-256 rekursif pada `deliverables/` dan `tools/` terhadap `backup_round7_pre_hair_sync_and_tracking`:

### File Ditambahkan (ADDED)
- `deliverables/08_live2d_rig/face_tracker.js` (17,882 bytes, 485 baris, `2026-12-23 20:46:59`)
- `deliverables/08_live2d_rig/mediapipe/face_landmarker.task` (3,758,596 bytes, timestamp sumber `2026-12-22 17:53:04`)
- `deliverables/08_live2d_rig/mediapipe/vision_bundle.mjs` (136,993 bytes, `2026-12-22 17:53:59`)
- `deliverables/08_live2d_rig/mediapipe/wasm/vision_wasm_internal.js` (322,044 bytes)
- `deliverables/08_live2d_rig/mediapipe/wasm/vision_wasm_internal.wasm` (11,153,617 bytes)
- `deliverables/08_live2d_rig/mediapipe/wasm/vision_wasm_nosimd_internal.js` (321,847 bytes)
- `deliverables/08_live2d_rig/mediapipe/wasm/vision_wasm_nosimd_internal.wasm` (10,481,398 bytes)

### File Dimodifikasi (MODIFIED)
- `deliverables/08_live2d_rig/index.html` (`63,758 -> 72,890 bytes`, `1,356 -> 1,557 baris`, `2026-12-23 20:48:03`)
  - Hair sync & physics: mengganti `swayBase` statis menjadi velocity-driven (`prevYaw`, `prevRoll`, `yawVel`, `rollVel`), menyatukan physics gain `Head_Hair_Back_Main/Left/Right` (`hbPhy`), menyelaraskan `frontHairShiftX`/`sideL_tx`/`sideR_tx`/`clipShiftX`/ahoge, dan menyesuaikan `Head_Hair_Inner_Cap_Hidden`.
  - HeadYaw 3/4 clamp: mengubah rentang yaw ke `-45°..+45°` di UI, input handler, mouse drag, query param, `__OHTO_SET_STATE__`, dan `renderFrame`. Crossfade profil (`smoothstep(56, 62, absY)`) masih ada di kode namun tidak terpicu pada rentang `[-45, 45]`; aset profil tidak dihapus.
  - Webcam UI & tracking bridge: menambah `<video id="webcamVideo">`, panel `Webcam Face Tracking (Local)` (Start/Stop/Calibrate/Smoothing/Mirror/Preview/Status), `window.__OHTO_TRACKING_HOST__`, `window.__OHTO_STEP_TRACKING__`, `window.__OHTO_TRACKER__`, dan `<script type="module">` yang mengimpor `./face_tracker.js`.
- `deliverables/09_qa_screenshots/`: 31 file lowercase `qa_*.png` + 5 uppercase `QA_*.png` diperbarui pada `2026-12-23 20:40:20–28`:
  - `QA_ANATOMY_RESTORE_COMPARISON.png`
  - `QA_EXPRESSIONS_LIPSYNC_SHEET.png`
  - `QA_INTERMEDIATE_YAW_SWEEP.png`
  - `QA_LIVE_RIG_CONTACT_SHEET.png`
  - `QA_MULTISCALE_SHEET.png`
- 3 file lama tidak tersentuh: `qa_01_live_rig_full_bag_on.png`, `qa_02_live_rig_full_bag_off.png`, `QA_BEFORE_AFTER_REF00_COMPARISON.png`.

### File Tidak Berubah (Intact)
- `deliverables/01_master_artwork/` s.d. `07_previews/`
- `deliverables/layer_manifest.json`, `ASSET_MAP.md`, `README_DOKUMENTASI_FINAL.md`
- `deliverables/08_live2d_rig/rig_config.json`, `MOTION_CONSTRUCTION_SHEET.png`
- Seluruh file di `tools/` (`capture_qa_screenshots.py` masih memiliki shot `-90`, `-65`, `+65`, `+90`).

## Hasil Pemeriksaan Validator (`python tools/validate_project.py`)
- `[CHECK 1]` Protected PNG SHA-256 identity: 34 untouched vs R3, 2 authorized halo-fix verified (total 36)
- `[CHECK 2]` Manifest PNGs validated: 67 layers+keyforms
- `[CHECK 3]` PSD structural validation: `valid=True layers=95 bytes=2169142`
- `[CHECK 4]` `rig_config.json` validated: 22 params, 13 VTS mappings
- `[CHECK 5]` `index.html` validated: 60 referenced assets, title v3.1, default bag off
- `[CHECK 6]` `Head_Eye_Left_Lashes` & `Head_Eye_Right_Lashes`: 0 leaked iris pixels in center/lower-arc zone
- `[CHECK 7]` Mouth pivot synced: `[417.0, 257.0]`
- Hasil: **PASS**

## Temuan Penting Sebelum Tahap 2
1. Perubahan Round 7 di `index.html` **tidak perlu diulang dari awal** — seluruh kode sinkronisasi rambut, clamp ±45°, dan integrasi `face_tracker.js` sudah terpasang rapi.
2. **Gap waktu bukti QA**: screenshot `20:40:20–28` sudah mencerminkan perbaikan rambut pra-clamp (secara visual pada `QA_INTERMEDIATE_YAW_SWEEP.png` 3/4 L/R tampak rapat), tetapi **belum** memverifikasi `index.html` versi terbaru (`20:48:03`).
3. **`tools/capture_qa_screenshots.py`** belum disesuaikan dengan clamp ±45° (masih meminta yaw `-90`, `-65`, `+65`, `+90`).
4. **Rencana Lanjut (Menunggu Konfirmasi atau Lanjut Tahap 2 Read-Only dulu)**:
   - Tahap 2: QA ulang sinkronisasi rambut (`-45°`, `-30°`, `0°`, `+30°`, `+45°` + transisi dinamis 0.1/0.25/0.5/1.0s & stop) terhadap `index.html` saat ini.
   - Tahap 3: Verifikasi clamp HeadYaw ±45° (tanpa menghapus aset profil).
   - Tahap 4: Audit read-only proyek OPEN -> `OPEN_TRACKING_READONLY_AUDIT.md`.
   - Tahap 5: Audit/perbaikan jika perlu pada `face_tracker.js` & integrasi di `index.html`.
   - Tahap 6: QA webcam end-to-end (fisik jika tersedia, jika tidak tandai `NOT_VERIFIED`).
   - Tahap 7: `FINAL_REPORT_ROUND7.md`.
