"""Automated validation suite for the Ohto Ai Live2D project (V3.1 Polished).

Checks:
1. Protected artwork SHA-256 identity vs backup_round3_pre_head_ear_fix (34 unchanged)
   and exact recorded post-cleanup SHA-256 for the 2 authorized edge-halo fixes
   (Body_Neck_Base.png, Head_Hair_Side_Right.png).
2. Layer & keyform RGBA integrity, dimensions (832x1248), non-empty alpha.
3. Master PSD validity & structure (bag groups hidden by default).
4. layer_manifest.json & rig_config.json schema, asset references, bag-off default,
   and honest native_cubism_status flags.
5. index.html LAYER_NAMES asset existence, v3.1 title, and default bag: false.
6. Zero leaked limbal ring pixels in Head_Eye_Left_Lashes / Head_Eye_Right_Lashes lower arc.
7. Mouth pivot alignment consistency across manifest, rig_config, and index.html.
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
AUTHORIZED_HALO_FIXES = {
    "Body_Neck_Base.png": {
        "before_r3": "8c1575d755f1058c02c60e42cbdd2c9f13c459e0d5eb2e42e0f96a11933b4c1b",
        "after": "237e4fbdf799b9364f70870611994f93f5e7e978bef4cf8fbb07c85087abed2e",
    },
    "Head_Hair_Side_Right.png": {
        "before_r3": "fe27eb6fec5f2485ce8b57210b439b622ccbd09c0f1fda0f9ff55fdf1edf0b64",
        "after": "48adfcfd439e6828c1f302b8c4c17a7216965448974036724c1bb06bca8e639c",
    },
}


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    errors: list[str] = []

    # 1. Protected PNG byte-for-byte preservation check (34 untouched vs R3 + 2 authorized halo cleanups)
    checked_prot = 0
    checked_auth = 0
    for fn in sorted(os.listdir(BACKUP_LAYERS)):
        if fn.endswith(".png") and fn.startswith(PROTECTED_PREFIXES):
            bp = os.path.join(BACKUP_LAYERS, fn)
            cp = os.path.join(LAYERS, fn)
            if not os.path.exists(cp):
                errors.append(f"Missing protected layer: {fn}")
            elif fn in AUTHORIZED_HALO_FIXES:
                meta = AUTHORIZED_HALO_FIXES[fn]
                if sha256(bp) != meta["before_r3"]:
                    errors.append(f"Backup hash drift for authorized layer: {fn}")
                if sha256(cp) != meta["after"]:
                    errors.append(f"Authorized layer hash mismatch: {fn}")
                checked_auth += 1
            elif sha256(bp) != sha256(cp):
                errors.append(f"Protected layer modified: {fn}")
            checked_prot += 1
    print(f"[CHECK 1] Protected PNG SHA-256 identity: {checked_prot - checked_auth} untouched vs R3, {checked_auth} authorized halo-fix verified (total {checked_prot})")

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
    if "(v3.1)" not in html:
        errors.append("index.html <title> is not synced to v3.1")
    print(f"[CHECK 5] index.html validated: {len(ln_list)} referenced assets, title v3.1, default bag off")

    # 6. Eye lash leak check (lower arc interior should have zero leaked dark iris ring pixels)
    for nm, ecx, ecy in [("Head_Eye_Left_Lashes", 385.0, 210.5), ("Head_Eye_Right_Lashes", 450.0, 210.5)]:
        arr = np.array(Image.open(os.path.join(LAYERS, f"{nm}.png")).convert("RGBA"))
        # Inside iris middle band y=204..221, x=ecx-9..ecx+9 should be completely transparent on lashes!
        iy0, iy1 = int(round(ecy - 6)), int(round(ecy + 10))
        ix0, ix1 = int(round(ecx - 9)), int(round(ecx + 9))
        leaked = int((arr[iy0:iy1, ix0:ix1, 3] > 60).sum())
        if leaked > 0:
            errors.append(f"Leaked iris pixels inside {nm} center band: {leaked}")
        else:
            print(f"[CHECK 6] {nm}: 0 leaked iris pixels in center/lower-arc zone")

    # 7. Mouth pivot alignment consistency across manifest, rig_config, and index.html
    m_man = manifest.get("head_anchors", {}).get("mouth_center")
    m_rig = rig.get("pivots", {}).get("mouth")
    if m_man != [417.0, 257.0] or m_rig != [417.0, 257.0] or "mouth: [417.0, 257.0]" not in html:
        errors.append(f"Mouth pivot mismatch: manifest={m_man} rig={m_rig}")
    else:
        print("[CHECK 7] Mouth pivot synced across manifest, rig_config, and index.html: [417.0, 257.0]")

    if errors:
        print("\n[FAILED]")
        for e in errors:
            print("  -", e)
        return 1
    print("\n[PASS] All automated project validations passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
