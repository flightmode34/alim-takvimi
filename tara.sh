#!/bin/sh
# Kaynakları tarar, değişen veriyi gönderir. Site GitHub'da kendiliğinden yenilenir.
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH" LANG=tr_TR.UTF-8
bugun=$(date +%Y-%m-%d)
# "gunluk": bugün başarıyla tarandıysa yeniden tarama.
[ "$1" = gunluk ] && [ "$(cat veri/.son 2>/dev/null)" = "$bugun" ] && exit 0
echo "== $(date '+%Y-%m-%d %H:%M')"

hata() {
  echo "HATA: $1"
  osascript -e "display notification \"$1\" with title \"Alım Takvimi\"" 2>/dev/null
  exit 1
}

# Uykudan yeni uyanıldıysa internet gelene kadar bekle.
n=0
until curl -s -o /dev/null -m 5 https://github.com; do
  n=$((n + 1)); [ $n -ge 12 ] && hata "İnternet yok, tarama yapılamadı."
  sleep 10
done

git pull -q --rebase --autostash || hata "GitHub'dan veri alınamadı."
python3 calistir.py; sonuc=$?
git add veri
git diff --cached --quiet || git commit -qm "Veri güncellendi"
git push -q || hata "Veri GitHub'a gönderilemedi."
[ $sonuc -eq 0 ] || hata "En az bir kaynak okunamadı. Sitede eski veri duruyor."
echo "$bugun" > veri/.son
echo "tamam"
