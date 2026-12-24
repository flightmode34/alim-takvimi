"""Eski ve yeni listeyi karşılaştırır, olayları üretir."""


def _acik(k, bugun):
    return not k.get("kalkti") and k["bitis"] >= bugun.isoformat()


def guvenli_mi(eski, yeni_sayi, bugun):
    """Kaynak yarım geldiyse ilanları yanlışlıkla kalkmış saymamak için."""
    return yeni_sayi > 0 and yeni_sayi >= sum(_acik(k, bugun) for k in eski.values()) / 2


def birlestir(eski, yeni, bugun):
    gun, kayitlar, olaylar = bugun.isoformat(), {i: dict(k) for i, k in eski.items()}, []

    def olay(ad, k, **ek):
        olaylar.append(dict(olay=ad, id=k["id"], gun=gun, **ek))

    gelen = set()
    for y in yeni:
        gelen.add(y["id"])
        e = kayitlar.get(y["id"])
        if e is None:
            kayitlar[y["id"]] = dict(y, ilk_gorulme=gun)
            olay("yeni", y)
            continue
        degisti = (e["baslangic"], e["bitis"]) != (y["baslangic"], y["bitis"])
        if degisti:
            olay("tarih_degisti", y, eski=[e["baslangic"], e["bitis"]], yeni=[y["baslangic"], y["bitis"]])
            e.pop("ozet", None)
            e.pop("okundu", None)
        e.pop("kalkti", None)
        e.update({a: d for a, d in y.items() if not (a == "il" and not d)})
    for i, k in kayitlar.items():
        if i not in gelen and _acik(k, bugun):
            k["kalkti"] = True
            olay("listeden_kalkti", k)
    return kayitlar, olaylar
