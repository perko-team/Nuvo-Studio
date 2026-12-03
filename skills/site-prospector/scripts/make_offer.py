#!/usr/bin/env python3
"""Build a Hebrew PDF price quote for a prospect from pricing.json.

  make_offer.py --client "קפה דוגמה" --package business [--contact "דנה"] [--preview-url URL]
                [--early-bird] [--no-monthly] [--number 2026-014] [--out offer.pdf]

Amounts are computed by hebrew-quote-pdf/scripts/make_quote.py, never by hand.
"""
import argparse, json, pathlib, subprocess, sys, tempfile, datetime

HERE = pathlib.Path(__file__).resolve().parent
PRICING = HERE.parent / "pricing.json"
QUOTE = HERE.parent / "quote" / "scripts" / "make_quote.py"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", required=True)
    ap.add_argument("--package", required=True, choices=["base", "business", "full", "premium"])
    ap.add_argument("--contact", default="")
    ap.add_argument("--preview-url", default="")
    ap.add_argument("--early-bird", action="store_true", help="add the quick-close discount line")
    ap.add_argument("--no-monthly", action="store_true")
    ap.add_argument("--number", default="")
    ap.add_argument("--pricing", default=str(PRICING))
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    P = json.loads(pathlib.Path(a.pricing).read_text(encoding="utf-8"))
    pk = P["packages"][a.package]
    today = datetime.date.today()
    number = a.number or today.strftime("%Y-%m%d") + "-" + str(abs(hash(a.client)) % 100).zfill(2)

    items = [{"description": f"אתר לעסק, חבילת {pk['name']}: " + "; ".join(pk["includes"]), "qty": 1, "unit_price": pk["price"]}]
    if a.early_bird:
        eb = P["early_bird"]
        items.append({"description": eb["label"], "qty": 1, "unit_price": -round(pk["price"] * eb["percent"] / 100)})
    notes = [P["domain_note"]]
    recurring = None
    if not a.no_monthly:
        m = P["monthly"]
        recurring = {"description": f"{m['name']}: ניהול הדומיין והאחסון עבורכם; שינויים בתוכן בלי הגבלה בשימוש סביר; תמיכה בוואטסאפ",
                     "price": m["price"], "first_month_free": m.get("first_month_free", False)}
        free = "החודש הראשון ללא עלות, ואחריו " if m.get("first_month_free") else ""
        notes.append(f"התחזוקה מתחילה בעליית האתר: {free}{m['price']} ₪ לחודש, בחידוש אוטומטי. אפשר להפסיק בהודעה של חודש מראש.")

    data = {
        "business": P["seller"],
        "client": {"name": a.client, "contact": a.contact, "id": "", "address": ""},
        "quote": {"number": number, "date": today.strftime("%d/%m/%Y"), "title": f"בניית אתר: חבילת {pk['name']}",
                  "valid_days": P["valid_days"], "vat_percent": P["vat_percent"], "prices_include_vat": False,
                  "payment_terms": P["payment_terms"], "notes": "\n".join(notes),
                  "recurring": recurring, "preview_url": a.preview_url,
                  "steps": ["מאשרים בהודעה בוואטסאפ או בחתימה", "אני בונה ומגדיר דומיין ואחסון: " + pk["delivery"], "האתר באוויר והחודש הראשון בחינם" if not a.no_monthly else "האתר באוויר"]},
        "items": items,
    }
    out = a.out or f"offer-{a.client.replace(' ', '_')}.pdf"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False); tmp = f.name
    r = subprocess.run([sys.executable, str(QUOTE), tmp, out], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode:
        sys.exit(r.returncode)
    print(json.dumps({"pdf": out, "package": a.package, "price": pk["price"],
                      "price_after_discount": pk["price"] + (items[1]["unit_price"] if a.early_bird else 0),
                      "monthly": None if a.no_monthly else P["monthly"]["price"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
