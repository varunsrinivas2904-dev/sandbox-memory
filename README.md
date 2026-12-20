# Sandbox — your taste, as an API

User-owned memory/playbook for any agentic AI. Zero operated UI: hotkeys,
voice phrases, defaults, receipts. Everyone else stores what you said;
Sandbox stores what you **did** — six action layers: giving, doing, reacting,
correcting, living, delegating.

Local-first, real-use v0.2. Python 3.10+ stdlib only. No paid services, no secrets in code.

## Run (one step)

**Windows, no extracting, no git:** double-click `update-and-run.bat`
forever. It downloads the latest main from GitHub, extracts over itself
preserving your local `sandbox.db`, sets up your **real playbook** on
first run (demo rows migrated out), and shows The Calls from real data.

- `start-sandbox.bat` — real playbook + Calls, no update check.
- `start-hotkeys.bat` — installs free pynput once, then Ctrl+Shift+S
  freeze · W why · F forget that · R spoken rule, live anywhere.
- `demo.bat` — labelled DEMO, throwaway in-memory, real data untouched.

Everywhere else:

```bash
cd sandbox-memory && python3 demo.py
```

Human output by default; add `--json` to demo/CLI for machine output.

Server + CLI:

```bash
python3 -m sandbox.cli setup     # real profile + The Calls (idempotent)
python3 -m sandbox.cli reply yes # score today's Calls, hit-rate persists
python3 -m sandbox.cli mcp-config Codex   # scoped key + paste-ready MCP config
python3 -m sandbox.cli serve     # http://127.0.0.1:3077/health, local only
python3 -m sandbox.cli say "Sandbox, freeze money"
python3 -m sandbox.cli correct "no, not that: headline larger"
python3 -m sandbox.cli hotkeys   # Ctrl+Shift+S/W/F/R (pynput, free)
python3 -m unittest discover -s tests -v
```

## API (REST mirrors MCP tool names)

`POST /memory/search` · `/memory/add` · `/playbook/get` · `/preference/predict`
`/receipt/required` · `/scope/request` · `/freeze` · `/why` · `/forget`
`/calls/today` · `/voice` · `/consolidate` · `/audit/export`
MCP: stdio `python -m sandbox.mcp_stdio` (Codex/Claude — see MCP.md) or
`POST /mcp` JSON-RPC `initialize`, `tools/list`, `tools/call`.
Auth: `X-Sandbox-Key: sbx_...` (hashed at rest, shown once).

## Security model

- **Narrow by default:** new agent = 1 layer, read-only, 7 days. More scope =
  request → user yes/no → silence lapses. Revoke anytime.
- **Receipts contract:** every memory use returns `Used: ...` footer;
  receipt-less calls flagged, 3 violations = throttled.
- **Canary facts:** each agent sees a unique fake memory; if it appears
  outside, leak source is identified.
- **Anomaly stops:** sensitive-layer access / read spike blocked first, pinged second.
- **Freeze:** global or per layer (`freeze money`); agents get empty, not errors.
- **Rewind:** undo agent writes from last 24h. **Audit export:** everything, anytime.
- Localhost only, SQLite file you own. Delete the file = delete the playbook.

## Architecture

```
capture (voice/CLI/API/events) -> SQLite memories+events (6 layers)
  -> consolidation (dedupe, contradiction latest-wins, promote repeats, decay)
  -> preference.predict (taste scoring + reasons + hit-rate)
  -> scoped API/MCP (receipts, canary, anomaly, freeze)
  -> The Calls 07:30 (choose / person / decision, silence <70%)
```
Embeddings: lightweight TF cosine (stdlib). Swap in pgvector/real embeddings later.

## Limits (honest)

- Keyword-vector search, not semantic embeddings; no LLM extraction yet.
- No encryption at rest beyond OS/file perms; keys hashed, DB plaintext.
- Hotkeys need optional pynput + OS permission; voice is text parser (feed it
  Whisper/Wispr transcripts), no mic capture built in.
- Single user, single machine; no sync, no mobile/watch clients yet.
- Consolidation is rule-based; contradiction detection is token-overlap.

## Next

Real embeddings + LLM extraction, Tauri desktop agent (hotkeys/capture),
browser extension, connectors (Gmail/Calendar/Figma), morning voice note,
encryption at rest, multi-device sync with scoped keys.

## Ship / push (GitHub)

Repo: `varunsrinivas2904-dev/sandbox-memory` (create empty, no README, on GitHub).
Token: fine-grained PAT scoped to ONLY that repo, Contents read/write +
Metadata read-only. Connect it through Muse's secure credential flow
(never paste a token in chat), then:

```bash
python3 scripts/push_github.py "v0.1.0 initial ship"
```

Later additions: commit locally, re-run the same script with the new message.
It fast-forwards main via the Git Data API (no force after bootstrap).
See CONTRIBUTING.md for the iteration loop. Version: see VERSION / CHANGELOG.
License: MIT.
