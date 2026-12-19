#!/usr/bin/env python3
import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Run one Meshy Image-to-3D task and download the result.

Key is read from ~/.config/meshy/api_key and only ever sent to api.meshy.ai
in the Authorization header; it is never printed or written anywhere else.

usage: python3 -I scripts/meshy_image_to_3d.py <image.png> <label> [--ultra 4k|2k|none]
Spends credits: mesh-only Meshy 7.5 = 20, +5 for ultra geometry.
"""
import base64, json, os, sys, time, urllib.request, urllib.error

API = "https://api.meshy.ai/openapi/v1"
ROOT = _ROOT
KEY = open(os.path.expanduser("~/.config/meshy/api_key")).read().strip()

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} on {method} {path}: {e.read().decode()[:400]}")

def fetch(url, dest):
    with urllib.request.urlopen(url, timeout=300) as r, open(dest, "wb") as f:
        f.write(r.read())

img, label = sys.argv[1], sys.argv[2]
ultra = sys.argv[sys.argv.index("--ultra") + 1] if "--ultra" in sys.argv else "4k"
uri = "data:image/png;base64," + base64.b64encode(open(img, "rb").read()).decode()
body = {
    "image_url": uri,
    "ai_model": "latest",            # Meshy 7.5
    "should_texture": False,         # mesh only: we paint it, and it's 10 credits cheaper
    "should_remesh": False,          # docs: false = highest-quality geometry
    "image_enhancement": False,      # keep the design as drawn
    "target_formats": ["stl", "glb"],
    "multi_view_thumbnails": True,
}
if ultra in ("2k", "4k"): body["geometry_resolution"] = ultra

bal0 = call("GET", "/balance")["balance"]
task = call("POST", "/image-to-3d", body)["result"]
out = os.path.join(ROOT, "exports/meshy", f"{label}_{task[:8]}")
os.makedirs(out, exist_ok=True)
json.dump({k: v for k, v in body.items() if k != "image_url"} | {"input": img, "task_id": task},
          open(os.path.join(out, "request.json"), "w"), indent=1)
print(f"task {task} created; balance before {bal0}", flush=True)

last = None
while True:
    t = call("GET", f"/image-to-3d/{task}")
    if (t["status"], t.get("progress")) != last:
        print(f"  {t['status']:11s} {t.get('progress', 0):3d}%", flush=True); last = (t["status"], t.get("progress"))
    if t["status"] in ("SUCCEEDED", "FAILED", "CANCELED"): break
    time.sleep(10)

if t["status"] != "SUCCEEDED":
    sys.exit(f"task ended {t['status']}: {t.get('task_error')}  (failed tasks are refunded)")
for fmt, url in t.get("model_urls", {}).items():
    if fmt in ("stl", "glb") and url: fetch(url, os.path.join(out, f"model.{fmt}"))
for view, url in (t.get("thumbnail_urls") or {}).items():
    if url: fetch(url, os.path.join(out, f"thumb_{view}.png"))
if t.get("thumbnail_url"): fetch(t["thumbnail_url"], os.path.join(out, "thumb.png"))
bal1 = call("GET", "/balance")["balance"]
print(f"SUCCEEDED: consumed {t.get('consumed_credits')} credits; balance {bal0} -> {bal1}")
print(f"saved to {out}: {sorted(os.listdir(out))}")
