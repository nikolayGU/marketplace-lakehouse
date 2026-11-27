# Следующая сессия: пакет 23, этап 5

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). Текст ниже копируется в сессию как есть.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: локальный сайт-справочник и схемы проекта для
изучения владельцем и для его русского Telegram-канала. main заморожен на v1.0.1; пакет живёт в
ветке study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила:
AGENTS.md, docs/planning/13-harness.md; план: docs/planning/23-handbook/README.md. Пишут агенты
на Sonnet, проверяют независимо на Opus; ты распределяешь, сводишь, коммитишь.

Холодный старт, только чтение, вывод в отчёт: git status --short; git branch --show-current (если
не study/handbook, спросить владельца); git log --oneline -3 (последние: этапы 3, 2, 1);
docker ps -a --format '{{.Names}} {{.Status}}' | sort; make verify-fast; cd handbook &&
./build.sh --check (ждём build ok). Просмотр: ./build.sh serve, http://localhost:8000/.

Этапы 1-3 закоммичены. Порядок этапов по решению владельца: 2, 3, 5, 4, 6, 7. Следующий этап 5
(implementation-plan.md): D03 Component, D07 lineage даты и on-time rate, D11 прогон
silver_upsert и dbt_build, D13 состояния заказа (Mermaid), D14 отказы и восстановление; по
желанию владельца D15 и D16; плюс страница engineering/tests.md (остаток С3 этапа 3). Первым
шагом закрой «Остаток ревью этапа 3» (Р3-1..Р3-4). Спроси «ок» на этап 5, если его нет в журнале
«ок» HANDOFF. Каждая схема: model.d2, enterprise.d2, dark.d2,
facts.md с file:line и Gaps; auditor сверяет с кодом, reviewer на diff. Таблица M1-M4 в
implementation-plan.md (расхождения в main) ждёт решения владельца, в пакете не правится.

Стенд: 7 контейнеров с кодом 127 с 26.11 (superset, superset-mcp, airflow-scheduler,
kafka-connect, три экспортера). Причина найдена 27.11: Docker Desktop после перезапуска хоста
стартовал их раньше, чем WSL отдал файлы bind mount (`not a directory`), повтора нет. Без «ок» не
поднимать. Владельцу предложены шаги: docker start экспортеров; superset и superset-mcp;
kafka-connect (допишет в bronze); airflow-scheduler (сразу silver_upsert, dbt_build, dq_checks:
записи в silver и gold). Если «ок» не дан, спроси поимённо. verify-fast Connect не проверяет.
Хук остановки просит make verify-fast после правок исходников и картинок в handbook/. Отчёт
ревьюера для отметки: ровно одна строка «Вердикт:», «Предмет: код», «Дерево:».
```
