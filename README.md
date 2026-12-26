# Alım Takvimi

Kamu personeli alım ilanlarını ve ÖSYM sınav takvimini izleyip statik site üretir.
Resmî kurum sitesi değildir. Bilgiler otomatik özetlenir, ilanın aslı esastır.

- Çalıştırma: `python3 calistir.py`
- Test: `python3 -m unittest testler.test_takip`

Tarama yerelde `./tara.sh` ile yapılır; gönderilen veriyle site GitHub Pages üzerinde yenilenir.

## Yorumlar
Kayıt, küfür filtresi, hız sınırı ve yetkiler `yorum/kurulum.sql` içindedir (Supabase). Site yalnızca `takip/site.py`
içindeki `YORUM_URL` ve herkese açık `YORUM_ANAHTAR` değerlerini kullanır; adres boşsa yorum bölümü görünmez.
- Yorum silme: Supabase paneli, Table Editor, `yorumlar`, satırı seç, Delete.
- Filtreye kelime ekleme: `insert into gizli.kufur (kok, tur) values ('kelime', 'bas');`
- Filtre testi: `yorum/test.mjs` (içinde nasıl çalıştırılacağı yazar).
