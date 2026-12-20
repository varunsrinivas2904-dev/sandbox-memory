# Changelog

## v0.1.1 — 2026-12-20
- Human terminal output everywhere (demo + CLI): plain words, percentages,
  Choose/Person/Decide lines. `--json` keeps machine output.
- Prediction reasons by direction: winner = supporting memories,
  losers = opposing/avoid memories only, labelled For/Against.
- Empty hit rate reads "no calls scored yet", not null/0-of-0.
- Unicode fix: real em dashes on Windows (UTF-8 stdout, ensure_ascii=False).
- Windows double-click launchers: `update-and-run.bat` downloads latest main
  from GitHub via PowerShell, extracts over itself preserving `sandbox.db`,
  runs demo + The Calls — no manual extracting, no git. `start-sandbox.bat`
  runs without updating.
- 13 unit tests passing.

## v0.1.0 — 2026-12-20
- Initial ship: 6-layer memory store, scoped expiring keys, receipts contract,
  canary facts, anomaly stops, freeze/rewind, consolidation,
  preference.predict + hit-rate, The Calls, REST + MCP, CLI, voice parser.
- 10 unit tests passing. Local-first, Python stdlib only.
