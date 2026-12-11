# Следующая сессия: GitHub Pages для справочника (остаток P08)

11.12 справочник слит в `main` (PR #2, merge `f0883da`), выпуск `v1.1.0` опубликован, `ci` и
`handbook` на `main` зелёные («Итоги» в `docs/planning/23-handbook/P08-delivery.md`). Остаётся
публикация сайта на GitHub Pages: владелец 11.12 решил «да, после выпуска». Если Pages уже
включены, это видно в верхнем разделе `docs/HANDOFF.md`: тогда задач нет, проект снова закрыт.

Первый вопрос владельцу (одним вопросом): рутина сессии; «ок» на план шага Pages; точный текст
команды включения Pages принести после ревью diff.

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`, не
`bypassPermissions`). Текст ниже копируется в сессию.

```text
Ты оркестратор marketplace-lakehouse. Правила: AGENTS.md, docs/planning/13-harness.md. Задача:
публикация справочника на GitHub Pages (остаток пакета docs/planning/23-handbook/P08-delivery.md,
вариант В первой редакции). Работа от main, ветка study/handbook слита и больше не нужна.

План показать владельцу до правок:
1. Job публикации в .github/workflows/handbook.yml: только push в main, из собранного сайта
   (actions/upload-pages-artifact и actions/deploy-pages, закрепить по SHA, входы сверить по
   context7), права pages: write и id-token: write только у этого job, environment github-pages;
   тесты в tests/unit/test_workflows.py первыми. Пока Pages не включены, job публикации падает:
   включение (шаг 3) идёт до push этого job в main.
2. Сайт из подпапки: W-03 и W-04 из docs/planning/23-handbook/audit-2026-12-11/W-site.md
   (canonical при пустом site_url, английская ru/404.html, корневой 404.html); проверка сайта под
   префиксом /marketplace-lakehouse/ локально.
3. «ок» владельца на точную команду включения Pages (gh api, build_type workflow) и на push.
4. После публикации: curl -sI <адрес>/ru/index.html -> 200, переключатель языков, поиск;
   homepage репозитория (gh repo edit --homepage, по «ок»), ссылка в README, фразы «не
   публикуется» на handbook/docs/index.md:3, index.en.md:3 и в architecture/docs-as-code*.

Холодный старт, только чтение: git status --short; git branch --show-current (ждём main); git log
--oneline -5; gh run list --branch main --limit 4; docker ps -a --format '{{.Names}} {{.Status}}'
| sort; df -h /tmp (tmpfs: меньше 1 GiB свободно значит сначала вопрос владельцу о чистке);
make verify-fast; cd handbook && ./build.sh --check (ждём build ok, 1351 passed).

Брифы аудиторам узкие (до трёх пунктов), сканеры секретов только по диапазону коммитов, не по
рабочей папке. В коммитах, PR и текстах выпуска нет подписей ИИ. Бэклог справочника: «Итоги» P08
и P10. Отчёт ревьюера для отметки: строки «Вердикт:», «Предмет: код», «Дерево:».
```
