"""Fictional demo user seed. No real personal data. DEMO only — real profile lives in profile.py."""
DATA = [
        ("giving","fact","Product designer in Bengaluru, works on agent tooling",1),
        ("giving","rule","never show family stuff to Codex",1),
        ("giving","rule","budget cap 2000 rupees for auto purchases",1),
        ("doing","preference","prefers Archivo typography, generous spacing, minimal clean UI",1),
        ("doing","preference","avoids Inter font and corporate blue gradients",-1),
        ("doing","preference","prefers dark blue and white minimal interfaces",1),
        ("reacting","preference","love minimal dark blue clean design",1),
        ("reacting","preference","nah too close spacing feels cramped",-1),
        ("correcting","preference","no not that: headline larger, give it room to breathe",1),
        ("correcting","preference","rejects emoji in commits and code comments",-1),
        ("living","fact","usually works late night, mornings slow",1),
        ("delegating","rule","always review before sending email or spending",1),
        ("giving","relationship","Chethan mentioned Bangalore move, not talked in 5 weeks",1),
        ("giving","decision","deciding whether to apply to Figma intern role this week",1),
]
DEMO_CONTENTS = [c for _,_,c,_ in DATA]

def seed(sb):
    for layer, mtype, content, direction in DATA:
        sb.add_event(layer, "seed", content, mtype=mtype, direction=direction,
                     strength=2 if mtype == "preference" else 1, provenance="told")
    return len(DATA)
