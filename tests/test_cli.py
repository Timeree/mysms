import unittest

from mysms import cli


class CliTest(unittest.TestCase):
    def test_parser_accepts_commands(self):
        parser = cli.build_parser()
        args = parser.parse_args(["update", "--check"])
        self.assertEqual(args.command, "update")
        self.assertTrue(args.check)
        args = parser.parse_args(["watch", "+15550000001", "--code", "--interval", "1"])
        self.assertTrue(args.code)
        self.assertEqual(args.interval, 1.0)
        args = parser.parse_args(["numbers", "-p", "quackr", "--country", "us", "--json"])
        self.assertEqual(args.platform, ["quackr"])
        self.assertTrue(args.json)


if __name__ == "__main__":
    unittest.main()
