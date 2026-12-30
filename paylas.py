"""Saati gelen ilk eksik bolumu Instagram'da paylasir. Hesapta zaten olan bolumu atlar.
Ortam: IG_TOKEN (gizli), AKTIF=1 (yoksa yalnizca ne yapacagini yazar)"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
API = os.environ.get("IG_API", "https://graph.instagram.com/v27.0"); JETON = os.environ.get("IG_TOKEN", ""); BEKLE = float(os.environ.get("BEKLE", "10"))

def istek(yol, veri=None, **p):
    url = f"{API}/{yol}" + ("?" + urllib.parse.urlencode(p) if p else "")
    r = urllib.request.Request(url, data=urllib.parse.urlencode(veri).encode() if veri is not None else None, headers={"Authorization": "Bearer " + JETON})
    try:
        with urllib.request.urlopen(r, timeout=120) as c: return json.load(c)
    except urllib.error.HTTPError as e: sys.exit(f"HATA {e.code} {yol.split('/')[-1]}: {e.read().decode('utf-8', 'replace')[:400]}")

def yayindakiler():
    v = istek("me/media", fields="caption", limit=100)["data"]
    return {int(m[1]) for x in v if (m := re.search(r"Son 200 Lira \| Bölüm (\d+)/", x.get("caption") or ""))}

def main():
    if not JETON: print("IG_TOKEN yok, kurulum bekleniyor"); return
    liste = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "liste.json"), encoding="utf-8")); var = yayindakiler()
    sira = [x for x in liste if x["no"] not in var and datetime.fromisoformat(x["saat"]) <= datetime.now(timezone.utc)]
    print("yayinda:", sorted(var), "| saati gelen eksik:", [x["no"] for x in sira])
    if not sira: return
    b = sira[0]
    if os.environ.get("AKTIF") != "1": print(f"DENEME: bolum {b['no']} paylasilacakti"); return
    ben = istek("me", fields="user_id,username"); print("hesap:", ben["username"])
    if ben["username"] != os.environ.get("HESAP", "hawarshorts"): sys.exit("YANLIS HESAP, durduruldu")
    kap = istek(f"{ben['user_id']}/media", {"media_type": "REELS", "video_url": b["video"], "caption": b["metin"], "share_to_feed": "true", "is_ai_generated": "true"})["id"]
    for _ in range(60):
        d = istek(kap, fields="status_code,status")
        if d["status_code"] == "FINISHED": break
        if d["status_code"] in ("ERROR", "EXPIRED"): sys.exit(f"video islenemedi: {d}")
        time.sleep(BEKLE)
    else: sys.exit("video zamaninda islenmedi, sonraki turda yeniden denenecek")
    if b["no"] in yayindakiler(): print("bu arada yayinlanmis, atlandi"); return
    print("YAYINLANDI bolum", b["no"], istek(f"{ben['user_id']}/media_publish", {"creation_id": kap})["id"])
if __name__ == "__main__": main()
