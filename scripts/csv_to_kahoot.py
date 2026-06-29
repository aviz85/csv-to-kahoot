#!/usr/bin/env python3
"""
csv_to_kahoot.py — Convert a CSV of quiz questions into a Kahoot bulk-import .xlsx
(filled into Kahoot's official template, so the importer accepts it cleanly).

CSV format (header row required, column names are case-insensitive & flexible):
    question, answer1, answer2, answer3, answer4, correct, time
Aliases accepted:
    question : q, title
    answer1..4: a1..a4, ans1..ans4, option1..4
    correct  : answer, right, correct_answer   (REQUIRED)
    time     : time_limit, seconds, sec        (optional, default 20)

`correct` accepts (single OR multiple for multi-select):
    - a number 1..4            e.g. "3"
    - a letter A..D / a..d     e.g. "C"
    - a Hebrew letter א..ד     e.g. "ג"
    - the exact answer text     e.g. "לג'נדרי"
    - multiple, separated by ; | or /     e.g. "1;3"  or "A|C"

Flags:
    -o / --output PATH     output xlsx (default: <input>.kahoot.xlsx)
    --template PATH        Kahoot template (default: bundled official template)
    --default-time N       time limit seconds when not in CSV (default 20)
    --strip-parens         remove anything in (...) / （...） from questions & answers
                           (handy when porting docs where the answer key was in parens)
    --max-answer-warn N    warn if an answer exceeds N chars (default 75, Kahoot's limit)

Exit code 0 on success, 1 on validation error.
"""
import argparse, csv, os, re, sys

HEB_LETTERS = {'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6}
VALID_TIMES = {5,10,20,30,60,90,120,240}

def norm_key(k):
    return re.sub(r'[\s_]+','', (k or '').strip().lower())

ALIASES = {
    'question':'question','q':'question','title':'question',
    'correct':'correct','answer':'correct','right':'correct','correctanswer':'correct',
    'time':'time','timelimit':'time','seconds':'time','sec':'time',
}
for i in range(1,7):
    for pre in ('answer','a','ans','option','opt'):
        ALIASES[f'{pre}{i}'] = f'answer{i}'

def strip_parens(s):
    if not s: return s
    s = re.sub(r'[\(（][^)）]*[\)）]', '', s)
    s = re.sub(r'\s+([?!.,:;])', r'\1', s)   # drop space left before punctuation
    return re.sub(r'\s{2,}',' ', s).strip()

def parse_correct(raw, answers):
    """Return sorted list of 1-based indices."""
    raw = (raw or '').strip()
    if not raw:
        return []
    parts = re.split(r'[;|/]+', raw)
    out = []
    for p in parts:
        p = p.strip()
        if not p: continue
        idx = None
        if p.isdigit():
            idx = int(p)
        elif len(p)==1 and p.upper() in 'ABCDEF':
            idx = ord(p.upper())-ord('A')+1
        elif p in HEB_LETTERS:
            idx = HEB_LETTERS[p]
        else:
            # match by exact answer text (case-insensitive, trimmed)
            for i,a in enumerate(answers,1):
                if a.strip().lower()==p.lower():
                    idx = i; break
        if idx is None or idx<1 or idx>len(answers) or not answers[idx-1].strip():
            raise ValueError(f"cannot resolve correct answer {p!r} against answers {answers}")
        out.append(idx)
    return sorted(set(out))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input')
    ap.add_argument('-o','--output')
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument('--template', default=os.path.join(here,'..','references','KahootQuizTemplate.xlsx'))
    ap.add_argument('--default-time', type=int, default=20)
    ap.add_argument('--strip-parens', action='store_true')
    ap.add_argument('--max-answer-warn', type=int, default=75)
    a = ap.parse_args()

    try:
        from openpyxl import load_workbook
    except ImportError:
        print("ERROR: openpyxl not installed → pip3 install openpyxl", file=sys.stderr); sys.exit(1)

    out = a.output or (os.path.splitext(a.input)[0] + '.kahoot.xlsx')

    rows = []
    with open(a.input, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            print("ERROR: empty CSV / no header row", file=sys.stderr); sys.exit(1)
        keymap = {fn: ALIASES.get(norm_key(fn)) for fn in reader.fieldnames}
        for li, row in enumerate(reader, start=2):
            rec = {}
            for fn,v in row.items():
                tgt = keymap.get(fn)
                if tgt: rec[tgt] = (v or '').strip()
            q = rec.get('question','')
            answers = [rec.get(f'answer{i}','') for i in range(1,7)]
            answers = [x for x in answers if x is not None]
            # trim trailing empties
            while answers and not answers[-1].strip(): answers.pop()
            if a.strip_parens:
                q = strip_parens(q)
                answers = [strip_parens(x) for x in answers]
            if not q and not any(answers):
                continue  # blank line
            rows.append((li, q, answers, rec.get('correct',''), rec.get('time','')))

    if not rows:
        print("ERROR: no question rows found", file=sys.stderr); sys.exit(1)

    errors, warns, built = [], [], []
    for li,q,answers,correct_raw,time_raw in rows:
        if not q:
            errors.append(f"line {li}: empty question"); continue
        if len(q) > 120:
            errors.append(f"line {li}: question {len(q)} chars > 120: {q[:40]}…")
        filled = [x for x in answers if x.strip()]
        if len(filled) < 2:
            errors.append(f"line {li}: needs ≥2 answers (got {len(filled)})"); continue
        for x in filled:
            if len(x) > a.max_answer_warn:
                warns.append(f"line {li}: answer {len(x)} chars > {a.max_answer_warn}: {x[:40]}…")
        try:
            correct = parse_correct(correct_raw, answers)
        except ValueError as e:
            errors.append(f"line {li}: {e}"); continue
        if not correct:
            errors.append(f"line {li}: no correct answer specified"); continue
        t = a.default_time
        if time_raw:
            try: t = int(float(time_raw))
            except: warns.append(f"line {li}: bad time {time_raw!r}, using {t}")
        if t not in VALID_TIMES:
            nearest = min(VALID_TIMES, key=lambda v: abs(v-t))
            warns.append(f"line {li}: time {t} not allowed, using {nearest}"); t = nearest
        built.append((q, answers[:4], correct, t))

    for w in warns: print("WARN:", w, file=sys.stderr)
    if errors:
        print(f"\n{len(errors)} ERROR(S) — nothing written:", file=sys.stderr)
        for e in errors: print("  -", e, file=sys.stderr)
        sys.exit(1)

    wb = load_workbook(a.template); ws = wb.active
    r = 9  # Kahoot template: headers row 8, data starts row 9
    for i,(q,answers,correct,t) in enumerate(built, 1):
        ws.cell(r,1,i); ws.cell(r,2,q)
        for j in range(4):
            ws.cell(r,3+j, answers[j] if j < len(answers) else None)
        ws.cell(r,7,t)
        ws.cell(r,8, ",".join(str(c) for c in correct))
        r += 1
    for rr in range(r, ws.max_row+1):       # clear leftover template rows
        for c in range(1,9): ws.cell(rr,c).value = None
    wb.save(out)
    print(f"✅ wrote {out} — {len(built)} questions ready for Kahoot import")

if __name__ == '__main__':
    main()
