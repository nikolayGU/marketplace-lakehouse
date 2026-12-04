# Learning path { #учебный-маршрут }

Ten lessons with one storyline running through them: one order passes through the whole platform, from a row in PostgreSQL to a chart in Superset. Audience: a student who wants to understand and explain every decision. The lessons go in order.

Six lessons are deep: they teach the technology itself (CDC, Kafka, Spark Structured Streaming, Iceberg), not only the project. The general mechanism in them is described from the official documentation of the version pinned in the project, and every claim carries a link to that documentation. Four short lessons join the deep ones into one path.

## Plan { #план }

| # | Lesson | Kind |
|---|---|---|
| 1 | [The platform: startup and result, the GMV mart](01-platform.md) | short |
| 2 | [The source: an order in Postgres, replay, date shift](02-source.md) | short |
| 3 | [CDC: WAL, slot, publication, Debezium](03-cdc.md) | deep |
| 4 | [Kafka: topic, key, partition, offset, Connect](04-kafka.md) | deep |
| 5 | [Spark Structured Streaming and bronze](05-spark-bronze.md) | deep |
| 6 | [Iceberg internals](06-iceberg.md) | deep |
| 7 | [Silver: MERGE by LSN, quarantine, maintenance](07-silver.md) | deep |
| 8 | [How correctness is checked](08-checks.md) | short |
| 9 | [Downstream: dbt, Airflow, BI](09-downstream.md) | short |
| 10 | [Failure and recovery, scenario 2b](10-failure.md) | deep |

## Lesson template { #шаблон-урока }

Section names and header lines are given as a lesson page shows them, in Russian, with an English explanation in parentheses.

The lesson header sits right under the title, four lines in this order:

- `Уровень:` (level): basic, intermediate or advanced;
- `Вид:` (kind): short or deep, as in the "Plan" table;
- `Нужно знать:` (prerequisites): which lessons and pages to read earlier;
- `Цель:` (goal): what the reader will be able to explain or do after the lesson.

Sections of a short lesson, in order:

| Section | What is in it |
|---|---|
| «Что происходит и почему так» (what happens and why) | the path of the order in this segment and the reason for each decision |
| «Схема» (diagram) | a diagram from the [catalog](../diagrams/index.md) and how to read it |
| «Команды на чтение» (read-only commands) | commands that change nothing, an example output with a UTC date |
| «Самопроверка» (self-check) | what to predict before running the command and how to compare |
| «Вопросы» (questions) | three to five questions, some of them from [interview notes](../../../docs/interview-notes.md) |
| «Ссылки» (links) | handbook pages, guides, repository documents |

A deep lesson adds four sections, the full order is: «Что происходит и почему так», «Схема», «Как это устроено вообще», «Как сделано у нас», «Что будет, если», «Команды на чтение», «Упражнение с записью», «Самопроверка», «Вопросы», «Ссылки».

| Section | What is in it |
|---|---|
| «Как это устроено вообще» (how it works in general) | the mechanism of the technology, not tied to the project; at least three links to the official documentation of the pinned version |
| «Как сделано у нас» (how it is done here) | settings and code as links of the form `path:N` (`имя`), decisions as links to ADRs; at least three links to code |
| «Что будет, если» (what happens if) | two or three failures or configuration mistakes, each with a link to a failure scenario, runbook or test |
| «Упражнение с записью» (exercise with writes) | description only: what the command does, what it writes, how to clean up after it, whose approval is needed |

A code link `path:N` (`имя`) means: the word `имя` stands on line N of the file. The site test checks only that: if a code change moves the line, the build fails, but if line N still holds the same word with a different meaning, the test does not notice. The site tests run in `./build.sh --check` in `handbook/`, not in `make test`.

## Rules { #правила }

- The commands in the «Команды на чтение» section write nothing: `make verify-fast`, `make reconcile`, `make kafka-topics`, `make kafka-groups`, `make connector-status`, `select` in Trino and Postgres, viewing a DAG without running it. The output goes stale, so every example has a date, and the numbers from the output are not repeated in the text.
- Exercises that change data (chaos, replay, `make silver`, `make iceberg-demo`, `make watermark-demo`, `make cdc-snapshot`) are only described in the lessons: the conditions, the consequences, a separate manual run after explicit approval from the stack owner.
- If you want to change the platform rather than understand it: [guides](../guides/index.md).
- The lessons are Russian only.

## Sources { #sources }

- [README](../../../README.md)
- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [OPERATIONS](../../../OPERATIONS.md)
- [DECISIONS](../../../DECISIONS.md)
- [evidence](../../../docs/evidence.md)
- [interview notes](../../../docs/interview-notes.md)
- [failure scenarios](../../../docs/failure-scenarios.md)
