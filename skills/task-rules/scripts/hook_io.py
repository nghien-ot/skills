"""Hook plumbing that needs no shell utilities, so a hook runs the same on Linux, macOS, and Windows.

  hook_io.py save <file>   write the hook's stdin payload to <file> atomically
"""
import os
import sys


def main(argv):
    if len(argv) != 2 or argv[0] != "save":
        sys.stderr.write(__doc__)
        return 2
    data = sys.stdin.buffer.read()
    target = argv[1]
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, target)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
