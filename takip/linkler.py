"""Linkleri siteye konmadan önce açıp dener. Son GECERLI günde açılmamış link yayımlanmaz."""
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

from .kaynaklar import kucuk

GECERLI = 3  # gün: site kısa süre kapalıysa daha önce açılan link hemen kaldırılmaz
KARIYER = "https://kariyerkapisi.gov.tr/isealim"
EDEVLET = "https://www.turkiye.gov.tr/arama?aranan=Kariyer%20Kap%C4%B1s%C4%B1"
_TARAYICI = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36"
_YOK = re.compile(r"\b404\b|bulunamadı|not found|domain.*(satılık|for sale)")


def degerlendir(kod, cikis, sayfa):
    """'tamam', 'kirik' (sayfa ya da adres yok) veya 'gecici' (site şu an yanıt vermiyor)."""
    if cikis == 6 or kod in (404, 410):
        return "kirik"
    if cikis or not 200 <= kod < 300:
        return "gecici"
    b = re.search(r"<title[^>]*>(.*?)</title>", sayfa, re.S | re.I)
    return "kirik" if b and _YOK.search(kucuk(unescape(b.group(1)))) else "tamam"


def _ac(adres, *ek):
    with tempfile.TemporaryDirectory() as d:
        dosya = Path(d) / "sayfa"
        r = subprocess.run(["curl", "-sL", "-m", "25", "--proto", "=http,https", "--proto-redir", "=http,https", "-A", _TARAYICI,
                            "-b", "", *ek, "-o", str(dosya), "-w", "%{http_code}", "--", adres], capture_output=True, text=True)
        return degerlendir(int(r.stdout or 0), r.returncode, dosya.read_text(errors="replace") if dosya.exists() else "")


def dene(adres):
    durum = _ac(adres)
    if durum != "tamam":
        # İkinci deneme genel adres sunucusuyla: bazı sağlayıcılar kariyerkapisi.gov.tr adını çözemiyor
        durum = _ac(adres, "--doh-url", "https://cloudflare-dns.com/dns-query")
    return durum


def denetle(adresler, onceki, bugun, dene=dene):
    """Her adres için {'durum', 'son'}; 'son' en son açıldığı gündür."""
    adresler = sorted(set(adresler))
    with ThreadPoolExecutor(8) as havuz:
        durumlar = list(havuz.map(dene, adresler))
    return {a: {"durum": d, "son": bugun.isoformat() if d == "tamam" else onceki.get(a, {}).get("son", "")}
            for a, d in zip(adresler, durumlar)}


def acik(linkler, adres, gun):
    k = linkler.get(adres) or {}
    return bool(k.get("son")) and k["durum"] != "kirik" and k["son"] >= (date.fromisoformat(gun) - timedelta(GECERLI)).isoformat()


def yedekler(adres):
    """Sayfası kalkmış adres için aynı kurum sitesinin ana sayfası."""
    p = urlsplit(adres)
    return [f"{p.scheme}://{p.netloc}"] if p.path.strip("/") or p.query else []


def sec(adaylar, linkler, gun):
    """Adaylar içinden açılan ilk link; hiçbiri açılmıyorsa boş."""
    sira = adaylar + [y for a in adaylar for y in yedekler(a)]
    return next((a for a in sira if acik(linkler, a, gun)), "")
