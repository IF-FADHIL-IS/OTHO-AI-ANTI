"""Focused Ohto Ai Facial Anatomy, Eye Alignment & 2.5D Head Keyform Reconstruction.

STRICT PRESERVATION:
- NEVER modifies approved hair PNGs (Head_Hair_Back_*, Head_Hair_Side_*,
  Head_Hair_Front_Center, Head_Hair_Clip_Green, Head_Hair_Ahoge).
- NEVER modifies approved mouth PNGs (Head_Mouth_*).
- NEVER modifies approved body/clothing/bag PNGs (Body_Neck_Base, Body_*,
  Clothing_*, Accessory_*).

ONLY updates/reconstructs:
- Head_Face_Base.png (reconstructed directly from Ref 00 / base_fullbody_nobag.jpg)
- Head_Face_Blush.png, Head_Nose.png
- Head_Ear_Left.png, Head_Ear_Right.png (clean halo-free ears tucked behind hair)
- Head_Eye_Left_* / Head_Eye_Right_* / Head_Eyebrow_Left / Head_Eyebrow_Right
  (cleanly re-separated from the original high-res head_hair_decomposition.jpg
  eye artwork with zero leaked iris/lash overlap, halo-free alpha, and exact
  Ref 00 coordinates, spacing, brow placement, and heterochromia)
- Keyforms & hidden artwork in deliverables/02_layers_png/keyforms/:
  - Head_Face_Key_3Q_Left.png / Head_Face_Key_3Q_Right.png
  - Head_Face_Key_Profile_Left.png / Head_Face_Key_Profile_Right.png
  - Head_Face_Key_Pitch_Up.png / Head_Face_Key_Pitch_Down.png
  - Head_Hair_Inner_Cap_Hidden.png
  - Head_Ear_Hidden_Profile_Left.png / Head_Ear_Hidden_Profile_Right.png
  - Head_Eye_Profile_Left.png (Blue eye, facing left) / Head_Eye_Profile_Right.png (Amber eye, facing right)
"""
from __future__ import annotations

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
# Color palette sampled directly from 00_ORIGINAL_OHTO_AI_REFERENCE.webp
# & base_fullbody_nobag.jpg
# ---------------------------------------------------------------------------
SKIN_BASE = (254, 224, 202, 255)
SKIN_HIGHLIGHT = (255, 232, 214, 255)
SKIN_WARM_EDGE = (248, 210, 190, 255)
SKIN_SHADOW = (232, 183, 158, 255)
SKIN_UNDER_CHIN = (224, 170, 146, 215)
FACE_OUTLINE = (54, 34, 24, 255)      # Warm dark-brown anime contour matching Ref 00
HAIR_CAP_NAVY = (18, 23, 56, 255)     # Deep navy hidden inner cavity behind hair
HAIR_CAP_DARK = (11, 14, 38, 255)

# Exact measured Ref 00 landmarks mapped onto 832x1248 master canvas
HEAD_CX = 417.5
CHIN_Y = 280.0
EYE_L_POS = (385.0, 210.5)   # Character's RIGHT / Viewer's LEFT = AMBER
EYE_R_POS = (450.0, 210.5)   # Character's LEFT  / Viewer's RIGHT = BLUE
EYE_DIST = 65.0              # Normalized center-to-center spacing matching Ref 00
EYE_MID_Y = 210.5
NOSE_POS = (417.8, 232.0)
MOUTH_CENTER = (417.5, 254.0)  # Aligns with preserved Head_Mouth_Closed bbox y=256..259


# ---------------------------------------------------------------------------
# Smooth polyline / Catmull-Rom & cubic Bezier helpers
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
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def mirror_pts_x(pts: List[Tuple[float, float]], cx: float = HEAD_CX) -> List[Tuple[float, float]]:
    """Mirror a closed contour horizontally around cx and reverse winding."""
    return [(2.0 * cx - x, y) for (x, y) in reversed(pts)]


# ---------------------------------------------------------------------------
# Exact parametric face contours (all matched to Ref 00 / base_fullbody_nobag.jpg
# & work/ref00_side.png) — shared identically with deliverables/08_live2d_rig/index.html!
# ---------------------------------------------------------------------------
# Format: ordered clockwise starting at top crown (forehead top tucked under bangs)
FACE_CONTOUR_FRONT: List[Tuple[float, float]] = [
    (417.5, 134.0),  # 0  top skull center (hidden under hair crown)
    (447.0, 140.0),  # 1  right upper skull
    (467.5, 162.0),  # 2  right temple (hidden behind bangs)
    (471.0, 192.0),  # 3  right upper brow edge
    (468.5, 215.0),  # 4  right outer eye-level cheek
    (465.0, 235.5),  # 5  right full cheek
    (459.5, 252.0),  # 6  right lower cheek (clean rounded taper)
    (448.0, 265.0),  # 7  right jaw curve
    (433.0, 274.5),  # 8  right chin taper
    (417.5, 280.0),  # 9  chin tip (sweet petite Ref 00 rounded V)
    (402.0, 274.5),  # 10 left chin taper
    (387.0, 265.0),  # 11 left jaw curve
    (375.5, 252.0),  # 12 left lower cheek
    (370.0, 235.5),  # 13 left full cheek
    (366.5, 215.0),  # 14 left outer eye-level cheek
    (364.0, 192.0),  # 15 left upper brow edge
    (367.5, 162.0),  # 16 left temple
    (388.0, 140.0),  # 17 left upper skull
]

# 3/4 LEFT (facing viewer's LEFT, yaw = -40°):
# smooth anime cheekbone curve + gentle socket concavity + petite offset chin + clean sweeping near jaw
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
    (367.5, 234.5),  # 13 far gentle rounded cheek curve (no sharp bump!)
    (369.5, 213.5),  # 14 far subtle eye-socket concavity
    (369.0, 190.5),  # 15 far brow/temple edge
    (374.0, 161.0),  # 16 far upper temple
    (394.0, 140.0),  # 17 far upper skull
]

FACE_CONTOUR_3Q_RIGHT: List[Tuple[float, float]] = [
    (2.0 * HEAD_CX - x, y) for (x, y) in
    (FACE_CONTOUR_3Q_LEFT[0:1] + list(reversed(FACE_CONTOUR_3Q_LEFT[1:])))
]

# LEFT PROFILE (facing viewer's LEFT, yaw = -90°) — matched directly to work/ref00_side.png!
# Smooth forehead -> subtle brow dip -> cute petite nose -> gentle inward diagonal -> soft chin -> upward angled jaw!
FACE_CONTOUR_PROFILE_LEFT: List[Tuple[float, float]] = [
    (424.0, 134.0),  # 0  top skull center
    (458.0, 142.0),  # 1  back crown
    (478.0, 168.0),  # 2  back upper skull
    (482.0, 204.0),  # 3  back ear-side skull
    (478.0, 235.0),  # 4  back lower skull
    (466.0, 257.0),  # 5  rear jaw angle behind ear
    (447.0, 267.5),  # 6  jaw mid curve (angles softly UP toward ear)
    (423.0, 273.5),  # 7  under-jawline
    (401.0, 277.0),  # 8  under-chin curve
    (386.5, 276.5),  # 9  soft petite chin tip (facing left)
    (378.5, 267.0),  # 10 lower lip / chin front
    (379.0, 259.0),  # 11 gentle mouth notch
    (375.0, 252.0),  # 12 tiny upper lip curve
    (375.5, 243.5),  # 13 under-nose philtrum curve
    (365.5, 235.5),  # 14 petite anime button nose tip!
    (374.5, 223.0),  # 15 nose bridge / eye-level dip
    (374.0, 202.0),  # 16 brow / lower forehead
    (379.0, 173.0),  # 17 rounded forehead
    (396.0, 146.0),  # 18 upper forehead curve
]

FACE_CONTOUR_PROFILE_RIGHT: List[Tuple[float, float]] = [
    (2.0 * HEAD_CX - x, y) for (x, y) in
    (FACE_CONTOUR_PROFILE_LEFT[0:1] + list(reversed(FACE_CONTOUR_PROFILE_LEFT[1:])))
]

# Smooth Pitch keyforms (zero W-dip on chin!)
FACE_CONTOUR_PITCH_UP: List[Tuple[float, float]] = [
    (x, y - (6.0 if i == 9 else (5.0 if i in (8, 10) else (3.6 if i in (7, 11) else (1.8 if i in (6, 12) else 0.0)))))
    for i, (x, y) in enumerate(FACE_CONTOUR_FRONT)
]
FACE_CONTOUR_PITCH_DOWN: List[Tuple[float, float]] = [
    (x + (2.0 if i in (8,) else (-2.0 if i in (10,) else (1.5 if i in (7,) else (-1.5 if i in (11,) else 0.0)))),
     y + (2.5 if i == 9 else (1.8 if i in (8, 10) else (1.0 if i in (7, 11) else (0.0 if i in (6, 12) else -1.5)))))
    for i, (x, y) in enumerate(FACE_CONTOUR_FRONT)
]


def render_face_contour(
    ctrl_pts: List[Tuple[float, float]],
    outline_start_idx: int,
    outline_end_idx: int,
    include_under_chin_shadow: bool = False,
    bang_shadow_y: float = 192.0,
    is_profile: int = 0,  # -1 left, 0 front/3q, +1 right
    ss: int = 4,
) -> Image.Image:
    """Render an ultra-crisp, halo-free anime face base layer at 4x supersampling."""
    W, H = CANVAS_W * ss, CANVAS_H * ss
    pts_hi = [(x * ss, y * ss) for (x, y) in eval_catmull_rom(ctrl_pts, closed=True, samples_per_seg=18)]

    # Base solid skin fill inside mask
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(pts_hi, fill=255)

    skin_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    skin_layer.paste(Image.new("RGBA", (W, H), SKIN_BASE), (0, 0), mask)

    # Very subtle forehead / bangs soft cast shadow & gentle cheek warmth
    fx_min = min(p[0] for p in ctrl_pts) * ss
    fx_max = max(p[0] for p in ctrl_pts) * ss
    fy_min = min(p[1] for p in ctrl_pts) * ss
    fy_max = max(p[1] for p in ctrl_pts) * ss

    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shade)
    # Subtle luminous cel shading (kept super clean & bright like Ref 00!)
    shd.ellipse([fx_min - 30 * ss, fy_min - 40 * ss, fx_max + 30 * ss, (bang_shadow_y - 4.0) * ss], fill=(242, 200, 180, 52))
    if include_under_chin_shadow:
        cx_s = ctrl_pts[9][0] * ss
        cy_s = ctrl_pts[9][1] * ss
        shd.ellipse([cx_s - 42 * ss, cy_s - 12 * ss, cx_s + 42 * ss, cy_s + 16 * ss], fill=(228, 178, 156, 72))
    shade = shade.filter(ImageFilter.GaussianBlur(radius=7 * ss))

    # Clip shading cleanly inside face silhouette!
    shade_arr = np.array(shade)
    m_arr = np.array(mask, dtype=np.float32) / 255.0
    shade_arr[:, :, 3] = (shade_arr[:, :, 3].astype(np.float32) * m_arr).astype(np.uint8)
    skin_layer.alpha_composite(Image.fromarray(shade_arr, "RGBA"))

    # Crisp soft warm-dark anime contour ONLY along exposed cheek/jaw/chin/profile edge
    # (NOT along the top skull dome tucked under bangs!)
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
    # Tapered anime line weight (~1.45 px on 832x1248 canvas, matching Ref 00)
    lw = max(2, int(round(1.55 * ss)))
    ld.line(stroke_pts, fill=FACE_OUTLINE, width=lw, joint="curve")

    # Small rounded line caps on ends
    if is_profile != 0:
        # Subtle cute profile mouth line notch (matching ref00_side.png)
        if is_profile == -1:
            mx0, my0 = 378.8 * ss, 259.0 * ss
            ld.line([(mx0, my0), (mx0 + 5.2 * ss, my0 - 0.5 * ss)], fill=(120, 74, 58, 220), width=int(round(1.1 * ss)))
        else:
            mx0, my0 = (2.0 * HEAD_CX - 378.8) * ss, 259.0 * ss
            ld.line([(mx0, my0), (mx0 - 5.2 * ss, my0 - 0.5 * ss)], fill=(120, 74, 58, 220), width=int(round(1.1 * ss)))

    skin_layer.alpha_composite(line_layer)
    return skin_layer.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)


# ---------------------------------------------------------------------------
# Clean Halo-Free Flood Matting & Original Eye Art Re-Separation
# ---------------------------------------------------------------------------

def flood_bg_alpha_clean(
    img_rgb: Image.Image,
    white_thresh: int = 236,
    sat_thresh: int = 22,
    feather_px: float = 0.6,
) -> Image.Image:
    arr = np.array(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    cmax = arr.max(axis=2)
    cmin = arr.min(axis=2)
    is_bg_cand = (cmin >= white_thresh) & ((cmax - cmin) <= sat_thresh)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg_cand[0, x]:
            visited[0, x] = True; q.append((0, x))
        if is_bg_cand[h - 1, x]:
            visited[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_bg_cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True; q.append((y, 0))
        if is_bg_cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True; q.append((y, w - 1))

    while q:
        y, x = q.popleft()
        if y > 0 and not visited[y - 1, x] and is_bg_cand[y - 1, x]:
            visited[y - 1, x] = True; q.append((y - 1, x))
        if y + 1 < h and not visited[y + 1, x] and is_bg_cand[y + 1, x]:
            visited[y + 1, x] = True; q.append((y + 1, x))
        if x > 0 and not visited[y, x - 1] and is_bg_cand[y, x - 1]:
            visited[y, x - 1] = True; q.append((y, x - 1))
        if x + 1 < w and not visited[y, x + 1] and is_bg_cand[y, x + 1]:
            visited[y, x + 1] = True; q.append((y, x + 1))

    fg = ~visited
    edge = ndimage.binary_dilation(visited, iterations=2) & fg
    alpha = fg.astype(np.float32)

    dist_white = np.sqrt(np.sum((255.0 - arr) ** 2, axis=2)) / (math.sqrt(3) * 255.0)
    edge_soft = np.clip(dist_white / 0.19, 0.0, 1.0)
    bright_edge = edge & (cmin > 155) & ((cmax - cmin) < 48)
    alpha[bright_edge] = edge_soft[bright_edge]

    rgb_out = arr.copy()
    unmix = bright_edge & (alpha > 0.04) & (alpha < 0.995)
    a3 = alpha[unmix, None]
    rgb_out[unmix] = np.clip((arr[unmix] - (1.0 - a3) * 255.0) / a3, 0, 255)

    # Also drop tiny dusty bright pixels directly touching background
    specks = edge & (alpha < 0.25) & (cmin > 205)
    alpha[specks] = 0.0

    if feather_px > 0:
        alpha_img = Image.fromarray((alpha * 255).astype(np.uint8), "L")
        alpha_arr = np.array(alpha_img.filter(ImageFilter.GaussianBlur(radius=feather_px * 0.45)), dtype=np.float32) / 255.0
        core = ndimage.binary_erosion(fg, iterations=2)
        alpha_arr[core] = 1.0
        alpha_arr[visited] = 0.0
        alpha = alpha_arr

    rgba = np.dstack([np.clip(rgb_out, 0, 255).astype(np.uint8), np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def place_on_canvas(img: Image.Image, tx: float, ty: float, scale: float = 1.0) -> Image.Image:
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    canvas.alpha_composite(resized, dest=(int(round(tx)), int(round(ty))))
    return canvas


def decompose_clean_eye(
    src_hhd: Image.Image,
    crop_box: Tuple[int, int, int, int],
    iris_cx_abs: float,
    iris_cy_abs: float,
    iris_color: str,
    target_xy: Tuple[float, float],
    eye_scale: float,
    brow_y_shift: float = 0.0,
) -> Dict[str, Image.Image]:
    """Re-separate original high-res eye artwork from head_hair_decomposition.jpg
    into clean, ZERO-leak layers:
      - Sclera (bright white almond + soft Ref 00 cool-lavender upper lid shadow)
      - Iris (complete solid amber/blue iris + limbal ring + pupil; highlights reconstructed underneath!)
      - Highlight (crisp pure-white specular shine circles only)
      - Lashes (pure upper winged lash + lower ticks + eyelid crease, ZERO iris ring!)
      - Closed (clean Ref 00 happy/blink curve)
      - Eyebrow (halo-free original brow repositioned accurately to Ref 00 gap)
    """
    x0, y0, x1, y1 = crop_box
    ec = src_hhd.crop(crop_box)
    e_rgba = flood_bg_alpha_clean(ec, white_thresh=234, sat_thresh=24, feather_px=0.5)
    ea = np.array(e_rgba)
    eh, ew, _ = ea.shape

    icx = iris_cx_abs - x0
    icy = iris_cy_abs - y0
    # Measured exact iris radii in head_hair_decomposition.jpg (grid_hhd_eyes.png):
    irx, iry = 29.8, 33.8
    yy, xx = np.mgrid[:eh, :ew]
    rr = ea[:, :, 0].astype(np.float32)
    gg = ea[:, :, 1].astype(np.float32)
    bb = ea[:, :, 2].astype(np.float32)
    aa = ea[:, :, 3]
    lum = (rr + gg + bb) / 3.0

    # 1. Eyebrow (strictly y < 776 in absolute hhd coords)
    brow_split_y = int(round(776 - y0))
    brow_arr = ea.copy()
    brow_arr[brow_split_y:, :, 3] = 0
    brow_crop = Image.fromarray(brow_arr, "RGBA")

    # 2. Eye socket region (strictly y >= 776)
    eye_arr = ea.copy()
    eye_arr[:brow_split_y, :, 3] = 0

    # Exact ellipse masks centered on measured iris
    d_iris = np.sqrt(((xx - icx) / irx) ** 2 + ((yy - icy) / iry) ** 2)
    iris_zone = d_iris <= 1.04
    iris_inner = d_iris <= 0.96

    # Clean upper lash curve cutoff: anything clearly above y = icy - 26.5 is upper lash/crease,
    # while anything inside d_iris <= 1.03 below the upper lash belongs to Iris!
    upper_lash_bound = icy - 28.0 + ((xx - icx) / (irx * 1.45)) ** 2 * 11.0
    is_upper_dark_lash = (aa > 90) & (lum < 72) & (yy < upper_lash_bound + 6.0)
    is_pure_crease = (aa > 80) & (yy < icy - 26.0) & (rr > 150) & (gg > 105) & (bb < 185) & (~(d_iris < 0.85))
    # Lower lash tiny ticks sit at y >= icy + 31.5
    is_lower_lash_tick = (aa > 90) & (lum < 95) & (yy >= icy + 31.0) & (d_iris > 0.92)
    # Outer/inner winged lashes strictly outside iris ellipse (d_iris > 1.01)
    is_side_lash = (aa > 90) & (lum < 90) & (d_iris > 1.01) & (yy >= brow_split_y)

    # Pure white specular highlight circles inside iris (large top + small lower-right)
    is_hl_raw = (aa > 160) & (d_iris < 0.95) & (rr > 218) & (gg > 218) & (bb > 218)
    hl_mask = is_hl_raw & (yy > icy - 31.0) & (yy < icy + 27.0)

    # 3. Clean Iris Layer — NO baked highlights, NO missing chunks under lash!
    iris_out = np.zeros_like(eye_arr)
    iris_keep = iris_zone & (aa > 70) & (~is_upper_dark_lash) & (~is_lower_lash_tick)
    iris_out[iris_keep] = eye_arr[iris_keep]
    iris_out[iris_keep, 3] = 255

    # Reconstruct dark solid iris color underneath highlight spots so gaze shifts cleanly!
    if np.any(hl_mask):
        # Fill top highlight with rich dark upper iris shade; bottom-right dot with mid bright shade
        top_hl = hl_mask & (yy < icy)
        bot_hl = hl_mask & (yy >= icy)
        col_top = np.array([54, 34, 16, 255], dtype=np.uint8) if iris_color == "amber" else np.array([22, 42, 92, 255], dtype=np.uint8)
        col_bot = np.array([218, 162, 54, 255], dtype=np.uint8) if iris_color == "amber" else np.array([80, 138, 212, 255], dtype=np.uint8)
        for m, c in ((ndimage.binary_dilation(top_hl, iterations=1) & iris_inner, col_top),
                     (ndimage.binary_dilation(bot_hl, iterations=1) & iris_inner, col_bot)):
            iris_out[m] = c
    # Ensure top arc of iris behind upper lash is cleanly filled so looking down never exposes a flat cut
    top_cap = (d_iris <= 0.98) & (yy < icy - 19.0) & (yy > icy - 33.5) & (iris_out[:, :, 3] < 200)
    top_fill = np.array([42, 24, 12, 255], dtype=np.uint8) if iris_color == "amber" else np.array([18, 30, 68, 255], dtype=np.uint8)
    iris_out[top_cap] = top_fill

    # Soft anti-aliased alpha ring on outer iris border
    iris_alpha = (iris_out[:, :, 3] > 128).astype(np.float32)
    iris_alpha_s = np.array(Image.fromarray((iris_alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.55)), dtype=np.float32) / 255.0
    iris_out[:, :, 3] = np.clip(iris_alpha_s * 255, 0, 255).astype(np.uint8)
    iris_img = Image.fromarray(iris_out, "RGBA")

    # 4. Clean Highlight Layer (preserve crisp bright shine spots)
    hl_out = np.zeros_like(eye_arr)
    hl_keep = ndimage.binary_dilation(hl_mask, iterations=1) & (aa > 120) & (lum > 195)
    hl_out[hl_keep] = eye_arr[hl_keep]
    hl_out[hl_keep, 3] = np.clip(((lum[hl_keep] - 180.0) / 55.0) * 255.0, 0, 255).astype(np.uint8)
    hl_img = Image.fromarray(hl_out, "RGBA")

    # 5. Clean Lashes Layer (ZERO leaked iris pixels, crisp wing & eyelid crease!)
    lash_bool = (is_upper_dark_lash | is_side_lash | is_lower_lash_tick | is_pure_crease) & (aa > 80)
    # Remove any isolated tiny specks inside the iris core
    lash_bool &= ~(d_iris < 0.88)
    lash_out = np.zeros_like(eye_arr)
    lash_out[lash_bool] = eye_arr[lash_bool]
    # Remove white anti-aliased fringes on lashes
    l_lum = lash_out[:, :, :3].mean(axis=2)
    bad = (lash_out[:, :, 3] < 210) & (l_lum > 165) & (~is_pure_crease)
    lash_out[bad, 3] = 0
    lash_img = Image.fromarray(lash_out, "RGBA")

    # 6. Generous Clean Sclera Oval (matches exact Ref 00 almond opening + cool lavender upper shade)
    ss = 3
    scl_hi = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scl_hi)
    # Exact sclera bounding oval fitting neatly behind upper/lower lashes with generous margin for gaze!
    sx_pad = irx * 1.62
    sy_top = iry * 0.96
    sy_bot = iry * 1.00
    sc_cx = icx + (-6.0 if iris_color == "amber" else 6.0)
    sd.ellipse(
        [(sc_cx - sx_pad) * ss, (icy - sy_top) * ss, (sc_cx + sx_pad) * ss, (icy + sy_bot) * ss],
        fill=(252, 249, 247, 255),
    )
    # Cool lavender upper lid cast shadow inside sclera
    sh_ov = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
    shd = ImageDraw.Draw(sh_ov)
    shd.ellipse(
        [(sc_cx - sx_pad * 1.1) * ss, (icy - sy_top * 1.25) * ss, (sc_cx + sx_pad * 1.1) * ss, (icy - sy_top * 0.14) * ss],
        fill=(206, 206, 228, 175),
    )
    sh_ov = sh_ov.filter(ImageFilter.GaussianBlur(radius=3.5 * ss))
    scl_hi_mask = np.array(scl_hi)[:, :, 3].astype(np.float32) / 255.0
    sh_arr = np.array(sh_ov)
    sh_arr[:, :, 3] = (sh_arr[:, :, 3].astype(np.float32) * scl_hi_mask).astype(np.uint8)
    scl_hi.alpha_composite(Image.fromarray(sh_arr, "RGBA"))
    sclera_img = scl_hi.resize((ew, eh), Image.Resampling.LANCZOS)

    # 7. Closed Eyelid Arc (smooth Ref 00 happy/blink curve)
    cl_hi = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cl_hi)
    pts_c = []
    for t in np.linspace(-1.0, 1.0, 29):
        px = (sc_cx + t * irx * 1.48) * ss
        py = (icy + 6.0 - (1.0 - t * t) * iry * 0.34) * ss
        pts_c.append((px, py))
    cd.line(pts_c, fill=(14, 14, 24, 255), width=8 * ss, joint="curve")
    if iris_color == "amber":
        cd.line([pts_c[1], (pts_c[0][0] - 8 * ss, pts_c[0][1] - 5 * ss)], fill=(14, 14, 24, 255), width=5 * ss)
    else:
        cd.line([pts_c[-2], (pts_c[-1][0] + 8 * ss, pts_c[-1][1] - 5 * ss)], fill=(14, 14, 24, 255), width=5 * ss)
    closed_img = cl_hi.resize((ew, eh), Image.Resampling.LANCZOS)

    # Place onto 832x1248 master canvas mapped cleanly by iris center -> target_xy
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


def build_profile_eye(
    iris_full_canvas: Image.Image,
    iris_color: str,
    side: str,  # "left" (facing left -> BLUE) or "right" (facing right -> AMBER)
) -> Image.Image:
    """Create a crisp side-profile eye layer matched to work/ref00_side.png using
    the ORIGINAL amber/blue iris artwork compressed horizontally with real cornea
    curvature and side-view lash arc!
    """
    ss = 4
    w, h = 110, 110
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Crop exact iris pixels from our clean front iris layer!
    arr = np.array(iris_full_canvas)
    ys, xs = np.where(arr[:, :, 3] > 100)
    iris_patch = iris_full_canvas.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    # Narrow horizontally (44% width) like a real 90° cornea sphere!
    iw = int(round(iris_patch.width * 0.44 * ss))
    ih = int(round(iris_patch.height * 0.96 * ss))
    iris_side = iris_patch.resize((iw, ih), Image.Resampling.LANCZOS)

    # Socket placement in local 110x110 canvas (center=55,55)
    # Facing LEFT: cornea bulges to the left!
    dir_x = -1 if side == "left" else 1
    scx, scy = 55 * ss, 55 * ss

    # Sclera wedge (triangular rounded side profile eye opening)
    scl_pts = [
        (scx + dir_x * 16 * ss, scy - 11 * ss),
        (scx + dir_x * 8 * ss, scy - 14 * ss),
        (scx - dir_x * 10 * ss, scy - 6 * ss),
        (scx - dir_x * 12 * ss, scy + 5 * ss),
        (scx + dir_x * 8 * ss, scy + 13 * ss),
        (scx + dir_x * 15 * ss, scy + 8 * ss),
    ]
    scl_mask = Image.new("L", (w * ss, h * ss), 0)
    scl_poly = eval_catmull_rom(scl_pts, closed=True, samples_per_seg=10)
    ImageDraw.Draw(scl_mask).polygon(scl_poly, fill=255)

    scl_layer = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    scl_layer.paste(Image.new("RGBA", (w * ss, h * ss), (252, 249, 247, 255)), (0, 0), scl_mask)
    # Upper cool lid shadow
    lid_sh = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    ImageDraw.Draw(lid_sh).rectangle([0, 0, w * ss, scy - 4 * ss], fill=(208, 208, 228, 170))
    lid_sh = lid_sh.filter(ImageFilter.GaussianBlur(radius=3 * ss))
    larr = np.array(lid_sh)
    larr[:, :, 3] = (larr[:, :, 3].astype(np.float32) * (np.array(scl_mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    scl_layer.alpha_composite(Image.fromarray(larr, "RGBA"))

    # Paste side-foreshortened ORIGINAL iris inside sclera clip!
    iris_layer = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    ix0 = scx + dir_x * 7 * ss - iw // 2
    iy0 = scy - ih // 2 + 1 * ss
    iris_layer.alpha_composite(iris_side, dest=(ix0, iy0))
    # Specular white shine dot on cornea front edge
    hd = ImageDraw.Draw(iris_layer)
    hx = scx + dir_x * 10 * ss
    hd.ellipse([hx - 2.6 * ss, scy - 8 * ss, hx + 2.6 * ss, scy - 2.5 * ss], fill=(255, 255, 255, 255))
    iarr = np.array(iris_layer)
    iarr[:, :, 3] = (iarr[:, :, 3].astype(np.float32) * (np.array(scl_mask, dtype=np.float32) / 255.0)).astype(np.uint8)
    scl_layer.alpha_composite(Image.fromarray(iarr, "RGBA"))

    # Crisp profile lashes + upper crease + small brow
    ld = ImageDraw.Draw(scl_layer)
    lash_pts = eval_catmull_rom([
        (scx + dir_x * 17 * ss, scy - 8 * ss),
        (scx + dir_x * 10 * ss, scy - 14 * ss),
        (scx - dir_x * 2 * ss, scy - 10 * ss),
        (scx - dir_x * 13 * ss, scy - 1 * ss),
    ], closed=False, samples_per_seg=12)
    ld.line(lash_pts, fill=(14, 14, 24, 255), width=int(round(2.8 * ss)), joint="curve")
    # Cute forward lash flick
    ld.line([
        (scx + dir_x * 14 * ss, scy - 11 * ss),
        (scx + dir_x * 20 * ss, scy - 14 * ss),
    ], fill=(14, 14, 24, 255), width=int(round(1.9 * ss)))
    # Lower rim hint
    ld.line([
        (scx + dir_x * 12 * ss, scy + 11 * ss),
        (scx + dir_x * 3 * ss, scy + 12 * ss),
    ], fill=(38, 28, 32, 220), width=int(round(1.2 * ss)))
    # Subtle side eyelid crease
    ld.line([
        (scx + dir_x * 12 * ss, scy - 18 * ss),
        (scx + dir_x * 2 * ss, scy - 16 * ss),
    ], fill=(176, 132, 114, 200), width=int(round(1.0 * ss)))
    # Subtle side eyebrow
    ld.line([
        (scx + dir_x * 17 * ss, scy - 25 * ss),
        (scx + dir_x * 6 * ss, scy - 27 * ss),
        (scx - dir_x * 6 * ss, scy - 24 * ss),
    ], fill=(22, 26, 56, 255), width=int(round(1.9 * ss)), joint="curve")

    patch = scl_layer.resize((w, h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    # Anchor right on profile eye position matched to work/ref00_side.png (left side x=387, y=211)
    anchor_x = 389 if side == "left" else int(round(2 * HEAD_CX - 389))
    anchor_y = 211
    canvas.alpha_composite(patch, dest=(anchor_x - w // 2, anchor_y - h // 2))
    return canvas


def build_clean_ears_and_hidden_cap(src_hhd: Image.Image) -> Dict[str, Image.Image]:
    """Re-extract clean halo-free ears from head_hair_decomposition.jpg AND build
    hidden deep-navy inner hair cap so 3/4 and profile turns NEVER expose holes!
    """
    bald_crop = src_hhd.crop((60, 60, 450, 540))
    bald_rgba = flood_bg_alpha_clean(bald_crop, white_thresh=234, sat_thresh=22, feather_px=0.5)
    bw, bh = bald_rgba.size

    # Slight clean ear masks (strictly ear tissue only, zero cheek leftovers!)
    def make_poly(pts, f=0.8):
        m = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        if f > 0:
            m = m.filter(ImageFilter.GaussianBlur(f))
        return np.array(m, dtype=np.float32) / 255.0

    def apply_m(im, m):
        a = np.array(im, dtype=np.float32)
        a[:, :, 3] *= m
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

    HEAD_SCALE = 0.402
    bald_cx, bald_chin_y = 195.0, 366.0
    tx = HEAD_CX - bald_cx * HEAD_SCALE
    ty = CHIN_Y - bald_chin_y * HEAD_SCALE

    ear_l = place_on_canvas(apply_m(bald_rgba, make_poly([(0, 198), (78, 200), (84, 255), (86, 302), (0, 310)])), tx, ty, HEAD_SCALE)
    ear_r = place_on_canvas(apply_m(bald_rgba, make_poly([(312, 200), (bw, 198), (bw, 310), (304, 302), (306, 255)])), tx, ty, HEAD_SCALE)

    # Profile hidden ear art (clean soft anime ear resting at jawline behind cheek)
    ss = 4
    def draw_profile_ear(side: str) -> Image.Image:
        ew, eh = 48, 60
        im = Image.new("RGBA", (ew * ss, eh * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = [
            (20 * ss, 14 * ss), (30 * ss, 12 * ss), (36 * ss, 20 * ss),
            (35 * ss, 36 * ss), (29 * ss, 46 * ss), (20 * ss, 46 * ss),
        ]
        poly = eval_catmull_rom(pts, closed=True, samples_per_seg=10)
        d.polygon(poly, fill=SKIN_BASE)
        d.line(poly[:38], fill=FACE_OUTLINE, width=int(round(1.5 * ss)), joint="curve")
        # Subtle inner ear line
        d.arc([20 * ss, 19 * ss, 32 * ss, 39 * ss], start=250, end=100, fill=(198, 146, 124, 220), width=int(round(1.2 * ss)))
        d.ellipse([21 * ss, 26 * ss, 29 * ss, 37 * ss], fill=(238, 192, 168, 130))
        patch = im.resize((ew, eh), Image.Resampling.LANCZOS)
        if side == "right":
            patch = patch.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        px = 428 if side == "left" else int(round(2 * HEAD_CX - 428)) - ew
        canvas.alpha_composite(patch, dest=(px, 210))
        return canvas

    # Hidden deep-navy inner hair cap sitting behind face/ears/side hair so extreme rotations never show holes
    cap_hi = Image.new("RGBA", (CANVAS_W * ss, CANVAS_H * ss), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cap_hi)
    cap_pts = eval_catmull_rom([
        (417.5, 118.0), (470.0, 124.0), (498.0, 158.0), (500.0, 210.0),
        (486.0, 258.0), (452.0, 276.0), (417.5, 278.0), (383.0, 276.0),
        (349.0, 258.0), (335.0, 210.0), (337.0, 158.0), (365.0, 124.0),
    ], closed=True, samples_per_seg=12)
    cd.polygon([(x * ss, y * ss) for (x, y) in cap_pts], fill=HAIR_CAP_NAVY)
    cd.ellipse([348 * ss, 226 * ss, 487 * ss, 286 * ss], fill=HAIR_CAP_DARK)
    hair_inner_cap = cap_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)

    return {
        "Head_Ear_Left": ear_l,
        "Head_Ear_Right": ear_r,
        "Head_Ear_Hidden_Profile_Left": draw_profile_ear("left"),
        "Head_Ear_Hidden_Profile_Right": draw_profile_ear("right"),
        "Head_Hair_Inner_Cap_Hidden": hair_inner_cap,
    }


def build_blush_and_nose() -> Tuple[Image.Image, Image.Image]:
    # Subtle soft Ref 00 blush positioned cleanly beneath reconstructed eye coordinates
    blush = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse([EYE_L_POS[0] - 18, EYE_L_POS[1] + 20, EYE_L_POS[0] + 13, EYE_L_POS[1] + 34], fill=(248, 136, 132, 130))
    bd.ellipse([EYE_R_POS[0] - 13, EYE_R_POS[1] + 20, EYE_R_POS[0] + 18, EYE_R_POS[1] + 34], fill=(248, 136, 132, 130))
    blush = blush.filter(ImageFilter.GaussianBlur(radius=6.0))

    # Crisp delicate Ref 00 anime nose mark at (417.8, 232)
    ss = 4
    nose_hi = Image.new("RGBA", (CANVAS_W * ss, CANVAS_H * ss), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nose_hi)
    nx, ny = NOSE_POS[0] * ss, NOSE_POS[1] * ss
    nd.line([(nx - 0.5 * ss, ny - 2.3 * ss), (nx + 0.5 * ss, ny + 2.2 * ss)], fill=(112, 72, 56, 210), width=int(round(1.15 * ss)))
    nd.ellipse([nx + 0.5 * ss, ny + 0.4 * ss, nx + 2.0 * ss, ny + 2.2 * ss], fill=(228, 174, 150, 145))
    nose = nose_hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)
    return blush, nose


def bbox_of_alpha(im: Image.Image, thresh: int = 8) -> Tuple[int, int, int, int]:
    a = np.array(im.convert("RGBA"))[:, :, 3]
    ys, xs = np.where(a > thresh)
    if len(xs) == 0:
        return (0, 0, 0, 0)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def main() -> None:
    print("[RECON] Loading preserved artwork & source sheets...")
    src_hhd = Image.open("deliverables/01_master_artwork/head_hair_decomposition.jpg").convert("RGB")

    # Load ALL existing 51 layers from deliverables/02_layers_png/ (keeping protected files untouched!)
    with open("deliverables/layer_manifest.json", "r", encoding="utf-8") as f:
        old_manifest = json.load(f)
    layers_store: Dict[str, Image.Image] = {}
    for entry in old_manifest["layers"]:
        nm = entry["name"]
        layers_store[nm] = Image.open(os.path.join(LAYERS_DIR, f"{nm}.png")).convert("RGBA")

    # --- 1. Reconstruct Front Face Base & Angle Keyforms ---
    print("[RECON] Rendering 4x supersampled Ref 00 face base & 2.5D keyforms...")
    face_front = render_face_contour(FACE_CONTOUR_FRONT, outline_start_idx=3, outline_end_idx=15, include_under_chin_shadow=False, bang_shadow_y=194.0, is_profile=0)
    face_3q_l = render_face_contour(FACE_CONTOUR_3Q_LEFT, outline_start_idx=3, outline_end_idx=15, include_under_chin_shadow=False, bang_shadow_y=194.0, is_profile=0)
    face_3q_r = render_face_contour(FACE_CONTOUR_3Q_RIGHT, outline_start_idx=3, outline_end_idx=15, include_under_chin_shadow=False, bang_shadow_y=194.0, is_profile=0)
    face_prof_l = render_face_contour(FACE_CONTOUR_PROFILE_LEFT, outline_start_idx=5, outline_end_idx=17, include_under_chin_shadow=True, bang_shadow_y=194.0, is_profile=-1)
    face_prof_r = render_face_contour(FACE_CONTOUR_PROFILE_RIGHT, outline_start_idx=2, outline_end_idx=14, include_under_chin_shadow=True, bang_shadow_y=194.0, is_profile=1)
    face_pitch_up = render_face_contour(FACE_CONTOUR_PITCH_UP, outline_start_idx=3, outline_end_idx=15, include_under_chin_shadow=True, bang_shadow_y=190.0, is_profile=0)
    face_pitch_dn = render_face_contour(FACE_CONTOUR_PITCH_DOWN, outline_start_idx=3, outline_end_idx=15, include_under_chin_shadow=False, bang_shadow_y=198.0, is_profile=0)

    # Save updated front Head_Face_Base.png
    layers_store["Head_Face_Base"] = face_front
    face_front.save(os.path.join(LAYERS_DIR, "Head_Face_Base.png"))

    # Save keyform PNGs
    keyform_files = {
        "Head_Face_Key_3Q_Left": face_3q_l,
        "Head_Face_Key_3Q_Right": face_3q_r,
        "Head_Face_Key_Profile_Left": face_prof_l,
        "Head_Face_Key_Profile_Right": face_prof_r,
        "Head_Face_Key_Pitch_Up": face_pitch_up,
        "Head_Face_Key_Pitch_Down": face_pitch_dn,
    }

    # --- 2. Cleanly Re-Separate Original Amber & Blue Eye Artwork ---
    print("[RECON] Re-separating original amber/blue eye artwork at Ref 00 coordinates...")
    # Scale matched to Ref 00 iris width / eye_dist ratio
    EYE_SCALE = 0.358
    eye_l_parts = decompose_clean_eye(
        src_hhd, (590, 730, 742, 895),
        iris_cx_abs=676.0, iris_cy_abs=835.5,
        iris_color="amber", target_xy=EYE_L_POS,
        eye_scale=EYE_SCALE, brow_y_shift=3.0,  # Gently lowers brow closer to lash like Ref 00!
    )
    eye_r_parts = decompose_clean_eye(
        src_hhd, (788, 730, 940, 895),
        iris_cx_abs=858.0, iris_cy_abs=835.5,
        iris_color="blue", target_xy=EYE_R_POS,
        eye_scale=EYE_SCALE, brow_y_shift=3.0,
    )
    for k, im in eye_l_parts.items():
        nm = "Head_Eyebrow_Left" if k == "Eyebrow" else f"Head_Eye_Left_{k}"
        layers_store[nm] = im
        im.save(os.path.join(LAYERS_DIR, f"{nm}.png"))
    for k, im in eye_r_parts.items():
        nm = "Head_Eyebrow_Right" if k == "Eyebrow" else f"Head_Eye_Right_{k}"
        layers_store[nm] = im
        im.save(os.path.join(LAYERS_DIR, f"{nm}.png"))

    # --- 3. Profile Eye Keyforms (STRICT Ref 00 Chirality: Left Profile = BLUE, Right Profile = AMBER!) ---
    prof_eye_l = build_profile_eye(eye_r_parts["Iris"], "blue", "left")
    prof_eye_r = build_profile_eye(eye_l_parts["Iris"], "amber", "right")
    keyform_files["Head_Eye_Profile_Left_Blue"] = prof_eye_l
    keyform_files["Head_Eye_Profile_Right_Amber"] = prof_eye_r

    # --- 4. Clean Halo-Free Ears, Profile Ears & Hidden Inner Hair Cap ---
    ear_cap = build_clean_ears_and_hidden_cap(src_hhd)
    for nm in ("Head_Ear_Left", "Head_Ear_Right"):
        layers_store[nm] = ear_cap[nm]
        ear_cap[nm].save(os.path.join(LAYERS_DIR, f"{nm}.png"))
    for nm in ("Head_Ear_Hidden_Profile_Left", "Head_Ear_Hidden_Profile_Right", "Head_Hair_Inner_Cap_Hidden"):
        keyform_files[nm] = ear_cap[nm]

    # --- 5. Updated Soft Blush & Delicate Nose ---
    blush, nose = build_blush_and_nose()
    layers_store["Head_Face_Blush"] = blush
    layers_store["Head_Nose"] = nose
    blush.save(os.path.join(LAYERS_DIR, "Head_Face_Blush.png"))
    nose.save(os.path.join(LAYERS_DIR, "Head_Nose.png"))

    # Save all keyform / hidden PNGs to deliverables/02_layers_png/keyforms/
    for knm, kim in keyform_files.items():
        kim.save(os.path.join(KEYFORMS_DIR, f"{knm}.png"))
    print(f"[RECON] Saved {len(keyform_files)} keyform & hidden artwork PNGs -> {KEYFORMS_DIR}")

    # --- 6. Rebuild Validated Layered Master PSD (includes Head_Face_Keyforms group!) ---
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

    psd.begin_group("Accessory_Bag_Back", visible=True)
    psd.add_layer("Accessory_Bag_Body", layers_store["Accessory_Bag_Body"])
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

    psd.begin_group("Accessory_Bag_Front", visible=True)
    psd.add_layer("Accessory_Bag_Strap_Front", layers_store["Accessory_Bag_Strap_Front"])
    psd.end_group()

    psd.begin_group("Head_Face", visible=True)
    psd.add_layer("Head_Ear_Right", layers_store["Head_Ear_Right"], visible=False)
    psd.add_layer("Head_Ear_Left", layers_store["Head_Ear_Left"], visible=False)
    psd.add_layer("Head_Face_Base", layers_store["Head_Face_Base"])
    psd.add_layer("Head_Face_Blush", layers_store["Head_Face_Blush"], visible=False)
    psd.add_layer("Head_Nose", layers_store["Head_Nose"])
    psd.end_group()

    psd.begin_group("Head_Face_Keyforms", visible=False)
    for knm, kim in keyform_files.items():
        if knm != "Head_Hair_Inner_Cap_Hidden":
            psd.add_layer(knm, kim, visible=False)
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

    psd_path = os.path.join(PSD_DIR, "OHTO_AI_MASTER_LIVE2D.psd")
    psd.save(psd_path)
    validation = validate_psd(psd_path)
    print(f"[PSD] Validated {psd_path}: valid={validation['valid']} layers={validation['layer_count']} bytes={validation['file_bytes']}")

    # --- 7. Rebuild Updated Previews (Front Close-up, Full Body Bag ON/OFF) ---
    def composite_names(names: List[str], bg=(248, 250, 253, 255)) -> Image.Image:
        out = Image.new("RGBA", (CANVAS_W, CANVAS_H), bg)
        for nm in names:
            out.alpha_composite(layers_store[nm])
        return out

    common_base = [
        "Head_Hair_Back_Main", "Head_Hair_Back_Inner_Shadow",
        "Body_Shoe_Right", "Body_Shoe_Left",
        "Body_Leg_Right_Lower", "Body_Leg_Left_Lower",
        "Body_Leg_Right_Thigh", "Body_Leg_Left_Thigh",
        "Clothing_Shorts_Main",
    ]
    upper = [
        "Body_Neck_Base",
        "Body_Hand_Right", "Body_Hand_Left",
        "Clothing_Sleeve_Right", "Clothing_Sleeve_Left",
        "Clothing_Hoodie_Main", "Clothing_Hoodie_Drawstring",
    ]
    # Note: Ears tucked cleanly behind side hair & face base in Front view (matches Ref 00!)
    head_neutral = [
        "Head_Face_Base", "Head_Nose",
        "Head_Eye_Left_Sclera", "Head_Eye_Left_Iris", "Head_Eye_Left_Highlight", "Head_Eye_Left_Lashes", "Head_Eyebrow_Left",
        "Head_Eye_Right_Sclera", "Head_Eye_Right_Iris", "Head_Eye_Right_Highlight", "Head_Eye_Right_Lashes", "Head_Eyebrow_Right",
        "Head_Mouth_Closed",
        "Head_Hair_Side_Right", "Head_Hair_Side_Left", "Head_Hair_Front_Center", "Head_Hair_Clip_Green", "Head_Hair_Ahoge",
    ]
    prev_on = composite_names(common_base + upper + ["Accessory_Bag_Body", "Accessory_Bag_Strap_Front"] + head_neutral)
    prev_off = composite_names(common_base + upper + head_neutral)
    prev_on.save(os.path.join(PREVIEW_DIR, "preview_fullbody_bag_ON.png"))
    prev_off.save(os.path.join(PREVIEW_DIR, "preview_fullbody_bag_OFF.png"))
    prev_on.crop((240, 40, 595, 395)).resize((710, 710), Image.Resampling.LANCZOS).save(
        os.path.join(PREVIEW_DIR, "preview_head_closeup.png")
    )

    # Keyforms QA Inspection Sheet (checkerboard!)
    def make_checker(w, h, s=16):
        im = Image.new("RGBA", (w, h), (235, 238, 245, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, h, s):
            for x in range(0, w, s):
                if ((x // s) + (y // s)) % 2 == 0:
                    d.rectangle([x, y, x + s - 1, y + s - 1], fill=(212, 218, 228, 255))
        return im

    kf_panels = [
        ("Front Base (Ref 00 Matched)", face_front, (320, 115, 515, 305)),
        ("3/4 Left Keyform (-40°)", face_3q_l, (320, 115, 515, 305)),
        ("3/4 Right Keyform (+40°)", face_3q_r, (320, 115, 515, 305)),
        ("Profile Left (-90°, Ref 00)", face_prof_l, (320, 115, 515, 305)),
        ("Profile Right (+90°)", face_prof_r, (320, 115, 515, 305)),
        ("Pitch Up (+25°, Chin Shadow)", face_pitch_up, (320, 115, 515, 305)),
        ("Pitch Down (-25°)", face_pitch_dn, (320, 115, 515, 305)),
        ("Hidden Inner Hair Cap", keyform_files["Head_Hair_Inner_Cap_Hidden"], (305, 100, 530, 305)),
        ("Profile Eye L (BLUE)", keyform_files["Head_Eye_Profile_Left_Blue"], (335, 155, 445, 265)),
        ("Profile Eye R (AMBER)", keyform_files["Head_Eye_Profile_Right_Amber"], (390, 155, 500, 265)),
    ]
    sheet = Image.new("RGBA", (5 * 336 + 24, 2 * 360 + 60), (20, 24, 38, 255))
    sd = ImageDraw.Draw(sheet)
    sd.text((18, 14), "OHTO AI — RECONSTRUCTED FACIAL ANATOMY, ANGLE KEYFORMS & HIDDEN ARTWORK QA SHEET", fill=(245, 201, 34))
    for i, (label, img, cbox) in enumerate(kf_panels):
        col, row = i % 5, i // 5
        px = 14 + col * 336
        py = 46 + row * 356
        tile = make_checker(320, 320)
        sub = img.crop(cbox)
        sub.thumbnail((296, 296), Image.Resampling.LANCZOS)
        tile.alpha_composite(sub, ((320 - sub.width) // 2, (320 - sub.height) // 2))
        sheet.alpha_composite(tile, (px, py))
        sd.rectangle([px, py + 320, px + 320, py + 348], fill=(34, 42, 66, 255))
        sd.text((px + 10, py + 328), label, fill=(240, 244, 255, 255))
    sheet.save(os.path.join(HIDDEN_DIR, "reconstructed_face_keyforms_qa.png"))

    # --- 8. Update layer_manifest.json with exact face/eye anchors & keyform entries ---
    manifest = {
        "character": "Ohto Ai",
        "revision": "round2_facial_anatomy_and_25d_keyforms",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "source_priority": [
            "Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp",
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
            "nose_center": list(NOSE_POS),
            "mouth_center": list(MOUTH_CENTER),
            "face_width_eye_line": 102.0,
            "face_width_cheek_line": 96.0,
            "face_width_mouth_line": 87.0,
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

    # Print exact eye & brow bboxes for verification
    print("\n[VERIFY] Updated Eye & Face BBoxes:")
    for nm in (
        "Head_Face_Base", "Head_Nose", "Head_Ear_Left", "Head_Ear_Right",
        "Head_Eye_Left_Sclera", "Head_Eye_Left_Iris", "Head_Eye_Left_Lashes", "Head_Eyebrow_Left",
        "Head_Eye_Right_Sclera", "Head_Eye_Right_Iris", "Head_Eye_Right_Lashes", "Head_Eyebrow_Right",
    ):
        print(f"  {nm:26s} bbox={bbox_of_alpha(layers_store[nm])}")
    print("[DONE] Reconstruction complete!")


if __name__ == "__main__":
    main()
