import contextlib
import io
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import setup


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.home = root / "test home"
        self.tmp = root / "shared tmp"
        self.home.mkdir()
        self.tmp.mkdir()
        self.app = setup.Setup(self.home, self.tmp)
        self.profile = json.loads((setup.SOURCE / "example.json").read_text())
        self.shell = self.app.shell
        self.initial = b'# Existing settings\nexport EXAMPLE="existing"\n'
        self.shell.write_bytes(self.initial)
        self.shell.chmod(0o640)
        self.sims = self.tmp / "mobile-sims.n"
        self.sims.write_text("7\n")
        self.sims.chmod(0o644)
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_round_trip_and_repeated_install(self):
        self.app.install(self.profile)
        self.app.install(self.profile)
        self.assertEqual(self.shell.read_bytes().count(setup.MARKER), 1)
        self.assertTrue(all(p.is_file() for p in self.app.files.values()))
        self.assertEqual(self.sims.read_text(), "2\n")
        self.assertEqual((self.tmp / "mobile-logic.n").read_text(), "1\n")
        self.assertEqual((self.tmp / "mobile-slots.n").read_text(), "1\n")
        self.assertEqual(stat.S_IMODE(self.app.record.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.app.files["profile.json"].stat().st_mode), 0o600)
        subprocess.run(["/bin/zsh", "-n", str(self.shell)], check=True)
        extra = b'export LATER="keep me"\n'
        with self.shell.open("ab") as f:
            f.write(extra)
        self.app.undo()
        self.app.undo()
        self.assertEqual(self.shell.read_bytes(), self.initial + extra)
        self.assertEqual(stat.S_IMODE(self.shell.stat().st_mode), 0o640)
        self.assertEqual(self.sims.read_text(), "7\n")
        self.assertEqual(stat.S_IMODE(self.sims.stat().st_mode), 0o644)
        self.assertEqual(list(self.tmp.iterdir()), [self.sims])
        self.assertFalse(any(p.exists() for p in self.app.files.values()))
        self.assertFalse(self.app.record.exists())

    def test_no_preexisting_shell(self):
        self.shell.unlink()
        self.app.install(self.profile)
        self.assertTrue(self.shell.is_file())
        self.app.undo()
        self.assertFalse(self.shell.exists())

    def test_install_without_native_scheduler(self):
        self.app.install({"workspaces": {"web": {}}})
        self.assertEqual(self.shell.read_bytes(), self.initial)
        self.assertEqual(self.sims.read_text(), "7\n")
        self.assertEqual(list(self.tmp.iterdir()), [self.sims])
        self.app.undo()
        self.assertEqual(self.shell.read_bytes(), self.initial)

    def test_preserves_new_changes(self):
        self.app.install(self.profile)
        self.sims.write_text("3\n")
        path = self.app.files["load.py"]
        path.write_text("user edits")
        with self.assertRaises(ValueError):
            self.app.install(self.profile)
        self.app.undo()
        self.assertEqual(path.read_text(), "user edits")
        self.assertEqual(self.sims.read_text(), "3\n")

    def test_shell_only_restores_missing_caps(self):
        self.app.install(self.profile)
        self.sims.write_text("4\n")
        (self.tmp / "mobile-logic.n").unlink()
        slots = self.tmp / "mobile-slots.n"
        slots.unlink()
        target = self.tmp / "unrelated"
        slots.symlink_to(target)
        subprocess.run(["/bin/zsh", "-f", str(self.shell)], check=True)
        self.assertEqual(self.sims.read_text(), "4\n")
        self.assertEqual((self.tmp / "mobile-logic.n").read_text(), "1\n")
        self.assertFalse(target.exists())

    def test_refuses_unmanaged_files_before_install(self):
        path = self.app.files["exec.bash"]
        path.parent.mkdir(parents=True)
        path.write_text("unrelated hook")
        with self.assertRaises(ValueError):
            self.app.install(self.profile)
        self.assertEqual(path.read_text(), "unrelated hook")
        self.assertFalse(self.app.record.exists())
        self.assertFalse(self.app.files["budget.py"].exists())
        self.assertEqual(self.shell.read_bytes(), self.initial)

    def test_refuses_symlinks_before_install(self):
        (self.tmp / "mobile-logic.n").symlink_to(self.sims)
        with self.assertRaises(ValueError):
            self.app.install(self.profile)
        self.assertEqual(self.sims.read_text(), "7\n")
        self.assertFalse(self.app.record.exists())

    def test_validates_before_writing(self):
        for profile in [
            {},
            {"workspaces": {"web": {"defaults": {"TEST": 3}}}},
            {"workspaces": {"web": {"shared_infra": ""}}},
            {**self.profile, "native": "../elsewhere"},
            {**self.profile, "native": "a; exit 1"},
            {**self.profile, "native": 4},
        ]:
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                self.app.install(profile)
        self.assertFalse(self.app.config.exists())

    def test_install_failure_rolls_back(self):
        write = setup.write

        def fail_on_shell(path, *args):
            if path == self.shell:
                raise OSError("interrupted")
            write(path, *args)

        with patch.object(setup, "write", fail_on_shell), self.assertRaises(OSError):
            self.app.install(self.profile)
        self.assertEqual(self.shell.read_bytes(), self.initial)
        self.assertEqual(self.sims.read_text(), "7\n")
        self.assertEqual(list(self.tmp.iterdir()), [self.sims])
        self.assertFalse(any(p.exists() for p in self.app.files.values()))
        self.assertFalse(self.app.record.exists())

    @unittest.skipUnless(shutil.which("nodenv"), "requires nodenv")
    def test_real_nodenv_hook_and_exit_status(self):
        self.app.install({"workspaces": self.profile["workspaces"]})
        (self.home / "pnpm-workspace.yaml").touch()
        package = self.home / "package.json"
        package.write_text('{"name":"web"}')
        root = self.home / ".nodenv"
        binary = root / "versions/fixture/bin/pnpm"
        binary.parent.mkdir(parents=True)
        binary.write_text("""#!/bin/sh
echo "$VITEST_MAX_WORKERS/$E2E_WORKERS/$MAC_DEV_BUDGET_HELD"
printf '<%s>\\n' "$@"
exit 42
""")
        binary.chmod(0o700)

        def run(**overrides):
            env = {
                "HOME": str(self.home),
                "PATH": os.environ["PATH"],
                "NODENV_ROOT": str(root),
                "NODENV_VERSION": "fixture",
                **overrides,
            }
            proc = subprocess.run(
                ["nodenv", "exec", "pnpm", "test:unit", "two words", ""],
                cwd=self.home,
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 42, proc.stderr)
            flags, *args = proc.stdout.splitlines()
            self.assertEqual(args, ["<test:unit>", "<two words>", "<>"])
            return flags

        self.assertEqual(run(), "2/1/1")
        self.assertEqual(run(E2E_WORKERS="3"), "2/3/1")
        self.assertEqual(run(MAC_DEV_BUDGET="off"), "//")
        package.write_text('{"name":"unmanaged"}')
        self.assertEqual(run(), "//")
        self.app.undo()
        package.write_text('{"name":"web"}')
        self.assertEqual(run(), "//")
