"""Veriden statik site üretir."""
from datetime import date
import os
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit

from . import linkler
from .kaynaklar import AYLAR, KAMUILAN, OSYM_TAKVIM, baslik_yap

AD = "Alım Takvimi"  # çalışma adı
NOT = ("Bu site resmî kurum değildir. Bilgiler resmî ilanlardan otomatik özetlenir; "
       "başvurmadan önce şartları ve tarihleri ilanın aslından doğrulayın.")

# Yorumların tutulduğu Supabase projesi (kurulum: yorum/kurulum.sql). Anahtar herkese açık türdendir, gizli değildir.
# Adres boşsa yorum bölümü sayfaya hiç konmaz.
YORUM_URL = os.environ.get("YORUM_URL", "https://aneseuqmzsfvdtezbpqq.supabase.co")
YORUM_ANAHTAR = os.environ.get("YORUM_ANAHTAR", "sb_publishable_Q8UXlahpJhXYYquz7vtznA_S1LJ25_k")

# tür: (sınıf, görünen ad, açıklama). Sıra sayfadaki sıradır.
KATEGORI = {
    "Memur": ("memur", "Memur", "Kadrolu memur, uzman ve müfettiş yardımcısı, zabıta, itfaiye"),
    "Sözleşmeli": ("sozlesmeli", "Sözleşmeli", "Kurumların ve üniversitelerin sözleşmeli personel alımları"),
    "İşçi": ("isci", "İşçi", "Sürekli ve geçici işçi alımları"),
    "Akademik": ("akademik", "Akademik", "Öğretim üyesi, öğretim görevlisi, araştırma görevlisi"),
    "Askerî ve güvenlik": ("asker", "Asker ve polis", "Subay, astsubay, uzman erbaş ve emniyet alımları"),
    "Diğer": ("diger", "Diğer", "Türü ilan başlığından anlaşılmayan alımlar"),
}

CSS = """
:root{--zemin:#eef2f4;--kagit:#fff;--murekkep:#14252e;--soluk:#566a75;--cizgi:#cfd9de;--ana:#0b5563;--acele:#b3261e;--yakin:#8a5a00}
@media(prefers-color-scheme:dark){:root{--zemin:#0e181d;--kagit:#152329;--murekkep:#e6eef1;--soluk:#9db0b9;--cizgi:#2b3d45;--ana:#6cc5d6;--acele:#ff8f85;--yakin:#e9b657}}
*{box-sizing:border-box}body{margin:0;word-break:normal;overflow-wrap:break-word;background:var(--zemin);color:var(--murekkep);font:16px/1.5 "Avenir Next","Segoe UI",Roboto,sans-serif}
a{color:var(--ana)}a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid var(--ana);outline-offset:2px}
.ic{max-width:980px;margin:auto;padding:0 16px}header{background:var(--kagit);border-bottom:1px solid var(--cizgi)}
header .ic{display:flex;flex-wrap:wrap;gap:4px 24px;align-items:center;padding-top:14px;padding-bottom:14px}
.logo{font-weight:700;font-size:1.15rem;color:var(--murekkep);text-decoration:none;margin-right:auto}
nav{display:flex;gap:20px}nav a{padding:8px 0;text-decoration:none}nav a[aria-current]{font-weight:700;border-bottom:3px solid}
h1{font-size:clamp(1.6rem,4.5vw,2.3rem);line-height:1.15;margin:32px 0 8px;text-wrap:balance}h2{font-size:1.15rem;margin:28px 0 8px}
.alt{color:var(--soluk);margin:0 0 20px}.uyari{border:1px solid var(--yakin);color:var(--yakin);padding:10px 14px;border-radius:6px}
#suz{display:grid;grid-template-columns:2fr repeat(3,1fr);gap:10px;margin-bottom:20px}
label{font-size:.82rem;color:var(--soluk)}input,select,textarea{display:block;width:100%;min-height:44px;margin-top:3px;padding:8px 10px;font:inherit;color:var(--murekkep);background:var(--kagit);border:1px solid var(--cizgi);border-radius:6px}
.liste{list-style:none;margin:0 0 40px;padding:0;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px;overflow:hidden}
.liste li+li{border-top:1px solid var(--cizgi)}.liste a{display:grid;grid-template-columns:92px 1fr auto;gap:16px;align-items:center;padding:14px 18px;color:inherit;text-decoration:none}
.liste a:hover{background:var(--zemin)}.kalan{color:var(--ana);font-size:.8rem;line-height:1.2}.kalan b{display:block;font-size:1.75rem;line-height:1;font-variant-numeric:tabular-nums}
.kalan.acele{color:var(--acele)}.kalan.bekle{color:var(--soluk)}.kurum{font-weight:600}.is{color:var(--soluk)}.is::first-letter{text-transform:uppercase}
.tarih{text-align:right;font-size:.88rem;color:var(--soluk);white-space:nowrap}[hidden]{display:none!important}
dl{display:grid;grid-template-columns:minmax(120px,210px) 1fr;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px;padding:8px 18px}
dt,dd{margin:0;padding:10px 0}dt{color:var(--soluk)}.dugme{display:inline-block;background:var(--ana);color:var(--zemin);padding:12px 20px;border-radius:6px;font-weight:600;text-decoration:none;margin:0 10px 10px 0}
.ikinci{background:none;color:var(--ana);border:1px solid}.kaydir{overflow-x:auto;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px;margin-bottom:40px}
tbody .alt{font-weight:400}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:12px 16px;border-top:1px solid var(--cizgi);vertical-align:top}thead th{border:0;color:var(--soluk);font-size:.85rem}tbody th{min-width:210px}td span span{white-space:nowrap}
.baglanti{display:grid;gap:10px;margin:0 0 12px}.baglanti a{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:68px;padding:12px 20px;border:2px solid var(--ana);border-radius:8px;text-decoration:none;line-height:1.3;color:var(--ana);background:var(--kagit)}
.baglanti a.asil{background:var(--ana);color:var(--zemin)}.baglanti b{display:block;font-size:1.1rem}.baglanti small{font-size:.88rem;overflow-wrap:anywhere}.baglanti a::after{content:"↗";font-size:1.5rem;line-height:1}.baglanti a:hover{filter:brightness(1.12)}
.yorumlar{margin:36px 0 48px;padding-top:4px;border-top:1px solid var(--cizgi)}.yorumlar h2{font-size:1.35rem}.yorumlar ul{list-style:none;margin:0 0 20px;padding:0}.yorumlar li{padding:12px 16px;margin-bottom:8px;background:var(--kagit);border:1px solid var(--cizgi);border-radius:8px}
.yorumlar li p{margin:4px 0 0;white-space:pre-line;overflow-wrap:anywhere}.yorumlar time{margin-left:10px;color:var(--soluk);font-size:.85rem}.yorumlar form{display:grid;gap:12px;max-width:640px}.yorumlar textarea{min-height:110px;resize:vertical}
.yorumlar .dugme{justify-self:start;min-height:48px;margin:0;border:0;font:inherit;font-weight:600;cursor:pointer}.yorumlar .dugme:disabled{opacity:.6}.yorumlar .alt{margin:0;font-size:.88rem}.yorumlar .durum{margin-bottom:12px}.yorumlar .mesaj{margin:0;font-weight:600}.mesaj.kotu{color:var(--acele)}.tuzak{position:absolute;left:-9999px}
footer{color:var(--soluk);font-size:.88rem;border-top:1px solid var(--cizgi);padding:20px 0 40px}.sayac{margin:10px 0 0;text-align:right;font-size:.72rem;opacity:.75}
.k-memur{--k:#1d5fa8}.k-sozlesmeli{--k:#7a3e9d}.k-isci{--k:#b04a08}.k-akademik{--k:#1b7048}.k-asker{--k:#5b5f1c}.k-belediye{--k:#0b6e7a}.k-diger{--k:#5a6872}.k-hepsi{--k:#14252e}.k-duyuru{--k:#8a5a00}
.kutular{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:0 0 16px}
.kutular button{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:56px;padding:10px 14px;font:inherit;font-weight:600;line-height:1.2;text-align:left;color:#fff;background:var(--k);border:2px solid transparent;border-radius:8px;cursor:pointer}
.kutular button b{font-size:1.25rem;font-variant-numeric:tabular-nums}.kutular.secili button:not([aria-pressed=true]){opacity:.55}
.kutular button[aria-pressed=true]{box-shadow:0 0 0 2px var(--zemin),0 0 0 5px var(--k)}button:focus-visible{outline:3px solid var(--ana);outline-offset:3px}
.k-hepsi button,button.k-hepsi{border-color:var(--cizgi)}
.bolum{margin:0 0 28px}.bolum h2{display:flex;justify-content:space-between;gap:12px;margin:0;padding:10px 18px;background:var(--k);color:#fff;border-radius:8px 8px 0 0}
.bolum .liste{margin:0;border-radius:0 0 8px 8px;border-width:0 1px 1px 0}.bolum .liste li,.arsiv li{border-left:5px solid var(--k)}.bolum .aciklama{margin:0;padding:8px 18px;background:var(--kagit);border:1px solid var(--cizgi);border-width:0 1px 1px 1px;border-left:5px solid var(--k);color:var(--soluk);font-size:.88rem}
.tumu{display:block;width:100%;min-height:48px;margin-top:8px;font:inherit;font-weight:600;color:var(--murekkep);background:var(--kagit);border:2px solid var(--k);border-radius:8px;cursor:pointer}
.rozet{display:inline-block;padding:1px 9px;border-radius:4px;background:var(--k);color:#fff;font-size:.78rem;font-weight:600}
@media(max-width:940px){.kaydir thead,.bos{display:none}.kaydir table,.kaydir tbody,.kaydir tr,.kaydir th{display:block}.kaydir tr{padding:12px 14px;border-top:1px solid var(--cizgi)}.kaydir tr:first-child{border:0}.kaydir th{min-width:0;padding:0 0 6px;border:0}
.kaydir td{padding:3px 0;border:0;white-space:normal}.kaydir td[data-ad]{display:grid;grid-template-columns:104px 1fr;gap:8px}.kaydir td::before{content:attr(data-ad);color:var(--soluk)}}
@media(max-width:700px){.kutular{grid-template-columns:1fr 1fr;gap:8px}#suz{grid-template-columns:repeat(3,1fr);gap:8px}#suz label:first-child{grid-column:1/-1}select{padding:8px 4px}h1{margin-top:22px}.liste a{grid-template-columns:68px 1fr;gap:4px 12px;padding:14px}.tarih{grid-column:2;text-align:left}dl{grid-template-columns:1fr}dt{padding-bottom:0}dd{padding-top:0}}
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
const f=document.getElementById('suz');if(f){const AZ=5,kutular=document.querySelector('.kutular'),bolumler=[...document.querySelectorAll('.bolum[data-tur]')];
let tur='';try{tur=sessionStorage.getItem('tur')||''}catch(_){}
const uyar=(v,t)=>!t||(t==='belediye'?v.belediye==='1':v.tur===t);
const canli=[...document.querySelectorAll('.bolum[data-tur] li')].filter(x=>x.dataset.durum!=='bitti');
kutular.querySelectorAll('button').forEach(b=>{const n=canli.filter(x=>uyar(x.dataset,b.value)).length;b.querySelector('b').textContent=n;b.hidden=!n});
if(!kutular.querySelector('button[value="'+tur+'"]:not([hidden])'))tur='';
const p=x=>x.dataset.durum==='acik'?fark(x.dataset.bit):1000+fark(x.dataset.bas);
bolumler.forEach(b=>{const u=b.querySelector('.liste');[...u.children].sort((x,y)=>p(x)-p(y)).forEach(x=>u.append(x))});
const suz=()=>{const d=new FormData(f),q=d.get('ara').trim().toLocaleLowerCase('tr'),dar=!tur&&!q&&!d.get('durum')&&!d.get('il')&&!d.get('ogr');let n=0;
bolumler.forEach(b=>{let m=0;b.querySelectorAll('li').forEach(x=>{const v=x.dataset,g=v.durum!=='bitti'&&uyar(v,tur)&&(!q||v.ara.includes(q))&&(!d.get('durum')||v.durum===d.get('durum'))
&&(!d.get('il')||v.il===d.get('il'))&&(!d.get('ogr')||v.ogr.split('|').includes(d.get('ogr')));m+=g;x.hidden=!g||(dar&&m>AZ)});
b.hidden=!m;b.querySelector('h2 span').textContent=m+' ilan';const t=b.querySelector('.tumu');t.hidden=!(dar&&m>AZ);t.textContent=m+' ilanın hepsini göster';n+=m});
kutular.classList.toggle('secili',!!tur);kutular.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.value===tur));
document.getElementById('sayi').textContent=n?n+' ilan, son başvuru gününe göre sıralı':'Bu seçimlere uyan ilan yok. Birini kaldırıp yeniden dene.'};
const sec=t=>{tur=t;try{sessionStorage.setItem('tur',t)}catch(_){}suz()};
kutular.addEventListener('click',x=>{const b=x.target.closest('button');if(b)sec(b.value===tur?'':b.value)});
bolumler.forEach(b=>b.querySelector('.tumu').addEventListener('click',()=>{sec(b.dataset.tur);kutular.scrollIntoView()}));
f.addEventListener('input',suz);f.addEventListener('submit',x=>x.preventDefault());suz()}
const yb=document.querySelector('.yorumlar');if(yb){const {ilan,url,anahtar}=yb.dataset,yf=yb.querySelector('form'),ul=yb.querySelector('ul'),durum=yb.querySelector('.durum'),mesaj=yb.querySelector('.mesaj'),dugme=yf.querySelector('button');
const iste=(s,o={})=>fetch(url+'/rest/v1/yorumlar?select=id,ad,metin,tarih'+s,{...o,headers:{apikey:anahtar,'Content-Type':'application/json',Prefer:'return=representation'}})
.then(async r=>{const j=await r.json().catch(()=>null);if(!r.ok)throw j||{};return j});
const yap=y=>{const li=document.createElement('li'),b=document.createElement('b'),t=document.createElement('time'),p=document.createElement('p');
b.textContent=y.ad;t.dateTime=y.tarih;t.textContent=new Date(y.tarih).toLocaleString('tr-TR',{timeZone:'Europe/Istanbul',day:'numeric',month:'long',year:'numeric',hour:'2-digit',minute:'2-digit'});p.textContent=y.metin;li.append(b,t,p);return li};
const say=()=>{durum.textContent=ul.children.length?ul.children.length+' yorum':'Henüz yorum yok. İlk yorumu sen yaz.'};
iste('&ilan=eq.'+ilan+'&order=tarih.desc&limit=200').then(l=>{ul.append(...l.map(yap));say()}).catch(()=>{durum.textContent='Yorumlar şu an yüklenemedi.'});
yf.addEventListener('submit',async x=>{x.preventDefault();const d=new FormData(yf);if(d.get('site'))return;
const bitir=(m,kotu)=>{mesaj.textContent=m;mesaj.classList.toggle('kotu',!!kotu)};if(!d.get('metin').trim())return bitir('Önce yorumunu yaz.',1);
dugme.disabled=true;bitir('Gönderiliyor…');
try{const [y]=await iste('',{method:'POST',body:JSON.stringify({ilan,ad:d.get('ad'),metin:d.get('metin')})});ul.prepend(yap(y));say();yf.elements.metin.value='';bitir('Yorumun yayınlandı.')}
catch(h){bitir(h&&h.code==='P0001'?h.message:'Yorum gönderilemedi. Biraz sonra yeniden dene.',1)}
dugme.disabled=false})}
const sy=document.querySelector('.sayac');if(sy){const {url,anahtar}=sy.dataset,gun=new Date().toLocaleDateString('sv',{timeZone:'Europe/Istanbul'});let yeni=false;try{yeni=localStorage.getItem('ziyaret')!==gun}catch(_){}
fetch(url+'/rest/v1/rpc/ziyaret',{method:'POST',headers:{apikey:anahtar,'Content-Type':'application/json'},body:JSON.stringify({yeni})}).then(r=>r.ok?r.json():Promise.reject()).then(n=>{
if(yeni)try{localStorage.setItem('ziyaret',gun)}catch(_){}
sy.textContent=Number(n).toLocaleString('tr-TR')+' ziyaret';sy.hidden=false}).catch(()=>{})}
"""


def sira_tr(s):
    alfabe = "abcçdefgğhıijklmnoöprsştuüvyz"
    return [alfabe.find(h) for h in s.replace("I", "ı").replace("İ", "i").lower()]


def tr(iso, yil=False):
    d = date.fromisoformat(iso)
    return f"{d.day} {baslik_yap(AYLAR[d.month - 1])}" + (f" {d.year}" if yil else "")


def aralik(k, yil=False):
    return tr(k["bitis"], yil) if k["baslangic"] == k["bitis"] else f"{tr(k['baslangic'], yil)} – {tr(k['bitis'], yil)}"


def _bolunur(tarih):
    """Tarih aralığı dar sütunda yalnızca tireden sonra alt satıra geçer."""
    return " ".join(f"<span>{x}</span>" for x in tarih.replace(" – ", " –|").split("|"))


def _sayfa(baslik, govde, veri, etkin="", kok=""):
    menu = "".join(f'<a href="{kok}{u}"{" aria-current=page" if u == etkin else ""}>{a}</a>'
                   for u, a in (("index.html", "İlanlar"), ("sinavlar.html", "Sınavlar"), ("arsiv.html", "Arşiv")))
    ariza = "".join(f'<p class="uyari">{a} son denemede güncellenemedi. Aşağıdakiler son başarılı taramadan.</p>'
                    for n, a in (("ilanlar", "İlan listesi"), ("sinavlar", "Sınav takvimi"))
                    if veri["kaynaklar"].get(n, {}).get("durum") == "hata")
    g = veri.get("guncelleme", "")
    son = f"Son kontrol: {tr(g[:10], True)} {g[11:]}. " if g else ""
    sayac = f'<p class="sayac" data-url="{e(YORUM_URL)}" data-anahtar="{e(YORUM_ANAHTAR)}" hidden></p>' if YORUM_URL else ""
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)} | {AD}</title><style>{CSS}</style></head><body><header><div class="ic"><a class="logo" href="{kok}index.html">{AD}</a><nav aria-label="Ana menü">{menu}</nav></div></header>
<main class="ic">{ariza}{govde}</main><footer><div class="ic">{son}{NOT}{sayac}</div></footer><script>{JS}</script></body></html>"""


def _kat(tur):
    return KATEGORI.get(tur, ("duyuru", tur, "") if tur == "Düzeltme ve iptal" else KATEGORI["Diğer"])


def _satir(k, rozet=False):
    o = k.get("ozet") or {}
    ara = " ".join((k["kurum"], k["baslik"], k["il"])).replace("I", "ı").replace("İ", "i").lower()
    sinif, ad, _ = _kat(k["tur"])
    ek = f'<span class="rozet">{e(ad)}</span><br>' if rozet else ""
    return (f'<li class="k-{sinif}" data-bas="{k["baslangic"]}" data-bit="{k["bitis"]}" data-tur="{e(k["tur"] if k["tur"] in KATEGORI else "Diğer")}" data-il="{e(k["il"])}" '
            f'data-belediye="{int(k["belediye"])}" data-ogr="{e("|".join(o.get("ogrenim", [])))}" data-ara="{e(ara)}">'
            f'<a href="ilan/{k["id"]}.html"><span class="kalan"></span><span>{ek}<span class="kurum">{e(k["kurum"])}</span>'
            f'<br><span class="is">{e(k["baslik"])}</span></span><span class="tarih">{aralik(k)}</span></a></li>')


def _baglanti(adres, ad, sinif=""):
    alan = (urlsplit(adres).hostname or "").removeprefix("www.")
    return f'<a class="{sinif}" href="{e(adres)}" target="_blank" rel="noopener"><span><b>{ad}</b><small>{e(alan)}</small></span></a>'


def _yorumlar(k):
    if not YORUM_URL:
        return ""
    return (f'<section class="yorumlar" data-ilan="{e(k["id"])}" data-url="{e(YORUM_URL)}" data-anahtar="{e(YORUM_ANAHTAR)}">'
            '<h2>Yorumlar</h2><p class="alt durum" aria-live="polite">Yorumlar yükleniyor…</p><ul></ul>'
            '<form><label>İsim (isteğe bağlı)<input name="ad" maxlength="40" autocomplete="off" placeholder="Misafir"></label>'
            '<label>Yorumun<textarea name="metin" maxlength="1000" required></textarea></label>'
            '<label class="tuzak" aria-hidden="true">Boş bırak<input name="site" tabindex="-1" autocomplete="off"></label>'
            '<p class="alt">Üyelik gerekmez. Yorumun herkese görünür; telefon ve kimlik numaranı yazma.</p>'
            '<button class="dugme">Yorumu gönder</button><p class="mesaj" role="status"></p></form></section>')


def _detay(k, veri, gun):
    o = k.get("ozet") or {}
    bak = "İlanda kontrol et"
    kpss = {"var": "İlanda KPSS geçiyor", "geçmiyor": "İlanda KPSS geçmiyor"}.get(o.get("kpss"), bak)
    if o.get("puan_turleri"):
        kpss += f" ({', '.join(o['puan_turleri'])})"
    alan = [("Başvuru tarihleri", aralik(k, True)), ("Kişi sayısı", str(k["sayi"]) if k["sayi"] else bak), ("Tür", k["tur"]),
            ("İl", k["il"] or bak), ("KPSS", kpss), ("İlanda geçen öğrenim düzeyleri", ", ".join(o.get("ogrenim", [])) or bak),
            ("Üst yaş sınırı", f"{o['azami_yas']} yaş" if o.get("azami_yas") else bak), ("Yayın tarihi", tr(k["yayin"], True))]
    dl = "".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in alan)
    link = linkler.sec(o.get("basvuru_linkleri", []), veri.get("linkler", {}), gun)
    dugme = ""
    if link:
        ad = "Başvuru sayfasına git" if "isealim" in link or "iskur.gov.tr" in link else "Kurumun ilanda verdiği siteye git"
        dugme = _baglanti(link, ad, "asil")
    ek = ""
    if "kariyerkapisi" in link and linkler.acik(veri.get("linkler", {}), linkler.EDEVLET, gun):
        dugme += _baglanti(linkler.EDEVLET, "Açılmazsa e-Devlet’ten gir")
        ek = "Kariyer Kapısı bazı internet sağlayıcılarında açılmıyor. e-Devlet’te listeden kurumun adını seçebilirsin. "
    kalkti = '<p class="uyari">Bu ilan resmî listeden kaldırılmış. İptal edilmiş olabilir, kurumdan doğrula.</p>' if k.get("kalkti") else ""
    sinif, ad, _ = _kat(k["tur"])
    govde = (f'<h1>{e(k["kurum"])}</h1><p class="k-{sinif}"><span class="rozet">{e(ad)}</span></p><p class="alt is">{e(k["baslik"])}</p>{kalkti}'
             f'<div data-bas="{k["baslangic"]}" data-bit="{k["bitis"]}"><p class="kalan"></p></div><dl>{dl}</dl><h2>Başvuru ve resmî ilan</h2><div class="baglanti">{dugme}'
             f'{_baglanti(KAMUILAN, "Resmî ilanı Kamu İlan’da bul", "" if link else "asil")}</div>'
             f'<p class="alt">{ek}Kamu İlan tek tek ilanlara kalıcı link vermiyor. Açılan sayfada kurum adıyla arayabilirsin.</p>{_yorumlar(k)}')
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
    sutun = (("Başvuru", ("Ön başvuru", "Başvuru")), ("Geç başvuru", ("Geç başvuru",)),
             ("Sınav günü", ("Sınav",)), ("Sonuç", ("Sonuç", "Sonuç açıklama")))
    for kod, g in sorted(grup.items(), key=lambda x: (sira(x[1]), x[0])):
        h = ""
        for etiket, adlar in sutun:
            t = "<br>".join(_bolunur(aralik(a, True)) for ad, a in g["a"].items() if ad in adlar)
            h += f'<td data-ad="{etiket}"><span>{t}</span></td>' if t else '<td class="bos">–</td>'
        ad = f'<a href="{e(g["s"]["link"])}" rel="noopener">{e(kod)}</a>' if linkler.acik(veri.get("linkler", {}), g["s"]["link"], gun) else e(kod)
        satir += f'<tr><th scope="row">{ad}<br><span class="alt">{e(g["s"]["ad"])}</span></th>{h}</tr>'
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
    form = ('<form id="suz"><label>Ara<input name="ara" type="search" placeholder="Kurum veya meslek"></label>'
            + _secim("durum", "Durum", [("acik", "Başvurusu açık"), ("yakinda", "Yakında açılacak")])
            + _secim("il", "İl", ikili(sorted({k["il"] for k in guncel if k["il"]}, key=sira_tr)))
            + _secim("ogr", "Öğrenim", ikili(("İlköğretim", "Lise", "Ön lisans", "Lisans", "Lisansüstü"))) + "</form>")
    grup = {t: [k for k in guncel if (k["tur"] if k["tur"] in KATEGORI else "Diğer") == t] for t in KATEGORI}
    kutu = [("", "hepsi", "Tüm ilanlar", len(guncel))] + [(t, KATEGORI[t][0], KATEGORI[t][1], len(g)) for t, g in grup.items() if g]
    kutu.insert(-1 if grup["Diğer"] else len(kutu), ("belediye", "belediye", "Belediyeler", sum(k["belediye"] for k in guncel)))
    kutular = "".join(f'<button type="button" class="k-{s}" value="{e(d)}" aria-pressed="false">{e(ad)}<b>{n}</b></button>'
                      for d, s, ad, n in kutu)
    bolum = "".join(f'<section class="bolum k-{KATEGORI[t][0]}" data-tur="{e(t)}"><h2>{e(KATEGORI[t][1])}<span>{len(g)} ilan</span></h2>'
                    f'<p class="aciklama">{e(KATEGORI[t][2])}</p><ul class="liste">{"".join(map(_satir, g))}</ul>'
                    f'<button type="button" class="tumu" hidden></button></section>' for t, g in grup.items() if g)
    ana = (f'<h1>Kamu alımları</h1><p class="alt" id="sayi" aria-live="polite">{len(guncel)} ilan</p>'
           f'<div class="kutular" role="group" aria-label="Kategoriler">{kutular}</div>{form}{bolum}')
    if duyuru:
        ana += ('<section class="bolum k-duyuru"><h2>Düzeltme, iptal ve süre uzatma duyuruları</h2><p class="aciklama">Önceki ilanlarda yapılan değişiklikler. '
                f'Bunlar yeni alım değildir.</p><ul class="liste duyuru">{"".join(map(_satir, duyuru))}</ul></section>')
    ars = '<h1>Arşiv</h1><p class="alt">Süresi dolan veya resmî listeden kaldırılan ilanlar.</p>'
    ars += f'<ul class="liste arsiv">{"".join(_satir(k, True) for k in eski)}</ul>' if eski else "<p>Henüz arşivlenen ilan yok.</p>"
    (klasor / "gizlilik.html").write_text((Path(__file__).parent / "gizlilik.html").read_text())
    (klasor / "index.html").write_text(_sayfa("Kamu alımları", ana, veri, "index.html"))
    (klasor / "arsiv.html").write_text(_sayfa("Arşiv", ars, veri, "arsiv.html"))
    (klasor / "sinavlar.html").write_text(_sayfa("ÖSYM sınav takvimi", _sinavlar(veri, gun), veri, "sinavlar.html"))
    for k in hepsi:
        (klasor / "ilan" / f'{k["id"]}.html').write_text(_detay(k, veri, gun))
