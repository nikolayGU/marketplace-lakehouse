# P02. Этап 8: руководства по изменениям G0-G8

Статус: исполнен 02.12.2026, коммит `b200a05`; ждёт чтения владельцем (стоп после G4 снят
владельцем 02.12, образец проверил `auditor`). «Итог» внизу.

## Цель

Раздел сайта Guides на двух языках: как пользоваться данными и как менять платформу. Девять
страниц и индекс, каждая по одному шаблону, каждый шаг привязан к файлу, проверке и образцу из
истории. Закрывает пробелы П1, П5, П6 (`implementation-plan.md`, «Пересмотр 02.12»).

Пакет платформу не меняет: шаги руководств не исполняются. Точность держат «Вход», diff образца,
`auditor` и тест ссылок `file:line`.

## Находки пакета

| ID | Руководство | Файл в `handbook/docs/guides/` | Образец | Что не доказано |
|---|---|---|---|---|
| G0 | Change process | `change-process.md` | нет, это порядок | |
| G1 | Connect and query gold | `query-gold.md` | прогон `scout` | живые `select` 02.12 не выполнены |
| G2 | Add a source table up to silver | `add-source-table.md` | частичные `d8b00cd`, `1ec9df4`, `1029e48` | восьмую таблицу никто не добавлял |
| G3 | Add or change a column | `add-column.md` | частичный `db3e27f` | всё после источника: контракт, silver, dbt |
| G4 | Add a dbt model, metric or gold column | `add-dbt-model.md` | `b279ae4`; аудит 02.12 нашёл ещё `580e608`, `2d8d60e`, `4a237fe`, `85f84bb` | столбец в инкрементальной витрине (`--full-refresh`), откат |
| G5 | Add a DAG or a task | `add-dag.md` | `84772f8`, `617a8b0` | правила `dags-check` появились позже образцов |
| G6 | Add an alert with a runbook | `add-alert.md` | `610694d`, `c2d711c` | новый файл runbook |
| G7 | Add a data quality check | `add-quality-check.md` | `85f84bb`, `8164afe` | новая проверка dbt |
| G8 | Change the handbook | `change-handbook.md` | коммиты пакета 23 | |

## Решения владельца и действия класса C

- «ок» 02.12 на этап 8; язык: английский источник и русский перевод каждой страницы
  («язык по возможности оставить переключатель анг рус»).
- Образец читает владелец: после шага 4 стоп, остальные руководства только после его слов.
  Образец G4, а не G3, как стояло в плане: у G3 образец покрывает только источник (см. «Вход»).
- Действий класса C нет. G1 требует работающего `trino` (только `select`); если он стоит, стоп и
  вопрос владельцу. Отметка `make verify-fast` нужна для коммита тестов.
- Слияние в `main` и push запрещены.

## Зависимости

P01, часть Б (пара файлов `x.md` и `x.ru.md`, тест пары, два конфига).

## Вход

Собрано `scout` 02.12 на `608b53d`, строки ниже перепроверены оркестратором. Первым шагом сверить
заново: `scout` получает этот раздел и возвращает расхождения.

Общее. Цели `Makefile`: `migrate` 22, `verify` 62, `verify-fast` 65, `reconcile` 68, `trino` 86,
`cdc-snapshot` 115, `connector-status` 118, `airflow-init` 127, `lint` 138, `alerts-test` 150,
`test` 154, `check` 157, `test-spark` 167, `dags-check` 175, `dbt-parse` 205, `dbt-build` 208.

G1.
- `Makefile:86`: `make trino` открывает каталог `lake`, а не `lake_ro`. Каталог только для чтения:
  `docker/trino/etc/catalog/lake_ro.properties:9`, `iceberg.security=read_only`. Правила доступа:
  `docker/trino/etc/rules.json`; `OPERATIONS.md:279` (Query), `:300` (Access control).
- Руководство обязано вести аналитика в `lake_ro` и сказать, почему не `lake`.
- Superset: `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml` (SQL Lab включён,
  DML и CTAS выключены); 4 датасета в `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/`.
- Тесты: `tests/unit/test_trino_access.py`, `tests/unit/test_superset_bundle.py`.

G2, места в порядке правки.
1. Миграция `oltp/migrations/00N_*.sql` по образцу `001_schema.sql` (с `replica identity full`).
2. `oltp/init/01-debezium.sh:21`: publication на всю схему `shop`, её править не надо.
3. `connect/shop-connector.json:16`, `table.include.list`; перерегистрация `connect/register.sh`.
4. `contracts/silver/<table>.json`; silver создаёт таблицу сам, `silver_upsert.py:192` (`ensure_table`).
5. `streaming/spark_jobs/silver_upsert.py:41` и `:43`: только для особой раскладки.
6. `airflow/dags/lakehouse/settings.py:30` (`SILVER_KEYS`; от него `SOURCE_TABLES` 40 и
   `MAINTENANCE_TABLES` 44).
7. `airflow/dags/lakehouse/reconcile.py`, словарь `TABLES`.
8. `scripts/verify.sh:70-74`: литерал из 7 имён и `[ "$tables" = 7 ]`. Его держит тест
   `tests/unit/test_verify_script.py:388` (`test_verify_script_table_literal_is_the_seven_contracts`):
   список и число берутся из `contracts/silver/*.json`, новая таблица с контрактом без правки
   литерала его роняет (сверка 02.12 на `47a3233`).
9. dbt, если таблица нужна gold: `dbt/models/staging/_sources.yml`, `stg_<table>.sql`.
10. Строки, которые уже лежат в таблице источника: начальный снимок коннектора давно прошёл,
    нужен инкрементальный через таблицу сигналов (ADR-019, `DECISIONS.md:248`; `make cdc-snapshot`,
    `Makefile:115`; запись в источник, согласие владельца).
11. Кто пишет в новую таблицу: в стенде это реплеер (`oltp/replayer/load.py:25-30`, `HISTORY`, список
    исторических файлов; `oltp/replayer/state.py:25-28`, таблицы `replay.*`). Без писателя таблица
    пуста и сверка ничего не доказывает: в руководстве это отдельный шаг с меткой Not proven.
- Тесты: `tests/unit/test_contracts.py:78`, `:88`, `:144`; `tests/unit/test_reconcile.py:36`
  (`test_all_seven_source_tables_are_covered`); `tests/unit/test_dags.py`
  (`test_silver_keys_are_the_primary_keys_of_the_contracts`); `tests/unit/test_reconcile_sql.py`.
  В именах и числах тестов зашито «seven»: это места правки, не ослабление проверки.

G3.
- `db3e27f`: 9 файлов, только источник и реплеер (`oltp/migrations/evolution/003_orders_sales_channel.sql`,
  `oltp/replayer/replay.py`, `settings.py`, тесты). Контракта, silver и dbt в коммите нет.
- `OPERATIONS.md:252-253`: миграция 003 на стенде не применялась, правка контракта ждёт владельца.
  `contracts/silver/orders.json` колонки `sales_channel` не содержит.
- Порядок по `contracts/README.md:37`: поле в контракт, затем `ALTER TABLE lake.silver.<table> ADD
  COLUMN`; `ensure_table` колонку сам не добавляет и падает с текстом на `silver_upsert.py:212`.
  `ALTER TABLE` руками это запрет проекта без согласия владельца: так и написать.
- Между правкой контракта и `ALTER TABLE` каждый прогон `silver_upsert` падает на сверке схемы
  (`silver_upsert.py:206-213`): в руководстве шаг «пауза DAG `silver_upsert`» стоит до правки
  контракта, снятие паузы после `ALTER TABLE`.
- `contracts/` проверяется полным `make verify` (он пишет в silver): назвать в разделе Checks.
- Тесты: `tests/unit/test_contracts.py:88`, `:153`; `tests/unit/test_replay_evolution.py`;
  `tests/unit/test_reconcile.py:27`.

G4.
- `b279ae4`: `dbt/models/marts/_core.yml`, `_marts.yml`, `fct_order_items.sql`,
  `tests/unit/test_dbt_bi_columns.py`, `tests/unit/test_superset_bundle.py`.
- Тесты: `tests/unit/test_superset_bundle.py:100` (колонка датасета без описания в dbt), `:112`
  (колонка не выбрана моделью).
- Проверки: `make dbt-parse`, `make lint` (sqlfluff), `make dbt-build` пишет в `lake.gold`.

G5.
- Файлы: `airflow/dags/<name>.py`, общий код `airflow/dags/lakehouse/`; Asset:
  `airflow/dags/dbt_build.py:15`; пулы: `make airflow-init`.
- `airflow/dags` смонтирован в живой Airflow: правка видна сразу. Порядок: пауза DAG, правка,
  тесты, `make dags-check`, снятие паузы последним.
- Тесты `tests/unit/test_dags.py` параметризованы по файлам DAG (таймауты, `auto_remove`, пулы).

G6.
- `observability/prometheus/alerts.yml`, `alerts_test.yml`, `docs/runbooks/<name>.md`, таблицы
  в `OPERATIONS.md` (`### Alerts` на строке 659, `## Runbooks` на 874).
- Тесты `tests/unit/test_alerts.py`: `:53` `test_sixteen_rules` (число правил правится вместе с
  правилом), `:58`, `:65`, `:73` (runbook существует, называет алерт, есть в OPERATIONS), `:83`.
- Проверка: `make alerts-test`. Применение к живому Prometheus меняет стенд: согласие владельца.

G7.
- `airflow/dags/dq_checks.py`, логика в `airflow/dags/lakehouse/checks.py`, `sql.py`,
  `reconcile.py`; dbt: `dbt/tests/*.sql`, `dbt/tests/_tests.yml`, `dbt/tests/generic/`;
  `scripts/reconcile_sql.py`, `scripts/verify.sh:69`.
- Правило проекта: проверку под результат не ослабляют.

G0. Источники: `README.md:116` (Quality, tests and CI), `OPERATIONS.md:809` (CI), `DECISIONS.md`
(когда нужен ADR), инварианты данных из `ARCHITECTURE.md`. Не `AGENTS.md`.

G8. Источники: `handbook/README.md` и раздел «Языки» после P01.

Замечание о разведке 02.12: `scout` включил в пачку проб `insert ... limit 0` в `lake_ro`,
классификатор отклонил всю пачку, записи не было. В брифе G1 писать дословно: только `select`.

## Границы

Менять можно: `handbook/docs/guides/`, `handbook/docs/roles/`, `handbook/zensical.toml`,
`handbook/zensical.en.toml`, `handbook/tests/`, `docs/planning/23-handbook/`, `docs/HANDOFF.md`,
`docs/NEXT_SESSION.md`.

Нельзя: любой файл платформы и документы `main`; исполнять шаги руководств; `insert`, DDL, запуск
и остановка контейнеров. Живой стек: только `select` в `lake_ro` и `make verify-fast`.

## Шаги

1. Сверка «Входа» (`scout`, только чтение). Расхождение: поправить здесь, шаг руководства без
   подтверждённого файла не писать.
2. Шаблон и каркас. Заголовки страницы: When to use; Level and prerequisites; Files in edit order;
   Steps; Checks; What writes data and who approves; Rollback; Worked example; Status. Индекс
   `guides/index.md` с таблицей «задача, роль, уровень, руководство». Раздел Guides в `nav` обоих
   конфигов после «Маршруты по ролям». Пишет `docs-writer`.
3. Тест `handbook/tests/test_guides.py` (`implementer`, тест первым): набор страниц равен точному
   списку (индекс и девять файлов из «Находок», у каждого перевод `*.ru.md`), лишняя или
   пропавшая страница это находка; у каждой страницы все заголовки шаблона; в Worked example хеш
   коммита, который есть в репо (`git cat-file -e`), или слова `Not proven`; в шапке уровень.
   Тест на отказ на временном дереве: страница без заголовка шаблона и пустая папка дают находки.
   Список растёт по шагам, чтобы коммит части был зелёным: на коммите образца (шаг 4) в нём
   индекс и G4 с переводами, с шага 5 полный список; сокращённого списка в итоговом коммите нет.
   Ссылки на код: `handbook/tests/test_facts_refs.py:101-105` проверяет только, что номер строки
   не больше длины файла, сдвиг строк он не видит. Поэтому в руководствах ссылка пишется с
   якорным словом, `` `path:N` (`имя`) ``, и новый тест проверяет, что имя стоит на строке N
   (логику разбора ссылок взять из `test_facts_refs.py`, не копировать).
4. Образец G4 по-английски, перевод `add-dbt-model.ru.md`, `auditor` сверяет каждый шаг с кодом и
   `git show --stat b279ae4`. Коммит части. Стоп: владелец читает оба языка.
5. После слов владельца: G0, G1, G5, G6, G7, G8 (по `docs-writer` на файл, параллельно), затем G3
   и G2. У G2 и G3 шаги без образца несут метку Not proven и строку, чем это проверить на копии.
6. G1: `scout` выполняет 3 `select` с `limit` в `lake_ro.gold`, вывод с датой UTC идёт в страницу.
7. Переводы `*.ru.md`: отдельный проход `docs-writer` после приёмки английского текста. Термины
   `start/glossary.md` не переводятся; метки состояния и команды не переводятся.
8. Маршруты по ролям: строка «что роль меняет» со ссылками (`audience-matrix.md`, «Уровни и что
   роль меняет»).
9. `auditor` (свежий, по одному на 3 руководства): факты против кода, пересказы arc42 и runbook
   (критерий 2.7), слова об агентах (2.26). Не больше двух кругов исправлений.
10. `./build.sh --check`, `make check`, `reviewer` (предмет «код» для тестов, «документ» для
    страниц), `make verify-fast`, коммит: `handbook: guides for querying and changing the
    platform, template test`. «Итог», критерии 2.18, 2.19, 2.24, 2.26, HANDOFF, NEXT_SESSION.

## Готово, когда

- [x] `ls handbook/docs/guides/*.md | wc -l` -> `20`
- [x] `cd handbook && ./build.sh --check` -> `build ok (check, N s)`
- [x] `grep -rniE 'agent|claude|subagent|агент' handbook/docs/guides | wc -l` -> `0`
- [x] `grep -c 'lake_ro' handbook/docs/guides/query-gold.md` -> не меньше 3
- [x] `grep -c 'Not proven' handbook/docs/guides/add-source-table.md` -> не меньше 1
- [x] `git diff main --stat -- . ':!handbook' ':!docs/planning' ':!docs/HANDOFF.md' ':!docs/NEXT_SESSION.md' ':!.pre-commit-config.yaml' ':!.gitignore'` -> пусто
- [x] `make check` -> успех; `make verify-fast` -> `verify ok`
- [ ] ~~Владелец прочитал G4 на двух языках и сказал «дальше»~~ снято владельцем 02.12 («Без стопа»); весь набор владелец читает после пакета

## Не входит

Исполнение руководств на стенде, правка `main` (в том числе `sales_channel` в контракт), пробы
свежим агентом (P06), каталог витрин (P04).

## Риски и откат

- R11: шаги никто не исполнял. Метки Not proven и проба в P06.
- R14: пересказ arc42 и runbook. В шаблоне нет раздела «как устроено», только ссылки.
- G5 и G6 описывают шаги на живом стеке (пауза DAG, перечитывание правил Prometheus): в тексте
  это шаги с согласием владельца платформы, в пакете они не выполняются.
- Откат: `git revert` коммитов пакета.

## Расхождения с отчётом аудита

- План называл образцом G3 коммит `db3e27f` целиком. Он покрывает только источник и реплеер;
  колонка до silver не дошла (`OPERATIONS.md:252`). Образцом руководства стал G4.
- `scout` дал строки `tests/unit/test_alerts.py` и `test_contracts.py` по порядку; здесь стоят
  сверенные `grep -n '^def test'`.

## Итог

02.12.2026, оркестратор на Opus в той же сессии, что P01: владелец сказал «начни новую сессию с
этого промпта и всё сам». Новую сессию оркестратор открыть не может, поэтому пакет исполнен
здесь; «всё сам» записано как рутина сессии (журнал «ок» HANDOFF). Решение владельца в сессии:
стоп после образца G4 снят («Без стопа»): образец проверил `auditor`, весь набор владелец читает
после пакета.

```text
Критерий: «Готово, когда», строки 1-7
Изменение: b200a05 (29 файлов, +3181): handbook/docs/guides/ (индекс и G0-G8, у каждой страницы
  перевод .ru.md), handbook/tests/test_guides.py, раздел навигации «Руководства» / «Guides» в
  handbook/zensical.toml и handbook/zensical.en.toml, строка «Что роль меняет» в шести
  handbook/docs/roles/*.md
Проверка (02.12 ~17:10 UTC, дерево 6b4b606 на HEAD 47a3233, закоммичено как b200a05):
  cd handbook && ./build.sh --check -> обе сборки «No issues found», lychee по ru и en «0 Errors»,
    392 passed, build ok (check, 14 s)
  ls handbook/docs/guides/*.md | wc -l -> 20
  grep -rniE 'agent|claude|subagent|агент' handbook/docs/guides | wc -l -> 0
  grep -c lake_ro handbook/docs/guides/query-gold.md -> 21
  grep -c 'Not proven' handbook/docs/guides/add-source-table.md -> 23
  git diff main --stat (с исключениями пакета) -> пусто
  make check -> 2245 passed, 149 skipped; make verify-fast -> verify ok (дерево 45f0e72,
    после него менялись только страницы)
Независимо: четыре auditor (G4; G0, G1, G8; G2, G3, G7; G5, G6 и строки ролей), два круга
  правок страниц; reviewer документа: «вернуть» (1 высокое: ложный зелёный полного verify в G0
  без пересборки образа Spark), после второго круга «принять с замечаниями» (2 средних и 3 низких,
  средние и низкие 3, 4 исправлены оркестратором по предложениям ревьюера);
  reviewer кода: «принять с замечаниями» (3 средних), после круга «принять с замечаниями»
  (2 средних, 3 низких, ниже)
Не проверено: шаги руководств на стенде (пакет платформу не меняет, метки Not proven);
  интерактивная сессия Trino CLI в G1; чтение владельцем
Риски: ниже
```

G1: три `select` в `lake_ro.gold` под `superset` 02.12 15:19 UTC (команды и вывод на странице,
сырьё собирал `scout`). Аудит и ревью нашли и закрыли среди прочего: Not proven на шагах G4,
G5, G6, G7, у которых образцы в истории есть (`580e608`, `2d8d60e`, `4a237fe`, `85f84bb`,
`0134d57`, `780795e`, `432190e`, `649cb68`, `78b3754`, `f648243`, `f723d5e`); паузы DAG до
правки смонтированного кода (`airflow/dags`, `dbt/` живые в Airflow); пересборку образа Spark до
полного `make verify` для `streaming/` и `contracts/`; запись изменения контракта в DECISIONS.md
(`contracts/README.md:3`); проверку загруженного правила через `/api/v1/rules`.

Решения оркестратора (обратимые, строкой): без промежуточного коммита образца (стоп снят), список
страниц в тесте сразу полный; по два руководства на `docs-writer`, а не по одному; перевод в
четыре прохода после аудита английского; русские заголовки шаблона сведены к одному варианту
(«Что пишет данные и кто согласует», «Разобранный пример»), «гайд» заменён на «руководство»,
MERGE не переводится; второй вложенный заголовок Steps в G1 переименован в Query steps.

Открыто (низкие и средние, не держат коммит):
- `test_guides.py`, средние ревью кода: (1) assert по подстроке строки находки (путь tmp содержит
  имя теста), правило «`:N` сразу после ссылки это строка, а не порт» тестом не держится;
  (2) уровень страницы не сверяется, если ячейку индекса не удалось разобрать (сейчас обе
  таблицы разбираются целиком, зелёный честный). Низкие: `check_facts` режет ограду по-своему
  (`~~~` с ```` ``` ```` внутри); хеши индекса не проверяются; ru-фикстура без проверки диапазона.
  Закрыть при следующей правке теста (P05 или P06): третий круг кода регламент не даёт.
- Русские страницы: глагол согласия ещё в трёх формах («согласует», «утверждает», «одобряет»);
  свести при проходе переводов P05. Слова «снимок», «витрина», «сверка», «карантин» оставлены:
  русская версия глоссария пользуется ими же.
- `handbook/tests/test_guides.py` ссылки G8 на свои строки (`:29`, `:270`): любая правка теста
  сдвигает их, тест это ловит.

Риски: R11 (шаги никто не исполнял) остаётся, проба свежим агентом в P06 (критерий 2.20).
