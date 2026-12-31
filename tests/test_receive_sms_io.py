import unittest
from unittest.mock import Mock, patch

from mysms.http import HttpError
from mysms.models import Number
from mysms.platforms.receive_sms_io import ReceiveSmsIo

HOME = '<a href="https://receive-sms.io/temporary-numbers/usa/" class="footerlist-item">USA</a>'
COUNTRY = '<a  class="tel" href="https://receive-sms.io/temporary-numbers/usa/12012751602/">+12012751602</a>'
INBOX = '''<section class="sms">
<div class="sms-item" data-time="1798748416">
<div class="left" data-title="From"><p>Lovepedia</p></div>
<div class="right" data-title="Time">recently</div>
<div class="center" data-title="Message"><span dir="ltr">Lovepedia OTP code: [redacted]</span></div></div>
<div class="sms-item" data-time="1798748430">
<div class="left" data-title="From"><p>Domain</p></div>
<div class="right" data-title="Time">recently</div>
<div class="center" data-title="Message"><span dir="ltr">[redacted] is your Domain verification code!</span></div></div>
</section>'''


class ReceiveSmsIoTest(unittest.TestCase):
    @patch("mysms.platforms.receive_sms_io.time.sleep")
    def test_directory_and_inbox(self, _sleep):
        session = Mock()
        session.text.side_effect = [HOME * 2, COUNTRY * 2, INBOX, HttpError("inbox", 404)]
        adapter = ReceiveSmsIo(session)
        self.assertEqual(adapter.numbers(), [Number("receive_sms_io", "+12012751602", "US")])
        messages = adapter.messages("+1 (201) 275-1602")
        self.assertEqual([(m.sender, m.received_at) for m in messages], [("Domain", 1798748430), ("Lovepedia", 1798748416)])
        self.assertTrue(messages[0].text.endswith("Domain verification code!"))
        self.assertEqual(adapter.messages("+12012751602"), [])
