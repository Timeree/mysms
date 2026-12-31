import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from mysms.http import HttpError
from mysms.models import Message, Number
from mysms.platforms.base import PlatformError
from mysms.platforms.onlinesim import OnlineSim


API = "https://onlinesim.io/api/v1/free_numbers_content/countries"
GERMANY = API + "/germany"
TARGET = "4917689833702"
DETAIL = GERMANY + "/" + TARGET

# Trimmed live responses; message bodies are replaced with harmless fixture text.
INDEX = {"response": "1", "counties": [
    {"country": 49, "name": "germany", "online": True, "locale": "Германия", "slug": "germany"},
    {"country": 61, "name": "australia", "online": False, "locale": "Австралия", "slug": "australia"},
]}
ACTIVE = {"country": 49, "full_number": TARGET, "number": "17689833702", "is_archive": False}
NUMBERS = {"response": "1", "numbers": [
    ACTIVE, ACTIVE,
    {"country": 49, "full_number": "4917689828961", "number": "17689828961", "is_archive": True},
]}
INBOX = {"response": "1", "online": True, "messages": {
    "current_page": 1,
    "next_page_url": DETAIL + "?page=2",
    "data": [
        {"id": 23456211, "my_number": "17689833702", "in_number": "TCS",
         "text": "[redacted]", "created_at": "2026-12-31T16:58:28.000000Z"},
        {"id": 23456221, "my_number": "17689833702", "in_number": "Uber",
         "text": "[redacted] &amp; test", "created_at": "2026-12-31T16:59:16.000000Z"},
    ],
}}


class OnlineSimTests(unittest.TestCase):
    def setUp(self):
        clock = patch("mysms.platforms.onlinesim.time.sleep")
        self.sleep = clock.start()
        self.addCleanup(clock.stop)

    def platform(self, responses):
        session = Mock()
        session.json.side_effect = responses.__getitem__
        return OnlineSim(session), session

    def test_lists_only_active_numbers_with_country_and_no_guessed_timestamp(self):
        platform, session = self.platform({API: INDEX, GERMANY: NUMBERS})
        self.assertEqual(platform.numbers(), [Number("onlinesim", "+" + TARGET, "DE")])
        self.assertEqual([call.args[0] for call in session.json.call_args_list], [API, GERMANY])
        self.assertGreater(self.sleep.call_args.args[0], 0)

    def test_messages_use_number_specific_route_sort_and_decode_entities(self):
        platform, session = self.platform({API: INDEX, DETAIL: INBOX})
        messages = platform.messages("+49 (1768) 983-3702")
        self.assertEqual(messages[0], Message(
            "onlinesim", "+" + TARGET, "Uber", "[redacted] & test",
            datetime(2026, 12, 31, 16, 59, 16, tzinfo=timezone.utc).timestamp(), "23456221",
        ))
        self.assertEqual([message.id for message in messages], ["23456221", "23456211"])
        self.assertEqual([call.args[0] for call in session.json.call_args_list], [API, DETAIL])

    def test_bad_number_is_not_a_platform_error(self):
        platform, _ = self.platform({API: INDEX, GERMANY + "/4910000000000": {
            "response": "BAD_NUMBER:4917689833702",
        }})
        self.assertEqual(platform.messages("+4910000000000"), [])

    def test_does_not_attribute_another_numbers_messages_to_target(self):
        other = GERMANY + "/4917689833757"
        platform, _ = self.platform({API: INDEX, other: INBOX})
        self.assertEqual(platform.messages("+4917689833757"), [])

    def test_reports_unexpected_response(self):
        platform, _ = self.platform({API: INDEX, DETAIL: {"response": "1"}})
        with self.assertRaises(PlatformError):
            platform.messages("+" + TARGET)

    def test_retries_a_transient_transport_failure_once(self):
        session = Mock()
        session.json.side_effect = [INDEX, HttpError(GERMANY, 0, "Remote end closed connection without response"), NUMBERS]
        self.assertEqual(OnlineSim(session).numbers(), [Number("onlinesim", "+" + TARGET, "DE")])
        self.assertEqual([call.args[0] for call in session.json.call_args_list], [API, GERMANY, GERMANY])
