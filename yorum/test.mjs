// Çalıştırma: npm i @electric-sql/pglite (geçici bir klasörde), sonra PGLITE=<klasör>/node_modules/@electric-sql/pglite/dist/index.js node yorum/test.mjs
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const {PGlite} = await import(process.env.PGLITE);
const db = new PGlite();
await db.exec('create role anon; create role authenticated;');
await db.exec(readFileSync(new URL('kurulum.sql', import.meta.url), 'utf8'));
const sansur = async m => (await db.query('select gizli.sansur($1) s', [m])).rows[0].s;

const kufurlu = `siktir git|SİKTİR|SIKTIR|s.i.k.t.i.r|s i k t i r|s1kt1r|siiiktir|sik tir|s*ktir|sıktir|amk|AMK|a.m.k|a m k|ammmk|@mk|4mk|aq|a.q|AQ
amına koyayım|AMINA KOYAYIM|amina koyim|aminakoyim|amınakoduğumun|orospu çocuğu|OROSPU|0r0spu|o r o s p u|or.os.pu|orosppuu|oro spu|0rospu|orospunun|oç|o.ç
piç|PİÇ|p1ç|p.i.ç|piçler|göt|götü|g.ö.t|g0t|gotveren|götveren|yarrak|yarrağı|y4rr4k|yarak|pezevenk|p e z e v e n k|ibne|İBNE|1bne|i.b.n.e|kahpe|gavat|şerefsiz|serefsiz|$erefsiz
sikerim|sikeyim|s2m sikeyim|sikik|sikiyorlar|siktiğimin|sikmişler|sik|s.i.k|bok gibi|boktan|b0k|sıçtılar|sıçayım|puşt|yavşak|taşşak|taşak geçiyor|amcık|hassiktir|sktir|it oğlu it|fuck|оrospu`.split(/[|\n]/);
const masum = `Sık sorulan sorular|sık sık bakıyorum|SIK SIK|sik sorulan sorular|cok sik|sik sik bakiyorum|sıkıntı var|sikinti yok|sıkıyönetim|sıkıcı|canım sıkıldı|çok sıktı|sıktığı|baş sıkışık|eksik belge|EKSİK|eksiktir|klasiktir|klasik|müzik|fizik|şikayet|sikayet ettim|silsile
götürmek|götürü usul|belgeyi götürün|göstermek|gotik|bokser|boks antrenörü|sicil kaydı|adli sicil belgesi|siciline|sıçrama|sıçradı|piknik|pickup|topic|epic|spiker|yaraşır|uyarak|duyarak|yararlı|Amina Hanım|amaç|kamu|KAMU|hamam|yardımına koştu|programına kod yazmak|akşamcık|adamcık|tamam|ama
İbni Sina|İbn-i Sina|Taşköprü|tasarruf|başak|kavak|aksaray|Ağrı|fahiş fiyat|puan|post|şeref|şerefli|Kahta|kahve|80K maaş|0C|18 yaş|KPSS 70 puan, 4 yıllık|P3 90|M.K. 5 madde|a, b, c|A şıkkı|S. K. Ankara|avrupa|büt|boksit|Oğuz|öç|oca|10 ocak|ocak|ne yar, rakı|git oğlum|Siirt|sikke|siklet|psikoloji|psikolog alımı|psikiyatri|fiziksel|müzikte|lisans|ön lisans|mk ultra|Boksör|bokböceği|Götürü|üst|Osman Paşa|nasıl başvuracağım?|başvuru 3-5 gün|iki kez|sıkma|kasık|asik|aşık`.split(/[|\n]/);
let kotu = 0;
for (const k of kufurlu) { const s = await sansur(k); if (!/\*{1,}/.test(s) || s === k) { kotu++; console.log('KAÇTI :', k, '->', s) } }
for (const k of masum) { const s = await sansur(k); if (s !== k) { kotu++; console.log('YANLIŞ:', k, '->', s) } }
console.log(await sansur('Bu ne biçim ilan amk, orospu çocukları sizi. Sık sık bakıyorum ama eksik.'));
assert.equal(kotu, 0);

// Kurallar: ziyaretçi (anon) olarak
const ip = i => db.query("select set_config('request.headers', $1, false)", [JSON.stringify({'cf-connecting-ip': i, 'x-forwarded-for': Math.random() + ''})]);
await db.exec('set role anon');
const ILAN = '42188d98c065';
const ekle = async (metin, ad = '', ilan = ILAN) => (await db.query('insert into public.yorumlar (ilan, ad, metin) values ($1,$2,$3) returning id, ad, metin, tarih', [ilan, ad, metin])).rows[0];
const red = (p, r) => assert.rejects(p, h => { assert.equal(h.code, 'P0001'); assert.match(h.message, r); return true });
await ip('1');
assert.equal((await ekle('Merhaba')).ad, 'Misafir');
const y = await ekle('  siktir <script>alert(1)</script>  ', ' piç   Ali ');
assert.deepEqual([y.ad, y.metin], ['p** Ali', 's***** <script>alert(1)</script>']);
assert.equal((await ekle('Duyuru', 'ALIM TAKVİMİ')).ad, 'Misafir');
await red(ekle('dördüncü'), /çok yorum/);
await ip('2');
await red(ekle('Merhaba'), /zaten/);
await red(ekle('x'.repeat(1001)), /1000/);
await red(ekle('   '), /kısa/);
await red(ekle('deneme', 'x'.repeat(41)), /40/);
await red(ekle('deneme', '', '../x'), /İlan/);
await red(ekle('gel https://kotu.example/a'), /bağlantı/);
await red(ekle('t.me/grup'), /bağlantı/);
await red(ekle('kotu.com/isealim.gov.tr'), /bağlantı/);
await red(ekle('ara beni 0532 123 45 67'), /telefon/);
await red(ekle('tc 12345678901'), /kimlik/);
assert.match((await ekle('Bak: https://kariyerkapisi.gov.tr/isealim ve si\u200bktir')).metin, /gov\.tr\/isealim ve s\*+$/);
for (const s of ['delete from public.yorumlar', "update public.yorumlar set metin='x'", 'select * from gizli.hiz', "select gizli.sansur('x')", "insert into public.yorumlar (ilan,metin,tarih) values ('42188d98c065','eski','2000-01-01')"])
  await assert.rejects(db.query(s), h => { assert.equal(h.code, '42501', s); return true });
await db.exec('reset role');
const t0 = performance.now(); await sansur('Başvuru şartları nelerdir acaba, bilen var mı? '.repeat(21)); console.log('1000 harf:', Math.round(performance.now() - t0), 'ms');
console.log(`TAMAM: ${kufurlu.length} küfürlü, ${masum.length} masum örnek ve kurallar geçti`);
