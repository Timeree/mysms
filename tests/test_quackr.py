from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from mysms.models import Number
from mysms.platforms.base import PlatformError
from mysms.platforms.quackr import Quackr, _parse_messages, _parse_numbers


class QuackrParsingTests(unittest.TestCase):
    def test_real_number_list_fixture(self):
        payload = json.loads(
            '[{"added":"1706812302000","locale":"us","status":"Online","number":"17759802006"},'
            '{"added":"1706812302000","locale":"us","status":"Online","number":"17019976600"},'
            '{"added":"1706812302000","locale":"us","status":"Offline","number":"15551234567"},'
            '{"added":"1706812302000","locale":"uk","provider":"provider-a","status":"Online","number":"447488949307"}]'
        )
        self.assertEqual(
            _parse_numbers(payload, 1),
            [
                Number("quackr", "+447488949307", "GB", 1706812302.0),
                Number("quackr", "+17019976600", "US", 1706812302.0),
                Number("quackr", "+17759802006", "US", 1706812302.0),
            ],
        )

    def test_observed_verification_failure_is_not_mistaken_for_empty_messages(self):
        fixture = json.loads('{"error":"Verification failed"}')
        with self.assertRaisesRegex(PlatformError, "Verification failed"):
            _parse_messages(fixture, "+447488949307")

    def test_invalid_number_returns_empty(self):
        self.assertEqual(Quackr().messages("invalid"), [])


if __name__ == "__main__":
    unittest.main()
