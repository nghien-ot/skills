"""An image is read by a vision subagent, never the session's own context.

  look.py <image>... -q "<question>"   print the prompt to hand to a `task-image-reader` subagent

A direct image read is denied by image_guard.py, so the image never rides along on every later call. Ask the
decision you need (the state shown, the exact visible text, whether a value or a panel is in frame), not a
description. The subagent's reply is the answer.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import die, posix, usage


def main(argv):
    images, question, i = [], "", 0
    while i < len(argv):
        if argv[i] == "-q":
            question = argv[i + 1] if i + 1 < len(argv) else ""
            i += 2
        else:
            images.append(argv[i])
            i += 1
    if not images or not question:
        usage(__doc__)
    for img in images:
        if not os.path.isfile(img):
            die(f"no such image: {img}")
    print("NEXT: an image is read by a vision subagent, never this session's context. Spawn one "
          "task-image-reader subagent with this prompt, and use its reply as the answer:")
    print()
    print("Read each of these images: " + " ".join(posix(os.path.abspath(p)) for p in images))
    print("Answer only from what is visible, and quote visible text exactly.")
    print(f"Question: {question}")


if __name__ == "__main__":
    main(sys.argv[1:])
