"""tvprofil.com/tvprogram/ English sources - daily merge into en.json
Pulls HR + EN titles for HBO/Cinemax bouquets from generic tvprofil.
URL: https://tvprofil.com/tvprogram/#!kanal={id}
No APK rebuild needed: app Update button already fetches en.json.
Requires: pip install playwright && playwright install chromium
Run in english-guide repo root, next to en.json.
"""
import re, json, datetime

CHANNELS = {
    "HBO.pl": "hbo",
    "HBO2.pl": "hbo-comedy",
    "HBO3.pl": "hbo3",
    "Cinemax.pl": "cinemax",
    "Cinemax2.pl": "cinemax-2",
    # extra film bouquets available on same site
    "StarMovies.pl": "fox-movies",
    "Star.pl": "fox",
    "StarLife.pl": "fox-life",
    "StarCrime.pl": "fox-crime",
    "AXN.pl": "axn",
    "AMC.pl": "amc",
    "CineStar1.pl": "cinestar-tv",
    "CineStarPrem1.pl": "cinestar-premiere",
    "CineStarPrem2.pl": "cinestar-premiere-2",
}

EN_JSON = "en.json"

def parse(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    items = []
    i = 0
    while i < len(lines):
        if re.match(r"^\d{1,2}:\d{2}$", lines[i]):
            if i + 1 >= len(lines):
                break
            pl = lines[i + 1].strip()
            if pl.lower() in ("nedjelja", "ponedjeljak", "utorak", "srijeda",
                              "četvrtak", "petak", "subota"):
                i += 1
                continue
            en = pl
            year = ""
            if i + 2 < len(lines):
                nxt = lines[i + 2].strip()
                if not re.match(r"^\d{1,2}:\d{2}$", nxt):
                    m = re.match(r"^(.+?)\s*\((\d{4})\)\s*$", nxt)
                    if m:
                        en = m.group(1).strip()
                        year = m.group(2)
                        i += 1
            if len(pl) >= 2 and "TOP " not in pl and "TvProfil" not in pl:
                items.append((pl, en, year))
            i += 2
        else:
            i += 1
    seen = set()
    uniq = []
    for a, b, c in items:
        if (a, b) not in seen:
            seen.add((a, b))
            uniq.append((a, b, c))
    return uniq

def main():
    from playwright.sync_api import sync_playwright
    try:
        data = json.load(open(EN_JSON, encoding="utf-8"))
    except Exception:
        data = {"updated": str(datetime.date.today()), "source": "tvprofil", "count": 0, "pairs": []}
    mp = {x.get("orig") or x.get("pl"): x for x in data.get("pairs", [])}
    added = 0
    upd = 0
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(user_agent="Mozilla/5.0")
        for ch, kanal in CHANNELS.items():
            url = f"https://tvprofil.com/tvprogram/#!datum=2026-11-29&kanal={kanal}"
            # use today rolling: try today, playwright renders JS
            print(f"loading {ch} -> {kanal}")
            try:
                pg.goto(url, timeout=60000)
                pg.wait_for_timeout(8000)
                txt = pg.inner_text("body")
            except Exception as e:
                print(f"FAIL {ch}: {e}")
                continue
            items = parse(txt)
            print(f"  found {len(items)}")
            for pl, en, year in items:
                if pl not in mp:
                    mp[pl] = {"orig": pl, "en": en, "year": year, "imdb": "",
                              "ch": ch, "src": "tvprofil tvprogram", "via": "tvprofil-only"}
                    added += 1
                else:
                    cur = mp[pl]
                    if en and en != pl and (not cur.get("en") or cur.get("en") == pl):
                        cur["en"] = en
                        upd += 1
                    if year and not cur.get("year"):
                        cur["year"] = year
        b.close()
    out = {"updated": str(datetime.date.today()),
           "source": "teleman.pl + tvprofil tvprogram + IMDb verification",
           "count": len(mp), "pairs": list(mp.values())}
    json.dump(out, open(EN_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {EN_JSON} count={len(mp)} added={added} updated={upd}")

if __name__ == "__main__":
    main()
