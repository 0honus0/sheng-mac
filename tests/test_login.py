import os
from pathlib import Path
import subprocess
import sys
import tomllib
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from ssh_boot import enable_ssh


class LoginTests(unittest.TestCase):
    def test_boot(self):
        raw = 'id="xnu"\ntype="xnu"\nargs = "aks=1 data-persist=2"\n'
        changed = enable_ssh(raw)
        self.assertEqual(tomllib.loads(changed)["args"],
                         "aks=1 data-persist=2 enable-jobs=com.openssh.sshd")
        self.assertEqual(changed, enable_ssh(changed))
        for other in (raw.replace("xnu", "linux"), raw.replace("aks=1", "data-reset=1"),
                      raw.replace("aks=1", "disable-jobs=com.openssh.sshd"),
                      raw.replace("aks=1", "x" * 990)):
            with self.assertRaises(ValueError):
                enable_ssh(other)
        merged = enable_ssh(raw.replace("aks=1", "enable-jobs=test"))
        self.assertIn("enable-jobs=test,com.openssh.sshd ", merged)

    def test_widgets(self):
        script = SCRIPTS / "widget-recovery.sh"
        shell = os.getenv("BASH_EXE", "bash")
        subprocess.run([shell, "-n", script], check=True)
        ok = "loginwindow KeybagUnlockSuccess\n"
        auto = "loginwindow autoLogin\n"
        bad = "NotificationCenter Keybag locked canAppearInSecureEnvironment\n"
        failure = "loginwindow KeybagUnlockFailed\n"
        for log, matched in ((auto + ok + bad, True), (ok + bad, False),
                             (auto + bad, False), (auto + bad + ok, False),
                             (auto + ok, False), (auto + ok + failure + bad, False)):
            run = subprocess.run([shell, script.as_posix(), "match"], input=log, text=True)
            self.assertEqual(run.returncode, 0 if matched else 1)
