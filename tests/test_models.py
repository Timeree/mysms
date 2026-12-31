import unittest

from mysms.models import normalize_number
from mysms.util import extract_code


class ModelsTest(unittest.TestCase):
    def test_normalize_number(self):
        self.assertEqual(normalize_number("+1 (555) 123-4567"), "+15551234567")
        self.assertEqual(normalize_number("44 7700 900123"), "+447700900123")
        self.assertEqual(normalize_number("not a number"), "")

    def test_extract_code_prefers_keyword(self):
        self.assertEqual(extract_code("Your verification code is 483920."), "483920")
        self.assertEqual(extract_code("483920 is your code"), "483920")
        self.assertEqual(extract_code("【服务】验证码 6638，5分钟内有效"), "6638")

    def test_extract_code_ignores_noise(self):
        self.assertEqual(extract_code("Order 2024 shipped"), None)
        self.assertEqual(extract_code("Call me at 14155551234"), None)


if __name__ == "__main__":
    unittest.main()
