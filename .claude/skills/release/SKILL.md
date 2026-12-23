---
name: release
description: Publish a new version of the plugin and the command line as a GitHub release. Picks the version (Semantic Versioning), bumps it in pyproject.toml, manifest.json and _version.py, writes the CHANGELOG section, merges the release pull request once CI is green, pushes the vX.Y.Z tag, watches the release workflow build on Windows, and checks the published files, checksums and build provenance. Asks before anything public happens. Use when asked to "release", "publish a version", "cut vX.Y.Z", "tag a release", or when maintenance decides to publish a patch release.
metadata:
  internal: "true"
---

# release — publish vX.Y.Z

Read [AGENTS.md](../../../AGENTS.md) first; its rules apply here.

- A release is public and cannot be fully taken back. **Ask** where this file says **ask** (`AskUserQuestion`; as a
  subagent, stop there and return the question as "waiting for the user"). Decide everything else yourself.
- Never push to `main` directly; the version bump goes through a pull request merged only when every CI check is
  green. Never move or delete a pushed tag, never edit a published release's files: a broken release is fixed by the
  next patch version.
- `<V>` is the new version without the `v`, `<T>` the tag, `<P>` the previous tag (`git describe --tags --abbrev=0`).

## 1. Prepare

1. On `main`, clean and up to date (`git status` clean, else **ask**; `git fetch origin --tags`;
   `git pull --ff-only`; `uv sync --frozen`).
2. No half-done work (`gh pr list`; **ask** if unsure) and the last CI run on `main` is green.
3. What changed since `<P>`: `git log --oneline <P>..HEAD` and `CHANGELOG.md`'s `## [Unreleased]`. Nothing
   user-visible: say so and stop.
4. The first release (0.1.0) needs the live checks of `docs/testing-windows.md` done with the user first (**ask**
   whether they were); a release built only against the simulator says so in its notes.

## 2. Choose the version

| Change since `<P>` | Bump |
|---|---|
| Fixes, security fixes, dependency updates shipped in the binaries | patch |
| New actions, settings, commands on the allow-list (after a spec change), CLI options; behaviour users notice | minor |
| Breaking: removed or renamed action UUIDs or settings, CLI flags or JSON output | minor while `0.x` |

Never change an action UUID (`com.unotakashi.wallpaperengine.{pause,play,mute,unmute,favourite,current,browse,volume}`)
without calling it breaking. **Ask** "Release <T> (<patch/minor>: <summary>)?".

## 3. The release pull request (`release/<T>`)

1. Bump `<V>` in `pyproject.toml`, `com.unotakashi.wallpaperengine.sdPlugin/manifest.json` and
   `src/wallpaper_controls/_version.py`; `uv lock`.
2. `CHANGELOG.md`: move the entries into `## [<V>] - <YYYY-MM-DD>` below an empty `## [Unreleased]`, grouped as
   Added / Changed / Fixed / Security / Removed; update the compare links. The release notes are this section.
3. The README's status note and `docs/testing-windows.md` say what was verified for this release.
4. `uv run pytest -q`, ruff; commit `chore(release): <T>`, push, open the PR, wait for CI (the Windows build), merge.

## 4. Tag and push (ask)

**Ask** "Push the tag <T> and publish the release?". Then `git tag -a <T> -m "<T>" && git push origin <T>`. The
release workflow runs the tests, builds and smoke-tests on Windows, checks the tag, writes the licence texts and
checksums, attests provenance and publishes. Watch it (`gh run watch <id> --exit-status`).

## 5. Check the release

1. `gh release view <T>` lists exactly `com.unotakashi.wallpaperengine.sdPlugin.zip`,
   `wallpaper-controls-<V>-windows-x86_64.zip` and `SHA256SUMS.txt`.
2. Download into an empty directory: `sha256sum -c SHA256SUMS.txt`, `gh attestation verify <file> --repo
   <owner>/<repo>` for both archives.
3. The plugin zip: `manifest.json` says `<V>`, `WallpaperControls.exe` is there, no `logs/` or `*.env`, and
   `LICENSE`, `THIRD_PARTY_NOTICES.md`, `THIRD_PARTY_LICENSES.txt` are there.

## 6. Report

```markdown
## release <T>
- Version: <P> -> <T> (<patch/minor>), PR #<n>
- Release: <url> (<number> files, checksums OK, provenance verified)
- Live checks with the real Wallpaper Engine: <what was tried / SKIP>
```
