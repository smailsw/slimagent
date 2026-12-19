"""Offline tour of SlimAgent: no API key needed.  Run: python examples/quickstart.py"""

import json
import uuid

from slimagent import pack

users = [
    {"uuid": str(uuid.uuid4()), "name": "Ana Silva", "status": "active", "plan": "pro"},
    {"uuid": str(uuid.uuid4()), "name": "Omar Haddad", "status": "suspended", "plan": "pro"},
    {"uuid": str(uuid.uuid4()), "name": "Li Chen", "status": "suspended", "plan": "free"},
    {"uuid": str(uuid.uuid4()), "name": "Sara Muller", "status": "suspended", "plan": "pro"},
]

ctx = pack(users, name="User")
task = "Find all suspended users on the pro plan."
prompt = f"{task}\n{ctx.output_instructions(include_reason=True)}\n\n{ctx.prompt}"

print("── Prompt sent to the sub-agent ──────────────────────")
print(prompt)
pretty = json.dumps(users, indent=2)
print(f"\nformat: {ctx.dialect}   {len(ctx.prompt)} chars vs {len(pretty)} as pretty JSON")

# What a cheap model typically answers (messy formatting is fine):
llm_reply = "Here are the matches:\n- 2: suspended, pro plan\n- 4: suspended, pro plan"

print("\n── Rehydrated records ────────────────────────────────")
for record in ctx.rehydrate(llm_reply):
    print(record)
