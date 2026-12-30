---
name: mermaid-diagram
description: Use when creating, reviewing, or editing a Mermaid diagram, because large or invalid diagrams fail to render or to explain. Keeps diagrams small and valid.
---

# mermaid-diagram

A diagram shows structure, order, ownership, or dependency at a glance. Detail belongs in the prose right below it.

## Shape

- Answer one stated question per diagram. Leave the diagram out when prose or a small table is clearer.
- Use the fewest nodes or participants that still carry the point; normally six at most.
- Give each node or message one idea, in 1–5 words, using plain component or business names instead of code. A request that explicitly asks for function names, branch-level detail, or source citations overrides this.
- `flowchart TD` for dependencies, boundaries, and compact data flow. `sequenceDiagram` only when the order of calls is the point. Use a component flowchart when ownership matters more than order.

## Text that renders

- Visible text uses letters, digits, and spaces. Use `+ ( ) - _` sparingly. No other punctuation: no colon, semicolon, comma, period, slash, backslash, braces, brackets, angle brackets, quotes, backticks, ampersand, pipe, question mark, exclamation mark, or equals sign. Grammar delimiters, such as the colon after a sequence arrow, are allowed, but the visible message after them stays plain.
- **No semicolon anywhere inside a Mermaid block**, including notes, `alt`/`loop` labels, and HTML entities such as `&gt;`. Mermaid treats `;` as a statement end and drops or breaks what follows. Split the text into two lines, or rephrase.
- Flowcharts: short stable IDs (`A`, `API`), one short label per node, unlabeled arrows, no subgraphs unless the grouping is the point, no styling, classes, init blocks, HTML, or multiline labels.
- Sequences: short participant aliases, verb-led messages with one action each, and no notes, activations, loops, or alt blocks unless the decision needs them.

```mermaid
flowchart TD
    A[SDK change] --> B[API change]
    C[Task lookup] --> B
    B --> D[Stage check]
```

## Prose after it

Right after the diagram, explain what it leaves out: validation and authorization, the source of truth and ownership, error and retry behaviour, repo boundaries, exceptional paths, and why each dependency exists. Explain the decisions; don't repeat the diagram line by line.

## Check

Before saving, every item holds:
- the type fits the question;
- visible text is short and has no punctuation;
- no node carries two clauses or a code expression;
- the prose covers the omitted detail;
- removing any node would lose meaning;
- there is one statement per line, with conventional indentation;
- `py3 <mermaid-diagram>/scripts/mermaid_check.py <file>...` prints `MERMAID: ok` (`<mermaid-diagram>` is this skill's base directory; `py3` is `py -3` on Windows, `python3` elsewhere).

If the syntax is uncertain, simplify the diagram; don't escape, quote, or add HTML.
