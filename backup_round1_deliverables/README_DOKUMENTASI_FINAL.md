# OHTO AI — MASTER CHARACTER PRODUCTION & LIVE2D DELIVERABLE DOCUMENTATION

**Character:** Ohto Ai  
**Project Type:** 2D Anime Character / Live2D-Ready Asset Library & Interactive Rig  
**Primary Identity Reference:** `Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp`  
**Master Production Canvas:** `832 x 1248 px` (RGBA 8-bit)  
**Deliverable Root:** `deliverables/`

---

## 1. Quick Launch — Interactive Live2D Rig Viewer

Run a quick local HTTP server inside `deliverables/` (required so the browser can load all 51 local PNG layers cleanly without CORS tainting):

```powershell
cd "C:\Users\LENOVO X13\Downloads\OHTO_AI_LIVE2D_ANTIGRAVITY\deliverables"
python -m http.server 8080
```

Then open: **http://localhost:8080/08_live2d_rig/index.html**

Controls available in the studio viewer:
- **Head 9-Axis Rotation** (`Yaw ±30°`, `Pitch ±25°`, `Roll ±20°`, plus 9-direction quick buttons)
- **Independent Eyes & Gaze** (`Eye L Amber`, `Eye R Blue`, `Gaze X/Y`, auto-blink toggle)
- **Expressions** (`Neutral`, `Happy`, `Sad`, `Angry`, `Surprised`, `Wink`, `Sleepy`)
- **Lip-Sync Mouth Shapes** (`Closed`, `A`, `I`, `U`, `E`, `O`, `Smile`, `Frown`)
- **Body & Accessories** (`Body Sway`, `Body Pitch`, **Crossbody Bag & Strap Toggle**, `Auto Breath & Blink`, `Physics`)
- **QA Debug Overlays** (`Full Body / Head Close-Up`, `Deformer Pivots & Bones`, `Head Parallax Mesh Grid`, `Pointer Mouse Tracking`, `Light Studio Background`)

---

## 2. Opening in Live2D Cubism / Photoshop / Clip Studio Paint

Open **`deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd`**:
- Format: Adobe Photoshop PSD v1, `832 x 1248`, 8-bit RGB + Alpha, PackBits RLE compressed (`~1.91 MB`)
- Structure: **13 organized layer groups / 77 entries** (`51` art layers + open/close group dividers), full Unicode (`luni`) layer names
- Verified structurally via pure-Python parser (`tools/psd_writer.py`)
- Toggle groups **`Accessory_Bag_Back`** and **`Accessory_Bag_Front`** to hide/show the royal-blue crossbody bag and strap cleanly while keeping `Clothing_Hoodie_Main` 100% intact.
- Use **`deliverables/08_live2d_rig/rig_config.json`** for exact pivot coordinates, deformer parent-child hierarchy, parameter ranges, expression presets, and damped-spring physics values when building native `.cmo3` / `.moc3` rigs in Live2D Cubism Editor.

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
