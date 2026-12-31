import unittest
from unittest import mock

from mysms.models import Message, Number
from mysms.platforms.receivesmsonline import (
    Receivesmsonline,
    parse_messages,
    parse_numbers,
    parse_relative_time,
)

HOME_HTML = """
<table class="ntable">
<tbody>
<tr>
			<td><img src="https://www.receivesmsonline.net/images/ca.png" title="Canada" alt="Canada" width="40px" height="27px"></td>
			<td><a href="https://www.receivesmsonline.net/receive-sms-online-17786537487.html">+17786537487</a></td>
			<td>(<b>Canada</b> - Received <span style="color: #72a4f7;">1614</span> messages in total.)</td>
			<td align="center"><a class="btn btn-sm" href="https://www.receivesmsonline.net/receive-sms-online-17786537487.html"> Read SMS </a></td>
			</tr><tr>
			<td><img src="https://www.receivesmsonline.net/images/uk.png" title="United Kingdom" alt="United Kingdom" width="40px" height="27px"></td>
			<td><a href="https://www.receivesmsonline.net/receive-sms-online-447441906710.html">+447441906710</a></td>
			<td>(<b>United Kingdom</b> - Received <span style="color: #72a4f7;">1706</span> messages in total.)</td>
			<td align="center"><a class="btn btn-sm" href="https://www.receivesmsonline.net/receive-sms-online-447441906710.html"> Read SMS </a></td>
			</tr><tr>
			<td><img src="https://www.receivesmsonline.net/images/usa.png" title="USA" alt="USA" width="40px" height="27px"></td>
			<td><a href="https://www.receivesmsonline.net/receive-sms-online-13178558067.html">+13178558067</a></td>
			<td>(<b>USA</b> - Received <span style="color: #72a4f7;">1593</span> messages in total.)</td>
			<td align="center"><a class="btn btn-sm" href="https://www.receivesmsonline.net/receive-sms-online-13178558067.html"> Read SMS </a></td>
			</tr>
</tbody>
</table>
"""

NUMBER_HTML = """
<div class="container  mt-5  px-lg-5">
<h3 class="mb-3 h3">FREE <strong>Canada SMS</strong> - Number +17786537487</h3>
<div id="no-more-tables" class="table-responsive"><table class="table table-hover table-bordered table-sm"><thead><tr><th>From Number</th><th>Time</th><th id="msgh">Message</th></tr></thead><tbody><tr><td data-title="From Number">1323320XXXX</td><td data-title="Time">8 minutes ago</td><td style="word-wrap: break-word;" data-title="Message">Login verification code: 9666. Never tell the code to anyone!(Alipay)</td></tr><tr><td data-title="From Number">1209436XXXX</td><td data-title="Time">6 minutes ago</td><td style="word-wrap: break-word;" data-title="Message">Use 914 257 to verify your Instagram account.</td></tr><tr><td data-title="From Number">1443627XXXX</td><td data-title="Time">2 hours ago</td><td style="word-wrap: break-word;" data-title="Message">[TikTok] The 2-step verification for your account was updated on 12/22 08:24 UTC in unknown. If this<br />
wasn&#38;#39;t you, check your TikTok inbox for details. </td></tr><tr><td data-title="From Number">1450800XXXX</td><td data-title="Time">2 hours ago</td><td style="word-wrap: break-word;" data-title="Message">Your passcode for the transaction &#38;#38;#39;dfdsfsdf&#38;#38;#39; is: 969088</td></tr><tr><td data-title="From Number">1254253XXXX</td><td data-title="Time">3 hours ago</td><td style="word-wrap: break-word;" data-title="Message">[Yalla] You are retrieving your password. 824926 is your verification code, DO NOT tell anyone or<br />
your account might be stolen.</td></tr><tr><td data-title="From Number">1204817XXXX</td><td data-title="Time">1 hour ago</td><td style="word-wrap: break-word;" data-title="Message">[AmazingTalker] AmazingTalker mobile authentication token? 240734?</td></tr></tbody></table></div>
"""


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.urls = []

    def text(self, url, **kwargs):
        self.urls.append(url)
        return self.pages.get(url, HOME_HTML)


class ReceivesmsonlineTest(unittest.TestCase):
    def test_parse_numbers_real_homepage_fixture(self):
        numbers = parse_numbers(HOME_HTML)
        self.assertEqual(
            numbers,
            [
                Number("receivesmsonline", "+17786537487", "CA"),
                Number("receivesmsonline", "+447441906710", "GB"),
                Number("receivesmsonline", "+13178558067", "US"),
            ],
        )

    def test_parse_numbers_dedupes(self):
        page = HOME_HTML.replace("</tbody>", HOME_HTML[HOME_HTML.find("<tr>"):HOME_HTML.find("</tr>") + 5] + "</tbody>")
        numbers = parse_numbers(page)
        self.assertEqual(len(numbers), 3)

    def test_parse_messages_real_number_fixture(self):
        now = 1_700_000_000.0
        messages = parse_messages(NUMBER_HTML, "+17786537487", now=now)
        self.assertEqual(len(messages), 6)
        self.assertEqual(messages[0], Message(
            "receivesmsonline",
            "+17786537487",
            "1209436XXXX",
            "Use 914 257 to verify your Instagram account.",
            now - 360,
        ))
        self.assertEqual([item.sender for item in messages[:4]], [
            "1209436XXXX",
            "1323320XXXX",
            "1204817XXXX",
            "1443627XXXX",
        ])
        self.assertEqual(messages[2].received_at, now - 3600)
        self.assertEqual(messages[-1].received_at, now - 10800)
        for item in messages:
            self.assertEqual(item.platform, "receivesmsonline")
            self.assertEqual(item.id, "")

    def test_parse_messages_decodes_html_entities_and_breaks(self):
        now = 1_700_000_000.0
        messages = parse_messages(NUMBER_HTML, "+17786537487", now=now)
        by_sender = {item.sender: item for item in messages}
        self.assertEqual(
            by_sender["1450800XXXX"].text,
            "Your passcode for the transaction 'dfdsfsdf' is: 969088",
        )
        self.assertEqual(
            by_sender["1443627XXXX"].text,
            "[TikTok] The 2-step verification for your account was updated on 12/22 08:24 UTC in unknown. "
            "If this\nwasn't you, check your TikTok inbox for details.",
        )
        self.assertEqual(
            by_sender["1254253XXXX"].text,
            "[Yalla] You are retrieving your password. 824926 is your verification code, DO NOT tell anyone or\n"
            "your account might be stolen.",
        )

    def test_parse_messages_mismatch_or_empty(self):
        self.assertEqual(parse_messages(NUMBER_HTML, "+19999999999", now=1.0), [])
        self.assertEqual(parse_messages(HOME_HTML, "+17786537487", now=1.0), [])
        self.assertEqual(parse_messages(NUMBER_HTML, "", now=1.0), [])

    def test_parse_relative_time(self):
        now = 1_700_000_000.0
        self.assertEqual(parse_relative_time("8 minutes ago", now), now - 480)
        self.assertEqual(parse_relative_time("1 hour ago", now), now - 3600)
        self.assertEqual(parse_relative_time("2 days ago", now), now - 172800)
        self.assertEqual(parse_relative_time("just now", now), now)
        self.assertIsNone(parse_relative_time("unknown", now))

    def test_adapter_numbers_and_messages_offline(self):
        base = "https://www.receivesmsonline.net"
        session = FakeSession({
            f"{base}/": HOME_HTML,
            f"{base}/receive-sms-online-17786537487.html": NUMBER_HTML,
        })
        platform = Receivesmsonline(session=session)
        with mock.patch("mysms.platforms.receivesmsonline.time.sleep"):
            numbers = platform.numbers()
            messages = platform.messages("+17786537487")
            unknown = platform.messages("+19999999999")
            invalid = platform.messages("not-a-number")
        self.assertEqual(len(numbers), 3)
        self.assertEqual(len(messages), 6)
        self.assertEqual(unknown, [])
        self.assertEqual(invalid, [])
        self.assertEqual(session.urls[-1], f"{base}/receive-sms-online-19999999999.html")


if __name__ == "__main__":
    unittest.main()
