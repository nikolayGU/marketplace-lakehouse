# P04. Каталог витрин gold

Статус: исполнен 04.12 (`9cb6193`), ждёт чтения владельцем; «ок» владельца на этап 10 дан 02.12. Исполняет новая сессия на Opus:
`/task docs/planning/23-handbook/P04-gold-catalog.md`.

## Цель

Одна генерируемая страница Gold catalog: по разделу на каждую модель gold с ответами на вопросы
«что это, как часто обновляется, кто читает, кто отвечает, чем проверено, откуда берётся».
Содержимое собирается при каждой сборке из файлов репо, в Git лежит только заглушка, `main` не
меняется. Закрывает
пробел П4 (`implementation-plan.md`, «Пересмотр 02.12»).

## Находки пакета

| ID | Приоритет | Суть | Где подробности |
|---|---|---|---|
| К1 | высокий | генератор `gen_marts` и страница `reference/gold-catalog.md` | «Шаги», 1-2 |
| К2 | средний | ссылки из Data Reference, маршрута аналитика, G1 и G4 | «Шаги», 3 |
| К3 | средний | честные пустые места: владельца модели и порога возраста gold в репо нет | «Шаги», 2 |

## Решения владельца и действия класса C

- «ок» на этап 10 дан 02.12 («ок на P03-P07»).
- В-1: добавлять ли в `main` `meta.owner` и обещание по свежести в dbt-файлы. Это правка
  замороженного `main`, в пакет не входит. Без решения страница пишет «not declared».
- Действий класса C нет. Для коммита кода нужна отметка `make verify-fast` (работающий core).

## Зависимости

P01 (два языка: страница генерируется в оба сайта, по-английски). Желательно после P02: раздел
«How to query» ссылается на G1. Если P02 не исполнен, ссылку не ставить.

## Вход

Сверить первым шагом (проверено 02.12 на `608b53d`).

1. Модели gold: `dbt/models/marts/_marts.yml` строки 2, 46, 69 (`mart_daily_sales`,
   `mart_delivery_sla`, `mart_seller_performance`); `dbt/models/marts/_core.yml` строки 2, 52, 110,
   117, 122 (`fct_orders`, `fct_order_items`, `dim_customers`, `dim_products`, `dim_sellers`).
   Всего 8 моделей, 8 файлов `.sql` в той же папке.
2. Потребители: `dbt/models/marts/_exposures.yml:4` (`marketplace_superset`, `owner` на строке 9,
   `depends_on` на 34) и `:39` (`marketplace_grafana`, `owner` 44, `depends_on` 47). У обоих
   `owner.name: Data platform`.
3. Расписание: `airflow/dags/dbt_build.py:15`, `schedule=[Asset(SILVER_ASSET_NAME)]`: сборка после
   каждого слияния silver.
4. Свежесть: `OPERATIONS.md:652`, строка «Gold freshness against silver» таблицы «SLIs and
   thresholds»; там же сказано `no gauge for the age of gold`.
5. Зависимости модели: `ref('...')` в SQL, например `dbt/models/marts/mart_daily_sales.sql:22`.
6. Генератор: `handbook/tools/gen_reference.py`: `gen_columns` на строке 156 уже читает dbt yml и
   блоки `{{ doc() }}` (`resolve_docs`, 145), `generate` на строке 636 пишет страницы; тесты
   `handbook/tests/test_gen_reference.py`, фикстуры
   `handbook/tests/fixtures/gen_reference/dbt/models/marts/_m.yml`.
7. Навигация: `handbook/zensical.toml:43-51`, раздел Data Reference (после P01 то же в
   `zensical.en.toml`).
8. Генерируемые страницы лежат в Git заглушкой из трёх строк, генератор пишет поверх неё в
   промежуточной папке: `handbook/docs/reference/columns.md`. Без заглушки ссылка на страницу
   роняет `test_relative_links_and_anchors_resolve` в `make check` (цель ссылки должна быть в Git).
   По той же причине ссылки своих страниц на генерируемую страницу пишутся без якоря: в
   заглушке разделов нет.

## Границы

Менять можно: `handbook/tools/gen_reference.py`, `handbook/tests/`, `handbook/zensical*.toml`,
`handbook/docs/reference/gold-catalog.md` (заглушка),
`handbook/docs/data/`, `handbook/docs/roles/analyst*.md`, `handbook/docs/guides/` (только ссылки),
`docs/planning/23-handbook/`, `docs/HANDOFF.md`, `docs/NEXT_SESSION.md`.

Нельзя: `dbt/`, `airflow/`, `OPERATIONS.md` и любой другой файл вне `handbook/` и плана.
Живой стек: только чтение.

## Шаги

1. Тесты на отказ в `handbook/tests/test_gen_reference.py` на фикстуре (дополнить фикстуру
   `_exposures.yml` и одним `.sql` с `ref`): страница есть; у модели описание, число колонок,
   число тестов, потребитель с именем владельца, строка обновления, список `ref`; модель без
   потребителя даёт «no declared consumer»; неизвестный `ref` в `depends_on` это находка
   (`Problems`), а не падение. Пишет `implementer`.
2. Заглушка `handbook/docs/reference/gold-catalog.md` по образцу `columns.md` (заголовок и строка
   «generated at build time»). `gen_marts` в `gen_reference.py`, вызов в `generate`. Страница
   `reference/gold-catalog.md`:
   сводная таблица (модель, слой `mart|fact|dimension`, зерно из описания, потребители) и раздел
   на модель:
   - Description: из yml, блоки `doc()` раскрыты;
   - Columns and tests: числа и ссылка на раздел модели в Column dictionary;
   - Upstream: `ref` из SQL, как ссылки на разделы этой же страницы или «staging/intermediate»;
   - Refresh: «after every silver merge, DAG `dbt_build`» со ссылкой на страницу DAG;
   - Freshness: ссылка на `OPERATIONS.md`, «SLIs and thresholds»; фраза, что отдельного порога
     возраста gold нет;
   - Consumers: `label`, `url`, `owner.name` из `_exposures.yml`;
   - Owner: «not declared in dbt (`meta.owner`)», пока владелец не решил В-1;
   - How to query: ссылка на G1, если руководство есть.
   Никаких чисел строк и дат из стенда: страница не обращается к Trino.
3. Ссылки: `handbook/docs/data/index.md`, `roles/analyst.md` и его перевод, `nav` обоих
   конфигов. Пишет `docs-writer`; тест пары из P01 должен остаться зелёным.
4. План: критерий 2.25 отметить, «Итог» сюда, HANDOFF, NEXT_SESSION.
5. `./build.sh --check`, `make check`, `reviewer` (предмет «код»), `make verify-fast`, коммит:
   `handbook: gold catalog page generated from dbt models, exposures and the build schedule`.

## Готово, когда

- [ ] `cd handbook && ./build.sh --check` -> `build ok (check, N s)`
- [ ] `grep -c '^## ' handbook/.cache/stage/en/reference/gold-catalog.md` -> не меньше 8
- [ ] `git ls-files handbook | grep gold-catalog` -> одна строка, заглушка; `grep -c . handbook/docs/reference/gold-catalog.md` -> не больше 3
- [ ] `grep -c 'Data platform' handbook/.cache/stage/en/reference/gold-catalog.md` -> не меньше 1
- [ ] `git diff main --stat -- dbt airflow OPERATIONS.md` -> пусто
- [ ] `make check` -> успех; `make verify-fast` -> `verify ok`

## Не входит

`meta` в dbt-файлах, `persist_docs`, числа строк и свежесть со стенда, страница на каждую модель
отдельным файлом, перевод генерируемой страницы.

## Риски и откат

- Зерно витрины в описании модели сказано словами, а не полем: если из описания его не взять
  надёжно, колонку «зерно» убрать, а не угадывать.
- `depends_on` в exposures расходится с графиками (M1 в `implementation-plan.md`): страница
  показывает объявленное и говорит словами, что список взят из объявления dbt, а не из графиков.
  Ссылку на план не ставить: процессные документы на сайт не попадают (`handbook/tools/stage.py:64`).
- Откат: `git revert` коммита.

## Расхождения с отчётом аудита

План этапа 10 говорил «страница на витрину». Здесь одна страница с разделом на модель: 8 страниц
по 15 строк хуже одной с оглавлением. Критерий 2.25 переписан под это.

## Итог

04.12.2026, оркестратор на Opus, в одной сессии с P03, P05, P06 по рутине сессии (журнал «ок»
HANDOFF). Код генератора и тесты писал `implementer` в отдельном клоне, пока шёл P03; патч
перенесён в дерево после коммита P03 (`git apply --check` чистый).

```text
Критерий: «Готово, когда», строки 1-6
Изменение: 9cb6193 (25 файлов, +521 -12): handbook/tools/gen_reference.py (gen_marts и помощники
  после main), handbook/tests/test_gen_reference.py и фикстуры, заглушка
  handbook/docs/reference/gold-catalog.md, nav двух конфигов, ссылки на каталог в
  data/index.md, roles/analyst.md, G1 query-gold(.ru).md; номера строк test_gen_reference.py в
  руководствах add-alert, add-dag, change-handbook (оба языка)
Проверка (04.12 ~18:30 UTC, дерево 22badf7, закоммичено как 9cb6193):
  cd handbook && ./build.sh --check -> 490 passed, build ok (check, 17 s)
  grep -c '^## ' handbook/.cache/stage/en/reference/gold-catalog.md -> 9 (Summary и 8 моделей)
  git ls-files handbook | grep gold-catalog -> одна строка; grep -c . заглушки -> 2
  grep -c 'Data platform' .../gold-catalog.md -> 7
  git diff main --stat -- dbt airflow OPERATIONS.md -> пусто
  make check -> 2245 passed, 149 skipped; make verify-fast -> verify ok (дерево 22badf7)
  uv run mypy handbook/tools/gen_reference.py -> 5 ошибок, те же, что до пакета
Независимо: reviewer кода: «вернуть» (1 высокое: фикстура DAG с литералом Asset ослабила
  проверку разворота константы, доказано мутацией; 4 средних, 5 низких), после круга
  `implementer` «принять с замечаниями» (1 средняя, 4 низких, ниже); каждое из 10 замечаний
  первого круга reviewer подтвердил мутацией
Не проверено: страница на стенде не нужна (генератор читает только файлы); чтение владельцем
Риски: ниже
```

Что даёт страница: сводная таблица (модель, слой, потребители) и раздел на модель: описание из
yml с раскрытыми `doc()`, описанные колонки и generic-тесты, singular-тесты из `dbt/tests` по
`ref`, upstream со слоем по месту файла (staging, intermediate, seed), обновление по расписанию
DAG `dbt_build`, свежесть с порогами из `alerts.yml`, потребители и владелец из exposures и
`meta.owner`, ссылка на G1. Колонку «зерно» не делали: в описаниях моделей оно не выделено полем
(«Риски», пункт 1). Неизвестный `ref`, модель без SQL, SQL без yml, нет DAG или правила алерта:
находка `Problems`, сборка красная.

Решения оркестратора (обратимые, строкой): формулировки «documented column» и свежесть с именами
алертов поправлены до ревью; переводы `data/index.ru.md` и `roles/analyst.en.md` с новой ссылкой
ушли в коммит P05.

Открыто (не держат коммит):
- Средняя ревью: руководство G4 `add-dbt-model.md` не говорит, что новая модель gold меняет
  страницу каталога (`len(headings) == 9` в `test_real_repo_smoke`, upstream только из staging,
  intermediate, seeds, SQL в marts только с yml). Правка содержания руководства вне границ P04
  (там только ссылки): уходит в круг правок страниц P06.
- Низкие: `assert_chaos_break_test` (переключатель chaos 9, `dbt/tests/_tests.yml:31-34`)
  числится среди singular-тестов `fct_orders`; дедупликация находок в `generate` общая и склеивает
  одинаковые сообщения разных правил алертов (сборка всё равно красная); заглушка перечисляет не
  все источники (`dbt/tests/*.sql`, `alerts.yml`).

Риски: страница привязана к восьми моделям тестом `test_real_repo_smoke`; новая модель gold
требует поправить число (это видно по красной сборке).
