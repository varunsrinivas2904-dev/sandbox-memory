# Plug an agent into Sandbox (MCP)

One command generates a scoped key + ready-to-paste config:

```
python -m sandbox.cli mcp-config Codex
```

That prints a key (shown once, hashed at rest, read-only, 30 days,
layers: giving/doing/correcting/reacting — never living/delegating
unless you grant them) plus both snippets below with your real paths.

## Codex

Paste into `~/.codex/config.toml`, restart Codex:

```toml
[mcp_servers.sandbox]
command = "python"
args = ["-m", "sandbox.mcp_stdio"]
cwd = "C:\\path\\to\\sandbox-memory"
env = { SANDBOX_KEY = "sbx_..." }
```

## Claude Desktop / generic MCP clients

Paste into the client's `mcpServers` config, restart the client:

```json
{
  "mcpServers": {
    "sandbox": {
      "command": "python",
      "args": ["-m", "sandbox.mcp_stdio"],
      "cwd": "C:\\path\\to\\sandbox-memory",
      "env": { "SANDBOX_KEY": "sbx_..." }
    }
  }
}
```

## HTTP instead (any agent that can POST)

```
python -m sandbox.cli serve        # http://127.0.0.1:3077, local only
```
Health: `GET /health` · MCP: `POST /mcp` · REST: `POST /playbook/get` etc.
Auth header: `X-Sandbox-Key: sbx_...`

## Tools the agent gets

`playbook.get` · `memory.search` · `preference.predict` · `why` ·
`forget` · `calls.today` · `calls.reply` · `memory.correct` ·
`scope.request` · `receipt.required` · `freeze`

## The receipt contract (enforced, not requested)

Tell the agent: *"Use sandbox playbook.get first. Attach the `Used:`
receipt footer to every answer that used my memory."*
Calls made with `receipt=false` are flagged; 3 violations and the
agent is throttled. Keys expire; more scope needs your yes
(`scope.request` — silence = lapses). Freeze anytime:
Ctrl+Shift+S, or `python -m sandbox.cli say "Sandbox, freeze"`.

## Narrower key

```
python -m sandbox.cli agent NewAgent giving 7
```
One layer, read-only, 7 days — the default for any new agent.
