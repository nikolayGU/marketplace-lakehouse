# Следующая сессия: пакет 23, решения приёмки, затем P07 и P08

P01-P06 исполнены (02.12 и 04.12, коммиты и «Итоги» в файлах пакетов `docs/planning/23-handbook/`).
Сайт двуязычный, 10 уроков (только по-русски), руководства G0-G8, каталог gold, проверка в
браузере `handbook/tools/browser_check.py`. Приёмка 04.12: `acceptance-report.md`, выполнено 19
критериев из 27.

Первый вопрос владельцу (одним вопросом, варианты из «Что ждёт владельца» отчёта):

1. Р-1 поиск с диска: (а) плагин `offline` и свой shim `iframe-worker`, (б) критерий «поиск через
   `./build.sh serve`».
2. Р-2 упоминание агентов на D02 и в фактах прототипов: править (перерисовка SVG) или снять
   прототипы с сайта.
3. Р-3 метки в уроках: дописать в 10 уроков и тест, или сузить 2.8 до arc42.
4. Р-4, Р-5, Р-6 (ссылки на evidence, копия списка evidence в `risks.md`, шаг 5 `query-gold`):
   третий круг правок «да» или «нет».
5. P07 (медиа, подъём контейнеров отдельно) и вариант P08.

Запуск из корня репо в WSL: `claude --model opus --permission-mode acceptEdits` (не `--bare`,
не `bypassPermissions`). Правки по решениям это малый пакет: план в `docs/planning/23-handbook/`,
затем `/task <файл>`. Следующий пакет по списку:

```text
/task docs/planning/23-handbook/P07-media.md
```

Текст ниже копируется в сессию, если пакет запускается без `/task`.

```text
Ты оркестратор пакета 23 Marketplace Lakehouse: сайт-справочник в handbook/. Цели владельца
(02.12), первая важнее: (1) база знаний, как в компании, по которой дата-департамент читает и
правит платформу; (2) изучение Kafka, CDC, Iceberg, Spark. main заморожен на v1.0.1; ветка
study/handbook: коммиты можно, слияние в main и push нельзя без нового «ок». Правила: AGENTS.md,
docs/planning/13-harness.md. Пишут агенты на Sonnet, проверяют свежие агенты на Opus.

Пакеты в docs/planning/23-handbook/, статусы в README.md папки. P01-P06 исполнены; отчёт
приёмки acceptance-report.md, решения Р-1...Р-6 ждут владельца. P07 медиа («ок» есть, подъём
контейнеров спросить отдельно), P08 доставка (ждёт варианта). Класс C спросить отдельно.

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
