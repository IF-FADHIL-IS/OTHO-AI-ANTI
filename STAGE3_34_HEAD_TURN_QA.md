# STAGE3_34_HEAD_TURN_QA.md

Tanggal: 2026-12-23
Status Tahap 3: **PASS**

## Backup Sebelum Perubahan Skrip QA
- `backup_round7b_pre_stage3_qa_script/tools/capture_qa_screenshots.py`

## Perubahan Non-Protected
- `tools/capture_qa_screenshots.py`: mengganti 4 preset yaw lama (`-90°`, `-65°`, `+65°`, `+90°`) menjadi preset 3/4 (`-45°`, `-30°`, `+30°`, `+45°`) dengan nama file baru (`qa_r7_yaw_neg45.png`, `qa_r7_yaw_neg30.png`, `qa_r7_yaw_pos30.png`, `qa_r7_yaw_pos45.png`) serta memperbarui label `QA_INTERMEDIATE_YAW_SWEEP.png` dan `QA_LIVE_RIG_CONTACT_SHEET.png`.
- File arsip profil lama (`qa_profile_left.png`, `qa_profile_right.png`, `qa_sweep_neg65.png`, `qa_sweep_pos65.png`) dan seluruh aset keyform profil di `deliverables/02_layers_png/keyforms/` **dipertahankan utuh**.

## Verifikasi Clamp HeadYaw `-45°..+45°` di `deliverables/08_live2d_rig/index.html`
- Slider `#yaw`: `min="-45" max="45"`
- Preset buttons: `-45°`, `-30°`, `0°`, `+30°`, `+45°` (dan 9-dir `-40°/-35°/0°/+35°/+40°`)
- `bindSlider`, `[data-dir]`, mouse drag look, URL query `?yaw=`, `__OHTO_SET_STATE__`, `__OHTO_TRACKING_HOST__.applyParams`, dan `renderFrame`: semuanya memakai `clamp(..., -45, 45)`.
- Uji CDP langsung (`requested -> actualYaw`):
  - `-90 -> -45`, `-65 -> -45`, `-45 -> -45`, `0 -> 0`, `+45 -> +45`, `+65 -> +45`, `+90 -> +45`.

## Bukti Visual & Validator
- `python tools/capture_qa_screenshots.py`: **31 screenshot deterministik + 5 contact sheet** (`QA_INTERMEDIATE_YAW_SWEEP.png`, `QA_LIVE_RIG_CONTACT_SHEET.png`, `QA_EXPRESSIONS_LIPSYNC_SHEET.png`, `QA_MULTISCALE_SHEET.png`, `QA_ANATOMY_RESTORE_COMPARISON.png`).
- `python tools/validate_project.py`: **PASS 7/7 cek** (34 protected layers untouched vs R3, 2 authorized halo-fix valid, PSD valid, 67 manifest PNG valid, 60 assets di `index.html` valid).
- Ekspresi, blink, mouth tracking (A/I/U/E/O), pitch, dan hair physics tetap utuh.
