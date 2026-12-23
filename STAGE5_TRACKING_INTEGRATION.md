# STAGE5_TRACKING_INTEGRATION.md

Tanggal: 2026-12-23
Status Tahap 5: **PASS** (integrasi kode, modul lokal MediaPipe, & unit test; QA webcam fisik dilaporkan terpisah di Tahap 6)

## Backup Sebelum Perbaikan Tahap 5
- `backup_round7c_pre_stage5_tracker_fix/deliverables/08_live2d_rig/face_tracker.js`
- `backup_round7c_pre_stage5_tracker_fix/deliverables/08_live2d_rig/index.html`

## Perubahan yang Diterapkan (Berdasarkan `OPEN_TRACKING_READONLY_AUDIT.md`)

### 1. `deliverables/08_live2d_rig/face_tracker.js`
- Menambahkan `isValidPoseMatrix(matrix)` untuk validasi seluruh 16 elemen matriks 4x4 finite.
- Menambahkan `classifyCameraError(err)` mengikuti klasifikasi error izin/hardware OPEN (`NotAllowedError`/`SecurityError`, `NotFoundError`/`OverconstrainedError`, `NotReadableError`/`AbortError`, fallback API).
- Menyamakan konstanta `OneEuroFilter` dengan OPEN (`baseMinCutoff = 0.65 + (1 - smoothing) * 3.8`, `baseBeta = 0.02 + (1 - smoothing) * 0.14`, snappy `1.65 / 1.8`).
- Memperbaiki swap mirror alis (`browLY` / `browRY` ditukar saat `mirror === true`).
- Menambahkan `requestVideoFrameCallback` (`videoFrameSeq`) dengan fallback `video.currentTime` untuk mencegah inferensi ganda pada frame lama.
- Menambahkan inter-detection linear blending (`startBlend` / `stepBlend`, `MAX_BLEND_MS = 100ms`).
- Menambahkan pengecekan `videoTracks.some(t => t.readyState === "ended")` segera setelah `getUserMedia` resolve (beserta deklarasi `const videoTracks` yang diverifikasi syntax & unit test).
- Menambahkan `clearPose()` dan reset filter saat wajah hilang `> 450ms` agar tidak terjadi snap dari state `xPrev` lama saat wajah kembali masuk frame.
- Menambahkan `dispose()` untuk menutup instance MediaPipe `FaceLandmarker`.
- Mempertahankan clamp HeadYaw strict `-45°..+45°`, chirality mata (`eyeL` Amber viewer-L / `eyeR` Blue viewer-R), inversi `gazeY` sesuai konvensi rig ANTI, dan pemetaan 8 bentuk mulut diskret `Head_Mouth_*.png`.

### 2. `deliverables/08_live2d_rig/index.html`
- Mengimpor `classifyCameraError` dari `./face_tracker.js` dan menampilkannya pada status error Start Camera.
- Memperbarui suppression auto-blink menjadi `window.__OHTO_CAM_ACTIVE__ === true && window.__OHTO_FACE_DETECTED__ === true` agar auto-blink kembali aktif secara alami saat wajah keluar dari kamera (`lostMs > 450`) maupun saat kamera dihentikan.

## Verifikasi Unit Test & Validator
- `node --check deliverables/08_live2d_rig/face_tracker.js`: **OK**
- `test_face_tracker_unit.mjs`: **PASS** (pose matrix validation, Euler, clamp ±45°/±25°/±20°, eye chirality & gazeY sign, 8 mouth shapes, brow mirror swap, camera error classification, OneEuroFilter, kalibrasi, `clearPose`).
- `python tools/validate_project.py`: **PASS 7/7 cek** (34 protected layers untouched vs R3).
