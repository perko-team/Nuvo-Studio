#!/usr/bin/env python3
"""Audit the websites of businesses found by maps-prospector-il.

Input : the CSV from scrape_maps.py (columns include שם, אתר, נייד, נייח, מייל, קישור במפות)
        or --url for a single site.
Output: <out>/audit.json, <out>/audit.md, screenshots in <out>/shots/.

Score 0-100: higher = worse site = better lead for a rebuild. Every point comes with a
reason in Hebrew so the human can approve or reject. Nothing is invented: a check that
could not run is reported as such, not guessed.
"""
import argparse, csv, json, re, sys, time, pathlib, urllib.parse

SOCIAL = ("facebook.com", "instagram.com", "linktr.ee", "wa.me", "tiktok.com", "link.tree", "business.site", "google.com", "g.page", "waze.com")
BUILDERS_OK = ("wix", "squarespace", "shopify", "webflow")  # not penalised by themselves


def norm_url(u):
    u = (u or "").strip()
    if not u:
        return ""
    if not re.match(r"https?://", u, re.I):
        u = "http://" + u
    return u


def host(u):
    return urllib.parse.urlparse(u).netloc.lower().removeprefix("www.")


def audit_one(page_factory, row, outdir, idx, timeout_ms):
    name = row.get("שם") or row.get("name") or f"business-{idx}"
    url = norm_url(row.get("אתר") or row.get("website") or row.get("url") or "")
    res = {"name": name, "url": url, "maps": row.get("קישור במפות", ""), "mobile": row.get("נייד", ""),
           "landline": row.get("נייח", ""), "email": row.get("מייל", ""), "category": row.get("קטגוריה", ""),
           "address": row.get("כתובת", ""), "rating": row.get("דירוג", ""), "reviews": row.get("ביקורות", ""),
           "score": 0, "reasons": [], "unchecked": [], "verdict": "", "shots": {}}

    def add(pts, why):
        res["score"] += pts
        res["reasons"].append(why)

    if not url:
        add(100, "אין אתר בכלל")
        res["verdict"] = "no-site"
        return res
    if any(s in host(url) for s in SOCIAL):
        add(85, f"אין אתר ייעודי, רק עמוד ב-{host(url)}")
        res["verdict"] = "social-only"
        return res

    slug = re.sub(r"[^a-z0-9]+", "-", host(url)) or f"b{idx}"
    shots = pathlib.Path(outdir, "shots"); shots.mkdir(parents=True, exist_ok=True)

    # ---- desktop pass
    ctx = page_factory(width=1366, height=768, mobile=False)
    page = ctx.new_page()
    errors, bad_resp = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:120]))
    page.on("response", lambda r: bad_resp.append(r.status) if r.status >= 400 and r.request.resource_type in ("stylesheet", "script", "image") else None)
    t0 = time.time()
    status = None
    try:
        resp = page.goto(url, wait_until="load", timeout=timeout_ms)
        status = resp.status if resp else None
    except Exception as e:
        msg = str(e)
        why = "תעודת אבטחה (SSL) פגה או שגויה" if "CERT" in msg or "SSL" in msg else \
              "הדומיין לא נמצא" if "NAME_NOT_RESOLVED" in msg else \
              "האתר לא נטען בזמן" if "Timeout" in msg else "האתר לא נפתח"
        # one retry on plain http/https swap before declaring it dead
        alt = url.replace("http://", "https://", 1) if url.startswith("http://") else url.replace("https://", "http://", 1)
        try:
            resp = page.goto(alt, wait_until="load", timeout=timeout_ms); status = resp.status if resp else None; url = alt
            if "CERT" in msg or "SSL" in msg:
                add(25, "תעודת אבטחה (SSL) פגה או שגויה בכתובת https")
        except Exception:
            add(95, f"{why} ({msg.splitlines()[0][:80]})")
            res["verdict"] = "broken"
            ctx.close()
            return res
    load_s = round(time.time() - t0, 1)
    res["load_seconds"] = load_s
    if status and status >= 400:
        add(90, f"האתר מחזיר שגיאה {status}")
        res["verdict"] = "broken"
    page.wait_for_timeout(800)
    final = page.url
    res["final_url"] = final
    if final.startswith("http://"):
        add(15, "האתר לא עובד ב-https (הדפדפן מציג ״לא מאובטח״)")
    if load_s > 6:
        add(15, f"טעינה איטית: {load_s} שניות")
    elif load_s > 3.5:
        add(7, f"טעינה בינונית: {load_s} שניות")
    if len(bad_resp) >= 3:
        add(10, f"{len(bad_resp)} קבצים (תמונות, עיצוב או סקריפטים) לא נטענים")
    if errors:
        add(5, "שגיאות סקריפט בדף")

    page.screenshot(path=str(shots / f"{slug}-desktop.jpg"), type="jpeg", quality=72)
    res["shots"]["desktop"] = f"shots/{slug}-desktop.jpg"
    info = page.evaluate("""() => {
      const t = document.body ? document.body.innerText.trim() : '';
      const html = document.documentElement.outerHTML;
      const imgs = [...document.images];
      const links = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'));
      const year = (t.match(/(?:©|copyright|כל הזכויות שמורות)[^0-9]{0,20}((?:19|20)\\d\\d)/i) || [])[1];
      const fonts = [...document.querySelectorAll('p,li,span,a')].slice(0,400).map(e => parseFloat(getComputedStyle(e).fontSize)).filter(x => x);
      return {
        title: document.title, textLen: t.length, year: year ? +year : 0,
        tables: document.querySelectorAll('table').length, fontTags: document.querySelectorAll('font,marquee,center,blink').length,
        flash: /\\.swf|<embed|<object/i.test(html), noViewport: !document.querySelector('meta[name=viewport]'),
        brokenImgs: imgs.filter(i => i.complete && i.naturalWidth === 0).length, imgCount: imgs.length,
        tel: links.filter(h => /^tel:/i.test(h)).map(h => h.slice(4)), wa: links.filter(h => /wa\\.me|whatsapp/i.test(h)).slice(0,1),
        mail: links.filter(h => /^mailto:/i.test(h)).map(h => h.slice(7).split('?')[0]),
        smallText: fonts.length ? fonts.filter(f => f < 13).length / fonts.length : 0,
        generator: (document.querySelector('meta[name=generator]') || {}).content || '',
        hasForm: !!document.querySelector('form'), hasH1: !!document.querySelector('h1'),
        underConstruction: /בבנייה|בבניה|under construction|coming soon|בקרוב|parked domain|domain for sale|this domain/i.test(t.slice(0, 1500)),
      };
    }""")
    ctx.close()
    res["site_title"] = info["title"]
    res["site_contacts"] = {"tel": info["tel"][:3], "mail": info["mail"][:2], "whatsapp": info["wa"]}
    if info["underConstruction"]:
        add(70, "האתר בבנייה, פג תוקף או דומיין חונה")
    if info["textLen"] < 150 and not info["underConstruction"]:
        add(40, "הדף כמעט ריק מטקסט")
    if info["flash"]:
        add(30, "משתמש בפלאש או בתוספים שכבר לא נתמכים")
    if info["fontTags"]:
        add(15, "תגיות HTML ישנות (font, center, marquee)")
    if info["tables"] >= 6:
        add(12, "פריסה מבוססת טבלאות, סימן לאתר מלפני 15 שנה")
    if info["year"] and info["year"] <= 2019:
        add(15 if info["year"] >= 2016 else 25, f"בתחתית כתוב © {info['year']}, האתר לא מעודכן")
    if info["brokenImgs"] >= 2:
        add(12, f"{info['brokenImgs']} תמונות שבורות")
    if info["smallText"] > 0.4:
        add(8, "חלק גדול מהטקסט קטן מאוד")
    if not info["hasH1"]:
        add(4, "אין כותרת ראשית בדף")
    if not info["tel"] and not info["wa"] and not info["hasForm"]:
        add(12, "אין דרך יצירת קשר לחיצה: אין כפתור חיוג, וואטסאפ או טופס")

    # ---- mobile pass (real phone viewport)
    ctx = page_factory(width=390, height=844, mobile=True)
    mp = ctx.new_page()
    try:
        mp.goto(final, wait_until="load", timeout=timeout_ms)
        mp.wait_for_timeout(800)
        mob = mp.evaluate("""() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth,
            tiny: [...document.querySelectorAll('a,button')].slice(0,60).filter(e => { const r = e.getBoundingClientRect(); return r.width>0 && (r.width < 32 || r.height < 28); }).length})""")
        mp.screenshot(path=str(shots / f"{slug}-mobile.jpg"), type="jpeg", quality=72)
        res["shots"]["mobile"] = f"shots/{slug}-mobile.jpg"
        if mob["sw"] > mob["iw"] + 8:
            add(25, f"בטלפון הדף רחב מהמסך ({mob['sw']} מול {mob['iw']}), צריך לגלול הצידה")
        elif info["noViewport"]:
            add(20, "אין הגדרת מובייל (viewport), האתר מוצג מוקטן בטלפון")
        if mob["tiny"] >= 6:
            add(6, "כפתורים וקישורים קטנים מדי ללחיצה בטלפון")
    except Exception as e:
        res["unchecked"].append("בדיקת מובייל לא הצליחה")
    ctx.close()

    res["score"] = min(100, res["score"])
    res["verdict"] = res["verdict"] or ("weak" if res["score"] >= 40 else "ok" if res["score"] < 20 else "borderline")
    res["unchecked"].append("עיצוב ואיכות תוכן: לבדוק בעין בצילומי המסך, הציון הוא רק אינדיקציה")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv"); ap.add_argument("--url"); ap.add_argument("--name", default="")
    ap.add_argument("--out", default="audit_out"); ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=20, help="seconds per page")
    ap.add_argument("--min-score", type=int, default=40)
    a = ap.parse_args()
    if not a.csv and not a.url:
        sys.exit("give --csv or --url")
    rows = []
    if a.csv:
        with open(a.csv, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))[: a.limit]
    else:
        rows = [{"שם": a.name or host(norm_url(a.url)), "אתר": a.url}]
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        import os
        exe = os.environ.get('CHROMIUM_PATH')  # e.g. /opt/pw-browsers/chromium when the bundled build is missing
        br = p.chromium.launch(**({'executable_path': exe, 'args': ['--no-sandbox']} if exe else {}))
        def factory(width, height, mobile):
            kw = dict(viewport={"width": width, "height": height}, locale="he-IL", ignore_https_errors=False)
            if mobile:
                kw.update(is_mobile=True, has_touch=True, device_scale_factor=2,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
            return br.new_context(**kw)
        results = []
        for i, row in enumerate(rows):
            r = audit_one(factory, row, a.out, i, a.timeout * 1000)
            results.append(r)
            print(f"[{i+1}/{len(rows)}] {r['score']:>3}  {r['name']}  {r['reasons'][:1]}", flush=True)
        br.close()

    results.sort(key=lambda r: -r["score"])
    pathlib.Path(a.out, "audit.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    def has_contact(r):
        return bool(r["mobile"] or r["landline"] or r["email"] or r.get("site_contacts", {}).get("tel"))
    cand = [r for r in results if r["score"] >= a.min_score and has_contact(r)]
    md = [f"# בדיקת אתרים: {len(results)} עסקים, {len(cand)} מועמדים (ציון {a.min_score}+)\n"]
    for r in cand:
        md.append(f"## {r['name']}  ·  ציון {r['score']}\n")
        md.append(f"- קטגוריה: {r['category']}  ·  {r['address']}\n- דירוג: {r['rating']} ({r['reviews']} ביקורות)\n- אתר: {r['url'] or 'אין'}\n- נייד: {r['mobile'] or '-'}  ·  נייח: {r['landline'] or '-'}  ·  מייל: {r['email'] or '-'}\n- במפות: {r['maps']}")
        md += [f"- ✗ {x}" for x in r["reasons"]]
        if r["shots"]:
            md.append("- צילומים: " + ", ".join(r["shots"].values()))
        md.append("")
    pathlib.Path(a.out, "audit.md").write_text("\n".join(md), encoding="utf-8")
    print(f"done: {len(results)} audited, {len(cand)} candidates -> {a.out}/audit.md")


if __name__ == "__main__":
    main()
