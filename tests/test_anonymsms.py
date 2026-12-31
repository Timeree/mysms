import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from mysms.http import HttpError
from mysms.models import Number
from mysms.platforms.anonymsms import AnonymSMS, parse_messages, parse_numbers
from mysms.platforms.base import PlatformError

SITEMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://asms.ai/number/447723117822</loc><lastmod>2026-12-31T17:06:33.351Z</lastmod><changefreq>daily</changefreq><priority>0.4</priority></url>
<url><loc>https://asms.ai/number/3584573951360</loc><lastmod>2026-12-31T17:06:12.409Z</lastmod><changefreq>daily</changefreq><priority>0.4</priority></url>
<url><loc>https://asms.ai/number/3197058025879</loc><lastmod>2026-12-31T17:05:54.818Z</lastmod><changefreq>daily</changefreq><priority>0.4</priority></url>
<url><loc>https://asms.ai/number/447723117822</loc><lastmod>2026-12-31T17:06:33.351Z</lastmod><changefreq>daily</changefreq><priority>0.4</priority></url>
</urlset>
"""

MESSAGE_PAGE = """<div class="ring-gradient rounded-2xl bg-white/[0.03] p-5"><div class="flex items-center justify-between text-xs text-zinc-500"><span class="font-semibold text-cyan-300">SFSlots</span><time dateTime="2026-12-31T17:02:46.990Z">12/31/2026, 5:02:46 PM</time></div><p class="mt-2 text-[15px] leading-relaxed text-zinc-200">New year, new offer! 50 Golden Chips - no deposit needed. Claim: betgg.io/xNDvH 18 , T&amp;Cs apply, new players, chips 10p. OptOut: betgg.io/vZmuX</p></div><div class="ring-gradient rounded-2xl bg-white/[0.03] p-5"><div class="flex items-center justify-between text-xs text-zinc-500"><a class="font-semibold text-cyan-300 transition hover:text-cyan-200 hover:underline" href="/tiktok">TikTok</a><time dateTime="2026-12-30T23:29:04.590Z">12/30/2026, 11:29:04 PM</time></div><p class="mt-2 text-[15px] leading-relaxed text-zinc-200">[#][TikTok] 642570 is your verification code fJpzQvK2eu1</p><button type="button" aria-label="Copy code" title="Copy code" class="inline-flex items-center gap-2 transition mt-3 rounded-lg border border-white/10 bg-night px-3 py-1.5 font-mono text-lg font-bold tracking-widest text-white hover:border-white/25 hover:bg-white/[0.05]">642570<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-copy opacity-70" aria-hidden="true"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"></rect><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"></path></svg></button></div>"""


class AnonymSMSParsingTest(unittest.TestCase):
    def test_parse_numbers(self):
        numbers = parse_numbers(SITEMAP_XML)
        self.assertEqual(len(numbers), 3)
        self.assertEqual(
            numbers[0],
            Number(
                "anonymsms",
                "+447723117822",
                "GB",
                datetime(2026, 12, 31, 17, 6, 33, 351000, tzinfo=timezone.utc).timestamp(),
            ),
        )
        self.assertEqual(numbers[1].country, "FI")
        self.assertEqual(numbers[2].country, "NL")

    def test_parse_messages(self):
        messages = parse_messages(MESSAGE_PAGE, "+44 7723 159173")
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].sender, "SFSlots")
        self.assertIn("T&Cs apply", messages[0].text)
        self.assertEqual(messages[0].number, "+447723159173")
        self.assertEqual(
            messages[0].received_at,
            datetime(2026, 12, 31, 17, 2, 46, 990000, tzinfo=timezone.utc).timestamp(),
        )
        self.assertEqual(messages[1].sender, "TikTok")
        self.assertEqual(messages[1].text, "[#][TikTok] 642570 is your verification code fJpzQvK2eu1")
        self.assertGreater(messages[0].received_at, messages[1].received_at)

    def test_messages_unknown_number_returns_empty(self):
        platform = AnonymSMS()
        error = HttpError("https://asms.ai/number/0000000000", 404)
        with patch.object(platform._session, "text", side_effect=error):
            self.assertEqual(platform.messages("+0000000000"), [])

    def test_messages_blocked_raises_platform_error(self):
        platform = AnonymSMS()
        error = HttpError("https://asms.ai/number/447723159173", 403)
        with patch.object(platform._session, "text", side_effect=error):
            with self.assertRaises(PlatformError):
                platform.messages("+447723159173")


if __name__ == "__main__":
    unittest.main()
