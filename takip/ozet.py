"""İlan PDF'inden temel bilgileri çıkarır. Emin olunmayan alan boş bırakılır."""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .kaynaklar import ILLER, kucuk

_JXA = """ObjC.import('PDFKit');function run(a){
const d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));
return d.isNil()?'':(ObjC.unwrap(d.string)||'')}"""
_RESMI = (".gov.tr", ".bel.tr", ".edu.tr", ".pol.tr", ".tsk.tr", ".k12.tr")


def pdf_metni(veri):
    if not veri.startswith(b"%PDF"):
        raise ValueError("PDF gelmedi")
    with tempfile.TemporaryDirectory() as d:
        yol = Path(d) / "ilan.pdf"
        yol.write_bytes(veri)
        if shutil.which("pdftotext"):
            komut = ["pdftotext", "-layout", str(yol), "-"]
        else:
            komut = ["osascript", "-l", "JavaScript", "-e", _JXA, str(yol)]
        return subprocess.run(komut, capture_output=True, text=True, timeout=60, check=True).stdout


def _basvuru_linkleri(t):
    """En olası başvuru adresi başta olmak üzere ilanda geçen en çok üç resmî adres."""
    adaylar = {}
    for m in re.finditer(r"(?<![@\w.-])(?:https?://|www\.|(?=[\w.-]+\.(?:gov|bel|edu)\.tr\b))[^\s()<>\"'“”’,;@]+(?!@)", t, re.I):
        adres = m.group(0).rstrip(".:/")
        if not adres.lower().startswith("http"):
            adres = "https://" + adres
        try:
            sunucu = (urlsplit(adres).hostname or "").lower()
        except ValueError:
            continue
        if not sunucu.endswith(_RESMI) or sunucu.endswith("osym.gov.tr"):
            continue
        if sunucu.endswith("kariyerkapisi.cbiko.gov.tr"):  # Kariyer Kapısı'nın kapanan eski adresi
            adres, sunucu = "https://kariyerkapisi.gov.tr/isealim", "kariyerkapisi.gov.tr"
        cevre = kucuk(t[max(0, m.start() - 200):m.end() + 120])
        puan = (("başvuru" in cevre) + 3 * ("isealim" in adres.lower()) + ("kariyerkapisi" in sunucu)
                + 2 * ("iskur.gov.tr" in sunucu)
                - 2 * bool(re.search(r"mevzuat|y[oö]nerge|y[oö]netmeli", adres, re.I)))
        adaylar[adres] = max(adaylar.get(adres, (-9, 0)), (puan, -m.start()))
    return sorted(adaylar, key=adaylar.get, reverse=True)[:3]


def il_bul(metin):
    """Yalnızca 'Bolu ili' gibi açık ifadeye güvenir; birden çok il geçiyorsa boş döner."""
    k = kucuk(re.sub(r"\s+", " ", metin))
    bulunan = {il for il in ILLER if re.search(rf"\b{kucuk(il)} ili\b", k)}
    return bulunan.pop() if len(bulunan) == 1 else ""


def ozetle(metin):
    t = re.sub(r"\s+", " ", metin)
    if not t.strip():
        return None
    k = kucuk(t)
    if re.search(r"kpss[^.]{0,40}(aranma|gerekme|istenme|şartsız|şartı yok)", k):
        kpss = "belirsiz"
    else:
        kpss = "var" if "kpss" in k else "geçmiyor"
    puan = sorted({int(p) for p in re.findall(r"(?:\b|KPSS)P[- ]?(\d{1,3})\b", t) if 1 <= int(p) <= 130}) if "kpss" in k else []
    yas = [int(x) for x in re.findall(
        r"(\d{2})\s*(?:\([^)]{1,20}\)\s*)?yaşını(?: \w+){0,2}? (?:doldurma|bitirme|aşma|tamamlama|geçme)(?!k\b)", k)]
    yas = [y for y in yas if 25 <= y <= 60]
    ogr = []
    if re.search(r"ilköğretim|ilkokul", k):
        ogr.append("İlköğretim")
    if re.search(r"\blise\b|ortaöğretim", k):
        ogr.append("Lise")
    if re.search(r"ön ?lisans", k):
        ogr.append("Ön lisans")
    if re.search(r"(?<!ön )(?<!yüksek )\blisans(?! ?üstü)", k):
        ogr.append("Lisans")
    if re.search(r"yüksek lisans|lisansüstü|doktora", k):
        ogr.append("Lisansüstü")
    if kpss == "geçmiyor" and not ogr:
        kpss = "belirsiz"  # şart tablosu okunamamış olabilir
    return {"kpss": kpss, "puan_turleri": [f"P{p}" for p in puan], "ogrenim": ogr,
            "azami_yas": yas[0] if len(set(yas)) == 1 else None, "basvuru_linkleri": _basvuru_linkleri(t)}
