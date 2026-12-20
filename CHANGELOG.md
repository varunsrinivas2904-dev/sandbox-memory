# Changelog

## v0.2.0 — 2026-12-20
- Real build: first-run setup seeds Varun's actual playbook (23 memories,
  public-safe) into sandbox.db, migrates demo rows out, idempotent.
  DEMO vs REAL playbook labelled everywhere; demo is throwaway in-memory.
- Fixed winner reasons: avoid-memories now support an option that respects
  the avoidance ("For: avoids Inter"), oppose one that contains it.
- Live Windows hotkeys: start-hotkeys.bat installs free pynput once;
  Ctrl+Shift+S freeze toggle, W why, F forget that, R spoken rule.
- MCP plug-in: stdio server (sandbox.mcp_stdio) for Codex/Claude/generic,
  `mcp-config <agent>` prints scoped key + paste-ready config, MCP.md guide.
  Receipt enforcement now covers preference.predict too.
- Capture: correct command, voice corrections, Calls reply yes/no/later
  scoring hit-rate persisted across restarts.
- Server health reports version/db/memory count; binds 127.0.0.1 only.
- Launchers: update-and-run + start-sandbox now set up/show the REAL
  playbook (no demo); demo.bat for the labelled demo.
- 19 unit tests passing.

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
