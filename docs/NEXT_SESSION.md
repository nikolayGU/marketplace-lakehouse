# Следующая сессия: пакет 23, остаток D18 и этап 8

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). Текст ниже копируется в сессию как есть.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: сайт-справочник в handbook/. Цели владельца
(02.12), первая важнее: (1) база знаний, как в компании, по которой дата-департамент читает и
правит платформу; (2) изучение Kafka, CDC, Iceberg, Spark. main заморожен на v1.0.1; ветка
study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила: AGENTS.md,
docs/planning/13-harness.md; план: docs/planning/23-handbook/README.md, первым читай
implementation-plan.md, «Пересмотр 02.12». Пишут агенты на Sonnet, проверяют на Opus.

Холодный старт, только чтение: git status --short; git branch --show-current (не study/handbook:
спросить владельца); git log --oneline -5; docker ps -a --format '{{.Names}} {{.Status}}' | sort;
make verify-fast; cd handbook && ./build.sh --check (ждём build ok). Просмотр: ./build.sh serve,
http://localhost:8008/ (порт 8000 у oltp-replayer).

Сделано: этапы 1, 2, 3, 5, пилот D18. Порядок дальше: остаток D18, этап 8, этап 4, этап 10,
этап 7, этап 6. Первым шагом закрой П18-1, П18-2, П18-6; П18-3 и П18-5 спроси. Потом спроси «ок»
на этап 8 (руководства G0-G8, documentation-architecture.md раздел 10): scout собирает вход,
образец G3 владелец читает до остальных. Этап 4: десять уроков, пять глубоких (раздел 6), образец
урок 3. Шаги руководств не исполняются: платформа не меняется. Ждут решения владельца: этап 9
(доставка, варианты А, Б, В), язык руководств, владелец витрин в meta dbt, M1-M4.

Стенд: после перезапуска хоста проверь контейнеры Exited (127) и пустые папки bind mount (у
dag-processor 0 DAG): чинится docker start и docker restart только по «ок» с поимённым списком
записей (scheduler и dag-processor возобновляют записи в silver и gold). Хук остановки просит
make verify-fast после правок исходников и картинок в handbook/. Отчёт ревьюера для отметки:
ровно одна строка «Вердикт:», «Предмет: код», «Дерево:».
```
