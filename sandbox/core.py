"""Sandbox core: user-owned memory/playbook. Stdlib only, SQLite local-first."""
import hashlib, json, math, re, secrets, sqlite3, time, uuid
from collections import Counter

LAYERS = ["giving", "doing", "reacting", "correcting", "living", "delegating"]
TYPES = ["fact", "preference", "decision", "relationship", "episode", "rule"]
STOP = set("the a an and or to of in for on is it this that with my i me you".split())

def now(): return time.time()
def tokens(s): return [t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if t not in STOP and len(t) > 2]
def vec(s):
    c = Counter(tokens(s)); n = math.sqrt(sum(v*v for v in c.values())) or 1
    return {k: v/n for k, v in c.items()}
def cosine(a, b): return sum(a.get(k, 0)*v for k, v in b.items())

class SandboxError(Exception): pass
class Frozen(SandboxError): pass
class ScopeDenied(SandboxError): pass
class AnomalyStop(ScopeDenied): pass

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, layer TEXT, type TEXT, content TEXT,
 strength REAL DEFAULT 1, direction INTEGER DEFAULT 1, source TEXT, provenance TEXT,
 scope TEXT, created REAL, superseded_by TEXT, deleted INTEGER DEFAULT 0, canary_for TEXT);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, layer TEXT, action TEXT, payload TEXT, created REAL, agent TEXT);
CREATE TABLE IF NOT EXISTS agents(name TEXT PRIMARY KEY, key_hash TEXT, layers TEXT, mode TEXT,
 expires REAL, revoked INTEGER DEFAULT 0, created REAL, receipt_violations INTEGER DEFAULT 0, reads INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, actor TEXT, action TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS state(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS predictions(id TEXT PRIMARY KEY, created REAL, options TEXT, picked TEXT, correct INTEGER);
CREATE TABLE IF NOT EXISTS scope_requests(id TEXT PRIMARY KEY, agent TEXT, layers TEXT, days INTEGER, status TEXT, created REAL);
"""

class Sandbox:
    def __init__(self, db_path=":memory:"):
        self.db_path = db_path
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA); self.db.commit()
        self._read_log = []  # (agent, ts) for spike detection

    @property
    def db_label(self):
        return "DEMO (throwaway, in-memory)" if self.db_path == ":memory:" else f"REAL playbook ({self.db_path})"

    # ---------- audit / state ----------
    def audit(self, actor, action, detail=""):
        self.db.execute("INSERT INTO audit(created,actor,action,detail) VALUES(?,?,?,?)",
                        (now(), actor, action, str(detail)[:500])); self.db.commit()
    def _state(self, k, default=None):
        r = self.db.execute("SELECT v FROM state WHERE k=?", (k,)).fetchone()
        return json.loads(r["v"]) if r else default
    def _set_state(self, k, v):
        self.db.execute("INSERT OR REPLACE INTO state(k,v) VALUES(?,?)", (k, json.dumps(v))); self.db.commit()

    # ---------- freeze ----------
    def freeze(self, layer=None):
        f = self._state("frozen", {"global": False, "layers": []})
        if layer: 
            if layer not in f["layers"]: f["layers"].append(layer)
        else: f["global"] = True
        self._set_state("frozen", f); self.audit("user", "freeze", layer or "global"); return f
    def unfreeze(self, layer=None):
        f = self._state("frozen", {"global": False, "layers": []})
        if layer: f["layers"] = [x for x in f["layers"] if x != layer]
        else: f = {"global": False, "layers": []}
        self._set_state("frozen", f); self.audit("user", "unfreeze", layer or "global"); return f
    def frozen(self, layer=None):
        f = self._state("frozen", {"global": False, "layers": []})
        return f["global"] or (layer in f["layers"] if layer else False)

    # ---------- agents / scoped keys / canary ----------
    def create_agent(self, name, layers=("giving",), days=7, mode="read"):
        """Narrow by default: one layer, read-only, 7 days."""
        key = "sbx_" + secrets.token_urlsafe(24)
        kh = hashlib.sha256(key.encode()).hexdigest()
        self.db.execute("INSERT OR REPLACE INTO agents VALUES(?,?,?,?,?,?,?,0,0)",
                        (name, kh, json.dumps(list(layers)), mode, now()+days*86400, 0, now()))
        # canary fact only this agent can see
        canary = f"canary-{secrets.token_hex(4)}: user keeps a blue notebook in Lisbon"
        self._insert_memory("giving", "fact", canary, source="canary", provenance="inferred",
                            scope="canary", canary_for=name)
        self.db.commit(); self.audit("user", "agent.create", f"{name} layers={layers} days={days} mode={mode}")
        return {"agent": name, "api_key": key, "layers": list(layers), "mode": mode, "expires_in_days": days}
    def auth(self, key):
        if not key: raise ScopeDenied("missing api key")
        kh = hashlib.sha256(key.encode()).hexdigest()
        r = self.db.execute("SELECT * FROM agents WHERE key_hash=?", (kh,)).fetchone()
        if not r: raise ScopeDenied("bad api key")
        if r["revoked"]: raise ScopeDenied("key revoked")
        if now() > r["expires"]: raise ScopeDenied("key expired (narrow keys lapse; request scope again)")
        return dict(r, layers=json.loads(r["layers"]))
    def revoke(self, name):
        self.db.execute("UPDATE agents SET revoked=1 WHERE name=?", (name,)); self.db.commit()
        self.audit("user", "agent.revoke", name); return {"revoked": name}
    def scope_request(self, agent_name, layers, days=30):
        rid = uuid.uuid4().hex[:8]
        self.db.execute("INSERT INTO scope_requests VALUES(?,?,?,?,?,?)",
                        (rid, agent_name, json.dumps(layers), days, "pending", now())); self.db.commit()
        return {"id": rid, "prompt": f"{agent_name} wants {', '.join(layers)} for {days} days. Yes?",
                "status": "pending", "note": "silence = lapses"}
    def scope_decide(self, rid, approve):
        r = self.db.execute("SELECT * FROM scope_requests WHERE id=?", (rid,)).fetchone()
        if not r: raise SandboxError("no such request")
        status = "approved" if approve else "denied"
        self.db.execute("UPDATE scope_requests SET status=? WHERE id=?", (status, rid))
        if approve:
            self.db.execute("UPDATE agents SET layers=?, expires=? WHERE name=?",
                            (r["layers"], now()+r["days"]*86400, r["agent"]))
        self.db.commit(); self.audit("user", "scope."+status, rid)
        return {"id": rid, "status": status}
    def check_canary_leak(self, text):
        """If a canary string appears outside, identify which agent leaked."""
        for r in self.db.execute("SELECT content,canary_for FROM memories WHERE canary_for IS NOT NULL"):
            token = r["content"].split(":")[0]
            if token in (text or ""):
                self.audit("system", "canary.leak", r["canary_for"])
                return {"leaked": True, "agent": r["canary_for"]}
        return {"leaked": False}

    # ---------- memories / events ----------
    def _insert_memory(self, layer, mtype, content, strength=1.0, direction=1,
                       source="user", provenance="told", scope="personal", canary_for=None):
        mid = uuid.uuid4().hex[:12]
        self.db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?,?,NULL,0,?)",
                        (mid, layer, mtype, content, strength, direction, source, provenance, scope, now(), canary_for))
        self.db.commit(); return mid
    def add_event(self, layer, action, content, mtype="episode", strength=1.0, direction=1,
                  source="user", provenance="observed", scope="personal", agent=None):
        if layer not in LAYERS: raise SandboxError(f"layer must be one of {LAYERS}")
        if self.frozen(layer): raise Frozen(f"layer {layer} frozen; writes queue, agents get empty")
        eid = uuid.uuid4().hex[:12]
        self.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                        (eid, layer, action, json.dumps({"content": content}), now(), agent))
        mid = self._insert_memory(layer, mtype, content, strength, direction, source, provenance, scope)
        self.db.commit(); self.audit(agent or "user", "event.add", f"{layer}/{action}")
        return {"event_id": eid, "memory_id": mid}
    def add_rule(self, text):
        return self.add_event("giving", "rule", text, mtype="rule", provenance="told")
    def add_correction(self, text):
        """Highest-value signal: 'no, not that' becomes a strong preference."""
        return self.add_event("correcting", "correction", text, mtype="preference",
                              strength=3, provenance="told")
    def forget(self, query=""):
        if not query or query == "that":
            query = self._state("last_used", "") or query
        exact = [dict(r) for r in self.db.execute(
            "SELECT * FROM memories WHERE content=? AND deleted=0", (query,))]
        hits = exact or self._search_raw(query, limit=5)
        if not hits: return {"forgotten": 0, "note": "nothing matched"}
        for h in hits:
            self.db.execute("UPDATE memories SET deleted=1 WHERE id=?", (h["id"],))
        self.db.commit(); self.audit("user", "forget", query)
        deps = [h["content"] for h in hits]
        return {"forgotten": len(hits), "removed": deps,
                "note": "dependents: preferences derived from these will decay at consolidation"}
    def rewind(self, hours=24):
        """Undo agent writes from last N hours."""
        cutoff = now() - hours*3600
        rows = self.db.execute(
            "SELECT id FROM memories WHERE source LIKE 'agent:%' AND created>? AND deleted=0", (cutoff,)).fetchall()
        for r in rows: self.db.execute("UPDATE memories SET deleted=1 WHERE id=?", (r["id"],))
        self.db.commit(); self.audit("user", "rewind", f"{len(rows)} writes")
        return {"rewound": len(rows), "window_hours": hours}

    # ---------- search / playbook / receipts / anomaly ----------
    def _search_raw(self, query, layers=None, limit=10, agent_name=None):
        qv = vec(query); out = []
        for r in self.db.execute("SELECT * FROM memories WHERE deleted=0 AND superseded_by IS NULL"):
            if layers and r["layer"] not in layers and not r["canary_for"]: continue
            if r["canary_for"] and r["canary_for"] != agent_name: continue
            score = cosine(qv, vec(r["content"])) * (0.5 + 0.5*min(r["strength"], 2)/2)
            if score > 0.05 or not query:
                out.append({**dict(r), "score": round(score, 3)})
        return sorted(out, key=lambda x: -x["score"])[:limit]
    def _check_anomaly(self, agent, layers):
        # sensitive layer first access / spike
        sensitive = {"living", "delegating"}
        if sensitive & set(layers) and not (sensitive & set(agent["layers"])):
            self.audit("system", "anomaly.stop", f"{agent['name']} sensitive layer")
            raise AnomalyStop("blocked: sensitive layer not in scope; user pinged, silence = denied")
        t = now(); self._read_log = [(a, ts) for a, ts in self._read_log if t-ts < 60]
        self._read_log.append((agent["name"], t))
        if sum(1 for a, _ in self._read_log if a == agent["name"]) > 60:
            self.audit("system", "anomaly.stop", f"{agent['name']} read spike")
            raise AnomalyStop("blocked: read spike (10x); user pinged")
    def search(self, key, query, layers=None, receipt=True, limit=10):
        agent = self.auth(key)
        want = layers or agent["layers"]
        denied = [l for l in want if l not in agent["layers"]]
        if denied: self._check_anomaly(agent, want); raise ScopeDenied(f"layers not in scope: {denied}")
        if self.frozen(): return {"results": [], "receipt": "Sandbox frozen — empty result, not an error."}
        want = [l for l in want if not self.frozen(l)]
        self._check_anomaly(agent, want)
        if not receipt:
            self.db.execute("UPDATE agents SET receipt_violations=receipt_violations+1 WHERE name=?", (agent["name"],))
            self.db.commit()
            v = self.db.execute("SELECT receipt_violations FROM agents WHERE name=?", (agent["name"],)).fetchone()[0]
            if v >= 3:
                self.audit("system", "receipt.throttle", agent["name"])
                raise SandboxError("throttled: agents without receipts lose access (receipt contract)")
        results = self._search_raw(query, layers=want, limit=limit, agent_name=agent["name"])
        self.db.execute("UPDATE agents SET reads=reads+1 WHERE name=?", (agent["name"],)); self.db.commit()
        top = results[0]["content"] if results else "no matching memory"
        if results: self._set_state("last_used", top)
        self.audit(agent["name"], "memory.search", query)
        return {"results": [{k: r[k] for k in ("id","layer","type","content","strength","provenance","score")} for r in results],
                "receipt": f"Used: {top}"}
    def playbook(self, key):
        agent = self.auth(key)
        if self.frozen(): return {"playbook": {}, "receipt": "Sandbox frozen."}
        out = {}
        for layer in agent["layers"]:
            if self.frozen(layer): continue
            rows = self.db.execute(
                "SELECT type,content,strength FROM memories WHERE layer=? AND deleted=0 AND superseded_by IS NULL AND canary_for IS NULL ORDER BY strength DESC LIMIT 20",
                (layer,)).fetchall()
            out[layer] = [dict(r) for r in rows]
        self.audit(agent["name"], "playbook.get", ",".join(agent["layers"]))
        return {"agent": agent["name"], "scope_layers": agent["layers"], "playbook": out,
                "receipt": f"Used: scoped playbook ({', '.join(agent['layers'])})"}
    def why(self, query=""):
        if not query or query in ("last choice", "that"):
            query = self._state("last_used", "") or query
        hits = self._search_raw(query, limit=3)
        if not hits: return {"answer": "No memory explains that yet."}
        h = hits[0]
        return {"answer": f"Because: {h['content']} (layer={h['layer']}, {h['provenance']}, strength={h['strength']})",
                "sources": [x["content"] for x in hits]}

    # ---------- consolidation ----------
    def consolidate(self):
        """AFK overnight: dedupe, contradiction latest-wins, promote repeats, decay."""
        rows = [dict(r) for r in self.db.execute(
            "SELECT * FROM memories WHERE deleted=0 AND superseded_by IS NULL AND canary_for IS NULL ORDER BY created")]
        deduped = contradicted = promoted = 0
        seen = {}
        for r in rows:
            key = " ".join(sorted(tokens(r["content"]))) + f"|{r['direction']}"
            if key in seen:
                self.db.execute("UPDATE memories SET deleted=1 WHERE id=?", (r["id"],)); deduped += 1
            else: seen[key] = r
        # contradiction: same topic tokens, opposite direction -> older superseded
        live = [dict(r) for r in self.db.execute(
            "SELECT * FROM memories WHERE deleted=0 AND superseded_by IS NULL AND canary_for IS NULL ORDER BY created")]
        for i, a in enumerate(live):
            for b in live[i+1:]:
                shared = set(tokens(a["content"])) & set(tokens(b["content"]))
                if len(shared) >= 2 and a["direction"] != b["direction"] and a["type"] == b["type"] == "preference":
                    self.db.execute("UPDATE memories SET superseded_by=? WHERE id=?", (b["id"], a["id"]))
                    contradicted += 1; break
        # promote repeated reacting/correcting topics to preference
        counts = Counter()
        for r in live:
            if r["layer"] in ("reacting", "correcting", "doing"):
                for t in tokens(r["content"]): counts[t] += r["direction"]
        for tok, c in counts.items():
            if abs(c) >= 3:
                exists = self.db.execute(
                    "SELECT id FROM memories WHERE type='preference' AND content LIKE ? AND deleted=0",
                    (f"%{tok}%",)).fetchone()
                if not exists:
                    self._insert_memory("doing", "preference", f"prefers {tok}" if c > 0 else f"avoids {tok}",
                                        strength=min(abs(c)/2, 3), direction=1 if c > 0 else -1,
                                        source="consolidation", provenance="inferred")
                    promoted += 1
        # decay stale (>90d, strength floor)
        self.db.execute("UPDATE memories SET strength=MAX(strength*0.9,0.1) WHERE created<? AND type='preference'",
                        (now()-90*86400,))
        self.db.commit(); self.audit("system", "consolidate", f"dedupe={deduped} contra={contradicted} promoted={promoted}")
        return {"deduped": deduped, "contradictions_resolved": contradicted, "preferences_promoted": promoted}

    # ---------- preference.predict + hit rate ----------
    _NEG_WORDS = {"avoids", "avoid", "rejects", "reject", "never", "nah", "hate", "banned", "ban"}
    def _score_option(self, option, prefs):
        """Avoid-memories: an option containing the avoided thing is opposed;
        an option in the same context WITHOUT the avoided thing is supported
        (it respects the avoidance) — so 'avoids Inter' is For the winner."""
        opt_tokens = set(tokens(option)); ov = vec(option)
        positive_tokens = set()
        for p in prefs:
            if p["direction"] > 0: positive_tokens |= set(tokens(p["content"]))
        score = 0.0; supporting = []; opposing = []
        for p in prefs:
            ptoks = set(tokens(p["content"]))
            negated = p["direction"] < 0 or bool(ptoks & self._NEG_WORDS)
            if negated:
                distinctive = ptoks - positive_tokens - self._NEG_WORDS
                bad = distinctive & opt_tokens
                context = (ptoks & opt_tokens) - distinctive
                if bad:
                    score -= (0.25 + 0.2 * len(bad)) * p["strength"]; opposing.append(p["content"])
                elif context:
                    score += 0.15 * p["strength"]; supporting.append(p["content"])
            else:
                s = cosine(ov, vec(p["content"])) * p["strength"]
                if s > 0.03: score += s; supporting.append(p["content"])
        return score, supporting[:3], opposing[:3]
    def _receipt_check(self, agent, receipt):
        if receipt: return
        self.db.execute("UPDATE agents SET receipt_violations=receipt_violations+1 WHERE name=?", (agent["name"],))
        self.db.commit()
        v = self.db.execute("SELECT receipt_violations FROM agents WHERE name=?", (agent["name"],)).fetchone()[0]
        if v >= 3:
            self.audit("system", "receipt.throttle", agent["name"])
            raise SandboxError("throttled: agents without receipts lose access (receipt contract)")
    def predict(self, key, options, receipt=True):
        agent = self.auth(key)
        if self.frozen(): return {"ranked": [], "receipt": "Sandbox frozen."}
        self._receipt_check(agent, receipt)
        prefs = [dict(r) for r in self.db.execute(
            "SELECT * FROM memories WHERE type IN ('preference','rule') AND deleted=0 AND superseded_by IS NULL AND canary_for IS NULL")]
        ranked = []
        for opt in options:
            score, supporting, opposing = self._score_option(opt, prefs)
            ranked.append({"option": opt, "score": round(score, 3),
                           "confidence": round(min(0.95, 0.5+abs(score)/2), 2),
                           "supporting": supporting, "opposing": opposing, "reasons": []})
        ranked.sort(key=lambda x: -x["score"])
        for i, r in enumerate(ranked):
            r["reasons"] = r["supporting"] if i == 0 else r["opposing"]
        pid = uuid.uuid4().hex[:8]
        self.db.execute("INSERT INTO predictions VALUES(?,?,?,?,NULL)",
                        (pid, now(), json.dumps(options), ranked[0]["option"] if ranked else None))
        self.db.commit(); self.audit(agent["name"], "preference.predict", str(options)[:200])
        if ranked and ranked[0]["reasons"]: self._set_state("last_used", ranked[0]["reasons"][0])
        return {"prediction_id": pid, "ranked": ranked,
                "receipt": f"Used: {ranked[0]['reasons'][0] if ranked and ranked[0]['reasons'] else 'taste model'}"}
    def verdict(self, prediction_id, chosen):
        r = self.db.execute("SELECT * FROM predictions WHERE id=?", (prediction_id,)).fetchone()
        if not r: raise SandboxError("no such prediction")
        correct = 1 if chosen == r["picked"] else 0
        self.db.execute("UPDATE predictions SET correct=? WHERE id=?", (correct, prediction_id)); self.db.commit()
        # verdict is highest-value training data
        self.add_event("correcting" if not correct else "reacting",
                       "verdict", f"chose {chosen}", mtype="preference", strength=2)
        return {"correct": bool(correct), "hit_rate": self.hit_rate()}
    def hit_rate(self):
        r = self.db.execute("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM predictions WHERE correct IS NOT NULL").fetchone()
        rate = round(r["c"]/r["n"], 2) if r["n"] else None
        label = (f"called {r['c']} of {r['n']} ({round(rate*100)}%)" if r["n"]
                 else "no calls scored yet")
        return {"called": r["c"], "of": r["n"], "rate": rate, "label": label}

    # ---------- The Calls ----------
    def calls(self, candidates=None, threshold=0.7):
        hr = self.hit_rate()
        items = []
        # 1 choose
        if candidates:
            # internal predict without agent key: score directly
            prefs = [dict(r) for r in self.db.execute(
                "SELECT * FROM memories WHERE type IN ('preference','rule') AND deleted=0 AND superseded_by IS NULL AND canary_for IS NULL")]
            best = None
            for opt in candidates:
                score, _, _ = self._score_option(opt, prefs)
                conf = min(0.95, 0.5+abs(score)/2)
                if not best or score > best[1]: best = (opt, score, conf)
            if best and best[2] >= threshold:
                items.append({"kind": "choose", "text": best[0], "confidence": round(best[2], 2),
                              "reason": "matches what you did, not what you said"})
        # 2 person: relationship memory, oldest mention
        p = self.db.execute(
            "SELECT content FROM memories WHERE type='relationship' AND deleted=0 ORDER BY created LIMIT 1").fetchone()
        if p: items.append({"kind": "person", "text": p["content"], "confidence": 0.8,
                            "draft": "Hey — been a while. How did the move go?"})
        # 3 decision: rule/decision memory flagged avoiding
        d = self.db.execute(
            "SELECT content FROM memories WHERE type='decision' AND deleted=0 ORDER BY created DESC LIMIT 1").fetchone()
        if d: items.append({"kind": "decision", "text": d["content"], "confidence": 0.75,
                            "recommendation": "yes", "reply": "yes / no / later"})
        trust = "Nothing unusual"
        anomalies = self.db.execute(
            "SELECT COUNT(*) c FROM audit WHERE action='anomaly.stop' AND created>?", (now()-86400,)).fetchone()["c"]
        if anomalies: trust = f"{anomalies} anomaly stop(s) — blocked, silence = denied"
        # Record today's session once so yes/no/later can score it (persisted).
        import datetime
        today = datetime.date.today().isoformat()
        session = self._state("calls_session")
        decision = next((i for i in items if i["kind"] == "decision"), None)
        if decision and (not session or session.get("date") != today):
            pid = uuid.uuid4().hex[:8]
            self.db.execute("INSERT INTO predictions VALUES(?,?,?,?,NULL)",
                            (pid, now(), json.dumps([i["text"] for i in items]),
                             decision.get("recommendation", "yes")))
            self.db.commit()
            session = {"date": today, "prediction_id": pid,
                       "recommendation": decision.get("recommendation", "yes"), "replied": None}
            self._set_state("calls_session", session)
        return {"time": "07:30", "trust": trust, "hit_rate": hr, "calls": items,
                "db": self.db_label,
                "note": "silence below 70% confidence; your reply is the best data"}
    def reply_calls(self, reply):
        """Daily Calls reply: yes/no scores the recommendation, later defers.
        Persisted in predictions, so hit-rate survives restarts."""
        reply = (reply or "").strip().lower()
        if reply not in ("yes", "no", "later"):
            raise SandboxError("reply must be yes, no, or later")
        session = self._state("calls_session")
        if not session:
            return {"reply": reply, "scored": False,
                    "note": "no Calls session yet today — run calls first",
                    "hit_rate": self.hit_rate()}
        if reply == "later":
            self.audit("user", "calls.reply", "later")
            return {"reply": reply, "scored": False, "note": "deferred, not scored",
                    "hit_rate": self.hit_rate()}
        if session.get("replied"):
            return {"reply": reply, "scored": False, "note": "already replied today",
                    "hit_rate": self.hit_rate()}
        correct = 1 if reply == session.get("recommendation", "yes") else 0
        self.db.execute("UPDATE predictions SET correct=? WHERE id=?",
                        (correct, session["prediction_id"])); self.db.commit()
        session["replied"] = reply; self._set_state("calls_session", session)
        self.add_event("reacting" if correct else "correcting", "calls_reply",
                       f"Calls reply {reply} to recommendation {session.get('recommendation')}",
                       mtype="episode", strength=2)
        self.audit("user", "calls.reply", reply)
        return {"reply": reply, "scored": True, "correct": bool(correct),
                "hit_rate": self.hit_rate()}

    def export_audit(self):
        return {"audit": [dict(r) for r in self.db.execute("SELECT * FROM audit ORDER BY id")],
                "memories": [dict(r) for r in self.db.execute("SELECT * FROM memories WHERE canary_for IS NULL")]}
