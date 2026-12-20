"""CLI + hotkey daemon stub. Zero operated UI: commands, phrases, hotkeys.
Global hotkeys: optional `pip install pynput` (free). Without it, commands still work.
Windows/macOS: run `python -m sandbox.cli hotkeys` in a terminal / login item;
grant Accessibility (macOS) / run as normal user (Windows). Ctrl+Shift+S/W/F/R.
"""
import json, os, sys
from .core import Sandbox
from .voice import parse as voice_parse
from .seed import seed

DB = os.environ.get("SANDBOX_DB", os.path.join(os.path.dirname(__file__), "..", "sandbox.db"))

def main(argv=None):
    argv = argv or sys.argv[1:]
    sb = Sandbox(DB)
    cmd = argv[0] if argv else "help"
    arg = " ".join(argv[1:])
    if cmd == "seed": print(json.dumps({"seeded": seed(sb)}))
    elif cmd == "agent":  # sandbox agent <name> [layer,...] [days]
        layers = argv[2].split(",") if len(argv) > 2 else ["giving"]
        print(json.dumps(sb.create_agent(argv[1], layers, int(argv[3]) if len(argv) > 3 else 7), indent=1))
    elif cmd == "freeze": print(json.dumps(sb.freeze(arg or None)))
    elif cmd == "unfreeze": print(json.dumps(sb.unfreeze(arg or None)))
    elif cmd == "why": print(json.dumps(sb.why(arg), indent=1))
    elif cmd == "forget": print(json.dumps(sb.forget(arg), indent=1))
    elif cmd == "rule": print(json.dumps(voice_parse(arg, sb), indent=1))
    elif cmd == "say": print(json.dumps(voice_parse(arg, sb), indent=1))
    elif cmd == "calls":
        cands = arg.split("|") if arg else ["minimal dark blue clean design", "corporate blue gradient Inter UI"]
        print(json.dumps(sb.calls(cands), indent=1))
    elif cmd == "consolidate": print(json.dumps(sb.consolidate()))
    elif cmd == "rewind": print(json.dumps(sb.rewind()))
    elif cmd == "export": print(json.dumps(sb.export_audit(), indent=1))
    elif cmd == "serve":
        from .server import main as serve; serve()
    elif cmd == "hotkeys":
        try:
            from pynput import keyboard
        except ImportError:
            print("pynput not installed (optional, free: pip install pynput). "
                  "Hotkey map: Ctrl+Shift+S freeze, W why, F forget, R rule. CLI commands work without it.")
            return
        def on_activate(action):
            return lambda: print(action, voice_parse(action, sb))
        with keyboard.GlobalHotKeys({
            "<ctrl>+<shift>+s": lambda: print(sb.freeze()),
            "<ctrl>+<shift>+w": lambda: print(sb.why("last choice")),
            "<ctrl>+<shift>+f": lambda: print(sb.forget("that")),
        }) as h: h.join()
    else:
        print(__doc__); print("commands: seed agent freeze unfreeze why forget rule say calls consolidate rewind export serve hotkeys")
if __name__ == "__main__": main()
