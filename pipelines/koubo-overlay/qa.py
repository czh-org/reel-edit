from __future__ import annotations

import io
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image, ImageDraw

from config import FPS, read_json, require, write_json
from render import output_name
from script_check import check_transcript, write_report


def loudness(video: Path) -> Dict[str, float]:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vn", "-af",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True)
    summary = p.stderr[p.stderr.rfind("Summary:"):]
    return {"integrated_lufs": float(re.search(r"I:\s+(-?[\d.]+)\s+LUFS", summary).group(1)),
            "true_peak_dbfs": float(re.search(r"Peak:\s+(-?[\d.]+)\s+dBFS", summary).group(1))}


def transcribe(video: Path, model_name: str) -> str:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ValueError("未安装 faster-whisper，无法重新转写成片。请运行 python -m pip install -r requirements-asr.txt，"
                         "或使用 --skip-asr 跳过转写（质检结果会标记为 incomplete）")
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(video), "-vn",
                                   "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
    audio = np.frombuffer(raw, np.float32)
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio, language="zh", beam_size=5, vad_filter=False)
    return "\n".join(s.text.strip() for s in segments)


def silence_report(c: Dict[str, Any], root: Path) -> List[Dict[str, Any]]:
    from config import media_path
    src = media_path(root, c["audio"]["source"])
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(src), "-vn",
                                   "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
    a = np.frombuffer(raw, np.float32)
    segments = c["audio"]["segments"]
    cuts = sorted(set([e for _, e in segments[:-1]] + [s for s, _ in segments[1:]]))
    result = []
    for t in cuts:
        x = a[max(0, int((t - .02) * 16000)):int((t + .02) * 16000)]
        db = float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)) if len(x) else 0.0
        result.append({"source_s": t, "rms_dbfs": round(db, 1), "quiet": db <= -30})
    return result


def scan(c: Dict[str, Any], video: Path) -> Dict[str, Any]:
    w, h = 108, 192
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", "scale=%d:%d" % (w, h),
                             "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE)
    dark, blue = [], []
    n = 0
    while True:
        raw = proc.stdout.read(w * h * 3)
        if not raw:
            break
        require(len(raw) == w * h * 3, "truncated video frame")
        f = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        for name, edge in (("top", f[:3]), ("bottom", f[-3:]), ("left", f[:, :3]), ("right", f[:, -3:])):
            if float(edge.mean()) < 12:
                dark.append({"frame": n, "edge": name})
        if c["checks"].get("blue_packaging", False):
            a = f.astype(np.int16)
            r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
            ratio = float(((b > r + 25) & (b > g + 5) & (b > 100)).mean())
            if ratio > .01:
                blue.append({"frame": n, "ratio": round(ratio, 3)})
        n += 1
    proc.stdout.close()
    require(proc.wait() == 0, "video decoding failed")
    return {"decoded_frames": n, "dark_edges": dark, "blue_candidates": blue}


def contact_sheet(c: Dict[str, Any], video: Path, path: Path) -> None:
    shots = c["shots"]
    cols = 4
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 270, rows * 504), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for i, s in enumerate(shots):
        f = min(s["end"] - 1, s["first"] + min(12, (s["end"] - s["first"]) // 2))
        b = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "%.4f" % (f / FPS), "-i", str(video),
                                     "-frames:v", "1", "-vf", "scale=270:480", "-f", "image2pipe", "-vcodec", "png", "-"])
        x, y = (i % cols) * 270, (i // cols) * 504
        sheet.paste(Image.open(io.BytesIO(b)).convert("RGB"), (x, y))
        d.text((x + 6, y + 484), "%d  %s  %.2fs" % (i + 1, s["type"], f / FPS), fill="white")
    sheet.save(path, quality=90)


def run_qa(c: Dict[str, Any], root: Path, work: Path, model: str = "medium", skip_asr: bool = False) -> Dict[str, Any]:
    video = work / (output_name(c) + ".mp4")
    require(video.is_file(), "rendered video not found")
    overlay = read_json(work / "overlay_qa.json")
    fonts = read_json(work / "fonts.json")
    scanned = scan(c, video)
    audio = loudness(video)
    cuts = silence_report(c, root)
    errors: List[str] = []
    warnings: List[str] = []
    for k in ("safe_violations", "overlaps", "callout_boundary_violations"):
        if overlay[k]:
            errors.append("%s: %d" % (k, overlay[k]))
    if fonts["failures"] or any(f not in ("MiSans", "Geist") for f in fonts["used"]):
        errors.append("font fallback detected")
    if scanned["decoded_frames"] != c["timeline"].frames:
        errors.append("decoded frame count differs from timeline")
    if scanned["dark_edges"]:
        errors.append("dark frame edges detected; inspect for filler")
    if scanned["blue_candidates"]:
        warnings.append("blue pixels detected; manually verify there is no forbidden packaging")
    if abs(audio["integrated_lufs"] + 14) > .5:
        errors.append("loudness is outside -14 +/- 0.5 LUFS")
    if audio["true_peak_dbfs"] > -1:
        errors.append("true peak exceeds -1 dBFS")
    if any(not x["quiet"] for x in cuts):
        warnings.append("one or more audio cuts are not below -30 dBFS; listen to the splice")
    transcript = "" if skip_asr else transcribe(video, model)
    if skip_asr:
        warnings.append("re-transcription skipped; QA is incomplete")
    else:
        require(bool(transcript.strip()), "re-transcription returned no text")
        (work / "transcript.txt").write_text(transcript + "\n", encoding="utf-8")
        errors.extend(check_transcript(c, transcript))
    script = write_report(c, work / "script-check.md", transcript)
    errors.extend(script["errors"])
    warnings.extend(script["warnings"])
    contact_sheet(c, video, work / "qa_sheet.jpg")
    result = {
        "status": "failed" if errors else ("incomplete" if skip_asr else "needs_visual_review"),
        "errors": errors, "warnings": warnings,
        "overlay": overlay, "fonts": fonts, "audio": audio, "audio_cuts": cuts,
        "video": scanned,
        "manual_review": ["全片检查边缘是否有模糊填充或空白", "检查禁出包装、手部遮挡和碳水画面",
                          "检查花字是否遮挡人脸或商品标签", "对照脚本核对字幕和实际口播"],
    }
    write_json(work / "qa_report.json", result)
    return result
