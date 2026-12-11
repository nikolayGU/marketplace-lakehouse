# Следующая сессия: пакет 23, выпуск (P08) после вычитки владельцем

P09 (`docs/planning/23-handbook/P09-completion.md`) исполнен 08.12-11.12: части А-Д, «Итоги» в
файле пакета. Сначала владелец читает справочник по списку
`docs/planning/23-handbook/reading-list.md` (сайт: `cd handbook && ./build.sh serve`,
http://localhost:8008/). Потом решает P08 (выпуск версии) и отложенное из части Д.

Первый вопрос владельцу (одним вопросом): третий круг правок по пяти находкам V3 (таблица в
«Итоге» P09, часть Д; правки готовы, одна из них чинит вёрстку «Первого часа» новичка); решения
P08 по таблице «Решения владельца» раздела «Пересмотр 11.12.2026: выпуск» (В-1, В-4...В-12,
рекомендации там же); правки после вычитки; пункты бэклога части Д (ТЗ в конце P09).

```text
/task docs/planning/23-handbook/P08-delivery.md
```

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). P07 (медиа) не входит.

Текст ниже копируется в сессию, если пакет запускается без `/task`.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: сайт-справочник в handbook/. Цели владельца
(02.12), первая важнее: (1) база знаний, как в компании, по которой дата-департамент читает и
правит платформу; (2) изучение Kafka, CDC, Iceberg, Spark. main заморожен на v1.0.1; ветка
study/handbook: коммиты можно, слияние в main, push, тег и выпуск только по «ок» на точный текст
(P08). Правила: AGENTS.md, docs/planning/13-harness.md. Пишут агенты на Sonnet, проверяют свежие
агенты на Opus.

Пакеты в docs/planning/23-handbook/, статусы в README.md папки. P01-P06 и P09 исполнены (у P09
открыты пять находок V3, третий круг только по слову владельца). P08
выпуск: раздел «Пересмотр 11.12.2026: выпуск» в P08-delivery.md (вход, решения, черновики
workflow и текста выпуска, шаги). P07 медиа отдельно. Класс C спросить отдельно.

Холодный старт, только чтение: git status --short; git branch --show-current (не study/handbook:
спросить владельца); git log --oneline -5; docker ps -a --format '{{.Names}} {{.Status}}' | sort;
make verify-fast; cd handbook && ./build.sh --check (ждём build ok, 596 passed). Просмотр:
./build.sh serve, http://localhost:8008/ (порт 8000 у oltp-replayer). Проверка в браузере:
uv run --no-project --with playwright==1.48.0 python handbook/tools/browser_check.py handbook/site
(поиск с диска не обещан, критерий 2.3).

Стенд: после перезапуска хоста проверь контейнеры Exited (127) и пустые папки bind mount (у
dag-processor 0 DAG, DAG is_stale True): чинится docker start и docker restart только по «ок» с
поимённым списком записей (журнал «ок» HANDOFF, 11.12). Отчёт ревьюера для отметки: ровно
одна строка «Вердикт:», «Предмет: код», «Дерево:». Уроки работы: конец P09.
```
