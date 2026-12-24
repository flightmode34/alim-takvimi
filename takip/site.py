"""Veriden statik site üretir."""
from datetime import date
from html import escape as e
from pathlib import Path

from .kaynaklar import AYLAR, KAMUILAN, OSYM_TAKVIM, baslik_yap

AD = "Alım Takvimi"  # çalışma adı
NOT = ("Bu site resmî kurum değildir. Bilgiler resmî ilanlardan otomatik özetlenir; "
       "başvurmadan önce şartları ve tarihleri ilanın aslından doğrulayın.")

CSS = """
:root{--zemin:#eef2f4;--kagit:#fff;--murekkep:#14252e;--soluk:#566a75;--cizgi:#cfd9de;--ana:#0b5563;--acele:#b3261e;--yakin:#8a5a00}
@media(prefers-color-scheme:dark){:root{--zemin:#0e181d;--kagit:#152329;--murekkep:#e6eef1;--soluk:#9db0b9;--cizgi:#2b3d45;--ana:#6cc5d6;--acele:#ff8f85;--yakin:#e9b657}}
*{box-sizing:border-box}body{margin:0;background:var(--zemin);color:var(--murekkep);font:16px/1.5 "Avenir Next","Segoe UI",Roboto,sans-serif}
a{color:var(--ana)}a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid var(--ana);outline-offset:2px}
.ic{max-width:980px;margin:auto;padding:0 16px}header{background:var(--kagit);border-bottom:1px solid var(--cizgi)}
header .ic{display:flex;flex-wrap:wrap;gap:4px 24px;align-items:center;padding-top:14px;padding-bottom:14px}
.logo{font-weight:700;font-size:1.15rem;color:var(--murekkep);text-decoration:none;margin-right:auto}
nav{display:flex;gap:20px}nav a{padding:8px 0;text-decoration:none}nav a[aria-current]{font-weight:700;border-bottom:3px solid}
h1{font-size:clamp(1.6rem,4.5vw,2.3rem);line-height:1.15;margin:32px 0 8px;text-wrap:balance}h2{font-size:1.15rem;margin:28px 0 8px}
.alt{color:var(--soluk);margin:0 0 20px}.uyari{border:1px solid var(--yakin);color:var(--yakin);padding:10px 14px;border-radius:6px}
form{display:grid;grid-template-columns:2fr repeat(4,1fr);gap:10px;margin-bottom:12px}
label{font-size:.82rem;color:var(--soluk)}input,select{display:block;width:100%;min-height:44px;margin-top:3px;padding:8px 10px;font:inherit;color:var(--murekkep);background:var(--kagit);border:1px solid var(--cizgi);border-radius:6px}
.liste{list-style:none;margin:0 0 40px;padding:0;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px;overflow:hidden}
.liste li+li{border-top:1px solid var(--cizgi)}.liste a{display:grid;grid-template-columns:92px 1fr auto;gap:16px;align-items:center;padding:14px 18px;color:inherit;text-decoration:none}
.liste a:hover{background:var(--zemin)}.kalan{color:var(--ana);font-size:.8rem;line-height:1.2}.kalan b{display:block;font-size:1.75rem;line-height:1;font-variant-numeric:tabular-nums}
.kalan.acele{color:var(--acele)}.kalan.bekle{color:var(--soluk)}.kurum{font-weight:600}.is{color:var(--soluk)}.is::first-letter{text-transform:uppercase}
.tarih{text-align:right;font-size:.88rem;color:var(--soluk);white-space:nowrap}[hidden]{display:none!important}
dl{display:grid;grid-template-columns:minmax(120px,210px) 1fr;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px;padding:8px 18px}
dt,dd{margin:0;padding:10px 0}dt{color:var(--soluk)}.dugme{display:inline-block;background:var(--ana);color:var(--zemin);padding:12px 20px;border-radius:6px;font-weight:600;text-decoration:none;margin:0 10px 10px 0}
.ikinci{background:none;color:var(--ana);border:1px solid}.kaydir{overflow-x:auto;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px;margin-bottom:40px}
tbody .alt{font-weight:400}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:12px 16px;border-top:1px solid var(--cizgi);vertical-align:top}thead th{border:0;color:var(--soluk);font-size:.85rem}td{white-space:nowrap}
footer{color:var(--soluk);font-size:.88rem;border-top:1px solid var(--cizgi);padding:20px 0 40px}
@media(max-width:700px){form{grid-template-columns:1fr 1fr}form label:first-child{grid-column:1/-1}.liste a{grid-template-columns:68px 1fr;gap:4px 12px;padding:14px}.tarih{grid-column:2;text-align:left}dl{grid-template-columns:1fr}dt{padding-bottom:0}dd{padding-top:0}}
"""

JS = """
const bugun=new Date(new Date().toLocaleDateString('en-CA',{timeZone:'Europe/Istanbul'}));
const fark=g=>Math.round((new Date(g)-bugun)/864e5);
document.querySelectorAll('[data-bit]').forEach(x=>{if(x.closest('.duyuru'))return;const k=x.querySelector('.kalan');if(!k)return;
const b=fark(x.dataset.bas),s=fark(x.dataset.bit);let n,y,c='';
if(s<0){x.dataset.durum='bitti';x.hidden=x.tagName==='LI'&&!x.closest('.arsiv');n='–';y='süresi doldu';c='bekle'}
else if(b>0){x.dataset.durum='yakinda';n=b;y='gün sonra açılıyor';c='bekle'}
else{x.dataset.durum='acik';n=s;y=s?'gün kaldı':'bugün son gün';if(s<=3)c='acele'}
k.className='kalan '+c;k.innerHTML='<b>'+n+'</b>'+y});
const f=document.querySelector('form');if(f){const sirala=()=>{const u=document.querySelector('.liste');
[...u.children].sort((a,b)=>{const p=x=>x.dataset.durum==='acik'?fark(x.dataset.bit):1000+fark(x.dataset.bas);return p(a)-p(b)}).forEach(x=>u.append(x))};sirala();
const suz=()=>{const d=new FormData(f),q=d.get('ara').toLocaleLowerCase('tr');let n=0;
document.querySelector('.liste').querySelectorAll('li').forEach(x=>{const v=x.dataset,g=v.durum!=='bitti'&&(!q||v.ara.includes(q))&&(!d.get('durum')||v.durum===d.get('durum'))
&&(!d.get('tur')||(d.get('tur')==='belediye'?v.belediye==='1':v.tur===d.get('tur')))&&(!d.get('il')||v.il===d.get('il'))&&(!d.get('ogr')||v.ogr.split('|').includes(d.get('ogr')));
x.hidden=!g;n+=g});document.getElementById('sayi').textContent=n?n+' ilan gösteriliyor':'Bu filtrelere uyan ilan yok. Bir filtreyi kaldırıp yeniden dene.'};
f.addEventListener('input',suz);f.addEventListener('submit',x=>x.preventDefault());suz()}
"""


def sira_tr(s):
    alfabe = "abcçdefgğhıijklmnoöprsştuüvyz"
    return [alfabe.find(h) for h in s.replace("I", "ı").replace("İ", "i").lower()]


def tr(iso, yil=False):
    d = date.fromisoformat(iso)
    return f"{d.day} {baslik_yap(AYLAR[d.month - 1])}" + (f" {d.year}" if yil else "")


def aralik(k, yil=False):
    return tr(k["bitis"], yil) if k["baslangic"] == k["bitis"] else f"{tr(k['baslangic'], yil)} – {tr(k['bitis'], yil)}"


def _sayfa(baslik, govde, veri, etkin="", kok=""):
    menu = "".join(f'<a href="{kok}{u}"{" aria-current=page" if u == etkin else ""}>{a}</a>'
                   for u, a in (("index.html", "İlanlar"), ("sinavlar.html", "Sınavlar"), ("arsiv.html", "Arşiv")))
    ariza = "".join(f'<p class="uyari">{a} son denemede güncellenemedi. Aşağıdakiler son başarılı taramadan.</p>'
                    for n, a in (("ilanlar", "İlan listesi"), ("sinavlar", "Sınav takvimi"))
                    if veri["kaynaklar"].get(n, {}).get("durum") == "hata")
    g = veri.get("guncelleme", "")
    son = f"Son kontrol: {tr(g[:10], True)} {g[11:]}. " if g else ""
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)} | {AD}</title><style>{CSS}</style></head><body><header><div class="ic"><a class="logo" href="{kok}index.html">{AD}</a><nav aria-label="Ana menü">{menu}</nav></div></header>
<main class="ic">{ariza}{govde}</main><footer><div class="ic">{son}{NOT}</div></footer><script>{JS}</script></body></html>"""


def _satir(k):
    o = k.get("ozet") or {}
    ara = " ".join((k["kurum"], k["baslik"], k["il"])).replace("I", "ı").replace("İ", "i").lower()
    return (f'<li data-bas="{k["baslangic"]}" data-bit="{k["bitis"]}" data-tur="{e(k["tur"])}" data-il="{e(k["il"])}" '
            f'data-belediye="{int(k["belediye"])}" data-ogr="{e("|".join(o.get("ogrenim", [])))}" data-ara="{e(ara)}">'
            f'<a href="ilan/{k["id"]}.html"><span class="kalan"></span><span><span class="kurum">{e(k["kurum"])}</span>'
            f'<br><span class="is">{e(k["baslik"])}</span></span><span class="tarih">{aralik(k)}</span></a></li>')


def _detay(k, veri):
    o = k.get("ozet") or {}
    bak = "İlanda kontrol et"
    kpss = {"var": "İlanda KPSS geçiyor", "geçmiyor": "İlanda KPSS geçmiyor"}.get(o.get("kpss"), bak)
    if o.get("puan_turleri"):
        kpss += f" ({', '.join(o['puan_turleri'])})"
    alan = [("Başvuru tarihleri", aralik(k, True)), ("Kişi sayısı", str(k["sayi"]) if k["sayi"] else bak), ("Tür", k["tur"]),
            ("İl", k["il"] or bak), ("KPSS", kpss), ("İlanda geçen öğrenim düzeyleri", ", ".join(o.get("ogrenim", [])) or bak),
            ("Üst yaş sınırı", f"{o['azami_yas']} yaş" if o.get("azami_yas") else bak), ("Yayın tarihi", tr(k["yayin"], True))]
    dl = "".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in alan)
    link = o.get("basvuru_linki", "")
    dugme = ""
    if link:
        ad = "Başvuru sayfasına git" if "isealim" in link or "iskur.gov.tr" in link else "İlanda verilen siteye git"
        dugme = f'<a class="dugme" href="{e(link)}" rel="noopener">{ad}</a>'
    kalkti = '<p class="uyari">Bu ilan resmî listeden kaldırılmış. İptal edilmiş olabilir, kurumdan doğrula.</p>' if k.get("kalkti") else ""
    govde = (f'<h1>{e(k["kurum"])}</h1><p class="alt is">{e(k["baslik"])}</p>{kalkti}'
             f'<div data-bas="{k["baslangic"]}" data-bit="{k["bitis"]}"><p class="kalan"></p></div><dl>{dl}</dl><p>{dugme}'
             f'<a class="dugme ikinci" href="{KAMUILAN}" rel="noopener">Resmî ilanı Kamu İlan\'da bul</a></p>'
             f'<p class="alt">Kamu İlan tek tek ilanlara kalıcı link vermiyor. Açılan sayfada kurum adıyla arayabilirsin.</p>')
    return _sayfa(f'{k["kurum"]} {k["baslik"]}', govde, veri, kok="../")


def _sinavlar(veri, gun):
    grup = {}
    for s in veri["sinavlar"].values():
        if not s.get("kalkti"):
            grup.setdefault(s["kod"], {"s": s, "a": {}})["a"][s["asama"]] = s
    grup = {k: g for k, g in grup.items() if any(a["bitis"] >= gun for a in g["a"].values())}

    def sira(g):
        return min(a["bitis"] for a in g["a"].values() if a["bitis"] >= gun)

    satir = ""
    for kod, g in sorted(grup.items(), key=lambda x: (sira(x[1]), x[0])):
        h = "".join("<td>" + ("<br>".join(aralik(a, True) for ad, a in g["a"].items() if ad in adlar) or "–") + "</td>"
                    for adlar in (("Ön başvuru", "Başvuru"), ("Geç başvuru",), ("Sınav",), ("Sonuç", "Sonuç açıklama")))
        satir += f'<tr><th scope="row"><a href="{e(g["s"]["link"])}" rel="noopener">{e(kod)}</a><br><span class="alt">{e(g["s"]["ad"])}</span></th>{h}</tr>'
    return (f'<h1>ÖSYM sınav takvimi</h1><p class="alt">{len(grup)} sınav, en yakın tarihe göre sıralı. '
            f'Kaynak: <a href="{OSYM_TAKVIM}" rel="noopener">ÖSYM</a></p><div class="kaydir"><table><thead><tr><th>Sınav</th><th>Başvuru</th>'
            f'<th>Geç başvuru</th><th>Sınav günü</th><th>Sonuç</th></tr></thead><tbody>{satir}</tbody></table></div>')


def _secim(ad, etiket, degerler):
    return (f'<label>{etiket}<select name="{ad}"><option value="">Tümü</option>'
            + "".join(f'<option value="{e(d)}">{e(y)}</option>' for d, y in degerler) + "</select></label>")


def uret(veri, klasor, bugun):
    gun, klasor = bugun.isoformat(), Path(klasor)
    (klasor / "ilan").mkdir(parents=True, exist_ok=True)
    hepsi = sorted(veri["ilanlar"].values(), key=lambda k: (k["bitis"], k["kurum"]))
    guncel = [k for k in hepsi if k["bitis"] >= gun and not k.get("kalkti")]
    eski = [k for k in reversed(hepsi) if k not in guncel]
    duyuru = [k for k in guncel if k["tur"] == "Düzeltme ve iptal"]
    guncel = [k for k in guncel if k not in duyuru]
    ikili = lambda s: [(x, x) for x in s]
    form = ('<form><label>Ara<input name="ara" type="search" placeholder="Kurum veya meslek"></label>'
            + _secim("durum", "Durum", [("acik", "Başvurusu açık"), ("yakinda", "Yakında açılacak")])
            + _secim("tur", "Tür", [("belediye", "Belediyeler")] + ikili(sorted({k["tur"] for k in guncel}, key=sira_tr)))
            + _secim("il", "İl", ikili(sorted({k["il"] for k in guncel if k["il"]}, key=sira_tr)))
            + _secim("ogr", "Öğrenim", ikili(("İlköğretim", "Lise", "Ön lisans", "Lisans", "Lisansüstü"))) + "</form>")
    ana = (f'<h1>Kamu alımları, son başvuru gününe göre</h1><p class="alt" id="sayi" aria-live="polite">{len(guncel)} ilan</p>'
           f'{form}<ul class="liste">{"".join(map(_satir, guncel))}</ul>')
    if duyuru:
        ana += ('<h2>Düzeltme, iptal ve süre uzatma duyuruları</h2><p class="alt">Önceki ilanlarda yapılan değişiklikler. '
                f'Bunlar yeni alım değildir.</p><ul class="liste duyuru">{"".join(map(_satir, duyuru))}</ul>')
    ars = '<h1>Arşiv</h1><p class="alt">Süresi dolan veya resmî listeden kaldırılan ilanlar.</p>'
    ars += f'<ul class="liste arsiv">{"".join(map(_satir, eski))}</ul>' if eski else "<p>Henüz arşivlenen ilan yok.</p>"
    (klasor / "index.html").write_text(_sayfa("Kamu alımları", ana, veri, "index.html"))
    (klasor / "arsiv.html").write_text(_sayfa("Arşiv", ars, veri, "arsiv.html"))
    (klasor / "sinavlar.html").write_text(_sayfa("ÖSYM sınav takvimi", _sinavlar(veri, gun), veri, "sinavlar.html"))
    for k in hepsi:
        (klasor / "ilan" / f'{k["id"]}.html').write_text(_detay(k, veri))
