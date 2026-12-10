import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from scripts.projects import bound, MARKER, records


class ProjectTests(unittest.TestCase):
    def test_pages(self):
        first = dict(fields=["项目名称"], data=[["同名"]], record_id_list=["a"],
                     has_more=True, next_offset=1)
        fetch = Mock(side_effect=[first, dict(first, record_id_list=["b"], has_more=False)])
        self.assertEqual([p["id"] for p in records("t", fetch)], ["a", "b"])
        fetch.assert_called_with("t", 1)

    def test_failure_on_second_page(self):
        first = dict(fields=[], data=[], record_id_list=[], has_more=True, next_offset=1)
        with self.assertRaises(ValueError):
            records("t", Mock(side_effect=[first, ValueError("network")]))

    def test_nearest_binding(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            with self.assertRaises(ValueError):
                bound(root)
            (root / MARKER).write_text("a")
            child = root / "sub"
            child.mkdir()
            self.assertEqual(bound(child), "a")
            (child / MARKER).write_text("b")
            self.assertEqual(bound(child), "b")

    def test_command_flow(self):
        from unittest.mock import patch
        from scripts.projects import main, PROJECTS
        projects = [{"id": rid, "项目名称": "同名", "状态": ["待做"], "优先级": [priority]}
                    for rid, priority in [("a", "紧急"), ("b", "一般")]]
        tasks = [{"需求描述": "功能", "所属项目": [{"id": "a"}]}]

        def invoke(*args):
            with patch("sys.argv", ["projects", *args]):
                return main()

        with tempfile.TemporaryDirectory() as path, patch("scripts.projects.Path.cwd", return_value=Path(path)), patch(
                "scripts.projects.records", side_effect=lambda t: projects if t == PROJECTS else tasks):
            self.assertEqual(invoke("list", "--state", "待做", "--priority", "一般"), [projects[1]])
            invoke("bind", "a")
            projects[0]["项目名称"] = "改名"
            self.assertEqual(invoke("show")["迭代需求"], tasks)
            self.assertEqual(invoke("show", "b")["迭代需求"], [])
            with self.assertRaisesRegex(ValueError, "已绑定 a"):
                invoke("bind", "b")

    def test_nested_worktree(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            (root / MARKER).write_text("outer")
            child = root / "worktree"
            child.mkdir()
            (child / ".git").touch()
            with self.assertRaises(ValueError):
                bound(child)
