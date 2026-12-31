import unittest
from unittest.mock import Mock, patch

from mysms.http import HttpError
from mysms.models import Number
from mysms.platforms.smspva import SmsPva

LIST = '''<div class="fn-list" id="fn-list" data-preview>
<div class="fn-row" data-code="PL" hidden>
  <div class="fn-number"><a dir="ltr" href="/free-phone-numbers/poland/48889818964">+48 889 818 964</a></div>
  <div class="fn-age"><time datetime="2026-12-31T17:14:45+00:00">2026-12-31</time></div>
  <a class="fn-view" href="/free-phone-numbers/poland/48889818964">View SMS</a>
</div></div>'''

INBOX = '''<div class="fn-messages" id="fn-messages" data-nosnippet>
<article class="fn-message fn-blocked"><div class="fn-meta"><strong dir="auto">Facebook</strong>
<time datetime="2026-12-31T20:00:14+03:00">2026-12-31 20:00:14 UTC+3</time></div>
<p dir="auto">This service does not support this number. Try another number.</p></article>
<article class="fn-message"><div class="fn-meta"><strong dir="auto">SMARTpozycz</strong>
<time datetime="2026-12-31T20:14:45+03:00">2026-12-31 20:14:45 UTC+3</time></div>
<p dir="auto">Dokoncz wniosek o pozyczke od Pozyczkodawcy i skorzystaj na [redacted]</p></article></div>'''


class SmsPvaTest(unittest.TestCase):
    @patch("mysms.platforms.smspva.time.sleep")
    def test_list_and_inbox(self, _sleep):
        session = Mock()
        session.text.side_effect = [LIST, INBOX]
        adapter = SmsPva(session)
        self.assertEqual(adapter.numbers(), [Number("smspva", "+48889818964", "PL", 1798737285.0)])
        msg, = adapter.messages("+48 889 818 964")
        self.assertEqual((msg.sender, msg.received_at, msg.id), ("SMARTpozycz", 1798737285.0, ""))
        self.assertTrue(msg.text.startswith("Dokoncz wniosek"))

    @patch("mysms.platforms.smspva.time.sleep")
    def test_unknown(self, _sleep):
        session = Mock()
        session.text.side_effect = [LIST, LIST, HttpError("inbox", 404)]
        adapter = SmsPva(session)
        self.assertEqual(adapter.messages("+48000000000"), [])
        self.assertEqual(adapter.messages("+48889818964"), [])
        self.assertEqual(adapter.messages("+48889818964"), [])
