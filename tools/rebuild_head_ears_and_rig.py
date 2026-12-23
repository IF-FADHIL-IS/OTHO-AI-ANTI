"""Round 3: Ohto Ai Facial Anatomy, Zero-Leak Eyes, Both Ears (Front/3Q/Profile),
Profile Hair Keyforms & Bagless Cubism-Ready PSD Rebuild.

STRICT PRESERVATION:
- Computes SHA-256 hashes of all approved protected PNGs before & after and
  asserts byte-for-byte identity:
  * Head_Mouth_* (all 8 mouth shapes)
  * Head_Hair_Back_*, Head_Hair_Side_*, Head_Hair_Front_Center,
    Head_Hair_Clip_Green, Head_Hair_Ahoge
  * Body_Neck_Base, Body_Hand_*, Body_Leg_*, Body_Shoe_*
  * Clothing_Hoodie_*, Clothing_Sleeve_*, Clothing_Shorts_Main
  * Accessory_Bag_* (kept on disk for archive; hidden by default in final model)

UPDATES / CREATES:
- deliverables/02_layers_png/Head_Face_Base.png (wider, softer Ref 00 cheek/chin)
- deliverables/02_layers_png/Head_Face_Blush.png
- deliverables/02_layers_png/Head_Nose.png
- deliverables/02_layers_png/Head_Ear_Left.png & Head_Ear_Right.png
  (original hhd ears with seamless hidden inner skin flaps extending behind face)
- deliverables/02_layers_png/Head_Eye_Left_* / Right_* / Eyebrow_*
  (zero leaked iris rings on lashes; exact Ref 00 eye spacing 62px & scale 0.376)
- deliverables/02_layers_png/keyforms/:
  * Head_Face_Key_3Q_Left/Right, Profile_Left/Right, Pitch_Up/Down, Underside_Chin
  * Head_Ear_Profile_Near_Left/Right (sculpted 4x supersampled anime ears)
  * Head_Eye_Profile_Left_Blue / Right_Amber (cleanly recessed original irises)
  * Head_Hair_Inner_Cap_Hidden (tight cavity only, NEVER protrudes past bangs!)
  * Head_Hair_Profile_Left_Back/Front & Right_Back/Front (feathered bob matched to Ref 00 side view)
  * Head_Hair_Up_Underside & Head_Hair_Down_Crown
- Rebuilds validated deliverables/06_psd_master/OHTO_AI_MASTER_LIVE2D.psd
  with Accessory_Bag_* groups hidden (visible=False) by default.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from collections import deque
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psd_writer import PSDBuilder, validate_psd

CANVAS_W, CANVAS_H = 832, 1248
OUT_DIR = "deliverables"
LAYERS_DIR = os.path.join(OUT_DIR, "02_layers_png")
KEYFORMS_DIR = os.path.join(LAYERS_DIR, "keyforms")
HIDDEN_DIR = os.path.join(OUT_DIR, "03_hidden_artwork_qa")
PSD_DIR = os.path.join(OUT_DIR, "06_psd_master")
PREVIEW_DIR = os.path.join(OUT_DIR, "07_previews")

for d in (KEYFORMS_DIR, HIDDEN_DIR, PSD_DIR, PREVIEW_DIR):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------------------
# Color palette (skin from Ref 00; hair palette sampled dynamically from approved PNG)
# ---------------------------------------------------------------------------
SKIN_BASE = (254, 224, 202, 255)
SKIN_SHADOW = (232, 183, 158, 255)
SKIN_CONCHA = (224, 166, 142, 255)
SKIN_DEEP = (205, 142, 120, 235)
SKIN_UNDER_CHIN = (222, 168, 144, 210)
FACE_OUTLINE = (54, 34, 24, 255)

# Exact restored R2 (backup_round3_pre_head_ear_fix) facial landmarks mapped onto 832x1248 canvas
# Restores previously approved Ohto Ai proportions while keeping v3.0 rotation, ears & profile hair!
HEAD_CX = 417.5
CHIN_Y = 280.0
EYE_MID_Y = 210.5
EYE_DIST = 65.0
EYE_L_POS = (385.0, 210.5)   # AMBER (viewer left / character right)
EYE_R_POS = (450.0, 210.5)   # BLUE  (viewer right / character left)
EYE_SCALE = 0.358
NOSE_POS = (417.8, 232.0)
MOUTH_CENTER = (417.0, 257.0)  # Exact dark-ink center of preserved Head_Mouth_Closed.png (417.00, 257.03)

PROTECTED_PREFIXES = (
    "Head_Mouth_",
    "Head_Hair_",
    "Body_",
    "Clothing_",
    "Accessory_Bag_",
)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sample_hair_palette() -> Dict[str, Tuple[int, int, int, int]]:
    """Sample exact navy base, shadow, highlight & ink colors from approved hair PNG."""
    im = np.array(Image.open(os.path.join(LAYERS_DIR, "Head_Hair_Front_Center.png")).convert("RGBA"))
    opaque = im[im[:, :, 3] > 235][:, :3].astype(np.float32)
    lum = opaque.mean(axis=1)
    blue_excess = opaque[:, 2] - opaque[:, 0]
    dark = opaque[lum < 26]
    mid = opaque[(lum >= 26) & (lum < 52) & (blue_excess > 18)]
    hi = opaque[(lum >= 58) & (blue_excess > 38)]
    def med(arr, fallback):
        if len(arr) < 10:
            return fallback
        c = np.median(arr, axis=0)
        return (int(round(c[0])), int(round(c[1])), int(round(c[2])), 255)
    pal = {
        "ink": med(dark, (10, 13, 34, 255)),
        "base": med(mid, (21, 29, 72, 255)),
        "shadow": (14, 19, 48, 255),
        "mid": (28, 42, 98, 255),
        "highlight": med(hi, (48, 72, 152, 255)),
        "spec": (72, 102, 190, 255),
    }
    print("[PALETTE] Sampled approved hair palette:", pal)
    return pal


# ---------------------------------------------------------------------------
# Smooth curve helpers
# ---------------------------------------------------------------------------

def eval_catmull_rom(pts: List[Tuple[float, float]], closed: bool = True, samples_per_seg: int = 16) -> List[Tuple[float, float]]:
    n = len(pts)
    if n < 3:
        return pts
    out: List[Tuple[float, float]] = []
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                (2.0 * p1[0]) + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1]) + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


# Restored R2 (backup_round3_pre_head_ear_fix) delicate oval-V face contours (synced 1:1 with index.html!)
# Front eye-line=102px, cheek=96px, lower=84px, jaw=61px, chin=280.0 (zero left-cheek hair smudge!)
FACE_CONTOUR_FRONT: List[Tuple[float, float]] = [
    (417.5, 134.0),  # 0  top skull center (hidden under hair crown)
    (447.0, 140.0),  # 1  right upper skull
    (467.5, 162.0),  # 2  right temple
    (471.0, 192.0),  # 3  right upper brow edge
    (468.5, 215.0),  # 4  right outer eye-level cheek
    (465.0, 235.5),  # 5  right full cheek
    (459.5, 252.0),  # 6  right lower cheek
    (448.0, 265.0),  # 7  right jaw curve
    (433.0, 274.5),  # 8  right chin taper
    (417.5, 280.0),  # 9  petite rounded V chin tip
    (402.0, 274.5),  # 10 left chin taper
    (387.0, 265.0),  # 11 left jaw curve
    (375.5, 252.0),  # 12 left lower cheek
    (370.0, 235.5),  # 13 left full cheek
    (366.5, 215.0),  # 14 left outer eye-level cheek
    (364.0, 192.0),  # 15 left upper brow edge
    (367.5, 162.0),  # 16 left temple
    (388.0, 140.0),  # 17 left upper skull
]

# Restored R2 3/4 LEFT (facing viewer's LEFT, yaw = -40°)
FACE_CONTOUR_3Q_LEFT: List[Tuple[float, float]] = [
    (420.5, 134.0),  # 0  top skull center
    (452.0, 140.0),  # 1  near upper skull
    (472.5, 163.0),  # 2  near temple
    (477.0, 194.0),  # 3  near upper brow edge
    (475.5, 217.5),  # 4  near cheek side
    (471.0, 238.5),  # 5  near broad cheek
    (462.5, 254.0),  # 6  near sweeping jaw
    (446.5, 267.0),  # 7  near jaw under-curve
    (424.5, 275.5),  # 8  near chin approach
    (404.5, 279.8),  # 9  petite chin tip shifted toward viewer's left
    (389.5, 273.5),  # 10 far chin taper
    (379.5, 263.5),  # 11 far jaw curve
    (372.5, 249.5),  # 12 far lower cheek
    (367.5, 234.5),  # 13 far gentle rounded cheek curve
    (369.5, 213.5),  # 14 far subtle eye-socket concavity
    (369.0, 190.5),  # 15 far brow/temple edge
    (374.0, 161.0),  # 16 far upper temple
    (394.0, 140.0),  # 17 far upper skull
]

FACE_CONTOUR_3Q_RIGHT: List[Tuple[float, float]] = [
    (2.0 * HEAD_CX - x, y) for (x, y) in
    (FACE_CONTOUR_3Q_LEFT[0:1] + list(reversed(FACE_CONTOUR_3Q_LEFT[1:])))
]

# LEFT PROFILE (yaw = -90°, facing viewer's LEFT) — matched directly to work/ref00_side.png!
# Petite curved forehead -> soft brow dip -> dainty anime nose -> gentle philtrum -> cute soft mouth -> round petite chin -> upward-sloping jaw into ear!
FACE_CONTOUR_PROFILE_LEFT: List[Tuple[float, float]] = [
    (424.0, 134.0),  # 0  crown
    (458.0, 142.0),  # 1  back crown
    (478.0, 168.0),  # 2  occiput upper
    (482.0, 202.0),  # 3  occiput mid (under back hair)
    (476.0, 234.0),  # 4  rear mastoid/ear back
    (463.0, 255.0),  # 5  jaw angle below ear
    (444.0, 265.0),  # 6  sloping jawline mid
    (422.0, 271.5),  # 7  under-jawline
    (403.0, 275.5),  # 8  under-chin
    (389.0, 274.5),  # 9  soft petite chin tip
    (381.0, 265.5),  # 10 lower lip curve
    (381.2, 258.5),  # 11 gentle mouth dimple
    (378.0, 252.0),  # 12 delicate upper lip
    (377.5, 243.5),  # 13 philtrum
    (369.5, 235.5),  # 14 petite anime nose tip (Ref 00 matched!)
    (377.5, 223.0),  # 15 nose bridge / eye dip
    (377.0, 203.0),  # 16 brow / lower forehead
    (381.5, 174.0),  # 17 rounded forehead
    (397.5, 146.0),  # 18 upper forehead
]

FACE_CONTOUR_PROFILE_RIGHT: List[Tuple[float, float]] = [
    (2.0 * HEAD_CX - x, y) for (x, y) in
    (FACE_CONTOUR_PROFILE_LEFT[0:1] + list(reversed(FACE_CONTOUR_PROFILE_LEFT[1:])))
]

# Pitch Up (+25°): broader, flatter rounded underside jaw plane revealing neck beneath!
FACE_CONTOUR_PITCH_UP: List[Tuple[float, float]] = [
    (x + (3.2 if i in (6, 7) else (-3.2 if i in (11, 12) else (1.5 if i == 5 else (-1.5 if i == 13 else 0.0)))),
     y - (9.5 if i == 9 else (8.4 if i in (8, 10) else (6.5 if i in (7, 11) else (4.0 if i in (6, 12) else (1.8 if i in (5, 13) else 0.0))))))
    for i, (x, y) in enumerate(FACE_CONTOUR_FRONT)
]

# Pitch Down (-25°): steeper dainty V-chin, slightly narrower cheeks, fuller crown
FACE_CONTOUR_PITCH_DOWN: List[Tuple[float, float]] = [
    (x + (-2.4 if i in (6, 7) else (2.4 if i in (11, 12) else (-1.2 if i in (5, 8) else (1.2 if i in (10, 13) else 0.0)))),
     y + (3.8 if i == 9 else (2.4 if i in (8, 10) else (0.5 if i in (7, 11) else (-1.2 if i in (6, 12) else -2.2)))))
    for i, (x, y) in enumerate(FACE_CONTOUR_FRONT)
]


def render_face_contour(
    ctrl_pts: List[Tuple[float, float]],
    outline_start_idx: int,
    outline_end_idx: int,
    under_chin_alpha: int = 0,
    bang_shadow_y: float = 192.0,
    is_profile: int = 0,
    ss: int = 4,
) -> Image.Image:
    W, H = CANVAS_W * ss, CANVAS_H * ss
    pts_hi = [(x * ss, y * ss) for (x, y) in eval_catmull_rom(ctrl_pts, closed=True, samples_per_seg=18)]
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(pts_hi, fill=255)

    skin_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    skin_layer.paste(Image.new("RGBA", (W, H), SKIN_BASE), (0, 0), mask)

    fx_min = min(p[0] for p in ctrl_pts) * ss
    fx_max = max(p[0] for p in ctrl_pts) * ss
    fy_min = min(p[1] for p in ctrl_pts) * ss
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shade)
    shd.ellipse([fx_min - 24 * ss, fy_min - 35 * ss, fx_max + 24 * ss, (bang_shadow_y - 4.0) * ss], fill=(240, 196, 174, 52))
    if under_chin_alpha > 0:
        cx_s = ctrl_pts[9][0] * ss
        cy_s = ctrl_pts[9][1] * ss
        shd.ellipse([cx_s - 48 * ss, cy_s - 14 * ss, cx_s + 48 * ss, cy_s + 18 * ss], fill=(224, 172, 148, under_chin_alpha))
    shade = shade.filter(ImageFilter.GaussianBlur(radius=6.5 * ss))
    s_arr = np.array(shade)
    s_arr[:, :, 3] = (s_arr[:, :, 3].astype(np.float32) * (np.array(mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    skin_layer.alpha_composite(Image.fromarray(s_arr, "RGBA"))

    n = len(ctrl_pts)
    sub_ctrl: List[Tuple[float, float]] = []
    idx = outline_start_idx
    while True:
        sub_ctrl.append((ctrl_pts[idx][0] * ss, ctrl_pts[idx][1] * ss))
        if idx == outline_end_idx:
            break
        idx = (idx + 1) % n
    stroke_pts = eval_catmull_rom(sub_ctrl, closed=False, samples_per_seg=18)

    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    ld.line(stroke_pts, fill=FACE_OUTLINE, width=max(2, int(round(1.55 * ss))), joint="curve")

    if is_profile != 0:
        if is_profile == -1:
            mx0, my0 = 381.0 * ss, 258.6 * ss
            ld.line([(mx0, my0), (mx0 + 5.0 * ss, my0 - 0.5 * ss)], fill=(120, 74, 58, 225), width=int(round(1.1 * ss)))
        else:
            mx0, my0 = (2.0 * HEAD_CX - 381.0) * ss, 258.6 * ss
            ld.line([(mx0, my0), (mx0 - 5.0 * ss, my0 - 0.5 * ss)], fill=(120, 74, 58, 225), width=int(round(1.1 * ss)))

    skin_layer.alpha_composite(line_layer)
    return skin_layer.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)


# ---------------------------------------------------------------------------
# Clean Halo-Free Flood Matting & Zero-Leak Eye Decomposition
# ---------------------------------------------------------------------------

def flood_bg_alpha_clean(img_rgb: Image.Image, white_thresh: int = 235, sat_thresh: int = 23, feather_px: float = 0.5) -> Image.Image:
    arr = np.array(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    cmax = arr.max(axis=2)
    cmin = arr.min(axis=2)
    is_bg_cand = (cmin >= white_thresh) & ((cmax - cmin) <= sat_thresh)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg_cand[0, x]: visited[0, x] = True; q.append((0, x))
        if is_bg_cand[h - 1, x]: visited[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_bg_cand[y, 0] and not visited[y, 0]: visited[y, 0] = True; q.append((y, 0))
        if is_bg_cand[y, w - 1] and not visited[y, w - 1]: visited[y, w - 1] = True; q.append((y, w - 1))

    while q:
        y, x = q.popleft()
        if y > 0 and not visited[y - 1, x] and is_bg_cand[y - 1, x]: visited[y - 1, x] = True; q.append((y - 1, x))
        if y + 1 < h and not visited[y + 1, x] and is_bg_cand[y + 1, x]: visited[y + 1, x] = True; q.append((y + 1, x))
        if x > 0 and not visited[y, x - 1] and is_bg_cand[y, x - 1]: visited[y, x - 1] = True; q.append((y, x - 1))
        if x + 1 < w and not visited[y, x + 1] and is_bg_cand[y, x + 1]: visited[y, x + 1] = True; q.append((y, x + 1))

    fg = ~visited
    edge = ndimage.binary_dilation(visited, iterations=2) & fg
    alpha = fg.astype(np.float32)

    dist_white = np.sqrt(np.sum((255.0 - arr) ** 2, axis=2)) / (math.sqrt(3) * 255.0)
    bright_edge = edge & (cmin > 155) & ((cmax - cmin) < 48)
    alpha[bright_edge] = np.clip(dist_white[bright_edge] / 0.19, 0.0, 1.0)

    rgb_out = arr.copy()
    unmix = bright_edge & (alpha > 0.04) & (alpha < 0.995)
    a3 = alpha[unmix, None]
    rgb_out[unmix] = np.clip((arr[unmix] - (1.0 - a3) * 255.0) / a3, 0, 255)
    alpha[edge & (alpha < 0.25) & (cmin > 205)] = 0.0

    if feather_px > 0:
        a_img = Image.fromarray((alpha * 255).astype(np.uint8), "L")
        a_arr = np.array(a_img.filter(ImageFilter.GaussianBlur(radius=feather_px * 0.45)), dtype=np.float32) / 255.0
        a_arr[ndimage.binary_erosion(fg, iterations=2)] = 1.0
        a_arr[visited] = 0.0
        alpha = a_arr

    rgba = np.dstack([np.clip(rgb_out, 0, 255).astype(np.uint8), np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def place_on_canvas(img: Image.Image, tx: float, ty: float, scale: float = 1.0) -> Image.Image:
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    canvas.alpha_composite(resized, dest=(int(round(tx)), int(round(ty))))
    return canvas


def decompose_zero_leak_eye(
    src_hhd: Image.Image,
    crop_box: Tuple[int, int, int, int],
    iris_cx_abs: float,
    iris_cy_abs: float,
    iris_color: str,
    target_xy: Tuple[float, float],
    eye_scale: float,
    brow_y_shift: float = 2.0,
) -> Dict[str, Image.Image]:
    """Extract original amber/blue eye artwork with ZERO leaked limbal ring arcs in Lashes!"""
    x0, y0, x1, y1 = crop_box
    ec = src_hhd.crop(crop_box)
    e_rgba = flood_bg_alpha_clean(ec, white_thresh=234, sat_thresh=24, feather_px=0.5)
    ea = np.array(e_rgba)
    eh, ew, _ = ea.shape

    icx = iris_cx_abs - x0
    icy = iris_cy_abs - y0
    # Tightly measured outer limbal ring radii in head_hair_decomposition.jpg
    irx, iry = 30.8, 34.8
    yy, xx = np.mgrid[:eh, :ew]
    rr = ea[:, :, 0].astype(np.float32)
    gg = ea[:, :, 1].astype(np.float32)
    bb = ea[:, :, 2].astype(np.float32)
    aa = ea[:, :, 3]
    lum = (rr + gg + bb) / 3.0

    brow_split_y = int(round(775 - y0))
    brow_arr = ea.copy()
    brow_arr[brow_split_y:, :, 3] = 0
    brow_crop = Image.fromarray(brow_arr, "RGBA")

    eye_arr = ea.copy()
    eye_arr[:brow_split_y, :, 3] = 0

    d_iris = np.sqrt(((xx - icx) / irx) ** 2 + ((yy - icy) / iry) ** 2)
    iris_zone = d_iris <= 1.07
    iris_inner = d_iris <= 0.96

    # True thick upper lash line sits ABOVE icy - 26.5 at iris center and curves cleanly down along sides!
    upper_lash_arch = icy - 27.5 + ((xx - icx) / (irx * 1.38)) ** 2 * 13.5
    is_upper_dark_lash = (aa > 85) & (lum < 78) & (yy < upper_lash_arch)
    # Side wings strictly outside the full iris ellipse (d_iris > 1.09)
    is_side_wing = (aa > 85) & (lum < 92) & (d_iris > 1.09) & (yy >= brow_split_y) & (yy < icy + 27.0)
    # Tiny lower lash ticks sit clearly BELOW the bottom limbal ring (y >= icy + 34.2)
    is_lower_tick = (aa > 85) & (lum < 115) & (yy >= icy + 34.2) & (yy <= icy + 42.0) & (np.abs(xx - icx) < irx * 1.15)
    # Soft peach eyelid crease curve strictly above the upper lash
    is_crease = (aa > 70) & (yy < icy - 31.0) & (yy >= brow_split_y) & (rr > 145) & (gg > 95) & (bb < 190)

    # Pure specular white highlights inside iris
    is_hl_raw = (aa > 160) & (d_iris < 0.94) & (rr > 218) & (gg > 218) & (bb > 218)
    hl_mask = is_hl_raw & (yy > icy - 31.0) & (yy < icy + 27.0)

    # 1. Clean Iris (complete limbal ring, NO baked highlights, NO flat cut under upper lash!)
    iris_out = np.zeros_like(eye_arr)
    iris_keep = iris_zone & (aa > 75) & (~is_upper_dark_lash) & (~is_lower_tick)
    iris_out[iris_keep] = eye_arr[iris_keep]
    iris_out[iris_keep, 3] = 255
    # Remove outer white fringe
    iris_fringe = iris_keep & (lum > 190) & (d_iris > 0.96)
    iris_out[iris_fringe, 3] = 0

    if np.any(hl_mask):
        top_hl = hl_mask & (yy < icy)
        bot_hl = hl_mask & (yy >= icy)
        col_top = np.array([56, 34, 14, 255], dtype=np.uint8) if iris_color == "amber" else np.array([22, 42, 94, 255], dtype=np.uint8)
        col_bot = np.array([220, 162, 52, 255], dtype=np.uint8) if iris_color == "amber" else np.array([78, 136, 212, 255], dtype=np.uint8)
        for m, c in ((ndimage.binary_dilation(top_hl, iterations=1) & iris_inner, col_top),
                     (ndimage.binary_dilation(bot_hl, iterations=1) & iris_inner, col_bot)):
            iris_out[m] = c
    top_cap = (d_iris <= 0.98) & (yy < icy - 19.0) & (yy > icy - 34.0) & (iris_out[:, :, 3] < 200)
    iris_out[top_cap] = np.array([42, 24, 12, 255], dtype=np.uint8) if iris_color == "amber" else np.array([18, 30, 68, 255], dtype=np.uint8)
    ia = (iris_out[:, :, 3] > 128).astype(np.float32)
    ia_s = np.array(Image.fromarray((ia * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.55)), dtype=np.float32) / 255.0
    iris_out[:, :, 3] = np.clip(ia_s * 255, 0, 255).astype(np.uint8)
    iris_img = Image.fromarray(iris_out, "RGBA")

    # 2. Specular Highlight
    hl_out = np.zeros_like(eye_arr)
    hl_keep = ndimage.binary_dilation(hl_mask, iterations=1) & (aa > 120) & (lum > 195)
    hl_out[hl_keep] = eye_arr[hl_keep]
    hl_out[hl_keep, 3] = np.clip(((lum[hl_keep] - 180.0) / 55.0) * 255.0, 0, 255).astype(np.uint8)
    hl_img = Image.fromarray(hl_out, "RGBA")

    # 3. ZERO-LEAK Lashes (strictly excludes d_iris <= 1.05 except thick top lash above arch!)
    lash_bool = (is_upper_dark_lash | is_side_wing | is_lower_tick | is_crease) & (aa > 80)
    lash_bool &= ~((d_iris <= 1.07) & (yy >= icy - 26.0) & (yy <= icy + 33.8))
    # Remove any isolated 1-2 px dust specks from lower arc
    labeled, n_cc = ndimage.label(lash_bool & (yy >= icy + 18.0))
    for cc in range(1, n_cc + 1):
        cm = labeled == cc
        if cm.sum() < 4 and np.mean(yy[cm]) < icy + 34.0:
            lash_bool[cm] = False
    lash_out = np.zeros_like(eye_arr)
    lash_out[lash_bool] = eye_arr[lash_bool]
    l_lum = lash_out[:, :, :3].mean(axis=2)
    lash_out[(lash_out[:, :, 3] < 200) & (l_lum > 165) & (~is_crease), 3] = 0
    lash_img = Image.fromarray(lash_out, "RGBA")

    # 4. Compact Clean Sclera matching R2 bbox (35x24) with cool lavender lid shadow
    ss = 3
    scl_hi = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scl_hi)
    sx_pad = irx * 1.48
    sy_top = iry * 0.88
    sy_bot = iry * 0.92
    sc_cx = icx + (-5.5 if iris_color == "amber" else 5.5)
    sd.ellipse([(sc_cx - sx_pad) * ss, (icy - sy_top) * ss, (sc_cx + sx_pad) * ss, (icy + sy_bot) * ss], fill=(252, 249, 247, 255))
    sh_ov = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
    ImageDraw.Draw(sh_ov).ellipse(
        [(sc_cx - sx_pad * 1.1) * ss, (icy - sy_top * 1.25) * ss, (sc_cx + sx_pad * 1.1) * ss, (icy - sy_top * 0.14) * ss],
        fill=(206, 206, 228, 175),
    )
    sh_ov = sh_ov.filter(ImageFilter.GaussianBlur(radius=3.2 * ss))
    sh_arr = np.array(sh_ov)
    sh_arr[:, :, 3] = (sh_arr[:, :, 3].astype(np.float32) * (np.array(scl_hi)[:, :, 3].astype(np.float32) / 255.0)).astype(np.uint8)
    scl_hi.alpha_composite(Image.fromarray(sh_arr, "RGBA"))
    sclera_img = scl_hi.resize((ew, eh), Image.Resampling.LANCZOS)

    # 5. Clean Closed Eyelid Arc
    cl_hi = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cl_hi)
    pts_c = [((sc_cx + t * irx * 1.44) * ss, (icy + 5.5 - (1.0 - t * t) * iry * 0.34) * ss) for t in np.linspace(-1.0, 1.0, 29)]
    cd.line(pts_c, fill=(14, 14, 24, 255), width=8 * ss, joint="curve")
    if iris_color == "amber":
        cd.line([pts_c[1], (pts_c[0][0] - 8 * ss, pts_c[0][1] - 5 * ss)], fill=(14, 14, 24, 255), width=5 * ss)
    else:
        cd.line([pts_c[-2], (pts_c[-1][0] + 8 * ss, pts_c[-1][1] - 5 * ss)], fill=(14, 14, 24, 255), width=5 * ss)
    closed_img = cl_hi.resize((ew, eh), Image.Resampling.LANCZOS)

    tx = target_xy[0] - icx * eye_scale
    ty = target_xy[1] - icy * eye_scale
    return {
        "Sclera": place_on_canvas(sclera_img, tx, ty, eye_scale),
        "Iris": place_on_canvas(iris_img, tx, ty, eye_scale),
        "Highlight": place_on_canvas(hl_img, tx, ty, eye_scale),
        "Lashes": place_on_canvas(lash_img, tx, ty, eye_scale),
        "Closed": place_on_canvas(closed_img, tx, ty, eye_scale),
        "Eyebrow": place_on_canvas(brow_crop, tx, ty + brow_y_shift, eye_scale),
    }


def build_profile_eye(iris_full_canvas: Image.Image, side: str) -> Image.Image:
    """Clean, petite anime side-profile eye recessed naturally behind the brow/nose bridge
    (matched directly to ref00_side_head_exact.png!), using the ORIGINAL iris artwork."""
    ss = 4
    w, h = 96, 96
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))

    arr = np.array(iris_full_canvas)
    ys, xs = np.where(arr[:, :, 3] > 100)
    iris_patch = iris_full_canvas.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    iw = int(round(iris_patch.width * 0.44 * ss))
    ih = int(round(iris_patch.height * 0.88 * ss))
    iris_side = iris_patch.resize((iw, ih), Image.Resampling.LANCZOS)

    dir_x = -1 if side == "left" else 1
    scx, scy = 48 * ss, 48 * ss

    # Clean almond side-profile eye opening matching ref00_side_head_exact.png
    scl_pts = [
        (scx + dir_x * 11 * ss, scy - 9.5 * ss),
        (scx + dir_x * 4 * ss, scy - 12 * ss),
        (scx - dir_x * 9 * ss, scy - 5.5 * ss),
        (scx - dir_x * 9.5 * ss, scy + 5.0 * ss),
        (scx + dir_x * 4.5 * ss, scy + 11.0 * ss),
        (scx + dir_x * 11.0 * ss, scy + 5.5 * ss),
    ]
    scl_mask = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(scl_mask).polygon(eval_catmull_rom(scl_pts, closed=True, samples_per_seg=10), fill=255)

    scl_layer = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    scl_layer.paste(Image.new("RGBA", (w * ss, h * ss), (252, 249, 247, 255)), (0, 0), scl_mask)
    lid_sh = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    ImageDraw.Draw(lid_sh).rectangle([0, 0, w * ss, int(scy - 3.5 * ss)], fill=(208, 208, 228, 175))
    lid_sh = lid_sh.filter(ImageFilter.GaussianBlur(radius=2.6 * ss))
    la = np.array(lid_sh)
    la[:, :, 3] = (la[:, :, 3].astype(np.float32) * (np.array(scl_mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    scl_layer.alpha_composite(Image.fromarray(la, "RGBA"))

    iris_layer = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    iris_layer.alpha_composite(iris_side, dest=(int(scx + dir_x * 4.2 * ss - iw // 2), int(scy - ih // 2 + 0.8 * ss)))
    ImageDraw.Draw(iris_layer).ellipse(
        [scx + dir_x * 5.2 * ss - 2.3 * ss, scy - 6.8 * ss, scx + dir_x * 5.2 * ss + 2.3 * ss, scy - 2.0 * ss],
        fill=(255, 255, 255, 255),
    )
    ia = np.array(iris_layer)
    ia[:, :, 3] = (ia[:, :, 3].astype(np.float32) * (np.array(scl_mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    scl_layer.alpha_composite(Image.fromarray(ia, "RGBA"))

    ld = ImageDraw.Draw(scl_layer)
    lash_pts = eval_catmull_rom([
        (scx + dir_x * 11.5 * ss, scy - 7.5 * ss),
        (scx + dir_x * 5.0 * ss, scy - 12.2 * ss),
        (scx - dir_x * 3.0 * ss, scy - 8.5 * ss),
        (scx - dir_x * 10.5 * ss, scy - 0.5 * ss),
    ], closed=False, samples_per_seg=12)
    ld.line(lash_pts, fill=(14, 14, 24, 255), width=int(round(2.6 * ss)), joint="curve")
    ld.line([(scx + dir_x * 9.5 * ss, scy - 10.0 * ss), (scx + dir_x * 14.5 * ss, scy - 12.5 * ss)], fill=(14, 14, 24, 255), width=int(round(1.6 * ss)))
    ld.line([(scx + dir_x * 8.5 * ss, scy + 9.5 * ss), (scx + dir_x * 2.0 * ss, scy + 10.8 * ss)], fill=(42, 30, 34, 210), width=int(round(1.0 * ss)))
    ld.line([(scx + dir_x * 8.5 * ss, scy - 15.5 * ss), (scx + dir_x * 0.5 * ss, scy - 14.0 * ss)], fill=(176, 132, 114, 195), width=int(round(0.95 * ss)))
    ld.line([(scx + dir_x * 11.5 * ss, scy - 21.5 * ss), (scx + dir_x * 2.5 * ss, scy - 23.0 * ss), (scx - dir_x * 6.5 * ss, scy - 20.5 * ss)], fill=(22, 26, 56, 255), width=int(round(1.65 * ss)), joint="curve")

    patch = scl_layer.resize((w, h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    # Properly recessed behind profile forehead/nose bridge (x=394 left / x=441 right, y=214)!
    anchor_x = 394 if side == "left" else int(round(2 * HEAD_CX - 394))
    canvas.alpha_composite(patch, dest=(anchor_x - w // 2, 214 - h // 2))
    return canvas


# ---------------------------------------------------------------------------
# BOTH EARS: Original HHD Front/3Q Ears WITH Hidden Inner Skin Flaps
# + Crisp 4x Sculpted Anime Side-Profile Ears (seamless cheek blend!)
# ---------------------------------------------------------------------------

def build_both_ears(src_hhd: Image.Image) -> Dict[str, Image.Image]:
    bald_crop = src_hhd.crop((60, 60, 450, 540))
    bald_rgba = flood_bg_alpha_clean(bald_crop, white_thresh=234, sat_thresh=22, feather_px=0.5)
    bw, bh = bald_rgba.size
    ba = np.array(bald_rgba)

    # Extract original sculpted ears from head_hair_decomposition.jpg
    # Remove the hard dark cheek contour along face edge & attach smooth hidden inner skin flap!
    def extract_ear_with_flap(side: str) -> Image.Image:
        # Left ear (viewer LEFT): original ear sits x=40..84, y=200..305 in bald_crop
        # Right ear (viewer RIGHT): original ear sits x=304..350, y=200..305 in bald_crop
        m = np.zeros((bh, bw), dtype=np.float32)
        if side == "left":
            poly = [(34, 200), (88, 206), (96, 250), (96, 296), (34, 310)]
        else:
            poly = [(bw - 34, 200), (bw - 88, 206), (bw - 96, 250), (bw - 96, 296), (bw - 34, 310)]
        mi = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mi).polygon(poly, fill=255)
        m = np.array(mi.filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32) / 255.0
        ear_arr = ba.copy()
        ear_arr[:, :, 3] = (ear_arr[:, :, 3].astype(np.float32) * m).astype(np.uint8)
        ear_orig = Image.fromarray(ear_arr, "RGBA")

        # Add generous hidden solid skin flap extending inward behind Head_Face_Base
        flap = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        fd = ImageDraw.Draw(flap)
        if side == "left":
            fd.ellipse([66, 212, 134, 298], fill=SKIN_BASE)
        else:
            fd.ellipse([bw - 134, 212, bw - 66, 298], fill=SKIN_BASE)
        flap.alpha_composite(ear_orig)

        # Seated cleanly at R2 ear contour (outer tip x=359 / 476, y=212..247) with hidden inner skin flap!
        sc = 0.402
        if side == "left":
            tx = 371.5 - 80.0 * sc
        else:
            tx = 463.5 - (bw - 80.0) * sc
        ty = 230.0 - 252.0 * sc
        return place_on_canvas(flap, tx, ty, sc)

    # Crisp 4x supersampled anime side-profile ear (matches hhd_ears_zoom.png line/shade style!)
    # Seamless anterior skin blending edge (ZERO hard vertical cut line on the cheek!)
    def draw_profile_ear(side: str) -> Image.Image:
        # side="left" means head FACING LEFT (yaw=-90): near ear sits on viewer's RIGHT side of head (x=433..462)
        ss = 4
        ew, eh = 56, 68
        im = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)

        # Ear shape facing RIGHT (helix curves right, lobe at bottom, open anterior edge on left blends into cheek skin)
        ear_fill_pts = eval_catmull_rom([
            (10 * ss, 18 * ss),
            (22 * ss, 11 * ss),
            (36 * ss, 12 * ss),
            (42 * ss, 24 * ss),
            (39 * ss, 40 * ss),
            (32 * ss, 53 * ss),
            (20 * ss, 55 * ss),
            (11 * ss, 48 * ss),
            (8 * ss, 32 * ss),
        ], closed=True, samples_per_seg=12)
        d.polygon(ear_fill_pts, fill=SKIN_BASE)

        # Soft warm concha cavity shadow (matching hhd_ears_zoom.png!)
        concha_pts = eval_catmull_rom([
            (19 * ss, 20 * ss),
            (30 * ss, 18 * ss),
            (35 * ss, 26 * ss),
            (32 * ss, 39 * ss),
            (25 * ss, 47 * ss),
            (17 * ss, 43 * ss),
            (18 * ss, 30 * ss),
        ], closed=True, samples_per_seg=10)
        d.polygon(concha_pts, fill=SKIN_CONCHA)

        # Deeper inner acoustic shadow pocket
        inner_pts = eval_catmull_rom([
            (21 * ss, 28 * ss),
            (28 * ss, 27 * ss),
            (30 * ss, 35 * ss),
            (25 * ss, 42 * ss),
            (19 * ss, 39 * ss),
        ], closed=True, samples_per_seg=8)
        d.polygon(inner_pts, fill=SKIN_DEEP)

        # Soft antihelix highlight ridge
        ridge = eval_catmull_rom([
            (22 * ss, 22 * ss),
            (29 * ss, 22 * ss),
            (31 * ss, 31 * ss),
            (28 * ss, 41 * ss),
        ], closed=False, samples_per_seg=8)
        d.line(ridge, fill=(252, 220, 198, 220), width=int(round(3.0 * ss)), joint="curve")

        # Subtle inner anatomical ink lines (matching hhd_ears_zoom.png!)
        d.line(eval_catmull_rom([
            (22 * ss, 19 * ss), (32 * ss, 19 * ss), (35 * ss, 26 * ss),
            (33 * ss, 34 * ss),
        ], closed=False, samples_per_seg=8), fill=(112, 68, 52, 215), width=int(round(1.15 * ss)), joint="curve")
        d.line(eval_catmull_rom([
            (21 * ss, 31 * ss), (26 * ss, 28 * ss), (29 * ss, 33 * ss), (25 * ss, 43 * ss),
        ], closed=False, samples_per_seg=8), fill=(112, 68, 52, 205), width=int(round(1.05 * ss)), joint="curve")
        # Cute tragus tick
        d.line(eval_catmull_rom([
            (15 * ss, 31 * ss), (18 * ss, 36 * ss), (16 * ss, 41 * ss),
        ], closed=False, samples_per_seg=6), fill=(120, 74, 58, 195), width=int(round(1.0 * ss)), joint="curve")
        # Tiny upper crus tick
        d.line([(24 * ss, 22 * ss), (26 * ss, 26 * ss)], fill=(120, 74, 58, 175), width=int(round(0.95 * ss)))

        # Crisp outer anime contour ONLY along top -> helix -> rear -> lobe (NOT anterior cheek edge!)
        rim_ctrl = [
            (16 * ss, 14 * ss), (25 * ss, 11 * ss), (36 * ss, 12 * ss),
            (42 * ss, 24 * ss), (39 * ss, 40 * ss), (32 * ss, 53 * ss),
            (20 * ss, 55 * ss), (15 * ss, 51 * ss),
        ]
        d.line(eval_catmull_rom(rim_ctrl, closed=False, samples_per_seg=12), fill=FACE_OUTLINE, width=int(round(1.6 * ss)), joint="curve")

        # Feather ONLY the anterior cheek-side alpha (x < 16) so it melts invisibly into skin!
        patch = im.resize((ew, eh), Image.Resampling.LANCZOS)
        pa = np.array(patch, dtype=np.float32)
        for x in range(15):
            pa[:, x, 3] *= max(0.0, (x - 4.0) / 11.0)
        patch = Image.fromarray(np.clip(pa, 0, 255).astype(np.uint8), "RGBA")
        # Delicate Ref 00 side-view scale (~0.84x) so ear tucks gracefully inside bob hair
        nw, nh = int(round(ew * 0.84)), int(round(eh * 0.84))
        patch = patch.resize((nw, nh), Image.Resampling.LANCZOS)

        if side == "right":
            patch = patch.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

        canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        # Position tucked anatomically behind jaw corner & under upper-ear hair overhang
        if side == "left":
            # Facing LEFT: anterior blends softly behind cheek, outer helix ~456, vertical center y~229
            canvas.alpha_composite(patch, dest=(419, 200))
        else:
            canvas.alpha_composite(patch, dest=(int(round(2 * HEAD_CX - 419 - nw)), 200))
        return canvas

    return {
        "Head_Ear_Left": extract_ear_with_flap("left"),
        "Head_Ear_Right": extract_ear_with_flap("right"),
        "Head_Ear_Profile_Near_Left": draw_profile_ear("left"),
        "Head_Ear_Profile_Near_Right": draw_profile_ear("right"),
    }


# ---------------------------------------------------------------------------
# Anime Side-Profile Hair Keyforms (MATCHED TO ref00_side_head_exact.png!)
# Built at 4x supersampling using exact sampled approved hair palette!
# Leaves the sculpted near-side ear naturally visible & frames the cheek gracefully!
# ---------------------------------------------------------------------------

def draw_hair_strand(
    draw: ImageDraw.ImageDraw,
    pts_left: List[Tuple[float, float]],
    pts_right: List[Tuple[float, float]],
    fill: Tuple[int, int, int, int],
    ink: Tuple[int, int, int, int],
    ss: int,
    lw: float = 1.45,
) -> None:
    """Draw a closed tapered anime hair lock with clean ink edges."""
    left_s = eval_catmull_rom([(x * ss, y * ss) for (x, y) in pts_left], closed=False, samples_per_seg=10)
    right_s = eval_catmull_rom([(x * ss, y * ss) for (x, y) in pts_right], closed=False, samples_per_seg=10)
    poly = left_s + list(reversed(right_s))
    draw.polygon(poly, fill=fill)
    draw.line(left_s, fill=ink, width=max(1, int(round(lw * ss))), joint="curve")
    draw.line(right_s, fill=ink, width=max(1, int(round(lw * ss))), joint="curve")


def draw_feathery_bob_mass(
    outline_pts: List[Tuple[float, float]],
    pal: Dict[str, Tuple[int, int, int, int]],
    highlight_arcs: List[Tuple[List[Tuple[float, float]], float]],
    inner_lines: List[List[Tuple[float, float]]],
    ss: int = 4,
    smooth: bool = True,
) -> Image.Image:
    W, H = CANVAS_W * ss, CANVAS_H * ss
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    raw_poly = [(x * ss, y * ss) for (x, y) in outline_pts]
    poly = eval_catmull_rom(raw_poly, closed=True, samples_per_seg=10) if smooth else raw_poly
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    im.paste(Image.new("RGBA", (W, H), pal["base"]), (0, 0), mask)

    # Rich cel-shaded mid-crown cobalt tone + deep lower nape shadow clipped inside mask
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.ellipse([360 * ss, 110 * ss, 515 * ss, 198 * ss], fill=pal["mid"])
    sd.ellipse([375 * ss, 208 * ss, 520 * ss, 290 * ss], fill=pal["shadow"])
    shade = shade.filter(ImageFilter.GaussianBlur(radius=4.5 * ss))
    sa = np.array(shade)
    sa[:, :, 3] = (sa[:, :, 3].astype(np.float32) * (np.array(mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    im.alpha_composite(Image.fromarray(sa, "RGBA"))

    # Crisp anime cobalt highlight streaks (clipped inside hair!)
    hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    for arc_pts, width_px in highlight_arcs:
        sp = eval_catmull_rom([(x * ss, y * ss) for (x, y) in arc_pts], closed=False, samples_per_seg=10)
        hd.line(sp, fill=pal["highlight"], width=int(round(width_px * ss)), joint="curve")
        # Bright specular core dash on widest crown highlights
        if width_px >= 4.0 and len(sp) > 12:
            mid_s = sp[len(sp) // 4: len(sp) * 3 // 4]
            hd.line(mid_s, fill=pal["spec"], width=max(1, int(round(width_px * 0.42 * ss))), joint="curve")
    ha = np.array(hl)
    ha[:, :, 3] = (ha[:, :, 3].astype(np.float32) * (np.array(mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    im.alpha_composite(Image.fromarray(ha, "RGBA"))

    # Internal anime strand crease ink lines
    for lp in inner_lines:
        sp = eval_catmull_rom([(x * ss, y * ss) for (x, y) in lp], closed=False, samples_per_seg=8)
        d.line(sp, fill=pal["ink"], width=max(1, int(round(1.15 * ss))), joint="curve")

    # Crisp outer contour line
    d.line(poly + [poly[0]], fill=pal["ink"], width=max(2, int(round(1.50 * ss))), joint="curve")
    return im


def build_profile_hair_and_keyforms(pal: Dict[str, Tuple[int, int, int, int]]) -> Dict[str, Image.Image]:
    ss = 4
    W, H = CANVAS_W * ss, CANVAS_H * ss

    # 1. Left Profile (-90°, facing viewer's LEFT) — smooth rounded bob matched to work/ref00_side.png!
    # Full rounded occiput crown & soft curved nape drape (NO spiky rear wings, NO flat bottom cut!)
    back_outline = [
        (376, 152), (389, 129), (412, 114), (441, 111), (469, 118),
        (492, 136), (506, 162), (512, 192), (508, 222), (496, 245),
        (478, 260), (452, 266), (429, 264), (406, 254), (390, 214),
    ]
    back_highlights = [
        ([(408, 127), (438, 122), (466, 131)], 5.6),
        ([(425, 144), (454, 141), (480, 154)], 4.8),
        ([(476, 166), (494, 186), (497, 212)], 4.0),
        ([(462, 178), (476, 200), (478, 228)], 3.2),
        ([(448, 216), (455, 236), (452, 254)], 2.6),
    ]
    back_lines = [
        [(430, 119), (458, 134), (481, 165), (488, 206)],
        [(450, 138), (472, 170), (476, 212), (470, 248)],
        [(466, 172), (479, 202), (475, 238)],
        [(484, 158), (499, 190), (495, 228)],
        [(442, 196), (450, 226), (444, 256)],
    ]
    prof_l_back_hi = draw_feathery_bob_mass(back_outline, pal, back_highlights, back_lines, ss=ss, smooth=True)
    db = ImageDraw.Draw(prof_l_back_hi)

    # Soft, short rounded bob flicks matching work/ref00_side.png (NO exaggerated rear spikes!)
    # Upper gentle swept flick
    draw_hair_strand(
        db,
        [(496, 164), (508, 182), (514, 196)],
        [(489, 176), (500, 192), (514, 196)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.35,
    )
    # Mid rounded contour flick hugging the bob curve
    draw_hair_strand(
        db,
        [(503, 194), (510, 211), (511, 225)],
        [(493, 206), (499, 220), (511, 225)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.30,
    )
    # Soft lower-back inward curl 1
    draw_hair_strand(
        db,
        [(497, 216), (498, 236), (490, 253)],
        [(484, 226), (484, 244), (490, 253)],
        fill=pal["shadow"], ink=pal["ink"], ss=ss, lw=1.30,
    )
    # Layered nape curve lock 2 (tapers softly toward neck)
    draw_hair_strand(
        db,
        [(484, 230), (479, 250), (468, 266)],
        [(470, 238), (464, 254), (468, 266)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.30,
    )
    # Inner nape drape lock 3 (softly hugs upper nape down toward collar, zero gap!)
    draw_hair_strand(
        db,
        [(469, 240), (461, 259), (451, 274)],
        [(453, 242), (447, 259), (451, 274)],
        fill=pal["shadow"], ink=pal["ink"], ss=ss, lw=1.28,
    )
    # Subtle rear-nape strand tucking cleanly beside ear lobe & neck back
    draw_hair_strand(
        db,
        [(451, 244), (444, 260), (437, 274)],
        [(437, 244), (432, 258), (437, 274)],
        fill=pal["shadow"], ink=pal["ink"], ss=ss, lw=1.22,
    )
    # Subtle far-side inner wisp peeking behind jaw curve (matched to Ref 00!)
    draw_hair_strand(
        db,
        [(425, 252), (419, 265), (414, 276)],
        [(415, 250), (411, 262), (414, 276)],
        fill=pal["shadow"], ink=pal["ink"], ss=ss, lw=1.18,
    )
    # Cobalt highlight strokes tucked along upper/mid curved rear locks
    db.line(eval_catmull_rom([(493 * ss, 174 * ss), (503 * ss, 187 * ss), (509 * ss, 195 * ss)], closed=False, samples_per_seg=8),
            fill=pal["highlight"], width=int(round(2.3 * ss)), joint="curve")
    db.line(eval_catmull_rom([(495 * ss, 206 * ss), (502 * ss, 217 * ss), (505 * ss, 224 * ss)], closed=False, samples_per_seg=8),
            fill=pal["highlight"], width=int(round(1.9 * ss)), joint="curve")

    # FRONT CROWN + SMOOTH BANGS + EAR-INTEGRATING SIDE-LOCKS!
    crown_outline = [
        (485, 146), (467, 122), (442, 113), (414, 114), (390, 125),
        (371, 144), (361, 169), (363, 188), (376, 184), (396, 184),
        (414, 192), (430, 196), (448, 193), (466, 196), (481, 208),
        (488, 188), (489, 164),
    ]
    bangs_highlights = [
        ([(384, 136), (406, 124), (436, 123)], 5.4),
        ([(372, 160), (382, 146), (397, 137)], 4.0),
        ([(400, 152), (420, 143), (446, 145)], 4.4),
        ([(450, 148), (470, 162), (478, 186)], 3.2),
    ]
    bangs_lines = [
        [(412, 118), (392, 142), (378, 172)],
        [(422, 122), (412, 154), (408, 184)],
        [(434, 126), (428, 162), (428, 192)],
        [(448, 128), (447, 160), (452, 188)],
        [(464, 136), (470, 164), (473, 192)],
        [(394, 130), (374, 156), (366, 182)],
    ]
    front_hi = draw_feathery_bob_mass(crown_outline, pal, bangs_highlights, bangs_lines, ss=ss, smooth=True)
    df = ImageDraw.Draw(front_hi)

    # Wispy curved front bangs draping softly over forehead & brow
    bang_locks = [
        ([(368, 164), (360, 184), (361, 206)], [(377, 168), (368, 188), (361, 206)], pal["base"]),
        ([(376, 168), (370, 190), (369, 212)], [(384, 172), (377, 192), (369, 212)], pal["base"]),
        ([(384, 170), (380, 189), (378, 206)], [(391, 172), (387, 189), (378, 206)], pal["base"]),
        ([(392, 172), (390, 186), (389, 200)], [(399, 174), (396, 186), (389, 200)], pal["base"]),
        ([(399, 174), (400, 188), (399, 199)], [(407, 176), (406, 188), (399, 199)], pal["base"]),
    ]
    for lp, rp, col in bang_locks:
        draw_hair_strand(df, lp, rp, fill=col, ink=pal["ink"], ss=ss, lw=1.35)

    # Curved cheek-framing front side-lock (flows cleanly in front of ear toward jaw!)
    draw_hair_strand(
        df,
        [(407, 178), (414, 212), (412, 240), (404, 256)],
        [(421, 180), (425, 212), (420, 239), (404, 256)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.35,
    )
    # Primary sculpted side-burn lock framing anterior edge of ear gracefully down toward jaw corner!
    draw_hair_strand(
        df,
        [(420, 180), (425, 216), (425, 248), (418, 273)],
        [(434, 182), (434, 216), (431, 246), (418, 273)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.40,
    )
    # Soft cobalt shine stroke on primary side-lock
    df.line(eval_catmull_rom([(424 * ss, 190 * ss), (429 * ss, 214 * ss), (427 * ss, 236 * ss)], closed=False, samples_per_seg=8),
            fill=pal["highlight"], width=int(round(2.4 * ss)), joint="curve")

    # Delicate upper-ear overhang lock tucking the top-front helix naturally into the hair!
    draw_hair_strand(
        df,
        [(426, 188), (441, 196), (455, 206)],
        [(438, 185), (452, 193), (455, 206)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.20,
    )
    # Curved rear hair lock framing back of ear cleanly (zero bald skin gap behind helix!)
    draw_hair_strand(
        df,
        [(451, 190), (464, 206), (468, 229), (458, 254)],
        [(472, 192), (482, 212), (480, 238), (458, 254)],
        fill=pal["base"], ink=pal["ink"], ss=ss, lw=1.30,
    )
    # Subtle soft outer curl behind lower rear helix
    draw_hair_strand(
        df,
        [(460, 220), (463, 240), (454, 263)],
        [(474, 212), (477, 236), (454, 263)],
        fill=pal["shadow"], ink=pal["ink"], ss=ss, lw=1.25,
    )

    prof_l_back = prof_l_back_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)
    prof_l_front = front_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)

    # Exact mirror around HEAD_CX=417.5 -> Right Profile (+90°, facing viewer's RIGHT!)
    def mirror_canvas(im: Image.Image) -> Image.Image:
        flipped = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        out = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        out.alpha_composite(flipped, dest=(3, 0))
        return out

    prof_r_back = mirror_canvas(prof_l_back)
    prof_r_front = mirror_canvas(prof_l_front)

    # 2. TIGHT Hidden Inner Hair Cap (extends gently to y=118 inside crown so Pitch Down has zero skin gap!)
    cap_hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cap_hi)
    cap_pts = eval_catmull_rom([
        (417.5, 118.0), (456.0, 128.0), (475.0, 158.0), (476.0, 198.0),
        (468.0, 234.0), (450.0, 256.0), (417.5, 260.0), (385.0, 256.0),
        (367.0, 234.0), (359.0, 198.0), (360.0, 158.0), (379.0, 128.0),
    ], closed=True, samples_per_seg=12)
    cd.polygon([(x * ss, y * ss) for (x, y) in cap_pts], fill=pal["shadow"])
    hair_inner_cap = cap_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)

    # 3. Pitch-Up Underside Chin/Jaw Shadow Plate (softly reveals underside chin depth!)
    up_chin_hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ud = ImageDraw.Draw(up_chin_hi)
    ud.ellipse([386 * ss, 260 * ss, 449 * ss, 286 * ss], fill=SKIN_UNDER_CHIN)
    up_chin_hi = up_chin_hi.filter(ImageFilter.GaussianBlur(radius=3.5 * ss))
    up_chin_plate = up_chin_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)

    return {
        "Head_Hair_Inner_Cap_Hidden": hair_inner_cap,
        "Head_Hair_Profile_Left_Back": prof_l_back,
        "Head_Hair_Profile_Left_Front": prof_l_front,
        "Head_Hair_Profile_Right_Back": prof_r_back,
        "Head_Hair_Profile_Right_Front": prof_r_front,
        "Head_Face_Underside_Shadow": up_chin_plate,
    }


def build_blush_and_nose() -> Tuple[Image.Image, Image.Image]:
    blush = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse([EYE_L_POS[0] - 18, EYE_L_POS[1] + 20, EYE_L_POS[0] + 13, EYE_L_POS[1] + 35], fill=(248, 136, 132, 135))
    bd.ellipse([EYE_R_POS[0] - 13, EYE_R_POS[1] + 20, EYE_R_POS[0] + 18, EYE_R_POS[1] + 35], fill=(248, 136, 132, 135))
    blush = blush.filter(ImageFilter.GaussianBlur(radius=6.0))

    ss = 4
    nose_hi = Image.new("RGBA", (CANVAS_W * ss, CANVAS_H * ss), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nose_hi)
    nx, ny = NOSE_POS[0] * ss, NOSE_POS[1] * ss
    nd.line([(nx - 0.4 * ss, ny - 2.3 * ss), (nx + 0.5 * ss, ny + 2.2 * ss)], fill=(112, 72, 56, 215), width=int(round(1.15 * ss)))
    nd.ellipse([nx + 0.4 * ss, ny + 0.3 * ss, nx + 2.0 * ss, ny + 2.1 * ss], fill=(228, 174, 150, 145))
    nose = nose_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)
    return blush, nose


def bbox_of_alpha(im: Image.Image, thresh: int = 8) -> Tuple[int, int, int, int]:
    a = np.array(im.convert("RGBA"))[:, :, 3]
    ys, xs = np.where(a > thresh)
    if len(xs) == 0:
        return (0, 0, 0, 0)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def main() -> None:
    print("[ROUND 3] Recording SHA-256 hashes of all protected artwork layers...")
    protected_hashes: Dict[str, str] = {}
    for fname in sorted(os.listdir(LAYERS_DIR)):
        if fname.endswith(".png") and fname.startswith(PROTECTED_PREFIXES):
            protected_hashes[fname] = sha256_file(os.path.join(LAYERS_DIR, fname))

    src_hhd = Image.open("deliverables/01_master_artwork/head_hair_decomposition.jpg").convert("RGB")
    pal = sample_hair_palette()

    with open("deliverables/layer_manifest.json", "r", encoding="utf-8") as f:
        old_manifest = json.load(f)
    layers_store: Dict[str, Image.Image] = {}
    for entry in old_manifest["layers"]:
        nm = entry["name"]
        layers_store[nm] = Image.open(os.path.join(LAYERS_DIR, f"{nm}.png")).convert("RGBA")

    # 1. Reconstruct wider, softer Ref 00 face base & keyforms
    print("[ROUND 3] Rendering 4x supersampled Ref 00 face base & 2.5D keyforms...")
    face_front = render_face_contour(FACE_CONTOUR_FRONT, 3, 15, under_chin_alpha=0, bang_shadow_y=192.0, is_profile=0)
    face_3q_l = render_face_contour(FACE_CONTOUR_3Q_LEFT, 3, 15, under_chin_alpha=0, bang_shadow_y=192.0, is_profile=0)
    face_3q_r = render_face_contour(FACE_CONTOUR_3Q_RIGHT, 3, 15, under_chin_alpha=0, bang_shadow_y=192.0, is_profile=0)
    face_prof_l = render_face_contour(FACE_CONTOUR_PROFILE_LEFT, 5, 17, under_chin_alpha=52, bang_shadow_y=192.0, is_profile=-1)
    face_prof_r = render_face_contour(FACE_CONTOUR_PROFILE_RIGHT, 2, 14, under_chin_alpha=52, bang_shadow_y=192.0, is_profile=1)
    face_pitch_up = render_face_contour(FACE_CONTOUR_PITCH_UP, 3, 15, under_chin_alpha=76, bang_shadow_y=186.0, is_profile=0)
    face_pitch_dn = render_face_contour(FACE_CONTOUR_PITCH_DOWN, 3, 15, under_chin_alpha=0, bang_shadow_y=198.0, is_profile=0)

    layers_store["Head_Face_Base"] = face_front
    face_front.save(os.path.join(LAYERS_DIR, "Head_Face_Base.png"))

    keyform_files: Dict[str, Image.Image] = {
        "Head_Face_Key_3Q_Left": face_3q_l,
        "Head_Face_Key_3Q_Right": face_3q_r,
        "Head_Face_Key_Profile_Left": face_prof_l,
        "Head_Face_Key_Profile_Right": face_prof_r,
        "Head_Face_Key_Pitch_Up": face_pitch_up,
        "Head_Face_Key_Pitch_Down": face_pitch_dn,
    }

    # 2. Zero-leak eye separation at exact restored R2 coordinates & scale (65px, 0.358, brow+3.0)
    print("[ROUND 4] Re-separating zero-leak amber/blue eyes at restored R2 spacing (65px, scale=0.358)...")
    eye_l_parts = decompose_zero_leak_eye(src_hhd, (590, 730, 742, 895), 677.5, 836.0, "amber", EYE_L_POS, EYE_SCALE, brow_y_shift=3.0)
    eye_r_parts = decompose_zero_leak_eye(src_hhd, (788, 730, 940, 895), 857.5, 836.0, "blue", EYE_R_POS, EYE_SCALE, brow_y_shift=3.0)
    for k, im in eye_l_parts.items():
        nm = "Head_Eyebrow_Left" if k == "Eyebrow" else f"Head_Eye_Left_{k}"
        layers_store[nm] = im
        im.save(os.path.join(LAYERS_DIR, f"{nm}.png"))
    for k, im in eye_r_parts.items():
        nm = "Head_Eyebrow_Right" if k == "Eyebrow" else f"Head_Eye_Right_{k}"
        layers_store[nm] = im
        im.save(os.path.join(LAYERS_DIR, f"{nm}.png"))

    # 3. Clean recessed profile eyes (Left=BLUE, Right=AMBER)
    keyform_files["Head_Eye_Profile_Left_Blue"] = build_profile_eye(eye_r_parts["Iris"], "left")
    keyform_files["Head_Eye_Profile_Right_Amber"] = build_profile_eye(eye_l_parts["Iris"], "right")

    # 4. Both ears with hidden inner flaps + sculpted side-profile ears
    print("[ROUND 3] Building BOTH anatomical ears with hidden flaps & sculpted profile ears...")
    ears = build_both_ears(src_hhd)
    for nm in ("Head_Ear_Left", "Head_Ear_Right"):
        layers_store[nm] = ears[nm]
        ears[nm].save(os.path.join(LAYERS_DIR, f"{nm}.png"))
    # Keep legacy filenames updated too for clean backward compatibility
    keyform_files["Head_Ear_Hidden_Profile_Left"] = ears["Head_Ear_Profile_Near_Left"]
    keyform_files["Head_Ear_Hidden_Profile_Right"] = ears["Head_Ear_Profile_Near_Right"]

    # 5. Profile Hair Keyforms + Tight Inner Cap + Pitch Underside Shadow
    print("[ROUND 3] Building Ref 00-matched profile hair keyforms & tight inner cap...")
    hair_kf = build_profile_hair_and_keyforms(pal)
    keyform_files.update(hair_kf)

    # 6. Soft blush & nose
    blush, nose = build_blush_and_nose()
    layers_store["Head_Face_Blush"] = blush
    layers_store["Head_Nose"] = nose
    blush.save(os.path.join(LAYERS_DIR, "Head_Face_Blush.png"))
    nose.save(os.path.join(LAYERS_DIR, "Head_Nose.png"))

    for knm, kim in keyform_files.items():
        kim.save(os.path.join(KEYFORMS_DIR, f"{knm}.png"))
    print(f"[ROUND 3] Saved {len(keyform_files)} keyform PNGs -> {KEYFORMS_DIR}")

    # 7. Verify ALL protected PNGs remained byte-for-byte identical!
    for fname, old_hash in protected_hashes.items():
        new_hash = sha256_file(os.path.join(LAYERS_DIR, fname))
        assert new_hash == old_hash, f"PROTECTED FILE MODIFIED: {fname}"
    print(f"[VERIFY] All {len(protected_hashes)} protected PNG layers are BYTE-FOR-BYTE UNCHANGED!")

    # 8. Rebuild Cubism-ready Master PSD (BAG GROUPS HIDDEN BY DEFAULT!)
    psd = PSDBuilder(CANVAS_W, CANVAS_H)

    psd.begin_group("Hair_Back", visible=True)
    for nm in ("Head_Hair_Back_Main", "Head_Hair_Back_Left", "Head_Hair_Back_Right", "Head_Hair_Back_Inner_Shadow"):
        psd.add_layer(nm, layers_store[nm])
    psd.add_layer("Head_Hair_Inner_Cap_Hidden", keyform_files["Head_Hair_Inner_Cap_Hidden"], visible=False)
    psd.end_group()

    psd.begin_group("Body_Lower", visible=True)
    for nm in ("Body_Shoe_Right", "Body_Shoe_Left", "Body_Leg_Right_Lower", "Body_Leg_Left_Lower", "Body_Leg_Right_Thigh", "Body_Leg_Left_Thigh"):
        psd.add_layer(nm, layers_store[nm])
    psd.end_group()

    psd.begin_group("Clothing_Shorts", visible=True)
    psd.add_layer("Clothing_Shorts_Main", layers_store["Clothing_Shorts_Main"])
    psd.end_group()

    psd.begin_group("Accessory_Bag_Back_REMOVED", visible=False)
    psd.add_layer("Accessory_Bag_Body", layers_store["Accessory_Bag_Body"], visible=False)
    psd.end_group()

    psd.begin_group("Body_Neck", visible=True)
    psd.add_layer("Body_Neck_Base", layers_store["Body_Neck_Base"])
    psd.end_group()

    psd.begin_group("Body_Arms", visible=True)
    for nm in ("Body_Hand_Right", "Body_Hand_Left", "Clothing_Sleeve_Right", "Clothing_Sleeve_Left"):
        psd.add_layer(nm, layers_store[nm])
    psd.end_group()

    psd.begin_group("Clothing_Hoodie", visible=True)
    psd.add_layer("Clothing_Hoodie_Main", layers_store["Clothing_Hoodie_Main"])
    psd.add_layer("Clothing_Hoodie_Pocket_Detail", layers_store["Clothing_Hoodie_Pocket_Detail"], visible=False)
    psd.add_layer("Clothing_Hoodie_Drawstring", layers_store["Clothing_Hoodie_Drawstring"])
    psd.end_group()

    psd.begin_group("Accessory_Bag_Front_REMOVED", visible=False)
    psd.add_layer("Accessory_Bag_Strap_Front", layers_store["Accessory_Bag_Strap_Front"], visible=False)
    psd.end_group()

    psd.begin_group("Head_Face", visible=True)
    psd.add_layer("Head_Ear_Right", layers_store["Head_Ear_Right"], visible=True)
    psd.add_layer("Head_Ear_Left", layers_store["Head_Ear_Left"], visible=True)
    psd.add_layer("Head_Face_Base", layers_store["Head_Face_Base"], visible=True)
    psd.add_layer("Head_Face_Blush", layers_store["Head_Face_Blush"], visible=False)
    psd.add_layer("Head_Nose", layers_store["Head_Nose"], visible=True)
    psd.end_group()

    psd.begin_group("Head_Eye_Left_Amber", visible=True)
    for nm in ("Head_Eye_Left_Sclera", "Head_Eye_Left_Iris", "Head_Eye_Left_Highlight", "Head_Eye_Left_Lashes"):
        psd.add_layer(nm, layers_store[nm])
    psd.add_layer("Head_Eye_Left_Closed", layers_store["Head_Eye_Left_Closed"], visible=False)
    psd.add_layer("Head_Eyebrow_Left", layers_store["Head_Eyebrow_Left"])
    psd.end_group()

    psd.begin_group("Head_Eye_Right_Blue", visible=True)
    for nm in ("Head_Eye_Right_Sclera", "Head_Eye_Right_Iris", "Head_Eye_Right_Highlight", "Head_Eye_Right_Lashes"):
        psd.add_layer(nm, layers_store[nm])
    psd.add_layer("Head_Eye_Right_Closed", layers_store["Head_Eye_Right_Closed"], visible=False)
    psd.add_layer("Head_Eyebrow_Right", layers_store["Head_Eyebrow_Right"])
    psd.end_group()

    psd.begin_group("Head_Mouth", visible=True)
    psd.add_layer("Head_Mouth_Closed", layers_store["Head_Mouth_Closed"], visible=True)
    psd.add_layer("Head_Mouth_Happy", layers_store["Head_Mouth_Happy"], visible=False)
    psd.add_layer("Head_Mouth_Sad", layers_store["Head_Mouth_Sad"], visible=False)
    for v in ("A", "I", "U", "E", "O"):
        psd.add_layer(f"Head_Mouth_{v}", layers_store[f"Head_Mouth_{v}"], visible=False)
    psd.end_group()

    psd.begin_group("Hair_Front_And_Side", visible=True)
    for nm in ("Head_Hair_Side_Right", "Head_Hair_Side_Left", "Head_Hair_Front_Center", "Head_Hair_Clip_Green", "Head_Hair_Ahoge"):
        psd.add_layer(nm, layers_store[nm])
    psd.end_group()

    psd.begin_group("Head_Keyforms_Ref_Hidden", visible=False)
    for knm, kim in keyform_files.items():
        if knm != "Head_Hair_Inner_Cap_Hidden":
            psd.add_layer(knm, kim, visible=False)
    psd.end_group()

    psd_path = os.path.join(PSD_DIR, "OHTO_AI_MASTER_LIVE2D.psd")
    psd.save(psd_path)
    validation = validate_psd(psd_path)
    print(f"[PSD] Validated {psd_path}: valid={validation['valid']} layers={validation['layer_count']} bytes={validation['file_bytes']}")

    # 9. Updated BAGLESS previews
    def composite_names(names: List[str], bg=(248, 250, 253, 255)) -> Image.Image:
        out = Image.new("RGBA", (CANVAS_W, CANVAS_H), bg)
        for nm in names:
            out.alpha_composite(layers_store[nm])
        return out

    base_order = [
        "Head_Hair_Back_Main", "Head_Hair_Back_Inner_Shadow",
        "Body_Shoe_Right", "Body_Shoe_Left",
        "Body_Leg_Right_Lower", "Body_Leg_Left_Lower",
        "Body_Leg_Right_Thigh", "Body_Leg_Left_Thigh",
        "Clothing_Shorts_Main", "Body_Neck_Base",
        "Body_Hand_Right", "Body_Hand_Left",
        "Clothing_Sleeve_Right", "Clothing_Sleeve_Left",
        "Clothing_Hoodie_Main", "Clothing_Hoodie_Drawstring",
        "Head_Ear_Right", "Head_Ear_Left",
        "Head_Face_Base", "Head_Nose",
        "Head_Eye_Left_Sclera", "Head_Eye_Left_Iris", "Head_Eye_Left_Highlight", "Head_Eye_Left_Lashes", "Head_Eyebrow_Left",
        "Head_Eye_Right_Sclera", "Head_Eye_Right_Iris", "Head_Eye_Right_Highlight", "Head_Eye_Right_Lashes", "Head_Eyebrow_Right",
        "Head_Mouth_Closed",
        "Head_Hair_Side_Right", "Head_Hair_Side_Left", "Head_Hair_Front_Center", "Head_Hair_Clip_Green", "Head_Hair_Ahoge",
    ]
    prev_clean = composite_names(base_order)
    prev_clean.save(os.path.join(PREVIEW_DIR, "preview_fullbody_bag_OFF.png"))
    prev_clean.save(os.path.join(PREVIEW_DIR, "preview_fullbody_FINAL.png"))
    prev_clean.crop((240, 40, 595, 395)).resize((710, 710), Image.Resampling.LANCZOS).save(
        os.path.join(PREVIEW_DIR, "preview_head_closeup.png")
    )

    # 10. Keyforms & Ears QA Inspection Sheet
    def make_checker(w, h, s=14):
        im = Image.new("RGBA", (w, h), (236, 240, 246, 255))
        dr = ImageDraw.Draw(im)
        for y in range(0, h, s):
            for x in range(0, w, s):
                if ((x // s) + (y // s)) % 2 == 0:
                    dr.rectangle([x, y, x + s - 1, y + s - 1], fill=(214, 220, 232, 255))
        return im

    def composite_profile_check(side: str) -> Image.Image:
        out = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        if side == "left":
            out.alpha_composite(keyform_files["Head_Hair_Profile_Left_Back"])
            out.alpha_composite(layers_store["Body_Neck_Base"])
            out.alpha_composite(face_prof_l)
            out.alpha_composite(keyform_files["Head_Ear_Hidden_Profile_Left"])
            out.alpha_composite(keyform_files["Head_Eye_Profile_Left_Blue"])
            out.alpha_composite(keyform_files["Head_Hair_Profile_Left_Front"])
        else:
            out.alpha_composite(keyform_files["Head_Hair_Profile_Right_Back"])
            out.alpha_composite(layers_store["Body_Neck_Base"])
            out.alpha_composite(face_prof_r)
            out.alpha_composite(keyform_files["Head_Ear_Hidden_Profile_Right"])
            out.alpha_composite(keyform_files["Head_Eye_Profile_Right_Amber"])
            out.alpha_composite(keyform_files["Head_Hair_Profile_Right_Front"])
        return out

    kf_panels = [
        ("Ear L w/ Hidden Flap", layers_store["Head_Ear_Left"], (335, 195, 405, 265)),
        ("Ear R w/ Hidden Flap", layers_store["Head_Ear_Right"], (430, 195, 500, 265)),
        ("Profile Ear Near L", keyform_files["Head_Ear_Hidden_Profile_Left"], (415, 195, 485, 265)),
        ("Eye L Lashes (ZERO LEAK)", layers_store["Head_Eye_Left_Lashes"], (356, 184, 412, 232)),
        ("Eye R Lashes (ZERO LEAK)", layers_store["Head_Eye_Right_Lashes"], (422, 184, 478, 232)),
        ("Face Front (V3.1 Restored)", face_front, (320, 115, 515, 305)),
        ("Face 3/4 Left", face_3q_l, (320, 115, 515, 305)),
        ("Face Pitch Up (Underside)", face_pitch_up, (320, 115, 515, 305)),
        ("Profile L Assembled", composite_profile_check("left"), (310, 105, 535, 305)),
        ("Profile R Assembled", composite_profile_check("right"), (300, 105, 525, 305)),
    ]
    sheet = Image.new("RGBA", (5 * 304 + 24, 2 * 336 + 60), (20, 24, 38, 255))
    sd = ImageDraw.Draw(sheet)
    sd.text((18, 14), "OHTO AI - V3.1 EARS, ZERO-LEAK EYES, ANATOMY & PROFILE KEYFORMS QA", fill=(245, 201, 34))
    for i, (label, img, cbox) in enumerate(kf_panels):
        c, r = i % 5, i // 5
        px, py = 14 + c * 304, 46 + r * 332
        tile = make_checker(290, 290)
        sub = img.crop(cbox)
        sub.thumbnail((276, 276), Image.Resampling.LANCZOS)
        tile.alpha_composite(sub, ((290 - sub.width) // 2, (290 - sub.height) // 2))
        sheet.alpha_composite(tile, (px, py))
        sd.rectangle([px, py + 290, px + 290, py + 318], fill=(34, 42, 66, 255))
        sd.text((px + 10, py + 298), label, fill=(240, 244, 255, 255))
    sheet.save(os.path.join(HIDDEN_DIR, "reconstructed_face_keyforms_qa.png"))

    # 11. Update layer_manifest.json (actual measured face widths from Head_Face_Base.png!)
    ff_a = np.array(face_front.convert("RGBA"))[:, :, 3]
    def width_at_y(y: int) -> float:
        xs = np.where(ff_a[y, :] > 128)[0]
        return float(xs.max() - xs.min() + 1) if len(xs) else 0.0

    manifest = {
        "character": "Ohto Ai",
        "revision": "v3.1_polished_hair_ears_pivots_halos",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "bag_default_visible": False,
        "source_priority": [
            "Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp",
            "backup_round3_pre_head_ear_fix/deliverables/ (restored approved facial anatomy)",
            "Paket_Lengkap_Referensi_Ohto_Ai/06_ADDITIONAL_PRODUCTION_SHEETS/Ohto Ai Live2D Character Sheet.png",
            "deliverables/01_master_artwork/base_fullbody_nobag.jpg",
            "deliverables/01_master_artwork/head_hair_decomposition.jpg",
            "deliverables/01_master_artwork/expression_mouth_bag_sheet.jpg",
        ],
        "head_anchors": {
            "head_cx": HEAD_CX,
            "chin_y": CHIN_Y,
            "eye_mid_x": HEAD_CX,
            "eye_mid_y": EYE_MID_Y,
            "left_eye": list(EYE_L_POS),
            "right_eye": list(EYE_R_POS),
            "eye_dist": EYE_DIST,
            "eye_scale": EYE_SCALE,
            "nose_center": list(NOSE_POS),
            "mouth_center": list(MOUTH_CENTER),
            "face_width_eye_line": width_at_y(210),
            "face_width_cheek_line": width_at_y(232),
            "face_width_mouth_line": width_at_y(254),
            "eye_to_chin_ratio": round((CHIN_Y - EYE_MID_Y) / EYE_DIST, 3),
        },
        "face_contour_keyforms": {
            "front": FACE_CONTOUR_FRONT,
            "yaw_neg40": FACE_CONTOUR_3Q_LEFT,
            "yaw_pos40": FACE_CONTOUR_3Q_RIGHT,
            "yaw_neg90": FACE_CONTOUR_PROFILE_LEFT,
            "yaw_pos90": FACE_CONTOUR_PROFILE_RIGHT,
            "pitch_pos25": FACE_CONTOUR_PITCH_UP,
            "pitch_neg25": FACE_CONTOUR_PITCH_DOWN,
        },
        "psd_file": psd_path.replace("\\", "/"),
        "psd_validation": validation,
        "layer_count": len(layers_store),
        "keyform_count": len(keyform_files),
        "protected_hashes_verified": len(protected_hashes),
        "layers": [],
        "keyforms": [],
    }
    for lname, im in layers_store.items():
        b = bbox_of_alpha(im)
        manifest["layers"].append({
            "name": lname,
            "file": f"02_layers_png/{lname}.png",
            "bbox": list(b),
            "size": [b[2] - b[0], b[3] - b[1]],
            "toggleable_bag": lname.startswith("Accessory_Bag_"),
            "default_visible": not lname.startswith("Accessory_Bag_"),
        })
    for knm, kim in keyform_files.items():
        b = bbox_of_alpha(kim)
        manifest["keyforms"].append({
            "name": knm,
            "file": f"02_layers_png/keyforms/{knm}.png",
            "bbox": list(b),
            "size": [b[2] - b[0], b[3] - b[1]],
        })

    with open(os.path.join(OUT_DIR, "layer_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("[DONE] Round 3 layer, ear, eye & profile keyform rebuild complete!")


if __name__ == "__main__":
    main()
