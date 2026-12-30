"""Keyword generation. Each run uses a rotating slice so the free search quota is spread across all combinations."""
import itertools
INTENT = ["looking for", "need", "required", "flat required", "anyone knows a good", "suggest"]
KIND = ["2bhk", "3bhk", "1bhk", "flat", "house", "flat for rent", "rental property", "flatmate"]
AREAS = ["Nagpur", "Dharampeth", "Wardha Road", "Beltarodi", "Manish Nagar", "Besa", "Somalwada", "Pratap Nagar"]
SITES = {"Instagram": "site:instagram.com", "Facebook": "site:facebook.com"}

def all_queries():
    out = []
    for platform, site in SITES.items():
        for i, k, a in itertools.product(INTENT, KIND, AREAS):
            if a != "Nagpur" and i not in ("looking for", "need", "required"): continue   # keep the grid sane
            out.append({"platform": platform, "keyword": f'{i} {k} {a}', "q": f'{site} "{i}" {k} {a}'})
    return out

def slice_for_run(run_index, n):
    qs = all_queries()
    if n >= len(qs): return qs
    start = (run_index * n) % len(qs)
    return (qs + qs)[start:start + n]
