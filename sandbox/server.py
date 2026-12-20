"""REST + MCP (JSON-RPC over HTTP) server. Stdlib http.server, localhost only."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import Sandbox, SandboxError
from .voice import parse as voice_parse

DB = os.environ.get("SANDBOX_DB", os.path.join(os.path.dirname(__file__), "..", "sandbox.db"))
sb = Sandbox(DB)  # default instance for HTTP serve

TOOLS = [
    ("memory.search", "Search scoped memory. Receipt required."),
    ("memory.add", "Add event/memory (write scope)."),
    ("playbook.get", "Scoped playbook slice for this agent."),
    ("preference.predict", "Rank options by taste, with reasons + receipt."),
    ("receipt.required", "Receipt contract: no receipt footer = throttled."),
    ("scope.request", "Request more layers/days; silence = lapses."),
    ("freeze", "Freeze global or one layer."),
    ("why", "Explain a choice from memory provenance."),
    ("forget", "Delete matching memories."),
    ("calls.today", "The Calls morning queue + hit rate."),
    ("calls.reply", "Reply yes/no/later; scores hit-rate, persisted."),
    ("memory.correct", "Capture a correction (highest-value signal)."),
]

def dispatch(method, p, sb=sb):
    key = p.get("api_key") or p.get("key")
    if method == "memory.search":
        return sb.search(key, p.get("query", ""), p.get("layers"), receipt=p.get("receipt", True))
    if method == "memory.add":
        agent = sb.auth(key)
        if agent["mode"] != "write": raise SandboxError("read-only key: agents propose, never silently write")
        return sb.add_event(p["layer"], p.get("action", "add"), p["content"],
                            mtype=p.get("type", "episode"), source=f"agent:{agent['name']}", agent=agent["name"])
    if method == "playbook.get": return sb.playbook(key)
    if method == "preference.predict": return sb.predict(key, p["options"], receipt=p.get("receipt", True))
    if method == "receipt.required":
        return {"contract": "Every agent answer using Sandbox memory MUST attach one-line receipt footer: 'Used: ...'. "
                            "Calls with receipt=false are flagged; 3 violations = throttled."}
    if method == "scope.request":
        agent = sb.auth(key); return sb.scope_request(agent["name"], p["layers"], p.get("days", 30))
    if method == "freeze": return sb.freeze(p.get("layer"))
    if method == "why": return sb.why(p.get("query", ""))
    if method == "forget": return sb.forget(p.get("query", ""))
    if method == "calls.today": return sb.calls(p.get("candidates"))
    if method == "calls.reply": return sb.reply_calls(p.get("reply", ""))
    if method == "memory.correct": return sb.add_correction(p["content"])
    if method == "voice": return voice_parse(p.get("text", ""), sb)
    if method == "consolidate": return sb.consolidate()
    if method == "audit.export": return sb.export_audit()
    raise SandboxError(f"unknown method {method}")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/health":
            n = sb.db.execute("SELECT COUNT(*) FROM memories WHERE deleted=0 AND canary_for IS NULL").fetchone()[0]
            return self._send(200, {"ok": True, "service": "sandbox-memory", "version": "0.2.0",
                                    "db": sb.db_label, "memories": n, "bind": "127.0.0.1 only"})
        if self.path == "/tools": return self._send(200, {"tools": [{"name": n, "description": d} for n, d in TOOLS]})
        self._send(404, {"error": "not found"})
    def do_POST(self):
        try:
            p = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.headers.get("X-Sandbox-Key"): p.setdefault("api_key", self.headers["X-Sandbox-Key"])
            if self.path == "/mcp":  # MCP JSON-RPC: tools/list, tools/call
                m, params = p.get("method"), p.get("params", {})
                if m == "tools/list":
                    result = {"tools": [{"name": n, "description": d,
                                         "inputSchema": {"type": "object"}} for n, d in TOOLS]}
                elif m == "tools/call":
                    result = {"content": [{"type": "text", "text": json.dumps(
                        dispatch(params["name"], params.get("arguments", {})), ensure_ascii=False)}]}
                elif m == "initialize":
                    result = {"protocolVersion": "2024-11-05", "serverInfo": {"name": "sandbox", "version": "0.2.0"},
                              "capabilities": {"tools": {}}}
                else: raise SandboxError(f"unknown mcp method {m}")
                return self._send(200, {"jsonrpc": "2.0", "id": p.get("id"), "result": result})
            method = self.path.strip("/").replace("/", ".")  # /memory/search -> memory.search
            self._send(200, dispatch(method, p))
        except Exception as e:
            self._send(400, {"error": str(e), "type": type(e).__name__})

def main(port=3077):
    print(f"Sandbox memory API on http://127.0.0.1:{port}  (REST + POST /mcp)")
    print(f"Health: http://127.0.0.1:{port}/health   DB: {sb.db_label}")
    print("Local only (127.0.0.1). Ctrl+C stops.")
    try:
        ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
    except KeyboardInterrupt:
        print("Server stopped.")
if __name__ == "__main__": main(int(os.environ.get("PORT", 3077)))
