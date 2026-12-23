# OHTO AI — MASTER ASSET MAP & DISCREPANCY LOG

## 1. Reference Source Priority (Bagian 1.1)

| Priority | File | Role |
|---:|---|---|
| 1 | `Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp` | **Primary Source of Truth** (1211×1299 RGB) — identity, palette, heterochromia, hair clip, hoodie, shorts, socks, sneakers, bag strap chirality |
| 2 | `Paket_Lengkap_Referensi_Ohto_Ai/01_AI_CONCEPT_MASTER_REFERENCE.png` | AI concept reference (head 9-axis & rig checklist only) |
| 3 | `Paket_Lengkap_Referensi_Ohto_Ai/02_AI_CONCEPT_ANGLE_AND_LAYER_GUIDE.png` | AI concept reference (angle & layer breakdown hints only) |
| 4 | `Paket_Lengkap_Referensi_Ohto_Ai/03_AI_CONCEPT_HEAD_TURN_AND_VARIATIONS.png` | AI concept reference (turnaround & expressions) |
| 5 | `Paket_Lengkap_Referensi_Ohto_Ai/04_AI_CONCEPT_COMPLETE_TURNAROUND_AND_RIGGING.png` | AI concept reference (hair strand & pose ideas) |
| 6 | `Paket_Lengkap_Referensi_Ohto_Ai/05_AI_CONCEPT_EXPRESSIONS_HAIR_AND_OUTFITS.png` | AI concept reference (additional expression states) |
| 7 | `Paket_Lengkap_Referensi_Ohto_Ai/ADDENDUM_REFERENSI_KONSEP.txt` | Addendum caveat on AI concept sheets |
| 8 | `Paket_Lengkap_Referensi_Ohto_Ai/README_PAKET_REFERENSI_OHTO_AI.txt` | Package documentation & QA target checklist |

## 2. Discrepancy Log (`00` Original vs `01–05` AI Concept Sheets)

In accordance with Bagian 1.1, every conflict was resolved in favor of `00_ORIGINAL_OHTO_AI_REFERENCE.webp`:

1. **Eye Label Swaps (`01`, `02`, `04`, `05`)**: Some AI concept panels label viewer's-left amber eye as "Left Eye (Gold)" without specifying viewer vs character perspective, creating ambiguity. **Resolution:** Always use anatomical convention + explicit viewer note: **Character's Right / Viewer's Left = AMBER (`#DDAE49`)**; **Character's Left / Viewer's Right = BLUE (`#4882C9`)**.
2. **Hair Clip Side Flip (`01`, `03`, `04`)**: Several AI head-turn panels mirror the green hollow triangle clip onto the wrong side of the head during yaw/roll. **Resolution:** Locked strictly to **Character's Right / Viewer's Left** side of bangs across all production assets and rig views.
3. **Sunflower Emblem Drift**: Several concept panels vary leaf count, petal shading, or stem height. **Resolution:** Locked to `00` design (brown-orange center `#9B441C`, golden petals, green vertical stem `#2F7525`, two symmetric pairs of upward-angled leaves feeding into the kangaroo pocket flap).
4. **Bag Strap Chirality & Toggle Integrity**: All views must match `00`: front strap runs from viewer's-left shoulder to viewer's-right hip; back strap mirrors from viewer's-right shoulder to viewer's-left hip. Turning off the bag removes BOTH bag body, straps, and strap cast shadow with zero holes or scars on the yellow hoodie.
5. **Back-View Ahoge Note (`turnaround_6view.jpg`)**: On the 6th panel (Back View) of the generated turnaround sheet, the ahoge curves slightly right rather than strictly mirroring left as seen from behind. Documented honestly as a minor concept-sheet chirality variance; the front master rig follows `00` strictly.

## 3. Master Deliverables Structure

- `deliverables/01_master_artwork/`
  - `CHARACTER_CONSTRUCTION_SHEET.png` — Annotated proportion grid, head volume, verified palette, turnaround & bag-toggle summary
  - `base_fullbody_nobag.jpg` — High-res clean bagless A-pose production base (832×1248)
  - `turnaround_6view.jpg` — 6-view horizontally baseline-aligned turnaround (Front Bag / Front No-Bag / 3/4 L / 3/4 R / Left Profile / Back)
  - `head_hair_decomposition.jpg` — 2×2 clean head/hair/eyes/ahoge source sheet (1024×1024)
  - `expression_mouth_bag_sheet.jpg` — Clean 4-expression, 5-vowel mouth, and isolated bag/strap source sheet (1152×864)
- `deliverables/02_layers_png/` — **51 transparent RGBA PNG layers** + 2 flat isolated bag reference PNGs (`832×1248` aligned master coordinate space)
- `deliverables/03_hidden_artwork_qa/hidden_artwork_inspection_sheet.png` — Checkerboard occlusion-reconstruction verification grid
- `deliverables/04_expressions/` — Transparent cutouts of `Surprised`, `Sad`, `Angry`, and `Sleepy` expression heads
- `deliverables/05_mouth_shapes/` — Isolated transparent RGBA mouth vowels (`A`, `I`, `U`, `E`, `O`) + swatch references
- `deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd` — Validated 8-bit RGBA PackBits RLE layered PSD (`832×1248`, 13 groups / 77 entries, Unicode layer names, compatible with Photoshop, Clip Studio Paint, Photopea, Krita, and Live2D Cubism)
- `deliverables/07_previews/` — Full-body Bag ON/OFF previews, zoomed head close-up, side-by-side Bag Toggle QA, and 18-panel Exploded Layer Atlas
- `deliverables/08_live2d_rig/`
  - `index.html` — Real-time interactive Live2D-style rig, mesh-parallax & damped-spring physics viewer
  - `rig_config.json` — Complete Live2D parameter ranges, pivots, deformer hierarchy, physics tuning & expressions
  - `MOTION_CONSTRUCTION_SHEET.png` — Annotated motion, expression, lip-sync, deformer tree & physics specification sheet
- `deliverables/09_qa_screenshots/` — Real headless-Chrome rendered screenshots across angles, expressions, lip-sync vowels, bag toggle, and pivot/mesh overlays
- `deliverables/layer_manifest.json` — Exact bounding boxes, sizes, head anchor coordinates & PSD validation metadata
