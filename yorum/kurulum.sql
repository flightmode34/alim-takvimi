-- Alım Takvimi yorumları (Supabase / Postgres 17). Bir kez çalıştırılır.
-- Ziyaretçi yalnızca yorum okuyabilir ve ekleyebilir; silme ve değiştirme yetkisi yoktur.
-- Yorum silmek için: Supabase paneli > Table Editor > yorumlar > satırı seç > Delete.

create schema if not exists gizli;
revoke all on schema gizli from public;

create table public.yorumlar (
  id bigint generated always as identity primary key,
  ilan text not null,
  ad text not null default 'Misafir',
  metin text not null,
  tarih timestamptz not null default now()
);
create index yorumlar_ilan on public.yorumlar (ilan, tarih desc);

-- Hız sınırı için: IP adresi değil, tuzlanmış özeti tutulur ve bir gün sonra silinir.
create table gizli.hiz (ozet text not null, tarih timestamptz not null default now());
create index hiz_ozet on gizli.hiz (ozet, tarih);
create index hiz_tarih on gizli.hiz (tarih);
create table gizli.ayar (tuz text not null);
insert into gizli.ayar values (gen_random_uuid()::text || gen_random_uuid()::text);

-- Kökü desene çevirir. Harf kuralları:
--   i: noktalı (i, İ, 1, !)   I: noktalı ya da büyük I   ı: hepsi    o: o, 0   ö: ö, 0   O: hepsi
--   s: ş değil   ş: yalnız ş   S: hepsi    c, g, u: Türkçe karşılığıyla   ç: yalnız ç
create function gizli.harf(h text, coklu boolean) returns text language sql immutable set search_path = '' as $$
  select case h
    when 'a' then '[aAâÂàÀáÁäÄ4@*аА]' when 'e' then '[eEéÉêÊ3€*еЕ]'
    when 'i' then '[iİîÎíÍ1!|*]' when 'I' then '[iIİîÎíÍ1!|*]' when 'ı' then '[ıiIİîÎíÍ1!|*]'
    when 'o' then '[oO0*оО]' when 'ö' then '[öÖ0]' when 'O' then '[oOöÖ0*оО]' when 'u' then '[uUüÜûÛ*]'
    when 's' then '[sS5$]' when 'ş' then '[şŞ]' when 'S' then '[sS5$şŞ]'
    when 'c' then '[cCçÇсС]' when 'ç' then '[çÇ]' when 'g' then '[gGğĞ9]' when 't' then '[tT7]'
    when 'k' then '[kKкК]' when 'p' then '[pPрР]' when 'v' then '[vVwW]'
    when ' ' then '\s*'
    else '[' || h || upper(h) || ']' end
    || case when coklu and h <> ' ' then '+' else '' end
$$;

create function gizli.derle(kok text, tur text, haric text, once text) returns text[] language plpgsql immutable set search_path = '' as $$
declare
  w constant text := '[0-9A-Za-zçğıöşüâîûÇĞİÖŞÜÂÎÛ]';
  d constant text := '[^0-9A-Za-zçğıöşüâîûÇĞİÖŞÜÂÎÛ]';
  ara text := case when length(kok) = 2 then '[.]?' when tur = 'bosluklu' then d || '{0,3}'
              else '[^0-9A-Za-zçğıöşüâîûÇĞİÖŞÜÂÎÛ\s]{0,3}' end;
  h text; bitisik text := ''; ayrik text := ''; dis text := ''; bas text; sonuc text[];
begin
  foreach h in array regexp_split_to_array(kok, '') loop
    bitisik := bitisik || case when bitisik = '' or h = ' ' or right(bitisik, 3) = '\s*' then '' else ara end || gizli.harf(h, true);
    ayrik := ayrik || case when ayrik = '' then '' else d || '{1,3}' end || gizli.harf(h, false);
  end loop;
  if haric is not null then
    foreach h in array regexp_split_to_array(haric, '') loop
      dis := dis || case when h ~ '[|()?]' then h when h = ' ' then '\s+' else gizli.harf(h, false) end;
    end loop;
    dis := '(?!' || dis || ')';
  end if;
  bas := '(?<!' || w || ')' || coalesce('(?<!' || w || once || ')', '');
  if once is not null then bas := '(?<!(^|' || d || ')(' || once || ')\s+)(?<!' || w || ')'; end if;
  sonuc := array[case tur
    when 'icinde' then w || '*' || bitisik || w || '*'
    when 'tam' then bas || bitisik || dis || '(?!' || w || ')'
    else bas || bitisik || dis || w || '*' end];
  -- "s i k t i r" gibi tek tek ayrılmış harfler
  if length(kok) > 2 and position(' ' in kok) = 0 then
    sonuc := sonuc || ('(?<!' || w || ')' || ayrik || '(?!' || w || ')(' || d || '{1,3}' || w || '(?!' || w || '))*');
  end if;
  return sonuc;
end $$;

-- tur: icinde (kelimenin her yerinde), bas (kelime başında), bosluklu (bas, araya boşluk da girebilir), tam (yalnız kelimenin kendisi)
create table gizli.kufur (
  kok text not null, tur text not null check (tur in ('icinde', 'bas', 'bosluklu', 'tam')),
  haric text, -- kökten sonra bu gelirse masumdur
  once text,  -- kelimeden önce bunlardan biri varsa masumdur
  desen text[] generated always as (gizli.derle(kok, tur, haric, once)) stored,
  primary key (kok, tur)
);
insert into gizli.kufur (kok, tur, haric, once) values
  ('orospu', 'icinde', null, null), ('orospu', 'bosluklu', null, null), ('orosbu', 'icinde', null, null), ('orspu', 'icinde', null, null),
  ('pezeven', 'icinde', null, null), ('pezeven', 'bosluklu', null, null),
  ('yarrak', 'icinde', null, null), ('yarrag', 'icinde', null, null), ('yarak', 'bas', null, null), ('yarag', 'bas', null, null),
  ('kahpe', 'icinde', null, null), ('kahbe', 'icinde', null, null),
  ('gOtveren', 'icinde', null, null), ('gOtlek', 'bas', null, null), ('gOtune', 'tam', null, null), ('gOtunu', 'tam', null, null),
  ('göt', 'bas', 'ur', null),
  ('sIkeyım', 'icinde', null, null), ('sIkerım', 'icinde', null, null), ('sIkıcem', 'icinde', null, null), ('sIkecem', 'icinde', null, null),
  ('zıkeyım', 'bas', null, null), ('zıkerım', 'bas', null, null),
  ('sIktır', 'bosluklu', null, null), ('hassıktır', 'bas', null, null), ('hasıktır', 'bas', null, null),
  ('siktı', 'bas', null, null), ('sıkti', 'bas', null, null), ('sikmek', 'bas', null, null), ('sikme', 'bas', null, null), ('sikmiş', 'bas', null, null),
  ('siken', 'bas', null, null), ('siker', 'bas', null, null), ('sikey', 'bas', null, null), ('sikec', 'bas', null, null),
  ('sikik', 'bas', null, null), ('sikiyor', 'bas', null, null), ('sikiyim', 'bas', null, null), ('sikim', 'bas', null, null),
  ('sikini', 'tam', null, null), ('sikine', 'tam', null, null), ('sikiş', 'bas', null, null), ('sikler', 'bas', null, null),
  -- "sik sorulan", "çok sik" gibi Türkçe harfsiz yazılmış "sık" masumdur
  ('sik', 'tam', ' (sık|sOrul|gOr|rast|kullan|karSıl|tekrar|deg|bak|takıp|aral|yaS|ele|dOku)', 'sik|en|daha|cok|çok|ne|kadar'),
  ('sktır', 'bas', null, null), ('sktr', 'bas', null, null), ('sıktr', 'bas', null, null), ('skerım', 'bas', null, null), ('skeyım', 'bas', null, null),
  ('amk', 'bas', null, null), ('amq', 'bas', null, null), ('aq', 'tam', null, null),
  ('amcık', 'bas', null, null), ('amcıg', 'bas', null, null),
  ('amına kO', 'bas', null, null), ('amına sO', 'bas', null, null),
  ('piç', 'bas', null, null), ('piclik', 'bas', null, null), ('sıç', 'bas', '(ra|an|rı)', null),
  ('bok', 'bas', '(s|bOceg)', null), ('oç', 'tam', null, null),
  ('ıbne', 'bas', null, null), ('puşt', 'bas', null, null), ('puSt', 'tam', null, null), ('gavat', 'bas', null, null),
  ('kaltak', 'bas', null, null), ('kancık', 'bas', null, null), ('surtuk', 'bas', null, null), ('fahıSe', 'bas', null, null),
  ('yavSak', 'bas', null, null), ('dalyarak', 'bas', null, null), ('taSak', 'bas', null, null), ('taSSag', 'bas', null, null),
  ('Serefsız', 'bas', null, null), ('avradın', 'bas', null, null), ('fuck', 'icinde', null, null), ('bıtch', 'icinde', null, null);
-- Noktasız yazılmış "amına/amını" (Amina bir isim olduğu için yalnızca ı ile)
create table gizli.ek_desen (desen text not null);
insert into gizli.ek_desen values
  ('(?<![0-9A-Za-zçğıöşüÇĞİÖŞÜ])[aA][mM]+[ıI][nN][ıIaA](?![0-9A-Za-zçğıöşüÇĞİÖŞÜ])'),
  ('(?<![0-9A-Za-zçğıöşüÇĞİÖŞÜ])[iİ][tT]\s+[oO][gğGĞ][lL][uU]\s+[iİ][tT](?![0-9A-Za-zçğıöşüÇĞİÖŞÜ])');

-- Küfürlü kelimenin ilk harfi kalır, gerisi yıldız olur.
create function gizli.sansur(metin text) returns text language plpgsql stable set search_path = '' as $$
declare d text; b int; s int; yer int;
begin
  for d in select unnest(desen) from gizli.kufur union all select desen from gizli.ek_desen loop
    yer := 1;
    loop
      b := regexp_instr(metin, d, yer, 1, 0);
      exit when b = 0;
      s := regexp_instr(metin, d, yer, 1, 1);
      metin := overlay(metin placing left(substr(metin, b, 1), 1) || repeat('*', s - b - 1) from b for s - b);
      yer := s;
      exit when yer > length(metin);
    end loop;
  end loop;
  return metin;
end $$;

-- Her yeni yorum kaydedilmeden önce buradan geçer.
create function gizli.yorum_denetle() returns trigger language plpgsql security definer set search_path = '' as $$
declare
  basliklar json := nullif(current_setting('request.headers', true), '')::json;
  ozet_ text; duz text;
begin
  new.metin := normalize(coalesce(new.metin, ''), NFKC);
  new.ad := normalize(coalesce(new.ad, ''), NFKC);
  -- görünmez ve yön değiştiren karakterler, denetim karakterleri (satır sonu hariç)
  new.metin := regexp_replace(replace(new.metin, E'\r', ''), '[\u0001-\u0009\u000B-\u001F\u007F-\u009F\u00AD\u200B-\u200F\u2028-\u202E\u2060-\u206F\uFEFF]', '', 'g');
  new.ad := regexp_replace(new.ad, '[\u0001-\u001F\u007F-\u009F\u00AD\u200B-\u200F\u2028-\u202E\u2060-\u206F\uFEFF]', '', 'g');
  new.metin := regexp_replace(regexp_replace(new.metin, '\n{3,}', E'\n\n', 'g'), '^\s+|\s+$', '', 'g');
  new.ad := btrim(regexp_replace(new.ad, '\s+', ' ', 'g'));
  new.tarih := now();

  if new.ilan !~ '^[0-9a-f]{12}$' then raise exception 'İlan bulunamadı.'; end if;
  if length(new.metin) < 2 then raise exception 'Yorum çok kısa.'; end if;
  if length(new.metin) > 1000 then raise exception 'Yorum en fazla 1000 karakter olabilir.'; end if;
  if length(new.ad) > 40 then raise exception 'İsim en fazla 40 karakter olabilir.'; end if;

  duz := regexp_replace(new.ad || E'\n' || new.metin, '(https?://)?([a-z0-9-]+\.)+(gov|edu|bel|pol|tsk|k12)\.tr(/\S*)?', '', 'gi');
  if duz ~* '(https?:|www\.|\m[a-z0-9-]+\.(com|net|org|info|biz|xyz|site|online|shop|app|link|top|club|io|co|me|ly|tk|ru)\M|\mt\.me/)' then
    raise exception 'Yorumda yalnızca resmî kurum bağlantısı (gov.tr, edu.tr, bel.tr) olabilir.';
  end if;
  if duz ~ '(^|\D)((\+?90|0)[\s.()-]*)?5\d{2}[\s.()-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}(\D|$)' or duz ~ '(^|\D)[1-9]\d{10}(\D|$)' then
    raise exception 'Güvenliğin için yoruma telefon ya da kimlik numarası yazma.';
  end if;

  -- cf-connecting-ip ziyaretçi tarafından değiştirilemez, x-forwarded-for değiştirilebilir
  select encode(sha256(convert_to(tuz || coalesce(basliklar->>'cf-connecting-ip', split_part(basliklar->>'x-forwarded-for', ',', 1), 'yok'), 'UTF8')), 'hex')
    into ozet_ from gizli.ayar;
  perform pg_advisory_xact_lock(hashtext(ozet_));
  delete from gizli.hiz where tarih < now() - interval '1 day';
  if (select count(*) from gizli.hiz where ozet = ozet_ and tarih > now() - interval '1 minute') >= 3
     or (select count(*) from gizli.hiz where ozet = ozet_ and tarih > now() - interval '1 hour') >= 20
     or (select count(*) from gizli.hiz where tarih > now() - interval '1 hour') >= 300 then
    raise exception 'Kısa sürede çok yorum gönderildi. Biraz sonra yeniden dene.';
  end if;

  new.metin := gizli.sansur(new.metin);
  new.ad := gizli.sansur(new.ad);
  -- Kimse site adına yazıyormuş gibi görünmesin
  if new.ad = '' or new.ad ~* '(al[ıiIİ]m\s*takv[iıİI]m|adm[iıİI]n|y[öo]net[iıİI]c[iıİI]|moderat)' then new.ad := 'Misafir'; end if;
  if exists (select 1 from public.yorumlar where ilan = new.ilan and metin = new.metin and tarih > now() - interval '1 day') then
    raise exception 'Bu yorum zaten gönderilmiş.';
  end if;
  insert into gizli.hiz (ozet) values (ozet_);
  return new;
end $$;
create trigger yorum_denetle before insert on public.yorumlar for each row execute function gizli.yorum_denetle();

revoke all on all functions in schema gizli from public;
revoke all on all tables in schema gizli from public, anon, authenticated;
alter table gizli.hiz enable row level security;
alter table gizli.ayar enable row level security;
alter table gizli.kufur enable row level security;
alter table gizli.ek_desen enable row level security;

alter table public.yorumlar enable row level security;
revoke all on public.yorumlar from public, anon, authenticated;
grant select on public.yorumlar to anon;
grant insert (ilan, ad, metin) on public.yorumlar to anon;
create policy "herkes okur" on public.yorumlar for select to anon using (true);
create policy "herkes yazar" on public.yorumlar for insert to anon with check (true);

-- Ziyaretçi sayacı: yalnız toplam sayı tutulur, ziyaretçiye ait hiçbir bilgi tutulmaz. Tarayıcı günde bir kez saydırır.
create table gizli.sayac (tek boolean primary key default true check (tek), toplam bigint not null default 0);
insert into gizli.sayac default values;
alter table gizli.sayac enable row level security;
revoke all on gizli.sayac from public, anon, authenticated;
create function public.ziyaret(yeni boolean default false) returns bigint language plpgsql volatile security definer set search_path = '' as $$
declare n bigint;
begin
  if yeni then update gizli.sayac set toplam = toplam + 1 where tek returning toplam into n;
  else select toplam into n from gizli.sayac where tek; end if;
  return n;
end $$;
revoke all on function public.ziyaret(boolean) from public, authenticated;
grant execute on function public.ziyaret(boolean) to anon;
