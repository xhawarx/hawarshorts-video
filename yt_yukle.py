"""Eksik bolumleri YouTube'a yayin saatiyle yukler; gunluk sinir dolunca sessizce durur.
Ortam: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH (gizli)"""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
KANAL = "UC7Swqhl4pVPJp7NYRLtcldw"; G = os.environ.get("YT_API", "https://www.googleapis.com"); T = os.environ.get("YT_TOKEN_URL", "https://oauth2.googleapis.com/token")
class Sinir(Exception): pass

def istek(url, veri=None, bas=None, yontem=None):
    try: return urllib.request.urlopen(urllib.request.Request(url, data=veri, headers=bas or {}, method=yontem), timeout=600)
    except urllib.error.HTTPError as e:
        m = e.read().decode("utf-8", "replace")
        if "uploadLimitExceeded" in m or "quotaExceeded" in m: raise Sinir
        sys.exit(f"HATA {e.code}: {m[:400]}")

def bas():
    v = {"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"], "refresh_token": os.environ["YT_REFRESH"], "grant_type": "refresh_token"}
    return {"Authorization": "Bearer " + json.load(istek(T, urllib.parse.urlencode(v).encode()))["access_token"]}

def kanaldakiler(h):
    k = json.load(istek(f"{G}/youtube/v3/channels?part=contentDetails&mine=true", bas=h)).get("items", [])
    if not k or k[0]["id"] != KANAL: sys.exit("YANLIS KANAL, durduruldu")
    v = json.load(istek(f"{G}/youtube/v3/playlistItems?part=snippet&maxResults=50&playlistId=" + k[0]["contentDetails"]["relatedPlaylists"]["uploads"], bas=h))["items"]
    return {int(m[1]) for x in v if (m := re.search(r"Son 200 Lira \| Bölüm (\d+)\b", x["snippet"]["title"]))}

def govde(b):
    ad = b["metin"].split("\n")[0].replace("/24", "") + (" (Final)" if b["no"] == 24 else ""); s = datetime.fromisoformat(b["saat"])
    d = {"privacyStatus": "private", "publishAt": s.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")} if s > datetime.now(timezone.utc) + timedelta(minutes=15) else {"privacyStatus": "public"}
    return {"snippet": {"title": ad + " #shorts", "description": b["metin"], "tags": ["son 200 lira", "çizgi dizi", "animasyon", "hikaye"], "categoryId": "1", "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
            "status": {**d, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}

def main():
    if not os.environ.get("YT_REFRESH"): print("YouTube izni yok, kurulum bekleniyor"); return
    liste = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "liste.json"), encoding="utf-8")); h = bas(); var = kanaldakiler(h)
    eksik = [b for b in liste if b["no"] >= 9 and b["no"] not in var]  # 1-8 elle yonetiliyor; print("kanalda:", sorted(var), "| eksik:", [b["no"] for b in eksik])
    for b in eksik:
        g = govde(b); d = istek(b["video"]).read()
        try:
            r = istek(f"{G}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", json.dumps(g).encode(), {**bas(), "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(d))})
            json.load(istek(r.headers["Location"], d, {"Content-Type": "video/mp4"}, "PUT"))
        except Sinir: print(f"gunluk sinir dolu, bolum {b['no']} sonraki turda denenecek"); return
        print("YUKLENDI bolum", b["no"], g["status"].get("publishAt", "hemen yayinda"), flush=True)
if __name__ == "__main__": main()
