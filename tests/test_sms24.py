import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from mysms.http import HttpError
from mysms.models import Number
from mysms.platforms.base import PlatformError
from mysms.platforms.sms24 import SMS24, parse_messages, parse_numbers

SITEMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
    <loc>https://sms24.me/en/numbers/447575363102</loc>
    <lastmod>2026-12-25T07:30:09+00:00</lastmod>
            </url>
    <url>
    <loc>https://sms24.me/en/numbers/447455982990</loc>
    <lastmod>2026-11-06T09:30:07+00:00</lastmod>
            </url>
    <url>
    <loc>https://sms24.me/en/numbers/447868209860</loc>
    <lastmod>2026-11-06T09:30:07+00:00</lastmod>
            </url>
</urlset>
"""

MESSAGE_PAGE = """<dl class="messages">
<dt>2 minutes ago</dt>
<dd data-message-id="m1"><a class="callout" href="/en/messages/google">From: Google</a><span>G-123456 is your Google verification code.</span></dd>
<dt>1 hour ago</dt>
<dd><a href="/en/messages/whatsapp">From: WhatsApp</a><span>Your code is 123-456 &amp; valid.</span></dd>
<dt>3 days ago</dt>
<dd><a href="/en/messages/telegram">From: Telegram</a><span>&lt;b&gt;Login code: 48291&lt;/b&gt;</span></dd>
</dl>
"""


class SMS24ParsingTest(unittest.TestCase):
    def test_parse_numbers(self):
        numbers = parse_numbers(SITEMAP_XML)
        self.assertEqual(len(numbers), 3)
        self.assertEqual(
            numbers[0],
            Number(
                "sms24",
                "+447575363102",
                "",
                datetime(2026, 12, 25, 7, 30, 9, tzinfo=timezone.utc).timestamp(),
            ),
        )
        self.assertEqual(numbers[1].number, "+447455982990")

    def test_parse_messages(self):
        now = 1_800_000_000.0
        messages = parse_messages(MESSAGE_PAGE, "+44 7575 363102", now=now)
        self.assertEqual(len(messages), 3)
        self.assertEqual(messages[0].sender, "Google")
        self.assertEqual(messages[0].text, "G-123456 is your Google verification code.")
        self.assertEqual(messages[0].received_at, now - 120)
        self.assertEqual(messages[0].id, "m1")
        self.assertEqual(messages[0].number, "+447575363102")
        self.assertEqual(messages[1].sender, "WhatsApp")
        self.assertEqual(messages[1].text, "Your code is 123-456 & valid.")
        self.assertEqual(messages[1].received_at, now - 3600)
        self.assertEqual(messages[2].text, "<b>Login code: 48291</b>")
        self.assertEqual(messages[2].received_at, now - 3 * 86400)

    def test_messages_unknown_number_returns_empty(self):
        platform = SMS24()
        error = HttpError("https://sms24.me/en/numbers/0000000000", 404)
        with patch.object(platform._session, "text", side_effect=error):
            self.assertEqual(platform.messages("+0000000000"), [])

    def test_messages_blocked_raises_platform_error(self):
        platform = SMS24()
        error = HttpError("https://sms24.me/en/numbers/447575363102", 403)
        with patch.object(platform._session, "text", side_effect=error):
            with self.assertRaises(PlatformError):
                platform.messages("+447575363102")


if __name__ == "__main__":
    unittest.main()
