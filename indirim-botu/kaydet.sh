#!/usr/bin/env bash
# Bot çıktılarını depoya kaydeder; site aynı anda yazdıysa üstüne alıp yeniden dener.
# Bot yalnızca kendi dosyalarını (fiyatlar, fırsatlar, sohbet cevabı) yazar; aynı dosyayı
# başka bir bot çalışması da yazdıysa en yeni sonuç (bu çalışmanınki) geçerli olur.
set -u
git config user.name "indirim-botu"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add docs/indirim/data
git diff --cached --quiet && { echo "Değişiklik yok"; exit 0; }
git commit -qm "$1"
for i in 1 2 3 4 5; do
  git pull -q --rebase -X theirs origin "${GITHUB_REF_NAME:-main}" && git push -q && exit 0
  git rebase --abort 2>/dev/null
  sleep $((i * 4))
done
echo "Kaydedilemedi"; exit 1
