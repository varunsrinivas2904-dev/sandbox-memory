"""Voice phrase parser: spoken commands -> Sandbox actions. No UI operated."""
import re
LAYER_WORDS = {"money": "delegating", "health": "living", "location": "living",
               "work": "doing", "family": "living", "taste": "reacting"}

def parse(text, sb):
    t = (text or "").strip().lower()
    if re.search(r"\bfreeze\b", t):
        for word, layer in LAYER_WORDS.items():
            if word in t: return {"action": "freeze", "layer": layer, "result": sb.freeze(layer)}
        return {"action": "freeze", "layer": None, "result": sb.freeze()}
    if re.search(r"\bunfreeze\b", t): return {"action": "unfreeze", "result": sb.unfreeze()}
    if t.startswith("why"): return {"action": "why", "result": sb.why(t[3:].strip(" ?"))}
    if "forget that" in t or t.startswith("forget"):
        q = t.replace("forget that", "").replace("forget", "").strip()
        return {"action": "forget", "result": sb.forget(q or "that")}
    if t in ("yes", "no", "later"):
        return {"action": "verdict_reply", "reply": t, "result": sb.reply_calls(t)}
    if t.startswith(("no, not that", "no not that", "correction:")):
        sb.add_correction(text.strip())
        return {"action": "correction", "readback": f"Correction noted: {text.strip()}"}
    if t.startswith(("never ", "always ", "rule:")):
        sb.add_rule(text.strip())
        return {"action": "rule", "readback": f"Stored rule: {text.strip()}"}
    # default: spoken fact / reaction capture
    layer = "reacting" if any(w in t for w in ("nah", "love", "hate", "too ")) else "giving"
    direction = -1 if any(w in t for w in ("nah", "hate", "never", "too ")) else 1
    sb.add_event(layer, "voice", text.strip(), mtype="preference" if layer == "reacting" else "fact",
                 direction=direction, provenance="told")
    return {"action": "capture", "layer": layer, "readback": f"Got it: {text.strip()}"}
