from __future__ import annotations

import unittest
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from mysms.platforms.base import PlatformError
from mysms.platforms.receive_sms_online_info import (
    ReceiveSmsOnlineInfo,
    parse_messages,
    parse_numbers,
)

NUMBERS_HTML = """
<div class="bg-white rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition-all duration-300 group overflow-hidden flex flex-col">
    <div class="p-6 flex-grow">
        <div class="flex justify-between items-start mb-4">
            <div class="flex items-center gap-3">
                <img src="flags/netherlands-flag.jpg" alt="Netherlands" class="w-8 h-5 object-cover rounded-sm shadow-sm border border-slate-100">
                <span class="text-xs font-bold text-slate-500 uppercase tracking-wider">Netherlands</span>
            </div>
        </div>
        <a href="3197058027578-Netherlands" class="block text-2xl font-bold text-slate-900 group-hover:text-blue-600 transition tracking-tight mb-6">
            +3197058027578                    </a>
        <div class="flex items-center justify-between pt-4 border-t border-slate-50">
            <div class="text-sm">
                <span class="text-slate-400">SMS:</span>
                <span class="font-bold text-slate-700">279</span>
            </div>
        </div>
    </div>
    <a href="3197058027578-Netherlands" class="block bg-slate-50 py-3 text-center text-xs font-bold text-slate-500 hover:bg-blue-600 hover:text-white transition-colors duration-200 border-t border-slate-100">
        Open Messages
    </a>
</div>
<div class="bg-white rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition-all duration-300 group overflow-hidden flex flex-col">
    <div class="p-6 flex-grow">
        <div class="flex justify-between items-start mb-4">
            <div class="flex items-center gap-3">
                <img src="flags/flag-uk.png" alt="United Kingdom" class="w-8 h-5 object-cover rounded-sm shadow-sm border border-slate-100">
                <span class="text-xs font-bold text-slate-500 uppercase tracking-wider">United Kingdom</span>
            </div>
        </div>
        <a href="447723179951-UnitedKingdom" class="block text-2xl font-bold text-slate-900 group-hover:text-blue-600 transition tracking-tight mb-6">
            +447723179951                    </a>
        <div class="flex items-center justify-between pt-4 border-t border-slate-50">
            <div class="text-sm">
                <span class="text-slate-400">SMS:</span>
                <span class="font-bold text-slate-700">999</span>
            </div>
        </div>
    </div>
    <a href="447723179951-UnitedKingdom" class="block bg-slate-50 py-3 text-center text-xs font-bold text-slate-500 hover:bg-blue-600 hover:text-white transition-colors duration-200 border-t border-slate-100">
        Open Messages
    </a>
</div>
<div class="bg-white rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition-all duration-300 group overflow-hidden flex flex-col">
    <div class="p-6 flex-grow">
        <div class="flex justify-between items-start mb-4">
            <div class="flex items-center gap-3">
                <img src="flags/finland-flag.png" alt="Finland" class="w-8 h-5 object-cover rounded-sm shadow-sm border border-slate-100">
                <span class="text-xs font-bold text-slate-500 uppercase tracking-wider">Finland</span>
            </div>
        </div>
        <a href="3584573951700-Finland" class="block text-2xl font-bold text-slate-900 group-hover:text-blue-600 transition tracking-tight mb-6">
            +3584573951700                    </a>
    </div>
    <a href="3584573951700-Finland" class="block bg-slate-50 py-3 text-center text-xs font-bold text-slate-500 hover:bg-blue-600 hover:text-white transition-colors duration-200 border-t border-slate-100">
        Open Messages
    </a>
</div>
"""

# 2026-12-31 实抓自 GET /get_sms_register.php?phone=3197058027457（带 Referer）
MESSAGES_JSON = """[{"mesaje_id":"34669749","telefon":"CARREFOUR","mesaj":"To view message you need to <a href=\\"login.php\\" class=\\"text-blue-500 font-bold underline\\">Login<\\/a> or <a href=\\"register_private.php\\" class=\\"text-blue-500 font-bold underline\\">Sign up<\\/a>","data":"2026-12-31 12:10:14","telefon_id":"319705802XXXX"},{"mesaje_id":"34669705","telefon":"TradeRepubl","mesaj":"To view message you need to <a href=\\"login.php\\" class=\\"text-blue-500 font-bold underline\\">Login<\\/a> or <a href=\\"register_private.php\\" class=\\"text-blue-500 font-bold underline\\">Sign up<\\/a>","data":"2026-12-31 09:52:12","telefon_id":"319705802XXXX"},{"mesaje_id":"34669701","telefon":"Telegram","mesaj":"To view message you need to <a href=\\"login.php\\" class=\\"text-blue-500 font-bold underline\\">Login<\\/a> or <a href=\\"register_private.php\\" class=\\"text-blue-500 font-bold underline\\">Sign up<\\/a>","data":"2026-12-31 09:37:06","telefon_id":"319705802XXXX"},{"mesaje_id":"34669651","telefon":"EngageLab","mesaj":"To view message you need to <a href=\\"login.php\\" class=\\"text-blue-500 font-bold underline\\">Login<\\/a> or <a href=\\"register_private.php\\" class=\\"text-blue-500 font-bold underline\\">Sign up<\\/a>","data":"2026-12-31 08:00:13","telefon_id":"319705802XXXX"},{"mesaje_id":"34669646","telefon":"EngageLab","mesaj":"To view message you need to <a href=\\"login.php\\" class=\\"text-blue-500 font-bold underline\\">Login<\\/a> or <a href=\\"register_private.php\\" class=\\"text-blue-500 font-bold underline\\">Sign up<\\/a>","data":"2026-12-31 07:58:17","telefon_id":"319705802XXXX"}]"""

UNKNOWN_JSON = (
    '[{"mesaje_id":"0","telefon":"xxx","mesaj":"no result",'
    '"data":"xxx","telefon_id":"15551234567"}]'
)


class ParseNumbersTest(unittest.TestCase):
    def test_parses_and_dedupes_cards(self):
        numbers = parse_numbers(NUMBERS_HTML)
        self.assertEqual(
            [(item.number, item.country) for item in numbers],
            [
                ("+3197058027578", "NL"),
                ("+447723179951", "GB"),
                ("+3584573951700", "FI"),
            ],
        )
        self.assertTrue(all(item.platform == "receive_sms_online_info" for item in numbers))
        self.assertTrue(all(item.updated_at is None for item in numbers))


class ParseMessagesTest(unittest.TestCase):
    def test_parses_real_payload(self):
        messages = parse_messages(MESSAGES_JSON, "+3197058027457")
        self.assertEqual(len(messages), 5)
        first = messages[0]
        self.assertEqual(first.sender, "CARREFOUR")
        self.assertEqual(first.text, "To view message you need to Login or Sign up")
        self.assertEqual(first.id, "34669749")
        self.assertEqual(first.number, "+3197058027457")
        self.assertEqual(
            first.received_at,
            datetime(2026, 12, 31, 12, 10, 14, tzinfo=timezone.utc).timestamp(),
        )
        times = [item.received_at for item in messages]
        self.assertEqual(times, sorted(times, reverse=True))

    def test_unknown_sentinel_returns_empty(self):
        self.assertEqual(parse_messages(UNKNOWN_JSON, "+15551234567"), [])
        self.assertEqual(parse_messages("[]", "+15551234567"), [])

    def test_invalid_payload_raises_platform_error(self):
        with self.assertRaises(PlatformError):
            parse_messages("not json", "+3197058027457")
        with self.assertRaises(PlatformError):
            parse_messages('{"error": "x"}', "+3197058027457")


class _FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def text(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if "get_sms_register.php" in url:
            return self.responses["messages"]
        return self.responses["index"]


class AdapterTest(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(ReceiveSmsOnlineInfo.id, "receive_sms_online_info")
        self.assertTrue(ReceiveSmsOnlineInfo.name)
        self.assertEqual(ReceiveSmsOnlineInfo.url, "https://receive-sms-online.info")
        self.assertEqual(ReceiveSmsOnlineInfo.countries, ("FI", "GB", "NL"))

    def test_numbers_and_messages_requests(self):
        session = _FakeSession({"index": NUMBERS_HTML, "messages": MESSAGES_JSON})
        platform = ReceiveSmsOnlineInfo(session=session)
        numbers = platform.numbers()
        self.assertEqual(len(numbers), 3)
        self.assertTrue(session.calls[0][0].endswith("/"))

        messages = platform.messages("+3197058027457")
        self.assertEqual(len(messages), 5)
        url, kwargs = session.calls[1]
        parsed = urlparse(url)
        self.assertEqual(parsed.path, "/get_sms_register.php")
        self.assertEqual(parse_qs(parsed.query)["phone"], ["3197058027457"])
        self.assertEqual(kwargs["headers"]["Referer"], "https://receive-sms-online.info/")

    def test_invalid_number_skips_request(self):
        session = _FakeSession({"index": NUMBERS_HTML, "messages": "[]"})
        platform = ReceiveSmsOnlineInfo(session=session)
        self.assertEqual(platform.messages("abc"), [])
        self.assertEqual(session.calls, [])


if __name__ == "__main__":
    unittest.main()
