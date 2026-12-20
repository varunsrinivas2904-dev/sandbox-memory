import io, json, os, time, unittest
from contextlib import redirect_stdout
from sandbox.core import Sandbox, ScopeDenied, Frozen, SandboxError
from sandbox.seed import seed
from sandbox.voice import parse
from sandbox import format as fmt

class T(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(":memory:"); seed(self.sb)
        self.a = self.sb.create_agent("Codex", ["giving","doing","correcting"], 7)
        self.key = self.a["api_key"]
    def test_narrow_default_and_scope(self):
        b = self.sb.create_agent("NewAgent")
        self.assertEqual(b["layers"], ["giving"]); self.assertEqual(b["mode"], "read")
        with self.assertRaises(ScopeDenied): self.sb.search(self.key, "health", layers=["living"])
    def test_search_receipt_and_throttle(self):
        r = self.sb.search(self.key, "Archivo typography")
        self.assertTrue(r["receipt"].startswith("Used:"))
        for _ in range(2): self.sb.search(self.key, "typography", receipt=False)
        with self.assertRaises(SandboxError): self.sb.search(self.key, "typography", receipt=False)
    def test_predict_and_hit_rate(self):
        p = self.sb.predict(self.key, ["minimal dark blue clean Archivo", "corporate Inter gradient"])
        self.assertIn("dark blue", p["ranked"][0]["option"])
        v = self.sb.verdict(p["prediction_id"], p["ranked"][0]["option"])
        self.assertTrue(v["correct"]); self.assertEqual(v["hit_rate"]["rate"], 1.0)
    def test_freeze_global_and_layer(self):
        self.sb.freeze("doing")
        with self.assertRaises(Frozen): self.sb.add_event("doing", "edit", "x")
        self.sb.freeze(); self.assertEqual(self.sb.search(self.key, "typography")["results"], [])
        self.sb.unfreeze(); self.assertTrue(self.sb.search(self.key, "typography")["results"])
    def test_canary(self):
        hit = [r for r in self.sb.search(self.key, "blue notebook Lisbon")["results"] if "canary-" in r["content"]]
        self.assertTrue(hit)
        self.assertEqual(self.sb.check_canary_leak(hit[0]["content"]), {"leaked": True, "agent": "Codex"})
        other = self.sb.create_agent("Other", ["giving"], 7)
        contents = [r["content"] for r in self.sb.search(other["api_key"], "blue notebook Lisbon")["results"]]
        self.assertNotIn(hit[0]["content"], contents)
    def test_expiry_revoke_scope(self):
        req = self.sb.scope_request("Codex", ["giving","reacting"], 30)
        self.assertEqual(self.sb.scope_decide(req["id"], True)["status"], "approved")
        self.sb.revoke("Codex")
        with self.assertRaises(ScopeDenied): self.sb.auth(self.key)
    def test_voice(self):
        self.assertEqual(parse("Sandbox, freeze money", self.sb)["layer"], "delegating")
        self.sb.unfreeze()
        self.assertEqual(parse("never show family stuff to Codex", self.sb)["action"], "rule")
        self.assertEqual(parse("yes", self.sb)["reply"], "yes")
    def test_consolidate_contradiction(self):
        self.sb.add_event("doing", "choice", "prefers dark blue minimal", mtype="preference", direction=1)
        self.sb.add_event("doing", "choice", "prefers dark blue minimal", mtype="preference", direction=-1)
        out = self.sb.consolidate(); self.assertGreaterEqual(out["contradictions_resolved"], 1)
    def test_calls_and_rewind(self):
        c = self.sb.calls(["minimal dark blue clean design", "corporate template"])
        self.assertTrue(any(i["kind"] == "person" for i in c["calls"]))
        w = self.sb.create_agent("Writer", ["giving"], 7, mode="write")
        self.sb.add_event("giving", "add", "agent wrote this", source="agent:Writer")
        self.assertEqual(self.sb.rewind()["rewound"], 1)
    def test_reasons_by_direction(self):
        p = self.sb.predict(self.key, ["minimal dark blue Archivo clean UI",
                                       "corporate blue gradient Inter dashboard"])
        winner, loser = p["ranked"]
        self.assertTrue(winner["supporting"])
        self.assertEqual(winner["reasons"], winner["supporting"])
        # Loser explains itself with opposing/avoid memories only —
        # no positive taste memories muddling the explanation.
        self.assertEqual(loser["reasons"], loser["opposing"])
        self.assertTrue(any("avoids Inter" in r for r in loser["reasons"]))
        self.assertFalse(any("love minimal" in r for r in loser["reasons"]))
        human = fmt.format_predict(p)
        self.assertIn("For:", human); self.assertIn("Against:", human)
    def test_hit_rate_empty_and_human_calls(self):
        fresh = Sandbox(":memory:"); seed(fresh)
        self.assertEqual(fresh.hit_rate()["label"], "no calls scored yet")
        human = fmt.format_calls(fresh.calls(["minimal dark blue clean design"]))
        self.assertIn("07:30 · Nothing unusual", human)
        self.assertIn("Hit rate: no calls scored yet", human)
        self.assertIn("Choose:", human); self.assertIn("Person:", human); self.assertIn("Decide:", human)
        self.assertNotIn("null", human); self.assertNotIn("\\u2014", human)
        self.assertIn("—", human)  # real em dash, not an escape
    def test_cli_human_and_json(self):
        os.environ["SANDBOX_DB"] = ":memory:"
        from sandbox import cli
        buf = io.StringIO()
        with redirect_stdout(buf): cli.main(["calls"])
        self.assertIn("Nothing unusual", buf.getvalue())
        buf = io.StringIO()
        with redirect_stdout(buf): cli.main(["calls", "--json"])
        self.assertEqual(json.loads(buf.getvalue())["time"], "07:30")
    def test_forget_why_export(self):
        self.assertIn("Because", self.sb.why("Archivo typography")["answer"])
        self.assertGreaterEqual(self.sb.forget("Archivo typography")["forgotten"], 1)
        self.assertTrue(self.sb.export_audit()["audit"])
if __name__ == "__main__": unittest.main()
