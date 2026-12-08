# Следующая сессия: пакет 23, P09 части Г и Д

P09 (`docs/planning/23-handbook/P09-completion.md`): части А, Б, В исполнены 08.12, часть Г
начата. Осталось: документы-источники, описания колонок dbt, повторная приёмка; потом владелец
вычитывает и решает о выпуске (P08). «Итоги», «Открыто» и ТЗ в конце файла пакета.

Первый вопрос владельцу (одним вопросом): рутина сессии на остаток Г и часть Д (коммиты в
`study/handbook` после гейта, без push и слияния); пауза `dbt_build` на правку описаний колонок и
один `airflow dags trigger dbt_build` после (класс C); может ли дежурный сам снимать паузу
`dq_checks` (`docs/runbooks/dq-checks.md:20` против G0).

```text
/task docs/planning/23-handbook/P09-completion.md
```

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). P07 (медиа) в P09 не входит.

Текст ниже копируется в сессию, если пакет запускается без `/task`.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: сайт-справочник в handbook/. Цели владельца
(02.12), первая важнее: (1) база знаний, как в компании, по которой дата-департамент читает и
правит платформу; (2) изучение Kafka, CDC, Iceberg, Spark. main заморожен на v1.0.1; ветка
study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила: AGENTS.md,
docs/planning/13-harness.md. Пишут агенты на Sonnet, проверяют свежие агенты на Opus.

Пакеты в docs/planning/23-handbook/, статусы в README.md папки. P01-P06 исполнены. P09
завершение документации: части А-В исполнены 08.12, остались части Г и Д (ТЗ в
docs/NEXT_SESSION.md, «Итоги» и «Открыто» в конце P09-completion.md). P07 медиа отдельно, P08
выпуск после P09 и вычитки владельцем. Класс C спросить отдельно.

Холодный старт, только чтение: git status --short; git branch --show-current (не study/handbook:
спросить владельца); git log --oneline -5; docker ps -a --format '{{.Names}} {{.Status}}' | sort;
make verify-fast; cd handbook && ./build.sh --check (ждём build ok, 572 passed). Просмотр:
./build.sh serve, http://localhost:8008/ (порт 8000 у oltp-replayer). Проверка в браузере:
uv run --no-project --with playwright==1.48.0 python handbook/tools/browser_check.py handbook/site
(поиск с диска не обещан, критерий 2.3).

Стенд: после перезапуска хоста проверь контейнеры Exited (127) и пустые папки bind mount (у
dag-processor 0 DAG): чинится docker start и docker restart только по «ок» с поимённым списком
записей. lakehouse-postgres-exporter-1 Exited (127) с 02.12, запуск только по «ок». Хук
остановки просит make verify-fast после правок исходников и картинок в handbook/. Отчёт ревьюера
для отметки: ровно одна строка «Вердикт:», «Предмет: код», «Дерево:».
```
