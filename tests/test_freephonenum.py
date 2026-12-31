import unittest
from unittest import mock

from mysms.platforms.base import PlatformError
from mysms.platforms.freephonenum import FreePhoneNum
from mysms.http import HttpError

LISTING_FIXTURE = """
<div class="card p-5 mb-4" id="c-belgium">
  <h2 class="text-lg font-bold mb-3">Belgium <span class="text-muted font-normal text-sm">(3 numbers)</span></h2>
  <div class="flex flex-wrap gap-2 numgrid">
    <a href="/be/receive-sms/460210041" title="Receive SMS on 460210041 (Belgium)">460210041</a>
    <a href="/be/receive-sms/466900037" title="Receive SMS on 466900037 (Belgium)">466900037</a>
    <a href="/be/receive-sms/466900037" title="Receive SMS on 466900037 (Belgium)">466900037</a>
  </div>
</div>
<div class="card p-5 mb-4" id="c-belgium">
  <h2 class="text-lg font-bold mb-3">Belgium <span class="text-muted font-normal text-sm">(1 numbers)</span></h2>
  <div class="flex flex-wrap gap-2 numgrid">
    <a href="/bg/receive-sms/460210376" title="Receive SMS on 460210376 (Belgium)">460210376</a>
  </div>
</div>
<div class="card p-5 mb-4" id="c-canada">
  <h2 class="text-lg font-bold mb-3">Canada <span class="text-muted font-normal text-sm">(1 numbers)</span></h2>
  <div class="flex flex-wrap gap-2 numgrid">
    <a href="/ca/receive-sms/2012673475" title="Receive SMS on 2012673475 (Canada)">2012673475</a>
  </div>
</div>
<div class="card p-5 mb-4" id="c-poland">
  <h2 class="text-lg font-bold mb-3">Poland <span class="text-muted font-normal text-sm">(1 numbers)</span></h2>
  <div class="flex flex-wrap gap-2 numgrid">
    <a href="/po/receive-sms/732100527" title="Receive SMS on 732100527 (Poland)">732100527</a>
  </div>
</div>
<div class="card p-5 mb-4" id="c-random">
  <h2 class="text-lg font-bold mb-3">Random <span class="text-muted font-normal text-sm">(1 numbers)</span></h2>
  <div class="flex flex-wrap gap-2 numgrid">
    <a href="/za/receive-sms/87240508610186" title="Receive SMS on 87240508610186 (Random)">87240508610186</a>
  </div>
</div>
"""

MESSAGES_FIXTURE = """
<div id="messages">
  <div class="msg" data-service="Other">
    <div class="avatar" style="background:#2563eb">S</div>
    <div class="flex-1 min-w-0">
      <div class="flex items-center gap-2 mb-0.5 flex-wrap">
        <span class="font-bold text-sm">Sender</span>
        <a href="https://freephonenum.com/receive-sms-from/2743784" class="text-muted text-xs mono">201-340-****</a>
      </div>
      <div class="text-ink break-words js-msgtext">Your SMS verification code is: 471854</div>
    </div>
  </div>
  <div class="ad-slot my-3.5 min-h-[110px]">
    <ins class="adsbygoogle" style="display:block;width:100%"></ins>
  </div>
  <div class="msg" data-service="Other">
    <div class="avatar" style="background:#7c3aed">S</div>
    <div class="flex-1 min-w-0">
      <div class="flex items-center gap-2 mb-0.5 flex-wrap">
        <span class="font-bold text-sm">Sender</span>
        <a href="https://freephonenum.com/receive-sms-from/2743802" class="text-muted text-xs mono">318-246-****</a>
      </div>
      <div class="text-ink break-words js-msgtext">&lt;#&gt; [LiveMe] &quot;6166&quot; is your confirmation code
fRP/XbuvbY9</div>
    </div>
  </div>
  <div class="msg" data-service="Other">
    <div class="avatar" style="background:#f59e0b">S</div>
    <div class="flex-1 min-w-0">
      <div class="flex items-center gap-2 mb-0.5 flex-wrap">
        <span class="font-bold text-sm">Sender</span>
        <a href="https://freephonenum.com/receive-sms-from/2743793" class="text-muted text-xs mono">714-733-****</a>
      </div>
      <div class="text-ink break-words js-msgtext">From: Allstate Drivewise. You&#039;re just one step away. 317746  UAT</div>
    </div>
  </div>
</div>
"""


class FreePhoneNumTest(unittest.TestCase):
    def setUp(self):
        self.platform = FreePhoneNum()

    def test_numbers_parses_and_dedupes(self):
        with mock.patch.object(self.platform, "_get", return_value=LISTING_FIXTURE) as get:
            numbers = self.platform.numbers()
        get.assert_called_once_with("https://freephonenum.com/receive-sms")
        self.assertEqual(
            [(n.number, n.country) for n in numbers],
            [
                ("+32460210041", "BE"),
                ("+32466900037", "BE"),
                ("+32460210376", "BE"),
                ("+12012673475", "CA"),
                ("+48732100527", "PL"),
            ],
        )
        self.assertTrue(all(n.platform == "freephonenum" and n.updated_at is None for n in numbers))

    def test_messages_parses_real_html(self):
        with mock.patch.object(
            self.platform, "_get", side_effect=[LISTING_FIXTURE, MESSAGES_FIXTURE]
        ) as get:
            messages = self.platform.messages("+1 201 267 3475")
        self.assertEqual(
            [c.args[0] for c in get.call_args_list],
            [
                "https://freephonenum.com/receive-sms",
                "https://freephonenum.com/ca/receive-sms/2012673475",
            ],
        )
        self.assertEqual(len(messages), 3)
        self.assertEqual(messages[0].sender, "201-340-****")
        self.assertEqual(messages[0].text, "Your SMS verification code is: 471854")
        self.assertEqual(messages[1].text, '<#> [LiveMe] "6166" is your confirmation code\nfRP/XbuvbY9')
        self.assertEqual(messages[2].text, "From: Allstate Drivewise. You're just one step away. 317746  UAT")
        self.assertTrue(all(m.platform == "freephonenum" and m.number == "+12012673475" for m in messages))
        self.assertTrue(all(m.received_at is None and m.id == "" for m in messages))

    def test_unknown_number_returns_empty(self):
        with mock.patch.object(self.platform, "_get", return_value=LISTING_FIXTURE) as get:
            self.assertEqual(self.platform.messages("+19999999999"), [])
        get.assert_called_once()

    def test_message_page_404_returns_empty(self):
        error = HttpError("https://freephonenum.com/ca/receive-sms/2012673475", 404, "not found")
        with mock.patch.object(self.platform, "_get", side_effect=[LISTING_FIXTURE, error]):
            self.assertEqual(self.platform.messages("+12012673475"), [])

    def test_http_error_becomes_platform_error(self):
        error = HttpError("https://freephonenum.com/receive-sms", 403, "forbidden")
        with mock.patch.object(self.platform, "_get", side_effect=error):
            with self.assertRaises(PlatformError):
                self.platform.numbers()


if __name__ == "__main__":
    unittest.main()
