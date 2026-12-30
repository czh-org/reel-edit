"""Bind local QA to one rendered cut."""
import hashlib
import json
from pathlib import Path

from config import FPS


def fingerprints(c: dict, video: Path) -> dict:
    inputs = {k: v for k, v in c.items() if k != "timeline"}
    encoded = json.dumps(inputs, sort_keys=True, ensure_ascii=False).encode()
    result = {"config": hashlib.sha256(encoded).hexdigest()}
    for path in (video, video.parent / "fonts.json", video.parent / "overlay_qa.json"):
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(block)
        result[path.name] = digest.hexdigest()
    return result


def quality_errors(frames: int, decoded: int, overlay: dict, audio: dict) -> list:
    errors = []
    for k in ("safe_violations", "overlaps", "callout_boundary_violations"):
        if overlay[k]:
            errors.append("%s: %d" % (k, overlay[k]))
    if decoded != frames:
        errors.append("decoded frame count differs from timeline")
    if abs(audio["integrated_lufs"] + 14) > .5:
        errors.append("loudness is outside -14 +/- 0.5 LUFS")
    if audio["true_peak_dbfs"] > -1:
        errors.append("true peak exceeds -1 dBFS")
    if abs(audio["seconds"] - frames / FPS) > 2 / FPS:
        errors.append("audio duration differs from timeline by more than two frames")
    return errors
