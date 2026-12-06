#!/usr/bin/env python3
"""Telifsiz kaynaklardan video arama/indirme.

  python3 fetch.py nasa-search "Artemis II crew"         # NASA arşivinde ara
  python3 fetch.py nasa-get <nasa_id> <cikti.mp4> [large|medium|orig]
  python3 fetch.py commons-search "Buster Keaton"         # Wikimedia Commons'ta ara
  python3 fetch.py commons-get "File:....webm" <cikti>    # 720p sürümünü indir

Wikimedia robot politikası iletişim bilgisi içeren bir User-Agent ister:
CONTACT_URL ortam değişkenine projenin GitHub adresi verilir. İstekler sırayla ve
yavaş yapılır; 429 gelirse zorlanmaz, o kaynak atlanır.
"""
import json, os, subprocess, sys, time, urllib.parse

UA = f"TurkceShortsBot/1.0 ({os.environ.get('CONTACT_URL', 'https://github.com/sametbek4/Youtube-short')}) curl"

def curl_json(url):
    for a in range(3):
        r = subprocess.run(["curl", "-s", "-A", UA, url], capture_output=True, text=True).stdout
        try:
            return json.loads(r)
        except Exception:
            time.sleep(10 * (a + 1))
    raise SystemExit(f"JSON alınamadı: {url}")

def download(url, out):
    r = subprocess.run(["curl", "-s", "-L", "-A", UA, "-o", out, "-w", "%{http_code}", url],
                       capture_output=True, text=True).stdout
    ok = subprocess.run(["ffprobe", "-v", "error", out], capture_output=True).returncode == 0
    if r != "200" or not ok:
        if os.path.exists(out): os.remove(out)
        raise SystemExit(f"İndirme başarısız ({r}): {url}")
    print("OK", out)

def nasa_search(q):
    d = curl_json("https://images-api.nasa.gov/search?media_type=video&q=" + urllib.parse.quote(q))
    for it in d["collection"]["items"][:25]:
        x = it["data"][0]
        print(f"{x.get('date_created','')[:10]} | {x['nasa_id']} | {x['title'][:90]}")

def nasa_get(nid, out, size="large"):
    d = curl_json("https://images-api.nasa.gov/asset/" + urllib.parse.quote(nid))
    hrefs = [i["href"] for i in d["collection"]["items"] if i["href"].endswith(".mp4")]
    for pref in (size, "large", "orig", "medium"):
        h = [x for x in hrefs if x.endswith(f"~{pref}.mp4")]
        if h:
            return download(h[0].replace("http://", "https://").replace(" ", "%20"), out)
    raise SystemExit("mp4 bulunamadı")

def commons_search(q):
    d = curl_json("https://commons.wikimedia.org/w/api.php?action=query&list=search&srnamespace=6"
                  "&format=json&srlimit=25&srsearch=" + urllib.parse.quote("filetype:video " + q))
    for r in d["query"]["search"]:
        print(r["title"])

def commons_get(title, out):
    d = curl_json("https://commons.wikimedia.org/w/api.php?action=query&prop=imageinfo&iiprop=url"
                  "&format=json&titles=" + urllib.parse.quote(title))
    url = list(d["query"]["pages"].values())[0]["imageinfo"][0]["url"].split("?")[0]
    f = url.rsplit("/", 1)[1]
    tr = url.replace("/commons/", "/commons/transcoded/") + f"/{f}.720p.vp9.webm"
    try:
        download(tr, out)
    except SystemExit:
        time.sleep(5); download(url, out)

if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"nasa-search": nasa_search, "nasa-get": nasa_get,
     "commons-search": commons_search, "commons-get": commons_get}[cmd](*a)
