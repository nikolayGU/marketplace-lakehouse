# Следующая сессия: пакет 23, P09 завершение документации

P01-P06 исполнены. Аудит 08.12 (`docs/planning/23-handbook/audit-2026-12-08/`) дал уровень по
ролям и план завершения `P09-completion.md`: части А-Д, затем вычитка владельцем и выпуск (P08).
Решения приёмки Р-1...Р-6 вошли в P09 как В-2, В-9, В-10 и шаги части А.

Первый вопрос владельцу (одним вопросом): «ок» на P09 и рутину сессии (В-1); В-2 поиск с диска;
В-3 правка документов, которые живут и в `main`; В-6 описания колонок dbt; остальные В по
рекомендациям или поимённо. Класс C (В-5 `protect.sh`, блок примечаний ADR В-4) отдельным текстом.

```text
/task docs/planning/23-handbook/P09-completion.md
```

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). P07 (медиа) в P09 не входит и остаётся отдельным пакетом.

Текст ниже копируется в сессию, если пакет запускается без `/task`.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: сайт-справочник в handbook/. Цели владельца
(02.12), первая важнее: (1) база знаний, как в компании, по которой дата-департамент читает и
правит платформу; (2) изучение Kafka, CDC, Iceberg, Spark. main заморожен на v1.0.1; ветка
study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила: AGENTS.md,
docs/planning/13-harness.md. Пишут агенты на Sonnet, проверяют свежие агенты на Opus.

Пакеты в docs/planning/23-handbook/, статусы в README.md папки. P01-P06 исполнены; отчёт
приёмки acceptance-report.md. P09 завершение документации по аудиту 08.12 (ждёт «ок» на план,
решения В-1...В-11 в файле пакета). P07 медиа отдельно, P08 выпуск после P09 и вычитки
владельцем. Класс C спросить отдельно.

Холодный старт, только чтение: git status --short; git branch --show-current (не study/handbook:
спросить владельца); git log --oneline -5; docker ps -a --format '{{.Names}} {{.Status}}' | sort;
make verify-fast; cd handbook && ./build.sh --check (ждём build ok). Просмотр: ./build.sh serve,
http://localhost:8008/ (порт 8000 у oltp-replayer). Проверка в браузере:
uv run --no-project --with playwright==1.48.0 python handbook/tools/browser_check.py handbook/site
(сейчас 25 ok, 1 fail: поиск с диска, Р-1).

Стенд: после перезапуска хоста проверь контейнеры Exited (127) и пустые папки bind mount (у
dag-processor 0 DAG): чинится docker start и docker restart только по «ок» с поимённым списком
записей. lakehouse-postgres-exporter-1 Exited (127) с 02.12, запуск только по «ок». Хук
остановки просит make verify-fast после правок исходников и картинок в handbook/. Отчёт ревьюера
для отметки: ровно одна строка «Вердикт:», «Предмет: код», «Дерево:».
```
