import unittest
from unittest import mock

from mysms import aggregator
from mysms.models import Message, Number
from mysms.platforms.base import Platform, PlatformError


class FakePlatform(Platform):
    id = "fake"
    name = "Fake"
    url = "https://example.test"

    def numbers(self):
        return [Number("fake", "+15550000001", "us"), Number("fake", "+15550000001", "US")]

    def messages(self, number):
        if number != "+15550000001":
            return []
        return [
            Message("fake", number, "Bank", "code 123456", 100),
            Message("fake", number, "Bank", "code 123456", 100),
        ]


class BrokenPlatform(Platform):
    id = "broken"
    name = "Broken"
    url = "https://broken.test"

    def numbers(self):
        raise PlatformError("boom")

    def messages(self, number):
        raise PlatformError("boom")


class AggregatorTest(unittest.TestCase):
    def test_collect_numbers_dedupes_and_reports_failures(self):
        registry = {"fake": FakePlatform, "broken": BrokenPlatform}
        with mock.patch.object(aggregator, "discover", return_value=(registry, {})):
            numbers, failures = aggregator.collect_numbers()
        self.assertEqual(numbers, [Number("fake", "+15550000001", "US")])
        self.assertEqual([(item.platform, item.error) for item in failures], [("broken", "boom")])

    def test_import_errors_become_failures(self):
        with mock.patch.object(aggregator, "discover", return_value=({"fake": FakePlatform}, {"bad": "ImportError: boom"})):
            numbers, failures = aggregator.collect_numbers()
        self.assertEqual(len(numbers), 1)
        self.assertEqual(failures[0].platform, "bad")
        self.assertIn("适配器加载失败", failures[0].error)

    def test_unknown_platform(self):
        with mock.patch.object(aggregator, "discover", return_value=({"fake": FakePlatform}, {})):
            with self.assertRaises(ValueError):
                aggregator.collect_numbers(["nope"])

    def test_fetch_messages_dedupes(self):
        with mock.patch.object(aggregator, "discover", return_value=({"fake": FakePlatform}, {})):
            messages, failures = aggregator.fetch_messages("+1 555 000 0001", ["fake"])
        self.assertEqual(failures, [])
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].number, "+15550000001")


if __name__ == "__main__":
    unittest.main()
