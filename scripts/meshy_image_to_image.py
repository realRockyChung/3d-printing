#!/usr/bin/env python3
import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Run one Meshy Image-to-Image task and download the image.
Key is read from ~/.config/meshy/api_key and only sent to api.meshy.ai in the
Authorization header; never printed or written anywhere else.
usage: python3 -I scripts/meshy_image_to_image.py <label> <model> <prompt.txt> <ref1.png> [ref2 ...]
nano-banana-2 = 6 credits per request."""
import base64, json, os, sys, time, urllib.request, urllib.error
API="https://api.meshy.ai/openapi/v1"; ROOT=_ROOT
KEY=open(os.path.expanduser("~/.config/meshy/api_key")).read().strip()
def call(method,path,body=None):
    req=urllib.request.Request(API+path,method=method,data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization":f"Bearer {KEY}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code} on {method} {path}: {e.read().decode()[:400]}")
label,model,ptxt=sys.argv[1],sys.argv[2],sys.argv[3]; refs=sys.argv[4:]
prompt=open(ptxt).read().strip()
def uri(p):
    ext=os.path.splitext(p)[1].lower().lstrip("."); mime="jpeg" if ext in ("jpg","jpeg") else ext
    return f"data:image/{mime};base64,"+base64.b64encode(open(p,"rb").read()).decode()
bal0=call("GET","/balance").get("balance")
body={"ai_model":model,"prompt":prompt,"reference_image_urls":[uri(p) for p in refs],"aspect_ratio":"1:1"}
task=call("POST","/image-to-image",body)["result"]; print(f"task {task} created; balance before {bal0}",flush=True)
last=None
while True:
    t=call("GET",f"/image-to-image/{task}")
    if (t["status"],t.get("progress"))!=last: print(f"  {t['status']:11s} {t.get('progress',0):3d}%",flush=True); last=(t["status"],t.get("progress"))
    if t["status"] in ("SUCCEEDED","FAILED","CANCELED"): break
    time.sleep(5)
if t["status"]!="SUCCEEDED": sys.exit(f"task ended {t['status']}: {t.get('task_error')}")
out=os.path.join(ROOT,"exports","meshy",f"{label}_{task[:8]}"); os.makedirs(out,exist_ok=True)
for i,u in enumerate(t.get("image_urls") or []):
    with urllib.request.urlopen(u,timeout=300) as r, open(os.path.join(out,f"image_{i}.png"),"wb") as f: f.write(r.read())
json.dump({"task_id":task,"ai_model":model,"prompt":prompt,"refs":refs},open(os.path.join(out,"request.json"),"w"),indent=1)
bal1=call("GET","/balance").get("balance")
print(f"SUCCEEDED: consumed {t.get('consumed_credits')} credits; balance {bal0} -> {bal1}; saved to {out}: {sorted(os.listdir(out))}")
