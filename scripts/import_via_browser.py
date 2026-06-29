# import_via_browser.py — drive Kahoot's spreadsheet import via browser-harness.
# Run as:  KAHOOT_XLSX=/abs/path.xlsx browser-harness < import_via_browser.py
# Optional: KAHOOT_CREATOR_URL=https://create.kahoot.it/creator/<id>  (else uses an open creator tab)
#
# Helpers (js, click_at_xy, upload_file, list_tabs, switch_tab, goto_url, wait_for_load,
# capture_screenshot, page_info) are pre-imported by browser-harness.
import os, time

XLSX = os.environ.get("KAHOOT_XLSX")
assert XLSX and os.path.exists(XLSX), f"set KAHOOT_XLSX to an existing file (got {XLSX!r})"
CREATOR_URL = os.environ.get("KAHOOT_CREATOR_URL")

def click_text(substr, top_lt=None, top_gt=None, exact=False):
    """Click the center of the first element whose text matches substr (filtered by y)."""
    r = js(r"""
    var s=%r, exact=%s, topLt=%s, topGt=%s;
    var els=Array.from(document.querySelectorAll('button,a,div,span,li,label'));
    var m=els.filter(function(e){
      var t=(e.innerText||'').trim();
      var ok = exact ? t===s : t.indexOf(s)>=0;
      if(!ok||t.length>120) return false;
      var r=e.getBoundingClientRect();
      if(r.width<=0||r.height<=0) return false;
      if(topLt!==null && r.top>=topLt) return false;
      if(topGt!==null && r.top<=topGt) return false;
      return true;
    });
    // prefer the deepest (smallest) matching element
    m.sort(function(a,b){return (a.getBoundingClientRect().width*a.getBoundingClientRect().height)-(b.getBoundingClientRect().width*b.getBoundingClientRect().height);});
    if(!m.length) return null;
    var e=m[0]; e.scrollIntoView({block:'center'}); var rr=e.getBoundingClientRect();
    return {x:Math.round(rr.left+rr.width/2), y:Math.round(rr.top+rr.height/2)};
    """ % (substr, str(exact).lower(),
           'null' if top_lt is None else top_lt,
           'null' if top_gt is None else top_gt))
    if not r:
        raise RuntimeError(f"could not find clickable text: {substr!r}")
    click_at_xy(r['x'], r['y'])
    return r

# 1) get onto the creator tab
if CREATOR_URL:
    goto_url(CREATOR_URL); wait_for_load(); time.sleep(3)
else:
    tab = next((t for t in list_tabs() if "create.kahoot.it/creator" in t.get("url","")), None)
    assert tab, "no Kahoot creator tab open — open the kahoot in the editor first, or set KAHOOT_CREATOR_URL"
    switch_tab(tab["targetId"]); time.sleep(1)
print("on:", page_info().get("url"))

# 2) Add -> Import tab -> Import spreadsheet
click_text("Add", exact=True);                time.sleep(1.5)
click_text("Import", top_lt=200);             time.sleep(1.5)
click_text("Import spreadsheet");             time.sleep(1.5)

# 3) upload the file into the hidden file input
upload_file("input[type=file]", XLSX);        time.sleep(2)

# 4) click Upload (becomes active once a file is attached)
click_text("Upload", exact=True);             time.sleep(4)

# 5) success dialog -> read count, then Add questions
count = js(r"""var m=(document.body.innerText.match(/(\d+)\s+questions have been imported/));return m?m[1]:null;""")
print("imported count reported:", count)
click_text("Add questions");                  time.sleep(4)

shot = capture_screenshot()
total = js(r"""
var seen={}; Array.from(document.querySelectorAll('*')).forEach(function(e){
  var t=(e.innerText||'').trim(); var r=e.getBoundingClientRect();
  if(/^\d+\s+Quiz/.test(t) && r.width<260 && r.width>80 && t.split('Quiz').length===2){
    var mm=t.match(/^(\d+)/); if(mm) seen[mm[1]]=1; }
});
return Object.keys(seen).length;
""")
print("DONE. total questions in kahoot now:", total, "| screenshot:", shot)
print("NOTE: if the draft had a trailing EMPTY question, delete it (select it -> Delete), then Save.")
