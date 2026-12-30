# Views

A **view** is one HTML page for anything with shape that you would otherwise print as terminal text: a choice or a gate, a phase report, a status or an answer, a plan or a comparison. Write it as short Markdown with the typed blocks below, and the renderer gives every view the same look. The user reads it in a laptop browser, picks on the page, and the pick comes straight back to you.

## The loop

1. Write `<task-dir>/views/<name>.md`, or the phase's `REPORT.md`. Use the first screen for the verdict, the numbers, and the choice.
2. Render it with `py3 <task-rules>/scripts/report_html.py <file>.md`, then check it with `py3 <task-rules>/scripts/verify_report.py <file>.html`. Done when the check prints `VERIFIED: clean`.
3. Serve it with `py3 <task-rules>/scripts/serve.py <file>.html`. Give the printed `http://127.0.0.1:...` URL, then the file's absolute path. Serving also clears the page's old answers.
4. When the page has `options` or a `gate` block, ask the same thing through the `hitl` skill as well: one `--spec` field per options block (its `KEY` as the field key, the same option ids, the `recommended` mark), the gate as an `approval`, and the evidence links the page cites. Then run both `hitl wait --session <SESSION>` and `py3 <task-rules>/scripts/serve.py wait <file>.html` in the background, and end your turn.
   - Either wait's stdout is the user's reply in the same `KEY: id` and `note:` lines, as if they had typed it. A reply typed in the terminal counts the same.
   - When the answer came from the page or the terminal, close the chat question with `hitl resolve <id> --reply "<the reply>"`. A wait left running costs nothing.

Done when the user has the URL, and a page that asks for something has its `hitl` question posted and both waits running.

## Blocks

| Block | Lines | Renders as |
|-------|-------|------------|
| ` ```tiles ` | `value \| label`, 3–6 lines | the numbers strip; a label naming a bad state (blocking, failed, ...) turns its value red |
| ` ```rail ` | `ID \| status \| title [\| 2/3]` | the ticket rail across the top; `2/3` is a used/budget bar. Without one, the first table with `ID` and `Status` columns becomes the rail |
| ` ```options KEY ` | `id: title`, then indented lines: body text, `label: value` facts, `recommended: reason` | option tickets side by side; calling one adds `KEY: id` to the reply. Mark at most one `recommended`; nothing is pre-selected |
| ` ```gate ` | first line is the button label, then `reply: <text>`, `requires: KEY [KEY]`, `command: <full command>`, and note lines | the irreversible action. It stays locked until every `requires` key is called; calling it adds its reply line |
| ` ```evidence ` | `fact \| pointer` | the right margin, beside the contents |
| ` ```pair ` | `design.png \| build.png \| caption`, paths relative to the view | the two images side by side, embedded at full size, each linked to its full-size file; a missing file fails `verify_report.py` |
| `### D06 - title` | a unit heading | a collapsed ticket whose rail ticket and `#d06` URL open it |

A table cell that holds only a status or severity word becomes a stamp. A table with 8 or more rows gets a filter.

## The reply

The reply bar assembles the reply and shows it before sending: one `KEY: id` line per called options block, then each called gate's `reply` line, then `note: <text>` when the user wrote one. **Send to session** delivers it to `serve.py wait`, and **Copy** puts the same text on the clipboard. When the session is not listening, Send copies it and tells the user to paste it into the terminal.

Use the gate's `command` for the exact command the terminal reply would be, such as `/task-orchestrate <task-dir> approve`, so that either route reads the same.
