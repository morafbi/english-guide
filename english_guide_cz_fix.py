"""
english-guide CZ fix - pull correct HBO 11055 V from tvprofil hbo-cz
- No APK rebuild needed: Update button already fetches english-guide en.json
- Run daily, merges into en.json with ch=HBO_CZ_11055
- Push en.json to https://github.com/morafbi/english-guide
Requires: pip install playwright && playwright install chromium
"""
import re, json, datetime, pathlib
URL = "https://tvprofil.com/gb/tvschedule/#!kanal=hbo-cz"
EN_JSON = "en.json"  # in english-guide repo root

def cairo_plus2(t):
    h,m = map(int,t.split(":"))
    v=(h*60+m+120)%1440
    return f"{v//60:02d}:{v%60:02d}"

def parse_innertext(text):
    lines=[l.strip() for l in text.splitlines() if l.strip()]
    items=[]
    for i,l in enumerate(lines):
        if re.match(r"^\d{1,2}:\d{2}$",l):
            t=l if len(l)==5 else "0"+l
            title=lines[i+1] if i+1<len(lines) else ""
            if i+2<len(lines) and re.search(r"\(\d{4}\)",lines[i+2]):
                t2=lines[i+2]
                title=f"{title} / {t2}" if title.lower() not in t2.lower() else t2
            if title and "TvProfil" not in title:
                items.append((t,title))
    seen=set(); uniq=[]
    for t,ti in items:
        if (t,ti) not in seen:
            seen.add((t,ti)); uniq.append((t,ti))
        if len(uniq)>=20: break
    return uniq

def main():
    from playwright.sync_api import sync_playwright
    print(f"loading {URL}")
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True)
        pg=b.new_page(user_agent="Mozilla/5.0")
        pg.goto(URL,timeout=60000)
        pg.wait_for_timeout(8000)
        txt=pg.inner_text("body")
        b.close()
    items=parse_innertext(txt)
    print(f"found {len(items)} CZ programs")
    # load existing en.json
    try:
        data=json.load(open(EN_JSON,encoding="utf-8"))
    except:
        data={"updated":str(datetime.date.today()),"source":"teleman.pl + IMDb verification","count":0,"pairs":[]}
    mp={x.get("orig"):x for x in data.get("pairs",[])}
    for t,ti in items:
        # ti like "Big Fish (2003)" -> orig=en (CZ feed is already English), year from ()
        m=re.search(r"(.+)\s+\((\d{4})\)",ti)
        if m:
            name, year = m.group(1).strip(), m.group(2)
        else:
            name, year = ti, ""
        if name not in mp:
            mp[name]={"orig":name,"en":name,"year":year,"imdb":"","ch":"HBO_CZ_11055","src":"tvprofil hbo-cz","via":"tvprofil-only"}
            print(f"added CZ: {name}")
        else:
            # ensure ch includes CZ mapping (keep existing, add alias year if missing)
            if not mp[name].get("year") and year:
                mp[name]["year"]=year
    out={"updated":str(datetime.date.today()),"source":"teleman.pl + tvprofil hbo-cz + IMDb verification","count":len(mp),"pairs":list(mp.values())}
    json.dump(out,open(EN_JSON,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(f"wrote {EN_JSON} count={len(mp)} (no version bump, auto via Update button)")

if __name__=="__main__":
    main()
