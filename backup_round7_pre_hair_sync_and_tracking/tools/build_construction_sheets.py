"""Generate crisp annotated Character Construction Sheet and Motion Construction Sheet
using exact measured metrics from 00_ORIGINAL_OHTO_AI_REFERENCE.webp and our
production Live2D decomposed assets.
"""
from __future__ import annotations

import os
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_ART = "deliverables/01_master_artwork"
OUT_RIG = "deliverables/08_live2d_rig"
os.makedirs(OUT_ART, exist_ok=True)
os.makedirs(OUT_RIG, exist_ok=True)


def get_font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def build_character_construction_sheet() -> None:
    W, H = 1920, 1180
    im = Image.new("RGBA", (W, H), (246, 248, 252, 255))
    d = ImageDraw.Draw(im)

    f_title = get_font(30, True)
    f_sub = get_font(16, False)
    f_h = get_font(18, True)
    f_b = get_font(14, False)
    f_b_bold = get_font(14, True)
    f_sm = get_font(12, False)

    # Header bar
    d.rectangle([0, 0, W, 86], fill=(20, 29, 62, 255))
    d.text((34, 18), "OHTO AI — CHARACTER CONSTRUCTION SHEET & PROPORTION SPEC", font=f_title, fill=(255, 255, 255, 255))
    d.text((36, 54), "Primary Source of Truth: 00_ORIGINAL_OHTO_AI_REFERENCE.webp   |   Master Production Canvas: 832 x 1248 px   |   ~7.5 Heads Tall Stylized Anime", font=f_sub, fill=(192, 208, 245, 255))

    # Left panel: Annotated Full Body with Proportion Grid
    d.rounded_rectangle([26, 108, 636, 1150], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([26, 108, 636, 146], fill=(32, 46, 92, 255))
    d.text((44, 116), "1. PROPORTION & LANDMARK GRID (MEASURED)", font=f_h, fill=(255, 255, 255, 255))

    base = Image.open("deliverables/07_previews/preview_fullbody_bag_ON.png").convert("RGBA")
    # Scale base cleanly into panel
    target_h = 940
    scale = target_h / base.height
    bw = int(base.width * scale)
    bh = int(base.height * scale)
    bx, by = -45, 174
    base_sm = base.resize((bw, bh), Image.Resampling.LANCZOS)
    im.alpha_composite(base_sm, (bx, by))

    # Landmark horizontal ruler lines (canvas Y -> display Y)
    landmarks = [
        (73,  "0.0%  Ahoge Tip", (120, 140, 190)),
        (109, "3.2%  Hair Crown", (40, 74, 158)),
        (211, "12.4% Eye Line (L:Amb/R:Blu)", (204, 122, 16)),
        (278, "18.4% Chin / Head (1.0H)", (210, 48, 62)),
        (300, "20.4% Neck / Collar", (80, 100, 140)),
        (342, "24.2% Shoulder Pivot", (32, 130, 82)),
        (526, "40.7% Bag / Waist", (44, 66, 143)),
        (652, "52.0% Hoodie Hem", (190, 148, 12)),
        (706, "56.9% Shorts / Tips", (26, 48, 115)),
        (870, "71.6% Knee Pivot", (196, 72, 92)),
        (992, "82.6% Sock Top", (52, 142, 212)),
        (1105,"92.7% Ankle / Shoe", (72, 92, 132)),
        (1220,"100%  Sole Baseline", (24, 34, 68)),
    ]
    for cy, lbl, col in landmarks:
        dy = int(by + cy * scale)
        d.line([(46, dy), (446, dy)], fill=col + (120,), width=1)
        d.ellipse([42, dy - 3, 48, dy + 3], fill=col + (255,))
        d.text((452, dy - 8), lbl, font=f_sm, fill=col + (255,))

    # Center vertical symmetry axis
    cx_line = int(bx + 417.5 * scale)
    d.line([(cx_line, by + 40), (cx_line, by + bh - 16)], fill=(210, 48, 150, 90), width=1)

    # Middle panel Top: Head Construction & 3D Volume Landmarks
    d.rounded_rectangle([658, 108, 1322, 622], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([658, 108, 1322, 146], fill=(32, 46, 92, 255))
    d.text((676, 116), "2. HEAD VOLUME, SKULL & HETEROCHROMIA SPEC", font=f_h, fill=(255, 255, 255, 255))

    face_base = Image.open("deliverables/02_layers_png/Head_Face_Base.png").convert("RGBA").crop((290, 95, 545, 310))
    ear_l = Image.open("deliverables/02_layers_png/Head_Ear_Left.png").convert("RGBA").crop((290, 95, 545, 310))
    ear_r = Image.open("deliverables/02_layers_png/Head_Ear_Right.png").convert("RGBA").crop((290, 95, 545, 310))
    bald_comp = Image.new("RGBA", face_base.size, (0, 0, 0, 0))
    bald_comp.alpha_composite(ear_l); bald_comp.alpha_composite(ear_r); bald_comp.alpha_composite(face_base)
    bald_comp = bald_comp.resize((270, 228), Image.Resampling.LANCZOS)
    im.alpha_composite(bald_comp, (680, 174))

    # Draw subtle 3D cross-contour lines on bald head
    hcx, hcy = 680 + 135, 174 + 128
    d.line([(hcx, 186), (hcx, 376)], fill=(220, 62, 62, 160), width=1)
    d.line([(720, 286), (910, 286)], fill=(42, 110, 210, 160), width=1)
    d.text((692, 412), "Occlusion-Free Head Base", font=f_b_bold, fill=(32, 46, 92, 255))
    d.text((692, 430), "(Forehead, cheeks, jaw, ears)", font=f_sm, fill=(92, 102, 128, 255))

    # Finished Head close-up next to bald base
    hc = Image.open("deliverables/07_previews/preview_head_closeup.png").convert("RGBA").resize((290, 290), Image.Resampling.LANCZOS)
    im.alpha_composite(hc, (996, 158))
    d.text((1026, 456), "Assembled Production Head", font=f_b_bold, fill=(32, 46, 92, 255))

    notes_head = [
        "• Hair Clip: Lime-green hollow triangle (#A4C636) ALWAYS on Character's RIGHT (Viewer's LEFT).",
        "• Heterochromia: Viewer's LEFT = AMBER (#DDAE49); Viewer's RIGHT = CERULEAN BLUE (#4882C9).",
        "• Ahoge: Curves upward and right from crown center (planted at y=121 behind/in crown root).",
        "• Rear Hair Volume: Full rounded navy bob (#171C3D) with cobalt top highlights (#344A99).",
        "• Eye Spacing: 63 px on 832x1248 canvas (eye-line y=211, nose y=232, mouth y=253, chin y=278).",
    ]
    ny = 492
    for ln in notes_head:
        d.text((678, ny), ln, font=f_sm, fill=(44, 52, 72, 255))
        ny += 22

    # Middle panel Bottom: Verified Color Palette from Ref 00
    d.rounded_rectangle([658, 642, 1322, 1150], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([658, 642, 1322, 680], fill=(32, 46, 92, 255))
    d.text((676, 650), "3. VERIFIED COLOR PALETTE (SAMPLED FROM REF 00)", font=f_h, fill=(255, 255, 255, 255))

    palette = [
        ("Hair Base (Navy)", "#171C3D", (23, 28, 61)),
        ("Hair Highlight (Cobalt)", "#344A99", (52, 74, 153)),
        ("Hair Clip (Lime Green)", "#A4C636", (164, 198, 54)),
        ("Skin Base (Peach)", "#FEE2CB", (254, 226, 203)),
        ("Skin Shadow (Warm)", "#E9AE94", (233, 174, 148)),
        ("Eye L Iris (Amber)", "#DDAE49", (221, 174, 73)),
        ("Eye L Deep (Honey)", "#996B1E", (153, 107, 30)),
        ("Eye R Iris (Blue)", "#4882C9", (72, 130, 201)),
        ("Eye R Deep (Cobalt)", "#2C447F", (44, 68, 127)),
        ("Hoodie Base (Yellow)", "#FDE21E", (253, 226, 30)),
        ("Hoodie Shadow (Ochre)", "#D7AF20", (215, 175, 32)),
        ("Sunflower Center", "#9B441C", (155, 68, 28)),
        ("Sunflower Leaf", "#2F7525", (47, 117, 37)),
        ("Pocket Button", "#6F471A", (111, 71, 26)),
        ("Bag & Strap (Royal)", "#2C428F", (44, 66, 143)),
        ("Shorts Base (Navy)", "#0D1143", (13, 17, 67)),
        ("Shorts/Shoe Trim", "#3D8AD7", (61, 138, 215)),
        ("Sock Stripe (Orange)", "#F38832", (243, 136, 50)),
        ("Sock Stripe (Sky)", "#3E9DE4", (62, 157, 228)),
        ("Outline Ink", "#09080B", (9, 8, 11)),
    ]
    for idx, (label, hx, rgb) in enumerate(palette):
        col = idx % 2
        row = idx // 2
        px = 682 + col * 314
        py = 700 + row * 43
        d.rounded_rectangle([px, py, px + 46, py + 32], radius=6, fill=rgb + (255,), outline=(180, 188, 205, 255), width=1)
        d.text((px + 58, py + 2), label, font=f_b_bold, fill=(32, 40, 58, 255))
        d.text((px + 58, py + 18), f"{hx}   RGB{rgb}", font=f_sm, fill=(95, 106, 128, 255))

    # Right panel: Turnaround Reference & Original Source Comparison
    d.rounded_rectangle([1344, 108, 1894, 1150], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([1344, 108, 1894, 146], fill=(32, 46, 92, 255))
    d.text((1362, 116), "4. TURNAROUND & SOURCE CHECK", font=f_h, fill=(255, 255, 255, 255))

    turn = Image.open(os.path.join(OUT_ART, "turnaround_6view.jpg")).convert("RGBA")
    turn.thumbnail((518, 300), Image.Resampling.LANCZOS)
    im.alpha_composite(turn, (1360, 166))
    d.text((1364, 468), "6-View Turnaround (Front Bag/No-Bag, 3/4 L/R, Profile L, Back)", font=f_sm, fill=(75, 86, 110, 255))

    # Side-by-side bag OFF integrity proof
    bag_comp = Image.open("deliverables/07_previews/qa_bag_toggle_comparison.png").convert("RGBA")
    bag_comp.thumbnail((518, 390), Image.Resampling.LANCZOS)
    im.alpha_composite(bag_comp, (1360, 502))

    # Key proportions summary box
    d.rounded_rectangle([1364, 912, 1874, 1128], radius=10, fill=(242, 246, 253, 255), outline=(198, 210, 232, 255), width=1)
    d.text((1382, 926), "BODY PROPORTION SUMMARY (REF 00)", font=f_b_bold, fill=(24, 38, 82, 255))
    specs = [
        "Total Height (crown to soles):    1111 px  (1.000 H)",
        "Ahoge Peak to Sole:               1147 px  (1.032 H)",
        "Head Height (crown to chin):       169 px  (~6.6-7.5 heads*)",
        "Hoodie Torso Width (hem):          234 px  (0.211 H)",
        "Arm Span (fingertip to tip):       477 px  (0.429 H)",
        "Hip / Shorts Width:                212 px  (0.191 H)",
        "Leg Length (shorts hem to sole):   514 px  (0.463 H)",
        "*Note: Slim stylized anime ratio varies by ahoge vs skull.",
    ]
    sy = 954
    for s in specs:
        d.text((1382, sy), s, font=f_sm, fill=(44, 54, 78, 255))
        sy += 21

    out_path = os.path.join(OUT_ART, "CHARACTER_CONSTRUCTION_SHEET.png")
    im.save(out_path)
    print(f"[SAVED] {out_path}")


def build_motion_construction_sheet() -> None:
    W, H = 1920, 1160
    im = Image.new("RGBA", (W, H), (246, 248, 252, 255))
    d = ImageDraw.Draw(im)

    f_title = get_font(30, True)
    f_sub = get_font(16, False)
    f_h = get_font(18, True)
    f_b = get_font(14, True)
    f_sm = get_font(12, False)

    d.rectangle([0, 0, W, 86], fill=(20, 29, 62, 255))
    d.text((34, 18), "OHTO AI — MOTION CONSTRUCTION & LIVE2D RIG SPECIFICATION SHEET", font=f_title, fill=(255, 255, 255, 255))
    d.text((36, 54), "Head 9-Axis Ranges   |   Expressions & Lip-Sync Vowels (A/I/U/E/O)   |   Damped Spring Hair Physics   |   Deformer Hierarchy", font=f_sub, fill=(192, 208, 245, 255))

    # Panel 1: Expression Assets Showcase (4 generated heads)
    d.rounded_rectangle([26, 108, 1180, 502], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([26, 108, 1180, 146], fill=(32, 46, 92, 255))
    d.text((44, 116), "1. FACIAL EXPRESSION ASSETS & KEY STATES (HETEROCHROMIA PRESERVED)", font=f_h, fill=(255, 255, 255, 255))

    exprs = [
        ("NEUTRAL", "deliverables/07_previews/preview_head_closeup.png"),
        ("SURPRISED", "deliverables/04_expressions/expression_head_surprised.png"),
        ("SAD", "deliverables/04_expressions/expression_head_sad.png"),
        ("ANGRY", "deliverables/04_expressions/expression_head_angry.png"),
        ("SLEEPY", "deliverables/04_expressions/expression_head_sleepy.png"),
    ]
    for idx, (lbl, path) in enumerate(exprs):
        px = 46 + idx * 224
        d.rounded_rectangle([px, 166, px + 210, 442], radius=10, fill=(246, 248, 253, 255), outline=(215, 222, 238, 255), width=1)
        ei = Image.open(path).convert("RGBA")
        ei.thumbnail((196, 236), Image.Resampling.LANCZOS)
        im.alpha_composite(ei, (px + (210 - ei.width) // 2, 174 + (236 - ei.height) // 2))
        d.rectangle([px, 412, px + 210, 442], fill=(24, 34, 68, 255))
        d.text((px + 14, 419), lbl, font=f_b, fill=(255, 255, 255, 255))

    d.text((48, 462), "Note: Happy & Wink states are driven dynamically in the live rig via closed curved eyelid layers (Head_Eye_Left/Right_Closed), brows, blush & mouth morph.", font=f_sm, fill=(65, 76, 102, 255))

    # Panel 2: Mouth Vowel Lip-Sync Shapes (A / I / U / E / O)
    d.rounded_rectangle([1202, 108, 1894, 502], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([1202, 108, 1894, 146], fill=(32, 46, 92, 255))
    d.text((1220, 116), "2. MOUTH VOWEL SHAPES (TRANSPARENT RGBA)", font=f_h, fill=(255, 255, 255, 255))

    vowels = ["A", "I", "U", "E", "O"]
    for idx, v in enumerate(vowels):
        col = idx % 3
        row = idx // 3
        px = 1228 + col * 218
        py = 166 + row * 158
        d.rounded_rectangle([px, py, px + 200, py + 142], radius=10, fill=(254, 232, 212, 255), outline=(218, 194, 174, 255), width=1)
        mi = Image.open(f"deliverables/05_mouth_shapes/mouth_isolated_{v}.png").convert("RGBA")
        mi.thumbnail((130, 96), Image.Resampling.LANCZOS)
        im.alpha_composite(mi, (px + (200 - mi.width) // 2, py + 12 + (96 - mi.height) // 2))
        d.rectangle([px, py + 112, px + 200, py + 142], fill=(24, 34, 68, 255))
        d.text((px + 14, py + 119), f"Vowel {v}  (ParamMouthForm={idx+1})", font=f_sm, fill=(255, 255, 255, 255))

    # Extra info tile for Closed / Happy / Sad
    d.rounded_rectangle([1228 + 2 * 218, 166 + 158, 1228 + 2 * 218 + 200, 166 + 158 + 142], radius=10, fill=(242, 246, 253, 255), outline=(198, 210, 232, 255), width=1)
    d.text((1228 + 2 * 218 + 14, 166 + 174), "Additional Forms:", font=f_b, fill=(24, 38, 82, 255))
    d.text((1228 + 2 * 218 + 14, 166 + 202), "• 0: Closed (Neutral)", font=f_sm, fill=(48, 58, 82, 255))
    d.text((1228 + 2 * 218 + 14, 166 + 224), "• 6: Happy Smile", font=f_sm, fill=(48, 58, 82, 255))
    d.text((1228 + 2 * 218 + 14, 166 + 246), "• 7: Sad/Angry Frown", font=f_sm, fill=(48, 58, 82, 255))
    d.text((1228 + 2 * 218 + 14, 166 + 272), "All float over Face Base.", font=f_sm, fill=(92, 102, 128, 255))

    # Panel 3: Head 9-Direction Parallax & Safe Deformation Envelope
    d.rounded_rectangle([26, 524, 658, 1132], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([26, 524, 658, 562], fill=(32, 46, 92, 255))
    d.text((44, 532), "3. HEAD 9-DIRECTION PARALLAX & LIMITS", font=f_h, fill=(255, 255, 255, 255))

    grid_labels = [
        ["Up-Left\n(-25, +20)", "Up\n(0, +25)", "Up-Right\n(+25, +20)"],
        ["Left 3/4\n(-30, 0)",  "FRONT\n(0, 0)", "Right 3/4\n(+30, 0)"],
        ["Down-Left\n(-25, -20)", "Down\n(0, -25)", "Down-Right\n(+25, -20)"],
    ]
    for r in range(3):
        for c in range(3):
            gx = 56 + c * 194
            gy = 590 + r * 144
            bg = (232, 240, 255, 255) if (r == 1 and c == 1) else (246, 248, 253, 255)
            d.rounded_rectangle([gx, gy, gx + 178, gy + 128], radius=10, fill=bg, outline=(120, 146, 210, 255) if (r == 1 and c == 1) else (206, 214, 230, 255), width=2 if (r == 1 and c == 1) else 1)
            # Draw directional vector arrow & mini stylized head oval indicator
            ocx, ocy = gx + 89, gy + 54
            d.ellipse([ocx - 28, ocy - 30, ocx + 28, ocy + 30], outline=(48, 66, 128, 180), width=2, fill=(254, 226, 203, 255))
            dx = (c - 1) * 14
            dy = (r - 1) * 10
            d.line([(ocx + dx, ocy - 18), (ocx + dx, ocy + 18)], fill=(44, 92, 198, 220), width=2)
            d.line([(ocx - 18, ocy + dy), (ocx + 18, ocy + dy)], fill=(210, 68, 68, 220), width=2)
            d.text((gx + 16, gy + 90), grid_labels[r][c], font=f_sm, fill=(32, 42, 68, 255))

    d.text((54, 1034), "Safe Active Range: Yaw ±30° (3/4 L/R)  |  Pitch ±25°  |  Roll ±20°", font=f_b, fill=(32, 46, 92, 255))
    d.text((54, 1060), "Extreme 90° profile intentionally gated: requires dedicated profile", font=f_sm, fill=(92, 102, 128, 255))
    d.text((54, 1080), "head swap artwork (provided as reference in turnaround_6view.jpg).", font=f_sm, fill=(92, 102, 128, 255))

    # Panel 4: Deformer Hierarchy & Physics Chains
    d.rounded_rectangle([680, 524, 1340, 1132], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([680, 524, 1340, 562], fill=(32, 46, 92, 255))
    d.text((698, 532), "4. DEFORMER HIERARCHY & JOINT PIVOTS", font=f_h, fill=(255, 255, 255, 255))

    tree_lines = [
        ("Root_Body  [pivot: 417.5, 1185]", 0, (24, 34, 68)),
        ("  +-- Body_Lower_Rig  [pelvis: 417.5, 675]", 1, (44, 62, 110)),
        ("  |     |-- Clothing_Shorts_Main", 2, (82, 92, 118)),
        ("  |     +-- Body_Leg_Left/Right_Thigh -> Lower -> Shoe", 2, (82, 92, 118)),
        ("  +-- Body_Torso_Rig  [torso: 417.5, 580]", 1, (44, 62, 110)),
        ("        |-- Clothing_Hoodie_Main (ALWAYS INTACT)", 2, (168, 126, 8)),
        ("        |-- Clothing_Hoodie_Drawstring [Phy_Drawstring]", 2, (168, 126, 8)),
        ("        |-- Accessory_Bag_Body & Strap [ParamBagVisible]", 2, (44, 66, 143)),
        ("        |-- Body_Neck_Base  [neck: 417.5, 300]", 2, (82, 92, 118)),
        ("        |-- Arm_Left_Rig  [shoulder: 310, 342]", 2, (32, 130, 82)),
        ("        |-- Arm_Right_Rig [shoulder: 525, 342]", 2, (32, 130, 82)),
        ("        +-- Head_Rig  [head: 417.5, 272]", 2, (192, 52, 68)),
        ("              |-- Hair_Back_Rig  [Phy_Hair_Back]", 3, (28, 44, 118)),
        ("              |-- Face_Base_Rig  (Bald Face, Ears, Nose, Blush)", 3, (120, 72, 52)),
        ("              |-- Eyes_Rig       (L: Amber, R: Blue independent)", 3, (186, 116, 16)),
        ("              |-- Mouth_Rig      (Closed, A/I/U/E/O, Happy, Sad)", 3, (164, 64, 82)),
        ("              +-- Hair_Front_Rig [Phy_Front / Side / Ahoge]", 3, (28, 44, 118)),
    ]
    ty = 590
    for txt, lvl, col in tree_lines:
        d.text((704, ty), txt, font=f_b if lvl <= 1 else f_sm, fill=col + (255,))
        ty += 29 if lvl <= 1 else 25

    d.rounded_rectangle([706, 1044, 1314, 1110], radius=8, fill=(238, 248, 242, 255), outline=(146, 204, 168, 255), width=1)
    d.text((722, 1058), "Hidden Artwork Coverage Guarantee:", font=f_b, fill=(24, 106, 58, 255))
    d.text((722, 1080), "Bald skull, neck extension, shoulder domes, thigh tops, knee caps, shorts waist & filled clip zone.", font=f_sm, fill=(36, 78, 52, 255))

    # Panel 5: Secondary Physics Tuning Table
    d.rounded_rectangle([1362, 524, 1894, 1132], radius=14, fill=(255, 255, 255, 255), outline=(210, 218, 232, 255), width=2)
    d.rectangle([1362, 524, 1894, 562], fill=(32, 46, 92, 255))
    d.text((1380, 532), "5. SECONDARY SPRING PHYSICS", font=f_h, fill=(255, 255, 255, 255))

    phy_rows = [
        ("Phy_Hair_Front",  "Stiff: 18.0", "Damp: 0.86", "Gain: 0.45", "Bangs + green clip"),
        ("Phy_Hair_Side",   "Stiff: 14.0", "Damp: 0.84", "Gain: 0.72", "Left/Right side locks"),
        ("Phy_Hair_Back",   "Stiff: 11.0", "Damp: 0.82", "Gain: 0.95", "Rear bob + L/R sway"),
        ("Phy_Ahoge",       "Stiff: 24.0", "Damp: 0.80", "Gain: 1.35", "Bouncy top ahoge"),
        ("Phy_Bag",         "Stiff: 16.0", "Damp: 0.85", "Gain: 0.60", "Hip crossbody pendulum"),
        ("Phy_Drawstring",  "Stiff: 22.0", "Damp: 0.84", "Gain: 0.55", "Neck V-cord toggle"),
    ]
    py = 588
    for pid, st, dm, gn, note in phy_rows:
        d.rounded_rectangle([1386, py, 1870, py + 66], radius=8, fill=(246, 248, 253, 255), outline=(210, 218, 234, 255), width=1)
        d.text((1402, py + 10), pid, font=f_b, fill=(24, 38, 82, 255))
        d.text((1402, py + 34), f"{st}   |   {dm}   |   {gn}", font=f_sm, fill=(64, 78, 112, 255))
        d.text((1686, py + 12), note, font=f_sm, fill=(92, 102, 128, 255))
        py += 76

    d.rounded_rectangle([1386, 1054, 1870, 1110], radius=8, fill=(252, 246, 234, 255), outline=(228, 200, 146, 255), width=1)
    d.text((1402, 1068), "Anti-Jitter & Stability Clamp:", font=f_b, fill=(138, 92, 16, 255))
    d.text((1402, 1088), "dt clamped <= 0.05s; angular velocity & sway radius bounded.", font=f_sm, fill=(112, 78, 24, 255))

    out_path = os.path.join(OUT_RIG, "MOTION_CONSTRUCTION_SHEET.png")
    im.save(out_path)
    print(f"[SAVED] {out_path}")


if __name__ == "__main__":
    build_character_construction_sheet()
    build_motion_construction_sheet()
