import unittest
from datetime import datetime, timezone
from unittest import mock

from mysms.http import HttpError
from mysms.platforms.base import PlatformError
from mysms.platforms.sms_receive import SmsReceive

NUMBERS_FIXTURE = """
<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
  <a href="./" class="bg-white rounded-2xl border border-gray-200 hover:border-violet-300 shadow-sm hover:shadow-md transition-all duration-300 group flex items-center justify-between p-3.5 relative overflow-hidden">
    <div class="flex items-center gap-3">
      <div class="relative shrink-0">
        <img src="flags/netherlands-flag.jpg" alt="Netherlands" class="w-10 h-10 object-contain p-1 rounded-full shadow-sm border-2 border-white ring-1 ring-gray-100 bg-gray-50">
        <span class="absolute bottom-0 right-0 w-3 h-3 border-2 border-white rounded-full bg-emerald-500 animate-pulse"></span>
      </div>
      <div>
        <div class="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-0.5">
          Netherlands        </div>
        <div class="text-lg font-black text-gray-900 group-hover:text-violet-600 tracking-tight transition-colors">
          +3197058040709        </div>
      </div>
    </div>
    <div class="text-right shrink-0">
      <span class="bg-gray-100 text-gray-600 font-black text-[10px] px-2 py-1 rounded-md">
        124 SMS
      </span>
    </div>
  </a>
  <a href="447428534755-UnitedKingdom" class="bg-white rounded-2xl border border-gray-200 hover:border-violet-300 shadow-sm hover:shadow-md transition-all duration-300 group flex items-center justify-between p-3.5 relative overflow-hidden">
    <div class="flex items-center gap-3">
      <div class="relative shrink-0">
        <img src="flags/unitedkingdom-flag.jpg" alt="UnitedKingdom" class="w-10 h-10 object-contain p-1 rounded-full shadow-sm border-2 border-white ring-1 ring-gray-100 bg-gray-50">
      </div>
      <div>
        <div class="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-0.5">
          UnitedKingdom        </div>
        <div class="text-lg font-black text-gray-900 group-hover:text-violet-600 tracking-tight transition-colors">
          +447428534755        </div>
      </div>
    </div>
  </a>
  <a href="3584573951684-Finland" class="bg-white rounded-2xl border border-gray-200 hover:border-violet-300 shadow-sm hover:shadow-md transition-all duration-300 group flex items-center justify-between p-3.5 relative overflow-hidden">
    <div class="flex items-center gap-3">
      <div class="relative shrink-0">
        <img src="flags/finland-flag.jpg" alt="Finland" class="w-10 h-10 object-contain p-1 rounded-full shadow-sm border-2 border-white ring-1 ring-gray-100 bg-gray-50">
      </div>
      <div>
        <div class="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-0.5">
          Finland        </div>
        <div class="text-lg font-black text-gray-900 group-hover:text-violet-600 tracking-tight transition-colors">
          +3584573951684        </div>
      </div>
    </div>
  </a>
</div>
"""

MESSAGES_FIXTURE = """[
  {"mesaje_id":6537247,"telefon":"44785751XXXX","mesaj":"####","data":"2026-12-31 17:05:45","telefon_id":"44742853XXXX"},
  {"mesaje_id":6537232,"telefon":"Excelon","mesaj":"####","data":"2026-12-31 15:20:43","telefon_id":"44742853XXXX"},
  {"mesaje_id":6537208,"telefon":"GCloudApps","mesaj":"####","data":"2026-12-31 13:12:30","telefon_id":"44742853XXXX"}
]"""

PROTECTED_FIXTURE = """[
  {"mesaje_id":6537244,"telefon":"Roblox","mesaj":"To view message you need to <a href=\\"login.php\\" class=\\"text-violet-600 font-bold underline\\">Login<\\/a> or <a href=\\"register_private.php\\" class=\\"text-emerald-600 font-bold underline\\">Sign up<\\/a>","data":"2026-12-31 16:46:09","telefon_id":"319705804XXXX"},
  {"mesaje_id":6537217,"telefon":"AUTHMSG","mesaj":"Your code is <b>123456</b> &amp; ready","data":"2026-12-31 14:11:16","telefon_id":"319705804XXXX"}
]"""

NO_RESULT_FIXTURE = '[{"mesaje_id":"0","telefon":"xxx","mesaj":"no result","data":"xxx","telefon_id":"9999999999"}]'


class SmsReceiveTest(unittest.TestCase):
    def setUp(self):
        self.platform = SmsReceive()

    def test_numbers_parses_cards(self):
        with mock.patch.object(self.platform, "_get", return_value=NUMBERS_FIXTURE) as get:
            numbers = self.platform.numbers()
        get.assert_called_once_with("https://sms-receive.net/")
        self.assertEqual(
            [(n.number, n.country) for n in numbers],
            [
                ("+3197058040709", "NL"),
                ("+447428534755", "GB"),
                ("+3584573951684", "FI"),
            ],
        )
        self.assertTrue(all(n.platform == "sms_receive" and n.updated_at is None for n in numbers))

    def test_messages_parses_json(self):
        with mock.patch.object(self.platform, "_get", return_value=MESSAGES_FIXTURE) as get:
            messages = self.platform.messages("+447428534755")
        url = get.call_args.args[0]
        self.assertEqual(url, "https://sms-receive.net/get_sms_register.php?phone=447428534755")
        self.assertEqual(len(messages), 3)
        first = messages[0]
        self.assertEqual(first.platform, "sms_receive")
        self.assertEqual(first.number, "+447428534755")
        self.assertEqual(first.sender, "44785751XXXX")
        self.assertEqual(first.text, "####")
        self.assertEqual(first.id, "6537247")
        expected = datetime(2026, 12, 31, 17, 5, 45, tzinfo=timezone.utc).timestamp()
        self.assertEqual(first.received_at, expected)
        self.assertEqual(messages[1].sender, "Excelon")
        self.assertGreaterEqual(messages[0].received_at, messages[1].received_at)

    def test_messages_strips_protected_html_and_decodes_entities(self):
        with mock.patch.object(self.platform, "_get", return_value=PROTECTED_FIXTURE):
            messages = self.platform.messages("+3197058040709")
        self.assertEqual(messages[0].text, "To view message you need to Login or Sign up")
        self.assertEqual(messages[1].text, "Your code is 123456 & ready")

    def test_unknown_number_returns_empty(self):
        with mock.patch.object(self.platform, "_get", return_value=NO_RESULT_FIXTURE):
            self.assertEqual(self.platform.messages("+9999999999"), [])

    def test_http_error_becomes_platform_error(self):
        error = HttpError("https://sms-receive.net/", 403, "forbidden")
        with mock.patch.object(self.platform, "_get", side_effect=error):
            with self.assertRaises(PlatformError):
                self.platform.numbers()


if __name__ == "__main__":
    unittest.main()
