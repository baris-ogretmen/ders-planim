"""☁️ Ders günü hatırlatması — sunucuda otomatik (Barış Öğretmen, Sürüm 16 · 29 Kasım 2026 · nöbet: Sürüm 18 · 6 Aralık 2026)
GitHub zamanlanmış görevi bunu çalıştırır. Barış'ın Ders Planı sayfasını gerçek tarayıcıda açar,
tahtanın/telefonun buluta bıraktığı ayar yedeğini yükler ve sayfanın KENDİ tam otomatik akışını çalıştırır.
Hiçbir anahtar/şifre bu dosyada yok: Firebase web yapılandırması zaten sayfanın içinde herkese açık."""
import json, os, sys, time, urllib.request

API = "AIzaSyAqeO-yQyQPnLsOqKmSNvVH23WPvneIjaU"
PROJE = "shaped-totem-481514-c5"
SAYFA = os.environ.get("DP_SAYFA", "https://baris-ogretmen.github.io/ders-planim/")
KASA = "https://baris-kasa.barilkay466.workers.dev"
DENEME = os.environ.get("DENEME", "0") == "1"
# Uyarı bildirimleri günde bir kez (16:13 görevinde ya da elle çalıştırınca) gitsin; dört görevin hepsinde tekrar etmesin.
ZAMAN = os.environ.get("ZAMAN", "")
UYARI_GUNU = (ZAMAN == "" or not ZAMAN.startswith(("11 4", "41 4", "3 16", "33 16", "53 8", "23 10")))  # öğleden sonra kapılarının ilk turu (nöbet sonraki turlarda kapatır)

def istek(url, veri=None, baslik=None):
    b = {"Content-Type": "application/json"}; b.update(baslik or {})
    r = urllib.request.Request(url, data=(json.dumps(veri).encode() if veri is not None else None), headers=b)
    with urllib.request.urlopen(r, timeout=40) as y:
        return json.loads(y.read().decode() or "{}")

def bildir(baslik, govde):
    try:
        veri = {"hedef": {"uyg": "robotikplan", "rol": ["kullanici"]}, "veri": {"baslik": baslik, "govde": govde, "url": SAYFA + "#oto", "etiket": "sunucu" + str(int(time.time()))}}
        r = urllib.request.Request(KASA + "/olay", data=json.dumps(veri).encode(), headers={"Content-Type": "text/plain"})
        urllib.request.urlopen(r, timeout=30).read()
    except Exception as e:
        print("bildirim gönderilemedi:", e)

def yedek_oku():
    tok = istek("https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=" + API, {"returnSecureToken": True})["idToken"]
    d = istek(f"https://firestore.googleapis.com/v1/projects/{PROJE}/databases/(default)/documents/maas_config/robotik_sunucu_baris",
              baslik={"Authorization": "Bearer " + tok})
    f = d.get("fields", {})
    ls = json.loads(f.get("ls", {}).get("stringValue", "{}") or "{}")
    t = int(f.get("t", {}).get("integerValue", "0") or 0)
    return ls, t

def main():
    try:
        ls, t = yedek_oku()
    except Exception as e:
        print("yedek okunamadı:", e)
        ls, t = {}, 0
    yas_gun = (time.time() * 1000 - t) / 864e5 if t else 999
    print(f"yedek: {len(ls)} anahtar · {yas_gun:.1f} gün önce")
    if not ls:
        if not DENEME and UYARI_GUNU: bildir("⚠️ Otomatik hatırlatma bekliyor", "Ders Planı’nı tahtada ya da telefonda bir kez aç — ayarların buluta yedeklensin, sonra sen açmasan da her akşam kendiliğinden gider.")
        return 0
    if yas_gun > 10 and not DENEME and UYARI_GUNU:
        bildir("⚠️ Ders Planı 10 gündür açılmadı", "Programın değişmiş olabilir. Tahtada ya da telefonda Ders Planı’nı bir kez aç, ayarlar tazelensin (hatırlatmalar yine gönderiliyor).")
    return tur(ls)

def tr_dk():
    t = time.gmtime(time.time() + 3 * 3600)
    return t.tm_hour * 60 + t.tm_min

def tur(ls):
    if DENEME:
        ls["zstd_bs_kapali"] = "true"
    from playwright.sync_api import sync_playwright
    tohum = "(()=>{try{if(sessionStorage.getItem('__dkTohum'))return;var o=" + json.dumps(ls) + ";for(var k in o)localStorage.setItem(k,o[k]);sessionStorage.setItem('__dkTohum','1');}catch(e){}})();"
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox"])
        ctx = br.new_context(timezone_id="Europe/Istanbul", locale="tr-TR", viewport={"width": 1280, "height": 900})
        ctx.add_init_script(tohum)
        if DENEME:
            # Deneme: sayfa ne yaparsa yapsın hiçbir yazma dışarı çıkmasın (Firestore yazma kanalı + kasa bildirimleri kapalı; okuma serbest)
            def suzgec(route):
                rq = route.request; u = rq.url
                if rq.method != "GET" and ("google.firestore.v1.Firestore/Write" in u or ":commit" in u or "baris-kasa" in u):
                    print("DENEME · engellendi:", rq.method, u.split("?")[0][:120]); return route.abort()
                return route.continue_()
            ctx.route("**/*", suzgec)
        sf = ctx.new_page()
        sf.on("console", lambda m: print("konsol:", m.type, m.text[:300]) if m.type in ("error",) else None)
        sf.on("dialog", lambda d: d.dismiss())
        sf.goto(SAYFA + ("#oto-sunucu-deneme" if DENEME else "#oto-sunucu"), wait_until="load", timeout=90000)
        bas = time.time(); son = None
        while time.time() - bas < 240:
            son = sf.evaluate("()=>window.__OTO_SUNUCU||null")
            if son and son.get("durum") == "bitti": break
            sf.wait_for_timeout(2000)
        print("SONUÇ:", json.dumps(son, ensure_ascii=False, indent=1)[:6000])
        sf.wait_for_timeout(4000)  # kasa/Firestore istekleri bitsin
        br.close()
    if not son or son.get("durum") != "bitti":
        if not DENEME and not getattr(tur, "uyardi", False):
            tur.uyardi = True; bildir("⚠️ Otomatik hatırlatma çalışamadı", "Sunucu Ders Planı’nı açamadı. Tahtada Ders Planı açıksa yine kendisi gönderir; istersen Ders Planı → Otomatik Pilot’tan elle gönder.")
        return 1
    r = str((son.get("sonuc") or {}).get("r", ""))
    if r.startswith("hata") and not DENEME and not getattr(tur, "uyardi", False):
        tur.uyardi = True
        bildir("⚠️ Otomatik hatırlatma hatası", "Ayrıntı: " + r[:120] + " — dokun, tek dokunuşla gönder.")
    tur.son = son
    return 0

def nobet():
    """Sürüm 18 · NÖBET: GitHub'ın zamanlanmış görevleri saatlerce gecikebiliyor ya da hiç çalışmıyor (4–5 Aralık).
    Bu yüzden öğleden sonra başlayan görev KAPANMAZ: 19:35'e kadar her 8 dakikada bir yeniden bakar.
    Hatırlatma ders bitince hazırlanır, velilere 18:45'te açılır; açılınca Barış'a "gitti" bildirimi gider, nöbet biter.
    Aynı anda iki görev çalışmaz (concurrency), tekrar bakmak çift gönderim yapmaz (sayfa zaten gidenleri atlar)."""
    global UYARI_GUNU
    bas = time.time(); kod = 0; n = 0
    while True:
        n += 1
        print(f"── nöbet turu {n} · TR {tr_dk()//60:02d}:{tr_dk()%60:02d}")
        tur.son = None
        try:
            kod = main()
        except Exception as e:
            print("tur hatası:", e); kod = 1
        UYARI_GUNU = False  # uyarılar yalnız ilk turda
        son = tur.son or {}
        gitti = str((son.get("sonuc") or {}).get("gitti", ""))
        dk = tr_dk()
        if dk >= 18 * 60 + 45 and (gitti.startswith("bildirildi") or gitti == "zaten"):
            print("nöbet bitti: hatırlatma velilere açıldı, bildirim gitti"); break
        if time.gmtime(time.time() + 3 * 3600).tm_wday == 4 and dk >= 17 * 60:
            print("Cuma: Pazartesi'nin hatırlatması hazırlandıysa Pazar 18:45'te açılır; Pazar nöbeti de bakar"); break
        if dk >= 19 * 60 + 35 or time.time() - bas > 330 * 60:
            print("nöbet süresi doldu"); break
        time.sleep(8 * 60)
    return kod

if __name__ == "__main__":
    # Öğleden sonra (14:30–19:35 TR) zamanlanmış görev → nöbet; diğer saatler ve elle çalıştırma → tek tur
    # Sürüm 30: erken kapılar (09:23 / 11:53 / 13:23) da nöbete geçer — gecikmeli bile gelse akşama kadar bekler
    if ZAMAN and not DENEME and 9 * 60 <= tr_dk() < 19 * 60 + 35 and not ZAMAN.startswith(("11 4", "41 4")):
        sys.exit(nobet())
    sys.exit(main())
