"""Render a task view (a phase REPORT.md, a gate, a set of options, a status) to one self-contained HTML page.

  report_html.py <VIEW.md> [<VIEW.html>]     default output: the .html next to the input

Stdlib only; the page loads nothing from the network. Covers the Markdown the views use: headings (each gets
a stable id; a unit heading such as "### D06 - title" gets id "d06"), paragraphs, nested lists, task boxes,
tables, fenced code, blockquotes, <details> passthrough, inline code, bold, italic, and links. Mermaid blocks
become inline SVG through the Mermaid CLI (`mmdc`, else `npx @mermaid-js/mermaid-cli` on a local Chrome,
Chromium, or Edge: TASK_BROWSER or PUPPETEER_EXECUTABLE_PATH names one, else the usual install paths per OS); a block that fails to render stays as labelled source, which verify_report.py fails.

Layout (see VIEWS.md):
  - a steel rail across the top holds one ticket per unit, from a ```rail block ("ID | status | title [| 2/3]")
    or, without one, from the first table with ID and Status columns; a ticket links to its unit block
  - a "### D06 - title" unit heading becomes a collapsed ticket <details id="d06">; the URL #d06 opens it
  - a table cell holding only a status or severity word (done, blocked, high, ...) becomes a stamp
  - a ```tiles block ("value | label" per line) becomes a ruled numbers strip
  - an ```options <KEY> block becomes option tickets the user calls; a ```gate block is the irreversible action,
    locked until the options it requires are called; the reply bar at the bottom sends the assembled reply to
    the waiting session (serve.py) and copies it
  - a ```pair block ("design.png | build.png | caption" per line, paths relative to the input) becomes the two
    images side by side, embedded as data: URIs, each linked to its full-size original
  - an ```evidence block ("fact | pointer" per line) hangs in the right margin beside the contents
  - a table with 8 or more body rows gets a filter box; a light / dark toggle (remembered) sits on the rail
"""
import base64
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import find_browser

MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
SOURCE_DIR = Path(".")


def side(name, label):
    path = SOURCE_DIR / name
    mime = MIME.get(path.suffix.lower())
    if not (mime and path.is_file()):
        return f'<div class="side missing">{label}: missing <code>{html.escape(name or "no path")}</code></div>'
    uri = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()
    return (f'<div class="side"><a href="{html.escape(path.resolve().as_uri())}">'
            f'<img src="{uri}" alt="{label}"></a><span>{label}</span></div>')


def pairs(raw):
    out = []
    for ln in raw.splitlines():
        if not ln.strip():
            continue
        design, build, caption = ([c.strip() for c in ln.split("|", 2)] + ["", ""])[:3]
        out.append(f'<figure class="pair">{side(design, "design")}{side(build, "build")}'
                   f"<figcaption>{inline(caption)}</figcaption></figure>")
    return "\n".join(out)


def mmdc_command():
    mmdc = shutil.which("mmdc")
    if mmdc:
        return [mmdc]
    if shutil.which("npx"):
        return ["npx", "-y", "-p", "@mermaid-js/mermaid-cli", "mmdc"]
    return None


def mmdc_env():
    env = dict(os.environ)
    if "PUPPETEER_EXECUTABLE_PATH" not in env:
        browser = find_browser()
        if browser:
            env["PUPPETEER_EXECUTABLE_PATH"] = browser
    return env


def mermaid_svg(source):
    """Inline SVG for a Mermaid block via mmdc (or npx mermaid-cli, on a local Chromium-family browser).

    Returns None when neither runs or the diagram fails to render; the caller keeps the source and
    verify_report.py fails the page.
    """
    command = mmdc_command()
    if not command:
        return None
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d, "d.mmd"), Path(d, "d.svg")
        src.write_text(source, encoding="utf-8")
        try:
            done = subprocess.run(command + ["-i", str(src), "-o", str(out), "-b", "transparent"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=mmdc_env())
            if done.returncode != 0 or not out.exists():
                print(f"WARN: mermaid render failed: {done.stderr.strip().splitlines()[:3]}", file=sys.stderr)
                return None
            svg = out.read_text(encoding="utf-8")
            return svg[svg.find("<svg"):] if "<svg" in svg else None
        except (subprocess.SubprocessError, OSError) as error:
            print(f"WARN: mermaid render failed: {error}", file=sys.stderr)
            return None


CSS = """
:root{color-scheme:light;--steel:#d6d9dd;--steel-hi:#e6e8eb;--steel-lo:#c9cdd2;--bar:#a9aeb4;--clip:#8a8f95;
--rule:#b4b9bf;--paper:#fbfaf6;--paper-2:#f1f0eb;--ink:#17181a;--ink-2:#393c41;--ink-3:#4c5056;--red:#cf2a1f;
--green:#2b7549;--shadow:rgba(23,24,26,.14);
--disp:"Avenir Next Condensed","Roboto Condensed","Arial Narrow",system-ui,sans-serif;
--body:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
html.dark{color-scheme:dark;--steel:#1b1d20;--steel-hi:#25282c;--steel-lo:#16181a;--bar:#4a4f56;--clip:#767c84;
--rule:#50555c;--paper:#24262a;--paper-2:#1f2124;--ink:#eceae4;--ink-2:#cfd1d4;--ink-3:#a9adb3;--red:#ff7b6f;
--green:#6cc896;--shadow:rgba(0,0,0,.45)}
*{box-sizing:border-box}
html{scrollbar-color:var(--bar) var(--steel)}
body{margin:0;background:var(--steel);color:var(--ink);font:15px/1.55 var(--body);font-variant-numeric:tabular-nums;
-webkit-font-smoothing:antialiased;padding-bottom:84px}
::selection{background:var(--ink);color:var(--paper)}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
a{color:var(--ink);text-decoration-color:var(--ink-3);text-underline-offset:2px}
a:hover{text-decoration-color:var(--red)}
code{font:13px/1.4 var(--mono);background:var(--paper-2);border:1px solid var(--rule);padding:0 .3em;border-radius:3px}
pre{background:var(--paper);border:1px solid var(--rule);padding:12px 14px;border-radius:3px;overflow:auto}
pre code{background:none;border:0;padding:0}
.rail{position:sticky;top:0;z-index:5;background:linear-gradient(var(--steel-hi),var(--steel-lo));
border-bottom:1px solid var(--rule)}
.rail::before{content:"";position:absolute;left:0;right:0;top:12px;height:6px;background:var(--bar);
box-shadow:inset 0 1px 0 rgba(0,0,0,.18),inset 0 -1px 0 rgba(255,255,255,.25)}
.rail-in{position:relative;display:flex;align-items:flex-start;gap:12px;padding:0 32px;min-height:48px;overflow-x:auto}
.tk{position:relative;flex:none;width:184px;margin:15px 0 12px;padding:10px 12px 9px;background:var(--paper);
border:1px solid var(--rule);border-top:0;border-radius:0 0 3px 3px;box-shadow:0 1px 2px var(--shadow);
color:var(--ink);text-decoration:none;transition:transform .18s cubic-bezier(.2,.7,.2,1),box-shadow .18s}
.tk::before{content:"";position:absolute;top:-4px;left:50%;width:28px;height:8px;margin-left:-14px;
background:var(--clip);border-radius:2px}
a.tk:hover,a.tk:focus-visible{transform:translateY(3px);box-shadow:0 6px 14px var(--shadow)}
.tk .row{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.tk .id{font:700 18px/1.1 var(--disp)}
.tk .st{font-size:11.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3)}
.tk .t{font-size:13px;color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:2px}
.tk.done{background:var(--paper-2)}.tk.done .st{color:var(--green)}
.tk.blocked{border-color:var(--red)}.tk.blocked .st{color:var(--red)}
.tk.blocked::after{content:"";position:absolute;left:-1px;right:-1px;bottom:-1px;height:3px;background:var(--red)}
.bud{display:flex;align-items:center;gap:6px;margin-top:6px;font-size:11.5px;color:var(--ink-3)}
.bud i{flex:1;height:3px;background:var(--bar);position:relative}
.bud b{position:absolute;left:0;top:0;bottom:0;background:var(--ink)}
.theme{position:sticky;right:0;margin:14px 0 0 auto;flex:none;display:flex;border:1px solid var(--rule);
border-radius:3px;overflow:hidden;background:var(--paper)}
.theme button{border:0;background:none;padding:6px 12px;font:500 12.5px var(--body);color:var(--ink-3);cursor:pointer}
.theme button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
.sheet{max-width:1360px;margin:0 auto;padding:22px 32px 40px;display:grid;grid-template-columns:minmax(0,1fr);gap:0 48px}
.sheet.margin{grid-template-columns:minmax(0,1fr) 280px}
.content{min-width:0;max-width:1040px}
h1{font:600 40px/1.08 var(--disp);margin:4px 0 10px;letter-spacing:-.005em;text-wrap:balance}
h1+p{margin-top:0;color:var(--ink-3);font-size:14px}
h2{font:600 27px/1.15 var(--disp);margin:44px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--rule)}
h3{font:600 21px/1.2 var(--disp);margin:32px 0 10px}
h4{font:600 17px/1.25 var(--disp);margin:24px 0 8px}
.strip+h2,.strip+h3{margin-top:26px}
h1 code,h2 code,h3 code,h4 code{font-size:.75em;background:none;border:0;padding:0}
h2 a.anchor,h3 a.anchor,summary a.anchor{opacity:0;margin-left:.3em;text-decoration:none;color:var(--ink-3)}
h2:hover a.anchor,h3:hover a.anchor,summary:hover a.anchor{opacity:1}
p,li{max-width:76ch}
blockquote{margin:1em 0;padding:.2em 0 .2em 1em;border-left:1px solid var(--ink-3);color:var(--ink-2)}
hr{border:0;border-top:1px dashed var(--rule);margin:2em 0}
.strip{display:flex;flex-wrap:wrap;margin:16px 0 20px;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
.strip div{padding:8px 22px 8px 0;margin-right:22px;border-right:1px solid var(--rule);font-size:13px;color:var(--ink-3)}
.strip div:last-child{border-right:0}
.strip b{font:600 22px/1 var(--disp);color:var(--ink);margin-right:6px}
.strip .hot b{color:var(--red)}
.tbl{overflow-x:auto;margin:14px 0;background:var(--paper);border:1px solid var(--rule);border-radius:3px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:8px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--rule)}
tr:last-child td{border-bottom:0}
th{font-size:11.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);background:var(--paper-2)}
tbody tr:hover td{background:var(--paper-2)}
.chip{display:inline-block;padding:1px 7px;border:1px solid var(--ink-3);border-radius:2px;font-size:11.5px;font-weight:600;
letter-spacing:.06em;text-transform:uppercase;color:var(--ink-2);background:var(--paper);white-space:nowrap}
.chip-done,.chip-approved,.chip-satisfied,.chip-clean,.chip-low{color:var(--green);border-color:var(--green)}
.chip-blocked,.chip-failed,.chip-changes,.chip-critical,.chip-blocking{color:var(--red);border-color:var(--red)}
.chip-high{color:var(--ink);border-color:var(--ink)}
.chip-critical,.chip-blocking{background:var(--red);color:var(--paper)}
.chip-running::before{content:"";display:inline-block;width:6px;height:6px;margin-right:5px;border-radius:50%;
background:currentColor;vertical-align:1px}
input.filter{display:block;width:100%;max-width:320px;margin:14px 0 -6px;padding:6px 10px;border:1px solid var(--rule);
border-radius:3px;background:var(--paper);color:var(--ink);font:14px var(--body)}
details{margin:.6em 0}
details.unit{background:var(--paper);border:1px solid var(--rule);border-radius:3px;margin:8px 0;scroll-margin-top:120px}
details.unit>summary{display:flex;align-items:baseline;gap:10px;padding:10px 14px;cursor:pointer;list-style:none;
font-weight:500}
details.unit>summary::-webkit-details-marker{display:none}
details.unit>summary::after{content:"";flex:none;margin-left:auto;width:12px;height:12px;
background:linear-gradient(var(--ink-3),var(--ink-3)) center/12px 1.5px no-repeat,linear-gradient(var(--ink-3),var(--ink-3)) center/1.5px 12px no-repeat}
details.unit[open]>summary::after{background:linear-gradient(var(--ink-3),var(--ink-3)) center/12px 1.5px no-repeat}
details.unit[open]>summary{border-bottom:1px solid var(--rule)}
details.unit .uid{font:700 18px/1 var(--disp)}
details.unit>:not(summary){margin-left:14px;margin-right:14px}
details.unit>:last-child{margin-bottom:14px}
details.unit .tbl{background:var(--paper-2)}
.opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:16px 0 8px}
.opt{position:relative;display:flex;flex-direction:column;background:var(--paper);border:1px solid var(--rule);border-radius:3px;
padding:16px 18px 14px;transition:transform .18s cubic-bezier(.2,.7,.2,1),opacity .18s,box-shadow .18s,background .18s}
.opts:has(.opt:hover,.opt:focus-within) .opt:not(:hover):not(:focus-within){opacity:.62}
.opt:hover,.opt:focus-within{transform:translateY(-5px);box-shadow:0 12px 26px var(--shadow);border-color:var(--ink)}
.opt .k{font:700 28px/1 var(--disp)}
.opt :is(h2,h3,h4,h5){font:600 19px/1.2 var(--disp);margin:6px 0 8px;padding:0;border:0}
.opt .body{font-size:14px;color:var(--ink-2)}
.opt .body div+div{margin-top:6px}
.opt .meta{font-size:13px;color:var(--ink-3);margin-top:8px}
.opt .meta b{font-weight:600;color:var(--ink-2)}
.opt .rec{margin:12px 0 0;padding:5px 0;border-top:1px solid var(--red);border-bottom:1px solid var(--red);
color:var(--red);font-size:13px;font-weight:600}
.opt .call{margin-top:auto;padding-top:14px;display:flex;justify-content:space-between;align-items:center;gap:10px}
.opt .say{font-size:12.5px;color:var(--ink-3)}
.opts.decided .opt:not(.called){background:var(--paper-2)}
.opt.called{border-color:var(--ink);box-shadow:0 0 0 1px var(--ink)}
.btn{font:600 14px var(--body);padding:8px 16px;border-radius:3px;border:1px solid var(--ink);background:var(--ink);
color:var(--paper);cursor:pointer;white-space:nowrap}
.btn.ghost{background:transparent;color:var(--ink)}
.btn[disabled]{opacity:.45;cursor:not-allowed}
.opt.called .btn{background:transparent;color:var(--ink)}
.gate{margin:22px 0 16px;padding-top:16px;border-top:1px dashed var(--rule);display:flex;align-items:center;gap:28px;
flex-wrap:wrap}
.gate .btn{background:transparent;color:var(--ink);border-width:2px;padding:10px 22px;font-size:15px}
.gate.called .btn{background:var(--ink);color:var(--paper)}
.opt.called::after{content:"Called";position:absolute;top:14px;right:16px;font:700 15px/1 var(--disp);letter-spacing:.12em;
text-transform:uppercase;color:var(--ink);border:2px solid var(--ink);border-radius:2px;padding:4px 8px 3px;transform:rotate(-6deg);
animation:stamp .22s cubic-bezier(.2,.7,.2,1)}
@keyframes stamp{from{transform:rotate(-6deg) scale(1.6);opacity:0}to{transform:rotate(-6deg) scale(1);opacity:1}}
.opts.decided .opt:not(.called) .btn{background:transparent;color:var(--ink-2);border-color:var(--rule)}
.opts.decided .opt:not(.called) :is(.k,h2,h3,h4,h5,.body){color:var(--ink-3)}
::placeholder{color:var(--ink-3);opacity:1}
.gate .note{margin:0;font-size:13px;color:var(--ink-3);max-width:62ch}
.gate .note code{display:inline-block;margin-top:4px}
aside.margin{min-width:0}
aside.margin>div{position:sticky;top:124px;max-height:calc(100vh - 140px);overflow:auto}
aside.margin h2{font:600 12px/1 var(--body);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3);
border:0;margin:0 0 8px;padding:0}
nav.toc{margin-bottom:28px}
nav.toc ul{list-style:none;margin:0;padding:0;border-top:1px solid var(--rule)}
nav.toc li{border-bottom:1px solid var(--rule)}
nav.toc a{display:block;padding:6px 0;font-size:13.5px;text-decoration:none;color:var(--ink-2)}
nav.toc a:hover{color:var(--ink)}
nav.toc li.sub a{padding-left:12px;font-size:13px}
.ev{border-top:1px solid var(--rule);padding:9px 0 11px;font-size:13px;color:var(--ink-2)}
.ev:last-child{border-bottom:1px solid var(--rule)}
.ev .f{color:var(--ink);font-weight:500;margin-bottom:3px}
.ev .n{font:600 18px var(--disp);color:var(--ink)}
.ev code{font-size:12px;background:none;border:0;padding:0;word-break:break-all}
.replybar{position:fixed;left:0;right:0;bottom:0;z-index:6;background:var(--steel-hi);border-top:1px solid var(--rule);
box-shadow:0 -4px 14px var(--shadow)}
.replybar .in{max-width:1360px;margin:0 auto;padding:9px 32px;display:flex;align-items:center;gap:14px}
.replybar label{font:600 12px var(--body);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.replybar output{flex:0 1 auto;min-width:120px;max-width:38%;font:13px/1.35 var(--mono);white-space:pre-wrap;
background:var(--paper);border:1px solid var(--rule);border-radius:3px;padding:5px 10px;max-height:46px;overflow:auto}
.replybar output.empty{font-family:var(--body);color:var(--ink-3)}
.replybar input{flex:1;min-width:120px;padding:7px 10px;border:1px solid var(--rule);border-radius:3px;
background:var(--paper);color:var(--ink);font:14px var(--body)}
.replybar .status{font-size:13px;color:var(--ink-2);max-width:28ch}
.replybar .status.ok{color:var(--green)}
figure.diagram{margin:1em 0;overflow-x:auto;background:var(--paper);border:1px solid var(--rule);border-radius:3px;padding:12px}
figure.diagram svg{max-width:100%;height:auto}
figure.pair{margin:1em 0;display:grid;grid-template-columns:1fr 1fr;gap:12px;background:var(--paper);border:1px solid var(--rule);border-radius:3px;padding:12px}
figure.pair .side{display:flex;flex-direction:column;gap:4px;font-size:.85em}
figure.pair img{width:100%;height:auto;border:1px solid var(--rule)}
figure.pair .missing{color:#b42318}
figure.pair figcaption{grid-column:1/-1}
pre.mermaid-src::before{content:"diagram source: it failed to render; fix the Mermaid syntax and re-render";display:block;
color:var(--ink-3);font:12px var(--body);margin-bottom:6px}
@media (max-width:1000px){.sheet.margin{grid-template-columns:minmax(0,1fr)}aside.margin>div{position:static;max-height:none}
aside.margin{order:2;margin-top:32px}}
@media (max-width:640px){.rail-in,.sheet,.replybar .in{padding-left:16px;padding-right:16px}h1{font-size:30px}
.replybar .in{flex-wrap:wrap}.replybar label{display:none}.replybar output{flex:1 1 0;max-width:none}.replybar input{order:3;flex-basis:100%}.tk{width:160px}.theme{position:static;margin-left:4px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
@media print{.rail,.replybar,input.filter,.call .btn,.gate .btn,nav.toc{display:none}
body{background:#fff;padding:0}.sheet.margin{grid-template-columns:1fr}details.unit>*{display:block}
.opt,details.unit,.tbl{break-inside:avoid}}
"""

HEAD_JS = ("var t=localStorage.getItem('report-theme');"
           "if(t?t=='dark':matchMedia('(prefers-color-scheme:dark)').matches)document.documentElement.classList.add('dark');")

THEME_JS = """
(function(){var g=document.querySelector('.theme');if(!g)return;
function show(){var d=document.documentElement.classList.contains('dark');
 g.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',String((b.value=='dark')==d))})}
g.querySelectorAll('button').forEach(function(b){b.onclick=function(){
 document.documentElement.classList.toggle('dark',b.value=='dark');localStorage.setItem('report-theme',b.value);show()}});
show()})();
document.querySelectorAll('input.filter').forEach(function(i){i.oninput=function(){var q=i.value.toLowerCase();
 i.nextElementSibling.querySelectorAll('tbody tr').forEach(function(r){r.style.display=r.textContent.toLowerCase().indexOf(q)<0?'none':''})}});
function openHash(){var e=location.hash&&document.getElementById(location.hash.slice(1));
 while(e){if(e.tagName=='DETAILS')e.open=true;e=e.parentElement}}
addEventListener('hashchange',openHash);openHash();
(function(){var r=document.querySelector('.rail-in'),b=r&&r.querySelector('.tk.blocked');
 if(b&&b.offsetLeft+b.offsetWidth>r.clientWidth)r.scrollLeft=b.offsetLeft-16})();
"""

REPLY_JS = """
(function(){var bar=document.querySelector('.replybar');if(!bar)return;
var out=bar.querySelector('output'),note=bar.querySelector('input'),status=bar.querySelector('.status'),
 send=bar.querySelector('[data-act=send]'),copy=bar.querySelector('[data-act=copy]'),picks={},gates={};
function text(){var lines=[];
 document.querySelectorAll('.opts').forEach(function(g){var k=g.dataset.key,p=picks[k];if(p)lines.push(k?k+': '+p:p)});
 document.querySelectorAll('.gate').forEach(function(g){if(gates[g.dataset.reply])lines.push(g.dataset.reply)});
 if(note.value.trim())lines.push('note: '+note.value.trim());return lines.join('\\n')}
function refresh(){var t=text();out.textContent=t||out.dataset.empty;out.classList.toggle('empty',!t);
 send.disabled=copy.disabled=!t;
 document.querySelectorAll('.gate').forEach(function(g){var need=(g.dataset.requires||'').split(/[ ,]+/).filter(Boolean),
  ok=need.every(function(k){return picks[k]});var b=g.querySelector('button');b.disabled=!ok;
  if(!ok)delete gates[g.dataset.reply];g.classList.toggle('called',!!gates[g.dataset.reply]);
  b.setAttribute('aria-pressed',String(!!gates[g.dataset.reply]));b.dataset.label=b.dataset.label||b.textContent;
  b.textContent=gates[g.dataset.reply]?'Called: '+b.dataset.label:b.dataset.label})}
document.querySelectorAll('.opts').forEach(function(g){g.querySelectorAll('.opt').forEach(function(o){
 var b=o.querySelector('button');b.onclick=function(){var k=g.dataset.key,id=o.dataset.id;
  picks[k]=picks[k]==id?undefined:id;
  g.querySelectorAll('.opt').forEach(function(x){var on=picks[k]==x.dataset.id;x.classList.toggle('called',on);
   var xb=x.querySelector('button');xb.textContent=on?'Called':'Call it';xb.setAttribute('aria-pressed',String(on))});
  g.classList.toggle('decided',!!picks[k]);status.textContent='';status.className='status';refresh()}})});
document.querySelectorAll('.gate').forEach(function(g){g.querySelector('button').onclick=function(){
 gates[g.dataset.reply]=!gates[g.dataset.reply];refresh()}});
note.oninput=refresh;
function say(msg,ok){status.textContent=msg;status.className='status'+(ok?' ok':'')}
function put(t){if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(t);
 var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();
 var done=document.execCommand('copy');a.remove();return done?Promise.resolve():Promise.reject()}
copy.onclick=function(){put(text()).then(function(){say('Copied. Paste it into the terminal.')},
 function(){say('Copy failed; select the reply and copy it.')})};
send.onclick=function(){var t=text();send.disabled=true;
 var copied=put(t).then(function(){return true},function(){return false});
 fetch('/__answer',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({page:location.pathname,reply:t})})
 .then(function(r){if(!r.ok)throw r;return copied.then(function(c){say(c?'Sent to the session, and copied.':'Sent to the session.',true)})})
 .catch(function(){copied.then(function(c){say(c?'The session is not listening here; the reply is copied, paste it into the terminal.':
  'The session is not listening here; copy the reply and paste it into the terminal.')})})
 .then(function(){send.disabled=false})};
refresh()})();
"""

UNIT_RE = re.compile(r"^([A-Z]{1,3}\d{1,3})\b")
GOOD = {"done", "approved", "satisfied", "clean", "low"}
BAD = {"blocked", "failed", "changes", "critical", "high", "blocking"}
CHIPS = GOOD | BAD | {"running", "pending", "unverified", "medium", "advisory", "info"}


def slug(text, used):
    m = UNIT_RE.match(text)
    base = m.group(1).lower() if m else re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"
    s, n = base, 2
    while s in used:
        s, n = f"{base}-{n}", n + 1
    used.add(s)
    return s


def inline(text):
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append("<code>" + html.escape(p[1:-1]) + "</code>")
            continue
        # keep inline HTML the reports may carry (<details>, <br>, <sub>); escape everything else
        tags = []
        def keep(m):
            tags.append(m.group(0))
            return f"\x00{len(tags) - 1}\x00"
        p = re.sub(r"</?(details|summary|br|sub|sup|kbd|mark)\b[^>]*>", keep, p)
        p = html.escape(p, quote=False)
        p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>', p)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", p)
        p = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<em>\1</em>", p)
        p = re.sub(r"\x00(\d+)\x00", lambda m: tags[int(m.group(1))], p)
        out.append(p)
    return "".join(out)


def word(c):
    return c.strip().strip("*").lower()


def cell(c):
    if word(c) in CHIPS:
        return f'<span class="chip chip-{word(c)}">{html.escape(c.strip().strip("*"))}</span>'
    return inline(c)


def pipes(raw):
    return [[f.strip() for f in ln.split("|")] for ln in raw.splitlines() if "|" in ln]


def strip(raw):
    out = []
    for v, label, *_ in pipes(raw):
        hot = " class=\"hot\"" if {"blocking", "blocked"} & set(re.findall(r"[a-z]+", label.lower())) else ""
        out.append(f"<div{hot}><b>{inline(v)}</b>{inline(label)}</div>")
    return '<div class="strip">' + "".join(out) + "</div>"


def evidence(raw):
    out = []
    for fact, pointer, *_ in pipes(raw):
        num = re.match(r"^(\d[\d,.]*)(\s+.*)$", pointer)
        body = f'<b class="n">{num.group(1)}</b>{inline(num.group(2))}' if num else inline(pointer)
        out.append(f'<div class="ev"><div class="f">{inline(fact)}</div>{body}</div>')
    return "".join(out)


def rail_units(raw):
    return [(f[0], f[1], f[2] if len(f) > 2 else "", f[3] if len(f) > 3 else "") for f in pipes(raw) if len(f) >= 2]


def ticket(uid, status, title, budget, used):
    w = word(status)
    cls = " done" if w in GOOD else " blocked" if w in BAD - {"high"} else ""
    bud = ""
    m = re.match(r"^\s*(\d+)\s*/\s*(\d+)\s*$", budget or "")
    if m and int(m.group(2)):
        pct = min(100, round(100 * int(m.group(1)) / int(m.group(2))))
        bud = (f'<div class="bud"><span>Round {m.group(1)}/{m.group(2)}</span>'
               f'<i><b style="width:{pct}%"></b></i></div>')
    inner = (f'<div class="row"><span class="id">{html.escape(uid)}</span><span class="st">{html.escape(status)}</span></div>'
             f'<div class="t" title="{html.escape(re.sub(r"[`*]", "", title))}">{inline(title)}</div>{bud}')
    anchor = uid.lower()
    if anchor in used:
        return f'<a class="tk{cls}" href="#{anchor}">{inner}</a>'
    return f'<div class="tk{cls}">{inner}</div>'


def options(raw, key, level=3):
    opts = []
    for ln in raw.splitlines():
        if not ln.strip():
            continue
        head = re.match(r"^(\S+?):\s+(.*)$", ln) if not ln[0].isspace() else None
        if head:
            opts.append({"id": head.group(1), "title": head.group(2), "body": [], "meta": [], "rec": None})
            continue
        if not opts:
            continue
        t = ln.strip()
        kv = re.match(r"^([A-Za-z][\w -]{0,18}):\s+(.*)$", t)
        if kv and kv.group(1).lower() == "recommended":
            opts[-1]["rec"] = kv.group(2)
        elif kv:
            opts[-1]["meta"].append((kv.group(1), kv.group(2)))
        else:
            opts[-1]["body"].append(t)
    cards = []
    for o in opts:
        say = f"{key}: {o['id']}" if key else o["id"]
        body = "".join(f"<div>{inline(b)}</div>" for b in o["body"])
        meta = "".join(f'<div class="meta"><b>{inline(k)}:</b> {inline(v)}</div>' for k, v in o["meta"])
        rec = f'<div class="rec">Recommended: {inline(o["rec"])}</div>' if o["rec"] else ""
        cards.append(
            f'<article class="opt" data-id="{html.escape(o["id"])}"><div class="k">{html.escape(o["id"])}</div>'
            f'<h{level}>{inline(o["title"])}</h{level}><div class="body">{body}</div>{meta}{rec}'
            f'<div class="call"><button class="btn" type="button" aria-pressed="false">Call it</button>'
            f'<span class="say">replies <code>{html.escape(say)}</code></span></div></article>')
    label = f' aria-label="Options for {html.escape(key)}"' if key else ' aria-label="Options"'
    return f'<div class="opts" role="group" data-key="{html.escape(key)}"{label}>' + "".join(cards) + "</div>"


def gate(raw):
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    label = lines[0] if lines else "Approve"
    fields, notes = {}, []
    for ln in lines[1:]:
        kv = re.match(r"^(reply|requires|command):\s*(.*)$", ln, re.I)
        if kv:
            fields[kv.group(1).lower()] = kv.group(2)
        else:
            notes.append(inline(ln))
    reply = fields.get("reply") or label.lower()
    command = f'<br><code>{html.escape(fields["command"])}</code>' if fields.get("command") else ""
    return (f'<div class="gate" data-reply="{html.escape(reply)}" data-requires="{html.escape(fields.get("requires", ""))}">'
            f'<button class="btn" type="button" aria-pressed="false">{html.escape(label)}</button>'
            f'<p class="note">{"<br>".join(notes)}{command}</p></div>')


def table(cells):
    head, body = cells[0], cells[2:]
    h = "".join(f"<th>{inline(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>" for r in body)
    box = '<input class="filter" placeholder="Filter rows" aria-label="Filter rows">' if len(body) >= 8 else ""
    return f'{box}<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def table_units(cells):
    head = [word(c) for c in cells[0]]
    if "id" not in head or "status" not in head:
        return None
    i, s = head.index("id"), head.index("status")
    t = head.index("title") if "title" in head else (1 if i != 1 else 2)
    return [(r[i], r[s], r[t] if t < len(r) else "", "") for r in cells[2:] if len(r) > max(i, s)]


def lists(lines):
    """Nested lists from indented '-', '*', or '1.' items."""
    out, stack = [], []  # stack of (indent, tag)
    for ln in lines:
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", ln)
        if not m:  # continuation line
            if out:
                out[-1] = out[-1][:-5] + " " + inline(ln.strip()) + "</li>"
            continue
        ind, mark, body = len(m.group(1)), m.group(2), m.group(3)
        tag = "ol" if mark[0].isdigit() else "ul"
        while stack and ind < stack[-1][0]:
            out.append(f"</{stack.pop()[1]}>")
        if not stack or ind > stack[-1][0]:
            if stack and out and out[-1].endswith("</li>"):
                out[-1] = out[-1][:-5]
                stack.append((ind, tag, True))
            else:
                stack.append((ind, tag, False))
            out.append(f"<{tag}>")
        box = re.match(r"^\[([ xX])\]\s+(.*)$", body)
        if box:
            body = ("☑ " if box.group(1) != " " else "☐ ") + box.group(2)
        out.append(f"<li>{inline(body)}</li>")
    while stack:
        ind, tag, nested = stack.pop()
        out.append(f"</{tag}>" + ("</li>" if nested else ""))
    return "".join(out)


class View:
    def __init__(self):
        self.out, self.toc, self.used, self.ev = [], [], set(), []
        self.title, self.rail, self.unit_open, self.answers = None, None, False, False
        self.level = 1


def fenced(v, lang, info, raw):
    if lang == "tiles":
        v.out.append(strip(raw))
    elif lang == "rail":
        v.rail = rail_units(raw)
    elif lang == "evidence":
        v.ev.append(evidence(raw))
    elif lang == "options":
        v.out.append(options(raw, info, min(v.level + 1, 5)))
        v.answers = True
    elif lang == "gate":
        v.out.append(gate(raw))
        v.answers = True
    elif lang == "pair":
        v.out.append(pairs(raw))
    else:
        svg = mermaid_svg(raw) if lang == "mermaid" else None
        if svg:
            v.out.append(f'<figure class="diagram">{svg}</figure>')
        else:
            cls = ' class="mermaid-src"' if lang == "mermaid" else ""
            v.out.append(f"<pre{cls}><code>{html.escape(raw)}</code></pre>")


def heading(v, level, text):
    sid = slug(text, v.used)
    v.level = level
    if level == 1 and v.title is None:
        v.title = text
    if level in (2, 3):
        v.toc.append((level, sid, text))
    anchor = f'<a class="anchor" href="#{sid}" aria-label="Link to this section">#</a>' if level in (2, 3) else ""
    if v.unit_open and level <= 3:
        v.out.append("</details>")
        v.unit_open = False
    m = UNIT_RE.match(text)
    if level == 3 and m:
        rest = re.sub(r"^\s*[-:–—]?\s*", "", text[m.end():])
        v.out.append(f'<details class="unit" id="{sid}"><summary><span class="uid">{m.group(1)}</span>'
                     f'<span>{inline(rest)}</span>{anchor}</summary>')
        v.unit_open = True
    else:
        v.out.append(f'<h{level} id="{sid}">{inline(text)}{anchor}</h{level}>')


def render(md):
    lines = md.splitlines()
    v, i = View(), 0
    while i < len(lines):
        ln = lines[i]
        fence = re.match(r"^(`{3,}|~{3,})\s*(\S*)\s*(.*?)\s*$", ln)
        if fence:
            mark, lang, info = fence.group(1), fence.group(2), fence.group(3)
            j = i + 1
            while j < len(lines) and not lines[j].startswith(mark):
                j += 1
            fenced(v, lang, info, "\n".join(lines[i + 1:j]))
            i = j + 1
            continue
        h = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", ln)
        if h:
            heading(v, len(h.group(1)), h.group(2))
            i += 1
            continue
        if ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in lines[i:j]]
            if v.rail is None:
                v.rail = table_units(cells)
            v.out.append(table(cells))
            i = j
            continue
        if re.match(r"^\s*([-*+]|\d+[.)])\s+", ln):
            j = i
            while j < len(lines) and lines[j].strip() and (re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[j]) or lines[j].startswith("  ")):
                j += 1
            v.out.append(lists(lines[i:j]))
            i = j
            continue
        if ln.startswith(">"):
            j = i
            while j < len(lines) and lines[j].startswith(">"):
                j += 1
            v.out.append("<blockquote>" + inline(" ".join(l.lstrip("> ").strip() for l in lines[i:j])) + "</blockquote>")
            i = j
            continue
        if re.match(r"^\s*</?(details|summary)\b", ln):
            v.out.append(inline(ln.strip()))
            i += 1
            continue
        if re.match(r"^\s*(-{3,}|\*{3,})\s*$", ln):
            v.out.append("<hr>")
            i += 1
            continue
        if not ln.strip():
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].strip() and not re.match(r"^(#{1,6}\s|`{3}|~{3}|\s*([-*+]|\d+[.)])\s|>|\s*\|)", lines[j]):
            j += 1
        j = max(j, i + 1)
        v.out.append("<p>" + inline(" ".join(l.strip() for l in lines[i:j])) + "</p>")
        i = j
    if v.unit_open:
        v.out.append("</details>")
    return v


def page(v):
    tickets = "".join(ticket(*u, v.used) for u in (v.rail or []))
    theme = ('<div class="theme" role="group" aria-label="Theme"><button type="button" value="light">Light</button>'
             '<button type="button" value="dark">Dark</button></div>')
    rail = f'<header class="rail"><nav class="rail-in" aria-label="Units">{tickets}{theme}</nav></header>'
    nav = "".join(f'<li class="{"sub" if lv == 3 else ""}"><a href="#{sid}">{inline(re.sub(r"`", "", t))}</a></li>'
                  for lv, sid, t in v.toc if lv == 2 or not UNIT_RE.match(t))
    side = ""
    if v.ev:
        side += f'<section aria-label="Evidence"><h2>Evidence</h2>{"".join(v.ev)}</section>'
    if nav.count("<li") >= 3:
        side += f'<nav class="toc" aria-label="Contents"><h2>Contents</h2><ul>{nav}</ul></nav>'
    margin = " margin" if side else ""
    aside = f'<aside class="margin"><div>{side}</div></aside>' if side else ""
    bar = ""
    if v.answers:
        bar = ('<div class="replybar" role="region" aria-label="Reply to the session"><div class="in">'
               '<label for="reply-note">Reply</label>'
               '<output data-empty="Call an option to build the reply" aria-live="polite"></output>'
               '<input id="reply-note" type="text" placeholder="Add a note (optional)" autocomplete="off">'
               '<button class="btn ghost" type="button" data-act="copy">Copy</button>'
               '<button class="btn" type="button" data-act="send">Send to session</button>'
               '<span class="status" aria-live="polite"></span></div></div>')
    js = THEME_JS + (REPLY_JS if v.answers else "")
    title = re.sub(r"[`*]", "", v.title or "Task view")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"><title>{html.escape(title)}</title>'
            f"<script>{HEAD_JS}</script><style>{CSS}</style></head><body>{rail}"
            f'<div class="sheet{margin}"><main class="content">\n' + "\n".join(v.out) +
            f"\n</main>{aside}</div>{bar}<script>{js}</script></body></html>\n")


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    global SOURCE_DIR
    src = Path(argv[1])
    SOURCE_DIR = src.resolve().parent
    dst = Path(argv[2]) if len(argv) > 2 else src.with_suffix(".html")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page(render(src.read_text(encoding="utf-8"))), encoding="utf-8")
    print(f"RENDERED: {dst}")


if __name__ == "__main__":
    main(sys.argv)
