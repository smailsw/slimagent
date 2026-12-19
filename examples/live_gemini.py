"""
Delegate a filter to a cheap Gemini model with SlimAgent, standard library only.

    GEMINI_API_KEY=... python examples/live_gemini.py [model]
"""

import json
import os
import sys
import urllib.request
import uuid

from slimagent import pack

MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemini-3.5-flash-lite"

events = [
    {"id": str(uuid.uuid4()), "level": level, "service": service, "latency_ms": latency}
    for level, service, latency in [
        ("info", "auth", 120),
        ("error", "payments", 340),
        ("warn", "search", 2600),
        ("info", "payments", 95),
        ("error", "auth", 2100),
    ]
]

ctx = pack(events)
task = "Find every error event and every event slower than 2000 ms."
prompt = f"{task}\n{ctx.output_instructions()}\n\n{ctx.prompt}"

request = urllib.request.Request(
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
    data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
    headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
)
with urllib.request.urlopen(request) as response:
    data = json.loads(response.read())

reply = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"] if not p.get("thought"))
usage = data.get("usageMetadata", {})

print(f"prompt tokens: {usage.get('promptTokenCount')}   reply tokens: {usage.get('candidatesTokenCount')}")
print(f"model replied: {reply.strip()!r}\n")
for event in ctx.rehydrate(reply):
    print(event)
