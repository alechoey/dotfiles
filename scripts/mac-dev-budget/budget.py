#!/usr/bin/python3 -I
"""Bound new local pnpm verification jobs without changing the projects or their CI."""

import fcntl
import json
import os
import sys
import time
from pathlib import Path

CONFIG = Path.home() / ".config/mac-dev-budget"
STATE = Path.home() / ".local/state/mac-dev-budget"
NATIVE = Path("/tmp")
# Two pnpm jobs can coexist. Keep one moving during long iOS test runs.
WEB_LIMIT = 2
HEAVY = {
    "verify",
    "verify:quick",
    "verify:prod",
    "agent:verify",
    "typecheck",
    "lint",
    "architecture:check",
    "test",
    "build",
    "build:ci",
    "fallow:gate",
    "fallow:audit",
    "storybook:build",
    "storybook:test",
    "ios:test",
    "ios:shots",
    "shots",
}
SKIP = {
    "--help",
    "-h",
    "--version",
    "--watch",
    "-w",
    "--ui",
    "--list",
    "--debug",
    "--inspect",
    "--inspect-brk",
    "--interactive",
}


def locate(directory, workspaces):
    """Only match the nearest workspace, including from a nested package."""
    here = Path(directory).resolve()
    for root in (here, *here.parents):
        if (root / "pnpm-workspace.yaml").is_file():
            try:
                name = json.loads((root / "package.json").read_text()).get("name")
            except (OSError, ValueError, AttributeError):
                return None, None
            return (name, root) if isinstance(name, str) and name in workspaces else (None, None)
    return None, None


def command(args):
    """Parse pnpm options up to the command, leaving script arguments alone."""
    directory = "."
    tokens = iter(args)
    for token in tokens:
        if token in ("-C", "--dir"):
            directory = next(tokens, ".")
        elif token.startswith("--dir="):
            directory = token.partition("=")[2]
        elif token in (
            "--filter",
            "-F",
            "--filter-prod",
            "--workspace-concurrency",
            "--reporter",
            "--loglevel",
        ):
            next(tokens, None)
        elif token.startswith("-") or token in ("run", "exec", "recursive"):
            continue
        else:
            return directory, token, list(tokens)
    return directory, "", []


def is_heavy(cmd, rest):
    if set(cmd.split(":")) & {"watch", "dev", "ui", "serve"}:
        return False
    if SKIP.intersection(rest) or any(x.startswith(("--watch=", "--ui=", "--inspect=")) for x in rest):
        return False
    # A bare interactive `pnpm test` opens Vitest's persistent watch mode in
    # the frontend. It must not hold a cross-project slot for the whole day.
    if cmd == "test" and sys.stdin.isatty() and "--run" not in rest and not os.environ.get("CI"):
        return False
    if cmd in ("vitest", "playwright", "storybook"):
        return bool(rest) and rest[0] in ("run", "test", "build")
    if cmd == "tsc":
        return True
    return cmd in HEAVY or cmd.startswith(("test:", "typecheck:", "build:"))


def shared_default(root, flag):
    """Stay in the existing mode. Enabling sharing on an isolated stack stops its applications."""
    try:
        runtime = root / ".runtime/agent-env.json"
        if runtime.exists() or runtime.is_symlink():
            return json.loads(runtime.read_text()).get("sharedInfra") is True
        return flag in (root / "scripts/agent-env.mjs").read_text()
    except (OSError, ValueError, AttributeError):
        return False


def tune(profile, root, cmd, rest, env):
    for key, value in profile.get("defaults", {}).items():
        env.setdefault(key, value)
    flag = profile.get("shared_infra")
    if flag and cmd == "agent:env" and rest[:1] == ["up"] and shared_default(root, flag):
        env.setdefault(flag, "1")
    # Vitest's environment variable has priority over CLI flags. Keep a
    # deliberately serial invocation serial, including integration tests.
    workers = "2"
    for i, token in enumerate(rest):
        if token in ("--no-file-parallelism", "--fileParallelism=false", "--file-parallelism=false"):
            workers = "1"
        if token.split("=")[0] in ("--maxWorkers", "--max-workers"):
            value = token.split("=", 1)[1] if "=" in token else (rest[i + 1] if i + 1 < len(rest) else "")
            if value == "1":
                workers = "1"
            elif not value.isdecimal():
                return
    env.setdefault("VITEST_MAX_WORKERS", workers)


def native_jobs(prefix):
    """Count claimed slots, including jobs started before the caps changed."""
    counts = {}
    if not prefix:
        return counts
    for kind in ("sims", "slots", "logic"):
        counts[kind] = 0
        for f in (NATIVE / f"{prefix}-{kind}").glob("[0-9]*/pid"):
            try:
                if not f.parent.name.isdecimal() or f.is_symlink() or not f.is_file():
                    continue
                pid = int(f.read_text().strip())
                if pid > 0:
                    os.kill(pid, 0)
                    counts[kind] += 1
            except (OSError, ValueError, OverflowError):
                pass
    return counts


def web_capacity(counts):
    return 1 if sum(counts.values()) >= 2 else WEB_LIMIT


def try_lock(fd):
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def first_waiter():
    """Remove abandoned tickets up to the first live waiter under the queue lock."""
    for ticket in sorted(STATE.glob("waiting-*")):
        try:
            with ticket.open("r") as f:
                if try_lock(f):
                    ticket.unlink(missing_ok=True)
                else:
                    return ticket
        except FileNotFoundError:
            pass  # A waiting job was interrupted.
    return None


def acquire(name, native):
    # A ticket's lock is held only by its waiting process. The admission lock
    # is held for milliseconds, never across a job or an external command.
    STATE.mkdir(parents=True, mode=0o700, exist_ok=True)
    ticket = STATE / f"waiting-{time.time_ns():020d}-{os.getpid()}"
    with (STATE / "queue.lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        with ticket.open("x") as hold:
            fcntl.flock(hold, fcntl.LOCK_EX)
            notified = False
            try:
                while True:
                    fcntl.flock(guard, fcntl.LOCK_EX)
                    if first_waiter() == ticket:
                        limit = web_capacity(native_jobs(native))
                        free = []
                        for i in range(WEB_LIMIT):
                            fd = os.open(STATE / f"slot-{i}", os.O_RDWR | os.O_CREAT, 0o600)
                            if try_lock(fd):
                                free.append(fd)
                            else:
                                os.close(fd)
                        running = WEB_LIMIT - len(free)
                        if running < limit:
                            lease = free.pop(0)
                            for fd in free:
                                os.close(fd)
                            os.ftruncate(lease, 0)
                            os.write(lease, f"{os.getpid()} {name}\n".encode())
                            # exec preserves this one flock until pnpm exits, even on a crash.
                            os.set_inheritable(lease, True)
                            return lease
                        for fd in free:
                            os.close(fd)
                    fcntl.flock(guard, fcntl.LOCK_UN)
                    if not notified:
                        print("Waiting for a shared development slot…", file=sys.stderr, flush=True)
                        notified = True
                    time.sleep(0.6)
            finally:
                ticket.unlink(missing_ok=True)


def main():
    target, *args = sys.argv[1:]
    try:
        policy = json.loads((CONFIG / "profile.json").read_text())
    except (OSError, ValueError):
        # A shell can have already selected the hook when setup is undone.
        os.execv(target, [target, *args])
    workspaces = policy["workspaces"]
    directory, cmd, rest = command(args)
    name, root = locate(directory, workspaces)
    if name and os.environ.get("MAC_DEV_BUDGET") != "off":
        tune(workspaces[name], root, cmd, rest, os.environ)
        if is_heavy(cmd, rest) and not os.environ.get("MAC_DEV_BUDGET_HELD"):
            acquire(name, policy.get("native"))
            os.environ["MAC_DEV_BUDGET_HELD"] = "1"
    os.execv(target, [target, *args])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
