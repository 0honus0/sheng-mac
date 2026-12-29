import os
from pathlib import Path
import subprocess
import sys
import tomllib
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from ssh_boot import configure_menu, enable_ssh


class LoginTests(unittest.TestCase):
    def test_upstream_menu(self):
        menu = '''version = 1
[boot]
timeout = 1
default = "xnu"
[[entry]]
id = "xnu"
title = "Boot"
type = "xnu"
args = "data-persist=2"
[[entry]]
id = "install"
title = "Initialize macOS Data and boot"
confirm = "Erase macOS Data and initialize it from this installation seed?"
confirm_titles = ["Initialize Data and boot"]
confirm_args = ["data-reset=1 aks-data-identity=2"]
type = "xnu"
args = "data-persist=2"
[[entry]]
id = "reset"
title = "Restart"
type = "action"
action = "reset"
[[entry]]
id = "shutdown"
title = "Power off"
type = "action"
action = "shutdown"
'''
        for original in (menu, menu.replace("timeout = 1", "timeout = 8")):
            self.assertEqual(configure_menu(original, False), original)
            enabled = configure_menu(original, True)
            self.assertEqual(enabled, original.replace("data-persist=2",
                             "data-persist=2 enable-jobs=com.openssh.sshd", 1))
            self.assertEqual(configure_menu(enabled, True), enabled)
        for unsafe in (menu.replace('default = "xnu"', 'default = "install"'),
                       menu.replace("confirm =", "removed ="),
                       menu.replace("data-persist=2", "data-reset=1", 1)):
            with self.assertRaises(ValueError):
                configure_menu(unsafe, True)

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
