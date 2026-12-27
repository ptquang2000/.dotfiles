"""opencode/link.sh: the config folder is real, and links only what git tracks."""
import os, shutil, subprocess, tempfile, unittest

LINK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "opencode", "link.sh")


@unittest.skipIf(os.name == "nt", "link.ps1 is the one for Windows")
class OpencodeLink(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.src, self.dest = self.tmp + "/repo/opencode", self.tmp + "/config/opencode"
        os.makedirs(self.src + "/instructions")
        os.makedirs(self.tmp + "/config")
        shutil.copy(LINK, self.src + "/link.sh")
        for name in ("opencode.jsonc", "cli.json", "instructions/a.md"):
            self.write(self.src + "/" + name, name)
        subprocess.run(["git", "init", "-q", self.tmp + "/repo"], check=True)
        subprocess.run(["git", "-C", self.tmp + "/repo", "add", "."], check=True)

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def link(self):
        return subprocess.run(["bash", self.src + "/link.sh", self.dest], check=True, capture_output=True, text=True)

    def test_folder_link_becomes_a_real_folder(self):
        self.write(self.src + "/skills/other/SKILL.md", "of a tool")
        self.write(self.src + "/service.json", "state")
        os.symlink(self.src, self.dest)
        self.link()
        self.assertFalse(os.path.islink(self.dest))
        self.assertEqual({n for n in os.listdir(self.dest) if os.path.islink(self.dest + "/" + n)},
                         {"opencode.jsonc", "cli.json", "instructions"})
        self.assertTrue(os.path.isfile(self.dest + "/skills/other/SKILL.md"))
        self.assertTrue(os.path.isfile(self.dest + "/service.json"))
        self.assertEqual(sorted(os.listdir(self.src)), ["cli.json", "instructions", "link.sh", "opencode.jsonc"])
        self.assertEqual(self.link().stdout, "", "a second run changes nothing")

    def test_real_file_stays_and_dead_link_goes(self):
        self.write(self.dest + "/cli.json", "mine")
        os.symlink(self.src + "/gone.md", self.dest + "/gone.md")
        self.assertIn("left alone", self.link().stderr)
        with open(self.dest + "/cli.json") as f:
            self.assertEqual(f.read(), "mine")
        self.assertFalse(os.path.lexists(self.dest + "/gone.md"))


if __name__ == "__main__":
    unittest.main()
