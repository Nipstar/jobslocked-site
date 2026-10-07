#!/usr/bin/env python3
"""Pre-push check. Run: python3 scripts/check.py  (exit 1 on any failure)

1. No literal "[[" placeholder left in any page or text file.
2. Every price shown on the site ($N/mo, $N a month, data-price, JSON-LD "price") is one
   of the values in site.config.json, so a stale number cannot ship.
3. Each page's FAQPage JSON-LD matches its visible <details> FAQ word for word.
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "site.config.json").read_text())
prices = {cfg["SETUP_FEE"], *cfg["STANDARD_MONTHLY"].values(), *cfg["FOUNDING_MONTHLY"].values()}
pages = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts and "reference" not in p.parts)
texts = [ROOT / "llms.txt", ROOT / "llms-full.txt", ROOT / "sitemap.xml"]
fails = []

for f in pages + texts:
    s = f.read_text()
    rel = f.relative_to(ROOT)
    for m in re.finditer(r"\[\[[A-Z_]+\]\]", s):
        fails.append(f"{rel}: placeholder {m.group()}")
    for m in re.finditer(r'\$(\d{3,}(?:,\d{3})?)(?:/mo|\s+a\s+month|\s+standard|\s+setup| one-time)|data-price="(\d+)"|data-standard="(\d+)"|"price":"(\d+)"', s):
        n = int((m.group(1) or m.group(2) or m.group(3) or m.group(4)).replace(",", ""))
        if n not in prices and n != 0:  # "0" is the unpriced site-build Offer on plan 3
            fails.append(f"{rel}: price ${n} not in site.config.json")

for f in pages:
    s = f.read_text()
    rel = f.relative_to(ROOT)
    vis = [(html.unescape(q), html.unescape(a)) for q, a in re.findall(r"<details><summary>(.*?)</summary><p>(.*?)</p></details>", s, re.S)]
    m = re.search(r'"@type":"FAQPage".*?"mainEntity":\[(.*?)\]\}', s, re.S)
    if not vis and not m:
        continue
    ld = [(q, a) for q, a in re.findall(r'"name":"(.*?)","acceptedAnswer":\{"@type":"Answer","text":"(.*?)"\}', m.group(1) if m else "")]
    ld = [(json.loads(f'"{q}"'), json.loads(f'"{a}"')) for q, a in ld]
    if vis != ld:
        fails.append(f"{rel}: FAQ JSON-LD does not match visible FAQ ({len(vis)} visible, {len(ld)} in JSON-LD)")

if fails:
    print("\n".join(fails)); sys.exit(1)
print(f"ok: {len(pages)} pages, prices {sorted(prices)}")
