"""Word cap for a loop document: a review, test, MR, ledger, or handoff file a loop step feeds to the next session.

  loopdoc.py <file> ...    prints "FILE: <path> <n> words ok|over cap" for each file, then CAP and OVER

Counts the words before the first `## Response`, `## Verdict`, or `VERDICT:` line, headings excluded.
Exit codes: 0 every file is within the cap, 1 one is over it or unreadable, 2 usage.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tasklib import kv, usage

CAP = 250
END = re.compile(r"^(?:##\s+(?:Response|Verdict)\b.*|VERDICT:.*)$", re.M)
HEADING = re.compile(r"^#")


def counted(text):
    found = END.search(text)
    body = text[: found.start()] if found else text
    return [line for line in body.splitlines() if not HEADING.match(line)]


def main(argv):
    if not argv:
        usage(__doc__)
    over = 0
    for path in argv:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"FILE: {path} UNREADABLE ({getattr(exc, 'strerror', None) or 'not UTF-8'})")
            over += 1
            continue
        words = len(" ".join(counted(text)).split())
        if words > CAP:
            over += 1
        print(f"FILE: {path} {words} words {'over cap' if words > CAP else 'ok'}")
    kv("CAP", CAP)
    kv("OVER", over)
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
