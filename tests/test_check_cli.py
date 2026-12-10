import subprocess
import unittest
from unittest.mock import Mock
from scripts.check_cli import check


class CheckCliTest(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(check(find=lambda _: None)[0], 1)

    def test_installed(self):
        run = Mock(return_value=subprocess.CompletedProcess([], 0, "1.0", ""))
        self.assertEqual(check(lambda _: "/bin/lark-cli", run)[0], 0)
        self.assertEqual(run.call_args.args[0], ["/bin/lark-cli", "--version"])

    def test_failed(self):
        run = Mock(return_value=subprocess.CompletedProcess([], 1, "", ""))
        self.assertEqual(check(lambda _: "cli", run)[0], 1)

    def test_timeout(self):
        run = Mock(side_effect=subprocess.TimeoutExpired("cli", 10))
        self.assertEqual(check(lambda _: "cli", run)[0], 1)
