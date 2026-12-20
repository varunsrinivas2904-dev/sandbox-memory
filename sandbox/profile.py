"""Varun's real playbook seed. Generic/public-safe: no client names,
no contact details, no secrets. Idempotent; migrates demo seed out."""
from .seed import seed as _demo_seed  # noqa: F401  (demo stays separate)
from .seed import DEMO_CONTENTS

REAL_PROFILE = [
    ("giving", "fact", "Product designer building agent tooling and a portfolio of mini tools", 1),
    ("doing", "preference", "prefers Archivo typography, generous spacing, minimal clean UI, real interface elements", 1),
    ("doing", "preference", "prefers dark blue and white minimal interfaces", 1),
    ("doing", "preference", "avoids Inter font and corporate blue gradients", -1),
    ("doing", "preference", "Inter is banned permanently, never use Inter in design work", -1),
    ("reacting", "preference", "love minimal dark blue clean design", 1),
    ("reacting", "preference", "nah too close spacing feels cramped", -1),
    ("correcting", "preference", "no screenshots unasked, verify by census bounds content and read-back", 1),
    ("correcting", "preference", "plain words, elaborate with the why and mechanism, no rocket science terminology", 1),
    ("correcting", "preference", "never invent metrics quotes findings or status", 1),
    ("giving", "rule", "do nothing unless prompted, no proactive builds or follow-ups", 1),
    ("giving", "rule", "stop means stop, halt immediately and wait for a new prompt", 1),
    ("giving", "rule", "acknowledge first and wait when asked to acknowledge", 1),
    ("delegating", "rule", "agents investigate and prepare, humans authorise consequential writes, human gate decides", 1),
    ("delegating", "rule", "always review before publishing sending or spending", 1),
    ("giving", "rule", "publish only on explicit word after checking unpublished draft changes", 1),
    ("doing", "preference", "senior taste, reference-first, Pango Linear Vercel style motion", 1),
    ("doing", "preference", "node-based workflows for address conflicts, Pine versus Pike, confidence is not permission", 1),
    ("giving", "fact", "Ops case study: agentic node editor reconciling address discrepancies across three sources", 1),
    ("giving", "fact", "job hunt: product design intern roles globally, early-stage close-knit teams, finding my people", 1),
    ("doing", "preference", "animate within screens, every click a visible state change, no gallery of pretty screens", 1),
    ("correcting", "preference", "one step at a time for setup on my machine, label folder and file", 1),
    ("giving", "decision", "deciding which portfolio project to perfect next", 1),
]

def setup_real(sb):
    """First-run real setup. Safe to run every launch: seeds once,
    removes known demo-seed rows from a real db, never duplicates."""
    if sb._state("real_profile_seeded"):
        return {"already": True, "seeded": 0, "removed_demo": 0}
    removed_demo = 0
    for content in DEMO_CONTENTS:
        cur = sb.db.execute(
            "UPDATE memories SET deleted=1 WHERE content=? AND deleted=0", (content,))
        removed_demo += cur.rowcount
    sb.db.commit()
    existing = {r[0] for r in sb.db.execute(
        "SELECT content FROM memories WHERE deleted=0")}
    n = 0
    for layer, mtype, content, direction in REAL_PROFILE:
        if content in existing:
            continue
        sb.add_event(layer, "profile", content, mtype=mtype, direction=direction,
                     strength=2 if mtype == "preference" else 1, provenance="told")
        n += 1
    sb._set_state("real_profile_seeded", True)
    sb.audit("user", "setup.real", f"seeded={n} removed_demo={removed_demo}")
    return {"already": False, "seeded": n, "removed_demo": removed_demo}
