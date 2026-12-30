from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from config import load
from overlays import element, mix
from script_check import check_text, check_transcript, chinese_numbers


class ScriptCheckTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "examples" / "demo.json").read_text(encoding="utf-8"))

    def compile(self, data):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return load(p)

    def test_demo_passes_text_checks(self):
        self.assertEqual(check_text(self.compile(self.data))["errors"], [])

    def test_reject_swapped_prices(self):
        self.data["offer"].update(daily="79", promo="99")
        self.assertTrue(check_text(self.compile(self.data))["errors"])

    def test_price_labels_in_custom_lines(self):
        elements = self.data["callouts"][1]["elements"]
        for daily, promo, valid in (("99", "79", True), ("79", "99", False)):
            elements[1:] = [{"type": "line", "text": "日常价¥" + daily + "/2盒"},
                            {"type": "line", "text": "活动价¥" + promo + "/2盒"}]
            self.assertEqual(not check_text(self.compile(self.data))["errors"], valid)

    def test_reject_unconfirmed_number(self):
        d = copy.deepcopy(self.data)
        d["callouts"][0]["elements"].append({"type": "line", "text": "立省¥17"})
        errors = check_text(self.compile(d))["errors"]
        self.assertTrue(any("17" in e for e in errors), errors)

    def test_reject_unconfirmed_offer_price(self):
        d = copy.deepcopy(self.data)
        d["offer"]["promo"] = "69"
        errors = check_text(self.compile(d))["errors"]
        self.assertTrue(any("promo" in e and "69" in e for e in errors), errors)

    def test_reject_other_platform_text(self):
        d = copy.deepcopy(self.data)
        d["callouts"][2]["elements"][0]["text"] = "其他平台下单"
        errors = check_text(self.compile(d))["errors"]
        self.assertTrue(any("其他平台" in e for e in errors), errors)

    def test_reject_other_platform_transcript(self):
        c = self.compile(self.data)
        self.assertTrue(check_transcript(c, "这是其他平台"))
        self.assertTrue(check_transcript(c, "其他\n平台"))
        self.assertEqual(check_transcript(c, "这是示例产品"), [])

    def test_price_is_visual_only(self):
        c = self.compile(self.data)
        for text in ("活动价79元", "只要七十九元"):
            self.assertTrue(check_transcript(c, text))
        self.assertEqual(check_transcript(c, "每包79克"), [])

    def test_chinese_hundreds(self):
        self.assertEqual(chinese_numbers("三百九十六"), "396")
        self.assertEqual(chinese_numbers("两百零五"), "205")


def digits_outside_geist(markup: str) -> str:
    """Return digits that are not inside a span with class num."""
    import re
    from html.parser import HTMLParser

    class Scan(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stack = []
            self.bad = []

        def handle_starttag(self, tag, attrs):
            classes = dict(attrs).get("class") or ""
            self.stack.append("num" in classes.split())

        def handle_endtag(self, tag):
            if self.stack:
                self.stack.pop()

        def handle_data(self, data):
            if not any(self.stack):
                self.bad.extend(re.findall(r"[0-9]", data))

    scan = Scan()
    scan.feed(markup)
    return "".join(scan.bad)


class OverlayMarkupTests(unittest.TestCase):
    offer = {"daily": "99", "promo": "79", "unit": "2盒", "activity_time": "2030/1/1 10:00 - 2030/1/7 23:59"}

    def test_mix_wraps_digits(self):
        self.assertEqual(mix("2盒"), '<span class="num">2</span>盒')

    def test_price_card_quantity_uses_geist(self):
        for kind in ("daily", "struck", "hero"):
            with self.subTest(kind=kind):
                markup = element({"type": kind}, self.offer)
                self.assertIn('<span class="num">2</span>盒', markup)
                self.assertEqual(digits_outside_geist(markup), "", markup)

    def test_count_text_digits_use_geist(self):
        markup = element({"type": "count", "value": "3", "text": "重好礼2份"}, self.offer)
        self.assertEqual(digits_outside_geist(markup), "", markup)

    def test_chip_and_date_digits_use_geist(self):
        for e in ({"type": "chip", "text": "现在下单 79 元", "color": "red"}, {"type": "date"}):
            with self.subTest(kind=e["type"]):
                markup = element(e, self.offer)
                self.assertEqual(digits_outside_geist(markup), "", markup)

    def test_detector_flags_plain_digits(self):
        self.assertEqual(digits_outside_geist('<div class="zh">/2盒</div>'), "2")


if __name__ == "__main__":
    unittest.main()
