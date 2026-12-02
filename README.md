# RHCSA (EX200) — Exam Simulator

## Open it

```bash
cd ~/redhattest
./lab/server.sh          # starts the page + the real terminal bridge
xdg-open http://127.0.0.1:8000/
```

Open **http://127.0.0.1:8000/** in the browser. Do not open the HTML file
directly: the embedded real terminal needs the local server.

## What it does

- Looks and flows like the exam portal: top bar, countdown, question list, two systems (`servera` / `serverb`).
- **22 performance tasks**, **3-hour timer**, **300 points**, pass mark **210**.
- Answer box per task styled as a terminal; answers autosave in the browser.
- **Learn this task** — why it matters, step-by-step, every command explained, how to verify, common mistakes, progressive hints.
- **Check my answer** — shows which required elements you are missing and warns about common mistakes.
- **Show answer** — full answer key, available after a check or in study mode.
- **Live terminal** — a real root shell on the Rocky 9 VM, inside the page.
- **All answers (in order)** — Q1 → Q22, exact commands, verify, mistakes, print-friendly.
- **Real exam vs this lab** — exam-day walkthrough and a ✅/⚠️/❌ fidelity map.
- Flag questions, jump around, see progress.
- On submit: tick the tasks you actually completed, see your score out of 300, and expand the answer key for each task.
- **Study mode** checkbox on the start screen shows the answer before submitting.
- Refresh-safe: answers and the running timer survive a page reload.

## One honest limit

This simulates the **exam interface and timing**, and it teaches and checks your commands. It does **not** execute Linux commands — a browser file cannot run a Linux system. "Check my answer" validates what you typed (required elements and common mistakes), not the state of a real machine.

For real execution, use a RHEL 9 / Rocky 9 VM and run `grade.sh` there. A single-VM lab can be set up on request.

## Files

| File | Purpose |
|---|---|
| `EX200-exam-simulator.html` | **The exam.** Open via `http://127.0.0.1:8000/`. |
| `EX200-answers-in-order.html` | Q1 → Q22 answers, exact command order. |
| `EX200-memorize-vs-understand.html` | What to recall exactly vs what to be able to explain, plus a quick sheet. |
| `EX200-real-exam-vs-lab.html` | Exam-day walkthrough and the ✅/⚠️/❌ fidelity map. |
| `EX200-practice-exam.md` | Same exam as plain text. |
| `EX200-practice-answers.md` | Full answer key. |
| `grade.sh` | Optional auto-grader to run on a real RHEL/Rocky system. |
| `build_simulator.py` | Regenerates the HTML from the two markdown files. |

## Regenerate after editing the exam

```bash
cd ~/redhattest
python3 build_simulator.py
```
