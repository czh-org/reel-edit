from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image

from config import (CROSSFADE, FPS, GRADE, H, SAFE, W, interval,
                    media_path, require, subtitle_at, write_json)
from overlays import render_overlays


def run(cmd: List[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True)


def probe(path: Path) -> Dict[str, Any]:
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,nb_frames,r_frame_rate",
         "-of", "json", str(path)]))


def frame_filter(s: Dict[str, Any]) -> str:
    z = float(s.get("zoom", 1))
    sw, sh = int(round(W * z / 2)) * 2, int(round(H * z / 2)) * 2
    ax, ay = s.get("anchor", [0.5, 0.5])
    pre = {"none": "", "cw": "transpose=1,", "ccw": "transpose=2,"}[s.get("rotate", "none")]
    return (pre + "scale=%d:%d:force_original_aspect_ratio=increase," % (sw, sh)
            + "crop=%d:%d:(iw-ow)*%.6f:(ih-oh)*%.6f" % (W, H, ax, ay))


def video_frames(path: Path) -> int:
    return int(subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)]).decode().strip())


def build_base(c: Dict[str, Any], root: Path, work: Path) -> Path:
    tl = c["timeline"]
    segdir = work / "segments"
    segdir.mkdir(parents=True, exist_ok=True)
    inputs: List[str] = []
    count = 0

    def make(s: Dict[str, Any], a: int, b: int, src_in: float, factor: float) -> None:
        nonlocal count
        src = media_path(root, s["source"])
        require(src.is_file(), "missing media: " + s["source"])
        out = segdir / ("%03d.mp4" % count)
        n = b - a
        vf = ("%s,setpts=%.8f*(PTS-STARTPTS),fps=%d,setsar=1,%s,format=yuv420p,"
              "trim=end_frame=%d,setpts=N/(30*TB)") % (frame_filter(s), factor, FPS, GRADE, n)
        run(["ffmpeg", "-y", "-v", "error", "-ss", "%.4f" % max(0, src_in), "-i", str(src),
             "-map", "0:v:0", "-an", "-vf", vf, "-frames:v", str(n), "-map_metadata", "-1", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "14", str(out)])
        actual = video_frames(out)
        require(actual == n, "shot %s is too short: wanted %d frames, got %d" % (s["id"], n, actual))
        inputs.extend(["-i", str(out)])
        count += 1

    for s in c["shots"]:
        a, b = s["first"], s["end"]
        if s["type"] in ("talking_head", "cta") and s["source"] == c["audio"]["source"]:
            cuts = [a]
            for start in tl.starts[1:]:
                f = int(round(start / c["speed"] * FPS))
                if a < f < b:
                    cuts.append(f)
            cuts.append(b)
            for x, y in zip(cuts, cuts[1:]):
                if x == a:
                    src_in = float(s["start"])
                else:
                    # Use the exact splice boundary rather than its rounded frame.
                    nearest = min(range(1, len(tl.starts)),
                                  key=lambda i: abs(tl.starts[i] / c["speed"] * FPS - x))
                    src_in = float(tl.segments[nearest][0])
                make(s, x, y, src_in, 1 / c["speed"])
        else:
            factor = 1.0
            if "source_duration" in s:
                require(float(s["source_duration"]) > 0, "source_duration must be positive")
                factor = ((b - a) / FPS) / float(s["source_duration"])
            make(s, a, b, float(s.get("in", 0)), factor)

    fc = ["[%d:v]setpts=PTS-STARTPTS,fps=%d[v%d]" % (i, FPS, i) for i in range(count)]
    fc.append("".join("[v%d]" % i for i in range(count)) + "concat=n=%d:v=1:a=0[v]" % count)
    base = work / "base.mp4"
    run(["ffmpeg", "-y", "-v", "error"] + inputs +
        ["-filter_complex", ";".join(fc), "-map", "[v]", "-c:v", "libx264",
         "-preset", "fast", "-crf", "14", "-an", str(base)])
    require(video_frames(base) == tl.frames, "base frame count mismatch")
    return base


def build_audio(c: Dict[str, Any], root: Path, work: Path) -> Path:
    src = media_path(root, c["audio"]["source"])
    require(src.is_file(), "missing audio source")
    filters = []
    segments = c["audio"]["segments"]
    for i, (s, e) in enumerate(segments):
        filters.append("[%s]atrim=start=%s:end=%s,asetpts=PTS-STARTPTS[a%d]" % ("0:a", s, e, i))
    cur = "a0"
    for i in range(1, len(segments)):
        out = "x%d" % i
        filters.append("[%s][a%d]acrossfade=d=%s:c1=tri:c2=tri[%s]" % (cur, i, CROSSFADE, out))
        cur = out
    filters.append("[%s]atempo=%s[aout]" % (cur, c["speed"]))
    raw = work / "audio_raw.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", ";".join(filters),
         "-map", "[aout]", "-ar", "48000", "-ac", "2", str(raw)])
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    st = json.loads(p.stderr[p.stderr.rfind("{"):p.stderr.rfind("}") + 1])
    norm = work / "audio_norm.wav"
    af = ("loudnorm=I=-14:TP=-1.5:LRA=7:linear=true:measured_I={input_i}:measured_LRA={input_lra}:"
          "measured_TP={input_tp}:measured_thresh={input_thresh}:offset={target_offset}").format(**st)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", af, "-ar", "48000", "-ac", "2", str(norm)])
    return norm


def pop_scale(u: float, dur: float = 0.20) -> float:
    if u < 0:
        return 0.0
    if u >= dur:
        return 1.0
    x = u / dur
    if x < 0.65:
        k = x / 0.65
        return 0.72 + (1.0 - 0.72) * (1 - (1 - k) ** 3)
    return 1.0


def scaled_about_center(im: Image.Image, bb: Tuple[int, int, int, int], s: float) -> Image.Image:
    if abs(s - 1) < 0.004:
        return im
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    nw, nh = max(2, round(W * s)), max(2, round(H * s))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(r, (round(cx - cx * s), round(cy - cy * s)))
    return out


def overlaps(a: Any, b: Any) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def inside(b: Any) -> bool:
    return not (b[0] < SAFE[0] - 1 or b[1] < SAFE[1] or b[2] > SAFE[2] + 1 or b[3] > SAFE[3])


def srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def write_srt(c: Dict[str, Any], path: Path) -> None:
    blocks = []
    duration = c["timeline"].frames / FPS
    for i, s in enumerate(c["subtitles"], 1):
        blocks.append("%d\n%s --> %s\n%s\n" % (
            i, srt_time(s["start"]), srt_time(min(s["end"], duration)), "\n".join(s["lines"])))
    path.write_text("\n".join(blocks), encoding="utf-8")


def composite(c: Dict[str, Any], work: Path, base: Path, audio: Path) -> Path:
    cache: Dict[str, Any] = {}

    def get(name: str) -> Any:
        if name not in cache:
            im = Image.open(work / "overlays" / (name + ".png")).convert("RGBA")
            bb = im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
            require(bb is not None, "empty overlay: " + name)
            cache[name] = (im, bb)
        return cache[name]

    ys = np.arange(H)
    alpha = np.interp(ys, [0, 180, 300, 850, 1050, 1920], [55, 70, 100, 100, 0, 0]).astype("uint8")
    scrim = Image.new("RGBA", (W, H), (12, 16, 10, 0))
    scrim.putalpha(Image.fromarray(np.tile(alpha[:, None], (1, W))))

    name = output_name(c)
    out = work / (name + ".mp4")
    nframes = c["timeline"].frames
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(base),
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-i", str(audio), "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
           "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium",
           "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", "-t", "%.4f" % (nframes / FPS), str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    violations, overlap_list, boundary = [], [], []
    previous_key = None
    previous_data = b""
    try:
        for f in range(nframes):
            call = interval(c["callouts"], f)
            sub = subtitle_at(c, f)
            shot = interval(c["shots"], f)
            sc = pop_scale((f - call["first"]) / FPS * c["speed"]) if call else 1.0
            key = (call["id"] if call else None, sub["id"] if sub else None, sc, shot["id"])
            if key != previous_key:
                canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                boxes = []
                if call:
                    im, bb = get(call["id"])
                    if shot["type"] == "price":
                        canvas.alpha_composite(scrim)
                    canvas.alpha_composite(scaled_about_center(im, bb, sc))
                    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
                    boxes.append((call["id"], (cx + (bb[0] - cx) * sc, cy + (bb[1] - cy) * sc,
                                               cx + (bb[2] - cx) * sc, cy + (bb[3] - cy) * sc)))
                if sub:
                    im, bb = get(sub["id"])
                    canvas.alpha_composite(im)
                    boxes.append((sub["id"], bb))
                previous_data = canvas.tobytes()
                previous_key = key
                previous_boxes = boxes
            for label, box in previous_boxes:
                if not inside(box):
                    violations.append({"frame": f, "name": label, "box": [round(x) for x in box]})
            for i in range(len(previous_boxes)):
                for j in range(i + 1, len(previous_boxes)):
                    if overlaps(previous_boxes[i][1], previous_boxes[j][1]):
                        overlap_list.append({"frame": f, "a": previous_boxes[i][0], "b": previous_boxes[j][0]})
            if call and call["shot"] != shot["id"]:
                boundary.append({"frame": f, "callout": call["id"], "shot": shot["id"]})
            proc.stdin.write(previous_data)
    finally:
        proc.stdin.close()
    require(proc.wait() == 0, "ffmpeg composition failed")
    write_srt(c, work / (name + ".srt"))
    write_json(work / "overlay_qa.json", {
        "frames": nframes,
        "safe_violations": len(violations), "safe_sample": violations[:8],
        "overlaps": len(overlap_list), "overlap_sample": overlap_list[:8],
        "callout_boundary_violations": len(boundary), "boundary_sample": boundary[:8],
    })
    return out


def output_name(c: Dict[str, Any]) -> str:
    name = c["name"]
    require(Path(name).name == name and name not in (".", "..") and "/" not in name and "\\" not in name,
            "name must be a plain file name")
    return name


def render(c: Dict[str, Any], root: Path, work: Path, font_dir: Path, chrome: str = "") -> Path:
    work.mkdir(parents=True, exist_ok=True)
    output_name(c)
    render_overlays(c, work, font_dir, chrome)
    audio = build_audio(c, root, work)
    base = build_base(c, root, work)
    return composite(c, work, base, audio)
