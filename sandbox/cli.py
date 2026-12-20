"""CLI + hotkey daemon stub. Zero operated UI: commands, phrases, hotkeys.
Human output by default; add --json for machine output.
Global hotkeys: optional `pip install pynput` (free). Without it, commands still work.
Windows/macOS: run `python -m sandbox.cli hotkeys` in a terminal / login item;
grant Accessibility (macOS) / run as normal user (Windows). Ctrl+Shift+S/W/F/R.
"""
import json, os, sys
from .core import Sandbox
from .voice import parse as voice_parse
from .seed import seed
from . import format as fmt

DB = os.environ.get("SANDBOX_DB", os.path.join(os.path.dirname(__file__), "..", "sandbox.db"))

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

    if cmd == "seed":
        n = seed(sb); out({"seeded": n}, f"Seeded {n} demo memories.")
    elif cmd == "agent":  # sandbox agent <name> [layer,...] [days]
        layers = argv[2].split(",") if len(argv) > 2 else ["giving"]
        a = sb.create_agent(argv[1], layers, int(argv[3]) if len(argv) > 3 else 7)
        out(a, fmt.format_agent(a))
    elif cmd == "freeze":
        f = sb.freeze(arg or None); out(f, fmt.format_freeze(f))
    elif cmd == "unfreeze":
        f = sb.unfreeze(arg or None); out(f, fmt.format_freeze(f, frozen=False))
    elif cmd == "why":
        w = sb.why(arg); out(w, fmt.format_why(w))
    elif cmd == "forget":
        r = sb.forget(arg); out(r, fmt.format_forget(r))
    elif cmd == "rule" or cmd == "say":
        r = voice_parse(arg, sb); out(r, fmt.format_voice(r))
    elif cmd == "calls":
        cands = arg.split("|") if arg else ["minimal dark blue clean design", "corporate blue gradient Inter UI"]
        c = sb.calls(cands); out(c, fmt.format_calls(c))
    elif cmd == "consolidate":
        r = sb.consolidate(); out(r, fmt.format_consolidate(r))
    elif cmd == "rewind":
        r = sb.rewind(); out(r, f"Rewound {r['rewound']} agent writes from the last {r['window_hours']} hours.")
    elif cmd == "export":
        r = sb.export_audit(); out(r, fmt.format_export(r))
    elif cmd == "serve":
        from .server import main as serve; serve()
    elif cmd == "hotkeys":
        try:
            from pynput import keyboard
        except ImportError:
            print("pynput not installed (optional, free: pip install pynput). "
                  "Hotkey map: Ctrl+Shift+S freeze, W why, F forget, R rule. CLI commands work without it.")
            return
        with keyboard.GlobalHotKeys({
            "<ctrl>+<shift>+s": lambda: print(fmt.format_freeze(sb.freeze())),
            "<ctrl>+<shift>+w": lambda: print(fmt.format_why(sb.why("last choice"))),
            "<ctrl>+<shift>+f": lambda: print(fmt.format_forget(sb.forget("that"))),
        }) as h: h.join()
    else:
        print(__doc__); print("commands: seed agent freeze unfreeze why forget rule say calls consolidate rewind export serve hotkeys  (--json for machine output)")
if __name__ == "__main__": main()
