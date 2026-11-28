"""Nightly: pull teleman.pl PL bouquet, keep verified EN map, verify new titles via IMDb suggestions, rebuild en.json."""
import re, json, html, urllib.request, datetime, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
STATIONS = {
  "HBO.pl": "https://www.teleman.pl/program-tv/stacje/HBO",
  "HBO2.pl": "https://www.teleman.pl/program-tv/stacje/HBO2",
  "HBO3.pl": "https://www.teleman.pl/program-tv/stacje/HBO3",
  "Cinemax.pl": "https://www.teleman.pl/program-tv/stacje/Cinemax",
  "Cinemax2.pl": "https://www.teleman.pl/program-tv/stacje/Cinemax2",
  "CanalPlusPremium.pl": "https://www.teleman.pl/program-tv/stacje/CanalPlus",
  "CanalPlusFilm.pl": "https://www.teleman.pl/program-tv/stacje/CanalPlus-Film",
  "CanalPlusSeriale.pl": "https://www.teleman.pl/program-tv/stacje/CanalPlus-Seriale",
  "CanalPlus1.pl": "https://www.teleman.pl/program-tv/stacje/CanalPlus-1",
  "CanalPlusDokument.pl": "https://www.teleman.pl/program-tv/stacje/CanalPlus-Dokument",
  "CanalPlus360.pl": "https://www.teleman.pl/program-tv/stacje/CanalPlus-360",
  "AleKino.pl": "https://www.teleman.pl/program-tv/stacje/Ale-Kino",
}
def fetch(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")
def imdb_suggest(q):
    q = (q or "").strip().lower()
    if not q: return []
    url = f"https://v2.sg.media-imdb.com/suggestion/{q[0]}/{q.replace(' ', '_')}.json"
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15)
        return json.loads(r.read()).get("d", [])[:3]
    except Exception:
        return []
def parse(page):
    items = []
    pat = re.compile(r'<em>(\d{1,2}:\d{2}).*?</em>\s*<div class="detail"><a[^>]*>(.*?)</a>', re.S)
    for m in pat.finditer(page):
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if len(t) > 2 and "Program TV" not in t:
            items.append(t[:80])
        if len(items) >= 12: break
    return items
def main():
    old = json.load(open("en.json", encoding="utf-8"))
    mp = {}
    for x in old["pairs"]:
        mp[x.get("orig") or x.get("pl")] = x
    added, verified = 0, 0
    for ch, url in STATIONS.items():
        try:
            pg = fetch(url)
        except Exception as e:
            print(f"FAIL {ch}: {e}"); continue
        for pl in parse(pg):
            if pl in mp: continue
            en, year, imdb, how = pl, "", "", "teleman-only"
            for s in imdb_suggest(pl):
                if s.get("y"):
                    en, year, imdb, how = s.get("l", pl), str(s.get("y", "")), s.get("id", ""), "imdb-suggest"
                    break
            mp[pl] = {"orig": pl, "en": en, "year": year, "imdb": imdb, "ch": ch, "src": "teleman.pl", "via": how}
            added += 1
    # re-verify existing EN titles missing imdb
    for k, x in mp.items():
        if x.get("en") and not x.get("imdb") and not x.get("via", "").startswith("manual"):
            for s in imdb_suggest(x["en"]):
                if str(s.get("y", "")) == str(x.get("year", "")) and s.get("id"):
                    x["imdb"] = s["id"]; verified += 1
                    break
    out = {"updated": str(datetime.date.today()), "source": "teleman.pl + IMDb verification",
           "count": len(mp), "pairs": list(mp.values())}
    json.dump(out, open("en.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK pairs={len(mp)} added={added} verified={verified}")
if __name__ == "__main__":
    main()
