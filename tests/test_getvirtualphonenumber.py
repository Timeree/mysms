import unittest
from datetime import datetime, timezone
from unittest import mock

from mysms.http import HttpError
from mysms.models import Number
from mysms.platforms.getvirtualphonenumber import GetVirtualPhoneNumber

NUMBERS_PAYLOAD = {
    "total": 2,
    "numbers": [
        {
            "number": "+17755184015",
            "country_code": "us",
            "online": True,
            "last_sms": "2026-12-31T21:18:39.053Z",
            "added": "2026-12-28",
        },
        {
            "number": "+447460688486",
            "country_code": "gb",
            "online": True,
            "last_sms": None,
            "added": "2026-10-01",
        },
        {"number": "+17755184015", "country_code": "us", "online": True},
        {"number": "+19999999999", "country_code": "us", "online": False},
    ],
}

SMS_PAYLOAD = {
    "number": "+17755184015",
    "messages": [
        {"service": "Discord", "from": None, "text": "Your Discord security code is: 957419", "received": "2026-12-31T21:18:39.053Z"},
        {"service": None, "from": None, "text": "pickle-app verification code: 72", "received": "2026-12-31T20:46:34.933Z"},
    ],
}

EMPTY_PAYLOAD = {"number": "+17755184015", "messages": []}


class GetVirtualPhoneNumberTest(unittest.TestCase):
    def setUp(self):
        self.platform = GetVirtualPhoneNumber()

    def test_numbers_parses_online_rows(self):
        with mock.patch.object(self.platform, "_json", return_value=NUMBERS_PAYLOAD):
            numbers = self.platform.numbers()
        self.assertEqual([item.number for item in numbers], ["+17755184015", "+447460688486"])
        self.assertEqual(numbers[0].country, "US")
        self.assertEqual(numbers[0].updated_at, datetime(2026, 12, 31, 21, 18, 39, 53000, tzinfo=timezone.utc).timestamp())
        self.assertEqual(numbers[1].country, "GB")

    def test_numbers_rejects_bad_payload(self):
        with mock.patch.object(self.platform, "_json", return_value={"oops": []}):
            with self.assertRaises(Exception):
                self.platform.numbers()

    def test_messages_parses_and_sorts(self):
        with mock.patch.object(self.platform, "_json", return_value=SMS_PAYLOAD):
            messages = self.platform.messages("+1 775 518 4015")
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].sender, "Discord")
        self.assertEqual(messages[0].text, "Your Discord security code is: 957419")
        self.assertEqual(messages[0].number, "+17755184015")
        self.assertGreater(messages[0].received_at, messages[1].received_at)

    def test_messages_unknown_number(self):
        err = HttpError("https://x", 404, "Unknown number")
        with mock.patch.object(self.platform, "_json", side_effect=err):
            self.assertEqual(self.platform.messages("+19999999999"), [])

    def test_messages_bad_payload(self):
        with mock.patch.object(self.platform, "_json", return_value={"messages": {"x": 1}}):
            with self.assertRaises(Exception):
                self.platform.messages("+17755184015")


if __name__ == "__main__":
    unittest.main()
