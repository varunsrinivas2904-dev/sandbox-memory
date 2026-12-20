"""Human terminal output. Plain words by default; --json for machines."""
import sys

def ensure_utf8():
    """Windows consoles default to cp1252; force UTF-8 so — and · print, not \\u2014."""
    for stream in (sys.stdout, sys.stderr):
        try: stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass

def pct(x):
    return f"{round((x or 0) * 100)}%"

def hit_rate_text(hr):
    if not hr or not hr.get("of"):
        return "no calls scored yet"
    return f"called {hr['called']} of {hr['of']} ({pct(hr.get('rate'))})"

def format_calls(c):
    lines = ([c["db"]] if c.get("db") else []) + [
             f"{c.get('time', '07:30')} · {c.get('trust', 'Nothing unusual')}",
             f"Hit rate: {hit_rate_text(c.get('hit_rate'))}"]
    labels = {"choose": "Choose", "person": "Person", "decision": "Decide"}
    for item in c.get("calls", []):
        label = labels.get(item.get("kind"), item.get("kind", "Call").title())
        lines.append(f"{label}: {item.get('text', '')} ({pct(item.get('confidence'))})")
        if item.get("reason"): lines.append(f"  Why: {item['reason']}")
        if item.get("draft"): lines.append(f"  Draft: {item['draft']}")
        if item.get("recommendation"):
            lines.append(f"  Recommendation: {item['recommendation']} · reply {item.get('reply', 'yes / no / later')}")
    if not c.get("calls"):
        lines.append("No calls today — silence below 70% confidence.")
    if c.get("note"): lines.append(c["note"].capitalize() + ".")
    return "\n".join(lines)

def format_predict(pred):
    if not pred.get("ranked"):
        return pred.get("receipt", "No prediction.")
    lines = ["Prediction — what you'd choose:"]
    for i, r in enumerate(pred["ranked"]):
        mark = "→" if i == 0 else " "
        lines.append(f"{mark} {r['option']} ({pct(r.get('confidence'))})")
        supporting = r.get("supporting", r.get("reasons", []) if i == 0 else [])
        opposing = r.get("opposing", [])
        if i == 0:
            for reason in supporting: lines.append(f"    For: {reason}")
            for reason in opposing: lines.append(f"    Against: {reason}")
        else:
            # Losing options explain themselves with opposing memories only.
            for reason in opposing: lines.append(f"    Against: {reason}")
            if not opposing: lines.append("    Against: weaker match with your taste")
    if pred.get("receipt"): lines.append(pred["receipt"])
    return "\n".join(lines)

def format_freeze(f, frozen=True):
    if not frozen or (not f.get("global") and not f.get("layers")):
        return "Unfrozen. Agents can read their scoped layers again."
    if f.get("global"):
        return "Frozen. Agents get empty results, not errors."
    return f"Frozen layers: {', '.join(f.get('layers', []))}. Agents get empty results for those."

def format_why(w):
    lines = [w.get("answer", "No memory explains that yet.")]
    for s in w.get("sources", [])[1:]:
        lines.append(f"  Also: {s}")
    return "\n".join(lines)

def format_forget(r):
    if not r.get("forgotten"):
        return "Nothing matched — nothing forgotten."
    lines = [f"Forgot {r['forgotten']} memor{'y' if r['forgotten'] == 1 else 'ies'}:"]
    lines += [f"  - {x}" for x in r.get("removed", [])]
    if r.get("note"): lines.append(r["note"].capitalize() + ".")
    return "\n".join(lines)

def format_agent(a):
    return (f"Key for {a['agent']}: {', '.join(a['layers'])} · {a['mode']}-only · "
            f"expires in {a['expires_in_days']} days\n{a['api_key']}")

def format_voice(r):
    action = r.get("action")
    if action == "freeze":
        return format_freeze(r.get("result", {}))
    if action == "unfreeze":
        return format_freeze(r.get("result", {}), frozen=False)
    if action == "why": return format_why(r.get("result", {}))
    if action == "forget": return format_forget(r.get("result", {}))
    if action == "verdict_reply": return format_reply(r.get("result", {"reply": r.get("reply")}))
    if r.get("readback"): return r["readback"]
    return str(r)

def format_consolidate(r):
    return (f"Consolidated: {r.get('deduped', 0)} duplicates removed, "
            f"{r.get('contradictions_resolved', 0)} contradictions resolved (latest wins), "
            f"{r.get('preferences_promoted', 0)} preferences promoted.")

def format_export(r):
    return (f"Audit export: {len(r.get('audit', []))} audit entries, "
            f"{len(r.get('memories', []))} memories. Use --json for the full export.")

def format_scope(r):
    return f"{r.get('prompt', '')} ({r.get('note', 'silence = lapses')})"

def format_verdict(v):
    verdict = "Correct — called it." if v.get("correct") else "Wrong — correction noted, taste updated."
    return f"{verdict} Hit rate: {hit_rate_text(v.get('hit_rate'))}."


def format_reply(r):
    if r.get("scored"):
        verdict = "Correct — called it." if r.get("correct") else "Wrong — correction noted, taste updated."
        return f"Reply {r.get('reply')}. {verdict} Hit rate: {hit_rate_text(r.get('hit_rate'))}."
    return f"Reply {r.get('reply')}. {r.get('note', 'noted')}. Hit rate: {hit_rate_text(r.get('hit_rate'))}."
