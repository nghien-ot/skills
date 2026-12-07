"""The context a session carried on its last call, read from its transcript.

  child_context.py <transcript.jsonl>

Prints the token count of the last assistant call that reported usage: fresh input plus cache reads
plus cache writes. That is the size of the window the session is now sending on every call, so it is
the number a reset threshold is compared against.

`SessionStart` is the only hook event that hands you this number directly, and it does so once per
session. Everything else has the transcript path, so the arithmetic is done here instead: `Stop` and
`PreToolUse` payloads carry `transcript_path` and no token count at all.

Prints `0` when the transcript is missing or has no usage yet, so a caller can compare it without
guarding the empty case.
"""
import json
import sys


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    last = 0
    try:
        with open(argv[0], encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"usage"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                usage = (rec.get("message") or {}).get("usage")
                if not usage:
                    continue
                total = ((usage.get("input_tokens") or 0)
                         + (usage.get("cache_read_input_tokens") or 0)
                         + (usage.get("cache_creation_input_tokens") or 0))
                if total:
                    last = total
    except OSError:
        pass
    print(last)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
