# csv-to-kahoot

Turn a **CSV of quiz questions** into a **Kahoot!** quiz — reliably, dozens of questions at once,
using Kahoot's spreadsheet **bulk import** instead of clicking through each question by hand.

![CSV to Kahoot](assets/hero.png)

It's packaged as a [Claude Code](https://claude.com/claude-code) skill, but the scripts are plain
Python and work standalone.

🌐 **Site:** https://aviz85.github.io/csv-to-kahoot/

---

## Why

Adding 50+ questions through Kahoot's editor one card at a time is slow and error-prone.
Kahoot has a spreadsheet importer — but its template is picky and there's no easy way to
*verify* afterward that every question, answer, and correct flag landed right.

This wraps the whole loop: **CSV → official template → browser import → API-verified.**

## What's inside

```
csv-to-kahoot/
├── SKILL.md                      # Claude Code skill manifest + workflow
├── scripts/
│   ├── csv_to_kahoot.py          # CSV → Kahoot .xlsx (fills the official template)
│   ├── import_via_browser.py     # drives the Kahoot import UI (browser automation)
│   ├── fetch_live_kahoot.py      # pulls the saved kahoot from the REST API
│   └── verify_kahoot.py          # diffs live kahoot vs your CSV — exit 0 / 1
└── references/
    ├── KahootQuizTemplate.xlsx   # Kahoot's official import template (bundled)
    ├── sample.csv                # example
    └── kahoot-ui-flow.md         # exact selectors + gotchas from a real import
```

## CSV format

Header row required. Column names are flexible (case-insensitive; aliases supported):

```csv
question,answer1,answer2,answer3,answer4,correct,time
Which rarity is the highest?,Epic,Mythic,Legendary,Super Rare,3,20
What does Poco's Super do?,Fires missiles,Heals the team,Turns invisible,Freezes enemies,B,20
```

- **`correct`** (required) accepts a number `1–4`, a letter `A–D`, a Hebrew letter `א–ד`,
  or the **exact answer text**. Multiple correct answers → separate with `;` `|` `/` (e.g. `1;3`).
- **`time`** optional (default `20`; must be one of 5/10/20/30/60/90/120/240 — snapped if not).
- Full RTL / Hebrew supported.

## Quick start

```bash
# 1) CSV → Kahoot xlsx  (add --strip-parens to drop "(Legendary)"-style answer keys)
python3 scripts/csv_to_kahoot.py my_questions.csv -o out.kahoot.xlsx
```

Then in Kahoot (signed into your own account), open or create a kahoot and either:

**A. Manual** — `+ Add → Import → Import spreadsheet → upload out.kahoot.xlsx → Add questions`.

**B. Automated** (via [browser-harness](https://github.com/browser-use/browser-harness)):

```bash
KAHOOT_XLSX=$(pwd)/out.kahoot.xlsx browser-harness < scripts/import_via_browser.py
```

Verify everything landed correctly:

```bash
LIVE_OUT=/tmp/live.json browser-harness < scripts/fetch_live_kahoot.py
python3 scripts/verify_kahoot.py --xlsx out.kahoot.xlsx --live /tmp/live.json
# ✅ ALL N questions match (text, answers, correct).
```

## Requirements

- Python 3 + `openpyxl` (`pip3 install openpyxl`) — for the converter & verifier.
- Browser automation (optional) uses [browser-harness](https://github.com/browser-use/browser-harness)
  driving a Chrome you're already logged into. You sign in yourself; the scripts never touch passwords.

## Notes & gotchas

- Kahoot import file limit is **1 MB** (plenty — ~50 questions ≈ 40 KB).
- The importer **does not de-duplicate** — remove already-present questions from your CSV first.
- A fresh draft may carry one empty placeholder question; delete it before saving.
- Verifying via `/rest/kahoots/<id>` needs the editor's bearer token; `fetch_live_kahoot.py`
  lifts it from `localStorage` of the open Kahoot tab.

See [`references/kahoot-ui-flow.md`](references/kahoot-ui-flow.md) for every selector and field note.

## License

[MIT](LICENSE) © Aviz (אביץ)
