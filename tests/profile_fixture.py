"""Independent, standard-library-only profile for the supplied snapshot.
Run from any directory. No AWS access required. Compares expected/metrics.json.
This is a baseline for the supplied clean fixture, not a Glue emulator.
"""
from pathlib import Path
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
import re

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "data/books.json").read_text(encoding="utf-8"))
items = d["items"]
assert len(items) == len({x["id"] for x in items}) == 20
assert all(x["id"] and x["volumeInfo"]["title"].strip() for x in items)
for item in items:
    info = item["volumeInfo"]
    for field_name in ("pageCount", "ratingsCount"):
        assert info.get(field_name) is None or info[field_name] >= 0
    assert info.get("averageRating") is None or 0 <= info["averageRating"] <= 5
    for field_name in ("listPrice", "retailPrice"):
        amount = item.get("saleInfo", {}).get(field_name, {}).get("amount")
        assert amount is None or amount >= 0
def v(x): return x.get("volumeInfo", {})
def s(x): return x.get("saleInfo", {})
def a(x): return x.get("accessInfo", {})
def money(x, key): return s(x).get(key, {})
def num(x): return Decimal(str(x))
def avg(xs):
    return float((sum(xs)/len(xs)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)) if xs else None
def clean(x): return x.strip() or None if isinstance(x, str) else x
def field(x, name): return clean(v(x).get(name))
years = Counter(str(field(x,"publishedDate"))[:4] if re.match(r"^\d{4}($|-)", field(x,"publishedDate") or "")
                else "Unknown" for x in items)
langs = Counter(field(x,"language") or "Unknown" for x in items)
pubs = Counter(field(x,"publisher") or "Unknown" for x in items)
author_links = {(x["id"], clean(y)) for x in items for y in v(x).get("authors",[]) if clean(y)}
cat_links = {(x["id"], clean(y)) for x in items for y in v(x).get("categories",[]) if clean(y)}
authors=Counter(y for _,y in author_links)
cats=Counter(y for _,y in cat_links)
cats["Unknown"]=len(items)-len({i for i,_ in cat_links})
prices = [num(money(x,"retailPrice")["amount"]) for x in items if money(x,"retailPrice").get("currencyCode")=="INR"]
discounts=[]
for x in items:
    l,r=money(x,"listPrice"),money(x,"retailPrice")
    if l.get("currencyCode")==r.get("currencyCode")=="INR" and l.get("amount") is not None and r.get("amount") is not None:
        L,R=num(l["amount"]),num(r["amount"])
        if L>R and L>0: discounts.append((100*(L-R)/L).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
quality = {k:sum(field(x,f) is None for x in items) for k,f in
           [("publisher","publisher"),("published_date","publishedDate"),
            ("page_count","pageCount"),("average_rating","averageRating"),("language","language")]}
quality["retail_price"]=sum(money(x,"retailPrice").get("amount") is None for x in items)
quality["isbn_13"]=sum(not any(y.get("type")=="ISBN_13" and y.get("identifier") is not None
                               for y in v(x).get("industryIdentifiers",[])) for x in items)
result = {
    "api_totalItems":d["totalItems"],"bronze_items":len(items),"silver_books":len(items),
    "rejected":0,"exact_duplicates":0,"author_links":len(author_links),"category_links":len(cat_links),
    "saleability":dict(Counter(s(x).get("saleability") for x in items)),
    "ebooks":sum(s(x).get("isEbook") is True for x in items),
    "epub_books":sum(a(x).get("epub",{}).get("isAvailable") is True for x in items),
    "pdf_books":sum(a(x).get("pdf",{}).get("isAvailable") is True for x in items),
    "average_pages":avg([num(v(x)["pageCount"]) for x in items if v(x).get("pageCount") is not None]),
    "languages":dict(langs),"publishers":dict(pubs),"authors":dict(authors),"years":dict(years),"categories":dict(cats),
    "INR":{"priced_books":len(prices),"average_price":avg(prices),"minimum_price":float(min(prices)),
           "maximum_price":float(max(prices)),"discounted_books":len(discounts),"average_discount_percentage":avg(discounts)},
    "missing":quality,"missing_percentage":{k:100*v/len(items) for k,v in quality.items()}}
assert result["saleability"] == {"FOR_SALE":7,"NOT_FOR_SALE":13}
assert result["languages"] == {"hi":1,"en":19}
assert result["INR"]["priced_books"] == 7
assert sum(result["years"].values()) == 20
parser = argparse.ArgumentParser()
parser.add_argument("--write-expected", action="store_true",
                    help="Intentionally regenerate the baseline from the exact fixture")
args = parser.parse_args()
baseline_path = ROOT / "expected/metrics.json"
if args.write_expected:
    baseline_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
else:
    assert result == json.loads(baseline_path.read_text(encoding="utf-8")), (
        "Fixture metrics differ from the saved expected baseline")
print("Fixture reconciliation passed.")
print(json.dumps(result, indent=2, ensure_ascii=False))
