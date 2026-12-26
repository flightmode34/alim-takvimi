#!/usr/bin/env python3
"""Kaynakları bir kez tarar, veriyi günceller ve siteyi üretir. Kullanım: python3 calistir.py [--yalniz-site]"""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from takip import depo, kaynaklar, linkler, ozet, site

KOK = Path(__file__).resolve().parent
VERI = KOK / "veri" / "veri.json"
METIN = KOK / "veri" / "metin"
OLAY = KOK / "veri" / "olaylar.jsonl"


def main():
    simdi = datetime.now(timezone(timedelta(hours=3)))
    bugun, damga = simdi.date(), simdi.strftime("%Y-%m-%dT%H:%M")
    veri = {"ilanlar": {}, "sinavlar": {}, "kaynaklar": {}, "guncelleme": ""}
    if VERI.exists():
        veri = json.loads(VERI.read_text())
    hata, olaylar = False, []
    if "--yalniz-site" not in sys.argv:
        o = kaynaklar.Oturum()
        isler = [
            ("ilanlar", kaynaklar.KAMUILAN, lambda h: kaynaklar.kamuilan_ayristir(h, bugun)),
            ("sinavlar", kaynaklar.OSYM_TAKVIM, kaynaklar.osym_ayristir),
        ]
        indir = {}
        for ad, adres, ayristir in isler:
            durum = veri["kaynaklar"].setdefault(ad, {})
            try:
                yeni = ayristir(o.al(adres).decode("utf-8", "replace"))
                if not depo.guvenli_mi(veri[ad], len(yeni), bugun):
                    raise ValueError(f"beklenenden az kayıt geldi ({len(yeni)}), eski veri korundu")
                for y in yeni:
                    if "_indir" in y:
                        indir[y["id"]] = y.pop("_indir")
                veri[ad], ol = depo.birlestir(veri[ad], yeni, bugun)
                olaylar += [dict(x, kaynak=ad) for x in ol]
                durum.update(durum="tamam", son_basari=damga, sayi=len(yeni))
            except Exception as e:
                hata = True
                durum.update(durum="hata", mesaj=str(e))
                print(f"UYARI {ad}: {e}", file=sys.stderr)
        for i, adres in indir.items():
            k = veri["ilanlar"][i]
            if k.get("okundu") or k["bitis"] < bugun.isoformat():
                continue
            try:
                metin = ozet.pdf_metni(o.al(adres, kaynaklar.KAMUILAN))
                METIN.mkdir(parents=True, exist_ok=True)
                (METIN / f"{i}.txt").write_text(metin)
                k["okundu"] = True
            except Exception as e:
                print(f"UYARI özet {k['kurum']}: {e}", file=sys.stderr)
            time.sleep(0.7)
        for i, k in veri["ilanlar"].items():
            yol = METIN / f"{i}.txt"
            if k.get("okundu") and yol.exists():
                metin = yol.read_text()
                k["ozet"] = ozet.ozetle(metin)
                if k["belediye"] and not k["il"]:
                    k["il"] = ozet.il_bul(metin)
        # Yayımlanacak her link önce açılıp denenir
        adresler = {linkler.EDEVLET} | {s["link"] for s in veri["sinavlar"].values() if s["bitis"] >= bugun.isoformat()}
        for k in veri["ilanlar"].values():
            if k["bitis"] >= bugun.isoformat():
                for a in (k.get("ozet") or {}).get("basvuru_linkleri", []):
                    adresler.update([a, *linkler.yedekler(a)])
        veri["linkler"] = linkler.denetle(adresler, veri.get("linkler", {}), bugun)
        for a, d in veri["linkler"].items():
            if d["durum"] != "tamam":
                print(f"UYARI link {d['durum']}: {a}", file=sys.stderr)
        veri["guncelleme"] = damga
        VERI.parent.mkdir(exist_ok=True)
        gecici = VERI.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1))
        os.replace(gecici, VERI)
        with OLAY.open("a") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in olaylar)
    site.uret(veri, KOK / "site", bugun)
    say = {}
    for x in olaylar:
        a = f"{x['kaynak']}/{x['olay']}"
        say[a] = say.get(a, 0) + 1
    print("Olaylar:", say or "değişiklik yok")
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
