# mac-dev-budget

Optional macOS concurrency budget and load monitor for running multiple local coding agents and workspaces without exhausting CPU or memory. Leaves project repositories and CI configurations untouched.

## What it does

- **Shared `pnpm` verification queue:** A `nodenv` `exec` hook routes heavy `pnpm` commands (`verify`, `test`, `typecheck`, `lint`, `build`, `vitest run`, `playwright test`, `tsc`, etc.) in configured workspaces through an `flock`-backed FIFO queue in `~/.local/state/mac-dev-budget`.
  - Allows up to **2** heavy `pnpm` jobs at once.
  - Drops admission to **1** when **2 or more** native scheduler slots are claimed, keeping at least one JS job moving during long iOS/Xcode runs.
  - No background daemon: locks are inherited across `exec` and released automatically when a process exits or is interrupted.
  - Interactive `pnpm test` on a TTY, watch modes, dev servers, `--help`/`--ui`/`--inspect`, and unconfigured workspaces bypass the queue.
- **Worker and environment defaults:** Applies per-workspace environment defaults from your local profile, sets `VITEST_MAX_WORKERS=2` (preserving explicitly serial invocations and caller-supplied values), and can default `shared_infra` on first `pnpm agent:env up` for compatible worktrees without changing existing isolated stacks.
- **Optional native scheduler caps:** When `native` is set in your profile, initializes `/tmp/<native>-{sims,slots,logic}.n` (`2`, `1`, `1`) and adds a managed block to `~/.zshenv` that recreates missing limit files without overwriting manual changes.
- **Read-only load checker:** Installs `mac-dev-load` to sample CPU busy/idle, disk space, memory pressure, swap traffic, active simulator/build/Node processes, and queue state using local macOS counters (`iostat`, `vm_stat`, `sysctl`, `ps`).

## Setup

Create a private profile outside Git (filenames matching `*.local.json` are ignored):

```sh
cp scripts/mac-dev-budget/example.json scripts/mac-dev-budget/profile.local.json
```

Edit `profile.local.json` with your workspace `package.json` names, per-workspace environment defaults, optional `shared_infra` env var name, and optional `native` scheduler prefix (omit `"native"` if you only want the `pnpm` queue).

Install:

```sh
./scripts/mac-dev-budget/setup.py install scripts/mac-dev-budget/profile.local.json
```

This installs:

- `~/.config/mac-dev-budget/budget.py`
- `~/.config/mac-dev-budget/profile.json`
- `~/.config/mac-dev-budget/installed.json` (rollback manifest)
- `~/.local/bin/mac-dev-load` (make sure `~/.local/bin` is on your `PATH`)
- `~/.nodenv/nodenv.d/exec/mac-dev-budget.bash`
- If `native` is configured: `/tmp/<native>-{sims,slots,logic}.n` and a managed block in `~/.zshenv`

## Usage and overrides

Check live load and queue activity (default 10 seconds, range 1–300):

```sh
mac-dev-load 15
```

Bypass the policy for a single command:

```sh
MAC_DEV_BUDGET=off pnpm verify
```

Override an individual worker setting for one invocation:

```sh
E2E_WORKERS=2 pnpm test:e2e
VITEST_MAX_WORKERS=4 pnpm test:unit
```

## Undo

Remove the installed hook, scripts, `~/.zshenv` block, and restore previous native limit files (leaving any manually edited files or limits intact):

```sh
./scripts/mac-dev-budget/setup.py undo
```

## Tests

```sh
cd scripts/mac-dev-budget
/usr/bin/python3 -B -m unittest -v
shellcheck -s bash exec.bash
```
