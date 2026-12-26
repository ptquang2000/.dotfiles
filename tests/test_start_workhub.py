#!/usr/bin/env python3
"""Tests of scripts/start-workhub on a private tmux server, with a fake nvim and claude that write down their arguments."""
import os, shutil, subprocess, tempfile, time, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "start-workhub")
FAKE = '#!/bin/sh\n{ pwd -P; for a in "$@"; do echo "$a"; done; } > "$HOME/$(basename "$0").tmp"\nmv "$HOME/$(basename "$0").tmp" "$HOME/$(basename "$0").ran"\nexec sleep 60\n'


@unittest.skipUnless(shutil.which("tmux"), "no tmux")
class StartWorkhub(unittest.TestCase):
    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp(dir="/tmp"))  # short: a socket path has a limit
        self.work = os.path.join(self.home, "my.work")
        for d in ("my.work/.fanout", "bin"):
            os.makedirs(os.path.join(self.home, d))
        for tool in ("nvim", "claude"):
            self.put(f"bin/{tool}", FAKE)
            os.chmod(os.path.join(self.home, "bin", tool), 0o755)
        self.put(".tmux.conf", "set -g default-command /bin/sh\nset -g base-index 1\n")
        self.env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "TMUX_PANE", "WORKHUB_DIR", "XDG_CONFIG_HOME")}
        self.env.update(HOME=self.home, TMUX_TMPDIR=self.home, RIG_CONF=os.devnull, SHELL="/bin/sh", SESSION_KINDS="",
                        PATH=os.path.join(self.home, "bin") + ":" + os.environ["PATH"])

    def tearDown(self):
        self.tmux("kill-server")
        shutil.rmtree(self.home)

    def put(self, name, text):
        with open(os.path.join(self.home, name), "w") as f:
            f.write(text)

    def tmux(self, *args):
        return subprocess.run(["tmux", *args], env=self.env, capture_output=True, text=True).stdout.split("\n")[:-1]

    def start(self, **env):
        return subprocess.run([SCRIPT, "-d", self.work], env={**self.env, **env}, capture_output=True, text=True, timeout=20)

    def ran(self, tool):
        """The folder and the arguments that the fake tool got."""
        path = os.path.join(self.home, tool + ".ran")
        end = time.time() + 10
        while not os.path.exists(path):
            self.assertLess(time.time(), end, f"{tool} did not start")
            time.sleep(0.05)
        with open(path) as f:
            return f.read().splitlines()

    def windows(self, session="my_work"):
        return self.tmux("list-windows", "-t", "=" + session, "-F", "#{window_index} #{window_name}")

    def test_resumes_the_ledger_with_the_next_number(self):
        self.put("my.work/.fanout/FANOUT.md", "# Fanout\nCoordinator: fanout-79 work:1 %10\nCoordinator number: 80 (reset)\n")
        r = self.start(SESSION_KINDS="ralph=sonnet/low,coordinator=opus/medium")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.windows(), ["1 nvim", "2 fanout-81"])
        self.assertEqual(self.ran("nvim"), [self.work])
        got = self.ran("claude")
        self.assertEqual(got[:9], [self.work, "-n", "fanout-81", "--remote-control", "fanout-81", "--model", "opus", "--effort", "medium"])
        self.assertEqual(len(got), 10)
        self.assertIn(f"{self.work}/.fanout/FANOUT.md", got[9])
        self.assertIn("You are fanout-81.", got[9])

    def test_no_ledger(self):
        self.assertEqual(self.start().returncode, 0)
        self.assertEqual(self.ran("claude"), [self.work, "-n", "fanout-1", "--remote-control", "fanout-1"])

    def test_second_start_changes_nothing(self):
        self.start()
        self.assertIn("runs already", self.start().stdout)
        self.assertEqual(self.windows(), ["1 nvim", "2 fanout-1"])

    def test_a_plain_session_gets_what_is_missing(self):
        self.tmux("new-session", "-d", "-s", "my_work", "-n", "shell")
        r = self.start()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.windows(), ["1 shell", "2 nvim", "3 fanout-1"])
        self.assertEqual(self.tmux("display-message", "-p", "-t", "=my_work:", "#{window_name}"), ["nvim"])
        self.assertEqual(self.ran("nvim"), [self.work])
        self.assertEqual(self.ran("claude")[0], self.work)

    def test_a_running_server_gets_one_more_session(self):
        self.tmux("new-session", "-d", "-s", "other", "-n", "shell")
        self.assertEqual(self.start().returncode, 0)
        self.assertEqual(self.windows(), ["1 nvim", "2 fanout-1"])
        self.assertEqual(self.windows("other"), ["1 shell"])

    def test_only_the_ended_part_starts_again(self):
        self.start()
        self.tmux("kill-window", "-t", "=my_work:fanout-1")
        self.start()
        self.assertEqual(self.windows(), ["1 nvim", "2 fanout-1"])

    def test_no_second_coordinator(self):
        self.tmux("new-session", "-d", "-s", "other", "-n", "fanout-7", "sleep 60")
        self.assertIn("fanout-7 in other:1", self.start().stderr)
        self.assertEqual(self.windows(), ["1 nvim"])

    def test_an_ended_coordinator_does_not_count(self):
        self.tmux("new-session", "-d", "-s", "other", "-n", "fanout-7")
        self.start()
        self.assertEqual(self.windows(), ["1 nvim", "2 fanout-1"])


if __name__ == "__main__":
    unittest.main()
