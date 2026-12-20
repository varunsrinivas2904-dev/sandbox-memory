# Iteration workflow — no zip rewrites

Sandbox lives in git. Additions land as commits, never re-zipped packages.

## Loop
1. Branch: `git checkout -b feat/<name>` (small fixes may go straight to main).
2. Build the addition. Keep zero-operated-UI: hotkeys, voice, defaults, receipts.
3. Gate — both must pass before commit:
   - `python3 -m unittest discover -s tests -v`
   - `python3 demo.py`
4. Commit with plain message: `git commit -m "feat: ..."` / `fix:` / `docs:`.
5. Merge to main, bump VERSION + CHANGELOG for anything user-visible.
6. Tag releases: `git tag v0.x.y` (semver; patch=fix, minor=feature).
7. Push: `python3 scripts/push_github.py "commit message"` once the GitHub
   repo + scoped token are connected (see README "Ship / push").

## Rules
- No secrets, DBs, or demo artifacts in git (.gitignore covers them).
- New memory behaviour needs a test. Security behaviour needs a test.
- Honest limits go in README, not buried.
