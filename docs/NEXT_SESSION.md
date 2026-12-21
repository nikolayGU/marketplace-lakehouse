# Следующая сессия: задачи нет, бэклог справочника по выбору владельца

21.12 справочник опубликован на GitHub Pages: https://nikolaygu.github.io/marketplace-lakehouse/,
job `deploy` workflow `handbook` публикует его после каждого push в `main`. P08 закрыт («Итог,
21.12.2026: GitHub Pages» в `docs/planning/23-handbook/P08-delivery.md`). Открытой работы нет,
stash пуст.

Первый вопрос владельцу (одним вопросом): что берём из бэклога и нужен ли стенд. После
перезапуска хоста 7 контейнеров стоят с exit 127 (`superset`, `superset-mcp`, `airflow-scheduler`,
`kafka-connect`, три экспортера); `docker start` или `make start` только по «ок». Справочнику стенд
не нужен.

Бэклог справочника (подробности в «Итогах» P08 и P10):
- F-01: тест ссылок `file:line` на всех страницах и якоря к 122 ссылкам.
- W-03: canonical от корня при пустом `site_url` (ставить `site_url` нельзя, ломает переключатель
  языков); правка canonical после сборки в `build.sh` или оставить.
- Низкие после ревью Pages: unit-тест на `pages-404` в `run_mode` `browser_check.py`; строки
  842-843 `OPERATIONS.md` длиннее 100 (номера строк); база пути 404 на своём домене.
- W-04 (английская `ru/404.html`): на Pages отдаётся корневой двуязычный `404.html`, пункт стоит
  проверить и закрыть.
- W-05, W-06, W-08...W-10, S-1 (упоминания Claude в документах в `main`, решение владельца),
  пункты P10 (подписи ссылок по-английски, широкие таблицы на телефоне).

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`, не
`bypassPermissions`). Текст ниже копируется в сессию.

```text
Ты оркестратор marketplace-lakehouse. Правила: AGENTS.md, docs/planning/13-harness.md. Задачи
нет: спроси владельца, что берём из бэклога справочника (docs/NEXT_SESSION.md, «Итоги» P08 и P10)
и нужен ли стенд. Работа от main.

Холодный старт, только чтение: git status --short; git branch --show-current (ждём main); git log
--oneline -5; gh run list --branch main --limit 4; docker ps -a --format '{{.Names}} {{.Status}}'
| sort; df -h /tmp (tmpfs: меньше 1 GiB свободно значит вопрос владельцу о чистке); make
verify-fast; cd handbook && ./build.sh --check (ждём build ok); curl -sI
https://nikolaygu.github.io/marketplace-lakehouse/ru/index.html (ждём 200).

Брифы аудиторам узкие (до трёх пунктов), сканеры секретов только по диапазону коммитов. В
коммитах, PR и текстах выпуска нет подписей ИИ. Отчёт ревьюера: строки «Вердикт:», «Предмет:»,
«Дерево:» ровно по одной, иначе хук отметки ревью пишет return.
```
