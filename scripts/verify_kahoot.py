#!/usr/bin/env python3
"""
verify_kahoot.py — Diff the live Kahoot (pulled from the API) against the .xlsx that
was imported, so you can prove every question/answer/correct landed right.

Usage:
    python3 verify_kahoot.py --xlsx imported.kahoot.xlsx --live live.json

`live.json` is produced by fetch_live_kahoot.py (run through browser-harness).
It is a list of objects: {"i":N, "question":"...", "choices":["..."], "correct":["..."]}

By default it aligns the LAST len(xlsx) live questions with the xlsx rows in order
(imported questions are appended after any pre-existing intro questions).
Use --from-top to align from question 1 instead.

Exit 0 if all match, 1 on any mismatch.
"""
import argparse, json, sys

def read_xlsx(path):
    from openpyxl import load_workbook
    ws = load_workbook(path).active
    out = []
    r = 9
    while ws.cell(r,2).value:
        q = str(ws.cell(r,2).value).strip()
        answers = [ws.cell(r,c).value for c in range(3,7)]
        answers = [str(x).strip() for x in answers if x is not None and str(x).strip()]
        correct_col = str(ws.cell(r,8).value or '')
        idxs = [int(x) for x in correct_col.replace(' ','').split(',') if x]
        correct = [answers[i-1] for i in idxs if 1 <= i <= len(answers)]
        out.append({'q':q,'choices':answers,'correct':sorted(correct)})
        r += 1
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xlsx', required=True)
    ap.add_argument('--live', required=True)
    ap.add_argument('--from-top', action='store_true')
    a = ap.parse_args()

    src = read_xlsx(a.xlsx)
    live_raw = json.load(open(a.live, encoding='utf-8'))
    live = [{'q':(x.get('question') or x.get('t') or '').strip(),
             'choices':[str(c).strip() for c in (x.get('choices') or [])],
             'correct':sorted(str(c).strip() for c in (x.get('correct') or []))}
            for x in live_raw]

    if len(live) < len(src):
        print(f"❌ live has {len(live)} questions, fewer than {len(src)} in xlsx", file=sys.stderr)
        sys.exit(1)

    window = live[:len(src)] if a.from_top else live[len(live)-len(src):]
    bad = []
    for n,(s,l) in enumerate(zip(src, window), 1):
        if s['q'] != l['q'] or s['choices'] != l['choices'] or s['correct'] != l['correct']:
            bad.append((n,s,l))

    if not bad:
        print(f"✅ ALL {len(src)} questions match (text, answers, correct). live total = {len(live)}.")
        sys.exit(0)
    print(f"❌ {len(bad)} mismatch(es):")
    for n,s,l in bad:
        if s['q'] != l['q']:        print(f"  #{n} TEXT     src={s['q'][:40]!r} live={l['q'][:40]!r}")
        if s['choices']!=l['choices']: print(f"  #{n} CHOICES  src={s['choices']} live={l['choices']}")
        if s['correct']!=l['correct']: print(f"  #{n} CORRECT  src={s['correct']} live={l['correct']}")
    sys.exit(1)

if __name__ == '__main__':
    main()
