---
name: The Pass
description: Task views as a kitchen pass. Units and choices are paper tickets hung on a steel rail; the engineer calls one and it is stamped.
colors:
  steel: "#d6d9dd"
  steel-hi: "#e6e8eb"
  steel-lo: "#c9cdd2"
  bar: "#a9aeb4"
  clip: "#8a8f95"
  rule: "#b4b9bf"
  paper: "#fbfaf6"
  paper-2: "#f1f0eb"
  ink: "#17181a"
  ink-2: "#393c41"
  ink-3: "#4c5056"
  red: "#cf2a1f"
  green: "#2b7549"
typography:
  display: '"Avenir Next Condensed","Roboto Condensed","Arial Narrow",system-ui,sans-serif'
  body: 'system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif'
  mono: 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
rounded:
  stamp: 2px
  sheet: 3px
spacing:
  gutter: 32px
  gutter-narrow: 16px
  column-gap: 48px
  sheet-max: 1360px
  content-max: 1040px
  margin-column: 280px
---

# The Pass

## Overview

Operate-mode task views rendered by `../scripts/report_html.py` from Markdown (blocks in `../VIEWS.md`). The world is the pass at service: a brushed-steel ground, a 6px steel bar across the top, thermal-paper tickets clipped to it, two-colour printer ink. Every unit and every choice is a ticket; calling one stamps it. One renderer, one look, for gates, options, reports, and status.

Hard constraints:

- One self-contained HTML file: inline CSS and JS, no network loads. Fonts are therefore a local condensed stack, never a webfont.
- Nothing is pre-selected. The recommendation is printed, never chosen for the user.
- Red is reserved for blocking/blocked state and the recommendation rule.
- The stamp is the one designed motion, and all motion stops under `prefers-reduced-motion`.
- Light and dark, following the system and a remembered toggle on the rail. Prints legibly (rail, reply bar, buttons, TOC hidden).

## Colors

Two inks on paper over steel. Neutrals are tinted from the steel.

- **Steel** (`steel`, `steel-hi`, `steel-lo`): the page ground and the rail gradient. `bar` is the rail bar and budget track; `clip` is the ticket clip.
- **Paper** (`paper`, `paper-2`): every surface that carries content (tickets, tables, units, options, code). `paper-2` is the spent or secondary sheet: done tickets, table headers, uncalled options once a call is made.
- **Ink** (`ink`, `ink-2`, `ink-3`): text in three weights of emphasis. `ink` also fills primary buttons and the stamp.
- **Red** `#cf2a1f`: blocked tickets (border plus 3px foot), blocking/blocked chips and tile values, and the recommendation line. Nothing else.
- **Green** `#2b7549`: done and approved status words only.
- **Dark** (`html.dark`): the pass after service. Steel `#1b1d20` / `#25282c` / `#16181a`, bar `#4a4f56`, clip `#767c84`, rule `#50555c`, paper `#24262a` / `#1f2124`, ink `#eceae4` / `#cfd1d4` / `#a9adb3`, red `#ff7b6f`, green `#6cc896`. Same two inks, lifted.

Status is never colour alone: the word always stays in the chip or ticket.

## Typography

Condensed display for identifiers and headings, system sans for reading, tabular numerals everywhere (`font-variant-numeric: tabular-nums` on body).

| Role | Face | Size / line | Weight |
|------|------|-------------|--------|
| h1 | display | 40/1.08 (30 under 640px) | 600 |
| h2 | display, 1px rule below | 27/1.15 | 600 |
| h3 | display | 21/1.2 | 600 |
| h4 / option title | display | 17-19/1.2 | 600 |
| Option key | display | 28/1 | 700 |
| Ticket / unit ID, evidence number | display | 18 | 700 / 600 |
| Body | body | 15/1.55, measure 76ch | 400 |
| Table, option body | body | 14 | 400 |
| Small caps label (th, status, chip, margin heading) | body, uppercase, tracking .06-.08em | 11.5-12 | 600 |
| Code | mono | 13/1.4 | 400 |

## Elevation and shape

- Rules, not boxes: 1px `rule` lines separate everything. Dashed rules mark a change of kind (the gate, `hr`).
- Radius 3px on sheets and buttons, 2px on chips and the stamp.
- One soft shadow token (`--shadow`), used at rest as `0 1px 2px` on hung tickets and raised only by interaction (ticket `0 6px 14px`, option `0 12px 26px`). The reply bar casts upward.

## Components

- **Rail**: sticky header, steel gradient, a 6px `bar` at 12px from the top. Tickets are 184px (160px narrow), top edge clipped by an 8px `clip` tab, no top border. A ticket shows ID, status word, title, optional round budget (`Round 2/3` with an ink fill). Done tickets go `paper-2` with a green status; blocked ones get a red border and foot. The theme toggle sits at the rail's end. The rail auto-scrolls to the first blocked ticket.
- **Numbers strip** (`tiles`): a ruled band of display values with small labels, divided by 1px verticals. A label naming a blocking state turns its value red. Not cards.
- **Unit** (`### D06 - title`): a collapsed paper `details` with the display ID; plus/minus drawn from two 1.5px bars. `#d06` in the URL opens it.
- **Chip**: outlined uppercase status word. Green for done-family, red outline for blocked, red fill for critical/blocking, ink for high, neutral otherwise. `running` carries a dot.
- **Option tickets**: auto-fit grid (min 240px), paper sheets with display key, title, body, `label: value` meta, the red-ruled "Recommended:" line, and a "Call it" button with the literal reply it will send.
- **Gate**: set apart on a dashed rule, an outlined 2px-border button, disabled until every `requires` key is called; filled ink once called.
- **Evidence margin**: 280px right column, sticky; fact over pointer on 1px rules, leading numbers in display. Collapses below the content under 1000px.
- **Reply bar**: fixed bottom, `steel-hi`; shows the assembled reply in mono before sending, an optional note field, ghost **Copy** and filled **Send to session**, and a live status line.
- **Tables**: paper box, uppercase small headers on `paper-2`, row hover `paper-2`; 8+ rows add a filter box.

## Interaction and motion

- Focus or hover lifts a ticket (rail ticket +3px down, option -5px up) with `.18s cubic-bezier(.2,.7,.2,1)`; the other options dim to .62.
- Calling an option stamps it: a "CALLED" display stamp, 2px ink border, rotated -6deg, landing from scale 1.6 in .22s. This is the one keyframe animation. Uncalled siblings drop to `paper-2` and `ink-3`.
- Clicking a called option uncalls it. Nothing starts called.
- `prefers-reduced-motion: reduce` removes every transition and animation; the stamp still appears, unanimated.
- Focus ring: 2px solid ink, 2px offset.

## Do and don't

- Do put the verdict, numbers, and the choice in the first viewport; collapse detail into units, never delete it.
- Do keep one fact per cell with its pointer in the evidence margin.
- Do keep red to blocking and the recommendation; use the word, not the colour, to carry status.
- Don't pre-select an option or the gate.
- Don't load fonts, scripts, or images from the network.
- Don't add stacked metric cards or hero tiles; numbers live in the ruled strip.
