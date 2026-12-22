"""Offline tour of SlimAgent: no API key needed.  Run: python examples/quickstart.py"""

import uuid

import slimagent

users = [
    {"uuid": str(uuid.uuid4()), "name": "Ana Silva", "status": "active", "plan": "pro"},
    {"uuid": str(uuid.uuid4()), "name": "Omar Haddad", "status": "suspended", "plan": "pro"},
    {"uuid": str(uuid.uuid4()), "name": "Li Chen", "status": "suspended", "plan": "free"},
    {"uuid": str(uuid.uuid4()), "name": "Yuki Sato", "status": "active", "plan": "free"},
]


def fake_model(prompt: str) -> str:
    """Stands in for a real model: prints what it was sent and gives a canned reply."""
    print(prompt, end="\n\n")
    if "You cannot see" not in prompt:
        reply = "4"
    elif "suspended" in prompt.splitlines()[0]:
        reply = 'r["status"] == "suspended" and r["plan"] == "pro"'
    else:
        reply = "READ"
    print(f"--- model replies: {reply}\n")
    return reply


for question in ("Which suspended users are on the pro plan?", "Who has a Japanese first name?"):
    found = slimagent.find(users, question, fake_model)
    print(f"--- found by {found.mode}: {found.records}\n")
