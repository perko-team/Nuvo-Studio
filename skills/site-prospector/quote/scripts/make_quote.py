#!/usr/bin/env python3
"""Hebrew price quote PDF, full A4 page, branded from ../brand.json (Nuvo Studio: navy, white, orange, Google Sans).
Usage: make_quote.py input.json output.pdf"""
import sys, os, json, base64, mimetypes, datetime, html
from weasyprint import HTML

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
e = lambda s: html.escape(str(s or ""))
def money(v):
    t = f"{abs(v):,.0f}" if abs(v - round(v)) < 0.005 else f"{abs(v):,.2f}"
    return f"<bdi>{'-' if v < 0 else ''}{t} ₪</bdi>"


def split_desc(text):
    """'Title: a; b; c' -> bold title + bullet list. Plain text stays plain."""
    text = str(text or "")
    if ": " in text and "; " in text:
        head, rest = text.split(": ", 1)
        li = " · ".join(e(x.strip().rstrip('.')) for x in rest.split("; ") if x.strip())
        return f"<b class=it>{e(head)}</b><div class=inc>{li}</div>"
    return f"<b class=it>{e(text)}</b>"


def main(src, out):
    d = json.load(open(src, encoding="utf-8"))
    bp = os.path.join(ROOT, "brand.json")
    brand = json.load(open(bp, encoding="utf-8")) if os.path.exists(bp) else {}
    qd = brand.get("quote_defaults", {})
    b, c, q, items = d["business"], d["client"], d["quote"], d["items"]
    accent = b.get("color") or qd.get("color") or "#FF6A1F"
    navy = qd.get("navy", "#0F1B3D")
    navy2 = "#1A2951"
    vat = float(q.get("vat_percent", 18)) / 100
    gross = sum(float(i["qty"]) * float(i["unit_price"]) for i in items)
    divisor = (1 + vat) if q.get("prices_include_vat") else 1
    subtotal = gross / divisor
    vat_amt = subtotal * vat
    total = subtotal + vat_amt
    date = q.get("date") or datetime.date.today().strftime("%d/%m/%Y")

    logo_path = qd.get("logo_wide") or b.get("logo") or qd.get("logo") or ""
    logo = ""
    if logo_path:
        lp = logo_path if os.path.isabs(logo_path) else os.path.join(ROOT, logo_path)
        if os.path.exists(lp):
            mime = mimetypes.guess_type(lp)[0] or "image/png"
            logo = f'<img class="logo" src="data:{mime};base64,{base64.b64encode(open(lp, "rb").read()).decode()}">'
    name_html = "" if logo else f'<span class=nm>{e(b["name"])}</span>'

    fd = os.path.join(ROOT, "fonts")
    faces = "".join(f"@font-face{{font-family:'Google Sans';font-weight:{w};src:url(file://{fd}/GoogleSans-{w}.ttf)}}" for w in (400, 500, 700)) if os.path.isdir(fd) else ""
    rows = "".join(
        f"<tr><td class=num>{k:02d}</td><td class=desc>{split_desc(i['description'])}</td><td class=n>{float(i['qty']):g}</td>"
        f"<td class=n>{money(float(i['unit_price'])/divisor)}</td><td class='n tt'>{money(float(i['qty'])*float(i['unit_price'])/divisor)}</td></tr>"
        for k, i in enumerate(items, 1))
    rec = q.get("recurring")
    if rec:
        free = rec.get("first_month_free")
        rows += (f"<tr class=rec><td class=num>{len(items)+1:02d}</td><td class=desc>{split_desc(rec['description'])}</td>"
                 f"<td class=n>חודשי</td><td class=n>{('חודש ראשון חינם<br>אחר כך ' if free else '')}{money(float(rec['price']))}</td>"
                 f"<td class='n tt'>{'<bdi>0 ₪</bdi> עכשיו' if free else money(float(rec['price']))}</td></tr>")
    contact = " · ".join(x for x in [b.get("phone"), b.get("email"), b.get("address")] if x)
    bizid = f"ע.פ. {e(b['id'])}" if b.get("id") else ""
    notes = "<div class=hn><h4>הערות</h4>" + "".join(f"<p>{e(x)}</p>" for x in str(q["notes"]).split("\n") if x.strip()) + "</div>" if q.get("notes") else ""
    cl = e(c["name"]) + (" · " + e(c.get("contact")) if c.get("contact") else "")
    cl2 = "".join(f"<span>{x}</span>" for x in [e(c.get("address")), ("ח.פ. " + e(c["id"])) if c.get("id") else ""] if x)
    vat_row = f"<div><span>מע״מ ({vat*100:g}%)</span><span class=n>{money(vat_amt)}</span></div>" if vat else \
              "<div><span>מע״מ</span><span>פטור</span></div>"
    rec_row = ""
    if rec:
        when = "מהחודש השני, מתחדש אוטומטית" if rec.get("first_month_free") else "לחודש, מתחדש אוטומטית"
        rec_row = f"<div class=r><span>{when}</span><span class=n>{money(float(rec['price']))} / חודש</span></div>"
    steps = q.get("steps") or []
    steps_html = "".join(f"<li><i>{k}</i><span>{e(t)}</span></li>" for k, t in enumerate(steps, 1))
    pv = f"<div class=pv><small>טיוטת האתר</small><b><bdi dir=ltr>{e(q["preview_url"])}</bdi></b></div>" if q.get("preview_url") else ""
    page = f"""<!doctype html><html lang=he dir=rtl><head><meta charset=utf-8><style>{faces}
@page {{ size:A4; margin:0 }}
* {{ box-sizing:border-box }}
html,body {{ margin:0 }}
body {{ font-family:'Google Sans','Heebo',Arial,sans-serif; font-size:10.5pt; color:{navy}; direction:rtl; line-height:1.55 }}
.page {{ min-height:296mm; display:flex; flex-direction:column }}
.hero {{ background:{navy}; color:#fff; padding:9mm 16mm 9.8mm; border-radius:0 0 16px 16px }}
.top {{ display:flex; justify-content:space-between; align-items:center }}
.logo {{ height:22mm; width:auto; display:block }} .nm {{ font-size:18pt; font-weight:700 }}
.meta {{ display:flex; gap:0 }} .meta div {{ width:27mm; white-space:nowrap; color:#B9C2DB; font-size:9pt }} .meta b {{ display:block; color:#fff; font-size:10.5pt; font-weight:500 }}
h1 {{ white-space:nowrap; font-size:32pt; font-weight:700; letter-spacing:-.015em; margin:0 0 3.5mm; line-height:1.05 }}
.hb {{ display:flex; justify-content:space-between; align-items:flex-end; gap:8mm; margin-top:8mm }} .hb {{ align-items:center }}
.hcards {{ width:78mm; display:flex; flex-direction:column; gap:3mm }}
.hcards .card {{ background:{navy2}; padding:3.5mm 5mm }} .hcards .card small {{ color:#B9C2DB }} .hcards .card b {{ color:#fff }} .hcards .card span {{ color:#B9C2DB }}
.steps {{ border:1px solid #DDE2EE; border-radius:16px; padding:3mm 6mm 3.5mm; margin-bottom:3mm }}
.steps .sh {{ display:flex; justify-content:space-between; align-items:baseline; margin-bottom:2mm; font-size:9pt; font-weight:700; color:{accent} }}
.steps ol {{ display:flex; gap:6mm; flex:1; margin:0; padding:0; list-style:none }} .steps li {{ flex:1; display:flex; gap:2.5mm; align-items:baseline; font-size:9.5pt; color:#4A5572; line-height:1.4 }}
.steps li i {{ font-style:normal; color:{accent}; font-weight:700 }}
.steps .pv {{ white-space:nowrap; margin:0; padding:0; border:0; font-weight:400; display:flex; gap:2mm; align-items:baseline }} .steps .pv small {{ display:inline; color:#6B7694 }} .steps .pv b {{ white-space:nowrap; color:{navy}; font-size:8.5pt; font-weight:500 }}
.next {{ display:none }}
.next h4 {{ margin:0 0 2mm; font-size:9pt; font-weight:500; color:#B9C2DB; letter-spacing:.03em }}
.next ol {{ margin:0; padding:0; list-style:none }} .next li {{ display:flex; gap:3mm; align-items:baseline; font-size:10pt; padding:1mm 0 }}
.next li i {{ font-style:normal; color:{accent}; font-weight:700; width:4mm }}
.pv {{ margin-top:3mm; padding-top:2.5mm; border-top:1px solid #34456F }} .pv small {{ display:block; color:#B9C2DB; font-size:8.5pt }} .pv b {{ font-size:9pt; font-weight:500; color:#fff; word-break:break-all }}
.items .rec td {{ background:#F8F9FC }}
.tot .r {{ color:#fff; border-top:1px dashed #34456F; margin-top:2mm; padding-top:2.5mm; font-size:10.5pt }} .tot .r span:last-child {{ color:{accent}; font-weight:700 }}
.sub {{ color:#B9C2DB; font-size:12.5pt; line-height:1.5; font-weight:400 }}
.sub i {{ font-style:normal; color:{accent}; font-weight:500 }}
.main {{ flex:1; padding:3mm 16mm 0 }}
.cards {{ display:flex; gap:5mm; margin-bottom:3mm }}
.card {{ flex:1; background:#F1F3F9; border-radius:16px; padding:3.5mm 6mm; display:flex; flex-direction:column; gap:.5mm }}
.card small {{ color:#6B7694; font-size:8.5pt; letter-spacing:.02em }} .card b {{ font-size:12pt; font-weight:500 }} .card span {{ color:#4A5572; font-size:9.5pt }}
table.items {{ width:100%; border-collapse:collapse }}
.items th {{ color:#6B7694; font-weight:400; font-size:8.5pt; text-align:start; padding:0 2.5mm 2.5mm; border-bottom:1.5px solid {navy} }}
.items td {{ padding:2mm 2.5mm; border-bottom:1px solid #DDE2EE; text-align:start; vertical-align:top }}
.items .num {{ color:{accent}; font-weight:700; width:9mm }} .items .desc {{ width:46% }} .items .tt {{ font-weight:700 }}
.it {{ font-weight:700; font-size:11pt }}
.inc {{ margin-top:1mm; color:#4A5572; font-size:9.5pt; line-height:1.55 }} .desc ul {{ margin:1mm 0 0; padding:0 4mm 0 0; color:#4A5572; font-size:9.5pt; line-height:1.6 }} .desc li {{ margin:0 0 .6mm }}
.n {{ white-space:nowrap }}
.totrow {{ display:flex; gap:9mm; align-items:flex-start; margin-top:5mm }} .totrow .hn {{ flex:1; max-width:none; margin:0; padding-top:1mm }}
.tot {{ width:52%; flex:none; margin:0; background:{navy}; color:#fff; border-radius:16px; padding:3.5mm 6mm }}
.tot div {{ display:flex; justify-content:space-between; color:#B9C2DB; padding:.8mm 0 }}
.tot .f {{ color:#fff; font-weight:700; font-size:15pt; border-top:1px solid #34456F; margin-top:2.5mm; padding-top:3.5mm; align-items:center }}
.tot .f span:last-child {{ color:{accent}; font-size:18pt }}
.terms {{ margin-top:4mm; padding-top:3.5mm; border-top:1px solid #DDE2EE }}
.hl {{ flex:1 }} .hn {{ margin-bottom:6mm; max-width:100mm }} .hn h4 {{ margin:0 0 1.5mm; font-size:9pt; font-weight:700; color:{accent}; letter-spacing:.03em }}
.hn p {{ margin:0 0 2mm; color:#4A5572; font-size:9.5pt; line-height:1.6 }}
h3 {{ margin:0 0 1mm; color:{accent}; font-size:10pt; font-weight:700 }} p {{ margin:0; color:#4A5572; font-size:9.5pt }}
.sig {{ display:flex; gap:20mm; margin:4mm 0 3mm; color:#6B7694; font-size:9pt }} .sig div {{ flex:1; border-top:1px solid {navy}; padding-top:2mm }}
.foot {{ background:{navy}; color:#B9C2DB; padding:4mm 16mm 5mm; font-size:9pt; display:flex; justify-content:space-between; border-radius:16px 16px 0 0 }}
.foot b {{ color:#fff; font-weight:500 }}
</style></head><body><div class=page>
<div class=hero><div class=top><div>{logo}{name_html}</div><div class=meta><div>מספר הצעה<b><bdi>{e(q.get('number'))}</bdi></b></div><div>תאריך<b><bdi>{e(date)}</bdi></b></div><div>תוקף<b>{e(q.get('valid_days',14))} ימים</b></div></div></div>
<div class=hb><div class=hl><h1>הצעת מחיר</h1><div class=sub><i>●</i>&nbsp; {e(q.get('title') or '')}</div></div>
<div class=hcards><div class=card><small>לכבוד</small><b>{cl}</b>{cl2}</div>
<div class=card><small>הנדון</small><b>{e(q.get('title') or '-')}</b><span>תוקף ההצעה: {e(q.get('valid_days',14))} ימים</span></div></div></div></div>
<div class=main>
{('<div class=steps><div class=sh><span>מה קורה עכשיו</span>' + pv + '</div><ol>' + steps_html + '</ol></div>') if steps_html else ''}
<table class=items><tr><th>#</th><th>תיאור</th><th>כמות</th><th>מחיר ליחידה</th><th>סה״כ</th></tr>{rows}</table>
<div class=totrow><div class=tot><div><span>סכום ביניים</span><span class=n>{money(subtotal)}</span></div>{vat_row}
<div class=f><span>סה״כ לתשלום עכשיו</span><span class=n>{money(total)}</span></div>{rec_row}</div>
{notes}</div>
<div class=terms><h3>תנאי תשלום</h3><p>{e(q.get('payment_terms'))}</p></div>
</div>
<div class=foot><span><b>{e(b['name'])}</b> {bizid}</span><span>{e(contact)}</span></div>
</div></body></html>"""
    HTML(string=page, base_url=ROOT).write_pdf(out)
    print(f"{out}: subtotal {subtotal:.2f}, vat {vat_amt:.2f}, total {total:.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
