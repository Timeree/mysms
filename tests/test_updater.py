import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from mysms.updater import UpdateError, update_repo


def git(cwd, *args):
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.test",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.test",
    }
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True)


class UpdaterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.origin = self.root / "origin.git"
        self.seed = self.root / "seed"
        self.work = self.root / "work"
        git(self.root, "init", "--bare", "-b", "main", str(self.origin))
        git(self.root, "clone", str(self.origin), str(self.seed))
        git(self.seed, "checkout", "-B", "main")
        (self.seed / "file.txt").write_text("one\n")
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "first")
        git(self.seed, "push", "-u", "origin", "main")
        git(self.root, "clone", str(self.origin), str(self.work))

    def test_up_to_date(self):
        out = update_repo(repo=self.work)
        self.assertEqual(out["state"], "current")
        self.assertFalse(out["updated"])

    def test_update_behind(self):
        (self.seed / "file.txt").write_text("two\n")
        git(self.seed, "commit", "-am", "second")
        git(self.seed, "push")
        check = update_repo(repo=self.work, check=True)
        self.assertEqual(check["state"], "behind")
        self.assertEqual(check["behind"], 1)
        out = update_repo(repo=self.work)
        self.assertTrue(out["updated"])
        self.assertEqual(len(out["commits"]), 1)
        self.assertEqual((self.work / "file.txt").read_text(), "two\n")

    def test_dirty_worktree_refused(self):
        (self.work / "file.txt").write_text("dirty\n")
        with self.assertRaises(UpdateError):
            update_repo(repo=self.work)

    def test_diverged_refused(self):
        (self.seed / "file.txt").write_text("remote\n")
        git(self.seed, "commit", "-am", "remote")
        git(self.seed, "push")
        (self.work / "file.txt").write_text("local\n")
        git(self.work, "commit", "-am", "local")
        with self.assertRaises(UpdateError):
            update_repo(repo=self.work)

    def test_detached_head_refused(self):
        git(self.work, "checkout", "--detach")
        with self.assertRaises(UpdateError):
            update_repo(repo=self.work)

    def test_non_repo_refused(self):
        with self.assertRaises(UpdateError):
            update_repo(repo=self.root / "missing")


if __name__ == "__main__":
    unittest.main()
