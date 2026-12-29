#!/usr/bin/env python3
"""Record a ~2-Minute (1920x1200 @ 30fps H.264 + 128k AAC) Sarvam-Bulbul-Narrated 6-Scene
HD Product Walkthrough MP4 (`extra/bachatsetu-walkthrough.mp4`), Autoplay README Preview GIF
(`extra/bachatsetu-preview.gif`), and Public TTS Prosody Sample (`extra/bulbul_pharma_pin_sample.mp3`)
against the live BachatSetu v2.7 FastAPI app using headless Chrome CDP + Sarvam Bulbul + ffmpeg.
"""

from __future__ import annotations

import asyncio
import base64
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import websockets

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

OUT_MP4 = ROOT_DIR / "extra" / "bachatsetu-walkthrough.mp4"
OUT_GIF = ROOT_DIR / "extra" / "bachatsetu-preview.gif"
OUT_TTS_SAMPLE = ROOT_DIR / "extra" / "bulbul_pharma_pin_sample.mp3"

FPS = 30

SCENES = [
    {
        "id": "scene1",
        "step": "Scene 1/6 · The Indian Household Medicine Problem & Multi-Member Savings",
        "caption": "Delhi Family Rx (Father 72 + Mother 68) drops ₹1,481 → ₹197/mo (₹15,407/yr saved · 86.7% off)",
        "narration_en": (
            "Over sixty percent of healthcare spending in India goes out of pocket toward branded chronic medicines. "
            "BachatSetu helps Indian families cut monthly medicine and utility bills by up to eighty percent safely. "
            "On Screen One, a Delhi prescription for Father and Mother drops from fourteen hundred eighty one Rupees "
            "to one hundred ninety seven Rupees a month, saving over fifteen thousand Rupees every year."
        ),
    },
    {
        "id": "scene2",
        "step": "Scene 2/6 · Dual-Layer Samyama Graph + Sarvam Prism Clinical Safety Gate",
        "caption": "Flags Grandfather's Aspirin + Clopidogrel interaction & blocks Child (6) non-equivalent suspension at ₹0",
        "narration_en": (
            "Standard chatbots hallucinate wrong dosages and drop combination salts. BachatSetu combines pure Rust "
            "Samyama Graph composition edges with Sarvam Prism System One calibrated probability verification. "
            "Here, it flags an Aspirin plus Clopidogrel bleeding advisory for Grandfather, while safely blocking "
            "a non equivalent pediatric antibiotic suspension for a six year old child with zero Rupees counted."
        ),
    },
    {
        "id": "scene3",
        "step": "Scene 3/6 · 2027 Carryover-Aware Strip Ledger, 22,306 PIN Kendras & Subsidies",
        "caption": "Simulates integer 10s/14s/15s pharmacy strips + PIN 411001 Kendra GPS maps + Maharashtra solar cover",
        "narration_en": (
            "Because real pharmacy strips come in packs of ten, fourteen, or fifteen tablets, our 2027 Resolution "
            "Ledger simulates exact monthly strip purchases with tablet carryover, alongside calendar reminders and "
            "offline HTML doctor dossiers. Entering any six digit PIN code locates the nearest official Jan Aushadhi "
            "Kendra with Google Maps directions and state locked rooftop solar and health subsidies."
        ),
    },
    {
        "id": "scene4",
        "step": "Scene 4/6 · Saaras v4, Sarvam Dictate Self-Correction & Bulbul Regional Voice",
        "caption": "Drops retracted 'Telma 20, no sorry, Telma 40' in /v2/dictate + consent-gated Caregiver Voice Clone",
        "narration_en": (
            "Families can speak in eleven Indian languages via Saaras v4, or dictate prescriptions with Sarvam Dictate, "
            "which safely drops retracted spoken dosages like Telma twenty corrected to Telma forty. "
            "Bulbul and consent gated Content Studio voice cloning then speak the verified savings aloud:"
        ),
        "narration_hi": "जन औषधि से आपके परिवार को हर साल पंद्रह हज़ार रुपये की सुरक्षित बचत होगी।",
    },
    {
        "id": "scene5",
        "step": "Scene 5/6 · Document AI & Gemma 4 Bill Scan + Deployed Cowork (/mcp) & Samvaad",
        "caption": "Scans pharmacy invoices + runs Indus Cowork Agent v5 over 5-tool HTTP /mcp + live WSS Samvaad Helpline",
        "narration_en": (
            "Citizens can also snap any pharmacy photo or multi page PDF invoice using Token Factory Gemma Four Vision "
            "and Sarvam Document AI. For recurring monthly audits and phone support, our deployed Indus Cowork Managed "
            "Agent calls our five tool Streamable HTTP MCP server live, while our deployed Samvaad Voice Agent powers "
            "an eleven language helpline."
        ),
    },
    {
        "id": "scene6",
        "step": "Scene 6/6 · Reproducible 1,000-Query Google Colab GPU Benchmark (11/11 Stack)",
        "caption": "100% Exact Salt Match (11 langs) · 100% Safety Trap Rejection · 0 Cross-State Leaks · 24/24 Pytest",
        "narration_en": (
            "Evaluated across one thousand queries and twenty four thousand vectors on Google Colab GPU, BachatSetu "
            "achieves one hundred percent clinical dosage safety and zero cross state leaks across all eleven Sarvam "
            "AI products. Try BachatSetu live today with zero sign up."
        ),
    },
]


def probe_duration_sec(audio_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        text=True,
    ).strip()
    return float(out)


def synthesize_all_audio(work_dir: Path) -> tuple[Path, list[int]]:
    """Synthesize per-scene Sarvam Bulbul voiceovers, normalize to 44.1kHz mono WAV + 0.45s breath pauses."""
    from bachatsetu.sarvam_client import SarvamGateway

    gw = SarvamGateway()
    assert gw.has_key(), "SARVAM_API_KEY required to synthesize Bulbul narration"

    # Also synthesize the public pharmaceutical + PIN prosody sample MP3 for TTS feedback form
    sample_prompt = (
        "Hello doctor prescription note. First write Telma-AM thirty tablets and Glycomet-GP 2 thirty tablets "
        "every month for my father in Delhi PIN code 110001, saving Rs. 15,407 per year at PMBJK00455."
    )
    s_res = gw.synthesize_speech_bulbul(sample_prompt, language_code="en-IN")
    if s_res.get("ok") and s_res.get("audio_base64"):
        OUT_TTS_SAMPLE.write_bytes(base64.b64decode(s_res["audio_base64"]))
        print(f"Saved public TTS feedback sample -> {OUT_TTS_SAMPLE} ({OUT_TTS_SAMPLE.stat().st_size} B)")

    scene_wavs: list[Path] = []
    scene_frame_counts: list[int] = []

    pause_wav = work_dir / "pause.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.45", str(pause_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )

    for idx, sc in enumerate(SCENES):
        en_mp3 = work_dir / f"sc_{idx}_en.mp3"
        res_en = gw.synthesize_speech_bulbul(sc["narration_en"], language_code="en-IN")
        assert res_en.get("ok") and res_en.get("audio_base64"), f"Bulbul failed on scene {idx}: {res_en}"
        en_mp3.write_bytes(base64.b64decode(res_en["audio_base64"]))

        parts = [en_mp3]
        if sc.get("narration_hi"):
            hi_mp3 = work_dir / f"sc_{idx}_hi.mp3"
            res_hi = gw.synthesize_speech_bulbul(sc["narration_hi"], language_code="hi-IN")
            if res_hi.get("ok") and res_hi.get("audio_base64"):
                hi_mp3.write_bytes(base64.b64decode(res_hi["audio_base64"]))
                parts.append(hi_mp3)

        part_wavs = []
        for p_i, mp3_p in enumerate(parts):
            pw = work_dir / f"sc_{idx}_p{p_i}.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(mp3_p), "-ar", "44100", "-ac", "1", str(pw)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            part_wavs.append(pw)
        part_wavs.append(pause_wav)

        concat_list = work_dir / f"sc_{idx}_list.txt"
        concat_list.write_text("\n".join(f"file '{p}'" for p in part_wavs), encoding="utf-8")
        sc_wav = work_dir / f"scene_{idx}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(sc_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        )
        dur = probe_duration_sec(sc_wav)
        frames = max(90, int(round(dur * FPS)))
        print(f"  {sc['id']}: {dur:.2f}s -> {frames} frames")
        scene_wavs.append(sc_wav)
        scene_frame_counts.append(frames)

    master_list = work_dir / "master_audio_list.txt"
    master_list.write_text("\n".join(f"file '{p}'" for p in scene_wavs), encoding="utf-8")
    master_wav = work_dir / "master_narration.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(master_list), "-c", "copy", str(master_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )
    total_dur = probe_duration_sec(master_wav)
    print(f"Total Bulbul narration duration: {total_dur:.2f}s ({sum(scene_frame_counts)} frames @ {FPS}fps)")
    return master_wav, scene_frame_counts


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


async def capture_scenes(app_url: str, frames_dir: Path, scene_frames: list[int]) -> tuple[int, list[int]]:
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
    gif_sample_indices: list[int] = []

    def write_frames(png_bytes: bytes, count: int, include_in_gif: bool = False) -> None:
        nonlocal frame_idx
        for i in range(max(1, count)):
            dst = frames_dir / f"frame_{frame_idx:05d}.png"
            dst.write_bytes(png_bytes)
            if include_in_gif and (i % 6 == 0):
                gif_sample_indices.append(frame_idx)
            frame_idx += 1

    try:
        ws_url = None
        for _ in range(35):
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
            await cdp_send(
                ws,
                mid,
                "Emulation.setDeviceMetricsOverride",
                {"width": 1920, "height": 1200, "deviceScaleFactor": 1, "mobile": False},
            )
            mid += 1

            async def wait_for_banner(timeout_s: float = 14.0) -> None:
                nonlocal mid
                deadline = time.monotonic() + timeout_s
                while time.monotonic() < deadline:
                    ev = await cdp_send(
                        ws,
                        mid,
                        "Runtime.evaluate",
                        {"expression": "Boolean(document.querySelector('#resultsArea .savings-banner'))", "returnByValue": True},
                    )
                    mid += 1
                    if ev.get("result", {}).get("value") is True:
                        await asyncio.sleep(0.3)
                        return
                    await asyncio.sleep(0.35)

            await wait_for_banner(14.0)

            async def set_banner(step_txt: str, title_txt: str) -> None:
                nonlocal mid
                js = f"""(() => {{
                    let b = document.getElementById('demoOverlayBadge');
                    if (!b) {{
                        b = document.createElement('div');
                        b.id = 'demoOverlayBadge';
                        b.style.cssText = 'position:fixed;bottom:20px;left:50%;transform:translateX(-50%);z-index:9999;background:rgba(15,23,42,0.94);color:#fff;padding:12px 22px;border-radius:14px;box-shadow:0 12px 32px rgba(0,0,0,0.38);border:1.5px solid #34D399;font-family:Plus Jakarta Sans,sans-serif;max-width:1180px;width:92%;text-align:center;';
                        document.body.appendChild(b);
                    }}
                    b.innerHTML = '<div style="font-size:12px;font-weight:800;color:#34D399;text-transform:uppercase;letter-spacing:0.06em">' + {json.dumps(step_txt)} + '</div>' +
                                  '<div style="font-size:15.5px;font-weight:700;margin-top:3px">' + {json.dumps(title_txt)} + '</div>';
                }})()"""
                await cdp_send(ws, mid, "Runtime.evaluate", {"expression": js})
                mid += 1

            async def snap() -> bytes:
                nonlocal mid
                res = await cdp_send(ws, mid, "Page.captureScreenshot", {"format": "png"})
                mid += 1
                return base64.b64decode(res["data"])

            async def run_Visual_Choreography(target_frames: int, keyframes: list[tuple[str, float]]) -> None:
                """Distribute `target_frames` cleanly across `(js_action, weight)` steps so audio & visuals stay locked."""
                nonlocal mid
                start_f = frame_idx
                tot_w = sum(w for _, w in keyframes)
                for k_i, (js_cmd, w) in enumerate(keyframes):
                    if js_cmd:
                        await cdp_send(ws, mid, "Runtime.evaluate", {"expression": js_cmd})
                        mid += 1
                        await asyncio.sleep(0.35)
                    if k_i == len(keyframes) - 1:
                        alloc = max(1, (start_f + target_frames) - frame_idx)
                    else:
                        alloc = max(1, int(round(target_frames * (w / tot_w))))
                    write_frames(await snap(), alloc, include_in_gif=(k_i in (0, 1)))

            # SCENE 1: Problem + Multi-Member Chronic Family Savings (Preset 0)
            await set_banner(SCENES[0]["step"], SCENES[0]["caption"])
            await run_Visual_Choreography(
                scene_frames[0],
                [
                    ("window.scrollTo(0, 0)", 0.36),
                    ("window.scrollTo(0, 340)", 0.34),
                    ("window.scrollTo(0, 680)", 0.30),
                ],
            )

            # SCENE 2: Dual-Layer Samyama Graph + Sarvam Prism Clinical Safety Gate (Preset 3)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "window.scrollTo(0,0); document.getElementById('resultsArea').innerHTML=''; loadPreset(3);"})
            mid += 1
            await wait_for_banner(12.0)
            await set_banner(SCENES[1]["step"], SCENES[1]["caption"])
            await run_Visual_Choreography(
                scene_frames[1],
                [
                    ("window.scrollTo(0, 290)", 0.35),
                    ("window.scrollTo(0, 760)", 0.35),
                    ("window.scrollTo(0, 1280)", 0.30),
                ],
            )

            # SCENE 3: 2027 Carryover Strip Ledger + 22,306 PIN Kendras + Maharashtra Solar Cover (Preset 2)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "window.scrollTo(0,0); document.getElementById('resultsArea').innerHTML=''; loadPreset(2);"})
            mid += 1
            await wait_for_banner(12.0)
            await set_banner(SCENES[2]["step"], SCENES[2]["caption"])
            await run_Visual_Choreography(
                scene_frames[2],
                [
                    ("window.scrollTo(0, 300)", 0.30),
                    ("window.scrollTo(0, 860)", 0.38),
                    ("window.scrollTo(0, 1520)", 0.32),
                ],
            )

            # SCENE 4: Voice, Sarvam Dictate Self-Correction & Caregiver Voice Clone
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "window.scrollTo(0, 260); switchMode('voice');"})
            mid += 1
            await asyncio.sleep(0.4)
            await set_banner(SCENES[3]["step"], SCENES[3]["caption"])
            s4_start = frame_idx
            write_frames(await snap(), max(1, int(scene_frames[3] * 0.25)), include_in_gif=True)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "runDictateSelfCorrectionDemo();"})
            mid += 1
            await asyncio.sleep(3.5)
            await wait_for_banner(14.0)
            await set_banner(SCENES[3]["step"], SCENES[3]["caption"])
            write_frames(await snap(), max(1, int(scene_frames[3] * 0.45)), include_in_gif=True)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "openModal('caregiverModal'); document.getElementById('caregiverConsentChk').checked = true;"})
            mid += 1
            await asyncio.sleep(0.4)
            write_frames(await snap(), max(1, (s4_start + scene_frames[3]) - frame_idx))
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "openModal(null);"})
            mid += 1

            # SCENE 5: Bill Photo/PDF Vision Scan + Screen-1 Cowork Tab + Samvaad Live WSS Helpline
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "window.scrollTo(0, 260); switchMode('scan'); generateAndScanSampleInvoice();"})
            mid += 1
            await asyncio.sleep(3.0)
            await wait_for_banner(12.0)
            await set_banner(SCENES[4]["step"], SCENES[4]["caption"])
            s5_start = frame_idx
            write_frames(await snap(), max(1, int(scene_frames[4] * 0.34)), include_in_gif=True)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "switchMode('cowork');"})
            mid += 1
            await asyncio.sleep(0.4)
            write_frames(await snap(), max(1, int(scene_frames[4] * 0.33)), include_in_gif=True)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "openModal('agentsModal'); mintLiveSamvaadCallSession();"})
            mid += 1
            await asyncio.sleep(1.5)
            write_frames(await snap(), max(1, (s5_start + scene_frames[4]) - frame_idx))

            # SCENE 6: 1,000-Query 5-Split Colab GPU Benchmark & Doctor Checklist
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "openModal('evalModal');"})
            mid += 1
            await asyncio.sleep(0.5)
            await set_banner(SCENES[5]["step"], SCENES[5]["caption"])
            s6_start = frame_idx
            write_frames(await snap(), max(1, int(scene_frames[5] * 0.65)), include_in_gif=True)
            await cdp_send(ws, mid, "Runtime.evaluate", {"expression": "openModal(null); window.scrollTo(0, 0);"})
            mid += 1
            await asyncio.sleep(0.4)
            write_frames(await snap(), max(1, (s6_start + scene_frames[5]) - frame_idx))

        return frame_idx, gif_sample_indices
    finally:
        chrome_proc.terminate()
        try:
            chrome_proc.wait(timeout=5)
        except Exception:
            chrome_proc.kill()
        shutil.rmtree(chrome_tmp, ignore_errors=True)


def main() -> None:
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    from dotenv import load_dotenv

    load_dotenv("/home/vm-1/projects/.env")
    load_dotenv(ROOT_DIR / ".env")

    env = dict(os.environ)
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "18765"],
        cwd=ROOT_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(45):
            try:
                if urllib.request.urlopen("http://127.0.0.1:18765/healthz", timeout=2).status == 200:
                    break
            except Exception:
                time.sleep(0.3)

        with tempfile.TemporaryDirectory(prefix="bachat_frames_") as fdir:
            frames_path = Path(fdir)
            master_wav, scene_frames = synthesize_all_audio(frames_path)
            total_frames, _ = asyncio.run(capture_scenes("http://127.0.0.1:18765/", frames_path, scene_frames))
            print(f"Captured {total_frames} 1920x1200 frames ({total_frames / FPS:.1f}s @ {FPS}fps)")

            # 1. Encode crisp 1920x1200 @ 30fps H.264 + 128k AAC MP4 with +faststart
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-framerate",
                    str(FPS),
                    "-i",
                    str(frames_path / "frame_%05d.png"),
                    "-i",
                    str(master_wav),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "medium",
                    "-crf",
                    "18",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(OUT_MP4),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )

            # 2. Compact 20-second fast-loading README preview GIF (2-pass palettegen, 1.5fps across full tour -> <4 MB)
            palette = frames_path / "palette.png"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(OUT_MP4),
                    "-vf",
                    "setpts=0.18*PTS,fps=6,scale=920:-1:flags=lanczos,palettegen=stats_mode=diff",
                    str(palette),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(OUT_MP4),
                    "-i",
                    str(palette),
                    "-lavfi",
                    "setpts=0.18*PTS,fps=6,scale=920:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                    str(OUT_GIF),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )

        mp4_dur = probe_duration_sec(OUT_MP4)
        print(f"MP4: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024 * 1024):.2f} MB, duration={mp4_dur:.1f}s)")
        print(f"GIF: {OUT_GIF} ({OUT_GIF.stat().st_size / (1024 * 1024):.2f} MB)")
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()


if __name__ == "__main__":
    main()
