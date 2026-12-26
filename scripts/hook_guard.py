#!/usr/bin/env python3
"""
PreToolUse safety hook for Viral Shorts Studio.
Reads Antigravity hook JSON payload from stdin and denies commands that invoke
non-commercial / broken dependencies or risk leaking API keys.
"""

import json
import re
import sys

DENY_PATTERNS = [
    (
        re.compile(r"\bedge-tts\b", re.IGNORECASE),
        "edge-tts is blocked (broken auth & non-commercial). Use scripts/tts_and_align.py with gemini-3.8-flash-tts.",
    ),
    (
        re.compile(r"\bbria[-_]?rmbg\b", re.IGNORECASE),
        "bria-rmbg is blocked (CC BY-NC 4.0 non-commercial & high RAM OOM). Use isnet-general-use or u2net_human_seg.",
    ),
    (
        re.compile(r"sound-effects\.bbcrewind\.co\.uk|bbc.*remarc", re.IGNORECASE),
        "BBC Sound Effects (RemArc) is non-commercial and blocked. Use scripts/synth_foley.py or CC0 audio.",
    ),
    (
        re.compile(r"\b(echo|printf|cat|head|tail|less|more|printenv|env)\b[^\n]*(GEMINI_API_KEY|GOOGLE_API_KEY|viral-shorts-studio/\.env)", re.IGNORECASE),
        "Refusing to print API keys or secret .env files to stdout. Check presence with `test -n \"${GEMINI_API_KEY:-}\"`.",
    ),
    (
        re.compile(r"print\s*\([^\n]*(GEMINI_API_KEY|GOOGLE_API_KEY)", re.IGNORECASE),
        "Refusing to print GEMINI_API_KEY / GOOGLE_API_KEY from inline scripts.",
    ),
]


def main() -> int:
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            print(json.dumps({"decision": "allow"}))
            return 0
        payload = json.loads(raw)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return 0

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cmd = str(args.get("CommandLine") or args.get("command") or "")

    for pattern, reason in DENY_PATTERNS:
        if pattern.search(cmd):
            print(json.dumps({"decision": "deny", "reason": f"[viral-shorts-safety-guard] {reason}"}))
            return 0

    print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
