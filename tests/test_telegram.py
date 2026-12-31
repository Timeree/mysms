import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mysms import telegram
from mysms.models import Message, Number


class TelegramTest(unittest.TestCase):
    def test_parse_proxy(self):
        self.assertEqual(telegram.parse_proxy("1.2.3.4:1080"), ("socks5", "1.2.3.4", 1080))
        self.assertEqual(telegram.parse_proxy("socks5h://5.6.7.8:1081"), ("socks5", "5.6.7.8", 1081))
        self.assertEqual(telegram.parse_proxy("http://127.0.0.1:8080"), ("http", "127.0.0.1", 8080))
        with self.assertRaises(ValueError):
            telegram.parse_proxy("host")

    def test_load_proxies_dedupes_and_reads_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proxies.txt"
            path.write_text("# comment\n1.2.3.4:1080\nsocks5://5.6.7.8:1081\n1.2.3.4:1080\n")
            with mock.patch.dict(os.environ, {"MYSMS_TG_PROXY": "9.9.9.9:999"}):
                proxies = telegram.load_proxies(["5.6.7.8:1081"], str(path))
        self.assertEqual(
            proxies,
            [("socks5", "9.9.9.9", 999), ("socks5", "5.6.7.8", 1081), ("socks5", "1.2.3.4", 1080)],
        )

    def test_pick_candidates_filters_tested_and_dedupes(self):
        numbers = [
            Number("a", "+15550000001", "US"),
            Number("a", "+15550000001", "US"),
            Number("b", "+15550000002", "US"),
        ]
        with mock.patch.object(telegram, "collect_numbers", return_value=(numbers, [])):
            with tempfile.TemporaryDirectory() as tmp:
                state = Path(tmp) / "state.jsonl"
                state.write_text(json.dumps({"platform": "a", "number": "+15550000001"}) + "\n")
                picks = telegram.pick_candidates(5, ["a", "b"], seed=1, state_path=state)
        self.assertEqual(picks, [{"platform": "b", "number": "+15550000002", "country": "US"}])

    def test_pick_candidates_is_reproducible(self):
        numbers = [Number("a", f"+1555000000{index}", "US") for index in range(10)]
        with mock.patch.object(telegram, "collect_numbers", return_value=(numbers, [])):
            first = telegram.pick_candidates(3, ["a"], seed=42)
            second = telegram.pick_candidates(3, ["a"], seed=42)
        self.assertEqual(first, second)

    def test_pick_candidates_filters_country(self):
        numbers = [
            Number("a", "+15550000001", "US"),
            Number("a", "+447700900001", "GB"),
        ]
        with mock.patch.object(telegram, "collect_numbers", return_value=(numbers, [])):
            picks = telegram.pick_candidates(5, ["a"], countries=["us"])
        self.assertEqual(picks, [{"platform": "a", "number": "+15550000001", "country": "US"}])

    def test_looks_like_telegram(self):
        self.assertTrue(telegram.looks_like_telegram(Message("a", "+1", "Telegram", "Login code: 12345", 1)))
        self.assertFalse(telegram.looks_like_telegram(Message("a", "+1", "Google", "G-123456", 1)))

    def test_default_platforms_excludes_unreadable(self):
        class Readable:
            messages_available = True

        class Masked:
            messages_available = False

        with mock.patch.object(telegram, "discover", return_value=({"a": Readable, "b": Masked}, {})):
            self.assertEqual(telegram.default_platforms(), ["a"])


if __name__ == "__main__":
    unittest.main()
