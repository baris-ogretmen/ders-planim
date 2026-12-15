"""🔎 Teşhis (yalnız okur, hiçbir şey yazmaz/göndermez): son ders günü hatırlatmalarının saat alanlarını gösterir.
Öğrenci adı yok; yalnız sınıf, ders, tarih ve saat alanları yazdırılır."""
import json, urllib.request, datetime
API = "AIzaSyAqeO-yQyQPnLsOqKmSNvVH23WPvneIjaU"; PROJE = "shaped-totem-481514-c5"
def istek(url, veri=None, baslik=None):
    b = {"Content-Type": "application/json"}; b.update(baslik or {})
    r = urllib.request.Request(url, data=(json.dumps(veri).encode() if veri is not None else None), headers=b)
    with urllib.request.urlopen(r, timeout=40) as y: return json.loads(y.read().decode() or "{}")
def deger(v):
    if "stringValue" in v: return v["stringValue"]
    if "integerValue" in v: return int(v["integerValue"])
    if "doubleValue" in v: return v["doubleValue"]
    if "booleanValue" in v: return v["booleanValue"]
    if "mapValue" in v: return {k: deger(x) for k, x in v["mapValue"].get("fields", {}).items()}
    if "arrayValue" in v: return [deger(x) for x in v["arrayValue"].get("values", [])]
    return None
def tr(ms):
    if not ms: return "-"
    return (datetime.datetime.utcfromtimestamp(ms/1000)+datetime.timedelta(hours=3)).strftime("%d.%m %H:%M:%S")
tok = istek("https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=" + API, {"returnSecureToken": True})["idToken"]
d = istek(f"https://firestore.googleapis.com/v1/projects/{PROJE}/databases/(default)/documents/maas_config/k12_odevler", baslik={"Authorization": "Bearer " + tok})
L = deger({"mapValue": {"fields": d.get("fields", {})}}).get("liste", [])
H = [x for x in L if isinstance(x, dict) and x.get("konu") == "Ders günü hatırlatması"]
H.sort(key=lambda x: x.get("tarih") or 0)
print("toplam kayıt", len(L), "· hatırlatma", len(H))
for x in H[-16:]:
    print(f"sinif={x.get('sinif')} ders={x.get('ders')} hatGun={x.get('hatGun')} tarih={tr(x.get('tarih'))} yayin={tr(x.get('yayin'))} bitis={tr(x.get('bitis'))} id={str(x.get('id'))[-6:]} anahtarlar={sorted(k for k in x.keys() if k not in ('detay','metin'))}")
