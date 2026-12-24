#!/bin/sh
# Kaynakları tarar, değişen veriyi gönderir. Site GitHub'da kendiliğinden yenilenir.
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH" LANG=tr_TR.UTF-8
git pull -q --rebase --autostash || exit 1
python3 calistir.py; sonuc=$?
git add veri
git diff --cached --quiet || git commit -qm "Veri güncellendi"
git push -q || exit 1
exit $sonuc
