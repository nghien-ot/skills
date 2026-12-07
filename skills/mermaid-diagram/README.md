# mermaid-diagram

Writes Mermaid diagrams that stay small and always render: short plain labels, no punctuation that breaks the parser (above all no `;`), and the detail in the prose under the diagram.

## What it does

- One question per diagram, normally six nodes at most, 1–5 word labels.
- `flowchart TD` for structure and dependency, `sequenceDiagram` only when call order is the point.
- A pre-save check, including `scripts/mermaid_check.py`, which finds semicolons and banned punctuation inside Mermaid blocks on any OS.

The task pipeline uses it for diagrams in phase reports.

## Install

```sh
npx skills add nghien-ot/skills --skill mermaid-diagram -g
```
