---
name: maintenance
description: Periodic maintenance of this repository. Fixes known vulnerabilities first, then updates the Dev Container, the GitHub Actions (pinned to commit SHAs), Python and the uv dependencies (Pillow, psutil, comtypes, websocket-client, PyInstaller) and GitHub Spec Kit, fixes the code when an update breaks it, checks the upstream sources (Wallpaper Engine's command-line documentation, the file formats, the MiraboxSpace SDK, Core Audio) for changes, and merges small pull requests once CI is green. Asks whether to publish a patch release afterwards. Use when asked for "maintenance", "update the dependencies", "security patches", "upgrade", or when called by bulk-maintenance.
metadata:
  internal: "true"
---

# maintenance — security fixes, dependency and toolchain updates

Read [AGENTS.md](../../../AGENTS.md) first; its rules (Wallpaper Engine protected, English, tests, images, versions)
apply here.

- Working directory `<W>` is `.maintenance/` at the repository root (git-ignored): notes, logs, worktrees.
- `<D>` is today's date (`date +%F`), used in branch names.
- **Ask** only where this file says **ask** (`AskUserQuestion`; when running as a bulk-maintenance subagent, stop
  there and return the question as "waiting for the user"). Decide everything else yourself and explain the
  decision in the pull request.
- Small pull requests, one per section below (§2–§5), Conventional Commits, never push to `main` directly. Always
  branch from a fresh `origin/main` (`git fetch origin` first).
- **Merging**: once every CI check is green, merge with `gh pr merge --merge`. Never merge red or undecided PRs.
- Use the latest releases, but only versions published at least a day ago (`exclude-newer = "1 day"` in
  `pyproject.toml`, Dependabot `cooldown`).
- **The real Wallpaper Engine**: a container or CI has none; the simulator (`WALLPAPER_CONTROLS_SIMULATOR=1`) covers
  everything else. Never send a `-control` command, never start Wallpaper Engine, never read its `config.json` or
  Steam's files, never enumerate or change the real audio sessions, unless the user is at the machine and agrees
  (§7). Never read, print or copy any `.env` file.

## 1. Prepare

1. `git status` must be clean on `main`; `git pull --ff-only`. If not clean, **ask** (do not touch it).
2. `mkdir -p .maintenance`.
3. Record the current state in `<W>/before.md`: `uv --version`, `uv run python --version`, `.python-version`,
   `uv tree --outdated --depth 1`, `specify version` (and `.specify/init-options.json`'s `speckit_version`), the
   feature versions in `.devcontainer/devcontainer-lock.json`, every `uses:` line in `.github/workflows/*.yml`, the
   SDK commit named in `THIRD_PARTY_NOTICES.md`, and the date of the last upstream review (§5) from the previous
   `before.md`.
4. Open pull requests: `gh pr list --state open`. Dependabot PRs are handled in the matching section (merge as is
   when CI is green; if your PR supersedes one, comment "included in #<yours>" and close it). Do not touch PRs
   opened by people.

## 2. Security first (`fix/security-<D>`)

1. Known vulnerabilities in the locked dependencies:
   ```bash
   uv export --frozen --no-hashes --no-emit-project --all-groups --format requirements-txt > .maintenance/req.txt
   uvx pip-audit -r .maintenance/req.txt
   ```
   comtypes is Windows-only: the export lists it with its marker; audit it too.
2. GitHub's view: `gh api repos/{owner}/{repo}/dependabot/alerts --jq '.[] | select(.state=="open") | [.security_advisory.severity, .dependency.package.name, .security_advisory.summary] | @tsv'`
   (if the API refuses, note it in the report).
3. Upgrade every package with a fix (`uv lock --upgrade-package <name>`), raise the lower bound in
   `pyproject.toml`, run §4's checks, and merge this PR before anything else. A vulnerability without a fix: write
   it down for the report with what it affects (shipped in the binaries, or only development tools).

## 3. Dev Container and CI (`ci/maintenance-<D>`)

1. **Dev Container features**: update `.devcontainer/devcontainer-lock.json` (the Dependabot devcontainers PR, or
   `devcontainer upgrade --workspace-folder .`). A new feature major: read its release notes and update
   `devcontainer.json`. A newer Ubuntu LTS tag of `mcr.microsoft.com/devcontainers/base` is a candidate too.
2. **GitHub Actions** are pinned to commit SHAs with the version in a comment (`tests/test_workflows.py` checks
   both, and that one action has one pin everywhere). For each `uses:`, find the latest release
   (`gh api repos/<owner>/<action>/releases/latest --jq .tag_name`), resolve its commit
   (`gh api repos/<o>/<a>/git/ref/tags/<tag>`, then `git/tags/<sha>` if the object is an annotated tag), and update
   the SHA and the comment everywhere. Read the release notes for renamed inputs. Run
   `uvx --from actionlint-py actionlint .github/workflows/*.yml` and `uvx zizmor --offline .github/workflows`.
3. **Merging**: lockfile-only changes, feature minor/patch updates and Actions updates: merge when CI is green. A
   base image or feature major goes in its own PR, merged only when `devcontainer build --workspace-folder <that
   branch's checkout>` passes on the host.

## 4. Python dependencies and Spec Kit (`chore/deps-python-<D>`)

1. `uv lock --upgrade`, then `uv sync --frozen`; raise the lower bounds in `pyproject.toml` to the new versions.
2. Majors deserve care:
   - **Pillow**: drawing, the built-in font or decoding (GIF/WebP first frames, the decompression-bomb limit) may
     change. Run `scripts/screenshots.py`; if `docs/images` changes, look at the pictures and commit the new ones.
   - **psutil**: `process_iter(["name"])` and `process_iter.cache_clear()` (a reused pid; `tests/adapters/wallpaper_engine/test_processes.py`
     checks it exists), `Process.username()`, `exe()`, `create_time()`, `is_running()`; the cost of `create_time` for
     processes the user may not open on Windows (psutil issue #2366).
   - **comtypes**: `COMMETHOD`, `CoInitializeEx`, `CoCreateInstance`; the interfaces in `adapters/audio/windows_api.py`
     load in the frozen binary (`wallpaper-controls doctor` in `scripts/cli_smoke.py` on CI's Windows runner).
   - **PyInstaller** (and pyinstaller-hooks-contrib): hidden imports (`LAZY_MODULES` in both specs), the comtypes
     hook, windowed builds.
   - **websocket-client**: the Stream Dock runtime and the end-to-end tests. **websockets** (dev only) is the fake
     Stream Dock there.
3. **Python patch version**: `.python-version` pins the exact 3.12.x; move it to the newest 3.12.x uv offers
   (`uv python list 3.12`) and refresh `tests/data/python-files-*.txt` from a CI build (the Windows list matters:
   only Windows is built). **Python itself**: a newer minor once Pillow, psutil, comtypes and PyInstaller support
   it, in one PR (`.python-version`, `requires-python`, ruff's `target-version`, `tests/test_versions.py`, the docs,
   the constitution's stack line through `speckit-constitution`).
4. **Spec Kit**: if a newer specify-cli is out, try it in a temporary copy of the repository first
   (`specify init --here --force --non-interactive --integration claude --script sh --ignore-agent-tools`), review
   the changed templates and command skills, and **ask** before upgrading the project's Spec Kit files.
5. Checks (fix until they all pass; fixing broken code belongs in this PR):
   ```bash
   uv run ruff check . && uv run ruff format --check .
   uv run pytest --cov
   uv run python scripts/screenshots.py && git status --short docs/images
   uv run python scripts/exe_smoke.py --source
   uv run python cli.py --simulator status
   ```
   The Windows build is checked by CI (`build.yml`); wait for it to be green.

## 5. Upstream sources (report, do not adopt blindly)

1. **Wallpaper Engine's command line** ([help page](https://help.wallpaperengine.io/en/functionality/cli.html)):
   new or changed `-control` commands and parameters. Nothing new goes on the allow-list without a spec change and a
   try with the user present.
2. **File formats** (`config.json`'s `selectedwallpapers`, `project.json`): the
   [Raycast extension](https://github.com/raycast/extensions/tree/main/extensions/wallpaperengine) and
   [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) commits that touch parsing; adapt the
   fixtures and `domain/current.py` / `domain/wallpapers.py` in a PR.
3. **MiraboxSpace/StreamDock-Plugin-SDK**: commits to `SDPythonSDK/` since the commit in `THIRD_PARTY_NOTICES.md`.
4. **Core Audio sessions** (Microsoft documentation): changes to `IAudioSessionManager2`, `ISimpleAudioVolume`.

## 6. Final checks

1. On `main` with everything merged: `git pull --ff-only && uv sync --frozen`, then §4's checks.
2. Independent review: give the merged diffs to a `general-purpose` subagent without your conclusions; fix what is
   real in a new PR.
3. Run §2's `pip-audit` again; anything high/critical left goes in the report.

## 7. Read-only check on the real PC (ask)

Only if a user is at the machine: **ask** "Run a read-only check on your PC (`wallpaper-controls doctor` and
`status`)?". From WSL, use the Windows `uv.exe` in a Windows clone (docs/development.md). Nothing else is run.

## 8. Release (ask)

If the merged changes reach users (a security fix or an update of something shipped in the binaries: Pillow,
psutil, comtypes, websocket-client, PyInstaller), **ask** "Publish v<next patch> with these updates?". If yes,
follow [the release skill](../release/SKILL.md) (`/release`) with the patch version already chosen.

## 9. Report

```markdown
## maintenance <D>
- Security: fixed <packages / none>; left <package, severity, why / none>
- Merged PRs: #<n> <title> …
- Left open: #<n> <title> — <reason>
- Versions: Python <a> → <b> · uv · Pillow · psutil · comtypes · PyInstaller · websocket-client · Spec Kit · Actions
- Upstream: Wallpaper Engine CLI <changes / none> · file formats <changes / none> · StreamDock SDK <new commits / none>
- Behaviour changes: <pictures, build output / none>
- Release: <v<x.y.z> published / not released (why)>
- Gates: ruff · pytest --cov · images · CI Windows build · devcontainer build (majors only) · read-only check (or SKIP)
- Follow-ups for the user: <…>
```

## 10. Clean up

Remove worktrees under `.maintenance/wt/`, delete merged local branches, keep `.maintenance/` (git-ignored).
