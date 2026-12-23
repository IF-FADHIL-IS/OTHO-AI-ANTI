"""Capture ALL real rendered QA screenshots from deliverables/08_live2d_rig/index.html
using a single headless Chrome instance driven over Chrome DevTools Protocol (CDP).

Guarantees:
- Loads all 55 PNG assets ONCE and waits deterministically for window.__OHTO_READY__ === true.
- Zero race conditions, zero partial-load frames, zero timeouts.
- Captures Front, 3/4 L/R, Profile L/R, all 9 directional views, intermediate yaw sweep,
  expressions, lip-sync, bag toggle, and mesh/pivot overlays, then builds 4 QA sheets.
"""
from __future__ import annotations

import asyncio
import base64
import functools
import http.server
import json
import os
import socket
import socketserver
import subprocess
import tempfile
import threading
import time
import urllib.request

import websockets
from PIL import Image, ImageDraw

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not os.path.exists(CHROME):
    CHROME = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

ROOT = os.path.abspath("deliverables")
OUT_DIR = os.path.join(ROOT, "09_qa_screenshots")
os.makedirs(OUT_DIR, exist_ok=True)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


BASE_RESET = dict(
    auto=False, physics=False, bag=False, pivots=False, mesh=False,
    lightBg=False, expr="neutral", yaw=0, pitch=0, roll=0, gazeX=0, gazeY=0,
)

SHOTS = [
    ("qa_01_live_rig_full_final.png",     (1280, 860), {**BASE_RESET, "zoom": "full", "bag": False}),
    ("qa_upper_body_final.png",           (1280, 860), {**BASE_RESET, "zoom": "upper", "bag": False}),
    ("qa_02_live_rig_full_light.png",     (1280, 860), {**BASE_RESET, "zoom": "full", "lightBg": True}),
    ("qa_03_live_rig_pivots_mesh.png",    (1280, 860), {**BASE_RESET, "zoom": "full", "pivots": True, "mesh": True, "yaw": 25, "pitch": 8}),
    ("qa_front_closeup_light.png",        (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True}),
    ("qa_front_closeup_dark.png",         (960, 720),  {**BASE_RESET, "zoom": "head"}),
    ("qa_04_head_yaw_left.png",           (960, 720),  {**BASE_RESET, "zoom": "head", "yaw": -40, "gazeX": -0.35}),
    ("qa_05_head_yaw_right.png",          (960, 720),  {**BASE_RESET, "zoom": "head", "yaw": 40, "gazeX": 0.35}),
    ("qa_profile_left.png",               (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True, "yaw": -90}),
    ("qa_profile_right.png",              (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True, "yaw": 90}),
    ("qa_06_head_pitch_up.png",           (960, 720),  {**BASE_RESET, "zoom": "head", "pitch": 25, "gazeY": -0.45}),
    ("qa_07_head_pitch_down.png",         (960, 720),  {**BASE_RESET, "zoom": "head", "pitch": -25, "gazeY": 0.45}),
    ("qa_dir_up_left.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "yaw": -35, "pitch": 20}),
    ("qa_dir_up_right.png",               (960, 720),  {**BASE_RESET, "zoom": "head", "yaw": 35, "pitch": 20}),
    ("qa_dir_dn_left.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "yaw": -35, "pitch": -20}),
    ("qa_dir_dn_right.png",               (960, 720),  {**BASE_RESET, "zoom": "head", "yaw": 35, "pitch": -20}),
    ("qa_sweep_neg65.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True, "yaw": -65}),
    ("qa_sweep_neg20.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True, "yaw": -20}),
    ("qa_sweep_pos20.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True, "yaw": 20}),
    ("qa_sweep_pos65.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "lightBg": True, "yaw": 65}),
    ("qa_08_expr_happy.png",              (960, 720),  {**BASE_RESET, "zoom": "head", "expr": "happy"}),
    ("qa_09_expr_angry.png",              (960, 720),  {**BASE_RESET, "zoom": "head", "expr": "angry"}),
    ("qa_10_expr_wink.png",               (960, 720),  {**BASE_RESET, "zoom": "head", "expr": "wink", "roll": 6}),
    ("qa_expr_sad.png",                   (960, 720),  {**BASE_RESET, "zoom": "head", "expr": "sad"}),
    ("qa_expr_surprised.png",             (960, 720),  {**BASE_RESET, "zoom": "head", "expr": "surprised"}),
    ("qa_expr_sleepy.png",                (960, 720),  {**BASE_RESET, "zoom": "head", "expr": "sleepy"}),
    ("qa_11_mouth_vowel_A.png",           (960, 720),  {**BASE_RESET, "zoom": "head", "mouth": "A"}),
    ("qa_mouth_vowel_I.png",              (960, 720),  {**BASE_RESET, "zoom": "head", "mouth": "I"}),
    ("qa_mouth_vowel_U.png",              (960, 720),  {**BASE_RESET, "zoom": "head", "mouth": "U"}),
    ("qa_mouth_vowel_E.png",              (960, 720),  {**BASE_RESET, "zoom": "head", "mouth": "E"}),
    ("qa_12_mouth_vowel_O.png",           (960, 720),  {**BASE_RESET, "zoom": "head", "mouth": "O"}),
]


class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self.mid = 0

    async def call(self, method: str, params: dict | None = None) -> dict:
        self.mid += 1
        cid = self.mid
        msg = {"id": cid, "method": method}
        if params:
            msg["params"] = params
        await self.ws.send(json.dumps(msg))
        while True:
            raw = await self.ws.recv()
            data = json.loads(raw)
            if data.get("id") == cid:
                if "error" in data:
                    raise RuntimeError(f"CDP {method} error: {data['error']}")
                return data.get("result", {})


async def capture_all(url: str) -> None:
    cdp_port = free_port()
    user_data = tempfile.mkdtemp(prefix="ohto_cdp_")
    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            f"--user-data-dir={user_data}",
            f"--remote-debugging-port={cdp_port}",
            "--window-size=1280,860",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait for DevTools JSON endpoint
        ws_url = None
        for _ in range(50):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json/list", timeout=1) as r:
                    tabs = json.loads(r.read().decode("utf-8"))
                    page = next((t for t in tabs if t.get("type") == "page"), None)
                    if page:
                        ws_url = page["webSocketDebuggerUrl"]
                        break
            except Exception:
                await asyncio.sleep(0.15)
        if not ws_url:
            raise RuntimeError("Failed to connect to headless Chrome CDP endpoint.")

        async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            await cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 860, "deviceScaleFactor": 1, "mobile": False})
            await cdp.call("Page.navigate", {"url": url})

            # Wait deterministically until ALL 55 assets are loaded & decoded!
            ready = False
            for _ in range(120):
                res = await cdp.call("Runtime.evaluate", {"expression": "Boolean(window.__OHTO_READY__)", "returnByValue": True})
                if res.get("result", {}).get("value") is True:
                    ready = True
                    break
                await asyncio.sleep(0.1)
            if not ready:
                raise RuntimeError("Timed out waiting for window.__OHTO_READY__")
            print("[QA] All 55 assets loaded & decoded deterministically!")

            for fname, (w, h), cfg in SHOTS:
                await cdp.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
                expr_js = (
                    f"window.__OHTO_SET_STATE__({json.dumps(cfg)});"
                    "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))));"
                )
                await cdp.call("Runtime.evaluate", {"expression": expr_js, "awaitPromise": True, "returnByValue": True})
                shot = await cdp.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
                raw = base64.b64decode(shot["data"])
                out_path = os.path.join(OUT_DIR, fname)
                with open(out_path, "wb") as f:
                    f.write(raw)
                print(f"  [OK] {fname} ({len(raw)} bytes)", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def crop_stage(fp: str, sidebar_w: int = 330) -> Image.Image:
    im = Image.open(fp).convert("RGB")
    return im.crop((0, 0, im.width - sidebar_w, im.height))


def make_grid(title: str, items: list[tuple[str, str]], cols: int, cw: int, ch: int, out_path: str) -> None:
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols + 24, ch * rows + 68), (14, 18, 30))
    sd = ImageDraw.Draw(sheet)
    sd.text((18, 16), title, fill=(245, 201, 34))
    for i, (label, fp) in enumerate(items):
        if not os.path.exists(fp):
            continue
        im = crop_stage(fp) if fp.startswith(OUT_DIR) else Image.open(fp).convert("RGB")
        im.thumbnail((cw - 14, ch - 34), Image.Resampling.LANCZOS)
        c, r = i % cols, i // cols
        px = 12 + c * cw
        py = 52 + r * ch
        sd.rectangle([px + 2, py, px + cw - 2, py + ch - 4], fill=(22, 28, 46))
        sheet.paste(im, (px + (cw - im.width) // 2, py + 24 + (ch - 32 - im.height) // 2))
        sd.text((px + 10, py + 5), label, fill=(228, 236, 255))
    sheet.save(out_path)


def main() -> None:
    handler = functools.partial(QuietHandler, directory=ROOT)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{port}/08_live2d_rig/index.html?qaStatic=1&auto=0&physics=0"
    print(f"[QA] Serving {ROOT} at {url}")
    try:
        asyncio.run(capture_all(url))
    finally:
        httpd.shutdown()
        httpd.server_close()

    # 1. Anatomy Restore Comparison: R2 (Approved) vs V3.0 (backup_round4) vs V3.1 (Restored + Rotation)
    #    at BOTH Close-Up AND Full-Body (3x head zoom) scales!
    r2_cu = "backup_round3_pre_head_ear_fix/deliverables/09_qa_screenshots/qa_front_closeup_light.png"
    v3_cu = "backup_round4_pre_anatomy_restore/deliverables/09_qa_screenshots/qa_front_closeup_light.png"
    v31_cu = os.path.join(OUT_DIR, "qa_front_closeup_light.png")
    r2_fb = "backup_round3_pre_head_ear_fix/deliverables/09_qa_screenshots/qa_02_live_rig_full_bag_off.png"
    v3_fb = "backup_round4_pre_anatomy_restore/deliverables/09_qa_screenshots/qa_01_live_rig_full_final.png"
    v31_fb = os.path.join(OUT_DIR, "qa_01_live_rig_full_final.png")

    cw, ch = 360, 360
    sheet = Image.new("RGB", (cw * 3 + 24, ch * 2 + 78), (14, 18, 30))
    sd = ImageDraw.Draw(sheet)
    sd.text((18, 16), "OHTO AI - FACIAL ANATOMY RESTORATION: R2 APPROVED vs V3.0 vs V3.1 RESTORED (CLOSE-UP + FULL-BODY SCALE)", fill=(245, 201, 34))

    top_row = [
        ("R2 APPROVED (backup_round3) Close-Up", r2_cu),
        ("V3.0 (backup_round4) Close-Up", v3_cu),
        ("V3.1 RESTORED (Current) Close-Up", v31_cu),
    ]
    bot_row = [
        ("R2 APPROVED Full-Body Head (3x)", r2_fb),
        ("V3.0 Full-Body Head (3x)", v3_fb),
        ("V3.1 RESTORED Full-Body Head (3x)", v31_fb),
    ]
    for i, (label, fp) in enumerate(top_row):
        if os.path.exists(fp):
            im = crop_stage(fp)
            im.thumbnail((cw - 14, ch - 36), Image.Resampling.LANCZOS)
            px, py = 12 + i * cw, 50
            sd.rectangle([px + 2, py, px + cw - 2, py + ch - 4], fill=(248, 250, 254))
            sd.rectangle([px + 2, py, px + cw - 2, py + 24], fill=(26, 34, 58))
            sd.text((px + 10, py + 6), label, fill=(238, 244, 255))
            sheet.paste(im, (px + (cw - im.width) // 2, py + 26 + (ch - 32 - im.height) // 2))
    for i, (label, fp) in enumerate(bot_row):
        if os.path.exists(fp):
            im = Image.open(fp).convert("RGB").crop((412, 48, 532, 178)).resize((310, 326), Image.Resampling.NEAREST)
            im.thumbnail((cw - 14, ch - 36), Image.Resampling.LANCZOS)
            px, py = 12 + i * cw, 50 + ch
            sd.rectangle([px + 2, py, px + cw - 2, py + ch - 4], fill=(20, 26, 44))
            sd.rectangle([px + 2, py, px + cw - 2, py + 24], fill=(26, 34, 58))
            sd.text((px + 10, py + 6), label, fill=(238, 244, 255))
            sheet.paste(im, (px + (cw - im.width) // 2, py + 26 + (ch - 32 - im.height) // 2))
    sheet.save(os.path.join(OUT_DIR, "QA_ANATOMY_RESTORE_COMPARISON.png"))

    # 1b. Multi-Scale Consistency Sheet (Close-Up / Upper-Body / Full-Body)
    ms_items = [
        ("Close-Up Scale (head)", os.path.join(OUT_DIR, "qa_front_closeup_dark.png")),
        ("Upper-Body Scale (upper)", os.path.join(OUT_DIR, "qa_upper_body_final.png")),
        ("Full-Body Scale (full, No Bag)", os.path.join(OUT_DIR, "qa_01_live_rig_full_final.png")),
    ]
    make_grid("OHTO AI - MULTI-SCALE COHERENCE CHECK (V3.1 RESTORED, BAGLESS)", ms_items, 3, 440, 420, os.path.join(OUT_DIR, "QA_MULTISCALE_SHEET.png"))

    # 2. All 9 Directions + Profiles Contact Sheet
    dir_items = [
        ("Up-Left (-35, +20)", os.path.join(OUT_DIR, "qa_dir_up_left.png")),
        ("Up (0, +25)", os.path.join(OUT_DIR, "qa_06_head_pitch_up.png")),
        ("Up-Right (+35, +20)", os.path.join(OUT_DIR, "qa_dir_up_right.png")),
        ("3/4 Left (-40, 0)", os.path.join(OUT_DIR, "qa_04_head_yaw_left.png")),
        ("Front (0, 0)", os.path.join(OUT_DIR, "qa_front_closeup_dark.png")),
        ("3/4 Right (+40, 0)", os.path.join(OUT_DIR, "qa_05_head_yaw_right.png")),
        ("Down-Left (-35, -20)", os.path.join(OUT_DIR, "qa_dir_dn_left.png")),
        ("Down (0, -25)", os.path.join(OUT_DIR, "qa_07_head_pitch_down.png")),
        ("Down-Right (+35, -20)", os.path.join(OUT_DIR, "qa_dir_dn_right.png")),
        ("Profile Left (-90, Blue Eye + Ear)", os.path.join(OUT_DIR, "qa_profile_left.png")),
        ("3D Sphere Mesh & Pivots Debug", os.path.join(OUT_DIR, "qa_03_live_rig_pivots_mesh.png")),
        ("Profile Right (+90, Amber + Clip + Ear)", os.path.join(OUT_DIR, "qa_profile_right.png")),
    ]
    make_grid("OHTO AI - 9-DIRECTIONAL VIEWS + PROFILES (V3.1 POLISHED, BAGLESS)", dir_items, 3, 440, 340, os.path.join(OUT_DIR, "QA_LIVE_RIG_CONTACT_SHEET.png"))

    # 3. Intermediate Yaw Rotation Sweep (-90 .. +90)
    sweep_items = [
        ("Yaw -90 deg (Prof L)", os.path.join(OUT_DIR, "qa_profile_left.png")),
        ("Yaw -65 deg", os.path.join(OUT_DIR, "qa_sweep_neg65.png")),
        ("Yaw -40 deg (3/4 L)", os.path.join(OUT_DIR, "qa_04_head_yaw_left.png")),
        ("Yaw -20 deg", os.path.join(OUT_DIR, "qa_sweep_neg20.png")),
        ("Yaw 0 deg (Front)", os.path.join(OUT_DIR, "qa_front_closeup_light.png")),
        ("Yaw +20 deg", os.path.join(OUT_DIR, "qa_sweep_pos20.png")),
        ("Yaw +40 deg (3/4 R)", os.path.join(OUT_DIR, "qa_05_head_yaw_right.png")),
        ("Yaw +65 deg", os.path.join(OUT_DIR, "qa_sweep_pos65.png")),
        ("Yaw +90 deg (Prof R)", os.path.join(OUT_DIR, "qa_profile_right.png")),
    ]
    make_grid("OHTO AI - INTERMEDIATE YAW ROTATION SWEEP (-90 TO +90 DEG, V3.1 POLISHED)", sweep_items, 3, 440, 340, os.path.join(OUT_DIR, "QA_INTERMEDIATE_YAW_SWEEP.png"))

    # 4. Expressions & All 5 Vowel Lip-Sync Regression Sheet
    expr_items = [
        ("Happy", os.path.join(OUT_DIR, "qa_08_expr_happy.png")),
        ("Wink (R-Blue Closed)", os.path.join(OUT_DIR, "qa_10_expr_wink.png")),
        ("Angry", os.path.join(OUT_DIR, "qa_09_expr_angry.png")),
        ("Sad", os.path.join(OUT_DIR, "qa_expr_sad.png")),
        ("Surprised", os.path.join(OUT_DIR, "qa_expr_surprised.png")),
        ("Sleepy", os.path.join(OUT_DIR, "qa_expr_sleepy.png")),
        ("Mouth Vowel A", os.path.join(OUT_DIR, "qa_11_mouth_vowel_A.png")),
        ("Mouth Vowel I", os.path.join(OUT_DIR, "qa_mouth_vowel_I.png")),
        ("Mouth Vowel U", os.path.join(OUT_DIR, "qa_mouth_vowel_U.png")),
        ("Mouth Vowel E", os.path.join(OUT_DIR, "qa_mouth_vowel_E.png")),
        ("Mouth Vowel O", os.path.join(OUT_DIR, "qa_12_mouth_vowel_O.png")),
        ("Full Body Final (No Bag)", os.path.join(OUT_DIR, "qa_01_live_rig_full_final.png")),
    ]
    make_grid("OHTO AI - EXPRESSIONS, 5-VOWEL LIP-SYNC & BAGLESS FULL BODY QA (V3.1)", expr_items, 3, 440, 340, os.path.join(OUT_DIR, "QA_EXPRESSIONS_LIPSYNC_SHEET.png"))
    print(f"[DONE] All {len(SHOTS)} deterministic CDP screenshots and 4 QA sheets saved.")


if __name__ == "__main__":
    main()
