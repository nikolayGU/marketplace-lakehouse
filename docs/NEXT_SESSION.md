# Следующая сессия: пакет 23, этап 2

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). Текст ниже копируется в сессию как есть.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: локальный сайт-справочник и схемы проекта для
изучения владельцем и для его русского Telegram-канала. main заморожен на v1.0.1; пакет живёт в
ветке study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила:
AGENTS.md, docs/planning/13-harness.md; план: docs/planning/23-handbook/README.md. Пишут агенты
на Sonnet, проверяют независимо на Opus; ты распределяешь, сводишь, коммитишь.

Холодный старт, только чтение, вывод в отчёт: git status --short; git branch --show-current (если
не study/handbook, спросить владельца); git log --oneline -3 (последний коммит: этап 1 пакета 23);
docker ps --format '{{.Names}} {{.Status}}' | sort; make verify-fast.

Этап 1 закоммичен. Решения владельца 27.11 в implementation-plan.md, «Решения владельца»: стиль
enterprise (для постов dark, sequence в sketch); .gitignore и строка индекса планов разрешены;
dbt docs generate --static и colibri на этапе 3; порядок этапов 2, 3, 5, 4, 6, 7. Если «ок» на
этап 2 ещё нет в журнале «ок» HANDOFF, спроси его; первый шаг этапа 2: «Остаток ревью этапа 1»
(О1-О8) в выбранном стиле. Просмотр: cd handbook && uvx zensical==0.1.3 serve, страница
http://localhost:8000/prototypes.html.

Стенд: 7 контейнеров с кодом 127 после перезапуска хоста 26.11 (superset, superset-mcp,
airflow-scheduler, kafka-connect, три экспортера); без «ок» не поднимать и не чинить. Подъём
kafka-connect допишет в bronze, подъём airflow-scheduler сразу запустит silver_upsert, dbt_build и
iceberg_maintenance, то есть записи в silver и gold: в «ок» на этап 4 называть это поимённо.
verify-fast Connect не проверяет. dbt compile владелец разрешил 26.11, повторы входят в «ок» на
этап. Хук остановки просит make verify-fast после правок исходников и картинок в handbook/.
```
