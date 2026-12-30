from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

W, H, FPS = 1080, 1920, 30
SAFE = (162, 288, 918, 1536)
SHOT_TYPES = ("talking_head", "broll", "price", "gift", "cta")
CROSSFADE = 0.015
GRADE = "eq=contrast=1.05:saturation=1.04,curves=master='0/0.035 0.25/0.33 0.5/0.585 0.75/0.815 1/0.985'"


def require(condition: Any, message: str) -> None:
    if not condition:
        raise ValueError(message)


def keys(obj: Dict[str, Any], allowed: Tuple[str, ...], where: str) -> None:
    require(isinstance(obj, dict), where + ": expected object")
    extra = set(obj) - set(allowed)
    require(not extra, where + ": unsupported fields " + ", ".join(sorted(extra)))


def read_json(path: Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def number(value: Any, where: str) -> float:
    require(is_number(value), where + " 必须是数字")
    return float(value)


class Timeline:
    """Maps original rough-cut seconds to the spliced, sped-up output."""

    def __init__(self, segments: List[List[float]], speed: float):
        require(speed > 0, "speed must be positive")
        require(bool(segments), "audio.segments is empty")
        self.segments = segments
        self.speed = speed
        self.starts: List[float] = []
        acc = 0.0
        previous = 0.0
        for i, pair in enumerate(segments):
            require(isinstance(pair, (list, tuple)) and len(pair) == 2, "audio segment needs [start, end]")
            s, e = pair
            require(is_number(s) and is_number(e), "audio.segments 的开始和结束必须是数字")
            require(0 <= previous <= s < e, "audio segments must be ordered and non-overlapping")
            require(e - s > CROSSFADE * 2, "audio segment too short")
            if i:
                acc -= CROSSFADE
            self.starts.append(acc)
            acc += e - s
            previous = e
        self.duration = acc / speed
        self.frames = int(round(self.duration * FPS))

    def picture_ranges(self, source: float, end: int):
        """Split a talking shot on output frames, including a splice at its first frame."""
        first = self.frame(source)
        starts = {first: source}
        for offset, (start, _) in zip(self.starts[1:], self.segments[1:]):
            frame = round(offset / self.speed * FPS)
            if first <= frame < end:
                starts[frame] = start
            elif frame < first and source < start:
                starts[first] = start + first / FPS * self.speed - offset
        frames = [*starts, end]
        return [(a, b, starts[a]) for a, b in zip(frames, frames[1:])]

    def out(self, source: float) -> float:
        for i, (s, e) in enumerate(self.segments):
            if s - 1e-6 <= source <= e + 1e-6:
                return (self.starts[i] + source - s) / self.speed
        raise ValueError("time %.3f is outside retained audio segments" % source)

    def frame(self, source: float) -> int:
        return max(0, min(self.frames, int(round(self.out(source) * FPS))))


def expand(value: Any, offer: Dict[str, str]) -> Any:
    if isinstance(value, str):
        try:
            return value.format_map(offer)
        except (KeyError, ValueError, IndexError) as exc:
            raise ValueError("cannot expand %r: %s" % (value, exc))
    if isinstance(value, list):
        return [expand(v, offer) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, offer) for k, v in value.items()}
    return value


def media_path(root: Path, name: str) -> Path:
    p = Path(name)
    require(not p.is_absolute() and ".." not in p.parts, "media path must be relative to media root: " + name)
    result = (Path(root) / p).resolve()
    try:
        result.relative_to(Path(root).resolve())
    except ValueError:
        raise ValueError("media path escapes media root: " + name)
    return result


def output_name(c: Dict[str, Any]) -> str:
    name = c["name"]
    require(isinstance(name, str) and Path(name).name == name and name not in (".", "..") and "/" not in name and "\\" not in name,
            "name must be a plain file name")
    require(name.casefold() != "base", "base is reserved for intermediate video")
    return name


def load(path: Path) -> Dict[str, Any]:
    c = read_json(path)
    keys(c, ("schema", "name", "product", "platform", "speed", "audio", "offer",
             "confirmed_script", "shots", "callouts", "subtitles", "checks"), "config")
    require(c.get("schema") == 1, "schema must be 1")
    for field in ("name", "product", "platform", "audio", "offer", "confirmed_script", "shots", "callouts", "subtitles", "checks"):
        require(field in c and c[field] not in (None, "", []), "missing or empty: " + field)
    output_name(c)
    keys(c["audio"], ("source", "segments"), "audio")
    require(all(isinstance(v, str) for v in c["offer"].values()), "offer values must be strings")
    c = dict(c)
    c["speed"] = number(c.get("speed", 1.15), "speed")
    tl = Timeline(c["audio"]["segments"], c["speed"])

    shots = []
    ids = set()
    for i, s in enumerate(c["shots"]):
        keys(s, ("id", "type", "start", "source", "in", "zoom", "anchor", "rotate", "source_duration"), "shot")
        require(s["id"] not in ids, "duplicate shot id: " + str(s["id"]))
        ids.add(s["id"])
        require(s["type"] in SHOT_TYPES, "unknown shot type: " + str(s["type"]))
        number(s["start"], "shot %s 的 start" % s["id"])
        for field in ("in", "zoom", "source_duration"):
            if field in s:
                number(s[field], "shot %s 的 %s" % (s["id"], field))
        require(float(s.get("zoom", 1)) >= 1, "zoom must be >= 1; padding is not supported")
        anchor = s.get("anchor", [0.5, 0.5])
        require(isinstance(anchor, (list, tuple)) and len(anchor) == 2 and all(is_number(x) and 0 <= x <= 1 for x in anchor),
                "anchor must be within [0,1]")
        require(s.get("rotate", "none") in ("none", "cw", "ccw"), "invalid rotation")
        if s["type"] == "talking_head":
            require(s["source"] == c["audio"]["source"], "talking head must use the main audio source")
        shots.append(dict(s, first=tl.frame(s["start"])))
    require(shots and shots[0]["first"] == 0, "first shot must start at 0")
    for i, s in enumerate(shots):
        s["end"] = shots[i + 1]["first"] if i + 1 < len(shots) else tl.frames
        require(s["end"] > s["first"], "shot has no frames or is out of order: " + s["id"])
    by_id = {s["id"]: s for s in shots}

    callouts = []
    blocked = c["checks"].get("excluded_sources", [])
    for s in shots:
        require(s["source"] not in blocked and Path(s["source"]).name not in blocked,
                "excluded source used: " + s["source"])
    for i, item in enumerate(c["callouts"]):
        keys(item, ("shot", "elements", "start", "end", "position"), "callout")
        require(item["shot"] in by_id, "callout references unknown shot")
        s = by_id[item["shot"]]
        for field in ("start", "end"):
            if field in item:
                number(item[field], "callout %d 的 %s" % (i, field))
        a = tl.frame(item["start"]) if "start" in item else s["first"]
        b = tl.frame(item["end"]) if "end" in item else s["end"]
        require(s["first"] <= a < b <= s["end"], "callout %d is outside its shot %s" % (i, s["id"]))
        if callouts:
            require(a >= callouts[-1]["end"], "callouts must be ordered and non-overlapping")
        position = item.get("position", "lower" if s["type"] in ("talking_head", "cta") else "upper")
        require(position in ("upper", "middle", "lower"), "invalid callout position")
        callouts.append({"id": "cal_%02d" % i, "shot": s["id"], "first": a, "end": b,
                         "position": position, "elements": expand(item["elements"], c["offer"])})

    subs = []
    for i, item in enumerate(c["subtitles"]):
        keys(item, ("start", "end", "lines"), "subtitle")
        require(1 <= len(item["lines"]) <= 2, "subtitle needs one or two lines")
        number(item["start"], "subtitle %d 的 start" % i)
        number(item["end"], "subtitle %d 的 end" % i)
        a, b = tl.out(item["start"]), tl.out(item["end"])
        require(a < b, "subtitle end must follow start")
        subs.append({"id": "sub_%02d" % i, "start": a, "end": b, "lines": item["lines"]})
    # Audio crossfades overlap adjacent retained segments by 15 ms.
    for i in range(1, len(subs)):
        require(subs[i]["start"] >= subs[i - 1]["start"], "subtitles out of order")
        if subs[i - 1]["end"] > subs[i]["start"]:
            require(subs[i - 1]["end"] - subs[i]["start"] <= CROSSFADE / c["speed"] + 0.001,
                    "subtitles overlap")
            subs[i - 1]["end"] = subs[i]["start"]

    keys(c["checks"], ("excluded_sources", "forbidden_audio", "forbidden_text", "required_offer_fields",
                       "script_rows", "blue_packaging"), "checks")
    rows = c["checks"].get("script_rows", [])
    require(isinstance(rows, list), "checks.script_rows 必须是数组")
    for i, row in enumerate(rows):
        where = "checks.script_rows[%d]" % i
        require(isinstance(row, dict), where + " 必须是对象")
        keys(row, ("script", "subtitles", "callouts", "required", "confirmed", "note"), where)
        require(isinstance(row.get("script"), str), where + " 缺少 script 文字")
        for field, size in (("subtitles", len(c["subtitles"])), ("callouts", len(c["callouts"]))):
            indexes = row.get(field, [])
            require(isinstance(indexes, list), where + " 的 " + field + " 必须是数组")
            for index in indexes:
                require(isinstance(index, int) and not isinstance(index, bool),
                        where + " 的 " + field + " 索引必须是整数")
                require(0 <= index < size, "%s 的 %s 索引 %d 超出范围（共 %d 项）" % (where, field, index, size))
    c.update(shots=shots, callouts=callouts, subtitles=subs, timeline=tl)
    return c


def interval(items: List[Dict[str, Any]], frame: int) -> Optional[Dict[str, Any]]:
    for item in items:
        if item["first"] <= frame < item["end"]:
            return item
    return None


def subtitle_at(c: Dict[str, Any], frame: int) -> Optional[Dict[str, Any]]:
    t = frame / FPS
    for s in c["subtitles"]:
        if s["start"] <= t < s["end"]:
            return s
    return None
