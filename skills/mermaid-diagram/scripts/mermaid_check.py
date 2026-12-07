"""Check the Mermaid blocks in Markdown files for text that breaks rendering.

  mermaid_check.py <file>...    scan every ```mermaid block of each file

Prints one `SEMICOLON: <file>:<line>: <text>` line per semicolon inside a block (Mermaid reads `;` as a statement
end), one `PUNCT: <file>:<line>: <chars>: <text>` line per node label that holds punctuation outside `+ ( ) - _`,
and `BLOCKS: <count>`. Ends with `MERMAID: ok` and exit 0, or `MERMAID: fix` and exit 1.
"""
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*(\S*)")
LABEL = re.compile(r"\[([^\[\]]*)\]|\(\(([^()]*)\)\)|\{([^{}]*)\}")
ALLOWED = set("+()-_ ")


def blocks(lines):
    inside, fence = False, ""
    for n, line in enumerate(lines, 1):
        m = FENCE.match(line)
        if not inside and m and m.group(2).lower() == "mermaid":
            inside, fence = True, m.group(1)
            yield n, None
            continue
        if inside and m and m.group(1).startswith(fence[0]) and len(m.group(1)) >= len(fence) and not m.group(2):
            inside = False
            continue
        if inside:
            yield n, line


def check(path):
    problems, count = 0, 0
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    for n, line in blocks(lines):
        if line is None:
            count += 1
            continue
        text = line.strip()
        if ";" in line:
            print(f"SEMICOLON: {path}:{n}: {text}")
            problems += 1
        for m in LABEL.finditer(line):
            label = next(g for g in m.groups() if g is not None)
            bad = sorted({c for c in label if not c.isalnum() and c not in ALLOWED})
            if bad:
                print(f"PUNCT: {path}:{n}: {''.join(bad)}: {text}")
                problems += 1
    return problems, count


def main(argv):
    if not argv:
        print(__doc__.strip())
        return 2
    problems, count = 0, 0
    for f in argv:
        if not Path(f).is_file():
            print(f"MISSING: {f}")
            problems += 1
            continue
        p, c = check(f)
        problems += p
        count += c
    print(f"BLOCKS: {count}")
    print("MERMAID: fix" if problems else "MERMAID: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
