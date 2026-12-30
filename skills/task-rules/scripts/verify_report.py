"""Mechanical checks for a rendered REPORT.html. Exit 1 with one line per problem; exit 0 when clean.

  verify_report.py <REPORT.html>

  dup-id        an id attribute used more than once
  broken-href   href="#x" with no element id="x"
  raw-markdown  Markdown syntax left in visible text (backticks, **, a table pipe row), which means
                the HTML was written by hand instead of rendered with report_html.py
  external      a <script>, <link>, or <img> that loads from the network (the report must be self-contained)
  prose-budget  prose over 40% of visible words, or a median paragraph over 30 words (REPORTS.md "Writing rules")
  long-paragraph  a paragraph over 60 words outside <details>
  paragraph-run   more than 3 paragraphs in a row with no table, list, diagram, heading, or tiles between them

  unrendered-diagram  a Mermaid block left as source: re-render with report_html.py, fixing the diagram's syntax
  missing-image       a ```pair side whose image file was not found when the page was rendered

It always prints a PROSE: line with the measured numbers.
"""
import re
import statistics
import sys
from html.parser import HTMLParser

BLOCKS = {"table", "ul", "ol", "pre", "figure", "blockquote", "details", "h1", "h2", "h3", "h4", "div", "hr"}


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.hrefs, self.problems, self.stack = {}, [], [], []
        self.total = 0
        self.pars = []  # (words, inside <details>, line)
        self.cur = None  # [words, inside details, line] of the open <p>
        self.run = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        line = self.getpos()[0]
        if "id" in a:
            self.ids.setdefault(a["id"], []).append(line)
        if tag == "a" and a.get("href", "").startswith("#") and len(a["href"]) > 1:
            self.hrefs.append((a["href"][1:], line))
        src = a.get("src") or (a.get("href") if tag == "link" else None)
        if tag in ("script", "link", "img") and src and re.match(r"^(https?:)?//", src):
            self.problems.append(f"external line {line}: <{tag}> {src}")
        if tag == "pre" and "mermaid-src" in a.get("class", ""):
            self.problems.append(f"unrendered-diagram line {line}: Mermaid left as source; re-render with report_html.py")
        if tag == "div" and "missing" in a.get("class", "").split():
            self.problems.append(f"missing-image line {line}: a pair image was not found at render time")
        if tag == "p":
            self.run += 1
            if self.run == 4:
                self.problems.append(f"paragraph-run line {line}: more than 3 paragraphs in a row")
            self.cur = [0, "details" in self.stack, line]
        elif tag in BLOCKS:
            self.run = 0
        if tag not in ("br", "img", "meta", "link", "input", "hr"):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "p" and self.cur:
            self.pars.append(tuple(self.cur))
            self.cur = None
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        if not any(t in ("script", "style", "nav", "button") for t in self.stack):
            n = len(data.split())
            self.total += n
            if self.cur is not None:
                self.cur[0] += n
        if any(t in ("script", "style", "code", "pre") for t in self.stack):
            return
        line = self.getpos()[0]
        if re.search(r"`[^`\s][^`]*`|\*\*\S|^\s*\|.*\|\s*$", data, re.M):
            self.problems.append(f"raw-markdown line {line}: {data.strip()[:70]!r}")


def main(path):
    s = Scan()
    s.feed(open(path, encoding="utf-8").read())
    p = list(s.problems)
    p += [f"dup-id {i}: lines {ls}" for i, ls in s.ids.items() if len(ls) > 1]
    p += [f"broken-href line {ln}: #{h}" for h, ln in s.hrefs if h not in s.ids]
    prose = sum(w for w, _, _ in s.pars)
    pct = round(100 * prose / s.total) if s.total else 0
    med = statistics.median([w for w, _, _ in s.pars]) if s.pars else 0
    print(f"PROSE: {pct}% of {s.total} words, median paragraph {med:g} words, {len(s.pars)} paragraphs")
    if pct > 40:
        p.append(f"prose-budget: {pct}% prose, limit 40%")
    if med > 30:
        p.append(f"prose-budget: median paragraph {med:g} words, limit 30")
    p += [f"long-paragraph line {ln}: {w} words" for w, inside, ln in s.pars if w > 60 and not inside]
    for line in p:
        print(line)
    if not p:
        print("VERIFIED: clean")
    return 1 if p else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
