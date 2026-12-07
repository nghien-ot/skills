"""PreToolUse hook: an image is read by a vision subagent, never the session's own context.

  image_guard.py            (reads the hook payload on stdin)

Exit 0 to allow, exit 2 to deny with the reason on stderr. A direct image read is denied and handed to a
`task-image-reader` subagent, so the image never rides along on every later call of the main session. A
subagent (payload `agent_id`) reads the image itself. Allowed: non-image reads and subagent reads.
"""
import json
import sys

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if payload.get("agent_id"):
        return 0
    if payload.get("tool_name") != "Read":
        return 0
    path = (payload.get("tool_input") or {}).get("file_path") or ""
    if not path.lower().endswith(IMAGE_EXT):
        return 0
    print(
        f"An image is read by a vision subagent, never this session's context, so it never rides along on "
        f"every later call. Spawn one `task-image-reader` subagent that reads {path} and answers your exact "
        f"question (the state shown, the exact visible text, whether a value or a devtools panel is in frame), "
        f"and use its reply.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
