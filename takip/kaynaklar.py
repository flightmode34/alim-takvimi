"""Kaynak sayfalarını kayda çevirir. Ağ erişimi yalnızca en alttaki sınıftadır."""
import hashlib
import html as _html
import re
import urllib.request
from datetime import date
from http.cookiejar import CookieJar

KAMUILAN = "https://kamuilan.sbb.gov.tr/"
OSYM = "https://www.osym.gov.tr"
OSYM_TAKVIM = OSYM + "/Sayfa/SinavTakvimi"
AYLAR = "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()
ILLER = """Adana Adıyaman Afyonkarahisar Ağrı Aksaray Amasya Ankara Antalya Ardahan Artvin Aydın Balıkesir Bartın
Batman Bayburt Bilecik Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Düzce Edirne Elazığ
Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Iğdır Isparta İstanbul İzmir Kahramanmaraş Karabük
Karaman Kars Kastamonu Kayseri Kilis Kırıkkale Kırklareli Kırşehir Kocaeli Konya Kütahya Malatya Manisa Mardin Mersin
Muğla Muş Nevşehir Niğde Ordu Osmaniye Rize Sakarya Samsun Siirt Sinop Sivas Şanlıurfa Şırnak Tekirdağ Tokat Trabzon
Tunceli Uşak Van Yalova Yozgat Zonguldak""".split()
TURLER = [
    ("Düzeltme ve iptal", r"iptal|düzeltme|uzatım|uzatma"),
    ("Akademik", r"öğretim|araştırma görevlisi|akademik"),
    ("İşçi", r"işçi"),
    ("Sözleşmeli", r"sözleşmeli"),
    ("Askerî ve güvenlik", r"subay|astsubay|uzman erbaş|komiser|polis|bekçi|jandarma"),
    ("Hâkim ve savcı", r"hakim|hâkim|savcı"),
    ("Memur", r"memur|uzman|müfettiş|denetçi|denetmen|zabıta|itfaiye|kontrolör|mühendis|mimar|avukat|tekniker"),
]


def kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def buyuk(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def baslik_yap(s):
    def kelime(m):
        k = m.group(0)
        if kucuk(k) in ("ve", "ile"):
            return kucuk(k)
        return buyuk(k[0]) + kucuk(k[1:])
    return re.sub(r"[^\W\d_]+", kelime, s).replace("T.c.", "T.C.")


def metin(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def kimlik(*parca):
    return hashlib.sha1("|".join(kucuk(p) for p in parca).encode()).hexdigest()[:12]


def _gun_ay(s):
    m = re.search(r"(\d{1,2})\s+(\w+)", s)
    return int(m.group(1)), AYLAR.index(kucuk(m.group(2))) + 1


def _en_yakin(gun, ay, hedef):
    adaylar = []
    for y in (hedef.year - 1, hedef.year, hedef.year + 1):
        try:
            adaylar.append(date(y, ay, gun))
        except ValueError:
            pass
    return min(adaylar, key=lambda d: abs((d - hedef).days))


def _tur(b):
    return next((ad for ad, desen in TURLER if re.search(desen, kucuk(b))), "Diğer")


def _il(kurum):
    k = kucuk(kurum)
    ic = re.search(r"\(([^)]+)\)", k)
    for alan in ([ic.group(1)] if ic else []) + [k]:
        for il in ILLER:
            if re.search(rf"\b{re.escape(kucuk(il))}\b", alan):
                return il
    return ""


def kamuilan_ayristir(sayfa, bugun):
    """İlan listesi. `_indir` alanı yalnızca bu oturumda geçerli PDF adresidir, saklanmaz."""
    sonuc, sayac = [], {}
    gunler = re.split(r"<time class='cbp_tmtime'>", sayfa)[1:]
    for blok in gunler:
        g = re.match(r"\s*<h4>\s*(\d+)\s*</h4>\s*<h3>\s*(\w+)", blok)
        if not g:
            continue
        yayin = _en_yakin(*_gun_ay(f"{g.group(1)} {g.group(2)}"), bugun)
        for m in re.finditer(r"<a href='(ilanDetay\.aspx\?kod=[^']+)'(.*?)</a>", blok, re.S):
            p1 = re.search(r"alt_p1'>(.*?)</p>", m.group(2), re.S)
            p2 = re.search(r"alt_p2'>(.*?)<em[^>]*>(.*?)</em>", m.group(2), re.S)
            if not p1 or not p2:
                continue
            kurum, baslik = metin(p1.group(1)), metin(p2.group(1))
            t = re.search(r"(\d+\s+\w+)\s*-\s*(\d+\s+\w+)", metin(p2.group(2)))
            if not t:
                continue
            bas = _en_yakin(*_gun_ay(t.group(1)), yayin)
            gun, ay = _gun_ay(t.group(2))
            bit = date(bas.year + ((ay, gun) < (bas.month, bas.day)), ay, gun)
            anahtar = (kucuk(kurum), kucuk(baslik), yayin.isoformat())
            sayac[anahtar] = sayac.get(anahtar, 0) + 1
            ek = [str(sayac[anahtar])] if sayac[anahtar] > 1 else []
            sayi = re.match(r"(\d{1,3}(?:\.\d{3})+|\d+)\s", baslik)
            sonuc.append({
                "id": kimlik(*anahtar, *ek),
                "kurum": baslik_yap(kurum), "baslik": kucuk(baslik),
                "sayi": int(sayi.group(1).replace(".", "")) if sayi else None,
                "tur": _tur(baslik), "il": _il(kurum), "belediye": "belediye" in kucuk(kurum),
                "yayin": yayin.isoformat(), "baslangic": bas.isoformat(), "bitis": bit.isoformat(),
                "_indir": KAMUILAN + m.group(1),
            })
    return sonuc


def osym_ayristir(sayfa):
    sonuc = {}
    for blok in re.split(r'(?=<div class="takvimSinavKolon )', sayfa)[1:]:
        ad = re.search(r'data-sinavad="([^"]*)"', blok)
        link = re.search(r'<h6>\s*<a href="(/[^"]*)"', blok)
        parca = [metin(p) for p in re.findall(r"<p(?:\s[^>]*)?>(.*?)</p>", blok, re.S)]
        i = next((n for n, p in enumerate(parca) if p.endswith("Tarihi:")), None)
        if not ad or i is None or i < 1 or i + 1 >= len(parca):
            continue
        t = [f"{y}-{a}-{g}" for g, a, y in re.findall(r"(\d\d)\.(\d\d)\.(\d{4})", parca[i + 1])]
        if not t:
            continue
        asama = parca[i][:-len(" Tarihi:")]
        asama = asama[0] + kucuk(asama[1:])
        r = {"id": kimlik(parca[i - 1], asama), "sinav": _html.unescape(ad.group(1)), "ad": parca[0],
             "kod": parca[i - 1], "asama": asama, "baslangic": t[0], "bitis": t[-1],
             "link": OSYM + link.group(1) if link else OSYM_TAKVIM}
        sonuc[r["id"]] = r
    return list(sonuc.values())


class Oturum:
    """Sıradan ziyaretçi oturumu. Kamu İlan PDF'leri çerez ve yönlendiren sayfa ister."""

    def __init__(self):
        self._ac = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def al(self, adres, yonlendiren=None):
        b = {"User-Agent": "Mozilla/5.0 (compatible; ilan-takip/1.0)"}
        if yonlendiren:
            b["Referer"] = yonlendiren
        with self._ac.open(urllib.request.Request(adres, headers=b), timeout=40) as y:
            return y.read()
