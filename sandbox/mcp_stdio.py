"""MCP over stdio — how Codex / Claude Desktop / other MCP clients plug in.

Config command:  python -m sandbox.mcp_stdio
Env: SANDBOX_KEY=sbx_...  (scoped key from `python -m sandbox.cli agent <name>`)
     SANDBOX_DB=path      (defaults to sandbox.db next to the repo)
Generate ready-to-paste config: python -m sandbox.cli mcp-config Codex
"""
import json, os, sys
from .core import Sandbox
from .server import TOOLS, dispatch

DB = os.environ.get("SANDBOX_DB",
                    os.path.join(os.path.dirname(__file__), "..", "sandbox.db"))

def handle(sb, req, default_key=None):
    method, params = req.get("method"), req.get("params", {}) or {}
    if method == "initialize":
        result = {"protocolVersion": "2024-11-05",
                  "serverInfo": {"name": "sandbox", "version": "0.2.0"},
                  "capabilities": {"tools": {}}}
    elif method == "tools/list":
        result = {"tools": [{"name": n, "description": d,
                             "inputSchema": {"type": "object"}} for n, d in TOOLS]}
    elif method == "tools/call":
        args = dict(params.get("arguments", {}) or {})
        if default_key:
            args.setdefault("api_key", default_key)
        out = dispatch(params["name"], args, sb)
        result = {"content": [{"type": "text",
                               "text": json.dumps(out, ensure_ascii=False)}]}
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": req.get("id"),
                "error": {"code": -32601, "message": f"unknown method {method}"}}
    return {"jsonrpc": "2.0", "id": req.get("id"), "result": result}

def main():
    sb = Sandbox(DB)
    key = os.environ.get("SANDBOX_KEY")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle(sb, req, default_key=key)
        except Exception as e:
            resp = {"jsonrpc": "2.0", "id": None,
                    "error": {"code": -32000, "message": str(e)}}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
