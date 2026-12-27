import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import budget as b

WORKSPACES = json.loads(Path(b.__file__).with_name("example.json").read_text())["workspaces"]


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.addCleanup(os.chdir, Path.cwd())
        (self.root / "pnpm-workspace.yaml").touch()
        (self.root / "package.json").write_text('{"name":"api"}')
        (self.root / "scripts").mkdir()
        (self.root / "scripts/agent-env.mjs").write_text("API_AGENT_SHARED_INFRA")
        (self.root / "sub").mkdir()
        os.chdir(self.root / "sub")
        self.state = self.root / "state"
        self.native = self.root / "tmp"
        for k, v in [("STATE", self.state), ("NATIVE", self.native)]:
            p = patch.object(b, k, v)
            p.start()
            self.addCleanup(p.stop)
        self.children = []
        self.addCleanup(self.close_processes)

    def close_processes(self):
        for p in self.children:
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)

    def test_workspace(self):
        self.assertEqual(b.locate(".", WORKSPACES), ("api", self.root))
        (self.root / "package.json").write_text('{"name":"elsewhere"}')
        self.assertEqual(b.locate(".", WORKSPACES), (None, None))
        (self.root / "package.json").write_text('{"name":"web"}')
        os.chdir(self.temp.name)
        self.assertEqual(b.locate(b.command(["-C", "sub", "test"])[0], WORKSPACES), ("web", self.root))
        self.assertEqual(
            b.locate(b.command(["--dir=sub", "run", "verify"])[0], WORKSPACES), ("web", self.root)
        )

    def test_script_directory_flag_is_not_a_workspace_selector(self):
        self.assertEqual(b.command(["run", "test", "-C", "elsewhere"]), (".", "test", ["-C", "elsewhere"]))
        self.assertEqual(b.command(["--dir", "sub", "exec", "tsc"]), ("sub", "tsc", []))

    def test_gated(self):
        for args in [
            "--filter @org/api test:unit --maxWorkers=5",
            "exec vitest run",
            "test:e2e",
            "agent:verify --base origin/main",
            "run build",
            "verify",
            "verify:quick",
            "typecheck",
            "exec playwright test",
            "run --silent test:api",
            "-C foo -F bar run test:integration",
        ]:
            self.assertTrue(b.is_heavy(*b.command(args.split())[1:]), args)
        for args in [
            "dev",
            "exec node -e build",
            "agent:env up",
            "agent:stacks list",
            "test --watch",
            "test:watch",
            "build:watch",
            "exec tsc -w",
            "test:ui",
            "test:unit --inspect",
            "exec playwright test --ui",
            "exec vitest --help",
            "exec vitest",
            "--version",
            "install",
        ]:
            self.assertFalse(b.is_heavy(*b.command(args.split())[1:]), args)

    def test_watch_does_not_hold_slot(self):
        with patch.object(sys.stdin, "isatty", return_value=True), patch.dict(os.environ, {"CI": ""}):
            self.assertFalse(b.is_heavy("test", []))
            self.assertTrue(b.is_heavy("test", ["--run"]))
            self.assertTrue(b.is_heavy("test:api", []))

    def test_environment(self):
        env = {}
        b.tune(WORKSPACES["api"], self.root, "test:unit", ["--maxWorkers=5"], env)
        self.assertEqual(
            env,
            {
                "API_WORKSPACE_CONCURRENCY": "1",
                "API_MAX_CONCURRENT_TSC": "1",
                "FALLOW_AUDIT_CACHE_MAX_AGE_DAYS": "2",
                "VITEST_MAX_WORKERS": "2",
            },
        )
        env = {}
        b.tune(WORKSPACES["web"], self.root, "verify", [], env)
        self.assertEqual(env, {"E2E_WORKERS": "1", "VITEST_MAX_WORKERS": "2"})
        env = {"E2E_WORKERS": "3"}
        b.tune(WORKSPACES["web"], self.root, "test", ["--max-workers", "1"], env)
        self.assertEqual(env, {"E2E_WORKERS": "3", "VITEST_MAX_WORKERS": "1"})

    def test_worker_flags_and_env(self):
        for rest in [["--maxWorkers=1"], ["--no-file-parallelism"], ["--fileParallelism=false"]]:
            env = {}
            b.tune({}, self.root, "test", rest, env)
            self.assertEqual(env["VITEST_MAX_WORKERS"], "1")
        env = {"VITEST_MAX_WORKERS": "4", "API_AGENT_SHARED_INFRA": "0"}
        b.tune(WORKSPACES["api"], self.root, "agent:env", ["up"], env)
        self.assertEqual(env["VITEST_MAX_WORKERS"], "4")
        self.assertEqual(env["API_AGENT_SHARED_INFRA"], "0")
        env = {}
        b.tune({}, self.root, "test", ["--max-workers=25%"], env)
        self.assertNotIn("VITEST_MAX_WORKERS", env)

    def test_infra(self):
        def setting():
            env = {}
            b.tune(WORKSPACES["api"], self.root, "agent:env", ["up"], env)
            return env.get("API_AGENT_SHARED_INFRA")

        self.assertEqual(setting(), "1")
        (self.root / ".runtime").mkdir()
        m = self.root / ".runtime/agent-env.json"
        for content in ["{}", '{"sharedInfra":false}', "bad"]:
            m.write_text(content)
            self.assertIsNone(setting())
        m.write_text('{"sharedInfra":true}')
        self.assertEqual(setting(), "1")
        m.unlink()
        (self.root / "scripts/agent-env.mjs").write_text("older version")
        self.assertIsNone(setting())

    def start(self, label):
        # Each child acquires a slot, then replaces itself. The PID, return
        # code, and lock must all survive the same exec used for real pnpm.
        code = """import sys,os
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import budget as b
b.STATE=Path('state')
b.NATIVE=Path('tmp')
b.acquire('test', 'mobile')
os.execv('/bin/sh',['sh','-c','echo $$ > '+sys.argv[2]+'; exec /bin/sleep 40'])
"""
        p = subprocess.Popen(
            [sys.executable, "-B", "-c", code, str(Path(b.__file__).parent), label],
            cwd=self.root,
            stderr=subprocess.DEVNULL,
        )
        self.children.append(p)
        return p

    def until(self, predicate):
        end = time.monotonic() + 10
        while not predicate() and time.monotonic() < end:
            time.sleep(0.04)
        self.assertTrue(predicate())

    def running(self, label):
        return (self.root / label).exists()

    def waiting(self, count):
        return len(list(self.state.glob("waiting-*"))) == count

    def test_fifo_and_interrupt(self):
        self.state.mkdir()
        (self.state / "waiting-0").touch()
        first = self.start("first")
        self.until(lambda: self.running("first"))
        second = self.start("second")
        self.until(lambda: self.running("second"))
        self.start("third")
        self.until(lambda: self.waiting(1))
        self.start("fourth")
        self.until(lambda: self.waiting(2))
        self.assertFalse(self.running("third") or self.running("fourth"))
        self.assertEqual(int((self.root / "first").read_text()), first.pid)
        first.kill()
        first.wait()
        self.until(lambda: self.running("third"))
        self.assertFalse(self.running("fourth"))
        second.terminate()
        second.wait()
        self.until(lambda: self.running("fourth"))
        self.assertTrue(self.waiting(0))

    def test_native_reservations_and_stale_waiter(self):
        for kind in ("slots", "sims", "logic"):
            f = self.native / f"mobile-{kind}/1/pid"
            f.parent.mkdir(parents=True)
            f.write_text(str(os.getpid()))
        self.assertEqual(sum(b.native_jobs("mobile").values()), 3)
        self.assertEqual(b.web_capacity(b.native_jobs("mobile")), 1)
        self.start("first")
        self.until(lambda: self.running("first"))
        cancelled = self.start("cancelled")
        self.until(lambda: self.waiting(1))
        cancelled.kill()
        cancelled.wait()
        second = self.start("second")
        self.until(lambda: any(str(second.pid) in p.name for p in self.state.glob("waiting-*")))
        self.until(lambda: self.waiting(1))
        (self.native / "mobile-slots/1/pid").unlink()
        time.sleep(0.75)
        self.assertFalse(self.running("second"))
        (self.native / "mobile-sims/1/pid").unlink()
        self.assertEqual(b.web_capacity(b.native_jobs("mobile")), 2)
        self.until(lambda: self.running("second"))


if __name__ == "__main__":
    unittest.main()
