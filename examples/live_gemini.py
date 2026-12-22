"""
Ask a cheap Gemini model about some events with SlimAgent, standard library only.

    GEMINI_API_KEY=... python examples/live_gemini.py [model]
"""

import json
import os
import sys
import urllib.request
import uuid

from slimagent import find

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


def ask_gemini(prompt: str) -> str:
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
    )
    with urllib.request.urlopen(request) as response:
        parts = json.loads(response.read())["candidates"][0]["content"]["parts"]
    return "".join(part.get("text", "") for part in parts if not part.get("thought"))


found = find(events, "Find every error event and every event slower than 2000 ms.", ask_gemini)
print(f"{found.mode}: {found.filter}\n")
for event in found.records:
    print(event)
