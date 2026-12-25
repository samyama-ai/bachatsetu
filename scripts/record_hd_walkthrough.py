#!/usr/bin/env python3
"""Record a crisp 1920x1200 @ 30fps (>= 4 Mbps H.264) 5-Scene Product Walkthrough MP4
(`extra/bachatsetu-walkthrough.mp4`) and Autoplay GitHub README Preview GIF (`extra/bachatsetu-preview.gif`)
against the live BachatSetu v2.0 FastAPI app using headless Chrome CDP + ffmpeg.
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image
import websockets

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT_DIR / "extra" / "bachatsetu-walkthrough.mp4"
OUT_GIF = ROOT_DIR / "extra" / "bachatsetu-preview.gif"


async def cdp_send(ws, msg_id: int, method: str, params: dict | None = None) -> dict:
    payload: dict = {"id": msg_id, "method": method}
    if params:
        payload["params"] = params
    await ws.send(json.dumps(payload))
    while True:
        data = json.loads(await ws.recv())
        if data.get("id") == msg_id:
            if "error" in data:
                raise RuntimeError(f"CDP {method} error: {data['error']}")
            return data.get("result", {})


async def capture_scenes(app_url: str, frames_dir: Path) -> int:
    chrome_tmp = tempfile.mkdtemp(prefix="bachat_chrome_")
    chrome_proc = subprocess.Popen(
        [
            "google-chrome",
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--window-size=1920,1200",
            "--force-device-scale-factor=1",
            "--remote-debugging-port=19229",
            f"--user-data-dir={chrome_tmp}",
            app_url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    frame_idx = 0

    def write_repeated_frame(png_bytes: bytes, count: int) -> None:
        nonlocal frame_idx
        for _ in range(count):
            dst = frames_dir / f"frame_{frame_idx:05d}.png"
            dst.write_bytes(png_bytes)
            frame_idx += 1

    try:
        ws_url = None
        for _ in range(30):
            try:
                tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:19229/json/list", timeout=2).read())
                page_tab = next((t for t in tabs if t.get("type") == "page"), None)
                if page_tab and page_tab.get("webSocketDebuggerUrl"):
                    ws_url = page_tab["webSocketDebuggerUrl"]
                    break
            except Exception:
                pass
            time.sleep(0.3)
        if not ws_url:
            raise RuntimeError("Could not connect to headless Chrome CDP port 19229")

        async with websockets.connect(ws_url, max_size=25_000_000) as ws:
            mid = 1
            await cdp_send(ws, mid, "Emulation.setDeviceMetricsOverride", {
                "width": 1920, "height": 1200, "deviceScaleFactor": 1, "mobile": False
            })
            mid += 1

            async def wait_for_banner(timeout_s: float = 12.0) -> None:
                nonlocal mid
                deadline = time.monotonic() + timeout_s
                while time.monotonic() < deadline:
                    ev = await cdp_send(ws, mid, "Runtime.evaluate", {
                        "expression": "Boolean(document.querySelector('#resultsArea .savings-banner'))",
                        "returnByValue": True,
                    })
                    mid += 1
                    if ev.get("result", {}).get("value") is True:
                        await asyncio.sleep(0.25)
                        return
                    await asyncio.sleep(0.35)

            await wait_for_banner(12.0)

            async def set_banner(step_txt: str, title_txt: str) -> None:
                nonlocal mid
                js = f"""(() => {{
                    let b = document.getElementById('demoOverlayBadge');
                    if (!b) {{
                        b = document.createElement('div');
                        b.id = 'demoOverlayBadge';
                        b.style.cssText = 'position:fixed;bottom:22px;right:24px;z-index:9999;background:rgba(15,23,42,0.92);color:#fff;padding:12px 18px;border-radius:14px;box-shadow:0 12px 32px rgba(0,0,0,0.35);border:1.5px solid #34D399;font-family:Plus Jakarta Sans,sans-serif;max-width:560px;';
                        document.body.appendChild(b);
                    }}
                    b.innerHTML = '<div style="font-size:11.5px;font-weight:800;color:#34D399;text-transform:uppercase;letter-spacing:0.06em">{step_txt}</div>' +
                                  '<div style="font-size:14.5px;font-weight:700;margin-top:2px">{title_txt}</div>';
                }})()"""
                await cdp_send(ws, mid, "Runtime.evaluate", {"expression": js})
                mid += 1

            async def snap() -> bytes:
                nonlocal mid
                res = await cdp_send(ws, mid, "Page.captureScreenshot", {"format": "png"})
                mid += 1
                return base64.b64decode(res["data"])

            async def smooth_scroll(y_from: int, y_to: int, steps: int, hold_per_step: int = 2) -> None:
                nonlocal mid
                for s in range(steps + 1):
                    y = int(y_from + (y_to - y_from) * (s / max(1, steps)))
                    await cdp_send(ws, mid, "Runtime.evaluate", {"expression": f"window.scrollTo(0, {y})"})
                    mid += 1
                    await asyncio.sleep(0.04)
                    write_repeated_frame(await snap(), hold_per_step)

            # SCENE 1: Preset 0 (Delhi Chronic Diabetes + BP Rx -> Rs 15,407/yr + Hindi Summary + PMBJK00455 Kendra)
            await set_banner(
                "Scene 1/5 · Chronic Family Medicine Savings (Hindi · PIN 110001)",
                "4 monthly medicines drop ₹1,481 → ₹197/mo (₹15,407/yr saved · 86.7% off) with Sarvam Prism verification"
            )
            await asyncio.sleep(0.3)
            write_repeated_frame(await snap(), 55)  # 1.8s at top with green banner already loaded!
            await smooth_scroll(0, 1080, steps=22, hold_per_step=2)  # Smooth scroll through SVG graph, Rx cards & PIN 110001 Kendras
            write_repeated_frame(await snap(), 55)  # 1.8s hold on Kendras & Subsidies
            await smooth_scroll(1080, 0, steps=10, hold_per_step=1)

            # SCENE 2: Preset 1 (Tamil Nadu Rx -> Strict :APPLICABLE_IN State-Locked Subsidies & Chennai 600004 Kendras)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "document.getElementById('resultsArea').innerHTML=''; loadPreset(1);"})
            mid += 1
            await wait_for_banner(10.0)
            await set_banner(
                "Scene 2/5 · Strict State-Locked Subsidies & Pack Normalization (Tamil · PIN 600004)",
                "Per-tablet price normalization + Samyama Graph (:APPLICABLE_IN) guarantees 100% Tamil Nadu state validity"
            )
            write_repeated_frame(await snap(), 50)
            await smooth_scroll(0, 1050, steps=20, hold_per_step=2)
            write_repeated_frame(await snap(), 55)
            await smooth_scroll(1050, 0, steps=10, hold_per_step=1)

            # SCENE 3: Preset 3 (Clinical Safety Guardrail + Multi-Drug Interaction Alert)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "document.getElementById('resultsArea').innerHTML=''; loadPreset(3);"})
            mid += 1
            await wait_for_banner(10.0)
            await set_banner(
                "Scene 3/5 · Clinical Safety Guardrail & Drug-Drug Interaction Check",
                "Blocks non-equivalent pediatric suspension (₹0 counted) & flags Aspirin + Clopidogrel bleeding monitor"
            )
            write_repeated_frame(await snap(), 55)
            await smooth_scroll(0, 520, steps=16, hold_per_step=2)
            write_repeated_frame(await snap(), 60)
            await smooth_scroll(520, 0, steps=10, hold_per_step=1)

            # SCENE 4: Live Camera Bill Vision Scan (Gemma 4 Vision -> Auto-detects Pune PIN 411001 & 4 Rx items)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "switchMode('scan'); generateAndScanSampleInvoice();"})
            mid += 1
            await set_banner(
                "Scene 4/5 · Live Pharmacy Invoice Vision Scan (Sarvam Token Factory Gemma 4)",
                "Extracts 4 line items, Maharashtra state & PIN 411001 in <1s → maps exact PMBJP generics & Pune stores"
            )
            await asyncio.sleep(3.2)
            write_repeated_frame(await snap(), 75)

            # SCENE 5: 1,000-Query 5-Split Colab Benchmark & 7-Product Sarvam Stack Modal
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "openModal('evalModal')"})
            mid += 1
            await set_banner(
                "Scene 5/5 · Reproducible 1,000-Query 5-Split Benchmark & 24,000 Dense Vectors",
                "100% Exact Salt+Strength · 100% Trap Rejection · 98.33% Phonetic Voice · 22,306 Official PMBJP Kendras"
            )
            await asyncio.sleep(0.5)
            write_repeated_frame(await snap(), 90)

        return frame_idx
    finally:
        chrome_proc.terminate()
        try:
            chrome_proc.wait(timeout=5)
        except Exception:
            chrome_proc.kill()
        shutil.rmtree(chrome_tmp, ignore_errors=True)


def main() -> None:
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, "/home/vm-1/projects/work_ws/samyama-tools")
    try:
        from common import envstore
        key = envstore.load_env_file().get("SARVAM_API_KEY", "")
        if key:
            os.environ["SARVAM_API_KEY"] = key
    except Exception:
        pass

    env = dict(os.environ)
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "18765"],
        cwd=ROOT_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(40):
            try:
                if urllib.request.urlopen("http://127.0.0.1:18765/healthz", timeout=2).status == 200:
                    break
            except Exception:
                time.sleep(0.3)

        with tempfile.TemporaryDirectory(prefix="bachat_frames_") as fdir:
            frames_path = Path(fdir)
            total_frames = asyncio.run(capture_scenes("http://127.0.0.1:18765/", frames_path))
            print(f"Captured {total_frames} 1920x1200 frames ({total_frames/30:.1f}s @ 30fps)")

            # 1. Encode high-sharpness 1920x1200 @ 30fps H.264 MP4 (tuned for UI/text crispness on LinkedIn & X)
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-framerate", "30",
                    "-i", str(frames_path / "frame_%05d.png"),
                    "-c:v", "libx264",
                    "-preset", "slow",
                    "-crf", "16",
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    str(OUT_MP4),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )

            # 2. Encode crisp autoplay 960x600 README preview GIF (2-pass palettegen)
            palette = frames_path / "palette.png"
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-framerate", "30",
                    "-i", str(frames_path / "frame_%05d.png"),
                    "-vf", "fps=10,scale=960:-1:flags=lanczos,palettegen=stats_mode=diff",
                    str(palette),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-framerate", "30",
                    "-i", str(frames_path / "frame_%05d.png"),
                    "-i", str(palette),
                    "-lavfi", "fps=10,scale=960:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                    str(OUT_GIF),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )

        print(f"MP4: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.2f} MB)")
        print(f"GIF: {OUT_GIF} ({OUT_GIF.stat().st_size / (1024*1024):.2f} MB)")
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()


if __name__ == "__main__":
    main()
