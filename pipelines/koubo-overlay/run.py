from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MIN_PYTHON = (3, 10)
sys.path.insert(0, str(HERE))


def main() -> int:
    if sys.version_info < MIN_PYTHON:
        print("ERROR: 口播花字流程需要 Python %d.%d 或更高版本，当前是 %s" % (MIN_PYTHON + (sys.version.split()[0],)),
              file=sys.stderr)
        return 1
    from config import load, require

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
        require(work != REPO and REPO not in work.parents, "输出目录必须在仓库之外：" + str(work))
        work.mkdir(parents=True, exist_ok=True)
        if a.command != "qa":
            require(not any(work.iterdir()), "请使用新的空目录，避免覆盖素材和旧版本")
        else:
            for name in ("qa_report.json", "qa_sheet.jpg", "transcript.txt", "script-check.md"):
                target = work / name
                require(not target.is_symlink() and (not target.exists() or target.stat().st_nlink == 1),
                        "拒绝覆盖链接文件 " + name)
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
    except (ValueError, KeyError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print("ERROR: 找不到文件或命令：%s" % (exc.filename or exc), file=sys.stderr)
        return 1
    except ModuleNotFoundError as exc:
        print("ERROR: 缺少 Python 依赖 %s，请先运行 python -m pip install -r requirements.txt" % exc.name,
              file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as exc:
        tool = Path(str(exc.cmd[0])).name if isinstance(exc.cmd, (list, tuple)) and exc.cmd else str(exc.cmd)
        print("ERROR: 外部命令 %s 执行失败，退出码 %s" % (tool, exc.returncode), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
