"""Decompose Ohto Ai master artwork into 50+ clean Live2D-ready RGBA PNG layers
with hidden-artwork / occlusion reconstruction, unified canvas alignment,
and genuine layered PSD export.

Canvas coordinate system: 832 x 1248 (aligned to base_fullbody_nobag.jpg).
All head/hair/eye/mouth layers are aligned seamlessly from the high-resolution
head_hair_decomposition.jpg and expression_mouth_bag_sheet.jpg sources.
"""
from __future__ import annotations

import json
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
HIDDEN_DIR = os.path.join(OUT_DIR, "03_hidden_artwork_qa")
EXPR_DIR = os.path.join(OUT_DIR, "04_expressions")
MOUTH_DIR = os.path.join(OUT_DIR, "05_mouth_shapes")
PSD_DIR = os.path.join(OUT_DIR, "06_psd_master")
PREVIEW_DIR = os.path.join(OUT_DIR, "07_previews")

for d in (LAYERS_DIR, HIDDEN_DIR, EXPR_DIR, MOUTH_DIR, PSD_DIR, PREVIEW_DIR):
    os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------------------
# Color unmixing & clean white-background flood-fill matting
# ---------------------------------------------------------------------------

def flood_bg_alpha(
    img_rgb: Image.Image,
    white_thresh: int = 236,
    sat_thresh: int = 22,
    extra_seeds: List[Tuple[int, int]] | None = None,
    feather_px: float = 1.0,
) -> Image.Image:
    """Remove exterior white background via flood-fill, preserving interior whites
    (eye sclera, highlights, socks, sneakers) and unmixing edge halos.
    """
    arr = np.array(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    cmax = arr.max(axis=2)
    cmin = arr.min(axis=2)
    is_bg_cand = (cmin >= white_thresh) & ((cmax - cmin) <= sat_thresh)

    # Flood-fill from all border pixels + any extra interior hollow seeds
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
    if extra_seeds:
        for sx, sy in extra_seeds:
            if 0 <= sx < w and 0 <= sy < h and is_bg_cand[sy, sx] and not visited[sy, sx]:
                visited[sy, sx] = True; q.append((sy, sx))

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
    # Edge band adjacent to background for clean color unmixing (removes white halo)
    edge = ndimage.binary_dilation(visited, iterations=2) & fg
    alpha = fg.astype(np.float32)

    # Compute soft alpha for near-white pixels touching the background
    dist_white = np.sqrt(np.sum((255.0 - arr) ** 2, axis=2)) / (np.sqrt(3) * 255.0)
    edge_soft = np.clip(dist_white / 0.16, 0.0, 1.0)
    bright_edge = edge & (cmin > 175) & ((cmax - cmin) < 40)
    alpha[bright_edge] = edge_soft[bright_edge]

    # Color unmixing on semi-transparent boundary pixels
    rgb_out = arr.copy()
    unmix = bright_edge & (alpha > 0.05) & (alpha < 0.99)
    a3 = alpha[unmix, None]
    rgb_out[unmix] = np.clip((arr[unmix] - (1.0 - a3) * 255.0) / a3, 0, 255)

    if feather_px > 0:
        alpha_img = Image.fromarray((alpha * 255).astype(np.uint8), "L")
        # Very gentle anti-alias only on outer edge
        alpha_arr = np.array(alpha_img.filter(ImageFilter.GaussianBlur(radius=feather_px * 0.45)), dtype=np.float32) / 255.0
        # Keep strictly opaque core solid
        core = ndimage.binary_erosion(fg, iterations=2)
        alpha_arr[core] = 1.0
        alpha_arr[visited] = 0.0
        alpha = alpha_arr

    rgba = np.dstack([np.clip(rgb_out, 0, 255).astype(np.uint8), np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def remove_skin_bg_mouth(img_rgb: Image.Image, tol: float = 18.0) -> Image.Image:
    """Remove flat peach skin rectangle surrounding isolated mouth vowel shape."""
    arr = np.array(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    # Sample background skin from corners
    corners = np.vstack([
        arr[:8, :8].reshape(-1, 3),
        arr[:8, -8:].reshape(-1, 3),
        arr[-8:, :8].reshape(-1, 3),
        arr[-8:, -8:].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.sqrt(np.sum((arr - bg) ** 2, axis=2))
    is_bg = dist < tol

    # Also ignore tiny lower-lip chin shadow directly underneath? Keep strong shadows
    # Flood from outer edges so white teeth inside remain 100% intact!
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg[0, x]:
            visited[0, x] = True; q.append((0, x))
        if is_bg[h - 1, x]:
            visited[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_bg[y, 0] and not visited[y, 0]:
            visited[y, 0] = True; q.append((y, 0))
        if is_bg[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True; q.append((y, w - 1))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    fg = ~visited
    # Smooth anti-aliased edge transition from skin to mouth outline
    edge = ndimage.binary_dilation(visited, iterations=2) & fg
    alpha = fg.astype(np.float32)
    alpha[edge] = np.clip((dist[edge] - (tol * 0.5)) / (tol * 1.1), 0.0, 1.0)
    rgba = np.dstack([arr.astype(np.uint8), np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def poly_mask(size: Tuple[int, int], pts: List[Tuple[float, float]], feather: float = 0.0) -> np.ndarray:
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.polygon(pts, fill=255)
    if feather > 0:
        m = m.filter(ImageFilter.GaussianBlur(radius=feather))
    return np.array(m, dtype=np.float32) / 255.0


def apply_mask(rgba: Image.Image, mask: np.ndarray) -> Image.Image:
    arr = np.array(rgba.convert("RGBA"), dtype=np.float32)
    arr[:, :, 3] *= mask
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def place_on_canvas(img: Image.Image, cx: float, cy: float, scale: float = 1.0, anchor: str = "center") -> Image.Image:
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    if anchor == "center":
        x0 = int(round(cx - nw / 2))
        y0 = int(round(cy - nh / 2))
    elif anchor == "topleft":
        x0 = int(round(cx))
        y0 = int(round(cy))
    elif anchor == "topcenter":
        x0 = int(round(cx - nw / 2))
        y0 = int(round(cy))
    elif anchor == "bottomcenter":
        x0 = int(round(cx - nw / 2))
        y0 = int(round(cy - nh))
    else:
        x0, y0 = int(round(cx)), int(round(cy))
    canvas.alpha_composite(resized, dest=(max(-nw, x0), max(-nh, y0)))
    return canvas


def bbox_of_alpha(im: Image.Image, thresh: int = 8) -> Tuple[int, int, int, int]:
    a = np.array(im.convert("RGBA"))[:, :, 3]
    ys, xs = np.where(a > thresh)
    if len(xs) == 0:
        return (0, 0, 0, 0)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def save_layer(name: str, im: Image.Image, layers_store: Dict[str, Image.Image], subdir: str = LAYERS_DIR) -> None:
    layers_store[name] = im
    im.save(os.path.join(subdir, f"{name}.png"))


# ---------------------------------------------------------------------------
# Decomposition: High-Res Head, Hair, Eyes, Brows, Mouth, Bag
# ---------------------------------------------------------------------------

def extract_head_hair_parts(layers_store: Dict[str, Image.Image]) -> dict:
    """Extract ultra-crisp head/hair/eye layers from head_hair_decomposition.jpg
    and align them onto the 832x1248 full-body master canvas.
    """
    src = Image.open("deliverables/01_master_artwork/head_hair_decomposition.jpg").convert("RGB")
    base = Image.open("deliverables/01_master_artwork/base_fullbody_nobag.jpg").convert("RGB")
    base_rgba = flood_bg_alpha(base, white_thresh=238, sat_thresh=20)

    # Exact landmark coordinates measured from grid_base_head_zoom.png and grid_eyes_zoom.png
    # (avoids color-threshold false positives from green hair clip and navy side hair)
    base_l_eye = (386.0, 211.0)   # viewer's left = character's right = AMBER eye
    base_r_eye = (449.0, 211.0)   # viewer's right = character's left = BLUE eye
    base_eye_mid_x = 417.5
    base_eye_mid_y = 211.0
    base_eye_dist = 63.0
    HEAD_CX = 417.5
    BASE_CHIN_Y = 278.0

    # Measure bald head in head_hair_decomposition.jpg top-left (crop offset 60, 60)
    bald_crop = src.crop((60, 60, 450, 540))
    bald_rgba = flood_bg_alpha(bald_crop, white_thresh=234, sat_thresh=22, feather_px=0.6)
    ba = np.array(bald_rgba)
    chin_band = ba[350:390, 185:208]
    lum = chin_band[:, :, :3].mean(axis=2)
    dark_rows = np.where((lum < 120) & (chin_band[:, :, 3] > 128))[0]
    bald_chin_y = 350 + int(np.median(dark_rows)) if len(dark_rows) else 366
    bald_cx = 195.0
    temple_xs = np.where(ba[210, :, 3] > 128)[0]
    bald_head_w = float(temple_xs.max() - temple_xs.min())
    HEAD_SCALE = 110.0 / bald_head_w

    print(f"[align] base chin_y={BASE_CHIN_Y:.1f}, eye_mid=({base_eye_mid_x:.1f},{base_eye_mid_y:.1f}), eye_dist={base_eye_dist:.1f}, bald_head_w={bald_head_w:.1f}, scale={HEAD_SCALE:.4f}")

    # Anchor math: bald chin at (bald_cx, bald_chin_y) maps to (HEAD_CX, BASE_CHIN_Y)
    bald_top_x = HEAD_CX - bald_cx * HEAD_SCALE
    bald_top_y = BASE_CHIN_Y - bald_chin_y * HEAD_SCALE

    # Separate ears cleanly from bald head base
    bw, bh = bald_rgba.size
    ear_l_mask = poly_mask((bw, bh), [(0, 195), (90, 200), (96, 260), (92, 310), (0, 315)], feather=1.0)
    ear_r_mask = poly_mask((bw, bh), [(300, 200), (bw, 195), (bw, 315), (298, 310), (294, 260)], feather=1.0)
    ear_l_crop = apply_mask(bald_rgba, ear_l_mask)
    ear_r_crop = apply_mask(bald_rgba, ear_r_mask)
    head_ear_left = place_on_canvas(ear_l_crop, bald_top_x, bald_top_y, HEAD_SCALE, anchor="topleft")
    head_ear_right = place_on_canvas(ear_r_crop, bald_top_x, bald_top_y, HEAD_SCALE, anchor="topleft")

    # Separate neck from bald head base + extend downward cleanly behind hoodie collar (no pale seam ticks!)
    neck_mask = poly_mask((bw, bh), [(0, 342), (bw, 342), (bw, bh), (0, bh)], feather=0.6)
    neck_crop = apply_mask(bald_rgba, neck_mask)
    nd = ImageDraw.Draw(neck_crop)
    # Tapered hidden neck extension tucked cleanly behind chin/jawline + extended lower collar fill
    nd.polygon([(164, 304), (226, 304), (233, 355), (157, 355)], fill=(240, 196, 172, 255))
    nd.polygon([(156, 355), (234, 355), (255, 445), (135, 445)], fill=(254, 226, 203, 255))
    neck_crop.alpha_composite(apply_mask(bald_rgba, poly_mask((bw, bh), [(0, 354), (bw, 354), (bw, bh), (0, bh)], feather=0.5)))
    body_neck_base = place_on_canvas(neck_crop, bald_top_x, bald_top_y, HEAD_SCALE, anchor="topleft")

    # Clean face base (ears removed from silhouette sides, neck cut cleanly along jawline)
    face_oval_mask = np.ones((bh, bw), dtype=np.float32)
    face_oval_mask *= (1.0 - poly_mask((bw, bh), [(0, 198), (79, 200), (88, 298), (0, 312)], feather=1.0))
    face_oval_mask *= (1.0 - poly_mask((bw, bh), [(311, 200), (bw, 198), (bw, 312), (302, 298)], feather=1.0))
    face_oval_mask[370:, :] = 0.0
    jaw_cut = poly_mask((bw, bh), [(0, 305), (90, 305), (145, 345), (195, 370), (245, 345), (300, 305), (bw, 305), (bw, bh), (0, bh)], feather=0.8)
    face_oval_mask *= (1.0 - jaw_cut)
    # Slightly trim top skull dome so hair crown always covers it completely with generous margin
    face_oval_mask *= (1.0 - poly_mask((bw, bh), [(0, 0), (bw, 0), (bw, 55), (0, 55)], feather=3.0))
    face_crop = apply_mask(bald_rgba, np.clip(face_oval_mask, 0, 1))
    head_face_base = place_on_canvas(face_crop, bald_top_x, bald_top_y, HEAD_SCALE, anchor="topleft")

    # Subtle soft cheek blush overlay aligned to face
    blush = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    bl_d = ImageDraw.Draw(blush)
    bl_d.ellipse([base_l_eye[0] - 20, base_l_eye[1] + 20, base_l_eye[0] + 14, base_l_eye[1] + 34], fill=(248, 138, 132, 135))
    bl_d.ellipse([base_r_eye[0] - 14, base_r_eye[1] + 20, base_r_eye[0] + 20, base_r_eye[1] + 34], fill=(248, 138, 132, 135))
    blush = blush.filter(ImageFilter.GaussianBlur(radius=6.0))

    # --- Nose (subtle vertical tick from Ref 00 at x=418, y=232) ---
    nose = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    nd2 = ImageDraw.Draw(nose)
    nx, ny = 418.0, 232.0
    nd2.line([(nx - 0.8, ny - 2.5), (nx + 0.5, ny + 2.5)], fill=(96, 62, 50, 200), width=1)
    nd2.ellipse([nx + 0.8, ny + 1.0, nx + 2.0, ny + 2.2], fill=(230, 178, 152, 140))

    # --- Front & Side Hair (from top-right of head_hair_decomposition.jpg) ---
    fhair_crop = src.crop((510, 50, 990, 470))
    fhair_rgba = flood_bg_alpha(fhair_crop, white_thresh=232, sat_thresh=22, extra_seeds=[(240, 270), (240, 380)], feather_px=0.5)
    # Match exact silhouette of base_fullbody_nobag.jpg:
    # Crown top of hair = y=109 (in crop, crown starts at y=23), face hollow center x=241 -> 417.5
    # Width of bob hair ≈ 186 px (325..510), crop hair width ≈ 429 px -> scale = 0.452
    FHAIR_SCALE = 0.456
    fh_top_x = HEAD_CX - 241.0 * FHAIR_SCALE
    fh_top_y = 109.0 - 23.0 * FHAIR_SCALE  # ≈ 98.5 -> crown lands cleanly on y=109!

    # --- Isolate Green Triangle Hair Clip ---
    fh_arr = np.array(fhair_rgba)
    fh_h, fh_w, _ = fh_arr.shape
    r, g, b, a = fh_arr[:, :, 0].astype(int), fh_arr[:, :, 1].astype(int), fh_arr[:, :, 2].astype(int), fh_arr[:, :, 3]
    # Bright lime green clip pixels + thin surrounding outline
    is_green = (a > 128) & (g > r + 12) & (g > b + 45) & (g > 110)
    # Expand slightly to include its crisp dark triangular outline
    # Only keep pixels in clip ROI (x: 100..215, y: 145..240)
    clip_roi = np.zeros_like(is_green)
    clip_roi[140:240, 100:215] = True
    green_in_roi = is_green & clip_roi
    clip_mask_bool = ndimage.binary_dilation(green_in_roi, iterations=3) & (a > 80)
    # Close tiny interior hole of triangle border cleanly so inner dark bar matches original
    clip_mask_bool = ndimage.binary_fill_holes(clip_mask_bool)
    # Restore hollow center inside triangle!
    # The hollow interior is dark navy hair inside the green loop; erode green slightly -> find hole inside green
    green_filled = ndimage.binary_fill_holes(ndimage.binary_dilation(green_in_roi, iterations=2))
    inner_hole = green_filled & (~ndimage.binary_dilation(green_in_roi, iterations=1))
    # Keep dark outline around inner hole, make interior hollow transparent for clip layer
    clip_hollow = inner_hole & (~ndimage.binary_dilation(green_in_roi, iterations=2))
    # Wait: erode inner_hole slightly so inner black border stays on clip!
    clip_alpha_mask = (clip_mask_bool & (~ndimage.binary_erosion(inner_hole, iterations=2))).astype(np.float32)

    clip_crop_arr = fh_arr.copy()
    clip_crop_arr[:, :, 3] = (clip_crop_arr[:, :, 3].astype(np.float32) * clip_alpha_mask).astype(np.uint8)
    head_hair_clip = place_on_canvas(Image.fromarray(clip_crop_arr, "RGBA"), fh_top_x, fh_top_y, FHAIR_SCALE, anchor="topleft")

    # Fill navy hair underneath clip on the front hair layer (HIDDEN ARTWORK so moving clip leaves ZERO hole!)
    fhair_no_clip_arr = fh_arr.copy()
    ys_c, xs_c = np.where(green_in_roi)
    if len(xs_c):
        # Sample median navy hair color nearby
        navy_sample = fh_arr[120:155, 130:200]
        navy_col = np.median(navy_sample[navy_sample[:, :, 3] > 200][:, :3], axis=0).astype(np.uint8)
        fill_zone = ndimage.binary_dilation(green_in_roi, iterations=1)
        fhair_no_clip_arr[fill_zone, :3] = navy_col
        fhair_no_clip_arr[fill_zone, 3] = 255

    # Also clean any stray anti-alias white specks left along edges inside fhair_no_clip
    # by tightening alpha > 0 pixels with low brightness check inside inner hair
    fh_nc_arr = fhair_no_clip_arr.copy()
    fh_nc_lum = fh_nc_arr[:, :, :3].mean(axis=2)
    # Remove semi-transparent white fringe pixels touching transparent inner cutouts
    bad_fringe = (fh_nc_arr[:, :, 3] < 230) & (fh_nc_lum > 180)
    fh_nc_arr[bad_fringe, 3] = 0
    fhair_no_clip = Image.fromarray(fh_nc_arr, "RGBA")

    # Split Front Hair into: Left Side Hair, Right Side Hair, and Central Bangs!
    # Keep generous overlap behind Center Bangs + open window around BOTH eyes & outer lash wings!
    side_l_overlap = poly_mask((fh_w, fh_h), [(0, 0), (154, 0), (145, 175), (128, 255), (168, fh_h), (0, fh_h)], feather=2.5)
    side_r_overlap = poly_mask((fh_w, fh_h), [(328, 0), (fh_w, 0), (fh_w, fh_h), (312, fh_h), (344, 255), (334, 175)], feather=2.5)
    center_overlap = poly_mask((fh_w, fh_h), [(90, 0), (390, 0), (376, 170), (332, 204), (148, 204), (104, 170)], feather=3.5)

    # Also build seamless combined front hair without feather seam for reference preview
    head_hair_side_left = place_on_canvas(apply_mask(fhair_no_clip, side_l_overlap), fh_top_x, fh_top_y, FHAIR_SCALE, anchor="topleft")
    head_hair_side_right = place_on_canvas(apply_mask(fhair_no_clip, side_r_overlap), fh_top_x, fh_top_y, FHAIR_SCALE, anchor="topleft")
    head_hair_front_center = place_on_canvas(apply_mask(fhair_no_clip, center_overlap), fh_top_x, fh_top_y, FHAIR_SCALE, anchor="topleft")

    # --- Back Hair Mass (bottom-left of head_hair_decomposition.jpg) ---
    bhair_crop = src.crop((20, 560, 510, 995))
    bhair_rgba = flood_bg_alpha(bhair_crop, white_thresh=232, sat_thresh=22, feather_px=0.5)
    BHAIR_SCALE = 0.452
    bh_top_x = HEAD_CX - 242.0 * BHAIR_SCALE
    bh_top_y = fh_top_y + 4.0
    head_hair_back_main = place_on_canvas(bhair_rgba, bh_top_x, bh_top_y, BHAIR_SCALE, anchor="topleft")

    # Split feathered left/right rear hair locks for secondary sway physics!
    bh_w, bh_h = bhair_rgba.size
    bhl_mask = poly_mask((bh_w, bh_h), [(0, 120), (190, 120), (220, bh_h), (0, bh_h)], feather=10.0)
    bhr_mask = poly_mask((bh_w, bh_h), [(300, 120), (bh_w, 120), (bh_w, bh_h), (270, bh_h)], feather=10.0)
    head_hair_back_left = place_on_canvas(apply_mask(bhair_rgba, bhl_mask), bh_top_x, bh_top_y, BHAIR_SCALE, anchor="topleft")
    head_hair_back_right = place_on_canvas(apply_mask(bhair_rgba, bhr_mask), bh_top_x, bh_top_y, BHAIR_SCALE, anchor="topleft")

    # Subtle darker inner rear hair shadow behind neck
    in_sh = np.array(head_hair_back_main, dtype=np.float32)
    in_sh[:, :, 0] *= 0.55; in_sh[:, :, 1] *= 0.55; in_sh[:, :, 2] *= 0.65
    in_sh_m = poly_mask((CANVAS_W, CANVAS_H), [(HEAD_CX - 65, BASE_CHIN_Y - 35), (HEAD_CX + 65, BASE_CHIN_Y - 35), (HEAD_CX + 85, BASE_CHIN_Y + 42), (HEAD_CX - 85, BASE_CHIN_Y + 42)], feather=12.0)
    in_sh[:, :, 3] *= in_sh_m * 0.65
    head_hair_back_inner_shadow = Image.fromarray(np.clip(in_sh, 0, 255).astype(np.uint8), "RGBA")

    # --- Ahoge (bottom-right upper of head_hair_decomposition.jpg) ---
    ahoge_crop = src.crop((695, 565, 900, 725))
    ahoge_rgba = flood_bg_alpha(ahoge_crop, white_thresh=232, sat_thresh=22, feather_px=0.5)
    # Trim tightly so bottom root plants directly into hair crown!
    ab0, ab1, ab2, ab3 = bbox_of_alpha(ahoge_rgba)
    ahoge_tight = ahoge_rgba.crop((ab0, ab1, ab2, ab3))
    AHOGE_SCALE = 0.34
    head_hair_ahoge = place_on_canvas(ahoge_tight, HEAD_CX + 18, 121.0, AHOGE_SCALE, anchor="bottomcenter")

    # --- Eyes & Eyebrows Decomposition (exact scale 63 / 180 = 0.350) ---
    eye_scale = 0.365

    def decompose_single_eye(crop_box: Tuple[int, int, int, int], iris_color: str, target_xy: Tuple[float, float], prefix: str):
        ec = src.crop(crop_box)
        e_rgba = flood_bg_alpha(ec, white_thresh=236, sat_thresh=22)
        ew, eh = e_rgba.size
        earr = np.array(e_rgba)
        # Separate brow (top region y < 44) from eye socket (y >= 44)
        brow_mask = np.zeros((eh, ew), dtype=np.float32)
        brow_mask[:46, :] = 1.0
        brow_crop = apply_mask(e_rgba, brow_mask)

        eye_mask = np.zeros((eh, ew), dtype=np.float32)
        eye_mask[44:, :] = 1.0
        eye_crop = apply_mask(e_rgba, eye_mask)

        # Inside eye_crop, separate:
        #   - Iris + Pupil (colored + dark core inside ellipse centered on iris)
        #   - Highlight (pure bright white circular spots inside iris)
        #   - Sclera (clean white oval behind iris)
        #   - Lashes (dark upper & lower lash arcs)
        ea = np.array(eye_crop)
        rr, gg, bb, aa = ea[:, :, 0].astype(int), ea[:, :, 1].astype(int), ea[:, :, 2].astype(int), ea[:, :, 3]

        # Exact measured iris center & radii inside each crop (from grid_eyes_zoom.png)
        # crop_box Left=(590,730,742,895): amber iris center ≈ (88, 108)
        # crop_box Right=(788,730,940,895): blue iris center ≈ (70, 108)
        if iris_color == "amber":
            icx, icy = 88.0, 108.0
        else:
            icx, icy = 70.0, 108.0
        irx, iry = 26.5, 31.5
        yy, xx = np.mgrid[:eh, :ew]
        iris_ell = ((xx - icx) / (irx + 2.5)) ** 2 + ((yy - (icy - 2.0)) / (iry + 4.5)) ** 2 <= 1.0

        inner_core = ((xx - icx) / (irx * 0.62)) ** 2 + ((yy - (icy - 1.0)) / (iry * 0.62)) ** 2 <= 1.0
        lum = (rr + gg + bb) / 3.0
        is_dark_lash = (aa > 120) & (lum < 78) & (~inner_core)
        is_crease = (aa > 90) & (yy < icy - iry * 0.55) & (rr > 165) & (gg > 115) & (bb < 185) & (~iris_ell)
        lashes_bool = is_dark_lash | is_crease
        is_hl = (aa > 180) & iris_ell & (rr > 222) & (gg > 222) & (bb > 222)

        # Build crisp clean Sclera ellipse behind iris (no holes when iris moves!)
        sclera_img = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sclera_img)
        sd.ellipse([icx - irx * 1.56, icy - iry * 0.96, icx + irx * 1.56, icy + iry * 0.96], fill=(252, 249, 247, 255))
        sd.ellipse([icx - irx * 1.56, icy - iry * 0.98, icx + irx * 1.56, icy - iry * 0.25], fill=(216, 212, 228, 255))
        sd.ellipse([icx - irx * 1.50, icy - iry * 0.68, icx + irx * 1.50, icy + iry * 0.92], fill=(252, 249, 247, 255))
        sclera_img = sclera_img.filter(ImageFilter.GaussianBlur(radius=0.6))

        # Build Iris layer (cleanly filled without highlights baked in!)
        iris_arr = ea.copy()
        iris_keep = iris_ell & (aa > 80) & (~is_hl) & (~(is_dark_lash & (yy < icy - iry * 0.6)))
        iris_arr[:, :, 3] = np.where(iris_keep, 255, 0).astype(np.uint8)
        # Reconstruct solid color under highlight spot so highlight slides independently
        if np.any(is_hl):
            hl_dil = ndimage.binary_dilation(is_hl, iterations=1)
            # Sample dark upper/mid iris color nearby
            dark_iris_col = np.array([25, 20, 28], dtype=np.uint8) if iris_color == "amber" else np.array([22, 34, 72], dtype=np.uint8)
            iris_arr[hl_dil & iris_ell, :3] = dark_iris_col
            iris_arr[hl_dil & iris_ell, 3] = 255
        # Soft oval alpha edge on iris
        iris_img = Image.fromarray(iris_arr, "RGBA")

        # Build Highlight layer
        hl_arr = np.zeros_like(ea)
        hl_bool = ndimage.binary_dilation(is_hl, iterations=1) & (aa > 120)
        hl_arr[hl_bool] = ea[hl_bool]
        hl_arr[hl_bool, 3] = 255
        hl_img = Image.fromarray(hl_arr, "RGBA")

        # Build Lashes layer
        lash_arr = np.zeros_like(ea)
        lash_dil = lashes_bool
        lash_arr[lash_dil] = ea[lash_dil]
        lash_img = Image.fromarray(lash_arr, "RGBA")

        # Build Closed Eyelid curve (for blink / happy / wink) matching Ref 00 style!
        closed_img = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
        cd = ImageDraw.Draw(closed_img)
        # Smooth downward-curved thick dark lash arc
        cx_i, cy_i = icx, icy + 3.0
        pts = []
        for t in np.linspace(-1.0, 1.0, 25):
            px = cx_i + t * irx * 1.45
            py = cy_i - (1.0 - t * t) * iry * 0.22
            pts.append((px, py))
        cd.line(pts, fill=(14, 14, 24, 255), width=9, joint="curve")
        # Slight upward happy outer wing
        if iris_color == "amber":
            cd.line([(cx_i - irx * 1.38, cy_i + 1), (cx_i - irx * 1.68, cy_i - 6)], fill=(14, 14, 24, 255), width=5)
        else:
            cd.line([(cx_i + irx * 1.38, cy_i + 1), (cx_i + irx * 1.68, cy_i - 6)], fill=(14, 14, 24, 255), width=5)

        # Anchor using iris center mapped directly to base eye center!
        tx = target_xy[0] - icx * eye_scale
        ty = target_xy[1] - icy * eye_scale

        save_layer(f"{prefix}_Sclera", place_on_canvas(sclera_img, tx, ty, eye_scale, anchor="topleft"), layers_store)
        save_layer(f"{prefix}_Iris", place_on_canvas(iris_img, tx, ty, eye_scale, anchor="topleft"), layers_store)
        save_layer(f"{prefix}_Highlight", place_on_canvas(hl_img, tx, ty, eye_scale, anchor="topleft"), layers_store)
        save_layer(f"{prefix}_Lashes", place_on_canvas(lash_img, tx, ty, eye_scale, anchor="topleft"), layers_store)
        save_layer(f"{prefix}_Closed", place_on_canvas(closed_img, tx, ty, eye_scale, anchor="topleft"), layers_store)
        save_layer(f"{prefix.replace('_Eye_', '_Eyebrow_')}", place_on_canvas(brow_crop, tx, ty, eye_scale, anchor="topleft"), layers_store)

    decompose_single_eye((590, 730, 742, 895), "amber", base_l_eye, "Head_Eye_Left")
    decompose_single_eye((788, 730, 940, 895), "blue", base_r_eye, "Head_Eye_Right")

    # Save head/hair layers
    save_layer("Head_Hair_Back_Main", head_hair_back_main, layers_store)
    save_layer("Head_Hair_Back_Left", head_hair_back_left, layers_store)
    save_layer("Head_Hair_Back_Right", head_hair_back_right, layers_store)
    save_layer("Head_Hair_Back_Inner_Shadow", head_hair_back_inner_shadow, layers_store)
    save_layer("Head_Ear_Left", head_ear_left, layers_store)
    save_layer("Head_Ear_Right", head_ear_right, layers_store)
    save_layer("Body_Neck_Base", body_neck_base, layers_store)
    save_layer("Head_Face_Base", head_face_base, layers_store)
    save_layer("Head_Face_Blush", blush, layers_store)
    save_layer("Head_Nose", nose, layers_store)
    save_layer("Head_Hair_Side_Left", head_hair_side_left, layers_store)
    save_layer("Head_Hair_Side_Right", head_hair_side_right, layers_store)
    save_layer("Head_Hair_Front_Center", head_hair_front_center, layers_store)
    save_layer("Head_Hair_Clip_Green", head_hair_clip, layers_store)
    save_layer("Head_Hair_Ahoge", head_hair_ahoge, layers_store)

    return {
        "head_cx": HEAD_CX,
        "chin_y": BASE_CHIN_Y,
        "eye_mid_x": base_eye_mid_x,
        "eye_mid_y": base_eye_mid_y,
        "left_eye": base_l_eye,
        "right_eye": base_r_eye,
        "mouth_center": (HEAD_CX, BASE_CHIN_Y - 22.0),
        "head_scale": HEAD_SCALE,
        "fh_top_y": fh_top_y,
    }


# ---------------------------------------------------------------------------
# Decomposition: Mouth Vowel Shapes & Expression Cutouts
# ---------------------------------------------------------------------------

def extract_mouth_and_expressions(layers_store: Dict[str, Image.Image], head_meta: dict) -> None:
    expr_src = Image.open("deliverables/01_master_artwork/expression_mouth_bag_sheet.jpg").convert("RGB")
    mx, my = head_meta["mouth_center"]

    # Mouth crops from expression_mouth_bag_sheet.jpg (middle row y: 404..549)
    vowel_boxes = {
        "A": (87, 404, 240, 549),
        "I": (293, 404, 446, 549),
        "U": (499, 404, 652, 549),
        "E": (705, 404, 858, 549),
        "O": (911, 404, 1064, 549),
    }
    for v, box in vowel_boxes.items():
        raw_m = expr_src.crop(box)
        # Save clean square reference swatch too
        raw_m.save(os.path.join(MOUTH_DIR, f"swatch_mouth_{v}.png"))
        m_rgba = remove_skin_bg_mouth(raw_m, tol=16.5)
        m_rgba.save(os.path.join(MOUTH_DIR, f"mouth_isolated_{v}.png"))
        # Scale proportionally to Ohto Ai's delicate anime face
        v_scale = 0.28 if v in ("A", "O") else (0.26 if v == "E" else (0.24 if v == "I" else 0.23))
        placed = place_on_canvas(m_rgba, mx, my + 2.0, v_scale, anchor="center")
        save_layer(f"Head_Mouth_{v}", placed, layers_store)

    # Neutral Closed mouth (delicate minimal Ref 00 curved flat line at y=253)
    m_closed = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(m_closed)
    d.arc([mx - 9.0, my - 3.5, mx + 9.0, my + 2.5], start=18, end=162, fill=(32, 24, 34, 215), width=2)
    save_layer("Head_Mouth_Closed", m_closed, layers_store)

    # Happy smile mouth (gentle curved open smile)
    m_happy = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(m_happy)
    dh.pieslice([mx - 12, my - 9, mx + 12, my + 11], start=0, end=180, fill=(185, 86, 86, 255), outline=(22, 18, 26, 255), width=2)
    dh.pieslice([mx - 9, my - 1, mx + 9, my + 10], start=10, end=170, fill=(238, 134, 132, 255))
    dh.line([(mx - 12, my + 1), (mx + 12, my + 1)], fill=(22, 18, 26, 255), width=2)
    save_layer("Head_Mouth_Happy", m_happy, layers_store)

    # Sad / Angry downward frown mouth
    m_sad = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(m_sad)
    ds.arc([mx - 8, my - 1, mx + 8, my + 9], start=200, end=340, fill=(22, 18, 26, 240), width=2)
    save_layer("Head_Mouth_Sad", m_sad, layers_store)

    # Also save transparent full-head cutouts of Surprised, Sad, Angry, Sleepy in 04_expressions/
    expr_boxes = {
        "expression_head_surprised": (18, 28, 300, 380),
        "expression_head_sad": (294, 42, 574, 380),
        "expression_head_angry": (570, 42, 848, 380),
        "expression_head_sleepy": (846, 36, 1126, 380),
    }
    for ename, box in expr_boxes.items():
        ec = expr_src.crop(box)
        e_rgba = flood_bg_alpha(ec, white_thresh=236, sat_thresh=22)
        e_rgba.save(os.path.join(EXPR_DIR, f"{ename}.png"))


# ---------------------------------------------------------------------------
# Decomposition: Body, Hoodie, Arms, Hands, Shorts, Legs, Shoes & Hidden Art
# ---------------------------------------------------------------------------

def extract_body_and_clothing(layers_store: Dict[str, Image.Image]) -> None:
    base = Image.open("deliverables/01_master_artwork/base_fullbody_nobag.jpg").convert("RGB")
    base_rgba = flood_bg_alpha(base, white_thresh=238, sat_thresh=20)
    w, h = CANVAS_W, CANVAS_H

    # Colors sampled directly from Ref 00 / base_fullbody_nobag.jpg
    SKIN_BASE = (254, 226, 203, 255)
    SKIN_SHAD = (233, 186, 162, 255)
    YELLOW_BASE = (253, 226, 30, 255)
    YELLOW_SHAD = (224, 188, 28, 255)
    SHORTS_NAVY = (14, 20, 68, 255)

    # 1. Left Sleeve (viewer's left: x ~ 195..325, y ~ 310..668)
    sl_l_mask = poly_mask((w, h), [
        (170, 320), (318, 305), (312, 420), (294, 520), (290, 635), (228, 675), (170, 665)
    ], feather=1.0)
    sl_l_real = apply_mask(base_rgba, sl_l_mask)
    sl_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sl_l_d = ImageDraw.Draw(sl_l)
    # Hidden yellow shoulder overlap tucked strictly BEHIND hoodie torso silhouette (no football shoulder bulge!)
    sl_l_d.ellipse([296, 328, 338, 412], fill=YELLOW_BASE)
    sl_l_d.ellipse([240, 608, 272, 632], fill=YELLOW_SHAD)
    sl_l.alpha_composite(sl_l_real)
    save_layer("Clothing_Sleeve_Left", sl_l, layers_store)

    # 2. Right Sleeve (viewer's right: x ~ 515..645, y ~ 310..668)
    sl_r_mask = poly_mask((w, h), [
        (514, 305), (662, 320), (662, 665), (604, 675), (542, 635), (538, 520), (520, 420)
    ], feather=1.0)
    sl_r_real = apply_mask(base_rgba, sl_r_mask)
    sl_r = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sl_r_d = ImageDraw.Draw(sl_r)
    sl_r_d.ellipse([494, 328, 536, 412], fill=YELLOW_BASE)
    sl_r_d.ellipse([560, 608, 592, 632], fill=YELLOW_SHAD)
    sl_r.alpha_composite(sl_r_real)
    save_layer("Clothing_Sleeve_Right", sl_r, layers_store)

    # 3. Left Hand (viewer's left: x ~ 170..236, y ~ 625..720) with wrist overlap tucked inside cuff!
    hand_l = apply_mask(base_rgba, poly_mask((w, h), [(160, 628), (242, 632), (242, 725), (160, 725)], feather=1.0))
    hd_l = ImageDraw.Draw(hand_l)
    hd_l.polygon([(208, 616), (235, 628), (222, 650), (198, 638)], fill=SKIN_BASE)
    hand_l.alpha_composite(apply_mask(base_rgba, poly_mask((w, h), [(160, 638), (242, 642), (242, 725), (160, 725)], feather=0.8)))
    save_layer("Body_Hand_Left", hand_l, layers_store)

    # 4. Right Hand (viewer's right: x ~ 596..662, y ~ 625..720)
    hand_r = apply_mask(base_rgba, poly_mask((w, h), [(590, 632), (672, 628), (672, 725), (590, 725)], feather=1.0))
    hd_r = ImageDraw.Draw(hand_r)
    hd_r.polygon([(624, 616), (597, 628), (610, 650), (634, 638)], fill=SKIN_BASE)
    hand_r.alpha_composite(apply_mask(base_rgba, poly_mask((w, h), [(590, 642), (672, 638), (672, 725), (590, 725)], feather=0.8)))
    save_layer("Body_Hand_Right", hand_r, layers_store)

    # 5. Hoodie Main Torso (ALWAYS 100% INTACT, NO BAG, NO STRAP!)
    hoodie_mask = poly_mask((w, h), [
        (312, 286), (520, 286), (524, 380), (546, 515), (542, 635), (534, 658),
        (298, 658), (290, 635), (286, 515), (308, 380)
    ], feather=1.0)
    hoodie = apply_mask(base_rgba, hoodie_mask)
    h_arr = np.array(hoodie)
    rr, gg, bb = h_arr[:, :, 0].astype(int), h_arr[:, :, 1].astype(int), h_arr[:, :, 2].astype(int)
    # Remove any leaked neck skin pixels right above inner collar V-neck!
    collar_skin = (rr > 215) & (gg > 175) & (bb > 145) & (bb < 225) & (rr > bb + 18)
    skin_zone = poly_mask((w, h), [(385, 275), (447, 275), (432, 316), (400, 316)], feather=0.5) > 0.5
    h_arr[collar_skin & skin_zone, 3] = 0
    # Remove any leaked navy hair tips resting on top of the hoodie hood edge (y < 306)
    is_navy_hair = (bb > rr + 12) & (rr < 65) & (gg < 75)
    top_edge_zone = np.zeros((h, w), dtype=bool); top_edge_zone[280:306, 330:505] = True
    h_arr[is_navy_hair & top_edge_zone, 3] = 0
    hoodie = Image.fromarray(h_arr, "RGBA")
    save_layer("Clothing_Hoodie_Main", hoodie, layers_store)

    # 6. Isolated Kangaroo Pocket & Drawstring detail overlays
    pocket_layer = apply_mask(hoodie, poly_mask((w, h), [(340, 520), (492, 520), (500, 636), (332, 636)], feather=1.5))
    save_layer("Clothing_Hoodie_Pocket_Detail", pocket_layer, layers_store)
    drawstring_mask = poly_mask((w, h), [(390, 314), (444, 314), (446, 366), (388, 366)], feather=0.5)
    ds_arr = np.array(apply_mask(hoodie, drawstring_mask))
    # Keep dark cord/toggle pixels
    is_cord = (ds_arr[:, :, 0].astype(int) + ds_arr[:, :, 1].astype(int) + ds_arr[:, :, 2].astype(int)) < 210
    ds_arr[:, :, 3] = np.where(is_cord & (ds_arr[:, :, 3] > 128), 255, 0).astype(np.uint8)
    save_layer("Clothing_Hoodie_Drawstring", Image.fromarray(ds_arr, "RGBA"), layers_store)

    # 7. Shorts (x ~ 314..534, y ~ 635..712) + Hidden top waistband under hoodie!
    shorts = apply_mask(base_rgba, poly_mask((w, h), [(306, 636), (534, 636), (538, 706), (302, 706)], feather=0.8))
    sh_d = ImageDraw.Draw(shorts)
    sh_d.rectangle([320, 616, 514, 648], fill=SHORTS_NAVY)
    # Re-apply crisp real bottom hem pixels cleanly
    shorts.alpha_composite(apply_mask(base_rgba, poly_mask((w, h), [(302, 646), (538, 646), (538, 712), (302, 712)], feather=0.6)))
    save_layer("Clothing_Shorts_Main", shorts, layers_store)

    # 8. Legs: Split Left/Right Thigh + Lower (Knee/Calf/Sock) + Shoes with hidden joint overlaps!
    def build_leg(side: str, x0: int, x1: int):
        # Upper Thigh (y: 690..872) + hidden top extension behind shorts hem (up to 665!)
        thigh_real = apply_mask(base_rgba, poly_mask((w, h), [(x0, 694), (x1, 694), (x1, 876), (x0, 876)], feather=0.8))
        thigh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        td = ImageDraw.Draw(thigh)
        # Measure real top skin span around y=706
        tr_a = np.array(thigh_real)[:, :, 3]
        top_xs = np.where(tr_a[706] > 128)[0]
        txl, txr = (int(top_xs.min()), int(top_xs.max())) if len(top_xs) else (x0 + 18, x1 - 18)
        td.polygon([(txl - 2, 660), (txr + 2, 660), (txr, 710), (txl, 710)], fill=SKIN_SHAD)
        # Rounded hidden knee cap extending down behind lower leg
        mid_xs = np.where(tr_a[868] > 128)[0]
        mxl, mxr = (int(mid_xs.min()), int(mid_xs.max())) if len(mid_xs) else (txl + 8, txr - 8)
        td.ellipse([mxl + 2, 855, mxr - 2, 898], fill=SKIN_BASE)
        thigh.alpha_composite(thigh_real)
        save_layer(f"Body_Leg_{side}_Thigh", thigh, layers_store)

        # Lower Leg + Sock (y: 866..1110)
        lower_real = apply_mask(base_rgba, poly_mask((w, h), [(x0, 868), (x1, 868), (x1, 1112), (x0, 1112)], feather=0.8))
        lower = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lower)
        ld.ellipse([mxl + 2, 848, mxr - 2, 886], fill=SKIN_BASE)
        lower.alpha_composite(lower_real)
        save_layer(f"Body_Leg_{side}_Lower", lower, layers_store)

        # Shoe (y: 1096..1235) + ankle hidden overlap
        shoe = apply_mask(base_rgba, poly_mask((w, h), [(x0 - 8, 1098), (x1 + 8, 1098), (x1 + 8, 1240), (x0 - 8, 1240)], feather=0.8))
        save_layer(f"Body_Shoe_{side}", shoe, layers_store)

    build_leg("Left", 316, 412)
    build_leg("Right", 420, 516)


# ---------------------------------------------------------------------------
# Decomposition: Removable Crossbody Bag + Full Diagonal Strap
# ---------------------------------------------------------------------------

def extract_bag_and_strap(layers_store: Dict[str, Image.Image]) -> None:
    """Place the high-resolution isolated royal-blue crossbody bag and full diagonal
    strap cleanly onto Ohto Ai's body, matching Ref 00's exact strap geometry:
    - Front strap goes from character's RIGHT shoulder (viewer's LEFT ~ x=346, y=300)
      diagonally down-right across the chest to character's LEFT hip (viewer's RIGHT ~ x=538, y=545).
    - Bag body hangs on viewer's right hip (tucked slightly behind right silhouette edge of hoodie).
    """
    expr_src = Image.open("deliverables/01_master_artwork/expression_mouth_bag_sheet.jpg").convert("RGB")

    # 1. Isolated Bag Body (bottom-left x:175..540, y:600..835)
    bag_crop = expr_src.crop((175, 600, 540, 835))
    bag_rgba = flood_bg_alpha(bag_crop, white_thresh=236, sat_thresh=22)
    # Trim tightly
    bx0, by0, bx1, by1 = bbox_of_alpha(bag_rgba)
    bag_tight = bag_rgba.crop((bx0, by0, bx1, by1))
    # Rotate slightly vertically so it hangs like Ref 00 side-profile hip bag
    # Place clearly visible at viewer's right hip (matching Ref 00 silhouette)
    bag_rot = bag_tight.rotate(-72, resample=Image.Resampling.BICUBIC, expand=True)
    bag_placed = place_on_canvas(bag_rot, 558, 566, 0.42, anchor="center")
    # Save isolated clean bag asset too!
    bag_tight.save(os.path.join(LAYERS_DIR, "Accessory_Bag_Body_Flat_Ref.png"))
    save_layer("Accessory_Bag_Body", bag_placed, layers_store)

    # 2. Isolated Full Diagonal Strap (matching Ref 00 crisp royal-blue diagonal strap + metal adjusters)
    strap_crop = expr_src.crop((595, 590, 970, 835))
    strap_rgba = flood_bg_alpha(strap_crop, white_thresh=236, sat_thresh=22)
    sx0, sy0, sx1, sy1 = bbox_of_alpha(strap_rgba)
    strap_tight = strap_rgba.crop((sx0, sy0, sx1, sy1))
    strap_tight.save(os.path.join(LAYERS_DIR, "Accessory_Bag_Strap_Flat_Ref.png"))

    # Also build a crisp geometry-exact diagonal chest strap connecting shoulder (340, 300) -> bag ring (528, 526)
    # with consistent Ref 00 royal blue #2C428F, dark outline #0F1436, highlight edge #4E6AC2, and buckle!
    strap = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    # Supersample 3x for razor-sharp anti-aliasing
    ss = 3
    hi = Image.new("RGBA", (CANVAS_W * ss, CANVAS_H * ss), (0, 0, 0, 0))
    sd = ImageDraw.Draw(hi)
    p0 = (348 * ss, 300 * ss)
    p1 = (552 * ss, 524 * ss)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = np.hypot(dx, dy)
    nx, ny = -dy / L, dx / L  # perpendicular unit normal
    hw_out = 7.0 * ss
    hw_fill = 5.2 * ss
    # Outer dark outline
    sd.polygon([
        (p0[0] + nx * hw_out, p0[1] + ny * hw_out),
        (p1[0] + nx * hw_out, p1[1] + ny * hw_out),
        (p1[0] - nx * hw_out, p1[1] - ny * hw_out),
        (p0[0] - nx * hw_out, p0[1] - ny * hw_out),
    ], fill=(14, 18, 48, 255))
    # Royal blue main strap body
    sd.polygon([
        (p0[0] + nx * hw_fill, p0[1] + ny * hw_fill),
        (p1[0] + nx * hw_fill, p1[1] + ny * hw_fill),
        (p1[0] - nx * hw_fill, p1[1] - ny * hw_fill),
        (p0[0] - nx * hw_fill, p0[1] - ny * hw_fill),
    ], fill=(44, 66, 143, 255))
    # Subtle top highlight stripe along upper edge
    sd.polygon([
        (p0[0] - nx * (hw_fill * 0.9), p0[1] - ny * (hw_fill * 0.9)),
        (p1[0] - nx * (hw_fill * 0.9), p1[1] - ny * (hw_fill * 0.9)),
        (p1[0] - nx * (hw_fill * 0.25), p1[1] - ny * (hw_fill * 0.25)),
        (p0[0] - nx * (hw_fill * 0.25), p0[1] - ny * (hw_fill * 0.25)),
    ], fill=(72, 102, 194, 255))
    # Clip nicely along hoodie top shoulder curve (don't poke above collar edge!)
    hi_sm = hi.resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)
    # Soft cast shadow slightly offset onto hoodie underneath (part of strap layer so OFF removes shadow too!)
    shadow_hi = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    sh_d = ImageDraw.Draw(shadow_hi)
    sh_d.line([(351, 305), (552, 528)], fill=(120, 82, 18, 70), width=13)
    shadow_hi = shadow_hi.filter(ImageFilter.GaussianBlur(radius=2.0))
    shadow_hi.alpha_composite(hi_sm)
    # Mask cleanly to hoodie silhouette + generous hip link around bag connector
    hoodie_alpha = np.array(layers_store["Clothing_Hoodie_Main"])[:, :, 3].astype(np.float32) / 255.0
    strap_arr = np.array(shadow_hi, dtype=np.float32)
    bag_link = poly_mask((CANVAS_W, CANVAS_H), [(505, 480), (578, 512), (578, 568), (505, 568)], feather=1.0)
    strap_arr[:, :, 3] *= np.clip(hoodie_alpha + bag_link, 0.0, 1.0)
    strap = Image.fromarray(np.clip(strap_arr, 0, 255).astype(np.uint8), "RGBA")
    save_layer("Accessory_Bag_Strap_Front", strap, layers_store)


# ---------------------------------------------------------------------------
# Build Master Layered PSD + Composite Previews + Hidden Artwork QA Sheet
# ---------------------------------------------------------------------------

def build_psd_and_previews(layers_store: Dict[str, Image.Image], head_meta: dict) -> dict:
    # Bottom-to-top PSD group hierarchy matching Live2D Cubism order
    psd = PSDBuilder(CANVAS_W, CANVAS_H)

    # Group 1: Hair_Back
    psd.begin_group("Hair_Back", visible=True)
    psd.add_layer("Head_Hair_Back_Main", layers_store["Head_Hair_Back_Main"])
    psd.add_layer("Head_Hair_Back_Left", layers_store["Head_Hair_Back_Left"])
    psd.add_layer("Head_Hair_Back_Right", layers_store["Head_Hair_Back_Right"])
    psd.add_layer("Head_Hair_Back_Inner_Shadow", layers_store["Head_Hair_Back_Inner_Shadow"])
    psd.end_group()

    # Group 2: Body_Lower
    psd.begin_group("Body_Lower", visible=True)
    psd.add_layer("Body_Shoe_Right", layers_store["Body_Shoe_Right"])
    psd.add_layer("Body_Shoe_Left", layers_store["Body_Shoe_Left"])
    psd.add_layer("Body_Leg_Right_Lower", layers_store["Body_Leg_Right_Lower"])
    psd.add_layer("Body_Leg_Left_Lower", layers_store["Body_Leg_Left_Lower"])
    psd.add_layer("Body_Leg_Right_Thigh", layers_store["Body_Leg_Right_Thigh"])
    psd.add_layer("Body_Leg_Left_Thigh", layers_store["Body_Leg_Left_Thigh"])
    psd.end_group()

    # Group 3: Clothing_Shorts
    psd.begin_group("Clothing_Shorts", visible=True)
    psd.add_layer("Clothing_Shorts_Main", layers_store["Clothing_Shorts_Main"])
    psd.end_group()

    # Group 4: Accessory_Bag_Back (toggleable!)
    psd.begin_group("Accessory_Bag_Back", visible=True)
    psd.add_layer("Accessory_Bag_Body", layers_store["Accessory_Bag_Body"])
    psd.end_group()

    # Group 5: Body_Neck
    psd.begin_group("Body_Neck", visible=True)
    psd.add_layer("Body_Neck_Base", layers_store["Body_Neck_Base"])
    psd.end_group()

    # Group 6: Body_Arms
    psd.begin_group("Body_Arms", visible=True)
    psd.add_layer("Body_Hand_Right", layers_store["Body_Hand_Right"])
    psd.add_layer("Body_Hand_Left", layers_store["Body_Hand_Left"])
    psd.add_layer("Clothing_Sleeve_Right", layers_store["Clothing_Sleeve_Right"])
    psd.add_layer("Clothing_Sleeve_Left", layers_store["Clothing_Sleeve_Left"])
    psd.end_group()

    # Group 7: Clothing_Hoodie (ALWAYS 100% Intact!)
    psd.begin_group("Clothing_Hoodie", visible=True)
    psd.add_layer("Clothing_Hoodie_Main", layers_store["Clothing_Hoodie_Main"])
    psd.add_layer("Clothing_Hoodie_Pocket_Detail", layers_store["Clothing_Hoodie_Pocket_Detail"], visible=False)
    psd.add_layer("Clothing_Hoodie_Drawstring", layers_store["Clothing_Hoodie_Drawstring"])
    psd.end_group()

    # Group 8: Accessory_Bag_Front (toggleable!)
    psd.begin_group("Accessory_Bag_Front", visible=True)
    psd.add_layer("Accessory_Bag_Strap_Front", layers_store["Accessory_Bag_Strap_Front"])
    psd.end_group()

    # Group 9: Head_Face
    psd.begin_group("Head_Face", visible=True)
    psd.add_layer("Head_Ear_Right", layers_store["Head_Ear_Right"])
    psd.add_layer("Head_Ear_Left", layers_store["Head_Ear_Left"])
    psd.add_layer("Head_Face_Base", layers_store["Head_Face_Base"])
    psd.add_layer("Head_Face_Blush", layers_store["Head_Face_Blush"], visible=False)
    psd.add_layer("Head_Nose", layers_store["Head_Nose"])
    psd.end_group()

    # Group 10: Head_Eye_Left (AMBER)
    psd.begin_group("Head_Eye_Left_Amber", visible=True)
    psd.add_layer("Head_Eye_Left_Sclera", layers_store["Head_Eye_Left_Sclera"])
    psd.add_layer("Head_Eye_Left_Iris", layers_store["Head_Eye_Left_Iris"])
    psd.add_layer("Head_Eye_Left_Highlight", layers_store["Head_Eye_Left_Highlight"])
    psd.add_layer("Head_Eye_Left_Lashes", layers_store["Head_Eye_Left_Lashes"])
    psd.add_layer("Head_Eye_Left_Closed", layers_store["Head_Eye_Left_Closed"], visible=False)
    psd.add_layer("Head_Eyebrow_Left", layers_store["Head_Eyebrow_Left"])
    psd.end_group()

    # Group 11: Head_Eye_Right (BLUE)
    psd.begin_group("Head_Eye_Right_Blue", visible=True)
    psd.add_layer("Head_Eye_Right_Sclera", layers_store["Head_Eye_Right_Sclera"])
    psd.add_layer("Head_Eye_Right_Iris", layers_store["Head_Eye_Right_Iris"])
    psd.add_layer("Head_Eye_Right_Highlight", layers_store["Head_Eye_Right_Highlight"])
    psd.add_layer("Head_Eye_Right_Lashes", layers_store["Head_Eye_Right_Lashes"])
    psd.add_layer("Head_Eye_Right_Closed", layers_store["Head_Eye_Right_Closed"], visible=False)
    psd.add_layer("Head_Eyebrow_Right", layers_store["Head_Eyebrow_Right"])
    psd.end_group()

    # Group 12: Head_Mouth
    psd.begin_group("Head_Mouth", visible=True)
    psd.add_layer("Head_Mouth_Closed", layers_store["Head_Mouth_Closed"], visible=True)
    psd.add_layer("Head_Mouth_Happy", layers_store["Head_Mouth_Happy"], visible=False)
    psd.add_layer("Head_Mouth_Sad", layers_store["Head_Mouth_Sad"], visible=False)
    for v in ("A", "I", "U", "E", "O"):
        psd.add_layer(f"Head_Mouth_{v}", layers_store[f"Head_Mouth_{v}"], visible=False)
    psd.end_group()

    # Group 13: Hair_Front_And_Side
    psd.begin_group("Hair_Front_And_Side", visible=True)
    psd.add_layer("Head_Hair_Side_Right", layers_store["Head_Hair_Side_Right"])
    psd.add_layer("Head_Hair_Side_Left", layers_store["Head_Hair_Side_Left"])
    psd.add_layer("Head_Hair_Front_Center", layers_store["Head_Hair_Front_Center"])
    psd.add_layer("Head_Hair_Clip_Green", layers_store["Head_Hair_Clip_Green"])
    psd.add_layer("Head_Hair_Ahoge", layers_store["Head_Hair_Ahoge"])
    psd.end_group()

    psd_path = os.path.join(PSD_DIR, "OHTO_AI_MASTER_LIVE2D.psd")
    summary = psd.save(psd_path)
    validation = validate_psd(psd_path)
    print(f"[PSD] Saved & validated {psd_path}: {validation}")

    # Save Merged Preview (Bag ON)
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
    bag_back = ["Accessory_Bag_Body"]
    upper = [
        "Body_Neck_Base",
        "Body_Hand_Right", "Body_Hand_Left",
        "Clothing_Sleeve_Right", "Clothing_Sleeve_Left",
        "Clothing_Hoodie_Main", "Clothing_Hoodie_Drawstring",
    ]
    bag_front = ["Accessory_Bag_Strap_Front"]
    # Render side hair BEHIND front bangs & eyes? In Ref 00, side locks frame outer edges of eyes gently!
    head_neutral = [
        "Head_Ear_Right", "Head_Ear_Left",
        "Head_Face_Base", "Head_Nose",
        "Head_Eye_Left_Sclera", "Head_Eye_Left_Iris", "Head_Eye_Left_Highlight", "Head_Eye_Left_Lashes", "Head_Eyebrow_Left",
        "Head_Eye_Right_Sclera", "Head_Eye_Right_Iris", "Head_Eye_Right_Highlight", "Head_Eye_Right_Lashes", "Head_Eyebrow_Right",
        "Head_Mouth_Closed",
        "Head_Hair_Side_Right", "Head_Hair_Side_Left", "Head_Hair_Front_Center", "Head_Hair_Clip_Green", "Head_Hair_Ahoge",
    ]

    prev_bag_on = composite_names(common_base + upper + bag_back + bag_front + head_neutral)
    prev_bag_off = composite_names(common_base + upper + head_neutral)
    prev_bag_on.save(os.path.join(PREVIEW_DIR, "preview_fullbody_bag_ON.png"))
    prev_bag_off.save(os.path.join(PREVIEW_DIR, "preview_fullbody_bag_OFF.png"))
    # Side-by-side bag toggle comparison
    comp = Image.new("RGBA", (CANVAS_W * 2, CANVAS_H), (248, 250, 253, 255))
    comp.alpha_composite(prev_bag_on, (0, 0))
    comp.alpha_composite(prev_bag_off, (CANVAS_W, 0))
    cd = ImageDraw.Draw(comp)
    cd.rectangle([16, 16, 220, 56], fill=(24, 34, 72, 220))
    cd.text((28, 28), "BAG ON (STRAP + BODY)", fill=(255, 255, 255, 255))
    cd.rectangle([CANVAS_W + 16, 16, CANVAS_W + 275, 56], fill=(24, 108, 62, 220))
    cd.text((CANVAS_W + 28, 28), "BAG OFF (HOODIE 100% INTACT)", fill=(255, 255, 255, 255))
    comp.save(os.path.join(PREVIEW_DIR, "qa_bag_toggle_comparison.png"))

    # Zoomed face close-up preview
    prev_bag_on.crop((240, 40, 595, 395)).resize((710, 710), Image.Resampling.LANCZOS).save(
        os.path.join(PREVIEW_DIR, "preview_head_closeup.png")
    )

    # Hidden artwork inspection sheet (showing occlusion-reconstructed hidden areas!)
    def make_bg_tile(size=(400, 400)):
        im = Image.new("RGBA", size, (235, 238, 245, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, size[1], 16):
            for x in range(0, size[0], 16):
                if ((x // 16) + (y // 16)) % 2 == 0:
                    d.rectangle([x, y, x + 15, y + 15], fill=(215, 220, 230, 255))
        return im

    qa_panels = [
        ("Head_Face_Base (No Hair/Eyes)", "Head_Face_Base", (270, 80, 560, 340)),
        ("Body_Neck_Base (Extends Up+Down)", "Body_Neck_Base", (310, 200, 520, 360)),
        ("Head_Hair_Back_Main (Full Mass)", "Head_Hair_Back_Main", (250, 60, 580, 330)),
        ("Clothing_Hoodie_Main (Zero Strap)", "Clothing_Hoodie_Main", (265, 265, 570, 675)),
        ("Front Hair (Clip Removed/Filled)", "Head_Hair_Front_Center", (265, 65, 570, 300)),
        ("Body_Leg_Left_Thigh (Top+Knee)", "Body_Leg_Left_Thigh", (310, 650, 420, 910)),
        ("Clothing_Sleeve_Left (Dome+Cuff)", "Clothing_Sleeve_Left", (175, 295, 355, 680)),
        ("Clothing_Shorts_Main (Waist Ext)", "Clothing_Shorts_Main", (295, 605, 545, 725)),
    ]
    qa_sheet = Image.new("RGBA", (1680, 920), (24, 28, 42, 255))
    qd = ImageDraw.Draw(qa_sheet)
    for idx, (title, lname, cropbox) in enumerate(qa_panels):
        col = idx % 4
        row = idx // 4
        px = 20 + col * 415
        py = 20 + row * 450
        tile = make_bg_tile((395, 395))
        sub = layers_store[lname].crop(cropbox)
        sub.thumbnail((365, 365), Image.Resampling.LANCZOS)
        tile.alpha_composite(sub, ((395 - sub.width) // 2, (395 - sub.height) // 2))
        qa_sheet.alpha_composite(tile, (px, py))
        qd.rectangle([px, py + 398, px + 395, py + 432], fill=(38, 46, 70, 255))
        qd.text((px + 10, py + 408), title, fill=(240, 244, 255, 255))
    qa_sheet.save(os.path.join(HIDDEN_DIR, "hidden_artwork_inspection_sheet.png"))

    # Also build exploded layer overview PNG
    exp_items = [
        ("Back Hair", "Head_Hair_Back_Main", (250, 50, 585, 330)),
        ("Bald Face", "Head_Face_Base", (270, 80, 565, 345)),
        ("Front Bangs", "Head_Hair_Front_Center", (265, 65, 575, 290)),
        ("Side Hair L", "Head_Hair_Side_Left", (265, 65, 420, 320)),
        ("Side Hair R", "Head_Hair_Side_Right", (415, 65, 575, 320)),
        ("Green Clip", "Head_Hair_Clip_Green", (325, 130, 400, 210)),
        ("Ahoge", "Head_Hair_Ahoge", (385, 45, 500, 145)),
        ("Neck Base", "Body_Neck_Base", (340, 220, 490, 345)),
        ("Sleeve L", "Clothing_Sleeve_Left", (175, 300, 345, 675)),
        ("Hoodie Main", "Clothing_Hoodie_Main", (265, 265, 565, 670)),
        ("Sleeve R", "Clothing_Sleeve_Right", (485, 300, 655, 675)),
        ("Bag Strap", "Accessory_Bag_Strap_Front", (325, 290, 565, 560)),
        ("Bag Body", "Accessory_Bag_Body", (480, 495, 595, 645)),
        ("Shorts", "Clothing_Shorts_Main", (295, 610, 545, 720)),
        ("Thigh L", "Body_Leg_Left_Thigh", (320, 650, 415, 910)),
        ("Lower Leg L", "Body_Leg_Left_Lower", (320, 845, 415, 1120)),
        ("Shoe L", "Body_Shoe_Left", (315, 1090, 420, 1235)),
        ("Shoe R", "Body_Shoe_Right", (415, 1090, 520, 1235)),
    ]
    exp = Image.new("RGBA", (1860, 1080), (245, 247, 252, 255))
    ed = ImageDraw.Draw(exp)
    for idx, (label, lname, cbox) in enumerate(exp_items):
        col = idx % 6
        row = idx // 6
        px = 24 + col * 304
        py = 24 + row * 348
        ed.rectangle([px, py, px + 286, py + 328], fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
        sub = layers_store[lname].crop(cbox)
        sub.thumbnail((256, 272), Image.Resampling.LANCZOS)
        exp.alpha_composite(sub, (px + (286 - sub.width) // 2, py + 12 + (272 - sub.height) // 2))
        ed.rectangle([px, py + 292, px + 286, py + 328], fill=(24, 34, 68, 255))
        ed.text((px + 12, py + 303), label, fill=(255, 255, 255, 255))
    exp.save(os.path.join(PREVIEW_DIR, "exploded_layer_atlas.png"))

    # Write layer_manifest.json with exact bounding boxes, pivot estimates & group membership
    manifest = {
        "character": "Ohto Ai",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "source_priority": [
            "Paket_Lengkap_Referensi_Ohto_Ai/00_ORIGINAL_OHTO_AI_REFERENCE.webp",
            "deliverables/01_master_artwork/base_fullbody_nobag.jpg",
            "deliverables/01_master_artwork/head_hair_decomposition.jpg",
            "deliverables/01_master_artwork/expression_mouth_bag_sheet.jpg",
            "deliverables/01_master_artwork/turnaround_6view.jpg",
        ],
        "head_anchors": {k: (list(v) if isinstance(v, tuple) else v) for k, v in head_meta.items()},
        "psd_file": psd_path.replace("\\", "/"),
        "psd_validation": validation,
        "layer_count": len(layers_store),
        "layers": [],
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
    with open(os.path.join(OUT_DIR, "layer_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return manifest


def main() -> None:
    layers_store: Dict[str, Image.Image] = {}
    head_meta = extract_head_hair_parts(layers_store)
    extract_mouth_and_expressions(layers_store, head_meta)
    extract_body_and_clothing(layers_store)
    extract_bag_and_strap(layers_store)
    manifest = build_psd_and_previews(layers_store, head_meta)
    print(f"[DONE] Extracted {manifest['layer_count']} clean RGBA Live2D layers + validated PSD.")


if __name__ == "__main__":
    main()
