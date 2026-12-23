# OHTO AI — MASTER CHARACTER PRODUCTION & LIVE2D DELIVERABLE DOCUMENTATION

**Character:** Ohto Ai  
**Project Type:** 2D Anime Character / Live2D-Ready Asset Library & Interactive Rig  
**Primary Identity Reference:** `Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp`  
**Master Production Canvas:** `832 x 1248 px` (RGBA 8-bit)  
**Deliverable Root:** `deliverables/`  
**Current Revision:** `v3.1` (`round4_restored_r2_anatomy_with_v3_rotation_and_scale_fix`)

---

## 1. Quick Launch — Interactive Live2D Rig Viewer

Run a quick local HTTP server inside `deliverables/` (required so the browser can load all 60 local PNG layers/keyforms cleanly without CORS tainting):

```powershell
cd "C:\Users\LENOVO X13\Downloads\OHTO_AI_LIVE2D_ANTIGRAVITY\deliverables"
python -m http.server 8080
```

Then open: **http://localhost:8080/08_live2d_rig/index.html**

Controls available in the studio viewer:
- **Head 9-Axis Rotation & Profiles** (`Yaw ±90°`, `Pitch ±25°`, `Roll ±20°`, quick buttons for `Prof L`, `3/4 L`, `Front`, `3/4 R`, `Prof R`, plus 9-direction grid including all 4 diagonals)
- **Independent Eyes & Gaze** (`Eye L Amber`, `Eye R Blue`, `Gaze X/Y`, auto-blink toggle)
- **Expressions** (`Neutral`, `Happy`, `Sad`, `Angry`, `Surprised`, `Wink`, `Sleepy`)
- **Lip-Sync Mouth Shapes** (`Closed`, `A`, `I`, `U`, `E`, `O`, `Smile`, `Frown`)
- **Body & Physics** (`Body Sway`, `Body Pitch`, `Auto Breath & Blink`, `Physics`, `Light Studio Background`; removed bag/strap stays OFF by default under `Legacy Bag Archive (Removed)`)
- **QA Debug Overlays** (`Full Body / Upper Body / Head Close-Up`, `Deformer Pivots & Bones`, `Head 3D Sphere Mesh`, `Pointer Mouse Tracking`)

---

## 2. Opening in Live2D Cubism / Photoshop / Clip Studio Paint

Open **`deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd`**:
- Format: Adobe Photoshop PSD v1, `832 x 1248`, 8-bit RGB + Alpha, PackBits RLE compressed (`~2.18 MB`)
- Structure: **95 layer/group entries** including `Head_Ear_Left` & `Head_Ear_Right` (with hidden inner flaps), zero-leak separated eyes, 8 preserved mouth shapes, preserved hair/body/hoodie, `Head_Keyforms_Ref_Hidden` reference group, and bag groups **`Accessory_Bag_Back_REMOVED`** / **`Accessory_Bag_Front_REMOVED`** hidden by default.
- Verified structurally via pure-Python parser (`tools/psd_writer.py`) and automated suite (`tools/validate_project.py`).
- Use **`deliverables/08_live2d_rig/rig_config.json`** for Cubism-named parameters (`22` params), deformer hierarchy, pivot coordinates, physics tuning, and `vtube_studio_mapping` (`13` VTS bindings).

*(Honest status: no native Live2D Cubism `.cmo3`/`.moc3` binary has been compiled or verified in VTube Studio yet, because Live2D Cubism Editor is not installed in this environment.)*

---

## 3. Complete Deliverables Checklist (Bagian 9)

| # | Deliverable | Path | Status |
|---:|---|---|---|
| 1 | Character Construction Sheet | `deliverables/01_master_artwork/CHARACTER_CONSTRUCTION_SHEET.png` | Complete |
| 2 | Character Turnaround Sheet (6-View) | `deliverables/01_master_artwork/turnaround_6view.jpg` | Complete |
| 3 | Complete Body Decomposition | `deliverables/02_layers_png/Body_*.png`, `Clothing_*.png`, `Accessory_*.png` | Complete |
| 4 | Complete Head Decomposition | `deliverables/02_layers_png/Head_Face_*.png`, `Head_Ear_*.png`, `Head_Eye_*.png`, `Head_Eyebrow_*.png`, `Head_Nose.png` | Complete |
| 5 | Hair Decomposition | `deliverables/02_layers_png/Head_Hair_*.png` (back main/L/R/inner shadow, side L/R, center bangs, green clip, ahoge) | Complete |
| 6 | Facial Expression Assets | `deliverables/04_expressions/*.png` + live rig states (`Neutral`, `Happy`, `Sad`, `Angry`, `Surprised`, `Wink`, `Sleepy`) | Complete |
| 7 | Mouth Shape Assets (`A/I/U/E/O`) | `deliverables/05_mouth_shapes/*.png` + `Head_Mouth_*.png` (`Closed`, `A`, `I`, `U`, `E`, `O`, `Happy`, `Sad`) | Complete |
| 8 | Hidden Artwork Reconstruction | `deliverables/03_hidden_artwork_qa/hidden_artwork_inspection_sheet.png` | Complete |
| 9 | Motion Construction Sheet | `deliverables/08_live2d_rig/MOTION_CONSTRUCTION_SHEET.png` | Complete |
| 10 | Layered PSD Master File | `deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd` | Validated |
| 11 | Transparent PNGs per Part | `deliverables/02_layers_png/` (**51 aligned RGBA layers** + 2 flat bag refs) | Complete |
| 12 | Layer Manifest | `deliverables/layer_manifest.json` | Complete |
| 13 | Rig Configuration | `deliverables/08_live2d_rig/rig_config.json` | Complete |
| 14 | Interactive Live2D Rig Viewer | `deliverables/08_live2d_rig/index.html` | Complete |
| 15 | Rendered QA Screenshots | `deliverables/09_qa_screenshots/*.png` + `QA_LIVE_RIG_CONTACT_SHEET.png` | Complete |
| 16 | Final Documentation & Asset Map | `deliverables/README_DOKUMENTASI_FINAL.md`, `deliverables/ASSET_MAP.md` | Complete |

---

## 4. Quality Assurance Summary (Bagian 8)

### Art QA
- **Identity Fidelity:** Verified directly against `00_ORIGINAL_OHTO_AI_REFERENCE.webp`. Hair base `#171C3D`, cobalt highlight `#344A99`, lime-green hollow triangle clip `#A4C636` (viewer's left / character's right), heterochromia eyes (viewer's left = AMBER `#DDAE49`, viewer's right = BLUE `#4882C9`), yellow sunflower hoodie `#FDE21E`, navy/sky shorts, striped socks, chunky sneakers.
- **Hidden Artwork:** Verified on checkerboard sheet (`hidden_artwork_inspection_sheet.png`): bald skull/face base, upward/downward neck extension, full rounded rear hair mass, clip-removed & navy-filled front hair, shoulder domes behind hoodie torso, thigh top extensions behind shorts, rounded knee joint overlaps, shorts waist extension, and 100% strap-free yellow hoodie.
- **Bag Toggle Proof:** Side-by-side comparison (`qa_bag_toggle_comparison.png`) AND live headless-Chrome renders (`qa_01_live_rig_full_bag_on.png` vs `qa_02_live_rig_full_bag_off.png`) confirm disabling bag removes both bag body, strap, and cast shadow with zero holes or artifacts on the hoodie.

### Rig & Animation QA (Live Headless-Chrome Renders)
- 12 live screenshots + 3×3 contact sheet rendered at full fidelity via Chrome headless from `08_live2d_rig/index.html`.
- Head 9-axis rotation (`Yaw ±28°`, `Pitch ±22°`, `Roll ±6°`), independent heterochromia gaze tracking, expressions (`Neutral`, `Happy`, `Angry`, `Wink`), and lip-sync vowels (`A`, `O`) all rendered cleanly without holes, torn joints, or disconnected necks.
- Known conservative limits (documented transparently):
  - Extreme 90° profile head turns are intentionally gated out of the front-rig yaw slider (`±30°` max) to avoid flat-plane stretching; true profile reference is supplied in `turnaround_6view.jpg`.
  - On the generated `turnaround_6view.jpg` back-view panel, the ahoge curves slightly right rather than strictly mirroring left from behind.

### Native Tooling Note
- Production pipeline scripts are preserved cleanly under `tools/`:
  - `tools/psd_writer.py` — Pure-Python PSD v1 RLE writer & structural validator
  - `tools/decompose_ohto_ai.py` — Matting, decomposition, occlusion reconstruction & PSD export
  - `tools/build_construction_sheets.py` — Annotated Character & Motion Construction Sheets
  - `tools/capture_qa_screenshots.py` — Automated local-server headless Chrome QA screenshot suite

*(Note: This package delivers a fully decomposed, validated PSD + 51 transparent RGBA layers + rig specification + real-time interactive Web/Canvas Live2D rig. If native Live2D Cubism `.moc3`/`.cmo3` binaries are required for VTube Studio / Cubism SDK, import `OHTO_AI_MASTER_LIVE2D.psd` directly into Live2D Cubism Editor using `rig_config.json` as the exact rig blueprint.)*
