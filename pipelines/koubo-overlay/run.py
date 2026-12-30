from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from config import load, require


def main() -> int:
    p = argparse.ArgumentParser(description="独立口播花字渲染流程，不连接 DaVinci Resolve。")
    p.add_argument("command", choices=("validate", "overlay", "render", "qa", "all"))
    p.add_argument("--config", required=True, type=Path)
    p.add_argument("--media-root", type=Path, help="素材根目录；配置中的素材路径相对此目录")
    p.add_argument("--work", type=Path, help="仓库外的输出目录，每个视频使用独立目录")
    p.add_argument("--font-dir", type=Path, default=os.environ.get("KOUBO_FONT_DIR"))
    p.add_argument("--chrome", default=os.environ.get("KOUBO_CHROME", ""))
    p.add_argument("--whisper-model", default="medium")
    p.add_argument("--skip-asr", action="store_true", help="仅用于离线调试，QA 会标记为未完成")
    a = p.parse_args()
    try:
        c = load(a.config)
        from script_check import check_text
        pre = check_text(c)
        for w in pre["warnings"]:
            print("WARNING:", w, file=sys.stderr)
        require(not pre["errors"], "\n".join(pre["errors"]))
        if a.command == "validate":
            print("配置通过：%d 帧，%.3f 秒" % (c["timeline"].frames, c["timeline"].frames / 30))
            for s in c["shots"]:
                print("%s\t%s\t%d-%d" % (s["id"], s["type"], s["first"], s["end"]))
            return 0
        require(a.work is not None, "--work is required")
        work = a.work.resolve()
        require(work != HERE and HERE not in work.parents, "output directory must be outside the template")
        work.mkdir(parents=True, exist_ok=True)
        if a.command in ("overlay", "render", "all"):
            require(a.font_dir is not None, "--font-dir or KOUBO_FONT_DIR is required")
        if a.command == "overlay":
            from overlays import render_overlays
            render_overlays(c, work, a.font_dir, a.chrome)
            return 0
        require(a.media_root is not None, "--media-root is required")
        if a.command in ("render", "all"):
            from render import render
            print(render(c, a.media_root.resolve(), work, a.font_dir, a.chrome))
        if a.command in ("qa", "all"):
            from qa import run_qa
            result = run_qa(c, a.media_root.resolve(), work, a.whisper_model, a.skip_asr)
            print(result["status"])
            for e in result["errors"]:
                print("ERROR:", e, file=sys.stderr)
            for w in result["warnings"]:
                print("WARNING:", w, file=sys.stderr)
            return 1 if result["errors"] else 0
        return 0
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
