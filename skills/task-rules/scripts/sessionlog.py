"""Render claude stream-json session output.

  sessionlog.py md <jsonl> <title> <prompt|@prompt-file> [<from-line>]
                                              readable markdown transcript on stdout (stream-json or a
                                              claude transcript; <from-line> skips earlier turns)
  sessionlog.py result <jsonl>                final result text on stdout
"""
import json
import re
import sys

SECRET = re.compile(
    r"(glpat-[\w-]{10,}|xox[abprs]-[\w-]{10,}|gh[pousr]_\w{20,}|sk-[\w-]{20,}"
    r"|(?i:bearer)\s+[\w.\-]{12,}|(?i:(password|passwd|secret|token|api[_-]?key))[\"']?\s*[:=]\s*[\"']?[^\s\"',]{4,})"
)


def redact(text):
    return SECRET.sub("[REDACTED]", text)


def clip(text, n):
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    return text if len(text) <= n else text[:n] + f" … [{len(text) - n} more chars]"


def events(path, start=0):
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            if n < start:
                continue
            line = line.strip()
            if line.startswith("{"):
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def tool_result_text(block):
    content = block.get("content")
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return content if isinstance(content, str) else ""


def render(ev, md=True):
    """Yield display lines for one stream-json event."""
    kind = ev.get("type")
    if kind == "system" and ev.get("subtype") == "init":
        yield f"_session {ev.get('session_id', '?')} · cwd {ev.get('cwd', '?')} · model {ev.get('model', '?')}_" if md \
            else f"· session {ev.get('session_id', '?')} in {ev.get('cwd', '?')}"
    elif kind == "assistant":
        for block in ev.get("message", {}).get("content", []):
            if block.get("type") == "text" and block.get("text", "").strip():
                yield block["text"].strip()
            elif block.get("type") == "tool_use":
                name = block.get("name", "?")
                args = clip(block.get("input", {}), 400 if md else 160)
                yield f"**→ {name}** `{args}`" if md else f"→ {name} {args}"
    elif kind == "user":
        for block in ev.get("message", {}).get("content", []) if isinstance(ev.get("message", {}).get("content"), list) else []:
            if block.get("type") == "tool_result":
                text = clip(tool_result_text(block).strip(), 600 if md else 120)
                if text:
                    flag = " (error)" if block.get("is_error") else ""
                    yield f"<details><summary>result{flag}</summary>\n\n```\n{text}\n```\n</details>" if md else f"  ← {text.splitlines()[0] if text else ''}"
    elif kind == "result":
        cost = ev.get("total_cost_usd")
        meta = f"turns {ev.get('num_turns', '?')}, cost ${cost:.2f}" if isinstance(cost, (int, float)) else f"turns {ev.get('num_turns', '?')}"
        if md:
            yield f"## Result ({'error' if ev.get('is_error') else 'ok'}, {meta})\n\n{ev.get('result', '')}"
        else:
            yield f"■ result ({'error' if ev.get('is_error') else 'ok'}, {meta})"


def cmd_md(path, title, prompt, start=0):
    if prompt.startswith("@"):
        try:
            with open(prompt[1:], encoding="utf-8", errors="replace") as f:
                prompt = f.read().strip()
        except OSError:
            prompt = ""
    out = [f"# {title}", "", f"Prompt: `{clip(prompt, 500)}`", ""]
    for ev in events(path, start):
        for line in render(ev, md=True):
            out.extend([line, ""])
    print(redact("\n".join(out)))


def cmd_result(path):
    result = ""
    for ev in events(path):
        if ev.get("type") == "result":
            result = ev.get("result", "") or ""
    print(result)


def main(argv):
    if len(argv) >= 5 and argv[1] == "md":
        cmd_md(argv[2], argv[3], argv[4], int(argv[5]) if len(argv) > 5 else 0)
    elif len(argv) >= 3 and argv[1] == "result":
        cmd_result(argv[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv)
