import unittest
from unittest.mock import Mock, patch

from mysms.models import Number
from mysms.platforms.free_sms_receive import FreeSmsReceive

LIST = '''<div class="number-boxes">
<div class="number-boxes-item d-flex flex-column ">
<div class="col-12"><img src="/static/img/flags/united_kingdom.png" class="number-boxes-item-ico " alt="Flag Image"></div>
<h4 class="number-boxes-item-number">+447311193908</h4>
<div class="col-12"><a href="/message/447311193908.html" class="number-boxes-item-button button blue stroke rounded">Receive</a></div>
</div></div><ul class="pagination flex-wrap"><li class="page-item"><a class="page-link text-dark" href="/phone/2.html" >2</a></li></ul>'''
INBOX = '''<div class="row border-bottom table-primary mobile_hide">From Time Message</div>
<div class="row border-bottom table-hover  bg-messages">
<div class="col-xs-12 col-md-2"><div class="mobile_hide">Huawei</div><div class="mobile_show message_head">From Huawei</div></div>
<div class="col-xs-0 col-md-2">12/31/2026, 3:46:30 PM</div>
<div class="col-xs-12 col-md-8" style="color:#666464;">[redacted] - Huawei verification code.</div></div>
<div class="row border-bottom table-hover "><div class="col-xs-12">Ad</div></div>'''


class FreeSmsReceiveTest(unittest.TestCase):
    @patch("mysms.platforms.free_sms_receive.time.sleep")
    def test_pagination_dedup_and_inbox(self, _sleep):
        session = Mock()
        session.text.side_effect = [LIST, LIST, INBOX, LIST]
        adapter = FreeSmsReceive(session)
        self.assertEqual(adapter.numbers(), [Number("free_sms_receive", "+447311193908", "GB")])
        self.assertEqual(session.text.call_args.args[0], adapter.url + "/phone/2.html")
        msg, = adapter.messages("+447311193908")
        self.assertEqual((msg.sender, msg.text), ("Huawei", "[redacted] - Huawei verification code."))
        self.assertIsNone(msg.received_at)
        self.assertEqual(adapter.messages("+999999999999999"), [])
