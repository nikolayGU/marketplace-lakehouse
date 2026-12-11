# Следующая сессия: слияние PR #2, выпуск v1.1.0 и GitHub Pages (P08)

11.12 PR #2 проверен тремя `auditor` и дополнен (`aa10c77`: workflow `handbook`, ADR-031 и
страница сайта, правки по находкам; «Итог» в `docs/planning/23-handbook/P08-delivery.md`). Ветка
`study/handbook` запушена, 13 проверок (`ci` и `handbook`) зелёные. Решения P08 приняты по
рекомендациям, GitHub Pages: да, после выпуска. Если слияние и выпуск уже сделаны, это видно в
верхнем разделе `docs/HANDOFF.md`: тогда остаётся только шаг 2.

Первый вопрос владельцу (одним вопросом): рутина сессии; «ок» на точные тексты шага 1 (если он
не исполнен); для шага 2 «ок» на diff job публикации и на команду включения Pages.

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`, не
`bypassPermissions`). Текст ниже копируется в сессию.

```text
Ты оркестратор выпуска справочника Marketplace Lakehouse (пакет 23, P08). Правила: AGENTS.md,
docs/planning/13-harness.md. Пишут агенты на Sonnet, проверяют свежие агенты на Opus.

Шаг 1, выпуск (P08, «Шаги выпуска», 5-7), каждое действие по «ок» на точный текст:
gh pr merge 2 --merge; git fetch origin; git tag v1.1.0 <merge commit>; git push origin v1.1.0;
gh release create v1.1.0 --title v1.1.0 --notes-file <файл> (текст В-10 с правками 11.12: 18 схем,
проверка ссылок на страницах руководств, уроков, данных и схем, ADR-031); gh repo edit
--description <текст>. После: ci и handbook на main зелёные, make verify-fast, «Итог» P08, HANDOFF,
журнал «ок».

Шаг 2, GitHub Pages (новая часть P08, план показать владельцу до правок): job публикации в
.github/workflows/handbook.yml только с main из артефакта handbook-site (actions/upload-pages-
artifact и actions/deploy-pages, закрепить по SHA, сверить по context7), права pages: write и
id-token: write только у этого job; до включения закрыть W-03 и W-04 из
audit-2026-12-11/W-site.md (canonical при пустом site_url, английская ru/404.html) и проверить
сайт из подпапки; «ок» на gh api включения Pages; после публикации curl -sI <адрес>/ru/index.html,
переключатель языков, homepage репозитория, ссылка в README, фразы «не публикуется» на главной
(handbook/docs/index.md:3, index.en.md:3) и в architecture/docs-as-code.

Холодный старт, только чтение: git status --short; git branch --show-current; git log --oneline
-5; gh pr view 2; gh pr checks 2; docker ps -a --format '{{.Names}} {{.Status}}' | sort; df -h
/tmp (tmpfs: меньше 1 GiB свободно значит сначала вопрос владельцу о чистке); make verify-fast;
cd handbook && ./build.sh --check (ждём build ok, 1351 passed).

Брифы аудиторам узкие (до трёх пунктов), сканеры секретов только по диапазону коммитов, не по
рабочей папке. Бэклог справочника: «Итог» P08 и P10. Отчёт ревьюера для отметки: строки
«Вердикт:», «Предмет: код», «Дерево:».
```
