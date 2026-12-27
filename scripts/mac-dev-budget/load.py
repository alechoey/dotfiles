#!/usr/bin/python3 -IB
"""Read-only macOS spot check. Usage: mac-dev-load [seconds]"""

import argparse
import collections
import datetime
import fcntl
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".config/mac-dev-budget"))
import budget


def output(*cmd):
    return subprocess.check_output(cmd, text=True, env={**os.environ, "LC_ALL": "C"})


def memory():
    stats = output("/usr/bin/vm_stat")
    page_mib = int(re.search(r"page size of (\d+)", stats)[1]) / 2**20

    def mib(field):
        return int(re.search(r"^" + field + r":\s+(\d+)", stats, re.M)[1]) * page_mib

    pressure = output("/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level").strip()
    return (
        mib("Swapins"),
        mib("Swapouts"),
        mib("Pages occupied by compressor"),
        {"1": "normal", "2": "warning", "4": "critical"}.get(pressure, pressure),
    )


def in_use(path):
    """A remaining filename alone does not mean a job is still running."""
    try:
        with path.open() as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
    except FileNotFoundError:
        pass
    return False


def show_work():
    counts = collections.Counter()
    running, sims, parents = set(), set(), {}
    for line in output("/bin/ps", "-A", "-o", "pid=,ppid=,state=,ucomm=").splitlines():
        fields = line.split(None, 3)
        if len(fields) != 4:
            continue
        pid, parent, state, name = fields
        parents[pid] = parent
        counts[name.strip()] += 1
        if state.startswith("R"):
            running.add(pid)
        if name.strip() == "launchd_sim":
            sims.add(pid)
    # Count a simulator process only once, even for nested app extensions.
    while True:
        children = {pid for pid, parent in parents.items() if parent in sims} - sims
        if not children:
            break
        sims.update(children)
    print(
        f"{len(running)} processes running or ready at sample end, {len(running & sims)} in iOS simulators"
    )
    print(
        "  ".join(
            f"{counts[n]} {n}"
            for n in ("launchd_sim", "xcodebuild", "swift-frontend", "xctest", "tsc", "node")
        )
    )
    profile = json.loads((budget.CONFIG / "profile.json").read_text())
    prefix = profile.get("native")
    reservations = budget.native_jobs(prefix)
    for key, held in reservations.items():
        path = budget.NATIVE / f"{prefix}-{key}.n"
        try:
            limit = "scheduler default"
            if path.is_file() and not path.is_symlink():
                with path.open() as f:
                    value = f.read(16).strip()
                limit = value if value.isdecimal() else "unknown"
        except (OSError, ValueError):
            limit = "unknown"
        print(f"{prefix} {key}   claimed {held}   limit {limit}")
    active = sum(in_use(f) for f in budget.STATE.glob("slot-*"))
    queued = sum(in_use(f) for f in budget.STATE.glob("waiting-*"))
    print(
        f"pnpm   {active} active   {queued} waiting   current admission limit {budget.web_capacity(reservations)}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seconds", nargs="?", default=10, type=int)
    seconds = parser.parse_args().seconds
    if not 1 <= seconds <= 300:
        parser.error("sample for 1 to 300 seconds")
    print(f"Sampling for {seconds} seconds…", flush=True)
    t = time.monotonic()
    before = memory()
    data = output("/usr/sbin/iostat", "-w", "1", "-c", str(seconds + 1), "disk0")
    # iostat prints an average since boot first. Keep only interval reports.
    rows = [s.split() for s in data.splitlines() if re.match(r"^\s*\d", s)][1:]
    after = memory()
    elapsed = time.monotonic() - t
    idle = statistics.mean(float(row[5]) for row in rows)
    free = shutil.disk_usage("/System/Volumes/Data").free / 2**30
    print(datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"))
    print(f"CPU busy {100 - idle:.1f}%   idle {idle:.1f}%   disk free {free:.1f} GiB")
    print(f"Memory pressure {before[3]} → {after[3]}   compressor {after[2] / 1024:.1f} GiB")
    print(
        f"Swap over {elapsed:.1f}s   in {after[0] - before[0]:,.1f} MiB   out {after[1] - before[1]:,.1f} MiB"
    )
    show_work()


if __name__ == "__main__":
    main()
