# OPEN_TRACKING_READONLY_AUDIT.md

Tanggal Audit: 2026-12-23
Proyek Referensi: `C:\Users\LENOVO X13\Downloads\OHTO_AI_LIVE2D\model_live2d-upload`
Mode: **STRICTLY READ-ONLY** (tidak ada satu file pun di proyek OPEN yang diubah)
Status Tahap 4: **PASS**

## 1. Library & Versi Tracking di OPEN
- Engine wrapper: `banana-live2d-player` **`0.18.0`** (`node_modules/banana-live2d-player/package.json`)
- Tracking SDK: `@mediapipe/tasks-vision`
  - `package.json` OPEN mendeklarasikan `^0.10.22-rc.20250304`
  - `banana-live2d-player/package.json` & versi terpasang di `node_modules/@mediapipe/tasks-vision/package.json`: **`0.10.35`**
- Model & WASM lokal (100% offline/in-browser, tanpa API berbayar):
  - `public/mediapipe/face_landmarker.task` (`3,758,596 bytes`, SHA-256: `64184E229B263107BC2B804C6625DB1341FF2BB731874B0BCC2FE6544E0BC9FF`)
  - `node_modules/@mediapipe/tasks-vision/vision_bundle.mjs` (`136,993 bytes`, SHA-256: `55D7AB624FBB70DCC5ADC4AE6D7EA9CFCB569139D3DBFBF2B1DEAFCB966BC0FE`)
  - **Paritas di ANTI**: kedua file di `deliverables/08_live2d_rig/mediapipe/` identik byte-for-byte (SHA-256 cocok 100%).

## 2. Arsitektur Webcam Tracking OPEN (File Sumber Nyata)
- `node_modules/banana-live2d-player/dist/tracking-webcam.js` — re-export publik `WebcamFaceTracker`, `matrixToEulerDeg`, `mapWebcamHeadAngles`, `isVideoFrameReady`, `computeMonotonicVideoTimestampMs`.
- `node_modules/banana-live2d-player/dist/faceTracker-D9y79Y3d.js` — implementasi inti `WebcamFaceTracker`, `computeEyeAndGazeParams`, `computeArkitMouthCheekParams` (`WEBCAM_PROFILE`), `fineMouthFromTracking`, frame blending (`startBlend`/`stepBlend`), dan `requestVideoFrameCallback` dedupe.
- `node_modules/banana-live2d-player/dist/tongue-Dsl24gHh.js` — `OneEuroFilter` (Casiez et al., CHI 2012).
- `src/App.tsx` (baris 2319–2470) — manajemen izin webcam, klasifikasi error, pemulihan tab background.
- `src/hooks/webcamRecovery.ts` — `hasLiveVideoTrack`, `inspectForegroundWebcamState`, `shouldEscalateAttachError`, `resolveStartupWebcamCommit`.
- `src/hooks/useMainStageRenderLoop.ts` (baris 673–686) — pemanggilan `trackerRef.current.step(...)` setiap frame, override `allowAutoBlink = false` saat wajah terdeteksi, dan handoff `Object.assign(working, tracked)` ke renderer.

## 3. Rincian 10 Aspek Tracking OPEN
1. **Permintaan izin webcam**: `navigator.mediaDevices.getUserMedia({ video: createCameraConstraints(30), audio: false })` (`width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user", frameRate: { ideal: 30 }`), listener `track.addEventListener("ended", ...)` + pengecekan `videoTracks.some(t => t.readyState === "ended")`, serta klasifikasi error:
   - `NotAllowedError` / `SecurityError` → izin ditolak
   - `NotFoundError` / `OverconstrainedError` → kamera tidak ditemukan
   - `NotReadableError` / `AbortError` → kamera sedang dipakai/terputus
   - Tidak ada `navigator.mediaDevices?.getUserMedia` → API tidak didukung
2. **Face detection & landmarks**: `FaceLandmarker.createFromOptions(fileset, { baseOptions: { modelAssetPath, delegate }, outputFaceBlendshapes: true, outputFacialTransformationMatrixes: true, runningMode: "VIDEO", numFaces: 1 })`, fallback `GPU` → `CPU`. Timestamp monotonik `computeMonotonicVideoTimestampMs` + `isVideoFrameReady`.
3. **HeadYaw, HeadPitch, HeadRoll**: `matrixToEulerDeg` (ZYX Euler dari matriks 4x4 column-major MediaPipe), divalidasi finite via `isValidPoseMatrix`, lalu dikalibrasi terhadap pose netral (`wrapAngleDeltaDeg`) dan dipetakan di `mapWebcamHeadAngles` (OPEN clamp `[-30, +30]`; di ANTI diadaptasi ke `[-45, +45]` untuk yaw dan `[-25, +25]` / `[-20, +20]` untuk pitch/roll sesuai batas rig ANTI).
4. **Eye tracking & blink**: `computeEyeAndGazeParams` dari blendshape ARKit (`eyeBlinkLeft/Right`, `eyeWideLeft/Right`, `eyeLookOut/In/Up/Down*`):
   - `rawOpen = clamp(1 - blink * 1.38 * eyeSens + wide * 0.42, 0, 1.25)`
   - Mirror menukar mata kiri/kanan (`eyeLOpen = mirror ? rawEyeOpenR : rawEyeOpenL`)
   - Auto-blink dinonaktifkan saat wajah terdeteksi (`allowAutoBlink = false`).
5. **Mouth opening**: `computeArkitMouthCheekParams` (`WEBCAM_PROFILE`): `effectiveJaw = Math.max(0, rawJaw - calJaw * 0.5 - mouthClose * 0.45)`, deadzone `0.04`, gain `1.85`, `puckerGain: 1.45`, `funnelGain: 1.55`. Di ANTI dipetakan ke 8 layer diskret `Head_Mouth_*.png` (`Closed, Happy, Sad, A, I, U, E, O`).
6. **Smoothing & stabilisasi**: `OneEuroFilter` dengan `baseMinCutoff = 0.65 + (1 - smoothing) * 3.8`, `baseBeta = 0.02 + (1 - smoothing) * 0.14`, multiplier snappy `1.65 / 1.8` untuk Eye/Mouth, **ditambah** inter-detection linear blending (`startBlend` / `stepBlend`, `MAX_BLEND_MS = 100ms`) agar gerakan mulus antar frame kamera 30 FPS dan render 60 Hz.
7. **Frame dedupe**: `requestVideoFrameCallback` (`videoFrameSeq`) dengan fallback `video.currentTime` agar tidak menjalankan inferensi berulang pada frame kamera yang sama.
8. **Lost-face recovery**: Saat wajah tidak terdeteksi, OPEN membersihkan `latestLandmarks`, `lastTelemetry`, dan `clearPose()` lalu mengembalikan `params: null`, sehingga render loop otomatis mengembalikan karakter ke netral dan menghidupkan kembali auto-blink.
9. **Alis (`browLY`/`browRY`)**: OPEN menukar kiri/kanan saat `mirror === true` (`ParamBrowLY: mirror ? rawBrowRY : rawBrowLY`).
10. **Handoff renderer**: `useMainStageRenderLoop.ts` menyalin `tracked` ke `working` hanya saat `tracked && tel.faceDetected`; ANTI mengadaptasi pola yang sama via `window.__OHTO_TRACKING_HOST__.applyParams(res.params)` dan `recoverToNeutral(factor)`.

## 4. Perbandingan `face_tracker.js` ANTI Saat Ini vs OPEN

| Aspek | Status di ANTI Sebelum Perbaikan Tahap 5 | Tindakan Tahap 5 |
| --- | --- | --- |
| MediaPipe bundle/wasm/model lokal | **MATCH** (SHA-256 identik) | Pertahankan |
| `OneEuroFilter` + `matrixToEulerDeg` + `computeMonotonicVideoTimestampMs` | **MATCH** (parameter `0.75/0.025/1.7` sedikit berbeda dari OPEN `0.65/0.02/1.65`) | Samakan konstanta dengan OPEN |
| `eyeL/eyeR` mirror chirality & `gazeY` sign | **MATCH** (amber viewer-L / blue viewer-R teruji tepat; `gazeY` dibalik sesuai konvensi rig ANTI) | Pertahankan |
| `effectiveJaw` / `WEBCAM_PROFILE` | **MATCH** | Pertahankan |
| `isValidPoseMatrix` (cek semua 16 elemen finite) | **KURANG** | Tambahkan |
| `requestVideoFrameCallback` dedupe + `readyState === "ended"` + `dispose()` | **KURANG** | Tambahkan |
| Inter-detection linear blending (`startBlend`/`stepBlend`, `MAX_BLEND_MS=100ms`) | **KURANG** | Tambahkan |
| Reset filter/pose saat wajah hilang berkepanjangan (`>450ms`) | **KURANG** (risiko snap dari `xPrev` lama saat wajah kembali) | Tambahkan `clearPose()` + reset filter |
| Mirror swap `browLY`/`browRY` | **BUG KECIL** (belum ditukar saat `mirror === true`) | Perbaiki sesuai OPEN |
| Klasifikasi error izin kamera (`NotAllowedError`, `NotFoundError`, `NotReadableError`) | **KURANG** | Tambahkan di UI `index.html` |
