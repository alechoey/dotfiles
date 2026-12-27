#!/usr/bin/python3 -I
"""Install or undo the optional local development limits."""

import argparse
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path
from shlex import quote

SOURCE = Path(__file__).resolve().parent
CAPS = {"sims": 2, "slots": 1, "logic": 1}
MARKER = b"# >>> Mac development limits >>>"


def validate(profile):
    if not isinstance(profile, dict) or set(profile) - {"native", "workspaces"}:
        raise ValueError("Expected workspaces and an optional native prefix")
    native = profile.get("native")
    if native is not None and (
        not isinstance(native, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", native)
    ):
        raise ValueError("Use a simple name for the native scheduler")
    workspaces = profile.get("workspaces")
    if not isinstance(workspaces, dict) or not workspaces:
        raise ValueError("Provide at least one workspace")
    for name, entry in workspaces.items():
        if not name or not isinstance(entry, dict) or set(entry) - {"defaults", "shared_infra"}:
            raise ValueError(f"Invalid workspace profile for {name!r}")
        defaults = entry.get("defaults", {})
        if not isinstance(defaults, dict):
            raise ValueError("Expected a map of environment defaults")
        for key, value in defaults.items():
            if not isinstance(value, str) or "\0" in value or not re.fullmatch("[A-Z_][A-Z0-9_]*", key):
                raise ValueError(f"Invalid environment default for {key!r}")
        flag = entry.get("shared_infra", "UNSET")
        if not isinstance(flag, str) or not re.fullmatch("[A-Z_][A-Z0-9_]*", flag):
            raise ValueError("Expected an environment variable name for shared_infra")


def read(path):
    """Only handle regular files owned by this user, including in shared /tmp."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError(f"Refusing to replace {path}")
    return path.read_bytes()


def write(path, data, mode=0o600):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.fchmod(f.fileno(), mode)
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Setup:
    def __init__(self, home, tmp):
        self.tmp = tmp
        self.config = home / ".config/mac-dev-budget"
        self.record = self.config / "installed.json"
        self.shell = home / ".zshenv"
        self.files = {
            "budget.py": self.config / "budget.py",
            "profile.json": self.config / "profile.json",
            "load.py": home / ".local/bin/mac-dev-load",
            "exec.bash": home / ".nodenv/nodenv.d/exec/mac-dev-budget.bash",
        }

    def limits(self, prefix):
        if not prefix:
            return {}
        return {self.tmp / f"{prefix}-{key}.n": f"{n}\n".encode() for key, n in CAPS.items()}

    def block(self, prefix):
        limits = self.limits(prefix)
        missing = " || ".join(f"! -e {quote(str(path))}" for path in limits)
        lines = [
            "",
            MARKER.decode(),
            f"if [[ {missing} ]]; then",
            "  (",
            "    umask 077",
            "    setopt NO_CLOBBER",
        ]
        for path, data in limits.items():
            p = quote(str(path))
            lines.append(f"    [[ -e {p} || -L {p} ]] || print -r -- {int(data)} > {p}")
        lines.extend(["  ) 2>/dev/null || true", "fi", "# <<< Mac development limits <<<", ""])
        return "\n".join(lines).encode()

    def install(self, profile):
        validate(profile)
        native = profile.get("native")
        data = {k: (SOURCE / k).read_bytes() for k in self.files if k != "profile.json"}
        data["profile.json"] = (json.dumps(profile, sort_keys=True, indent=2) + "\n").encode()
        hashes = {k: digest(v) for k, v in data.items()}
        current = read(self.record)
        shell = read(self.shell) if native else None
        if current is not None:
            if (
                json.loads(current)["files"] == hashes
                and all(read(path) == data[k] for k, path in self.files.items())
                and (not native or self.block(native) in (shell or b""))
            ):
                print("Already installed.")
                return
            raise ValueError("Existing installation differs. Run undo before reinstalling")
        for path in self.files.values():
            if read(path) is not None:
                raise ValueError(f"Existing file left untouched: {path}")
        if MARKER in (shell or b""):
            raise ValueError("Found an existing limits block in ~/.zshenv")
        limits = self.limits(native)
        previous = {}
        for path in limits:
            original = read(path)
            if original is not None and not re.fullmatch(rb"[0-9]+\n?", original):
                raise ValueError(f"Unexpected limit in {path}")
            previous[path.name] = (
                None if original is None else [original.decode(), stat.S_IMODE(path.stat().st_mode)]
            )

        # Save recovery data before the first change. A repeat install must
        # never make the newly applied limits the rollback values.
        record = {
            "files": hashes,
            "native": native,
            "previous": previous,
            "new_shell": shell is None,
            "block": self.block(native).decode() if native else None,
        }
        write(self.record, json.dumps(record).encode())
        try:
            for key, path in self.files.items():
                write(path, data[key], 0o700 if key.endswith(".py") else 0o600)
            for path, value in limits.items():
                write(path, value)
            if native:
                mode = stat.S_IMODE(self.shell.stat().st_mode) if shell is not None else 0o600
                write(self.shell, (shell or b"") + self.block(native), mode)
        except (OSError, KeyboardInterrupt):
            self.undo()
            raise
        print("Installed local development limits.")

    def undo(self):
        current = read(self.record)
        if current is None:
            print("No managed installation found.")
            return
        record = json.loads(current)
        native = record["native"]
        if native:
            shell = read(self.shell)
            block = record["block"].encode()
            if shell and block in shell:
                remaining = shell.replace(block, b"", 1)
                if record["new_shell"] and not remaining:
                    self.shell.unlink()
                else:
                    write(self.shell, remaining, stat.S_IMODE(self.shell.stat().st_mode))
            elif shell and MARKER in shell:
                raise ValueError("The limits block was edited. Review ~/.zshenv before undo")
        for path, value in self.limits(native).items():
            previous = record["previous"][path.name]
            actual = read(path)
            if actual is not None and actual != value:
                print("Kept edited limit", path)
            elif previous is None:
                path.unlink(missing_ok=True)
            else:
                write(path, previous[0].encode(), previous[1])
        for key, path in reversed(list(self.files.items())):
            actual = read(path)
            if actual is None:
                continue
            if digest(actual) == record["files"][key]:
                path.unlink()
            else:
                print("Kept edited file", path)
        self.record.unlink()
        print("Removed managed limits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("install").add_argument("profile", type=Path)
    actions.add_parser("undo")
    args = parser.parse_args()
    setup = Setup(Path.home(), Path("/tmp"))
    try:
        if args.action == "install":
            setup.install(json.loads(args.profile.read_text()))
        else:
            setup.undo()
    except (OSError, ValueError) as error:
        parser.error(str(error))
