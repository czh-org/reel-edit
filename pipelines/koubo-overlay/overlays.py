from __future__ import annotations

import html as html_lib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from config import require, write_json

HERE = Path(__file__).resolve().parent
NUM_RE = re.compile(r"[0-9¥￥./:+\-]+")


def mix(text: str) -> str:
    out, pos = [], 0
    for m in NUM_RE.finditer(text):
        if m.start() > pos:
            out.append(html_lib.escape(text[pos:m.start()]))
        out.append('<span class="num">' + html_lib.escape(m.group(0)) + '</span>')
        pos = m.end()
    if pos < len(text):
        out.append(html_lib.escape(text[pos:]))
    return "".join(out)


def n(text: str, style: str = "") -> str:
    attr = ' style="%s"' % style if style else ""
    return '<span class="num"%s>%s</span>' % (attr, html_lib.escape(text))


def element(e: Dict[str, Any], offer: Dict[str, str]) -> str:
    kind = e.get("type")
    if kind in ("h1", "h2", "line"):
        classes = "line zh stroke" + ("" if kind == "line" else " " + kind)
        styles = []
        if "size" in e:
            styles.append("font-size:%dpx" % e["size"])
        if "color" in e:
            colors = {"white": "#FFFFFF", "yellow": "var(--yellow)", "lime": "var(--lime)"}
            require(e["color"] in colors, "unknown text color")
            styles.append("color:%s" % colors[e["color"]])
        if "spacing" in e:
            styles.append("letter-spacing:%sem" % e["spacing"])
        attr = ' style="%s"' % ";".join(styles) if styles else ""
        return '<div class="%s"%s>%s</div>' % (classes, attr, mix(e["text"]))
    if kind == "chip":
        color = e.get("color", "lime")
        require(color in ("lime", "yellow", "red", "dark"), "unknown chip color")
        style = "font-size:%dpx" % e.get("size", 58)
        if "padding" in e:
            style += ";padding:" + e["padding"]
        if "radius" in e:
            style += ";border-radius:%dpx" % e["radius"]
        return '<div class="chip chip-%s" style="%s">%s</div>' % (color, style, mix(e["text"]))
    if kind == "chips":
        return '<div class="row">' + "".join(element(dict(x, type="chip"), offer) for x in e["items"]) + "</div>"
    if kind == "count":
        return ('<div class="line zh stroke"><span class="num" style="font-size:160px;color:var(--yellow)">%s</span>'
                '<span class="zh" style="font-size:100px;color:var(--white)">%s</span></div>') % (
                html_lib.escape(e["value"]), mix(e["text"]))
    if kind == "date":
        return ('<div class="chip chip-dark" style="font-size:36px;line-height:1.25;flex-direction:column;gap:6px;padding:14px 28px">'
                '<span>' + html_lib.escape(e.get("label", "活动时间")) + '</span><span class="num">'
                + html_lib.escape(offer["activity_time"]) + '</span></div>')
    if kind == "daily":
        return ('<div class="line zh stroke" style="font-size:88px;color:var(--white)">日常价 %s<span style="font-size:64px">/%s</span></div>') % (
            n("¥" + offer["daily"], "font-size:120px;color:var(--yellow)"), mix(offer["unit"]))
    if kind == "struck":
        return ('<div class="line zh stroke strike" style="font-size:60px">日常价 %s<span style="font-size:48px">/%s</span></div>') % (
            n("¥" + offer["daily"], "font-size:76px"), mix(offer["unit"]))
    if kind == "hero":
        return ('<div class="line zh stroke"><span class="num hero">%s</span><span class="hero-unit">/%s</span></div>') % (
            html_lib.escape("¥" + offer["promo"]), mix(offer["unit"]))
    raise ValueError("unknown overlay element: " + str(kind))


def element_text(e: Dict[str, Any], offer: Dict[str, str]) -> List[str]:
    k = e["type"]
    if k == "chips":
        return [x["text"] for x in e["items"]]
    if k == "count":
        return [e["value"] + e["text"]]
    if k == "date":
        return [e.get("label", "活动时间"), offer["activity_time"]]
    if k in ("daily", "struck"):
        return ["日常价 ¥" + offer["daily"] + "/" + offer["unit"]]
    if k == "hero":
        return ["¥" + offer["promo"] + "/" + offer["unit"]]
    return [e["text"]]


def callout_text(c: Dict[str, Any], call: Dict[str, Any]) -> str:
    return " / ".join(t for e in call["elements"] for t in element_text(e, c["offer"]))


# The original upper blocks used slightly different tops; elements may carry a top offset.
def block_style(call: Dict[str, Any]) -> str:
    p = call["position"]
    if p == "lower":
        return "bottom:724px"
    first = call["elements"][0] if call["elements"] else {}
    top = first.get("top", 312)
    require(isinstance(top, int) and 288 <= top <= 700, "invalid top position")
    return "top:%dpx" % top


def render_overlays(c: Dict[str, Any], work: Path, font_dir: Path, chrome: str = "") -> Dict[str, Any]:
    work = Path(work)
    d = work / "overlays"
    d.mkdir(parents=True, exist_ok=True)
    fonts = {
        "__MISANS_HEAVY__": Path(font_dir) / "MiSans-Heavy.ttf",
        "__MISANS_BOLD__": Path(font_dir) / "MiSans-Bold.ttf",
        "__GEIST__": Path(font_dir) / "Geist-VariableFont_wght.ttf",
    }
    css = (HERE / "style.css").read_text(encoding="utf-8")
    for key, p in fonts.items():
        require(p.is_file(), "missing font: " + p.name)
        css = css.replace(key, p.resolve().as_uri())
    spec = []

    def add(name: str, body: str) -> None:
        p = d / (name + ".html")
        p.write_text("<!doctype html><html><head><meta charset='utf-8'><style>" + css +
                     "</style></head><body>" + body + "</body></html>", encoding="utf-8")
        spec.append({"name": name, "html": str(p.resolve()), "png": str((d / (name + ".png")).resolve())})

    for s in c["subtitles"]:
        lines = s["lines"]
        body = "".join('<div class="line zh stroke sub">' + mix(l) + "</div>" for l in lines)
        add(s["id"], '<div class="block" data-qa="subtitle" style="bottom:528px;gap:%dpx">%s</div>' %
            (6 if len(lines) > 1 else 0, body))
    for call in c["callouts"]:
        body = "".join(element(e, c["offer"]) for e in call["elements"])
        add(call["id"], '<div class="block" data-qa="callout" style="%s">%s</div>' % (block_style(call), body))

    executable = chrome or os.environ.get("KOUBO_CHROME", "")
    if not executable:
        for candidate in ("google-chrome", "chromium", "chromium-browser", "chrome"):
            executable = shutil.which(candidate) or ""
            if executable:
                break
    if not executable:
        mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        if mac.is_file():
            executable = str(mac)
    require(bool(executable), "Chrome/Chromium not found; set KOUBO_CHROME")
    spec_path = work / "overlay_spec.json"
    write_json(spec_path, {"chrome": executable, "items": spec})
    report = work / "fonts.json"
    subprocess.run(["node", str(HERE / "render_overlays.js"), str(spec_path), str(report)], check=True)
    return json.loads(report.read_text(encoding="utf-8"))
