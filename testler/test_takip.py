import tempfile
import unittest
from datetime import date
from pathlib import Path

from takip import depo, kaynaklar, linkler, ozet, site

GUN = date(2026, 12, 24)


def ilan(kurum, baslik, tarih, logo="50.png"):
    return (f"<a href='ilanDetay.aspx?kod=x%2b{abs(hash(kurum))}' class='xx ' target='_blank'><div>"
            f"<img class='limg2' src='./logolar/{logo}'/><p class='alt_p1'>{kurum}</p>"
            f"<p class='alt_p2'> {baslik}<em style='color: #ff3d00' > ( {tarih}) </em> </p></div></a>")


def sayfa(gun, ay, *ilanlar):
    return f"<li><time class='cbp_tmtime'><h4>{gun}</h4><h3> {ay}</h3></time><div>{''.join(ilanlar)}</div></li>"


class Kaynak(unittest.TestCase):
    def test_yil_gecisi(self):
        h = sayfa(16, "Aralık", ilan("KADIKÖY (İSTANBUL) BELEDİYE BAŞKANLIĞI", "31 ZABITA MEMURU ALACAK", "15 Mart - 19 Mart"),
                  ilan("BALIKESİR ÜNİVERSİTESİ", "2 SÖZLEŞMELİ PERSONEL ALACAK", "23 Aralık - 6 Ocak"))
        a, b = kaynaklar.kamuilan_ayristir(h, GUN)
        self.assertEqual((a["yayin"], a["baslangic"], a["bitis"]), ("2026-12-16", "2027-03-15", "2027-03-19"))
        self.assertEqual((b["baslangic"], b["bitis"]), ("2026-12-23", "2027-01-06"))
        self.assertEqual((a["il"], a["belediye"], a["sayi"], a["tur"]), ("İstanbul", True, 31, "Memur"))
        self.assertEqual((b["il"], b["tur"]), ("Balıkesir", "Sözleşmeli"))

    def test_ocakta_okunan_aralik_ilani(self):
        r, = kaynaklar.kamuilan_ayristir(sayfa(30, "Aralık", ilan("X", "1 MEMUR ALACAK", "2 Ocak - 5 Ocak")), date(2027, 1, 2))
        self.assertEqual((r["yayin"], r["bitis"]), ("2026-12-30", "2027-01-05"))

    def test_karisik_harf(self):
        r, = kaynaklar.kamuilan_ayristir(sayfa(22, "Aralık", ilan("SAĞLIK BAKANLIĞI", "8939 SüREKLİ İşÇİ ALACAK", "22 Aralık - 28 Aralık")), GUN)
        self.assertEqual((r["tur"], r["kurum"], r["sayi"]), ("İşçi", "Sağlık Bakanlığı", 8939))

    def test_duyuru(self):
        h = sayfa(22, "Aralık", *(ilan("X" + b, b, "22 Aralık - 28 Aralık") for b in ("İPTAL İLANI", "KAFKAS ÜNİVERSİTESİ DÜZELTME İLANI", "SÜRE UZATIM İLANI")))
        self.assertEqual({r["tur"] for r in kaynaklar.kamuilan_ayristir(h, GUN)}, {"Düzeltme ve iptal"})

    def test_tarih_kisi_sayisi_degildir(self):
        h = sayfa(22, "Aralık", *(ilan("X" + b, b, "22 Aralık - 28 Aralık") for b in ("02.12.2026 TARİHLİ İLANIN İPTALİ", "8.939 İŞÇİ ALACAK")))
        self.assertEqual([r["sayi"] for r in kaynaklar.kamuilan_ayristir(h, GUN)], [None, 8939])

    def test_osym(self):
        h = '''<div class="takvimSinavKolon basvurutarihi" data-sinavad="Kaymakaml&#x131;k" data-yil="2027">
        <h6><a href="/SinavGrubu/Index/46">Kaymakaml&#x131;k</a></h6><p>Kaymakam Adayl&#x131;&#x11F;&#x131;</p>
        <p>2027-Kaymakaml&#x131;k</p><p>&#xD6;n Ba&#x15F;vuru Tarihi:</p>
        <p class="ltr">01.12.2026 10:30<br>07.12.2026 23:59</p></div>'''
        r, = kaynaklar.osym_ayristir(h)
        self.assertEqual((r["kod"], r["asama"], r["baslangic"], r["bitis"]),
                         ("2027-Kaymakamlık", "Ön başvuru", "2026-12-01", "2026-12-07"))
        self.assertEqual(r["link"], "https://www.osym.gov.tr/SinavGrubu/Index/46")


class Ozet(unittest.TestCase):
    def test_alanlar(self):
        r = ozet.ozetle("KPSS P3 en az 70 puan. 35 (otuz beş) yaşını doldurmamış olmak. Dört yıllık lisans mezunu.\n"
                        "Duyuru www.csb.gov.tr. Başvurular (https://kariyerkapisi.gov.tr/isealim) üzerinden yapılır.")
        self.assertEqual((r["kpss"], r["puan_turleri"], r["azami_yas"]), ("var", ["P3"], 35))
        self.assertEqual(r["ogrenim"], ["Lisans"])
        self.assertEqual(r["basvuru_linkleri"][0], "https://kariyerkapisi.gov.tr/isealim")

    def test_iskur_basvurusu_duyuru_sitesine_yeglenir(self):
        r = ozet.ozetle("(İŞKUR) esube.iskur.gov.tr adresi üzerinden elektronik giriş yaparak başvurularını yapabilir. "
                        "Duyurular https://yhgm.saglik.gov.tr adresinde ilan edilir. Soru: ik@yhgm.saglik.gov.tr")
        self.assertEqual(r["basvuru_linkleri"][0], "https://esube.iskur.gov.tr")

    def test_kpss_aranmaz(self):
        self.assertEqual(ozet.ozetle("Adaylarda KPSS şartı aranmaz.")["kpss"], "belirsiz")

    def test_bos_ve_yabanci(self):
        self.assertIsNone(ozet.ozetle("  "))
        self.assertEqual(ozet.ozetle("Başvuru https://kotu.example.com/gov.tr adresinden")["basvuru_linkleri"], [])

    def test_okunamayan_tabloda_kpss_yok_denmez(self):
        self.assertEqual(ozet.ozetle("Sözleşmeli personel alınacaktır.")["kpss"], "belirsiz")
        self.assertEqual(ozet.ozetle("Doktora mezunu öğretim üyesi alınacaktır.")["kpss"], "geçmiyor")

    def test_il_metinden(self):
        self.assertEqual(ozet.il_bul("Bolu İli Mudurnu Belediye Başkanlığı bünyesinde"), "Bolu")
        self.assertEqual(ozet.il_bul("Mudurnu Belediye Başkanlığı"), "")

    def test_alt_yas_azami_degil(self):
        self.assertIsNone(ozet.ozetle("18 yaşını tamamlamış olmak")["azami_yas"])

    def test_onlisans_lisans_sayilmaz(self):
        self.assertEqual(ozet.ozetle("Ön lisans mezunu veya yüksek lisans")["ogrenim"], ["Ön lisans", "Lisansüstü"])


    def test_kapanan_kariyer_kapisi_ve_mevzuat(self):
        r = ozet.ozetle("Başvuru https://isealimkariyerkapisi.cbiko.gov.tr üzerinden yapılır.")
        self.assertEqual(r["basvuru_linkleri"], ["https://kariyerkapisi.gov.tr/isealim"])
        r = ozet.ozetle("Başvuru yönergesi https://www.x.edu.tr/mevzuat adresindedir. Form https://personel.x.edu.tr/formlar adresindedir.")
        self.assertEqual(r["basvuru_linkleri"][0], "https://personel.x.edu.tr/formlar")


class Linkler(unittest.TestCase):
    def test_degerlendirme(self):
        d = linkler.degerlendir
        self.assertEqual([d(200, 0, "<title>Belediye</title>"), d(200, 0, "<title>Sayfa Bulunamadı</title>"), d(404, 0, ""),
                          d(0, 6, ""), d(503, 0, ""), d(0, 28, ""), d(302, 47, "")],
                         ["tamam", "kirik", "kirik", "kirik", "gecici", "gecici", "gecici"])

    def test_denenmemis_ve_kirik_link_yayimlanmaz(self):
        a, b, c = "https://a.gov.tr/x", "https://b.gov.tr", "https://c.gov.tr"
        eski = {b: {"durum": "tamam", "son": "2026-12-22"}, c: {"durum": "tamam", "son": "2026-12-20"}, a: {"durum": "tamam", "son": "2026-12-23"}}
        l = linkler.denetle([a, b, c, "https://a.gov.tr"], eski, GUN,
                            lambda u: {a: "kirik", b: "gecici", c: "gecici"}.get(u, "tamam"))
        self.assertEqual([linkler.acik(l, x, "2026-12-24") for x in (a, b, c, "https://yeni.gov.tr")], [False, True, False, False])
        self.assertEqual(linkler.sec([a], l, "2026-12-24"), "https://a.gov.tr")
        self.assertEqual(linkler.sec([c], l, "2026-12-24"), "")


def kayit(i="a", bit="2027-01-05", **k):
    k.setdefault("il", "")
    return dict(id=i, kurum="K", baslik="1 memur alacak", baslangic="2027-01-01", bitis=bit, yayin="2026-12-20", **k)


class Depo(unittest.TestCase):
    def test_yeni_degisen_kalkan(self):
        v, o = depo.birlestir({}, [kayit(), kayit("b")], GUN)
        self.assertEqual([x["olay"] for x in o], ["yeni", "yeni"])
        v["a"].update(ozet={"kpss": "var"}, okundu=True, il="Bolu", il_metinden=True)
        v, o = depo.birlestir(v, [kayit(bit="2027-01-09")], GUN)
        self.assertEqual([(x["olay"], x["id"]) for x in o], [("tarih_degisti", "a"), ("listeden_kalkti", "b")])
        self.assertNotIn("ozet", v["a"])
        self.assertNotIn("okundu", v["a"])
        self.assertTrue(v["b"]["kalkti"])
        self.assertEqual(v["a"]["il"], "Bolu")
        v, o = depo.birlestir(v, [kayit(bit="2027-01-09")], GUN)
        self.assertEqual(o, [])

    def test_suresi_dolan_kalkti_sayilmaz(self):
        v, _ = depo.birlestir({}, [kayit(bit="2026-12-23")], GUN)
        v, o = depo.birlestir(v, [], GUN)
        self.assertEqual(o, [])

    def test_eksik_kaynak(self):
        eski, _ = depo.birlestir({}, [kayit(str(i)) for i in range(10)], GUN)
        self.assertFalse(depo.guvenli_mi(eski, 0, GUN))
        self.assertFalse(depo.guvenli_mi(eski, 4, GUN))
        self.assertTrue(depo.guvenli_mi(eski, 9, GUN))
        self.assertFalse(depo.guvenli_mi({}, 0, GUN))


class Site(unittest.TestCase):
    def test_kacis_ve_sayfalar(self):
        k = kayit(tur="Memur", belediye=False, sayi=1, ozet=None)
        k["kurum"] = "<script>alert(1)</script>"
        eski = dict(kayit("eski", bit="2026-12-01"), tur="Memur", belediye=False, sayi=1)
        veri = {"ilanlar": {"a": k, "eski": eski}, "sinavlar": {}, "kaynaklar": {}, "guncelleme": "2026-12-24T10:00"}
        with tempfile.TemporaryDirectory() as d:
            site.uret(veri, Path(d), GUN)
            h = (Path(d) / "index.html").read_text()
            self.assertNotIn("<script>alert", h)
            self.assertIn("ilan/a.html", h)
            self.assertNotIn("ilan/eski.html", h)
            self.assertIn("ilan/eski.html", (Path(d) / "arsiv.html").read_text())
            self.assertIn("resmî kurum değil", h)
            self.assertIn('<section class="bolum k-memur" data-tur="Memur">', h)
            veri["ilanlar"]["a"]["tur"] = "Bilinmeyen"
            site.uret(veri, Path(d), GUN)
            self.assertIn('data-tur="Diğer"><h2>Diğer', (Path(d) / "index.html").read_text())
            veri["ilanlar"]["a"]["tur"] = "Düzeltme ve iptal"
            site.uret(veri, Path(d), GUN)
            h = (Path(d) / "index.html").read_text()
            self.assertGreater(h.index("ilan/a.html"), h.index("Düzeltme, iptal"))
            self.assertEqual(sorted(["Şırnak", "İzmir", "Iğdır", "Çorum", "Zonguldak", "Ankara"], key=site.sira_tr),
                             ["Ankara", "Çorum", "Iğdır", "İzmir", "Şırnak", "Zonguldak"])
            self.assertIn("İlanda kontrol et", (Path(d) / "ilan" / "a.html").read_text())


    def test_baglanti_ve_yorum(self):
        k = kayit("42188d98c065", tur="Memur", belediye=False, sayi=1, ozet={"basvuru_linkleri": ["https://kariyerkapisi.gov.tr/isealim"]})
        veri = {"kaynaklar": {}, "linkler": {"https://kariyerkapisi.gov.tr/isealim": {"durum": "tamam", "son": "2026-12-24"}}}
        eski = site.YORUM_URL
        try:
            site.YORUM_URL = ""
            h = site._detay(k, veri, "2026-12-24")
            self.assertIn("<b>Başvuru sayfasına git</b><small>kariyerkapisi.gov.tr</small>", h)
            self.assertNotIn('<section class="yorumlar"', h)
            self.assertNotIn('<p class="sayac"', h)
            site.YORUM_URL = "https://ornek.supabase.co"
            self.assertIn('data-ilan="42188d98c065"', site._detay(k, veri, "2026-12-24"))
            self.assertIn('<p class="sayac" data-url="https://ornek.supabase.co"', site._detay(k, veri, "2026-12-24"))
        finally:
            site.YORUM_URL = eski

    def test_sinav_tarihi_dar_sutunda_bolunur(self):
        # Blogger'ın word-break kuralı ve bölünmeyen tarihler sınav adını tek harfe sıkıştırıyordu
        self.assertEqual(site._bolunur("1 Ocak 2027 – 7 Ocak 2027"), "<span>1 Ocak 2027 –</span> <span>7 Ocak 2027</span>")
        self.assertIn("word-break:normal", site.CSS)


if __name__ == "__main__":
    unittest.main()
