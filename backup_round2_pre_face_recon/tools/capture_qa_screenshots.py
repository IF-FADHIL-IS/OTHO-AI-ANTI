"""Serve deliverables/ locally and capture real rendered screenshots from
deliverables/08_live2d_rig/index.html using headless Chrome for genuine visual QA.
"""
from __future__ import annotations

import functools
import http.server
import os
import socketserver
import subprocess
import threading
import time

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not os.path.exists(CHROME):
    CHROME = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

ROOT = os.path.abspath("deliverables")
OUT_DIR = os.path.join(ROOT, "09_qa_screenshots")
os.makedirs(OUT_DIR, exist_ok=True)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


SHOTS = [
    ("qa_01_live_rig_full_bag_on.png",  "1280,860",  "auto=0&bag=1&expr=neutral"),
    ("qa_02_live_rig_full_bag_off.png", "1280,860",  "auto=0&bag=0&expr=neutral"),
    ("qa_03_live_rig_pivots_mesh.png",  "1280,860",  "auto=0&bag=1&pivots=1&mesh=1&yaw=15&pitch=8"),
    ("qa_04_head_yaw_left.png",         "960,720",   "auto=0&zoom=head&yaw=-28&pitch=0&gazeX=-0.6"),
    ("qa_05_head_yaw_right.png",        "960,720",   "auto=0&zoom=head&yaw=28&pitch=0&gazeX=0.6"),
    ("qa_06_head_pitch_up.png",         "960,720",   "auto=0&zoom=head&yaw=0&pitch=22&gazeY=-0.5"),
    ("qa_07_head_pitch_down.png",       "960,720",   "auto=0&zoom=head&yaw=0&pitch=-22&gazeY=0.5"),
    ("qa_08_expr_happy.png",            "960,720",   "auto=0&zoom=head&expr=happy"),
    ("qa_09_expr_angry.png",            "960,720",   "auto=0&zoom=head&expr=angry"),
    ("qa_10_expr_wink.png",             "960,720",   "auto=0&zoom=head&expr=wink&roll=6"),
    ("qa_11_mouth_vowel_A.png",         "960,720",   "auto=0&zoom=head&mouth=A"),
    ("qa_12_mouth_vowel_O.png",         "960,720",   "auto=0&zoom=head&mouth=O"),
]


def main() -> None:
    handler = functools.partial(QuietHandler, directory=ROOT)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    print(f"[QA] Serving {ROOT} at http://127.0.0.1:{port} using {CHROME}")

    try:
        for fname, win_size, query in SHOTS:
            url = f"http://127.0.0.1:{port}/08_live2d_rig/index.html?{query}"
            out_path = os.path.join(OUT_DIR, fname)
            cmd = [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                f"--window-size={win_size}",
                "--virtual-time-budget=3500",
                f"--screenshot={out_path}",
                url,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            ok = os.path.exists(out_path) and os.path.getsize(out_path) > 5000
            sz = os.path.getsize(out_path) if os.path.exists(out_path) else 0
            print(f"  [{'OK' if ok else 'FAIL'}] {fname} ({sz} bytes) rc={res.returncode}")
    finally:
        httpd.shutdown()
        httpd.server_close()

    # Build a crisp 3x3 Head Angle & Expression QA Contact Sheet
    from PIL import Image, ImageDraw
    grid_files = [
        ("3/4 Left (-28°)", "qa_04_head_yaw_left.png"),
        ("Looking Up (+22°)", "qa_06_head_pitch_up.png"),
        ("3/4 Right (+28°)", "qa_05_head_yaw_right.png"),
        ("Happy", "qa_08_expr_happy.png"),
        ("Wink (R-Blue Closed)", "qa_10_expr_wink.png"),
        ("Angry", "qa_09_expr_angry.png"),
        ("Looking Down (-22°)", "qa_07_head_pitch_down.png"),
        ("Vowel A", "qa_11_mouth_vowel_A.png"),
        ("Vowel O", "qa_12_mouth_vowel_O.png"),
    ]
    cw, ch = 520, 390
    sheet = Image.new("RGB", (cw * 3 + 40, ch * 3 + 80), (14, 18, 30))
    sd = ImageDraw.Draw(sheet)
    sd.text((22, 16), "OHTO AI LIVE2D RIG — REAL RENDERED HEAD, EXPRESSION & LIP-SYNC QA GRID (HEADLESS CHROME)", fill=(245, 201, 34))
    for i, (label, fn) in enumerate(grid_files):
        fp = os.path.join(OUT_DIR, fn)
        if not os.path.exists(fp):
            continue
        im = Image.open(fp).convert("RGB")
        # Crop canvas stage left of 330px sidebar!
        im_stage = im.crop((0, 0, im.width - 330, im.height))
        im_stage.thumbnail((cw - 12, ch - 34), Image.Resampling.LANCZOS)
        col, row = i % 3, i // 3
        px = 16 + col * (cw + 4)
        py = 48 + row * (ch + 4)
        sheet.paste(im_stage, (px + (cw - im_stage.width) // 2, py + 24))
        sd.text((px + 12, py + 4), label, fill=(224, 232, 255))
    sheet.save(os.path.join(OUT_DIR, "QA_LIVE_RIG_CONTACT_SHEET.png"))
    print(f"[DONE] Saved QA contact sheet to {os.path.join(OUT_DIR, 'QA_LIVE_RIG_CONTACT_SHEET.png')}")


if __name__ == "__main__":
    main()
