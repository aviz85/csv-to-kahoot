---
name: csv-to-kahoot
description: Build a Kahoot quiz from a CSV (or similar spreadsheet) of questions and bulk-import it into a Kahoot draft, then verify every question/answer/correct landed right. Use when the user wants to add many questions to Kahoot, turn a CSV/Excel/Sheet/Google-Form/question-bank into a Kahoot, "import questions to kahoot", "create a kahoot from this list", "תכניס שאלות לקהוט", "תבנה קהוט מהקובץ", or port a quiz doc into Kahoot. Handles cleaning (strip parenthetical answer keys), the official template format, the browser import flow, and API-based verification.
---

# csv-to-kahoot

Turn a CSV of questions into a Kahoot quiz — reliably, for dozens of questions at once,
using Kahoot's spreadsheet **bulk import** (one upload) instead of clicking each question.

Three small, tested scripts (`scripts/`) + the official template & field notes (`references/`).

## CSV format
Header row required; column names are flexible (case-insensitive):

```
question,answer1,answer2,answer3,answer4,correct,time
איזו נדירות היא הכי גבוהה?,אפי,מיתי,לג'נדרי,סופר נדיר,3,20
מה עושה הסופר של פוקו?,משגר טילים,מרפא את הצוות,הופך לבלתי נראה,מקפיא,B,20
```
- `correct` (**required**) accepts: a number `1–4`, a letter `A–D`, a Hebrew letter `א–ד`,
  or the **exact answer text**. Multiple correct → separate with `;` `|` `/` (e.g. `1;3`).
- `time` optional (default 20; must be 5/10/20/30/60/90/120/240 — snapped if not).
- See `references/sample.csv`. Aliases: `q/title`, `a1../ans1../option1..`, `answer/right`, `sec/seconds`.

## Workflow

### 1. CSV → Kahoot xlsx
```bash
python3 ~/.claude/skills/csv-to-kahoot/scripts/csv_to_kahoot.py INPUT.csv -o out.kahoot.xlsx
# add --strip-parens when answers/questions carry parenthetical keys like "לג'נדרי (Legendary)"
```
Validates lengths (Q≤120, answer≤75), resolves `correct`, fills the official template. Stops on any error.

### 2. Sign in & open the target kahoot (user does login)
The user signs into the Kahoot account, opens the kahoot in the editor
(`https://create.kahoot.it/creator/<id>`), or creates a new one.
**Check existing questions first** (read the left nav) and remove any duplicates from the CSV before step 1 — the importer does **not** dedup.

### 3. Import (browser)
Preferred — drive it with browser-harness (it's the working path; the Claude Chrome extension may be unconnected):
```bash
KAHOOT_XLSX=/abs/out.kahoot.xlsx browser-harness < ~/.claude/skills/csv-to-kahoot/scripts/import_via_browser.py
# optional: KAHOOT_CREATOR_URL=https://create.kahoot.it/creator/<id>
```
This runs: `+ Add → Import → Import spreadsheet → upload → Upload → Add questions`, and prints the new total.
Manual fallback & every selector/gotcha: `references/kahoot-ui-flow.md`.

### 4. Clean up & save
If the draft had a blank trailing question, select it → **Delete** → confirm. Then click **Save**.

### 5. Verify (authoritative)
```bash
LIVE_OUT=/tmp/live.json browser-harness < ~/.claude/skills/csv-to-kahoot/scripts/fetch_live_kahoot.py
python3 ~/.claude/skills/csv-to-kahoot/scripts/verify_kahoot.py --xlsx out.kahoot.xlsx --live /tmp/live.json
```
Pulls the saved kahoot from `/rest/kahoots/<id>` (lifts the editor JWT from localStorage) and diffs
the appended questions against the xlsx — exit 0 = perfect, 1 = lists each mismatch.

## Notes
- Browser blocked? Enable remote debugging: `chrome://inspect/#remote-debugging` → "Allow remote debugging for this browser instance".
- Never type passwords — login is the user's. The CDP tab can drift; the scripts re-attach to the creator tab.
- Hebrew/RTL: write plain text, no bidi control characters (per repo rule).
- To go from a **PDF/Doc** instead of CSV: extract the questions to the CSV format above (one row per question), then follow the same workflow.
