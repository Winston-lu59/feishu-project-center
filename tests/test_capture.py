import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from capture import capture, parser


class CaptureTests(unittest.TestCase):
    def setUp(self):
        config = patch("capture.settings", return_value={"base": "base", "projects": "projects"})
        config.start()
        self.addCleanup(config.stop)
        self.args = parser().parse_args(["project", "--name", "B", "--description", "介绍",
                                        "--request-id", "477b109a-f543-45ae-a466-fba28a75271d"])

    def test_defaults(self):
        self.assertEqual((self.args.state, self.args.priority), ("待完善", "不急"))

    def test_timeout_preserves_request_id(self):
        with patch("capture.subprocess.run", side_effect=subprocess.TimeoutExpired("cli", 60)):
            with self.assertRaisesRegex(ValueError, str(self.args.request_id)):
                capture(self.args)

    def test_invalid_receipt(self):
        result = subprocess.CompletedProcess([], 0, '{"data":{"record":{"record_id":null}}}', '')
        with patch("capture.subprocess.run", return_value=result):
            with self.assertRaisesRegex(ValueError, "记录 ID 无效"):
                capture(self.args)
