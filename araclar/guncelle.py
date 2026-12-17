"""Portföyüm veri güncelleyici (GitHub Actions'ta çalışır, yalnızca standart kütüphane).

Kipler:
  python araclar/guncelle.py piyasa   -> veri/piyasa.json (tüm BIST hisseleri, endeksler, döviz) + eksik logolar
  python araclar/guncelle.py gunluk   -> piyasa + fon listesi + takip.txt'deki kodların fiyat geçmişi + TÜFE

Kaynaklar:
  Hisse anlık (15 dk gecikmeli) : TradingView tarayıcı (scanner.tradingview.com)
  Hisse geçmişi + BIST 100      : İş Yatırım HisseTekil
  Fon fiyatı ve geçmişi          : TEFAS (tefas.gov.tr/api/funds)
  Enflasyon (TÜFE)               : TCMB enflasyon verileri sayfası
"""
import html
import json
import os
import re
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI = os.path.join(KOK, "veri")
GECMIS = os.path.join(VERI, "gecmis")
LOGO = os.path.join(KOK, "logo")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
TR = timezone(timedelta(hours=3))
DURUM = {}


def log(*a):
    print(*a, flush=True)


def istek(url, veri=None, json_govde=None, basliklar=None, zaman=40, deneme=3, ham=False):
    h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*", "Accept-Language": "tr-TR,tr;q=0.9"}
    h.update(basliklar or {})
    govde = None
    if json_govde is not None:
        govde = json.dumps(json_govde).encode()
        h["Content-Type"] = "application/json"
    elif veri is not None:
        govde = veri.encode()
    son = None
    for i in range(deneme):
        try:
            req = urllib.request.Request(url, data=govde, headers=h, method="POST" if govde else "GET")
            with urllib.request.urlopen(req, timeout=zaman) as r:
                b = r.read()
                return b if ham else json.loads(b.decode("utf-8"))
        except urllib.error.HTTPError as e:
            son = f"HTTP {e.code}"
            time.sleep(45 if e.code == 429 else 2 * (i + 1))
        except Exception as e:  # ağ hatası, zaman aşımı, bozuk json
            son = str(e)[:120]
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"{url.split('?')[0]}: {son}")


def oku(yol, vars_=None):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return vars_


def yaz(yol, obj):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    tmp = yol + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, yol)


def simdi():
    return datetime.now(TR).strftime("%Y-%m-%dT%H:%M:%S+03:00")


# ------------------------------------------------------------- piyasa (TradingView)
TV = "https://scanner.tradingview.com/{}/scan"
KOLON = ["name", "description", "close", "change", "change_abs", "volume", "Value.Traded", "logoid", "type"]


def tv(pazar, govde):
    js = istek(TV.format(pazar), json_govde=govde, basliklar={"Origin": "https://www.tradingview.com",
                                                             "Referer": "https://www.tradingview.com/"})
    return js.get("data") or []


def piyasa():
    satirlar = tv("turkey", {"filter": [{"left": "exchange", "operation": "equal", "right": "BIST"},
                                        {"left": "type", "operation": "in_range", "right": ["stock", "dr", "fund"]}],
                             "options": {"lang": "tr"}, "markets": ["turkey"], "symbols": {"query": {"types": []}},
                             "columns": KOLON, "sort": {"sortBy": "Value.Traded", "sortOrder": "desc"},
                             "range": [0, 2000]})
    h = {}
    for s in satirlar:
        d = dict(zip(KOLON, s.get("d", [])))
        kod = (d.get("name") or s["s"].split(":")[-1]).upper()
        if not re.fullmatch(r"[A-Z0-9]{2,8}", kod) or d.get("close") is None:
            continue
        h[kod] = {"a": d.get("description") or kod, "f": d["close"], "d": round(d.get("change") or 0, 2),
                  "v": round(d.get("Value.Traded") or 0), "l": d.get("logoid") or ""}
    if len(h) < 50:
        raise RuntimeError(f"TradingView beklenenden az hisse döndü ({len(h)})")
    e = {}
    for pazar, kodlar in (("turkey", ["BIST:XU100", "BIST:XU030", "BIST:XBANK"]),
                          ("forex", ["FX_IDC:USDTRY", "FX_IDC:EURTRY"])):
        try:
            for s in tv(pazar, {"symbols": {"tickers": kodlar, "query": {"types": []}}, "columns": KOLON}):
                d = dict(zip(KOLON, s.get("d", [])))
                k = s["s"].split(":")[-1]
                e[k] = {"a": d.get("description") or k, "f": d.get("close"), "d": round(d.get("change") or 0, 2)}
        except Exception as x:
            log("endeks/döviz alınamadı:", x)
    yaz(os.path.join(VERI, "piyasa.json"), {"t": simdi(), "h": h, "e": e})
    log(f"piyasa.json: {len(h)} hisse, {len(e)} endeks/döviz")
    DURUM["piyasa"] = {"ok": True, "t": simdi(), "n": len(h)}
    return h


def logolar(h, sinir=700):
    os.makedirs(LOGO, exist_ok=True)
    harita = oku(os.path.join(LOGO, "_harita.json"), {})
    n = 0
    for kod, v in h.items():
        lid = v.get("l")
        if not lid or harita.get(kod) == lid and os.path.exists(os.path.join(LOGO, kod + ".svg")):
            continue
        if n >= sinir:
            break
        try:
            svg = istek(f"https://s3-symbol-logo.tradingview.com/{lid}--big.svg", ham=True, deneme=2, zaman=20)
            if b"<svg" in svg[:400] and b"<script" not in svg.lower():
                with open(os.path.join(LOGO, kod + ".svg"), "wb") as f:
                    f.write(svg)
                harita[kod] = lid
                n += 1
        except Exception as x:
            log("logo yok:", kod, x)
    yaz(os.path.join(LOGO, "_harita.json"), harita)
    log(f"logo: {n} yeni")


# ------------------------------------------------------------- hisse geçmişi (İş Yatırım)
ISY = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/HisseTekil"
ISY_H = {"Referer": "https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/sirket-karti.aspx"}


def isy(kod, bas, bit):
    js = istek(f"{ISY}?hisse={kod}&startdate={bas:%d-%m-%Y}&enddate={bit:%d-%m-%Y}", basliklar=ISY_H)
    return js.get("value") or []


def birlestir(kod, yeni):
    """yeni: {tarih: fiyat}. veri/gecmis/KOD.json = {"d": [[tarih, fiyat], ...]}"""
    yol = os.path.join(GECMIS, kod + ".json")
    eski = {t: f for t, f in (oku(yol, {}) or {}).get("d", [])}
    eski.update({t: f for t, f in yeni.items() if f})
    yaz(yol, {"d": [[t, eski[t]] for t in sorted(eski)]})
    return len(eski)


def hisse_gecmisi(kod, xu):
    yol = os.path.join(GECMIS, kod + ".json")
    bit = date.today()
    bas = bit - timedelta(days=12) if os.path.exists(yol) else date(2023, 1, 1)
    satir = isy(kod, bas, bit)
    yeni = {}
    for r in satir:
        try:
            t = datetime.strptime(r["HGDG_TARIH"], "%d-%m-%Y").strftime("%Y-%m-%d")
        except Exception:
            continue
        yeni[t] = r.get("HG_KAPANIS") or r.get("HGDG_KAPANIS")
        if r.get("END_DEGER"):
            xu[t] = r["END_DEGER"]
    return birlestir(kod, yeni)


# ------------------------------------------------------------- fonlar (TEFAS)
TEFAS = "https://www.tefas.gov.tr/api/funds/"


def tefas(uc, govde):
    js = istek(TEFAS + uc, json_govde=govde, basliklar={"Accept": "application/json", "Origin": "https://www.tefas.gov.tr", "Referer": "https://www.tefas.gov.tr/"})
    if isinstance(js, dict):
        if js.get("errorMessage"):
            raise RuntimeError(js["errorMessage"])
        return js.get("resultList") or []
    return js or []


def fon_listesi():
    liste = []
    for tip in ("YAT", "EMK", "BYF"):
        try:
            for f in tefas("fonGetiriBazliBilgiGetir", {"fonTipi": tip, "dil": "TR", "calismaTipi": 2,
                                                        "donemGetiri1a": "1", "donemGetiri3a": "1", "donemGetiri6a": "1",
                                                        "donemGetiriyb": "1", "donemGetiri1y": "1", "donemGetiri3y": "1",
                                                        "donemGetiri5y": "1"}):
                if f.get("fonKodu"):
                    liste.append({"k": f["fonKodu"], "a": f.get("fonUnvan", ""), "t": f.get("fonTurAciklama", "") or tip})
        except Exception as x:
            log("fon listesi", tip, x)
        time.sleep(1.5)
    if liste:
        yaz(os.path.join(VERI, "fon_listesi.json"), liste)
    log(f"fon_listesi.json: {len(liste)} fon")
    return {f["k"]: f for f in liste}


def fon_gecmisi(kod):
    yol = os.path.join(GECMIS, kod + ".json")
    satir = tefas("fonFiyatBilgiGetir", {"fonKodu": kod, "dil": "TR", "periyod": 1 if os.path.exists(yol) else 60})
    yeni = {}
    for r in satir:
        if r.get("tarih") and r.get("fiyat") is not None:
            yeni[str(r["tarih"])[:10]] = float(r["fiyat"])
    if not yeni:
        raise RuntimeError("fiyat gelmedi")
    return birlestir(kod, yeni)


# ------------------------------------------------------------- TÜFE (TCMB)
def tufe():
    sayfa = istek("https://www.tcmb.gov.tr/wps/wcm/connect/tr/tcmb+tr/main+menu/istatistikler/enflasyon+verileri",
                  basliklar={"Accept": "text/html"}, ham=True).decode("utf-8", "ignore")
    aylik = {}
    for tr_ in re.findall(r"<tr[^>]*>(.*?)</tr>", sayfa, re.S):
        hucre = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr_, re.S)]
        if len(hucre) >= 3:
            m = re.search(r"(\d{1,2})-(\d{4})", hucre[0])
            try:
                ay = float(hucre[2].replace("%", "").replace(",", ".").strip())
            except ValueError:
                continue
            if m:
                aylik[f"{m.group(2)}-{int(m.group(1)):02d}"] = ay
    if len(aylik) < 6:
        raise RuntimeError("TCMB tablosu okunamadı")
    yaz(os.path.join(VERI, "tufe.json"), {"aylik": dict(sorted(aylik.items()))})
    log(f"tufe.json: {len(aylik)} ay")


# ------------------------------------------------------------- ana akış
ENDEKS = {"XU100", "XU030", "XBANK"}


def takip_listesi():
    try:
        with open(os.path.join(KOK, "takip.txt"), encoding="utf-8") as f:
            return [s.strip().upper() for s in f if re.fullmatch(r"[A-Za-z0-9]{2,8}", s.strip())]
    except FileNotFoundError:
        return []


def gunluk(h):
    fonlar = {}
    try:
        fonlar = fon_listesi()
        DURUM["fon_listesi"] = {"ok": True, "t": simdi()}
    except Exception as x:
        DURUM["fon_listesi"] = {"ok": False, "hata": str(x)}
    xu, sorun, fon_fiyat = {}, [], oku(os.path.join(VERI, "fonlar.json"), {}).get("f", {})
    kodlar = list(dict.fromkeys(takip_listesi() + ["THYAO"]))
    endeks = (oku(os.path.join(VERI, "piyasa.json"), {}) or {}).get("e", {})
    for kod in kodlar:
        if kod in ENDEKS:
            continue  # endekslerin günlük kapanışı aşağıda TradingView'den eklenir
        try:
            if kod in h:
                n = hisse_gecmisi(kod, xu)
                time.sleep(0.4)
            else:
                n = fon_gecmisi(kod)
                d = oku(os.path.join(GECMIS, kod + ".json"))["d"]
                son, once = d[-1], d[-2] if len(d) > 1 else d[-1]
                fon_fiyat[kod] = {"a": (fonlar.get(kod) or {}).get("a", fon_fiyat.get(kod, {}).get("a", kod)),
                                  "f": son[1], "t": son[0], "d": round((son[1] / once[1] - 1) * 100, 2) if once[1] else 0}
                time.sleep(1.5)
            log(f"geçmiş {kod}: {n} gün")
        except Exception as x:
            sorun.append(f"{kod}: {x}")
            log("geçmiş alınamadı", kod, x)
    if xu:
        birlestir("XU100", xu)
    # Bugünün kapanışını TradingView'den de ekle (İş Yatırım geç güncellenirse)
    bugun = datetime.now(TR).strftime("%Y-%m-%d")
    if datetime.now(TR).weekday() < 5 and datetime.now(TR).hour >= 18:
        for kod in kodlar:
            if kod in h:
                birlestir(kod, {bugun: h[kod]["f"]})
        for kod in ("XU030", "XBANK"):
            if (endeks.get(kod) or {}).get("f"):
                birlestir(kod, {bugun: endeks[kod]["f"]})
    yaz(os.path.join(VERI, "fonlar.json"), {"t": simdi(), "f": fon_fiyat})
    DURUM["gecmis"] = {"ok": not sorun, "t": simdi(), "sorun": sorun}
    try:
        tufe()
        DURUM["tufe"] = {"ok": True, "t": simdi()}
    except Exception as x:
        DURUM["tufe"] = {"ok": False, "hata": str(x)}
        log("TÜFE alınamadı:", x)


def main():
    kip = sys.argv[1] if len(sys.argv) > 1 else "piyasa"
    os.makedirs(GECMIS, exist_ok=True)
    DURUM.update(oku(os.path.join(VERI, "durum.json"), {}))
    h = (oku(os.path.join(VERI, "piyasa.json"), {}) or {}).get("h", {})
    try:
        h = piyasa()
    except Exception as x:
        DURUM["piyasa"] = {"ok": False, "hata": str(x), "t": simdi()}
        log("PİYASA ALINAMADI:", x)
    if h:
        try:
            logolar(h, 700 if kip == "gunluk" else 60)
        except Exception as x:
            log("logolar:", x)
    if kip == "gunluk":
        gunluk(h)
    yaz(os.path.join(VERI, "durum.json"), DURUM)


if __name__ == "__main__":
    main()
