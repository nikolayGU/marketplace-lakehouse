# Замеры этапа 1: команды и вывод

Пакет 23. Машина: WSL2; `free -g` 26.11 при работающих 13 контейнерах: total 11, available 6. Формат времени
`/usr/bin/time -f "%e_s,%M_KB"`: секунды и пик памяти главного процесса. `$SCRATCH`: временная папка
сессии вне репо; `$REPO`: корень репозитория. Один прогон на каждую строку.

## Zensical 0.1.3, 26.11, копия `handbook/` в `$SCRATCH`

```text
$ UV_CACHE_DIR=$SCRATCH/uvc uvx zensical==0.1.3 build     # пустой кэш, с загрузкой
Build finished in 0.29s
21.38_s,81328_KB
$ UV_CACHE_DIR=$SCRATCH/uvc uvx zensical==0.1.3 build     # тёплый кэш
Build finished in 0.18s
0.34_s,51464_KB
uv cache: 112M; site: 5.5M
```

## D2 v0.9.0, 26.11, рендер SVG каждого прототипа

```text
arch-container/style-enterprise.d2   0.06_s,40364_KB
arch-container/style-minimal.d2      0.06_s,40868_KB
arch-container/style-dark.d2         0.06_s,39912_KB
data-flow-lineage/flow.d2            0.08_s,43436_KB
data-flow-lineage/lineage.d2         0.07_s,40228_KB
cdc-sequence/cdc-sequence.d2         0.07_s,40168_KB
erd-silver/erd-silver.d2             0.07_s,39656_KB
PNG, arch-container/style-dark.d2    2.97_s,98312_KB
```

## Контрольные суммы скачанных архивов, 26.11

```text
d2-v0.9.0-linux-amd64.tar.gz   5669ddc46b99e942cc96078f4a4e36d5e62103348f4c05179ede27802fdd87a9  (= строка SHA256SUMS релиза)
lychee-x86_64-unknown-linux-gnu.tar.gz
  local   1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a
  release sha256:1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a
typos-v1.52.2-x86_64-unknown-linux-musl.tar.gz
  local   3b13d1291281d39d01822e54035636487a7a0f228e70097899b1e33aeb0e7e93
  release sha256:3b13d1291281d39d01822e54035636487a7a0f228e70097899b1e33aeb0e7e93
```

`release`: поле `digest` ассета в `gh api repos/<owner>/<repo>/releases/tags/<tag>`.

## dbt compile, 26.11, по «ок» владельца

```text
$ cd dbt && uv run --no-sync dbt compile --profiles-dir . --target dev \
    --target-path $SCRATCH/probes/dbt-compile/target --log-path $SCRATCH/probes/dbt-compile/logs
Registered adapter: trino=1.10.4
Found 17 models, 65 data tests, 1 seed, 7 sources, 2 exposures, 502 macros
4.16 s, 131860 KB
run_results.json: Counter({'success': 83}) 83
dbt/target/manifest.json и dbt/logs/dbt.log: время изменения до и после 2026-11-21 16:37:25, не тронуты
```

## dbt-colibri 0.3.7

```text
26.11: DO_NOT_TRACK=1 uvx --from dbt-colibri colibri generate --manifest in/manifest.json \
         --catalog in/catalog.json --output-dir out --disable-telemetry
  dbt version 1.10.23, SQL dialect trino
  0.27 s, 104552 KB; out/index.html 4108138 bytes, out/colibri-manifest.json 294488 bytes
  edges 257, column edges 221; GMV path:
    source.silver.order_items.price -> stg_order_items.price -> fct_order_items.price
    -> int_daily_sales.gmv (also order_status, is_deleted) -> mart_daily_sales.gmv
  grep: colibriTelemetry = false (3 раза)
26.11, повтор: 0.93_s,103692_KB (с разрешением пакета uvx); colibriTelemetry = false
```

## lychee 0.24.2 и typos 1.52.2

Проба агента 26.11 (README.md, ARCHITECTURE.md, docs/*.md, без сети): lychee 334 ссылки, 305 OK,
21 ошибка (все `../../actions/...`), 8 исключено, 0.01 s, 16 MB; typos 10 находок, 0.03 s, 23 MB.
Повтор 26.11: typos 10 находок.

## Не мерили сами

Playwright и Chromium для BPMN: замер агента в
`handbook/docs/diagrams/prototypes/order-process-bpmn/facts.md` (раздел Tools and measurements).
Медиа (VHS, ttyd, ffmpeg): только оценки в `tooling-evaluation.md`, раздел 4.

## serve, 27.11 (UTC), после этапа 2

```text
$ cd handbook && ./build.sh serve        # stage, затем uvx zensical==0.1.3 serve на 8000
$ curl -s -o /dev/null -w "index %{http_code}\n" http://localhost:8000/index.html
index 200
$ curl -s -o /dev/null -w "context %{http_code}\n" http://localhost:8000/architecture/context.html
context 200
lang="ru"; страница context содержит div bpmn-diagram (1)
после остановки процесса: curl даёт 000, процесса zensical нет
```

## build.sh --check, 27.11 (UTC), после круга исправлений этапа 2

```text
==> build site     No issues found
==> links (offline) 6015 Total, 5792 OK, 0 Errors, 223 Excluded
==> tests          41 passed
build ok (check, 3 s)        # тёплый кэш инструментов
```

## dbt docs generate --static и dbt-colibri, 27.11 12:22 UTC, по «ок» владельца на этап 3

```text
$ cd handbook && /usr/bin/time -f '%e s, %M KB' ./build.sh dbt
+ uv run --no-sync dbt docs generate --static --profiles-dir . --target dev \
    --target-path <handbook>/.cache/dbt/target --log-path <handbook>/.cache/dbt/logs
+ uvx --from dbt-colibri==0.3.7 --exclude-newer 2026-11-27 colibri generate \
    --manifest .../target/manifest.json --catalog .../target/catalog.json \
    --output-dir <handbook>/.cache/dbt/colibri --disable-telemetry
Found 17 models, 65 data tests, 1 seed, 7 sources, 2 exposures, 502 macros
Catalog written to <handbook>/.cache/dbt/target/catalog.json
build ok (dbt, 11 s)
11.15 s, 144868 KB
target: static_index.html 2544917 B, index.html 1709115 B, manifest.json 802342 B, catalog.json 33514 B
colibri: index.html 4108662 B, colibri-manifest.json 295352 B
manifest metadata: send_anonymous_usage_stats False, generated_at 2026-11-27T12:22:00Z, dbt 1.10.23
dbt/target/manifest.json, dbt/logs/dbt.log: mtime 2026-11-21 16:37:25 до и после, не тронуты
```

Риск R5, сеть из этих страниц, статически по тексту HTML (браузерный журнал сети не снимался,
нужен Chromium, этап 6):

```text
внешних хостов по grep 'https?://': static_index.html 26, colibri/index.html 19, вместе 40
dbt docs: Snowplow (fuzzed.getdbt.com) включается вызовом
  c.init({ track: f.send_anonymous_usage_stats, ... }); в manifest send_anonymous_usage_stats: false
colibri: PostHog (eu.i.posthog.com) пропускается, если window.colibriTelemetry===!1;
  в файле `colibriTelemetry = false` от --disable-telemetry
```

Абсолютные пути: в копиях на сайте `gen_reference.py` (`scrub_paths`) заменяет корень репо,
кэш и домашнюю папку заглушками; `grep -c '/home/'` по `site/dbt-docs/index.html` и
`site/lineage-colibri/index.html` даёт 0 и 0.
