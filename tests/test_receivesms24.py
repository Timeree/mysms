import unittest
from unittest import mock

from mysms.models import Number
from mysms.platforms.base import PlatformError
from mysms.platforms.receivesms24 import Receivesms24, parse_cards, parse_numbers

NUMBERS_HTML = """
<div class="grid grid-cols-12">
<div class="col-span-12 sm:col-span-6 md:col-span-4 xl:col-span-3 sm:mx-2">
    <div wire:id="I6mAK0k5RgQ0AEVI6SqO" wire:initial-data="{&quot;fingerprint&quot;:{&quot;path&quot;:&quot;numbers&quot;}}" class="relative  bg-white  border border-gray-300 shadow mb-2">
    <div class="absolute left-0 top-0">
        <span class="flag-icon flag-icon-us text-3xl opacity-75 "></span>
    </div>
        <div class="text-center py-6">
        <span class="font-bold text-2xl">
            +14434642635
        </span>
    </div>
    <div class="grid grid-cols-12">
        <div class="col-span-6 px-2">
            <span class="font-bold">
                Messages: 181
            </span>
        </div>
        <div class="col-span-6 text-right">
            <a href="https://receivesms24.com/number/824">
                <button type="button">Open &gt;</button>
            </a>
        </div>
    </div>
</div>
<!-- Livewire Component wire-end:I6mAK0k5RgQ0AEVI6SqO -->
</div>
<div class="col-span-12 sm:col-span-6 md:col-span-4 xl:col-span-3 sm:mx-2">
    <div wire:id="HesX0RHf7z6qlxzHQH7x" class="relative  bg-red-50  border border-gray-300 shadow mb-2">
    <div class="absolute left-0 top-0">
        <span class="flag-icon flag-icon-ca text-3xl opacity-75 "></span>
    </div>
            <div class="absolute right-0 top-0">
            <span class="text-red-700 font-bold">Expired</span>
        </div>
        <div class="text-center py-6">
        <span class="font-bold text-2xl">
            +15812049470
        </span>
    </div>
    <div class="grid grid-cols-12">
        <div class="col-span-6 px-2">
            <span class="font-bold">
                Messages: 809
            </span>
        </div>
        <div class="col-span-6 text-right">
            <a href="https://receivesms24.com/number/708">
                <button type="button">Open &gt;</button>
            </a>
        </div>
    </div>
</div>
<!-- Livewire Component wire-end:HesX0RHf7z6qlxzHQH7x -->
</div>
<div class="col-span-12 sm:col-span-6 md:col-span-4 xl:col-span-3 sm:mx-2">
    <div wire:id="gNhO9xqhCNBeggeeK5mX" class="relative  bg-red-50  border border-gray-300 shadow mb-2">
    <div class="absolute left-0 top-0">
        <span class="flag-icon flag-icon-gb text-3xl opacity-75 "></span>
    </div>
            <div class="absolute right-0 top-0">
            <span class="text-red-700 font-bold">Expired</span>
        </div>
        <div class="text-center py-6">
        <span class="font-bold text-2xl">
            +447441368791
        </span>
    </div>
    <div class="grid grid-cols-12">
        <div class="col-span-6 px-2">
            <span class="font-bold">
                Messages: 1262
            </span>
        </div>
        <div class="col-span-6 text-right">
            <a href="https://receivesms24.com/number/560">
                <button type="button">Open &gt;</button>
            </a>
        </div>
    </div>
</div>
<!-- Livewire Component wire-end:gNhO9xqhCNBeggeeK5mX -->
</div>
</div>
"""

APP_ONLY_PAGE = """
<main>
    <div class="text-center my-10">
        <span class="block pb-4">United States</span>
        <h3 class="text-4xl font-bold">+14434642635 <span class="material-icons">content_copy</span></h3>
        <span class="font-bold">Received Messages: 181</span>
        <span class="block text-gray-700 italic">Last Message: 2026-12-27 07:10:43</span>
    </div>
    <div class="bg-green-200 text-green-900 border border-green-900 px-2 py-4  text-center">
        <h3 class="font-bold text-3xl">App Only Phone Number</h3>
        <div class="">
            <p>
                Download the Android App to access this phone number.<br/>
                <a href="https://play.google.com/store/apps/details?id=com.receivesms24.application&amp;utm_source=app_only&amp;utm_medium=website" target="_blank">
                    <button type="button"><span class="material-icons">android</span> Download</button>
                </a>
            </p>
        </div>
    </div>
</main>
"""

PUBLIC_PAGE = """
<main>
    <div class="text-center my-10">
        <span class="block pb-4">Canada</span>
        <h3 class="text-4xl font-bold">+15812049470 <span class="material-icons">content_copy</span></h3>
        <span class="font-bold">Received Messages: 809</span>
        <span class="block text-gray-700 italic">Last Message: 2026-03-20 00:30:05</span>
    </div>
    <div class="grid grid-cols-12 p-2">
        <div class="col-span-6 text-right">
            <a href="https://receivesms24.com/number/708/messages">
                <button type="button">Messages &gt;</button>
            </a>
        </div>
    </div>
</main>
"""

REDIRECT_HOME = """
<main>
    <div class="text-center font-bold py-3">
        <h3 class="text-3xl">Available Phone Numbers</h3>
    </div>
    <div class="text-center py-10">
        <a href="https://receivesms24.com"><button type="button">All Available Phone Numbers</button></a>
    </div>
</main>
"""


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.urls = []

    def text(self, url, **kwargs):
        self.urls.append(url)
        return self.pages.get(url, "")


class Receivesms24Test(unittest.TestCase):
    def test_parse_cards_real_fixture_skips_expired(self):
        cards = parse_cards(NUMBERS_HTML)
        self.assertEqual(cards, [(Number("receivesms24", "+14434642635", "US"), "824")])

    def test_parse_numbers_dedupes(self):
        numbers = parse_numbers(NUMBERS_HTML + NUMBERS_HTML)
        self.assertEqual(numbers, [Number("receivesms24", "+14434642635", "US")])

    def test_adapter_numbers_offline(self):
        base = "https://receivesms24.com"
        session = FakeSession({f"{base}/numbers": NUMBERS_HTML})
        platform = Receivesms24(session=session)
        self.assertEqual(
            platform.numbers(),
            [Number("receivesms24", "+14434642635", "US")],
        )
        self.assertEqual(session.urls, [f"{base}/numbers"])

    def test_unknown_number_returns_empty(self):
        base = "https://receivesms24.com"
        session = FakeSession({f"{base}/numbers": NUMBERS_HTML})
        platform = Receivesms24(session=session)
        with mock.patch("mysms.platforms.receivesms24.time.sleep"):
            self.assertEqual(platform.messages("+19999999999"), [])
            self.assertEqual(platform.messages("+15812049470"), [])
            self.assertEqual(platform.messages("not-a-number"), [])

    def test_app_only_number_reports_platform_error(self):
        base = "https://receivesms24.com"
        session = FakeSession({
            f"{base}/numbers": NUMBERS_HTML,
            f"{base}/number/824": APP_ONLY_PAGE,
        })
        platform = Receivesms24(session=session)
        with mock.patch("mysms.platforms.receivesms24.time.sleep"):
            with self.assertRaisesRegex(PlatformError, "App Only"):
                platform.messages("+14434642635")
        self.assertEqual(session.urls, [f"{base}/numbers", f"{base}/number/824"])

    def test_public_messages_redirect_reports_platform_error(self):
        base = "https://receivesms24.com"
        session = FakeSession({
            f"{base}/number/708": PUBLIC_PAGE,
            f"{base}/number/708/messages": REDIRECT_HOME,
        })
        platform = Receivesms24(session=session)
        platform._cards = [(Number("receivesms24", "+15812049470", "CA"), "708")]
        platform._cards_at = float("inf")
        with mock.patch("mysms.platforms.receivesms24.time.sleep"):
            with self.assertRaisesRegex(PlatformError, "重定向"):
                platform.messages("+15812049470")
        self.assertEqual(
            session.urls,
            [f"{base}/number/708", f"{base}/number/708/messages"],
        )


if __name__ == "__main__":
    unittest.main()
