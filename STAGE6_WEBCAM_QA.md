# STAGE6_WEBCAM_QA.md

Tanggal: 2026-12-23
Status Pipeline Browser (Unit Test + Mock Signal di Chrome): **PASS**
Status Pengujian Webcam Fisik (Wajah Manusia Nyata): **NOT_VERIFIED**

> **Transparansi wajib:** `navigator.mediaDevices.enumerateDevices()` di Chrome mendeteksi 1 perangkat `videoinput` (`{ label: "", kind: "videoinput" }`), namun lingkungan agen ini tidak dapat memberikan izin kamera OS secara interaktif ataupun menampilkan wajah manusia di depan lensa webcam. Sesuai instruksi Tahap 6, pengujian webcam fisik **ditandai `NOT_VERIFIED`** — bukan `PASS`.

## 1. Hasil Verifikasi Otomatis (Chrome Headless + Unit Test)

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Aset MediaPipe lokal (`vision_bundle.mjs`, `face_landmarker.task`, `wasm/vision_wasm_internal.js`, `.wasm`) HTTP 200 | **PASS** | Semua `200`, `exports_ok: true` (`FaceLandmarker`, `FilesetResolver`). |
| Console errors & JS exceptions | **PASS** | `console_errors: []`, `page_errors: []`. |
| Clamp HeadYaw ekstrem (`±80°` raw → `∓45°`) | **PASS** | `Clamp L (-80 raw) -> yaw: -45`, `Clamp R (+80 raw) -> yaw: +45`. |
| Pitch & Roll + pembulatan HUD | **PASS** | `Pitch Up + Roll -> pitch: 25, roll: 15.12`, HUD tampil bersih 1 baris `Pitch: 25° · Roll: 15°`. |
| Gaze vertical (`gazeY` inversi konvensi kanvas ANTI) | **PASS** | `Gaze Left+Up -> gazeY: -0.94` (pupil naik). |
| Chirality blink (mirror) | **PASS** | `Blink User-L (Blue) -> eyeL: 1 (Amber open), eyeR: 0 (Blue closed)`; `Blink Both -> eyeL: 0, eyeR: 0`. |
| Mouth tracking diskret (Closed, Happy, Sad, A, I, U, E, O) | **PASS** | Teruji di unit test (8/8) dan render visual (`A`, `O`, `U`, `Happy`, `Closed`). |
| Swap alis mirror (`browLY/browRY`) | **PASS** | Teruji di `test_face_tracker_unit.mjs`. |
| Lost-face recovery (`recoverStep`) & reset filter (`clearPose`) | **PASS** | `yaw=0, pitch=0, roll=0, mouth="Closed", eyeL=1, eyeR=1`. |
| Klasifikasi error izin kamera (`NotAllowedError`, `NotFoundError`, `NotReadableError`) | **PASS** | Teruji di `test_face_tracker_unit.mjs`. |
| Start/Stop Camera + deteksi wajah nyata + gerak kepala/mata/blink/mulut/rambut fisik | **NOT_VERIFIED** | Memerlukan pengujian interaktif di laptop pengguna dengan webcam fisik. |
| Arah horizontal `gazeX` (mirror selfie) | **NOT_VERIFIED** | Rumus dipertahankan persis dari OPEN (`gazeXSign = mirror ? 1 : -1`); perlu konfirmasi visual langsung di depan webcam agar pupil bergerak searah refleksi cermin pengguna. |

## 2. Bukti Visual
- [QA_R7_TRACKER_PIPELINE.png](deliverables/09_qa_screenshots/QA_R7_TRACKER_PIPELINE.png) (mock signals di Chrome nyata, **bukan** webcam fisik).

## 3. Cara Menguji Webcam Fisik di Laptop
1. Jalankan server HTTP lokal di folder `deliverables/`:
   ```powershell
   python -m http.server 8765 -d "C:\Users\LENOVO X13\Downloads\OHTO_AI_LIVE2D_ANTIGRAVITY\deliverables"
   ```
2. Buka `http://localhost:8765/08_live2d_rig/index.html` di Chrome/Edge.
3. Klik **Start Camera**, izinkan akses kamera di browser, dan periksa:
   - Preview webcam muncul dan status berubah menjadi `Tracking · ... FPS · GPU/CPU · Y:.. P:.. M:..`.
   - Klik **Calibrate Neutral** saat menghadap lurus.
   - Gerakkan kepala kiri/kanan (pastikan berhenti halus di `±45°`, rambut mengikuti alami).
   - Uji atas/bawah (`Pitch`), miring (`Roll`), melirik kiri/kanan/atas/bawah (`Gaze` — konfirmasi arah kiri/kanan sesuai cermin), kedip kiri/kanan/kedua mata (`Blink`), dan buka mulut `A/I/U/E/O`/senyum.
   - Tutup lensa / keluar frame >0.5s → karakter kembali ke netral dan auto-blink hidup kembali; masuk frame lagi → tracking kembali tanpa lompatan.
   - Klik **Stop Camera** → lampu webcam mati dan tombol kembali ke keadaan awal.
