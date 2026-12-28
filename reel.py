"""Read-only preflight for local, frame-based production plans."""
import argparse
import json
import re
from pathlib import Path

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


def check(plan):
    require(plan["schema"] == 1 and type(plan["schema"]) is int, "schema")
    require(type(plan["existing"]) is list and all(isinstance(x,str) for x in plan["existing"]), "timeline inventory")
    require(all(isinstance(plan[k],str) and plan[k].strip() for k in ("project","sku","reference","target")), "identifiers")
    require(plan["project"] and plan["project"] == plan["active_project"], "project mismatch")
    require(re.fullmatch(r".+_v[0-9]{2,}", plan["target"]) and
            plan["target"] not in plan["existing"], "unsafe timeline")
    require(plan["sku"] and plan["reference"], "missing SKU or reference")
    require(type(plan["frames"]) is int and plan["frames"] > 0 and plan["fps"] == 30, "format")
    for track in ("shots", "captions"):
        cursor = 0
        for item in plan[track]:
            a, b = item["start"], item["end"]
            require(type(a) is type(b) is int and a == cursor < b, "gap or overlap")
            cursor = b
            if track == "shots":
                require(item["sku"] == plan["sku"] and item["source"], "source mismatch")
                require(0 <= item["in_frame"] < item["out_frame"] <= item["source_frames"]
                        and all(type(item[k]) is int for k in ("in_frame","out_frame","source_frames")), "source range")
                fps = item["source_fps"]
                require(type(fps) in (float,int) and 0 < fps <= 240 and
                        abs(item["out_frame"]-item["in_frame"]-(b-a)*fps/30) <= 1, "source duration")
                require(45 <= b-a <= 90 or item.get("exception","").strip(), "pacing")
                require(all(item[k] is True for k in ("head","middle","tail","clear","action_ok"))
                        and item["flags"] == [], "unreviewed or rejected shot")
            else:
                require(item["display"].strip() and item["speech"].strip(), "empty line")
                require(item["speech"] == spoken(item["display"]), "speech mismatch")
        require(cursor == plan["frames"], "track length")
    for k in ("vo_frames","music_frames"):
        require(type(plan[k]) is int and plan[k] == plan["frames"], "audio length")
    require(plan["overlay"] == plan["expected_overlay"] and plan["overlay"].strip()
            and plan["overlay_spoken"] is False, "overlay")
    require(plan["voice_review"] is True and plan["mix_review"] is True, "audio review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        check(json.loads(args.plan.read_text(encoding="utf-8")))
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as err:
        parser.error(f"BLOCK — {err}")
    print("PASS — manifest only. Render review required.")
