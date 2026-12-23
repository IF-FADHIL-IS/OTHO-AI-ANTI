"""Automated validation suite for the Ohto Ai Live2D project (Round 3).

Checks:
1. Protected artwork SHA-256 identity vs backup_round3_pre_head_ear_fix.
2. Layer & keyform RGBA integrity, dimensions (832x1248), non-empty alpha.
3. Master PSD validity & structure (bag groups hidden by default).
4. layer_manifest.json & rig_config.json schema, asset references, bag-off default,
   and honest native_cubism_status flags.
5. index.html LAYER_NAMES asset existence & default bag: false.
6. Zero leaked limbal ring pixels in Head_Eye_Left_Lashes / Head_Eye_Right_Lashes lower arc.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psd_writer import validate_psd

ROOT = "deliverables"
LAYERS = os.path.join(ROOT, "02_layers_png")
BACKUP_LAYERS = os.path.join("backup_round3_pre_head_ear_fix", "deliverables", "02_layers_png")
PROTECTED_PREFIXES = ("Head_Mouth_", "Head_Hair_", "Body_", "Clothing_", "Accessory_Bag_")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    errors: list[str] = []

    # 1. Protected PNG byte-for-byte preservation check
    checked_prot = 0
    for fn in sorted(os.listdir(BACKUP_LAYERS)):
        if fn.endswith(".png") and fn.startswith(PROTECTED_PREFIXES):
            bp = os.path.join(BACKUP_LAYERS, fn)
            cp = os.path.join(LAYERS, fn)
            if not os.path.exists(cp):
                errors.append(f"Missing protected layer: {fn}")
            elif sha256(bp) != sha256(cp):
                errors.append(f"Protected layer modified: {fn}")
            checked_prot += 1
    print(f"[CHECK 1] Protected PNG SHA-256 identity: {checked_prot} checked")

    # 2. Manifest & referenced PNG integrity
    with open(os.path.join(ROOT, "layer_manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)
    if manifest.get("bag_default_visible") is not False:
        errors.append("layer_manifest.json bag_default_visible is not False")

    all_entries = manifest["layers"] + manifest["keyforms"]
    for ent in all_entries:
        fp = os.path.join(ROOT, ent["file"])
        if not os.path.exists(fp):
            errors.append(f"Missing manifest asset: {fp}")
            continue
        im = Image.open(fp)
        if im.size != (832, 1248) or im.mode != "RGBA":
            errors.append(f"Bad size/mode {ent['file']}: {im.size} {im.mode}")
        a = np.array(im)[:, :, 3]
        if int((a > 10).sum()) == 0:
            errors.append(f"Empty alpha: {ent['file']}")
    print(f"[CHECK 2] Manifest PNGs validated: {len(all_entries)} layers+keyforms")

    # 3. PSD validation
    psd_path = os.path.join(ROOT, "06_psd_master", "OHTO_AI_MASTER_LIVE2D.psd")
    psd_val = validate_psd(psd_path)
    if not psd_val.get("valid"):
        errors.append(f"PSD invalid: {psd_val}")
    print(f"[CHECK 3] PSD structural validation: valid={psd_val.get('valid')} layers={psd_val.get('layer_count')} bytes={psd_val.get('file_bytes')}")

    # 4. rig_config.json checks
    with open(os.path.join(ROOT, "08_live2d_rig", "rig_config.json"), "r", encoding="utf-8") as f:
        rig = json.load(f)
    if rig.get("bag_removed_in_final") is not True:
        errors.append("rig_config.json bag_removed_in_final is not True")
    if rig.get("native_cubism_status", {}).get("moc3_exported") is not False:
        errors.append("rig_config.json must not claim moc3_exported=True without verified export")
    for k, rel in rig.get("head_keyform_assets", {}).items():
        if not os.path.exists(os.path.join(ROOT, rel)):
            errors.append(f"Missing rig keyform {k}: {rel}")
    print(f"[CHECK 4] rig_config.json validated: {len(rig.get('parameters', []))} params, {len(rig.get('vtube_studio_mapping', []))} VTS mappings")

    # 5. index.html LAYER_NAMES & default bag: false
    with open(os.path.join(ROOT, "08_live2d_rig", "index.html"), "r", encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"const LAYER_NAMES = \[(.*?)\];", html, re.S)
    if not m:
        errors.append("Could not find LAYER_NAMES in index.html")
        ln_list = []
    else:
        ln_list = re.findall(r'"([^"]+)"', m.group(1))
        for nm in ln_list:
            fp = os.path.join(LAYERS, nm + ".png")
            if not os.path.exists(fp):
                errors.append(f"index.html references missing PNG: {fp}")
    if "bag: false" not in html:
        errors.append("index.html does not default bag: false")
    if 'id="bagToggle" type="checkbox" checked' in html:
        errors.append("index.html bagToggle checkbox is checked by default")
    print(f"[CHECK 5] index.html validated: {len(ln_list)} referenced assets, default bag off")

    # 6. Eye lash leak check (lower arc interior should have zero leaked dark iris ring pixels)
    for nm, ecx, ecy in [("Head_Eye_Left_Lashes", 386.5, 210.5), ("Head_Eye_Right_Lashes", 448.5, 210.5)]:
        arr = np.array(Image.open(os.path.join(LAYERS, f"{nm}.png")).convert("RGBA"))
        # Inside iris middle band y=204..221, x=ecx-9..ecx+9 should be completely transparent on lashes!
        iy0, iy1 = int(round(ecy - 6)), int(round(ecy + 10))
        ix0, ix1 = int(round(ecx - 9)), int(round(ecx + 9))
        leaked = int((arr[iy0:iy1, ix0:ix1, 3] > 60).sum())
        if leaked > 0:
            errors.append(f"Leaked iris pixels inside {nm} center band: {leaked}")
        else:
            print(f"[CHECK 6] {nm}: 0 leaked iris pixels in center/lower-arc zone")

    if errors:
        print("\n[FAILED]")
        for e in errors:
            print("  -", e)
        return 1
    print("\n[PASS] All automated project validations passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
