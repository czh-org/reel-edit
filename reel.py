"""Read-only preflight for local, frame-based production plans."""
import argparse
import json
import math
from dataclasses import asdict
import re
from pathlib import Path

from history import cut_key, lookup
from styles import STYLES, resolve_style

DIGITS = "零一二三四五六七八九"


def number(raw):
    n = int(raw)
    if not 0 <= n <= 999 or str(n) != raw:
        raise ValueError("unsupported number")
    if n < 10:
        return DIGITS[n]
    if n < 100:
        return (DIGITS[n // 10] if n >= 20 else "") + "十" + (DIGITS[n % 10] if n % 10 else "")
    rest = n % 100
    tail = ("零" if rest < 10 else "一" if rest < 20 else "") + number(str(rest))
    return DIGITS[n // 100] + "百" + (tail if rest else "")


def spoken(s):
    """Draft only. Reject unresolved quantities instead of guessing."""
    if re.search(r"[.负+−-]\d|\d[.,:]|\d%[0-9]|[A-Za-z]\d+(?!\s*MCT)", s):
        raise ValueError("manual number review required")
    s = re.sub(r"(?<![A-Za-z0-9])C8\s*MCT(?![A-Za-z0-9])", "碳八MCT", s)
    s = re.sub(r"(\d+)元/(\d+)(袋|桶)", r"\1元\2\3", s)
    s = re.sub(r"(\d+)%", r"百分之\1", s)
    s = re.sub(r"(\d+)(?:℃|°C)", r"\1摄氏度", s)
    s = re.sub(r"/(袋|桶)", r"每\1", s)
    if re.search(r"[/％%℃°]|[.负+-]\d|\d[.,:]", s):
        raise ValueError("manual unit review required")
    return re.sub(r"\d+", lambda m: number(m[0]), s)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(record, required, optional=()):
    require(type(record) is dict, "object required")
    missing = set(required) - record.keys()
    extra = record.keys() - set(required) - set(optional)
    require(not missing, f"missing fields {sorted(missing)}")
    require(not extra, f"unexpected fields {sorted(extra)}")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def track(plan, name, continuous):
    items = plan[name]
    require(type(items) is list and items, f"empty {name}")
    cursor = 0
    for item in items:
        a, b = item["start"], item["end"]
        require(type(a) is type(b) is int and cursor <= a < b <= plan["frames"], name + " range")
        require(not continuous or a == cursor, name + " gap")
        yield item
        cursor = b
    require(not continuous or cursor == plan["frames"], name + " length")


def check_shot(item, plan, style):
    required = "start end source in_frame out_frame source_frames source_fps head middle tail clear action_ok flags".split()
    optional = ["zoom"]
    if style.product:
        required.append("sku")
    if style.pacing:
        optional.append("exception")
    fields(item, required, optional)
    require(text(item["source"]), "missing source")
    if style.product:
        require(item["sku"] == plan["sku"], "source mismatch")
    require(all(type(item[k]) is int for k in ("in_frame", "out_frame", "source_frames"))
            and 0 <= item["in_frame"] < item["out_frame"] <= item["source_frames"], "source range")
    fps = item["source_fps"]
    duration = item["end"] - item["start"]
    require(type(fps) in (float, int) and 0 < fps <= 240 and
            abs(item["out_frame"] - item["in_frame"] - duration * fps / plan["fps"]) <= 1,
            "source duration")
    zoom = item.get("zoom", 1)
    require(type(zoom) in (float, int) and zoom > 0 and math.isfinite(zoom), "zoom")
    if style.pacing:
        low, high = style.pacing
        require(low <= duration <= high or text(item.get("exception")), "pacing")
    require(all(item[k] is True for k in ("head", "middle", "tail", "clear", "action_ok"))
            and item["flags"] == [], "unreviewed or rejected shot")


def check(plan, profile):
    style = resolve_style(profile)
    require(plan.get("profile") == profile, "brief and manifest profile mismatch")
    require(type(plan.get("schema")) is int and plan["schema"] == 2, "expected manifest schema 2")
    voice = style.audio == "voiceover"
    required = "schema profile project active_project target existing frames fps shots captions audio mix_review".split()
    if style.product:
        required.extend(["sku", "reference"])
    if style.offer:
        required.extend(["overlay", "expected_overlay", "overlay_spoken"])
    required.extend(["vo_frames", "voice_review"] if voice else ["sync_frames", "sync_review", "meaning_review"])
    if voice:
        required.append("music_frames")
    fields(plan, required, [] if voice else ["music_frames"])
    require(type(plan["existing"]) is list and all(text(x) for x in plan["existing"]), "timeline inventory")
    require(text(plan["project"]) and plan["project"] == plan["active_project"], "project mismatch")
    target = cut_key(plan["target"])
    for name in plan["existing"]:
        try:
            existing = cut_key(name)
        except ValueError:
            continue  # Unmanaged Resolve timelines have arbitrary names.
        require(target != existing, "variant revision already exists")
    require(type(plan["frames"]) is int and plan["frames"] > 0 and plan["fps"] in style.fps, "format")
    if style.product:
        require(text(plan["sku"]) and text(plan["reference"]), "missing SKU or reference")
    for item in track(plan, "shots", True):
        check_shot(item, plan, style)
    for item in track(plan, "captions", voice):
        fields(item, ["start", "end", "display"] + (["speech"] if voice else []))
        require(text(item["display"]), "empty caption")
        if voice:
            require(item["speech"] == spoken(item["display"]), "speech mismatch")
    require(plan["audio"] == style.audio and plan["mix_review"] is True, "audio")
    for key in ("vo_frames", "sync_frames", "music_frames"):
        if key in plan:
            require(type(plan[key]) is int and plan[key] == plan["frames"], "audio length")
    if style.offer:
        require(text(plan["overlay"]) and plan["overlay"] == plan["expected_overlay"]
                and plan["overlay_spoken"] is False, "overlay")
    if voice:
        require(plan["voice_review"] is True, "voice review")
    else:
        require(plan["sync_review"] is True and plan["meaning_review"] is True, "sync and meaning review")


def load_record(path):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj

    def invalid(value):
        raise ValueError("non-finite JSON number")

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("route").add_argument("profile")
    gate = commands.add_parser("check")
    gate.add_argument("profile", help="from the active brief")
    gate.add_argument("plan", type=Path)
    history = commands.add_parser("history")
    history.add_argument("index", type=Path)
    history.add_argument("--profile")
    history.add_argument("--variant")
    history.add_argument("--revision")
    history.add_argument("--verify", action="store_true", help="hash selected files")
    args = parser.parse_args()
    try:
        if args.command == "list":
            data = [asdict(resolve_style(style.profile)) for style in STYLES]
        elif args.command == "route":
            data = asdict(resolve_style(args.profile))
        elif args.command == "check":
            check(load_record(args.plan), args.profile)
            data = {"profile": args.profile, "result": "PASS", "scope": "manifest only"}
        elif args.command == "history":
            data = lookup(load_record(args.index),
                          args.index.resolve().parent, variant=args.variant, revision=args.revision,
                          profile=args.profile, verify=args.verify)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError, AttributeError, OverflowError, RuntimeError) as err:
        parser.error(f"BLOCK — {err}")
