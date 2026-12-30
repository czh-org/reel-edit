from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from overlays import callout_text


def normalize(text: str) -> str:
    return re.sub(r"[\s，。！？、,.!?：:；;（）()]", "", text)


def numbers(text: str) -> List[str]:
    return re.findall(r"\d+(?:\.\d+)?", text)


def chinese_numbers(text: str) -> str:
    """Convert Chinese hundreds notation such as 三百九十六 for forbidden-price scanning."""
    digits = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
              "六": 6, "七": 7, "八": 8, "九": 9}

    def repl(m: re.Match) -> str:
        s = m.group(0)
        if "百" not in s and "十" in s:
            tens, units = s.split("十", 1)
            if (not tens or tens in digits) and (not units or units in digits):
                return str(digits.get(tens, 1) * 10 + digits.get(units, 0))
        if "百" not in s:
            return s
        left, right = s.split("百", 1)
        if left not in digits:
            return s
        value = digits[left] * 100
        if not right:
            return str(value)
        if "十" in right:
            tens, units = right.split("十", 1)
            if (tens and tens not in digits) or (units and units not in digits):
                return s
            value += (digits[tens] if tens else 1) * 10
            value += digits[units] if units else 0
            return str(value)
        if len(right) == 2 and right[0] == "零" and right[1] in digits:
            return str(value + digits[right[1]])
        return s

    return re.sub(r"[零一二两三四五六七八九十百]+", repl, text)


def contains(text: str, term: str) -> bool:
    if re.fullmatch(r"\d+(?:\.\d+)?", term):
        return term in numbers(text)
    return re.sub(r"\s+", "", term) in re.sub(r"\s+", "", text)


def check_text(c: Dict[str, Any]) -> Dict[str, Any]:
    checks = c["checks"]
    confirmed = c["confirmed_script"]
    errors: List[str] = []
    warnings: List[str] = []
    calls = [callout_text(c, x) for x in c["callouts"]]
    all_on = normalize(" ".join(calls))
    allowed = set(numbers(confirmed))
    visible = calls + ["".join(s["lines"]) for s in c["subtitles"]]

    for field, label in (("daily", "日常价"), ("promo", "活动价")):
        if field in c["offer"]:
            pattern = re.compile(label + r"[为是仅现到手价：:¥￥/\s]*(\d+(?:\.\d+)?)")
            amounts = pattern.findall(confirmed)
            if any(x != c["offer"][field] for text in visible for x in pattern.findall(text)):
                errors.append("画面中的%s与活动配置不一致" % label)
            if set(amounts) != {c["offer"][field]}:
                errors.append("%s %s 与已确认脚本中的%s不一致或标注不明确" %
                              (field, c["offer"][field], label))

    for field in checks.get("required_offer_fields", []):
        if field not in c["offer"] or not c["offer"][field]:
            errors.append("缺少当前活动字段：" + field)
            continue
        value = c["offer"][field]
        for num in numbers(value):
            if num not in allowed:
                errors.append("活动字段 %s 的数字 %s 不在已确认脚本中" % (field, num))
        if normalize(value) not in all_on:
            errors.append("活动字段 %s 未完整出现在花字中：%s" % (field, value))

    for text in visible:
        for term in checks.get("forbidden_text", []):
            if contains(text, term):
                errors.append("画面文字包含其他平台或禁用内容：%s（%s）" % (term, text))
    for i, text in enumerate(calls):
        for num in numbers(text):
            if num not in allowed:
                errors.append("花字 %d 使用了脚本中没有的数字 %s" % (i, num))

    rows = []
    for row in checks.get("script_rows", []):
        problems = []
        subs = [" / ".join(c["subtitles"][i]["lines"]) for i in row.get("subtitles", [])]
        on = [calls[i] for i in row.get("callouts", [])]
        source_line = row.get("confirmed", row["script"])
        if normalize(source_line) not in normalize(confirmed):
            warnings.append("脚本核对行未逐字匹配已确认脚本：" + row["script"])
        for req in row.get("required", []):
            if not any(normalize(req) in normalize(t) for t in on):
                problems.append("缺少画面文字：" + req)
            elif len(on) > 1 and any(normalize(req) not in normalize(t) for t in on):
                problems.append("部分画面缺少：" + req)
        for t in subs:
            for num in numbers(t):
                if num not in allowed:
                    problems.append("字幕数字不在脚本中：" + num)
        errors.extend(problems)
        rows.append({"script": row["script"], "subtitle": " / ".join(subs) or "—",
                     "onscreen": "；".join(on) or "—",
                     "result": "🔴 " + "；".join(problems) if problems else "✅" + (" " + row["note"] if row.get("note") else "")})
    if not rows:
        errors.append("缺少 checks.script_rows，无法逐行核对脚本")
    return {"errors": sorted(set(errors)), "warnings": warnings, "rows": rows}


def check_transcript(c: Dict[str, Any], transcript: str) -> List[str]:
    errors = []
    compact = re.sub(r"\s+", "", transcript)
    texts = [transcript, chinese_numbers(compact)]
    for field in ("daily", "promo"):
        price = c["offer"].get(field)
        if price and re.search(r"(?<![\d.])" + re.escape(price) + r"(?:元|块)", texts[1]):
            errors.append("口播中出现画面专用价格：" + price)
    for term in c["checks"].get("forbidden_audio", []):
        if any(contains(t, term) for t in texts):
            errors.append("转写中出现其他平台或禁用内容：" + term)
    return errors


def cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def write_report(c: Dict[str, Any], path: Path, transcript: str = "") -> Dict[str, Any]:
    result = check_text(c)
    if transcript:
        result["errors"].extend(check_transcript(c, transcript))
    lines = ["# 脚本核对 · " + c["name"], "",
             "| 脚本 | 口播字幕 | 画面花字 | 结果 |", "|---|---|---|---|"]
    for r in result["rows"]:
        lines.append("| " + " | ".join(cell(r[k]) for k in ("script", "subtitle", "onscreen", "result")) + " |")
    lines += ["", "## 实际成片转写", "", transcript or "🔴 尚未转写成片。", "", "## 检查结果", ""]
    lines += ["- 🔴 " + e for e in result["errors"]]
    lines += ["- 🟡 " + w for w in result["warnings"]]
    if not result["errors"]:
        lines.append("- ✅ 自动文字检查未发现错误；仍需人工确认字幕与实际口播一致。")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result
