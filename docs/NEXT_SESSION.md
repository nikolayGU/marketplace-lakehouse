# Следующая сессия: пакет 23, этап 3

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). Текст ниже копируется в сессию как есть.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: локальный сайт-справочник и схемы проекта для
изучения владельцем и для его русского Telegram-канала. main заморожен на v1.0.1; пакет живёт в
ветке study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила:
AGENTS.md, docs/planning/13-harness.md; план: docs/planning/23-handbook/README.md. Пишут агенты
на Sonnet, проверяют независимо на Opus; ты распределяешь, сводишь, коммитишь.

Холодный старт, только чтение, вывод в отчёт: git status --short; git branch --show-current (если
не study/handbook, спросить владельца); git log --oneline -3 (два последних: этапы 2 и 1);
docker ps --format '{{.Names}} {{.Status}}' | sort; make verify-fast; cd handbook &&
./build.sh --check (ждём build ok). Просмотр: ./build.sh serve, http://localhost:8000/.

Этапы 1 и 2 закоммичены. Порядок этапов по решению владельца: 2, 3, 5, 4, 6, 7. Следующий этап 3
(implementation-plan.md): главы arc42 3-8, 10, 11 по-английски; Start Here и Glossary (термин EN,
объяснение RU); страницы Data Reference; новые схемы D01 Context, D04 Deployment, D09 ERD gold в
стиле enterprise с dark для постов; dbt docs generate --static и lineage dbt-colibri (владелец
разрешил 27.11: только чтение Trino, dbt compile и docs generate с --target-path во временную
папку, dbt/target не трогать). Спроси «ок» на этап 3, если его нет в журнале «ок» HANDOFF; если
в implementation-plan.md есть «Остаток ревью этапа 2», закрой его первым шагом.

Стенд: 7 контейнеров с кодом 127 после перезапуска хоста 26.11 (superset, superset-mcp,
airflow-scheduler, kafka-connect, три экспортера); без «ок» не поднимать и не чинить. Подъём
kafka-connect допишет в bronze, подъём airflow-scheduler сразу запустит silver_upsert, dbt_build и
iceberg_maintenance (записи в silver и gold): в «ок» называть это поимённо. verify-fast Connect
не проверяет. Хук остановки просит make verify-fast после правок исходников и картинок в
handbook/. Отчёт ревьюера для отметки: ровно одна строка «Вердикт:», «Предмет: код», «Дерево:».
```
