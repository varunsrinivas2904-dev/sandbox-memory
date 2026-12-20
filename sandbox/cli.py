"""CLI + hotkeys. Zero operated UI: commands, phrases, hotkeys.
Human output by default; add --json for machine output.

Real use (Windows): double-click start-sandbox.bat (setup + Calls),
start-hotkeys.bat (Ctrl+Shift+S/W/F/R), update-and-run.bat (latest).
Commands: setup calls reply agent mcp-config serve hotkeys
          say rule correct why forget freeze unfreeze consolidate
          rewind export seed(demo only)
"""
import json, os, sys
from .core import Sandbox
from .voice import parse as voice_parse
from .seed import seed
from .profile import setup_real
from . import format as fmt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB = os.environ.get("SANDBOX_DB", os.path.join(ROOT, "sandbox.db"))
REAL_CANDIDATES = ["minimal dark blue Archivo clean UI, generous spacing",
                   "corporate Inter gradient dashboard, cramped spacing"]

def mcp_config_text(agent):
    key = agent["api_key"]
    return f"""Scoped key for {agent['agent']}: {', '.join(agent['layers'])} · read-only · expires in {agent['expires_in_days']} days
{key}
(Save it now — shown once, hashed at rest. Revoke anytime.)

--- Codex: paste into ~/.codex/config.toml ---
[mcp_servers.sandbox]
command = "python"
args = ["-m", "sandbox.mcp_stdio"]
cwd = "{ROOT}"
env = {{ SANDBOX_KEY = "{key}" }}

--- Claude Desktop / generic MCP: paste into mcpServers config ---
{{
  "mcpServers": {{
    "sandbox": {{
      "command": "python",
      "args": ["-m", "sandbox.mcp_stdio"],
      "cwd": "{ROOT}",
      "env": {{ "SANDBOX_KEY": "{key}" }}
    }}
  }}
}}

Then ask the agent: "Use sandbox playbook.get, then preference.predict.
Attach the Used: receipt footer to your answer."
Full guide: MCP.md"""

def main(argv=None):
    fmt.ensure_utf8()
    argv = list(argv if argv is not None else sys.argv[1:])
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    sb = Sandbox(DB)
    cmd = argv[0] if argv else "help"
    arg = " ".join(argv[1:])

    def out(result, human):
        print(json.dumps(result, indent=1, ensure_ascii=False) if as_json else human)

    if cmd == "setup":
        r = setup_real(sb)
        c = sb.calls(REAL_CANDIDATES)
        human = (f"{sb.db_label}\n"
                 + ("Real profile already set up — nothing duplicated.\n" if r["already"]
                    else f"Real profile seeded: {r['seeded']} memories.\n")
                 + (f"Removed {r['removed_demo']} demo memories from your real playbook.\n"
                    if r["removed_demo"] else "")
                 + "\n" + fmt.format_calls(c)
                 + "\nReply: python -m sandbox.cli reply yes|no|later")
        out({**r, "calls": c}, human)
    elif cmd == "seed":
        n = seed(sb); out({"seeded": n, "db": sb.db_label},
                          f"Seeded {n} DEMO memories into {sb.db_label}. "
                          "Real profile: python -m sandbox.cli setup")
    elif cmd == "agent":  # sandbox agent <name> [layer,...] [days]
        layers = argv[2].split(",") if len(argv) > 2 else ["giving"]
        a = sb.create_agent(argv[1], layers, int(argv[3]) if len(argv) > 3 else 7)
        out(a, fmt.format_agent(a))
    elif cmd == "mcp-config":
        name = argv[1] if len(argv) > 1 else "Codex"
        a = sb.create_agent(name, ["giving", "doing", "correcting", "reacting"], 30)
        out(a, mcp_config_text(a))
    elif cmd == "freeze":
        f = sb.freeze(arg or None); out(f, fmt.format_freeze(f))
    elif cmd == "unfreeze":
        f = sb.unfreeze(arg or None); out(f, fmt.format_freeze(f, frozen=False))
    elif cmd == "why":
        w = sb.why(arg); out(w, fmt.format_why(w))
    elif cmd == "forget":
        r = sb.forget(arg or "that"); out(r, fmt.format_forget(r))
    elif cmd == "correct":
        r = sb.add_correction(arg); out(r, f"Correction noted: {arg}")
    elif cmd == "reply":
        r = sb.reply_calls(arg); out(r, fmt.format_reply(r))
    elif cmd in ("rule", "say"):
        r = voice_parse(arg, sb); out(r, fmt.format_voice(r))
    elif cmd == "calls":
        cands = arg.split("|") if arg else REAL_CANDIDATES
        c = sb.calls(cands); out(c, fmt.format_calls(c))
    elif cmd == "consolidate":
        r = sb.consolidate(); out(r, fmt.format_consolidate(r))
    elif cmd == "rewind":
        r = sb.rewind(); out(r, f"Rewound {r['rewound']} agent writes from the last {r['window_hours']} hours.")
    elif cmd == "export":
        r = sb.export_audit(); out(r, fmt.format_export(r))
    elif cmd == "serve":
        from .server import main as serve
        serve(int(argv[1]) if len(argv) > 1 else 3077)
    elif cmd == "hotkeys":
        from . import hotkeys
        if len(argv) > 1 and argv[1] == "--simulate":
            hotkeys.simulate(sb, argv[2] if len(argv) > 2 else "s")
        elif len(argv) > 1 and argv[1] == "--check":
            try:
                import pynput  # noqa: F401
                print("pynput installed — hotkeys ready: Ctrl+Shift+S/W/F/R")
            except ImportError:
                print("pynput not installed. Windows: double-click start-hotkeys.bat")
        else:
            hotkeys.run(sb)
    else:
        print(__doc__)
if __name__ == "__main__":
    main()
