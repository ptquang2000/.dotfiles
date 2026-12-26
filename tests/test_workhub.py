#!/usr/bin/env python3
"""Tests of scripts/workhub: who must act, the notes by hand, a failed read, a ticket that leaves the page. No network."""
import importlib.machinery, importlib.util, json, os, subprocess, sys, tempfile, unittest

WORKHUB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "workhub")
sys.dont_write_bytecode = True
os.environ["RIG_CONF"] = os.devnull  # the settings of this machine do not reach the tests
os.environ["WORKHUB_NAMES"] = "app-ios=ios"
loader = importlib.machinery.SourceFileLoader("workhub", WORKHUB)
workhub = importlib.util.module_from_spec(importlib.util.spec_from_loader("workhub", loader))
loader.exec_module(workhub)


def pr(n, **more):
    return {"n": n, "repo": "app-ios", "title": f"ABC-1: iOS | x{n}", "url": f"https://x/{n}", "draft": False, "conflict": False,
            "approved": False, "threads": 0, "checks": "success", **more}


class Judge(unittest.TestCase):
    def judge(self, status="In Review", prs=(), asked=(), sess=None, note=None):
        return workhub.judge(status, list(prs), list(asked), sess, note, set())[0]

    def test_group(self):
        self.assertEqual(self.judge(prs=[pr(1)]), "review")
        self.assertEqual(self.judge(prs=[pr(1, approved=True)]), "you")
        self.assertEqual(self.judge(prs=[pr(1, approved=True, checks="failure")]), "work")
        self.assertEqual(self.judge(prs=[pr(1), pr(2, threads=1)]), "work")
        self.assertEqual(self.judge(prs=[pr(1)], asked=[("Design", "Which text?")]), "review")
        self.assertEqual(self.judge(asked=[("Design", "Which text?")]), "person")
        self.assertEqual(self.judge(sess=(False, True, "", "")), "you")
        self.assertEqual(self.judge("Ready for QA", sess=(False, True, "", "")), "qa")
        self.assertEqual(self.judge("Open"), "new")

    def test_note_wins(self):
        self.assertEqual(self.judge(prs=[pr(1)], note="you: choose the fix"), "you")
        self.assertEqual(self.judge(prs=[pr(1)], note="Sam: answer"), "person")


class Page(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.put("notes/ABC-1.md", "# ABC-1\nwaits: Sam: answer\n\nMy own text.\n")
        self.put("docs/x-review/ios/1.md", "# 1 | ABC-1 | x\nafter: #2 (git conflict)\n")
        self.cache("jira", {k: {"title": "A title", "status": "In Review", "type": "Bug", "priority": "Major"} for k in ("ABC-1", "ABC-2")})
        self.cache("prs", [pr(1), pr(2, title="ABC-2: iOS | y")])

    def put(self, name, text):
        path = os.path.join(self.tmp.name, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def cache(self, name, data):
        self.put(f".cache/workhub/{name}.json", json.dumps({"at": "2026-12-26 12:00", "data": data}))

    def read(self, name):
        with open(os.path.join(self.tmp.name, name), encoding="utf-8") as f:
            return f.read()

    def run_it(self, *args, path=os.environ["PATH"], jira="jira get"):
        return subprocess.run([sys.executable, WORKHUB, *args], capture_output=True, text=True, env={**os.environ, "WORKHUB_DIR": self.tmp.name, "WORKHUB_JIRA": jira, "PATH": path})

    def test_note_stays(self):
        self.assertEqual(self.run_it("--offline").returncode, 0)
        self.assertIn("  waits   Sam: answer\n", self.read("WORK.md"))
        self.assertIn("  note    My own text.\n", self.read("WORK.md"))
        self.assertIn("My own text.", self.read("notes/ABC-1.md"))

    def test_merge_order(self):
        os.remove(os.path.join(self.tmp.name, "notes/ABC-1.md"))
        self.run_it("--offline")
        self.assertIn("merge: ios#1 is after #2", self.read("WORK.md"))

    def test_ticket_leaves(self):
        self.run_it("--offline")
        self.cache("jira", {"ABC-1": {"title": "A title", "status": "In Review", "type": "Bug", "priority": "Major"}})
        self.assertIn("work | ABC-2 | left the page", self.run_it("--offline").stdout)
        self.assertIn("**ABC-2** A title https://x/2", self.read("WORK.done.md"))

    def test_failed_read_keeps_the_page(self):
        r = self.run_it(path=self.tmp.name)
        self.assertEqual(r.returncode, 1)
        self.assertIn("NOT READ: jira, prs", self.read("WORK.md"))
        self.assertIn("**ABC-1**", self.read("WORK.md"))
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "WORK.done.md")))

    def test_no_jira(self):
        """With no Jira the keys come from the PRs, the sessions that are not done, and the notes that wait."""
        self.put("notes/ABC-3.md", "# ABC-3: only a note\nwaits: you: choose\n")
        self.put("notes/ABC-4.md", "# ABC-4 an old note\n")
        self.put(".fanout/repo/ABC-5/.ralph/ABC-5/PROGRESS.md", "## 1 | start\n")
        self.put(".fanout/repo/ABC-6/.ralph/ABC-6/DONE", "")
        r = self.run_it("--offline", jira="")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        page = self.read("WORK.md")
        self.assertIn("- **ABC-1** iOS | x1", page)
        self.assertIn("- **ABC-3** only a note", page)
        self.assertIn("- **ABC-5**", page)
        self.assertNotIn("ABC-4", page)
        self.assertNotIn("ABC-6", page)
        self.assertNotIn("Jira", page)

    def test_nothing_at_all(self):
        """An empty folder, no gh and no Jira: a page that says what it could not read."""
        with tempfile.TemporaryDirectory() as empty:
            r = subprocess.run([sys.executable, WORKHUB], capture_output=True, text=True, env={**os.environ, "WORKHUB_DIR": empty, "WORKHUB_JIRA": "", "PATH": empty})
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("NOT READ: prs", workhub.text_of(os.path.join(empty, "WORK.md")))


if __name__ == "__main__":
    unittest.main()
