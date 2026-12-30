---
name: unknown-concept-research
description: Use when an unknown or company-specific term, tool, team, or workflow comes up, because guessing internal meanings produces confident wrong answers.
---

# unknown-concept-research

Treat memory as a hypothesis for any internal term. Build a sourced understanding from several source classes, because each one can miss or go stale.

## Steps

1. **Frame.** Write the term, its spelling variants (`AcmeKit`, `Acme-Kit`, `acmekit`), and the user's task context. Done when the variants and the question the answer must serve are written down.

2. **Search company knowledge.** Use the company knowledge tool your session has (enterprise search, a wiki, or docs search) before anything else.
   - A synthesis or chat mode when keywords are ambiguous; search for targeted retrieval; the full document for a promising hit.
   - Order: exact term, then variants, then contextual keywords (`go service scaffolding`, `service creation pipeline`).
   - A search with no hits proves nothing: widen the query, then fetch URLs that other docs or answers surfaced.
   - Record per document: title, URL, owner or team, last-updated date, support channel.

   With no such tool, record that and go on to code. Done when each query has a result or a recorded miss, and every document you rely on was fetched in full.

3. **Search code.** Your code-search tool, or `rg` and `git grep` in local clones, for exact names and concepts. Look for config, generated-code markers, imports, scaffolding commands, adjacent services' examples, and in-repo docs. Read a file before citing it. Done when each claim from code cites a path you read.

4. **Delegate wide research.** For sizeable questions, give each track its own subagent: company docs, code search, local workspace, platform docs. Brief: "Research `<concept>` in `<scope>`. Edit nothing. Return the definition, docs, repos, files, evidence quality, examples, and gaps, with paths and URLs." Done when every track returned and each cited source is one a track retrieved.

5. **Grade the evidence.**

   | Quality | Examples |
   |---------|----------|
   | High | current official docs, owned platform docs, source or config in active services, generated files in production repos |
   | Medium | older RFCs, architecture docs, adjacent services' examples, chat summaries with links |
   | Low | keyword hits without context, stale docs, naming-only inference |

   Call out stale docs, moved pages, failed searches, and ambiguity. Prefer current platform docs over older RFCs.

6. **Synthesize.** Answer in this shape, short:

   ```md
   ## Summary
   <1-3 sentences>

   ## Evidence
   | Source | Evidence | Quality |
   |--------|----------|---------|

   ## Confirmed
   ## Inferred (with confidence)
   ## Missing context and next checks
   ## Implications for this task
   ```

   Word each claim at its strength: "Verified from `<path>`…"; "The knowledge tool says…, not independently fetched"; "Local code suggests…, possibly an example, not the standard"; "Search found no X; that is not proof X does not exist."

   Done when every fact is labelled confirmed or inferred, every source in the table was retrieved by you or a track, and the open gaps name the check that would close each.
