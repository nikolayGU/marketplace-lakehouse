# EN: просмотр английского сайта (scout, Sonnet, 11.12.2026)

Перенесено оркестратором из ответа агента. 71 страница снята (209 кусков), глазами около 55 кусков;
не досмотрены глазами большая часть guides, architecture (кроме quality, context, deployment, runtime),
engineering (кроме ports-profiles), reference (кроме columns, contracts).

| Страница | Что видно | Серьёзность | Источник |
|---|---|---|---|
| architecture/quality | рамка D18 открывается на пустом поле 688x765, схема с x около 1000 | ломает чтение | `architecture/quality.md:37`, `:39` |
| architecture/context | BPMN D12: svg 150 px в блоке 560 px, видна верхняя полоса | ломает чтение | `architecture/context.md:23`, `assets/js/bpmn-init.js:35-37` |
| 7 страниц | 14 схем-картинок в масштабе 13-33% без ссылки на полный размер | ломает чтение | `start/architecture-in-5-minutes.en.md:9`, `:13`; `architecture/context.md:7`; `building-blocks.md:7`, `:13`; `deployment.md:7`; `data/erd.md:7`, `:13`; `lineage.md:7`, `:15`, `:39`; `runtime.md:7`, `:23`, `:37` |
| deployment, runtime, erd | подзаголовки D04, D11, заголовок D09 обрезаны справа | мешает | `diagrams/d09-erd-gold/model.d2:4` и др. |
| 28 страниц | код в узких ячейках рвётся по буквам: 478 фрагментов (rotate-secret 109, dashboard 57, ports-profiles 44, on-call 40, tests 33) | мешает | `data/dashboard.md:131-134`, rotate-secret, ports-profiles (генератор) |
| reference/columns | 8 колонок, 1048 px в окне 720 px; description пуст в 41 из 45 строк silver, тесты пусты в 66 из 82 строк gold; `*` в глобах вводной строки съедены курсивом | мешает | генератор `tools/gen_reference.py` |
| страницы с `file:line` | вложенные скобки «( path:1 ( label ))» | мешает | `data/dashboard.md:9`, rotate-secret, on-call |
| data/caveats | длинные строки в блоках Query 1-3, кнопка copy поверх текста | косметика | `data/caveats.md:87` и далее |
| data/metrics | код в заголовке колонки рвётся | косметика | `data/metrics.md:7` |
| diagrams/index | русские статусы `готова`, `планируется` в английском тексте | косметика | `diagrams/index.en.md:7` |
| index | ссылка на русскую страницу прототипов (страница удалена 11.12) | снято | |
| все | русские id заголовков на английских страницах (`#схемы`, `#каталог-схем`) | косметика | `diagrams/index.en.md:1`, `:34` |

Сырого Markdown, склеенных списков и русского текста вне цитат не найдено.
