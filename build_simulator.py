#!/usr/bin/env python3
"""Build a single-file EX200 exam simulator from the markdown exam + answers."""
import html
import json
import re
from pathlib import Path

from lessons import LESSONS, CHECKS, MEM, UND

ROOT = Path(__file__).resolve().parent
EXAM = ROOT / "EX200-practice-exam.md"
ANSWERS = ROOT / "EX200-practice-answers.md"
OUT = ROOT / "EX200-exam-simulator.html"


def inline_md(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s


def block_md(text: str) -> str:
    out, para = [], []
    in_ul = in_ol = False

    def flush():
        nonlocal para
        if para:
            out.append("<p>" + inline_md(" ".join(para)) + "</p>")
            para = []

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip() in ("---", "***"):
            flush()
            close_lists()
            continue
        m = re.match(r"^#{1,6}\s+(.*)$", line)
        if m:
            flush()
            close_lists()
            out.append("<h4>" + inline_md(m.group(1)) + "</h4>")
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            flush()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append("<li>" + inline_md(m.group(1)) + "</li>")
            continue
        m = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if m:
            flush()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append("<li>" + inline_md(m.group(1)) + "</li>")
            continue
        para.append(line.strip())

    flush()
    close_lists()
    return "\n".join(out)


def md_to_html(text: str) -> str:
    text = text.replace("\r\n", "\n")
    parts = re.split(r"(```[^\n]*\n.*?```)", text, flags=re.S)
    out = []
    for part in parts:
        m = re.match(r"```[^\n]*\n(.*?)```$", part, flags=re.S)
        if m:
            out.append("<pre><code>" + html.escape(m.group(1).rstrip("\n")) + "</code></pre>")
        else:
            out.append(block_md(part))
    return "\n".join(x for x in out if x.strip())


def parse_exam():
    text = EXAM.read_text()
    tasks, host, cur = [], None, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(servera|serverb)\b", line, re.I)
        if m:
            host = m.group(1).lower()
            continue
        m = re.match(r"^###\s+(Q\d+)\s+—\s+(.*?)\s+\((\d+)\s*pts\)\s*$", line)
        if m:
            if cur:
                tasks.append(cur)
            cur = {
                "id": m.group(1),
                "title": m.group(2),
                "points": int(m.group(3)),
                "host": host or "servera",
                "body": [],
            }
            continue
        if line.startswith("## ") and cur:
            tasks.append(cur)
            cur = None
            host = None
            continue
        if cur is not None:
            cur["body"].append(line)
    if cur:
        tasks.append(cur)

    for t in tasks:
        body = "\n".join(t.pop("body")).strip()
        body = re.sub(r"\n---\s*$", "", body).strip()
        t["prompt"] = md_to_html(body)
    return tasks


def parse_answers():
    text = ANSWERS.read_text()
    answers, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^##\s+(Q\d+)\s+—", line)
        if m:
            if cur:
                answers[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1), []
            continue
        if line.startswith("## ") and cur:
            answers[cur] = "\n".join(buf).strip()
            cur, buf = None, []
            continue
        if cur:
            buf.append(line)
    if cur:
        answers[cur] = "\n".join(buf).strip()
    return {k: md_to_html(v) for k, v in answers.items()}


INSTRUCTIONS = """
<div class="instr">
  <h3>Candidate instructions — read first</h3>
  <p>You have two systems. Both are reachable over the exam network.</p>
  <table class="sys">
    <thead><tr><th>System</th><th>FQDN</th><th>Address</th></tr></thead>
    <tbody>
      <tr><td>servera</td><td>servera.lab.example.com</td><td>172.25.250.10</td></tr>
      <tr><td>serverb</td><td>serverb.lab.example.com</td><td>172.25.250.11</td></tr>
    </tbody>
  </table>
  <ol>
    <li>The <code>root</code> password on <strong>servera</strong> is <code>redhat</code>.
        The <code>root</code> password on <strong>serverb</strong> is unknown and must be reset.</li>
    <li>Networking on <strong>servera</strong> must be configured. On <strong>serverb</strong> it is already done.</li>
    <li>Configure chrony on <strong>servera only</strong>.</li>
    <li>Repositories must be configured on <strong>both</strong> systems.</li>
    <li>There is <strong>no internet access</strong>. The only content source is
        <code>http://content.example.com/rhel9/</code>.</li>
    <li>Firewall and SELinux are enabled and enforcing. Do not disable them.</li>
    <li><code>vim</code> is not installed. Use <code>vi</code>.</li>
    <li>All configuration must survive a reboot unless a task says otherwise.</li>
  </ol>
</div>
"""

TASKS = parse_exam()
ANSWER_MAP = parse_answers()
for t in TASKS:
    t["answer"] = ANSWER_MAP.get(t["id"], "<p><em>No answer key found.</em></p>")


def lesson_html(t, L):
    parts = ['<div class="lesson">']
    parts.append("<h3>Why this matters</h3><p>" + inline_md(L["why"]) + "</p>")
    parts.append('<div class="memund">')
    parts.append('<div class="mem"><h3>📌 Memorize</h3><ul>' +
                 "".join("<li>" + inline_md(x) + "</li>" for x in t["memorize"]) + "</ul></div>")
    parts.append('<div class="und"><h3>🧠 Understand</h3><ul>' +
                 "".join("<li>" + inline_md(x) + "</li>" for x in t["understand"]) + "</ul></div>")
    parts.append('</div>')
    parts.append("<h3>How to solve it</h3><ol>")
    parts += ["<li>" + inline_md(s) + "</li>" for s in L["steps"]]
    parts.append("</ol><h3>Commands, explained</h3>")
    for cmd, expl in L["commands"]:
        parts.append("<pre><code>" + html.escape(cmd) + "</code></pre>")
        parts.append("<p>" + inline_md(expl) + "</p>")
    parts.append("<h3>Verify it worked</h3><ul>")
    parts += ["<li>" + inline_md(v) + "</li>" for v in L["verify"]]
    parts.append("</ul><h3>Common mistakes</h3><ul>")
    parts += ["<li>" + inline_md(x) + "</li>" for x in L["pitfalls"]]
    parts.append("</ul><h3>Hints</h3><ul>")
    parts += ["<li>" + inline_md(h) + "</li>" for h in L["hints"]]
    parts.append("</ul></div>")
    return "\n".join(parts)


for t in TASKS:
    L = LESSONS.get(t["id"])
    if not L:
        raise SystemExit(f"missing lesson for {t['id']}")
    t["memorize"] = [x.replace('\\"', '"') for x in MEM.get(t["id"], [])]
    t["understand"] = [x.replace('\\"', '"') for x in UND.get(t["id"], [])]
    t["lesson"] = lesson_html(t, L)
    t["hints"] = L["hints"]
    t["checks"] = CHECKS.get(t["id"], {"must": [], "bad": []})


def build_answers_page(tasks):
    nav = "".join(f'<a href="#{t["id"]}">{t["id"]}</a>' for t in tasks)
    sections = []
    for t in tasks:
        L = LESSONS[t["id"]]
        cmds = []
        for cmd, expl in L["commands"]:
            cmds.append(
                '<li><div class="cmd">' + html.escape(cmd) + '</div>'
                '<p>' + inline_md(expl) + '</p></li>'
            )
        verify = "".join("<li>" + inline_md(v) + "</li>" for v in L["verify"])
        pitfalls = "".join("<li>" + inline_md(p) + "</li>" for p in L["pitfalls"])
        mem = "".join("<li>" + inline_md(x) + "</li>" for x in t["memorize"])
        und = "".join("<li>" + inline_md(x) + "</li>" for x in t["understand"])
        sections.append(f"""
<section id="{t['id']}">
  <h2>{t['id']} — {html.escape(t['title'])}<span>{t['host']} · {t['points']} pts</span></h2>
  <p class="why">{inline_md(L['why'])}</p>
  <div class="memund">
    <div class="mem"><h3>📌 Memorize</h3><ul>{mem}</ul></div>
    <div class="und"><h3>🧠 Understand</h3><ul>{und}</ul></div>
  </div>
  <h3>Commands, in order</h3>
  <ol class="cmds">{''.join(cmds)}</ol>
  <h3>Verify</h3><ul>{verify}</ul>
  <h3>Common mistakes</h3><ul>{pitfalls}</ul>
  <details><summary>Full answer notes</summary>{t['answer']}</details>
</section>""")

    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EX200 — All answers in order</title>
<style>
  :root{--red:#ee0000;--ink:#151515;--muted:#6a6e73;--line:#d2d2d2}
  *{box-sizing:border-box}
  body{margin:0;background:#f0f0f0;color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
  .top{background:#151515;color:#fff;padding:16px 26px;display:flex;align-items:center;gap:14px;position:sticky;top:0;z-index:5}
  .top h1{font-size:17px;margin:0;font-weight:700}
  .top .sub{color:#9a9a9a;font-size:12px}
  .top a{color:#fff;text-decoration:none;border:1px solid #444;border-radius:6px;padding:6px 10px;font-size:12px}
  .top .print{margin-left:auto;background:var(--red);border:0;color:#fff;border-radius:6px;padding:7px 12px;cursor:pointer;font-weight:600}
  .toc{max-width:920px;margin:18px auto;padding:0 18px;display:flex;flex-wrap:wrap;gap:6px}
  .toc a{background:#fff;border:1px solid var(--line);border-radius:99px;padding:3px 9px;font-size:12px;color:#333;text-decoration:none;font-family:ui-monospace,Menlo,monospace}
  main{max-width:920px;margin:0 auto 70px;padding:0 18px}
  .intro{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px 20px;margin:8px 0 16px;color:#444}
  section{background:#fff;border:1px solid var(--line);border-radius:8px;padding:18px 22px;margin:14px 0}
  h2{font-size:17px;margin:0 0 6px}
  h2 span{float:right;font-size:12px;color:var(--muted);font-weight:400;margin-top:4px}
  .why{color:#444;margin:6px 0 12px}
  .memund{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}
  .mem,.und{border-radius:8px;padding:10px 14px;font-size:13.5px}
  .mem{background:#fff8e1;border:1px solid #f0d58c}
  .und{background:#eef6ff;border:1px solid #b9d8f5}
  .mem h3,.und h3{margin:0 0 4px;font-size:11px;letter-spacing:.7px;text-transform:uppercase;color:#5a4500}
  .und h3{color:#1c4f82}
  .mem ul,.und ul{margin:4px 0 0;padding-left:18px}
  @media(max-width:760px){.memund{grid-template-columns:1fr}}
  @media print{.mem,.und{background:#fff;border:1px solid #999}}
  h3{font-size:11px;text-transform:uppercase;letter-spacing:1px;color:var(--muted);margin:18px 0 6px}
  .cmds{padding-left:22px}
  .cmds li{margin:10px 0}
  .cmd{background:#0d1117;color:#e6edf3;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;padding:9px 12px;border-radius:6px;white-space:pre-wrap;overflow:auto}
  .cmds p{margin:4px 0 0;color:#555;font-size:13.5px}
  ul{padding-left:22px}
  li{margin:3px 0}
  details{margin-top:16px;border-top:1px solid var(--line);padding-top:8px}
  summary{cursor:pointer;color:var(--red);font-weight:600;font-size:13px}
  details pre{background:#0d1117;color:#e6edf3;padding:10px;border-radius:6px;overflow:auto;font-size:12.5px;line-height:1.5}
  details code{background:#eee;border:1px solid #ddd;border-radius:4px;padding:1px 4px}
  details pre code{background:none;border:0;padding:0}
  @media print{
    body{background:#fff}
    .top,.toc,.print,.top a,.noprint{display:none}
    main{max-width:none}
    section{break-inside:avoid;border:0;padding:0;margin:0 0 20px}
    .cmd{background:#f4f4f4;color:#000;border:1px solid #ddd}
    .intro{border:0;padding:0}
    details{display:block}
    details>summary{display:none}
  }
</style></head><body>
<header class="top">
  <a href="/">← Simulator</a>
  <div><h1>EX200 — All answers, in order</h1><div class="sub">Q1 → Q22 · exact command order · verify · mistakes</div></div>
  <button class="print" onclick="window.print()">Print</button>
</header>
<nav class="toc">__NAV__</nav>
<main>
  <div class="intro"><strong>How to read this:</strong> each task gives the concept, the exact commands in the order you type them, how to verify, and the usual mistakes. The real exam questions are different, but these command patterns are what you will use there.</div>
__SECTIONS__
</main>
</body></html>""".replace("__NAV__", nav).replace("__SECTIONS__", "\n".join(sections))


ANSWERS_PAGE = ROOT / "EX200-answers-in-order.html"
ANSWERS_PAGE.write_text(build_answers_page(TASKS))
print(f"wrote {ANSWERS_PAGE} ({len(TASKS)} tasks)")


def build_mem_page(tasks):
    rows = []
    for t in tasks:
        mem = "".join("<li>" + inline_md(x) + "</li>" for x in t["memorize"])
        und = "".join("<li>" + inline_md(x) + "</li>" for x in t["understand"])
        rows.append(
            f'<tr><td class="q"><b>{t["id"]}</b><br><span>{html.escape(t["title"])}</span></td>'
            f'<td><ul class="memlist">{mem}</ul></td>'
            f'<td><ul class="undlist">{und}</ul></td></tr>'
        )

    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EX200 — Memorize vs Understand</title>
<style>
  :root{--red:#ee0000;--ink:#151515;--muted:#6a6e73;--line:#d2d2d2}
  *{box-sizing:border-box}
  body{margin:0;background:#f0f0f0;color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
  .top{background:#151515;color:#fff;padding:16px 26px;display:flex;align-items:center;gap:14px;position:sticky;top:0;z-index:5}
  .top h1{font-size:17px;margin:0}
  .top .sub{color:#9a9a9a;font-size:12px}
  .top a{color:#fff;text-decoration:none;border:1px solid #444;border-radius:6px;padding:6px 10px;font-size:12px}
  .top .print{margin-left:auto;background:var(--red);border:0;color:#fff;border-radius:6px;padding:7px 12px;cursor:pointer;font-weight:600}
  main{max-width:1100px;margin:0 auto 70px;padding:24px 18px}
  .intro{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px 20px;margin:8px 0 16px;color:#444}
  .legend{display:flex;gap:18px;flex-wrap:wrap;margin:12px 0;font-size:13.5px}
  .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0 22px}
  .card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px 16px}
  .card h3{margin:0 0 6px;font-size:11px;letter-spacing:1px;text-transform:uppercase;color:var(--muted)}
  .card ul{margin:0;padding-left:18px;font-size:13px}
  .card li{margin:3px 0}
  code{background:#eee;border:1px solid #ddd;border-radius:4px;padding:1px 4px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.9em}
  h2{font-size:19px;margin:24px 0 8px}
  table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);font-size:13px}
  th,td{border-bottom:1px solid var(--line);padding:9px 10px;vertical-align:top;text-align:left}
  th{background:#f6f6f6;font-size:11px;text-transform:uppercase;letter-spacing:.7px;color:#555}
  td.q{width:150px}
  td.q span{font-size:11.5px;color:var(--muted)}
  ul.memlist,ul.undlist{margin:0;padding-left:17px}
  ul.memlist li{margin:2px 0}
  ul.undlist li{margin:2px 0}
  .how{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px 20px;margin-top:18px}
  @media (max-width:900px){.grid{grid-template-columns:1fr}}
  @media print{
    body{background:#fff}
    .top,.top a,.print{display:none}
    main{max-width:none;padding:0}
    table{font-size:11px}
    tr{break-inside:avoid}
    .card{break-inside:avoid}
  }
</style></head><body>
<header class="top">
  <a href="/">← Simulator</a>
  <div><h1>EX200 — Memorize vs Understand</h1><div class="sub">what to recall exactly · what to be able to explain</div></div>
  <button class="print" onclick="window.print()">Print</button>
</header>
<main>
  <div class="intro">
    <strong>Memorize the interface. Understand the model.</strong>
    The exam rewards both: you need exact syntax under time pressure, and you need to know
    <em>why</em> a step exists so you can recover when a command fails or a detail changes.
  </div>
  <div class="legend">
    <span><strong>📌 Memorize</strong> — recall the exact command, path, flag, port or number.</span>
    <span><strong>🧠 Understand</strong> — explain it, predict what breaks, debug it.</span>
  </div>

  <h2>Quick sheet — the things worth pure memorization</h2>
  <div class="grid">
    <div class="card"><h3>Paths</h3><ul>
      <li><code>/etc/yum.repos.d/</code></li>
      <li><code>/etc/login.defs</code></li>
      <li><code>/etc/sudoers.d/</code></li>
      <li><code>/etc/chrony.conf</code></li>
      <li><code>/etc/auto.master.d/</code></li>
      <li><code>/etc/httpd/conf/httpd.conf</code></li>
      <li><code>/etc/fstab</code></li>
      <li><code>~/.config/systemd/user/</code></li>
      <li><code>/var/spool/cron/</code></li>
    </ul></div>
    <div class="card"><h3>Commands</h3><ul>
      <li><code>nmcli connection modify</code></li>
      <li><code>useradd -G / -s /sbin/nologin</code></li>
      <li><code>chmod 2770</code></li>
      <li><code>find ... -exec ... {} \\;</code></li>
      <li><code>tar czf / cjf / cJf</code></li>
      <li><code>semanage port -a -t http_port_t</code></li>
      <li><code>firewall-cmd --permanent --add-port</code></li>
      <li><code>lvextend -r -L</code></li>
      <li><code>mkswap</code> · <code>swapon -a</code></li>
    </ul></div>
    <div class="card"><h3>Numbers</h3><ul>
      <li><strong>3:00:00</strong> · 300 pts · pass <strong>210</strong></li>
      <li><strong>2770</strong> setgid dir</li>
      <li><strong>440</strong> sudoers drop-in</li>
      <li><strong>8M</strong> extents · <strong>40</strong> extents = 320M</li>
      <li><strong>512M</strong> swap</li>
      <li><strong>8080</strong> httpd port</li>
      <li><strong>PASS_MAX_DAYS 30</strong></li>
      <li>cron <strong>30 17</strong> = 17:30</li>
    </ul></div>
  </div>

  <h2>Per task</h2>
  <table>
    <thead><tr><th>Task</th><th>📌 Memorize</th><th>🧠 Understand</th></tr></thead>
    <tbody>__ROWS__</tbody>
  </table>

  <div class="how">
    <h2 style="margin-top:0">How to test yourself</h2>
    <ol>
      <li><strong>Blank-page recall.</strong> Close everything and write the command. Then check. If you can't write it, it's not memorized.</li>
      <li><strong>Teach-back.</strong> Explain why each step exists to someone (or a rubber duck). If you stall, you memorized without understanding.</li>
      <li><strong>Break it.</strong> Change one flag and predict the failure. <code>-L</code> vs <code>-l</code>, <code>-g</code> vs <code>-G</code>, <code>z</code> vs <code>J</code>, <code>--permanent</code> without <code>--reload</code>.</li>
      <li><strong>Under the clock.</strong> Do a full 3-hour run with the answer sheet closed. Time pressure is part of the exam.</li>
    </ol>
  </div>
  <p style="margin-top:18px;color:#666;font-size:13px">Answers in order: <a href="/EX200-answers-in-order.html">open the sheet</a> · Back to the <a href="/">simulator</a></p>
</main>
</body></html>""".replace("__ROWS__", "\n".join(rows))


MEM_PAGE = ROOT / "EX200-memorize-vs-understand.html"
MEM_PAGE.write_text(build_mem_page(TASKS))
print(f"wrote {MEM_PAGE} ({len(TASKS)} tasks)")

missing = [t["id"] for t in TASKS if t["answer"].startswith("<p><em>No answer")]
if missing:
    raise SystemExit(f"missing answers: {missing}")
if not TASKS:
    raise SystemExit("no tasks parsed")

payload = json.dumps(TASKS, ensure_ascii=False).replace("</", "<\\/")

TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EX200 — RHCSA Practice Exam</title>
<link rel="stylesheet" href="/assets/xterm.css">
<script src="/assets/xterm.js"></script>
<script src="/assets/addon-fit.js"></script>
<style>
  :root{
    --red:#ee0000; --ink:#151515; --muted:#6a6e73; --line:#d2d2d2;
    --bg:#f0f0f0; --card:#fff; --ok:#3e8635; --warn:#c58c00;
    --term:#0d1117; --term-text:#e6edf3; --term-green:#7ee787;
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    font:15px/1.55 "Red Hat Text",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
    background:var(--bg); color:var(--ink); min-height:100vh;
  }
  code,pre,.mono{font-family:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace}
  .topbar{
    position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:18px;
    height:58px;padding:0 20px;background:#151515;color:#fff;
    box-shadow:0 1px 0 #000;
  }
  .brand{font-weight:700;letter-spacing:.2px;white-space:nowrap}
  .brand .rh{color:#ff4d4d}
  .brand .sub{color:#9a9a9a;font-weight:400;font-size:12px;margin-left:6px;text-transform:uppercase;letter-spacing:1px}
  .meta{color:#a8a8a8;font-size:12.5px;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .timer{
    font-family:ui-monospace,Menlo,Consolas,monospace;font-size:18px;font-weight:700;
    background:#262626;border:1px solid #3a3a3a;border-radius:6px;padding:5px 12px;min-width:104px;text-align:center;
  }
  .timer.low{color:#ffb3b3;border-color:#7a1f1f;background:#3a1010}
  .timer.done{color:#9a9a9a}
  .btn{
    appearance:none;border:1px solid transparent;border-radius:6px;cursor:pointer;
    font:inherit;font-weight:600;padding:8px 14px;background:#e7e7e7;color:#151515;
    transition:background .12s,border-color .12s;
  }
  .btn:hover{background:#dcdcdc}
  .btn.primary{background:var(--red);color:#fff}
  .btn.primary:hover{background:#c90000}
  .btn.primary:disabled{background:#5a5a5a;color:#aaa;cursor:not-allowed}
  .btn.ghost{background:transparent;border-color:var(--line);color:var(--ink)}
  .btn.ghost:hover{background:#eee}
  .btn.ghost.primary{background:var(--warn);border-color:var(--warn);color:#fff}
  .btn.ghost.primary:hover{background:#a97a00}
  .btn.big{font-size:16px;padding:12px 22px}
  .btn.link{background:none;border:none;color:var(--muted);text-decoration:underline;padding:6px;font-weight:500}
  .btn.dark{background:#2b2b2b;color:#fff;border:1px solid #4a4a4a}
  .btn.dark:hover{background:#3a3a3a}
  .term-card{max-width:1200px;height:84vh;max-height:84vh}
  #xterm{flex:1;min-height:0;background:#0d1117;padding:6px;overflow:hidden}
  .term-note{font-size:12px;color:#9a9a9a;margin-left:10px;margin-right:auto}
  .shell{display:flex;min-height:calc(100vh - 58px)}
  .sidebar{
    width:270px;flex:0 0 270px;background:#fafafa;border-right:1px solid var(--line);
    padding:16px 12px 24px;overflow:auto;max-height:calc(100vh - 58px);position:sticky;top:58px;
  }
  .side-head{padding:0 6px 12px}
  .progress-label{font-size:12.5px;color:var(--muted);margin-bottom:7px}
  .bar{height:6px;background:#e3e3e3;border-radius:99px;overflow:hidden}
  .bar>div{height:100%;width:0;background:var(--ok);transition:width .2s}
  .hostgroup{margin:14px 0 4px;padding:0 6px;font-size:11px;letter-spacing:1.2px;color:#8a8d90;text-transform:uppercase;font-weight:700}
  .qitem{
    display:flex;align-items:center;gap:9px;width:100%;text-align:left;background:none;border:none;
    border-radius:6px;padding:8px 9px;cursor:pointer;font:inherit;color:var(--ink);
  }
  .qitem:hover{background:#ededed}
  .qitem.active{background:#e6e6e6;box-shadow:inset 3px 0 0 var(--red)}
  .qitem .num{font-family:ui-monospace,Menlo,monospace;font-size:12px;font-weight:700;color:#6a6e73;width:26px}
  .qitem .ttl{flex:1;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .dot{width:8px;height:8px;border-radius:50%;background:#cfcfcf;flex:0 0 8px}
  .dot.answered{background:var(--ok)}
  .dot.flagged{background:var(--warn)}
  .side-foot{margin-top:18px;padding:12px 6px 0;border-top:1px solid var(--line)}
  .reflink{display:block;font-size:12.5px;color:#a30000;text-decoration:none;padding:3px 6px}
  .reflink:hover{text-decoration:underline}
  .main{flex:1;min-width:0;padding:28px 34px 60px}
  .screen{max-width:940px;margin:0 auto}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:30px 34px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
  .kicker{color:var(--red);font-weight:700;font-size:12px;letter-spacing:1.4px;text-transform:uppercase}
  h1{font-size:30px;margin:6px 0 6px;letter-spacing:-.4px}
  .lead{color:var(--muted);margin:0 0 18px;font-size:16px}
  .instr{border-top:1px solid var(--line);margin-top:10px;padding-top:16px}
  .instr h3{font-size:16px;margin:0 0 8px}
  .instr p{margin:6px 0}
  .instr ol,.instr ul{padding-left:22px;margin:8px 0}
  .instr li{margin:4px 0}
  table.sys{width:100%;border-collapse:collapse;margin:10px 0 14px;font-size:13.5px}
  table.sys th,table.sys td{border:1px solid var(--line);padding:7px 10px;text-align:left}
  table.sys th{background:#f4f4f4;font-size:12px;text-transform:uppercase;letter-spacing:.6px;color:#555}
  .check{display:flex;gap:9px;align-items:flex-start;margin:18px 0 8px;color:#333}
  .check input{margin-top:3px}
  .fine{color:var(--muted);font-size:12.5px;margin-top:16px}
  .qhead{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:4px}
  .crumb{font-size:12px;letter-spacing:1px;text-transform:uppercase;color:var(--muted);font-weight:700}
  .points{background:#fde8e8;color:#a30000;border:1px solid #f5c2c2;border-radius:99px;padding:3px 10px;font-size:12px;font-weight:700;white-space:nowrap}
  h2{font-size:23px;margin:2px 0 14px;letter-spacing:-.2px}
  .prompt p{margin:10px 0}
  .prompt ul,.prompt ol{margin:10px 0;padding-left:22px}
  .prompt li{margin:5px 0}
  .prompt code, .answer code, .instr code{background:#eee;border:1px solid #ddd;border-radius:4px;padding:1px 5px;font-size:.9em}
  .terminal{border:1px solid #2a2f3a;border-radius:9px;overflow:hidden;margin:20px 0 16px;background:var(--term)}
  .term-bar{display:flex;align-items:center;gap:10px;background:#161b22;border-bottom:1px solid #2a2f3a;padding:8px 12px;color:#9aa4b2;font-size:12px}
  .dots{display:flex;gap:5px}
  .dots i{width:9px;height:9px;border-radius:50%;background:#3a3f4b;display:block}
  .dots i:nth-child(1){background:#ff5f56}.dots i:nth-child(2){background:#ffbd2e}.dots i:nth-child(3){background:#27c93f}
  .term-bar .host{color:#c9d1d9;font-family:ui-monospace,Menlo,monospace}
  .term-note{margin-left:auto;color:#6e7681;font-size:11px;white-space:nowrap}
  .term-body{display:flex;gap:8px;padding:12px 14px 14px;align-items:flex-start}
  .prompt-char{color:var(--term-green);font-family:ui-monospace,Menlo,monospace;font-size:13.5px;padding-top:6px;white-space:nowrap}
  #answer{
    flex:1;min-height:150px;resize:vertical;background:transparent;border:none;outline:none;
    color:var(--term-text);font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13.5px;line-height:1.55;
    caret-color:var(--term-green);
  }
  #answer::placeholder{color:#5b6470}
  .qfoot{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:18px;flex-wrap:wrap}
  .nav{display:flex;gap:8px}
  .answer{margin-top:18px;border:1px solid var(--line);border-radius:8px;background:#fff}
  .answer summary{cursor:pointer;padding:10px 14px;font-weight:700;color:#333}
  .answer>div{padding:0 16px 14px;border-top:1px solid var(--line)}
  .answer pre{background:#0d1117;color:#e6edf3;padding:12px 14px;border-radius:7px;overflow:auto;font-size:13px;line-height:1.5}
  .answer p{margin:10px 0}
  .tools{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 8px}
  .checkresult{border:1px solid var(--line);border-radius:8px;padding:12px 16px;background:#fff;margin:12px 0}
  .checkresult h4{margin:0 0 8px;font-size:14px}
  .checklist{list-style:none;padding:0;margin:0}
  .checklist li{padding:3px 0;font-size:13.5px}
  .checklist li.ok{color:#1e5b1a}
  .checklist li.no{color:#a30000}
  .checklist li.warn{color:#8a5a00}
  .checknote{color:var(--muted);font-size:12px;margin:9px 0 0}
  .learn{border:1px solid var(--line);border-radius:8px;background:#fff;padding:4px 18px 16px;margin:14px 0}
  .learn h3{font-size:12px;text-transform:uppercase;letter-spacing:.9px;color:#6a6e73;margin:18px 0 6px}
  .learn h3:first-child{margin-top:8px}
  .learn p{margin:6px 0}
  .learn ol,.learn ul{padding-left:22px;margin:6px 0}
  .learn li{margin:4px 0}
  .learn pre{background:#0d1117;color:#e6edf3;padding:10px 12px;border-radius:6px;overflow:auto;font-size:12.5px;line-height:1.5;margin:8px 0 4px}
  .hintbox{margin:10px 0}
  .hint{background:#fff8e1;border:1px solid #f0d58c;border-radius:6px;padding:8px 12px;margin:6px 0;font-size:13.5px}
  .runhint{color:var(--muted);font-size:12.5px;margin:2px 0 0}
  kbd{background:#eee;border:1px solid #ccc;border-bottom-width:2px;border-radius:4px;padding:0 4px;font-family:ui-monospace,Menlo,monospace;font-size:11px}
  .modal{position:fixed;inset:0;z-index:100;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;padding:24px}
  .modal[hidden]{display:none}
  .modal-card{background:#fff;border-radius:10px;max-width:900px;width:100%;max-height:86vh;display:flex;flex-direction:column;box-shadow:0 20px 60px rgba(0,0,0,.35)}
  .modal-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 20px;border-bottom:1px solid var(--line);position:sticky;top:0;background:#fff;border-radius:10px 10px 0 0}
  .modal-body{padding:8px 22px 22px;overflow:auto}
  .modal-body pre{background:#0d1117;color:#e6edf3;padding:12px 14px;border-radius:7px;overflow:auto;font-size:13px;line-height:1.5}
  .modal-body code{background:#eee;border:1px solid #ddd;border-radius:4px;padding:1px 5px;font-size:.9em}
  .modal-body pre code{background:none;border:none;padding:0}
  .modal-body h4{margin:18px 0 6px}
  .answer ul,.answer ol{padding-left:22px}
  .score{display:flex;align-items:center;gap:14px;margin:8px 0 18px}
  .score .num{font-size:40px;font-weight:800;letter-spacing:-1px}
  .badge{border-radius:99px;padding:4px 12px;font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase}
  .badge.pass{background:#e7f4e6;color:#1e5b1a;border:1px solid #b7dfb4}
  .badge.fail{background:#fde8e8;color:#a30000;border:1px solid #f5c2c2}
  table.res{width:100%;border-collapse:collapse;font-size:13.5px;margin:14px 0}
  table.res th,table.res td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}
  table.res th{font-size:11px;text-transform:uppercase;letter-spacing:.7px;color:#6a6e73}
  table.res tr.ansrow td{background:#fafafa;border-bottom:1px solid var(--line)}
  table.res details summary{cursor:pointer;color:#a30000;font-weight:600}
  table.res pre{background:#0d1117;color:#e6edf3;padding:10px 12px;border-radius:6px;overflow:auto;font-size:12.5px;line-height:1.5}
  .res-wrap{max-width:1040px}
  @media (max-width:900px){
    .sidebar{display:none}
    .main{padding:20px 16px 50px}
    .card{padding:22px 18px}
    .meta{display:none}
    .term-note{display:none}
  }
</style>
</head>
<body>
<header class="topbar">
  <div class="brand"><span class="rh">Red Hat</span> EX200<span class="sub">practice</span></div>
  <div class="meta">RHCSA · RHEL 9 · 300 points · pass 210</div>
  <div class="timer" id="timer">3:00:00</div>
  <button class="btn dark" id="termBtn">Live terminal</button>
  <button class="btn primary" id="submitBtn" disabled>Submit exam</button>
</header>

<div class="shell">
  <aside class="sidebar">
    <div class="side-head">
      <div class="progress-label"><span id="answeredCount">0</span> / 22 answered</div>
      <div class="bar"><div id="progressBar"></div></div>
    </div>
    <div id="qlist"></div>
    <div class="side-foot">
      <a class="reflink" href="/EX200-memorize-vs-understand.html" target="_blank" rel="noopener">Memorize vs understand</a>
      <a class="reflink" href="/EX200-answers-in-order.html" target="_blank" rel="noopener">All answers (in order)</a>
      <a class="reflink" href="/EX200-real-exam-vs-lab.html" target="_blank" rel="noopener">Real exam vs this lab</a>
      <button class="btn link" id="resetBtn">Reset exam</button>
    </div>
  </aside>

  <main class="main">
    <section id="startScreen" class="screen">
      <div class="card">
        <div class="kicker">Red Hat Certified System Administrator</div>
        <h1>EX200 · Practice Exam</h1>
        <p class="lead">A full-length simulation: 22 performance tasks, two systems, three hours, 300 points.</p>
        __INSTRUCTIONS__
        <label class="check"><input type="checkbox" id="studyMode"> <span><strong>Study mode</strong> — open the explanation and answer for each task</span></label>
        <button class="btn primary big" id="startBtn">Start exam</button>
        <p class="fine">The answer box is your notebook. Click <strong>Live terminal</strong> at the top for a real root shell on the Rocky 9 VM — commands there actually run.</p>
      </div>
    </section>

    <section id="questionScreen" class="screen" hidden>
      <div class="qhead">
        <div class="crumb" id="crumb"></div>
        <div class="points" id="points"></div>
      </div>
      <h2 id="qtitle"></h2>
      <div class="prompt" id="prompt"></div>

      <div class="terminal">
        <div class="term-bar">
          <span class="dots"><i></i><i></i><i></i></span>
          <span class="host" id="termHost">root@servera</span>
          <span class="term-note">simulated terminal — commands are recorded, not executed</span>
        </div>
        <div class="term-body">
          <span class="prompt-char" id="promptChar">[root@servera ~]#</span>
          <textarea id="answer" spellcheck="false" placeholder="type your commands or notes here..."></textarea>
        </div>
      </div>

      <div class="qfoot">
        <button class="btn ghost" id="flagBtn">⚑ Flag for review</button>
        <div class="nav">
          <button class="btn ghost" id="prevBtn">← Previous</button>
          <button class="btn primary" id="nextBtn">Save &amp; next →</button>
        </div>
      </div>

      <div class="tools">
        <button class="btn primary" id="checkBtn">Check my answer</button>
        <button class="btn ghost" id="learnBtn">Learn this task</button>
        <button class="btn ghost" id="hintBtn">Hint</button>
        <button class="btn ghost" id="answerBtn">Answer key</button>
      </div>
      <p class="runhint">This is a command editor, not a shell. Use <strong>Live terminal</strong> to run commands for real, or <kbd>Ctrl</kbd>+<kbd>Enter</kbd> / <strong>Check my answer</strong> to validate them.</p>
      <div id="checkResult" class="checkresult" hidden></div>
      <div id="hintBox" class="hintbox"></div>
      <div id="learnPanel" class="learn" hidden></div>
    </section>

    <section id="resultsScreen" class="screen res-wrap" hidden>
      <div class="card">
        <div class="kicker">Exam complete</div>
        <h1>Your result</h1>
        <div class="score">
          <div class="num" id="scoreNum">0</div>
          <div>
            <div style="color:#6a6e73;font-size:13px">out of 300 · pass mark 210</div>
            <span class="badge" id="passBadge">—</span>
          </div>
        </div>
        <p>Tick each task you completed correctly. Partial credit is allowed on multi-part tasks.</p>
        <table class="res">
          <thead><tr><th>#</th><th>System</th><th>Task</th><th>Pts</th><th>Done</th></tr></thead>
          <tbody id="resultBody"></tbody>
        </table>
        <button class="btn ghost" id="resetBtn2">Reset exam</button>
      </div>
    </section>
  </main>
</div>

<script>
const TASKS = __TASKS__;
const KEY = "ex200_sim_v3";
const DURATION = 3 * 60 * 60;
const PASS = 210;

const $ = (id) => document.getElementById(id);
const byId = (id) => TASKS.find((t) => t.id === id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

let state = load();
let tick = null;
let saveTimer = null;
let hintIdx = 0;

function load() {
  try {
    const s = JSON.parse(localStorage.getItem(KEY));
    if (s && s.answers) return s;
  } catch (e) {}
  return { started:false, startedAt:null, answers:{}, flags:{}, current:null,
           submitted:false, study:false, scores:{} };
}
function save() { localStorage.setItem(KEY, JSON.stringify(state)); }

function fmt(sec) {
  sec = Math.max(0, Math.floor(sec));
  const h = String(Math.floor(sec / 3600)).padStart(2, "0");
  const m = String(Math.floor((sec % 3600) / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${h}:${m}:${s}`;
}
function remaining() {
  if (!state.startedAt) return DURATION;
  return DURATION - Math.floor((Date.now() - state.startedAt) / 1000);
}

function show(screen) {
  $("startScreen").hidden = screen !== "start";
  $("questionScreen").hidden = screen !== "question";
  $("resultsScreen").hidden = screen !== "results";
}

function renderSidebar() {
  const list = $("qlist");
  list.innerHTML = "";
  const groups = { servera: [], serverb: [] };
  TASKS.forEach((t) => (groups[t.host] || groups.servera).push(t));
  for (const host of ["servera", "serverb"]) {
    if (!groups[host] || !groups[host].length) continue;
    const h = document.createElement("div");
    h.className = "hostgroup";
    h.textContent = host;
    list.appendChild(h);
    groups[host].forEach((t) => {
      const b = document.createElement("button");
      b.className = "qitem" + (state.current === t.id ? " active" : "");
      const answered = (state.answers[t.id] || "").trim().length > 0;
      b.innerHTML = `<span class="num">${t.id}</span>
        <span class="ttl">${esc(t.title)}</span>
        <span class="dot ${state.flags[t.id] ? "flagged" : answered ? "answered" : ""}"></span>`;
      b.onclick = () => { if (state.started && !state.submitted) showQuestion(t.id); };
      list.appendChild(b);
    });
  }
  const done = TASKS.filter((t) => (state.answers[t.id] || "").trim().length > 0).length;
  $("answeredCount").textContent = done;
  $("progressBar").style.width = (done / TASKS.length * 100) + "%";
}

function renderQuestion(id) {
  const t = byId(id);
  if (!t) return;
  state.current = id;
  save();
  $("crumb").textContent = `${t.host} · ${t.id}`;
  $("points").textContent = `${t.points} pts`;
  $("qtitle").textContent = t.title;
  $("prompt").innerHTML = t.prompt;
  $("termHost").textContent = `root@${t.host}`;
  $("promptChar").textContent = `[root@${t.host} ~]#`;
  const a = $("answer");
  a.value = state.answers[id] || "";
  $("flagBtn").classList.toggle("primary", !!state.flags[id]);
  $("flagBtn").textContent = state.flags[id] ? "⚑ Flagged" : "⚑ Flag for review";
  $("prevBtn").disabled = TASKS[0].id === id;
  $("nextBtn").textContent = TASKS[TASKS.length - 1].id === id ? "Finish →" : "Save & next →";
  hintIdx = 0;
  $("hintBox").innerHTML = "";
  $("checkResult").hidden = true;
  $("checkResult").innerHTML = "";
  $("learnPanel").hidden = true;
  $("learnPanel").innerHTML = "";
  $("hintBtn").disabled = false;
  if (state.study) {
    $("learnPanel").hidden = false;
    $("learnPanel").innerHTML = t.lesson;
  }
  renderSidebar();
  a.focus();
}

function showQuestion(id) {
  show("question");
  renderQuestion(id);
  $("submitBtn").disabled = false;
}

function startExam() {
  state.started = true;
  state.startedAt = Date.now();
  state.submitted = false;
  state.current = TASKS[0].id;
  state.study = $("studyMode").checked;
  save();
  showQuestion(state.current);
  startTimer();
}

function startTimer() {
  if (tick) clearInterval(tick);
  updateTimer();
  tick = setInterval(updateTimer, 1000);
}
function updateTimer() {
  if (!state.started || state.submitted) return;
  const r = remaining();
  const el = $("timer");
  el.textContent = fmt(r);
  el.classList.toggle("low", r <= 600);
  if (r <= 0) {
    clearInterval(tick);
    state.submitted = true;
    save();
    alert("Time is up. Your exam has been submitted.");
    showResults();
  }
}

function submitExam() {
  if (state.submitted) return;
  const unanswered = TASKS.filter((t) => !(state.answers[t.id] || "").trim()).length;
  const msg = unanswered
    ? `${unanswered} question(s) have no answer. Submit anyway?`
    : "Submit the exam?";
  if (!confirm(msg)) return;
  state.submitted = true;
  save();
  if (tick) clearInterval(tick);
  showResults();
}

function score() {
  return TASKS.reduce((n, t) => n + (state.scores[t.id] ? t.points : 0), 0);
}

function showResults() {
  show("results");
  $("submitBtn").disabled = true;
  const timer = $("timer");
  timer.textContent = "submitted";
  timer.classList.remove("low");
  timer.classList.add("done");
  const body = $("resultBody");
  body.innerHTML = "";
  TASKS.forEach((t) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td class="mono">${t.id}</td><td>${t.host}</td>
      <td>${esc(t.title)}</td><td>${t.points}</td>
      <td><input type="checkbox" data-id="${t.id}" ${state.scores[t.id] ? "checked" : ""}></td>`;
    body.appendChild(tr);
    const ar = document.createElement("tr");
    ar.className = "ansrow";
    ar.innerHTML = `<td colspan="5"><details><summary>Show answer</summary>${t.answer}</details></td>`;
    body.appendChild(ar);
  });
  body.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
    cb.onchange = () => {
      state.scores[cb.dataset.id] = cb.checked;
      save();
      paintScore();
    };
  });
  paintScore();
}

function paintScore() {
  const s = score();
  $("scoreNum").textContent = s;
  const b = $("passBadge");
  if (s >= PASS) { b.className = "badge pass"; b.textContent = "PASS"; }
  else { b.className = "badge fail"; b.textContent = "NOT YET"; }
}

function resetExam() {
  if (!confirm("Reset the exam and delete all answers?")) return;
  localStorage.removeItem(KEY);
  location.reload();
}

function checkAnswer() {
  const t = byId(state.current);
  const text = $("answer").value;
  const c = t.checks || { must: [], bad: [] };
  const rows = [];
  let ok = 0;
  let anyBad = false;
  c.must.forEach(([pat, label]) => {
    let pass = false;
    try { pass = new RegExp(pat, "im").test(text); } catch (e) {}
    if (pass) ok++;
    rows.push(`<li class="${pass ? "ok" : "no"}">${pass ? "✓" : "✗"} ${esc(label)}</li>`);
  });
  c.bad.forEach(([pat, label]) => {
    let hit = false;
    try { hit = new RegExp(pat, "im").test(text); } catch (e) {}
    if (hit) { anyBad = true; rows.push(`<li class="warn">! ${esc(label)}</li>`); }
  });
  const complete = ok === c.must.length && !anyBad;
  const head = complete
    ? `Looks complete — ${ok}/${c.must.length} requirements found`
    : `${ok}/${c.must.length} requirements found`;
  $("checkResult").hidden = false;
  $("checkResult").innerHTML =
    `<h4>${head}</h4><ul class="checklist">${rows.join("")}</ul>
     <p class="checknote">Static check of the commands you typed — not a live system. Run them on a RHEL 9 / Rocky 9 machine to be certain.</p>`;
}

function toggleLearn() {
  const p = $("learnPanel");
  if (!p.innerHTML.trim()) p.innerHTML = byId(state.current).lesson;
  p.hidden = !p.hidden;
}

function nextHint() {
  const hints = byId(state.current).hints || [];
  if (hintIdx >= hints.length) return;
  const div = document.createElement("div");
  div.className = "hint";
  div.innerHTML = `<strong>Hint ${hintIdx + 1}:</strong> ${esc(hints[hintIdx])}`;
  $("hintBox").appendChild(div);
  hintIdx++;
  if (hintIdx >= hints.length) $("hintBtn").disabled = true;
}

function openAnswer() {
  const t = byId(state.current);
  if (!t) return;
  $("ansTitle").textContent = `Answer key — ${t.id} ${t.title}`;
  $("ansBody").innerHTML = t.answer;
  $("answerModal").hidden = false;
  $("ansBody").scrollTop = 0;
}

function closeAnswer() {
  $("answerModal").hidden = true;
}

let term = null;
let fitAddon = null;
let termWs = null;

function termInit() {
  term = new Terminal({
    cursorBlink: true,
    fontSize: 13,
    fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace',
    theme: { background: '#0d1117', foreground: '#e6edf3', cursor: '#7ee787' },
    scrollback: 5000,
  });
  fitAddon = new FitAddon.FitAddon();
  term.loadAddon(fitAddon);
  term.open($("xterm"));
  setTimeout(() => { try { fitAddon.fit(); } catch (e) {} }, 60);
  termWs = new WebSocket(`ws://${location.host}/ws`);
  termWs.binaryType = "arraybuffer";
  termWs.onmessage = (e) => {
    if (typeof e.data === "string") term.write(e.data);
    else term.write(new Uint8Array(e.data));
  };
  termWs.onclose = () => {
    termWs = null;
    if (term) term.write("\r\n\x1b[33m[disconnected — click Reconnect]\x1b[0m\r\n");
    $("termReconnect").hidden = false;
  };
  term.onData((d) => { if (termWs && termWs.readyState === 1) termWs.send(d); });
  window.addEventListener("resize", () => { try { fitAddon.fit(); } catch (e) {} });
}

function openTerm() {
  $("termModal").hidden = false;
  if (location.protocol === "file:") {
    $("xterm").innerHTML = '<div style="color:#e6edf3;font-family:ui-monospace,monospace;padding:18px;line-height:1.7">This terminal needs the local server.<br><br>Open <b>http://127.0.0.1:8000/</b><br><br>If it is not running: <code>./lab/server.sh</code></div>';
    return;
  }
  if (!term) termInit();
  else if (!termWs) termReconnect();
  setTimeout(() => { try { fitAddon.fit(); } catch (e) {} }, 80);
}

function closeTerm() {
  // Keep the shell and SSH session alive; just hide the panel.
  $("termModal").hidden = true;
}

function termReconnect() {
  if (termWs) { try { termWs.close(); } catch (e) {} termWs = null; }
  if (term) { try { term.dispose(); } catch (e) {} term = null; fitAddon = null; }
  $("xterm").innerHTML = "";
  $("termReconnect").hidden = true;
  openTerm();
}

function init() {
  $("startBtn").onclick = startExam;
  $("submitBtn").onclick = submitExam;
  $("prevBtn").onclick = () => {
    const i = TASKS.findIndex((t) => t.id === state.current);
    if (i > 0) renderQuestion(TASKS[i - 1].id);
  };
  $("nextBtn").onclick = () => {
    const i = TASKS.findIndex((t) => t.id === state.current);
    if (i < TASKS.length - 1) renderQuestion(TASKS[i + 1].id);
    else submitExam();
  };
  $("flagBtn").onclick = () => {
    const id = state.current;
    state.flags[id] = !state.flags[id];
    save();
    renderQuestion(id);
  };
  $("answer").oninput = (e) => {
    const id = state.current;
    state.answers[id] = e.target.value;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => { save(); renderSidebar(); }, 250);
  };
  $("termBtn").onclick = openTerm;
  $("termReconnect").onclick = termReconnect;
  $("termClose").onclick = closeTerm;
  $("termModal").addEventListener("click", (e) => {
    if (e.target === $("termModal")) closeTerm();
  });
  $("checkBtn").onclick = checkAnswer;
  $("learnBtn").onclick = toggleLearn;
  $("hintBtn").onclick = nextHint;
  $("answerBtn").onclick = openAnswer;
  $("ansClose").onclick = closeAnswer;
  $("answer").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      checkAnswer();
    }
  });
  $("answerModal").addEventListener("click", (e) => {
    if (e.target === $("answerModal")) closeAnswer();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (!$("answerModal").hidden) closeAnswer();
    if (!$("termModal").hidden) closeTerm();
  });
  $("resetBtn").onclick = resetExam;
  $("resetBtn2").onclick = resetExam;

  window.addEventListener("beforeunload", (e) => {
    if (state.started && !state.submitted) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  if (state.submitted) { renderSidebar(); showResults(); return; }
  if (state.started) {
    showQuestion(state.current || TASKS[0].id);
    startTimer();
    return;
  }
  show("start");
  renderSidebar();
}

document.addEventListener("DOMContentLoaded", init);
</script>
<div id="termModal" class="modal" hidden>
  <div class="modal-card term-card">
    <div class="modal-head">
      <strong>Live terminal — root@servera</strong>
      <span class="term-note">real Rocky 9 VM</span>
      <button class="btn ghost" id="termReconnect" hidden>Reconnect</button>
      <button class="btn ghost" id="termClose">Close</button>
    </div>
    <div id="xterm"></div>
  </div>
</div>
<div id="answerModal" class="modal" hidden>
  <div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="ansTitle">
    <div class="modal-head">
      <strong id="ansTitle">Answer key</strong>
      <button class="btn ghost" id="ansClose">Close</button>
    </div>
    <div class="modal-body" id="ansBody"></div>
  </div>
</div>
</body>
</html>
"""

html_out = TEMPLATE.replace("__INSTRUCTIONS__", INSTRUCTIONS).replace("__TASKS__", payload)
OUT.write_text(html_out)
print(f"wrote {OUT} ({OUT.stat().st_size/1024:.1f} KiB), {len(TASKS)} tasks, {sum(t['points'] for t in TASKS)} points")
for t in TASKS:
    print(f"  {t['id']:>4}  {t['host']:<8} {t['points']:>3}  {t['title']}")
