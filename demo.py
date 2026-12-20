"""Demo: agent plugs in, gets playbook, predicts, receipt, freeze, canary.
Human output by default; `python demo.py --json` for machine output."""
import json, sys
from sandbox.core import Sandbox
from sandbox.seed import seed
from sandbox.voice import parse
from sandbox import format as fmt

fmt.ensure_utf8()
AS_JSON = "--json" in sys.argv
steps = {}

def show(n, title, human, data=None):
    steps[title] = data
    if not AS_JSON:
        print(f"\n{n}) {title}\n{human}")

sb = Sandbox(":memory:")
n = seed(sb)
if not AS_JSON: print(f"DEMO (throwaway, in-memory) — seeded {n} demo memories. Your real playbook is untouched.")
steps["seeded"] = n

agent = sb.create_agent("Codex", layers=["giving", "doing", "correcting"], days=7)
key = agent["api_key"]
show(1, "Narrow key issued",
     f"Codex gets {', '.join(agent['layers'])} · read-only · expires in {agent['expires_in_days']} days. Nothing else.",
     {k: agent[k] for k in ("agent", "layers", "mode", "expires_in_days")})

pb = sb.playbook(key)
show(2, "Scoped playbook",
     f"Layers shared: {', '.join(pb['playbook'].keys())}\n{pb['receipt']}",
     {"layers": list(pb["playbook"].keys()), "receipt": pb["receipt"]})

pred = sb.predict(key, ["minimal dark blue Archivo clean UI", "corporate blue gradient Inter dashboard"])
show(3, "Preference prediction", fmt.format_predict(pred), pred)

v = sb.verdict(pred["prediction_id"], pred["ranked"][0]["option"])
show(4, "Verdict (you choose the top pick)", fmt.format_verdict(v), v)

res = sb.search(key, "typography spacing design")
show(5, "Memory search receipt", res["receipt"], {"receipt": res["receipt"]})

rule = parse("never show my health data to any agent", sb)
show(6, "Spoken rule", fmt.format_voice(rule), rule)

scope = sb.scope_request("Codex", ["giving", "doing", "correcting", "reacting"], 30)
show(7, "Scope request", fmt.format_scope(scope), scope)

calls = sb.calls(["minimal dark blue clean design portfolio", "corporate gradient template"])
show(8, "The Calls", fmt.format_calls(calls), calls)

frozen = sb.freeze(); frozen_search = sb.search(key, "design")
show(9, "Freeze — agent gets empty, not an error",
     f"{fmt.format_freeze(frozen)}\n{frozen_search['receipt']}",
     {"freeze": frozen, "search": frozen_search})

unfrozen = sb.unfreeze()
show(10, "Unfreeze", fmt.format_freeze(unfrozen, frozen=False), unfrozen)

canary_hit = [r for r in sb.search(key, "blue notebook Lisbon")["results"] if "canary-" in r["content"]]
leaked_text = canary_hit[0]["content"] if canary_hit else ""
leak = sb.check_canary_leak(f"some blog post says {leaked_text}")
show(11, "Canary leak detection",
     f"Leak detected — it was {leak['agent']}." if leak.get("leaked") else "No leak detected.",
     leak)

cons = sb.consolidate()
show(12, "Consolidation (overnight)", fmt.format_consolidate(cons), cons)

audit_n = len(sb.export_audit()["audit"])
show(13, "Audit", f"{audit_n} audit entries. Everything above is on the record.", {"audit_entries": audit_n})

if AS_JSON:
    print(json.dumps(steps, indent=1, ensure_ascii=False))
