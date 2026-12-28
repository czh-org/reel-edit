"""Read-only lookup of project-local cut records. Hash media only on request."""
import hashlib
import re
from pathlib import Path

from styles import resolve_style


def cut_key(name):
    match = re.fullmatch(r"([a-zA-Z0-9][a-zA-Z0-9-]*)(?:_.+)?_v([0-9]{2,})", name)
    if not match or int(match[2]) < 1 or match[2] != f"{int(match[2]):02d}":
        raise ValueError("expected variant_title_vNN or variant_vNN")
    return match[1].lower(), "v" + match[2]


def verify_file(root, link, verify):
    name = link["path"]
    if not isinstance(name, str) or Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError("use project-relative paths")
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size == 0:
        raise ValueError("missing or external artifact")
    if not re.fullmatch("[0-9a-f]{64}", link["sha256"]):
        raise ValueError("invalid SHA-256")
    if verify:
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != link["sha256"]:
            raise ValueError("artifact changed")
    return path


def lookup(index, root, *, variant=None, revision=None, profile=None, verify=False):
    if type(index["schema"]) is not int or index["schema"] != 1:
        raise ValueError("unsupported history schema")
    if not isinstance(index["project"], str) or not index["project"].strip():
        raise ValueError("missing project")
    if revision and not variant:
        raise ValueError("select a variant before a revision")
    if profile:
        resolve_style(profile)
    results, seen = [], {}
    for row in index["records"]:
        key, rev = row["variant"], row["revision"]
        resolve_style(row["profile"])
        if cut_key(row["timeline"]) != (key, rev) or (key, rev) in seen:
            raise ValueError("wrong or duplicate cut")
        n = int(rev[1:])
        if row["status"] not in ("review", "approved", "superseded", "rejected"):
            raise ValueError("invalid review status")
        if not row["summary"].strip():
            raise ValueError("missing summary or conflicting timeline")
        parent = row["parent"]
        if n == 1:
            if parent is not None:
                raise ValueError("unexpected parent")
        elif (key, parent) not in seen or int(parent[1:]) >= n or seen[key, parent] != row["profile"]:
            raise ValueError("missing, out-of-order or incompatible parent")
        seen[key, rev] = row["profile"]
        files = row["files"]
        if not {"timeline", "video"} <= files.keys():
            raise ValueError("timeline and video required")
        match = (variant is None or key == variant) and (revision is None or rev == revision)
        match = match and (profile is None or row["profile"] == profile)
        for role, link in files.items():
            path = verify_file(root, link, verify and match)
            if role in ("timeline", "video"):
                extensions = (".drt",) if role == "timeline" else (".mp4", ".mov")
                if (cut_key(path.stem) != (key, rev) or path.suffix.lower() not in extensions
                        or (role == "video" and path.stem != row["timeline"])):
                    raise ValueError("wrong cut artifact")
        if match:
            results.append(row)
    if not results:
        raise ValueError("no matching cuts")
    return dict(project=index["project"], hashes_verified=verify, records=results)
