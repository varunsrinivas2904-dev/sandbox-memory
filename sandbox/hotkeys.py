"""Live global hotkeys (Windows/macOS/Linux). Zero operated UI.

Ctrl+Shift+S  freeze / unfreeze (toggle)
Ctrl+Shift+W  why — explains last memory an agent used
Ctrl+Shift+F  forget that — deletes last used memory
Ctrl+Shift+R  rule — terminal prompts, type or paste a spoken rule

Needs optional free pynput. start-hotkeys.bat installs it on Windows.
Without pynput everything still works via CLI commands / voice phrases.
Feedback: plain words in the console + a short beep on Windows.
"""
import threading
from . import format as fmt

def _beep():
    try:
        import winsound
        winsound.Beep(880, 120)
    except Exception:
        pass

def action_freeze(sb):
    if sb.frozen():
        out = fmt.format_freeze(sb.unfreeze(), frozen=False)
    else:
        out = fmt.format_freeze(sb.freeze())
    _beep(); print(out, flush=True); return out

def action_why(sb):
    out = fmt.format_why(sb.why(""))
    print(out, flush=True); return out

def action_forget(sb):
    out = fmt.format_forget(sb.forget("that"))
    _beep(); print(out, flush=True); return out

def action_rule(sb, text=None):
    if text is None:
        try:
            text = input("Say the rule, then Enter: ").strip()
        except EOFError:
            text = ""
    if not text:
        print("No rule captured."); return "No rule captured."
    sb.add_rule(text)
    out = f"Stored rule: {text}"
    _beep(); print(out, flush=True); return out

ACTIONS = {"s": action_freeze, "w": action_why, "f": action_forget, "r": action_rule}

def simulate(sb, key):
    """Run one hotkey action without pynput (testing / fallback)."""
    fn = ACTIONS.get((key or "").lower())
    if not fn:
        raise ValueError("hotkey must be s, w, f, or r")
    return fn(sb) if key.lower() != "r" else fn(sb, "never share my living layer")

def run(sb):
    try:
        from pynput import keyboard
    except ImportError:
        print("pynput is not installed, so global hotkeys are off.")
        print("Windows: double-click start-hotkeys.bat (installs it free, once).")
        print("Or run: python -m pip install --user pynput")
        print("Fallback that always works: python -m sandbox.cli say \"Sandbox, freeze\"")
        print("Hotkey map: Ctrl+Shift+S freeze · W why · F forget · R rule")
        return False
    print("Sandbox hotkeys live. Ctrl+Shift+S freeze · W why · F forget · R rule")
    print("Leave this window open. Ctrl+C stops hotkeys.")
    def rule_thread():
        threading.Thread(target=action_rule, args=(sb,), daemon=True).start()
    with keyboard.GlobalHotKeys({
        "<ctrl>+<shift>+s": lambda: action_freeze(sb),
        "<ctrl>+<shift>+w": lambda: action_why(sb),
        "<ctrl>+<shift>+f": lambda: action_forget(sb),
        "<ctrl>+<shift>+r": rule_thread,
    }) as h:
        try:
            h.join()
        except KeyboardInterrupt:
            print("Hotkeys stopped.")
    return True
