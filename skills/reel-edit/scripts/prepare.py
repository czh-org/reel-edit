"""Validate private inputs locally and print a Resolve MCP script. No Resolve I/O."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from reel import check, load_record, local_file, require, text


def prepare(args):
    plan = load_record(args.plan)
    state = load_record(args.snapshot)
    reviews = load_record(args.reviews) if args.reviews else None
    root = args.media_root.resolve(strict=True)
    check(plan, args.profile, reviews=reviews, media_root=root if args.reviews else None)
    require(all(text(state[k]) for k in ("library", "kind", "project_id")), "missing identity")
    require(state["project"] == plan["project"] and state["rendering"] is False
            and sorted(state["existing"]) == sorted(plan["existing"]), "stale snapshot")
    require(args.width > 0 and args.height > 0, "invalid resolution")
    shots = [dict(path=str(local_file(root, s["source"])), start=s["start"], end=s["end"],
                  first=s["in_frame"], stop=s["out_frame"], zoom=s.get("zoom", 1))
             for s in plan["shots"]]
    audio = {}
    for number, (key, path) in enumerate([("vo_frames", args.voice), ("music_frames", args.music)], 1):
        require((key in plan) == (path is not None), "audio inputs must match plan")
        if path is not None:
            require(path.is_file() and path.stat().st_size, "missing audio")
            audio[number] = str(path.resolve())
    require(len(set(audio.values())) == len(audio), "duplicate audio stem")
    job = {k: state[k] for k in ("library", "kind", "project", "project_id", "existing", "active")}
    job.update(target=plan["target"], frames=plan["frames"], fps=plan["fps"],
               width=args.width, height=args.height, shots=shots, audio=audio)
    return "job = " + repr(job) + "\n" + (HERE / "assemble.py").read_text(encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    parser.add_argument("plan", type=Path)
    for flag in ("snapshot", "media-root", "reviews", "voice", "music"):
        parser.add_argument("--" + flag, type=Path, required=flag in ("snapshot", "media-root"))
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    try:
        print(prepare(parser.parse_args()))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, OverflowError, RuntimeError) as err:
        parser.error(f"BLOCK — {err}")
