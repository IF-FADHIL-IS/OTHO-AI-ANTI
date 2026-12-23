# ROUND8_BODY_TRACKING_AUDIT.md

Tanggal Audit: 2026-12-23
Proyek: `OHTO_AI_LIVE2D_ANTIGRAVITY` (ANTI)
Mode: **STRICTLY READ-ONLY** (tidak ada file produksi yang diubah; tidak ada perbaikan yang diimplementasikan pada tahap ini)

## Ringkasan Eksekutif

Seluruh gerakan tubuh (**body lean, shoulder movement, torso movement, body position shift**) tidak bekerja **bukan karena kerusakan aset atau rig kanvas**, melainkan karena **3 jalur penghubung tracking tubuh memang belum diimplementasikan**:

1. `face_tracker.js` hanya mengekstrak rotasi Euler (`yaw`, `pitch`, `roll`) dari matriks 4x4 MediaPipe `FaceLandmarker` — kolom translasi posisi 3D `(m[12], m[13], m[14])` **dibuang** dan **tidak ada** model `PoseLandmarker`.
2. `face_tracker.js` **tidak** memancarkan parameter `bodyX`, `bodyY`, `bodyZ`, `bodyPosX`, `bodyPosY`, `bodyPosZ`, maupun shoulder.
3. `window.__OHTO_TRACKING_HOST__.applyParams()` dan `recoverToNeutral()` di `index.html` **tidak membaca atau memperbarui** `state.bodyZ` maupun `state.bodyY` (hanya mengubah `yaw, pitch, roll, eyeL, eyeR, gazeX, gazeY, browLY, browRY, browAng, blush, mouth`).
4. Selain itu, `state` di `index.html` belum memiliki `bodyPosX` / `bodyPosZ` / `bodyX` / `shoulderL` / `shoulderR`, dan `bodyShiftX` di `renderFrame()` saat ini **hanya** diturunkan dari `yawN` (maksimal hanya `±5.5px`), sementara `bodyRollRad` terkunci di `state.bodyZ = 0` (+ sway idle kecil `±0.55°`).

---

## 1. Penyebab Pasti Berdasarkan Kode (File & Nomor Baris)

### A. `deliverables/08_live2d_rig/face_tracker.js`
- **Baris 9 & 296–305**: hanya memuat model wajah lokal `./mediapipe/face_landmarker.task` (`FaceLandmarker`); tidak ada `PoseLandmarker` dan di folder `deliverables/08_live2d_rig/mediapipe/` memang hanya ada `face_landmarker.task`.
- **Baris 23–34 (`matrixToEulerDeg`)**: hanya membaca elemen rotasi 3x3 (`m[0], m[1], m[2], m[5], m[6], m[9], m[10]`). **Elemen translasi 3D kamera (`m[12]=x, m[13]=y, m[14]=z`) tidak pernah dibaca** (berbeda dari OPEN yang memakai `matrixToTranslation` + `mapWebcamBodyPosition`).
- **Baris 461–466 (`processSignals`)**: `this.lastRaw` hanya menyimpan `{ yaw, pitch, roll, jaw }`.
- **Baris 479–491 (`target`)**: objek filter hanya berisi:
  `yaw, pitch, roll, eyeL, eyeR, gazeX, gazeY, browLY, browRY, browAng, blush`.
  **Tidak ada satu pun key `body*` atau `shoulder*`.**
- **Baris 614–623 (`step`)**: hanya menyimpan `rawPose = euler` dan memanggil `processSignals(rawPose, bs, cfg, now)`.

### B. `deliverables/08_live2d_rig/index.html`
- **Baris 180–181**: slider manual `Body Sway` (`id="bodyZ"`, `-10..10`) dan `Body Pitch` (`id="bodyY"`, `-10..10`) **sudah ada**, dan terikat ke `state.bodyZ`/`state.bodyY` di **baris 1276, 1279, 1309**.
- **Baris 377–384 (`state`)**: hanya memiliki `bodyZ: 0, bodyY: 0`. **Tidak memiliki** `bodyX` (torso yaw), `bodyPosX` (geser kiri/kanan), `bodyPosZ` (maju/mundur), ataupun `shoulderL`/`shoulderR` (naik/turun atau tilt bahu independen).
- **Baris 824–826 (`renderFrame`)**:
  - `bodyRollRad = yawRadFromDeg(state.bodyZ + (state.auto ? Math.sin(tSim * 0.9) * 0.55 : 0));` → karena webcam tidak pernah menulis `state.bodyZ`, torso praktis hanya bergoyang idle `±0.55°`.
  - `bodyShiftX = clamp(yawN * 6.5, -5.5, 5.5);` → hanya mengikuti `state.yaw` dengan rentang sangat kecil (`±3.25px` pada `yaw=±45°`).
  - `bodyShiftY = -breath * 3.8 + state.bodyY * 0.8;` → karena webcam tidak pernah menulis `state.bodyY`, torso hanya naik-turun napas.
- **Baris 907–911**: `ctx.translate(PIVOTS.torso[0] + bodyShiftX * 0.55, PIVOTS.torso[1] + bodyShiftY); ctx.rotate(bodyRollRad);` → **renderer torso sudah berfungsi penuh untuk slider manual `bodyZ` dan `bodyY`**, hanya saja tidak pernah diberi input dari webcam!
- **Baris 968–972**: `Body_Hand_Left`, `Clothing_Sleeve_Left`, `Body_Hand_Right`, `Clothing_Sleeve_Right` sudah punya pivot bahu (`shoulderL: [310, 342]`, `shoulderR: [525, 342]`), namun rotasinya saat ini hanya `-armBreath - bodyRollRad * 0.35` (tidak ada offset posisi/sudut bahu dari tracking).
- **Baris 1403–1422 (`window.__OHTO_TRACKING_HOST__.applyParams`)**: **hanya** memetakan `yaw, pitch, roll, eyeL, eyeR, gazeX, gazeY, browLY, browRY, browAng, blush, mouth`. **Tidak menyentuh `state.bodyZ` atau `state.bodyY` sama sekali.**
- **Baris 1423–1442 (`recoverToNeutral`)**: juga **tidak** me-reset `state.bodyZ` atau `state.bodyY` ke `0`.

### C. `deliverables/08_live2d_rig/rig_config.json`
Inventarisasi parameter tubuh yang **sudah terdaftar**:
- **Baris 50–52**:
  - `ParamBodyAngleX` (`Body Yaw`, `-12..12`)
  - `ParamBodyAngleY` (`Body Pitch / Lean`, `-10..10`)
  - `ParamBodyAngleZ` (`Body Roll / Sway`, `-10..10`)
- **Baris 97–98 (`vtube_studio_mapping`)**:
  - `FacePositionX -> ParamBodyAngleX` (`[-10, 10]`)
  - `FacePositionY -> ParamBodyAngleY` (`[-10, 10]`)
- **Baris 100–116 (`deformer_hierarchy`)**:
  - `Root_Body` (`[417.5, 1185.0]`), `Body_Lower_Rig` (`[417.5, 675.0]`), `Body_Torso_Rig` (`[417.5, 580.0]`), `Arm_Left_Rig` (`[310.0, 342.0]`), `Arm_Right_Rig` (`[525.0, 342.0]`).
- **Yang belum ada di `rig_config.json`**:
  - `ParamBodyPosX`, `ParamBodyPosY`, `ParamBodyPosZ` (translasi posisi tubuh X/Y/Z).
  - Parameter bahu terpisah (`ParamShoulderL`, `ParamShoulderR`).

### D. `tools/`
- Tidak ada implementasi `PoseLandmarker` atau estimasi pose tubuh di seluruh `tools/*.py`. Referensi `torso`/`shoulder` di `tools/build_construction_sheets.py` dan `tools/decompose_ohto_ai.py` murni untuk anatomi layer statis dan dokumentasi konstruksi.

---

## 2. Analisis Terpisah per Jenis Gerakan Tubuh

| Jenis Gerakan | Status Saat Ini | Parameter Rig Tersedia | Koneksi dari Webcam | Kebutuhan Solusi |
| --- | --- | --- | --- | --- |
| **Body Position Shift (Kiri/Kanan/Atas/Bawah/Maju-Mundur)** | Tidak bekerja | Hanya `bodyShiftX` turunan `yaw` (maks `±3.25px` di `±45°`) | **Tidak ada** (`m[12..14]` dibuang) | Ekstrak `matrixToTranslation(mat)` + kalibrasi `posX/posY/posZ` dari `FaceLandmarker` (100% meniru OPEN, 0 model baru). |
| **Body Lean / Tilt (Kiri/Kanan & Depan/Belakang)** | Tidak bekerja dari webcam (hanya slider manual) | `state.bodyZ` (`-10..10`), `state.bodyY` (`-10..10`) | **Tidak ada** (`applyParams` mengabaikan `bodyZ`/`bodyY`) | Hitung `bodyZ` (lean kiri-kanan) dari `posX` + `roll * 0.4`, dan `bodyY` (lean depan-belakang/pitch) dari `posZ` + `pitch * 0.22`; teruskan ke `applyParams` & `recoverToNeutral`. |
| **Torso Movement (Yaw & Sway)** | Hanya micro-shift `yawN` & napas idle | `ParamBodyAngleX/Y/Z` (di `rig_config.json`), pivot `torso` (`[417.5, 580]`) | **Tidak ada** | Tambah `state.bodyX` / perbesar kontribusi `bodyPosX` ke `bodyShiftX` (mis. `clamp(bodyPosX * 26 + yawN * 8, -28, 28)`) dan ikat `bodyRollRad` ke `state.bodyZ`. |
| **Shoulder Movement (Mengangkat bahu / tilt independen dari kepala)** | Hanya mengikuti rotasi torso & napas (`-armBreath - bodyRollRad * 0.35`) | Pivot `shoulderL` `[310, 342]`, `shoulderR` `[525, 342]` (belum ada parameter bahu) | **Tidak ada** | Untuk *coupled shoulder sway* (ikut miring badan): cukup **Opsi A**. Untuk *shrug/bahu independen dari kepala*: butuh **Opsi B** (`PoseLandmarker` lokal). |

---

## 3. Opsi Solusi (100% Lokal & Gratis — Tanpa API Berbayar)

### Opsi A — **Direkomendasikan** (Adaptasi Langsung Metode OPEN dari `FaceLandmarker` yang Sudah Berjalan)
- Ekstrak translasi 3D dari matriks 4x4 `FaceLandmarker` yang **sudah aktif**: `matrixToTranslation(m)` (`m[12], m[13], m[14]`) + kalibrasi netral `(posX, posY, posZ)` saat tombol **Calibrate Neutral** ditekan (auto-seed `posZ` pada frame valid pertama, persis seperti OPEN di `faceTracker-D9y79Y3d.js`).
- Gunakan normalisasi jarak perspektif + log-depth + deadzone seperti `mapWebcamBodyPosition` di OPEN:
  - `bodyPosX` (`-1..1`): geser kiri/kanan badan pengguna.
  - `bodyPosY` (`-1..1`): naik/turun badan pengguna.
  - `bodyPosZ` (`-1..1`): condong maju/mundur (dengan yaw-damping agar putaran kepala tidak memicu drift Z palsu).
- Turunkan:
  - `bodyZ` (lean/roll torso, `-10..10°`): `clamp(roll * 0.4 + bodyPosX * 6.5, -10, 10)`
  - `bodyY` (lean/pitch torso, `-10..10°`): `clamp(pitch * 0.22 + bodyPosY * 4.5 + bodyPosZ * 4.0, -10, 10)`
  - `bodyShiftX` di `renderFrame`: kombinasikan `bodyPosX * 26` + `yawN * 6.5` (dengan pembatas aman agar kaki tidak lepas atau melayang aneh; porsi lower body tetap proporsional `0.15 / 0.32 / 0.40 / 0.55`).
  - Opsional skala zoom halus (`1 + bodyPosZ * 0.04`) saat condong maju/mundur.
- Haluskan dengan `OneEuroFilter` (multiplier lebih lembut `0.65 / 0.6` untuk `bodyPos*`, persis seperti OPEN).
- **Keunggulan**:
  - **0 aset/model baru**, **0 beban inferensi CPU/GPU tambahan** (FPS webcam tetap tinggi).
  - Sudah **terbukti berjalan nyata** di proyek referensi OPEN.
  - Menangani body position shift, body lean kiri/kanan/maju/mundur, dan torso/shoulder sway sekaligus.
- **Keterbatasan**: Tidak dapat mendeteksi *mengangkat kedua bahu (shrug)* secara terpisah saat kepala diam total.

### Opsi B — Opsional Tahap Lanjutan (`MediaPipe PoseLandmarker` Lokal)
- Hanya diperlukan jika pengguna **secara khusus** membutuhkan deteksi bahu kiri/kanan independen (landmark `#11` left shoulder, `#12` right shoulder).
- Memerlukan file model lokal baru (`pose_landmarker_lite.task`), menjalankan 2 pipeline MediaPipe per frame, dan menambahkan kontrol deformasi/posisi bahu pada `Body_Hand_*` / `Clothing_Sleeve_*` (harus hati-hati agar tidak membuka celah putih di bawah kerah hoodie).

---

## 4. Rencana Perbaikan Paling Aman (Menunggu Persetujuan)

1. Buat backup penuh sebelum edit (`backup_round8_pre_body_tracking/`).
2. Implementasikan **Opsi A terlebih dahulu** (perubahan minimal, terisolasi):
   - **`deliverables/08_live2d_rig/face_tracker.js`**: tambah `matrixToTranslation`, `mapAntiBodyPosition`, kalibrasi `posX/posY/posZ`, output `bodyZ`, `bodyY`, `bodyPosX`, `bodyPosY`, `bodyPosZ` (difilter `OneEuroFilter`, di-reset bersih di `clearPose()`).
   - **`deliverables/08_live2d_rig/index.html`**:
     - Tambah `bodyPosX: 0, bodyPosY: 0, bodyPosZ: 0` di `state` (default `0`, sehingga tampilan statis/QA lama **tidak berubah 1 piksel pun**).
     - Sambungkan `bodyZ`, `bodyY`, `bodyPosX`, `bodyPosY`, `bodyPosZ` di `__OHTO_TRACKING_HOST__.applyParams()` dan reset ke `0` di `recoverToNeutral()`.
     - Perbarui `bodyShiftX`, `bodyShiftY`, dan skala torso halus di `renderFrame()` + cek proporsi bahu/kaki/celah leher saat lean ekstrem (`±10°`, `±26px`).
     - Update `rig_config.json` jika disetujui untuk mendokumentasikan `ParamBodyPosX/Y/Z` (catatan: cek kompatibilitas `validate_project.py`).
3. QA otomatis: unit test `face_tracker.js` (translasi + yaw damping + clamp + recover), screenshot kontak lean kiri/kanan/maju/mundur/shift di Chrome headless, dan `python tools/validate_project.py` (34 protected layers tetap untouched).
4. Uji webcam fisik oleh pengguna untuk memverifikasi lean, shift, dan kenyamanan sensitivitas.

---

## 5. Risiko terhadap 7 Fungsi Tracking yang Sudah Berhasil

| Fungsi Existing | Risiko (Opsi A) | Mitigasi |
| --- | --- | --- |
| HeadYaw ±45° | **Rendah** | Rumus `mapAntiHeadAngles` tidak diubah; `yaw` tetap di-clamp `[-45, +45]`. |
| HeadPitch | **Rendah** | Rumus pitch kepala tidak diubah; hanya dibaca sebagai input sekunder `bodyY`. |
| HeadRoll | **Rendah** | Rumus roll kepala tidak diubah; hanya dibaca sebagai input sekunder `bodyZ`. |
| Eye Blink | **Tidak ada** | `mapAntiEyes` dan logika `blinkMul` tidak disentuh. |
| Mouth Tracking | **Tidak ada** | `mapAntiMouth` tidak disentuh. |
| Eye Gaze | **Tidak ada** | `gazeX`/`gazeY` tidak disentuh. |
| Hair Physics | **Rendah** | Perlu pastikan `phy.cord` (`-bodyShiftX * 0.25`) tidak bergerak berlebihan saat `bodyPosX` aktif (clamp aman `±6px` untuk cord), dan cek leher (`Body_Neck_Base`) tetap menempel rapat di kerah hoodie saat `bodyZ = ±10°`. |

> **Tidak ada file produksi yang diubah dalam audit ini.** Menunggu persetujuan pengguna untuk melanjutkan implementasi **Opsi A** (atau **Opsi B** jika ingin deteksi bahu independen via `PoseLandmarker`).
