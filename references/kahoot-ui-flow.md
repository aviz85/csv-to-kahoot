# Kahoot import — UI flow, selectors & gotchas

Field notes from a real 54-question import (Jun 2026). Read before re-driving the browser.

## The exact UI path (editor)
1. Open the kahoot in the editor: `https://create.kahoot.it/creator/<id>`.
2. Bottom-left **`+ Add`** button → opens a panel with tabs: **Add | Find | Generate | Import**.
3. Click the **Import** tab (top of that panel, `top < 200`px).
4. Click **Import spreadsheet** (bottom of the Import pane; above it is "Import slides" which is for PPT/PDF — not what we want).
5. Dialog **"Import kahoot from spreadsheet"**: has *Download our template*, a **Select file** button, and a hidden `input[type=file]` with
   `accept="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"`.
   Set the file straight onto that input (CDP `setFileInputFiles`) — don't fight the OS picker.
6. **Upload** button activates once a file is attached → click it.
7. Success dialog: *"N questions have been imported"* → click **Add questions**. They are **appended** after existing questions.

## The official template (bundled: `references/KahootQuizTemplate.xlsx`)
- One sheet. Instructions in rows 1–7. **Headers in row 8** (B–H). **Data starts row 9.**
- Columns: A=row number, **B=Question (≤120)**, **C–F=Answers (≤75 each)**, **G=Time** (5/10/20/30/60/90/120/240), **H=Correct** (e.g. `1` or `1,3`).
- Always fill *this* file rather than a hand-built workbook — the importer is picky; the bundled template is known-good. `csv_to_kahoot.py` does exactly this and clears the leftover example/numbered rows.

## Gotchas (cost real time)
- **Max import file size: 1 MB.** 54 Hebrew questions ≈ 36 KB, so fine.
- **Browser not connected?** browser-harness needs remote debugging: `chrome://inspect/#remote-debugging` → tick "Allow remote debugging for this browser instance". The Claude Chrome *extension* was NOT connected in this session — browser-harness (CDP) was the working path.
- **Login is the user's job.** Never type passwords. Have them sign into the target account first.
- **The active CDP tab drifts** (user clicks around). Re-attach explicitly: `list_tabs()` → find `create.kahoot.it/creator` → `switch_tab(targetId)`. Don't trust that the last tab is still focused.
- **Click reliability:** pixel clicks from screenshots were flaky. Reliable pattern = JS `getBoundingClientRect()` on the element by its text → `click_at_xy(center)`. (`click_text()` in `import_via_browser.py`.)
- **Empty trailing question:** a fresh draft often has one blank placeholder question ("Question", no answers). Imports append *after* it, leaving a hole. Select it → **Delete** (confirm) → then Save. A kahoot won't host with an incomplete question.
- **Dedup:** if some questions already exist, exclude them from the CSV before converting (the importer won't dedup). Read the existing question titles from the nav first.

## Verifying correctness (authoritative)
- `GET /rest/kahoots/<id>` returns the full model **but needs a Bearer token** — cookies alone give `403 FORBIDDEN`.
- The editor's JWT lives in `localStorage` of the `create.kahoot.it` origin: grab the first value matching `eyJ…\.eyJ…\..+`. `fetch_live_kahoot.py` does this and dumps `{question, choices, correct}` per question.
- Question text is under **`question`** (older kahoots) or `title`; answers under `choices[].answer`, correctness under `choices[].correct`. `fetch_live_kahoot.py` handles both.
- Diff live vs the imported xlsx with `verify_kahoot.py` (aligns the last N live questions = the appended ones).
