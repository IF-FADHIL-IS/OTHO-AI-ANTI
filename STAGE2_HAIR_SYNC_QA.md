# STAGE2_HAIR_SYNC_QA.md

Tanggal: 2026-12-23
File diuji: `deliverables/08_live2d_rig/index.html` (versi saat ini, `2026-12-23 20:48:03` — **tanpa mengulang edit**)
Status Tahap 2: **PASS**

## Bukti Visual
- [QA_R7_HAIR_YAW_SYNC_STATIC.png](deliverables/09_qa_screenshots/QA_R7_HAIR_YAW_SYNC_STATIC.png) — pose statis `-45°`, `-30°`, `0°`, `+30°`, `+45°` (light bg, dark bg, dan seam zoom crop).
- [QA_R7_HAIR_YAW_TRANSITIONS.png](deliverables/09_qa_screenshots/QA_R7_HAIR_YAW_TRANSITIONS.png) — uji transisi dinamis `0° → +45°` dan `0° → -45°` (`physics=True`, `auto=False`).

## Hasil Pemeriksaan Masalah Rambut

| Aspek | Hasil | Bukti |
| --- | --- | --- |
| Front bangs vs green hair clip | **PASS** | `clipShiftX` terkunci ke `frontHairShiftX + hfPhy`; seam zoom `-45°..+45°` rapat tanpa jeda/lag. |
| Arah rambut samping | **PASS** | `sideL_tx`/`sideR_tx` bergerak konsisten (`0.46` near, `0.36` far) dan tetap overlap dengan `Back_Main`. |
| Double-gain rambut belakang | **PASS** | `Back_Main`, `Back_Left`, `Back_Right` memakai satu `hbPhy` tanpa penggandaan gain. |
| Ahoge mengikuti kepala | **PASS** | Berjangkar di `frontHairShiftX * 0.52 + hfPhy * 0.65`, terpasang rapat di crown pada `-45°..+45°`. |
| Celah transparan / putih di crown/temple | **PASS** | `crown_white_px = 0` di seluruh 5 sudut (`-45°`, `-30°`, `0°`, `+30°`, `+45°`); terkonfirmasi visual di light & dark bg. |
| Stabilitas physics & zero static offset | **PASS** | Velocity-driven spring (`yawVel` decay `0.72`) kembali ke `0` saat kepala berhenti; nol residual pull-back. |

## Simulasi Eksak Physics 60 FPS (`0° → ±45°`, ramp 0.20s, `auto=False`)
- `t=0.10s`: `yaw=±22.5°`, `back=∓0.290px`, `side=∓0.229px`, `front=∓0.136px`, `ahoge=∓0.881°`
- `t=0.25s`: `yaw=±45.0°`, `back=∓1.061px`, `side=∓0.821px`, `front=∓0.459px`, `ahoge=∓3.118°`
- `t=0.50s`: `yaw=±45.0°`, `back=∓0.985px`, `side=∓0.689px`, `front=∓0.339px`, `ahoge=∓2.514°`
- `t=1.00s`: `yaw=±45.0°`, `back=∓0.287px`, `side=∓0.140px`, `front=∓0.053px`, `ahoge=∓0.552°`
- `t=1.50s`: `yaw=±45.0°`, `back=∓0.079px`, `side=∓0.026px`, `front=∓0.008px`, `ahoge=∓0.115°`

## Catatan Transparansi Runtime
- `console_errors = []`, `page_errors = []`.
- Di headless Chrome (software rendering), waktu wall-clock frame pertama melewati `0.20s`, sehingga pada sampel CDP `t=0.10s` sudut `curYaw` sudah `±45°`; konvergensi akhir (`MAE vs static`: `0.405 → 0.172 → 0.112 → 0.095 → 0.089` untuk `+45°`, dan `0.318 → 0.142 → 0.103 → 0.089 → 0.088` untuk `-45°`) tervalidasi bersih. Residual `~0.088` berasal dari `phy.cord` (`-bodyShiftX * 0.25`) yang aktif saat `physics=True` dibanding `0` saat `physics=False`, bukan dari offset rambut.
- Simulasi eksak 60 FPS memastikan respon rambut selama ramp `0.10s` dan `0.25s` benar-benar dinamis, simetris, dan kembali ke nol.
