#!/usr/bin/env python3
"""Manage client preview links on the Cloudflare Worker (see /preview-worker).

Env: PREVIEW_BASE   e.g. https://client-previews.<you>.workers.dev
     PREVIEW_ADMIN_KEY   the ADMIN_KEY secret set on the Worker

  preview.py publish <folder> --business "קפה דוגמה" [--password 4821] [--days 7] [--phone 050...]
  preview.py list
  preview.py revoke <token>      # link dies instantly
  preview.py extend <token> --days 7
  preview.py delete <token>      # removes the files too
  preview.py status <token>      # views, first/last view

Every publish is appended to previews_ledger.json (next to the cwd) so you can see who got what.
"""
import argparse, base64, json, mimetypes, os, pathlib, secrets, sys, time, urllib.request, urllib.error

MAX_FILE = 20 * 1024 * 1024


def req(method, path, body=None):
    base = os.environ.get("PREVIEW_BASE", "").rstrip("/")
    key = os.environ.get("PREVIEW_ADMIN_KEY", "")
    if not base or not key:
        sys.exit("set PREVIEW_BASE and PREVIEW_ADMIN_KEY first (see preview-worker/README.md)")
    r = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                               headers={"authorization": "Bearer " + key, "content-type": "application/json", "user-agent": "site-prospector/1.0"})
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:300]}")


def collect(folder):
    root = pathlib.Path(folder)
    files = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and not any(part.startswith(".") for part in p.relative_to(root).parts):
            if p.stat().st_size > MAX_FILE:
                sys.exit(f"{p} is over 20MB; compress it")
            t = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            if p.suffix == ".woff2": t = "font/woff2"
            files[str(p.relative_to(root)).replace(os.sep, "/")] = {"type": t, "b64": base64.b64encode(p.read_bytes()).decode()}
    if "index.html" not in files:
        sys.exit("folder needs an index.html")
    return files


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("publish"); p.add_argument("folder"); p.add_argument("--business", required=True)
    p.add_argument("--password", nargs="?", const="auto", default=None); p.add_argument("--days", type=float, default=7)
    p.add_argument("--phone", default=""); p.add_argument("--note", default=""); p.add_argument("--token", default="", help="update an existing link in place")
    sub.add_parser("list")
    for c in ("revoke", "delete", "status"):
        sub.add_parser(c).add_argument("token")
    e = sub.add_parser("extend"); e.add_argument("token"); e.add_argument("--days", type=float, default=7)
    a = ap.parse_args()

    if a.cmd == "publish":
        token = a.token or secrets.token_urlsafe(18)
        pw = None
        if a.password == "auto": pw = str(secrets.randbelow(9000) + 1000)
        elif a.password: pw = a.password
        out = req("PUT", f"/admin/sites/{token}", {"business": a.business, "phone": a.phone, "note": a.note,
                  "password": pw, "expiresDays": a.days, "files": collect(a.folder)})
        ledger = pathlib.Path("previews_ledger.json")
        data = json.loads(ledger.read_text()) if ledger.exists() else []
        data.append({"token": token, "business": a.business, "phone": a.phone, "url": out["url"], "password": pw,
                     "created": time.strftime("%Y-%m-%d %H:%M"), "expires_days": a.days, "status": "published"})
        ledger.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"url": out["url"], "password": pw, "token": token, "expires_days": a.days}, ensure_ascii=False))
    elif a.cmd == "list":
        for s in req("GET", "/admin/sites"):
            print(f"{s['status']:8} views={s.get('views',0):<3} {s['token']}  {s.get('business','')}")
    elif a.cmd == "status":
        print(json.dumps(req("GET", f"/admin/sites/{a.token}"), ensure_ascii=False, indent=1))
    elif a.cmd == "revoke":
        print(req("POST", f"/admin/sites/{a.token}/revoke", {}))
    elif a.cmd == "extend":
        print(req("POST", f"/admin/sites/{a.token}/extend", {"days": a.days}))
    elif a.cmd == "delete":
        print(req("DELETE", f"/admin/sites/{a.token}"))


if __name__ == "__main__":
    main()
