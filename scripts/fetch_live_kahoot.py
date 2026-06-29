# fetch_live_kahoot.py — pull the saved Kahoot's questions from the REST API (authoritative)
# and write them to JSON for verify_kahoot.py.
# Run as:  LIVE_OUT=/abs/live.json browser-harness < fetch_live_kahoot.py
# Optional: KAHOOT_ID=<uuid>  (else taken from the current creator tab URL)
#
# The /rest/kahoots/<id> endpoint needs the editor's Bearer token (cookies alone → 403),
# so we lift the JWT out of localStorage of the create.kahoot.it tab.
import os, json, time

OUT = os.environ.get("LIVE_OUT", "live.json")
KID = os.environ.get("KAHOOT_ID")

# make sure we're on a create.kahoot.it tab (localStorage is origin-scoped)
tab = next((t for t in list_tabs() if "create.kahoot.it" in t.get("url","")), None)
assert tab, "open a create.kahoot.it tab first"
switch_tab(tab["targetId"]); time.sleep(1)
if not KID:
    url = page_info().get("url","")
    assert "/creator/" in url, "no KAHOOT_ID and current tab is not /creator/<id>"
    KID = url.split("/creator/")[1].split("?")[0].split("/")[0]

data = js(r"""
return (async function(){
  var id=%r, tok=null, ks=Object.keys(localStorage);
  for (var i=0;i<ks.length;i++){ var v=localStorage.getItem(ks[i]);
    var m=v && v.match(/eyJ[A-Za-z0-9_\-]+\.eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+/);
    if(m){tok=m[0];break;} }
  if(!tok) return {error:'no JWT in localStorage'};
  var r=await fetch('/rest/kahoots/'+id,{credentials:'include',headers:{'Authorization':'Bearer '+tok}});
  if(!r.ok) return {error:'HTTP '+r.status, body:(await r.text()).slice(0,150)};
  var j=await r.json();
  return {title:j.title, questions:(j.questions||[]).map(function(q,i){
    return {i:i+1,
      question:((q.question||q.title||'')+'').replace(/<[^>]+>/g,''),
      choices:(q.choices||[]).map(function(c){return (c.answer||'').replace(/<[^>]+>/g,'');}),
      correct:(q.choices||[]).filter(function(c){return c.correct;}).map(function(c){return (c.answer||'').replace(/<[^>]+>/g,'');})
    };
  })};
})();
""" % KID)

if data.get("error"):
    print("ERROR:", data["error"], data.get("body","")); raise SystemExit(1)
with open(OUT,"w",encoding="utf-8") as f:
    json.dump(data["questions"], f, ensure_ascii=False)
print(f"wrote {OUT} — title={data.get('title')!r}, {len(data['questions'])} questions")
