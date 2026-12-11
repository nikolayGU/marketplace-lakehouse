# Следующая сессия: GitHub Pages для справочника (остаток P08)

11.12 справочник слит в `main` (PR #2, merge `f0883da`), выпуск `v1.1.0` опубликован, `ci` и
`handbook` на `main` зелёные. Остаётся публикация сайта на GitHub Pages: владелец 11.12 решил «да,
после выпуска», шаг начат и перенесён им же. Задел лежит в `git stash` («pages-wip 2026-12-11»:
job `deploy`, корневой `404.html`, тесты; ревью не было), опыт с `site_url` отрицательный. Всё
это в `docs/planning/23-handbook/P08-delivery.md`, «Задел под GitHub Pages».

Первый вопрос владельцу (одним вопросом): рутина сессии; согласен ли он, что адрес сайта
содержит его логин GitHub; точный текст команды включения Pages принести после ревью diff.

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`, не
`bypassPermissions`). Текст ниже копируется в сессию.

```text
Ты оркестратор marketplace-lakehouse. Правила: AGENTS.md, docs/planning/13-harness.md. Задача:
публикация справочника на GitHub Pages (остаток docs/planning/23-handbook/P08-delivery.md). Работа
от main, ветка study/handbook слита.

1. Задел: git stash list; git stash show -p stash@{0}; git stash apply (git stash drop после
   коммита, по «ок»). Правки не приняты: тесты, make check, ./build.sh --check, browser_check.py,
   страница site/404.html глазами, затем reviewer (первым смотреть исключение для job deploy в
   test_no_job_widens_the_read_only_permissions).
2. W-03 (canonical при пустом site_url): site_url ломает переключатель языков, не ставить;
   попробовать правку canonical после сборки или оставить (находка низкая).
3. Тексты после публикации тем же коммитом: ссылка на сайт в README, фразы «не публикуется» на
   handbook/docs/index.md:3, index.en.md:3 и в architecture/docs-as-code*, handbook/README.md.
4. «ок» владельца на точные тексты: gh api -X POST repos/<owner>/<repo>/pages -f
   build_type=workflow (включение идёт до push job deploy в main), git push origin main,
   gh repo edit --homepage <адрес>.
5. После публикации: curl -sI <адрес>/ru/index.html -> 200, переключатель языков и поиск на
   опубликованном сайте, неизвестный адрес отдаёт 404.html. «Итог» P08, HANDOFF, журнал «ок».

Холодный старт, только чтение: git status --short; git branch --show-current (ждём main); git log
--oneline -5; gh run list --branch main --limit 4; docker ps -a --format '{{.Names}} {{.Status}}'
| sort; df -h /tmp (tmpfs: меньше 1 GiB свободно значит вопрос владельцу о чистке); make
verify-fast; cd handbook && ./build.sh --check (ждём build ok, 1351 passed).

Брифы аудиторам узкие (до трёх пунктов), сканеры секретов только по диапазону коммитов. В
коммитах, PR и текстах выпуска нет подписей ИИ. Бэклог справочника: «Итоги» P08 и P10.
```
