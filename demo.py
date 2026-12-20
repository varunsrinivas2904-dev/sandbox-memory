"""Demo: agent plugs in, gets playbook, predicts, receipt, freeze, canary."""
import json
from sandbox.core import Sandbox
from sandbox.seed import seed
from sandbox.voice import parse

sb = Sandbox(":memory:")
print("seeded memories:", seed(sb))
agent = sb.create_agent("Codex", layers=["giving", "doing", "correcting"], days=7)
key = agent["api_key"]; print("\n1) narrow key issued:", {k: agent[k] for k in ("agent","layers","mode","expires_in_days")})
pb = sb.playbook(key); print("\n2) scoped playbook layers:", list(pb["playbook"].keys()), "|", pb["receipt"])
pred = sb.predict(key, ["minimal dark blue Archivo clean UI", "corporate blue gradient Inter dashboard"])
print("\n3) preference.predict:"); print(json.dumps(pred, indent=1))
print("\n4) verdict (user chooses top pick):", sb.verdict(pred["prediction_id"], pred["ranked"][0]["option"]))
res = sb.search(key, "typography spacing design")
print("\n5) memory.search receipt footer:", res["receipt"])
print("\n6) voice rule:", parse("never show my health data to any agent", sb))
print("\n7) scope request:", sb.scope_request("Codex", ["giving","doing","correcting","reacting"], 30))
print("\n8) The Calls:"); print(json.dumps(sb.calls(
    ["minimal dark blue clean design portfolio", "corporate gradient template"]), indent=1))
print("\n9) freeze global -> agent gets empty, not error:", sb.freeze(), sb.search(key, "design"))
print("\n10) unfreeze:", sb.unfreeze())
# canary leak: pull canary via search, simulate it appearing outside
canary_hit = [r for r in sb.search(key, "blue notebook Lisbon")["results"] if "canary-" in r["content"]]
leaked_text = canary_hit[0]["content"] if canary_hit else ""
print("\n11) canary leak detection:", sb.check_canary_leak(f"some blog post says {leaked_text}"))
print("\n12) consolidation:", sb.consolidate())
print("\n13) audit entries:", len(sb.export_audit()["audit"]))
