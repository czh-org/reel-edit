#!/bin/sh
set -eu
files_only=""
case "${1:-}" in
  --commit)
    branch=$(git branch --show-current)
    if [ -z "$branch" ] || [ "$branch" = main ]; then
      echo "Create or switch to a topic branch before committing" >&2
      exit 1
    fi
    git diff --cached --check
    ;;
  --files) files_only=1 ;;
  "") ;;
  *) echo "Usage: sh checks.sh [--commit|--files]" >&2; exit 2 ;;
esac
if [ -z "$files_only" ]; then
  python3 -m unittest discover -s tests
  if [ -d pipelines/koubo-overlay/tests ]; then
    (cd pipelines/koubo-overlay && python3 -m unittest discover -s tests)
  fi
fi
python3 - <<'PY'
import re, subprocess
from pathlib import Path
version = Path("VERSION").read_text().strip()
if not re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", version):
    raise SystemExit("Invalid version")
pipeline = "pipelines/koubo-overlay/"
pipeline_files = {pipeline + n for n in ("examples/demo.json", "package.json", "package-lock.json", "requirements.txt", "requirements-asr.txt")}
for name in subprocess.check_output(["git","ls-files","-z"]).decode().split("\0"):
    if not name:
        continue
    p = Path(name)
    if not p.exists() and not p.is_symlink():
        raise SystemExit("Missing tracked file")
    if p.name.lower() == "preferences.md":
        raise SystemExit("Private preference file")
    skill_ui = re.fullmatch(r"skills/reel-[a-z-]+/agents/openai[.]yaml", name)
    pipeline_asset = name.startswith(pipeline) and (p.suffix in {".css", ".js"} or name in pipeline_files)
    if p.is_symlink() or p.stat().st_size > 262144 or (p.suffix not in {".md",".py",".yml",".sh"} and name not in {"VERSION",".gitignore"} and not skill_ui and not pipeline_asset):
        raise SystemExit("Unapproved public file: " + name)
    if re.search(r"/Us[e]rs/|/ho[m]e/|/work[s]pace/|/cur[s]or/|CloudStor[a]ge/|@gmail[.]com",p.read_text()):
        raise SystemExit("Private location or contact")
PY
if [ -n "$files_only" ]; then
  exit 0
fi
gitleaks dir --redact --no-banner .
gitleaks git --staged --redact --no-banner .
if git rev-parse --verify HEAD >/dev/null 2>&1; then
  gitleaks git --redact --no-banner .
fi
